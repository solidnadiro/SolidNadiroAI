"""Montaj yerleşimi: parçalar modellendikten SONRA, gerçek ölçüleriyle, her kopyaya dünya konumu verilir.

Model (LLM) Euler açısı ve alt montaj orijini hesaplamakta zayıftır; bu yüzden her kopya için yalnız DÜNYADAKİ
KUTUSUNU ister: [x0, y0, z0, x1, y1, z1] (zemin Z=0). Kutudan konum/dönüş matrisi burada hesaplanır:
  * dönüş: parçanın gerçek ölçüsünü (X, Y, Z) kutunun kenarlarına en iyi oturtan eksen eşlemesi (24 dik dönüşten),
  * öteleme: parçanın dönmüş sınır kutusunun merkezi kutunun merkezine.
Sonuç denetlenir (adet, ölçü uyumu, dış ölçü, boşlukta kalan parça, iç içe geçen büyük parçalar) ve sorunlar modele
geri verilerek en çok birkaç turda düzeltilir. En son, kalan boşluklar layout.settle ile kapatılır.
Yerleşimden sonra ağaç düzleşir: alt montajlar orijinde tek kopya, parça kopyaları dünya konumunda.
"""
from __future__ import annotations

import itertools
import json
import math
import subprocess
from pathlib import Path
from typing import Callable

from . import layout
from . import tree as T

ROT_STEPS = (0, 90, 180, 270)

PROMPT = """Sen bir montaj yerleşim mühendisisin. Kod YAZMA, yalnız JSON döndür.
Ürün: {prompt}
Ürünün hedef dış ölçüsü (X, Y, Z mm): {target}
Parçalar modellendi. Gerçek ölçüleri (yerel X, Y, Z mm) ve adetleri:
{parts}

Her parça kopyasının montajdaki yerini DÜNYA KOORDİNATINDA KUTU olarak ver: [x0, y0, z0, x1, y1, z1] (mm).
Kurallar:
- Zemin Z=0; ürün +Z yönünde yükselir; ürün X ve Y'de orijinde merkezli olsun (ör. X: -1000..1000).
- Kutunun kenar uzunlukları parçanın üç ölçüsünün bir sıralaması olmalı (parça döndürülerek yerleştirilir):
  ör. 100x100x950 dikme dik durur: [-1000,-500,0,-900,-400,950]; 2000x150x150 kiriş X boyunca yatar.
- Her parça en az bir komşusuna DEĞMELİ; boşlukta duran parça olmasın. Büyük parçalar iç içe geçmesin
  (tabla ayakların ÜSTÜNE oturur, kiriş ayakların arasına ya da üstüne).
- Cıvata, pul, somun gibi küçük parçalar bağladıkları deliklerin yerinde, birleştirdiği parçalara gömülü olabilir.
- Adet kadar kutu ver. Gerekirse 7. değer olarak 1 yaz: parça yerinde ters çevrilir (ör. cıvata başı yukarı).
JSON şeması: {{"placements": {{"PARCA_ID": [[x0, y0, z0, x1, y1, z1], ...], ...}}}}"""

REPAIR = """Önceki yerleşimde şu sorunlar var:
{issues}
Önceki yerleşim:
{prev}
Sorunları düzelterek TÜM parçaların yerleşimini aynı JSON şemasıyla yeniden ver."""


# ---------------------------------------------------------------- dönüş yardımcıları
def _rot(rx, ry, rz):
    return layout._rot(rx, ry, rz)


def _round_m(R):
    return tuple(tuple(int(round(v)) for v in row) for row in R)


_ROTS: dict = {}
for _a, _b, _c in itertools.product(ROT_STEPS, repeat=3):  # 24 dik dönüş, her biri için en sade açı üçlüsü
    _k = _round_m(_rot(_a, _b, _c))
    if _k not in _ROTS or sum(1 for v in (_a, _b, _c) if v) < sum(1 for v in _ROTS[_k] if v):
        _ROTS[_k] = (_a, _b, _c)


def _apply(R, p):
    return [sum(R[i][k] * p[k] for k in range(3)) for i in range(3)]


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def fit(bounds: list, box: list[float]) -> tuple[list[float], float]:
    """Yerel sınır [lo, hi] olan parçayı dünya kutusuna oturtan [x, y, z, rx, ry, rz] ve ölçü uyumsuzluğu (0 = tam)."""
    lo, hi = bounds
    size = [h - l_ for l_, h in zip(lo, hi)]
    b0, b1 = box[:3], box[3:6]
    bsize = [abs(q - p) for p, q in zip(b0, b1)]
    best = None
    for key, ang in _ROTS.items():
        rs = [abs(v) for v in _apply(key, size)]
        err = sum(abs(a - b) / max(b, 1.0) for a, b in zip(rs, bsize))
        cost = err + 1e-6 * sum(1 for v in ang if v)
        if best is None or cost < best[0]:
            best = (cost, key, ang, err)
    _, R, ang, err = best
    R = [list(r) for r in R]
    if len(box) > 6 and box[6]:  # ters çevir: yerel X ekseni etrafında 180°
        R = _mul(R, _rot(180, 0, 0))
        ang = _ROTS[_round_m(R)]
    corners = [_apply(R, [x, y, z]) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    c_rot = [(min(c[i] for c in corners) + max(c[i] for c in corners)) / 2 for i in range(3)]
    c_box = [(min(p, q) + max(p, q)) / 2 for p, q in zip(b0, b1)]
    t = [round(c_box[i] - c_rot[i], 3) for i in range(3)]
    return [*t, float(ang[0]), float(ang[1]), float(ang[2])], err


# ---------------------------------------------------------------- yerel sınırlar
def local_bounds(tree: dict, python: str | Path | None, script: str | Path | None, timeout: float = 300) -> dict:
    """Her benzersiz parçanın yerel [lo, hi] kutusu: STEP'ten (varsa), yoksa planlanan ölçüden (X/Y merkezli, Z=0)."""
    out: dict = {}
    steps = {}
    for n in tree["nodes"]:
        if T.is_leaf(n) and n.get("is_unique", True):
            p = (n.get("artifacts") or {}).get("step_path", "")
            if p and Path(p).exists():
                steps[p] = n["id"]
    got = {}
    if steps and python and script and Path(str(python)).exists():
        try:
            r = subprocess.run([str(python), "-I", str(script), *steps], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            line = next((ln for ln in r.stdout.splitlines() if ln.startswith("@@JSON")), None)
            got = json.loads(line[6:]) if line else {}
        except (subprocess.TimeoutExpired, OSError, ValueError):
            got = {}
    for n in tree["nodes"]:
        if not T.is_leaf(n):
            continue
        src = n if n.get("is_unique", True) else (T.node(tree, n.get("ref_id") or "") or n)
        b = got.get((src.get("artifacts") or {}).get("step_path", ""))
        if isinstance(b, list) and len(b) == 2:
            out[n["id"]] = b
            continue
        s = layout.size_of(tree, n)
        if s:
            out[n["id"]] = [[-s[0] / 2, -s[1] / 2, 0.0], [s[0] / 2, s[1] / 2, s[2]]]
    return out


# ---------------------------------------------------------------- denetim
def _world_boxes(placements: dict) -> list[dict]:
    out = []
    for pid, boxes in placements.items():
        for i, b in enumerate(boxes):
            lo = [min(b[k], b[k + 3]) for k in range(3)]
            hi = [max(b[k], b[k + 3]) for k in range(3)]
            out.append({"unit": (pid, i), "lo": lo, "hi": hi})
    return out


def real_boxes(bounds: dict, placements: dict) -> dict:
    """Modelin kutusu yerine, parçanın oraya oturtulmuş gerçek dünya kutusu."""
    out = {}
    for pid, boxes in placements.items():
        if pid not in bounds:
            continue
        lo, hi = bounds[pid]
        res = []
        for b in boxes:
            v, _ = fit(bounds[pid], b)
            R, t = _rot(*v[3:6]), v[:3]
            pts = [[sum(R[i][k] * q[k] for k in range(3)) + t[i] for i in range(3)]
                   for q in ([x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2]))]
            res.append([*(min(p[i] for p in pts) for i in range(3)), *(max(p[i] for p in pts) for i in range(3))])
        out[pid] = res
    return out


def check(tree: dict, bounds: dict, placements: dict) -> list[str]:
    issues: list[str] = []
    leaves = {n["id"]: n for n in tree["nodes"] if T.is_leaf(n) and n["id"] in bounds}
    for pid, n in leaves.items():
        want = len(n["instances"]) * T._multiplier(tree, n)
        got = placements.get(pid) or []
        if not got:
            issues.append(f"{pid} ({n.get('name')}) için kutu verilmedi ({want} adet)")
            continue
        if len(got) != want:
            issues.append(f"{pid}: {want} adet olmalı, {len(got)} kutu verildi")
    # denetim, parçanın GERÇEK ölçüsüyle kurulan kutularla yapılır (modelin kutusundan yalnız merkez ve yön alınır)
    boxes = _world_boxes(real_boxes(bounds, {k: v for k, v in placements.items() if k in leaves}))
    if not boxes:
        return issues or ["yerleşim boş"]
    target = tree["project_meta"].get("target_dims_mm")
    env = [max(b["hi"][i] for b in boxes) - min(b["lo"][i] for b in boxes) for i in range(3)]
    if target:
        try:
            if any(e > float(t) * 1.15 + 5 for e, t in zip(env, target)):
                issues.append(f"ürünün dış ölçüsü {[round(e) for e in env]}, hedef {target}")
        except (TypeError, ValueError):
            pass
    if min(b["lo"][2] for b in boxes) < -1:
        issues.append("zeminin altına inen parça var (Z < 0)")
    gs = layout.groups(boxes)
    if len(gs) > 1:
        main = max(gs, key=len)
        lone = sorted({u[0] for g in gs if g is not main for u in g})
        issues.append("boşlukta duran (hiçbir parçaya değmeyen) parçalar: " + ", ".join(lone[:12]))
    small = {pid for pid, n in leaves.items() if n.get("type") == "standard_part"
             or min(h - l_ for l_, h in zip(*bounds[pid])) < 8}
    big = [b for b in boxes if b["unit"][0] not in small]
    seen = set()
    for i, a in enumerate(big):
        for c in big[i + 1:]:
            if a["unit"][0] == c["unit"][0] and a["unit"] == c["unit"]:
                continue
            ov = [min(a["hi"][k], c["hi"][k]) - max(a["lo"][k], c["lo"][k]) for k in range(3)]
            if min(ov) <= 1:
                continue
            va = math.prod(a["hi"][k] - a["lo"][k] for k in range(3))
            vc = math.prod(c["hi"][k] - c["lo"][k] for k in range(3))
            if math.prod(ov) > 0.25 * min(va, vc):
                key = tuple(sorted((a["unit"][0], c["unit"][0])))
                if key not in seen:
                    seen.add(key)
                    issues.append(f"{key[0]} ile {key[1]} iç içe geçiyor")
    return issues[:25]


# ---------------------------------------------------------------- akış
def _parse(text: str) -> dict:
    from ..param_drawing import extract_json
    d = extract_json(text) or {}
    pl = d.get("placements", d) if isinstance(d, dict) else {}
    out = {}
    for k, v in (pl or {}).items():
        boxes = []
        for b in v if isinstance(v, list) else []:
            try:
                vals = [float(x) for x in b][:7]
            except (TypeError, ValueError):
                continue
            if len(vals) >= 6:
                boxes.append(vals)
        if boxes:
            out[str(k)] = boxes
    return out


def part_table(tree: dict, bounds: dict) -> str:
    rows = []
    for n in tree["nodes"]:
        if not T.is_leaf(n) or n["id"] not in bounds:
            continue
        lo, hi = bounds[n["id"]]
        size = [round(h - l_, 1) for l_, h in zip(lo, hi)]
        par = T.node(tree, n.get("parent_id") or "") or {}
        desc = str((n.get("spec") or {}).get("description") or "")[:140]
        rows.append(f"- {n['id']} | {n.get('name')} | ölçü {size} | adet {len(n['instances']) * T._multiplier(tree, n)}"
                    f" | grup: {par.get('name', '-')} | {desc}")
    return "\n".join(rows)


def apply(tree: dict, bounds: dict, placements: dict) -> list[str]:
    """Yerleşimi ağaca yazar (düzleştirerek). Kutusu verilmeyen parça dünya konumunu korur."""
    notes = []
    world: dict = {}
    for b in layout.instances(tree):  # mevcut dünya konumları (kutusu verilmeyenler için)
        nid, i = b["unit"]
        n = T.node(tree, nid)
        R0, t0 = b["parent"]
        v = n["instances"][i]
        p = [sum(R0[r][k] * v[k] for k in range(3)) + t0[r] for r in range(3)]
        R = _mul([list(r) for r in R0], _rot(*v[3:6]))
        ang = _ROTS.get(_round_m(R), tuple(v[3:6]))
        world.setdefault(nid, []).append([*[round(q, 3) for q in p], *map(float, ang)])
    for n in tree["nodes"]:
        if T.is_asm(n):
            n["instances"] = [list(T.IDENT)]
    for n in tree["nodes"]:
        if not T.is_leaf(n):
            continue
        boxes = placements.get(n["id"])
        if boxes and n["id"] in bounds:
            inst, worst = [], 0.0
            for b in boxes:
                v, err = fit(bounds[n["id"]], b)
                inst.append(v)
                worst = max(worst, err)
            n["instances"] = inst
            if worst > 0.25:
                notes.append(f"{n.get('name')}: verilen kutu ölçüsü parçayla tam uyuşmuyor (merkezine yerleştirildi)")
        elif n["id"] in world:
            n["instances"] = world[n["id"]]
    tree["project_meta"]["placed"] = True
    return notes


def place(tree: dict, llm: Callable[[list[dict], int], str], bounds: dict, log: Callable[[str], None],
          rounds: int = 3) -> dict:
    """Modelden kutu yerleşimi ister, denetler, düzelttirir; en az sorunlu sonucu ağaca uygular."""
    ask = PROMPT.format(prompt=tree["project_meta"].get("prompt", ""), target=tree["project_meta"].get("target_dims_mm") or "-",
                        parts=part_table(tree, bounds))
    msgs = [{"role": "user", "content": ask}]
    best = None
    for r in range(1, rounds + 1):
        try:
            txt = llm(msgs, 6000)
        except Exception as e:  # noqa: BLE001  (zaman aşımı vb.: eldeki en iyi sonuçla devam)
            log(f"Yerleşim turu {r}: model yanıt vermedi ({e})")
            continue
        pl = _parse(txt)
        if not pl:
            log(f"Yerleşim turu {r}: okunabilir JSON gelmedi")
            msgs += [{"role": "assistant", "content": txt[:4000]},
                     {"role": "user", "content": "Yalnız istenen JSON şemasını döndür."}]
            continue
        iss = check(tree, bounds, pl)
        log(f"Yerleşim turu {r}: " + ("sorun yok" if not iss else f"{len(iss)} sorun: " + "; ".join(iss[:4])))
        if best is None or len(iss) < len(best[1]):
            best = (pl, iss)
        if not iss:
            break
        msgs = [{"role": "user", "content": ask},
                {"role": "user", "content": REPAIR.format(issues="\n".join("- " + i for i in iss),
                                                          prev=json.dumps({"placements": pl})[:12000])}]
    if best is None:
        return {"ok": False, "issues": ["yerleşim alınamadı"]}
    notes = apply(tree, bounds, best[0])
    return {"ok": True, "issues": best[1], "notes": notes}

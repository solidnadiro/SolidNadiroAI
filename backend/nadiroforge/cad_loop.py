"""Kendini düzelten kurulum döngüsü: Planla -> Kur -> Ölç -> Düzelt (en çok 3 tur).

Teknik resimden okunan özellik listesi (drawing_csg şeması) önce ön kontrolden geçer, sonra kurulur.
Kurulumdan sonra parça ölçülür (sınır kutusu, delik çapları/adetleri, gövde sayısı, hatalı unsurlar).
Kurulamayan bir kesim varsa dış yüzle çakışan tarafı 0.5 mm uzatılıp yeniden denenir; ikinci kez
de kurulamazsa not düşülerek çıkarılır. Ölçü farkı tek başına "düzeltilmez": okuma hatası olabilir,
kullanıcıya rapor edilir.
"""
from __future__ import annotations

import copy
import re
from typing import Any, Callable

from . import drawing_csg as dc

EPS = 1e-6
GROW = 0.5  # dış yüzle çakışan kesimi bu kadar dışarı taşır (sıfır kalınlıklı artık kalmasın)
BBOX_TOL = "±0.5"
_FAILED_RE = re.compile(r"^\s*\S+\s+(\d+)\s*:")


# ---------------------------------------------------------------------------- ön kontrol
def _feat_extent(f: dict) -> tuple[list[float], list[float]]:
    return dc.extent([dict(f, mode="add")])


def _solid(feats: list[dict]) -> list[dict]:
    """Gövde oluşturan özellikler (kesim, ayrı siluet gövdesi ve Ortak işlemi hariç)."""
    return [f for f in feats if f.get("mode") not in ("cut", "body") and f.get("op") != "common"]


def _overlap(a: tuple, b: tuple) -> bool:
    return all(a[0][i] < b[1][i] - EPS and b[0][i] < a[1][i] - EPS for i in range(3))


def _contains(outer: tuple, inner: tuple) -> bool:
    return all(outer[0][i] <= inner[0][i] + EPS and inner[1][i] <= outer[1][i] + EPS for i in range(3))


def preflight(spec: dict) -> list[str]:
    """Kurulumdan önce görülebilen sorunlar (uyarı; kurulumu durdurmaz)."""
    feats = spec.get("features") or []
    warn: list[str] = []
    adds = _solid(feats)
    if not adds:
        return ["gövde yok: eklenen özellik bulunamadı"]
    body = dc.extent(adds)
    size = [h - lo for lo, h in zip(*body)]
    for k, f in enumerate(feats, 1):
        if f.get("op") == "common":
            continue
        lo, hi = _feat_extent(f)
        small = min(h - l_ for l_, h in zip(lo, hi))
        if small < 0.1:
            warn.append(f"özellik {k}: 0.1 mm'den ince ({small:.3g} mm), büyük olasılıkla yanlış okundu")
        if f.get("mode") != "cut":
            continue
        if not _overlap((lo, hi), body):
            warn.append(f"özellik {k}: kesim gövdenin dışında, etkisi olmaz")
        elif f["op"] in ("box", "cyl") and _contains((lo, hi), body):
            warn.append(f"özellik {k}: kesim tüm gövdeyi kaplıyor, parça yok olur")
        if f["op"] == "cyl":
            i = "xyz".index(f["axis"])
            cross = [size[j] for j in range(3) if j != i]
            if f["d"] > max(cross) + EPS:
                warn.append(f"özellik {k}: Ø{f['d']:g} delik gövdeden büyük ({max(cross):g} mm)")
    return warn


def drop_dead_cuts(spec: dict) -> tuple[dict, list[str]]:
    """Gövdeye hiç değmeyen kesimleri kurmadan önce çıkarır (SolidWorks'te zaten hata verir, etkisi yoktur)."""
    adds = _solid(spec.get("features") or [])
    if not adds:
        return spec, []
    body = dc.extent(adds)
    keep, notes = [], []
    for k, f in enumerate(spec["features"], 1):
        if f.get("mode") == "cut" and not _overlap(_feat_extent(f), body):
            notes.append(f"özellik {k} ({f['op']}): gövdeye değmeyen kesim çıkarıldı")
        else:
            keep.append(f)
    if not notes:
        return spec, []
    return {**spec, "features": keep, "bbox": dc.bbox(keep)}, notes


# ---------------------------------------------------------------------------- beklenen ölçüler
def sw_bbox(spec_bbox: list[float]) -> list[float]:
    """Özellik listesi [x, y, z] -> SolidWorks [x, y, z] (çizim y'si SW'de z, çizim z'si SW'de y)."""
    x, y, z = spec_bbox
    return [x, z, y]


def trimmed_axes(spec: dict) -> list[bool]:
    """Özellik listesi eksenleri [x, y, z]: bir kesim o eksendeki dış ölçüyü kısaltabiliyorsa True."""
    feats = spec["features"]
    body = dc.extent(_solid(feats))
    out = [False, False, False]
    for f in feats:
        if f.get("mode") != "body" and f.get("mode") != "cut":
            continue
        lo, hi = _feat_extent(f)
        for i in range(3):
            # bu eksende dış sınıra değen kesim (köşe kesimi, kulak, silüet) dış ölçüyü kısaltabilir;
            # fazla malzeme (ölçülen > beklenen) ise her zaman hata sayılır
            if lo[i] <= body[0][i] + 1e-3 or hi[i] >= body[1][i] - 1e-3:
                out[i] = True
    return out


def expected_checks(spec: dict) -> list[dict]:
    """verify_part satırları: dış ölçüler + delik çapları ve adetleri."""
    bb = sw_bbox(spec.get("bbox") or dc.bbox(spec["features"]))
    trimmed = sw_bbox(trimmed_axes(spec))
    checks = [{"id": f"B{a.upper()}", "what": f"bbox_{a}", "nominal": round(v, 3),
               # dış sınıra uzanan bir kesim bu ekseni kısaltabilir: yalnız üst sınır denetlenir
               "tolerance": f"+0.5/-{round(v, 3):g}" if t else BBOX_TOL}
              for a, v, t in zip("xyz", bb, trimmed)]
    axes: dict[float, set] = {}
    for f in spec["features"]:
        if f["op"] != "cyl":
            continue
        i = "xyz".index(f["axis"])
        key = tuple(round(v, 1) for j, v in enumerate(f["c"]) if j != i) + (f["axis"],)
        axes.setdefault(round(f["d"], 3), set()).add(key)
    holes = sorted({round(f["d"], 3) for f in spec["features"] if f["op"] == "cyl" and f.get("mode") == "cut"})
    for n, d in enumerate(holes, 1):
        checks.append({"id": f"H{n}", "what": "hole_diameter", "nominal": d, "tolerance": "±0.05"})
        checks.append({"id": f"N{n}", "what": "hole_count", "nominal": len(axes[d]), "tolerance": "±0",
                       "diameter": d})
    return checks


# ---------------------------------------------------------------------------- düzeltme
def failed_indices(failed: list[str]) -> list[int]:
    """build_part 'failed' satırları ("Delik 4: hata") -> 0 tabanlı özellik sırası."""
    out = []
    for s in failed or []:
        m = _FAILED_RE.match(str(s))
        if m:
            out.append(int(m.group(1)) - 1)
    return out


def _grow_cut(f: dict, body: tuple) -> bool:
    """Gövdenin dış yüzüyle aynı düzlemde biten kesim kenarlarını dışarı taşır. Değişti mi?"""
    lo, hi = body
    changed = False
    if f["op"] == "box":
        for i in range(3):
            if abs(f["min"][i] - lo[i]) < 1e-3:
                f["min"][i] -= GROW
                changed = True
            if abs(f["max"][i] - hi[i]) < 1e-3:
                f["max"][i] += GROW
                changed = True
    elif f["op"] in ("cyl", "prism"):
        i = "xyz".index(f["axis"])
        a, b = ("from", "to") if f["op"] == "cyl" else ("z0", "z1")
        if abs(f[a] - lo[i]) < 1e-3:
            f[a] -= GROW
            changed = True
        if abs(f[b] - hi[i]) < 1e-3:
            f[b] += GROW
            changed = True
    return changed


def heal_patch(spec: dict, failed: list[str], tried: set[int]) -> tuple[dict | None, list[str]]:
    """Kurulamayan özellikler için yeni bir özellik listesi. None: düzeltilecek bir şey yok."""
    idx = sorted(set(i for i in failed_indices(failed) if 0 <= i < len(spec["features"])))
    if not idx:
        return None, []
    new = copy.deepcopy(spec)
    body = dc.extent([f for f in new["features"] if f.get("mode") != "cut"])
    notes, drop = [], set()
    for i in idx:
        f = new["features"][i]
        if f.get("mode") == "cut" and i not in tried and _grow_cut(f, body):
            notes.append(f"özellik {i + 1}: dış yüzle çakışan kesim {GROW} mm uzatıldı")
            tried.add(i)
        else:
            drop.add(i)
            notes.append(f"özellik {i + 1} ({f['op']}) kurulamadı, çıkarıldı")
    new["features"] = [f for k, f in enumerate(new["features"]) if k not in drop]
    if not any(f.get("mode") != "cut" for f in new["features"]):
        return None, notes + ["gövde kalmadı, düzeltme durduruldu"]
    # dropped/moved features shift later indexes: map the 'tried' set to the new positions
    shift = {old: old - sum(1 for d in drop if d < old) for old in tried if old not in drop}
    tried.clear()
    tried.update(shift.values())
    new["bbox"] = dc.bbox(new["features"])
    return new, notes


# ---------------------------------------------------------------------------- denetim
def inspect(run_tool: Callable[[str, dict], dict], spec: dict | None) -> dict:
    """Kurulan parçayı ölçer: hatalı unsurlar, gövde sayısı ve (özellik listesi varsa) ölçü tablosu."""
    st = run_tool("get_model_state", {}) or {}
    rep: dict[str, Any] = {"bbox_mm": st.get("bbox_mm"), "solid_bodies": st.get("solid_bodies"),
                           "feature_errors": [e.get("feature") for e in st.get("feature_errors") or []],
                           "rows": [], "passed": None}
    if spec:
        try:
            checks = expected_checks(spec)
        except (KeyError, TypeError, ValueError):  # özellik listesi drawing_csg şemasında değil
            checks = []
        v = run_tool("verify_part", {"checks": checks}) if checks else {}
        v = v or {}
        if v.get("ok"):
            rep["rows"], rep["passed"], rep["summary"] = v.get("rows") or [], v.get("passed"), v.get("summary")
    return rep


def problems(build: dict, rep: dict) -> list[str]:
    out = [f"kurulamadı: {s}" for s in build.get("failed") or []]
    out += [f"hatalı unsur: {n}" for n in rep.get("feature_errors") or []]
    if (rep.get("solid_bodies") or 1) > 1:
        out.append(f"{rep['solid_bodies']} ayrı gövde oluştu (parçalar birbirine değmiyor olabilir)")
    out += [f"{r.get('id')} {r.get('what')}: beklenen {r.get('nominal')}, ölçülen {r.get('measured')}"
            for r in rep.get("rows") or [] if r.get("result") not in (None, "GEÇTİ")]
    return out


# ---------------------------------------------------------------------------- döngü
def build_verified(agent, spec: dict, title: str, max_rounds: int = 3,
                   run_tool: Callable[[str, dict], dict] | None = None) -> dict:
    """Özellik listesini kurar, ölçer, kurulamayan kesimleri düzelterek en çok max_rounds tur dener."""
    if run_tool is None:
        from .sw_tools import BRIDGE
        run_tool = BRIDGE.run_tool
    log = lambda t: agent.emit({"type": "log", "text": t})  # noqa: E731
    try:
        for w in preflight(spec):
            log("⚠ Ön kontrol: " + w)
        spec, notes = drop_dead_cuts(spec)
    except (KeyError, TypeError, ValueError):
        notes = []  # şema dışı liste: build_part kendisi normalize eder
    if notes:
        log("🛠 Düzeltme: " + "; ".join(notes))
    tried: set[int] = set()
    history = []
    cur = spec
    res: dict = {}
    rep: dict = {}
    for rnd in range(1, max_rounds + 1):
        res = agent.run_plan([("build_part", {"spec": cur})], title, quiet=True, done_event=False)
        build = (res.get("results") or [{}])[0] or {}
        if not build.get("ok") and not build.get("steps"):
            history.append({"round": rnd, "problems": [build.get("error") or res.get("error") or "kurulamadı"]})
            break
        rep = inspect(run_tool, cur)
        probs = problems(build, rep)
        history.append({"round": rnd, "problems": probs})
        if not probs:
            log(f"✅ Tur {rnd}: ölçüler tutuyor ({rep.get('summary') or 'sorun yok'})")
            break
        log(f"🔎 Tur {rnd}: " + "; ".join(probs[:6]))
        if rnd == max_rounds:
            break
        patched, pn = heal_patch(cur, build.get("failed") or [], tried)
        if patched is None:
            notes += pn
            break  # yalnız ölçü farkı: okuma hatası olabilir, kullanıcıya bırak
        notes += pn
        log("🛠 Düzeltme: " + "; ".join(pn))
        doc = run_tool("get_active_doc_info", {}) or {}
        if doc.get("title"):
            run_tool("close_documents", {"titles": [doc["title"]]})
        cur = patched
    last = history[-1]["problems"] if history else []
    return {"ok": bool(res.get("ok")), "spec": cur, "rounds": len(history), "history": history,
            "heal_notes": notes, "report": rep, "clean": not last, "remaining": last}


def report_text(out: dict) -> str:
    """Döngü sonucunun kısa Türkçe özeti (sohbete yazılır)."""
    rep = out.get("report") or {}
    lines = []
    if rep.get("rows"):
        lines.append("Ölçüm: " + ", ".join(
            f"{r.get('what')} {r.get('measured')} ({r.get('result')})" for r in rep["rows"][:8]))
    if out.get("heal_notes"):
        lines.append("Düzeltmeler: " + "; ".join(out["heal_notes"]))
    if out.get("remaining"):
        lines.append("Kalan sorunlar: " + "; ".join(out["remaining"][:6]))
    elif out.get("rounds", 0) > 1:
        lines.append(f"{out['rounds']}. turda sorunsuz kuruldu.")
    return "\n".join(lines)

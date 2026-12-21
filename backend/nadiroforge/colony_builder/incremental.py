"""Adım adım büyük montaj tasarımı (küçük yerel modeller için).

Model bütün ürünü aynı anda aklında tutamaz; burada her adımda yalnız önündeki TEK parçayı görür:
  1. İskelet ve alt montajlar en başta belirlenir (plan modeli; bulut seçiliyse güçlü model).
  2. Her alt montajın parça LİSTESİ çıkarılır (ad, adet, görev, kime bağlandığı) — konum yok.
  3. Parçalar sırayla tasarlanır (ayrıntı modeli; yerel model olabilir). Model yalnız şunları görür:
     ürün özeti, iskelet, bu parça ve DEĞDİĞİ 2-3 komşu parçanın dünya kutuları + bağlantı noktaları.
     Döndürdüğü: şablon/ölçü, her kopyanın dünya kutusu, kendi bağlantı noktaları (delik, oturma yüzü).
  4. Program denetler: adet, ölçü-kutu uyumu, komşuya değme, büyük parçaların iç içe geçmesi, dış ölçü,
     delik eksenlerinin hizası. Sorun varsa yalnız bu parça için en çok birkaç tur düzeltme istenir.
  5. Sonuç proje veritabanına (project_tree.json) yazılır; yarıda kalırsa kaldığı parçadan sürer.
Konumlar bu adımda kesinleştiği için sonradan yapay zekâ yerleşimi gerekmez (meta.placed = True).
"""
from __future__ import annotations

import json
import math
import re
from typing import Callable

from . import knowledge as K
from . import layout, placement, templates
from . import tree as T

LLM = Callable[[list[dict], int], str]
TOUCH = 1.5  # mm: bu kadar yakın kutular değiyor sayılır

PARTS = """Sen bir makine tasarım mimarısın. Kod YAZMA, yalnız JSON döndür.
Ürün: {prompt}
Ortak iskelet: {skeleton}
Ürünün dış ölçüsü (X, Y, Z mm): {target}
Alt montaj {sub_id} "{sub_name}": {sub_desc}
Başka alt montajlarda ZATEN listelenmiş parçalar (bunları TEKRAR YAZMA; bağlanıyorsan connects_to'da id'lerini kullan):
{existing}
Bu alt montajın kendine ait parça LİSTESİNİ çıkar (konum verme). Bu alt montaja ait yeni parça yoksa boş liste ver. Montaj sırasına göre yaz: önce taşıyan parça, sonra ona
bağlananlar. JSON: {{"parts": [{{"id": "{sub_id}_PRT001", "name": "...", "type": "part" | "standard_part",
 "qty": adet, "description": "şekil ve görev", "connects_to": ["bağlandığı parça id'leri"],
 "template": {{"kind": "plate|block|rect_tube|tube|shaft|disc|bolt|csk_bolt|nut|washer|bearing|pillow_block|pin", ...ölçüler}},
 "bbox_mm": [x, y, z]}}]}}
Kurallar: kiriş/ayak/dikme gibi uzun taşıyıcılar dolu blok DEĞİL kutu profil (rect_tube: x, y, wall, length) ya da
boru olsun. Cıvatada d ve length, plakada x, y, z ver. Rulman yatağı için pillow_block (d = mil çapı) kullan,
rulman için bearing (d = mil çapı; dış ölçüler standarttan gelir). Mil: shaft (d, length).
{cards} Aynı parçadan çok varsa tek kayıt + qty. En çok {max_parts} kayıt."""

STEP = """Sen bir montaj tasarımcısısın. Kod YAZMA, yalnız JSON döndür. Bu adımda yalnız TEK parçayı yerleştir.
Ürün: {prompt}
Ortak iskelet: {skeleton}
Ürünün dış ölçüsü (X, Y, Z mm): {target}. Zemin Z=0, ürün X/Y'de orijinde merkezli.
Yerleştirilmiş komşu parçalar (dünya kutusu [x0, y0, z0, x1, y1, z1] ve bağlantı noktaları):
{neighbours}
Şimdiki parça: {pid} "{name}" ({qty} adet): {desc}
Önerilen şablon: {template}
JSON: {{"template": {{"kind": "...", ...ölçüler}}, "bbox_mm": [x, y, z],
 "boxes": [[x0, y0, z0, x1, y1, z1], ...],   // her kopya için dünya kutusu, tam {qty} adet
 "interfaces": [{{"name": "...", "kind": "hole|face", "pos": [x, y, z], "axis": [0, 0, 1], "d": çap,
                  "mates": "KOMSU_ID.arayuz_adi"}}]}}
Bu parça için mühendislik kuralları:
{cards}
Kurallar: kutunun kenarları parçanın üç ölçüsünün bir sıralaması olsun (parça döndürülerek yerleşir).
Dönel parçada (rulman, mil, yatak) ekseni, bağlandığı dönel parçanın ekseniyle AYNI doğruya koy.
Her kopya komşusuna DEĞSİN (yüzey yüzeye), büyük parçaların içine GİRMESİN. Cıvata/pul/somun bağladığı deliğin
ekseninde olsun (deliğin pos ve axis değerini kullan). Ürünün dış ölçüsünü aşma."""

FIX = """Bu yerleşimde sorunlar var:
{issues}
Önceki cevabın: {prev}
Yalnız bu parçayı düzelterek aynı JSON şemasıyla yeniden ver."""


class QuotaError(RuntimeError):
    """Bulut kotası/hız sınırı: parça başarısız sayılmaz, iş durur ve sonra kaldığı yerden sürer."""


def _quota(e: Exception) -> bool:
    t = str(e)
    return "429" in t or "RESOURCE_EXHAUSTED" in t or "quota" in t.lower()


def _json(text: str) -> dict:
    m = re.search(r"\{.*\}", re.sub(r"<think>.*?</think>", "", text or "", flags=re.S), re.S)
    if not m:
        return {}
    try:
        return json.loads(m.group(0))
    except ValueError:
        try:  # sondaki virgül vb. küçük bozukluklar
            return json.loads(re.sub(r",\s*([}\]])", r"\1", m.group(0)))
        except ValueError:
            return {}


def local_bounds_of(tpl: dict | None, bbox: list | None) -> tuple[list, list[float]] | None:
    """Şablonun yerel sınırı [lo, hi] ve ölçüsü. Kural: X/Y merkezli, taban Z=0 (cıvatada baş -Z tarafında)."""
    size = None
    kind = str((tpl or {}).get("kind", "")).lower()
    if tpl and kind:
        try:
            size = templates.generate(tpl, bbox)[1]
        except (ValueError, TypeError, KeyError):
            size = None
    if size is None and bbox and len(bbox) >= 3:
        size = [abs(float(v)) for v in bbox[:3]]
    if not size or min(size) <= 0:
        return None
    x, y, z = size
    if kind == "bolt":  # baş altı Z=0, baş -Z'de
        d = float(tpl.get("d") or 8)
        kh = templates._m(d)[1]
        return [[-x / 2, -y / 2, -kh], [x / 2, y / 2, z - kh]], size
    return [[-x / 2, -y / 2, 0.0], [x / 2, y / 2, z]], size


def _box(b) -> tuple[list[float], list[float]] | None:
    try:
        v = [float(q) for q in b[:6]]
    except (TypeError, ValueError):
        return None
    lo = [min(v[i], v[i + 3]) for i in range(3)]
    hi = [max(v[i], v[i + 3]) for i in range(3)]
    return lo, hi


def _gap(a, b) -> float:
    d = [max(0.0, a[0][i] - b[1][i], b[0][i] - a[1][i]) for i in range(3)]
    return math.sqrt(sum(x * x for x in d))


def _overlap(a, b) -> float:
    ov = [min(a[1][i], b[1][i]) - max(a[0][i], b[0][i]) for i in range(3)]
    return math.prod(ov) if min(ov) > 0.5 else 0.0


def _vol(a) -> float:
    return math.prod(max(a[1][i] - a[0][i], 0.1) for i in range(3))


def _line_dist(p, q, axis) -> float:
    """p noktasının q'dan geçen axis doğrultusundaki doğruya uzaklığı."""
    n = math.sqrt(sum(a * a for a in axis)) or 1.0
    u = [a / n for a in axis]
    w = [p[i] - q[i] for i in range(3)]
    t = sum(w[i] * u[i] for i in range(3))
    return math.sqrt(max(0.0, sum(x * x for x in w) - t * t))


# ------------------------------------------------------------------ dönel parçalar: eksen ve çap kuralları
ROT_KINDS = ("bearing", "shaft", "pillow_block", "tube", "disc", "pin")
FAMILY = ("bearing", "shaft", "pillow_block")  # eş eksenlilik kuralı uygulanan aile


def rot_info(tpl: dict | None) -> dict | None:
    """Dönel parçanın türü, delik/dış çapı ve yerel ekseni (nokta, yön)."""
    if not isinstance(tpl, dict):
        return None
    k = str(tpl.get("kind", "")).lower()
    if k not in ROT_KINDS:
        return None
    try:
        if k == "bearing":
            return {"kind": k, "bore": float(tpl.get("d") or 20), "od": float(tpl.get("D") or 47), "p": [0, 0, 0], "u": [0, 0, 1]}
        if k == "pillow_block":
            q = K.pillow_dims(tpl)
            return {"kind": k, "bore": q["D"], "shaft": q["d"], "od": q["D"] + 2 * q["wall"], "p": [0, 0, q["H"]], "u": [1, 0, 0]}
        d = float(tpl.get("d") or tpl.get("od") or 20)
        return {"kind": k, "bore": float(tpl.get("id") or tpl.get("bore") or 0), "od": d, "p": [0, 0, 0], "u": [0, 0, 1]}
    except (TypeError, ValueError):
        return None


def world_axes(info: dict, bounds: list, boxes: list) -> list[list]:
    """Her kopyanın dünya ekseni [nokta, yön]: kutudan bulunan konum/dönüşle."""
    out = []
    for b in boxes:
        v, _e = placement.fit(bounds, [float(q) for q in b[:6]] + ([b[6]] if len(b) > 6 else []))
        R = layout._rot(v[3], v[4], v[5])
        p = [v[i] + sum(R[i][k] * info["p"][k] for k in range(3)) for i in range(3)]
        u = [sum(R[i][k] * info["u"][k] for k in range(3)) for i in range(3)]
        out.append([[round(x, 3) for x in p], [round(x, 4) for x in u]])
    return out


def _coaxial(a, b, tol: float = 0.5) -> bool:
    dot = abs(sum(x * y for x, y in zip(a[1], b[1])))
    return dot > 0.999 and _line_dist(b[0], a[0], a[1]) <= tol


def _axial_span(box, u) -> tuple[float, float]:
    i = max(range(3), key=lambda k: abs(u[k]))
    return box[0][i], box[1][i]


def rot_issues(n: dict, info: dict, axes: list, bx: list, placed: list[dict], linked: set, has_shaft: bool) -> list[str]:
    """Rulman/mil/yatak kuralları: bağlı ve değen dönel parçalar eş eksenli; çaplar eşleşir; rulman milin üzerinde."""
    out: list[str] = []
    if info["kind"] not in FAMILY:
        return out
    name = n.get("name") or n["id"]
    if has_shaft and info["kind"] in ("bearing", "pillow_block") and len(axes) > 1:
        if not all(_coaxial(axes[0], a, 1.0) for a in axes[1:]):
            out.append(f"{name} kopyaları aynı mil üzerinde olmalı: eksenleri tek doğruda (eş eksenli) değil")
    fam = {p["id"]: p for p in placed if p.get("rot") and p["rot"]["kind"] in FAMILY and p["id"] in linked}
    for pid, p in fam.items():
        if not any(_gap(b, q["box"]) <= TOUCH for b in bx for q in placed if q["id"] == pid):
            out.append(f"{name}, bağlı olduğu {p['name']} ile temas etmiyor (yerine oturmamış)")
    for p in placed:
        pi = p.get("rot")
        if not pi or pi["kind"] not in FAMILY or not p.get("axis"):
            continue
        for i, (ax, b) in enumerate(zip(axes, bx)):
            touch = _gap(b, p["box"]) <= TOUCH
            if not touch or (p["id"] not in linked and _overlap(b, p["box"]) <= 0):
                continue
            if not _coaxial(ax, p["axis"]):
                out.append(f"{name} kopya {i + 1}, {p['name']} ile eş eksenli değil (ekseni aynı doğruda olmalı; "
                           f"{p['name']} ekseni {p['axis'][0]} noktasından {p['axis'][1]} yönünde)")
                break
            pair = {info["kind"], pi["kind"]}
            me, other = info, pi
            if pair == {"bearing", "shaft"}:
                br, sh = (me, other) if me["kind"] == "bearing" else (other, me)
                if abs(br["bore"] - sh["od"]) > 0.05:
                    out.append(f"rulman iç çapı {br['bore']:g} mm, mil Ø{sh['od']:g}: eşit olmalı "
                               f"(Ø{sh['od']:g} mil için {K.bearing_for(sh['od'])[0]})")
                bspan = _axial_span(b if me["kind"] == "bearing" else p["box"], ax[1])
                sspan = _axial_span(p["box"] if me["kind"] == "bearing" else b, ax[1])
                if bspan[0] < sspan[0] - 0.5 or bspan[1] > sspan[1] + 0.5:
                    out.append("rulman milin boyu dışında kalıyor: mil rulmanın içinden geçmeli")
            elif pair == {"bearing", "pillow_block"}:
                br, pb = (me, other) if me["kind"] == "bearing" else (other, me)
                if abs(br["od"] - pb["bore"]) > 0.05:
                    out.append(f"yatak gövdesi deliği {pb['bore']:g} mm, rulman dış çapı {br['od']:g}: eşit olmalı")
            elif pair == {"shaft", "pillow_block"}:
                sh, pb = (me, other) if me["kind"] == "shaft" else (other, me)
                if abs(sh["od"] - pb["shaft"]) > 0.05:
                    out.append(f"yatak gövdesi Ø{pb['shaft']:g} mil için, mil Ø{sh['od']:g}")
            break
    return out


# ------------------------------------------------------------------ kuralla yerleştirme (modele sormadan)
def _rot_to(local_u, world_u) -> list[float]:
    """local_u eksenini world_u'ya çeviren en sade dik dönüş açıları (rx, ry, rz)."""
    for R, ang in placement._ROTS.items():
        v = [sum(R[i][k] * local_u[k] for k in range(3)) for i in range(3)]
        if all(abs(a - b) < 1e-6 for a, b in zip(v, world_u)):
            return [float(x) for x in ang]
    return [0.0, 0.0, 0.0]


def _axis_of(info: dict, inst: list) -> list:
    R = layout._rot(inst[3], inst[4], inst[5])
    p = [inst[i] + sum(R[i][k] * info["p"][k] for k in range(3)) for i in range(3)]
    u = [sum(R[i][k] * info["u"][k] for k in range(3)) for i in range(3)]
    return [[round(x, 3) for x in p], [round(x, 4) for x in u]]


def inst_box(bounds: list, inst: list) -> list[float]:
    R = layout._rot(inst[3], inst[4], inst[5])
    lo, hi = bounds
    cs = [[inst[i] + sum(R[i][k] * c[k] for k in range(3)) for i in range(3)]
          for c in ([x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2]))]
    return [round(min(c[i] for c in cs), 3) for i in range(3)] + [round(max(c[i] for c in cs), 3) for i in range(3)]


def _unit(v):
    i = max(range(3), key=lambda k: abs(v[k]))
    return [1.0 if (k == i and v[k] > 0) else (-1.0 if k == i else 0.0) for k in range(3)]


def _nodes_kind(tree: dict, kind: str) -> list[dict]:
    return [x for x in tree["nodes"] if T.is_leaf(x) and (x.get("spec") or {}).get("design") == "done"
            and str(((x.get("spec") or {}).get("template") or {}).get("kind", "")).lower() == kind]


def _support(tree: dict, n: dict) -> tuple[dict, list] | None:
    """Parçanın oturacağı plaka: bağlı olduğu, yoksa en büyük yerleşmiş plaka (düğüm, dünya kutusu)."""
    want = {str(c) for c in (n.get("spec") or {}).get("connects_to") or []}
    plates = _nodes_kind(tree, "plate")
    pick = [x for x in plates if x["id"] in want] or plates
    if not pick:
        return None
    x = max(pick, key=lambda q: math.prod(float(v) for v in (q["spec"].get("bbox_mm") or [1, 1, 1])[:2]))
    b = (x["spec"].get("world_boxes") or [None])[0]
    return (x, b) if b else None


def snap(tree: dict, n: dict, tpl: dict, qty: int) -> list[list[float]] | None:
    """Kuralı belli parçaları program yerleştirir: yatak gövdesi plakaya, rulman gövdeye, mil rulmanlara,
    gövde cıvata/pul/somunları gövde deliklerine. Uygulanamazsa None (modele sorulur)."""
    kind = str((tpl or {}).get("kind", "")).lower()
    name = str(n.get("name") or "").lower()
    if kind == "pillow_block":
        sup = _support(tree, n)
        if not sup:
            return None
        b = sup[1]
        bolts = [x for x in tree["nodes"] if T.is_leaf(x)
                 and str(((x.get("spec") or {}).get("template") or {}).get("kind", "")).lower() == "bolt"]
        if bolts and not tpl.get("bolt"):  # gövde delikleri ürünün cıvatasına göre (ör. M10 -> Ø11)
            try:
                tpl["bolt"] = float(bolts[0]["spec"]["template"].get("d") or 0) or None
            except (TypeError, ValueError):
                pass
        q = K.pillow_dims(tpl)
        b = _fit_plate(tree, sup[0], q)
        along = 0 if (b[3] - b[0]) >= (b[4] - b[1]) else 1  # mil plakanın uzun kenarı boyunca
        u = [1.0, 0, 0] if along == 0 else [0, 1.0, 0]
        ang = _rot_to([1, 0, 0], u)
        c = [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2]
        span = (b[3 + along] - b[along]) - q["W"] - 20  # kenarlardan 10 mm içeride
        shafts = [x for x in tree["nodes"] if T.is_leaf(x)
                  and str(((x.get("spec") or {}).get("template") or {}).get("kind", "")).lower() == "shaft"]
        if shafts:
            try:
                span = min(span, float(shafts[0]["spec"]["template"].get("length") or span) - q["W"] - 40)
            except (TypeError, ValueError):
                pass
        out = []
        for i in range(qty):
            off = 0.0 if qty == 1 else -span / 2 + span * i / (qty - 1)
            p = [c[0], c[1]]
            p[along] += off
            out.append([round(p[0], 3), round(p[1], 3), b[5], *ang])
        return out
    if kind == "bearing":
        pbs = [(x, a) for x in _nodes_kind(tree, "pillow_block") for a in (x["spec"].get("world_axes") or [])]
        if not pbs:
            return None
        B = float(tpl.get("B") or 15)
        out = []
        for x, (pt, u) in pbs:
            u = _unit(u)
            out.append([*(round(pt[i] - u[i] * B / 2, 3) for i in range(3)), *_rot_to([0, 0, 1], u)])
        if out and len(out) != qty:  # her gövdeye bir rulman
            n["spec"]["qty"] = len(out)
        return out or None
    if kind == "shaft":
        axes = [a for k in ("bearing", "pillow_block") for x in _nodes_kind(tree, k) for a in (x["spec"].get("world_axes") or [])]
        if not axes or qty != 1:
            return None
        u = _unit(axes[0][1])
        i = u.index(next(v for v in u if v))
        u = [abs(v) for v in u]
        mid = sum(a[0][i] for a in axes) / len(axes)
        L = float(tpl.get("length") or 300)
        base = list(axes[0][0])
        base[i] = mid - L / 2
        return [[*(round(v, 3) for v in base), *_rot_to([0, 0, 1], u)]]
    if kind in ("bolt", "washer", "nut") and re.search(r"m\d|cıvata|civata|bolt|pul|washer|somun|nut", name + kind):
        pbs = [(x, inst) for x in _nodes_kind(tree, "pillow_block") for inst in x.get("instances") or []]
        sup = _support(tree, n)
        if not pbs or not sup:
            return None
        want = {str(c) for c in (n.get("spec") or {}).get("connects_to") or []}
        if want and not want & {x["id"] for x, _ in pbs} | {sup[0]["id"]}:
            return None
        pts = []
        for x, inst in pbs:
            q = K.pillow_dims(x["spec"]["template"])
            R = layout._rot(inst[3], inst[4], inst[5])
            for sy in (1, -1):
                loc = [0, sy * q["pitch"] / 2, 0]
                pts.append(([inst[i] + sum(R[i][k] * loc[k] for k in range(3)) for i in range(3)], q))
        if not pts:
            return None
        if len(pts) != qty:  # gövdenin her deliğine bir cıvata/pul/somun
            n["spec"]["qty"] = len(pts)
        b = sup[1]
        if kind == "bolt":  # boy: pul + gövde tabanı + plaka + somun + 2 diş
            q0 = pts[0][1]
            tpl["d"] = q0["bolt"]
            tpl["length"] = K.bolt_length(K.near(K.WASHER, q0["bolt"])[2] + q0["base"] + (b[5] - b[2]), q0["bolt"])
        elif kind in ("washer", "nut"):
            tpl["d"] = pts[0][1]["bolt"]
        out = []
        for (w, q) in pts:
            wh = K.near(K.WASHER, q["bolt"])[2]
            if kind == "bolt":
                out.append([w[0], w[1], b[5] + q["base"] + wh, 180.0, 0.0, 0.0])  # baş üstte, gövde aşağı
            elif kind == "washer":
                out.append([w[0], w[1], b[5] + q["base"], 0.0, 0.0, 0.0])
            else:
                out.append([w[0], w[1], b[2] - K.near(K.NUT, q["bolt"])[0], 0.0, 0.0, 0.0])  # plakanın altında
        _drill(sup[0], [p for p, _ in pts], pts[0][1]["hole"])
        return out
    return None


def _shaft_len(tree: dict) -> float | None:
    for x in tree["nodes"]:
        t = (x.get("spec") or {}).get("template") or {}
        if T.is_leaf(x) and str(t.get("kind", "")).lower() == "shaft":
            try:
                return float(t.get("length") or 0) or None
            except (TypeError, ValueError):
                return None
    return None


def _fit_plate(tree: dict, plate: dict, q: dict) -> list:
    """Taban plakası yatakları taşıyacak boyda olsun: mil boyunca en az milin %80'i, enine gövde tabanı + 20 mm."""
    s = plate["spec"]
    tpl = s.get("template") or {}
    b = s["world_boxes"][0]
    sl = _shaft_len(tree)
    lx, ly = b[3] - b[0], b[4] - b[1]
    along = 0 if lx >= ly else 1
    need_a = math.ceil(max(sl * 0.8 if sl else 0, 2 * q["W"] + 60) / 10) * 10
    need_c = math.ceil((q["L"] + 20) / 10) * 10
    nl = [lx, ly]
    nl[along] = max(nl[along], need_a)
    nl[1 - along] = max(nl[1 - along], need_c)
    if [round(v, 1) for v in nl] == [round(lx, 1), round(ly, 1)]:
        return b
    inst = (plate.get("instances") or [[0] * 6])[0]
    swap = abs(layout._rot(inst[3], inst[4], inst[5])[0][0]) < 0.5  # plaka 90° dönükse yerel x <-> dünya y
    tpl["x"], tpl["y"] = (nl[1], nl[0]) if swap else (nl[0], nl[1])
    s["template"] = tpl
    c = [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2]
    nb = [c[0] - nl[0] / 2, c[1] - nl[1] / 2, b[2], c[0] + nl[0] / 2, c[1] + nl[1] / 2, b[5]]
    s["world_boxes"] = [[round(v, 2) for v in nb]]
    s["bbox_mm"] = [tpl["x"], tpl["y"], b[5] - b[2]]
    return nb


def _drill(plate: dict, pts: list, d: float) -> None:
    """Cıvataların geçtiği yerlere plakada geçiş deliği (yerel koordinatta)."""
    tpl = plate["spec"].get("template") or {}
    inst = (plate.get("instances") or [[0, 0, 0, 0, 0, 0]])[0]
    R = layout._rot(inst[3], inst[4], inst[5])
    have = [tuple(h) for h in tpl.get("holes") or []]
    for w in pts:
        v = [w[i] - inst[i] for i in range(3)]
        loc = [sum(R[k][i] * v[k] for k in range(3)) for i in range(3)]  # R^T
        h = (round(loc[0], 2), round(loc[1], 2))
        if h not in have:
            have.append(h)
    tpl["holes"] = [list(h) for h in have]
    tpl["hole_d"] = d
    plate["spec"]["template"] = tpl
    plate["status"] = "pending"  # plaka delikleriyle yeniden modellensin


def _small(n: dict, size: list[float]) -> bool:
    return n.get("type") == "standard_part" or T.category(n) == "baglanti" or min(size) < 8


def check(n: dict, qty: int, size: list[float], boxes: list, placed: list[dict], target, interfaces: list,
          ifaces_all: dict, tpl: dict | None = None, bounds: list | None = None, has_shaft: bool = False) -> list[str]:
    """Tek parçanın yerleşim denetimi. placed: [{id, box, small, rot, axis}]"""
    issues: list[str] = []
    info = rot_info(tpl)
    linked = {str(c) for c in (n.get("spec") or {}).get("connects_to") or []} | {
        p["id"] for p in placed if n["id"] in (p.get("links") or ())}
    bx = [b for b in (_box(b) for b in boxes or []) if b]
    if len(bx) != qty:
        issues.append(f"{qty} kutu olmalı, {len(bx)} verildi")
    want = sorted(size)
    small = _small(n, size)
    for i, b in enumerate(bx if not small else []):  # cıvata/pul: kutunun yeri yeter, ölçüyü şablon bilir
        got = sorted(b[1][k] - b[0][k] for k in range(3))
        if any(abs(g - w) > max(1.0, 0.03 * w) for g, w in zip(got, want)):
            issues.append(f"kutu {i + 1} ölçüsü {[round(g) for g in got]}, parçanın ölçüsü {[round(w) for w in want]} "
                          "(kenarlar parçanın ölçülerinin bir sıralaması olmalı)")
            break
    if target:
        try:
            tx, ty, tz = [float(t) for t in target[:3]]
            if want[-1] > max(tx, ty, tz) * 1.15:  # parçanın kendisi hedef ölçüden büyük: hedef yanlış, denetleme
                bx_t = []
            else:
                bx_t = bx
            for b in bx_t:
                if (b[0][0] < -tx / 2 * 1.15 - 5 or b[1][0] > tx / 2 * 1.15 + 5 or b[0][1] < -ty / 2 * 1.15 - 5
                        or b[1][1] > ty / 2 * 1.15 + 5 or b[1][2] > tz * 1.15 + 5):
                    issues.append(f"kutu ürünün dış ölçüsünün dışına taşıyor (X ±{tx / 2:g}, Y ±{ty / 2:g}, Z 0..{tz:g})")
                    break
        except (TypeError, ValueError):
            pass
    if any(b[0][2] < -1 for b in bx):
        issues.append("zeminin altına iniyor (Z < 0)")
    axes = world_axes(info, bounds, [list(b[0]) + list(b[1]) for b in bx]) if info and bounds and bx else []
    if info and axes:
        issues += rot_issues(n, info, axes, bx, placed, linked, has_shaft)
    if placed:
        for i, b in enumerate(bx):
            others = [p["box"] for p in placed] + bx[:i]
            if min(_gap(b, o) for o in others) > TOUCH:
                issues.append(f"kopya {i + 1} hiçbir parçaya değmiyor (boşlukta)")
                break
        if not small:
            for b in bx:
                for p in placed:
                    if p["small"] or p["id"] in linked:  # bağlı parçalar iç içe olabilir (rulman yatakta, mil rulmanda)
                        continue
                    if axes and p.get("axis") and any(_coaxial(a, p["axis"]) for a in axes):
                        continue  # eş eksenli dönel parçalar iç içe olabilir (mil yatağın içinden geçer)
                    if _overlap(b, p["box"]) > 0.05 * min(_vol(b), _vol(p["box"])):
                        issues.append(f"{p['id']} parçasının içine giriyor")
                        break
                else:
                    continue
                break
    for f in interfaces or []:
        ref = str(f.get("mates") or "")
        if not ref or ref not in ifaces_all or f.get("kind", "hole") != "hole":
            continue
        o = ifaces_all[ref]
        try:
            dist = _line_dist([float(v) for v in f["pos"]], [float(v) for v in o["pos"]], o.get("axis") or [0, 0, 1])
        except (KeyError, TypeError, ValueError):
            continue
        if dist > 1.0:
            issues.append(f"'{f.get('name')}' deliği {ref} ile hizalı değil ({dist:.1f} mm kaçık)")
        kind = str((tpl or {}).get("kind", "")).lower()
        if kind in ("bolt", "csk_bolt") and o.get("d"):
            try:
                need = K.clearance(float(tpl.get("d") or 8), "ince")
                if float(o["d"]) < need - 0.05:
                    issues.append(f"{ref} deliği Ø{float(o['d']):g}, M{float(tpl.get('d') or 8):g} için geçiş deliği "
                                  f"en az Ø{need:g} (ISO 273)")
            except (TypeError, ValueError):
                pass
    return issues[:8]


def _placed(tree: dict) -> list[dict]:
    out = []
    for n in tree["nodes"]:
        s = n.get("spec") or {}
        if T.is_leaf(n) and s.get("design") == "done":
            size = s.get("bbox_mm") or [10, 10, 10]
            info = rot_info(s.get("template"))
            axes = s.get("world_axes") or []
            for j, b in enumerate(s.get("world_boxes") or []):
                bb = _box(b)
                if bb:
                    out.append({"id": n["id"], "name": n.get("name"), "box": bb, "small": _small(n, size),
                                "links": [str(c) for c in s.get("connects_to") or []],
                                "rot": info, "axis": axes[j] if j < len(axes) else None})
    return out


def _ifaces(tree: dict) -> dict:
    out = {}
    for n in tree["nodes"]:
        for f in (n.get("spec") or {}).get("interfaces") or []:
            if isinstance(f, dict) and f.get("name"):
                out[f"{n['id']}.{f['name']}"] = f
    return out


def neighbours_for(tree: dict, n: dict, limit: int = 3) -> list[dict]:
    """Bağlandığı (connects_to) yerleşmiş parçalar; yoksa aynı alt montajda son yerleşenler + en büyük taşıyıcı."""
    done = [x for x in tree["nodes"] if T.is_leaf(x) and (x.get("spec") or {}).get("design") == "done"]
    want = [str(c) for c in (n.get("spec") or {}).get("connects_to") or []]
    picked = [x for x in done if x["id"] in want]
    if len(picked) < limit:
        same = [x for x in reversed(done) if x.get("parent_id") == n.get("parent_id") and x not in picked]
        picked += same[:limit - len(picked)]
    if done and len(picked) < limit:
        def vol(x):
            b = (x.get("spec") or {}).get("bbox_mm") or [0, 0, 0]
            return math.prod(float(v) for v in b[:3]) * len((x.get("spec") or {}).get("world_boxes") or [1])
        big = max(done, key=vol)
        if big not in picked:
            picked.append(big)
    out = []
    for x in picked[:limit + 1]:
        s = x.get("spec") or {}
        wb = s.get("world_boxes") or []
        out.append({"id": x["id"], "name": x.get("name"), "size_mm": s.get("bbox_mm"), "adet": len(wb),
                    "kutular": [[round(float(v), 1) for v in b[:6]] for b in wb[:6]],
                    "baglanti_noktalari": [{k: f.get(k) for k in ("name", "kind", "pos", "axis", "d")}
                                           for f in (s.get("interfaces") or [])[:10] if isinstance(f, dict)]})
    return out


def list_parts(tree: dict, llm: LLM, sub: dict, max_parts: int = 20) -> list[dict]:
    meta = tree["project_meta"]
    got = _json(llm([{"role": "user", "content": PARTS.format(
        prompt=meta.get("prompt", "")[:1500], skeleton=json.dumps(tree["master_skeleton"], ensure_ascii=False)[:1200],
        target=meta.get("target_dims_mm") or "-", sub_id=sub["id"], sub_name=sub.get("name"),
        sub_desc=sub.get("description", ""), max_parts=max_parts,
        cards=K.cards_for(meta.get("prompt"), sub.get("name"), sub.get("description")),
        existing="\n".join(f"- {x['id']} {x.get('name')} ({(x.get('spec') or {}).get('qty', 1)} adet)"
                           for x in tree["nodes"] if T.is_leaf(x)) or "(yok)")}], 4096))
    seen = {_key(x.get("name")) for x in tree["nodes"] if T.is_leaf(x)}
    out = []
    for i, p in enumerate(got.get("parts") or [], 1):
        if not isinstance(p, dict) or _key(p.get("name")) in seen:  # başka alt montajda zaten var
            continue
        seen.add(_key(p.get("name")))
        qty = int(_num(p.get("qty"), 1))
        spec = {"description": p.get("description", ""), "template": p.get("template") if isinstance(p.get("template"), dict) else None,
                "bbox_mm": p.get("bbox_mm"), "connects_to": p.get("connects_to") or [], "qty": max(1, min(qty, 500)),
                "design": "pending", "material": p.get("material", "")}
        out.append({"id": p.get("id") or f"{sub['id']}_PRT{i:03d}", "parent_id": sub["id"],
                    "name": p.get("name") or f"Parça {i}", "type": p.get("type") if p.get("type") in ("part", "standard_part") else "part",
                    "instances": [T.IDENT], "spec": {k: v for k, v in spec.items() if v is not None}})
    return out[:max_parts]


def _key(name) -> str:
    return re.sub(r"[^a-z0-9]", "", T.slug(str(name or "")).lower())


def _num(v, default):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def design_part(tree: dict, n: dict, llm: LLM, log: Callable[[str], None], rounds: int = 3) -> bool:
    """Tek parçayı yerleştirir; denetimden geçerse (ya da en iyi denemeyle) düğüme yazar."""
    s = n.setdefault("spec", {})
    qty = int(s.get("qty") or len(n.get("instances") or [1]) or 1)
    meta = tree["project_meta"]
    nb = neighbours_for(tree, n)
    msgs = [{"role": "user", "content": STEP.format(
        prompt=meta.get("prompt", "")[:1200], skeleton=json.dumps(tree["master_skeleton"], ensure_ascii=False)[:1000],
        target=meta.get("target_dims_mm") or "-", neighbours=json.dumps(nb, ensure_ascii=False)[:5000] if nb else "(yok: ilk parça)",
        pid=n["id"], name=n.get("name"), qty=qty, desc=s.get("description", ""),
        template=json.dumps(K.complete(s.get("template")) or {"bbox_mm": s.get("bbox_mm")}, ensure_ascii=False),
        cards=K.cards_for(n.get("name"), s.get("description"), (s.get("template") or {}).get("kind")) or "-")}]
    tpl0 = K.complete(s.get("template"))
    lb0 = local_bounds_of(tpl0, s.get("bbox_mm")) if tpl0 else None
    snapped = snap(tree, n, tpl0, qty) if lb0 else None  # tpl0'yu (cıvata boyu gibi) güncelleyebilir
    if snapped:
        lb0 = local_bounds_of(tpl0, None) or lb0
        n["instances"] = snapped
        s["template"] = tpl0
        s["bbox_mm"] = [round(float(v), 3) for v in lb0[1]]
        s["world_boxes"] = [inst_box(lb0[0], v) for v in snapped]
        info = rot_info(tpl0)
        if info:
            s["world_axes"] = [_axis_of(info, v) for v in snapped]
        s["design"] = "done"
        s["design_issues"] = []
        s["placed_by"] = "kural"
        log(f"{n['id']} {n.get('name')}: mühendislik kuralıyla yerleştirildi")
        return True
    placed = _placed(tree)
    has_shaft = any(str(((x.get("spec") or {}).get("template") or {}).get("kind", "")).lower() == "shaft"
                    for x in tree["nodes"] if T.is_leaf(x))
    ifaces_all = _ifaces(tree)
    best = None
    for r in range(rounds):
        try:
            txt = llm(msgs, 4096)
        except Exception as e:  # noqa: BLE001
            if _quota(e):
                raise QuotaError(str(e)[:200]) from e
            log(f"{n['id']}: model yanıt vermedi ({str(e)[:120]})")
            continue
        got = _json(txt)
        tpl = K.complete(got.get("template") if isinstance(got.get("template"), dict) else s.get("template"))
        lb = local_bounds_of(tpl, got.get("bbox_mm") or s.get("bbox_mm"))
        if lb is None:
            issues = ["şablon ya da bbox_mm eksik"]
        else:
            issues = check(n, qty, lb[1], got.get("boxes") or [], placed, meta.get("target_dims_mm"),
                           got.get("interfaces") or [], ifaces_all, tpl, lb[0], has_shaft)
        if lb is not None and (best is None or len(issues) < len(best[0])):
            best = (issues, got, tpl, lb)
        if not issues:
            break
        log(f"{n['id']} {n.get('name')}: tur {r + 1} sorun: " + "; ".join(issues[:3]))
        msgs = msgs[:1] + [{"role": "assistant", "content": json.dumps(got, ensure_ascii=False)[:4000]},
                           {"role": "user", "content": FIX.format(issues="\n".join(f"- {i}" for i in issues),
                                                                  prev=json.dumps(got, ensure_ascii=False)[:3000])}]
    if best is None:
        s["design"] = "failed"
        s["design_issues"] = ["model kullanılabilir cevap vermedi"]
        return False
    issues, got, tpl, (bounds, size) = best
    boxes = [b for b in (got.get("boxes") or []) if _box(b)][:max(qty, 1)]
    inst = []
    for b in boxes:
        v, _err = placement.fit(bounds, [float(q) for q in b[:6]])
        inst.append(v)
    if not inst:
        s["design"] = "failed"
        s["design_issues"] = issues or ["kutu yok"]
        return False
    n["instances"] = inst
    if tpl:
        s["template"] = tpl
    s["bbox_mm"] = [round(float(v), 3) for v in size]
    s["world_boxes"] = [[round(float(q), 2) for q in b[:6]] for b in boxes]
    info = rot_info(tpl)
    if info:
        s["world_axes"] = world_axes(info, bounds, boxes)
    s["interfaces"] = [f for f in (got.get("interfaces") or []) if isinstance(f, dict)][:20]
    s["design"] = "done"
    s["design_issues"] = issues
    return not issues


def _paused(tree: dict, log, save) -> dict:
    log("⏸ Bulut modelinin kotası doldu (ücretsiz planda günlük istek sınırı). Proje kaydedildi; kota açılınca "
        "'Devam' ile kaldığı parçadan sürer. Ayarlar'dan parça ayrıntısını yerel modele verirseniz kota daha az harcanır.")
    tree["project_meta"]["status"] = "paused"
    tree["project_meta"]["last_error"] = "Bulut kotası doldu; kaldığı yerden devam edilebilir."
    save(tree)
    return tree


def _leaf_kind(x: dict) -> str:
    return str(((x.get("spec") or {}).get("template") or {}).get("kind", "")).lower()


def complete_bom(tree: dict) -> list[str]:
    """Eksik standart parçaları kuralla ekler: yatak gövdesinde rulman, plakadan geçen cıvatada pul ve somun."""
    notes: list[str] = []
    leaves = [x for x in tree["nodes"] if T.is_leaf(x)]
    pend = lambda x: (x.get("spec") or {}).get("design") == "pending"  # noqa: E731
    pbs = [x for x in leaves if _leaf_kind(x) == "pillow_block" and pend(x)]
    if not pbs:
        return notes
    shafts = [x for x in leaves if _leaf_kind(x) == "shaft"]
    if shafts:  # tek mil: tek bir yatak gövdesi kalemi (en az 2 adet) ve ona eşit adet rulman
        keep = max(pbs, key=lambda x: int((x.get("spec") or {}).get("qty") or 1))
        drop = {x["id"] for x in pbs if x is not keep}
        qty = max(2, sum(int((x.get("spec") or {}).get("qty") or 1) for x in pbs) if len(pbs) > 1 else
                  int(keep["spec"].get("qty") or 1))
        qty = min(qty, 2 * len(shafts)) if len(shafts) == 1 else qty
        keep["spec"]["qty"] = qty
        brs = [x for x in leaves if _leaf_kind(x) == "bearing" and pend(x)]
        if brs:
            bk = brs[0]
            bk["spec"]["qty"] = qty
            drop |= {x["id"] for x in brs[1:]}
        if drop:
            tree["nodes"] = [x for x in tree["nodes"] if x["id"] not in drop]
            notes.append(f"tekrar eden yatak gövdesi/rulman kalemleri birleştirildi ({', '.join(sorted(drop))})")
        leaves = [x for x in tree["nodes"] if T.is_leaf(x)]
        pbs = [keep]
    parent = pbs[0].get("parent_id")
    qty_pb = sum(int((x.get("spec") or {}).get("qty") or 1) for x in pbs)

    def add(pid, name, tpl, qty, links):
        tree["nodes"].append({"id": pid, "parent_id": parent, "name": name, "type": "standard_part",
                              "instances": [T.IDENT], "spec": {"template": tpl, "qty": qty, "design": "pending",
                                                               "connects_to": links, "description": name}})
        notes.append(f"{name} x{qty} eklendi")
    have = {x["id"] for x in tree["nodes"]}

    def nid(base):
        i, out = 1, base
        while out in have:
            i += 1
            out = f"{base}{i}"
        have.add(out)
        return out
    if not any(_leaf_kind(x) == "bearing" for x in leaves):
        d = float((pbs[0]["spec"].get("template") or {}).get("d") or 25)
        code, (bd, D, B) = K.bearing_for(d)
        add(nid("KRL_RULMAN"), f"Rulman {code}", {"kind": "bearing", "d": bd, "D": D, "B": B}, qty_pb, [pbs[0]["id"]])
    bolts = [x for x in leaves if _leaf_kind(x) == "bolt"]
    if bolts:
        d = float((bolts[0]["spec"].get("template") or {}).get("d") or 10)
        nb = int((bolts[0]["spec"].get("qty")) or 2 * qty_pb)
    else:
        d = K.pillow_dims(pbs[0]["spec"].get("template") or {})["bolt"]
        nb = 2 * qty_pb
        add(nid("KRL_CIVATA"), f"Altıgen cıvata M{d:g}", {"kind": "bolt", "d": d, "length": 40}, nb, [pbs[0]["id"]])
    if not any(_leaf_kind(x) == "washer" for x in leaves):
        add(nid("KRL_PUL"), f"Pul M{d:g}", {"kind": "washer", "d": d}, nb, [pbs[0]["id"]])
    if not any(_leaf_kind(x) == "nut" for x in leaves):
        add(nid("KRL_SOMUN"), f"Somun M{d:g}", {"kind": "nut", "d": d}, nb, [pbs[0]["id"]])
    if notes:
        new, _ = T.normalize(tree)
        tree.clear()
        tree.update(new)
    return notes


def _order(n: dict) -> int:
    k = str(((n.get("spec") or {}).get("template") or {}).get("kind", "")).lower()
    if k in ("pillow_block",):
        return 1
    if k == "bearing":
        return 2
    if k == "shaft":
        return 3
    if k in ("bolt", "csk_bolt", "nut", "washer", "pin") or n.get("type") == "standard_part":
        return 5
    if k == "plate":  # taban/plaka önce: gövdeler ona oturur
        return 0
    if k in ("rect_tube", "block", "tube") and not n.get("spec", {}).get("connects_to"):
        return 0
    return 4


def run(tree: dict, plan_llm: LLM, detail_llm: LLM, log: Callable[[str], None], save: Callable[[dict], None],
        max_parts: int = 20, should_stop: Callable[[], bool] = lambda: False) -> dict:
    """Alt montajların parça listelerini çıkarır, sonra parçaları tek tek yerleştirir. Her adımda kaydeder."""
    for sid in [x["id"] for x in tree["nodes"] if x["type"] == "sub_assembly" and not x.get("expanded")]:
        if should_stop():
            return tree
        sub = T.node(tree, sid)  # normalize yeni kopya üretebilir: düğümü güncel ağaçtan al
        log(f"Mimar: {sub.get('name')} parça listesi çıkarılıyor")
        try:
            parts = list_parts(tree, plan_llm, sub, max_parts)
        except Exception as e:  # noqa: BLE001
            if not _quota(e):
                raise
            return _paused(tree, log, save)
        have = {x["id"] for x in tree["nodes"]}
        for p in parts:
            while p["id"] in have:
                p["id"] += "_b"
            have.add(p["id"])
            tree["nodes"].append(p)
        sub["expanded"] = True
        if not parts:  # parçası kalmayan (hepsi başka alt montajda olan) alt montaj ağaçtan çıkar
            tree["nodes"] = [x for x in tree["nodes"] if x["id"] != sub["id"]]
            log(f"Mimar: {sub.get('name')} yeni parça içermiyor, birleştirildi")
        sub["instances"] = [T.IDENT]  # konumlar dünya koordinatında: alt montaj orijinde
        tree, _ = T.normalize(tree)
        save(tree)
    for note in complete_bom(tree):
        log("Kural: " + note)
    queue = sorted((x for x in tree["nodes"] if T.is_leaf(x) and (x.get("spec") or {}).get("design") == "pending"),
                   key=_order)  # taşıyıcı -> yatak gövdesi -> rulman -> mil -> diğer -> bağlantı elemanı
    for i, n in enumerate(queue, 1):
        if should_stop():
            return tree
        n = T.node(tree, n["id"])
        log(f"Adım {i}/{len(queue)}: {n.get('name')} yerleştiriliyor")
        try:
            ok = design_part(tree, n, detail_llm, log)
        except QuotaError:
            return _paused(tree, log, save)
        log(f"{'✓' if ok else '⚠'} {n.get('name')}: " + ("yerleşti" if ok else "; ".join((n['spec'].get('design_issues') or [])[:2])))
        save(tree)
    tree["project_meta"]["placed"] = True
    tree["project_meta"]["design"] = "incremental"
    return tree

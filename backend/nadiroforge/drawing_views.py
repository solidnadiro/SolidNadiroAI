"""Çok görünüşlü teknik resim / el çizimi -> 3B parça planı (saf Python, SolidWorks gerekmez).

Vision modeli her görünüşü sınırlı bir şekil sözlüğüyle tarif eder (rect, rounded_end, L, U, T, circle, polygon ...).
Koordinat üretmek küçük modeller için zor; şekil + ölçü okumak kolay. Geometriyi burada kurarız:
  1. Ön (ana) görünüş profili gövde derinliği kadar ekstrüde edilir (delikleri dahil).
  2. Yan ve üst görünüşler "siluet" olarak kullanılır: görünüşün dışında kalan malzeme boydan boya kesilir.
  3. Yan/üst görünüşlerdeki delikler o yönde boydan boya kesilir.
Bu, levha/braket/blok türü prizmatik parçaların büyük kısmını doğru verir (görsel kabuk / silüet kesişimi).

Model koordinatları (mm): X = ön görünüş genişliği, Y = yükseklik (yukarı), Z = derinlik (ön görünüşe bakana doğru +).
"""
from __future__ import annotations

import math
import re

VIEWS_PROMPT = """You are reading an engineering drawing (orthographic views; it may be a hand sketch). Ignore isometric/3D pictures.
Describe EACH orthographic view's silhouette with ONE shape from this list, using the dimension numbers on the drawing (mm):
- "rect": w, h
- "rounded_end": w, h (total height incl. the round end), r, end ("bottom"|"top"|"left"|"right"|"both_vertical"|"both_horizontal")  -- a strip with a semicircular end
- "rounded_rect": w, h, r (all four corners rounded)
- "L": w, h, t_vertical (thickness of the vertical leg), t_horizontal (thickness of the horizontal leg), corner ("top_left"|"top_right"|"bottom_left"|"bottom_right" = where the two legs meet)
- "U": w, h, t_side, t_bottom, open ("top"|"bottom"|"left"|"right")
- "T": w, h, t_flange, t_stem, flange ("top"|"bottom")
- "circle": d
- "stepped": a TURNED part (shaft, bush, flange, pulley) seen from the side: axis ("horizontal"|"vertical"),
  sections [{"d": diameter, "l": length}, ...] in order left->right (or bottom->top); a plain cylinder is one section
- "polygon": points [[x,y],...] from the bottom-left corner (only if nothing else fits)
Holes seen as circles in that view: {"d": Ø, "cx": x from the view's left edge, "cy": y from the view's bottom edge,
 "depth": only if blind (from hidden lines/section in another view)}. A central bore of a turned part is a hole at the circle center.
For a hole at the center of a rounded end use that arc's center.
Pockets/recesses/slots drawn INSIDE a view outline (solid or hidden lines): "pockets": [{"shape": "rect"|"slot"|"circle",
 "cx": center x from left, "cy": center y from bottom, "w", "h" (or "d"), "depth" (omit if it goes through)}].
Position of each view relative to the main (front) view: "main", "right", "left", "below", "above".
Also list every dimension text you can read. If the sheet has a dimension TABLE with several model rows
(columns like MODEL / A / B / C / L), set "has_table": true. {hint}
Return ONLY JSON:
{{"object": "short name", "projection": "first|third|unknown", "has_table": false, "dimensions": ["120", "R15", "Ø8"],
 "views": [{{"position": "main", "shape": "rounded_rect", "w": 120, "h": 60, "r": 15, "holes": [{{"d": 8, "cx": 15, "cy": 15}}]}},
           {{"position": "below", "shape": "rect", "w": 120, "h": 6}}]}}"""

SHAPES = ("rect", "rounded_end", "rounded_rect", "L", "U", "T", "circle", "polygon", "stepped")


def _f(v, d=0.0) -> float:
    try:
        return float(str(v).replace(",", ".").replace("Ø", "").replace("R", ""))
    except (TypeError, ValueError):
        return d


# --------------------------------------------------------------------------- şekil -> kapalı döngü
# Döngü: [(x, y, arc)] ; arc = None (önceki noktadan doğru) ya da (cx, cy, ccw) (önceki noktadan bu noktaya yay)
def outline(v: dict) -> list:
    s = v["shape"]
    w, h = _f(v.get("w")), _f(v.get("h"))
    if s == "rect":
        return [(0, 0, None), (w, 0, None), (w, h, None), (0, h, None)]
    if s == "rounded_rect":
        r = min(_f(v.get("r")), w / 2, h / 2)
        return [(r, 0, None), (w - r, 0, None), (w, r, (w - r, r, True)), (w, h - r, None),
                (w - r, h, (w - r, h - r, True)), (r, h, None), (0, h - r, (r, h - r, True)), (0, r, None),
                (r, 0, (r, r, True))]
    if s == "rounded_end":
        end = str(v.get("end") or "bottom")
        if end in ("bottom", "top", "both_vertical"):
            r = w / 2
            bot = end in ("bottom", "both_vertical")
            top = end in ("top", "both_vertical")
            pts = [(0, r if bot else 0, None)]
            pts += [(w, r, (r, r, True))] if bot else [(w, 0, None)]
            pts += [(w, h - r if top else h, None)]
            pts += [(0, h - r, (r, h - r, True))] if top else [(0, h, None)]
            return pts
        r = h / 2
        left = end in ("left", "both_horizontal")
        right = end in ("right", "both_horizontal")
        pts = [(r if left else 0, 0, None), (w - r if right else w, 0, None)]
        pts += [(w - r, h, (w - r, r, True))] if right else [(w, h, None)]
        pts += [(r if left else 0, h, None)]
        pts += [(r, 0, (r, r, True))] if left else [(0, 0, None)]
        return pts
    if s == "L":
        tv, th = _f(v.get("t_vertical")) or w * 0.2, _f(v.get("t_horizontal")) or h * 0.2
        c = str(v.get("corner") or "bottom_left")
        pts = [(0, 0), (tv, 0), (tv, h - th), (w, h - th), (w, h), (0, h)]  # top_left
        if c == "bottom_left":
            pts = [(0, 0), (w, 0), (w, th), (tv, th), (tv, h), (0, h)]
        elif c == "top_right":
            pts = [(w - tv, 0), (w, 0), (w, h), (0, h), (0, h - th), (w - tv, h - th)]
        elif c == "bottom_right":
            pts = [(0, 0), (w, 0), (w, h), (w - tv, h), (w - tv, th), (0, th)]
        return [(x, y, None) for x, y in pts]
    if s == "U":
        ts, tb = _f(v.get("t_side")) or w * 0.15, _f(v.get("t_bottom")) or h * 0.15
        o = str(v.get("open") or "top")
        if o in ("top", "bottom"):
            pts = [(0, 0), (w, 0), (w, h), (w - ts, h), (w - ts, tb), (ts, tb), (ts, h), (0, h)]  # açık üst
            if o == "bottom":
                pts = [(x, h - y) for x, y in reversed(pts)]
        else:  # yana açık: kollar yatay (kalınlık t_side), sırt dikey (kalınlık t_bottom)
            pts = [(0, 0), (w, 0), (w, ts), (tb, ts), (tb, h - ts), (w, h - ts), (w, h), (0, h)]  # açık sağ
            if o == "left":
                pts = [(w - x, y) for x, y in reversed(pts)]
        return [(x, y, None) for x, y in pts]
    if s == "T":
        tf, ts = _f(v.get("t_flange")) or h * 0.2, _f(v.get("t_stem")) or w * 0.2
        a, b = (w - ts) / 2, (w + ts) / 2
        pts = [(a, 0), (b, 0), (b, h - tf), (w, h - tf), (w, h), (0, h), (0, h - tf), (a, h - tf)]
        if str(v.get("flange") or "top") == "bottom":
            pts = [(x, h - y) for x, y in reversed(pts)]
        return [(x, y, None) for x, y in pts]
    if s == "circle":
        d = _f(v.get("d")) or w
        r = d / 2
        return [(d, r, None), (0, r, (r, r, True)), (d, r, (r, r, True))]
    if s == "polygon":
        return [(_f(p[0]), _f(p[1]), None) for p in v.get("points") or []]
    raise ValueError(f"bilinmeyen şekil {s}")


# --------------------------------------------------------------------------- doğrulama / onarım
def normalize(raw: dict) -> tuple[dict, list[str]]:
    notes: list[str] = []
    views = []
    for v in raw.get("views") or []:
        if not isinstance(v, dict) or v.get("shape") not in SHAPES:
            continue
        v = dict(v)
        v["position"] = str(v.get("position") or "main").lower()
        if v["shape"] == "circle":
            v["w"] = v["h"] = _f(v.get("d")) or _f(v.get("w"))
        if v["shape"] == "stepped":
            secs = [{"d": _f(s.get("d")), "l": _f(s.get("l"))} for s in v.get("sections") or [] if isinstance(s, dict)]
            secs = [s for s in secs if s["d"] > 0 and s["l"] > 0]
            if not secs:
                continue
            v["sections"] = secs
            vert = str(v.get("axis") or "horizontal").startswith("v")
            v["axis"] = "vertical" if vert else "horizontal"
            L, Dm = sum(s["l"] for s in secs), max(s["d"] for s in secs)
            v["w"], v["h"] = (Dm, L) if vert else (L, Dm)
        if v["shape"] == "polygon" and v.get("points"):
            xs = [_f(p[0]) for p in v["points"]]
            ys = [_f(p[1]) for p in v["points"]]
            v["w"], v["h"] = max(xs) - min(xs), max(ys) - min(ys)
        v["w"], v["h"] = _f(v.get("w")), _f(v.get("h"))
        if v["w"] <= 0 or v["h"] <= 0:
            continue
        v["holes"] = [h for h in (v.get("holes") or []) if isinstance(h, dict) and _f(h.get("d")) > 0]
        v["pockets"] = [_pocket(q) for q in (v.get("pockets") or []) if isinstance(q, dict)]
        v["pockets"] = [q for q in v["pockets"] if q]
        views.append(v)
    if not views:
        raise ValueError("Görsellerde ortografik görünüş bulunamadı")
    rev = _revolve_spec(raw, views, notes)
    if rev:
        return rev, notes
    mains = [v for v in views if v["position"] == "main"] or [views[0]]
    main = mains[0]
    main["position"] = "main"
    others = [v for v in views if v is not main and v["position"] in ("right", "left", "below", "above")]
    # aynı konumdan ikinci görünüşü at
    seen, side_views = set(), []
    for v in others:
        if v["position"] not in seen:
            seen.add(v["position"])
            side_views.append(v)
    W, H = main["w"], main["h"]
    # derinlik adayları: yan görünüşlerin genişliği, üst/alt görünüşlerin yüksekliği; dikdörtgen olmayanlar öncelikli
    cands = []
    for v in side_views:
        dval = v["w"] if v["position"] in ("right", "left") else v["h"]
        cands.append((v["shape"] != "rect", dval))
    D = max(cands)[1] if cands else _guess_thickness(raw, W, H)
    if not cands:
        notes.append(f"Tek görünüş: kalınlık {D:g} mm alındı")
    # yan görünüş yüksekliği ön görünüşle uyuşmalı (ve üst görünüş genişliği)
    for v in side_views:
        if v["position"] in ("right", "left") and abs(v["h"] - H) > 0.5:
            if v["shape"] != "rect" and main["shape"] == "rect":
                notes.append(f"Ön görünüş yüksekliği {H:g} -> {v['h']:g} (yan görünüşle uyumlu)")
                H = main["h"] = v["h"]
            else:
                notes.append(f"Yan görünüş yüksekliği {v['h']:g} -> {H:g}")
                _scale(v, sy=H / v["h"])
        if v["position"] in ("below", "above") and abs(v["w"] - W) > 0.5:
            notes.append(f"Üst görünüş genişliği {v['w']:g} -> {W:g}")
            _scale(v, sx=W / v["w"])
        dv = v["w"] if v["position"] in ("right", "left") else v["h"]
        if abs(dv - D) > 0.5:
            if v["shape"] == "rect" and not v.get("holes"):
                notes.append(f"{_tr_pos(v['position'])} görünüş derinliği {dv:g} yok sayıldı (derinlik {D:g})")
                v["ignore"] = True
            elif v["shape"] == "rect":
                notes.append(f"{_tr_pos(v['position'])} görünüş derinliği {dv:g} -> {D:g}")
                if v["position"] in ("right", "left"):
                    _scale(v, sx=D / v["w"])
                else:
                    _scale(v, sy=D / v["h"])
            elif v["position"] in ("right", "left"):
                _scale(v, sx=D / v["w"])
            else:
                _scale(v, sy=D / v["h"])
    # delik onarımları
    for v in [main, *side_views]:
        for hl in v["holes"]:
            hl["d"] = _f(hl.get("d"))
            hl["cx"], hl["cy"] = _f(hl.get("cx"), v["w"] / 2), _f(hl.get("cy"), v["h"] / 2)
        if v["shape"] == "rounded_end" and v["holes"]:
            c = _arc_centers(v)
            for hl in v["holes"]:
                near = min(c, key=lambda p: math.hypot(p[0] - hl["cx"], p[1] - hl["cy"]))
                r = _f(v.get("r")) or min(v["w"], v["h"]) / 2
                if (hl["cx"], hl["cy"]) != near and math.hypot(near[0] - hl["cx"], near[1] - hl["cy"]) <= r + 0.5 \
                        and hl["d"] < 2 * r:
                    notes.append(f"Ø{hl['d']:g} delik yuvarlak ucun merkezine alındı")
                    hl["cx"], hl["cy"] = near
    # cep, görünüş konturunun TAMAMEN içinde olmalı; kenara dayanan "cep" çoğunlukla görünür bir kenar çizgisidir
    for v in [main, *side_views]:
        keep = []
        for q in v.get("pockets") or []:
            inside = (q["cx"] - q["w"] / 2 > 0.5 and q["cx"] + q["w"] / 2 < v["w"] - 0.5
                      and q["cy"] - q["h"] / 2 > 0.5 and q["cy"] + q["h"] / 2 < v["h"] - 0.5)
            (keep.append(q) if inside else notes.append(
                f"{_tr_pos(v['position']) if v is not main else 'Ön'} görünüşte kenara dayanan çizgi cep sayılmadı"))
        v["pockets"] = keep
    # ön görünüşteki cep/deliğin derinliği başka görünüşteki (kesik çizgili) karşılığından
    for q in main.get("pockets") or []:
        if q["depth"]:
            continue
        for v in side_views:
            for o in list(v.get("pockets") or []):
                if v["position"] in ("below", "above") and abs(o["cx"] - q["cx"]) < 2 and abs(o["w"] - q["w"]) < 2:
                    dep = o["h"]
                elif v["position"] in ("right", "left") and abs(o["cy"] - q["cy"]) < 2 and abs(o["h"] - q["h"]) < 2:
                    dep = o["w"]
                else:
                    continue
                v["pockets"].remove(o)
                if dep < D - 0.5:
                    q["depth"] = dep
                    notes.append(f"{q['w']:g}x{q['h']:g} cebin derinliği {dep:g} mm (diğer görünüşten)")
                break
    used = {round(x, 3) for x in (W, H, D)}
    for v in [main, *side_views]:
        used |= {round(_f(v.get(k)), 3) for k in ("w", "h", "r", "d", "t_vertical", "t_horizontal", "t_side",
                                                  "t_bottom", "t_flange", "t_stem") if v.get(k)}
        used |= {round(h["d"], 3) for h in v["holes"]}
    free = sorted({_f(x) for x in raw.get("dimensions") or [] if re.fullmatch(r"\s*\d+([.,]\d+)?\s*", str(x))}
                  - used - {0.0})
    for v in [main, *side_views]:
        _fix_hole_positions(v, free, notes)
        ok = []
        for hl in v["holes"]:
            r = hl["d"] / 2
            if hl["cx"] - r < -0.01 or hl["cx"] + r > v["w"] + 0.01 or hl["cy"] - r < -0.01 or hl["cy"] + r > v["h"] + 0.01:
                notes.append(f"Ø{hl['d']:g} delik görünüşün dışına taşıyor, atlandı")
                continue
            ok.append(hl)
        v["holes"] = ok
    proj = str(raw.get("projection") or "unknown").lower()
    if proj not in ("first", "third"):
        below = any(v["position"] == "below" for v in side_views)
        above = any(v["position"] == "above" for v in side_views)
        proj = "third" if above and not below else "first"
    spec = {"object": raw.get("object") or "parca", "projection": proj, "W": W, "H": H, "D": D,
            "main": main, "views": [v for v in side_views if not v.get("ignore")]}
    return spec, notes


def _pocket(q: dict) -> dict | None:
    s = str(q.get("shape") or "rect").lower()
    if s not in ("rect", "slot", "circle"):
        s = "rect"
    d = _f(q.get("d"))
    w, h = _f(q.get("w")) or d, _f(q.get("h")) or d
    if w <= 0 or h <= 0:
        return None
    return {"shape": s, "cx": _f(q.get("cx")), "cy": _f(q.get("cy")), "w": w, "h": h,
            "depth": _f(q.get("depth")) or 0.0}


def pocket_loop(q: dict) -> list:
    """Cep konturu (görünüş koordinatı)."""
    cx, cy, w, h = q["cx"], q["cy"], q["w"], q["h"]
    if q["shape"] == "circle":
        r = w / 2
        return [(cx + r, cy, None), (cx - r, cy, (cx, cy, True)), (cx + r, cy, (cx, cy, True))]
    x0, y0 = cx - w / 2, cy - h / 2
    if q["shape"] == "slot":
        v = {"shape": "rounded_end", "w": w, "h": h, "end": "both_horizontal" if w >= h else "both_vertical"}
        return [(x + x0, y + y0, (a[0] + x0, a[1] + y0, a[2]) if a else None) for x, y, a in outline(v)]
    return [(x0, y0, None), (x0 + w, y0, None), (x0 + w, y0 + h, None), (x0, y0 + h, None)]


def _revolve_spec(raw: dict, views: list[dict], notes: list[str]) -> dict | None:
    """Torna parçası: 'stepped' görünüş ya da (daire + dikdörtgen) görünüş çifti -> döndürme (revolve) planı.
    axis: 'z' (ön görünüş daire, eksen bakış yönünde) ya da 'x' (ön görünüş yandan, eksen yatay)."""
    main = next((v for v in views if v["position"] == "main"), views[0])
    others = [v for v in views if v is not main]
    circ = [v for v in views if v["shape"] == "circle"]
    step = [v for v in views if v["shape"] == "stepped"]
    if not step and not circ:
        return None
    if step:
        sv = step[0]
        secs = list(sv["sections"])
        if sv is main:
            axis = "y" if sv["axis"] == "vertical" else "x"
        else:
            axis = "z"
            first_third = str(raw.get("projection") or "first") == "third"
            # 1. açıda sağdaki görünüşün solu ön yüze (+Z) yakındır: ön yüzden başlayarak sırala
            if sv["position"] in ("right",) and first_third or sv["position"] == "left" and not first_third:
                secs = secs[::-1]
            if sv["position"] in ("below", "above") and sv["axis"] == "vertical" \
                    and (sv["position"] == "below") != first_third:
                secs = secs[::-1]
    else:
        c = circ[0]
        rect = next((v for v in views if v is not c and v["shape"] == "rect"
                     and (abs(v["h"] - c["w"]) < 0.6 or abs(v["w"] - c["w"]) < 0.6)), None)
        if rect is None:
            return None
        L = rect["w"] if abs(rect["h"] - c["w"]) < 0.6 else rect["h"]
        if c is main:
            axis = "z"
        elif rect is main:
            axis = "x" if abs(rect["h"] - c["w"]) < 0.6 else "y"
        else:
            return None
        secs = [{"d": c["w"], "l": L}]
    Dmax = max(s["d"] for s in secs)
    bore, axial = 0.0, []
    for c in circ:
        R = c["w"] / 2
        for q in list(c.get("pockets") or []):
            if q["shape"] == "circle" and math.hypot(q["cx"] - R, q["cy"] - R) < max(1.0, 0.05 * R):
                c["holes"].append({"d": q["w"], "cx": q["cx"], "cy": q["cy"]})  # merkezdeki daire = delik
        for h in c["holes"]:
            hx, hy = _f(h.get("cx"), R), _f(h.get("cy"), R)
            u, v = hx - R, hy - R
            if math.hypot(u, v) < max(1.0, 0.05 * R) and _f(h.get("d")) > bore:
                bore = _f(h.get("d"))
            else:
                axial.append({"d": _f(h.get("d")), "u": u, "v": v, "depth": _f(h.get("depth"))})
    pcd = None
    for d in raw.get("dimensions") or []:
        mm = re.search(r"(pcd|bcd|ac|cember|circle)\D{0,6}(\d+(?:[.,]\d+)?)", str(d).lower())
        if mm:
            pcd = _f(mm.group(2))
    if pcd and axial:
        rr = [math.hypot(h["u"], h["v"]) for h in axial]
        if max(rr) - min(rr) < 2 and abs(rr[0] - pcd / 2) > 0.5:
            notes.append(f"Delik çemberi çizimdeki ölçüye göre Ø{pcd:g} alındı")
            for h, r0 in zip(axial, rr):
                k = (pcd / 2) / r0 if r0 else 0
                h["u"], h["v"] = round(h["u"] * k, 4), round(h["v"] * k, 4)
    if bore >= min(s["d"] for s in secs):
        notes.append(f"Ø{bore:g} delik en küçük çaptan büyük, delik yok sayıldı")
        bore = 0.0
    # yan görünüşteki eksenel çizgi delikleri (ör. çapraz delik) şimdilik yok sayılır
    if any(v["holes"] for v in others if v["shape"] != "circle"):
        notes.append("Yan görünüşteki delikler torna parçasında henüz desteklenmiyor")
    notes.append("Torna parçası olarak yorumlandı (döndürme)")
    return {"kind": "revolve", "object": raw.get("object") or "parca", "axis": axis, "sections": secs,
            "bore": bore, "axial_holes": axial, "D": Dmax, "L": sum(s["l"] for s in secs),
            "projection": str(raw.get("projection") or "first")}


def _fix_hole_positions(v: dict, free: list[float], notes: list[str]) -> None:
    """Simetrik delik dizisinde kenar mesafesini çizimdeki (başka yerde kullanılmamış) ölçüyle düzeltir.
    Küçük modeller delik konumunu çoğu zaman tahmin eder; ölçü yazısını okur ama hangi deliğe ait olduğunu karıştırır."""
    hs = v["holes"]
    if len(hs) < 2 or not free:
        return
    for key, ext in (("cx", v["w"]), ("cy", v["h"])):
        vals = sorted({round(h[key], 2) for h in hs})
        if len(vals) != 2:
            continue
        cands = [u for u in free if 0 < u < ext / 2]
        if not cands:
            continue
        u = min(cands, key=lambda c: abs(c - vals[0]))
        if abs(vals[0] - u) < 0.01 and abs(vals[1] - (ext - u)) < 0.01:
            continue
        for h in hs:
            h[key] = u if abs(h[key] - vals[0]) < 0.01 else ext - u
        notes.append(f"Delik kenar mesafesi {'yatay' if key == 'cx' else 'dikey'} {u:g} mm (çizimdeki ölçü)")


def _guess_thickness(raw, W, H) -> float:
    dims = sorted({_f(x) for x in raw.get("dimensions") or [] if re.fullmatch(r"\s*\d+([.,]\d+)?\s*", str(x))})
    small = [d for d in dims if 0 < d < min(W, H) / 2]
    return small[0] if small else max(2.0, round(min(W, H) / 10, 1))


def _scale(v, sx=1.0, sy=1.0):
    v["w"] *= sx
    v["h"] *= sy
    for k, s in (("t_vertical", sx), ("t_side", sx), ("t_stem", sx), ("t_horizontal", sy), ("t_bottom", sy),
                 ("t_flange", sy)):
        if v.get(k):
            v[k] = _f(v[k]) * s
    for hl in v.get("holes") or []:
        hl["cx"], hl["cy"] = _f(hl.get("cx")) * sx, _f(hl.get("cy")) * sy
    if v.get("points"):
        v["points"] = [[_f(p[0]) * sx, _f(p[1]) * sy] for p in v["points"]]


def _arc_centers(v) -> list[tuple[float, float]]:
    return [(a[0], a[1]) for _, _, a in outline(v) if a]


def _tr_pos(p):
    return {"right": "Sağdaki", "left": "Soldaki", "below": "Alttaki", "above": "Üstteki"}.get(p, p)


# --------------------------------------------------------------------------- görünüş -> model koordinatı
def view_axes(position: str, projection: str) -> dict:
    """Görünüşün (x sağa, y yukarı) eksenlerinin model eksenlerine eşlenmesi.
    Dönüş: {"normal": "x"|"y", "u": ("z", +1/-1) ya da ("x", +1), "v": ("y", +1) ya da ("z", ±1)}."""
    first = projection != "third"
    if position in ("right", "left"):
        # 1. açı: sağdaki = soldan görünüş (x -> +Z); 3. açı: sağdaki = sağdan görünüş (x -> -Z)
        sign = 1 if (position == "right") == first else -1
        return {"normal": "x", "u": ("z", sign), "v": ("y", 1)}
    # üst görünüşte yukarı = -Z (her iki açıda); alt görünüşte yukarı = +Z
    top = (position == "below") == first
    return {"normal": "y", "u": ("x", 1), "v": ("z", -1 if top else 1)}


def view_face(position: str, projection: str) -> str:
    """Görünüşte bakılan dış yüz (kör delik ve cepler bu yüzden açılır)."""
    first = projection != "third"
    return {"main": "front",
            "right": "left" if first else "right", "left": "right" if first else "left",
            "below": "top" if first else "bottom", "above": "bottom" if first else "top"}[position]


def to_model(spec: dict, view: dict, x: float, y: float) -> tuple[float, float, float]:
    """Görünüş koordinatını (sol-alt köşe orijinli) model koordinatına çevirir (normal eksen 0)."""
    ax = view_axes(view["position"], spec["projection"])
    D = spec["D"]
    out = {"x": 0.0, "y": 0.0, "z": 0.0}
    for (axis, sign), val, extent in ((ax["u"], x, view["w"]), (ax["v"], y, view["h"])):
        out[axis] = val if sign > 0 else (D if axis == "z" else extent) - val
    return out["x"], out["y"], out["z"]


def describe(spec: dict) -> str:
    if spec.get("kind") == "revolve":
        secs = " + ".join(f"Ø{s['d']:g}x{s['l']:g}" for s in spec["sections"])
        lines = [f"Torna parçası (eksen {spec['axis'].upper()}): {secs}, toplam boy {spec['L']:g} mm"]
        if spec["bore"]:
            lines.append(f"Merkez deliği Ø{spec['bore']:g}")
        if spec["axial_holes"]:
            r = math.hypot(spec["axial_holes"][0]["u"], spec["axial_holes"][0]["v"])
            lines.append(f"{len(spec['axial_holes'])} adet Ø{spec['axial_holes'][0]['d']:g} eksenel delik"
                         + (f" (Ø{2 * r:g} çember üzerinde)" if r else ""))
        return "\n".join("• " + x for x in lines)
    tr = {"rect": "dikdörtgen", "rounded_end": "yuvarlak uçlu", "rounded_rect": "köşeleri yuvarlatılmış",
          "L": "L profil", "U": "U profil", "T": "T profil", "circle": "daire", "polygon": "çokgen",
          "stepped": "kademeli"}
    m = spec["main"]
    lines = [f"Gövde {spec['W']:g} x {spec['H']:g} x {spec['D']:g} mm (genişlik x yükseklik x derinlik)",
             f"Ön görünüş: {tr[m['shape']]} {m['w']:g}x{m['h']:g}" + (f", R{_f(m.get('r')):g}" if m.get("r") else "")
             + "".join(f", Ø{h['d']:g} delik" for h in m["holes"])
             + "".join(f", {q['w']:g}x{q['h']:g} cep" + (f" ({q['depth']:g} derin)" if q["depth"] else "")
                       for q in m.get("pockets") or [])]
    for v in spec["views"]:
        lines.append(f"{_tr_pos(v['position'])} görünüş: {tr[v['shape']]} {v['w']:g}x{v['h']:g}"
                     + "".join(f", Ø{h['d']:g} delik" for h in v["holes"])
                     + "".join(f", {q['w']:g}x{q['h']:g} cep" for q in v.get("pockets") or []))
    lines.append(f"İzdüşüm: {'1. açı (ISO)' if spec['projection'] == 'first' else '3. açı'}")
    return "\n".join("• " + x for x in lines)

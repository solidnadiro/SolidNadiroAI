"""Karmaşık teknik resimler için genel yol: resim -> (derin analiz) -> özellik listesi (CSG) -> SolidWorks.

Her parça, döndürme (torna) gövdesi + eklenen/çıkarılan kutu ve silindirlerle ifade edilir. Bu, kesit görünüşleri,
kulaklar/çatallar, kama kanalları, cepler, delikler ve kademeleri tek bir şemada toplar. `normalize()` modelden gelen
listeyi temizler, simetri (mirror) kopyalarını açar ve beklenen dış ölçüyü hesaplar.
"""
from __future__ import annotations

import math

ANALYSIS_PROMPT = """You are a senior mechanical design engineer reading a technical drawing (or a hand sketch).
Study it carefully and write a precise engineering description that another engineer could model from, WITHOUT
seeing the picture. Think step by step:
1. List every view (front, top, side, section A-A, detail, isometric) and what direction it looks from.
2. Decide the base shape: turned/revolved (cylindrical, bores, steps, grooves, flanges) or prismatic (block, plate).
3. For turned parts: list outer diameters from bottom to top with their heights (z ranges), then inner bores
   from bottom to top with their z ranges. Use the SECTION view: hatched areas are material, empty areas are bores.
   Check that the heights add up to the overall length.
4. List every other feature with exact dimensions and location: lugs/ears/clevis plates (thickness, gap between
   them, center distance of their holes, end radius, height), slots, keyways (width, depth: a dimension like 33.2
   next to a Ø30 bore usually means bore + keyway depth), holes (diameter, axis direction, position), pockets, ribs.
5. Read EVERY dimension and say what it measures. Ignore the title block and the isometric picture except to
   understand the shape. Units are mm.
{hint}
Write the description as a numbered list. Be concrete with numbers.
Last line: "TABLE: yes" if the sheet has a dimension table with several model rows (columns like MODEL/A/B/C),
otherwise "TABLE: no"."""

CSG_PROMPT = """Convert the part into a feature list (constructive solid geometry) for CAD.
Coordinate system (mm): z = UP (height as seen in the front view), x = left-right in the front view,
y = depth (front-back). Put the origin on the main axis / center of the part, at the BOTTOM (z=0).

Operations, applied in order:
- {{"op": "revolve", "axis": "z", "outer": [{{"d": 70, "z0": 0, "z1": 65}}, ...], "inner": [{{"d": 30, "z0": 54, "z1": 87}}, ...]}}
  turned body around the z axis: outer diameters per z range (must cover the full height without gaps),
  inner bores per z range (optional). Use axis "x" with ranges along x for horizontal shafts.
- {{"op": "box", "mode": "add"|"cut", "min": [x, y, z], "max": [x, y, z]}}  axis-aligned block (add material or cut it)
- {{"op": "cyl", "mode": "add"|"cut", "axis": "x"|"y"|"z", "c": [x, y, z], "d": 10, "from": a, "to": b}}
  cylinder of diameter d, its axis parallel to the given axis through point c; it spans from a to b along that axis
  (the coordinate of c along the axis is ignored). Holes are "cut" cylinders, rounded lug ends are "add" cylinders.
- any op may have "mirror": ["x"], ["y"] or ["x", "y"] to also create the copies mirrored about the x=0 / y=0 planes.

Example (hub with a bottom flange, bore, keyway, a side slot and two ears with holes):
{{"object": "hub", "size": [110, 90, 60], "features": [
 {{"op": "revolve", "axis": "z", "outer": [{{"d": 90, "z0": 0, "z1": 12}}, {{"d": 60, "z0": 12, "z1": 60}}],
  "inner": [{{"d": 40, "z0": 0, "z1": 20}}, {{"d": 25, "z0": 20, "z1": 60}}]}},
 {{"op": "box", "mode": "add", "min": [30, -8, 0], "max": [45, 8, 12], "mirror": ["x"]}},
 {{"op": "cyl", "mode": "add", "axis": "z", "c": [45, 0, 0], "d": 16, "from": 0, "to": 12, "mirror": ["x"]}},
 {{"op": "cyl", "mode": "cut", "axis": "z", "c": [45, 0, 0], "d": 8, "from": 0, "to": 12, "mirror": ["x"]}},
 {{"op": "box", "mode": "cut", "min": [-35, -5, 40], "max": [35, 5, 48]}},
 {{"op": "box", "mode": "cut", "min": [-4, 10, 20], "max": [4, 15.3, 60]}}]}}
Example (plate with 4 holes and a pocket):
{{"object": "plate", "size": [120, 80, 10], "features": [
 {{"op": "box", "mode": "add", "min": [-60, -40, 0], "max": [60, 40, 10]}},
 {{"op": "cyl", "mode": "cut", "axis": "z", "c": [50, 30, 0], "d": 8, "from": 0, "to": 10, "mirror": ["x", "y"]}},
 {{"op": "box", "mode": "cut", "min": [-20, -15, 5], "max": [20, 15, 10]}}]}}

"size" = overall bounding box [x, y, z]. Output ONLY the JSON object.
Engineering description of THIS part (use it, and check it against the picture):
{analysis}"""


def _num(v, default=0.0) -> float:
    try:
        return float(str(v).replace(",", ".").replace("Ø", "").strip())
    except (TypeError, ValueError):
        return default


def _vec(v) -> list[float]:
    v = list(v or [])[:3]
    return [_num(x) for x in v] + [0.0] * (3 - len(v))


AX = {"x": 0, "y": 1, "z": 2}


def _mirror(f: dict, axes: str) -> dict:
    g = dict(f)
    for a in axes:
        i = AX[a]
        if g["op"] == "box":
            lo, hi = list(g["min"]), list(g["max"])
            lo[i], hi[i] = -hi[i], -lo[i]
            g["min"], g["max"] = lo, hi
        elif g["op"] == "cyl":
            c = list(g["c"])
            if g["axis"] == a:
                g["from"], g["to"] = -g["to"], -g["from"]
            else:
                c[i] = -c[i]
            g["c"] = c
    return g


def _ranges(items, key_d="d") -> list[dict]:
    out = []
    for it in items or []:
        d, z0, z1 = _num(it.get(key_d)), _num(it.get("z0", it.get("from"))), _num(it.get("z1", it.get("to")))
        if d > 0 and z1 != z0:
            d2 = _num(it.get("d2")) if it.get("d2") else 0
            if d2 > 0 and abs(d2 - d) > 1e-9:  # konik bölüm: d z0'da, d2 z1'de
                out.append({"d": d, "d2": d2, "z0": z0, "z1": z1} if z0 < z1 else {"d": d2, "d2": d, "z0": z1, "z1": z0})
            else:
                out.append({"d": d, "z0": min(z0, z1), "z1": max(z0, z1)})
    return sorted(out, key=lambda r: r["z0"])


def _rad(rs, a, b):
    """[a, b] aralığını örten en büyük bölümün a ve b uçlarındaki yarıçapı (konikte farklı)."""
    best, m = (0.0, 0.0), (a + b) / 2
    for r in rs:
        if r["z0"] - 1e-9 <= m <= r["z1"] + 1e-9:
            q = [(r["d"] + (r.get("d2", r["d"]) - r["d"]) * (s - r["z0"]) / (r["z1"] - r["z0"])) / 2 for s in (a, b)]
            if sum(q) > sum(best):
                best = (q[0], q[1])
    return best


def wall_problems(outer: list[dict], inner: list[dict]) -> list[tuple[float, float, float, float]]:
    """İç boşluğun dış yüzeye değdiği ya da taştığı aralıklar: (z0, z1, dış çap, iç çap). Kademe geçişinde iki
    komşu aralık birlikte bakılır; orada et kalınlığı sıfırsa SolidWorks profili döndüremez."""
    lo, hi = min(r["z0"] for r in outer), max(r["z1"] for r in outer)
    cuts = sorted({z for r in [*outer, *inner] for z in (r["z0"], r["z1"]) if lo - 1e-9 <= z <= hi + 1e-9})
    segs = [(a, b, _rad(outer, a, b), _rad(inner, a, b)) for a, b in zip(cuts, cuts[1:]) if b - a > 1e-9]
    out = []
    for i, (a, b, ro, ri) in enumerate(segs):
        if any(q > 0 and q >= o - 1e-3 for q, o in zip(ri, ro)):
            out.append((a, b, 2 * min(ro), 2 * max(ri)))
        elif i and not out:
            _a, _b, po, pi = segs[i - 1]
            o, q = min(po[1], ro[0]), max(pi[1], ri[0])
            if q > 0 and q >= o - 1e-3:
                out.append((a, a, 2 * o, 2 * q))
    return out


def revolve_profile(outer: list[dict], inner: list[dict]) -> list[tuple[float, float]]:
    """(r, s) kapalı profil: dış kademeler + iç delikler. Her s aralığında r_iç < r_dış olmalı."""
    cuts = sorted({r["z0"] for r in outer} | {r["z1"] for r in outer} | {r["z0"] for r in inner}
                  | {r["z1"] for r in inner})
    lo, hi = min(r["z0"] for r in outer), max(r["z1"] for r in outer)
    cuts = [c for c in cuts if lo - 1e-9 <= c <= hi + 1e-9]

    segs = []
    for a, b in zip(cuts, cuts[1:]):
        m = (a + b) / 2
        ro, ri = _rad(outer, a, b), _rad(inner, a, b)
        if min(ro) <= 0:
            raise ValueError(f"z={m:g} aralığında dış çap yok (kademeler boşluklu)")
        if any(i >= o for i, o in zip(ri, ro)):
            ri = (0.0, 0.0) if sum(ri) > sum(ro) else tuple(min(i, o - 0.5) for i, o in zip(ri, ro))
        segs.append((a, b, ro, ri))
    pts = []
    for a, b, ro, _ in segs:
        pts += [(ro[0], a), (ro[1], b)]
    for a, b, _, ri in reversed(segs):
        pts += [(ri[1], b), (ri[0], a)]
    clean = []
    for p in pts:
        if not clean or abs(p[0] - clean[-1][0]) > 1e-9 or abs(p[1] - clean[-1][1]) > 1e-9:
            clean.append(p)
    # doğrusal ara noktaları at
    out = []
    n = len(clean)
    for i in range(n):
        a, b, c = clean[i - 1], clean[i], clean[(i + 1) % n]
        if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-9:
            out.append(b)
    return out


SNAP = 0.5  # mm: bu kadarlık uç boşlukları birleştirilir (okuma/yuvarlama artığı)
BRIDGE_GAP = 2.0  # mm: kapanmayan döngü bu kadar açıksa düz çizgiyle kapatılır, daha fazlaysa atlanır


def close_loop(segs: list) -> tuple[list | None, str]:
    """Çizgi/yay zincirini kapalı döngü yapar: küçük uç boşluklarını birleştirir, kısa açıklığı çizgiyle kapatır.
    Dönüş: (segs ya da None, not)."""
    out = []
    for sg in segs or []:
        pts = [[_num(q[0]), _num(q[1])] for q in (sg.get("p") or []) if isinstance(q, (list, tuple)) and len(q) >= 2]
        if len(pts) >= 2:
            out.append({**sg, "p": pts})
    if not out:
        return None, "noktası olmayan profil döngüsü atlandı"
    dist = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1])  # noqa: E731
    note = ""
    for prev, cur in zip(out, out[1:]):
        gap = dist(prev["p"][-1], cur["p"][0])
        if gap > BRIDGE_GAP:
            return None, f"profil döngüsü kopuk ({gap:.1f} mm açıklık), atlandı"
        if gap > 1e-6:
            cur["p"][0] = list(prev["p"][-1])  # uçları birleştir
            if gap > SNAP:
                note = "profil döngüsündeki küçük açıklıklar birleştirildi"
    gap = dist(out[-1]["p"][-1], out[0]["p"][0])
    if gap > BRIDGE_GAP:
        return None, f"profil döngüsü kapalı değil ({gap:.1f} mm açıklık), atlandı"
    if gap > SNAP:
        out.append({"t": "line", "p": [list(out[-1]["p"][-1]), list(out[0]["p"][0])]})
        note = f"profil döngüsü {gap:.1f} mm çizgiyle kapatıldı"
    elif gap > 1e-6:
        out[-1]["p"][-1] = list(out[0]["p"][0])
    return out, note


def normalize(raw: dict) -> tuple[dict, list[str]]:
    feats_in = raw.get("features") or []
    if not isinstance(feats_in, list) or not feats_in:
        raise ValueError("özellik listesi boş")
    notes: list[str] = []
    feats: list[dict] = []
    for f in feats_in:
        if not isinstance(f, dict):
            continue
        op = str(f.get("op", "")).lower()
        mode = "cut" if str(f.get("mode", "add")).lower() in ("cut", "remove", "subtract", "kes") else "add"
        if op == "prism" and str(f.get("mode", "")).lower() == "body":
            mode = "body"  # ayrı gövde (birleştirmeden): Boolean için
        if op in ("common", "intersect", "ortak"):
            feats.append({"op": "common", "mode": "add"})
            continue
        mir = "".join(a for a in "xy" if a in [str(m).lower() for m in (f.get("mirror") or [])])
        if op == "revolve":
            axis = str(f.get("axis", "z")).lower()[:1]
            outer, inner = _ranges(f.get("outer")), _ranges(f.get("inner"))
            if not outer:
                notes.append("dış çapı olmayan döndürme atlandı")
                continue
            g = {"op": "revolve", "axis": axis if axis in "xyz" else "z", "outer": outer, "inner": inner}
        elif op == "box":
            a, b = _vec(f.get("min")), _vec(f.get("max"))
            lo, hi = [min(p, q) for p, q in zip(a, b)], [max(p, q) for p, q in zip(a, b)]
            if any(h - l < 1e-6 for l, h in zip(lo, hi)):
                notes.append("kalınlığı sıfır kutu atlandı")
                continue
            g = {"op": "box", "mode": mode, "min": lo, "max": hi}
        elif op in ("cyl", "cylinder", "hole"):
            axis = str(f.get("axis", "z")).lower()[:1]
            axis = axis if axis in "xyz" else "z"
            d = _num(f.get("d", f.get("diameter")))
            a, b = _num(f.get("from")), _num(f.get("to"))
            if d <= 0 or abs(b - a) < 1e-6:
                notes.append("çapı/boyu olmayan silindir atlandı")
                continue
            g = {"op": "cyl", "mode": "cut" if op == "hole" else mode, "axis": axis, "c": _vec(f.get("c")), "d": d,
                 "from": min(a, b), "to": max(a, b)}
        elif op in ("prism", "profile", "extrude"):
            # kapalı döngüler (çokgen [[x,y],...] ya da daire {"c":[x,y],"d":..}) z0..z1 arasında uzatılır
            loops = []
            for lp in f.get("loops") or []:
                if isinstance(lp, dict) and lp.get("segs"):
                    segs, why = close_loop(lp["segs"])
                    if segs:
                        loops.append({"segs": segs})
                    if why:
                        notes.append(why)
                elif isinstance(lp, dict) and _num(lp.get("d")) > 0:
                    c = _vec(lp.get("c"))
                    loops.append({"c": [c[0], c[1]], "d": _num(lp["d"])})
                elif isinstance(lp, list) and len(lp) >= 3:
                    loops.append([[_num(q[0]), _num(q[1])] for q in lp if isinstance(q, (list, tuple)) and len(q) >= 2])
            a, b = _num(f.get("z0", f.get("from"))), _num(f.get("z1", f.get("to")))
            if not loops or abs(b - a) < 1e-6:
                notes.append("döngüsü/kalınlığı olmayan profil atlandı")
                continue
            ax = str(f.get("axis", "z")).lower()[:1]
            g = {"op": "prism", "mode": mode, "axis": ax if ax in "xyz" else "z", "loops": loops,
                 "z0": min(a, b), "z1": max(a, b)}
        else:
            notes.append(f"bilinmeyen işlem atlandı: {op}")
            continue
        copies = [g]
        if g["op"] not in ("revolve", "prism"):
            for ax in mir:
                copies += [_mirror(c, ax) for c in copies]
        for c in copies:  # aynı kopyayı iki kez ekleme (simetri düzlemindeki özellik)
            if c not in feats:
                feats.append(c)
    if not any(f["op"] == "revolve" or f.get("mode") == "add" for f in feats):
        raise ValueError("gövde yok (ilk özellik döndürme ya da eklenen kutu olmalı)")
    while feats and feats[0].get("mode") == "cut":  # kesim ile başlayamaz
        notes.append("gövdeden önceki kesim sona alındı")
        feats.append(feats.pop(0))
    for f in feats:
        if f["op"] == "revolve":
            revolve_profile(f["outer"], f["inner"])  # tutarlılık kontrolü
    return {"object": str(raw.get("object") or "parça"), "features": feats, "bbox": bbox(feats)}, notes


def bbox(feats: list[dict]) -> list[float]:
    lo, hi = extent(feats)
    if any(f["op"] == "common" for f in feats):  # ortak hacim: gövdelerin kapladığı alanların kesişimi
        i = next(k for k, f in enumerate(feats) if f["op"] == "common")
        for f in feats[:i]:
            if f.get("mode") == "body":
                lo2, hi2 = extent([{**f, "mode": "add"}])
                lo = [max(a, b) for a, b in zip(lo, lo2)]
                hi = [min(a, b) for a, b in zip(hi, hi2)]
    return [round(max(0.0, h - l), 2) for l, h in zip(lo, hi)]


def extent(feats: list[dict]) -> tuple[list[float], list[float]]:
    """Eklenen özelliklerin kapladığı alan: (en küçük köşe, en büyük köşe)."""
    lo, hi = [math.inf] * 3, [-math.inf] * 3

    def grow(a, b):
        for i in range(3):
            lo[i], hi[i] = min(lo[i], a[i]), max(hi[i], b[i])
    for f in feats:
        if f.get("mode") in ("cut", "body") or f["op"] == "common":
            continue
        if f["op"] == "revolve":
            r = max(max(o["d"], o.get("d2", 0)) for o in f["outer"]) / 2
            s0, s1 = min(o["z0"] for o in f["outer"]), max(o["z1"] for o in f["outer"])
            i = AX[f["axis"]]
            a, b = [-r] * 3, [r] * 3
            a[i], b[i] = s0, s1
            grow(a, b)
        elif f["op"] == "box":
            grow(f["min"], f["max"])
        elif f["op"] == "prism":
            pts = []
            for lp in f["loops"]:
                if isinstance(lp, list):
                    pts += lp
                elif lp.get("segs"):
                    pts += [q for sg in lp["segs"] for q in sg["p"]]
                else:
                    pts += [[lp["c"][0] - lp["d"] / 2, lp["c"][1] - lp["d"] / 2],
                            [lp["c"][0] + lp["d"] / 2, lp["c"][1] + lp["d"] / 2]]
            lo2 = [min(q[0] for q in pts), min(q[1] for q in pts)]
            hi2 = [max(q[0] for q in pts), max(q[1] for q in pts)]
            order = {"z": (0, 1, 2), "y": (0, 2, 1), "x": (1, 2, 0)}[f.get("axis", "z")]
            a, b = [0.0] * 3, [0.0] * 3
            a[order[0]], a[order[1]], a[order[2]] = lo2[0], lo2[1], f["z0"]
            b[order[0]], b[order[1]], b[order[2]] = hi2[0], hi2[1], f["z1"]
            grow(a, b)
        else:
            i, r = AX[f["axis"]], f["d"] / 2
            a = [v - r for v in f["c"]]
            b = [v + r for v in f["c"]]
            a[i], b[i] = f["from"], f["to"]
            grow(a, b)
    return lo, hi


def describe(spec: dict) -> str:
    out = []
    for f in spec["features"]:
        if f["op"] == "common":
            out.append("• Birleştir > Ortak: gövdelerin ortak hacmi")
            continue
        if f["op"] == "revolve":
            o = " + ".join(f"Ø{r['d']:g}{'→' + format(r['d2'], 'g') if r.get('d2') else ''} ({r['z0']:g}-{r['z1']:g})" for r in f["outer"])
            i = " + ".join(f"Ø{r['d']:g}{'→' + format(r['d2'], 'g') if r.get('d2') else ''} ({r['z0']:g}-{r['z1']:g})" for r in f["inner"])
            out.append(f"• Torna gövdesi (eksen {f['axis'].upper()}): {o}" + (f"; iç: {i}" if i else ""))
        elif f["op"] == "box":
            s = "x".join(f"{h - l:g}" for l, h in zip(f["min"], f["max"]))
            out.append(f"• {'Kesim' if f['mode'] == 'cut' else 'Ek blok'} {s} @ "
                       + ",".join(f"{(h + l) / 2:g}" for l, h in zip(f["min"], f["max"])))
        elif f["op"] == "prism":
            n = len(f["loops"])
            circ = [lp for lp in f["loops"] if isinstance(lp, dict) and "d" in lp]
            arcs = sorted({round(sg["r"], 1) for lp in f["loops"] if isinstance(lp, dict)
                           for sg in lp.get("segs", []) if sg["t"] == "arc" and sg["r"] < 500})
            what = {"cut": "Profil kesimi", "body": "Görünüş silueti (ayrı gövde)"}.get(f["mode"], "Profil gövde")
            out.append(f"• {what} z {f['z0']:g}-{f['z1']:g} ({n} döngü"
                       + (", daireler " + ", ".join(f"Ø{c['d']:g}" for c in circ) if circ else "")
                       + (", yaylar " + ", ".join(f"R{r:g}" for r in arcs[:8]) if arcs else "") + ")")
        else:
            what = "Delik" if f["mode"] == "cut" else "Silindir"
            out.append(f"• {what} Ø{f['d']:g} ({f['axis'].upper()} ekseni, {f['to'] - f['from']:g} boy) @ "
                       + ",".join(f"{v:g}" for i, v in enumerate(f["c"]) if i != AX[f["axis"]]))
    # aynı satırları grupla
    grouped, seen = [], {}
    for line in out:
        seen[line] = seen.get(line, 0) + 1
    for line, n in seen.items():
        grouped.append(line + (f" (x{n})" if n > 1 else ""))
    bb = spec.get("bbox")
    return "\n".join(grouped) + (f"\nDış ölçü: {bb[0]:g} x {bb[1]:g} x {bb[2]:g} mm" if bb else "")


# --------------------------------------------------------------------------- anlamsal (küçük modeller için) torna parçası
TURNED_PROMPT = """Fill this JSON for the TURNED (cylindrical) part described below. Only fill what exists; use null or []
for features that are not present. All values in mm. Heights are along the axis, measured from the BOTTOM.
{{"object": "name",
 "outer": [{{"d": 70, "l": 87}}],            // outer diameters from bottom to top with their lengths (sum = total length)
 "grooves": [{{"from_top": 10, "width": 12, "d": 50}}],   // external grooves: distance from top face, width, groove diameter
 "bores": [{{"d": 50, "l": 54}}, {{"d": 30, "l": 33}}],    // inner bores from bottom to top with lengths (0 if solid)
 "keyway": {{"width": 8, "total": 33.2, "bore_d": 30}} or null,   // total = bore diameter + keyway depth
 "clevis_lugs": {{"count": 2, "plate_thickness": 12, "gap": 30, "height": 23, "end_radius": 11.5, "hole_d": 10,
                 "hole_spacing": 81, "slot_under_body": true}} or null,   // fork lugs (two plates each) at the bottom
 "ears": {{"count": 2, "thickness": 12, "height": 12, "end_radius": 8, "hole_d": 8, "hole_spacing": 90}} or null,
                                             // single plate lugs at the bottom
 "axial_holes": {{"count": 4, "d": 10, "pcd": 90, "depth": 0}} or null,   // holes parallel to the axis on a circle
 "radial_holes": [{{"d": 6, "z": 40}}]         // cross holes through the body at height z
}}
Description of the part:
{analysis}
Output ONLY the JSON (no comments)."""


def compile_turned(t: dict) -> dict:
    """Anlamsal torna tanımını (TURNED_PROMPT) build_part özellik listesine çevirir."""
    t = dict(t)
    t["outer"] = t.get("outer_steps") or t.get("outer") or []
    t["bores"] = t.get("inner_bores") or t.get("bores") or []
    secs = [{"d": _num(s.get("d")), "l": _num(s.get("l"))} for s in t["outer"]]
    secs = [s for s in secs if s["d"] > 0 and s["l"] > 0]
    # onarım: iç delikler dış kademelere yazılmışsa (ilk kademe = toplam boy, kalanların toplamı da ona eşit)
    if not t["bores"] and len(secs) > 2 and abs(secs[0]["l"] - sum(s["l"] for s in secs[1:])) <= 1 \
            and all(s["d"] < secs[0]["d"] for s in secs[1:]):
        t["bores"], secs = secs[1:], secs[:1]
    if not secs:
        raise ValueError("dış çap yok")
    H = sum(s["l"] for s in secs)
    outer, z = [], 0.0
    for s in secs:
        outer.append({"d": s["d"], "z0": z, "z1": z + s["l"]})
        z += s["l"]
    for g in t.get("grooves") or []:  # kanalları dış kademelere işle
        ft, w, gd = _num(g.get("from_top")), _num(g.get("width")), _num(g.get("d"))
        if w <= 0 or gd <= 0:
            continue
        a, b = H - ft - w, H - ft
        new = []
        for o in outer:
            if o["z1"] <= a or o["z0"] >= b:
                new.append(o)
                continue
            if o["z0"] < a:
                new.append({"d": o["d"], "z0": o["z0"], "z1": a})
            new.append({"d": min(gd, o["d"]), "z0": max(a, o["z0"]), "z1": min(b, o["z1"])})
            if o["z1"] > b:
                new.append({"d": o["d"], "z0": b, "z1": o["z1"]})
        outer = new
    inner, z = [], 0.0
    for s in t["bores"]:
        d, ln = _num(s.get("d")), _num(s.get("l"))
        if ln <= 0:
            continue
        if d > 0:
            inner.append({"d": d, "z0": z, "z1": min(H, z + ln)})
        z += ln
    if inner and inner[-1]["z1"] < H and len(inner) == len(t["bores"]) and z < H:
        inner[-1]["z1"] = H  # son delik üste kadar (ölçü eksik okunduysa)
    feats: list[dict] = [{"op": "revolve", "axis": "z", "outer": outer, "inner": inner}]
    R = max(o["d"] for o in outer) / 2
    r_bot = next((o["d"] for o in outer if o["z0"] == 0), 2 * R) / 2
    c = t.get("clevis_lugs") or None
    if c and not _num(c.get("plate_thickness")) and (_num(c.get("end_radius")) or _num(c.get("hole_spacing"))):
        c = dict(c)
        c["plate_thickness"] = round(_num(c.get("end_radius")) or 10)  # okunamadıysa uç yarıçapı kadar
    if c and _num(c.get("plate_thickness")) > 0:
        tp, gap, h = _num(c["plate_thickness"]), _num(c.get("gap")), _num(c.get("height"))
        er, hd = _num(c.get("end_radius")) or h / 2, _num(c.get("hole_d"))
        xs = _num(c.get("hole_spacing")) / 2 or r_bot + er
        x_in = min(xs, r_bot * 0.6)
        zc = er if er <= h else h / 2
        y0, y1 = gap / 2, gap / 2 + tp
        if c.get("slot_under_body", True) and gap > 0:
            feats.append({"op": "box", "mode": "cut", "min": [-R - 1, -gap / 2, 0], "max": [R + 1, gap / 2, h]})
        feats.append({"op": "box", "mode": "add", "min": [x_in, y0, 0], "max": [xs, y1, h], "mirror": ["x", "y"]})
        feats.append({"op": "cyl", "mode": "add", "axis": "y", "c": [xs, 0, zc], "d": 2 * er, "from": y0, "to": y1,
                      "mirror": ["x", "y"]})
        if hd > 0:
            feats.append({"op": "cyl", "mode": "cut", "axis": "y", "c": [xs, 0, zc], "d": hd, "from": -y1 - 1,
                          "to": y1 + 1, "mirror": ["x"]})
    e = t.get("ears") or None
    if e and _num(e.get("thickness")) > 0:
        tp, h = _num(e["thickness"]), _num(e.get("height")) or _num(e["thickness"])
        er, hd = _num(e.get("end_radius")) or 8, _num(e.get("hole_d"))
        xs = _num(e.get("hole_spacing")) / 2 or r_bot + er
        n = int(_num(e.get("count"), 2))
        mir = ["x"] if n >= 2 else []
        # kulak düz plaka (z ekseni delikli), gövde tabanında
        feats.append({"op": "box", "mode": "add", "min": [r_bot * 0.6, -er, 0], "max": [xs, er, h], "mirror": mir})
        feats.append({"op": "cyl", "mode": "add", "axis": "z", "c": [xs, 0, 0], "d": 2 * er, "from": 0, "to": h,
                      "mirror": mir})
        if hd > 0:
            feats.append({"op": "cyl", "mode": "cut", "axis": "z", "c": [xs, 0, 0], "d": hd, "from": 0, "to": h,
                          "mirror": mir})
    k = t.get("keyway") or None
    if k and _num(k.get("width")) > 0:
        bd = _num(k.get("bore_d")) or (inner[-1]["d"] if inner else 0)
        bore = next((b for b in reversed(inner) if abs(b["d"] - bd) < 0.6), inner[-1] if inner else None)
        if bore:
            rb = bore["d"] / 2
            tot = _num(k.get("total"))
            depth_y = (tot - rb) if tot > bore["d"] else rb + (_num(k.get("depth")) or 3)
            w = _num(k["width"])
            feats.append({"op": "box", "mode": "cut", "min": [-w / 2, rb - 2, bore["z0"]],
                          "max": [w / 2, depth_y, bore["z1"]]})
    ah = t.get("axial_holes") or None
    if ah and _num(ah.get("d")) > 0 and int(_num(ah.get("count"))) > 0:
        n, pr = int(_num(ah["count"])), _num(ah.get("pcd")) / 2
        dep = _num(ah.get("depth"))
        for i in range(n):
            a = 2 * math.pi * i / n
            feats.append({"op": "cyl", "mode": "cut", "axis": "z", "c": [pr * math.cos(a), pr * math.sin(a), 0],
                          "d": _num(ah["d"]), "from": (H - dep) if dep else -1, "to": H + 1})
    for rh in t.get("radial_holes") or []:
        if _num(rh.get("d")) > 0:
            zz = _num(rh.get("z"))
            feats.append({"op": "cyl", "mode": "cut", "axis": "x", "c": [0, 0, zz], "d": _num(rh["d"]),
                          "from": -R - 1, "to": R + 1})
    return {"object": t.get("object") or "torna parçası", "features": feats}


_OP_TR = {"revolve": "Torna", ("box", "add"): "Blok", ("box", "cut"): "Kesim", ("cyl", "add"): "Silindir",
          ("cyl", "cut"): "Delik", ("prism", "add"): "Profil", ("prism", "cut"): "Profil kesimi"}


def review_rows(spec: dict) -> list[dict]:
    """Onay tablosu için anlamlı ölçüler: çaplar, boylar, konumlar. Profil çizgilerinin nokta koordinatları gösterilmez
    (tek tek düzeltmek şekli bozar; yanlışsa resim notla yeniden gönderilir). Satır: {path, value, label}."""
    rows: list[dict] = []

    def add(path, value, label):
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            rows.append({"path": path, "value": round(float(value), 3), "label": label})
    for k, f in enumerate(spec.get("features") or []):
        name = f"{_OP_TR.get('revolve' if f.get('op') == 'revolve' else (f.get('op'), f.get('mode')), f.get('op'))} {k + 1}"
        p = f"features[{k}]"
        op = f.get("op")
        if op == "box":
            for i, a in enumerate("xyz"):
                add(f"{p}.min[{i}]", f["min"][i], f"{name} · {a} başlangıç")
                add(f"{p}.max[{i}]", f["max"][i], f"{name} · {a} bitiş")
        elif op == "cyl":
            add(f"{p}.d", f["d"], f"{name} · çap Ø")
            others = [a for a in "xyz" if a != f.get("axis")]
            for a in others:
                add(f"{p}.c[{'xyz'.index(a)}]", f["c"]["xyz".index(a)], f"{name} · merkez {a}")
            add(f"{p}.from", f["from"], f"{name} · {f.get('axis')} başlangıç")
            add(f"{p}.to", f["to"], f"{name} · {f.get('axis')} bitiş")
        elif op == "revolve":
            for part, tr in (("outer", "dış"), ("inner", "iç")):
                for j, r in enumerate(f.get(part) or []):
                    add(f"{p}.{part}[{j}].d", r.get("d"), f"{name} · {tr} çap {j + 1} Ø")
                    add(f"{p}.{part}[{j}].z0", r.get("z0"), f"{name} · {tr} çap {j + 1} başlangıç")
                    add(f"{p}.{part}[{j}].z1", r.get("z1"), f"{name} · {tr} çap {j + 1} bitiş")
        elif op == "prism":
            add(f"{p}.z0", f.get("z0"), f"{name} · {f.get('axis', 'z')} başlangıç")
            add(f"{p}.z1", f.get("z1"), f"{name} · {f.get('axis', 'z')} bitiş")
            for j, lp in enumerate(f.get("loops") or []):
                if isinstance(lp, dict) and lp.get("d"):
                    add(f"{p}.loops[{j}].d", lp["d"], f"{name} · daire {j + 1} çap Ø")
    return rows

"""Standart parça şablonları: cıvata, somun, pul, rulman, mil, pim, plaka, blok, boru.

Bu parçalar için model çağrılmaz; ölçüden doğrudan CadQuery kodu ve beklenen dış ölçü üretilir
(binlerce cıvatalı montajda tek satır kod, sıfır bağlam). Yerel koordinat kuralı: dönel parçalarda eksen Z,
taban Z=0; cıvatada baş altı Z=0, gövde +Z yönünde, baş -Z tarafında.
"""
from __future__ import annotations

import math

# ISO 4017 / 4032 / 7089 yaklaşık değerleri: d -> (anahtar ağzı s, baş yüksekliği k, somun m, pul d2, pul h)
METRIC = {3: (5.5, 2.0, 2.4, 7, 0.5), 4: (7, 2.8, 3.2, 9, 0.8), 5: (8, 3.5, 4.7, 10, 1.0), 6: (10, 4.0, 5.2, 12, 1.6),
          8: (13, 5.3, 6.8, 16, 1.6), 10: (16, 6.4, 8.4, 20, 2.0), 12: (18, 7.5, 10.8, 24, 2.5),
          14: (21, 8.8, 12.8, 28, 2.5), 16: (24, 10.0, 14.8, 30, 3.0), 20: (30, 12.5, 18.0, 37, 3.0),
          24: (36, 15.0, 21.5, 44, 4.0)}
# ISO 7040 kilitli (naylon halkalı) somun toplam yüksekliği
NYLOC_H = {3: 4.0, 4: 5.0, 5: 5.0, 6: 6.0, 8: 8.0, 10: 10.0, 12: 12.0, 14: 14.0, 16: 16.0, 20: 20.0, 24: 24.0}
KINDS = ("bolt", "nut", "washer", "bearing", "shaft", "pin", "plate", "block", "tube", "disc", "rect_tube", "csk_bolt",
         "pillow_block")
# ISO 10642 havşa başlı imbus: d -> (baş çapı dk, baş yüksekliği k, lokma s)
CSK = {3: (6.7, 1.9, 2), 4: (9.0, 2.5, 2.5), 5: (11.2, 3.1, 3), 6: (13.4, 3.7, 4), 8: (17.9, 5.0, 5), 10: (22.4, 6.2, 6),
       12: (26.9, 7.4, 8), 16: (33.6, 8.8, 10), 20: (40.3, 10.2, 12)}


def csk(d: float) -> tuple:
    return CSK[min(CSK, key=lambda k: abs(k - d))]
# modelin kullandığı eş anlamlı anahtarlar
_ALIAS = {"x": ("width", "length_x", "w"), "y": ("depth", "length_y", "breadth"), "z": ("thickness", "height", "t", "h"),
          "length": ("l", "height", "len"), "d": ("diameter", "size"), "od": ("outer_diameter", "diameter"),
          "wall": ("thickness", "t", "wall_thickness")}


def _m(d: float) -> tuple:
    key = min(METRIC, key=lambda k: abs(k - d))
    return METRIC[key]


def _f(v) -> str:
    return f"{float(v):.4g}"


def generate(t: dict, bbox: list[float] | None = None) -> tuple[str, list[float]]:
    """Şablon -> (CadQuery kodu, beklenen bbox [x, y, z] mm). Bilinmeyen tür: ValueError.
    bbox: parçanın planlanan dış ölçüsü; şablonda eksik ölçü varsa varsayılan yerine buradan alınır
    (ör. 2000x1000 tabla, ölçüsü yazılmadıysa 100x100 plaka olmasın)."""
    k = str(t.get("kind", "")).lower().replace("square_tube", "rect_tube").replace("profile", "rect_tube")
    bb = [abs(float(v)) for v in bbox][:3] if bbox and len(bbox) >= 3 else None
    fb = {}
    if bb:  # bbox'tan türetilen varsayılanlar (yerel kural: X/Y merkezli, taban Z=0, dönel eksen Z)
        fb = {"x": bb[0], "y": bb[1], "z": bb[2], "length": bb[2], "d": min(bb[0], bb[1]), "od": min(bb[0], bb[1]),
              "D": min(bb[0], bb[1]), "B": bb[2], "thickness": bb[2]}

    def num(kk):
        try:
            return float(t[kk]) if t.get(kk) is not None else None
        except (TypeError, ValueError):
            return None

    def g(key, default):
        # öncelik: şablonun kendi anahtarı > planlanan dış ölçü > eş anlamlı anahtar > varsayılan
        v = num(key)
        if v is not None:
            return v
        if key in fb:
            return float(fb[key])
        for kk in _ALIAS.get(key, ()):
            v = num(kk)
            if v is not None:
                return v
        return float(default)
    if k == "bolt":
        d, length = g("d", 8), g("length", 30)
        s, kh = _m(d)[0], _m(d)[1]
        e = s / math.cos(math.radians(30))
        code = (f"head = cq.Workplane('XY').polygon(6, {_f(e)}).extrude(-{_f(kh)}).edges('|Z').chamfer({_f(s * 0.04)})\n"
                f"shank = cq.Workplane('XY').circle({_f(d / 2)}).extrude({_f(length)}).faces('>Z').chamfer({_f(d * 0.08)})\n"
                "result = head.union(shank)\n")
        return code, [e, s, length + kh]
    if k == "csk_bolt":  # havşa başlı imbus (ISO 10642): uç Z=0, baş üst yüzü Z=length (aşağı bakan vida)
        d, length = g("d", 8), g("length", 20)
        dk, kh, s = csk(d)
        e = s / math.cos(math.radians(30))
        code = (f"shank = cq.Workplane('XY').circle({_f(d / 2)}).extrude({_f(length - kh)}).faces('<Z').chamfer({_f(d * 0.08)})\n"
                f"head = cq.Solid.makeCone({_f(d / 2)}, {_f(dk / 2)}, {_f(kh)}, cq.Vector(0, 0, {_f(length - kh)}))\n"
                f"sock = cq.Workplane('XY').workplane(offset={_f(length - kh * 0.6)}).polygon(6, {_f(e)}).extrude({_f(kh)})\n"
                "result = shank.union(cq.Workplane('XY').add(head)).cut(sock)\n")
        return code, [dk, dk, length]
    if k == "nut":
        d = g("d", 8)
        s, mh = _m(d)[0], _m(d)[2]
        e = s / math.cos(math.radians(30))
        if str(t.get("type", "")).lower() in ("nyloc", "lock", "kilitli"):  # ISO 7040: altıgen + naylon halka başlığı
            h = NYLOC_H.get(min(NYLOC_H, key=lambda q: abs(q - d)), d)
            hh = round(h * 0.72, 2)
            code = (f"hexb = cq.Workplane('XY').polygon(6, {_f(e)}).extrude({_f(hh)})\n"
                    f"cap = cq.Workplane('XY').workplane(offset={_f(hh)}).circle({_f(s * 0.95 / 2)}).extrude({_f(h - hh)})"
                    f".faces('>Z').edges().fillet({_f((h - hh) * 0.4)})\n"
                    f"result = hexb.union(cap).faces('>Z').workplane().hole({_f(d)})\n")
            return code, [e, s, h]
        code = (f"result = (cq.Workplane('XY').polygon(6, {_f(e)}).extrude({_f(mh)})"
                f".faces('>Z').workplane().hole({_f(d)}))\n")
        return code, [e, s, mh]
    if k == "washer":
        d = g("d", 8)
        d2, h = _m(d)[3], _m(d)[4]
        d2, h = g("od", d2), g("thickness", h)
        code = (f"result = cq.Workplane('XY').circle({_f(d2 / 2)}).circle({_f(g('id', d + 0.4 if d < 10 else d + 0.5) / 2)})"
                f".extrude({_f(h)})\n")
        return code, [d2, d2, h]
    if k == "pillow_block":  # ayaklı rulman yatağı: mil ekseni yerel X, eksen yüksekliği H, taban Z=0
        from .knowledge import pillow_dims
        q = pillow_dims(t)
        R = q["D"] / 2 + q["wall"]
        code = (f"base = cq.Workplane('XY').box({_f(q['W'])}, {_f(q['L'])}, {_f(q['base'])}, centered=(True, True, False))\n"
                f"web = cq.Workplane('XY').box({_f(q['W'])}, {_f(2 * R)}, {_f(q['H'])}, centered=(True, True, False))\n"
                f"boss = cq.Workplane('YZ').workplane(offset=-{_f(q['W'] / 2)}).center(0, {_f(q['H'])}).circle({_f(R)})"
                f".extrude({_f(q['W'])})\n"
                f"bore = cq.Workplane('YZ').workplane(offset=-{_f(q['W'])}).center(0, {_f(q['H'])}).circle({_f(q['D'] / 2)})"
                f".extrude({_f(2 * q['W'])})\n"
                f"holes = cq.Workplane('XY').pushPoints([(0, {_f(q['pitch'] / 2)}), (0, -{_f(q['pitch'] / 2)})])"
                f".circle({_f(q['hole'] / 2)}).extrude({_f(q['base'] + 1)})\n"
                "result = base.union(web).union(boss).cut(bore).cut(holes)\n")
        return code, [q["W"], q["L"], q["H"] + R]
    if k == "bearing":
        d, od, w = g("d", 20), g("D", 47), g("B", 14)
        ri = d / 2 + (od - d) * 0.18
        ro = od / 2 - (od - d) * 0.18
        code = (f"outer = cq.Workplane('XY').circle({_f(od / 2)}).circle({_f(ro)}).extrude({_f(w)})\n"
                f"inner = cq.Workplane('XY').circle({_f(ri)}).circle({_f(d / 2)}).extrude({_f(w)})\n"
                f"seal = cq.Workplane('XY').workplane(offset={_f(w * 0.15)}).circle({_f(ro + 0.01)}).circle({_f(ri - 0.01)})"
                f".extrude({_f(w * 0.7)})\n"
                "result = outer.union(inner).union(seal)\n")
        return code, [od, od, w]
    if k in ("shaft", "pin"):
        d, length = g("d", 20), g("length", 200)
        ch = min(d * 0.05, 1.0) if k == "shaft" else min(d * 0.1, 0.5)
        code = f"result = cq.Workplane('XY').circle({_f(d / 2)}).extrude({_f(length)}).edges().chamfer({_f(ch)})\n"
        return code, [d, d, length]
    if k == "disc":
        d, h = g("d", 60), g("thickness", 10)
        bore = g("bore", 0)
        code = f"result = cq.Workplane('XY').circle({_f(d / 2)}).extrude({_f(h)})\n"
        if bore > 0:
            code += f"result = result.faces('>Z').workplane().hole({_f(bore)})\n"
        return code, [d, d, h]
    if k == "tube":
        od, wall, length = g("od", 30), g("wall", 2), g("length", 500)
        code = f"result = cq.Workplane('XY').circle({_f(od / 2)}).circle({_f(od / 2 - wall)}).extrude({_f(length)})\n"
        return code, [od, od, length]
    if k == "rect_tube":  # kare/dikdörtgen kutu profil: kesit x × y, boy Z
        x, y, wall, length = g("x", 30), g("y", 30), g("wall", 2), g("length", 500)
        wall = min(wall, min(x, y) / 2 - 0.1) if min(x, y) > 0.4 else wall
        code = (f"result = cq.Workplane('XY').rect({_f(x)}, {_f(y)}).rect({_f(x - 2 * wall)}, {_f(y - 2 * wall)})"
                f".extrude({_f(length)})\n")
        # bağlantı delikleri: profilin bir duvarında, boy boyunca konumlar (hole_face: -x | +x | -y | +y)
        holes = [float(h) for h in (t.get("holes") or [])]
        if holes:
            face = str(t.get("hole_face", "-x"))
            sgn = -1.0 if face.startswith("-") else 1.0
            ax = face[-1]
            r = float(t.get("hole_d", 9)) / 2
            half = (x if ax == "x" else y) / 2
            for h in holes:
                o = sgn * (half + 1)
                pnt = f"cq.Vector({_f(o)}, 0, {_f(h)})" if ax == "x" else f"cq.Vector(0, {_f(o)}, {_f(h)})"
                dv = f"cq.Vector({_f(-sgn)}, 0, 0)" if ax == "x" else f"cq.Vector(0, {_f(-sgn)}, 0)"
                code += f"result = result.cut(cq.Workplane('XY').add(cq.Solid.makeCylinder({_f(r)}, {_f(wall + 2)}, {pnt}, {dv})))\n"
        return code, [x, y, length]
    if k in ("plate", "block"):
        x, y, z = g("x", 100), g("y", 100), g("z", 10 if k == "plate" else 50)
        code = f"result = cq.Workplane('XY').box({_f(x)}, {_f(y)}, {_f(z)}, centered=(True, True, False))\n"
        holes = t.get("holes") or []
        if holes:
            pts = ", ".join(f"({_f(h[0])}, {_f(h[1])})" for h in holes)
            if t.get("csk_d"):  # havşalı delik (90°): havşa başlı vida yüzeyle sıfır oturur
                code += (f"result = result.faces('>Z').workplane().pushPoints([{pts}])"
                         f".cskHole({_f(t.get('hole_d', 9))}, {_f(t['csk_d'])}, 90)\n")
            else:
                code += f"result = result.faces('>Z').workplane().pushPoints([{pts}]).hole({_f(t.get('hole_d', 9))})\n"
        return code, [x, y, z]
    raise ValueError(f"bilinmeyen şablon: {k}")

"""STEP parçasından SolidWorks özellik tarifi: model sormadan, geometriden (eskiz + ekstrüzyon katmanları, yan delikler).

Parça bir ana eksen boyunca dilimlenir: her katmanın kesiti bir eskiz, kalınlığı bir ekstrüzyondur. Başka yöne bakan yuvarlak
delikler önce doldurulur, sonra kesim olarak yazılır. Eş eksenli dairelerden oluşan parça tek döner gövde olur.
Küçük pahlar ve radyuslar atlanır; toplam hacim farkı TOL'u aşarsa tarif verilmez (parça içe aktarılır).

    python -I tarif.py a.step [b.step ...]  ->  @@JSON{"ok": true, "parts": [{"file", "blueprint" | null, "neden", "fark"}]}
"""
import json
import math
import sys

import cadquery as cq

TOL, EN_COK_ISLEM, EN_COK_KENAR = 0.015, 26, 90
DUZLEM = {2: ("Front", (0, 1), 1), 1: ("Top", (0, 2), 1), 0: ("Right", (2, 1), 1)}  # eksen -> düzlem adı, eskizin (u, v) eksenleri


def _r(v):
    return round(float(v), 4) + 0.0


def _yukle(path):
    s = cq.importers.importStep(path).solids().vals()
    if len(s) != 1:
        raise ValueError(f"{len(s)} gövde")
    return s[0]


def _delikler(s, ana):
    """Ana eksene paralel olmayan tam yuvarlak delikler: [(eksen, r, merkez, a0, a1)]."""
    grup = {}
    for f in s.Faces():
        if f.geomType() != "CYLINDER":
            continue
        c = f._geomAdaptor().Cylinder()
        d, p = c.Axis().Direction(), c.Axis().Location()
        dv, pv = (d.X(), d.Y(), d.Z()), [p.X(), p.Y(), p.Z()]
        k = max(range(3), key=lambda i: abs(dv[i]))
        if abs(dv[k]) < 0.9999 or k == ana:
            continue
        m, n = f.Center().toTuple(), f.normalAt(f.positionAt(*[(a + b) / 2 for a, b in (f._uvBounds()[:2], f._uvBounds()[2:])])).toTuple()
        q = f.positionAt(*[(a + b) / 2 for a, b in (f._uvBounds()[:2], f._uvBounds()[2:])]).toTuple()
        disa = sum((q[i] - pv[i]) * n[i] for i in range(3) if i != k)
        u0, u1 = f._uvBounds()[:2]
        b = f.BoundingBox()
        a0, a1 = ((b.xmin, b.xmax), (b.ymin, b.ymax), (b.zmin, b.zmax))[k]
        pv[k] = 0.0
        anahtar = (k, round(c.Radius(), 3), *(round(v, 2) for v in pv), disa < 0)
        g = grup.setdefault(anahtar, [0.0, [], pv])
        g[0] += u1 - u0
        g[1].append((a0, a1))
        del m
    out = []
    for (k, r, *_xyz, delik), (tur, ar, pv) in grup.items():
        if delik and tur > 2 * math.pi * 0.98:
            ar.sort()
            bir = [list(ar[0])]
            for a0, a1 in ar[1:]:  # aralıklı aynı delikler (iki kulak) ayrı kesilir
                if a0 <= bir[-1][1] + 0.01:
                    bir[-1][1] = max(bir[-1][1], a1)
                else:
                    bir.append([a0, a1])
            out += [(k, r, tuple(pv), a0, a1) for a0, a1 in bir]
    return out


def _sil(k, r, p, a0, a1):
    e = [0.0, 0.0, 0.0]
    e[k] = 1.0
    b = list(p)
    b[k] = a0
    return cq.Solid.makeCylinder(r, a1 - a0, cq.Vector(*b), cq.Vector(*e))


def _kontur(w, u, v):
    """Tel -> eskiz öğeleri (sıralı); düz çizgi ve daire dışındaki eğri için None."""
    kal, out = [], []
    for e in w.Edges():
        t = e.geomType()
        if t == "CIRCLE" and e.IsClosed():
            c = e.arcCenter().toTuple()
            return [{"type": "circle", "center": [_r(c[u]), _r(c[v])], "radius": _r(e.radius())}]
        if t not in ("LINE", "CIRCLE"):
            return None
        a, m, b = (tuple(_r(e.positionAt(q).toTuple()[i]) for i in (u, v)) for q in (0, 0.5, 1))
        kal.append((t, a, m, b))
    son = None
    while kal:
        i = 0 if son is None else next((i for i, (_t, a, _m, b) in enumerate(kal) if math.dist(a, son) < 2e-3 or math.dist(b, son) < 2e-3), None)
        if i is None:
            return None
        t, a, m, b = kal.pop(i)
        if son is not None and math.dist(a, son) >= 2e-3:
            a, b = b, a
        a = son or a
        if t == "LINE" and math.dist(a, b) < 0.06:
            continue
        out.append({"type": "line", "start": list(a), "end": list(b)} if t == "LINE" else
                   {"type": "arc_3pt", "start": list(a), "mid": list(m), "end": list(b)})
        son = b
    while len(out) > 3 and out[-1]["type"] == "line" and math.dist(out[-1]["start"], out[0]["start"]) < 0.06:
        out.pop()
    if len(out) > 1:
        out[-1]["end"] = list(out[0]["start"])
    return out


def _katmanlar(s, ana):
    b = s.BoundingBox()
    lo, hi = ((b.xmin, b.xmax), (b.ymin, b.ymax), (b.zmin, b.zmax))[ana]
    zs = sorted({round(v.toTuple()[ana], 3) for v in s.Vertices()} | {round(lo, 3), round(hi, 3)})
    zs = [z for i, z in enumerate(zs) if i == 0 or z - zs[i - 1] > 0.01]
    boy = 4 * max(b.xlen, b.ylen, b.zlen)
    n = [0.0, 0.0, 0.0]
    n[ana] = 1.0
    ad, (u, v), _ = DUZLEM[ana]
    out = []
    for z0, z1 in zip(zs, zs[1:]):
        o = [b.center.x, b.center.y, b.center.z]
        o[ana] = (z0 + z1) / 2
        kes = s.intersect(cq.Face.makePlane(boy, boy, cq.Vector(*o), cq.Vector(*n)))
        yuz = []
        for f in kes.Faces():
            dis, ic = _kontur(f.outerWire(), u, v), [_kontur(w, u, v) for w in f.innerWires()]
            if dis is None or any(x is None for x in ic):
                raise ValueError("eğrisel kesit")
            yuz.append((f.Area(), dis, ic))
        if not yuz:
            raise ValueError("boş katman")
        anahtar = json.dumps(sorted([_imza(y) for y in yuz]))
        if out and out[-1]["imza"] == anahtar:
            out[-1]["z1"] = z1
        else:
            out.append({"z0": z0, "z1": z1, "yuz": yuz, "imza": anahtar, "alan": sum(y[0] for y in yuz)})
    return ad, out


def _imza(y):
    p = [round(y[0], 2)]
    for w in (y[1], *y[2]):
        for e in w:
            p += [round(c, 2) for c in (e.get("center") or e["start"])]
    return [p[0], *sorted(p[1:])]


def _sadelestir(kat, v_top):
    """Pah ve küçük radyusun ince katmanları komşusuna katılır (toplam hacim payı küçükse)."""
    while len(kat) > 1:
        i = min(range(len(kat)), key=lambda q: kat[q]["z1"] - kat[q]["z0"])
        k = kat[i]
        kom = [kat[j] for j in (i - 1, i + 1) if 0 <= j < len(kat)]
        en = min(kom, key=lambda q: abs(q["alan"] - k["alan"]))
        h = k["z1"] - k["z0"]
        if h > 2.01 or abs(en["alan"] - k["alan"]) * h > 0.004 * v_top:
            return
        en["z0"], en["z1"] = min(en["z0"], k["z0"]), max(en["z1"], k["z1"])
        kat.pop(i)


def _dene(s, ana):
    delik = _delikler(s, ana)
    dolu = s
    for d in delik:
        dolu = dolu.fuse(_sil(*d))
    dolu = dolu.clean()
    if len(dolu.Solids()) != 1:
        raise ValueError("doldurulan delik gövdeyi böldü")
    dolu = dolu.Solids()[0]
    ad, kat = _katmanlar(dolu, ana)
    V = s.Volume()
    _sadelestir(kat, V)
    # dilimin kesiti ortadan alınır: pahlı katmanlarda alan x boy gerçek hacme yakın çıkar
    eksenel = [k["yuz"][0] for k in kat if len(k["yuz"]) == 1]
    c0 = (0.0, 0.0)
    daire = [y for y in eksenel if y[1][0]["type"] == "circle" and math.dist(y[1][0]["center"], c0) < 0.005
             and all(w[0]["type"] == "circle" and math.dist(w[0]["center"], c0) < 0.005 for w in y[2]) and len(y[2]) < 2]
    if len(daire) == len(kat) > 1 and not any(kat[i]["yuz"][0][2] and i and not kat[i - 1]["yuz"][0][2] and i + 1 < len(kat)
                                              and not kat[i + 1]["yuz"][0][2] for i in range(len(kat))):
        harf = "xyz"[ana]
        ops = [{"op": "RevolveBoss", "axis": harf, "sections": [
            {"d": _r(2 * k["yuz"][0][1][0]["radius"]), "z0": _r(k["z0"]), "z1": _r(k["z1"])} for k in kat]}]
        ic = [{"d": _r(2 * k["yuz"][0][2][0][0]["radius"]), "z0": _r(k["z0"]), "z1": _r(k["z1"])} for k in kat if k["yuz"][0][2]]
        if ic:
            ops.append({"op": "RevolveCut", "axis": harf, "sections": ic})
    else:
        i0 = max(range(len(kat)), key=lambda i: (len(kat[i]["yuz"]) == 1, kat[i]["alan"] * (kat[i]["z1"] - kat[i]["z0"])))
        sira = [i0, *range(i0 - 1, -1, -1), *range(i0 + 1, len(kat))]
        ops = []
        # bütün katmanlarda aynı olan delikler tek kesim olur: düzenlemesi kolay
        ortak = [w for w in kat[i0]["yuz"][0][2] if w[0]["type"] == "circle" and all(any(w == x for y in k["yuz"] for x in y[2]) for k in kat)]
        for i in sira:
            k = kat[i]
            for _a, dis, ic in k["yuz"]:
                ops.append({"op": "SketchExtrudeBoss", "plane": ad, "offset_mm": _r(k["z0"]), "depth_mm": _r(k["z1"] - k["z0"]),
                            "entities": dis + [e for w in ic if w not in ortak for e in w]})
        for w in ortak:
            ops.append({"op": "SketchExtrudeCut", "plane": ad, "offset_mm": _r(kat[0]["z0"]), "depth_mm": _r(kat[-1]["z1"] - kat[0]["z0"]), "entities": w})
    for k, r, p, a0, a1 in delik:
        dad, (u, v), _ = DUZLEM[k]
        ops.append({"op": "SketchExtrudeCut", "plane": dad, "offset_mm": _r(a0), "depth_mm": _r(a1 - a0),
                    "entities": [{"type": "circle", "center": [_r(p[u]), _r(p[v])], "radius": _r(r)}]})
    fark = _fark(s, kat, ana, delik)
    return fark, ops


def _fark(s, kat, ana, delik):
    """Tarifi CadQuery'de kurup parçayla karşılaştırır: SolidWorks'e boşuna gitmesin."""
    n = [0.0, 0.0, 0.0]
    n[ana] = 1.0
    _ad, (u, v), _ = DUZLEM[ana]
    g = None

    def nokta(p, z):
        q = [0.0, 0.0, 0.0]
        q[u], q[v], q[ana] = p[0], p[1], z
        return cq.Vector(*q)

    def tel(w, z):
        if w[0]["type"] == "circle":
            return cq.Wire.makeCircle(w[0]["radius"], nokta(w[0]["center"], z), cq.Vector(*n))
        return cq.Wire.assembleEdges([cq.Edge.makeLine(nokta(e["start"], z), nokta(e["end"], z)) if e["type"] == "line" else
                                      cq.Edge.makeThreePointArc(*(nokta(e[q], z) for q in ("start", "mid", "end"))) for e in w])
    for k in kat:
        for _a, dis, ic in k["yuz"]:
            p = cq.Solid.extrudeLinear(tel(dis, k["z0"]), [tel(w, k["z0"]) for w in ic], cq.Vector(*(c * (k["z1"] - k["z0"]) for c in n)))
            g = p if g is None else g.fuse(p)
    for d in delik:
        g = g.cut(_sil(*d))
    return (s.cut(g).Volume() + g.cut(s).Volume()) / s.Volume()


def tarif(path):
    s = _yukle(path)
    en, neden = None, "katmanlı eskizle kurulamıyor"
    for ana in (2, 1, 0):
        try:
            fark, ops = _dene(s, ana)
        except Exception as e:  # noqa: BLE001
            neden = str(e)[:160]
            continue
        kenar = sum(len(o.get("entities") or []) for o in ops)
        if fark > TOL or len(ops) > EN_COK_ISLEM or kenar > EN_COK_KENAR:
            neden = f"fark %{fark * 100:.1f}, {len(ops)} işlem, {kenar} kenar"
            continue
        puan = len(ops) + kenar * 0.05 + fark * 100
        if en is None or puan < en[0]:
            en = (puan, fark, ops)
    b = s.BoundingBox()
    if not en:
        return {"file": path, "blueprint": None, "neden": neden}
    return {"file": path, "fark": round(en[1], 5), "blueprint": {
        "part_type": "parça", "bounding_box_mm": {"x": _r(b.xlen), "y": _r(b.ylen), "z": _r(b.zlen)}, "operations": en[2]}}


def main():
    out = []
    for f in sys.argv[1:]:
        try:
            out.append(tarif(f))
        except Exception as e:  # noqa: BLE001
            out.append({"file": f, "blueprint": None, "neden": str(e)[:200]})
    print("@@JSON" + json.dumps({"ok": True, "parts": out}))


if __name__ == "__main__":
    main()

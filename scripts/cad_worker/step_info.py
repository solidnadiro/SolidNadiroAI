"""STEP bilgisi ve karşılaştırma (CadQuery ortamında çalışır, ağ ya da dosya yazma yok).

    python -I step_info.py info a.step [b.step ...]   -> her dosya: kutu (min/max), hacim, yüz sayıları, silindirler
    python -I step_info.py compare a.step b.step      -> iki gövdenin hacimleri ve fark hacimleri (a-b, b-a)
Çıktı tek satır: @@JSON{...}
"""
import json
import sys


def _load(path):
    import cadquery as cq
    shp = cq.importers.importStep(path)
    solids = shp.solids().vals()
    if not solids:
        raise ValueError(f"katı yok: {path}")
    s = solids[0]
    for o in solids[1:]:
        s = s.fuse(o)
    return s


def _bbox(s):
    b = s.BoundingBox()
    return [round(b.xmin, 3), round(b.ymin, 3), round(b.zmin, 3)], [round(b.xmax, 3), round(b.ymax, 3), round(b.zmax, 3)]


def info(path):
    s = _load(path)
    lo, hi = _bbox(s)
    kinds, cyl = {}, []
    for f in s.Faces():
        t = f.geomType()
        kinds[t] = kinds.get(t, 0) + 1
        if t == "CYLINDER":
            try:
                c = f._geomAdaptor().Cylinder()
                ax = c.Axis()
                d, p = ax.Direction(), ax.Location()
                cyl.append({"r": round(c.Radius(), 3), "axis": [round(d.X(), 3), round(d.Y(), 3), round(d.Z(), 3)],
                            "at": [round(p.X(), 2), round(p.Y(), 2), round(p.Z(), 2)]})
            except Exception:  # noqa: BLE001
                pass
    uniq, seen = [], set()
    for c in cyl:  # aynı eksen ve yarıçaplı yüzler (yarım silindirler) tek satır
        k = (c["r"], tuple(c["axis"]), tuple(round(v, 1) for v in c["at"]))
        if k not in seen:
            seen.add(k)
            uniq.append(c)
    return {"file": path, "min": lo, "max": hi, "volume": round(s.Volume(), 2), "faces": sum(kinds.values()),
            "face_types": kinds, "cylinders": uniq[:40]}


def compare(a, b):
    sa, sb = _load(a), _load(b)
    va, vb = sa.Volume(), sb.Volume()
    try:
        dab = sa.cut(sb).Volume()
        dba = sb.cut(sa).Volume()
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"boolean: {e}", "vol_a": va, "vol_b": vb}
    la, ha = _bbox(sa)
    lb, hb = _bbox(sb)
    rel = (dab + dba) / max(va, 1e-9)
    return {"ok": True, "vol_a": round(va, 2), "vol_b": round(vb, 2), "a_minus_b": round(dab, 2),
            "b_minus_a": round(dba, 2), "rel_diff": round(rel, 5), "bbox_a": [la, ha], "bbox_b": [lb, hb],
            "bbox_shift": round(max(abs(x - y) for x, y in zip(la + ha, lb + hb)), 3)}


def main():
    mode, files = sys.argv[1], sys.argv[2:]
    try:
        if mode == "info":
            out = {"ok": True, "parts": [info(f) for f in files]}
        elif mode == "compare":
            out = compare(files[0], files[1])
        else:
            out = {"ok": False, "error": f"bilinmeyen kip: {mode}"}
    except Exception as e:  # noqa: BLE001
        out = {"ok": False, "error": str(e)[:500]}
    print("@@JSON" + json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()

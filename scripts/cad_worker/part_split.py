"""Kullanıcının verdiği STEP'leri tek tek parçalara ayırır ve ölçer (CadQuery ortamında çalışır).

    python -I part_split.py <çıktı klasörü> a.step [b.step ...]
Montaj STEP'inin her benzersiz parçası kendi adıyla ayrı STEP olur. Parça, montajda kullanımı kolay olsun diye yerel
koordinata alınır: ana silindir ekseni Z'ye çevrilip orijinden geçirilir, alt ucu Z=0 (silindir yoksa kutu X/Y'de ortalı).
Çıktı tek satır: @@JSON{"ok": true, "parts": [{"file", "name", "adet", "kutu", "hacim", "silindirler", "duzler"}]}
"""
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
import cadquery as cq  # noqa: E402
from OCP.TopAbs import TopAbs_REVERSED  # noqa: E402


def ascii_name(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s).translate(str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")))
    return re.sub(r"[^A-Za-z0-9_\-]+", "_", s.encode("ascii", "ignore").decode()).strip("_")[:50] or "parca"


def leaves(path: str) -> list:
    """[(ad, şekil)] — montaj yapısı okunamazsa dosyadaki katılar."""
    out = []
    try:
        asm = cq.Assembly.importStep(path)
        for name, ch in asm.traverse():
            if ch.obj is None:
                continue
            shp = ch.obj if isinstance(ch.obj, cq.Shape) else ch.obj.val()
            out.append((str(name).split("/")[-1], shp))
    except Exception:  # noqa: BLE001 - tek parça STEP'i ya da adsız yapı
        out = []
    if not out:
        for v in cq.importers.importStep(path).vals():
            out += [(Path(path).stem, s) for s in (v.Solids() or [v])]
    rows = []
    for name, shp in out:
        sol = shp.Solids()
        rows += [(name if len(sol) == 1 else f"{name}_{i + 1}", s) for i, s in enumerate(sol)]
    return rows


def cylinders(s) -> list[dict]:
    out = {}
    for f in s.Faces():
        if f.geomType() != "CYLINDER":
            continue
        c = f._geomAdaptor().Cylinder()
        d, p = c.Axis().Direction(), c.Axis().Location()
        ax = (d.X(), d.Y(), d.Z())
        if max(ax, key=abs) < 0:
            ax = tuple(-v for v in ax)
        t = sum(a * q for a, q in zip(ax, (p.X(), p.Y(), p.Z())))
        at = tuple(q - t * a for a, q in zip(ax, (p.X(), p.Y(), p.Z())))  # eksenin orijine en yakın noktası
        k = (round(c.Radius(), 2), tuple(round(v, 2) + 0.0 for v in ax), tuple(round(v, 1) + 0.0 for v in at))
        r = out.setdefault(k, {"r": c.Radius(), "ax": ax, "at": at, "alan": 0.0, "faces": []})
        r["alan"] += f.Area()
        r["faces"].append(f)
    return sorted(out.values(), key=lambda r: -r["alan"])


def to_local(s):
    cyl = cylinders(s)
    if cyl:
        yon: dict = {}
        for c in cyl:  # en çok silindir alanı taşıyan yön = ana yön
            k = tuple(round(v, 2) for v in c["ax"])
            yon.setdefault(k, [0.0, c["ax"]])[0] += c["alan"]
        d = cq.Vector(*max(yon.values(), key=lambda v: v[0])[1])
        z = cq.Vector(0, 0, 1)
        n = d.cross(z)
        if n.Length > 1e-9:
            s = s.moved(cq.Location(cq.Vector(), n, math.degrees(d.getAngle(z))))
        # eksen: gövdenin ortasından geçen silindir; yoksa gövdeye hâkim büyük silindir; o da yoksa kutu ortası
        b = s.BoundingBox()
        cx, cy, half = (b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2, max(b.xlen, b.ylen) / 2
        par = [c for c in cylinders(s) if abs(c["ax"][2]) > 0.999]
        orta = [c for c in par if math.hypot(c["at"][0] - cx, c["at"][1] - cy) < 0.03 * half]
        buyuk = [c for c in par if c["r"] > 0.4 * half]
        ek = max(orta or buyuk, key=lambda c: c["alan"], default=None)
        if ek:
            cx, cy = ek["at"][0], ek["at"][1]
    else:
        b = s.BoundingBox()
        cx, cy = (b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2
    b = s.BoundingBox()
    return s.moved(cq.Location(cq.Vector(-cx, -cy, -b.zmin)))


def describe(s) -> dict:
    b = s.BoundingBox()
    cyl = []
    for c in cylinders(s):
        if abs(c["ax"][2]) < 0.999:
            continue
        zs = [v for f in c["faces"] for v in (f.BoundingBox().zmin, f.BoundingBox().zmax)]
        ic = c["faces"][0].wrapped.Orientation() == TopAbs_REVERSED  # ters yönlü silindir yüzü = delik
        cyl.append({"cap": round(2 * c["r"], 3), "tur": "delik" if ic else "dış", "x": round(c["at"][0], 2),
                    "y": round(c["at"][1], 2), "z": [round(min(zs), 2), round(max(zs), 2)]})
    duz = {}
    for f in s.Faces():
        if f.geomType() == "PLANE" and abs(f.normalAt().z) > 0.999:
            z = round(f.Center().z, 2) + 0.0
            duz[z] = duz.get(z, 0.0) + f.Area()
    return {"kutu": [round(v, 3) + 0.0 for v in (b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax)],
            "hacim": round(s.Volume(), 1), "silindirler": cyl[:14],
            "duzler": [[z, round(a, 1)] for z, a in sorted(duz.items(), key=lambda t: -t[1])[:10]]}


def main():
    out_dir = Path(sys.argv[1])
    out_dir.mkdir(parents=True, exist_ok=True)
    uniq: list[dict] = []
    for path in sys.argv[2:]:
        for name, s in leaves(path):
            sig = (round(s.Volume(), 1), round(s.Area(), 1), len(s.Faces()))
            old = next((u for u in uniq if u["sig"] == sig), None)
            if old:
                old["adet"] += 1
                continue
            uniq.append({"sig": sig, "name": ascii_name(name), "adet": 1, "s": s})
    used, parts = set(), []
    for u in uniq:
        fn, i = u["name"], 2
        while fn.lower() in used:
            fn, i = f"{u['name']}_{i}", i + 1
        used.add(fn.lower())
        loc = to_local(u["s"])
        f = out_dir / f"{fn}.step"
        cq.exporters.export(cq.Workplane().add(loc), str(f))
        parts.append({"file": f.name, "name": fn, "adet": u["adet"], **describe(loc)})
    return {"ok": True, "parts": parts}


try:
    res = main()
except Exception as e:  # noqa: BLE001
    res = {"ok": False, "error": f"{type(e).__name__}: {e}"[:500]}
print("@@JSON" + json.dumps(res, ensure_ascii=False))

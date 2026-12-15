"""Koloni montajcısı (ayrı ortam: .venv_cad). Girdi: project_tree.json yolu, proje klasörü.
En alttaki alt montajlardan başlayıp yukarı doğru cq.Assembly kurar; her alt montajın ve ana montajın STEP'ini yazar.
stdout'a @@JSON ile sonuç basar. Yalnız yerel dosya okur/yazar."""
import json, sys, traceback
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
tree_path, proj = Path(sys.argv[1]), Path(sys.argv[2])
out = {"ok": False}
try:
    import cadquery as cq
    tree = json.loads(tree_path.read_text(encoding="utf-8"))
    nodes = {n["id"]: n for n in tree["nodes"]}
    kids = {}
    for n in tree["nodes"]:
        kids.setdefault(n.get("parent_id"), []).append(n)
    root = next(n for n in tree["nodes"] if not n.get("parent_id"))
    shapes = {}

    def loc(v):
        x, y, z, rx, ry, rz = (list(v) + [0] * 6)[:6]
        L = cq.Location(cq.Vector(x, y, z))
        # dönüş sırası: önce X, sonra Y, sonra Z (sabit eksenler) -> T * Rz * Ry * Rx
        for axis, ang in (((0, 0, 1), rz), ((0, 1, 0), ry), ((1, 0, 0), rx)):
            if ang:
                L = L * cq.Location(cq.Vector(0, 0, 0), cq.Vector(*axis), ang)
        return L

    def step_for(n):
        src = n if n.get("is_unique", True) else nodes.get(n.get("ref_id") or "", n)
        p = (src.get("artifacts") or {}).get("step_path", "")
        if not p or not Path(p).exists():
            raise FileNotFoundError(f"{n['id']}: STEP yok ({p or '-'})")
        if p not in shapes:
            shapes[p] = cq.importers.importStep(p).val()
        return shapes[p]

    written, skipped = [], []
    colors = [(0.75, 0.75, 0.78), (0.2, 0.45, 0.8), (0.85, 0.45, 0.15), (0.3, 0.65, 0.35), (0.55, 0.55, 0.6)]

    def build(n, depth=0):
        a = cq.Assembly(name=n["id"])
        for c in kids.get(n["id"], []):
            if c["type"] in ("part", "standard_part"):
                try:
                    shp = step_for(c)
                except FileNotFoundError as e:
                    skipped.append(str(e))
                    continue
                src = c if c.get("is_unique", True) else nodes.get(c.get("ref_id") or "", c)
                rgb = c.get("color") or src.get("color") or colors[sum(map(ord, c["id"])) % len(colors)]
                col = cq.Color(*rgb)
                base = (c.get("name") or c["id"]).replace(" ", "_")
                for i, v in enumerate(c.get("instances") or [[0] * 6]):
                    a.add(shp, name=f"{base}-{c['id']}#{i + 1}", loc=loc(v), color=col)
            else:
                for i, v in enumerate(c.get("instances") or [[0] * 6]):
                    sub = build(c, depth + 1)  # her konum için ayrı kopya (aynı nesne iki kez eklenemez)
                    sub.name = f"{c['id']}#{i + 1}"
                    a.add(sub, name=sub.name, loc=loc(v))
        target = proj / "assemblies" / f"{n['id']}.step"
        if str(target) not in written:
            target.parent.mkdir(parents=True, exist_ok=True)
            if hasattr(a, "export"):
                a.export(str(target))
            else:
                a.save(str(target))
            written.append(str(target))
        return a

    top = build(root)
    final = proj / f"{tree['project_meta'].get('slug') or root['id']}.step"
    if hasattr(top, "export"):
        top.export(str(final))
    else:
        top.save(str(final))
    bb = top.toCompound().BoundingBox()
    out = {"ok": True, "step": str(final), "sub_assemblies": written,
           "bbox_mm": [round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)],
           "instances": sum(1 for _ in top.traverse()) - 1, "skipped": skipped}
except Exception as e:  # noqa: BLE001
    tb = traceback.format_exc().strip().splitlines()
    out = {"ok": False, "error": f"{type(e).__name__}: {e}", "trace": "\n".join(tb[-4:])}
print("@@JSON" + json.dumps(out, ensure_ascii=False))

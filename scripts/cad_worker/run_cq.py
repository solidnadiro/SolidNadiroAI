"""CadQuery çalıştırıcı (ayrı ortam: .venv_cad). Girdi: kod dosyası, çıktı STEP yolu. stdout'a JSON yazar.
Kod `result` (ya da `r`, `part`, `shape`) değişkeninde katı bırakmalı. Yalnız yerel çalışır."""
import json, sys, traceback
sys.stdout.reconfigure(encoding="utf-8")
code_path, step_path = sys.argv[1], sys.argv[2]
out = {"ok": False}
try:
    import cadquery as cq
    src = open(code_path, encoding="utf-8").read()
    import ast
    ALLOWED = {"cadquery", "math", "numpy", "types", "dataclasses", "typing"}
    for node in ast.walk(ast.parse(src)):  # model çıktısı güvenilmez: yalnız CAD kodu
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            if any(m.split(".")[0] not in ALLOWED for m in mods):
                raise ValueError("İzin verilmeyen import: " + ", ".join(mods))
        if isinstance(node, ast.Name) and node.id in {"open", "eval", "exec", "compile", "__import__", "globals", "getattr", "setattr", "input"}:
            raise ValueError("İzin verilmeyen çağrı: " + node.id)
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise ValueError("İzin verilmeyen öznitelik: " + node.attr)
    ns = {"cq": cq, "__name__": "__cq__"}
    exec(compile(src, "model.py", "exec"), ns)
    obj = next((ns[k] for k in ("result", "r", "part", "shape", "model") if k in ns), None)
    if obj is None:
        cands = [v for v in ns.values() if isinstance(v, (cq.Workplane, cq.Shape, cq.Assembly))]
        obj = cands[-1] if cands else None
    if obj is None:
        raise ValueError("Kod 'result' adında bir katı bırakmadı")
    if isinstance(obj, cq.Assembly):
        obj = obj.toCompound()
    shp = obj.val() if isinstance(obj, cq.Workplane) and len(obj.vals()) == 1 else (
        cq.Compound.makeCompound(obj.vals()) if isinstance(obj, cq.Workplane) else obj)
    if not shp.isValid():
        raise ValueError("Geçersiz katı")
    bb = shp.BoundingBox()
    cq.exporters.export(cq.Workplane().add(shp), step_path)
    out = {"ok": True, "step": step_path, "size_mm": [round(bb.xlen, 3), round(bb.ylen, 3), round(bb.zlen, 3)],
           "volume_mm3": round(shp.Volume(), 2), "solids": len(shp.Solids())}
except Exception as e:  # noqa: BLE001
    tb = traceback.format_exc().strip().splitlines()
    out = {"ok": False, "error": f"{type(e).__name__}: {e}", "trace": "\n".join(tb[-4:])}
print("@@JSON" + json.dumps(out, ensure_ascii=False))

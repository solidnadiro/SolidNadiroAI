"""STEP dosyalarının yerel sınır kutuları (ayrı ortam: .venv_cad). Girdi: STEP yolları. stdout: @@JSON {yol: [lo, hi]}."""
import json, sys
sys.stdout.reconfigure(encoding="utf-8")
out = {}
try:
    import cadquery as cq
    for p in sys.argv[1:]:
        try:
            bb = cq.importers.importStep(p).val().BoundingBox()
            out[p] = [[round(bb.xmin, 3), round(bb.ymin, 3), round(bb.zmin, 3)],
                      [round(bb.xmax, 3), round(bb.ymax, 3), round(bb.zmax, 3)]]
        except Exception as e:  # noqa: BLE001
            out[p] = {"error": str(e)}
except Exception as e:  # noqa: BLE001
    out = {"error": str(e)}
print("@@JSON" + json.dumps(out, ensure_ascii=False))

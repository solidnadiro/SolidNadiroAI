"""Test düzeneğindeki (SolidWorks'te doğrulanmış) parçalardan few-shot örnek kütüphanesi üretir:
backend/nadiroforge/fewshot_data.py (açıklama -> özellik JSON çiftleri)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"D:\NadiroForge_AI\backend")
import importlib.util
spec = importlib.util.spec_from_file_location("benchcases", os.path.join(os.path.dirname(__file__), "bench.py"))
src = open(spec.origin, encoding="utf-8").read()
src = src[:src.index("def build(")]  # yalnız CASES (SolidWorks'e bağlanmadan)
ns = {"__file__": spec.origin}
exec(src.replace("import annot", "").replace("from nadiroforge import drawing_vector as dv, drawing_csg as dc", ""), ns)
from nadiroforge import drawing_csg as dc
NAMES = {"plaka_delikli": "plate with a center hole and 4 corner holes", "l_braket": "L bracket with two base holes",
         "u_kanal": "U channel", "kanal_baglanti": "link plate with two round ends and holes",
         "kademeli_blok": "stepped block", "flans": "round flange with center bore and 6 bolt holes",
         "kol": "connecting lever: two bosses joined by a thinner web", "cepli_plaka": "plate with a rectangular pocket",
         "capraz_delikli": "block with a cross hole through the side", "t_profil": "T profile bar",
         "mil": "stepped shaft (turned)", "burc": "flanged bushing with through bore (turned)"}
out = []
for name, feats in ns["CASES"].items():
    s, _ = dc.normalize({"object": name, "features": feats})
    out.append({"name": name, "title": NAMES.get(name, name), "describe": dc.describe(s),
                "json": {"object": NAMES.get(name, name), "features": feats}})
dst = r"D:\NadiroForge_AI\backend\nadiroforge\fewshot_data.py"
open(dst, "w", encoding="utf-8").write('"""Otomatik üretildi: scripts/bench/make_fewshot.py (SolidWorks\'te doğrulanmış parçalar)."""\nEXAMPLES = '
                                       + json.dumps(out, ensure_ascii=False, indent=1) + "\n")
print(len(out), "örnek ->", dst)

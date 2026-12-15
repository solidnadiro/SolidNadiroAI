"""SolidWorks API dizinini (RAG) bu bilgisayarda kurar ve bir test sorgusu çalıştırır.

Kaynak: kurulu SolidWorks'ün tür kütüphaneleri + SolidNadiro'nun kendi örnekleri. Program ilk açılışta bunu
kendisi yapar; bu betik geliştirme ve kurulum derlemesi içindir.

Kullanım:  .venv\\Scripts\\python.exe rag\\build_index.py [--examples-only] [--query "..."]
  --examples-only  yalnızca rag\\own_examples.json dosyasını üretir (kurulum paketine girer)
"""
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from nadiroforge import rag  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--examples-only", action="store_true")
ap.add_argument("--query", default="create extrude boss feature from sketch rectangle")
a = ap.parse_args()

n = rag.write_own_examples(ROOT / "backend" / "nadiroforge", ROOT / "rag" / "own_examples.json")
print(f"Kendi örneklerimiz: {n} -> rag\\own_examples.json")
if a.examples_only:
    sys.exit(0)

eng = rag.RagEngine()
t = time.time()
r = eng.build(True)
print(f"Dizin hazır: {r['chunks']} parça ({r['api']} API, {r['examples']} örnek), {time.time() - t:.0f} sn")
print(f"\nTest sorgusu: {a.query}")
for h in eng.query(a.query, 5):
    print(f"  {h['score']:.3f}  {h['title']}")

"""SolidWorks açıkken 3 canlı senaryo (pytest dışı): L braket (CAD-IR), sac U profil + DXF, metin komutu.
Çalıştır: tests\\run_live_benchmarks.bat  (backend kapalı olabilir; doğrudan köprü + ajan kullanılır)"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nadiroforge.sw_tools import BRIDGE  # noqa: E402
from test_cad_ir_and_sanitizer import l_bracket  # noqa: E402

results = []


def close_test_docs():  # test belgelerini kaydetmeden kapat; pencere birikince SW çöker
    docs = BRIDGE.run_tool("list_open_documents", {}).get("documents", [])
    keep = {d["title"] for d in before}
    BRIDGE.run_tool("close_documents", {"titles": [d["title"] for d in sorted(docs, key=lambda d: d["type"] != 3)
                                                   if d["title"] not in keep]})


def check(name, ok, info):
    results.append((name, ok))
    print(("✅ " if ok else "❌ ") + name, json.dumps(info, ensure_ascii=False, default=str)[:600])
    close_test_docs()


def close(a, b, tol=0.6):
    return a is not None and all(abs(x - y) <= tol for x, y in zip(sorted(a), sorted(b)))


BRIDGE.call(BRIDGE._app, timeout=120)
before = BRIDGE.run_tool("list_open_documents", {}).get("documents", [])
t = time.time()
# Test 1: L braket 50x75x35, 10 mm et, alt ucu R25, Ø25 delik (CAD-IR -> build_blueprint)
with BRIDGE.undo_group("Test 1"):
    r = BRIDGE.run_tool("build_blueprint", {"blueprint": l_bracket()})
st = r.get("state") or {}
check("Test 1 L braket", r.get("ok") and close(st.get("bbox_mm"), [50, 75, 35]) and not st.get("feature_errors"),
      {**st, "warnings": r.get("warnings"), "s": round(time.time() - t, 1)})

# Test 2: sac U profil 100x60 taban, 2 mm, iki kenarda 30 mm 90° flanş + DXF açılımı (ölçüler iç ölçü: dış 104x32)
t = time.time()
r = BRIDGE.run_tool("create_sheet_metal_part", {"profile": [{"length": 30}, {"length": 100, "angle": 90},
                                                            {"length": 30, "angle": 90}],
                                                "width_mm": 60, "thickness_mm": 2, "bend_radius_mm": 2})
st = BRIDGE.run_tool("get_model_state", {})
BRIDGE.run_tool("save_document", {})
ex = BRIDGE.run_tool("export_files", {"scope": "active", "formats": ["dxf"]})
check("Test 2 sac U profil + DXF", r.get("ok") and ex.get("ok") and close(st.get("bbox_mm"), [104, 32, 60], 1),
      {"bbox": st.get("bbox_mm"), "dxf": ex.get("files") or ex.get("file") or ex.get("error"),
       "s": round(time.time() - t, 1)})

# Test 3: metin komutu (ajan: plan -> araçlar -> durum)
from nadiroforge.agent import Agent  # noqa: E402

t = time.time()
ag = Agent(lambda ev: print("  ·", ev.get("type"), str(ev.get("text") or ev.get("steps") or ev.get("name") or "")[:160]))
res = ag.run_text("100x60x20 mm blok çiz, ortasına Ø15 boydan boya delik aç, üst 4 kenara R3 radyüs at", heal=False)
st = BRIDGE.run_tool("get_model_state", {})
feats = " ".join(st.get("features") or [])
check("Test 3 metin komutu", res.get("ok") and close(st.get("bbox_mm"), [100, 60, 20])
      and ("Fillet" in feats or "Radyus" in feats or "Radyüs" in feats) and not st.get("feature_errors"),
      {"bbox": st.get("bbox_mm"), "features": st.get("features"), "s": round(time.time() - t, 1)})

print(f"\nSONUÇ: {sum(ok for _, ok in results)}/{len(results)} geçti")
sys.exit(0 if all(ok for _, ok in results) else 1)

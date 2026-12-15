"""Canlı SolidWorks araç zinciri testi (pytest dışı). SolidWorks açık değilse başlatır."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nadiroforge.sw_tools import BRIDGE  # noqa: E402

BRIDGE.on_log = print
fails = []


def T(name, **args):
    r = BRIDGE.run_tool(name, args)
    if not r.get("ok"):
        fails.append((name, r.get("error") or r.get("errors")))
    return r


t0 = time.time()
BRIDGE.call(BRIDGE._app, launch=True, timeout=600)
print("SW bağlandı", f"{time.time() - t0:.0f}s", BRIDGE.status())
T("new_part")
with BRIDGE.undo_group("NadiroForge test"):
    T("create_sketch", plane="Top")
    T("draw_rectangle", x1=-50, y1=-30, x2=50, y2=30)
    T("extrude_boss", depth_mm=20)
    g = T("list_faces_and_edges")
    top = [f for f in g.get("faces", []) if f["normal"] and f["normal"][1] > 0.99]
    T("create_sketch", face_id=top[0]["id"] if top else "F1")
    T("draw_circle", x=0, y=0, radius=8)
    T("extrude_cut", through_all=True)
    T("create_sketch", plane="Front")
    T("draw_polygon", cx=35, cy=10, radius=5, sides=6)
    T("extrude_cut", depth_mm=5, reverse=False)
    T("add_fillet", radius_mm=3, edge_selection="vertical")
    T("add_chamfer", distance_mm=1, edge_selection="top")
info = T("get_active_doc_info")
print(json.dumps({k: info.get(k) for k in ("features", "bbox_mm", "solid_bodies")}, ensure_ascii=False))
shot = T("capture_viewport_screenshot")
print("screenshot:", shot.get("path"))
py = T("execute_dynamic_api_code", code="result = doc.GetTitle()")
print("dynamic python:", py.get("result"))
vba = T("execute_dynamic_api_code", language="vba",
        code="Dim swApp As Object\nSet swApp = Application.SldWorks\nswApp.ActiveDoc.ViewZoomtofit2")
print("dynamic vba:", vba)
ex = T("export_bodies_step_dxf", formats=["step"])
print("export:", ex.get("files"))
n_before = len(info.get("features") or [])
BRIDGE.undo(1)
n_after = len(T("get_active_doc_info").get("features") or [])
print(f"undo grubu: özellik {n_before} -> {n_after}")
print("\nMAKRO VBA:\n" + BRIDGE.recorder.render()["vba"][-600:])
print("\nHATALAR:", fails or "yok")

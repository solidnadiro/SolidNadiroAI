"""SolidWorks olmadan: CAD-IR şeması, ön kontrol, seçim motoru (ve Faz 6'da VBA düzeltici) testleri."""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nadiroforge import cad_ir  # noqa: E402
from nadiroforge.sw_tools import selection_engine as se  # noqa: E402

L_PROFILE = [  # dik kol: 50 genişlik, 75 yükseklik; alt ucu R25 yay (merkez 25,25)
    {"type": "line", "start": [0, 25], "end": [0, 75]},
    {"type": "line", "start": [0, 75], "end": [50, 75]},
    {"type": "line", "start": [50, 75], "end": [50, 25]},
    {"type": "arc_3pt", "start": [50, 25], "mid": [25, 0], "end": [0, 25]},
]


def l_bracket(**over):
    """L braket 50x75x35, 10 mm et: dik kol (Front, 10 kalın) + üst yatay kol (Top, 35 derin), alt ucu R25,
    yay merkezinde Ø25 delik, üst kenarlara R3."""
    bp = {"part_type": "L braket", "bounding_box_mm": {"x": 50, "y": 75, "z": 35},
          "views_cross_check": [{"dimension": "yükseklik", "values": {"front": 75, "right": 75}}],
          "operations": [{"op": "SketchExtrudeBoss", "plane": "Front", "entities": L_PROFILE, "depth_mm": 10},
                         {"op": "SketchExtrudeBoss", "plane": "Top", "offset_mm": 65, "depth_mm": 10,
                          "entities": [{"type": "rect", "corner1": [0, 0], "corner2": [50, 35]}]},
                         {"op": "SketchExtrudeCut", "plane": "Front",
                          "entities": [{"type": "circle", "center": [25, 25], "radius": 12.5}], "through_all": True},
                         {"op": "Fillet", "radius_mm": 3, "edge_selector": {"axis": "y", "at": 75}}]}
    bp.update(over)
    return bp


def test_blueprint_l_bracket_compiles():
    spec, post, errs, warns = cad_ir.compile_blueprint(cad_ir.parse(l_bracket()))
    assert errs == [] and warns == [] and len(spec["features"]) == 3 and post[0]["op"] == "Fillet"
    boss, top, cut = spec["features"]
    assert boss["axis"] == "y" and (boss["z0"], boss["z1"]) == (-10, 0)  # Front +Z -> csg -y
    assert boss["loops"][0]["segs"][-1]["t"] == "arc"
    assert top["axis"] == "z" and (top["z0"], top["z1"]) == (65, 75) and top["loops"][0][2] == [50, -35]
    assert cut["mode"] == "cut" and cut["axis"] == "y"


def test_open_contour_and_bad_values_rejected():
    bp = l_bracket()
    bp["operations"][0]["entities"] = L_PROFILE[:-1]  # yay yok: kontur açık
    _, _, errs, _ = cad_ir.compile_blueprint(cad_ir.parse(bp))
    assert any("kapalı değil" in e for e in errs)
    with pytest.raises(Exception):
        cad_ir.parse(l_bracket(operations=[{"op": "SketchExtrudeBoss", "entities": L_PROFILE, "depth_mm": -5}]))


def test_cut_outside_body_and_cross_check():
    bp = l_bracket(views_cross_check=[{"dimension": "yükseklik", "values": {"front": 75, "right": 70}}])
    bp["operations"][2]["entities"][0]["center"] = [300, 300]
    _, _, errs, _ = cad_ir.compile_blueprint(cad_ir.parse(bp))
    assert any("dışında" in e for e in errs) and any("çelişki" in e for e in errs)


def test_tangent_arc_and_slot():
    loops, errs = cad_ir.loops_of(cad_ir.parse({"operations": [{"op": "SketchExtrudeBoss", "depth_mm": 5, "entities": [
        {"type": "line", "start": [0, 0], "end": [40, 0]},
        {"type": "tangent_arc", "end": [40, 20]},
        {"type": "line", "start": [40, 20], "end": [0, 20]},
        {"type": "tangent_arc", "end": [0, 0]},
        {"type": "slot", "center1": [10, 10], "center2": [30, 10], "width": 6}]}]}).operations[0].entities)
    assert errs == [] and len(loops) == 2
    arc = loops[0]["segs"][1]
    assert arc["t"] == "arc" and math.isclose(arc["c"][0], 40) and math.isclose(arc["c"][1], 10)
    assert arc["p"][1][0] > 40  # dışa doğru bombe
    assert len(loops[1]["segs"]) == 4


def test_revolve_and_fillet_limit():
    bp = {"operations": [{"op": "RevolveBoss", "axis": "y", "sections": [{"d": 40, "z0": 0, "z1": 10}]},
                         {"op": "RevolveCut", "axis": "y", "sections": [{"d": 10, "z0": 0, "z1": 10}]},
                         {"op": "Fillet", "radius_mm": 6}]}
    spec, _, errs, _ = cad_ir.compile_blueprint(cad_ir.parse(bp))
    assert spec["features"][0]["inner"] and any("yarısından büyük" in e for e in errs)


def test_selection_engine():
    m = 0.001
    faces = [{"id": "F1", "normal": [0, 1, 0], "_pt": [0, 0.02, 0], "area_mm2": 10},
             {"id": "F2", "normal": [0, 1, 0], "_pt": [0, 0.01, 0], "area_mm2": 50},
             {"id": "F3", "normal": [1, 0, 0], "_pt": [0.05, 0, 0], "area_mm2": 5}]
    assert se.face_by_normal(faces, (0, 1, 0)) == "F1"
    assert se.face_by_normal(faces, (0, 2, 0), near_point_mm=[0, 10, 0]) == "F2"
    edges = [{"id": "E1", "type": "line", "dir": [1, 0, 0], "_pt": [0, 20 * m, 0]},
             {"id": "E2", "type": "line", "dir": [0, 1, 0], "_pt": [0, 10 * m, 0]},
             {"id": "E3", "type": "circle", "dir": None, "_pt": [5 * m, 20 * m, 5 * m]}]
    assert se.edges_by_axis(edges, "y", 20) == ["E1", "E3"]
    assert se.edges_by_axis(edges, "y", parallel=True) == ["E2"]
    assert se.edges_in_box(edges, [-1, 15, -1], [10, 25, 10]) == ["E1", "E3"]
    assert se.edges_from_selector(edges, {"axis": "y", "at": 20, "type": "line"}) == ["E1"]


# ----------------------------------------------------------------------------- Faz 6: VBA/C# düzeltici, router
from nadiroforge import code_sanitizer as cs, tool_router  # noqa: E402


def test_sanitizer_fixes_vba_habits():
    vba = ("Dim swModel As Object\n"
           "Set swModel = swApp.ActiveDoc\n"
           "' seçimi temizle\n"
           "swModel.ClearSelection2 True\n"
           "swModel.Extension.SelectByID2 \"Front Plane\", \"PLANE\", 0, 0, 0, False, 0, Nothing, 0\n"
           "If swModel Is Nothing Then x = 1\n")
    r = cs.sanitize(vba.replace("If swModel Is Nothing Then x = 1\n", ""))
    assert r["ok"] and "swModel.ClearSelection2(True)" in r["code"] and "Set " not in r["code"]
    assert "nothing()" in r["code"] and "Dim" not in r["code"]
    csharp = 'var ok = doc.Extension.SelectByID2("Top Plane", "PLANE", 0, 0, 0, false, 0, null, 0);'
    r = cs.sanitize(csharp)
    assert r["ok"] and r["code"].startswith("ok = ") and "False" in r["code"] and "nothing()" in r["code"]
    assert cs.sanitize("x = 1\nprint(x)")["changed"] is False
    bad = cs.sanitize("For i = 1 To 5\nNext")
    assert bad["ok"] is False and bad["error"]


def test_router_intent():
    assert tool_router.intent("makro yaz: tüm parçaları kaydet") == "CUSTOM_MACRO"
    assert tool_router.intent("2 mm sac levha U profil") == "SHEET_METAL"
    assert tool_router.intent("montaja rulmanı ekle, eşmerkezli mate") == "ASSEMBLY"
    assert tool_router.intent("100x60x20 blok, Ø15 delik") == "CAD_MODELING"


def test_selection_snaps_to_nearest_with_warning():
    m = 0.001
    edges = [{"id": "E1", "type": "line", "dir": [1, 0, 0], "_pt": [0, 20 * m, 0]},
             {"id": "E2", "type": "line", "dir": [0, 1, 0], "_pt": [0, 10 * m, 0]},
             {"id": "E3", "type": "circle", "dir": None, "_pt": [5 * m, 20 * m, 5 * m]}]
    ids, warn = se.snap_selector(edges, {"axis": "y", "at": 19.4})
    assert ids == ["E1", "E3"] and "en yakın 20.00" in warn
    assert se.snap_selector(edges, {"axis": "y", "at": 20}) == (["E1", "E3"], "")
    assert se.snap_selector(edges, {"axis": "y", "at": 30}) == ([], "")  # 2 mm'den uzak: tahmin yok
    ids, warn = se.snap_selector(edges, {"box": [[-1, 21, -1], [10, 25, 10]]})
    assert ids == ["E1", "E3"] and "büyütülünce" in warn

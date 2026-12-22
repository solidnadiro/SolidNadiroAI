"""Resim sekmesi: ölçü eşleme önerisi, değişken-ölçü eşleme, görünüş kesişimi ve kullanıcı kutuları."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nadiroforge import drawing_csg, drawing_pipeline, drawing_vector, visual_verify  # noqa: E402
from nadiroforge import sw_tools  # noqa: E402, F401  (sw_extra tek başına ilk içe aktarılırsa döngüye girer)
from nadiroforge.sw_extra import match_variables  # noqa: E402

L_BRAKET = Path(__file__).resolve().parents[2] / "output" / "test_inputs" / "l_braket.png"


def test_suggest_groups_same_value_shares_letter():
    dims = [{"id": 1, "text": "50"}, {"id": 2, "text": "R25"}, {"id": 3, "text": "50"}, {"id": 4, "text": "Ø25"},
            {"id": 5, "text": "75"}, {"id": 6, "text": "25"}, {"id": 7, "text": "M8"}]
    g = visual_verify.suggest_groups(dims)
    assert g[5] == "a" and g[1] == g[3] == "b"
    assert g[4] == g[6] != g[2]  # Ø25 ile 25 aynı kenar olabilir; R25 (çapı 50) ayrı
    assert 7 not in g  # diş ölçüsü değişken olmaz


def test_match_variables_nearest_within_tolerance():
    dims = [{"name": "D1@Sk1", "value": 34.47}, {"name": "D2@Sk1", "value": 75.0}, {"name": "D1@Ext", "value": 50.2},
            {"name": "D3@Sk1", "value": 12.3}, {"name": "Cap@Sk2", "value": 25.0}]
    m = match_variables(dims, {"a": 75, "b": 50, "c": 35, "d": 25})
    assert m == {"a": ["D2@Sk1"], "b": ["D1@Ext"], "c": ["D1@Sk1"], "d": ["Cap@Sk2"]}


@pytest.mark.skipif(not L_BRAKET.exists(), reason="test görseli yok")
def test_view_intersection_l_bracket_and_user_boxes():
    data = L_BRAKET.read_bytes()
    r = drawing_vector.analyze(data, strategy="hull")
    spec, _ = drawing_csg.normalize(r["spec"])
    assert spec["bbox"] == pytest.approx([35, 75, 50], abs=1.5)
    assert any("kesişim" in n for n in r["notes"])
    # Gelişmiş mod: geniş kullanıcı kutuları + etiket + kapatılan ve elle eklenen ölçü aynı sonucu verir
    views = [{"box": [15, 2, 200, 235], "label": "front"}, {"box": [261, 13, 424, 234], "label": "right"},
             {"box": [19, 248, 199, 368], "label": "top"}, {"box": [386, 202, 517, 363], "label": "iso"}]
    drawing_pipeline.set_overrides((535, 384), views, [{"text": "R25", "x": 176.5, "y": 194.8}],
                                   [{"text": "10", "vertical": True, "x": 410, "y": 58}])
    try:
        r2 = drawing_vector.analyze(data, strategy="hull")
    finally:
        drawing_pipeline.clear_overrides()
    spec2, _ = drawing_csg.normalize(r2["spec"])
    assert spec2["bbox"] == pytest.approx([35, 75, 50], abs=1.5)
    assert "R25" not in r2["info"]["dims"] and r2["info"]["dims"].count("10") == 3  # yan ve alt görünüşteki 10'lar kutu içinden yeniden okunur


@pytest.mark.skipif(not L_BRAKET.exists(), reason="test görseli yok")
def test_boolean_method_bodies_then_common():
    r = drawing_vector.analyze(L_BRAKET.read_bytes(), strategy="boolean")
    spec, _ = drawing_csg.normalize(r["spec"])
    ops = [(f["op"], f.get("mode")) for f in spec["features"]]
    i = ops.index(("common", "add"))
    assert ops[0] == ("prism", "add") and ops[1:i] and all(o == ("prism", "body") for o in ops[1:i])
    assert all(o[1] == "cut" for o in ops[i + 1:])  # delikler ortak hacimden sonra
    assert spec["bbox"] == pytest.approx([35, 75, 50], abs=1.5)
    assert r["info"]["strategy"] == "boolean"


def test_common_bbox_is_intersection():
    raw = {"features": [{"op": "box", "mode": "add", "min": [0, 0, 0], "max": [40, 40, 40]},
                        {"op": "prism", "mode": "body", "axis": "z", "loops": [[[0, 0], [30, 0], [30, 30], [0, 30]]],
                         "z0": -5, "z1": 50},
                        {"op": "common"}]}
    spec, _ = drawing_csg.normalize(raw)
    assert [f["op"] for f in spec["features"]] == ["box", "prism", "common"]
    assert spec["features"][1]["mode"] == "body"
    assert spec["bbox"] == pytest.approx([30, 30, 40])


def test_match_variables_respects_kind():
    dims = [{"name": "Cap@Çizim3", "value": 25}, {"name": "Yay2@Çizim1", "value": 25},
            {"name": "Kenar4@Çizim1", "value": 25}, {"name": "Kenar5@Çizim1", "value": 10}]
    m = match_variables(dims, {"d": 25, "e": 25, "f": 10}, kinds={"d": "Ø", "e": "R", "f": ""})
    assert m == {"d": ["Cap@Çizim3"], "e": ["Yay2@Çizim1"], "f": ["Kenar5@Çizim1"]}


def test_rectify_makes_axis_parallel_and_snaps():
    from nadiroforge.drawing_vector import rectify
    segs = [{"t": "line", "p": [[0, 0], [34.6, 0.9]]}, {"t": "line", "p": [[34.6, 0.9], [34.2, 0.95]]},
            {"t": "line", "p": [[34.2, 0.95], [34.9, 49.6]]}, {"t": "line", "p": [[34.9, 49.6], [0.3, 49.8]]},
            {"t": "line", "p": [[0.3, 49.8], [0, 0]]}]
    out = rectify(segs, [35, 50], short=1.0)
    assert len(out) == 4
    for g in out:
        (x0, y0), (x1, y1) = g["p"]
        assert x0 == x1 or y0 == y1
    xs = sorted({q[0] for g in out for q in g["p"]})
    ys = sorted({q[1] for g in out for q in g["p"]})
    assert round(xs[-1] - xs[0], 3) == 35 and round(ys[-1] - ys[0], 3) == 50

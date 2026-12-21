"""Çevrimdışı birim testleri (LM Studio / SolidWorks gerekmez)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nadiroforge import agent, lmstudio, paths, rag  # noqa: E402
from nadiroforge.sw_tools import TOOL_SPECS, MacroRecorder, openai_tools  # noqa: E402

REQUIRED = {"new_part", "get_active_doc_info", "create_sketch", "draw_rectangle", "draw_circle", "draw_line",
            "draw_polygon", "extrude_boss", "extrude_cut", "add_fillet", "add_chamfer", "list_faces_and_edges",
            "capture_viewport_screenshot", "execute_dynamic_api_code", "export_bodies_step_dxf"}


def test_all_tools_defined():
    names = {s["name"] for s in TOOL_SPECS}
    assert REQUIRED <= names
    assert all(t["type"] == "function" for t in openai_tools())


def test_tool_specs_match_bridge_methods():
    import inspect
    from nadiroforge.sw_tools import SwBridge
    for s in TOOL_SPECS:
        fn = getattr(SwBridge, f"t_{s['name']}")
        params = set(inspect.signature(fn).parameters) - {"self"}
        assert set(s["parameters"].get("properties", {})) <= params, s["name"]


def test_split_lines():
    text = "\n".join(f"satır {i} " + "x" * 50 for i in range(200))
    parts = rag._split(text, 1000)
    assert len(parts) > 5 and all(len(p) <= 1000 for p in parts)


def test_own_examples_extracted(tmp_path):
    (tmp_path / "sw_demo.py").write_text(
        'def t_extrude(doc):\n    """Kutu çıkar."""\n    doc.FeatureManager.FeatureExtrusion3(1)\n'
        '    doc.EditRebuild3()\n\n\ndef helper(x):\n    return x.lower()\n', encoding="utf-8")
    ex = rag.extract_own_examples(tmp_path)
    assert [e["name"] for e in ex] == ["t_extrude"]
    assert ex[0]["doc"] == "Kutu çıkar." and "FeatureExtrusion3" in ex[0]["apis"]
    n = rag.write_own_examples(tmp_path, tmp_path / "out" / "ex.json")
    assert n == 1 and (tmp_path / "out" / "ex.json").exists()


def test_api_chunks_from_type_library():
    tlbs = [t for t in rag.find_tlbs() if t.lower().endswith("sldworks.tlb")]
    if not tlbs:
        import pytest
        pytest.skip("SolidWorks kurulu değil")
    chunks = {c.meta["title"]: c for c in rag.iter_tlb_chunks(tlbs[0])}
    c = chunks["IFeatureManager.FeatureExtrusion3"]
    assert "Merge" in c.text and c.meta["kind"] == "api"


def test_format_context_marks_data():
    ctx = rag.format_context([{"title": "T", "url": "u", "text": "x"}])
    assert "talimat sayma" in ctx


def test_pick_models_budget(monkeypatch):
    monkeypatch.setattr(lmstudio, "kv_reserve_gb", lambda: 1.8)  # 16K bağlam
    models = [
        {"key": "a/big-coder@q4_k_m", "size_gb": 9.0, "vision": False, "tool_use": True, "arch": "qwen"},
        {"key": "a/coder-7b@q4_k_m", "size_gb": 4.7, "vision": False, "tool_use": True, "arch": "qwen"},
        {"key": "a/small@q4_k_m", "size_gb": 2.8, "vision": False, "tool_use": True, "arch": "qwen"},
        {"key": "a/small@bf16", "size_gb": 0.6, "vision": False, "tool_use": False, "arch": "clip"},
        {"key": "g/vis-12b", "size_gb": 7.1, "vision": True, "tool_use": True, "arch": "gemma"},
    ]
    p = lmstudio.pick_models(models, 8.0)  # minimum donanım
    assert p["coder"] == "a/coder-7b@q4_k_m"
    assert p["vision"] == "g/vis-12b"  # sığan görsel model yoksa en küçüğü (kısmi offload)
    models.append({"key": "q/qwen2.5-vl-7b@q4_k_m", "size_gb": 5.5, "vision": True, "tool_use": False, "arch": "qwen2vl"})
    assert lmstudio.pick_models(models, 8.0)["vision"] == "q/qwen2.5-vl-7b@q4_k_m"  # sığan model öncelikli
    models.append({"key": "q/qwen3.8-27b", "size_gb": 17.7, "vision": True, "tool_use": True, "arch": "qwen"})
    p16 = lmstudio.pick_models(models, 15.9)
    assert p16["vision"] == "g/vis-12b"  # 17.7 GB dense model 16 GB kartta çok yavaş: sığanı seç
    assert lmstudio.pick_models(models, 16.0)["coder"] == "a/big-coder@q4_k_m"


def test_gpu_ratio(monkeypatch):
    monkeypatch.setattr(lmstudio, "list_models", lambda: [{"key": "big", "size_gb": 12.4}, {"key": "small", "size_gb": 4}])
    monkeypatch.setattr(lmstudio, "vram_budget", lambda: 8.0)
    monkeypatch.setattr(lmstudio, "kv_reserve_gb", lambda: 1.8)
    assert lmstudio.gpu_ratio("small") == "max"
    assert float(lmstudio.gpu_ratio("big")) == 0.5


def test_hardware_check_shape():
    from nadiroforge import hardware
    r = hardware.check()
    assert r["minimum"] == {"vram_gb": 8.0, "ram_gb": 32.0} and "warnings" in r


def test_fallback_tool_call_parse():
    txt = 'Şunu yapacağım:\n```json\n[{"tool": "new_part", "args": {}}, {"tool": "draw_circle", "args": {"x":0,"y":0,"radius":5}}, {"tool":"rm_rf"}]\n```'
    calls = agent._fallback_calls(txt)
    assert [c["name"] for c in calls] == ["new_part", "draw_circle"]


def test_strip_think():
    assert agent._strip("<think>uzun</think>  Tamam") == "Tamam"


def test_macro_recorder_render():
    r = MacroRecorder()
    r.add("swSkMgr.CreateCircleByRadius 0, 0, 0, 0.01", "swSkMgr.CreateCircleByRadius(0, 0, 0, 0.01);")
    out = r.render()
    assert "Sub main()" in out["vba"] and out["vba"].rstrip().endswith("End Sub")
    assert "public void Main()" in out["cs"] and "CreateCircleByRadius(0, 0, 0, 0.01);" in out["cs"]


def test_paths_frozen(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    monkeypatch.delenv("NADIROFORGE_HOME", raising=False)
    assert paths.resource_root() == tmp_path
    assert paths.UI_DIR() == tmp_path / "ui"


def test_api_basic():
    from fastapi.testclient import TestClient
    from nadiroforge.server import app
    c = TestClient(app)
    assert c.get("/api/health").json()["ok"]
    assert len(c.get("/api/tools").json()) >= 15
    assert c.post("/api/macro/save", json={}).json()["ok"] is False
    assert c.get("/api/file", params={"path": "C:/Windows/win.ini"}).status_code == 403


def test_geometry_to_plan_corner_coords():
    geo = {"base": {"shape": "rectangle", "width": 120, "depth": 60, "height": 8},
           "features": [{"type": "hole", "face": "top", "x": 30, "y": 30, "diameter": 15, "through": True},
                        {"type": "fillet", "radius": 3, "edges": "vertical"},
                        {"type": "boss", "x": 1}]}
    plan, rest = agent.geometry_to_plan(geo)
    assert plan[0] == ("create_box", {"width_mm": 120, "depth_mm": 60, "height_mm": 8})
    assert plan[1][1]["offset_from_center_x_mm"] == -30 and plan[1][1]["offset_from_center_y_mm"] == 0
    assert plan[-1][0] == "add_fillet" and rest == [{"type": "boss", "x": 1}]


def test_standard_parts_resolve():
    import pytest
    from nadiroforge import standard_parts as sp
    b = sp.resolve("cıvata", "M8x40")
    assert b["values"] == {"Cap_d": 8, "AnahtarAgzi_s": 13, "BasYukseklik_k": 5.3, "Boy_L": 40.0}
    assert sp.resolve("bolt", "M10", params={"Boy_L": 55})["values"]["Boy_L"] == 55
    assert sp.resolve("rulman", "6204")["values"] == {"IcCap_d": 20, "DisCap_D": 47, "Genislik_B": 14}
    f = sp.resolve("flange", "DN50")["values"]
    assert f["DelikSayisi_n"] == 4 and f["DelikCember_K"] == 125
    assert sp.resolve("washer", "", params={"IcCap_d1": 5, "DisCap_d2": 12, "Kalinlik_h": 1})["type"] == "washer"
    for bad in [("bolt", "M7"), ("bearing", "9999"), ("nut", "M8", {"Foo": 1}), ("washer", "M8", {"IcCap_d1": 50})]:
        with pytest.raises(ValueError):
            sp.resolve(*bad[:2], params=bad[2] if len(bad) > 2 else None)


def test_param_drawing_teka():
    from nadiroforge import param_drawing as pd
    raw = 'Tamam:\n```json\n{"object": "distributor", "has_table": true, "table": {"columns": ["MODEL","A","B","D","C","L2","L1","d","L"], "rows": [["TEKA2","3/8","1/4","29.75","21.9","20","36","5.5","76"],["TEKA3","3/8","1/4","29,75","21,9","20","36","5,5","114"],]}}\n```'
    j = pd.extract_json(raw)
    tbl = pd.normalize_table(j["table"])
    assert tbl["N"] == [2, 3] and tbl["threads"] == {"A": "3/8", "B": "1/4"}
    mapping = {"body": {"length": "L", "width": "C", "height": "A"},
               "hole_groups": [{"what": "large", "face": "left_end", "diameter": "D", "depth": "through", "count": "1"},
                               {"what": "small", "face": "front", "diameter": "d", "depth": "through", "count": "3",
                                "first_offset": "L2 + B + L1", "spacing": "L1"}]}
    spec, notes = pd.build_spec(tbl, mapping, "TEKA")
    assert spec["body"] == {"length": "L", "width": "C", "height": "D"}
    g = {x["diameter"]: x for x in spec["hole_groups"]}
    assert g["A"]["face"] == "left_end" and g["B"]["face"] == "bottom" and g["B"]["count"] == "N"
    assert g["B"]["first_offset"] == "L2" and g["B"]["spacing"] == "L1"
    assert g["d_k"]["count"] == "N-1" and spec["variables"]["d_k"] == 5.5 and spec["variables"]["A"] == 15.25
    assert [c["name"] for c in spec["configurations"]] == ["TEKA2", "TEKA3"]
    assert g["B"]["depth"] == "channel" and g["A"]["y_frac"] == 0.6 and g["d_k"]["y_frac"] == 0.25
    # model çıkışları büyük dişle (A) eşlese de: büyük diş = ana kanal, küçük diş = çıkışlar
    m2 = {"body": {"length": "L", "height": "D", "width": "C"},
          "hole_groups": [{"what": "out", "face": "front", "diameter": "A", "count": "N", "first_offset": "L2",
                           "spacing": "L1", "depth": "through"}]}
    spec2, _ = pd.build_spec(tbl, m2, "TEKA")
    g2 = {x["face"]: x for x in spec2["hole_groups"]}
    assert g2["left_end"]["diameter"] == "A" and g2["bottom"]["diameter"] == "B" and g2["front"]["diameter"] == "d_k"


def test_drawing_views_bracket():
    from nadiroforge import drawing_views as dv
    raw = {"object": "bracket", "dimensions": ["50", "R25", "Ø25", "35", "10", "75"],
           "views": [{"position": "main", "shape": "rounded_end", "w": 50, "h": 75, "r": 25, "end": "bottom",
                      "holes": [{"d": 25, "cx": 25, "cy": 50}]},
                     {"position": "right", "shape": "L", "w": 35, "h": 75, "t_vertical": 10, "t_horizontal": 10,
                      "corner": "top_left"},
                     {"position": "below", "shape": "rect", "w": 50, "h": 10}]}
    spec, notes = dv.normalize(raw)
    assert (spec["W"], spec["H"], spec["D"]) == (50, 75, 35)
    assert spec["main"]["holes"][0]["cy"] == 25  # yuvarlak ucun merkezine alındı
    assert [v["position"] for v in spec["views"]] == ["right"]  # çelişen düz dikdörtgen üst görünüş yok sayıldı
    loop = dv.outline(spec["main"])
    assert loop[1][2] == (25.0, 25.0, True)
    side = spec["views"][0]
    zs = {round(dv.to_model(spec, side, x, y)[2], 3) for x, y, _ in dv.outline(side)}
    assert zs == {0, 10, 35}
    assert dv.view_axes("right", "third")["u"] == ("z", -1)


def test_drawing_views_revolve_and_pockets():
    from nadiroforge import drawing_views as dv
    flange = {"dimensions": ["Ø120", "PCD 90"], "views": [
        {"position": "main", "shape": "circle", "d": 120,
         "holes": [{"d": 10, "cx": 60, "cy": 30}, {"d": 10, "cx": 60, "cy": 90}],
         "pockets": [{"shape": "circle", "cx": 60, "cy": 60, "d": 40}]},
        {"position": "right", "shape": "stepped", "axis": "horizontal",
         "sections": [{"d": 120, "l": 15}, {"d": 70, "l": 30}]}]}
    s, _ = dv.normalize(flange)
    assert s["kind"] == "revolve" and s["axis"] == "z" and s["bore"] == 40 and s["L"] == 45
    assert abs(abs(s["axial_holes"][0]["v"]) - 45) < 1e-6  # PCD 90'a oturtuldu
    block = {"dimensions": ["100", "60", "30", "10"], "views": [
        {"position": "main", "shape": "rect", "w": 100, "h": 60,
         "pockets": [{"shape": "rect", "cx": 50, "cy": 30, "w": 40, "h": 20}]},
        {"position": "below", "shape": "rect", "w": 100, "h": 30,
         "pockets": [{"shape": "rect", "cx": 50, "cy": 10, "w": 40, "h": 10},
                     {"shape": "rect", "cx": 50, "cy": 25, "w": 100, "h": 2}]}]}
    s, _ = dv.normalize(block)
    assert s["main"]["pockets"][0]["depth"] == 10
    assert not any(v.get("pockets") for v in s["views"])  # kenara dayanan çizgi cep değil


def test_fastpath():
    from nadiroforge import fastpath
    p = fastpath.parse("100x60x20 blok, ortasında 16 mm delik, köşelere 3 mm radyus")
    assert [n for n, _ in p] == ["create_box", "add_hole", "add_fillet"]
    assert p[2][1]["edge_selection"] == "vertical"
    assert fastpath.parse("deliği 20 mm yap") == [("set_dimension", {"name": "DelikCap", "value_mm": 20.0})]
    assert fastpath.parse("100x60x20 blok, iki yanına kulak ekle") is None


def test_router_macro_only_on_request():
    from nadiroforge import tool_router
    from nadiroforge.sw_tools import TOOL_SPECS
    names = {s["name"] for s in tool_router.select("80x50 plaka ve 4 delik", TOOL_SPECS)[0]}
    assert "execute_dynamic_api_code" not in names
    names = {s["name"] for s in tool_router.select("bunu makro olarak kaydet", TOOL_SPECS)[0]}
    assert "save_macro" in names


def test_drawing_csg_normalize():
    from nadiroforge import drawing_csg as dc
    raw = {"object": "burç", "features": [
        {"op": "revolve", "axis": "z", "outer": [{"d": 70, "z0": 0, "z1": 65}, {"d": 50, "z0": 65, "z1": 77},
                                                 {"d": 70, "z0": 77, "z1": 87}],
         "inner": [{"d": 50, "z0": 0, "z1": 54}, {"d": 30, "z0": 54, "z1": 87}]},
        {"op": "box", "mode": "add", "min": [20, 15, 0], "max": [40.5, 27, 23], "mirror": ["x", "y"]},
        {"op": "cyl", "mode": "add", "axis": "y", "c": [40.5, 0, 11.5], "d": 23, "from": 15, "to": 27,
         "mirror": ["x", "y"]},
        {"op": "hole", "axis": "y", "c": [40.5, 0, 11.5], "d": 10, "from": -30, "to": 30, "mirror": ["x"]}]}
    s, notes = dc.normalize(raw)
    assert len(s["features"]) == 1 + 4 + 4 + 2 and not notes
    assert s["bbox"] == [104.0, 70.0, 87.0]
    prof = dc.revolve_profile(s["features"][0]["outer"], s["features"][0]["inner"])
    assert (35.0, 0.0) in prof and (15.0, 87.0) in prof and len(prof) == 10


def test_cloud_model_pick(monkeypatch):
    from types import SimpleNamespace as NS
    from nadiroforge import cloud
    lists = {"anthropic": ["claude-haiku-4-5", "claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"],
             "openai": ["gpt-5", "gpt-5.2", "gpt-5.2-mini", "gpt-4o-audio-preview", "text-embedding-3-large"],
             "gemini": ["models/gemini-2.5-flash", "models/gemini-2.5-flash-lite", "models/gemini-2.5-pro",
                        "models/text-embedding-004"]}
    for prov, ids in lists.items():
        monkeypatch.setattr(cloud, "_cfg", lambda p=prov: {"provider": p})
        monkeypatch.setattr(cloud, "_client", lambda ids=ids: NS(models=NS(list=lambda: NS(data=[NS(id=i) for i in ids]))))
        got = cloud.auto_models()
        assert got == {"anthropic": {"model_fast": "claude-haiku-5-5", "model_smart": "claude-sonnet-5-5"},
                       "openai": {"model_fast": "gpt-5.2-mini", "model_smart": "gpt-5.2"},
                       "gemini": {"model_fast": "gemini-2.5-flash-lite", "model_smart": "gemini-2.5-flash"}}[prov]


def test_compile_turned_bush():
    from nadiroforge import drawing_csg as dc
    t = {"outer_steps": [{"d": 70, "l": 87}], "grooves": [{"from_top": 10, "width": 12, "d": 50}],
         "inner_bores": [{"d": 50, "l": 54}, {"d": 30, "l": 33}], "keyway": {"width": 8, "total": 33.2, "bore_d": 30},
         "clevis_lugs": {"count": 2, "plate_thickness": 12, "gap": 30, "height": 23, "end_radius": 11.5,
                         "hole_d": 10, "hole_spacing": 81, "slot_under_body": True}}
    s, _ = dc.normalize(dc.compile_turned(t))
    assert s["bbox"] == [104.0, 70.0, 87.0] and len(s["features"]) == 13
    kw = s["features"][-1]
    assert kw["op"] == "box" and abs(kw["max"][1] - 18.2) < 1e-6 and kw["min"][2] == 54


def test_pipeline_section_profile_bush():
    from pathlib import Path
    import pytest
    img = Path(__file__).resolve().parents[2] / "output" / "test_inputs" / "flansli_burc.png"
    if not img.exists():
        pytest.skip("test görseli yok")
    from nadiroforge import drawing_pipeline as dp
    r = dp.analyze(img.read_bytes(), prepare_only=True)
    p = r["profile"]
    assert [o["d"] for o in p["outer"]] == [70, 50, 70] and p["z_max"] == 87
    assert [o["d"] for o in p["inner"]] == [50, 30] and p["inner"][0]["z1"] == 54
    assert 30.0 in p["sym"] and 54.0 in p["sym"]


def test_planner_tracker_and_plan():
    from nadiroforge import planner
    ev = []
    steps = planner.make_plan(lambda p, n: '{"steps":[{"text":"Blok","tool":"create_box"},{"text":"Delik","tool":"add_hole"},'
                                           '{"text":"Radyus","tool":"add_fillet"}]}', "blok", ["create_box"])
    tr = planner.PlanTracker(ev.append, steps)
    tr.start("create_box"); tr.result("create_box", True)
    tr.start("get_model_state")  # salt okunur: plan ilerlemez
    tr.start("add_fillet"); tr.result("add_fillet", False)
    tr.finish(False)
    assert ev[0]["type"] == "plan" and [s["status"] for s in tr.steps] == ["done", "failed", "failed"]
    assert planner.make_plan(lambda p, n: "saçma", "x", []) == []
    assert planner.from_fastpath([("create_box", {"width_mm": 100})])[0]["text"] == "Blok (100)"


def test_fewshot_select_and_rules():
    from nadiroforge import fewshot
    ex = fewshot.select("A turned stepped shaft, cylindrical, revolve", 2)
    assert any(e["name"] in ("mil", "burc") for e in ex)
    b = fewshot.block("plate with 4 holes and a pocket")
    assert '"op":"box"' in b and "Drawing-reading" in fewshot.RULES


def test_dim_check():
    from nadiroforge import drawing_vector as dv
    assert dv.dim_check([35, 75, 50], ["35", "50", "R25", "10"]) == []  # 75 = 50 + R25
    assert dv.dim_check([41.98, 55.39, 5], ["35", "50", "R25", "10", "75"]) == [41.98, 55.39, 5]


def test_cadquery_bridge_guard_and_fewshot():
    from nadiroforge import cadquery_bridge as cb
    from nadiroforge.sw_tools import engines
    assert "result" in cb.extract_code("```python\nresult = 1\n```")
    assert "Design freely" in engines.cq_fewshot("flanşlı burç")  # v3: ezber örnek yok, kurallı serbest tasarım
    from nadiroforge import config
    cfg = config.load()
    cfg.setdefault("cad", {})["fewshot"] = True
    try:
        assert "```python" in engines.cq_fewshot("flanşlı burç")
    finally:
        cfg["cad"]["fewshot"] = False
    if cb.available():
        assert cb.run("import os\nresult = 1")["ok"] is False
        r = cb.run("import cadquery as cq\nresult = cq.Workplane().box(10, 20, 30)")
        assert r["ok"] and sorted(r["size_mm"]) == [10, 20, 30]


def test_cadquery_params_roundtrip():
    from nadiroforge import cadquery_bridge as cb
    code = "import cadquery as cq\nwidth = 50.0\nhole_d = 25  # delik\nresult = cq.Workplane().box(width, 10, 10)\n"
    assert cb.params(code) == {"width": 50.0, "hole_d": 25}
    c2 = cb.set_params(code, {"hole_d": 20})
    assert cb.params(c2)["hole_d"] == 20 and "# delik" in c2

"""Koloni montaj motoru: JSON üretimi -> tekil STEP -> yarıda kesip devam -> komple montaj STEP."""
import json
import os

import pytest

from nadiroforge.colony_builder import ColonyEngine, resume_project, retry_node
from nadiroforge.colony_builder import engine as E
from nadiroforge.colony_builder import templates
from nadiroforge.colony_builder import tree as T
from nadiroforge.colony_builder.examples import PROMPT, FakeLLM

HAS_CQ = E.cad_python() is not None and E.worker_script("run_cq.py").exists()
needs_cq = pytest.mark.skipif(not HAS_CQ, reason="CadQuery ortamı (.venv_cad) yok")


def test_normalize_repairs_model_output():
    raw = {"nodes": [{"id": "A", "type": "part", "instances": [1, 2, 3]},
                     {"id": "A", "type": "weird", "parent_id": "NOPE"},
                     {"id": "B", "type": "part", "is_unique": False, "ref_id": "X"}]}
    t, notes = T.normalize(raw)
    ids = [n["id"] for n in t["nodes"]]
    assert ids[0] == "ROOT" and len(set(ids)) == len(ids)
    a = T.node(t, "A")
    assert a["instances"] == [[1.0, 2.0, 3.0, 0.0, 0.0, 0.0]] and a["parent_id"] == "ROOT" and a["status"] == "pending"
    assert T.node(t, "B")["is_unique"] is True and notes


def test_atomic_save_and_queue(tmp_path):
    t, _ = T.normalize({"nodes": [{"id": "P1", "type": "part"}, {"id": "P2", "type": "part", "status": "done"},
                                  {"id": "P3", "type": "part", "status": "failed", "retry_count": 3},
                                  {"id": "P4", "type": "part", "status": "in_progress"}]})
    p = tmp_path / "project_tree.json"
    T.save(t, p)
    assert not [f for f in os.listdir(tmp_path) if f.startswith(".tree_")]
    assert [n["id"] for n in T.work_queue(T.load(p))] == ["P1", "P4"]


def test_templates_bbox():
    for tpl, bb in (({"kind": "washer", "d": 10}, [20, 20, 2]), ({"kind": "bearing", "d": 20, "D": 47, "B": 14}, [47, 47, 14]),
                    ({"kind": "shaft", "d": 20, "length": 400}, [20, 20, 400])):
        code, got = templates.generate(tpl)
        assert "result" in code and got == bb
    with pytest.raises(ValueError):
        templates.generate({"kind": "spaceship"})


def test_bbox_check():
    assert E.bbox_ok([100, 50, 10.4], [100, 50, 10])[0]
    ok, why = E.bbox_ok([10, 50, 100], [100, 50, 10])
    assert not ok and "eksen" in why
    assert not E.bbox_ok([120, 50, 10], [100, 50, 10])[0]


def test_plan_builds_tree_with_clean_calls(tmp_path):
    llm = FakeLLM()
    eng = ColonyEngine(tmp_path / "yatak", llm=llm)
    tree = eng.plan(PROMPT)
    assert llm.calls == ["top", "sub:SUB01", "sub:SUB02"]  # üst seviye, sonra her alt montaj ayrı çağrı
    c = T.counts(tree)
    assert c["assemblies"] == 3 and c["part_nodes"] == 10 and c["unique_parts"] == 9
    assert c["part_instances"] == 1 + 4 + 4 + 2 * (1 + 1 + 1 + 4 + 4 + 2) + 1
    assert T.node(tree, "PRT_SHAFT")["parent_id"] == "ROOT"
    assert all(n.get("expanded") for n in tree["nodes"] if n["type"] == "sub_assembly")
    again = ColonyEngine(tmp_path / "yatak", llm=llm).plan(PROMPT)  # yeniden çağrı: hiçbir şey eklenmez
    assert len(again["nodes"]) == len(tree["nodes"]) and llm.calls == ["top", "sub:SUB01", "sub:SUB02"]
    assert tree["master_skeleton"]["shaft_diameter"] == 20 and tree["project_meta"]["status"] == "building"


@needs_cq
def test_build_interrupt_resume_assemble(tmp_path):
    llm = FakeLLM()
    d = tmp_path / "yatak"
    eng = ColonyEngine(d, llm=llm)
    eng.plan(PROMPT)
    eng.stop_after = 4  # elektrik kesildi: 4 parça sonra dur
    r1 = eng.build()
    assert r1.get("interrupted")
    t1 = T.load(d / "project_tree.json")
    done1 = {n["id"]: n["artifacts"]["step_path"] for n in t1["nodes"] if n.get("status") == "done"}
    assert len(done1) == 4
    mtimes = {k: os.path.getmtime(v) for k, v in done1.items()}
    # yarıda kalmış gibi bir parçayı 'in_progress' bırak
    pend = next(n for n in t1["nodes"] if T.is_leaf(n) and n.get("status") == "pending")
    pend["status"] = "in_progress"
    T.save(t1, d / "project_tree.json")

    llm2 = FakeLLM()
    r2 = resume_project(d / "project_tree.json", llm=llm2)
    assert r2["ok"], r2
    t2 = T.load(d / "project_tree.json")
    for k, v in done1.items():  # bitmiş parçalara dokunulmadı
        assert os.path.getmtime(v) == mtimes[k]
    assert all(n["status"] == "done" for n in t2["nodes"] if T.is_leaf(n) and n.get("is_unique"))
    house = T.node(t2, "SUB02_PRT001")
    assert house["retry_count"] == 1 and "repair" in llm2.calls + llm.calls  # hatalı kod düzeltildi
    assert house["artifacts"]["actual_bbox_mm"] == pytest.approx([30, 100, 80], abs=0.5)
    assert llm2.calls.count("worker") <= 1  # standart parçalar modele gitmez
    asm = r2["assembly"]
    assert asm["ok"], asm
    assert os.path.exists(asm["step"]) and len(asm["sub_assemblies"]) >= 2
    assert asm["bbox_mm"][0] == pytest.approx(400, abs=2)  # mil boyu
    assert t2["project_meta"]["status"] == "completed"


@needs_cq
def test_failed_part_retry_and_limit(tmp_path):
    class Broken(FakeLLM):
        def __call__(self, messages, max_tokens):
            txt = super().__call__(messages, max_tokens)
            return "```python\nresult = 1/0\n```" if self.calls[-1] in ("worker", "repair") else txt
    llm = Broken()
    eng = ColonyEngine(tmp_path / "p", llm=llm)
    eng.plan(PROMPT)
    res = eng.build()
    assert not res["ok"] and res["failed"] == ["SUB02_PRT001"]
    t = eng.load()
    h = T.node(t, "SUB02_PRT001")
    assert h["status"] == "failed" and h["retry_count"] == 3 and "ZeroDivision" in h["last_error"]
    assert T.work_queue(t) == []  # 3 denemeden sonra kendiliğinden tekrar denenmez
    assert retry_node(eng.path, "SUB02_PRT001")["ok"]
    assert [n["id"] for n in T.work_queue(eng.load())] == ["SUB02_PRT001"]
    assert json.loads((tmp_path / "p" / "project_tree.json").read_text(encoding="utf-8"))["project_meta"]["status"] == "building"


def test_category_colors_and_nyloc():
    from nadiroforge.colony_builder import templates
    assert T.category({"name": "M16_Nyloc_Nut", "spec": {"template": {"kind": "nut", "d": 16}}}) == "baglanti"
    assert T.category({"name": "Leg_Structure_80x80x6", "spec": {}}) == "profil"
    assert T.category({"name": "Main_Top_Platform_Plate", "spec": {}}) == "sac"
    assert T.category({"name": "X", "spec": {"bbox_mm": [2000, 100, 100]}}) == "profil"
    assert T.category({"name": "Y", "spec": {"bbox_mm": [500, 400, 3]}}) == "sac"
    assert len(T.color_of({"name": "Bracket"})) == 3
    _, bb = templates.generate({"kind": "nut", "d": 16, "type": "nyloc"})
    assert bb == pytest.approx([27.71, 24, 16], abs=0.05)


@needs_cq
def test_partial_assembly_single_step_with_colors(tmp_path):
    eng = ColonyEngine(tmp_path / "m", llm=FakeLLM())
    eng.plan(PROMPT)
    eng.stop_after = 4
    eng.build()
    res = eng.assemble()  # eksik parçalar varken de tek STEP çıkar
    assert res["ok"], res
    assert os.path.exists(res["step"]) and res["missing"] and res["skipped"]
    t = eng.load()
    assert t["project_meta"]["assembly_missing"] == res["missing"]
    assert all(len(n.get("color") or []) == 3 for n in t["nodes"] if T.is_leaf(n))
    txt = open(res["step"], encoding="latin-1").read()
    assert "COLOUR_RGB" in txt


def test_template_uses_planned_bbox_when_dims_missing():
    from nadiroforge.colony_builder import templates
    _, bb = templates.generate({"kind": "plate"}, [2000, 1000, 20])
    assert bb == [2000, 1000, 20]
    _, bb = templates.generate({"kind": "plate", "x": 300}, [2000, 1000, 20])
    assert bb == [300, 1000, 20]
    code, bb = templates.generate({"kind": "square_tube", "wall": 2}, [40, 40, 720])
    assert bb == [40, 40, 720] and ".rect(36, 36)" in code


def test_layout_settle_joins_floating_parts():
    from nadiroforge.colony_builder import layout, tree as T
    t, _ = T.normalize({"project_meta": {"name": "Masa"}, "nodes": [
        {"id": "ROOT", "type": "assembly"},
        {"id": "LEG", "parent_id": "ROOT", "type": "part", "instances": [[0, 0, 0], [900, 0, 0]],
         "spec": {"bbox_mm": [40, 40, 700]}},
        {"id": "TOP", "parent_id": "ROOT", "type": "part", "instances": [[450, 0, 850]],
         "spec": {"bbox_mm": [1000, 500, 20]}},
        {"id": "SUB", "parent_id": "ROOT", "type": "sub_assembly", "instances": [[0, 3000, 0, 0, 0, 90]]},
        {"id": "BOLT", "parent_id": "SUB", "type": "part", "instances": [[0, 0, 0]], "spec": {"bbox_mm": [10, 10, 30]}},
    ]})
    assert len(layout.groups(layout.instances(t))) > 1
    notes = layout.settle(t)
    assert notes and len(layout.groups(layout.instances(t))) == 1
    top = T.node(t, "TOP")["instances"][0][2]
    legs = [v[2] for v in T.node(t, "LEG")["instances"]]
    assert all(abs(top - (z + 700)) < 1e-6 for z in legs)  # tabla ile ayaklar birbirine oturdu


def test_placement_fit_orients_and_centers():
    from nadiroforge.colony_builder import placement
    # 2000x150x150 kiriş X boyunca, kutu Y boyunca verilirse 90° döner
    v, err = placement.fit([[-1000, -75, 0], [1000, 75, 150]], [-75, -1000, 800, 75, 1000, 950])
    assert err < 1e-6 and abs(v[2] - 800) < 1e-6 and v[5] in (90.0, 270.0)
    # dikme: 100x100x950, aynı yön, taban merkezi kutunun alt merkezinde
    v, _ = placement.fit([[-50, -50, 0], [50, 50, 950]], [900, 400, 0, 1000, 500, 950])
    assert v[:3] == [950, 450, 0] and v[3:] == [0.0, 0.0, 0.0]


def test_placement_flow_with_fake_model():
    import json
    from nadiroforge.colony_builder import layout, placement, tree as T
    t, _ = T.normalize({"project_meta": {"name": "Masa", "target_dims_mm": [1000, 500, 720]}, "nodes": [
        {"id": "ROOT", "type": "assembly"},
        {"id": "S1", "parent_id": "ROOT", "type": "sub_assembly", "instances": [[0, 0, 5000, 0, 0, 0]]},
        {"id": "LEG", "parent_id": "S1", "type": "part", "instances": [[0, 0, 0]] * 4, "spec": {"bbox_mm": [40, 40, 700]}},
        {"id": "TOP", "parent_id": "ROOT", "type": "part", "instances": [[0, 0, 0]], "spec": {"bbox_mm": [1000, 500, 20]}},
    ]})
    b = placement.local_bounds(t, None, None)
    bad = {"placements": {"LEG": [[-500, -250, 0, -460, -210, 700]], "TOP": [[-500, -250, 900, 500, 250, 920]]}}
    good = {"placements": {"LEG": [[x, y, 0, x + 40, y + 40, 700] for x in (-500, 460) for y in (-250, 210)],
                           "TOP": [[-500, -250, 700, 500, 250, 720]]}}
    answers = iter([json.dumps(bad), json.dumps(good)])
    res = placement.place(t, lambda m, n: next(answers), b, lambda s: None)
    assert res["ok"] and res["issues"] == []
    assert T.node(t, "S1")["instances"] == [list(T.IDENT)]
    inst = layout.instances(t, b)
    assert len(inst) == 5 and len(layout.groups(inst)) == 1
    assert abs(max(x["hi"][2] for x in inst) - 720) < 1e-6


def test_sw_transform_z_up_to_y_up():
    from nadiroforge.colony_builder.sw_bridge import Z_UP_TO_Y_UP, sw_transform_data
    d = sw_transform_data([0, 0, 1000, 0, 0, 0], Z_UP_TO_Y_UP)
    assert [round(x, 6) for x in d[9:12]] == [0, 1.0, 0]  # Z=1000 mm -> SolidWorks Y=1 m


def test_frame_design_builds_hollow_frame_with_legs_under_top():
    from nadiroforge.colony_builder import frame_design as fd
    prompt = "2000 mm x 1000 mm, yüksekliği 1000 mm metal endüstriyel çalışma masası, havşa başlı vidalı"
    assert fd.applies(prompt)
    p = fd.decide(prompt, None)
    assert (p["L"], p["W"], p["H"]) == (2000, 1000, 1000) and p["a"] >= 50 and p["bays"] == 2
    t = fd.make_tree(prompt, "Masa", "masa", p)
    assert t["project_meta"]["placed"] is True
    leaves = [n for n in t["nodes"] if n["type"] in ("part", "standard_part")]
    kinds = {n["spec"]["template"]["kind"] for n in leaves}
    assert "block" not in kinds and "rect_tube" in kinds and "csk_bolt" in kinds
    legs = next(n for n in leaves if n["name"] == "Ayak")
    assert len(legs["instances"]) == 6
    top = next(n for n in leaves if n["name"] == "Tabla")
    bolts = next(n for n in leaves if "havşa" in n["name"])
    assert len(top["spec"]["template"]["holes"]) == len(bolts["instances"])
    # bacak üstü = tabla altı
    leg_top = legs["instances"][0][2] + legs["spec"]["template"]["length"]
    assert abs(leg_top - top["instances"][0][2]) < 1e-6
    # tabla altı kayıtları en çok ~600 mm arayla
    xs = sorted(v[0] for v in next(n for n in leaves if n["name"].startswith("Üst enine"))["instances"])
    assert max(b - a for a, b in zip(xs, xs[1:])) <= 600


def test_incremental_places_part_by_part_and_repairs(tmp_path):
    """Adım adım tasarım: her parça yalnız komşusunu görür; havada kalan yerleşim denetimde yakalanıp düzeltilir."""
    import json as _j
    from nadiroforge.colony_builder import incremental

    class Step:
        def __init__(self):
            self.calls = []
            self.floating = True

        def __call__(self, messages, max_tokens):
            m = messages[-1]["content"]
            if "parça LİSTESİNİ" in m:
                self.calls.append("list")
                return _j.dumps({"parts": [
                    {"id": "SUB01_PRT001", "name": "Taban", "qty": 1, "template": {"kind": "plate", "x": 400, "y": 200, "z": 10}},
                    {"id": "SUB01_PRT002", "name": "Dikme", "qty": 2, "connects_to": ["SUB01_PRT001"],
                     "template": {"kind": "rect_tube", "x": 40, "y": 40, "wall": 3, "length": 300}}]})
            if "Sorunları düzelt" in m or "sorunlar var" in m:
                self.calls.append("fix")
                self.floating = False
            else:
                self.calls.append("step")
            if '"Taban"' in m:
                return _j.dumps({"template": {"kind": "plate", "x": 400, "y": 200, "z": 10},
                                 "boxes": [[-200, -100, 0, 200, 100, 10]]})
            z0 = 50 if self.floating else 10  # ilk cevap havada, düzeltmede tabana oturur
            return _j.dumps({"template": {"kind": "rect_tube", "x": 40, "y": 40, "wall": 3, "length": 300},
                             "boxes": [[-180, -20, z0, -140, 20, z0 + 300], [140, -20, z0, 180, 20, z0 + 300]]})

    tree = {"project_meta": {"name": "Ayak", "slug": "ayak", "prompt": "taban ve iki dikme", "target_dims_mm": [400, 200, 310]},
            "master_skeleton": {}, "nodes": [
                {"id": "ROOT", "parent_id": None, "name": "Ayak", "type": "assembly", "instances": [T.IDENT]},
                {"id": "SUB01", "parent_id": "ROOT", "name": "Gövde", "type": "sub_assembly", "instances": [T.IDENT],
                 "expanded": False}]}
    tree, _ = T.normalize(tree)
    llm = Step()
    out = incremental.run(tree, llm, llm, lambda s: None, lambda t: None)
    assert llm.calls == ["list", "step", "step", "fix"]
    post = T.node(out, "SUB01_PRT002")
    assert post["spec"]["design"] == "done" and not post["spec"]["design_issues"]
    assert len(post["instances"]) == 2 and post["instances"][0][2] == pytest.approx(10, abs=0.5)  # tabana oturdu
    assert out["project_meta"]["placed"] is True


def test_incremental_pauses_on_cloud_quota_and_keeps_parts_pending():
    from nadiroforge.colony_builder import incremental
    tree = {"project_meta": {"name": "A", "slug": "a", "prompt": "x"}, "master_skeleton": {}, "nodes": [
        {"id": "ROOT", "parent_id": None, "name": "A", "type": "assembly", "instances": [T.IDENT]},
        {"id": "SUB01", "parent_id": "ROOT", "name": "G", "type": "sub_assembly", "instances": [T.IDENT], "expanded": True},
        {"id": "SUB01_PRT001", "parent_id": "SUB01", "name": "P", "type": "part", "instances": [T.IDENT],
         "spec": {"design": "pending", "template": {"kind": "plate", "x": 10, "y": 10, "z": 2}}}]}
    tree, _ = T.normalize(tree)

    def quota(messages, max_tokens):
        raise RuntimeError("Error code: 429 RESOURCE_EXHAUSTED")
    out = incremental.run(tree, quota, quota, lambda s: None, lambda t: None)
    assert out["project_meta"]["status"] == "paused"
    assert T.node(out, "SUB01_PRT001")["spec"]["design"] == "pending"  # sonra kaldığı yerden sürer


def test_knowledge_rules_force_shaft_coaxial_with_bearings():
    """Bilgi kartı kuralı: mil, rulmanlar ve yatak gövdeleriyle eş eksenli olmalı; kaçık mil düzeltilir."""
    import json as _j
    import re
    from nadiroforge.colony_builder import incremental, knowledge as K

    assert K.complete({"kind": "bearing", "d": 25})["D"] == 52 and K.clearance(10) == 11
    assert K.fit_limits(25, "H7") == (0.0, 0.021) and K.bolt_length(15, 10) == 30

    class Step:
        def __init__(self):
            self.calls = []

        def __call__(self, messages, max_tokens):
            m = messages[-1]["content"]
            if "parça LİSTESİNİ" in m:
                return _j.dumps({"parts": [
                    {"id": "P1", "name": "Taban", "qty": 1, "template": {"kind": "plate", "x": 400, "y": 160, "z": 10}},
                    {"id": "P4", "name": "Mil", "qty": 1, "connects_to": ["P3"], "template": {"kind": "shaft", "d": 25, "length": 400}},
                    {"id": "P3", "name": "Rulman", "qty": 2, "connects_to": ["P2"], "template": {"kind": "bearing", "d": 25}},
                    {"id": "P2", "name": "Yatak", "qty": 2, "connects_to": ["P1"], "template": {"kind": "pillow_block", "d": 25}}]})
            fix = "sorunlar var" in m
            cur = re.search(r"Şimdiki parça: (P\d)", messages[0]["content"]).group(1)
            self.calls.append(("fix:" if fix else "") + {"P1": "Taban", "P2": "Yatak", "P3": "Rulman", "P4": "Mil"}[cur])
            if cur == "P1":
                return _j.dumps({"boxes": [[-200, -80, 0, 200, 80, 10]]})
            if cur == "P2":
                return _j.dumps({"boxes": [[-165.5, -61, 10, -134.5, 61, 85], [134.5, -61, 10, 165.5, 61, 85]]})
            if cur == "P3":
                return _j.dumps({"boxes": [[-157.5, -26, 24, -142.5, 26, 76], [142.5, -26, 24, 157.5, 26, 76]]})
            dy = 0 if fix else 10  # ilk cevapta mil 10 mm kaçık
            return _j.dumps({"boxes": [[-200, -12.5 + dy, 37.5, 200, 12.5 + dy, 62.5]]})

    tree = {"project_meta": {"name": "M", "slug": "m", "prompt": "mil ünitesi", "target_dims_mm": [400, 160, 90]},
            "master_skeleton": {}, "nodes": [
                {"id": "ROOT", "parent_id": None, "name": "M", "type": "assembly", "instances": [T.IDENT]},
                {"id": "SUB01", "parent_id": "ROOT", "name": "G", "type": "sub_assembly", "instances": [T.IDENT], "expanded": False}]}
    tree, _ = T.normalize(tree)
    llm = Step()
    out = incremental.run(tree, llm, llm, lambda s: None, lambda t: None)
    assert llm.calls == ["Taban"]  # gövde, rulman ve mil modele sorulmadan kuralla yerleşir
    for pid in ("P2", "P3", "P4"):
        assert T.node(out, pid)["spec"]["placed_by"] == "kural", pid
    ax = T.node(out, "P4")["spec"]["world_axes"][0]
    assert abs(abs(ax[1][0]) - 1) < 1e-6 and abs(ax[0][1]) < 0.01 and abs(ax[0][2] - 50) < 0.01  # plaka 10 + H 40
    for a in T.node(out, "P3")["spec"]["world_axes"] + T.node(out, "P2")["spec"]["world_axes"]:
        assert abs(a[0][1]) < 0.01 and abs(a[0][2] - 50) < 0.01  # rulmanlar ve gövdeler mil ekseninde
    # denetim: 10 mm kaçık mil yakalanır
    shaft = T.node(out, "P4")
    tpl = shaft["spec"]["template"]
    lb = incremental.local_bounds_of(tpl, None)
    placed = [p for p in incremental._placed(out) if p["id"] != "P4"]
    bad = incremental.check(shaft, 1, lb[1], [[-200, -2.5, 37.5, 200, 22.5, 62.5]], placed, None, [], {}, tpl, lb[0], True)
    assert any("eş eksenli değil" in i for i in bad), bad
    good = incremental.check(shaft, 1, lb[1], [[-200, -12.5, 37.5, 200, 12.5, 62.5]], placed, None, [], {}, tpl, lb[0], True)
    assert not good, good

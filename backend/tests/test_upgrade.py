"""Faz 2-4: AST kalkanı, bloklamasız onay, beceri kütüphanesi, toplu işleyici, sağlık raporu, ölçü tablosu."""
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nadiroforge.sw_tools import TOOL_SPECS, SwBridge, SwError  # noqa: E402
from nadiroforge import agent, approvals, code_guard, skills, sw_inspect, sw_skilltools, tool_router  # noqa: E402


# ------------------------------------------------------------------ Faz 2: AST kalkanı
@pytest.mark.parametrize("code", [
    "import os\nos.system('del x')", "import subprocess", "from shutil import rmtree", "eval('1')",
    "__import__('os')", "x = doc.__class__.__subclasses__()", "import requests", "p.unlink()",
    "open(r'C:\\Windows\\x.txt', 'w')", "getattr(sw, 'x')",
])
def test_guard_blocks(code):
    assert code_guard.check(code, [r"D:\out"])


@pytest.mark.parametrize("code", [
    "import math\nresult = doc.SaveAs3(r'D:\\out\\a.step', 0, 2)",
    "feat = doc.FeatureManager.FeatureExtrusion3(True, False, False, 0, 0, 0.01, 0, False, False, False, False, 0, 0, False, False, False, False, True, True, True, 0, 0, False)",
    "open(r'D:\\out\\rapor.txt', 'w').write('x')", "data = open(r'C:\\a.txt').read()",
])
def test_guard_allows(code):
    assert code_guard.check(code, [r"D:\out"]) == []


def test_dynamic_code_tool_uses_guard():
    b = SwBridge.__new__(SwBridge)
    r = b.t_execute_dynamic_api_code("import subprocess\nsubprocess.run('x')")
    assert r["ok"] is False and r["stage"] == "guard"


def test_error_hint():
    err = 'File "<dynamic>", line 7, in <module>\npywintypes.com_error: (-2147352571, \'Tür uyuşmazlığı.\', None, 2)'
    h = agent.error_hint(err)
    assert "satır: 7" in h and "0x80020005" in h and "VARIANT" in h


# ------------------------------------------------------------------ Faz 2: bloklamasız onay
def test_approval_does_not_block():
    store = approvals.Approvals()
    gate, events = threading.Event(), []

    def slow(p):
        gate.wait(5)
        return {"ok": True, "got": p}
    pid = store.create("tool", "6 STEP", {"files": ["a"]}, {"x": 1}, slow, events.append)
    assert events[0]["type"] == "approval" and events[0]["pending_approval_id"] == pid
    t = time.time()
    r = store.resolve(pid, True, {"y": 2})
    assert r["started"] and time.time() - t < 0.5  # beklemeden döndü
    gate.set()
    assert store.resolve(pid, True)["ok"] is False  # tek kullanımlık
    pid2 = store.create("tool", "t", {}, {"x": 1}, lambda p: p)
    assert store.resolve(pid2, True, {"y": 2}, wait=True) == {"x": 1, "y": 2}
    pid3 = store.create("tool", "t", {}, {}, lambda p: 1 / 0)
    assert store.resolve(pid3, False) == {"ok": True, "cancelled": True}


def test_agent_gates_bulk_export(monkeypatch):
    a = agent.Agent(lambda ev: None)
    monkeypatch.setattr(agent.BRIDGE, "call", lambda fn, *x, **k: [f"C:\\p\\P{i}.SLDPRT" for i in range(6)])
    g = a._needs_approval("export_files", {"formats": ["step"], "scope": "assembly"})
    assert g["title"].startswith("6 adet STEP") and len(g["preview"]["files"]) == 6
    monkeypatch.setattr(agent.BRIDGE, "call", lambda fn, *x, **k: ["C:\\p\\P.SLDPRT"])
    assert a._needs_approval("export_files", {"formats": "step", "scope": "active"}) is None
    assert a._needs_approval("create_box", {}) is None


# ------------------------------------------------------------------ Faz 3: beceri kütüphanesi
@pytest.fixture
def lib(tmp_path, monkeypatch):
    monkeypatch.setattr(skills, "skills_dir", lambda: tmp_path)
    return tmp_path


def test_skills_dir_is_writable_not_bundle(monkeypatch, tmp_path):
    monkeypatch.setattr(skills.config, "get", lambda k, d=None: str(tmp_path / "s") if k == "skills.dir" else d)
    assert skills.skills_dir() == tmp_path / "s"


def test_seed_skills_and_match(lib):
    ids = {s["id"] for s in skills.load_all()}
    assert {"export_cutlist_step", "export_sheetmetal_dxf", "export_excel_bom"} <= ids
    assert skills.match("kesim listesindeki profilleri STEP olarak dışa aktar")[0]["skill"]["id"] == "export_cutlist_step"
    assert skills.match("sac açınım dxf çıkar")[0]["skill"]["id"] == "export_sheetmetal_dxf"
    assert not [h for h in skills.match("100x50 blok") if h["score"] >= 0.6]


def test_parametrize_code_paths_and_templates():
    code = ("out = r'D:\\Teklif\\STEP'\nname = '{Description}_L{Length}'\n"
            "doc.SaveAs3(r'D:\\Teklif\\STEP', 0, 2)\nprint('merhaba')")
    new, params = skills.parametrize_code(code)
    assert params == {"output_dir": {"type": "string", "default": "D:\\Teklif\\STEP"},
                      "naming_pattern": {"type": "string", "default": "{Description}_L{Length}"}}
    assert "params['output_dir']" in new and new.count("params['output_dir']") == 2
    assert "'merhaba'" in new


def test_save_code_skill_and_export(lib):
    calls = [{"tool": "inspect_active_doc", "args": {}},
             {"tool": "execute_dynamic_api_code", "args": {"code": "result = doc.SaveAs3(r'D:\\x\\a.step', 0, 2)"}}]
    s = skills.save_from_run("Tek STEP", "parçayı step kaydet", calls, doc_type="part")
    run = (lib / s["id"] / "run.py").read_text(encoding="utf-8")
    assert "def execute(sw_app, doc, params, progress_cb):" in run and "params['file_path']" in run
    assert s["parameters"]["properties"]["file_path"]["default"] == "D:\\x\\a.step"
    assert code_guard.check(run) == []
    ns = {}
    exec(compile(run, "run.py", "exec"), ns)

    class D:
        def SaveAs3(self, p, a, b):
            return p
    assert ns["execute"](None, D(), {"file_path": "E:\\y.step"}, print) == "E:\\y.step"
    assert "def execute" in skills.export_py(s["id"])


def test_save_steps_skill_and_run(lib):
    calls = [{"tool": "export_files", "args": {"formats": "step", "scope": "assembly",
                                               "output_dir": "D:\\Teklif", "name_pattern": "{ParcaNo}_{name}"}}]
    s = skills.save_from_run("Montaj STEP", "montajı step yap", calls)
    st = s["steps"][0]["args"]
    assert st["output_dir"] == "{output_dir}" and st["name_pattern"] == "{name_pattern}" and st["scope"] == "assembly"
    got = {}

    b = SwBridge.__new__(SwBridge)
    b._active = lambda: None
    b.t_export_files = lambda **kw: got.update(kw) or {"ok": True, "files": ["a"]}
    r = b.t_run_skill(s["id"], {"output_dir": "E:\\Yeni"})
    assert r["ok"] and got == {"formats": "step", "scope": "assembly", "output_dir": "E:\\Yeni",
                               "name_pattern": "{ParcaNo}_{name}"}
    assert skills.get(s["id"])["success_count"] == 2
    assert skills.delete(s["id"]) and skills.get(s["id"]) is None


def test_seed_bom_picks_step_by_doc_type(lib):
    b = SwBridge.__new__(SwBridge)
    doc = type("D", (), {"GetType": lambda self: 2})()
    b._active = lambda: doc
    seen = []
    b.t_export_bom = lambda **kw: seen.append("bom") or {"ok": True}
    b.t_export_cut_list = lambda **kw: seen.append("cut") or {"ok": True}
    assert b.t_run_skill("export_excel_bom", {}, _count=False)["ok"] and seen == ["bom"]


def test_skill_tools_registered():
    names = {s["name"] for s in TOOL_SPECS}
    assert {"export_cutlist_step", "list_skills", "run_skill", "run_batch", "model_health"} <= names
    assert "run_batch" in {s["name"] for s in tool_router.select("klasördeki tüm parçalara uygula", TOOL_SPECS)[0]}


# ------------------------------------------------------------------ Faz 4: toplu işleyici
def test_run_batch_report_and_cancel(lib, tmp_path, monkeypatch):
    monkeypatch.setattr(sw_skilltools.paths, "OUTPUT_DIR", lambda: tmp_path)
    b = SwBridge.__new__(SwBridge)
    files = [f"C:\\p\\P{i}.SLDPRT" for i in range(4)]
    b._scope_files = lambda *a: files
    closed, events = [], []

    class Doc:
        def __init__(self, p): self.p = p
        def GetTitle(self): return self.p
    b._open_file = lambda p: (Doc(p), True)
    b._close = lambda d: closed.append(d.p)
    b._app = lambda: type("A", (), {"ActivateDoc3": lambda *a: None})()
    b.on_event = events.append

    def run_skill(sid, params, _count=True):
        if "P1" in b._cur:
            raise SwError("bozuk dosya")
        return {"ok": True}
    orig = b._open_file
    b._open_file = lambda p: (setattr(b, "_cur", p), orig(p))[1]
    b.t_run_skill = run_skill
    r = b.t_run_batch("C:\\p", "export_excel_bom")
    assert r["processed"] == 4 and r["succeeded"] == 3 and r["failed"] == 1 and closed == files
    rep = Path(r["report"]).read_text(encoding="utf-8-sig")
    assert "bozuk dosya" in rep and rep.count("\n") == 5
    assert events[-1]["type"] == "batch_done" and sum(e["type"] == "batch_progress" for e in events) == 4

    def cancel_after_first(sid, params, _count=True):
        sw_skilltools.BATCH_CANCEL.set()
        return {"ok": True}
    b.t_run_skill = cancel_after_first
    r = b.t_run_batch("C:\\p", "x")
    assert r["cancelled"] and r["succeeded"] == 1 and r["rows"][1]["error"] == "iptal edildi"


# ------------------------------------------------------------------ Faz 4: sağlık raporu
def test_model_health(monkeypatch):
    b = SwBridge.__new__(SwBridge)
    doc = object()
    b._active = lambda: doc
    b.t_inspect_active_doc = lambda: {"title": "P1", "type": "part", "unsaved_changes": True}
    b.t_inspect_feature_tree = lambda max_depth=3: {
        "feature_errors": [{"feature": "Cut1", "code": 41, "warning": False}],
        "sketch_issues": [{"sketch": "Sketch2", "status": "under_defined"}]}
    monkeypatch.setattr(sw_inspect, "_material", lambda d, c="": "")
    r = b.t_model_health()
    assert r["status"] == "red"
    levels = [i["level"] for i in r["items"]]
    assert levels.count("red") == 1 and levels.count("yellow") == 3
    b.t_inspect_feature_tree = lambda max_depth=3: {"feature_errors": [], "sketch_issues": []}
    b.t_inspect_active_doc = lambda: {"title": "P1", "type": "part", "unsaved_changes": False}
    monkeypatch.setattr(sw_inspect, "_material", lambda d, c="": "S235")
    assert b.t_model_health()["status"] == "green"


# ------------------------------------------------------------------ Faz 4: ölçü onay tablosu
def test_dimension_table_roundtrip():
    spec = {"object": "braket", "bbox": [100, 50, 10], "features": [{"type": "hole", "d": 8.5, "x": 20, "through": True}]}
    rows = agent.flatten_numbers(spec)
    assert {"path": "features[0].d", "value": 8.5} in rows and not any(r["path"].endswith("through") for r in rows)
    out = agent.apply_numbers(spec, [{"path": "features[0].d", "value": "10"}, {"path": "bbox[0]", "value": "120"}])
    assert out["features"][0]["d"] == 10.0 and out["bbox"][0] == 120 and isinstance(out["bbox"][0], int)
    assert spec["bbox"][0] == 100  # orijinal bozulmadı


def test_reviewed_build_skips_vision(monkeypatch):
    events = []
    a = agent.Agent(events.append)
    monkeypatch.setattr(agent.config, "get", lambda k, d=None: True if k == "photo.review_dimensions" else d)
    called = {}
    monkeypatch.setattr(a, "_vision", lambda *x, **k: called.setdefault("vision", True))
    monkeypatch.setattr(a, "run_plan", lambda plan, title, quiet=False, **k: called.update(plan=plan) or {"ok": True})
    spec = {"object": "plaka", "features": [{"type": "box", "w": 100}]}
    r = a._photo_csg(spec, [])
    assert r["pending_approval_id"] and "plan" not in called
    ev = [e for e in events if e["type"] == "approval"][0]
    assert ev["kind"] == "dims" and {"path": "features[0].w", "value": 100} in ev["preview"]["rows"]
    monkeypatch.setattr(agent, "drawing_csg", type("C", (), {"describe": staticmethod(lambda s: "d")}))
    res = approvals.APPROVALS.resolve(r["pending_approval_id"], True,
                                      {"rows": [{"path": "features[0].w", "value": "120"}]}, wait=True)
    assert res["ok"] and called["plan"][0][1]["spec"]["features"][0]["w"] == 120 and "vision" not in called


# ------------------------------------------------------------------ montaj parça tanımı ve renk
def test_normalize_part_and_color():
    from nadiroforge.sw_extra import color_rgb, normalize_part
    p = normalize_part({"object": "Kasnak", "part_type": "cylinder", "size": "Ø120x30", "hole_diameter_mm": 20})
    assert (p["type"], p["diameter_mm"], p["height_mm"], p["bore_mm"]) == ("cylinder", 120, 30, 20)
    assert normalize_part({"object": "Rulman", "size": "6204"})["part_type"] == "bearing"
    assert normalize_part({"part_type": "box", "size": "100x50x10"})["depth_mm"] == 50
    assert color_rgb("Mavi") == (0.1, 0.35, 0.85) and color_rgb("#ff0000") == (1.0, 0.0, 0.0)
    with pytest.raises(SwError):
        color_rgb("gökkuşağı")


def test_coaxial_layout():
    from nadiroforge.sw_extra import coaxial_positions
    names = ["Mil", "Kasnak", "Rulman_1", "Rulman_2"]
    sizes = [[20, 200, 20], [120, 30, 120], [47, 14, 47], [47, 14, 47]]
    pos = coaxial_positions(names, [1, 1, 1, 1], sizes)
    assert pos[(0, 0)][1] == 100 and pos[(1, 0)][1] == 100 and pos[(2, 0)][1] == 7 and pos[(3, 0)][1] == 193
    assert coaxial_positions(["A", "B"], [1, 1], [[100, 10, 50], [20, 20, 20]]) == {}
    assert normalize_std()


def normalize_std():
    from nadiroforge.sw_extra import normalize_part
    return normalize_part({"type": "standard", "size": "6204", "object": "Rulman_1"})["part_type"] == "bearing"


def test_no_method_collisions_between_tool_mixins():
    """install() setattr ile karıştırır: aynı adlı yardımcı metot sessizce diğerini ezer (ör. _dim_seg)."""
    import ast
    base = Path(__file__).resolve().parents[1] / "nadiroforge"
    files = ["sw_tools/__init__.py", "sw_tools/engines.py"] + [f"{m}.py" for m in (
        "sw_extra", "sw_batch", "sw_views", "sw_macro", "sw_edit", "sw_csg", "sw_web", "sw_inspect", "sw_skilltools")]
    owner: dict = {}
    for f in files:
        for c in ast.parse((base / f).read_text(encoding="utf-8")).body:
            if isinstance(c, ast.ClassDef) and c.name not in ("MacroRecorder", "SwError"):
                for fn in c.body:
                    if isinstance(fn, ast.FunctionDef) and not fn.name.startswith("__"):
                        owner.setdefault(fn.name, []).append(f"{f}:{c.name}")
    assert {k: v for k, v in owner.items() if len(v) > 1} == {}


def test_normalize_part_turned_spec():
    from nadiroforge.sw_extra import normalize_part
    s = normalize_part({"object": "kasnak", "spec": {"outer_steps": [{"d": 120, "l": 30}], "inner_bores": [{"d": 20, "l": 30}]}})
    assert s["type"] == "turned" and s["turned"]["inner_bores"][0]["d"] == 20
    s = normalize_part({"outer_steps": [{"d": 20, "l": 200}]})
    assert s["type"] == "turned" and s["turned"]["outer_steps"][0]["l"] == 200


def test_normalize_part_round_csg_becomes_cylinder():
    from nadiroforge.sw_extra import normalize_part
    s = normalize_part({"part_type": "csg", "name": "Kasnak", "spec": {"features": [
        {"op": "cyl", "axis": "y", "d": 120, "from": 90, "to": 120},
        {"op": "cyl", "axis": "y", "d": 20, "from": 0, "to": 200}]}})
    assert (s["type"], s["diameter_mm"], s["height_mm"], s["bore_mm"]) == ("cylinder", 120, 30, 20)


def test_normalize_part_drops_impossible_bore():
    from nadiroforge.sw_extra import normalize_part
    assert "bore_mm" not in normalize_part({"type": "cylinder", "diameter_mm": 20, "height_mm": 200, "bore_mm": 20})
    assert normalize_part({"type": "cylinder", "diameter_mm": 120, "height_mm": 30, "bore_mm": 20})["bore_mm"] == 20


def test_snap_profile_size():
    from nadiroforge.sw_batch import snap_profile_size
    sizes = ["20 x 20 x 2", "30 x 30 x 2.6", "40 x 40 x 4", "50 x 50 x 5"]
    assert snap_profile_size("40 x 40 x 4", sizes) == ("40 x 40 x 4", "")
    assert snap_profile_size("40x40x3", sizes)[0] == "40 x 40 x 4"
    assert snap_profile_size("30 x 30 x 2", sizes)[0] == "30 x 30 x 2.6"
    assert snap_profile_size("50 x 50 x 3", sizes)[0] == "50 x 50 x 5"


def test_table_frame_lines_butt_joints():
    from nadiroforge.sw_extra import table_frame_lines
    lines, groups = table_frame_lines(2000, 1000, 1000, 2, 40, "ring", 200)
    assert groups[0] == [0, 1, 2, 3] and all(len(g) == 1 for g in groups[1:]) and len(lines) == 12
    ring_y = lines[0][0][1]
    assert ring_y + 20 == 998                       # üst kuşak üstü = tabla altı
    for a, b in lines[4:8]:                          # ayaklar kuşağın altına biter
        assert a[1] == 0 and b[1] == ring_y - 20
    x = lines[0][1][0]
    for a, b in lines[8:10]:                         # alt kuşak ayak iç yüzleri arasında
        assert abs(a[0]) == x - 20 and abs(b[0]) == x - 20


def test_plan_variables_naming():
    from nadiroforge.sw_extra import plan_variables
    dims = [{"name": "D1@Çizim1", "value": 100, "feature": "Çizim1"}, {"name": "D2@Çizim1", "value": 50, "feature": "Çizim1"},
            {"name": "D1@Ekstrüzyon1", "value": 50, "feature": "Ekstrüzyon1"}]
    p = plan_variables(dims)
    assert list(p) == ["A", "B", "C"] and p["A"]["value"] == 100
    p = plan_variables(dims, merge_equal=True)
    assert list(p) == ["A", "B"] and p["B"]["dimensions"] == ["D2@Çizim1", "D1@Ekstrüzyon1"]
    p = plan_variables(dims, names={"D1@Çizim1": "Boy", "D2": "En"})
    assert p["Boy"]["dimensions"] == ["D1@Çizim1"] and p["En"]["value"] == 50
    assert list(plan_variables(dims, taken={"a"}))[0] == "B"
    assert list(plan_variables(dims, names="descriptive"))[0] == "Cizim1_D1"


def test_edit_hint_routes_existing_model_edits():
    from nadiroforge.agent import edit_hint
    assert "parametrize_dimensions" in edit_hint("Bu parçanın tüm ölçülerini global değişkenlere bağla, harflerle")
    assert "parametrize_dimensions" in edit_hint("mevcut modelimi otonom hale getir")
    assert "set_global_variables" in edit_hint("A değişkenini 200 yap")
    assert "update_metal_table" in edit_hint("bu masanın boyunu 1600 yap")
    assert edit_hint("Ø20 mil çiz") == ""

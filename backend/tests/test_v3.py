"""v3.0.0: saydamlık, ajan başına LM Studio ayarı, anahtarla model listesi, Antigravity, serbest montaj."""
import json
import subprocess
from pathlib import Path

import pytest

from nadiroforge import config


@pytest.fixture
def cfg(monkeypatch):
    c = config.load()
    saved = json.loads(json.dumps(c))
    monkeypatch.setattr(config, "save", lambda x: None)
    yield c
    c.clear()
    c.update(saved)


def test_transparency_resolve():
    from nadiroforge.render_studio import materials as M
    r = M.resolve({"preset": "paint_gloss", "color": [1, 0, 0]}, {"transp": 0.6, "see": "glass"})
    assert r["transp"] == 0.6 and r["see"] == "glass"
    r = M.resolve({"preset": "paint_gloss", "color": [1, 0, 0]}, {"transp": 0.6, "see": "bogus"})
    assert r["see"] == "ghost"
    assert "transp" not in M.resolve({"preset": "steel_machined"}, {"transp": 0})
    assert M.resolve({"preset": "steel_machined"}, {"transp": 5})["transp"] == 0.95
    assert set(M.catalog()["see_styles"]) == {"ghost", "glass", "frosted"}


def test_profile_fallback(cfg):
    from nadiroforge import lmstudio
    cfg["models"]["coder"] = "google/gemma-4-12b-qat"
    cfg["models"]["coder_big"] = ""
    cfg["lmstudio"]["profiles"] = {"assembly": {"context_length": 32768}}
    p = lmstudio.profile("assembly")
    assert p["model"] == "google/gemma-4-12b-qat" and p["context_length"] == 32768
    assert lmstudio.profile("research")["model"] == "google/gemma-4-12b-qat"


def test_loaded_model_is_not_reloaded(cfg, monkeypatch):
    """Kullanıcının LM Studio'da yüklediği model her komutta yeniden yüklenmemeli (ayarları sıfırlanmasın)."""
    from nadiroforge import lmstudio
    cfg["models"]["coder"] = "google/gemma-4-12b-qat"
    cfg["lmstudio"]["profiles"] = {}
    calls = []
    monkeypatch.setattr(lmstudio, "ensure_server", lambda: True)
    monkeypatch.setattr(lmstudio, "loaded_info", lambda: [{"identifier": "google/gemma-4-12b-qat",
                                                           "key": "google/gemma-4-12b-qat", "context": 8192}])
    monkeypatch.setattr(lmstudio, "run_lms", lambda *a, **k: calls.append(a) or (0, ""))
    vm = lmstudio.VramManager()
    for _ in range(3):
        assert vm.ensure("coder") == "google/gemma-4-12b-qat"
    assert calls == []  # unload / load yok


def test_profile_loads_own_copy_once(cfg, monkeypatch):
    from nadiroforge import lmstudio
    cfg["models"]["coder"] = "google/gemma-4-12b-qat"
    cfg["lmstudio"]["profiles"] = {"coder": {"context_length": 32768, "gpu": "max"}}
    loaded = [{"identifier": "google/gemma-4-12b-qat", "key": "google/gemma-4-12b-qat", "context": 8192}]
    calls = []

    def fake_lms(*a, **k):
        calls.append(a)
        if a[0] == "load":
            loaded.append({"identifier": "nf-coder", "key": a[1], "context": 32768})
        return 0, ""
    monkeypatch.setattr(lmstudio, "ensure_server", lambda: True)
    monkeypatch.setattr(lmstudio, "loaded_info", lambda: list(loaded))
    monkeypatch.setattr(lmstudio, "run_lms", fake_lms)
    vm = lmstudio.VramManager()
    assert vm.ensure("coder") == "nf-coder"
    assert vm.ensure("coder") == "nf-coder"
    loads = [c for c in calls if c[0] == "load"]
    assert len(loads) == 1 and "--identifier" in loads[0] and "32768" in loads[0]
    assert not any(c[:2] == ("unload", "--all") for c in calls)  # kullanıcının modeline dokunulmaz


def test_models_for_antigravity(cfg, monkeypatch):
    from nadiroforge import antigravity, cloud
    monkeypatch.setattr(antigravity, "models", lambda refresh=False: [{"id": "gemini-4-neon-high", "name": "Neon"}])
    assert cloud.models_for("antigravity")[0]["id"] == "gemini-4-neon-high"
    with pytest.raises(ValueError):
        cloud.models_for("openai", "")  # anahtarsız sağlayıcı değil


def test_antigravity_parse_and_prompt(monkeypatch):
    from nadiroforge import antigravity as ag
    out = "gemini-4-neon-xhigh           Gemini Neon (XHigh)\ngemini-4-hydrogen-medium      Gemini Hydrogen (Medium)\n"
    monkeypatch.setattr(ag, "_run", lambda args, **k: (0, out, ""))
    monkeypatch.setattr(ag, "_models_cache", (0.0, []))
    ms = ag.models(refresh=True)
    assert [m["id"] for m in ms] == ["gemini-4-neon-xhigh", "gemini-4-hydrogen-medium"]
    assert ag.pick([m["id"] for m in ms])["model_fast"] == "gemini-4-hydrogen-medium"
    p = ag._prompt([{"role": "system", "content": "S"}, {"role": "user", "content": "kutu çiz"}],
                   [{"type": "function", "function": {"name": "create_box", "description": "d", "parameters": {}}}])
    assert "create_box" in p and '"tool"' in p and "kutu çiz" in p
    imgs = []
    p2 = ag._prompt([{"role": "user", "content": [{"type": "text", "text": "oku"},
                                                  {"type": "image_url", "image_url": {"url": "data:image/png;base64,iVBO"}}]}],
                    None, imgs)
    assert imgs == ["data:image/png;base64,iVBO"] and "resim1.png" in p2
    with pytest.raises(ag.Unsupported):  # kayıt yeri verilmezse görsel desteklenmez
        ag._prompt([{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "x"}}]}], None)
    env = json.dumps({"status": "SUCCESS", "response": "tamam", "usage": {"input_tokens": 3, "output_tokens": 1}})
    monkeypatch.setattr(ag, "_run", lambda args, **k: (0, "log line\n" + env + "\n", ""))
    r = ag.chat("gemini-4-neon-high", [{"role": "user", "content": "x"}])
    assert r.choices[0].message.content == "tamam" and r.usage.prompt_tokens == 3


def test_free_design_helpers():
    from nadiroforge.colony_builder import free_design as FD
    code = FD.code_from("bak\n```python\nmontaj = nf.Montaj('x')\n```")
    assert code.startswith("import nf_cad as nf") and "import cadquery as cq" in code
    assert "KRİTİK" in FD.issues_text({"ok": True, "critical": ["a ↔ b"], "warnings": []})
    assert "Program hata" in FD.issues_text({"ok": False, "error": "x"})


def test_research_strip():
    from nadiroforge import research
    t = research._strip("<p>Body 42.3 mm</p><script>x=1</script><td>a</td><td>b</td>")
    assert "42.3 mm" in t and "x=1" not in t


def test_free_asm_worker(tmp_path):
    from nadiroforge import cadquery_bridge as cb, paths
    if not cb.available():
        pytest.skip("CadQuery ortamı yok")
    model = tmp_path / "model.py"
    model.write_text(
        "import cadquery as cq\nimport nf_cad as nf\n"
        "montaj = nf.Montaj('t')\n"
        "montaj.ekle('P01', cq.Workplane('XY').box(100, 100, 10, centered=(True, True, False)), renk='govde')\n"
        "montaj.ekle('P02', cq.Workplane('XY').box(20, 20, 20, centered=(True, True, False)), yer=(0, 0, 5))\n"
        "montaj.ekle('P03', nf.rulman(kod='608'), yer=(0, 0, 300))\n"
        "montaj.ekle('B11', nf.civata_din912(3, 10), kategori='baglanti', yer=(40, 40, 10))\n"
        "montaj.izin('B11', 'P01')\n", encoding="utf-8")
    p = subprocess.run([str(cb.python_exe()), "-I", str(paths.data("scripts", "cad_worker", "free_asm.py")),
                        str(model), str(tmp_path / "out")], capture_output=True, text=True, encoding="utf-8",
                       timeout=300)
    res = json.loads(next(ln for ln in p.stdout.splitlines() if ln.startswith("@@JSON"))[6:])
    assert res["ok"] and Path(res["assembly_step"]).exists()
    crit = " ".join(res["critical"])
    assert "P01#1 ↔ P02#1" in crit  # 5 mm iç içe: 2000 mm³
    assert "P03#1: hiçbir parçaya" in crit
    assert "B11" not in crit  # izinli
    bad = tmp_path / "bad.py"
    bad.write_text("import os\nmontaj = None\n", encoding="utf-8")
    p = subprocess.run([str(cb.python_exe()), "-I", str(paths.data("scripts", "cad_worker", "free_asm.py")),
                        str(bad), str(tmp_path / "o2")], capture_output=True, text=True, encoding="utf-8", timeout=120)
    res = json.loads(next(ln for ln in p.stdout.splitlines() if ln.startswith("@@JSON"))[6:])
    assert not res["ok"] and "İzin verilmeyen import" in res["error"]


def test_antigravity_tab_separated_models(monkeypatch):
    """agy 1.6 'models' çıktısı sekme ayraçlı ve önünde 'Fetching…' satırı olabilir."""
    from nadiroforge import antigravity as ag
    out = "gemini-4-neon-high\tGemini Neon (High)\ngemini-4-hydrogen-low\tGemini Hydrogen (Low)\nclaude-sonnet-5-5-high\tClaude Sonnet 5.5 (High)\n"
    monkeypatch.setattr(ag, "_run", lambda args, **k: (0, out, "Fetching available models...\n"))
    monkeypatch.setattr(ag, "_models_cache", (0.0, []))
    ids = [m["id"] for m in ag.models(refresh=True)]
    assert ids == ["gemini-4-neon-high", "gemini-4-hydrogen-low", "claude-sonnet-5-5-high"]
    assert ag.pick(ids) == {"model_fast": "gemini-4-hydrogen-low", "model_smart": "gemini-4-neon-high"}


def test_cloud_key_problem_and_friendly_error():
    from nadiroforge import cloud
    assert "proje kimliği" in cloud.key_problem("gemini", "gen-lang-client-0123456789")
    assert cloud.key_problem("gemini", "AIza" + "x" * 35) == ""
    assert cloud.key_problem("antigravity", "") == ""
    assert "geçersiz" in cloud.friendly_error(RuntimeError("Error code: 400 - Please pass a valid API key"))
    with pytest.raises(ValueError, match="proje kimliği"):
        cloud.models_for("gemini", "gen-lang-client-0123456789")


# ---------------------------------------------------------------- 3.0.2
def test_llm_observer_events(monkeypatch):
    from types import SimpleNamespace
    from nadiroforge import lmstudio
    seen = []
    monkeypatch.setattr(lmstudio, "_chat", lambda *a, **k: SimpleNamespace(
        model="m1", usage=SimpleNamespace(prompt_tokens=10, completion_tokens=3)))
    monkeypatch.setattr(lmstudio, "OBSERVERS", [seen.append])
    monkeypatch.setattr(lmstudio, "_where", lambda tier: ("bulut", "m1"))
    lmstudio.chat("coder", [{"role": "user", "content": "x"}], tier="fast")
    assert [e["phase"] for e in seen] == ["start", "end"]
    assert seen[1]["tokens_in"] == 10 and seen[1]["model"] == "m1" and seen[0]["role_tr"] == "ajan"


def test_drawing_model_grounding_and_rows():
    from nadiroforge import drawing_model as dm
    pv = {"views": [{"label": "front", "box": [0, 0, 100, 80], "dims": [
        {"text": "50", "x": 10, "y": 5, "vertical": False}, {"text": "Ø12", "x": 20, "y": 30, "vertical": False},
        {"text": "7", "x": 40, "y": 40, "vertical": True}]}]}
    g = dm.grounding(pv, skip=[{"text": "7", "x": 40, "y": 40}], variables={"a": 50})
    assert "Ön" in g and "50 (yatay, değişken a)" in g and "Ø12" in g and "7 (" not in g
    assert dm.dims_of(pv, [{"text": "7", "x": 40, "y": 40}]) == [50.0, 12.0]
    bp = {"part_type": "plaka", "operations": [
        {"op": "SketchExtrudeBoss", "plane": "Front", "entities": [{"type": "rect", "corner1": [0, 0], "corner2": [50, 30]}],
         "depth_mm": 8},
        {"op": "SketchExtrudeCut", "plane": "Front", "entities": [{"type": "circle", "center": [25, 15], "radius": 6}],
         "through_all": True}]}
    errs, warns, size = dm.check(bp)
    assert not errs and sorted(size) == [8, 30, 50]
    assert dm.outer_mismatch(size, [50, 12]) == [30.0, 8.0] or set(dm.outer_mismatch(size, [50, 12])) == {30.0, 8.0}
    rows = dm.review_rows(bp)
    hole = next(r for r in rows if "Ø" in r["label"])
    assert hole["value"] == 12
    fixed = dm.apply_rows(bp, [{**hole, "value": 14}])
    assert fixed["operations"][1]["entities"][0]["radius"] == 7
    assert dm.extract("yorum\n```json\n" + __import__("json").dumps(bp) + "\n```")["part_type"] == "plaka"
    assert "Ekstrüzyon" in dm.describe(bp) and "1 daire" in dm.describe(bp)


def test_sw_native_candidates_and_pick():
    from nadiroforge.colony_builder import sw_native as sn
    tree = {"nodes": [
        {"id": "ROOT", "parent_id": None, "type": "assembly", "name": "M"},
        {"id": "P1", "parent_id": "ROOT", "type": "part", "is_unique": True, "name": "plaka", "spec": {"category": "sac"}},
        {"id": "P2", "parent_id": "ROOT", "type": "part", "is_unique": True, "name": "z20 dişli", "spec": {}},
        {"id": "P3", "parent_id": "ROOT", "type": "part", "is_unique": True, "name": "kapak", "spec": {}},
        {"id": "P4", "parent_id": "ROOT", "type": "part", "is_unique": True, "name": "kol", "spec": {}}]}
    base = {"min": [0, 0, 0], "max": [1, 1, 1], "volume": 1, "faces": 10}
    infos = {"P1": {**base, "face_types": {"PLANE": 6, "CYLINDER": 4}}, "P2": {**base, "face_types": {"PLANE": 6}},
             "P3": {**base, "face_types": {"PLANE": 4, "TORUS": 2}}, "P4": {**base, "faces": 500, "face_types": {"PLANE": 500}}}
    nat, skip = sn.candidates(tree, infos)
    assert [n["id"] for n in nat] == ["P1"]
    assert {n["id"] for n, _ in skip} == {"P2", "P3", "P4"}
    assert sn._pick({"Plaka ": {"x": 1}}, "plaka") == {"x": 1}
    assert sn._json('a ```json\n{"parts": {"p": {}}}\n``` b') == {"parts": {"p": {}}}


def test_photo_model_path_creates_review(monkeypatch):
    import json as _j
    from nadiroforge import agent as A, visual_verify
    ev = []
    ag = A.Agent(ev.append)
    bp = {"part_type": "plaka", "bounding_box_mm": {"x": 50, "y": 30, "z": 8}, "operations": [
        {"op": "SketchExtrudeBoss", "plane": "Front", "entities": [{"type": "rect", "corner1": [0, 0], "corner2": [50, 30]}],
         "depth_mm": 8}]}
    monkeypatch.setattr(visual_verify, "preview", lambda data, ov=None: {"views": [{"label": "front", "box": [0, 0, 9, 9],
                        "dims": [{"text": "50", "x": 1, "y": 1}, {"text": "30", "x": 2, "y": 2, "vertical": True},
                                 {"text": "8", "x": 3, "y": 3}]}]})
    calls = []
    monkeypatch.setattr(ag, "_vision", lambda imgs, prompt, mt=4000, deep=False: calls.append(prompt) or
                        "Plaka.\n```json\n" + _j.dumps(bp) + "\n```")
    monkeypatch.setattr(A, "_tiles", lambda raw, **k: ["x"])
    monkeypatch.setattr(A, "_shrink", lambda raw, mime: (b"x", mime))
    res = ag._photo_model(b"img", "image/png", "", {})
    assert res["ok"] and res.get("pending_approval_id") and len(calls) == 1
    assert "50 (yatay" in calls[0]
    ap = [e for e in ev if e.get("type") == "approval"]
    assert ap and ap[0]["kind"] == "dims" and any("derinlik" in r["label"] for r in ap[0]["preview"]["rows"])


def test_photo_model_repairs_bad_outer_size(monkeypatch):
    import json as _j
    from nadiroforge import agent as A, visual_verify
    ag = A.Agent(lambda e: None)
    good = {"part_type": "p", "operations": [{"op": "SketchExtrudeBoss", "plane": "Front",
            "entities": [{"type": "rect", "corner1": [0, 0], "corner2": [50, 30]}], "depth_mm": 8}]}
    bad = {**good, "operations": [{**good["operations"][0], "depth_mm": 99}]}
    monkeypatch.setattr(visual_verify, "preview", lambda data, ov=None: {"views": [{"label": "front", "box": [0, 0, 9, 9],
                        "dims": [{"text": t, "x": i, "y": i} for i, t in enumerate(("50", "30", "8"))]}]})
    outs = iter([bad, good])
    monkeypatch.setattr(ag, "_vision", lambda *a, **k: "```json\n" + _j.dumps(next(outs)) + "\n```")
    monkeypatch.setattr(A, "_tiles", lambda raw, **k: ["x"])
    monkeypatch.setattr(A, "_shrink", lambda raw, mime: (b"x", mime))
    res = ag._photo_model(b"img", "image/png", "", {})
    assert res["blueprint"]["operations"][0]["depth_mm"] == 8


def test_modular_design_end_to_end(tmp_path):
    """Alt montajlı serbest tasarım: plan -> A1 -> A2 (havada) -> düzeltme -> alt montajlı ağaç."""
    from nadiroforge import cadquery_bridge as cb, paths
    from nadiroforge.colony_builder import modular_design as MD, tree as T
    if not cb.available():
        pytest.skip("CadQuery ortamı yok")
    plan = {"name": "Deneme", "size_mm": [200, 200, 60], "P": {"t": 10},
            "subs": [{"id": "A1", "name": "Taban", "gorev": "plaka", "arayuz": "üst yüz z=t"},
                     {"id": "A2", "name": "Kule", "gorev": "blok", "arayuz": "A1 üstünde"}]}
    a1 = ("```python\ndef alt_A1(montaj, P):\n    montaj.ekle('A1_P01_plaka', cq.Workplane('XY').box(200, 200, P['t'], "
          "centered=(True, True, False)))\n```")
    a2 = lambda z: ("```python\ndef kule(montaj, P):\n    montaj.ekle('A2_P01_blok', cq.Workplane('XY').box(40, 40, 50, "
                    f"centered=(True, True, False)), yer=(0, 0, {z}))\n```")
    seen = []

    def llm(msgs, mt):
        t = msgs[0]["content"]
        seen.append(t)
        if "planı yap" in t:
            return "```json\n" + json.dumps(plan) + "\n```"
        if "Şimdiki adım: A1" in t:
            return a1
        if "Şimdiki adım: A2" in t:
            assert "A1_P01_plaka#1: [-100.0, -100.0, 0.0, 100.0, 100.0, 10.0]" in t
            return a2(300)
        assert "havada" in t
        return a2(10)
    res = MD.design(tmp_path, "deneme kule", llm, cb.python_exe(), paths.data("scripts", "cad_worker", "free_asm.py"),
                    lambda m: None, use_research=False)
    assert res["ok"] and not res["result"]["critical"], res["result"].get("critical")
    tree = T.load(tmp_path / "project_tree.json")
    par = {n["name"]: n["parent_id"] for n in tree["nodes"]}
    assert par["A1_P01_plaka"] == "A1" and par["A2_P01_blok"] == "A2" and par["Kule"] == "ROOT"
    assert tree["project_meta"]["mode"] == "modular" and tree["project_meta"]["status"] == "completed"
    assert "def alt_A2" in (tmp_path / "alt_montajlar" / "A2.py").read_text(encoding="utf-8")
    n = len(seen)  # devam: biten alt montajlar yeniden istenmez
    MD.design(tmp_path, "deneme kule", llm, cb.python_exe(), paths.data("scripts", "cad_worker", "free_asm.py"),
              lambda m: None, use_research=False)
    assert len(seen) == n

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
    with pytest.raises(ag.Unsupported):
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

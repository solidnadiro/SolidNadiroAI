"""Faz 1 (v2): Araç kartı kaydı, iş yöneticisi ve yeni API uçları (SolidWorks gerekmez)."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nadiroforge import tool_cards  # noqa: E402
from nadiroforge.jobs import Jobs  # noqa: E402
from nadiroforge.sw_tools import TOOL_SPECS, SwBridge  # noqa: E402
from nadiroforge.tool_cards import registry  # noqa: E402


def test_every_card_points_to_a_real_tool():
    names = {s["name"] for s in TOOL_SPECS}
    for c in tool_cards.CARDS.values():
        if c["window"] and c["tool"] not in names:
            continue  # yalnız pencerede çalışan araç (batch_jobs.WINDOWS)
        assert c["tool"] in names, c["id"]
        assert hasattr(SwBridge, "t_" + c["tool"]), c["id"]
        assert c["category"] in {i for i, _ in registry.CATEGORIES}, c["id"]


def test_catalog_params_come_from_tool_schema():
    cat = tool_cards.catalog(TOOL_SPECS)
    cards = {c["id"]: c for c in cat["cards"]}
    assert len(cards) == len(tool_cards.CARDS)
    dxf = cards["sheet_dxf"]
    assert "formats" not in dxf["params"]  # kartta sabit: yalnız seçili alanlar gösterilir
    assert dxf["params"]["scope"]["enum"] == ["active", "assembly", "folder"]
    assert dxf["defaults"]["formats"] == ["dxf"]
    assert "properties" in cards["props_bulk"]["params"]  # alan listesi verilmeyen kart tüm şemayı alır


def test_new_card_tool_is_shared_by_agent_and_ui():
    specs, cls = [], type("B", (), {})

    @registry.card_tool("t_demo_tool", category="data", title="Demo", desc="Demo aracı. Ayrıntı.",
                         parameters={"type": "object", "properties": {"n": {"type": "integer"}}})
    def demo(self, n: int = 1):
        return {"ok": True, "n": n * 2}
    try:
        registry.install(cls, specs)
        assert specs[-1]["name"] == "t_demo_tool"
        assert cls().t_t_demo_tool(n=3) == {"n": 6, "ok": True}
        card = [c for c in registry.catalog(specs)["cards"] if c["id"] == "t_demo_tool"][0]
        assert card["desc"] == "Demo aracı" and card["params"] == {"n": {"type": "integer"}}
    finally:
        registry._NEW_TOOLS.pop()
        registry.CARDS.pop("t_demo_tool")


def test_jobs_run_in_background_and_report():
    events = []
    jobs = Jobs(events.append)
    ok = jobs.start("iyi", lambda: {"ok": True, "file": "a.pdf"})
    bad = jobs.start("kötü", lambda: (_ for _ in ()).throw(RuntimeError("patladı")))
    for _ in range(100):
        if all(jobs.get(j["id"])["status"] != "running" for j in (ok, bad)):
            break
        time.sleep(0.01)
    assert jobs.get(ok["id"])["status"] == "done"
    assert jobs.get(bad["id"])["status"] == "failed"
    assert "patladı" in jobs.get(bad["id"])["result"]["error"]
    assert [e["status"] for e in events if e["id"] == ok["id"]] == ["running", "done"]


def test_api_catalog_and_unknown_card():
    from fastapi.testclient import TestClient
    from nadiroforge.server import app
    c = TestClient(app)
    r = c.get("/api/cards/catalog").json()
    assert r["ok"] and r["cards"] and r["categories"]
    assert c.post("/api/cards/run/yok", json={"args": {}}).status_code == 404


def test_param_name_suggestions_are_cleaned_and_safe():
    from nadiroforge import param_names
    assert param_names.clean_name("Et kalınlığı") == "Et_kalinligi"
    assert param_names.clean_name("3 delik") == "P_3_delik"
    dims = [{"name": "D1@Çizim1", "value": 500}, {"name": "D2@Çizim1", "value": 210},
            {"name": "D3@Çizim2", "value": 25}, {"name": "D4@Çizim2", "value": 25}]
    out = param_names.sanitize({"d1@çizim1": "Boy", "D2@Çizim1": "Boy", "D3@Çizim2": "Flans", "D4@Çizim2": "Flans",
                                "D9@Yok": "X", "D3@Çizim1": ""}, dims, taken={"boy"})
    assert out == {"D1@Çizim1": "Boy_2", "D2@Çizim1": "Boy_3", "D3@Çizim2": "Flans", "D4@Çizim2": "Flans"}

from nadiroforge.sw_tools import TOOL_SPECS, SwBridge
from nadiroforge.tool_cards import catalog


def test_shortcut_tools_registered():
    ids = {c["id"] for c in catalog(TOOL_SPECS)["cards"]}
    for name in ("open_file_location", "file_history", "where_used", "insert_components"):
        assert name in ids and hasattr(SwBridge, f"t_{name}")
    for w in ("batch_tasks", "smart_save"):
        assert w in ids

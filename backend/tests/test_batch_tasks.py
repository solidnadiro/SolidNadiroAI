from nadiroforge import batch_tasks as BT


def test_validate_and_normalize(tmp_path):
    assert BT.validate([]) == ["En az bir görev seçin"]
    assert BT.validate([{"id": "nope"}])
    assert BT.validate([{"id": "units", "params": {"system": "xx"}}])
    assert BT.validate([{"id": "rename", "params": {"find": " "}}])
    assert BT.validate([{"id": "macro", "params": {"path": str(tmp_path / "a.swp")}}])  # yok
    (tmp_path / "a.swp").write_bytes(b"x")
    assert BT.validate([{"id": "macro", "params": {"path": str(tmp_path / "a.swp")}}, {"id": "save"}]) == []
    n = BT.normalize([{"id": "save"}, {"id": "units"}, {"id": "view"}])
    assert [t["id"] for t in n] == ["units", "view", "save"]
    assert n[0]["params"] == {"system": "mmgs"}


def test_applies_and_rename():
    assert BT.applies("toolbox", "a.SLDPRT") and not BT.applies("toolbox", "a.sldasm")
    assert BT.applies("save", "x.slddrw") and not BT.applies("cutlist", "x.slddrw")
    assert BT.rename("Çizim1", "Çizim", "Eskiz") == "Eskiz1"
    ids = [t["id"] for t in BT.catalog_for_ui()]
    assert len(ids) == len(set(ids)) == len(BT.CATALOG)

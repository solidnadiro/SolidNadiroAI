"""Dosya dizini araması, montaj ağacı HTML'i ve kalıcı iş geçmişi."""
import time
from pathlib import Path

from nadiroforge import batch_jobs, file_index
from nadiroforge.jobs import Jobs


def test_file_index_search(tmp_path, monkeypatch):
    (tmp_path / "Şase").mkdir()
    for n in ("Şase/Ana_Şase.SLDPRT", "Şase/Montaj.SLDASM", "Şase/Montaj.SLDDRW", "notlar.txt", "~$Kilit.SLDPRT"):
        (tmp_path / n).write_bytes(b"x")
    monkeypatch.setattr(file_index, "index_file", lambda: tmp_path / "idx.json")
    monkeypatch.setattr(file_index, "_roots_file", lambda: tmp_path / "roots.json")
    assert file_index.set_roots([str(tmp_path), str(tmp_path / "yok")]) == [str(tmp_path)]
    r = file_index.build()
    assert r["files"] == 3  # txt ve kilit dosyası atlanır
    hits = file_index.search("sase")  # Türkçe harf sadeleştirme
    assert {h["name"] for h in hits["items"]} == {"Ana_Şase.SLDPRT", "Montaj.SLDASM", "Montaj.SLDDRW"}  # klasör adından da
    assert [h["kind"] for h in file_index.search("montaj", "drawing")["items"]] == ["drawing"]
    assert file_index.search("ana sase")["items"][0]["name"] == "Ana_Şase.SLDPRT"


def test_tree_html():
    tree = {"name": "Ana", "kind": "assembly", "qty": 1, "children": [
        {"name": "Alt <1>", "kind": "assembly", "qty": 2, "children": [{"name": "Civata", "kind": "part", "qty": 4, "material": "Çelik"}]}]}
    html = batch_jobs.tree_html([tree], "Deneme")
    assert "Alt &lt;1&gt;" in html and "×2" in html and "×4" in html and "Çelik" in html


def test_job_history(tmp_path):
    j = Jobs(lambda ev: None)
    j.history_file = tmp_path / "h.json"
    j.start("İş", lambda: {"ok": True, "report": "r.xlsx", "counts": {"ok": 2}}, rerun={"kind": "window", "wid": "bbox"})
    for _ in range(50):
        if j.history():
            break
        time.sleep(0.05)
    h = j.history()[0]
    assert h["title"] == "İş" and h["report"] == "r.xlsx" and h["counts"] == {"ok": 2} and h["status"] == "done" and h["rerun"]["wid"] == "bbox"
    assert Path(j.history_file).exists()


def test_property_query():
    from nadiroforge import file_index as FI
    w, f = FI.parse_query("Mil malzeme:AISI C:\\Proje")
    assert w == ["mil", "c:\\proje"] and f == [("malzeme", "aisi")]
    props = [(FI._fold(k), f"{k}: {v}", FI._fold(v)) for k, v in {"Malzeme": "AISI 304", "SacKalinlik": "2"}.items()]
    assert FI.match("mil_1.sldprt", "d:/mil_1.sldprt", props, ["mil"], [("malzeme", "aisi")]) == (3, "Malzeme: AISI 304")
    assert FI.match("plaka.sldprt", "d:/plaka.sldprt", props, ["aisi"], []) == (0, "Malzeme: AISI 304")
    assert FI.match("plaka.sldprt", "d:/plaka.sldprt", props, [], [("kalinlik", "3")]) is None
    assert FI.match("plaka.sldprt", "d:/plaka.sldprt", [], ["aisi"], []) is None

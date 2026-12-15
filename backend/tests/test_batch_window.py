"""Toplu araç penceresi: dosya tarama, ad şablonu, iş döngüsü ve dönüştürücü uç noktası (SolidWorks olmadan)."""
import threading
import time
from pathlib import Path

from nadiroforge import batch_ui


def _touch(p: Path, size=10):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"x" * size)
    return p


def test_scan_folder_recursive_and_dedupe(tmp_path):
    _touch(tmp_path / "A.SLDPRT")
    _touch(tmp_path / "B.sldasm")
    _touch(tmp_path / "A.SLDDRW")
    _touch(tmp_path / "~$A.SLDPRT")  # SolidWorks geçici dosyası
    _touch(tmp_path / "not.txt")
    _touch(tmp_path / "alt" / "C.SLDPRT")
    flat = batch_ui.scan([str(tmp_path)])["files"]
    assert [f["name"] for f in flat] == ["A.SLDDRW", "A.SLDPRT", "B.sldasm"]
    assert {f["kind"] for f in flat} == {"part", "assembly", "drawing"}
    deep = batch_ui.scan([str(tmp_path), str(tmp_path / "A.SLDPRT")], recursive=True)
    assert len(deep["files"]) == 4 and not deep["skipped"]
    assert batch_ui.scan([str(tmp_path / "yok.SLDPRT")])["skipped"]


def test_with_drawings(tmp_path):
    a, b = _touch(tmp_path / "A.SLDPRT"), _touch(tmp_path / "B.SLDPRT")
    d = _touch(tmp_path / "A.SLDDRW")
    out = batch_ui.with_drawings([str(a), str(b), str(d)])
    assert len(out) == 3  # zaten listedeki resim iki kez eklenmez
    assert batch_ui.with_drawings([str(a)])[-1].lower() == str(d).lower()


def test_name_template():
    nf = batch_ui.name_for
    assert nf("{name}", r"C:\x\Flans.SLDPRT") == "Flans"
    assert nf("{name}_{config}_{rev}", "Flans.SLDPRT", "Uzun", {"Revizyon": "B"}) == "Flans_Uzun_B"
    assert nf("{ParcaNo}-{name}", "Flans.SLDPRT", props={"parcano": "P-12"}) == "P-12-Flans"
    assert nf("{name}_{rev}", "Flans.SLDPRT") == "Flans"  # boş alanın ayıracı kalmaz
    assert nf("{name}_{date}", "F.SLDPRT", date="20261214") == "F_20261214"
    assert nf("{yok}", "Flans.SLDPRT") == "Flans"
    assert nf("{name}", "F.SLDPRT", props={}) == "F" and "/" not in nf("{x}", "a.sldprt", props={"x": "a/b"})


def test_unique_target(tmp_path):
    used = set()
    a = batch_ui.unique_target(tmp_path / "F.step", used)
    b = batch_ui.unique_target(tmp_path / "F.step", used)
    assert a.name == "F.step" and b.name == "F_2.step"


def test_run_files_rows_errors_and_cancel():
    events = []
    report = lambda frac, text="", **extra: events.append((frac, text, extra))  # noqa: E731
    cancel = threading.Event()

    def one(path):
        if path == "b":
            raise RuntimeError("bozuk")
        if path == "c":
            cancel.set()
        return [{"format": "step", "status": "ok", "out": path + ".step"}]
    res = batch_ui.run_files(["a", "b", "c", "d"], one, report, cancel)
    assert res["counts"] == {"ok": 2, "skip": 0, "error": 1} and res["cancelled"]
    assert [r["file"] for r in res["rows"]] == ["a", "b", "c"]  # d durdurulduğu için işlenmez
    assert any(e[2].get("row", {}).get("note") == "bozuk" for e in events)
    assert events[-1][1] == "Durduruldu"


def test_convert_endpoint(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    from nadiroforge import server
    calls = []

    def fake(name, args):
        calls.append((name, args))
        out = str(tmp_path / (Path(args["path"]).stem + ".step"))
        return {"ok": True, "rows": [{"format": "step", "status": "ok", "out": out}]}
    monkeypatch.setattr(server.BRIDGE, "run_tool", fake)
    c = TestClient(server.app)
    assert not c.post("/api/batch/convert", json={"files": [], "formats": ["step"]}).json()["ok"]
    files = [r"C:\p\A.SLDPRT", r"C:\p\A.SLDDRW", r"C:\p\B.SLDPRT"]
    r = c.post("/api/batch/convert", json={"files": files, "formats": ["step", "pdf"], "output_dir": str(tmp_path),
                                           "configs": "all", "junk": 1}).json()
    assert r["ok"] and r["output_dir"] == str(tmp_path)
    for _ in range(100):
        job = server.JOBS.get(r["job"]["id"])
        if job["status"] != "running":
            break
        time.sleep(0.02)
    assert job["status"] == "done" and job["result"]["counts"]["ok"] == 3
    by = {Path(a["path"]).name: a for _, a in calls}
    assert by["A.SLDPRT"]["drawing_in_list"] and not by["B.SLDPRT"]["drawing_in_list"]
    assert not by["A.SLDDRW"]["drawing_in_list"] and by["A.SLDPRT"]["configs"] == "all"
    assert len(by["B.SLDPRT"]["taken"]) == 2  # önceki dosyaların çıktıları ad çakışması için gönderilir
    assert c.post(f"/api/jobs/{r['job']['id']}/cancel").json()["ok"]
    assert not c.post("/api/jobs/yok/cancel").json()["ok"]
    # seçilen çıktı klasörü Gezgin'de açılabilir, rastgele klasör açılamaz
    assert str(tmp_path.resolve()).lower() in server.OPENABLE
    assert not c.post("/api/open", json={"path": "C:\\Windows"}).json()["ok"]


def test_open_only_our_outputs(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from nadiroforge import server
    opened = []
    monkeypatch.setattr(server.os, "startfile", lambda p: opened.append(p), raising=False)
    f = tmp_path / "Resim.pdf"
    f.write_bytes(b"%PDF")
    exe = tmp_path / "x.exe"
    exe.write_bytes(b"MZ")
    c = TestClient(server.app)
    assert not c.post("/api/open", json={"path": str(f), "mode": "file"}).json()["ok"]  # henüz hiçbir sonuçta yok
    server.HUB.history.append({"type": "tool_result", "result": {"pdf": str(f), "x": str(exe)}})
    try:
        assert c.post("/api/open", json={"path": str(f), "mode": "file"}).json()["ok"] and opened == [str(f.resolve())]
        assert not c.post("/api/open", json={"path": str(exe), "mode": "file"}).json()["ok"]
    finally:
        server.HUB.history.pop()

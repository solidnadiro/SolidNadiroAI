"""Pencereli toplu araçların ortak iş akışı ve raporları (SolidWorks gerekmez)."""
import threading

from nadiroforge import batch_jobs


class FakeBridge:
    def __init__(self, rows_by_file):
        self.rows = rows_by_file
        self.calls = []

    def run_tool(self, name, args):
        self.calls.append((name, args))
        r = self.rows.get(args.get("path"))
        if isinstance(r, Exception):
            return {"ok": False, "error": str(r)}
        return {"ok": True, "rows": [dict(x) for x in r]}


def _sheet(th, mat, q, length=200.0, width=100.0, mass=1.0, bends=2):
    return {"status": "ok", "thickness": th, "material": mat, "length": length, "width": width,
            "area_m2": length * width / 1e6, "bends": bends, "cut_m": 0.6, "mass_kg": mass, "qty": q}


def test_runner_passes_qty_and_writes_report(tmp_path):
    files = [r"C:\p\A.SLDPRT", r"C:\p\B.SLDPRT", r"C:\p\C.SLDPRT"]
    fb = FakeBridge({files[0]: [_sheet(2, "AISI 304", 4)], files[1]: [_sheet(2, "AISI 304", 1, mass=2.0)],
                     files[2]: RuntimeError("açılamadı")})
    run = batch_jobs.make_runner(fb, "sheet_report", files, {"props": []}, {files[0]: 4}, tmp_path, threading.Event())
    events = []
    res = run(lambda f, t="", **kw: events.append(kw.get("row")))
    assert [c[1]["qty"] for c in fb.calls] == [4, 1, 1]
    assert res["counts"] == {"ok": 2, "skip": 0, "error": 1} and res["report"].endswith(".xlsx")
    import openpyxl
    wb = openpyxl.load_workbook(res["report"])
    summary = list(wb["Kalınlık özeti"].iter_rows(values_only=True))
    assert summary[1][:4] == (2, "AISI 304", 2, 5)  # 2 çeşit, 4 + 1 adet
    assert summary[1][5] == 6.0  # kütle × adet: 1×4 + 2×1
    assert len([e for e in events if e]) == 3


def test_runner_collects_outputs_as_taken(tmp_path):
    files = ["a.SLDPRT", "b.SLDPRT"]
    fb = FakeBridge({"a.SLDPRT": [{"status": "ok", "out": str(tmp_path / "x.dxf")}], "b.SLDPRT": []})
    run = batch_jobs.make_runner(fb, "sheet_flat", files, {}, {}, tmp_path, threading.Event())
    run(lambda *a, **k: None)
    assert fb.calls[1][1]["taken"] == [str(tmp_path / "x.dxf")]


def test_cancel_skips_report(tmp_path):
    ev = threading.Event()
    ev.set()
    run = batch_jobs.make_runner(FakeBridge({}), "sheet_report", ["a.SLDPRT"], {}, {}, tmp_path, ev)
    res = run(lambda *a, **k: None)
    assert res["cancelled"] and "report" not in res


def test_batch_run_endpoint(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    from nadiroforge import server
    c = TestClient(server.app)
    assert c.post("/api/batch/run/yok", json={"files": ["a"]}).status_code == 404
    assert not c.post("/api/batch/run/sheet_flat", json={"files": []}).json()["ok"]
    seen = {}
    monkeypatch.setattr(batch_jobs, "make_runner", lambda *a: seen.update(args=a) or (lambda report: {"ok": True}))
    j = c.post("/api/batch/run/sheet_flat", json={"files": ["a.SLDPRT"], "options": {"formats": ["dwg"]},
                                                   "qty": {"a.SLDPRT": 3}, "output_dir": str(tmp_path)}).json()
    assert j["ok"] and j["output_dir"] == str(tmp_path)
    assert seen["args"][2] == ["a.SLDPRT"] and seen["args"][3] == {"formats": ["dwg"]} and seen["args"][4] == {"a.SLDPRT": 3}


def test_window_cards_in_catalog():
    from nadiroforge import tool_cards
    from nadiroforge.sw_tools import TOOL_SPECS
    cards = {c["id"]: c for c in tool_cards.catalog(TOOL_SPECS)["cards"]}
    assert cards["sheet_dxf"]["window"] == "sheet_flat" and cards["sheet_report"]["window"] == "sheet_report"
    for c in cards.values():
        if c["window"]:
            assert c["window"] in batch_jobs.WINDOWS or c["window"] == "convert"


def test_fmt_mm_and_clean_material():
    from nadiroforge.sw_xbatch import _clean_mat, fmt_mm
    assert fmt_mm(2.0) == "2" and fmt_mm(1.5) == "1.5" and fmt_mm(None) == ""
    assert _clean_mat("Malzeme <belirli değil>") == "" and _clean_mat("AISI 304") == "AISI 304"


def test_finish_pdf_merges_with_bookmarks(tmp_path):
    from pypdf import PdfReader, PdfWriter
    outs = []
    for n in ("B", "A"):
        w = PdfWriter()
        w.add_blank_page(100, 100)
        p = tmp_path / f"{n}.pdf"
        with open(p, "wb") as f:
            w.write(f)
        outs.append({"status": "ok", "out": str(p)})
    assert batch_jobs.finish_pdf(outs, tmp_path, {"merge": False}) == {}
    res = batch_jobs.finish_pdf(outs + [{"status": "error"}], tmp_path, {"merge": True, "sort": "name", "merge_name": "Hepsi"})
    r = PdfReader(res["report"])
    assert len(r.pages) == 2 and [o.title for o in r.outline] == ["A", "B"] and res["report"].endswith("Hepsi.pdf")


def test_pdf_runner_prefers_listed_drawing(tmp_path):
    files = [r"C:\p\A.SLDPRT", r"C:\p\A.SLDDRW", r"C:\p\B.SLDPRT"]
    fb = FakeBridge({f: [] for f in files})
    batch_jobs.make_runner(fb, "pdf", files, {}, {}, tmp_path, threading.Event())(lambda *a, **k: None)
    assert [c[1]["path"] for c in fb.calls] == [r"C:\p\A.SLDDRW", r"C:\p\B.SLDPRT"]


def test_finish_bom_and_bbox(tmp_path):
    from PIL import Image
    img = tmp_path / "a.png"
    Image.new("RGB", (60, 40), "red").save(img)
    rows = [{"status": "ok", "assembly": "M1.SLDASM", "file": r"C:\p\A.SLDPRT", "config": "", "qty": 2, "kind": "part",
             "props": {"ParcaNo": "P-1"}, "material": "S235", "mass_kg": 1.5, "image": str(img)},
            {"status": "ok", "assembly": "M2.SLDASM", "file": r"C:\p\A.SLDPRT", "config": "", "qty": 3, "kind": "part"}]
    import openpyxl
    wb = openpyxl.load_workbook(batch_jobs.finish_bom(rows, tmp_path, {"props": ["ParcaNo"], "merge_all": True})["report"])
    assert wb.sheetnames == ["Toplam", "M1", "M2"]
    top = list(wb["Toplam"].iter_rows(min_row=2, values_only=True))[0]
    assert top[2:6] == ("A", None, 5, "P-1") and len(wb["M1"]._images) == 1
    bb = [{"status": "ok", "file": r"C:\p\A.SLDPRT", "l": 10, "w": 5, "h": 2, "x": 5, "y": 10, "z": 2}]
    ws = openpyxl.load_workbook(batch_jobs.finish_bbox(bb, tmp_path, {})["report"]).active
    assert list(ws.iter_rows(min_row=2, values_only=True))[0][5:8] == (10, 5, 2)


def test_cutopt_and_profile_report(tmp_path):
    from nadiroforge import cutopt
    r = cutopt.optimize([(1992, "a")] * 2 + [(992, "b")] * 2 + [(718, "c")] * 4 + [(1932, "d")] * 2 + [(7000, "x")], 6000, 3)
    assert r["bar_count"] == 3 and r["too_long"] == [(7000, "x")]
    for b in r["bars"]:
        assert sum(c[0] for c in b["cuts"]) + 3 * (len(b["cuts"]) - 1) <= 6000
    rows = [{"status": "ok", "profile": "KUTU 30x30x2", "material": "S235", "length": 1000, "qty": 7, "label": "P"}]
    import openpyxl
    wb = openpyxl.load_workbook(batch_jobs.finish_profile_cuts(rows, tmp_path, {"stock_mm": 6000, "kerf_mm": 3})["report"])
    plan = list(wb["Kesim planı"].iter_rows(min_row=2, values_only=True))
    assert len(plan) == 2 and plan[0][2] == "1000 × 5 (P)" and plan[1][2] == "1000 × 2 (P)"


def test_drawing_layout_helpers():
    from nadiroforge.sw_xbatch import layout_views, next_rev, pick_scale
    assert pick_scale((0.05, 0.03, 0.02), 0.42, 0.297) == (2, 1)
    assert pick_scale((2.0, 1.0, 0.8), 0.42, 0.297) == (1, 20)
    f, t, s = layout_views((0.1, 0.05, 0.04), 1.0, 0.42, 0.297, third=False)
    assert t[1] < f[1] and s[0] > f[0] and s[1] == f[1]  # 1. açı: üst görünüş altta, yan görünüş sağda
    f, t, s = layout_views((0.1, 0.05, 0.04), 1.0, 0.42, 0.297, third=True)
    assert t[1] > f[1]
    assert [next_rev(x) for x in ("", "A", "Z", "01", "R3")] == ["A", "B", "AA", "02", "R4"]


def test_tree_page_size():
    from nadiroforge.batch_jobs import tree_page_size
    t = {"name": "A", "children": [{"name": "B", "children": [{"name": "c"}, {"name": "d"}, {"name": "e"}]}, {"name": "f"}]}
    w, h = tree_page_size([t])
    assert w == max(4 * 150 + 80, 800) and h == 110 + 3 * 150 + 70

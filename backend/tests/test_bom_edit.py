from openpyxl import Workbook

from nadiroforge import bom_edit


def test_diff():
    o = [{"file": "C:/a.SLDPRT", "config": "V", "props": {"ParcaNo": "1", "Tanim": "x"}}]
    e = [{"file": "c:/a.sldprt", "config": "V", "props": {"ParcaNo": "1", "Tanim": "y", "Yeni": "z", "Bos": ""}}]
    assert bom_edit.diff(o, e) == [{"file": "c:/a.sldprt", "config": "V", "props": {"Tanim": "y", "Yeni": "z"}}]


def test_read_xlsx_conflict(tmp_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Toplam"
    ws.append(["No", "Parça", "Yapılandırma", "Adet", "ParcaNo", "Malzeme", "Dosya"])
    ws.append([1, "a", "V", 2, 100.0, "St", "C:/a.SLDPRT"])
    ws.append([2, "b", "", 1, "B1", "St", "C:/b.SLDPRT"])
    ws2 = wb.create_sheet("M1")
    ws2.append(["No", "Parça", "Yapılandırma", "Adet", "ParcaNo", "Kaplama", "Dosya"])
    ws2.append([1, "a", "V", 2, "100", "Boya", "C:/a.SLDPRT"])
    ws2.append([2, "b", "", 1, "B2", "", "C:/b.SLDPRT"])
    p = tmp_path / "bom.xlsx"
    wb.save(p)
    r = bom_edit.read_xlsx(str(p))
    rows = {x["file"]: x for x in r["rows"]}
    assert rows["C:/a.SLDPRT"]["props"] == {"ParcaNo": "100", "Kaplama": "Boya"}
    assert "ParcaNo" not in rows["C:/b.SLDPRT"]["props"] and len(r["conflicts"]) == 1

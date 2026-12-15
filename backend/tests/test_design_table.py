"""Konfigürasyon tablosu yardımcıları: denetim, fark, Excel gidiş-dönüş."""
from nadiroforge import design_table as DT


def test_validate():
    cols = ["D1@Cizim1", "A1@Cizim1", "$DURUM@Kesme1"]
    rows = [{"config": "A", "values": {"D1@Cizim1": "12,5", "A1@Cizim1": -30, "$DURUM@Kesme1": "B"}},
            {"config": "a", "values": {"D1@Cizim1": 0}},
            {"config": "C/1", "values": {"D1@Cizim1": "on", "$DURUM@Kesme1": "belki"}},
            {"config": "", "values": {}}]
    errs = DT.validate(cols, rows, angular={"A1@Cizim1"})
    text = " | ".join(errs)
    assert "a: iki kez" in text and "sıfır ya da negatif" in text and "sayı değil" in text
    assert "anlaşılamadı" in text and "adda" in text and "adı boş" in text
    assert not any("A1@" in e for e in errs)  # açı negatif olabilir
    assert DT.validate(cols, rows[:1], angular={"A1@Cizim1"}) == []


def test_diff_and_parse():
    old = {"V": {"D1@S": 10.0, "$DURUM@K": "Ç"}}
    new = {"V": {"D1@S": "10", "$DURUM@K": "çözülmüş"}, "Yeni": {"D1@S": 20}}
    assert DT.diff(old, new) == {"Yeni": {"D1@S": 20}}
    assert DT.diff(old, {"V": {"D1@S": "12,5"}}) == {"V": {"D1@S": "12,5"}}
    assert DT.parse_number("1 250,5") == 1250.5 and DT.parse_state("S") is True and DT.parse_state("") is False


def test_xlsx_roundtrip(tmp_path):
    cols = ["D1@Çizim1", "$DURUM@Kesme1"]
    rows = [{"config": "Varsayılan", "values": {"D1@Çizim1": 12.0, "$DURUM@Kesme1": "Ç"}},
            {"config": "Uzun", "values": {"D1@Çizim1": 40, "$DURUM@Kesme1": "B"}}]
    p = DT.to_xlsx(tmp_path / "t.xlsx", "Parça1", cols, rows, labels={"D1@Çizim1": "Boy"})
    back = DT.from_xlsx(p)
    assert back["columns"] == cols
    assert back["rows"][1] == {"config": "Uzun", "values": {"D1@Çizim1": 40, "$DURUM@Kesme1": "B"}}

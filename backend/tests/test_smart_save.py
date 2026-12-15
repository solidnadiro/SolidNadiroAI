from nadiroforge import smart_save as SS


def test_compute_sheet_and_mass():
    cfg = SS._merge(SS.DEFAULTS, {"mass": {"unit": "g", "digits": 0}})
    out = SS.compute({"sheet": [{"thickness": 2.0, "length": 100, "width": 250.5, "bends": 3.0}], "mass_kg": 0.1341}, cfg)
    assert out == {"SacKalinlik": "2", "AcinimBoy": "250.5", "AcinimEn": "100", "BukumSayisi": "3",
                   "AcinimOlcu": "250.5 x 100", "Agirlik": "134"}


def test_compute_profile_and_off(tmp_path):
    cfg = SS.load(tmp_path / "yok.json")
    out = SS.compute({"profiles": [{"profile": "40x40x3", "length": 600, "qty": 2}, {"profile": "20x20x2", "length": 300, "qty": 1}]}, cfg)
    assert out["Profil"] == "20x20x2, 40x40x3" and out["ProfilBoy"] == "1500" and out["ProfilAdet"] == "3"
    cfg["sheet"]["thickness"] = ""
    cfg["mass"]["on"] = False
    out = SS.compute({"sheet": [{"thickness": 2, "length": 10, "width": 5}], "mass_kg": 1}, cfg)
    assert "SacKalinlik" not in out and "Agirlik" not in out and out["AcinimOlcu"] == "10 x 5"
    p = tmp_path / "s.json"
    s = SS.save({"auto": True, "bogus": 1, "sheet": {"on": False, "x": 1}}, p)
    assert s["auto"] and "bogus" not in s and "x" not in s["sheet"] and SS.load(p)["sheet"]["on"] is False

"""Aşamalı ajanlar: denetim bilerek bozulmuş montajda hatayı görmeli, sağlam montajda susmalı."""
import json
import subprocess

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


# isort: split
from nadiroforge.colony_builder import engine as E
from nadiroforge.colony_builder import staged_design as SD

try:
    HAS = E.cad_python().exists()
except Exception:  # noqa: BLE001
    HAS = False
needs_cad = pytest.mark.skipif(not HAS, reason="CadQuery ortamı yok")

BASE = """
montaj.parca("taban", lambda: nf.blok(-{GEN}, {GEN}, -60, 60, 0, 15), kutu=[2 * {GEN}, 120, 15])
montaj.parca("braket", lambda: nf.u_braket(80, 40, 80, 5), kutu=[80, 40, 80], kapi={KAPI})
montaj.parca("motor", lambda: {MOTOR}, kutu=[40, 40, 65], eksen="yatay")
montaj.parca("pervane", lambda: {PERVANE}, kutu=[100, 100, 15], eksen="yatay")
montaj.birlestir("braket.alt", "taban.ust", tip="vidali", M=4, adet=4, aralik=[50, 25])
montaj.birlestir({YER}, "motor.alt", tip="vidali", M=3, adet=4, aralik=[20, 20])
montaj.birlestir("motor.ust", "pervane.alt", tip="gecme", cap=5, gir=12)
"""
OK = {"GEN": "60", "KAPI": '{"m": {"yer": [40, 0, 55], "yon": "+X"}}', "MOTOR": "nf.kademeli([[40, 50], [5, 15]])",
      "PERVANE": "nf.pervane(100, 15, 20, 5, 30)", "YER": '"braket.m"'}


def go(tmp_path, code, **deg):
    for k, v in {**OK, **deg}.items():
        code = code.replace("{" + k + "}", v)
    f = tmp_path / "m.py"
    f.write_text("import cadquery as cq\nimport nf_cad as nf\nmontaj = nf.Montaj('T')\n" + code, encoding="utf-8")
    p = subprocess.run([str(E.cad_python()), "-I", str(E.worker_script("free_asm.py")), str(f), str(tmp_path / "o")],
                       capture_output=True, text=True, encoding="utf-8", env=None)
    return json.loads(next(x for x in p.stdout.splitlines() if x.startswith("@@JSON"))[6:])


@needs_cad
def test_good_fan_is_clean_and_placed(tmp_path):
    r = go(tmp_path, BASE)
    assert r["ok"] and not r["critical"], r
    by = {p["ad"]: p for p in r["parts"]}
    assert by["motor"]["konumlar"][0][:3] == [40.0, 0.0, 70.0]  # braket yüzünde, taban + kapı yüksekliği
    assert len(by["VIDA_M3x10" if "VIDA_M3x10" in by else next(k for k in by if k.startswith("VIDA_M3"))]["konumlar"]) == 4


@needs_cad
@pytest.mark.parametrize("deg, beklenen", [
    ({"YER": '"braket.ust"'}, "dikey"),                                          # motor braketin tepesine dikilmiş
    ({"PERVANE": "nf.pervane(100, 15, 20, 5, 30).cut(nf.silindir(30, 0, 15))"}, "göbek"),   # göbeksiz pervane
    ({"MOTOR": "nf.kademeli([[40, 50], [3, 15]])"}, "malzeme yok"),              # mil çapı ince
    ({"MOTOR": "nf.kademeli([[40, 50], [5, 5]])"}, "dış ölçü"),                  # mil kısa
    ({"KAPI": '{"m": {"yer": [0, 20, 55], "yon": "+Y"}}'}, "yüz yok"),           # kapı iki kolun arasındaki boşlukta
    ({"KAPI": '{"m": {"yer": [40, 0, 20], "yon": "+X"}}'}, "aşağı sarkıyor"),     # pervane masanın altına iniyor
    ({"KAPI": '{"m": {"yer": [40, 0, 20], "yon": "+X"}}', "GEN": "120"}, "iç içe"),  # pervane geniş tabana çarpıyor
    ({"PERVANE": "nf.pervane(100, 15, 20, 5, 30).union(nf.silindir(4, 0, 4, yer=(48, 48)))"}, "tek katı değil"),
])
def test_planted_faults_are_found(tmp_path, deg, beklenen):
    r = go(tmp_path, BASE, **deg)
    assert r["ok"] and any(beklenen in x for x in r["critical"]), r["critical"]


@needs_cad
def test_screws_move_to_where_both_parts_have_material(tmp_path):
    r = go(tmp_path, """
montaj.parca("govde", lambda: nf.acik_kutu(100, 70, 40, 3), kutu=[100, 70, 40])
montaj.parca("kapak", lambda: nf.blok(-50, 50, -35, 35, 0, 4), kutu=[100, 70, 4])
montaj.birlestir("govde.ust", "kapak.alt", tip="vidali", M=4, adet=4, aralik=[40, 40])
""")
    v = next(p for p in r["parts"] if p["ad"].startswith("VIDA"))
    assert not r["critical"] and len(v["konumlar"]) == 4 and max(map(abs, v["konumlar"][0][:2])) > 30, r["critical"]


@needs_cad
def test_thick_shaft_end_is_turned_down_with_a_note(tmp_path):
    r = go(tmp_path, BASE, MOTOR="nf.kademeli([[40, 50], [9, 15]])")
    assert not r["critical"] and any("inceltti" in w for w in r["warnings"]), r


@needs_cad
def test_second_bearing_is_measured_not_moved(tmp_path):
    kod = """
montaj.parca("taban", lambda: nf.blok(-70, 70, -40, 40, 0, 10), kutu=[140, 80, 10],
             kapi={"s": {"yer": [-65, 0, 10], "yon": "+Z"}, "g": {"yer": [65, KAC, 10], "yon": "+Z"}})
montaj.parca("duvar", lambda: nf.blok(-5, 5, -30, 30, 0, 80), kutu=[10, 60, 80], adet=2)
montaj.parca("mil", lambda: nf.silindir(10, 0, BOY), eksen="yatay")
montaj.birlestir("taban.s", "duvar#1.alt")
montaj.birlestir("taban.g", "duvar#2.alt")
montaj.birlestir("mil.alt", "duvar#1.sag", tip="gecme", cap=10, gir=10)
montaj.birlestir("mil.ust", "duvar#2.sol", tip="gecme", cap=10, gir=10)
"""
    assert not go(tmp_path, kod.replace("KAC", "0").replace("BOY", "140"))["critical"]
    assert any("5.0 mm kaçık" in x for x in go(tmp_path, kod.replace("KAC", "5").replace("BOY", "140"))["critical"])
    r = go(tmp_path, kod.replace("KAC", "0").replace("BOY", "120"))
    assert r["oneri"] == [{"parca": "mil", "boy": 20.0}], r


def test_small_model_slips_are_normalized():
    st = SD.structure_from(json.dumps({"parcalar": [
        {"id": "Taban", "kutu": [120, 120, 15]},
        {"id": "U-Braket", "kutu": [80, 40, 80], "kapi": [{"yer": [40, 0, 60], "yon": "-X"}]},
        {"id": "Motor", "kademe": [[40, 50], [5, 15]], "kapi": {"arka": {"yer": [0, 0, 20], "yon": "-X"}}}],
        "baglantilar": [{"a": "Taban.alt", "b": "U-Braket.alt", "tip": "vida"},
                        {"a": "U-Braket.kapi[0]", "b": "Motor.arka", "tip": "vidali"}]}))
    for p in st["parcalar"]:
        p["eksen"] = "yatay" if p["id"] == "Motor" else ""
    st["parcalar"] = [SD.normalize(p) for p in st["parcalar"]]
    SD.settle(st)
    assert st["parcalar"][2]["kutu"] == [40, 40, 65] and st["parcalar"][1]["kapi"]["kapi_0"]["yon"] == "+X"
    assert [(c["a"], c["b"], c["tip"]) for c in st["baglantilar"]] == [
        ("Taban.ust", "U_Braket.alt", "vidali"), ("U_Braket.kapi_0", "Motor.alt", "vidali")]


def test_part_code_drops_imports_exports_and_calls():
    c = SD.part_code('```python\nimport cadquery as cq\ndef parca():\n    return cq.Workplane("XY").box(1, 1, 1)\n'
                     'g = parca()\ncq.exporters.export(g, "a.step")\n```')
    assert "import" not in c and "export" not in c and "def parca" in c


@needs_cad
def test_pipeline_uses_clean_short_calls_and_resumes(tmp_path):
    seen = []

    def llm(msgs, _n):
        t = msgs[0]["content"]
        if isinstance(t, list):  # denetçi ajan: metin + montajın resmi
            assert t[1]["image_url"]["url"].startswith("data:image/png;base64,")
            seen.append("resim")
            return '{"duzelt": []}'
        assert len(msgs) == 1 and len(t) < 14000  # her ajan temiz bellekle, 8K bağlama sığacak kadar
        seen.append(t[:30])
        if "araştırma ajanısın" in t:
            return json.dumps({"parcalar": [{"id": "taban", "gorev": "plaka"}, {"id": "kule", "gorev": "dikme"}],
                               "baglantilar": [{"a": "kule", "b": "taban", "tip": "vidali"}]})
        if "kurucu ajansın" in t:
            return json.dumps({"parcalar": [{"id": "taban", "kutu": [80, 80, 8]}, {"id": "kule", "kutu": [40, 40, 60]}],
                               "baglantilar": [{"a": "taban.ust", "b": "kule.alt", "tip": "vidali", "M": 4, "adet": 4, "aralik": [24, 24]}]})
        x, y, z = (80, 80, 8) if "Parça: taban" in t else (40, 40, 60)
        return f"```python\ndef parca():\n    return nf.blok({-x / 2}, {x / 2}, {-y / 2}, {y / 2}, 0, {z})\n```"
    args = ("deneme", llm, E.cad_python(), E.worker_script("free_asm.py"), lambda s: None)
    r = SD.design(tmp_path, *args, use_research=False)
    meta = r["tree"]["project_meta"]
    assert r["ok"] and meta["status"] == "completed", r["result"].get("critical")
    assert len(seen) == 5 and seen[-1] == "resim" and meta["parts_list"] and "vidalanır (4 adet M4)" in meta["assembly_steps"][1]
    SD.design(tmp_path, *args, use_research=False)
    assert len(seen) == 5  # dosyalardan sürer, yeniden sormaz

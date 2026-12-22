"""3.0.3: hoşgörülü montaj kütüphanesi, kullanıcının STEP parçaları, PDF/inç/konik teknik resim."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
CAD = ROOT / ".venv_cad" / "Scripts" / "python.exe"
W = ROOT / "scripts" / "cad_worker"
needs_cad = pytest.mark.skipif(not CAD.exists(), reason="CadQuery ortamı yok")

from nadiroforge import cad_ir, drawing_csg, drawing_model, drawing_pipeline as dp  # noqa: E402
from nadiroforge.colony_builder import free_design as FD, modular_design as MD  # noqa: E402

HEAD = "import cadquery as cq\nimport nf_cad as nf\nP = {'a': 10}\nmontaj = nf.Montaj('T')\nkutu = cq.Workplane('XY').box(10, 10, 10)\n"


def run(tmp_path, body):
    f = tmp_path / "m.py"
    f.write_text(HEAD + body, encoding="utf-8")
    return FD.run_code(CAD, W / "free_asm.py", f, tmp_path / "c", None)


@needs_cad
def test_worker_accepts_common_variants(tmp_path):
    """Kullanıcı günlüklerindeki yazımlar artık programı düşürmüyor."""
    r = run(tmp_path, """
montaj.ekle("A1_a", kutu, renk=nf.RENK.govde, konum=(0, 0, 0))
montaj.ekle(name="A1_b", shape=kutu, color=nf.RENK["YOK_RENK"], position=(0, 0, 10), rotation=(0, 0, 90))
montaj.kopya("A1_b#2", (0, 0, 20))
montaj.bagla("A1_a", "A1_b", mate_type="Concentric", eksen="Z")
montaj.bagla("A1_a", "Shaft", "A1_b", "Shaft", "Concentric")
montaj.izin("A1_a", "A1_b#1", nokta=(0, 0, 0))
""")
    assert r["ok"], r
    assert r["instances"] == 3 and not r["critical"]
    assert r["parts"][0]["renk"][:3] == [0.17, 0.21, 0.27]


@needs_cad
def test_worker_hints(tmp_path):
    r = run(tmp_path, "montaj.yer('A1')\n")
    assert not r["ok"] and "montaj.ekle(" in r["hint"] and r["source"] == "montaj.yer('A1')"
    txt = FD.issues_text(r)
    assert "Hatalı satır" in txt and "montaj.bagla(" in txt
    r = run(tmp_path, "nf.insert_yuvasi(kutu)\n")
    assert "Doğru yazım: nf.insert_yuvasi(wp" in r["hint"]


@needs_cad
def test_change_length_keeps_features(tmp_path):
    r = run(tmp_path, """
b = nf.civata_din912(6, 30)          # baş Z=0..6, gövde Z=0..-30
montaj.ekle("uzun", nf.boy_degistir(b, "Z", -15, 12))
montaj.ekle("kisa", nf.boy_degistir(b, "Z", -20, -8), yer=(50, 0, 0))
montaj.ekle("ayni", b, yer=(100, 0, 0))
""")
    assert r["ok"], r
    h = {p["ad"]: (p["kutu_mm"][2], p["hacim_mm3"]) for p in r["parts"]}
    assert h["uzun"][0] == pytest.approx(48, abs=0.01) and h["kisa"][0] == pytest.approx(28, abs=0.01)
    a = 3.14159 * 9
    assert h["uzun"][1] - h["ayni"][1] == pytest.approx(12 * a, rel=0.01)
    assert h["ayni"][1] - h["kisa"][1] == pytest.approx(8 * a, rel=0.01)
    r = run(tmp_path, "nf.boy_degistir(kutu, 'Z', 40, 5)\n")
    assert not r["ok"] and "aralığında değil" in r["error"]


@needs_cad
def test_user_step_parts(tmp_path):
    """Montaj STEP'i -> benzersiz parçalar, yerel koordinat (eksen Z, alt uç 0) ve modele ölçü metni."""
    src = tmp_path / "kaynak.step"
    code = ("import sys, cadquery as cq\nm = cq.Workplane('YZ').circle(5).extrude(40).translate((100, 20, 30))\n"
            "p = cq.Workplane('XY').box(30, 20, 4).faces('>Z').workplane().hole(10)\na = cq.Assembly()\n"
            "a.add(m, name='mil')\na.add(p, name='flans')\na.add(p, name='flans2', loc=cq.Location(cq.Vector(0, 0, 50)))\n"
            "a.export(sys.argv[1])\n")
    subprocess.run([str(CAD), "-I", "-c", code, str(src)], check=True, timeout=120)
    d = tmp_path / "proje" / "cots_step"
    r = FD.split_parts(CAD, W / "part_split.py", d, [src])
    assert r["ok"], r
    by = {p["name"]: p for p in r["parts"]}
    assert len(by) == 2 and by["flans"]["adet"] == 2
    assert by["mil"]["kutu"] == pytest.approx([-5, -5, 0, 5, 5, 40], abs=0.01)
    assert {"cap": 10.0, "tur": "delik", "x": 0.0, "y": 0.0, "z": [0.0, 4.0]} in by["flans"]["silindirler"]
    t = FD.user_parts_text(d.parent)
    assert "mil.step" in t and "Ø10 delik" in t and "AYNEN" in t
    f = tmp_path / "m.py"
    f.write_text(HEAD + "montaj.ekle('mil', nf.hazir_parca('mil.step'))\n"
                 "montaj.ekle('flans', nf.hazir_parca('flans.step'))\n", encoding="utf-8")
    res = FD.run_code(CAD, W / "free_asm.py", f, tmp_path / "c", d)
    assert res["ok"] and not res["critical"], res


def test_ask_code_continues_truncated():
    calls = []

    def llm(msgs, n):
        calls.append(len(msgs))
        return "```python\nx = 1\ny = [1," if len(calls) == 1 else "```python\ny = [1, 2]\nz = 3\n```"
    code = FD.code_from(FD.ask_code(llm, "yaz", 100))
    assert calls == [1, 3] and "y = [1, 2]" in code and "z = 3" in code
    compile(code, "m", "exec")


def test_modular_repair_gets_api_and_last_good_parts(tmp_path, monkeypatch):
    """Düzeltme isteği kütüphaneyi, P'yi ve tekrar uyarısını taşır; çalışmayan alt montajın kodu saklanır."""
    prompts = []

    def llm(msgs, n):
        prompts.append(msgs[-1]["content"])
        if len(prompts) == 1:
            return json.dumps({"name": "U", "P": {"boy": 5}, "subs": [{"id": "A1", "name": "Taban"}]})
        return "```python\ndef alt_A1(montaj, P):\n    montaj.yok()\n```"
    monkeypatch.setattr(FD, "run_code", lambda *a, **k: {"ok": False, "error": "AttributeError: yok", "hint": "İPUCU"})
    MD.design(tmp_path, "ürün", llm, Path("x"), Path("y"), lambda s: None, use_research=False, rounds=2)
    assert "nf.boy_degistir" in prompts[2] and '"boy": 5' in prompts[2] and "İPUCU" in prompts[2]
    assert "Aynı hata önceki turda" not in prompts[2] and "Aynı hata önceki turda" in prompts[3]
    assert (tmp_path / "alt_montajlar" / "A1_hatali.txt").exists()


def test_leading_dot_and_inch():
    assert dp._clean_dim(".93") == "0.93" and dp._clean_dim("R.25") == "R0.25" and dp._clean_dim('0.75"') == "0.75"
    assert dp._clean_dim("060") == "Ø60" and dp._clean_dim("90.00°") == "90.00°"
    assert dp.to_mm("Ø0.75", "inch") == "Ø19.05" and dp.to_mm("90°", "inch") == "90°" and dp.to_mm("M8", "inch") == "M8"
    assert dp.to_mm("0.75") == "0.75"  # varsayılan mm
    T = lambda *w: [{"text": x} for x in w]  # noqa: E731
    assert dp.detect_units(T("UNITS:", "INCH")) == "inch"
    assert dp.detect_units(T("UNIT: MM", "PINCH ROLLER", "25")) == "mm"
    assert dp.detect_units(T('0.5"', '1.25"')) == "inch"
    assert dp.detect_units(T("MM [INCH]")) == "mm" and dp.detect_units(T("INCH [MM]")) == "inch"


def test_grounding_inch():
    pv = {"views": [{"label": "front", "box": [0, 0, 9, 9], "dims": [
        {"text": "19.05", "x": 1, "y": 1, "vertical": False}, {"text": "90°", "x": 5, "y": 5, "vertical": False}]}],
        "texts": ["10-32 THREAD"]}
    g = drawing_model.grounding(pv, variables={"a": 19.05}, inch=True)
    assert "resimde 0.75 inç" in g and "değişken a" in g and "10-32 THREAD" in g and "90° (yatay)" in g
    assert "inç" not in drawing_model.grounding(pv).lower()


def test_cone_sections():
    prof = drawing_csg.revolve_profile([{"d": 20, "z0": 0, "z1": 10}, {"d": 20, "d2": 10, "z0": 10, "z1": 30}], [])
    assert (10, 10) in prof and (5, 30) in prof
    for axis in "xyz":
        for z0, z1, d, d2 in ((10, 30, 20, 10), (30, 10, 10, 20)):  # ters yazılmış bölüm aynı koni
            spec, _, errs, _ = cad_ir.compile_blueprint(cad_ir.parse({"operations": [
                {"op": "RevolveBoss", "axis": axis, "sections": [{"d": 20, "z0": 0, "z1": 10},
                                                                 {"d": d, "d2": d2, "z0": z0, "z1": z1}]}]}))
            assert not errs
            out = drawing_csg.normalize(spec)[0]["features"][0]["outer"]
            cone = next(o for o in out if o.get("d2"))
            near = cone["d"] if abs(cone["z0"]) == 10 else cone["d2"]  # Ø20 silindire bitişik uç
            assert near == 20 and cone["z0"] < cone["z1"]


def test_pdf_pages(tmp_path, monkeypatch):
    from pypdf import PdfWriter
    from nadiroforge import paths, pdf_pages
    monkeypatch.setattr(paths, "OUTPUT_DIR", lambda: tmp_path)
    w = PdfWriter()
    w.add_blank_page(400, 200)
    w.add_blank_page(200, 400)
    f = tmp_path / "a.pdf"
    w.write(str(f))
    r = pdf_pages.add(f.read_bytes())
    assert r["pages"] == 2
    import io
    from PIL import Image
    assert Image.open(io.BytesIO(pdf_pages.render(r["id"], 2, 300))).size == (150, 300)
    with pytest.raises(ValueError):
        pdf_pages.render(r["id"], 3)
    with pytest.raises(FileNotFoundError):
        pdf_pages.render("../../x", 1)
    with pytest.raises(ValueError):
        pdf_pages.add(b"bozuk")


def test_title_block_numbers_are_not_dimensions():
    import cv2
    import numpy as np
    assert dp._clean_dim("001") is None and dp._clean_dim("0.5") == "0.5"
    img = np.full((1000, 1400, 3), 255, np.uint8)
    cv2.rectangle(img, (300, 300), (700, 600), (0, 0, 0), 3)

    def t(text, x, y):
        return {"text": text, "conf": 1.0, "box": [x, y, x + 12 * len(text), y + 20], "vertical": False, "angle": 0}
    views, _title = dp.find_views(img, [t("40", 480, 640), t("SHEET NUMBER:", 720, 400), t("05", 722, 430)])
    dims = [str(d["text"]) for v in views for d in v["dims"]]
    assert any("40" in d for d in dims) and not any("5" in d for d in dims), dims


def test_blueprint_bore_point_cone_and_3d_points():
    """Eksendeki delik RevolveCut, sivri uç d2=0, (x, y, z) yazılmış eskiz noktası."""
    bp = {"part_type": "uç", "operations": [
        {"op": "RevolveBoss", "axis": "y", "sections": [{"d": 20, "z0": 0, "z1": 30}, {"d": 20, "d2": 0, "z0": 30, "z1": 50}]},
        {"op": "RevolveCut", "axis": "y", "sections": [{"d": 8, "z0": 0, "z1": 15}]},
        {"op": "SketchExtrudeCut", "plane": "Top", "entities": [{"type": "circle", "center": [6, 0, 2], "radius": 1}], "depth_mm": 5}]}
    errs, _w, size = drawing_model.check(bp)
    assert not errs, errs
    assert sorted(size) == [20, 20, 50]
    op = cad_ir.parse(bp).operations[2]
    assert tuple(op.entities[0].center) == (6, 2)
    assert bp["operations"][2]["entities"][0]["center"] == [6, 0, 2]  # girdi değişmez


def test_bore_without_wall_is_reported_before_solidworks():
    """Canlı denemede SolidWorks "Döndürme başarısız" veriyordu: delik dış çapa eşit ya da kademede sıfır et."""
    def errs(outer, inner):
        return drawing_model.check({"part_type": "boru", "operations": [
            {"op": "RevolveBoss", "axis": "z", "sections": outer}, {"op": "RevolveCut", "axis": "z", "sections": inner}]})[0]
    step = [{"d": 21, "z0": 0, "z1": 30}, {"d": 19, "z0": 30, "z1": 60}]
    e = errs(step, [{"d": 19, "z0": 0, "z1": 60}])
    assert e and "30..60" in e[0]
    assert errs(step, [{"d": 19, "z0": 0, "z1": 30}])  # kademede köşe köşeye değiyor
    assert not errs(step, [{"d": 17, "z0": 0, "z1": 60}])


def test_cloud_overload_tries_next_model_then_waits(monkeypatch):
    from nadiroforge import cloud

    class Busy(Exception):
        status_code = 503
    calls, waits = [], []

    def one(model, *_a):
        calls.append(model)
        if len(calls) < 4:
            raise Busy("high demand")
        return "ok"
    monkeypatch.setattr(cloud, "chain", lambda tier: ["a", "b"])
    monkeypatch.setattr(cloud, "_BUSY", {})
    monkeypatch.setattr(cloud, "_chat_one", one)
    monkeypatch.setattr(cloud.time, "sleep", waits.append)
    assert cloud.chat("smart", []) == "ok"
    assert calls == ["a", "b", "a", "b"] and waits == [20]
    cloud._BUSY.pop("b")
    calls[:] = [0] * 4
    assert cloud.chat("smart", []) == "ok" and calls[4:] == ["b"]  # yoğun model bir süre sona alınır
    monkeypatch.setattr(cloud, "_chat_one", lambda *_a: (_ for _ in ()).throw(Busy("x")))
    with pytest.raises(Busy):
        cloud.chat("smart", [])


@needs_cad
def test_failed_cosmetic_fillet_is_skipped_with_warning(tmp_path):
    r = run(tmp_path, """
sekil = cq.Workplane("XY").circle(10).extrude(20).edges("|Z and >X and <X").fillet(3).faces(">Z").hole(5)
montaj.ekle("A1_a", sekil)
""")
    assert r["ok"], r
    assert any("fillet" in w for w in r["warnings"])


def test_bad_plane_is_a_schema_error_not_a_crash():
    errs = drawing_model.check({"part_type": "x", "operations": [
        {"op": "SketchExtrudeBoss", "plane": {"a": 1}, "entities": [], "depth_mm": 5}]})[0]
    assert errs and "unhashable" not in errs[0] and "plane" in errs[0]


def test_slow_cloud_model_is_cut_when_there_is_a_fallback(monkeypatch):
    from nadiroforge import cloud

    class APITimeoutError(Exception):
        pass
    seen = []

    def one(model, _m, _t, kw):
        seen.append((model, kw["_timeout"]))
        if model == "a":
            raise APITimeoutError("yavaş")
        return "ok"
    monkeypatch.setattr(cloud, "chain", lambda tier: ["a", "b"])
    monkeypatch.setattr(cloud, "_BUSY", {})
    monkeypatch.setattr(cloud, "_chat_one", one)
    assert cloud.chat("smart", []) == "ok" and seen == [("a", 120), ("b", 300)]


def _mini_pdf(text):
    c = f"BT /F1 24 Tf 72 700 Td ({text}) Tj ET".encode()
    objs = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
            b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
            b"<</Length %d>>stream\n" % len(c) + c + b"\nendstream", b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    out, off = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        off.append(len(out))
        out += b"%d 0 obj" % i + o + b"endobj\n"
    x = len(out)
    out += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in off)
    return out + b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % x


def test_pdf_text_layer_replaces_ocr():
    from nadiroforge import pdf_pages
    info = pdf_pages.add(_mini_pdf("0.935"))
    pid = info["id"] if isinstance(info, dict) else info[0]
    png = pdf_pages.render(pid, 1, 2000)
    img = dp._load(png)
    texts = dp.read_texts(img[0] if isinstance(img, tuple) else img)
    assert any(t["text"].strip() == "0.935" for t in texts), texts

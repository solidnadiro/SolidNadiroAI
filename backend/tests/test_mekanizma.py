"""Hazır mekanizmalar, büyük ürünün adımlara bölünmesi, kullanıcı STEP parçası, resim denetimi ve geometriden SolidWorks tarifi."""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


# isort: split
from nadiroforge import cad_ir
from nadiroforge.colony_builder import engine as E
from nadiroforge.colony_builder import mechanisms as M
from nadiroforge.colony_builder import staged_design as SD
from nadiroforge.colony_builder import sw_native as SN

try:
    HAS = E.cad_python().exists()
except Exception:  # noqa: BLE001
    HAS = False
needs_cad = pytest.mark.skipif(not HAS, reason="CadQuery ortamı yok")


def P(i, k, **e):
    x, y, z = k
    return {"id": i, "adet": 1, "gorev": i, "kutu": k, "kapi": {}, "malzeme": "", "renk": "govde", "uretim": "", "kademe": [],
            "hazir": f"nf.blok({-x / 2},{x / 2},{-y / 2},{y / 2},0,{z})", "eksen": "", "olcu": "", **e}


def K(i, tur, **o):
    return {**P(i, [1, 1, 1]), "mek": tur, "olcu_mek": o, "kutu": None, "hazir": ""}


def B(a, b, tip="vidali", **e):
    return {"a": a, "b": b, "tip": tip, **e}


ALTTAN = {"on": {"yer": [50, 0, 0], "yon": "-Z"}, "ar": {"yer": [-50, 0, 0], "yon": "-Z"}}
MEK = {
    "yatakli_mil": ([P("taban", [140, 80, 10]), K("ym", "yatakli_mil", mil=10, aralik=80, yuk="makara", yuk_cap=60, yuk_en=50)], [B("taban.ust", "ym.alt")]),
    "teker_aks": ([P("sasi", [160, 70, 8], kapi=ALTTAN), K("on", "teker_aks", mil=6, teker=40, teker_en=12), K("arka", "teker_aks", mil=6, teker=40, teker_en=12)],
                  [B("sasi.on", "on.alt"), B("sasi.ar", "arka.alt")]),
    "disli_cifti": ([P("taban", [160, 90, 10]), K("dc", "disli_cifti", modul=2, z1=15, z2=45)], [B("taban.ust", "dc.alt")]),
    "kayis_kasnak": ([P("taban", [200, 80, 10]), P("plaka", [200, 10, 120]), K("kk", "kayis_kasnak", eksen_arasi=100, kasnak1=20, kasnak2=50)],
                     [B("taban.ust", "plaka.alt", M=4, adet=2, aralik=[100, 0]), B("plaka.on", "kk.alt")]),
    "bant_konveyor": ([K("bk", "bant_konveyor", uzunluk=300, genislik=80, tambur=30)], []),
    "konveyor_tabanli": ([P("taban", [300, 180, 10]), K("bk", "bant_konveyor", uzunluk=300, genislik=80, tambur=30, yukseklik=150)], [B("taban.ust", "bk.alt")]),
    "mentese": ([P("sabit", [120, 80, 6]), P("kapak", [120, 80, 6]), K("mt", "mentese")], [B("sabit.ust", "mt.a"), B("kapak.ust", "mt.b")]),
    "lineer_eksen": ([P("taban", [300, 100, 12]), K("le", "lineer_eksen", ray=10, vida=8, araba_x=60, araba_y=90)], [B("taban.ust", "le.alt")]),
    "vidali_cene": ([P("taban", [160, 70, 15]), K("vc", "vidali_cene", mil=12)], [B("taban.ust", "vc.alt")]),
    "mafsal": ([P("taban", [80, 60, 10]), K("mf", "mafsal")], [B("taban.ust", "mf.alt")]),
    "motor_braketi": ([P("taban", [120, 120, 15]), K("mb", "motor_braketi", yukseklik=70), P("pervane", [100, 100, 15], eksen="yatay", hazir="nf.pervane(100,15,20,5,30)")],
                      [B("taban.ust", "mb.alt"), B("mb.mil_ucu", "pervane.alt", "gecme", cap=5, gir=12)]),
}
# bilerek bozulmuş: denetim susmamalı
BOZUK = {
    "alcak_motor": ([P("taban", [120, 120, 15]), K("mb", "motor_braketi", yukseklik=30), P("pervane", [100, 100, 15], eksen="", hazir="nf.pervane(100,15,20,5,30)")],
                    [B("taban.ust", "mb.alt"), B("mb.mil_ucu", "pervane.alt", "gecme", cap=5, gir=12)]),
    "ust_uste_akslar": ([P("sasi", [160, 70, 8], kapi={"on": {"yer": [10, 0, 0], "yon": "-Z"}, "ar": {"yer": [-10, 0, 0], "yon": "-Z"}}),
                         K("on", "teker_aks", mil=6, teker=40, teker_en=12), K("arka", "teker_aks", mil=6, teker=40, teker_en=12)],
                        [B("sasi.on", "on.alt"), B("sasi.ar", "arka.alt")]),
}


def kur(d: Path, ad: str, par: list, con: list) -> dict:
    st = M.ac(json.loads(json.dumps({"parcalar": par, "baglantilar": con})))
    d.mkdir(parents=True, exist_ok=True)
    (d / "m.py").write_text(SD.program(st, {}, ad), encoding="utf-8")
    p = subprocess.run([str(E.cad_python()), "-I", str(E.worker_script("free_asm.py")), str(d / "m.py"), str(d / "o")],
                       capture_output=True, text=True, encoding="utf-8")
    r = json.loads(next(x for x in p.stdout.splitlines() if x.startswith("@@JSON"))[6:])
    return {**r, "mek_sorun": st.get("mek_sorun") or []}


@pytest.fixture(scope="module")
def montajlar(tmp_path_factory):
    d = tmp_path_factory.mktemp("mek")
    with ThreadPoolExecutor(4) as ex:
        isler = {ad: ex.submit(kur, d / ad, ad, *v) for ad, v in {**MEK, **BOZUK}.items()}
        return {ad: f.result() for ad, f in isler.items()}


@needs_cad
@pytest.mark.parametrize("ad", list(MEK))
def test_mechanism_is_clean(montajlar, ad):
    r = montajlar[ad]
    assert r["ok"] and not r["critical"] and not r["mek_sorun"], r.get("critical") or r


@needs_cad
@pytest.mark.parametrize("ad", list(BOZUK))
def test_faulty_mechanism_use_is_reported(montajlar, ad):
    assert montajlar[ad]["critical"]


def test_every_mechanism_is_in_the_test_list():
    assert set(MEK) - {"konveyor_tabanli"} == set(M.KATALOG)


@needs_cad
def test_recipe_comes_from_geometry_and_matches(montajlar):
    par = [p for ad in ("teker_aks", "motor_braketi", "lineer_eksen") for p in sorted((Path(montajlar[ad]["assembly_step"]).parent / "parcalar").glob("*.st*p"))]
    par = [p for p in par if not p.name.startswith("VIDA")]
    grup = [par[i::4] for i in range(4)]
    with ThreadPoolExecutor(4) as ex:
        rs = list(ex.map(lambda g: SN._run(E.cad_python(), E.worker_script("tarif.py"), [str(x) for x in g]), grup))
    t = {Path(p["file"]).stem: p for r in rs for p in r["parts"]}
    olan = {k for k, v in t.items() if v["blueprint"]}
    assert {"sasi", "on_aks", "on_yatak", "mb_ayak", "le_uc_blok", "le_araba"} <= olan
    assert "pervane" not in olan  # eğik kanat eskizle kurulamaz: içe aktarılır
    for k in olan:
        assert t[k]["fark"] <= 0.015 and not cad_ir.compile_blueprint(cad_ir.parse(t[k]["blueprint"]))[2], k


def test_template_repairs_what_small_models_write():
    def tpl(*ps, bag=()):
        return {"parcalar": [dict(zip(("id", "mek", "gorev"), p)) for p in ps], "baglantilar": [{"a": a, "b": b, "tip": "vidali"} for a, b in bag]}
    t = tpl(("taban_plakasi", "", "tüm redüktör mekanizmasını taşır"), ("yan_plakalar", "disli_cifti", ""), ("dişli_grubu", "disli_cifti", ""), ("yatay_miller", "yatakli_mil", ""),
            bag=[("yan_plakalar", "taban_plakasi"), ("dişli_grubu", "yan_plakalar"), ("yatay_miller", "yan_plakalar")])
    M.tani(t)
    assert len(t["parcalar"]) == 2 and len(t["baglantilar"]) == 1 and not M.tur(t["parcalar"][0].get("mek"))
    t = tpl(("sasi", "", ""), ("on_aks", "teker_aks", ""), ("arka_aks", "teker_aks", ""))
    M.tani(t)
    assert len(t["parcalar"]) == 3  # iki aks bilerek iki tane
    st = SD.structure_from('{"parcalar": [{"id": "taban", "olcu": "kutu": [300, 200, 20]}, {"id": "dg", "mek": "disli_cifti", "olcu": {"modul": 2}}],'
                           ' "baglantilar": [{"a": "dg", "b": "taban", "tip": "vidali"}]}')
    assert st["parcalar"][0]["kutu"] == [300, 200, 20] and (st["baglantilar"][0]["a"], st["baglantilar"][0]["b"]) == ("dg.alt", "taban.ust")
    st = {"parcalar": [P("taban", [300, 200, 20]), P("dg_mil", [10, 10, 100])], "baglantilar": [B("dg_mil.alt", "taban.ust")]}
    SD.mek_tamamla(st, [{"id": "dg", "mek": "disli_cifti", "olcu": "modül 2, z1: 15"}], [{"a": "dg", "b": "taban"}])
    assert [p["id"] for p in st["parcalar"]] == ["taban", "dg"] and st["parcalar"][1]["olcu_mek"] == {"modul": 2, "z1": 15}
    assert st["baglantilar"] == [B("taban.ust", "dg.alt")]


def test_large_product_is_split_along_its_connections():
    ids = ["taban", *(f"p{i}" for i in range(1, 11))]
    t = {"parcalar": [{"id": i} for i in ids], "baglantilar": [{"a": f"{b}.alt", "b": f"{a}.ust"} for a, b in zip(ids, ids[1:])]}
    g = SD.gruplar(t)
    assert g[0][0] == "taban" and sum(g, []) == ids and max(map(len, g)) <= 4
    assert SD.gruplar({"parcalar": t["parcalar"][:5], "baglantilar": []}) == [ids[:5]]


@needs_cad
def test_large_product_and_own_step_part_are_built_step_by_step(tmp_path):
    cots = tmp_path / "cots_step"
    cots.mkdir()
    subprocess.run([str(E.cad_python()), "-I", "-c", "import cadquery as cq, sys; cq.exporters.export("
                    "cq.Workplane().box(30, 30, 20).translate((100, 5, 40)).faces('>Z').workplane().hole(8), sys.argv[1])", str(cots / "benim.step")], check=True)
    (cots / "parcalar.json").write_text(json.dumps([{"file": "benim.step", "adet": 1, "kutu": [85, -10, 30, 115, 20, 50], "hacim": 16995}]), encoding="utf-8")
    onceki = (cots / "benim.step").read_bytes()
    kutu = {"taban": [200, 200, 10], **{f"d{i}": [30, 30, 10] for i in range(1, 7)}}
    adimlar = []

    def llm(msgs, _n):
        t = msgs[0]["content"]
        if isinstance(t, list):
            return '{"duzelt": []}'
        assert len(t) < 14000
        bag = [("d1", "taban"), ("benim", "taban"), *((f"d{i}", f"d{i - 1}") for i in range(2, 7))]
        if "araştırma ajanısın" in t:
            return json.dumps({"parcalar": [{"id": i} for i in (*kutu, "benim")], "baglantilar": [{"a": a, "b": b, "tip": "vidali"} for a, b in bag]})
        if "kurucu ajansın" in t:
            yeni = t.split("YALNIZ şu parçaları", 1)[1].split(": ", 1)[1].split("\n")[0].split(", ")
            adimlar.append(yeni)
            yer = {"d1": {"a": "taban.sol_yer"}, "benim": {"a": "taban.sag_yer"}}
            par = [{"id": i, "kutu": kutu[i], **({"kapi": {"sol_yer": {"yer": [-50, 0, 10], "yon": "+Z"}, "sag_yer": {"yer": [50, 0, 10], "yon": "+Z"}}} if i == "taban" else {})}
                   if i in kutu else {"id": i, "dosya": "benim.step"} for i in yeni]
            return json.dumps({"parcalar": par, "baglantilar": [
                {"a": yer.get(a, {"a": f"{b}.ust"})["a"], "b": f"{a}.alt", "tip": "oturma"} for a, b in bag if a in yeni]})
        x, y, z = kutu[t.split("# Parça: ")[1].split("\n")[0]]
        return f"```python\ndef parca():\n    return nf.blok({x}, {y}, {z})\n```"
    r = SD.design(tmp_path, "deneme", llm, E.cad_python(), E.worker_script("free_asm.py"), lambda s: None, use_research=False)
    meta = r["tree"]["project_meta"]
    assert meta["status"] == "completed", r["result"].get("critical")
    assert len(adimlar) >= 2 and len({p["ad"] for p in meta["parts_list"]}) == 8
    benim = next(p for p in r["result"]["parts"] if p["ad"] == "benim")
    assert benim["konumlar"][0][:3] == [50, 0, 10] and (cots / "benim.step").read_bytes() == onceki


def test_native_parts_try_geometry_first_and_ask_no_model_for_it(tmp_path, monkeypatch):
    step = tmp_path / "a.step"
    step.write_text("x", encoding="utf-8")
    bp = {"part_type": "p", "bounding_box_mm": {"x": 10, "y": 10, "z": 5}, "operations": [
        {"op": "SketchExtrudeBoss", "plane": "Front", "depth_mm": 5, "entities": [{"type": "rect", "corner1": [0, 0], "corner2": [10, 10]}]}]}
    tree = {"project_meta": {"slug": "t"}, "nodes": [{"id": "1", "name": "plaka", "is_unique": True, "artifacts": {"step_path": str(step)}},
                                                      {"id": "2", "name": "VIDA_M3x10", "is_unique": True, "artifacts": {"step_path": str(step)}}]}
    monkeypatch.setattr(SN.T, "load", lambda p: tree)
    monkeypatch.setattr(SN.T, "is_leaf", lambda n: True)
    kurulan = []
    monkeypatch.setattr(SN, "_build_one", lambda b, n, blue, *a: kurulan.append((n["name"], blue, a[4])) or True)
    monkeypatch.setattr(SN, "_run", lambda py, w, a: {"ok": True, "parts": [{"file": str(step), "blueprint": bp}] if w.name == "tarif.py" else [
        {"file": str(step), "min": [0, 0, 0], "max": [10, 10, 5], "volume": 500, "faces": 6, "face_types": {"PLANE": 6}}]})
    r = SN.native_parts(None, tmp_path / "project_tree.json", lambda *a: "{}", lambda s: None, Path("py"), tmp_path / "step_info.py")
    assert r["native"] == ["plaka"] and kurulan == [("plaka", bp, None)]


def test_mechanism_lands_on_the_wide_face_whatever_port_is_written():
    """Küçük modelin yazdığı biçimler: yatık ölçülü dik plaka, olmayan kapı, tabana saplanan mil, menteşenin önünde kulp."""
    def ac(par, con):
        return M.ac(SD.settle(json.loads(json.dumps({"parcalar": par, "baglantilar": con}))))
    for kapi in ("sag", "ust", "motor_yeri"):
        st = ac([P("taban", [300, 300, 10]), P("dik_plaka", [200, 120, 10]), K("kk", "kayis_kasnak", eksen_arasi=100)],
                [B("taban.ust", "dik_plaka.alt"), B(f"dik_plaka.{kapi}", "kk.alt"), B("kk.mil_ucu", "taban.ust", "gecme", cap=8, gir=10)])
        plaka = st["parcalar"][1]
        assert plaka["kutu"] == [200, 10, 120] and not st["mek_sorun"]
        assert {q["yon"] for q in plaka["kapi"].values()} == {"+Y"} or {q["yon"] for q in plaka["kapi"].values()} == {"-Y"}
        assert not any("taban" in c["a"] + c["b"] and c["tip"] == "gecme" for c in st["baglantilar"])
    st = ac([P("sabit", [120, 80, 6]), P("kapak", [120, 80, 6]), K("mt", "mentese", boy=40), P("kulp", [20, 20, 10])],
            [B("sabit.ust", "mt.a"), B("kapak.ust", "mt.b"), B("kapak.on", "kulp.alt", M=3, adet=2)])
    assert st["parcalar"][1]["kapi"]["karsi"]["yer"][1] > 15 and any(c["a"] == "kapak.karsi" for c in st["baglantilar"])


@needs_cad
@pytest.mark.parametrize("adet, aralik", [(4, [100, 100]), (3, [0, 0])])
def test_narrow_foot_gets_two_screws_in_a_row(tmp_path, adet, aralik):
    st = {"parcalar": [P("taban", [200, 100, 15]), P("duvar", [200, 10, 120])], "baglantilar": [B("taban.ust", "duvar.alt", M=4, adet=adet, aralik=aralik)]}
    r = kur(tmp_path, "t", st["parcalar"], st["baglantilar"])
    assert not r["critical"] and r["instances"] == 4


def test_requested_machine_itself_becomes_one_mechanism():
    t = {"parcalar": [{"id": i, "mek": m} for i, m in (("taban", ""), ("ayaklar", ""), ("yan_plakalar", ""), ("uzun_mil", "yatakli_mil"), ("bant", ""), ("motor_grubu", "motor_braketi"),
                                                       ("kumanda_kutusu", ""))],
         "baglantilar": [{"a": "ayaklar", "b": "taban"}, {"a": "bant", "b": "uzun_mil"}, {"a": "motor_grubu", "b": "yan_plakalar"}, {"a": "kumanda_kutusu", "b": "yan_plakalar"}]}
    M.tani(t, "Küçük masaüstü bant konveyör, yanında kumanda kutusu")
    assert [p["id"] for p in t["parcalar"]] == ["taban", "bant_konveyor", "kumanda_kutusu"]
    assert {(c["a"], c["b"]) for c in t["baglantilar"]} == {("bant_konveyor", "taban"), ("kumanda_kutusu", "bant_konveyor")}


def test_unspecified_base_grows_under_the_mechanism_but_given_size_stays():
    for olcu, beklenen in (("", True), ("300x80x10 mm", False)):
        st = M.ac({"parcalar": [P("taban", [300, 80, 10], hazir="", olcu=olcu), K("bk", "bant_konveyor", uzunluk=300, genislik=80)], "baglantilar": [B("taban.ust", "bk.alt")]})
        assert (st["parcalar"][0]["kutu"][1] > 120) is beklenen and st["parcalar"][0]["kutu"][0] == 300


def test_ready_call_in_wrong_field_and_upside_down_port_are_understood():
    st = SD.structure_from(json.dumps({"parcalar": [
        {"id": "taban", "kutu": [120, 120, 15], "kapi": {"ust": {"yer": [0, 0, 15], "yon": "-Z"}}},
        {"id": "pervane", "uretim": "nf.pervane(cap=100, boy=15, gobek=20, n=5, aci=30)", "kademe": [[100, 15], [20, 15]]}],
        "baglantilar": [{"a": "taban.ust", "b": "pervane.alt", "tip": "vidali"}]}))
    t, p = (SD.normalize(q) for q in st["parcalar"])
    assert not t["kapi"] and p["hazir"].startswith("nf.pervane(") and p["kutu"] == [100, 100, 15] and not p["kademe"]


def test_thin_end_of_a_stepped_knob_goes_into_the_hole():
    def uc(kapi, cap):
        dugme = P("dugme", [16, 16, 30], kademe=[[16, 10], [4, 20]])
        return SD.settle({"parcalar": [P("kapak", [100, 70, 4]), dugme], "baglantilar": [B(f"dugme.{kapi}", "kapak.ust", "gecme", cap=cap, gir=10)]})["baglantilar"][0]["a"]
    assert uc("alt", 4) == uc("ust", 4) == "dugme.ust" and uc("alt", 16) == "dugme.alt"


@needs_cad
def test_hinge_written_on_the_thin_edge_sits_on_the_wide_face(tmp_path):
    par = [P("sabit", [120, 80, 6]), P("kapak", [120, 80, 6]), K("mt", "mentese", en=40, boy=40, pim=6), P("kulp", [20, 10, 15])]
    con = [B("sabit.sag", "mt.a"), B("kapak.sag", "mt.b"), B("sabit.on", "kapak.on", tip="oturma"), B("kapak.ust", "kulp.alt", M=4, adet=2, aralik=[10, 10])]
    st = M.ac(json.loads(json.dumps({"parcalar": par, "baglantilar": con})))
    assert not any({c["a"].split(".")[0], c["b"].split(".")[0]} == {"sabit", "kapak"} for c in st["baglantilar"])
    k = st["parcalar"][0]["kapi"]["mt_a1"]
    assert k["yon"] == "+Z" and abs(k["yer"][0]) > 30 and k["yer"][1] == 0
    assert not kur(tmp_path, "t", par, con)["critical"]

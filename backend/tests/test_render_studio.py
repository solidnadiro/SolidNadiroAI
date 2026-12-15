"""Render stüdyosu: SolidWorks ve Blender olmadan test edilebilen parçalar."""
import json
import py_compile
from pathlib import Path

from nadiroforge.render_studio import blender, export, studio


def test_colors_and_looks():
    assert export.bgr_to_rgb(0x0000FF) == [1.0, 0.0, 0.0]  # SolidWorks BGR: düşük bayt kırmızı
    lk = export.look_from_dspbr("polished steel.p2m", {"Albedo": 12370374, "Metallic": 1.0, "Roughness": 0.1})
    assert lk["metallic"] == 1.0 and lk["roughness"] == 0.1 and lk["color"][0] > 0.7
    leg = export.look_from_legacy("p", [1, 0, 0, 1, 1, 0.5, 0.4, 0.0, 0.0])
    assert leg["color"] == [1.0, 0.0, 0.0] and 0.05 <= leg["roughness"] <= 1
    assert export.look_key(lk) != export.look_key(leg) and " " not in export.look_key(lk)


def test_axes_and_screen_camera():
    assert export.to_blender((1, 2, 3)) == (1, -3, 2)  # Y yukarı -> Z yukarı
    # SolidWorks izometrik benzeri yön: sütunlar sağ, yukarı, izleyiciye doğru
    arr = [0.884, -0.240, 0.400, 0.0, 0.857, 0.515, -0.467, -0.456, 0.758, 0, 0, 0, 1, 0, 0, 0]
    cam = export.camera_from_orientation(arr)
    assert cam["toward"] == list(export.to_blender((0.400, 0.515, 0.758)))
    assert cam["up"] == list(export.to_blender((-0.240, 0.857, -0.456)))


def test_write_obj(tmp_path):
    groups = [{"material": "m1", "tris": [((0, 0, 0), (1, 0, 0), (0, 1, 0))], "norms": [((0, 0, 1),) * 3]},
              {"material": "m2", "tris": [((0, 0, 2), (1, 0, 2), (0, 1, 2))], "norms": None}]
    info = export.write_obj(tmp_path / "m.obj", groups)
    txt = (tmp_path / "m.obj").read_text(encoding="utf-8")
    assert info["triangles"] == 2 and info["bbox_max"][2] == 2
    assert "usemtl m1" in txt and "f 1//1 2//2 3//3" in txt and "f 4 5 6" in txt


def test_make_job_defaults_and_options():
    exp = {"obj": "x.obj", "looks": {}, "sw_camera": {"toward": [0, -1, 0], "up": [0, 0, 1]}}
    job = studio.make_job({}, exp, Path("o.png"))
    assert job["camera"]["toward"] == [0, -1, 0]  # varsayılan: ekrandaki açı
    assert job["env"] == "studio" and not job["transparent"] and job["materials"] == {}
    assert (job["width"], job["height"]) == (1920, 1440)
    job = studio.make_job({"angle": "front", "lens": "ortho", "env": "showroom", "quality": "fast",
                           "aspect": "16:9", "transparent": True}, exp, Path("o.png"))
    assert job["camera"]["ortho"] and job["camera"]["toward"] == list(export.to_blender((0, 0, 1)))
    assert job["transparent"] and (job["width"], job["height"]) == (1280, 720)
    tall = studio.make_job({"aspect": "3:4"}, exp, Path("o.png"))
    assert tall["height"] > tall["width"]


def test_options_are_complete():
    o = studio.options()
    assert set(o["defaults"]) >= {"angle", "lens", "env", "quality", "aspect"}
    for k, a in o["angles"].items():
        assert a["title"] and a["desc"]
        assert k == "screen" or len(a["dir"]) == 3
    assert {v["mm"] for v in o["lenses"].values()} == {0, 24, 35, 50, 85}


def test_scene_script_compiles():
    py_compile.compile(str(Path(studio.__file__).with_name("scene_blender.py")), doraise=True)


def test_blender_status_shape(monkeypatch, tmp_path):
    monkeypatch.setattr(blender, "find", lambda: None)
    st = blender.status()
    assert st["installed"] is False and st["download_mb"] > 100 and st["download_version"]


def test_render_without_blender_fails_cleanly(monkeypatch):
    monkeypatch.setattr(blender, "find", lambda: None)
    try:
        studio.render(None, {})
    except RuntimeError as e:
        assert "indir" in str(e)
    else:
        raise AssertionError("hata bekleniyordu")


def test_materials_auto_and_overrides():
    from nadiroforge.render_studio import materials
    red = {"name": "color", "color": [0.8, 0.1, 0.1], "subtype": "basic"}
    assert materials.auto_preset(red)[0] == "paint_gloss"
    assert materials.auto_preset({"source": "default"}, "AISI 304")[0] == "steel_brushed"
    assert materials.auto_preset({"source": "default"}, "")[0] == materials.DEFAULT
    exp = {"looks": {"m0": red, "m1": {"source": "default"}}, "groups": {"m0": "A-1", "m1": "B-1"},
           "owners": [{"id": "A-1", "file": "C:/x/A.SLDPRT", "material": ""},
                      {"id": "B-1", "file": "C:/x/B.SLDPRT", "material": "1060 Alaşımı"}]}
    mats, owners = studio.materials_for(exp, None)
    assert mats["m0"] == {"preset": "paint_gloss", "color": [0.8, 0.1, 0.1]} and len(owners) == 2
    assert mats["m1"]["preset"] == "aluminum_blasted"
    mats, _ = studio.materials_for(exp, {"A-1": {"preset": "powder", "color": "#0000ff"},
                                         "file:c:/x/b.sldprt": {"preset": "steel_polished", "color": "#ff0000"}})
    assert mats["m0"] == {"preset": "powder", "color": [0.0, 0.0, 1.0]}
    assert mats["m1"]["preset"] == "steel_polished" and mats["m1"]["color"] != [1.0, 0.0, 0.0]  # metal renk almaz
    cat = materials.catalog()
    assert len(cat["presets"]) >= 20 and all(p["group"] in cat["groups"] for p in cat["presets"].values())


def test_map_fine_assigns_nearest_group():
    import numpy as np
    a = [[[0, 0, 0], [1, 0, 0], [0, 1, 0]]]
    b = [[[0, 0, 5], [1, 0, 5], [0, 1, 5]]]
    fine = np.array(a + b + [[[0, 0, 50], [1, 0, 50], [0, 1, 50]]], dtype=float)
    out, lost = export.map_fine(fine, [{"tris": a}, {"tris": b}], 6.0)
    assert [len(x) for x in out] == [1, 1] and abs(lost - 1 / 3) < 1e-9


def test_render_api(monkeypatch):
    from fastapi.testclient import TestClient

    from nadiroforge import server
    c = TestClient(server.app)
    r = c.get("/api/render/options").json()
    assert "angles" in r and "blender" in r and "presets" in r["materials"]
    calls = {}
    monkeypatch.setattr(studio, "render", lambda bridge, opts, p=None, free_vram=None: calls.update(opts=opts) or {"ok": True})
    j = c.post("/api/render", json={"angle": "iso", "junk": 1, "materials": {"A": {"preset": "brass"}}}).json()
    assert j["ok"] and j["job"]["source"] == "render"
    import time
    for _ in range(50):
        if calls:
            break
        time.sleep(0.02)
    assert calls["opts"]["angle"] == "iso" and "junk" not in calls["opts"] and calls["opts"]["materials"]["A"]
    assert json.dumps(c.get("/api/render/gallery").json())


def test_screen_frame_from_projection():
    # Ön görünüş: sağ = +X, yukarı = +Y, 1 m = 1000 piksel, ekran y'si aşağı, pencere 800x600
    def scr(p, pan=(400, 300)):
        return [pan[0] + 1000 * p[0], pan[1] - 1000 * p[1]]
    fr = export.frame_from_samples(scr((0, 0, 0)), scr((1, 0, 0)), scr((0, 1, 0)), scr((0, 0, 1)), 800, 600, (0, 1, 0))
    assert fr["right"] == [1, 0, 0] and fr["up"] == [0, 1, 0]
    assert abs(fr["width"] - 0.8) < 1e-9 and abs(fr["height"] - 0.6) < 1e-9 and max(map(abs, fr["center"])) < 1e-9
    # Yakınlaştırılmış ve sağ üste kaydırılmış: görünür alan küçülür, merkez kayar
    def zoom(p):
        return [100 + 4000 * p[0], 700 - 4000 * p[1]]
    fz = export.frame_from_samples(zoom((0, 0, 0)), zoom((1, 0, 0)), zoom((0, 1, 0)), zoom((0, 0, 1)), 800, 600, (0, 1, 0))
    assert abs(fz["width"] - 0.2) < 1e-9 and abs(fz["center"][0] - 0.075) < 1e-9 and abs(fz["center"][1] - 0.1) < 1e-9
    # tutarsız ölçek -> None (otomatik sığdırmaya dönülür)
    assert export.frame_from_samples([0, 0], [10, 0], [0, 20], [0, 0], 800, 600, (0, 1, 0)) is None
    exp = {"obj": "x.obj", "looks": {}, "sw_camera": {"toward": [0, -1, 0], "up": [0, 0, 1], "frame": {"center": [0, 0, 0]}}}
    assert "frame" in studio.make_job({}, exp, Path("o.png"))["camera"]
    assert "frame" not in studio.make_job({"angle": "front"}, exp, Path("o.png"))["camera"]


def test_render_multiple_angles_in_one_job(monkeypatch, tmp_path):
    from nadiroforge import paths
    monkeypatch.setattr(paths, "OUTPUT_DIR", lambda: tmp_path)
    monkeypatch.setattr(blender, "find", lambda: Path("blender.exe"))
    monkeypatch.setattr(export, "export_active", lambda b, w: {
        "obj": "m.obj", "looks": {}, "title": "Braket.SLDPRT", "triangles": 12,
        "sw_camera": {"toward": [0, -1, 0], "up": [0, 0, 1]}})
    seen = []

    def fake_run(exe, jf, say):
        job = json.loads(Path(jf).read_text(encoding="utf-8"))
        seen.append((job["camera"]["toward"], Path(job["out"]).name))
        say(0.5, "Render: 8/16")
        return {"device": "OPTIX", "seconds": 2.0}
    monkeypatch.setattr(studio, "run_blender", fake_run)
    steps = []
    r = studio.render(None, {"angles": ["front", "iso", "front", "bogus"], "quality": "fast"},
                      lambda f, t: steps.append((f, t)))
    assert len(r["paths"]) == 2 and r["seconds"] == 4.0 and r["path"] == r["paths"][0]
    assert seen[0][1].endswith("_front.png") and seen[1][1].endswith("_iso.png") and seen[0][0] != seen[1][0]
    assert all(a <= b for (a, _), (b, _) in zip(steps, steps[1:])) and "(2/2" in steps[-2][1]


def test_texture_override_passes_to_job():
    from nadiroforge.render_studio import materials
    assert "knurl" in materials.catalog()["textures"]
    r = materials.resolve({"preset": "steel_machined"}, {"texture": "knurl", "tex_scale": "2"})
    assert r["texture"] == "knurl" and r["tex_scale"] == 2.0
    assert "texture" not in materials.resolve({"preset": "steel_machined"}, {"texture": "none"})
    assert "texture" not in materials.resolve({"preset": "steel_machined"}, {"texture": "image"})  # resim seçilmeden yok
    r = materials.resolve({"preset": "plastic_matte"}, {"texture": "image", "image": "C:/x.jpg", "tex_scale": 999})
    assert r["image"] == "C:/x.jpg" and r["tex_scale"] == 20.0

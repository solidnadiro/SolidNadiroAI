"""STEP'ten parametrik model: parça türü tanıma ve kurulum planı (SolidWorks gerekmez, yapay yüz dökümleriyle)."""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nadiroforge import drawing_csg, step_rebuild as sr  # noqa: E402


def _plane(n, p, area=100.0, loops=None):
    return {"type": "plane", "n": n, "p": p, "area": area, "loops": loops or []}


def _rect_loop(x, y0, y1, z0, z1):
    pts = [[x, y0, z0], [x, y1, z0], [x, y1, z1], [x, y0, z1]]
    return [{"t": "line", "a": a, "b": b} for a, b in zip(pts, pts[1:] + pts[:1])]


def square_tube(w=30.0, t=2.6, L=500.0):
    """Keskin köşeli kare kutu profil, x ekseni boyunca (SolidWorks model koordinatı)."""
    h = w / 2
    faces = []
    for x in (0.0, L):
        faces.append(_plane([-1 if x == 0 else 1, 0, 0], [x, 0, 0], loops=[_rect_loop(x, -h, h, -h, h),
                                                                          _rect_loop(x, -h + t, h - t, -h + t, h - t)]))
    for k in (h, h - t):
        for n in ([0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]):
            faces.append(_plane(n, [0, n[1] * k, n[2] * k]))
    return {"volume": (w * w - (w - 2 * t) ** 2) * L, "bbox": [0, -h, -h, L, h, h], "faces": faces}


def test_square_tube_is_profile_with_weldment_size():
    p = sr.plan(square_tube())
    assert p["kind"] == "profile"
    assert p["weldment"] == {"profile": "square tube", "size": "30 x 30 x 2.6"}
    assert p["length"] == pytest.approx(500)
    spec, _ = drawing_csg.normalize(p["spec"])
    assert sorted(spec["bbox"]) == pytest.approx([30, 30, 500], abs=0.01)
    assert p["section"]["wall"] == pytest.approx(2.6, rel=0.02)


def test_stepped_shaft_is_turned():
    def cyl(r, z0, z1, outer=True):
        return {"type": "cyl", "axis": [0, 1, 0], "c": [0, 0, 0], "r": r, "outer": outer, "area": 2 * math.pi * r * (z1 - z0),
                "pts": [[0, z0, 0], [0, z1, 0]]}
    faces = [cyl(20, 0, 30), cyl(12.5, 30, 80), cyl(5, 0, 80, outer=False),
             _plane([0, -1, 0], [0, 0, 0]), _plane([0, 1, 0], [0, 30, 0]), _plane([0, 1, 0], [0, 80, 0]),
             {"type": "cone", "area": 10.0}]
    p = sr.plan({"volume": 1, "bbox": [-20, 0, -20, 20, 80, 20], "faces": faces})
    assert p["kind"] == "turned"
    f = p["spec"]["features"][0]
    assert f["outer"] == [{"d": 40, "z0": 0, "z1": 30}, {"d": 25, "z0": 30, "z1": 80}]
    assert f["inner"] == [{"d": 10, "z0": 0, "z1": 80}]


def test_plate_with_hole():
    loops = [_rect_loop(0, 0, 100, 0, 50), [{"t": "circle", "c": [0, 50, 25], "r": 5}]]
    top = {"type": "plane", "n": [-1, 0, 0], "p": [0, 0, 0], "area": 4900, "loops": loops}
    bot = dict(top, n=[1, 0, 0], p=[5, 0, 0], loops=[])
    sides = [_plane(n, p) for n, p in (([0, -1, 0], [0, 0, 0]), ([0, 1, 0], [0, 100, 0]),
                                         ([0, 0, -1], [0, 0, 0]), ([0, 0, 1], [0, 0, 50]))]
    hole = {"type": "cyl", "axis": [1, 0, 0], "c": [0, 50, 25], "r": 5, "outer": False, "area": 157, "pts": []}
    p = sr.plan({"volume": 1, "bbox": [0, 0, 0, 5, 100, 50], "faces": [top, bot, hole] + sides})
    assert p["kind"] == "plate" and p["thickness"] == pytest.approx(5)
    assert any("d" in lp and lp["d"] == pytest.approx(10) for lp in p["spec"]["features"][0]["loops"])


def test_bent_sheet_and_complex():
    # 2 mm sac, iç yarıçap 3 ile 90° büküm (L kesit), z boyunca 100 mm
    t, ri = 2.0, 3.0
    ro = ri + t
    c = [ro, ro, 0.0]
    m_in = [c[0] - ri * math.cos(math.pi / 4), c[1] - ri * math.sin(math.pi / 4), 0.0]
    m_out = [c[0] - ro * math.cos(math.pi / 4), c[1] - ro * math.sin(math.pi / 4), 0.0]
    segs = [{"t": "line", "a": [0, 40, 0], "b": [0, ro, 0]},
            {"t": "arc", "c": c, "a": [0, ro, 0], "m": m_out, "b": [ro, 0, 0], "r": ro},
            {"t": "line", "a": [ro, 0, 0], "b": [40, 0, 0]},
            {"t": "line", "a": [40, 0, 0], "b": [40, t, 0]},
            {"t": "line", "a": [40, t, 0], "b": [ro, t, 0]},
            {"t": "arc", "c": c, "a": [ro, t, 0], "m": m_in, "b": [t, ro, 0], "r": ri},
            {"t": "line", "a": [t, ro, 0], "b": [t, 40, 0]},
            {"t": "line", "a": [t, 40, 0], "b": [0, 40, 0]}]
    cap0 = {"type": "plane", "n": [0, 0, -1], "p": [0, 0, 0], "area": 150, "loops": [segs]}
    cap1 = dict(cap0, n=[0, 0, 1], p=[0, 0, 100], loops=[])
    sides = [_plane([-1, 0, 0], [0, 0, 0]), _plane([1, 0, 0], [t, 0, 0]), _plane([0, -1, 0], [0, 0, 0]),
             _plane([0, 1, 0], [0, t, 0]), _plane([1, 0, 0], [40, 0, 0]), _plane([0, 1, 0], [0, 40, 0]),
             {"type": "cyl", "axis": [0, 0, 1], "c": c, "r": ro, "outer": True, "area": 30, "pts": []},
             {"type": "cyl", "axis": [0, 0, 1], "c": c, "r": ri, "outer": False, "area": 20, "pts": []}]
    p = sr.plan({"volume": 1, "bbox": [0, 0, 0, 40, 40, 100], "faces": [cap0, cap1] + sides})
    assert p["kind"] == "sheet" and p["thickness"] == pytest.approx(2, rel=0.08)
    # eğik bir düzlem eklenirse sabit kesit kalmaz -> yüz tanıma yolu
    q = sr.plan({"volume": 1, "faces": [cap0, cap1, _plane([0.6, 0, 0.8], [0, 0, 50])] + sides})
    assert q["kind"] == "complex"


def test_report_and_note_preference():
    from nadiroforge.server import step_prefer
    assert step_prefer("bunu sac olarak kur") == "sheet"
    assert step_prefer("kaynaklı profil") == "profile"
    assert step_prefer("") == "auto"
    t = sr.report({"ok": True, "kind": "profile", "why": "sabit kesit", "method": "Kaynaklı yapı",
                   "volume_original_mm3": 75000.0, "volume_new_mm3": 75010.0, "volume_diff_pct": 0.013, "notes": []})
    assert "profil" in t and "tutuyor" in t and "75.00 cm³" in t


def test_mitred_tube_end_is_cut():
    d = square_tube(L=500.0)
    end = next(f for f in d["faces"] if f["n"] == [1, 0, 0])
    # x=500 ucu 45° gönye (z ekseni etrafında): y=-15'te x=500, y=+15'te x=470
    pts = [[500, -15, -15], [470, 15, -15], [470, 15, 15], [500, -15, 15]]
    inner = [[497.4, -12.4, -12.4], [472.6, 12.4, -12.4], [472.6, 12.4, 12.4], [497.4, -12.4, 12.4]]
    lp = lambda P: [{"t": "line", "a": a, "b": b} for a, b in zip(P, P[1:] + P[:1])]  # noqa: E731
    n = [0.7071068, 0.7071068, 0]
    end.update(n=n, p=[485, 0, 0], loops=[lp(pts), lp(inner)])
    p = sr.plan(d)
    assert p["kind"] == "profile" and p["end_cuts"] == 1 and p["weldment"] is None
    cut = p["spec"]["features"][1]
    assert cut["mode"] == "cut" and cut["axis"] in ("x", "y")


def _sw(spec_pt):
    x, y, z = spec_pt
    return (x, z, -y)  # build_part: spec (x, y, z) -> SolidWorks (x, z, -y)


def _q(place, s):
    M = place["M"]
    return [sum(M[k][i] * s[k] for k in range(3)) + place["t"][i] for i in range(3)]


def test_placement_maps_rebuilt_part_onto_source_and_assembly():
    import json
    d = json.loads(json.dumps(square_tube(L=500.0)))  # ortak nokta listeleri ayrılsın
    shift = 40.0  # kaynak gövde x=40..540 arasında olsun
    for f in d["faces"]:
        f["p"][0] += shift
        for lp in f.get("loops") or []:
            for sg in lp:
                for k in ("a", "b"):
                    if k in sg:
                        sg[k][0] += shift
    p = sr.plan(d)
    feat = p["spec"]["features"][0]
    outer = [q for sg in feat["loops"][0]["segs"] for q in sg["p"]]
    pts = {tuple(round(c, 3) for c in _q(p["place"], _sw((q[0], q[1], z)))) for q in outer for z in (feat["z0"], feat["z1"])}
    xs = sorted({q[0] for q in pts})
    assert xs == pytest.approx([shift, shift + 500])
    assert sorted({q[1] for q in pts}) == pytest.approx([-15, 15]) and sorted({q[2] for q in pts}) == pytest.approx([-15, 15])
    # yapısal eleman: yol SW +X 0..L, kesit merkezi yolda
    w = p["place_weldment"]
    ends = sorted([_q(w, (0, 0, 0)), _q(w, (500, 0, 0))])  # yol yönü ters olabilir, uçlar aynı
    assert ends[0] == pytest.approx([shift, 0, 0], abs=1e-9) and ends[1] == pytest.approx([shift + 500, 0, 0], abs=1e-9)
    # bileşen dönüşümüyle birleştirme: z ekseni etrafında 90°, (100, 200, 0) mm öteleme
    comp = [0, 1, 0, -1, 0, 0, 0, 0, 1, 0.1, 0.2, 0.0, 1.0]
    arr = sr.compose(comp, p["place"])
    s = _sw((outer[0][0], outer[0][1], feat["z1"]))
    assert sr.apply(arr, s) == pytest.approx(sr.apply(comp, _q(p["place"], s)), abs=1e-6)
    R = [arr[0:3], arr[3:6], arr[6:9]]
    det = (R[0][0] * (R[1][1] * R[2][2] - R[1][2] * R[2][1]) - R[0][1] * (R[1][0] * R[2][2] - R[1][2] * R[2][0])
           + R[0][2] * (R[1][0] * R[2][1] - R[1][1] * R[2][0]))
    assert det == pytest.approx(1.0)
    assert sr.spec_key(p) == sr.spec_key(sr.plan(square_tube(L=500.0)))  # konumdan bağımsız: aynı parça tek dosya


def test_assembly_report():
    txt = sr.assembly_report({"ok": True, "instances": 12, "unique": 3, "kinds": {"profile": 10, "plate": 2},
                              "volume_original_mm3": 1e6, "volume_new_mm3": 0.999e6, "volume_diff_pct": -0.1,
                              "misplaced": [], "saved_as": "x.SLDASM"})
    assert "12 gövde" in txt and "profil 10" in txt and "x.SLDASM" in txt

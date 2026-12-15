"""Özellik listesinden (drawing_csg şeması) SolidWorks parçası: döndürme gövdesi + eklenen/kesilen kutu ve silindirler.

Koordinat: x sağ, y derinlik (arkaya), z yukarı (mm). SolidWorks modeline (X, Y, Z) = (x, z, -y) olarak çevrilir.
Her işlem ana düzlemlerden birine çizilir ve [a, b] aralığına "ofsetten başla" ya da iki yönlü kör uzatma ile
uzatılır. Hacim değişmezse (yön ters) işlem geri alınıp yön çevrilerek tekrarlanır.
"""
from __future__ import annotations

import contextlib
import math

from . import drawing_csg as dc
from .sw_tools import MM, SwError, nothing, qi

SW_BODY_INTERSECT = 15901  # swBodyOperationType_e.SWBODYINTERSECT (Birleştir > Ortak)

# eksen -> (düzlem indeksi, aralık dönüşümü işareti); düzlem normali: Front +Z(sw)=-y, Top +Y(sw)=+z, Right +X(sw)=+x
AXIS_PLANE = {"z": (1, 1), "x": (2, 1), "y": (0, -1)}


def _sw(p) -> tuple[float, float, float]:
    x, y, z = p
    return (x, z, -y)


class CsgTools:
    def _volume(self, doc) -> float:
        try:
            mp = doc.Extension.CreateMassProperty()
            return float(mp.Volume) if mp is not None else 0.0
        except Exception:  # noqa: BLE001
            return 0.0

    def _sketch_on(self, doc, plane_idx: int):
        if self._sketch_active(doc):
            doc.SketchManager.InsertSketch(True)
        doc.ClearSelection2(True)
        self._ref_plane(doc, plane_idx).Select2(False, 0)
        doc.SketchManager.InsertSketch(True)
        doc.SketchManager.AddToDB = True

    def _poly(self, doc, pts_user):
        sk = self._plane_pts(doc, [_sw(p) for p in pts_user])
        sm = doc.SketchManager
        segs = []
        for a, b in zip(sk, sk[1:] + sk[:1]):
            seg = sm.CreateLine(a[0], a[1], 0, b[0], b[1], 0)
            if seg is None:
                raise SwError("Çizgi çizilemedi")
            segs.append(seg)
        return segs

    def _csg_dim_seg(self, doc, seg, name, at_user):
        """Çizim segmentine adlı ölçü (parametrik düzenleme ve denklemler için); hata ölümcül değil."""
        x, y, z = _sw(at_user)
        self._named_dims(doc, [(seg, name, (x * MM, y * MM, z * MM))])

    def _extrude_range(self, doc, a: float, b: float, cut: bool, merge: bool = True, flip_side: bool = False):
        """Seçili çizimi düzlem normali boyunca [a, b] (mm) aralığına uzatır/keser."""
        fm = doc.FeatureManager

        def make(flip_dir: bool):
            self._close_sketch_and_select(doc)
            if a < 0 < b:  # düzlemi kesen aralık: a'dan (negatif ofset) başlayıp + yönde b-a kadar (geri almadan, yön belli)
                sd, d1, d2, t0, off, foff = True, b - a, 0.0, 3, -a, True
            elif a >= 0:
                sd, d1, d2, t0, off, foff = True, b - a, 0.0, (3 if a > 1e-9 else 0), a, False
            else:
                sd, d1, d2, t0, off, foff = True, b - a, 0.0, (3 if b < -1e-9 else 0), -b, True
            dirf = flip_dir
            if b <= 0 and a < 0:
                dirf = not dirf  # tamamen negatif tarafta: negatif tarafa uzat
            if cut:
                return fm.FeatureCut4(sd, flip_side, dirf, 0, 0, d1 * MM, d2 * MM, False, False, False, False, 0, 0,
                                      False, False, False, False, False, False, True, False, False, False,
                                      t0, off * MM, foff, False)
            return fm.FeatureExtrusion3(sd, False, dirf, 0, 0, d1 * MM, d2 * MM, False, False, False, False, 0, 0,
                                        False, False, False, False, merge, True, True, t0, off * MM, foff)

        v0 = self._volume(doc)
        feat = make(False)
        v1 = self._volume(doc) if feat is not None else v0
        ok = feat is not None and ((v1 < v0 - 1e-12) if cut else (v1 > v0 + 1e-12))
        if not ok:
            if feat is not None:  # yanlış yöne gitti: geri al, ters yönde tekrar dene
                doc.EditUndo2(1)
            # çizim hâlâ duruyor; tekrar seç
            feat = make(True)
            v1 = self._volume(doc) if feat is not None else v0
            if feat is None or (v1 < v0 - 1e-12) != cut and not (not cut and v1 > v0):
                raise SwError("Özellik oluşturulamadı (" + ("kesim gövdeye değmiyor" if cut else "uzatma") + ")")
        return feat

    def _op_box(self, doc, f):
        lo, hi = f["min"], f["max"]
        axis = "z"  # en uygun: z boyunca (üst düzlem); kutu her eksende aynı
        pidx, sgn = AXIS_PLANE[axis]
        self._sketch_on(doc, pidx)
        z = 0.0
        segs = self._poly(doc, [(lo[0], lo[1], z), (hi[0], lo[1], z), (hi[0], hi[1], z), (lo[0], hi[1], z)])
        doc.SketchManager.AddToDB = False
        self._csg_dim_seg(doc, segs[0], "Genislik", ((lo[0] + hi[0]) / 2, lo[1] - 8, z))
        self._csg_dim_seg(doc, segs[1], "Derinlik", (hi[0] + 8, (lo[1] + hi[1]) / 2, z))
        return self._extrude_range(doc, lo[2], hi[2], f["mode"] == "cut")

    def _op_cyl(self, doc, f):
        axis = f["axis"]
        pidx, sgn = AXIS_PLANE[axis]
        i = dc.AX[axis]
        c = list(f["c"])
        c[i] = 0.0
        self._sketch_on(doc, pidx)
        p = self._plane_pts(doc, [_sw(c)])[0]
        seg = doc.SketchManager.CreateCircleByRadius(p[0], p[1], 0, f["d"] / 2 * MM)
        if seg is None:
            raise SwError("Daire çizilemedi")
        doc.SketchManager.AddToDB = False
        at = list(c)
        at[(i + 1) % 3] += f["d"] * 0.8
        self._csg_dim_seg(doc, seg, "Cap", at)
        a, b = f["from"], f["to"]
        if sgn < 0:
            a, b = -b, -a
        return self._extrude_range(doc, a, b, f["mode"] == "cut")

    def _op_prism(self, doc, f):
        """Ana düzlemde kapalı çokgen/daire döngüleri; eksen boyunca [z0, z1] aralığına uzat/kes (iç döngüler delik).

        Döngü noktaları düzlem koordinatıdır: eksen z -> (x, y); y -> (x, z); x -> (y, z)."""
        axis = f.get("axis", "z")
        pidx, sgn = AXIS_PLANE[axis]
        to3 = {"z": lambda a, b: (a, b, 0.0), "y": lambda a, b: (a, 0.0, b), "x": lambda a, b: (0.0, a, b)}[axis]
        self._sketch_on(doc, pidx)
        sm = doc.SketchManager
        for lp in f["loops"]:
            if isinstance(lp, dict) and "d" in lp:
                p = self._plane_pts(doc, [_sw(to3(lp["c"][0], lp["c"][1]))])[0]
                seg = sm.CreateCircleByRadius(p[0], p[1], 0, lp["d"] / 2 * MM)
                if seg is None:
                    raise SwError("Daire çizilemedi")
                doc.SketchManager.AddToDB = False
                self._csg_dim_seg(doc, seg, "Cap", to3(lp["c"][0] + lp["d"] * 0.8, lp["c"][1]))
                doc.SketchManager.AddToDB = True
            elif isinstance(lp, dict) and lp.get("segs"):
                todim = []
                for sg in lp["segs"]:
                    if sg["t"] == "line":
                        p0, p1 = self._plane_pts(doc, [_sw(to3(*sg["p"][0])), _sw(to3(*sg["p"][1]))])
                        seg = sm.CreateLine(p0[0], p0[1], 0, p1[0], p1[1], 0)
                    else:
                        c, p0, pm, p1 = self._plane_pts(doc, [_sw(to3(*q)) for q in [sg["c"]] + sg["p"]])
                        cross = (p0[0] - c[0]) * (pm[1] - c[1]) - (p0[1] - c[1]) * (pm[0] - c[0])
                        seg = sm.CreateArc(c[0], c[1], 0, p0[0], p0[1], 0, p1[0], p1[1], 0, 1 if cross > 0 else -1)
                    if seg is None:
                        raise SwError("Profil parçası çizilemedi")
                    if getattr(self, "dim_profiles", False) and f["mode"] in ("add", "body"):
                        todim.append((seg, sg))
                if todim:  # resimde değişken atandı: eksene paralel kenarlar ve yaylar ölçülür, sonra bağlanır
                    doc.SketchManager.AddToDB = False
                    for n, (seg, sg) in enumerate(todim):
                        if sg["t"] == "line":
                            (ax, ay), (bx, by) = sg["p"]
                            L = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
                            if L < 2 or min(abs(bx - ax), abs(by - ay)) > 0.05 * L:
                                continue
                            off = (0.0, 6.0) if abs(by - ay) < abs(bx - ax) else (6.0, 0.0)
                            at = to3((ax + bx) / 2 + off[0], (ay + by) / 2 + off[1])
                            self._csg_dim_seg(doc, seg, f"Kenar{n + 1}", at)
                        else:
                            self._csg_dim_seg(doc, seg, f"Yay{n + 1}", to3(*sg["p"][1]))
                    doc.SketchManager.AddToDB = True
            else:
                self._poly(doc, [to3(q[0], q[1]) for q in lp])
        doc.SketchManager.AddToDB = False
        a, b = f["z0"], f["z1"]
        if sgn < 0:
            a, b = -b, -a
        if f["mode"] == "keep":  # siluetin dışını kes (kesilecek tarafı çevir): gövde siluetle kesişir
            return self._extrude_range(doc, a - 1, b + 1, True, flip_side=True)
        feat = self._extrude_range(doc, a, b, f["mode"] == "cut", merge=f["mode"] != "body")
        if f["mode"] == "body" and feat is not None:
            self._body_feats = getattr(self, "_body_feats", []) + [(feat.Name, f)]
        return feat

    def _op_common(self, doc, f):
        """Birleştir > Ortak: bütün katı gövdelerin ortak hacmi (görünüş siluetlerinin Boolean kesişimi)."""
        part = qi(doc, "IPartDoc")
        bodies = [qi(b, "IBody2") for b in (part.GetBodies2(0, True) or ())]
        if len(bodies) < 2:
            raise SwError("Ortak alınacak ikinci gövde yok")
        fm = doc.FeatureManager
        doc.ClearSelection2(True)
        for b in bodies:
            b.Select2(True, nothing())
        feat = fm.InsertCombineFeature(SW_BODY_INTERSECT, nothing(), nothing())
        if feat is None:  # seçimle olmadıysa gövdeler araç dizisi olarak verilir
            import pythoncom
            from win32com.client import VARIANT
            doc.ClearSelection2(True)
            feat = fm.InsertCombineFeature(SW_BODY_INTERSECT, nothing(),
                                           VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, bodies))
        doc.ClearSelection2(True)
        left = part.GetBodies2(0, True) or ()
        if feat is not None and len(left) == 1:
            return feat
        # Birleştir > Ortak bu sürümde/bu gövdelerde olmadı: aynı sonucu veren yedek yol. Ayrı siluet gövdeleri
        # silinir, her siluet "dışını kes" (kesilecek tarafı çevrilmiş kesim) olarak ana gövdeye uygulanır.
        if feat is not None:
            with contextlib.suppress(Exception):
                doc.Extension.SelectByID2(feat.Name, "BODYFEATURE", 0, 0, 0, False, 0, nothing(), 0)
                doc.Extension.DeleteSelection2(1)
        last = None
        for name, bf in getattr(self, "_body_feats", []):
            doc.ClearSelection2(True)
            if doc.Extension.SelectByID2(name, "BODYFEATURE", 0, 0, 0, False, 0, nothing(), 0):
                doc.Extension.DeleteSelection2(1)  # özellik + çizimi
            last = self._op_prism(doc, {**bf, "mode": "keep"})
            if last is None:
                raise SwError("Siluet kesişimi kurulamadı")
        self._body_feats = []
        doc.ClearSelection2(True)
        left = part.GetBodies2(0, True) or ()
        if last is None or len(left) != 1:
            raise SwError(f"Ortak hacim alınamadı ({len(left)} gövde)")
        return last

    def _op_revolve(self, doc, f):
        axis = f["axis"]
        prof = dc.revolve_profile(f["outer"], f["inner"])
        if axis == "z":
            pidx, pt = 0, (lambda r, s: (r, 0.0, s))
        elif axis == "x":
            pidx, pt = 0, (lambda r, s: (s, 0.0, r))
        else:
            pidx, pt = 1, (lambda r, s: (r, s, 0.0))
        self._sketch_on(doc, pidx)
        self._poly(doc, [pt(r, s) for r, s in prof])
        s0 = min(s for _, s in prof) - 2
        s1 = max(s for _, s in prof) + 2
        c0, c1 = self._plane_pts(doc, [_sw(pt(0.0, s0)), _sw(pt(0.0, s1))])
        doc.SketchManager.CreateCenterLine(c0[0], c0[1], 0, c1[0], c1[1], 0)
        doc.SketchManager.AddToDB = False
        self._close_sketch_and_select(doc)
        feat = doc.FeatureManager.FeatureRevolve2(True, True, False, False, False, False, 0, 0, 2 * math.pi, 0,
                                                  False, False, 0, 0, 0, 0, 0, True, True, True)
        if feat is None:
            raise SwError("Döndürme başarısız")
        return feat

    def t_build_part(self, spec: dict, in_current_part: bool = False, parametric: bool = False) -> dict:
        """Özellik listesinden parça kurar: spec={"features": [...]} (drawing_csg şeması)."""
        if "bbox" not in spec:
            spec, _ = dc.normalize(spec)
        sw = self._app()
        prev = sw.GetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE)
        sw.SetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE, False)
        steps, failed = [], []
        names = {"revolve": "Torna", ("box", "add"): "Blok", ("box", "cut"): "Kesim",
                 ("cyl", "add"): "Silindir", ("cyl", "cut"): "Delik",
                 ("prism", "add"): "Profil", ("prism", "cut"): "ProfilKesim", ("prism", "body"): "Siluet",
                 ("common", "add"): "Ortak"}
        try:
            if not in_current_part or self._active() is None:
                self.t_new_part()
            doc = self._doc()
            self._body_feats = []
            for k, f in enumerate(spec["features"]):
                key = "revolve" if f["op"] == "revolve" else (f["op"], f["mode"])
                try:
                    feat = getattr(self, "_op_" + f["op"])(doc, f)
                    self._name_feature_dim(doc, feat.Name, names[key], [] if f["op"] in ("revolve", "common") else ["Boy"])
                    steps.append(names[key])
                except Exception as e:  # noqa: BLE001
                    if k == 0:
                        raise
                    if self._sketch_active(doc):
                        doc.SketchManager.InsertSketch(True)
                    failed.append(f"{names[key]} {k + 1}: {e}")
            doc.ForceRebuild3(False)
            params = {}
            if parametric:  # ölçüleri global değişkenlere bağla (Denklemler'den ya da sohbetten değiştirilir)
                try:
                    params = self.t_parametrize_dimensions().get("variables", {})
                except Exception as e:  # noqa: BLE001
                    failed.append(f"denklemler: {e}")
            doc.ShowNamedView2("*Isometric", 7)
            doc.ViewZoomtofit2()
            size = self._doc_size_mm(doc)
        finally:
            sw.SetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE, bool(prev))
        self.recorder.add("' özellik listesinden parça - makro kaydı desteklenmiyor", "// csg")
        counts = {}
        for s in steps:
            counts[s] = counts.get(s, 0) + 1
        return {"ok": not failed or len(steps) > len(failed),
                "steps": [f"{n} x{c}" if c > 1 else n for n, c in counts.items()],
                "size_mm": size, "expected_mm": spec.get("bbox"), "failed": failed,
                "global_variables": len(params)}


    def t_create_turned_part(self, spec: dict, parametric: bool = False) -> dict:
        """Anlamsal torna parçası (kademeler, kanallar, delikler, kama kanalı, çatal/düz kulaklar, delik çemberi)."""
        res = self.t_build_part(dc.compile_turned(spec or {}), parametric=parametric)
        res["turned_spec"] = spec
        return res


TOOL_SPECS_CSG = [
    {"name": "build_part", "description": "GENEL PARÇA KURUCU (karmaşık parçalar): spec.features listesi sırayla uygulanır. "
     "Koordinat mm, z yukarı, x sağ, y derinlik, orijin gövde ekseninde altta. İşlemler: "
     "{op:'revolve', axis:'z', outer:[{d,z0,z1}], inner:[{d,z0,z1}]} torna gövdesi; "
     "{op:'box', mode:'add'|'cut', min:[x,y,z], max:[x,y,z]}; "
     "{op:'cyl', mode:'add'|'cut', axis:'x'|'y'|'z', c:[x,y,z], d, from, to} (delik = cut silindir); "
     "her işlemde mirror:['x'],['y'] ya da ['x','y'] simetrik kopya. Kulak, çatal, kama kanalı, cep, kanal, kademeli "
     "gövde, flanş gibi şekiller bunlarla kurulur.",
     "parameters": {"type": "object", "properties": {
         "spec": {"type": "object", "properties": {"object": {"type": "string"},
                                                   "features": {"type": "array", "items": {"type": "object"}}},
                  "required": ["features"]},
         "in_current_part": {"type": "boolean"},
         "parametric": {"type": "boolean", "description": "kullanıcı parametrik/denklemli isterse true: ölçüleri global değişkenlere bağlar"}},
        "required": ["spec"]}},
]


TOOL_SPECS_CSG.insert(0, {
    "name": "create_turned_part",
    "description": "TORNA PARÇASI (tercih edilen; burç, mil, flanş, kasnak, göbek): kademeler, dış kanallar, iç delikler, "
                   "kama kanalı, altta çatal (iki plakalı) ya da düz kulaklar, delik çemberi, radyal delikler. Ölçüleri "
                   "anlamlarıyla ver, geometriyi araç hesaplar. Tüm ölçüler mm, yükseklikler alttan.",
    "parameters": {"type": "object", "properties": {"spec": {"type": "object", "properties": {
        "object": {"type": "string"},
        "outer_steps": {"type": "array", "description": "SADECE DIŞ çaplar, alttan üste [{d, l}] (boyların toplamı = toplam boy). Kanallar grooves'a, delikler inner_bores'a.",
                  "items": {"type": "object", "properties": {"d": {"type": "number"}, "l": {"type": "number"}}}},
        "grooves": {"type": "array", "description": "[{from_top: üst yüzden mesafe, width, d: kanal çapı}]",
                    "items": {"type": "object"}},
        "inner_bores": {"type": "array", "description": "İÇ delikler alttan üste [{d, l}]", "items": {"type": "object"}},
        "keyway": {"type": "object", "description": "{width, total: delik çapı + kanal derinliği, bore_d}"},
        "clevis_lugs": {"type": "object", "description": "{count, plate_thickness, gap, height, end_radius, hole_d, "
                                                         "hole_spacing: iki kulağın delik merkezleri arası, slot_under_body}"},
        "ears": {"type": "object", "description": "düz kulak {count, thickness, height, end_radius, hole_d, hole_spacing}"},
        "axial_holes": {"type": "object", "description": "{count, d, pcd, depth: 0=boydan boya}"},
        "radial_holes": {"type": "array", "description": "[{d, z}]", "items": {"type": "object"}}},
        "required": ["outer_steps"]},
        "parametric": {"type": "boolean"}}, "required": ["spec"]}})


def install(bridge_cls, specs: list) -> None:
    for k, v in CsgTools.__dict__.items():
        if callable(v) and not k.startswith("__"):
            setattr(bridge_cls, k, v)
    names = {s["name"] for s in specs}
    specs.extend(s for s in TOOL_SPECS_CSG if s["name"] not in names)

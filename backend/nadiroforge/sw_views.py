"""Çok görünüşlü teknik resimden (drawing_views.normalize çıktısı) SolidWorks parçası kurar.

Ön görünüş profili derinlik kadar ekstrüde edilir; yan/üst görünüş siluetlerinin dışında kalan malzeme boydan boya
kesilir; görünüşlerdeki delikler o yönde açılır. SwBridge'e `install()` ile eklenir.
"""
from __future__ import annotations

import math

from . import drawing_views as dv
from .sw_tools import MM, SwError, qi

MARGIN = 25.0  # siluet kesiminde dış çerçeve payı (mm)


class ViewTools:
    def _plane_pts(self, doc, pts_model_mm):
        return [self._to_sketch(doc, [c * MM for c in p]) for p in pts_model_mm]

    def _draw_loop(self, doc, loop_view, conv):
        """loop_view: drawing_views.outline() çıktısı; conv: (x, y) görünüş -> model mm (x, y, z)."""
        sm = doc.SketchManager
        n = len(loop_view)
        for i in range(n):
            x0, y0, _ = loop_view[i - 1]
            x1, y1, arc = loop_view[i]
            if (x0, y0) == (x1, y1) and not arc:
                continue
            p0, p1 = self._plane_pts(doc, [conv(x0, y0), conv(x1, y1)])
            if not arc:
                if sm.CreateLine(p0[0], p0[1], 0, p1[0], p1[1], 0) is None:
                    raise SwError("Profil çizgisi çizilemedi")
                continue
            cx, cy, ccw = arc
            a0, a1 = math.atan2(y0 - cy, x0 - cx), math.atan2(y1 - cy, x1 - cx)
            sweep = (a1 - a0) % (2 * math.pi) if ccw else -((a0 - a1) % (2 * math.pi))
            if abs(sweep) < 1e-9:
                sweep = 2 * math.pi if ccw else -2 * math.pi
            r = math.hypot(x0 - cx, y0 - cy)
            am = a0 + sweep / 2
            pc, pm = self._plane_pts(doc, [conv(cx, cy), conv(cx + r * math.cos(am), cy + r * math.sin(am))])
            # yönü çizim düzleminde yeniden belirle (düzlem dönüşümü aynalayabilir)
            b0 = math.atan2(p0[1] - pc[1], p0[0] - pc[0])
            b1 = math.atan2(p1[1] - pc[1], p1[0] - pc[0])
            bm = math.atan2(pm[1] - pc[1], pm[0] - pc[0])
            d = 1 if (bm - b0) % (2 * math.pi) < (b1 - b0) % (2 * math.pi) or abs(b1 - b0) < 1e-9 else -1
            if sm.CreateArc(pc[0], pc[1], 0, p0[0], p0[1], 0, p1[0], p1[1], 0, d) is None:
                raise SwError("Profil yayı çizilemedi")

    def _draw_holes(self, doc, holes, conv):
        for h in holes:
            c = self._plane_pts(doc, [conv(h["cx"], h["cy"])])[0]
            if doc.SketchManager.CreateCircleByRadius(c[0], c[1], 0, h["d"] / 2 * MM) is None:
                raise SwError("Delik dairesi çizilemedi")

    def _part_box_mm(self, doc):
        b = qi(doc, "IPartDoc").GetPartBox(True)
        return [v / MM for v in b]

    # ------------------------------------------------------------------ torna parçası (döndürme)
    @staticmethod
    def _axis_pt(axis: str, s: float, r: float) -> tuple[float, float, float]:
        """Eksen boyunca s, eksene dik r (mm) -> model noktası (mm)."""
        return {"x": (s, r, 0.0), "y": (r, s, 0.0), "z": (0.0, r, s)}[axis]

    def t_create_revolved_part(self, sections: list, bore_mm: float = 0, axis: str = "x",
                               axial_holes: list | None = None, in_current_part: bool = False) -> dict:
        """Kademeli mil / burç / flanş / kasnak: sections=[{"d": çap, "l": boy}, ...] eksen boyunca sırayla,
        bore_mm merkez deliği, axial_holes=[{"d", "u", "v"}] eksene paralel boydan boya delikler (eksene göre mm)."""
        secs = [{"d": float(s["d"]), "l": float(s["l"])} for s in sections or [] if float(s.get("d", 0)) > 0
                and float(s.get("l", 0)) > 0]
        if not secs:
            raise SwError("sections boş: [{\"d\": çap, \"l\": boy}, ...] ver")
        axis = (axis or "x").lower()[0]
        if axis not in "xyz":
            axis = "x"
        rin = float(bore_mm or 0) / 2
        if rin and rin >= min(s["d"] for s in secs) / 2:
            raise SwError("Merkez deliği en küçük çaptan küçük olmalı")
        sw = self._app()
        prev = sw.GetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE)
        sw.SetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE, False)
        try:
            if not in_current_part or self._active() is None:
                self.t_new_part()
            doc = self._doc()
            plane = "Right" if axis == "z" else "Front"
            self.t_create_sketch(plane=plane)
            sm = doc.SketchManager
            sm.AddToDB = True
            pts = [(0.0, rin)]
            s0 = 0.0
            for sec in secs:
                r = sec["d"] / 2
                pts += [(s0, r), (s0 + sec["l"], r)]
                s0 += sec["l"]
            pts.append((s0, rin))
            clean = [pts[0]]
            for q in pts[1:]:
                if abs(q[0] - clean[-1][0]) > 1e-9 or abs(q[1] - clean[-1][1]) > 1e-9:
                    clean.append(q)
            if clean[-1] != clean[0]:
                clean.append(clean[0])
            sk = self._plane_pts(doc, [self._axis_pt(axis, s, r) for s, r in clean])
            for a, b in zip(sk, sk[1:]):
                if sm.CreateLine(a[0], a[1], 0, b[0], b[1], 0) is None:
                    raise SwError("Profil çizilemedi")
            c0, c1 = self._plane_pts(doc, [self._axis_pt(axis, -2.0, 0), self._axis_pt(axis, s0 + 2.0, 0)])
            sm.CreateCenterLine(c0[0], c0[1], 0, c1[0], c1[1], 0)
            sm.AddToDB = False
            self._close_sketch_and_select(doc)
            feat = doc.FeatureManager.FeatureRevolve2(True, True, False, False, False, False, 0, 0, 2 * math.pi, 0,
                                                      False, False, 0, 0, 0, 0, 0, True, True, True)
            if feat is None:
                raise SwError("Döndürme (revolve) başarısız")
            self._name_feature_dim(doc, feat.Name, "Torna", [])
            steps = ["döndürme: " + " + ".join(f"Ø{s['d']:g}x{s['l']:g}" for s in secs)
                     + (f", Ø{2 * rin:g} delik" if rin else "")]
            holes = [h for h in axial_holes or [] if float(h.get("d", 0)) > 0]
            if holes:
                hplane = {"x": "Right", "y": "Top", "z": "Front"}[axis]
                self.t_create_sketch(plane=hplane)
                sm.AddToDB = True
                for h in holes:
                    u, v = float(h.get("u", 0)), float(h.get("v", 0))
                    mp = {"x": (0.0, v, -u), "y": (u, 0.0, -v), "z": (u, v, 0.0)}[axis]
                    c = self._plane_pts(doc, [mp])[0]
                    sm.CreateCircleByRadius(c[0], c[1], 0, float(h["d"]) / 2 * MM)
                sm.AddToDB = False
                self.t_extrude_cut(through_all=True)
                steps.append(f"{len(holes)} eksenel delik")
            doc.ForceRebuild3(False)
            doc.ShowNamedView2("*Isometric", 7)
            doc.ViewZoomtofit2()
            size = self._doc_size_mm(doc)
        finally:
            sw.SetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE, bool(prev))
        self.recorder.add("' torna parçası (döndürme) - makro kaydı desteklenmiyor", "// revolve")
        return {"ok": True, "steps": steps, "size_mm": size, "feature": "Torna"}

    def _face_cut(self, doc, face: str, loops: list, conv, depth: float) -> None:
        """Dış yüze (front/left/top...) çizilen kapalı döngüler kadar kör ya da boydan boya kesim."""
        fc = self._face_by_side(doc, face)
        self.t_create_sketch(face_id=fc["id"])
        doc.SketchManager.AddToDB = True
        for lp in loops:
            self._draw_loop(doc, lp, conv)
        doc.SketchManager.AddToDB = False
        if depth and depth > 0:
            self.t_extrude_cut(depth_mm=depth)
        else:
            self.t_extrude_cut(through_all=True)

    def t_create_from_views(self, spec: dict) -> dict:
        """drawing_views.normalize() çıktısından parça: ön profil ekstrüzyonu + yan/üst siluet kesimleri + delikler."""
        if spec.get("kind") == "revolve":
            return self.t_create_revolved_part(spec["sections"], spec.get("bore", 0), spec.get("axis", "z"),
                                               spec.get("axial_holes"))
        W, H, D = float(spec["W"]), float(spec["H"]), float(spec["D"])
        main = spec["main"]
        sw = self._app()
        prev = sw.GetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE)
        sw.SetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE, False)
        steps = []
        try:
            self.t_new_part()
            doc = self._doc()
            sx, sy = W / main["w"], H / main["h"]

            def conv_main(x, y):
                return (x * sx, y * sy, 0.0)
            self.t_create_sketch(plane="Front")
            doc.SketchManager.AddToDB = True
            self._draw_loop(doc, dv.outline(main), conv_main)
            self._draw_holes(doc, [dict(h, cx=h["cx"] * sx, cy=h["cy"] * sy) for h in main["holes"]
                                   if not dv._f(h.get("depth"))], lambda x, y: (x, y, 0.0))
            doc.SketchManager.AddToDB = False
            doc.SketchManager.InsertSketch(True)
            self._close_sketch_and_select(doc)
            feat = doc.FeatureManager.FeatureExtrusion3(True, False, False, 0, 0, D * MM, 0, False, False, False,
                                                        False, 0, 0, False, False, False, False, True, True, True,
                                                        0, 0, False)
            if feat is None:
                raise SwError("Ön görünüş profili ekstrüde edilemedi (profil kapalı değil olabilir)")
            steps.append(f"ön profil ekstrüzyonu {D:g} mm")
            box = self._part_box_mm(doc)
            zoff = box[2] if abs(box[2]) > 1e-6 and abs(box[5]) < 1e-6 else 0.0  # -Z'ye çıktıysa kaydır
            if zoff:
                zoff = -D
            for v in spec.get("views") or []:
                ax = dv.view_axes(v["position"], spec["projection"])

                def conv(x, y, v=v):
                    X, Y, Z = dv.to_model(spec, v, x, y)
                    return (X, Y, Z + zoff)
                plane = "Right" if ax["normal"] == "x" else "Top"
                if v["shape"] != "rect":
                    self.t_create_sketch(plane=plane)
                    doc.SketchManager.AddToDB = True
                    # dış çerçeve (görünüş koordinatında payla) + siluet -> aradaki bölge kesilir
                    m_ = MARGIN
                    frame = [(-m_, -m_, None), (v["w"] + m_, -m_, None), (v["w"] + m_, v["h"] + m_, None),
                             (-m_, v["h"] + m_, None)]
                    self._draw_loop(doc, frame, conv)
                    self._draw_loop(doc, dv.outline(v), conv)
                    doc.SketchManager.AddToDB = False
                    self.t_extrude_cut(through_all=True)
                    steps.append(f"{dv._tr_pos(v['position']).lower()} görünüş siluet kesimi")
                thru = [h for h in v["holes"] if not dv._f(h.get("depth"))]
                if thru:
                    self.t_create_sketch(plane=plane)
                    doc.SketchManager.AddToDB = True
                    self._draw_holes(doc, thru, conv)
                    doc.SketchManager.AddToDB = False
                    self.t_extrude_cut(through_all=True)
                    steps.append(f"{dv._tr_pos(v['position']).lower()} görünüş delikleri ({len(thru)})")
            # kör delikler ve cepler: görünüşte bakılan dış yüzden
            for v in [main, *(spec.get("views") or [])]:
                if v is main:
                    def conv(x, y):
                        return (x * sx, y * sy, 0.0)
                else:
                    def conv(x, y, v=v):
                        X, Y, Z = dv.to_model(spec, v, x, y)
                        return (X, Y, Z + zoff)
                face = dv.view_face(v["position"], spec["projection"])
                for h in v["holes"]:
                    dep = dv._f(h.get("depth"))
                    if dep:
                        q = {"shape": "circle", "cx": h["cx"], "cy": h["cy"], "w": h["d"], "h": h["d"]}
                        try:
                            self._face_cut(doc, face, [dv.pocket_loop(q)], conv, dep)
                            steps.append(f"Ø{h['d']:g} kör delik {dep:g} mm")
                        except SwError as e:
                            steps.append(f"Ø{h['d']:g} kör delik atlandı ({e})")
                for q in v.get("pockets") or []:
                    try:
                        self._face_cut(doc, face, [dv.pocket_loop(q)], conv, q["depth"])
                        steps.append(f"{q['w']:g}x{q['h']:g} cep" + (f" {q['depth']:g} mm" if q["depth"] else " boydan boya"))
                    except SwError as e:
                        steps.append(f"{q['w']:g}x{q['h']:g} cep atlandı ({e})")
            doc.ForceRebuild3(False)
            doc.ShowNamedView2("*Isometric", 7)
            doc.ViewZoomtofit2()
            size = self._doc_size_mm(doc)
        finally:
            sw.SetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE, bool(prev))
        warn = None
        if any(abs(a - b) > 0.6 for a, b in zip(sorted(size), sorted([W, H, D]))):
            warn = f"Beklenen {W:g}x{H:g}x{D:g}, oluşan {size}"
        return {"ok": True, "steps": steps, "size_mm": size, "expected_mm": [W, H, D], "warning": warn}


TOOL_SPECS_VIEWS = [
    {"name": "create_revolved_part", "description": "TERCİH EDİLEN (torna parçası): kademeli mil, burç, flanş, kasnak, pim. sections=[{d: çap, l: boy}, ...] eksen boyunca sırayla; bore_mm merkez deliği; axial_holes=[{d, u, v}] eksene paralel delikler (eksen merkezine göre mm); axis x|y|z (varsayılan x, yatay).",
     "parameters": {"type": "object", "properties": {
         "sections": {"type": "array", "items": {"type": "object", "properties": {"d": {"type": "number"}, "l": {"type": "number"}}}},
         "bore_mm": {"type": "number"}, "axis": {"type": "string", "enum": ["x", "y", "z"]},
         "axial_holes": {"type": "array", "items": {"type": "object"}}}, "required": ["sections"]}},
    {"name": "create_from_views", "description": "Çok görünüşlü teknik resim yorumundan (drawing_views spec) parça kurar.",
     "parameters": {"type": "object", "properties": {"spec": {"type": "object"}}, "required": ["spec"]}},
]


def install(bridge_cls, specs: list) -> None:
    for k, v in ViewTools.__dict__.items():
        if callable(v) and not k.startswith("__"):
            setattr(bridge_cls, k, v)
    names = {s["name"] for s in specs}
    specs.extend(s for s in TOOL_SPECS_VIEWS if s["name"] not in names)

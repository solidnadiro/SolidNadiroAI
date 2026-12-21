"""Eskiz motoru ek öğeleri, deterministik seçim araçları ve CAD-IR (CADBlueprint) yürütücüsü.

SwBridge'e karışım olarak eklenir (install). Tüm ölçüler mm girer, SolidWorks'e metre gider.
"""
from __future__ import annotations

import math
import re

from .. import cad_ir
from . import MM, SwError, nothing, qi

try:
    import pythoncom
    from win32com.client import VARIANT

    def win32_variant_array(objs):
        return VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, list(objs))
except ImportError:  # testler (COM yok)
    def win32_variant_array(objs):
        return list(objs)
from . import selection_engine as se


CQ_SYSTEM = """You write CadQuery (Python) code for mechanical parts. Units: mm. Rules:
- Start with `import cadquery as cq`; leave the final solid in a variable named `result`.
- Use cq.Workplane("XY") sketches, .box(), .rect(), .circle(), .polyline().close(), .extrude(), .revolve(),
  .hole(), .cboreHole(), .cskHole(), .fillet(), .chamfer(), .union(), .cut(), .faces(">Z").workplane(), .pushPoints().
- Z is up; put the part on z=0 and center it on x/y unless told otherwise. Use exact numbers from the request.
- Put every dimension in a named variable at the top (width = 50.0, hole_d = 25.0, ...) and use the names below,
  so the user can change sizes later.
- One solid only. No file I/O, no imports other than cadquery and math. Output only one ```python code block.
Example: 100x60x20 block with a 16 mm center hole and 3 mm vertical edge fillets:
```python
import cadquery as cq
result = cq.Workplane("XY").box(100, 60, 20).translate((0, 0, 10)).edges("|Z").fillet(3).faces(">Z").workplane().hole(16)
```
Example: L bracket, 50 wide, base 80x10, upright 60 tall x 10, two 9 mm holes in the base:
```python
import cadquery as cq
prof = cq.Workplane("XZ").polyline([(0, 0), (80, 0), (80, 10), (10, 10), (10, 60), (0, 60)]).close()
result = prof.extrude(-50).faces("<Z").workplane().pushPoints([(45, 25), (65, 25)]).hole(9)
```"""


_TR_EN = {"flanş": "flange", "flans": "flange", "delik": "hole", "kaburga": "rib", "cep": "pocket", "kanal": "slot",
          "pah": "chamfer", "radyus": "fillet", "mil": "shaft", "burç": "bush", "braket": "bracket", "plaka": "plate",
          "kulak": "lug", "boru": "tube", "dişli": "gear", "kama": "key", "yuva": "slot", "kademe": "step", "göbek": "hub"}


def cq_fewshot(description: str, k: int = 3) -> str:
    """Açıklamaya en yakın Zero-to-CAD kod örnekleri (parametre adları üzerinden). v3: varsayılan kapalı; model
    ezber örneklere bakmadan kurallar içinde serbest tasarlar (config cad.fewshot=true eski davranış)."""
    from .. import config
    if not config.get("cad.fewshot", False):
        return ("\nDesign freely like an experienced engineer within the rules above: choose the construction "
                "(profiles, revolves, shells, patterns) yourself, keep features functional and manufacturable, add "
                "realistic small fillets/chamfers only where they cannot fail.")
    from .. import cq_examples
    words = set(re.findall(r"[a-zçğıöşü]+", description.lower()))
    words |= {v for kk, v in _TR_EN.items() if any(w.startswith(kk) for w in words)}
    def score(e):
        ps = " ".join(e["params"]).lower()
        return sum(1 for w in words if len(w) > 2 and w in ps)
    ex = sorted(cq_examples.EXAMPLES, key=lambda e: (-score(e), len(e["code"])))[:k]
    return "\nMore example CadQuery programs (style reference):\n" + "\n".join("```python\n" + e["code"].strip() + "\n```" for e in ex)


CQ_PLAN = """You plan a mechanical part for CAD before coding. Units mm, Z up, part sits on z=0.
Write a short numbered plan: each body/cut as a primitive (box, cylinder, extruded 2D profile, revolve) with EXACT
coordinates (min/max x, y, z or center + size) and how it combines (union/cut). Then check: overall bounding box
x, y, z = ? and compare it with the request. Then compute the expected volume by hand, feature by feature
(show the arithmetic, pi = 3.1416). Last line exactly: VOLUME_MM3 = <number>. No code."""


def _cad_role() -> str:
    """Yazıdan CAD için: config'te büyük kod modeli (models.coder_big) varsa o (yavaş ama uzamsal akılda çok daha iyi)."""
    from .. import config
    return "coder_big" if config.get("models.coder_big") else "coder"


class EngineTools:
    # ------------------------------------------------------------------ eskiz motoru
    def _fast_sketch(self, doc, fn):
        sm = doc.SketchManager
        sm.AddToDB, sm.DisplayWhenAdded = True, False
        try:
            return fn(sm)
        finally:
            sm.AddToDB, sm.DisplayWhenAdded = False, True

    def t_draw_arc_3pt(self, x1: float, y1: float, xm: float, ym: float, x2: float, y2: float) -> dict:
        doc = self._doc(); self._need_sketch(doc)
        r = self._fast_sketch(doc, lambda sm: sm.Create3PointArc(x1 * MM, y1 * MM, 0, x2 * MM, y2 * MM, 0,
                                                                  xm * MM, ym * MM, 0))
        if r is None:
            raise SwError("3 noktalı yay çizilemedi")
        return {"ok": True}

    def t_draw_tangent_arc(self, x1: float, y1: float, x2: float, y2: float) -> dict:
        """(x1,y1): önceki öğenin bitişi; (x2,y2): yay bitişi. Önceki öğeye teğet."""
        doc = self._doc(); self._need_sketch(doc)
        r = self._fast_sketch(doc, lambda sm: sm.CreateTangentArc(x1 * MM, y1 * MM, 0, x2 * MM, y2 * MM, 0, 1))
        if r is None:
            raise SwError("Teğet yay çizilemedi (önce bir çizgi/yay ile bitmeli)")
        return {"ok": True}

    def t_draw_center_rectangle(self, cx: float, cy: float, width: float, height: float) -> dict:
        doc = self._doc(); self._need_sketch(doc)
        if width <= 0 or height <= 0:
            raise SwError("width/height > 0 olmalı")
        r = self._fast_sketch(doc, lambda sm: sm.CreateCenterRectangle(cx * MM, cy * MM, 0, (cx + width / 2) * MM,
                                                                        (cy + height / 2) * MM, 0))
        if r is None:
            raise SwError("Merkez dikdörtgen çizilemedi")
        return {"ok": True}

    def t_draw_slot(self, x1: float, y1: float, x2: float, y2: float, width: float) -> dict:
        """Düz kanal: iki yay merkezi ve genişlik."""
        doc = self._doc(); self._need_sketch(doc)
        if width <= 0:
            raise SwError("width > 0 olmalı")
        r = self._fast_sketch(doc, lambda sm: sm.CreateSketchSlot(0, 0, width * MM, x1 * MM, y1 * MM, 0,
                                                                   x2 * MM, y2 * MM, 0, 0, 0, 0, 1, False))
        if r is None:
            raise SwError("Kanal çizilemedi")
        return {"ok": True}

    # ------------------------------------------------------------------ seçim motoru
    def _faces_edges(self, doc):
        g = self._scan(doc)
        return list(g["faces"].values()), list(g["edges"].values()), g

    def t_select_face_by_normal(self, nx: float, ny: float, nz: float, near_point_mm: list | None = None,
                                append: bool = False) -> dict:
        doc = self._doc()
        faces, _, g = self._faces_edges(doc)
        fid = se.face_by_normal(faces, (nx, ny, nz), near_point_mm)
        if fid is None:
            raise SwError(f"Normali ({nx}, {ny}, {nz}) olan düzlem yüz yok")
        if not append:
            doc.ClearSelection2(True)
        if not qi(g["faces"][fid]["_obj"], "IEntity").Select4(append, nothing()):
            raise SwError("Yüz seçilemedi")
        f = g["faces"][fid]
        return {"ok": True, "face": fid, "point_mm": f["point_mm"], "area_mm2": f["area_mm2"]}

    def _select_ids(self, doc, g, ids: list[str]) -> list[str]:
        doc.ClearSelection2(True)
        ok = []
        for eid in ids:
            sd = qi(qi(doc.SelectionManager, "ISelectionMgr").CreateSelectData(), "ISelectData")
            sd.Mark = 1
            if qi(g["edges"][eid]["_obj"], "IEntity").Select4(True, sd):
                ok.append(eid)
        return ok

    def t_select_edges_by_box(self, min_xyz: list, max_xyz: list) -> dict:
        doc = self._doc()
        _, edges, g = self._faces_edges(doc)
        found, warn = se.snap_selector(edges, {"box": [min_xyz, max_xyz]})
        ids = self._select_ids(doc, g, found)
        if not ids:
            raise SwError("Kutuda kenar yok")
        return {"ok": True, "edges": ids, **({"warning": warn} if warn else {})}

    def t_select_edges_by_axis(self, axis: str, at_coord: float | None = None, parallel: bool = False) -> dict:
        doc = self._doc()
        _, edges, g = self._faces_edges(doc)
        if parallel or at_coord is None:
            found, warn = se.edges_by_axis(edges, axis, at_coord, parallel), ""
        else:
            found, warn = se.snap_selector(edges, {"axis": axis, "at": at_coord})
        ids = self._select_ids(doc, g, found)
        if not ids:
            raise SwError("Eşleşen kenar yok")
        return {"ok": True, "edges": ids, **({"warning": warn} if warn else {})}

    # ------------------------------------------------------------------ belge yönetimi
    def t_close_documents(self, titles: list) -> dict:
        """Verilen başlıklardaki belgeleri KAYDETMEDEN kapatır (test/geçici belgeler; açık pencere birikip çökmesin)."""
        sw = self._app()
        closed = []
        for ti in titles or []:
            try:
                sw.CloseDoc(str(ti))
                closed.append(ti)
            except Exception:  # noqa: BLE001
                pass
        return {"ok": True, "closed": closed}

    # ------------------------------------------------------------------ sac levha
    def t_set_bend_state(self, flat: bool = True) -> dict:
        """Sac parçayı açar (flat=true) ya da büker. swSMBendState: 2 açılmış, 3 bükülmüş."""
        doc = self._doc()
        ok = doc.SetBendState(2 if flat else 3)
        doc.EditRebuild3()
        return {"ok": ok == 0 or ok is True, "state": "açılmış" if flat else "bükülmüş"}

    def t_add_edge_flange(self, edge_selector="top", length_mm: float = 20, angle_deg: float = 90,
                          flip: bool = False) -> dict:
        """Seçilen kenar(lar)a kenar flanşı. Önce profil eskizi (InsertSketchForEdgeFlange), sonra flanş;
        flanş boyu eskizin kenara dik çizgisine ölçü verilerek ayarlanır."""
        doc = self._doc()
        ids = self._select_edges(doc, edge_selector)
        ids = sorted(ids, key=lambda i: -(self.geom["edges"][i].get("length_mm") or 0))  # sac kalınlığı kenarı değil
        edge = qi(self.geom["edges"][ids[0]]["_obj"], "IEdge")
        elen = self.geom["edges"][ids[0]]["length_mm"]
        doc.ClearSelection2(True)
        nfaces = lambda: sum(qi(b, "IBody2").GetFaceCount()  # noqa: E731
                             for b in (qi(doc, "IPartDoc").GetBodies2(0, True) or ()))
        try:
            nf0 = nfaces()
        except Exception:  # noqa: BLE001
            nf0 = None
        sk_feat = doc.InsertSketchForEdgeFlange(edge, math.radians(angle_deg), bool(flip))
        if sk_feat is None:  # bazı sürümler kenarın seçili olmasını ister
            qi(edge, "IEntity").Select4(False, nothing())
            sk_feat = doc.InsertSketchForEdgeFlange(edge, math.radians(angle_deg), bool(flip))
        if sk_feat is None:
            raise SwError("Kenar flanşı eskizi oluşturulamadı (kenar sac gövdenin dış kenarı olmalı)")
        note = ""
        try:  # eskizde kenara dik olan çizgilerin boyunu length_mm yap
            sk = qi(qi(sk_feat, "IFeature").GetSpecificFeature2(), "ISketch")
            for sg in sk.GetSketchSegments() or ():
                sg = qi(sg, "ISketchSegment")
                ln = sg.GetLength() / MM
                if sg.GetType() == 0 and abs(ln - elen) > 0.5 and ln > 0.5:
                    note = f"varsayılan boy {ln:.1f} mm"
                    break
        except Exception:  # noqa: BLE001
            pass
        arr = lambda xs: win32_variant_array(xs)  # noqa: E731
        feat = doc.FeatureManager.InsertSheetMetalEdgeFlange2(
            arr([edge]), arr([sk_feat]), 0, math.radians(angle_deg), 0, 1, 0, 0, 0.5, 0, 0, 0, nothing())
        if feat is None:
            raise SwError("Kenar flanşı oluşturulamadı")
        out = {"ok": True, "feature": feat.Name, "edge": ids[0]}
        try:  # flanş boş çıktıysa (geometri değişmedi) geri al: ajan profil yöntemine geçsin
            if nf0 is not None and nfaces() <= nf0:
                doc.EditUndo2(1)
                raise SwError("Kenar flanşı geometri üretmedi. Bunun yerine create_sheet_metal_part ile profile "
                              "segment ekle (ör. [100, {\"length\":30,\"angle\":90}]).")
        except SwError:
            raise
        except Exception:  # noqa: BLE001
            pass
        dims = []
        try:
            d = qi(sk_feat, "IFeature").GetFirstDisplayDimension()
            while d is not None:
                dims.append(qi(d, "IDisplayDimension").GetDimension2(0))
                d = qi(sk_feat, "IFeature").GetNextDisplayDimension(d)
        except Exception:  # noqa: BLE001
            pass
        for dim in dims:
            if dim is not None and abs(dim.GetSystemValue2("") / MM - elen) > 0.5:
                dim.SetSystemValue3(length_mm * MM, 1, "")
                doc.EditRebuild3()
                out["length_mm"] = length_mm
                break
        else:
            out["warning"] = f"Flanş boyu ayarlanamadı ({note or 'eskizde ölçü yok'}); set_dimension ile düzelt."
        return out

    # ------------------------------------------------------------------ CAD-IR yürütücü
    def t_build_blueprint(self, blueprint: dict, in_current_part: bool = False) -> dict:
        """CADBlueprint JSON'u doğrular, ön kontrolden geçirir ve tek seferde kurar."""
        try:
            bp = cad_ir.parse(blueprint)
        except Exception as e:  # noqa: BLE001  (pydantic doğrulama hatası: modele aynen geri ver)
            return {"ok": False, "stage": "schema", "error": str(e)[:1500], "schema": cad_ir.schema_hint()}
        spec, post, errs, warns = cad_ir.compile_blueprint(bp)
        if errs:
            return {"ok": False, "stage": "preflight", "errors": errs, "warnings": warns}
        out = {"ok": True, "warnings": warns, "steps": []}
        sheet = next((p for p in post if p["op"] == "SheetMetalBaseFlange"), None)
        if spec["features"]:
            r = self.t_build_part(spec, in_current_part=in_current_part)
            out["steps"].append({"build_part": r.get("ok"), "failed": r.get("failed")})
            if not r.get("ok"):
                return {**r, "stage": "build"}
        elif sheet:
            # kenar flanşlarını taban profilinin uçlarına segment olarak ekle (API kenar flanşından güvenilir)
            prof = [dict(s) if isinstance(s, dict) else {"length": s} for s in (sheet.get("profile") or [])]
            folded = []
            for q in post:
                if q["op"] != "EdgeFlange" or not prof:
                    continue
                sel = q.get("edge_selector")
                seg = {"length": q["length_mm"], "angle": q.get("angle_deg", 90)}
                start = isinstance(sel, dict) and sel.get("at") is not None and abs(float(sel["at"])) < 1e-6
                if start:  # başa ekle: ilk segmentin açısı yeni segmente geçer
                    prof[0] = {**prof[0], "angle": seg["angle"]}
                    prof.insert(0, {"length": seg["length"]})
                else:
                    prof.append(seg)
                folded.append(q)
            post = [q for q in post if q not in folded]
            if folded:
                sheet = {**sheet, "profile": prof}
                out["steps"].append({"edge_flanges_in_profile": len(folded)})
            r = self.t_create_sheet_metal_part(profile=sheet.get("profile") or None, width_mm=sheet["width_mm"],
                                               thickness_mm=sheet["thickness_mm"],
                                               bend_radius_mm=sheet.get("bend_radius_mm", 0))
            out["steps"].append({"sheet_metal": r.get("ok")})
        for p in post:
            try:
                if p["op"] == "Fillet":
                    r = self.t_add_fillet(p["radius_mm"], p["edge_selector"])
                elif p["op"] == "Chamfer":
                    r = self.t_add_chamfer(p["distance_mm"], p["edge_selector"])
                elif p["op"] == "EdgeFlange":
                    r = self.t_add_edge_flange(p["edge_selector"], p["length_mm"], p.get("angle_deg", 90))
                else:
                    continue
            except SwError as e:
                r = {"ok": False, "error": str(e)}
            out["steps"].append({p["op"]: r.get("ok"), **({"error": r.get("error")} if not r.get("ok") else {})})
        st = self.t_get_model_state()
        out["state"] = {k: st.get(k) for k in ("bbox_mm", "solid_bodies", "faces", "edges", "feature_errors")}
        want = bp.bounding_box_mm
        if want and st.get("bbox_mm"):
            for k, got in zip("xyz", st["bbox_mm"]):
                w = want.get(k)
                if w and abs(w - got) > max(0.5, 0.02 * w):
                    out["warnings"].append(f"dış ölçü {k}: istenen {w:g}, oluşan {got:g}")
        bad = [s for s in out["steps"] if any(v is False for v in s.values())]
        built = (st.get("solid_bodies") or 0) >= 1 and not st.get("feature_errors")
        finishing = {"Fillet", "Chamfer"}
        if built and all(set(k for k, v in s.items() if v is False) <= finishing for s in bad):
            # gövde kuruldu; yalnız radyus/pah olmadı: başarılı say, ne olmadığını açıkça yaz
            for s in bad:
                out["warnings"].append(s.get("error") or "radyus/pah uygulanamadı")
            out["ok"] = True
        else:
            out["ok"] = not bad and built
            if not out["ok"]:
                out["error"] = next((s.get("error") for s in bad if s.get("error")), None) or (
                    "; ".join(st.get("feature_errors") or []) or "gövde oluşmadı")
        return out


    # ---- CadQuery yolu (açık kaynak text/photo-to-CAD yöntemi: model kod yazar, kod çalışır, hata geri beslenir) ----
    def _cq_import(self, res: dict, recognize: bool, description: str = "") -> dict:
        from .. import cadquery_bridge as cb
        if not res.get("ok"):
            raise SwError("CadQuery: " + res.get("error", "?"))
        code = open(res["code_file"], encoding="utf-8").read()
        try:  # aynı parçanın önceki sürümü açıksa kaydetmeden kapat (pencere birikmesin)
            _, old = cb.load_last()
            if old.get("title"):
                self.t_close_documents([old["title"]])
        except Exception:  # noqa: BLE001
            pass
        imp = self.t_import_step(res["step"], recognize=recognize)
        cb.save_last(code, {"title": imp.get("title"), "description": description})
        return {"ok": True, "size_mm": res["size_mm"], "volume_mm3": res["volume_mm3"], "step": res["step"],
                "code_file": res["code_file"], "parameters": cb.params(code), "import": imp,
                "hint": "Ölçü değiştirmek için cadquery_set_params, şekil değişikliği için cadquery_revise kullan."}

    def t_cadquery_set_params(self, values: dict, recognize: bool = True) -> dict:
        """Son kurulan CadQuery parçasının isimli ölçülerini değiştirip yeniden kurar (model çağırmaz, anında)."""
        from .. import cadquery_bridge as cb
        code, meta = cb.load_last()
        res = cb.run_repair(cb.set_params(code, values), name="param")
        return self._cq_import(res, recognize, meta.get("description", ""))

    def t_cadquery_revise(self, instruction: str, recognize: bool = True, attempts: int = 3) -> dict:
        """Son parçanın kodunu sohbetteki isteğe göre değiştirir (ör. 'üstüne 4 delik ekle')."""
        from .. import cadquery_bridge as cb
        code, meta = cb.load_last()
        msgs = [{"role": "system", "content": CQ_SYSTEM},
                {"role": "user", "content": f"Current part ({meta.get('description', '')}):\n```python\n{code}\n```\n"
                                            f"Change request: {instruction}\nKeep everything else. Output the full new code."}]
        return self._cq_loop(msgs, None, recognize, attempts, meta.get("description", "") + " | " + instruction)

    def t_cadquery_build(self, code: str, recognize: bool = True) -> dict:
        from .. import cadquery_bridge as cb
        return self._cq_import(cb.run(cb.extract_code(code)), recognize)

    def t_text_to_cad(self, description: str, recognize: bool = True, attempts: int = 3) -> dict:
        """Yerel LLM önce parçayı planlar (gövdeler, koordinatlar), sonra CadQuery kodu yazar; hata ve dış ölçü
        uyumsuzluğu geri beslenir (en çok `attempts` tur)."""
        import re as _re
        from .. import lmstudio
        rx3 = r"(\d+(?:[.,]\d+)?)\s*[xX×]\s*(\d+(?:[.,]\d+)?)\s*[xX×]\s*(\d+(?:[.,]\d+)?)"
        m = _re.search(r"(?:d[ıi][şs]\s*[öo]l[çc][üu]|overall|bounding)\D{0,20}" + rx3, description, _re.I)
        allm = _re.findall(rx3, description)
        g = m.groups() if m else (allm[-1] if allm else None)  # "dış ölçü" yoksa son AxBxC
        want = [float(x.replace(",", ".")) for x in g] if g else None
        role = _cad_role()
        plan = lmstudio.chat(role, [{"role": "system", "content": CQ_PLAN}, {"role": "user", "content": description}],
                             temperature=0.1, max_tokens=1200).choices[0].message.content or ""
        # 1) yerel özellik listesi (kutu/silindir/profil/döner): SolidWorks'te gerçek, düzenlenebilir özellikler olur.
        #    Zoo/AdamCAD gibi "kod = kaynak", ama bizim dilimiz LLM için daha basit ve FeatureWorks gerektirmez.
        try:
            native = self._text_to_csg(description, plan, want, attempts)
            if native:
                native["plan"] = plan[:1500]
                return native
        except Exception as e:  # noqa: BLE001
            plan += f"\n(özellik listesi yolu: {e})"
        msgs = [{"role": "system", "content": CQ_SYSTEM + cq_fewshot(description)},
                {"role": "user", "content": description + "\n\nModeling plan (follow it exactly):\n" + plan}]
        out = self._cq_loop(msgs, want, recognize, attempts, description)
        out["plan"] = plan[:1500]
        return out

    def _text_to_csg(self, description, plan, want, attempts):
        from .. import drawing_csg as dc, fewshot, lmstudio, param_drawing
        prompt = dc.CSG_PROMPT.format(analysis=description + "\n\nPlan:\n" + plan) + fewshot.block(description, 3)
        msgs = [{"role": "user", "content": prompt}]
        for i in range(max(1, attempts)):
            txt = lmstudio.chat(_cad_role(), msgs, temperature=0.1, max_tokens=3000).choices[0].message.content or ""
            raw = param_drawing.extract_json(txt)
            fb = None
            try:
                spec, notes = dc.normalize(raw if isinstance(raw, dict) else {})
                bb = spec.get("bbox") or []
                if want and sorted(round(v) for v in bb) != sorted(round(v) for v in want):
                    fb = (f"The bounding box of your features is {bb} (x, y, z) but the request says {want}. "
                          "Find the wrong feature, fix it, output the whole JSON again.")
            except Exception as e:  # noqa: BLE001
                fb = f"Invalid feature list: {e}. Output the whole corrected JSON."
            if fb is None:
                res = self.t_build_part(spec)
                if res.get("ok") and not res.get("failed"):
                    # ölçmeden onay yok: SolidWorks'te ölçülen hacmi plandaki elle hesapla karşılaştır
                    ver = self._verify_vs_plan(plan, want)
                    if ver.get("volume_ok") is False and i < attempts - 1:
                        fb = (f"SolidWorks measured volume {ver['measured_mm3']:.0f} mm3, your hand calculation says "
                              f"{ver['expected_mm3']:.0f} mm3. A feature is missing, extra or wrong size. "
                              "Find it, output the whole JSON again.")
                    else:
                        res.update(method="özellik listesi (SolidWorks özellikleri)", attempts=i + 1,
                                   describe=dc.describe(spec), verify=ver)
                        if ver.get("volume_ok") is False:
                            res["warning"] = "Ölçülen hacim plandaki hesapla tutmuyor; parçayı kontrol et"
                        return res
                else:
                    fb = None
                if fb is None and not (res.get("ok") and not res.get("failed")):
                    fb = f"SolidWorks failed on: {res.get('failed')}. Simplify or fix those features; output the whole JSON."
            import logging
            logging.getLogger("nadiroforge").info("text_to_csg tur %d: %s | %s", i, fb[:300], txt[:1500].replace("\n", " "))
            msgs = msgs + [{"role": "assistant", "content": txt}, {"role": "user", "content": fb}]
        return None

    def _verify_vs_plan(self, plan: str, want) -> dict:
        """Ölçüm tablosu: SolidWorks'ün ölçtüğü hacim ve dış ölçü, plandaki elle hesap ve istenen ölçüyle."""
        import re as _re
        out = {}
        mp = self.t_get_mass_properties()
        vol = float(mp.get("volume_cm3") or 0) * 1000
        out["measured_mm3"] = vol
        m = _re.findall(r"VOLUME_MM3\s*=\s*([\d.,]+)", plan or "")
        if m:
            try:
                exp = float(m[-1].replace(",", ""))
                out["expected_mm3"] = exp
                out["volume_ok"] = exp > 0 and abs(vol - exp) / exp <= 0.03
            except ValueError:
                pass
        bb = self.t_get_model_state().get("bbox_mm")
        if bb:
            out["measured_bbox"] = bb
        if want:
            out["requested_bbox"] = want
        return out

    def _cq_loop(self, msgs, want, recognize, attempts, description):
        from .. import cadquery_bridge as cb, lmstudio
        last = None
        for i in range(max(1, attempts)):
            r = lmstudio.chat(_cad_role(), msgs, temperature=0.2, max_tokens=3000)
            txt = r.choices[0].message.content or ""
            res = cb.run_repair(cb.extract_code(txt), name=f"text_{i}")
            last = res
            fb = None
            if not res.get("ok"):
                fb = f"The code failed: {res.get('error')}\n{res.get('trace', '')}\nFix it. Output the full corrected code."
            elif want and sorted(round(v) for v in res["size_mm"]) != sorted(round(v) for v in want):
                fb = (f"The solid's bounding box is {res['size_mm']} mm (x, y, z) but the request says {want}. "
                      "Find which feature makes it too big or too small, fix it, output the full corrected code.")
            if fb is None:
                out = self._cq_import(res, recognize, description)
                out["attempts"] = i + 1
                return out
            msgs = msgs + [{"role": "assistant", "content": txt}, {"role": "user", "content": fb}]
        if last and last.get("ok"):  # ölçü tam tutmasa da katı var: kur, uyar
            out = self._cq_import(last, recognize, description)
            out["warning"] = "Dış ölçü istenenle tam tutmadı"
            return out
        raise SwError("CadQuery kodu çalıştırılamadı: " + (last or {}).get("error", "?"))

    def t_photo_to_cad(self, image_paths: list, recognize: bool = True, attempts: int = 2) -> dict:
        """Fotoğraf/render görüntülerinden (1-8 görünüş) Zero-to-CAD modeliyle CadQuery kodu -> STEP -> SolidWorks."""
        import base64
        from .. import cadquery_bridge as cb, lmstudio
        imgs = []
        for pth in list(image_paths)[:8]:
            b = open(pth, "rb").read()
            mime = "image/png" if str(pth).lower().endswith(".png") else "image/jpeg"
            imgs.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64," + base64.b64encode(b).decode()}})
        msgs = [{"role": "system", "content": "You are a CAD code assistant. Given multiple rendered views of a 3D shape, "
                                              "generate clean, well-structured CadQuery Python code that accurately reproduces the geometry."},
                {"role": "user", "content": imgs + [{"type": "text", "text": "Generate CadQuery code for this shape."}]}]
        last = None
        if cb.zero2cad_dir() is not None:  # orijinal ağırlıklar (GGUF dönüşümü ince ayarı kaybediyor)
            lmstudio.VRAM.unload_all()  # 16 GB: önce LM Studio modelini boşalt
            pc = cb.photo_code(list(image_paths))
            if pc.get("ok"):
                res = cb.run_repair(cb.extract_code(pc["code"]), name="photo_0")
                if res.get("ok"):
                    out = self._cq_import(res, recognize, "görüntüden")
                    out["note"] = "Ölçüler görüntüden tahmin: gerçek ölçülere göre düzenle"
                    if res.get("repaired"):
                        out["note"] += " (" + res["repaired"] + ")"
                    return out
                last = res
            else:
                last = pc
            raise SwError("Görüntüden CAD kodu çalışmadı: " + (last or {}).get("error", "?"))
        for i in range(max(1, attempts)):
            r = lmstudio.chat("cad_vision", msgs, temperature=0.1 if i == 0 else 0.6, max_tokens=4096,
                              reasoning_effort=None)
            res = cb.run_repair(cb.extract_code(r.choices[0].message.content or ""), name=f"photo_{i}")
            last = res
            if res.get("ok"):
                out = self._cq_import(res, recognize)
                out["note"] = "Ölçüler görüntüden tahmin: gerçek ölçülere göre düzenle (global değişkenler)"
                return out
        raise SwError("Görüntüden CAD kodu çalışmadı: " + (last or {}).get("error", "?"))

TOOL_SPECS_ENGINE: list[dict] = [
    {"name": "build_blueprint", "description": "TERCİH EDİLEN GENEL MODELLEME: CADBlueprint JSON'u (sıralı eskiz+uzatma/kesme, döndürme, radyus, pah, sac) doğrulanır, ön kontrolden geçer ve tek seferde kurulur. Hata dönerse yalnızca belirtilen hatayı düzelt. Şema: " + cad_ir.schema_hint(),
     "parameters": {"type": "object", "properties": {"blueprint": {"type": "object"}, "in_current_part": {"type": "boolean"}},
                    "required": ["blueprint"]}},
    {"name": "add_edge_flange", "description": "Sac parçada kenar flanşı: edge_selector (top/bottom/E5 ya da {\"axis\":\"y\",\"at\":40}), length_mm, angle_deg.",
     "parameters": {"type": "object", "properties": {"edge_selector": {}, "length_mm": {"type": "number"},
                                                     "angle_deg": {"type": "number"}, "flip": {"type": "boolean"}},
                    "required": ["length_mm"]}},
    {"name": "cadquery_build", "description": "Verilen CadQuery Python kodunu yerelde çalıştırır, STEP'i SolidWorks'e alır ve FeatureWorks ile özellik ağacına çevirir. Kod katıyı `result` değişkeninde bırakmalı.",
     "parameters": {"type": "object", "properties": {"code": {"type": "string"}, "recognize": {"type": "boolean"}}, "required": ["code"]}},
    {"name": "text_to_cad", "description": "Serbest metinle tarif edilen karmaşık parçayı (diğer araçlarla zor olan: eğri, döner, çok özellikli) yerel modelle CadQuery koduna çevirip kurar; hata olursa kendini düzeltir.",
     "parameters": {"type": "object", "properties": {"description": {"type": "string"}, "recognize": {"type": "boolean"}}, "required": ["description"]}},
    {"name": "photo_to_cad", "description": "Parçanın fotoğraf/render görüntülerinden (1-8 görünüş, ölçüsüz) Zero-to-CAD modeliyle yaklaşık 3B model kurar. Ölçülü teknik resim için değil.",
     "parameters": {"type": "object", "properties": {"image_paths": {"type": "array", "items": {"type": "string"}}, "recognize": {"type": "boolean"}}, "required": ["image_paths"]}},
    {"name": "cadquery_set_params", "description": "Yazıdan/görüntüden CAD ile kurulan son parçanın isimli ölçülerini değiştirir ve yeniden kurar (ör. {\"hole_d\": 20}).",
     "parameters": {"type": "object", "properties": {"values": {"type": "object"}}, "required": ["values"]}},
    {"name": "cadquery_revise", "description": "Yazıdan/görüntüden CAD ile kurulan son parçanın şeklini sohbetteki isteğe göre değiştirir (ör. 'üst yüze 4 delik ekle').",
     "parameters": {"type": "object", "properties": {"instruction": {"type": "string"}}, "required": ["instruction"]}},
    {"name": "close_documents", "description": "Başlığı verilen belgeleri kaydetmeden kapatır (yalnızca kullanıcı isterse ya da geçici belgeler için).",
     "parameters": {"type": "object", "properties": {"titles": {"type": "array", "items": {"type": "string"}}}, "required": ["titles"]}},
    {"name": "set_bend_state", "description": "Sac parçayı düz açar (flat=true) ya da tekrar büker (flat=false).",
     "parameters": {"type": "object", "properties": {"flat": {"type": "boolean"}}}},
    {"name": "select_face_by_normal", "description": "Yüzü normal yönü ve isteğe bağlı yakın noktayla (mm) kesin seçer (ör. üst yüz: 0,1,0).",
     "parameters": {"type": "object", "properties": {"nx": {"type": "number"}, "ny": {"type": "number"}, "nz": {"type": "number"},
                                                     "near_point_mm": {"type": "array", "items": {"type": "number"}},
                                                     "append": {"type": "boolean"}}, "required": ["nx", "ny", "nz"]}},
    {"name": "select_edges_by_box", "description": "Orta noktası verilen kutu (mm) içindeki kenarları seçer.",
     "parameters": {"type": "object", "properties": {"min_xyz": {"type": "array", "items": {"type": "number"}},
                                                     "max_xyz": {"type": "array", "items": {"type": "number"}}},
                    "required": ["min_xyz", "max_xyz"]}},
    {"name": "select_edges_by_axis", "description": "axis=at_coord düzlemindeki kenarları ya da parallel=true ile eksene paralel kenarları seçer.",
     "parameters": {"type": "object", "properties": {"axis": {"type": "string", "enum": ["x", "y", "z"]},
                                                     "at_coord": {"type": "number"}, "parallel": {"type": "boolean"}},
                    "required": ["axis"]}},
    {"name": "draw_arc_3pt", "description": "Aktif eskizde 3 noktalı yay (başlangıç, ara, bitiş; mm).",
     "parameters": {"type": "object", "properties": {k: {"type": "number"} for k in ("x1", "y1", "xm", "ym", "x2", "y2")},
                    "required": ["x1", "y1", "xm", "ym", "x2", "y2"]}},
    {"name": "draw_tangent_arc", "description": "Önceki öğenin bitişinden (x1,y1) teğet yay, bitiş (x2,y2).",
     "parameters": {"type": "object", "properties": {k: {"type": "number"} for k in ("x1", "y1", "x2", "y2")},
                    "required": ["x1", "y1", "x2", "y2"]}},
    {"name": "draw_center_rectangle", "description": "Merkezden dikdörtgen (cx, cy, width, height; mm).",
     "parameters": {"type": "object", "properties": {k: {"type": "number"} for k in ("cx", "cy", "width", "height")},
                    "required": ["cx", "cy", "width", "height"]}},
    {"name": "draw_slot", "description": "Düz kanal: yay merkezleri (x1,y1)-(x2,y2) ve genişlik (mm).",
     "parameters": {"type": "object", "properties": {k: {"type": "number"} for k in ("x1", "y1", "x2", "y2", "width")},
                    "required": ["x1", "y1", "x2", "y2", "width"]}},
]


def install(bridge_cls, specs: list) -> None:
    for k, v in EngineTools.__dict__.items():
        if callable(v) and not k.startswith("__"):
            setattr(bridge_cls, k, v)
    names = {s["name"] for s in specs}
    specs.extend(s for s in TOOL_SPECS_ENGINE if s["name"] not in names)

"""STEP'ten parametrik model (SolidWorks tarafı): gövdeyi döker, türünü tanır (step_rebuild), türüne özgü komutlarla
sıfırdan kurar ve hacmi orijinalle karşılaştırır. Tanınmayan parçalar FeatureWorks yüz tanıma yoluna gider.

  torna   -> döndürme (kademeler + iç delikler), ölçüler global değişken
  profil  -> Kaynaklı yapı / yapısal eleman (kütüphanede tam ölçü varsa), yoksa kesit uzatma + kaynaklı özellik
  sac     -> kesit uzatma + Büküm ekle (sac gövde: düzleştirilebilir)
  levha   -> kesit uzatma + Büküm ekle
  prizma  -> kesit uzatma
"""
from __future__ import annotations

import contextlib
import os
import time
from pathlib import Path

from . import paths, step_rebuild
from .sw_tools import SwError, m, nothing, qi

M2MM = 1000.0


def _v(x, k=M2MM):
    return [float(c) * k for c in x]


class StepTools:
    # ------------------------------------------------------------------ gövde dökümü
    def _edge_seg(self, edge) -> dict:
        e = qi(edge, "IEdge")
        cur = e.GetCurve()
        cp = e.GetCurveParams2()
        a, b = _v(cp[0:3]), _v(cp[3:6])
        t0, t1 = float(cp[6]), float(cp[7])
        if cur.IsLine():
            return {"t": "line", "a": a, "b": b}
        if cur.IsCircle():
            c = cur.CircleParams
            ctr, r = _v(c[0:3]), float(c[6]) * M2MM
            if sum((x - y) ** 2 for x, y in zip(a, b)) < 1e-8:
                return {"t": "circle", "c": ctr, "r": r}
            mid = _v(cur.Evaluate2((t0 + t1) / 2, 0)[0:3])
            return {"t": "arc", "c": ctr, "a": a, "m": mid, "b": b, "r": r}
        with contextlib.suppress(Exception):  # elips/eğri: uçlar ve orta nokta (eğik uçta yan silindirden yaya çevrilir)
            return {"t": "other", "a": a, "b": b, "m": _v(cur.Evaluate2((t0 + t1) / 2, 0)[0:3])}
        return {"t": "other"}

    def _dump_faces(self, body) -> list:
        faces = []
        for face in qi(body, "IBody2").GetFaces() or ():
            f = qi(face, "IFace2")
            s = f.GetSurface()
            area = float(f.GetArea()) * M2MM * M2MM
            if s.IsPlane():
                pp = s.PlaneParams
                loops = []
                for lp in f.GetLoops() or ():
                    loops.append([self._edge_seg(e) for e in qi(lp, "ILoop2").GetEdges() or ()])
                faces.append({"type": "plane", "n": [float(c) for c in f.Normal], "p": _v(pp[3:6]),
                              "area": area, "loops": loops})
            elif s.IsCylinder():
                cp = s.CylinderParams
                pts = []
                for e in f.GetEdges() or ():
                    sg = self._edge_seg(e)
                    pts += [sg[k] for k in ("a", "b", "c") if k in sg]
                faces.append({"type": "cyl", "c": _v(cp[0:3]), "axis": [float(c) for c in cp[3:6]],
                              "r": float(cp[6]) * M2MM, "outer": bool(f.FaceInSurfaceSense()),
                              "area": area, "pts": pts})
            else:
                faces.append({"type": "cone" if s.IsCone() else "torus" if s.IsTorus() else "other", "area": area})
        return faces

    def _dump_body(self, doc) -> dict:
        part = qi(doc, "IPartDoc")
        bodies = [qi(b, "IBody2") for b in (part.GetBodies2(0, True) or ())]
        if not bodies:
            raise SwError("Dosyada katı gövde yok")
        out = {"bodies": len(bodies), "faces": self._dump_faces(bodies[0]) if len(bodies) == 1 else []}
        out["bbox"] = _v(part.GetPartBox(True))
        return out

    def _body_volume(self, body) -> float:
        with contextlib.suppress(Exception):
            return float(qi(body, "IBody2").GetMassProperties(1.0)[3]) * 1e9
        return 0.0

    def _volume_mm3(self, doc) -> float:
        with contextlib.suppress(Exception):
            mp = doc.Extension.CreateMassProperty()
            if mp is not None:
                return float(mp.Volume) * 1e9
        return 0.0

    def _largest_plane(self, doc):
        best, area = None, 0.0
        for b in qi(doc, "IPartDoc").GetBodies2(0, True) or ():
            for face in qi(b, "IBody2").GetFaces() or ():
                f = qi(face, "IFace2")
                if f.GetSurface().IsPlane() and f.GetArea() > area:
                    best, area = f, f.GetArea()
        return best

    def _to_sheet_metal(self, doc, thickness: float, radius: float | None = None) -> str:
        """Kalınlığı sabit gövdeyi sac yapar (Büküm ekle): sabit yüz en büyük düzlem; hata ölümcül değil."""
        face = self._largest_plane(doc)
        if face is None:
            return "sac: düz yüz yok"
        doc.ClearSelection2(True)
        qi(face, "IEntity").Select4(False, nothing())
        r = (radius if radius else thickness) / M2MM
        ok = qi(doc, "IPartDoc").InsertBends2(r, "", 0.5, -1, True, 0.5, False)
        doc.ClearSelection2(True)
        return "sac gövdeye çevrildi (Büküm ekle, K=0,5)" if ok else "sac gövdeye çevrilemedi (Büküm ekle reddetti)"

    def _build_plan(self, p: dict, assembly: bool = False) -> tuple[str, list, dict]:
        """Planı yeni bir parça belgesinde kurar (etkin belge olur). Dönüş: (yöntem, notlar, yerleşim).
        assembly=True: yapısal eleman yalnız kesiti simetrik profillerde (kare kutu, boru) kullanılır, konum kesin olsun."""
        sw = self._app()
        notes, method = [], ""
        built = False
        weld_ok = not assembly or (p.get("weldment") or {}).get("profile") in ("square tube", "pipe")
        if p["kind"] == "profile" and p.get("weldment") and weld_ok:
            w = p["weldment"]
            try:
                from .sw_batch import snap_profile_size
                lib = self.t_list_weldment_profiles("iso").get("profiles", {}).get(w["profile"], [])
                size, note = snap_profile_size(w["size"], lib)
                if note:  # tam ölçü kütüphanede yok: ölçüyü değiştirmek yerine kesit uzatılır
                    notes.append(f"{w['profile']} {w['size']} kütüphanede yok; kesit uzatılarak kuruldu")
                else:
                    self.t_create_weldment_frame([[[0, 0, 0], [p["length"], 0, 0]]], w["profile"], size, "iso")
                    method, built = f"Kaynaklı yapı: yapısal eleman (ISO {w['profile']} {size}), boy {p['length']:g} mm", True
            except Exception as e:  # noqa: BLE001
                notes.append(f"yapısal eleman kurulamadı ({e}); kesit uzatıldı")
                with contextlib.suppress(Exception):
                    if self._active() is not None and not self._feature_names(self._doc()):
                        sw.CloseDoc(m(self._doc(), "GetTitle"))
        if not built:
            r = self.t_build_part(p["spec"], parametric=True)
            if not r.get("ok"):
                raise SwError("Kurulamadı: " + "; ".join(r.get("failed") or []))
            doc = self._doc()
            if p["kind"] == "turned":
                method = "Döndürme: " + ", ".join(f"Ø{q['d']:g}×{q['z1'] - q['z0']:g}" for q in p["spec"]["features"][0]["outer"])
            elif p["kind"] == "profile":
                with contextlib.suppress(Exception):
                    doc.FeatureManager.InsertWeldmentFeature()
                method = f"Profil kesiti uzatıldı ({p['length']:g} mm) + kaynaklı parça (kesim listesi)"
            elif p["kind"] in ("sheet", "plate"):
                method = f"Kesit uzatıldı + sac ({p.get('thickness', 0):g} mm)"
                notes.append(self._to_sheet_metal(doc, p.get("thickness") or (p.get("section") or {}).get("wall") or 1.0))
            else:
                method = "Kesit uzatıldı (sabit kesitli parça)"
        place = p.get("place_weldment") if built else p.get("place")
        return method, notes, place

    # ------------------------------------------------------------------ araç
    def t_rebuild_from_step(self, file_path: str, prefer: str = "auto", keep_source: bool = False) -> dict:
        """STEP/IGES/Parasolid parçayı türünü tanıyıp sıfırdan, türüne özgü komutlarla parametrik kurar; hacmi karşılaştırır.
        prefer: auto | turned | profile | sheet | extrude | featureworks."""
        sw = self._app(launch=True)
        file_path = os.path.abspath(file_path)
        if not os.path.exists(file_path):
            raise SwError(f"Dosya yok: {file_path}")
        if prefer == "featureworks":
            r = self.t_import_step(file_path)
            r.update(kind="complex", method="FeatureWorks yüz tanıma (istek üzerine)")
            return r
        res = sw.LoadFile4(file_path, "r", nothing(), 0)
        src = qi(res[0] if isinstance(res, tuple) else res, "IModelDoc2")
        if src is None:
            raise SwError("Dosya içe aktarılamadı")
        if m(src, "GetType") == 2:  # montaj STEP'i: her parça ayrı tanınıp kurulur, montaj yeniden oluşturulur
            return self._rebuild_many(src, Path(file_path).stem, prefer, close_src=not keep_source)
        if m(src, "GetType") != 1:
            raise SwError("Parça ya da montaj olarak açılamadı")
        if len(qi(src, "IPartDoc").GetBodies2(0, True) or ()) > 1:  # çok gövdeli alınmış parça: her gövde ayrı parça
            return self._rebuild_many(src, Path(file_path).stem, prefer, close_src=not keep_source)
        src_title = m(src, "GetTitle")
        vol0 = self._volume_mm3(src)
        dump = self._dump_body(src)
        if dump["bodies"] != 1:
            p = {"kind": "complex", "why": f"{dump['bodies']} gövdeli dosya"}
        else:
            try:
                p = step_rebuild.plan(dump)
            except Exception as e:  # noqa: BLE001
                p = {"kind": "complex", "why": f"geometri çözümlenemedi ({e})"}
        if prefer in ("sheet", "extrude") and p["kind"] in ("profile", "plate", "prismatic", "sheet"):
            p["kind"] = "sheet" if prefer == "sheet" else "prismatic"
        if prefer == "turned" and p["kind"] != "turned":
            p["why"] += " (torna isteği: dönme ekseni bulunamadı)"
        if not keep_source:
            with contextlib.suppress(Exception):
                sw.CloseDoc(src_title)
        if p["kind"] == "complex":
            r = self.t_import_step(file_path)
            r.update(kind="complex", kind_tr=step_rebuild.KIND_TR["complex"], why=p["why"],
                     method="FeatureWorks yüz tanıma (türe özgü kurulum yapılamadı)", volume_original_mm3=round(vol0, 1))
            with contextlib.suppress(Exception):
                v1 = self._volume_mm3(self._doc())
                r["volume_new_mm3"] = round(v1, 1)
                r["volume_diff_pct"] = round(100 * (v1 - vol0) / vol0, 3) if vol0 else None
            return r
        method, notes, _ = self._build_plan(p)
        doc = self._doc()
        vol1 = self._volume_mm3(doc)
        stem = Path(file_path).stem
        target = paths.OUTPUT_DIR() / "models" / f"{stem}_parametrik.SLDPRT"
        if target.exists():
            target = target.with_name(f"{stem}_parametrik_{time.strftime('%H%M%S')}.SLDPRT")
        saved = ""
        with contextlib.suppress(Exception):
            saved = self._save_doc(doc, str(target))
        diff = round(100 * (vol1 - vol0) / vol0, 3) if vol0 else None
        return {"ok": True, "kind": p["kind"], "kind_tr": step_rebuild.KIND_TR[p["kind"]], "why": p["why"],
                "method": method, "notes": [n for n in notes if n], "length_mm": p.get("length"),
                "section": p.get("section"), "volume_original_mm3": round(vol0, 1), "volume_new_mm3": round(vol1, 1),
                "volume_diff_pct": diff, "volume_match": diff is not None and abs(diff) <= 0.5, "saved_as": saved}

    # ------------------------------------------------------------------ montaj / çok gövdeli / açık belge
    def _plan_body(self, body, prefer: str) -> dict:
        faces = self._dump_faces(body)
        try:
            p = step_rebuild.plan({"bodies": 1, "faces": faces, "bbox": _v(qi(body, "IBody2").GetBodyBox())})
        except Exception as e:  # noqa: BLE001
            p = {"kind": "complex", "why": f"geometri çözümlenemedi ({e})"}
        if prefer in ("sheet", "extrude") and p["kind"] in ("profile", "plate", "prismatic", "sheet"):
            p["kind"] = "sheet" if prefer == "sheet" else "prismatic"
        if prefer == "featureworks":
            p = {"kind": "complex", "why": "istek üzerine yüz tanıma"}
        return p

    def _body_to_part(self, body) -> tuple[str, list]:
        """Karmaşık gövde: yeni parçaya alınan gövde olarak kopyalanır, FeatureWorks ile özellik tanınır (konum aynı)."""
        sw = self._app()
        tpl = m(sw, "GetUserPreferenceStringValue", 8)  # varsayılan parça şablonu
        doc = qi(sw.NewDocument(tpl, 0, 0, 0), "IModelDoc2")
        if doc is None or qi(doc, "IPartDoc").CreateFeatureFromBody3(qi(body, "IBody2").Copy(), False, 0) is None:
            raise SwError("gövde yeni parçaya kopyalanamadı")
        try:
            fw = self._featureworks()
            fw.SetAdvancedOptions(1 | 2 | 4)
            n = int(fw.RecognizeFeatureAutomatic(1 | 2 | 4 | 8 | 16 | 32))
            if n and fw.CreateFeatures(2):
                return f"FeatureWorks yüz tanıma ({n} özellik)", []
            return "alınan gövde olarak kaldı", ["özellik tanınamadı"]
        except Exception as e:  # noqa: BLE001
            return "alınan gövde olarak kaldı", [f"FeatureWorks: {e}"]

    def _rebuild_many(self, src, stem: str, prefer: str = "auto", close_src: bool = False) -> dict:
        """Montajdaki her bileşenin (ya da çok gövdeli parçadaki her gövdenin) gövdesini tanır, türüne göre sıfırdan kurar;
        aynı planı veren gövdeler tek SLDPRT olur; bileşenler eski konumlarına yerleştirilip yeni montaj kaydedilir."""
        import pythoncom
        from win32com.client import VARIANT
        sw = self._app()
        src_title = m(src, "GetTitle")
        items = []  # (kaynak anahtarı, gövde, bileşen dönüşümü, etiket)
        notes: list[str] = []
        if m(src, "GetType") == 2:
            for c in qi(src, "IAssemblyDoc").GetComponents(False) or ():
                c = qi(c, "IComponent2")
                if c.IsSuppressed():
                    continue
                if c.GetChildren():
                    continue
                md = c.GetModelDoc2()
                if md is None:
                    notes.append(f"{c.Name2}: bileşen yüklenemedi (bastırılmış ya da hafif)")
                    continue
                md = qi(md, "IModelDoc2")
                if m(md, "GetType") != 1:
                    continue
                arr = list(c.Transform2.ArrayData) if c.Transform2 is not None else None
                key = c.GetPathName() or m(md, "GetTitle")
                label = os.path.splitext(m(md, "GetTitle"))[0]
                for bi, b in enumerate(qi(md, "IPartDoc").GetBodies2(0, True) or ()):
                    items.append(((key, bi), qi(b, "IBody2"), arr, label if bi == 0 else f"{label}_G{bi + 1}"))
        else:
            for bi, b in enumerate(qi(src, "IPartDoc").GetBodies2(0, True) or ()):
                items.append((("", bi), qi(b, "IBody2"), None, f"{stem}_G{bi + 1}"))
        if not items:
            raise SwError("Belgede katı gövde bulunamadı")
        out_dir = paths.OUTPUT_DIR() / "models" / f"{stem}_parametrik"
        if out_dir.exists():
            out_dir = out_dir.with_name(f"{stem}_parametrik_{time.strftime('%H%M%S')}")
        out_dir.mkdir(parents=True, exist_ok=True)
        plans: dict = {}   # kaynak gövde -> plan
        built: dict = {}   # plan anahtarı -> kurulan parça
        kinds: dict[str, int] = {}
        names: set[str] = set()
        for key, body, _, label in items:
            if key in plans:
                continue
            p = self._plan_body(body, prefer)
            p["_vol0"] = self._body_volume(body)
            p["_box"] = _v(body.GetBodyBox())
            plans[key] = p
            pk = step_rebuild.spec_key(p) if p["kind"] != "complex" else f"complex:{key}"
            p["_pk"] = pk
            if pk in built:
                continue
            nm = "".join(ch if ch.isalnum() or ch in "-_ " else "_" for ch in label).strip() or "Parca"
            while nm.lower() in names:
                nm += "_"
            names.add(nm.lower())
            try:
                if p["kind"] == "complex":
                    method, nts = self._body_to_part(body)
                    place, weld = {"M": [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "t": [0.0, 0.0, 0.0]}, False
                else:
                    method, nts, place = self._build_plan(p, assembly=True)
                    weld = place is p.get("place_weldment")
                doc = self._doc()
                path = self._save_doc(doc, str(out_dir / f"{nm}.SLDPRT"))
                vol1 = self._volume_mm3(doc)
                self._close(doc)
                built[pk] = {"path": path, "weld": weld, "kind": p["kind"], "method": method, "vol": vol1, "name": nm}
                notes += [f"{nm}: {n}" for n in nts if n]
            except Exception as e:  # noqa: BLE001
                notes.append(f"{label}: kurulamadı ({e})")
                with contextlib.suppress(Exception):
                    if self._active() is not None and m(self._doc(), "GetTitle") != src_title:
                        self._close(self._doc())
        # yeni montaj: her kaynak bileşen eski konumunda
        mu = qi(sw.GetMathUtility(), "IMathUtility")
        tpl = m(sw, "GetUserPreferenceStringValue", 9)
        adoc = qi(sw.NewDocument(tpl, 0, 0, 0), "IModelDoc2")
        asm = qi(adoc, "IAssemblyDoc")
        opened = {}
        misplaced, count, v0, v1 = [], 0, 0.0, 0.0
        for key, body, arr, label in items:
            p = plans[key]
            b = built.get(p["_pk"])
            if b is None:
                continue
            if b["path"] not in opened:
                with contextlib.suppress(Exception):
                    opened[b["path"]] = self._open_file(b["path"])
            place = p.get("place_weldment") if b["weld"] else p.get("place")
            if p["kind"] != "complex" and not place:
                notes.append(f"{label}: yerleşim bilgisi yok")
                continue
            comp = asm.AddComponent5(b["path"], 0, "", False, "", 0, 0, 0)
            if comp is None:
                notes.append(f"{label}: bileşen eklenemedi")
                continue
            comp = qi(comp, "IComponent2")
            data = step_rebuild.compose(arr, place)
            comp.Transform2 = mu.CreateTransform(VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, data))
            with contextlib.suppress(Exception):
                comp.Select4(False, None, False)
                asm.FixComponent()
            count += 1
            kinds[b["kind"]] = kinds.get(b["kind"], 0) + 1
            v0 += p["_vol0"]
            v1 += b["vol"]
            with contextlib.suppress(Exception):  # konum doğrulaması: kaynak gövde kutusu ile yeni bileşen kutusu
                bx = p["_box"]
                corners = [[x, y, z] for x in (bx[0], bx[3]) for y in (bx[1], bx[4]) for z in (bx[2], bx[5])]
                cs = [step_rebuild.apply(arr, q) for q in corners] if arr else corners
                ob = [min(q[i] for q in cs) for i in range(3)] + [max(q[i] for q in cs) for i in range(3)]
                nb = _v(comp.GetBox(False, False))
                size = max(ob[3] - ob[0], ob[4] - ob[1], ob[5] - ob[2])
                if max(abs(a - c) for a, c in zip(ob, nb)) > 2 + 0.02 * size:
                    misplaced.append(label)
        adoc.ClearSelection2(True)
        adoc.EditRebuild3()
        target = out_dir / f"{stem}_parametrik.SLDASM"
        saved = ""
        try:
            saved = self._save_doc(adoc, str(target))
        except Exception as e:  # noqa: BLE001
            notes.append(f"montaj kaydedilemedi: {e}")
        for d, was in opened.values():
            if was:
                self._close(d)
        if close_src:
            with contextlib.suppress(Exception):
                sw.CloseDoc(src_title)
        with contextlib.suppress(Exception):
            adoc.ViewZoomtofit2()
        diff = round(100 * (v1 - v0) / v0, 3) if v0 else None
        return {"ok": count > 0, "assembly": True, "instances": len(items), "placed": count, "unique": len(built),
                "kinds": kinds, "parts": [{"name": b["name"], "kind": b["kind"], "method": b["method"], "file": b["path"]}
                                          for b in built.values()][:200],
                "volume_original_mm3": round(v0, 1), "volume_new_mm3": round(v1, 1), "volume_diff_pct": diff,
                "misplaced": misplaced, "notes": notes[:60], "saved_as": saved, "folder": str(out_dir),
                "error": "" if count else "hiçbir bileşen kurulamadı"}

    def t_rebuild_assembly(self, file_path: str = "", prefer: str = "auto") -> dict:
        """Montaj STEP'ini (ya da SolidWorks'te açık montajı / çok gövdeli alınmış parçayı) parametrik hale getirir."""
        if file_path:
            return self.t_rebuild_from_step(file_path, prefer)
        doc = self._doc()
        stem = os.path.splitext(m(doc, "GetTitle"))[0]
        if m(doc, "GetType") == 1 and len(qi(doc, "IPartDoc").GetBodies2(0, True) or ()) == 1:
            return self.t_rebuild_open_part(prefer)
        return self._rebuild_many(doc, stem, prefer)

    def t_rebuild_open_part(self, prefer: str = "auto") -> dict:
        """SolidWorks'te açık, özellik ağacı olmayan (alınmış: STEP/IGES/X_T/Parasolid) tek gövdeli parçayı parametrik kurar."""
        doc = self._doc()
        if m(doc, "GetType") != 1:
            return self.t_rebuild_assembly("", prefer)
        path = m(doc, "GetPathName")
        stem = os.path.splitext(m(doc, "GetTitle"))[0]
        if path and os.path.exists(path) and not path.lower().endswith(".sldprt"):
            return self.t_rebuild_from_step(path, prefer, keep_source=True)
        return self._rebuild_many(doc, stem, prefer)


TOOL_SPECS_STEP = [
    {"name": "rebuild_from_step",
     "description": "STEP/IGES dosyasını PARAMETRİK MODELE ÇEVİR: parça türünü tanır (torna, profil, sac, levha, prizma) ve "
                    "türüne özgü komutlarla sıfırdan kurar (döndürme, kaynaklı yapı/yapısal eleman, sac/büküm, uzatma); "
                    "sonunda hacmi orijinalle karşılaştırır. Tanınmayan karmaşık parçalarda FeatureWorks yüz tanımaya geçer. "
                    "Kullanıcı STEP verip parametrik/yeniden çizim/özellik ağacı isterse bunu kullan.",
     "parameters": {"type": "object", "properties": {
         "file_path": {"type": "string"},
         "prefer": {"type": "string", "enum": ["auto", "turned", "profile", "sheet", "extrude", "featureworks"],
                    "description": "kullanıcı türü söylediyse (ör. 'sac olarak') onu ver; yoksa auto"}},
        "required": ["file_path"]}},
    {"name": "rebuild_assembly",
     "description": "MONTAJI / ALINMIŞ GÖVDELERİ PARAMETRİK YAP: montaj STEP'ini ya da SolidWorks'te açık montajı (veya çok gövdeli "
                    "alınmış parçayı, IGES/X_T/Parasolid gövdelerini) parçalarına ayırır; her gövdeyi türüne göre (profil, sac, torna, "
                    "uzatma, karmaşıksa yüz tanıma) sıfırdan kurar, aynı parçaları tek dosya yapar ve montajı eski konumlarıyla "
                    "yeniden oluşturur. file_path boşsa SolidWorks'teki açık belge kullanılır.",
     "parameters": {"type": "object", "properties": {
         "file_path": {"type": "string", "description": "boş: açık belge"},
         "prefer": {"type": "string", "enum": ["auto", "sheet", "extrude", "featureworks"]}}}},
]


def install(bridge_cls, specs: list) -> None:
    for k, v in StepTools.__dict__.items():
        if callable(v) and not k.startswith("__"):
            setattr(bridge_cls, k, v)
    # STEP'ten parametrik yeniden kurma şimdilik kapalı (kararlı değil); config "features.step_rebuild": true açar
    from . import config
    if not config.get("features.step_rebuild", False):
        return
    names = {s["name"] for s in specs}
    specs.extend(s for s in TOOL_SPECS_STEP if s["name"] not in names)

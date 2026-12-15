"""Toplu işler ve üretim araçları: çoklu dışa aktarma, toplu teknik resim, özel özellik tablosu, proje kopyalama,
sac levha, kaynaklı konstrüksiyon, konfigürasyon ve delik desenleri.

Kapsam (scope) her toplu araçta aynıdır:
  "active"   -> yalnızca etkin belge
  "assembly" -> etkin montaj + içindeki tüm benzersiz parça/alt montaj dosyaları
  "folder"   -> `folder` içindeki SLDPRT/SLDASM (recursive=True ise alt klasörler de)
SwBridge'e `install()` ile eklenir; tüm metotlar SwBridge'in COM iş parçacığında çalışır.
"""
from __future__ import annotations

import contextlib
import glob
import json
import math
import os
import re
import time
from pathlib import Path

from . import paths
from .sw_tools import MM, SwError, m, nothing, qi

SW_DOC = {".sldprt": 1, ".sldasm": 2, ".slddrw": 3}
OPEN_SILENT = 1
SAVE_COPY = 2 | 1  # swSaveAsOptions_Copy | Silent
MODEL_FORMATS = {"step": ".step", "stp": ".step", "iges": ".igs", "igs": ".igs", "stl": ".stl", "parasolid": ".x_t",
                 "x_t": ".x_t", "3mf": ".3mf", "sat": ".sat", "jpg": ".jpg", "png": ".png", "edrw": ".eprt"}
DRAWING_FORMATS = {"pdf": ".pdf", "dwg": ".dwg", "dxf": ".dxf"}
PROFILE_ROOT_GLOB = r"C:\ProgramData\SOLIDWORKS\SOLIDWORKS 20*\weldment profiles"


def _safe(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]+', "_", str(name)).strip() or "dosya"


def _out_dir(output_dir: str, sub: str) -> Path:
    d = Path(output_dir) if output_dir else paths.OUTPUT_DIR() / sub / time.strftime("%Y%m%d_%H%M%S")
    d.mkdir(parents=True, exist_ok=True)
    return d



def snap_profile_size(size: str, sizes: list[str]) -> tuple[str, str]:
    """Kütüphanede olmayan ölçüyü (ör. '40 x 40 x 3') en yakın mevcut ölçüye çeker. SolidWorks olmayan ölçüyle
    InsertStructuralWeldment5 çağrısında takılabiliyor; bu yüzden çağrıdan önce doğrulanır."""
    norm = lambda t: [float(x) for x in re.findall(r"\d+(?:[.,]\d+)?", str(t).replace(",", "."))]  # noqa: E731
    want = norm(size)
    if not sizes or not want or any(norm(s) == want for s in sizes):
        return (next((s for s in sizes if norm(s) == want), size) if sizes else size), ""
    def dist(s):
        v = norm(s)
        return sum(abs(a - b) * (3 if i < 2 else 1) for i, (a, b) in enumerate(zip(v, want))) + 100 * abs(len(v) - len(want))
    best = min(sizes, key=dist)
    return best, f"'{size}' kütüphanede yok, en yakın '{best}' kullanıldı"

class NoDrawing(SwError):
    """Parçanın aynı adlı teknik resmi yok: hata değil, o biçim atlanır."""


class BatchTools:
    # ------------------------------------------------------------------ belge açma/kapama
    def _open_file(self, path: str):
        """Dosyayı sessiz açar. Dönüş: (doc, biz_mi_açtık)."""
        sw = self._app()
        path = os.path.abspath(path)
        d = sw.GetOpenDocumentByName(path)
        if d is not None:
            return qi(d, "IModelDoc2"), False
        typ = SW_DOC.get(os.path.splitext(path)[1].lower())
        if typ is None:
            raise SwError(f"Desteklenmeyen dosya: {path}")
        res = sw.OpenDoc6(path, typ, OPEN_SILENT, "", 0, 0)
        d = res[0] if isinstance(res, tuple) else res
        if d is None:
            raise SwError(f"Açılamadı: {path}")
        return qi(d, "IModelDoc2"), True

    def _close(self, doc):
        with contextlib.suppress(Exception):
            self._app().CloseDoc(m(doc, "GetTitle"))

    def _scope_files(self, scope: str = "assembly", folder: str = "", recursive: bool = False,
                     include_top: bool = True) -> list[str]:
        scope = (scope or "assembly").lower()
        if scope == "folder":
            if not folder or not os.path.isdir(folder):
                raise SwError(f"Klasör yok: {folder}")
            pat = "**/*" if recursive else "*"
            files = [f for ext in ("SLDPRT", "SLDASM") for f in glob.glob(os.path.join(folder, f"{pat}.{ext}"),
                                                                          recursive=recursive)]
            return sorted({os.path.abspath(f) for f in files if not os.path.basename(f).startswith("~$")})
        doc = self._doc(None)
        path = m(doc, "GetPathName")
        if not path:
            raise SwError("Etkin belge henüz kaydedilmemiş. Önce SolidWorks'te kaydedin (Dosya > Kaydet), sonra tekrar çalıştırın. (Ajan için: save_document)")
        if scope == "active" or m(doc, "GetType") != 2:
            return [path]
        files = []
        for c in self._components(doc, False):
            with contextlib.suppress(Exception):
                if c.GetSuppression2() == 0 or c.IsEnvelope():  # 0 = bastırılmış (hafif mod IsSuppressed'ta True görünür)
                    continue
            p = c.GetPathName()
            if p and p.lower() not in (x.lower() for x in files):
                files.append(p)
        return ([path] if include_top else []) + files

    def _props(self, doc, config: str = "") -> dict:
        cpm = doc.Extension.CustomPropertyManager(config)
        names = cpm.GetNames() or ()
        out = {}
        for n in names:
            r = cpm.Get6(n, False, "", "", False, False)
            # (ret, ValOut, ResolvedValOut, WasResolved, LinkToProperty) ya da benzeri
            vals = [x for x in (r if isinstance(r, tuple) else (r,)) if isinstance(x, str)]
            out[n] = vals[-1] if vals else ""
        return out

    def _name_from(self, pattern: str, path: str, doc) -> str:
        stem = os.path.splitext(os.path.basename(path))[0]
        if not pattern:
            return stem
        props = {k.lower(): v for k, v in self._props(doc).items()}
        return _safe(re.sub(r"\{([^}]+)\}", lambda mm: stem if mm.group(1).lower() in ("name", "ad")
                            else props.get(mm.group(1).lower(), ""), pattern)) or stem

    # ------------------------------------------------------------------ 1) toplu dışa aktarma
    def t_export_files(self, formats: list | str = "step", scope: str = "assembly", folder: str = "",
                       output_dir: str = "", recursive: bool = False, name_pattern: str = "",
                       sheet_metal_dxf: bool = True) -> dict:
        """Kapsamdaki parça/montajları istenen biçimlerde dışa aktarır. formats: step, iges, stl, parasolid, 3mf,
        pdf (aynı adlı teknik resimden), dxf (sac parçada açınım, değilse teknik resimden). name_pattern: '{ParcaNo}_{name}'."""
        fmts = self._formats(formats)
        files = self._scope_files(scope, folder, recursive)
        out = _out_dir(output_dir, "export")
        used: set[str] = set()
        done, errors = [], []
        for path in files:
            for r in self._convert(path, fmts, out, name_pattern, "active", False, True, sheet_metal_dxf, used):
                if r["status"] == "ok":
                    done.append(r["out"])
                elif r["status"] == "error":
                    errors.append(f"{os.path.basename(path)}" + (f" [{r['format']}]" if r.get("format") else "")
                                  + f": {r['note']}")
        return {"ok": bool(done), "count": len(done), "files": done[:200], "errors": errors[:50],
                "output_dir": str(out)}

    def _formats(self, formats) -> list[str]:
        fmts = [f.strip().lower().lstrip(".") for f in (formats.split(",") if isinstance(formats, str) else formats)]
        fmts = list(dict.fromkeys(f for f in fmts if f))
        bad = [f for f in fmts if f not in MODEL_FORMATS and f not in DRAWING_FORMATS]
        if bad or not fmts:
            raise SwError(f"Bilinmeyen biçim: {', '.join(bad) or '-'}. Desteklenen: "
                          f"{', '.join(sorted(set(MODEL_FORMATS) | set(DRAWING_FORMATS)))}")
        return fmts

    def t_convert_file(self, path: str, formats: list | str, output_dir: str, name_template: str = "{name}",
                       configs: str = "active", by_format: bool = False, overwrite: bool = False,
                       sheet_metal_dxf: bool = True, taken: list | None = None, drawing_in_list: bool = False) -> dict:
        """Tek dosyayı (parça, montaj ya da teknik resim) istenen biçimlere dönüştürür; toplu dönüştürücü
        penceresi bunu dosya dosya çağırır. Dönüş satırları: format, config, out, status (ok|skip|error), note.
        taken: bu toplu işte daha önce yazılan çıktılar (aynı ad gelirse _2 eklenir).
        drawing_in_list: aynı adlı teknik resim de listede; PDF/DWG/DXF ondan alınır, burada atlanır."""
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        fmts = self._formats(formats)
        rows = []
        if drawing_in_list:
            skip = [f for f in fmts if f in DRAWING_FORMATS and not (f == "dxf" and sheet_metal_dxf)]
            rows = [{"format": f, "status": "skip", "note": "teknik resmi listede, oradan alınıyor"} for f in skip]
            fmts = [f for f in fmts if f not in skip]
        if fmts:
            rows += self._convert(path, fmts, out, name_template, configs, by_format, overwrite, sheet_metal_dxf,
                                  {str(t).lower() for t in taken or ()})
        return {"ok": any(r["status"] == "ok" for r in rows), "rows": rows}

    def _convert(self, path: str, fmts: list[str], out: Path, template: str, configs: str, by_format: bool,
                 overwrite: bool, sm_dxf: bool, used: set[str]) -> list[dict]:
        from .batch_ui import name_for, unique_target
        is_drw = os.path.splitext(path)[1].lower() == ".slddrw"
        rows: list[dict] = []
        usable = [f for f in fmts if not is_drw or f in DRAWING_FORMATS]
        for f in fmts:
            if f not in usable:
                rows.append({"format": f, "status": "skip", "note": "teknik resimden yalnız PDF, DWG ve DXF alınır"})
        if not usable:
            return rows
        sw = self._app()
        was_open = sw.GetOpenDocumentByName(os.path.abspath(path)) is not None
        was_visible = False
        if was_open:
            with contextlib.suppress(Exception):
                was_visible = bool(qi(sw.GetOpenDocumentByName(os.path.abspath(path)), "IModelDoc2").Visible)
        active = self._active()
        try:
            doc, _opened = self._open_file(path)
        except SwError as e:
            return rows + [{"format": f, "status": "error", "note": str(e)} for f in usable]
        try:
            doc = self._activate(doc)  # STL/3MF gibi bazı dışa aktarıcılar etkin belgeyi yazar
            cfgs: list[str] = [""]
            orig_cfg = ""
            if not is_drw:
                with contextlib.suppress(Exception):
                    orig_cfg = doc.ConfigurationManager.ActiveConfiguration.Name
                cfgs = [orig_cfg]
                if configs == "all":
                    cfgs = list(doc.GetConfigurationNames() or ()) or [orig_cfg]
            tmpl = template or "{name}"
            if len(cfgs) > 1 and "{config}" not in tmpl.lower():
                tmpl += "_{config}"
            base_props = self._props(doc, "")
            try:
                for cfg in cfgs:
                    if cfg and cfg != orig_cfg or len(cfgs) > 1:
                        doc.ShowConfiguration2(str(cfg))
                    props = {**base_props, **(self._props(doc, cfg) if cfg else {})}
                    base = name_for(tmpl, path, cfg, props)
                    for f in usable:
                        ext = MODEL_FORMATS.get(f) or DRAWING_FORMATS[f]
                        if f == "edrw" and m(doc, "GetType") == 2:
                            ext = ".easm"
                        d = out / f.upper() if by_format else out
                        d.mkdir(parents=True, exist_ok=True)
                        target = unique_target(d / f"{base}{ext}", used)
                        row = {"format": f, "config": cfg if len(cfgs) > 1 else ""}
                        if target.exists() and not overwrite:
                            rows.append({**row, "out": str(target), "status": "skip", "note": "zaten var"})
                            continue
                        try:
                            res = self._export_target(doc, path, f, target, sm_dxf)
                            rows.append({**row, "out": res[0], "status": "ok",
                                         "note": f"{len(res)} dosya" if len(res) > 1 else ""})
                        except NoDrawing as e:
                            rows.append({**row, "status": "skip", "note": str(e)})
                        except SwError as e:
                            rows.append({**row, "status": "error", "note": str(e)})
            finally:
                if len(cfgs) > 1 and orig_cfg:
                    with contextlib.suppress(Exception):
                        doc.ShowConfiguration2(orig_cfg)
        finally:
            if not was_visible and (active is None or m(doc, "GetPathName") != m(active, "GetPathName")):
                self._close(doc)  # biz açtıysak ya da montajın yüklediği parçaysa yalnız penceresi kapanır
            if active is not None:
                with contextlib.suppress(Exception):
                    self._activate(active)
        return rows

    def _export_target(self, doc, path: str, fmt: str, target: Path, sm_dxf: bool) -> list[str]:
        typ = m(doc, "GetType")
        if fmt in MODEL_FORMATS:
            before = set(target.parent.iterdir())
            if target.exists():
                target.unlink()
            err = doc.SaveAs3(str(target), 0, SAVE_COPY)
            if target.exists():
                return [str(target)]
            # montajda STL/3MF bileşen başına ayrı dosya yazabilir
            new = sorted(str(f) for f in set(target.parent.iterdir()) - before)
            if err == 0 and new:
                return new
            raise SwError(f"kaydedilemedi (kod {err})")
        if typ == 3:  # teknik resim belgesinin kendisi
            ddoc, opened = doc, False
        elif fmt == "dxf" and typ == 1 and sm_dxf and self._is_sheet_metal(doc):
            return [self._flat_dxf(doc, path, target)]
        else:
            drw = os.path.splitext(path)[0] + ".SLDDRW"
            if not os.path.exists(drw):
                raise NoDrawing("aynı adlı teknik resmi yok")
            ddoc, opened = self._open_file(drw)
        try:
            if target.exists():
                target.unlink()
            err = ddoc.SaveAs3(str(target), 0, SAVE_COPY)
            if err != 0 or not target.exists():
                raise SwError(f"teknik resim kaydedilemedi (kod {err})")
            return [str(target)]
        finally:
            if opened:
                self._close(ddoc)

    # ------------------------------------------------------------------ 2) toplu teknik resim
    def t_create_drawings(self, scope: str = "assembly", folder: str = "", sheet: str = "A3",
                          export_pdf: bool = True, merge_pdf: bool = True, recursive: bool = False,
                          skip_existing: bool = False) -> dict:
        """Kapsamdaki her parça (ve montaj) için teknik resim + PDF; istenirse tüm PDF'ler tek dosyada birleştirilir."""
        files = self._scope_files(scope, folder, recursive)
        active = self._active()
        made, pdfs, errors = [], [], []
        for path in files:
            drw = os.path.splitext(path)[0] + ".SLDDRW"
            if skip_existing and os.path.exists(drw):
                continue
            try:
                doc, opened = self._open_file(path)
                self._activate(doc)
                r = self.t_create_drawing(export_pdf=export_pdf, sheet=sheet)
                made.append(r["files"][0])
                pdfs.extend(f for f in r["files"] if f.lower().endswith(".pdf"))
                self._close(self._active())  # yeni teknik resmi kapat
                if opened:
                    self._close(doc)
            except Exception as e:  # noqa: BLE001
                errors.append(f"{os.path.basename(path)}: {e}")
        merged = None
        if merge_pdf and len(pdfs) > 1:
            with contextlib.suppress(Exception):
                from pypdf import PdfWriter
                w = PdfWriter()
                for p in pdfs:
                    w.append(p)
                merged = str(_out_dir("", "drawings") / "tum_teknik_resimler.pdf")
                with open(merged, "wb") as fh:
                    w.write(fh)
        if active is not None:
            with contextlib.suppress(Exception):
                self._activate(active)
        return {"ok": bool(made), "drawings": made, "pdfs": pdfs, "merged_pdf": merged, "errors": errors[:50]}

    # ------------------------------------------------------------------ 3) özel özellikler (toplu / Excel)
    def t_set_properties_bulk(self, properties: dict | None = None, scope: str = "assembly", folder: str = "",
                              recursive: bool = False, material: str = "") -> dict:
        """Kapsamdaki tüm dosyalara aynı özel özellikleri (ve istenirse parçalara malzeme) yazar.
        Değerde {name} dosya adı ile değiştirilir."""
        files = self._scope_files(scope, folder, recursive)
        changed, errors = [], []
        for path in files:
            try:
                doc, opened = self._open_file(path)
                stem = os.path.splitext(os.path.basename(path))[0]
                cpm = doc.Extension.CustomPropertyManager("")
                for k, v in (properties or {}).items():
                    cpm.Add3(str(k), 30, str(v).replace("{name}", stem), 2)
                if material and m(doc, "GetType") == 1:
                    part = qi(doc, "IPartDoc")
                    part.SetMaterialPropertyName2("", "SOLIDWORKS Materials", material)
                    got = part.GetMaterialPropertyName2("", "")
                    if not (got[0] if isinstance(got, tuple) else got):
                        raise SwError(f"malzeme bulunamadı: {material}")
                doc.Save3(1, 0, 0)
                changed.append(path)
                if opened:
                    self._close(doc)
            except Exception as e:  # noqa: BLE001
                errors.append(f"{os.path.basename(path)}: {e}")
        return {"ok": bool(changed), "changed": len(changed), "errors": errors[:50]}

    def t_properties_table(self, action: str = "export", scope: str = "assembly", folder: str = "",
                           file: str = "", recursive: bool = False) -> dict:
        """action=export: kapsamdaki dosyaların özel özelliklerini Excel'e yazar (Dosya sütunu + özellikler).
        action=import: aynı Excel'i okuyup değişen hücreleri dosyalara geri yazar (Excel'de toplu düzenleme)."""
        import openpyxl
        if action == "import":
            if not file or not os.path.exists(file):
                raise SwError("İçe aktarmak için Excel dosyası (file) gerekli")
            ws = openpyxl.load_workbook(file).active
            rows = list(ws.iter_rows(values_only=True))
            head = [str(h or "") for h in rows[0]]
            changed, errors = 0, []
            for r in rows[1:]:
                rec = {k: v for k, v in zip(head, r) if not k.startswith("[")}
                path = rec.pop("Dosya", None)
                if not path or not os.path.exists(path):
                    continue
                try:
                    doc, opened = self._open_file(path)
                    cur = self._props(doc)
                    cpm = doc.Extension.CustomPropertyManager("")
                    diff = {k: "" if v is None else str(v) for k, v in rec.items()
                            if k and ("" if v is None else str(v)) != cur.get(k, "")}
                    for k, v in diff.items():
                        cpm.Add3(k, 30, v, 2)
                    if diff:
                        doc.Save3(1, 0, 0)
                        changed += 1
                    if opened:
                        self._close(doc)
                except Exception as e:  # noqa: BLE001
                    errors.append(f"{os.path.basename(path)}: {e}")
            return {"ok": True, "files_changed": changed, "errors": errors[:50]}
        files = self._scope_files(scope, folder, recursive)
        data, keys = [], []
        for path in files:
            try:
                doc, opened = self._open_file(path)
                p = self._props(doc)
                info = {}
                if m(doc, "GetType") == 1:
                    with contextlib.suppress(Exception):
                        g = qi(doc, "IPartDoc").GetMaterialPropertyName2("", "")
                        info["Malzeme"] = (g[0] if isinstance(g, tuple) else g) or ""
                with contextlib.suppress(Exception):
                    mp = doc.Extension.CreateMassProperty()
                    info["Kütle (kg)"] = round(mp.Mass, 4)
                data.append((path, p, info))
                keys += [k for k in p if k not in keys]
                if opened:
                    self._close(doc)
            except Exception:  # noqa: BLE001
                continue
        out = Path(file) if file else _out_dir("", "properties") / "ozellikler.xlsx"
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Özellikler"
        info_keys = ["Malzeme", "Kütle (kg)"]
        ws.append(["Dosya", *keys, *[f"[{k}]" for k in info_keys]])  # köşeli parantezli sütunlar yalnız bilgi
        for path, p, info in data:
            ws.append([path, *[p.get(k, "") for k in keys], *[info.get(k, "") for k in info_keys]])
        ws.column_dimensions["A"].width = 60
        wb.save(out)
        return {"ok": True, "file": str(out), "files": len(data), "properties": keys,
                "hint": "Excel'de düzenleyip properties_table(action='import', file=...) ile geri yaz."}

    # ------------------------------------------------------------------ 4) proje kopyalama (pack and go)
    def t_copy_project(self, output_dir: str = "", prefix: str = "", suffix: str = "",
                       include_drawings: bool = True) -> dict:
        """Etkin montajı tüm parçaları ve (istenirse) aynı adlı teknik resimleriyle yeni klasöre kopyalar; dosya
        adlarına önek/sonek ekler ve kopyalardaki referansları yeni dosyalara bağlar (pack and go)."""
        import shutil
        doc = self._doc(None)
        if not m(doc, "GetPathName"):
            raise SwError("Önce belgeyi kaydedin")
        if m(doc, "GetSaveFlag"):
            doc.Save3(1, 0, 0)
        files = self._scope_files("assembly")
        if include_drawings:
            files += [d for f in list(files) for d in [os.path.splitext(f)[0] + ".SLDDRW"] if os.path.exists(d)]
        out = _out_dir(output_dir, "copies")
        mapping = {}
        for f in files:
            stem, ext = os.path.splitext(os.path.basename(f))
            mapping[f] = str(out / f"{prefix}{stem}{suffix}{ext}")
        if len(set(mapping.values())) != len(mapping):
            raise SwError("Farklı klasörlerde aynı adlı dosyalar var; önek/sonek ile ayırt edilemiyor")
        for src, dst in mapping.items():
            shutil.copy2(src, dst)
        sw = self._app()
        relinked = 0
        for src, dst in mapping.items():
            if not dst.lower().endswith((".sldasm", ".slddrw")):
                continue
            for old, new in mapping.items():
                if old != src and sw.ReplaceReferencedDocument(dst, old, new):
                    relinked += 1
        return {"ok": True, "output_dir": str(out), "count": len(mapping), "relinked_references": relinked,
                "files": [os.path.basename(v) for v in mapping.values()]}

    # ------------------------------------------------------------------ 5) sac levha
    def _is_sheet_metal(self, doc) -> bool:
        f = qi(doc.FirstFeature(), "IFeature")
        while f is not None:
            if m(f, "GetTypeName2") in ("SheetMetal", "SMBaseFlange"):
                return True
            f = qi(f.GetNextFeature(), "IFeature")
        return False

    def _flat_dxf(self, doc, path: str, target: Path) -> str:
        import pythoncom
        part = qi(doc, "IPartDoc")
        # 1: swExportToDWG_ExportSheetMetal; seçenek 1=geometri, 4=büküm çizgileri
        ok = part.ExportToDWG2(str(target), path, 1, True, pythoncom.Empty, False, False, 1 | 4, pythoncom.Empty)
        if not ok or not target.exists():
            raise SwError("açınım DXF'i yazılamadı")
        return str(target)

    def t_create_sheet_metal_part(self, profile: list | None = None, width_mm: float = 100, thickness_mm: float = 2,
                                  bend_radius_mm: float = 0, length_mm: float = 0, holes: list | None = None) -> dict:
        """Sac parça. profile: açık profil kenar uzunlukları ve açıları [{"length":50},{"length":100,"angle":90},...]
        (angle = bir önceki kenara göre büküm açısı, +sol/-sağ); profile yoksa length_mm x width_mm düz sac.
        width_mm: profil derinliği (ekstrüzyon). Sonra delik için add_hole/add_hole_pattern kullanılabilir."""
        self.t_new_part()
        doc = self._doc()
        t, r = float(thickness_mm) * MM, float(bend_radius_mm or thickness_mm) * MM
        sm = doc.SketchManager
        self.t_create_sketch(plane="Front" if profile else "Top")  # düz sac yatay (kalınlık Y'de)
        if profile:
            x = y = 0.0
            ang = 0.0
            for i, seg in enumerate(profile):
                ang += math.radians(float(seg.get("angle", 0) if i else 0))
                L = float(seg["length"]) * MM
                nx, ny = x + L * math.cos(ang), y + L * math.sin(ang)
                if sm.CreateLine(x, y, 0, nx, ny, 0) is None:
                    raise SwError("Profil çizilemedi")
                x, y = nx, ny
        else:
            L = float(length_mm or 200) * MM
            sm.CreateCornerRectangle(0, 0, 0, L, float(width_mm) * MM, 0)
        sm.InsertSketch(True)
        self._close_sketch_and_select(doc)
        depth = float(width_mm) * MM if profile else 0.01
        feat = doc.FeatureManager.InsertSheetMetalBaseFlange2(
            t, False, r, depth, 0, False, 0, 0, 0, nothing(), True, 2, 0, 0, 0.5, True, False, True, True)
        if feat is None:
            raise SwError("Sac taban flanşı oluşturulamadı (profil kapalı/açık ve ölçüleri kontrol edin)")
        doc.ShowNamedView2("*Isometric", 7)
        doc.ViewZoomtofit2()
        return {"ok": True, "feature": qi(feat, "IFeature").Name, "thickness_mm": thickness_mm,
                "bend_radius_mm": r / MM, "size_mm": self._doc_size_mm(doc),
                "hint": "Açınım DXF için export_files(formats='dxf', scope='active') (önce save_document)."}

    # ------------------------------------------------------------------ 6) kaynaklı konstrüksiyon
    def _profile_file(self, standard: str, profile: str) -> str:
        roots = sorted(glob.glob(PROFILE_ROOT_GLOB))
        if not roots:
            raise SwError("SolidWorks kaynaklı profil kütüphanesi bulunamadı")
        root = roots[-1]
        std = standard.lower()
        cand = glob.glob(os.path.join(root, std, "*.sldlfp"))
        if not cand:
            raise SwError(f"Standart yok: {standard}. Mevcut: {', '.join(os.listdir(root))}")
        low = profile.lower()
        hit = [c for c in cand if os.path.splitext(os.path.basename(c))[0].lower() == low] or \
              [c for c in cand if low in os.path.basename(c).lower()]
        if not hit:
            raise SwError(f"Profil yok: {profile}. {standard} içinde: "
                          f"{', '.join(os.path.splitext(os.path.basename(c))[0] for c in cand)}")
        return hit[0]

    def t_list_weldment_profiles(self, standard: str = "iso") -> dict:
        """Kaynaklı konstrüksiyon profil kütüphanesindeki profiller ve boyutlar."""
        roots = sorted(glob.glob(PROFILE_ROOT_GLOB))
        if not roots:
            raise SwError("Profil kütüphanesi yok")
        data_f = os.path.join(roots[-1], "weldment_profiles_data", "weldment_profiles_data.json")
        sizes = {}
        if os.path.exists(data_f):
            d = json.load(open(data_f, encoding="utf-8"))["weldment_profile_data"]
            sizes = {k: [x["size"] for x in v] for k, v in d.get(standard.lower(), {}).items()}
        return {"ok": True, "standard": standard, "profiles": sizes,
                "standards": [p for p in os.listdir(roots[-1]) if os.path.isdir(os.path.join(roots[-1], p))
                              and p != "weldment_profiles_data"]}

    def t_create_weldment_frame(self, lines: list, profile: str = "square tube", size: str = "40 x 40 x 4",
                                standard: str = "iso", groups: list | None = None) -> dict:
        """Kaynaklı çerçeve: 3B çizgilerden (mm) yapısal elemanlar. lines: [[[x1,y1,z1],[x2,y2,z2]], ...].
        Kutu çerçeve için 12 kenarı lines olarak ver. Kesim listesi: export_cut_list."""
        import pythoncom
        from win32com.client import VARIANT
        path = self._profile_file(standard, profile)
        size, size_note = snap_profile_size(size, self.t_list_weldment_profiles(standard).get("profiles", {}).get(
            os.path.splitext(os.path.basename(path))[0].lower(), []))
        self.t_new_part()
        doc = self._doc()
        sm = doc.SketchManager
        sm.Insert3DSketch(True)
        sm.AddToDB = True
        segs = []
        for ln in lines:
            (a, b) = ln
            s = sm.CreateLine(*(float(v) * MM for v in a), *(float(v) * MM for v in b))
            if s is None:
                raise SwError(f"Çizgi çizilemedi: {ln}")
            segs.append(qi(s, "ISketchSegment"))
        sm.AddToDB = False
        sm.Insert3DSketch(True)
        fm = doc.FeatureManager
        with contextlib.suppress(Exception):
            fm.InsertWeldmentFeature()
        def group(ss):
            g = qi(fm.CreateStructuralMemberGroup(), "IStructuralMemberGroup")
            g.Segments = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, [s._oleobj_ for s in ss])
            if len(ss) > 1:
                with contextlib.suppress(Exception):
                    g.ApplyCornerTreatment = True
                    g.CornerTreatmentType = 1  # uç gönye (45°)
            return g

        def disp(gs):
            return VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, [g._oleobj_ for g in gs])
        # önce tek grup (köşe birleşimleri otomatik); üçlü düğümlerde SolidWorks reddederse her çizgi ayrı grup
        if groups:  # çağıran gruplamayı biliyor (ör. kapalı döngü + ayrı ayaklar): köşe işlemi grup içinde
            feat = fm.InsertStructuralWeldment5(path, 1, True, disp([group([segs[i] for i in g]) for g in groups]), size)
        else:
            feat = fm.InsertStructuralWeldment5(path, 1, True, disp([group(segs)]), size)
        if feat is None:
            feat = fm.InsertStructuralWeldment5(path, 1, True, disp([group([s]) for s in segs]), size)
        if feat is None:
            raise SwError(f"Yapısal eleman oluşturulamadı ({profile} {size}). Boyutlar: list_weldment_profiles")
        doc.EditRebuild3()
        with contextlib.suppress(Exception):
            qi(doc, "IPartDoc")
            doc.Extension.Rebuild(1)
        doc.ShowNamedView2("*Isometric", 7)
        doc.ViewZoomtofit2()
        return {"ok": True, "members": len(segs), "profile": f"{standard}/{profile} {size}", "size_note": size_note,
                "size_mm": self._doc_size_mm(doc)}

    def t_export_cut_list(self, output_dir: str = "") -> dict:
        """Kaynaklı parçanın kesim listesini (profil, boy, adet) Excel + CSV olarak kaydeder."""
        import openpyxl
        doc = self._doc()
        with contextlib.suppress(Exception):
            qi(doc, "IPartDoc")
        rows = []
        f = qi(doc.FirstFeature(), "IFeature")
        while f is not None:
            if m(f, "GetTypeName2") == "SolidBodyFolder":
                with contextlib.suppress(Exception):
                    qi(f.GetSpecificFeature2(), "IBodyFolder").UpdateCutList()
            sub = qi(f.GetFirstSubFeature(), "IFeature")
            while sub is not None:
                if m(sub, "GetTypeName2") == "CutListFolder":
                    bf = qi(sub.GetSpecificFeature2(), "IBodyFolder")
                    cnt = bf.GetBodyCount()
                    p = {}
                    with contextlib.suppress(Exception):
                        cpm = sub.CustomPropertyManager
                        for n in cpm.GetNames() or ():
                            r = cpm.Get6(n, False, "", "", False, False)
                            vals = [x for x in (r if isinstance(r, tuple) else (r,)) if isinstance(x, str)]
                            p[n] = vals[-1] if vals else ""
                    lp = {k.lower(): v for k, v in p.items()}

                    def pick(*keys):
                        return next((lp[k] for k in keys if lp.get(k)), "")
                    if cnt:  # özellik adları SolidWorks diline göre değişir (LENGTH/UZUNLUK ...)
                        rows.append({"Eleman": sub.Name, "Adet": cnt,
                                     "Açıklama": pick("description", "tanım", "açıklama"),
                                     "Boy (mm)": pick("length", "uzunluk"),
                                     "Malzeme": pick("material", "malzeme"),
                                     "Açı1": pick("angle1", "açi1", "açı1"), "Açı2": pick("angle2", "açi2", "açı2")})
                sub = qi(sub.GetNextSubFeature(), "IFeature")
            f = qi(f.GetNextFeature(), "IFeature")
        if not rows:
            raise SwError("Kesim listesi bulunamadı (kaynaklı parça değil ya da liste güncel değil)")
        out = _out_dir(output_dir, "cutlist")
        stem = _safe(os.path.splitext(m(doc, "GetTitle"))[0])
        xlsx = out / f"{stem}_kesim_listesi.xlsx"
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(list(rows[0]))
        for r in rows:
            ws.append(list(r.values()))
        wb.save(xlsx)
        return {"ok": True, "rows": rows, "file": str(xlsx)}

    # ------------------------------------------------------------------ 7) konfigürasyonlar
    def t_list_configurations(self) -> dict:
        doc = self._doc(None)
        names = list(doc.GetConfigurationNames() or ())
        active = qi(doc.GetActiveConfiguration(), "IConfiguration")
        return {"ok": True, "configurations": names, "active": active.Name if active else None}

    def t_add_configuration(self, name: str, values: dict | None = None, suppress: list | None = None) -> dict:
        """Yeni konfigürasyon ekler ve etkin yapar. values: {ölçü adı 'D1@Çizim1' : mm} yalnızca bu konfigürasyonda
        değişir; suppress: bu konfigürasyonda bastırılacak özellik adları."""
        import pythoncom
        from win32com.client import VARIANT
        doc = self._doc(None)
        for dim_name in values or {}:
            if doc.Parameter(dim_name) is None:
                raise SwError(f"Ölçü yok: {dim_name}. Ölçü adları için list_dimensions")
        cm = doc.ConfigurationManager
        cfg = cm.AddConfiguration2(str(name), "", "", 0, "", "", True)
        if cfg is None:
            raise SwError(f"Konfigürasyon eklenemedi: {name}")
        doc.ShowConfiguration2(str(name))
        arr = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_BSTR, [str(name)])
        set_ = []
        for dim_name, val in (values or {}).items():
            d = doc.Parameter(dim_name)
            if d is None:
                raise SwError(f"Ölçü yok: {dim_name} (list_dimensions)")
            qi(d, "IDimension").SetSystemValue3(float(val) * MM, 3, arr)  # 3 = yalnız belirtilen konfigürasyon
            set_.append(dim_name)
        for fname in suppress or ():
            if not doc.Extension.SelectByID2(fname, "BODYFEATURE", 0, 0, 0, False, 0, nothing(), 0):
                raise SwError(f"Özellik yok: {fname}")
            doc.EditSuppress2()
        doc.ClearSelection2(True)
        doc.ForceRebuild3(False)
        return {"ok": True, "configuration": name, "values_set": set_, "suppressed": list(suppress or ()),
                "size_mm": self._doc_size_mm(doc)}

    # ------------------------------------------------------------------ konfigürasyon tablosu (Design Table)
    def _cfg_arr(self, names):
        import pythoncom
        from win32com.client import VARIANT
        return VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_BSTR, [str(n) for n in names])

    def _cfg_feat(self, doc, name: str):
        for iface in ("IPartDoc", "IAssemblyDoc"):
            with contextlib.suppress(Exception):
                f = qi(doc, iface).FeatureByName(str(name))
                if f is not None:
                    return f
        return None

    def _cfg_feature_list(self, doc) -> list[str]:
        out, f = [], qi(doc.FirstFeature(), "IFeature")
        skip = {"OriginProfileFeature", "RefPlane", "MaterialFolder", "SensorFolder", "DocsFolder", "DetailCabinet",
                "HistoryFolder", "SelectionSetFolder", "EqnFolder", "CommentsFolder", "FavoriteFolder", "SolidBodyFolder",
                "SurfaceBodyFolder", "InkMarkupFolder", "MateGroup", "EnvFolder", "BlockFolder", "LiveSectionFolder"}
        while f is not None:
            with contextlib.suppress(Exception):
                if f.GetTypeName2() not in skip and not f.GetTypeName2().endswith("Folder"):
                    out.append(f.Name)
            f = qi(f.GetNextFeature(), "IFeature")
        return out

    def t_config_table_read(self, columns: list | None = None, include_states: bool = True) -> dict:
        """Konfigürasyon × parametre tablosu (Excel açmadan). columns verilmezse tüm ölçüler; unsur durumları
        yalnız konfigürasyonlar arasında farklıysa ('$DURUM@Unsur')."""
        from . import design_table as DT
        doc = self._doc(None)
        cfgs = [str(c) for c in doc.GetConfigurationNames() or ()]
        active = str(qi(doc.GetActiveConfiguration(), "IConfiguration").Name)
        arr = self._cfg_arr(cfgs)
        if columns:
            cols = [str(c) for c in columns]
        else:
            cols = [d["name"] for d in self.t_list_dimensions()["dimensions"]][:80]
        values = {c: {} for c in cfgs}
        angular, missing, feats = [], [], {}
        for col in list(cols):
            if DT.is_state(col):
                continue
            d = doc.Parameter(col)
            if d is None:
                missing.append(col)
                continue
            d = qi(d, "IDimension")
            with contextlib.suppress(Exception):
                if int(d.GetType()) == 3:
                    angular.append(col)
            got = d.GetValue3(3, arr) or ()  # 3 = belirtilen konfigürasyonlar
            for cfg, v in zip(cfgs, got):
                values[cfg][col] = round(float(v), 6)
            dd = col.split("@", 1)
            feats[col] = dd[1] if len(dd) > 1 else ""
        cols = [c for c in cols if c not in missing]
        linked = {}  # denklemle sürülen ölçü: konfigürasyona özel değer yazılamaz (değişkenden değişir)
        with contextlib.suppress(Exception):
            for e in self.t_list_equations()["equations"]:
                mt = re.match(r'\s*"([^"]+)"\s*=\s*(.+)$', e.get("equation") or "")
                if mt and not e.get("global_variable"):
                    linked[mt.group(1).lower()] = mt.group(2).strip()
        driven = {c: linked[c.lower()] for c in cols if c.lower() in linked}
        if include_states:
            wanted = {DT.state_feature(c) for c in cols if DT.is_state(c)}
            for fname in self._cfg_feature_list(doc) if not columns else wanted:
                ft = self._cfg_feat(doc, fname)
                if ft is None:
                    continue
                st = [bool(x) for x in (qi(ft, "IFeature").IsSuppressed2(3, arr) or ())]
                if len(st) != len(cfgs) or (not columns and len(set(st)) < 2):
                    continue
                col = DT.STATE_PREFIX + fname
                if col not in cols:
                    cols.append(col)
                for cfg, v in zip(cfgs, st):
                    values[cfg][col] = "B" if v else "Ç"
        sw_table = None
        dt = None
        with contextlib.suppress(Exception):
            dt = doc.GetDesignTable()
        if dt is not None:
            with contextlib.suppress(Exception):
                dt = qi(dt, "IDesignTable")
                if dt.Attach():
                    try:
                        nr, nc = int(dt.GetRowCount()), int(dt.GetColumnCount())
                        cells = [[str(dt.GetEntryText(r, c) or "") for c in range(nc + 1)] for r in range(min(nr + 1, 200))]
                        sw_table = {"exists": True, "cells": cells if any(any(r) for r in cells) else []}
                    finally:
                        dt.Detach()
        return {"ok": True, "doc": str(doc.GetTitle()), "path": str(doc.GetPathName() or ""), "configs": cfgs, "active": active,
                "columns": cols, "rows": [{"config": c, "values": values[c]} for c in cfgs], "angular": angular,
                "driven": driven, "features": feats, "missing": missing, "sw_table": sw_table}

    def t_config_table_write(self, columns: list, rows: list, delete: list | None = None, rebuild_all: bool = True) -> dict:
        """Tabloyu modele yazar: olmayan konfigürasyonu ekler, ölçüyü yalnız o konfigürasyonda değiştirir
        (SetValue3, belge birimi), '$DURUM@Unsur' sütunuyla bastırır/çözer. Hata olan konfigürasyonlar raporlanır."""
        from . import design_table as DT
        doc = self._doc(None)
        cur = self.t_config_table_read(columns=[c for c in columns], include_states=True)
        errs = DT.validate(columns, rows, set(cur["angular"]))
        if errs:
            raise SwError("Tablo hatalı: " + "; ".join(errs[:8]))
        old = {r["config"]: r["values"] for r in cur["rows"]}
        changes = DT.diff(old, {r["config"]: r.get("values") or {} for r in rows})
        drv = [f"{c} (= {cur['driven'][c]})" for c in {c for v in changes.values() for c in v} if c in cur["driven"]]
        if drv:
            raise SwError("Bu ölçüler bir denkleme/değişkene bağlı, konfigürasyona özel değer alamaz: " + ", ".join(drv)
                          + ". Değeri Global değişkenler bölümünden değiştirin ya da bağı kaldırın.")
        cm = doc.ConfigurationManager
        made, set_n, report = [], 0, []
        start_cfg = cur["active"]
        for cfg, vals in changes.items():
            if cfg not in old:
                if cm.AddConfiguration2(cfg, "", "", 0, "", "", True) is None:
                    report.append({"config": cfg, "status": "error", "note": "konfigürasyon eklenemedi"})
                    continue
                made.append(cfg)
            arr = self._cfg_arr([cfg])
            for col, v in vals.items():
                if v in (None, ""):
                    continue
                try:
                    if DT.is_state(col):
                        ft = self._cfg_feat(doc, DT.state_feature(col))
                        if ft is None:
                            raise SwError("unsur yok")
                        qi(ft, "IFeature").SetSuppression2(0 if DT.parse_state(v) else 2, 3, arr)
                    else:
                        d = doc.Parameter(col)
                        if d is None:
                            raise SwError("ölçü yok")
                        qi(d, "IDimension").SetValue3(DT.parse_number(v), 3, arr)
                    set_n += 1
                except Exception as e:  # noqa: BLE001
                    report.append({"config": cfg, "status": "error", "note": f"{col}: {e}"})
        removed = []
        for cfg in delete or ():
            if cfg == start_cfg:
                report.append({"config": cfg, "status": "error", "note": "etkin konfigürasyon silinemez"})
            elif doc.DeleteConfiguration2(str(cfg)):
                removed.append(cfg)
        # her değişen konfigürasyonu yeniden oluştur ve hata say (en son başlangıçtakine dön)
        checked = []
        for cfg in (list(changes) if rebuild_all else []):
            now = str(qi(doc.GetActiveConfiguration(), "IConfiguration").Name)
            if cfg in removed or (now != cfg and not doc.ShowConfiguration2(cfg)):
                continue
            doc.ForceRebuild3(False)
            n_err = 0
            with contextlib.suppress(Exception):
                f = qi(doc.FirstFeature(), "IFeature")
                while f is not None:
                    code, _warn = f.GetErrorCode2()
                    if code:
                        n_err += 1
                    f = qi(f.GetNextFeature(), "IFeature")
            checked.append({"config": cfg, "errors": n_err, "size_mm": self._doc_size_mm(doc)})
        doc.ShowConfiguration2(start_cfg)
        doc.ForceRebuild3(False)
        bad = [c for c in checked if c["errors"]]
        return {"ok": not any(r["status"] == "error" for r in report) and not bad, "created": made, "deleted": removed,
                "cells_set": set_n, "rebuilt": checked, "errors": report,
                "note": (f"{len(bad)} konfigürasyonda yeniden oluşturma hatası: " + ", ".join(c["config"] for c in bad)) if bad else ""}

    def t_config_table_export(self, path: str = "", columns: list | None = None, insert: bool = False) -> dict:
        """Tabloyu SolidWorks tasarım tablosu düzeninde Excel'e yazar; insert=True ise belgeye SolidWorks
        tasarım tablosu olarak ekler (InsertFamilyTableOpen, Excel gerekir)."""
        from . import design_table as DT
        doc = self._doc(None)
        t = self.t_config_table_read(columns=columns)
        if not path:
            base = Path(t["path"]).parent if t["path"] else paths.OUTPUT_DIR() / "tables"
            path = str(base / f"{Path(t['doc']).stem}_tasarim_tablosu.xlsx")
        p = DT.to_xlsx(path, t["doc"], t["columns"], t["rows"])
        inserted = False
        if insert:
            with contextlib.suppress(Exception):
                if doc.GetDesignTable() is not None:
                    raise SwError("Belgede zaten bir SolidWorks tasarım tablosu var; Excel dosyası yazıldı, eklenmedi")
            inserted = bool(doc.InsertFamilyTableOpen(str(p)))
            doc.ForceRebuild3(False)
            if not inserted:
                raise SwError("Tasarım tablosu eklenemedi (Excel yanıt vermedi olabilir); Excel dosyası yazıldı: " + str(p))
        return {"ok": True, "file": str(p), "inserted": inserted, "configs": len(t["rows"]), "columns": len(t["columns"])}

    def t_config_table_import(self, path: str, apply: bool = False) -> dict:
        """Excel tasarım tablosunu okur; apply=True ise modele yazar (config_table_write)."""
        from . import design_table as DT
        t = DT.from_xlsx(path)
        if not apply:
            return {"ok": True, **t}
        res = self.t_config_table_write(t["columns"], t["rows"])
        return {**res, "columns": t["columns"], "rows_read": len(t["rows"])}

    def t_activate_configuration(self, name: str) -> dict:
        doc = self._doc(None)
        if not doc.ShowConfiguration2(str(name)):
            raise SwError(f"Konfigürasyon yok: {name}. Mevcut: {', '.join(doc.GetConfigurationNames() or ())}")
        doc.ForceRebuild3(False)
        return {"ok": True, "active": name, "size_mm": self._doc_size_mm(doc)}

    # ------------------------------------------------------------------ 8) delik desenleri
    def t_add_hole_pattern(self, diameter_mm: float, face: str = "top", pattern: str = "grid", rows: int = 2,
                           cols: int = 2, pitch_x_mm: float = 0, pitch_y_mm: float = 0, count: int = 4,
                           pcd_mm: float = 0, start_angle_deg: float = 0, center_x_mm: float = 0,
                           center_y_mm: float = 0, depth_mm: float = 0, edge_margin_mm: float = 0) -> dict:
        """Bir yüze tek çizim + tek kesimle delik deseni. pattern=grid: rows x cols, aralıklar pitch (yoksa
        edge_margin_mm ile kenardan eşit dağıt); pattern=circle: count delik, pcd_mm çapında daire üzerinde.
        Konumlar yüz merkezine göre (center_x/y ile kaydırılır). depth_mm=0 -> boydan boya."""
        doc = self._doc()
        if self._sketch_active(doc):
            doc.SketchManager.InsertSketch(True)
        fc = self._face_by_side(doc, face)
        box = qi(fc["_obj"], "IFace2").GetBox()
        c = [(box[i] + box[i + 3]) / 2 for i in range(3)]
        axis = self.FACE_DIRS[face.lower()][0]
        c[axis] = fc["_pt"][axis]
        u, v = {1: (0, 2), 2: (0, 1), 0: (2, 1)}[axis]
        su, sv = {1: (1, -1), 2: (1, 1), 0: (-1, 1)}[axis]
        half_u, half_v = abs(box[u + 3] - box[u]) / 2 / MM, abs(box[v + 3] - box[v]) / 2 / MM
        offs = []
        if pattern == "circle":
            if pcd_mm <= 0:
                raise SwError("pattern=circle için pcd_mm (delik çemberi çapı) gerekli")
            offs = [(pcd_mm / 2 * math.cos(math.radians(start_angle_deg + i * 360 / count)),
                     pcd_mm / 2 * math.sin(math.radians(start_angle_deg + i * 360 / count))) for i in range(int(count))]
        else:
            rows, cols = int(rows), int(cols)
            px = ((2 * (half_u - edge_margin_mm)) / (cols - 1) if cols > 1 and edge_margin_mm else 0) or pitch_x_mm  # kenar payı verildiyse o belirler
            py = ((2 * (half_v - edge_margin_mm)) / (rows - 1) if rows > 1 and edge_margin_mm else 0) or pitch_y_mm
            if (cols > 1 and not px) or (rows > 1 and not py):
                raise SwError("grid için pitch_x_mm/pitch_y_mm ya da edge_margin_mm ver")
            offs = [((j - (cols - 1) / 2) * px, (i - (rows - 1) / 2) * py) for i in range(rows) for j in range(cols)]
        offs = [(x + center_x_mm, y + center_y_mm) for x, y in offs]
        r = diameter_mm / 2
        if any(abs(x) + r > half_u + 1e-6 or abs(y) + r > half_v + 1e-6 for x, y in offs):
            raise SwError(f"Desen yüzün dışına taşıyor (yüz yarı ölçüleri ±{half_u:.1f} x ±{half_v:.1f} mm)")
        doc.ClearSelection2(True)
        if not qi(fc["_obj"], "IEntity").Select4(False, nothing()):
            raise SwError(f"{face} yüzü seçilemedi")
        doc.SketchManager.InsertSketch(True)
        doc.SketchManager.AddToDB = True
        for x, y in offs:
            p = list(c)
            p[u] += su * x * MM
            p[v] += sv * y * MM
            sp = self._to_sketch(doc, p)
            if doc.SketchManager.CreateCircleByRadius(sp[0], sp[1], 0, r * MM) is None:
                raise SwError("Daire çizilemedi")
        doc.SketchManager.AddToDB = False
        res = self.t_extrude_cut(depth_mm=depth_mm or 10, through_all=not depth_mm)
        return {"ok": True, "holes": len(offs), "face": face, "feature": res.get("feature")}

    # ------------------------------------------------------------------ 9) dosya/klasör yardımcıları
    def t_list_files(self, folder: str, recursive: bool = False) -> dict:
        """Klasördeki SolidWorks dosyalarını listeler."""
        if not os.path.isdir(folder):
            raise SwError(f"Klasör yok: {folder}")
        pat = "**/*" if recursive else "*"
        out = sorted(f for ext in ("SLDPRT", "SLDASM", "SLDDRW", "STEP", "STP", "IGS")
                     for f in glob.glob(os.path.join(folder, f"{pat}.{ext}"), recursive=recursive))
        return {"ok": True, "count": len(out), "files": out[:300]}

    def t_list_scope_files(self, scope: str = "assembly", folder: str = "", recursive: bool = False) -> dict:
        """Kapsamdaki dosya yolları (etkin montaj + benzersiz bileşenleri ya da klasör)."""
        files = self._scope_files(scope, folder, recursive)
        counts: dict[str, int] = {}
        if scope == "assembly":  # her dosyanın montajdaki adedi (bastırılmamış örnekler, alt montajlar dahil)
            with contextlib.suppress(Exception):
                doc = self._doc(None)
                if m(doc, "GetType") == 2:
                    for c in self._components(doc, False):
                        with contextlib.suppress(Exception):
                            if c.GetSuppression2() == 0 or c.IsEnvelope() or c.ExcludeFromBOM:
                                continue
                            p = str(c.GetPathName() or "")
                            if p:
                                counts[p] = counts.get(p, 0) + 1
        return {"ok": True, "count": len(files), "files": files, "counts": counts}

    def t_list_open_documents(self) -> dict:
        sw = self._app()
        out = []
        d = sw.GetFirstDocument()
        while d is not None:
            dd = qi(d, "IModelDoc2")
            if dd.Visible:
                out.append({"title": m(dd, "GetTitle"), "path": m(dd, "GetPathName"), "type": m(dd, "GetType")})
            d = dd.GetNext()
        return {"ok": True, "documents": out}


_scope = {"scope": {"type": "string", "enum": ["active", "assembly", "folder"],
                    "description": "active=etkin belge, assembly=etkin montaj ve tüm parçaları, folder=klasördeki dosyalar"},
          "folder": {"type": "string"}, "recursive": {"type": "boolean"}}

TOOL_SPECS_BATCH: list[dict] = [
    {"name": "export_files", "description": "TOPLU DIŞA AKTARMA: etkin belge / montajdaki tüm parçalar / klasördeki dosyalar -> step, iges, stl, parasolid, 3mf, pdf, dwg, dxf (sac parçada açınım DXF). name_pattern ör. '{ParcaNo}_{name}'.",
     "parameters": {"type": "object", "properties": {"formats": {"type": "array", "items": {"type": "string"}},
                                                     **_scope, "output_dir": {"type": "string"},
                                                     "name_pattern": {"type": "string"}}, "required": ["formats"]}},
    {"name": "create_drawings", "description": "TOPLU TEKNİK RESİM: kapsamdaki her parça/montaj için teknik resim + PDF, PDF'leri tek dosyada birleştirir.",
     "parameters": {"type": "object", "properties": {**_scope, "sheet": {"type": "string", "enum": ["A4", "A3", "A2", "A1", "A0"]},
                                                     "export_pdf": {"type": "boolean"}, "merge_pdf": {"type": "boolean"},
                                                     "skip_existing": {"type": "boolean"}}}},
    {"name": "set_properties_bulk", "description": "TOPLU ÖZEL ÖZELLİK / MALZEME: kapsamdaki tüm dosyalara aynı özellikleri yazar (değerde {name} = dosya adı); material verilirse tüm parçalara o malzeme atanır.",
     "parameters": {"type": "object", "properties": {"properties": {"type": "object"}, "material": {"type": "string"}, **_scope}}},
    {"name": "properties_table", "description": "Özel özellikleri (+ malzeme, kütle) Excel'e aktar (action=export) ya da düzenlenmiş Excel'i dosyalara geri yaz (action=import, file).",
     "parameters": {"type": "object", "properties": {"action": {"type": "string", "enum": ["export", "import"]},
                                                     "file": {"type": "string"}, **_scope}}},
    {"name": "copy_project", "description": "PROJE KOPYALA (pack and go): etkin montajı parçaları ve teknik resimleriyle yeni klasöre kopyalar, adlara önek/sonek ekler.",
     "parameters": {"type": "object", "properties": {"output_dir": {"type": "string"}, "prefix": {"type": "string"},
                                                     "suffix": {"type": "string"}, "include_drawings": {"type": "boolean"}}}},
    {"name": "create_sheet_metal_part", "description": "SAC LEVHA: yeni sac parça. profile=[{length},{length,angle:90},...] açık profil (L, U, Z, kutu), width_mm derinlik; profile yoksa length_mm x width_mm düz sac. thickness_mm, bend_radius_mm.",
     "parameters": {"type": "object", "properties": {"profile": {"type": "array", "items": {"type": "object"}},
                                                     "width_mm": {"type": "number"}, "length_mm": {"type": "number"},
                                                     "thickness_mm": {"type": "number"}, "bend_radius_mm": {"type": "number"}}}},
    {"name": "list_weldment_profiles", "description": "Kaynaklı konstrüksiyon profil kütüphanesi (standart, profil, boyutlar).",
     "parameters": {"type": "object", "properties": {"standard": {"type": "string"}}}},
    {"name": "create_weldment_frame", "description": "KAYNAKLI ÇERÇEVE: 3B çizgilerden (mm) yapısal profil elemanları. lines=[[[x1,y1,z1],[x2,y2,z2]],...]; profile ör. 'square tube', size ör. '40 x 40 x 4', standard 'iso'.",
     "parameters": {"type": "object", "properties": {"lines": {"type": "array", "items": {"type": "array"}},
                                                     "profile": {"type": "string"}, "size": {"type": "string"},
                                                     "standard": {"type": "string"}}, "required": ["lines"]}},
    {"name": "export_cut_list", "description": "Kaynaklı parçanın kesim listesini (eleman, adet, boy, malzeme) Excel'e kaydeder.",
     "parameters": {"type": "object", "properties": {"output_dir": {"type": "string"}}}},
    {"name": "list_configurations", "description": "Etkin belgenin konfigürasyonları.", "parameters": {"type": "object", "properties": {}}},
    {"name": "add_configuration", "description": "Yeni konfigürasyon; values={'D1@Çizim1': mm} yalnızca bu konfigürasyonda değişir, suppress=[özellik adları].",
     "parameters": {"type": "object", "properties": {"name": {"type": "string"}, "values": {"type": "object"},
                                                     "suppress": {"type": "array", "items": {"type": "string"}}},
                    "required": ["name"]}},
    {"name": "config_table_read", "description": "KONFİGÜRASYON / TASARIM TABLOSU: her konfigürasyonda ölçü değerleri ve unsur durumları ($DURUM@Unsur) tablo olarak. columns verilmezse tüm ölçüler.",
     "parameters": {"type": "object", "properties": {"columns": {"type": "array", "items": {"type": "string"}},
                                                     "include_states": {"type": "boolean"}}}},
    {"name": "config_table_write", "description": "Tasarım tablosunu modele yazar: rows=[{config, values:{'D1@Çizim1': mm, '$DURUM@Kesme1': 'B'|'Ç'}}]; olmayan konfigürasyon eklenir, değer yalnız o konfigürasyonda değişir; her konfigürasyon yeniden oluşturulup hata sayılır. delete=[silinecek konfigürasyonlar].",
     "parameters": {"type": "object", "properties": {"columns": {"type": "array", "items": {"type": "string"}},
                                                     "rows": {"type": "array", "items": {"type": "object"}},
                                                     "delete": {"type": "array", "items": {"type": "string"}}},
                    "required": ["columns", "rows"]}},
    {"name": "config_table_export", "description": "Tasarım tablosunu Excel'e (SolidWorks düzeni) yazar; insert=true ise belgeye SolidWorks tasarım tablosu olarak ekler.",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "columns": {"type": "array", "items": {"type": "string"}},
                                                     "insert": {"type": "boolean"}}}},
    {"name": "config_table_import", "description": "Excel tasarım tablosunu okur; apply=true ise modele yazar.",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "apply": {"type": "boolean"}}, "required": ["path"]}},
    {"name": "activate_configuration", "description": "Konfigürasyonu etkin yapar.",
     "parameters": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}},
    {"name": "add_hole_pattern", "description": "DELİK DESENİ: yüze tek seferde ızgara (rows x cols, pitch_x/y ya da edge_margin_mm) ya da daire (count, pcd_mm) delik deseni. Konum yüz merkezine göre.",
     "parameters": {"type": "object", "properties": {
         "diameter_mm": {"type": "number"}, "face": {"type": "string", "enum": ["top", "bottom", "front", "back", "left", "right"]},
         "pattern": {"type": "string", "enum": ["grid", "circle"]}, "rows": {"type": "integer"}, "cols": {"type": "integer"},
         "pitch_x_mm": {"type": "number"}, "pitch_y_mm": {"type": "number"}, "edge_margin_mm": {"type": "number"},
         "count": {"type": "integer"}, "pcd_mm": {"type": "number"}, "start_angle_deg": {"type": "number"},
         "center_x_mm": {"type": "number"}, "center_y_mm": {"type": "number"}, "depth_mm": {"type": "number"}},
         "required": ["diameter_mm"]}},
    {"name": "list_files", "description": "Klasördeki SolidWorks/STEP dosyalarını listeler.",
     "parameters": {"type": "object", "properties": {"folder": {"type": "string"}, "recursive": {"type": "boolean"}},
                    "required": ["folder"]}},
    {"name": "list_open_documents", "description": "SolidWorks'te açık belgeler.", "parameters": {"type": "object", "properties": {}}},
]


def install(bridge_cls, specs: list) -> None:
    for k, v in BatchTools.__dict__.items():
        if callable(v) and not k.startswith("__"):
            setattr(bridge_cls, k, v)
    names = {s["name"] for s in specs}
    specs.extend(s for s in TOOL_SPECS_BATCH if s["name"] not in names)

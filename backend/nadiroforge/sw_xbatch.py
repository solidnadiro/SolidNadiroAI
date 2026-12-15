"""Pencereli toplu araçların dosya başına işleri (Faz 3 modülleri).

Her araç aynı imzayı taşır: `t_<ad>(path, output_dir, options, qty, taken)` -> {"ok", "rows": [...]}.
Satır: name, config, status (ok|skip|error), note, out (yazılan dosya) ve araca özel veri alanları (rapor için).
Pencere tarafı (server `/api/batch/run/<araç>`) dosyaları sırayla çağırır; rapor/birleştirme işini
`batch_jobs.finish_*` yapar. SwBridge'e `install()` ile eklenir; COM iş parçacığında çalışır.
"""
from __future__ import annotations

import contextlib
import os
import re
from pathlib import Path

from .sw_tools import SwError, m, qi

# Kesim listesi özellikleri: İngilizce ve Türkçe SolidWorks adları
CUT_KEYS = {
    "length": ("bounding box length", "sınırlandırma kutusu uzunluğu"),
    "width": ("bounding box width", "sınırlandırma kutusu genişliği"),
    "thickness": ("sheet metal thickness", "sac levha kalınlığı"),
    "area": ("bounding box area", "sınırlandırma kutusu alanı"),
    "cut_outer": ("cutting length-outer", "kesme uzunluğu-dış"),
    "cut_inner": ("cutting length-inner", "kesme uzunluğu-iç"),
    "cutouts": ("cut outs", "kesilmişler"),
    "bends": ("bends", "bükümler"),
    "bend_radius": ("bend radius", "büküm yarıçapı"),
    "material": ("material", "malzeme"),
    "description": ("description", "tanım"),
}

# ExportToDWG2 sac seçenekleri (bit maskesi)
SM_GEOMETRY, SM_HIDDEN, SM_BENDLINES, SM_SKETCHES, SM_MERGE, SM_LIBRARY, SM_FORMING = 1, 2, 4, 8, 16, 32, 64


def _num(v) -> float | None:
    try:
        return float(str(v).replace(",", ".").split()[0])
    except (ValueError, IndexError):
        return None


def fmt_mm(v) -> str:
    """2.0 -> '2', 1.5 -> '1.5' (dosya ve klasör adları için)."""
    if v is None:
        return ""
    return f"{float(v):.2f}".rstrip("0").rstrip(".")


def stock_cylinder(dims: list[float], faces: list[tuple[int, float]] | None) -> tuple[int, float] | None:
    """Silindirik ham malzeme: (eksen, çap). faces None ise zorla (enine iki ölçüsü en yakın eksen);
    liste ise yalnız eksene paralel ve dış çapı kutuya oturan bir silindirik yüz varsa."""
    def other(i):
        return [dims[k] for k in range(3) if k != i]
    if faces is None:
        i = min(range(3), key=lambda k: abs(other(k)[0] - other(k)[1]))
        return i, max(other(i))
    for i, d in sorted(faces, key=lambda t: -t[1]):
        a, b = other(i)
        if abs(a - b) <= max(0.05, 0.01 * max(a, b)) and abs(d - max(a, b)) <= max(0.05, 0.01 * d):
            return i, max(a, b)
    return None


def stock_size(dims: list[float], o: dict, cyl: tuple[int, float] | None) -> dict:
    """Pay (genel + eksen başına X/Y/Z) ve yukarı yuvarlama ile ham ölçü. Kutu: l,w,h; silindir: d,l."""
    import math
    al = float(o.get("allowance_mm") or 0)
    ax = o.get("axis_allowance") or {}
    per = [float(ax.get(k) or 0) for k in ("x", "y", "z")]
    step = float(o.get("round_to") or 0)

    def rnd(v):
        return math.ceil(v / step - 1e-9) * step if step > 0 else v
    if cyl is not None:
        i, d = cyl
        side = max(per[k] for k in range(3) if k != i)
        dd, ll = round(rnd(d + al + side), 2), round(rnd(dims[i] + al + per[i]), 2)
        return {"shape": "cyl", "d": dd, "l": ll, "w": dd, "h": dd, "axis": "XYZ"[i],
                "size": f"Ø{fmt_mm(dd)} x {fmt_mm(ll)}", "note": f"Ø{fmt_mm(dd)} × {fmt_mm(ll)} mm (silindir, {'XYZ'[i]} ekseni)"}
    vals = [rnd(dims[k] + al + per[k]) for k in range(3)]
    ordered = sorted(vals, reverse=True) if o.get("sorted", True) else vals
    l, w, h = (round(v, 2) for v in ordered)
    return {"shape": "box", "l": l, "w": w, "h": h, "size": f"{fmt_mm(l)} x {fmt_mm(w)} x {fmt_mm(h)}",
            "note": f"{fmt_mm(l)} × {fmt_mm(w)} × {fmt_mm(h)} mm"}


class XBatchTools:
    # ------------------------------------------------------------------ ortak
    @contextlib.contextmanager
    def _session(self, path: str, activate: bool = False):
        """Dosyayı açar (açıksa olanı kullanır), iş bitince biz açtıysak kapatır, önceki etkin belgeye döner."""
        sw = self._app()
        full = os.path.abspath(path)
        was_visible = False
        with contextlib.suppress(Exception):
            d = sw.GetOpenDocumentByName(full)
            was_visible = d is not None and bool(qi(d, "IModelDoc2").Visible)
        active = self._active()
        doc, _opened = self._open_file(full)
        try:
            if activate:
                doc = self._activate(doc)
            yield doc
        finally:
            if not was_visible and (active is None or m(doc, "GetPathName") != m(active, "GetPathName")):
                self._close(doc)
            if active is not None:
                with contextlib.suppress(Exception):
                    self._activate(active)

    def _configs(self, doc, which: str) -> list[str]:
        cur = ""
        with contextlib.suppress(Exception):
            cur = doc.ConfigurationManager.ActiveConfiguration.Name
        if which == "all":
            return list(doc.GetConfigurationNames() or ()) or [cur]
        return [cur]

    @contextlib.contextmanager
    def _in_config(self, doc, cfg: str):
        cur = ""
        with contextlib.suppress(Exception):
            cur = doc.ConfigurationManager.ActiveConfiguration.Name
        changed = bool(cfg) and cfg != cur
        if changed:
            doc.ShowConfiguration2(str(cfg))
        try:
            yield
        finally:
            if changed and cur:
                with contextlib.suppress(Exception):
                    doc.ShowConfiguration2(cur)

    def _features(self, doc):
        f = qi(doc.FirstFeature(), "IFeature")
        while f is not None:
            yield f
            f = qi(f.GetNextFeature(), "IFeature")

    def _cut_props(self, feat) -> dict:
        cpm = feat.CustomPropertyManager
        out = {}
        for n in cpm.GetNames() or ():
            r = cpm.Get6(n, False, "", "", False, False)
            vals = [x for x in (r if isinstance(r, tuple) else (r,)) if isinstance(x, str)]
            out[str(n).lower()] = vals[-1] if vals else ""
        return out

    def _sheet_items(self, doc) -> list[dict]:
        """Sac kesim listesi öğeleri: kalınlık, açınım ölçüsü, büküm sayısı, kesme boyu..."""
        items = []
        for f in self._features(doc):
            if m(f, "GetTypeName2") != "CutListFolder":
                continue
            with contextlib.suppress(Exception):
                folder = qi(f.GetSpecificFeature2(), "IBodyFolder")
                if folder.GetCutListType() != 2:  # swSheetmetalCutlist
                    continue
            props = self._cut_props(f)
            row = {"item": str(f.Name)}
            for k, names in CUT_KEYS.items():
                v = next((props[n] for n in names if n in props), "")
                row[k] = v if k in ("material", "description") else _num(v)
            if row.get("thickness") is None:
                continue
            with contextlib.suppress(Exception):
                row["count"] = int(qi(f.GetSpecificFeature2(), "IBodyFolder").GetBodyCount())
            items.append(row)
        return items

    def _is_sheet(self, doc) -> bool:
        return any(m(f, "GetTypeName2") in ("SheetMetal", "SMBaseFlange") for f in self._features(doc))

    def _mass_kg(self, doc) -> float | None:
        with contextlib.suppress(Exception):
            mp = doc.Extension.CreateMassProperty()
            return round(float(mp.Mass), 4)
        return None

    def _material(self, doc, cfg: str = "") -> str:
        with contextlib.suppress(Exception):
            r = qi(doc, "IPartDoc").GetMaterialPropertyName2(cfg, "")
            name = r[0] if isinstance(r, tuple) else r
            return str(name or "")
        return ""

    def t_assembly_parts_file(self, path: str) -> dict:
        """Montaj dosyasındaki parça dosyaları ve adetleri (bastırılmış, zarf ve BOM dışı olanlar sayılmaz)."""
        counts: dict[str, int] = {}
        with self._session(path) as doc:
            if m(doc, "GetType") != 2:
                return {"ok": False, "error": "montaj değil"}
            with contextlib.suppress(Exception):
                qi(doc, "IAssemblyDoc").ResolveAllLightWeightComponents(False)
            for c in self._components(doc, False):
                with contextlib.suppress(Exception):
                    if c.GetSuppression2() == 0 or c.IsEnvelope() or c.ExcludeFromBOM:
                        continue
                    p = str(c.GetPathName() or "")
                    if p.lower().endswith(".sldprt"):
                        counts[p] = counts.get(p, 0) + 1
        return {"ok": True, "parts": [{"path": k, "qty": v} for k, v in counts.items()]}

    # ------------------------------------------------------------------ 1) sac açınımı
    def t_sheet_flat_file(self, path: str, output_dir: str, options: dict | None = None, qty: int = 1,
                          taken: list | None = None) -> dict:
        """Sac parçanın açınımını DXF/DWG olarak kaydeder. options: formats [dxf,dwg], name_template
        ({name} {config} {kalinlik} {malzeme} {adet} + özel özellik), configs active|all, bend_lines, sketches,
        forming_tools, library_features, hidden_edges, by_thickness (kalınlık klasörü), overwrite."""
        from .batch_ui import name_for, unique_target
        o = options or {}
        fmts = [f for f in (o.get("formats") or ["dxf"]) if f in ("dxf", "dwg")] or ["dxf"]
        if os.path.splitext(path)[1].lower() != ".sldprt":
            return {"ok": False, "rows": [{"status": "skip", "note": "parça değil"}]}
        mask = SM_GEOMETRY
        mask |= SM_BENDLINES if o.get("bend_lines", True) else 0
        mask |= SM_SKETCHES if o.get("sketches") else 0
        mask |= SM_FORMING if o.get("forming_tools", True) else 0
        mask |= SM_LIBRARY if o.get("library_features", True) else 0
        mask |= SM_HIDDEN if o.get("hidden_edges") else 0
        used = {str(t).lower() for t in taken or ()}
        out = Path(output_dir)
        rows = []
        with self._session(path, activate=True) as doc:
            if not self._is_sheet(doc):
                return {"ok": False, "rows": [{"status": "skip", "note": "sac parça değil"}]}
            cfgs = self._configs(doc, o.get("configs", "active"))
            tmpl = o.get("name_template") or "{name}"
            if len(cfgs) > 1 and "{config}" not in tmpl.lower():
                tmpl += "_{config}"
            base_props = self._props(doc, "")
            for cfg in cfgs:
                with self._in_config(doc, cfg):
                    items = self._sheet_items(doc)
                    th = items[0]["thickness"] if items else None
                    mat = self._material(doc, cfg)
                    props = {**base_props, **self._props(doc, cfg), "kalinlik": fmt_mm(th), "thickness": fmt_mm(th),
                             "malzeme": mat, "material": mat, "adet": str(qty), "qty": str(qty)}
                    base = name_for(tmpl, path, cfg, props)
                    d = out / f"{fmt_mm(th)} mm" if o.get("by_thickness") and th is not None else out
                    d.mkdir(parents=True, exist_ok=True)
                    info = {"config": cfg if len(cfgs) > 1 else "", "thickness": th, "material": mat, "qty": qty,
                            "length": items[0].get("length") if items else None,
                            "width": items[0].get("width") if items else None}
                    if len(items) > 1:
                        info["note"] = f"{len(items)} sac gövde; ilk gövdenin açınımı alındı"
                    for f in fmts:
                        target = unique_target(d / f"{base}.{f}", used)
                        row = {**info, "format": f}
                        if target.exists() and not o.get("overwrite"):
                            rows.append({**row, "out": str(target), "status": "skip", "note": "zaten var"})
                            continue
                        try:
                            if target.exists():
                                target.unlink()
                            ok = qi(doc, "IPartDoc").ExportToDWG2(str(target), os.path.abspath(path), 1, True,
                                                                  _empty(), False, False, mask, _empty())
                            if not ok or not target.exists():
                                raise SwError("açınım yazılamadı (açınım unsuru bastırılmış olabilir)")
                            used.add(str(target).lower())
                            size = f"{fmt_mm(info['length'])} × {fmt_mm(info['width'])} mm" if info["length"] else ""
                            rows.append({**row, "out": str(target), "status": "ok",
                                         "note": " · ".join(x for x in (f"{fmt_mm(th)} mm", size, info.get("note", "")) if x)})
                        except SwError as e:
                            rows.append({**row, "status": "error", "note": str(e)})
                        except Exception as e:  # noqa: BLE001
                            rows.append({**row, "status": "error", "note": f"açınım alınamadı: {e}"})
        return {"ok": any(r["status"] == "ok" for r in rows), "rows": rows}

    # ------------------------------------------------------------------ 2) sac raporu
    def t_sheet_report_file(self, path: str, output_dir: str = "", options: dict | None = None, qty: int = 1,
                            taken: list | None = None) -> dict:
        """Sac parçanın rapor satırları: kalınlık, malzeme, açınım ölçüsü ve alanı, büküm, kesme boyu, kütle, adet.
        Excel'i pencere sonunda `batch_jobs.finish_sheet_report` yazar."""
        o = options or {}
        if os.path.splitext(path)[1].lower() != ".sldprt":
            return {"ok": False, "rows": [{"status": "skip", "note": "parça değil"}]}
        rows = []
        with self._session(path) as doc:
            if not self._is_sheet(doc):
                return {"ok": False, "rows": [{"status": "skip", "note": "sac parça değil"}]}
            cfgs = self._configs(doc, o.get("configs", "active"))
            for cfg in cfgs:
                with self._in_config(doc, cfg):
                    items = self._sheet_items(doc)
                    if not items:
                        rows.append({"config": cfg if len(cfgs) > 1 else "", "status": "error",
                                     "note": "kesim listesi okunamadı (açınım unsuru güncel değil olabilir)"})
                        continue
                    mass = self._mass_kg(doc)
                    mat = self._material(doc, cfg)
                    props = self._props(doc, cfg) if o.get("props") else {}
                    for it in items:
                        area_m2 = (it["length"] or 0) * (it["width"] or 0) / 1e6
                        rows.append({
                            "config": cfg if len(cfgs) > 1 else "", "status": "ok", "qty": qty,
                            "thickness": it["thickness"], "material": _clean_mat(mat or it.get("material")),
                            "length": it.get("length"), "width": it.get("width"), "area_m2": round(area_m2, 4),
                            "bends": int(it.get("bends") or 0), "bend_radius": it.get("bend_radius"),
                            "cut_m": round(((it.get("cut_outer") or 0) + (it.get("cut_inner") or 0)) / 1000, 3),
                            "cutouts": int(it.get("cutouts") or 0), "mass_kg": mass if len(items) == 1 else None,
                            "props": {k: v for k, v in props.items() if k in (o.get("props") or [])},
                            "note": f"{fmt_mm(it['thickness'])} mm · {fmt_mm(it.get('length'))} × "
                                    f"{fmt_mm(it.get('width'))} mm · {int(it.get('bends') or 0)} büküm",
                        })
        return {"ok": any(r["status"] == "ok" for r in rows), "rows": rows}


    # ------------------------------------------------------------------ 5) toplu PDF
    def t_pdf_file(self, path: str, output_dir: str, options: dict | None = None, qty: int = 1,
                   taken: list | None = None) -> dict:
        """Teknik resmi (parça/montaj verilirse yanındaki aynı adlı resmi) tüm sayfalarıyla PDF yapar.
        options: name_template, overwrite, sheets all|first. Birleştirme pencere sonunda yapılır."""
        from .batch_ui import name_for, unique_target
        import pythoncom
        from win32com.client import VARIANT
        o = options or {}
        drw = path
        if os.path.splitext(path)[1].lower() != ".slddrw":
            drw = os.path.splitext(path)[0] + ".SLDDRW"
            if not os.path.exists(drw):
                return {"ok": False, "rows": [{"status": "skip", "note": "aynı adlı teknik resmi yok"}]}
        used = {str(t).lower() for t in taken or ()}
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        with self._session(drw) as doc:
            props = self._props(doc, "")
            base = name_for(o.get("name_template") or "{name}", drw, "", props)
            target = unique_target(out / f"{base}.pdf", used)
            if target.exists() and not o.get("overwrite"):
                return {"ok": True, "rows": [{"status": "skip", "out": str(target), "note": "zaten var",
                                              "drawing": drw}]}
            names = list(qi(doc, "IDrawingDoc").GetSheetNames() or ())
            if o.get("sheets") == "first":
                names = names[:1]
            ed = qi(self._app().GetExportFileData(1), "IExportPdfData")
            with contextlib.suppress(Exception):
                ed.SetSheets(3, VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_BSTR, names))  # yalnız belirtilen sayfalar
            if target.exists():
                target.unlink()
            r = doc.Extension.SaveAs3(str(target), 0, 3, ed, None, 0, 0)
            ok = (r[0] if isinstance(r, tuple) else r) and target.exists()
            if not ok:
                return {"ok": False, "rows": [{"status": "error", "note": "PDF yazılamadı", "drawing": drw}]}
            return {"ok": True, "rows": [{"status": "ok", "out": str(target), "drawing": drw, "pages": len(names),
                                          "note": f"{len(names)} sayfa" + ("" if drw == path else " · teknik resminden")}]}

    # ------------------------------------------------------------------ 12) toplu özel özellik
    def t_props_file(self, path: str, output_dir: str = "", options: dict | None = None, qty: int = 1,
                     taken: list | None = None) -> dict:
        """Özel özellik işlemleri: options.ops = [{op: set|delete|rename, name, value, new_name, only_empty}],
        where: file|configs|both, save (kaydet), dry_run (yalnız göster). Değerde {name} {config} {date} {adet}."""
        import datetime as dt
        o = options or {}
        ops = [x for x in (o.get("ops") or []) if str(x.get("name") or "").strip()]
        if not ops:
            return {"ok": False, "rows": [{"status": "skip", "note": "işlem yok"}]}
        rows = []
        stem = os.path.splitext(os.path.basename(path))[0]
        with self._session(path) as doc:
            targets = []
            where = o.get("where", "file")
            if where in ("file", "both") or os.path.splitext(path)[1].lower() == ".slddrw":
                targets.append("")
            if where in ("configs", "both") and os.path.splitext(path)[1].lower() != ".slddrw":
                targets += list(doc.GetConfigurationNames() or ())
            changes = []
            for cfg in targets:
                cpm = doc.Extension.CustomPropertyManager(cfg)
                cur = self._props(doc, cfg)
                low = {k.lower(): k for k in cur}
                for op in ops:
                    name = str(op["name"]).strip()
                    real = low.get(name.lower())
                    kind = op.get("op", "set")
                    if kind == "set":
                        val = (str(op.get("value") or "").replace("{name}", stem).replace("{ad}", stem)
                               .replace("{config}", cfg or "").replace("{date}", dt.date.today().strftime("%d.%m.%Y"))
                               .replace("{adet}", str(qty)))
                        if op.get("only_empty") and real and str(cur.get(real) or "").strip():
                            continue
                        if real and cur.get(real) == val:
                            continue
                        changes.append((cfg, f"{name} = {val}"))
                        if not o.get("dry_run"):
                            cpm.Add3(name, 30, val, 2)
                    elif kind == "delete" and real:
                        changes.append((cfg, f"{real} silindi"))
                        if not o.get("dry_run"):
                            cpm.Delete2(real)
                    elif kind == "rename" and real and str(op.get("new_name") or "").strip():
                        new = str(op["new_name"]).strip()
                        changes.append((cfg, f"{real} → {new}"))
                        if not o.get("dry_run"):
                            val = cur.get(real, "")
                            r = cpm.Get6(real, False, "", "", False, False)
                            raw = [x for x in (r if isinstance(r, tuple) else (r,)) if isinstance(x, str)]
                            cpm.Add3(new, 30, raw[0] if raw else val, 2)  # bağlantılı değer ("SW-Mass@...") korunur
                            cpm.Delete2(real)
            if not changes:
                return {"ok": True, "rows": [{"status": "skip", "note": "değişiklik gerekmedi"}]}
            if not o.get("dry_run") and o.get("save", True):
                r = doc.Save3(1, 0, 0)
                if not (r[0] if isinstance(r, tuple) else r):
                    return {"ok": False, "rows": [{"status": "error", "note": "kaydedilemedi (salt okunur olabilir)"}]}
            by_cfg: dict[str, list[str]] = {}
            for cfg, txt in changes:
                by_cfg.setdefault(cfg, []).append(txt)
            for cfg, txts in by_cfg.items():
                rows.append({"status": "ok", "config": cfg, "note": ("önizleme: " if o.get("dry_run") else "") + "; ".join(txts),
                             "changes": len(txts)})
        return {"ok": True, "rows": rows}

    # ------------------------------------------------------------------ 8) resimli malzeme listesi
    def _preview_png(self, file: str, cfg: str, img_dir: Path) -> str:
        """Dosyanın kayıtlı önizleme resmi (açmadan), kenar boşluğu kırpılmış PNG."""
        from PIL import Image, ImageChops
        img_dir.mkdir(parents=True, exist_ok=True)
        stem = re_safe(f"{Path(file).stem}_{cfg}")
        png = img_dir / f"{stem}.png"
        if png.exists():
            return str(png)
        bmp = img_dir / f"{stem}.bmp"
        sw = self._app()
        cfgs = [cfg] if cfg else []
        with contextlib.suppress(Exception):
            cfgs += [c for c in (sw.GetConfigurationNames(file) or ()) if c != cfg]
        for c in cfgs or [""]:
            with contextlib.suppress(Exception):
                if sw.GetPreviewBitmapFile(file, c, str(bmp)) and bmp.exists():
                    break
        if not bmp.exists():
            return ""
        with Image.open(bmp) as im:
            im = im.convert("RGB")
            bg = Image.new("RGB", im.size, im.getpixel((0, 0)))
            box = ImageChops.difference(im, bg).getbbox()
            if box:
                pad = 12
                im = im.crop((max(0, box[0] - pad), max(0, box[1] - pad), min(im.width, box[2] + pad), min(im.height, box[3] + pad)))
            im.thumbnail((360, 360))
            im.save(png, optimize=True)
        with contextlib.suppress(OSError):
            bmp.unlink()
        return str(png)

    def t_bom_file(self, path: str, output_dir: str, options: dict | None = None, qty: int = 1,
                   taken: list | None = None) -> dict:
        """Montajın malzeme listesi: her benzersiz parça/alt montaj (dosya + yapılandırma) için adet, özellikler,
        malzeme, kütle ve resim. options: level parts|top, props [..], images."""
        o = options or {}
        if os.path.splitext(path)[1].lower() != ".sldasm":
            return {"ok": False, "rows": [{"status": "skip", "note": "montaj değil"}]}
        img_dir = Path(output_dir) / "_resimler"
        groups: dict[tuple, dict] = {}
        with self._session(path) as doc:
            with contextlib.suppress(Exception):
                qi(doc, "IAssemblyDoc").ResolveAllLightWeightComponents(False)
            top = o.get("level") == "top"
            comps = self._components(doc, top)
            for c in comps:
                with contextlib.suppress(Exception):
                    if c.GetSuppression2() == 0 or c.IsEnvelope() or c.ExcludeFromBOM:
                        continue
                    file = str(c.GetPathName() or "")
                    if not file:
                        continue
                    is_asm = file.lower().endswith(".sldasm")
                    if not top and is_asm:
                        continue  # düz parça listesi: alt montajın kendisi değil parçaları sayılır
                    cfg = str(c.ReferencedConfiguration or "")
                    key = (file.lower(), cfg)
                    g = groups.get(key)
                    if g is None:
                        g = groups[key] = {"file": file, "config": cfg, "qty": 0, "kind": "assembly" if is_asm else "part"}
                        md = c.GetModelDoc2()
                        if md is not None:
                            md = qi(md, "IModelDoc2")
                            props = {**self._props(md, ""), **self._props(md, cfg)}
                            g["props"] = {k: props.get(k, "") for k in props}
                            if not is_asm:
                                g["material"] = _clean_mat(self._material(md, cfg))
                            with contextlib.suppress(Exception):
                                mp = md.Extension.CreateMassProperty()
                                mp.UseSystemUnits = True
                                g["mass_kg"] = round(float(mp.Mass), 4)
                    g["qty"] += 1
        rows = []
        for g in sorted(groups.values(), key=lambda x: (x["kind"] != "assembly", Path(x["file"]).stem.lower())):
            if o.get("images", True):
                g["image"] = self._preview_png(g["file"], g["config"], img_dir)
            rows.append({**g, "status": "ok", "assembly": path, "name": Path(g["file"]).name,
                         "note": f"× {g['qty'] * max(1, int(qty or 1))}" + (f" · {g.get('material')}" if g.get("material") else "")})
            if qty and qty > 1:
                rows[-1]["qty"] = g["qty"] * int(qty)
        return {"ok": bool(rows), "rows": rows or [{"status": "skip", "note": "montajda parça yok"}]}

    def t_bom_write_file(self, path: str, output_dir: str = "", options: dict | None = None, qty: int = 1,
                         taken: list | None = None) -> dict:
        """Malzeme listesinde düzenlenen özellikleri dosyaya yazar. options.items = [{config, props{ad: değer}}].
        Özellik yapılandırmada varsa oraya, yoksa dosyaya yazılır; yeni özellik dosyaya eklenir. Boş değer siler."""
        items = (options or {}).get("items") or []
        rows = []
        with self._session(path) as doc:
            for it in items:
                cfg = str(it.get("config") or "")
                if cfg and cfg not in list(doc.GetConfigurationNames() or ()):
                    rows.append({"status": "error", "config": cfg, "note": "yapılandırma dosyada yok"})
                    continue
                cfg_props = {k.lower(): k for k in self._props(doc, cfg)} if cfg else {}
                file_props = {k.lower(): k for k in self._props(doc, "")}
                done = []
                for name, val in (it.get("props") or {}).items():
                    name = str(name).strip()
                    where, real = (cfg, cfg_props[name.lower()]) if name.lower() in cfg_props else \
                        ("", file_props.get(name.lower(), name))
                    cpm = doc.Extension.CustomPropertyManager(where)
                    if str(val) == "":
                        if name.lower() in cfg_props or name.lower() in file_props:
                            cpm.Delete2(real)
                            done.append(f"{real} silindi")
                        continue
                    cpm.Add3(real, 30, str(val), 2)
                    done.append(f"{real} = {val}")
                rows.append({"status": "ok", "config": cfg, "note": "; ".join(done) or "değişiklik yok"})
            if any(r["status"] == "ok" for r in rows):
                r = doc.Save3(1, 0, 0)
                if not (r[0] if isinstance(r, tuple) else r):
                    return {"ok": False, "rows": rows + [{"status": "error", "note": "kaydedilemedi (salt okunur olabilir)"}]}
        return {"ok": all(x["status"] != "error" for x in rows), "rows": rows}

    # ------------------------------------------------------------------ 13) sınırlayıcı kutu
    def t_bbox_file(self, path: str, output_dir: str = "", options: dict | None = None, qty: int = 1,
                    taken: list | None = None) -> dict:
        """Parçanın dış ölçüleri (X, Y, Z ve büyükten küçüğe Boy/En/Yükseklik), istenirse pay ekleyip
        özel özelliğe yazar. options: allowance_mm, round_to, write_props, names {l,w,h}, where file|config,
        sorted (büyükten küçüğe), feature (SolidWorks sınırlayıcı kutu unsuru da eklensin), save."""
        o = options or {}
        if os.path.splitext(path)[1].lower() != ".sldprt":
            return {"ok": False, "rows": [{"status": "skip", "note": "parça değil"}]}
        with self._session(path, activate=bool(o.get("feature"))) as doc:
            rows = []
            cfgs = self._configs(doc, o.get("configs", "active"))
            for cfg in cfgs:
                with self._in_config(doc, cfg):
                    box = qi(doc, "IPartDoc").GetPartBox(True)
                    if not box:
                        rows.append({"config": cfg, "status": "error", "note": "gövde yok"})
                        continue
                    dims = [abs(box[i + 3] - box[i]) * 1000 for i in range(3)]
                    shape = str(o.get("shape") or "box")
                    cyl = None
                    if shape in ("auto", "cyl"):
                        cyl = stock_cylinder(dims, self._cyl_faces(doc) if shape == "auto" else None)
                    row = {"config": cfg if len(cfgs) > 1 else "", "status": "ok",
                           "x": round(dims[0], 2), "y": round(dims[1], 2), "z": round(dims[2], 2),
                           **stock_size(dims, o, cyl)}
                    if o.get("write_props", True):
                        names = {"l": "Boy", "w": "En", "h": "Yükseklik", "d": "Çap", "size": "HamOlcu", **(o.get("names") or {})}
                        cpm = doc.Extension.CustomPropertyManager(cfg if o.get("where") == "config" else "")
                        keys = ("d", "l", "size") if row["shape"] == "cyl" else ("l", "w", "h", "size")
                        for k in keys:
                            if names.get(k) and row.get(k) not in (None, ""):
                                cpm.Add3(str(names[k]), 30, row[k] if k == "size" else fmt_mm(row[k]), 2)
                    if o.get("feature"):
                        with contextlib.suppress(Exception):
                            doc.FeatureManager.InsertGlobalBoundingBox(0, False, False, 0)
                    rows.append(row)
            if o.get("write_props", True) or o.get("feature"):
                if o.get("save", True):
                    r = doc.Save3(1, 0, 0)
                    if not (r[0] if isinstance(r, tuple) else r):
                        for r_ in rows:
                            if r_["status"] == "ok":
                                r_["note"] += " · kaydedilemedi"
        return {"ok": any(r["status"] == "ok" for r in rows), "rows": rows}

    def _cyl_faces(self, doc) -> list[tuple[int, float]]:
        """Eksene (X/Y/Z) paralel silindirik yüzler: [(eksen, çap mm)]."""
        out = []
        with contextlib.suppress(Exception):
            for body in qi(doc, "IPartDoc").GetBodies2(0, True) or ():
                for face in qi(body, "IBody2").GetFaces() or ():
                    with contextlib.suppress(Exception):
                        srf = qi(qi(face, "IFace2").GetSurface(), "ISurface")
                        if not srf.IsCylinder():
                            continue
                        prm = srf.CylinderParams
                        ax = [abs(float(v)) for v in prm[3:6]]
                        i = max(range(3), key=lambda k: ax[k])
                        if ax[i] > 0.999:
                            out.append((i, float(prm[6]) * 2000))
        return out

    # ------------------------------------------------------------------ 3) profil kesim listesi
    def t_profile_cuts_file(self, path: str, output_dir: str = "", options: dict | None = None, qty: int = 1,
                            taken: list | None = None) -> dict:
        """Kaynaklı parçanın kesim listesi: profil, boy, adet, açılar, malzeme (optimizasyon pencere sonunda)."""
        if os.path.splitext(path)[1].lower() != ".sldprt":
            return {"ok": False, "rows": [{"status": "skip", "note": "parça değil"}]}
        rows = []
        with self._session(path) as doc:
            mat = _clean_mat(self._material(doc))
            for f in self._features(doc):
                if m(f, "GetTypeName2") != "CutListFolder":
                    continue
                with contextlib.suppress(Exception):
                    if qi(f.GetSpecificFeature2(), "IBodyFolder").GetCutListType() != 3:  # kaynaklı kesim listesi
                        continue
                pr = self._cut_props(f)
                length = _num(next((pr[k] for k in ("length", "uzunluk") if k in pr), ""))
                if not length:
                    continue
                n = int(_num(pr.get("quantity")) or 0) or 1
                with contextlib.suppress(Exception):
                    n = int(qi(f.GetSpecificFeature2(), "IBodyFolder").GetBodyCount()) or n
                prof = next((pr[k] for k in ("description", "tanım", "tanim") if pr.get(k)), "") or re_profile(str(f.Name))
                a1 = next((pr[k] for k in ("angle1", "açi1", "açı1") if k in pr), "")
                a2 = next((pr[k] for k in ("angle2", "açi2", "açı2") if k in pr), "")
                rows.append({"status": "ok", "profile": prof, "length": length, "qty": n * max(1, int(qty or 1)),
                             "angle1": a1, "angle2": a2, "material": _clean_mat(pr.get("material") or pr.get("malzeme")) or mat,
                             "label": Path(path).stem, "note": f"{prof} · {fmt_mm(length)} mm × {n * max(1, int(qty or 1))}"})
        if not rows:
            return {"ok": False, "rows": [{"status": "skip", "note": "kaynaklı profil yok"}]}
        return {"ok": True, "rows": rows}

    # ------------------------------------------------------------------ 4) otomatik teknik resim
    def t_drawing_file(self, path: str, output_dir: str = "", options: dict | None = None, qty: int = 1,
                       taken: list | None = None) -> dict:
        """Parça/montajdan teknik resim: ön/üst/yan (1. ya da 3. açı) + izometrik, model ölçüleri, kâğıt boyutu,
        şablon; resim modelin yanına (ya da seçilen klasöre) kaydedilir, istenirse PDF/DXF de alınır.
        options: sheet A4..A0, projection first|third, iso, dims, template, skip_existing, pdf, dxf, where model|folder."""
        o = options or {}
        if os.path.splitext(path)[1].lower() not in (".sldprt", ".sldasm"):
            return {"ok": False, "rows": [{"status": "skip", "note": "parça ya da montaj değil"}]}
        import pythoncom
        from win32com.client import VARIANT
        stem = Path(path).stem
        folder = Path(output_dir) if o.get("where") == "folder" and output_dir else Path(path).parent
        target = folder / f"{stem}.SLDDRW"
        if target.exists() and o.get("skip_existing", True):
            return {"ok": True, "rows": [{"status": "skip", "out": str(target), "note": "resmi zaten var"}]}
        sw = self._app()
        tpl = o.get("template") or m(sw, "GetUserPreferenceStringValue", 10)
        paper = {"A4": 6, "A3": 8, "A2": 9, "A1": 10, "A0": 11}.get(str(o.get("sheet", "A3")).upper(), 8)
        with self._session(path, activate=True) as doc:
            model = m(doc, "GetPathName")
            ddoc = qi(sw.NewDocument(tpl, paper, 0, 0), "IModelDoc2")
            if ddoc is None:
                return {"ok": False, "rows": [{"status": "error", "note": "teknik resim şablonu açılamadı"}]}
            try:
                drw = qi(ddoc, "IDrawingDoc")
                sh = qi(drw.GetCurrentSheet(), "ISheet")
                third = o.get("projection") == "third"
                fmt = sheet_format_for(str(o.get("sheet", "A3")), o.get("sheet_format", "auto"))
                pr = tuple(m(sh, "GetProperties2") or ())
                w, h = (pr[5], pr[6]) if len(pr) > 6 and pr[5] else (0.42, 0.297)
                dims = self._model_box(doc)
                scale = pick_scale(dims, w, h, bool(fmt)) if dims else None
                sc = scale or ((pr[2], pr[3]) if len(pr) > 3 else (1, 1))
                # kâğıt, antet (12 = özel sayfa formatı, 13 = yok), ölçek ve izdüşüm tek çağrıda
                def setup():
                    with contextlib.suppress(Exception):
                        drw.SetupSheet5(m(sh, "GetName"), paper, 12 if fmt else 13, sc[0], sc[1], not third, fmt, w, h, "", True)
                setup()
                ok = drw.Create3rdAngleViews2(model) if third else drw.Create1stAngleViews2(model)
                if not ok:
                    raise SwError("standart görünüşler oluşturulamadı")
                setup()  # SolidWorks'ün "yeni görünüşleri otomatik ölçekle" ayarı sayfa ölçeğini ezer; geri yaz
                ddoc.EditRebuild3()
                views = self._views(drw)[:3]
                if scale and dims and len(views) == 3:
                    with contextlib.suppress(Exception):
                        for v, pos in zip(views, layout_views(dims, scale[0] / scale[1], w, h, third, bool(fmt))):
                            v.Position = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, pos)
                if o.get("iso", True) and dims and scale:
                    for name in ("*Isometric", "*İzometrik", "*Izometrik"):  # görünüş adı SolidWorks diline göre
                        v = drw.CreateDrawViewFromModelView3(model, name, w * 0.8, h * (0.42 if third else 0.62), 0)
                        if v is not None:
                            with contextlib.suppress(Exception):
                                v = qi(v, "IView")
                                v.UseSheetScale = False
                                k = scale[0] / scale[1] * 0.7
                                v.ScaleDecimal = k
                            break
                n_ann = 0
                if o.get("dims", True):
                    with contextlib.suppress(Exception):
                        for types in (32776, 32776 | 0x100000 | 0x2):
                            n_ann = len(drw.InsertModelAnnotations3(0, types, True, True, False, False) or ())
                            if n_ann:
                                break
                ddoc.EditRebuild3()
                ddoc.ViewZoomtofit2()
                folder.mkdir(parents=True, exist_ok=True)
                err = ddoc.SaveAs3(str(target), 0, 1)
                if err != 0 or not target.exists():
                    raise SwError(f"teknik resim kaydedilemedi (kod {err})")
                extra = []
                for fmt in ("pdf", "dxf"):
                    if o.get(fmt):
                        out = target.with_suffix("." + fmt)
                        if ddoc.SaveAs3(str(out), 0, 3) == 0 and out.exists():
                            extra.append(fmt.upper())
                return {"ok": True, "rows": [{"status": "ok", "out": str(target),
                                              "note": " · ".join([f"{n_ann} ölçü" if o.get("dims", True) else "ölçüsüz", *extra])}]}
            except SwError as e:
                return {"ok": False, "rows": [{"status": "error", "note": str(e)}]}
            finally:
                self._close(ddoc)

    def _model_box(self, doc) -> tuple | None:
        """Modelin dış ölçüleri (m): (x, y, z)."""
        with contextlib.suppress(Exception):
            t = m(doc, "GetType")
            box = qi(doc, "IPartDoc").GetPartBox(True) if t == 1 else qi(doc, "IAssemblyDoc").GetBox(0)
            if box:
                return tuple(abs(box[i + 3] - box[i]) for i in range(3))
        return None

    def _views(self, drw) -> list:
        out = []
        v = drw.GetFirstView()  # ilk görünüş sayfanın kendisi
        while v is not None:
            v = qi(v, "IView")
            out.append(v)
            v = v.GetNextView()
        return out[1:]

    # ------------------------------------------------------------------ 6) antet değiştir
    def t_titleblock_file(self, path: str, output_dir: str = "", options: dict | None = None, qty: int = 1,
                          taken: list | None = None) -> dict:
        """Teknik resimde sayfa formatını (antet, .slddrt) değiştirir ve/veya antetteki özellik değerlerini yazar.
        options: sheet_format (.slddrt yolu), props {ad: değer}, sheets all|first, save."""
        import datetime as dt
        o = options or {}
        if os.path.splitext(path)[1].lower() != ".slddrw":
            return {"ok": False, "rows": [{"status": "skip", "note": "teknik resim değil"}]}
        fmt = str(o.get("sheet_format") or "").strip()
        if fmt and not os.path.exists(fmt):
            return {"ok": False, "rows": [{"status": "error", "note": f"sayfa formatı bulunamadı: {fmt}"}]}
        props = {k: v for k, v in (o.get("props") or {}).items() if str(k).strip()}
        if not fmt and not props:
            return {"ok": False, "rows": [{"status": "skip", "note": "yapılacak değişiklik yok"}]}
        notes = []
        with self._session(path, activate=bool(fmt)) as doc:
            drw = qi(doc, "IDrawingDoc")
            if fmt:
                cur = ""
                with contextlib.suppress(Exception):
                    cur = qi(drw.GetCurrentSheet(), "ISheet").GetName()
                names = list(drw.GetSheetNames() or ())
                if o.get("sheets") == "first":
                    names = names[:1]
                done = 0
                for n in names:
                    with contextlib.suppress(Exception):
                        drw.ActivateSheet(n)
                        sh = qi(drw.GetCurrentSheet(), "ISheet")
                        sh.SetTemplateName(fmt)
                        sh.ReloadTemplate(False)
                        done += 1
                if cur:
                    with contextlib.suppress(Exception):
                        drw.ActivateSheet(cur)
                if not done:
                    return {"ok": False, "rows": [{"status": "error", "note": "sayfa formatı uygulanamadı"}]}
                notes.append(f"{done} sayfada antet: {Path(fmt).stem}")
            if props:
                cpm = doc.Extension.CustomPropertyManager("")
                stem = Path(path).stem
                done_p = []
                for k, v in props.items():
                    val = (str(v).replace("{name}", stem).replace("{ad}", stem)
                           .replace("{date}", dt.date.today().strftime("%d.%m.%Y")))
                    cpm.Add3(str(k).strip(), 30, val, 2)
                    done_p.append(f"{str(k).strip()} = {val}")
                notes.append(", ".join(done_p))
            doc.ForceRebuild3(False)
            if o.get("save", True):
                r = doc.Save3(1, 0, 0)
                if not (r[0] if isinstance(r, tuple) else r):
                    return {"ok": False, "rows": [{"status": "error", "note": "kaydedilemedi (salt okunur olabilir)"}]}
        return {"ok": True, "rows": [{"status": "ok", "note": " · ".join(notes)}]}

    # ------------------------------------------------------------------ 14) gelişmiş kaydetme zinciri
    def t_save_chain_file(self, path: str, output_dir: str = "", options: dict | None = None, qty: int = 1,
                          taken: list | None = None) -> dict:
        """Yeniden oluştur + (istenirse) revizyonu artır + kaydet, sonra çıktı zinciri (PDF, DXF, STEP...).
        options: rebuild, bump_rev, rev_prop, formats, place same|sub|folder, name_template ({rev} dahil)."""
        o = options or {}
        rows = []
        rev = ""
        rev_prop = str(o.get("rev_prop") or "Revizyon")
        with self._session(path) as doc:
            if o.get("rebuild", True):
                doc.ForceRebuild3(False)
            cpm = doc.Extension.CustomPropertyManager("")
            cur = self._props(doc, "")
            real = next((k for k in cur if k.lower() == rev_prop.lower()), None)
            rev = cur.get(real, "") if real else ""
            if o.get("bump_rev"):
                new = next_rev(rev, o.get("rev_style", "letter"))
                cpm.Add3(real or rev_prop, 30, new, 2)
                rows.append({"status": "ok", "format": "rev", "note": f"{rev_prop}: {rev or '-'} → {new}"})
                rev = new
            r = doc.Save3(1, 0, 0)
            if not (r[0] if isinstance(r, tuple) else r):
                return {"ok": False, "rows": rows + [{"status": "error", "note": "kaydedilemedi (salt okunur olabilir)"}]}
            rows.append({"status": "ok", "format": "kayıt", "out": path, "note": "kaydedildi" + (" (yeniden oluşturuldu)" if o.get("rebuild", True) else "")})
        fmts = [f for f in (o.get("formats") or [])]
        if fmts:
            place = o.get("place", "sub")
            out = Path(output_dir) if place == "folder" and output_dir else Path(path).parent
            tmpl = str(o.get("name_template") or "{name}")
            got = self._convert(path, self._formats(fmts), out, tmpl, "active", place == "sub", True, True,
                                {str(t).lower() for t in taken or ()})
            rows += got
        return {"ok": all(r["status"] != "error" for r in rows), "rows": rows}

    # ------------------------------------------------------------------ 16b) toplu görev çalıştırıcı
    def t_tasks_file(self, path: str, output_dir: str = "", options: dict | None = None, qty: int = 1,
                     taken: list | None = None) -> dict:
        """Seçilen görevleri bu dosyada sırayla uygular (batch_tasks.CATALOG). Her görev bir satır döner.
        'save' listede yoksa dosya kaydedilmez (yalnız denetim/deneme)."""
        from . import batch_tasks as BT
        tasks = BT.normalize((options or {}).get("tasks") or [])
        need_active = any(t["id"] in ("macro", "view") for t in tasks)
        rows: list[dict] = []
        with self._session(path, activate=need_active) as doc:
            ext = doc.Extension
            for t in tasks:
                tid, p = t["id"], t["params"]
                title = BT.BY_ID[tid]["title"]
                if not BT.applies(tid, path):
                    rows.append({"task": title, "status": "skip", "note": "bu dosya türünde yok"})
                    continue
                try:
                    note = self._task_one(doc, ext, tid, p, path)
                    rows.append({"task": title, "status": "ok", "note": note or "tamam"})
                except Exception as e:  # noqa: BLE001
                    rows.append({"task": title, "status": "error", "note": str(e)[:200]})
                    if tid == "save":
                        break
        ok = all(r["status"] != "error" for r in rows)
        return {"ok": ok, "rows": rows}

    def _task_one(self, doc, ext, tid: str, p: dict, path: str) -> str:
        from . import batch_tasks as BT
        if tid == "units":
            if not ext.SetUserPreferenceInteger(263, 0, BT.UNITS[p["system"]]):
                raise SwError("birim değiştirilemedi")
            return p["system"].upper()
        if tid == "image_quality":
            ext.SetUserPreferenceDouble(32, 0, BT.QUALITY[p["level"]])
            ext.SetUserPreferenceToggle(158, 0, True)  # montajda başvurulan parçalara da uygula
            return {"low": "düşük", "normal": "normal", "high": "yüksek"}[p["level"]]
        if tid == "upgrade_props":
            return "güncellendi" if ext.UpgradeLegacyCustomProperties(True) else "güncellenecek eski özellik yok"
        if tid == "cutlist":
            ext.SetUserPreferenceToggle(572, 0, True)   # otomatik kesim listesi
            ext.SetUserPreferenceToggle(573, 0, True)   # otomatik güncelle
            n = 0
            for f in self._features(doc):
                if m(f, "GetTypeName2") in ("CutListFolder", "SolidBodyFolder"):
                    with contextlib.suppress(Exception):
                        if qi(f.GetSpecificFeature2(), "IBodyFolder").UpdateCutList():
                            n += 1
            return f"{n} kesim listesi klasörü güncellendi" if n else "kesim listesi yok (kaynaklı/sac değil)"
        if tid == "view":
            doc.ShowNamedView2("", BT.VIEWS[p["view"]])
            doc.ViewZoomtofit2()
            return p["view"]
        if tid == "toolbox":
            ext.ToolboxPartType = BT.TOOLBOX[p["flag"]]
            return {"none": "Toolbox değil", "standard": "Toolbox standart parça", "copied": "Toolbox kopya parça"}[p["flag"]]
        if tid == "rebuild_all":
            ext.ForceRebuildAll()
            bad = []
            for f in self._features(doc):
                with contextlib.suppress(Exception):
                    code = f.GetErrorCode2()
                    if (code[0] if isinstance(code, tuple) else code):
                        bad.append(str(f.Name))
            n = len(doc.GetConfigurationNames() or ())
            if bad:
                raise SwError(f"{n} konfigürasyon yeniden oluşturuldu, hatalı unsur: {', '.join(bad[:5])}")
            return f"{n} konfigürasyon yeniden oluşturuldu, hata yok"
        if tid == "bbox_add":
            if any("boundingbox" in str(m(f, "GetTypeName2") or "").lower() for f in self._features(doc)):
                return "zaten var"
            if doc.FeatureManager.InsertGlobalBoundingBox(0, False, False, 0) is None:
                raise SwError("sınırlayıcı kutu eklenemedi")
            return "eklendi"
        if tid == "bbox_delete":
            names = [str(f.Name) for f in self._features(doc) if "boundingbox" in str(m(f, "GetTypeName2") or "").lower()]
            for n in names:
                doc.Extension.SelectByID2(n, "BBOXSKETCH", 0, 0, 0, False, 0, None, 0) or \
                    doc.Extension.SelectByID2(n, "BODYFEATURE", 0, 0, 0, False, 0, None, 0)
                doc.EditDelete()
            doc.ClearSelection2(True)
            left = [str(f.Name) for f in self._features(doc) if "boundingbox" in str(m(f, "GetTypeName2") or "").lower()]
            if left:
                raise SwError("silinemedi: " + ", ".join(left))
            return f"{len(names)} unsur silindi" if names else "sınırlayıcı kutu yok"
        if tid == "threads":
            if not ext.HasLegacyCThreads():
                return "eski tip kozmetik diş yok"
            return "yükseltildi" if ext.UpgradeLegacyCThreads() else "yükseltilemedi"
        if tid == "rename":
            n = 0
            for f in self._features(doc):
                old = str(f.Name)
                new = BT.rename(old, str(p["find"]), str(p["replace"]))
                if new != old:
                    f.Name = new
                    n += 1
            return f"{n} unsur yeniden adlandırıldı"
        if tid == "macro":
            mp = str(p["path"])
            module = str(p.get("module") or Path(mp).stem)
            res = self._app().RunMacro2(mp, module, str(p.get("proc") or "main"), 1, 0)
            ok, err = (res if isinstance(res, tuple) else (res, 0))
            if not ok:
                raise SwError(f"makro çalışmadı (hata kodu {err}); modül adı doğru mu? (varsayılan: dosya adı)")
            return Path(mp).name
        if tid == "save":
            r = doc.Save3(1, 0, 0)
            if not (r[0] if isinstance(r, tuple) else r):
                raise SwError("kaydedilemedi (salt okunur ya da başka yerde açık olabilir)")
            return "kaydedildi"
        raise SwError(f"bilinmeyen görev {tid}")

    # ------------------------------------------------------------------ gelişmiş kaydet
    def _profile_facts(self, doc) -> list[dict]:
        out = []
        for f in self._features(doc):
            if m(f, "GetTypeName2") != "CutListFolder":
                continue
            with contextlib.suppress(Exception):
                if qi(f.GetSpecificFeature2(), "IBodyFolder").GetCutListType() != 3:
                    continue
            pr = self._cut_props(f)
            length = _num(next((pr[k] for k in ("length", "uzunluk") if k in pr), ""))
            if not length:
                continue
            n = 1
            with contextlib.suppress(Exception):
                n = int(qi(f.GetSpecificFeature2(), "IBodyFolder").GetBodyCount()) or 1
            prof = next((pr[k] for k in ("description", "tanım", "tanim") if pr.get(k)), "") or re_profile(str(f.Name))
            out.append({"profile": prof, "length": length, "qty": n})
        return out

    def t_smart_save_file(self, path: str = "", output_dir: str = "", options: dict | None = None, qty: int = 1,
                          taken: list | None = None) -> dict:
        """Gelişmiş kaydet: yeniden oluştur, sac/profil/kütle bilgisini özelliklere yaz, kaydet; aynı adlı resmi
        de güncelleyip kaydet; istenirse makro çalıştır. path boşsa etkin belge. options: smart_save ayarları."""
        from . import smart_save as SS
        cfg = SS._merge(SS.DEFAULTS, options or SS.load())
        if not path:
            act = self._active()
            if act is None:
                return {"ok": False, "rows": [{"status": "error", "note": "SolidWorks'te açık belge yok"}]}
            path = str(m(act, "GetPathName") or "")
            if not path:
                return {"ok": False, "rows": [{"status": "error", "note": "Belge hiç kaydedilmemiş; önce bir kez Farklı Kaydet ile kaydedin"}]}
        kind = os.path.splitext(path)[1].lower()
        hook = bool((options or {}).get("hook"))  # SolidWorks kaydından sonra: yalnız değişiklik varsa yeniden kaydet
        if hook and kind != ".sldprt":
            return {"ok": True, "rows": [{"status": "skip", "note": "otomatik modda yalnız parçalar"}], "path": path}
        rows: list[dict] = []
        changed: list[str] = []
        with self._session(path, activate=bool(cfg.get("macro"))) as doc:
            if cfg.get("rebuild", True) and not hook:
                doc.ForceRebuild3(False)
            if kind == ".sldprt":
                cur = ""
                with contextlib.suppress(Exception):
                    cur = doc.ConfigurationManager.ActiveConfiguration.Name
                facts = {"sheet": self._sheet_items(doc) if cfg["sheet"].get("on") else [],
                         "profiles": self._profile_facts(doc) if cfg["profile"].get("on") else [],
                         "mass_kg": self._mass_kg(doc) if cfg["mass"].get("on") else None}
                props = SS.compute(facts, cfg)
                where = cur if cfg.get("where") == "config" else ""
                cpm = doc.Extension.CustomPropertyManager(where)
                old = {k.lower(): v for k, v in self._props(doc, where).items()}
                changed += [f"{k} = {v}" for k, v in props.items() if old.get(k.lower()) != v]
                for k, v in props.items():
                    cpm.Add3(k, 30, v, 2)
                rows.append({"status": "ok", "task": "Özellikler",
                             "note": ("; ".join(changed) if changed else "güncel") + (f" ({where or 'dosya'})" if props else "")
                             if props else "yazılacak bilgi yok (sac/profil değil, kütle kapalı)"})
            if hook and not changed:
                return {"ok": True, "rows": rows, "path": path}
            r = doc.Save3(1, 0, 0)
            if not (r[0] if isinstance(r, tuple) else r):
                return {"ok": False, "rows": rows + [{"status": "error", "task": "Kaydet", "note": "kaydedilemedi (salt okunur olabilir)"}]}
            rows.append({"status": "ok", "task": "Kaydet", "out": path, "note": "kaydedildi"})
            if cfg.get("macro") and not hook:
                mp = str(cfg["macro"])
                if not os.path.exists(mp):
                    rows.append({"status": "error", "task": "Makro", "note": f"bulunamadı: {mp}"})
                else:
                    res = self._app().RunMacro2(mp, Path(mp).stem, "main", 1, 0)
                    ok = res[0] if isinstance(res, tuple) else res
                    rows.append({"status": "ok" if ok else "error", "task": "Makro", "note": Path(mp).name if ok else "çalışmadı (modül adı dosya adıyla aynı olmalı, yordam main)"})
        if cfg.get("drawing") and kind in (".sldprt", ".sldasm"):
            drw = SS.drawing_for(path)
            if drw:
                with self._session(drw) as d:
                    d.ForceRebuild3(False)
                    r = d.Save3(1, 0, 0)
                    ok = r[0] if isinstance(r, tuple) else r
                    rows.append({"status": "ok" if ok else "error", "task": "Teknik resim", "out": drw,
                                 "note": "güncellendi ve kaydedildi" if ok else "kaydedilemedi"})
        return {"ok": all(x["status"] != "error" for x in rows), "rows": rows, "path": path}

    def t_read_props_file(self, path: str, output_dir: str = "", options: dict | None = None, qty: int = 1,
                          taken: list | None = None) -> dict:
        """Dosya dizini için: dosya + etkin yapılandırma özel özellikleri ve malzeme (değiştirmeden okur)."""
        with self._session(path) as doc:
            cfg = ""
            with contextlib.suppress(Exception):
                cfg = doc.ConfigurationManager.ActiveConfiguration.Name
            props = {**self._props(doc, ""), **(self._props(doc, cfg) if cfg else {})}
            mat = ""
            if path.lower().endswith(".sldprt"):
                with contextlib.suppress(Exception):
                    mat = _clean_mat(self._material(doc, cfg))
        return {"ok": True, "props": {str(k): str(v) for k, v in props.items()}, "material": mat}

    # ------------------------------------------------------------------ 9) montaj ağacı şeması
    def t_asm_tree_file(self, path: str, output_dir: str, options: dict | None = None, qty: int = 1,
                        taken: list | None = None) -> dict:
        """Montajın hiyerarşisi: her seviyede aynı dosya+yapılandırma birleştirilip adetlenir; resimler önizlemeden.
        options: images, depth (0 = sınırsız). Şema pencere sonunda HTML olarak yazılır."""
        o = options or {}
        if os.path.splitext(path)[1].lower() != ".sldasm":
            return {"ok": False, "rows": [{"status": "skip", "note": "montaj değil"}]}
        img_dir = Path(output_dir) / "_resimler"
        max_depth = int(o.get("depth") or 0)
        count = [0]

        def walk(comp, depth: int) -> list[dict]:
            groups: dict[tuple, dict] = {}
            for ch in comp.GetChildren() or ():
                ch = qi(ch, "IComponent2")
                with contextlib.suppress(Exception):
                    if ch.GetSuppression2() == 0 or ch.IsEnvelope():
                        continue
                file = str(m(ch, "GetPathName") or "")
                if not file:
                    continue
                cfg = str(m(ch, "ReferencedConfiguration") or "")
                key = (file.lower(), cfg)
                g = groups.get(key)
                if g is None:
                    asm = file.lower().endswith(".sldasm")
                    g = groups[key] = {"name": Path(file).stem, "file": file, "config": cfg, "qty": 0,
                                       "kind": "assembly" if asm else "part", "children": []}
                    md = None
                    with contextlib.suppress(Exception):
                        md = qi(ch.GetModelDoc2(), "IModelDoc2")
                    if md is not None and not asm:
                        g["material"] = _clean_mat(self._material(md, cfg))
                    if asm and (not max_depth or depth < max_depth):
                        g["children"] = walk(ch, depth + 1)
                    if o.get("images", True):
                        g["image"] = self._preview_png(file, cfg, img_dir)
                    count[0] += 1
                g["qty"] += 1
            return sorted(groups.values(), key=lambda x: (x["kind"] != "assembly", x["name"].lower()))

        with self._session(path) as doc:
            with contextlib.suppress(Exception):
                qi(doc, "IAssemblyDoc").ResolveAllLightWeightComponents(False)
            root = qi(doc.GetActiveConfiguration(), "IConfiguration").GetRootComponent3(True)
            kids = walk(qi(root, "IComponent2"), 1)
        top = {"name": Path(path).stem, "file": path, "qty": max(1, int(qty or 1)), "kind": "assembly", "children": kids,
               "image": self._preview_png(path, "", img_dir) if o.get("images", True) else ""}
        return {"ok": True, "rows": [{"status": "ok", "tree": top, "note": f"{count[0]} farklı bileşen"}]}

    # ------------------------------------------------------------------ 10) RAL renk ata
    def t_color_file(self, path: str, output_dir: str = "", options: dict | None = None, qty: int = 1,
                     taken: list | None = None) -> dict:
        """Parçaya renk (RAL ya da hex) verir; istenirse 'Renk' ve 'Yüzey' özel özelliklerini yazar ve kaydeder."""
        from .sw_extra import _apply_color
        o = options or {}
        if os.path.splitext(path)[1].lower() != ".sldprt":
            return {"ok": False, "rows": [{"status": "skip", "note": "yalnız parçalar boyanır"}]}
        hexv = str(o.get("hex") or "")
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", hexv):
            return {"ok": False, "rows": [{"status": "error", "note": "renk seçilmedi"}]}
        label = " ".join(x for x in (o.get("code"), o.get("name")) if x) or hexv.upper()
        with self._session(path) as doc:
            _apply_color(doc, hexv, self._app())
            if o.get("write_props", True):
                cpm = doc.Extension.CustomPropertyManager("")
                cpm.Add3(str(o.get("prop_name") or "Renk"), 30, label, 2)
                if o.get("finish"):
                    cpm.Add3(str(o.get("finish_prop") or "Yuzey"), 30, str(o["finish"]), 2)
            if o.get("save", True):
                r = doc.Save3(1, 0, 0)
                if not (r[0] if isinstance(r, tuple) else r):
                    return {"ok": False, "rows": [{"status": "error", "note": "kaydedilemedi (salt okunur olabilir)"}]}
        return {"ok": True, "rows": [{"status": "ok", "note": label + (f" · {o['finish']}" if o.get("finish") else "")}]}


SCALES = [(10, 1), (5, 1), (2, 1), (1, 1), (1, 2), (1, 5), (1, 10), (1, 20), (1, 50), (1, 100), (1, 200)]


def _area(w: float, h: float, framed: bool) -> tuple:
    """Görünüşler için kullanılabilir alan (m): sol, alt, sağ, üst. Antet sağ altta yer kaplar."""
    mg = 0.02
    return (mg + 0.01, mg + (0.06 if framed else 0.01), w * 0.66, h - mg - 0.01)


def pick_scale(dims: tuple, w: float, h: float, framed: bool = True) -> tuple:
    """Üç görünüşün (ön + üst + yan) kâğıda sığdığı en büyük standart ölçek."""
    x0, y0, x1, y1 = _area(w, h, framed)
    gap = 0.03
    dx, dy, dz = dims
    for num, den in SCALES:
        k = num / den
        if (dx + dz) * k + gap <= (x1 - x0) * 0.9 and (dy + dz) * k + gap <= (y1 - y0) * 0.9:
            return (num, den)
    return SCALES[-1]


def layout_views(dims: tuple, k: float, w: float, h: float, third: bool, framed: bool = True) -> list:
    """Ön, üst ve yan görünüş merkezleri. 1. açı: üst görünüş altta, sol görünüş sağda;
    3. açı: üst görünüş üstte, sağ görünüş sağda."""
    x0, y0, x1, y1 = _area(w, h, framed)
    gap = 0.03
    dx, dy, dz = (d * k for d in dims)
    bw, bh = dx + gap + dz, dy + gap + dz
    left = x0 + max(0.0, (x1 - x0 - bw) / 2)
    bottom = y0 + max(0.0, (y1 - y0 - bh) / 2)
    fx = left + dx / 2
    sx = left + dx + gap + dz / 2
    if third:
        fy = bottom + dy / 2
        ty = bottom + dy + gap + dz / 2
    else:
        fy = bottom + dz + gap + dy / 2
        ty = bottom + dz / 2
    return [(fx, fy), (fx, ty), (sx, fy)]


def sheet_format_for(sheet: str, choice) -> str:
    """choice: 'auto' -> SolidWorks'ün ISO antetlerinden kâğıda uygun olan (Türkçe varsa o), '' -> antetsiz,
    yol -> o dosya."""
    import glob
    if not choice:
        return ""
    if choice != "auto":
        return choice if os.path.exists(str(choice)) else ""
    name = f"{sheet.lower()} - iso.slddrt"
    for lang in ("turkish", "english"):
        hits = sorted(glob.glob(rf"C:\ProgramData\SOLIDWORKS\SOLIDWORKS 20*\lang\{lang}\sheetformat\{name}"), reverse=True)
        if hits:
            return hits[0]
    return ""


def re_profile(name: str) -> str:
    """'TUBE, SQUARE 30 X 30 X 2<1>' -> 'TUBE, SQUARE 30 X 30 X 2'."""
    import re
    return re.sub(r"<\d+>$", "", name).strip()


def next_rev(rev: str, style: str = "letter") -> str:
    """A -> B, Z -> AA, 01 -> 02, 9 -> 10, boş -> A / 01 (stile göre), R3 -> R4."""
    import re
    rev = str(rev or "").strip()
    if not rev:
        return "A" if style == "letter" else "01"
    mm = re.search(r"(\d+)$", rev)
    if mm:
        n = mm.group(1)
        return rev[:mm.start()] + str(int(n) + 1).zfill(len(n))
    if rev.isalpha():
        chars = list(rev.upper())
        i = len(chars) - 1
        while i >= 0:
            if chars[i] != "Z":
                chars[i] = chr(ord(chars[i]) + 1)
                return "".join(chars)
            chars[i] = "A"
            i -= 1
        return "A" + "".join(chars)
    return rev + "1"


def re_safe(s: str) -> str:
    import re
    return re.sub(r'[\\/:*?"<>|]+', "_", s).strip("_") or "x"


def _empty():
    import pythoncom
    return pythoncom.Empty


def install(bridge_cls, specs: list) -> None:
    for k, v in XBatchTools.__dict__.items():
        if callable(v) and not k.startswith("__") or isinstance(v, (staticmethod, classmethod)):
            setattr(bridge_cls, k, v)




def _clean_mat(v) -> str:
    """'Malzeme <belirli değil>' / 'Material <not specified>' -> ''."""
    v = str(v or "").strip()
    return "" if "<" in v else v

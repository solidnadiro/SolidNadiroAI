"""Pencereli toplu araçların ortak iş akışı: dosya dosya SolidWorks işi + sonunda rapor/birleştirme.

Yeni araç = `WINDOWS`'a bir kayıt + `sw_xbatch` içinde `t_<tool>(path, output_dir, options, qty, taken)`
+ istenirse `finish(rows, out_dir, options) -> {"report": yol, ...}`.
"""
from __future__ import annotations

import contextlib
import datetime as _dt
import os
import threading
import time
from pathlib import Path
from typing import Callable

from . import batch_ui, paths


def _xl_style(ws, widths: list[int]) -> None:
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    head = PatternFill("solid", fgColor="1F2937")
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = head
        c.alignment = Alignment(vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 30
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def _stamp_name(out_dir: Path, base: str, ext: str) -> Path:
    p = out_dir / f"{base}{ext}"
    i = 2
    while p.exists():
        p = out_dir / f"{base}_{i}{ext}"
        i += 1
    return p


# ---------------------------------------------------------------- 2) sac raporu
def finish_sheet_report(rows: list[dict], out_dir: Path, opts: dict) -> dict:
    from openpyxl import Workbook
    ok = [r for r in rows if r.get("status") == "ok"]
    if not ok:
        return {}
    wb = Workbook()
    ws = wb.active
    ws.title = "Sac raporu"
    extra = list(opts.get("props") or [])
    ws.append(["Parça", "Yapılandırma", "Adet", "Kalınlık (mm)", "Malzeme", "Açınım boyu (mm)", "Açınım eni (mm)",
               "Açınım alanı (m²)", "Toplam alan (m²)", "Büküm", "Büküm yarıçapı (mm)", "Kesme boyu (m)", "Delik/boşluk",
               "Kütle (kg)", "Toplam kütle (kg)", *extra, "Dosya"])
    for r in ok:
        q = int(r.get("qty") or 1)
        mass = r.get("mass_kg")
        ws.append([Path(r["file"]).stem, r.get("config") or "", q, r.get("thickness"), r.get("material") or "",
                   r.get("length"), r.get("width"), r.get("area_m2"), round((r.get("area_m2") or 0) * q, 4),
                   r.get("bends"), r.get("bend_radius"), r.get("cut_m"), r.get("cutouts"),
                   mass, round(mass * q, 3) if mass is not None else None,
                   *[(r.get("props") or {}).get(k, "") for k in extra], r["file"]])
    _xl_style(ws, [28, 16, 7, 11, 18, 13, 13, 12, 12, 8, 11, 11, 10, 10, 12, *[16] * len(extra), 60])
    # kalınlık + malzeme özeti (sac siparişi için)
    sm = wb.create_sheet("Kalınlık özeti")
    sm.append(["Kalınlık (mm)", "Malzeme", "Parça çeşidi", "Toplam adet", "Toplam açınım alanı (m²)", "Toplam kütle (kg)",
               "Toplam kesme boyu (m)", "Toplam büküm"])
    groups: dict[tuple, dict] = {}
    for r in ok:
        q = int(r.get("qty") or 1)
        g = groups.setdefault((r.get("thickness"), r.get("material") or ""), {"n": 0, "q": 0, "a": 0.0, "m": 0.0, "c": 0.0, "b": 0})
        g["n"] += 1
        g["q"] += q
        g["a"] += (r.get("area_m2") or 0) * q
        g["m"] += (r.get("mass_kg") or 0) * q
        g["c"] += (r.get("cut_m") or 0) * q
        g["b"] += (r.get("bends") or 0) * q
    for (th, mat), g in sorted(groups.items(), key=lambda kv: (kv[0][0] or 0, kv[0][1])):
        sm.append([th, mat, g["n"], g["q"], round(g["a"], 4), round(g["m"], 3), round(g["c"], 3), g["b"]])
    _xl_style(sm, [13, 20, 12, 12, 20, 16, 18, 12])
    target = _stamp_name(out_dir, opts.get("report_name") or f"Sac_raporu_{_dt.date.today():%Y%m%d}", ".xlsx")
    wb.save(target)
    return {"report": str(target)}


# ---------------------------------------------------------------- 5) PDF birleştirme
def finish_pdf(rows: list[dict], out_dir: Path, opts: dict) -> dict:
    if not opts.get("merge"):
        return {}
    from pypdf import PdfReader, PdfWriter
    pdfs = [r["out"] for r in rows if r.get("status") in ("ok", "skip") and str(r.get("out", "")).lower().endswith(".pdf")
            and os.path.exists(r["out"])]
    if opts.get("sort", "list") == "name":
        pdfs.sort(key=lambda p: Path(p).stem.lower())
    if not pdfs:
        return {}
    w = PdfWriter()
    for p in pdfs:
        start = len(w.pages)
        for page in PdfReader(p).pages:
            w.add_page(page)
        w.add_outline_item(Path(p).stem, start)  # yer imi: her resim için
    target = _stamp_name(out_dir, opts.get("merge_name") or f"Teknik_resimler_{_dt.date.today():%Y%m%d}", ".pdf")
    with open(target, "wb") as f:
        w.write(f)
    return {"report": str(target)}


# ---------------------------------------------------------------- 8) resimli malzeme listesi
def finish_bom(rows: list[dict], out_dir: Path, opts: dict) -> dict:
    from openpyxl import Workbook
    from openpyxl.drawing.image import Image as XLImage
    from openpyxl.styles import Alignment
    ok = [r for r in rows if r.get("status") == "ok"]
    if not ok:
        return {}
    wb = Workbook()
    wb.remove(wb.active)
    props = list(opts.get("props") or ["ParcaNo", "Tanim"])
    images = opts.get("images", True)
    by_asm: dict[str, list[dict]] = {}
    for r in ok:
        by_asm.setdefault(r.get("assembly") or "", []).append(r)
    if opts.get("merge_all") and len(by_asm) > 1:  # tüm montajların toplamı tek sayfada
        tot: dict[tuple, dict] = {}
        for r in ok:
            k = (r["file"].lower(), r.get("config", ""))
            if k in tot:
                tot[k]["qty"] += r["qty"]
            else:
                tot[k] = dict(r)
        by_asm = {"Toplam": list(tot.values()), **by_asm}
    used = set()
    for asm, items in by_asm.items():
        title = (Path(asm).stem if asm != "Toplam" else "Toplam")[:28] or "BOM"
        t, i = title, 2
        while t in used:
            t = f"{title[:25]}_{i}"
            i += 1
        used.add(t)
        ws = wb.create_sheet(t)
        head = ["No", *(["Resim"] if images else []), "Parça", "Yapılandırma", "Adet", *props, "Malzeme", "Kütle (kg)",
                "Toplam kütle (kg)", "Dosya"]
        ws.append(head)
        for n, r in enumerate(items, 1):
            p = r.get("props") or {}
            low = {k.lower(): v for k, v in p.items()}
            mass = r.get("mass_kg")
            ws.append([n, *([""] if images else []), Path(r["file"]).stem, r.get("config") or "", r["qty"],
                       *[low.get(k.lower(), "") for k in props], r.get("material") or "",
                       mass, round(mass * r["qty"], 3) if mass is not None else None, r["file"]])
            if images and r.get("image") and os.path.exists(r["image"]):
                img = XLImage(r["image"])
                k = 70 / max(img.height, 1)
                img.width, img.height = int(img.width * k), int(img.height * k)
                if img.width > 110:
                    k2 = 110 / img.width
                    img.width, img.height = 110, int(img.height * k2)
                ws.add_image(img, f"B{n + 1}")
                ws.row_dimensions[n + 1].height = 56
            for c in ws[n + 1]:
                c.alignment = Alignment(vertical="center", wrap_text=False)
        _xl_style(ws, [5, *([16] if images else []), 28, 14, 7, *[16] * len(props), 18, 10, 12, 60])
    target = _stamp_name(out_dir, opts.get("report_name") or f"Malzeme_listesi_{_dt.date.today():%Y%m%d}", ".xlsx")
    wb.save(target)
    return {"report": str(target)}


# ---------------------------------------------------------------- 13) sınırlayıcı kutu
def finish_bbox(rows: list[dict], out_dir: Path, opts: dict) -> dict:
    from openpyxl import Workbook
    ok = [r for r in rows if r.get("status") == "ok"]
    if not ok or not opts.get("excel", True):
        return {}
    wb = Workbook()
    ws = wb.active
    ws.title = "Dış ölçüler"
    ws.append(["Parça", "Yapılandırma", "Adet", "Biçim", "Ham ölçü", "Boy (mm)", "En (mm)", "Yükseklik (mm)", "Çap (mm)",
               "X (mm)", "Y (mm)", "Z (mm)", "Dosya"])
    for r in ok:
        cyl = r.get("shape") == "cyl"
        ws.append([Path(r["file"]).stem, r.get("config") or "", int(r.get("qty") or 1), "Silindir" if cyl else "Prizma",
                   r.get("size", ""), r["l"], None if cyl else r["w"], None if cyl else r["h"], r.get("d") if cyl else None,
                   r["x"], r["y"], r["z"], r["file"]])
    _xl_style(ws, [28, 14, 7, 10, 20, 11, 11, 13, 10, 10, 10, 10, 60])
    target = _stamp_name(out_dir, f"Dis_olculer_{_dt.date.today():%Y%m%d}", ".xlsx")
    wb.save(target)
    return {"report": str(target)}


# ---------------------------------------------------------------- 3) profil kesim optimizasyonu
def finish_profile_cuts(rows: list[dict], out_dir: Path, opts: dict) -> dict:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from . import cutopt
    from .sw_xbatch import fmt_mm
    items = [r for r in rows if r.get("status") == "ok" and r.get("length")]
    if not items:
        return {}
    stock = float(opts.get("stock_mm") or 6000)
    kerf = float(opts.get("kerf_mm") if opts.get("kerf_mm") is not None else 3)
    trim = float(opts.get("trim_mm") or 0)
    res = cutopt.plan(items, stock, kerf, trim, opts.get("stock_by_profile"))
    wb = Workbook()
    ws = wb.active
    ws.title = "Özet"
    ws.append(["Profil", "Malzeme", "Stok boy (mm)", "Çubuk adedi", "Parça adedi", "Gereken (m)", "Fire (%)", "Çok uzun"])
    for (prof, mat), r in res.items():
        ws.append([prof, mat, r["stock"], r["bar_count"], r["pieces"], round(r["need_mm"] / 1000, 3), r["waste_pct"],
                   len(r["too_long"]) or None])
    _xl_style(ws, [40, 18, 13, 12, 12, 12, 10, 10])
    ws2 = wb.create_sheet("Kesim listesi")
    ws2.append(["Parça", "Profil", "Malzeme", "Boy (mm)", "Adet", "Açı 1", "Açı 2"])
    for r in items:
        ws2.append([r.get("label") or Path(r.get("file", "")).stem, r["profile"], r.get("material") or "", r["length"],
                    r["qty"], r.get("angle1") or "", r.get("angle2") or ""])
    _xl_style(ws2, [24, 40, 18, 10, 7, 8, 8])
    ws3 = wb.create_sheet("Kesim planı")
    ws3.append(["Profil", "Çubuk", "Kesimler (mm)", "Kullanılan (mm)", "Artan (mm)"])
    band = PatternFill("solid", fgColor="F2F4F7")
    for n, ((prof, mat), r) in enumerate(res.items()):
        for i, b in enumerate(r["bars"], 1):
            grouped: list[list] = []  # art arda aynı boy ve parça: "1992 × 2 (Cerceve)"
            for c in b["cuts"]:
                lab = c[1] if opts.get("labels", True) else ""
                if grouped and grouped[-1][0] == c[0] and grouped[-1][1] == lab:
                    grouped[-1][2] += 1
                else:
                    grouped.append([c[0], lab, 1])
            cuts = " + ".join(fmt_mm(g[0]) + (f" × {g[2]}" if g[2] > 1 else "") + (f" ({g[1]})" if g[1] else "") for g in grouped)
            ws3.append([prof, f"{i}/{r['bar_count']}", cuts, b["used"], b["waste"]])
            if n % 2:
                for c in ws3[ws3.max_row]:
                    c.fill = band
        for p in r["too_long"]:
            ws3.append([prof, "—", f"{fmt_mm(p[0])} ({p[1]}) stoktan uzun", None, None])
            ws3[ws3.max_row][2].font = Font(color="B42318")
    _xl_style(ws3, [40, 8, 90, 14, 12])
    target = _stamp_name(out_dir, opts.get("report_name") or f"Profil_kesim_{_dt.date.today():%Y%m%d}", ".xlsx")
    wb.save(target)
    return {"report": str(target)}


# ---------------------------------------------------------------- 9) montaj ağacı şeması (HTML)
def _img_data(path: str) -> str:
    import base64
    if not path or not os.path.exists(path):
        return ""
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()


def tree_html(trees: list[dict], title: str) -> str:
    import html

    def node(n: dict) -> str:
        img = _img_data(n.get("image", ""))
        pic = f'<img src="{img}" alt="">' if img else '<div class="noimg"></div>'
        meta = " · ".join(x for x in (n.get("config") if n.get("config") not in ("", "Varsayılan", "Default") else "",
                                      n.get("material") or "") if x)
        kids = "".join(node(c) for c in n.get("children") or [])
        q = f'<span class="q">×{n["qty"]}</span>' if n.get("qty", 1) > 1 else ""
        sm = f"<small>{html.escape(meta)}</small>" if meta else ""
        sub = f"<ul>{kids}</ul>" if kids else ""
        kind = n.get("kind", "part")
        return f'<li><div class="card {kind}">{pic}<b>{html.escape(n["name"])}</b>{q}{sm}</div>{sub}</li>'
    body = "".join(f'<section><h2>{html.escape(t["name"])}</h2><div class="tree"><ul>{node(t)}</ul></div></section>' for t in trees)
    css = """body{font:13px Segoe UI,Arial,sans-serif;margin:24px;color:#1d2430;background:#f6f7f9}
h1{font-size:20px;margin:0 0 4px}h2{font-size:15px;margin:28px 0 8px}.sub{color:#667085;margin-bottom:12px}
.tree{overflow:auto;padding:8px 0 24px}.tree ul{display:flex;padding-top:18px;position:relative;margin:0;padding-left:0}
.tree li{list-style:none;position:relative;padding:18px 6px 0;display:flex;flex-direction:column;align-items:center}
.tree li::before,.tree li::after{content:"";position:absolute;top:0;right:50%;width:50%;height:18px;border-top:1px solid #b6bcc6}
.tree li::after{right:auto;left:50%;border-left:1px solid #b6bcc6}.tree li:only-child::before,.tree li:only-child::after{display:none}
.tree li:only-child{padding-top:0}.tree li:first-child::before,.tree li:last-child::after{border:0}
.tree li:last-child::before{border-right:1px solid #b6bcc6;border-radius:0 4px 0 0}.tree li:first-child::after{border-radius:4px 0 0 0}
.tree ul ul::before{content:"";position:absolute;top:0;left:50%;height:18px;border-left:1px solid #b6bcc6}
.tree>ul{padding-top:0}.tree>ul>li{padding-top:0}.tree>ul>li::before,.tree>ul>li::after{display:none}
.card{background:#fff;border:1px solid #d6dae1;border-radius:8px;padding:6px 8px;width:112px;text-align:center;
display:flex;flex-direction:column;align-items:center;gap:2px;box-shadow:0 1px 2px rgba(0,0,0,.05)}
.card.assembly{border-color:#c92a2a;border-width:1.5px}.card img,.noimg{width:96px;height:64px;object-fit:contain}
.noimg{background:#eef0f3;border-radius:4px}.card b{font-size:11.5px;word-break:break-word}.q{color:#c92a2a;font-weight:600}
.card small{color:#667085;font-size:10.5px}@media print{body{background:#fff}}"""
    return (f'<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f'<style>{css}</style></head><body><h1>{html.escape(title)}</h1>'
            f'<div class="sub">{_dt.date.today():%d.%m.%Y} · kırmızı çerçeve: alt montaj, ×n: o seviyedeki adet</div>{body}</body></html>')


def tree_page_size(trees: list[dict]) -> tuple[int, int]:
    """Şemanın tek sayfaya sığması için yaklaşık piksel boyutu (kart ~150 px geniş, seviye ~150 px)."""
    def leaves(n):
        k = n.get("children") or []
        return sum(leaves(c) for c in k) if k else 1

    def depth(n):
        k = n.get("children") or []
        return 1 + (max(depth(c) for c in k) if k else 0)
    w = max(leaves(t) for t in trees) * 150 + 80
    h = 110 + sum(depth(t) * 150 + 70 for t in trees)
    return max(w, 800), max(h, 500)


def _edge() -> str:
    import shutil
    for c in (os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
              os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
              os.path.expandvars(r"%LocalAppData%\Microsoft\Edge\Application\msedge.exe")):
        if os.path.exists(c):
            return c
    return shutil.which("msedge") or shutil.which("chrome") or ""


def render_html(html_path: Path, size: tuple[int, int], fmts: list[str]) -> tuple[dict, str]:
    """HTML'i Edge (başsız) ile tek sayfa PDF'e ve PNG/JPG resme çevirir. Dönüş: ({biçim: yol}, not)."""
    import subprocess
    import tempfile
    exe = _edge()
    if not exe:
        return {}, "PDF/resim için Microsoft Edge bulunamadı; HTML kaydedildi"
    w, h = size
    out: dict = {}
    src = html_path.read_text(encoding="utf-8")
    page = html_path.with_name(html_path.stem + "_sayfa.html")
    page.write_text(src.replace("</style>", f"@page{{size:{w}px {h}px;margin:0}}body{{margin:24px}}</style>", 1), encoding="utf-8")
    url = page.resolve().as_uri()
    with tempfile.TemporaryDirectory() as prof:
        base = [exe, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
                f"--user-data-dir={prof}", "--no-pdf-header-footer", "--run-all-compositor-stages-before-draw"]
        try:
            if "pdf" in fmts:
                pdf = html_path.with_suffix(".pdf")
                subprocess.run([*base, f"--print-to-pdf={pdf}", url], timeout=90, capture_output=True)
                if pdf.exists():
                    out["pdf"] = str(pdf)
            if {"png", "jpg"} & set(fmts):
                png = html_path.with_suffix(".png")
                subprocess.run([*base, f"--screenshot={png}", f"--window-size={w},{h}", url], timeout=90, capture_output=True)
                if png.exists():
                    if "jpg" in fmts:
                        from PIL import Image
                        jpg = html_path.with_suffix(".jpg")
                        with Image.open(png) as im:
                            im.convert("RGB").save(jpg, quality=90)
                        out["jpg"] = str(jpg)
                    if "png" in fmts:
                        out["png"] = str(png)
                    else:
                        png.unlink()
        except (subprocess.TimeoutExpired, OSError) as e:
            return out, f"PDF/resim alınamadı: {e}"
        finally:
            with contextlib.suppress(OSError):
                page.unlink()
    missing = [f for f in fmts if f in ("pdf", "png", "jpg") and f not in out]
    return out, ("alınamayan: " + ", ".join(missing).upper()) if missing else ""


def finish_asm_tree(rows: list[dict], out_dir: Path, opts: dict) -> dict:
    trees = [r["tree"] for r in rows if r.get("status") == "ok" and r.get("tree")]
    if not trees:
        return {}
    title = opts.get("report_name") or "Montaj ağacı"
    target = _stamp_name(out_dir, f"Montaj_agaci_{_dt.date.today():%Y%m%d}", ".html")
    target.write_text(tree_html(trees, title), encoding="utf-8")
    fmts = [f for f in (opts.get("formats") or ["html"]) if f in ("html", "pdf", "png", "jpg")]
    res: dict = {"report": str(target)}
    if set(fmts) - {"html"}:
        files, note = render_html(target, tree_page_size(trees), fmts)
        res["outputs"] = files
        if note:
            res["note"] = note
        if "html" not in fmts and files:
            res["report"] = files.get("pdf") or files.get("jpg") or files.get("png")
            target.unlink()
    return res


# ---------------------------------------------------------------- 16b) toplu görev çalıştırıcı (Excel raporu)
def finish_tasks(rows: list[dict], out_dir: Path, opts: dict) -> dict:
    if not rows or not opts.get("excel", True):
        return {}
    from openpyxl import Workbook
    from openpyxl.styles import PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Görevler"
    ws.append(["Dosya", "Görev", "Durum", "Not", "Klasör"])
    fill = {"ok": "E8F5E9", "skip": "F5F5F5", "error": "FDECEA"}
    for r in rows:
        ws.append([r.get("name", ""), r.get("task", ""), {"ok": "Tamam", "skip": "Atlandı", "error": "Hata"}.get(r.get("status"), ""),
                   r.get("note", ""), str(Path(r.get("file", "")).parent) if r.get("file") else ""])
        color = fill.get(r.get("status"))
        if color:
            for c in ws[ws.max_row]:
                c.fill = PatternFill("solid", fgColor=color)
    _xl_style(ws, [34, 34, 10, 60, 50])
    target = _stamp_name(out_dir, f"Toplu_gorev_raporu_{_dt.date.today():%Y%m%d}", ".xlsx")
    wb.save(target)
    return {"report": str(target)}


# ---------------------------------------------------------------- kayıt
WINDOWS: dict[str, dict] = {
    "sheet_flat": {"tool": "sheet_flat_file", "title": "Sac açınımı", "sub": "sac_acinim", "verb": "Açınım alınıyor"},
    "sheet_report": {"tool": "sheet_report_file", "title": "Sac raporu", "sub": "sac_rapor", "verb": "Okunuyor",
                     "finish": finish_sheet_report},
    "pdf": {"tool": "pdf_file", "title": "PDF oluştur", "sub": "pdf", "verb": "PDF yazılıyor", "finish": finish_pdf,
            "drawing_first": True},
    "props": {"tool": "props_file", "title": "Özel özellikler", "sub": "ozellik", "verb": "Yazılıyor"},
    "bom": {"tool": "bom_file", "title": "Resimli malzeme listesi", "sub": "malzeme_listesi", "verb": "Okunuyor",
            "finish": finish_bom},
    "profile_cuts": {"tool": "profile_cuts_file", "title": "Profil kesim optimizasyonu", "sub": "profil_kesim",
                     "verb": "Okunuyor", "finish": finish_profile_cuts},
    "drawing": {"tool": "drawing_file", "title": "Otomatik teknik resim", "sub": "teknik_resim", "verb": "Çiziliyor"},
    "titleblock": {"tool": "titleblock_file", "title": "Antet değiştir", "sub": "antet", "verb": "Değiştiriliyor"},
    "save_chain": {"tool": "save_chain_file", "title": "Kaydet ve çıktı al", "sub": "kayit_zinciri", "verb": "Kaydediliyor"},
    "tasks": {"tool": "tasks_file", "title": "Toplu görevler", "sub": "toplu_gorev", "verb": "Uygulanıyor",
              "finish": finish_tasks},
    "smart_save": {"tool": "smart_save_file", "title": "Gelişmiş kaydet", "sub": "gelismis_kayit", "verb": "Kaydediliyor"},
    "asm_tree": {"tool": "asm_tree_file", "title": "Montaj ağacı şeması", "sub": "montaj_agaci", "verb": "Okunuyor",
                 "finish": finish_asm_tree},
    "color": {"tool": "color_file", "title": "RAL renk ata", "sub": "renk", "verb": "Boyanıyor"},
    "bbox": {"tool": "bbox_file", "title": "Sınırlayıcı kutu", "sub": "dis_olcu", "verb": "Ölçülüyor",
             "finish": finish_bbox},
}


def out_dir_for(wid: str, given: str) -> Path:
    d = Path(given) if given else paths.OUTPUT_DIR() / WINDOWS[wid]["sub"] / time.strftime("%Y%m%d_%H%M%S")
    d.mkdir(parents=True, exist_ok=True)
    return d


def make_runner(bridge, wid: str, files: list[str], options: dict, qty: dict, out_dir: Path,
                cancel: threading.Event) -> Callable:
    """jobs.start'a verilecek fonksiyon: dosyaları sırayla işler, sonunda raporu yazar."""
    spec = WINDOWS[wid]
    taken: list[str] = []
    if spec.get("drawing_first"):  # model ve aynı adlı resmi birlikte seçildiyse resim bir kez işlenir
        drw = {os.path.splitext(f)[0].lower() for f in files if f.lower().endswith(".slddrw")}
        files = [f for f in files if f.lower().endswith(".slddrw") or os.path.splitext(f)[0].lower() not in drw]
    qty_low = {str(k).lower(): int(v or 1) for k, v in (qty or {}).items()}

    def one(path):
        r = bridge.run_tool(spec["tool"], {"path": path, "output_dir": str(out_dir), "options": options,
                                           "qty": qty_low.get(os.path.abspath(path).lower(), qty_low.get(path.lower(), 1)),
                                           "taken": list(taken)})
        rows = r.get("rows") or [{"status": "error", "note": r.get("error") or "bilinmeyen hata"}]
        taken.extend(x["out"] for x in rows if x.get("status") == "ok" and x.get("out"))
        return rows

    def run(report):
        res = batch_ui.run_files(files, one, report, cancel, spec.get("verb", "İşleniyor"))
        res["output_dir"] = str(out_dir)
        fin = spec.get("finish")
        if fin and not res.get("cancelled"):
            report(0.99, "Rapor yazılıyor…")
            try:
                res.update(fin(res["rows"], out_dir, options) or {})
            except Exception as e:  # noqa: BLE001
                res["error"] = f"Rapor yazılamadı: {e}"
        return res
    return run

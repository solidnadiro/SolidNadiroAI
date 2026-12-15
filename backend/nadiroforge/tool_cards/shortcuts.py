"""Kısayollar: toplu bileşen ekle, dosya geçmişi ve bilgileri, nerede kullanıldı, dosya konumunu aç.

Her biri hem araç kartı hem ajan aracıdır (@card_tool). Geçmiş ve 'nerede kullanıldı' sonuçları
çıktı klasörüne HTML rapor olarak yazılır ve açılır.
"""
from __future__ import annotations

import contextlib
import datetime as dt
import html
import os
import re
import subprocess
from pathlib import Path

from .registry import card_tool

EXTS = {".sldprt": 1, ".sldasm": 2, ".slddrw": 3}


def _out_dir(sub: str) -> Path:
    from .. import paths
    d = Path(paths.OUTPUT_DIR()) / sub
    d.mkdir(parents=True, exist_ok=True)
    return d


def _html_page(title: str, body: str) -> str:
    return f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>body{{font:13px Segoe UI,Arial;margin:24px;color:#1f2937}}h1{{font-size:18px}}h2{{font-size:15px;margin-top:22px}}
table{{border-collapse:collapse;width:100%;margin-top:6px}}th,td{{border:1px solid #d1d5db;padding:4px 8px;text-align:left;vertical-align:top}}
th{{background:#1f2937;color:#fff}}tr:nth-child(even) td{{background:#f9fafb}}.m{{color:#6b7280}}code{{font-size:12px}}</style></head>
<body><h1>{html.escape(title)}</h1>{body}<p class="m">SolidNadiro · {dt.datetime.now():%d.%m.%Y %H:%M}</p></body></html>"""


def _write_report(sub: str, stem: str, title: str, body: str) -> str:
    p = _out_dir(sub) / f"{stem}_{dt.datetime.now():%Y%m%d_%H%M%S}.html"
    p.write_text(_html_page(title, body), encoding="utf-8")
    with contextlib.suppress(Exception):
        os.startfile(str(p))  # noqa: S606  (kullanıcının kendi bilgisayarında raporu açar)
    return str(p)


def _active_path(bridge) -> str:
    from ..sw_tools import SwError, m
    doc = bridge._active()
    if doc is None:
        raise SwError("SolidWorks'te açık belge yok")
    p = str(m(doc, "GetPathName") or "")
    if not p:
        raise SwError("Belge henüz kaydedilmemiş")
    return p


# ------------------------------------------------------------------ dosya konumunu aç
@card_tool("open_file_location", category="data", title="Dosya konumunu aç",
            desc="Etkin belgenin (ya da verilen dosyanın) bulunduğu klasörü Gezgin'de açar ve dosyayı seçer.",
            parameters={"type": "object", "properties": {
                "path": {"type": "string", "description": "Dosya yolu; boşsa SolidWorks'teki etkin belge"}}},
            keywords="kısayol dosya konumu klasör gezgin aç göster")
def open_file_location(bridge, path: str = "") -> dict:
    p = path or _active_path(bridge)
    if not os.path.exists(p):
        return {"ok": False, "error": f"Dosya yok: {p}"}
    subprocess.Popen(["explorer", "/select,", os.path.abspath(p)])  # noqa: S603,S607
    return {"ok": True, "message": f"{Path(p).name} Gezgin'de gösterildi"}


# ------------------------------------------------------------------ dosya geçmişi ve bilgileri
@card_tool("file_history", category="data", title="Dosya geçmişi ve bilgileri",
            desc="Etkin belgenin unsur geçmişini (oluşturma ve değişiklik tarihleri, kim oluşturdu), "
                 "kaydedildiği SolidWorks sürümlerini ve dosya bilgilerini HTML rapor olarak açar.",
            parameters={"type": "object", "properties": {
                "path": {"type": "string", "description": "Dosya yolu; boşsa etkin belge"}}},
            keywords="kısayol dosya geçmişi bilgi unsur tarih sürüm versiyon oluşturan")
def file_history(bridge, path: str = "") -> dict:
    from ..sw_tools import m, qi
    p = path or _active_path(bridge)
    sw = bridge._app()
    st = os.stat(p)
    versions = []
    with contextlib.suppress(Exception):
        versions = [str(v) for v in (sw.VersionHistory(p) or ())]
    feats = []
    summ = {}
    with bridge._session(p) as doc:
        for i, k in ((2, "Yazar"), (5, "Son kaydeden"), (6, "Oluşturma"), (7, "Son kayıt")):
            with contextlib.suppress(Exception):
                summ[k] = str(doc.SummaryInfo(i) or "")
        f = qi(doc.FirstFeature(), "IFeature")
        while f is not None:
            row = {"name": str(f.Name), "type": str(m(f, "GetTypeName2") or "")}
            for k, attr in (("created", "DateCreated"), ("modified", "DateModified"), ("by", "CreatedBy")):
                with contextlib.suppress(Exception):
                    row[k] = str(getattr(f, attr) or "")
            feats.append(row)
            f = qi(f.GetNextFeature(), "IFeature")
    info = [("Dosya", p), ("Boyut", f"{st.st_size / 1024:.0f} KB"),
            ("Diskte oluşturma", f"{dt.datetime.fromtimestamp(st.st_ctime):%d.%m.%Y %H:%M}"),
            ("Diskte değişiklik", f"{dt.datetime.fromtimestamp(st.st_mtime):%d.%m.%Y %H:%M}"),
            *[(k, v) for k, v in summ.items() if v]]
    e = html.escape
    body = ("<h2>Dosya bilgileri</h2><table>" + "".join(f"<tr><th style='width:180px'>{e(k)}</th><td>{e(v)}</td></tr>" for k, v in info)
            + "</table><h2>Kaydedildiği SolidWorks sürümleri</h2>"
            + ("<table><tr><th>#</th><th>Sürüm</th></tr>" + "".join(f"<tr><td>{i}</td><td>{e(v)}</td></tr>" for i, v in enumerate(versions, 1)) + "</table>"
               if versions else "<p class='m'>Sürüm bilgisi okunamadı.</p>")
            + "<h2>Unsur geçmişi</h2><table><tr><th>Unsur</th><th>Tür</th><th>Oluşturma</th><th>Değişiklik</th><th>Oluşturan</th></tr>"
            + "".join(f"<tr><td>{e(r['name'])}</td><td class='m'>{e(r['type'])}</td><td>{e(r.get('created', ''))}</td>"
                      f"<td>{e(r.get('modified', ''))}</td><td>{e(r.get('by', ''))}</td></tr>" for r in feats) + "</table>")
    rep = _write_report("dosya_gecmisi", Path(p).stem, f"Dosya geçmişi: {Path(p).name}", body)
    return {"ok": True, "report": rep, "features": len(feats), "versions": versions}


# ------------------------------------------------------------------ nerede kullanıldı
def _paths(v) -> list[str]:
    """Liste ya da ';' / ',' / satır ile ayrılmış metin -> yollar (arayüz liste, ajan metin gönderebilir)."""
    items = v if isinstance(v, (list, tuple)) else re.split(r"[;\n]|,(?=\s*[A-Za-z]:\\)", str(v or ""))
    return [str(x).strip().strip('"') for x in items if str(x).strip()]


@card_tool("where_used", category="bom", title="Nerede kullanıldı",
            desc="Bir parça ya da alt montajın hangi montaj ve teknik resimlerde kullanıldığını bulur. "
                 "Seçilen klasörlerdeki (boşsa dosya dizinindeki) montaj ve resimlerin başvurularına bakar.",
            parameters={"type": "object", "properties": {
                "path": {"type": "string", "description": "Aranan dosya; boşsa etkin belge"},
                "folders": {"type": "string", "description": "Aranacak klasörler (; ile ayırın); boşsa dosya dizini klasörleri ve dosyanın klasörü"},
                "recursive": {"type": "boolean", "description": "Alt klasörler dahil", "default": True}}},
            long=True, keywords="kısayol nerede kullanıldı referans montaj resim başvuru where used")
def where_used(bridge, path: str = "", folders: str = "", recursive: bool = True) -> dict:
    from .. import file_index
    p = os.path.abspath(path or _active_path(bridge))
    target = p.lower()
    roots = _paths(folders)
    if not roots:
        roots = [str(Path(p).parent)]
        with contextlib.suppress(Exception):
            roots += list(file_index.roots())
    cands: list[str] = []
    seen = set()
    for r in roots:
        if not os.path.isdir(r):
            continue
        it = Path(r).rglob("*") if recursive else Path(r).glob("*")
        for f in it:
            s = str(f)
            if f.suffix.lower() in (".sldasm", ".slddrw") and not f.name.startswith("~$") and s.lower() not in seen:
                seen.add(s.lower())
                cands.append(s)
            if len(cands) > 5000:
                break
    sw = bridge._app()
    hits = []
    for c in cands:
        if c.lower() == target:
            continue
        deps = ()
        with contextlib.suppress(Exception):
            deps = sw.GetDocumentDependencies2(c, False, False, False) or ()
        paths = [str(d) for i, d in enumerate(deps) if i % 2 == 1]
        if any(os.path.abspath(d).lower() == target for d in paths if d):
            hits.append({"file": c, "kind": "montaj" if c.lower().endswith(".sldasm") else "teknik resim"})
    e = html.escape
    body = (f"<p>Aranan: <code>{e(p)}</code><br><span class='m'>{len(cands)} montaj/resim tarandı: "
            f"{e('; '.join(roots))}</span></p>"
            + ("<table><tr><th>Tür</th><th>Dosya</th><th>Klasör</th></tr>"
               + "".join(f"<tr><td>{e(h['kind'])}</td><td>{e(Path(h['file']).name)}</td><td class='m'>{e(str(Path(h['file']).parent))}</td></tr>" for h in hits)
               + "</table>" if hits else "<p><b>Hiçbir montaj ya da resimde kullanılmıyor.</b></p>"))
    rep = _write_report("nerede_kullanildi", Path(p).stem, f"Nerede kullanıldı: {Path(p).name}", body)
    return {"ok": True, "report": rep, "found": len(hits), "scanned": len(cands), "used_in": [h["file"] for h in hits]}


# ------------------------------------------------------------------ toplu bileşen ekle
@card_tool("insert_components", category="bom", title="Toplu bileşen ekle",
            desc="Bir klasördeki (ya da listedeki) parça ve montajları etkin montaja yan yana dizerek ekler; "
                 "adet ve aralık verilebilir.",
            parameters={"type": "object", "properties": {
                "folder": {"type": "string", "description": "Eklenecek dosyaların klasörü"},
                "files": {"type": "string", "description": "Ya da dosya yolları (; ile ayırın)"},
                "recursive": {"type": "boolean", "description": "Alt klasörler dahil", "default": False},
                "qty": {"type": "integer", "description": "Her dosyadan kaç adet", "default": 1},
                "spacing_mm": {"type": "number", "description": "Bileşenler arası boşluk (mm)", "default": 50},
                "config": {"type": "string", "description": "Kullanılacak yapılandırma (boşsa her dosyanın etkin olanı)"}},
                "required": []},
            long=True, keywords="kısayol bileşen ekle toplu montaja parça ekle insert component")
def insert_components(bridge, folder: str = "", files: str = "", recursive: bool = False, qty: int = 1,
                      spacing_mm: float = 50, config: str = "") -> dict:
    from ..sw_tools import SwError, m, qi
    asm = bridge._active()
    if asm is None or m(asm, "GetType") != 2:
        raise SwError("Önce bileşenlerin ekleneceği montajı SolidWorks'te açın")
    asm_path = str(m(asm, "GetPathName") or "").lower()
    lst = _paths(files)
    if folder:
        it = Path(folder).rglob("*") if recursive else Path(folder).glob("*")
        lst += sorted(str(f) for f in it if f.suffix.lower() in (".sldprt", ".sldasm") and not f.name.startswith("~$"))
    lst = [f for f in dict.fromkeys(lst) if os.path.exists(f) and os.path.abspath(f).lower() != asm_path]
    if not lst:
        raise SwError("Eklenecek parça/montaj bulunamadı")
    sw = bridge._app()
    a = qi(asm, "IAssemblyDoc")
    x = 0.0
    step = max(0.0, float(spacing_mm or 0)) / 1000.0
    added, errors = [], []
    for f in lst:
        typ = EXTS.get(Path(f).suffix.lower())
        d = sw.GetOpenDocumentByName(os.path.abspath(f))
        if d is None:
            r = sw.OpenDoc6(os.path.abspath(f), typ, 1 | 64, "", 0, 0)  # sessiz + görünmez (yalnız bellekte)
            d = r[0] if isinstance(r, tuple) else r
        if d is None:
            errors.append(f"{Path(f).name}: açılamadı")
            continue
        md = qi(d, "IModelDoc2")
        size = 0.1
        with contextlib.suppress(Exception):
            b = md.GetPartBox(True) if typ == 1 else md.Extension.GetBox(True)  # noqa
            if b:
                size = max(abs(b[3] - b[0]), 0.001)
        cfg = config or ""
        for _ in range(max(1, int(qty or 1))):
            comp = a.AddComponent5(os.path.abspath(f), 0, "", False, cfg, x + size / 2, 0.0, 0.0)
            if comp is None:
                errors.append(f"{Path(f).name}: eklenemedi" + (f" (yapılandırma '{cfg}' yok olabilir)" if cfg else ""))
                break
            added.append(Path(f).name)
            x += size + step
    with contextlib.suppress(Exception):
        asm.ViewZoomtofit2()
    return {"ok": bool(added), "added": len(added), "files": len(lst), "errors": errors,
            "message": f"{len(added)} bileşen eklendi" + (f", {len(errors)} hata" if errors else "")}

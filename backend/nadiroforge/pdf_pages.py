"""PDF teknik resim sayfaları -> PNG (pypdfium2; tamamen yerel). Resim sekmesi seçilen sayfayı normal görsel gibi okur."""
from __future__ import annotations

import io
import json
import math
import re
import threading
import uuid
from pathlib import Path

from PIL.PngImagePlugin import PngInfo

from . import paths

MAX_SIDE = 3600  # px: küçük ölçü yazıları OCR ile okunsun, sayfa belleği makul kalsın
_LOCK = threading.Lock()  # PDFium iş parçacığı güvenli değil


def _dir() -> Path:
    return paths.ensure_dir(paths.OUTPUT_DIR() / "import" / "pdf")


def _file(pid: str) -> Path:
    p = _dir() / f"{pid}.pdf"
    if not re.fullmatch(r"[0-9a-f]{12}", pid) or not p.exists():
        raise FileNotFoundError("PDF bulunamadı; yeniden yükleyin")
    return p


def add(data: bytes) -> dict:
    """PDF'i saklar -> {"id", "pages"}. Bozuk ya da parolalı PDF ValueError verir."""
    import pypdfium2 as pdfium
    with _LOCK:
        try:
            doc = pdfium.PdfDocument(data)
            n = len(doc)
            doc.close()
        except pdfium.PdfiumError as e:
            raise ValueError("PDF açılamadı (bozuk ya da parolalı)") from e
    if not n:
        raise ValueError("PDF boş")
    pid = uuid.uuid4().hex[:12]
    (_dir() / f"{pid}.pdf").write_bytes(data)
    return {"id": pid, "pages": n}


def page_texts(pg, scale: float) -> list[dict]:
    """PDF'in kendi yazı katmanı -> OCR ile aynı biçimde yazılar (piksel kutusu, dikey mi). CAD'den çıkan PDF'te ölçüler
    birebir okunur. Yazılar eğriye çevrilmişse liste boştur ve OCR kullanılır."""
    import pypdfium2.raw as c
    if pg.get_rotation():
        return []
    tp, H = pg.get_textpage(), pg.get_size()[1]
    x_off, y_off = pg.get_mediabox()[0], pg.get_mediabox()[1]
    runs: list[dict] = []
    space = False
    for i in range(tp.count_chars()):
        ch = chr(c.FPDFText_GetUnicode(tp, i))
        if ch.isspace():
            space = True
            continue
        ang = c.FPDFText_GetCharAngle(tp, i)
        l, b, r, t = tp.get_charbox(i, loose=True)
        l, r, b, t = l - x_off, r - x_off, b - y_off, t - y_off
        if r <= l or t <= b:
            continue
        ux, uy = math.cos(ang), -math.sin(ang)  # PDFium açısı saat yönünde artar
        cx, cy = (l + r) / 2, (b + t) / 2
        half = (abs(ux) * (r - l) + abs(uy) * (t - b)) / 2
        h = abs(uy) * (r - l) + abs(ux) * (t - b)
        along, cross = cx * ux + cy * uy, cx * uy - cy * ux
        q = runs[-1] if runs else None
        if q and abs(q["ang"] - ang) < 0.05 and abs(q["cross"] - cross) < 0.4 * h and \
                -0.3 * h < along - half - q["end"] < (0.9 if space else 0.45) * h:
            q["text"] += (" " if space else "") + ch
            q["end"] = along + half
            q["b"] = [min(q["b"][0], l), min(q["b"][1], b), max(q["b"][2], r), max(q["b"][3], t)]
        else:
            runs.append({"text": ch, "ang": ang, "cross": cross, "end": along + half, "b": [l, b, r, t]})
        space = False
    out = []
    for q in runs:
        txt = re.sub(r"^n(?=\.?\d)", "Ø", q["text"].replace("\ufffd", "°"))  # GDT yazı tipinde Ø = "n"
        l, b, r, t = q["b"]
        deg = round(math.degrees(q["ang"])) % 180
        out.append({"text": txt, "conf": 1.0, "box": [round(v * scale, 1) for v in (l, H - t, r, H - b)],
                    "vertical": 45 < deg < 135, "angle": 90 if 45 < deg < 135 else 0, "pdf": True})
    return out


def render(pid: str, page: int, max_side: int = MAX_SIDE) -> bytes:
    """Sayfa (1'den başlar) -> PNG."""
    import pypdfium2 as pdfium
    f = _file(pid)
    with _LOCK:
        doc = pdfium.PdfDocument(f)
        try:
            if not 1 <= page <= len(doc):
                raise ValueError(f"Sayfa yok: {page}")
            pg = doc[page - 1]
            scale = max(100, min(int(max_side), MAX_SIDE)) / max(pg.get_size())
            im = pg.render(scale=scale).to_pil().convert("RGB")
            texts = page_texts(pg, scale) if im.width > 1000 or im.height > 1000 else []
        finally:
            doc.close()
    buf = io.BytesIO()
    meta = PngInfo()
    if texts:  # yazı katmanı görselin içinde taşınır; drawing_pipeline._load okur
        meta.add_itxt("nf.texts", json.dumps(texts, ensure_ascii=False))
    im.save(buf, "PNG", pnginfo=meta)
    return buf.getvalue()

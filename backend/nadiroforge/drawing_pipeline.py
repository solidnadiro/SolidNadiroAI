"""Yerel teknik resim okuma hattı: klasik görüntü işleme + OCR + görünüş başına görsel model + metin modeli.

Tek bir görsel model bütün paftayı küçültülmüş hâlde okurken ölçüleri ve kesitleri karıştırır. Bu hat işi böler:
1. Görünüş ayırma (OpenCV): çerçeve ve antet atılır, çizgiler genişletilip her görünüş ölçüleriyle ayrı bölge olur.
2. Ölçü okuma (RapidOCR, PaddleOCR modelleri ONNX ile): yatay ve 90° döndürülmüş metin, kesin sayılar ve konumları.
3. Görünüş yorumu: her görünüş kendi kırpıntısıyla (tam çözünürlük) ve kendi ölçü listesiyle görsel modele sorulur.
4. Birleştirme: metin modeli görünüş yorumlarını ve ölçüleri mühendislik tarifine, sonra parça şemasına çevirir.
"""
from __future__ import annotations

import contextvars
import logging
import re

import numpy as np

log = logging.getLogger("nadiroforge.pipeline")
_OCR = None

NUM_RE = re.compile(r"^(?:[ØøΦφ⌀]|R|M|\d)[\d.,xX×°]*\d?$")
INCH = 25.4
# PDF'ten gelen sayfanın kendi yazıları ((en, boy), yazılar): varsa OCR yerine bunlar kullanılır
_PDF_TEXTS: contextvars.ContextVar = contextvars.ContextVar("pdf_texts", default=None)
# Çalışan işin resim birimi ("mm" | "inch"). İnç resimde okunan ölçüler görünüşlere yazılırken mm'ye çevrilir,
# bundan sonraki bütün adımlar (ölçek, profil, model) hep mm görür. Önizleme ham değeri gösterir.
UNIT: contextvars.ContextVar[str] = contextvars.ContextVar("drawing_unit", default="mm")


def to_mm(text: str, unit: str | None = None) -> str:
    """Okunan ölçü yazısını mm'ye çevirir: 'Ø0.75' -> 'Ø19.05'. Açı (°) ve diş (M8) değişmez."""
    if (unit or UNIT.get()) != "inch" or "°" in text or text.startswith("M"):
        return text
    m = re.match(r"^(\d+[xX×])?([ØR]?)(\d+(?:\.\d+)?)$", text)
    if not m:
        return text
    return f"{m.group(1) or ''}{m.group(2)}{round(float(m.group(3)) * INCH, 4):g}"


def detect_units(texts: list[dict]) -> str:
    """Antetteki/notlardaki birim: 'UNITS: INCH', 'dimensions are in inches', ya da inç işaretli (") ölçüler."""
    words = [str(t.get("text", "")) for t in texts]
    if any(re.search(r"\b(inch(es)?|inç|IN\.)(?!\w)", w, re.I) for w in words):
        # iki birimli antet ("INCH [MM]") ana birimi önce yazar
        both = next((w for w in words if re.search(r"\binch", w, re.I) and re.search(r"\bmm\b|millimet", w, re.I)), "")
        if both and re.search(r"\bmm\b|millimet", both, re.I).start() < re.search(r"\binch", both, re.I).start():
            return "mm"
        return "inch"
    marked = sum(1 for w in words if re.fullmatch(r"\W?\d*[.,]?\d+\s*[\"”″]", w.strip()))
    return "inch" if marked >= 2 else "mm"


# Kullanıcının Resim sekmesinde düzelttikleri (orijinal görsel pikselinde): görünüş kutuları + etiketleri ve
# modele girmeyecek (devre dışı) ölçüler. find_views bunları okunan görüntünün ölçeğine çevirip kullanır.
_OVR: dict = {"size": None, "views": None, "skip": [], "add": []}
LABELS = ("front", "top", "right", "left", "bottom", "back", "iso")


def set_overrides(size=None, views=None, skip=None, add=None) -> None:
    _OVR.update(size=tuple(size) if size else None, views=[v for v in views or [] if v.get("box")] or None,
                skip=list(skip or []), add=[a for a in add or [] if _clean_dim(str(a.get("text", "")))])


def clear_overrides() -> None:
    set_overrides()


def _skipped(d: str, x: float, y: float, k: float, ky: float | None = None) -> bool:
    ky = k if ky is None else ky
    tol = 25 * max(k, ky)
    return any(str(s.get("text")) == d and abs(float(s.get("x", -1e9)) * k - x) < tol
               and abs(float(s.get("y", -1e9)) * ky - y) < tol for s in _OVR["skip"])


def _ocr():
    global _OCR
    if _OCR is None:
        from rapidocr_onnxruntime import RapidOCR
        _OCR = RapidOCR()
    return _OCR


def _embedded(data: bytes):
    """pdf_pages.render'ın PNG içine koyduğu yazı katmanı -> ((en, boy), yazılar) ya da None."""
    if b"nf.texts" not in data[:4096]:
        return None
    try:
        import io
        import json
        from PIL import Image
        im = Image.open(io.BytesIO(data))
        rows = [t for t in json.loads(im.text["nf.texts"]) if isinstance(t.get("text"), str) and len(t["box"]) == 4]
        return (im.size, rows) if sum(bool(re.search(r"\d", t["text"])) for t in rows) >= 3 else None
    except Exception as e:  # noqa: BLE001
        log.warning("PDF yazı katmanı: %s", e)
        return None


def _load(data: bytes):
    import cv2
    _PDF_TEXTS.set(_embedded(data))
    arr = np.frombuffer(data, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("görsel okunamadı")
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    if float(np.median(g)) < 100:  # koyu zeminli CAD ekranı: renkli çizgiler -> siyah, zemin -> beyaz
        v = img.max(axis=2)
        img = cv2.cvtColor(255 - v, cv2.COLOR_GRAY2BGR)
    else:  # kâğıt sarısı/lekeli tarama: zemini beyaza çek
        bg = float(np.percentile(g, 90))
        if bg < 235:
            g2 = np.clip(g.astype(np.float32) * (255.0 / max(bg, 1)), 0, 255).astype(np.uint8)
            img = cv2.cvtColor(g2, cv2.COLOR_GRAY2BGR)
    return img


def upscale(img, target: int = 2400):
    """Küçük (ekran görüntüsü, internetten) resimleri büyütür: OCR ve çizgi kalınlığı ayrımı için."""
    import cv2
    s = target / max(img.shape[:2])
    if s <= 1.15:
        return img, 1.0
    s = min(s, 4.0)
    return cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC), s


def read_texts(img, angles=(0, 90, 45, -45)) -> list[dict]:
    """OCR'ı birkaç açıda çalıştırır (yatay, dikey, eğik çap/yarıçap yazıları); tekrarları birleştirir.
    Sayfa PDF'ten geldiyse yazılar PDF'in kendisinden alınır (birebir doğru, OCR gerekmez)."""
    import cv2
    own = _PDF_TEXTS.get()
    if own:
        (w, h), rows = own
        k = img.shape[1] / w
        if abs(img.shape[0] / h - k) < 0.01 * k:  # sayfanın tamamı (kırpıntı değil)
            return [{**t, "box": [v * k for v in t["box"]], "crop": True} for t in rows]
    H, W = img.shape[:2]
    out: list[dict] = []
    for ang in angles:
        if ang == 0:
            im, Minv = img, None
        else:
            M = cv2.getRotationMatrix2D((W / 2, H / 2), ang, 1.0)
            c, s = abs(M[0, 0]), abs(M[0, 1])
            nW, nH = int(H * s + W * c), int(H * c + W * s)
            M[0, 2] += nW / 2 - W / 2
            M[1, 2] += nH / 2 - H / 2
            im = cv2.warpAffine(img, M, (nW, nH), borderValue=(255, 255, 255))
            Minv = cv2.invertAffineTransform(M)
        res, _ = _ocr()(im)
        for box, txt, conf in res or []:
            b = np.array(box, dtype=float)
            bw, bh = np.ptp(b[:, 0]), np.ptp(b[:, 1])  # okunduğu çerçevedeki kutu: uzun kenar yazı yönü
            across = len(txt.strip()) >= 2 and bh > 1.15 * bw
            if Minv is not None:
                b = (Minv[:, :2] @ b.T).T + Minv[:, 2]
            x0, y0, x1, y1 = b[:, 0].min(), b[:, 1].min(), b[:, 0].max(), b[:, 1].max()
            vert = (abs(ang) == 90) != across if ang in (0, 90, -90) else False
            out.append({"text": txt.strip(), "conf": float(conf), "box": [x0, y0, x1, y1],
                        "vertical": vert, "angle": ang})
    tol = max(15.0, 0.008 * max(H, W))
    merged: list[dict] = []
    for t in sorted(out, key=lambda t: (t["angle"] not in (0, 90, -90), -t["conf"])):
        cx, cy = (t["box"][0] + t["box"][2]) / 2, (t["box"][1] + t["box"][3]) / 2
        dup = next((m for m in merged if abs((m["box"][0] + m["box"][2]) / 2 - cx) < tol
                    and abs((m["box"][1] + m["box"][3]) / 2 - cy) < tol), None)
        if dup is None:
            merged.append(t)
        elif len(t["text"]) > len(dup["text"]) and t["conf"] > 0.9 and t["angle"] in (0, 90, -90):
            dup.update(t)
    # aynı yazının kısmi okuması ("35" içinde "3"): kutusu büyük ölçüde başka bir yazının içinde ve metni onun parçası
    def _inside(a, b):
        ix = max(0.0, min(a["box"][2], b["box"][2]) - max(a["box"][0], b["box"][0]))
        iy = max(0.0, min(a["box"][3], b["box"][3]) - max(a["box"][1], b["box"][1]))
        ar = max(1.0, (a["box"][2] - a["box"][0]) * (a["box"][3] - a["box"][1]))
        return ix * iy / ar > 0.6
    merged = [t for t in merged if not any(o is not t and len(o["text"]) > len(t["text"])
                                           and t["text"].strip("ØøΦφ⌀R") in o["text"] and _inside(t, o) for o in merged)]
    # eğik OCR bazen çizimin büyük bir bölümünü tek "yazı" sanar: kutusu harf boyuna göre dev olanları at
    if len(merged) >= 3:
        hs = sorted(min(t["box"][2] - t["box"][0], t["box"][3] - t["box"][1]) for t in merged)
        hmed = hs[len(hs) // 2]
        merged = [t for t in merged if min(t["box"][2] - t["box"][0], t["box"][3] - t["box"][1]) <= 4 * hmed
                  and (t["box"][2] - t["box"][0]) * (t["box"][3] - t["box"][1]) <= 40 * hmed * hmed * max(1, len(t["text"]))]
    return merged


def _clean_dim(s: str) -> str | None:
    s = s.replace(" ", "").replace("⌀", "Ø").replace("ø", "Ø").replace("Φ", "Ø").replace("φ", "Ø").replace("ф", "Ø").replace("@", "Ø")
    s = s.replace(",", ".")
    if re.fullmatch(r"[ØR]?\d*\.?\d+[\"”″]", s):  # inç işareti
        s = s[:-1]
    s = re.sub(r"^([ØR]?)\.(?=\d)", r"\g<1>0.", s)  # ".93" -> "0.93"
    if re.match(r"^[Oo]\d", s):  # Ø çoğu yazı tipinde O okunur
        s = "Ø" + s[1:]
    if re.match(r"^0(?:[1-9]\d*|0)(?:\.\d+)?$", s) and len(s) >= 3 and s != "00":  # "060" -> Ø60 (OCR Ø işaretini 0 okur)
        s = "Ø" + s[1:]
    if not re.search(r"\d", s) or not NUM_RE.match(s) or re.match(r"^00\d", s):  # "001": parça/sayfa numarası
        return None
    return s


def _box_dist(b, x, y) -> float:
    dx = max(b[0] - x, 0, x - b[2])
    dy = max(b[1] - y, 0, y - b[3])
    return (dx * dx + dy * dy) ** 0.5


def _nearest_view(views, x, y, W, H):
    """Ölçü yazısı en yakın görünüşe aittir (görünüşün dışına yazılmış ölçüler dahil)."""
    best = min(views, key=lambda v: _box_dist(v["box"], x, y), default=None)
    if best is None or _box_dist(best["box"], x, y) > 0.12 * max(W, H):
        return None
    return best


def reread_boxes(img, boxes, texts: list[dict], targets=(800, 1000, 1200, 1600)) -> int:
    """Kutuların içini birkaç büyütmede (beyaz kenarlı) yeniden okur: sayfa ölçeğinde kaçan küçük ölçü yazıları
    (çizgiye yapışık "10" gibi) kırpıntıda okunur. En az iki büyütmenin aynı yerde aynı sayıyı okuduğu yazılar
    texts listesine eklenir (tek okumalık "19", "i9." gibi yanlışlar elenir)."""
    import cv2
    H, W = img.shape[:2]
    hmed = sorted(min(t["box"][2] - t["box"][0], t["box"][3] - t["box"][1]) for t in texts)[len(texts) // 2] if texts else 20
    added = 0
    for b in boxes:
        x0, y0 = max(0, int(b[0])), max(0, int(b[1]))
        x1, y1 = min(W, int(b[2])), min(H, int(b[3]))
        if x1 - x0 < 20 or y1 - y0 < 20:
            continue
        crop = img[y0:y1, x0:x1]
        reads = []
        for tgt in targets:
            k = tgt / max(crop.shape[:2])
            big = cv2.resize(crop, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
            pad = 40
            big = cv2.copyMakeBorder(big, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(255, 255, 255))
            try:
                found = read_texts(big, angles=(0, 90))
            except Exception as e:  # noqa: BLE001
                log.warning("kutu yeniden okunamadı: %s", e)
                continue
            for t in found:
                d = _clean_dim(t["text"])
                if d:
                    bx = [(t["box"][0] - pad) / k + x0, (t["box"][1] - pad) / k + y0,
                          (t["box"][2] - pad) / k + x0, (t["box"][3] - pad) / k + y0]
                    reads.append((d, bx, t))
        used = set()
        for i, (d, bx, t) in enumerate(reads):
            if i in used:
                continue
            cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
            near = lambda q: abs((q[0] + q[2]) / 2 - cx) < 1.2 * hmed and abs((q[1] + q[3]) / 2 - cy) < 1.2 * hmed  # noqa: E731
            same = [j for j, r in enumerate(reads) if j not in used and r[0] == d and near(r[1])]
            used.update(same)
            sure = max(reads[j][2]["conf"] for j in same) >= 0.97 and re.fullmatch(r"\d{2,}", d)
            if (len(same) < 2 and not sure) or any(near(o["box"]) for o in texts):
                continue  # tek okuma ya da orada zaten bir yazı var
            texts.append({**t, "text": d, "box": bx, "crop": True})
            added += 1
    if not any(t.get("crop") for t in texts):
        texts.append({"text": "", "conf": 0.0, "box": [0, 0, 0, 0], "vertical": False, "angle": 0, "crop": True})
    return added


def find_views(img, texts: list[dict]) -> list[dict]:
    """Görünüş bölgeleri: çerçeve/antet dışındaki çizgi kümeleri (ölçüleriyle birlikte)."""
    import cv2
    H, W = img.shape[:2]
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    ink = (g < 160).astype(np.uint8)
    sat = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 1]
    colored = cv2.dilate((sat > 60).astype(np.uint8), np.ones((15, 15), np.uint8))
    ink[colored > 0] = 0  # renkli/gölgeli izometrik resim görünüş sayılmaz
    # uzun çerçeve çizgilerini sil (sayfa çerçevesi, antet tablosu)
    hk = cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (int(W * 0.6), 1)))
    vk = cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, int(H * 0.6))))
    ink[(hk > 0) | (vk > 0)] = 0
    # antet: çok sayıda harfli yazının bulunduğu bölge
    words = [t for t in texts if re.search(r"[A-Za-z]{3,}", t["text"])]
    title = None
    if len(words) >= 4:
        xs = [w["box"][0] for w in words] + [w["box"][2] for w in words]
        ys = [w["box"][1] for w in words] + [w["box"][3] for w in words]
        bx = [int(np.percentile(xs, 5)) - 20, int(np.percentile(ys, 5)) - 20, int(max(xs)) + 20, int(max(ys)) + 20]
        if (bx[2] - bx[0]) * (bx[3] - bx[1]) < 0.35 * W * H:
            title = bx
            ink[max(0, bx[1]):bx[3], max(0, bx[0]):bx[2]] = 0
    m = int(min(W, H) * 0.035)  # kenar şeridi (bölge harfleri/rakamları)
    ink[:m, :] = ink[-m:, :] = 0
    ink[:, :m] = ink[:, -m:] = 0
    k = max(9, int(min(W, H) * 0.022))
    blob = cv2.dilate(ink, cv2.getStructuringElement(cv2.MORPH_RECT, (k, k)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(blob)
    views = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        # ince görünüşler (ör. flanş yan görünüşü) alanca küçük ama uzun
        if (w * h < 0.012 * W * H and max(w, h) < 0.08 * W) or ink[y:y + h, x:x + w].sum() < 400:
            continue
        views.append({"box": [int(x), int(y), int(x + w), int(y + h)]})
    ksc = W / _OVR["size"][0] if _OVR.get("size") else 1.0
    kyc = H / _OVR["size"][1] if _OVR.get("size") else 1.0
    if _OVR.get("views"):  # kullanıcının çizdiği/düzelttiği kutular otomatik bulunanların yerine geçer
        if not any(t.get("crop") for t in texts):
            reread_boxes(img, [[o["box"][0] * ksc, o["box"][1] * kyc, o["box"][2] * ksc, o["box"][3] * kyc]
                               for o in _OVR["views"] if o.get("label") != "iso"], texts)
        cand = [v["box"] for v in views]
        views = []
        for o in _OVR["views"]:
            ub = [int(round(o["box"][0] * ksc)), int(round(o["box"][1] * kyc)),
                  int(round(o["box"][2] * ksc)), int(round(o["box"][3] * kyc))]
            # kutu, içindeki çizim kümelerine daralır: ölçü/uzatma çizgileri görünüşün dış hattına karışmasın
            inn = [c for c in cand if max(0, min(c[2], ub[2]) - max(c[0], ub[0])) * max(0, min(c[3], ub[3]) - max(c[1], ub[1]))
                   >= 0.5 * max(1, (c[2] - c[0]) * (c[3] - c[1]))]
            core = [min(c[0] for c in inn), min(c[1] for c in inn), max(c[2] for c in inn), max(c[3] for c in inn)] if inn else ub
            core = [max(core[0], ub[0]), max(core[1], ub[1]), min(core[2], ub[2]), min(core[3], ub[3])]
            views.append({"box": core, "label": o.get("label") if o.get("label") in LABELS else ""})
    views.sort(key=lambda v: (v["box"][1] // (H // 3), v["box"][0]))
    if _OVR.get("add") and not any(t.get("user") for t in texts):
        # kullanıcının elle eklediği (OCR'ın okuyamadığı) ölçüler, tıkladığı yerde yazı sayılır (çağıranın listesine)
        for a in _OVR["add"]:
            x, y, r = float(a["x"]) * ksc, float(a["y"]) * kyc, 8 * ksc
            vert = bool(a.get("vertical"))
            hw, hh = (r, 2 * r) if vert else (2 * r, r)
            same = _clean_dim(str(a["text"]))
            texts[:] = [t for t in texts if t.get("user") or _clean_dim(t["text"]) != same
                        or abs((t["box"][0] + t["box"][2]) / 2 - x) > 3 * r or abs((t["box"][1] + t["box"][3]) / 2 - y) > 3 * r]
            texts.append({"text": str(a["text"]).strip(), "conf": 1.0, "box": [x - hw, y - hh, x + hw, y + hh],
                          "vertical": vert, "angle": 90 if vert else 0, "user": True})
    # antet alanı: "SHEET NUMBER:" gibi iki noktayla biten etiketin hemen altındaki sayı ölçü değildir
    labels = [t["box"] for t in texts if re.search(r"[A-Za-zÇĞİÖŞÜçğıöşü]{3,}.*:$", t["text"].strip())]

    def _antet(b):
        th = b[3] - b[1]
        return any(abs(b[0] - q[0]) < 1.5 * th and 0 <= b[1] - q[1] < 3 * th for q in labels)
    for v in views:
        x0, y0, x1, y1 = v["box"]
        cx, cy = (x0 + x1) / 2 / W, (y0 + y1) / 2 / H
        v["where"] = ("top" if cy < 0.4 else "bottom" if cy > 0.6 else "middle") + "-" + \
                     ("left" if cx < 0.36 else "right" if cx > 0.64 else "center")
        dims = []
        for t in texts:
            tx, ty = (t["box"][0] + t["box"][2]) / 2, (t["box"][1] + t["box"][3]) / 2
            if _nearest_view(views, tx, ty, W, H) is v:
                d = None if not t.get("user") and _antet(t["box"]) else _clean_dim(t["text"])
                if d and _OVR["skip"] and _skipped(d, tx, ty, ksc, kyc):
                    continue  # kullanıcı devre dışı bıraktı (ör. gizli/ince çizgiye ait ölçü)
                if d:
                    dims.append({"text": to_mm(d), "vertical": t["vertical"], "x": round(tx - x0), "y": round(ty - y0),
                                 "tb": [float(c) for c in t["box"]],
                                 "th": float(min(t["box"][2] - t["box"][0], t["box"][3] - t["box"][1])),
                                 # en/boy ~1: çapraz (leader) yazısı, ölçü çizgisi yok
                                 "asp": float(max(t["box"][2] - t["box"][0], t["box"][3] - t["box"][1])
                                              / max(1, min(t["box"][2] - t["box"][0], t["box"][3] - t["box"][1])))})
        v["dims"] = dims
        crop = img[y0:y1, x0:x1]
        g2 = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        # tarama (kesit) tespiti: 45° kısa çizgi yoğunluğu
        edges = cv2.Canny(g2, 50, 150)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, 20, minLineLength=12, maxLineGap=2)
        diag = 0
        for ln in (lines.reshape(-1, 4) if lines is not None else []):
            xa, ya, xb, yb = ln
            ang = abs(np.degrees(np.arctan2(yb - ya, xb - xa))) % 180
            if 35 < ang < 55 or 125 < ang < 145:
                diag += 1
        v["hatched"] = diag > 25
        circles = cv2.HoughCircles(cv2.medianBlur(g2, 3), cv2.HOUGH_GRADIENT, 1.2, 20, param1=120, param2=60,
                                   minRadius=int(min(crop.shape[:2]) * 0.12), maxRadius=int(min(crop.shape[:2]) * 0.6))
        v["big_circles"] = 0 if circles is None else int(circles.shape[1])
        gray = ((g2 > 90) & (g2 < 225)).mean()  # gölgeli (renkli/gri dolgulu) resim = izometrik görünüş
        v["iso"] = not v["dims"] and gray > 0.15
        if v.get("label"):
            v["iso"] = v["label"] == "iso"
        if v["iso"]:
            v["hatched"] = False
    return [v for v in views], title


def _segments(img, thr: int = 160):
    import cv2
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    ink = (g < thr).astype(np.uint8) * 255
    L = cv2.HoughLinesP(ink, 1, np.pi / 180, 30, minLineLength=15, maxLineGap=2)
    L = L.reshape(-1, 4) if L is not None else np.zeros((0, 4))
    hor = [(min(a[0], a[2]), max(a[0], a[2]), (a[1] + a[3]) / 2) for a in L
           if abs(a[1] - a[3]) <= max(1, 0.006 * abs(a[0] - a[2]))]
    ver = [(min(a[1], a[3]), max(a[1], a[3]), (a[0] + a[2]) / 2) for a in L
           if abs(a[0] - a[2]) <= max(1, 0.006 * abs(a[1] - a[3]))]
    return hor, ver


def _chain(segs, along, cross, gap=70, ctol=28, atol=40, nearest=False, minlen=0.0):
    """Yazının yanındaki ölçü çizgisini (ok uçları arası) bulur: yazıya ctol içindeki en uzun kesintisiz çizgi
    (nearest: yazıya en yakın, en az minlen uzunluğundaki çizgi)."""
    if nearest:
        cand = []
        for c0 in sorted({round(s[2]) for s in segs if abs(s[2] - cross) <= ctol}):
            r = _chain([s for s in segs if abs(s[2] - c0) <= 1.5], along, c0, gap, 2, atol)
            if r and r[1] - r[0] >= minlen:
                cand.append((abs(c0 - cross), -(r[1] - r[0]), (r[0], r[1], c0)))
        return min(cand)[2] if cand else None
    best = None
    for c0 in sorted({round(s[2]) for s in segs if abs(s[2] - cross) <= ctol}):
        col = sorted([s for s in segs if abs(s[2] - c0) <= max(1.5, ctol / 12)], key=lambda s: s[0])
        groups: list[list[float]] = []
        for s in col:
            if groups and s[0] - groups[-1][1] <= gap:
                groups[-1][1] = max(groups[-1][1], s[1])
            else:
                groups.append([s[0], s[1]])
        for a, b in groups:
            if a - atol <= along <= b + atol and (best is None or b - a > best[1] - best[0]):
                best = (a, b)
    return best


def measure_dims(img, views: list[dict], texts: list[dict]) -> None:
    """Her ölçüye resimdeki uzunluğunu ekler; ölçek bulunur, ölçüler alttan/eksenden mm konumuna çevrilir."""
    hor, ver = _segments(img)
    for v in views:
        x0, y0, x1, y1 = v["box"]
        for d in v["dims"]:
            tx, ty = d["x"] + x0, d["y"] + y0
            e = _chain(ver, ty, tx) if d["vertical"] else _chain(hor, tx, ty)
            d["span"] = e
        ratios = []
        for d in v["dims"]:
            m = re.match(r"^[ØR]?(\d+(?:\.\d+)?)$", d["text"])
            if d["span"] and m and float(m.group(1)) > 0 and not d["text"].startswith("R"):
                ratios.append((d["span"][1] - d["span"][0]) / float(m.group(1)))
        if len(ratios) < 3:
            continue
        # ölçek: birbirini en çok doğrulayan oran (yanlış eşleşen çizgiler medyanı bozar)
        s = max(ratios, key=lambda r: (sum(abs(q / r - 1) < 0.03 for q in ratios), -abs(r - np.median(ratios))))
        s = float(np.mean([q for q in ratios if abs(q / s - 1) < 0.03]))
        v["px_per_mm"] = s
        for d in v["dims"]:
            m = re.match(r"^[ØR]?(\d+(?:\.\d+)?)$", d["text"])
            val = float(m.group(1)) if m else None
            d["ok"] = bool(d["span"] and val) and abs((d["span"][1] - d["span"][0]) / s - val) <= max(1.5, 0.08 * val)
        vs = [d["span"] for d in v["dims"] if d["vertical"] and d.get("ok")]
        hs = [d["span"] for d in v["dims"] if not d["vertical"] and d.get("ok")]
        bottom = max(b for a, b in vs) if vs else None
        axis = float(np.median([(a + b) / 2 for a, b in hs])) if hs else None
        for d in v["dims"]:
            if not d.get("ok"):
                continue
            a, b = d["span"]
            if d["vertical"] and bottom is not None:
                d["pos"] = f"from z={round((bottom - b) / s, 1)} to z={round((bottom - a) / s, 1)} above the bottom"
            elif not d["vertical"] and axis is not None:
                d["pos"] = f"from x={round((a - axis) / s, 1)} to x={round((b - axis) / s, 1)} from the axis"
                d["centered"] = abs((a + b) / 2 - axis) / s < 1.5


def _dim_line(d: dict) -> str:
    s = f"- {d['text']}" + (" (vertical, measures a height)" if d["vertical"] else " (horizontal)")
    if d.get("pos"):
        s += f": {d['pos']}"
    return s


def _png_b64(img) -> str:
    import base64
    import cv2
    h, w = img.shape[:2]
    s = min(1.0, 1400 / max(h, w))
    if max(h, w) < 700:
        s = 900 / max(h, w)
    if s != 1.0:
        img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    ok, buf = cv2.imencode(".png", img)
    return base64.b64encode(buf.tobytes()).decode()


VIEW_PROMPT = """This crop is ONE view cut out of a mechanical technical drawing (sheet position: {where}).
{hatch}
Dimension texts read by OCR inside this crop (exact values; "vertical" ones measure heights):
{dims}
Describe this view precisely for an engineer who cannot see it:
- what kind of view it is (front elevation, side elevation, top/plan view, section view, isometric picture);
- the outline and every visible feature (steps, grooves, bores, holes, slots, lugs/ears, keyways, flanges, ribs);
- which OCR dimension measures which feature (diameter, height, width, thickness, distance, radius), using the
  arrows/extension lines you see. Use ONLY the OCR numbers for values.
Be short and concrete (max 12 lines)."""

MERGE_PROMPT = """You are a senior mechanical engineer. Below are descriptions of the separate views of ONE part's
technical drawing, each with the dimensions read by OCR. Combine them into ONE consistent engineering description of
the 3D part: base shape (turned/cylindrical or prismatic), all outer diameters/steps with heights from the bottom,
grooves, inner bores with heights, keyways (a number like 33.2 next to a Ø30 bore usually = bore + keyway depth),
lugs/ears/clevis plates (thickness, gap, height, end radius, hole Ø, hole center distance), holes, slots, pockets.
Hatched areas in a section are material, blank areas inside are bores/holes. Check that heights add up.
{hint}
VIEWS:
{views}
Write the final description as a numbered list with numbers."""


def analyze(data: bytes, vision_call=None, text_call=None, hint: str = "", emit=None,
            prepare_only: bool = False) -> dict:
    """vision_call(prompt, [b64]) -> str; text_call(prompt) -> str. Dönüş: {"description", "views", "texts"}."""
    img, _ = upscale(_load(data))
    texts = read_texts(img)
    views, title = find_views(img, texts)
    try:
        measure_dims(img, views, texts)
    except Exception as e:  # noqa: BLE001
        log.warning("ölçü çizgisi bulunamadı: %s", e)
    all_dims = [d["text"] for v in views for d in v["dims"]]
    profile = None
    for v in views:
        if v["hatched"] and not v["iso"]:
            try:
                profile = section_profile(img, v, all_dims)
            except Exception as e:  # noqa: BLE001
                log.warning("kesit profili çıkarılamadı: %s", e)
            if profile:
                profile["dims"] = all_dims
                profile["sym"] = sorted({float(d["text"]) for w in views if w is not v for d in w["dims"]
                                         if d.get("centered") and re.match(r"^\d+(?:\.\d+)?$", d["text"])})
                v["profile"] = profile
                break
    if emit:
        emit(f"🔎 {len(views)} görünüş bulundu, {len(all_dims)} ölçü okundu (OCR)"
             + (f"; kesitten ölçülen profil: {profile_text(profile)}" if profile else ""))
    if prepare_only:
        return {"views": views, "texts": texts, "profile": profile}
    parts = []
    for i, v in enumerate(views, 1):
        x0, y0, x1, y1 = v["box"]
        dims = "\n".join(_dim_line(d) for d in v["dims"]) or "- none"
        hatch = "It contains HATCHING, so it is probably a SECTION view." if v["hatched"] else ""
        if v.get("profile"):
            hatch += " Profile MEASURED from the hatching (exact): " + profile_text(v["profile"])
        desc = vision_call(VIEW_PROMPT.format(where=v["where"], hatch=hatch, dims=dims),
                           [_png_b64(img[y0:y1, x0:x1])])
        v["description"] = desc
        parts.append(f"View {i} ({v['where']}{', hatched section' if v['hatched'] else ''}"
                     f"{', isometric/no dimensions' if v['iso'] else ''}); OCR dims: "
                     "\n" + ("\n".join(_dim_line(d) for d in v["dims"]) or "none") + f"\n{desc}")
        if emit:
            emit(f"👁 Görünüş {i}/{len(views)} yorumlandı")
    if profile:
        parts.append("MEASURED SECTION PROFILE (exact, measured from the hatched section; trust it over the "
                     "descriptions): " + profile_text(profile))
    merged = text_call(MERGE_PROMPT.format(views="\n\n".join(parts),
                                           hint=("User note (trust it over everything): " + hint) if hint else ""))
    return {"description": merged, "views": views, "texts": texts, "title_block": title, "profile": profile}


def apply_profile(turned: dict, profile: dict | None) -> dict:
    """Ölçülen kesit profilini anlamsal torna tanımına yazar (dış kademeler, kanallar, iç delikler)."""
    if not profile:
        return turned
    t = dict(turned)
    outer = [dict(o) for o in profile["outer"]]
    inner = [dict(o) for o in profile["inner"]]
    if outer and outer[0]["z0"] > 0:  # kesit düzleminde boşluk (çatal yarığı) -> gövde aşağı uzar, yarık ayrıca kesilir
        outer[0]["z0"] = 0
        if inner and abs(inner[0]["z0"] - profile["z_min"]) < 0.01:
            inner[0]["z0"] = 0
        c = t.get("clevis_lugs")
        e = t.get("ears")
        if not isinstance(c, dict) and isinstance(e, dict):
            # kesit düzleminde gövde altı boş -> kulaklar çatal (iki plakalı); düz kulak tanımını çatala çevir
            c = {"count": 2, "plate_thickness": e.get("thickness"), "height": e.get("height"),
                 "end_radius": e.get("end_radius"), "hole_d": e.get("hole_d"),
                 "hole_spacing": e.get("hole_spacing"), "gap": e.get("gap")}
            t["ears"] = None
        if isinstance(c, dict):
            c = dict(c)
            c["slot_under_body"] = True
            c["height"] = c.get("height") or profile["z_min"]
            D = outer[0]["d"]
            sym = [n for n in profile.get("sym", []) if 0.25 * D <= n <= 0.75 * D]
            if sym:  # üstten görünüşte eksene simetrik ölçüler: çatal boşluğu ve plakaların dış ölçüsü
                gap = min(sym)
                c["gap"] = gap
                wide = [n for n in profile.get("sym", []) if 5 <= (n - gap) / 2 <= 0.4 * D]
                if wide:
                    c["plate_thickness"] = (min(wide) - gap) / 2
            if not c.get("gap"):
                c["gap"] = round(min(inner[0]["d"] if inner else 30, D * 0.45))
            t["clevis_lugs"] = c
    t["outer_steps"] = [{"d": o["d"], "l": o["z1"] - o["z0"]} for o in outer]
    t.pop("outer", None)
    t["grooves"] = []
    bores, z = [], 0.0
    for b in inner:
        if b["z0"] > z + 0.01:
            bores.append({"d": 0, "l": b["z0"] - z})
        bores.append({"d": b["d"], "l": b["z1"] - b["z0"]})
        z = b["z1"]
    t["inner_bores"] = bores
    t.pop("bores", None)
    k = t.get("keyway")
    if isinstance(k, dict) and inner:
        k = dict(k)
        k["bore_d"] = bd = min((b["d"] for b in inner), key=lambda d: abs(d - (k.get("bore_d") or 0)))
        # kama ölçüsü (delik + derinlik) resimde yazılıysa onu kullan (ör. Ø30 delik -> 33.2)
        nums = [float(x) for x in profile.get("dims", []) if re.match(r"^\d+(?:\.\d+)?$", x)]
        tot = [n for n in nums if bd < n <= bd * 1.25]
        if tot:
            k["total"] = min(tot)
        t["keyway"] = k
    return t


def _snap(v: float, cands: list[float], tol: float) -> float:
    c = min(cands, key=lambda c: abs(c - v), default=None)
    return c if c is not None and abs(c - v) <= tol else round(v * 2) / 2


def section_profile(img, view: dict, all_dims: list[str]) -> dict | None:
    """Taralı kesitten dönel profil: her satırda malzeme (tarama) aralıkları -> dış/iç yarıçap, ölçekle mm'ye.

    Dönüş: {"outer": [{d,z0,z1}], "inner": [...], "z_min", "z_max"}; eksen iki dış duvarın ortası."""
    import cv2
    s = view.get("px_per_mm")
    if not s or not view.get("hatched"):
        return None
    x0, y0, x1, y1 = view["box"]
    g = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
    ink = (g < 160).astype(np.uint8) * 255
    k = np.eye(9, dtype=np.uint8)
    diag = cv2.bitwise_or(cv2.morphologyEx(ink, cv2.MORPH_OPEN, k),
                          cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.fliplr(k).copy()))
    mask = cv2.morphologyEx(diag, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (25, 25)))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9)))
    rows = []
    for y in range(mask.shape[0]):
        xs = np.where(mask[y] > 0)[0]
        if len(xs) < 4:
            continue
        runs = [r for r in np.split(xs, np.where(np.diff(xs) > 3)[0] + 1) if len(r) >= 0.8 * s]
        if len(runs) >= 2:
            rows.append((y, runs[0][0], runs[0][-1], runs[-1][0], runs[-1][-1]))
    if len(rows) < 10:
        return None
    axis = float(np.median([(r[1] + r[4]) / 2 for r in rows]))
    # alt referans: kesit görünüşündeki en alttaki doğrulanmış düşey ölçü çizgisi
    spans = [d["span"][1] - y0 for d in view["dims"] if d["vertical"] and d.get("ok")]
    bottom = max(spans) if spans else max(r[0] for r in rows)
    diam = sorted({float(m.group(1)) for t in all_dims for m in [re.match(r"^Ø?(\d+(?:\.\d+)?)$", t)] if m})
    rad = [d / 2 for d in diam if 2 <= d <= 2000]
    prof = []
    for y, l0, l1, r0, r1 in rows:
        ro = min(axis - l0, r1 - axis) / s  # kulak/kama tek tarafta olabilir: küçük olan gövdedir
        ri = min(axis - l1, r0 - axis) / s
        if ro <= ri:
            continue
        prof.append(((bottom - y) / s, _snap(ro, rad, 1.3), _snap(max(ri, 0), rad, 1.3)))
    prof.sort()

    zmax_raw = max(z for z, *_ in prof)
    vert = sorted({float(d["text"]) for d in view["dims"] if d["vertical"]
                   and re.match(r"^\d+(?:\.\d+)?$", d["text"])})
    top = min((v for v in vert if zmax_raw - 2 <= v <= zmax_raw + 8), key=lambda v: abs(v - zmax_raw),
              default=round(zmax_raw))
    # sınır adayları: ölçüler, üstten ölçüler ve ikili toplamlar (zincir ölçü)
    zs_ocr = sorted({c for c in vert + [top - a for a in vert] + [top - a - b for a in vert for b in vert]
                     + [a + b for a in vert for b in vert] if 0 < c < top})

    def segs(idx):
        out, cur = [], None
        for z, *r in prof:
            val = r[idx]
            if cur and abs(cur["d"] / 2 - val) < 0.01 and z - cur["z1"] < 3:
                cur["z1"] = z
            else:
                if cur and cur["z1"] - cur["z0"] >= 1.0:
                    out.append(cur)
                cur = {"d": val * 2, "z0": z, "z1": z}
        if cur and cur["z1"] - cur["z0"] >= 1.0:
            out.append(cur)
        out = [c for c in out if c["z1"] - c["z0"] >= 3.0] or out  # 3 mm'den kısa parçalar gürültü
        merged = []
        for c in out:  # kısa geçişleri yut, sınırları en yakın tam/OCR değerine oturt
            if merged and abs(merged[-1]["d"] - c["d"]) < 0.01:
                merged[-1]["z1"] = c["z1"]
            else:
                merged.append(c)
        for i in range(len(merged) - 1):
            b = (merged[i]["z1"] + merged[i + 1]["z0"]) / 2
            merged[i]["z1"] = merged[i + 1]["z0"] = _snap(b, zs_ocr, 2.0) if b > 0 else 0
        return merged
    outer, inner = segs(0), [c for c in segs(1) if c["d"] > 0]
    if not outer:
        return None
    zmin = _snap(outer[0]["z0"], zs_ocr, 2.5)
    outer[-1]["z1"], outer[0]["z0"] = top, zmin
    if inner:
        inner[-1]["z1"] = top if top - inner[-1]["z1"] < 8 else inner[-1]["z1"]
        inner[0]["z0"] = zmin if abs(inner[0]["z0"] - zmin) < 3.5 else inner[0]["z0"]
    return {"outer": outer, "inner": inner, "z_min": zmin, "z_max": top}


def profile_text(p: dict) -> str:
    f = lambda segs: " + ".join(f"Ø{g['d']:g} (z {g['z0']:g}-{g['z1']:g})" for g in segs) or "none"
    s = f"outer: {f(p['outer'])}; inner bore: {f(p['inner'])}."
    if p["z_min"] > 1:
        s += (f" Below z={p['z_min']:g} the section plane has NO material (a slot/opening under the body, "
              f"e.g. between fork plates).")
    return s

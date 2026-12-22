"""Resimden parça için görsel kontroller.

preview(): kurmadan önce, saniyeler içinde: hangi görünüşler bulundu (kutular), kaç ölçü okundu ve uyarılar.
compare(): kurduktan sonra isteğe bağlı: izometrik ekran görüntüsü ile çizim görsel modele birlikte gösterilir,
farklar listelenir. Yavaş olduğu için varsayılan kapalıdır (config: photo.visual_check).
"""
from __future__ import annotations

import base64
import json
import logging
import re
from typing import Callable

log = logging.getLogger("nadiroforge.visual")

MIN_SIDE = 500  # bu kadar küçük görsellerde yazılar OCR ile güvenilir okunmaz


def preflight_image(size: tuple[int, int], views: list[dict], dims: int, iso: int = 0) -> list[str]:
    """Görsel düzeyindeki uyarılar (kurulumu durdurmaz)."""
    w, h = size
    warn = []
    if max(w, h) < MIN_SIDE:
        warn.append(f"Görsel küçük ({w}×{h}). Ölçüler yanlış okunabilir; daha büyük bir görüntü gönderin.")
    ortho = len(views) - iso
    if ortho == 0:
        warn.append("Görünüş bulunamadı. Çizim fotoğrafıysa düz ve net çekin, yalnız resmi kırpın.")
    elif ortho == 1:
        warn.append("Tek görünüş bulundu: derinlik ölçüsü tahmin edilecek. Notla kalınlığı yazabilirsiniz (ör. \"kalınlık 10\").")
    if dims == 0 and ortho:
        warn.append("Hiç ölçü yazısı okunamadı: ölçüler orandan tahmin edilir, onay tablosunda kontrol edin.")
    return warn


def _area(b) -> float:
    return max(1, b[2] - b[0]) * max(1, b[3] - b[1])


def _gap(a, b) -> float:
    dx = max(0, max(a[0], b[0]) - min(a[2], b[2]))
    dy = max(0, max(a[1], b[1]) - min(a[3], b[3]))
    return max(dx, dy)


def merge_fragments(views: list[dict], side: int) -> list[dict]:
    """Görünüşe yapışık küçük parçaları (ölçü çizgisi, iç detay) o görünüşle birleştirir: önizleme sade olsun."""
    vs = [dict(v, dims=list(v["dims"])) for v in views]
    changed = True
    while changed:
        changed = False
        for a in sorted(vs, key=lambda v: _area(v["box"])):
            near = [b for b in vs if b is not a and b["iso"] == a["iso"] and _area(a["box"]) < 0.3 * _area(b["box"])
                    and _gap(a["box"], b["box"]) < 0.04 * side]
            if near:
                b = min(near, key=lambda v: _gap(a["box"], v["box"]))
                b["box"] = [min(a["box"][0], b["box"][0]), min(a["box"][1], b["box"][1]),
                            max(a["box"][2], b["box"][2]), max(a["box"][3], b["box"][3])]
                b["dims"] += a["dims"]
                vs.remove(a)
                changed = True
                break
    return vs


def _val(t: str) -> float | None:
    m = re.search(r"\d+(?:[.,]\d+)?", t or "")
    return float(m.group(0).replace(",", ".")) if m else None


def suggest_groups(dims: list[dict]) -> dict:
    """Ölçü eşleme önerisi: aynı sayı (Ø25 ile 25 aynı kenar olabilir) aynı değişkeni paylaşır; büyükten küçüğe a, b, c…
    Dönüş {ölçü id: değişken}. Yarıçap (R) kendi değeriyle ayrı tutulur (R25 çapı 50'dir)."""
    keys = {}
    for d in dims:
        v = _val(d["text"])
        if v is None or v <= 0 or re.match(r"^M", d["text"]):
            continue
        keys.setdefault((v, d["text"].startswith("R")), []).append(d["id"])
    names, out = [], {}
    for i, (k, ids) in enumerate(sorted(keys.items(), key=lambda kv: (-kv[0][0], kv[0][1]))):
        q, name = i, ""
        while True:
            name = chr(97 + q % 26) + name
            q = q // 26 - 1
            if q < 0:
                break
        names.append(name)
        for d in ids:
            out[d] = name
    return out


def preview(data: bytes, overrides: dict | None = None) -> dict:
    """Görünüş kutuları (orijinal görsel pikselinde), ölçü sayıları ve uyarılar. Görsel model çağırmaz.
    overrides: kullanıcının kutuları/eklediği ölçüler (devre dışı ölçüler önizlemede gösterilmeye devam eder)."""
    from . import drawing_pipeline as dp
    ov = overrides or {}
    if ov.get("views") or ov.get("add"):
        img0 = dp._load(data)
        dp.set_overrides((img0.shape[1], img0.shape[0]), ov.get("views"), None, ov.get("add"))
    try:
        return _preview(data)
    finally:
        dp.clear_overrides()


def _preview(data: bytes) -> dict:
    from . import drawing_pipeline as dp
    img = dp._load(data)
    big, s = dp.upscale(img)
    texts = dp.read_texts(big)
    views, title = dp.find_views(big, texts)
    try:
        dp.measure_dims(big, views, texts)
    except Exception as e:  # noqa: BLE001
        log.debug("ölçü çizgisi: %s", e)
    h, w = img.shape[:2]
    out = []
    for v in views:
        x0, y0 = v["box"][:2]
        box = [c / s for c in v["box"]]
        dl = []
        for d in v.get("dims") or []:
            tb = [c / s for c in d.get("tb") or [d["x"] + x0, d["y"] + y0, d["x"] + x0, d["y"] + y0]]
            dl.append({"text": d["text"], "x": round((d["x"] + x0) / s, 1), "y": round((d["y"] + y0) / s, 1),
                       "vertical": bool(d.get("vertical")), "tb": [round(c, 1) for c in tb]})
            # kutu, kendi ölçü yazılarını (ve ölçü çizgisini) içine alacak kadar genişler
            box = [min(box[0], tb[0]), min(box[1], tb[1]), max(box[2], tb[2]), max(box[3], tb[3])]
            e = d.get("dimline")
            if e:
                vert, a, b, c = e[0], e[1] / s, e[2] / s, e[3] / s
                xs, ys = ((c, c), (a, b)) if vert else ((a, b), (c, c))
                box = [min(box[0], *xs), min(box[1], *ys), max(box[2], *xs), max(box[3], *ys)]
        pad = 0.012 * max(w, h)
        box = [max(0, box[0] - pad), max(0, box[1] - pad), min(w, box[2] + pad), min(h, box[3] + pad)]
        out.append({"box": [round(c) for c in box], "where": v.get("label") or v.get("where"),
                    "label": v.get("label") or "", "iso": bool(v.get("iso")), "dims": dl})
    out = merge_fragments(out, max(w, h))
    n = 0
    for v in out:
        for d in v["dims"]:
            n += 1
            d["id"] = n
    iso = sum(1 for v in out if v["iso"])
    out_dims = [d for v in out for d in v["dims"]]
    dims = len(out_dims)
    sheet = [t["text"].strip() for t in texts if re.search(r"[A-Za-zÇĞİÖŞÜçğıöşü]{3,}", t["text"])
             and t.get("angle", 0) == 0 and t.get("conf", 0) > 0.8]
    return {"ok": True, "size": [w, h], "views": out, "units": dp.detect_units(texts), "texts": sheet[:40], "groups": suggest_groups(out_dims),
            "title_block": [round(c / s) for c in title] if title else None,
            "warnings": preflight_image((w, h), out, dims, iso)}


COMPARE_PROMPT = """Image 1 is a mechanical technical drawing. Image 2 is a 3D CAD model built from it (isometric view).
Compare them. List only real geometric differences a machinist would care about: missing or extra holes, slots,
steps, chamfers, bosses, wrong proportions, features on the wrong side. Ignore colors, line styles, annotations and view angle.
Answer ONLY with JSON: {{"match": true|false, "differences": ["short sentence", ...]}}{hint}"""


def compare(drawing_b64: str, model_b64: str, vision: Callable[[list[str], str], str], hint: str = "") -> dict:
    """vision(images_b64, prompt) -> metin. Dönüş: {"match", "differences"} ya da {"error"}."""
    raw = vision([drawing_b64, model_b64], COMPARE_PROMPT.format(hint=f"\nUser note: {hint}" if hint else ""))
    m = re.search(r"\{.*\}", raw or "", re.S)
    try:
        js = json.loads(m.group(0)) if m else {}
    except ValueError:
        js = {}
    if "match" not in js:
        return {"error": "görsel model yanıtı okunamadı", "raw": (raw or "")[:300]}
    diffs = [str(d) for d in js.get("differences") or [] if str(d).strip()][:8]
    return {"match": bool(js["match"]) and not diffs, "differences": diffs}


def screenshot_b64(run_tool) -> str | None:
    r = run_tool("capture_viewport_screenshot", {"view": "isometric"}) or {}
    return r.get("png_base64") if r.get("ok") else None


def to_b64(data: bytes) -> str:
    return base64.b64encode(data).decode()

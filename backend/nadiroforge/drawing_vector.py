"""Genel teknik resim okuma: görünüşlerden kontur (çizgi/yay/daire) çıkar, OCR ölçüleriyle ölçekle, derinliği
diğer görünüşten al. Özel parça tipi yok; her prizmatik/2.5B parça için aynı adımlar:

1. Nesne çizgileri: çizgi kalınlığı ölçülür, ince çizgiler (ölçü, uzatma, eksen) ve yazılar atılır, kesikli
   (gizli/eksen) çizgi grupları silinir.
2. Bölgeler: kalın çizgilerin ayırdığı beyaz alanlar; dışarıdan komşuluk sırası tek = malzeme, çift = delik/cep.
3. Ölçek: ölçü çizgisi uzunluğu / ölçü değeri ve daire çapı / Ø değeri oranlarının çoğunluğu (px/mm).
4. Profil görünüşü (en çok bölge/delik) + derinlik görünüşü (aynı sütun ya da satırları paylaşan, en girintili
   siluet). Her malzeme bölgesinin kalınlık bandı derinlik görünüşünden; açıklanamayan sütunlarda bant genişler ve
   derinlik görünüşünün siluet dışı kesilir (iki görünüşün kesişimi).
5. Döngüler: daireye benzeyen kontur -> Ø (OCR değerine oturtulur), diğerleri sadeleştirilmiş çokgen.
Çıktı: drawing_csg şeması ("prism" işlemleri) -> build_part.
"""
from __future__ import annotations

import logging
import math
import os
import re

import numpy as np

from . import drawing_pipeline as dp

log = logging.getLogger("nadiroforge.vector")


# --------------------------------------------------------------------------- nesne çizgileri
def line_width(gray) -> float:
    import cv2
    ink = (gray < 160).astype(np.uint8)
    dt = cv2.distanceTransform(ink, cv2.DIST_L2, 3)
    ridge = (dt >= cv2.dilate(dt, np.ones((3, 3)))) & (ink > 0)
    w = np.round(2 * dt[ridge]).astype(int)
    w = w[(w >= 2) & (w <= 40)]
    if len(w) == 0:
        return 3.0
    h = np.bincount(w)
    return float(np.argmax(h))


def _remove_dashed(mask, w: float):
    """Kesikli (eksen / gizli) çizgileri siler: aynı doğru üzerinde boşluklu en az 3 parça."""
    import cv2
    segs = cv2.HoughLinesP(mask * 255, 1, np.pi / 360, 15, minLineLength=int(2 * w), maxLineGap=0)
    if segs is None:
        return mask
    segs = segs.reshape(-1, 4).astype(float)
    groups: dict = {}
    for x0, y0, x1, y1 in segs:
        L = math.hypot(x1 - x0, y1 - y0)
        if L > 60 * w:  # uzun kesintisiz çizgi kenardır
            continue
        th = math.atan2(y1 - y0, x1 - x0) % math.pi
        rho = x0 * math.sin(th) - y0 * math.cos(th)
        key = (round(th / 0.03), round(rho / (1.5 * w)))
        groups.setdefault(key, []).append((x0, y0, x1, y1, th))
    out = mask.copy()
    for g in groups.values():
        if len(g) < 3:
            continue
        th = g[0][4]
        ux, uy = math.cos(th), math.sin(th)
        iv = sorted((min(a * ux + b * uy, c * ux + d * uy), max(a * ux + b * uy, c * ux + d * uy)) for a, b, c, d, _ in g)
        gaps = sum(1 for (a0, a1), (b0, b1) in zip(iv, iv[1:]) if b0 - a1 > 1.5 * w)
        if gaps >= 2:
            for x0, y0, x1, y1, _ in g:
                cv2.line(out, (int(x0), int(y0)), (int(x1), int(y1)), 0, int(w + 3))
    return out


def object_mask(img, box, texts, w: float, dimlines=()):
    import cv2
    x0, y0, x1, y1 = box
    g = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
    ink = (g < 160).astype(np.uint8)
    if w >= 4:  # kalın/ince çizgi ayrımı yapılabilir (elle ya da kalem kalınlıklı çizim)
        k = max(3, int(round(0.6 * w))) if os.environ.get('NF_K06', '1') == '1' else max(3, int(round(w)) - 1)
        keep = cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k + 2, k + 2)))
    else:  # tüm çizgiler aynı incelikte (CAD çıktısı): hepsi tutulur, yapı ayırır
        keep = ink
    # ölçü çizgileri nesne çizgisi değil: silinir (yoksa uzatma çizgileriyle kapalı şerit oluşturup malzeme sanılır)
    hw = int(w) + 2
    for vert, a_, b_, c_ in dimlines:
        a_, b_, c_ = int(a_), int(b_), int(c_)
        if vert:
            keep[max(0, a_ - y0):max(0, b_ - y0 + 1), max(0, c_ - x0 - hw):max(0, c_ - x0 + hw + 1)] = 0
        else:
            keep[max(0, c_ - y0 - hw):max(0, c_ - y0 + hw + 1), max(0, a_ - x0):max(0, b_ - x0 + 1)] = 0
    # Ø/R işaret çizgileri (eğik leader): yazıdan geçen uzun eğik düz çizgiler silinir, bölgeleri bölmesin
    def _asp(tt):
        bw, bh = tt["box"][2] - tt["box"][0], tt["box"][3] - tt["box"][1]
        return max(bw, bh) / max(1, min(bw, bh))
    # leader yazısı: Ø/R, 45° okunmuş ya da kutusu kareye yakın (çapraz yazılmış) sayı
    lead = [tt for tt in texts if re.match(r"^[ØR]\d", tt["text"]) or abs(tt.get("angle", 0)) == 45
            or (re.search(r"\d", tt["text"]) and len(tt["text"]) >= 4 and _asp(tt) < 1.4)]
    if lead:
        # yayların düz parça sanılmaması için uzun olmalı (büyük yarıçaplı yayın 2 px sapmalı kirişi bundan kısa)
        thm = float(np.median([min(tt["box"][2] - tt["box"][0], tt["box"][3] - tt["box"][1]) for tt in lead]))
        ls = cv2.HoughLinesP(keep * 255, 1, np.pi / 360, 60, minLineLength=int(max(80, 5 * thm)),
                             maxLineGap=int(2 * w) + 2)
        for x1_, y1_, x2_, y2_ in (ls.reshape(-1, 4) if ls is not None else []):
            ang = abs(math.degrees(math.atan2(y2_ - y1_, x2_ - x1_))) % 90
            if ang < 8 or ang > 82:
                continue
            L = math.hypot(x2_ - x1_, y2_ - y1_)
            for tt in lead:
                a2, b2, c2, d2 = tt["box"]
                cx, cy = (a2 + c2) / 2 - x0, (b2 + d2) / 2 - y0
                th = max(10.0, min(c2 - a2, d2 - b2))
                dist = abs((x2_ - x1_) * (y1_ - cy) - (x1_ - cx) * (y2_ - y1_)) / L
                along = ((cx - x1_) * (x2_ - x1_) + (cy - y1_) * (y2_ - y1_)) / L
                if dist < 1.5 * th and -3 * th < along < L + 3 * th:
                    # çizgiyi uzatarak sil (leader'ın tek parçası tespit edilmiş olabilir)
                    ux, uy = (x2_ - x1_) / L, (y2_ - y1_) / L
                    p1 = (int(x1_ - ux * 4 * w), int(y1_ - uy * 4 * w))
                    p2 = (int(x2_ + ux * 4 * w), int(y2_ + uy * 4 * w))
                    cv2.line(keep, p1, p2, 0, int(w) + 3)
                    break
    # yazı karakterleri: çoğu OCR kutusunun içinde kalan küçük parçalar
    tb = np.zeros_like(keep)
    for t in texts:
        a, b, c, d = [int(v) for v in t["box"]]
        tb[max(0, b - y0 - 4):max(0, d - y0 + 4), max(0, a - x0 - 4):max(0, c - x0 + 4)] = 1
    n, lab, st, _ = cv2.connectedComponentsWithStats(keep, connectivity=8)
    for i in range(1, n):
        x, y, ww, hh, area = st[i]
        part = lab[y:y + hh, x:x + ww] == i
        inside = (tb[y:y + hh, x:x + ww][part]).mean()
        if inside > 0.6 or max(ww, hh) < 2.5 * w:
            keep[y:y + hh, x:x + ww][part] = 0
    return keep


def regions(mask, w: float) -> dict:
    """Beyaz bölgeler, dış bölge ve komşuluk seviyeleri (0 dış, tek malzeme, çift delik)."""
    import cv2
    H, W = mask.shape
    sealed = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))  # kılcal boşlukları kapat
    pad = np.pad(sealed, 2, constant_values=0)
    n, lab = cv2.connectedComponents((pad == 0).astype(np.uint8), connectivity=4)
    lab = lab[2:-2, 2:-2]
    ext = {lab[0, 0]} | set(np.unique(lab[0, :])) | set(np.unique(lab[-1, :])) | set(np.unique(lab[:, 0])) \
        | set(np.unique(lab[:, -1]))
    ext.discard(0)  # 0 = çizgi pikselleri
    areas = np.bincount(lab.ravel(), minlength=n)
    minA = (3 * w) ** 2
    rad = int(w * 1.5) + 5  # çizgi + kapatma genişlemesi (5x5) aşılmalı
    kern = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rad + 1, 2 * rad + 1))
    ids = [i for i in range(1, n) if areas[i] >= minA and i not in ext]
    adj: dict[int, set] = {i: set() for i in ids}
    ext_adj = set()
    E = np.isin(lab, list(ext)).astype(np.uint8)
    Ed = cv2.dilate(E, kern)
    for i in ids:
        m = (lab == i).astype(np.uint8)
        md = cv2.dilate(m, kern)
        if (md & E).any() or (Ed & m).any():
            ext_adj.add(i)
        for j in np.unique(lab[md > 0]):
            if j in adj and j != i:
                adj[i].add(int(j))
    level = {i: 1 for i in ext_adj}
    frontier = list(ext_adj)
    while frontier:
        nxt = []
        for i in frontier:
            for j in adj[i]:
                if j not in level:
                    level[j] = level[i] + 1
                    nxt.append(j)
        frontier = nxt
    return {"lab": lab, "ext": ext, "ids": [i for i in ids if i in level], "level": level, "adj": adj}


# --------------------------------------------------------------------------- ölçek
def _fit_circle(pts):
    x, y = pts[:, 0].astype(float), pts[:, 1].astype(float)
    A = np.c_[2 * x, 2 * y, np.ones(len(x))]
    b = x * x + y * y
    (cx, cy, c), *_ = np.linalg.lstsq(A, b, rcond=None)
    r = math.sqrt(max(c + cx * cx + cy * cy, 1e-9))
    err = np.abs(np.hypot(x - cx, y - cy) - r).mean() / r
    return cx, cy, r, err


def _num(s: str):
    m = re.match(r"^[ØR]?(\d+(?:\.\d+)?)$", s)
    return float(m.group(1)) if m else None


def dim_check(bbox, dims) -> list[float]:
    """Geometrik geri bildirim (açık kaynak image-to-CAD çalışmalarındaki 'üret, ölç, karşılaştır' döngüsü):
    kurulacak parçanın dış ölçülerinden resimdeki hiçbir ölçüyle (ya da iki ölçünün toplamıyla) açıklanamayanları döndürür."""
    lin = [v for v in (_num(d) for d in dims) if v]
    lin += [2 * _num(d) for d in dims if d.startswith("R") and _num(d)]
    cands = set(lin) | {a + b for a in lin for b in lin}
    return [round(e, 2) for e in (bbox or []) if e > 0 and not any(abs(c - e) <= max(0.6, 0.03 * e) for c in cands)]


def find_dimlines(img, views) -> None:
    """Her doğrusal ölçünün ölçü çizgisini bulur: d["dimline"] = (dikey mi, a, b, çapraz konum) resim koordinatı."""
    hor, ver = dp._segments(img, 215)  # ince ölçü çizgileri açık gri olabilir
    for v in views:
        x0, y0 = v["box"][:2]
        for d in v["dims"]:
            val = _num(d["text"])
            if not val or d["text"][0] in "ØR" or (d.get("asp", 9) < 1.4 and len(d["text"]) >= 4):
                continue
            tx, ty = d["x"] + x0, d["y"] + y0
            th = d.get("th") or 20
            kw = dict(gap=max(70, 3 * th), ctol=max(28, 1.6 * th), atol=max(40, 2 * th), nearest=True, minlen=2 * th)
            e = dp._chain(ver, ty, tx, **kw) if d["vertical"] else dp._chain(hor, tx, ty, **kw)
            if e:
                d["dimline"] = (bool(d["vertical"]), e[0], e[1], e[2])
                d["_kw"], d["_t"] = kw, (tx, ty)
    # iki ölçü aynı çizgiyi aldıysa: değerine en uygun olan tutar, diğeri o çizgi hariç yeniden arar
    ds = [d for v in views for d in v["dims"] if d.get("dimline")]
    if len(ds) > 2:
        rs = [(d["dimline"][2] - d["dimline"][1]) / _num(d["text"]) for d in ds]
        sc = max(rs, key=lambda r: sum(abs(q / r - 1) < 0.03 for q in rs))
        for d in ds:
            for o in ds:
                if o is d or not o.get("dimline") or not d.get("dimline") or o["dimline"][0] != d["dimline"][0] or abs(o["dimline"][3] - d["dimline"][3]) > 2 \
                        or abs(o["dimline"][1] - d["dimline"][1]) > 4 or abs(o["dimline"][2] - d["dimline"][2]) > 4:
                    continue
                err = lambda q: abs((q["dimline"][2] - q["dimline"][1]) / _num(q["text"]) / sc - 1)
                lose = d if err(d) > err(o) else o
                vert, c_ = lose["dimline"][0], lose["dimline"][3]
                segs = [s for s in (ver if vert else hor) if abs(s[2] - c_) > 2]
                tx, ty = lose["_t"]
                e = dp._chain(segs, ty, tx, **lose["_kw"]) if vert else dp._chain(segs, tx, ty, **lose["_kw"])
                lose["dimline"] = (vert, e[0], e[1], e[2]) if e else None
    # uzatma çizgileri: ölçü çizgisini dik kesen çizgiler. Ok dışarıdaysa (küçük ölçü) asıl uzunluk bunlar arası
    import cv2
    g_ = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    ink_ = g_ < 215  # ince çizgiler açık gri
    lw = line_width(g_)
    run = int(max(12, 5 * lw))
    Hh, Ww = ink_.shape

    def crossings(vert, a_, b_, c_):
        xs = []
        c_ = int(round(c_))
        for s in range(int(a_), int(b_) + 1):
            def col(off_lo, off_hi):
                if vert:
                    y, x0_, x1_ = s, c_ + off_lo, c_ + off_hi
                    return 0 <= y < Hh and 0 <= x0_ and x1_ < Ww and ink_[y, x0_:x1_].all()
                x, y0_, y1_ = s, c_ + off_lo, c_ + off_hi
                return 0 <= x < Ww and 0 <= y0_ and y1_ < Hh and ink_[y0_:y1_, x].all()
            if col(int(2 * lw) + 1, int(2 * lw) + 1 + run) or col(-int(2 * lw) - 1 - run, -int(2 * lw) - 1):
                xs.append(s)
        cl = []
        for s in xs:
            if cl and s - cl[-1][-1] <= 2:
                cl[-1].append(s)
            else:
                cl.append([s])
        return [float(np.mean(c)) for c in cl if len(c) <= 3 * lw + 2]

    for v in views:
        x0, y0 = v["box"][:2]
        for d in v["dims"]:
            e = d.get("dimline")
            if not e or "_t" not in d:
                continue
            along = d["_t"][1] if e[0] else d["_t"][0]
            half = 0.3 * len(d["text"]) * (d.get("th") or 20) + 4  # yazı rakamlarının yatay çizgileri sayılmasın
            cr = [s for s in crossings(*e) if abs(s - along) > half]
            d["_cr"] = cr
            if len(cr) < 2:
                continue
            pairs = list(zip(cr, cr[1:]))
            inside = [p_ for p_ in pairs if p_[0] <= along <= p_[1]]
            p_ = inside[0] if inside else min(pairs, key=lambda q: min(abs(q[0] - along), abs(q[1] - along)))
            if p_[1] - p_[0] < 0.9 * (e[2] - e[1]) and p_[1] - p_[0] > 8:
                d["dimline_span"] = (p_[0], p_[1])
    for v in views:
        for d in v["dims"]:
            d.pop("_kw", None); d.pop("_t", None)
            if "dimline" in d and d["dimline"] is None:
                del d["dimline"]
    # yanlış eşleşmeler (ör. nesne kenarı) ölçek çoğunluğuna uymaz: yalnız tutarlı olanlar silinmeye aday
    ds = [d for v in views for d in v["dims"] if d.get("dimline")]
    rs = [(d["dimline"][2] - d["dimline"][1]) / _num(d["text"]) for d in ds]
    best = max(rs, key=lambda r: sum(abs(q / r - 1) < 0.03 for q in rs), default=None)
    import cv2
    ink = (cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) < 160).astype(np.uint8)
    for v in views:  # yazı vuruşları ok ucu sanılmasın
        for d in v["dims"]:
            if d.get("box"):
                x0_, y0_, x1_, y1_ = [int(q) for q in d["box"]]
                ink[max(0, y0_ - 2):y1_ + 3, max(0, x0_ - 2):x1_ + 3] = 0
    dt = cv2.distanceTransform(ink, cv2.DIST_L2, 3)
    H, W = ink.shape
    athr = max(2.5, 0.95 * line_width(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)))  # köşe/kalın çizgi < ok ucu

    def arrow_at(vert, along, cross, rad):  # ok ucu: ince çizgide olmayan dolu (kalın) leke
        r = int(rad)
        if vert:
            y0_, x0_ = int(along) - r, int(cross) - r
        else:
            x0_, y0_ = int(along) - r, int(cross) - r
        win = dt[max(0, y0_):min(H, y0_ + 2 * r + 1), max(0, x0_):min(W, x0_ + 2 * r + 1)]
        return win.size > 0 and win.max() >= athr

    for d, r in zip(ds, rs):
        ok = best is not None and sum(abs(q / best - 1) < 0.03 for q in rs) >= 2 and abs(r / best - 1) < 0.03
        vert, a_, b_, c_ = d["dimline"]
        rad = max(12, 0.6 * (d.get("th") or 20))
        arrows = arrow_at(vert, a_, c_, rad) or arrow_at(vert, b_, c_, rad)
        d["dimline_ok"] = ok or arrows


def axis_scales(views) -> tuple[float | None, float | None]:
    """Yatay ve dikey ölçü çizgilerinden ayrı ayrı px/mm (en az iki ölçünün %2 içinde doğruladığı küme)."""
    out = []
    for vert in (False, True):
        rs = []
        for v in views:
            for d in v["dims"]:
                val, e = _num(d["text"]), d.get("dimline")
                if not val or d["text"][0] in "ØR" or not e or bool(e[0]) != vert:
                    continue
                sp = d.get("dimline_span") or e[1:3]
                if sp and (sp[1] - sp[0]) > min(2 * (d.get("th") or 20), 40):
                    rs.append((sp[1] - sp[0]) / val)
        sup: list = []
        for r in rs:
            s_ = [q for q in rs if abs(q / r - 1) < 0.02]
            if len(s_) > len(sup):
                sup = s_
        out.append(float(np.mean(sup)) if len(sup) >= 2 else None)
    return out[0], out[1]


def global_scale(img, views, circles_px: list[float]) -> float | None:
    ratios = []
    for v in views:
        for d in v["dims"]:
            val = _num(d["text"])
            e = d.get("dimline")
            if not val or d["text"][0] in "ØR" or not e:
                continue
            th = d.get("th") or 20
            e = d.get("dimline_span") or e[1:]
            if e and (e[1] - e[0]) > min(2 * th, 40):
                ratios.append((e[1] - e[0]) / val)
    if ratios:  # birbirini doğrulayan ≥2 ölçü çizgisi varsa ölçek kesin: daire oyları karışmasın
        lb = max(ratios, key=lambda r: sum(abs(q / r - 1) < 0.02 for q in ratios))
        sup = [q for q in ratios if abs(q / lb - 1) < 0.02]
        if len(sup) >= 2:
            return float(np.mean(sup))
    dias = {(_num(d["text"]) * (2 if d["text"][0] == "R" else 1)) for v in views for d in v["dims"]
            if _num(d["text"]) and d["text"][0] in "ØR"}
    for dia in dias:  # her farklı Ø/daire çifti bir oy (aynı delikler oyu şişirmesin)
        ratios += [c / dia for c in {round(c) for c in circles_px}]
    lin_only = list(ratios)
    ratios = [r for r in ratios if r > 0.2]
    if not ratios:
        return None
    if len(lin_only) == 1 and len(ratios) == 1:  # tek ölçü çizgisi, doğrulayan yok: yine de en iyi tahmin
        return float(lin_only[0])
    best = max(ratios, key=lambda r: sum(abs(q / r - 1) < 0.025 for q in ratios))
    sup = [q for q in ratios if abs(q / best - 1) < 0.025]
    return float(np.mean(sup)) if len(sup) >= 2 else None


# --------------------------------------------------------------------------- görünüş analizi
def _analyze_view(img, v, texts, w):
    m = object_mask(img, v["box"], texts, w, [d["dimline"] for vv in v.get("_all", [v]) for d in vv["dims"]
                                              if d.get("dimline_ok")])
    R = regions(m, w)
    lab = R["lab"]
    holes = [i for i in R["ids"] if R["level"][i] % 2 == 0]
    mats = [i for i in R["ids"] if R["level"][i] % 2 == 1]
    import cv2
    # siluet: dış bölge olmayan her şey; ölçü/uzatma çizgileri (kapatma ile genişlemiş) açma ile atılır
    sil = (~np.isin(lab, list(R["ext"]))).astype(np.uint8)
    k = int(max(3 * w, w + 8))
    sil = cv2.morphologyEx(sil, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    sil = cv2.erode(sil, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(w) + 1, int(w) + 1)))  # çizgi ortası
    n_, lab_, st_, _ = cv2.connectedComponentsWithStats(sil, connectivity=8)
    if n_ > 2:  # ok uçları gibi küçük kopuk lekeler siluet değil
        big = st_[1:, cv2.CC_STAT_AREA].max()
        for i in range(1, n_):
            if st_[i, cv2.CC_STAT_AREA] < 0.03 * big:
                sil[lab_ == i] = 0
    v.update(mask=m, R=R, holes=holes, mats=mats, sil=sil)
    ys, xs = np.where(sil > 0)
    if len(xs):
        v["sbox"] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
        fill = sil.sum() / max(1, (xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1))
    else:
        v["sbox"], fill = None, 1.0
    cnts, _ = cv2.findContours(sil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    verts = sum(len(cv2.approxPolyDP(c, 2 * w, True)) for c in cnts)
    v["fill"] = float(fill)
    # profil görünüşü: dikdörtgen olmayan siluet (uzatmanın gerçek kesiti) ve delikler; yan görünüşler dikdörtgen
    v["score"] = 12 * (1 - min(1.0, fill)) + verts / 4 + 1.5 * len(holes) + len(mats)
    return v


def _circles(img, v, w):
    """Görünüşteki tam dairelerin piksel çapları (Hough, kalın çizgi maskesi üzerinde)."""
    import cv2
    m = (v["mask"] * 255).astype(np.uint8)
    m = cv2.GaussianBlur(m, (5, 5), 0)
    c = cv2.HoughCircles(m, cv2.HOUGH_GRADIENT, 1.5, int(8 * w), param1=100, param2=60,
                         minRadius=int(2 * w), maxRadius=int(max(m.shape) / 2))
    return [] if c is None else [2 * float(r) for r in c[0][:, 2]]


def _hole_circles(v, w):
    """Delik bölgelerini birleştirip daire uyan konturların piksel çaplarını döndürür (ölçek için)."""
    import cv2
    out = []
    if not v["holes"]:
        return out
    hm = np.isin(v["R"]["lab"], v["holes"]).astype(np.uint8)
    hm = cv2.dilate(hm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(w) + 1, int(w) + 1)))
    hm = cv2.morphologyEx(hm, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(2 * w) + 1,) * 2))
    cnts, _ = cv2.findContours(hm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    for c in cnts:
        if len(c) < 20:
            continue
        cx, cy, r, err = _fit_circle(c.reshape(-1, 2))
        if err < 0.03:
            out.append(2 * r)
    return out


def _snap_d(d: float, cands: list[float]) -> float:
    c = min(cands, key=lambda c: abs(c - d), default=None)
    return c if c is not None and abs(c - d) <= max(1.0, 0.16 * d) else round(d * 2) / 2  # küçük delikler eksen işaretiyle küçülür


def rectify(segs: list[dict], cands: list[float], short: float = 1.5, ang: float = 10.0) -> list[dict]:
    """Elle/düşük çözünürlükle izlenen döngüyü temizler: kısa kırıntı çizgileri atar, eş doğrusal çizgileri birleştirir,
    yataya/dikeye yakın çizgileri tam yatay/dikey yapar (köşeler ortak kalır), koordinat farklarını resimdeki
    ölçülere oturtur, yayları yeni uçlarına göre yeniden kurar. Döngü kapalı ve sıralı kalır."""
    if not segs or len(segs) < 3:
        return segs
    S = [{**g, "p": [list(map(float, q)) for q in g["p"]]} for g in segs]
    L = lambda g: math.dist(g["p"][0], g["p"][-1])  # noqa: E731
    for g in S:  # çok yassı "yay" (izleme kırıntısı) aslında çizgidir
        if g["t"] == "arc":
            (x0, y0), (xm, ym), (x1, y1) = g["p"]
            ch = math.hypot(x1 - x0, y1 - y0)
            dev = abs((xm - x0) * (y1 - y0) - (ym - y0) * (x1 - x0)) / ch if ch > 1e-9 else 0
            if ch > 1e-9 and dev < max(0.4, 0.12 * ch):
                g["t"], g["p"] = "line", [g["p"][0], g["p"][2]]
                g.pop("c", None)
                g.pop("r", None)
    # 1) kısa çizgi kırıntıları: komşu uçları ortada birleştir
    changed = True
    while changed and len(S) > 3:
        changed = False
        for i, g in enumerate(S):
            if g["t"] == "line" and L(g) < short:
                prv, nxt = S[i - 1], S[(i + 1) % len(S)]
                m = [(g["p"][0][0] + g["p"][1][0]) / 2, (g["p"][0][1] + g["p"][1][1]) / 2]
                prv["p"][-1], nxt["p"][0] = list(m), list(m)
                S.pop(i)
                changed = True
                break

    def direction(g):
        (x0, y0), (x1, y1) = g["p"][0], g["p"][-1]
        return math.degrees(math.atan2(y1 - y0, x1 - x0))

    # 2) eş doğrusal ardışık çizgileri birleştir (küçük kırılmalar)
    i = 0
    while i < len(S) and len(S) > 3:
        g, h = S[i], S[(i + 1) % len(S)]
        if g["t"] == h["t"] == "line":
            d = abs((direction(g) - direction(h) + 180) % 360 - 180)
            if d < ang:
                g["p"][1] = h["p"][1]
                S.pop((i + 1) % len(S))
                if (i + 1) % (len(S) + 1) == 0:
                    i = max(0, i - 1)
                continue
        i += 1
    n = len(S)
    V = [list(g["p"][0]) for g in S]  # köşe i: S[i] başlangıcı = S[i-1] sonu
    parent = {}

    def find(k):
        while parent.get(k, k) != k:
            k = parent[k]
        return k

    def union(a_, b_):
        parent[find(a_)] = find(b_)
    for i, g in enumerate(S):
        if g["t"] != "line":
            continue
        d = direction(g) % 180
        j = (i + 1) % n
        if min(d, 180 - d) < ang:          # yatay: iki ucun y'si aynı
            union(("y", i), ("y", j))
        elif abs(d - 90) < ang:            # dikey: x'ler aynı
            union(("x", i), ("x", j))
    for ax, k in (("x", 0), ("y", 1)):
        groups: dict = {}
        for i in range(n):
            groups.setdefault(find((ax, i)), []).append(i)
        vals = {r: sum(V[i][k] for i in idx) / len(idx) for r, idx in groups.items()}
        # ölçülere oturt: en küçük değere göre farklar resimdeki ölçülerden birine yakınsa ona eşitlenir
        lo, hi = min(vals.values()), max(vals.values())
        lo = round(lo, 3)
        for r, v in vals.items():
            dv = v - lo
            if v == min(vals.values()):
                vals[r] = lo
                continue
            c = min(cands, key=lambda c: abs(c - dv), default=None) if cands else None
            tol = max(0.8, (0.05 if v == hi else 0.03) * dv)  # dış ölçü biraz daha geniş toleransla oturur
            if c is not None and dv > 0.5 and abs(c - dv) <= tol:
                vals[r] = lo + c
        for r, idx in groups.items():
            for i in idx:
                V[i][k] = vals[r]
    out = []
    for i, g in enumerate(S):
        a_, b_ = V[i], V[(i + 1) % n]
        if g["t"] == "line":
            out.append({"t": "line", "p": [[round(a_[0], 3), round(a_[1], 3)], [round(b_[0], 3), round(b_[1], 3)]]})
            continue
        r = float(g.get("r") or math.dist(g["c"], g["p"][0]))
        half = math.dist(a_, b_) / 2
        if half < 1e-6:
            continue
        r = max(r, half)
        mx, my = (a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2
        ux, uy = (b_[0] - a_[0]) / (2 * half), (b_[1] - a_[1]) / (2 * half)
        nx, ny = -uy, ux
        h_ = math.sqrt(max(0.0, r * r - half * half))
        old = g["c"]
        side = 1 if (old[0] - mx) * nx + (old[1] - my) * ny >= 0 else -1
        c = [mx + side * h_ * nx, my + side * h_ * ny]
        om = g["p"][1]  # yayın eski orta noktası hangi taraftaysa yeni orta nokta da orada
        mside = 1 if (om[0] - mx) * nx + (om[1] - my) * ny >= 0 else -1
        dxm, dym = mx - c[0], my - c[1]
        dl = math.hypot(dxm, dym)
        if dl < 1e-9:
            m = [c[0] + mside * nx * r, c[1] + mside * ny * r]
        else:
            k = 1 if ((om[0] - c[0]) * dxm + (om[1] - c[1]) * dym) >= 0 else -1
            m = [c[0] + k * dxm / dl * r, c[1] + k * dym / dl * r]
        out.append({"t": "arc", "c": [round(c[0], 3), round(c[1], 3)], "r": round(r, 3),
                    "p": [[round(a_[0], 3), round(a_[1], 3)], [round(m[0], 3), round(m[1], 3)], [round(b_[0], 3), round(b_[1], 3)]]})
    return out if len(out) >= 3 or any(g["t"] == "arc" for g in out) else segs


def _loops_from_mask(mask, to_mm, s: float, w: float, dcands: list[float]) -> list[list]:
    """Maske -> [[dış döngü, iç döngüler...], ...] (mm). Daireye uyan döngü {"c","d"} olur."""
    import cv2
    cnts, hier = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if hier is None:
        return []
    hier = hier[0]
    groups = []

    def loop(c):
        pts = c.reshape(-1, 2)
        if len(pts) >= 20:
            cx, cy, r, err = _fit_circle(pts)
            if err < max(0.02, 2.5 / max(r, 1)):
                (ux, uy) = to_mm(cx, cy)
                return {"c": [round(ux, 2), round(uy, 2)], "d": _snap_d(2 * r / s, dcands)}
        mm = np.array([to_mm(px, py) for px, py in pts], dtype=float)
        segs = fit_segments(mm, tol=max(0.25, 0.6 * w / s), rcands=[d / 2 for d in dcands])
        if not segs:
            ap = cv2.approxPolyDP(c, max(1.0, 0.25 * s), True).reshape(-1, 2)
            if len(ap) < 3:
                return None
            return [[round(a, 2), round(b, 2)] for a, b in (to_mm(px, py) for px, py in ap)]
        lens = sorted({round(x, 3) for x in dcands if x > 0})
        combo = lens + [a_ - b_ for a_ in lens for b_ in lens if a_ > b_] + [a_ + b_ for a_ in lens for b_ in lens]
        try:
            segs = rectify(segs, combo, short=max(1.2, 2.5 * w / s))
        except Exception as e:  # noqa: BLE001
            log.warning("döngü düzeltilemedi: %s", e)
        return {"segs": segs} if len(segs) >= 3 or any(s_["t"] == "arc" for s_ in segs) else None
    for i, c in enumerate(cnts):
        if hier[i][3] != -1 or cv2.contourArea(c) < (3 * w) ** 2:
            continue
        g = [loop(c)]
        j = hier[i][2]
        while j != -1:
            if cv2.contourArea(cnts[j]) >= (3 * w) ** 2:
                g.append(loop(cnts[j]))
            j = hier[j][0]
        g = [x for x in g if x]
        if g and not isinstance(g[0], dict) or (g and isinstance(g[0], dict)):
            groups.append(g)
    return groups


def _circ3(a, b, c):
    ax, ay = a
    bx, by = b
    cx, cy = c
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return None
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return ux, uy


def _line_dev(P):
    a, b = P[0], P[-1]
    d = b - a
    L = math.hypot(*d)
    if L < 1e-9:
        return 1e9
    return float(np.abs((P[:, 0] - a[0]) * d[1] - (P[:, 1] - a[1]) * d[0]).max() / L)


def _arc(P, rcands):
    """Uç noktalardan geçen en iyi yay: merkez, uçların orta dikmesi üzerinde. Dönüş (merkez, r, sapma)."""
    a, b = P[0], P[-1]
    m = P[len(P) // 2]
    c = _circ3(a, m, b)
    if c is None:
        return None
    c = np.array(c)
    r = math.hypot(*(a - c))
    dev = float(np.abs(np.hypot(P[:, 0] - c[0], P[:, 1] - c[1]) - r).max())
    # yarıçapı ölçü değerine oturt (uçlar sabit, merkez dikme üzerinde kayar)
    half = math.hypot(*(b - a)) / 2
    rc = min(rcands, key=lambda q: abs(q - r), default=None)
    if rc and abs(rc - r) <= max(0.6, 0.05 * r) and rc > half:
        mid = (a + b) / 2
        nrm = np.array([-(b - a)[1], (b - a)[0]]) / (2 * half)
        side = 1 if np.dot(c - mid, nrm) >= 0 else -1
        c2 = mid + side * nrm * math.sqrt(rc * rc - half * half)
        dev2 = float(np.abs(np.hypot(P[:, 0] - c2[0], P[:, 1] - c2[1]) - rc).max())
        if dev2 <= max(dev * 1.5, 0.5):
            c, r, dev = c2, rc, dev2
    return c, r, dev


_RKNOWN: list[float] = []  # analyze: Ø/R yazılarından yarıçaplar (yay mı köşe mi kararı)


def fit_segments(P, tol: float, rcands: list[float]) -> list[dict]:
    """Kapalı kontur noktalarını (mm) çizgi ve yaylara böler. Dönüş [{"t":"line","p":[a,b]} | {"t":"arc","c","p":[a,m,b]}]."""
    import cv2
    n = len(P)
    if n < 8:
        return []
    # başlangıç: en keskin köşe (yoksa 0)
    ap = cv2.approxPolyDP(P.astype(np.float32).reshape(-1, 1, 2), tol, True).reshape(-1, 2)
    start = int(np.argmin(np.hypot(P[:, 0] - ap[0][0], P[:, 1] - ap[0][1]))) if len(ap) else 0
    Q = np.vstack([P[start:], P[:start], P[start:start + 1]])
    out, i = [], 0
    N = len(Q) - 1
    while i < N:
        best = None
        lo, hi = i + 2, N
        # en uzun uyan parçayı ikili aramayla bul (önce çizgi, sonra yay)
        for kind in ("line", "arc"):
            a, b, ok = lo, hi, None
            while a <= b:
                j = (a + b) // 2
                seg = Q[i:j + 1]
                if kind == "line":
                    good = _line_dev(seg) <= tol
                    res = None
                else:
                    res = _arc(seg, rcands) if len(seg) >= 5 else None
                    good = res is not None and res[2] <= tol and res[1] < 1e4
                if good:
                    ok, a = (j, res), j + 1
                else:
                    b = j - 1
            if ok and (best is None or ok[0] > best[1] + 2):
                best = (kind, ok[0], ok[1])
        if best is None:
            best = ("line", min(i + 2, N), None)
        kind, j, res = best
        if kind == "line":
            out.append({"t": "line", "p": [Q[i].tolist(), Q[j].tolist()]})
        else:
            c, r, _ = res
            out.append({"t": "arc", "c": [float(c[0]), float(c[1])], "r": float(r),
                        "p": [Q[i].tolist(), Q[(i + j) // 2].tolist(), Q[j].tolist()]})
        i = j
    # ardışık eş doğrusal çizgileri birleştir
    merged = []
    for s_ in out:
        if merged and s_["t"] == "line" and merged[-1]["t"] == "line":
            A = np.array([merged[-1]["p"][0], merged[-1]["p"][1], s_["p"][1]])
            if _line_dev(A) <= tol * 0.5:
                merged[-1]["p"][1] = s_["p"][1]
                continue
        merged.append(s_)
    # ölçüsü olmayan küçük açılı yaylar (bulanık köşe yuvarlanması / hafif bombe) çizgiye döner
    if rcands and os.environ.get('NF_ARC', '1') == '1':
        fixed = []
        for s_ in merged:
            if s_["t"] == "arc":
                c_, a_, b_ = np.array(s_["c"]), np.array(s_["p"][0]), np.array(s_["p"][2])
                va, vb = a_ - c_, b_ - c_
                sweep = abs(math.degrees(math.atan2(va[0] * vb[1] - va[1] * vb[0], float(np.dot(va, vb)))))
                r_ = s_["r"]
                known = any(abs(q - r_) <= max(0.6, 0.12 * r_) for q in (_RKNOWN or rcands))
                if sweep < 15:
                    fixed.append({"t": "line", "p": [s_["p"][0], s_["p"][2]]})
                    continue
                if not known and sweep < 120:
                    ta, tb = np.array([-va[1], va[0]]), np.array([-vb[1], vb[0]])  # uçlardaki teğetler
                    den = ta[0] * tb[1] - ta[1] * tb[0]
                    if abs(den) > 1e-9:
                        k_ = ((b_ - a_)[0] * tb[1] - (b_ - a_)[1] * tb[0]) / den
                        q = a_ + k_ * ta
                        fixed += [{"t": "line", "p": [s_["p"][0], q.tolist()]}, {"t": "line", "p": [q.tolist(), s_["p"][2]]}]
                        continue
            fixed.append(s_)
        merged = []
        for s_ in fixed:
            if merged and s_["t"] == "line" and merged[-1]["t"] == "line":
                A = np.array([merged[-1]["p"][0], merged[-1]["p"][1], s_["p"][1]])
                if _line_dev(A) <= tol * 0.5:
                    merged[-1]["p"][1] = s_["p"][1]
                    continue
            merged.append(s_)
    for s_ in merged:
        for k in ("p",):
            s_[k] = [[round(x, 3), round(y, 3)] for x, y in s_[k]]
        if "c" in s_:
            s_["c"] = [round(s_["c"][0], 3), round(s_["c"][1], 3)]
            s_["r"] = round(s_["r"], 3)
    return merged


def _snap_len(v: float, cands: list[float], tol: float = 1.2) -> float:
    c = min(cands, key=lambda c: abs(c - v), default=None)
    return c if c is not None and abs(c - v) <= max(tol, 0.08 * v) else round(v * 2) / 2


def _turned(img, views, s, w, texts):
    """Döner (tornalanmış) parça: bir görünüş yalnız eş merkezli dairelerden oluşur (uç görünüş), hizalı
    görünüşün siluet genişliği eksen boyunca çapları verir. Değilse None."""
    E = None
    for v in views:
        circ = [c for c in _view_circles(v, w)]
        if not circ:
            continue
        cx0, cy0, r0 = max(circ, key=lambda c: c[2])
        if all(abs(c[0] - cx0) < 3 * w and abs(c[1] - cy0) < 3 * w for c in circ):
            sb = v["sbox"]
            if abs((sb[2] - sb[0]) - 2 * r0) < 4 * w + 0.03 * r0 and abs((sb[3] - sb[1]) - 2 * r0) < 4 * w + 0.03 * r0:
                if E is None or r0 > E[1]:
                    E = (v, r0, sorted(c[2] for c in circ))
    if E is None:
        return None
    Ev, R, radii = E
    dvals = sorted({_num(d["text"]) for v in views for d in v["dims"] if _num(d["text"])})

    def ext(v, k):
        return v["box"][k] + v["sbox"][k], v["box"][k] + v["sbox"][k + 2]
    best = None
    for v in views:
        if v is Ev:
            continue
        for k in (0, 1):  # k=1: satır paylaşımı (yan yana) -> eksen yatay
            a0, a1 = ext(Ev, k)
            b0, b1 = ext(v, k)
            if abs((b1 - b0) - (a1 - a0)) < 4 * w + 0.03 * (a1 - a0) and min(a1, b1) - max(a0, b0) > 0.6 * (a1 - a0):
                area = (v["sbox"][2] - v["sbox"][0]) * (v["sbox"][3] - v["sbox"][1])
                if best is None or area > best[2]:
                    best = (v, k, area)
    if best is None:
        return None
    S, k, _ = best
    sil = S["sil"]
    prof = (sil.sum(axis=0) if k == 1 else sil.sum(axis=1)).astype(float)  # eksen boyunca kesit genişliği (px)
    idx = np.where(prof > 0)[0]
    if len(idx) < 10:
        return None
    prof = prof[idx[0]:idx[-1] + 1]
    # siluet, eksene dik yönde merkezlenmiş olmalı (dönel simetri)
    outer, run0, cur = [], 0, None
    def snap(d):  # ölçü değerine, yoksa tam mm'ye (tasarım değerleri çoğunlukla tam sayı)
        if dvals and min(abs(c - d) for c in dvals) <= max(0.6, 0.03 * d):
            return min(dvals, key=lambda c: abs(c - d))
        return float(round(d)) if abs(d - round(d)) <= 0.6 else round(d * 2) / 2
    for i, px in enumerate(list(prof) + [-1]):
        d = (px - w) / s if px >= 0 else None  # siluet çizgi ortasından: bir çizgi kalınlığı fazla
        if cur is None:
            cur, run0 = d, i
        elif d is None or abs(d - cur) > max(0.8, 0.04 * cur):
            if (i - run0) / s >= 0.8:
                outer.append({"d": snap(cur), "z0": round(run0 / s, 2), "z1": round(i / s, 2)})
            cur, run0 = d, i
    if len(outer) < 1:
        return None
    # komşu eşleri birleştir, uçları tam sayıya oturt
    merged = []
    for q in outer:
        if merged and abs(merged[-1]["d"] - q["d"]) < 0.3:
            merged[-1]["z1"] = q["z1"]
        else:
            merged.append(dict(q))
    L = merged[-1]["z1"]
    lin_t = {float(m_.group(0).replace(",", ".")) for x in texts
             if not re.match(r"^\W*[ØΦφRr⌀]", x["text"]) and (m_ := re.fullmatch(r"\d+(?:[.,]\d+)?", dp.to_mm(dp._clean_dim(x["text"]) or "")))}
    zv = sorted(set(dvals) | {a + b for a in lin_t for b in lin_t})  # zincir ölçüler (30 + 15 = toplam boy)
    Ls = min(zv, key=lambda c: abs(c - L)) if zv else L
    if abs(Ls - L) > max(1.0, 0.03 * L):
        Ls = round(L * 2) / 2
    for i in range(len(merged) - 1):
        z = (merged[i]["z1"] + merged[i + 1]["z0"]) / 2  # geçiş bölgesinin ortası
        zs = min(zv, key=lambda c: abs(c - z)) if zv else z
        merged[i]["z1"] = merged[i + 1]["z0"] = zs if abs(zs - z) < 0.6 else float(round(z))
    merged[0]["z0"], merged[-1]["z1"] = 0.0, float(Ls)
    if max(q["d"] for q in merged) < 0.85 * 2 * R / s:
        return None  # uç görünüşün en büyük dairesi siluetle uyuşmuyor
    inner = []
    holes = [r for r in radii if r < 0.97 * R]
    if Ev["holes"] and holes:  # uç görünüşte delik varsa boydan boya kabul (gizli çizgi yoksa)
        inner.append({"d": snap(2 * min(holes) / s), "z0": 0.0, "z1": float(Ls)})
    return {"op": "revolve", "axis": "z", "outer": merged, "inner": inner}


def _view_circles(v, w):
    """Uç görünüş daireleri (piksel): dış siluet + delikler. Siluet daire değilse []."""
    import cv2
    if v.get("sil") is None:
        return []
    cs, _ = cv2.findContours(v["sil"].astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if len(cs) != 1 or len(cs[0]) < 40:
        return []
    cx, cy, r, err = _fit_circle(cs[0].reshape(-1, 2))
    if err > 0.02:
        return []
    out = [(cx, cy, r + w / 2)]
    out += [(c[0], c[1], c[2]) for c in _hole_circles_xy(v, w)]
    return out


def _hole_circles_xy(v, w):
    import cv2
    out = []
    if not v["holes"]:
        return out
    hm = np.isin(v["R"]["lab"], v["holes"]).astype(np.uint8)
    hm = cv2.dilate(hm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(w) + 1, int(w) + 1)))
    hm = cv2.morphologyEx(hm, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(2 * w) + 1,) * 2))
    cnts, _ = cv2.findContours(hm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    for c in cnts:
        if len(c) >= 20:
            cx, cy, r, err = _fit_circle(c.reshape(-1, 2))
            if err < 0.03:
                out.append((cx, cy, r + w / 2))
    return out


def _loop_pts(lp):
    """Döngünün yaklaşık köşe noktaları (çokgen, segs ya da daire)."""
    if isinstance(lp, dict) and "d" in lp:
        r = lp["d"] / 2
        return [[lp["c"][0] - r, lp["c"][1] - r], [lp["c"][0] + r, lp["c"][1] + r]]
    if isinstance(lp, dict) and lp.get("segs"):
        return [q for sg in lp["segs"] for q in sg["p"]]
    return [list(q) for q in lp]


def analyze(data: bytes, emit=None, strategy: str = "bands", _fixed: bool = False) -> dict | None:
    if strategy == "boolean":  # gerçek Boolean: her görünüşün siluet gövdesi ayrı, sonra Birleştir > Ortak
        r = _analyze(data, emit, "hull", _fixed)
        if r:
            r["spec"]["features"] = to_boolean(r["spec"]["features"])
            r["info"]["strategy"] = "boolean"
            r["notes"] = [n for n in r["notes"] if "kesişim" not in n] + [
                "Boolean: görünüş siluetleri ayrı gövde olarak tam boy uzatıldı, Birleştir > Ortak ile ortak hacim alındı"]
        return r
    return _analyze(data, emit, strategy, _fixed)


def to_boolean(feats: list[dict]) -> list[dict]:
    """Görünüş kesişimi özellik listesini gerçek Boolean'a çevirir: profil gövdesi + her öteki görünüşün siluet
    gövdesi (ayrı gövde, mode "body"), sonra "common" (Birleştir > Ortak), en son delikler."""
    adds = [f for f in feats if f.get("mode") == "add"]
    bodies = [{"op": "prism", "mode": "body", "axis": f["axis"], "loops": [f["loops"][1]], "z0": f["z0"], "z1": f["z1"]}
              for f in feats if f.get("ring")]
    # siluetler başka ölçekle izlendi: kutularını profil gövdesinin kapladığı alana oturt (ölçülerle eşlenmiş olan o)
    pts3 = []
    for f in adds:
        for q in _pts2(f["loops"]):
            pts3.append((q[0], q[1], f["z0"]))
            pts3.append((q[0], q[1], f["z1"]))
    if pts3:
        lo = [min(q[i] for q in pts3) for i in range(3)]
        hi = [max(q[i] for q in pts3) for i in range(3)]
        for bd in bodies:
            ia, ib = (1, 2) if bd["axis"] == "x" else (0, 2)  # döngü koordinatları: eksen x -> (y, z); y -> (x, z)
            bd["loops"] = [_fit_loop(lp, (lo[ia], hi[ia]), (lo[ib], hi[ib]), bd["loops"]) for lp in bd["loops"]]
    holes = [f for f in feats if f.get("mode") == "cut" and not f.get("ring")]
    if not bodies:
        return feats
    return adds + bodies + [{"op": "common"}] + holes


def _pts2(loops) -> list:
    out = []
    for lp in loops:
        if isinstance(lp, list):
            out += lp
        elif lp.get("segs"):
            out += [q for sg in lp["segs"] for q in sg["p"]]
        elif "c" in lp:
            out += [[lp["c"][0] - lp["d"] / 2, lp["c"][1] - lp["d"] / 2], [lp["c"][0] + lp["d"] / 2, lp["c"][1] + lp["d"] / 2]]
    return out


def _fit_loop(lp, ra, rb, all_loops):
    """Döngüyü (iki eksende ayrı ölçekle) hedef aralıklara oturtur; yay merkezi ve yarıçapı da ölçeklenir."""
    pts = _pts2(all_loops)
    a0, a1 = min(q[0] for q in pts), max(q[0] for q in pts)
    b0, b1 = min(q[1] for q in pts), max(q[1] for q in pts)
    if a1 - a0 < 1e-6 or b1 - b0 < 1e-6:
        return lp
    ka, kb = (ra[1] - ra[0]) / (a1 - a0), (rb[1] - rb[0]) / (b1 - b0)
    if not (0.85 < ka < 1.15 and 0.85 < kb < 1.15):  # çok farklıysa siluet başka bir şeydir: dokunma
        return lp
    f = lambda q: [round(ra[0] + (q[0] - a0) * ka, 3), round(rb[0] + (q[1] - b0) * kb, 3)]  # noqa: E731
    if isinstance(lp, list):
        return [f(q) for q in lp]
    if lp.get("segs"):
        segs = []
        for sg in lp["segs"]:
            g = {**sg, "p": [f(q) for q in sg["p"]]}
            if "c" in sg:
                g["c"] = f(sg["c"])
                g["r"] = round(sg.get("r", 0) * (ka + kb) / 2, 3)
            segs.append(g)
        return {"segs": segs}
    return {"c": f(lp["c"]), "d": round(lp["d"] * (ka + kb) / 2, 3)}


def _analyze(data: bytes, emit=None, strategy: str = "bands", _fixed: bool = False) -> dict | None:
    """Teknik resimden prizma özellik listesi; olmazsa None. Dönüş: {"spec", "notes", "info"}.

    strategy="hull" (görünüş kesişimi): profil görünüşünün dış hattı tam boy uzatılır, öteki görünüşlerin dış
    hatlarıyla kesişimi alınır (dışları kesilir), sonra delikler açılır. "bands": bölge bölge derinlik bantları."""
    import cv2
    img, up = dp.upscale(dp._load(data))
    texts = dp.read_texts(img)
    views, _ = dp.find_views(img, texts)
    views = [v for v in views if not v.get("iso")]
    if not views:
        return None
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    w = line_width(gray)
    find_dimlines(img, views)
    if not _fixed:  # resim bir yönde gerilmişse (yatay ve dikey ölçek farklı) önce düzelt, sonra baştan oku
        sh, sv = axis_scales(views)
        if sh and sv and abs(sv / sh - 1) > 0.04:
            src = dp._load(data)
            H0, W0 = src.shape[:2]
            fixed = cv2.resize(src, (W0, max(8, int(round(H0 * sh / sv)))), interpolation=cv2.INTER_CUBIC)
            ok_, buf = cv2.imencode(".png", fixed)
            if ok_:
                if emit:
                    emit(f"📏 Resim dikeyde {sv / sh:.2f} kat gerilmiş; ölçek düzeltilip yeniden okunuyor")
                ky = fixed.shape[0] / H0
                saved = dict(dp._OVR)
                try:
                    if saved.get("views") or saved.get("skip"):
                        dp._OVR.update(
                            size=(W0, fixed.shape[0]),
                            views=[{**o, "box": [o["box"][0], o["box"][1] * ky, o["box"][2], o["box"][3] * ky]}
                                   for o in saved["views"] or []] or None,
                            skip=[{**k, "y": float(k.get("y", 0)) * ky} for k in saved["skip"]])
                    r = _analyze(buf.tobytes(), emit, strategy, _fixed=True)
                finally:
                    dp._OVR.update(saved)
                if r:
                    r["info"]["stretch_fixed"] = round(sv / sh, 3)
                    return r
    def _inside(a, b):  # görünüş içindeki daire/detay ayrı görünüş sayılmasın
        return a is not b and a["box"][0] >= b["box"][0] - 4 and a["box"][1] >= b["box"][1] - 4 \
            and a["box"][2] <= b["box"][2] + 4 and a["box"][3] <= b["box"][3] + 4
    views = [v for v in views if not any(_inside(v, o) for o in views)]
    for v in views:
        v["_all"] = views
        _analyze_view(img, v, texts, w)
    # yalnız ölçü yazısı/çizgisinden oluşan "görünüşlerin" ölçüleri en yakın gerçek görünüşe aktarılır
    real = [v for v in views if v["sbox"] is not None]
    for v in views:
        if v["sbox"] is None and v["dims"] and real:
            cx_, cy_ = (v["box"][0] + v["box"][2]) / 2, (v["box"][1] + v["box"][3]) / 2

            def _gap(o):
                b = o["box"]
                return max(b[0] - cx_, 0, cx_ - b[2]) + max(b[1] - cy_, 0, cy_ - b[3])
            near = min(real, key=_gap)
            near["dims"] = near["dims"] + v["dims"]
    views = [v for v in views if v["sbox"] is not None and (v["dims"] or v["holes"] or v["mats"])]
    dimmed = [v for v in views if v["dims"]]
    if not dimmed:
        return None
    circ = [c + w for v in views for c in _hole_circles(v, w)]  # delik bölgesi çizginin iç kenarında
    s = global_scale(img, views, circ)
    if not s:
        return None
    tr = _turned(img, views, s, w, texts)
    if tr:
        if emit:
            emit("📐 Döner parça: " + ", ".join(f"Ø{q['d']:g} ({q['z1'] - q['z0']:g} mm)" for q in tr['outer']))
        return {"spec": {"object": "teknik resimden döner parça", "features": [tr]}, "notes": [],
                "info": {"scale_px_per_mm": round(s, 3), "upscale": round(up, 2), "line_width_px": w,
                         "profile_view": "döner", "depth_view": None, "holes": len(tr['inner']),
                         "dims": [d['text'] for v in views for d in v['dims']], "height": tr['outer'][-1]['z1']}}
    P = max(views, key=lambda v: v["score"])  # ölçüsüz görünüş de profil olabilir (ölçek diğerlerinden)

    def aligned(a, b, k):  # k=0 sütun (x) paylaşımı, k=1 satır (y)
        a0, a1 = a["box"][k] + a["sbox"][k], a["box"][k] + a["sbox"][k + 2]
        b0, b1 = b["box"][k] + b["sbox"][k], b["box"][k] + b["sbox"][k + 2]
        ov = min(a1, b1) - max(a0, b0)
        return ov > 0.6 * min(a1 - a0, b1 - b0)
    pa = (P["sbox"][2] - P["sbox"][0]) * (P["sbox"][3] - P["sbox"][1])
    ok = [v for v in views if v is not P and (v["dims"] or
          (v["sbox"][2] - v["sbox"][0]) * (v["sbox"][3] - v["sbox"][1]) > 0.15 * pa)]
    cands = [(v, 0) for v in ok if aligned(P, v, 0)] + [(v, 1) for v in ok if aligned(P, v, 1)]
    D, share = min(cands, key=lambda c: c[0]["fill"]) if cands else (None, None)

    px0, py0 = P["box"][0], P["box"][1]
    sb = P["sbox"]
    ox, oy = px0 + (sb[0] + sb[2]) / 2, py0 + (sb[1] + sb[3]) / 2
    all_dims = [d["text"] for v in views for d in v["dims"]]
    dvals = sorted({_num(t) * (2 if t.startswith("R") else 1) for t in all_dims if _num(t)})
    lin = sorted({_num(t) for t in all_dims if _num(t) and t[0] not in "ØR"})
    global _RKNOWN
    _RKNOWN = sorted({_num(t) / (1 if t.startswith("R") else 2) for t in all_dims if _num(t) and t[0] in "ØR"})

    # Ölçeksiz çizilmiş resimler: her görünüşün her ekseni kendi ölçüsüne oturtulur (dış ölçü %12 içinde bir ölçüye yakınsa)
    def _axs(px_len, V, vert=None):
        # yalnız o görünüşün kendi ölçüleri; %9dan yakın olan (ölçekli çizimde zaten <%2 tutar)
        own = sorted({_num(d_["text"]) for d_ in V["dims"] if _num(d_["text"]) and d_["text"][0] not in "ØR"})
        v_ = px_len / s
        if not own or v_ <= 0:
            return s
        best = min(own, key=lambda d_: abs(d_ - v_))
        if abs(best - v_) / best < 0.09:
            return px_len / best
        # ölçeksiz/eskiz çizim: o yöndeki en büyük ölçü genelde dış ölçüdür (%25 içinde ise ona oturt)
        same = [_num(d_["text"]) for d_ in V["dims"] if _num(d_["text"]) and d_["text"][0] not in "ØR"
                and vert is not None and bool(d_.get("vertical")) == vert]
        if same and abs(max(same) - v_) / max(same) < 0.25:
            return px_len / max(same)
        return s
    sxP, syP = _axs(sb[2] - sb[0], P, False), _axs(sb[3] - sb[1], P, True)
    if os.environ.get("NF_DEBUG"):
        print("axs", s, sxP, syP, [d_["text"] for d_ in P["dims"]], sb)
    sdep = s

    def to_mm_P(px, py):
        return ((px + px0 - ox) / sxP, (oy - (py + py0)) / syP)

    lab = P["R"]["lab"]
    wk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(w) + 1, int(w) + 1))
    holes_m = np.isin(lab, P["holes"]).astype(np.uint8)
    if P["holes"]:  # delik parçalarını (eksen çizgileriyle bölünmüş) birleştir, sınırı çizgi ortasına getir
        g_ = int(w) + 5
        holes_m = cv2.dilate(holes_m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * g_ + 1,) * 2))
        e_ = max(1, g_ - int(round(w / 2)))
        holes_m = cv2.erode(holes_m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * e_ + 1,) * 2))
    sil = P["sil"]
    notes = []

    # derinlik bantları
    bands: dict[int, tuple[float, float]] = {}
    if D is not None:
        dx0, dy0 = D["box"][0], D["box"][1]
        dsil = D["sil"]
        sbD0 = D["sbox"]
        sdep = _axs(sbD0[3] - sbD0[1], D, True) if share == 0 else _axs(sbD0[2] - sbD0[0], D, False)
        if share == 0:  # D sütunları P sütunlarıyla aynı; D satırları derinlik
            cols = {}
            for c in range(dsil.shape[1]):
                r = np.where(dsil[:, c] > 0)[0]
                if len(r):
                    cols[c + dx0] = (r.min() + dy0, r.max() + dy0)
            base = max(b for a, b in cols.values())

            def depth(a, b):
                return ((base - b) / sdep, (base - a) / sdep)
        else:
            cols = {}
            for rr in range(dsil.shape[0]):
                c = np.where(dsil[rr, :] > 0)[0]
                if len(c):
                    cols[rr + dy0] = (c.min() + dx0, c.max() + dx0)
            base = min(a for a, b in cols.values())

            def depth(a, b):
                return ((a - base) / sdep, (b - base) / sdep)
        explained = {}
        for i in P["mats"]:
            ys_, xs_ = np.where(lab == i)
            keys = np.unique((xs_ + px0) if share == 0 else (ys_ + py0))
            iv = [cols[k] for k in keys if k in cols]
            if not iv:
                continue
            lo, hi = max(a for a, b in iv), min(b for a, b in iv)
            if hi - lo < 2 * w:  # kesişim yok -> birleşim
                lo, hi = min(a for a, b in iv), max(b for a, b in iv)
            bands[i] = (lo, hi)
            for k in keys:
                if k in cols:
                    explained.setdefault(k, []).append((lo, hi))
        bad = [k for k, (a, b) in cols.items() if k in explained
               and not any(lo <= a + 2 * w and hi >= b - 2 * w for lo, hi in explained[k])]
        if strategy == "hull" and cols:
            lo_all, hi_all = min(a for a, b in cols.values()), max(b for a, b in cols.values())
            bands = {i: (lo_all, hi_all) for i in P["mats"]}
            notes.append("görünüş kesişimi: profil tam boy, öteki görünüşlerin siluetiyle kesişim kullanıldı")
        elif len(bad) > 0.05 * len(cols):  # tek bant açıklamıyor -> bölgelerin bandını genişlet, D silueti ile kes
            for i in list(bands):
                ys_, xs_ = np.where(lab == i)
                keys = np.unique((xs_ + px0) if share == 0 else (ys_ + py0))
                iv = [cols[k] for k in keys if k in cols]
                bands[i] = (min(a for a, b in iv), max(b for a, b in iv))
            notes.append("derinlik görünüşü siluetiyle kesişim kullanıldı")
        bands_mm = {i: depth(*bands[i]) for i in bands}
    else:
        th = min(lin) if lin else 10.0
        bands_mm = {i: (0.0, th) for i in P["mats"]}
        notes.append(f"derinlik görünüşü bulunamadı; kalınlık {th:g} mm varsayıldı")
    if not bands_mm:
        return None
    zc = sorted({v for b in bands_mm.values() for v in b})
    zc_c = lin + [a / 2 for a in lin] + [a - b for a in lin for b in lin if a > b] \
        + [(a + b) / 2 for a in lin for b in lin] + [(a - b) / 2 for a in lin for b in lin if a > b] + [0.0]
    zc0 = min(zc)
    zc_snap = {z: zc0 + _snap_len(z - zc0, zc_c) for z in zc}
    groups: dict[tuple, list[int]] = {}
    for i, (a, b) in bands_mm.items():
        groups.setdefault((zc_snap[a], zc_snap[b]), []).append(i)
    zmin = min(k[0] for k in groups)
    feats = []
    for (a, b), ids in sorted(groups.items(), key=lambda kv: -(kv[0][1] - kv[0][0])):
        m = np.isin(lab, ids).astype(np.uint8)
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(w) + 11,) * 2)) & sil
        m = m & (1 - holes_m)
        for g in _loops_from_mask(m, to_mm_P, s, w, dvals):
            feats.append({"op": "prism", "mode": "add", "axis": "z", "loops": g,
                          "z0": round(a - zmin, 2), "z1": round(b - zmin, 2)})
    if not feats:
        return None
    ztop = max(f["z1"] for f in feats)
    if D is not None and notes and "kesişim" in notes[-1]:
        # D siluetinin dışı (kutusu içinde) eksen boyunca kesilir
        dsil = D["sil"]
        y0b, x0b = D["box"][1], D["box"][0]
        sbD = D["sbox"]
        if share == 0:
            def to_mm_D(px, py):
                return ((px + x0b - ox) / sxP, (base - (py + y0b)) / sdep - zmin)
            axis, span = "y", (-(sb[3] - sb[1]) / s, (sb[3] - sb[1]) / s)
        else:
            def to_mm_D(px, py):
                return ((oy - (py + y0b)) / syP, (px + x0b - base) / sdep - zmin)
            axis, span = "x", (-(sb[2] - sb[0]) / s, (sb[2] - sb[0]) / s)
        # görsel gövde (visual hull): D siluetinin dışı + D'deki delikler eksen boyunca kesilir.
        # Tek çizim: dış çerçeve + siluet + delikler (iç içe döngüler; SolidWorks halkayı ve delikleri keser)
        dm = dsil.copy()
        if D["holes"]:
            hmD = np.isin(D["R"]["lab"], D["holes"]).astype(np.uint8)
            g_ = int(w) + 5
            hmD = cv2.dilate(hmD, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * g_ + 1,) * 2))
            e_ = max(1, g_ - int(round(w / 2)))
            hmD = cv2.erode(hmD, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * e_ + 1,) * 2))
            dm = dm & (1 - hmD)
        groups_D = _loops_from_mask(dm, to_mm_D, s, w, dvals)
        if os.environ.get("NF_DEBUG"):
            print("D loops", groups_D)
        if groups_D:
            g = max(groups_D, key=len)
            pts = [q for lp in g[:1] for q in _loop_pts(lp)]
            if pts:
                xs_ = [q[0] for q in pts]; ys_ = [q[1] for q in pts]
                mrg = 3.0
                rect = [[min(xs_) - mrg, min(ys_) - mrg], [max(xs_) + mrg, min(ys_) - mrg],
                        [max(xs_) + mrg, max(ys_) + mrg], [min(xs_) - mrg, max(ys_) + mrg]]
                # halka (çerçeve - siluet) ve delikler ayrı kesimler: üç seviyeli iç içe çizimi SolidWorks kesmiyor
                feats.append({"op": "prism", "mode": "cut", "axis": axis, "loops": [rect, g[0]],
                              "z0": round(span[0], 2), "z1": round(span[1], 2), "ring": True})
                for lp in g[1:]:
                    feats.append({"op": "prism", "mode": "cut", "axis": axis, "loops": [lp],
                                  "z0": round(span[0], 2), "z1": round(span[1], 2)})
                if len(g) > 1:
                    notes.append(f"{D['where']} görünüşünden {len(g) - 1} delik")
    # üçüncü görünüşteki delikler (ör. L braketin taban delikleri): D ile hizalı görünüşte daireler -> boydan boya delik
    if D is not None and feats:
        zmin_ = locals().get("zmin", 0.0)
        hx = (sb[2] - sb[0]) / 2 / s  # profil yatay yarı açıklığı
        hy = (sb[3] - sb[1]) / 2 / s
        for V in views:
            if V is P or V is D or V.get("sbox") is None:
                continue
            k = 1 - share  # V, D ile diğer eksende hizalı olmalı
            if not aligned(D, V, k):
                continue
            vb = V["box"]
            if strategy == "hull":  # üçüncü görünüşün dış hattıyla da kesişim (çerçeve - siluet halkası kesilir)
                vsb = V["sbox"]
                if share == 1:  # V satırları profil x'i (kendi ölçeğiyle), sütunları D ile aynı derinlik
                    syV, hxm = _axs(vsb[3] - vsb[1], V, True), (sb[2] - sb[0]) / 2 / sxP

                    def to_mm_V(px, py, vsb=vsb, syV=syV, hxm=hxm):
                        return ((py - vsb[1]) / syV - hxm, (px + vb[0] - base) / sdep - zmin_)
                    v_axis, v_span = "y", (round(-hy - 1, 2), round(hy + 1, 2))
                else:
                    sxV, hym = _axs(vsb[2] - vsb[0], V, False), (sb[3] - sb[1]) / 2 / syP

                    def to_mm_V(px, py, vsb=vsb, sxV=sxV, hym=hym):
                        return ((px - vsb[0]) / sxV - hym, (base - (py + vb[1])) / sdep - zmin_)
                    v_axis, v_span = "x", (round(-hx - 1, 2), round(hx + 1, 2))
                gv = _loops_from_mask(V["sil"], to_mm_V, s, w, dvals)
                if gv:
                    outer = max(gv, key=len)[0]
                    pts = _loop_pts(outer)
                    if pts:
                        xs_ = [q[0] for q in pts]
                        ys_ = [q[1] for q in pts]
                        rect = [[min(xs_) - 3, min(ys_) - 3], [max(xs_) + 3, min(ys_) - 3],
                                [max(xs_) + 3, max(ys_) + 3], [min(xs_) - 3, max(ys_) + 3]]
                        feats.append({"op": "prism", "mode": "cut", "axis": v_axis, "loops": [rect, outer],
                                      "z0": v_span[0], "z1": v_span[1], "ring": True})
                        notes.append(f"{V['where']} görünüşünün dış hattıyla kesişim")
            if not V["holes"]:
                continue
            for cx_, cy_, r_ in _hole_circles_xy(V, w):
                gx, gy = cx_ + vb[0], cy_ + vb[1]
                d_ = _snap_d(2 * r_ / s, dvals)
                if share == 1:  # D sütunları derinlik; V sütunları da derinlik, V satırları profil x'i
                    z_ = (gx - base) / sdep - zmin_
                    u_ = (gy - (vb[1] + V["sbox"][1])) / s - hx
                    feats.append({"op": "cyl", "mode": "cut", "axis": "y", "c": [round(u_, 2), 0, round(z_, 2)],
                                  "d": d_, "from": round(-hy - 1, 2), "to": round(hy + 1, 2)})
                else:  # D satırları derinlik; V satırları da derinlik, V sütunları profil y'si
                    z_ = (base - gy) / sdep - zmin_
                    u_ = (gx - (vb[0] + V["sbox"][0])) / s - hy
                    feats.append({"op": "cyl", "mode": "cut", "axis": "x", "c": [0, round(u_, 2), round(z_, 2)],
                                  "d": d_, "from": round(-hx - 1, 2), "to": round(hx + 1, 2)})
                notes.append(f"Yan görünüş deliği Ø{d_:g}")
    info = {"strategy": strategy, "scale_px_per_mm": round(s, 3), "upscale": round(up, 2), "line_width_px": w,
            "profile_view": P["where"], "depth_view": D["where"] if D else None,
            "holes": len(P["holes"]), "dims": all_dims, "height": ztop}
    if emit:
        emit(f"📐 Kontur yöntemi: profil {P['where']}, derinlik {D['where'] if D else 'yok'}, "
             f"ölçek {s:.2f} px/mm, {len(feats)} işlem")
    return {"spec": {"object": "teknik resimden parça", "features": feats}, "notes": notes, "info": info}

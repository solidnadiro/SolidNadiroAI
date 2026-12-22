"""Mühendislik bilgi kartları: standart ölçüler ve tasarım kuralları (ISO/DIN değerlerinden, kendi derlememiz).

Üç yerde kullanılır:
  * tablolar: şablonların eksik ölçüleri standarttan tamamlanır (ör. yalnız "d=25" verilen rulman -> 6205 ölçüleri),
  * kartlar: adım adım tasarımda modele yalnız o parçayla ilgili kısa kurallar verilir (küçük model için az bağlam),
  * denetim: incremental.check bu kuralları sayıyla uygular (ör. rulman mille eş eksenli olmalı, iç çap = mil çapı).
Değerler genel tasarım içindir; kritik işlerde ilgili standardın güncel baskısına bakılmalıdır.
"""
from __future__ import annotations

import re

# ----------------------------------------------------------------------------- bağlantı elemanları
# metrik kaba diş: d -> hatve P
PITCH = {3: 0.5, 4: 0.7, 5: 0.8, 6: 1.0, 8: 1.25, 10: 1.5, 12: 1.75, 14: 2.0, 16: 2.0, 20: 2.5, 24: 3.0}
# ISO 273 geçiş deliği: d -> (ince, orta, kaba)
CLEARANCE = {3: (3.2, 3.4, 3.6), 4: (4.3, 4.5, 4.8), 5: (5.3, 5.5, 5.8), 6: (6.4, 6.6, 7.0), 8: (8.4, 9.0, 10.0),
             10: (10.5, 11.0, 12.0), 12: (13.0, 13.5, 14.5), 14: (15.0, 15.5, 16.5), 16: (17.0, 17.5, 18.5),
             20: (21.0, 22.0, 24.0), 24: (25.0, 26.0, 28.0)}
# ISO 7089 düz pul: d -> (iç çap, dış çap, kalınlık)
WASHER = {3: (3.2, 7, 0.5), 4: (4.3, 9, 0.8), 5: (5.3, 10, 1.0), 6: (6.4, 12, 1.6), 8: (8.4, 16, 1.6),
          10: (10.5, 20, 2.0), 12: (13.0, 24, 2.5), 16: (17.0, 30, 3.0), 20: (21.0, 37, 3.0), 24: (25.0, 44, 4.0)}
# ISO 4032 altıgen somun: d -> (yükseklik m, anahtar ağzı s); ISO 4017 cıvata başı yüksekliği k
NUT = {3: (2.4, 5.5), 4: (3.2, 7), 5: (4.7, 8), 6: (5.2, 10), 8: (6.8, 13), 10: (8.4, 16), 12: (10.8, 18),
       16: (14.8, 24), 20: (18.0, 30), 24: (21.5, 36)}
HEAD_K = {3: 2.0, 4: 2.8, 5: 3.5, 6: 4.0, 8: 5.3, 10: 6.4, 12: 7.5, 16: 10.0, 20: 12.5, 24: 15.0}
# vida boyları (ISO 4017 tercih edilen)
BOLT_LENGTHS = (6, 8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80, 90, 100, 110, 120, 130, 140, 150)
# kılavuz çekilen deliğe en az vidalanma boyu (d katı)
ENGAGEMENT = {"çelik": 1.0, "dökme demir": 1.25, "alüminyum": 2.0, "plastik": 2.5}


def near(table: dict, d: float):
    return table[min(table, key=lambda k: abs(k - float(d)))]


def clearance(d: float, fit: str = "orta") -> float:
    return near(CLEARANCE, d)[{"ince": 0, "orta": 1, "kaba": 2}.get(fit, 1)]


def bolt_length(clamp: float, d: float, nut: bool = True) -> float:
    """Sıkıştırılan kalınlık + pul + somun + 2 diş taşma -> bir üst standart boy."""
    need = clamp + (near(WASHER, d)[2] + near(NUT, d)[0] + 2 * near(PITCH, d) if nut else 1.0 * d)
    return next((L for L in BOLT_LENGTHS if L >= need), BOLT_LENGTHS[-1])


# ----------------------------------------------------------------------------- rulmanlar
# sabit bilyalı rulman: kod -> (d, D, B)
BEARINGS = {
    "6000": (10, 26, 8), "6001": (12, 28, 8), "6002": (15, 32, 9), "6003": (17, 35, 10), "6004": (20, 42, 12),
    "6005": (25, 47, 12), "6006": (30, 55, 13), "6007": (35, 62, 14), "6008": (40, 68, 15), "6010": (50, 80, 16),
    "6200": (10, 30, 9), "6201": (12, 32, 10), "6202": (15, 35, 11), "6203": (17, 40, 12), "6204": (20, 47, 14),
    "6205": (25, 52, 15), "6206": (30, 62, 16), "6207": (35, 72, 17), "6208": (40, 80, 18), "6209": (45, 85, 19),
    "6210": (50, 90, 20), "6212": (60, 110, 22),
}


def bearing_for(d: float, series: str = "62") -> tuple[str, tuple]:
    """Mil çapına en uygun rulman (önce istenen seri)."""
    cand = [(k, v) for k, v in BEARINGS.items() if k.startswith(series)] or list(BEARINGS.items())
    return min(cand, key=lambda kv: (abs(kv[1][0] - float(d)), kv[0]))


def shoulder(d: float, D: float) -> tuple[float, float]:
    """Yaklaşık omuz çapları: mil omzu en az, gövde omzu en çok (bilezik yüzeyine tam otursun)."""
    return round(d + 0.21 * (D - d), 1), round(D - 0.21 * (D - d), 1)


# ----------------------------------------------------------------------------- toleranslar (ISO 286, µm)
_RANGES = (3, 6, 10, 18, 30, 50, 80, 120)
IT = {6: (6, 8, 9, 11, 13, 16, 19, 22), 7: (10, 12, 15, 18, 21, 25, 30, 35)}
# mil temel sapmaları (üst sapma f, g, h; alt sapma k, p)
DEV = {"f": (-6, -10, -13, -16, -20, -25, -30, -36), "g": (-2, -4, -5, -6, -7, -9, -10, -12),
       "h": (0,) * 8, "k": (0, 1, 1, 1, 2, 2, 2, 3), "p": (6, 12, 15, 18, 22, 26, 32, 37)}


def fit_limits(size: float, code: str) -> tuple[float, float]:
    """'H7', 'g6', 'k6' ... için (alt, üst) sapma, mm. 120 mm'ye kadar."""
    i = next((j for j, top in enumerate(_RANGES) if size <= top), len(_RANGES) - 1)
    letter, grade = code[0], int(code[1:])
    it = IT.get(grade, IT[7])[i] / 1000
    if letter == "H":
        return 0.0, it
    dv = DEV.get(letter.lower(), DEV["h"])[i] / 1000
    if letter.lower() in ("f", "g", "h"):
        return round(dv - it, 4), round(dv, 4)
    return round(dv, 4), round(dv + it, 4)


# ----------------------------------------------------------------------------- sac
BEND_R = {"çelik": 1.0, "s235": 1.0, "dc01": 1.0, "paslanmaz": 1.5, "304": 1.5, "alüminyum": 1.5, "5754": 1.5}


def sheet_rules(t: float, material: str = "çelik") -> dict:
    m = material.lower()
    r = next((v for k, v in BEND_R.items() if k in m), 1.0) * t
    return {"min_ic_radyus": round(r, 2), "k_faktoru": 0.33 if r < t else (0.4 if r <= 3 * t else 0.5),
            "min_flans": round(max(4 * t, 2.5 * t + r), 1), "delik_bukum_mesafe": round(2 * t + r, 1),
            "min_delik": round(t, 1), "delik_kenar_mesafe": round(1.5 * t, 1)}


# ----------------------------------------------------------------------------- kaynak
def fillet_throat(t_min: float) -> tuple[float, float]:
    """Köşe kaynağı a ölçüsü aralığı: en az 3 mm, en çok 0,7 x ince parça kalınlığı."""
    return 3.0, round(max(3.0, 0.7 * t_min), 1)


# ----------------------------------------------------------------------------- kartlar (modele verilen kısa kurallar)
CARDS = {
    "rulman": ("rulman|bearing|yatak|mil|shaft",
               "Rulman: iç çapı mil çapına EŞİT, ekseni mil ekseniyle AYNI doğruda; mil rulmanın içinden geçer. "
               "Rulman gövdeye (yatak/pillow_block) oturur; gövdenin delik ekseni de aynı doğruda. "
               "Standart: d=20 -> 6204 (47x14), d=25 -> 6205 (52x15), d=30 -> 6206 (62x16). "
               "Geçme: dönen mil k6/j6, gövde H7. Mil omzu çapı en az d+0,21(D-d)."),
    "civata": ("cıvata|civata|bolt|somun|nut|pul|washer|vida|screw",
               "Cıvata: deliğin ekseninde, başı/pulu parça yüzeyine değer. Geçiş deliği (ISO 273 orta): "
               "M6=6,6 M8=9 M10=11 M12=13,5 M16=17,5. Pul (ISO 7089) M8 16x1,6, M10 20x2, M12 24x2,5. "
               "Boy = sıkışan kalınlık + pul + somun + 2 diş, standart boya yuvarla. "
               "Kılavuzlu delikte vidalanma: çelik 1d, dökme 1,25d, alüminyum 2d. Kenar mesafesi en az 1,5 x delik."),
    "profil": ("profil|kiriş|kiris|ayak|dikme|şase|sase|çerçeve|cerceve|beam|leg|frame|rect_tube",
               "Taşıyıcılar dolu blok değil kutu profil: açıklık <=600 mm 30x30x2, <=1000 40x40x3, <=1500 50x50x3, "
               "<=2000 60x60x4, <=2500 80x80x4. Ayaklar tablanın altında, köşelerde; 1600 mm üstü boyda orta ayak. "
               "Tabla altındaki kayıtlar arası en çok 600 mm. Yerden 150 mm'de alt kuşak."),
    "sac": ("sac|sheet|kapak|panel|muhafaza|bükül|bukul|levha",
            "Sac: iç büküm radyusu çelikte >= t, paslanmaz/alüminyumda >= 1,5t. Flanş boyu >= 4t. "
            "Delik ile büküm arası >= 2t + r, delik çapı >= t, delik-kenar >= 1,5t. K faktörü ~0,4."),
    "kaynak": ("kaynak|weld",
               "Köşe kaynağı a ölçüsü: en az 3 mm, en çok 0,7 x ince parça kalınlığı. Kaynaklı birleşimde parçalar "
               "yüzey yüzeye değer, boşluk bırakılmaz."),
    "tolerans": ("tolerans|geçme|gecme|fit|yuva|bore",
                 "Geçmeler: kayar H7/g6, konumlama H7/h6, sıkı (pres) H7/p6, rulman iç bilezik k6, dış bilezik H7. "
                 "Ø25 H7 = +0/+0,021; g6 = -0,007/-0,020; k6 = +0,002/+0,015."),
}


# Temel mekanizmalar: ne neye nasıl bağlanır. Aşamalı montajın araştırma ajanı bu listeden ve internetten seçer.
MECHANISMS = {
    "motor": ("motor|fan|pervane|pompa|tahrik|servo|step",
              "Motor: ön yüzü (mil çıkan yüz) braket ya da plakaya vidalanır, mil plakadaki delikten geçip öne çıkar. "
              "Yatay eksenli işte motor gövdesi yatay durur."),
    "pervane": ("pervane|fan|kanat|çark|cark|impeller|tekerlek|teker|volan|kasnak|dişli|disli",
                "Dönen parça (pervane, dişli, kasnak, tekerlek): ortasında göbek vardır, göbek deliği milin UCUNA geçer. "
                "Göbek boyu en az mil çapının 1,5 katı, göbek çapı en az 2 katı. Çevresinde dönme boşluğu kalır."),
    "mil": ("mil|şaft|saft|aks|rulman|yatak|krank",
            "Uzun mil iki yerden yataklanır: iki yan duvarda rulman ya da burç, mil ikisinin de içinden geçer."),
    "braket": ("braket|ayak|taban|gövde|govde|şase|sase|destek|stand|tutucu|fan",
               "Taban en altta yere oturur. Dikey braketin tabana basan yatay bir ayağı/flanşı olur ve 2-4 vidayla tabana vidalanır."),
    "vida": ("vida|cıvata|civata|kapak|plaka|sök|sok|kutu",
             "Sökülebilir düz yüzeyler: ince parçada geçiş deliği, kalın parçada kılavuz delik, 2-4 vida. "
             "Vida kenardan en az 1,5 çap içeride. Kapak gövdenin üst ağzına oturur, köşelerden vidalanır."),
    "kaynak": ("kaynak|şase|sase|profil|çerçeve|cerceve|masa|raf", "Profil/sac çerçeve: uç uca ya da yüz yüze kaynak (oturma)."),
    "mentese": ("menteşe|mentese|kapı|kapi|katlan|mafsal|kol|pim|eklem",
                "Mafsal: iki parçanın kulaklarından ortak bir pim geçer; pim bir parçaya sıkı, ötekine boşluklu."),
    "kizak": ("kızak|kizak|ray|lineer|kayar|çekmece|cekmece|vidalı mil|eksen",
              "Doğrusal hareket: iki paralel ray/mil, üstünde kayan araba; hareketi aradaki vidalı mil ya da kayış verir."),
    "kayis": ("kayış|kayis|kasnak|zincir|konvey", "Kayış/zincir: iki kasnak aynı düzlemde, eksenleri paralel; biri motor milinde."),
    "gecme": ("boru|tüp|tup|direk|sap|çubuk|cubuk|soket", "Çubuk/boru: taşıyan parçadaki sokete en az 1 çap derinlikte girer."),
}


def mechanisms_for(*texts: str, limit: int = 5) -> str:
    """Ürün tarifine uyan temel bağlantı bilgileri (küçük modelin bağlamına sığacak kadar)."""
    t = " ".join(str(x or "") for x in texts).lower()
    puan = sorted(((len(set(re.findall(pat, t))), -i, txt) for i, (pat, txt) in enumerate(MECHANISMS.values())), reverse=True)
    sec = [txt for n, _i, txt in puan if n][:limit]
    return "\n".join(f"- {x}" for x in sec or [MECHANISMS["braket"][1], MECHANISMS["vida"][1]])


def cards_for(*texts: str, limit: int = 3) -> str:
    """Parçanın adı/açıklaması/şablon türüne göre en çok `limit` kart (küçük model için kısa bağlam)."""
    t = " ".join(str(x or "") for x in texts).lower()
    hits = [txt for _k, (pat, txt) in CARDS.items() if re.search(pat, t)]
    return "\n".join(f"- {h}" for h in hits[:limit])


# ----------------------------------------------------------------------------- şablon tamamlama
def complete(tpl: dict | None) -> dict | None:
    """Eksik ölçüleri standarttan tamamlar (modelin uydurduğu ölçüler yerine)."""
    if not isinstance(tpl, dict):
        return tpl
    t = dict(tpl)
    k = str(t.get("kind", "")).lower()

    def num(key):
        try:
            return float(t[key])
        except (KeyError, TypeError, ValueError):
            return None
    if k == "bearing":
        d = num("d")
        if d:
            code, (bd, D, B) = bearing_for(d)
            if abs(bd - d) < 0.5 and (num("D") is None or num("B") is None or abs(num("D") - D) > 0.5):
                t.update({"d": bd, "D": D, "B": B, "code": code})
    elif k == "pillow_block":
        d = num("d")
        if d:
            code, (bd, D, B) = bearing_for(d)
            t.setdefault("D", D)
            t.setdefault("B", B)
            t.setdefault("bearing", code)
    elif k == "washer" and num("d"):
        i, o, h = near(WASHER, num("d"))
        t.setdefault("od", o)
        t.setdefault("thickness", h)
    return t


def pillow_dims(t: dict) -> dict:
    """Ayaklı yatak gövdesi ölçüleri (kendi tasarımımız): mil ekseni yerel X, eksen yüksekliği H, taban Z=0."""
    d = float(t.get("d") or 25)
    _code, (_bd, D, B) = bearing_for(d)
    D, B = float(t.get("D") or D), float(t.get("B") or B)
    H = float(t.get("H") or round(D * 0.7 + 4))           # eksen yüksekliği
    wall = max(6.0, round(0.18 * D))
    bolt = float(t.get("bolt") or (8 if d <= 25 else (10 if d <= 40 else 12)))
    hole = clearance(bolt)
    pitch = round(D + 2 * wall + 2 * hole + 6, 1)          # cıvata ekseni gövdeden pul sığacak kadar uzakta
    L = float(t.get("L") or round(pitch + 3 * hole))       # taban boyu (Y): delik-kenar >= 1,5 x delik
    W = float(t.get("W") or max(B + 8, round(D * 0.6), round(2 * near(WASHER, bolt)[1] * 0.75)))  # eksen yönü
    base = float(t.get("base") or max(10, round(H * 0.35)))
    return {"d": d, "D": D, "B": B, "H": H, "wall": wall, "L": L, "W": W, "base": base, "bolt": bolt,
            "hole": hole, "pitch": pitch}


def to_markdown() -> str:
    """Bilgi kartlarını okunur bir belge olarak verir (docs/muhendislik_kurallari.md bundan üretilir)."""
    L = ["# Mühendislik kuralları", "",
         "Büyük montaj tasarımcısının kullandığı standart ölçüler ve kurallar. Kaynak: `colony_builder/knowledge.py`.",
         "Değerler genel tasarım içindir; kritik işlerde ilgili standardın güncel baskısına bakın.", "",
         "## Kısa kurallar (modele verilen kartlar)", ""]
    L += [f"- **{k}**: {txt}" for k, (_p, txt) in CARDS.items()]
    L += ["", "## Metrik cıvata (ISO 273 geçiş deliği, ISO 7089 pul, ISO 4032 somun, ISO 4017 baş)", "",
          "| d | hatve | delik ince/orta/kaba | pul iç/dış/kalınlık | somun m / s | baş k |", "|---|---|---|---|---|---|"]
    for d in sorted(CLEARANCE):
        w, n = WASHER.get(d), NUT.get(d)
        L.append(f"| M{d} | {PITCH[d]} | {' / '.join(f'{v:g}' for v in CLEARANCE[d])} | "
                 f"{' / '.join(f'{v:g}' for v in w) if w else '-'} | {f'{n[0]:g} / {n[1]:g}' if n else '-'} | "
                 f"{HEAD_K.get(d, '-')} |")
    L += ["", "Vidalanma boyu (kılavuzlu delik): " + ", ".join(f"{k} {v:g}d" for k, v in ENGAGEMENT.items()) + ".",
          "", "## Sabit bilyalı rulmanlar", "", "| kod | d | D | B | mil omzu ≥ | gövde omzu ≤ |", "|---|---|---|---|---|---|"]
    for k, (d, D, B) in BEARINGS.items():
        a, b = shoulder(d, D)
        L.append(f"| {k} | {d} | {D} | {B} | {a:g} | {b:g} |")
    L += ["", "## Geçmeler (ISO 286, mm)", "", "| ölçü | H7 | g6 | h6 | k6 | p6 |", "|---|---|---|---|---|---|"]
    for size in (10, 20, 25, 30, 40, 50, 60, 80, 100):
        L.append(f"| Ø{size} | " + " | ".join("{:+.3f} / {:+.3f}".format(*fit_limits(size, c))
                                             for c in ("H7", "g6", "h6", "k6", "p6")) + " |")
    L += ["", "## Sac (t = kalınlık)", "", "| t | malzeme | iç radyus | K | min flanş | delik-büküm | delik-kenar |",
          "|---|---|---|---|---|---|---|"]
    for t in (1, 1.5, 2, 3, 4):
        for m in ("çelik", "paslanmaz"):
            r = sheet_rules(t, m)
            L.append(f"| {t:g} | {m} | {r['min_ic_radyus']:g} | {r['k_faktoru']} | {r['min_flans']:g} | "
                     f"{r['delik_bukum_mesafe']:g} | {r['delik_kenar_mesafe']:g} |")
    L += ["", "## Kaynak", "", "Köşe kaynağı a ölçüsü: en az 3 mm, en çok 0,7 × ince parça kalınlığı "
          "(ör. 5 mm sacda a = 3–3,5 mm).", ""]
    return "\n".join(L)

"""Standart parça ölçü tabloları (sadeleştirilmiş geometri, diş modellenmez).

Kaynak standartlar: ISO 4017 (altı köşe başlı cıvata), ISO 4032 (altı köşe somun), ISO 7089 (düz pul),
ISO 15 / DIN 625 (60xx / 62xx sabit bilyalı rulman), EN 1092-1 PN16 Tip 01 (düz kaynak flanşı; kalınlık yaklaşık).
`resolve()` saf Python'dur (SolidWorks gerekmez) ve birim testlerinde doğrulanır.
"""
from __future__ import annotations

import re

# M: (s anahtar ağzı, k baş yüksekliği, m somun yüksekliği, pul d1, pul d2, pul h)
METRIC = {
    3: (5.5, 2.0, 2.4, 3.2, 7, 0.5), 4: (7, 2.8, 3.2, 4.3, 9, 0.8), 5: (8, 3.5, 4.7, 5.3, 10, 1.0),
    6: (10, 4.0, 5.2, 6.4, 12, 1.6), 8: (13, 5.3, 6.8, 8.4, 16, 1.6), 10: (16, 6.4, 8.4, 10.5, 20, 2.0),
    12: (18, 7.5, 10.8, 13, 24, 2.5), 14: (21, 8.8, 12.8, 15, 28, 2.5), 16: (24, 10.0, 14.8, 17, 30, 3.0),
    20: (30, 12.5, 18.0, 21, 37, 3.0), 24: (36, 15.0, 21.5, 25, 44, 4.0),
}
# rulman: (d, D, B)
BEARINGS = {
    "6000": (10, 26, 8), "6001": (12, 28, 8), "6002": (15, 32, 9), "6003": (17, 35, 10), "6004": (20, 42, 12),
    "6005": (25, 47, 12), "6006": (30, 55, 13), "6007": (35, 62, 14), "6008": (40, 68, 15), "6009": (45, 75, 16),
    "6010": (50, 80, 16),
    "6200": (10, 30, 9), "6201": (12, 32, 10), "6202": (15, 35, 11), "6203": (17, 40, 12), "6204": (20, 47, 14),
    "6205": (25, 52, 15), "6206": (30, 62, 16), "6207": (35, 72, 17), "6208": (40, 80, 18), "6209": (45, 85, 19),
    "6210": (50, 90, 20),
}
# flanş DN: (D dış çap, K delik çemberi, n delik, d2 delik çapı, b kalınlık ~, iç çap B1)
FLANGES_PN16 = {
    15: (95, 65, 4, 14, 14, 22.0), 20: (105, 75, 4, 14, 14, 27.6), 25: (115, 85, 4, 14, 14, 34.4),
    32: (140, 100, 4, 18, 16, 43.1), 40: (150, 110, 4, 18, 16, 49.0), 50: (165, 125, 4, 18, 16, 61.1),
    65: (185, 145, 8, 18, 16, 77.1), 80: (200, 160, 8, 18, 18, 90.3), 100: (220, 180, 8, 18, 18, 115.9),
}

TYPES = {
    "bolt": "cıvata", "nut": "somun", "washer": "pul", "bearing": "rulman", "flange": "flanş",
}
ALIASES = {"civata": "bolt", "cıvata": "bolt", "vida": "bolt", "somun": "nut", "pul": "washer",
           "rulman": "bearing", "flans": "flange", "flanş": "flange"}

# Global değişken adları (SolidWorks Denklemler penceresinde görünür)
VARS = {
    "bolt": ["Cap_d", "AnahtarAgzi_s", "BasYukseklik_k", "Boy_L"],
    "nut": ["Cap_d", "AnahtarAgzi_s", "Yukseklik_m"],
    "washer": ["IcCap_d1", "DisCap_d2", "Kalinlik_h"],
    "bearing": ["IcCap_d", "DisCap_D", "Genislik_B"],
    "flange": ["DisCap_D", "IcCap_B1", "Kalinlik_b", "DelikCap_d2", "DelikCember_K", "DelikSayisi_n"],
}


def _metric(size: str) -> int:
    m = re.search(r"m?\s*(\d+)", str(size).lower())
    if not m or int(m.group(1)) not in METRIC:
        raise ValueError(f"Desteklenen metrik ölçüler: {', '.join('M%d' % k for k in METRIC)}")
    return int(m.group(1))


def _length(size: str) -> float | None:
    m = re.search(r"[x×*]\s*(\d+(?:[.,]\d+)?)", str(size).lower())
    return float(m.group(1).replace(",", ".")) if m else None


def resolve(part_type: str, size: str = "", length_mm: float = 0, params: dict | None = None) -> dict:
    """Parça tipi + standart ölçü ('M8x40', '6204', 'DN50') -> global değişken değerleri (mm).

    `params` ile herhangi bir değer elle ezilebilir (ör. {"Boy_L": 55}); size boşsa tüm değerler params'tan gelir.
    """
    t = ALIASES.get(str(part_type).strip().lower(), str(part_type).strip().lower())
    if t not in TYPES:
        raise ValueError(f"part_type: {', '.join(TYPES)}")
    params = dict(params or {})
    v: dict[str, float] = {}
    if size or not params:
        if t in ("bolt", "nut", "washer"):
            d = _metric(size or "M8")
            s, k, mh, d1, d2, h = METRIC[d]
            if t == "bolt":
                L = float(length_mm or _length(size) or 4 * d)
                v = {"Cap_d": d, "AnahtarAgzi_s": s, "BasYukseklik_k": k, "Boy_L": L}
            elif t == "nut":
                v = {"Cap_d": d, "AnahtarAgzi_s": s, "Yukseklik_m": mh}
            else:
                v = {"IcCap_d1": d1, "DisCap_d2": d2, "Kalinlik_h": h}
        elif t == "bearing":
            key = re.sub(r"\D", "", str(size or "6204"))[:4]
            if key not in BEARINGS:
                raise ValueError(f"Desteklenen rulmanlar: {', '.join(BEARINGS)}")
            d, D, B = BEARINGS[key]
            v = {"IcCap_d": d, "DisCap_D": D, "Genislik_B": B}
        else:
            dn = int(re.sub(r"\D", "", str(size or "50")) or 0)
            if dn not in FLANGES_PN16:
                raise ValueError(f"Desteklenen flanşlar (PN16): {', '.join('DN%d' % k for k in FLANGES_PN16)}")
            D, K, n, d2, b, B1 = FLANGES_PN16[dn]
            v = {"DisCap_D": D, "IcCap_B1": B1, "Kalinlik_b": b, "DelikCap_d2": d2, "DelikCember_K": K,
                 "DelikSayisi_n": n}
    for k, val in params.items():
        if k not in VARS[t]:
            raise ValueError(f"{t} için parametreler: {', '.join(VARS[t])}")
        v[k] = float(val)
    missing = [k for k in VARS[t] if k not in v]
    if missing:
        raise ValueError(f"Eksik parametre: {', '.join(missing)}")
    _validate(t, v)
    return {"type": t, "name": TYPES[t], "size": str(size), "values": {k: v[k] for k in VARS[t]}}


def _validate(t: str, v: dict) -> None:
    if any(x <= 0 for x in v.values()):
        raise ValueError("Tüm ölçüler pozitif olmalı")
    pairs = {"bolt": ("Cap_d", "AnahtarAgzi_s"), "nut": ("Cap_d", "AnahtarAgzi_s"), "washer": ("IcCap_d1", "DisCap_d2"),
             "bearing": ("IcCap_d", "DisCap_D"), "flange": ("IcCap_B1", "DisCap_D")}[t]
    if v[pairs[0]] >= v[pairs[1]]:
        raise ValueError(f"{pairs[0]} < {pairs[1]} olmalı")
    if t == "flange":
        if not (v["IcCap_B1"] + v["DelikCap_d2"] < v["DelikCember_K"] < v["DisCap_D"] - v["DelikCap_d2"]):
            raise ValueError("Delik çemberi (K) iç çap ile dış çap arasında kalmalı")
        if int(v["DelikSayisi_n"]) != v["DelikSayisi_n"] or v["DelikSayisi_n"] < 2:
            raise ValueError("DelikSayisi_n tam sayı ve >= 2 olmalı")

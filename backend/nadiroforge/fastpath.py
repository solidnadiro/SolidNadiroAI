"""Basit modelleme isteklerini dil modeli olmadan, doğrudan araç planına çevirir (saniyeler içinde).

Yalnızca isteğin TAMAMI tanınırsa plan döner; tanınmayan bir sözcük kalırsa None döner ve istek dil modeline gider.
Örnek: "100x60x20 blok, ortasında 16 mm delik, köşelere 3 mm radyus"
"""
from __future__ import annotations

import re

from .tool_router import normalize

N = r"(\d+(?:[.,]\d+)?)"
FILLER = {
    "ve", "ile", "bir", "mm", "olan", "olsun", "yap", "yapar", "misin", "lutfen", "olustur", "ciz", "modelle", "ekle",
    "ac", "de", "da", "bu", "su", "icin", "seklinde", "boyutunda", "boyutlarinda", "ebatinda", "olcusunde", "bana",
    "tane", "adet", "yeni", "parca", "uzerine", "uzerinde", "ustune", "ustunde", "ust", "yuzune", "yuzeyine", "ortasina",
    "ortasinda", "ortada", "merkezine", "merkezinde", "merkeze", "tam", "boydan", "boya", "gecen", "gecmeli", "tum",
    "butun", "olarak", "cap", "capli", "capinda", "ver", "at", "kir", "x",
}
BODY_WORDS = r"(blok|kutu|plaka|levha|prizma|dikdortgen|kup)"


def _num(s: str) -> float:
    return float(s.replace(",", "."))


def parse(request: str) -> list[tuple[str, dict]] | None:
    t = normalize(request)
    t = t.replace("ø", " cap ").replace("×", "x").replace("*", "x")
    plan: list[tuple[str, dict]] = []
    spans: list[tuple[int, int]] = []

    def take(m):
        spans.append(m.span())

    m = re.search(rf"{N}\s*x\s*{N}\s*x\s*{N}\s*(mm)?\s*(ebatinda |boyutunda |olcusunde )?{BODY_WORDS}", t)
    if m:
        a, b, c = (_num(m.group(i)) for i in (1, 2, 3))
        plan.append(("create_box", {"width_mm": a, "depth_mm": b, "height_mm": c}))
        take(m)
    else:
        m = (re.search(rf"(cap\s*{N}|{N}\s*(mm)?\s*cap(inda|li)?)\s*(x|,)?\s*(boy|uzunluk|yukseklik)?\s*{N}\s*(mm)?\s*"
                       r"(boyunda|uzunlugunda|yuksekliginde)?\s*(silindir|mil|disk|cubuk)", t))
        if not m:
            return parse_edit(t)
        d = _num(m.group(2) or m.group(3))
        h = _num(m.group(8))
        plan.append(("create_cylinder", {"diameter_mm": d, "height_mm": h}))
        take(m)
    for m in re.finditer(rf"(cap\s*{N}|{N}\s*(mm)?\s*(capinda|capli)?)\s*(mm)?\s*(lik|luk)?\s*delik"
                         rf"(\s*{N}\s*(mm)?\s*derinli(k|ginde))?", t):
        d = _num(m.group(2) or m.group(3))
        args = {"diameter_mm": d, "face": "top"}
        if m.group(9):
            args["depth_mm"] = _num(m.group(9))
        plan.append(("add_hole", args))
        take(m)
    for m in re.finditer(rf"(kose(lere|leri|ler)?|dikey kenar(lara|lari)?|kenar(lara|lari)?|tum kenar(lara|lari)?)?\s*"
                         rf"{N}\s*(mm)?\s*(r\b|radyus|yaricap|fillet|yuvarlat\w*)", t):
        sel = "vertical" if (m.group(1) or "").startswith(("kose", "dikey")) else "all_linear"
        plan.append(("add_fillet", {"radius_mm": _num(m.group(6)), "edge_selection": sel}))
        take(m)
    for m in re.finditer(rf"(kose(lere|leri|ler)?|dikey kenar(lara|lari)?|kenar(lara|lari)?|tum kenar(lara|lari)?)?\s*"
                         rf"{N}\s*(mm)?\s*(lik |luk )?pah", t):
        sel = "vertical" if (m.group(1) or "").startswith(("kose", "dikey")) else "all_linear"
        plan.append(("add_chamfer", {"distance_mm": _num(m.group(6)), "edge_selection": sel}))
        take(m)
    rest = list(t)
    for a, b in spans:
        rest[a:b] = " " * (b - a)
    words = re.findall(r"[a-z0-9]+", "".join(rest))
    if any(w not in FILLER for w in words):
        return None
    # radyus deliklerden sonra, pah en son
    order = {"create_box": 0, "create_cylinder": 0, "add_hole": 1, "add_fillet": 2, "add_chamfer": 3}
    return sorted(plan, key=lambda p: order[p[0]])


EDIT_WORDS = {
    "DelikCap": r"deli(k|gi|gin)( capi(ni)?)?",
    "Genislik": r"genisli(k|gi|gini)|\ben(i|ini)?\b",
    "Derinlik": r"derinli(k|gi|gini)",
    "Yukseklik": r"yuksekli(k|gi|gini)|kalinli(k|gi|gini)",
    "Cap": r"\bcap(i|ini)?\b",
    "Radyus": r"radyus(u|unu)?|fillet(i)?|yaricap(i|ini)?",
    "Pah": r"pah(i|ini)?",
}


def parse_edit(t: str) -> list[tuple[str, dict]] | None:
    """'deliği 20 yap', 'yüksekliği 30 mm olsun' -> set_dimension (son yapılan parçadaki adlı ölçü)."""
    m = re.fullmatch(rf"\s*(\w+(?: capi(?:ni)?)?)\s*(?:da|de)?\s*{N}\s*(?:mm)?\s*(yap|olsun|olarak ayarla|ayarla|degistir|"
                     r"olacak sekilde degistir)?\s*[.!]?\s*", t)
    if not m:
        return None
    for name, pat in EDIT_WORDS.items():
        if re.fullmatch(pat, m.group(1)):
            if name == "Cap" and "deli" in m.group(1):
                name = "DelikCap"
            return [("set_dimension", {"name": name, "value_mm": _num(m.group(2))})]
    return None

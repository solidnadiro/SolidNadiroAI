"""Ölçülere anlamlı global değişken adı önerir (yerel dil modeliyle; kullanıcı onaylamadan modele yazılmaz)."""
from __future__ import annotations

import json
import re

_TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")

PROMPT = """Bir SOLIDWORKS parçasının ölçüleri aşağıda (ad, ait olduğu unsur, değer mm ya da derece).
Unsur sırası: {features}

Her ölçü için mühendisin anlayacağı KISA Türkçe global değişken adı öner (ör. Boy, En, Yukseklik, Et_Kalinligi,
Radyus_Ic, Delik_Cap, Flans_Boyu). Kurallar:
- Yalnız harf, rakam ve alt çizgi; Türkçe karakter yok; rakamla başlamaz; en fazla 24 karakter.
- Aynı kalması gereken ölçüler (ör. simetrik iki flanş) aynı adı paylaşabilir; değeri farklı ölçüler aynı adı ALAMAZ.
- Anlamını çıkaramadığın ölçüyü listeye koyma.
SADECE JSON döndür: {{"D1@Çizim1": "Boy", ...}}

Ölçüler:
{dims}"""


def clean_name(name: str) -> str:
    """Değişken adını SOLIDWORKS denklemine uygun hâle getirir (boşsa '')."""
    s = re.sub(r"[^0-9A-Za-z_]", "_", str(name).strip().translate(_TR))
    s = re.sub(r"_+", "_", s).strip("_")[:24]
    if s and s[0].isdigit():
        s = "P_" + s
    return s


def sanitize(raw: dict, dims: list[dict], taken: set[str] | None = None) -> dict[str, str]:
    """Model önerisini doğrular: bilinmeyen ölçüyü at, adı temizle, farklı değerli ölçülere aynı ad verilmişse ayır."""
    by_name = {d["name"].lower(): d for d in dims}
    taken = {t.lower() for t in (taken or set())}
    used: dict[str, float] = {}  # ad -> değer
    out: dict[str, str] = {}
    for dim, name in (raw or {}).items():
        d = by_name.get(str(dim).lower())
        var = clean_name(name)
        if d is None or not var:
            continue
        val = round(float(d.get("value", 0)), 6)
        base, i = var, 2
        while var.lower() in taken or (var in used and abs(used[var] - val) > 1e-6):
            var = f"{base}_{i}"
            i += 1
        used[var] = val
        out[d["name"]] = var
    return out


def suggest(dims: list[dict], features: list[str], taken: set[str] | None = None) -> dict[str, str]:
    from . import lmstudio
    from .param_drawing import extract_json
    lines = "\n".join(f'{d["name"]} | {d.get("feature", "")} | {d.get("value")}' for d in dims[:120])
    msg = PROMPT.format(features=", ".join(features[:60]) or "-", dims=lines)
    r = lmstudio.chat("coder", [{"role": "user", "content": msg}], tier="fast", temperature=0.1, max_tokens=1500)
    raw = extract_json(r.choices[0].message.content or "") or {}
    return sanitize(raw if isinstance(raw, dict) else {}, dims, taken)


if __name__ == "__main__":  # elle deneme
    print(json.dumps(sanitize({"D1@Çizim1": "Boy uzunluğu", "D2@Çizim1": "Boy"},
                              [{"name": "D1@Çizim1", "value": 500}, {"name": "D2@Çizim1", "value": 210}]),
                     ensure_ascii=False))

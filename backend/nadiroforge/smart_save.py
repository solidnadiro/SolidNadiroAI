"""Gelişmiş kaydet: kaydederken parçanın sac / profil / kütle bilgisini özel özelliklere yazar,
istenirse aynı adlı teknik resmi de yeniden oluşturup kaydeder ve bir makro çalıştırır.

Ayarlar data/smart_save.json'da. Bu dosyada yalnız ayar ve özellik hesabı var (birim testli);
COM tarafı sw_xbatch.t_smart_save_file.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

DEFAULTS: dict = {
    "rebuild": True,
    "sheet": {"on": True, "thickness": "SacKalinlik", "length": "AcinimBoy", "width": "AcinimEn",
              "bends": "BukumSayisi", "size": "AcinimOlcu"},
    "profile": {"on": True, "profile": "Profil", "length": "ProfilBoy", "count": "ProfilAdet"},
    "mass": {"on": True, "name": "Agirlik", "unit": "kg", "digits": 2},
    "where": "config",          # config: etkin yapılandırmaya, file: dosyaya
    "drawing": True,            # aynı adlı teknik resmi de yeniden oluştur ve kaydet
    "macro": "",                # kayıttan sonra çalışacak .swp (isteğe bağlı)
    "auto": False,              # SolidWorks'te her kayıttan sonra otomatik uygula (eklenti)
}


def _file() -> Path:
    from . import paths
    return Path(paths.data("smart_save.json"))


def _merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in (over or {}).items():
        if k in base and isinstance(base[k], dict) and isinstance(v, dict):
            out[k] = {**base[k], **{kk: vv for kk, vv in v.items() if kk in base[k]}}
        elif k in base:
            out[k] = v
    return out


def load(path: Path | None = None) -> dict:
    p = path or _file()
    try:
        return _merge(DEFAULTS, json.loads(p.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return json.loads(json.dumps(DEFAULTS))


def save(cfg: dict, path: Path | None = None) -> dict:
    p = path or _file()
    s = _merge(DEFAULTS, cfg)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    return s


def _n(v) -> str:
    if v is None:
        return ""
    return f"{float(v):.2f}".rstrip("0").rstrip(".")


def compute(facts: dict, cfg: dict) -> dict[str, str]:
    """facts: sheet [{thickness, length, width, bends}], profiles [{profile, length, qty}], mass_kg.
    Dönüş: özellik adı -> değer. Ad boşsa o bilgi yazılmaz."""
    out: dict[str, str] = {}
    sh = cfg.get("sheet") or {}
    items = facts.get("sheet") or []
    if sh.get("on") and items:
        it = max(items, key=lambda x: (x.get("length") or 0) * (x.get("width") or 0))  # en büyük gövde
        L, W = it.get("length"), it.get("width")
        if L is not None and W is not None and W > L:
            L, W = W, L
        vals = {"thickness": _n(it.get("thickness")), "length": _n(L), "width": _n(W),
                "bends": str(int(it["bends"])) if it.get("bends") is not None else "",
                "size": f"{_n(L)} x {_n(W)}" if L is not None and W is not None else ""}
        for k, v in vals.items():
            if sh.get(k) and v:
                out[sh[k]] = v
    pr = cfg.get("profile") or {}
    profs = facts.get("profiles") or []
    if pr.get("on") and profs and not items:
        main = max(profs, key=lambda x: x.get("length") or 0)
        names = sorted({p.get("profile") or "" for p in profs if p.get("profile")})
        if pr.get("profile") and names:
            out[pr["profile"]] = ", ".join(names)
        if pr.get("length") and main.get("length"):
            out[pr["length"]] = _n(main["length"]) if len(profs) == 1 else _n(sum((p.get("length") or 0) * (p.get("qty") or 1) for p in profs))
        if pr.get("count"):
            out[pr["count"]] = str(sum(int(p.get("qty") or 1) for p in profs))
    ms = cfg.get("mass") or {}
    if ms.get("on") and ms.get("name") and facts.get("mass_kg") is not None:
        kg = float(facts["mass_kg"])
        v = kg * 1000 if ms.get("unit") == "g" else kg
        out[ms["name"]] = f"{v:.{int(ms.get('digits', 2))}f}"
    return out


def drawing_for(model: str) -> str:
    p = os.path.splitext(model)[0] + ".SLDDRW"
    return p if os.path.exists(p) else ""

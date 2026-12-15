"""Araç kaydı: arayüzdeki her kart ile ajanın çağırdığı araç AYNI fonksiyondur.

İki yol:
- `card(...)`: zaten var olan bir aracı (ör. `export_files`) hazır değerlerle kart olarak gösterir.
- `@card_tool(...)`: yeni bir Python aracı yazar; hem `TOOL_SPECS`'e (ajan) hem kataloğa (arayüz) girer.

Arayüz kataloğu `catalog()` ile alır; parametre formu aracın JSON şemasından üretilir.
"""
from __future__ import annotations

from typing import Any, Callable

CATEGORIES = [
    ("sheet", "Sac ve profil"),
    ("drawing", "Teknik resim"),
    ("bom", "Malzeme listesi ve montaj"),
    ("data", "Özellikler ve toplu işler"),
    ("model", "Model"),
]

CARDS: dict[str, dict] = {}
_NEW_TOOLS: list[tuple[str, Callable, dict]] = []


def card(cid: str, *, tool: str, category: str, title: str, desc: str, defaults: dict | None = None,
         fields: list[str] | None = None, long: bool = False, keywords: str = "", window: str = "") -> None:
    """Var olan bir aracı kart olarak kaydeder. fields: formda gösterilecek parametreler (None = hepsi).
    window: kart tıklanınca adım adım araç penceresi açılır (ui/tool.html?t=<window>), form gösterilmez."""
    CARDS[cid] = {"id": cid, "tool": tool, "category": category, "title": title, "desc": desc,
                  "defaults": defaults or {}, "fields": fields, "long": long, "keywords": keywords, "window": window}


def card_tool(name: str, *, category: str, title: str, desc: str, parameters: dict,
               long: bool = False, card_desc: str | None = None, keywords: str = ""):
    """Yeni araç: fonksiyon `fn(bridge, **args) -> dict`. Ajan `name` ile, arayüz kartla çağırır."""
    def deco(fn: Callable) -> Callable:
        spec = {"name": name, "description": desc, "parameters": parameters}
        _NEW_TOOLS.append((name, fn, spec))
        card(name, tool=name, category=category, title=title, desc=card_desc or desc.split(".")[0],
             long=long, keywords=keywords)
        return fn
    return deco


def install(bridge_cls, specs: list) -> None:
    """Yeni araçları SwBridge'e `t_<ad>` olarak ve şemalarını TOOL_SPECS'e ekler."""
    names = {s["name"] for s in specs}
    for name, fn, spec in _NEW_TOOLS:
        setattr(bridge_cls, f"t_{name}", fn)
        if name not in names:
            specs.append(spec)


def catalog(specs: list) -> dict[str, Any]:
    """Arayüz için: kategoriler + kartlar (her kartın parametre şeması aracın şemasından)."""
    by_name = {s["name"]: s for s in specs}
    cards = []
    for c in CARDS.values():
        spec = by_name.get(c["tool"])
        if spec is None:
            if not c["window"]:
                continue
            spec = {"parameters": {}}  # yalnız pencerede çalışan araç
        props = dict((spec.get("parameters") or {}).get("properties") or {})
        if c["fields"] is not None:
            props = {k: v for k, v in props.items() if k in c["fields"]}
        cards.append({**{k: v for k, v in c.items() if k != "fields"},
                      "params": props, "required": (spec.get("parameters") or {}).get("required") or []})
    return {"categories": [{"id": i, "title": t} for i, t in CATEGORIES], "cards": cards}

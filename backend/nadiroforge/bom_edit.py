"""Malzeme listesini düzenleyip parçalara geri yazma.

Arayüzdeki tablo ya da bizim yazdığımız malzeme listesi Excel'i -> dosya başına özellik değişiklikleri.
Excel'de 'Dosya' ve 'Yapılandırma' sütunları satırı parçaya bağlar; sabit sütunlar dışındaki her başlık
bir özel özelliktir (yeni sütun = yeni özellik). Aynı parça birden çok sayfada farklı değerle geçerse o
özellik yazılmaz, çakışma olarak bildirilir.
"""
from __future__ import annotations

from pathlib import Path

FIXED = {"no", "resim", "parça", "yapılandırma", "adet", "malzeme", "kütle (kg)", "toplam kütle (kg)", "dosya"}


def _s(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def diff(original: list[dict], edited: list[dict]) -> list[dict]:
    """original/edited: [{file, config, props{}}] -> [{file, config, props{değişenler}}]."""
    before = {(r["file"].lower(), r.get("config") or ""): {k.lower(): _s(v) for k, v in (r.get("props") or {}).items()}
              for r in original}
    out = []
    for r in edited:
        key = (str(r.get("file") or "").lower(), r.get("config") or "")
        if not key[0]:
            continue
        old = before.get(key, {})
        ch = {k: _s(v) for k, v in (r.get("props") or {}).items()
              if str(k).strip() and _s(v) != old.get(str(k).lower(), "")}
        if ch:
            out.append({"file": r["file"], "config": r.get("config") or "", "props": ch})
    return out


def read_xlsx(path: str) -> dict:
    """Bizim malzeme listesi Excel'inden satırları okur: {rows: [{file, config, props}], conflicts: [..]}."""
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True, read_only=True)
    found: dict[tuple, dict] = {}
    conflicts: list[str] = []
    for ws in wb.worksheets:
        it = ws.iter_rows(values_only=True)
        head = next(it, None)
        if not head:
            continue
        names = [_s(h) for h in head]
        low = [n.lower() for n in names]
        if "dosya" not in low:
            continue
        fi = low.index("dosya")
        ci = low.index("yapılandırma") if "yapılandırma" in low else None
        pcols = [(i, n) for i, n in enumerate(names) if n and n.lower() not in FIXED]
        for row in it:
            if not row or fi >= len(row) or not _s(row[fi]):
                continue
            file = _s(row[fi])
            cfg = _s(row[ci]) if ci is not None and ci < len(row) else ""
            rec = found.setdefault((file.lower(), cfg), {"file": file, "config": cfg, "props": {}})
            for i, n in pcols:
                v = _s(row[i]) if i < len(row) else ""
                prev = rec["props"].get(n)
                if prev is not None and prev != v and prev is not False:
                    conflicts.append(f"{Path(file).stem} / {n}: '{prev}' ≠ '{v}'")
                    rec["props"][n] = False  # çakışma işareti
                elif prev is None:
                    rec["props"][n] = v
    wb.close()
    rows = []
    for rec in found.values():
        rec["props"] = {k: v for k, v in rec["props"].items() if v is not False}
        rows.append(rec)
    return {"rows": rows, "conflicts": conflicts}


def group_by_file(edits: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for e in edits:
        out.setdefault(e["file"], []).append({"config": e.get("config") or "", "props": e["props"]})
    return out

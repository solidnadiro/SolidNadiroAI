"""Deterministik seçim motoru: ekran koordinatı yok; yüz ve kenarlar geometriden (normal, nokta, kutu, eksen) bulunur.

Saf fonksiyonlar `_scan` çıktısı üzerinde çalışır (SolidWorks olmadan test edilebilir). Koordinatlar mm, SolidWorks
dünyası (Y yukarı). `_scan` noktaları metre tutar; burada mm'ye çevrilir.
"""
from __future__ import annotations

import math

M2MM = 1000.0


def _mm(p) -> list[float]:
    return [v * M2MM for v in p]


def face_by_normal(faces: list[dict], normal, near_point_mm=None, tol: float = 0.02) -> str | None:
    """Normali verilen yöne eşit düzlem yüzlerden, near_point_mm'ye en yakın (yoksa en dıştaki) yüzün kimliği."""
    n = list(normal)
    ln = math.sqrt(sum(v * v for v in n)) or 1
    n = [v / ln for v in n]
    cands = [f for f in faces if f.get("normal") and sum(a * b for a, b in zip(f["normal"], n)) > 1 - tol]
    if not cands:
        return None
    if near_point_mm is not None:
        best = min(cands, key=lambda f: math.dist(_mm(f["_pt"]), near_point_mm))
    else:  # en dıştaki: normal yönündeki konumu en büyük, eşitse en geniş
        best = max(cands, key=lambda f: (round(sum(a * b for a, b in zip(_mm(f["_pt"]), n)), 3), f.get("area_mm2", 0)))
    return best["id"]


def edges_in_box(edges: list[dict], mn, mx, tol: float = 0.01) -> list[str]:
    """Orta noktası [mn, mx] kutusu içinde olan kenarlar (mm)."""
    return [e["id"] for e in edges
            if all(a - tol <= p <= b + tol for p, a, b in zip(_mm(e["_pt"]), mn, mx))]


def edges_by_axis(edges: list[dict], axis: str, at: float | None = None, parallel: bool = False,
                  tol: float = 0.01) -> list[str]:
    """axis='x'|'y'|'z'. parallel=True: eksene paralel düz kenarlar (at verilirse o konumdan geçenler değil, hepsi).
    Aksi halde: axis=at düzleminde yatan kenarlar (orta noktası at'ta ve eksen yönünde bileşeni yok)."""
    k = "xyz".index(axis.lower()[0])
    out = []
    for e in edges:
        d = e.get("dir")
        if parallel:
            if d is not None and abs(abs(d[k]) - 1) < 0.01:
                out.append(e["id"])
            continue
        if at is None:
            raise ValueError("edges_by_axis: at gerekli (ya da parallel=true)")
        if abs(_mm(e["_pt"])[k] - at) <= max(tol, 1e-3) and (d is None or abs(d[k]) < 0.01):
            out.append(e["id"])
    return out


def edges_from_selector(edges: list[dict], sel: dict) -> list[str]:
    """Sözlük seçici: {"box": [[x0,y0,z0],[x1,y1,z1]]} | {"axis": "y", "at": 20} | {"parallel": "z"} |
    {"ids": ["E1", ...]}; "type": "line"|"circle" ile süzülebilir."""
    if "ids" in sel:
        ids = [str(i).upper() for i in sel["ids"]]
    elif "box" in sel:
        mn, mx = sel["box"]
        ids = edges_in_box(edges, mn, mx)
    elif "parallel" in sel:
        ids = edges_by_axis(edges, sel["parallel"], parallel=True)
    elif "axis" in sel:
        ids = edges_by_axis(edges, sel["axis"], float(sel["at"]))
    else:
        raise ValueError("kenar seçici: box | axis+at | parallel | ids")
    if sel.get("type"):
        keep = {e["id"] for e in edges if e["type"] == sel["type"]}
        ids = [i for i in ids if i in keep]
    return ids


SNAP_MM = 2.0  # bu kadar yakın bir aday varsa "bulunamadı" yerine en yakını seçilir (uyarıyla)


def snap_selector(edges: list[dict], sel: dict, max_snap: float = SNAP_MM) -> tuple[list[str], str]:
    """edges_from_selector + tolerans: boş çıkarsa en yakın adayı seçer. Dönüş: (kimlikler, uyarı ya da "")."""
    ids = edges_from_selector(edges, sel)
    if ids or "ids" in sel or "parallel" in sel:
        return ids, ""
    keep = {e["id"] for e in edges if not sel.get("type") or e["type"] == sel["type"]}
    if "axis" in sel:
        k = "xyz".index(str(sel["axis"]).lower()[0])
        at = float(sel["at"])
        flat = [e for e in edges if e["id"] in keep and (e.get("dir") is None or abs(e["dir"][k]) < 0.01)]
        if not flat:
            return [], ""
        near = min(flat, key=lambda e: abs(_mm(e["_pt"])[k] - at))
        got = _mm(near["_pt"])[k]
        if abs(got - at) > max_snap:
            return [], ""
        ids = [i for i in edges_by_axis(edges, sel["axis"], got) if i in keep]
        return ids, f"{sel['axis']}={at:g} mm'de kenar yok; en yakın {got:.2f} mm'deki {len(ids)} kenar seçildi"
    if "box" in sel:
        mn, mx = sel["box"]
        ids = [i for i in edges_in_box(edges, [v - max_snap for v in mn], [v + max_snap for v in mx]) if i in keep]
        return ids, (f"kutuda kenar yok; kutu {max_snap:g} mm büyütülünce {len(ids)} kenar bulundu" if ids else "")
    return [], ""

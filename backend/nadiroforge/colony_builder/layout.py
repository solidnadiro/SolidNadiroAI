"""Montaj yerleşim denetimi: parçaların dünya kutularını hesaplar, boşlukta kalan (hiçbir parçaya değmeyen)
parça gruplarını en yakın gövdeye değecek şekilde kaydırır. Böylece model (LLM) konumları biraz yanlış verse de
montaj tek, bitişik bir bütün olur. Yalnız öteleme yapılır; dönüşlere dokunulmaz.

Yerel parça kutusu kuralı (engine ile aynı): X/Y'de merkezli, taban Z=0.
"""
from __future__ import annotations

import math

from . import tree as T

TOUCH = 1.0  # mm: bu kadar boşluk "değiyor" sayılır


def _rot(rx: float, ry: float, rz: float) -> list[list[float]]:
    cx, sx = math.cos(math.radians(rx)), math.sin(math.radians(rx))
    cy, sy = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    cz, sz = math.cos(math.radians(rz)), math.sin(math.radians(rz))
    rxm = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    rym = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    rzm = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    return _mul(rzm, _mul(rym, rxm))


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _apply(R, t, p):
    return [sum(R[i][k] * p[k] for k in range(3)) + t[i] for i in range(3)]


def _compose(parent, v):
    """parent (R, t) ∘ yerel konum v [x, y, z, rx, ry, rz]."""
    R0, t0 = parent
    x, y, z, rx, ry, rz = (list(v) + [0.0] * 6)[:6]
    return _mul(R0, _rot(rx, ry, rz)), _apply(R0, t0, [x, y, z])


def size_of(tree: dict, n: dict) -> list[float] | None:
    src = n if n.get("is_unique", True) else (T.node(tree, n.get("ref_id") or "") or n)
    bb = (src.get("artifacts") or {}).get("actual_bbox_mm") or (src.get("spec") or {}).get("bbox_mm")
    try:
        bb = [abs(float(v)) for v in bb][:3]
    except (TypeError, ValueError):
        return None
    return bb if len(bb) == 3 and all(v > 0 for v in bb) else None


def _box(frame, lo, hi):
    R, t = frame
    pts = [_apply(R, t, [x, y, z]) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]


def instances(tree: dict, bounds: dict | None = None) -> list[dict]:
    """Her yaprak parça kopyası: {"unit": (düğüm id, konum sırası), "lo", "hi", "parent": üst çerçeve}."""
    out: list[dict] = []
    root = T.root(tree)

    def walk(node, frame):
        for k in T.children(tree, node["id"]):
            for i, v in enumerate(k.get("instances") or [T.IDENT]):
                f = _compose(frame, v)
                if T.is_leaf(k):
                    b = (bounds or {}).get(k["id"])
                    size = size_of(tree, k)
                    if b is None and size:
                        b = [[-size[0] / 2, -size[1] / 2, 0.0], [size[0] / 2, size[1] / 2, size[2]]]
                    if b:
                        lo, hi = _box(f, *b)
                        out.append({"unit": (k["id"], i), "lo": lo, "hi": hi, "parent": frame})
                else:
                    walk(k, f)
    walk(root, ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], [0.0, 0.0, 0.0]))
    return out


def _gap(a, b) -> list[float]:
    """Eksen başına boşluk (çakışıyorsa 0)."""
    return [max(b["lo"][i] - a["hi"][i], a["lo"][i] - b["hi"][i], 0.0) for i in range(3)]


def _move_to_touch(a, b) -> list[float]:
    """a'yı b'ye değdirecek en kısa öteleme (yalnız boşluk olan eksenlerde)."""
    m = [0.0, 0.0, 0.0]
    for i in range(3):
        if b["lo"][i] - a["hi"][i] > TOUCH:
            m[i] = b["lo"][i] - a["hi"][i]
        elif a["lo"][i] - b["hi"][i] > TOUCH:
            m[i] = b["hi"][i] - a["lo"][i]
    return m


def groups(boxes: list[dict]) -> list[set]:
    """Birbirine değen parça kopyalarının bağlı grupları (birim: düğüm+konum; bir birimin tüm kopyaları birlikte)."""
    units = sorted({b["unit"] for b in boxes})
    parent = {u: u for u in units}

    def find(u):
        while parent[u] != u:
            parent[u] = parent[parent[u]]
            u = parent[u]
        return u
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a["unit"] != b["unit"] and max(_gap(a, b)) <= TOUCH:
                parent[find(a["unit"])] = find(b["unit"])
    out: dict = {}
    for u in units:
        out.setdefault(find(u), set()).add(u)
    return list(out.values())


def _vol(boxes, grp) -> float:
    return sum(math.prod(max(0.0, b["hi"][i] - b["lo"][i]) for i in range(3)) for b in boxes if b["unit"] in grp)


def settle(tree: dict, max_moves: int = 400, bounds: dict | None = None) -> list[str]:
    """Boşlukta kalan grupları en büyük gruba değene dek kaydırır; ağacı yerinde günceller. Dönüş: yapılanlar."""
    notes: list[str] = []
    for _ in range(max_moves):
        boxes = instances(tree, bounds)
        gs = groups(boxes)
        if len(gs) <= 1:
            break
        main = max(gs, key=lambda g: _vol(boxes, g))
        anchor = [b for b in boxes if b["unit"] in main]
        best = None
        links: dict[str, set[str]] = {}
        for nd in tree["nodes"]:
            if T.is_leaf(nd):
                for c_id in (nd.get("spec") or {}).get("connects_to") or []:
                    links.setdefault(nd["id"], set()).add(str(c_id))
                    links.setdefault(str(c_id), set()).add(nd["id"])
        for g in gs:
            if g is main:
                continue
            g_ids = {u[0] for u in g}
            pref_ids = {cid for nid in g_ids for cid in links.get(nid, ())}
            targets = [c for c in anchor if c["unit"][0] in pref_ids] or anchor
            for a in (b for b in boxes if b["unit"] in g):
                for c in targets:
                    mv = _move_to_touch(a, c)
                    d = math.sqrt(sum(v * v for v in mv))
                    if d > 0 and (best is None or d < best[0]):
                        best = (d, g, mv)
        if best is None:
            break
        d, g, mv = best
        for unit in g:  # dünya ötelemesini her birimin üst çerçevesine çevir (R⁻¹ = Rᵀ)
            nid, i = unit
            n = T.node(tree, nid)
            R = next(b["parent"][0] for b in boxes if b["unit"] == unit)
            loc = [sum(R[k][j] * mv[k] for k in range(3)) for j in range(3)]
            v = list(n["instances"][i])
            n["instances"][i] = [round(v[0] + loc[0], 3), round(v[1] + loc[1], 3), round(v[2] + loc[2], 3), *v[3:6]]
        names = sorted({T.node(tree, u[0]).get("name") or u[0] for u in g})
        notes.append(f"{', '.join(names[:4])}{' …' if len(names) > 4 else ''}: boşlukta duruyordu, "
                     f"{d:.0f} mm kaydırılıp gövdeye oturtuldu")
    return notes


def envelope(tree: dict) -> list[float] | None:
    boxes = instances(tree)
    if not boxes:
        return None
    return [round(max(b["hi"][i] for b in boxes) - min(b["lo"][i] for b in boxes), 1) for i in range(3)]

"""CAD-IR: modelin (metin ya da teknik resim) ürettiği katı şema (CADBlueprint), ön kontrol ve yürütme planına çeviri.

Model asla SolidWorks kodu yazmaz; yalnızca bu JSON'u üretir. Akış:
  CADBlueprint.model_validate(json) -> preflight() -> to_csg() (drawing_csg özellikleri) + post_ops (radyus, pah, sac)
Koordinatlar SolidWorks dünyası (mm, Y yukarı). Eskiz düzlemi (u, v): Front -> (X, Y), Top -> (X, Z), Right -> (Z, Y).
Uzatma düzlem normali (+Z, +Y, +X) yönünde. drawing_csg kendi çerçevesini kullanır (x=X, y=-Z, z=Y); çeviri burada.
"""
from __future__ import annotations

import copy
import json
import math
from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field, field_validator

from . import drawing_csg

TOL = 0.05  # mm, kontur kapanma toleransı
P2 = tuple[float, float]


# ----------------------------------------------------------------------------- eskiz öğeleri
class Line(BaseModel):
    type: Literal["line"] = "line"
    start: P2
    end: P2


class Arc3(BaseModel):
    type: Literal["arc_3pt"] = "arc_3pt"
    start: P2
    mid: P2
    end: P2


class TangentArc(BaseModel):
    """Bir önceki öğenin sonundan teğet devam eden yay."""
    type: Literal["tangent_arc"] = "tangent_arc"
    end: P2


class Circle(BaseModel):
    type: Literal["circle"] = "circle"
    center: P2
    radius: float = Field(gt=0)


class Rect(BaseModel):
    """Köşe (corner1, corner2) ya da merkez (center + width, height) dikdörtgen."""
    type: Literal["rect"] = "rect"
    corner1: P2 | None = None
    corner2: P2 | None = None
    center: P2 | None = None
    width: float | None = Field(default=None, gt=0)
    height: float | None = Field(default=None, gt=0)

    def corners(self) -> tuple[P2, P2]:
        if self.center is not None and self.width and self.height:
            cx, cy = self.center
            return (cx - self.width / 2, cy - self.height / 2), (cx + self.width / 2, cy + self.height / 2)
        if self.corner1 is None or self.corner2 is None:
            raise ValueError("rect: corner1+corner2 ya da center+width+height gerekli")
        return self.corner1, self.corner2


class Slot(BaseModel):
    """Düz kanal: iki yay merkezi ve genişlik."""
    type: Literal["slot"] = "slot"
    center1: P2
    center2: P2
    width: float = Field(gt=0)


Entity = Annotated[Union[Line, Arc3, TangentArc, Circle, Rect, Slot], Field(discriminator="type")]
Plane = Literal["Front", "Top", "Right"]


class FaceRef(BaseModel):
    """Yüz seçici: normal yönü ve yüz üzerindeki bir nokta (mm)."""
    normal: tuple[float, float, float]
    point: tuple[float, float, float]


# ----------------------------------------------------------------------------- işlemler
class SketchExtrudeBoss(BaseModel):
    op: Literal["SketchExtrudeBoss"] = "SketchExtrudeBoss"
    plane: Plane = "Front"
    offset_mm: float = 0
    entities: list[Entity]
    depth_mm: float = Field(gt=0)
    mid_plane: bool = False
    reverse_dir: bool = False


class SketchExtrudeCut(BaseModel):
    op: Literal["SketchExtrudeCut"] = "SketchExtrudeCut"
    plane: Plane | None = "Front"
    face: FaceRef | None = None
    offset_mm: float = 0
    entities: list[Entity]
    through_all: bool = False
    depth_mm: float | None = Field(default=None, gt=0)
    mid_plane: bool = False
    reverse_dir: bool = False


class RevolveSection(BaseModel):
    d: float = Field(gt=0)
    z0: float
    z1: float
    d2: float | None = Field(default=None, ge=0)  # konik bölüm: z1'deki çap (d: z0'daki çap); 0 = sivri uç


class Revolve(BaseModel):
    """Eksen etrafında kademeli dönel gövde (Boss) ya da iç boşluk (Cut): bölümler eksen boyunca [z0, z1]."""
    op: Literal["RevolveBoss", "RevolveCut"]
    axis: Literal["x", "y", "z"] = "z"
    sections: list[RevolveSection]


EdgeSelector = Union[str, dict]


class Fillet(BaseModel):
    op: Literal["Fillet"] = "Fillet"
    radius_mm: float = Field(gt=0)
    edge_selector: EdgeSelector = "all"


class Chamfer(BaseModel):
    op: Literal["Chamfer"] = "Chamfer"
    distance_mm: float = Field(gt=0)
    edge_selector: EdgeSelector = "all"


class SheetMetalBaseFlange(BaseModel):
    op: Literal["SheetMetalBaseFlange"] = "SheetMetalBaseFlange"
    thickness_mm: float = Field(gt=0)
    bend_radius_mm: float = Field(default=0, ge=0)
    k_factor: float = Field(default=0.5, gt=0, le=1)
    width_mm: float = Field(gt=0)
    profile: list[dict] = Field(default_factory=list, description='[{"length":50},{"length":100,"angle":90}]')


class EdgeFlange(BaseModel):
    op: Literal["EdgeFlange"] = "EdgeFlange"
    edge_selector: EdgeSelector
    length_mm: float = Field(gt=0)
    angle_deg: float = 90


Operation = Annotated[Union[SketchExtrudeBoss, SketchExtrudeCut, Revolve, Fillet, Chamfer, SheetMetalBaseFlange,
                            EdgeFlange], Field(discriminator="op")]


class ViewCheck(BaseModel):
    """Aynı ölçünün iki görünüşte okunan değerleri (ör. ön görünüş yüksekliği == sağ görünüş yüksekliği)."""
    dimension: str
    values: dict[str, float]


class CADBlueprint(BaseModel):
    part_type: str = "part"
    bounding_box_mm: dict[str, float] | None = None
    views_cross_check: list[ViewCheck] = Field(default_factory=list)
    operations: list[Operation]

    @field_validator("operations")
    @classmethod
    def _nonempty(cls, v):
        if not v:
            raise ValueError("operations boş")
        return v


# ----------------------------------------------------------------------------- geometri yardımcıları
def _close(a: P2, b: P2) -> bool:
    return math.dist(a, b) <= TOL


def circle3(a: P2, b: P2, c: P2) -> P2:
    ax, ay = a
    bx, by = b
    cx, cy = c
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        raise ValueError("yay noktaları doğrusal")
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return ux, uy


def _tangent_arc(p0: P2, tdir: P2, p1: P2) -> dict:
    """p0'dan tdir yönüne teğet çıkan ve p1'de biten yay -> {"c", "p":[p0, pm, p1]}."""
    nx, ny = -tdir[1], tdir[0]  # merkez p0 + s*n üzerinde
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    den = 2 * (dx * nx + dy * ny)
    if abs(den) < 1e-9:
        raise ValueError("teğet yay: bitiş noktası teğet doğrultusunda")
    s = (dx * dx + dy * dy) / den
    c = (p0[0] + s * nx, p0[1] + s * ny)
    r = abs(s)
    a0, a1 = math.atan2(p0[1] - c[1], p0[0] - c[0]), math.atan2(p1[1] - c[1], p1[0] - c[0])
    ccw = s > 0  # merkez solda -> saat yönü tersine
    sweep = (a1 - a0) % (2 * math.pi) if ccw else -((a0 - a1) % (2 * math.pi))
    am = a0 + sweep / 2
    return {"t": "arc", "c": list(c), "p": [list(p0), [c[0] + r * math.cos(am), c[1] + r * math.sin(am)], list(p1)]}


def _seg_end_dir(seg: dict) -> P2:
    if seg["t"] == "line":
        (x0, y0), (x1, y1) = seg["p"]
        n = math.hypot(x1 - x0, y1 - y0) or 1
        return (x1 - x0) / n, (y1 - y0) / n
    c, p0, pm, p1 = seg["c"], *seg["p"]
    cross = (p0[0] - c[0]) * (pm[1] - c[1]) - (p0[1] - c[1]) * (pm[0] - c[0])
    rx, ry = p1[0] - c[0], p1[1] - c[1]
    n = math.hypot(rx, ry) or 1
    return ((-ry / n, rx / n) if cross > 0 else (ry / n, -rx / n))


def loops_of(entities: list) -> tuple[list, list[str]]:
    """Öğeleri drawing_csg döngülerine çevirir: daire {"c","d"}, dikdörtgen çokgen, açık öğeler {"segs"} zinciri."""
    loops, errs, chain = [], [], []

    def flush():
        if not chain:
            return
        start, end = chain[0]["p"][0], chain[-1]["p"][-1]
        if not _close(tuple(start), tuple(end)):
            errs.append(f"kontur kapalı değil: başlangıç {tuple(round(v, 2) for v in start)} ≠ bitiş "
                        f"{tuple(round(v, 2) for v in end)}")
        loops.append({"segs": list(chain)})
        chain.clear()

    for e in entities:
        if isinstance(e, Circle):
            flush()
            loops.append({"c": list(e.center), "d": 2 * e.radius})
        elif isinstance(e, Rect):
            flush()
            (x0, y0), (x1, y1) = e.corners()
            if abs(x1 - x0) < TOL or abs(y1 - y0) < TOL:
                errs.append("dikdörtgen sıfır boyutlu")
            loops.append([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])
        elif isinstance(e, Slot):
            flush()
            (ax, ay), (bx, by), r = e.center1, e.center2, e.width / 2
            L = math.hypot(bx - ax, by - ay)
            if L < TOL:
                loops.append({"c": [ax, ay], "d": e.width})
                continue
            ux, uy = (bx - ax) / L, (by - ay) / L
            nx, ny = -uy * r, ux * r
            loops.append({"segs": [
                {"t": "line", "p": [[ax + nx, ay + ny], [bx + nx, by + ny]]},
                {"t": "arc", "c": [bx, by], "p": [[bx + nx, by + ny], [bx + ux * r, by + uy * r], [bx - nx, by - ny]]},
                {"t": "line", "p": [[bx - nx, by - ny], [ax - nx, ay - ny]]},
                {"t": "arc", "c": [ax, ay], "p": [[ax - nx, ay - ny], [ax - ux * r, ay - uy * r], [ax + nx, ay + ny]]}]})
        else:
            if isinstance(e, TangentArc):
                if not chain:
                    errs.append("tangent_arc önünde bir öğe olmalı")
                    continue
                seg = _tangent_arc(tuple(chain[-1]["p"][-1]), _seg_end_dir(chain[-1]), e.end)
            elif isinstance(e, Arc3):
                try:
                    seg = {"t": "arc", "c": list(circle3(e.start, e.mid, e.end)),
                           "p": [list(e.start), list(e.mid), list(e.end)]}
                except ValueError as ex:
                    errs.append(str(ex))
                    continue
            else:
                if _close(e.start, e.end):
                    errs.append("sıfır uzunluklu çizgi")
                    continue
                seg = {"t": "line", "p": [list(e.start), list(e.end)]}
            if chain and not _close(tuple(chain[-1]["p"][-1]), tuple(seg["p"][0])):
                flush()  # zincir koptu: yeni kontur başlat (kapalı değilse hata verir)
            chain.append(seg)
            if _close(tuple(chain[0]["p"][0]), tuple(seg["p"][-1])) and len(chain) > 1:
                flush()
    flush()
    return loops, errs


def _extent(loops: list) -> tuple[float, float, float, float] | None:
    pts = []
    for lp in loops:
        if isinstance(lp, dict) and "d" in lp:
            r = lp["d"] / 2
            pts += [(lp["c"][0] - r, lp["c"][1] - r), (lp["c"][0] + r, lp["c"][1] + r)]
        elif isinstance(lp, dict):
            for s in lp["segs"]:
                pts += [tuple(p) for p in s["p"]]
                if s["t"] == "arc":
                    r = math.dist(s["c"], s["p"][0])
                    pts += [(s["c"][0] - r, s["c"][1] - r), (s["c"][0] + r, s["c"][1] + r)]
        else:
            pts += [tuple(p) for p in lp]
    if not pts:
        return None
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


NORMAL = {"Front": 2, "Top": 1, "Right": 0}  # düzlem normalinin dünya ekseni (X=0, Y=1, Z=2)
UV = {2: (0, 1), 1: (0, 2), 0: (2, 1)}  # normal ekseni -> düzlem (u, v) dünya eksenleri
CSG = {2: ("y", 1, 1, True), 1: ("z", 1, -1, False), 0: ("x", -1, 1, False)}  # csg ekseni, u/v işaretleri, aralık ters


def _map_loops(loops: list, su: int, sv: int) -> list:
    f = lambda q: [su * q[0], sv * q[1]]  # noqa: E731
    out = []
    for lp in loops:
        if isinstance(lp, dict) and "d" in lp:
            out.append({"c": f(lp["c"]), "d": lp["d"]})
        elif isinstance(lp, dict):
            out.append({"segs": [{**s, "p": [f(q) for q in s["p"]], **({"c": f(s["c"])} if "c" in s else {})}
                                 for s in lp["segs"]]})
        else:
            out.append([f(q) for q in lp])
    return out


def _range(op, depth: float) -> tuple[float, float]:
    z0 = op.offset_mm
    if op.mid_plane:
        return z0 - depth / 2, z0 + depth / 2
    return (z0 - depth, z0) if op.reverse_dir else (z0, z0 + depth)


def cone_sec(d: float, d2: float | None, z0: float, z1: float) -> dict:
    """Bölümü z0 < z1 olacak biçimde yazar; konikse uç çapları da yer değiştirir."""
    if d2 is not None:
        d2 = max(d2, 0.02)  # sivri uç: profil eksene değince bozulmasın
    if d2 is None or abs(d2 - d) < 1e-9:
        return {"d": d, "z0": min(z0, z1), "z1": max(z0, z1)}
    return {"d": d, "d2": d2, "z0": z0, "z1": z1} if z0 <= z1 else {"d": d2, "d2": d, "z0": z1, "z1": z0}


# ----------------------------------------------------------------------------- ön kontrol + çeviri
def compile_blueprint(bp: CADBlueprint) -> tuple[dict, list[dict], list[str], list[str]]:
    """-> (drawing_csg spec, post_ops, hatalar, uyarılar). Hata varsa SolidWorks'e GİDİLMEZ."""
    feats, post, errs, warns = [], [], [], []
    box = None  # [min3, max3] şimdiye kadarki gövde
    for chk in bp.views_cross_check:
        vals = list(chk.values.values())
        if len(vals) >= 2 and max(vals) - min(vals) > max(0.5, 0.01 * max(vals)):
            errs.append(f"görünüş çelişkisi: {chk.dimension} = " + ", ".join(f"{k} {v:g}" for k, v in chk.values.items()))
    for i, op in enumerate(bp.operations, 1):
        tag = f"işlem {i} ({op.op})"
        if isinstance(op, (SketchExtrudeBoss, SketchExtrudeCut)):
            loops, le = loops_of(op.entities)
            errs += [f"{tag}: {e}" for e in le]
            if not loops:
                errs.append(f"{tag}: eskizde kapalı kontur yok")
                continue
            if isinstance(op, SketchExtrudeCut) and op.face is not None:
                n = op.face.normal
                k = max(range(3), key=lambda j: abs(n[j]))
                if abs(n[k]) < 0.99:
                    errs.append(f"{tag}: eğik yüz desteklenmiyor, normal bir eksene paralel olmalı")
                    continue
                top = op.face.point[k]
                d = op.depth_mm or 0
                if op.through_all or not d:
                    d = 1e4
                z0, z1 = (top - d, top) if n[k] > 0 else (top, top + d)
            else:
                k = NORMAL[op.plane or "Front"]
                if isinstance(op, SketchExtrudeCut) and (op.through_all or not op.depth_mm):
                    z0, z1 = -1e4, 1e4
                else:
                    z0, z1 = _range(op, op.depth_mm)
            ext = _extent(loops)
            if isinstance(op, SketchExtrudeCut):
                if box is None:
                    errs.append(f"{tag}: kesimden önce gövde yok")
                    continue
                if ext:
                    u, v = UV[k]
                    if ext[2] < box[0][u] - TOL or ext[0] > box[1][u] + TOL or \
                            ext[3] < box[0][v] - TOL or ext[1] > box[1][v] + TOL:
                        errs.append(f"{tag}: kesim konturu gövdenin dışında")
                z0, z1 = max(z0, box[0][k] - 1), min(z1, box[1][k] + 1)
            elif ext:
                lo, hi = [0.0] * 3, [0.0] * 3
                u, v = UV[k]
                lo[u], lo[v], hi[u], hi[v] = ext[0], ext[1], ext[2], ext[3]
                lo[k], hi[k] = z0, z1
                box = [lo, hi] if box is None else [[min(a, b) for a, b in zip(box[0], lo)],
                                                    [max(a, b) for a, b in zip(box[1], hi)]]
            cax, su, sv, flip = CSG[k]
            a, b = (-z1, -z0) if flip else (z0, z1)
            feats.append({"op": "prism", "mode": "cut" if isinstance(op, SketchExtrudeCut) else "add",
                          "axis": cax, "z0": round(a, 4), "z1": round(b, 4), "loops": _map_loops(loops, su, sv)})
        elif isinstance(op, Revolve):
            secs = [cone_sec(s.d, s.d2, s.z0, s.z1) for s in op.sections]
            cax, sg = {"x": ("x", 1), "y": ("z", 1), "z": ("y", -1)}[op.axis]
            csecs = [cone_sec(s["d"], s.get("d2"), sg * s["z0"], sg * s["z1"]) for s in secs]
            if any(s["z1"] - s["z0"] <= 0 for s in secs):
                errs.append(f"{tag}: sıfır boylu bölüm")
            if op.op == "RevolveBoss":
                feats.append({"op": "revolve", "axis": cax, "outer": csecs, "inner": []})
                r = max(max(s["d"], s.get("d2") or 0) for s in secs) / 2
                w = "xyz".index(op.axis)
                lo, hi = [-r] * 3, [r] * 3
                lo[w], hi[w] = min(s["z0"] for s in secs), max(s["z1"] for s in secs)
                box = [lo, hi] if box is None else [[min(a, b) for a, b in zip(box[0], lo)],
                                                    [max(a, b) for a, b in zip(box[1], hi)]]
            else:
                rev = next((f for f in reversed(feats) if f["op"] == "revolve" and f["axis"] == cax), None)
                if rev is None:
                    errs.append(f"{tag}: önce aynı eksende RevolveBoss gerekli")
                else:
                    rev["inner"] += csecs
        else:
            if isinstance(op, Fillet) and box is not None:
                mind = min(b - a for a, b in zip(*box))
                if op.radius_mm >= mind / 2:
                    errs.append(f"{tag}: R{op.radius_mm:g} gövdenin en ince ölçüsünün ({mind:g}) yarısından büyük")
            if isinstance(op, (Fillet, Chamfer, EdgeFlange)) and box is None and not any(
                    isinstance(o, SheetMetalBaseFlange) for o in bp.operations[:i - 1]):
                errs.append(f"{tag}: önce gövde gerekli")
            post.append(op.model_dump())
    for f in feats:  # delik dış yüzeye değiyorsa SolidWorks döndüremez: kurmadan önce söyle
        if f["op"] == "revolve" and f["inner"]:
            sg = -1 if f["axis"] == "y" else 1
            for a, b, do, di in drawing_csg.wall_problems(f["outer"], f["inner"])[:3]:
                a, b = sorted((sg * a + 0.0, sg * b + 0.0))
                errs.append(f"RevolveCut: z {a:g}..{b:g} arasında iç çap {di:g} dış çap {do:g}'ten küçük olmalı (et kalınlığı "
                            "kalmıyor). Bir ölçü ya dış kademenin ya deliğin çapıdır: delik çapıysa dış gövdede kademe olarak kullanma")
    if bp.bounding_box_mm and box is not None:
        want = [bp.bounding_box_mm.get(k) for k in "xyz"]
        got = [b - a for a, b in zip(*box)]
        for k, w_, g in zip("xyz", want, got):
            if w_ and abs(w_ - g) > max(0.5, 0.02 * w_):
                warns.append(f"dış ölçü {k}: şemada {w_:g}, işlemlerden {g:.1f}")
    return {"features": feats}, post, errs, warns


_UV = {"Front": (0, 1), "Top": (0, 2), "Right": (2, 1)}


def _flat_points(data: dict) -> dict:
    """Eskiz noktası (x, y, z) olarak yazılmışsa düzlemin (u, v) çiftine indirir."""
    data = copy.deepcopy(data)
    for op in data.get("operations") or []:
        if not isinstance(op, dict):
            continue
        n = (op.get("face") or {}).get("normal") if isinstance(op.get("face"), dict) else None
        plane = op.get("plane") or "Front"
        if isinstance(n, list) and len(n) == 3 and all(isinstance(c, (int, float)) for c in n):
            plane = ("Right", "Top", "Front")[max(range(3), key=lambda i: abs(n[i]))]
        uv = _UV.get(plane) if isinstance(plane, str) else None
        for e in op.get("entities") or []:
            if uv and isinstance(e, dict):
                for k, v in e.items():
                    if isinstance(v, list) and len(v) == 3:
                        e[k] = [v[uv[0]], v[uv[1]]]
    return data


def parse(data: dict | str) -> CADBlueprint:
    if isinstance(data, str):
        data = json.loads(data)
    return CADBlueprint.model_validate(_flat_points(data) if isinstance(data, dict) else data)


def schema_hint() -> str:
    """Modele verilen kısa şema özeti."""
    return ('{"part_type": "L braket", "bounding_box_mm": {"x":50,"y":75,"z":35}, '
            '"views_cross_check": [{"dimension":"yükseklik","values":{"front":75,"right":75}}], "operations": ['
            '{"op":"SketchExtrudeBoss","plane":"Front","entities":[{"type":"line","start":[0,0],"end":[50,0]}, ...],'
            '"depth_mm":35}, {"op":"SketchExtrudeCut","plane":"Front","entities":[{"type":"circle","center":[25,50],'
            '"radius":12.5}],"through_all":true}, {"op":"Fillet","radius_mm":3,"edge_selector":"top"}]}  '
            'Öğe tipleri: line(start,end) arc_3pt(start,mid,end) tangent_arc(end) circle(center,radius) '
            'rect(corner1,corner2 | center,width,height) slot(center1,center2,width). Düzlemler: Front(X,Y) Top(X,Z) '
            'Right(Z,Y), koordinatlar SolidWorks dünyası (Y yukarı). Kesim yüzü: "face":{"normal":[0,1,0],"point":[0,20,0]},"depth_mm":5. '
            'edge_selector: all|top|bottom|vertical|horizontal ya da {"box":[[x0,y0,z0],[x1,y1,z1]]} ya da '
            '{"axis":"y","at":20}. Döner: {"op":"RevolveBoss","axis":"z","sections":[{"d":40,"z0":0,"z1":30},'
            '{"d":40,"d2":25,"z0":30,"z1":50}]} (d2: konik bölümün z1 ucundaki çap). '
            'Eksendeki delik, kademeli ya da konik iç boşluk: {"op":"RevolveCut","axis":"z","sections":[...]} (aynı eksen, '
            'aynı z değerleri). Pah: {"op":"Chamfer","distance_mm":1,"edge_selector":"top"}.')

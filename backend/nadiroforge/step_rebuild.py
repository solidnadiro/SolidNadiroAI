"""STEP'ten parametrik model: içe aktarılan gövdenin yüzlerinden parça türünü tanır ve sıfırdan kurulum planı çıkarır.

SolidWorks tarafı (sw_step.py) gövdeyi şu biçimde döker (mm, SolidWorks model koordinatı):
  {"volume": mm3, "bbox": [x0, y0, z0, x1, y1, z1],
   "faces": [{"type": "plane", "n": [nx, ny, nz], "p": [x, y, z], "area": a, "loops": [[seg, ...], ...]},
             {"type": "cyl", "axis": [...], "c": [...], "r": r, "outer": True|False, "area": a, "pts": [[x,y,z], ...]},
             {"type": "cone" | "torus" | "other", "area": a}, ...]}
  seg: {"t": "line", "a": [..], "b": [..]} | {"t": "arc", "c": [..], "a": [..], "m": [..], "b": [..], "r": r}
       | {"t": "circle", "c": [..], "r": r}

Türler (öncelik sırasıyla):
  turned    : bütün yüzler ortak bir eksen etrafında döner (düzlem ⟂ eksen, eş eksenli silindir) -> döndürme
  profile   : sabit kesit, uzunluk kesitin ≥3 katı (kutu/boru profil) -> Kaynaklı yapı (yapısal eleman) ya da kesit uzatma
  sheet     : sabit kesit, kesit ince ve her yerde aynı kalınlıkta (bükümlü sac) -> kesit uzatma + Büküm ekle
  plate     : ince düz levha (kalınlık ekseni boyunca sabit kesit) -> kesit uzatma (+ Büküm ekle: sac gövde)
  prismatic : sabit kesitli kalın parça -> kesit uzatma
  complex   : bunların hiçbiri -> yüz tanıma (FeatureWorks) yolu
"""
from __future__ import annotations

import math

TOL = 1e-3      # yön karşılaştırma (birim vektör)
LTOL = 0.02     # uzunluk (mm)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _sub(a, b):
    return [x - y for x, y in zip(a, b)]


def _norm(a):
    n = math.sqrt(_dot(a, a)) or 1.0
    return [x / n for x in a]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _par(a, b) -> bool:
    return abs(abs(_dot(_norm(a), _norm(b))) - 1) < TOL


def _perp(a, b) -> bool:
    return abs(_dot(_norm(a), _norm(b))) < TOL


def _axes(faces) -> list[list[float]]:
    """Aday eksenler: düzlem normalleri ve silindir eksenleri (± tekrarları atılır)."""
    out = []
    for f in faces:
        v = f.get("n") if f["type"] == "plane" else f.get("axis") if f["type"] == "cyl" else None
        if v and not any(_par(v, o) for o in out):
            out.append(_norm(v))
    return out


def frame(axis) -> tuple[list[float], list[float], list[float]]:
    """Eksen için sağ elli çerçeve (u, v, w=eksen); ana eksenlerde u/v de ana eksen olur."""
    w = _norm(axis)
    ref = [1.0, 0.0, 0.0] if abs(w[0]) < 0.9 else [0.0, 1.0, 0.0]
    k = _dot(ref, w)
    u = _norm([r - k * x for r, x in zip(ref, w)])
    v = _cross(w, u)
    return u, v, w


def _face_pts(f) -> list[list[float]]:
    return [q for lp in f.get("loops") or [] for sg in lp for q in (sg.get("a"), sg.get("b"), sg.get("c") if sg["t"] == "circle" else None) if q]


def extrusion(dump: dict):
    """Sabit kesitli uzatma ekseni. Her yüz ya eksene paralel (yan yüz: düzlem ya da eş yönlü silindir) ya da uç yüzüdür.
    Uçlar: iki seviyede eksene dik düzlemler ya da (gönye/eğik kesim) her uçta tek düzlem.
    Dönüş {"axis", "lo", "hi", "src": kesitin okunacağı uç yüzleri, "level", "ends": [eğik uç düzlemleri], "sides"} ya da None."""
    faces = dump["faces"]
    best = None
    for a in _axes(faces):
        caps, tilted, sides, ok = {}, [], [], True
        for f in faces:
            if f["type"] == "plane" and _perp(f["n"], a):
                sides.append(f)
            elif f["type"] == "plane" and _par(f["n"], a):
                caps.setdefault(round(_dot(f["p"], a), 3), []).append(f)
            elif f["type"] == "plane":
                tilted.append(f)
            elif f["type"] == "cyl" and _par(f["axis"], a):
                sides.append(f)  # kesitteki yay/daire: eksen boyunca uzanan yan yüz (ör. profil köşe yuvarlatması)
            else:
                ok = False
                break
        if not ok or not sides:
            continue
        ends = [f for fs in caps.values() for f in fs] + tilted
        pts = [q for f in ends for q in _face_pts(f)]
        if not pts:
            continue
        zs = [_dot(q, a) for q in pts] + list(caps)
        lo, hi = min(zs), max(zs)
        if tilted:
            if len(ends) != 2:
                continue  # her uçta tek düzlem (gönye) olmalı; çentik/oyuk varsa yüz tanımaya bırakılır
            za = [sum(_dot(q, a) for q in _face_pts(f)) / max(1, len(_face_pts(f))) for f in ends]
            if (za[0] - (lo + hi) / 2) * (za[1] - (lo + hi) / 2) >= 0:
                continue
        elif len(caps) != 2:
            continue
        perp = [f for fs in caps.values() for f in fs if f.get("loops")]
        src = perp[:1] if perp else [max(tilted, key=lambda f: len(_face_pts(f)))]
        level = round(_dot(src[0]["p"], a), 3) if perp else lo
        if best is None or hi - lo > best["hi"] - best["lo"]:
            best = {"axis": a, "lo": lo, "hi": hi, "src": src, "level": level, "ends": tilted, "sides": sides,
                    "src_tilted": not perp}
    return best


def _seg2d(seg, u, v, o):
    P = lambda p: [round(_dot(_sub(p, o), u), 4), round(_dot(_sub(p, o), v), 4)]  # noqa: E731
    if seg["t"] == "line":
        return {"t": "line", "p": [P(seg["a"]), P(seg["b"])]}
    if seg["t"] == "arc":
        return {"t": "arc", "c": P(seg["c"]), "p": [P(seg["a"]), P(seg["m"]), P(seg["b"])]}
    raise ValueError(seg["t"])


def section(caps, axis, origin, sides=()) -> list:
    """Uç yüzün döngüleri, kesit düzleminde (u, v) prizma döngülerine (eksen boyunca izdüşüm).
    Eğik uçta köşe yuvarlatmaları elips çıkar: izdüşümü, o kenarın yan silindirinin dairesidir."""
    u, v, _ = frame(axis)
    P = lambda q: [round(_dot(_sub(q, origin), u), 4), round(_dot(_sub(q, origin), v), 4)]  # noqa: E731
    cyls = [(P(f["c"]), f["r"]) for f in sides if f["type"] == "cyl"]
    loops = []
    for f in caps:
        for lp in f.get("loops") or []:
            if len(lp) == 1 and lp[0]["t"] == "circle" and _par(f["n"], axis):
                loops.append({"c": P(lp[0]["c"]), "d": round(2 * lp[0]["r"], 4)})
                continue
            segs = []
            for sg in lp:
                if sg["t"] in ("line", "arc") and (sg["t"] == "line" or _par(f["n"], axis)):
                    segs.append(_seg2d(sg, u, v, origin))
                    continue
                if not all(k in sg for k in ("a", "b", "m")):
                    raise ValueError("kesit kenarı okunamadı")
                a2, b2, m2 = P(sg["a"]), P(sg["b"]), P(sg["m"])
                if math.dist(a2, b2) < 1e-6:  # eğik düzlemde tam delik (elips) -> daire
                    c = next((c for c, r in cyls if abs(math.dist(c, m2) - r) < LTOL), None)
                    if c is None:
                        raise ValueError("eğik uçta delik çözümlenemedi")
                    loops.append({"c": c, "d": round(2 * next(r for c2, r in cyls if c2 == c), 4)})
                    segs = None
                    break
                c = next((c for c, r in cyls if abs(math.dist(c, a2) - r) < LTOL and abs(math.dist(c, b2) - r) < LTOL), None)
                if c is None:
                    raise ValueError("eğik uçtaki eğri bir yan yüze oturmuyor")
                segs.append({"t": "arc", "c": c, "p": [a2, m2, b2]})
            if segs:
                loops.append({"segs": segs})
    return loops


def _polyline(sg) -> list[list[float]]:
    q = sg["p"]
    if sg["t"] != "arc":
        return [list(q[0]), list(q[1])]
    c = sg["c"]
    r = math.dist(c, q[0])
    a0 = math.atan2(q[0][1] - c[1], q[0][0] - c[0])
    a1 = math.atan2(q[2][1] - c[1], q[2][0] - c[0])
    am = math.atan2(q[1][1] - c[1], q[1][0] - c[0])
    sweep = (a1 - a0) % (2 * math.pi)
    if not (0 <= (am - a0) % (2 * math.pi) <= sweep):
        sweep -= 2 * math.pi
    n = max(2, int(abs(sweep) / 0.1))
    return [[c[0] + r * math.cos(a0 + sweep * k / n), c[1] + r * math.sin(a0 + sweep * k / n)] for k in range(n + 1)]


def _chain(segs) -> list[list[float]]:
    """Kenarları uç uca ekleyerek kapalı çokgen noktaları (yönü ters kenarlar çevrilir)."""
    parts = [_polyline(sg) for sg in segs]
    pts = parts.pop(0)
    while parts:
        end = pts[-1]
        k = min(range(len(parts)), key=lambda i: min(math.dist(end, parts[i][0]), math.dist(end, parts[i][-1])))
        q = parts.pop(k)
        if math.dist(end, q[-1]) < math.dist(end, q[0]):
            q = q[::-1]
        pts += q[1:]
    return pts


def _loop_metrics(lp) -> tuple[float, float, list[float]]:
    """(işaretsiz alan, çevre, [umin, vmin, umax, vmax])."""
    if "d" in lp:
        r = lp["d"] / 2
        c = lp["c"]
        return math.pi * r * r, 2 * math.pi * r, [c[0] - r, c[1] - r, c[0] + r, c[1] + r]
    pts = _chain(lp["segs"])
    per = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))) / 2
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    return area, per, [min(xs), min(ys), max(xs), max(ys)]


def section_metrics(loops) -> dict:
    ms = [_loop_metrics(lp) for lp in loops]
    outer = max(range(len(ms)), key=lambda i: ms[i][0])
    area = ms[outer][0] - sum(m[0] for i, m in enumerate(ms) if i != outer)
    per = sum(m[1] for m in ms)
    b = ms[outer][2]
    return {"area": area, "perimeter": per, "w": b[2] - b[0], "h": b[3] - b[1], "loops": len(loops),
            "outer_index": outer, "wall": 2 * area / per if per else 0.0, "box": b}


def _coaxial(dump: dict):
    """Döner parça ekseni: bütün silindirler eş eksenli, düzlemler eksene dik; küçük pah/yuvarlatma (alanın %5'i) hoş görülür."""
    faces = dump["faces"]
    cyls = [f for f in faces if f["type"] == "cyl"]
    if not cyls:
        return None
    a = _norm(cyls[0]["axis"])
    c0 = cyls[0]["c"]
    total = sum(f["area"] for f in faces) or 1.0
    odd = 0.0
    for f in faces:
        if f["type"] == "cyl":
            off = _sub(f["c"], c0)
            dist = math.sqrt(max(0.0, _dot(off, off) - _dot(off, a) ** 2))
            if not _par(f["axis"], a) or dist > LTOL:
                return None
        elif f["type"] == "plane":
            if not _par(f["n"], a):
                return None
        else:
            odd += f["area"]
    return (a, c0) if odd <= 0.05 * total else None


def turned_spec(dump: dict, a, c0) -> dict:
    """Eş eksenli silindirlerden döndürme özelliği: dış çaplar (alttan üste) ve iç delikler; z ekseni = dönme ekseni."""
    outer, inner = [], []
    for f in dump["faces"]:
        if f["type"] != "cyl":
            continue
        zs = [_dot(_sub(q, c0), a) for q in f.get("pts") or []]
        if not zs:
            continue
        z0, z1 = min(zs), max(zs)
        (outer if f.get("outer", True) else inner).append({"d": round(2 * f["r"], 4), "z0": z0, "z1": z1})
    lo = min(q["z0"] for q in outer)
    for q in outer + inner:
        q["z0"], q["z1"] = round(q["z0"] - lo, 4), round(q["z1"] - lo, 4)
    outer.sort(key=lambda q: q["z0"])
    for p, q in zip(outer, outer[1:]):  # pah/yuvarlatma boşlukları: komşu kademeler ortada buluşur
        if q["z0"] > p["z1"]:
            mid = round((p["z1"] + q["z0"]) / 2, 4)
            p["z1"], q["z0"] = mid, mid
    inner.sort(key=lambda q: q["z0"])
    return {"op": "revolve", "axis": "z", "outer": outer, "inner": inner, "_lo": lo}


def _clip(poly, n, c) -> list:
    """Çokgeni n·(q - c) >= 0 yarı düzlemine kırpar (Sutherland-Hodgman, tek kenar)."""
    f = lambda q: n[0] * (q[0] - c[0]) + n[1] * (q[1] - c[1])  # noqa: E731
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        fa, fb = f(a), f(b)
        if fa >= 0:
            out.append(a)
        if (fa >= 0) != (fb >= 0):
            t = fa / (fa - fb)
            out.append([a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])])
    return [[round(x, 4), round(y, 4)] for x, y in out]


def end_cut(f, axis, lo, L, box):
    """Eğik uç düzleminin dışında kalan bölgeyi kesen prizma (uç düzlemi kesitin bir eksenini içermeli)."""
    u, v, w = frame(axis)
    n = [_dot(f["n"], u), _dot(f["n"], v), _dot(f["n"], w)]
    p = [_dot(f["p"], u), _dot(f["p"], v), _dot(f["p"], w) - lo]
    m = 5.0
    if abs(n[1]) < TOL:      # düzlem v yönünü içeriyor: (x, z) kesitinde çizgi, y boyunca kes
        ax, i, rng = "y", 0, (box[1] - m, box[3] + m)
    elif abs(n[0]) < TOL:    # u yönünü içeriyor: (y, z) kesitinde, x boyunca kes
        ax, i, rng = "x", 1, (box[0] - m, box[2] + m)
    else:
        return None
    lo2, hi2 = box[i] - m, box[i + 2] + m
    rect = [[lo2, -m], [hi2, -m], [hi2, L + m], [lo2, L + m]]
    poly = _clip(rect, [n[i], n[2]], [p[i], p[2]])  # normal dışa bakar: dışarıdaki bölge kesilir
    if len(poly) < 3:
        return None
    return {"op": "prism", "mode": "cut", "axis": ax, "loops": [poly], "z0": round(rng[0], 4), "z1": round(rng[1], 4)}


def _tube_name(sm: dict) -> tuple[str, str] | None:
    """Kutu/dikdörtgen/boru profil kütüphane adı ve ölçüsü (ör. ('square tube', '30 x 30 x 2.6'))."""
    w, h, t = sm["w"], sm["h"], sm["wall"]
    if sm["loops"] != 2 or t <= 0:
        return None
    f = lambda x: f"{round(x, 1):g}"  # noqa: E731
    if abs(w - h) < 0.05 and sm.get("round"):
        return "pipe", f"{f(w)} x {round(t, 1):.1f}"
    if abs(w - h) < 0.05:
        return "square tube", f"{f(w)} x {f(h)} x {f(t)}"
    return "rectangular tube", f"{f(max(w, h))} x {f(min(w, h))} x {f(t)}"


def plan(dump: dict) -> dict:
    """Türü ve kurulum planını çıkarır. Dönüş: {"kind", "why", "spec" (build_part), ...}."""
    co = _coaxial(dump)
    ex = extrusion(dump)
    if co and ex and len([f for f in dump["faces"] if f["type"] == "cyl"]) <= 2:
        bb = dump.get("bbox") or [0] * 6
        d = max(2 * f["r"] for f in dump["faces"] if f["type"] == "cyl")
        if ex["hi"] - ex["lo"] >= 3 * d and max(bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]) > 0:
            co = None  # uzun düz boru: döner parça değil profil (boru) olarak kurulur
    if co:
        a, c0 = co
        feat = turned_spec(dump, a, c0)
        lo_t = feat.pop("_lo")
        if feat["outer"]:
            u, v, w = frame(a)
            return {"kind": "turned", "why": "bütün yüzler ortak bir eksen etrafında dönüyor",
                    "spec": {"object": "STEP'ten torna parçası", "features": [feat]},
                    "place": place_from(u, v, w, [c0[i] + lo_t * w[i] for i in range(3)])}
    if not ex:
        return {"kind": "complex", "why": "sabit kesit ya da ortak dönme ekseni bulunamadı"}
    axis, lo, hi = ex["axis"], ex["lo"], ex["hi"]
    L = hi - lo
    origin = [axis[i] * lo for i in range(3)]
    try:
        loops = section(ex["src"], axis, origin, ex["sides"])
    except ValueError as e:
        return {"kind": "complex", "why": str(e)}
    if not loops:
        return {"kind": "complex", "why": "kesit döngüleri okunamadı"}
    sm = section_metrics(loops)
    sm["round"] = all("d" in lp for lp in loops)
    feat = {"op": "prism", "mode": "add", "axis": "z", "loops": loops, "z0": 0.0, "z1": round(L, 4)}
    spec = {"object": "STEP'ten parça", "features": [feat]}
    cuts, box = [], section_metrics(loops)["box"]
    for f in ex["ends"]:
        c = end_cut(f, axis, lo, L, box)
        if c is None:
            return {"kind": "complex", "why": "bileşik açılı (iki eksende eğik) uç kesimi"}
        cuts.append(c)
    spec["features"] += cuts
    span = max(sm["w"], sm["h"])
    thin = sm["wall"] > 0 and sm["wall"] < 0.15 * span
    u, v, w = frame(axis)
    bx = sm["box"]
    cu, cv = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
    base = {"axis": axis, "length": round(L, 3), "section": {k: round(v, 3) if isinstance(v, float) else v
                                                             for k, v in sm.items() if k != "box"}, "spec": spec,
            "place": place_from(u, v, w, [lo * w[i] for i in range(3)]),
            # yapısal eleman: yol SW +X boyunca 0..L, kesit merkezi yolda -> sütunlar (w, u, v)
            "place_weldment": {"M": [list(w), list(u), list(v)],
                               "t": [lo * w[i] + cu * u[i] + cv * v[i] for i in range(3)]}}
    hollow = thin and sm["loops"] >= 2
    if L >= 3 * span or (hollow and L >= 0.5 * span):
        tube = _tube_name(sm) if thin else None
        mitre = f", {len(cuts)} gönye/eğik uç" if cuts else ""
        return {**base, "kind": "profile", "why": f"sabit kesit, boy {L:g} mm{mitre}",
                "weldment": {"profile": tube[0], "size": tube[1]} if tube and not cuts else None,
                "end_cuts": len(cuts)}
    if thin and sm["loops"] == 1 and any(s["t"] == "arc" for s in loops[0].get("segs", [])):
        return {**base, "kind": "sheet", "why": f"her yerde {sm['wall']:.2f} mm kalınlıkta bükümlü kesit",
                "thickness": round(sm["wall"], 3)}
    if L <= 0.1 * span and L <= 12:
        return {**base, "kind": "plate", "why": f"{L:g} mm kalınlığında düz levha", "thickness": round(L, 3)}
    return {**base, "kind": "prismatic", "why": "sabit kesitli parça (kesit uzatılarak kurulur)"}


def place_from(u, v, w, t) -> dict:
    """build_part ile kurulan parçanın (spec x,y,z -> SW (x, z, -y)) kendi koordinatından kaynak gövde koordinatına
    dönüşüm: q = M·s + t. Spec'te x=u, y=v, z=w-lo olduğundan M'nin sütunları (u, w, -v) olur (sağ elli, det=+1)."""
    return {"M": [list(u), list(w), [-c for c in v]], "t": [float(c) for c in t]}


def _mat(cols):
    """Sütun listesinden 3x3 satır matrisi."""
    return [[cols[j][i] for j in range(3)] for i in range(3)]


def compose(comp: list[float] | None, place: dict) -> list[float]:
    """Kaynak bileşenin SW dönüşümü (ArrayData: satır vektör kuralı p' = p·R + T, metre) ile yeni parçanın yerleşimini
    birleştirir; yeni bileşen için ArrayData döner. comp yoksa (tek parça / çok gövdeli parça) birim dönüşüm."""
    M = _mat(place["M"])  # q = M s + t (mm)
    t = place["t"]
    if comp:
        Rr = [comp[0:3], comp[3:6], comp[6:9]]       # satır kuralı: a = q·Rr + T  ->  a = Rr^T q + T
        Rc = [[Rr[j][i] for j in range(3)] for i in range(3)]
        T = [c * 1000.0 for c in comp[9:12]]
        sc = comp[12] if len(comp) > 12 and comp[12] else 1.0
    else:
        Rc, T, sc = [[1, 0, 0], [0, 1, 0], [0, 0, 1]], [0.0, 0.0, 0.0], 1.0
    R = [[sum(Rc[i][k] * M[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    tt = [sum(Rc[i][k] * t[k] for k in range(3)) * sc + T[i] for i in range(3)]
    return [R[j][i] for i in range(3) for j in range(3)] + [c / 1000.0 for c in tt] + [1.0, 0.0, 0.0, 0.0]


def apply(arr: list[float], p) -> list[float]:
    """ArrayData dönüşümünü bir noktaya (mm) uygular (test ve konum doğrulaması için)."""
    R = [arr[0:3], arr[3:6], arr[6:9]]
    return [sum(p[k] * R[k][j] for k in range(3)) + arr[9 + j] * 1000.0 for j in range(3)]


def spec_key(p: dict) -> str:
    """Aynı planı veren gövdeler tek parça dosyası olur (montajda aynı parçalar tek SLDPRT)."""
    import json
    return json.dumps([p.get("kind"), p.get("weldment"), p.get("spec")], sort_keys=True, default=str)


KIND_TR = {"turned": "torna parçası (döndürme)", "profile": "profil (kaynaklı yapı / yapısal eleman)",
           "sheet": "sac (bükümlü)", "plate": "düz sac/levha", "prismatic": "prizmatik parça (uzatma)",
           "complex": "karmaşık parça (yüz tanıma)"}


def report(r: dict) -> str:
    """rebuild_from_step sonucunun kullanıcıya özeti."""
    if not r.get("ok"):
        return "STEP'ten model kurulamadı: " + str(r.get("error", ""))
    lines = [f"Parça türü: {r.get('kind_tr') or KIND_TR.get(r.get('kind'), r.get('kind'))} ({r.get('why', '')})",
             f"Kurulum: {r.get('method', '')}"]
    v0, v1, d = r.get("volume_original_mm3"), r.get("volume_new_mm3"), r.get("volume_diff_pct")
    if v0 and v1 is not None and d is not None:
        ok = "tutuyor" if abs(d) <= 0.5 else "FARKLI, kontrol edin"
        lines.append(f"Hacim: orijinal {v0 / 1000:.2f} cm³, yeni {v1 / 1000:.2f} cm³, fark %{d:+.2f} ({ok})")
    lines += [f"Not: {n}" for n in r.get("notes") or []]
    if r.get("saved_as"):
        lines.append(f"Kaydedildi: {r['saved_as']}")
    return "\n".join(lines)


def assembly_report(r: dict) -> str:
    """rebuild_assembly sonucunun kullanıcıya özeti."""
    if not r.get("ok"):
        return "Montaj parametrik kurulamadı: " + str(r.get("error", ""))
    lines = [f"{r.get('instances', 0)} gövde/bileşen bulundu, {r.get('unique', 0)} benzersiz parça kuruldu."]
    kinds = r.get("kinds") or {}
    if kinds:
        lines.append("Türler: " + ", ".join(f"{KIND_TR.get(k, k).split(' (')[0]} {n}" for k, n in kinds.items()))
    if r.get("volume_original_mm3"):
        d = r.get("volume_diff_pct")
        lines.append(f"Toplam hacim: orijinal {r['volume_original_mm3'] / 1000:.1f} cm³, yeni {r.get('volume_new_mm3', 0) / 1000:.1f} cm³"
                     + (f", fark %{d:+.2f}" if d is not None else ""))
    if r.get("misplaced"):
        lines.append("Konumu tutmayan bileşenler: " + ", ".join(r["misplaced"][:10]))
    lines += [f"Not: {n}" for n in (r.get("notes") or [])[:12]]
    if r.get("saved_as"):
        lines.append(f"Montaj: {r['saved_as']}")
    return "\n".join(lines)

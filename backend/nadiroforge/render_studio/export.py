"""SolidWorks'teki modeli render için dışa aktarır: üçgen ağ (OBJ) + görünümler (JSON) + kamera.

Renk ve malzeme SolidWorks'te seçilir; burada okunur ve aynen taşınır (tek iş akışı):
- SolidWorks 2025x+ görünümleri DSPBR'dir: Albedo (BGR), Metallic, Roughness, Transparency, IOR, SubType.
- Öncelik: yüz > unsur > gövde > parça (bileşen görünümü montajda en üsttedir).
- Koordinatlar: SolidWorks Y yukarı, metre -> Blender Z yukarı, metre: (x, y, z) -> (x, -z, y).
"""
from __future__ import annotations

import contextlib
import json
import logging
import math
from pathlib import Path

log = logging.getLogger("nadiroforge.render")

DEFAULT_LOOK = {"name": "varsayılan", "color": [0.78, 0.78, 0.8], "metallic": 0.0, "roughness": 0.45,
                "transparency": 0.0, "ior": 1.5, "subtype": "plastic"}


def bgr_to_rgb(v: int) -> list[float]:
    v = int(v or 0)
    return [round((v & 255) / 255, 4), round(((v >> 8) & 255) / 255, 4), round(((v >> 16) & 255) / 255, 4)]


def to_blender(p) -> tuple[float, float, float]:
    return (p[0], -p[2], p[1])


def look_from_dspbr(name: str, d: dict) -> dict:
    """DSPBR alanlarından sade görünüm sözlüğü."""
    return {"name": name, "color": bgr_to_rgb(d.get("Albedo", 0xC8C8C8)),
            "metallic": float(d.get("Metallic", 0) or 0), "roughness": float(d.get("Roughness", 0.5) or 0),
            "transparency": float(d.get("Transparency", 0) or 0), "ior": float(d.get("IndexOfRefraction", 1.5) or 1.5),
            "subtype": str(d.get("SubType") or "")}


def look_from_legacy(name: str, mpv) -> dict:
    """Eski MaterialPropertyValues [r,g,b, ambient, diffuse, specular, shininess, transparency, emission]."""
    v = list(mpv or [])
    if len(v) < 3:
        return dict(DEFAULT_LOOK)
    rough = 1 - float(v[6]) if len(v) > 6 else 0.5
    return {"name": name, "color": [round(float(x), 4) for x in v[:3]], "metallic": 0.0,
            "roughness": round(min(1, max(0.05, rough)), 3), "transparency": float(v[7]) if len(v) > 7 else 0.0,
            "ior": 1.5, "subtype": ""}


def look_key(look: dict) -> str:
    c = look["color"]
    return (f"{Path(look['name']).stem}_{int(c[0] * 255):02x}{int(c[1] * 255):02x}{int(c[2] * 255):02x}"
            f"_m{look['metallic']:.2f}_r{look['roughness']:.2f}_t{look['transparency']:.2f}").replace(" ", "_")


def write_obj(path: Path, groups: list[dict]) -> dict:
    """groups: [{"material": key, "tris": [(p0,p1,p2), ...], "norms": [(n0,n1,n2), ...] ya da None}] (Blender koord.)."""
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    nv = nn = 0
    with open(path, "w", encoding="utf-8") as f:
        f.write("# NadiroForge render export\n")
        last = None
        for gi, g in enumerate(groups):
            obj = g.get("object") or f"part_{gi}"
            if obj != last:
                f.write(f"o {obj}\n")
                last = obj
            f.write(f"usemtl {g['material']}\n")
            for k, tri in enumerate(g["tris"]):
                for p in tri:
                    f.write(f"v {p[0]:.6f} {p[1]:.6f} {p[2]:.6f}\n")
                    for i in range(3):
                        lo[i], hi[i] = min(lo[i], p[i]), max(hi[i], p[i])
                ns = g.get("norms")
                if ns:
                    for n in ns[k]:
                        f.write(f"vn {n[0]:.5f} {n[1]:.5f} {n[2]:.5f}\n")
                    f.write(f"f {nv + 1}//{nn + 1} {nv + 2}//{nn + 2} {nv + 3}//{nn + 3}\n")
                    nn += 3
                else:
                    f.write(f"f {nv + 1} {nv + 2} {nv + 3}\n")
                nv += 3
    if nv == 0:
        raise ValueError("dışa aktarılacak yüzey yok")
    return {"triangles": nv // 3, "bbox_min": lo, "bbox_max": hi}


def camera_from_orientation(arr) -> dict:
    """ModelView.Orientation3 dizisi -> Blender'da bakış yönü (kameraya doğru) ve yukarı vektörü.
    Dönüşüm matrisinin sütunları görünüşün sağ, yukarı ve izleyiciye doğru eksenleridir (model koordinatında)."""
    a = list(arr)[:9]
    up = (a[1], a[4], a[7])
    toward = (a[2], a[5], a[8])
    return {"toward": list(to_blender(toward)), "up": list(to_blender(up))}


def frame_from_samples(o, ex, ey, ez, w: float, h: float, up_hint) -> dict | None:
    """Ekran kadrajı: model başlangıcı ve birim eksenlerin ekran (piksel) izdüşümlerinden görünür dikdörtgen.
    Dönüş (SolidWorks koordinatında): görünür alanın merkez noktası (bakış düzleminde), sağ ve yukarı yönleri,
    metre cinsinden genişlik ve yükseklik. Ölçek tutarsızsa None (otomatik sığdırmaya dönülür)."""
    rows = [[ex[i] - o[i], ey[i] - o[i], ez[i] - o[i]] for i in (0, 1)]
    kx, ky = (math.sqrt(sum(v * v for v in r)) for r in rows)
    if w <= 0 or h <= 0 or kx < 1e-9 or ky < 1e-9 or abs(kx - ky) / max(kx, ky) > 0.05:
        return None
    right = [v / kx for v in rows[0]]
    up = [v / ky for v in rows[1]]
    if abs(sum(a * b for a, b in zip(right, up))) > 0.05:
        return None
    s = 1.0 if sum(a * b for a, b in zip(up, up_hint)) >= 0 else -1.0  # ekran y'si aşağı doğruysa ters
    up = [v * s for v in up]
    u = (w / 2 - o[0]) / kx
    v = (h / 2 - o[1]) / (s * ky)
    center = [u * a + v * b for a, b in zip(right, up)]
    return {"center": center, "right": right, "up": up, "width": w / kx, "height": h / ky}


def frame_to_blender(fr: dict, toward_sw) -> dict:
    return {"center": list(to_blender(fr["center"])), "toward": list(to_blender(toward_sw)),
            "width": fr["width"], "height": fr["height"]}


def _screen_frame(app, mv, up_sw) -> dict | None:
    """SolidWorks penceresindeki yakınlaştırma ve kaydırma: modelden ekrana dönüşümle görünür alanı ölçer."""
    from ..sw_tools import qi
    mu = app.GetMathUtility()
    xf = mv.Transform

    def scr(p):
        pt = qi(mu.CreatePoint(list(map(float, p))), "IMathPoint")
        return list(qi(pt.MultiplyTransform(xf), "IMathPoint").ArrayData)[:2]

    o, ex, ey, ez = scr((0, 0, 0)), scr((1, 0, 0)), scr((0, 1, 0)), scr((0, 0, 1))
    return frame_from_samples(o, ex, ey, ez, float(mv.FrameWidth), float(mv.FrameHeight), up_sw)


def write_job(path: Path, job: dict) -> None:
    path.write_text(json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8")


# ----------------------------------------------------------------------------------- SolidWorks tarafı (COM)
def _dspbr_dict(rm) -> dict:
    from ..sw_tools import qi
    out = {}
    with contextlib.suppress(Exception):
        ds = qi(rm.GetDSPBRMaterial(), "IDSPBRMaterial")
        for k in ("Albedo", "Metallic", "Roughness", "Transparency", "IndexOfRefraction", "SubType"):
            with contextlib.suppress(Exception):
                out[k] = getattr(ds, k)
    if "Albedo" not in out:
        with contextlib.suppress(Exception):
            out["Albedo"] = rm.PrimaryColor
            out["Roughness"] = rm.Roughness
            out["Transparency"] = rm.Transparency
    return out


def _rm_entities(doc) -> list[tuple[dict, list]]:
    """Belgedeki görünümler ve uygulandıkları varlıklar."""
    import pythoncom
    from win32com.client import VARIANT

    from ..sw_tools import qi
    res = []
    none = VARIANT(pythoncom.VT_DISPATCH, None)
    for r in doc.Extension.GetRenderMaterials2(2, none) or ():
        rm = qi(r, "IRenderMaterial")
        try:
            name = Path(rm.FileName or "").stem or "görünüm"
        except Exception:  # noqa: BLE001
            name = "görünüm"
        look = look_from_dspbr(name, _dspbr_dict(rm))
        ents = []
        with contextlib.suppress(Exception):
            ents = list(rm.GetEntities() or ())
        res.append((look, ents))
    return res


def _faces_of(ent) -> tuple[int, list]:
    """Varlık -> (öncelik, yüzler). Öncelik: parça 0, gövde 1, unsur 2, yüz 3."""
    from ..sw_tools import qi
    for iface, prio in (("IFace2", 3), ("IFeature", 2), ("IBody2", 1)):
        try:
            o = qi(ent, iface)
            if iface == "IFace2":
                o.GetArea()
                return prio, [o]
            if iface == "IFeature":
                o.GetTypeName2()
                return prio, [qi(f, "IFace2") for f in (o.GetFaces() or ())]
            return prio, [qi(f, "IFace2") for f in (o.GetFaces() or ())]
        except Exception:  # noqa: BLE001
            continue
    return 0, []


def _face_key(doc, face):
    try:
        return tuple(doc.Extension.GetPersistReference3(face) or ())
    except Exception:  # noqa: BLE001
        return id(face)


def _material_name(doc) -> str:
    from ..sw_tools import qi
    with contextlib.suppress(Exception):
        r = qi(doc, "IPartDoc").GetMaterialPropertyName2("", "")
        name = r[0] if isinstance(r, tuple) else r
        return str(name or "")
    return ""


def _part_groups(doc, xform=None, base_look: dict | None = None, owner: str = "", label: str = "",
                 by_body: bool = False) -> tuple[list[dict], list[dict]]:
    """Bir parça belgesinin yüzlerini sahibine (bileşen ya da gövde) ve görünümüne göre gruplar.
    Dönüş: (gruplar [{owner, look, tris}], sahipler [{id, label, material, look}]). xform: bileşen dönüşümü."""
    from ..sw_tools import qi
    try:
        doc_look = {**look_from_legacy(doc.GetTitle(), doc.MaterialPropertyValues), "source": "default"}
    except Exception:  # noqa: BLE001
        doc_look = {**DEFAULT_LOOK, "source": "default"}
    assign: dict = {}  # yüz anahtarı -> (öncelik, görünüm)
    for look, ents in _rm_entities(doc):
        for e in ents:
            prio, faces = _faces_of(e)
            if prio == 0:  # parça düzeyi
                doc_look = look
                continue
            for f in faces:
                k = _face_key(doc, f)
                if k not in assign or assign[k][0] <= prio:
                    assign[k] = (prio, look)
    if base_look:  # montajda bileşene verilen görünüm parçanın kendi görünümlerini ezer
        doc_look, assign = base_look, {}
    material = _material_name(doc)
    groups: dict[tuple, dict] = {}
    owners: dict[str, dict] = {}
    bodies = [qi(b, "IBody2") for b in (qi(doc, "IPartDoc").GetBodies2(0, True) or ())]
    for bi, body in enumerate(bodies):
        oid, olabel = owner, label
        if by_body and len(bodies) > 1:
            bname = str(body.Name or f"Gövde {bi + 1}")
            oid, olabel = f"body:{bname}", bname
        owners.setdefault(oid, {"id": oid, "label": olabel, "material": material, "look": doc_look})
        for face in (qi(x, "IFace2") for x in (body.GetFaces() or ())):
            tri = face.GetTessTriangles(True) or ()
            if len(tri) < 9:
                continue
            nrm = face.GetTessNorms() or ()
            look = assign.get(_face_key(doc, face), (0, doc_look))[1]
            g = groups.setdefault((oid, look_key(look)), {"owner": oid, "look": look, "tris": [], "norms": []})
            for i in range(0, len(tri) - 8, 9):
                g["tris"].append(tuple(_xf(xform, tri[i + j:i + j + 3]) for j in (0, 3, 6)))
                if len(nrm) >= i + 9:
                    g["norms"].append(tuple(_xr(xform, nrm[i + j:i + j + 3]) for j in (0, 3, 6)))
    for g in groups.values():
        if len(g["norms"]) != len(g["tris"]):
            g["norms"] = None
    return list(groups.values()), list(owners.values())


def _xf(t, p):
    if t is None:
        return tuple(p)
    s = t[12] if len(t) > 12 and t[12] else 1.0
    return tuple(s * (p[0] * t[j] + p[1] * t[3 + j] + p[2] * t[6 + j]) + t[9 + j] for j in range(3))


def _xr(t, v):
    if t is None:
        return tuple(v)
    return tuple(v[0] * t[j] + v[1] * t[3 + j] + v[2] * t[6 + j] for j in range(3))


# ---------------------------------------------------------------- hassas yüzey ağı (STL ile)
# SolidWorks ekrandaki kaba ağı verir (silindirler köşeli görünür). Hassas ağ için belge STL olarak, sapma ve açı
# toleransı küçültülerek kopya kaydedilir; kullanıcının STL ayarları sonra geri yüklenir. Her hassas üçgen, en yakın
# kaba üçgenin sahibine/görünümüne atanır (yüz bazlı renkler korunur).
_STL_PREFS_INT = {78: 3, 211: 2}  # kalite = özel, birim = metre
_STL_PREFS_TOG = {69: True, 70: False, 71: True, 72: True, 73: False, 191: False}  # ikili, bilgi yok, pozitife taşıma yok, tek dosya


def _fine_stl(sw, doc, target: Path, size: float) -> bool:
    keep_i = {k: sw.GetUserPreferenceIntegerValue(k) for k in _STL_PREFS_INT}
    keep_t = {k: sw.GetUserPreferenceToggle(k) for k in _STL_PREFS_TOG}
    keep_d = {2: sw.GetUserPreferenceDoubleValue(2), 3: sw.GetUserPreferenceDoubleValue(3)}
    try:
        for k, v in _STL_PREFS_INT.items():
            sw.SetUserPreferenceIntegerValue(k, v)
        for k, v in _STL_PREFS_TOG.items():
            sw.SetUserPreferenceToggle(k, v)
        sw.SetUserPreferenceDoubleValue(2, max(5e-6, min(2e-4, size * 1.2e-4)))  # kiriş sapması (m)
        sw.SetUserPreferenceDoubleValue(3, 0.06)  # ~3.4 derece
        if target.exists():
            target.unlink()
        doc.SaveAs3(str(target), 0, 2 | 1)
        return target.exists() and target.stat().st_size > 84
    finally:
        for k, v in keep_i.items():
            sw.SetUserPreferenceIntegerValue(k, v)
        for k, v in keep_t.items():
            sw.SetUserPreferenceToggle(k, v)
        for k, v in keep_d.items():
            sw.SetUserPreferenceDoubleValue(k, v)


def read_stl(path: Path):
    """İkili STL -> (N,3,3) float64 (dosyadaki koordinatlar)."""
    import numpy as np
    data = path.read_bytes()
    n = int.from_bytes(data[80:84], "little")
    rec = np.frombuffer(data, dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")], count=n, offset=84)
    return rec["v"].astype("float64")


def _samples(t, step: float):
    """Kaba üçgenlerin yüzeyine yayılmış örnek noktalar (uzun üçgenler daha sık örneklenir)."""
    import numpy as np
    edges = np.max(np.linalg.norm(t - np.roll(t, 1, axis=1), axis=2), axis=1)
    n_per = np.clip(np.ceil(edges / step).astype(int), 1, 24)
    pts, idx = [], []
    for n in np.unique(n_per):
        sel = np.nonzero(n_per == n)[0]
        bary = [(i / n, j / n) for i in range(n + 1) for j in range(n + 1 - i)]
        if n == 1:
            bary = [(1 / 3, 1 / 3)] + [(0.6 * a + 0.2 * (1 - a), 0.6 * b + 0.2 * (1 - b)) for a, b in bary]
        for u, v in bary:
            pts.append(t[sel, 0] * (1 - u - v) + t[sel, 1] * u + t[sel, 2] * v)
            idx.append(sel)
    return np.concatenate(pts), np.concatenate(idx)


def _unit_normals(t):
    import numpy as np
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)


def map_fine(fine, groups: list[dict], size: float):
    """Hassas üçgenleri en yakın kaba gruba atar. Dönüş: (grup başına hassas üçgen listesi, eşleşmeyen oran).
    Yön de bakılır: mil ile deliği gibi çakışan yüzeylerin normalleri terstir, yanlış parçaya geçmez.
    Uzaktaki üçgenler (gizli bileşen gibi) atılır."""
    import numpy as np
    from scipy.spatial import cKDTree
    step = max(size * 0.01, 1e-4)
    pts, lab, nrm = [], [], []
    for gi, g in enumerate(groups):
        t = np.asarray(g["tris"], dtype="float64")
        if not len(t):
            continue
        p, idx = _samples(t, step)
        pts.append(p)
        lab.append(np.full(len(p), gi))
        nrm.append(_unit_normals(t)[idx])
    tree = cKDTree(np.concatenate(pts))
    labels, normals = np.concatenate(lab), np.concatenate(nrm)
    fn = _unit_normals(fine)
    k = min(8, len(labels))
    reach = max(step * 2.5, size * 0.01)

    def vote(points):
        d, i = tree.query(points, k=k)
        d, i = d.reshape(len(points), k), i.reshape(len(points), k)
        agree = np.einsum("nkj,nj->nk", normals[i], fn) > 0.3
        agree &= d <= d[:, :1] + step  # aynı yerdeki adaylar arasında yönü tutan
        first = np.where(agree.any(axis=1), agree.argmax(axis=1), 0)
        rows = np.arange(len(points))
        return labels[i[rows, first]], d[:, 0]

    cen = fine.mean(axis=1)
    l0, d0 = vote(cen)
    if len(groups) > 1:
        votes = np.stack([l0] + [vote(cen * 0.5 + fine[:, j] * 0.5)[0] for j in range(3)], axis=1)
        best = np.array([np.bincount(r).argmax() for r in votes])
    else:
        best = l0
    ok = d0 <= reach
    out = [fine[(best == gi) & ok] for gi in range(len(groups))]
    return out, float(1 - ok.mean()) if len(ok) else 1.0


def export_active(bridge, out_dir: Path, fine: bool = True) -> dict:
    """Aktif parça/montajı OBJ + görünümler + ekrandaki kamera olarak dışa aktarır (COM iş parçacığında)."""
    from ..sw_tools import SwError, m, qi
    out_dir.mkdir(parents=True, exist_ok=True)
    stl = out_dir / "fine.stl"

    def work():
        doc = bridge._doc(None)
        kind = m(doc, "GetType")
        groups, owners = [], []
        title = str(doc.GetTitle() or "model")
        if kind == 1:
            groups, owners = _part_groups(doc, owner="part", label=Path(title).stem, by_body=True)
            for o in owners:
                o["file"] = str(m(doc, "GetPathName") or "")
        elif kind == 2:
            asm = qi(doc, "IAssemblyDoc")
            with contextlib.suppress(Exception):
                asm.ResolveAllLightWeightComponents(False)  # hafif bileşenlerin yüzeyleri okunabilsin
            comp_looks = {}
            for look, ents in _rm_entities(doc):
                for e in ents:
                    with contextlib.suppress(Exception):
                        comp_looks[qi(e, "IComponent2").Name2] = look
            for c in (qi(x, "IComponent2") for x in (asm.GetComponents(False) or ())):
                try:
                    if c.IsSuppressed() or c.IsHidden(True):
                        continue
                    md = c.GetModelDoc2()
                    if md is None or m(md, "GetType") != 1:
                        continue
                    name = str(c.Name2)
                    t = list(qi(c.Transform2, "IMathTransform").ArrayData) if c.Transform2 is not None else None
                    g, ow = _part_groups(qi(md, "IModelDoc2"), t, comp_looks.get(name), owner=name,
                                         label=name.split("/")[-1])
                    for o in ow:
                        o["file"] = str(c.GetPathName() or "")
                    groups += g
                    owners += ow
                except Exception as e:  # noqa: BLE001
                    log.warning("bileşen atlandı: %s", e)
        else:
            raise SwError("Render için bir parça ya da montaj açın (teknik resim değil).")
        if not groups:
            raise SwError("Modelde görünür yüzey bulunamadı (bileşenler gizli ya da bastırılmış olabilir).")
        pts = [p for g in groups for tri in g["tris"] for p in tri]
        lo = [min(p[i] for p in pts) for i in range(3)]
        hi = [max(p[i] for p in pts) for i in range(3)]
        size = math.dist(lo, hi)
        got_fine = False
        if fine:
            try:
                got_fine = _fine_stl(bridge._app(), doc, stl, size)
            except Exception as e:  # noqa: BLE001
                log.warning("hassas ağ alınamadı: %s", e)
        mv = doc.ActiveView
        arr = list(qi(mv.Orientation3, "IMathTransform").ArrayData)
        cam = camera_from_orientation(arr)
        with contextlib.suppress(Exception):
            cam["perspective"] = bool(mv.HasPerspective)
        try:  # ekrandaki yakınlaştırma/kaydırma (kadraj); okunamazsa model kadraja sığdırılır
            fr = _screen_frame(bridge._app(), mv, (arr[1], arr[4], arr[7]))
            if fr:
                cam["frame"] = frame_to_blender(fr, (arr[2], arr[5], arr[8]))
        except Exception as e:  # noqa: BLE001
            log.warning("ekran kadrajı okunamadı: %s", e)
        return groups, owners, cam, title, size, got_fine

    groups, owners, cam, title, size, got_fine = bridge.call(work, timeout=900)
    mesh = "coarse"
    fine_tris = None
    if got_fine:
        try:
            fine_arr = read_stl(stl)
            mapped, lost = map_fine(fine_arr, groups, size)
            if lost < 0.05 and len(fine_arr) >= sum(len(g["tris"]) for g in groups) * 0.8:
                fine_tris, mesh = mapped, "fine"
            else:
                log.warning("hassas ağ eşleşmedi (%.0f%% dışarıda), kaba ağ kullanılıyor", lost * 100)
        except Exception as e:  # noqa: BLE001
            log.warning("hassas ağ okunamadı: %s", e)
    out_groups, looks, gmeta = [], {}, {}
    oid_index = {o["id"]: i for i, o in enumerate(owners)}
    for gi, g in enumerate(groups):
        key = f"m{gi}"
        tris = fine_tris[gi].tolist() if fine_tris is not None else g["tris"]
        if not len(tris):
            continue
        out_groups.append({"object": f"o{oid_index.get(g['owner'], 0)}", "material": key,
                           "tris": [tuple(to_blender(p) for p in t) for t in tris],
                           "norms": None if fine_tris is not None or not g["norms"]
                           else [tuple(to_blender(n) for n in ns) for ns in g["norms"]]})
        looks[key] = g["look"]
        gmeta[key] = g["owner"]
    info = write_obj(out_dir / "model.obj", out_groups)
    (out_dir / "looks.json").write_text(json.dumps({"looks": looks, "owners": owners, "groups": gmeta},
                                                   ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return {"ok": True, "title": title, "obj": str(out_dir / "model.obj"), "looks": looks, "owners": owners,
            "groups": gmeta, "sw_camera": cam, "mesh": mesh, **info}


def list_owners(bridge) -> dict:
    """Render sekmesindeki liste için: parçanın gövdeleri ya da montajın bileşenleri, SolidWorks görünüm ve malzemesiyle.
    Ağ okunmaz (hızlı)."""
    from ..sw_tools import SwError, m, qi

    def look_of(doc, base=None):
        if base:
            return base
        look = None
        with contextlib.suppress(Exception):
            look = {**look_from_legacy(doc.GetTitle(), doc.MaterialPropertyValues), "source": "default"}
        for lk, ents in _rm_entities(doc):
            for e in ents:
                if _faces_of(e)[0] == 0:
                    look = lk
        return look or {**DEFAULT_LOOK, "source": "default"}

    def work():
        doc = bridge._doc(None)
        kind = m(doc, "GetType")
        title = str(doc.GetTitle() or "model")
        items = []
        if kind == 1:
            bodies = [qi(b, "IBody2") for b in (qi(doc, "IPartDoc").GetBodies2(0, True) or ())]
            base = {"material": _material_name(doc), "look": look_of(doc), "file": str(m(doc, "GetPathName") or "")}
            if len(bodies) > 1:
                items = [{"id": f"body:{b.Name}", "label": str(b.Name), **base} for b in bodies]
            else:
                items = [{"id": "part", "label": Path(title).stem, **base}]
        elif kind == 2:
            asm = qi(doc, "IAssemblyDoc")
            with contextlib.suppress(Exception):  # hafif bileşenlerin modeli yoktur
                asm.ResolveAllLightWeightComponents(False)
            comp_looks = {}
            for look, ents in _rm_entities(doc):
                for e in ents:
                    with contextlib.suppress(Exception):
                        comp_looks[qi(e, "IComponent2").Name2] = look
            for c in (qi(x, "IComponent2") for x in (asm.GetComponents(False) or ())):
                hidden = False
                with contextlib.suppress(Exception):
                    hidden = bool(c.IsSuppressed() or c.IsHidden(True))
                if hidden:
                    continue
                with contextlib.suppress(Exception):
                    md = c.GetModelDoc2()
                    path = str(c.GetPathName() or "")
                    if not path.lower().endswith(".sldprt"):
                        continue
                    name = str(c.Name2)
                    md = qi(md, "IModelDoc2") if md is not None else None
                    items.append({"id": name, "label": name.split("/")[-1], "file": path,
                                  "material": _material_name(md) if md is not None else "",
                                  "look": look_of(md, comp_looks.get(name)) if md is not None
                                  else {**DEFAULT_LOOK, "source": "default"}})
        else:
            raise SwError("Bir parça ya da montaj açın.")
        return {"title": title, "kind": "part" if kind == 1 else "assembly", "path": str(m(doc, "GetPathName") or ""),
                "items": items}
    return bridge.call(work, timeout=120)


def selected_owner(bridge) -> dict:
    """SolidWorks'te seçili bileşen/gövde/yüz -> sahip kimliği (Render listesinde o satırı seçmek için)."""
    from ..sw_tools import m, qi

    def work():
        doc = bridge._doc(None)
        sm = doc.SelectionManager
        n = sm.GetSelectedObjectCount2(-1)
        for i in range(1, n + 1):
            with contextlib.suppress(Exception):
                comp = sm.GetSelectedObjectsComponent4(i, -1)
                if comp is not None:
                    return {"id": str(qi(comp, "IComponent2").Name2)}
            if m(doc, "GetType") == 1:
                obj = sm.GetSelectedObject6(i, -1)
                with contextlib.suppress(Exception):
                    body = qi(obj, "IFace2").GetBody()
                    return {"id": f"body:{qi(body, 'IBody2').Name}", "single": "part"}
                with contextlib.suppress(Exception):
                    return {"id": f"body:{qi(obj, 'IBody2').Name}", "single": "part"}
        return {"id": None}
    return bridge.call(work, timeout=30)

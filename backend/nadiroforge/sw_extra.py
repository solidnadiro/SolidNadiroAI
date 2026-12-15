"""Montaj, STEP -> parametrik katı (FeatureWorks), proje ağacı, BOM, teknik resim, kütle, çakışma.

SwBridge'e `install()` ile eklenir (araç metotları `t_*`). Tüm metotlar SwBridge'in COM iş parçacığında çalışır.
"""
from __future__ import annotations

import contextlib
import csv
import json
import math
import os
import re
import time
from pathlib import Path
from typing import Any

from . import paths

COLORS = {"gri": (0.6, 0.6, 0.62), "grey": (0.6, 0.6, 0.62), "gray": (0.6, 0.6, 0.62), "gümüş": (0.75, 0.75, 0.78),
          "mavi": (0.1, 0.35, 0.85), "blue": (0.1, 0.35, 0.85), "lacivert": (0.05, 0.12, 0.4),
          "kırmızı": (0.85, 0.12, 0.12), "red": (0.85, 0.12, 0.12), "yeşil": (0.15, 0.65, 0.25), "green": (0.15, 0.65, 0.25),
          "sarı": (0.95, 0.8, 0.1), "yellow": (0.95, 0.8, 0.1), "turuncu": (1.0, 0.5, 0.05), "orange": (1.0, 0.5, 0.05),
          "siyah": (0.08, 0.08, 0.08), "black": (0.08, 0.08, 0.08), "beyaz": (0.95, 0.95, 0.95), "white": (0.95, 0.95, 0.95),
          "mor": (0.5, 0.2, 0.7), "purple": (0.5, 0.2, 0.7), "kahverengi": (0.45, 0.28, 0.12), "brown": (0.45, 0.28, 0.12),
          "pembe": (0.95, 0.45, 0.65), "bronz": (0.7, 0.45, 0.2), "bakır": (0.72, 0.4, 0.2), "altın": (0.85, 0.68, 0.2),
          "antrasit": (0.22, 0.24, 0.26), "krom": (0.82, 0.83, 0.86), "turkuaz": (0.1, 0.7, 0.7)}


def color_rgb(color) -> tuple[float, float, float]:
    if isinstance(color, (list, tuple)) and len(color) >= 3:
        v = [float(x) for x in color[:3]]
        return tuple(x / 255 if max(v) > 1 else x for x in v)  # type: ignore[return-value]
    c = str(color or "").strip().lower()
    if re.fullmatch(r"#?[0-9a-f]{6}", c):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]
    for k, v in COLORS.items():
        if k in c:
            return v
    raise SwError(f"Renk tanınmadı: {color} (ör. mavi, kırmızı, #3366cc)")


def _apply_color(doc, color, sw=None) -> list[float]:
    """Belge (parça) rengini ayarlar. SolidWorks 2027 (3DEXPERIENCE) görünümü DSPBR malzemesinin Albedo rengiyle
    çiziyor; eski MaterialPropertyValues yalnız ışık katsayılarını değiştiriyor, rengi değil. Bu yüzden önce eski
    görünümler kaldırılır, sonra color.p2m tabanlı yeni görünüm Albedo (BGR tamsayı) ile parçaya eklenir."""
    import pythoncom
    from win32com.client import VARIANT
    r, g, b = color_rgb(color)
    bgr = int(r * 255) | (int(g * 255) << 8) | (int(b * 255) << 16)
    ext = doc.Extension
    none = VARIANT(pythoncom.VT_DISPATCH, None)
    for old in ext.GetRenderMaterials2(2, none) or ():
        with contextlib.suppress(Exception):
            qi(old, "IRenderMaterial").RemoveAllEntities()
    with contextlib.suppress(Exception):
        ext.RemoveMaterialProperty(2, none)
    exe = ""
    with contextlib.suppress(Exception):
        exe = sw.GetExecutablePath() if sw is not None else ""
    p2m = Path(exe or r"C:\Program Files\Dassault Systemes\SOLIDWORKS Apps 2027\SOLIDWORKS") / "data/graphics/materials/color.p2m"
    ok = False
    if p2m.exists():
        rm = qi(ext.CreateRenderMaterial(str(p2m)), "IRenderMaterial")
        with contextlib.suppress(Exception):
            qi(rm.GetDSPBRMaterial(), "IDSPBRMaterial").Albedo = bgr
        rm.PrimaryColor = bgr
        ok = bool(rm.AddEntity(doc)) and bool((ext.AddDisplayStateSpecificRenderMaterial(rm, 1, none) or [False])[0])
    if not ok:  # eski sürümler
        doc.MaterialPropertyValues = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [r, g, b, 1.0, 1.0, 0.5, 0.4, 0.0, 0.0])
    with contextlib.suppress(Exception):
        doc.GraphicsRedraw2()
    return [round(r, 3), round(g, 3), round(b, 3)]


MATERIAL_ALIAS = {"steel": "AISI 1020", "çelik": "AISI 1020", "celik": "AISI 1020", "st37": "AISI 1020",
                  "s235": "AISI 1020", "stainless": "AISI 304", "stainless steel": "AISI 304", "paslanmaz": "AISI 304",
                  "aluminum": "6061 Alaşımı", "aluminium": "6061 Alaşımı", "alüminyum": "6061 Alaşımı",
                  "aluminyum": "6061 Alaşımı"}

_STD = {"bolt": "bolt", "civata": "bolt", "cıvata": "bolt", "nut": "nut", "somun": "nut", "washer": "washer",
        "pul": "washer", "bearing": "bearing", "rulman": "bearing", "flange": "flange", "flanş": "flange", "flans": "flange"}


TABLE_KEYS = ("length_mm", "width_mm", "height_mm", "profile_size", "profile", "top_thickness_mm", "top_flange_mm",
              "stretcher", "stretcher_height_mm", "leg_inset_mm", "frame_color", "top_color")  # install() yalnız metot kopyalar


def _letters(n: int) -> list[str]:
    abc = [chr(c) for c in range(ord("A"), ord("Z") + 1)]
    return [abc[i % 26] + (str(i // 26) if i >= 26 else "") for i in range(n)]


def dim_kind(name: str) -> str:
    """Model ölçüsünün türü adından: 'R' yarıçap (yay), 'Ø' çap (daire/delik), '' doğrusal."""
    n = name.split("@", 1)[0].lower()
    if n.startswith("yay"):
        return "R"
    if "cap" in n or "çap" in n:
        return "Ø"
    return ""


def match_variables(dims: list[dict], variables: dict, rel: float = 0.04, abs_tol: float = 0.5,
                    kinds: dict | None = None) -> dict:
    """Resimden atanan değişkenleri (ör. {"a": 25}) modeldeki ölçülerle eşler: değeri en yakın değişkene,
    fark max(abs_tol, rel*değer) içindeyse. kinds {"d": "Ø", "e": "R"} verilirse ölçü türü de tutmalı: çap
    değişkeni yalnız çap ölçüsüne, yarıçap yalnız yay ölçüsüne, doğrusal değişken yalnız doğrusal ölçüye bağlanır
    (aynı değerli Ø25 ile 25 mm kenar karışmaz). Dönüş {değişken: [ölçü adları]}."""
    out = {k: [] for k in variables}
    kinds = {k: (v or "") for k, v in (kinds or {}).items()}
    vals = [(k, float(v)) for k, v in variables.items() if float(v) > 0]
    for d in dims:
        x = abs(float(d.get("value", 0)))
        if x <= 0 or not vals:
            continue
        cand = vals
        if kinds:
            dk = dim_kind(d["name"])
            cand = [kv for kv in vals if kinds.get(kv[0], "") == dk] or \
                [kv for kv in vals if kv[0] not in kinds]
            if not cand:
                continue
        k, v = min(cand, key=lambda kv: abs(kv[1] - x))
        if abs(v - x) <= max(abs_tol, rel * v):
            out[k].append(d["name"])
    return out


def plan_variables(dims: list[dict], names: Any = "letters", merge_equal: bool = False, prefix: str = "",
                   taken: set | None = None) -> dict:
    """Ölçü listesinden {değişken: {value, dimensions[]}} planı. names: 'letters' | 'descriptive' | {ölçü: ad}."""
    taken = {t.lower() for t in (taken or set())}
    groups: list[tuple[float, list[str], str]] = []
    for d in dims:
        val = round(float(d.get("value", 0)), 6)
        g = next((g for g in groups if merge_equal and abs(g[0] - val) < 1e-6), None) if not isinstance(names, dict) else None
        if g:
            g[1].append(d["name"])
        else:
            groups.append((val, [d["name"]], d.get("feature") or d["name"].split("@", 1)[-1]))
    plan: dict = {}
    if isinstance(names, dict):
        low = {k.lower(): v for k, v in names.items()}
        for val, dn, _ in groups:
            var = low.get(dn[0].lower()) or low.get(dn[0].split("@")[0].lower())
            if var:
                plan.setdefault(f"{prefix}{var}", {"value": val, "dimensions": []})["dimensions"] += dn
        return plan
    if names == "descriptive":
        cand = []
        for val, dn, feat in groups:
            v = f"{prefix}{feat}_{dn[0].split('@')[0]}".translate(str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU"))
            cand.append(re.sub(r"_+", "_", re.sub(r"[^0-9A-Za-z_]", "_", v)).strip("_"))
    else:
        cand, pool = [], iter(f"{prefix}{x}" for x in _letters(len(groups) + len(taken) + 26))
        for _ in groups:
            v = next(pool)
            while v.lower() in taken:
                v = next(pool)
            cand.append(v)
    for (val, dn, _), var in zip(groups, cand):
        while var in plan:
            var += "_"
        plan[var] = {"value": val, "dimensions": dn}
    return plan


def table_frame_lines(L: float, W: float, H: float, t: float, p: float, stretcher: str = "none",
                      sh: float = 150, inset: float = 0) -> tuple[list, list]:
    """Masa çerçevesi profil eksenleri ve eleman grupları (Y yukarı, merkez x=z=0).
    Birleşimler alın alına oturur: üst kuşak kapalı döngü (köşeler 45° gönye), ayaklar kuşağın ALTINA biter,
    alt kuşak/H kuşak elemanları ayakların iç yüzleri arasında kalır. Üç elemanın aynı noktada buluştuğu tek grup
    SolidWorks'te reddediliyor ve köşe işlemi yapılmadan üst üste biniyordu."""
    h = p / 2
    x = L / 2 - t - 2 - h - inset          # çerçeve dış yüzü sac flanşın içinde kalır
    z = W / 2 - t - 2 - h - inset
    ry = H - t - h                          # üst kuşak ekseni (üst yüzü tabla altında)
    ring = [[[-x, ry, -z], [x, ry, -z]], [[x, ry, -z], [x, ry, z]], [[x, ry, z], [-x, ry, z]], [[-x, ry, z], [-x, ry, -z]]]
    legs = [[[sx * x, 0, sz * z], [sx * x, ry - h, sz * z]] for sx in (-1, 1) for sz in (-1, 1)]
    low = []
    if stretcher == "ring":
        low = [[[-x + h, sh, sz * z], [x - h, sh, sz * z]] for sz in (-1, 1)] + \
              [[[sx * x, sh, -z + h], [sx * x, sh, z - h]] for sx in (-1, 1)]
    elif stretcher == "h":
        low = [[[sx * x, sh, -z + h], [sx * x, sh, z - h]] for sx in (-1, 1)] + [[[-x + h, sh, 0], [x - h, sh, 0]]]
    lines = ring + legs + low
    groups = [[0, 1, 2, 3]] + [[i] for i in range(4, len(lines))]
    return lines, groups


def coaxial_positions(names: list[str], qty: list[int], sizes: list[list[float]]) -> dict:
    if not all(abs(sz[0] - sz[2]) < 0.5 for sz in sizes):
        return {}
    shaft = max(range(len(sizes)), key=lambda i: sizes[i][1] / max(sizes[i][0], 1e-6))
    L = sizes[shaft][1]
    out = {(shaft, 0): (0.0, L / 2, 0.0)}
    ends = [0.0, L]  # sıradaki boş uç konumları (alt, üst)
    mids, nb = [], 0
    for i, (n, q, sz) in enumerate(zip(names, qty, sizes)):
        for k in range(q):
            if (i, k) == (shaft, 0):
                continue
            if re.search(r"rulman|bearing|yatak|burç|burc|bush", n.lower()):
                if nb % 2 == 0:
                    y, ends[0] = ends[0] + sz[1] / 2, ends[0] + sz[1]
                else:
                    y, ends[1] = ends[1] - sz[1] / 2, ends[1] - sz[1]
                nb += 1
                out[(i, k)] = (0.0, y, 0.0)
            else:
                mids.append(((i, k), sz[1]))
    total = sum(w for _, w in mids)
    y = (ends[0] + ends[1]) / 2 - total / 2
    for key, w in mids:
        out[key] = (0.0, y + w / 2, 0.0)
        y += w
    return out


def normalize_part(spec: dict) -> dict:
    """LLM'in serbest yazdığı parça tanımını _make_part biçimine çevirir (part_type/size/çap anahtarları)."""
    s = dict(spec or {})
    if isinstance(s.get("spec"), dict) and s["spec"].get("features") and not s.get("features"):
        s["features"] = s["spec"]["features"]
        s.setdefault("object", s["spec"].get("object", ""))
    inner = s.get("spec") if isinstance(s.get("spec"), dict) else {}
    if not s.get("type") and (s.get("outer_steps") or inner.get("outer_steps")):
        s["type"] = "turned"  # torna parçası tanımı (kademeler/delikler) → create_turned_part
        s["turned"] = dict(inner) if inner.get("outer_steps") else {
            k: s[k] for k in ("outer_steps", "inner_bores", "grooves", "keyway") if k in s}
        return s
    feats = s.get("features") or inner.get("features") or []
    round_name = re.search(r"kasnak|pulley|disk|disc|burç|burc|bush|mil\b|shaft|tekerlek|wheel",
                           f"{s.get('object', '')} {s.get('name', '')}".lower())
    if round_name and feats and all(isinstance(f, dict) and f.get("op") == "cyl" for f in feats):
        # Dönel parça serbest CSG ile (çoğu zaman yanlış eksen/dolu delik) tarif edilmiş: düz silindir + delik yap.
        span = lambda f: abs(float(f.get("to", 0)) - float(f.get("from", 0))) or float(f.get("h", 0) or 0)
        adds = [f for f in feats if f.get("mode", "add") != "cut"] or feats
        outer = max(adds, key=lambda f: float(f.get("d", 0)))
        bores = [f for f in feats if f is not outer and float(f.get("d", 0)) < float(outer.get("d", 0))
                 and (f.get("mode") == "cut" or span(f) >= span(outer))]
        s = {k: v for k, v in s.items() if k not in ("features", "spec", "part_type")}
        s.update(type="cylinder", diameter_mm=float(outer["d"]), height_mm=span(outer) or 10.0)
        if bores:
            s["bore_mm"] = min(float(f["d"]) for f in bores)
        return s
    pt = str(s.get("part_type") or "").lower()
    name = f"{s.get('object', '')} {s.get('name', '')}".lower()
    size = str(s.get("size") or "")
    if s.get("type") == "standard" and pt not in _STD.values():
        s.pop("type")  # part_type eksik/yanlış: adından ve ölçüsünden çıkar
    if not s.get("type"):
        std = _STD.get(pt) or next((v for k, v in _STD.items() if re.search(rf"\b{k}", name)), None)
        if re.fullmatch(r"\s*6[0-3]\d{2}\s*(zz|2rs)?\s*", size.lower()):
            std = "bearing"
        if std:
            s["type"], s["part_type"] = "standard", std
        elif pt in ("cylinder", "silindir", "shaft", "mil", "disk", "pulley", "kasnak", "box", "block", "blok", "csg"):
            s["type"] = {"silindir": "cylinder", "shaft": "cylinder", "mil": "cylinder", "disk": "cylinder",
                         "pulley": "cylinder", "kasnak": "cylinder", "block": "box", "blok": "box"}.get(pt, pt)
        elif any(k in s for k in ("diameter_mm", "diameter", "outer_diameter_mm", "d")):
            s["type"] = "cylinder"
    alias = {"diameter_mm": ("diameter", "outer_diameter_mm", "outer_diameter", "od_mm", "d"),
             "height_mm": ("length_mm", "length", "width_mm_axial", "thickness_mm", "height"),
             "bore_mm": ("bore", "hole_diameter_mm", "hole_mm", "inner_diameter_mm", "id_mm"),
             "width_mm": ("width",), "depth_mm": ("depth",)}
    for k, keys in alias.items():
        if k not in s:
            for a in keys:
                if s.get(a) not in (None, ""):
                    s[k] = s[a]
                    break
    if s.get("bore_mm") not in (None, "") and s.get("diameter_mm") not in (None, ""):
        with contextlib.suppress(TypeError, ValueError):
            if float(s["bore_mm"]) >= 0.9 * float(s["diameter_mm"]):
                s.pop("bore_mm")  # delik çapı dış çapa eşit/büyük: dolu parça (ör. Ø20 mile "Ø20 delik")
    if s.get("type") == "cylinder" and "width_mm" in s and "height_mm" not in s:
        s["height_mm"] = s["width_mm"]
    nums = [float(x) for x in re.findall(r"\d+(?:[.,]\d+)?", size.replace(",", "."))]
    if s.get("type") == "cylinder" and nums:
        s.setdefault("diameter_mm", nums[0])
        if len(nums) > 1:
            s.setdefault("height_mm", nums[1])
    elif s.get("type", "box") == "box" and len(nums) >= 3:
        s.setdefault("width_mm", nums[0]); s.setdefault("depth_mm", nums[1]); s.setdefault("height_mm", nums[2])
    return s
from .sw_tools import MM, SwError, m, nothing, qi

SW_DEFAULT_TEMPLATE_ASSEMBLY = 9
SW_DEFAULT_TEMPLATE_DRAWING = 10
SW_PAPER_A3 = 8
SW_SAVE_SILENT = 1
MATE_TYPES = {"coincident": 0, "concentric": 1, "perpendicular": 2, "parallel": 3, "tangent": 4,
              "distance": 5, "angle": 6}
FW_DLL_GLOB = "fworks/fworks.dll"


def _safe(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]+', "_", str(name)).strip() or "parca"


def projects_dir() -> Path:
    d = paths.OUTPUT_DIR() / "projects"
    d.mkdir(parents=True, exist_ok=True)
    return d


# --------------------------------------------------------------------------- FeatureWorks (comtypes, vtable arayüzü)
def _fw_interface():
    import comtypes
    from comtypes import BSTR, COMMETHOD, GUID, HRESULT
    from ctypes import POINTER, c_int, c_short
    from comtypes.automation import VARIANT_BOOL

    class IFeatureWorksApp(comtypes.IUnknown):
        _iid_ = GUID("{16B0AE51-0817-11D7-A7F8-0006299907FB}")
        _methods_ = [
            COMMETHOD([], HRESULT, "CreateFeatures", (["in"], c_short, "CreationOptions"),
                      (["out", "retval"], POINTER(VARIANT_BOOL), "retval")),
            COMMETHOD([], HRESULT, "RecognizeFeatureInteractive", (["in"], BSTR, "FeatureType"),
                      (["in"], c_int, "options"), (["out", "retval"], POINTER(VARIANT_BOOL), "retval")),
            COMMETHOD([], HRESULT, "RecognizeFeatureAutomatic", (["in"], c_int, "options"),
                      (["out", "retval"], POINTER(c_int), "retval")),
            COMMETHOD([], HRESULT, "SetPerformanceOptions", (["in"], c_short, "options"),
                      (["out", "retval"], POINTER(VARIANT_BOOL), "retval")),
            COMMETHOD([], HRESULT, "SetAdvancedOptions", (["in"], c_short, "options"),
                      (["out", "retval"], POINTER(VARIANT_BOOL), "retval")),
        ]
    return IFeatureWorksApp


class ExtraTools:
    """SwBridge'e karışım (mixin) olarak eklenen araçlar."""

    # ------------------------------------------------------------------ ortak yardımcılar
    def _save_doc(self, doc, path: str) -> str:
        path = os.path.abspath(path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        # aynı yolda SolidWorks'te açık BAŞKA bir belge varsa üzerine yazılamaz: ad_2, ad_3 ... dene
        cur = str(m(doc, "GetPathName") or "").lower()
        stem, ext = os.path.splitext(path)
        n = 1
        while path.lower() != cur and self._app().GetOpenDocumentByName(path) is not None and n < 50:
            n += 1
            path = f"{stem}_{n}{ext}"
        err = doc.SaveAs3(path, 0, SW_SAVE_SILENT)
        if err != 0 or not os.path.exists(path):
            raise SwError(f"Kaydedilemedi ({path}), hata kodu {err}")
        return path

    def _model_path(self, doc, folder: str = "models") -> str:
        p = m(doc, "GetPathName")
        if p:
            return p
        ext = {1: ".SLDPRT", 2: ".SLDASM", 3: ".SLDDRW"}[m(doc, "GetType")]
        name = _safe(os.path.splitext(m(doc, "GetTitle"))[0])
        return self._save_doc(doc, str(paths.OUTPUT_DIR() / folder / f"{name}{ext}"))

    def _activate(self, doc):
        sw = self._app()
        title = m(doc, "GetTitle")
        try:
            sw.ActivateDoc3(title, False, 0, 0)
        except Exception:
            sw.ActivateDoc2(title, False, 0)
        return qi(sw.ActiveDoc, "IModelDoc2")

    def _doc_size_mm(self, doc) -> list[float]:
        try:
            if m(doc, "GetType") == 1:
                box = qi(doc, "IPartDoc").GetPartBox(True)
            else:
                box = qi(doc, "IAssemblyDoc").GetBox(0)
            return [round(abs(box[i + 3] - box[i]) / MM, 3) for i in range(3)]
        except Exception:
            return [50.0, 50.0, 50.0]

    def _components(self, doc, top_only: bool = True) -> list:
        asm = qi(doc, "IAssemblyDoc")
        return [qi(c, "IComponent2") for c in (asm.GetComponents(bool(top_only)) or ())]

    def _comp(self, doc, name: str):
        comps = self._components(doc, False)
        low = name.lower()
        for c in comps:
            if c.Name2.lower() == low or c.Name2.split("/")[-1].lower() == low:
                return c
        for c in comps:
            if re.sub(r"-\d+$", "", c.Name2.split("/")[-1]).lower() == low:
                return c
        raise SwError(f"Bileşen bulunamadı: {name}. Mevcut: {', '.join(c.Name2 for c in comps)[:400]}")

    @staticmethod
    def _xf(t, p):
        return [(p[0] * t[j] + p[1] * t[3 + j] + p[2] * t[6 + j] + t[9 + j]) * (t[12] or 1) for j in range(3)]

    @staticmethod
    def _xr(t, v):
        return [v[0] * t[j] + v[1] * t[3 + j] + v[2] * t[6 + j] for j in range(3)]

    def _comp_faces(self, comp) -> list[dict]:
        t = qi(comp.Transform2, "IMathTransform").ArrayData if comp.Transform2 is not None else \
            (1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0)
        out = []
        bodies = comp.GetBodies3(0, nothing()) or ()
        if isinstance(bodies, tuple) and len(bodies) == 2 and not hasattr(bodies[0], "GetFaces"):
            bodies = bodies[0] or ()
        for body in (qi(b, "IBody2") for b in bodies):
            for face in (qi(x, "IFace2") for x in (body.GetFaces() or ())):
                surf = qi(face.GetSurface(), "ISurface")
                tri = face.GetTessTriangles(True) or ()
                if len(tri) < 9:
                    continue
                pl = [sum(tri[i] for i in (0, 3, 6)) / 3, sum(tri[i] for i in (1, 4, 7)) / 3,
                      sum(tri[i] for i in (2, 5, 8)) / 3]
                kind = "plane" if surf.IsPlane() else "cylinder" if surf.IsCylinder() else "other"
                f = {"id": f"F{len(out) + 1}", "type": kind, "area_mm2": round(face.GetArea() / MM / MM, 2),
                     "point_mm": [round(x / MM, 3) for x in self._xf(t, pl)], "_pt": self._xf(t, pl)}
                if kind == "plane":
                    f["normal"] = [round(x, 3) for x in self._xr(t, face.Normal)]
                if kind == "cylinder":
                    cp = surf.CylinderParams  # origin(3), axis(3), radius
                    f["diameter_mm"] = round(cp[6] * 2 / MM, 3)
                    f["axis"] = [round(x, 3) for x in self._xr(t, cp[3:6])]
                out.append(f)
        return out

    def _pick_face(self, comp, sel: str) -> dict:
        faces = self._comp_faces(comp)
        if not faces:
            raise SwError(f"{comp.Name2}: yüz bulunamadı")
        s = (sel or "").strip().lower()
        if re.fullmatch(r"f\d+", s):
            for f in faces:
                if f["id"].lower() == s:
                    return f
            raise SwError(f"{comp.Name2}: {sel} yok (list_component_faces)")
        cyl = [f for f in faces if f["type"] == "cylinder"]
        if s in ("cylinder", "cylinder_smallest", "hole", "shaft"):
            if not cyl:
                raise SwError(f"{comp.Name2}: silindirik yüz yok")
            return min(cyl, key=lambda f: (f["diameter_mm"], -f["area_mm2"]))
        if s == "cylinder_largest":
            if not cyl:
                raise SwError(f"{comp.Name2}: silindirik yüz yok")
            return max(cyl, key=lambda f: (f["diameter_mm"], f["area_mm2"]))
        dirs = {"top": (1, 1), "bottom": (1, -1), "front": (2, 1), "back": (2, -1), "right": (0, 1), "left": (0, -1)}
        if s not in dirs:
            raise SwError("Yüz seçici: F#, top|bottom|front|back|right|left, cylinder_smallest|cylinder_largest")
        ax, sg = dirs[s]
        pl = [f for f in faces if f["type"] == "plane" and abs(f["normal"][ax] - sg) < 0.01]
        if not pl:
            raise SwError(f"{comp.Name2}: '{s}' yönüne bakan düz yüz yok")
        return max(pl, key=lambda f: (round(f["_pt"][ax] * sg, 6), f["area_mm2"]))

    # ------------------------------------------------------------------ montaj araçları
    def t_save_document(self, name: str = "", folder: str = "") -> dict:
        doc = self._doc(None)
        if not name and not folder and m(doc, "GetPathName"):
            doc.Save3(1, 0, 0)
            return {"ok": True, "path": m(doc, "GetPathName")}
        ext = {1: ".SLDPRT", 2: ".SLDASM", 3: ".SLDDRW"}[m(doc, "GetType")]
        base = Path(folder) if folder else paths.OUTPUT_DIR() / "models"
        if not base.is_absolute():  # "output\\models" gibi göreli yol: uygulamanın output klasörüne göre
            parts = base.parts[1:] if base.parts and base.parts[0].lower() == "output" else base.parts
            base = paths.OUTPUT_DIR().joinpath(*parts)
        name = re.sub(r"(?i)\.(sldprt|sldasm|slddrw)$", "", (name or "").strip())
        fname = _safe(name or os.path.splitext(m(doc, "GetTitle"))[0])
        p = self._save_doc(doc, str(base / f"{fname}{ext}"))
        return {"ok": True, "path": p}

    def t_open_document(self, file_path: str) -> dict:
        """Kayıtlı parça/montaj/teknik resim dosyasını açar ve etkin yapar (ör. alt montajda mate eklemek için)."""
        sw = self._app()
        file_path = os.path.abspath(file_path)
        d = sw.GetOpenDocumentByName(file_path)
        if d is None:
            typ = {".sldprt": 1, ".sldasm": 2, ".slddrw": 3}.get(os.path.splitext(file_path)[1].lower())
            if typ is None:
                raise SwError("SLDPRT/SLDASM/SLDDRW olmalı (STEP için import_step)")
            res = sw.OpenDoc6(file_path, typ, 1, "", 0, 0)
            d = res[0] if isinstance(res, tuple) else res
            if d is None:
                raise SwError(f"Açılamadı: {file_path}")
        doc = self._activate(qi(d, "IModelDoc2"))
        self.geom = {"faces": {}, "edges": {}}
        return {"ok": True, "title": m(doc, "GetTitle")}

    def t_new_assembly(self) -> dict:
        sw = self._app(launch=True)
        tpl = m(sw, "GetUserPreferenceStringValue", SW_DEFAULT_TEMPLATE_ASSEMBLY)
        doc = qi(sw.NewDocument(tpl, 0, 0, 0), "IModelDoc2")
        if doc is None:
            raise SwError(f"Montaj oluşturulamadı (şablon: {tpl})")
        return {"ok": True, "title": m(doc, "GetTitle")}

    def _insert(self, asm_doc, file_path: str, xyz_mm=(0, 0, 0)):
        sw = self._app()
        file_path = os.path.abspath(file_path)
        if not os.path.exists(file_path):
            raise SwError(f"Dosya yok: {file_path}")
        typ = 2 if file_path.lower().endswith(".sldasm") else 1
        opened = sw.GetOpenDocumentByName(file_path)
        if opened is None:
            res = sw.OpenDoc6(file_path, typ, 1, "", 0, 0)
            if (res[0] if isinstance(res, tuple) else res) is None:
                raise SwError(f"Açılamadı: {file_path}")
        asm_doc = self._activate(asm_doc)
        asm = qi(asm_doc, "IAssemblyDoc")
        x, y, z = (float(v) * MM for v in xyz_mm)
        comp = asm.AddComponent5(file_path, 0, "", False, "", x, y, z)
        if comp is None:
            raise SwError(f"Bileşen eklenemedi: {file_path}")
        return qi(comp, "IComponent2")

    def t_insert_component(self, file_path: str, x_mm: float = 0, y_mm: float = 0, z_mm: float = 0) -> dict:
        doc = self._doc(2)
        comp = self._insert(doc, file_path, (x_mm, y_mm, z_mm))
        return {"ok": True, "component": comp.Name2}

    def t_list_components(self) -> dict:
        doc = self._doc(2)
        out = []
        for c in self._components(doc, False):
            out.append({"name": c.Name2, "file": c.GetPathName(), "fixed": bool(c.IsFixed()),
                        "suppressed": bool(c.IsSuppressed())})
        return {"ok": True, "count": len(out), "components": out[:300]}

    def t_list_component_faces(self, component: str) -> dict:
        doc = self._doc(2)
        faces = self._comp_faces(self._comp(doc, component))
        return {"ok": True, "faces": [{k: v for k, v in f.items() if not k.startswith("_")} for f in faces][:120]}

    def t_add_mate(self, component1: str, face1: str, component2: str, face2: str, mate_type: str = "coincident",
                   distance_mm: float = 0, angle_deg: float = 0, flip: bool = False, align: str = "closest") -> dict:
        """İki bileşenin yüzleri arasında mate. Yüz: F# (list_component_faces) ya da top/bottom/.../cylinder_smallest."""
        doc = self._doc(2)
        mt = MATE_TYPES.get(mate_type.lower())
        if mt is None:
            raise SwError(f"mate_type: {', '.join(MATE_TYPES)}")
        c1, c2 = self._comp(doc, component1), self._comp(doc, component2)
        f1, f2 = self._pick_face(c1, face1), self._pick_face(c2, face2)
        doc.ClearSelection2(True)
        for f in (f1, f2):
            x, y, z = f["_pt"]
            if not doc.Extension.SelectByID2("", "FACE", x, y, z, True, 1, nothing(), 0):
                raise SwError(f"Yüz seçilemedi: {f['id']}")
        al = {"aligned": 0, "anti_aligned": 1, "closest": 2}.get(align, 2)
        asm = qi(doc, "IAssemblyDoc")
        res = asm.AddMate5(mt, al, bool(flip), float(distance_mm) * MM, float(distance_mm) * MM,
                           float(distance_mm) * MM, 1, 1, math.radians(angle_deg), math.radians(angle_deg),
                           math.radians(angle_deg), False, False, 0, 0)
        items = res if isinstance(res, tuple) else (res,)
        mate = next((x for x in items if x is not None and not isinstance(x, int)), None)
        err = next((x for x in items if isinstance(x, int)), 0)
        doc.ClearSelection2(True)
        doc.EditRebuild3()
        if mate is None:
            raise SwError(f"Mate eklenemedi (swAddMateError {err}). Yüz seçimini/hizalamayı değiştirin. Not: aynı alt montajın "
                          "içindeki iki bileşen ana montajdan eşleştirilemez; alt montaj dosyasını açıp orada mate ekleyin.")
        return {"ok": True, "mate": mate_type,
                "faces": [f1["id"], f2["id"]]}

    def t_check_interference(self) -> dict:
        doc = self._doc(2)
        idm = qi(doc, "IAssemblyDoc").InterferenceDetectionManager
        idm.TreatCoincidenceAsInterference = False
        idm.IncludeMultibodyPartInterferences = False
        items = []
        try:
            for it in (idm.GetInterferences() or ()):
                it = qi(it, "IInterference")
                comps = [qi(c, "IComponent2").Name2 for c in (it.Components or ())]
                items.append({"components": comps, "volume_mm3": round(it.Volume / MM ** 3, 3)})
        finally:
            idm.Done()
        return {"ok": True, "interference_count": len(items), "interferences": items[:100]}

    # ------------------------------------------------------------------ proje ağacı
    def t_build_assembly_structure(self, structure: dict) -> dict:
        """Proje tanımından (iç içe JSON) parçaları üretir, alt montajları ve ana montajı kurup kaydeder."""
        if not isinstance(structure, dict) or not structure.get("components"):
            raise SwError('structure: {"name": "...", "components": [...]} olmalı')
        root = projects_dir() / _safe(structure.get("name") or "Proje") / time.strftime("%Y%m%d_%H%M%S")
        root.mkdir(parents=True, exist_ok=True)
        self._close_project_docs()
        opened: list[str] = []
        tree = self._build_node(structure, root, opened, top=True)
        sw = self._app()
        for p in opened:  # bileşen pencerelerini kapat (montaj içinde yüklü kalırlar)
            try:
                sw.CloseDoc(os.path.basename(p))
            except Exception:
                pass
        top = qi(sw.GetOpenDocumentByName(tree["file"]), "IModelDoc2")
        if top is not None:
            self._activate(top)
        return {"ok": True, "assembly": tree["file"], "folder": str(root), "tree": tree}

    def _close_project_docs(self) -> int:
        """Önceki proje kurulumlarından açık kalan (kaydedilmiş) belgeleri kapatır. SolidWorks aynı adlı iki belgeyi
        (ör. iki ayrı klasörde Mil.SLDPRT) aynı anda açamaz; açık kalan eskisi yeni montaja karışır."""
        sw = self._app()
        root = str(projects_dir()).lower()
        docs, d = [], sw.GetFirstDocument()
        while d is not None:
            dd = qi(d, "IModelDoc2")
            p = (m(dd, "GetPathName") or "").lower()
            dirty = True
            with contextlib.suppress(Exception):
                dirty = bool(m(dd, "GetSaveFlag"))
            if p.startswith(root) and not dirty:
                docs.append(m(dd, "GetTitle"))
            d = dd.GetNext()
        for t in sorted(docs, key=lambda t: not t.lower().endswith(".sldasm")):  # önce montajlar
            with contextlib.suppress(Exception):
                sw.CloseDoc(t)
        return len(docs)

    def _make_part(self, spec: dict, path: Path) -> str:
        spec = normalize_part(spec)
        kind = (spec.get("type") or "box").lower()
        if str(spec.get("part_type", "")).lower() in ("csg", "features", "custom") or (
                "features" in spec or "features" in (spec.get("spec") or {})) and kind == "box" and not spec.get("width_mm"):
            kind = "csg"
            spec = dict(spec, features=spec.get("features") or (spec.get("spec") or {}).get("features") or [])
        if kind == "box":
            self.t_create_box(float(spec.get("width_mm", 50)), float(spec.get("depth_mm", 50)),
                              float(spec.get("height_mm", 10)))
        elif kind == "cylinder":
            self.t_create_cylinder(float(spec.get("diameter_mm", 20)), float(spec.get("height_mm", 50)))
            if float(spec.get("bore_mm") or 0) > 0:
                self.t_add_hole(float(spec["bore_mm"]), face="top")
        elif kind == "turned":
            self.t_create_turned_part(spec["turned"])
        elif kind == "standard":
            self.t_create_standard_part(spec.get("part_type", "bolt"), spec.get("size", ""),
                                        float(spec.get("length_mm", 0) or 0), spec.get("params"))
        elif kind in ("csg", "features", "custom"):
            self.t_build_part({"object": spec.get("object", "parça"), "features": spec.get("features") or []})
        elif kind == "step":
            self.t_import_step(spec["file"], recognize=bool(spec.get("recognize", True)))
        else:
            raise SwError(f"part.type: box|cylinder|turned|standard|csg|step ({kind})")
        doc = self._doc()
        if spec.get("material"):
            mat = MATERIAL_ALIAS.get(str(spec["material"]).strip().lower(), spec["material"])
            try:
                self.t_set_material(mat)
            except Exception as e:  # noqa: BLE001  malzeme bulunamazsa montaj durmasın
                self.on_log(f"⚠ Malzeme atlanıyor ({spec['material']}): {e}")
        if spec.get("properties"):
            self.t_set_custom_properties(spec["properties"])
        if spec.get("color"):
            with contextlib.suppress(Exception):
                _apply_color(doc, spec["color"], self._app())
        return self._save_doc(doc, str(path))

    def t_set_color(self, color: str, component: str = "") -> dict:
        """Parçayı ya da montajdaki bir bileşeni (component = ad, ör. 'Kasnak-1' ya da 'Kasnak') boyar."""
        doc = self._doc(None)
        targets = []
        if m(doc, "GetType") == 2 and component:
            key = component.lower()
            for c in self._components(doc, False):
                n = (m(c, "Name2") or "").lower()
                if n == key or n.split("-")[0] == key.split("-")[0] or key in n:
                    md = qi(c.GetModelDoc2(), "IModelDoc2")
                    if md is not None and md not in targets:
                        targets.append(md)
            if not targets:
                raise SwError(f"Bileşen bulunamadı: {component}")
        else:
            targets = [doc]
        rgb = None
        for t in targets:
            rgb = _apply_color(t, color, self._app())
            with contextlib.suppress(Exception):
                t.Save3(1, 0, 0)
        with contextlib.suppress(Exception):
            doc.GraphicsRedraw2()
        return {"ok": True, "color": color, "rgb": rgb, "count": len(targets)}

    def _table_parts(self, P: dict, root: Path) -> dict:
        """Masa parçalarını (Cerceve, Tabla) root klasörüne kurar/üzerine yazar."""
        L, W, H = float(P["length_mm"]), float(P["width_mm"]), float(P["height_mm"])
        t, F = float(P["top_thickness_mm"]), float(P["top_flange_mm"])
        p = max(float(v) for v in re.findall(r"\d+(?:\.\d+)?", str(P["profile_size"]))[:2])
        lines, groups = table_frame_lines(L, W, H, t, p, P["stretcher"], float(P["stretcher_height_mm"]),
                                          float(P["leg_inset_mm"]))
        fr = self.t_create_weldment_frame(lines, profile=P["profile"], size=P["profile_size"], groups=groups)
        fdoc = self._doc()
        f = fdoc.FirstFeature()
        while f is not None:  # profil yolu 3B eskizini gizle (tablanın içinden görünüyor)
            f = qi(f, "IFeature")
            if f.GetTypeName2() == "3DProfileFeature" and f.Select2(False, 0):
                fdoc.BlankSketch()
            f = f.GetNextFeature()
        fdoc.ClearSelection2(True)
        _apply_color(fdoc, P["frame_color"], self._app())
        ffile = self._save_doc(fdoc, str(root / "Cerceve.SLDPRT"))
        fbox = self._part_box_mm(fdoc)
        cut = {}
        with contextlib.suppress(Exception):
            cut = self.t_inspect_cutlist_and_bodies()
        # sac tabla: Right düzleminde U profil (flanş-üst-flanş), derinlik = boy
        self.t_new_part()
        doc = self._doc()
        self.t_create_sketch(plane="Right")
        sm = doc.SketchManager
        pts = [(0, 0), (0, F * MM), (W * MM, F * MM), (W * MM, 0)] if F > 0 else [(0, 0), (W * MM, 0)]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if sm.CreateLine(x1, y1, 0, x2, y2, 0) is None:
                raise SwError("Tabla profili çizilemedi")
        sm.InsertSketch(True)
        self._close_sketch_and_select(doc)
        feat = doc.FeatureManager.InsertSheetMetalBaseFlange2(
            t * MM, False, t * MM, L * MM, 0, False, 0, 0, 0, nothing(), True, 2, 0, 0, 0.5, True, False, True, True)
        if feat is None:
            raise SwError("Sac tabla oluşturulamadı")
        _apply_color(doc, P["top_color"], self._app())
        tfile = self._save_doc(doc, str(root / "Tabla.SLDPRT"))
        tbox = self._part_box_mm(doc)
        fpos = [(fbox[0] + fbox[3]) / 2, (fbox[1] + fbox[4]) / 2, (fbox[2] + fbox[5]) / 2]  # AddComponent5 kutu merkezi
        tpos = [0, H - (tbox[4] - tbox[1]) / 2, 0]
        return {"frame": ffile, "top": tfile, "fpos": fpos, "tpos": tpos, "fr": fr, "cut": cut}

    def _table_finish(self, at: str) -> None:
        sw = self._app()
        with contextlib.suppress(Exception):  # kaynaklı parça montajda ilk açılışta çizilmiyor
            sw.ActivateDoc3("Cerceve.SLDPRT", False, 0, 0)
            sw.ActivateDoc3(at, False, 0, 0)
        with contextlib.suppress(Exception):
            ad = self._doc(2)
            ad.ForceRebuild3(False)
            ad.ShowNamedView2("*Isometric", 7)
            ad.ViewZoomtofit2()
            ad.GraphicsRedraw2()

    def t_create_metal_table(self, length_mm: float = 1200, width_mm: float = 700, height_mm: float = 750,
                             profile_size: str = "40 x 40 x 4", profile: str = "square tube",
                             top_thickness_mm: float = 2, top_flange_mm: float = 30, stretcher: str = "none",
                             stretcher_height_mm: float = 150, leg_inset_mm: float = 0, frame_color: str = "siyah",
                             top_color: str = "gri", name: str = "Metal_Masa") -> dict:
        """Metal masa montajı: kaynaklı profil çerçeve (4 ayak + üst kuşak [+ alt kuşak]) ve bükümlü sac tabla.
        stretcher: none | ring (alt çevre kuşağı) | h (yan kuşaklar + ortada boyuna kuşak).
        Ölçüler montajın NF_Masa özelliğine yazılır; update_metal_table ile yerinde değiştirilir."""
        P = {k: v for k, v in locals().items() if k in TABLE_KEYS}
        root = projects_dir() / _safe(name) / time.strftime("%Y%m%d_%H%M%S")
        root.mkdir(parents=True, exist_ok=True)
        self._close_project_docs()
        r = self._table_parts(P, root)
        asm = self.t_build_assembly_structure({"name": _safe(name), "components": [
            {"name": "Cerceve", "file": r["frame"], "position_mm": r["fpos"]},
            {"name": "Tabla", "file": r["top"], "position_mm": r["tpos"]}]})
        ad = self._doc(2)
        self._write_table_params(ad, P)
        self._table_finish(m(ad, "GetTitle"))
        return {"ok": True, "assembly": asm.get("assembly"), "folder": asm.get("folder", str(root)),
                "frame": r["frame"], "top": r["top"], "profile": r["fr"].get("profile"),
                "size_note": r["fr"].get("size_note", ""), "cut_list": r["cut"].get("cut_list"),
                "parameters": P, "note": "Tabla ön/arka uzun kenarlardan bükülü (U). Ölçüleri değiştirmek için "
                "update_metal_table({'length_mm': 1500, ...})."}

    def _write_table_params(self, ad, P: dict) -> None:
        cpm = ad.Extension.CustomPropertyManager("")
        txt = json.dumps(P, ensure_ascii=False)
        with contextlib.suppress(Exception):
            cpm.Delete2("NF_Masa")
        cpm.Add3("NF_Masa", 30, txt, 2)
        for k, lbl in (("length_mm", "Boy"), ("width_mm", "En"), ("height_mm", "Yukseklik"), ("profile_size", "Profil")):
            with contextlib.suppress(Exception):
                cpm.Add3(lbl, 30, str(P[k]), 2)
        ad.Save3(1, 0, 0)

    def t_update_metal_table(self, changes: dict, defaults_if_missing: dict | None = None) -> dict:
        """Aktif masa montajını yerinde günceller: NF_Masa'daki ölçülere changes uygulanır, çerçeve ve tabla aynı
        dosyalara yeniden kurulur, montaj konumları yenilenir. Eski (özelliksiz) masa için defaults_if_missing
        ile ölçülerin tamamı verilebilir."""
        sw = self._app()
        ad = self._doc(2)
        apath, at = m(ad, "GetPathName"), m(ad, "GetTitle")
        cpm = ad.Extension.CustomPropertyManager("")
        raw = ""
        with contextlib.suppress(Exception):
            g = cpm.Get6("NF_Masa", False, "", "", False, False)
            raw = g[2] if isinstance(g, tuple) else ""
        P = dict(json.loads(raw)) if raw else dict(defaults_if_missing or {})
        if not P:
            raise SwError("Bu montajda masa ölçüleri (NF_Masa) yok. defaults_if_missing ile tüm ölçüleri ver.")
        base = dict(zip(TABLE_KEYS, (1200, 700, 750, "40 x 40 x 4", "square tube", 2, 30, "none", 150, 0,
                                          "siyah", "gri")))
        P = {**base, **P, **{k: v for k, v in (changes or {}).items() if k in TABLE_KEYS}}
        comps = {}
        for c in self._components(ad, False):
            path = m(c, "GetPathName") or ""
            if path:  # hafif (lightweight) bileşende GetModelDoc2 boş döner; yol yine de var
                comps[os.path.splitext(os.path.basename(path))[0].lower()] = path
        if "cerceve" not in comps or "tabla" not in comps:
            raise SwError("Montajda Cerceve ve Tabla bileşenleri bulunamadı")
        root = Path(comps["cerceve"]).parent
        for t in (at, os.path.basename(comps["tabla"]), os.path.basename(comps["cerceve"])):
            with contextlib.suppress(Exception):
                sw.CloseDoc(t)
        r = self._table_parts(P, root)
        for t in ("Cerceve.SLDPRT", "Tabla.SLDPRT"):
            with contextlib.suppress(Exception):
                sw.CloseDoc(t)
        res = sw.OpenDoc6(apath, 2, 1, "", 0, 0)
        ad = qi(res[0] if isinstance(res, tuple) else res, "IModelDoc2")
        ad = self._activate(ad)
        for c in self._components(ad, False):  # konumlar ölçüyle değişti: bileşenleri yeniden yerleştir
            c.Select4(False, nothing(), False)
            ad.EditDelete()
        self._insert(ad, r["frame"], r["fpos"])
        self._insert(ad, r["top"], r["tpos"])
        ad = self._activate(ad)
        self._write_table_params(ad, P)
        self._table_finish(at)
        return {"ok": True, "assembly": apath, "parameters": P, "profile": r["fr"].get("profile"),
                "size_note": r["fr"].get("size_note", ""), "cut_list": r["cut"].get("cut_list")}

    def _coaxial_layout(self, children: list) -> dict:
        """Konum verilmemiş ve tüm parçalar dönel (X=Z çap, Y eksen) ise mil düzeni: en uzun parça mil,
        rulmanlar uçlara, diğerleri ortaya. Dönüş: {(çocuk_sırası, kopya): (x, y, z) merkez mm}."""
        if len(children) < 2 or any(c.get("position_mm") for c in children):
            return {}
        sw = self._app()
        sizes = []
        for c in children:
            d = sw.GetOpenDocumentByName(c["file"]) if c.get("type") == "part" else None
            if d is None:
                return {}
            sizes.append(self._doc_size_mm(qi(d, "IModelDoc2")))
        return coaxial_positions([c["name"] for c in children], [c["quantity"] for c in children], sizes)

    def _build_node(self, node: dict, folder: Path, opened: list, top: bool = False) -> dict:  # noqa: C901
        name = _safe(node.get("name") or "Montaj")
        children = []
        for ch in node.get("components") or []:
            cname = _safe(ch.get("name") or "Parca")
            if ch.get("assembly") or ch.get("components"):
                sub = dict(ch.get("assembly") or {}, name=cname)
                sub.setdefault("components", ch.get("components"))
                info = self._build_node(sub, folder, opened)
            elif ch.get("file"):
                info = {"name": cname, "file": os.path.abspath(ch["file"]), "type": "file"}
            else:
                part = dict(ch.get("part") or {"type": "box"})
                part.setdefault("object", ch.get("name") or "")
                if ch.get("color"):
                    part.setdefault("color", ch["color"])
                f = self._make_part(part, folder / f"{cname}.SLDPRT")
                opened.append(f)
                info = {"name": cname, "file": f, "type": "part"}
            info["quantity"] = max(1, int(ch.get("quantity", 1)))
            info["position_mm"] = ch.get("position_mm")
            children.append(info)
        auto = self._coaxial_layout(children)
        self.t_new_assembly()
        asm_doc = self._doc(2)
        x_cursor = 0.0
        placed = []
        for ci, info in enumerate(children):
            for i in range(info["quantity"]):
                pos = info.get("position_mm")
                if auto and (ci, i) in auto:
                    xyz = auto[(ci, i)]
                elif pos and i == 0:
                    xyz = pos
                else:
                    xyz = (x_cursor, 0, 0)
                comp = self._insert(asm_doc, info["file"], xyz)
                placed.append(comp.Name2)
                size = self._doc_size_mm(qi(comp.GetModelDoc2(), "IModelDoc2")) if comp.GetModelDoc2() else [50]
                x_cursor += size[0] + 20
        asm_doc = self._activate(asm_doc)
        asm_doc.ShowNamedView2("*Isometric", 7)
        asm_doc.ViewZoomtofit2()
        f = self._save_doc(asm_doc, str(folder / f"{name}.SLDASM"))
        if not top:
            opened.append(f)
        return {"name": name, "file": f, "type": "assembly", "components": placed,
                "children": [{k: v for k, v in c.items() if k != "position_mm"} for c in children]}

    # ------------------------------------------------------------------ STEP -> parametrik
    def _featureworks(self):
        import comtypes.client
        sw = self._app()
        exe_dir = os.path.dirname(m(sw, "GetExecutablePath") or "")
        dll = os.path.join(exe_dir, "fworks", "fworks.dll")
        if os.path.exists(dll):
            sw.LoadAddIn(dll)
        csw = comtypes.client.GetActiveObject("SldWorks.Application", dynamic=True)
        obj = csw.GetAddInObject("FeatureWorks.FeatureWorksApp")
        if obj is None:
            raise SwError("FeatureWorks eklentisi yüklenemedi (lisansınızda olmayabilir)")
        return obj.QueryInterface(_fw_interface())

    def t_import_step(self, file_path: str, recognize: bool = True, parametrize: bool = True) -> dict:
        """STEP/IGES/Parasolid dosyasını açar; FeatureWorks ile özellik tanıyıp ölçüleri global değişkenlere bağlar."""
        sw = self._app()
        file_path = os.path.abspath(file_path)
        if not os.path.exists(file_path):
            raise SwError(f"Dosya yok: {file_path}")
        res = sw.LoadFile4(file_path, "r", nothing(), 0)
        doc = qi(res[0] if isinstance(res, tuple) else res, "IModelDoc2")
        if doc is None:
            raise SwError("Dosya içe aktarılamadı")
        self.geom = {"faces": {}, "edges": {}}
        out: dict[str, Any] = {"ok": True, "title": m(doc, "GetTitle"), "type": {1: "part", 2: "assembly"}.get(m(doc, "GetType"))}
        if m(doc, "GetType") != 1:
            out["note"] = "Montaj olarak açıldı; özellik tanıma parça dosyalarında yapılır."
            return out
        # 3D Interconnect bağlantısını kopar -> düz katı (FeatureWorks bunu ister)
        f = self._last_feature(doc, "MBimport")
        if f is not None:
            qi(f, "IFeature").BreakLink(False, True)
        # içe aktarılan belge kaydedilmeden denklem eklenemiyor -> SLDPRT olarak kaydet
        stem = _safe(Path(file_path).stem)
        target = paths.OUTPUT_DIR() / "models" / f"{stem}.SLDPRT"
        if target.exists():
            target = target.with_name(f"{stem}_{time.strftime('%H%M%S')}.SLDPRT")
        out["saved_as"] = self._save_doc(doc, str(target))
        out["recognized"] = 0
        if recognize:
            try:
                fw = self._featureworks()
                fw.SetAdvancedOptions(1 | 2 | 4)  # çizime ölçü/ilişki ekle + hatada devam + delik sihirbazı
                n = fw.RecognizeFeatureAutomatic(1 | 2 | 4 | 8 | 16 | 32)
                out["recognized"] = int(n)
                out["created"] = bool(fw.CreateFeatures(2)) if n else False
            except SwError as e:
                out["recognition_error"] = str(e)
            except Exception as e:  # noqa: BLE001
                out["recognition_error"] = f"FeatureWorks hatası: {e}"
        doc = self._active()
        out["features"] = [x["name"] for x in self.t_get_active_doc_info()["features"]]
        if out.get("created"):
            out["sketch_dimensions_added"] = self._dimension_circles(self._active())
        if parametrize and out.get("created"):
            out["global_variables"] = self.t_parametrize_dimensions()["variables"]
            doc.Save3(1, 0, 0)
        return out

    def _dimension_circles(self, doc) -> int:
        """Tanınan çizimlerdeki ölçüsüz daireleri çap ölçüsüyle tanımlar (delik/mil çapları parametrik olsun)."""
        sw = self._app()
        prev = sw.GetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE)
        sw.SetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE, False)
        added = 0
        try:
            f = qi(doc.FirstFeature(), "IFeature")
            sketches = []
            while f is not None:
                if f.GetTypeName2() == "ProfileFeature":
                    sketches.append(f)
                f = qi(f.GetNextFeature(), "IFeature")
            for sf in sketches:
                sk = qi(sf.GetSpecificFeature2(), "ISketch")
                circles = [s for s in (qi(x, "ISketchSegment") for x in (sk.GetSketchSegments() or ()))
                           if s.GetType() == 1 and not s.ConstructionGeometry and qi(s, "ISketchArc").IsCircle()]
                if not circles:
                    continue
                if len(self._feat_dims(sf)) >= len(circles):
                    continue
                doc.ClearSelection2(True)
                sf.Select2(False, 0)
                doc.EditSketch()
                for s in circles:
                    try:
                        self._dim_seg(doc, s)
                        added += 1
                    except Exception:
                        pass
                doc.SketchManager.InsertSketch(True)
            doc.EditRebuild3()
        finally:
            sw.SetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE, bool(prev))
        return added

    def _parametrize_doc(self, doc, names, merge_equal: bool, prefix: str) -> dict:
        dims = self.t_list_dimensions()["dimensions"]
        driven = {e["equation"].split("=")[0].strip().strip('"').lower()
                  for e in self.t_list_equations()["equations"]}
        plan = plan_variables([d for d in dims if d["name"].lower() not in driven], names, merge_equal, prefix,
                              taken=driven)
        for var, info in plan.items():
            self._set_eq(doc, var, info["value"])
            for dn in info["dimensions"]:
                self._set_eq(doc, dn, f'"{var}"')
        doc.EditRebuild3()
        return {"variables": {v: i["value"] for v, i in plan.items()},
                "links": {v: i["dimensions"] for v, i in plan.items()},
                "already_linked": len(dims) - sum(len(i["dimensions"]) for i in plan.values())}

    def t_link_global_variables(self, variables: dict, kinds: dict | None = None) -> dict:
        """Kullanıcının resimde atadığı değişkenleri ({"a": 25, "b": 50}) global değişken yapar; değeri tutan
        (yakın) her ölçüyü ="a" ile bağlar. Çizimdeki küçük okuma farkları böylece tam değere oturur."""
        doc = self._doc()
        variables = {str(k): float(v) for k, v in (variables or {}).items()}
        if not variables:
            raise SwError("Değişken verilmedi")
        driven = {e["equation"].split("=")[0].strip().strip('"').lower()
                  for e in self.t_list_equations()["equations"]}
        dims = [d for d in self.t_list_dimensions()["dimensions"] if d["name"].lower() not in driven]
        links = match_variables(dims, variables, kinds=kinds)
        for var, val in variables.items():
            self._set_eq(doc, var, val)
            for dn in links[var]:
                self._set_eq(doc, dn, f'"{var}"')
        doc.EditRebuild3()
        return {"ok": True, "variables": variables, "links": links,
                "linked": {k: len(v) for k, v in links.items()}, "total": sum(len(v) for v in links.values())}

    def t_parametrize_dimensions(self, names: Any = "letters", merge_equal: bool = False, prefix: str = "") -> dict:
        """Mevcut modelin (parça ya da montajdaki her parça) ölçülerini global değişkenlere bağlar.
        names: 'letters' (A, B, C...), 'descriptive' (Ozellik_D1) ya da {"D1@Çizim1": "Boy", ...} eşlemesi.
        merge_equal: aynı değerli ölçüler tek değişkeni paylaşır. Zaten denklemle sürülen ölçülere dokunmaz.
        Sonra set_global_variables({"A": 1500}) ile model güncellenir."""
        doc = self._doc(None)
        if m(doc, "GetType") != 2:
            r = self._parametrize_doc(doc, names, merge_equal, prefix)
            return {"ok": True, "count": len(r["variables"]), **r,
                    "next": "Değiştirmek için set_global_variables({'A': yeni_değer})"}
        sw, asm_title, out = self._app(), m(doc, "GetTitle"), {}
        seen = set()
        for c in self._components(doc, False):
            md = c.GetModelDoc2()
            if md is None:
                continue
            md = qi(md, "IModelDoc2")
            path = m(md, "GetPathName")
            if not path or path in seen or m(md, "GetType") != 1:
                continue
            seen.add(path)
            sw.ActivateDoc3(m(md, "GetTitle"), False, 0, 0)
            try:
                r = self._parametrize_doc(md, names, merge_equal, prefix)
                md.Save3(1, 0, 0)
                out[os.path.basename(path)] = r
            except Exception as e:  # noqa: BLE001
                out[os.path.basename(path)] = {"error": str(e)}
        sw.ActivateDoc3(asm_title, False, 0, 0)
        with contextlib.suppress(Exception):
            self._doc(2).ForceRebuild3(False)
        return {"ok": True, "parts": out, "note": "Değişkenler her parçanın kendi denklemlerinde; değiştirmek için o "
                "parçayı açıp set_global_variables kullan. Ölçüsü olmayan (ör. kaynaklı 3B eskiz) parçalarda değişken çıkmaz."}

    # ------------------------------------------------------------------ malzeme, kütle, özellikler
    def t_set_material(self, material: str, database: str = "SOLIDWORKS Materials") -> dict:
        material = MATERIAL_ALIAS.get(str(material).strip().lower(), material)
        doc = self._doc()
        part = qi(doc, "IPartDoc")
        part.SetMaterialPropertyName2("", database, material)
        got = part.GetMaterialPropertyName2("", "")
        name = got[0] if isinstance(got, tuple) else got
        if not name:
            raise SwError(f"Malzeme bulunamadı: {material} (ör. 'AISI 1020', 'AISI 304', '6061 Alaşımı')")
        return {"ok": True, "material": name}

    def t_get_mass_properties(self) -> dict:
        doc = self._doc(None)
        ext = doc.Extension
        mp = None
        for fn in ("CreateMassProperty2", "CreateMassProperty"):
            try:
                mp = getattr(ext, fn)()
                if mp is not None:
                    break
            except Exception:
                continue
        if mp is None:
            raise SwError("Kütle özellikleri hesaplanamadı")
        try:
            mp = qi(mp, "IMassProperty2")
        except Exception:
            mp = qi(mp, "IMassProperty")
        cog = [round(v / MM, 3) for v in (mp.CenterOfMass or (0, 0, 0))]
        mat = None
        if m(doc, "GetType") == 1:
            try:
                g = qi(doc, "IPartDoc").GetMaterialPropertyName2("", "")
                mat = (g[0] if isinstance(g, tuple) else g) or None
            except Exception:
                pass
        return {"ok": True, "mass_kg": round(mp.Mass, 5), "volume_cm3": round(mp.Volume * 1e6, 3),
                "surface_area_cm2": round(mp.SurfaceArea * 1e4, 3), "center_of_mass_mm": cog,
                "density_kg_m3": round(mp.Density, 2), "material": mat,
                "note": None if mat or m(doc, "GetType") != 1 else "Malzeme atanmamış; varsayılan yoğunluk kullanıldı"}

    def t_set_custom_properties(self, properties: dict | None = None, delete: list | None = None) -> dict:
        """Özel özellik yazar/siler. Değer düz metin ya da bağlantı olabilir: '"SW-Mass@Parca.SLDPRT"' (kütle),
        '"SW-Material@Parca.SLDPRT"' (malzeme), '"D1@Çizim1@Parca.SLDPRT"' (ölçü) — model değişince güncellenir."""
        doc = self._doc(None)
        cpm = doc.Extension.CustomPropertyManager("")
        for k, v in (properties or {}).items():
            cpm.Add3(str(k), 30, str(v), 2)  # swCustomInfoText, swCustomPropertyReplaceValue
        for k in delete or []:
            cpm.Delete2(str(k))
        return {"ok": True, "set": list(properties or {}), "deleted": list(delete or [])}

    # ------------------------------------------------------------------ BOM ve teknik resim
    def t_export_bom(self, output_dir: str = "") -> dict:
        """Aktif montajın malzeme listesini (BOM) CSV + Excel olarak dışa aktarır."""
        doc = self._doc(2)
        rows: dict[tuple, dict] = {}

        def walk(comps, level):
            for c in comps:
                c = qi(c, "IComponent2")
                if c.IsSuppressed():
                    continue
                path = c.GetPathName()
                key = (level, path, c.ReferencedConfiguration)
                r = rows.get(key)
                if r is None:
                    md = qi(c.GetModelDoc2(), "IModelDoc2")
                    props, mat, mass = {}, "", None
                    if md is not None:
                        try:
                            cpm = md.Extension.CustomPropertyManager("")
                            names = cpm.GetNames() or ()
                            for n in names:
                                v = cpm.Get6(n, False, "", "", False, False)
                                props[n] = v[1] if isinstance(v, tuple) else v
                        except Exception:
                            pass
                        if m(md, "GetType") == 1:
                            try:
                                g = qi(md, "IPartDoc").GetMaterialPropertyName2("", "")
                                mat = (g[0] if isinstance(g, tuple) else g) or ""
                            except Exception:
                                pass
                        try:
                            mp = md.Extension.CreateMassProperty()
                            mass = round(qi(mp, "IMassProperty").Mass, 4) if mp is not None else None
                        except Exception:
                            pass
                    r = rows[key] = {"Seviye": level, "Parça No": os.path.splitext(os.path.basename(path))[0],
                                     "Tür": "Montaj" if path.lower().endswith(".sldasm") else "Parça",
                                     "Adet": 0, "Malzeme": mat, "Birim kütle (kg)": mass,
                                     "Açıklama": props.get("Description") or props.get("Açıklama") or "",
                                     "Dosya": path}
                r["Adet"] += 1
                kids = c.GetChildren() or ()
                if kids and path.lower().endswith(".sldasm"):
                    walk(kids, level + 1)

        with contextlib.suppress(Exception):  # yeni açılan montajda hafif bileşenler eksik sayılmasın
            qi(doc, "IAssemblyDoc").ResolveAllLightWeightComponents(False)
        walk(qi(doc, "IAssemblyDoc").GetComponents(True) or (), 1)
        out = Path(output_dir) if output_dir else paths.OUTPUT_DIR() / "bom"
        out.mkdir(parents=True, exist_ok=True)
        stem = _safe(os.path.splitext(m(doc, "GetTitle"))[0]) + time.strftime("_%Y%m%d_%H%M%S")
        data = list(rows.values())
        cols = ["Seviye", "Parça No", "Tür", "Adet", "Malzeme", "Birim kütle (kg)", "Açıklama", "Dosya"]
        csv_p = out / f"{stem}_BOM.csv"
        with open(csv_p, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, delimiter=";")
            w.writeheader(); w.writerows(data)
        files = [str(csv_p)]
        try:
            from openpyxl import Workbook
            wb = Workbook(); ws = wb.active; ws.title = "BOM"
            ws.append(cols)
            for r in data:
                ws.append([r[c] for c in cols])
            for col, wdt in zip("ABCDEFGH", (8, 28, 10, 7, 22, 16, 30, 60)):
                ws.column_dimensions[col].width = wdt
            xl = out / f"{stem}_BOM.xlsx"; wb.save(xl); files.append(str(xl))
        except Exception:
            pass
        return {"ok": True, "items": len(data), "total_qty": sum(r["Adet"] for r in data), "files": files,
                "rows": [{k: r[k] for k in ("Seviye", "Parça No", "Adet", "Malzeme")} for r in data][:60]}

    def t_create_drawing(self, export_pdf: bool = True, sheet: str = "A3") -> dict:
        """Aktif parça/montajdan 1. açı (ISO) 3 görünüş + izometrik teknik resim; ölçüleri ekler, PDF üretir."""
        doc = self._doc(None)
        if m(doc, "GetType") not in (1, 2):
            # aktif belge teknik resimse: açık parça/montajlardan sonuncusunu kullan
            cand = None
            for d in self._app().GetDocuments() or []:
                d = qi(d, "IModelDoc2")
                if d is not None and m(d, "GetType") in (1, 2) and d.Visible:
                    cand = d
            if cand is None:
                raise SwError("Teknik resim için parça ya da montaj açık olmalı")
            doc = self._activate(cand)
        model = self._model_path(doc)
        sw = self._app()
        tpl = m(sw, "GetUserPreferenceStringValue", SW_DEFAULT_TEMPLATE_DRAWING)
        paper = {"A4": 6, "A3": 8, "A2": 9, "A1": 10, "A0": 11}.get(sheet.upper(), SW_PAPER_A3)
        ddoc = qi(sw.NewDocument(tpl, paper, 0, 0), "IModelDoc2")
        if ddoc is None:
            raise SwError("Teknik resim belgesi oluşturulamadı")
        drw = qi(ddoc, "IDrawingDoc")
        if not drw.Create1stAngleViews2(model):
            raise SwError("Standart görünüşler oluşturulamadı")
        try:
            sheet_obj = qi(drw.GetCurrentSheet(), "ISheet")
            w, h = sheet_obj.GetSize()[1:3] if isinstance(sheet_obj.GetSize(), tuple) and len(sheet_obj.GetSize()) > 2 else (0.42, 0.297)
            drw.CreateDrawViewFromModelView3(model, "*Isometric", w * 0.8, h * 0.72, 0)
        except Exception:
            pass
        n_ann = 0
        try:
            # önce çizim için işaretli ölçüler; yoksa tüm model ölçüleri (işaretsizler dahil)
            for types in (32776, 32776 | 0x100000 | 0x2):
                ann = drw.InsertModelAnnotations3(0, types, True, True, False, False)
                n_ann = len(ann or ())
                if n_ann:
                    break
        except Exception:
            pass
        ddoc.EditRebuild3()
        ddoc.ViewZoomtofit2()
        stem = os.path.splitext(model)[0]
        drw_p = self._save_doc(ddoc, stem + ".SLDDRW")
        files = [drw_p]
        if export_pdf:
            pdf = stem + ".pdf"
            err = ddoc.SaveAs3(pdf, 0, SW_SAVE_SILENT)
            if err == 0 and os.path.exists(pdf):
                files.append(pdf)
        return {"ok": True, "files": files, "annotations": n_ann}

    # ------------------------------------------------------------------ ölçü tablolu parametrik prizma + konfigürasyonlar
    def _env_eval(self, expr, env: dict) -> float:
        from .param_drawing import _eval
        v = _eval(expr, env)
        if v is None:
            raise SwError(f"İfade hesaplanamadı: {expr}")
        return v

    @staticmethod
    def _eq_expr(expr: str, names) -> str:
        """'L2 + L1 / 2' -> '"L2" + "L1" / 2' (SolidWorks denklem sözdizimi)."""
        return re.sub(r"[A-Za-z_][A-Za-z0-9_]*", lambda mm: f'"{mm.group(0)}"' if mm.group(0) in names else mm.group(0),
                      str(expr))

    def _to_sketch(self, doc, p):
        sk = qi(doc.SketchManager.ActiveSketch, "ISketch")
        t = qi(sk.ModelToSketchTransform, "IMathTransform").ArrayData
        return [(p[0] * t[j] + p[1] * t[3 + j] + p[2] * t[6 + j] + t[9 + j]) * (t[12] or 1) for j in range(3)]

    def t_create_parametric_part(self, spec: dict) -> dict:
        """Global değişkenli prizmatik parça: gövde (boy x yükseklik x genişlik) + delik grupları (doğrusal çoğaltma)
        + her tablo satırı için konfigürasyon. spec: param_drawing.build_spec çıktısı ya da aynı biçimde elle."""
        v = {k: float(x) for k, x in (spec.get("variables") or {}).items()}
        names = set(v)
        body = spec.get("body") or {}
        configs = spec.get("configurations") or []
        for k in ("length", "height", "width"):
            if body.get(k) not in v:
                raise SwError(f"body.{k} bir değişken adı olmalı ({', '.join(v)})")
        # en çok delik içeren satırla kur (çoğaltma adedi en az 2 olsun), sonra satırlar konfigürasyon olur
        build = v
        if configs:
            def score(c):
                env = dict(v, **c["values"])
                return sum(self._env_eval(g.get("count", "1"), env) for g in spec.get("hole_groups") or [])
            build = dict(v, **max(configs, key=score)["values"])
        L, H, W = build[body["length"]], build[body["height"]], build[body["width"]]
        sw = self._app()
        prev = sw.GetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE)
        sw.SetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE, False)
        links: list[tuple[str, str]] = []
        made = []
        try:
            self.t_new_part()
            doc = self._doc()
            # gövde: Front düzleminde (0,0)-(L,H) dikdörtgen, sol-alt köşe sabit, Z'de simetrik W
            self.t_create_sketch(plane="Front")
            sm = doc.SketchManager
            segs = sm.CreateCornerRectangle(0, 0, 0, L * MM, H * MM, 0) or ()
            lines = [qi(s, "ISketchSegment") for s in segs]
            horiz = [s for s in lines if abs(qi(s, "ISketchLine").GetStartPoint2().Y - qi(s, "ISketchLine").GetEndPoint2().Y) < 1e-9]
            vert = [s for s in lines if s not in horiz]
            bottom = min(horiz, key=lambda s: qi(s, "ISketchLine").GetStartPoint2().Y)
            left = min(vert, key=lambda s: qi(s, "ISketchLine").GetStartPoint2().X)
            pts = [qi(qi(left, "ISketchLine").GetStartPoint2(), "ISketchPoint"), qi(qi(left, "ISketchLine").GetEndPoint2(), "ISketchPoint")]
            origin_pt = min(pts, key=lambda p_: p_.Y)
            doc.ClearSelection2(True)
            origin_pt.Select4(False, nothing())
            doc.SketchAddConstraints("sgFIXED")
            doc.ClearSelection2(True)
            links.append((self._dim_seg(doc, bottom), f'"{body["length"]}"'))
            links.append((self._dim_seg(doc, left), f'"{body["height"]}"'))
            doc.SketchManager.InsertSketch(True)
            self._close_sketch_and_select(doc)
            feat = doc.FeatureManager.FeatureExtrusion3(True, False, False, 6, 0, W * MM, 0, False, False, False,
                                                        False, 0, 0, False, False, False, False, True, True, True,
                                                        0, 0, False)
            if feat is None:
                raise SwError("Gövde ekstrüzyonu başarısız")
            links.append((self._depth_dim(feat), f'"{body["width"]}"'))
            made.append("gövde")
            rows_env = [dict(v, **c["values"]) for c in configs] or [v]
            for g in spec.get("hole_groups") or []:
                min_cnt = min(self._env_eval(g.get("count") or "1", e) for e in rows_env)
                made.append(self._param_hole_group(doc, g, build, body, links, names, min_cnt))
            for k, val in v.items():
                self._set_eq(doc, k, val)
            for dim, expr in links:
                self._set_eq(doc, dim, expr)
            doc.EditRebuild3()
            cfg_res, table_file = [], None
            if configs:
                self._apply_values(doc, configs[0]["values"])
                table_file = self._store_table(doc, spec)
                if spec.get("make_configurations"):
                    cfg_res = self._make_configurations(doc, configs)
            doc.ShowNamedView2("*Isometric", 7)
            doc.ViewZoomtofit2()
        finally:
            sw.SetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE, bool(prev))
        out = {"ok": True, "features": made, "global_variables": v, "linked_dimensions": len(links),
               "table_rows": [c["name"] for c in configs], "active_row": configs[0]["name"] if configs else None,
               "table_file": table_file, "configurations": cfg_res,
               "hint": "Başka bir satıra geçmek için apply_table_row(row='...'), her satırı ayrı dosya yapmak için export_table_family()."}
        if spec.get("name"):
            with contextlib.suppress(Exception):
                self.t_set_custom_properties({"Açıklama": spec["name"]})
        return out

    def _cyl_count(self, doc, dia_mm: float) -> int:
        g = self._scan(doc)
        return sum(1 for f in g["faces"].values() if f["type"] == "cylinder"
                   and abs(qi(qi(f["_obj"], "IFace2").GetSurface(), "ISurface").CylinderParams[6] * 2 / MM - dia_mm) < 0.01)

    def _param_hole_group(self, doc, g: dict, env: dict, body: dict, links: list, names: set,
                          min_cnt: float = 2) -> str:
        H = env[body["height"]]
        face = {"left_end": "left", "right_end": "right"}.get(g.get("face"), g.get("face") or "top")
        dia = self._env_eval(g["diameter"], env)
        cnt = int(round(self._env_eval(g.get("count") or "1", env)))
        off = self._env_eval(g.get("first_offset") or "0", env) if face not in ("left", "right") else 0
        sp = self._env_eval(g.get("spacing") or "0", env) if cnt > 1 else 0
        fc = self._face_by_side(doc, face)
        x_face, y_face, z_face = fc["_pt"]
        yc = H * float(g.get("y_frac") or 0.5) * MM  # delik ekseninin yüksekliği (varsayılan orta)
        if face in ("left", "right"):
            p = (x_face, yc, 0.0)
        elif face in ("top", "bottom"):
            p = (off * MM, y_face, 0.0)
        else:
            p = (off * MM, yc, z_face)
        # yüzü nesnesiyle seç (nokta ile seçim, nokta kenara denk gelirse komşu yüzü seçebiliyor)
        if self._sketch_active(doc):
            doc.SketchManager.InsertSketch(True)
        doc.ClearSelection2(True)
        if not qi(fc["_obj"], "IEntity").Select4(False, nothing()):
            raise SwError(f"{face} yüzü seçilemedi")
        doc.SketchManager.InsertSketch(True)
        doc.SketchManager.AddToDB = True
        sp_ = self._to_sketch(doc, p)
        circ = doc.SketchManager.CreateCircleByRadius(sp_[0], sp_[1], 0, dia / 2 * MM)
        if circ is None:
            raise SwError(f"{g.get('what')}: daire çizilemedi")
        links.append((self._dim_seg(doc, circ), self._eq_expr(g["diameter"], names)))
        depth = str(g.get("depth") or "through")
        if depth == "through":
            self.t_extrude_cut(through_all=True)
        else:
            dexpr = {"half_height": f"{body['height']} / 2", "half_width": f"{body['width']} / 2",
                     "channel": f"{body['height']} * 0.6"}.get(depth, depth)
            self.t_extrude_cut(depth_mm=self._env_eval(dexpr, env))
            links.append((self._depth_dim(self._last_feature(doc)), self._eq_expr(dexpr, names)))
        cut_feat = self._last_feature(doc)
        if cnt > 1 and sp > 0:
            before = self._cyl_count(doc, dia)

            def x_edge():  # geri alma (undo) sonrası eski kenar nesneleri geçersiz olur: her denemede yeniden tara
                g_ = self._scan(doc)
                xs = [e for e in g_["edges"].values()
                      if e["type"] == "line" and e["dir"] and abs(abs(e["dir"][0]) - 1) < 1e-3]
                if not xs:
                    raise SwError("Çoğaltma yönü için X kenarı bulunamadı")
                return max(xs, key=lambda e_: e_["length_mm"])
            for want_pos_x in (True, False):  # önce +X yönü, kopyalar gövdeden taşarsa ters yön
                e = x_edge()
                flip = (e["dir"][0] < 0) if want_pos_x else (e["dir"][0] >= 0)
                cut_feat = self._last_feature(doc)
                doc.ClearSelection2(True)
                sd = qi(qi(doc.SelectionManager, "ISelectionMgr").CreateSelectData(), "ISelectData")
                sd.Mark = 1
                qi(e["_obj"], "IEntity").Select4(True, sd)
                qi(cut_feat, "IFeature").Select2(True, 4)
                pat = doc.FeatureManager.FeatureLinearPattern5(cnt, sp * MM, 1, 0, bool(flip), False, "NULL", "NULL",
                                                               False, False, False, False, True, False, False, False,
                                                               False, False, 0, 0, False, False)
                doc.ClearSelection2(True)
                if pat is None:
                    continue
                if self._cyl_count(doc, dia) >= before + cnt - 1:  # tüm kopyalar gövdenin içinde
                    break
                doc.EditUndo2(1)
                pat = None
            if pat is None:
                raise SwError(f"{g.get('what')}: doğrusal çoğaltma oluşturulamadı")
            cexpr = self._eq_expr(g["count"], names)
            if min_cnt < 2:  # bazı satırlarda tek delik: çoğaltmayı denklemle bastır
                links.append((qi(pat, "IFeature").Name,
                              f'IIF({cexpr} < 2 , "suppressed" , "unsuppressed")'))
                cexpr = f"IIF({cexpr} < 2 , 2 , {cexpr})"
            for d in self._feat_dims(pat):
                if abs(d["value"] - cnt) < 1e-6 and cnt != round(sp, 6):
                    links.append((d["name"], cexpr))
                elif abs(d["value"] - sp) < 1e-6:
                    links.append((d["name"], self._eq_expr(g["spacing"], names)))
        return f"{g.get('what', 'delik')} x{cnt}"

    def _apply_values(self, doc, values: dict):
        for k, val in values.items():
            self._set_eq(doc, k, val)
        doc.EditRebuild3()
        doc.ForceRebuild3(False)

    def _store_table(self, doc, spec: dict) -> str:
        import json as _json
        d = paths.OUTPUT_DIR() / "models" / "tables"
        d.mkdir(parents=True, exist_ok=True)
        f = d / f"{_safe(spec.get('name') or 'parca')}_{time.strftime('%Y%m%d_%H%M%S')}.json"
        f.write_text(_json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
        self.t_set_custom_properties({"NF_Tablo": str(f)})
        return str(f)

    def _load_table(self, doc) -> dict:
        import json as _json
        cpm = doc.Extension.CustomPropertyManager("")
        r = cpm.Get6("NF_Tablo", False, "", "", False, False)
        path = r[2] if isinstance(r, tuple) and len(r) > 2 else None
        if not path or not os.path.exists(path):
            vals = r if isinstance(r, tuple) else ()
            path = next((x for x in vals if isinstance(x, str) and x.endswith(".json") and os.path.exists(x)), None)
        if not path:
            raise SwError("Bu parçada ölçü tablosu yok (create_parametric_part ile oluşturulmalı)")
        return _json.loads(Path(path).read_text(encoding="utf-8"))

    def t_apply_table_row(self, row: str) -> dict:
        """Ölçü tablosundaki bir satırı (ör. 'M6' ya da 'Model-3') etkin yapar: global değişkenler o satırın değerlerini alır."""
        doc = self._doc()
        spec = self._load_table(doc)
        rows = {c["name"].lower(): c for c in spec.get("configurations") or []}
        c = rows.get(str(row).strip().lower())
        if c is None:
            raise SwError(f"Satır yok: {row}. Mevcut: {', '.join(x['name'] for x in spec['configurations'])}")
        self._apply_values(doc, c["values"])
        self.t_set_custom_properties({"Model": c["name"]})
        return {"ok": True, "row": c["name"], "values": c["values"], "size_mm": self._doc_size_mm(doc)}

    def t_export_table_family(self, output_dir: str = "") -> dict:
        """Tablodaki her satır için ayrı SLDPRT kopyası kaydeder (satır adıyla)."""
        doc = self._doc()
        spec = self._load_table(doc)
        out = Path(output_dir) if output_dir else paths.OUTPUT_DIR() / "models" / _safe(spec.get("name") or "aile")
        out.mkdir(parents=True, exist_ok=True)
        files = []
        for c in spec["configurations"]:
            self._apply_values(doc, c["values"])
            self.t_set_custom_properties({"Model": c["name"]})
            p = str(out / f"{_safe(c['name'])}.SLDPRT")
            err = doc.SaveAs3(p, 0, SW_SAVE_SILENT | 2)  # sessiz + kopya olarak kaydet
            if err == 0 and os.path.exists(p):
                files.append(p)
        first = spec["configurations"][0]
        self._apply_values(doc, first["values"])
        return {"ok": bool(files), "files": files, "folder": str(out)}

    def _make_configurations(self, doc, configs: list[dict]) -> list[str]:
        """Her tablo satırı için konfigürasyon; satıra göre değişen global değişkenler konfigürasyona özel olur."""
        cm = doc.ConfigurationManager
        names = []
        for c in configs:
            cfg = cm.AddConfiguration2(str(c["name"]), "", "", 0, "", str(c["name"]), True)
            if cfg is None:
                raise SwError(f"Konfigürasyon eklenemedi: {c['name']}")
            names.append(str(c["name"]))
        import pythoncom
        from win32com.client import VARIANT
        varying = [k for k in configs[0]["values"] if len({c["values"][k] for c in configs}) > 1]
        failed = []
        for c in configs:
            name = str(c["name"])
            doc.ShowConfiguration2(name)
            em = self._eqm(doc)
            idx = {em.Equation(i).split("=")[0].strip().strip('"'): i for i in range(em.GetCount())}
            for k in varying:
                if k not in idx:
                    continue
                txt = f'"{k}" = {self._fmt(c["values"][k])}'
                r = em.SetEquationAndConfigurationOption(idx[k], txt, 1, VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_BSTR, [name]))
                if r < 0:
                    failed.append(f"{name}:{k}")
            doc.EditRebuild3()
        if failed:
            raise SwError("Konfigürasyona özel değer yazılamadı: " + ", ".join(failed[:10]))
        doc.ShowConfiguration2(names[0])
        doc.EditRebuild3()
        return names


    # ------------------------------------------------------------------ tasarım bilgisi + ölçerek doğrulama
    def t_design_knowledge(self, query: str, process: str = "") -> dict:
        """Kaynaklı tasarım kuralları ve sayılar (DFM, tolerans, bağlantı, malzeme). Sayı uydurma: kartta yoksa yok."""
        from . import design_check as dc
        hits = dc.search(query, process or None)
        if not hits:
            return {"ok": False, "error": "Bu konuda bilgi kartı yok"}
        return {"ok": True, "process": process or dc.guess_process(query),
                "cards": [{"id": c["id"], "title": c["title"], "content": dc.card_brief(c)} for c in hits],
                "rule": "Sınır değerleri yalnız kartın Sayılar tablosundan al; kartta yoksa 'kaynak yok' de."}

    def _measure_part(self, doc) -> dict:
        part = qi(doc, "IPartDoc")
        bodies = part.GetBodies2(0, True) or ()
        out: dict[str, Any] = {"solid_bodies": len(bodies)}
        box = part.GetPartBox(True) if bodies else None
        if box:
            out["bbox"] = [round((box[i + 3] - box[i]) / MM, 4) for i in range(3)]
        with contextlib.suppress(Exception):
            mp = self.t_get_mass_properties()
            out["volume_mm3"] = float(mp["volume_cm3"]) * 1000
            out["mass_g"] = float(mp["mass_kg"]) * 1000
        cyl = {}
        for b in (qi(x, "IBody2") for x in bodies):
            for f in (qi(x, "IFace2") for x in (b.GetFaces() or ())):
                srf = qi(f.GetSurface(), "ISurface")
                if not srf.IsCylinder():
                    continue
                p = srf.CylinderParams
                d = round(2 * p[6] / MM, 3)
                ax = [round(v, 3) for v in p[3:6]]
                if ax[0] < 0 or (ax[0] == 0 and (ax[1] < 0 or (ax[1] == 0 and ax[2] < 0))):
                    ax = [-v for v in ax]
                # eksen çizgisini tek noktaya indir (eksene dik izdüşüm) -> aynı deliğin parçalı yüzleri tek sayılır
                o = [v / MM for v in p[0:3]]
                t = sum(a * b for a, b in zip(o, ax))
                foot = tuple(round(o[i] - t * ax[i], 1) for i in range(3))
                cyl[(d, tuple(ax), foot)] = 1
        out["cylinders"] = sorted(k[0] for k in cyl)
        return out

    def t_verify_part(self, checks: list) -> dict:
        """Aktif parçayı istenen ölçülerle ölçerek karşılaştırır (GEÇTİ/KALDI/ÖLÇÜLEMEDİ/AÇIK)."""
        from . import design_check as dc
        doc = self._doc(None)
        if m(doc, "GetType") != 1:
            raise SwError("Doğrulama için aktif belge parça olmalı")
        doc.ForceRebuild3(False)
        meas = self._measure_part(doc)
        rows = []
        for i, c in enumerate(checks or []):
            what = str(c.get("what", "")).lower()
            nom = c.get("nominal")
            if nom is None:  # model "count"/"value"/"diameter" adıyla verebiliyor
                nom = c.get("count") if what == "hole_count" else c.get("value", c.get("diameter") if what == "hole_diameter" else None)
            if nom is None:
                rows.append({"id": c.get("id") or f"D{i + 1}", "what": what, "nominal": None, "tolerance": None,
                             "measured": None, "how": "beklenen değer (nominal) verilmedi"})
                continue
            val, how = None, ""
            bb = meas.get("bbox")
            if what in ("bbox_x", "bbox_y", "bbox_z") and bb:
                val, how = bb["xyz".index(what[-1])], "sınır kutusu (GetPartBox)"
            elif what == "volume_mm3":
                val, how = meas.get("volume_mm3"), "kütle özellikleri hacmi"
            elif what == "mass_g":
                val, how = meas.get("mass_g"), "kütle özellikleri"
            elif what == "solid_bodies":
                val, how = meas["solid_bodies"], "katı gövde sayısı"
            elif what in ("hole_diameter", "hole_count"):
                ds = meas.get("cylinders") or []
                if what == "hole_diameter" and ds and nom is not None:
                    val, how = min(ds, key=lambda d: abs(d - float(nom))), "en yakın silindirik yüz çapı"
                elif what == "hole_count":
                    dia = c.get("diameter")
                    sel = [d for d in ds if dia is None or abs(d - float(dia)) <= 0.01]
                    val, how = len(sel), f"ayrı eksenli silindir sayısı{f' (Ø{dia})' if dia else ''}"
            if val is None and not how:
                how = f"'{what}' ölçülemiyor (bbox_x/y/z, volume_mm3, mass_g, solid_bodies, hole_diameter, hole_count)"
            rows.append({"id": c.get("id") or f"D{i + 1}", "what": what, "nominal": nom,
                         "tolerance": c.get("tolerance"), "measured": val, "how": how})
        try:
            tab, counts = dc.table(rows)
        except ValueError as e:
            raise SwError(str(e)) from e
        all_ok = counts["GEÇTİ"] == len(tab) and tab
        return {"ok": True, "passed": bool(all_ok), "summary": ", ".join(f"{v} {k}" for k, v in counts.items()),
                "rows": tab, "measured": {k: v for k, v in meas.items() if k != "cylinders"},
                "cylinder_diameters": sorted(set(meas.get("cylinders") or []))[:30],
                "rule": "KALDI ya da ÖLÇÜLEMEDİ varsa parça 'tamam' denmez."}


TOOL_SPECS_EXTRA: list[dict] = [
    {"name": "design_knowledge", "description": "Kaynaklı tasarım kuralları ve sayıları (DFM: CNC freze/torna, enjeksiyon, sac, FDM/SLA/SLS, döküm, kaynak; tolerans/geçme, cıvata/diş, rulman, malzeme...). Üretilebilirlik, et kalınlığı, çıkma açısı, köşe radyüsü, boşluk sorularında önce bunu çağır; sayıyı karttan al, uydurma.",
     "parameters": {"type": "object", "properties": {"query": {"type": "string"}, "process": {"type": "string", "enum": ["", "enjeksiyon", "cnc_freze", "cnc_torna", "sac", "fdm", "sla", "sls", "dokum", "kaynak"]}}, "required": ["query"]}},
    {"name": "verify_part", "description": "Aktif parçayı ÖLÇEREK doğrular: her satır {id, what: bbox_x|bbox_y|bbox_z|volume_mm3|mass_g|solid_bodies|hole_diameter|hole_count, nominal, tolerance: '±0.1' | '+0.2/-0.1' | '±1%' | '', diameter (hole_count için)}. Sonuç tablosu GEÇTİ/KALDI/ÖLÇÜLEMEDİ/AÇIK. Parça bitti demeden önce kullan.",
     "parameters": {"type": "object", "properties": {"checks": {"type": "array", "items": {"type": "object"}}}, "required": ["checks"]}},
    {"name": "build_assembly_structure", "description": "PROJE/MONTAJ: proje tanımından parça + alt montaj + ana montaj ağacını kurar ve kaydeder. structure = {name, components:[{name, quantity, position_mm:[x,y,z], color, part:{type: box|cylinder|standard|step, ...ölçüler (cylinder: diameter_mm, height_mm, bore_mm), part_type, size, file, material, color}} | {name, components:[...]} (alt montaj) | {name, file}]}. YERLEŞİM: position_mm parçanın MERKEZİDİR. Silindir/mil/kasnak/rulman/flanş Top düzleminde kurulur, ekseni Y'dir: aynı mile takılanlarda x=0, z=0, y=parçanın eksen boyunca merkezi (ör. 200 mm mil y=100; 30 mm kasnak mil ortasında y=100; 14 mm rulmanlar y=7 ve y=193). Renk için component ya da part içinde color: 'mavi'. Dönel parçalarda (mil, kasnak, disk, burç) csg KULLANMA: type: cylinder, diameter_mm, height_mm (eksen boyu), bore_mm (delik).",
     "parameters": {"type": "object", "properties": {"structure": {"type": "object"}}, "required": ["structure"]}},
    {"name": "create_parametric_part", "description": "Ölçü tablolu prizmatik parça: global değişkenler, gövde (boy/yükseklik/genişlik değişkenleri), delik grupları (yüz, çap, derinlik, adet, ilk konum, aralık; ifadeler değişken adlarıyla) ve her satır için konfigürasyon.",
     "parameters": {"type": "object", "properties": {"spec": {"type": "object", "description": "{variables:{A:15.25,...}, body:{length:'L',height:'D',width:'C'}, hole_groups:[{what, face:left_end|right_end|top|bottom|front|back, diameter:'B', depth:'through|half_height|D/2', count:'N', first_offset:'L2', spacing:'L1'}], configurations:[{name:'<satır adı>', values:{...}}]}"}}, "required": ["spec"]}},
    {"name": "apply_table_row", "description": "Ölçü tablolu parçada bir satırı/modeli etkin yapar (row = tablodaki model/satır adı).",
     "parameters": {"type": "object", "properties": {"row": {"type": "string"}}, "required": ["row"]}},
    {"name": "export_table_family", "description": "Ölçü tablosundaki her satırı ayrı parça dosyası olarak kaydeder.",
     "parameters": {"type": "object", "properties": {"output_dir": {"type": "string"}}}},
    {"name": "open_document", "description": "Kayıtlı SLDPRT/SLDASM/SLDDRW dosyasını açıp etkin yapar (alt montajda mate eklemek için).",
     "parameters": {"type": "object", "properties": {"file_path": {"type": "string"}}, "required": ["file_path"]}},
    {"name": "set_color", "description": "RENK/BOYA: aktif parçayı ya da montajda bir bileşeni boyar. color: 'mavi', 'kırmızı', 'turuncu', 'gri' ya da '#3366cc'; component: montajda bileşen adı (ör. 'Kasnak').",
     "parameters": {"type": "object", "properties": {"color": {"type": "string"}, "component": {"type": "string"}}, "required": ["color"]}},
    {"name": "create_metal_table", "description": "METAL MASA/TEZGAH: kaynaklı kare/dikdörtgen profil çerçeve (4 ayak + üst kuşak, isteğe bağlı alt kuşak) ve bükümlü sac tabladan montaj kurar, boyar ve kaydeder. Masa, tezgah, sehpa, çalışma masası isteklerinde bunu kullan. stretcher: none | ring (alt çevre kuşağı) | h (yan kuşaklar + ortada boyuna kuşak).",
     "parameters": {"type": "object", "properties": {"length_mm": {"type": "number"}, "width_mm": {"type": "number"},
        "height_mm": {"type": "number"}, "profile_size": {"type": "string", "description": "ör. '40 x 40 x 4', '30 x 30 x 2.6'"},
        "profile": {"type": "string", "description": "'square tube' (varsayılan) ya da 'rectangular tube'"},
        "top_thickness_mm": {"type": "number"}, "top_flange_mm": {"type": "number", "description": "tabla kenar bükümü (0 = düz)"},
        "stretcher": {"type": "string", "enum": ["none", "ring", "h"]}, "stretcher_height_mm": {"type": "number"},
        "leg_inset_mm": {"type": "number", "description": "ayakların kuşaktan içeri çekilmesi"},
        "frame_color": {"type": "string"}, "top_color": {"type": "string"}, "name": {"type": "string"}}}},
    {"name": "update_metal_table", "description": "MEVCUT METAL MASAYI DEĞİŞTİR: aktif masa montajının ölçülerini (boy, en, yükseklik, profil, kuşak, tabla, renk) yerinde günceller. changes ör. {\"length_mm\": 1500, \"stretcher\": \"h\"}. Anahtarlar create_metal_table ile aynı.",
     "parameters": {"type": "object", "properties": {"changes": {"type": "object"}, "defaults_if_missing": {"type": "object"}}, "required": ["changes"]}},
    {"name": "new_assembly", "description": "Yeni boş montaj belgesi açar.", "parameters": {"type": "object", "properties": {}}},
    {"name": "insert_component", "description": "Aktif montaja kayıtlı parça/montaj dosyası ekler (konum mm).",
     "parameters": {"type": "object", "properties": {"file_path": {"type": "string"}, "x_mm": {"type": "number"},
                                                     "y_mm": {"type": "number"}, "z_mm": {"type": "number"}},
                    "required": ["file_path"]}},
    {"name": "list_components", "description": "Aktif montajdaki bileşenleri listeler (ad, dosya, sabit mi).",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "list_component_faces", "description": "Montajdaki bir bileşenin yüzlerini (F#, tip, çap, normal, montaj koordinatı) listeler.",
     "parameters": {"type": "object", "properties": {"component": {"type": "string"}}, "required": ["component"]}},
    {"name": "add_mate", "description": "İki bileşen arasında mate. face: F# veya top|bottom|front|back|right|left|cylinder_smallest|cylinder_largest. mate_type: coincident|concentric|parallel|perpendicular|tangent|distance|angle.",
     "parameters": {"type": "object", "properties": {
         "component1": {"type": "string"}, "face1": {"type": "string"}, "component2": {"type": "string"},
         "face2": {"type": "string"}, "mate_type": {"type": "string", "enum": list(MATE_TYPES)},
         "distance_mm": {"type": "number"}, "angle_deg": {"type": "number"}, "flip": {"type": "boolean"},
         "align": {"type": "string", "enum": ["closest", "aligned", "anti_aligned"]}},
         "required": ["component1", "face1", "component2", "face2"]}},
    {"name": "check_interference", "description": "Aktif montajda çakışma (girişim) kontrolü.", "parameters": {"type": "object", "properties": {}}},
    {"name": "import_step", "description": "STEP/IGES dosyasını açar, FeatureWorks ile özellik ağacına (çizim+ekstrüzyon/delik) çevirir ve ölçüleri global değişkenlere bağlar.",
     "parameters": {"type": "object", "properties": {"file_path": {"type": "string"}, "recognize": {"type": "boolean"},
                                                     "parametrize": {"type": "boolean"}}, "required": ["file_path"]}},
    {"name": "link_global_variables", "description": "Verilen değişkenleri ({\"a\": 25, \"b\": 50}) aktif parçada global değişken yapar ve değeri tutan her ölçüyü o değişkene bağlar (=\"a\").",
     "parameters": {"type": "object", "properties": {"variables": {"type": "object"}, "kinds": {"type": "object", "description": "{değişken: \"Ø\" çap | \"R\" yarıçap | \"\" uzunluk}"}}, "required": ["variables"]}},
    {"name": "parametrize_dimensions", "description": "MEVCUT MODELİ PARAMETRİK/OTONOM YAP: aktif parçanın (montajda her parçanın) ölçülerini global değişkenlere bağlar. names: 'letters' (A, B, C…), 'descriptive' ya da {\"D1@Çizim1\": \"Boy\"}; merge_equal: eşit ölçüler tek değişken (yalnız kullanıcı isterse true). Sonra set_global_variables ile değiştir.",
     "parameters": {"type": "object", "properties": {"names": {"description": "'letters' | 'descriptive' | {ölçü_adı: değişken_adı}"},
                                                     "merge_equal": {"type": "boolean"}, "prefix": {"type": "string"}}}},
    {"name": "set_material", "description": "Aktif parçaya malzeme atar (SOLIDWORKS malzeme kütüphanesindeki ad, ör. 'AISI 304').",
     "parameters": {"type": "object", "properties": {"material": {"type": "string"}, "database": {"type": "string"}},
                    "required": ["material"]}},
    {"name": "get_mass_properties", "description": "Aktif parça/montajın kütle, hacim, yüzey alanı ve ağırlık merkezi.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "set_custom_properties", "description": "Belgeye özel özellik yazar/siler (ör. {\"Açıklama\": \"Flanş\", \"ParçaNo\": \"P-001\"}). Modele bağlı değer: '\"SW-Mass@<dosya adı>\"' kütle, '\"SW-Material@<dosya adı>\"' malzeme, '\"D1@Çizim1@<dosya adı>\"' ölçü.",
     "parameters": {"type": "object", "properties": {"properties": {"type": "object"}, "delete": {"type": "array", "items": {"type": "string"}}}}},
    {"name": "export_bom", "description": "Aktif montajın malzeme listesini (BOM) CSV ve Excel olarak kaydeder.",
     "parameters": {"type": "object", "properties": {"output_dir": {"type": "string"}}}},
    {"name": "create_drawing", "description": "Aktif modelden ISO (1. açı) 3 görünüş + izometrik teknik resim, model ölçüleri ve PDF.",
     "parameters": {"type": "object", "properties": {"export_pdf": {"type": "boolean"},
                                                     "sheet": {"type": "string", "enum": ["A4", "A3", "A2", "A1", "A0"]}}}},
    {"name": "save_document", "description": "Aktif belgeyi kaydeder (varsayılan output\\models).",
     "parameters": {"type": "object", "properties": {"name": {"type": "string"}, "folder": {"type": "string"}}}},
]


def install(bridge_cls, specs: list) -> None:
    for k, v in ExtraTools.__dict__.items():
        if callable(v) and not k.startswith("__"):
            setattr(bridge_cls, k, v)
    names = {s["name"] for s in specs}
    specs.extend(s for s in TOOL_SPECS_EXTRA if s["name"] not in names)

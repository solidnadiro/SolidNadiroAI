"""Salt-okunur model inceleme araçları (UPGRADE_PLAN Faz 1).

Ajan bir işe başlamadan önce modeli tahmin etmek yerine buradan okur. Hiçbir araç modeli değiştirmez.
Tüm metotlar SwBridge'in COM iş parçacığında çalışır (install ile eklenir). COM erişimi `qi`/`m` üzerinden yapılır,
böylece testlerde sahte (mock) nesnelerle çalışır.
"""
from __future__ import annotations

import contextlib
from typing import Any

from .sw_tools import MM, SW_DOC_TYPES, SwError, m, qi  # noqa: F401

UNITS = {0: "mm", 1: "cm", 2: "m", 3: "inch", 4: "feet", 5: "feet-inch"}
SKETCH_STATUS = {1: "unknown", 2: "under_defined", 3: "fully_defined", 4: "over_defined",
                 5: "no_solution", 6: "invalid_solution", 7: "autosolve_off"}
SUPPRESSION = {0: "suppressed", 1: "lightweight", 2: "fully_resolved", 3: "resolved", 4: "fully_lightweight"}
# swSelectType_e
SEL_TYPES = {1: "edge", 2: "face", 3: "vertex", 4: "plane", 9: "sketch", 10: "sketch_segment", 11: "sketch_point",
             20: "component", 22: "feature", 76: "solid_body", 151: "sheet_body"}
NOISE = {"OriginProfileFeature", "MaterialFolder", "HistoryFolder", "SensorFolder", "DocsFolder", "DetailCabinet",
         "EnvFolder", "InkMarkupFolder", "EqnFolder", "CommentsFolder", "FavoriteFolder", "SelectionSetFolder",
         "MateReferenceGroupFolder", "AmbientLight", "DirectionLight", "CameraFolder", "SpotLight", "PointLight",
         "BlockFolder", "LiveSectionFolder", "NotesAreaFtrFolder", "SurfaceBodyFolder", "SolidBodyFolder"}


def _mm(v) -> float:
    return round(float(v) / MM, 3)


def _box(b) -> list[float] | None:
    """SolidWorks kutusu [x1,y1,z1,x2,y2,z2] (m) -> boyut [X,Y,Z] mm."""
    if not b or len(b) < 6:
        return None
    return [round(abs(float(b[i + 3]) - float(b[i])) / MM, 2) for i in range(3)]


def _err(f) -> tuple[int, bool]:
    with contextlib.suppress(Exception):
        r = f.GetErrorCode2()
        code, warn = r if isinstance(r, tuple) else (r, False)
        return int(code or 0), bool(warn)
    return 0, False


def _suppressed(f) -> bool:
    with contextlib.suppress(Exception):
        return bool(m(f, "IsSuppressed"))
    return False


def _features(doc, depth: int = 1):
    """(seviye, IFeature) üreteci; alt unsurlara `depth` seviyesine kadar iner."""
    def walk(f, lvl):
        while f is not None:
            yield lvl, f
            if lvl + 1 < depth:
                with contextlib.suppress(Exception):
                    yield from walk(qi(f.GetFirstSubFeature(), "IFeature"), lvl + 1)
            f = qi(f.GetNextSubFeature(), "IFeature") if lvl else qi(f.GetNextFeature(), "IFeature")
    yield from walk(qi(doc.FirstFeature(), "IFeature"), 0)


def _props(cpm) -> dict[str, dict]:
    """CustomPropertyManager -> {ad: {value, resolved}}."""
    out: dict[str, dict] = {}
    if cpm is None:
        return out
    for n in (m(cpm, "GetNames") or ()):
        raw = res = ""
        with contextlib.suppress(Exception):
            r = cpm.Get6(n, False, "", "", False, False)
            strs = [x for x in (r if isinstance(r, tuple) else (r,)) if isinstance(x, str)]
            if strs:
                raw, res = strs[0], strs[-1]
        out[str(n)] = {"value": raw, "resolved": res}
    return out


def _pick(props: dict, *keys) -> str:
    low = {k.lower(): v["resolved"] or v["value"] for k, v in props.items()}
    return next((low[k] for k in keys if low.get(k)), "")


def _material(doc, config: str = "") -> str:
    with contextlib.suppress(Exception):
        g = qi(doc, "IPartDoc").GetMaterialPropertyName2(config, "")
        return str((g[0] if isinstance(g, tuple) else g) or "")
    return ""


class InspectTools:
    # ------------------------------------------------------------------ 1) belge
    def t_inspect_active_doc(self) -> dict:
        doc = self._active()
        if doc is None:
            return {"ok": True, "active_doc": None}
        units = None
        with contextlib.suppress(Exception):
            u = m(doc, "GetUnits")
            units = UNITS.get(int(u[0] if isinstance(u, (tuple, list)) else u), "?")
        active = None
        with contextlib.suppress(Exception):
            active = m(qi(doc.GetActiveConfiguration(), "IConfiguration"), "Name")
        dirty = None
        with contextlib.suppress(Exception):
            dirty = bool(m(doc, "GetSaveFlag"))
        return {"ok": True, "title": m(doc, "GetTitle"), "path": m(doc, "GetPathName") or None,
                "type": SW_DOC_TYPES.get(m(doc, "GetType"), "?"), "active_configuration": active,
                "configurations": list(m(doc, "GetConfigurationNames") or ()), "units": units,
                "unsaved_changes": dirty}

    # ------------------------------------------------------------------ 2) unsur ağacı
    def t_inspect_feature_tree(self, max_depth: int = 3) -> dict:
        doc = self._active()
        if doc is None:
            return {"ok": True, "active_doc": None}
        tree, errors, sketches, seen = [], [], [], set()
        for lvl, f in _features(doc, max(1, int(max_depth))):
            t = m(f, "GetTypeName2")
            if t in NOISE:
                continue
            name = m(f, "Name")
            if name in seen:  # emilen eskizler hem üst düzeyde hem unsurun altında gelir
                continue
            seen.add(name)
            code, warn = _err(f)
            item: dict[str, Any] = {"name": name, "type": t, "level": lvl}
            if _suppressed(f):
                item["suppressed"] = True
            if code:
                item["error_code"] = code
                errors.append({"feature": name, "type": t, "code": code, "warning": warn})
            if t in ("ProfileFeature", "3DProfileFeature"):
                with contextlib.suppress(Exception):
                    st = SKETCH_STATUS.get(int(qi(f.GetSpecificFeature2(), "ISketch").GetConstrainedStatus()), "unknown")
                    item["sketch_status"] = st
                    if st not in ("fully_defined", "unknown"):
                        sketches.append({"sketch": name, "status": st})
            if len(tree) < 300:
                tree.append(item)
        return {"ok": True, "features": tree, "feature_errors": errors, "sketch_issues": sketches,
                "truncated": len(tree) >= 300}

    # ------------------------------------------------------------------ 3) gövdeler ve kesim listesi
    def t_inspect_cutlist_and_bodies(self) -> dict:
        doc = self._doc()
        part = qi(doc, "IPartDoc")
        bodies = []
        for kind, code in (("solid", 0), ("surface", 1)):
            for b in (part.GetBodies2(code, False) or ()):
                b = qi(b, "IBody2")
                sm = False
                with contextlib.suppress(Exception):
                    sm = bool(b.IsSheetMetal())
                box = None
                with contextlib.suppress(Exception):
                    box = _box(b.GetBodyBox())
                bodies.append({"name": m(b, "Name"), "kind": "sheet_metal" if sm else kind, "bbox_mm": box})
        cut_list = []
        seen_cl: set = set()
        for _, f in _features(doc, 2):
            if m(f, "GetTypeName2") == "SolidBodyFolder":
                with contextlib.suppress(Exception):
                    qi(f.GetSpecificFeature2(), "IBodyFolder").UpdateCutList()
            if m(f, "GetTypeName2") != "CutListFolder" or m(f, "Name") in seen_cl:
                continue
            seen_cl.add(m(f, "Name"))  # SW kesim listesi klasörlerini iki kez verir
            bf = qi(f.GetSpecificFeature2(), "IBodyFolder")
            qty = int(bf.GetBodyCount() or 0)
            if not qty:
                continue
            p = {}
            with contextlib.suppress(Exception):
                p = _props(f.CustomPropertyManager)
            box = None
            with contextlib.suppress(Exception):
                fb = (bf.GetBodies() or ())
                box = _box(qi(fb[0], "IBody2").GetBodyBox()) if fb else None
            cut_list.append({"folder": m(f, "Name"), "quantity": qty,
                             "description": _pick(p, "description", "tanım", "açıklama"),
                             "length": _pick(p, "length", "uzunluk"),
                             "material": _pick(p, "material", "malzeme") or _material(doc),
                             "thickness": _pick(p, "sheet metal thickness", "thickness", "sac metal kalınlığı", "kalınlık"),
                             "bbox_mm": box})
        return {"ok": True, "bodies": bodies, "cut_list": cut_list, "material": _material(doc)}

    # ------------------------------------------------------------------ 4) montaj
    def t_inspect_assembly_tree(self) -> dict:
        doc = self._active()
        if doc is None or m(doc, "GetType") != 2:
            raise SwError("Bu işlem bir montaj (assembly) belgesi gerektirir.")
        assy = qi(doc, "IAssemblyDoc")
        comps, unique, no_mat, seen = [], {}, [], set()
        for c in (assy.GetComponents(False) or ()):
            c = qi(c, "IComponent2")
            path = m(c, "GetPathName") or ""
            st = 3
            with contextlib.suppress(Exception):
                st = int(c.GetSuppression2())
            if len(comps) < 400:
                comps.append({"name": m(c, "Name2"), "path": path, "state": SUPPRESSION.get(st, str(st))})
            key = path.lower()
            unique[key] = unique.get(key, 0) + 1
            if key in seen or st in (0, 1, 4) or not key.endswith(".sldprt"):
                continue
            seen.add(key)
            md = None
            with contextlib.suppress(Exception):
                md = qi(c.GetModelDoc2(), "IModelDoc2")
            if md is not None and not _material(md):
                no_mat.append(path)
        mate_errors = []
        for _, f in _features(doc, 2):
            if m(f, "GetTypeName2") in ("MateGroup",):
                continue
            code, warn = _err(f)
            t = m(f, "GetTypeName2")
            if code and t.lower().startswith("mate"):
                mate_errors.append({"mate": m(f, "Name"), "type": t, "code": code, "warning": warn})
        return {"ok": True, "component_count": len(comps), "unique_parts": [{"path": k, "count": v} for k, v in unique.items()],
                "components": comps, "mate_errors": mate_errors, "parts_without_material": no_mat}

    # ------------------------------------------------------------------ 5) özel özellikler
    def t_inspect_custom_properties(self, config_name: str | None = None) -> dict:
        doc = self._doc(None)
        if config_name is None:
            with contextlib.suppress(Exception):
                config_name = m(qi(doc.GetActiveConfiguration(), "IConfiguration"), "Name")
        out = {"ok": True, "file": _props(doc.Extension.CustomPropertyManager(""))}
        if config_name:
            out["configuration"] = config_name
            out["config_properties"] = _props(doc.Extension.CustomPropertyManager(config_name))
        return out

    # ------------------------------------------------------------------ 6) seçim
    def t_inspect_selection(self) -> dict:
        doc = self._doc(None)
        sm = qi(doc.SelectionManager, "ISelectionMgr")
        n = int(sm.GetSelectedObjectCount2(-1) or 0)
        items = []
        for i in range(1, min(n, 50) + 1):
            code = int(sm.GetSelectedObjectType3(i, -1))
            obj = sm.GetSelectedObject6(i, -1)
            it: dict[str, Any] = {"index": i, "type": SEL_TYPES.get(code, f"type_{code}")}
            with contextlib.suppress(Exception):
                if code == 2:
                    face = qi(obj, "IFace2")
                    it["area_mm2"] = round(face.GetArea() / MM / MM, 2)
                    s = qi(face.GetSurface(), "ISurface")
                    if s.IsCylinder():
                        it["surface"], it["diameter_mm"] = "cylinder", round(2 * float(s.CylinderParams[6]) / MM, 3)
                    elif s.IsPlane():
                        it["surface"] = "plane"
                elif code == 1:
                    edge = qi(obj, "IEdge")
                    c = qi(edge.GetCurve(), "ICurve")
                    p = edge.GetCurveParams2()
                    it["length_mm"] = _mm(c.GetLength3(p[6], p[7]))
                    if c.IsCircle():
                        it["curve"], it["diameter_mm"] = "circle", round(2 * float(c.CircleParams[6]) / MM, 3)
                    elif c.IsLine():
                        it["curve"] = "line"
                elif code == 22:
                    f = qi(obj, "IFeature")
                    it["name"], it["feature_type"] = m(f, "Name"), m(f, "GetTypeName2")
                elif code == 20:
                    c = qi(obj, "IComponent2")
                    it["name"], it["path"] = m(c, "Name2"), m(c, "GetPathName")
                elif code in (76, 151):
                    it["name"] = m(qi(obj, "IBody2"), "Name")
            items.append(it)
        return {"ok": True, "count": n, "selection": items}

    # ------------------------------------------------------------------ sağlık raporu (Faz 4)
    def t_model_health(self) -> dict:
        """inspect_* araçlarını birleştirir: kırmızı (hata), sarı (uyarı), yeşil (temiz)."""
        doc = self._active()
        if doc is None:
            return {"ok": True, "active_doc": None, "status": "none", "items": []}
        items: list[dict] = []
        info = self.t_inspect_active_doc()
        tree = self.t_inspect_feature_tree(max_depth=2)
        for e in tree["feature_errors"]:
            items.append({"level": "yellow" if e["warning"] else "red",
                          "text": f"{'Uyarılı' if e['warning'] else 'Hatalı'} unsur: {e['feature']} (kod {e['code']})"})
        for sk in tree["sketch_issues"]:
            lvl = "red" if sk["status"] in ("over_defined", "no_solution", "invalid_solution") else "yellow"
            tr = {"under_defined": "tam tanımlı değil", "over_defined": "fazla tanımlı", "no_solution": "çözümsüz",
                  "invalid_solution": "geçersiz çözüm", "autosolve_off": "otomatik çözüm kapalı"}.get(sk["status"], sk["status"])
            items.append({"level": lvl, "text": f"Eskiz {sk['sketch']}: {tr}"})
        if info.get("type") == "assembly":
            with contextlib.suppress(Exception):
                a = self.t_inspect_assembly_tree()
                items += [{"level": "red", "text": f"Hatalı ilişki: {e['mate']} (kod {e['code']})"} for e in a["mate_errors"]]
                items += [{"level": "yellow", "text": f"Malzeme atanmamış: {p.split(chr(92))[-1]}"}
                          for p in a["parts_without_material"]]
        elif info.get("type") == "part" and not _material(doc):
            items.append({"level": "yellow", "text": "Malzeme atanmamış"})
        if info.get("unsaved_changes"):
            items.append({"level": "yellow", "text": "Kaydedilmemiş değişiklik var"})
        status = "red" if any(i["level"] == "red" for i in items) else "yellow" if items else "green"
        if not items:
            items.append({"level": "green", "text": "Model temiz: hatalı unsur, eksik tanım ya da eksik malzeme yok"})
        return {"ok": True, "title": info.get("title"), "type": info.get("type"), "status": status, "items": items}


_obj = {"type": "object", "properties": {}}
TOOL_SPECS_INSPECT = [
    {"name": "inspect_active_doc", "description": "SALT-OKUNUR: aktif belgenin tipi, yolu, aktif/tüm konfigürasyonlar, birim sistemi ve kaydedilmemiş değişiklik var mı.",
     "parameters": _obj},
    {"name": "inspect_feature_tree", "description": "SALT-OKUNUR: unsur ağacı (ad, tip, bastırılmış), hatalı/uyarılı unsurlar ve tam tanımlı olmayan eskizler.",
     "parameters": {"type": "object", "properties": {"max_depth": {"type": "integer"}}}},
    {"name": "inspect_cutlist_and_bodies", "description": "SALT-OKUNUR: parçadaki katı/yüzey/sac gövdeler ve kesim listesi grupları (açıklama, boy, adet, malzeme, kalınlık, dış ölçü mm).",
     "parameters": _obj},
    {"name": "inspect_assembly_tree", "description": "SALT-OKUNUR: montaj bileşenleri, benzersiz parça adetleri, hafif/bastırılmış durumları, hatalı ilişkiler (mate) ve malzemesiz parçalar.",
     "parameters": _obj},
    {"name": "inspect_custom_properties", "description": "SALT-OKUNUR: dosya ve konfigürasyon özel özellikleri (değer + çözümlenmiş değer).",
     "parameters": {"type": "object", "properties": {"config_name": {"type": "string"}}}},
    {"name": "inspect_selection", "description": "SALT-OKUNUR: kullanıcının SolidWorks'te seçtiği nesneler (yüz/kenar/unsur/bileşen/gövde) ve temel ölçüleri (çap, uzunluk, alan).",
     "parameters": _obj},
]
TOOL_SPECS_INSPECT.append(
    {"name": "model_health", "description": "SALT-OKUNUR: model sağlık raporu — kırmızı (hatalı unsur/ilişki), sarı (tanımsız eskiz, eksik malzeme), yeşil (temiz).",
     "parameters": _obj})
READ_ONLY_TOOLS = {s["name"] for s in TOOL_SPECS_INSPECT}


def install(bridge_cls, specs: list) -> None:
    for k, v in InspectTools.__dict__.items():
        if callable(v) and not k.startswith("__"):
            setattr(bridge_cls, k, v)
    names = {s["name"] for s in specs}
    specs.extend(s for s in TOOL_SPECS_INSPECT if s["name"] not in names)

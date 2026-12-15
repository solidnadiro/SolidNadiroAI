"""Mevcut modeli düzenleme: adlandırılmış ölçüleri değiştirme, özellik silme/yeniden adlandırma.

Üst seviye araçlar (create_box, create_cylinder, add_hole) çizimlerine adlı ölçüler ekler (Genislik, Derinlik, Cap,
DelikCap ...). Böylece "deliği 20 yap", "boyu 150 olsun" gibi istekler yeni özellik eklemeden mevcut ölçüyü değiştirir.
"""
from __future__ import annotations

import contextlib

from .sw_tools import MM, SwError, m, nothing, qi


class EditTools:
    def _named_dims(self, doc, items) -> list[str]:
        """items: [(sketch_segment, ad, (x, y, z) model metre)] -> segmente ölçü ekler ve adlandırır. Hata ölümcül değil."""
        sw = self._app()
        prev = sw.GetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE)
        sw.SetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE, False)
        names = []
        try:
            for seg, name, at in items:
                with contextlib.suppress(Exception):
                    doc.ClearSelection2(True)
                    qi(seg, "ISketchSegment").Select4(False, nothing())
                    dd = doc.AddDimension2(*at)
                    doc.ClearSelection2(True)
                    if dd is None:
                        continue
                    dim = qi(qi(dd, "IDisplayDimension").GetDimension2(0), "IDimension")
                    with contextlib.suppress(Exception):
                        dim.Name = name
                    names.append(self._dim_name(dim))
        finally:
            sw.SetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE, bool(prev))
        return names

    @staticmethod
    def _feat_by_name(doc, name: str):
        """IModelDoc2'de FeatureByName yok: parça/montaj arayüzünden, olmazsa ağacı gezerek bulur."""
        for iface in ("IPartDoc", "IAssemblyDoc"):
            with contextlib.suppress(Exception):
                f = qi(doc, iface).FeatureByName(name)
                if f is not None:
                    return qi(f, "IFeature")
        f = qi(doc.FirstFeature(), "IFeature")
        while f is not None:
            if f.Name == name:
                return f
            f = qi(f.GetNextFeature(), "IFeature")
        return None

    @staticmethod
    def _rename_feature(feat, name: str) -> str:
        f = qi(feat, "IFeature")
        with contextlib.suppress(Exception):
            f.Name = name
        return f.Name

    def _find_dim(self, doc, name: str):
        dims = self.t_list_dimensions()["dimensions"]
        key = name.strip().lower()
        exact = [d for d in dims if d["name"].lower() == key]
        part = exact or [d for d in dims if d["name"].lower().split("@")[0] == key.split("@")[0]] \
            or [d for d in dims if key in d["name"].lower() or key in d.get("feature", "").lower()]
        if len(part) != 1:
            raise SwError(f"Ölçü '{name}' {'bulunamadı' if not part else 'birden fazla eşleşti'}. "
                          f"Mevcut ölçüler: {', '.join(d['name'] + '=' + str(round(d['value'], 3)) for d in dims[:40])}")
        return part[0]["name"]

    def t_set_dimension(self, name: str, value_mm: float) -> dict:
        """Var olan ölçünün değerini değiştirir (ör. 'DelikCap', 'Genislik@Çizim1'); açı ölçüleri derece."""
        doc = self._doc()
        full = self._find_dim(doc, name)
        dim = qi(doc.Parameter(full), "IDimension")
        if dim is None:
            raise SwError(f"Ölçü bulunamadı: {full}")
        old = dim.Value
        dim.Value = float(value_mm)  # Value: belge birimi (mm / derece)
        if not doc.ForceRebuild3(False):
            pass
        self.recorder.add(f'swModel.Parameter("{full}").SystemValue = {float(value_mm) * MM!r}\nswModel.ForceRebuild3 False',
                          f'((Dimension)swModel.Parameter("{full}")).SystemValue = {float(value_mm) * MM!r};\n'
                          f'swModel.ForceRebuild3(false);')
        return {"ok": True, "dimension": full, "old": round(old, 4), "new": round(dim.Value, 4)}

    def t_delete_feature(self, name: str) -> dict:
        doc = self._doc()
        feat = self._feat_by_name(doc, name)
        if feat is None:
            raise SwError(f"Özellik yok: {name}")
        doc.ClearSelection2(True)
        feat.Select2(False, 0)
        if not doc.Extension.DeleteSelection2(1 | 2):  # alt özellikler + bağlı özellikler
            raise SwError(f"{name} silinemedi")
        return {"ok": True, "deleted": name}

    def t_rename_feature(self, name: str, new_name: str) -> dict:
        doc = self._doc()
        feat = self._feat_by_name(doc, name)
        if feat is None:
            raise SwError(f"Özellik yok: {name}")
        return {"ok": True, "name": self._rename_feature(feat, new_name)}

    def t_list_features(self) -> dict:
        doc = self._doc()
        out = []
        f = qi(doc.FirstFeature(), "IFeature")
        while f is not None:
            t = f.GetTypeName2()
            if t not in ("OriginProfileFeature", "RefPlane", "MaterialFolder", "HistoryFolder", "SensorFolder",
                         "DocsFolder", "DetailCabinet", "CommentsFolder", "FavoriteFolder", "SelectionSetFolder",
                         "EqnFolder", "InkMarkupFolder", "EnvFolder", "SurfaceBodyFolder", "SolidBodyFolder",
                         "BlockFolder", "MateReferenceFolder", "CompFolder", "RefAxis", "OriginFeature"):
                out.append({"name": f.Name, "type": t, "suppressed": bool(m(f, "IsSuppressed"))})
            f = qi(f.GetNextFeature(), "IFeature")
        return {"ok": True, "features": out}


_s, _n = {"type": "string"}, {"type": "number"}
TOOL_SPECS_EDIT = [
    {"name": "set_dimension", "description": "MEVCUT modeldeki bir ölçüyü değiştirir (yeni özellik eklemeden). name: list_dimensions'taki ad ya da kısa ad (Genislik, Derinlik, Yukseklik, Cap, DelikCap, DelikDerinlik).",
     "parameters": {"type": "object", "properties": {"name": _s, "value_mm": _n}, "required": ["name", "value_mm"]}},
    {"name": "list_features", "description": "Özellik ağacını (ad, tip) listeler.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "delete_feature", "description": "Özelliği (ör. 'Delik', 'Radyus 2') siler.",
     "parameters": {"type": "object", "properties": {"name": _s}, "required": ["name"]}},
    {"name": "rename_feature", "description": "Özelliği yeniden adlandırır.",
     "parameters": {"type": "object", "properties": {"name": _s, "new_name": _s}, "required": ["name", "new_name"]}},
]


def install(bridge_cls, specs: list) -> None:
    for k, v in EditTools.__dict__.items():
        if callable(v) and not k.startswith("__"):
            setattr(bridge_cls, k, v)
    names = {s["name"] for s in specs}
    specs.extend(s for s in TOOL_SPECS_EDIT if s["name"] not in names)

"""Faz 1 inceleme araçları — sahte (mock) COM nesneleriyle, SolidWorks gerekmez."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nadiroforge.sw_tools import TOOL_SPECS, SwBridge, SwError  # noqa: E402  (önce: install sırası)
from nadiroforge import planner, sw_inspect, tool_router  # noqa: E402


# ------------------------------------------------------------------ sahte COM
class Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class Feat:
    def __init__(self, name, typ, err=(0, False), sup=False, subs=(), specific=None, cpm=None):
        self.Name, self.typ, self.err, self.sup, self.subs = name, typ, err, sup, list(subs)
        self.next = None
        self.specific, self.CustomPropertyManager = specific, cpm
        for a, b in zip(self.subs, self.subs[1:]):
            a.next = b

    def GetTypeName2(self): return self.typ
    def GetErrorCode2(self): return self.err
    def IsSuppressed(self): return self.sup
    def GetNextFeature(self): return self.next
    def GetNextSubFeature(self): return self.next
    def GetFirstSubFeature(self): return self.subs[0] if self.subs else None
    def GetSpecificFeature2(self): return self.specific


def chain(*fs):
    for a, b in zip(fs, fs[1:]):
        a.next = b
    return fs[0]


class CPM:
    def __init__(self, d): self.d = d
    def GetNames(self): return tuple(self.d)
    def Get6(self, n, *_): return (0, self.d[n][0], self.d[n][1], True, False)


class Body:
    def __init__(self, name, box, sm=False): self.Name, self.box, self.sm = name, box, sm
    def IsSheetMetal(self): return self.sm
    def GetBodyBox(self): return self.box


class Doc:
    def __init__(self, typ=1, first=None, **kw):
        self.typ, self.first = typ, first
        self.__dict__.update(kw)

    def GetType(self): return self.typ
    def GetTitle(self): return "Parca1"
    def GetPathName(self): return r"C:\p\Parca1.SLDPRT"
    def GetSaveFlag(self): return True
    def GetUnits(self): return (0, 2, 0, 0, 0)
    def GetConfigurationNames(self): return ("Default", "Uzun")
    def GetActiveConfiguration(self): return Obj(Name="Default")
    def FirstFeature(self): return self.first


@pytest.fixture
def bridge(monkeypatch):
    monkeypatch.setattr(sw_inspect, "qi", lambda o, n: o)
    b = SwBridge.__new__(SwBridge)  # COM iş parçacığı başlatmadan

    def use(doc):
        b._active = lambda: doc
        b._doc = lambda t=1: doc
        return b
    return use


# ------------------------------------------------------------------ testler
def test_specs_registered_and_readonly():
    names = {s["name"] for s in TOOL_SPECS}
    assert sw_inspect.READ_ONLY_TOOLS <= names
    assert sw_inspect.READ_ONLY_TOOLS <= planner.READ_ONLY
    for n in sw_inspect.READ_ONLY_TOOLS:
        assert callable(getattr(SwBridge, f"t_{n}"))


def test_router_picks_inspect_group():
    specs, groups = tool_router.select("kesim listesini incele, hatalı unsur var mı", TOOL_SPECS)
    assert "inspect" in groups
    assert {"inspect_cutlist_and_bodies", "inspect_feature_tree"} <= {s["name"] for s in specs}
    assert "inspect_selection" in {s["name"] for s in tool_router.select("blok 100x50", TOOL_SPECS)[0]}


def test_no_active_doc(bridge):
    b = bridge(None)
    assert b.t_inspect_active_doc() == {"ok": True, "active_doc": None}


def test_active_doc(bridge):
    r = bridge(Doc()).t_inspect_active_doc()
    assert r["type"] == "part" and r["units"] == "mm" and r["unsaved_changes"] is True
    assert r["configurations"] == ["Default", "Uzun"] and r["active_configuration"] == "Default"


def test_feature_tree(bridge):
    sk_ok = Feat("Sketch1", "ProfileFeature", specific=Obj(GetConstrainedStatus=lambda: 3))
    sk_bad = Feat("Sketch2", "ProfileFeature", specific=Obj(GetConstrainedStatus=lambda: 2))
    boss = Feat("Boss-Extrude1", "Extrusion", subs=[sk_ok])
    cut = Feat("Cut-Extrude1", "ICE", err=(41, False), sup=True, subs=[sk_bad])
    dup = Feat("Sketch1", "ProfileFeature", specific=Obj(GetConstrainedStatus=lambda: 3))  # SW üst düzeyde de verir
    doc = Doc(first=chain(Feat("Origin", "OriginProfileFeature"), dup, boss, cut))
    r = bridge(doc).t_inspect_feature_tree(max_depth=3)
    names = [f["name"] for f in r["features"]]
    assert names == ["Sketch1", "Boss-Extrude1", "Cut-Extrude1", "Sketch2"]
    assert r["feature_errors"] == [{"feature": "Cut-Extrude1", "type": "ICE", "code": 41, "warning": False}]
    assert r["sketch_issues"] == [{"sketch": "Sketch2", "status": "under_defined"}]
    assert r["features"][2]["suppressed"] is True
    assert len(r["sketch_issues"]) == 1
    # depth 1 -> alt unsurlar yok
    assert [f["name"] for f in bridge(doc).t_inspect_feature_tree(max_depth=1)["features"]] == ["Sketch1", "Boss-Extrude1", "Cut-Extrude1"]


def test_cutlist_and_bodies(bridge):
    b1 = Body("Kutu<1>", (0, 0, 0, 0.04, 0.04, 1.25))
    folder = Obj(GetBodyCount=lambda: 4, GetBodies=lambda: (b1,))
    cl = Feat("Cut-List-Item1", "CutListFolder", specific=folder,
              cpm=CPM({"DESCRIPTION": ("", "40x40x2"), "LENGTH": ("\"LENGTH@@x\"", "1250"), "MATERIAL": ("", "S235")}))
    empty = Feat("Cut-List-Item2", "CutListFolder", specific=Obj(GetBodyCount=lambda: 0))
    sbf = Feat("Solid Bodies", "SolidBodyFolder", specific=Obj(UpdateCutList=lambda: True), subs=[cl, empty])
    part = Obj(GetBodies2=lambda kind, vis: (b1, Body("Sac", (0, 0, 0, .1, .002, .2), sm=True)) if kind == 0 else (),
               GetMaterialPropertyName2=lambda c, d: ("S235", "lib"))
    sbf.next = Feat("Cut-List-Item1", "CutListFolder", specific=folder, cpm=cl.CustomPropertyManager)  # SW tekrarı
    doc = Doc(first=sbf)
    doc.GetBodies2, doc.GetMaterialPropertyName2 = part.GetBodies2, part.GetMaterialPropertyName2
    r = bridge(doc).t_inspect_cutlist_and_bodies()
    assert [b["kind"] for b in r["bodies"]] == ["solid", "sheet_metal"]
    assert r["bodies"][0]["bbox_mm"] == [40.0, 40.0, 1250.0]
    assert r["cut_list"] == [{"folder": "Cut-List-Item1", "quantity": 4, "description": "40x40x2", "length": "1250",
                              "material": "S235", "thickness": "", "bbox_mm": [40.0, 40.0, 1250.0]}]


def test_assembly_tree(bridge):
    p1 = Doc(GetMaterialPropertyName2=lambda c, d: ("", ""))
    p2 = Doc(GetMaterialPropertyName2=lambda c, d: ("AISI 304", "lib"))
    comps = (Obj(Name2="Mil-1", GetPathName=lambda: r"C:\a\Mil.SLDPRT", GetSuppression2=lambda: 3, GetModelDoc2=lambda: p1),
             Obj(Name2="Mil-2", GetPathName=lambda: r"C:\a\Mil.SLDPRT", GetSuppression2=lambda: 3, GetModelDoc2=lambda: p1),
             Obj(Name2="Govde-1", GetPathName=lambda: r"C:\a\Govde.SLDPRT", GetSuppression2=lambda: 0, GetModelDoc2=lambda: None),
             Obj(Name2="Kapak-1", GetPathName=lambda: r"C:\a\Kapak.SLDPRT", GetSuppression2=lambda: 2, GetModelDoc2=lambda: p2))
    mates = Feat("Mates", "MateGroup", subs=[Feat("Coincident1", "MateCoincident"),
                                               Feat("Distance1", "MateDistanceDim", err=(46, False))])
    doc = Doc(typ=2, first=mates, GetComponents=lambda top: comps)
    r = bridge(doc).t_inspect_assembly_tree()
    assert r["component_count"] == 4
    assert {"path": r"c:\a\mil.sldprt", "count": 2} in r["unique_parts"]
    assert r["components"][2]["state"] == "suppressed"
    assert r["parts_without_material"] == [r"C:\a\Mil.SLDPRT"]
    assert r["mate_errors"] == [{"mate": "Distance1", "type": "MateDistanceDim", "code": 46, "warning": False}]


def test_assembly_requires_assembly(bridge):
    with pytest.raises(SwError):
        bridge(Doc(typ=1)).t_inspect_assembly_tree()


def test_custom_properties(bridge):
    cpms = {"": CPM({"PartNo": ("P-01", "P-01")}), "Default": CPM({"Mass": ("\"SW-Mass@x\"", "1.25")})}
    doc = Doc(Extension=Obj(CustomPropertyManager=lambda c: cpms[c]))
    r = bridge(doc).t_inspect_custom_properties()
    assert r["file"] == {"PartNo": {"value": "P-01", "resolved": "P-01"}}
    assert r["configuration"] == "Default" and r["config_properties"]["Mass"]["resolved"] == "1.25"


def test_selection(bridge):
    cyl = Obj(IsCylinder=lambda: True, IsPlane=lambda: False, CylinderParams=(0, 0, 0, 0, 1, 0, 0.005))
    face = Obj(GetArea=lambda: 0.0001, GetSurface=lambda: cyl)
    circ = Obj(IsCircle=lambda: True, IsLine=lambda: False, CircleParams=(0,) * 6 + (0.004,), GetLength3=lambda a, b: 0.02513)
    edge = Obj(GetCurve=lambda: circ, GetCurveParams2=lambda: (0,) * 6 + (0.0, 6.283))
    feat = Feat("Fillet1", "Fillet")
    sel = {1: (2, face), 2: (1, edge), 3: (22, feat)}
    sm = Obj(GetSelectedObjectCount2=lambda mark: 3, GetSelectedObjectType3=lambda i, mk: sel[i][0],
             GetSelectedObject6=lambda i, mk: sel[i][1])
    r = bridge(Doc(SelectionManager=sm)).t_inspect_selection()
    s = r["selection"]
    assert r["count"] == 3
    assert s[0]["type"] == "face" and s[0]["surface"] == "cylinder" and s[0]["diameter_mm"] == 10.0 and s[0]["area_mm2"] == 100.0
    assert s[1]["type"] == "edge" and s[1]["diameter_mm"] == 8.0 and s[1]["length_mm"] == 25.13
    assert s[2] == {"index": 3, "type": "feature", "name": "Fillet1", "feature_type": "Fillet"}

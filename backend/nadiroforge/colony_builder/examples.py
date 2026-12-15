"""Modelsiz örnek: "Rulmanlı yatak ünitesi" (taban + 2 yatak grubu + mil + cıvatalar).

Mimarın ve işçilerin vereceği cevapları sabit olarak taşır. Testler ve arayüzdeki "Örnek proje (modelsiz)"
bu sahte modelle çalışır; gerçek model yerine geçer, akışın her adımını (plan, parça, hata-düzeltme, devam
etme, montaj) aynı yoldan geçirir.
"""
from __future__ import annotations

import json
import re

PROMPT = "Rulmanlı yatak ünitesi: taban plakası, iki yataklı gövde, 20 mm mil, kapaklar ve cıvatalar"

TOP = {
    "project_meta": {"name": "Rulmanlı yatak ünitesi", "target_dims_mm": [400, 140, 110]},
    "master_skeleton": {"shaft_diameter": 20, "bearing_D": 47, "bearing_B": 14, "base_thickness": 15,
                        "axis_height": 65, "bearing_spacing": 300, "cover_pcd": 60},
    "sub_assemblies": [
        {"id": "SUB01", "name": "Taban grubu", "description": "taban plakası, 4 adet M10 cıvata ve pul",
         "instances": [[0, 0, 0, 0, 0, 0]]},
        {"id": "SUB02", "name": "Yatak grubu", "description": "yatak gövdesi, 6204 rulman, kapak, 4 M6 cıvata ve pul",
         "instances": [[-150, 0, 15, 0, 0, 180], [150, 0, 15, 0, 0, 0]]},
    ],
}

SUB = {
    "SUB01": {"parts": [
        {"id": "SUB01_PRT001", "name": "Taban plakası", "type": "part",
         "instances": [[0, 0, 0, 0, 0, 0]],
         "spec": {"description": "400x140x15 plaka, 4 bağlantı deliği", "bbox_mm": [400, 140, 15], "material": "S235",
                  "skeleton_refs": ["base_thickness"],
                  "template": {"kind": "plate", "x": 400, "y": 140, "z": 15, "hole_d": 11,
                               "holes": [[-180, -55], [-180, 55], [180, -55], [180, 55]]}}},
        {"id": "SUB01_PRT002", "name": "Cıvata M10x30", "type": "standard_part",
         "instances": [[-180, -55, 17, 180, 0, 0], [-180, 55, 17, 180, 0, 0], [180, -55, 17, 180, 0, 0], [180, 55, 17, 180, 0, 0]],
         "spec": {"description": "ISO 4017 M10x30", "template": {"kind": "bolt", "d": 10, "length": 30}}},
        {"id": "SUB01_PRT003", "name": "Pul M10", "type": "standard_part",
         "instances": [[-180, -55, 15, 0, 0, 0], [-180, 55, 15, 0, 0, 0], [180, -55, 15, 0, 0, 0], [180, 55, 15, 0, 0, 0]],
         "spec": {"description": "ISO 7089 M10", "template": {"kind": "washer", "d": 10}}},
    ]},
    "SUB02": {"parts": [
        {"id": "SUB02_PRT001", "name": "Yatak gövdesi", "type": "part",
         "instances": [[0, 0, 0, 0, 0, 0]],
         "spec": {"description": "30 mm kalın, 100x80 dikdörtgen gövde; mil ekseninde (Z=50) X yönünde Ø47 rulman yuvası",
                  "bbox_mm": [30, 100, 80], "material": "GG25", "skeleton_refs": ["bearing_D", "axis_height", "base_thickness"],
                  "mate_points": {"bearing_seat": [0, 0, 50]}, "contacts": ["SUB02_PRT002"]}},
        {"id": "SUB02_PRT002", "name": "Rulman 6204", "type": "standard_part",
         "instances": [[-7, 0, 50, 0, 90, 0]],
         "spec": {"description": "6204-2RS", "template": {"kind": "bearing", "d": 20, "D": 47, "B": 14}}},
        {"id": "SUB02_PRT003", "name": "Yatak kapağı", "type": "part",
         "instances": [[15, 0, 50, 0, 90, 0]],
         "spec": {"description": "Ø80x8 kapak, Ø22 mil deliği", "bbox_mm": [80, 80, 8], "material": "S235",
                  "template": {"kind": "disc", "d": 80, "thickness": 8, "bore": 22}}},
        {"id": "SUB02_PRT004", "name": "Cıvata M6x16", "type": "standard_part",
         "instances": [[23, 30, 50, 0, -90, 0], [23, -30, 50, 0, -90, 0], [23, 0, 80, 0, -90, 0], [23, 0, 20, 0, -90, 0]],
         "spec": {"description": "ISO 4017 M6x16", "template": {"kind": "bolt", "d": 6, "length": 16}}},
        {"id": "SUB02_PRT005", "name": "Pul M6", "type": "standard_part",
         "instances": [[23, 30, 50, 0, 90, 0], [23, -30, 50, 0, 90, 0], [23, 0, 80, 0, 90, 0], [23, 0, 20, 0, 90, 0]],
         "spec": {"description": "ISO 7089 M6", "template": {"kind": "washer", "d": 6}}},
        {"id": "SUB02_PRT006", "name": "Gövde bağlantı pulu", "type": "standard_part", "is_unique": False,
         "ref_id": "SUB01_PRT003", "instances": [[0, 35, 0, 0, 0, 0], [0, -35, 0, 0, 0, 0]],
         "spec": {"description": "Taban grubundaki M10 pul ile aynı"}},
    ]},
}

# ana montaja doğrudan bağlı parça (mil): ilk alt montajla birlikte eklenir
SHAFT = {"id": "PRT_SHAFT", "name": "Mil Ø20", "type": "part", "parent_id": "ROOT",
         "instances": [[-200, 0, 65, 0, 90, 0]],
         "spec": {"description": "Ø20x400 mil", "bbox_mm": [20, 20, 400], "material": "C45",
                  "skeleton_refs": ["shaft_diameter"], "template": {"kind": "shaft", "d": 20, "length": 400}}}

HOUSING_BAD = """import cadquery as cq
result = cq.Workplane('XY').box(30, 100, 80, centered=(True, True, False)).faces('>X').hole(47, depth=undefined_depth)
"""
HOUSING_OK = """import cadquery as cq
W, H, T = 100.0, 80.0, 30.0
body = cq.Workplane('XY').box(T, W, H, centered=(True, True, False))
seat = cq.Workplane('YZ').center(0, 50).circle(47 / 2).extrude(T / 2 + 1, both=True)
result = body.cut(seat).edges('|X').fillet(4)
"""


class FakeLLM:
    """Örnek cevapları veren sahte model. Gövde ilk denemede bilerek hatalı kod verir (düzeltme akışını sınar)."""

    def __init__(self, break_housing: bool = True):
        self.calls: list[str] = []
        self.break_housing = break_housing

    def __call__(self, messages: list[dict], max_tokens: int) -> str:
        text = messages[-1]["content"]
        if any("placements" in str(x.get("content", "")) for x in messages):  # yerleşim: örnek konumları korur
            self.calls.append("place")
            return '{"placements": {}}'
        if "Yalnız JSON döndür" in text and "alt montaja böl" in text:
            self.calls.append("top")
            return "```json\n" + json.dumps(TOP, ensure_ascii=False) + "\n```"
        m = re.search(r"Şimdi yalnız şu alt montajın parçalarını çıkar: (SUB\d+)", text)
        if m:
            sid = m.group(1)
            self.calls.append("sub:" + sid)
            parts = list(SUB[sid]["parts"])
            if sid == "SUB01":
                parts.append(SHAFT)
            return json.dumps({"parts": parts}, ensure_ascii=False)
        if "düzelt" in text.lower():
            self.calls.append("repair")
            return "```python\n" + HOUSING_OK + "```"
        self.calls.append("worker")
        return "```python\n" + (HOUSING_BAD if self.break_housing else HOUSING_OK) + "```"

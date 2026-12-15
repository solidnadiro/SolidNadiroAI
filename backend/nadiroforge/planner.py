"""Planlayıcı: isteği numaralı mühendislik adımlarına böler ve adımların durumunu arayüze canlı bildirir.

Olaylar: {"type": "plan", "steps": [{"text", "tool", "status"}]} ve {"type": "plan_step", "index", "status"}.
status: pending | running | done | fixing | failed
"""
from __future__ import annotations

import json
import logging
import re

log = logging.getLogger("nadiroforge.planner")

PLAN_PROMPT = """SolidWorks isteğini en fazla 8 kısa, numaralı mühendislik adımına böl. Her adım için kullanılacak aracı seç.
Araçlar: {tools}
SADECE JSON döndür: {{"steps": [{{"text": "Ön düzlemde L profil eskizi, 50 mm uzat", "tool": "build_part"}}]}}
İstek: {request}"""

READ_ONLY = {"get_model_state", "get_active_doc_info", "list_faces_and_edges", "list_dimensions", "list_features",
             "list_equations", "capture_viewport_screenshot", "list_components", "list_component_faces",
             "list_configurations", "list_files", "list_open_documents", "get_mass_properties",
             "inspect_active_doc", "inspect_feature_tree", "inspect_cutlist_and_bodies", "inspect_assembly_tree",
             "inspect_custom_properties", "inspect_selection", "model_health", "list_skills"}

TOOL_TEXT = {
    "create_box": "Blok", "create_cylinder": "Silindir", "add_hole": "Delik", "add_hole_pattern": "Delik deseni",
    "add_fillet": "Radyus", "add_chamfer": "Pah", "extrude_boss": "Uzatma", "extrude_cut": "Kesme",
    "create_sketch": "Eskiz", "build_part": "Parça kurulumu", "create_turned_part": "Torna parçası",
    "set_dimension": "Ölçü değişikliği", "delete_feature": "Unsur silme",
}


class PlanTracker:
    def __init__(self, emit, steps: list[dict]):
        self.emit = emit
        self.steps = [{"text": str(s.get("text") or s.get("tool") or "Adım")[:120], "tool": s.get("tool") or "",
                       "status": "pending"} for s in steps][:8]
        if self.steps:
            emit({"type": "plan", "steps": self.steps})

    def _set(self, i: int, status: str):
        if 0 <= i < len(self.steps) and self.steps[i]["status"] != status:
            self.steps[i]["status"] = status
            self.emit({"type": "plan_step", "index": i, "status": status})

    def _find(self, tool: str) -> int:
        open_ = [i for i, s in enumerate(self.steps) if s["status"] in ("pending", "running", "fixing")]
        for i in open_:
            if s_tool(self.steps[i]) == tool:
                return i
        return open_[0] if open_ else -1

    def start(self, tool: str):
        if tool in READ_ONLY or not self.steps:
            return
        self._set(self._find(tool), "running")

    def result(self, tool: str, ok: bool):
        if tool in READ_ONLY or not self.steps:
            return
        i = self._find(tool)
        self._set(i, "done" if ok else "fixing")

    def finish(self, ok: bool = True):
        for i, s in enumerate(self.steps):
            if s["status"] != "done":
                self._set(i, "done" if ok and s["status"] in ("running", "pending") else "failed")


def s_tool(step: dict) -> str:
    return step.get("tool") or ""


def from_fastpath(plan: list[tuple[str, dict]]) -> list[dict]:
    out = []
    for name, args in plan:
        vals = ", ".join(f"{v:g}" if isinstance(v, (int, float)) else str(v) for v in args.values()
                         if isinstance(v, (int, float, str)))[:60]
        out.append({"text": f"{TOOL_TEXT.get(name, name)} ({vals})" if vals else TOOL_TEXT.get(name, name),
                    "tool": name})
    return out


def make_plan(chat, request: str, tool_names: list[str]) -> list[dict]:
    """Kısa tek çağrılık plan. chat(prompt, max_tokens) -> metin. Hata olursa boş liste (döngü yine çalışır)."""
    try:
        text = chat(PLAN_PROMPT.format(tools=", ".join(t for t in tool_names if t not in READ_ONLY)[:1500],
                                       request=request[:800]), 500)
        mt = re.search(r"\{.*\}", text or "", re.S)
        steps = json.loads(mt.group(0)).get("steps", []) if mt else []
        return [s for s in steps if isinstance(s, dict) and s.get("text")]
    except Exception as e:  # noqa: BLE001
        log.info("plan çıkarılamadı: %s", e)
        return []

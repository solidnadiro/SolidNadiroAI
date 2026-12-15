"""Few-shot örnek seçici ve teknik resim okuma bilgi paketi (yerel modeli eğitmeden 'öğretme').
Örnekler SolidWorks'te kurulup doğrulanmış parçalardan üretilir (scripts/bench/make_fewshot.py)."""
from __future__ import annotations

import json
import re

from .fewshot_data import EXAMPLES

# Analiz metnindeki ipuçları -> örnek anahtar kelimeleri
_TAGS = {
    "turned": r"turn|revolv|shaft|bush|cylindric|torna|mil|burç",
    "flange": r"flange|flanş|bolt circle|pcd",
    "hole": r"hole|bore|delik|Ø",
    "pocket": r"pocket|recess|cep",
    "slot": r"slot|channel|groove|kanal|U[- ]",
    "bracket": r"bracket|L[- ]shape|angle|braket",
    "lever": r"lever|link|arm|boss|kol|bağlantı",
    "step": r"step|kademe|shoulder",
    "profile": r"profile|T[- ]|extru|profil",
    "cross": r"cross|side hole|transverse|çapraz",
}


def _tags(text: str) -> set[str]:
    return {k for k, rx in _TAGS.items() if re.search(rx, text or "", re.I)}


def select(analysis: str, k: int = 2) -> list[dict]:
    want = _tags(analysis)
    scored = sorted(EXAMPLES, key=lambda e: -len(want & _tags(e["title"] + " " + e["name"])))
    return scored[:k]


def block(analysis: str, k: int = 2) -> str:
    """CSG istemine eklenecek çözülmüş örnekler (JSON süslü parantezleri format() için kaçırılmış değil: sonradan eklenir)."""
    ex = select(analysis, k)
    if not ex:
        return ""
    parts = ["\nMore solved examples (verified in SolidWorks):"]
    for e in ex:
        parts.append(f"# {e['title']}\n" + json.dumps(e["json"], ensure_ascii=False, separators=(",", ":")))
    return "\n".join(parts) + "\n"


RULES = """
Drawing-reading rules (apply them):
- Projection: if the top view is BELOW the front view it is first-angle (ISO/TR); if above, third-angle (ASME).
- Solid lines = visible edges, dashed lines = hidden edges (bores, pockets seen through material), thin chain
  lines = center lines/axes (never material).
- "Ø" = diameter, "R" = radius, "M10" = metric thread (model the bore at the minor diameter ~0.85*M),
  "4x Ø10" / "4 DELİK" = four identical holes, "2x45°" / "1x45°" = chamfer, "THRU"/"boydan boya" = through.
- Chain dimensions add up: check that partial dimensions sum to the overall dimension.
- A dimension placed between two extension lines measures the distance between those lines, even when the arrows
  are outside (small dimensions).
- A view that is only concentric circles + a side view with steps = turned part (revolve).
- Hatched area in a section view = material; blank area inside the outline = hole/bore.
"""

"""Öğrenen iş akışı hafızası — beceri kütüphanesi (UPGRADE_PLAN Faz 3).

Bir beceri iki türde olabilir:
- "steps": mevcut araç çağrılarının parametreli listesi ({"tool": ..., "args": {"output_dir": "{output_dir}"}}).
- "code":  `run.py` içinde `def execute(sw_app, doc, params, progress_cb):` (dinamik koddan kaydedilir).

Kullanıcı becerileri PyInstaller paketine DEĞİL, yazılabilir klasöre kaydedilir (kural 3):
config `skills.dir` > uygulama veri kökü\\skills (exe yanı) > %APPDATA%\\NadiroForge\\skills.
Kaydederken sabit yollar ve isim şablonları otomatik olarak `params`a çevrilir (kural 2).
"""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import time
from pathlib import Path

from . import config, paths

_TR = str.maketrans("çğıöşüâîûÇĞİÖŞÜ", "cgiosuaiuCGIOSU")
PATH_RE = re.compile(r"^(?:[A-Za-z]:[\\/]|\\\\|/)[^\n]*$")
TEMPLATE_RE = re.compile(r"\{[A-Za-z_][\w ]*\}")
STOP = {"ve", "ile", "bir", "bu", "su", "icin", "olarak", "tum", "the", "and", "a", "to", "of", "yap", "et", "lutfen"}

SEEDS: dict[str, dict] = {
    "export_cutlist_step": {
        "name": "Kesim listesi profillerini STEP olarak dışa aktar",
        "description": "Kesim listesindeki her benzersiz profili {Description}_L{Length}mm_Adet{Qty}.STEP adıyla kaydeder.",
        "triggers": ["kesim listesi step", "profilleri step", "cut list step", "profil step", "kesim listesi disa aktar"],
        "doc_types": ["part"],
        "parameters": {"type": "object", "properties": {
            "output_dir": {"type": "string", "default": ""},
            "naming_pattern": {"type": "string", "default": "{Description}_L{Length}mm_Adet{Qty}"}}},
        "kind": "steps",
        "steps": [{"tool": "export_cutlist_step",
                   "args": {"output_dir": "{output_dir}", "naming_pattern": "{naming_pattern}"}}]},
    "export_sheetmetal_dxf": {
        "name": "Sac metal açınımlarını DXF olarak dışa aktar",
        "description": "Etkin parçanın (ya da montajdaki tüm parçaların) sac açınımlarını DXF kaydeder.",
        "triggers": ["acinim dxf", "sac dxf", "flat pattern dxf", "lazer kesim dxf", "sac metal dxf"],
        "doc_types": ["part", "assembly"],
        "parameters": {"type": "object", "properties": {
            "scope": {"type": "string", "enum": ["active", "assembly", "folder"], "default": "active"},
            "folder": {"type": "string", "default": ""},
            "output_dir": {"type": "string", "default": ""},
            "naming_pattern": {"type": "string", "default": "{name}"}}},
        "kind": "steps",
        "steps": [{"tool": "export_files", "args": {"formats": "dxf", "scope": "{scope}", "folder": "{folder}",
                                                    "output_dir": "{output_dir}", "name_pattern": "{naming_pattern}",
                                                    "sheet_metal_dxf": True}}]},
    "export_excel_bom": {
        "name": "Excel malzeme listesi (BOM / kesim listesi)",
        "description": "Montajda adet, malzeme ve ağırlıklı BOM; parçada kesim listesi Excel tablosu üretir.",
        "triggers": ["excel bom", "malzeme listesi excel", "bom cikar", "kesim listesi excel", "parca listesi excel"],
        "doc_types": ["part", "assembly"],
        "parameters": {"type": "object", "properties": {"output_dir": {"type": "string", "default": ""}}},
        "kind": "steps",
        "steps": [{"tool": "export_bom", "doc_types": ["assembly"], "args": {"output_dir": "{output_dir}"}},
                  {"tool": "export_cut_list", "doc_types": ["part"], "args": {"output_dir": "{output_dir}"}}]},
}


# ------------------------------------------------------------------ depolama
def skills_dir() -> Path:
    cands = [config.get("skills.dir") or "", str(paths.app_root() / "skills"),
             os.path.join(os.environ.get("APPDATA", str(Path.home())), "NadiroForge", "skills")]
    for c in cands:
        if not c:
            continue
        p = Path(c)
        if paths.is_frozen() and hasattr(paths, "resource_root") and str(p).startswith(str(paths.resource_root())) \
                and paths.resource_root() != paths.app_root():
            continue  # salt-okunur paket içine asla yazma
        try:
            p.mkdir(parents=True, exist_ok=True)
            probe = p / ".write_test"
            probe.write_text("1")
            probe.unlink()
            return p
        except OSError:
            continue
    raise OSError("Yazılabilir beceri klasörü bulunamadı")


def _slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", (text or "").translate(_TR).lower()).strip("_")
    return s[:48] or f"skill_{int(time.time())}"


def _norm(text: str) -> str:
    return (text or "").translate(_TR).lower()


def load_all() -> list[dict]:
    out = {k: {**v, "id": k, "seed": True, "success_count": 0} for k, v in SEEDS.items()}
    base = skills_dir()
    for f in base.glob("*/skill.json"):
        try:
            s = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        s["id"] = f.parent.name
        s["seed"] = s["id"] in SEEDS
        out[s["id"]] = s
    return sorted(out.values(), key=lambda s: (-int(s.get("success_count", 0)), s["name"]))


def get(skill_id: str) -> dict | None:
    return next((s for s in load_all() if s["id"] == skill_id), None)


def code_of(skill_id: str) -> str:
    f = skills_dir() / skill_id / "run.py"
    return f.read_text(encoding="utf-8") if f.exists() else ""


def _write(skill: dict, code: str = "") -> dict:
    d = skills_dir() / skill["id"]
    d.mkdir(parents=True, exist_ok=True)
    data = {k: v for k, v in skill.items() if k not in ("id", "seed")}
    (d / "skill.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    if code:
        (d / "run.py").write_text(code, encoding="utf-8")
    return skill


def delete(skill_id: str) -> bool:
    d = skills_dir() / skill_id
    if d.is_dir() and d.parent == skills_dir():
        shutil.rmtree(d)
        return True
    return False


def bump(skill_id: str) -> None:
    s = get(skill_id)
    if not s:
        return
    s["success_count"] = int(s.get("success_count", 0)) + 1
    s["last_used"] = time.strftime("%Y-%m-%d %H:%M")
    if s.get("seed") and not (skills_dir() / skill_id / "skill.json").exists():
        s = {**s}
    _write(s)


# ------------------------------------------------------------------ eşleşme
def _tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", _norm(text)) if len(w) > 2 and w not in STOP}


def match(request: str, doc_type: str | None = None, limit: int = 3) -> list[dict]:
    """Anahtar kelime + kelime örtüşmesiyle en uygun beceriler: [{skill, score}] (0..1)."""
    req = _norm(request)
    rt = _tokens(request)
    out = []
    for s in load_all():
        if doc_type and s.get("doc_types") and doc_type not in s["doc_types"]:
            continue
        trig = max((1.0 if _norm(t) in req else len(_tokens(t) & rt) / max(1, len(_tokens(t))))
                   for t in (s.get("triggers") or [""]))
        body = _tokens(s["name"] + " " + s.get("description", ""))
        overlap = len(body & rt) / max(1, min(len(rt), 6))
        score = round(min(1.0, 0.75 * trig + 0.35 * overlap), 3)
        if score > 0.3:
            out.append({"skill": s, "score": score})
    return sorted(out, key=lambda x: -x["score"])[:limit]


# ------------------------------------------------------------------ parametrikleştirme (kural 2)
def _param_kind(value: str) -> str | None:
    if TEMPLATE_RE.search(value):
        return "naming_pattern"
    if PATH_RE.match(value.strip()):
        ext = os.path.splitext(value.rstrip("\\/"))[1]
        return "file_path" if ext and len(ext) <= 6 else "output_dir"
    return None


def parametrize_args(args: dict, params: dict) -> dict:
    """Araç argümanlarındaki sabit yol/şablonları {param} yer tutucularına çevirir; params'ı doldurur."""
    out = {}
    for k, v in args.items():
        kind = _param_kind(v) if isinstance(v, str) else None
        if kind:
            name = k if k in ("output_dir", "folder", "name_pattern", "naming_pattern", "path", "file") else kind
            base, i = name, 2
            while name in params and params[name]["default"] != v:
                name, i = f"{base}_{i}", i + 1
            params[name] = {"type": "string", "default": v}
            out[k] = "{" + name + "}"
        else:
            out[k] = v
    return out


class _Param(ast.NodeTransformer):
    def __init__(self):
        self.params: dict[str, dict] = {}
        self._by_value: dict[str, str] = {}

    def visit_Constant(self, node):  # noqa: N802
        if not isinstance(node.value, str):
            return node
        kind = _param_kind(node.value)
        if not kind:
            return node
        name = self._by_value.get(node.value)
        if not name:
            name, i = kind, 2
            while name in self.params:
                name, i = f"{kind}_{i}", i + 1
            self.params[name] = {"type": "string", "default": node.value}
            self._by_value[node.value] = name
        return ast.copy_location(ast.Subscript(value=ast.Name(id="params", ctx=ast.Load()),
                                               slice=ast.Constant(value=name), ctx=ast.Load()), node)

    def visit_JoinedStr(self, node):  # noqa: N802  f-string içindeki sabit parçalar şablon olarak kalır
        return node


def parametrize_code(code: str) -> tuple[str, dict]:
    tree = ast.parse(code)
    tr = _Param()
    tree = ast.fix_missing_locations(tr.visit(tree))
    return ast.unparse(tree), tr.params


def wrap_code(body: str, name: str) -> str:
    ind = "\n".join("    " + ln if ln.strip() else "" for ln in body.splitlines())
    return (f'"""SolidNadiro becerisi: {name}"""\n\n\n'
            "def execute(sw_app, doc, params, progress_cb):\n"
            "    sw = swApp = sw_app\n    swModel = doc\n    result = None\n"
            f"{ind}\n    return result\n")


# ------------------------------------------------------------------ kaydetme
READ_ONLY_HINT = ("get_", "list_", "inspect_", "capture_", "design_knowledge", "verify_part")


def save_from_run(name: str, request: str, calls: list[dict], description: str = "",
                  doc_type: str | None = None) -> dict:
    """Başarıyla çalışan araç çağrılarından parametreli beceri üretir ve kaydeder."""
    calls = [c for c in calls if not c["tool"].startswith(READ_ONLY_HINT)]
    if not calls:
        raise ValueError("Kaydedilecek işlem yok")
    params: dict[str, dict] = {}
    code_calls = [c for c in calls if c["tool"] == "execute_dynamic_api_code"]
    sid = _slug(name)
    while (skills_dir() / sid).exists() or sid in SEEDS:
        sid = f"{sid}_{int(time.time()) % 10000}"
    skill = {"id": sid, "name": name, "description": description or request[:200],
             "triggers": [_norm(request)[:80]], "doc_types": [doc_type] if doc_type else [],
             "created_at": time.strftime("%Y-%m-%d %H:%M"), "success_count": 1, "source_request": request}
    code = ""
    if code_calls and len(code_calls) == len(calls):
        body = "\n\n".join(c["args"].get("code", "") for c in code_calls)
        body, params = parametrize_code(body)
        code = wrap_code(body, name)
        skill["kind"] = "code"
    else:
        skill["kind"] = "steps"
        skill["steps"] = [{"tool": c["tool"], "args": parametrize_args(dict(c.get("args") or {}), params)}
                          for c in calls]
    skill["parameters"] = {"type": "object", "properties": params}
    return _write(skill, code)


# ------------------------------------------------------------------ çalıştırma yardımcıları
def defaults(skill: dict, given: dict | None = None) -> dict:
    props = (skill.get("parameters") or {}).get("properties") or {}
    out = {k: v.get("default", "") for k, v in props.items()}
    out.update({k: v for k, v in (given or {}).items() if v is not None})
    return out


def fill(value, params: dict):
    """'{param}' yer tutucularını doldurur; tek yer tutucu ise değerin tipini korur."""
    if isinstance(value, str):
        mm = re.fullmatch(r"\{(\w+)\}", value)
        if mm and mm.group(1) in params:
            return params[mm.group(1)]
        return re.sub(r"\{(\w+)\}", lambda x: str(params.get(x.group(1), x.group(0))), value)
    if isinstance(value, dict):
        return {k: fill(v, params) for k, v in value.items()}
    if isinstance(value, list):
        return [fill(v, params) for v in value]
    return value


def export_py(skill_id: str) -> str:
    """Beceriyi bağımsız Python betiği olarak verir (SolidWorks açıkken çalışır)."""
    s = get(skill_id)
    if not s:
        raise KeyError(skill_id)
    head = ("# SolidNadiro becerisi: " + s["name"] + "\n# Çalıştırma: SolidWorks açıkken `python dosya.py`\n"
            "import pythoncom\nimport win32com.client\n\nMM = 0.001\n"
            "sw = win32com.client.GetActiveObject('SldWorks.Application')\ndoc = sw.ActiveDoc\n"
            f"params = {json.dumps(defaults(s), ensure_ascii=False, indent=1)}\n\n")
    if s.get("kind") == "code":
        return head + code_of(skill_id) + "\n\nif __name__ == '__main__':\n    print(execute(sw, doc, params, print))\n"
    steps = json.dumps(s.get("steps") or [], ensure_ascii=False, indent=1)
    return (head + "# Bu beceri SolidNadiro araçlarını sırayla çağırır; arka uç (localhost:8765) açık olmalı.\n"
            "import json, re, urllib.request\n"
            f"STEPS = {steps}\n\n"
            "def fill(v):\n    if isinstance(v, str):\n        return re.sub(r'\\{(\\w+)\\}', lambda m: str(params.get(m.group(1), m.group(0))), v)\n"
            "    if isinstance(v, dict):\n        return {k: fill(x) for k, x in v.items()}\n    return v\n\n"
            "for st in STEPS:\n    req = urllib.request.Request('http://127.0.0.1:8765/api/tool/' + st['tool'],\n"
            "        data=json.dumps({'args': fill(st['args'])}).encode(), headers={'Content-Type': 'application/json'})\n"
            "    print(st['tool'], urllib.request.urlopen(req).read().decode()[:300])\n")

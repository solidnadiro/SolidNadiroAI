"""CadQuery köprüsü: kod -> (ayrı .venv_cad ortamında) STEP. Açık kaynak text/photo-to-CAD çalışmalarının
ortak yolu (model kod yazar, kod çalıştırılır, hata geri beslenir). Tamamen yerel."""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
from pathlib import Path

from . import paths


def python_exe() -> Path | None:
    p = paths.data(".venv_cad", "Scripts", "python.exe")
    return p if p.exists() else None


def available() -> bool:
    return python_exe() is not None and paths.data("scripts", "cad_worker", "run_cq.py").exists()


def extract_code(text: str) -> str:
    m = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text or "", re.S)
    code = max(m, key=len) if m else (text or "")
    if "import cadquery" not in code:
        code = "import cadquery as cq\n" + code
    return code.strip() + "\n"


def run(code: str, name: str = "model", timeout: float = 120) -> dict:
    exe = python_exe()
    if exe is None:
        return {"ok": False, "error": "Modelleme ortamı (CadQuery) kurulu değil. Büyük montaj modunda \"İndir ve kur\" ile tek tıkla kurulur."}
    d = paths.ensure_dir(paths.data("output", "cadquery", time.strftime("%Y%m%d_%H%M%S")))
    src = d / f"{name}.py"
    step = d / f"{name}.step"
    src.write_text(code, encoding="utf-8")
    try:
        p = subprocess.run([str(exe), "-I", str(paths.data("scripts", "cad_worker", "run_cq.py")), str(src), str(step)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"CadQuery {timeout:.0f} sn içinde bitmedi", "code_file": str(src)}
    line = next((ln for ln in p.stdout.splitlines() if ln.startswith("@@JSON")), None)
    res = json.loads(line[6:]) if line else {"ok": False, "error": (p.stderr or p.stdout)[-600:]}
    res["code_file"] = str(src)
    return res


def zero2cad_dir() -> Path | None:
    d = paths.data("models_ext", "zero2cad_2b")
    return d if (d / "config.json").exists() and any(d.glob("*.safetensors")) else None


def photo_code(images: list, timeout: float = 600) -> dict:
    """Orijinal Zero-to-CAD ağırlıklarıyla (transformers, .venv_cad) görüntülerden CadQuery kodu."""
    exe, d = python_exe(), zero2cad_dir()
    if exe is None or d is None:
        return {"ok": False, "error": "Zero-to-CAD modeli kurulu değil"}
    try:
        p = subprocess.run([str(exe), "-I", str(paths.data("scripts", "cad_worker", "zero2cad_infer.py")), str(d), *map(str, images)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                           # tamamen çevrimdışı: Hub'dan çekirdek/kod indirilmesin
                           env={**os.environ, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "USE_HUB_KERNELS": "NO"},
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Zero-to-CAD zaman aşımı"}
    line = next((ln for ln in p.stdout.splitlines() if ln.startswith("@@JSON")), None)
    return json.loads(line[6:]) if line else {"ok": False, "error": (p.stderr or "")[-500:]}


def strip_calls(code: str, names=("fillet", "chamfer")) -> str:
    """`.fillet(...)` / `.chamfer(...)` çağrılarını (iç içe parantezle) siler: kenar bulunamayınca katı yine kurulsun."""
    out, i = [], 0
    while i < len(code):
        m = re.compile(r"\.\s*(?:" + "|".join(names) + r")\s*\(").search(code, i)
        if not m:
            out.append(code[i:]); break
        out.append(code[i:m.start()])
        j, depth = m.end(), 1
        while j < len(code) and depth:
            depth += {"(": 1, ")": -1}.get(code[j], 0); j += 1
        i = j
    return "".join(out)


def run_repair(code: str, name: str = "model") -> dict:
    """Çalıştır; yuvarlatma/pah hatasında onları atıp tekrar dene (OCC kenar seçimi en sık hata)."""
    res = run(code, name)
    if not res.get("ok") and re.search(r"fillet|chamfer|Standard_Failure|BRep_API", res.get("error", "") + res.get("trace", ""), re.I):
        res2 = run(strip_calls(code), name + "_onarim")
        if res2.get("ok"):
            res2["repaired"] = "yuvarlatma/pah kaldırıldı"
            return res2
    return res


# ---- Parametreler ve sohbetle düzenleme (Zoo/KCL ve AdamCAD yaklaşımı: kod = kaynak, ölçüler isimli değişken) ----
def params(code: str) -> dict:
    """Üst düzey `isim = sayı` atamaları (ör. width = 50.0)."""
    import ast
    out = {}
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return out
    for n in tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            v = n.value
            if isinstance(v, ast.UnaryOp) and isinstance(v.op, ast.USub) and isinstance(v.operand, ast.Constant):
                v = ast.Constant(-v.operand.value)
            if isinstance(v, ast.Constant) and isinstance(v.value, (int, float)) and not isinstance(v.value, bool):
                out[n.targets[0].id] = v.value
    return out


def set_params(code: str, values: dict) -> str:
    lines = code.split("\n")
    for k, v in values.items():
        rx = re.compile(r"^(" + re.escape(k) + r"\s*=\s*)[-+]?\d+(?:\.\d*)?(?:[eE][-+]?\d+)?(.*)$")
        for i, ln in enumerate(lines):
            m = rx.match(ln)
            if m:
                lines[i] = f"{m.group(1)}{float(v):g}{m.group(2)}"
                break
        else:
            raise KeyError(f"Parametre yok: {k}")
    return "\n".join(lines)


def _last_dir() -> Path:
    return paths.ensure_dir(paths.data("output", "cadquery"))


def save_last(code: str, meta: dict) -> None:
    (_last_dir() / "last.py").write_text(code, encoding="utf-8")
    (_last_dir() / "last.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")


def load_last() -> tuple[str, dict]:
    p = _last_dir() / "last.py"
    if not p.exists():
        raise FileNotFoundError("Önce yazıdan/görüntüden CAD ile bir parça kurulmalı")
    mp = _last_dir() / "last.json"
    return p.read_text(encoding="utf-8"), (json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {})

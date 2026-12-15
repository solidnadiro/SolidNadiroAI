"""LLM'in ürettiği Python kodunu çalıştırmadan önce AST ile tarar (UPGRADE_PLAN Faz 2).

Engellenenler: süreç/sistem çağrıları, ağ, dosya silme, eval/exec/__import__, dunder kaçışları ve
izinli klasörler dışına yazma. SolidWorks API çağrıları (SaveAs3, ExportToDWG2...) serbesttir.
"""
from __future__ import annotations

import ast
import os

BLOCKED_MODULES = {"os", "sys", "subprocess", "shutil", "socket", "requests", "urllib", "urllib3", "http", "httpx",
                   "ftplib", "smtplib", "ctypes", "winreg", "multiprocessing", "importlib", "pickle", "marshal",
                   "asyncio", "webbrowser", "win32api", "win32process", "win32file", "builtins", "aiohttp"}
ALLOWED_MODULES = {"math", "json", "re", "time", "datetime", "itertools", "functools", "collections", "statistics",
                   "pythoncom", "win32com", "win32com.client", "pathlib", "csv", "string", "decimal", "fractions",
                   "openpyxl", "typing"}
BLOCKED_CALLS = {"eval", "exec", "compile", "__import__", "globals", "locals", "vars", "getattr", "setattr",
                 "delattr", "input", "breakpoint", "exit", "quit"}
BLOCKED_ATTRS = {"system", "popen", "spawn", "rmtree", "remove", "unlink", "rmdir", "removedirs", "kill",
                 "startfile", "execv", "execve", "fork", "rename", "replace", "chmod", "write_bytes"}
WRITE_MODES = set("wax+")


def _path_ok(p: str, roots: list[str]) -> bool:
    if not roots:
        return False
    ap = os.path.abspath(p)
    return any(ap.lower().startswith(os.path.abspath(r).lower()) for r in roots)


def check(code: str, write_roots: list[str] | None = None) -> list[str]:
    """Sorun listesi döndürür (boş = güvenli)."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return [f"SyntaxError satır {e.lineno}: {e.msg}"]
    roots = list(write_roots or [])
    issues: list[str] = []
    for n in ast.walk(tree):
        ln = getattr(n, "lineno", "?")
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""]
            for mod in mods:
                top = mod.split(".")[0]
                if top in BLOCKED_MODULES or (mod not in ALLOWED_MODULES and top not in ALLOWED_MODULES):
                    issues.append(f"satır {ln}: '{mod}' modülü içe aktarılamaz")
        elif isinstance(n, ast.Attribute):
            if n.attr.startswith("__") and n.attr.endswith("__"):
                issues.append(f"satır {ln}: '{n.attr}' erişimi yasak")
            elif n.attr in BLOCKED_ATTRS:
                issues.append(f"satır {ln}: '.{n.attr}' çağrısı yasak (sistem/dosya silme)")
        elif isinstance(n, ast.Name) and n.id in BLOCKED_CALLS:
            issues.append(f"satır {ln}: '{n.id}' kullanılamaz")
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "open":
            mode = ""
            if len(n.args) > 1 and isinstance(n.args[1], ast.Constant):
                mode = str(n.args[1].value)
            for kw in n.keywords:
                if kw.arg == "mode" and isinstance(kw.value, ast.Constant):
                    mode = str(kw.value.value)
            if set(mode) & WRITE_MODES:
                target = n.args[0] if n.args else None
                if not (isinstance(target, ast.Constant) and isinstance(target.value, str)
                        and _path_ok(target.value, roots)):
                    issues.append(f"satır {ln}: dosyaya yazma yalnızca çıktı klasörüne (sabit yol) izinli")
    return sorted(set(issues), key=issues.index)

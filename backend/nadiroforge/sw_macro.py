"""Makro araçları: yalnızca kullanıcı makro istediğinde (ya da sohbete makro dosyası eklediğinde) devreye girer.

Normal istekler doğrudan SolidWorks API ile modele uygulanır; işlemler arka planda sessizce kaydedilir ve
kullanıcı "makro olarak kaydet" derse bu kayıt .swb/.cs dosyasına yazılır.
"""
from __future__ import annotations

import time
from pathlib import Path

from . import paths
from .sw_tools import SwError


class MacroTools:
    def t_save_macro(self, kind: str = "vba", name: str = "") -> dict:
        """Son yapılan işlemleri makro dosyası olarak kaydeder (vba -> .swb, cs -> .cs, both)."""
        rec = self.recorder
        src = rec.render(prefer_previous=True)
        if not src:
            raise SwError("Kaydedilecek işlem yok: önce modelde bir işlem yap, sonra makro iste")
        safe = "".join(c for c in (name or "") if c.isalnum() or c in "-_ ").strip().replace(" ", "_")
        base = paths.OUTPUT_DIR() / "macros" / (safe or time.strftime("solidnadiro_%Y%m%d_%H%M%S"))
        base.parent.mkdir(parents=True, exist_ok=True)
        files = []
        if kind in ("vba", "both", "swb", "swp"):
            p = base.with_suffix(".swb")
            p.write_text(src["vba"], encoding="cp1254", errors="replace")
            files.append(str(p))
        if kind in ("py", "python", "both"):
            p = base.with_suffix(".py")
            p.write_text(src["py"], encoding="utf-8")
            files.append(str(p))
        if kind in ("cs", "both", "csharp", "c#"):
            p = base.with_suffix(".cs")
            p.write_text(src["cs"], encoding="utf-8")
            files.append(str(p))
        return {"ok": True, "files": files, "file": files[0],
                "note": "SolidWorks'te Araçlar > Makro > Çalıştır ile açılır"}

    def t_run_macro_file(self, path: str, module: str = "", procedure: str = "main") -> dict:
        """Kullanıcının verdiği makro dosyasını (.swp, .swb, .bas) aktif SolidWorks oturumunda çalıştırır."""
        p = Path(path)
        if not p.exists():
            raise SwError(f"Makro dosyası yok: {path}")
        ext = p.suffix.lower()
        if ext in (".swb", ".bas", ".vba", ".txt"):
            code = p.read_text(encoding="cp1254", errors="replace")
            return self._run_vba(code)
        if ext != ".swp":
            raise SwError("Desteklenen makrolar: .swp, .swb, .bas")
        sw = self._app()
        last = None
        for mod in ([module] if module else []) + [p.stem, p.stem + "1", "Module1", ""]:
            for proc in dict.fromkeys([procedure, "main", "Main"]):
                res = sw.RunMacro2(str(p), mod, proc, 1, 0)
                ok, err = (res if isinstance(res, tuple) else (res, 0))
                if ok:
                    return {"ok": True, "macro": str(p), "module": mod, "procedure": proc}
                last = err
        return {"ok": False, "error": f"Makro çalıştırılamadı (hata kodu {last}); modül/prosedür adını belirt",
                "macro": str(p)}


_s = {"type": "string"}
TOOL_SPECS_MACRO = [
    {"name": "save_macro", "description": "Son yapılan modelleme işlemlerini SolidWorks makrosu olarak kaydeder. Yalnızca kullanıcı makro isterse.",
     "parameters": {"type": "object", "properties": {"kind": {"type": "string", "enum": ["vba", "cs", "py", "both"]},
                                                     "name": _s}}},
    {"name": "run_macro_file", "description": "Kullanıcının verdiği makro dosyasını (.swp/.swb/.bas) çalıştırır.",
     "parameters": {"type": "object", "properties": {"path": _s, "module": _s, "procedure": _s},
                    "required": ["path"]}},
]


def install(bridge_cls, specs: list) -> None:
    for k, v in MacroTools.__dict__.items():
        if callable(v) and not k.startswith("__"):
            setattr(bridge_cls, k, v)
    names = {s["name"] for s in specs}
    specs.extend(s for s in TOOL_SPECS_MACRO if s["name"] not in names)

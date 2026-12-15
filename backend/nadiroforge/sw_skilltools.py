"""Beceri kütüphanesi ve toplu klasör işleyici araçları (UPGRADE_PLAN Faz 3-4).

SwBridge'e install() ile eklenir; tüm metotlar COM iş parçacığında çalışır. Beceri adımları diğer `t_*`
araçlarını DOĞRUDAN çağırır (kuyruğa tekrar girmez, kilitlenmez).
"""
from __future__ import annotations

import contextlib
import csv
import io
import math
import os
import threading
import time
import traceback
from pathlib import Path

from . import paths, skills
from .code_guard import check
from .sw_tools import MM, SW_DOC_TYPES, SwError, m, nothing, qi

BATCH_CANCEL = threading.Event()


def _safe(s: str) -> str:
    return "".join(c if c not in '<>:"/\\|?*' else "_" for c in str(s)).strip().strip(".") or "parca"


def _num(v: str) -> str:
    try:
        f = float(str(v).replace(",", "."))
        return str(int(round(f))) if abs(f - round(f)) < 1e-6 else f"{f:g}"
    except ValueError:
        return str(v)


class SkillTools:
    # ------------------------------------------------------------------ seed: kesim listesi -> STEP
    def t_export_cutlist_step(self, output_dir: str = "", naming_pattern: str = "") -> dict:
        """Kesim listesindeki her benzersiz gövde grubunu ayrı STEP olarak kaydeder (diğer gövdeler gizlenir)."""
        from .sw_inspect import _features, _pick, _props
        doc = self._doc()
        part = qi(doc, "IPartDoc")
        pattern = naming_pattern or "{Description}_L{Length}mm_Adet{Qty}"
        out = paths.ensure_dir(Path(output_dir) if output_dir else paths.OUTPUT_DIR() / "cutlist_step")
        groups = []
        seen_cl: set = set()
        for _, f in _features(doc, 2):
            if m(f, "GetTypeName2") == "SolidBodyFolder":
                with contextlib.suppress(Exception):
                    qi(f.GetSpecificFeature2(), "IBodyFolder").UpdateCutList()
            if m(f, "GetTypeName2") != "CutListFolder" or m(f, "Name") in seen_cl:
                continue
            seen_cl.add(m(f, "Name"))  # SW kesim listesi klasörlerini iki kez verir
            bf = qi(f.GetSpecificFeature2(), "IBodyFolder")
            bodies = list(bf.GetBodies() or ())
            if not bodies:
                continue
            p = {}
            with contextlib.suppress(Exception):
                p = _props(f.CustomPropertyManager)
            groups.append((m(f, "Name"), bodies, p))
        if not groups:
            raise SwError("Kesim listesi bulunamadı (kaynaklı/çok gövdeli parça değil ya da liste güncel değil)")
        all_bodies = [qi(b, "IBody2") for b in (part.GetBodies2(0, False) or ())]
        vis = {}
        for b in all_bodies:
            with contextlib.suppress(Exception):
                vis[m(b, "Name")] = bool(m(b, "Visible"))
        files, errors, used = [], [], set()
        try:
            for folder, bodies, p in groups:
                target = m(qi(bodies[0], "IBody2"), "Name")
                vals = {"description": _pick(p, "description", "tanım", "açıklama") or folder,
                        "length": _num(_pick(p, "length", "uzunluk")), "qty": str(len(bodies)),
                        "material": _pick(p, "material", "malzeme"), "folder": folder}
                fmt = {**vals, "Description": vals["description"], "Length": vals["length"], "Qty": vals["qty"],
                       "Adet": vals["qty"], "Material": vals["material"], "Folder": folder}
                name = _safe(skills.fill(pattern, fmt))
                base, i = name, 2
                while name.lower() in used:
                    name, i = f"{base}_{i}", i + 1
                used.add(name.lower())
                for b in all_bodies:
                    with contextlib.suppress(Exception):
                        b.HideBody(m(b, "Name") != target)
                path = str(out / f"{name}.STEP")
                err = doc.SaveAs3(path, 0, 2)
                (files if err == 0 and os.path.exists(path) else errors).append(path if err == 0 else f"{name}: hata {err}")
        finally:
            for b in all_bodies:
                with contextlib.suppress(Exception):
                    b.HideBody(not vis.get(m(b, "Name"), True))
        return {"ok": bool(files), "files": files, "errors": errors, "output_dir": str(out)}

    # ------------------------------------------------------------------ kütüphane
    def t_list_skills(self) -> dict:
        return {"ok": True, "skills": [{"id": s["id"], "name": s["name"], "description": s.get("description", ""),
                                        "parameters": (s.get("parameters") or {}).get("properties", {}),
                                        "success_count": s.get("success_count", 0)} for s in skills.load_all()]}

    def t_run_skill(self, skill_id: str, params: dict | None = None, _count: bool = True) -> dict:
        s = skills.get(skill_id)
        if not s:
            raise SwError(f"Beceri yok: {skill_id}")
        p = skills.defaults(s, params)
        doc = self._active()
        dtype = SW_DOC_TYPES.get(m(doc, "GetType")) if doc is not None else None
        if s.get("doc_types") and dtype not in s["doc_types"] and s.get("kind") == "code":
            raise SwError(f"Bu beceri şu belge tipleri için: {', '.join(s['doc_types'])}")
        results = []
        if s.get("kind") == "code":
            code = skills.code_of(skill_id)
            bad = check(code, [str(paths.OUTPUT_DIR())] + [v for v in p.values() if isinstance(v, str) and v])
            if bad:
                raise SwError("Güvenlik kontrolü beceriyi engelledi: " + "; ".join(bad[:5]))
            from win32com.client import VARIANT
            import pythoncom
            ns = {"qi": qi, "m": m, "MM": MM, "VARIANT": VARIANT, "pythoncom": pythoncom, "nothing": nothing,
                  "math": math}
            buf = io.StringIO()
            ns["print"] = lambda *a: print(*a, file=buf)
            exec(compile(code, f"<skill:{skill_id}>", "exec"), ns)  # noqa: S102 - AST kontrolünden geçti
            try:
                res = ns["execute"](self._app(), doc, p, lambda *a: self.on_log(" ".join(map(str, a))))
            except Exception:
                return {"ok": False, "error": traceback.format_exc(limit=3), "skill": skill_id}
            results.append({"result": res if isinstance(res, (dict, list, str, int, float, type(None))) else str(res),
                            "stdout": buf.getvalue()[-2000:]})
        else:
            ran = 0
            for st in s.get("steps") or []:
                if st.get("doc_types") and dtype not in st["doc_types"]:
                    continue
                fn = getattr(self, "t_" + st["tool"], None)
                if fn is None:
                    raise SwError(f"Beceri adımı bilinmeyen araç: {st['tool']}")
                args = {k: v for k, v in skills.fill(st.get("args") or {}, p).items() if v not in ("", None)}
                r = fn(**args)
                ran += 1
                results.append({"tool": st["tool"], **{k: v for k, v in (r or {}).items() if k != "png_base64"}})
                if not (r or {}).get("ok", True):
                    return {"ok": False, "skill": skill_id, "results": results, "error": (r or {}).get("error")}
            if not ran:
                raise SwError(f"Bu beceri bu belge tipine ({dtype}) uygun adım içermiyor")
        if _count:
            with contextlib.suppress(Exception):
                skills.bump(skill_id)
        return {"ok": True, "skill": skill_id, "params": p, "results": results}

    # ------------------------------------------------------------------ toplu klasör işleyici
    def t_run_batch(self, folder: str, skill_id: str, recursive: bool = False, params: dict | None = None,
                    save: bool = False, output_dir: str = "") -> dict:
        """Klasördeki her SolidWorks dosyasını sessiz açar, beceriyi çalıştırır, kapatır; CSV rapor yazar."""
        files = self._scope_files("folder", folder, recursive)
        if not files:
            raise SwError("Klasörde SolidWorks dosyası yok")
        BATCH_CANCEL.clear()
        rows, t0 = [], time.time()
        for i, path in enumerate(files, 1):
            if BATCH_CANCEL.is_set():
                rows.append({"file": path, "ok": False, "error": "iptal edildi", "seconds": 0})
                break
            t = time.time()
            self.on_event({"type": "batch_progress", "index": i, "total": len(files), "file": os.path.basename(path)})
            doc = opened = None
            try:
                doc, opened = self._open_file(path)
                with contextlib.suppress(Exception):
                    self._app().ActivateDoc3(m(doc, "GetTitle"), False, 0, 0)
                r = self.t_run_skill(skill_id, params, _count=False)
                if r.get("ok") and save:
                    doc.Save3(1, 0, 0)
                rows.append({"file": path, "ok": bool(r.get("ok")), "error": r.get("error") or "",
                             "seconds": round(time.time() - t, 1)})
            except Exception as e:  # noqa: BLE001
                rows.append({"file": path, "ok": False, "error": str(getattr(e, "excepinfo", None) or e)[:300],
                             "seconds": round(time.time() - t, 1)})
            finally:
                if doc is not None and opened:
                    self._close(doc)
        out = paths.ensure_dir(Path(output_dir) if output_dir else paths.OUTPUT_DIR() / "batch")
        rep = out / f"batch_report_{time.strftime('%Y%m%d_%H%M%S')}.csv"
        with open(rep, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=["file", "ok", "error", "seconds"], delimiter=";")
            w.writeheader()
            w.writerows(rows)
        ok = sum(r["ok"] for r in rows)
        if ok:
            with contextlib.suppress(Exception):
                skills.bump(skill_id)
        self.on_event({"type": "batch_done", "ok": ok, "failed": len(rows) - ok, "report": str(rep)})
        return {"ok": ok > 0, "processed": len(rows), "succeeded": ok, "failed": len(rows) - ok,
                "cancelled": BATCH_CANCEL.is_set(), "report": str(rep), "file": str(rep),
                "seconds": round(time.time() - t0, 1), "rows": rows[:50]}


TOOL_SPECS_SKILL = [
    {"name": "export_cutlist_step", "description": "Kaynaklı/çok gövdeli parçanın kesim listesindeki her benzersiz profili ayrı STEP olarak kaydeder. naming_pattern örn. '{Description}_L{Length}mm_Adet{Qty}'.",
     "parameters": {"type": "object", "properties": {"output_dir": {"type": "string"}, "naming_pattern": {"type": "string"}}}},
    {"name": "list_skills", "description": "Kütüphanedeki kayıtlı becerileri (iş akışları) ve parametrelerini listeler.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "run_skill", "description": "Kütüphanedeki kayıtlı bir beceriyi yeni parametrelerle çalıştırır (sıfırdan kod üretmeden).",
     "parameters": {"type": "object", "properties": {"skill_id": {"type": "string"}, "params": {"type": "object"}},
                    "required": ["skill_id"]}},
    {"name": "run_batch", "description": "Bir klasördeki (isteğe bağlı alt klasörler dahil) tüm parça/montajlarda kayıtlı bir beceriyi çalıştırır; ilerleme ve CSV rapor verir.",
     "parameters": {"type": "object", "properties": {"folder": {"type": "string"}, "skill_id": {"type": "string"},
                                                     "recursive": {"type": "boolean"}, "params": {"type": "object"},
                                                     "save": {"type": "boolean"}, "output_dir": {"type": "string"}},
                    "required": ["folder", "skill_id"]}},
]


def install(bridge_cls, specs: list) -> None:
    for k, v in SkillTools.__dict__.items():
        if callable(v) and not k.startswith("__"):
            setattr(bridge_cls, k, v)
    if not hasattr(bridge_cls, "on_event"):
        bridge_cls.on_event = staticmethod(lambda ev: None)
    names = {s["name"] for s in specs}
    specs.extend(s for s in TOOL_SPECS_SKILL if s["name"] not in names)

"""SolidWorks dosya dizini: seçilen klasörlerdeki parça, montaj, teknik resim ve STEP dosyalarını
ada göre hızlı bulmak için yerel bir liste (data/file_index.json). İçerik okunmaz, yalnız ad/yol/boyut/tarih."""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

from . import paths

EXTS = {".sldprt": "part", ".sldasm": "assembly", ".slddrw": "drawing", ".step": "step", ".stp": "step",
        ".dxf": "dxf", ".dwg": "dwg", ".pdf": "pdf"}
SKIP_DIRS = {"$recycle.bin", "system volume information", "windows", "program files", "program files (x86)",
             "programdata", "appdata", ".git", "node_modules", "__pycache__", ".venv", ".venv_cad"}
LIMIT = 300_000
_LOCK = threading.Lock()
_CACHE: dict = {}


def index_file() -> Path:
    return paths.data("file_index.json")


def _roots_file() -> Path:
    return paths.data("file_index_roots.json")


def roots() -> list[str]:
    got = None
    with _LOCK:
        if _roots_file().exists():
            try:
                got = json.loads(_roots_file().read_text(encoding="utf-8"))
            except ValueError:
                got = None
    if got:
        return [r for r in got if r]
    home = Path.home()
    cands = [paths.OUTPUT_DIR(), home / "Documents", home / "Desktop"]
    return [str(p) for p in cands if p.exists()]


def set_roots(items: list[str]) -> list[str]:
    clean = []
    for r in items:
        r = str(r).strip().strip('"')
        if r and os.path.isdir(r) and r.lower() not in [c.lower() for c in clean]:
            clean.append(r)
    _roots_file().write_text(json.dumps(clean, ensure_ascii=False), encoding="utf-8")
    return clean


def build(progress=None, stop: threading.Event | None = None) -> dict:
    files: list[list] = []
    t0 = time.time()
    seen_dirs = 0
    for root in roots():
        stack = [root]
        while stack and len(files) < LIMIT:
            if stop is not None and stop.is_set():
                break
            d = stack.pop()
            seen_dirs += 1
            try:
                with os.scandir(d) as it:
                    for e in it:
                        name = e.name
                        if name.startswith("~$"):
                            continue  # SolidWorks/Office kilit dosyaları
                        try:
                            if e.is_dir(follow_symlinks=False):
                                if name.lower() not in SKIP_DIRS and not name.startswith("."):
                                    stack.append(e.path)
                                continue
                            ext = os.path.splitext(name)[1].lower()
                            if ext in EXTS:
                                st = e.stat()
                                files.append([e.path, int(st.st_size), int(st.st_mtime)])
                        except OSError:
                            continue
            except OSError:
                continue
            if progress and seen_dirs % 200 == 0:
                progress(min(0.95, seen_dirs / (seen_dirs + 2000)), f"{len(files)} dosya, {seen_dirs} klasör")
    data = {"built": int(time.time()), "roots": roots(), "files": files}
    tmp = index_file().with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, index_file())
    with _LOCK:
        _CACHE.clear()
    return {"ok": True, "files": len(files), "folders": seen_dirs, "seconds": round(time.time() - t0, 1)}


def props_file() -> Path:
    return paths.data("file_props.json")


def load_props() -> dict:
    try:
        return json.loads(props_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def build_props(reader, progress=None, stop: threading.Event | None = None) -> dict:
    """Dizindeki parça ve montajların özel özelliklerini ve malzemesini okur (SolidWorks ile).
    Yalnız değişen ya da yeni dosyalar okunur; sonuç file_props.json'da saklanır."""
    data = json.loads(index_file().read_text(encoding="utf-8")) if index_file().exists() else {"files": []}
    cache = load_props()
    want = [(p, mt) for p, _, mt in data["files"] if os.path.splitext(p)[1].lower() in (".sldprt", ".sldasm")]
    live = {p for p, _ in want}
    cache = {k: v for k, v in cache.items() if k in live}
    todo = [(p, mt) for p, mt in want if cache.get(p, {}).get("mt") != mt]
    done = errors = 0
    t0 = time.time()
    for i, (p, mt) in enumerate(todo, 1):
        if stop is not None and stop.is_set():
            break
        try:
            r = reader(p) or {}
            if r.get("ok"):
                cache[p] = {"mt": mt, "props": r.get("props") or {}, "material": r.get("material") or ""}
                done += 1
            else:
                errors += 1
        except Exception:  # noqa: BLE001
            errors += 1
        if progress:
            progress(min(0.99, i / max(1, len(todo))), f"Özellikler: {i}/{len(todo)} · {os.path.basename(p)}")
        if i % 25 == 0:
            _save_props(cache)
    _save_props(cache)
    return {"props_read": done, "props_errors": errors, "props_total": len(cache), "props_seconds": round(time.time() - t0, 1)}


def _save_props(cache: dict) -> None:
    tmp = props_file().with_suffix(".tmp")
    tmp.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, props_file())
    with _LOCK:
        _CACHE.pop("props", None)


def _props_cached() -> dict:
    with _LOCK:
        f = props_file()
        if not f.exists():
            return {}
        mt = f.stat().st_mtime
        c = _CACHE.get("props")
        if not c or c[0] != mt:
            raw = json.loads(f.read_text(encoding="utf-8"))
            folded = {}
            for path, v in raw.items():
                pairs = [(str(k), str(val)) for k, val in (v.get("props") or {}).items() if str(val).strip()]
                if v.get("material"):
                    pairs.append(("Malzeme", v["material"]))
                folded[path] = [(_fold(k), f"{k}: {val}", _fold(val)) for k, val in pairs]
            c = _CACHE["props"] = (mt, folded)
        return c[1]


def _load() -> dict:
    with _LOCK:
        f = index_file()
        if not f.exists():
            return {}
        mt = f.stat().st_mtime
        if _CACHE.get("mtime") != mt:
            data = json.loads(f.read_text(encoding="utf-8"))
            data["low"] = [os.path.basename(p).casefold() for p, _, _ in data["files"]]
            _CACHE.clear()
            _CACHE.update(data=data, mtime=mt)
        return _CACHE["data"]


def _fold(s: str) -> str:
    """Türkçe harfleri sadeleştirir: 'Şase' ile 'sase' aynı bulunur."""
    tr = str.maketrans("çğıöşüâîûÇĞİÖŞÜI", "cgiosuaiucgiosui")
    return s.translate(tr).casefold()


def search(q: str, kind: str = "", limit: int = 60) -> dict:
    data = _load()
    if not data:
        return {"ok": True, "indexed": False, "items": [], "roots": roots()}
    words, filters = parse_query(q)
    props = _props_cached()
    items = []
    for (p, size, mt), low in zip(data["files"], data["low"]):
        ext = os.path.splitext(low)[1]
        k = EXTS.get(ext, "")
        if kind and k != kind:
            continue
        hit = match(_fold(low), _fold(p.lower()), props.get(p, []), words, filters)
        if hit is None:
            continue
        items.append((hit[0], mt, p, size, k, hit[1]))
    items.sort(key=lambda x: (-x[0], -x[1]))
    return {"ok": True, "indexed": True, "built": data.get("built"), "total": len(items), "roots": data.get("roots"),
            "props_indexed": len(props),
            "items": [{"path": p, "name": os.path.basename(p), "folder": os.path.dirname(p), "size": s, "mtime": m, "kind": k,
                       "hit": h} for _, m, p, s, k, h in items[:limit]]}


def parse_query(q: str) -> tuple[list[str], list[tuple[str, str]]]:
    """'mil malzeme:aisi kalinlik:2' -> kelimeler ['mil'], süzgeçler [('malzeme','aisi'), ('kalinlik','2')]."""
    words, filters = [], []
    for t in str(q).split():
        if ":" in t and not t.endswith(":") and not t.startswith(":") and not (len(t) > 1 and t[1] == ":" and t[0].isalpha() and "\\" in t):
            k, v = t.split(":", 1)
            filters.append((_fold(k), _fold(v)))
        elif t.strip():
            words.append(_fold(t))
    return words, filters


def match(name: str, path: str, props: list, words: list[str], filters: list[tuple[str, str]]):
    """Eşleşirse (puan, eşleşen özellik metni), eşleşmezse None. Kelime adda, yolda ya da bir özellik değerinde;
    süzgeç adı özellik adının içinde ve değeri özellik değerinin içinde olmalı."""
    hits = []
    for fk, fv in filters:
        found = next((label for k, label, fvl in props if fk in k and fv in fvl), None)
        if found is None:
            return None
        hits.append(found)
    score = 0
    for w in words:
        if w in name:
            score += 2 if name.startswith(w) else 1
        elif w in path:
            score += 0
        else:
            found = next((label for k, label, fvl in props if w in fvl), None)
            if found is None:
                return None
            hits.append(found)
    seen = []
    for h in hits:
        if h not in seen:
            seen.append(h)
    return score + len(filters), " · ".join(seen[:3])

"""Toplu araç pencereleri için ortak parçalar (SolidWorks gerektirmez).

- `scan`: klasör/dosya listesinden SolidWorks dosyalarını bulur (tür, boyut, tarih).
- `with_drawings`: parçaların yanındaki aynı adlı teknik resimleri ekler.
- `name_for`: dosya adı şablonu ({name} {config} {rev} {date} ve herhangi bir özel özellik).
- `pick`: Windows klasör/dosya seçme penceresi (arka uç makinesinde açılır).
- `run_files`: dosya dosya ilerleyen, durdurulabilen iş döngüsü.
"""
from __future__ import annotations

import os
import re
import threading
import time
from pathlib import Path
from typing import Callable

KINDS = {".sldprt": "part", ".sldasm": "assembly", ".slddrw": "drawing"}
KIND_TR = {"part": "Parça", "assembly": "Montaj", "drawing": "Teknik resim"}
REV_KEYS = ("revizyon", "revision", "rev", "revizyon no", "rev.")


def kind_of(path: str) -> str | None:
    return KINDS.get(os.path.splitext(path)[1].lower())


def file_info(path: str) -> dict | None:
    p = os.path.abspath(path)
    k = kind_of(p)
    if not k or os.path.basename(p).startswith("~$") or not os.path.isfile(p):
        return None
    st = os.stat(p)
    return {"path": p, "name": os.path.basename(p), "kind": k, "folder": os.path.dirname(p),
            "size": st.st_size, "mtime": int(st.st_mtime)}


def scan(paths: list[str], recursive: bool = False, kinds: tuple[str, ...] = ("part", "assembly", "drawing"),
         limit: int = 5000) -> dict:
    """Verilen dosya ve klasörlerdeki SolidWorks dosyaları. Dönüş: files, skipped (bulunamayan yollar)."""
    out: dict[str, dict] = {}
    skipped = []
    for raw in paths or []:
        p = str(raw).strip().strip('"')
        if not p:
            continue
        if os.path.isdir(p):
            walker = os.walk(p) if recursive else [(p, [], os.listdir(p))]
            for root, _dirs, names in walker:
                for n in names:
                    info = file_info(os.path.join(root, n))
                    if info and info["kind"] in kinds:
                        out.setdefault(info["path"].lower(), info)
                        if len(out) >= limit:
                            break
        else:
            info = file_info(p)
            if info and info["kind"] in kinds:
                out.setdefault(info["path"].lower(), info)
            else:
                skipped.append(p)
    files = sorted(out.values(), key=lambda f: (f["folder"].lower(), f["name"].lower()))
    return {"ok": True, "files": files, "skipped": skipped}


def with_drawings(files: list[str]) -> list[str]:
    """Parça/montajın yanındaki aynı adlı .SLDDRW dosyalarını listeye ekler (yinelenmeden)."""
    seen = {f.lower() for f in files}
    out = list(files)
    for f in files:
        if kind_of(f) in ("part", "assembly"):
            d = os.path.splitext(f)[0] + ".SLDDRW"
            if os.path.isfile(d) and d.lower() not in seen:
                seen.add(d.lower())
                out.append(d)
    return out


def safe(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]+', "_", str(name)).strip(" .") or "dosya"


def name_for(template: str, path: str, config: str = "", props: dict | None = None, date: str = "") -> str:
    """Şablondan dosya adı (uzantısız). Bilinmeyen alan boş kalır; sonuç boşsa dosya adı kullanılır.
    {name} dosya adı, {config} yapılandırma, {rev} revizyon özelliği, {date} YYYYAAGG, {Özellik} özel özellik."""
    stem = os.path.splitext(os.path.basename(path))[0]
    low = {str(k).lower(): str(v) for k, v in (props or {}).items()}
    rev = next((low[k] for k in REV_KEYS if low.get(k)), "")
    fixed = {"name": stem, "ad": stem, "config": config, "rev": rev, "date": date or time.strftime("%Y%m%d")}

    def sub(mm):
        k = mm.group(1).strip().lower()
        return fixed[k] if k in fixed else low.get(k, "")
    out = re.sub(r"\{([^}]+)\}", sub, template or "{name}")
    out = re.sub(r"[_\- ]{2,}", lambda mm: mm.group(0)[0], out).strip("_- ")  # boş alanların bıraktığı ayraçlar
    return safe(out) if out else safe(stem)


def unique_target(target: Path, used: set[str]) -> Path:
    """Aynı toplu işte aynı ada iki çıktı yazılmasın: ad_2, ad_3..."""
    t, i = target, 2
    while str(t).lower() in used:
        t = target.with_name(f"{target.stem}_{i}{target.suffix}")
        i += 1
    used.add(str(t).lower())
    return t


# ---------------------------------------------------------------- Windows seçme penceresi
_pick_lock = threading.Lock()
SW_TYPES = [("SolidWorks dosyaları", "*.sldprt *.sldasm *.slddrw"), ("Parça", "*.sldprt"), ("Montaj", "*.sldasm"),
            ("Teknik resim", "*.slddrw"), ("Tüm dosyalar", "*.*")]


def pick(kind: str = "folder", title: str = "", initial: str = "", ext: str = "") -> list[str]:
    """kind: folder | files | file (tek dosya, ext ile süzülür: ör. ".slddrt"). Vazgeçilirse boş liste."""
    import tkinter
    from tkinter import filedialog
    with _pick_lock:
        root = tkinter.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        try:
            init = initial if initial and os.path.isdir(initial) else None
            if kind == "file":
                types = [(ext.lstrip(".").upper(), "*" + ext), ("Tümü", "*.*")] if ext else [("Tümü", "*.*")]
                res = filedialog.askopenfilename(parent=root, title=title or "Dosya seç", filetypes=types, initialdir=init)
                return [os.path.normpath(res)] if res else []
            if kind == "files":
                res = filedialog.askopenfilenames(parent=root, title=title or "Dosya seç", filetypes=SW_TYPES,
                                                  initialdir=init)
                return [os.path.normpath(p) for p in (res or ())]
            res = filedialog.askdirectory(parent=root, title=title or "Klasör seç", initialdir=init, mustexist=False)
            return [os.path.normpath(res)] if res else []
        finally:
            root.destroy()


# ---------------------------------------------------------------- dosya dosya iş döngüsü
def run_files(files: list[str], one: Callable[[str], list[dict]], report: Callable, cancel: threading.Event,
              verb: str = "İşleniyor") -> dict:
    """Her dosya için `one(path)` -> satırlar [{format, out, status: ok|skip|error, note}].
    Her satır `job_progress` olayıyla canlı gönderilir. Bir dosyadaki hata diğerlerini durdurmaz."""
    rows: list[dict] = []
    n = len(files)
    t0 = time.time()
    for i, f in enumerate(files):
        if cancel.is_set():
            break
        name = os.path.basename(f)
        report(i / max(n, 1), f"{verb}: {name} ({i + 1}/{n})")
        try:
            got = one(f) or []
        except Exception as e:  # noqa: BLE001
            got = [{"status": "error", "note": str(e)}]
        for r in got:
            r = {"file": f, "name": name, **r}
            rows.append(r)
            report(i / max(n, 1), f"{verb}: {name} ({i + 1}/{n})", row=r)
    cnt = {s: sum(r.get("status") == s for r in rows) for s in ("ok", "skip", "error")}
    stopped = cancel.is_set()
    report(1.0, "Durduruldu" if stopped else "Bitti")
    return {"ok": cnt["ok"] > 0 or (not rows and not stopped), "rows": rows[:2000], "counts": cnt,
            "cancelled": stopped, "files": n, "seconds": round(time.time() - t0, 1)}

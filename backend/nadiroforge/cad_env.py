"""CadQuery modelleme ortamı (.venv_cad): kurulum paketine girmez, ilk kullanımda tek tıkla indirilir.

Yöntem: küçük `uv` aracı (doğrulanmış zip) indirilir; uv taşınabilir Python 3.11'i ve CadQuery'yi uygulamanın
yazılabilir veri klasörüne kurar. Bilgisayarda Python kurulu olması gerekmez. Geçici önbellek sonunda silinir.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path
from typing import Callable

from . import cadquery_bridge, paths

UV_VERSION = "0.13.15"
UV_URL = f"https://github.com/astral-sh/uv/releases/download/{UV_VERSION}/uv-x86_64-pc-windows-msvc.zip"
UV_SHA256 = "acd56d3aa1f34368c52f7f5d3230abdf3e17f43247c396c0096821f5219b5c6c"
CADQUERY = "cadquery==2.8.0"
PYTHON = "3.11"
DOWNLOAD_MB = 420  # uv + Python + CadQuery ve bağımlılıkları (yaklaşık)
_NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def tools_dir() -> Path:
    return paths.data("tools", "uv")


def venv_dir() -> Path:
    return paths.data(".venv_cad")


def installed() -> bool:
    return cadquery_bridge.python_exe() is not None


def status() -> dict:
    return {"installed": installed(), "download_mb": 0 if installed() else DOWNLOAD_MB}


def _env() -> dict:
    t = tools_dir()
    return {**os.environ, "UV_PYTHON_INSTALL_DIR": str(t / "python"), "UV_CACHE_DIR": str(t / "cache"),
            "UV_NO_CONFIG": "1", "PYTHONIOENCODING": "utf-8"}


def _uv(say: Callable[[float, str], None]) -> Path:
    exe = tools_dir() / "uv.exe"
    if exe.exists():
        return exe
    t = tools_dir()
    t.mkdir(parents=True, exist_ok=True)
    zpath = t / "uv.zip"
    h = hashlib.sha256()
    req = urllib.request.Request(UV_URL, headers={"User-Agent": "SolidNadiro"})
    with urllib.request.urlopen(req, timeout=60) as r, open(zpath, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
            h.update(chunk)
    if h.hexdigest() != UV_SHA256:
        zpath.unlink(missing_ok=True)
        raise RuntimeError("Kurulum aracı doğrulanamadı (SHA-256 tutmuyor). Tekrar deneyin.")
    with zipfile.ZipFile(zpath) as z:
        for n in z.namelist():
            if Path(n).name in ("uv.exe", "uvx.exe"):
                (t / Path(n).name).write_bytes(z.read(n))
    zpath.unlink(missing_ok=True)
    if not exe.exists():
        raise RuntimeError("uv.exe arşivde bulunamadı.")
    say(0.05, "Kurulum aracı hazır")
    return exe


def _run(args: list[str], say: Callable[[float, str], None], start: float, end: float, label: str) -> None:
    p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                         errors="replace", env=_env(), creationflags=_NOWIN)
    tail: list[str] = []
    n = 0
    for line in p.stdout:  # type: ignore[union-attr]
        line = line.strip()
        if not line:
            continue
        tail = (tail + [line])[-15:]
        n += 1
        say(min(end - 0.01, start + (end - start) * (1 - 1 / (1 + n / 20))), f"{label}: {line[:80]}")
    if p.wait() != 0:
        raise RuntimeError(f"{label} başarısız:\n" + "\n".join(tail[-8:]))


def install(progress: Callable[[float, str], None] | None = None) -> dict:
    """Ortamı kurar. progress(0..1, metin). Yarım kalan kurulum bir sonraki denemede baştan yapılır."""
    say = progress or (lambda f, t: None)
    if installed():
        return {"ok": True, "already": True, "path": str(cadquery_bridge.python_exe())}
    say(0.0, "Kurulum aracı indiriliyor")
    uv = _uv(say)
    v = venv_dir()
    if v.exists():
        shutil.rmtree(v, ignore_errors=True)
    _run([str(uv), "venv", "--python", PYTHON, "--python-preference", "only-managed", str(v)],
         say, 0.05, 0.25, "Python hazırlanıyor")
    py = v / "Scripts" / "python.exe"
    _run([str(uv), "pip", "install", "--python", str(py), CADQUERY], say, 0.25, 0.95, "CadQuery kuruluyor")
    say(0.96, "Deneniyor")
    r = subprocess.run([str(py), "-c", "import cadquery as cq; print(cq.Workplane().box(1,1,1).val().Volume())"],
                       capture_output=True, text=True, timeout=300, env=_env(), creationflags=_NOWIN)
    if r.returncode != 0:
        raise RuntimeError("CadQuery kuruldu ama çalışmadı: " + (r.stderr or r.stdout)[-400:])
    shutil.rmtree(tools_dir() / "cache", ignore_errors=True)
    say(1.0, "Hazır")
    return {"ok": True, "path": str(py)}

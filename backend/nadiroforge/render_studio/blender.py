"""Blender'ı bulur ya da isteğe bağlı indirir (taşınabilir zip, kurulum programı yok).

Kurulum dosyasına Blender girmez: Render sekmesinde kullanıcı "İndir"e basarsa resmi sunucudan
taşınabilir zip indirilir, SHA-256 ile doğrulanır ve uygulama klasöründeki tools\\blender altına açılır.
"""
from __future__ import annotations

import hashlib
import logging
import os
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path
from typing import Callable

from .. import config, paths

log = logging.getLogger("nadiroforge.render")

VERSION = "5.2.5"  # LTS
ZIP_NAME = f"blender-{VERSION}-windows-x64.zip"
URL = f"https://download.blender.org/release/Blender{VERSION.rsplit('.', 1)[0]}/{ZIP_NAME}"
SHA256 = "1fad54a676c3bb08fdcb5a2ae1eaaf02f8c492af02bd5ca292bcdbb28b6bb29a"
SIZE_MB = 387


# Gerçekçi yansıma ve ışık için 2K ortam haritaları (Poly Haven, CC0). Blender'la birlikte indirilir.
HDRI_URL = "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/{name}"
HDRIS = {"studio_small_09_2k.hdr": 6.0, "studio_small_08_2k.hdr": 5.7, "industrial_workshop_foundry_2k.hdr": 6.3,
         "kloofendal_48d_partly_cloudy_puresky_2k.hdr": 5.2}


def install_dir() -> Path:
    return paths.data("tools", "blender")


def hdri_dir() -> Path:
    return install_dir() / "hdri"


def hdri_missing() -> list[str]:
    d = hdri_dir()
    return [n for n in HDRIS if not (d / n).is_file() or (d / n).stat().st_size < 100_000]


def _candidates() -> list[Path]:
    out = []
    if config.get("render.blender_path"):
        out.append(Path(config.get("render.blender_path")))
    root = install_dir()
    if root.exists():
        out += sorted(root.glob("blender-*/blender.exe"), reverse=True)
    for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", "")):
        if base:
            out += sorted(Path(base, "Blender Foundation").glob("Blender*/blender.exe"), reverse=True)
    w = shutil.which("blender")
    if w:
        out.append(Path(w))
    return out


def find() -> Path | None:
    for p in _candidates():
        if p.is_file():
            return p
    return None


def version(exe: Path) -> str:
    try:
        r = subprocess.run([str(exe), "-b", "--factory-startup", "-v"], capture_output=True, text=True, timeout=60,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        line = next((x for x in r.stdout.splitlines() if x.startswith("Blender ")), "")
        return line.replace("Blender", "").strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def status() -> dict:
    exe = find()
    miss = hdri_missing()
    mb = (0 if exe else SIZE_MB) + round(sum(HDRIS[n] for n in miss))
    return {"installed": bool(exe), "path": str(exe) if exe else None, "download_mb": mb,
            "download_version": VERSION, "install_dir": str(install_dir()), "hdri_missing": len(miss)}


def download_hdris(say: Callable[[float, str], None], start: float = 0.0, span: float = 1.0) -> None:
    d = hdri_dir()
    d.mkdir(parents=True, exist_ok=True)
    miss = hdri_missing()
    for i, n in enumerate(miss):
        say(start + span * i / max(len(miss), 1), f"Işık haritası indiriliyor ({i + 1}/{len(miss)})")
        req = urllib.request.Request(HDRI_URL.format(name=n), headers={"User-Agent": "NadiroForge"})
        tmp = d / (n + ".part")
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
        tmp.replace(d / n)


def download(progress: Callable[[float, str], None] | None = None) -> dict:
    """Zip'i indirir, doğrular, açar. progress(0..1, metin)."""
    say = progress or (lambda f, t: None)
    root = install_dir()
    root.mkdir(parents=True, exist_ok=True)
    if find():  # motor var, yalnız eksik ışık haritaları
        download_hdris(say)
        say(1.0, "Hazır")
        return {"ok": True, "path": str(find()), "version": VERSION}
    tmp = root / (ZIP_NAME + ".part")
    zpath = root / ZIP_NAME
    if not (zpath.exists() and _sha(zpath) == SHA256):
        h = hashlib.sha256()
        req = urllib.request.Request(URL, headers={"User-Agent": "NadiroForge"})
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0) or SIZE_MB * 1024 * 1024
            got = 0
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                h.update(chunk)
                got += len(chunk)
                say(0.85 * got / total, f"İndiriliyor: {got // (1 << 20)} / {total // (1 << 20)} MB")
        if h.hexdigest() != SHA256:
            tmp.unlink(missing_ok=True)
            raise RuntimeError("İndirilen dosya doğrulanamadı (SHA-256 tutmuyor). Tekrar deneyin.")
        tmp.replace(zpath)
    say(0.87, "Arşiv açılıyor…")
    with zipfile.ZipFile(zpath) as z:
        z.extractall(root)
    zpath.unlink(missing_ok=True)
    exe = find()
    if not exe:
        raise RuntimeError("Blender açıldı ama blender.exe bulunamadı.")
    try:
        download_hdris(say, 0.9, 0.1)
    except OSError as e:  # ışık haritaları olmadan da render alınır (Blender'ın küçük haritaları)
        log.warning("ışık haritaları indirilemedi: %s", e)
    say(1.0, "Blender hazır")
    return {"ok": True, "path": str(exe), "version": VERSION}


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

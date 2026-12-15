"""PyInstaller uyumlu yol çözümleme.

- Paketlenmiş (frozen) durumda salt-okunur kaynaklar (ui, varsayılan config) `sys._MEIPASS` altındadır,
  yazılabilir veriler (config.json, chroma_db, logs, output) ise .exe'nin yanındaki klasördedir.
- Geliştirme ortamında her ikisi de proje kökü (`D:\\NadiroForge_AI`) olur.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def resource_root() -> Path:
    """Paketle gelen salt-okunur dosyaların kökü."""
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parents[2]


def app_root() -> Path:
    """Yazılabilir veri kökü. NADIROFORGE_HOME ile ezilebilir."""
    env = os.environ.get("NADIROFORGE_HOME")
    if env:
        return Path(env)
    if is_frozen():
        exe_dir = Path(sys.executable).resolve().parent
        # dist\NadiroForge_Backend\NadiroForge_Backend.exe -> config.json içeren ilk üst klasör (proje kökü)
        for cand in (exe_dir, *list(exe_dir.parents)[:3]):
            if (cand / "config.json").exists():
                return cand
        return exe_dir
    return Path(__file__).resolve().parents[2]


def resource(*parts: str) -> Path:
    return resource_root().joinpath(*parts)


def data(*parts: str) -> Path:
    p = app_root().joinpath(*parts)
    return p


def ensure_dir(p: Path) -> Path:
    p.mkdir(parents=True, exist_ok=True)
    return p


UI_DIR = lambda: resource("ui")  # noqa: E731
CONFIG_FILE = lambda: data("config.json")  # noqa: E731
CHROMA_DIR = lambda: data("rag", "chroma_db")  # noqa: E731
LOG_DIR = lambda: ensure_dir(data("logs"))  # noqa: E731
OUTPUT_DIR = lambda: ensure_dir(data("output"))  # noqa: E731

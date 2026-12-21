"""config.json yükleme/kaydetme. Eksik anahtarlar varsayılanlarla doldurulur."""
from __future__ import annotations

import copy
import json
import threading
from typing import Any

from . import paths

DEFAULTS: dict[str, Any] = {
    "server": {"host": "127.0.0.1", "port": 8765},
    "lmstudio": {
        "base_url": "http://127.0.0.1:1234/v1",
        "api_key": "lm-studio",
        "lms_path": "",  # boşsa PATH ve %USERPROFILE%\\.lmstudio\\bin\\lms.exe denenir
        "vram_budget_gb": "auto",  # "auto" = algılanan VRAM; minimum donanım 8 GB VRAM + 32 GB RAM
        "context_length": 16384,
        "gpu_offload": "max",
        "load_timeout_s": 300,
        "request_timeout_s": 900,
        "profiles": {},  # ajan -> {model, context_length, gpu, temperature, max_tokens, ...}; boş = LM Studio ayarı
        "reuse_loaded": True,  # model LM Studio'da zaten yüklüyse yeniden yükleme (kullanıcı ayarları korunur)
    },
    "models": {
        # LM Studio model anahtarları (`lms ls` çıktısındaki ad)
        "coder": "",
        "vision": "",
        "temperature": 0.2,
        "max_tokens": 4096,
        # "none": modelin uzun "düşünme" çıktısını kapatır (gemma/qwen3). Hız ~10x; boş bırakılırsa model varsayılanı.
        "reasoning_effort": "none",
    },
    "rag": {
        "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
        "device": "cpu",
        "top_k": 4,
    },
    "agent": {
        "max_steps": 16,
        "auto_run_dynamic_code": False,  # True ise LLM'in ürettiği kod onaysız çalışır
        "visual_self_heal": False,  # ⋯ menüsünden elle doğrulama var; otomatik kapalı (hız)
        "deep_thinking": False,  # açıkken: yakın çekimli analiz + özellik listesi (bulut modeli varsa onunla)
    },
    "solidworks": {"part_template": "", "screenshot_size": [1024, 768]},
}

_lock = threading.Lock()
_cache: dict[str, Any] | None = None


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load(force: bool = False) -> dict[str, Any]:
    global _cache
    with _lock:
        if _cache is not None and not force:
            return _cache
        f = paths.CONFIG_FILE()
        user = {}
        if f.exists():
            user = json.loads(f.read_text(encoding="utf-8"))
        _cache = _merge(DEFAULTS, user)
        return _cache


def save(cfg: dict[str, Any]) -> None:
    global _cache
    with _lock:
        paths.CONFIG_FILE().write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
        _cache = cfg


def get(path: str, default: Any = None) -> Any:
    node: Any = load()
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return default
        node = node[part]
    return node

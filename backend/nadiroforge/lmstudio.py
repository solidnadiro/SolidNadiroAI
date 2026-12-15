"""LM Studio entegrasyonu: OpenAI uyumlu istemci + `lms` CLI ile 4 GB VRAM swap yöneticisi."""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

import httpx

from . import config

log = logging.getLogger("nadiroforge.lmstudio")
_NOWIN = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW


def lms_path() -> str | None:
    p = config.get("lmstudio.lms_path") or shutil.which("lms")
    if p and Path(p).exists():
        return p
    cand = Path.home() / ".lmstudio" / "bin" / ("lms.exe" if os.name == "nt" else "lms")
    return str(cand) if cand.exists() else None


def run_lms(*args: str, timeout: float = 60) -> tuple[int, str]:
    exe = lms_path()
    if not exe:
        return 127, "lms CLI bulunamadı (LM Studio > Developer > 'Install lms CLI')"
    try:
        p = subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, creationflags=_NOWIN)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, f"lms {' '.join(args)} zaman aşımı"


# --------------------------------------------------------------------------- model keşfi
_SIZE_RE = re.compile(r"([\d.]+)\s*(GB|MB)")


def list_models() -> list[dict]:
    """`lms ls --json` (yoksa metin çıktısı) ile yüklü LLM'leri döndürür."""
    code, out = run_lms("ls", "--json")
    models: list[dict] = []
    if code == 0:
        try:
            for m in json.loads(out):
                if m.get("type", "llm") != "llm":
                    continue
                models.append({
                    "key": m.get("modelKey") or m.get("path"),
                    "size_gb": round((m.get("sizeBytes") or 0) / 1e9, 2),
                    "vision": bool(m.get("vision")),
                    "tool_use": bool(m.get("trainedForToolUse")),
                    "arch": m.get("architecture"),
                    "params": m.get("paramsString"),
                })
            return models
        except json.JSONDecodeError:
            pass
    code, out = run_lms("ls")
    section = None
    for line in out.splitlines():
        s = line.strip()
        if s.startswith("LLM"):
            section = "llm"; continue
        if s.startswith("EMBEDDING"):
            section = "emb"; continue
        if section != "llm" or not s:
            continue
        cols = re.split(r"\s{2,}", s)
        if len(cols) < 3:
            continue
        m = _SIZE_RE.search(s)
        size = float(m.group(1)) / (1000 if m and m.group(2) == "MB" else 1) if m else 0
        models.append({"key": cols[0].split(" (")[0], "size_gb": round(size, 2),
                       "vision": None, "tool_use": None, "arch": cols[2] if len(cols) > 2 else None})
    return models


def vram_budget() -> float:
    """config 'auto' -> algılanan GPU VRAM'i (en az 8 GB minimum donanım varsayılır)."""
    v = config.get("lmstudio.vram_budget_gb", "auto")
    if str(v).lower() == "auto":
        from . import hardware
        return max(hardware.check()["vram_gb"], hardware.MIN_VRAM_GB) if os.name == "nt" else hardware.MIN_VRAM_GB
    return float(v)


def kv_reserve_gb() -> float:
    """Bağlam (KV cache) + çalışma alanı payı: 16K bağlamda ~1.8 GB."""
    return 0.8 + float(config.get("lmstudio.context_length", 16384)) / 16384


def pick_models(models: list[dict], budget_gb: float) -> dict[str, str]:
    """VRAM bütçesine sığan en iyi coder/vision modelini seçer (~0.8 GB KV/bağlam payı bırakır)."""
    # offload_allowance > 0: ekran kartını aşan daha büyük modele izin ver (daha yavaş; ölçümde 27B dense 20 kat yavaştı)
    over = float(config.get("models.offload_allowance", 0.0))
    fit = [m for m in models if m["size_gb"] and m["size_gb"] <= budget_gb * (1 + over) - kv_reserve_gb()
           and (m.get("arch") or "").lower() not in ("clip",) and "@bf16" not in (m["key"] or "")]

    def score(m: dict, want: str) -> float:
        k = (m["key"] or "").lower()
        s = m["size_gb"]
        if "coder" in k:
            s += 3 if want == "coder" else 0
        if "q4_k_m" in k:
            s += 1
        if want == "vision" and (m.get("vision") or "vl" in k or "qwen3.5" in k or "gemma" in k):
            s += 3
        if m.get("tool_use"):
            s += 1
        if k.startswith(("lmstudio-community/", "qwen/", "google/")):
            s += 0.5
        return s

    out = {"coder": "", "vision": ""}
    strict = [m for m in fit if m["size_gb"] <= budget_gb - kv_reserve_gb()]  # kod modeli hız için tamamen VRAM'de
    if strict or fit:
        out["coder"] = max(strict or fit, key=lambda m: score(m, "coder"))["key"]
    # Vision: yalnızca LM Studio'nun görsel destekli dediği (ya da adı -vl- içeren) modeller.
    vis = [m for m in models if (m.get("arch") or "").lower() != "clip" and
           (m.get("vision") or re.search(r"[-_.]vl[-_.]|vision", (m["key"] or "").lower()))]
    vis_fit = [m for m in vis if m in fit]
    if vis_fit:
        out["vision"] = max(vis_fit, key=lambda m: score(m, "vision"))["key"]
    elif vis:  # bütçeye sığan yoksa en küçüğü; VramManager kısmi GPU offload ile bütçede tutar
        out["vision"] = min(vis, key=lambda m: m["size_gb"] or 99)["key"]
    # görsel model araç da kullanabiliyorsa ve en az kod modeli kadar büyükse ikisi aynı olsun (model değişimi yok)
    vm = next((m for m in models if m["key"] == out["vision"]), None)
    cm = next((m for m in models if m["key"] == out["coder"]), None)
    if vm and vm.get("tool_use") and vm["size_gb"] <= budget_gb - kv_reserve_gb() \
            and (not cm or vm["size_gb"] >= cm["size_gb"]):
        out["coder"] = vm["key"]
    return out


def gpu_ratio(key: str) -> str:
    """Model VRAM bütçesine sığmıyorsa katmanların bir kısmını CPU'ya bırakan offload oranı."""
    lm = config.load()["lmstudio"]
    if str(lm["gpu_offload"]) != "max":
        return str(lm["gpu_offload"])
    size = next((m["size_gb"] for m in list_models() if m["key"] == key), 0)
    budget = vram_budget() - kv_reserve_gb()
    if not size or size <= budget:
        return "max"
    return f"{max(0.1, budget / size):.2f}"


def auto_configure(save: bool = True) -> dict:
    cfg = config.load()
    models = list_models()
    picked = pick_models(models, vram_budget())
    changed = False
    size = {m["key"]: m["size_gb"] or 0 for m in models}
    for role in ("coder", "vision"):
        cur = cfg["models"].get(role)
        better = picked[role] and cfg["models"].get("auto_upgrade", True) and cur in size \
            and size.get(picked[role], 0) > size[cur] + 1
        if picked[role] and (not cur or better):  # donanımın kaldırdığı daha güçlü model indirildiyse ona geç
            cfg["models"][role] = picked[role]
            changed = True
    if changed and save:
        config.save(cfg)
    return {"models": models, "picked": picked, "config": cfg["models"],
            "missing": [r for r in ("coder", "vision") if not cfg["models"].get(r)]}


# --------------------------------------------------------------------------- sunucu ve VRAM swap
def server_up(timeout: float = 2.0) -> bool:
    try:
        r = httpx.get(config.get("lmstudio.base_url").rstrip("/") + "/models", timeout=timeout)
        return r.status_code == 200
    except Exception:
        return False


def ensure_server() -> bool:
    if server_up():
        return True
    run_lms("server", "start", timeout=60)
    for _ in range(30):
        if server_up():
            return True
        time.sleep(1)
    return False


def loaded_models() -> list[str]:
    code, out = run_lms("ps", "--json")
    if code == 0:
        try:
            return [m.get("identifier") or m.get("modelKey") for m in json.loads(out)]
        except json.JSONDecodeError:
            pass
    try:
        r = httpx.get(config.get("lmstudio.base_url").replace("/v1", "") + "/api/v0/models", timeout=3)
        return [m["id"] for m in r.json().get("data", []) if m.get("state") == "loaded"]
    except Exception:
        return []


class VramManager:
    """Aynı anda VRAM'de tek model tutar. Rol değişince `lms unload --all` + `lms load`."""

    def __init__(self):
        self._lock = threading.RLock()
        self.current: str | None = None

    def _same(self, key: str, loaded: list[str]) -> bool:
        k = key.split("@")[0].split("/")[-1].lower()
        return any(k in (m or "").lower() for m in loaded)

    def ensure(self, role: str) -> str:
        key = config.get(f"models.{role}")
        if not key:
            raise RuntimeError(f"'{role}' rolü için model seçilmemiş: LM Studio'dan bir model indirip Ayarlar'dan seçin.")
        with self._lock:
            if not ensure_server():
                raise RuntimeError("LM Studio sunucusu başlatılamadı (localhost:1234)")
            loaded = loaded_models()
            if self.current == key and self._same(key, loaded):
                return key
            if len(loaded) == 1 and self._same(key, loaded) and self.current is not None:
                self.current = key
                return key
            # bu süreçte ilk kullanım: model başka ayarlarla (ör. eski kısmi GPU) yüklü kalmış olabilir -> yeniden yükle
            log.info("VRAM swap: unload --all -> load %s", key)
            run_lms("unload", "--all", timeout=60)
            lm = config.load()["lmstudio"]
            ratio = gpu_ratio(key)
            log.info("GPU offload %s (bütçe %s GB)", ratio, vram_budget())
            args = ["load", key, "--gpu", ratio, "--context-length",
                    str(lm["context_length"]), "-y"]
            code, out = run_lms(*args, timeout=float(lm["load_timeout_s"]))
            if code != 0:
                raise RuntimeError(f"Model yüklenemedi ({key}): {out[-400:]}")
            self.current = key
            return key

    def unload_all(self):
        with self._lock:
            run_lms("unload", "--all", timeout=60)
            self.current = None


VRAM = VramManager()


def client():
    from openai import OpenAI
    return OpenAI(base_url=config.get("lmstudio.base_url"), api_key=config.get("lmstudio.api_key"),
                  timeout=float(config.get("lmstudio.request_timeout_s", 900)))


def model_id_for(role: str) -> str:
    """Yüklü modelin API kimliği (`lms load` sonrası genelde anahtarın @ öncesi kısmı)."""
    key = VRAM.ensure(role)
    loaded = loaded_models()
    base = key.split("@")[0].lower()
    for m in loaded:
        if m and (m.lower() == key.lower() or m.lower().startswith(base.split("/")[-1])
                  or base in m.lower()):
            return m
    return key


def chat(role: str, messages: list[dict], tools: list[dict] | None = None, tier: str | None = None, **kw) -> Any:
    """tier='fast'|'smart' ve bulut ayarlıysa bulut modeline, değilse yerel LM Studio modeline gider."""
    if tier:
        from . import cloud
        if cloud.available():
            try:
                return cloud.chat(tier, messages, tools=tools, **dict(kw))
            except cloud.QuotaExhausted:
                if not server_up():  # yerel model de yoksa hata kullanıcıya gider
                    raise
                log.warning("bulut kotası dolu; yerel modele geçildi")
    mid = model_id_for(role)
    params: dict[str, Any] = {
        "model": mid, "messages": messages,
        "temperature": kw.pop("temperature", config.get("models.temperature", 0.2)),
        "max_tokens": kw.pop("max_tokens", config.get("models.max_tokens", 2048)),
    }
    if tools:
        params["tools"] = tools
        params["tool_choice"] = "auto"
    eff = config.get("models.reasoning_effort", "none")
    if eff and "reasoning_effort" not in kw:
        params["reasoning_effort"] = eff
    params.update(kw)
    return client().chat.completions.create(**params)

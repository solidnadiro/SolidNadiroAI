"""LM Studio entegrasyonu: OpenAI uyumlu istemci + `lms` CLI ile 4 GB VRAM swap yöneticisi."""
from __future__ import annotations

import contextlib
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



# --------------------------------------------------------------------------- ajan profilleri
# Her ajan (rol) kendi LM Studio ayarlarıyla çalışabilir. Boş bırakılan ayar LM Studio'nun kendi (modele kaydedilmiş)
# ayarıdır: program hiçbir şeyi değiştirmez. Model LM Studio'da zaten yüklüyse olduğu gibi kullanılır, yeniden
# yüklenmez (kullanıcının LM Studio'da verdiği bağlam, GPU, flash attention vb. her komutta korunur).
AGENTS: dict[str, dict] = {
    "coder": {"title": "Ajan (sohbet ve SolidWorks işleri)", "fallback": []},
    "vision": {"title": "Resim / fotoğraf okuma", "fallback": []},
    "assembly": {"title": "Montaj ve serbest tasarım (CadQuery)", "fallback": ["coder_big", "coder"]},
    "research": {"title": "İnternet araştırması", "fallback": ["coder"]},
    "coder_big": {"title": "Yazıdan CAD (büyük model)", "fallback": ["coder"], "hidden": True},
    "cad_vision": {"title": "Fotoğraftan CAD", "fallback": ["vision"], "hidden": True},
}
LOAD_KEYS = ("context_length", "gpu", "parallel", "ttl")
REQ_KEYS = ("temperature", "max_tokens", "top_p", "top_k", "repeat_penalty", "reasoning_effort")


def profile(role: str) -> dict:
    """Rolün etkin ayarları: kendi profili, yoksa geri dönüş rolünün profili; model ise models.<rol>'den."""
    profs = config.get("lmstudio.profiles") or {}
    chain = [role, *AGENTS.get(role, {}).get("fallback", [])]
    model, owner = "", role
    for r in chain:
        p = profs.get(r) or {}
        m = (p.get("model") or config.get(f"models.{r}") or "").strip()
        if m:
            model, owner = m, r
            break
    own = dict(profs.get(owner) or {})
    own.update({k: v for k, v in (profs.get(role) or {}).items() if v not in (None, "")})
    own["model"] = model
    own["role"] = owner
    return own


def save_profile(role: str, data: dict) -> dict:
    cfg = config.load()
    lm = cfg.setdefault("lmstudio", {})
    profs = lm.setdefault("profiles", {})
    clean: dict = {}
    for k in ("model", *LOAD_KEYS, *REQ_KEYS):
        v = data.get(k)
        if v in (None, ""):
            continue
        if k in ("context_length", "parallel", "ttl", "max_tokens", "top_k"):
            try:
                v = int(float(v))
            except (TypeError, ValueError):
                continue
        elif k in ("temperature", "top_p", "repeat_penalty"):
            try:
                v = float(v)
            except (TypeError, ValueError):
                continue
        clean[k] = v
    profs[role] = clean
    if "model" in clean and role in ("coder", "vision", "coder_big"):
        cfg.setdefault("models", {})[role] = clean["model"]
    config.save(cfg)
    return clean


def loaded_info() -> list[dict]:
    """LM Studio'da şu an yüklü modeller: identifier, modelKey, contextLength."""
    code, out = run_lms("ps", "--json")
    if code == 0:
        try:
            return [{"identifier": m.get("identifier") or m.get("modelKey"), "key": m.get("modelKey") or m.get("path"),
                     "context": m.get("contextLength")} for m in json.loads(out)]
        except json.JSONDecodeError:
            pass
    return [{"identifier": i, "key": i, "context": None} for i in loaded_models()]


def _same_key(a: str, b: str) -> bool:
    a = (a or "").split("@")[0].lower()
    b = (b or "").split("@")[0].lower()
    return bool(a and b) and (a == b or a.split("/")[-1] == b.split("/")[-1])


class VramManager:
    """Ajanların modellerini LM Studio'da hazır tutar; kullanıcının ayarlarına dokunmaz.

    - Model zaten yüklüyse (kim yüklemiş olursa olsun) aynen kullanılır.
    - Ajan profilinde açık bir yükleme ayarı (bağlam, GPU...) varsa model o ajana özel kimlikle (nf-<rol>) bu
      ayarlarla bir kez yüklenir; sonraki komutlarda yeniden yüklenmez.
    - Bellek yetmezse yalnız programın kendi yüklediği modeller boşaltılır; kullanıcının yüklediklerine dokunulmaz.
    """

    def __init__(self):
        self._lock = threading.RLock()
        self.current: str | None = None
        self.own: set[str] = set()  # bu programın yüklediği kimlikler

    def ensure(self, role: str) -> str:
        """Rolün API'de kullanılacak model kimliğini döndürür (gerekirse yükler)."""
        prof = profile(role)
        key = prof.get("model")
        if not key:
            raise RuntimeError(f"'{AGENTS.get(role, {}).get('title', role)}' için model seçilmemiş: "
                               "LM Studio'dan bir model indirip Ayarlar'dan seçin.")
        load_opts = {k: prof[k] for k in LOAD_KEYS if prof.get(k) not in (None, "")}
        ident = f"nf-{prof['role']}" if load_opts else None
        with self._lock:
            if not ensure_server():
                raise RuntimeError("LM Studio sunucusu başlatılamadı (localhost:1234)")
            loaded = loaded_info()
            if ident:  # bu ajana özel ayarlarla yüklenmiş kopya
                hit = next((m for m in loaded if m["identifier"] == ident and _same_key(m["key"], key)), None)
                if not hit and config.get("lmstudio.reuse_loaded", True):
                    # aynı model kullanıcının istediği bağlamla zaten açıksa ikinci kopya yükleme
                    want = load_opts.get("context_length")
                    hit = next((m for m in loaded if _same_key(m["key"], key) and want and m["context"] == want
                                and "gpu" not in load_opts), None)
            else:
                hit = next((m for m in loaded if _same_key(m["key"], key) or _same_key(m["identifier"], key)), None)
            if hit:
                self.current = hit["identifier"]
                return hit["identifier"]
            if ident and any(m["identifier"] == ident for m in loaded):  # kimlik başka modelde kalmış
                run_lms("unload", ident, timeout=60)
                self.own.discard(ident)
            args = ["load", key, "-y"]
            if ident:
                args += ["--identifier", ident]
            if "context_length" in load_opts:
                args += ["--context-length", str(load_opts["context_length"])]
            if "gpu" in load_opts:
                args += ["--gpu", str(load_opts["gpu"])]
            if "parallel" in load_opts:
                args += ["--parallel", str(load_opts["parallel"])]
            if "ttl" in load_opts:
                args += ["--ttl", str(load_opts["ttl"])]
            timeout = float(config.get("lmstudio.load_timeout_s", 300))
            log.info("LM Studio yükleme (%s): %s", role, " ".join(args))
            code, out = run_lms(*args, timeout=timeout)
            if code != 0 and self.own:  # bellek yetmedi: yalnız kendi yüklediklerimizi boşalt, tekrar dene
                self.release_own()
                code, out = run_lms(*args, timeout=timeout)
            if code != 0:
                raise RuntimeError(f"Model yüklenemedi ({key}): {out[-400:]}")
            got = ident
            if not got:
                after = loaded_info()
                got = next((m["identifier"] for m in after if _same_key(m["key"], key)), key)
            self.own.add(got)
            self.current = got
            return got

    def release_own(self):
        """Yalnız bu programın yüklediği modelleri boşaltır (render, SolidWorks bellek uyarısı)."""
        with self._lock:
            for ident in list(self.own):
                run_lms("unload", ident, timeout=60)
            self.own.clear()
            self.current = None

    def unload_all(self):
        """Kullanıcı 'Modelleri boşalt' dediğinde: LM Studio'daki bütün modeller."""
        with self._lock:
            run_lms("unload", "--all", timeout=60)
            self.own.clear()
            self.current = None


VRAM = VramManager()


def client():
    from openai import OpenAI
    return OpenAI(base_url=config.get("lmstudio.base_url"), api_key=config.get("lmstudio.api_key"),
                  timeout=float(config.get("lmstudio.request_timeout_s", 900)))


def model_id_for(role: str) -> str:
    """Rolün LM Studio API kimliği (yüklü kopyanın identifier'ı)."""
    return VRAM.ensure(role)


# Model çağrısı gözlemcileri: arayüzde "şu an ne yapıyor" çubuğu için {"type": "llm", ...} olayı alır.
OBSERVERS: list = []
ROLE_TR = {"coder": "ajan", "vision": "resim okuma", "assembly": "montaj", "research": "araştırma",
           "coder_big": "ajan", "cad_vision": "resim okuma"}


def _notify(ev: dict) -> None:
    for f in list(OBSERVERS):
        try:
            f(ev)
        except Exception:  # noqa: BLE001
            pass


def _where(tier: str | None) -> tuple[str, str]:
    """(nerede, model) tahmini: bulut ayarlıysa zincirin ilk modeli, değilse yerel model."""
    if tier:
        try:
            from . import cloud
            if cloud.available():
                ch = cloud.chain(tier)
                prov = (cloud._cfg().get("provider") or "bulut")
                return ("antigravity" if prov == "antigravity" else "bulut"), (ch[0] if ch else prov)
        except Exception:  # noqa: BLE001
            pass
    return "yerel", ""


def chat(role: str, messages: list[dict], tools: list[dict] | None = None, tier: str | None = None, **kw) -> Any:
    """Gözlemcilere başlangıç/bitiş bildirir; asıl iş _chat'te."""
    if not OBSERVERS:
        return _chat(role, messages, tools, tier, **kw)
    where, model = _where(tier)
    if where == "yerel":
        with contextlib.suppress(Exception):
            model = (profile(role) or {}).get("model") or ""
    t0 = time.time()
    _notify({"type": "llm", "phase": "start", "role": role, "role_tr": ROLE_TR.get(role, role), "where": where,
             "model": model, "tools": bool(tools)})
    try:
        r = _chat(role, messages, tools, tier, **kw)
    except Exception as e:
        _notify({"type": "llm", "phase": "error", "role": role, "where": where, "model": model,
                 "seconds": round(time.time() - t0, 1), "error": str(e)[:200]})
        raise
    u = getattr(r, "usage", None)
    _notify({"type": "llm", "phase": "end", "role": role, "role_tr": ROLE_TR.get(role, role), "where": where,
             "model": str(getattr(r, "model", "") or model), "seconds": round(time.time() - t0, 1),
             "tokens_in": int(getattr(u, "prompt_tokens", 0) or 0), "tokens_out": int(getattr(u, "completion_tokens", 0) or 0)})
    return r


def _chat(role: str, messages: list[dict], tools: list[dict] | None = None, tier: str | None = None, **kw) -> Any:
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
    prof = profile(role)
    mid = model_id_for(role)
    params: dict[str, Any] = {
        "model": mid, "messages": messages,
        "temperature": kw.pop("temperature", config.get("models.temperature", 0.2)),
        "max_tokens": kw.pop("max_tokens", config.get("models.max_tokens", 2048)),
    }
    # ajan profilinde kullanıcının verdiği değerler program varsayılanlarından önce gelir
    for k in ("temperature", "max_tokens", "top_p"):
        if prof.get(k) not in (None, ""):
            params[k] = prof[k]
    extra = {k: prof[k] for k in ("top_k", "repeat_penalty") if prof.get(k) not in (None, "")}
    if extra:
        params["extra_body"] = extra
    if tools:
        params["tools"] = tools
        params["tool_choice"] = "auto"
    eff = prof.get("reasoning_effort") or config.get("models.reasoning_effort", "none")
    if eff and eff != "model" and "reasoning_effort" not in kw:
        params["reasoning_effort"] = eff
    params.update(kw)
    return client().chat.completions.create(**params)

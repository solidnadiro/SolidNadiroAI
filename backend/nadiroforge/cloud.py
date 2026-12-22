"""İsteğe bağlı bulut modelleri (Claude, OpenAI, Gemini, OpenRouter ya da OpenAI uyumlu herhangi bir servis).

Varsayılan yerel çalışmadır. Kullanıcı bir API anahtarı girerse mod "auto" olur: basit işler yerelde (ücretsiz), yerel
modelin zorlandığı işler (karmaşık teknik resim okuma, makine tasarımı, yerelde başarısız olan istek) bulutta
yapılır. Model sağlayıcının model listesinden otomatik seçilir: "fast" (ucuz) ve "smart" (güçlü, yine de en pahalısı
değil). Anahtar Windows DPAPI ile şifrelenip saklanır; harcanan token'lar output/chat/usage.json'a yazılır.
"""
from __future__ import annotations

import base64
import json
import logging
import re
import threading
import time
from typing import Any

from . import config, paths

log = logging.getLogger("nadiroforge.cloud")

PROVIDERS = {
    "anthropic": {"name": "Claude (Anthropic)", "base_url": "https://api.anthropic.com/v1/",
                  "defaults": {"fast": "claude-haiku-5-5", "smart": "claude-sonnet-5-5"}},
    "openai": {"name": "OpenAI", "base_url": "https://api.openai.com/v1",
               "defaults": {"fast": "gpt-5-mini", "smart": "gpt-5"}},
    "gemini": {"name": "Google Gemini", "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
               "defaults": {"fast": "gemini-2.5-flash-lite", "smart": "gemini-2.5-flash"}},
    "openrouter": {"name": "OpenRouter", "base_url": "https://openrouter.ai/api/v1",
                   "defaults": {"fast": "google/gemini-2.5-flash-lite", "smart": "anthropic/claude-sonnet-5-5"}},
    "custom": {"name": "OpenAI uyumlu (özel adres)", "base_url": "", "defaults": {"fast": "", "smart": ""}},
    "antigravity": {"name": "Google Antigravity (kendi hesabım, anahtarsız)", "base_url": "", "no_key": True,
                    "defaults": {"fast": "", "smart": ""}},
}


def _no_key(prov: str | None) -> bool:
    return bool(PROVIDERS.get(prov or "", {}).get("no_key"))

_lock = threading.Lock()


# --------------------------------------------------------------------------- anahtar saklama (DPAPI)
def _protect(s: str) -> str:
    try:
        import win32crypt
        return "dpapi:" + base64.b64encode(win32crypt.CryptProtectData(s.encode(), "SolidNadiro", None, None, None,
                                                                       0)).decode()
    except Exception:  # noqa: BLE001
        return "b64:" + base64.b64encode(s.encode()).decode()


def _unprotect(s: str) -> str:
    if not s:
        return ""
    try:
        kind, data = s.split(":", 1)
        raw = base64.b64decode(data)
        if kind == "dpapi":
            import win32crypt
            return win32crypt.CryptUnprotectData(raw, None, None, None, 0)[1].decode()
        return raw.decode()
    except Exception:  # noqa: BLE001
        return ""


def settings() -> dict:
    c = config.load().get("cloud") or {}
    return {"mode": c.get("mode", "local"), "provider": c.get("provider", ""), "base_url": c.get("base_url", ""),
            "model_fast": c.get("model_fast", ""), "model_smart": c.get("model_smart", ""),
            "fallback_models": ", ".join(c.get("fallback_models") or []),
            "exhausted": sorted(m for m, t in _EXHAUSTED.items() if t > time.time()),
            "has_key": bool(c.get("api_key_enc")) or _no_key(c.get("provider")), "usage": usage(),
            "no_key": _no_key(c.get("provider"))}


def key_problem(prov: str, key: str) -> str:
    """Yanlış yere yapıştırılmış anahtarı Google'a gitmeden yakalar (boşsa sorun yok)."""
    k = (key or "").strip()
    if not k or _no_key(prov):
        return ""
    if re.fullmatch(r"(projects/)?gen-lang-client-\d+", k):
        return ("Bu bir Google Cloud proje kimliği (ör. gen-lang-client-…), API anahtarı değil. "
                "aistudio.google.com/apikey sayfasında anahtarın yanındaki kopyala düğmesiyle anahtarın kendisini alın "
                "(genelde AIza… ile başlar).")
    if len(k) < 20 or re.search(r"\s", k):
        return "Anahtar eksik ya da bozuk görünüyor; tamamını boşluksuz yapıştırın."
    return ""


def friendly_error(e: Exception) -> str:
    """Sağlayıcıların İngilizce anahtar hatalarını anlaşılır Türkçeye çevirir."""
    t = str(e)
    if re.search(r"valid API key|API key not valid|invalid.?api.?key|incorrect api key|authentication|401|403", t, re.I):
        return "Kayıtlı API anahtarı geçersiz (sağlayıcı reddetti). Anahtarı yeniden kopyalayıp yapıştırın ve Kaydet'e basın."
    return t


def save(body: dict) -> dict:
    cfg = config.load()
    c = cfg.setdefault("cloud", {})
    prov = body.get("provider", c.get("provider", ""))
    if prov and prov not in PROVIDERS:
        raise ValueError("Bilinmeyen sağlayıcı")
    bad = key_problem(prov, body.get("api_key") or "")
    if bad:
        raise ValueError(bad)
    c["provider"] = prov
    if "base_url" in body:
        c["base_url"] = (body.get("base_url") or "").strip()
    for k in ("model_fast", "model_smart"):
        if body.get(k) is not None:
            c[k] = body[k].strip()
    if body.get("fallback_models") is not None:
        fm = body["fallback_models"]
        c["fallback_models"] = [m.strip() for m in (fm if isinstance(fm, list) else re.split(r"[,;\n]", fm)) if m.strip()]
    had_key = bool(c.get("api_key_enc"))
    if body.get("mode") in ("local", "auto", "cloud"):
        c["mode"] = body["mode"]
    if body.get("api_key") and not had_key and c.get("mode", "local") == "local":
        c["mode"] = "auto"  # ilk kez anahtar girildiyse varsayılan: gerektiğinde bulut
    if _no_key(prov) and body.get("provider") and c.get("mode", "local") == "local" and body.get("mode") is None:
        c["mode"] = "auto"
    if body.get("api_key"):
        c["api_key_enc"] = _protect(body["api_key"].strip())
    if body.get("clear_key"):
        c.pop("api_key_enc", None)
    config.save(cfg)
    if body.get("api_key") or body.get("auto_models") or (_no_key(prov) and not (c.get("model_fast") or c.get("model_smart"))):
        try:
            picked = auto_models()
            c.update(picked)
            config.save(cfg)
        except Exception as e:  # noqa: BLE001
            log.warning("bulut model listesi alınamadı: %s", e)
            d = PROVIDERS.get(prov, {}).get("defaults", {})
            c.setdefault("model_fast", d.get("fast", ""))
            c.setdefault("model_smart", d.get("smart", ""))
            if not c.get("model_fast"):
                c["model_fast"] = d.get("fast", "")
            if not c.get("model_smart"):
                c["model_smart"] = d.get("smart", "")
            config.save(cfg)
    return settings()


def _cfg() -> dict:
    return config.load().get("cloud") or {}


def available() -> bool:
    c = _cfg()
    if _no_key(c.get("provider")):
        from . import antigravity
        return c.get("mode", "local") != "local" and bool(antigravity.find())
    return bool(c.get("provider") and c.get("api_key_enc") and c.get("mode", "local") != "local"
                and (c.get("model_smart") or c.get("model_fast")))


def mode() -> str:
    return _cfg().get("mode", "local") if available() else "local"


def _client(**opts):
    from openai import OpenAI
    c = _cfg()
    base = c.get("base_url") or PROVIDERS[c["provider"]]["base_url"]
    return OpenAI(base_url=base, api_key=_unprotect(c.get("api_key_enc", "")), **{"timeout": 300, **opts})


# --------------------------------------------------------------------------- otomatik model seçimi
def _ver(mid: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", mid)[:4]) or (0,)


_NON_CHAT = re.compile(r"embed|tts|audio|realtime|transcri|imagen|image-gen|dall|whisper|moderation|veo|aqa|"
                       r"babbage|davinci|lyria|genie|banana", re.I)


def models_for(prov: str, key: str = "", base_url: str = "") -> list[dict]:
    """Verilen anahtarla (kaydetmeden) sağlayıcının sohbet modelleri: [{id, name}], güçlüden zayıfa.
    Anahtar boşsa ve aynı sağlayıcı kayıtlıysa kayıtlı anahtar kullanılır."""
    c = _cfg()
    prov = prov or c.get("provider") or ""
    if prov not in PROVIDERS:
        raise ValueError("Önce sağlayıcı seçin")
    if _no_key(prov):
        from . import antigravity
        return antigravity.models(refresh=True)
    typed = (key or "").strip()
    key = typed or (_unprotect(c.get("api_key_enc", "")) if c.get("provider") == prov else "")
    if not key:
        raise ValueError("API anahtarı girin")
    bad = key_problem(prov, key)
    if bad:
        raise ValueError(bad if typed else "Kayıtlı anahtar: " + bad)
    base = (base_url or "").strip() or (c.get("base_url") if c.get("provider") == prov else "") or PROVIDERS[prov]["base_url"]
    if not base:
        raise ValueError("Bu sağlayıcı için adres girin")
    out: list[dict] = []
    if prov == "anthropic":
        import httpx
        after = None
        for _ in range(10):
            r = httpx.get("https://api.anthropic.com/v1/models", params={"limit": 100, **({"after_id": after} if after else {})},
                          headers={"x-api-key": key, "anthropic-version": "2023-06-01"}, timeout=30)
            if r.status_code != 200:
                raise RuntimeError(f"Anahtar reddedildi ({r.status_code}): {r.text[:200]}")
            d = r.json()
            out += [{"id": m["id"], "name": m.get("display_name") or m["id"]} for m in d.get("data", [])]
            if not d.get("has_more"):
                break
            after = d.get("last_id")
    else:
        from openai import OpenAI
        cl = OpenAI(base_url=base, api_key=key, timeout=30)
        for m in cl.models.list().data:
            mid = m.id.split("/", 1)[1] if prov == "gemini" and m.id.startswith("models/") else m.id
            name = getattr(m, "display_name", None) or (getattr(m, "model_extra", None) or {}).get("display_name") or mid
            out.append({"id": mid, "name": name})
    out = [m for m in out if not _NON_CHAT.search(m["id"])]
    seen, uniq = set(), []
    def _order(mid: str) -> tuple:  # kararlı ana modeller önce, sürümü yüksek olan önce; önizleme/ajan sonra
        side = bool(re.search(r"preview|agent|research|antigravity|exp|latest|customtools|computer", mid, re.I))
        return (not side, not re.search(r"lite|nano|mini|haiku", mid, re.I), _ver(mid)[:2])
    for m in sorted(out, key=lambda m: _order(m["id"]), reverse=True):
        if m["id"] not in seen:
            seen.add(m["id"])
            uniq.append(m)
    return uniq


def list_models() -> list[str]:
    """Sağlayıcının sohbet modelleri (gömme, ses, görsel üretim vb. hariç), sıralı."""
    prov = _cfg().get("provider")
    if _no_key(prov):
        from . import antigravity
        return [m["id"] for m in antigravity.models()]
    ids = [m.id for m in _client().models.list().data]
    ids = [i.split("/", 1)[1] if prov == "gemini" and i.startswith("models/") else i for i in ids]
    bad = re.compile(r"embed|tts|audio|realtime|transcri|image|dall|whisper|moderation|search|vision-preview|"
                     r"instruct|babbage|davinci|aqa|imagen|veo|learnlm|gemma|live|exp|preview|computer", re.I)
    return sorted(i for i in ids if not bad.search(i))


def auto_models() -> dict:
    """Sağlayıcının model listesinden ucuz (fast) ve güçlü (smart) model seçer."""
    prov = _cfg().get("provider")
    ids = list_models()
    if _no_key(prov):
        from . import antigravity
        return antigravity.pick(ids)

    def best(pats: list[str]) -> str:
        for p in pats:
            hit = [i for i in ids if re.search(p, i, re.I)]
            if hit:
                return max(hit, key=lambda i: (_ver(i), -len(i)))
        return ""
    if prov == "anthropic":
        fast, smart = best([r"haiku"]), best([r"sonnet", r"opus"])
    elif prov == "openai":
        fast = best([r"^gpt-\d[\d.]*-mini$", r"^gpt-\d[\d.]*-mini", r"mini"])
        smart = best([r"^gpt-\d[\d.]*$", r"^gpt-\d[\d.]*o?$", r"^gpt-"])
    elif prov == "gemini":
        fast, smart = best([r"flash-lite"]), best([r"flash$", r"flash(?!-lite)", r"pro"])
    else:
        fast = best([r"flash-lite", r"haiku", r"mini"])
        smart = best([r"sonnet", r"flash", r"gpt-\d"])
    d = PROVIDERS.get(prov, {}).get("defaults", {})
    return {"model_fast": fast or d.get("fast", ""), "model_smart": smart or fast or d.get("smart", "")}


# --------------------------------------------------------------------------- kota dolunca model değiştirme
_EXHAUSTED: dict[str, float] = {}  # model -> tekrar denenebileceği zaman (time.time)


def _rank(mid: str) -> tuple:
    """Güçlüden zayıfa sıralama anahtarı: lite/nano sonda, sonra sürüm numarası."""
    weak = bool(re.search(r"lite|nano|mini|haiku", mid, re.I))
    return (not weak, _ver(mid))


def chat_models() -> list[str]:
    """Sohbete uygun modeller (görsel/ses/müzik vb. hariç)."""
    bad = re.compile(r"banana|lyria|genie|omni|decision|latest|nano", re.I)
    return [m for m in list_models() if not bad.search(m)]


def _errtext(e: Exception) -> str:
    return f"{getattr(e, 'status_code', '')} {e} {getattr(e, 'body', '') or ''} " \
           f"{getattr(getattr(e, 'response', None), 'text', '') or ''}"


def is_quota(e: Exception) -> bool:
    t = _errtext(e)
    return "429" in t or "RESOURCE_EXHAUSTED" in t or "quota" in t.lower() or "rate limit" in t.lower()


def _retry_after(e: Exception) -> float:
    t = _errtext(e)
    if re.search(r"limit: 0\b", t):
        return 7 * 86400.0  # ücretsiz planda bu model hiç yok
    m = re.search(r"retry in (?:(\d+)h)?(?:(\d+)m)?([\d.]+)?s?", t)
    if not m:
        return 3600.0
    h, mi, sec = (float(x) if x else 0.0 for x in m.groups())
    return max(30.0, h * 3600 + mi * 60 + sec)


def chain(tier: str) -> list[str]:
    """Bu iş için denenecek modeller: ayarlı model önce, sonra yedek listesi (güçlü işte güçlüden, hızlıda
    zayıftan başlayarak). Kotası dolmuş modeller süresi geçene kadar atlanır."""
    c = _cfg()
    first = c.get("model_smart" if tier == "smart" else "model_fast") or c.get("model_smart") or c.get("model_fast")
    extra = [m.strip() for m in (c.get("fallback_models") or []) if str(m).strip()]
    if tier != "smart":
        extra = sorted(extra, key=_rank)  # hızlı işte önce hafif modeller
    out = []
    other = c.get("model_fast" if tier == "smart" else "model_smart")  # ayarlı öteki model son yedek
    for m in [first, *extra, other]:
        if m and m not in out:
            out.append(m)
    now = time.time()
    return [m for m in out if _EXHAUSTED.get(m, 0) <= now]


def probe_models(limit: int = 12) -> dict:
    """Anahtarın gerçekten kullanabildiği modelleri birer küçük istekle dener (her biri kotadan 1 istek).
    Çalışanları güçlüden zayıfa yedek listesine yazar."""
    if _no_key(_cfg().get("provider")):
        from . import antigravity
        ids = [m["id"] for m in antigravity.models(refresh=True)]
        cfg = config.load()
        cfg.setdefault("cloud", {})["fallback_models"] = ids
        config.save(cfg)
        return {"results": {m: "ok" for m in ids}, "fallback_models": ids}
    ids = sorted(chat_models(), key=_rank, reverse=True)[:limit]
    res = {}
    for m in ids:
        try:
            _client().chat.completions.create(model=m, messages=[{"role": "user", "content": "ok"}], max_tokens=600)
            res[m] = "ok"
        except Exception as e:  # noqa: BLE001
            if not is_quota(e):
                res[m] = "erişim yok"
            elif re.search(r"limit: 0\b", _errtext(e)):
                res[m] = "ücretsiz planda yok"
            else:
                res[m] = "bugünkü kota dolu"
            if is_quota(e):
                _EXHAUSTED[m] = time.time() + _retry_after(e)
    usable = [m for m in ids if res[m] in ("ok", "bugünkü kota dolu")]
    cfg = config.load()
    cfg.setdefault("cloud", {})["fallback_models"] = usable
    config.save(cfg)
    return {"results": res, "fallback_models": usable}


# --------------------------------------------------------------------------- çağrı + maliyet takibi
def _clean(messages: list[dict]) -> list[dict]:
    """Bulut API'lerinin (özellikle Gemini) 400 ile reddettiği mesajları ayıklar: boş asistan mesajı,
    yanıtı olmayan araç çağrısı, çağrısı olmayan araç yanıtı."""
    answered = {m.get("tool_call_id") for m in messages if m.get("role") == "tool"}
    out, called = [], set()
    for m in messages:
        r = m.get("role")
        if r == "assistant":
            tc = [c for c in (m.get("tool_calls") or []) if c.get("id") in answered]
            content = m.get("content") or ""
            if not tc and not str(content).strip():
                continue
            m = {**m, "tool_calls": tc} if tc else {k: v for k, v in m.items() if k != "tool_calls"}
            called |= {c["id"] for c in tc}
        elif r == "tool":
            if m.get("tool_call_id") not in called:
                continue
        elif r == "user" and not str(m.get("content") or "").strip() and not isinstance(m.get("content"), list):
            continue
        out.append(m)
    return out


class QuotaExhausted(RuntimeError):
    """Listedeki bütün bulut modellerinin kotası dolu (429)."""


_BUSY: dict[str, float] = {}  # yoğun model -> şu ana kadar sona alınır (her istekte yeniden beklenmesin)
SLOW_S = 120  # sn: yedek model varken bir modelin yanıtı en çok bu kadar beklenir
OVERLOAD_WAITS = (20, 60)  # sn: bütün modeller yoğunsa yeniden denemeden önce beklenir


def is_overloaded(e: Exception) -> bool:
    """Sağlayıcının geçici yoğunluğu ya da yanıtsız kalması (Gemini 503 "high demand"): istek geçerli, yeniden denenebilir."""
    return getattr(e, "status_code", None) in (500, 502, 503, 504, 529) or type(e).__name__ == "APITimeoutError"


def chat(tier: str, messages: list[dict], tools: list[dict] | None = None, **kw) -> Any:
    """Kota dolarsa (429) ya da model yoğunsa (503) sıradaki modele geçer; hepsi doluysa QuotaExhausted (çağıran yerel
    modele düşebilir). Yoğunluk geçicidir: kısa beklemeyle yeniden denenir, uzun tasarım tek 503 yüzünden bitmez."""
    models = sorted(chain(tier), key=lambda m: _BUSY.get(m, 0) > time.time())
    last: Exception | None = None
    for wait in (*OVERLOAD_WAITS, None):
        busy: Exception | None = None
        for i, model in enumerate(models):
            if _EXHAUSTED.get(model, 0) > time.time() and last is not None:
                continue
            try:
                return _chat_one(model, messages, tools, {**kw, "_timeout": SLOW_S if i < len(models) - 1 else 300})
            except Exception as e:  # noqa: BLE001
                if is_overloaded(e):
                    log.warning("bulut modeli yoğun: %s; sıradaki model denenecek", model)
                    busy = e
                    _BUSY[model] = time.time() + 300
                    continue
                if not is_quota(e):
                    raise
                _EXHAUSTED[model] = time.time() + _retry_after(e)
                log.warning("bulut kotası doldu: %s; sıradaki modele geçiliyor", model)
                last = e
        if busy is None:
            break
        if wait is None:
            raise busy
        time.sleep(wait)
    raise QuotaExhausted(f"Bulut modellerinin kotası doldu (429): {', '.join(models) or '-'}") from last


def _chat_one(model: str, messages: list[dict], tools: list[dict] | None, kw: dict) -> Any:
    c = _cfg()
    limit = kw.pop("_timeout", 300)
    if _no_key(c.get("provider")):
        from . import antigravity
        try:
            resp = antigravity.chat(model, messages, tools, max_tokens=kw.get("max_tokens", 4096))
        except antigravity.Unsupported as e:
            raise QuotaExhausted(str(e)) from e  # çağıran yerel modele düşer
        u = resp.usage
        _add_usage(model or "antigravity", u.prompt_tokens, u.completion_tokens)
        return resp
    params: dict[str, Any] = {"model": model, "messages": _clean(messages), "temperature": kw.pop("temperature", 0.2)}
    mt = kw.pop("max_tokens", 4096)
    if c.get("provider") == "openai":
        params["max_completion_tokens"] = mt
        params.pop("temperature", None)  # yeni OpenAI akıl yürütme modelleri yalnızca varsayılan sıcaklığı kabul eder
    elif c.get("provider") == "gemini":
        params["max_tokens"] = mt + 8192  # Gemini'de düşünme (thinking) belirteçleri de bu sınırdan yer: cevap yarıda kesilmesin
    else:
        params["max_tokens"] = mt
    eff = kw.pop("reasoning_effort", None)
    if eff and c.get("provider") in ("openai", "gemini") and eff != "none":
        params["reasoning_effort"] = eff
    if tools:
        params["tools"] = tools
        params["tool_choice"] = "auto"
    t = time.time()
    try:
        # istemcinin kendi gizli yeniden denemeleri kapalı: yoğun modelde dakikalar geçiyordu, sıradaki modele chat() geçer
        resp = _client(timeout=limit, max_retries=0).chat.completions.create(**params)
    except Exception as e:  # noqa: BLE001
        body = getattr(e, "body", None) or getattr(getattr(e, "response", None), "text", "")
        log.warning("bulut hatası %s: %s", model, str(body)[:800])
        if getattr(e, "status_code", None) == 400 and body:
            raise RuntimeError(f"Bulut modeli isteği reddetti ({model}): {str(body)[:300]}") from e
        raise
    u = getattr(resp, "usage", None)
    _add_usage(model, getattr(u, "prompt_tokens", 0) or 0, getattr(u, "completion_tokens", 0) or 0)
    log.info("bulut %s %.1f sn", model, time.time() - t)
    return resp


def _usage_file():
    return paths.OUTPUT_DIR() / "chat" / "usage.json"


def usage() -> dict:
    try:
        return json.loads(_usage_file().read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {"calls": 0, "input_tokens": 0, "output_tokens": 0, "by_model": {}}


def _add_usage(model: str, inp: int, out: int) -> None:
    with _lock:
        u = usage()
        u["calls"] += 1
        u["input_tokens"] += inp
        u["output_tokens"] += out
        m = u["by_model"].setdefault(model, {"calls": 0, "input_tokens": 0, "output_tokens": 0})
        m["calls"] += 1
        m["input_tokens"] += inp
        m["output_tokens"] += out
        f = _usage_file()
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(u, ensure_ascii=False, indent=1), encoding="utf-8")


def test() -> dict:
    if _no_key(_cfg().get("provider")):
        from . import antigravity
        return antigravity.test()
    t = time.time()
    r = chat("fast", [{"role": "user", "content": "Sadece 'tamam' yaz."}], max_tokens=20)
    return {"ok": True, "model": r.model, "reply": (r.choices[0].message.content or "").strip()[:50],
            "seconds": round(time.time() - t, 1)}

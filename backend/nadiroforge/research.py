"""İnternetten hazır parça araştırması (yerel modda da bulut modunda da).

Akış: model tasarımda gereken hazır parçaları (motor, rulman, cıvata, profil, sensör...) ve arama sorgularını
çıkarır -> anahtarsız web araması (DuckDuckGo HTML) -> ilk sayfalardan ölçü içeren metin -> model bunları kaynaklı
katalog notuna çevirir. Sayfada doğrudan STEP bağlantısı varsa (yalnız .step/.stp, boyut sınırlı, ISO-10303-21
başlığı denetlenir) proje klasörüne indirilir ve model kodu `nf.hazir_parca("ad.step")` ile kullanabilir.
Gönderilen tek şey parça arama sorgusudur; kullanıcının dosyaları ya da kişisel bilgisi gönderilmez.
"""
from __future__ import annotations

import html
import json
import logging
import re
import time
from pathlib import Path
from typing import Callable
from urllib.parse import parse_qs, unquote, urljoin, urlparse

from . import config

log = logging.getLogger("nadiroforge.research")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) SolidNadiro/3.0"
MAX_PAGE = 600_000
MAX_STEP = 30 * 1024 * 1024
LLM = Callable[[list[dict], int], str]

PLAN = """Aşağıdaki ürün için dışarıdan HAZIR alınacak parçaları (motor, sürücü, rulman, kayış/kasnak, sensör, cıvata
dışındaki özel bağlantı elemanı, alüminyum profil, lineer ray, mil, yay...) belirle. Standart cıvata/somun/pul yazma.
Her biri için kataloğunda ölçülerini bulmaya yarayacak kısa bir İngilizce web arama sorgusu yaz (üretici + model kodu +
"dimensions datasheet"). En fazla {n} parça. Yalnız JSON döndür:
{{"parcalar": [{{"ad": "NEMA 17 step motor 17HS19-2004S1", "sorgu": "17HS19-2004S1 datasheet dimensions", "step_sorgu": "17HS19-2004S1 step file"}}]}}

Ürün: {prompt}"""

SUMMARY = """Aşağıda internetten bulunan sayfa parçaları var. Her hazır parça için tasarımda kullanılacak ÖLÇÜLERİ
(mm), bağlantı deliklerini, mil çapını, ağırlık/tork gibi değerleri çıkar. Yalnız metinde gerçekten geçen sayıları yaz;
metinde yoksa "doğrulanamadı (taslak)" yaz ve standart/yaygın değeri tahmin olduğunu belirterek ver. Her satırın sonuna
kaynağın adresini koy. Kısa, madde madde Türkçe yaz.

{blocks}"""


def enabled() -> bool:
    return bool(config.get("research.enabled", True))


def _client():
    import httpx
    return httpx.Client(headers={"User-Agent": UA, "Accept-Language": "en,tr;q=0.8"}, timeout=12, follow_redirects=True)


def search(q: str, n: int = 5) -> list[dict]:
    """Anahtarsız web araması: [{title, url, snippet}]."""
    try:
        with _client() as c:
            r = c.post("https://html.duckduckgo.com/html/", data={"q": q})
        page = r.text
    except Exception as e:  # noqa: BLE001
        log.warning("arama başarısız (%s): %s", q, e)
        return []
    out = []
    for m in re.finditer(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>(.*?)(?=<a[^>]+class="result__a"|$)',
                         page, re.S):
        href, title, rest = m.group(1), m.group(2), m.group(3)
        if "uddg=" in href:
            href = unquote(parse_qs(urlparse(html.unescape(href)).query).get("uddg", [href])[0])
        if not href.startswith("http") or "duckduckgo.com" in href:
            continue
        sn = re.search(r'class="result__snippet"[^>]*>(.*?)</a>', rest, re.S)
        out.append({"title": _strip(title), "url": href, "snippet": _strip(sn.group(1)) if sn else ""})
        if len(out) >= n:
            break
    return out


def _strip(s: str) -> str:
    s = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", s or "", flags=re.S | re.I)
    s = re.sub(r"<br\s*/?>|</p>|</li>|</tr>|</h\d>", "\n", s, flags=re.I)
    s = re.sub(r"</t[dh]>", " | ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    return re.sub(r"[ \t\r\f\v]+", " ", re.sub(r"\n\s*\n+", "\n", s)).strip()


def fetch(url: str) -> tuple[str, list[str]]:
    """Sayfa metni (ölçü içeren satırlar öne) ve sayfadaki STEP bağlantıları."""
    try:
        with _client() as c:
            with c.stream("GET", url) as r:
                if r.status_code != 200 or "html" not in r.headers.get("content-type", "html"):
                    return "", []
                buf = b""
                for chunk in r.iter_bytes():
                    buf += chunk
                    if len(buf) > MAX_PAGE:
                        break
        raw = buf.decode("utf-8", "ignore")
    except Exception as e:  # noqa: BLE001
        log.info("sayfa alınamadı %s: %s", url, e)
        return "", []
    steps = []
    for h in re.findall(r'href="([^"]+\.(?:step|stp))(?:\?[^"]*)?"', raw, re.I):
        steps.append(urljoin(url, html.unescape(h)))
    text = _strip(raw)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    num = re.compile(r"\d+(?:[.,]\d+)?\s*(?:mm|cm|kg|g\b|N·?m|Nm|N\b|V\b|A\b|rpm|°|Ø|x\s*\d)", re.I)
    good = [ln for ln in lines if num.search(ln) and len(ln) < 400]
    return "\n".join(good)[:2500], steps[:5]


def download_step(url: str, dest_dir: Path, name_hint: str) -> str | None:
    """Yalnız .step/.stp; ISO-10303-21 başlığı ve boyut sınırı denetlenir."""
    if not re.search(r"\.(step|stp)(\?|$)", url, re.I):
        return None
    dest_dir.mkdir(parents=True, exist_ok=True)
    fn = re.sub(r"[^A-Za-z0-9_\-]+", "_", name_hint)[:50].strip("_") or "parca"
    target = dest_dir / f"{fn}.step"
    try:
        with _client() as c, c.stream("GET", url) as r:
            if r.status_code != 200:
                return None
            size = 0
            with open(target, "wb") as f:
                first = True
                for chunk in r.iter_bytes():
                    if first:
                        if b"ISO-10303-21" not in chunk[:200]:
                            raise ValueError("STEP değil")
                        first = False
                    size += len(chunk)
                    if size > MAX_STEP:
                        raise ValueError("çok büyük")
                    f.write(chunk)
        return target.name
    except Exception as e:  # noqa: BLE001
        log.info("STEP indirilemedi %s: %s", url, e)
        if target.exists():
            target.unlink()
        return None


def _json(text: str) -> dict:
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


def research(prompt: str, llm: LLM, log_fn: Callable[[str], None], cots_dir: Path | None = None,
             max_items: int = 6) -> dict:
    """{'notes': katalog notu metni, 'sources': [...], 'steps': [indirilen STEP adları]}"""
    t0 = time.time()
    plan = _json(llm([{"role": "user", "content": PLAN.format(prompt=prompt, n=max_items)}], 1500))
    items = [x for x in (plan.get("parcalar") or []) if isinstance(x, dict) and x.get("sorgu")][:max_items]
    if not items:
        return {"notes": "", "sources": [], "steps": []}
    blocks, sources, steps = [], [], []
    for it in items:
        log_fn(f"🌐 Araştırılıyor: {it.get('ad')}")
        res = search(str(it["sorgu"]), 5)
        texts = []
        for r in res[:3]:
            txt, links = fetch(r["url"])
            if txt:
                texts.append(f"[{r['url']}]\n{txt[:1800]}")
                sources.append(r["url"])
            for lk in links if cots_dir is not None and len(steps) < 8 else []:
                got = download_step(lk, cots_dir, str(it.get("ad") or "parca"))
                if got:
                    steps.append(got)
                    log_fn(f"⬇ Hazır STEP indirildi: {got}")
                    break
            if len(texts) >= 2 or time.time() - t0 > 240:
                break
        if not texts:
            texts = [f"[{r['url']}] {r['title']}: {r['snippet']}" for r in res[:3]]
        blocks.append(f"### {it.get('ad')}\n" + "\n\n".join(texts))
        if time.time() - t0 > 300:
            log_fn("Araştırma süresi doldu; bulunanlarla devam ediliyor")
            break
    notes = llm([{"role": "user", "content": SUMMARY.format(blocks="\n\n".join(blocks)[:24000])}], 3000)
    notes = re.sub(r"<think>.*?</think>", "", notes or "", flags=re.S).strip()
    return {"notes": notes, "sources": sorted(set(sources)), "steps": steps}

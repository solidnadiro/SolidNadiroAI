"""Tasarım bilgi kartları (DFM, tolerans, bağlantı...) ve "ölçmeden onay yok" doğrulama tablosu.

Kartlar: knowledge/ (TurkisiEngineering/turkisi-cad-agent, Apache-2.0). Her kartta Özet, Temel kurallar,
Sayılar (birim + kaynaklı), Kontrol listesi bölümleri var. Kart seçimi anahtar kelimeyle (gömme yok, Türkçe).
Doğrulama: istenen satırlar (nominal + tolerans) SolidWorks'te ölçülen değerle karşılaştırılır; ölçülemeyen
satır uydurulmaz, ÖLÇÜLEMEDİ yazılır.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from . import paths

_TR = str.maketrans("çğıöşüâîûÇĞİÖŞÜ", "cgiosuaiuCGIOSU")

# yöntem -> aday kartlar (turkisi dfm-review skill tablosu)
PROCESS_CARDS = {
    "enjeksiyon": ["injection-moulding-dfm", "draft-and-parting-lines", "ribs-bosses-wall-thickness",
                   "undercuts-and-side-actions"],
    "cnc_freze": ["cnc-milling-dfm", "hole-design"],
    "cnc_torna": ["cnc-turning-dfm", "hole-design"],
    "sac": ["sheet-metal-design", "sheet-metal-dfm"],
    "fdm": ["fdm-dfm", "printed-tolerances-and-clearances"],
    "sla": ["sla-dfm", "printed-tolerances-and-clearances"],
    "sls": ["sls-mjf-dfm", "printed-tolerances-and-clearances"],
    "dokum": ["die-casting-dfm", "draft-and-parting-lines"],
    "kaynak": ["welding"],
}
_PROC_RE = [("enjeksiyon", r"enjeksiyon|injection|kalip|plastik"), ("cnc_torna", r"torna|turning|lathe"),
            ("cnc_freze", r"cnc|freze|milling|talasli|isleme"), ("sac", r"\bsac\b|sheet|bukum|lazer"),
            ("fdm", r"fdm|3b baski|3d baski|3d print|yazici"), ("sla", r"\bsla\b|recine|resin"),
            ("sls", r"\bsls\b|mjf"), ("dokum", r"dokum|casting"), ("kaynak", r"kaynak|weld")]


def _norm(s: str) -> str:
    return (s or "").translate(_TR).lower()


def knowledge_dir() -> Path:
    for p in (paths.resource("knowledge"), paths.data("knowledge")):
        if p.is_dir():
            return p
    return paths.data("knowledge")


@lru_cache(maxsize=1)
def cards() -> dict[str, dict]:
    out = {}
    for f in knowledge_dir().rglob("*.md"):
        if f.parent.name == "00-meta" or f.name in ("README.md", "INDEX.md"):
            continue
        txt = f.read_text(encoding="utf-8", errors="replace")
        fm = {}
        m = re.match(r"---\n(.*?)\n---\n", txt.replace("\r\n", "\n"), re.S)
        if m:
            for line in m.group(1).splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    fm[k.strip()] = v.strip()
        cid = fm.get("id") or f.stem
        if fm.get("status") == "stub":
            continue
        out[cid] = {"id": cid, "title": fm.get("title", cid), "when": fm.get("when_to_use", ""),
                    "keywords": fm.get("keywords", ""), "summary": fm.get("summary", ""), "text": txt}
    return out


def _section(txt: str, name: str) -> str:
    m = re.search(rf"^## {re.escape(name)}\s*\n(.*?)(?=^## |\Z)", txt, re.M | re.S)
    return m.group(1).strip() if m else ""


def guess_process(text: str) -> str | None:
    t = _norm(text)
    for key, pat in _PROC_RE:
        if re.search(pat, t):
            return key
    return None


def search(query: str, process: str | None = None, k: int = 2) -> list[dict]:
    cs = cards()
    proc = process if process in PROCESS_CARDS else guess_process(process or query)
    ids = [i for i in PROCESS_CARDS.get(proc or "", []) if i in cs]
    # Türkçe ekler için kök: ilk 6 harf ("toleransi" -> "tolera", "rulmanin" -> "rulman")
    words = [w[:6] for w in re.findall(r"[a-z0-9&]{3,}", _norm(query))]
    if words:
        scored = []
        for c in cs.values():
            hay = _norm(" ".join((c["id"], c["title"], c["keywords"], c["when"], c["summary"])))
            s = sum(3 if w in _norm(c["keywords"] + c["id"]) else 1 for w in words if w in hay)
            if s:
                scored.append((s, c["id"]))
        for _, cid in sorted(scored, reverse=True):
            if cid not in ids:
                ids.append(cid)
    return [cs[i] for i in ids[:max(1, k)]]


def card_brief(c: dict, max_chars: int = 3500) -> str:
    parts = [f"# {c['title']}"]
    for sec in ("Özet", "Temel kurallar", "Sayılar", "Kontrol listesi"):
        body = _section(c["text"], sec)
        if body:
            parts.append(f"## {sec}\n{body}")
    s = "\n\n".join(parts)
    return s if len(s) <= max_chars else s[:max_chars] + "\n…"


# ------------------------------------------------------------------ doğrulama tablosu
def parse_tol(s) -> tuple[float, float, bool] | None:
    t = str(s if s is not None else "").strip().replace(" ", "").replace(",", ".").lower()
    if t in ("", "-", "belirtilmedi", "yok", "none"):
        return None
    pct = t.endswith("%")
    t = t.rstrip("%")
    m = re.fullmatch(r"(?:±|\+-|\+/-)?(\d+(?:\.\d+)?)", t)
    if m:
        v = float(m.group(1))
        return (-v, v, pct)
    m = re.fullmatch(r"\+?(-?\d+(?:\.\d+)?)/(-?\d+(?:\.\d+)?)", t)
    if m:
        a, b = float(m.group(1)), float(m.group(2))
        return (min(a, b), max(a, b), pct)
    raise ValueError(f"tolerans okunamadı: {s!r}")


def judge(nominal: float, tol, measured: float) -> tuple[float, str]:
    delta = measured - nominal
    if tol is None:
        return delta, "AÇIK"
    lo, hi, pct = tol
    if pct:
        lo, hi = lo * abs(nominal) / 100, hi * abs(nominal) / 100
    return delta, "GEÇTİ" if lo - 1e-9 <= delta <= hi + 1e-9 else "KALDI"


def table(rows: list[dict]) -> tuple[list[dict], dict]:
    """rows: {id, what, nominal, tolerance, measured (None=ölçülemedi), how}."""
    out, counts = [], {"GEÇTİ": 0, "KALDI": 0, "ÖLÇÜLEMEDİ": 0, "AÇIK": 0}
    for r in rows:
        meas = r.get("measured")
        row = {"id": r.get("id"), "what": r.get("what"), "nominal": r.get("nominal"),
               "tolerance": r.get("tolerance") or "belirtilmedi", "how": r.get("how", "")}
        if meas is None:
            row.update(measured=None, result="ÖLÇÜLEMEDİ")
        else:
            delta, res = judge(float(r["nominal"]), parse_tol(r.get("tolerance")), float(meas))
            row.update(measured=round(float(meas), 3), delta=round(delta, 3), result=res)
        counts[row["result"]] += 1
        out.append(row)
    return out, counts

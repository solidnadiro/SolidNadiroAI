"""Alt montaj alt montaj serbest tasarım (uzun bağlam gerektiren büyük ürünler için).

Serbest tasarımla aynı özgürlük, ama bütün ürünü tek seferde yazmak yerine:
  1. Plan: model ürünü 3-8 alt montaja böler, ortak ölçüleri (P) ve alt montajların birbirine nerede
     buluştuğunu yazar. Bu yapı project_tree.json'a yazılır (alt montajlar ağaçta düğüm olur).
  2. Her alt montaj sırayla, kendi temiz çağrısıyla serbestçe tasarlanır: model yalnız planı, P'yi ve şimdiye
     kadar kurulmuş parçaların dünya kutularını görür (önceki kodu görmez; bağlam kısa kalır).
     Yazdığı fonksiyon montaja eklenir, BÜTÜN program çalıştırılır ve denetlenir; bu alt montajın parçalarına
     ait çakışma/havada kalma sorunları varsa yalnız bu fonksiyon düzeltilir.
  3. Hepsi bitince son denetim; kalan sorunlu alt montajlara birer düzeltme turu daha.
Yarıda kalırsa biten alt montajlar dosyada durur, kaldığı yerden sürer.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Callable

from . import free_design as FD
from . import tree as T

LLM = Callable[[list[dict], int], str]

PLAN = """Sen deneyimli bir makine tasarım mühendisisin. Bu ürünü alt montaj alt montaj tasarlayacağız.
Şimdi yalnız planı yap: kod yazma, yalnız JSON döndür.

# Ürün
{prompt}
{research}
JSON:
{{"name": "ürün adı", "size_mm": [x, y, z],
 "P": {{"ad": sayı, ...}},
 "subs": [{{"id": "A1", "name": "...", "gorev": "ne işe yarar, içinde neler var",
           "arayuz": "diğer alt montajlarla nerede ve nasıl buluşur (P ölçüleriyle, dünya koordinatında)"}}]}}
P: birden çok alt montajın paylaştığı ana ölçüler (mm). Koordinat: mm, Z yukarı, zemin Z=0, ürün X/Y'de ortalı.
Alt montajları kurulum sırasıyla yaz (önce taşıyan gövde/şase, sonra ona bağlananlar). Gerektiği kadar alt montaj
(genelde 3-8); her biri tek seferde rahat tasarlanacak büyüklükte olsun."""

SUB = """Sen deneyimli bir makine tasarım mühendisisin. "{product}" ürününü alt montaj alt montaj kuruyoruz.

# Ürün isteği
{prompt}
{research}
# Plan
Ortak ölçüler: P = {P}
{plan}

# Şimdiki adım: {sid} "{name}"
{gorev}
Buluşma: {arayuz}

# Şu ana kadar kurulmuş parçalar (dünya kutusu [x0, y0, z0, x1, y1, z1] mm)
{built}

{api}
Bu alt montajı kendi mühendislik aklınla, gerçek bir ürün gibi serbestçe tasarla. Kurulmuş parçalara gerçekten
oturmalı (yüzey yüzeye ya da cıvatayla), havada kalmamalı, hacimce iç içe girmemeli (bilerek iç içe olanları
montaj.izin ile bildir). mm, Z yukarı, zemin Z=0.

Yalnız şu fonksiyonu tek bir ```python``` bloğunda yaz (import ve montaj oluşturma yazma, onlar hazır):
def {fn}(montaj, P):
    ...  # parçaları montaj.ekle(ad, sekil, renk=..., malzeme=..., yer=(x, y, z), don=(rx, ry, rz)) ile ekle
Parça adları "{sid}_" ile başlasın (ASCII, ör. {sid}_P01_kolon). Kopyalar için montaj.kopya(ad, yer, don)."""

FIX = """Bu alt montaj fonksiyonu bütün programla birlikte çalıştırıldı, denetim şu sorunları buldu:
{issues}

# Şu ana kadar kurulmuş öteki parçalar (dünya kutusu)
{built}

# Fonksiyon
```python
{code}
```
{api}
P'nin anahtarları: {P}
Tasarımın amacını koruyarak düzelt: çakışanı ayır ya da montaj.izin ile bildir, havada kalanı komşusuna oturt.
Yalnız düzeltilmiş fonksiyonu ({fn}) tek bir ```python``` bloğu olarak döndür."""

HEADER = """import math
import cadquery as cq
import nf_cad as nf

P = {P}
montaj = nf.Montaj({name})
"""


def fn_name(sid: str) -> str:
    return "alt_" + re.sub(r"\W+", "_", str(sid)).strip("_")


def plan_from(text: str) -> dict:
    t = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    m = re.search(r"\{.*\}", t, re.S)
    if not m:
        return {}
    for cand in (m.group(0), re.sub(r",\s*([}\]])", r"\1", m.group(0))):
        try:
            d = json.loads(cand)
            break
        except ValueError:
            d = None
    if not isinstance(d, dict) or not isinstance(d.get("subs"), list) or not d["subs"]:
        return {}
    subs, seen = [], set()
    for i, s in enumerate(d["subs"], 1):
        sid = re.sub(r"[^A-Za-z0-9]", "", str(s.get("id") or "")) or f"A{i}"
        if sid in seen or not sid[0].isalpha():
            sid = f"A{i}"
        seen.add(sid)
        subs.append({"id": sid, "name": str(s.get("name") or sid), "gorev": str(s.get("gorev") or ""),
                     "arayuz": str(s.get("arayuz") or "")})
    P = {str(k): v for k, v in (d.get("P") or {}).items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    return {"name": str(d.get("name") or ""), "size_mm": d.get("size_mm"), "P": P, "subs": subs}


def func_from(text: str, fn: str) -> str:
    """Model cevabından `def fn(montaj, P):` fonksiyonunu alır (ad farklıysa düzeltir)."""
    code = FD.code_from(text)
    code = "\n".join(ln for ln in code.splitlines()
                     if not re.match(r"\s*(import cadquery|import nf_cad|import math\s*$|montaj\s*=\s*nf\.Montaj)", ln))
    m = re.search(r"^def\s+(\w+)\s*\(", code, re.M)
    if not m:  # gövde olarak gelmiş: fonksiyona sar
        body = "\n".join("    " + ln for ln in code.splitlines()) or "    pass"
        return f"def {fn}(montaj, P):\n{body}\n"
    if m.group(1) != fn:
        code = code[:m.start(1)] + fn + code[m.end(1):]
    return code.strip() + "\n"


def program(plan: dict, codes: dict[str, str]) -> str:
    parts = [HEADER.format(P=json.dumps(plan.get("P") or {}, ensure_ascii=False, indent=1),
                           name=json.dumps(plan.get("name") or "Montaj", ensure_ascii=False))]
    calls = []
    for s in plan["subs"]:
        c = codes.get(s["id"])
        if c:
            parts.append(f"# ---------------- {s['id']} {s['name']}\n{c}")
            calls.append(f"{fn_name(s['id'])}(montaj, P)")
    return "\n\n".join(parts + ["\n".join(calls)]) + "\n"


def built_text(res: dict, exclude: str = "", limit: int = 120) -> str:
    rows = []
    for p in res.get("parts") or []:
        if exclude and p["ad"].startswith(exclude + "_"):
            continue
        for k, b in enumerate(p.get("dunya_kutulari") or []):
            rows.append(f"- {p['ad']}#{k + 1}: {b}")
    if not rows:
        return "(henüz yok: bu ilk alt montaj)"
    if len(rows) > limit:
        rows = rows[:limit] + [f"... ({len(rows) - limit} kopya daha)"]
    return "\n".join(rows)


def own_issues(res: dict, sid: str) -> list[str]:
    """Sonuçtaki sorunlardan bu alt montajın parçalarını ilgilendirenler."""
    if not res.get("ok"):
        return [FD.issues_text(res)]
    pre = sid + "_"
    return [x for x in res.get("critical") or [] if re.search(rf"(^|\s|↔\s){re.escape(pre)}", x) or x.startswith(pre)]


def write_tree(proj: Path, meta: dict, res: dict, plan: dict) -> dict:
    """Serbest ağacı yazar, sonra parçaları adlarının önekine göre alt montaj düğümlerinin altına alır."""
    tree = FD.write_tree(proj, meta, res)
    subs = plan.get("subs") or []
    nodes = [tree["nodes"][0]]
    for s in subs:
        nodes.append({"id": s["id"], "parent_id": "ROOT", "name": s["name"], "type": "sub_assembly",
                      "description": s.get("gorev", ""), "instances": [T.IDENT], "status": "done"})
    ids = {s["id"] for s in subs}
    for n in tree["nodes"][1:]:
        sid = next((s["id"] for s in subs if str(n.get("name", "")).startswith(s["id"] + "_")), None)
        if sid in ids:
            n["parent_id"] = sid
            n["id"] = n["id"] if n["id"].startswith(sid) else f"{sid}_{n['id']}"
        nodes.append(n)
    tree["nodes"] = nodes
    T.save(tree, proj / "project_tree.json")
    return tree


def design(proj: Path, prompt: str, llm: LLM, python: Path, worker: Path, log: Callable[[str], None],
           name: str = "", rounds: int = 3, research_llm: LLM | None = None, use_research: bool = True,
           engine: str = "cadquery", should_stop: Callable[[], bool] | None = None) -> dict:
    proj.mkdir(parents=True, exist_ok=True)
    tp = proj / "project_tree.json"
    old = T.load(tp) if tp.exists() else {}
    om = old.get("project_meta") or {}
    meta = {**om, "name": name or om.get("name") or prompt[:40], "slug": proj.name, "prompt": prompt,
            "mode": "modular", "engine": engine, "status": "planning", "created": om.get("created") or T.now()}
    if not old:
        FD.write_tree(proj, meta, {"parts": []})
    else:
        T.save({**old, "project_meta": meta}, tp)
    cots, rtxt = FD.research_text(proj, prompt, meta, llm, research_llm, use_research, log)
    cots_arg = cots if cots.exists() else None

    # ---- 1) plan (bir kez)
    plan_path = proj / "plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8")) if plan_path.exists() else {}
    if not plan:
        log("🧭 Ürün alt montajlara bölünüyor")
        for attempt in range(2):
            plan = plan_from(llm([{"role": "user", "content": PLAN.format(prompt=prompt, research=rtxt) + (
                "\nÖNEMLİ: yalnız geçerli JSON döndür." if attempt else "")}], 6000))
            if plan:
                break
        if not plan:
            raise RuntimeError("Model alt montaj planı üretemedi (geçerli JSON gelmedi)")
        plan["name"] = name or plan.get("name") or meta["name"]
        plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    meta.update({"modular_plan": plan, "status": "building"})
    write_tree(proj, meta, {"parts": []}, plan) if not old else T.save({**T.load(tp), "project_meta": meta}, tp)
    log("Plan: " + " · ".join(f"{s['id']} {s['name']}" for s in plan["subs"]))
    plan_txt = "\n".join(f"- {s['id']} {s['name']}: {s['gorev']} | buluşma: {s['arayuz']}" for s in plan["subs"])

    codes: dict[str, str] = {}
    for s in plan["subs"]:
        f = proj / "alt_montajlar" / f"{s['id']}.py"
        if f.exists():
            codes[s["id"]] = f.read_text(encoding="utf-8")
    code_path = proj / "model.py"
    out_dir = proj / "cikti"

    def run(cs: dict) -> dict:
        code_path.write_text(program(plan, cs), encoding="utf-8")
        return FD.run_code(python, worker, code_path, out_dir, cots_arg)

    res = run(codes) if codes else {"ok": True, "parts": []}
    api = FD.API.split("montaj = nf.Montaj")[0]  # yardımcı listesi; montaj nesnesi hazır
    api += "montaj.ekle(ad, sekil, renk=\"govde\", malzeme=\"\", yer=(x, y, z), don=(rx, ry, rz), kategori=\"\", not_=\"\")\n"
    api += "montaj.kopya(ad, yer, don)   montaj.izin(a, b)   montaj.bagla(a, b)\n"
    api += "izin/bagla yalnız iki parça adı alır; mate değildir, parçayı taşımaz. Konumu yalnız yer/don belirler.\n"
    uparts = FD.user_parts_text(proj)

    # ---- 2) alt montajlar sırayla
    for i, s in enumerate(plan["subs"], 1):
        if s["id"] in codes:
            continue
        if should_stop and should_stop():
            log("Duraklatıldı")
            break
        fn = fn_name(s["id"])
        log(f"🧠 Alt montaj {i}/{len(plan['subs'])}: {s['name']} tasarlanıyor")
        code = func_from(FD.ask_code(llm, SUB.format(
            product=plan["name"], prompt=prompt, research=uparts + rtxt[len(uparts):][:3000], P=json.dumps(plan["P"], ensure_ascii=False),
            plan=plan_txt, sid=s["id"], name=s["name"], gorev=s["gorev"], arayuz=s["arayuz"],
            built=built_text(res), api=api, fn=fn), 12000), fn)
        best, prev_err = None, ""
        for rnd in range(rounds + 1):
            r = run({**codes, s["id"]: code})
            iss = own_issues(r, s["id"])
            score = 10_000 if not r.get("ok") else len(iss)
            if best is None or score < best[0]:
                best = (score, code, r)
            if r.get("ok"):
                mine = sum(1 for p in r.get("parts") or [] if p["ad"].startswith(s["id"] + "_"))
                log(f"✔ {s['name']}: {mine} parça · {len(iss)} sorun")
            else:
                log(f"✖ {s['name']}: program hatası: {str(r.get('error'))[:160]}")
            if r.get("ok") and not iss:
                break
            if rnd == rounds or (should_stop and should_stop()):
                break
            log(f"🔧 {s['name']}: düzeltme turu {rnd + 1} ({len(iss)} sorun modele verildi)")
            err = str(r.get("error") or "")
            code = func_from(FD.ask_code(llm, FIX.format(
                issues="\n".join(f"- {x}" for x in iss)[:3000] + (FD.SAME if err and err == prev_err else ""),
                built=built_text(r if r.get("ok") else res, exclude=s["id"]), code=code, fn=fn, api=api + uparts,
                P=json.dumps(plan["P"], ensure_ascii=False)), 12000), fn)
            prev_err = err
        _, code, res = best
        if not res.get("ok"):  # bu alt montaj programı bozuyor: dışarıda bırak, ötekiler sürsün
            log(f"⚠ {s['name']} çalışmadı, şimdilik dışarıda bırakıldı (Devam et ile yeniden denenir)")
            (proj / "alt_montajlar").mkdir(exist_ok=True)  # incelemek için; devam ederken yeniden yazılır
            (proj / "alt_montajlar" / f"{s['id']}_hatali.txt").write_text(code, encoding="utf-8")
            res = run(codes) if codes else {"ok": True, "parts": []}
            continue
        codes[s["id"]] = code
        (proj / "alt_montajlar").mkdir(exist_ok=True)
        (proj / "alt_montajlar" / f"{s['id']}.py").write_text(code, encoding="utf-8")
        write_tree(proj, {**T.load(tp)["project_meta"], "status": "building"}, res, plan)

    # ---- 3) son denetim ve sonuç
    res = run(codes) if codes else {"ok": False, "error": "Hiç alt montaj kurulamadı"}
    missing = [s["name"] for s in plan["subs"] if s["id"] not in codes]
    meta = {**T.load(tp)["project_meta"], "placed": True}
    if res.get("ok"):
        crit = res.get("critical") or []
        meta.update({"status": "completed" if not crit and not missing else "failed",
                     "assembly_step": res.get("assembly_step"), "size_mm": res.get("size_mm"),
                     "free_report": {"critical": crit, "warnings": res.get("warnings")},
                     "last_error": ("Eksik alt montaj: " + ", ".join(missing)) if missing else (
                         "Denetimde kalan sorunlar: " + "; ".join(crit[:3]) if crit else "")})
        log(f"✔ Montaj: {len(res.get('parts') or [])} parça, {res.get('instances')} adet · {len(crit)} kritik sorun")
    else:
        meta.update({"status": "failed", "last_error": f"Program çalışmadı: {str(res.get('error'))[:240]}"})
    tree = write_tree(proj, meta, res if res.get("ok") else {"parts": []}, plan)
    FD._report(proj, meta, res)
    return {"ok": bool(res.get("ok")), "tree": tree, "result": res}

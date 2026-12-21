"""Serbest montaj tasarımı: model tüm ürünü tek, modüler bir CadQuery programı olarak kendisi kurgular.

Ezber şablon yok: model geometriyi, parça bölümlemesini ve yerleşimi serbestçe tasarlar. Serbestliği çerçeveleyen
şey kurallardır (tasarım anayasası) ve programın denetimidir: geçerli katı, hacimsel çakışma, havada parça.
Denetim sorun bulursa rapor modele geri verilir ve model kodu düzeltir (birkaç tur).
Çıktı: renkli montaj STEP'i (önerilen yol) ve istenirse SolidWorks'te gerçek montaj (SLDPRT/SLDASM + Parasolid).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Callable

from . import tree as T

LLM = Callable[[list[dict], int], str]

RULES = """# Tasarım anayasası (uyulması zorunlu kurallar; bunların içinde serbestsin)
1. TEK KAYNAK ÖLÇÜ: Bütün ölçüler en üstteki `P = {...}` sözlüğünde (mm) ya da ondan türetilen değişkenlerde.
   Aynı sayıyı iki yere elle yazma; bir parçanın konumu, bağlandığı parçanın ölçüsünden HESAPLANIR (anchor zinciri).
2. GERÇEK ÜRÜN: Her parça bir işlev taşır (taşıma, yataklama, tahrik, koruma, kablo yolu, montaj arayüzü).
   Süs için parça şişirme. Üretim yöntemine uygun geometri: sac için sabit kalınlık, döküm/baskı için radyüs ve
   et kalınlığı, işleme için erişilebilir delikler. Kenarlara gerçekçi radyüs/pah (nf.guvenli_radyus/guvenli_pah).
3. HAZIR PARÇALAR KATALOG ÖLÇÜSÜYLE: Motor, rulman, kasnak, profil, cıvata gibi parçaları katalog ölçüsüyle modelle
   (nf kütüphanesi ya da araştırma notundaki ölçüler). Ölçüsünü bilmediğin hazır parçayı `not_="taslak"` ile işaretle.
4. BAĞLANTI: Her parça en az bir parçaya değer ya da bağlıdır (havada parça yok). Cıvata, delik, rulman yuvası,
   mil omuzu gibi arayüzler karşılıklı ölçülerle eşleşir (Ø8 mil -> Ø8 rulman iç çapı, M5 cıvata -> Ø5.5 delik).
5. ÇAKIŞMA YOK: Katılar birbirinin içine girmez. Bilerek iç içe olanları (cıvata-dişli delik, mil-rulman pres geçme)
   `montaj.izin(a, b)` ile bildir. Kayışla bağlı gibi temassız bağlılar için `montaj.bagla(a, b)`.
6. GEÇERLİ KATI: Her parça tek parça, geçerli katı. Sıfır kalınlıklı yüz, kendini kesen profil, açık kabuk yok.
7. EKSEN VE BİRİM: mm, Z yukarı, zemin Z=0. Parçayı kendi yerel koordinatında modelle, montajda `yer`/`don` ile
   yerleştir (`don` derece: önce X, sonra Y, sonra Z ekseni etrafında).
8. ADLAR: Parça adı kodla başlar, ASCII: P01_taban, P02_kapak (üretilen), B01_nema17, B05_608 (hazır),
   S01_mil (stok). Aynı parçanın kopyaları AYNI adla eklenir (ilk eklemede şekil, sonra `montaj.kopya(ad, yer, don)`).
9. RENK VE MALZEME: renk=nf.RENK anahtarı ("govde", "vurgu", "alu", "celik", "siyah", "pirinc", "kaucuk"...),
   malzeme="AL 6061", "S235", "PETG-CF"... Ölçülü renk dili: ana gövde bir renk, vurgu az.
10. GÜVENLİK: Kod yalnız `import cadquery as cq`, `import math`, `import nf_cad as nf` kullanır; dosya yazmaz/okumaz
    (dışa aktarmayı program yapar). Kod sonunda `montaj` adlı `nf.Montaj` nesnesi kalır.
"""

API = """# nf_cad kütüphanesi (isteğe bağlı yardımcılar; kendi geometrini de serbestçe yazabilirsin)
nf.RENK: renk paleti. nf.konum(yer, don) -> cq.Location
nf.guvenli_radyus(wp, secici, r) / nf.guvenli_pah(wp, secici, d) / nf.fil_ayagi(wp, 0.5): başarısızsa atlar
nf.insert_yuvasi(wp, noktalar, cap=4.1, derinlik=6.2)
nf.civata_din912(M, L): baş Z=0..k üstte, gövde Z=0..-L  | nf.somun_din934(M): Z=0..m | nf.pul_din125(M)
nf.rulman(d, D, B) ya da nf.rulman(kod="608"/"6204"/"61808"...): eksen Z, Z=0..B, merkez orijin
nf.nema_motor(17|23|14|11, L, mil_L=24): gövde Z=0..L, mil +Z (L+2'den başlar), delikler ön yüzde
nf.disli(m, z, b, delik): gerçek involüt düz dişli, eksen Z | nf.gt2_kasnak(z, b=6, delik=5)
nf.sigma_profil(20|30|40|45, L): T kanallı alüminyum profil, kesit XY ortalı, Z=0..L
nf.kutu_profil(a, b, t, L) | nf.boru(D, t, L) | nf.mil(d, L) | nf.lama(g, t, L): X boyunca L, alt yüz Z=0
nf.hazir_parca("dosya.step"): araştırmada indirilen hazır STEP (listesi aşağıda verilirse)
montaj = nf.Montaj("Ürün adı")
montaj.ekle(ad, sekil, renk="govde", malzeme="", yer=(x, y, z), don=(rx, ry, rz), kategori="", not_="")
montaj.kopya(ad, yer, don)   montaj.izin(a, b)   montaj.bagla(a, b)
kategori: "profil", "sac", "baglanti", "rulman", "motor", "mil", "elektronik", "" (serbest)
"""

DESIGN = """Sen deneyimli bir makine tasarım mühendisisin. Aşağıdaki ürünü SolidNadiro için TEK bir modüler CadQuery
Python programı olarak tasarla. Ezber şablon kullanma: ürünü kendi mühendislik aklınla kurgula, parçaları ve
arayüzlerini sen belirle. Kuralların içinde tamamen serbestsin.

{rules}
{api}
# Yazım düzeni (önerilen)
- Başta kısa bir tasarım notu (yorum satırı): gereksinim, ana ölçüler, seçilen hazır parçalar ve gerekçe.
- `P = {{...}}` tek kaynak ölçüler; türetilen anchor değişkenleri (ör. MIL_Z = P["taban_t"] + ...).
- Her parça için bir fonksiyon `def p01_taban(): ...` (yerel koordinatta, ölçüler P'den).
- En sonda `montaj = nf.Montaj(...)` ve bütün parçaların eklenmesi; kopyalar döngüyle.
- Gerektiği kadar parça (küçük ürün 5-20, makine 20-80 parça; cıvatalar dahil olabilir).

# Ürün
{prompt}
{research}
Yalnız tek bir ```python``` kod bloğu döndür."""

REPAIR = """Programın çalıştırıldı ve program denetimi aşağıdaki sorunları buldu. Tasarımın amacını ve iyi taraflarını
koruyarak kodu düzelt. Çakışan parçaları ölçüleri/anchor'ları düzelterek ayır (bilerek iç içeyse montaj.izin),
havada kalan parçayı bağlandığı parçaya oturt, geçersiz katıyı basitleştir. Kuralları unutma.

# Sorunlar
{issues}

# Mevcut kod
```python
{code}
```
Yalnız düzeltilmiş TAM programı tek bir ```python``` bloğu olarak döndür."""


def code_from(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    if not blocks and re.search(r"```(?:python|py)?\s*\n", text):  # yanıt sınırda kesilmiş: kapanış yok
        blocks = [re.split(r"```(?:python|py)?\s*\n", text, maxsplit=1)[1]]
    code = max(blocks, key=len) if blocks else text
    if "import cadquery" not in code:
        code = "import cadquery as cq\n" + code
    if "import nf_cad" not in code:
        code = "import nf_cad as nf\n" + code
    return code.strip() + "\n"


def run_code(python: Path, worker: Path, code_path: Path, out_dir: Path, cots: Path | None, timeout: float = 900) -> dict:
    try:
        p = subprocess.run([str(python), "-I", str(worker), str(code_path), str(out_dir), "100",
                            str(cots) if cots else ""],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"Program {timeout:.0f} sn içinde bitmedi (çok ağır geometri)"}
    line = next((ln for ln in p.stdout.splitlines() if ln.startswith("@@JSON")), None)
    return json.loads(line[6:]) if line else {"ok": False, "error": (p.stderr or p.stdout)[-800:]}


def issues_text(res: dict) -> str:
    if not res.get("ok"):
        return f"Program hata verdi: {res.get('error')}\n{res.get('line', '')}\n{res.get('trace', '')}"[:3000]
    lines = [f"- KRİTİK: {x}" for x in res.get("critical") or []][:30]
    lines += [f"- uyarı: {x}" for x in res.get("warnings") or []][:10]
    return "\n".join(lines)


def _kind(cat: str) -> str:
    return "standard_part" if cat in ("baglanti", "rulman", "motor", "elektronik") else "part"


def write_tree(proj: Path, meta: dict, res: dict) -> dict:
    """Sonucu koloni ağacına çevirir: arayüz, montaj STEP'i ve SolidWorks aktarımı aynı yolla çalışır."""
    nodes = [{"id": "ROOT", "parent_id": None, "name": meta["name"], "type": "assembly", "instances": [T.IDENT]}]
    for i, p in enumerate(res.get("parts") or [], 1):
        nodes.append({
            "id": re.sub(r"[^\w\-]+", "_", p["dosya_adi"])[:40] or f"P{i:03d}", "parent_id": "ROOT",
            "name": p["ad"], "type": _kind(p.get("kategori") or ""), "is_unique": True,
            "status": "done" if p.get("gecerli") else "failed",
            "last_error": "" if p.get("gecerli") else "geçersiz katı",
            "instances": p.get("konumlar") or [T.IDENT], "color": [float(x) for x in (p.get("renk") or [0.6] * 3)[:3]],
            "spec": {"material": p.get("malzeme", ""), "category": p.get("kategori", ""), "note": p.get("not", ""),
                     "bbox_mm": p.get("kutu_mm")},
            "artifacts": {"step_path": p.get("step", ""), "actual_bbox_mm": p.get("kutu_mm")},
        })
    tree = {"schema": T.SCHEMA, "project_meta": meta, "master_skeleton": {}, "nodes": nodes}
    T.save(tree, proj / "project_tree.json")
    return tree


def research_text(proj: Path, prompt: str, meta: dict, llm: LLM, research_llm: LLM | None, use_research: bool,
                  log: Callable[[str], None]) -> tuple[Path, str]:
    """İnternet araştırması (bir kez; meta'ya yazılır) ve modele verilecek katalog notu metni."""
    cots = proj / "cots_step"
    notes = meta.get("research_notes") or ""
    if use_research and not notes:
        try:
            from .. import research
            if research.enabled():
                log("🌐 İnternetten hazır parça verisi araştırılıyor")
                r = research.research(prompt, research_llm or llm, log, cots_dir=cots)
                notes = r.get("notes") or ""
                meta["research_notes"] = notes
                meta["research_sources"] = r.get("sources") or []
                (proj / "arastirma.md").write_text(notes + "\n\nKaynaklar:\n" + "\n".join(r.get("sources") or []),
                                                   encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            log(f"Araştırma atlandı: {e}")
    steps = sorted(x.name for x in cots.glob("*.st*p")) if cots.exists() else []
    rtxt = ""
    if notes:
        rtxt += "\n# İnternet araştırması (katalog notu, kaynaklı)\n" + notes[:6000]
    if steps:
        rtxt += "\n# İndirilen hazır STEP'ler (nf.hazir_parca ile kullanılabilir)\n" + "\n".join(f"- {s}" for s in steps)
    return cots, rtxt


def design(proj: Path, prompt: str, llm: LLM, python: Path, worker: Path, log: Callable[[str], None],
           name: str = "", rounds: int = 4, research_llm: LLM | None = None, use_research: bool = True,
           engine: str = "cadquery", should_stop: Callable[[], bool] | None = None) -> dict:
    """Tasarla -> çalıştır -> denetle -> düzelt döngüsü. Proje klasörüne model.py, montaj STEP'i ve rapor yazar."""
    proj.mkdir(parents=True, exist_ok=True)
    tree_path = proj / "project_tree.json"
    old = T.load(tree_path) if tree_path.exists() else {}
    meta = {**(old.get("project_meta") or {}), "name": name or (old.get("project_meta") or {}).get("name") or prompt[:40],
            "slug": proj.name, "prompt": prompt, "mode": "free", "engine": engine, "status": "planning",
            "created": (old.get("project_meta") or {}).get("created") or T.now()}
    write_tree(proj, meta, {"parts": []}) if not old else T.save({**old, "project_meta": meta}, tree_path)
    cots, rtxt = research_text(proj, prompt, meta, llm, research_llm, use_research, log)
    code_path = proj / "model.py"
    meta["status"] = "building"
    T.save({**T.load(tree_path), "project_meta": meta}, tree_path)
    code = code_path.read_text(encoding="utf-8") if code_path.exists() and old else ""
    res: dict = {}
    best: tuple[int, dict, str] | None = None
    for rnd in range(rounds + 1):
        if should_stop and should_stop():
            log("Duraklatıldı")
            break
        if not code:
            log("🧠 Ürün tasarlanıyor (serbest tasarım)")
            code = code_from(llm([{"role": "user", "content": DESIGN.format(
                rules=RULES, api=API, prompt=prompt, research=rtxt)}], 14000))
        elif res:
            log(f"🔧 Düzeltme turu {rnd}: {len(res.get('critical') or []) or 'hata'} sorun modele verildi")
            code = code_from(llm([{"role": "user", "content": REPAIR.format(issues=issues_text(res), code=code)}], 14000))
        code_path.write_text(code, encoding="utf-8")
        (proj / f"model_tur{rnd}.py").write_text(code, encoding="utf-8")
        log("⚙ Program çalıştırılıyor ve denetleniyor")
        out_dir = proj / "cikti"
        res = run_code(python, worker, code_path, out_dir, cots if cots.exists() else None)
        score = 10_000 if not res.get("ok") else len(res.get("critical") or [])
        if best is None or score < best[0]:
            best = (score, res, code)
        if res.get("ok"):
            log(f"✔ {len(res.get('parts') or [])} parça, {res.get('instances')} adet · "
                f"{len(res.get('critical') or [])} kritik sorun, {len(res.get('warnings') or [])} uyarı")
            if not res.get("critical"):
                break
        else:
            log(f"✖ Program hatası: {str(res.get('error'))[:200]}")
    if best is not None and best[2] != code:  # son tur daha kötüyse en iyi turu geri yükle
        code = best[2]
        code_path.write_text(code, encoding="utf-8")
        res = run_code(python, worker, code_path, proj / "cikti", cots if cots.exists() else None)
    meta = {**T.load(tree_path)["project_meta"], "placed": True}
    if res.get("ok"):
        meta.update({"status": "completed" if not res.get("critical") else "failed",
                     "assembly_step": res.get("assembly_step"), "size_mm": res.get("size_mm"),
                     "free_report": {"critical": res.get("critical"), "warnings": res.get("warnings")},
                     "last_error": ("Denetimde kalan sorunlar: " + "; ".join((res.get("critical") or [])[:3]))
                     if res.get("critical") else ""})
    else:
        meta.update({"status": "failed", "last_error": f"Program çalışmadı: {str(res.get('error'))[:240]}"})
    tree = write_tree(proj, meta, res if res.get("ok") else {"parts": []})
    _report(proj, meta, res)
    return {"ok": bool(res.get("ok")), "tree": tree, "result": res}


def _report(proj: Path, meta: dict, res: dict) -> None:
    lines = [f"# {meta.get('name')} — serbest tasarım raporu", "", f"İstek: {meta.get('prompt')}", ""]
    if res.get("ok"):
        lines += [f"- Parça: {len(res.get('parts') or [])} benzersiz, {res.get('instances')} adet",
                  f"- Toplam boyut: {' x '.join(str(x) for x in res.get('size_mm') or [])} mm",
                  f"- Montaj STEP: {res.get('assembly_step')}", "", "## Denetim"]
        lines += [f"- KRİTİK: {x}" for x in res.get("critical") or []] or ["- Kritik sorun yok"]
        lines += [f"- uyarı: {x}" for x in res.get("warnings") or []]
        lines += ["", "## Parça listesi", "", "| Ad | Adet | Malzeme | Kutu (mm) | Not |", "|---|---|---|---|---|"]
        for p in res.get("parts") or []:
            lines.append(f"| {p['ad']} | {len(p.get('konumlar') or [])} | {p.get('malzeme', '')} | "
                         f"{' x '.join(str(x) for x in p.get('kutu_mm') or [])} | {p.get('not', '')} |")
    else:
        lines += ["Program çalışmadı:", "", "```", str(res.get("error")), "```"]
    (proj / "rapor.md").write_text("\n".join(lines), encoding="utf-8")

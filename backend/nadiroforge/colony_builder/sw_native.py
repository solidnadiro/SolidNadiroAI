"""SolidWorks motoru: serbest tasarımın parçalarını SolidWorks'ün kendi özellikleriyle (eskiz, ekstrüzyon, kesim,
döndürme, radyus, pah) yeniden kurar. CadQuery modeli "ölçü ve konum doğrusu" olarak kalır:

  1. model.py + her parçanın STEP bilgisi (kutu, hacim, silindirler) -> model her parça için CADBlueprint yazar
  2. SolidWorks'te kurulur, STEP olarak dışa aktarılır ve CadQuery parçasıyla hacimce karşılaştırılır
  3. tutmazsa farkla bir onarım turu; yine tutmazsa (ya da dişli, kasnak gibi karmaşık parçada) parça
     CadQuery STEP'inden içe aktarılır. Sonuç SLDPRT olarak build_in_solidworks'ün beklediği yere kaydedilir.
Parça koordinatları CadQuery'deki yerel koordinatların aynısıdır; montaj yerleşimi değişmez.
"""
from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Callable

from . import tree as T

LLM = Callable[[list[dict], int], str]
COMPLEX = re.compile(r"di[sş]li|gear|kasnak|pulley|rulman|bearing|motor|yay\b|spring|zincir|chain|vida\b|thread|"
                     r"di[sş]\b|helis|kayış|belt|elektronik|kart|pcb", re.I)
STANDART = re.compile(r"^VIDA_|rulman|bearing|segman|somun_din|civata|cıvata|pul_din", re.I)  # standart parça: katalog gövdesi olarak kalır
TOL = 0.02  # kabul: (a-b + b-a) / hacim

RULES = """KOORDİNATLAR: Parçanın CadQuery'deki YEREL koordinatlarını aynen kullan (mm). SolidWorks parçasında X, Y, Z
CadQuery'deki x, y, z ile aynıdır. Düzlemler ve eskiz koordinatları:
- Front = CadQuery "XY" düzlemi: (u, v) = (x, y), uzatma +z yönünde; offset_mm = başlangıç z'si.
- Top   = CadQuery "XZ" düzlemi: (u, v) = (x, z), uzatma +y yönünde; offset_mm = başlangıç y'si.
- Right = CadQuery "YZ" düzlemi: (u, v) = (z, y), uzatma +x yönünde; offset_mm = başlangıç x'i.
- reverse_dir: true uzatmayı ters yöne (offset'ten geriye) yapar; mid_plane: true offset'e göre simetrik.
- Kesim için "through_all": true ya da offset_mm + depth_mm; "face" seçicisi de kullanılabilir.
- Döner gövde: RevolveBoss axis "x"|"y"|"z" ve sections [{d, z0, z1}] (eksen boyunca aralık, eksen orijinden geçer).
KURALLAR:
1. Hedef, kutusu (min/max) ve hacmi verilen CadQuery parçasının AYNISI: aynı yerde, aynı ölçüde.
2. Önce ana gövde (tek SketchExtrudeBoss ya da RevolveBoss), sonra delik/cep/kanal (SketchExtrudeCut), en son Fillet/Chamfer.
   Köşe radyusu düzlem eskizinde arc_3pt ile de verilebilir (daha güvenilir).
3. Silindir listesi deliklerin ve millerin yarıçapını, eksenini ve yerini verir: bunları kullan.
4. Profil, boru, lama gibi parçalarda kesiti eskizle (line zinciri, kapalı) ve boy kadar uzat; iç boşluk aynı eskizde ikinci kapalı kontur olabilir.
5. Yalnız şemadaki alanları kullan; açıklama yazma."""

PROMPT = """CadQuery ile tasarlanmış bir montajın parçalarını SolidWorks'te özellik özellik kuracağız.

MONTAJIN KODU (parçaların nasıl yapıldığını buradan oku):
```python
{code}
```

KURULACAK PARÇALAR (CadQuery'den ölçülen gerçek değerler):
{parts}

{rules}

ŞEMA: {schema}

Yanıt: TEK bir ```json``` bloğu: {{"parts": {{"<parça adı>": <CADBlueprint>, ...}}}}. Her parça için bir blueprint."""

REPAIR = """"{name}" parçasının SolidWorks'te kurulan hali CadQuery parçasıyla tutmadı:
{problem}

HEDEF (CadQuery): kutu min {lo}, max {hi}, hacim {vol} mm3, silindirler: {cyl}
ÖNCEKİ BLUEPRINT:
```json
{bp}
```
{rules}

ŞEMA: {schema}
Düzeltilmiş TAM CADBlueprint'i TEK bir ```json``` bloğunda ver."""


def _run(python: Path, worker: Path, args: list[str], timeout: float = 300) -> dict:
    try:
        p = subprocess.run([str(python), "-I", str(worker), *args], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "zaman aşımı"}
    line = next((ln for ln in p.stdout.splitlines() if ln.startswith("@@JSON")), None)
    return json.loads(line[6:]) if line else {"ok": False, "error": (p.stderr or p.stdout)[-500:]}


def _json(text: str) -> dict | None:
    blocks = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text or "", re.S) or re.findall(r"\{.*\}", text or "", re.S)
    for b in sorted(blocks, key=len, reverse=True):
        try:
            js = json.loads(b)
        except ValueError:
            continue
        if isinstance(js, dict):
            return js
    return None


def candidates(tree: dict, infos: dict[str, dict], max_faces: int = 120) -> tuple[list[dict], list[tuple[dict, str]]]:
    """-> (özellikle kurulacaklar, [(içe aktarılacak, neden)])."""
    native, skip = [], []
    for n in tree["nodes"]:
        if not T.is_leaf(n) or not n.get("is_unique"):
            continue
        info = infos.get(n["id"])
        name = f"{n.get('name', '')} {(n.get('spec') or {}).get('category', '')}"
        if not info:
            skip.append((n, "STEP bilgisi yok"))
        elif COMPLEX.search(name) or STANDART.search(str(n.get("name"))):
            skip.append((n, "karmaşık/hazır parça (dişli, rulman, motor...)"))
        elif info.get("faces", 0) > max_faces:
            skip.append((n, f"{info['faces']} yüz, özellikle kurmak için çok karmaşık"))
        elif any(t not in ("PLANE", "CYLINDER") for t in info.get("face_types") or {}):
            skip.append((n, "eğrisel yüzler (" + ", ".join(t for t in info["face_types"] if t not in ("PLANE", "CYLINDER")) + ")"))
        else:
            native.append(n)
    return native, skip


def part_text(n: dict, info: dict) -> str:
    cyl = info.get("cylinders") or []
    cyl_t = "; ".join(f"r{c['r']:g} eksen {c['axis']} nokta {c['at']}" for c in cyl[:16]) or "yok"
    return (f"- \"{n['name']}\": kutu min {info['min']}, max {info['max']}, hacim {info['volume']:g} mm3, "
            f"{info['faces']} yüz; silindirler: {cyl_t}")


def native_parts(bridge, tree_path: str | Path, llm: LLM, log: Callable[[str], None], python: Path, worker: Path,
                 should_stop: Callable[[], bool] | None = None, batch: int = 5) -> dict:
    """Parçaları SolidWorks'te özellikle kurar; SLDPRT'ler build_in_solidworks'ün yoluna yazılır."""
    from .. import cad_ir
    tree_path = Path(tree_path)
    proj = tree_path.parent
    out = proj / "solidworks" / "parts"
    out.mkdir(parents=True, exist_ok=True)
    tree = T.load(tree_path)
    pre = T.slug(tree["project_meta"].get("slug") or "")[:24]
    pre = f"{pre}_" if pre else ""
    target = {n["id"]: out / f"{pre}{n['id']}_{T.slug(n.get('name') or '')}.SLDPRT" for n in tree["nodes"]}
    steps = {n["id"]: (n.get("artifacts") or {}).get("step_path", "") for n in tree["nodes"] if T.is_leaf(n)}
    have = {k: v for k, v in steps.items() if v and Path(v).exists()}
    log(f"📐 {len(have)} parçanın ölçüleri okunuyor (kutu, hacim, delikler)")
    inf = _run(python, worker, ["info", *have.values()]) if have else {"ok": False}
    by_file = {p["file"]: p for p in inf.get("parts") or []}
    infos = {k: by_file.get(v) for k, v in have.items() if by_file.get(v)}
    native, skip = candidates(tree, infos)
    result = {"native": [], "imported": [], "failed": []}
    tmp = proj / "solidworks" / "_kontrol"
    tmp.mkdir(parents=True, exist_ok=True)
    # önce geometriden çıkan tarif: model sorulmaz, eskiz ve ekstrüzyon ölçüleri parçanın kendisinden gelir
    aday = [n for n in tree["nodes"] if have.get(n["id"]) and n.get("is_unique") and not STANDART.search(str(n.get("name")))]
    tarifler = {}
    for i in range(0, len(aday), 8):
        r = _run(python, worker.with_name("tarif.py"), [have[n["id"]] for n in aday[i:i + 8]])
        tarifler.update({p["file"]: p for p in r.get("parts") or [] if p.get("blueprint")})
    if tarifler:
        log(f"📏 {len(tarifler)}/{len(aday)} parçanın eskiz ve özellik tarifi geometriden çıkarıldı")
    for n in aday:
        if should_stop and should_stop():
            break
        t = tarifler.get(have[n["id"]])
        if t and _build_one(bridge, n, t["blueprint"], infos.get(n["id"]) or {}, steps[n["id"]], target[n["id"]], tmp, None, log, python, worker, cad_ir):
            result["native"].append(n["name"])
    native = [n for n in native if n["name"] not in result["native"] and not (llm is None)]
    skip = [(n, why) for n, why in skip if n["name"] not in result["native"]]
    for n, why in skip:
        log(f"↪ {n['name']}: içe aktarılacak ({why})")
    code = ""
    with contextlib.suppress(OSError):
        code = (proj / "model.py").read_text(encoding="utf-8")
    result["imported"] = [n["name"] for n, _ in skip]
    for i in range(0, len(native), batch):
        if should_stop and should_stop():
            break
        group = native[i:i + batch]
        log(f"🧠 Model {len(group)} parçanın SolidWorks özellik listesini yazıyor ({i + 1}-{i + len(group)}/{len(native)})")
        prompt = PROMPT.format(code=code[:24000], parts="\n".join(part_text(n, infos[n["id"]]) for n in group),
                               rules=RULES, schema=cad_ir.schema_hint())
        try:
            js = _json(llm([{"role": "user", "content": prompt}], 12000)) or {}
        except Exception as e:  # noqa: BLE001
            log(f"⚠ Model yanıt vermedi ({str(e)[:150]}); bu parçalar içe aktarılacak")
            js = {}
        bps = js.get("parts") if isinstance(js.get("parts"), dict) else js
        for n in group:
            if should_stop and should_stop():
                break
            bp = _pick(bps, n["name"])
            ok = _build_one(bridge, n, bp, infos[n["id"]], steps[n["id"]], target[n["id"]], tmp, llm, log,
                            python, worker, cad_ir)
            (result["native"] if ok else result["failed"]).append(n["name"])
    # içe aktarılacak parçaların eski SLDPRT'si kalmasın (build_in_solidworks var olanı yeniden kullanır)
    for n in tree["nodes"]:
        if T.is_leaf(n) and n.get("is_unique") and n["name"] not in result["native"]:
            with contextlib.suppress(OSError):
                target[n["id"]].unlink()
    log(f"✅ SolidWorks özellikleriyle kurulan: {len(result['native'])}, içe aktarılacak: "
        f"{len(result['imported']) + len(result['failed'])}")
    return result


def _pick(bps, name: str):
    if not isinstance(bps, dict):
        return None
    if name in bps:
        return bps[name]
    low = {str(k).strip().lower(): v for k, v in bps.items()}
    return low.get(name.strip().lower())


def _build_one(bridge, n: dict, bp, info: dict, cq_step: str, target: Path, tmp: Path, llm: LLM, log, python, worker,
               cad_ir) -> bool:
    name = n["name"]
    acik = _titles(bridge)
    for attempt in range(2):
        problem = ""
        if not isinstance(bp, dict) or not bp.get("operations"):
            problem = "blueprint yok ya da işlem listesi boş"
        else:
            try:
                errs = cad_ir.compile_blueprint(cad_ir.parse(bp))[2]
            except Exception as e:  # noqa: BLE001
                errs = [f"şema hatası: {str(e)[:600]}"]
            if errs:
                problem = "ön kontrol: " + "; ".join(errs[:6])
        if not problem:
            log(f"🛠 {name}: SolidWorks'te kuruluyor" + (" (onarım)" if attempt else ""))
            r = bridge.run_tool("build_blueprint", {"blueprint": bp})
            if not r.get("ok"):
                problem = "SolidWorks kurulum hatası: " + str(r.get("error") or r.get("errors") or "?")[:500]
                _close_active(bridge, acik)
            else:
                chk = tmp / f"{target.stem}.step"
                saved = _save_active(bridge, chk)
                if not saved:
                    problem = "SolidWorks parçası STEP'e aktarılamadı"
                    _close_active(bridge, acik)
                else:
                    cmp_ = _run(python, worker, ["compare", cq_step, str(chk)])
                    if cmp_.get("ok") and cmp_.get("rel_diff", 1) <= TOL and cmp_.get("bbox_shift", 99) <= 0.5:
                        if _finish(bridge, n, target):
                            log(f"✓ {name}: SolidWorks özellikleriyle kuruldu (fark %{cmp_['rel_diff'] * 100:.2f})")
                            return True
                        problem = "SLDPRT kaydedilemedi"
                    else:
                        _close_active(bridge, acik)
                        problem = (f"hacim CadQuery {cmp_.get('vol_a')} / SolidWorks {cmp_.get('vol_b')} mm3; "
                                   f"CadQuery'de olup SolidWorks'te olmayan {cmp_.get('a_minus_b')} mm3, fazladan "
                                   f"{cmp_.get('b_minus_a')} mm3; kutu CadQuery {cmp_.get('bbox_a')}, SolidWorks "
                                   f"{cmp_.get('bbox_b')}") if cmp_.get("ok") else f"karşılaştırma: {cmp_.get('error')}"
        if llm is None:  # geometriden gelen tarif: tutmazsa modelle denenir ya da içe aktarılır
            log(f"↩ {name}: geometriden çıkan tarif SolidWorks'te tutmadı ({problem[:160]})")
            return False
        if attempt == 1:
            log(f"↪ {name}: özellikle kurulamadı, içe aktarılacak ({problem[:160]})")
            return False
        log(f"🔄 {name}: tutmadı, model düzeltiyor ({problem[:160]})")
        try:
            text = llm([{"role": "user", "content": REPAIR.format(
                name=name, problem=problem, lo=info["min"], hi=info["max"], vol=info["volume"],
                cyl=json.dumps(info.get("cylinders") or [])[:1500], bp=json.dumps(bp, ensure_ascii=False)[:6000],
                rules=RULES, schema=cad_ir.schema_hint())}], 6000)
            bp = _json(text) or bp
            if isinstance(bp, dict) and "parts" in bp and isinstance(bp["parts"], dict):
                bp = _pick(bp["parts"], name) or bp
        except Exception as e:  # noqa: BLE001
            log(f"↪ {name}: onarım yanıtı yok ({str(e)[:120]}), içe aktarılacak")
            return False
    return False


def _active(sw):
    from ..sw_tools import qi
    d = sw.ActiveDoc
    return qi(d, "IModelDoc2") if d is not None else None


def _save_active(bridge, path: Path) -> bool:
    def work():
        doc = _active(bridge._app())
        if doc is None:
            return False
        with contextlib.suppress(OSError):
            path.unlink()
        with contextlib.suppress(Exception):
            doc.SaveAs3(str(path), 0, 1 | 2)  # sessiz + kopya: belge adı değişmez
        return path.exists()
    try:
        return bool(bridge.call(work, timeout=120))
    except Exception:  # noqa: BLE001
        return False


def _titles(bridge) -> set[str]:
    from ..sw_tools import m, qi
    try:
        return set(bridge.call(lambda: [str(m(qi(d, "IModelDoc2"), "GetTitle")) for d in (bridge._app().GetDocuments() or ())], timeout=60))
    except Exception:  # noqa: BLE001
        return set()


def _close_active(bridge, acik: set[str] | None = None) -> None:
    """Denemenin belgesini kapatır; kullanıcının önceden açık belgesine (acik) dokunmaz."""
    def work():
        from ..sw_tools import m
        doc = _active(bridge._app())
        if doc is not None and str(m(doc, "GetTitle")) not in (acik or ()):
            bridge._close(doc)
    with contextlib.suppress(Exception):
        bridge.call(work, timeout=60)


def _finish(bridge, n: dict, target: Path) -> bool:
    """Renk ve özellikler, SLDPRT olarak kaydet, kapat."""
    def work():
        sw = bridge._app()
        doc = _active(sw)
        if doc is None:
            return False
        with contextlib.suppress(Exception):
            doc.Extension.CustomPropertyManager("").Add3("Tanim", 30, str(n.get("name") or ""), 2)
            if (n.get("spec") or {}).get("material"):
                doc.Extension.CustomPropertyManager("").Add3("Malzeme", 30, str(n["spec"]["material"]), 2)
        with contextlib.suppress(Exception):
            from ..sw_extra import _apply_color
            r, g, b = n.get("color") or T.color_of(n)
            _apply_color(doc, "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255)), sw)
        with contextlib.suppress(Exception):  # aynı adlı eski dosya açıksa kayıt engellenir
            old = sw.GetOpenDocumentByName(str(target))
            if old is not None:
                bridge._close(old)
        with contextlib.suppress(OSError):
            target.unlink()
        err = doc.SaveAs3(str(target), 0, 1)
        bridge._close(doc)
        return err == 0 and target.exists()
    try:
        return bool(bridge.call(work, timeout=120))
    except Exception:  # noqa: BLE001
        return False

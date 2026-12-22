"""Koloni montaj motoru: dört aşamalı boru hattı.

1. Mimar     : istemden yalnız project_tree.json (önce alt montajlar, sonra her alt montajın parçaları; ayrı,
               temiz çağrılarla).
2. İşçiler   : her benzersiz yaprak parça için temiz bağlamla CadQuery kodu -> izole alt süreçte STEP.
               Standart parçalar (cıvata, pul, rulman...) şablondan, model çağrılmadan.
3. Kontrolcü : STEP geçerli katı mı, dış ölçü hedefle uyuşuyor mu; sonuç atomik olarak JSON'a yazılır.
               Hata: kod + hata + hedef ölçüyle en çok 3 düzeltme. resume_project kaldığı yerden sürer.
4. Montajcı  : en alttaki alt montajdan ana montaja cq.Assembly -> STEP; istenirse SolidWorks .SLDASM.

Model (LLM) dışarıdan verilir: llm(messages, max_tokens) -> str. Testler sahte modelle çalışır.
"""
from __future__ import annotations

import json
import os
import subprocess
import threading
from pathlib import Path
from typing import Callable

from . import frame_design, incremental, layout, placement, templates
from . import tree as T

LLM = Callable[[list[dict], int], str]
Emit = Callable[[dict], None]

BBOX_TOL_ABS = 1.0    # mm
BBOX_TOL_REL = 0.05   # %5


# ---------------------------------------------------------------- yardımcılar
def projects_root() -> Path:
    from .. import paths
    return paths.ensure_dir(paths.data("projects"))


def cad_python() -> Path | None:
    from .. import cadquery_bridge
    return cadquery_bridge.python_exe()


def worker_script(name: str) -> Path:
    from .. import paths
    return paths.data("scripts", "cad_worker", name)


def _json_from(text: str):
    from ..param_drawing import extract_json
    return extract_json(text)


def _code_from(text: str) -> str:
    from ..cadquery_bridge import extract_code
    return extract_code(text)


def bbox_ok(actual: list[float], target: list[float] | None) -> tuple[bool, str]:
    if not target:
        return True, ""
    bad = []
    for ax, a, t in zip("XYZ", actual, target):
        if abs(a - t) > max(BBOX_TOL_ABS, BBOX_TOL_REL * t):
            bad.append(f"{ax}: {a:.1f} (hedef {t:.1f})")
    if not bad:
        return True, ""
    if all(abs(a - t) <= max(BBOX_TOL_ABS, BBOX_TOL_REL * t) for a, t in zip(sorted(actual), sorted(target))):
        return False, "ölçüler doğru ama eksen yönü farklı: " + ", ".join(bad)
    return False, "dış ölçü hedeften sapıyor: " + ", ".join(bad)


# ---------------------------------------------------------------- istemler
ARCH_TOP = """Sen bir makine tasarım mimarısın. Kod YAZMA. Yalnız JSON döndür.
Ürün: {prompt}
Bu ürünü en fazla {max_subs} alt montaja böl ve ortak mühendislik iskeletini çıkar. JSON şeması:
{{"project_meta": {{"name": "...", "target_dims_mm": [x, y, z]}},
 "master_skeleton": {{"<ad>": <sayı mm>, ...}},   // mil çapı, cıvata çemberi, eksen yüksekliği, taban z gibi ortak ölçüler
 "sub_assemblies": [{{"id": "SUB01", "name": "...", "description": "içindeki parçalar ve görevi",
                      "instances": [[x, y, z, rx, ry, rz]]}}]}}
Kurallar: birim mm, açı derece. Konumlar ana montaj orijinine göredir. Zemin Z=0, ürün +Z yönünde yükselir.
Alt montajların konumlarını birbirine DEĞECEK şekilde ver (ör. tabla, ayakların üst ucunun Z'sinde); boşlukta
duran alt montaj olmasın. Tüm ürün target_dims_mm içine sığsın. Kısa ve tutarlı ol."""

ARCH_SUB = """Sen bir makine tasarım mimarısın. Kod YAZMA. Yalnız JSON döndür.
Ürün: {prompt}
Ortak iskelet (tüm parçalar buna uymak zorunda): {skeleton}
Ürünün toplam dış ölçüsü (mm): {target}
Diğer alt montajlar (ana montaja göre konumlarıyla): {siblings}
Şimdi yalnız şu alt montajın parçalarını çıkar: {sub_id} "{sub_name}": {sub_desc}
Bu alt montajın ana montajdaki konumu: {sub_pos}
JSON şeması:
{{"parts": [{{"id": "{sub_id}_PRT001", "name": "...", "type": "part" | "standard_part",
   "instances": [[x, y, z, rx, ry, rz], ...],     // alt montaj orijinine göre, aynı parçanın tüm kopyaları
   "spec": {{"description": "şekil tarifi", "bbox_mm": [x, y, z], "material": "...",
            "skeleton_refs": ["iskelet anahtarları"], "mate_points": {{"<ad>": [x, y, z]}},
            "contacts": ["temas eden parça id"],
            "template": {{"kind": "bolt|nut|washer|bearing|shaft|pin|plate|block|tube|rect_tube|disc", ...}} }} }}]}}
Kurallar: Aynı parçadan birden çok varsa TEK kayıt yaz, konumları instances listesine koy.
Standart parçalarda (cıvata d,length; somun d; pul d; rulman d,D,B; mil d,length; plaka x,y,z) template ver.
Parça yerel koordinatı: X/Y'de merkezli, taban Z=0, dönel parçaların ekseni Z. bbox_mm bu yönde verilir.
instances konumu parçanın TABAN MERKEZİdir (alt montaj orijinine göre). Uzun parçayı (kiriş, profil) yatay koymak
için dönüş ver (ör. X boyunca: ry=90). Her parça en az bir komşusuna DEĞMELİ: konumları komşu parçaların ölçüleriyle
hesapla (ör. ayak boyu 720 ise üstündeki kiriş z=720). Boşlukta duran parça olmasın.
Şablonlu parçalarda ölçüleri template içinde açıkça yaz (plate: x, y, z; rect_tube: x, y, wall, length).
En fazla {max_parts} parça kaydı."""

WORKER = """Tek bir parça için temiz, parametrik CadQuery kodu yaz. Yalnız ```python``` kod bloğu döndür.
Parça: {name} ({id})
Tarif: {description}
Hedef dış ölçü (X, Y, Z mm): {bbox}
Malzeme: {material}
Ortak iskelet ölçüleri: {skeleton}
Bağlantı noktaları: {mates}
Bitmiş komşu parçalar: {neighbours}
Kurallar: import cadquery as cq; sonucu `result` değişkenine ata; tek katı gövde; birim mm.
Yerel koordinat: X/Y'de merkezli, taban Z=0, dönel parçaların ekseni Z. Dosya okuma/yazma yok."""

REPAIR = """Bu CadQuery kodu hatalı. Düzelt, yalnız ```python``` kod bloğu döndür.
Parça: {name}, hedef dış ölçü (X, Y, Z mm): {bbox}
Hata: {error}
Kod:
```python
{code}
```
Kurallar: sonuç `result` değişkeninde tek katı; yerel koordinat X/Y merkezli, taban Z=0."""


# ---------------------------------------------------------------- motor
class ColonyEngine:
    def __init__(self, project_dir: str | Path, llm: LLM | None = None, emit: Emit | None = None,
                 python: str | Path | None = None, timeout: float = 120):
        self.dir = Path(project_dir)
        self.path = self.dir / "project_tree.json"
        self.llm = llm
        self.emit = emit or (lambda e: None)
        self.python = Path(python) if python else cad_python()
        self.timeout = timeout
        self.pause = threading.Event()
        self.place_llm: LLM | None = None  # yerleşim için daha güçlü model (yoksa self.llm)
        self.detail_llm: LLM | None = None  # adım adım tasarımda parça ayrıntısı (yerel model olabilir)
        self.incremental = not any(c.__name__ == "FakeLLM" for c in type(llm).__mro__)  # yeni (çerçeve dışı) projeler adım adım; demo klasik
        self.stop_after: int | None = None  # testler için: bu kadar parça sonra dur (kesinti benzetimi)

    # ------------------------------------------------------------ durum
    def load(self) -> dict:
        return T.load(self.path)

    def save(self, tree: dict) -> None:
        T.save(tree, self.path)
        self.emit({"type": "colony", "project": self.dir.name, "counts": T.counts(tree),
                   "status": tree["project_meta"].get("status")})

    def _log(self, text: str) -> None:
        self.emit({"type": "colony_log", "project": self.dir.name, "text": text})

    def _ask(self, prompt: str, max_tokens: int) -> str:
        if self.llm is None:
            raise RuntimeError("Model bağlı değil")
        return self.llm([{"role": "user", "content": prompt}], max_tokens)

    # ------------------------------------------------------------ 1) mimar
    def plan(self, prompt: str = "", name: str = "", max_subs: int = 6, max_parts: int = 20) -> dict:
        """Yalnız JSON üretir: önce üst seviye (alt montajlar + iskelet), sonra her alt montaj ayrı ve temiz
        bir çağrıyla genişletilir. Her adımda dosyaya yazılır (yarıda kalırsa kalan alt montajlar sürer)."""
        if self.path.exists():
            tree = self.load()
        elif frame_design.applies(prompt):
            # masa/tezgah/platform: model yalnız kararları verir, çerçeve kurallarla kesin ölçü ve konumla kurulur
            self._log("Mimar: çerçeve ürünü; kutu profil iskelet mühendislik kurallarıyla kuruluyor")
            p = frame_design.decide(prompt, self.llm if type(self.llm).__name__ != "FakeLLM" else None)
            tree = frame_design.make_tree(prompt, name or "Proje", self.dir.name, p)
            tree["project_meta"]["demo"] = type(self.llm).__name__ == "FakeLLM"
            for note in tree["project_meta"].get("design_notes") or []:
                self._log("Tasarım: " + note)
            self.save(tree)
            return tree
        else:
            top = _json_from(self._ask(ARCH_TOP.format(prompt=prompt, max_subs=max_subs), 4096)) or {}
            if not (top.get("sub_assemblies") or []):
                self._log("Mimar: üst plan boş döndü, tekrar isteniyor")
                top = _json_from(self._ask(
                    ARCH_TOP.format(prompt=prompt, max_subs=max_subs)
                    + "\nÖNEMLİ: Açıklama veya düşünme yazma, doğrudan geçerli JSON döndür.", 4096
                )) or {}
            if not (top.get("sub_assemblies") or []):
                raise RuntimeError("Mimar alt montaj listesi üretemedi (model geçerli JSON döndürmedi)")
            meta = {**(top.get("project_meta") or {}), "prompt": prompt, "status": "planning"}
            meta["name"] = name or meta.get("name") or "Proje"
            meta["slug"] = self.dir.name
            meta["demo"] = type(self.llm).__name__ == "FakeLLM"
            if self.incremental:
                meta["design"] = "incremental"
            nodes = [{"id": "ROOT", "parent_id": None, "name": meta["name"], "type": "assembly", "instances": [T.IDENT]}]
            for i, s in enumerate(top.get("sub_assemblies") or [], 1):
                nodes.append({"id": s.get("id") or f"SUB{i:02d}", "parent_id": "ROOT", "type": "sub_assembly",
                              "name": s.get("name") or f"Alt montaj {i}", "description": s.get("description", ""),
                              "instances": s.get("instances") or [T.IDENT], "expanded": False})
            tree, notes = T.normalize({"project_meta": meta, "master_skeleton": top.get("master_skeleton") or {},
                                       "nodes": nodes})
            for n in notes:
                self._log("Mimar: " + n)
            self.save(tree)
        if tree["project_meta"].get("design") == "incremental":
            # adım adım: parça listesi, sonra her parça yalnız komşularını görerek yerleşir ve denetlenir
            tree = incremental.run(tree, self.llm, self.detail_llm or self.llm, self._log, self.save, max_parts,
                                   should_stop=self.pause.is_set)
            if tree["project_meta"].get("status") == "paused":
                return tree
            if self.pause.is_set():
                tree["project_meta"]["status"] = "paused"
                self.save(tree)
                return tree
            tree["project_meta"]["status"] = "building"
            self.save(tree)
            return tree
        for sid in [n["id"] for n in tree["nodes"] if n["type"] == "sub_assembly" and not n.get("expanded")]:
            sub = T.node(tree, sid)  # normalize her turda yeni kopya üretir: düğümü güncel ağaçtan al
            self._log(f"Mimar: {sub['name']} parçaları çıkarılıyor")
            got = _json_from(self._ask(ARCH_SUB.format(
                prompt=tree["project_meta"].get("prompt", ""), skeleton=json.dumps(tree["master_skeleton"], ensure_ascii=False),
                sub_id=sub["id"], sub_name=sub["name"], sub_desc=sub.get("description", ""), max_parts=max_parts,
                target=tree["project_meta"].get("target_dims_mm") or "-", sub_pos=sub.get("instances"),
                siblings=json.dumps([{"id": n["id"], "name": n.get("name"), "instances": n.get("instances")}
                                     for n in tree["nodes"] if n["type"] == "sub_assembly" and n["id"] != sid],
                                    ensure_ascii=False)[:1500]), 3000)) or {}
            asm_ids = {n["id"] for n in tree["nodes"] if T.is_asm(n)}
            for p in got.get("parts") or []:
                if not isinstance(p, dict):
                    continue
                if p.get("parent_id") not in asm_ids:  # model başka bir montaj belirtmediyse bu alt montaja
                    p["parent_id"] = sub["id"]
                tree["nodes"].append(p)
            sub["expanded"] = True
            tree, notes = T.normalize(tree)
            for n in notes:
                self._log("Mimar: " + n)
            self.save(tree)
        tree["project_meta"]["status"] = "building"
        self.save(tree)
        return tree

    # ------------------------------------------------------------ 2+3) işçiler ve kontrolcü
    def _run_cq(self, code: str, n: dict) -> dict:
        if self.python is None or not Path(self.python).exists():
            return {"ok": False, "error": "Modelleme ortamı (CadQuery) kurulu değil"}
        sdir, pdir = self.dir / "scripts", self.dir / "parts"
        sdir.mkdir(parents=True, exist_ok=True)
        pdir.mkdir(parents=True, exist_ok=True)
        src, step = sdir / f"{n['id']}.py", pdir / f"{n['id']}.step"
        src.write_text(code, encoding="utf-8")
        if step.exists():
            step.unlink()
        try:
            p = subprocess.run([str(self.python), "-I", str(worker_script("run_cq.py")), str(src), str(step)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=self.timeout,
                               env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": f"{self.timeout:.0f} sn içinde bitmedi", "script": str(src)}
        line = next((ln for ln in p.stdout.splitlines() if ln.startswith("@@JSON")), None)
        res = json.loads(line[6:]) if line else {"ok": False, "error": (p.stderr or p.stdout)[-600:]}
        res["script"] = str(src)
        return res

    def _code_for(self, tree: dict, n: dict) -> tuple[str, list | None]:
        spec = n.get("spec") or {}
        tpl = spec.get("template")
        if tpl and str(tpl.get("kind", "")).lower() in templates.KINDS:
            if "nyloc" in str(n.get("name") or "").lower() and not tpl.get("type"):
                tpl = {**tpl, "type": "nyloc"}
            code, bb = templates.generate(tpl, spec.get("bbox_mm"))
            return "import cadquery as cq\n" + code, bb
        prompt = WORKER.format(name=n.get("name"), id=n["id"], description=spec.get("description", ""),
                               bbox=spec.get("bbox_mm", "-"), material=spec.get("material", "-"),
                               skeleton=json.dumps(T.skeleton_for(tree, n), ensure_ascii=False),
                               mates=json.dumps(spec.get("mate_points") or {}, ensure_ascii=False),
                               neighbours=json.dumps(T.neighbours(tree, n), ensure_ascii=False))
        return _code_from(self._ask(prompt, 1800)), None

    def build_part(self, tree: dict, n: dict) -> bool:
        """Tek parça: kod -> STEP -> kontrol; en çok 3 deneme. Her durum değişikliği dosyaya yazılır."""
        n["status"] = "in_progress"
        self.save(tree)
        try:
            code, tpl_bb = self._code_for(tree, n)
        except Exception as e:  # noqa: BLE001
            return self._fail(tree, n, f"kod üretilemedi: {e}")
        # şablon parçada standart ölçü esastır (modelin tahmin ettiği dış ölçü, ör. M16 somun için 18×18, yanlış olabilir)
        target = tpl_bb or (n.get("spec") or {}).get("bbox_mm")
        while True:
            res = self._run_cq(code, n)
            n["status"] = "validating"
            n["artifacts"]["script_path"] = res.get("script", "")
            err = ""
            if not res.get("ok"):
                err = res.get("error", "bilinmeyen hata")
            elif int(res.get("solids") or 0) < 1 or float(res.get("volume_mm3") or 0) <= 0:
                err = "boş geometri (katı gövde yok)"
            else:
                ok, why = bbox_ok(res["size_mm"], target)
                if not ok:
                    err = why
            if not err:
                n["status"] = "done"
                n["last_error"] = ""
                n["artifacts"].update({"step_path": res["step"], "actual_bbox_mm": res["size_mm"],
                                       "volume_mm3": res["volume_mm3"], "solids": res.get("solids")})
                self.save(tree)
                self._log(f"✓ {n['name']} ({n['id']}) {res['size_mm']}")
                return True
            n["retry_count"] = int(n.get("retry_count", 0)) + 1
            n["last_error"] = err[:600]
            self._log(f"✕ {n['name']}: {err[:160]} (deneme {n['retry_count']}/{T.MAX_RETRY})")
            if n["retry_count"] >= T.MAX_RETRY or self.llm is None:
                return self._fail(tree, n, err, counted=True)
            self.save(tree)
            try:  # yalnız bu parçanın kodu + hata + hedef ölçü: temiz bağlam
                code = _code_from(self._ask(REPAIR.format(name=n.get("name"), bbox=target or "-", error=err[:800],
                                                          code=code[:6000]), 1800))
            except Exception as e:  # noqa: BLE001
                return self._fail(tree, n, f"düzeltme istenemedi: {e}", counted=True)

    def _fail(self, tree: dict, n: dict, err: str, counted: bool = False) -> bool:
        if not counted:
            n["retry_count"] = int(n.get("retry_count", 0)) + 1
        n["status"] = "failed"
        n["last_error"] = err[:600]
        self.save(tree)
        return False

    def build(self) -> dict:
        """Kuyruktaki parçaları sırayla işler. Duraklatılırsa ya da stop_after dolarsa durur; JSON hep günceldir."""
        tree = self.load()
        tree["project_meta"]["status"] = "building"
        self.save(tree)
        done_now = 0
        for n in T.work_queue(tree):
            if self.pause.is_set():
                tree["project_meta"]["status"] = "paused"
                self.save(tree)
                return {"ok": True, "paused": True, "counts": T.counts(tree)}
            if self.stop_after is not None and done_now >= self.stop_after:
                return {"ok": True, "interrupted": True, "counts": T.counts(tree)}
            self.build_part(tree, n)
            done_now += 1
        c = T.counts(tree)
        left = [n for n in tree["nodes"] if T.is_leaf(n) and n.get("is_unique") and n.get("status") != "done"]
        tree["project_meta"]["status"] = "assembling" if not left else "failed"
        self.save(tree)
        return {"ok": not left, "counts": c, "failed": [n["id"] for n in left]}

    # ------------------------------------------------------------ 4) montajcı
    def assemble(self, force_place: bool = False) -> dict:
        tree = self.load()
        if tree["project_meta"].get("mode") in ("free", "modular", "staged"):  # serbest tasarımda yerleşimi programın kendisi verir
            step = tree["project_meta"].get("assembly_step")
            return {"ok": bool(step and os.path.exists(step)), "step": step,
                    **({} if step else {"error": "Montaj henüz üretilmedi: Devam et"})}
        missing = [n["id"] for n in tree["nodes"] if T.is_leaf(n) and not T.step_of(tree, n)]
        if len(missing) == sum(1 for n in tree["nodes"] if T.is_leaf(n)):
            return {"ok": False, "error": "Henüz hiçbir parça modellenmedi"}
        for n in tree["nodes"]:  # parça türüne göre renk (montaj STEP'inde ve SolidWorks'te aynı)
            if T.is_leaf(n):
                n["color"] = T.color_of(n)
                n["category"] = T.category(n)
        if self.python is None:
            return {"ok": False, "error": "Modelleme ortamı (CadQuery) kurulu değil"}
        bounds = None
        if self.llm is not None and (force_place or not tree["project_meta"].get("placed")):
            try:  # gerçek ölçülerle her kopyaya dünya konumu (kutu -> konum/dönüş matrisi), denetle, düzelttir
                self._log("Yerleşim: parçaların montajdaki yerleri hesaplanıyor")
                bounds = placement.local_bounds(tree, self.python, worker_script("step_bounds.py"))
                pr = placement.place(tree, self.place_llm or self.llm, bounds, self._log)
                for x in pr.get("notes") or []:
                    self._log("Yerleşim: " + x)
                if pr.get("ok"):
                    tree["project_meta"]["placement_issues"] = pr.get("issues") or []
                    self.save(tree)
            except Exception as e:  # noqa: BLE001
                self._log(f"Yerleşim hesaplanamadı: {e}")
        try:  # boşlukta kalan parçaları gövdeye oturt: montaj tek bütün olsun
            if bounds is None:
                bounds = placement.local_bounds(tree, self.python, worker_script("step_bounds.py"))
            moves = layout.settle(tree, bounds=bounds)
        except Exception as e:  # noqa: BLE001
            moves = []
            self._log(f"Yerleşim denetimi atlandı: {e}")
        for mv in moves:
            self._log("Yerleşim: " + mv)
        if moves:
            tree["project_meta"]["layout_moves"] = moves
        tree["project_meta"]["status"] = "assembling"
        self.save(tree)
        try:
            p = subprocess.run([str(self.python), "-I", str(worker_script("colony_assemble.py")), str(self.path), str(self.dir)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=max(300, self.timeout * 5),
                               env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": "montaj zaman aşımı"}
        line = next((ln for ln in p.stdout.splitlines() if ln.startswith("@@JSON")), None)
        res = json.loads(line[6:]) if line else {"ok": False, "error": (p.stderr or p.stdout)[-600:]}
        tree = self.load()
        if res.get("ok"):
            tree["project_meta"].update({"status": "completed", "assembly_step": res["step"], "assembly_bbox_mm": res["bbox_mm"],
                                         "assembly_missing": missing})
            res["missing"] = missing
            self._log(f"✓ Montaj: {res['step']}" + (f" (eksik {len(missing)} parça: {', '.join(missing[:8])})" if missing else ""))
        else:
            tree["project_meta"]["status"] = "assembling"
            tree["project_meta"]["last_error"] = res.get("error", "")
        self.save(tree)
        return res

    def run(self, prompt: str = "", name: str = "") -> dict:
        """Uçtan uca: plan (yoksa) -> parçalar -> montaj."""
        if not self.path.exists() or _needs_plan(self.load()):
            self.plan(prompt, name)
            if self.pause.is_set() or self.load()["project_meta"].get("status") == "paused":
                return {"ok": True, "paused": True, "counts": T.counts(self.load())}
        res = self.build()
        if not res.get("ok") or res.get("paused") or res.get("interrupted"):
            return res
        return {**res, "assembly": self.assemble()}


def _needs_plan(tree: dict) -> bool:
    """Plan yarıda kaldı mı: açılmamış alt montaj ya da adım adım tasarımda yerleşmemiş parça."""
    return any(n["type"] == "sub_assembly" and not n.get("expanded") for n in tree["nodes"]) or any(
        T.is_leaf(n) and (n.get("spec") or {}).get("design") == "pending" for n in tree["nodes"])


def resume_project(tree_path: str | Path, llm: LLM | None = None, emit: Emit | None = None,
                   place_llm: LLM | None = None, detail_llm: LLM | None = None, **kw) -> dict:
    """Kaldığı yerden devam: done parçalara dokunulmaz, yalnız pending/failed (<3 deneme) ve yarıda kalanlar işlenir."""
    eng = ColonyEngine(Path(tree_path).parent, llm=llm, emit=emit, **kw)
    eng.place_llm = place_llm
    eng.detail_llm = detail_llm
    if _needs_plan(eng.load()):  # yarıda kalan plan ya da adım adım tasarım kaldığı parçadan sürer
        eng.plan()
        if eng.pause.is_set() or eng.load()["project_meta"].get("status") == "paused":
            return {"ok": True, "paused": True, "counts": T.counts(eng.load())}
    res = eng.build()
    if res.get("ok") and not res.get("paused") and not res.get("interrupted"):
        res["assembly"] = eng.assemble()
    return res


def retry_node(tree_path: str | Path, nid: str) -> dict:
    """Arayüzdeki 'Tekrar dene': deneme sayısını sıfırlar, parçayı kuyruğa geri koyar."""
    tree = T.load(tree_path)
    n = T.node(tree, nid)
    if n is None or not T.is_leaf(n):
        return {"ok": False, "error": "parça bulunamadı"}
    n.update({"status": "pending", "retry_count": 0, "last_error": ""})
    if tree["project_meta"].get("status") in ("failed", "completed"):
        tree["project_meta"]["status"] = "building"
    T.save(tree, tree_path)
    return {"ok": True}


def lmstudio_llm(tier: str | None = None, role: str = "assembly") -> LLM:
    """Uygulamanın yerel modeli (ya da ayarlıysa bulut). Her çağrı temiz bir oturumdur: geçmiş taşınmaz.
    role: LM Studio'da hangi ajan profilinin modeli/ayarı kullanılacak (montaj, araştırma...)."""
    from .. import lmstudio

    def call(messages: list[dict], max_tokens: int) -> str:
        r = lmstudio.chat(role, messages, temperature=0.1, max_tokens=max_tokens, tier=tier)
        txt = r.choices[0].message.content or ""
        import re
        return re.sub(r"<think>.*?</think>", "", txt, flags=re.S)
    return call


def detail_llm() -> LLM:
    """Adım adım tasarımda parça ayrıntısı. LM Studio'da model yüklüyse yerel model (karma kullanım: planı bulut,
    çok sayıdaki parça adımını yerel model yapar; bulut kotası korunur). colony.detail_local=false ile kapatılır."""
    from .. import config, lmstudio
    if config.get("colony.detail_local", True) and lmstudio.server_up():
        return lmstudio_llm()
    return lmstudio_llm("smart")


def new_project_dir(name: str) -> Path:
    base = projects_root() / T.slug(name)
    d, i = base, 2
    while (d / "project_tree.json").exists():
        d = base.with_name(f"{base.name}_{i}")
        i += 1
    d.mkdir(parents=True, exist_ok=True)
    return d


def list_projects() -> list[dict]:
    out = []
    root = projects_root()
    for p in sorted(root.glob("*/project_tree.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            t = T.load(p)
        except (OSError, ValueError):
            continue
        out.append({"slug": p.parent.name, "name": t["project_meta"].get("name"), "status": t["project_meta"].get("status"),
                    "updated": t["project_meta"].get("updated"), "counts": T.counts(t)})
    return out

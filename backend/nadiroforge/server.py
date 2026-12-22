"""FastAPI + WebSocket sunucusu (localhost:8765). Task Pane'deki WebView2 arayüzü buraya bağlanır."""
from __future__ import annotations

import asyncio
import re
import json
import logging
import os
import shutil
import threading
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import __version__, batch_ui, config, lmstudio, paths, skills, visual_verify, tool_cards
from .approvals import APPROVALS
from .agent import Agent
from .jobs import Jobs
from .sw_tools import BRIDGE, TOOL_SPECS

log = logging.getLogger("nadiroforge.server")



# --------------------------------------------------------------------------- olay yayını
class Hub:
    KEEP = ("user", "assistant", "tool_result", "error")

    def __init__(self):
        self.clients: set[WebSocket] = set()
        self.loop: asyncio.AbstractEventLoop | None = None
        self.history: list[dict] = []
        try:
            self.history = json.loads(self._file().read_text(encoding="utf-8"))[-200:]
        except Exception:  # noqa: BLE001
            pass

    @staticmethod
    def _file():
        return paths.OUTPUT_DIR() / "chat" / "history.json"

    def save(self):
        try:
            f = self._file()
            f.parent.mkdir(parents=True, exist_ok=True)
            keep = [e for e in self.history if e.get("type") in self.KEEP]
            f.write_text(json.dumps(keep[-200:], ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    def emit(self, ev: dict):
        ev.setdefault("ts", time.time())
        if ev.get("type") not in ("screenshot", "llm"):
            self.history = (self.history + [ev])[-200:]
            if ev.get("type") in ("assistant", "done", "error"):
                self.save()
        log.info("event %s", json.dumps({k: v for k, v in ev.items() if k != "png_base64"}, ensure_ascii=False)[:300])
        if self.loop is None:
            return
        for ws in list(self.clients):
            asyncio.run_coroutine_threadsafe(self._send(ws, ev), self.loop)

    async def _send(self, ws: WebSocket, ev: dict):
        try:
            await ws.send_json(ev)
        except Exception:
            self.clients.discard(ws)


HUB = Hub()
AGENT = Agent(HUB.emit)
JOBS = Jobs(HUB.emit)
JOBS.history_file = paths.data("jobs_history.json")
BRIDGE.on_log = lambda s: HUB.emit({"type": "log", "text": s})
BRIDGE.on_event = HUB.emit
lmstudio.OBSERVERS.append(HUB.emit)  # canlı durum çubuğu: her model çağrısının başı ve sonu


def _runtime_log():
    """logs/agent_runtime.log: araç çağrıları, üretilen kod, COM hataları (zaman damgalı)."""
    from logging.handlers import RotatingFileHandler
    lg = logging.getLogger("nadiroforge")
    if any(getattr(h, "_nf_runtime", False) for h in lg.handlers):
        return
    h = RotatingFileHandler(paths.LOG_DIR() / "agent_runtime.log", maxBytes=5_000_000, backupCount=3, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    h.setLevel(logging.INFO)
    h._nf_runtime = True  # type: ignore[attr-defined]
    lg.addHandler(h)
    if lg.level == logging.NOTSET or lg.level > logging.INFO:
        lg.setLevel(logging.INFO)


_runtime_log()


def _bg(fn, *a, **kw):
    threading.Thread(target=fn, args=a, kwargs=kw, daemon=True).start()


@asynccontextmanager
async def _lifespan(_app):
    HUB.loop = asyncio.get_running_loop()

    def _models():  # donanıma göre en güçlü yüklü modeli seç (arka planda; açılışı bekletmez)
        try:
            lmstudio.auto_configure(save=True)
        except Exception as e:  # noqa: BLE001
            log.warning("model seçimi: %s", e)
    threading.Thread(target=_models, daemon=True).start()

    def _rag():  # API dizini yoksa bu bilgisayarda kurulur (ilk açılış, arka planda)
        try:
            from . import rag
            rag.ensure_built_async(JOBS)
        except Exception as e:  # noqa: BLE001
            log.warning("API dizini: %s", e)
    threading.Thread(target=_rag, daemon=True).start()
    yield


app = FastAPI(title="SolidNadiro AI", version=__version__, lifespan=_lifespan)


@app.middleware("http")
async def _no_cache_ui(request, call_next):
    """Arayüz dosyaları önbelleğe alınmasın: güncellemeden sonra Task Pane eski arayüzü göstermesin."""
    resp = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/ui"):
        resp.headers["Cache-Control"] = "no-store, max-age=0"
    return resp


# --------------------------------------------------------------------------- UI
UI = paths.UI_DIR()
if UI.exists():
    app.mount("/ui", StaticFiles(directory=str(UI), html=True), name="ui")


@app.get("/")
def root():
    return RedirectResponse("/ui/")


# --------------------------------------------------------------------------- API
class ChatIn(BaseModel):
    message: str


class ToolIn(BaseModel):
    args: dict[str, Any] = {}


class ExportIn(BaseModel):
    output_dir: str | None = None
    formats: list[str] | None = None


class MacroIn(BaseModel):
    path: str | None = None
    kind: str = "vba"  # vba | cs | both


@app.get("/api/health")
def health():
    return {"ok": True, "version": __version__}


_HW: dict | None = None


def _hw() -> dict:
    global _HW
    if _HW is None:
        from . import hardware
        _HW = hardware.check()
    return _HW


@app.get("/api/hardware")
def hardware_info():
    return _hw()


@app.get("/api/status")
def status():
    return {
        "lmstudio": {"server": lmstudio.server_up(), "lms": bool(lmstudio.lms_path()),
                     "loaded": lmstudio.loaded_models() if lmstudio.server_up() else []},
        "models": {k: config.get(f"models.{k}") for k in ("coder", "vision")},
        "solidworks": BRIDGE.status(),
        "hardware": _hw(),
        "agent_busy": AGENT.lock.locked(),
    }


@app.get("/api/models")
def models():
    return lmstudio.auto_configure(save=True)


@app.post("/api/models")
def set_models(body: dict):
    cfg = config.load()
    for role in ("coder", "vision", "coder_big"):
        if body.get(role) is not None:
            cfg["models"][role] = body[role]
    config.save(cfg)
    return {"ok": True, "models": cfg["models"]}


@app.get("/api/lmstudio/profiles")
def lm_profiles():
    """Ajan başına LM Studio ayarları (boş alan = LM Studio'nun kendi ayarı, program dokunmaz)."""
    profs = config.get("lmstudio.profiles") or {}
    up = lmstudio.server_up()
    return {"agents": [{"role": r, "title": a["title"], "own": profs.get(r) or {},
                        "model": lmstudio.profile(r).get("model", ""), "from": lmstudio.profile(r).get("role")}
                       for r, a in lmstudio.AGENTS.items() if not a.get("hidden")],
            "loaded": lmstudio.loaded_info() if up else [], "server": up}


@app.post("/api/lmstudio/profiles/{role}")
def lm_profile_save(role: str, body: dict):
    if role not in lmstudio.AGENTS:
        return {"ok": False, "error": "Bilinmeyen ajan"}
    return {"ok": True, "profile": lmstudio.save_profile(role, body)}


@app.get("/api/agent/settings")
def agent_settings():
    return {"deep_thinking": bool(config.get("agent.deep_thinking", False)), "web_research": bool(config.get("research.enabled", True)),
            "visual_check": bool(config.get("photo.visual_check", False))}


@app.post("/api/agent/settings")
def set_agent_settings(body: dict):
    cfg = config.load()
    if "deep_thinking" in body:
        cfg["agent"]["deep_thinking"] = bool(body["deep_thinking"])
    if "web_research" in body:
        cfg.setdefault("research", {})["enabled"] = bool(body["web_research"])
    if "visual_check" in body:
        cfg.setdefault("photo", {})["visual_check"] = bool(body["visual_check"])
    config.save(cfg)
    return {"ok": True, "deep_thinking": bool(cfg["agent"].get("deep_thinking", True)),
            "visual_check": bool(cfg.get("photo", {}).get("visual_check", False))}


@app.get("/api/ai_source")
def ai_source():
    """Ajan sekmesindeki "şu an hangi model" yazısı."""
    from . import cloud
    c = cloud._cfg()
    loc = {r: (lmstudio.profile(r) or {}).get("model") or "" for r in ("coder", "vision")}
    return {"ok": True, "mode": cloud.mode(), "provider": c.get("provider") or "", "available": cloud.available(),
            "fast": c.get("model_fast") or "", "smart": c.get("model_smart") or "", "local": loc,
            "provider_name": (cloud.PROVIDERS.get(c.get("provider") or "") or {}).get("name", "")}


@app.get("/api/cloud")
def cloud_settings():
    from . import cloud
    return {**cloud.settings(), "providers": {k: v["name"] for k, v in cloud.PROVIDERS.items()}}


@app.post("/api/cloud")
def cloud_save(body: dict):
    from . import cloud
    try:
        return {"ok": True, **cloud.save(body)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}


@app.get("/api/cloud/models")
def cloud_models():
    """Kayıtlı anahtarla sağlayıcının sohbet modelleri (Ayarlar'da listeden seçmek için)."""
    from . import cloud
    try:
        return {"ok": True, "models": cloud.list_models()}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": cloud.friendly_error(e)[:300]}


@app.post("/api/cloud/models_for_key")
def cloud_models_for_key(body: dict):
    """Anahtar girilir girilmez (kaydetmeden) o anahtarın kullanabileceği modeller."""
    from . import cloud
    try:
        return {"ok": True, "models": cloud.models_for(body.get("provider") or "", body.get("api_key") or "",
                                                      body.get("base_url") or "")}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": cloud.friendly_error(e)[:300]}


@app.get("/api/antigravity")
def antigravity_status():
    from . import antigravity
    return antigravity.status()


@app.post("/api/antigravity/{action}")
def antigravity_action(action: str):
    from . import antigravity
    try:
        if action == "login":
            return antigravity.login()
        if action == "install":
            return antigravity.install()
        if action == "models":
            return {"ok": True, "models": antigravity.models(refresh=True)}
        if action == "test":
            return antigravity.test()
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)[:300]}
    return {"ok": False, "error": "Bilinmeyen işlem"}


@app.post("/api/ui-lang")
def ui_lang(body: dict):
    """Arayüz dili (tr/en): ajan özetleri de bu dilde yazılır."""
    lang = "en" if str((body or {}).get("lang")) == "en" else "tr"
    cfg = dict(config.load())
    cfg["ui_lang"] = lang
    config.save(cfg)
    return {"ok": True, "lang": lang}


@app.post("/api/cloud/probe")
def cloud_probe():
    """Anahtarın kullanabildiği modelleri dener, çalışanları yedek listesine yazar."""
    from . import cloud
    try:
        return {"ok": True, **cloud.probe_models()}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": cloud.friendly_error(e)[:300]}


@app.post("/api/cloud/test")
def cloud_test():
    from . import cloud
    try:
        return cloud.test()
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": cloud.friendly_error(e)[:400]}


@app.post("/api/lmstudio/start")
def lm_start():
    return {"ok": lmstudio.ensure_server()}


@app.post("/api/lmstudio/unload")
def lm_unload():
    lmstudio.VRAM.unload_all()
    return {"ok": True}


@app.post("/api/chat")
def chat(body: ChatIn):
    if AGENT.lock.locked():
        return JSONResponse({"ok": False, "error": "Ajan meşgul"}, status_code=409)
    HUB.emit({"type": "user", "text": body.message})
    _bg(AGENT.run_text, body.message)
    return {"ok": True, "started": True}


# --------------------------------------------------------------------------- render stüdyosu
@app.get("/api/render/options")
def render_options():
    from .render_studio import blender, materials, studio
    return {**studio.options(), "blender": blender.status(), "materials": materials.catalog()}


@app.get("/api/render/parts")
def render_parts():
    """Etkin modelin parçaları/gövdeleri ya da montaj bileşenleri, otomatik seçilen malzemeyle."""
    from .render_studio import export, materials
    try:
        r = export.list_owners(BRIDGE)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e), "items": []}
    for it in r["items"]:
        pid, color, why = materials.auto_preset(it.get("look"), it.get("material", ""))
        it["auto"] = {"preset": pid, "color": color or materials.PRESETS[pid][2], "why": why}
        it.pop("look", None)
    return {"ok": True, **r}


@app.get("/api/render/selected")
def render_selected():
    from .render_studio import export
    try:
        return {"ok": True, **export.selected_owner(BRIDGE)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e), "id": None}


@app.post("/api/render/blender/download")
def render_blender_download():
    from .render_studio import blender
    if blender.find() and not blender.hdri_missing():
        return {"ok": True, "already": True, **blender.status()}
    running = [j for j in JOBS.list() if j["source"] == "blender" and j["status"] == "running"]
    if running:
        return {"ok": True, "job": running[0]}
    title = "Işık haritaları indiriliyor" if blender.find() else "Blender indiriliyor"
    return {"ok": True, "job": JOBS.start(title, lambda p: blender.download(p), "blender", progress=True)}


@app.post("/api/render")
def render_start(body: dict):
    from .render_studio import studio
    running = [j for j in JOBS.list() if j["source"] == "render" and j["status"] == "running"]
    if running:
        return JSONResponse({"ok": False, "error": "Bir render zaten sürüyor"}, status_code=409)
    opts = {k: body.get(k) for k in ("angle", "lens", "env", "quality", "aspect", "transparent", "dof", "floor",
                                     "keep_frame")}
    if isinstance(body.get("angles"), list):
        opts["angles"] = [str(a) for a in body["angles"]][:12]
    if isinstance(body.get("materials"), dict):
        opts["materials"] = body["materials"]
    job = JOBS.start("Render", lambda p: studio.render(BRIDGE, opts, p, free_vram=lmstudio.VRAM.release_own),
                     "render", progress=True)
    return {"ok": True, "job": job}


@app.get("/api/render/gallery")
def render_gallery():
    from .render_studio import studio
    return {"items": studio.gallery()}


@app.post("/api/photo/pdf")
async def photo_pdf(file: UploadFile = File(...)):
    """PDF teknik resim: sayfa sayısı döner, sayfalar /api/photo/pdf/{id}/{sayfa} ile görsel olarak alınır."""
    from . import pdf_pages
    try:
        return {"ok": True, **await asyncio.to_thread(pdf_pages.add, await file.read())}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)[:200]}


@app.get("/api/photo/pdf/{pid}/{page}")
def photo_pdf_page(pid: str, page: int, size: int = 3600):
    from . import pdf_pages
    try:
        return Response(pdf_pages.render(pid, page, size), media_type="image/png")
    except (FileNotFoundError, ValueError) as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=404)


@app.post("/api/photo/preview")
async def photo_preview(file: UploadFile = File(...), overrides: str = Form("")):
    """Kurmadan önce: bulunan görünüşler, okunan ölçüler ve uyarılar (görsel model çağrılmaz).
    overrides: Gelişmiş modda kullanıcının kutuları ve elle eklediği ölçüler (JSON)."""
    data = await file.read()
    try:
        ov = json.loads(overrides) if overrides else None
    except ValueError:
        ov = None
    try:
        return await asyncio.to_thread(visual_verify.preview, data, ov if isinstance(ov, dict) else None)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}


@app.post("/api/photo")
async def photo(file: UploadFile = File(...), hint: str = Form(""), overrides: str = Form("")):
    if AGENT.lock.locked():
        return JSONResponse({"ok": False, "error": "Ajan meşgul"}, status_code=409)
    data = await file.read()
    HUB.emit({"type": "user", "text": f"📷 {file.filename} {hint}".strip()})
    try:
        ov = json.loads(overrides) if overrides else None
    except ValueError:
        ov = None
    _bg(AGENT.run_photo, data, file.content_type or "image/png", hint, ov if isinstance(ov, dict) else None)
    return {"ok": True, "started": True}


def step_prefer(note: str) -> str:
    """Kullanıcının STEP ile yazdığı nottan istenen kurulum türü (yoksa otomatik)."""
    t = (note or "").lower()
    for key, words in (("featureworks", ("featureworks", "yüz tanı", "yuz tani")), ("sheet", ("sac", "büküm", "bukum")),
                       ("profile", ("profil", "kaynak", "weldment", "structure", "yapısal")),
                       ("turned", ("torna", "döndür", "dondur", "revolve")), ("extrude", ("ekstrüzyon", "uzat", "extrude"))):
        if any(w in t for w in words):
            return key
    return "auto"


@app.post("/api/import")
async def import_cad(file: UploadFile = File(...), note: str = Form("")):
    """STEP/IGES/Parasolid yükle -> SolidWorks'te aç (düz içe aktarma)."""
    if AGENT.lock.locked():
        return JSONResponse({"ok": False, "error": "Ajan meşgul"}, status_code=409)
    name = Path(file.filename or "model.step").name
    if Path(name).suffix.lower() not in (".step", ".stp", ".igs", ".iges", ".x_t", ".x_b"):
        return JSONResponse({"ok": False, "error": "Desteklenen: STEP, IGES, Parasolid"}, status_code=400)
    dest = paths.OUTPUT_DIR() / "import"
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / name
    target.write_bytes(await file.read())
    HUB.emit({"type": "user", "text": f"📦 {name} içe aktarılıyor"})
    _bg(AGENT.run_plan, [("import_step", {"file_path": str(target), "recognize": False, "parametrize": False})],
        f"İçe aktarma: {name}")
    return {"ok": True, "started": True, "path": str(target)}


@app.post("/api/cancel")
def cancel():
    AGENT.cancel.set()
    from .sw_skilltools import BATCH_CANCEL
    BATCH_CANCEL.set()
    return {"ok": True}


@app.get("/api/tools")
def tools():
    return TOOL_SPECS


@app.post("/api/tool/{name}")
def tool(name: str, body: ToolIn):
    return BRIDGE.run_tool(name, body.args)


# --------------------------------------------------------------------------- Araç kartları + işler
@app.get("/api/cards/catalog")
def cards_catalog():
    return {"ok": True, **tool_cards.catalog(TOOL_SPECS)}


@app.post("/api/cards/run/{cid}")
def cards_run(cid: str, body: ToolIn):
    """Kartı çalıştırır: kartın hazır değerleri + formdaki değerler -> aynı ajan aracı (arka planda iş)."""
    c = tool_cards.CARDS.get(cid)
    if c is None:
        return JSONResponse({"ok": False, "error": f"Bilinmeyen kart: {cid}"}, status_code=404)
    args = {**c["defaults"], **{k: v for k, v in body.args.items() if v not in ("", None)}}
    job = JOBS.start(c["title"], lambda: BRIDGE.run_tool(c["tool"], args), source=cid)
    return {"ok": True, "job": job}


# --------------------------------------------------------------------------- toplu araç pencereleri
CANCEL: dict[str, threading.Event] = {}
OPENABLE: set[str] = set()  # kullanıcının seçtiği çıktı klasörleri de Gezgin'de açılabilsin


# ---------------------------------------------------------------- Koloni (büyük montaj) modu
COLONY: dict[str, object] = {}  # slug -> çalışan ColonyEngine


def _colony_dir(slug: str):
    from .colony_builder import engine as CE
    from .colony_builder import tree as CT
    d = CE.projects_root() / CT.slug(slug)
    if not (d / "project_tree.json").exists():
        raise HTTPException(404, "Proje bulunamadı")
    return d


def _colony_start(slug: str, d, fn_name: str, prompt: str = "", name: str = "", demo: bool = False,
                  mode: str = "", engine: str = ""):
    from .colony_builder import ColonyEngine, lmstudio_llm
    from .colony_builder.examples import FakeLLM
    if slug in COLONY:
        return {"ok": False, "error": "Bu proje zaten çalışıyor"}
    if not mode and (d / "project_tree.json").exists():
        from .colony_builder import tree as CT
        meta = CT.load(d / "project_tree.json")["project_meta"]
        mode, engine = meta.get("mode", ""), engine or meta.get("engine", "")
    if mode in ("free", "modular", "staged") and not demo:
        return _free_start(slug, d, fn_name, prompt, name, engine or "cadquery", mode=mode)
    eng = ColonyEngine(d, llm=FakeLLM() if demo else lmstudio_llm("smart"), emit=HUB.emit)  # bulut seçiliyse planı güçlü model yapar, yoksa yerel
    if not demo:
        eng.place_llm = lmstudio_llm("smart")  # yerleşim aritmetiği: bulut ayarlıysa güçlü model
        from .colony_builder.engine import detail_llm
        eng.detail_llm = detail_llm()
    COLONY[slug] = eng

    def run(_p=None):
        try:
            if fn_name == "run":
                return eng.run(prompt, name)
            if fn_name in ("assemble", "place"):
                return eng.assemble(force_place=fn_name == "place")
            if fn_name == "solidworks":
                from .colony_builder import tree as CT
                from .colony_builder.sw_bridge import build_in_solidworks
                if not CT.load(eng.path)["project_meta"].get("placed"):
                    eng.assemble()  # önce yerleşim + montaj STEP'i
                return build_in_solidworks(BRIDGE, eng.path)
            from .colony_builder import resume_project
            return resume_project(eng.path, llm=eng.llm, emit=HUB.emit, place_llm=eng.place_llm,
                                  detail_llm=eng.detail_llm)
        finally:
            COLONY.pop(slug, None)
            HUB.emit({"type": "colony", "project": slug, "running": False})
    titles = {"run": "Büyük montaj", "resume": "Büyük montaj (devam)", "assemble": "Montaj birleştirme",
              "solidworks": "SolidWorks'e aktarım", "place": "Montaj yerleşimi"}
    job = JOBS.start(titles.get(fn_name, "Koloni"), run, source="colony")
    return {"ok": True, "slug": slug, "job": job}


def _free_start(slug: str, d, fn_name: str, prompt: str, name: str, engine: str, mode: str = "free"):
    """Serbest tasarım: model ürünü kurallar içinde kendisi kurgular; program denetler, düzeltir."""
    from .colony_builder import ColonyEngine, lmstudio_llm
    from .colony_builder import free_design as FD
    from .colony_builder import tree as CT
    from .colony_builder.engine import cad_python, worker_script
    if not (d / "project_tree.json").exists():  # arayüz projeyi hemen görsün
        FD.write_tree(d, {"name": name or prompt[:40], "slug": slug, "prompt": prompt, "mode": mode,
                          "engine": engine, "status": "planning", "created": CT.now()}, {"parts": []})
    eng = ColonyEngine(d, llm=lmstudio_llm("smart"), emit=HUB.emit)
    COLONY[slug] = eng
    log = eng._log

    def run(_p=None):
        try:
            tp = d / "project_tree.json"
            meta = CT.load(tp)["project_meta"] if tp.exists() else {}
            res: dict = {"ok": True}
            if fn_name in ("run", "resume") or not meta.get("assembly_step"):
                from .colony_builder import modular_design as MD
                from .colony_builder import staged_design as SD
                designer = {"modular": MD.design, "staged": SD.design}.get(meta.get("mode") or mode, FD.design)
                if designer is SD.design:
                    eng.llm = lmstudio_llm("fast")  # küçük model için kuruldu; bulutta güçlü modelin günlük kotası harcanmaz
                res = designer(d, prompt or meta.get("prompt", ""), eng.llm, cad_python(), worker_script("free_asm.py"),
                                log, name=name or meta.get("name", ""), research_llm=lmstudio_llm("fast", role="research"),
                                engine=engine, should_stop=eng.pause.is_set,
                                rounds=int(config.get("colony.free_rounds", 4)) if designer is FD.design
                                else int(config.get("colony.modular_rounds", 3)))
                eng.emit({"type": "colony", "project": slug, "status": CT.load(tp)["project_meta"].get("status")})
            want_sw = fn_name == "solidworks" or (fn_name in ("run", "resume") and engine == "solidworks")
            if want_sw and CT.load(tp)["project_meta"].get("assembly_step"):
                from .colony_builder.sw_bridge import build_in_solidworks
                nat = None
                if (engine or CT.load(tp)["project_meta"].get("engine")) == "solidworks":
                    from .colony_builder.sw_native import native_parts
                    log("🛠 Parçalar SolidWorks'te özellik özellik kuruluyor (eskiz, ekstrüzyon, kesim, döndürme)")
                    try:
                        nat = native_parts(BRIDGE, tp, eng.llm, log, cad_python(), worker_script("step_info.py"),
                                           should_stop=eng.pause.is_set)
                    except Exception as e:  # noqa: BLE001
                        log(f"⚠ Özellikle kurulum yapılamadı ({str(e)[:200]}); parçalar içe aktarılacak")
                log("🛠 SolidWorks'te montaj kuruluyor (sabitlenmiş bileşenler, Parasolid kopyası)")
                sw = build_in_solidworks(BRIDGE, tp, parasolid=True)
                t = CT.load(tp)
                t["project_meta"]["sw_assembly"] = sw.get("assembly")
                t["project_meta"]["parasolid"] = sw.get("parasolid")
                if nat is not None:
                    t["project_meta"]["sw_native"] = nat
                CT.save(t, tp)
                for e in sw.get("errors") or []:
                    log("SolidWorks: " + e)
                return {**res, "solidworks": sw}
            if fn_name in ("assemble", "place"):
                return eng.assemble()
            return {k: v for k, v in res.items() if k != "tree"}
        finally:
            COLONY.pop(slug, None)
            HUB.emit({"type": "colony", "project": slug, "running": False})
    titles = {"run": "Aşamalı montaj tasarımı" if mode == "staged" else "Alt montajlı tasarım" if mode == "modular" else "Serbest montaj tasarımı", "resume": "Serbest montaj (devam)", "solidworks": "SolidWorks montajı",
              "assemble": "Montaj STEP'i", "place": "Montaj STEP'i"}
    job = JOBS.start(titles.get(fn_name, "Serbest montaj"), run, source="colony")
    return {"ok": True, "slug": slug, "job": job}


@app.get("/api/cad_env")
def cad_env_status():
    from . import cad_env
    running = [j for j in JOBS.list() if j["source"] == "cad_env" and j["status"] == "running"]
    return {"ok": True, **cad_env.status(), "job": running[0] if running else None}


@app.post("/api/cad_env/install")
def cad_env_install():
    from . import cad_env
    if cad_env.installed():
        return {"ok": True, "already": True}
    running = [j for j in JOBS.list() if j["source"] == "cad_env" and j["status"] == "running"]
    if running:
        return {"ok": True, "job": running[0]}
    return {"ok": True, "job": JOBS.start("Modelleme ortamı kuruluyor (CadQuery)", cad_env.install, "cad_env", progress=True)}


@app.get("/api/colony/projects")
def colony_projects():
    from .colony_builder import list_projects
    return {"ok": True, "projects": list_projects(), "running": list(COLONY)}


@app.post("/api/colony/parts")
async def colony_parts(files: list[UploadFile] = File(...)):
    """Kullanıcının kendi STEP parçaları: tek tek parçalara ayrılır ve ölçülür; tasarımda aynen kullanılır."""
    from . import cad_env
    from .colony_builder import free_design as FD
    from .colony_builder.engine import cad_python, worker_script
    if not cad_env.installed():
        return {"ok": False, "need_env": True, "error": "Önce modelleme ortamını indirin"}
    pid = uuid.uuid4().hex[:12]
    d = paths.OUTPUT_DIR() / "import" / f"parcalar_{pid}"
    raw = d / "kaynak"
    raw.mkdir(parents=True, exist_ok=True)
    srcs = []
    for i, f in enumerate(files):
        name = Path(f.filename or "parca.step").name
        if Path(name).suffix.lower() not in (".step", ".stp"):
            return {"ok": False, "error": f"Yalnız STEP eklenebilir: {name}"}
        t = raw / f"{i:02d}_{name}"
        t.write_bytes(await f.read())
        srcs.append(t)
    res = await asyncio.to_thread(FD.split_parts, cad_python(), worker_script("part_split.py"), d, srcs)
    if not res.get("ok"):
        return {"ok": False, "error": "STEP okunamadı: " + str(res.get("error"))[:300]}
    return {"ok": True, "id": pid, "parts": res["parts"]}


@app.post("/api/colony/new")
def colony_new(body: dict):
    from . import cad_env
    from .colony_builder import new_project_dir
    if not cad_env.installed():
        return {"ok": False, "need_env": True, "error": "Önce modelleme ortamını indirin"}
    prompt = str(body.get("prompt") or "").strip()
    demo = bool(body.get("demo"))
    if demo:
        from .colony_builder.examples import PROMPT
        prompt = PROMPT
    if not prompt:
        return {"ok": False, "error": "Ürünü tarif edin"}
    name = str(body.get("name") or "").strip() or (prompt[:40] if not demo else "Örnek rulmanlı yatak")
    pid = str(body.get("parts") or "")
    src = paths.OUTPUT_DIR() / "import" / f"parcalar_{pid}"
    if pid and not (re.fullmatch(r"[0-9a-f]{12}", pid) and (src / "parcalar.json").exists()):
        return {"ok": False, "error": "Eklenen parçalar bulunamadı; STEP'leri yeniden ekleyin"}
    d = new_project_dir(name)
    if pid:
        shutil.copytree(src, d / "cots_step", ignore=shutil.ignore_patterns("kaynak"), dirs_exist_ok=True)
    want = body.get("mode", "free")
    mode = "steps" if demo else ("staged" if want == "staged" else "modular" if want in ("modular", "steps") else "free")
    engine = "solidworks" if body.get("engine") == "solidworks" else "cadquery"
    return _colony_start(d.name, d, "run", prompt, name, demo, mode=mode, engine=engine)


@app.get("/api/colony/{slug}")
def colony_get(slug: str):
    from .colony_builder import tree as CT
    d = _colony_dir(slug)
    t = CT.load(d / "project_tree.json")
    return {"ok": True, "slug": d.name, "meta": t["project_meta"], "skeleton": t.get("master_skeleton", {}),
            "counts": CT.counts(t), "outline": CT.outline(t), "running": d.name in COLONY,
            "paused": bool(COLONY.get(d.name) and COLONY[d.name].pause.is_set())}


@app.post("/api/colony/{slug}/{action}")
def colony_action(slug: str, action: str, body: dict | None = None):
    from .colony_builder import retry_node
    d = _colony_dir(slug)
    body = body or {}
    if action == "pause":
        eng = COLONY.get(d.name)
        if eng is None:
            return {"ok": False, "error": "Çalışan iş yok"}
        eng.pause.set()
        return {"ok": True}
    if action == "retry":
        return retry_node(d / "project_tree.json", str(body.get("node") or ""))
    if action == "open":
        from .colony_builder import tree as CT
        meta = CT.load(d / "project_tree.json")["project_meta"]
        target = meta.get("assembly_step") or str(d)
        os.startfile(target if os.path.exists(target) else str(d))  # noqa: S606 - yerel dosya
        return {"ok": True}
    if action in ("resume", "assemble", "solidworks", "place"):
        from .colony_builder import tree as CT
        demo = CT.load(d / "project_tree.json")["project_meta"].get("demo", False) or bool(body.get("demo"))
        return _colony_start(d.name, d, action, demo=demo)
    raise HTTPException(404, "Bilinmeyen işlem")


# ---------------------------------------------------------------- dosya dizini ve arama
@app.get("/api/files/search")
def files_search(q: str = "", kind: str = ""):
    from . import file_index
    return file_index.search(q, kind)


@app.get("/api/files/roots")
def files_roots():
    from . import file_index
    return {"ok": True, "roots": file_index.roots()}


@app.post("/api/files/roots")
def files_set_roots(body: dict):
    from . import file_index
    return {"ok": True, "roots": file_index.set_roots([str(x) for x in body.get("roots") or []])}


@app.post("/api/files/index")
def files_build_index(body: dict | None = None):
    """Dizini günceller. body.props: parça/montajların özel özelliklerini ve malzemesini de oku (SolidWorks gerekir;
    yalnız değişen dosyalar okunur)."""
    from . import file_index
    running = [j for j in JOBS.list() if j["source"] == "file_index" and j["status"] == "running"]
    if running:
        return {"ok": True, "job": running[0]}
    with_props = bool((body or {}).get("props"))

    def run(progress):
        res = file_index.build(lambda f, t: progress(f * (0.3 if with_props else 1), t))
        if with_props:
            res.update(file_index.build_props(lambda p: BRIDGE.run_tool("read_props_file", {"path": p}),
                                              lambda f, t: progress(0.3 + 0.7 * f, t)))
        return res
    title = "Dosya dizini ve özellikler güncelleniyor" if with_props else "Dosya dizini güncelleniyor"
    return {"ok": True, "job": JOBS.start(title, run, "file_index", progress=True)}


@app.post("/api/files/open")
def files_open(body: dict):
    """Dizindeki bir dosyayı SolidWorks'te açar ya da Gezgin'de gösterir (yalnız dizinde olan dosyalar)."""
    import subprocess
    from . import file_index
    p = str(body.get("path") or "")
    data = file_index._load()
    if not data or p not in {f[0] for f in data.get("files", [])} or not os.path.exists(p):
        return {"ok": False, "error": "Dosya dizinde yok ya da taşınmış; dizini güncelleyin"}
    if body.get("reveal") or os.path.splitext(p)[1].lower() not in (".sldprt", ".sldasm", ".slddrw", ".step", ".stp"):
        subprocess.Popen(["explorer", "/select,", p])
        return {"ok": True}
    r = BRIDGE.run_tool("open_document", {"file_path": p})
    return {"ok": bool(r.get("ok", True)), "error": r.get("error", "")}


@app.get("/api/colors")
def colors_catalog():
    from . import colors
    return {"ok": True, **colors.catalog()}


@app.post("/api/pick")
async def pick(body: dict):
    """Windows klasör/dosya seçme penceresi. kind: folder | files."""
    kind = body.get("kind") if body.get("kind") in ("files", "file") else "folder"
    ext = str(body.get("ext") or "")
    if ext and not re.fullmatch(r"\.[A-Za-z0-9]{1,8}", ext):
        ext = ""
    try:
        got = await asyncio.to_thread(batch_ui.pick, kind, str(body.get("title") or ""), str(body.get("initial") or ""), ext)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"Seçme penceresi açılamadı: {e}"}
    return {"ok": True, "paths": got}


@app.post("/api/batch/scan")
async def batch_scan(body: dict):
    """Dosya/klasör yollarından SolidWorks dosya listesi. drawings=True: aynı adlı teknik resimler de eklenir."""
    paths_in = [str(p) for p in body.get("paths") or []]
    if body.get("drawings"):
        paths_in = batch_ui.with_drawings(paths_in)
    return await asyncio.to_thread(batch_ui.scan, paths_in, bool(body.get("recursive")))


@app.get("/api/batch/source/{src}")
def batch_source(src: str, drawings: bool = False):
    """SolidWorks'ten dosya listesi: open = açık belgeler, assembly = etkin montaj ve tüm bileşenleri."""
    qty: dict = {}
    if src == "open":
        r = BRIDGE.run_tool("list_open_documents", {})
        found = [d["path"] for d in r.get("documents", []) if d.get("path")]
        if r.get("ok") and not found:
            return {"ok": False, "error": "Kaydedilmiş açık belge yok"}
    elif src == "assembly":
        r = BRIDGE.run_tool("list_scope_files", {"scope": "assembly"})
        found = r.get("files", [])
        qty = {str(k).lower(): v for k, v in (r.get("counts") or {}).items()}
    else:
        return JSONResponse({"ok": False, "error": "Bilinmeyen kaynak"}, status_code=404)
    if not r.get("ok"):
        return r
    if drawings:
        found = batch_ui.with_drawings(found)
    res = batch_ui.scan(found)
    if src == "assembly":
        for f in res["files"]:
            if f["path"].lower() in qty:
                f["qty"] = qty[f["path"].lower()]
    return res


@app.post("/api/batch/convert")
def batch_convert(body: dict):
    """Toplu format dönüştürücü: dosya dosya ilerleyen iş; her satır `job_progress.row` ile canlı gelir."""
    files = [str(f) for f in body.get("files") or []]
    formats = [str(f) for f in body.get("formats") or []]
    if not files or not formats:
        return {"ok": False, "error": "Dosya ve biçim seçin"}
    out = str(body.get("output_dir") or "").strip()
    out_dir = Path(out) if out else paths.OUTPUT_DIR() / "export" / time.strftime("%Y%m%d_%H%M%S")
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        return {"ok": False, "error": f"Çıktı klasörü oluşturulamadı: {e}"}
    OPENABLE.add(str(out_dir.resolve()).lower())
    args = {"formats": formats, "output_dir": str(out_dir), "name_template": str(body.get("name_template") or "{name}"),
            "configs": "all" if body.get("configs") == "all" else "active", "by_format": bool(body.get("by_format")),
            "overwrite": bool(body.get("overwrite")), "sheet_metal_dxf": body.get("sheet_metal_dxf", True) is not False}
    cancel = threading.Event()

    listed = {f.lower() for f in files}
    taken: list[str] = []

    def one(path):
        drw = (Path(path).with_suffix(".SLDDRW").as_posix().lower() in {Path(f).as_posix().lower() for f in listed}
               and batch_ui.kind_of(path) != "drawing")
        r = BRIDGE.run_tool("convert_file", {"path": path, **args, "taken": list(taken), "drawing_in_list": drw})
        rows = r.get("rows") or [{"status": "error", "note": r.get("error") or "bilinmeyen hata"}]
        taken.extend(x["out"] for x in rows if x.get("status") == "ok" and x.get("out"))
        return rows

    def run(report):
        res = batch_ui.run_files(files, one, report, cancel, "Dönüştürülüyor")
        return {**res, "output_dir": str(out_dir)}
    job = JOBS.start(f"Format dönüştürme ({len(files)} dosya)", run, source="convert_window", progress=True,
                     rerun={"kind": "convert", "body": body})
    CANCEL[job["id"]] = cancel
    return {"ok": True, "job": job, "output_dir": str(out_dir)}


@app.post("/api/batch/expand")
def batch_expand(body: dict):
    """Montajları parçalarına açar (adetleriyle). Aynı parça birden çok montajda ise adetler toplanır."""
    qty: dict[str, int] = {}
    errors = []
    for a in [str(x) for x in body.get("paths") or []]:
        r = BRIDGE.run_tool("assembly_parts_file", {"path": a})
        if not r.get("ok"):
            errors.append(f"{Path(a).name}: {r.get('error')}")
            continue
        for it in r["parts"]:
            qty[it["path"]] = qty.get(it["path"], 0) + int(it["qty"])
    res = batch_ui.scan(list(qty))
    low = {k.lower(): v for k, v in qty.items()}
    for f in res["files"]:
        f["qty"] = low.get(f["path"].lower(), 1)
    return {**res, "errors": errors}


_SMART_RECENT: dict[str, float] = {}


@app.get("/api/smart_save/settings")
def smart_save_get():
    from . import smart_save
    return {"ok": True, "settings": smart_save.load()}


@app.post("/api/smart_save/settings")
def smart_save_set(body: dict):
    from . import smart_save
    return {"ok": True, "settings": smart_save.save(body.get("settings") or {})}


@app.post("/api/smart_save/run")
def smart_save_run(body: dict):
    """Etkin belgeye (ya da verilen dosyaya) gelişmiş kaydet uygular."""
    r = BRIDGE.run_tool("smart_save_file", {"path": str(body.get("path") or ""), "options": body.get("settings")})
    if r.get("path"):
        _SMART_RECENT[r["path"].lower()] = time.time()
    return {"ok": bool(r.get("ok")), "rows": r.get("rows") or [], "error": r.get("error", "")}


@app.post("/api/smart_save/hook")
def smart_save_hook(body: dict):
    """SolidWorks eklentisi her kayıttan sonra çağırır. Ayar kapalıysa hiçbir şey yapmaz; kendi kaydımızın
    tetiklediği ikinci bildirimi 15 sn içinde yok sayar. İş arka planda yürür, eklenti beklemez."""
    from . import smart_save
    cfg = smart_save.load()
    p = str(body.get("path") or "")
    if not cfg.get("auto") or not p or os.path.splitext(p)[1].lower() not in (".sldprt", ".sldasm"):
        return {"ok": True, "skipped": True}
    now = time.time()
    if now - _SMART_RECENT.get(p.lower(), 0) < 15:
        return {"ok": True, "skipped": True}
    _SMART_RECENT[p.lower()] = now

    def run():
        r = BRIDGE.run_tool("smart_save_file", {"path": p, "options": {**cfg, "hook": True}})
        _SMART_RECENT[p.lower()] = time.time()
        return {"ok": bool(r.get("ok")), "rows": r.get("rows") or []}
    return {"ok": True, "job": JOBS.start(f"Gelişmiş kaydet: {os.path.basename(p)}", run, "smart_save")}


@app.post("/api/bom/from_xlsx")
def bom_from_xlsx(body: dict):
    from . import bom_edit
    p = str(body.get("path") or "")
    if not p.lower().endswith(".xlsx") or not os.path.exists(p):
        return {"ok": False, "error": "Excel dosyası bulunamadı"}
    try:
        return {"ok": True, **bom_edit.read_xlsx(p)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"Excel okunamadı: {e}"}


@app.post("/api/bom/apply")
def bom_apply(body: dict):
    """Düzenlenen malzeme listesini parçalara yazar. body: original [{file, config, props}], edited [...]
    ya da doğrudan edits [...]. Değişen dosyalar sırayla açılır, yazılır, kaydedilir (iş olarak)."""
    from . import batch_ui, bom_edit
    edits = body.get("edits")
    if edits is None:
        edits = bom_edit.diff(list(body.get("original") or []), list(body.get("edited") or []))
    by_file = bom_edit.group_by_file([e for e in edits if os.path.exists(str(e.get("file") or ""))])
    if not by_file:
        return {"ok": True, "changed": 0, "message": "Değişiklik yok"}
    files = list(by_file)

    def run(report):
        def one(path):
            r = BRIDGE.run_tool("bom_write_file", {"path": path, "options": {"items": by_file[path]}})
            return r.get("rows") or [{"status": "error", "note": r.get("error") or "bilinmeyen hata"}]
        import threading
        return batch_ui.run_files(files, one, report, threading.Event(), "Yazılıyor")
    job = JOBS.start(f"Malzeme listesi geri yazılıyor ({len(files)} dosya)", run, "bom_apply", progress=True)
    return {"ok": True, "changed": sum(len(v) for v in by_file.values()), "files": len(files), "job": job}


@app.get("/api/batch/tasks/catalog")
def batch_tasks_catalog():
    from . import batch_tasks
    return {"ok": True, "tasks": batch_tasks.catalog_for_ui()}


@app.post("/api/batch/run/{wid}")
def batch_run(wid: str, body: dict):
    """Pencereli toplu araç (sac açınımı, sac raporu, ...): dosya dosya iş, satırlar canlı, sonunda rapor."""
    from . import batch_jobs
    if wid not in batch_jobs.WINDOWS:
        return JSONResponse({"ok": False, "error": "Bilinmeyen araç"}, status_code=404)
    files = [str(f) for f in body.get("files") or []]
    if not files:
        return {"ok": False, "error": "Dosya seçin"}
    if wid == "tasks":
        from . import batch_tasks
        errs = batch_tasks.validate(list((body.get("options") or {}).get("tasks") or []))
        if errs:
            return {"ok": False, "error": "; ".join(errs)}
    try:
        out_dir = batch_jobs.out_dir_for(wid, str(body.get("output_dir") or "").strip())
    except OSError as e:
        return {"ok": False, "error": f"Çıktı klasörü oluşturulamadı: {e}"}
    OPENABLE.add(str(out_dir.resolve()).lower())
    cancel = threading.Event()
    run = batch_jobs.make_runner(BRIDGE, wid, files, dict(body.get("options") or {}), dict(body.get("qty") or {}),
                                 out_dir, cancel)
    spec = batch_jobs.WINDOWS[wid]
    job = JOBS.start(f"{spec['title']} ({len(files)} dosya)", run, source="convert_window", progress=True,
                     rerun={"kind": "window", "wid": wid, "body": body})
    CANCEL[job["id"]] = cancel
    return {"ok": True, "job": job, "output_dir": str(out_dir)}


@app.get("/api/jobs/history")
def jobs_history():
    """Toplu işlem merkezi: şu an çalışanlar + kalıcı geçmiş (son 200 iş)."""
    running = [{k: j.get(k) for k in ("id", "title", "source", "status", "started", "progress", "text")}
               for j in JOBS.list() if j["status"] == "running"]
    hist = JOBS.history()
    for h in hist:
        h["can_rerun"] = bool(h.get("rerun"))
        h.pop("rerun", None)
        for k in ("report", "out_dir"):
            if h.get(k) and os.path.exists(h[k]):
                OPENABLE.add(str(Path(h[k]).resolve()).lower() if k == "out_dir" else str(Path(h[k]).resolve().parent).lower())
    return {"ok": True, "running": running, "history": hist, "cancellable": [j for j in CANCEL]}


@app.post("/api/jobs/rerun")
def jobs_rerun(body: dict):
    rec = next((h for h in JOBS.history() if h.get("id") == body.get("id") and h.get("started") == body.get("started")), None)
    if rec is None or not rec.get("rerun"):
        return {"ok": False, "error": "Bu iş yeniden çalıştırılamaz"}
    rr = rec["rerun"]
    if rr.get("kind") == "window":
        return batch_run(rr["wid"], dict(rr["body"]))
    if rr.get("kind") == "convert":
        return batch_convert(dict(rr["body"]))
    return {"ok": False, "error": "Bu iş yeniden çalıştırılamaz"}


@app.post("/api/jobs/{jid}/cancel")
def job_cancel(jid: str):
    ev = CANCEL.get(jid)
    if ev is None:
        return {"ok": False, "error": "Bu iş durdurulamaz"}
    ev.set()
    return {"ok": True}


@app.get("/api/jobs")
def jobs_list():
    return {"ok": True, "jobs": JOBS.list()}


@app.get("/api/jobs/{jid}")
def job_get(jid: str):
    j = JOBS.get(jid)
    return {"ok": True, "job": j} if j else JSONResponse({"ok": False, "error": "İş yok"}, status_code=404)


# --------------------------------------------------------------------------- Parametreler sekmesi
@app.get("/api/params")
def params():
    """Etkin belgenin ölçüleri, denklemleri, konfigürasyonları ve özel özellikleri (tek istekte)."""
    info = BRIDGE.run_tool("get_active_doc_info", {})
    if not info.get("ok"):
        return info
    out: dict[str, Any] = {"ok": True, "doc": info}
    for key, tool_name, field in (("dimensions", "list_dimensions", "dimensions"),
                                  ("equations", "list_equations", "equations"),
                                  ("configurations", "list_configurations", None),
                                  ("properties", "inspect_custom_properties", None)):
        r = BRIDGE.run_tool(tool_name, {})
        out[key] = (r.get(field) if field else r) if r.get("ok") else {"error": r.get("error")}
    return out


@app.post("/api/params/table/export")
def params_table_export(body: dict):
    """Konfigürasyon tablosunu Excel'e yazar (model klasörüne); insert=True: SolidWorks tasarım tablosu olarak ekler."""
    r = BRIDGE.run_tool("config_table_export", {"columns": body.get("columns") or None, "insert": bool(body.get("insert"))})
    if r.get("ok") and r.get("file"):
        OPENABLE.add(str(Path(r["file"]).resolve().parent).lower())
    return r


@app.post("/api/params/suggest_names")
def params_suggest_names(body: dict):
    """Bağlı olmayan ölçülere anlamlı değişken adı önerir; modele yazmaz (kullanıcı tabloda görüp onaylar)."""
    from . import param_names
    try:
        names = param_names.suggest(body.get("dimensions") or [], body.get("features") or [],
                                    set(body.get("taken") or []))
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"Ad önerisi alınamadı: {e}"}
    return {"ok": True, "names": names}


# --------------------------------------------------------------------------- onaylar (Faz 2)
@app.get("/api/approvals")
def approvals():
    return {"ok": True, "pending": APPROVALS.pending()}


@app.post("/api/approval/{pid}")
def approval(pid: str, body: dict):
    """body: {"approve": bool, "payload": {...düzenlenmiş değerler}} — iş arka planda çalışır, istek beklemez."""
    return APPROVALS.resolve(pid, bool(body.get("approve")), body.get("payload") or None)


# --------------------------------------------------------------------------- beceri kütüphanesi (Faz 3)
@app.get("/api/skills")
def skills_list():
    return {"ok": True, "dir": str(skills.skills_dir()),
            "skills": [{k: s.get(k) for k in ("id", "name", "description", "kind", "doc_types", "parameters",
                                              "success_count", "seed", "created_at")} for s in skills.load_all()]}


@app.post("/api/skills/save")
def skills_save(body: dict):
    offer = getattr(AGENT, "last_offer", None)
    if not offer:
        return JSONResponse({"ok": False, "error": "Kaydedilecek başarılı iş yok"}, status_code=400)
    dtype = None
    try:
        dtype = BRIDGE.run_tool("inspect_active_doc", {}).get("type")
    except Exception:  # noqa: BLE001
        pass
    try:
        s = skills.save_from_run(body.get("name") or offer["request"][:60], offer["request"], offer["calls"],
                                 body.get("description", ""), dtype if dtype in ("part", "assembly", "drawing") else None)
    except ValueError as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=400)
    AGENT.last_offer = None
    return {"ok": True, "skill": s}


@app.post("/api/skills/{sid}/run")
def skills_run(sid: str, body: dict):
    _bg(lambda: HUB.emit({"type": "tool_result", "name": "run_skill",
                          **(lambda r: {"ok": r.get("ok"), "result": r})(BRIDGE.run_tool("run_skill", {"skill_id": sid,
                                                                                                         "params": body.get("params") or {}}))}))
    return {"ok": True, "started": True}


@app.post("/api/skills/{sid}/batch")
def skills_batch(sid: str, body: dict):
    args = {"folder": body.get("folder", ""), "skill_id": sid, "recursive": bool(body.get("recursive")),
            "params": body.get("params") or {}, "save": bool(body.get("save"))}
    _bg(lambda: HUB.emit({"type": "tool_result", "name": "run_batch",
                          **(lambda r: {"ok": r.get("ok"), "result": r})(BRIDGE.run_tool("run_batch", args))}))
    return {"ok": True, "started": True}


@app.get("/api/skills/{sid}/export")
def skills_export(sid: str):
    from fastapi.responses import PlainTextResponse
    try:
        return PlainTextResponse(skills.export_py(sid), headers={"Content-Disposition": f'attachment; filename="{sid}.py"'})
    except KeyError:
        return JSONResponse({"ok": False, "error": "Beceri yok"}, status_code=404)


@app.delete("/api/skills/{sid}")
def skills_delete(sid: str):
    return {"ok": skills.delete(sid)}


@app.get("/api/health/model")
def model_health():
    return BRIDGE.run_tool("model_health", {})


@app.post("/api/undo")
def undo(steps: int = 1):
    try:
        return BRIDGE.undo(steps)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}


@app.post("/api/screenshot")
def screenshot(view: str = "isometric"):
    res = BRIDGE.run_tool("capture_viewport_screenshot", {"view": view})
    return res


@app.post("/api/verify")
def verify(body: ChatIn):
    """Ekran görüntüsü + vision modeli ile isteği doğrular."""
    shot = BRIDGE.run_tool("capture_viewport_screenshot", {"view": "isometric"})
    if not shot.get("ok"):
        return shot
    verdict = AGENT.vision_json(shot["png_base64"], "SolidWorks modeli şu isteğe uyuyor mu: \"" + body.message
                                + "\"? SADECE JSON: {\"match\": true/false, \"issues\": [], \"description\": \"\"}")
    return {"ok": True, "png_base64": shot["png_base64"], "verdict": verdict}


@app.post("/api/export")
def export(body: ExportIn):
    return BRIDGE.run_tool("export_bodies_step_dxf", body.model_dump(exclude_none=True))


@app.get("/api/macro")
def macro():
    return BRIDGE.recorder.render(prefer_previous=True) or {"vba": "", "cs": ""}


@app.post("/api/macro/save")
def macro_save(body: MacroIn):
    src = BRIDGE.recorder.render(prefer_previous=True)
    if not src:
        return {"ok": False, "error": "Kaydedilecek işlem yok"}
    base = Path(body.path) if body.path else paths.OUTPUT_DIR() / "macros" / time.strftime("nadiroforge_%Y%m%d_%H%M%S")
    base.parent.mkdir(parents=True, exist_ok=True)
    files = []
    if body.kind in ("vba", "both"):
        p = base.with_suffix(".swb"); p.write_text(src["vba"], encoding="cp1254", errors="replace"); files.append(str(p))
    if body.kind in ("cs", "both"):
        p = base.with_suffix(".cs"); p.write_text(src["cs"], encoding="utf-8"); files.append(str(p))
    return {"ok": True, "files": files,
            "note": ".swb, SolidWorks'te Araçlar > Makro > Çalıştır ile açılır; .swp'ye dönüştürmek için Makro Düzenle > Farklı Kaydet."}


@app.get("/api/rag")
def rag(q: str, k: int = 4):
    from .rag import RagEngine
    return RagEngine.instance().query(q, k)


@app.get("/api/history")
def history():
    return HUB.history


@app.delete("/api/history")
def clear_history():
    """Sohbet geçmişini (ekrandaki mesajlar + ajanın konuşma belleği) siler."""
    if AGENT.lock.locked():
        return JSONResponse({"ok": False, "error": "Ajan çalışırken silinemez"}, status_code=409)
    HUB.history = []
    HUB.save()
    AGENT.forget()
    return {"ok": True}


@app.post("/api/macro/run")
async def macro_run(file: UploadFile = File(...)):
    """Sohbete eklenen makro dosyasını (.swp/.swb/.bas) aktif SolidWorks oturumunda çalıştırır."""
    if AGENT.lock.locked():
        return JSONResponse({"ok": False, "error": "Ajan meşgul"}, status_code=409)
    name = Path(file.filename or "makro.swp").name
    if Path(name).suffix.lower() not in (".swp", ".swb", ".bas"):
        return JSONResponse({"ok": False, "error": "Desteklenen makrolar: .swp, .swb, .bas"}, status_code=400)
    dest = paths.OUTPUT_DIR() / "macros" / "user"
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / name
    target.write_bytes(await file.read())
    HUB.emit({"type": "user", "text": f"⚙ {name} makrosunu çalıştır"})
    _bg(AGENT.run_plan, [("run_macro_file", {"path": str(target)})], f"Makro: {name}")
    return {"ok": True, "started": True}


@app.get("/api/file")
def file(path: str):
    p = Path(path).resolve()
    if paths.OUTPUT_DIR().resolve() not in p.parents:
        return JSONResponse({"error": "izin yok"}, status_code=403)
    return FileResponse(p)


OPEN_EXT = {".pdf", ".dxf", ".dwg", ".step", ".stp", ".igs", ".iges", ".x_t", ".x_b", ".stl", ".3mf", ".obj",
            ".sldprt", ".sldasm", ".slddrw", ".edrw", ".eprt", ".easm", ".xlsx", ".xls", ".csv", ".txt", ".json",
            ".html", ".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".svg", ".webp", ".zip", ".swb", ".swp", ".cs"}


def _is_our_output(p: Path) -> bool:
    """Yalnız programın ürettiği çıktılar açılır: çıktı klasörü, kullanıcının seçtiği çıktı klasörleri ya da
    bir iş/araç sonucunda adı geçen yol (ör. modelin yanına kaydedilen teknik resim)."""
    out = paths.OUTPUT_DIR().resolve()
    if p == out or out in p.parents or any(str(x).lower() in OPENABLE for x in (p, *p.parents)):
        return True
    needle = json.dumps(str(p))[1:-1].lower()
    blob = json.dumps([j.get("result") for j in JOBS.list()] + HUB.history[-200:], ensure_ascii=False, default=str).lower()
    return needle in blob


@app.post("/api/open")
def open_path(body: dict):
    """Araç çıktısını açar. mode="folder" (varsayılan): Gezgin'de klasörü açıp dosyayı seçili gösterir.
    mode="file": dosyayı varsayılan programıyla açar (yalnız çıktı türleri; çalıştırılabilir dosya açılmaz)."""
    import subprocess
    p = Path(str(body.get("path") or "")).resolve()
    if not p.exists():
        return {"ok": False, "error": "Dosya bulunamadı (taşınmış ya da silinmiş olabilir)"}
    if not _is_our_output(p):
        return {"ok": False, "error": "izin yok"}
    if body.get("mode") == "file":
        if not p.is_file() or p.suffix.lower() not in OPEN_EXT:
            return {"ok": False, "error": "Bu dosya türü buradan açılmaz"}
        os.startfile(str(p))  # noqa: S606 - kullanıcının kendi çıktı dosyası
        return {"ok": True}
    subprocess.Popen(["explorer", "/select,", str(p)] if p.is_file() else ["explorer", str(p)])
    return {"ok": True}


@app.websocket("/ws")
async def ws(websocket: WebSocket):
    await websocket.accept()
    HUB.clients.add(websocket)
    await websocket.send_json({"type": "hello", "version": __version__,
                               "history": [e for e in HUB.history if e.get("type") in HUB.KEEP][-80:]})
    try:
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        HUB.clients.discard(websocket)

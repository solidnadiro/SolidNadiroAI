"""Render akışı: SolidWorks'ten aktar -> iş dosyası -> Blender (arka planda) -> PNG.

Kullanıcı hiçbir terim bilmeden seçer: açı (kart), lens (kart), ortam (kart), kalite (Hızlı/Normal/Yüksek).
Varsayılanlar tek tıkla iyi sonuç verir: ekrandaki açı, 50 mm, beyaz stüdyo, Normal kalite.
"""
from __future__ import annotations

import json
import logging
import re
import subprocess
import time
from pathlib import Path
from typing import Callable

from .. import paths
from . import blender, export, materials

log = logging.getLogger("nadiroforge.render")

# Açılar SolidWorks koordinatında (Y yukarı): izleyiciye doğru yön.
ANGLES = {
    "screen": {"title": "Ekrandaki açı", "desc": "SolidWorks'te nasıl çevirdiyseniz o açı"},
    "hero": {"title": "Ürün fotoğrafı", "desc": "Hafif yukarıdan, önden ve sağdan", "dir": (0.75, 0.42, 1.0)},
    "iso": {"title": "İzometrik", "desc": "Üç yüz eşit görünür", "dir": (1, 1, 1)},
    "iso_left": {"title": "Sol üst köşe", "desc": "Önden ve soldan, yukarıdan", "dir": (-1, 1, 1)},
    "iso_back": {"title": "Arka köşe", "desc": "Arkadan ve sağdan, yukarıdan", "dir": (1, 1, -1)},
    "low": {"title": "Alçak açı", "desc": "Aşağıdan, parçayı büyük gösterir", "dir": (0.8, 0.12, 1.0)},
    "front": {"title": "Ön", "desc": "Tam karşıdan", "dir": (0, 0, 1)},
    "right": {"title": "Sağ", "desc": "Sağ yandan", "dir": (1, 0, 0)},
    "left": {"title": "Sol", "desc": "Sol yandan", "dir": (-1, 0, 0)},
    "back": {"title": "Arka", "desc": "Arkadan", "dir": (0, 0, -1)},
    "top": {"title": "Üst", "desc": "Tepeden aşağı", "dir": (0, 1, 0), "up": (0, 0, -1)},
    "bottom": {"title": "Alt", "desc": "Alttan yukarı", "dir": (0, -1, 0), "up": (0, 0, 1)},
}
LENSES = {
    "wide": {"title": "Geniş", "mm": 24, "desc": "Yakın ve abartılı derinlik; büyük makineler, iç mekân"},
    "natural": {"title": "Doğal", "mm": 35, "desc": "Gözün gördüğüne yakın, hafif derinlik"},
    "normal": {"title": "Normal", "mm": 50, "desc": "Dengeli; çoğu parça için en iyisi"},
    "tele": {"title": "Yakın çekim", "mm": 85, "desc": "Bozulma yok, ürün kataloğu görünümü"},
    "ortho": {"title": "Teknik", "mm": 0, "desc": "Perspektifsiz: paralel çizgiler paralel kalır (ölçekli görünüş)"},
}
ENVS = {
    "studio": {"title": "Beyaz stüdyo", "desc": "Kesintisiz beyaz fon, softbox ışıklar; katalog ve teklif için"},
    "studio_grey": {"title": "Gri stüdyo", "desc": "Nötr gri fon; metal ve parlak boyada yansımayı öne çıkarır"},
    "showroom": {"title": "Karanlık vitrin", "desc": "Siyah parlak zemin, kenar ışıkları; sunum için"},
    "workshop": {"title": "Atölye", "desc": "Gerçek bir fabrika ortamı, ürün zeminde gölgesiyle"},
    "outdoor": {"title": "Açık hava", "desc": "Gün ışığı ve gökyüzü yansıması"},
}
QUALITY = {
    "fast": {"title": "Hızlı", "samples": 48, "long": 1280, "desc": "Birkaç saniye; açıyı denemek için"},
    "normal": {"title": "Normal", "samples": 192, "long": 1920, "desc": "Paylaşmaya hazır"},
    "high": {"title": "Yüksek", "samples": 768, "long": 3200, "desc": "Baskı ve katalog için, daha uzun sürer"},
}
ASPECTS = {"4:3": (4, 3), "16:9": (16, 9), "1:1": (1, 1), "3:4": (3, 4)}
DEFAULTS = {"angle": "screen", "lens": "normal", "env": "studio", "quality": "normal", "aspect": "4:3",
            "transparent": False, "dof": False, "floor": True}


def options() -> dict:
    return {"angles": ANGLES, "lenses": LENSES, "envs": ENVS, "quality": QUALITY, "aspects": list(ASPECTS),
            "defaults": DEFAULTS}


def build_camera(opts: dict, sw_camera: dict) -> dict:
    a = ANGLES.get(opts.get("angle"), ANGLES["screen"])
    if "dir" in a:
        toward = list(export.to_blender(a["dir"]))
        up = list(export.to_blender(a.get("up", (0, 1, 0))))
    else:
        toward, up = sw_camera["toward"], sw_camera["up"]
    lens = LENSES.get(opts.get("lens"), LENSES["normal"])
    cam = {"toward": toward, "up": up, "ortho": lens["mm"] == 0, "lens_mm": lens["mm"] or 50,
           "dof": bool(opts.get("dof"))}
    if "dir" not in a and sw_camera.get("frame") and opts.get("keep_frame", True):
        cam["frame"] = sw_camera["frame"]  # ekrandaki yakınlaştırma ve kaydırma birebir
    return cam


def materials_for(exp: dict, overrides: dict | None) -> tuple[dict, list[dict]]:
    """Her malzeme grubu için {preset, color} ve arayüz için sahip listesi (otomatik seçim + kullanıcı seçimi)."""
    ov = overrides or {}
    owners = {o["id"]: o for o in exp.get("owners") or []}
    out = {}
    for key, look in (exp.get("looks") or {}).items():
        oid = (exp.get("groups") or {}).get(key)
        own = owners.get(oid, {})
        pid, color, _why = materials.auto_preset(look, own.get("material", ""))
        user = ov.get(oid) or ov.get("file:" + str(own.get("file", "")).lower())
        out[key] = materials.resolve({"preset": pid, "color": color}, user)
    return out, list(owners.values())


def make_job(opts: dict, exp: dict, out_png: Path) -> dict:
    o = {**DEFAULTS, **{k: v for k, v in opts.items() if v not in (None, "")}}
    q = QUALITY.get(o["quality"], QUALITY["normal"])
    aw, ah = ASPECTS.get(o["aspect"], (4, 3))
    long = q["long"]
    w, h = (long, round(long * ah / aw)) if aw >= ah else (round(long * aw / ah), long)
    env = o["env"] if o["env"] in ENVS else "studio"
    mats, _ = materials_for(exp, o.get("materials"))
    return {"obj": exp["obj"], "materials": mats, "out": str(out_png), "width": w, "height": h,
            "samples": q["samples"], "env": env, "transparent": bool(o["transparent"]),
            "floor": bool(o["floor"]), "mesh": exp.get("mesh", "coarse"), "hdri_dir": str(blender.hdri_dir()),
            "camera": build_camera(o, exp["sw_camera"])}


_SAMPLE = re.compile(r"Sample (\d+)/(\d+)")


def run_blender(exe: Path, job_file: Path, progress: Callable[[float, str], None] | None = None,
                timeout: float = 3600) -> dict:
    say = progress or (lambda f, t: None)
    script = Path(__file__).with_name("scene_blender.py")
    cmd = [str(exe), "-b", "--factory-startup", "-noaudio", "-P", str(script), "--", str(job_file)]
    t0 = time.time()
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                            errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    device, tail, done = "", [], None
    assert proc.stdout is not None
    for line in proc.stdout:
        tail = (tail + [line.rstrip()])[-40:]
        if line.startswith("NF_DEVICE"):
            device = line.split()[1]
            say(0.08, "Sahne hazırlanıyor (" + ("ekran kartı" if device != "CPU" else "işlemci") + ")")
        elif line.startswith("NF_DONE"):
            done = line[8:].strip()
        elif (m := _SAMPLE.search(line)):
            a, b = int(m.group(1)), int(m.group(2))
            say(0.1 + 0.85 * a / max(b, 1), f"Render: {a}/{b}")
        if time.time() - t0 > timeout:
            proc.kill()
            raise RuntimeError("Render zaman aşımına uğradı")
    proc.wait()
    if proc.returncode != 0 or not done:
        err = next((x for x in reversed(tail) if "Error" in x or "error" in x), tail[-1] if tail else "")
        raise RuntimeError(f"Blender hata verdi: {err}")
    return {"device": device, "seconds": round(time.time() - t0, 1)}


def render(bridge, opts: dict, progress: Callable[[float, str], None] | None = None,
           free_vram: Callable[[], None] | None = None) -> dict:
    """Aktif SolidWorks modelini seçeneklerle render eder. Dönüş: {path, seconds, device, ...}."""
    say = progress or (lambda f, t: None)
    exe = blender.find()
    if not exe:
        raise RuntimeError("Blender kurulu değil. Render sekmesinde \"Blender'ı indir\" düğmesine basın.")
    say(0.01, "Model SolidWorks'ten alınıyor…")
    stamp = time.strftime("%Y%m%d_%H%M%S")
    work = paths.OUTPUT_DIR() / "render" / "_work" / stamp
    exp = export.export_active(bridge, work)
    work.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^\w\-]+", "_", Path(exp["title"]).stem, flags=re.UNICODE).strip("_") or "model"
    out_png = paths.OUTPUT_DIR() / "render" / f"{name}_{stamp}.png"
    if free_vram:
        try:
            free_vram()  # dil modellerini ekran kartından boşalt
        except Exception as e:  # noqa: BLE001
            log.warning("VRAM boşaltılamadı: %s", e)
    angles = [a for a in (opts.get("angles") or []) if a in ANGLES] or [opts.get("angle") or DEFAULTS["angle"]]
    angles = list(dict.fromkeys(angles))  # sıra korunur, tekrar yok
    outs, total, device = [], 0.0, ""
    for i, ang in enumerate(angles):
        span0, span = 0.05 + 0.95 * i / len(angles), 0.95 / len(angles)
        tag = f" ({i + 1}/{len(angles)}: {ANGLES[ang]['title']})" if len(angles) > 1 else ""
        png = out_png if len(angles) == 1 else out_png.with_name(f"{out_png.stem}_{ang}.png")
        job = make_job({**opts, "angle": ang}, exp, png)
        jf = work / (f"job_{ang}.json" if len(angles) > 1 else "job.json")
        export.write_job(jf, job)
        say(span0, f"Blender başlatılıyor{tag} ({exp['triangles']:,} üçgen)…".replace(",", "."))
        r = run_blender(exe, jf, lambda f, t, a=span0, b=span, g=tag: say(a + b * f, t + g))
        outs.append(str(png))
        total += r["seconds"]
        device = r["device"]
    (work / "result.json").write_text(json.dumps({"device": device, "seconds": total, "out": outs}), encoding="utf-8")
    say(1.0, "Bitti")
    return {"ok": True, "path": outs[0], "paths": outs, "title": exp["title"], "triangles": exp["triangles"],
            "mesh": exp.get("mesh"), "width": job["width"], "height": job["height"], "device": device,
            "seconds": round(total, 1)}


def gallery(limit: int = 24) -> list[dict]:
    d = paths.OUTPUT_DIR() / "render"
    if not d.exists():
        return []
    files = sorted(d.glob("*.png"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]
    return [{"path": str(p), "name": p.name, "time": p.stat().st_mtime} for p in files]

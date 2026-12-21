"""Google Antigravity bağlantısı: kullanıcının kendi Antigravity hesabındaki modeller (Gemini, Claude, GPT...).

Nasıl çalışır: Google'ın resmi, değiştirilmemiş Antigravity CLI'ı (`agy`) başsız modda (`agy -p`) çalıştırılır.
Oturum açma `agy login` ile kullanıcının tarayıcısında yapılır; kimlik bilgileri agy'nin kendi anahtarlığında kalır.
Bu program hiçbir OAuth belirtecini okumaz, saklamaz ya da Google'ın iç uç noktalarına doğrudan istek atmaz
(Antigravity SSS: resmi aracı desteklenen arayüzleriyle, başka bir uygulamadan başsız çalıştırmak serbest; belirteçleri
üçüncü taraf yazılımda kullanmak ve hesabı paylaşmak yasak). Hesap kişiseldir: tek kullanıcı içindir.
"""
from __future__ import annotations

import contextlib
import json
import logging
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from . import config, paths

log = logging.getLogger("nadiroforge.antigravity")
_NOWIN = 0x08000000 if os.name == "nt" else 0
_NEWCON = 0x00000010 if os.name == "nt" else 0  # CREATE_NEW_CONSOLE: kullanıcı ne olduğunu görür
INSTALL_PS = "irm https://antigravity.google/cli/install.ps1 | iex"
ARG_LIMIT = 24000  # Windows komut satırı 32K; uzun istem dosyadan okunur
_models_cache: tuple[float, list[dict]] = (0.0, [])


def find() -> str | None:
    """agy yolu: ayar > varsayılan kurulum klasörü > PATH. IDE'nin 'antigravity' başlatıcısı CLI değildir."""
    cand = [config.get("cloud.agy_path") or "", os.environ.get("NF_AGY_PATH", "")]
    la = os.environ.get("LOCALAPPDATA", "")
    if la:
        cand += [str(Path(la) / "agy" / "bin" / "agy.exe"), str(Path(la) / "agy" / "bin" / "agy.cmd")]
    cand += [shutil.which("agy") or "", str(Path.home() / ".local" / "bin" / "agy.exe"),
             str(Path.home() / ".local" / "bin" / "agy")]
    for c in cand:
        if c and Path(c).is_file():
            return c
    return None


def _run(args: list[str], timeout: float = 60, cwd: str | None = None) -> tuple[int, str, str]:
    exe = find()
    if not exe:
        return 127, "", "Antigravity CLI (agy) bulunamadı"
    try:
        p = subprocess.run([exe, *args], capture_output=True, stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, cwd=cwd, creationflags=_NOWIN,
                           env={**os.environ, "NO_COLOR": "1", "PYTHONIOENCODING": "utf-8"})
        return p.returncode, p.stdout or "", p.stderr or ""
    except subprocess.TimeoutExpired:
        return 124, "", f"agy {' '.join(args[:2])} zaman aşımı"
    except OSError as e:
        return 126, "", str(e)


def signed_in() -> bool:
    code, _, _ = _run(["login", "--status"], timeout=20)
    return code == 0


def status() -> dict:
    exe = find()
    if not exe:
        return {"installed": False, "signed_in": False, "path": "", "version": "",
                "note": "Antigravity CLI kurulu değil. 'Kur' resmi Google kurulum betiğini görünür bir pencerede çalıştırır."}
    _, out, err = _run(["--version"], timeout=20)
    ok = signed_in()
    return {"installed": True, "path": exe, "version": (out or err).strip()[:60], "signed_in": ok,
            "models": [m["id"] for m in models()] if ok else []}


def install() -> dict:
    """Resmi kurulum betiğini (antigravity.google) kullanıcının göreceği bir PowerShell penceresinde çalıştırır."""
    if os.name != "nt":
        return {"ok": False, "error": "Bu düğme yalnız Windows'ta"}
    subprocess.Popen(["powershell", "-NoProfile", "-Command",
                      INSTALL_PS + "; Write-Host ''; Write-Host 'Bitti. Bu pencereyi kapatabilirsiniz.'; pause"],
                     creationflags=_NEWCON)
    return {"ok": True, "note": "Kurulum penceresi açıldı. Bitince 'Oturum aç' düğmesine basın."}


def login() -> dict:
    """`agy login`: tarayıcıda Google hesabıyla oturum açılır (kod ile giriş de agy'nin kendi akışında)."""
    exe = find()
    if not exe:
        return {"ok": False, "error": "Önce Antigravity CLI'ı kurun"}
    subprocess.Popen([exe, "login"], creationflags=_NEWCON)
    return {"ok": True, "note": "Açılan pencerede/tarayıcıda Google hesabınızla oturum açın, sonra 'Durumu yenile'."}


def models(refresh: bool = False) -> list[dict]:
    """`agy models` çıktısı: 'slug   Görünen ad' satırları (Google'ın sırası korunur)."""
    global _models_cache
    t, cached = _models_cache
    if cached and not refresh and time.time() - t < 600:
        return cached
    code, out, err = _run(["models"], timeout=60)
    if code != 0:
        if refresh:
            raise RuntimeError((err or out or "agy models başarısız").strip()[-300:])
        return cached
    found = []
    for line in out.splitlines():
        m = re.match(r"^\s*([a-z0-9][a-z0-9._\-]*[a-z0-9])(?:\t+|\s{2,})(.+?)\s*$", line, re.I)  # agy 1.6: sekme ayraçlı
        if m and "-" in m.group(1):
            found.append({"id": m.group(1), "name": m.group(2)})
    _models_cache = (time.time(), found)
    return found


def pick(ids: list[str]) -> dict:
    """Hızlı ve güçlü varsayılanlar: Google'ın sırasında ilk 'high' güçlü; flash/hydrogen/medium hızlı."""
    if not ids:
        return {"model_fast": "", "model_smart": ""}
    smart = next((i for i in ids if re.search(r"-high$", i)), ids[0])
    fast = next((i for pat in (r"flash", r"hydrogen-(medium|low)", r"hydrogen", r"-medium$", r"-low$")
                 for i in ids if re.search(pat, i)), ids[-1])
    return {"model_fast": fast, "model_smart": smart}


# --------------------------------------------------------------------------- sohbet
class Unsupported(RuntimeError):
    """Bu istek Antigravity ile yapılamaz (ör. görsel girişi); çağıran yerel modele düşebilir."""


def _text_of(content, images: list | None = None) -> str:
    """Mesaj metni. Görseller (data URL) çalışma klasörüne resimN.png olarak yazılır ve metinde adıyla anılır:
    agy kendi dosya okuyucusuyla resme bakar. images None ise görsel desteklenmez (Unsupported)."""
    if isinstance(content, list):
        out = []
        for p in content:
            if not isinstance(p, dict):
                continue
            if p.get("type") in ("image_url", "input_image"):
                if images is None:
                    raise Unsupported("Antigravity: görsel için çalışma klasörü yok")
                url = (p.get("image_url") or {}).get("url") if isinstance(p.get("image_url"), dict) else p.get("image_url")
                images.append(str(url or ""))
                out.append(f"[Resim {len(images)}: bu klasördeki resim{len(images)}.png dosyasına bakarak oku]")
            else:
                out.append(str(p.get("text") or ""))
        return "\n".join(out)
    return str(content or "")


def _save_images(images: list[str], wd: Path) -> int:
    """data:image/...;base64 adreslerini resim1.png, resim2.png... olarak yazar (eskileri siler)."""
    import base64
    for old in wd.glob("resim*.png"):
        with contextlib.suppress(OSError):
            old.unlink()
    n = 0
    for i, url in enumerate(images, 1):
        m = re.match(r"data:image/[\w.+-]+;base64,(.*)$", url or "", re.S)
        if not m:
            continue
        (wd / f"resim{i}.png").write_bytes(base64.b64decode(m.group(1)))
        n += 1
    return n


TOOL_PROTOCOL = """
ARAÇLAR: Bu ortamda aşağıdaki araçları SolidNadiro uygulaması senin yerine çalıştırır. Kendi dosya/terminal
araçlarını KULLANMA. Bir araç çağırmak istediğinde cevabına yalnız şu biçimde bir blok yaz (birden çok blok olabilir):
```json
{"tool": "<araç adı>", "args": { ... }}
```
Araç sonuçları sana bir sonraki mesajda verilir. İş bitince araç bloğu yazmadan kısa özet ver.
Araç listesi (ad: açıklama | parametre şeması):
"""


def _prompt(messages: list[dict], tools: list[dict] | None, images: list | None = None) -> str:
    parts: list[str] = []
    sys_txt = "\n\n".join(_text_of(m.get("content"), images) for m in messages if m.get("role") == "system")
    if sys_txt:
        parts.append("# Talimatlar\n" + sys_txt)
    if tools:
        lines = []
        for t in tools:
            f = t.get("function") or t
            lines.append(f"- {f.get('name')}: {str(f.get('description') or '')[:300]} | "
                         + json.dumps(f.get("parameters") or {}, ensure_ascii=False)[:600])
        parts.append(TOOL_PROTOCOL + "\n".join(lines))
    conv = []
    for m in messages:
        r = m.get("role")
        if r == "system":
            continue
        if r == "user":
            conv.append("## Kullanıcı\n" + _text_of(m.get("content"), images))
        elif r == "assistant":
            txt = _text_of(m.get("content"))
            for c in m.get("tool_calls") or []:
                fn = c.get("function") or {}
                args = fn.get("arguments")
                txt += "\n```json\n" + json.dumps({"tool": fn.get("name"), "args": json.loads(args) if isinstance(
                    args, str) and args.strip().startswith("{") else (args or {})}, ensure_ascii=False) + "\n```"
            conv.append("## Asistan (sen)\n" + txt.strip())
        elif r == "tool":
            conv.append(f"## Araç sonucu ({m.get('name') or m.get('tool_call_id') or ''})\n" + _text_of(m.get("content"))[:6000])
    parts.append("# Konuşma\n" + "\n\n".join(conv))
    parts.append("Şimdi asistan olarak yalnız bir sonraki cevabı yaz.")
    return "\n\n".join(parts)


def _workdir() -> Path:
    return paths.ensure_dir(paths.data("output", "antigravity"))


def chat(model: str, messages: list[dict], tools: list[dict] | None = None, max_tokens: int = 4096,
         timeout: float | None = None, **_kw) -> Any:
    wd = _workdir()
    images: list[str] = []
    prompt = _prompt(messages, tools, images)
    if images and _save_images(images, wd) < len(images):
        raise Unsupported("Antigravity: görsel biçimi okunamadı")
    if len(prompt) > ARG_LIMIT:
        f = wd / "istem.md"
        f.write_text(prompt, encoding="utf-8")
        arg = ("Bu klasördeki istem.md dosyasını oku ve içindeki talimatlara göre yalnız istenen cevabı yaz. "
               "Dosyayı değiştirme, başka işlem yapma.")
    else:
        arg = prompt
    args = ["-p", arg, "--output-format", "json", "--disable-slash-commands",
            "--print-timeout", f"{int(timeout or config.get('cloud.agy_timeout_s', 900))}s"]
    if model:
        args += ["--model", model]
    t = time.time()
    code, out, err = _run(args, timeout=float(timeout or config.get("cloud.agy_timeout_s", 900)) + 30, cwd=str(wd))
    env = None
    for line in reversed(out.strip().splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                env = json.loads(line)
                break
            except json.JSONDecodeError:
                continue
    if env is None:
        msg = (err or out or f"agy çıkış kodu {code}").strip()[-400:]
        if re.search(r"auth|sign.?in|login", msg, re.I):
            msg = "Antigravity oturumu kapalı: Ayarlar > Antigravity > Oturum aç. (" + msg[-160:] + ")"
        raise RuntimeError(msg)
    if str(env.get("status", "")).upper() != "SUCCESS":
        e = env.get("error")
        raise RuntimeError(f"Antigravity ({model or 'varsayılan'}): {json.dumps(e, ensure_ascii=False)[:300] if e else env.get('status')}")
    u = env.get("usage") or {}
    log.info("antigravity %s %.1f sn", model, time.time() - t)
    msg = SimpleNamespace(content=str(env.get("response") or ""), tool_calls=None, role="assistant")
    return SimpleNamespace(model=model or "antigravity", choices=[SimpleNamespace(message=msg, finish_reason="stop")],
                           usage=SimpleNamespace(prompt_tokens=int(u.get("input_tokens") or 0),
                                                 completion_tokens=int(u.get("output_tokens") or 0)))


def test() -> dict:
    t = time.time()
    c = config.get("cloud.model_fast") or ""
    r = chat(c, [{"role": "user", "content": "Sadece 'tamam' yaz."}], timeout=120)
    return {"ok": True, "model": r.model, "reply": r.choices[0].message.content.strip()[:50],
            "seconds": round(time.time() - t, 1)}

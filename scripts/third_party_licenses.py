"""THIRD_PARTY_LICENSES.txt üretir: exe paketine giren Python paketleri (PyInstaller derleme listesinden),
kurulum dosyasına giren diğer bileşenler ve istenirse indirilen bileşenler, lisans metinleriyle.

Kullanım (derlemeden sonra): .venv\\Scripts\\python.exe scripts\\third_party_licenses.py build\\setup\\work\\nadiroforge
"""
from __future__ import annotations

import ast
import importlib.metadata as md
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "THIRD_PARTY_LICENSES.txt"

# Paket dışı bileşenler: (ad, lisans, nerede, kaynak)
OTHER_BUNDLED = [
    ("Python 3.11 çalışma zamanı", "PSF License 2.0", "exe paketi", "https://docs.python.org/3/license.html"),
    ("OpenSSL (libssl, libcrypto)", "Apache-2.0", "exe paketi", "https://www.openssl.org/source/license.html"),
    ("libffi", "MIT", "exe paketi", "https://github.com/libffi/libffi/blob/master/LICENSE"),
    ("SQLite", "Kamu malı (public domain)", "exe paketi", "https://www.sqlite.org/copyright.html"),
    ("Tcl/Tk", "Tcl/Tk License (BSD tarzı)", "exe paketi (dosya seçici pencereleri)", "https://www.tcl.tk/software/tcltk/license.html"),
    ("Microsoft Visual C++ çalışma zamanı (msvcp140, vcruntime140)", "Microsoft Visual C++ Redistributable lisansı",
     "exe paketi", "https://visualstudio.microsoft.com/license-terms/"),
    ("PyInstaller önyükleyicisi", "GPL-2.0-or-later, önyükleyici istisnasıyla (paketlenen programın lisansını etkilemez)",
     "exe", "https://github.com/pyinstaller/pyinstaller/blob/develop/COPYING.txt"),
    ("Microsoft Edge WebView2 SDK (Microsoft.Web.WebView2)", "Microsoft WebView2 SDK lisansı (BSD tarzı, yeniden dağıtılabilir)",
     "SolidWorks eklentisi", "https://www.nuget.org/packages/Microsoft.Web.WebView2/"),
    ("all-MiniLM-L6-v2 gömme modeli (ONNX)", "Apache-2.0", "models\\onnx", "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2"),
    ("RapidOCR ONNX modelleri (PaddleOCR tabanlı)", "Apache-2.0", "exe paketi", "https://github.com/RapidAI/RapidOCR"),
    ("Inno Setup (kurulum sihirbazı)", "Inno Setup License (ücretsiz, ticari kullanım dahil)", "kurulum dosyası",
     "https://jrsoftware.org/files/is/license.txt"),
]
# Kuruluma girmeyen, kullanıcı isteyince indirilen ya da ayrıca kurulan bileşenler (ayrı programlar olarak çalışır)
DOWNLOADED = [
    ("Blender (render motoru)", "GPL-2.0-or-later", "Render sekmesi isteyince indirilir; ayrı program olarak çalıştırılır, "
     "SolidNadiro koduna bağlanmaz", "https://www.blender.org/about/license/"),
    ("Poly Haven HDRI ortam görüntüleri", "CC0 1.0 (kamu malı)", "Render sekmesi isteyince indirir", "https://polyhaven.com/license"),
    ("uv", "MIT veya Apache-2.0", "Büyük montaj modu isteyince indirilir", "https://github.com/astral-sh/uv"),
    ("CadQuery", "Apache-2.0", "Büyük montaj modu isteyince ayrı Python ortamına kurulur", "https://github.com/CadQuery/cadquery"),
    ("OCP / OpenCASCADE Technology", "Apache-2.0 / LGPL-2.1 (OCCT istisnasıyla)", "CadQuery ile birlikte ayrı ortama kurulur",
     "https://dev.opencascade.org/resources/licensing"),
    ("Zero-to-CAD-Qwen3-VL-2B (isteğe bağlı model)", "Apache-2.0", "kullanıcı ayrıca indirirse", "https://huggingface.co/"),
    ("LM Studio ve yerel dil modelleri", "her birinin kendi lisansı", "kullanıcı ayrıca kurar; SolidNadiro yalnızca yerel API'sine bağlanır",
     "https://lmstudio.ai/"),
    ("SOLIDWORKS", "Dassault Systèmes ticari lisansı", "kullanıcının kendi lisanslı kurulumu; SolidNadiro SOLIDWORKS dosyası dağıtmaz",
     "https://www.solidworks.com/"),
]
LICENSE_NAMES = ("LICENSE", "LICENCE", "COPYING", "NOTICE", "AUTHORS")


def _toc_paths(work: Path) -> set[str]:
    paths = set()
    for name in ("PYZ-00.toc", "COLLECT-00.toc"):
        f = work / name
        if not f.exists():
            continue
        data = ast.literal_eval(f.read_text(encoding="utf-8"))

        def walk(x):
            if isinstance(x, (list, tuple)):
                if len(x) == 3 and all(isinstance(y, str) for y in x):
                    paths.add(str(Path(x[1]).resolve()).lower())
                else:
                    for y in x:
                        walk(y)
        walk(data)
    return paths


def _license_texts(d) -> list[tuple[str, str]]:
    out = []
    for f in d.files or ():
        n = Path(str(f)).name.upper()
        if any(n.startswith(k) for k in LICENSE_NAMES) and ".dist-info" in str(f).lower() or (
                "LICENSES" in str(f).upper() and ".dist-info" in str(f).lower()):
            try:
                out.append((str(f), Path(d.locate_file(f)).read_text(encoding="utf-8", errors="replace").strip()))
            except OSError:
                pass
    return out


def _license_name(d) -> str:
    m = d.metadata
    lic = (m.get("License-Expression") or "").strip()
    if not lic:
        raw = (m.get("License") or "").strip()
        lic = raw.splitlines()[0][:80] if raw and len(raw) < 200 else ""
    if not lic:
        cls = [c.split("::")[-1].strip() for c in (m.get_all("Classifier") or []) if c.startswith("License ::")]
        lic = "; ".join(cls) or "paket meta verisinde belirtilmemiş (lisans metnine bakın)"
    return lic


def main(work: Path) -> None:
    used = _toc_paths(work)
    pkgs = []
    for d in md.distributions():
        files = {str(Path(d.locate_file(f)).resolve()).lower() for f in (d.files or ())}
        if files & used:
            pkgs.append(d)
    pkgs.sort(key=lambda d: d.metadata["Name"].lower())
    lines = ["SolidNadiro AI - ÜÇÜNCÜ TARAF BİLEŞENLER VE LİSANSLARI / THIRD-PARTY NOTICES",
             "=" * 78, "",
             "SolidNadiro AI MIT lisansıyla dağıtılır (LICENSE dosyasına bakın). Aşağıdaki bileşenler kendi",
             "lisanslarıyla gelir. Hepsi MIT ile birlikte dağıtılmaya uygundur: GPL lisanslı Blender ve PyInstaller",
             "önyükleyicisi SolidNadiro koduna bağlanmaz (Blender ayrı program, PyInstaller istisnalı).", "",
             "1) KURULUM DOSYASINA GİREN DİĞER BİLEŞENLER", "-" * 78]
    for n, lic, where, url in OTHER_BUNDLED:
        lines.append(f"- {n}\n    Lisans: {lic}\n    Yer: {where}\n    Kaynak: {url}")
    lines += ["", "2) İSTENİNCE İNDİRİLEN YA DA AYRICA KURULAN BİLEŞENLER (kuruluma girmez)", "-" * 78]
    for n, lic, where, url in DOWNLOADED:
        lines.append(f"- {n}\n    Lisans: {lic}\n    Not: {where}\n    Kaynak: {url}")
    lines += ["", f"3) EXE PAKETİNDEKİ PYTHON PAKETLERİ ({len(pkgs)} paket)", "-" * 78]
    for d in pkgs:
        m = d.metadata
        url = m.get("Home-page") or next((u.split(",", 1)[-1].strip() for u in (m.get_all("Project-URL") or [])), "")
        lines.append(f"- {m['Name']} {d.version}\n    Lisans: {_license_name(d)}" + (f"\n    Kaynak: {url}" if url else ""))
    lines += ["", "4) LİSANS METİNLERİ (paketlerin kendi dosyalarından)", "=" * 78]
    for d in pkgs:
        texts = _license_texts(d)
        lines += ["", f"### {d.metadata['Name']} {d.version}", ""]
        if texts:
            for _, t in texts:
                lines += [t, ""]
        else:
            lines.append(f"Lisans: {_license_name(d)} (paket lisans dosyası içermiyor; standart metin için kaynağa bakın)")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    bad = [d.metadata["Name"] for d in pkgs if any(k in _license_name(d).upper() for k in ("AGPL", "AFFERO"))
           or ("GPL" in _license_name(d).upper() and "LGPL" not in _license_name(d).upper())]
    print(f"[OK] {OUT.name}: {len(pkgs)} paket" + (f"; GPL KONTROL ET: {', '.join(bad)}" if bad else "; GPL/AGPL paket yok"))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "setup" / "work" / "nadiroforge")

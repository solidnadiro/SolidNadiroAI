# -*- mode: python ; coding: utf-8 -*-
# PyInstaller: NadiroForge_Backend.exe (onedir). Derleme: build_exe.bat
# Salt-okunur kaynaklar (ui) sys._MEIPASS altına paketlenir; config.json, rag\api_db, logs, output
# exe'nin bir üst klasöründe (proje kökü) aranır -> bkz. backend\nadiroforge\paths.py
from PyInstaller.utils.hooks import collect_all, collect_submodules

# Blender içinde çalışan sahne betiği dosya olarak gerekir (Blender onu diskten okur); exe'ye modül olarak girmez.
datas = [("ui", "ui"), ("knowledge", "knowledge"),
         ("backend/nadiroforge/render_studio/scene_blender.py", "nadiroforge/render_studio")]
binaries = []
hiddenimports = (collect_submodules("uvicorn")
                 + collect_submodules("nadiroforge", filter=lambda n: not n.endswith("scene_blender"))
                 + ["win32com", "win32com.client", "pythoncom", "pywintypes"])
# PyTorch/transformers pakete girmez: RAG gömmesi ONNX Runtime ile (models/onnx, kurulumla gelir).
for pkg in ("chromadb", "mcp", "tokenizers", "onnxruntime", "posthog", "pydantic_settings", "comtypes", "openpyxl", "pypdf", "pypdfium2", "pypdfium2_raw", "rapidocr_onnxruntime", "cv2", "pyclipper", "shapely"):
    try:
        d, b, h = collect_all(pkg)
        datas += d; binaries += b; hiddenimports += h
    except Exception:
        pass

a = Analysis(
    ["backend/main.py"],
    pathex=["backend"],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    # tkinter gerekli: toplu araç pencerelerindeki dosya/klasör seçici (batch_ui.pick)
    # pymupdf/fitz (AGPL) yalnızca geliştirme betiklerinde: pakete girmez (MIT dağıtımıyla uyum)
    excludes=["fitz", "pymupdf", "pymupdf4llm", "matplotlib", "IPython", "notebook", "pytest", "torch", "torchvision", "torchaudio", "transformers",
              "sentence_transformers", "kernels", "sklearn", "triton"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="NadiroForge_Backend", console=True,
          icon="installer/solidnadiro.ico", version="installer/version_info.txt",
          upx=False)  # UPX kapalı + onedir: antivirüs yanlış alarmlarını azaltır  # SolidNadiro "N" logosu
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="NadiroForge_Backend")

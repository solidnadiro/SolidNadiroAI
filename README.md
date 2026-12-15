# SolidNadiro AI

![SolidNadiro](docs/images/banner.png)

**An AI design assistant for SolidWorks.** Building parts by typing, turning a drawing into a model, batch exports, editing dimensions like a spreadsheet and photorealistic rendering, all in one panel next to SolidWorks.

🌐 **Website:** [solidnadiro.com](https://solidnadiro.com) · ⬇️ **Download:** [latest release](../../releases/latest) · 🇹🇷 [Türkçe](README_tr.md)

- **Runs on your computer.** With local models (LM Studio) no internet is needed. A cloud model can be added if you want.
- **Your data stays with you.** Drawings and models never leave your computer unless you choose a cloud model.
- **English and Turkish interface.**

## Features

| | |
|---|---|
| ![Agent](docs/images/ozellik_01_ajan_en.png) | ![Part from image](docs/images/ozellik_02_resim_en.png) |
| ![Large assembly](docs/images/ozellik_03_buyuk_montaj_en.png) | ![Tools](docs/images/ozellik_04_araclar_en.png) |
| ![Parameters](docs/images/ozellik_05_parametre_en.png) | ![Render Studio](docs/images/ozellik_06_render_en.png) |

### Agent (experimental)
Type what you want and SolidNadiro builds it in SolidWorks: parts from a sentence, standard parts (bolts, nuts, flanges), sheet metal with flat pattern DXF, frames from box section with a cut list, and batch drawings, STEP and DXF for a whole assembly. It checks the model after every step and fixes it if a dimension is off.

### Large assembly mode (experimental)
Describe a machine; SolidNadiro makes the product tree, models the parts one by one and builds the assembly. It checks hole alignment, clashes and floating parts, draws standard parts from ISO tables, and places bearings, shafts and housings coaxial with the right fits. It continues where it left off if the job stops.

### Part from image (experimental)
Drop a photo of a technical drawing or a hand sketch. Views and dimensions are read on your computer and shown first, so you can check and correct them. Dimensions that show the same edge can share a letter and become global variables in SolidWorks.

### Tools
About 30 ready tools: flat patterns as DXF/DWG for laser and CNC, sheet metal report, cut lists and profile cutting optimization, automatic drawings, batch PDF and title blocks, illustrated BOM, assembly tree, where used, Pack and Go, batch format conversion, custom properties, bounding box, RAL colors and batch tasks.

### Parameters
Edit the open model's dimensions like a spreadsheet, link them to global variables with meaningful names, manage configurations in a table, and exchange design tables with Excel.

### Render Studio
Photorealistic images of your SolidWorks model with one click: ready angles and studio environments, material and color per part, several angles in a row, transparent background. The free Blender engine is downloaded once and then everything runs offline.

## Installation

1. Download `SolidNadiro_Kurulum_<version>.exe` from the [latest release](../../releases/latest).
2. Close SolidWorks and run the installer (it asks for administrator approval once, to register the add-in).
3. Install [LM Studio](https://lmstudio.ai) for local models, or enter a cloud API key in Settings.
4. Open SolidWorks; SolidNadiro appears in the right-hand Task Pane.

**System requirements:** Windows 10/11, SolidWorks desktop, at least 8 GB of graphics memory and 32 GB of RAM for local models.

## Building from source

- `start_nadiroforge.bat` starts the Python backend (FastAPI, port 8765) for development.
- `install_addin.bat` registers the SolidWorks add-in (C#, WebView2).
- `build_setup.bat` runs the tests, builds the backend exe, the add-in and the Inno Setup installer.

```
SolidWorks Task Pane (C# add-in + WebView2)  ──HTTP/WebSocket──▶  Python backend :8765 (FastAPI)
                                                                     ├─ Agent (tool-calling loop, visual self-check)
                                                                     ├─ LM Studio :1234 (OpenAI API) or a cloud model
                                                                     ├─ API index / RAG (ChromaDB, CPU)
                                                                     └─ SolidWorks COM tools (pywin32, undo groups)
```

## License

[MIT](LICENSE). Third-party licenses are listed in [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).

# SolidNadiro — "Evrensel Mühendislik Ajanı" Yükseltme Planı

> Faz 0 çıktısı (2026-12-11). Kod değiştirilmedi. Her faz bitince kutucuk `[x]` yapılır.
> Ana durum kaynağı hâlâ `PROGRESS.md`; bu dosya sadece bu yükseltmenin planı.

## Mevcut yapı (özet)
- `backend/nadiroforge/` — Python 3.11, FastAPI (`server.py`) + MCP (`mcp_server.py`), ~11.7k satır.
  - SolidWorks COM: **Python pywin32 + makepy erken bağlama** (`sw_tools/__init__.py`: `qi()`, tek COM worker thread'i `CoInitialize` ile). Geç bağlama (`Dispatch`) SW'de çalışmıyor; bu yüzden promptun önerdiği `Dispatch("SldWorks.Application")` KULLANILMAYACAK.
  - Araçlar: `sw_tools` (parça/eskiz/özellik, undo grubu, `execute_dynamic_api_code`, `get_model_state`), `sw_batch.py` (toplu export, çizim, özellik, pack-and-go, sac metal DXF, kaynaklı profil, kesim listesi, konfigürasyon), `sw_extra.py` (montaj, mate, girişim, malzeme, kütle, BOM, parametrik tablo, `verify_part`, `design_knowledge`).
  - Ajan: `agent.py` + `planner.py` + `tool_router.py` + `fastpath.py`; `code_sanitizer.py` (sadece sözdizimi düzeltme), `cadquery_bridge.py` (AST kontrollü).
  - Çizim/foto: `drawing_vector.py`, `drawing_pipeline.py`, `drawing_csg.py`, `cad_ir.py`.
  - RAG: `rag.py` + `rag/chroma_db`; bilgi kartları `knowledge/`; `design_check.py`.
- `addin/NadiroForge.AddIn/` — **C#** (net48) sadece WebView2 Task Pane kabuğu; iş mantığı Python'da.
- `ui/` — web arayüzü (lacivert tema, sade). Başlatıcılar: `start_nadiroforge.bat`, `build_exe.bat`, `nadiroforge.spec`.
- Testler: `backend/tests/` (birim + canlı).

## Promptun fazlarına göre karar
| Faz | Zaten var | Gerçek kazanç | Uymayan kısım |
|---|---|---|---|
| 1 Inspectors | `get_active_doc_info`, `get_model_state`, `list_configurations`, `list_components`, kesim listesi export | Unsur hata kodları, tanımsız eskizler, mate hataları, çözümlenmiş özel özellikler, **seçim okuma**, gövde/kesim listesi JSON | Yok — en değerli faz |
| 2 Motor/güvenlik | Planner + adım listesi, tek undo grubu, CoInitialize'lı worker, 1 tekrar denemesi | AST kara liste (dinamik kod için), dosya yazan/toplu işlerde onay kartı, 3 denemeli hata geri besleme | `core/` klasörü ve yeni ReAct motoru gereksiz; mevcut `agent.py` genişletilir. `Dispatch` önerisi yanlış |
| 3 Skill kütüphanesi | 3 "seed" becerinin hepsi zaten araç olarak var | Başarılı istekleri parametreli kayıt + tekrar çalıştırma | Kullanıcı kuralı: makro/kod sadece istenirse → `.swp` dışa aktarımı yok, beceri arka planda çalışır |
| 4 Batch/Sağlık/Foto | Toplu export, `design_check`, `verify_part`, çizim boru hattı | Klasör batch'ine ilerleme+iptal+CSV rapor; renkli sağlık raporu; **foto/çizimde ölçü tablosu onay ekranı** | — |
| 5 UI/log/test | `logs/backend.log`, birim testler | Araç çağrısı + üretilen kod logu, mock COM testleri | 4 sekme "basit UI" kuralına ters → en fazla Sohbet + Kütüphane |

## Kullanıcı kuralları (2026-12-11, bağlayıcı)
1. Faz 2: Onay kartı beklerken COM worker thread'i BLOKLANMAZ; iş `pending_approval_id` ile bekletilir, onay gelince COM kuyruğuna alınır.
2. Faz 3: Script kütüphaneye kaydedilirken sabit dosya yolları ve isim şablonları otomatik olarak `params` sözlüğüne çevrilir.
3. Faz 3/5: Kullanıcı becerileri PyInstaller paketine değil, yazılabilir klasöre (`.exe` yanı veya `%APPDATA%\NadiroForge\skills`) kaydedilir.
4. Faz 4: Ölçü tablosu onaylanınca VLM tekrar çağrılmaz; düzenlenen JSON doğrudan `cad_ir.py` / `cadquery_bridge.py` katmanına gider.

## Uygulama fazları
- [x] **Faz 1 — Okuma araçları** (2026-12-11: 6 araç, 10 mock test + canlı SW denemesi geçti) → yeni `backend/nadiroforge/sw_inspect.py`; `sw_tools/__init__.py` (kayıt), `tool_router.py`, `planner.py` (işe başlamadan oku). Test: `tests/test_inspect.py` (mock COM).
- [x] **Faz 2 — Güvenli dinamik kod** → yeni `code_guard.py` (AST kara liste); `agent.py` (3 denemeli hata+RAG geri besleme, onay kartı olayı); `server.py` (onay uç noktası); `ui/` (Onayla/İptal kartı).
- [x] **Faz 3 — Beceri kütüphanesi** → yeni `skills.py` + `skills/` klasörü (skill.json + run.py); `agent.py` (önce eşleşme ara); `ui/` "Kütüphaneye kaydet" + Kütüphane sekmesi; `nadiroforge.spec` (skills/ paketle).
- [x] **Faz 4 — Batch raporu, sağlık raporu, ölçü onay ekranı** → `sw_batch.py` (ilerleme/iptal/CSV), `design_check.py` (Faz 1 araçlarıyla renkli rapor), `drawing_pipeline.py` + `ui/` (düzenlenebilir ölçü tablosu → üretim).
- [x] **Faz 5 — Log ve doğrulama** → `logs/agent_runtime.log`; mock COM testleri; `build_exe.bat` + `.spec` ile exe doğrulaması.

## Uygulama notları (2026-12-11)
- Faz 2: `code_guard.py` (AST kara liste, yazma yalnızca output'a) `execute_dynamic_api_code` ve kod becerilerinde zorunlu. `approvals.py`: onay `pending_approval_id` ile bekler; ajan/COM işçisi beklemez, onaylanınca ayrı iş parçacığından COM kuyruğuna girer. Toplu işler (>3 dosya) önizlenir; ayar `agent.confirm_bulk_ops`. Onarım: 3 tur, satır no + HRESULT ipucu + RAG örneği.
- Faz 3: `skills.py` + `sw_skilltools.py`. Kullanıcı becerileri `<veri kökü>\skills` (exe yanı, yazılamazsa %APPDATA%\NadiroForge\skills; ayar `skills.dir`). Seed beceriler kodda (`export_cutlist_step`, `export_sheetmetal_dxf`, `export_excel_bom`). Kaydederken sabit yol/şablonlar `params` olur. Dışa aktarma: bağımsız .py (VBA .swp yok).
- Faz 4: `run_batch` (sessiz aç, beceri, kapat, ilerleme/iptal, `output\batch\batch_report_*.csv`); `model_health` (menü > Model sağlık raporu); Photo-to-CAD ölçü tablosu onayı (`photo.review_dimensions`, onay sonrası VLM yok, doğrudan build_part/create_from_views/create_parametric_part).
- Faz 5: Sekmeler Sohbet + Kütüphane; `logs/agent_runtime.log` (araç çağrıları, dinamik kod, hatalar). Testler: `test_inspect.py`, `test_upgrade.py`.

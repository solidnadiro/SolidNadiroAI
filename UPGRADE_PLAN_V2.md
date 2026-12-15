# SolidNadiro (NadiroForge AI) — Yükseltme Planı v2: Ajan + Araçlar + Render Stüdyosu

> 2026-12-13. Plan onaylandı. Her faz bitince test edilir, kutucuk `[x]` yapılır.

## Onaylanan kurallar (2026-12-13, bağlayıcı)
1. 5 sekme, ama arayüz sade ve göz yormayan kalır.
2. Yapay zekâ kaynağı kilitlenmez: kullanıcı Ayarlar'dan Yerel / Otomatik / Bulut seçer, yerel ve bulut modellerini serbestçe seçer. Varsayılan yerel.
3. Render modeli otomatik indirilmez: Render sekmesi VRAM seviyesine göre (4, 6, 8, 12, 16+ GB) önerilen modelleri ve gereksinimlerini listeler, kullanıcı isterse tek tıkla indirir. qrcode, rembg, trimesh, diffusers gibi paketler kendi fazında sorulur ve kurulu değilse uygulama çökmez (özellik "kurulu değil" der).
4. Photo-to-CAD'de okunan ölçüler önce onay ekranında gösterilir.
5. Kullanılmayan dosya ve kod temizlenir, silmeden önce liste paylaşılır.

## Durum
- [x] **Faz 1** (2026-12-13): 5 sekmeli arayüz, araç kartı kaydı (`tool_cards/`), iş yöneticisi (`jobs.py`), Parametreler sekmesi (ölçü, global değişken, konfigürasyon, özel özellik), Ayarlar paneli, temizlik. Testler 91/91.
- [x] **Faz 2** (2026-12-13): `cad_loop.py` (ön kontrol → kur → ölç → düzelt, en çok 3 tur; kurulamayan kesim önce dış yüzden 0.5 mm uzatılır, olmazsa çıkarılır; gövdeye değmeyen kesim kurmadan atılır; ölçü farkı yalnız raporlanır), `visual_verify.py` (görünüş önizlemesi + görsel uyarılar; isteğe bağlı görsel model karşılaştırması, varsayılan kapalı), okunur onay tablosu, kapanmayan profil döngüsü onarımı, toleranslı kenar seçimi. Testler 107/107.
- [x] **Faz 5** (2026-12-14, kullanıcının isteğiyle Faz 3'ten önce): `render_studio/` (blender.py: Blender 5.2.5 LTS isteğe bağlı indirme + SHA-256; export.py: SolidWorks üçgen ağı + DSPBR görünümleri + ekrandaki kamera; scene_blender.py: Cycles/OptiX, 5 ortam, gölge yakalayıcı, kadraj; studio.py: kartlar, iş akışı, galeri). Render sekmesi resimli kartlarla. Testler 117/117.
- [x] Faz 3 · [x] Faz 4 · [x] Faz 6 (2026-12-14)
> Önceki plan (`UPGRADE_PLAN.md`, 5 faz) tamamlandı; bu plan onun üzerine kurulur. Durum kaynağı yine `PROGRESS.md`.

## 0. Denetim özeti (mevcut durum)

| Alan | Durum |
|---|---|
| Backend | `backend/nadiroforge/` Python 3.11, FastAPI (`server.py`, 40+ uç nokta, `/ws`), ~13k satır. **Birim testleri: 86/86 geçiyor.** |
| SolidWorks COM | pywin32 + makepy erken bağlama, tek COM işçi thread'i (`sw_tools/__init__.py` → `SwBridge.run_tool`). Geç bağlama (`Dispatch`) SW 2027'de çalışmıyor, kullanılmayacak. |
| Araçlar | **102 araç** (`TOOL_SPECS`): eskiz/özellik, CAD-IR `build_blueprint`, yüz/kenar seçici, sac, kaynaklı, montaj/mate, BOM, teknik resim, toplu export, konfigürasyon, denklem/global değişken, inspect_*, beceri kütüphanesi, `run_batch`. |
| Faz 2'deki iki "hata" | **İkisi de zaten çözülü:** `create_box` kısıtı yok (`build_part`, `build_blueprint`, `create_turned_part` var); `swModel.ClearSelection2 True` gibi VBA artık `code_sanitizer.py` + `_looks_vba` ile VBA olarak çalışıyor. Tek undo grubu ve `ast.parse` kalkanı (`code_guard.py`) var. |
| Yerel model / VRAM | `lmstudio.py`: `lms` ile rol bazlı yükle/boşalt, donanıma göre model seçimi, ağır araç öncesi bellek koruması. **Korunacak.** |
| UI | `ui/index.html` + `app.js` (420 satır) + `style.css`; 2 sekme (Sohbet, Kütüphane). C# add-in (`addin/`) yalnızca WebView2 kabuğu, `http://127.0.0.1:8765` açar. UI zaten her aracı `POST /api/tool/{name}` ile çağırabiliyor → çift yönlü bağlantının altyapısı hazır. |
| Başlatıcılar | `start_nadiroforge.bat` (LM Studio + add-in kontrolü + exe/.venv), `build_exe.bat` (test → PyInstaller → duman testi), `nadiroforge.spec`. **Korunacak.** |
| Eksik olanlar | QR, SQLite indeks, 1D kesim optimizasyonu, sac raporu, antet değiştirme, resimli BOM, montaj ağacı UI, RAL kartelası, Design Table okuma/yazma, render (Blender/ComfyUI/diffusers/rembg/trimesh **kurulu değil**). |

### Onay öncesi çelişkiler (karara bağlandı, yukarıdaki kurallara bakın)
1. **Sekme sayısı:** 2026-12-11'de "en fazla 2 sekme, basit UI" kuralı konmuştu. Bu istek 5 sekme istiyor → yeni istek geçerli sayıldı; sade kalması için Sohbet varsayılan sekme, diğerleri ikon+kısa ad.
2. **Bulut:** `config.json` içinde `cloud.mode = "cloud"` (Gemini) duruyor; kural "her şey yerel". Faz 1'de varsayılanı `local` yapmayı öneriyorum (ayar silinmez, yalnızca kapalı).
3. **İndirmeler (Faz 3 ve 5):** `qrcode`, `trimesh`, `pyrender`, `rembg` (+~170 MB u2net modeli) ve AI render için diffusers + bir görsel model (8 GB için SD 1.5 + ControlNet ≈ 3 GB; 16 GB için SDXL + ControlNet ≈ 9 GB). Blender isteğe bağlı (~400 MB). Her biri ilgili fazın başında sizden onay alınarak kurulur.

### Dürüst not: flanşlı burç kesit resmi
Gemma-4-12b ve Qwen3.8-27b o resmi okuyamadı; Faz 2 bunu "daha büyük model" ile değil, **deterministik okuma (OCR + kontur) + CAD-IR ölçü onay ekranı + ölç-karşılaştır döngüsü** ile çözmeye çalışır. Yani VLM yanlış okursa kullanıcı 3 görünüş önizlemesinde tabloyu düzeltip onaylar; model sonra kendisi kurar ve ölçer. Tam otomatik %100 doğruluk sözü vermiyorum.

---

## Ortak mimari (tüm fazlarda)

- **Tek araç kaydı:** yeni `backend/nadiroforge/tool_cards/registry.py` içinde `@card_tool(id, category, title, icon, params, long_running)` dekoratörü. Aynı kayıt hem `TOOL_SPECS`'e (ajan çağırır) hem `GET /api/cards/catalog`'a (UI kart çizer) gider. Böylece UI butonu ile ajan **aynı Python fonksiyonunu** çağırır.
- **İş yöneticisi:** yeni `backend/nadiroforge/jobs.py` — uzun işler (toplu, render, indeks) için `job_id`, ilerleme, iptal, sonuç dosyaları; `/ws` üzerinden `job_progress` olayı. Mevcut `run_batch` ilerleme/iptal mantığı buraya taşınır (davranış aynı).
- **Mevcut kod sarılır, yeniden yazılmaz:** `sw_batch.py`, `sw_extra.py`, `sw_edit.py` fonksiyonları araç kartı modüllerinden çağrılır.
- **COM kuralı:** tüm SW çağrıları mevcut tek COM işçisinden; onay kartı işçiyi bloklamaz (`approvals.py`).
- **VRAM kuralı:** render ve vision işlerinden önce `lmstudio.py` üzerinden gerekirse LLM boşaltılır; bitince geri yüklenir.

---

## FAZ 1 — Modern Task Pane arayüzü (5 sekme, kart tabanlı)

**Yeni dosyalar**
- `ui/js/core.js` — API/WS istemcisi, olay yolu, toast, modal (bugünkü `app.js`'in ortak kısmı).
- `ui/js/tab_agent.js` — sohbet + canlı plan checklist'i (⏳/✅/🔄/❌) + hızlı komut şablon kartları (şablonlar `ui/data/prompt_templates.json`).
- `ui/js/tab_photo.js` — görsel yükleme, 3 görünüş önizleme (görünüş kırpımları), CAD-IR ölçü onay tablosu (mevcut `photo.review_dimensions` akışı buraya taşınır).
- `ui/js/tab_tools.js` — `/api/cards/catalog`'dan kategorili, aranabilir kartlar; ⭐ Favoriler (`localStorage` + `output/ui_prefs.json`); parametre formu otomatik üretilir (JSON şemadan); Toplu İşlem Sihirbazı (kapsam → işlem → önizleme → çalıştır).
- `ui/js/tab_params.js` — Faz 4'te dolar; Faz 1'de iskelet.
- `ui/js/tab_render.js` — Faz 5'te dolar; Faz 1'de iskelet.
- `ui/js/widgets.js` — kart, tablo (düzenlenebilir), ilerleme çubuğu, ağaç bileşenleri.
- `ui/data/prompt_templates.json` — hızlı komut kartları (bugün `index.html`'deki çipler).

**Değişen dosyalar**
- `ui/index.html` — üst navigasyon 5 sekme: 🤖 AI Ajan · 📐 Photo-to-CAD · ⚡ Araçlar · 📊 Parametreler · 🎨 Render. Kütüphane (beceriler) Araçlar içinde "Becerilerim" kategorisi olur. Ayarlar ⋯ menüsünde kalır.
- `ui/style.css` — SOLIDWORKS koyu temasına uyumlu değişkenler (`--bg #0a1628`, vurgu `#e2262b` korunur), dar panel (300–450 px) için duyarlı ızgara.
- `ui/app.js` — modül yükleyiciye indirgenir.
- `backend/nadiroforge/tool_cards/__init__.py`, `registry.py` — (yukarıdaki ortak mimari).
- `backend/nadiroforge/jobs.py` — iş yöneticisi.
- `backend/nadiroforge/server.py` — `GET /api/cards/catalog`, `POST /api/cards/run/{id}`, `GET/POST /api/jobs/{id}`, `POST /api/jobs/{id}/cancel`, `GET/POST /api/ui/prefs`.
- `backend/nadiroforge/tool_router.py` — araç kategorilerini anahtar kelimelerle eşleme (küçük model yalnız ilgili araçları görür).
- `config.json` — `cloud.mode: "local"` (onayınızla).
- `nadiroforge.spec` — `ui/js`, `ui/data` paketlenir (zaten `ui` klasörü bütün gidiyor; kontrol).

**Test**
- `backend/tests/test_tool_cards.py` — kayıt hem TOOL_SPECS hem katalogda, şema geçerli, aynı fonksiyon.
- Canlı: SW açıkken Task Pane'de 5 sekme, mevcut sohbet/foto/makro akışları aynen çalışıyor (regresyon), bir araç kartı (ör. mevcut "Teknik resim + PDF") UI'dan ve sohbetten aynı sonucu veriyor.

---

## FAZ 2 — MecAgent çekirdeği (Photo-to-CAD + kendini onarma)

Mevcutların çoğu var; bu faz **birleştirme ve sıkılaştırma**.

**Yeni dosyalar**
- `backend/nadiroforge/cad_loop.py` — tek döngü: Plan → Execute (`build_blueprint` adım adım) → Inspect (`get_model_state`: unsur hataları, gövde sayısı, `GetPartBox` mm) → Self-correct (hatalı adım için CAD-IR yaması, en fazla 3 tur). Tamamı tek `StartRecordingUndoObject` grubu; başarısızsa grup geri alınır.
- `backend/nadiroforge/visual_verify.py` — izometrik + 3 görünüş PNG (`capture_viewport_screenshot`), orijinal resimle karşılaştırma: önce deterministik (delik/yay sayısı, siluet IoU), sonra VLM (eksik unsur listesi) → eksik varsa CAD-IR'a ek özellik.

**Değişen dosyalar**
- `cad_ir.py` — `CADBlueprint` sıkılaştırma: her konturda kapalılık toleransı, `tangent_arc` sürekliliği, `slot`, görünüşler arası çapraz doğrulama raporu (hangi ölçü hangi görünüşte çelişiyor), `preflight()` sonucunu UI'a uygun JSON.
- `drawing_pipeline.py` / `drawing_views.py` — VLM'den doğrudan kod yok; çıktı yalnız CAD-IR. 3 görünüş kırpımları UI önizlemesi için döndürülür. Taralı kesit → döner profil yolu flanşlı burç için genişletilir (kulak/kama anlamı VLM'den, ölçüler OCR'den).
- `sw_tools/engines.py` — mm→m dönüşümünün tek noktada olduğunu garanti eden ince sarmalayıcı (`Sketch2D` sınıfı), her adım sonrası bbox dönüşü.
- `sw_tools/selection_engine.py` — `select_face_by_normal(normal, point, tol)`, `select_edges_by_box(min,max)` tolerans + "tam bir eşleşme yoksa en yakın aday + uyarı".
- `code_sanitizer.py` / `code_guard.py` — VBA→Python dönüşüm kurallarına yeni kalıplar (testten gelen örnekler), 3 denemeli onarımda hata satırı geri beslemesi (bugün var; testlerle sabitlenir).
- `agent.py` — geometri isteklerinde `cad_loop` kullanılır; checklist olayları `tab_agent` ile uyumlu.
- `ui/js/tab_photo.js` — önizleme + ön kontrol uyarıları + ölçü onayı → `cad_loop` (onaydan sonra VLM çağrılmaz, eski kural korunur).

**Test**
- `backend/tests/test_cad_loop.py` (mock COM): hata → yama → başarı; 3 turdan sonra geri alma.
- `test_cad_ir_and_sanitizer.py` genişletilir: açık kontur, teğet yay kopukluğu, görünüş çelişkisi, VBA kalıpları.
- Canlı: `output/test_inputs` (l_braket, plaka, u_profil) + flanşlı burç; sonuç ölçülen bbox/hacimle raporlanır.

---

## FAZ 3 — Endüstriyel otomasyon modülleri (`tool_cards/`)

Her modül `@card_tool` ile kayıtlı, UI'da kart, sohbetten çağrılabilir. Uzun işler `jobs.py` üzerinden.

| # | Modül | Dosya | Mevcut koddan yararlanma |
|---|---|---|---|
| 1 | Sac açınım DXF/DWG (isim şablonu `{PartNo}_{Thickness}_{Material}_{Qty}`) | `tool_cards/sheetmetal.py` | `sw_batch` DXF export + ad deseni |
| 2 | Sac raporu (kalınlık, açınım en/boy, büküm sayısı, malzeme, ağırlık → XLSX/CSV/HTML) | `sheetmetal.py` + `tool_cards/report_writer.py` | kesim listesi okuma |
| 3 | Profil kesim optimizasyonu (1D bin-packing: FFD + küçük işlerde tam arama, testere payı, stok boyları) | `tool_cards/cut_optimizer.py` (saf Python) + `weldment.py` | `export_cut_list` |
| 4 | Otomatik teknik resim (3 görünüş + izometrik, merkez çizgileri, temel ölçü) | `tool_cards/drawings.py` | `create_drawing` genişletilir (`InsertModelAnnotations3`, `InsertCenterLine`) |
| 5 | Toplu PDF (tek/ayrı) | `drawings.py` | `create_drawings` + pypdf |
| 6 | Toplu antet değiştirme (`.slddrt`) | `drawings.py` | yeni (`SetupSheet5`/`ReloadTemplate`) |
| 7 | QR kod (özelliklerden, resmin köşesine) | `tool_cards/qr.py` | yeni (`qrcode` paketi, `InsertPicture`) |
| 8 | Resimli BOM (thumbnail, seçilebilir kolon, XLSX/HTML) | `tool_cards/bom.py` | `export_bom` + `SaveBMP`/önizleme |
| 9 | Grafiksel montaj ağacı (UI içinde) | `tool_cards/assembly_tree.py` + `ui/js/widgets.js` ağaç | `inspect_assembly_tree` |
| 10 | RAL / Pantone / RGB kartelası | `tool_cards/colors.py` + `ui/data/ral_classic.json`, `pantone_basic.json` | `set_color` (DSPBR albedo) |
| 11 | Kısayollar: çoklu bileşen ekle, dosya bilgisi/tarihçe, Nerede Kullanıldı (klasör tarama), konumu aç; **SQLite indeks + arama** | `tool_cards/shortcuts.py`, `tool_cards/file_index.py` (SQLite FTS5, `output/index.db`) | `insert_component`, `/api/open` |
| 12 | Toplu özel özellik (şablonlu, PDM/ERP uyumlu) | `tool_cards/properties.py` | `set_properties_bulk`, `properties_table` |
| 13 | Toplu sınırlandırma kutusu → stok ölçüsü özelliği | `tool_cards/bbox.py` | `inspect`/bbox |
| 14 | Gelişmiş kaydetme (görev zinciri) | `tool_cards/save_chain.py` + add-in olayı | yeni: C# `FileSavePostNotify` → `POST /api/events/saved` |
| 15 | Toplu format dönüştürücü (STEP, IGES, 3DPDF, JPG/PNG, STL, DXF, PDF; klasör/isim kuralı) | `tool_cards/convert.py` | `export_files` |
| 16 | Toplu İşlemler Merkezi (14 işlem, checkbox) | `tool_cards/batch_center.py` | `run_batch` motoru |

Batch Center işlemleri (her biri `batch_center.py` içinde küçük bir fonksiyon): birim değiştir, görüntü kalitesi, özel özellik mimarisi, kesim listesi oluştur/güncelle + sil, görünüm oryantasyonu, Toolbox bayrağı, teknik resim görüntü kalitesi, tüm konfigürasyonları güncelle, sınırlandırma kutusu ekle + sil, kozmetik diş yükselt, özel makro (`.swp` → `RunMacro2`, `.py` → `code_guard` süzgeçli), unsur ağacı yeniden adlandırma (şablon).

**Değişen dosyalar:** `sw_tools/__init__.py` (araç kaydı), `server.py` (`/api/events/saved`, indeks arama `/api/index/search`), `addin/NadiroForge.AddIn/SwAddin.cs` (kaydetme olayı → HTTP; add-in yeniden derlenir, `install_addin.bat` yönetici izni ister, onu siz çalıştırırsınız), `backend/requirements.txt` (`qrcode`), `tool_router.py` (kategori anahtar kelimeleri).

**Onay kuralı:** dosya yazan/çok dosyaya dokunan işler (>3 dosya) mevcut önizleme + onay kartıyla (`agent.confirm_bulk_ops`).

**Test**
- Birim: `test_cut_optimizer.py` (bilinen optimum, fire, testere payı, stoktan uzun parça hatası), `test_qr.py`, `test_file_index.py` (geçici klasörde sahte özelliklerle), `test_report_writer.py`, `test_name_template.py`, `test_colors.py` (RAL→RGB).
- Canlı: örnek sac montajı → DXF + rapor; kaynaklı şase → kesim planı; 3 çizim → toplu PDF + antet + QR; Batch Center 3 işlem × 5 dosya.

---

## FAZ 4 — Design Table ve parametrik yönetim

**Yeni dosya**
- `tool_cards/params.py` (veya `sw_params.py`): `read_parameters()` → boyutlar (`D1@Sketch1`, değer, mm), denklemler/global değişkenler, mevcut Design Table (`GetDesignTable` → `Attach`, hücreler; Excel açtırmadan okumak için `DesignTable.GetEntryText` / `GetRowCount`), özel özellikler; `update_parameters(changes, rebuild=True)` → `SetSystemValue3` + `EditRebuild3`/`ForceRebuild3`, sonuç `get_model_state`; `add_configuration_from_params(name, changes)` → Design Table'a satır ekleme (`DesignTable.AddRow`/`UpdateTable`), tablo yoksa `InsertDesignTable` ile oluşturma.

**Değişen dosyalar**
- `sw_edit.py`, `sw_extra.py` — mevcut `list_dimensions`, `list_equations`, `set_dimension`, `add_configuration` yeni modüle yönlendirilir (araç adları aynı kalır, eski sohbetler bozulmaz).
- `agent.py` / `tool_router.py` — "kalınlığı 12 yap, deliği Ø30 yap, yeni konfigürasyon" gibi istekte boyut adlarını okunur adlarla eşleme (mevcut adlı ölçüler).
- `ui/js/tab_params.js` — düzenlenebilir tablo (Boyutlar / Denklemler / Design Table / Özellikler alt sekmeleri), "Uygula + Yeniden oluştur", "Yeni konfigürasyon olarak ekle".

**Risk:** PROGRESS.md'ye göre SW 2027'de konfigürasyon başına denklem yazmak çöküyordu. Design Table yolu bunu aşmak için kullanılır; çökme tekrarlarsa konfigürasyon başına `SetSystemValue3(…, swSetValue_InSpecificConfigurations)` yoluna düşülür.

**Test**
- Birim (mock): boyut adı eşleme, değişiklik doğrulama (negatif/sıfır ret), tablo satırı üretimi.
- Canlı: L braket kalınlık 10→12, delik Ø30, "B" konfigürasyonu; yeniden oluşturma hatası 0, bbox değişti.

---

## FAZ 5 — Render Stüdyosu (`render_studio/`), 8 GB VRAM uyumlu

> **Karar (2026-12-13, Nadiro):** Ana motor yalnız Blender Cycles (OptiX); Visualize bağlantısı yok. Setup'a motor girmez: Render sekmesi taşınabilir Blender'ı isteğe bağlı tek tıkla uygulama verisine indirir. Renk, görünüm ve malzeme SolidWorks'te seçilir ve render'a aynen taşınır (tek tip iş akışı, Render sekmesinde ayrı malzeme seçici yok). Yapay zekâ ekleri de yalnız isteyene indirilir. Kamera: varsayılan olarak SolidWorks'teki aktif görünümün kamerası (yön, yakınlaştırma, perspektif/ortografik) alınır; Render sekmesinde basit seçenekler: Perspektif/Ortografik, odak uzaklığı 24/35/50/85 mm, standart görünümler (izometrik/ön/üst) ve isteğe bağlı alan derinliği. Sekme hiç bilmeyen biri için tasarlanır: açı seçimi tıklanır küçük resimler/görünüm küpü (ön, arka, üst, izometrik köşeler, üç çeyrek "vitrin" açısı), lensler sade sözlerle ve küçük önizlemeyle, perspektif/ortografik tek cümlelik açıklamayla; varsayılanlar tek tıkla iyi render verecek şekilde.

**Yeni dosyalar**
- `render_studio/capture.py` — SW'den yüksek çözünürlüklü temiz görüntü (`SaveAs` PNG, arka plan beyaz/tek renk, kenar görünümü), derinlik/kenar referansı (kenar: OpenCV Canny; derinlik: geçici STL → `trimesh`/`pyrender` z-buffer), opsiyonel STL/OBJ dışa aktarma.
- `render_studio/studio_mode.py` — Hızlı PBR: Blender varsa headless EEVEE (`render_studio/blender_scene.py`, ortam şablonları), yoksa `pyrender` (+ OSMesa/EGL değil, Windows'ta pyglet ofscreen) ile 3 noktalı ışık; o da yoksa SW görüntüsü + yumuşak gölge + zemin kompozit (her zaman çalışan son çare).
- `render_studio/ai_mode.py` — diffusers img2img + ControlNet (canny/derinlik) ile geometriyi koruyarak fotogerçekçi render. VRAM'e göre otomatik profil: 8 GB → SD 1.5 + ControlNet, fp16, `enable_model_cpu_offload`; ≥12 GB → SDXL + ControlNet. ComfyUI kuruluysa (`127.0.0.1:8188`) onun API'si tercih edilir. Kurulu değilse "kur / atla" seçeneği.
- `render_studio/environments.py` — Beyaz Stüdyo, Endüstriyel Atölye, Fabrika Zemini, Karanlık Showroom (ışık + prompt + arka plan ayarları).
- `render_studio/postprocess.py` — şeffaf PNG (SW alfa kanalı varsa doğrudan; yoksa `rembg`), revizyon promptu (önceki ayar + "ışığı sıcak yap" → parametre/prompt güncelleme, yerel LLM ile).
- `render_studio/vram_guard.py` — render öncesi `lmstudio` modellerini boşalt, sonra geri yükle (mevcut `lmstudio.py` API'si).
- `scripts/render_worker/` — ağır bağımlılıklar exe'ye değil ayrı `.venv_render`'a (`.venv_cad` modeli gibi); backend alt süreçle çağırır. Böylece exe şişmez, kurulmamışsa diğer her şey çalışır.

**Değişen dosyalar:** `server.py` (`/api/render/*`), `ui/js/tab_render.js` (tek tık render, ortam seçimi, malzeme/prompt, revizyon, şeffaf PNG indir), `config.json` (`render` bölümü), `start_nadiroforge.bat` (render worker yalnız kontrol edilir, başlatılmaz).

**İndirme:** hiçbiri otomatik değil. `render_studio/models.json`: VRAM seviyesine göre (4/6/8/12/16+ GB) önerilen modeller, boyut ve gereksinim; sekmede listelenir, kullanıcı isterse tek tıkla indirir. Blender isteğe bağlı.

**Test**
- Birim: ortam şablonu → prompt, VRAM profili seçimi (8/12/16 GB), alfa çıkarma (sentetik görüntü).
- Canlı: L braket → stüdyo modu (<10 sn), AI modu (16 GB kartta SDXL, ayrıca 8 GB profiliyle zorlanmış deneme), şeffaf PNG; render sonrası LM Studio modelinin geri yüklendiğini kontrol.

---

## FAZ 6 — Test, doğrulama, exe paketleme

- `backend/tests/` — SW'siz pytest: CAD-IR, VBA sanitizer, cut optimizer, QR, SQLite indeks, rapor yazıcı, araç kaydı, render profilleri (Faz 1-5'te yazılanlar + mevcut 86 test).
- `backend/tests/run_live_benchmarks.bat` + `live_benchmarks.py` — 4 senaryo: 3 görünüşlü L braket, sac + DXF + rapor, Design Table güncelleme, Batch Center (5 dosya). Açılan belgeleri kaydetmeden kapatır (`scripts/bench/close_all.py`). Sonuç `output/bench/live_YYYYMMDD.md`.
- `nadiroforge.spec` — `tool_cards`, `render_studio` (hafif kısmı), `ui/js`, `ui/data`, `qrcode`; render ağır bağımlılıkları hariç (ayrı venv).
- `build_exe.bat` — testler → PyInstaller → duman testi (`/api/health` + `/api/cards/catalog`).
- `PROGRESS.md`, `README.md` güncellenir; proje hafızası güncellenir.

---

## Çalışma şekli
- Faz sırası 1 → 6; her faz sonunda: birim testler + mümkünse canlı SW testi + kısa rapor + yerel git commit (push yok).
- Canlı SW testleri için SolidWorks'ü 3DEXPERIENCE Launcher'dan sizin açmanız gerekiyor (COM ile başlatılamıyor).
- `install_addin.bat` (Faz 3'teki kaydetme olayı için) yönetici izni ister; onu siz çalıştırırsınız.

# NadiroForge AI — PROGRESS

STATUS: PROJECT_COMPLETE

> Bu dosya projenin tek doğruluk kaynağıdır. Her adım bitince `[x]` yapılır ve altına teknik not eklenir.
> `auto_resume.ps1` bu dosyayı okuyarak kaldığı yerden devam eder.

## Ortam (2026-12-05 tespit)
- Python 3.11.9 (`%LOCALAPPDATA%\Programs\Python\Python311`), uv mevcut
- .NET SDK 10.0.404 + VS 2022 Community MSBuild (net48 hedefi NuGet referans paketleriyle derlenir)
- LM Studio `lms` CLI: `%USERPROFILE%\.lmstudio\bin\lms.exe`
- SolidWorks 2027 (`C:\Program Files\Dassault Systemes\SOLIDWORKS Apps 2027\SOLIDWORKS\`), interop DLL'leri `api\redist`
- WebView2 Runtime 158 kurulu
- GPU: RTX 5070 Ti (Windows 4 GB raporluyor, uint32 sınırı) — mimari yine de 4 GB VRAM bütçesine göre kuruldu
- LM Studio modelleri: `qwen3.5-4b-ud@q4_k_m` (2.82 GB, vision mmproj'lu) → hem Coder hem Vision için uygun; `gemma-4-e4b-it-ud@q4_k_m` (5.33 GB) 4 GB'a sığmaz

## Faz 1 — Altyapı
- [x] `D:\NadiroForge_AI` klasör yapısı (backend, rag, addin, ui, scripts, logs)
- [x] `PROGRESS.md`
- [x] `scripts\auto_resume.ps1` (varsayılan: güvenli mod, kısıtlı araç listesi; `-Unsafe` ile `--dangerously-skip-permissions`)
- [x] `NadiroForge_AutoBuild` saatlik görev — kullanıcı "Tam yetki modu" seçti; `register_task.ps1 -Unsafe` ile kuruldu ve doğrulandı (Status: Ready). PROGRESS.md son 30 dk içinde değiştiyse çalışmaz (aktif oturumla çakışmasın diye).

## Faz 2 — API dizini (RAG)
- [x] API dizini kaynağı: kurulu SolidWorks tür kütüphaneleri + kendi örneklerimiz (2026-12-14'te yenilendi; dizin ilk açılışta bu bilgisayarda kurulur, pakete hazır veri girmez)
- [x] .md / .cs / .vba / .vb parçalama — index.md içindeki code-snippet etiketleri koda açılıyor, ~1800 krk + 200 örtüşme
- [x] CPU `all-MiniLM-L6-v2` ile ChromaDB indeks (`rag\chroma_db`) — 1385 parça, 168 sn (`rag\build_index.py`)
- [x] Test sorgusu (extrude sorgusu → MultiBoss-Extrude, skor 0.55). Sonuçlar sayfa bazında tekilleştiriliyor.

## Faz 3 — Backend
- [x] `.venv` + bağımlılıklar (torch CPU, mcp 2.x → `MCPServer`)
- [x] `config.json` + model eşleme (`lms ls --json`): coder=qwen3.5-4b q4_k_m, vision=gemma-4-12b-qat (bütçeye sığmadığı için kısmi GPU offload ~0.5)
- [x] LM Studio istemcisi + VRAM swap yöneticisi — canlı doğrulandı (coder tool-call `new_part`; vision test görselini doğru okudu, 54 sn)
- [x] SolidWorks COM araç katmanı + Undo — canlı testte HATA YOK. Geç bağlama SW'de çalışmadığı için makepy (sldworks.tlb) tipli sarmalayıcılar kullanılıyor. Undo: SW undo nesnesi + özellik ağacı anlık görüntüsü ile tam geri alma (8 → 0 özellik). Not: 3DEXPERIENCE sürümü COM ile başlatılamıyor, kullanıcı açmalı.
- [x] MCP sunucusu (stdio / --mcp-http :8766) + FastAPI (HTTP + WebSocket, :8765)
- [x] Text-to-CAD ajan döngüsü (RAG bağlamlı, görsel self-heal, dinamik kod onayı)
- [x] Photo-to-CAD pipeline (Vision → JSON → Coder)
- [x] Birim testleri (pytest) — 15/15 geçti
- [x] Üst seviye araçlar (create_box, create_cylinder, add_hole) — 4B model için; Text-to-CAD örneği 3 çağrıda doğru
- [x] Photo-to-CAD deterministik plan (geometry_to_plan) — test çiziminden plaka + 2 delik doğru

## Faz 4 — SolidWorks Task Pane Add-in
- [x] C# net48 COM add-in (ISwAddin) + Task Pane (CreateTaskpaneView3 + DisplayWindowFromHandlex64, ikonlar çalışma anında üretiliyor)
- [x] WebView2 kontrolü + dark UI (Sohbet, Foto, Log, Undo, Ekran Görüntüsü, Makro Kaydet, STEP/DXF) — tarayıcıda 380 px genişlikte test edildi; backend kapalıysa çevrimdışı sayfa + 'Backend'i Başlat'
- [x] Derleme (dotnet build -c Release, 0 hata)
- [x] `install_addin.bat` / `uninstall_addin.bat` (RegAsm /codebase) yazıldı — KULLANICI çalıştırmalı (UAC yönetici onayı)

## Faz 5 — Çalıştırma ve Paketleme
- [x] `start_nadiroforge.bat`
- [x] `build_exe.bat` + `nadiroforge.spec` (PyInstaller, `sys._MEIPASS`) — exe derlendi (823 MB), /api/health + /ui + RAG exe'den doğrulandı
- [x] `README.md`
- [x] Uçtan uca entegrasyon testi — UI→backend→LM Studio→ajan→SolidWorks zinciri (Text-to-CAD + Photo-to-CAD + Geri Al) geçti. KULLANICIDA KALAN: `install_addin.bat` (UAC) sonrası Task Pane sekmesinin SolidWorks içinde görünmesi.
- [x] Tamamlandı

## Donanım profili — 8 GB VRAM + 32 GB RAM (2026-12-05)
- [x] Minimum donanım 8 GB VRAM + 32 GB RAM; `hardware.py` ile algılama + uyarı (log, UI, /api/hardware)
- [x] `vram_budget_gb: "auto"`, 16K bağlam, 4096 token, 900 sn istek zaman aşımı, 16 ajan adımı
- [x] Önerilen modeller 7B'ye yükseltildi (Qwen2.5-Coder-7B, Qwen2.5-VL-7B)
- [x] Canlı test: Text-to-CAD 4 araç / 198 sn, Photo-to-CAD 171 sn (gemma-4-12b tam GPU)
- [x] .exe yeniden derlendi (parametrik araçlar dahil)

## Parametrik modelleme (2026-12-05)
- [x] Denklem araçları: set_global_variables, link_dimension, list_equations, list_dimensions (EquationMgr.Add2)
- [x] Standart parçalar: cıvata/somun/pul (ISO), rulman 60xx/62xx, flanş EN 1092-1 PN16 — ölçüler global değişkenlere bağlı, flanş delik adedi dairesel çoğaltma ile parametrik
- [x] Canlı test: 5 parça + değişken değiştirme + Geri Al; ajan testi DN80 flanş 193 sn
- [x] Düzeltme: extrude_cut yön çevirme yeniden denemesi artık gerçekten yönü çeviriyor (through_all dahil)

## Montaj, STEP ve üretim çıktıları (2026-12-05)
- [x] Arayüzde kaynak gösterimi yok (RAG yalnızca arka planda)
- [x] Montaj araçları: new_assembly, insert_component, open_document, list_components, list_component_faces, add_mate, check_interference
- [x] build_assembly_structure: proje tanımından parça + alt montaj + ana montaj ağacı
- [x] import_step: 3D Interconnect bağı koparma + FeatureWorks (comtypes, vtable arayüzü) + daire ölçüleri + global değişkenler; arayüzde STEP yükleme (/api/import)
- [x] export_bom (CSV+XLSX), create_drawing (ISO 1. açı + PDF), set_material, get_mass_properties, set_custom_properties, save_document
- [x] Canlı testler + ajan testi geçti; exe'ye comtypes/openpyxl eklendi

## Ölçü tablolu teknik resim → parametrik parça (2026-12-05)
- [x] Hız: LM Studio isteklerinde `reasoning_effort: "none"` (gemma düşünme modu kapalı) + ilk kullanımda modeli doğru GPU ayarıyla yeniden yükleme. TEKA görseli: 328 sn + geçersiz JSON → ~45 sn uçtan uca
- [x] Sağlam JSON: kod bloğu ayıklama, kesik JSON'u kapatma, sondaki virgül onarımı, bir kez sıkı tekrar
- [x] param_drawing.py: tablo okuma (kesirli diş → G/BSP diş dibi matkap çapı), eşleme doğrulama/onarım, dağıtıcı kuralı (büyük diş = ana kanal, küçük diş = N çıkış, d = N-1 bağlantı deliği)
- [x] create_parametric_part: global değişkenler + denklemler, doğrusal çoğaltma (yön kontrolü silindir yüz sayımıyla), adet<2 satırlarda IIF ile bastırma
- [x] apply_table_row ("TEKA6 yap"), export_table_family (her satır ayrı SLDPRT); tablo JSON + "NF_Tablo" özel özelliği
- [x] Canlı test: TEKA2/4/6/10 boy ve delik adetleri doğru, yeniden oluşturma hatası 0, 9 dosya dışa aktarıldı
- Not: SolidWorks konfigürasyonlarına satır başı denklem yazmak SW 2027'de iç hataya ve çökmeye yol açtı; varsayılan kapalı (`make_configurations`), satırlar değişkenlerle uygulanıyor

## Genel otomasyon ürünü (2026-12-05 / 2026-12-10)
- [x] sw_batch.py: toplu dışa aktarma (STEP/STL/PDF/DWG/DXF, sac açınım DXF, ad deseni {name}/{Özellik}), toplu teknik resim + tek PDF (pypdf), toplu özellik/malzeme, Excel özellik tablosu dışa/içe aktarma, proje kopyalama (kendi Pack and Go: kopya + ReplaceReferencedDocument; SW GetPackAndGo pywin32'de çalışmıyor)
- [x] Sac metal: U/L/Z/düz sac (InsertSheetMetalBaseFlange2), açınım DXF (ExportToDWG2); kaynaklı çerçeve (InsertStructuralWeldment5, 3'lü düğümde segment başına grup), kesim listesi (yerelleştirilmiş özellik adları)
- [x] Konfigürasyonlar: listele / ölçü değerleriyle ekle (SetSystemValue3 seçenek 3) / etkinleştir; delik deseni (ızgara, dairesel)
- [x] tool_router.py: istekteki anahtar kelimelere göre 57 araçtan alt küme seçilir (küçük model doğruluğu)
- [x] Bellek koruması: ağır araçlardan önce boş commit < 6 GB ise LLM boşaltılır (SW "bellek kritik" penceresi COM'u kilitliyordu)
- [x] Çok görünüşlü teknik resim / el çizimi → parça: drawing_views.py (şekil sözlüğüyle görünüş okuma, ölçü uzlaştırma, 1./3. açı eşleme, delik onarımı) + sw_views.py create_from_views (ön profil ekstrüzyon + yan/üst siluet kesimi + görünüş delikleri). Küçük görseller 1400 px'e büyütülüyor
- [x] Canlı: L braket (26 sn, 50x75x35, Ø25 yay merkezinde), elle çizilmiş delikli plaka 120x80x8 R10 4xØ10, U profil 60x40x100 + 2xØ8; ölçü tablolu çizim (TEKA) hâlâ doğru
- [x] execute_dynamic_api_code: Python diye gönderilen VBA kodu (ör. `swModel.ClearSelection2 True`) VBA olarak çalıştırılıyor
- [x] Sade arayüz: tek sohbet ekranı, ＋/sürükle-bırak/Ctrl+V ile görsel veya STEP eki, öneri kartları, ilerleme satırı, ⋯ menüsünde doğrulama/makro/kayıt/ayarlar; çıktı dosyası bağlantısı Gezgin'de açar (/api/open)
- Sınır: silüet yöntemi prizmatik parçalar içindir; eğik yüzler, iç cepler (görünüşte gizli çizgi) ve döner parçalar henüz yok

## SolidNadiro: MecAgent benzeri deneyim (2026-12-10)
- [x] Marka: SolidNadiro logosu (ui/logo.svg, add-in Task Pane simgesi, ICO), başlıklar SolidNadiro AI
- [x] Makro yalnızca istenince (tool_router MACRO_RE): save_macro, run_macro_file, execute_dynamic_api_code sadece makro isteklerinde; RAG (API dokümanı) yalnızca makro modunda; sohbete .swp/.swb/.bas ekleme -> /api/macro/run
- [x] Hız: fastpath.py (dil modelsiz blok/silindir/delik/radyus/pah ve ölçü düzenleme, 3-7 sn), LM Studio adresi 127.0.0.1 (localhost IPv6 gecikmesi 2 sn/bağlantı), çoklu araç çağrısı, otomatik görsel doğrulama kapalı, teknik resimde tek görsel okuma. Metin isteği 49 sn -> 10 sn, teknik resim 26 sn -> 13 sn
- [x] Düzenlenebilir modeller (sw_edit.py): adlı ölçüler + okunur özellik adları, set_dimension, list_features, delete_feature, rename_feature; FeatureByName IPartDoc üzerinden
- [x] Sohbet hafızası (son 6 alışveriş, output/chat/memory.json) + kalıcı ekran geçmişi + DELETE /api/history ve 🗑 düğmesi
- [x] Torna parçaları: create_revolved_part (kademeli mil, burç, flanş; merkez deliği, delik çemberi); teknik resimde "stepped" görünüş ya da daire+dikdörtgen -> döndürme
- [x] Cepler ve kör delikler: görünüş içi cepler, derinlik diğer görünüşten; kenara dayanan çizgi cep sayılmıyor; PCD ölçüsüne oturtma
- [x] Kod incelemesi: pyflakes temiz; delik deseninde kenar payı artık adımı (pitch) geçersiz kılıyor; aynı araç 2 kez başarısız olursa model atlıyor
- [x] Canlı: flanş, kademeli mil, cepli blok el çizimleri + L braket, plaka, U profil, TEKA tablo regresyonu geçti; 20 birim testi

## Karmaşık resimler, makine, bulut (2026-12-10)
- [x] drawing_csg + sw_csg: genel parça kurucu (torna + kutu/silindir ekle/kes + mirror); flanşlı burç doğru ölçülerle kuruldu (104x70x87)
- [x] Derin düşünme: bütün sayfa + 4 yakın çeyrek -> analiz -> özellik listesi; UI 🧠 düğmesi, /api/agent/settings
- [x] gemma-4-12b bu resmi okuyamıyor (kesiti ters, kulak/kama yanlış). Qwen3.8-27B Q4_K_M (17.7 GB) indirildi ve denendi: o da yanlış okudu, 16 GB kartta kısmi offload ile 7 dk (iç düşünme açıkken 25+ dk). Varsayılan yine sığan model (offload_allowance 0); Qwen ayarlardan seçilebilir. Qwen4-35B-A3B en az 28-36 GB, sığmıyor
- [x] create_turned_part: anlamsal torna şeması (kademe, kanal, delik, kama, çatal/düz kulak, delik çemberi) -> kod geometriyi hesaplar. Yerel Gemma sohbette tarif edilen flanşlı burcu 40 sn'de doğru kurdu (resimden okuma hâlâ yerel modelde yanlış; bulut ya da not/düzeltme gerekir)
- [x] Donanıma göre model: açılışta yüklü modellerden ekran kartına sığan en güçlüsü otomatik
- [x] Bulut API (cloud.py): anthropic/openai/gemini/openrouter/custom, DPAPI anahtar, otomatik model seçimi, auto/cloud/local modu, yerel başarısızsa bulutla tekrar, token sayacı
- [x] İnternet araştırması (sw_web: DuckDuckGo, bot doğrulamasında Wikipedia API), makine tasarımı akışı (araştır -> ürün ağacı -> montaj -> BOM)
- [x] create_drawing aktif belge teknik resimse açık parçayı kullanıyor; "yanlış" gibi belirsiz şikâyette araç çağrılmıyor
- [x] build_part parametric=true: adlı ölçüler + global değişkenler (denklemler)
- [ ] Bulut uçtan uca: anahtar olmadan denenemedi (model seçimi birim testli)

## Notlar
- Otonom oturum için: SolidWorks kapalıysa canlı SW testini deneme, bekle. Eklenti kurulumu yönetici izni ister, otomatik yapma.
- Git: yerel depo, uzak depoya push YOK (kullanıcıya sorulmadan).

## Yerel teknik resim okuma hattı (drawing_pipeline.py)
- [x] Bulut yok kuralı: okuma tamamen yerel. OpenCV ile görünüş ayırma (çerçeve/antet atılır), RapidOCR (PaddleOCR modelleri, ONNX) ile yatay + dikey ölçü okuma
- [x] Ölçü çizgisi zinciri + ölçek (px/mm) tespiti, ölçülerin alttan/eksenden mm konumu
- [x] Taralı kesitten dönel profil doğrudan ölçülür (dış/iç çaplar ve yükseklikler OCR ölçülerine oturtulur); üstten görünüşteki simetrik ölçülerden çatal boşluğu ve plaka kalınlığı, kama ölçüsü OCR'den
- [x] Görsel model (Gemma 12B) yalnızca görünüş başına yorum + kulak/kama gibi anlam için; flanşlı burç resimden 56 sn'de doğru (kanal 64 vs 65, 1 mm sapma)
- [ ] Taralı kesiti olmayan karmaşık prizmatik resimler hâlâ eski görünüş yöntemiyle; aynı ölçüm yaklaşımı (siluet + ölçü çizgisi) oraya da taşınabilir

## MecAgent seviyesine yükseltme (2026-12-10)
- [x] Faz 1: `get_model_state` (unsur hata kodları, gövde, dış ölçü, yüz/kenar), her geometri adımından sonra ajana "[model durumu]" geri beslemesi, planlayıcı (`planner.py`), arayüzde canlı plan listesi (⏳/✅/🔄/❌)
- [x] Faz 2: CAD-IR (`cad_ir.py`, Pydantic `CADBlueprint`): eskiz öğeleri line/arc_3pt/tangent_arc/circle/rect/slot, uzatma/kesme/döndürme/radyus/pah/sac; ön kontrol (kapalı kontur, pozitif ölçü, kesim gövde içinde, görünüş çapraz kontrolü, dış ölçü)
- [x] Faz 3: `sw_tools/` paketi; `engines.py` (3 noktalı/teğet yay, kanal, merkez dikdörtgen, `build_blueprint`), `selection_engine.py` (yüz normal+nokta, kenar kutu/eksen/paralel); radyus/pah sözlük seçici kabul eder
- [~] Faz 4: ölçü çizgisi silme (ölçek tutarlı olanlar), Ø/R leader silme, "@"->Ø; iki yönlü asimetrik kesim/uzatma hatası (delikler 1 mm kesiliyordu) düzeltildi. Test seti SolidWorks çökünce yarıda kaldı; sonuçlar girdiye çok duyarlı (son tam tur: plaka, u_kanal, kademeli_blok, t_profil boyut doğru; L braket, flanş, kol, çapraz delik, cepli plaka sorunlu)
- [x] Faz 5: `add_edge_flange` (canlı denenmedi), `set_bend_state`, `.py` makro çıkışı
- [x] Faz 6: `code_sanitizer.py` (VBA/C# -> Python), 3 denemeli kod onarım döngüsü, niyet sınıfı (`tool_router.intent`)
- [x] Faz 7: `tests/test_cad_ir_and_sanitizer.py` (birim 33/33), `tests/run_live_benchmarks.bat` (canlı 3/3: L braket, sac U + DXF, metin komutu); exe yeniden derlendi
- Çizim test düzeneği: `scripts/bench/bench.py` (dev backend :8770 + SolidWorks açık)
- 2026-12-10 (devam): Faz 4 test seti 5/10 (plaka, U kanal, kademeli blok, kol, T profil; kanal bağlantı 0.7 mm ile kıl payı). Dışarıdan oklu küçük ölçüler uzatma çizgisi aralığından ölçülüyor; ok ucu ile ölçü çizgisi doğrulama; profil görünüşü dikdörtgen olmayan siluetten seçiliyor. Koyu zeminli CAD ekranları ve sararmış taramalar normalize ediliyor.
- İnternet test resimleri: `output/test_inputs/web/` (Wikimedia Commons, kamu malı / CC BY-SA). Tarihi/inç ve fotoğraf olanlarda deterministik okuyucu güvenle "sonuç yok" diyor (VLM yoluna düşer); modern DIN kesit resminde (web01) ölçüler doğru okunuyor ama döner kesit henüz kurulamıyor.
- Kenar flanşı: SolidWorks API eskizli kenar flanşı boş geometri üretiyor; boşsa geri alınıyor, blueprint'teki EdgeFlange'ler taban profiline segment olarak ekleniyor (canlı: U profil 104x32x60).
- Testler (bench + canlı) açtıkları tüm belgeleri kaydetmeden kapatıyor (`scripts/bench/close_all.py`).
- Açık kalanlar: L braket üst görünüş delikleri, cepli plaka cep derinliği, flanş (dairesel profil + ince yan görünüş), çapraz delik (ölçü çizgisi kutuyu kapatıyor), döner kesitli parçalar.
- 2026-12-10 (gece): Test seti 9/12 (mil, burç eklendi). Döner parça okuyucu (`_turned`: eş merkezli uç görünüşü + yan siluet -> revolve), üçüncü görünüş delikleri, ince görünüşler, eğik OCR'ın dev kutu hatası filtresi.
- "Eğitim": LoRA yerine (16 GB VRAM'de 12B görsel modelin ince ayarı sınırda ve yüzlerce örnek ister) SolidWorks'te doğrulanmış parçalardan few-shot kütüphanesi (`fewshot_data.py`, `scripts/bench/make_fewshot.py` ile yeniden üretilir) ve teknik resim okuma kuralları (`fewshot.RULES`) VLM istemlerine ekleniyor.
- `_extrude_range`: düzlemi kesen aralık artık negatif ofsetten tek yönde (geri alma yok; geri alma grubunda önceki unsurları siliyordu).
- Açık: cepli plaka (gizli çizgi olmadan cep derinliği belirsiz), flanş (test düzeneği etiket çakışması), L braket ±%4 hacim.
- 2026-12-11: Açık kaynak CAD yöntemleri eklendi (docs/acik_kaynak_cad_arastirma.md). CadQuery `.venv_cad` (ayrı, AST süzgeçli), araçlar `text_to_cad` / `photo_to_cad` / `cadquery_build` -> STEP -> SolidWorks. Zero-to-CAD-Qwen3-VL-2B orijinal ağırlıkları `models_ext/zero2cad_2b` (transformers, çevrimdışı, USE_HUB_KERNELS=NO). LM Studio GGUF sürümü ince ayarı kaybediyor (kullanılmıyor). Fotoğraftan CAD: 8 gri görünüşte iyi (4 örnekten 2 tam, 2'de bir ölçü kaçık), tek/gerçek fotoğrafta başarısız. FeatureWorks lisansta yok: STEP tek gövde olarak gelir. Ölçü tutarlılık uyarısı (`dim_check`).
- 2026-12-11: Zoo (KCL, kod = kaynak, Zookeeper sohbetle düzenleme) ve AdamCAD/CADAM (LLM -> OpenSCAD, parametre kaydırıcıları) incelendi. Eklenen: `text_to_cad` önce plan, sonra bizim özellik listesi (SolidWorks'te gerçek özellikler, bbox geri beslemeli), olmazsa CadQuery; `cadquery_set_params`, `cadquery_revise`; büyük model rolü `models.coder_big` = qwen/qwen3.8-27b (kısmi GPU). Kulaklı braket yazıdan birebir (hacim 42.41 cm³) ~6.5 dk; gemma-12b başaramadı. Yavaş araçlara 30 dk zaman aşımı.
- 2026-12-11: Türkişi CAD Hub (yalnız Discussions, kod yok) ve turkisi-cad-agent (Apache-2.0; şartname -> modelle -> ölç -> incele döngüsü, "ölçmeden onay yok", DFM bilgi kartları; SolidWorks adaptörü yok) incelendi. Eklenen: text_to_cad planı elle hacim hesabı yazıyor (VOLUME_MM3), kurulumdan sonra SolidWorks'te ölçülen hacimle %3 içinde değilse geri besleme turu; sonuçta `verify` tablosu. Dış ölçü artık "dış ölçü" ifadesinden ya da son AxBxC'den alınıyor. Flanşlı plaka: 1 turda doğru (56624 mm³ ölçülen / 56614 hesap), ~1,5 dk.
- 2026-12-11: TurkisiEngineering incelendi (turkisi-cad-agent, turkisi-cad-hub). Hub bir topluluk/kurs deposu (build123d mouse örneği), koda katkısı yok. cad-agent'tan alınan: `knowledge/` bilgi kartları (Apache-2.0, 51 dolu kart: DFM, tolerans/geçme, bağlantı, rulman, malzeme, mekanizma) -> `design_knowledge` aracı (anahtar kelime + yöntem eşlemesi, sayılar yalnız karttan); "ölçmeden onay yok" ilkesi -> `verify_part` aracı (bbox, hacim, kütle, gövde, delik çapı/sayısı; GEÇTİ/KALDI/ÖLÇÜLEMEDİ/AÇIK) ve text_to_cad'de elle hacim hesabı ile ölçülen hacmin karşılaştırılması. Canlı test: 80x40x20 blok + 2xØ8 delik doğru ölçüldü. Exe yeniden derlendi.

## Yükseltme v2 (2026-12-13) — plan: UPGRADE_PLAN_V2.md
- [x] Faz 1: 5 sekmeli sade arayüz (Ajan, Resimden CAD, Araçlar, Parametreler, Render). `ui/app.js` modüllere bölündü (`ui/js/`), hızlı komut şablonları `ui/data/prompt_templates.json`. araç kartı kaydı `backend/nadiroforge/tool_cards/` (kart = ajanın aynı aracı), `jobs.py` (arka plan işleri, `/ws` `job` olayı), `/api/cards/*`, `/api/jobs`, `/api/params`, `/api/cloud/models`. Ayarlar: Yerel/Otomatik/Bulut, yerel modeller (büyük model dahil), bulut model listesi. Varsayılan yerel.
- Temizlik: build/, data_ext/zero2cad, tek seferlik scriptler, AutoBuild görevi ve scriptleri, eski loglar/çıktılar, `recommended_downloads`, pyflakes uyarıları. Eski plan `docs/UPGRADE_PLAN_v1.md`.
- Not: `config.json` bu makinede şifreli bulut anahtarı içeriyor; commit edilmiyor.
- [x] Faz 2: resimden parça kendini düzeltiyor. `cad_loop.build_verified` her kurulumdan sonra parçayı ölçer (`get_model_state` + `verify_part`: dış ölçü, delik çapı/adedi, gövde sayısı). Dış ölçüyü kısaltabilecek kesim varsa o eksen yalnız üst sınırla denetlenir. `/api/photo/preview`: görünüş kutuları, okunan ölçü sayısı, uyarılar (resim sekmesinde resmin üstünde). Ayar `photo.visual_check` (sekmede "Görsel kontrol"), `photo.heal_rounds` (3). Onay tablosu artık "Delik 2 · çap Ø" gibi satırlar gösterir; profil nokta koordinatları gösterilmez. `selection_engine.snap_selector`: 2 mm içinde en yakın kenar + uyarı.
- [x] Faz 5 (Faz 3'ten önce yapıldı): Render stüdyosu. Motor yalnız Blender Cycles; kurulum dosyasına girmez, Render sekmesinden indirilir (`tools/blender`, 387 MB). Renk/malzeme SolidWorks'ten okunur (DSPBR Albedo/Metallic/Roughness/Transparency; öncelik yüz > unsur > gövde > parça, montajda bileşen görünümü). Kamera: ekrandaki açı (Orientation3 sütunları) ya da hazır açılar; lensler 24/35/50/85 mm ve teknik (ortografik). Stüdyo fonları saydam render + düz renge bindirme (ton eşleme fonu grileştirmesin); görüntü dönüşümü "Standard" (SolidWorks renkleri birebir). `/api/render/options`, `/api/render`, `/api/render/blender/download`, `/api/render/gallery`; `jobs.start(..., progress=True)` -> `job_progress` olayı. Hızlı kalite 1-2 sn, Normal ~4 sn (RTX 5070 Ti, OptiX).
- [x] Render kalite revizyonu (2026-12-14): ince yüzey ağı (SolidWorks hassas STL, sapma ~boyut×1.2e-4, açı 0.06 rad; kaba tessellation gruplarına KD-ağaç + normal yönü ile eşlenir, mil/delik gibi çakışan yüzeyler karışmaz). Hafif bileşenler render öncesi çözülür (boş model.obj hatası). `materials.py`: 23 hazır malzeme (işlenmiş/fırçalı/parlak çelik, alüminyum, eloksal, galvaniz, döküm, pirinç, bakır, boyalar, plastik, kauçuk, cam, ahşap, beton), SolidWorks görünüm/malzeme adından otomatik seçim. Blender sahnesi: prosedürel doku (fırça izi, portakal kabuğu vernik, toz boya), kenar yuvarlatma (Bevel), açıya göre yumuşatma + ağırlıklı normaller, Khronos PBR Neutral ton eşleme, 2K Poly Haven HDRI (tools/blender/hdri, Blender'la birlikte ya da "İndir" ile), kesintisiz stüdyo fonu (cyclorama), softbox + siyah bayrak. Render sekmesi: "Malzeme ve renk" listesi (parça/gövde/bileşen), tıklayınca hazır malzemeler + RAL renkler + renk seçici; montajda "tüm kopyalara uygula"; "Seçileni getir" SolidWorks seçimini bulur. Seçimler belge yoluna göre saklanır. `/api/render/parts`, `/api/render/selected`. Önce/sonra: output/render/render_once_sonra.jpg.
- [x] Faz 3 · Modül 15 (2026-12-14): Toplu format dönüştürücü adım adım pencerede. Ortak toplu araç penceresi çatısı `ui/tool.html` + `ui/tools/batch_window.js` (1 Dosyalar: klasör/dosya/açık belgeler/etkin montaj, tür sayaçları, aynı adlı resimleri ekle; 2 Ayarlar: araca özel; 3 Çalıştır: canlı satırlar, durdur, hatalıları tekrar dene, klasörü aç). Dönüştürücü: biçim kartları, Gözat, ad şablonu {name} {config} {rev} {date} {Özellik}, tüm yapılandırmalar, biçim başına klasör, üzerine yazma. Arka uç `batch_ui.py`, `t_convert_file`, `/api/pick` (tkinter seçme penceresi), `/api/batch/*`, `/api/jobs/{id}/cancel`. Eklenti: `ToolWindow.cs` aracı SolidWorks'ün üstünde ayrı pencerede açar (install_addin.bat gerekir); eski eklentide panel içinde tam boy açılır. Canlı: 4 dosya × STEP/STL/PDF, 6 sn.

- [x] Faz 3 · kalan modüller (2026-12-14, gece): sac açınımı + sac raporu; PDF birleştirme (yer imli); resimli malzeme listesi (Excel, gömülü resim); toplu özel özellik (ekle/sil/yeniden adlandır, kuru çalıştırma); sınırlayıcı kutu (pay, yuvarlama, özelliğe yaz); profil kesim optimizasyonu (`cutopt.py`, en iyi uyum azalan, testere payı); otomatik teknik resim (ISO antet `SetupSheet5` görünüş öncesi ve sonrası, ölçek seçimi, izometrik); antet değiştir; kaydet ve çıktı al (revizyon artırma A→B, STEP/PDF); RAL renk kataloğu (`colors.py`, kendi renklerim); montaj ağacı şeması (resimli, adetli, yazdırılabilir HTML); dosya dizini ve arama (`file_index.py`, Türkçe harf sadeleştirme, Ctrl+K); toplu işlem merkezi (kalıcı geçmiş `jobs_history.json`, tekrar çalıştır, Ctrl+J). Tümü ortak toplu araç penceresinde (`ui/tools/data_tools.js`, `workflow_tools.js`).
- [x] Koloni / büyük montaj modu (2026-12-14): `colony_builder/` (`project_tree.json` atomik kayıt, mimar → işçi (CadQuery alt süreç, şablon standart parçalar) → kalite kontrol (bbox toleransı, 3 onarım) → montajcı (STEP + SolidWorks SLDASM köprüsü)). Yarıda kalırsa `resume_project` kaldığı yerden sürer. AI Ajan sekmesinde ağaç düğmesi: canlı ağaç, duraklat/devam, tekrar dene, montajı birleştir, SolidWorks'e aktar. Projeler `projects/`. Model olmadan "Örnek proje" (FakeLLM). Canlı: 9 benzersiz parça / 36 adet / 3 montaj, SolidWorks'te 39 bileşen. `tests/test_colony_builder.py` 7/7.
- [x] Faz 4 (2026-12-14): Konfigürasyon tablosu (Design Table). `design_table.py` (denetim: sıfır/negatif ölçü, ad, B/Ç durum; fark; Excel gidiş-dönüş SolidWorks düzeninde). `config_table_read/write/export/import` (sw_batch): ölçü `GetValue3/SetValue3(…, 3 = belirtilen konfigürasyon)`, unsur durumu `IsSuppressed2/SetSuppression2` (`$DURUM@Unsur`), olmayan konfigürasyon eklenir, her değişen konfigürasyon yeniden oluşturulup hata sayılır. Denkleme bağlı ölçüler konfigürasyona özel yazılmaz (uyarı). "Tasarım tablosu olarak ekle" = `InsertFamilyTableOpen` (Excel gerekir). Parametreler sekmesinde düzenlenebilir tablo. Canlı: yeni "Uzun" konfigürasyonu 12→120/40 mm, kesim bastırıldı, Varsayılan değişmedi.
- [x] Faz 6 (2026-12-14): RAG gömmesi PyTorch'suz (ONNX Runtime, aynı all-MiniLM-L6-v2, kosinüs 1.0; model `models/onnx`). Exe paketinden torch/transformers/sentence-transformers çıkarıldı; tkinter geri eklendi (dosya seçici). Tek kurulum dosyası: `build_setup.bat` → `installer/SolidNadiro.iss` (Inno Setup 6, `tools/innosetup` taşınabilir) → `installer/Output/SolidNadiro_Kurulum_<sürüm>.exe`. Kurulum yönetici onayıyla eklentiyi kendisi kaydeder (RegAsm), Program Files\SolidNadiro (kullanıcı yazabilir), Başlat menüsü kısayolu; Blender, CadQuery ortamı ve dil modelleri pakete girmez. Testler 148/148.
- [x] Eksik özellikler tamamlandı (2026-12-14, sabah): 19 otomasyon başlığı gözden geçirildi, 7 eksik kendi tasarımımızla eklendi:
  - Toplu görevler (`batch_tasks.py`, `t_tasks_file`): birim, görüntü kalitesi, özel özellik yapısı, kesim listesi, görünüm yönü, Toolbox bayrağı, tüm konfigürasyonları yeniden oluştur, sınırlayıcı kutu ekle/sil, kozmetik diş, unsur adı bul-değiştir, makro, kaydet. Sıralı liste, kayıtlı listeler, Excel raporu.
  - Malzeme listesi düzenle ve geri yaz (`bom_edit.py`, `t_bom_write_file`, `/api/bom/*`): liste bittikten sonra tabloda düzenle, yeni sütun = yeni özellik, Excel'den al (çakışan değerler atlanır), yalnız değişenler yazılır.
  - Gelişmiş kaydet (`smart_save.py`, `t_smart_save_file`, `/api/smart_save/*`): sac kalınlığı, açınım ölçüsü, büküm, profil, boy, ağırlık özelliğe; aynı adlı resmi de güncelle; makro. Eklentide `SaveHook.cs`: kayıttan sonra arka planda bildirir; ayar "her kayıtta" açıksa yalnız değişen parça yeniden kaydedilir (15 sn döngü koruması).
  - Kısayollar (`tool_cards/shortcuts.py`): toplu bileşen ekle, dosya geçmişi ve bilgileri (unsur tarihleri, SolidWorks sürümleri), nerede kullanıldı (`GetDocumentDependencies2`, dosyaları açmadan), dosya konumunu aç.
  - Sınırlayıcı kutu: silindirik ham malzeme (otomatik/zorla, Ø × boy), eksen başına pay, ham ölçü metni.
  - Montaj şeması: tek sayfa PDF, JPG, PNG (başsız Edge).
  - Dosya arama: özel özellik ve malzemeye göre (`ad:değer`), SolidWorks ile okunan özellik dizini (`file_props.json`, yalnız değişen dosyalar).
  - Düzeltme: `.gitignore` içindeki `tools/` kuralı `ui/tools/` pencerelerini de gizliyordu; `/tools/` yapıldı, pencere dosyaları artık depoda.
  - Eklenti: yeni DLL `addin/dist`'e kondu (SolidWorks açıkken eski DLL `NadiroForge.AddIn.dll.eski` adıyla bekliyor); kayıt yolu aynı, SolidWorks yeniden açılınca yüklenir. Testler 159/159.

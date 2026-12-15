# SolidNadiro AI

SolidWorks'ün sağ panelinde (Task Pane) çalışan, tamamen lokal **LM Studio** modelleriyle Text-to-CAD ve Photo-to-CAD yapan yapay zekâ ajanı. **Minimum donanım: 8 GB VRAM + 32 GB RAM** (NVIDIA GPU önerilir).

```
SolidWorks Task Pane (C# add-in + WebView2)  ──HTTP/WebSocket──▶  Python backend :8765 (FastAPI)
                                                                     ├─ Ajan (tool-calling döngüsü, görsel self-heal)
                                                                     ├─ LM Studio :1234 (OpenAI API) + `lms` VRAM swap
                                                                     ├─ API dizini / RAG (ChromaDB, all-MiniLM-L6-v2, CPU)
                                                                     ├─ SolidWorks COM araçları (pywin32, Undo grubu)
                                                                     └─ MCP sunucusu (stdio / :8766)
```

## Kurulum (tek dosya)

`SolidNadiro_Kurulum_<sürüm>.exe` çalıştırın (SolidWorks kapalıyken; eklenti kaydı için bir kez yönetici onayı ister). Program `Program Files\SolidNadiro` altına kurulur, SolidWorks eklentisi kaydedilir, Başlat menüsüne "SolidNadiro AI başlat" eklenir. LM Studio ayrıca kurulu olmalı; Blender (render) Render sekmesinden istenirse indirilir. Kurulum dosyasını üretmek için: `build_setup.bat` (testler → PyTorch'suz exe → duman testi → eklenti → Inno Setup).

## Hızlı başlangıç (geliştirme)

1. **LM Studio** açık olsun (ya da `lms` CLI kurulu olsun; script sunucuyu kendisi başlatır).
2. **Eklentiyi kur** (bir kez, yönetici izni ister, SolidWorks kapalıyken): `install_addin.bat`
3. **Backend'i başlat:** `start_nadiroforge.bat`
   - LM Studio sunucusu kapalıysa `lms server start` yapar
   - `.venv` + bağımlılıkları (ilk sefer) ve RAG indeksini (yoksa) hazırlar
   - Eklenti COM kaydını kontrol edip durumu gösterir
4. **SolidWorks'ü aç** → sağ paneldeki turuncu **AI** sekmesi. Görünmezse *Araçlar > Eklentiler > NadiroForge AI*.

> SOLIDWORKS 3DEXPERIENCE sürümleri COM ile başlatılamaz; SolidWorks'ü her zaman Launcher ile kendiniz açın.

## Arayüz

Tek bir sohbet ekranı var (SolidNadiro logolu Task Pane sekmesi):
- İsteği yaz: *"100x60x20 blok, ortasında 16 mm delik"*, *"deliği 20 yap"*, *"Ø40x30 ve Ø25x50 kademeli mil"*, *"montajdaki tüm parçaları STEP olarak dışa aktar"*.
- Teknik resim, el çizimi ya da fotoğrafı ＋ ile ekle, sürükle-bırak ya da Ctrl+V yap; istersen not yaz ("kalınlık 8 mm"). STEP/IGES eklersen parametrik parçaya çevrilir. Makro dosyası (.swp/.swb/.bas) eklersen çalıştırılır.
- ↶ ajanın son işini tek adımda geri alır, 🗑 sohbet geçmişini ve ajanın konuşma hafızasını siler. ⋯ menüsü: görsel doğrulama, işlem kaydı, ayarlar.
- Sohbet kalıcıdır (`output\chat`); ajan son konuşmaları hatırlar, "onu", "deliği büyüt" gibi atıfları anlar.

## Hız ve doğrudan modelleme

- Basit istekler (blok/silindir + delik + radyus/pah, "deliği 20 yap", "yüksekliği 30 olsun") dil modeli olmadan ~3-7 sn'de uygulanır.
- Diğer istekler dil modeliyle ~10 sn: model bağımsız adımları tek yanıtta verir; otomatik görsel doğrulama kapalı (⋯ menüsünden elle).
- Parçalar adlı ölçülerle kurulur (Genislik, Derinlik, Yukseklik, Cap, DelikCap, Radyus, Pah) ve özellikler okunur adlar alır (Blok, Delik, Radyus, Torna); değişiklik istekleri yeni özellik eklemeden mevcut ölçüyü değiştirir (`set_dimension`).
- Makro yalnızca istenince: "bunu makro olarak kaydet" (`save_macro` → `output\macros`), makro dosyası ekleme ya da "makro/VBA kodu yaz" istekleri. Diğer her şey doğrudan SolidWorks API ile modele uygulanır.

## Karmaşık parçalar, derin düşünme, makine tasarımı, bulut modeli

- **Genel parça kurucu (`build_part`)**: her parça torna gövdesi (dış kademeler + iç delikler) ile eklenen/kesilen
  kutu ve silindirlerden kurulur; simetrik kopyalar `mirror` ile. Kesit görünüşlü burçlar, kulak/çatallar, kama
  kanalları, cepler, kanallar ve flanşlar bu yolla çizilir. Ölçüler adlıdır (Cap, Genislik, Derinlik, Boy);
  "parametrik/denklemli" istenirse hepsi global değişkenlere bağlanır.
- **Derin düşünme (🧠)**: teknik resim önce bütün sayfa + yakınlaştırılmış dört çeyrekle mühendislik gözüyle
  analiz edilir, sonra özellik listesine çevrilip kurulur. Olmazsa görünüş yöntemi devreye girer. Kapatınca hızlı mod.
- **Makine tasarımı**: "bant konveyör tasarla" gibi isteklerde internetten araştırma (`web_search`,
  `read_web_page`), ürün ağacı ve montaj (`build_assembly_structure`, parçalar box/cylinder/standard/csg),
  BOM (`export_bom`, CSV + Excel).
- **Donanıma göre model**: açılışta yüklü modeller taranır, ekran kartına sığan en güçlüsü seçilir (daha büyük bir model
  indirilirse kendiliğinden ona geçer). Kartı aşan modeller `models.offload_allowance` ile açılabilir ama çok yavaşlar.
- **Torna parçası (`create_turned_part`)**: burç/mil/flanş ölçüleri anlamlarıyla verilir (kademe, kanal, delik, kama
  kanalı, çatal ya da düz kulak, delik çemberi); geometriyi program hesaplar, küçük yerel model bile doğru kurar.
- **Bulut modeli (isteğe bağlı)**: Ayarlar > Bulut modeli. Claude, OpenAI, Gemini, OpenRouter ya da OpenAI uyumlu
  adres. Anahtar Windows DPAPI ile şifreli saklanır, ucuz ve güçlü model sağlayıcının listesinden otomatik seçilir.
  "Otomatik" modda basit işler yerelde (ücretsiz), zor işler (karmaşık teknik resim, makine tasarımı, yerel modelin
  başaramadığı istek) bulutta; harcanan token Ayarlar'da görünür.

## Teknik resimden parça (çok görünüşlü / el çizimi)

Ön, yan, üst görünüşlü bir çizim (3 ya da 5 görünüş fark etmez, izometrik resim yok sayılır), tek görsel okumasıyla (~10-15 sn):
1. Her görünüş bir şekille (dikdörtgen, yuvarlak uçlu, L, U, T, daire, kademeli, çokgen), delikleri ve cepleriyle okunur.
2. Ölçüler görünüşler arasında uzlaştırılır; izdüşüm 1. açı (ISO) varsayılır. Delik konumu çizimdeki kenar ölçüsüne, delik çemberi PCD ölçüsüne oturtulur; kenara dayanan çizgi cep sayılmaz; cep derinliği diğer görünüşteki kesik çizgiden alınır.
3. Prizmatik parça: ön profil çekilir, yan/üst siluetlerin dışı kesilir, delikler ve kör cepler açılır. Torna parçası (kademeli mil, burç, flanş): kademeler döndürülür, merkez deliği ve delik çemberi açılır.

Yorum sohbette gösterilir; yanlışsa notla tekrar gönder ya da sohbette düzelt. Sınır: eğik yüzler, kesitli/karmaşık iç geometri ve serbest form henüz yok.
Üzerinde ölçü tablosu olan çizimler parametrik (satır = model) parçaya dönüşür (aşağıda).

## Toplu işler ve üretim

- Dışa aktarma: aktif belge, montajdaki tüm parçalar ya da bir klasör → STEP, IGES, STL, 3MF, Parasolid, PDF/DWG/DXF (teknik resimden), sac açınım DXF; dosya adı deseni `{name}_{ParcaNo}`
- Toplu teknik resim + tek birleşik PDF; toplu özel özellik ve malzeme; Excel özellik tablosu dışa/içe aktarma
- Proje kopyalama (Pack and Go benzeri, ön/son ek ile, referanslar yeni dosyalara bağlanır)
- Sac metal (U/L/Z/düz, açınım DXF), kaynaklı çerçeve + kesim listesi, konfigürasyonlar, delik desenleri

## Donanım ve modeller

**Minimum:** 8 GB VRAM + 32 GB RAM. Backend açılışta GPU/VRAM ve RAM'i ölçer (VRAM kayıt defterinden okunur, 4 GB tavanı olan WMI değeri kullanılmaz); minimumun altındaysa log'da ve Task Pane sohbetinde uyarı gösterir. Ayrıntı: `GET /api/hardware`.

`config.json` → `models.coder` / `models.vision`. Boşsa backend `lms ls --json` ile tarar ve VRAM'e sığanı seçer.

- `lmstudio.vram_budget_gb: "auto"` → algılanan VRAM kullanılır (en az 8 GB varsayılır). Elle sayı da verilebilir.
- Bağlam 16K token (`context_length: 16384`), yanıt 4096 token, istek zaman aşımı 900 sn, ajan en fazla 16 adım.
- **Dinamik swap:** rol değişince `lms unload --all` → `lms load <model>`. VRAM'de hep tek model kalır.
- VRAM'e (bağlam payı ~1.8 GB düşülerek) sığmayan model **kısmi GPU offload** ile yüklenir; çalışır ama yavaşlar.
- 8 GB kart için önerilen modeller (ikisi de tam GPU'ya sığar):
  ```
  lms get lmstudio-community/Qwen2.5-Coder-7B-Instruct-GGUF@q4_k_m
  lms get lmstudio-community/Qwen2.5-VL-7B-Instruct-GGUF@q4_k_m
  ```
- 12 GB ve üstü kartta `google/gemma-4-12b-qat` hem coder hem vision olarak tam GPU'da çalışır (test edilen kurulum).
- RAG gömmeleri yalnızca CPU'da (`all-MiniLM-L6-v2`, 0 VRAM). Türkçe CAD terimleri sorguda İngilizceye genişletilir.

## Ajan araçları (MCP + LLM)

**Üst seviye (küçük modeller için önerilen):** `create_box`, `create_cylinder`, `add_hole` (yüz merkezinden ofset, `face`: top/bottom/front/back/right/left).

**Atomik:** `new_part`, `get_active_doc_info`, `create_sketch(plane|face_id)`, `draw_rectangle`, `draw_circle`, `draw_line`, `draw_polygon`, `extrude_boss`, `extrude_cut`, `add_fillet`, `add_chamfer`, `list_faces_and_edges`, `capture_viewport_screenshot`, `execute_dynamic_api_code` (python/vba, varsayılan olarak **kullanıcı onaylı**), `export_bodies_step_dxf`, `search_api` (yalnız MCP).

Ölçüler mm. Kenar seçici: `all`, `top`, `bottom`, `vertical`, `horizontal`, `all_linear`, `all_circular` veya `E1,E4`.

MCP olarak başka istemcilere (LM Studio `mcp.json`, Claude Desktop) bağlamak için:
```json
{ "mcpServers": { "nadiroforge": {
    "command": "D:\\NadiroForge_AI\\.venv\\Scripts\\python.exe",
    "args": ["D:\\NadiroForge_AI\\backend\\main.py", "--mcp"] } } }
```

## Parametrik modelleme ve standart parçalar

Ajan, SolidWorks **global değişkenleri ve denklemleri** ile parametrik model kurar. Sohbete örneğin
"M10x50 cıvata", "6204 rulman", "DN80 PN16 flanş, delik sayısını 6 yap" yazmak yeterli.

| Araç | Ne yapar |
|---|---|
| `create_standard_part` | Yeni parçada cıvata (ISO 4017), somun (ISO 4032), pul (ISO 7089), rulman (60xx/62xx), flanş (EN 1092-1 PN16) üretir; ölçüler global değişkenlere bağlanır |
| `set_global_variables` | Değişkenleri ekler/günceller ve modeli yeniden oluşturur (ör. `{"Boy_L": 70}`) |
| `link_dimension` | Herhangi bir ölçüyü (`D1@Çizim1`) bir değişkene/ifadeye bağlar (`"Cap_d" * 2`) |
| `list_dimensions`, `list_equations` | Ölçü adlarını ve denklemleri listeler |

Değişken adları: cıvata `Cap_d, AnahtarAgzi_s, BasYukseklik_k, Boy_L`; somun `Cap_d, AnahtarAgzi_s, Yukseklik_m`;
pul `IcCap_d1, DisCap_d2, Kalinlik_h`; rulman `IcCap_d, DisCap_D, Genislik_B`;
flanş `DisCap_D, IcCap_B1, Kalinlik_b, DelikCap_d2, DelikCember_K, DelikSayisi_n` (delikler dairesel çoğaltma, adet de değişkene bağlı).
Değerler SolidWorks'te **Araçlar > Denklemler** penceresinden de elle değiştirilebilir. Geometri sadeleştirilmiştir
(diş, rulman bilyeleri modellenmez); flanş kalınlıkları yaklaşıktır.

## STEP/DXF butonu

Dosya yüklemez, **dışa aktarır**: açık parçayı `output\export` klasörüne STEP (3B) ve en büyük düz yüzü DXF (2B) olarak kaydeder. DXF için parçanın önce kaydedilmiş olması gerekir.

## Montaj ve proje ağacı

- `build_assembly_structure`: proje tanımından (iç içe JSON) parçaları üretir, alt montajları ve ana montajı kurar, hepsini
  `output\projects\<Proje>\<zaman>\` altına kaydeder. Parça tipleri: kutu, silindir, standart parça, STEP dosyası;
  malzeme ve özel özellikler de verilebilir. Örnek istek: *"Yatak destek projesi: 200x100x12 taban plakası (AISI 1020),
  6204 rulman + Ø20x120 milden oluşan Yatak alt montajı, 4 adet M8x30 cıvata; sonra BOM çıkar."*
- `new_assembly`, `insert_component`, `open_document`, `list_components`, `list_component_faces`
- `add_mate`: çakışık, eş merkezli, paralel, dik, teğet, mesafe, açı. Yüzler `F#` ya da `top/bottom/.../cylinder_smallest`.
  Aynı alt montajın içindeki parçalar ana montajdan eşleştirilemez; alt montaj `open_document` ile açılıp orada eşlenir.
- `check_interference`: çakışma (girişim) kontrolü.

## STEP → parametrik parça

Foto sekmesindeki **STEP / IGES → parametrik parça** alanından dosya seç (ya da sohbette `import_step`):
1. Dosya SolidWorks'te açılır, 3D Interconnect bağlantısı koparılır ve `output\models` altına SLDPRT kaydedilir.
2. **FeatureWorks** ile özellik tanıma yapılır (çizim + ekstrüzyon/döndürme/delik/pah). FeatureWorks SolidWorks Premium/Ultimate
   lisanslarında vardır; yoksa parça düz katı olarak kalır.
3. Çizimlerdeki daireler ölçülendirilir ve tüm ölçüler global değişkenlere bağlanır (`Cizim1_D1`, `Yukseklik_Ekstruzyon1_D1`...).
   SolidWorks'teki FeatureManager ağacında artık düzenlenebilir özellikler görünür.

## Ölçü tablolu teknik resim → parametrik parça

Foto sekmesine üzerinde ölçü tablosu olan bir teknik resim (ör. MODEL / A / B / D / C / L... sütunları) atınca:
1. Görsel küçültülür, tablo okunur (~15 sn). Kesirli değerler (3/8, 1/4) boru dişi kabul edilir ve diş dibi matkap çapına çevrilir.
2. Çizimdeki ölçü harfleri gövdeye ve delik gruplarına eşlenir; yorum sohbette gösterilir (yanlışsa notla düzeltilebilir).
3. Global değişkenli, denklemli tek parça kurulur; tablodaki her satır bir "model" olur.
   - Model değiştirmek: sohbete `TEKA6 yap` (ya da `apply_table_row`)
   - Her modeli ayrı dosya yapmak: `tüm modelleri dosya olarak kaydet` (`export_table_family` → `output\models\<ad>\`)

SolidWorks konfigürasyonları bu sürümde kararsız olduğu için kullanılmıyor; satırlar global değişkenlerle uygulanır.

## Üretim çıktıları

- `export_bom`: montajın malzeme listesi (seviye, parça no, adet, malzeme, birim kütle) → `output\bom\*.csv` + `.xlsx`
- `create_drawing`: ISO 1. açı 3 görünüş + izometrik, model ölçüleri, `.SLDDRW` + `.pdf`
- `set_material`, `get_mass_properties` (kütle, hacim, yüzey alanı, ağırlık merkezi), `set_custom_properties`
- `save_document`

API dizini ilk açılışta bu bilgisayarda kurulur: kurulu SolidWorks'ün tür kütüphanelerindeki yöntem, özellik ve sabit açıklamaları ile SolidNadiro'nun kendi çalışan örnekleri. Pakete hazır veri girmez; dizin yalnızca arka planda ajanın bağlamı olarak kullanılır.

## Klasörler

| Yol | İçerik |
|---|---|
| `backend\nadiroforge\` | `server.py` (FastAPI), `agent.py`, `lmstudio.py`, `sw_tools.py`, `rag.py`, `mcp_server.py`, `paths.py` (`sys._MEIPASS` uyumlu) |
| `backend\tests\` | `test_units.py` (pytest, çevrimdışı), `live_lmstudio_check.py`, `live_solidworks_check.py` |
| `rag\` | `build_index.py`, `own_examples.json` (derlemede üretilir), `api_db` (ilk açılışta kurulur) |
| `addin\NadiroForge.AddIn\` | C# .NET 4.8 COM add-in (ISwAddin + Task Pane + WebView2) |
| `ui\` | Task Pane HTML/CSS/JS (koyu tema) |
| `scripts\` | `auto_resume.ps1`, `register_task.ps1` |

## .exe derleme

`build_exe.bat` → testleri çalıştırır, `nadiroforge.spec` ile PyInstaller onedir derler (`dist\NadiroForge_Backend\NadiroForge_Backend.exe`; PyTorch içermez, RAG gömmesi ONNX ile) ve sağlık kontrolü yapar. `start_nadiroforge.bat` exe varsa onu kullanır. `config.json`, `rag\chroma_db`, `logs`, `output` exe'nin üst klasörlerinde aranır.

## Testler

```
.venv\Scripts\python.exe -m pytest backend\tests -q
.venv\Scripts\python.exe backend\tests\live_lmstudio_check.py
.venv\Scripts\python.exe backend\tests\live_solidworks_check.py   (SolidWorks açıkken)
```

## Test sonuçları (2026-12-05)

- SolidWorks 2027 canlı: tüm araçlar, STEP, dinamik Python/VBA, Geri Al geçti.
- Text-to-CAD (qwen3.5-4b): "80x50x15 blok, ortada 12 mm delik, dikey kenarlara 4 mm fillet" → 3 araç çağrısıyla doğru model, vision doğrulaması "uyuyor".
- Photo-to-CAD (gemma-4-12b, kısmi offload ~150 sn): ölçülü test çiziminden 120x60x8 plaka + 2x Ø15 delik doğru konumda.
- 8 GB/32 GB profili (RTX 5070 Ti, gemma-4-12b tam GPU): Text-to-CAD blok + delik + fillet + pah → 4 araç, 198 sn, doğrulama "uyuyor"; Photo-to-CAD plaka + 2 delik 171 sn (eski 300 sn zaman aşımı hatası giderildi).

- Parametrik (2026-12-05): 5 standart parça canlı üretildi, değişken değiştirince geometri güncellendi (ör. cıvata boyu 40→60, flanş Ø165→180 ve 6 delik); ajan "DN80 flanş, delik sayısını 4 yap" isteğini 2 araçla 193 sn'de yaptı.

- Montaj/STEP (2026-12-05): STEP flanş → FeatureWorks ile çizim+ekstrüzyon, 6 çap + derinlik global değişkene bağlandı (11 sn); proje montajı (şase, alt montaj, 2 cıvata) kuruldu, mate'ler, çakışma kontrolü, BOM (CSV+Excel), teknik resim+PDF çalıştı; ajan yatak destek projesini + BOM'u tek istekte kurdu (382 sn).

## Sorun giderme

- **Task Pane'de "Backend'e ulaşılamıyor"**: *Backend'i Başlat* butonu `start_nadiroforge.bat`'ı açar.
- **"SolidWorks çalışmıyor"**: SolidWorks açık mı? Backend ile SolidWorks aynı yetki seviyesinde (ikisi de yönetici ya da ikisi de normal) çalışmalı.
- **Eklenti logu**: `%LOCALAPPDATA%\NadiroForge\addin.log`; backend logu: `logs\backend.log`.
- **Otomatik derleme görevi**: `schtasks /Query /TN NadiroForge_AutoBuild`; kaldırmak için `schtasks /Delete /TN NadiroForge_AutoBuild /F`.

## Lisans

SolidNadiro AI açık kaynaklı ve ücretsizdir: [MIT Lisansı](LICENSE). Kullanılan üçüncü taraf bileşenler ve lisans metinleri
[THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt) dosyasındadır (derlemede `scripts/third_party_licenses.py` yeniden üretir).

## Güvenlik

- Sunucu yalnızca `127.0.0.1` adresini dinler: ağdan erişilemez, Windows güvenlik duvarı izin penceresi açılmaz.
- Kurulum yalnızca SolidWorks eklentisini kaydetmek için yönetici onayı ister.
- Exe ve kurulum dosyası kod imzalı değildir; Windows SmartScreen ilk çalıştırmada "bilinmeyen yayıncı" uyarısı gösterebilir
  ("Ek bilgi" → "Yine de çalıştır").

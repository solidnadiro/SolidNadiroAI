# Açık kaynak text/photo/drawing-to-CAD: ne yapıyorlar, bize ne lazım (2026-12-11)

| Proje | Girdi → Çıktı | Veri | Model | Bizim için |
|---|---|---|---|---|
| CAD-Coder (MIT, anniedoris/CAD-Coder) | görsel → CadQuery kodu | GenCAD-Code, 163k görsel+kod (lisans belirsiz) | LLaVA-1.5 tipi | Kod dili olarak CadQuery fikri |
| Drawing2CAD (lllssc/Drawing2CAD) | vektör teknik resim (4 görünüş SVG) → CAD komut dizisi | CAD-VGDrawing, ~161k (DeepCAD + FreeCAD ile otomatik çizim) | seq2seq transformer | Veri üretim yöntemi bizim test düzeneğiyle aynı fikir |
| CReFT-CAD (KeNiu042/CReFT-CAD) | ortografik görünüşler → parametrik model | TriView2CAD | VLM + pekiştirmeli ince ayar | Gerçek/sentetik 3 görünüş test seti |
| CME-CAD | ölçülü ortografik görünüşler → CadQuery | 17k örnek | VLM + RL | Ölçülü resim + kod eşleri |
| Zero-To-CAD Qwen3-VL-2B (HF, Apache-2.0) | render görünüşler → CadQuery | — | 2B, yerelde rahat çalışır | Denenebilir yerel model |
| GIFT | görsel → CAD programı | — | geometrik geri bildirimle kendini düzeltme | Üret → ölç → karşılaştır döngüsü |

Ortak desen:
1. Model doğrudan katı değil, **kod** (CadQuery) üretir; kod çalıştırılır, hata/uyumsuzluk geri beslenir.
2. Veri **otomatik üretilir**: STEP/DeepCAD modellerinden çizim render edilir, (çizim, kod) çifti olur.
3. **Geometrik geri bildirim**: üretilen parçanın ölçüsü/görünüşü girdiyle karşılaştırılır; uymazsa düzelt.

Projeye eklenen: `drawing_vector.dim_check` (kurulan parçanın dış ölçüleri resimdeki ölçülerle/zincir toplamlarıyla
açıklanmıyorsa kullanıcıya uyarı), test düzeneği zaten Drawing2CAD tarzı otomatik (SolidWorks çizimi → resim → parça) veri üretiyor.

Sonraki adımlar (indirme izni gerekir): Zero-To-CAD-Qwen3-VL-2B denemesi; GenCAD-Code / CAD-VGDrawing'den birkaç yüz
örnekle few-shot kütüphanesini büyütmek; 16 GB'ta Qwen-VL 7-8B QLoRA (bizim SolidWorks'te ürettiğimiz çiftlerle).

## Kurulanlar (2026-12-11)
- `.venv_cad` (CadQuery 2.8, ayrı ortam; exe'ye girmez) + `scripts/cad_worker/run_cq.py` (AST süzgeci: yalnız cadquery/math/numpy/types importu, open/eval/exec yok).
- Araçlar: `text_to_cad` (yerel coder modeli CadQuery yazar, hata ve dış ölçü uyuşmazlığı geri beslenir, 3 tur),
  `photo_to_cad` (Zero-to-CAD-Qwen3-VL-2B GGUF, LM Studio rolü `models.cad_vision`, 1-8 görünüş),
  `cadquery_build` (hazır kod). Sonuç STEP -> SolidWorks `import_step`.
- `nadiroforge/cq_examples.py`: Zero-to-CAD-100k test bölümünden 150 kısa CadQuery programı (Apache-2.0), açıklamaya göre 3'ü örnek verilir.
- `data_ext/zero2cad`: 1 parquet parçası (430 parça, 8 görünüş + STEP) — fotoğraftan CAD testi için.
- Drawing2CAD veri seti indirilmedi: Google Drive'da toplu klasör ve çizimler ölçüsüz SVG; bizim SolidWorks'te ürettiğimiz ölçülü çizimler daha uygun.
- FeatureWorks lisansta yok: içe alınan STEP özellik ağacına çevrilemiyor (tek "Alınmış" gövde).
- GitHub: earthtojake/text-to-cad (build123d, MIT), pzfreo/build123d-mcp (Apache-2.0), forgent3d — hepsi bulut kod ajanlarına (Claude Code/Codex) yaslanıyor; bizdeki yerel karşılığı text_to_cad.

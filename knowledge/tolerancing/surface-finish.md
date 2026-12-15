---
id: surface-finish
title: Surface finish · Yüzey pürüzlülüğü
domain: tolerancing
summary: Surface roughness parameters, drawing symbols, legacy roughness grade numbers and the roughness that common processes reach.
when_to_use: Specifying surface roughness on a drawing or matching finish to function.
keywords: [surface roughness, Ra, N grade, surface texture symbol, yüzey pürüzlülüğü, yüzey kalitesi]
status: draft
confidence: medium
sources: [https://www.keyence.com/blog/surface-finish-symbols-and-chart.jsp, https://www.wevolver.com/article/surface-finish-chart-ra-rq-and-n-grade-conversions, https://www.hubs.com/surface-finishing-services/as-machined-services/, https://www.3ds.com/make/solutions/blog/cnc-milling-finishing-and-design-guidelines]
updated: 2026-12-09
---

# Yüzey pürüzlülüğü

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Teknik resimde yüzey pürüzlülüğünü doğru sembol ve değerle yazmak, değeri fonksiyon ve işlemle eşlemek.

## Özet

En yaygın pürüzlülük parametresi Ra'dır (ortalama aritmetik sapma, µm). Resimde yüzey sembolü üç temel
biçimdedir: yalnız işaret (herhangi bir işlem), üstü çizgili işaret (talaş kaldırma zorunlu), daire içeren
işaret (talaş kaldırma yasak, döküm, dövme ya da haddeleme yüzeyi olduğu gibi kalır).

Eski resimlerde N1..N12 pürüzlülük sınıf numaraları görülür. Bunlar ISO 1302'den gelir; ISO 1302:2002 geri
çekilmiş ve yerini ISO 21920-1:2021 almıştır. Yeni resimlerde N sınıfı yerine Ra değeri doğrudan yazılır.

## Temel kurallar

- Yeni resimde N numarası değil, Ra değeri (µm) yaz; eski resimdeki N numarasını Sayılar tablosuyla Ra'ya çevir.
- Sembol türünü işleme göre seç: talaş kaldırma gerekiyorsa çizgili sembol, ham yüzey kalacaksa daireli sembol.
- Yalnız fonksiyonun gerektirdiği yüzeylere ince değer ver; her ince adım işleme süresini artırır.
- Standart talaşlı işlem yüzeyinden daha ince değer isteniyorsa ek bitirme pasosu ya da taşlama, honlama,
  lepleme gibi işlemler gerekir; resimde ve teklifte bunu belirt.
- Genel pürüzlülük değeri antette ya da resim notunda verilir; farklı olan yüzeyler ayrıca işaretlenir.
- ISO 21920-1 varsayılan kabul kuralını "maksimum kuralı" olarak değiştirmiştir; resmin hangi standarda göre
  okunacağını belirt.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: K = Keyence, W = Wevolver, H = Hubs, D = 3DS Make
(tam URL'ler Kaynaklar bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| N1 = Ra 0.025 | µm | K, W |
| N2 = Ra 0.05 | µm | K, W |
| N3 = Ra 0.1 | µm | K, W |
| N4 = Ra 0.2 | µm | K, W |
| N5 = Ra 0.4 | µm | K, W |
| N6 = Ra 0.8 | µm | K, W |
| N7 = Ra 1.6 | µm | K, W |
| N8 = Ra 3.2 | µm | K, W |
| N9 = Ra 6.3 | µm | K, W |
| N10 = Ra 12.5 | µm | K, W |
| N11 = Ra 25 | µm | K, W |
| N12 = Ra 50 | µm | K, W |
| Standart talaşlı işlem (CNC frezeleme, tornalama) yüzeyi: Ra 3.2 | µm | W, H, D |
| Bitirme pasosuyla ulaşılabilen değerler: 1.6, 0.8, 0.4 | µm (Ra) | D |
| Taşlama, tipik: Ra 0.4 | µm | W |
| Honlama, tipik: Ra 0.2 ile 0.4 | µm | W |
| Lepleme, tipik: Ra 0.1 ile 0.2 | µm | W |
| Kaba talaşlı işlem, tipik: Ra 25 | µm | W |
| Kum döküm, tipik: Ra 50 | µm | W |

İşlem satırlarındaki değerler tipiktir; malzeme, takım, tezgâh ve kesme parametrelerine göre değişir.
Tek kaynaklı satırlar (D ya da W yalnız) yayında ikinci kaynakla doğrulanmalıdır.

## Kontrol listesi

- [ ] Genel pürüzlülük değeri antette ya da notta yazılı mı?
- [ ] Fonksiyonel yüzeyler (sızdırmazlık, kayma, rulman yatağı, geçme) ayrıca işaretlendi mi?
- [ ] Değer Ra olarak µm biriminde mi, N numarası kullanılmamış mı?
- [ ] Sembol türü (serbest, talaş kaldırma zorunlu, talaş kaldırma yasak) işlemle uyumlu mu?
- [ ] İstenen değer seçilen işlemin tipik olarak ulaştığı değerle uyumlu mu?
- [ ] Gereksiz yere ince değer verilmiş yüzey var mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği. Pürüzlülük nominal CAD geometrisinde ölçülemez; modelde
doğrulanan, değerin doğru yüzeye atanmış olmasıdır.

1. Pürüzlülük şartı olan her fonksiyonel yüzeyi modelde seç ve yüz kimliğini ya da adını kaydet.
2. Program yüz özelliği ya da renk/etiket ile yüzey şartı tutabiliyorsa, her seçili yüzde atanmış Ra değerini
   oku ve şartnameyle karşılaştır.
3. Teknik resimde her işaretli yüzeyin modeldeki doğru yüze karşılık geldiğini görünüm üzerinden kontrol et.
4. Şartnamedeki her fonksiyonel yüzeyin resimde bir sembolü olduğunu say ve listele; eksik yüzey varsa raporla.
5. Gerçek pürüzlülük yalnız imal edilmiş parçada profilometreyle ölçülür; rapora "CAD'de ölçülemez" diye yaz.

## Kaynaklar

- K: Keyence, "Surface Finish Symbols and Chart": https://www.keyence.com/blog/surface-finish-symbols-and-chart.jsp
- W: Wevolver, "Surface finish chart: Ra, Rq and N grade conversions":
  https://www.wevolver.com/article/surface-finish-chart-ra-rq-and-n-grade-conversions
- H: Hubs, "As-machined surface finish": https://www.hubs.com/surface-finishing-services/as-machined-services/
- D: 3DS Make, "CNC Milling Finishing and Design Guidelines":
  https://www.3ds.com/make/solutions/blog/cnc-milling-finishing-and-design-guidelines
- Resmi kurallar için ISO 21920-1 ve ISO 1302 (geri çekildi) esas alınır.

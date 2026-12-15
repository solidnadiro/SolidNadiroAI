---
id: ribs-bosses-wall-thickness
title: Ribs, bosses and wall thickness · Nervür, vida kulesi ve et kalınlığı
domain: dfm-moulding
summary: Nominal wall thickness by material, rib and boss proportions relative to the wall, and fillets that avoid sink marks and voids in moulded parts.
when_to_use: Setting the nominal wall thickness of a moulded part or adding ribs, gussets and screw bosses.
keywords: [rib, boss, wall thickness, gusset, sink mark, nervür, et kalınlığı, vida kulesi, çöküntü, takviye]
status: draft
confidence: medium
sources: [https://www.protolabs.com/resources/design-tips/improving-part-design-with-uniform-wall-thickness/, https://fathommfg.com/app/uploads/2025/12/Design-Guidelines-for-Injection-Molding.pdf, https://www.protolabs.com/resources/design-tips/design-stronger-molded-parts/, https://www.protolabs.com/resources/design-tips/plastic-boss-design-on-molded-parts/, https://stratasys.com/siteassets/sdm/resources/design-guidelines/injection-molding/injection_molding_design_guidelines_2017.pdf, https://academic.sun.ac.za/mad/catalogs/dfmguidelines/dupontgeneraldesignprinciples.pdf, https://en.wikipedia.org/wiki/Design_of_plastic_components]
updated: 2026-12-09
---

# Nervür, vida kulesi ve et kalınlığı

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Kalıplanan parçada anma et kalınlığını malzemeye göre seçmek, nervür ve vida kulesi ölçülerini bu
kalınlığa oranlayarak çöküntü (sink), boşluk (void) ve çarpılmayı önlemek.

## Özet

Enjeksiyon parçasında et kalınlığı mümkün olduğunca sabit ve fonksiyonun izin verdiği kadar ince tutulur.
Kalın bölgeler geç soğur, çöker, içinde boşluk kalır ve parçayı çarpıtır. Dayanım ya da rijitlik gerekiyorsa
duvarı kalınlaştırmak yerine nervür eklenir.

Nervür ve vida kulesi duvara bağlandığı yerde malzeme yığılması yaratır. Bu yüzden ikisinin de kalınlığı anma
et kalınlığının bir oranıyla sınırlanır, tabanlarına küçük bir radyüs verilir ve kalın bölgeler boşaltılır
(coring). Köşelerde iç ve dış radyüs aynı merkezden verilerek et kalınlığı korunur.

## Temel kurallar

- Et kalınlığını sabit tut; kalın bölgeleri boşalt (FA, DP, SD).
- Kalınlık değişimi kaçınılmazsa geçişi kademeli ya da yuvarlatılmış yap, ani basamak bırakma (FA, SD, DP).
- Kalınlık değişen parçada yolluğu kalın bölgeye ver (DP).
- Rijitlik için duvarı kalınlaştırma, nervür ekle; tek uzun nervür yerine birkaç kısa nervür kullan (SD, DP).
- Nervürü azar azar ekle: eklemek kalıptan çıkarmaktan kolaydır; gereksiz nervür çarpılma yaratır (FA, DP).
- Nervür kesişimlerinde malzeme kalınlaşır; kesişimi boşalt (SD).
- Vida kulesini yan duvarla birleştirme; duvardan ayır ve gerekirse bağlantı nervürüyle destekle (FA, SD, PL-B).
- Vida kulesinin deliğini taban duvarı seviyesine kadar indir; sığ delik kalın bölge, derin delik ince taban bırakır (FA).
- Köşede dış radyüs = iç radyüs + et kalınlığı; iki radyüs aynı merkezden çıksın (FA).
- Görünür, parlak yüzlerin arkasındaki nervürler daha ince olmalı; çöküntü izi orada en çok görünür (FA, DP).

## Sayılar

Her satırda birim ve kaynak zorunlu. t = anma et kalınlığı. Kaynak kısaltmaları Kaynaklar bölümünde.
"(tek kaynak)" işaretli satırı yalnız bir kaynak veriyor. Et kalınlığı satırları kaynaklarda inç olarak
verilmiştir; mm değeri 25.4 ile çarpılıp iki ondalığa yuvarlandı.

| Değer | Birim | Kaynak |
|---|---|---|
| Et kalınlığı, ABS: 1.14..3.56 (0.045..0.140 in) | mm | PL-W, FA |
| Et kalınlığı, asetal (POM): 0.76..3.05 (0.030..0.120 in) | mm | PL-W, FA |
| Et kalınlığı, naylon (PA): 0.76..2.92 (0.030..0.115 in) | mm | PL-W, FA |
| Et kalınlığı, polikarbonat (PC): 1.02..3.81 (0.040..0.150 in) | mm | PL-W, FA |
| Et kalınlığı, polipropilen (PP): 0.64..3.81 (0.025..0.150 in) | mm | PL-W, FA |
| Et kalınlığı, polietilen (PE): 0.76..5.08 (0.030..0.200 in) | mm | PL-W, FA |
| Ortalama enjeksiyon parçası et kalınlığı: 2..4 | mm | SD (tek kaynak) |
| Komşu duvar en az, komşu duvarın oranı: 40..60 | % | PL-W (tek kaynak) |
| Nervür kalınlığı (tabanda): 0.4..0.6 t | oran | PL-R, WP |
| Nervür kalınlığı: 0.5..0.6 t, en çok 0.6 t | oran | SD |
| Nervür kalınlığı: 1/2..2/3 t | oran | DP (tek kaynak) |
| Nervür yüksekliği: nervür kalınlığının 3 katından az | oran | SD (tek kaynak) |
| Nervür yüksekliği: 2.5..3 t | oran | WP (tek kaynak) |
| Nervür çıkma açısı, yan başına: 0.25..0.5 | ° | SD, DP (derin nervür) |
| Nervür taban radyüsü: 0.25..0.4 t | oran | WP (tek kaynak) |
| Nervürler arası mesafe: en az 2 t | oran | WP (tek kaynak) |
| Vida kulesi et kalınlığı: 0.4..0.6 t | oran | PL-B, SD (en çok 0.6 t) |
| Vida kulesi dış çapı: vida ya da insert dış çapının 2.0..2.4 katı | oran | FA (tek kaynak) |
| Vida kulesi dış çapı: delik çapının 2..3 katı | oran | DP (tek kaynak) |
| Vida kulesi taban radyüsü: en az 0.25 t | oran | SD, WP (0.25..0.5 t) |
| Vida kulesi çıkma açısı (yüksekliğe göre): 0.5..3 | ° | PL-B (tek kaynak) |
| Uzun vida kulesi sınırı (dolum sorunu): dış çapın 5 katından yüksek | oran | FA (tek kaynak) |
| Köşe radyüsü: iç 0.5 t, dış 1.5 t | oran | SD, WP |
| En küçük köşe radyüsü: 0.5 | mm | DP (tek kaynak) |

Not: Vida kulesi dış çapı için iki kaynak farklı referans kullanıyor (FA vida ya da insert dış çapı, DP delik
çapı); ikisi ayrı satırda. Kendinden kılavuzlu vida için kesin kule ölçüsü vida üreticisinin tablosundan alınır.

## Kontrol listesi

- [ ] Anma et kalınlığı seçilen malzemenin aralığında mı?
- [ ] Parçada et kalınlığı sabit mi; kalın bölgeler boşaltıldı mı?
- [ ] Kalınlık geçişleri kademeli ya da yuvarlatılmış mı?
- [ ] Nervür kalınlığı, yüksekliği, açısı ve taban radyüsü tablodaki oranlarda mı?
- [ ] Nervür kesişimleri ve vida kulesi tabanları boşaltıldı mı?
- [ ] Vida kulesi yan duvardan ayrı mı; gerekiyorsa bağlantı nervürü var mı?
- [ ] Vida kulesi dış çapı, et kalınlığı ve deliği vida ya da insert tablosuyla tutarlı mı?
- [ ] Köşelerde iç ve dış radyüs aynı merkezli mi (dış = iç + t)?
- [ ] Görünür yüzlerin arkasındaki nervürlerde çöküntü riski değerlendirildi mi?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Programın et kalınlığı analizi (thickness analysis) varsa çalıştır; en ince ve en kalın değeri ve yerlerini yaz.
2. Analiz yoksa parçayı nervür ve vida kulelerinden geçen düzlemlerle kes; kesitte karşılıklı iki kenar arası
   mesafeyi ölçerek duvar, nervür tabanı ve kule et kalınlığını oku.
3. Nervür kalınlığını t'ye böl, oranı Sayılar tablosuyla karşılaştır; aynı şeyi nervür yüksekliği ve kule et
   kalınlığı için yap. Hesabı göster.
4. Duvar ile nervür ya da kule birleşiminde kesite en büyük iç teğet daireyi çiz (ya da birleşimden karşı yüze en
   kısa mesafeyi ölç); bu değer t'den belirgin büyükse çöküntü riski vardır.
5. Nervür ve kule yan yüzlerinin çıkma açısını kalıp açılma yönüne göre ölç (bkz.
   [draft-and-parting-lines.md](draft-and-parting-lines.md)).
6. Taban ve köşe radyüslerini topoloji sorgusundan oku; köşede iç ve dış yayların merkezlerinin çakıştığını kontrol et.
7. Vida kulesi dış çapını ve delik çapını silindir yarıçapından oku, oranı hesapla.

## Kaynaklar

- PL-W: Protolabs, "Injection Molding Wall Thickness Guidelines":
  https://www.protolabs.com/resources/design-tips/improving-part-design-with-uniform-wall-thickness/
- PL-R: Protolabs, "Design Stronger Molded Parts with Ribs, Gussets, and Durable Materials":
  https://www.protolabs.com/resources/design-tips/design-stronger-molded-parts/
- PL-B: Protolabs, "Plastic Boss Design on Molded Parts":
  https://www.protolabs.com/resources/design-tips/plastic-boss-design-on-molded-parts/
- FA: Fathom, "Design Guide for Injection Molding" (PDF):
  https://fathommfg.com/app/uploads/2025/12/Design-Guidelines-for-Injection-Molding.pdf
- SD: Stratasys Direct, "Injection Molding Design Guidelines" (PDF):
  https://stratasys.com/siteassets/sdm/resources/design-guidelines/injection-molding/injection_molding_design_guidelines_2017.pdf
- DP: DuPont Engineering Polymers, "General Design Principles, Module I" (PDF):
  https://academic.sun.ac.za/mad/catalogs/dfmguidelines/dupontgeneraldesignprinciples.pdf
- WP: Wikipedia, "Design of plastic components": https://en.wikipedia.org/wiki/Design_of_plastic_components
- Kesin değer için hammadde üreticisinin tasarım kılavuzu ve kalıpçının önerisi bu kartın önündedir.

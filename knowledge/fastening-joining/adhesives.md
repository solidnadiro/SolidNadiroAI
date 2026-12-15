---
id: adhesives
title: Adhesives · Yapıştırıcılar
domain: fastening-joining
summary: Scope of adhesive types and bonded joint design, with bondline thickness, overlap, joint geometry and surface preparation rules.
when_to_use: Joining parts with glue or tape instead of fasteners.
keywords: [adhesive, bonding, glue, lap joint, bondline, epoxy, yapıştırıcı, yapıştırma, bindirme, yapıştırıcı kalınlığı]
status: draft
confidence: low
sources: [https://esp.sika.com/dms/getdocument.get/d0a858cb-f6f4-440a-9980-35dcdc67efd6/General-Guideline-Structural-Bonding-CORP-en-07-2022-V2%20%20(1).pdf, https://hexcel.com/wp-content/uploads/2026/01/Adhesive_Bonding_Technology.pdf]
updated: 2026-12-09
---

# Yapıştırıcılar

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Yapısal yapıştırma bağlantısında yapıştırıcı kalınlığını, bindirme boyunu ve bağlantı biçimini seçmek.

## Özet

Yapıştırıcılar kayma, basma ve çekmede iyi, soyulma (peel) ve yarılma (cleavage) yükünde zayıftır.
Bağlantı, yük yapıştırıcıyı kaymaya zorlayacak biçimde tasarlanır. Bindirmeli bağlantıda yük bindirmenin
iki ucunda yoğunlaşır; bu yüzden bindirmeyi uzatmak dayanımı orantılı artırmaz, genişliği artırmak artırır.

Yapıştırıcı kalınlığı dayanımı etkiler: rijit yapısal yapıştırıcılarda ince ve kontrollü bir kalınlıkta en
yüksek dayanım alınır; esnek yapıştırıcılar kalın tabakada kullanılır. Yüzey hazırlığı en az yapıştırıcı
seçimi kadar önemlidir.

## Temel kurallar

- Yükü kaymaya çevir; soyulma ve yarılma yükünden kaçın.
- Dayanım için önce bağlantı genişliğini artır; bindirme boyunu uzatmanın getirisi giderek azalır
  (rijit yapıştırıcıda daha belirgin).
- Yapıştırıcı kalınlığını kontrol et: cam boncuk ara tutucu, dayanak (stop) ya da dil-yuva geometrisi kullan.
- Ürünün veri sayfasındaki referans kalınlığı tasarım kalınlığı olarak al; farklı kalınlıkta dayanım değişir.
- Bindirme uçlarındaki keskin köşeyi yumuşat: taşan yapıştırıcı kordonunu (fillet) bırak, bindirme ucunu incelt.
- Yüzeyi yağdan arındır, gerekirse zımparala; hazırlıkla yapıştırma arasındaki süreyi kısa tut.
- İki bileşenli yapıştırıcıda karışım oranına uy.
- Kesin tasarım değerleri için kullanılan yapıştırıcının veri sayfası ve deneme esas alınır.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: SK = Sika "General Guideline Structural Bonding"
(Temmuz 2022, sürüm 2), HX = Hexcel "Adhesive Bonding Technology" (tam URL'ler Kaynaklar bölümünde).
"(tek kaynak)" işaretli satırlar tek kaynağa dayanır.

| Değer | Birim | Kaynak |
|---|---|---|
| En yüksek dayanımın alındığı yapıştırıcı kalınlığı: yaklaşık 0.2..0.3 | mm | SK (tek kaynak) |
| Esnek yapıştırıcıda dayanımın değişmediği kalınlık: 3..5 mm'den birkaç santimetreye | mm | SK (tek kaynak) |
| Ürün ailesine göre referans kalınlık: SikaPower 0.3, SikaForce 1, SikaFast 1.5 | mm | SK (tek kaynak) |
| Uygulamada bindirme boyu genelde en az 10 | mm | SK (tek kaynak) |
| Standart bindirmeli kayma deneyi: bindirme 12.5 | mm | SK, HX |
| Standart deney yapışma alanı 25 x 12.5 (ISO 4587, EN 1465, ASTM D1002) | mm | SK (tek kaynak) |
| Standart deney sacı: alüminyum alaşım, kalınlık 1.63 | mm | HX (tek kaynak) |
| 23 °C'de ortalama kopma gerilmesi (kayma): 15..50, yapıştırıcıya göre | MPa | HX (tek kaynak) |
| Film yapıştırıcıda hizmet sıcaklığı üst sınırı 70..220; çoğu -55'e kadar sağlam | °C | HX (tek kaynak) |
| Yüzey hazırlığından yapıştırmaya en çok 2 saat | saat | SK (tek kaynak) |
| Alt malzeme sıcaklığı uygulama aralığının en çok ±5 dışında; yapıştırmadan önce yaklaşık 2 saat iklimlendirme | °C, saat | SK (tek kaynak) |
| İki bileşenli yapıştırıcıda karışım oranı sapması 10'u aşmamalı | % | SK (tek kaynak) |

Not: Yapıştırıcı kalınlığı ve bindirme için 3M ve Parker kaynakları arama özetinde görüldü ama sayfalar
açılamadı (erişim engeli); bu yüzden karta konmadı. Kalınlık satırı yalnız SK'ye dayanır.

## Kontrol listesi

- [ ] Yük kayma olarak mı taşınıyor; soyulma ve yarılma yükü engellendi mi?
- [ ] Yapıştırıcı tipi (rijit, esnek) ve ürün belli mi; tasarım kalınlığı ürünün referans kalınlığı mı?
- [ ] Yapıştırıcı kalınlığı geometriyle (dayanak, ara tutucu, dil-yuva) kontrol ediliyor mu?
- [ ] Bindirme boyu ve genişliği yazılı mı; dayanım için genişlik öncelikli düşünüldü mü?
- [ ] Bindirme uçlarında gerilme yığılmasını azaltan kordon ya da inceltme var mı?
- [ ] Yüzey hazırlığı, süre sınırı ve kür koşulu resimde ya da talimatta yazılı mı?
- [ ] Hizmet sıcaklığı yapıştırıcının aralığında mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Yapıştırılan iki yüz arasındaki boşluğu (yapıştırıcı kalınlığı) karşı yüzler arası mesafeyle ölç; birkaç
   noktada ölçüp en küçük ve en büyük değeri yaz.
2. Yapıştırıcı ayrı bir katı olarak modellendiyse kalınlığını iki yüzü arası mesafeyle ölç ve hacmini oku.
3. Bindirme boyunu yük yönünde, bindirme genişliğini yüke dik yönde iki kenar arası mesafeyle ölç.
4. Yapışma alanını iki yüzün örtüşen bölgesinin alanı olarak ölç (örtüşme yüzü ya da kesişim katısının
   yüz alanı); bindirme boyu x genişlik hesabıyla karşılaştır.
5. Dayanak ya da ara tutucu geometrisi varsa yüksekliğini ölç ve hedef yapıştırıcı kalınlığıyla karşılaştır.
6. Montajda parçaların yapıştırma yüzlerinde girişim olmadığını (çakışma hacmi sıfır) kontrol et.

## Kaynaklar

- SK: Sika, "General Guideline Structural Bonding" (Temmuz 2022, sürüm 2):
  https://esp.sika.com/dms/getdocument.get/d0a858cb-f6f4-440a-9980-35dcdc67efd6/General-Guideline-Structural-Bonding-CORP-en-07-2022-V2%20%20(1).pdf
- HX: Hexcel, "Adhesive Bonding Technology": https://hexcel.com/wp-content/uploads/2026/01/Adhesive_Bonding_Technology.pdf
- Kesin değerler için kullanılan yapıştırıcının teknik veri sayfası esas alınır.

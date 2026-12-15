---
id: welding
title: Welding · Kaynak
domain: fastening-joining
summary: Scope of weld joint types, weld symbols and design for welded parts, with minimum fillet weld size and throat to leg relation.
when_to_use: Designing a welded assembly or reading weld symbols.
keywords: [welding, weld symbol, fillet weld, throat, leg length, kaynak, kaynak sembolü, köşe kaynağı, kaynak kalınlığı]
status: draft
confidence: medium
sources: [https://www.twi-global.com/technical-knowledge/faqs/faq-how-do-you-determine-the-minimum-size-of-a-fillet-weld, https://blog.projectmaterials.com/quick-answers/materials/minimum-fillet-weld-size-aws/, https://www.twi-global.com/technical-knowledge/job-knowledge/weld-symbols]
updated: 2026-12-09
---

# Kaynak

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Kaynaklı parçada köşe kaynağının en küçük boyutunu seçmek ve kaynak sembolündeki boyutu doğru okumak.

## Özet

Köşe (fillet) kaynağının boyutu iki yolla verilir: bacak boyu (leg, ISO 2553'te z) ya da tasarım boğaz
kalınlığı (throat, ISO 2553'te a). Eşit bacaklı köşe kaynağında boğaz, bacaktan küçüktür; resimde hangisinin
yazıldığı harften anlaşılır. AWS sembollerinde boyut genelde bacak boyudur.

Kalın sacta çok küçük köşe kaynağı, hızlı soğuma yüzünden çatlayabilir; bu yüzden ana malzeme kalınlığına
göre en küçük kaynak boyutu tanımlanır.

## Temel kurallar

- ISO 2553 resminde ölçünün önündeki harfe bak: a boğaz kalınlığı, z bacak boyu, s nüfuziyet boğaz kalınlığı.
- ISO 2553'te "diğer taraf" kaynağı kesik (noktalı) referans çizgisine konur; AWS ve BS 499'da çizginin altı
  ok tarafı, üstü diğer taraftır.
- Sembolün solundaki sayı kesit boyutunu (a ya da z), sağındaki sayılar boyuna ölçüleri (kaynak boyu, sayısı,
  aralıklı kaynakta adım) verir. Ölçüsüz alın kaynağı normalde tam nüfuziyetli kabul edilir.
- Köşe kaynağı boyutunu ana malzeme kalınlığına göre en küçük değerin altına düşürme (Sayılar tablosu).
- Kaynak boyutu ince parçanın kalınlığını aşmak zorunda değildir.
- Hangi parçanın kalınlığının esas alınacağı (ince ya da kalın parça) kaynak yöntemine ve ön tavlamaya
  bağlıdır; kaynaklar burada ayrışıyor (Sayılar notu).
- Resimde kaynak boyutu verilmemişse kaynakçının tek pasoyla küçük kaynak yapmasına güvenme; boyutu yaz.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: TWI-F = TWI en küçük köşe kaynağı SSS (AWS D1.1
tablosu), PM = Project Materials AWS en küçük köşe kaynağı sayfası, TWI-S = TWI kaynak sembolleri
(tam URL'ler Kaynaklar bölümünde). Boyut bacak boyudur. "(tek kaynak)" işaretli satırlar tek kaynağa dayanır.

| Değer | Birim | Kaynak |
|---|---|---|
| Ana malzeme 6 mm altı: en küçük köşe kaynağı 3 (1/8 in) | mm | TWI-F, PM |
| Ana malzeme 6..12 mm: en küçük köşe kaynağı 5 (3/16 in) | mm | TWI-F (PM aralığı 6..13 veriyor) |
| Ana malzeme 12..20 mm: en küçük köşe kaynağı 6 (1/4 in) | mm | TWI-F (PM aralığı 13..19 veriyor) |
| Ana malzeme 20 mm üstü: en küçük köşe kaynağı 8 (5/16 in) | mm | TWI-F (PM 19..38 için 8 veriyor) |
| Ana malzeme 38..57 mm: en küçük köşe kaynağı 10 (3/8 in) | mm | PM (tek kaynak) |
| Değişken (yorulma) yüklü yapıda ince malzemede en küçük köşe kaynağı 5 (3/16 in) | mm | TWI-F (tek kaynak) |
| Resimde boyut yoksa öneri: en az iki paso, en az 6 bacak | mm | TWI-F (tek kaynak) |
| Eşit bacaklı köşe kaynağında boğaz = 0.707 x bacak | oran | PM (tek kaynak) |

Not: TWI-F tablosunda inç sınırları 1/4, 1/2, 3/4 in'dir ve mm karşılıkları 6, 12, 20 diye yuvarlanmıştır;
PM aynı inç sınırları için 6, 13, 19 mm yazıyor. Fark yuvarlamadan geliyor; sınıra yakın kalınlıkta büyük
kaynak boyutunu seç. TWI-F'ye göre düşük hidrojenli yöntemde T ince parçadır; ön tavsız düşük hidrojensiz
yöntemde T kalın parçadır ve tek paso gerekir. PM tabloyu kalın parçaya göre veriyor. Tablo AWS D1.1'den
alınmıştır; TWI-F, uluslararası standartların genelde en küçük köşe kaynağı vermediğini belirtiyor.

## Kontrol listesi

- [ ] Kaynak sembolünde boyutun a (boğaz) mı, z (bacak) mı olduğu belli mi?
- [ ] Ok tarafı ve diğer taraf kaynakları doğru çizgide mi?
- [ ] Köşe kaynağı boyutu ana malzeme kalınlığının en küçük değerinin üstünde mi?
- [ ] Kaynak boyutu ince parçanın kalınlığını gereksiz yere aşmıyor mu?
- [ ] Yorulma yükü varsa yükseltilmiş en küçük değer kullanıldı mı?
- [ ] Kaynak boyu ve aralıklı kaynakta adım yazılı mı?
- [ ] Kaynak torcu için erişim ve kaynak sırasındaki çarpılma düşünüldü mü?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Birleşen parçaların kalınlığını iki karşı yüz arası mesafeyle ölç; ince ve kalın parçayı yaz.
2. Kaynak katı olarak modellendiyse kesit al; kaynak üçgeninin iki dik kenarını (bacakları) kesitte ölç.
3. Boğazı kesitte kökten kaynak yüzüne dik en kısa mesafe olarak ölç ve 0.707 x bacak hesabıyla karşılaştır.
4. Kaynak yalnız sembol ya da kozmetik kaynak olarak varsa, sembolün boyut değerini ve harfini (a ya da z)
   oku; boğaz verilmişse bacağı hesapla, hesabı göster.
5. Bacak boyunu Sayılar tablosundaki en küçük değerle, ince parçanın kalınlığıyla da üst sınır olarak karşılaştır.
6. Kaynak boyunu kaynak yolunun eğri uzunluğu olarak ölç ve resimdeki değerle karşılaştır.

## Kaynaklar

- TWI-F: TWI, "How do you determine the minimum size of a fillet weld?" (AWS D1.1 tablosu ve dipnotları):
  https://www.twi-global.com/technical-knowledge/faqs/faq-how-do-you-determine-the-minimum-size-of-a-fillet-weld
- PM: Project Materials, "Minimum fillet weld size per AWS":
  https://blog.projectmaterials.com/quick-answers/materials/minimum-fillet-weld-size-aws/
- TWI-S: TWI, "Weld symbols" (ISO 2553 harfleri, ok ve diğer taraf): https://www.twi-global.com/technical-knowledge/job-knowledge/weld-symbols
- Resmi değerler için AWS D1.1 ve ISO 2553 esas alınır.

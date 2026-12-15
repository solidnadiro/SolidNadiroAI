---
id: belts-and-pulleys
title: Belts and pulleys · Kayışlar ve kasnaklar
domain: mechanisms
summary: Timing belt pitches, teeth in mesh, efficiency of synchronous and V-belt drives and how to lay out a belt drive.
when_to_use: Designing a belt drive, choosing a timing belt profile or pulleys, or setting a centre distance.
keywords: [belt, pulley, timing belt, GT2, HTD, V-belt, kayış, kasnak, triger kayışı, dişli kayış, V kayış]
status: draft
confidence: medium
sources: [https://www.roymech.co.uk/Useful_Tables/Drive/Timing_Belts.html, https://courses.ideate.cmu.edu/16-223/f2021/text/reference/timing-belts.html, https://gatesbeltsandapplications.blogspot.com/2012/05, https://reliamag.com/topics/guides/v-belt-energy-loss-doe-numbers, https://docs.wcproducts.com/welcome/frc-build-system/belts-chain-and-gears/belts-and-pulleys]
updated: 2026-12-09
---

# Kayışlar ve kasnaklar

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Dişli (senkron) ya da sürtünmeli kayışla iki mil arasında güç ve hareket aktarımını tasarlamak.

## Özet

Dişli kayış (triger kayışı) kasnağa dişleriyle oturur, kaymaz ve sabit hız oranı verir; konumlama
eksenlerinde (3B yazıcı, CNC, robot) tercih edilir. V kayış sürtünmeyle çalışır, kayabilir ve zamanla gevşer.

Dişli kayış profili hatve (iki diş arası mesafe, mm ya da inç) ve diş biçimiyle tanımlanır: MXL, XL, L
trapez diş; HTD ve GT2 kavisli diş. Kayış ile kasnağın profili ve hatvesi aynı olmalıdır.

Katalogdaki güç değerleri küçük kasnakta belli bir sayıda dişin kavramada olduğu varsayımıyla verilir;
daha az diş kavrarsa güç değeri düşürülür.

## Temel kurallar

- Kayış ve kasnağın profili (GT2, HTD, T, MXL ...) ve hatvesi aynı seçilir; farklı profiller karıştırılmaz.
- Küçük kasnakta kavramadaki diş sayısı en az 6 tutulur; daha azında güç değeri düşürülür (RM, GB).
- Kasnak bölüm dairesi çevresi = hatve × diş sayısı; bölüm çapı d = hatve × z / π.
- Hız oranı = büyük kasnak diş sayısı / küçük kasnak diş sayısı.
- Eksenler arası mesafe, kayış boyu standart bir diş sayısına denk gelecek şekilde seçilir; kayış boyu
  hatvenin tam katıdır. Gerdirme için bir kasnak ya da motor kızaklı (oluklu delik) bağlanır (CMU).
- Senkron kayışta kasnakların hizası doğru olmalıdır (RM); kasnak eksenleri paralel, kayış düzlemleri aynı.
- Kasnak malzemesi için çevresel hız sınırı vardır; dökme demir kasnak için güvenli sınır aşılmamalıdır (RM).
- Kesin güç hesabı ve en küçük kasnak diş sayısı için üreticinin tasarım kataloğu kullanılır; bu kart onun
  yerine geçmez.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: RM = Roymech timing belt sayfası, CMU = Carnegie
Mellon timing belt rehberi, GB = Gates uygulama blogu (Minimum Belt Wrap and Tooth Engagement), RL = Reliamag
DOE verim sayıları yazısı, WCP = WCP belts and pulleys sayfası (tam URL'ler Kaynaklar bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| GT2 hatvesi: 2.00 | mm | CMU (tek kaynak) |
| GT2 2 mm diş yüksekliği: 0.76 | mm | CMU (tek kaynak) |
| GT2 2 mm kayış kalınlığı: 1.52 | mm | CMU (tek kaynak) |
| MXL hatvesi: 2.032 (0.080 inç) | mm | RM, CMU |
| XL hatvesi: 5.08 (0.200 inç) | mm | RM, CMU |
| L hatvesi: 9.525 (0.375 inç) | mm | RM, CMU |
| HTD hatveleri: 3, 5, 8, 14 | mm | RM; 5 mm için ayrıca WCP |
| Küçük kasnakta kavramadaki en az diş sayısı: 6 | diş | RM, GB |
| 6'dan eksik her diş için güç değeri düşümü: 20 | % | GB, RM (kavrama katsayısı tablosu: 5 diş 0.8, 4 diş 0.6) |
| Doğru tasarlanmış senkron kayış verimi: yaklaşık 98 | % | RM, RL |
| V kayış verimi, takıldığı anda: 95..98 | % | RL (tek kaynak) |
| V kayış verimi, kayma sonrası nominal: 93 | % | RL (tek kaynak) |
| Tek kademe kayış redüksiyonu, tipik: 1:1..1:6 | oran | CMU (tek kaynak) |
| Dökme demir kasnak çevresel hız sınırı: 2000 | m/dk | RM (tek kaynak) |
| Sfero döküm kasnak çevresel hız sınırı: 2500..3000 | m/dk | RM (tek kaynak) |

Not: GT2 ve HTD için en küçük kasnak diş sayısı ya da çapı bu oturumda okunabilir bir kaynakta bulunamadı
(Gates ve SDP/SI katalogları PDF ya da erişim engelli olduğu için okunamadı); karta konmadı.

## Kontrol listesi

- [ ] Kayış ve kasnak profili ile hatvesi aynı mı?
- [ ] Hız oranı diş sayılarından hesaplandı mı?
- [ ] Küçük kasnakta kavramadaki diş sayısı en az 6 mı; değilse güç düşümü uygulandı mı?
- [ ] Kayış boyu hatvenin tam katı ve standart bir boya denk geliyor mu?
- [ ] Gerdirme için ayar payı (kızak, gergi kasnağı) var mı?
- [ ] Kasnaklar aynı düzlemde ve eksenleri paralel mi?
- [ ] Konumlama ekseninde kayan V kayış yerine dişli kayış mı seçildi?
- [ ] En küçük kasnak boyutu üretici kataloğuyla kontrol edildi mi?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. İki kasnağın dönme eksenlerini topoloji sorgusuyla bul; eksenler arası mesafeyi ölç ve kayış boyu
   hesabında kullanılan değerle karşılaştır.
2. Eksenler arası açıyı ölç; paralel olmalı (0°). Her kasnağın orta düzlemi ile kayış düzlemi arasındaki
   eksenel kaymayı ölç.
3. Kasnak bölüm çapını hatve × z / π ile hesapla; modelde kasnak dış çapını ölç ve bölüm çapından küçük
   olduğunu kontrol et (dişli kasnakta dış çap bölüm çapının altındadır).
4. Kayış yolunu taslakta iki daireye teğet çizgilerle kur; yol uzunluğunu ölç ve hatveye bölerek diş sayısını
   bul; tam sayı değilse eksenler arası mesafeyi düzelt.
5. Küçük kasnakta kayışın sardığı açıyı ölç (teğet noktalar arasındaki açı); sarılan diş sayısı = açı / 360 × z.
   Bu sayı 6'nın altındaysa raporda yaz.
6. Gerdirme ayar aralığının her iki ucunda kayışın kasnak, gövde ve başka parçalarla girişimini kontrol et.

## Kaynaklar

- RM: Roymech, "Timing Belts": https://www.roymech.co.uk/Useful_Tables/Drive/Timing_Belts.html
- CMU: Carnegie Mellon IDeATe, "Timing Belt Guide":
  https://courses.ideate.cmu.edu/16-223/f2021/text/reference/timing-belts.html
- GB: Gates uygulama blogu, "Minimum Belt Wrap and Tooth Engagement" (Mayıs 2012):
  https://gatesbeltsandapplications.blogspot.com/2012/05
- RL: Reliamag, "Do V-Belts Waste 5% of Motor Energy? Tracing the DOE Numbers" (ABD Enerji Bakanlığı Motor
  Systems Tip Sheet #5 baskılarını karşılaştırır): https://reliamag.com/topics/guides/v-belt-energy-loss-doe-numbers
- WCP: WCP, "Belts and Pulleys":
  https://docs.wcproducts.com/welcome/frc-build-system/belts-chain-and-gears/belts-and-pulleys
- Kayış seçimi ve güç hesabı için kayış üreticisinin tasarım kataloğu esas alınır.

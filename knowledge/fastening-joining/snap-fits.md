---
id: snap-fits
title: Snap fits · Klipsli bağlantılar
domain: fastening-joining
summary: Scope of cantilever, annular and torsional snap-fit joints in plastic parts, with permissible strain, arm taper and root radius rules.
when_to_use: Designing a clip or latch that joins plastic parts without screws.
keywords: [snap fit, latch, clip, cantilever, permissible strain, klips, tırnak, geçmeli bağlantı, kancalı bağlantı]
status: draft
confidence: low
sources: [https://fab.cba.mit.edu/classes/S62.12/people/vernelle.noel/Plastic_Snap_fit_design.pdf, https://www.fictiv.com/articles/how-to-design-snap-fit-components]
updated: 2026-12-09
---

# Klipsli bağlantılar

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Plastik parçalarda konsol (cantilever) tırnaklı klipsi, malzemenin izin verilen birim uzamasına göre
ölçülendirmek.

## Özet

Klipsli bağlantıda esnek bir kol (tırnak) takma sırasında eğilir ve bir çıkıntının (undercut) arkasına
oturur. Takma sırasındaki sehim, çıkıntının yüksekliğine eşittir. Kolun kökündeki en büyük birim uzama,
malzemenin izin verilen kısa süreli birim uzamasını aşmamalıdır.

Konsol klipsin yanında halka (annular) ve burulma (torsion) klipsleri de vardır; bu kart sayıları konsol
klips için verir. Malzeme değerleri genel yol göstericidir; kesin değer malzeme üreticisinden alınır.

## Temel kurallar

- Sehimi (çıkıntı yüksekliğini) malzemenin izin verilen birim uzamasından hesapla; tersini yapma.
- Sık sökülüp takılacak klipste izin verilen birim uzamanın yalnız bir kısmını kullan (Sayılar tablosu).
- Kolun kalınlığını kökten uca doğru doğrusal incelt: aynı sehimde kökteki birim uzama düşer.
- En zayıf kesit köktür: kökte yuvarlatma şarttır, ama çok büyük yuvarlatma kalın kesit ve çökme yapar.
- Dik geri dönüş yüzlü klips, dışarıdan bir pencereyle açılmadıkça sökülemez (açı Sayılar tablosunda);
  geri dönüş açısı takma açısına eşitse takma ve sökme kuvveti aynıdır.
- Kalıplanan klipste kol ve karşı yüzlere çıkma açısı ver.
- 3B baskıda kolu baskı katmanlarına paralel yatır; Z yönünde basılan kolda izin verilen değeri düşür.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: BY = Bayer "Snap-Fit Joints for Plastics, A Design
Guide", FI = Fictiv snap-fit rehberi (tam URL'ler Kaynaklar bölümünde). "(tek kaynak)" işaretli satırlar tek
kaynağa dayanır. Birim uzama değerleri 23 °C ve tek takma içindir (BY).

| Değer | Birim | Kaynak |
|---|---|---|
| İzin verilen kısa süreli birim uzama, PC (Makrolon): 4 | % | BY (tek kaynak) |
| İzin verilen kısa süreli birim uzama, PC/ABS (Bayblend): 2.5 | % | BY (tek kaynak) |
| İzin verilen kısa süreli birim uzama, yüzde 10 cam elyaflı PC: 2.2; yüzde 20: 2.0 | % | BY (tek kaynak) |
| Sık sökme ve takmada kullanılacak oran: tek takma değerinin yaklaşık 60'ı | % | BY (tek kaynak) |
| Amorf malzemede tek ve kısa takmada akma birim uzamasının en çok yaklaşık 70'i | % | BY (tek kaynak) |
| Cam elyaflı malzemede izin verilen değer: kopma uzamasının yaklaşık yarısı | oran | BY (tek kaynak) |
| Kalınlığı uca doğru yarıya inen kol, sabit kesitli kola göre sehimi 60'tan fazla artırır | % | BY (tek kaynak) |
| Kök yuvarlatması en az 0.015 in (0.38 mm) | in | BY (tek kaynak) |
| Gerilme yığılmasında azalmanın doyduğu oran R/h = 0.6 (kalın kesit uyarısıyla) | oran | BY (tek kaynak) |
| Kök yuvarlatması: et kalınlığının yaklaşık yarısı (kalıplama) | oran | FI (tek kaynak) |
| Birim uzama: ε = 1.5 x t x y / (L² x Q); basit kolda Q = 1 | formül | FI (tek kaynak) |
| 3B baskı izin verilen birim uzama: ABS 7, PLA 4..8, naylon 4..15 | % | FI (tek kaynak) |
| Z yönünde basılan kolda izin verilen değeri düşürme oranı: 50 | % | FI (tek kaynak) |
| Klips kolu ve karşı yüzlerde çıkma açısı: 1..2 (iki yan) | derece | FI (tek kaynak) |
| Sökülemez klipste geri dönüş açısı: 90 | derece | FI (tek kaynak) |

Formüldeki harfler: t kol kökündeki kalınlık, y sehim (çıkıntı yüksekliği), L kol boyu, Q sehim büyütme
katsayısı. mm cinsinden kök yuvarlatması BY'nin inç değerinin çevrimidir (0.015 x 25.4).

## Kontrol listesi

- [ ] Malzeme ve izin verilen birim uzama belli mi, kaynağı yazıldı mı?
- [ ] Sık sökülecekse azaltılmış değer kullanıldı mı?
- [ ] Çıkıntı yüksekliği (sehim) birim uzama formülüyle kontrol edildi mi?
- [ ] Kol kökten uca inceliyor mu?
- [ ] Kökte yuvarlatma var mı; yuvarlatma kalın kesit yaratmıyor mu?
- [ ] Takma ve geri dönüş açıları sökülebilirlik isteğine uygun mu?
- [ ] Kalıplanacaksa kol ve karşı yüzlerde çıkma açısı var mı?
- [ ] 3B baskıda kolun baskı yönü ve Z yönü azaltması düşünüldü mü?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Kol boyunu L ölç: kök yüzünden (yuvarlatma başlangıcı değil, kolun bağlandığı duvar yüzü) çıkıntının
   ortasına kadar kol ekseni boyunca mesafe.
2. Kol kalınlığını kökte ve uçta iki karşı yüz arası mesafeyle ölç; incelme oranını (uç / kök) hesapla.
3. Çıkıntı yüksekliğini y ölç: kolun iç yüzünden çıkıntının tepesine, kol yüzüne dik mesafe. Montajda
   karşı parçanın kenarıyla örtüşme (girişim) miktarını ölçmek aynı değeri verir.
4. Kök yuvarlatmasının yarıçapını yüz sorgusundan oku; R/h oranını hesapla.
5. ε = 1.5 x t x y / L² hesabını (Q = 1) ölçülen değerlerle yap, hesabı göster ve malzemenin izin verilen
   değeriyle karşılaştır.
6. Takma ve geri dönüş yüzlerinin kol eksenine göre açısını açı ölçümüyle oku.

## Kaynaklar

- BY: Bayer MaterialScience, "Snap-Fit Joints for Plastics, A Design Guide" (Tablo 2, izin verilen kısa süreli
  birim uzama; Şekil 9 kök yuvarlatması): https://fab.cba.mit.edu/classes/S62.12/people/vernelle.noel/Plastic_Snap_fit_design.pdf
- FI: Fictiv, "How to design snap fit components": https://www.fictiv.com/articles/how-to-design-snap-fit-components
- Kesin değerler için kullanılan malzemenin üretici veri sayfası ve klips tasarım kılavuzu esas alınır.

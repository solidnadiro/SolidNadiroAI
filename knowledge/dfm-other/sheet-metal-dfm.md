---
id: sheet-metal-dfm
title: Sheet metal DFM · Sac metal üretilebilirlik
domain: dfm-other
summary: Manufacturing rules for laser cut and press brake bent sheet parts, hole and feature distances from bends and edges, minimum hole, notch and tab sizes, thickness range and tolerances.
when_to_use: A sheet part goes to laser cutting and press brake bending and its features need a manufacturability check (sac metal, lazer kesim, abkant).
keywords: [sheet metal DFM, laser cutting, press brake, hole to bend, hole to edge, notch, tab, tolerance, sac metal, lazer kesim, abkant, delik büküm mesafesi, kenar mesafesi, tolerans]
status: draft
confidence: low
sources: [https://www.protolabs.com/services/sheet-metal-fabrication/design-guidelines/, https://protolabs.com/resources/design-tips/the-basics-of-bend-radii-in-sheet-metal, https://www.3ds.com/make/solutions/blog/bending-sheet-metals-basics, https://blog.fictiv.com/specifications/sheet-metal, https://sendcutsend.com/blog/the-ultimate-guide-to-sheet-metal-plastic-bending/]
updated: 2026-12-09
---

# Sac metal üretilebilirlik

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Lazer kesim ve abkant bükümle yapılacak sac parçada delik, çentik ve tırnakların konumunu ve boyunu,
büküm açısı ve ölçü toleranslarını imalata uygun seçmek.

## Özet

Sac parça önce düz olarak kesilir (lazer, plazma, zımba), sonra abkantta bükülür. Bükümün yakınındaki
delik ve kesikler büküm sırasında uzar ve biçimini kaybeder; kenara çok yakın delik kenarı yırtar ya da
çarpıtır. Bu yüzden delik ile büküm ve delik ile kenar arasında en küçük mesafe gerekir. Bükümden geçen
ölçülerin toleransı düz yüzeydeki ölçülerden büyüktür ve her büküm toleransı biraz daha açar.

Bu kart imalat kurallarını verir; büküm yarıçapı, K-faktörü, flanş boyu ve büküm boşluğu
`sheet-metal-design` kartındadır. Kural değerlerinin çoğu sac kalınlığının katıdır (t = sac kalınlığı).

## Temel kurallar

- Delik ve kesikleri bükümden en az tablodaki mesafe kadar uzak tut. Kaynaklar farklı mesafe veriyor;
  imalatçı belli değilse en tutucu değeri kullan.
- Bükümün yakınına delik gerekiyorsa büküm boşluğu aç ya da deliği bükümden sonra del.
- Delik ve kanal genişliğini sac kalınlığından küçük yapma.
- Delikleri kenardan tablodaki en küçük mesafe kadar uzak tut.
- Çentik ve tırnak genişliğini ve boyunu tablodan seç.
- Kritik ölçüleri mümkünse aynı düz yüzey üzerinde ver; bükümden geçen ölçüye sıkı tolerans koyma.
- Sac kalınlığını imalatçının işleyebildiği aralıktan seç.
- Teknik resimde ölçüleri bükümden geçen zincir yerine tek bir referans kenardan ver.

## Sayılar

Her satırda birim ve kaynak zorunlu. t = sac kalınlığı, R = iç büküm yarıçapı. Kaynak kısaltmaları:
PL-DG = Protolabs sac tasarım kılavuzu, PL-BR = Protolabs büküm yarıçapı sayfası, 3DS = Dassault Systèmes
büküm temelleri yazısı, FIC = Fictiv sac şartnamesi, SCS = SendCutSend büküm kılavuzu (tam URL'ler Kaynaklar
bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| Delik ile büküm arası en küçük mesafe: 4 × t | oran | PL-DG (tek kaynak; bükümden bu mesafe içindeki unsur bozulma riskinde) |
| Delik ile kenar ve iç köşe arası en küçük mesafe: 4 × t | oran | PL-BR (tek kaynak) |
| Delik ile büküm arası en küçük mesafe: 2.5 × t | oran | 3DS (tek kaynak) |
| Delik ile büküm arası en küçük mesafe: 2.5 × t + R | oran | FIC (tek kaynak) |
| En küçük delik ve kanal çapı: 1 × t | oran | PL-DG, FIC (FIC ayrıca en az 0.031 in) |
| Delik ile kenar arası, sac ≤ 0.914 mm: 1.574 | mm | PL-DG (tek kaynak) |
| Delik ile kenar arası, daha kalın sac: en az 3.175 | mm | PL-DG (tek kaynak) |
| Delik ile kenar arası: ≥ 2 × t (en az 0.062 in) | oran | FIC (tek kaynak) |
| Çentik genişliği: t ya da 1.016 mm, hangisi büyükse; boyu genişliğin en çok 5 katı | mm | PL-DG (tek kaynak) |
| Tırnak genişliği: 2 × t ya da 3.200 mm, hangisi büyükse; boyu genişliğin en çok 5 katı | mm | PL-DG (tek kaynak) |
| Büküm açısı toleransı: ±1 | ° | PL-DG; SCS (24 in'e kadar bükümler) |
| Büküm açısı toleransı, 24 in'den uzun bükümler: ±2 | ° | SCS (tek kaynak) |
| Tek yüzeyde kenar-kenar, kenar-delik, delik-delik toleransı (0.13 in altı sac): ±0.13 | mm | PL-DG (tek kaynak; FIC en sıkı ±0.005 in veriyor) |
| Üç ve daha fazla bükümden geçen ölçü toleransı (0.13 in altı sac): 0.76 | mm | PL-DG (tek kaynak) |
| İşlenebilen sac kalınlığı aralığı: 0.609..6.35 | mm | PL-DG (tek kaynak) |

Not: Delik ile büküm mesafesinde üç kaynak üç farklı kural veriyor; mesafenin nereden ölçüldüğü (büküm
hattı, büküm yüzeyinin başladığı yer ya da iç yüzey) kaynaklarda açıkça tanımlanmamış. Tolerans satırları
tek imalatçıya aittir; parçayı yapacak imalatçının tablosu önce gelir.

## Kontrol listesi

- [ ] Her delik ve kesik bükümden tablodaki en tutucu mesafe kadar uzak mı, değilse büküm boşluğu var mı?
- [ ] Delik ve kanal genişlikleri sac kalınlığından büyük mü?
- [ ] Delikler kenardan yeterince uzak mı?
- [ ] Çentik ve tırnak genişlikleri ve boy/genişlik oranları tabloya uyuyor mu?
- [ ] Bükümden geçen ölçülere düz yüzey toleransı verilmemiş mi?
- [ ] Sac kalınlığı imalatçının aralığında mı?
- [ ] Teknik resimde ölçüler tek referans kenardan mı verildi?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Sac kalınlığını iki karşı yüz arası mesafeyle ölç.
2. Her deliğin silindirik yüzünden yarıçapı oku, çapı kalınlıkla karşılaştır.
3. Bükümlü modelde ya da açınımda her delik kenarından en yakın büküm yüzeyinin başladığı çizgiye mesafeyi
   ölç; değeri kalınlığa ve iç yarıçapa göre oranlayıp tablodaki satırlarla karşılaştır. Hangi referanstan
   ölçtüğünü raporda yaz.
4. Açınımda her delik kenarından en yakın dış kenara mesafeyi ölç.
5. Çentik ve tırnakların genişliğini ve boyunu açınımda ölç, oranlarını hesapla.
6. Açınımın sınır kutusunu ölç ve imalatçının tabla ölçüsüne sığdığını kontrol et.

## Kaynaklar

- PL-DG: Protolabs, sac metal tasarım kılavuzu:
  https://www.protolabs.com/services/sheet-metal-fabrication/design-guidelines/
- PL-BR: Protolabs, sac büküm yarıçapı temelleri:
  https://protolabs.com/resources/design-tips/the-basics-of-bend-radii-in-sheet-metal
- 3DS: Dassault Systèmes, sac bükümün temelleri: https://www.3ds.com/make/solutions/blog/bending-sheet-metals-basics
- FIC: Fictiv, sac metal şartnamesi: https://blog.fictiv.com/specifications/sheet-metal
- SCS: SendCutSend, sac ve plastik büküm kılavuzu:
  https://sendcutsend.com/blog/the-ultimate-guide-to-sheet-metal-plastic-bending/
- Kesin kurallar ve toleranslar için parçayı yapacak imalatçının kılavuzu esas alınır.

---
id: bearings
title: Bearings · Rulmanlar ve yataklar
domain: machine-elements
summary: Scope of rolling and plain bearings, their selection, boundary dimensions, shaft and housing fits and abutment design.
when_to_use: Supporting a rotating shaft, choosing a bearing or modelling its shaft seat and housing bore.
keywords: [bearing, ball bearing, deep groove, bushing, abutment, rulman, yatak, burç, rulman yatağı, omuz]
status: draft
confidence: medium
sources: [https://www.mikipulley.co.jp/en/resources/standards-bearing-mounting-dimensions, https://www.nsk.com/engineering/6000-dgbb-sr.html, https://www.nsk.com/engineering/6004-dgbb-sr.html, https://www.nsk.com/engineering/6204-dgbb-sr.html, https://www.nhbb.com/knowledge-center/engineering-reference/ball-roller-bearings/shaft-housing-fits, https://product.minebeamitsumi.com/en/technology/bearing/ballbearings_cat-3_004-10.html]
updated: 2026-12-09
---

# Rulmanlar ve yataklar

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Sabit bilyalı rulmanı seçmek, mil yatağını ve gövde deliğini doğru geçme ve omuz ölçüleriyle modellemek.

## Özet

Sabit bilyalı rulmanların dış ölçüleri (delik d, dış çap D, genişlik B, pah r) ISO boyut serilerine göre
standarttır; aynı numaralı rulman farklı üreticilerde aynı ölçüdedir. Aynı delik çapı için birden çok seri
vardır: daha geniş ve daha büyük dış çaplı seri daha çok yük taşır (Sayılar tablosundaki örnekleri karşılaştır).

Modelde rulmanın oturduğu mil ve gövde üç şeyle tanımlanır: oturma yüzeyinin tolerans sınıfı, eksenel dayanma
için omuz çapı ve omuz köşesindeki en büyük kavis yarıçapı. Bu üç değer rulman kataloğundan okunur.

## Temel kurallar

- Yük yönüne göre dönen halka sıkı, duran halka boşluklu ya da geçiş geçmesiyle takılır. Halkası boşluklu
  kalan ve yüke göre dönen halka oturduğu yüzeyde kayar (creep) ve yüzeyi aşındırır.
- Klasik motor ya da dişli mili düzeninde iç halka mille döner, yük yönü sabittir: mil geçmesi sıkı ya da geçiş,
  gövde geçmesi boşluklu seçilir.
- Gövde deliği eksenel bölünmüşse ve dış halka duruyorsa daha gevşek sınıf, bölünmemiş gövdede bir derece daha
  sıkı sınıf önerilir (Sayılar tablosu).
- Omuz çapı iç halkada en az da min, dış halkada en çok Da max olmalı: omuz halkanın yalnız kendi alnına
  dayanmalı, kafes ve contaya değmemelidir.
- Omuz köşesindeki kavis yarıçapı rulman pahından (ra max) büyük olursa rulman omuza oturmaz. Kavis daha büyük
  gerekiyorsa ara bilezik kullan.
- Abutment ölçüleri kaynaklar arasında küçük farklar gösteriyor; seçilen üreticinin kataloğunu esas al.
- Sabit ve serbest yatak: bir milde iki rulmandan yalnız biri eksenel olarak iki yönde tutulur, diğeri gövdede
  eksenel kayabilmelidir (ısıl uzama için).
- Tolerans sınıflarının µm karşılıkları için `knowledge/tolerancing/iso-286-fits.md` kartına bak.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: MIKI = Miki Pulley JIS rulman montaj ölçüleri,
NSK = NSK ürün sayfası (6000, 6004, 6204), NHBB = NHBB mil ve gövde geçmeleri, MM = MinebeaMitsumi geçme
sayfası (tam URL'ler Kaynaklar bölümünde). "(tek kaynak)" işaretli satırlar ikinci kaynakla doğrulanmadı.

| Değer | Birim | Kaynak |
|---|---|---|
| 6000: d × D × B = 10 × 26 × 8, r min 0.3 | mm | MIKI, NSK |
| 6004: d × D × B = 20 × 42 × 12, r min 0.6 | mm | MIKI, NSK |
| 6201: d × D × B = 12 × 32 × 10, r min 0.6 | mm | MIKI (tek kaynak) |
| 6204: d × D × B = 20 × 47 × 14, r min 1 | mm | MIKI, NSK |
| 6004 omuz: mil da min 25, gövde Da max 37, kavis ra max 0.6 | mm | MIKI |
| 6004 omuz: mil da min 24, gövde Da max 38, kavis ra max 0.6 | mm | NSK |
| 6204 omuz: mil da min 26, gövde Da max 41, kavis ra max 1 | mm | MIKI |
| 6204 omuz: mil da min 25, gövde Da max 42, kavis ra max 1 | mm | NSK |
| 6004 temel dinamik yük Cr 10300, statik C0r 5000 | N | NSK (tek kaynak) |
| 6204 temel dinamik yük Cr 14100, statik C0r 6600 | N | NSK (tek kaynak) |
| Mil, iç halka dönüyor, normal yük, Ø18 mm'ye kadar: j5; üstü: k5 | tolerans sınıfı | NHBB; MM listesinde js5 ve k5 bu yük durumu için var |
| Mil, iç halka yüke göre duruyor: h5, h6, g6, f6 | tolerans sınıfı | MM (tek kaynak) |
| Gövde, dış halka duruyor, eksenel bölünmüş gövde: H7 | tolerans sınıfı | NHBB, MM |
| Gövde, dış halka duruyor, bölünmemiş gövde: H6 | tolerans sınıfı | NHBB, MM |
| Gövde, dış halka kolay kaymalı (serbest yatak): G7 | tolerans sınıfı | NHBB, MM |

Not: NHBB tablosu inç verir; çap sınırı tabloda mm karşılığıyla yazıldı. NHBB ve MM değerleri
normal hassasiyet sınıfı (ABEC 1 ve grade 0) rulman ve dolu çelik mil içindir; boş ya da demir dışı milde
daha sıkı geçme gerekebilir (NHBB).

## Kontrol listesi

- [ ] Rulman numarası ve dış ölçüleri (d, D, B, r) üretici kataloğundan alındı mı?
- [ ] Hangi halkanın yüke göre döndüğü belirlendi ve geçmeler buna göre seçildi mi?
- [ ] Mil ve gövde oturma yüzeylerinde tolerans sınıfı resimde yazılı mı?
- [ ] Mil omzu da min değerinden büyük, gövde omzu Da max değerinden küçük mü?
- [ ] Omuz kavisi ra max değerini aşmıyor mu (ya da kanal açılmış mı)?
- [ ] Bir rulman sabit, diğeri serbest mi; serbest olanın eksenel kayma payı var mı?
- [ ] Rulmanın sökülebilmesi için omuz yüksekliği çektirme aparatına yer bırakıyor mu?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Mil yatağının ve gövde deliğinin silindirik yüzlerini seç, topoloji sorgusundan yarıçapı oku, ikiyle çarp;
   rulmanın d ve D değeriyle karşılaştır.
2. Yatak boyunu (omuzdan pul ya da segman kanalına kadar) iki düzlem yüz arasındaki mesafeyle ölç; rulman
   genişliği B ile karşılaştır.
3. Omuz çapını omuz silindir yüzünün yarıçapından ölç; mil için da min değerinden büyük, gövde için Da max
   değerinden küçük olduğunu yaz.
4. Omuz köşesindeki kavis yüzünü seç, yarıçapını oku; ra max ile karşılaştır.
5. Montajda rulman ile mil ve gövde arasında eş eksenliği eksenler arası mesafe ve açıyla, rulmanın omuza
   değdiğini iki yüz arası mesafenin sıfır olmasıyla kontrol et.
6. Modelin nominal çapta mı çizildiğini raporda söyle; geçme sınıfı modelde değil, resimde görünür.

## Kaynaklar

- MIKI: Miki Pulley, "Ball Bearing Standard Dimensions Table, excerpt from JIS":
  https://www.mikipulley.co.jp/en/resources/standards-bearing-mounting-dimensions
- NSK ürün sayfaları: https://www.nsk.com/engineering/6000-dgbb-sr.html,
  https://www.nsk.com/engineering/6004-dgbb-sr.html, https://www.nsk.com/engineering/6204-dgbb-sr.html
- NHBB: "Shaft and housing fits":
  https://www.nhbb.com/knowledge-center/engineering-reference/ball-roller-bearings/shaft-housing-fits
- MM: MinebeaMitsumi, bilyalı rulman geçmeleri:
  https://product.minebeamitsumi.com/en/technology/bearing/ballbearings_cat-3_004-10.html
- Resmi değerler için ISO 15 (dış ölçüler) ve rulman üreticisinin güncel kataloğu esas alınır.

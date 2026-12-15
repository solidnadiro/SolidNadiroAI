---
id: sla-dfm
title: SLA DFM · SLA baskı için tasarım
domain: dfm-additive
summary: Design rules for resin vat printing, covering walls, overhangs, bridges, holes, details and hollowing.
when_to_use: A part will be printed in resin.
keywords: [SLA, resin printing, reçine baskı]
status: draft
confidence: medium
sources: [https://www.hubs.com/knowledge-base/how-design-parts-sla-3d-printing/, https://formlabs.com/global/white-papers/form-4-design-guide/]
updated: 2026-12-09
---

# SLA baskı için tasarım

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Bu kart tek bir konuyu kapsar: SLA baskı için tasarım.

## Özet

SLA, sıvı reçineyi ışıkla katman katman sertleştirir. İnce detay ve düzgün yüzey verir, ancak çıkıntılar ve
köprüler destek ister, içi boşaltılmış parçalarda reçine tahliyesi gerekir. Değerler yazıcı kuşağına göre değişir:
yeni yazıcılar (ör. Formlabs Form 4) genel hizmet bürosu değerlerinden daha ince et ve detay basabilir.

## Temel kurallar

- Desteksiz duvarları destekli duvarlardan kalın tasarla; desteksiz ince duvar eğilir ya da kopar.
- Desteksiz çıkıntıları kısa tut, mümkünse yataydan bir açıyla yükselt.
- Geniş yatay köprüleri kısa tut; ince köprüler daha uzun basılabilir.
- Küçük delikler baskıda kapanabilir; sınırın altında delik gerekiyorsa sonradan del.
- İçi boşaltılmış parçada en az bir tahliye deliği aç; her kapalı boşluğa ayrı delik gerekir.
- Kabartma ve oyma detayları en küçük yükseklik ve genişliğin üstünde tut.
- Değeri kullanacağın yazıcının kılavuzundan seç; iki kaynak arasındaki fark yazıcı kuşağından gelir.

## Sayılar

Her satırda birim ve kaynak zorunlu.

| Değer | Birim | Kaynak |
|---|---|---|
| Destekli duvar en az 0.4 (genel hizmet bürosu) | mm | Hubs, How to design parts for SLA |
| Destekli duvar önerilen 0.2 (Form 4) | mm | Formlabs, Form 4 Design Guide |
| Desteksiz duvar en az 0.6 (genel hizmet bürosu) | mm | Hubs, How to design parts for SLA |
| Desteksiz duvar önerilen 0.2 (Form 4) | mm | Formlabs, Form 4 Design Guide |
| Desteksiz çıkıntı 1.0 mm'den kısa ve yataydan en az 19° | mm, ° | Hubs, How to design parts for SLA |
| Desteksiz çıkıntı uzunluğu en fazla 5.0 (Form 4) | mm | Formlabs, Form 4 Design Guide |
| Geniş yatay köprü 21'den kısa | mm | Hubs, How to design parts for SLA |
| Delik: 0.8'in altındaki çaplar baskıda kapanabilir (aynı sayfanın özet tablosu 0.5 der) | mm | Hubs, How to design parts for SLA |
| En küçük delik çapı önerilen 0.5 (Form 4) | mm | Formlabs, Form 4 Design Guide |
| Kabartma detay yüksekliği en az 0.1 | mm | Hubs, How to design parts for SLA; Formlabs, Form 4 Design Guide |
| Oyma detay en az 0.4 genişlik ve 0.4 derinlik (genel), 0.15 (Form 4) | mm | Hubs, How to design parts for SLA; Formlabs, Form 4 Design Guide |
| İçi boşaltılmış parçada duvar en az 2 | mm | Hubs, How to design parts for SLA |
| Tahliye deliği çapı en az 3.5 (genel), en az 0.75 (Form 4) | mm | Hubs, How to design parts for SLA; Formlabs, Form 4 Design Guide |

Parçalar arası boşluk değerleri için `printed-tolerances-and-clearances` kartına bak.

## Kontrol listesi

- [ ] Hangi yazıcı ya da hizmet bürosu kullanılacak belli mi; değerler o kaynaktan mı seçildi
- [ ] Destekli ve desteksiz duvarlar ilgili alt sınırın üstünde mi
- [ ] Desteksiz çıkıntılar ve yatay köprüler sınır içinde mi
- [ ] Delikler en küçük çapın üstünde mi; altındakiler sonradan delinecek mi
- [ ] Kabartma ve oyma detaylar en küçük ölçünün üstünde mi
- [ ] İçi boşaltılmış parçada duvar kalınlığı ve her boşlukta tahliye deliği var mı

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Baskı yönünü bir referans düzlem (tabla) ve dik eksenle tanımla.
2. Duvar kalınlığı: ince bölgelerden kesit al, kesitte karşılıklı iki kenar arası en kısa mesafeyi ölç; duvarın bir
   ucu serbestse desteksiz satırını kullan.
3. Çıkıntı: serbest ucun dayanak yüzüne uzaklığını iki yüz arası mesafe ile, yatayla açısını yüz normali ile tabla
   normali arasındaki açıdan ölç.
4. Köprü: iki dayanak arası açıklığı ve köprü kesitinin genişlik ve kalınlığını ölç.
5. Delik: silindirik yüzün yarıçapını oku, çapı iki katı olarak yaz.
6. Boşaltma: modelin iç boşluk sayısını katı ya da kabuk sorgusuyla bul, her boşluğun tahliye deliğine bağlı olduğunu
   kesitle doğrula, kabuk kalınlığını kesitte ölç.
7. Ölçümü tablodaki satırla karşılaştır, satır kaynağını rapora yaz.

## Kaynaklar

- Hubs, How to design parts for SLA 3D printing: https://www.hubs.com/knowledge-base/how-design-parts-sla-3d-printing/
- Formlabs, Form 4 Design Guide: https://formlabs.com/global/white-papers/form-4-design-guide/

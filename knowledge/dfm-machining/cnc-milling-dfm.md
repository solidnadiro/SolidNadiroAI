---
id: cnc-milling-dfm
title: CNC milling DFM · CNC frezeleme için tasarım
domain: dfm-machining
summary: Design rules for milled parts, covering pocket depth, internal corner radii, thin walls, tolerances, undercuts and engraving.
when_to_use: A part will be CNC milled.
keywords: [CNC, milling, frezeleme, talaşlı imalat]
status: draft
confidence: medium
sources: [https://www.hubs.com/knowledge-base/how-design-parts-cnc-machining/, https://xometry.com/resources/machining/10-tips-improve-cad-cnc-design, https://www.protolabs.com/services/cnc-machining/cnc-milling/design-guidelines/, https://www.3ds.com/make/solutions/blog/cnc-milling-finishing-and-design-guidelines]
updated: 2026-12-09
---

# CNC frezeleme için tasarım

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Bu kart tek bir konuyu kapsar: CNC frezeleme için tasarım.

## Özet

Frezede silindirik döner takım malzemeyi yukarıdan ve yanlardan kaldırır. Bu yüzden iç dikey köşeler en az takım
yarıçapı kadar yuvarlak çıkar, derin ve dar cepler uzun takım ister ve titreşir, ince duvarlar titreşip şekil
değiştirir. Tasarımın amacı standart takımla, az bağlamayla ve kısa sürede işlenebilen geometridir.

## Temel kurallar

- İç dikey köşelere radyüs ver; radyüsü takım yarıçapından biraz büyük seç, bütün iç köşelerde aynı radyüsü kullan.
- Keskin iç köşe gerekiyorsa radyüsü küçültmek yerine köşeye boşaltma (T-bone ya da dog-bone) ekle.
- Cep derinliğini cep genişliğine göre sınırla; daha derin cepleri basamaklı (değişken derinlikli) yap.
- İnce duvarlardan kaçın; metalde ve plastikte ayrı alt sınır vardır, plastik daha kalın duvar ister.
- Toleransı yalnız işlevin gerektirdiği yerde dar ver; geri kalanlar için genel tolerans (ISO 2768) yeter.
- Alt kesikleri (T kanal, kırlangıç) standart takım ölçülerine göre tasarla, arkasında takım için boşluk bırak.
- Bağlama sayısını azalt: unsurları mümkün olduğunca az sayıda yönden erişilebilir yerleştir.
- Yazıyı oyma olarak ver, en küçük çizgi genişliği ve derinliğin üstünde tut.

## Sayılar

Her satırda birim ve kaynak zorunlu.

| Değer | Birim | Kaynak |
|---|---|---|
| Cep derinliği önerilen 4 x cep genişliği | oran | Hubs, How to design parts for CNC machining |
| Cep derinliği 3 ile 5 x cep genişliğini aşmamalı | oran | Xometry, 10 tips to improve CAD for CNC |
| İç dikey köşe radyüsü önerilen en az 1/3 x cep derinliği | oran | Hubs, How to design parts for CNC machining |
| İç köşe radyüsü takım yarıçapının %130'u | % | Xometry, 10 tips to improve CAD for CNC |
| Cep tabanı kenar radyüsü önerilen 0.5, 1 ya da radyüssüz | mm | Hubs, How to design parts for CNC machining |
| İnce duvar metal: önerilen 0.8, yapılabilir 0.5; plastik: önerilen 1.5, yapılabilir 1.0 | mm | Hubs, How to design parts for CNC machining |
| En küçük duvar metal 0.794, plastik 1.5 | mm | Xometry, 10 tips to improve CAD for CNC |
| Özellikler 0.51'den kalın, nominal parça kalınlığı 1.02'nin üstünde (Protolabs hizmeti) | mm | Protolabs, CNC milling design guidelines |
| Genel tolerans tipik ±0.1, yapılabilir ±0.02 | mm | Hubs, How to design parts for CNC machining |
| Genel tolerans ±0.13 (Protolabs otomatik tesis) | mm | Protolabs, CNC milling design guidelines |
| Takım boyu sınırı: kesme derinliği en fazla 5 x takım çapı (çelik), 10 x (alüminyum), 15 x (plastik) | oran | Dassault Systemes 3DS Make, CNC milling design guidelines |
| İç alt kesiğin arkasında en az 4 x alt kesik derinliği boşluk; T kanal genişliği 3 ile 40 | oran, mm | Hubs, How to design parts for CNC machining |

Duvar ve cep değerleri iki kaynakta tutarlı ya da yakındır. Protolabs değerleri kendi otomatik hizmetinin sınırlarıdır
(sayfa ayrıca her iki yönden bir en büyük frezeleme derinliği verir); genel kural değil, o hizmet için geçerlidir.

## Kontrol listesi

- [ ] Bütün iç dikey köşelerde radyüs var mı; radyüsler cep derinliğine ve takım yarıçapına uygun ve mümkünse aynı mı
- [ ] Keskin köşe gereken yerlerde boşaltma (dog-bone) var mı
- [ ] Cep derinliği / genişlik oranı sınırda mı
- [ ] İnce duvarlar malzemeye göre alt sınırın üstünde mi
- [ ] Dar toleranslar yalnız işlevsel yüzlerde mi; diğerleri genel toleransa bırakıldı mı
- [ ] Alt kesikler standart takım ölçüsünde ve arkasında boşluk var mı
- [ ] Parça az sayıda bağlamayla işlenebilir mi
- [ ] Oyma yazı en küçük çizgi genişliği ve derinliğin üstünde mi

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. İç köşe radyüsü: cep içindeki dikey silindirik dolgu yüzlerini seç, yarıçaplarını topoloji sorgusundan oku;
   bütün iç köşe yarıçaplarını listele, en küçüğünü kaydet.
2. Cep derinliği ve genişliği: cep tabanı ile üst yüz arası mesafeyi ve cebin en dar karşılıklı yan yüzleri arası
   mesafeyi ölç; oranı hesapla, hesabı rapora yaz.
3. Köşe radyüsü / derinlik oranı: 1. ve 2. adımdaki ölçülerden hesapla.
4. İnce duvar: duvara dik kesit al, kesitte iki yan yüz arası en kısa mesafeyi ölç; programın et kalınlığı analizi
   varsa en küçük değeri kaydet.
5. Taban radyüsü: cep tabanı ile yan duvar arasındaki dolgu yüzünün yarıçapını oku.
6. Erişim: her unsurun hangi yönden işleneceğini, unsur eksenlerinin ya da yüz normallerinin yönlerini sorgulayarak
   grupla; grup sayısı bağlama sayısının alt sınırıdır.
7. Ölçümü tablodaki satırla karşılaştır, satır kaynağını rapora yaz.

## Kaynaklar

- Hubs, How to design parts for CNC machining: https://www.hubs.com/knowledge-base/how-design-parts-cnc-machining/
- Xometry, 10 tips to improve your CAD designs for CNC machining: https://xometry.com/resources/machining/10-tips-improve-cad-cnc-design
- Protolabs, CNC milling design guidelines: https://www.protolabs.com/services/cnc-machining/cnc-milling/design-guidelines/
- Dassault Systemes 3DS Make, CNC milling finishing and design guidelines: https://www.3ds.com/make/solutions/blog/cnc-milling-finishing-and-design-guidelines

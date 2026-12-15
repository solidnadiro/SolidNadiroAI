---
id: cnc-turning-dfm
title: CNC turning DFM · CNC tornalama için tasarım
domain: dfm-machining
summary: Design rules for turned parts, covering slenderness, minimum diameters and walls, grooves, thread relief, holes and tolerances.
when_to_use: A part will be turned on a lathe.
keywords: [CNC, turning, lathe, tornalama, torna]
status: draft
confidence: low
sources: [https://www.protolabs.com/services/cnc-machining/cnc-turning/design-guidelines/, https://www.3erp.com/blog/how-to-design-cnc-turned-parts/, https://en.wikipedia.org/wiki/Undercut_(turning), https://www.makerverse.com/resources/best-practices-designing-for-cnc-turning/, https://www.efunda.com/processes/machining/turn_design.cfm]
updated: 2026-12-09
---

# CNC tornalama için tasarım

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Bu kart tek bir konuyu kapsar: CNC tornalama için tasarım.

## Özet

Tornada parça döner, takım eksene göre hareket eder; dönel simetrik geometri (çap, kademe, kanal, diş, eksenel
delik) ucuz ve hassas işlenir. Uzun ve ince parçalar kesme kuvvetiyle eğilir ve titrer, punta ya da yatak desteği
ister. İç köşeler takım ucu yarıçapını alır, diş sonlarında takım için boşaltma kanalı gerekir.

## Temel kurallar

- Parçayı kısa ve kalın tut; uzun ince parçalar punta (tailstock) ya da yatak (steady rest) gerektirir.
- Küçük çaplı desteksiz bölgeleri azalt; kesme kuvvetiyle eğilme artar.
- Standart çubuk çaplarından başla; en büyük çapta tolerans varsa ham malzemeyi büyük seç.
- Dış dişin bittiği yerde, çap diş dibi çapından küçükse diş boşaltma kanalı (undercut) ver; iç dişte boşaltma
  diş üst çapından büyük olmalıdır.
- Omuz dibinde eşleşen parça oturacaksa boşaltma kanalı ver; aksi halde takım ucu radyüsü oturmayı engeller.
- Kanal yan yüzlerine ve eksene dik yüzlere hafif eğim ver.
- "Bütün kenarları kır" gibi genel notlar yerine kenar kırmayı yer yer tanımla.
- Derin ve dar kör deliklerden kaçın; mümkünse delme ile yetin, boydan boya delik tercih et.
- İç köşe radyüslerini mümkünse imalatçının takımına bırak.

## Sayılar

Her satırda birim ve kaynak zorunlu.

| Değer | Birim | Kaynak |
|---|---|---|
| Uzun tornalanmış parçalarda ideal boy / çap oranı yaklaşık 3:1 | oran | 3ERP, How to design CNC turned parts |
| Herhangi bir bölgede çap 0.76'dan küçük olmamalı | mm | Protolabs, CNC turning design guidelines |
| 0.51 (0.020 in) altındaki duvarlar genelde işlemeden sağ çıkmaz | mm | Protolabs, CNC turning design guidelines |
| Sivri konik uç açısı 30'dan büyük | ° | Protolabs, CNC turning design guidelines |
| Tolerans ±0.13 (Protolabs hizmeti) | mm | Protolabs, CNC turning design guidelines |
| Eksenel delik en küçük 1; radyal delik en küçük 2 (alüminyum ve pirinçte 1) | mm | Protolabs, CNC turning design guidelines |
| Dış kanal en küçük genişlik 1.2 (alüminyum ve pirinçte 0.5), en büyük derinlik 24.1 (genişliğe göre değişir) | mm | Protolabs, CNC turning design guidelines |
| Diş boşaltma kanalı en az 1.5 diş boyu uzun, çapı diş dibi çapından en az 0.38 küçük | diş, mm | Wikipedia, Undercut (turning) |
| Kanal yan yüzlerinde ve eksene dik yüzlerde en az 0.5 eğim | ° | Makerverse, Best practices designing for CNC turning |
| Keskin köşelere ticari kenar kırma 0.4 x 45° | mm | Makerverse, Best practices designing for CNC turning |
| En büyük çapta tolerans gerekiyorsa ham malzeme en az 0.4 büyük | mm | Makerverse, Best practices designing for CNC turning |
| Tornada delik işlemede (boring) 3:1'den büyük derinlik / çap oranından kaçın | oran | eFunda, Turning design guidelines |

Değerlerin çoğu tek kaynaktan gelir; Protolabs satırları o hizmetin sınırlarıdır. Wikipedia satırı bir pratik kuraldır,
metrik dişler için sayfa ISO 4755'e yönlendirir; boşaltma ölçüsü bu standarttan doğrulanmalıdır.

## Kontrol listesi

- [ ] Boy / çap oranı yüksek mi; yüksekse punta ya da yatak desteği planlandı mı
- [ ] En küçük çap ve en ince duvar sınırların üstünde mi
- [ ] Dış ve iç diş sonlarında boşaltma kanalı var mı, ölçüsü yeterli mi
- [ ] Omuz diplerinde eşleşen parça için boşaltma var mı
- [ ] Kanallar en küçük genişliğin üstünde ve derinlik sınırında mı
- [ ] Kanal yan yüzlerinde eğim var mı
- [ ] Eksenel ve radyal delikler en küçük çapın üstünde mi; kör delikler derinlik oranında mı
- [ ] Ham çubuk çapı seçildi mi; toleranslı en büyük çap için pay bırakıldı mı
- [ ] Kenar kırma notları yer yer tanımlandı mı

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Dönme eksenini bul: en büyük silindirik yüzün eksenini oku; diğer silindirik yüzlerin bu eksenle eş eksenli
   olduğunu eksen doğrultusu ve konumu karşılaştırarak doğrula.
2. Boy / çap oranı: eksen yönündeki toplam boyu (sınır kutusundan ya da iki uç yüz arası mesafeden) en büyük çapa
   böl, hesabı rapora yaz. Desteksiz ince bölgeler için o bölgenin boyunu ve çapını ayrıca ölç.
3. Çap: her silindirik yüzün yarıçapını oku, çapı iki katı olarak listele; en küçüğünü kaydet.
4. Duvar: eksenden geçen bir düzlemle kesit al, kesitte iç ve dış çap çizgileri arası en kısa mesafeyi ölç.
5. Kanal ve diş boşaltma: kanalın iki yan yüzü arası mesafeyi (genişlik), kanal dibi silindir yarıçapını ve diş
   dibi çapını oku; farkı hesapla.
6. Eğim: kanal yan yüzünün normali ile dönme ekseni arasındaki açıyı ölç.
7. Delik: eksenel ve radyal deliklerin silindir yarıçaplarını ve derinliklerini (giriş yüzü ile dip arası) ölç.
8. Ölçümü tablodaki satırla karşılaştır, satır kaynağını rapora yaz.

## Kaynaklar

- Protolabs, CNC turning design guidelines: https://www.protolabs.com/services/cnc-machining/cnc-turning/design-guidelines/
- 3ERP, How to design CNC turned parts: https://www.3erp.com/blog/how-to-design-cnc-turned-parts/
- Wikipedia, Undercut (turning): https://en.wikipedia.org/wiki/Undercut_(turning)
- Makerverse, Best practices designing for CNC turning: https://www.makerverse.com/resources/best-practices-designing-for-cnc-turning/
- eFunda, Turning design guidelines: https://www.efunda.com/processes/machining/turn_design.cfm

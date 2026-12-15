---
id: sls-mjf-dfm
title: SLS and MJF DFM · SLS ve MJF baskı için tasarım
domain: dfm-additive
summary: Design rules for powder bed polymer printing, covering walls, holes, powder escape, details, hinges and accuracy.
when_to_use: A part will be printed by SLS or MJF.
keywords: [SLS, MJF, powder bed, toz yatak]
status: draft
confidence: medium
sources: [https://www.hubs.com/knowledge-base/how-design-parts-sls-3d-printing/, https://www.hp.com/us-en/printers/3d-printers/learning-center/how-to-design-3d-print-model.html, https://www.hubs.com/knowledge-base/dimensional-accuracy-3d-printed-parts/]
updated: 2026-12-09
---

# SLS ve MJF baskı için tasarım

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Bu kart tek bir konuyu kapsar: SLS ve MJF baskı için tasarım.

## Özet

SLS (lazer sinterleme) ve MJF (HP Multi Jet Fusion) polimer tozu katman katman eritir. Çevredeki toz parçayı
taşıdığı için destek yapısı gerekmez; buna karşılık kapalı boşluklarda toz kalır, kalın ve uzun düz parçalar
çarpılabilir, keskin kenarlar hafif yuvarlak çıkar. Sınırları tozun temizlenebilmesi ve ısıl çarpılma belirler.

## Temel kurallar

- Duvar kalınlığını malzemeye göre seç; dolgulu (ör. karbon dolgulu) tozlar daha kalın duvar ister.
- İçi boş parçalarda tozun çıkması için kaçış delikleri aç; kör delikleri mümkünse boydan boya yap ya da kaçış kanalı ekle.
- Küçük delikleri ve pimleri en küçük ölçünün üstünde tut.
- Kabartma, oyma ve yazıyı en küçük yükseklik ve derinliğin üstünde tasarla.
- Gerilme toplanan köşelere büyük radyüs ver; keskin kenarlar zaten küçük bir radyüsle çıkar.
- Uzun ve ince düz parçalarda en/boy oranını sınırla, çarpılmaya karşı kaburga ya da kıvrım ekle.
- Film menteşe basılabilir; kalınlık ve uzunluğu tablodaki aralıkta tut.

## Sayılar

Her satırda birim ve kaynak zorunlu.

| Değer | Birim | Kaynak |
|---|---|---|
| SLS en küçük duvar 0.8 (PA12) ile 2.0 (karbon dolgulu poliamid) | mm | Hubs, How to design parts for SLS |
| MJF kısa duvar en az 0.3 (XY düzleminde), 0.5 (Z yönünde) | mm | HP, How to design a 3D print model |
| MJF içi boş parçada duvar en az 2 | mm | HP, How to design a 3D print model |
| SLS delik çapı 1.5'ten büyük | mm | Hubs, How to design parts for SLS |
| SLS toz kaçış deliği çapı en az 3.5 | mm | Hubs, How to design parts for SLS |
| SLS pim ve çıkıntı gibi en küçük özellik 0.8 | mm | Hubs, How to design parts for SLS |
| SLS kabartma yüksekliği ve oyma derinliği en az 1, yazı yüksekliği en az 2 | mm | Hubs, How to design parts for SLS |
| SLS film menteşe kalınlığı 0.3 ile 0.8, uzunluğu en az 5 | mm | Hubs, How to design parts for SLS |
| SLS kenar ve köşelerde oluşan radyüs ±0.4; gerilme bölgelerinde 2'den büyük radyüs ver | mm | Hubs, How to design parts for SLS |
| MJF çarpılma riski: en/boy oranı 10:1'den büyük parçalar | oran | HP, How to design a 3D print model |
| SLS ve MJF tipik ölçü toleransı ±%0.3, alt sınır ±0.3 | %, mm | Hubs, What is the dimensional accuracy of 3D printed parts; Hubs, How to design parts for SLS |

HP sayfası bu değerlerin şartname değil, başlangıç için tahmini tasarım parametresi olduğunu belirtir. Parçalar
arası boşluk değerleri için `printed-tolerances-and-clearances` kartına bak.

## Kontrol listesi

- [ ] Süreç (SLS ya da MJF) ve malzeme belli mi; duvar kalınlığı o malzemenin sınırının üstünde mi
- [ ] Her kapalı boşlukta toz kaçış deliği var mı, çapı yeterli mi
- [ ] Kör delikler toz temizliği için boydan boya ya da kaçış kanallı mı
- [ ] Delik, pim ve küçük özellikler en küçük ölçünün üstünde mi
- [ ] Yazı, kabartma ve oyma ölçüleri yeterli mi
- [ ] Gerilme bölgelerinde radyüs var mı
- [ ] Uzun ince düz parçalar için çarpılma önlemi alındı mı
- [ ] Tablodaki tipik toleransa sığmayan ölçüler için son işlem planlandı mı

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Duvar kalınlığı: ince bölgelerden kesit al, kesitte karşılıklı iki kenar arası en kısa mesafeyi ölç; MJF'de
   duvarın XY düzleminde mi Z yönünde mi durduğunu baskı yönüne göre not et.
2. Kapalı boşluk: katının iç kabuk (boşluk) sayısını sorgula; her boşluğun bir delikle dışarı bağlandığını kesitle
   doğrula, kaçış deliğinin silindir yarıçapını oku.
3. Delik ve pim: silindirik yüz yarıçapını topoloji sorgusundan oku, çapı iki katı olarak yaz.
4. Detay: kabartma ya da oyma yüzü ile taban yüzü arası mesafeyi, yazıda harf yüksekliğini ölç.
5. Radyüs: gerilme bölgesindeki dolgu yüzünün yarıçapını oku.
6. En/boy oranı: sınır kutusunun en uzun kenarını en kısa kenarına böl, hesabı rapora yaz.
7. Ölçümü tablodaki satırla karşılaştır, satır kaynağını rapora yaz.

## Kaynaklar

- Hubs, How to design parts for SLS 3D printing: https://www.hubs.com/knowledge-base/how-design-parts-sls-3d-printing/
- HP, How to design a 3D print model (MJF): https://www.hp.com/us-en/printers/3d-printers/learning-center/how-to-design-3d-print-model.html
- Hubs, What is the dimensional accuracy of 3D printed parts: https://www.hubs.com/knowledge-base/dimensional-accuracy-3d-printed-parts/

---
id: fdm-dfm
title: FDM DFM · FDM baskı için tasarım
domain: dfm-additive
summary: Design rules for fused filament printing, covering walls, overhangs, bridges, holes, pins and small details.
when_to_use: A part will be printed on an FDM printer.
keywords: [FDM, FFF, 3D printing, 3B baskı, filament]
status: draft
confidence: medium
sources: [https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/, https://www.xometry.com/blog/fdm-mini-guide, https://ms-kb.msd.unimelb.edu.au/the-fablab/3d-printing/fdm/modelling-for-fdm]
updated: 2026-12-09
---

# FDM baskı için tasarım

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Bu kart tek bir konuyu kapsar: FDM baskı için tasarım.

## Özet

FDM, eriyik filamenti nozuldan katman katman yığar. Parça katmanlar arasında zayıftır, çıkıntılar ve köprüler
destek ister, ince detaylar nozul çapıyla sınırlıdır. Tasarımın amacı desteği azaltmak, et kalınlıklarını nozul
çapının katlarına oturtmak ve yükü katman düzlemine paralel taşıtmaktır.

## Temel kurallar

- Et kalınlığını nozul çapının katı olarak seç; nozul katından kalan kalınlık dolguya (infill) döner.
- Çıkıntıları sınır açının altında tut ya da parçayı döndürerek destek gereğini kaldır.
- Uzun köprüleri böl ya da bir yüzeyle destekle; sarkma köprü uzadıkça artar.
- Baskı tablasına değen kenarlara pah ya da radyüs ver.
- Küçük çaplı pimleri baskıdan çıkarma; hazır pim için baskı deliği aç ya da pim tabanına radyüs ver.
- Hassas dikey delikleri küçük bas, sonra matkapla son ölçüye getir. Yatay delikler için baskı yönünü dik açıyla çevirmek
  desteği kaldırır.
- Köşeler nozul yarıçapı kadar yuvarlak çıkar; tam keskin köşe bekleme.
- Yükü katman düzlemi içinde taşıyacak baskı yönünü seç (katmanlar arası bağ zayıf yöndür).

## Sayılar

Her satırda birim ve kaynak zorunlu.

| Değer | Birim | Kaynak |
|---|---|---|
| Destekleyen et kalınlığı en az 1.2 ile 1.5 | mm | Xometry FDM mini guide |
| Genel geometri için en az kalınlık 2 (serbest ya da düz parçalarda 1.2'ye inebilir) | mm | Univ. of Melbourne Fab Lab, Modelling for FDM |
| En küçük detay ölçüsü 1.2 (0.4 mm nozul ile) | mm | Univ. of Melbourne Fab Lab, Modelling for FDM |
| Desteksiz çıkıntı açısı en fazla 45 | ° | Hubs, How to design parts for FDM |
| 45 ile 60 arası genelde destek gerekmez, 60 üstü destek gerekir | ° | Univ. of Melbourne Fab Lab, Modelling for FDM |
| Sarkma ya da destek izi olmayan köprü uzunluğu 5'ten kısa | mm | Hubs, How to design parts for FDM |
| Desteksiz köprü 20'ye kadar (Makerbot), 2'nin altında sarkma algılanmaz | mm | Univ. of Melbourne Fab Lab, Modelling for FDM |
| En küçük delik çapı 1'den büyük | mm | Xometry FDM mini guide |
| Pim çapı 5'in altında zayıf ya da başarısız baskı riski | mm | Hubs, How to design parts for FDM |
| En küçük kaburga kalınlığı 1.5 | mm | Xometry FDM mini guide |
| Yazı yüksekliği en az 1, kabartma yazı en az 1 çıkıntılı | mm | Xometry FDM mini guide |

Kalınlık değerlerindeki fark kaynakların farklı amacından gelir: Xometry endüstriyel FDM hizmetinde destekleyen
duvar için alt sınır verir, Melbourne Fab Lab kendi masaüstü yazıcıları için genel güvenli değer verir.
Çıkıntı açısı iki kaynakta tutarlıdır.

## Kontrol listesi

- [ ] Et ve kaburga kalınlıkları tablodaki alt sınırların üstünde ve nozul çapının katı mı
- [ ] Sınır açıyı aşan çıkıntılar için destek ya da baskı yönü kararı verildi mi
- [ ] Köprü uzunlukları sınırda mı, uzun köprüler bölündü mü
- [ ] En küçük delik ve pim çapları sınırın üstünde mi; hassas delikler matkapla bitirilecek mi
- [ ] Tablaya değen kenarlarda pah ya da radyüs var mı
- [ ] Yazı ve kabartma detaylar en küçük ölçünün üstünde mi
- [ ] Baskı yönü yükü katman düzleminde taşıyor mu

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Baskı yönünü tanımla: tabla düzlemini ve yukarı yönü (Z) modelde bir referans düzlem ve eksenle sabitle.
2. Et kalınlığı: parçayı en ince görünen bölgelerden kesitle, kesitte karşılıklı iki kenar arası en kısa mesafeyi
   ölç. Programın et kalınlığı analizi varsa en küçük değeri ve yerini kaydet.
3. Çıkıntı açısı: aşağı bakan her yüzün normali ile Z ekseni arasındaki açıyı ölç; programda eğim (draft) analizi
   varsa çekme yönü olarak Z ver ve sınırı aşan yüzleri renkle bul.
4. Köprü: iki dayanak yüzü arasındaki yatay açıklığı iki yüz arası mesafe ile ölç.
5. Delik ve pim: silindirik yüzün yarıçapını topoloji sorgusundan oku, çapı yarıçapın iki katı olarak yaz.
6. Yazı ve kabartma: kabartma yüzü ile taban yüzü arası mesafeyi ve harf çizgisinin en dar genişliğini ölç.
7. Her ölçümü tablodaki satırla karşılaştır, satır kaynağını rapora yaz.

## Kaynaklar

- Hubs, How to design parts for FDM 3D printing: https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/
- Xometry, Fused Deposition Modeling (FDM) Mini-Guide: https://www.xometry.com/blog/fdm-mini-guide
- University of Melbourne Fab Lab, Modelling for FDM: https://ms-kb.msd.unimelb.edu.au/the-fablab/3d-printing/fdm/modelling-for-fdm

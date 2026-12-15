---
id: couplings
title: Couplings · Kaplinler
domain: machine-elements
summary: Scope of rigid and flexible shaft couplings, their misalignment capacity and mounting gap.
when_to_use: Connecting two shafts or a motor to a shaft, or modelling the space for a coupling.
keywords: [coupling, shaft coupling, jaw coupling, spider, misalignment, kaplin, esnek kaplin, kavrama, eksen kaçıklığı]
status: draft
confidence: low
sources: [https://www.lovejoy-inc.com/?p=1403, https://bepltd.com/cdn/shop/files/LOVEJOY-COUPLING.pdf, https://download.sew-eurodrive.com/download/html/31981496/en-EN/592894785153628807435.html]
updated: 2026-12-09
---

# Kaplinler

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: İki mili bağlayan kaplini kaçıklık kapasitesine göre seçmek ve montajda kaplin aralığını doğru modellemek.

## Özet

Rijit kaplin iki mili tek mil gibi bağlar ve kaçıklığa izin vermez; milleri çok iyi hizalamak gerekir. Esnek
kaplin üç tür kaçıklığı belirli sınırlar içinde karşılar:

- Açısal kaçıklık: iki mil ekseni arasındaki açı.
- Paralel (radyal) kaçıklık: eksenler paralel ama kaymış.
- Eksenel kayma: millerin uç uca mesafesinin değişmesi.

Pençeli (jaw) kaplinde iki göbek arasına elastomer bir yıldız (spider) girer; kaçıklık kapasitesi yıldız
malzemesine göre değişir. Kaplin göbekleri arasındaki montaj aralığı (ROTEX için E ölçüsü) yıldızın eksenel
esnekliği için korunmalıdır.

## Temel kurallar

- Kaçıklık sınırları ayrı ayrı verilir; açısal ve paralel kaçıklığın ikisi birden en büyük değerinde
  çalıştırılmamalıdır (Lovejoy el kitabı). Hizalamayı sınırların altında tut.
- Kaçıklık rulmanlara tepki yükü bindirir: açısal, paralel ve eksenel kaçıklık birlikte en büyük yükü verir.
- Yıldız malzemesini kaçıklık ve sıcaklığa göre seç: daha sert yıldız daha az açısal kaçıklık kaldırır
  (Sayılar tablosu).
- Göbekler arasındaki montaj aralığını üreticinin tablosundan al ve modelde ölçü olarak tut; motor ya da redüktör
  bu aralığı sağlayacak şekilde eksenel konumlanır.
- Göbekleri vidayla sabitlerken üreticinin sıkma momentini kullan.
- Kaplin boyutu, mil çapı ve iletilecek momente göre üretici kataloğundan seçilir; bu kartta moment tablosu yok.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: LJ = Lovejoy kaplin el kitabı, BE = distribütör
Lovejoy pençeli kaplin föyü, SEW = SEW-Eurodrive ROTEX montaj sayfası (tam URL'ler Kaynaklar bölümünde).
"(tek kaynak)" işaretli satırlar ikinci kaynakla doğrulanmadı.

| Değer | Birim | Kaynak |
|---|---|---|
| Pençeli kaplin, açısal kaçıklık en çok (NBR ya da üretan yıldız): 1 | derece | LJ, BE |
| Pençeli kaplin, açısal kaçıklık en çok (Hytrel yıldız): 0.5 | derece | LJ (tek kaynak) |
| Pençeli kaplin, paralel kaçıklık, yıldız malzemesine göre: 0.010..0.015 | in | LJ |
| Pençeli kaplin, paralel kaçıklık en çok: 0.38 | mm | BE |
| Pençeli kaplin, eksenel kayma: yıldız eksenel kalınlığının yaklaşık 10 | % | LJ (tek kaynak) |
| ROTEX boyut 14: göbek aralığı E = 13, sabitleme vidası M4, sıkma momenti 1.5 | mm, Nm | SEW (tek kaynak) |
| ROTEX boyut 19: göbek aralığı E = 16, sabitleme vidası M5, sıkma momenti 2 | mm, Nm | SEW (tek kaynak) |
| ROTEX boyut 24: göbek aralığı E = 18, sabitleme vidası M5, sıkma momenti 2 | mm, Nm | SEW (tek kaynak) |
| ROTEX boyut 28: göbek aralığı E = 20, sabitleme vidası M8, sıkma momenti 10 | mm, Nm | SEW (tek kaynak) |
| ROTEX göbeğini mile takmak için ısıtma sıcaklığı yaklaşık: 80 | °C | SEW (tek kaynak) |

Not: LJ inç olarak aralık verir; üst sınırı BE'nin mm değeriyle tutar. ROTEX boyutları için açısal, radyal ve
eksenel kaçıklık sınırları okunabilir bir kaynakta bulunamadı ve karta konmadı.

## Kontrol listesi

- [ ] Kaplin türü (rijit, pençeli, körüklü, diskli) kaçıklık ve burulma rijitliği ihtiyacına göre seçildi mi?
- [ ] İki milin çapı ve kaplin göbeklerinin delik aralığı tutuyor mu?
- [ ] Beklenen açısal ve paralel kaçıklık sınırların altında mı; ikisi birden sınırda değil mi?
- [ ] Göbekler arası montaj aralığı modelde ölçü olarak var mı?
- [ ] Yıldız malzemesi sıcaklık ve kaçıklığa uygun mu?
- [ ] Kaplin çevresinde koruyucu kapak ve montaj için anahtar erişimi var mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. İki milin silindir yüzlerinden eksenleri sorgula; eksenler arasındaki açıyı ölç: açısal kaçıklık.
2. Eksenler paralelse aralarındaki mesafeyi ölç: paralel kaçıklık. Nominal modelde ikisinin de sıfır olması
   beklenir; toleranslı durumu raporda ayrıca hesapla.
3. İki göbeğin karşılıklı alın yüzleri arasındaki mesafeyi ölç: göbek aralığı; üretici tablosundaki E ile
   karşılaştır.
4. Göbek deliğinin silindir yarıçapını sorgula, ikiyle çarp; mil çapıyla karşılaştır.
5. Kaplinin dönme hacmini (en büyük dış çap) ölç ve çevresindeki parçalarla arasındaki en küçük mesafeyi yaz.

## Kaynaklar

- LJ: Lovejoy, "The Lovejoy Coupling Handbook": https://www.lovejoy-inc.com/?p=1403
- BE: distribütör föyü, Lovejoy pençeli kaplinler: https://bepltd.com/cdn/shop/files/LOVEJOY-COUPLING.pdf
- SEW: SEW-Eurodrive, ROTEX kaplin montajı:
  https://download.sew-eurodrive.com/download/html/31981496/en-EN/592894785153628807435.html
- Kesin değerler için kaplin üreticisinin güncel kataloğu esas alınır.

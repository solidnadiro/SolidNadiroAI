---
id: seals-and-gaskets
title: Seals and gaskets · Contalar ve keçeler
domain: machine-elements
summary: Scope of O-rings, gaskets and seal groove design, covering squeeze, stretch, gland fill and sealing surface finish.
when_to_use: Sealing a joint against water, dust or fluid, or sizing an O-ring groove.
keywords: [seal, gasket, O-ring, gland, groove, squeeze, conta, keçe, oring, o-ring kanalı, sızdırmazlık]
status: draft
confidence: medium
sources: [https://www.marcorubber.com/assets/site/userAssets/file/O-Ring_Gland_General_Design_Considerations02.pdf, https://jlcmc.com/blog/o-ring-groove-design-guide, https://www.applerubber.com/src/pdf/table-a-static.pdf, https://www.globaloring.com/it/o-ring-groove-design/]
updated: 2026-12-09
---

# Contalar ve keçeler

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: O-ring kanalını sıkıştırma, gerdirme ve kanal doluluk oranına göre boyutlandırmak.

## Özet

O-ring, kanalda kesitinin bir kısmı ezilerek sızdırmazlık sağlar. Tasarımı üç oran belirler:

- Sıkıştırma (squeeze): (kesit çapı eksi kanal derinliği) bölü kesit çapı.
- Gerdirme (stretch): (kanal dip çapı eksi O-ring iç çapı) bölü O-ring iç çapı.
- Kanal doluluğu (gland fill): O-ring hacmi bölü kanal hacmi.

Radyal contada sıkıştırmayı parça ölçüleri, yüz (eksenel) contada vidalar ve flanş teması sağlar. Statik
conta dinamik contadan daha çok sıkıştırma kaldırır. Kanalda şişme, ısıl genleşme ve ezilince genişleme için
boş hacim bırakılır. Düz contalar (gasket) için bu kartta sayı yok.

## Temel kurallar

- Önce conta türünü belirle: statik radyal, statik yüz, ileri geri hareketli ya da dönen. Sıkıştırma aralığı
  türe göre değişir (Sayılar tablosu).
- Toleransların en kötü durumunda da sıkıştırma aralık içinde kalmalı: en küçük O-ring kesiti ile en derin
  kanal en az sıkıştırmayı, en büyük kesit ile en sığ kanal en çok sıkıştırmayı verir.
- Kanal hacmini en kötü durumda O-ring hacminden yeterince büyük tut; kanalı tam doldurma.
- Gerdirmeyi küçük tut: gerdirme kesiti inceltir ve sıkıştırmayı azaltır.
- Kanal ve karşı yüzeyde keskin köşe bırakma; montaj yolundaki kenarlara pah ver.
- Sızdırılacak ortam gaz ise yüzey daha pürüzsüz olmalı (Sayılar tablosu).
- Basınç ve boşluk büyükse O-ring boşluğa kaçar (extrusion): boşluğu küçült, sertliği artır ya da destek halkası
  kullan.
- Son ölçüler için O-ring üreticisinin kanal tablosu ya da ISO 3601-2 esas alınır.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: MR = Marco Rubber genel tasarım notu, JL = JLCMC
O-ring kanal rehberi, AR = Apple Rubber statik ve dinamik kanal tablosu, GO = Global O-Ring kanal tasarım
sayfası (tam URL'ler Kaynaklar bölümünde). "(tek kaynak)" işaretli satırlar ikinci kaynakla doğrulanmadı.

| Değer | Birim | Kaynak |
|---|---|---|
| Sıkıştırma, statik yüz conta: 20..30 | % | MR, JL |
| Sıkıştırma, statik yüz conta, kesit 0.139 in: 20..30 | % | AR |
| Sıkıştırma, statik radyal: 18..25 | % | MR |
| Sıkıştırma, statik radyal: 15..25 | % | JL |
| Sıkıştırma, statik radyal, kesit 0.139 in: 14..23 | % | AR |
| Sıkıştırma, ileri geri hareketli: 10..20 | % | MR |
| Sıkıştırma, ileri geri hareketli: 8..18 | % | JL |
| Sıkıştırma, dönen: 0..10 | % | MR, JL |
| Gerdirme, genel kural: 0..5 | % | MR; GO piston ve dış basınçlı yüz contada en çok 5 |
| Kanal doluluğu, nominal başlangıç: 75 | % | MR; JL 70..75 |
| Kanal doluluğu, genel aralık: 60..85 | % | JL, GO |
| En kötü durumda O-ring hacmi en küçük kanal hacminin en çok: 90 | % | AR (tek kaynak) |
| Kesitin kanal içinde kalan payı en az: 75 | % | AR (tek kaynak) |
| Yüzey pürüzlülüğü, statik, sıvı: 32 Ra; gaz: 16 Ra | µin | MR (tek kaynak) |
| Örnek: kesit 3.00, kanal derinliği 2.25, kanal genişliği 4.20 (nominal sıkıştırma 25 %, doluluk yaklaşık 75 %) | mm | JL (tek kaynak) |

Not: Kaynakların aralıkları birbirini tam tutmuyor; satırlar ayrı yazıldı. GO sayfasının kesit bazlı yüz conta
aralıkları diğer kaynaklardan belirgin düşük okundu ve doğrulanamadığı için karta konmadı.

## Kontrol listesi

- [ ] Conta türü (statik radyal, statik yüz, hareketli) belirlendi mi?
- [ ] O-ring kesiti ve iç çapı üretici ölçü listesinden seçildi mi?
- [ ] En az ve en çok sıkıştırma toleranslarla hesaplanıp aralık içinde mi?
- [ ] Gerdirme hesaplandı ve sınır içinde mi?
- [ ] Kanal doluluğu en kötü durumda sınırın altında mı?
- [ ] Kanal ve karşı yüzey pürüzlülüğü resimde yazılı mı?
- [ ] Montaj yolundaki kenarlarda pah var mı; O-ring keskin kenardan geçmiyor mu?
- [ ] Yüz contada vidalar flanşı conta boyunca düzgün sıkıştırıyor mu?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Kanal dibi ile kanal ağzı düzlemi (yüz contada flanş karşı yüzü, radyal contada karşı silindir) arasındaki
   mesafeyi ölç: bu kanal derinliğidir.
2. Kanal yan yüzleri arasındaki mesafeyi ölç: kanal genişliği.
3. Radyal contada kanal dip silindirinin yarıçapını sorgula, ikiyle çarp: kanal dip çapı.
4. Sıkıştırmayı (kesit eksi derinlik) bölü kesit ile, gerdirmeyi (dip çapı eksi iç çap) bölü iç çap ile
   hesapla; hesabı göster ve Sayılar tablosuyla karşılaştır.
5. Kanal kesitinin alanını kesit görünüşünde ölç ya da derinlik çarpı genişlikten hesapla; O-ring kesit alanına
   bölerek doluluğu bul.
6. O-ring modelliyse montajda O-ring ile kanal arasındaki girişim hacmini sorgula; nominal modelde girişim
   beklenir, bunu raporda belirt.

## Kaynaklar

- MR: Marco Rubber, "O-Ring Gland General Design Considerations":
  https://www.marcorubber.com/assets/site/userAssets/file/O-Ring_Gland_General_Design_Considerations02.pdf
- JL: JLCMC, "O-Ring Groove Design Guide: Squeeze, Stretch and Gland Fill":
  https://jlcmc.com/blog/o-ring-groove-design-guide
- AR: Apple Rubber, "Seal Types and Gland Design" (Table A): https://www.applerubber.com/src/pdf/table-a-static.pdf
- GO: Global O-Ring and Seal, "O-ring groove design": https://www.globaloring.com/it/o-ring-groove-design/
- Resmi metrik kanal ölçüleri için ISO 3601-2 esas alınır.

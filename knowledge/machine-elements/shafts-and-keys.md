---
id: shafts-and-keys
title: Shafts and keys · Miller ve kamalar
domain: machine-elements
summary: Scope of shaft design, parallel keys and keyways, retaining ring grooves and hub connections.
when_to_use: Designing a shaft, sizing a keyway or a retaining ring groove, or connecting a hub to a shaft.
keywords: [shaft, key, parallel key, keyway, spline, circlip, retaining ring, mil, kama, kama kanalı, kamalı mil, segman]
status: draft
confidence: medium
sources: [https://fasten.it/en/norms/norm/din_6885-1, https://www.mikipulley.co.jp/en/resources/parallel-key-and-keyway-dimensions-and-tolerances, https://www.ganternorm.com/en/products/quick-finder/DIN-6885-Parallel-Keys-Steel?q=position, https://fasten.it/en/norms/norm/din_471]
updated: 2026-12-09
---

# Miller ve kamalar

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Mil ile göbek arasındaki paralel kama bağlantısını ve mil üzerindeki segman kanalını standart ölçülerle
modellemek.

## Özet

Paralel kama (DIN 6885 ve ISO, JIS karşılıkları) mil çapına göre seçilir: her mil çapı aralığına bir kama
genişliği b ve yüksekliği h karşılık gelir. Mildeki kanal derinliği t1, göbekteki kanal derinliği t2 olarak
tanımlanır; ikisinin toplamı kama yüksekliğinden biraz büyüktür, böylece kamanın üstünde boşluk kalır.

Kanal genişliğinin toleransı bağlantının türünü belirler: normal tip (mil ve göbek farklı sınıf) ya da sıkı
tip (ikisi de aynı sıkı sınıf). Mil üzerindeki eksenel tutma için segman (DIN 471) kanalı kullanılır; kanal çapı,
genişliği ve kanaldan mil ucuna olan en küçük mesafe standarttan okunur.

## Temel kurallar

- Kamayı mil çapından seç: mil çapının düştüğü aralığın satırını oku, kama ölçüsünü kendin uydurma.
- Kanal derinliğini mil yüzeyinden (t1) ve göbek deliğinden (t2) ölç; resimde genellikle mil için
  "d eksi t1", göbek için "d artı t2" ölçüsü verilir.
- Normal tip bağlantıda mil kanalı ve göbek kanalı farklı tolerans sınıfındadır; sıkı tipte ikisi aynıdır
  (Sayılar tablosu).
- Kama kanalı mil kesitini zayıflatır ve gerilme yığılması yaratır: kanal ucunu omuzdan ya da segman kanalından
  uzak tut, kanal dibinde keskin köşe bırakma.
- Parmak freze ile açılan kanalın ucu yarım dairedir; disk freze ile açılan kanalın ucu freze yarıçapında
  kavislidir. Modeli imalat yöntemine göre çiz.
- Segman kanalını mil ucuna kanal mesafesi n değerinden yakın koyma; kanal kenarı kırılır.
- Göbek geçmesi için `knowledge/tolerancing/iso-286-fits.md`, rulman yatağı için
  `knowledge/machine-elements/bearings.md` kartına bak.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: FA-K = fasten.it DIN 6885-1 sayfası (iptal edilmiş
baskı), MIKI = Miki Pulley JIS B 1301 paralel kama tablosu, GN = Ganter DIN 6885 ürün sayfası, FA-S = fasten.it
DIN 471 sayfası (tam URL'ler Kaynaklar bölümünde). "(tek kaynak)" işaretli satırlar ikinci kaynakla
doğrulanmadı.

| Değer | Birim | Kaynak |
|---|---|---|
| Mil 10..12: kama b × h = 4 × 4, t1 = 2.5, t2 = 1.8 | mm | FA-K, MIKI; b × h ayrıca GN |
| Mil 12..17: kama b × h = 5 × 5, t1 = 3, t2 = 2.3 | mm | FA-K, MIKI; b × h ayrıca GN |
| Mil 17..22: kama b × h = 6 × 6, t1 = 3.5, t2 = 2.8 | mm | FA-K, MIKI; b × h ayrıca GN |
| Mil 22..30: kama b × h = 8 × 7, t1 = 4, t2 = 3.3 | mm | FA-K, MIKI; b × h ayrıca GN |
| Mil 30..38: kama b × h = 10 × 8, t1 = 5, t2 = 3.3 | mm | FA-K, MIKI; b × h ayrıca GN |
| Mil 38..44: kama b × h = 12 × 8, t1 = 5, t2 = 3.3 | mm | FA-K, MIKI; b × h ayrıca GN |
| Kanal genişliği, normal tip: mil N9, göbek Js9 | tolerans sınıfı | MIKI (tek kaynak) |
| Kanal genişliği, sıkı tip: mil ve göbek P9 | tolerans sınıfı | MIKI (tek kaynak) |
| b = 8 kanal, normal tip mil N9: 0 / -0.036; göbek Js9: ±0.018 | mm | MIKI (tek kaynak) |
| DIN 471 segman, mil Ø10: kanal çapı 9.6, kanal genişliği 1.1, uç mesafesi n min 0.6 | mm | FA-S (tek kaynak) |
| DIN 471 segman, mil Ø20: kanal çapı 19, kanal genişliği 1.3, uç mesafesi n min 1.5 | mm | FA-S (tek kaynak) |
| DIN 471 segman, mil Ø25: kanal çapı 23.9, kanal genişliği 1.3, uç mesafesi n min 1.7 | mm | FA-S (tek kaynak) |

Not: fasten.it, DIN 6885-1'in okunan baskısını iptal edilmiş olarak işaretliyor; güncel baskı DIN 6885-1:2021-11.
Okunan iki tablo (DIN ve JIS) bu satırlarda aynı değerleri veriyor. Kanal dibi kavis yarıçapları okunan
kaynakta birleşik hücrelerden geldiği için karta konmadı.

## Kontrol listesi

- [ ] Kama ölçüsü mil çapının düştüğü aralıktan seçildi mi?
- [ ] Mil kanal derinliği t1 ve göbek kanal derinliği t2 tablodan alındı mı?
- [ ] Kanal genişliği tolerans sınıfı (normal ya da sıkı tip) resimde yazılı mı?
- [ ] Kama boyu göbek boyundan kısa ve kanal ucu omuzdan uzak mı?
- [ ] Kanal dibinde keskin köşe yok mu?
- [ ] Segman kanalı çapı, genişliği ve mil ucuna mesafesi standarttan alındı mı?
- [ ] Göbek ile mil arasındaki geçme ayrıca seçildi mi?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Mil silindir yüzünün yarıçapını sorgula, ikiyle çarp, çapı yaz; Sayılar tablosunda hangi aralığa
   düştüğünü belirt.
2. Kama kanalının iki yan yüzü arasındaki mesafeyi ölç (b); kanal dibi düzlemi ile milin karşı tarafındaki
   silindir arasındaki en kısa mesafeyi ölç ve çaptan çıkararak t1'i hesapla, hesabı göster.
3. Göbekte kanal tavanı ile delik silindiri arasındaki en büyük mesafeyi ölç ve t2 ile karşılaştır.
4. Montajda kama üstü ile göbek kanal tavanı arasındaki boşluğu iki yüz arası mesafe olarak ölç; sıfırdan büyük
   olmalı.
5. Segman kanalının dip silindirinin yarıçapını oku (kanal çapı), kanal yan yüzleri arasını ölç (genişlik),
   kanal yan yüzü ile mil alnı arasını ölç (uç mesafesi).
6. Kanal ucu ile omuz arasındaki eksenel mesafeyi ölç ve raporda yaz.

## Kaynaklar

- FA-K: fasten.it, DIN 6885-1 paralel kamalar: https://fasten.it/en/norms/norm/din_6885-1
- MIKI: Miki Pulley, paralel kama ve kanal ölçüleri ve toleransları (JIS B 1301):
  https://www.mikipulley.co.jp/en/resources/parallel-key-and-keyway-dimensions-and-tolerances
- GN: Ganter, DIN 6885 çelik paralel kamalar:
  https://www.ganternorm.com/en/products/quick-finder/DIN-6885-Parallel-Keys-Steel?q=position
- FA-S: fasten.it, DIN 471 mil segmanları: https://fasten.it/en/norms/norm/din_471
- Resmi değerler için güncel DIN 6885-1, ISO/JIS karşılıkları ve DIN 471 esas alınır.

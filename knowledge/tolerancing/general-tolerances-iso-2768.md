---
id: general-tolerances-iso-2768
title: General tolerances ISO 2768 · Genel toleranslar ISO 2768
domain: tolerancing
summary: General tolerance classes for linear and angular dimensions that carry no individual tolerance, and the status of the withdrawn geometric part.
when_to_use: A drawing needs a general tolerance class or untoleranced dimensions must be interpreted.
keywords: [general tolerance, title block tolerance, ISO 2768-m, genel tolerans, antet toleransı]
status: draft
confidence: medium
sources: [https://www.wevolver.com/article/iso-2768-general-tolerances-tables-classes-current-status, https://www.fictiv.com/articles/iso-2768-an-international-standard]
updated: 2026-12-09
---

# Genel toleranslar ISO 2768

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Ayrı tolerans yazılmamış ölçülerin hangi sınırlar içinde kalacağını belirleyen genel tolerans sınıfları.

## Özet

ISO 2768-1, tek tek toleranslandırılmamış doğrusal ve açısal ölçüler için dört sınıf tanımlar: f (ince),
m (orta), c (kaba), v (çok kaba). Antette tek bir not (ör. "ISO 2768-m") bu sınıfı resmin toleranssız bütün
ölçülerine uygular. Sapma, nominal ölçünün hangi aralığa düştüğüne göre tablodan okunur. Pah ve dış radyüs
yükseklikleri ile açılar için ayrı tablolar vardır.

ISO 2768-2 (geometrik genel toleranslar, H/K/L sınıfları) geri çekilmiş ve yerini ISO 22081:2021 almıştır;
yeni resimlerde büyük harfli sınıf yazılmaması önerilir. ISO 2768-1:1989 hâlâ yayındadır.

## Temel kurallar

- Antette sınıfı açıkça yaz: "ISO 2768-m" yalnız Bölüm 1'i (doğrusal ve açısal) çağırır.
- Sınıf, atölyenin olağan hassasiyetine uygun seçilir; daha sıkı tolerans gereken ölçüye ayrı tolerans yazılır.
- Genel tolerans şunlara uygulanmaz: başka standarda atıfla toleranslanan ölçüler, parantez içindeki yardımcı
  ölçüler, çerçeve içindeki teorik tam ölçüler.
- Doğrusal sapma nominal ölçü aralığından, açısal sapma açının kısa kenar boyundan seçilir.
- Pah ve dış radyüs (kırık kenar) yükseklikleri doğrusal tablodan değil, kendi tablosundan okunur.
- ISO 2768-2 (H, K, L) eski resimlerde görülebilir; yeni resimde geometrik genel tolerans için ISO 22081
  kullanılır.

## Sayılar

Her satırda birim ve kaynak zorunlu. Sapmalar simetriktir (±). Kaynak kısaltmaları: W = Wevolver, F = Fictiv
(tam URL'ler Kaynaklar bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| Doğrusal, 0.5..3: f ±0.05, m ±0.1 | mm | W, F |
| Doğrusal, 3..6 üstü: f ±0.05, m ±0.1 | mm | W, F |
| Doğrusal, 6..30 üstü: f ±0.1, m ±0.2 | mm | W, F |
| Doğrusal, 30..120 üstü: f ±0.15, m ±0.3 | mm | W, F |
| Doğrusal, 120..400 üstü: f ±0.2, m ±0.5 | mm | W, F |
| Doğrusal, 400..1000 üstü: f ±0.3, m ±0.8 | mm | W, F |
| Pah ve dış radyüs, 0.5..3: f ve m ±0.2 | mm | W, F |
| Pah ve dış radyüs, 3..6 üstü: f ve m ±0.5 | mm | W, F |
| Pah ve dış radyüs, 6 üstü: f ve m ±1 | mm | W, F |
| Açısal, kısa kenar 10 mm'ye kadar: m ±1° | derece | W, F |
| Açısal, kısa kenar 10..50 mm üstü: m ±0°30′ | derece, dakika | W, F |
| Açısal, kısa kenar 50..120 mm üstü: m ±0°20′ | derece, dakika | W, F |
| Açısal, kısa kenar 120..400 mm üstü: m ±0°10′ | derece, dakika | W, F |
| Açısal, kısa kenar 400 mm üstü: m ±0°5′ | derece, dakika | W, F |
| ISO 2768-2 (geri çekildi) düzlemsellik K, 10 mm'ye kadar: 0.05 | mm | W, F |
| ISO 2768-2 (geri çekildi) düzlemsellik K, 10..30 mm üstü: 0.1 | mm | W, F |
| ISO 2768-2 (geri çekildi) düzlemsellik K, 30..100 mm üstü: 0.2 | mm | W, F |
| ISO 2768-2 (geri çekildi) düzlemsellik K, 100..300 mm üstü: 0.4 | mm | W, F |
| ISO 2768-2 (geri çekildi) dairesel salgı: H 0.1, K 0.2, L 0.5 | mm | W, F |

c ve v sınıfları ile 1000 mm üstü aralıklar bu karta alınmadı; gerekirse aynı kaynaklardan eklenir.

## Kontrol listesi

- [ ] Antette genel tolerans sınıfı yazılı mı (ör. "ISO 2768-m")?
- [ ] Yeni resimde H/K/L sınıfı kullanılmamış mı (ISO 2768-2 geri çekildi)?
- [ ] Fonksiyonel ölçüler (geçme, rulman yatağı, montaj boşluğu) genel toleransa bırakılmamış, ayrı toleranslanmış mı?
- [ ] Teorik tam ölçüler çerçeveli, yardımcı ölçüler parantezli mi?
- [ ] Pah ve radyüs toleransı doğrusal tablodan değil pah/radyüs tablosundan okunmuş mu?
- [ ] Açısal tolerans için kısa kenar boyu doğru alınmış mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Toleranssız bırakılacak her ölçü için modelde ilgili iki yüz (ya da yüz ile eksen) arasındaki mesafeyi
   programın mesafe aracıyla ölç; nominal değeri kaydet.
2. Ölçülen nominal değerin düştüğü aralığı Sayılar tablosundan bul, seçilen sınıfın sapmasını yaz.
3. Bu ölçü bir montaj zincirindeyse (bkz. `tolerance-stack-up`) genel tolerans sapmasıyla zincir hesabını yap;
   sonuç fonksiyonu bozuyorsa ölçüye ayrı tolerans ver.
4. Açısal ölçülerde iki yüz arasındaki açıyı açı aracıyla, kısa kenarı kenar uzunluğu ölçümüyle al.
5. Pah ve radyüslerde pah kenar uzunluğunu ya da radyüs yüzünün yarıçapını topoloji sorgusundan oku.
6. Teknik resimde antet notunun ve ayrı toleranslı ölçülerin gerçekten yazıldığını resim dosyasında kontrol et.

## Kaynaklar

- W: Wevolver, "ISO 2768 general tolerances: tables, classes, current status":
  https://www.wevolver.com/article/iso-2768-general-tolerances-tables-classes-current-status
- F: Fictiv, "What is ISO 2768? A Guide to Tolerance Standards for CNC Machining":
  https://www.fictiv.com/articles/iso-2768-an-international-standard
- İkisi de ikincil kaynaktır; resmi değerler için ISO 2768-1:1989 ve ISO 22081:2021 esas alınır.

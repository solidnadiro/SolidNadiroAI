---
id: gdt-basics
title: GD&T basics · Geometrik toleranslandırma temelleri
domain: tolerancing
summary: Geometric characteristic symbols and their categories, datums, datum precedence and feature control frames.
when_to_use: Specifying or reading form, orientation, location or runout tolerances.
keywords: [GD&T, GPS, datum, feature control frame, geometrik tolerans, referans, tolerans çerçevesi]
status: draft
confidence: medium
sources: [https://en.wikipedia.org/wiki/Geometric_dimensioning_and_tolerancing, https://www.gdandtbasics.com/gdt-symbols/, https://www.cnccookbook.com/gdt-datum-symbol-feature, https://web.njit.edu/~sengupta/datums5.htm]
updated: 2026-12-09
---

# Geometrik toleranslandırma temelleri

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Geometrik tolerans sembollerini, referansları (datum) ve tolerans çerçevesini doğru yazmak ve okumak.

## Özet

Geometrik toleranslandırma (ASME Y14.5'te GD&T, ISO'da GPS sistemi, ISO 1101) bir unsurun boyutunu değil,
şeklini, yönünü, konumunu ve salgısını sınırlar. Bir geometrik tolerans, tolerans çerçevesiyle (feature
control frame) yazılır: sembol, tolerans değeri (gerekirse çap işareti ve değiştirici) ve sırayla referans
harfleri.

Karakteristikler beş gruptadır: biçim (form), profil, yön (orientation), konum (location) ve salgı (runout).
Biçim toleransları referans kullanmaz; yön, konum ve salgı toleransları bir referans çerçevesine bağlanır.

## Temel kurallar

- Biçim: doğrusallık, düzlemsellik, dairesellik, silindiriklik. Referans almaz (düzlemsellik kendi başınadır).
- Profil: çizgi profili, yüzey profili.
- Yön: diklik, paralellik, açısallık. Referans gerektirir.
- Konum: pozisyon, eş merkezlilik, simetri. ASME Y14.5-2018 eş merkezlilik ve simetriyi kaldırmıştır;
  ASME'ye göre çalışan resimde bunların yerine pozisyon, profil ya da salgı kullanılır.
- Salgı: dairesel salgı, toplam salgı. Bir referans eksenine göre yazılır.
- Referans önceliği çerçevedeki sıradır: ilk harf birincil, ikinci harf ikincil, üçüncü harf üçüncül referanstır.
  Harflerin alfabetik sırada olması gerekmez.
- 3-2-1 kuralı (düzlemsel referanslar): birincil referans yüzeyi en az 3, ikincil en az 2, üçüncül en az 1
  noktadan temas eder; böylece parçanın 6 serbestlik derecesi kilitlenir.
- Referans unsuru (datum feature) parçanın gerçek yüzeyidir; referansın kendisi (datum) bu yüzeyden türetilen
  teorik düzlem, eksen ya da noktadır.
- Referansları fonksiyona göre seç: referans unsuru, parçanın montajda gerçekten temas ettiği yüzeylerden seçilir.
- Konum toleransında unsurun yeri, çerçeve içindeki teorik tam ölçülerle (kutu içindeki ölçü) verilir.
- Resmin hangi standarda göre okunacağını (ASME Y14.5 ya da ISO GPS) antette yaz.

## Sayılar

Her satırda birim ve kaynak zorunlu.

| Değer | Birim | Kaynak |
|---|---|---|
| Geometrik karakteristik sembolü sayısı: 14 | adet | Wikipedia GD&T; GD&T Basics semboller sayfası |
| Biçim grubu: 4 karakteristik | adet | Wikipedia GD&T |
| Profil grubu: 2 karakteristik | adet | Wikipedia GD&T |
| Yön grubu: 3 karakteristik | adet | Wikipedia GD&T |
| Konum grubu: 3 karakteristik | adet | Wikipedia GD&T |
| Salgı grubu: 2 karakteristik | adet | Wikipedia GD&T |
| Birincil referans en az temas noktası: 3 | nokta | CNCCookbook; NJIT datum sayfası |
| İkincil referans en az temas noktası: 2 | nokta | CNCCookbook; NJIT datum sayfası |
| Üçüncül referans en az temas noktası: 1 | nokta | CNCCookbook; NJIT datum sayfası |
| Kilitlenmesi gereken serbestlik derecesi: 6 (3 öteleme, 3 dönme) | adet | CNCCookbook |
| ASME Y14.5'in eş merkezlilik ve simetriyi kaldırdığı revizyon: 2018 | yıl | Wikipedia GD&T |

Tolerans değerleri parçaya ve işleme göre seçilir; bu kart değer önermez. Genel geometrik toleranslar için
bkz. `general-tolerances-iso-2768` (ISO 2768-2 geri çekildi, yerine ISO 22081).

## Kontrol listesi

- [ ] Resmin okunacağı standart (ASME Y14.5 ya da ISO GPS) belirtildi mi?
- [ ] Birincil, ikincil, üçüncül referanslar fonksiyonel yüzeylerden seçildi mi?
- [ ] Yön, konum ve salgı toleranslarının hepsinde referans harfi var mı?
- [ ] Biçim toleranslarına gereksiz referans eklenmemiş mi?
- [ ] Konumu toleranslanan unsurların teorik tam ölçüleri kutu içinde verildi mi?
- [ ] ASME 2018 ve sonrasına göre çalışılıyorsa eş merkezlilik ve simetri kullanılmamış mı?
- [ ] Her tolerans çerçevesi doğru unsura (yüzey ya da eksen) bağlanmış mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği. Nominal CAD modeli kusursuz geometridir; burada ölçülen,
tasarım amacının modelde doğru kurulduğudur, imalat sapması değil.

1. Referans unsurlarını modelde seç: birincil referans düzlemini, ikincil ve üçüncül yüzeyleri ya da referans
   eksenini belirle ve adlandır.
2. Referans yüzeylerinin birbirine dikliğini iki yüz arasındaki açı ölçümüyle kontrol et.
3. Yön toleranslı bir yüz için yüz ile referans düzlemi arasındaki açıyı ölç; nominal açının modelde tam
   olduğunu doğrula.
4. Konum toleranslı bir delik için delik ekseninin referans düzlemlerine olan mesafelerini ölç; teorik tam
   ölçülerle aynı olduğunu kontrol et.
5. Salgı toleranslı bir yüz için yüz ekseni ile referans ekseni arasındaki mesafeyi ve açıyı ölç; nominal
   modelde eş eksenli olduklarını doğrula.
6. Sonuçları referans adı, ölçülen değer ve birimle raporla.

## Kaynaklar

- Wikipedia, "Geometric dimensioning and tolerancing": https://en.wikipedia.org/wiki/Geometric_dimensioning_and_tolerancing
- GD&T Basics, "GD&T Symbols": https://www.gdandtbasics.com/gdt-symbols/
- CNCCookbook, "Beginner's Guide to GD&T: Datums": https://www.cnccookbook.com/gdt-datum-symbol-feature
- NJIT, "Datum precedence rule or 3-2-1 rule": https://web.njit.edu/~sengupta/datums5.htm
- Resmi kurallar için ASME Y14.5 ve ISO 1101 esas alınır.

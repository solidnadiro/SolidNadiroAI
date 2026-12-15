---
id: linkages
title: Linkages · Uzuvlu mekanizmalar
domain: mechanisms
summary: Four-bar and slider-crank linkages, the Grashof condition, linkage types, dead centres and the transmission angle.
when_to_use: Designing a lever, four-bar or slider-crank motion, or checking that a linkage can rotate fully and transmit force well.
keywords: [linkage, four-bar, slider-crank, Grashof, transmission angle, dead centre, dört çubuk, krank biyel, uzuvlu mekanizma, iletim açısı, ölü nokta]
status: draft
confidence: medium
sources: [https://ocw.metu.edu.tr/pluginfile.php/6466/mod_resource/content/6/ch7/7-1.htm, https://blog.metu.edu.tr/eresmech/?p=2353, https://www.cs.cmu.edu/%7erapidproto/mechanisms/chpt5.html, https://www.firgelliauto.com/blogs/mechanisms/four-link-kinematic-chain-closed]
updated: 2026-12-09
---

# Uzuvlu mekanizmalar

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Dört çubuk ve krank biyel mekanizmasında uzuv boylarını seçmek, hangi uzvun tam döneceğini bulmak ve
kuvvet iletiminin iyi olduğunu (iletim açısı, ölü noktalar) kontrol etmek.

## Özet

Dört çubuk mekanizması dört uzuv (biri sabit gövde) ve dört mafsaldan oluşur (CMU). Krank biyel (piston)
mekanizması, bir uzvu sonsuz uzunlukta olan dört çubuktur (CMU). Hangi uzvun tam tur dönebileceğini
Grashof koşulu söyler.

İletim açısı, biyel (bağlantı uzvu) ile çıkış uzvu arasındaki açıdır. En iyi değer 90°'dir; bundan sapma
büyüdükçe kuvvet iletimi kötüleşir ve mekanizma kilitlenebilir (METU-O). Ölü noktada krank ile biyel aynı
doğrultudadır, çıkış uzvunun hızı sıfırdır ve çıkıştan uygulanan kuvvet mekanizmayı döndüremez (METU-O).

## Temel kurallar

- Uzuv boyları: s en kısa, l en uzun, p ve q diğer ikisi.
- Grashof koşulu: s + l ≤ p + q ise en az bir uzuv tam döner (METU-O, CMU). s + l > p + q ise bütün hareketli
  uzuvlar salınır (çift salıngaç) (CMU).
- s + l < p + q iken (METU-O, CMU):
  - en kısa uzuv krank ve gövde ona komşu uzuvlardan biriyse: krank salıngaç;
  - en kısa uzuv gövdeyse: çift krank;
  - en kısa uzuv biyelse (gövdenin karşısındaysa): çift salıngaç.
- s + l = p + q ise mekanizmada değişim noktası vardır: bütün uzuvlar aynı doğrultuya gelir ve çıkış dönme
  yönünü değiştirebilir; konum belirsizdir (METU-O). Bu orandan kaçın ya da önlem al.
- İletim açısının 90°'den sapması sınırın içinde tutulur (Sayılar tablosu); Grashof mekanizmasında en küçük
  iletim açısı, krank gövde doğrultusundayken oluşur.
- Krank salıngaçta salınım açısı büyüdükçe ulaşılabilecek en iyi en küçük iletim açısı düşer (METU-B).
- Ölü noktaları çıkıştan tahrik edilecek mekanizmalarda (ör. pedal, kapı kolu) çalışma aralığının dışında tut;
  kilitleme isteniyorsa ölü noktayı bilerek kullan.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: METU-O = ODTÜ açık ders dört çubuk bölümü, METU-B =
ODTÜ mekanizma blogu klasik iletim açısı problemi, CMU = Carnegie Mellon mekanizmalar bölüm 5, FG = Firgelli
dört uzuvlu kinematik zincir sayfası (tam URL'ler Kaynaklar bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| En iyi iletim açısı: 90 | ° | METU-O, CMU |
| İletim açısının 90°'den izin verilen en büyük sapması, genel: 40..50 | ° | METU-O (tek kaynak) |
| Aynı sınırın iletim açısı karşılığı: 40..140 ya da 50..130 | ° | METU-O sapma değerinden hesap |
| Pistonlu pompalarda izin verilen sapma: yaklaşık 20 | ° | METU-O (tek kaynak) |
| Uçak iniş takımında kabul edilebilir sapma: yaklaşık 70 | ° | METU-O (tek kaynak) |
| Krank salıngaçta 90° salınım için ulaşılabilecek en küçük iletim açısının üst sınırı: 45 | ° | METU-B (tek kaynak) |
| Dört çubuk mekanizmasının serbestlik derecesi: 1 | adet | FG (tek kaynak) |
| Krank biyel mekanizmasındaki ölü nokta sayısı: 2 | adet | CMU (tek kaynak) |

Not: Ders notlarında en küçük iletim açısı için 45° ya da 50° kaba kuralı da geçiyor, ancak bu oturumda o
kaynak açılamadı; karta yalnız METU-O'nun sapma değerleri kondu. Hızlı dönüş (zaman) oranı için kaynakta sayı
bulunamadı.

## Kontrol listesi

- [ ] Uzuv boyları s, l, p, q olarak sıralandı ve Grashof koşulu hesaplandı mı?
- [ ] Gereken mekanizma türü (krank salıngaç, çift krank, çift salıngaç) doğru uzvun gövde yapılmasıyla elde ediliyor mu?
- [ ] s + l = p + q (değişim noktası) durumundan kaçınıldı mı?
- [ ] İletim açısı bütün çalışma aralığında sınırın içinde mi?
- [ ] Ölü noktalar çalışma aralığının neresinde; tahrik yönüyle uyumlu mu?
- [ ] Mafsal pimleri ve uzuvlar hareket boyunca birbirine ve gövdeye çarpıyor mu?
- [ ] Krank biyelde strok ve ölü noktalardaki konumlar biliniyor mu?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Her uzuvda iki mafsal ekseni arasındaki mesafeyi ölç (pim silindiri eksenleri arası); s, l, p, q değerlerini
   bu ölçümlerden yaz ve Grashof koşulunu hesapla, hesabı göster.
2. Mekanizmayı tahrik uzvundan bir tam turda (ya da çalışma aralığında) eşit adımlarla döndür; her adımda biyel
   ile çıkış uzvu eksen çizgileri arasındaki açıyı ölç. En küçük ve en büyük iletim açısını ve hangi krank
   açısında oluştuğunu tabloya yaz.
3. Ölü noktaları bul: krank ile biyel eksen çizgileri arasındaki açının 0° ya da 180° olduğu konumları ölç;
   çıkış uzvunun bu konumlardaki açısını yaz (salınım açısı = iki açının farkı).
4. Her adımda uzuvlar, pimler ve gövde arasında girişim (çakışma hacmi) kontrolü yap; sıfır değilse adımı ve
   değeri yaz.
5. Krank biyelde sürgünün iki ölü noktadaki konumunu ölç; strok = iki konumun farkı.

## Kaynaklar

- METU-O: ODTÜ Açık Ders, "7.1 Four-bar mechanism":
  https://ocw.metu.edu.tr/pluginfile.php/6466/mod_resource/content/6/ch7/7-1.htm
- METU-B: ODTÜ mekanizma blogu, "The Classical Transmission Angle Problem": https://blog.metu.edu.tr/eresmech/?p=2353
- CMU: Carnegie Mellon, Rapid Prototyping, Mechanisms bölüm 5: https://www.cs.cmu.edu/%7erapidproto/mechanisms/chpt5.html
- FG: Firgelli, "Four Link Kinematic Chain (Closed)":
  https://www.firgelliauto.com/blogs/mechanisms/four-link-kinematic-chain-closed

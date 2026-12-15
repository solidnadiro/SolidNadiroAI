---
id: die-casting-dfm
title: Die casting DFM · Basınçlı döküm için tasarım
domain: dfm-other
summary: Design rules for high pressure die cast aluminium and zinc parts, wall thickness, draft angles, fillet radii, ribs and as cast tolerances.
when_to_use: A part will be die cast in aluminium, zinc or magnesium and its walls, draft and radii need checking (basınçlı döküm, döküm).
keywords: [die casting, high pressure die casting, wall thickness, draft angle, fillet, rib, aluminium, zinc, basınçlı döküm, döküm, et kalınlığı, çıkma açısı, kalıp eğimi, radyüs, nervür]
status: draft
confidence: low
sources: [https://www.efunda.com/processes/metal_processing/die_casting.cfm, https://en.wikipedia.org/wiki/Die_casting, https://www.dynacast.com/en-gb/resources/article/a-beginners-guide-to-die-cast-design, https://www.dynacast.com/en-gb/resources/article/die-casting-design-faq, https://www.wevolver.com/article/die-casting-design-tips, https://diecasting.zinc.org/properties/en/design/eng_prop_d_design-rules/]
updated: 2026-12-09
---

# Basınçlı döküm için tasarım

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Basınçlı dökümle (alüminyum, çinko, magnezyum) yapılacak parçada et kalınlığını, çıkma açısını,
köşe radyüslerini ve nervürleri kalıptan sorunsuz çıkacak biçimde seçmek.

## Özet

Basınçlı dökümde sıvı metal yüksek basınçla çelik kalıba basılır ve hızla katılaşır. İnce ve düzgün etler
hızlı katılaşır; kalın ve düzensiz kesitler uzun katılaşır ve büzülme gözenekliliği oluşturur. Kalıbın
açılma yönüne paralel yüzeyler çıkma açısı (kalıp eğimi) ister; iç yüzeyler parça büzülürken maçaya
sarıldığı için dış yüzeylerden fazla açı ister. Keskin köşeler gerilim yığılması ve kalıp aşınması yaratır.

Çinko, alüminyumdan daha ince et ve daha küçük çıkma açısıyla dökülebilir. Kaynakların bir kısmı
"en küçük" (sınır) değer, bir kısmı "önerilen" değer verir; ikisi tabloda ayrı satırdadır.

## Temel kurallar

- Et kalınlığını olabildiğince düzgün tut; kalın bölgeleri boşalt (çekirdekle), dayanımı nervürle geri kazan.
- Komşu bölgeler arasında ani kalınlık değişimi yapma; geçişleri yumuşat (Sayılar tablosu).
- Kalıp açılma yönüne paralel her yüzeye çıkma açısı ver; iç yüzeylere dış yüzeylerden fazla ver.
- Derin boşluklar ve dokulu yüzeyler daha fazla çıkma açısı ister.
- Bütün iç ve dış köşeleri radyüsle; derin köşe ve ceplerde radyüsü büyüt.
- Nervür kalınlığını et kalınlığından ince tut.
- Toleransları işlevin izin verdiği kadar açık tut; sıkı ölçüler için işleme payı bırak ve yüzeyi sonradan işle.
- Tablo değerleri başlangıç içindir; kesin değerleri dökümhaneden ve NADCA standartlarından al.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: EF = eFunda basınçlı döküm sayfası, WP = Wikipedia
"Die casting", DYN-G = Dynacast başlangıç tasarım rehberi, DYN-F = Dynacast tasarım SSS, WEV = Wevolver
basınçlı döküm tasarım ipuçları, ZN = zinc.org çinko basınçlı döküm tasarım kuralları
(tam URL'ler Kaynaklar bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| Alüminyum en küçük et kalınlığı: 0.9 | mm | EF (tek kaynak) |
| Alüminyum en küçük kesit kalınlığı: 0.89 | mm | WP (tek kaynak; EF ile aynı 0.035 in) |
| Alüminyum tipik et kalınlığı: 2 | mm | DYN-F (tek kaynak) |
| Alüminyum önerilen et kalınlığı aralığı: 1.5..3.0 | mm | WEV (tek kaynak) |
| Çinko en küçük et kalınlığı: 0.6 | mm | EF (tek kaynak; WP 0.63 veriyor) |
| Alüminyum en küçük çıkma açısı: 0.5 | ° | EF (tek kaynak) |
| Alüminyum en küçük çıkma açısı: 0.6 (1:100) | ° | WP (tek kaynak) |
| Alüminyumda ulaşılabilir çıkma açısı: 1..2 | ° | DYN-G (tek kaynak) |
| Dış yüzey çıkma açısı (25 mm'den sığ, düz yüzey): ≥ 1; iç boşluk: ≥ 2 | ° | WEV (tek kaynak) |
| Çinko normal en küçük çıkma açısı: iç 1, dış 0.5 | ° | ZN (tek kaynak; DYN-G çinko için 0.5 veriyor) |
| Keskin köşe yerine en küçük radyüs: 0.4; iç kenarlarda yaygın en küçük dolgu radyüsü: 1.6 | mm | ZN (tek kaynak, çinko) |
| İç köşe radyüsü ≥ 0.75, dış köşe radyüsü ≥ 1.0 | mm | WEV (tek kaynak) |
| Komşu bölgeler arası en büyük kalınlık oranı: 1.5 | oran | WEV (tek kaynak) |
| Nervür kalınlığı: 0.5..0.7 × et kalınlığı | oran | WEV (tek kaynak) |
| Alüminyumda tutulabilen tolerans: ±0.002..±0.004 | in | DYN-G (tek kaynak) |

Not: Et kalınlığı ve çıkma açısında en küçük değerler (EF, WP) ile önerilen ya da ulaşılabilir değerler
(DYN-G, DYN-F, WEV) farklıdır; tasarımda önerilen değerle başla. ZN satırları çinko alaşımları içindir.
Wevolver yazısı NADCA'ya atıf yapıyor ama değerleri yazarın pratik kuralları olabilir. Magnezyum için iki
kaynakla tutan değer bulunamadığından tabloya alınmadı.

## Kontrol listesi

- [ ] Alaşım (alüminyum, çinko, magnezyum) ve kalıp açılma yönü belli mi?
- [ ] En ince et tablodaki en küçük değerin üstünde, tipik et önerilen aralıkta mı?
- [ ] Kalın bölgeler boşaltıldı mı, ani kalınlık geçişi var mı?
- [ ] Açılma yönüne paralel bütün yüzeylerde çıkma açısı var mı; iç yüzeyler dıştan fazla mı?
- [ ] Bütün köşeler radyüslü mü, radyüsler tablodaki değerlerin üstünde mi?
- [ ] Nervürler etten ince mi?
- [ ] Sıkı toleranslı yüzeylere işleme payı bırakıldı mı?
- [ ] Ayırma çizgisi ve itici pim yerleri dökümhaneyle konuşuldu mu?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Kalıp açılma yönünü bir vektör olarak tanımla (ör. +Z) ve raporda yaz.
2. Programın çıkma açısı analiziyle (draft analysis) açılma yönüne göre her yüzün açısını ölç; açısı
   tablodaki değerin altında kalan ya da negatif (ters açılı) yüzleri listele. Analiz yoksa yüz normali ile
   açılma yönü arasındaki açıyı ölç; çıkma açısı bu açının dik açıdan farkıdır.
3. Et kalınlığını kalınlık analiziyle ya da birkaç kesit alıp iki yüz arası mesafeyle ölç; en ince ve en
   kalın değeri ve yerini yaz, kalınlık oranını hesapla.
4. İç ve dış köşelerdeki radyüsleri silindirik ya da toroidal yüzlerin yarıçapını sorgulayarak ölç.
5. Nervür kalınlığını nervürün tabanında ölç ve et kalınlığına oranını hesapla.
6. Kütle özellikleri aracıyla hacmi ölç; boşaltma yapıldıysa önce ve sonraki hacim farkıyla boşaltmanın
   modele girdiğini kontrol et.

## Kaynaklar

- EF: eFunda, die casting: https://www.efunda.com/processes/metal_processing/die_casting.cfm
- WP: Wikipedia, "Die casting": https://en.wikipedia.org/wiki/Die_casting
- DYN-G: Dynacast, "A beginner's guide to die cast design":
  https://www.dynacast.com/en-gb/resources/article/a-beginners-guide-to-die-cast-design
- DYN-F: Dynacast, die casting design FAQ: https://www.dynacast.com/en-gb/resources/article/die-casting-design-faq
- WEV: Wevolver, die casting design tips: https://www.wevolver.com/article/die-casting-design-tips
- ZN: zinc.org, çinko basınçlı döküm tasarım kuralları:
  https://diecasting.zinc.org/properties/en/design/eng_prop_d_design-rules/
- Kesin değerler için NADCA Product Specification Standards ve dökümhanenin kuralları esas alınır.

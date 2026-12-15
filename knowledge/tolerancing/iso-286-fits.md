---
id: iso-286-fits
title: ISO 286 limits and fits · ISO 286 geçmeler
domain: tolerancing
summary: The ISO system of limits and fits for holes and shafts, hole basis designations and common clearance, transition and interference fits.
when_to_use: Choosing a fit between a shaft and a hole or reading a fit designation.
keywords: [fit, limits and fits, hole basis, H7, geçme, tolerans, mil, delik, sıkı geçme, boşluklu geçme]
status: draft
confidence: medium
sources: [https://simplybearings.co.uk/shop/Info-Pages-ISO-Limits/c4746_4779/index.html, https://www.roymech.co.uk/Useful_Tables/ISO_Tolerances/ISO_286_2s.html, https://www.roymech.co.uk/Useful_Tables/ISO_Tolerances/ISO_286_2H.html, https://www.roymech.co.uk/Useful_Tables/ISO_Tolerances/how-to-use-iso-tolerances/, https://en.wikipedia.org/wiki/Engineering_fit]
updated: 2026-12-09
---

# ISO 286 geçmeler

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Mil ile delik arasındaki geçmeyi ISO 286 tolerans sınıflarıyla seçmek ve okumak.

## Özet

ISO 286'da bir tolerans sınıfı bir harf ve bir sayıdan oluşur: büyük harf delik, küçük harf mil içindir
(ör. H7 delik, g6 mil). Harf tolerans bölgesinin nominal ölçüye göre konumunu, sayı (IT derecesi) bölgenin
genişliğini verir. Geçme "delik/mil" diye yazılır (ör. Ø20 H7/g6).

Delik esas sisteminde delik sabit tutulur (H: alt sapma 0) ve geçme mili değiştirerek seçilir; mil esas
sisteminde tersi yapılır. Bu karttaki geçmelerin hepsi delik esaslıdır (H delik).

## Temel kurallar

- Önce geçme türünü seç: boşluklu (kayar, döner), geçiş (konumlama, tokmakla takma) ya da sıkı (pres).
- Yaygın delik esaslı geçmeler ve kullanım yerleri (Wikipedia, Engineering fit):
  - H7/g6: boşluklu, kayar; kılavuz miller, kayar dişliler.
  - H7/h6: konumlama; elle takılır, yağlıyken kayar.
  - H7/k6: geçiş; göbek, dişli, kasnak, burç, rulman; tokmakla takılır.
  - H7/n6: geçiş (sabit); hafif presle takılan burçlar.
  - H7/p6: sıkı; göbek, burç; soğuk pres.
  - H7/s6: sıkı (çakma); kalıcı bağlantı; sıcak ya da ağır pres.
  - H8/f7: boşluklu, yakın döner; orta hız ve yükte miller.
- Sapmalar nominal çap aralığına göre değişir: aynı H7 Ø8 ile Ø40'ta farklı genişliktedir. Her zaman çapın
  düştüğü aralığın satırını oku.
- En küçük ve en büyük boşluğu hesapla: en büyük boşluk = delik üst sapma eksi mil alt sapma; en küçük boşluk
  = delik alt sapma eksi mil üst sapma. Negatif sonuç sıkılık demektir.
- Rulman yatakları için rulman üreticisinin kataloğundaki geçme önerisi bu kartın önündedir.

## Sayılar

Her satırda birim ve kaynak zorunlu. Sapmalar µm, "üst / alt" biçiminde. Kaynak kısaltmaları:
SB = Simply Bearings ISO limits sayfası, RM-S = Roymech ISO 286-2 mil tablosu, RM-H = Roymech ISO 286-2 delik
tablosu, RM-U = Roymech kullanım sayfası (tam URL'ler Kaynaklar bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| H7 delik, 6..10 üstü: +15 / 0 | µm | SB, RM-H |
| H7 delik, 10..18 üstü: +18 / 0 | µm | SB, RM-H |
| H7 delik, 18..30 üstü: +21 / 0 | µm | SB, RM-H |
| H7 delik, 30..50 üstü: +25 / 0 | µm | SB, RM-H, RM-U (Ø40 örneği) |
| g6 mil, 6..10 üstü: -5 / -14 | µm | SB, RM-S |
| g6 mil, 10..18 üstü: -6 / -17 | µm | SB, RM-S |
| g6 mil, 18..30 üstü: -7 / -20 | µm | SB, RM-S |
| g6 mil, 30..50 üstü: -9 / -25 | µm | SB, RM-S, RM-U (Ø40 örneği) |
| h6 mil, 6..10 üstü: 0 / -9 | µm | SB, RM-S |
| h6 mil, 10..18 üstü: 0 / -11 | µm | SB, RM-S |
| h6 mil, 18..30 üstü: 0 / -13 | µm | SB, RM-S |
| h6 mil, 30..50 üstü: 0 / -16 | µm | SB, RM-S |
| k6 mil, 6..10 üstü: +10 / +1 | µm | SB, RM-S |
| k6 mil, 10..18 üstü: +12 / +1 | µm | SB, RM-S |
| k6 mil, 18..30 üstü: +15 / +2 | µm | SB, RM-S |
| k6 mil, 30..50 üstü: +18 / +2 | µm | SB, RM-S |
| p6 mil, 6..10 üstü: +24 / +15 | µm | SB, RM-S |
| p6 mil, 10..18 üstü: +29 / +18 | µm | SB, RM-S |
| p6 mil, 18..30 üstü: +35 / +22 | µm | SB, RM-S |
| p6 mil, 30..50 üstü: +42 / +26 | µm | SB, RM-S |
| Ø40 H7/g6 boşluk aralığı: 0.009 ile 0.050 | mm | RM-U |

Not: Okunan tablolarda 30..50 aralığının ikiye bölündüğü ve "40..50" satırında 50..80 aralığına ait gibi
görünen değerler bulunduğu görüldü (aynı sayfadaki Ø40 H7 örneği +25 µm veriyor). Bu yüzden 30 mm üstü
yalnız Ø40 örneğiyle tutan satır alındı; 50 mm üstü aralıklar bu karta konmadı.

## Kontrol listesi

- [ ] Geçme türü (boşluklu, geçiş, sıkı) fonksiyona göre seçildi mi?
- [ ] Delik esas mı, mil esas mı belli mi; resimde ikisi karışmamış mı?
- [ ] Sapmalar nominal çapın gerçekten düştüğü aralıktan okundu mu?
- [ ] En küçük ve en büyük boşluk/sıkılık hesaplanıp yazıldı mı?
- [ ] Sıkı geçmede montaj yöntemi (pres, ısıtma) ve kuvvet düşünüldü mü?
- [ ] Rulman geçmesi üretici kataloğuyla karşılaştırıldı mı?
- [ ] Resimde geçme sınıfı ölçünün yanında yazılı mı (ör. Ø20 H7)?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Delik ve milin silindirik yüzlerini seç, topoloji sorgusundan yarıçapı oku ve ikiyle çarparak çapı yaz.
2. İki yüzün eksenlerini sorgula; eş eksenli olduklarını eksenler arası mesafe ve açıyla kontrol et.
3. Modeldeki çapın nominal değer mi, yoksa tolerans ortası mı olduğunu belirle ve raporda söyle.
4. Delik ve mil sapmalarını Sayılar tablosundan alıp en küçük ve en büyük boşluğu elle hesapla; hesabı göster.
5. Montajda nominal modelde iki silindir arasındaki radyal boşluğu ölç (çap farkının yarısı) ve hesapla tutarlı
   olduğunu kontrol et. Sıkı geçmede nominal modelde girişim hacmi beklenebilir; bunu raporda belirt.
6. Teknik resimde ölçü yazısında tolerans sınıfının bulunduğunu kontrol et.

## Kaynaklar

- SB: Simply Bearings, "ISO 286 Limits and Fits reference":
  https://simplybearings.co.uk/shop/Info-Pages-ISO-Limits/c4746_4779/index.html
- RM-S: Roymech, ISO 286-2 mil sınırları: https://www.roymech.co.uk/Useful_Tables/ISO_Tolerances/ISO_286_2s.html
- RM-H: Roymech, ISO 286-2 delik sınırları: https://www.roymech.co.uk/Useful_Tables/ISO_Tolerances/ISO_286_2H.html
- RM-U: Roymech, ISO toleransları nasıl kullanılır:
  https://www.roymech.co.uk/Useful_Tables/ISO_Tolerances/how-to-use-iso-tolerances/
- Wikipedia, "Engineering fit" (geçme türleri ve kullanım yerleri): https://en.wikipedia.org/wiki/Engineering_fit
- Resmi değerler için ISO 286-1 ve ISO 286-2 esas alınır.

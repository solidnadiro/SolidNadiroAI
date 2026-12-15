---
id: sheet-metal-design
title: Sheet metal design · Sac metal tasarımı
domain: dfm-other
summary: Geometry of bent sheet metal parts, inside bend radius, K-factor and flat pattern, flange length, bend reliefs and hems.
when_to_use: Designing a bent sheet metal part or setting bend radius and K-factor for its flat pattern (sac metal, büküm, açınım).
keywords: [sheet metal, bend, bend radius, K-factor, flange, bend relief, hem, flat pattern, sac metal, büküm, büküm yarıçapı, açınım, flanş, büküm boşluğu, kıvırma]
status: draft
confidence: low
sources: [https://www.protolabs.com/services/sheet-metal-fabrication/design-guidelines/, https://protolabs.com/resources/design-tips/the-basics-of-bend-radii-in-sheet-metal, https://www.3ds.com/make/solutions/blog/bending-sheet-metals-basics, https://blog.fictiv.com/specifications/sheet-metal, https://sendcutsend.com/blog/the-ultimate-guide-to-sheet-metal-plastic-bending/]
updated: 2026-12-09
---

# Sac metal tasarımı

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Bükümlü sac parçanın geometrisini (iç büküm yarıçapı, K-faktörü ve açınım, flanş boyu, büküm boşluğu,
kıvırma) imal edilebilir biçimde kurmak.

## Özet

Sac parça sabit kalınlıkta tek bir gövde olarak modellenir; her büküm bir iç yarıçap ve bir açıyla tanımlanır.
Açınım (düz kesim deseni), nötr eksenin büküm sırasında nerede kaldığını veren K-faktörüyle hesaplanır:
K-faktörü nötr eksenin iç yüzeyden uzaklığının sac kalınlığına oranıdır. K-faktörü malzemeye, yarıçapın
kalınlığa oranına ve büküm yöntemine (havada büküm, dipte büküm) bağlıdır; kesin değeri imalatçının büküm
tablosundan gelir.

Bu karttaki kural değerlerinin çoğu sac kalınlığının katı olarak verilir (t = sac kalınlığı). Delik, kenar,
tolerans ve kesim kuralları `sheet-metal-dfm` kartındadır.

## Temel kurallar

- Tüm parçada tek sac kalınlığı ve mümkünse tek iç büküm yarıçapı kullan; bu takım değişimini azaltır.
- İç büküm yarıçapını sac kalınlığından küçük seçme; sert ve az sünek malzemelerde (paslanmaz, 6061-T6)
  daha büyük yarıçap seç. Protolabs 6061-T6'nın çatlamamak için daha büyük yarıçap isteyebileceğini belirtir.
- İmalatçının standart yarıçaplarından birini kullan (Sayılar tablosu).
- Flanş boyunu en az tablodaki kat kadar yap; kısa flanş kalıpta tutunmaz.
- Büküm bir kenara ya da başka bir flanşa yaklaşıyorsa köşede büküm boşluğu (relief) aç.
- K-faktörünü imalatçıdan al; bilinmiyorsa tablodaki başlangıç değerini kullan ve açınımı "tahmini" diye işaretle.
- Kıvırma (hem) için iç çapı ve geri dönüş boyunu tablodan seç.
- Büküm hattı malzemenin hadde yönüne dik olduğunda çatlama riski azalır.

## Sayılar

Her satırda birim ve kaynak zorunlu. t = sac kalınlığı, R = iç büküm yarıçapı. Kaynak kısaltmaları:
PL-DG = Protolabs sac tasarım kılavuzu, PL-BR = Protolabs büküm yarıçapı sayfası, 3DS = Dassault Systèmes
büküm temelleri yazısı, FIC = Fictiv sac şartnamesi, SCS = SendCutSend büküm kılavuzu (tam URL'ler Kaynaklar
bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| En küçük iç büküm yarıçapı: R ≥ 1 × t | oran | 3DS (tek kaynak) |
| Varsayılan iç büküm yarıçapı (parçaların çoğu için): 0.762 | mm | PL-BR (tek kaynak) |
| Standart iç yarıçap seçenekleri: 0.762, 1.524, 2.286, 3.048 | mm | PL-DG (tek kaynak) |
| En küçük büküm yarıçapı, soğuk haddelenmiş çelik: 0.5..1.0 × t | oran | FIC (tek kaynak) |
| En küçük büküm yarıçapı, paslanmaz 304: 1.0..2.0 × t | oran | FIC (tek kaynak) |
| En küçük büküm yarıçapı, alüminyum 5052: 0.5..1.0 × t | oran | FIC (tek kaynak) |
| K-faktörü: havada büküm 0.33, dipte büküm 0.42; büyük yarıçapta 0.5'e doğru artar | oran | PL-BR (tek kaynak) |
| K-faktörü tipik aralığı: 0.25..0.5 | oran | 3DS (tek kaynak) |
| K-faktörü: yumuşak (Al) 0.33..0.40, orta (çelik) 0.40..0.45, sert (paslanmaz) 0.45..0.50 | oran | FIC (tek kaynak) |
| En küçük flanş boyu: 4 × t | oran | PL-DG, FIC |
| Mutlak en küçük flanş boyu: 3 × t | oran | FIC (tek kaynak) |
| Büküm boşluğu genişliği: ≥ 1 × t | oran | 3DS; FIC (t ya da 0.030 in, hangisi büyükse) |
| Büküm boşluğu genişliği: ≥ 0.5 × t | oran | SCS (tek kaynak) |
| Büküm boşluğu derinliği: ≥ 1.5 × t | oran | FIC (tek kaynak; SCS R + t + 0.020 in veriyor) |
| Kıvırma (hem): iç çap = 1 × t, geri dönüş boyu 6 × t | oran | PL-DG (tek kaynak) |

## Kontrol listesi

- [ ] Parçada tek sac kalınlığı ve imalatçının standart iç yarıçapı mı kullanıldı?
- [ ] İç büküm yarıçapı malzemenin en küçük değerinden küçük değil mi?
- [ ] Her flanş en küçük flanş boyundan uzun mu?
- [ ] Kenara ya da başka flanşa yakın bükümlerde büküm boşluğu var mı, ölçüsü tabloya uyuyor mu?
- [ ] K-faktörünün kaynağı (imalatçı tablosu ya da kart başlangıç değeri) belli mi?
- [ ] Açınım hatasız oluşuyor mu, düz desende kesişen ya da üst üste binen bölge yok mu?
- [ ] Malzeme, kalınlık ve hadde yönü teknik resimde yazılı mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Sac kalınlığını iki karşı yüz arası mesafeyle birkaç noktada ölç; her yerde aynı olmalı.
2. Her bükümün iç silindirik yüzünü seç, topoloji sorgusundan yarıçapı oku ve kalınlığa oranını hesapla.
3. Flanş boyunu büküm dış yüzünün bittiği yerden flanş ucuna kadar ölç ve kalınlığa oranını yaz.
4. Programın sac unsurundaki K-faktörünü oku ve raporda kaynağıyla yaz.
5. Açınımı oluştur, düz desenin sınır kutusunu ölç. Tek bir büküm için açınım boyunu elle hesapla:
   büküm payı = açı (radyan) × (R + K × t); iki düz boy ile büküm payının toplamını ölçülen boyla karşılaştır.
   Programın açınımda bu bağıntıyı mı yoksa büküm tablosu ya da büküm düşümü mü kullandığını programın
   yardım belgesinden kontrol et ve raporda yaz.
6. Büküm boşluklarının genişliğini ve derinliğini düz desende ölç.

## Kaynaklar

- PL-DG: Protolabs, sac metal tasarım kılavuzu:
  https://www.protolabs.com/services/sheet-metal-fabrication/design-guidelines/
- PL-BR: Protolabs, sac büküm yarıçapı temelleri:
  https://protolabs.com/resources/design-tips/the-basics-of-bend-radii-in-sheet-metal
- 3DS: Dassault Systèmes, sac bükümün temelleri: https://www.3ds.com/make/solutions/blog/bending-sheet-metals-basics
- FIC: Fictiv, sac metal şartnamesi: https://blog.fictiv.com/specifications/sheet-metal
- SCS: SendCutSend, sac ve plastik büküm kılavuzu:
  https://sendcutsend.com/blog/the-ultimate-guide-to-sheet-metal-plastic-bending/
- Kesin büküm yarıçapı, K-faktörü ve flanş boyu için parçayı yapacak imalatçının büküm tablosu esas alınır.

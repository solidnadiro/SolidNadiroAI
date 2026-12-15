---
id: cams
title: Cams · Kamlar
domain: mechanisms
summary: Cam and follower types, motion laws, pressure angle limits, base circle sizing and undercutting of the cam profile.
when_to_use: Designing a cam profile or a follower, choosing a motion law or sizing the base circle.
keywords: [cam, follower, pressure angle, base circle, cycloidal motion, kam, izleyici, basınç açısı, temel daire, sikloidal hareket]
status: draft
confidence: medium
sources: [https://online.flippingbook.com/view/954046886/1035/, https://mechanical-design-handbook.blogspot.com/2007/12/cam-design.html, https://blog.metu.edu.tr/eresmech/?p=2312, https://www.roymech.co.uk/Useful_Tables/Cams_Springs/Cams.html]
updated: 2026-12-09
---

# Kamlar

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Kam ve izleyici türünü, hareket kanununu ve kam boyutunu (temel daire) basınç açısı ve profil eğrilik
yarıçapı sınırlarına göre seçmek.

## Özet

Kam, dönerken profiliyle bir izleyiciyi (öteleme yapan ya da salınan) belli bir yer değiştirme kanununa göre
hareket ettirir. İzleyici türleri: bıçak uçlu, düz tabanlı, makaralı ve küresel uçlu; izleyici kam eksenine göre
eksenli ya da kaçık olabilir (RM). Temel daire, kam ekseni merkezli ve profile teğet en küçük dairedir (RM).

Basınç açısı, izleyiciye gelen kuvvetin doğrultusu ile izleyicinin hareket doğrultusu arasındaki açıdır.
Büyük basınç açısı öteleme yapan izleyiciyi kılavuzunda sıkıştırabilir. Basınç açısını küçültmenin yolu temel
daireyi büyütmektir.

Hareket kanunu ivme ve sarsıntıyı belirler: ivmesi ani değişen kanunlar hızlı makinede titreşim ve gürültü
yapar, sikloidal hareket ivmede ani değişim içermez ve yüksek hızda yaygındır (MDH).

## Temel kurallar

- En büyük basınç açısını izleyici türüne göre sınırla (Sayılar tablosu). Sınırlar ihtiyatlıdır, çoğu durumda
  artırılabilir (MH).
- Temel daire yarıçapı en büyük basınç açısından çözülür: tan α_max = (ds/dθ)_max / (H/2 + r_r + r_b)
  (METU-C; H strok, r_r makara yarıçapı, r_b temel daire yarıçapı). Simetrik eğrilerde en büyük basınç açısı
  yükselişin ortasında oluşur (METU-C).
- Alt kesilme (profilin bozulması): profil eğrilik yarıçapı makara yarıçapından küçük olursa (ρ < r_r) oluşur;
  çözüm temel daireyi büyütmek ya da makarayı küçültmektir (METU-C).
- İç bükey bölümü frezeyle ya da taşla işlenecek kamda takım yarıçapı R_c = ρ_min + r_f bağıntısıyla seçilir
  (MDH); en küçük eğrilik yarıçapı olabildiğince büyük tutulur.
- Hızlı makinede ivmesi sürekli kanun (sikloidal ya da polinom) seçilir; sabit hız ve parabolik kanun orta hızla
  sınırlı tutulur (MDH).
- İzleyicinin kamla temasta kalması yay ya da kanallı (pozitif tahrikli) kamla sağlanır.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: MH = Machinery's Handbook 31. baskı s. 2372,
MDH = Mechanical Design Handbook blogu kam tasarımı, METU-C = ODTÜ mekanizma blogu kam boyutu belirleme,
RM = Roymech kam sayfası (tam URL'ler Kaynaklar bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| En büyük basınç açısı, öteleme yapan izleyici: 30 ve altı | ° | MH, MDH |
| En büyük basınç açısı, salınan izleyici: 45 ve altı | ° | MH, MDH |
| En büyük basınç açısı, kam hızı 30 dev/dk altında: 45 ve altı | ° | METU-C (tek kaynak) |
| En büyük basınç açısı, kam hızı 30 dev/dk üstünde: 30 ve altı | ° | METU-C (tek kaynak) |
| Parabolik (sabit ivmeli) harekette dinamik kuvvet katsayısı: yaklaşık 2.0 | oran | MDH (tek kaynak) |
| Sikloidal harekette dinamik kuvvet katsayısı: 1.05 | oran | MDH (tek kaynak) |
| Sikloidal hareket hız katsayısı C_v: 2 | oran | METU-C (tek kaynak) |

Not: Hareket kanunlarının (basit harmonik, 3-4-5 polinom) ivme ve sarsıntı katsayıları için açılabilen bir
kaynak bulunamadı (bir üniversite PDF'i sertifika hatası verdi); karta konmadı.

## Kontrol listesi

- [ ] İzleyici türü (öteleme, salınım; bıçak, düz, makara) belli mi?
- [ ] Hareket kanunu hıza uygun mu (hızlı makinede ivmesi sürekli kanun)?
- [ ] En büyük basınç açısı izleyici türü ve hız için sınırın altında mı?
- [ ] Temel daire yarıçapı basınç açısı sınırından hesaplandı mı?
- [ ] Profil eğrilik yarıçapı her yerde makara yarıçapından büyük mü (alt kesilme yok)?
- [ ] İzleyicinin kamla teması yay ya da kanalla sağlanıyor mu?
- [ ] İç bükey bölümler seçilen takımla işlenebilir mi?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Kam dönme ekseninden profile en küçük mesafeyi ölç; bu temel daire yarıçapıdır. Tasarım değeriyle karşılaştır.
2. Kamı eşit açı adımlarıyla döndür (ör. 36 ya da daha çok adım); her adımda izleyicinin yer değiştirmesini
   sabit bir referanstan ölç ve hedef yer değiştirme tablosuyla karşılaştır, en büyük farkı yaz.
3. Her adımda temas noktasında profil normali ile izleyici hareket doğrultusu arasındaki açıyı ölç (basınç
   açısı); en büyük değeri ve kam açısını yaz.
4. Profil eğrisinin en küçük eğrilik yarıçapını programın eğrilik sorgusuyla oku; makara yarıçapıyla karşılaştır.
5. Hareket boyunca makara, izleyici gövdesi ve kam arasında girişim kontrolü yap; çakışma hacmi sıfır olmalı.
6. Eğrilik sorgusu ya da açı ölçümü yapılamıyorsa satırı ÖLÇÜLEMEDİ diye yaz ve nedenini söyle.

## Kaynaklar

- MH: Machinery's Handbook, 31. baskı, s. 2372 (çevrimiçi önizleme):
  https://online.flippingbook.com/view/954046886/1035/
- MDH: Mechanical Design Handbook, "Cam design": https://mechanical-design-handbook.blogspot.com/2007/12/cam-design.html
- METU-C: ODTÜ mekanizma blogu, "8.4 Cam Size Determination": https://blog.metu.edu.tr/eresmech/?p=2312
- RM: Roymech, "Cams" (terimler ve izleyici türleri): https://www.roymech.co.uk/Useful_Tables/Cams_Springs/Cams.html

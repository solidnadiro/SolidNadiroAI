---
id: gears
title: Gears · Dişliler
domain: mechanisms
summary: Involute spur gear geometry, standard modules and pressure angle, undercut limits and the efficiency of common gear types.
when_to_use: Designing or selecting a gear pair or a gear train, or modelling gear teeth and centre distances.
keywords: [gear, module, pressure angle, undercut, involute, dişli, modül, dişli çark, basınç açısı, alt kesilme, evolvent]
status: draft
confidence: medium
sources: [https://khkgears.net/new/gear_knowledge/gear_technical_reference/involute_gear_profile.html, https://khkgears.net/new/gear_knowledge/gear_technical_reference/gear_types_terminology.html, https://www.tec-science.com/mechanical-power-transmission/involute-gear/undercut/, https://bdgears.com/?p=1980]
updated: 2026-12-09
---

# Dişliler

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Evolvent düz dişli çiftinin temel geometrisini (modül, basınç açısı, diş yüksekliği, alt kesilme)
seçmek ve dişli türleri arasında verime göre karar vermek.

## Özet

Metrik dişlide diş büyüklüğü modülle (m, mm) verilir. Bölüm dairesi çapı d = m · z (z diş sayısı). Birbiriyle
çalışan iki dişlinin modülü ve basınç açısı aynı olmalıdır. Diş başı yüksekliği, diş dibi yüksekliği ve tepe
boşluğu modülün katı olarak tanımlanır.

Az dişli pinyonda kesici takım diş dibini oyar (alt kesilme); bu, dişi zayıflatır ve kavrama oranını düşürür.
Diş sayısı alt sınırın altına inecekse profil kaydırma (pozitif düzeltme) kullanılır.

Paralel eksenli düz ve helis dişliler en verimli türdür; sonsuz vida dişlileri tek kademede büyük oran verir
ama verimleri çok daha geniş bir aralıkta ve düşüktür.

## Temel kurallar

- Modülü önce birinci seriden seç; ikinci seri yalnız gerektiğinde, 6.5 modülü mümkünse hiç kullanılmaz (KHK-P).
- Basınç açısı genelde 20°; 14.5° ve 17.5° yalnız özel uygulamalarda (KHK-P).
- Standart diş: diş başı 1.00 m, diş dibi 1.25 m, toplam diş yüksekliği 2.25 m, tepe boşluğu 0.25 m (KHK-P).
- Bölüm dairesi çapı d = m · z; profil kaydırmasız çiftte eksenler arası mesafe a = m · (z1 + z2) / 2.
- Alt kesilmesiz en az diş sayısı formülü z_min = 2 / sin²(α) (TS); 20° için sonuç Sayılar tablosunda.
- Alıştırma kavrama oranı en az 1 tutulmalı (KHK-P); oran 1'in altına düşerse kavrama kesintiye uğrar.
- Dişli kataloğundan hazır dişli alınacaksa modül, diş sayısı, basınç açısı ve profil kaydırma katsayısı
  katalogdan okunur; bu kart onun yerine geçmez.
- Verim kaybı yatak ve yağ kayıplarını içermez (KHK-T); toplam verim için ayrıca hesaplanır.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: KHK-P = KHK evolvent profil sayfası, KHK-T = KHK
dişli türleri sayfası, TS = tec-science alt kesilme sayfası, BD = bdgears modül yazısı (tam URL'ler Kaynaklar
bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| Standart basınç açısı: 20 | ° | KHK-P |
| Özel uygulama basınç açıları: 14.5 ve 17.5 | ° | KHK-P (tek kaynak) |
| Diş başı yüksekliği: 1.00 × modül | oran | KHK-P, TS (referans profilde diş başı çizgisi orta çizgiden m kadar uzakta) |
| Diş dibi yüksekliği: 1.25 × modül | oran | KHK-P (tek kaynak) |
| Toplam diş yüksekliği: 2.25 × modül | oran | KHK-P (tek kaynak) |
| Tepe boşluğu: 0.25 × modül | oran | KHK-P (tek kaynak) |
| Alt kesilmesiz en az diş sayısı, 20°, profil kaydırmasız: 17 | diş | KHK-P, TS |
| Uygulamada kabul edilen en az diş sayısı, 20°: 14 | diş | TS (tek kaynak) |
| Alın kavrama oranı alt sınırı: 1 | oran | KHK-P (tek kaynak) |
| Modül birinci seri (1..10 arası): 1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10 | mm | BD (tek kaynak) |
| Kaçınılacak modül (ikinci seri): 6.5 | mm | KHK-P, BD |
| Düz ve helis dişli verimi: 98.0..99.5 | % | KHK-T (tek kaynak) |
| Konik dişli verimi: 98.0..99.0 | % | KHK-T (tek kaynak) |
| Helis çapraz (vida) dişli verimi: 70.0..95.0 | % | KHK-T (tek kaynak) |
| Sonsuz vida dişlisi verimi: 30.0..90.0 | % | KHK-T (tek kaynak) |

Not: KHK sayfasındaki modül tablosu görsel olduğu için okunamadı; birinci seri değerleri yalnız BD'den alındı.
KHK yalnız "birinci seriyi kullan, 6.5'ten kaçın" kuralını yazıyla veriyor. Profil kaydırmada en küçük
kaydırma katsayısı formülü kaynakta görsel olduğu için karta konmadı.

## Kontrol listesi

- [ ] Çalışan iki dişlinin modülü ve basınç açısı aynı mı?
- [ ] Modül birinci seriden mi seçildi?
- [ ] Pinyon diş sayısı alt kesilme sınırının üstünde mi; değilse profil kaydırma tanımlandı mı?
- [ ] Eksenler arası mesafe modül ve diş sayılarından hesaplandı mı, profil kaydırma varsa düzeltildi mi?
- [ ] Kavrama oranı en az 1 mi?
- [ ] Dişli türü verim ihtiyacına uygun mu (sonsuz vida düşük verimlidir)?
- [ ] Hazır dişli kullanılıyorsa ölçüler üretici kataloğundan mı alındı?
- [ ] Teknik resimde modül, diş sayısı, basınç açısı ve profil kaydırma katsayısı dişli tablosunda yazılı mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Her dişlinin dönme eksenini (delik ya da mil silindiri) topoloji sorgusuyla bul; iki eksen arasındaki
   mesafeyi ölç ve m · (z1 + z2) / 2 ile karşılaştır, hesabı raporda göster.
2. İki eksenin paralel olduğunu eksenler arası açı ölçümüyle kontrol et (düz ve helis dişli için 0°).
3. Diş başı dairesi çapını sınır kutusundan ya da diş uçlarına teğet daireden ölç; m · (z + 2) ile karşılaştır.
4. Dişliyi ölçülen diş sayısına göre bir diş adımı kadar döndürerek birkaç konumda girişim (çakışma hacmi)
   kontrolü yap; çakışma hacmi sıfır olmalı, sıfır değilse değeri yaz.
5. Basitleştirilmiş (dişsiz silindir) model kullanılıyorsa bunu raporda söyle; o modelde diş girişimi ölçülemez.

## Kaynaklar

- KHK-P: KHK Gears, "Involute Gear Profile":
  https://khkgears.net/new/gear_knowledge/gear_technical_reference/involute_gear_profile.html
- KHK-T: KHK Gears, "Gear Types and Terminology":
  https://khkgears.net/new/gear_knowledge/gear_technical_reference/gear_types_terminology.html
- TS: tec-science, "Undercut" (evolvent dişli): https://www.tec-science.com/mechanical-power-transmission/involute-gear/undercut/
- BD: bdgears, "A Brief Introduction To The Module Of Gears": https://bdgears.com/?p=1980
- Resmi modül serisi için ISO 54 esas alınır (standardın metni bu oturumda okunamadı).

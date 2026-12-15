---
id: mechanisms-overview
title: Mechanisms overview · Mekanizmalara genel bakış
domain: mechanisms
summary: Common motion conversion mechanisms (gears, belts, screws, linkages, cams), what each converts and how to choose between them.
when_to_use: Starting a design that must move and choosing a mechanism type before opening the detailed mechanism card.
keywords: [mechanism, motion, transmission, efficiency, mekanizma, hareket, güç aktarımı, verim, hareket dönüşümü]
status: draft
confidence: medium
sources: [https://khkgears.net/new/gear_knowledge/gear_technical_reference/gear_types_terminology.html, https://www.roymech.co.uk/Useful_Tables/Drive/Timing_Belts.html, https://reliamag.com/topics/guides/v-belt-energy-loss-doe-numbers, https://www.roton.com/products/trapezoidal-lead-screws-nuts/general-information/, https://roton.com/screw-university/screw-actions/screw-backdriving-efficiency, https://www.roymech.co.uk/Useful_Tables/Cams_Springs/Power_Screws.html, https://courses.ideate.cmu.edu/16-223/f2021/text/reference/timing-belts.html]
updated: 2026-12-09
---

# Mekanizmalara genel bakış

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Hareket etmesi gereken bir tasarımın başında hangi mekanizma türünün kullanılacağına karar vermek ve
ilgili ayrıntı kartına yönlendirmek.

## Özet

Mekanizmalar hareketi dönüştürür ya da aktarır. Seçim önce hareketin türüyle yapılır:

| Giriş | Çıkış | Aday mekanizmalar | Ayrıntı kartı |
|---|---|---|---|
| dönme | dönme (oran değişir, eksenler yakın) | dişli çifti, dişli dizisi | [gears.md](gears.md) |
| dönme | dönme (eksenler uzak) | dişli kayış, V kayış | [belts-and-pulleys.md](belts-and-pulleys.md) |
| dönme | doğrusal (konumlama) | trapez vida, bilyalı vida, dişli kayış | [lead-screws.md](lead-screws.md) |
| dönme | salınım ya da gidip gelme | dört çubuk, krank biyel | [linkages.md](linkages.md) |
| dönme | belirli bir yer değiştirme kanunu | kam ve izleyici | [cams.md](cams.md) |

Hareket aralığı, girişim ve serbestlik derecesi kontrolü için:
[kinematics-and-motion-analysis.md](kinematics-and-motion-analysis.md).

## Temel kurallar

- Önce gereksinimleri yaz: giriş ve çıkış hareketi, oran, strok ya da açı, hız, yük, hassasiyet, geri tepme
  (boşluk) toleransı, yükü tahrik kesildiğinde tutma ihtiyacı, gürültü.
- Sabit oran ve kaymasız hareket gerekiyorsa dişli ya da dişli kayış seç; V kayış kayabilir ve verimi zamanla
  düşer (RL).
- Yük tahrik kesildiğinde yerinde kalmalıysa kendini kilitleyen kayar vida düşün; bilyalı vida ve verimli dişli
  çifti geri sürülebilir, fren gerekir. Kendini kilitlemeye kesin güvenilmez (RM-P).
- Tek kademede çok büyük oran gerekiyorsa sonsuz vida dişlisi düşünülür, ancak verimi düşük ve geniş aralıklıdır
  (KHK-T).
- Verim zinciri çarpılarak hesaplanır: toplam verim = her kademenin veriminin çarpımı; yatak kayıpları ayrıca
  eklenir (KHK-T verimlerin yatak ve yağ kaybını içermediğini belirtir).
- Seçilen türün ayrıntı kartını aç ve sayıları yalnız oradan ya da bu kartın tablosundan al.

## Sayılar

Her satırda birim ve kaynak zorunlu. Bu tablo türler arası karşılaştırma içindir; ayrıntı ilgili kartta.
Kaynak kısaltmaları: KHK-T = KHK dişli türleri, RM-T = Roymech timing belts, RL = Reliamag DOE verim sayıları,
RT = Roton trapez vida genel bilgi, RB = Roton verim ve geri sürme, RM-P = Roymech power screws, CMU = Carnegie
Mellon timing belt rehberi (tam URL'ler Kaynaklar bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| Düz ve helis dişli verimi: 98.0..99.5 | % | KHK-T (tek kaynak) |
| Konik dişli verimi: 98.0..99.0 | % | KHK-T (tek kaynak) |
| Sonsuz vida dişlisi verimi: 30.0..90.0 | % | KHK-T (tek kaynak) |
| Senkron (dişli) kayış verimi: yaklaşık 98 | % | RM-T, RL |
| V kayış verimi, takıldığı anda: 95..98 | % | RL (tek kaynak) |
| Bilyalı vida verimi: 90'ın üstü | % | RM-P, RB |
| Trapez vida verimi: 20..40 | % | RT (tek kaynak) |
| Tek kademe kayış redüksiyonu, tipik: 1:1..1:6 | oran | CMU (tek kaynak) |

## Kontrol listesi

- [ ] Giriş ve çıkış hareketinin türü (dönme, doğrusal, salınım) yazıldı mı?
- [ ] Oran, strok ya da açı, hız ve yük sayıyla belli mi?
- [ ] Kaymasız ve sabit oran gerekiyor mu; seçilen tür bunu sağlıyor mu?
- [ ] Tahrik kesilince yükün tutulması gerekiyor mu; gerekiyorsa çözüm (kendini kilitleme, fren) belli mi?
- [ ] Toplam verim kademelerin çarpımıyla hesaplandı mı?
- [ ] Seçilen türün ayrıntı kartı açılıp kontrol listesi uygulandı mı?
- [ ] Hareket aralığı ve girişim kinematik kartına göre kontrol edildi mi?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Giriş ve çıkış uzuvlarının eksenlerini topoloji sorgusuyla bul; eksenler arası mesafe ve açıyı ölçüp
   seçilen mekanizmanın gerektirdiği geometriyle karşılaştır (paralel, kesişen, dik).
2. Giriş uzvunu bilinen bir miktar (ör. bir tur ya da belli bir açı) sür ve çıkışın yer değiştirmesini ölç;
   ölçülen oran = çıkış / giriş. Hedef oranla karşılaştır, hesabı göster.
3. Hareket aralığının iki ucunda ve arada eşit adımlarla girişim (çakışma hacmi) kontrolü yap.
4. Ayrıntı kartındaki "CAD'de doğrula" adımlarını uygula; bu kart yalnız tür seçimi içindir.

## Kaynaklar

- KHK-T: KHK Gears, "Gear Types and Terminology":
  https://khkgears.net/new/gear_knowledge/gear_technical_reference/gear_types_terminology.html
- RM-T: Roymech, "Timing Belts": https://www.roymech.co.uk/Useful_Tables/Drive/Timing_Belts.html
- RL: Reliamag, "Do V-Belts Waste 5% of Motor Energy? Tracing the DOE Numbers":
  https://reliamag.com/topics/guides/v-belt-energy-loss-doe-numbers
- RT: Roton, "What are Trapezoidal Screws?":
  https://www.roton.com/products/trapezoidal-lead-screws-nuts/general-information/
- RB: Roton Screw University, "Efficiency and Backdriving":
  https://roton.com/screw-university/screw-actions/screw-backdriving-efficiency
- RM-P: Roymech, "Power Screws": https://www.roymech.co.uk/Useful_Tables/Cams_Springs/Power_Screws.html
- CMU: Carnegie Mellon IDeATe, "Timing Belt Guide":
  https://courses.ideate.cmu.edu/16-223/f2021/text/reference/timing-belts.html

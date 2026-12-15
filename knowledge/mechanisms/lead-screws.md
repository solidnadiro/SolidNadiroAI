---
id: lead-screws
title: Lead screws · Hareket vidaları
domain: mechanisms
summary: Trapezoidal, Acme and ball screws for linear motion, their thread forms, efficiency, friction and self-locking behaviour.
when_to_use: Converting rotation to linear motion with a screw, choosing a trapezoidal or ball screw, or checking whether a screw holds its load.
keywords: [lead screw, ball screw, trapezoidal thread, Acme, self-locking, hareket vidası, trapez vida, bilyalı vida, kendini kilitleme]
status: draft
confidence: medium
sources: [https://www.roton.com/products/trapezoidal-lead-screws-nuts/general-information/, https://roton.com/screw-university/screw-actions/screw-backdriving-efficiency, https://www.roymech.co.uk/Useful_Tables/Cams_Springs/Power_Screws.html, https://en.wikipedia.org/wiki/Leadscrew, https://en.wikipedia.org/wiki/Trapezoidal_thread_form, https://www.igus.com/lead-screws/trapezoidal-screw-thread, https://amesweb.info/Screws/trapezoidal-thread-chart.aspx]
updated: 2026-12-09
---

# Hareket vidaları

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Dönme hareketini vida ile doğrusal harekete çevirmek; trapez vida ile bilyalı vida arasında seçim
yapmak, verimi ve kendini kilitlemeyi kontrol etmek.

## Özet

Hareket vidası somunla birlikte dönmeyi doğrusal harekete çevirir. Kayar (trapez, Acme) vidada vida ile somun
arasında kayma sürtünmesi vardır; verim düşüktür ama çoğu zaman kendini kilitler. Bilyalı vidada bilyalar
yuvarlanır; verim yüksektir, buna karşılık yük vidayı geri çevirebilir (geri sürme), fren gerekir.

Hatve (adım) iki diş arası mesafedir; ilerleme (lead) bir turda somunun aldığı yoldur. Tek ağızlı vidada ikisi
eşittir, çok ağızlıda ilerleme = hatve × ağız sayısı. Metrik trapez vida "Tr çap × hatve" diye yazılır
(ör. Tr 14 × 3).

## Temel kurallar

- Doğrusal hız = ilerleme × devir; aynı motor için büyük ilerleme hızı artırır, itme kuvvetini düşürür.
- Kayar vida kendini, sürtünme katsayısı helis açısının tanjantından büyükse kilitler (WL). Bu kesin değildir:
  titreşim ve darbe etkin sürtünmeyi düşürüp vidanın geri dönmesine yol açabilir (WL). Yükü vidanın tutacağı
  varsayılmamalıdır (RM).
- Verim helis açısından en çok, sürtünme katsayısından ikinci derecede etkilenir; helis açısı büyüdükçe verim
  artar (RB). Verim gerçek helis açısı, diş açısı ve sürtünme katsayısıyla hesaplanmalıdır (RM).
- Helis açısı tan λ = ilerleme / (π × bölüm çapı) ile hesaplanır.
- Dikey eksende bilyalı vida kullanılıyorsa yükü tutacak fren ya da kendini kilitleyen motor gerekir.
- Trapez ve Acme vidalar birbirinin yerine takılmaz (diş açıları farklı, takım farklı) (RT).
- Kesin itme, tork ve kritik devir hesabı için vida üreticisinin kataloğu kullanılır.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: RT = Roton trapez vida genel bilgi, RB = Roton
verim ve geri sürme sayfası, RM = Roymech power screws, WL = Wikipedia Leadscrew, WT = Wikipedia Trapezoidal
thread form, IG = igus trapez vida sayfası, AW = AMES trapez diş tablosu (tam URL'ler Kaynaklar bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| Metrik trapez vida diş açısı (DIN 103): 30 | ° | WT, RT, IG |
| Acme vida diş açısı: 29 | ° | WT, WL (iki Wikipedia sayfası, tek kaynak) |
| Trapez vida verimi: 20..40 | % | RT (tek kaynak) |
| Plastik somunun bronza göre verim üstünlüğü: yaklaşık 10..20 | % | RT (tek kaynak) |
| Kayar vida, bronz somun, 8° helis açısı: ileri verim 45, geri verim -13 (kendini kilitler) | % | RB (tek kaynak) |
| Bilyalı vida verimi: 90'ın üstü | % | RM, RB (RB ileri 90, geri 80 kabul eder) |
| Trapez vidanın helis açısı: 5 ve altı (kendini kilitler) | ° | RT (tek kaynak) |
| Kendini kilitleme için kaba kural, trapez vida ilerlemesi: 5 ve altı | mm | IG (tek kaynak) |
| Sürtünme katsayısı, çelik vida bronz somun, kuru: 0.15..0.23 | oran | WL (tek kaynak) |
| Sürtünme katsayısı, çelik vida bronz somun, makine yağlı: 0.10..0.16 | oran | WL (tek kaynak) |
| Trapez vida çap ve hatve örnekleri: Tr8×1.5, Tr10×2, Tr12×3, Tr16×4, Tr20×4, Tr24×5 | mm | AW (tek kaynak) |
| Trapez vida Tr10×2 ve Tr14×3 | mm | AW, RT |

Not: AW tablosu her çap için birden çok hatve veriyor (ör. Tr16 için 2, 3, 4); tablodaki örnekler yaygın
kullanılan tek hatveyi göstermek içindir, "tercih edilen" anlamında değildir. ISO 2904 tercih sütunları bu
oturumda okunamadı.

## Kontrol listesi

- [ ] Hatve, ağız sayısı ve ilerleme ayrı ayrı belli mi?
- [ ] Doğrusal hız ve itme kuvveti ilerlemeye göre hesaplandı mı?
- [ ] Yükün kendiliğinden geri sürüp sürmeyeceği (kendini kilitleme) helis açısı ve sürtünmeyle kontrol edildi mi?
- [ ] Dikey eksende fren ya da tutma önlemi var mı?
- [ ] Trapez ya da Acme profili, somunla aynı mı?
- [ ] Somun malzemesi (bronz, plastik) ve yağlama belirlendi mi?
- [ ] Uzun vidada kritik devir ve burkulma için üretici hesabı yapıldı mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Vida ve somun silindirlerinin eksenlerini topoloji sorgusuyla bul; eş eksenli olduklarını eksenler arası
   mesafe ve açıyla kontrol et. Vida eksenini kılavuz rayların eksenine paralellik açısıyla karşılaştır.
2. Modelde diş varsa hatveyi iki komşu diş tepesi arasındaki eksenel mesafeden ölç. Diş kozmetikse
   (görsel) bunu raporda söyle; hatve ancak özellik parametresinden okunur, ölçüm sayılmaz.
3. Somunu (taşıyıcıyı) iki uç konuma getir ve somun yüzü ile sabit bir referans arasındaki mesafeyi ölç;
   strok = iki ölçümün farkı. Her uçta somunun yatak ve uç parçalarla girişimini kontrol et.
4. Hareket etüdünde vidaya bir tur döndürme ver ve somunun eksenel yer değiştirmesini ölç; ilerlemeye eşit olmalı.
5. Helis açısını ölçülen ilerleme ve bölüm çapından hesapla; hesabı raporda göster.

## Kaynaklar

- RT: Roton, "What are Trapezoidal Screws?":
  https://www.roton.com/products/trapezoidal-lead-screws-nuts/general-information/
- RB: Roton Screw University, "Efficiency and Backdriving":
  https://roton.com/screw-university/screw-actions/screw-backdriving-efficiency
- RM: Roymech, "Power Screws": https://www.roymech.co.uk/Useful_Tables/Cams_Springs/Power_Screws.html
- WL: Wikipedia, "Leadscrew": https://en.wikipedia.org/wiki/Leadscrew
- WT: Wikipedia, "Trapezoidal thread form": https://en.wikipedia.org/wiki/Trapezoidal_thread_form
- IG: igus, "Trapezoidal screw thread": https://www.igus.com/lead-screws/trapezoidal-screw-thread
- AW: AMES, "Trapezoidal Thread Chart": https://amesweb.info/Screws/trapezoidal-thread-chart.aspx
- Resmi ölçüler için ISO 2904 ve DIN 103 esas alınır.

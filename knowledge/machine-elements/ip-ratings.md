---
id: ip-ratings
title: IP ratings · IP koruma sınıfları
domain: machine-elements
summary: Scope of ingress protection codes, the meaning of each digit and the test each digit stands for.
when_to_use: An enclosure must meet a water or dust protection level or an IP code must be read or specified.
keywords: [IP rating, IP code, ingress protection, IEC 60529, enclosure, IP sınıfı, su geçirmezlik, toz geçirmezlik, koruma sınıfı]
status: draft
confidence: medium
sources: [https://en.wikipedia.org/wiki/IP_code, https://tameson.com/pages/ip-rating-chart-definitions]
updated: 2026-12-09
---

# IP koruma sınıfları

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: IP kodunun iki rakamını okumak ve bir kutunun hangi teste dayanması gerektiğini bilmek.

## Özet

IP kodu (IEC 60529) iki rakamdan oluşur. Birinci rakam katı cisimlere ve toza karşı korumayı, ikinci rakam suya
karşı korumayı verir. Bir rakam test edilmemişse yerine "X" yazılır (ör. ikinci rakamı verilmiş, birinci rakamı
test edilmemiş kod). Her rakam belirli bir test yöntemine karşılık gelir; kod bir malzeme özelliği değil,
bitmiş ürünün geçtiği testtir.

Yüksek basınçlı ve sıcak su jetinin "K" ekli sınıfları IEC 60529'da değil, karayolu araçları için ISO 20653 ve
DIN 40050 tarafında tanımlıdır.

## Temel kurallar

- İhtiyacı iki rakam olarak ayrı ayrı yaz: toz ve dokunma koruması bir, su koruması bir başka gereksinimdir.
- Su rakamları jet sınıflarından sonra birbirini kapsamaz: daldırma testini geçen ürün jet testini geçmiş
  sayılmaz. Hem jete hem daldırmaya dayanması gereken ürün için iki sınıf eğik çizgiyle birlikte yazılır (WP).
- Daldırma sınıfının derinlik ve süresi ikinci rakamın en üst seviyesinde üretici ile kullanıcı arasında
  kararlaştırılır; belgede derinliği ve süreyi açıkça yaz.
- Kutu tasarımında sızdırmazlığı conta kanalı, vida aralığı, kablo rakoru ve havalandırma elemanı belirler;
  O-ring kanalı için `knowledge/machine-elements/seals-and-gaskets.md` kartına bak.
- IP sınıfı ancak test ile kanıtlanır. CAD modeli sınıfı kanıtlamaz; yalnız conta sıkıştırmasının ve açıklık
  ölçülerinin tasarım hedefini tuttuğunu gösterir.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: WP = Wikipedia "IP code", TA = Tameson IP sınıfı
tablosu (tam URL'ler Kaynaklar bölümünde). "(tek kaynak)" işaretli satırlar ikinci kaynakla doğrulanmadı.

| Değer | Birim | Kaynak |
|---|---|---|
| Birinci rakam 1: cisim çapı 50 üstü | mm | WP, TA |
| Birinci rakam 2: cisim çapı 12.5 ve üstü (parmak) | mm | WP, TA |
| Birinci rakam 3: cisim çapı 2.5 ve üstü (alet, kalın tel) | mm | WP, TA |
| Birinci rakam 4: cisim çapı 1 ve üstü (ince tel, vida) | mm | WP, TA |
| Birinci rakam 5: toza karşı korumalı; 6: toz geçirmez | sınıf | WP, TA |
| İkinci rakam 2: kutu en çok 15 eğik iken damlayan su | derece | WP, TA |
| İkinci rakam 3: düşeyden en çok 60 püskürtme | derece | WP, TA |
| İkinci rakam 5: jet nozulu çapı 6.3, debi 12.5, mesafe 3 | mm, L/dk, m | WP, TA |
| İkinci rakam 5: test süresi en az 3 | dk | WP |
| İkinci rakam 5: test süresi en az 15 | dk | TA |
| İkinci rakam 6: jet nozulu çapı 12.5, debi 100, basınç 100, mesafe 3, süre en az 3 | mm, L/dk, kPa, m, dk | WP, TA |
| İkinci rakam 7: daldırma derinliği 1, süre 30 | m, dk | WP, TA |
| İkinci rakam 7: üst nokta yüzeyin en az 150 altında | mm | WP; TA 15 cm |
| İkinci rakam 8: daldırma en az 1, derinlik ve süre üretici ile kararlaştırılır | m | WP, TA |
| İkinci rakam 9: su sıcaklığı 80, basınç 8..10, debi 14..16 | °C, MPa, L/dk | WP (tek kaynak) |

Not: İkinci rakam 5 için test süresi iki kaynakta farklı okundu; ikisi ayrı satırda. Resmi değer için IEC 60529
esas alınır.

## Kontrol listesi

- [ ] Toz ve su gereksinimi ayrı ayrı yazıldı mı (iki rakam)?
- [ ] Jet ve daldırma birlikte gerekiyorsa iki sınıf birlikte istendi mi?
- [ ] Daldırma sınıfında derinlik ve süre belgeye yazıldı mı?
- [ ] Bütün açıklıklar (kapak, kablo girişi, düğme, havalandırma) listelendi ve her biri için sızdırmazlık
      çözümü var mı?
- [ ] Dokunma koruması için en büyük açıklık birinci rakamın cisim çapından küçük mü?
- [ ] Ürünün test edileceği yöntem ve laboratuvar belli mi?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Kutudaki bütün açıklıkları (delik, yarık, kapak aralığı) listele; her birinde en büyük açıklığı ölç: dairesel
   delikte silindir yarıçapı çarpı iki, yarıkta iki yan yüz arası mesafe.
2. Her açıklığın ölçüsünü birinci rakamın cisim çapıyla karşılaştır; açıklık cisim çapından küçük olmalı.
3. Kapalı montajda kapak ile gövde arasındaki aralığı conta boyunca birkaç kesitte iki yüz arası mesafe olarak
   ölç; conta kanalı kartındaki sıkıştırma hesabını bu ölçülerle yap.
4. Montajda conta, kapak ve gövde arasında girişim hacmini ve vida konumlarını ölç; conta hattı boyunca vida
   aralığını iki vida ekseni arası mesafe olarak yaz.
5. Raporda modelin IP sınıfını kanıtlamadığını, yalnız tasarım ölçülerini doğruladığını belirt.

## Kaynaklar

- WP: Wikipedia, "IP code": https://en.wikipedia.org/wiki/IP_code
- TA: Tameson, "IP rating chart and definitions": https://tameson.com/pages/ip-rating-chart-definitions
- Resmi tanımlar için IEC 60529 (ve K ekli sınıflar için ISO 20653) esas alınır.

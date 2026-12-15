---
id: thermal-management
title: Thermal management · Isı yönetimi
domain: enclosures
summary: Scope of cooling by conduction, vents, heat sinks and fans, and first estimates of enclosure temperature rise and airflow.
when_to_use: A device generates heat inside an enclosure, or vents, fan airflow or heat sink fin spacing must be sized.
keywords: [thermal, heat sink, ventilation, fan, airflow, fin spacing, ısı yönetimi, soğutma, havalandırma, fan, soğutucu, kanatçık aralığı]
status: draft
confidence: medium
sources: [https://support.automationdirect.com/notes/enclosure_environment.html, https://www.machinedesign.com/automation-iiot/cables-connectors-enclosures/article/21834244/sizing-fans-for-electrical-enclosures, https://www.electronicdesign.com/content/article/21186303/optimize-fin-spacing-how-close-is-too-close, https://users.metu.edu.tr/itari/TariMehrtashIJHMT2012.pdf, https://www.accu-tech.com/hs-fs/hub/54495/file-17645763-pdf/docs/cooling_enclosures_101_4-16-12.pdf]
updated: 2026-12-09
---

# Isı yönetimi

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Kutu içindeki ısı yükü için ilk sıcaklık artışı ve hava debisi tahminini yapmak, havalandırma
açıklıklarını ve soğutucu kanatçık aralığını boyutlandırmak.

## Özet

Isı kutudan üç yolla atılır: kapalı kutuda duvardan iletim ve dış yüzeyden doğal taşınım ve ışınım; açıklıklı
kutuda doğal hava akışı (baca etkisi); fanla zorlanmış hava akışı. Kapalı kutuda sıcaklık artışı ısı yükü
bölü dış yüzey alanıyla, fanlı kutuda ısı yükü bölü hava debisiyle ölçeklenir.

Soğutucuda kanatçık aralığı bir eniyileme sorusudur: aralık çok darsa hava kanatçıklar arasından geçemez, çok
genişse yüzey azalır. Doğal taşınımda en iyi aralık soğutucu boyu ve sıcaklık farkına bağlıdır; zorlanmış
taşınımda aynı ısı için daha küçük soğutucu yeterlidir.

## Temel kurallar

- Önce ısı yükünü (W) ve izin verilen iç sıcaklık artışını yaz. Bunlar olmadan açıklık ya da fan seçilmez.
- Kapalı kutuda dış yüzey alanını ölç ve Sayılar tablosundaki ilk tahmin formülünü kullan; sonuç birimine
  (°F) dikkat et.
- Doğal havalandırmada giriş açıklığı altta, çıkış açıklığı üstte ve mümkün olduğunca uzak olsun; hava kısa
  yoldan dönmesin (kısa devre akış).
- Giriş ve çıkış alanı oranı için kaynaklar farklı değer veriyor (eşit ya da çıkış daha büyük); ikisini de
  Sayılar tablosunda gör.
- Fanlı kutuda gereken debiyi ısı yükü ve sıcaklık artışından hesapla; filtre ve ızgara direnci debiyi düşürür,
  seçimi yüksek tarafta yap. Kaynaklardan biri fanın kutuyu basınçlandıracak şekilde üflemesini öneriyor.
- Soğutucuda kanatçıkları dikey yönde, hava akışına paralel diz. Kanatçık aralığını soğutucu boyuna göre seç.
- Havalandırma açıklığı IP ve EMC gereksinimiyle çatışır: açıklık boyu için `knowledge/enclosures/emc-basics.md`,
  koruma sınıfı için `knowledge/machine-elements/ip-ratings.md`.
- Isıl yalıtkan malzeme (plastik kutu) ile iletken malzeme (alüminyum) arasındaki seçim için
  `knowledge/materials/material-properties-table.md`.
- Bu kart ilk tahmin içindir; kesin sonuç ısıl analiz ya da ölçümle alınır.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: AD = AutomationDirect kutu ortamı notu, MD = Machine
Design fan boyutlandırma, EDF = Electronic Design kanatçık aralığı, METU = ODTÜ eğik kanatçıklı soğutucu makalesi, ACCU = Accu-Tech "Cooling Enclosures 101" (tam URL'ler Kaynaklar bölümünde). "(tek kaynak)"
işaretli satırlar ikinci kaynakla doğrulanmadı.

| Değer | Birim | Kaynak |
|---|---|---|
| Kapalı, soğutmasız kutu sıcaklık artışı: ΔT = 4.08 × (Q / A) + 1.1; Q ısı (W), A dış yüzey (ft²) | °F | AD (tek kaynak) |
| Fanlı kutu sıcaklık artışı: ΔT = 3.1 × Q / V; Q ısı (W), V fan debisi (cfm) | °F | AD (tek kaynak) |
| Fan debisi hesabında hava sabitleri: özgül ısı 0.240 Btu/(lb·°F), yoğunluk 0.07634 lb/ft³ (70 °F), 1 W = 3.415 Btu/h | birim satırda | MD (tek kaynak) |
| Kaba hava debisi tahmini: kW başına 125 cfm (25 derecelik artışa göre, belge °F kullanıyor) | cfm/kW | ACCU (tek kaynak) |
| Giriş açıklığı alanı çıkış açıklığına eşit olmalı | oran | AD |
| Çıkış açıklığı giriş açıklığının 1.5 katı; gereken alanın iki katını aç | oran | MD |
| Doğal taşınımda kanatçıklar arası boşluk çoğu durumda 12 ya da daha fazla | mm | EDF |
| Örnek: yaklaşık 127 boyunda soğutucu, kanatçık sıcaklık artışı 55.5 °C için en iyi boşluk yaklaşık 7.5 | mm | EDF (tek kaynak) |
| 250 boyunda dikey soğutucuda en iyi kanatçık aralığı yaklaşık 12 | mm | METU (tek kaynak) |
| Doğal taşınımlı soğutucu hacmi, eşdeğer zorlanmış taşınımlı soğutucunun 3..4 katı | oran | EDF (tek kaynak) |

Not: AD fan formülü ile MD hava sabitleri aynı fiziğe dayanır; MD sabitleriyle kurulan debi hesabı AD
katsayısına yakın çıkar (bu kontrol kartı yazanın hesabıdır, kaynakta yazılı değil). Giriş ve çıkış alanı
oranında AD ve MD çelişiyor; MD önerisi fan makalesinde geçiyor, doğal havalandırma için ayrıca doğrulanmadı.

## Kontrol listesi

- [ ] Toplam ısı yükü ve izin verilen iç sıcaklık artışı yazıldı mı?
- [ ] Kapalı kutu için dış yüzey alanı ölçüldü ve ilk tahmin yapıldı mı?
- [ ] Yetmiyorsa havalandırma açıklığı ya da fan seçildi mi?
- [ ] Giriş altta, çıkış üstte ve hava kısa yoldan dönmüyor mu?
- [ ] Fan debisi filtre ve ızgara kaybı düşünülerek yüksek tarafta mı seçildi?
- [ ] Soğutucu kanatçıkları hava akışına paralel ve aralıkları boya uygun mu?
- [ ] Açıklıklar IP ve EMC gereksinimleriyle uyumlu mu?
- [ ] Sıcak bileşenler hassas bileşenlerden ve plastik duvardan uzak mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

- Kutunun dış yüzey alanını programın alan aracıyla ölç (yalnız dış yüzleri seç); mm² değerini ft²'ye çevir
  ve formülde kullan, hesabı raporda göster.
- Giriş ve çıkış açıklıklarının toplam açık alanını açıklık yüzlerinin alanından ya da kesit alanından ölç;
  oranlarını yaz.
- Giriş ve çıkış açıklıklarının merkezleri arasındaki dikey mesafeyi ölç.
- Soğutucuda iki komşu kanatçığın karşılıklı yüzleri arasındaki mesafeyi ölç; soğutucu boyunu (hava akışı
  yönünde) ayrıca ölç ve tabloyla karşılaştır.
- Fan önünde ve arkasında engel olup olmadığını fan yüzünden en yakın parçaya mesafeyle ölç.

## Kaynaklar

- AD: AutomationDirect, "Enclosure environment" teknik notu:
  https://support.automationdirect.com/notes/enclosure_environment.html
- MD: Machine Design, "Sizing fans for electrical enclosures":
  https://www.machinedesign.com/automation-iiot/cables-connectors-enclosures/article/21834244/sizing-fans-for-electrical-enclosures
- EDF: Electronic Design, "Optimize Fin Spacing: How Close Is Too Close?":
  https://www.electronicdesign.com/content/article/21186303/optimize-fin-spacing-how-close-is-too-close
- METU: ODTÜ, "Natural convection heat transfer from inclined plate-fin heat sinks", IJHMT
  (yazar kabul kopyası): https://users.metu.edu.tr/itari/TariMehrtashIJHMT2012.pdf
- ACCU: Accu-Tech, "Cooling Enclosures 101":
  https://www.accu-tech.com/hs-fs/hub/54495/file-17645763-pdf/docs/cooling_enclosures_101_4-16-12.pdf
- Kutu üreticisinin ısı artışı tablosu ve fan üreticisinin debi ve basınç eğrisi esas alınır.

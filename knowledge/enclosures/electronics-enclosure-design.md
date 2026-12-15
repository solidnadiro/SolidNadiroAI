---
id: electronics-enclosure-design
title: Electronics enclosure design · Elektronik kutu tasarımı
domain: enclosures
summary: Scope of designing a housing around electronics, its wall thickness, internal clearances and links to sealing, mounting, cooling and shielding.
when_to_use: Designing a box or housing for a PCB or a device and setting its walls and internal clearances.
keywords: [enclosure, housing, electronics, wall thickness, clearance, elektronik kutu, muhafaza, et kalınlığı, iç boşluk]
status: draft
confidence: medium
sources: [https://www.pcbway.com/blog/PCB_Design_Layout/PCB_Enclosure_Design_Guide_Materials_IP_Ratings_and_DFM_Considerations_3349fb77.html, https://www.venture-mfg.com/pcb-enclosure-design/]
updated: 2026-12-09
---

# Elektronik kutu tasarımı

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Bir elektronik kartın etrafına kutu tasarlarken et kalınlığını ve iç boşlukları belirlemek, ayrıntılı
konular için doğru karta yönlendirmek.

## Özet

Elektronik kutu içten dışa tasarlanır: önce kart, konnektörler, en yüksek bileşen ve kablolar yerleştirilir,
sonra kartın çevresine montaj ve kablo boşluğu, en son et kalınlığı eklenir. Kutunun imalat yöntemi (enjeksiyon
plastik, sac metal, 3B baskı) et kalınlığını ve detay kurallarını belirler.

Bu kart üst düzey kontrol kartıdır. Ayrıntılar ayrı kartlardadır: kart montajı `pcb-mounting`, açıklıklar
`cable-and-connector-openings`, ısı `thermal-management`, ekranlama `emc-basics`.

## Temel kurallar

- Kartın dış hatları, montaj delikleri, konnektör konumları ve en yüksek bileşen yüksekliği kart tasarımından
  (ECAD dışa aktarımı ya da STEP) alınır; tahmin edilmez.
- Kart ile duvar arasında montaj boşluğu, en yüksek bileşen ile kapak arasında yükseklik boşluğu bırakılır;
  kablolar için ayrıca yer ayrılır (Sayılar). Kaynaklar kart ile duvar boşluğu için farklı değer veriyor.
- Et kalınlığı kutu boyunca düzgün tutulur. Enjeksiyon plastikte nervür, boss ve çıkma açısı kuralları için
  `knowledge/dfm-moulding/ribs-bosses-wall-thickness.md` ve `knowledge/dfm-moulding/draft-and-parting-lines.md`.
- Sac metal kutu için `knowledge/dfm-other/sheet-metal-design.md`, 3B baskı kutu için
  `knowledge/dfm-additive/fdm-dfm.md` ve `knowledge/dfm-additive/printed-tolerances-and-clearances.md`.
- Kapak bağlantısı: vida ve boss için `knowledge/fastening-joining/threaded-inserts-and-bosses.md`, tırnak için
  `knowledge/fastening-joining/snap-fits.md`.
- Su ve toz koruması isteniyorsa önce hedef IP sınıfını yaz (`knowledge/machine-elements/ip-ratings.md`), sonra
  conta yuvasını tasarla (`knowledge/machine-elements/seals-and-gaskets.md`).
- Kartın servis için sökülebilmesi, konnektörlere fiş takılıp çıkarılabilmesi ve montaj sırası tasarımın
  parçasıdır; bkz. `knowledge/assembly/design-for-assembly.md`.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: PCBW = PCBWay kutu tasarım rehberi, VEN = Venture
Mfg PCB kutu tasarımı (tam URL'ler Kaynaklar bölümünde). "(tek kaynak)" işaretli satırlar ikinci kaynakla
doğrulanmadı.

| Değer | Birim | Kaynak |
|---|---|---|
| Enjeksiyon plastik kutu et kalınlığı: 1.5..2.5 | mm | PCBW |
| Enjeksiyon plastik kutu et kalınlığı (düzgün tutulmalı): 1.5..3.5 | mm | VEN |
| Metal kutu et kalınlığı: 1.0..2.0 | mm | PCBW (tek kaynak) |
| FDM baskı kutuda en ince duvar: genelde en az 0.8 ya da en az nozul çapının iki katı | mm | PCBW (tek kaynak) |
| Kart kenarı ile kutu duvarı arası boşluk: en az 0.5 | mm | PCBW |
| Kart kenarı ile kutu duvarı arası boşluk: 1..2 | mm | VEN |
| En yüksek bileşen (ör. kondansatör) ile kapak arası boşluk: 2..3 | mm | VEN (tek kaynak) |
| Kablo geçişi için kenarlarda bırakılacak alan: 5..10 | mm | VEN (tek kaynak) |
| Delik çevresinde tolerans: 0.2..0.3 | mm | VEN; PCBW dairesel konnektör açıklığı için aynı aralığı veriyor |
| Tırnak ve menteşe boşluğu: 0.5..1 | mm | PCBW (tek kaynak) |

## Kontrol listesi

- [ ] Kart modeli (dış hat, delikler, bileşen yükseklikleri) ECAD'den alındı mı?
- [ ] Kart ile duvar, bileşen ile kapak arasındaki boşluklar Sayılar tablosundaki değerleri karşılıyor mu?
- [ ] Kablolar ve fişler için yer ayrıldı mı, fiş takılıyken kapak kapanıyor mu?
- [ ] Et kalınlığı imalat yöntemine uygun ve düzgün mü?
- [ ] Kapak bağlantısı (vida, tırnak) seçildi ve ilgili kartla kontrol edildi mi?
- [ ] IP hedefi yazıldı ve conta tasarlandı mı?
- [ ] Isı kaynağı varsa `thermal-management`, ekranlama gerekiyorsa `emc-basics` kontrol edildi mi?
- [ ] Kart sökülüp takılabiliyor, montaj tek yönden yapılabiliyor mu?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

- Montajda kart kenar yüzleri ile en yakın iç duvar yüzü arasındaki en kısa mesafeyi her kenar için ölç;
  en küçüğünü yaz ve Sayılar tablosuyla karşılaştır.
- En yüksek bileşenin üst yüzü ile kapağın iç yüzü arasındaki mesafeyi ölç.
- Et kalınlığını birkaç kesitte iki karşılıklı yüz arası mesafeyle ölç; en ince ve en kalın değeri yaz.
- Kart, bileşenler ve kutu arasında çakışma hacmini ölç; sıfır olmalı.
- Fişli konnektör modeli takılıyken kapak ile fiş arasında çakışma ve boşluk ölç.

## Kaynaklar

- PCBW: PCBWay, "PCB Enclosure Design Guide: Materials, IP Ratings and DFM Considerations":
  https://www.pcbway.com/blog/PCB_Design_Layout/PCB_Enclosure_Design_Guide_Materials_IP_Ratings_and_DFM_Considerations_3349fb77.html
- VEN: Venture Mfg, "PCB enclosure design": https://www.venture-mfg.com/pcb-enclosure-design/
- İki kaynak da üretici blog yazısıdır; kesin değer için kalıpçı ya da üreticinin tasarım kılavuzu esas alınır.

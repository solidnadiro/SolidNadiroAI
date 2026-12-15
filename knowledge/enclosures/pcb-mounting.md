---
id: pcb-mounting
title: PCB mounting · PCB montajı
domain: enclosures
summary: Scope of mounting holes, standoffs, slots and clips that hold a circuit board, and the keepouts around them.
when_to_use: Mounting a PCB inside an enclosure or placing mounting holes and standoffs for a board.
keywords: [PCB, standoff, mounting hole, keepout, spacer, kart montajı, elektronik kart, montaj deliği, mesafe burcu, yasak bölge]
status: draft
confidence: medium
sources: [https://jlcpcb.com/blog/npth-design-guide, https://onlinedocs.microchip.com/oxy/GUID-48EF8A2C-BED0-4DC2-B36A-38E99440A4F8-en-US-1/GUID-C968C3FF-66AF-4C09-930C-13C36C0F0F47.html, https://community.aisler.net/t/2-layer-1-6mm-70-m-enig-design-rules/5465]
updated: 2026-12-09
---

# PCB montajı

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Kartı kutuya bağlayan montaj deliklerini, burçları ve çevrelerindeki yasak bölgeleri doğru ölçüyle
modellemek.

## Özet

Kart genellikle köşelerdeki montaj deliklerinden vida ve mesafe burcu (standoff) ile kutudaki boss'lara bağlanır.
Montaj deliği vidanın geçiş deliğidir; çevresinde vida başı, pul ve burç için bileşen ve bakır yasak bölgesi
bırakılır. Delik ölçüsü ve yasak bölge kart tasarımında (ECAD) ve kutu modelinde aynı olmalıdır.

Kart üreticisinin kuralları (delik toleransı, bakır ile delik arası en küçük mesafe) üreticiye göre değişir;
Sayılar tablosundaki değerler örnek üreticilerdendir.

## Temel kurallar

- Delik konumlarını kart dosyasından al; kutu tarafındaki boss ve burç eksenleri aynı koordinatlardan gelsin.
- Deliği vidanın geçiş deliği olarak seç; metrik geçiş deliği serileri için
  `knowledge/fastening-joining/fasteners-and-threads.md`.
- Delik merkezi çevresinde, burç ya da vida başı dış ölçüsünü kapsayan bir bileşen yasak bölgesi tanımla
  (Sayılar tablosundaki örnek). Kırılgan bileşenleri (seramik kondansatör, ferrit) delik ve kart kenarından
  uzak tut.
- Kaplamasız (NPTH) delikte bakırı delik kenarından üretici kuralı kadar uzak tut. Kartı vidayla
  topraklayacaksan kaplamalı delik ve açık bakır halka kullan.
- Kutudaki boss tasarımı (plastikte vida ya da insert) için `knowledge/fastening-joining/threaded-inserts-and-bosses.md`
  ve `knowledge/dfm-moulding/ribs-bosses-wall-thickness.md`.
- Kart ile duvar boşluğu ve bileşen ile kapak boşluğu için `knowledge/enclosures/electronics-enclosure-design.md`.
- Kartın altında lehim uçları ve bileşenler için burç yüksekliği yeterli olmalı; burç yüksekliği ölçülerek seçilir.
- Tırnakla ya da kanalla tutulan kartta tırnak boşluğu için `knowledge/fastening-joining/snap-fits.md`.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: JLC = JLCPCB NPTH tasarım rehberi, MCHP = Microchip
Xplained Pro montaj deliği kuralları, AIS = Aisler 2 katman tasarım kuralları (tam URL'ler Kaynaklar bölümünde).
"(tek kaynak)" işaretli satırlar ikinci kaynakla doğrulanmadı.

| Değer | Birim | Kaynak |
|---|---|---|
| M3 vida için montaj deliği: yaklaşık 3.2 | mm | JLC; `fasteners-and-threads` kartındaki ISO 273 ince seri ile aynı |
| M2.5 vida için montaj deliği: yaklaşık 2.7 | mm | JLC, MCHP |
| M2.5 burç (altıgen) ölçüsü: anahtar ağzı 4.5, köşeden köşeye 5.2 | mm | MCHP (tek kaynak) |
| Delik merkezinden diğer bileşenlere mesafe (M2.5 burç ile): 3 | mm | MCHP (tek kaynak) |
| Delik merkezinin kart kenarına mesafesi (Xplained Pro düzeni): 2.35 | mm | MCHP (tek kaynak) |
| NPTH delik kenarından bakıra mesafe: en az 0.2..0.3 | mm | JLC |
| NPTH ile bakır arası en küçük mesafe: 0.25 | mm | AIS |
| Bakır ile kart kenarı arası en küçük mesafe: 0.3 | mm | AIS (tek kaynak) |
| En küçük NPTH delik çapı: 0.5 | mm | JLC, AIS |
| Mekanik NPTH delik toleransı: tipik ±0.08 | mm | JLC (tek kaynak) |

Not: MCHP değerleri belirli bir kart ailesinin (Xplained Pro) düzenidir; genel kural değil, örnek olarak
alınmalıdır. JLC ve AIS bakır mesafeleri üreticiye özgüdür; seçilen kart üreticisinin kuralını esas al.

## Kontrol listesi

- [ ] Delik konumları ve çapları kart dosyasından alındı mı, kutu modeliyle aynı mı?
- [ ] Delik çapı vida ölçüsüne uygun mu?
- [ ] Delik çevresindeki yasak bölge burç, pul ve vida başını kapsıyor mu, içinde bileşen yok mu?
- [ ] NPTH çevresinde bakır mesafesi kart üreticisinin kuralını karşılıyor mu?
- [ ] Burç yüksekliği kart altındaki lehim uçları ve bileşenler için yeterli mi?
- [ ] Kutudaki boss ekseni kart deliğiyle eş eksenli mi, boss çapı yasak bölgeye sığıyor mu?
- [ ] Kartı topraklamak gerekiyorsa delik kaplamalı ve bakır halkalı mı?
- [ ] Kırılgan bileşenler delik ve kenardan uzak mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

- Kart modelinde montaj deliklerinin silindir yüzlerini seç, yarıçapı oku, ikiyle çarp; vida için seçilen
  geçiş deliğiyle karşılaştır.
- Delik ekseni ile kutudaki boss ya da burç ekseni arasındaki mesafeyi ölç; sıfır olmalı (eş eksen).
- Delik ekseninden en yakın bileşen gövdesine yatay mesafeyi ölç; yasak bölge yarıçapıyla karşılaştır.
- Delik ekseninden kart kenarına mesafeyi ölç.
- Kartın alt yüzü ile kutu tabanı arasındaki mesafeyi (burç yüksekliği) ve en uzun alt bileşen ya da lehim ucu
  yüksekliğini ölç; fark pozitif olmalı.
- Montajda kart, burç, vida ve bileşenler arasında çakışma hacmini ölç; sıfır olmalı.

## Kaynaklar

- JLC: JLCPCB, "Why Accurate NPTH Design Matters for Reliable PCB Manufacturing":
  https://jlcpcb.com/blog/npth-design-guide
- MCHP: Microchip, Xplained Pro tasarım kılavuzu, "Mounting Holes":
  https://onlinedocs.microchip.com/oxy/GUID-48EF8A2C-BED0-4DC2-B36A-38E99440A4F8-en-US-1/GUID-C968C3FF-66AF-4C09-930C-13C36C0F0F47.html
- AIS: Aisler, "2 Layer 1.6mm 70µm ENIG Design Rules":
  https://community.aisler.net/t/2-layer-1-6mm-70-m-enig-design-rules/5465
- Kesin değerler için seçilen kart üreticisinin tasarım kuralları ve burç üreticisinin veri sayfası esas alınır.

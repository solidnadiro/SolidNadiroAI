---
id: injection-moulding-dfm
title: Injection moulding DFM · Plastik enjeksiyon için tasarım
domain: dfm-moulding
summary: Overview of design for manufacture rules for injection moulded plastic parts, covering uniform walls, draft, ribs and bosses, radii, holes and undercuts, with pointers to the detailed cards.
when_to_use: A part will be injection moulded and needs a first manufacturability pass or a DFM review.
keywords: [injection moulding, injection molding, DFM, design for manufacture, plastik enjeksiyon, kalıp, kalıplanabilirlik, imalata uygun tasarım]
status: draft
confidence: medium
sources: [https://stratasys.com/siteassets/sdm/resources/design-guidelines/injection-molding/injection_molding_design_guidelines_2017.pdf, https://fathommfg.com/app/uploads/2025/12/Design-Guidelines-for-Injection-Molding.pdf, https://academic.sun.ac.za/mad/catalogs/dfmguidelines/dupontgeneraldesignprinciples.pdf, https://www.protolabs.com/resources/design-tips/improving-part-design-with-uniform-wall-thickness/, https://protolabs.com/resources/design-tips/improving-part-moldability-with-draft/, https://www.protolabs.com/resources/design-tips/design-stronger-molded-parts/, https://en.wikipedia.org/wiki/Design_of_plastic_components, https://www.fictiv.com/articles/draft-and-texture-in-plastic-injection-molded-parts]
updated: 2026-12-09
---

# Plastik enjeksiyon için tasarım

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Enjeksiyonla üretilecek bir parçanın ilk kalıplanabilirlik (DFM) taramasını yapmak ve ayrıntı için doğru
karta yönlendirmek.

## Özet

Enjeksiyon kalıbı pahalı ve geç değişen bir yatırımdır; kalıp yapıldıktan sonra bulunan bir hata maliyet, gecikme
ve kısa kalıp ömrü demektir (FA). Bu yüzden parça modelleme sırasında birkaç temel kurala göre taranır:
sabit et kalınlığı, çıkma açısı, nervür ve vida kulesi oranları, köşe radyüsleri, delikler ve ters açılar.

Bu kart genel taramayı verir. Ayrıntılı sayılar konu kartlarındadır:

- Et kalınlığı, nervür ve vida kulesi: [ribs-bosses-wall-thickness.md](ribs-bosses-wall-thickness.md)
- Çıkma açısı, doku ve ayrım çizgisi: [draft-and-parting-lines.md](draft-and-parting-lines.md)
- Ters açılar ve sürgüler: [undercuts-and-side-actions.md](undercuts-and-side-actions.md)
- Giriş, itici, soğutma, çekme payı: [mould-design-basics.md](mould-design-basics.md)

## Temel kurallar

- Fonksiyonun izin verdiği en ince ve sabit et kalınlığını kullan: ince et daha hızlı soğur, çevrim kısalır,
  malzeme azalır (SD, DP).
- Kalınlık farkı çöküntü, boşluk, iç gerilme ve çarpılma yapar; kalın bölgeleri boşalt, geçişleri kademeli yap (SD, DP, FA).
- Rijitlik için duvarı kalınlaştırma, nervür kullan; nervür duvardan ince olsun (SD, DP).
- Kalıp açılma yönüne paralel her yüze çıkma açısı ver; dokulu yüzde açıyı artır (FA, PL-D, FI-T).
- Keskin iç köşe bırakma: keskin köşe gerilme yığılması yaratır, akışı zorlaştırır ve kalıp ömrünü kısaltır (SD, DP).
- Köşede iç ve dış radyüsü aynı merkezden ver ki et kalınlığı köşede değişmesin (FA, DP).
- Kör deliklerde maça pimi tek ucundan tutulur ve akışla eğilebilir; derinliği sınırla, mümkünse boydan boya deliği tercih et (DP).
- Ters açıdan kaçın; kaçınılmazsa ayrım çizgisi, sıyırma ya da sürgü seçeneklerini maliyetiyle değerlendir (WP, DP).
- Nervürü baştan az koy, deneme sonrası ekle; kalıba eklemek çıkarmaktan kolaydır (FA, DP).
- Kartlardaki sayılar başlangıç değeridir; malzeme üreticisinin kılavuzu ve kalıpçının DFM geri bildirimi önceliklidir.

## Sayılar

Her satırda birim ve kaynak zorunlu. t = anma et kalınlığı. Kaynak kısaltmaları Kaynaklar bölümünde.
"(tek kaynak)" işaretli satırı yalnız bir kaynak veriyor. Malzemeye göre et kalınlığı tablosu
[ribs-bosses-wall-thickness.md](ribs-bosses-wall-thickness.md) kartındadır.

| Değer | Birim | Kaynak |
|---|---|---|
| Ortalama enjeksiyon parçası et kalınlığı: 2..4 | mm | SD (tek kaynak) |
| Et kalınlığı, ABS: 1.14..3.56 (0.045..0.140 in) | mm | PL-W, FA |
| Komşu duvar en az, komşu duvarın oranı: 40..60 | % | PL-W (tek kaynak) |
| En küçük çıkma açısı, çoğu malzeme: 0.5 | ° | FA, PL-D |
| Çoğu durumda iyi çalışan çıkma açısı: 1..2 | ° | PL-D, SD |
| Doku için ek açı, her 0.025 mm doku derinliği başına: 1.5 | ° | SD, FI-T |
| Nervür kalınlığı, en çok: 0.6 t | oran | SD, PL-R |
| Nervür yüksekliği: nervür kalınlığının 3 katından az | oran | SD (tek kaynak) |
| Köşe radyüsü: iç 0.5 t, dış 1.5 t | oran | SD, WP |
| İç radyüs, gerilme yığılması için önerilen en az: 1 t | oran | SD, WP |
| Köşe radyüsü (gerilme yığılması eğrisinden genel kural): 0.5 t | oran | DP (tek kaynak) |
| En küçük köşe radyüsü: 0.5 | mm | DP (tek kaynak) |
| Kör delik derinliği: maça pimi çapının en çok 2 katı | oran | DP (tek kaynak) |
| Kör delik taban kalınlığı: delik çapının en az 1/6'sı | mm | DP (tek kaynak) |

Not: SD aynı belgede köşe için hem "iç 0.5 t" hem "iç radyüs en az 1 t" önerir; ilki köşede sabit et için,
ikincisi gerilme yığılmasını azaltmak içindir. İkisi ayrı satırda yazıldı.

## Kontrol listesi

- [ ] Malzeme seçildi mi ve anma et kalınlığı o malzemenin aralığında mı?
- [ ] Et kalınlığı sabit mi; kalın bölgeler boşaltıldı, geçişler kademeli mi?
- [ ] Kalıp açılma yönü tanımlı mı; bütün paralel yüzlerde çıkma açısı var mı?
- [ ] Doku seçildi mi; dokulu yüzlerde ek açı var mı?
- [ ] Nervür ve vida kulesi oranları kurala uyuyor mu?
- [ ] Keskin iç köşe kaldı mı; köşe radyüsleri aynı merkezli mi?
- [ ] Kör delik derinliği ve taban kalınlığı uygun mu?
- [ ] Ters açılar listelendi ve her biri için çözüm seçildi mi?
- [ ] Giriş, itici ve ayrım çizgisi için kalıpçıyla görüşülecek sorular yazıldı mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Kalıp açılma yönünü referans eksen olarak tanımla.
2. Çıkma açısı analizini bu yönle çalıştır; açısız ve negatif açılı yüzleri listele (ayrıntı
   [draft-and-parting-lines.md](draft-and-parting-lines.md)).
3. Et kalınlığı analizini çalıştır ya da parçayı birkaç düzlemle kesip kesitte duvar kalınlıklarını ölç; en ince
   ve en kalın değeri ve yerlerini yaz.
4. Nervür ve vida kulesi kalınlıklarını kesitte ölç ve t'ye oranla (ayrıntı
   [ribs-bosses-wall-thickness.md](ribs-bosses-wall-thickness.md)).
5. Bütün iç kenarları sorgula; radyüssüz (keskin) iç kenar sayısını ve radyüslerin en küçüğünü yaz.
6. Kör deliklerin derinliğini ve çapını ölç, oranı hesapla; taban kalınlığını kesitte ölç.
7. Ters açı adaylarını listele (ayrıntı [undercuts-and-side-actions.md](undercuts-and-side-actions.md)).
8. Sonuçları kural kural GEÇTİ, KALDI ya da ÖLÇÜLEMEDİ olarak raporla; her satırda ölçülen değer ve kullanılan
   Sayılar satırı olsun.

## Kaynaklar

- SD: Stratasys Direct, "Injection Molding Design Guidelines" (PDF):
  https://stratasys.com/siteassets/sdm/resources/design-guidelines/injection-molding/injection_molding_design_guidelines_2017.pdf
- FA: Fathom, "Design Guide for Injection Molding" (PDF):
  https://fathommfg.com/app/uploads/2025/12/Design-Guidelines-for-Injection-Molding.pdf
- DP: DuPont Engineering Polymers, "General Design Principles, Module I" (PDF):
  https://academic.sun.ac.za/mad/catalogs/dfmguidelines/dupontgeneraldesignprinciples.pdf
- PL-W: Protolabs, "Injection Molding Wall Thickness Guidelines":
  https://www.protolabs.com/resources/design-tips/improving-part-design-with-uniform-wall-thickness/
- PL-D: Protolabs, "Draft Angle Guidelines for Injection Molding":
  https://protolabs.com/resources/design-tips/improving-part-moldability-with-draft/
- PL-R: Protolabs, "Design Stronger Molded Parts with Ribs, Gussets, and Durable Materials":
  https://www.protolabs.com/resources/design-tips/design-stronger-molded-parts/
- WP: Wikipedia, "Design of plastic components": https://en.wikipedia.org/wiki/Design_of_plastic_components
- FI-T: Fictiv, "Draft and texture in plastic injection molded parts":
  https://www.fictiv.com/articles/draft-and-texture-in-plastic-injection-molded-parts

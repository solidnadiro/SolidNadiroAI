---
id: draft-and-parting-lines
title: Draft and parting lines · Çıkma açısı ve ayrım çizgisi
domain: dfm-moulding
summary: Draft angles on moulded part faces, extra draft for textured surfaces and shut-offs, and how the parting line placement splits the draft.
when_to_use: Adding draft to a moulded part, choosing a surface texture, or choosing where the mould splits.
keywords: [draft, draft angle, parting line, texture, shut-off, çıkma açısı, kalıp ayrım çizgisi, doku, kalıp eğimi]
status: draft
confidence: medium
sources: [https://protolabs.com/resources/design-tips/improving-part-moldability-with-draft/, https://www.fictiv.com/articles/draft-and-texture-in-plastic-injection-molded-parts, https://fathommfg.com/app/uploads/2025/12/Design-Guidelines-for-Injection-Molding.pdf, https://stratasys.com/siteassets/sdm/resources/design-guidelines/injection-molding/injection_molding_design_guidelines_2017.pdf, https://academic.sun.ac.za/mad/catalogs/dfmguidelines/dupontgeneraldesignprinciples.pdf, https://www.fictiv.com/articles/injection-molding-ejection-systems-design-guide]
updated: 2026-12-09
---

# Çıkma açısı ve ayrım çizgisi

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Kalıplanan parçanın kalıp açılma yönüne paralel yüzlerine çıkma açısı vermek, dokulu yüzlerde ek açıyı
belirlemek ve ayrım çizgisini açıyı en aza indirecek yere koymak.

## Özet

Çıkma açısı, kalıp açılma yönüne paralel duvar, nervür, pim ve vida kulesi yüzlerine verilen eğimdir; parçanın
kalıptan sürtmeden ve itici izi bırakmadan çıkmasını sağlar. Gereken açı çekme derinliği, malzeme ve yüzey
dokusuyla artar. Doku derinleştikçe ek açı gerekir; dokunun içi küçük ters açılar gibi davranır.

Ayrım çizgisi (parting line) kalıbın iki yarısının buluştuğu çizgidir. Açıyı bölecek şekilde yerleştirilirse her
iki yarıdaki çekme derinliği ve dolayısıyla gereken açı azalır. Açı verilemeyen yüzler için sürgü gerekebilir
(bkz. [undercuts-and-side-actions.md](undercuts-and-side-actions.md)).

## Temel kurallar

- Kalıp açılma yönüne paralel bütün yüzlere açı ver; açısız düşey yüz bırakma (FA, PL-D).
- İki kalıp yarısında oluşan duvarlarda açıyı ayrım çizgisinden iki yöne ver; et kalınlığı böylece sabit kalır (FA).
- Kör cep ya da delikle oluşan unsurlar (çoğu nervür, pim, vida kulesi) kalıbın içine doğru incelir (FA).
- Ayrım çizgisini açıyı bölecek yere koy; açı kabul edilemiyorsa sürgülü kalıp gerekir (SD).
- Sürgüyle oluşan yüzler, çelik itmeden önce yüzeyden ayrılıyorsa açı gerektirmeyebilir (FA).
- Çekme derinliği arttıkça açıyı artır; en küçük açı her parçaya uyan tek bir sayı değildir (PL-D, FI-T).
- Doku seçimi açıyı belirler: dokuyu ve derinliğini modelleme başında seç, açıyı ona göre ver (FI-T, SD).
- Metal metale kayan kapatma yüzlerine (shut-off) normal yüzlerden daha büyük açı ver (PL-D, FI-T).
- Kesin değeri kalıpçının DFM geri bildirimiyle onayla; kaynaklar bunları genel kılavuz olarak verir (FI-T).

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları Kaynaklar bölümünde. "(tek kaynak)" işaretli satırı
yalnız bir kaynak veriyor.

| Değer | Birim | Kaynak |
|---|---|---|
| En küçük çıkma açısı, çoğu malzeme: 0.5 | ° | FA, PL-D |
| Çoğu durumda iyi çalışan çıkma açısı: 1..2 | ° | PL-D, SD |
| Derinliğe göre kural: her 25.4 mm (1 in) çekme derinliği için 1 | ° | PL-D, FI-T |
| SAN reçineleri için çıkma açısı: 1..2 | ° | FA (tek kaynak) |
| Parlak (high gloss) yüz: 0.5..1 | ° | FI-E (tek kaynak) |
| Doku için ek açı, her 0.025 mm doku derinliği başına: 1.5 | ° | FI-T, SD |
| Doku için ek açı, her 0.025 mm (0.001 in) doku derinliği başına: 1 (FA: 1° temel açıya eklenir) | ° | FA, DP |
| Hafif doku (Protolabs PM-T1, hafif kumlama): 3 | ° | PL-D, FI-T |
| Ağır doku (Protolabs PM-T2): 5 ve üstü | ° | PL-D, FI-T |
| Deri doku, 0.125 mm derinlik: en az 7.5 | ° | SD (tek kaynak) |
| Deri ya da yılan derisi doku: 10 ve üstü | ° | FI-T (tek kaynak) |
| Kapatma yüzü (metal metale kayma), en az: 3 | ° | PL-D (tek kaynak) |
| Kademeli ayrım çizgisinde kapatma yüzü: 5..7 | ° | FI-T (tek kaynak) |

Not: Doku ek açısında iki farklı oran var (0.025 mm başına 1.5° ve 1°); ikisi ayrı satırda kaynağıyla yazıldı.
SD aynı belgede bir yerde "0.25 mm" yazıyor, doku bölümünde ise 0.025 mm (0.001 in) veriyor; 0.025 mm alındı.
DP'nin malzemeye göre çıkma açısı tablosu metin çıkarımında sütunları karıştığı için karta konmadı.

## Kontrol listesi

- [ ] Kalıp açılma yönü belli ve modelde bir eksen ya da düzlem olarak tanımlı mı?
- [ ] Açılma yönüne paralel her yüzde açı var mı; açısız kalan yüz bilinçli bir karar mı?
- [ ] Açı çekme derinliğine uygun mu (derin yüzlerde daha büyük açı)?
- [ ] Doku tipi ve derinliği seçildi mi; dokulu yüzlere ek açı verildi mi?
- [ ] Ayrım çizgisi açıyı bölüyor mu; iki yarıdaki açılar et kalınlığını sabit tutuyor mu?
- [ ] Kapatma yüzlerinde açı normal yüzlerden büyük mü?
- [ ] Açı verilemeyen yüzler için sürgü ya da tasarım değişikliği kararı yazıldı mı?
- [ ] Değerler kalıpçının DFM geri bildirimiyle karşılaştırıldı mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Kalıp açılma yönünü bir referans eksen ya da düzlemin normali olarak tanımla.
2. Programın çıkma açısı analizini (draft analysis) bu yönle çalıştır: her yüzün açılma yönüne göre açısını
   renklerle ayırır. Eşiği Sayılar tablosundaki hedef açıya ayarla.
3. Analiz yoksa yüz yüz ölç: yüzün normali ile açılma yönü arasındaki açıyı al; çıkma açısı = 90° eksi bu açı.
   Düzlem olmayan yüzde birkaç noktada normali sorgula.
4. Eşiğin altında kalan (açısız ya da negatif) yüzleri listele; negatif açılı yüz ters açıdır.
5. Dokulu yüzler için hedef açıyı doku derinliğinden hesapla (temel açı + derinlik oranı × ek açı) ve hesabı göster.
6. Ayrım çizgisini bir eğri olarak çıkar; çizginin iki yanındaki yüzlerin açılarının zıt yönlü olduğunu kontrol et.
7. Kapatma yüzlerini ayrı seçip açılarını ölç ve kapatma satırıyla karşılaştır.

## Kaynaklar

- PL-D: Protolabs, "Draft Angle Guidelines for Injection Molding":
  https://protolabs.com/resources/design-tips/improving-part-moldability-with-draft/
- FI-T: Fictiv, "Draft and texture in plastic injection molded parts":
  https://www.fictiv.com/articles/draft-and-texture-in-plastic-injection-molded-parts
- FI-E: Fictiv, "Injection molding ejection systems design guide":
  https://www.fictiv.com/articles/injection-molding-ejection-systems-design-guide
- FA: Fathom, "Design Guide for Injection Molding" (PDF):
  https://fathommfg.com/app/uploads/2025/12/Design-Guidelines-for-Injection-Molding.pdf
- SD: Stratasys Direct, "Injection Molding Design Guidelines" (PDF):
  https://stratasys.com/siteassets/sdm/resources/design-guidelines/injection-molding/injection_molding_design_guidelines_2017.pdf
- DP: DuPont Engineering Polymers, "General Design Principles, Module I" (PDF):
  https://academic.sun.ac.za/mad/catalogs/dfmguidelines/dupontgeneraldesignprinciples.pdf
- Kesin değer için kalıpçının ve doku firmasının önerisi bu kartın önündedir.

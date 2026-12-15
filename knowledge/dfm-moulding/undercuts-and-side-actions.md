---
id: undercuts-and-side-actions
title: Undercuts and side actions · Ters açılar ve sürgüler
domain: dfm-moulding
summary: Undercuts that block release in the main mould opening direction and the ways to handle them, from redesign and parting line moves to stripping, slides, lifters, collapsible cores and hand-loaded inserts.
when_to_use: A feature cannot release in the main mould opening direction, such as a side hole, clip, hook, internal lip or thread.
keywords: [undercut, side action, slide, lifter, bumpoff, stripping, collapsible core, ters açı, maça, sürgü, itici maça, sıyırma]
status: draft
confidence: low
sources: [https://en.wikipedia.org/wiki/Undercut_(molding), https://www.protolabs.com/resources/design-tips/6-ways-to-achieve-undercut-success-in-molded-parts/, https://www.protolabs.com/resources/design-tips/conquering-undercut-design-issues-with-side-actions-inserts-and-shut-offs/, https://www.xometry.com/resources/injection-molding/injection-molding-types-of-side-actions/, https://academic.sun.ac.za/mad/catalogs/dfmguidelines/dupontgeneraldesignprinciples.pdf, https://cdn.sparkfun.com/assets/home_page_posts/1/4/1/0/Plastic_Snap_fit_design.pdf, https://www.fictiv.com/articles/draft-and-texture-in-plastic-injection-molded-parts]
updated: 2026-12-09
---

# Ters açılar ve sürgüler

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Ana kalıp açılma yönünde çıkmayan unsurları (ters açı) tanımak ve bunları tasarım değişikliği, ayrım
çizgisi, sıyırma ya da hareketli kalıp elemanıyla çözmek.

## Özet

Ters açı (undercut), parçanın tek parçalı bir kalıptan çekilmesini engelleyen girinti ya da çıkıntıdır. Parçanın
içinde olabilir (iç ters açı) ya da dışında (dış ters açı). Kalıp açılma yönüne dik delikler, klips ve kancalar,
iç dudaklar ve dişler tipik örneklerdir (WP-U, DP).

Çözümler ucuzdan pahalıya: önce tasarımdan kaldırmak ya da ayrım çizgisini ters açıyı kesecek yere taşımak;
sonra küçük ters açıyı esnek malzemede sıyırarak çıkarmak (bumpoff, stripping); en son hareketli kalıp
elemanları: dış ters açı için sürgü (slide), iç ters açı için itici maça (lifter), dairesel iç ters açı ve büyük
iç dişler için katlanır maça (collapsible core), dişler için döner maça, düşük adette elle yerleştirilen maça
(WP-U, PL-U, XO). Hareketli eleman kalıp maliyetini artırır.

## Temel kurallar

- Ters açıyı önce tasarımdan kaldırmayı dene; olmuyorsa ayrım çizgisini ters açıyı kesecek yere taşı (PL-U).
- Açılma yönüne dik delikleri, mümkünse açılma yönüne paralel duvarlarda basamak ya da büyük eğimle oluşturarak
  yan maçasız çöz (DP).
- Klips ve kanca için kademeli kapatma (telescoping shut-off, pass-through core) sürgünün yerini alabilir; bu
  yüzlere açı ver (PL-U).
- Sıyırma yalnız küçük ters açıda ve yeterince esnek malzemede çalışır; ters açıyı pahla ya da yuvarlat, parça
  itici pim yerine sıyırma plakası ya da halkasıyla itilir (WP-U, DP).
- Sıyırmada izin verilen ters açı, malzemenin izin verilen uzamasıyla sınırlıdır; çıkarma sırasında da bu sınır
  aşılmamalı (BY).
- Sıyırmada dairesel şekil tercih edilir; dikdörtgen gibi şekillerde köşelerde gerilme yığılması sıyırmayı engeller (DP).
- Cam elyaf takviyeli malzemede sıyırma yerine katlanır maça ya da bölünmüş kalıp önerilir (DP).
- Sürgü ve itici maçanın hareket yönünde ayrı bir çıkma açısı gerekir (XO).
- Elle yerleştirilen maça prototip ve düşük adet içindir; çevrim süresini uzatır (PL-U, XO).

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları Kaynaklar bölümünde. "(tek kaynak)" işaretli satırı
yalnız bir kaynak veriyor. Sıyırma oranı DP şekil 3.24'teki tanımla: parçanın içindeki ters açıda
(A eksi B) × 100 / B, dışındaki ters açıda (A eksi B) × 100 / C; A, B, C şekildeki çaplardır.

| Değer | Birim | Kaynak |
|---|---|---|
| Sürgünün kalıp maliyetine eki: 15..30 | % | WP-U (tek kaynak) |
| Sıyırılabilir ters açı, asetal (Delrin), pahlı ve dairesel: 5'ten az | % (çapa göre) | DP (tek kaynak) |
| Sıyırılabilir ters açı, naylon (Zytel): genellikle 6..10 | % (çapa göre) | DP (tek kaynak) |
| Sıyırılabilir ters açı, cam takviyeli, 40 °C kalıp: en çok 1 | % (çapa göre) | DP (tek kaynak) |
| Sıyırılabilir ters açı, cam takviyeli, 90 °C kalıp: en çok 2 | % (çapa göre) | DP (tek kaynak) |
| Kademeli kapatma yüzü açısı, düşeyden en az: 3 | ° | PL-U (tek kaynak) |
| Kademeli ayrım çizgisinde kapatma yüzü açısı: 5..7 | ° | FI-T (tek kaynak) |
| Kör delik derinliği (tek ucu tutulan maça pimi): pim çapının en çok 2 katı | oran | DP (tek kaynak) |
| Elle yerleştirilen maça boyutu (Protolabs): 12.7..152.4 | mm | PL-S (tek kaynak) |

Not: PL-U'daki otomatik sürgü boyut ve hareket sınırları yalnız o firmanın kalıp sistemine ait olduğu için karta
konmadı. Sıyırılabilir ters açı için ikinci bir sayısal kaynak bulunamadı; değerler yalnız DP'nin kendi
malzemeleri için geçerlidir, başka malzemede hammadde üreticisinin kılavuzuna bakılır.

## Kontrol listesi

- [ ] Kalıp açılma yönü tanımlı ve bütün ters açılar listelendi mi (iç ve dış)?
- [ ] Her ters açı için önce tasarım değişikliği ya da ayrım çizgisi taşıma denendi mi?
- [ ] Sıyırma düşünülüyorsa malzeme esnek mi, ters açı oranı hesaplandı mı, ters açı pahlı ya da yuvarlak mı?
- [ ] Sürgü ya da itici maça gerekiyorsa hareket yönü, hareket mesafesi ve hareket yönündeki açı belli mi?
- [ ] Kapatma yüzlerinde yeterli açı var mı?
- [ ] Hareketli elemanların maliyet ve adet etkisi kalıpçıyla konuşuldu mu?
- [ ] Düşük adet için elle yerleştirilen maça ya da ikincil işlem (delme, frezeleme) değerlendirildi mi?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Kalıp açılma yönünü referans eksen olarak tanımla ve çıkma açısı analizini çalıştır; negatif açılı yüzler ve
   her iki yönden de görülmeyen yüzler ters açı adayıdır.
2. Programda ters açı analizi (undercut detection) varsa aynı yönle çalıştır; yoksa açılma yönüne dik kesitler al
   ve her kesitte malzemenin açılma yönünde kendi üstüne kapanan bölgelerini ara.
3. Her ters açının derinliğini ölç: ters açı yüzü ile açılma yönünde onu kapatan yüz arasındaki en kısa mesafe.
4. Sıyırma için dairesel ters açıda A, B (ve dış ters açıda C) çaplarını silindir yarıçapından oku, yüzdeyi
   hesapla ve hesabı göster.
5. Sürgü düşünülen unsurda sürgü yönünü ikinci bir eksen olarak tanımla ve çıkma açısı analizini bu yönle tekrar
   çalıştır; sürgü yönünde de ters açı kalmamalı.
6. Kapatma yüzlerinin açısını ölç ve Sayılar tablosuyla karşılaştır.

## Kaynaklar

- WP-U: Wikipedia, "Undercut (molding)": https://en.wikipedia.org/wiki/Undercut_(molding)
- PL-U: Protolabs, "6 Ways to Achieve Undercut Success in Molded Parts":
  https://www.protolabs.com/resources/design-tips/6-ways-to-achieve-undercut-success-in-molded-parts/
- PL-S: Protolabs, "Conquering Undercut Design Issues with Side-actions, Inserts, and Shut-offs":
  https://www.protolabs.com/resources/design-tips/conquering-undercut-design-issues-with-side-actions-inserts-and-shut-offs/
- XO: Xometry, "Types of Injection Molding Side Actions":
  https://www.xometry.com/resources/injection-molding/injection-molding-types-of-side-actions/
- DP: DuPont Engineering Polymers, "General Design Principles, Module I" (PDF), Undercuts bölümü:
  https://academic.sun.ac.za/mad/catalogs/dfmguidelines/dupontgeneraldesignprinciples.pdf
- BY: "Snap-Fit Joints for Plastics, A Design Guide" (PDF, izin verilen ters açı ve uzama):
  https://cdn.sparkfun.com/assets/home_page_posts/1/4/1/0/Plastic_Snap_fit_design.pdf
- FI-T: Fictiv, "Draft and texture in plastic injection molded parts":
  https://www.fictiv.com/articles/draft-and-texture-in-plastic-injection-molded-parts

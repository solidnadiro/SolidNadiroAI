---
id: poka-yoke-and-assembly-features
title: Poka-yoke and assembly features · Hata önleme ve montaj detayları
domain: assembly
summary: Scope of features that prevent wrong assembly and guide parts into place, such as asymmetry, keying, lead-ins and locating pins.
when_to_use: Parts could be assembled wrongly or need locating features, lead-ins or locating pins.
keywords: [poka-yoke, error proofing, locating pin, diamond pin, lead-in, chamfer, keying, hata önleme, merkezleme, merkezleme pimi, elmas pim, giriş pahı, kodlama]
status: draft
confidence: low
sources: [https://us.misumi-ec.com/blog/tech-spotlight-locating-pins-how-they-are-used/, https://www.carrlane.com/engineering-resources/technical-information/manual-workholding/locating-devices/locating-pins, https://mechanical-design-handbook.blogspot.com/2025/12/the-engineers-guide-to-precision.html, https://ieda.ust.hk/dfaculty/ajay/courses/ielm317/lecs/dfm/dfm.pdf, https://ocw.mit.edu/courses/2-875-mechanical-assembly-and-its-role-in-product-development-fall-2004/319a0f903d70a1a731d869d2a1c70c7c_class16_dfa04.pdf]
updated: 2026-12-09
---

# Hata önleme ve montaj detayları

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Parçaların yanlış yönde ya da yanlış yere takılmasını geometriyle engellemek ve parçayı yerine kendiliğinden
yönlendiren detayları (pah, pim, kılavuz) modellemek.

## Özet

Poka-yoke (hata önleme), yanlış montajı montajcının dikkatine bırakmadan geometriyle imkânsız kılmaktır. İki yol
vardır: yön önemli değilse parçayı tam simetrik yap; yön önemliyse asimetriyi belirgin yap ve karşı parçaya
yalnız doğru yönde giren bir kodlama detayı (çıkıntı, kanal, farklı çaplı pim, asimetrik delik düzeni) koy.

Konumlama için tipik çözüm iki pimdir: biri yuvarlak pim (iki ekseni tutar), diğeri elmas ya da yassıltılmış pim
(yalnız dönmeyi tutar). Böylece iki delik arası mesafe toleransı pimleri sıkıştırmaz. Pimin ucundaki pah ya da
konik giriş, küçük kaçıklıkta parçanın yerine kaymasını sağlar.

## Temel kurallar

- Yön önemli değilse parçayı simetrik yap; yön önemliyse simetriyi açıkça boz. Hafif asimetri en kötü durumdur:
  montajcı farkı görmez.
- Yanlış takılabilecek parçada karşı parçaya yalnız doğru yönde giren bir detay ekle. İki parça yanlış
  takılabiliyorsa, bir sonraki parçanın takılmasını imkânsız kılan bir detay koy.
- Benzer görünen ama farklı olan parçaları (farklı boy vida, sağ ve sol parça) ya belirgin şekilde farklılaştır
  ya da birleştir.
- Takma işlemlerinde pah ve giriş eğimi kullan: pim deliğe, delikli parça pime girerken.
- Konumlamada bir yuvarlak, bir elmas pim kullan. Elmas pimin yassı yüzlerini iki pim arasındaki doğrultuda
  tolerans biriken yöne göre yönlendir (MDH blog kaynağına göre).
- Pim ve delik geçmelerini toleranslarıyla yaz; ISO geçme değerleri için `knowledge/tolerancing/iso-286-fits.md`,
  sıkı geçme için `knowledge/fastening-joining/press-fits.md`.
- Tırnaklı birleşmelerde giriş açısı ve geri dönüş açısı için `knowledge/fastening-joining/snap-fits.md`.
- Konumlama detayları montaj sırasını ve takma yönünü de belirler; bkz. `knowledge/assembly/design-for-assembly.md`.
- Hiçbiri olmuyorsa parçaya montaj işareti koy; bu en zayıf yöntemdir.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: MIS = Misumi konumlama pimleri yazısı, CL = Carr Lane
konumlama pimleri sayfası, MDH = Mechanical Design Handbook blog yazısı, HKUST = HKUST IELM 317 DFM ders notu
(tam URL'ler Kaynaklar bölümünde). "(tek kaynak)" işaretli satırlar ikinci kaynakla doğrulanmadı.

| Değer | Birim | Kaynak |
|---|---|---|
| Konik uçlu konumlama piminde giriş (lead) açısı genelde 15..30 | ° | MIS (tek kaynak) |
| Elmas pimde temas genişliği: her yanda pim çapının yaklaşık üçte biri (1/3) | oran | CL (tek kaynak) |
| Delik içinden konumlamada üç pim, delik çevresinde 120 aralıkla | ° | CL (tek kaynak) |
| Pimin fikstür gövdesine çakıldığı delik: P7 ya da R7 | tolerans sınıfı | MDH (tek kaynak) |
| Sökülebilir parçanın pime elle oturduğu delik: H7 ya da G7 | tolerans sınıfı | MDH (tek kaynak) |
| Taşlanmış pim mili: m6 ya da h6 | tolerans sınıfı | MDH (tek kaynak) |
| Elmas pim maliyeti yuvarlak pimin 5..10 katı | oran | MDH (tek kaynak) |
| Boothroyd örnek tablosunda parça başına el ile takma süresi 1.5..8.0 (tablodaki en kısa ve en uzun değer; en uzunu vida satırı) | s | HKUST (tek kaynak) |

Not: Pah boyu, pah açısı ve sıkışmayı (jamming) önleyen boşluk oranı için sayısal kural doğrulanamadı; bu kartta
yoktur. Simetri açıları (alfa ve beta simetrisi) için birincil kaynak açılamadı; tanımlar bu kartta sayı olarak
verilmedi.

## Kontrol listesi

- [ ] Her parça için "yanlış yönde ya da yanlış yere takılabilir mi?" sorusu soruldu mu?
- [ ] Yön önemsizse parça tam simetrik, yön önemliyse asimetri belirgin mi?
- [ ] Yanlış takılabilen parçada kodlama detayı (çıkıntı, kanal, farklı pim) var mı?
- [ ] Benzer görünen farklı parçalar belirgin şekilde ayrılıyor mu?
- [ ] Takma yönündeki pim ve deliklerde pah ya da konik giriş var mı?
- [ ] Konumlamada bir yuvarlak, bir elmas pim mi kullanılıyor, elmas pim doğru yönde mi?
- [ ] Pim ve delik toleransları resimde yazılı mı?
- [ ] Hiçbiri yoksa montaj işareti konuldu mu?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

- Yanlış montaj testi: parçayı montajda olası yanlış yönde (ters, döndürülmüş) konumlandır ve çakışma hacmini
  ölç; kodlama detayı çalışıyorsa çakışma sıfırdan büyük olmalı, doğru yönde sıfır olmalı.
- Simetri kontrolü: parçanın kütle merkezini ve sınır kutusunu ölç; yön önemliyse ayna ya da döndürülmüş
  kopyasıyla ortak hacmin toplam hacimden belirgin farklı olduğunu yaz.
- Pim ve delik çapını silindir yarıçapından ölç, ikiyle çarp; pim ucundaki konik yüzün açısını yüzün ekseniyle
  arasındaki açıdan ölç.
- Elmas pimin yassı yüzünün normali ile iki pim eksenini birleştiren doğru arasındaki açıyı ölç ve tasarım
  amacına uyduğunu yaz.
- İki pim ekseni arası mesafeyi ve karşı parçadaki iki delik ekseni arası mesafeyi ölç; farkı tolerans
  zinciriyle karşılaştır (`knowledge/tolerancing/tolerance-stack-up.md`).

## Kaynaklar

- MIS: Misumi, "Tech Spotlight: Locating Pins, How They Are Used":
  https://us.misumi-ec.com/blog/tech-spotlight-locating-pins-how-they-are-used/
- CL: Carr Lane, "Locating Pins":
  https://www.carrlane.com/engineering-resources/technical-information/manual-workholding/locating-devices/locating-pins
- MDH: Mechanical Design Handbook, "The engineer's guide to precision" (blog):
  https://mechanical-design-handbook.blogspot.com/2025/12/the-engineers-guide-to-precision.html
- HKUST: HKUST IELM 317 ders notu "Design for Manufacturing" (hata önleme ve simetri kuralları, örnek tablo):
  https://ieda.ust.hk/dfaculty/ajay/courses/ielm317/lecs/dfm/dfm.pdf
- MIT OpenCourseWare 2.875, ders 16 DFA notu (pah, simetri ve asimetri kuralları, sayısız):
  https://ocw.mit.edu/courses/2-875-mechanical-assembly-and-its-role-in-product-development-fall-2004/319a0f903d70a1a731d869d2a1c70c7c_class16_dfa04.pdf
- Kesin pim ölçüleri ve toleransları için pim üreticisinin kataloğu esas alınır.

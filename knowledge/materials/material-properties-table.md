---
id: material-properties-table
title: Material properties table · Malzeme özellikleri tablosu
domain: materials
summary: Sourced density and elastic modulus values of common engineering metals and plastics used in mass and stiffness calculations.
when_to_use: A calculation or comparison needs a material property value such as density or Young's modulus.
keywords: [material properties, density, modulus, Young's modulus, S235, 6061-T6, 304, ABS, PA6, POM, PC, malzeme özellikleri, yoğunluk, elastisite modülü]
status: draft
confidence: medium
sources: [https://eurocodeapplied.com/design/en1993/steel-design-properties, https://www.azom.com/article.aspx?ArticleID=965, https://www.aalco.co.uk/datasheets/Stainless-Steel-14301-304-Sheet-and-Plate-Quarto-Plate--CPP-Plate_343.ashx, https://www.swisssteel-group.com/content-media/documents/Data-Sheets/Stainless-Steel/Datenblatt_4301_UK.pdf, https://en.wikipedia.org/wiki/SAE_304_stainless_steel, https://www.protolabs.com/media/h54d0gnp/2026-026-cnc-material-data-sheet_aluminum-6061-t651_t6.pdf, https://www.azom.com/article.aspx?ArticleID=6636, https://en.wikipedia.org/wiki/6061_aluminium_alloy, https://www.ensingerplastics.com/en/shapes/tecaran-abs-grey, https://www.ensingerplastics.com/en/shapes/pa6-tecamid-6-natural, https://www.ensingerplastics.com/en/shapes/acetal-tecaform-ah-natural, https://www.ensingerplastics.com/en/shapes/polycarbonate-tecanat-natural, https://www.piedmontplastics.com/plastics-properties-table]
updated: 2026-12-09
---

# Malzeme özellikleri tablosu

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Kütle ve rijitlik hesaplarında kullanılan yoğunluk ve elastisite modülünü yaygın malzemeler için
kaynağıyla vermek.

## Özet

Bu kart yedi yaygın malzemenin iki temel özelliğini toplar: yoğunluk (kütle hesabı) ve elastisite modülü
(sehim ve rijitlik hesabı). Malzemeler: yapı çeliği S235, paslanmaz çelik 304 (EN 1.4301), alüminyum
6061-T6 ve plastikler ABS, PA6, POM-C ve PC.

Dayanım, ısı ve çevre değerleri seçim kartlarındadır: metaller için `metals-selection`, plastikler için
`plastics-selection`. Plastik değerleri belirli ticari yarı mamul sınıflarından alınmıştır (Ensinger TECARAN
ABS grey, TECAMID 6 natural, TECAFORM AH natural, TECANAT natural); başka bir sınıf ya da dolgulu
(ör. cam elyaflı) malzeme farklı değer verir.

## Temel kurallar

- Hesapta kullandığın değerin satırını ve kaynağını raporda yaz.
- Aynı özellik için iki kaynak farklı değer veriyorsa ikisi de tabloda ayrı satırdadır; hangisini
  kullandığını söyle. Kütle tahmininde büyük yoğunluk değeri güvenli taraftadır.
- Metallerde elastisite modülü ısıl işlem ve temperden pek etkilenmez; dayanım ise çok etkilenir.
  Dayanım değerini bu karttan değil seçim kartından ya da malzeme sertifikasından al.
- Plastiklerde modül sıcaklığa, neme ve test hızına bağlıdır. PA6 nem alır; tablo değerinin kuru mu
  şartlandırılmış mı olduğu kaynakta belirtilmemiştir. Kritik hesapta üreticinin sınıf veri sayfasını kullan.
- Tablo değerleri tipik ya da nominal değerlerdir, en küçük garanti değeri değildir.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: EC = Eurocode Applied çelik tasarım özellikleri
(EN 1993-1-1), AZ304 = AZoM 304 sayfası, AAL = Aalco 1.4301 sac veri sayfası, SWS = Swiss Steel 1.4301 veri
sayfası, WP304 = Wikipedia SAE 304, PL = Protolabs 6061-T651/T6 veri sayfası, AZ6061 = AZoM 6061 sayfası,
WP6061 = Wikipedia 6061, ENS = Ensinger ilgili ürün sayfası, PIED = Piedmont Plastics özellik tablosu (tam
URL'ler Kaynaklar bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| S235 yoğunluk: 7850 (yaklaşık) | kg/m³ | EC (tek kaynak) |
| S235 elastisite modülü: 210000 | MPa | EC (tek kaynak) |
| 304 yoğunluk: 8000 | kg/m³ | AZ304, AAL (8.00 g/cm³) |
| 304 yoğunluk: 7900 | kg/m³ | SWS (7.90 kg/dm³), WP304 |
| 304 elastisite modülü: 193 | GPa | AZ304, AAL |
| 6061-T6 yoğunluk: 2.70 | g/cm³ | PL, AZ6061, WP6061 |
| 6061 elastisite modülü: 68.9 | GPa | AZ6061 (tek kaynak; temper belirtilmemiş) |
| ABS (TECARAN ABS grey) yoğunluk: 1.04 | g/cm³ | ENS, PIED (özgül ağırlık 1.04) |
| ABS elastisite modülü: 1700 | MPa | ENS, DIN EN ISO 527-2 (tek kaynak) |
| PA6 (TECAMID 6 natural) yoğunluk: 1.14 | g/cm³ | ENS, PIED (Nylon, özgül ağırlık 1.14) |
| PA6 elastisite modülü: 3300 | MPa | ENS, DIN EN ISO 527-2 (tek kaynak) |
| POM-C (TECAFORM AH natural) yoğunluk: 1.41 | g/cm³ | ENS (tek kaynak; PIED Acetal için 1.42 veriyor) |
| POM-C elastisite modülü: 2800 | MPa | ENS, DIN EN ISO 527-2 (tek kaynak) |
| PC (TECANAT natural) yoğunluk: 1.19 | g/cm³ | ENS (tek kaynak; PIED 1.2 veriyor) |
| PC elastisite modülü: 2200 | MPa | ENS, DIN EN ISO 527-2 (tek kaynak) |

Not: 6061 modülü için Protolabs ve Wikipedia biraz farklı değerler veriyor (Protolabs satırı `metals-selection`
kartında).
304 modülü için Wikipedia bir aralık veriyor. PIED tablosu plastik modüllerini psi olarak ve sınıf ayırmadan
verdiği için modül satırlarına alınmadı.

## Kontrol listesi

- [ ] Malzeme adı ve sınıfı (temper, ticari sınıf, dolgu) belli mi?
- [ ] Kullanılan değerin satırı ve kaynağı raporda yazılı mı?
- [ ] Birim dönüşümü doğru mu (g/cm³ ile kg/m³, GPa ile MPa)?
- [ ] Plastik için sıcaklık ve nem koşulu hesabın koşuluyla uyuşuyor mu?
- [ ] Kaynaklar farklıysa hangi değerin seçildiği ve neden söylendi mi?
- [ ] Kritik hesapta tablo değeri yerine üretici veri sayfası ya da sertifika kullanıldı mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Parçaya atanmış malzemeyi ve programdaki yoğunluk değerini oku; bu karttaki satırla karşılaştır.
   Program kütüphanesindeki değer farklıysa raporda ikisini de yaz.
2. Kütle özellikleri aracıyla hacmi ölç (mm³). Kütleyi elle hesapla: hacim × yoğunluk, birim dönüşümünü
   göster (ör. hacmi cm³'e çevirip g/cm³ ile çarp, sonuç gram).
3. Programın verdiği kütleyi elle hesapla karşılaştır; fark varsa atanmış yoğunluğu ya da birimleri kontrol et.
4. Rijitlik hesabı yapılıyorsa kesitin atalet momentini programın kesit özellikleri aracıyla ölç ve
   hesapta bu karttaki modül satırını belirt.
5. Montajda her parçanın malzemesinin atanmış olduğunu kontrol et; atanmamış parça kütleyi yanlış verir.

## Kaynaklar

- EC: Eurocode Applied, çelik tasarım özellikleri (EN 1993-1-1):
  https://eurocodeapplied.com/design/en1993/steel-design-properties
- AZ304: AZoM, 304 paslanmaz çelik: https://www.azom.com/article.aspx?ArticleID=965
- AAL: Aalco, 1.4301 (304) sac ve levha veri sayfası:
  https://www.aalco.co.uk/datasheets/Stainless-Steel-14301-304-Sheet-and-Plate-Quarto-Plate--CPP-Plate_343.ashx
- SWS: Swiss Steel Group, 1.4301 veri sayfası:
  https://www.swisssteel-group.com/content-media/documents/Data-Sheets/Stainless-Steel/Datenblatt_4301_UK.pdf
- WP304: Wikipedia, "SAE 304 stainless steel": https://en.wikipedia.org/wiki/SAE_304_stainless_steel
- PL: Protolabs, Aluminum 6061-T651/T6 veri sayfası:
  https://www.protolabs.com/media/h54d0gnp/2026-026-cnc-material-data-sheet_aluminum-6061-t651_t6.pdf
- AZ6061: AZoM, 6061 alüminyum: https://www.azom.com/article.aspx?ArticleID=6636
- WP6061: Wikipedia, "6061 aluminium alloy": https://en.wikipedia.org/wiki/6061_aluminium_alloy
- ENS: Ensinger ürün sayfaları: https://www.ensingerplastics.com/en/shapes/tecaran-abs-grey,
  https://www.ensingerplastics.com/en/shapes/pa6-tecamid-6-natural,
  https://www.ensingerplastics.com/en/shapes/acetal-tecaform-ah-natural,
  https://www.ensingerplastics.com/en/shapes/polycarbonate-tecanat-natural
- PIED: Piedmont Plastics, plastik özellikleri tablosu: https://www.piedmontplastics.com/plastics-properties-table
- Resmi değerler için malzeme standardı (EN 10025-2, EN 10088-2, ASTM B209) ve üretici sertifikası esas alınır.

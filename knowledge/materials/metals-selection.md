---
id: metals-selection
title: Metals selection · Metal seçimi
domain: materials
summary: Choosing between structural steel, austenitic stainless steel and 6061 aluminium by strength, thermal behaviour, corrosion and process.
when_to_use: Choosing or comparing steels, aluminium or other alloys for a part (metal seçimi, çelik, alüminyum, paslanmaz).
keywords: [metal, steel, aluminium, alloy, stainless, S235, 304, 6061-T6, yield strength, metal seçimi, çelik, alüminyum, paslanmaz, akma dayanımı]
status: draft
confidence: medium
sources: [https://metinvestholding.com/en/products/steel-grades/s235jr, https://eurocodeapplied.com/design/en1993/steel-design-properties, https://www.azom.com/article.aspx?ArticleID=965, https://www.aalco.co.uk/datasheets/Stainless-Steel-14301-304-Sheet-and-Plate-Quarto-Plate--CPP-Plate_343.ashx, https://www.swisssteel-group.com/content-media/documents/Data-Sheets/Stainless-Steel/Datenblatt_4301_UK.pdf, https://en.wikipedia.org/wiki/6061_aluminium_alloy, https://www.protolabs.com/media/h54d0gnp/2026-026-cnc-material-data-sheet_aluminum-6061-t651_t6.pdf, https://www.azom.com/article.aspx?ArticleID=6636]
updated: 2026-12-09
---

# Metal seçimi

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Bir parça için yapı çeliği S235, paslanmaz çelik 304 (EN 1.4301) ve alüminyum 6061-T6 arasında
dayanım, ısıl davranış, korozyon ve imalat yöntemine göre seçim yapmak.

## Özet

- **S235 (EN 10025-2):** ucuz, kaynaklanabilir genel yapı çeliği. Korozyona karşı boya, galvaniz gibi bir
  yüzey koruması ister. Akma dayanımı et kalınlığı arttıkça düşer (Sayılar tablosu).
- **304 / 1.4301 (EN 10088):** en yaygın östenitik paslanmaz. Korozyon direnci iyi, kaynak kabiliyeti
  çok iyi; üretici veri sayfası deniz suyu ve havuz ortamı için önermiyor. Isı iletkenliği düşüktür.
- **6061-T6:** hafif, işlenebilirliği iyi, anotlanabilen alüminyum. Yoğunluğu ve modülü çelikten çok düşüktür
  (bkz. `material-properties-table`). Protolabs, sac bükümde 6061-T6'nın çatlamamak için daha büyük yarıçap
  isteyebileceğini belirtir (bkz. `sheet-metal-design`).

## Temel kurallar

- Önce fonksiyonu yaz: yük ve rijitlik, ağırlık sınırı, ortam (nem, kimyasal, sıcaklık), imalat yöntemi
  (sac, talaşlı, kaynaklı), yüzey işlemi ve maliyet.
- Dayanım hesabında tipik değer değil, standardın ya da sertifikanın **en küçük** değerini kullan. 6061-T6
  için tipik ve en küçük değerler tabloda ayrı satırlardadır.
- Yapı çeliğinde akma dayanımını parçanın et kalınlığının düştüğü satırdan oku.
- Paslanmazda en küçük akma dayanımı ürün biçimine (sac, levha, çubuk) ve standarda göre değişir; satırın
  ürün biçimini kontrol et.
- Rijitlik kritikse modül oranına bak: alüminyum aynı kesitte çelikten çok daha fazla sehim yapar.
  Ağırlık kritikse yoğunluk ve dayanımı birlikte değerlendir.
- Farklı metaller birleşiyorsa ısıl genleşme farkını ve galvanik korozyonu düşün.
- 304 kaynakta taneler arası korozyona duyarlı olabilir; kalın kesit kaynaklanıp sonradan çözeltiye alma
  yapılamıyorsa üretici 1.4307 (304L) önerir.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: MET = Metinvest S235JR sayfası, EC = Eurocode
Applied (EN 1993-1-1), AZ304 = AZoM 304, AAL = Aalco 1.4301 sac veri sayfası, SWS = Swiss Steel 1.4301
veri sayfası, WP6061 = Wikipedia 6061, PL = Protolabs 6061-T651/T6 veri sayfası, AZ6061 = AZoM 6061 (tam
URL'ler Kaynaklar bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| S235JR en küçük akma dayanımı ReH, et ≤ 16 mm: 235 | MPa | MET, EC (EC tasarım değeri t ≤ 40 mm için 235) |
| S235JR en küçük akma dayanımı ReH, et 16..40 mm: 225 | MPa | MET (tek kaynak) |
| S235JR çekme dayanımı Rm, et ≤ 100 mm: 360..510 | MPa | MET; EC t ≤ 40 mm için fu 360 |
| 1.4301 sac (≤ 8 mm) en küçük Rp0.2: 230 | MPa | AAL (EN 10088-2, tek kaynak) |
| 304 yassı ürün (ASTM A240) en küçük Rp0.2: 205 | MPa | AZ304 (tek kaynak) |
| 1.4301 çubuk, çözeltiye alınmış, en küçük Rp0.2: 190 | MPa | SWS (EN 10088-3, tek kaynak) |
| 304 en küçük çekme dayanımı: 515 | MPa | AZ304 (ASTM A240, tek kaynak) |
| 6061-T6 en küçük akma dayanımı: 240 | MPa | WP6061 (tek kaynak) |
| 6061-T6 tipik akma dayanımı: 276 | MPa | PL; AZ6061 aynı değeri temper belirtmeden veriyor |
| 6061-T6 elastisite modülü: 68.3 | GPa | PL (tek kaynak; AZ6061 68.9 veriyor) |
| 304 ısı iletkenliği: 16.2 | W/(m·K) | AZ304 (100 °C), AAL |
| 6061 ısı iletkenliği: 167 | W/(m·K) | PL, AZ6061 (WP6061 T6 için yaklaşık 152 veriyor) |
| 304 ısıl genleşme katsayısı (0..100 °C): 17.2 | µm/(m·°C) | AZ304, AAL |
| 6061 ısıl genleşme katsayısı (20..100 °C): 23.2 | µm/(m·°C) | AZ6061 (tek kaynak; PL 23.6 veriyor) |
| Yapı çeliği ısıl genleşme katsayısı: 12 | µm/(m·K) | EC (tek kaynak) |

## Kontrol listesi

- [ ] Yük, ortam, imalat yöntemi ve yüzey işlemi yazıldı mı?
- [ ] Dayanım hesabında en küçük değer ve doğru et kalınlığı / ürün biçimi satırı kullanıldı mı?
- [ ] Korozyon ortamı malzemeyle uyumlu mu; S235 için yüzey koruması tanımlandı mı?
- [ ] Kaynaklı paslanmaz parçada düşük karbonlu sınıf gerekip gerekmediği düşünüldü mü?
- [ ] Farklı metal temasında galvanik korozyon ve genleşme farkı değerlendirildi mi?
- [ ] Sac bükülecekse malzemenin büküm yarıçapı sınırı `sheet-metal-design` kartıyla kontrol edildi mi?
- [ ] Malzeme ve temper teknik resimde ve CAD modelinde tanımlı mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Modelde atanmış malzemenin adını ve temperini oku; seçilen malzemeyle aynı olduğunu kontrol et.
2. Kütle özellikleri aracıyla hacmi ve kütleyi ölç; kütleyi hacim × yoğunluk ile elle hesaplayıp karşılaştır
   (yoğunluk `material-properties-table` kartından).
3. Dayanım için kritik kesitte et kalınlığını ölç ve akma dayanımını o kalınlığın satırından al.
4. Seçenek karşılaştırmasında aynı geometride malzemeyi değiştirip kütleyi yeniden ölç; iki sonucu tabloda ver.
5. Rijitlik karşılaştırmasında kesit özellikleri aracıyla atalet momentini ölç, modül satırını belirterek
   sehim hesabını göster.

## Kaynaklar

- MET: Metinvest, S235JR çelik sınıfı: https://metinvestholding.com/en/products/steel-grades/s235jr
- EC: Eurocode Applied, çelik tasarım özellikleri: https://eurocodeapplied.com/design/en1993/steel-design-properties
- AZ304: AZoM, 304 paslanmaz çelik: https://www.azom.com/article.aspx?ArticleID=965
- AAL: Aalco, 1.4301 (304) sac ve levha:
  https://www.aalco.co.uk/datasheets/Stainless-Steel-14301-304-Sheet-and-Plate-Quarto-Plate--CPP-Plate_343.ashx
- SWS: Swiss Steel Group, 1.4301 veri sayfası:
  https://www.swisssteel-group.com/content-media/documents/Data-Sheets/Stainless-Steel/Datenblatt_4301_UK.pdf
- WP6061: Wikipedia, "6061 aluminium alloy": https://en.wikipedia.org/wiki/6061_aluminium_alloy
- PL: Protolabs, Aluminum 6061-T651/T6:
  https://www.protolabs.com/media/h54d0gnp/2026-026-cnc-material-data-sheet_aluminum-6061-t651_t6.pdf
- AZ6061: AZoM, 6061 alüminyum: https://www.azom.com/article.aspx?ArticleID=6636
- Resmi değerler için EN 10025-2, EN 10088-2/-3, ASTM A240 ve ASTM B209/B221 ile malzeme sertifikası esas alınır.

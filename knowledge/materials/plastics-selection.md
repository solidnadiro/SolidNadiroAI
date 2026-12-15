---
id: plastics-selection
title: Plastics selection · Plastik seçimi
domain: materials
summary: Choosing between common engineering thermoplastics ABS, PA6, POM and PC by strength, service temperature, moisture uptake and function.
when_to_use: Choosing or comparing plastics for a moulded, machined or printed part (plastik seçimi, malzeme seçimi).
keywords: [plastic, polymer, material selection, ABS, PA6, nylon, POM, acetal, PC, polycarbonate, service temperature, plastik, malzeme seçimi, naylon, poliasetal, polikarbonat]
status: draft
confidence: low
sources: [https://www.ensingerplastics.com/en/shapes/tecaran-abs-grey, https://www.ensingerplastics.com/en/shapes/pa6-tecamid-6-natural, https://www.ensingerplastics.com/en/shapes/acetal-tecaform-ah-natural, https://www.ensingerplastics.com/en/shapes/polycarbonate-tecanat-natural, https://www.piedmontplastics.com/plastics-properties-table]
updated: 2026-12-09
---

# Plastik seçimi

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Bir parça için ABS, PA6, POM ve PC arasında dayanım, kullanım sıcaklığı, nem alma ve işleve göre
seçim yapmak.

## Özet

- **ABS:** amorf, ucuz, kolay işlenen ve yapıştırılan genel amaçlı plastik; muhafaza ve kapaklar için
  yaygın. Dayanımı ve kullanım sıcaklığı bu dört malzemenin en düşüğüdür (Sayılar tablosu).
- **PA6 (naylon):** tok, aşınmaya dayanıklı, dayanımı yüksek yarı kristalin plastik. Nem alır; nemle
  boyutu ve mekanik özellikleri değişir.
- **POM-C (asetal kopolimer):** düşük sürtünme, iyi boyutsal kararlılık ve düşük nem alma; dişli, burç,
  kızak ve hassas işlenmiş parçalar için uygun.
- **PC (polikarbonat):** amorf, şeffaf olabilen, darbe dayanımı çok yüksek plastik; kullanım sıcaklığı bu
  dört malzemenin en yükseğidir.

Değerler belirli ticari yarı mamul sınıflarından alınmıştır (Ensinger TECARAN ABS grey, TECAMID 6
natural, TECAFORM AH natural, TECANAT natural) ve Piedmont Plastics genel tablosuyla karşılaştırılmıştır.
Yoğunluk ve elastisite modülü `material-properties-table` kartındadır.

## Temel kurallar

- Önce ortamı yaz: sürekli ve kısa süreli sıcaklık, nem ya da su teması, kimyasallar, UV, darbe, sürtünme.
- Uzun süreli kullanım sıcaklığı parçanın sürekli çalışacağı sıcaklığın üstünde olmalı; kaynaklar bu değeri
  farklı tanımlar, iki kaynağı da tabloda gör.
- Nemli ortamda ve hassas ölçülü parçada PA6 yerine nem alması düşük POM'u düşün.
- Kayan ve dönen yüzeylerde (burç, dişli) POM ya da PA6; şeffaflık ya da yüksek darbe gerekiyorsa PC.
- Plastik sürekli yük altında sünme yapar; uzun süreli yükte akma dayanımının yalnız bir kısmını kullan ve
  üreticiden sünme verisi iste.
- Tablo değerleri ekstrüde yarı mamuldendir; enjeksiyon kalıplı parça ve dolgulu sınıflar farklı değer verir.
  Seri üretimde kullanılacak reçine sınıfının veri sayfasına bak.
- Kalıplanacak parçada et kalınlığı, çıkma açısı ve büzülme için ilgili kalıp kartlarına bak.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: ENS = Ensinger ilgili ürün sayfası (çekme
değerleri DIN EN ISO 527-2), PIED = Piedmont Plastics özellik tablosu (malzeme sınıfı ayırmadan genel satır)
(tam URL'ler Kaynaklar bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| ABS akmada çekme dayanımı: 32 | MPa | ENS (tek kaynak) |
| PA6 akmada çekme dayanımı: 78 | MPa | ENS (tek kaynak; kuru ya da şartlı belirtilmemiş) |
| POM-C akmada çekme dayanımı: 67 | MPa | ENS (tek kaynak) |
| PC akmada çekme dayanımı: 69 | MPa | ENS (tek kaynak) |
| ABS uzun süreli kullanım sıcaklığı: 75 | °C | ENS (tek kaynak) |
| PA6 uzun süreli kullanım sıcaklığı: 100 | °C | ENS (tek kaynak) |
| POM-C uzun süreli kullanım sıcaklığı: 100 | °C | ENS (tek kaynak) |
| PC uzun süreli kullanım sıcaklığı: 120 | °C | ENS (tek kaynak) |
| ABS havada en yüksek sürekli kullanım sıcaklığı: 160 | °F | PIED (tek kaynak) |
| Nylon havada en yüksek sürekli kullanım sıcaklığı: 210 | °F | PIED (tek kaynak) |
| Acetal havada en yüksek sürekli kullanım sıcaklığı: 212 | °F | PIED (tek kaynak) |
| Polycarbonate havada en yüksek sürekli kullanım sıcaklığı: 240 | °F | PIED (tek kaynak) |
| PC camsı geçiş sıcaklığı: 149 | °C | ENS, DIN EN ISO 11357 (tek kaynak) |
| PA6 su emme, 24 saat / 96 saat, 23 °C: 0.3 / 0.6 | % | ENS, DIN EN ISO 62 (tek kaynak) |
| Nylon su emme (ASTM D570): 1.2 | % | PIED (tek kaynak; süre belirtilmemiş) |

Not: PIED tablosunda çekme dayanımları psi olarak ve genel satırla verildiği için tabloya alınmadı.
Kaynaklar kullanım sıcaklığını farklı tanımlıyor; satırlar birbirinin yerine kullanılmamalı.

## Kontrol listesi

- [ ] Sürekli ve kısa süreli sıcaklık, nem, kimyasal ve UV koşulu yazıldı mı?
- [ ] Uzun süreli kullanım sıcaklığı çalışma sıcaklığının üstünde mi?
- [ ] Nem alan malzemede (PA6) boyut değişimi ve özellik düşüşü hesaba katıldı mı?
- [ ] Sürekli yükte sünme düşünüldü mü?
- [ ] Kullanılan değer ekstrüde yarı mamul mü, kalıp reçinesi mi; seri üretim sınıfıyla uyumlu mu?
- [ ] Malzeme sınıfı (ticari ad, dolgu, renk) teknik resimde ve CAD modelinde tanımlı mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Modelde atanmış malzemeyi ve yoğunluğunu oku; seçilen plastik ve `material-properties-table` satırıyla
   karşılaştır. Program kütüphanesindeki plastik tanımı çoğu zaman genel bir sınıftır; farklıysa raporda yaz.
2. Kütle özellikleri aracıyla hacmi ve kütleyi ölç; kütleyi hacim × yoğunluk ile elle doğrula.
3. Yük taşıyan kesitlerde en ince eti ölç (kesit alıp iki yüz arası mesafe) ve dayanım hesabında kullan.
4. Nem alan malzemede hassas ölçülü yüzeyler arasındaki boşluğu ölç ve boyut değişimine pay bırakıldığını
   raporda göster.
5. Isıya yakın parçada ısı kaynağına en yakın yüzeyin mesafesini ölç ve sıcaklık varsayımını yaz.

## Kaynaklar

- ENS: Ensinger ürün sayfaları:
  - TECARAN ABS grey: https://www.ensingerplastics.com/en/shapes/tecaran-abs-grey
  - TECAMID 6 natural (PA6): https://www.ensingerplastics.com/en/shapes/pa6-tecamid-6-natural
  - TECAFORM AH natural (POM-C): https://www.ensingerplastics.com/en/shapes/acetal-tecaform-ah-natural
  - TECANAT natural (PC): https://www.ensingerplastics.com/en/shapes/polycarbonate-tecanat-natural
- PIED: Piedmont Plastics, plastik özellikleri tablosu: https://www.piedmontplastics.com/plastics-properties-table
- Kesin değerler için kullanılacak reçine ya da yarı mamul sınıfının üretici veri sayfası esas alınır.

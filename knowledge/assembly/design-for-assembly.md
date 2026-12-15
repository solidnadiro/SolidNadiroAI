---
id: design-for-assembly
title: Design for assembly · Montaja uygun tasarım
domain: assembly
summary: Scope of reducing part count and assembly effort, the theoretical minimum part count and the Boothroyd-Dewhurst design efficiency measure.
when_to_use: Reviewing an assembly for part count and assembly steps, or comparing two design variants by assembly efficiency.
keywords: [DFA, DFMA, assembly, part count, design efficiency, Boothroyd Dewhurst, montaj, parça sayısı, montaj verimliliği, montaja uygun tasarım]
status: draft
confidence: medium
sources: [https://ieda.ust.hk/dfaculty/ajay/courses/ielm317/lecs/dfm/dfm.pdf, https://ocw.mit.edu/courses/2-875-mechanical-assembly-and-its-role-in-product-development-fall-2004/319a0f903d70a1a731d869d2a1c70c7c_class16_dfa04.pdf, https://pressbooks.palni.org/designmanufactureassembly/chapter/chapter-6/, https://engineeringtoolbox.com/dfa-design-for-assembly-index-d_1646.html, https://cecas.clemson.edu/cedar/wp-content/uploads/2017/03/DETC2011-47530.pdf]
updated: 2026-12-09
---

# Montaja uygun tasarım

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Bir montajın parça sayısını ve montaj süresini azaltmak, iki tasarımı montaj verimliliğiyle
karşılaştırmak.

## Özet

Boothroyd ve Dewhurst yöntemi montajı iki soruyla inceler: hangi parçalar kaldırılabilir ya da birleştirilebilir,
kalan her parçanın tutulması ve takılması ne kadar sürer. Kuramsal en az parça sayısı üç soruyla bulunur;
montaj süreleri yöntemin el ile tutma ve takma tablolarından okunur. Tasarım verimliliği, kuramsal en az parça
sayısıyla ideal sürenin çarpımının toplam montaj süresine oranıdır (Sayılar).

Verimlilik mutlak bir puan değil, aynı ürünün iki tasarımını karşılaştırma ölçüsüdür. Bağlantı elemanları
(vida, somun, pul) çoğu zaman kuramsal olarak gereksiz parça sayılır ve en çok süre alan işlemlerdir.

## Temel kurallar

- Kuramsal en az parça sayısı: montajdaki her parça için üç soru sorulur. Ürün çalışırken parça diğerlerine göre
  hareket ediyor mu? Malzemesi temel bir nedenle farklı olmak zorunda mı? Diğer parçaların takılıp sökülebilmesi
  için ayrı olmak zorunda mı? Üçü de hayırsa parça kuramsal olarak kaldırılabilir ya da komşusuyla birleştirilebilir.
- Önce parça sayısını düşür, sonra kalan parçaların tutma ve takma süresini düşür.
- Bağlantı elemanlarını azalt: vida yerine tırnak (`knowledge/fastening-joining/snap-fits.md`), sıkı geçme
  (`knowledge/fastening-joining/press-fits.md`) ya da tek parçada birleştirme düşün; ama servis ve sökme
  gereksinimini kontrol et.
- Montajı tek eksenden, tercihen yukarıdan aşağı yapılabilir tasarla; ara yön değiştirme değer katmaz.
- El, alet ve test ucu için erişim ve montajcının birleşme yüzeylerini görmesi sağlanır.
- Parçaların yanlış takılmasını önleyen detaylar, simetri ve pah için
  `knowledge/assembly/poka-yoke-and-assembly-features.md`.
- Parça birleştirmenin kalıp ya da talaşlı imalat maliyetini artırıp artırmadığını ilgili DFM kartıyla kontrol et.
- Daha az parça genelde daha kısa tolerans zinciri demektir; bkz. `knowledge/tolerancing/tolerance-stack-up.md`.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: HKUST = HKUST IELM 317 DFM ders notu (Boothroyd ve
Dewhurst çalışma kitabından), MIT = MIT OCW 2.875 DFA ders notu, PB = PALNI Pressbooks DFMA bölüm 6, ET = Engineering
ToolBox DFA index (tam URL'ler Kaynaklar bölümünde). "(tek kaynak)" işaretli satırlar ikinci kaynakla
doğrulanmadı.

| Değer | Birim | Kaynak |
|---|---|---|
| Tasarım verimliliği: E = 3 × N_min / T_toplam (N_min kuramsal en az parça, T_toplam toplam montaj süresi, s) | oran | HKUST, MIT |
| DFA indeksi: 100 × N_min × t_ideal / T_toplam | % | PB, ET |
| Bir parçanın ideal tutma ve takma süresi: 3 | s | HKUST, MIT, PB |
| İdeal süre daha kesin: 2.93 (genelde 3'e yuvarlanır) | s | PB (tek kaynak) |
| Geleneksel DFA verimliliği: kötü tasarımda yaklaşık 5, iyi tasarımda yaklaşık 30 | % | MIT (tek kaynak) |
| Örnek (pnömatik piston): ilk tasarım verimliliği 0.29 (T_toplam 40.75 s, N_min 4) | oran | HKUST (tek kaynak) |
| Örnek (pnömatik piston): yeniden tasarım verimliliği 0.90 | oran | HKUST (tek kaynak) |
| Örnek piston tablosunda iki vidanın toplam işlem süresi 16.6 (her biri tutma 1.8 + takma 8.0) | s | HKUST (tek kaynak) |
| Örnek: 6 parça, ideal 3 s, toplam 200 s için DFA indeksi 9 | % | ET (tek kaynak) |
| Montaj maliyetinin imalat maliyeti içindeki payı (ders notundaki iddia): 30..50 | % | MIT (tek kaynak) |

Not: ET sayfası ideal durumu ayrıca farklı bir ideal süreyle anlatıyor, örnekte ise tablodaki ideal süreyi
kullanıyor; bu kart HKUST, MIT ve PB'nin verdiği değeri esas alır. El ile tutma ve takma tabloları Boothroyd ve Dewhurst kitabındadır;
bu kartta yoktur.

## Kontrol listesi

- [ ] Montaj ağacı (parça listesi) çıkarıldı ve her parça için üç soru cevaplandı mı?
- [ ] Kuramsal en az parça sayısı ile gerçek parça sayısı karşılaştırıldı mı?
- [ ] Bağlantı elemanı sayısı azaltılabilir mi (tırnak, geçme, birleştirme)?
- [ ] Montaj tek eksenden yapılabiliyor mu, ara yön değiştirme var mı?
- [ ] Her parçaya el ya da aletle erişilebiliyor ve birleşme yeri görülüyor mu?
- [ ] Parça birleştirme imalat maliyetini ve servis edilebilirliği bozmuyor mu?
- [ ] İki tasarım varsa verimlilik ikisi için aynı yöntemle hesaplandı mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

- Montaj ağacından bileşen sayısını programın bileşen listesiyle say; bağlantı elemanlarını ayrı say ve raporda
  ikisini de yaz.
- Her parçanın takılma yönünü montaj kısıtlarından ya da patlatılmış görünüm adımlarından çıkar; farklı takma
  yönlerinin sayısını yaz.
- Takma yolunu kontrol et: parçayı takma ekseni boyunca uzaklaştırıp çakışma ölç; yol boyunca çakışma hacmi
  sıfır olmalı.
- Alet erişimi için vida ekseni boyunca, alet çapı kadar bir silindirin komşu parçalarla çakışmasını ölç.
- Verimlilik hesabında kullanılan süreler CAD'den ölçülmez; kaynağını (tablo, ölçüm) raporda ayrıca yaz.

## Kaynaklar

- HKUST: HKUST IELM 317 ders notu "Design for Manufacturing", Boothroyd ve Dewhurst çalışma kitabından tablolarla:
  https://ieda.ust.hk/dfaculty/ajay/courses/ielm317/lecs/dfm/dfm.pdf
- MIT: MIT OpenCourseWare 2.875, ders 16 DFA notu:
  https://ocw.mit.edu/courses/2-875-mechanical-assembly-and-its-role-in-product-development-fall-2004/319a0f903d70a1a731d869d2a1c70c7c_class16_dfa04.pdf
- PB: "Design for Manufacture and Assembly", bölüm 6, DFA index örneği:
  https://pressbooks.palni.org/designmanufactureassembly/chapter/chapter-6/
- ET: Engineering ToolBox, "DFA, Design for Assembly index":
  https://engineeringtoolbox.com/dfa-design-for-assembly-index-d_1646.html
- Üç soru için ayrıca: Clemson DETC2011-47530 bildirisi:
  https://cecas.clemson.edu/cedar/wp-content/uploads/2017/03/DETC2011-47530.pdf
- Birincil kaynak: Boothroyd ve Dewhurst yönteminin kitabı "Product Design for Manufacture and Assembly".

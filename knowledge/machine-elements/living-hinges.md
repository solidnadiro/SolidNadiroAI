---
id: living-hinges
title: Living hinges · Film menteşeler
domain: machine-elements
summary: Scope of thin flexible hinges moulded or printed in one piece with the part, covering hinge thickness, land length, radii and material choice.
when_to_use: A lid or flap must bend without a separate hinge, in a moulded or 3D printed part.
keywords: [living hinge, film hinge, polypropylene, flip-top, film menteşe, esnek menteşe, kalıp, plastik enjeksiyon]
status: draft
confidence: medium
sources: [https://www.protolabs.com/resources/blog/living-hinge-basics-for-injection-molding/, https://www.3erp.com/design-tips/how-to-design-living-hinges-for-injection-molding-or-3d-printing/, https://www.efunda.com/designstandards/plastic_design/hinge.cfm]
updated: 2026-12-09
---

# Film menteşeler

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Parçayla tek parça kalıplanan ya da basılan ince esnek menteşenin kalınlığını, boyunu ve kavislerini
seçmek.

## Özet

Film menteşe, iki rijit bölümü bağlayan ince ve kısa bir et şerididir. Malzeme menteşe boyunca eğilerek açılıp
kapanır. Enjeksiyon kalıplamada önerilen malzemeler, akışkanlığı ve çekme dayanımı yüksek olan polipropilen
(PP) ve polietilendir (PE); eriyiğin menteşeden düzgün ve tek yönde geçmesi ömrü belirler.

Menteşe üç ölçüyle tanımlanır: kalınlık, menteşe boyu (iki omuz arasındaki düz bölge) ve dış eğilme
tarafındaki kavis. 3B baskıda menteşe kalıplamaya göre daha kalın ve daha büyük kavisle tasarlanır.

## Temel kurallar

- Malzemeyi önce seç: kalıplamada PP ya da PE; 3B baskıda naylon (PA) ya da rijit gövde ile TPU menteşe.
  Daha sert ya da şeffaf bir malzeme gerekiyorsa (ör. K-Resin) menteşe önerilmez; kullanılacaksa kalıptan
  sıcak çıkarken katlanır (PL).
- Menteşenin katlandığı tarafta küçük bir kademe (omuz), karşı tarafta (en çok çekme gerinimi olan taraf) kavis
  ver; keskin köşe çatlak başlatır.
- Yolluğu eriyik menteşeden tek yönde ve düzgün hızla geçecek şekilde yerleştir; menteşe üzerinde birleşme
  izi (knit line) olmamalı.
- Kalıptan çıkar çıkmaz menteşeyi sıcakken birkaç kez katla (EF; en az katlama sayısı Sayılar tablosunda).
- Menteşe kalınlığı bütün boy boyunca sabit olmalı; menteşe et kalınlığına göre çok ince olduğu için dolum
  akışını kısar, yolluğu buna göre yerleştir.
- Sayılar başlangıç değeridir; malzeme tedarikçisiyle ve prototiple doğrula.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: PL = Protolabs film menteşe temelleri, 3E = 3ERP film
menteşe tasarım rehberi, EF = eFunda film menteşe sayfası (tam URL'ler Kaynaklar bölümünde). "(tek kaynak)"
işaretli satırlar ikinci kaynakla doğrulanmadı.

| Değer | Birim | Kaynak |
|---|---|---|
| Kalıplama, menteşe kalınlığı: 0.012 in (yaklaşık 0.30 mm) | in | PL |
| Kalıplama, menteşe kalınlığı: 0.3 | mm | 3E |
| Kalıplama, ezme (coining) sonrası bitmiş kalınlık: 0.25..0.5 | mm | EF (tek kaynak) |
| Kalıplama, menteşe boyu (düz bölge): 0.060 in (yaklaşık 1.5 mm) | in | PL |
| Kalıplama, menteşe boyu: 1.5 | mm | 3E |
| Kalıplama, dış eğilme tarafı kavisi: 0.030 in (yaklaşık 0.76 mm) | in | PL |
| Kalıplama, dış eğilme tarafı kavisi: 0.75 | mm | 3E |
| Kalıplama, katlanan tarafta kademe derinliği: 0.008 | in | PL (tek kaynak) |
| Kalıptan sıcak çıkarken katlama sayısı en az: 2 | adet | EF (tek kaynak) |
| 3B baskı, menteşe kalınlığı: 0.6 | mm | 3E (tek kaynak) |
| 3B baskı, dış eğilme tarafı kavisi: 1.5 | mm | 3E (tek kaynak) |
| Katlanma açısı: 1..180 | derece | PL (tek kaynak) |

Not: PL değerleri inç; mm karşılıkları bilgi için yuvarlanarak verildi ve 3E değerleriyle tutuyor.

## Kontrol listesi

- [ ] Malzeme film menteşeye uygun mu (kalıplamada PP ya da PE)?
- [ ] Menteşe kalınlığı ve boyu Sayılar tablosundaki başlangıç değerlerine yakın mı?
- [ ] Dış eğilme tarafında kavis, katlanan tarafta kademe var mı?
- [ ] Menteşe kalınlığı boy boyunca sabit mi?
- [ ] Yolluk konumu eriyiği menteşeden tek yönde geçiriyor mu; menteşede birleşme izi var mı?
- [ ] Kapalı konumda kapak ile gövde arasında menteşeyi ezmeyecek boşluk var mı?
- [ ] Prototiple katlama ömrü denendi mi?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Menteşeye dik bir kesit al; menteşenin üst ve alt yüzü arasındaki en kısa mesafeyi ölç: kalınlık.
2. Kesiti menteşe boyunca en az üç yerde (iki uç ve orta) tekrarla; kalınlığın sabit olduğunu yaz.
3. Menteşenin iki ucundaki omuz yüzleri arasındaki mesafeyi ölç: menteşe boyu.
4. Dış eğilme tarafındaki kavis yüzünü seç, yarıçapını oku; Sayılar tablosuyla karşılaştır.
5. Katlanan taraftaki kademe derinliğini iki düzlem yüz arası mesafe olarak ölç.
6. Kapağı kapalı konuma döndürdüğün montajda kapak ile gövde arasında girişim hacmini sorgula; sıfır olmalı.

## Kaynaklar

- PL: Protolabs, "Living hinge basics for injection molding":
  https://www.protolabs.com/resources/blog/living-hinge-basics-for-injection-molding/
- 3E: 3ERP, "How to design living hinges for injection molding or 3D printing":
  https://www.3erp.com/design-tips/how-to-design-living-hinges-for-injection-molding-or-3d-printing/
- EF: eFunda, "Living hinge": https://www.efunda.com/designstandards/plastic_design/hinge.cfm

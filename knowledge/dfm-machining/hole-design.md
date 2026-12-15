---
id: hole-design
title: Hole design · Delik tasarımı
domain: dfm-machining
summary: Design rules for drilled, blind, tapped and countersunk holes in machined parts, covering diameters, depths, thread length and tip geometry.
when_to_use: Adding holes to a machined or moulded part.
keywords: [hole, drill, tapped hole, counterbore, delik, havşa, kılavuz]
status: draft
confidence: medium
sources: [https://www.hubs.com/knowledge-base/how-design-parts-cnc-machining/, https://xometry.com/resources/machining/10-tips-improve-cad-cnc-design, https://www.efunda.com/processes/machining/drill_design.cfm, https://www.makerverse.com/resources/best-practices-designing-for-cnc-drilling/, https://www.protolabs.com/resources/blog/cnc-hole-design-through-blind-tapped-and-more/, https://www.xometry.com/resources/machining/threaded-holes/]
updated: 2026-12-09
---

# Delik tasarımı

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Bu kart tek bir konuyu kapsar: Delik tasarımı.

## Özet

Talaşlı imalatta delik en sık kullanılan unsurdur. Standart matkap çapında, sığ ve boydan boya delik ucuzdur;
derin, küçük çaplı, düz tabanlı ya da standart dışı delik özel takım ve süre ister. Kör deliklerde matkap ucu konik
bir dip bırakır; dişli kör deliklerde diş boyunun altına dişsiz bir pay gerekir. Bu kart talaşlı imalat kaynaklarına
dayanır; kalıplanan parçalarda delik kuralları kalıp kartlarına bakılarak ayrıca doğrulanmalıdır.

## Temel kurallar

- Delik çapını standart matkap ölçüsünden seç; standart dışı çap parmak freze ile interpolasyon ya da özel matkap ister.
- Delik derinliğini çapa göre sınırla; mümkünse boydan boya delik kullan.
- Kör deliği istenen işlevsel derinlikten daha derin del; talaş ve matkap ucu için pay bırak.
- Düz taban şart değilse kör delik dibini matkap ucu konisiyle modelle; düz taban ayrı işlem ister.
- Matkap giriş ve çıkış yüzleri delik eksenine dik olsun.
- Diş boyunu yalnız bağlantının gerektirdiği kadar ver; yükü ilk birkaç diş taşır.
- Kör dişli delikte diş boyunun altında dişsiz pay bırak; teknik resimde hem delme hem diş derinliğini yaz.
- Deliği kenara çok yakın koyma; diş kenardan taşabilir. Gerekirse göbek (boss) ekle.
- Havşa açısını kullanılacak vida başının standardına göre seç.

## Sayılar

Her satırda birim ve kaynak zorunlu.

| Değer | Birim | Kaynak |
|---|---|---|
| Delik derinliği önerilen 4 x çap, tipik 10 x çap, yapılabilir 40 x çap | oran | Hubs, How to design parts for CNC machining |
| Delik derinliğini 4 x çapla sınırla; ek maliyetle 10 x çapa kadar | oran | Xometry, 10 tips to improve CAD for CNC |
| Derinlik / çap oranı 3'ten büyük derin dar deliklerden kaçın | oran | eFunda, Drilling design guidelines |
| En küçük delik çapı önerilen 2.5 (altı mikro işleme sayılır) | mm | Hubs, How to design parts for CNC machining |
| Diş ölçüsü önerilen M6 ve üstü, kılavuzla M2'ye kadar (Hubs); M6'ya kadar kılavuz, üstünde tek ağızlı takım (Xometry) | metrik diş | Hubs, How to design parts for CNC machining; Xometry, Threaded holes |
| Kör delik bitmiş delikten %25 daha derin delinmeli | % | eFunda, Drilling design guidelines |
| Matkap ucu açısı 118, paslanmaz çelikte 140 | ° | Makerverse, Best practices designing for CNC drilling |
| Diş boyu en az 1.5 x, önerilen 3 x nominal çap | oran | Hubs, How to design parts for CNC machining |
| Diş boyu 2 x delik çapından uzun olmamalı | oran | Xometry, 10 tips to improve CAD for CNC |
| Kör dişli delikte dibe dişsiz pay: 1.5 x nominal çap (M6 altı kılavuz) | oran | Hubs, How to design parts for CNC machining |
| Kör dişli delikte dibe dişsiz pay en az 0.5 x çap | oran | Xometry, 10 tips to improve CAD for CNC |
| Yaygın havşa açıları 82, 90 ve 100 | ° | Protolabs, CNC hole design |

Derinlik sınırında kaynaklar farklıdır: Hubs ve Xometry önerilen ve ek maliyetli iki kademe verir, eFunda daha
tutucu tek bir sınır verir. Diş boyunda Hubs alt ve önerilen değer, Xometry üst sınır verir. Dişsiz payda Hubs
kılavuzla açılan küçük dişler için daha büyük pay ister. En küçük çapta Makerverse rahat üretim için Hubs'tan biraz
daha büyük bir çap önerir; bu kartta Hubs değeri kullanıldı.

## Kontrol listesi

- [ ] Delik çapları standart matkap ölçülerinden mi
- [ ] Derinlik / çap oranı sınırda mı; derin delikler boydan boya yapılabilir mi
- [ ] Kör deliklerde matkap ucu konisi ve talaş payı modellendi mi
- [ ] Giriş ve çıkış yüzleri delik eksenine dik mi
- [ ] Diş boyu sınırlar arasında mı; kör dişli delikte dişsiz pay var mı
- [ ] Teknik resimde kör dişli delik için hem delme hem diş derinliği yazıldı mı
- [ ] Delikler kenara çok yakın değil mi; gerekiyorsa göbek eklendi mi
- [ ] Havşa açısı vida başı standardıyla uyumlu mu

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Delik çapı: delik silindir yüzünün yarıçapını topoloji sorgusundan oku, çapı iki katı olarak yaz; standart matkap
   listesiyle karşılaştır.
2. Derinlik: giriş yüzü ile delik dibi (kör delikte koninin başladığı düzlem ve uç noktası ayrı ayrı) arası mesafeyi
   eksen boyunca ölç; derinlik / çap oranını hesapla, hesabı rapora yaz.
3. Matkap ucu: kör delik dibindeki konik yüzün tepe açısını oku.
4. Dişli delik: diş unsurunun diş derinliğini ve delme derinliğini ayrı oku; farkı (dişsiz pay) hesapla ve nominal
   çapa oranla.
5. Dik giriş: delik ekseni ile giriş yüzü normali arasındaki açıyı ölç.
6. Kenar mesafesi: delik ekseni ile en yakın dış yüz arası mesafeyi ölç, yarıçapı çıkararak kalan et kalınlığını hesapla.
7. Havşa: konik havşa yüzünün tepe açısını ve en büyük çapını oku.
8. Ölçümü tablodaki satırla karşılaştır, satır kaynağını rapora yaz.

## Kaynaklar

- Hubs, How to design parts for CNC machining: https://www.hubs.com/knowledge-base/how-design-parts-cnc-machining/
- Xometry, 10 tips to improve your CAD designs for CNC machining: https://xometry.com/resources/machining/10-tips-improve-cad-cnc-design
- eFunda, Drilling design guidelines: https://www.efunda.com/processes/machining/drill_design.cfm
- Makerverse, Best practices designing for CNC drilling: https://www.makerverse.com/resources/best-practices-designing-for-cnc-drilling/
- Protolabs, CNC hole design: through, blind, tapped and more: https://www.protolabs.com/resources/blog/cnc-hole-design-through-blind-tapped-and-more/
- Xometry, Threaded holes: https://www.xometry.com/resources/machining/threaded-holes/

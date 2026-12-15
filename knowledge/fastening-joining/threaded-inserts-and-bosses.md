---
id: threaded-inserts-and-bosses
title: Threaded inserts and bosses · Dişli insertler ve vida kuleleri
domain: fastening-joining
summary: Scope of heat-set, press-in and moulded-in inserts and the bosses that hold them, with hole size, hole depth and boss wall rules.
when_to_use: Designing a screw boss or choosing an insert for a plastic or printed part.
keywords: [threaded insert, heat-set insert, boss, insert, ultrasonic insert, vida kulesi, dişli burç, ısıl insert]
status: draft
confidence: medium
sources: [https://3djake.com/cnc-kitchen/threaded-inserts-m3-standard, https://qidi3d.com/blogs/guides/heat-set-inserts-3d-prints, https://www.spirol.com/resources/white-papers/how-to-design-the-proper-hole-for-heat-ultrasonic-inserts/, https://www.prusa3d.com/en/product/threaded-inserts-m3-standard-100-pcs/]
updated: 2026-12-09
---

# Dişli insertler ve vida kuleleri

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Plastik ya da 3B baskı parçada ısıl (heat-set) ya da ultrasonik dişli insert için delik çapını,
delik derinliğini ve vida kulesi (boss) et kalınlığını seçmek.

## Özet

Isıl insert, ısıtılmış bir uçla plastik deliğe bastırılan pirinç bir burçtur; eriyen plastik insertin dış
tırtıllarını sarar ve soğuyunca kilitler. Delik insertin dış çapından küçük açılır; ne kadar küçük olacağı
insertin modeline bağlıdır. Bu yüzden delik "M3" etiketine göre değil, kullanılan insertin üretici
verisine göre ölçülendirilir.

Vida kulesi, insertin çevresinde yeterli plastik bırakacak kadar kalın olmalıdır; aksi halde çekme ve
döndürme dayanımı düşer ya da kule çatlar.

## Temel kurallar

- Delik çapını insertin üretici tablosundan al; aynı vida boyutunda farklı insertlerin dış çapı ve boyu farklıdır.
- 3B baskıda delik basıldığında küçülebilir; birkaç çapta deneme deliği bas ve rahat takılanı seç.
- Kör delik insertten derin olmalıdır: eriyen plastik ve vidanın ucu için yer kalır. Vida insertten uzun
  çıkıyorsa deliği daha da derin aç.
- Kule dış çapını insert çapının katı olarak seç (Sayılar tablosu); kalan radyal et = (kule dış çapı eksi
  insert dış çapı) / 2.
- Düz delikte koniklik çok küçük tutulur; konik delik kullanan insertlerde üreticinin koniklik açısını uygula.
- Cam ya da mineral dolgulu plastikte deliği büyüt (Sayılar tablosu).
- Takılan insert yüzeyle aynı hizada olmalıdır; dışarı taşma sınırlıdır.
- Havya sıcaklığını filamentin baskı sıcaklığına göre seç ve önce artık bir parçada dene.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: CK = CNC Kitchen insert tablosu (3DJake ürün sayfası),
QD = Qidi heat-set insert rehberi, SP = SPIROL ısıl ve ultrasonik insert deliği teknik yazısı,
PR = Prusa CNC Kitchen insert ürün sayfası (tam URL'ler Kaynaklar bölümünde). "(tek kaynak)" işaretli satırlar
tek kaynağa dayanır.

| Değer | Birim | Kaynak |
|---|---|---|
| M3x5.7 insert (CNC Kitchen standart): dış çap 4.6, delik 4.0 | mm | CK, QD |
| M3x5.7 insert en az et kalınlığı 1.6 | mm | CK (tek kaynak) |
| M4x8.1 insert: dış çap 6.3 | mm | CK, QD |
| M4x8.1 insert delik 5.6, en az et 2.1 | mm | CK (tek kaynak) |
| M4x8.1 insert delik 5.7 | mm | QD (tek kaynak, CK 5.6 veriyor) |
| M5x9.5 insert: dış çap 7.1 | mm | CK, QD |
| M5x9.5 insert delik 6.4, en az et 2.6 | mm | CK (tek kaynak) |
| M5x9.5 insert delik 6.5 | mm | QD (tek kaynak, CK 6.4 veriyor) |
| Delik derinliği: insert boyu + 1 | mm | QD (tek kaynak, üretici önerisi olarak aktarıyor) |
| Delik derinliği: en az insert boyu + 2 diş hatvesi | hatve | SP (tek kaynak) |
| Kule dış çapı (ya da et): insert çapının 2..3 katı; büyük insertte kat azalır | çap katı | SP (tek kaynak) |
| Düz delikte en büyük koniklik 1, konik delikte 8 (ikisi de tepe açısı) | derece | SP (tek kaynak) |
| Takılı insertin yüzeyden en çok taşması 0.13 | mm | SP (tek kaynak) |
| Dolgulu plastikte delik büyütme: yüzde 15 ve üstü dolguda +0.08, yüzde 35 ve üstünde +0.15 | mm | SP (tek kaynak) |
| Havya sıcaklığı: filament baskı sıcaklığı + 10..20 | °C | QD, PR |

Not: CK tablosunda M2.5, M6 ve M8 satırlarında satır kayması şüphesi görüldü (M2.5 değerleri M3 ile aynı,
M8 satırında merkez çapı dış çaptan büyük). Bu satırlar karta konmadı. Değerler CNC Kitchen insertlerine
aittir; başka marka insertte o üreticinin tablosu kullanılır.

## Kontrol listesi

- [ ] Kullanılan insertin markası, modeli ve boyu belli mi; delik çapı o insertin tablosundan mı?
- [ ] Delik derinliği insert boyundan uzun mu; vida ucu için yer var mı?
- [ ] Kule dış çapı insert çapının önerilen katında mı; kalan radyal et en az et değerinin üstünde mi?
- [ ] Dolgulu malzemede delik büyütmesi uygulandı mı?
- [ ] Delik ağzında insertin oturmasını kolaylaştıran pah ya da havşa var mı (insert başlıklıysa havşa)?
- [ ] 3B baskıda deneme deliği basılıp çap doğrulandı mı?
- [ ] Kule tabanında çökme (sink) ve çatlamayı önleyecek et oranı ve köşe yuvarlatması var mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Insert deliğinin silindirik yüzünü seç, yarıçapı sorgula, ikiyle çarp ve tablodaki delik çapıyla karşılaştır.
2. Delik ağzından delik dibine (düz taban ya da koni başlangıcı) mesafeyi ölç; insert boyuyla ve derinlik
   kuralıyla karşılaştır.
3. Kule dış silindirinin yarıçapını sorgula; kule dış çapını insert dış çapına böl ve çap katını yaz.
4. Kalan radyal eti hesapla: (kule dış çapı eksi insert dış çapı) / 2. Ayrıca kesit alıp deliğin yüzeyi ile
   kulenin dış yüzü arasındaki en kısa mesafeyi ölç; ikisi tutmalı.
5. Delik ve kule eksenlerinin eş eksenli olduğunu eksenler arası mesafeyle kontrol et (kayık delik eti inceltir).
6. Konik delik modellendiyse iki farklı derinlikte çap ölçüp tepe açısını hesapla.

## Kaynaklar

- CK: CNC Kitchen threaded inserts tablosu, 3DJake ürün sayfası: https://3djake.com/cnc-kitchen/threaded-inserts-m3-standard
- QD: Qidi, "Heat-Set Inserts for 3D Prints: Hole Sizing, Installation, and Common Fixes":
  https://qidi3d.com/blogs/guides/heat-set-inserts-3d-prints
- SP: SPIROL, "How to design the proper hole for heat / ultrasonic inserts":
  https://www.spirol.com/resources/white-papers/how-to-design-the-proper-hole-for-heat-ultrasonic-inserts/
- PR: Prusa, CNC Kitchen threaded inserts M3 ürün sayfası (havya sıcaklığı): https://www.prusa3d.com/en/product/threaded-inserts-m3-standard-100-pcs/
- Kesin değerler için kullanılan insertin üretici veri sayfası esas alınır.

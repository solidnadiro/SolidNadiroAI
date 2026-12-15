---
id: rivets-and-clinching
title: Rivets and clinching · Perçin ve kenet birleştirme
domain: fastening-joining
summary: Scope of blind rivets, rivet nuts and clinching for sheet parts, with hole size, edge distance, pitch and grip rules.
when_to_use: Joining sheet metal without welding or screws.
keywords: [rivet, blind rivet, pop rivet, clinching, rivet nut, perçin, kör perçin, perçin somun, kenetleme, sac birleştirme]
status: draft
confidence: low
sources: [https://www.hansonrivet.com/blind-rivet-design-guide, https://worldrivet.com/?p=16146, https://www.fastenersuperstore.com/product_specs/rivets-blind-aluminum-steel-dome-standard, https://www.twi-global.com/technical-knowledge/faqs/faq-what-are-the-main-joint-design-considerations-for-clinch-joining, https://tox.com/en-en/technologies/clinching/clinching]
updated: 2026-12-09
---

# Perçin ve kenet birleştirme

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Sac parçaları kaynak ya da vida olmadan kör perçin veya kenetleme (clinching) ile birleştirirken
delik çapını, kenar mesafesini, adımı ve perçin boyunu seçmek.

## Özet

Kör (pop) perçin tek taraftan takılır: perçin deliğe girer, mandrel çekilir ve kör tarafta ikinci başı
oluşturup kopar. Perçin, birleştirilen sacların toplam kalınlığına (grip) göre seçilir; delik perçin
gövdesinden biraz büyük açılır.

Kenetlemede (clinching) zımba ve kalıp, sacları ek eleman olmadan yerel olarak şekillendirip birbirine
kilitler. İki taraftan takım erişimi ve açık flanş gerekir.

## Temel kurallar

- Perçini toplam sac kalınlığına göre seç; toplam kalınlık perçinin grip aralığının ortasına yakın olsun.
- Delik çapını perçin üreticisinin tablosundan al: küçük delikte perçin girmez, büyük delikte kesme ve çekme
  dayanımı düşer, perçin saclar arasında şişebilir.
- Perçin merkezinden kenara mesafe ve perçinler arası adım perçin çapının katı olarak verilir (Sayılar tablosu);
  alüminyum ve magnezyum gibi yumuşak saclarda kenar mesafesini artır.
- Sac kalınlığı toleransını ve kaplama kalınlığını grip hesabına kat.
- Kenetlemede kenar mesafesi zımba çapına, kenet aralığı kenet (düğme) çapına göre verilir.
- Kenetlemede flanş, oluşan düğmeyi alacak kadar geniş olmalı; takım için iç flanş kenarına da yer bırak.
- Eski bir kenetin üstüne ya da yakınına yeni kenet koyma: çevredeki malzeme pekleşmiştir.
- Kenetleme boşluk kapatmaz: sacları sıkıca oturt.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: HR = Hanson Rivet kör perçin tasarım rehberi,
WR = World Rivet rehberi, IFI = Fastener SuperStore alüminyum gövdeli kör perçin veri sayfası (IFI-114, 2015),
TWI = TWI kenetleme tasarım SSS, TOX = TOX Clinching sayfası (tam URL'ler Kaynaklar bölümünde).
D perçin gövde çapıdır. "(tek kaynak)" işaretli satırlar tek kaynağa dayanır.

| Değer | Birim | Kaynak |
|---|---|---|
| Perçin merkezinden sac kenarına en az 2 x D | çap katı | HR, WR |
| Yumuşak saclarda (alüminyum, magnezyum) kenar mesafesi en az 2.5 x D | çap katı | WR (tek kaynak) |
| Perçin adımı (merkezden merkeze) en az 3 x D | çap katı | WR (tek kaynak; aynı kaynak başka bölümde 2.5 x D diyor) |
| Sıra aralığı en az 2.5 x D | çap katı | WR (tek kaynak) |
| Delik çapı: perçin gövde çapı + 0.08..0.13 | mm | WR (tek kaynak) |
| 1/8 in perçin (gövde 0.122 in): en büyük delik 0.133 in, matkap #30 | in | IFI (tek kaynak) |
| 5/32 in perçin (gövde 0.153 in): en büyük delik 0.164 in, matkap #20 | in | IFI (tek kaynak) |
| 3/16 in perçin (gövde 0.183 in): en büyük delik 0.196 in, matkap #11 | in | IFI (tek kaynak) |
| Toplam sac kalınlığı grip aralığının ortasının ±10'u içinde | % | WR (tek kaynak; aynı kaynak başka bölümde ±15 diyor) |
| Kenetleme: kenet merkezinden flanş dış kenarına 1.5 x zımba çapı | çap katı | TWI (tek kaynak) |
| Kenetleme: kenetler arası en az 2..3 x düğme çapı | çap katı | TWI (tek kaynak) |
| Kenetleme: tek sac 0.1 mm'den başlayarak toplam sac kalınlığı en çok 20 | mm | TOX (tek kaynak) |
| Kenetlenebilen sac çekme dayanımı en çok 800 | N/mm² | TOX (tek kaynak) |

Not: IFI satırları inç cinsindendir; mm için 25.4 ile çarp (ör. 0.133 in yaklaşık 3.38 mm). Veri sayfası
yalnız en büyük deliği veriyor; en küçük delik gövde çapından küçük olamaz. Metrik perçin için kullanılan
perçinin üretici tablosu esas alınır.

## Kontrol listesi

- [ ] Perçin tipi, malzemesi, gövde çapı ve grip aralığı belli mi?
- [ ] Toplam sac kalınlığı (tolerans ve kaplama dahil) grip aralığının ortasına yakın mı?
- [ ] Delik çapı üretici tablosundan mı alındı?
- [ ] Kenar mesafesi, adım ve sıra aralığı en az değerlerin üstünde mi?
- [ ] Yumuşak sacta kenar mesafesi artırıldı mı?
- [ ] Kenetlemede iki taraftan takım erişimi ve yeterli flanş genişliği var mı?
- [ ] Kenet kenar mesafesi ve kenet aralığı zımba ve düğme çapına göre kontrol edildi mi?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Perçin deliğinin silindirik yüzünü seç, yarıçapı sorgula, ikiyle çarp ve tablodaki delik çapıyla karşılaştır.
2. Delik ekseninden en yakın sac kenarına dik mesafeyi ölç; delik çapına (ya da perçin gövde çapına) bölüp
   çap katını yaz.
3. Komşu iki delik ekseni arasındaki mesafeyi ölç ve adımı çap katı olarak yaz; sıralar arası mesafeyi de aynı yolla ölç.
4. Montajda birleşen sacların toplam kalınlığını delik bölgesinde dış yüzden dış yüze ölç; perçinin grip
   aralığıyla karşılaştır.
5. Kenetleme noktası modellendiyse (ya da işaret noktası olarak) noktadan flanş dış kenarına ve komşu noktaya
   mesafeyi ölç; zımba ve düğme çapına bölüp tabloyla karşılaştır.

## Kaynaklar

- HR: Hanson Rivet, "Blind rivet design guide": https://www.hansonrivet.com/blind-rivet-design-guide
- WR: World Rivet, kör perçin tasarım rehberi: https://worldrivet.com/?p=16146
- IFI: Fastener SuperStore, alüminyum gövdeli, çelik mandrelli kubbe başlı kör perçin veri sayfası (IFI-114, 2015):
  https://www.fastenersuperstore.com/product_specs/rivets-blind-aluminum-steel-dome-standard
- TWI: TWI, "What are the main joint design considerations for clinch joining?":
  https://www.twi-global.com/technical-knowledge/faqs/faq-what-are-the-main-joint-design-considerations-for-clinch-joining
- TOX: TOX PRESSOTECHNIK, Clinching: https://tox.com/en-en/technologies/clinching/clinching
- Kesin değerler için kullanılan perçinin ya da kenetleme takımının üretici verisi esas alınır.

---
id: cable-and-connector-openings
title: Cable and connector openings · Kablo ve konnektör açıklıkları
domain: enclosures
summary: Scope of cut-outs, glands and strain relief for cables and connectors.
when_to_use: Adding openings for connectors, buttons or cables, or sizing a cable gland hole in an enclosure wall.
keywords: [connector, cable gland, strain relief, cut-out, panel hole, konnektör, kablo rakoru, kablo girişi, panel deliği, gerilim giderici]
status: draft
confidence: medium
sources: [https://contentmedia.lappcdn.com/e/lapp/M54SitxM8Gk9LnRHkhruMw~~, https://t3.lappcdn.com/fileadmin/DAM/Miltronic_LV_LT_EE/testfolder/FAQ/T21_Thread_Dimensions_Tightening_Torque_Values_and_Dimensions_for_Cable_Glands.pdf, https://www.hummel.com/fileadmin/pim_import/Datenblaetter/1209200150_EN.pdf, https://www.pcbway.com/blog/PCB_Design_Layout/PCB_Enclosure_Design_Guide_Materials_IP_Ratings_and_DFM_Considerations_3349fb77.html, https://www.venture-mfg.com/pcb-enclosure-design/]
updated: 2026-12-09
---

# Kablo ve konnektör açıklıkları

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Kutu duvarına kablo rakoru, konnektör ve buton açıklığını doğru çap ve boşlukla modellemek.

## Özet

Kablo rakorları metrik ince dişlidir (EN 60423, rakor standardı IEC 62444 ve eski EN 50262). Rakor duvara iki
yolla bağlanır: düz geçiş deliği ve içeriden somun, ya da duvara açılmış diş. Geçiş deliği çapı rakor
üreticisinin tablosundan okunur; aynı üretici bile farklı yıllarda farklı tolerans vermiştir (Sayılar).

Konnektör ve buton açıklıkları parçanın gövde ölçüsünden biraz büyük açılır. Dairesel açıklıkta boşluk çapa,
dikdörtgen açıklıkta her kenara eklenir.

## Temel kurallar

- Rakor delik çapını katalog tablosundan al, kendi tahminini yazma. Seçilen rakorun veri sayfası esastır.
- Duvar kalınlığı rakorun diş boyundan küçük olmalı; yoksa içeriden somun takılamaz. Diş boyu ürün veri
  sayfasındadır.
- Rakorun dış contası düz ve temiz bir yüzeye oturmalı. Delik çevresinde rakor flanşı ve somun için düz alan
  bırak; nervür, kalıp ayrım çizgisi ya da yazı bu alana girmesin.
- Somun ve anahtar için içeride ve dışarıda yer bırak: rakor anahtar ağzı ölçüsü veri sayfasındadır.
- Kablo rakoru gerilim gidericidir; kablo çekildiğinde yük konnektöre ya da lehim noktasına geçmemelidir.
- Konnektör açıklığında ayrıca panel montaj somunu, conta ve konnektörün kart üzerindeki konum toleransı hesaba
  katılır; tolerans zinciri için `knowledge/tolerancing/tolerance-stack-up.md`.
- Su ve toz koruması isteniyorsa açıklık contası ve IP sınıfı için `knowledge/machine-elements/ip-ratings.md`
  ve `knowledge/machine-elements/seals-and-gaskets.md` kartlarına bak.
- Ekranlı (EMC) kutuda kablo açıklığı bir sızıntı yoludur; bkz. `knowledge/enclosures/emc-basics.md`.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: LAPP-A = Lapp T21 tablosu, IEC 62444 sürümü;
LAPP-B = Lapp T21 tablosu, EN 50262 sürümü; HUM = Hummel HSK-K veri sayfası; PCBW = PCBWay kutu tasarım rehberi;
VEN = Venture Mfg PCB kutu tasarımı (tam URL'ler Kaynaklar bölümünde). "(tek kaynak)" işaretli satırlar ikinci
kaynakla doğrulanmadı.

| Değer | Birim | Kaynak |
|---|---|---|
| Rakor geçiş deliği (IEC 62444 için): M12 12.0 +0.2, M16 16.0 +0.2, M20 20.0 +0.2, M25 25.0 +0.2 | mm | LAPP-A |
| Rakor geçiş deliği (IEC 62444 için): M32 32.0 +0.3, M40 40.0 +0.3, M50 50.0 +0.4 | mm | LAPP-A |
| Rakor geçiş deliği (EN 50262 için, eski tablo): M12 12.3 -0.2, M16 16.3 -0.2, M20 20.3 -0.2, M25 25.3 -0.2 | mm | LAPP-B |
| Rakor geçiş deliği (EN 50262 için, eski tablo): M32 32.3 -0.2, M40 40.4 -0.3, M50 50.4 -0.3 | mm | LAPP-B |
| Rakor dişi hatvesi M12..M50: 1.5 | mm | LAPP-A, LAPP-B |
| Örnek rakor HSK-K M20 × 1.5: diş boyu 9, kablo çapı aralığı 6..12 | mm | HUM (tek kaynak, tek ürün) |
| Örnek rakor HSK-K M20 × 1.5: sıkma momenti 4.5 | N·m | HUM (tek kaynak, tek ürün) |
| Dairesel konnektör açıklığı: konnektör çapından 0.2..0.3 büyük | mm | PCBW |
| Delik çevresinde bırakılacak tolerans: 0.2..0.3 | mm | VEN |
| Dikdörtgen konnektör açıklığı: her kenarda yaklaşık 1 boşluk | mm | PCBW (tek kaynak) |

Not: LAPP-A ve LAPP-B aynı üreticinin iki ayrı tablosu; delik tolerans bandı farklı (biri alt sınırı nominal
alıyor, diğeri üst sınırı nominalin biraz üstünde tutuyor). İki band M12..M25 için birbirine değiyor; seçilen
rakorun güncel veri sayfasını esas al.

## Kontrol listesi

- [ ] Rakor modeli seçildi ve geçiş deliği çapı o rakorun veri sayfasından alındı mı?
- [ ] Duvar kalınlığı rakor diş boyundan küçük mü, somun içeriden takılabiliyor mu?
- [ ] Rakor flanşı ve contası için delik çevresinde düz alan var mı?
- [ ] Anahtar ve somun için içeride ve dışarıda yer var mı, komşu rakorlar birbirine çarpıyor mu?
- [ ] Kablo çapı rakorun sızdırmazlık aralığı içinde mi?
- [ ] Konnektör açıklığı konnektör ölçüsünden kaynaktaki boşluk kadar büyük mü?
- [ ] Konnektörün kart üzerindeki konum toleransı ile açıklık boşluğu uyumlu mu?
- [ ] IP ya da EMC gereksinimi varsa açıklık contası ve iletken bağlantı tasarlandı mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

- Rakor deliğinin silindirik yüzünü seç, topoloji sorgusundan yarıçapı oku, ikiyle çarp; tablodaki delik
  çapı bandıyla karşılaştır.
- Delik ekseninde duvar kalınlığını iki düzlem yüz arası mesafeyle ölç; rakorun diş boyuyla karşılaştır.
- Delik ekseninden en yakın nervüre, köşeye ve komşu deliğe mesafeyi ölç; rakor flanşı ya da somun dış
  çapının yarısından büyük olduğunu yaz.
- Konnektör açıklığında açıklık kenarı ile konnektör gövdesi arasındaki mesafeyi montajda her kenarda ölç;
  dairesel açıklıkta açıklık çapı eksi konnektör çapını hesapla.
- Montajda kart konnektörü ile açıklık arasında çakışma hacmini ölç; sıfır olmalı.

## Kaynaklar

- LAPP-A: Lapp, "T21 Technical Tables, Thread dimensions for cable glands" (IEC 62444):
  https://contentmedia.lappcdn.com/e/lapp/M54SitxM8Gk9LnRHkhruMw~~
- LAPP-B: Lapp, "T21 Thread Dimensions, Tightening Torque Values and Dimensions for Cable Glands" (EN 50262):
  https://t3.lappcdn.com/fileadmin/DAM/Miltronic_LV_LT_EE/testfolder/FAQ/T21_Thread_Dimensions_Tightening_Torque_Values_and_Dimensions_for_Cable_Glands.pdf
- HUM: Hummel, HSK-K 1209200150 veri sayfası:
  https://www.hummel.com/fileadmin/pim_import/Datenblaetter/1209200150_EN.pdf
- PCBW: PCBWay, "PCB Enclosure Design Guide":
  https://www.pcbway.com/blog/PCB_Design_Layout/PCB_Enclosure_Design_Guide_Materials_IP_Ratings_and_DFM_Considerations_3349fb77.html
- VEN: Venture Mfg, "PCB enclosure design": https://www.venture-mfg.com/pcb-enclosure-design/
- Resmi değerler için EN 60423 ve IEC 62444 ile rakor üreticisinin güncel veri sayfası esas alınır.

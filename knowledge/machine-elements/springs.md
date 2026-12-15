---
id: springs
title: Springs · Yaylar
domain: machine-elements
summary: Scope of helical compression springs and other spring types, covering spring index, solid height, buckling and stress limits.
when_to_use: Choosing or designing a spring or modelling the space a spring needs.
keywords: [spring, compression spring, spring index, buckling, solid height, yay, basma yayı, çekme yayı, burulma yayı, yay indeksi]
status: draft
confidence: medium
sources: [https://www.toolgrit.com/guides/compression-spring-design-guide, https://amesweb.info/MechanicalSprings/compression-spring-calculator.aspx, https://help.autodesk.com/cloudhelp/2026/ENU/Inventor-Help/files/GUID-41BD02C6-72C6-40F4-80C8-AE2C3B80BF09.htm, https://www.efunda.com/designstandards/springs/spring_buckling.cfm, https://www.leespring.com/sites/default/files/pdf/Lee%20Spring%20-%20WhitePaper%20-%20Spring%20Design%20General%20Consideration_US.pdf, https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/4_3.pdf]
updated: 2026-12-09
---

# Yaylar

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Helisel basma yayını seçerken ve yayın yerini modellerken indeks, blok boyu, burkulma ve gerilme
sınırlarını kontrol etmek.

## Özet

Helisel basma yayı tel çapı d, ortalama sarım çapı D, serbest boy, aktif sarım sayısı ve uç biçimiyle tanımlanır.
Yay indeksi C = D / d imalat kolaylığını etkiler; önerilen aralık Sayılar tablosundadır. Bütün sarımlar birbirine değdiğinde yay blok boyuna (solid height) gelir; yük
konumları blok boyunun üstünde kalmalıdır.

Uzun ve ince yay yük altında yana bükülür (burkulma). Burkulma, serbest boyun ortalama çapa oranına ve uç
koşullarına bağlıdır; yay bir mil üzerinde ya da bir delik içinde kılavuzlanarak önlenebilir. Çekme, burulma ve
yaprak yaylar için bu kartta sayı yok.

## Temel kurallar

- İndeksi önerilen aralıkta tut (Sayılar tablosu); dışına çıkıyorsan tel çapını ya da sarım çapını değiştir.
- Yük konumları blok boyunun üstünde olmalı; blok boyuna toleransla birlikte pay bırak.
- Yay basıldıkça dış çapı büyür: delik içinde çalışan yayda deliği en büyük dış çapa göre, mil üzerinde çalışan
  yayda mili en küçük iç çapa göre boyutlandır.
- Serbest boy ortalama çapa göre uzunsa burkulmayı kontrol et ya da yayı kılavuzla.
- Yük konumundaki ve blok boyundaki gerilme, tel malzemesinin çekme dayanımına oranla kontrol edilir; oran
  yüksekse yaya oturtma işlemi (set) ya da yeniden tasarım gerekir (Sayılar tablosu).
- Uç biçimi toplam sarım sayısını ve blok boyunu değiştirir: kapalı ve taşlanmış uç her iki uçta birer ölü sarım
  ekler.
- Hızlı tekrarlı harekette yayın doğal frekansı hareket frekansından yeterince yüksek olmalı.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: TG = ToolGrit basma yayı rehberi, AW = Amesweb basma
yayı hesaplayıcısı, AD = Autodesk Inventor metrik basma yayı formülleri, EF = eFunda yay burkulması, LS = Lee
Spring genel tasarım notu, NP = NPTEL helisel yay tasarımı ders notu (tam URL'ler Kaynaklar bölümünde).
"(tek kaynak)" işaretli satırlar ikinci kaynakla doğrulanmadı.

| Değer | Birim | Kaynak |
|---|---|---|
| Yay indeksi C = D / d, pratik aralık: 4..12 | birimsiz | TG, AW |
| Yay indeksi, ideal aralık: 6..10 | birimsiz | TG (tek kaynak) |
| Yay indeksi, Inventor hesap sınırı: 4..16 | birimsiz | AD |
| Burkulma riski, kılavuzsuz yay: serbest boy / ortalama çap 4 üstü | birimsiz | TG; EF 4..5 |
| Kılavuzlu yayda kabul edilen serbest boy / ortalama çap: 5..6 | birimsiz | TG (tek kaynak) |
| Çelik yayda mutlak kararlılık: serbest boy, 2.63 × D / α değerinden küçük | birimsiz | NP (tek kaynak) |
| Uç sabiti α: iki uç sabit ve düz 0.5; sabit ve mafsallı 0.707; iki uç mafsallı 1; bir uç serbest 2 | birimsiz | AW (tek kaynak) |
| Blok boyunun en büyük değeri için nominal blok boyuna eklenen pay: 5 | % | LS (tek kaynak) |
| Yük konumunda ya da blok boyunda gerilme, çekme dayanımının 40 üstü: oturtma (set) düşün | % | LS (tek kaynak) |
| Aynı oran 60 üstü: yeniden tasarım | % | LS (tek kaynak) |
| Kapalı ve taşlanmış uç: toplam sarım = aktif sarım + 2 | sarım | LS (tek kaynak) |
| Uç yüzlerinin eksene diklik toleransı, standart en çok: 3 | derece | LS (tek kaynak) |
| Inventor sınırı: aktif sarım en az 2; serbest boy D..10 D | sarım, mm | AD (tek kaynak) |
| Doğal frekans, hareket frekansının katı: 15..20 | kat | NP (tek kaynak) |

## Kontrol listesi

- [ ] Yay indeksi önerilen aralıkta mı?
- [ ] Bütün yük konumları en büyük blok boyunun üstünde mi?
- [ ] Delik içinde çalışan yayda basılmış dış çap için boşluk, mil üzerinde iç çap için boşluk var mı?
- [ ] Serbest boy / ortalama çap oranı burkulma sınırına göre kontrol edildi mi; gerekiyorsa kılavuz var mı?
- [ ] Yük konumundaki ve blok boyundaki gerilme oranı hesaplandı mı?
- [ ] Uç biçimi (kapalı, taşlanmış) seçildi ve sarım sayısı buna göre hesaplandı mı?
- [ ] Tekrarlı harekette doğal frekans kontrol edildi mi?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Yay yuvasının (delik ya da mil) silindir yüzünün yarıçapını sorgula, ikiyle çarp; yayın dış ve iç çapıyla
   karşılaştır ve radyal boşluğu hesapla.
2. Yayın oturduğu iki yüz arasındaki mesafeyi her çalışma konumunda (montaj, en çok basılmış) ölç; bu mesafeler
   yayın çalışma boylarıdır.
3. En kısa çalışma boyunu yayın en büyük blok boyuyla karşılaştır; fark sıfırdan büyük olmalı.
4. Yay modelliyse helis yüzünden tel çapını ve sarım çapını ölç, indeksi hesapla ve hesabı göster.
5. Serbest boyu ortalama çapa bölerek burkulma oranını hesapla; kılavuz varsa kılavuz boyunu ölçüp yaz.
6. Yay basitleştirilmiş silindir olarak modelliyse raporda bunu söyle; sarım ölçüleri o zaman katalogdan gelir.

## Kaynaklar

- TG: ToolGrit, "Compression spring design guide": https://www.toolgrit.com/guides/compression-spring-design-guide
- AW: Amesweb, "Compression spring calculator":
  https://amesweb.info/MechanicalSprings/compression-spring-calculator.aspx
- AD: Autodesk Inventor yardımı, metrik basma yayı formülleri:
  https://help.autodesk.com/cloudhelp/2026/ENU/Inventor-Help/files/GUID-41BD02C6-72C6-40F4-80C8-AE2C3B80BF09.htm
- EF: eFunda, "Spring buckling": https://www.efunda.com/designstandards/springs/spring_buckling.cfm
- LS: Lee Spring, "Spring Design General Considerations":
  https://www.leespring.com/sites/default/files/pdf/Lee%20Spring%20-%20WhitePaper%20-%20Spring%20Design%20General%20Consideration_US.pdf
- NP: NPTEL, Machine Design II, "Design of helical springs":
  https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/4_3.pdf
- Kesin değerler için yay üreticisinin kataloğu esas alınır.

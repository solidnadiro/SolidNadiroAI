---
id: emc-basics
title: EMC basics · EMC temelleri
domain: enclosures
summary: Scope of shielding and enclosure measures for electromagnetic compatibility, aperture and seam leakage and waveguide below cutoff.
when_to_use: An enclosure must limit emissions or resist interference, or apertures, vents and seams in a shielded box must be sized.
keywords: [EMC, EMI, shielding, aperture, seam, waveguide below cutoff, gasket, elektromanyetik uyumluluk, ekranlama, açıklık, ek yeri, EMC contası]
status: draft
confidence: medium
sources: [https://www-esys.kek.jp/r-and-d/emc/keitharmstrong/design-techniques-for-emc-part-4-shielding-screening-part-1/@@download/file/EMC%20Compliance%20Club4-1.pdf, https://www.electronicdesign.com/home/article/21200214/shielding-the-hole-problem, https://www.electronicdesign.com/technologies/analog/article/21200415/emc-design-practices-shielding-playing-hide-and-seek, https://www.electronicdesign.com/home/article/21201653/seam-aperture-leakage-in-aerospace-enclosures]
updated: 2026-12-09
---

# EMC temelleri

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Metal ya da iletken kaplı bir kutunun ekranlamasını bozan açıklıkları, ek yerlerini ve kablo geçişlerini
mekanik tasarımda doğru boyutlandırmak.

## Özet

Düz metal levha yüksek frekansta çok iyi ekranlar; kutunun ekranlama etkinliğini (SE) belirleyen şey levha
değil, delikler, havalandırma açıklıkları, kapak ek yerleri ve kablo geçişleridir. Her açıklık bir yarık anten
gibi davranır. Önemli olan açıklığın en uzun boyutudur (çap ya da en uzun köşegen), genişliği değil: ince ama uzun
bir ek yeri, aynı uzunlukta geniş bir yarık kadar sızdırır.

Açıklığın en uzun boyutu ilgilenilen en yüksek frekanstaki dalga boyunun küçük bir kesrinde tutulur. Açıklık
sayısı arttıkça SE düşer. Derin açıklık (dalga kılavuzu, kesim frekansının altında) aynı çaptaki ince
açıklıktan çok daha az sızdırır.

## Temel kurallar

- Ölçü için önce ilgilenilen en yüksek frekansı yaz; dalga boyu buradan hesaplanır. Frekans bilinmeden açıklık
  boyu seçilemez.
- Açıklıkların en uzun boyutunu Sayılar tablosundaki dalga boyu kesrinin altında tut. Büyük bir açıklık yerine
  çok sayıda küçük delikten oluşan bir ızgara kullan.
- Kapak ve panel ek yerlerinde vidalar ya da noktalar arasındaki aralık da bir açıklıktır: en uzun boyut en az
  bağlantı aralığı kadardır.
- Ek yerlerinde boyasız, iletken kaplı metal metale temas sağla; elektriksel bağı vidanın kendisine bırakma.
  Uzun ek yerlerinde EMC contası kullan (conta yuvası için `knowledge/machine-elements/seals-and-gaskets.md`).
- Gerekli açıklıkları birbirinden uzak, mümkünse farklı yüzlere dağıt.
- Gürültülü ya da hassas bileşenleri ve kabloları açıklıkların yakınına koyma.
- Açıklıktan geçen her iletken (kablo, metal mil) ekranlamayı bozar. Kablo geçişinde ekranı kutuya her yönden
  bağlayan konnektör ya da rakor kullan; açıklıklar için `knowledge/enclosures/cable-and-connector-openings.md`.
- Basit formüller kaba tahmindir; kaynaklar gerçek SE'nin hesaptan farklı çıkabileceğini söylüyor. Test ile
  doğrula, sonradan conta ya da kart üstü ekran kutusu eklenebilecek yer bırak.

## Sayılar

Her satırda birim ve kaynak zorunlu. λ: ilgilenilen en yüksek frekanstaki dalga boyu. Kaynak kısaltmaları:
ARM = "Design Techniques for EMC, Part 4: Shielding" makale dizisi (KEK kopyası), EDH = Electronic Design
"Shielding: The Hole Problem", EDP = Electronic Design "EMC Design Practices: Shielding", EDS = Electronic Design
"Seam Aperture Leakage in Aerospace Enclosures" (tam URL'ler Kaynaklar bölümünde). "(tek kaynak)" işaretli
satırlar ikinci kaynakla doğrulanmadı.

| Değer | Birim | Kaynak |
|---|---|---|
| Tek açıklığın ekranlaması: SE = 20 log10(λ / 2L), L en uzun boyut, L < λ/2 | dB | ARM, EDH, EDP |
| Açıklık en uzun boyutu λ/2 olduğunda açıklık rezonansa girer, ekranlama kalmaz | oran | ARM, EDS |
| Açıklık boyu: λ/50'den küçük olmalı, λ/20'yi hiç aşmamalı | oran | EDP; EDS vida aralığı için aynı kesirleri veriyor |
| Örnek: 100 MHz'de kabul edilebilir ekranlama için açıklık en çok 10 | mm | EDH, EDP |
| Örnek: tek açıklıkla 1 GHz'de 40 dB için en uzun açıklık boyu yaklaşık 1.5 | mm | ARM (tek kaynak) |
| N özdeş açıklık SE'yi 20 log10(N) kadar düşürür (her iki katına çıkışta 6) | dB | ARM, EDH |
| Kapak vida aralığı: λ/2'den küçük zorunlu, λ/20'den küçük önerilir, λ/50 daha iyi | oran | EDS (tek kaynak) |
| Kapak vida aralığı için sık verilen değer: 1..1.5 | inç | EDS (tek kaynak) |
| Dalga kılavuzu kesim frekansı: f = 150 / g (g en uzun açıklık boyu, mm) | GHz | ARM (tek kaynak) |
| Kesim frekansının yaklaşık 0.6 katının altında dalga kılavuzu zayıflatması ≈ 27 × d / g (d derinlik) | dB | ARM |
| Petek panel hücresi zayıflatması ≈ 30 × t / L (sabit 28..32 arası), kesim frekansının üçte biri altında | dB | EDP |
| Açıklık yakınındaki iletken ya da bileşen: 40 dB üstü için açıklığın en uzun boyutunun en az 1.5 katı uzakta | oran | ARM (tek kaynak) |
| 1 GHz'e kadar kavite rezonansından kaçınmak için iç bölmenin en uzun köşegeni 125'ten küçük | mm | ARM (tek kaynak) |
| Ek yerinde farklı metaller arası galvanik potansiyel: sert ortamda 0.15, korunaklı 0.25, kontrollü 0.5'ten az | V | EDS (tek kaynak) |

Not: ARM ve EDP dalga kılavuzu zayıflatması için farklı katsayı veriyor (27 ve 28..32); ikisi de kaba tahmindir.

## Kontrol listesi

- [ ] İlgilenilen en yüksek frekans ve hedef SE yazıldı mı?
- [ ] Her açıklığın en uzun boyutu (delik çapı, yarık boyu, köşegen) listelendi ve dalga boyu kesriyle
      karşılaştırıldı mı?
- [ ] Havalandırma tek büyük açıklık yerine küçük delik ızgarası ya da petek panel mi?
- [ ] Kapak vida ya da temas noktası aralığı açıklık kuralını karşılıyor mu?
- [ ] Ek yerleri boyasız ve iletken temaslı mı, gerekirse EMC contası var mı?
- [ ] Kablolar ekranı kutuya her yönden bağlanan konnektör ya da rakorla mı giriyor?
- [ ] Gürültülü ve hassas bileşenler açıklıklardan uzak mı?
- [ ] Sonradan conta ya da ekran kutusu eklemek için yer bırakıldı mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

- Her açıklığın en uzun boyutunu ölç: dairesel delikte silindir yarıçapının iki katı, dikdörtgende iki köşe arasındaki
  köşegen mesafesi, yarıkta iki uç arası mesafe. Hedef frekansın dalga boyuyla oranını hesapla ve yaz.
- Kapak vidaları ya da temas noktaları arasındaki eksenden eksene mesafeyi ölç; en büyüğünü açıklık boyu say.
- Dalga kılavuzu (derin delik, petek) varsa derinliği iki düzlem yüz arası mesafeyle, ağız boyutunu ayrıca ölç;
  derinlik / boyut oranını yaz.
- Açıklıklar arası mesafeyi ve açıklık ile en yakın kart bileşeni arasındaki mesafeyi ölç.
- İç bölmenin en uzun köşegenini sınır kutusundan hesapla (√(x² + y² + z²)) ve yaz.

## Kaynaklar

- ARM: "Design Techniques for EMC, Part 4: Shielding (Screening), Part 1" (KEK kopyası):
  https://www-esys.kek.jp/r-and-d/emc/keitharmstrong/design-techniques-for-emc-part-4-shielding-screening-part-1/@@download/file/EMC%20Compliance%20Club4-1.pdf
- EDH: Electronic Design, "Shielding: The Hole Problem":
  https://www.electronicdesign.com/home/article/21200214/shielding-the-hole-problem
- EDP: Electronic Design, "EMC Design Practices: Shielding, Playing Hide and Seek":
  https://www.electronicdesign.com/technologies/analog/article/21200415/emc-design-practices-shielding-playing-hide-and-seek
- EDS: Electronic Design, "Seam Aperture Leakage in Aerospace Enclosures":
  https://www.electronicdesign.com/home/article/21201653/seam-aperture-leakage-in-aerospace-enclosures
- Ürün uygunluğu için ilgili EMC standardına göre test esastır; bu kart yalnız mekanik ön boyutlandırma içindir.

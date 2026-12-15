---
id: printed-tolerances-and-clearances
title: Printed tolerances and clearances · Baskıda tolerans ve boşluklar
domain: dfm-additive
summary: Dimensional accuracy of printed parts and the gaps to design between printed or bought mating parts, per process.
when_to_use: Printed parts must fit each other or bought parts.
keywords: [clearance, printed fit, baskı toleransı, boşluk]
status: draft
confidence: medium
sources: [https://www.hubs.com/knowledge-base/dimensional-accuracy-3d-printed-parts/, https://makerspace.uflib.ufl.edu/services/3dprocess/recommended-software-for-3d-printing/designing-for-3d-printing-tolerances-on-the-mk4-and-xl/, https://www.snapmaker.com/blog/3d-printing-tolerances, https://www.hubs.com/knowledge-base/how-design-parts-sla-3d-printing/, https://formlabs.com/global/white-papers/form-4-design-guide/, https://www.hubs.com/knowledge-base/how-design-parts-sls-3d-printing/, https://www.hp.com/us-en/printers/3d-printers/learning-center/how-to-design-3d-print-model.html]
updated: 2026-12-09
---

# Baskıda tolerans ve boşluklar

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Bu kart tek bir konuyu kapsar: Baskıda tolerans ve boşluklar.

## Özet

Baskı parçaların ölçü doğruluğu sürece, yazıcıya ve kalibrasyona bağlıdır; tolerans genellikle "ölçünün yüzdesi,
ama şu değerden az değil" biçiminde verilir. Birbirine geçecek parçalar arasına geçme türüne göre bir boşluk
tasarlanır. Kaynaklardaki boşluk değerleri başlangıç noktasıdır: kesin değer aynı yazıcı ve malzemeyle basılan
bir boşluk deneme parçasıyla bulunur.

## Temel kurallar

- Tolerans ve boşluğu kullanılacak süreç ve yazıcı için seç; FDM masaüstü en geniş, endüstriyel SLA en dar aralığı verir.
- Geçme türünü (sıkı, ara, kayar, hareketli) önce belirle, sonra boşluğu seç.
- Kaynaklar boşluğu çoğunlukla "iki yüz arası" olarak verir; değerin çapta mı tek tarafta mı olduğunu kaynak
  açıkça söylemiyorsa deneme baskısıyla doğrula ve modelde hangisini kullandığını yaz.
- Yerinde basılan (print-in-place) mekanizmalarda tablaya yakın boşluklar ilk katman ezilmesiyle kaynayabilir.
- Satın alınan parçaya (rulman, mil, pim) geçecek hassas delikleri küçük bas, raybala ya da del.
- SLS ve MJF'de toz temizliği için hareketli parçalar arasında daha büyük boşluk gerekebilir.

## Sayılar

Her satırda birim ve kaynak zorunlu.

| Değer | Birim | Kaynak |
|---|---|---|
| Ölçü toleransı FDM masaüstü ±%0.5 (alt sınır ±0.5 mm), endüstriyel ±%0.15 (alt sınır ±0.2 mm) | %, mm | Hubs, Dimensional accuracy of 3D printed parts |
| Ölçü toleransı SLA masaüstü ±%0.5 (alt sınır ±0.10 mm), endüstriyel ±%0.15 (alt sınır ±0.01 mm) | %, mm | Hubs, Dimensional accuracy of 3D printed parts |
| Ölçü toleransı SLS ve MJF ±%0.3 (alt sınır ±0.3 mm) | %, mm | Hubs, Dimensional accuracy of 3D printed parts |
| FDM ayrı basılıp takılan parçalar 0.30 ile 0.40; kayar 0.15 ile 0.20; gevşek 0.20 ile 0.25 (Prusa MK4 ve XL) | mm | UF Libraries Makerspace, Tolerances on the MK4 and XL |
| FDM sıkı geçme 0.0 ile -0.05 (bindirme); ara (snug) 0.1 ile 0.2; boşluklu ya da kayar 0.3 ile 0.5 | mm | Snapmaker, 3D printing tolerances explained |
| SLA hareketli parçalar 0.5, montaj bağlantısı 0.2, itme ya da sıkı geçme 0.1 | mm | Hubs, How to design parts for SLA |
| SLA parçalar arası boşluk önerilen 0.4 (Form 4) | mm | Formlabs, Form 4 Design Guide |
| SLS dönen mil yatak yüzeyi boşluğu 0.3; mil ile boşluk deliği arasında toz temizliği için 2 | mm | Hubs, How to design parts for SLS |
| SLS yerinde basılan menteşe: küre ile cep arası 0.2, diğer boşluklar 0.3 | mm | Hubs, How to design parts for SLS |
| MJF eşleşen yüzeyler arası 0.4 (her parça için ±0.2) | mm | HP, How to design a 3D print model |
| MJF hareketli parçalar arası en az 0.7; 3 mm'den ince duvarlarda montaj olarak basılan parçalarda 0.3'e inebilir | mm | HP, How to design a 3D print model |

FDM için iki kaynak farklı aralık verir: UF Makerspace değerleri belirli bir yazıcı (Prusa MK4 ve XL) için ölçülmüştür,
Snapmaker değerleri genel başlangıç aralığıdır. SLA'da Hubs genel hizmet bürosu değeri, Formlabs Form 4 yazıcı değeri verir.

## Kontrol listesi

- [ ] Süreç, yazıcı ve malzeme belli mi; tolerans ve boşluk o satırdan mı alındı
- [ ] Her eşleşmenin geçme türü (sıkı, ara, kayar, hareketli) yazıldı mı
- [ ] Boşluğun çapta mı tek tarafta mı uygulandığı modelde ve raporda belli mi
- [ ] Kritik geçmeler için aynı yazıcıda boşluk deneme parçası planlandı mı
- [ ] Ölçü toleransının alt sınırı, çizimde istenen toleranstan dar mı; değilse son işlem (delme, raybalama) var mı
- [ ] SLS ve MJF'de hareketli parçalar arasında toz temizliğine yetecek açıklık var mı

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Montajı ya da çok gövdeli parçayı aç; her eşleşen yüz çiftini listele.
2. Silindirik geçme: delik ve mil silindir yüzlerinin yarıçaplarını topoloji sorgusundan oku; çap farkını ve tek
   taraftaki boşluğu (yarıçap farkı) ayrı ayrı yaz.
3. Düz geçme: eşleşen iki düz yüz arası en kısa mesafeyi ölç.
4. Çakışma: montajda girişim (çakışma hacmi) sorgusu çalıştır; sıkı geçme dışındaki çiftlerde çakışma hacmi sıfır olmalı.
5. Yerinde basılan mekanizma: parçaları ayrı katı olarak tut, katı sayısını ve aralarındaki en küçük mesafeyi ölç.
6. Ölçülen boşluğu tablodaki satırla karşılaştır, satır kaynağını rapora yaz.

## Kaynaklar

- Hubs, What is the dimensional accuracy of 3D printed parts: https://www.hubs.com/knowledge-base/dimensional-accuracy-3d-printed-parts/
- University of Florida Libraries Makerspace, Designing for 3D printing tolerances on the MK4 and XL: https://makerspace.uflib.ufl.edu/services/3dprocess/recommended-software-for-3d-printing/designing-for-3d-printing-tolerances-on-the-mk4-and-xl/
- Snapmaker, 3D printing tolerances explained: https://www.snapmaker.com/blog/3d-printing-tolerances
- Hubs, How to design parts for SLA 3D printing: https://www.hubs.com/knowledge-base/how-design-parts-sla-3d-printing/
- Formlabs, Form 4 Design Guide: https://formlabs.com/global/white-papers/form-4-design-guide/
- Hubs, How to design parts for SLS 3D printing: https://www.hubs.com/knowledge-base/how-design-parts-sls-3d-printing/
- HP, How to design a 3D print model (MJF): https://www.hp.com/us-en/printers/3d-printers/learning-center/how-to-design-3d-print-model.html

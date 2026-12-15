---
id: tolerance-stack-up
title: Tolerance stack-up · Tolerans zinciri
domain: tolerancing
summary: One dimensional worst case and root sum square tolerance stack-up of a dimension loop across assembled parts.
when_to_use: Checking whether an assembly gap or fit holds across part tolerances.
keywords: [stack-up, tolerance chain, worst case, RSS, tolerans zinciri, montaj boşluğu, en kötü durum]
status: draft
confidence: medium
sources: [https://www.wevolver.com/article/tolerance-stack-up-analysis-worst-case-vs-rss-methods, https://help.autodesk.com/cloudhelp/2024/ENU/INVTOL/files/GUID-38E025E4-D5C1-46CC-B5CC-67F52CB39139.htm]
updated: 2026-12-09
---

# Tolerans zinciri

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Bir montaj boşluğunun ya da geçmenin, parça toleranslarının toplamı altında tutup tutmadığını hesaplamak.

## Özet

Tolerans zinciri, bir boşluğu (gap) oluşturan ölçüleri baştan sona bir döngü olarak dizer ve her ölçünün
toleransının boşluğa etkisini toplar. İki temel yöntem vardır:

- En kötü durum (worst case): her ölçü kendi sınırına konur. Toplam tolerans, duyarlılık katsayılarıyla
  çarpılmış toleransların mutlak değerlerinin toplamıdır: T_wc = |a1|·T1 + |a2|·T2 + ... + |an|·Tn.
  Bu yöntemi geçen tasarım her durumda montaj olur, ama sıkı ve pahalı parça toleransları isteyebilir.
- Karelerin toplamının karekökü (RSS): T_rss = karekök(a1²·T1² + a2²·T2² + ... + an²·Tn²). Sapmaların rastgele
  ve birbirinden bağımsız olduğunu varsayar; sonuç en kötü durumdan daha dardır.

RSS'nin varsayımları: her ölçü tolerans aralığının ortasında merkezlenmiş normal dağılımlıdır, ±3σ yayılımı
tolerans bandına eşittir (Cp = 1.0) ve parçaların sapmaları birbirinden bağımsızdır. Bu varsayımlar
tutmazsa RSS sonucu iyimser kalır.

## Temel kurallar

1. Gereksinimi yaz: hangi boşluk, nominal değeri, kabul edilebilir en küçük ve en büyük değeri.
2. Döngüyü çiz: boşluğun bir yanından başla, birbirine temas eden unsurlar üzerinden ölçüleri uç uca ekle,
   boşluğun öbür yanında döngüyü kapat. Döngünün geçtiği her ölçü zincire girer.
3. İşaret ver: boşluğu büyüten ölçüye +1, boşluğu tüketen ölçüye -1 duyarlılık katsayısı ver.
4. Bütün toleransları eşit iki yönlü (simetrik ±) biçime çevir; gerekirse nominali tolerans ortasına kaydır.
5. Geometrik toleransları (pozisyon, diklik vb.) zincire eşdeğer doğrusal katkı olarak ekle.
6. Önce en kötü durumu hesapla. Kritik arayüzler ve yedek parça değişebilirliği için en kötü durum esas alınır.
7. RSS yalnız varsayımları savunulabiliyorsa (seri üretim, kararlı süreç, bağımsız parçalar) kullanılır;
   kullanıldığında raporda yöntem ve varsayımlar yazılır.
8. Duyarlılık analizi: boşluğa en çok katkı veren toleransı bul; iyileştirmeyi önce ona uygula.
9. Çap gibi boyut ölçüleri zincire yarıçap olarak girer (duyarlılık yaklaşık ±0.5).

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: W = Wevolver, A = Autodesk Inventor Tolerance
Analysis yardımı (tam URL'ler Kaynaklar bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| Doğrusal ölçünün duyarlılık katsayısı: +1 ya da -1 | birimsiz | W, A |
| Boyut ölçüsünün (çap, genişlik) duyarlılık katsayısı: yaklaşık ±0.5 | birimsiz | A |
| RSS varsayımı, her ölçü için süreç yeterliliği: Cp = 1.0 | birimsiz | A |
| RSS varsayımı, tolerans bandı = ±3 | σ (standart sapma) | W, A |
| ±3σ içinde kalan parça oranı: 99.73 (A sayfası yuvarlak 99.7 verir) | % | W, A |

## Kontrol listesi

- [ ] Boşluk gereksinimi (nominal, en küçük, en büyük) yazılı mı?
- [ ] Döngü kapalı mı, temas eden her unsurdan geçiyor mu?
- [ ] Her ölçünün işareti (+1 boşluğu büyütür, -1 tüketir) doğru mu?
- [ ] Toleranslar simetrik ± biçime çevrildi mi?
- [ ] Çaplar yarıçap olarak mı zincire girdi?
- [ ] Geometrik toleransların katkısı eklendi mi?
- [ ] En kötü durum sonucu gereksinimi karşılıyor mu? Karşılamıyorsa RSS kullanmanın gerekçesi yazılı mı?
- [ ] En çok katkı veren tolerans belirlendi mi?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Montajı nominal ölçülerle aç; boşluğu oluşturan iki yüzü seç ve aralarındaki mesafeyi mesafe aracıyla ölç.
   Bu nominal boşluktur.
2. Döngüdeki her parça ölçüsünü (yüzden yüze ya da eksenden yüze mesafe) modelde ölç ve zincir tablosuna yaz;
   ölçülen değerlerin toplamının (işaretleriyle) ölçülen nominal boşluğu verdiğini kontrol et. Tutmuyorsa döngü
   eksik ya da yanlış işaretlidir.
3. Her ölçünün toleransını resimden ya da şartnameden al (genel tolerans için `general-tolerances-iso-2768`,
   geçmeler için `iso-286-fits`).
4. En kötü durum ve gerekiyorsa RSS hesabını göster; en küçük ve en büyük boşluğu yaz.
5. Program parametrik ölçü değiştirmeye izin veriyorsa, ölçüleri en kötü durum sınırlarına ayarlayıp boşluğu
   yeniden ölç ve elle hesapla karşılaştır; ayrıca çakışma sorgusuyla girişim olup olmadığını kontrol et.
6. Sonucu gereksinimle karşılaştır, GEÇTİ ya da KALDI yaz.

## Kaynaklar

- W: Wevolver, "Tolerance stack-up analysis: worst case vs RSS methods":
  https://www.wevolver.com/article/tolerance-stack-up-analysis-worst-case-vs-rss-methods
- A: Autodesk Inventor Tolerance Analysis, "About Tolerance Analysis":
  https://help.autodesk.com/cloudhelp/2024/ENU/INVTOL/files/GUID-38E025E4-D5C1-46CC-B5CC-67F52CB39139.htm

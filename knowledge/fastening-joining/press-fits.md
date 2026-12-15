---
id: press-fits
title: Press fits · Sıkı geçmeler
domain: fastening-joining
summary: Scope of interference fits for pins, bearings and hubs, with interference ranges, lead-in chamfers, surface finish and press force estimation.
when_to_use: Pressing a pin, bearing or hub into a bore.
keywords: [press fit, interference fit, shrink fit, pressing force, sıkı geçme, pres geçme, sıcak geçme, girişim]
status: draft
confidence: low
sources: [https://en.wikipedia.org/wiki/Press_fitting, https://www.wevolver.com/article/press-fit-tolerance-how-to-specify-interference-fits, https://jiga.io/articles/press-fit-tolerances/]
updated: 2026-12-09
---

# Sıkı geçmeler

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Pim, rulman ya da göbeği bir deliğe presle ya da ısıl yolla takarken girişim miktarını, giriş pahını,
yüzey pürüzlülüğünü ve pres kuvvetini seçmek.

## Özet

Sıkı geçmede mil delikten büyüktür; fark (girişim) iki parçada elastik şekil değişimi ve temas basıncı yaratır,
bağlantı sürtünmeyle yük taşır. Girişim ISO 286 tolerans sınıflarıyla tanımlanır (ör. H7/p6, H7/s6); sınıf
sapmaları `iso-286-fits` kartındadır.

Girişim büyüdükçe soğuk presleme zorlaşır; büyük girişimde dış parça ısıtılır ya da iç parça soğutulur.
Pres kuvveti tahmini kabadır; seri üretimde deneme ve kuvvet-yol izleme gerekir.

## Temel kurallar

- Girişimi önce tolerans sınıfıyla seç, sonra en küçük ve en büyük girişimi sapmalardan hesapla.
- Girişim çapın oranı olarak da kontrol edilir; bu oran çap büyüdükçe genellikle küçülür.
- Girişim büyükse soğuk pres yerine ısıl takma planla (eşik Sayılar tablosunda, kaynaklar farklı).
- Milin ucunda ya da deliğin ağzında giriş pahı olsun; pah takmayı ortalar ve yükü yayar.
- Temas yüzeylerinin pürüzlülüğünü belirt: çok düzgün yüzey kaynamaya (galling), çok kaba yüzey tutuş kaybına yol açar.
- Pres kuvvetini F = μ x p x π x D x L ile kaba tahmin et; p temas basıncıdır (Lamé denklemleri).
- Rulman takılıyorsa rulman üreticisinin geçme ve ısıtma önerisi bu kartın önündedir.
- Nominal CAD modelinde sıkı geçme girişim hacmi olarak görünür; bu bir hata değil, beklenen durumdur.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: WP = Wikipedia "Interference fit", WV = Wevolver
press fit tolerance yazısı, JG = Jiga press fit tolerances yazısı (tam URL'ler Kaynaklar bölümünde).
"(tek kaynak)" işaretli satırlar tek kaynağa dayanır.

| Değer | Birim | Kaynak |
|---|---|---|
| Girişim payı: çapın 0.1..0.25'i, ortalama 0.15'i | % | WP (tek kaynak) |
| Isıl takma eşiği: girişim yaklaşık 0.001 mm/mm (çapın yüzde 0.1'i) üstündeyse | mm/mm | WV (tek kaynak, WP aralığıyla çelişiyor) |
| Ø40 H7/p6 (hafif pres): girişim 1..42 | µm | WV (iso-286-fits sapmalarıyla hesap tutuyor) |
| Ø40 H7/s6 (orta çakma): girişim 18..59 | µm | WV (tek kaynak) |
| Ø40 H7/u6 (ağır pres, sıcak geçme): girişim 35..76 | µm | WV (tek kaynak) |
| Ø40 H7/n6 (geçiş): 8 boşluk ile 33 girişim arası | µm | WV (tek kaynak) |
| Mil ucu giriş pahı açısı: 15..30 | derece | WV (tek kaynak) |
| Delik ağzı giriş pahı açısı: 30 | derece | JG (tek kaynak) |
| Yüzey pürüzlülüğü: iki yüzde Ra 0.8 ya da daha iyi | µm | WV (tek kaynak) |
| Metallerde uygun pürüzlülük Ra 0.8..3.2; Ra 0.4 altı kaynama riski, Ra 6.3 üstü tutuş kaybı | µm | JG (tek kaynak) |
| Çelik çiftinde sürtünme katsayısı μ: 0.1..0.2 | birimsiz | JG (WV örneği 0.15 kullanıyor) |
| Çelik: E = 210 GPa, Poisson oranı 0.3 | GPa, birimsiz | WV, JG |
| Rulman ısıtma: girişimsiz takma sıcaklığının 20..30 üstü, en çok 120 | °C | WV (tek kaynak) |
| Soğutma ortamı: kuru buz yaklaşık -78, sıvı azot yaklaşık -196 | °C | WV (tek kaynak) |

Not: WP'nin girişim payı aralığı (yüzde 0.1..0.25) ile WV'nin ısıl takma eşiği (yüzde 0.1) çakışıyor:
WP aralığının büyük kısmı WV'ye göre ısıl takma ister. Bu yüzden ikisi ayrı satırda; karar parça ve
pres kapasitesine göre verilir. Ø40 H7/p6 satırı, iso-286-fits kartındaki H7 (+25 / 0) ve p6 (+42 / +26)
sapmalarından elle hesapla da 1..42 µm çıkıyor.

## Kontrol listesi

- [ ] Tolerans sınıfı (ör. H7/p6) resimde yazılı mı?
- [ ] En küçük ve en büyük girişim sapmalardan hesaplandı mı?
- [ ] Girişim oranına göre soğuk pres mi, ısıl takma mı kararlaştırıldı mı?
- [ ] Milin ucunda ya da deliğin ağzında giriş pahı var mı?
- [ ] Temas yüzeylerinin pürüzlülüğü resimde belirtildi mi?
- [ ] Pres kuvveti kaba hesaplandı ve pres kapasitesiyle karşılaştırıldı mı?
- [ ] Dış parçanın çember gerilmesi malzemenin akma dayanımının altında mı?
- [ ] Rulman takılıyorsa üretici önerisi kontrol edildi mi?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Mil ve deliğin silindirik yüzlerini seç, yarıçaplarını sorgula ve çapları yaz; modeldeki değerin nominal
   mi, tolerans ortası mı olduğunu belirt.
2. Sapmaları iso-286-fits kartından alıp en küçük ve en büyük girişimi elle hesapla, hesabı göster.
3. Girişimin çapa oranını hesapla ve Sayılar tablosundaki aralıklarla karşılaştır.
4. Montajda iki parçanın girişim (çakışma) hacmini ölç; nominal modelde mil delikten büyükse girişim
   hacmi sıfırdan büyük çıkar, bu beklenen sonuçtur ve raporda belirtilir.
5. Pah yüzünün eksene göre açısını ve pah boyunu açı ve mesafe ölçümüyle oku.
6. Temas boyu L'yi (mil ile deliğin örtüştüğü eksenel boy) ölç ve pres kuvveti hesabında kullan.

## Kaynaklar

- WP: Wikipedia, "Interference fit" (Press fitting): https://en.wikipedia.org/wiki/Press_fitting
- WV: Wevolver, "Press fit tolerance: how to specify interference fits":
  https://www.wevolver.com/article/press-fit-tolerance-how-to-specify-interference-fits
- JG: Jiga, "Press fit tolerances": https://jiga.io/articles/press-fit-tolerances/
- Tolerans sınıfı sapmaları için `iso-286-fits` kartı ve ISO 286-2 esas alınır.

---
id: mould-design-basics
title: Mould design basics · Kalıp tasarımı temelleri
domain: dfm-moulding
summary: How mould structure, gates, venting, ejection, cooling and shrinkage affect the design of an injection moulded part, at the level a part designer needs to talk to a mould maker.
when_to_use: Discussing how a part will be moulded, choosing gate and ejector locations, or preparing questions for a mould maker.
keywords: [mould design, gate, runner, ejector pin, cooling channel, vent, shrinkage, kalıp tasarımı, yolluk, giriş, itici, soğutma kanalı, hava tahliyesi, çekme payı]
status: draft
confidence: low
sources: [https://stratasys.com/siteassets/sdm/resources/design-guidelines/injection-molding/injection_molding_design_guidelines_2017.pdf, https://academic.sun.ac.za/mad/catalogs/dfmguidelines/dupontgeneraldesignprinciples.pdf, https://help.autodesk.com/cloudhelp/2015/ENU/MoldflowAdvisor/files/GUID-CDD8CC94-4025-4D1B-AE09-E742BA0D633C.htm, https://help.autodesk.com/cloudhelp/2015/ENU/MoldflowComm/files/GUID-4776EB36-456F-4A07-BE26-22B2FADAF0EC.htm, https://www.fictiv.com/articles/our-best-tips-for-designing-your-injection-mold, https://help.autodesk.com/cloudhelp/2015/ENU/MoldflowComm/files/GUID-67A6F528-BC63-47A5-AF89-838EDB2133FB.htm, https://help.autodesk.com/cloudhelp/2015/ENU/MoldflowAdvisor/files/GUID-BA5C790F-C872-4DFA-97E9-7522300D01E0.htm, https://help.autodesk.com/cloudhelp/2014/ENU/MoldflowComm/files/GUID-DA228605-4A0C-4F0E-9EDF-8DAE25A2DB42.htm, https://www.fictiv.com/articles/injection-molding-ejection-systems-design-guide, https://www.protolabs.com/resources/design-tips/using-ejector-pins-properly-on-molded-parts/]
updated: 2026-12-09
---

# Kalıp tasarımı temelleri

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Parça tasarımcısının kalıpçıyla konuşabilmesi için kalıbın yapısını ve giriş (gate), hava tahliyesi,
itici, soğutma ve çekme payı kararlarının parça tasarımına etkisini özetlemek. Kalıbın kendisinin tasarımı
kalıpçının işidir; bu kart onun yerine geçmez.

## Özet

Enjeksiyonda erimiş plastik vida ile ısıtılmış silindirden memeye, oradan yolluk (runner) ve girişten kalıp
boşluğuna basılır. Boşluk dolunca malzemenin soğurken çekmesini karşılamak için ütüleme (tutma) basıncı uygulanır.
Kalıp soğuk tutulduğu için plastik hızla katılaşır; kalıp açılır ve parça iticilerle çıkarılır (SD).

Kalıp genellikle iki yarıdan oluşur; parça açılmada itici tarafında (B tarafı) kalır (PL-E). Kalıp malzemesi
adet ve maliyete göre seçilir: sertleştirilmiş çelik en pahalı ve en uzun ömürlü, ön sertleştirilmiş çelik daha
ucuz, alüminyum en ekonomik seçenektir; hızlı ısı çekilmesi gereken bölgelerde berilyum bakır kullanılır (SD).

Parça tasarımını en çok etkileyen kalıp kararları: girişin yeri ve boyutu, birleşme çizgilerinin (weld line)
nereye düşeceği, hava tahliyesi, itici pimlerin yeri ve izi, soğutma ve malzemenin çekme payıdır.

## Temel kurallar

- Girişi akış boylarını eşitleyecek şekilde merkeze, simetrik parçada simetrik ver (AD-L).
- Girişi kalın bölgeye ver; dolum ve ütüleme daha iyi olur (AD-L, DP, FI-M).
- Uzun ve dar parçayı bir ucundan besle; yönlenme boyuna düzgün olur (AD-L).
- Girişi yük taşıyan bölgeden uzak ve izi gizlenebilecek bir yere koy (AD-L).
- Birleşme çizgilerini dolumun erken safhasında ya da yüksek basınçlı bölgede oluşacak şekilde yönet; birleşme
  çizgisini vida kulesine düşürme (AD-L, DP).
- Çoklu girişte her girişin debisi ve hacmi eşit olsun (AD-L).
- Hava sıkışmasını önleyecek hava tahliyesi düşün; derin ve gömük unsurlara tahliye ekle (AD-L, FI-M).
- İtici pimler için açılma yönüne dik, düz bir itme yüzeyi (ped) bırak; eğik yüzde iz daha belirgin olur (PL-E).
- Yumuşak malzemede kuvveti yaymak için daha çok ya da daha geniş itici gerekir; derin silindirik unsurlarda
  itici burç (sleeve), bazı durumlarda sıyırma plakası ya da halkası kullanılır (PL-E, FI-E, DP).
- Çekme payı yöne bağlıdır, özellikle cam elyaf takviyeli malzemede; kalıp ölçüsü ile parça ölçüsü farkını
  malzeme üreticisinin değeriyle kalıpçı belirler (DP).

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları Kaynaklar bölümünde. "(tek kaynak)" işaretli satırı
yalnız bir kaynak veriyor. AD-C1, AD-C2 ve AD-C3 aynı yazılımın (Autodesk Moldflow) yardım sayfalarıdır,
bağımsız iki kaynak sayılmaz.

| Değer | Birim | Kaynak |
|---|---|---|
| Kenar girişi kalınlığı, parça kalınlığının oranı: 25..75 | % | AD-G (tek kaynak) |
| Giriş kalınlığı, dolgusuz malzeme: parça kalınlığının yarısından büyük; çok görünür parçada 2/3 | oran | FI-M (tek kaynak) |
| Kenar girişi genişliği: giriş kalınlığının 2..10 katı | oran | AD-G (tek kaynak) |
| Giriş ağzı (land) boyu: 0.5..1.0 | mm | AD-G (tek kaynak) |
| Soğutma kanalının kalıp boşluğuna uzaklığı: kanal çapının 2..2.5 katı | oran | AD-C1, AD-C2 (2.5 kat), tek kaynak ailesi |
| Komşu soğutma kanalları arası: 3..5 D (D = 10..14 mm kanal çapı) | mm | AD-C3 (tek kaynak) |
| Hava tahliyesi derinliği, amorf reçine, tahliyenin ilk 6.35 mm (1/4 in) boyunca: 0.051'den az (0.0020 in) | mm | FI-M (tek kaynak) |
| Hava tahliyesi eklenecek gömük unsur derinliği: 10'dan fazla | mm | FI-M (tek kaynak) |
| Yaygın itici pim çapı: 3..8 | mm | FI-E (tek kaynak) |
| Enjeksiyon basıncı aralığı: 35..140 | MPa | DP (tek kaynak) |
| Nominal kalıp çekme payı, naylon (Zytel): 0.015 | mm/mm | DP (tek kaynak) |
| Nominal kalıp çekme payı, asetal homopolimer (Delrin): 0.020 | mm/mm | DP (tek kaynak) |

Not: Malzemeye göre hava tahliyesi derinliği ve çekme payı tablosu olan bir kalıpçı PDF'i okundu, ancak metin
çıkarımında satırlar kaydığı için değerler karta konmadı. Giriş kalınlığı için iki kaynak farklı aralık veriyor;
ikisi ayrı satırda. Kalıp ömrü (çevrim sayısı) ve itici pim aralığı için doğrulanmış sayı bulunamadı.

## Kontrol listesi

- [ ] Giriş yeri ve tipi kalıpçıyla konuşuldu mu; giriş izi görünmeyen, yük taşımayan bir yerde mi?
- [ ] Giriş kalın bölgeye mi veriliyor; akış boyları dengeli mi?
- [ ] Birleşme çizgilerinin nereye düşeceği değerlendirildi mi (dolum analizi varsa sonuçla)?
- [ ] Derin cepler ve nervür uçları için hava tahliyesi düşünüldü mü?
- [ ] İtici pimler için düz pedler var mı; itici izi görünür yüze düşüyor mu?
- [ ] Parça açılmada itici tarafında kalacak şekilde mi tasarlandı?
- [ ] Malzemenin çekme payı ve yön bağımlılığı kalıpçıya bildirildi mi?
- [ ] Kalıp malzemesi ve beklenen adet kalıpçıyla netleşti mi?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Önerilen giriş noktasını modelde bir nokta olarak işaretle; girişteki et kalınlığını kesitte ölç ve giriş
   kalınlığını bu değerin oranı olarak hesapla.
2. Girişten parçanın en uzak uçlarına akış boyunu yaklaşık olarak yüzey üzerinden ölç (ya da düz mesafe olarak
   alt sınırını ver); çoklu girişte boyların dengesini karşılaştır.
3. Dolum analizi (ör. programın plastik akış eklentisi) varsa birleşme çizgisi ve hava sıkışması sonuçlarını
   kaydet; yoksa "ÖLÇÜLEMEDİ" yaz.
4. İtici ped adaylarının açılma yönüne dikliğini yüz normali ile açılma yönü arasındaki açıdan ölç (0° olmalı).
5. Gömük unsurların derinliğini açılma yönünde ölç; 10 mm üstündekileri hava tahliyesi listesine yaz.
6. Kalıp boşluğu ölçüsü çekme payıyla büyütülecekse kullanılan ölçek katsayısını ve kaynağını raporda göster;
   modelin nominal parça mı, kalıp boşluğu mu olduğunu belirt.

## Kaynaklar

- SD: Stratasys Direct, "Injection Molding Design Guidelines" (PDF):
  https://stratasys.com/siteassets/sdm/resources/design-guidelines/injection-molding/injection_molding_design_guidelines_2017.pdf
- DP: DuPont Engineering Polymers, "General Design Principles, Module I" (PDF):
  https://academic.sun.ac.za/mad/catalogs/dfmguidelines/dupontgeneraldesignprinciples.pdf
- AD-L: Autodesk Moldflow Advisor yardımı, "Design rules of polymer injection locations":
  https://help.autodesk.com/cloudhelp/2015/ENU/MoldflowAdvisor/files/GUID-CDD8CC94-4025-4D1B-AE09-E742BA0D633C.htm
- AD-G: Autodesk Moldflow yardımı, "Manually trimmed gates":
  https://help.autodesk.com/cloudhelp/2015/ENU/MoldflowComm/files/GUID-4776EB36-456F-4A07-BE26-22B2FADAF0EC.htm
- AD-C1: Autodesk Moldflow yardımı, "Distance between cooling channel and mold cavity":
  https://help.autodesk.com/cloudhelp/2015/ENU/MoldflowComm/files/GUID-67A6F528-BC63-47A5-AF89-838EDB2133FB.htm
- AD-C2: Autodesk Moldflow Advisor yardımı, "Cooling circuits":
  https://help.autodesk.com/cloudhelp/2015/ENU/MoldflowAdvisor/files/GUID-BA5C790F-C872-4DFA-97E9-7522300D01E0.htm
- AD-C3: Autodesk Moldflow yardımı, "Distance between adjacent cooling channels":
  https://help.autodesk.com/cloudhelp/2014/ENU/MoldflowComm/files/GUID-DA228605-4A0C-4F0E-9EDF-8DAE25A2DB42.htm
- FI-M: Fictiv, "Our best tips for designing your injection mold":
  https://www.fictiv.com/articles/our-best-tips-for-designing-your-injection-mold
- FI-E: Fictiv, "Injection molding ejection systems design guide":
  https://www.fictiv.com/articles/injection-molding-ejection-systems-design-guide
- PL-E: Protolabs, "Using ejector pins properly on molded parts":
  https://www.protolabs.com/resources/design-tips/using-ejector-pins-properly-on-molded-parts/

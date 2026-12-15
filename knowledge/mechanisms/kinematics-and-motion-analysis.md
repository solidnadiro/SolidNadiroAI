---
id: kinematics-and-motion-analysis
title: Kinematics and motion analysis · Kinematik ve hareket analizi
domain: mechanisms
summary: Degrees of freedom of mechanisms and joints, the mobility criterion, and position, range of motion and interference checks of moving assemblies.
when_to_use: Checking range of motion, clearance during motion, the path of a mechanism or whether an assembly is properly constrained.
keywords: [kinematics, motion study, degrees of freedom, mobility, Gruebler, interference, kinematik, hareket analizi, serbestlik derecesi, girişim, hareket etüdü]
status: draft
confidence: low
sources: [https://en.wikipedia.org/wiki/Chebychev%E2%80%93Gr%C3%BCbler%E2%80%93Kutzbach_criterion, https://en.wikipedia.org/wiki/Kinematic_pair, https://www.firgelliauto.com/blogs/mechanisms/four-link-kinematic-chain-closed, https://ocw.metu.edu.tr/pluginfile.php/6466/mod_resource/content/6/ch7/7-1.htm]
updated: 2026-12-09
---

# Kinematik ve hareket analizi

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Bir mekanizmanın serbestlik derecesini bulmak ve hareketli montajı konum, hareket aralığı ve hareket
boyunca girişim açısından CAD'de kontrol etmek.

## Özet

Kinematik, kuvvete bakmadan konum, hız ve ivmeyi inceler. Bir mekanizmanın serbestlik derecesi (hareketlilik,
M) onu tam tanımlamak için gereken bağımsız giriş sayısıdır. Hareketlilik ölçütü (Chebychev, Grübler,
Kutzbach) uzuv ve mafsal sayısından M'yi hesaplar (WG).

CAD'de hareket analizi iki iş için yapılır: mekanizmanın istenen yolu ve aralığı izlediğini göstermek ve hareket
boyunca hiçbir parçanın başka bir parçaya çarpmadığını ölçmek. Tek bir konumda girişimsiz olmak hareket boyunca
girişimsiz olmak demek değildir.

## Temel kurallar

- Uzaysal hareketlilik: M = 6(N - 1 - j) + Σf_i; düzlemsel: M = 3(N - 1 - j) + Σf_i (WG). N gövde dahil uzuv
  sayısı, j mafsal sayısı, f_i her mafsalın serbestlik derecesi.
- Düzlemsel pratik biçim: M = 3(L - 1) - 2J - H (FG); J tek serbestlikli mafsal (pim, kayar), H yüksek çift
  (kam, dişli teması) sayısı. Üç uzvu birleştiren ortak pim iki ikili mafsal sayılır (FG).
- Ölçüt özel geometrili (aşırı kısıtlı) mekanizmalarda yanılır: bu mekanizmalar formülün verdiğinden fazla
  hareket eder (WG). CAD montajındaki fazladan kısıt (yedek eşleme) aynı sorunu yaratır; montaj çözücüsünün
  "aşırı tanımlı" uyarısına bak.
- M = 0 yapı, M < 0 aşırı kısıtlı yapıdır; tahrik sayısı M'ye eşit olmalıdır.
- Ölü nokta ve değişim noktası konumlarında mekanizma kilitlenir ya da yönü belirsizleşir (METU-O); hareket
  analizinde bu konumlar ayrıca işaretlenir.
- Girişim kontrolü yalnız uç konumlarda değil, aralık boyunca yeterince sık adımla yapılır; adım aralığı en hızlı
  değişen parçanın yer değiştirmesine göre seçilir ve raporda yazılır.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: WG = Wikipedia Chebychev Grübler Kutzbach ölçütü,
WK = Wikipedia Kinematic pair, FG = Firgelli dört uzuvlu kinematik zincir sayfası, METU-O = ODTÜ açık ders
dört çubuk bölümü (tam URL'ler Kaynaklar bölümünde).

| Değer | Birim | Kaynak |
|---|---|---|
| Uzayda serbest bir rijit cismin serbestlik derecesi: 6 | adet | WG (tek kaynak) |
| Düzlemde serbest bir rijit cismin serbestlik derecesi: 3 | adet | WG, FG |
| Düzlemde pim mafsalının getirdiği kısıt: 2 | adet | FG (tek kaynak) |
| Döner (revolute) mafsal serbestlik derecesi: 1 | adet | WK (tek kaynak) |
| Kayar (prizmatik) mafsal serbestlik derecesi: 1 | adet | WK (tek kaynak) |
| Vida (helis) mafsal serbestlik derecesi: 1 | adet | WK (tek kaynak) |
| Silindirik mafsal serbestlik derecesi: 2 | adet | WK (tek kaynak) |
| Küresel mafsal serbestlik derecesi: 3 | adet | WK (tek kaynak) |
| Düzlemsel mafsal serbestlik derecesi: 3 | adet | WK (tek kaynak) |
| Uzayda tek serbestlikli mafsalın kaldırdığı serbestlik: 5 | adet | WG (tek kaynak) |
| Dört çubuk mekanizmasının hareketliliği: 1 | adet | WG, FG |
| Uzaysal RSSR dört çubuğun hareketliliği: 2 | adet | WG (tek kaynak) |

Not: Hareket boyunca en küçük boşluk ya da analiz adım sayısı için genel geçer, kaynaklı bir sayı bulunamadı;
bu değerler tasarım şartnamesinden alınır.

## Kontrol listesi

- [ ] Uzuv ve mafsal sayısı sayıldı, hareketlilik M hesaplandı mı?
- [ ] Tahrik (motor, giriş) sayısı M'ye eşit mi?
- [ ] Montajda fazladan (yedek) eşleme ya da kısıt var mı?
- [ ] Hareket aralığının iki ucu ve çalışma noktaları tanımlı mı?
- [ ] Ölü nokta ve değişim noktası konumları biliniyor mu?
- [ ] Girişim kontrolü bütün aralık boyunca, yazılı bir adım aralığıyla yapıldı mı?
- [ ] Hareket boyunca en küçük boşluk ölçülüp şartnameyle karşılaştırıldı mı?
- [ ] Kablolar, hortumlar ve kullanıcı eli gibi modelde olmayan şeyler için pay bırakıldı mı?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Montajdaki her hareketli parçanın kalan serbestliğini montaj çözücüsünden ya da elle sürükleme denemesinden
   oku; toplam serbestliği hesapladığın M ile karşılaştır.
2. Tahrik edilen uzvu (açı ya da mesafe) hareket aralığı boyunca eşit adımlarla sür; her adımda izlenen noktanın
   konumunu (x, y, z) ölç ve tabloya yaz. Yol hedef eğriyle karşılaştırılır, en büyük sapma yazılır.
3. Her adımda bütün parça çiftleri için girişim (çakışma hacmi) sorgusu yap; sıfır olmayan adımları ve hacmi yaz.
4. Kritik parça çiftleri için her adımda en küçük mesafeyi ölç; aralık boyunca en küçük değeri ve hangi adımda
   oluştuğunu yaz.
5. Hareket aralığının uçlarında dayanak yüzleri arasındaki mesafeyi ya da açıyı ölç; uç konumların şartnamedeki
   değerlerle tuttuğunu göster.
6. Program hareket etüdü sunmuyorsa konumları tek tek kısıt değeri değiştirerek kur; her konumda aynı ölçümleri yap
   ve yöntemi raporda söyle.

## Kaynaklar

- WG: Wikipedia, "Chebychev Grübler Kutzbach criterion":
  https://en.wikipedia.org/wiki/Chebychev%E2%80%93Gr%C3%BCbler%E2%80%93Kutzbach_criterion
- WK: Wikipedia, "Kinematic pair": https://en.wikipedia.org/wiki/Kinematic_pair
- FG: Firgelli, "Four Link Kinematic Chain (Closed)":
  https://www.firgelliauto.com/blogs/mechanisms/four-link-kinematic-chain-closed
- METU-O: ODTÜ Açık Ders, "7.1 Four-bar mechanism":
  https://ocw.metu.edu.tr/pluginfile.php/6466/mod_resource/content/6/ch7/7-1.htm

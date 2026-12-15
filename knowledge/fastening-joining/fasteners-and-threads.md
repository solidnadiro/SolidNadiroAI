---
id: fasteners-and-threads
title: Fasteners and threads · Bağlantı elemanları ve vida dişleri
domain: fastening-joining
summary: Scope of screws, bolts, nuts, washers and thread standards for mechanical joints, with metric coarse threads, tap drills, clearance holes and thread engagement.
when_to_use: Selecting a screw or bolt, sizing a threaded hole or a clearance hole.
keywords: [screw, bolt, thread, tap drill, clearance hole, thread engagement, cıvata, vida, diş, somun, kılavuz matkabı, geçiş deliği]
status: draft
confidence: medium
sources: [https://www.engineeringtoolbox.com/metric-threads-d_777.html, https://optimas.com/technical-resources/tapping-sizes/, https://www.albanycountyfasteners.com/media/6b/b8/g0/1764944339/clearance-hole-chart.pdf, https://www.nord-lock.com/insights/bolting-tips/2015/the-experts-thread-engagement-in-a-tapped-hole/, https://tameson.com/pages/thread-engagement-chart]
updated: 2026-12-09
---

# Bağlantı elemanları ve vida dişleri

> Durum: taslak (draft). Sayılar kaynaklarıyla girildi, yayında gözden geçirilecek.

Amaç: Metrik kaba dişli vida için dişli deliği (kılavuz matkabı), geçiş deliğini ve diş kavrama boyunu seçmek.

## Özet

Metrik vida "M" ve anma çapıyla yazılır (ör. M6). Kaba diş standart hatvedir ve resimde hatve yazılmaz;
ince diş ise hatveyle yazılır (ör. M8x1). Dişli delik, kılavuz çekmeden önce kılavuz matkabıyla delinir.
Vidanın geçtiği parçadaki delik geçiş deliğidir ve ISO 273'te üç seri vardır: ince (close), orta (medium)
ve kaba (coarse/loose).

Dişli bir delikte vida, parçanın malzemesi yumuşadıkça daha uzun kavrama boyu ister: alüminyumda gereken
boy çeliktekinin yaklaşık iki katıdır (Sayılar tablosu).

## Temel kurallar

- Kaba diş varsayılan seçimdir; ince dişi yalnız ayar, ince et ya da titreşim gerekçesiyle seç.
- Dişli delik matkap çapıyla modellenir; diş unsuru (kozmetik diş) anma çapı ve hatveyle tanımlanır.
- Kör dişli delikte matkap derinliği diş boyundan uzun olmalıdır (kılavuzun ucu tam diş açmaz).
- Geçiş deliği serisini işleve göre seç: konumlama gerekiyorsa ince, genel montajda orta, delik konum
  hatası büyükse kaba.
- Kavrama boyunu karşı parçanın malzemesine göre seç (Sayılar tablosu); plastikte deneyle belirle
  ya da dişli insert kullan (`threaded-inserts-and-bosses` kartı).
- Kritik ve yüksek yüklü bağlantılarda kavrama boyunu kural yerine hesapla doğrula.
- Aynı boyut için kaynaklar farklı değer veriyorsa ikisi de tabloda ayrı satırdadır; hangisini kullandığını
  resimde ve raporda yaz.

## Sayılar

Her satırda birim ve kaynak zorunlu. Kaynak kısaltmaları: ETB = Engineering ToolBox metrik diş tablosu,
OPT = Optimas tapping sizes, ACF = Albany County Fasteners geçiş deliği tablosu (ISO 273), NL = Nord-Lock,
TAM = Tameson (tam URL'ler Kaynaklar bölümünde). "(tek kaynak)" işaretli satırlar tek kaynağa dayanır.

Diş satırları "hatve, kılavuz matkabı"; geçiş satırları "ince / orta / kaba" biçimindedir.

| Değer | Birim | Kaynak |
|---|---|---|
| M3: hatve 0.5, kılavuz matkabı 2.5; geçiş 3.2 / 3.4 / 3.6 | mm | ETB, OPT, ACF |
| M4: hatve 0.7, kılavuz matkabı 3.3; geçiş 4.3 / 4.5 / 4.8 | mm | ETB, OPT, ACF |
| M5: hatve 0.8, kılavuz matkabı 4.2; geçiş 5.3 / 5.5 / 5.8 | mm | ETB, OPT, ACF |
| M6: hatve 1.0, kılavuz matkabı 5.0; geçiş 6.4 / 6.6 / 7.0 | mm | ETB, OPT, ACF |
| M8: hatve 1.25, kılavuz matkabı 6.8; geçiş 8.4 / 9.0 / 10.0 | mm | ETB (matkap), OPT, ACF |
| M8 kılavuz matkabı 6.75 | mm | OPT (tek kaynak, ETB 6.8 veriyor) |
| M10: hatve 1.5, kılavuz matkabı 8.5; geçiş 10.5 / 11 / 12 | mm | ETB, OPT, ACF |
| M12: hatve 1.75, kılavuz matkabı 10.2; geçiş 13.0 / 13.5 / 14.5 | mm | ETB, OPT (diş), ACF (geçiş) |
| M12 geçiş 13 / 14 / 15 | mm | OPT (tek kaynak, ACF ile orta ve kaba farklı) |
| Geçiş deliği toleransı: ince H12, orta H13, kaba H14 | ISO tolerans sınıfı | ACF (tek kaynak) |
| Çelikte en az kavrama boyu: yaklaşık 1 x anma çapı | çap katı | NL |
| Çelikte en az kavrama boyu: 1.0..1.5 x anma çapı | çap katı | TAM |
| Alüminyumda en az kavrama boyu: yaklaşık 2 x anma çapı | çap katı | NL |
| Alüminyumda en az kavrama boyu: 2.0..2.5 x anma çapı | çap katı | TAM |
| Dökme demir ve pirinçte en az kavrama boyu: 1.5..2.0 x anma çapı | çap katı | TAM (tek kaynak) |

Not: OPT sütunları "Close, Medium, Free" diye adlandırıyor; ACF "Close (H12), Normal (H13), Loose (H14)"
diyor. M3..M10 için iki tablo aynı değeri veriyor, M12'de ayrılıyorlar. Resmi değerler için ISO 273 esas
alınır.

## Kontrol listesi

- [ ] Vida boyutu ve diş tipi (kaba, ince hatve) resimde yazılı mı?
- [ ] Dişli delik kılavuz matkabı çapıyla modellendi mi, diş unsuru anma çapında mı?
- [ ] Kör delikte matkap derinliği diş boyundan uzun mu?
- [ ] Geçiş deliği serisi (ince, orta, kaba) işleve göre seçildi ve yazıldı mı?
- [ ] Kavrama boyu karşı parçanın malzemesine uygun mu (çelik, alüminyum, dökme demir, plastik)?
- [ ] Vida boyu, bütün parça kalınlıkları ve pul dahil, en az kavrama boyunu sağlıyor mu?
- [ ] Kaynaklar arasında farklı değer olan boyutlarda hangi değerin kullanıldığı belli mi?

## CAD'de doğrula

Bu kartın kuralının CAD modelinde nasıl ölçüleceği.

1. Dişli deliğin silindirik yüzünü seç, yarıçapı sorgula, ikiyle çarp ve kılavuz matkabı çapıyla karşılaştır.
2. Delik unsurunun diş tanımını (anma çapı, hatve, diş boyu) unsur verisinden oku ve rapora yaz.
3. Kör delikte delik ağzından dibe (koni ucu hariç silindir bitişine) mesafeyi ölç; diş boyuyla karşılaştır.
4. Geçiş deliğinin çapını aynı yolla ölç ve seçilen serinin değeriyle karşılaştır.
5. Montajda vida ekseninin delik ekseniyle eş eksenli olduğunu eksenler arası mesafeyle kontrol et.
6. Kavrama boyunu ölç: vidanın dişli parçaya giren boyu, dişli parçanın giriş yüzünden vida ucuna (ya da diş
   bitişine, hangisi kısaysa) mesafedir. Bunu anma çapına bölüp çap katı olarak yaz ve tabloyla karşılaştır.

## Kaynaklar

- ETB: Engineering ToolBox, metrik dişler ve kılavuz matkapları: https://www.engineeringtoolbox.com/metric-threads-d_777.html
- OPT: Optimas, tapping sizes (hatve, kılavuz matkabı, geçiş delikleri): https://optimas.com/technical-resources/tapping-sizes/
- ACF: Albany County Fasteners, clearance hole chart (Metric Series, ISO 273):
  https://www.albanycountyfasteners.com/media/6b/b8/g0/1764944339/clearance-hole-chart.pdf
- NL: Nord-Lock, "The Experts: thread engagement in a tapped hole":
  https://www.nord-lock.com/insights/bolting-tips/2015/the-experts-thread-engagement-in-a-tapped-hole/
- TAM: Tameson, thread engagement chart: https://tameson.com/pages/thread-engagement-chart
- Resmi değerler için ISO 261, ISO 262 (metrik diş) ve ISO 273 (geçiş delikleri) esas alınır.

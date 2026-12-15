# Mühendislik kuralları

Büyük montaj tasarımcısının kullandığı standart ölçüler ve kurallar. Kaynak: `colony_builder/knowledge.py`.
Değerler genel tasarım içindir; kritik işlerde ilgili standardın güncel baskısına bakın.

## Kısa kurallar (modele verilen kartlar)

- **rulman**: Rulman: iç çapı mil çapına EŞİT, ekseni mil ekseniyle AYNI doğruda; mil rulmanın içinden geçer. Rulman gövdeye (yatak/pillow_block) oturur; gövdenin delik ekseni de aynı doğruda. Standart: d=20 -> 6204 (47x14), d=25 -> 6205 (52x15), d=30 -> 6206 (62x16). Geçme: dönen mil k6/j6, gövde H7. Mil omzu çapı en az d+0,21(D-d).
- **civata**: Cıvata: deliğin ekseninde, başı/pulu parça yüzeyine değer. Geçiş deliği (ISO 273 orta): M6=6,6 M8=9 M10=11 M12=13,5 M16=17,5. Pul (ISO 7089) M8 16x1,6, M10 20x2, M12 24x2,5. Boy = sıkışan kalınlık + pul + somun + 2 diş, standart boya yuvarla. Kılavuzlu delikte vidalanma: çelik 1d, dökme 1,25d, alüminyum 2d. Kenar mesafesi en az 1,5 x delik.
- **profil**: Taşıyıcılar dolu blok değil kutu profil: açıklık <=600 mm 30x30x2, <=1000 40x40x3, <=1500 50x50x3, <=2000 60x60x4, <=2500 80x80x4. Ayaklar tablanın altında, köşelerde; 1600 mm üstü boyda orta ayak. Tabla altındaki kayıtlar arası en çok 600 mm. Yerden 150 mm'de alt kuşak.
- **sac**: Sac: iç büküm radyusu çelikte >= t, paslanmaz/alüminyumda >= 1,5t. Flanş boyu >= 4t. Delik ile büküm arası >= 2t + r, delik çapı >= t, delik-kenar >= 1,5t. K faktörü ~0,4.
- **kaynak**: Köşe kaynağı a ölçüsü: en az 3 mm, en çok 0,7 x ince parça kalınlığı. Kaynaklı birleşimde parçalar yüzey yüzeye değer, boşluk bırakılmaz.
- **tolerans**: Geçmeler: kayar H7/g6, konumlama H7/h6, sıkı (pres) H7/p6, rulman iç bilezik k6, dış bilezik H7. Ø25 H7 = +0/+0,021; g6 = -0,007/-0,020; k6 = +0,002/+0,015.

## Metrik cıvata (ISO 273 geçiş deliği, ISO 7089 pul, ISO 4032 somun, ISO 4017 baş)

| d | hatve | delik ince/orta/kaba | pul iç/dış/kalınlık | somun m / s | baş k |
|---|---|---|---|---|---|
| M3 | 0.5 | 3.2 / 3.4 / 3.6 | 3.2 / 7 / 0.5 | 2.4 / 5.5 | 2.0 |
| M4 | 0.7 | 4.3 / 4.5 / 4.8 | 4.3 / 9 / 0.8 | 3.2 / 7 | 2.8 |
| M5 | 0.8 | 5.3 / 5.5 / 5.8 | 5.3 / 10 / 1 | 4.7 / 8 | 3.5 |
| M6 | 1.0 | 6.4 / 6.6 / 7 | 6.4 / 12 / 1.6 | 5.2 / 10 | 4.0 |
| M8 | 1.25 | 8.4 / 9 / 10 | 8.4 / 16 / 1.6 | 6.8 / 13 | 5.3 |
| M10 | 1.5 | 10.5 / 11 / 12 | 10.5 / 20 / 2 | 8.4 / 16 | 6.4 |
| M12 | 1.75 | 13 / 13.5 / 14.5 | 13 / 24 / 2.5 | 10.8 / 18 | 7.5 |
| M14 | 2.0 | 15 / 15.5 / 16.5 | - | - | - |
| M16 | 2.0 | 17 / 17.5 / 18.5 | 17 / 30 / 3 | 14.8 / 24 | 10.0 |
| M20 | 2.5 | 21 / 22 / 24 | 21 / 37 / 3 | 18 / 30 | 12.5 |
| M24 | 3.0 | 25 / 26 / 28 | 25 / 44 / 4 | 21.5 / 36 | 15.0 |

Vidalanma boyu (kılavuzlu delik): çelik 1d, dökme demir 1.25d, alüminyum 2d, plastik 2.5d.

## Sabit bilyalı rulmanlar

| kod | d | D | B | mil omzu ≥ | gövde omzu ≤ |
|---|---|---|---|---|---|
| 6000 | 10 | 26 | 8 | 13.4 | 22.6 |
| 6001 | 12 | 28 | 8 | 15.4 | 24.6 |
| 6002 | 15 | 32 | 9 | 18.6 | 28.4 |
| 6003 | 17 | 35 | 10 | 20.8 | 31.2 |
| 6004 | 20 | 42 | 12 | 24.6 | 37.4 |
| 6005 | 25 | 47 | 12 | 29.6 | 42.4 |
| 6006 | 30 | 55 | 13 | 35.2 | 49.8 |
| 6007 | 35 | 62 | 14 | 40.7 | 56.3 |
| 6008 | 40 | 68 | 15 | 45.9 | 62.1 |
| 6010 | 50 | 80 | 16 | 56.3 | 73.7 |
| 6200 | 10 | 30 | 9 | 14.2 | 25.8 |
| 6201 | 12 | 32 | 10 | 16.2 | 27.8 |
| 6202 | 15 | 35 | 11 | 19.2 | 30.8 |
| 6203 | 17 | 40 | 12 | 21.8 | 35.2 |
| 6204 | 20 | 47 | 14 | 25.7 | 41.3 |
| 6205 | 25 | 52 | 15 | 30.7 | 46.3 |
| 6206 | 30 | 62 | 16 | 36.7 | 55.3 |
| 6207 | 35 | 72 | 17 | 42.8 | 64.2 |
| 6208 | 40 | 80 | 18 | 48.4 | 71.6 |
| 6209 | 45 | 85 | 19 | 53.4 | 76.6 |
| 6210 | 50 | 90 | 20 | 58.4 | 81.6 |
| 6212 | 60 | 110 | 22 | 70.5 | 99.5 |

## Geçmeler (ISO 286, mm)

| ölçü | H7 | g6 | h6 | k6 | p6 |
|---|---|---|---|---|---|
| Ø10 | +0.000 / +0.015 | -0.014 / -0.005 | -0.009 / +0.000 | +0.001 / +0.010 | +0.015 / +0.024 |
| Ø20 | +0.000 / +0.021 | -0.020 / -0.007 | -0.013 / +0.000 | +0.002 / +0.015 | +0.022 / +0.035 |
| Ø25 | +0.000 / +0.021 | -0.020 / -0.007 | -0.013 / +0.000 | +0.002 / +0.015 | +0.022 / +0.035 |
| Ø30 | +0.000 / +0.021 | -0.020 / -0.007 | -0.013 / +0.000 | +0.002 / +0.015 | +0.022 / +0.035 |
| Ø40 | +0.000 / +0.025 | -0.025 / -0.009 | -0.016 / +0.000 | +0.002 / +0.018 | +0.026 / +0.042 |
| Ø50 | +0.000 / +0.025 | -0.025 / -0.009 | -0.016 / +0.000 | +0.002 / +0.018 | +0.026 / +0.042 |
| Ø60 | +0.000 / +0.030 | -0.029 / -0.010 | -0.019 / +0.000 | +0.002 / +0.021 | +0.032 / +0.051 |
| Ø80 | +0.000 / +0.030 | -0.029 / -0.010 | -0.019 / +0.000 | +0.002 / +0.021 | +0.032 / +0.051 |
| Ø100 | +0.000 / +0.035 | -0.034 / -0.012 | -0.022 / +0.000 | +0.003 / +0.025 | +0.037 / +0.059 |

## Sac (t = kalınlık)

| t | malzeme | iç radyus | K | min flanş | delik-büküm | delik-kenar |
|---|---|---|---|---|---|---|
| 1 | çelik | 1 | 0.4 | 4 | 3 | 1.5 |
| 1 | paslanmaz | 1.5 | 0.4 | 4 | 3.5 | 1.5 |
| 1.5 | çelik | 1.5 | 0.4 | 6 | 4.5 | 2.2 |
| 1.5 | paslanmaz | 2.25 | 0.4 | 6 | 5.2 | 2.2 |
| 2 | çelik | 2 | 0.4 | 8 | 6 | 3 |
| 2 | paslanmaz | 3 | 0.4 | 8 | 7 | 3 |
| 3 | çelik | 3 | 0.4 | 12 | 9 | 4.5 |
| 3 | paslanmaz | 4.5 | 0.4 | 12 | 10.5 | 4.5 |
| 4 | çelik | 4 | 0.4 | 16 | 12 | 6 |
| 4 | paslanmaz | 6 | 0.4 | 16 | 14 | 6 |

## Kaynak

Köşe kaynağı a ölçüsü: en az 3 mm, en çok 0,7 × ince parça kalınlığı (ör. 5 mm sacda a = 3–3,5 mm).

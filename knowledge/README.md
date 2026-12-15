# knowledge

Mekanik tasarım bilgi kartları. Ajan bir konuda karar verirken buradaki kartlara bakar.

## Kart nedir

Bir kart tek bir konuyu anlatan kısa bir Markdown dosyasıdır (örnek: sıkı geçmeler, çıkma açısı, film menteşe).
Kartlar alan klasörlerinde durur: `materials/`, `tolerancing/`, `fastening-joining/`, `mechanisms/`,
`machine-elements/`, `dfm-moulding/`, `dfm-machining/`, `dfm-additive/`, `dfm-other/`, `assembly/`, `enclosures/`.
`00-meta/` kart şablonunu ve Türkçe İngilizce terim sözlüğünü tutar.

Ajan önce [INDEX.md](INDEX.md) dizinini okur, yalnız eşleşen kartı açar.

## Frontmatter alanları

| Alan | Anlamı |
|---|---|
| `id` | dosya adı, `.md` olmadan |
| `title` | İngilizce başlık · Türkçe başlık |
| `domain` | klasör adı |
| `summary` | konunun kapsamı, bir satır, İngilizce |
| `when_to_use` | kartın açılacağı durum, bir satır, İngilizce |
| `keywords` | İngilizce ve Türkçe arama kelimeleri, `[a, b, c]` |
| `status` | `stub`, `draft` ya da `reviewed` |
| `confidence` | içeriğe güven düzeyi; taslakta `none` |
| `sources` | kaynak listesi, `[a, b]` |
| `updated` | son güncelleme tarihi |

## Kart kuralları

- Bir kart, bir konu.
- Sayılar yalnız "Sayılar" tablosunda: her satırda değer, birim ve kaynak.
- Kaynağı olmayan sayı karta girmez.
- Her kartta bir "Kontrol listesi" olur.
- Her kartta bir "CAD'de doğrula" tarifi olur: kuralın modelde nasıl ölçüleceği.
- Gövde bölümleri: Özet, Temel kurallar, Sayılar, Kontrol listesi, CAD'de doğrula, Kaynaklar.

Yeni kart için şablon: [00-meta/card-template.md](00-meta/card-template.md)

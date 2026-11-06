# Kontrakt danych v1

Oba główne pliki są tablicami JSON w UTF-8. Schematy w `scraper-results/` opisują pojedynczy element.
Nie identyfikuj produktów po nazwie ani po pozycji w tablicy.

## categories.json

| Pole | Znaczenie |
| --- | --- |
| `id` | Stały klucz: ścieżka kategorii w źródle, np. `/category/stal-vg-10`. |
| `name` | Nazwa z menu źródłowego. |
| `parent_id` | Klucz rodzica; `null` dla czterech wybranych grup. |
| `source_url` | Adres kategorii w źródle. |

Najpierw utwórz rodziców, później dzieci. Zapisz mapowanie `id` → ID PrestaShop.

## products.json

| Pole | Typ i znaczenie |
| --- | --- |
| `id` | String, ID źródłowego produktu, np. `91`. Klucz do aktualizacji bez duplikatów. |
| `source_url` | Adres karty źródłowej. |
| `name` | Nazwa produktu. |
| `description` | Zwykły tekst z podziałem na linie. Przy imporcie do HTML escapuj tekst i zamień podziały na akapity lub `<br>`. |
| `price_gross` | Decimal zapisany jako string, np. `359.00`; kwota brutto w PLN. |
| `currency` | Zawsze `PLN`. |
| `vat_rate` | Decimal jako string, np. `23`, albo `null`, jeśli źródło jej nie podało. |
| `weight_kg` | Decimal jako string, w kilogramach, albo `null`. Waga może być przybliżona zgodnie z opisem źródła. |
| `attributes` | Obiekt: nazwa cechy → lista wartości tekstowych. To cechy, nie automatycznie warianty. |
| `category_ids` | Lista kluczy z categories.json, zawierająca także rodziców podkategorii. |
| `image_urls` | Wszystkie znalezione adresy dużych zdjęć z galerii. |
| `images` | Tylko pomyślnie pobrane i przetworzone zdjęcia (domyślnie do 2). |
| `source_available` | `true`, `false` lub `null`: dostępność w źródle, nie projektowy stan magazynowy. |
| `scraped_at` | Czas UTC w formacie ISO 8601. |

`images[]`: `source_url`, `local_path`, `width`, `height`, `size_bytes`.
`local_path` jest względny do `scraper-assets/`, np. `images/91/abc.jpg`.
Pliki w `sample-images/` mają inne nazwy i służą jako próbka do repozytorium;
nie należy podstawiać ich automatycznie za wszystkie zdjęcia wskazane w `local_path`.

Importer używa `images[]` do importu; `image_urls[]` może zawierać również fotografie,
które nie przeszły kontroli rozdzielczości lub nie zostały pobrane przez limit zdjęć.
Każdy wyeksportowany produkt ma co najmniej jedno poprawne zdjęcie.

## Uzgodnienia z osobą od importu

- W PrestaShop cena bazowa jest ceną netto: oblicz ją na podstawie brutto i odczytanej stawki VAT
  oraz przypisz właściwą grupę reguł podatkowych. Zachowaj precyzję obliczeń; nie zaokrąglaj
  pośredniej ceny netto do dwóch miejsc, jeżeli powoduje to zmianę prezentowanej ceny brutto.
- `null` nie oznacza VAT 0% ani wagi 0 kg. Brakujące wartości wymagają jawnej decyzji zespołu.
- Stan magazynowy 0–10 oraz 5–20% produktów niedostępnych to osobne wymaganie inicjalizacji.
  Nie nadpisuj tym danych o rzeczywistej dostępności w eksporcie źródłowym.
- Ponowne uruchomienie importera aktualizuje po ID źródłowym. Produkt przypisany do kilku kategorii
  pozostaje jednym produktem.
- Import wariantów/promocji nie jest zaimplementowany w tym scraperze. Nie twórz kombinacji
  wyłącznie dlatego, że cecha ma kilka wartości.

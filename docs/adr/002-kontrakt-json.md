# ADR 002 — JSON i stałe ID źródła

Data: 2026-11-04. Status: propozycja do przeglądu zespołu.

## Kontekst

Scraper i importer są rozwijane przez różne osoby. Produkty należą do wielu kategorii,
a ponowne uruchomienie importera nie może tworzyć duplikatów.

## Opcje

1. CSV: wygodny do płaskich tabel, niewygodny dla wielu zdjęć i wielowartościowych cech.
2. JSON: naturalne listy i obiekty, walidacja Pydantic/JSON Schema.
3. Bezpośredni zapis do bazy PrestaShop: silna zależność od jej schematu i wersji.

## Decyzja

Eksportujemy osobne tablice categories.json i products.json. Kluczem produktu jest ID
odczytane ze źródła, kluczem kategorii jej ścieżka. Wartości pieniężne używają Decimal.
Brakujące dane opcjonalne są null. Importer zachowuje mapowanie ID źródła na ID PrestaShop.

## Konsekwencje

Można rozwijać import na małej próbce. Pydantic odrzuca niekompletne produkty.
Schemat i dokumentacja kontraktu muszą być aktualizowane razem z kodem.
JSON nie zawiera gotowych ID docelowej instalacji sklepu.

# Scraper — Groźne noże

Narzędzie pobiera dane z japonskienoze.pl do lokalnego projektu dydaktycznego na PrestaShop.
Nie publikuje sklepu, nie importuje danych do PrestaShop i nie wykonuje zakupów.
Uruchamiaj wszystkie komendy z głównego katalogu repozytorium, w którym znajduje się `scraper/`.
Wymagany Python 3.11 lub nowszy.

## Uruchomienie na Windows (PowerShell)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r scraper/requirements.txt
.\.venv\Scripts\python.exe -m pytest scraper/tests -q
.\.venv\Scripts\python.exe -m scraper --limit 16
```

Nie trzeba aktywować środowiska, dlatego polityka uruchamiania skryptów PowerShell nie blokuje tych komend.
Na Linux/macOS utwórz środowisko `python3 -m venv .venv` i zamiast powyższego interpretera użyj `.venv/bin/python`.

## Uruchomienie na Linux 

```powershell
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r scraper/requirements.txt
python3 -m pytest scraper/tests -q
python3 -m scraper --limit 16
```

Docelowe pobranie:

```powershell
.\.venv\Scripts\python.exe -m scraper --limit 1000
```

W zestawie jest mała próbka danych; to nie jest jeszcze kompletny zbiór wymagany na zaliczenie.
`--limit` oznacza docelową łączną liczbę produktów, a nie liczbę nowych produktów.
Scraper domyślnie próbuje zapisać po dwa różne zdjęcia dla każdego produktu.
Nie tworzy brakujących zdjęć i nie powiększa miniatur.
Wyników 1000 produktów i 50 produktów z dwoma zdjęciami nie należy deklarować przed sprawdzeniem raportu.
Czas pobierania zależy od dostępności sklepu; dla 1000 produktów i zdjęć przewiduj co najmniej kilkadziesiąt minut.

## Co przekazać zespołowi

- `scraper-results/products.json` — gotowe, zwalidowane produkty.
- `scraper-results/categories.json` — cztery grupy i osiem podkategorii z rzeczywistego menu.
- `scraper-results/product.schema.json`, `category.schema.json` — schemat pojedynczego rekordu.
- `scraper-results/report.json` — liczby produktów, zdjęć i obsadzenie kategorii.
- `scraper-assets/images/` — pełne, przygotowane zdjęcia; katalog poza Gitem.
- `scraper-results/sample-images/` — najwyżej 20 przykładowych zdjęć do repozytorium.

Format dla osoby implementującej import: [DATA_FORMAT.md](DATA_FORMAT.md).

Wybrano grupy: Kształty noży, Noże wg. zastosowań, Stale nierdzewne, Stale rdzewne/węglowe.
Są to istniejące grupy wewnątrz „Noże kuchenne”; w eksporcie mają `parent_id: null`,
aby importer mógł utworzyć cztery główne kategorie projektowego sklepu.
Każda ma dwie wybrane podkategorie. Wybór zapisano w `SCOPE` w `parsers.py`.
Nie eksportujemy całego asortymentu sklepu. Jeden produkt może należeć do kilku kategorii,
a jego opis i zdjęcia są pobierane tylko raz. Przypisania pochodzą z pobranych list kategorii;
nie są deklaracją wszystkich kategorii produktu w oryginalnym sklepie.

## Wznawianie i logi

Przerwij `Ctrl+C`, następnie uruchom tę samą komendę. HTML jest zapisany w `.scraper-cache/html/`;
kompletne produkty w `products.json`, a zdjęcia w `scraper-assets/`. Zapis JSON jest atomowy.
Przerwany produkt może wymagać ponownego parsowania HTML z cache; już zapisane zdjęcia są używane ponownie.
Pobrane listy są parsowane ponownie lokalnie, aby odtworzyć kolejkę i przypisania kategorii.

`errors.json` zawiera błędy bieżącego uruchomienia, a `.scraper-cache/scraper.log` zachowuje historię.
Błędy pojedynczego produktu nie przerywają całej pracy; produkty bez poprawnych zdjęć nie trafiają do wyniku.
Kod zakończenia 2 oznacza, że nie osiągnięto żądanej liczby produktów, także po kontrolowanym przerwaniu.
Niedostępny albo niepoprawny `robots.txt` zatrzymuje pracę. Przekierowania wymagają sprawdzenia adresu.

Wznowienie zachowuje stary stan cen i opisów. Aby wykonać nową sesję ze świeżymi danymi,
użyj osobnego katalogu wyników i cache:

```powershell
.\.venv\Scripts\python.exe -m scraper --limit 1000 --output scraper-results-new --cache .scraper-cache-new
```

Nie uruchamiaj dwóch procesów zapisujących do tych samych katalogów jednocześnie.
Jeśli pliki zdjęć są usunięte, rekord jest ponownie przetwarzany, a brakujące zdjęcia pobierane.

## Ograniczanie ruchu

Własny User-Agent: `GrozneNozeStudentScraper/1.0 (educational university project)`.
Co najmniej 1,1 sekundy między rozpoczęciami zapytań, także dla zdjęć i retry.
Uwzględniany jest dłuższy `Crawl-delay`; opcja `--delay` może dodatkowo zwolnić pobieranie.
Przy 429/5xx stosowane są trzy próby z przerwami. Nie ma równoległego pobierania.
Reguły `robots.txt` są sprawdzane także przy odczycie cache. Powtórzone grupy `User-agent: *`
są łączone, a wzorce z `*`, `$` oraz `Allow` są obsługiwane.

## Podział odpowiedzialności

| Plik | Odpowiedzialność |
| --- | --- |
| `parsers.py` | Odczytuje zapisany HTML: menu, listy, produkt. Bez sieci i zapisu plików. |
| `http.py` | Sieć, User-Agent, robots, retry, tempo, cache i atomowy zapis bajtów. |
| `models.py` | Waliduje kontrakt: wymagane pola, liczby, adresy i parametry zdjęć. |
| `images.py` | Pobiera duże zdjęcia, sprawdza rozdzielczość i kompresuje JPEG. |
| `__main__.py` | Steruje kolejką, przypisaniami kategorii, checkpointami i eksportem. |
| `tests/` | Sprawdza parser na lokalnych prawdziwych stronach oraz mechanizmy cache/zdjęć/robots. |

Przepływ: lista kategorii → adresy produktów → HTML produktu → parser → zdjęcia → walidacja → JSON.
Stałe ID produktu pochodzi z `data-product_id`, więc importer może zapamiętać mapowanie ID źródła na ID PrestaShop.
Ceny obsługuje `Decimal`, aby uniknąć błędów arytmetyki zmiennoprzecinkowej.
Brak VAT lub wagi zapisujemy jako `null`; nie zgadujemy wartości.

## Testy i kontrola przed PR

```powershell
.\.venv\Scripts\python.exe -m pytest scraper/tests -q
.\.venv\Scripts\python.exe -m ruff check scraper
```

Pliki `tests/fixtures/category.html`, `product.html` oraz `robots.txt` to wycinki zapisanych stron źródłowych
z 2026-11-04. Testy nie wysyłają zapytań do sklepu. Po zmianie HTML sklepu dostosuj selektory
oraz sprawdź nowe fixture; cache starego HTML nie udowadnia działania z nowym układem.

Przed scaleniem sprawdź `report.json`, `errors.json`, losowe produkty względem oryginału
i plików zdjęć. Zmiany wprowadzaj przez PR z przeglądem człowieka i oznaczeniem `ai-assisted`.
`docs/AI_LOG_ENTRY.md` zawiera materiał do dopisania w istniejącym `docs/AI_LOG.md`.

## Zdjęcia i Git

Nie commituj `scraper-assets/`, cache ani archiwum zdjęć.
Po pełnym pobraniu przygotuj archiwum:

```powershell
.\.venv\Scripts\python.exe -m scraper.pack_images
```

Powstaje `scraper-images.zip`, z katalogiem `images/` wewnątrz. Udostępnij je jako asset GitHub Release
(do 1 GB zgodnie z wymaganiami projektu). Po zmianie wydania zaktualizuj
adres i sumę SHA-256 w `importer/assets.py`. Polecenie `make import` samo pobiera
archiwum i uzupełnia `scraper-results/images/`. W razie potrzeby odtwarza brakujące
zdjęcia z `images[].source_url`. Aby wykorzystać lokalne wyniki scrapera, uruchom
`make import IMPORTER_ASSETS_DIR=scraper-assets`.

# Groźne noże

## Opis produktu

## Wersja PrestaShop
PrestaShop: 8.2.9

## Uruchomienie z czystego klona

Potrzebujesz Dockera z Compose v2, Make, Bash, curl, Git i Pythona 3.10+ z modułem
`venv`. W Windows użyj WSL 2. Polecenia wykonuj w głównym katalogu projektu.

### Konfiguracja jednorazowa

Jeśli nie masz `.env`, wykonaj `cp .env.example .env`. Ustaw dane administratora
i bazy oraz `PRESTASHOP_API_KEY` przed utworzeniem kontenerów. Klucz musi mieć
32 litery lub cyfry ASCII. Możesz wygenerować go poleceniem
`python3 -c "import secrets; print(secrets.token_hex(16))"`.
Wklej wynik do `.env`. Skrypt inicjalizacji sam nada uprawnienia w sklepie.

### Start i inicjalizacja

```bash
docker compose -f deploy/compose.yaml up -d --build
make init
make import IMPORT_IMAGE_WORKERS=4
```

`init` czeka na sklep i bazę, stosuje ustawienia z SQL i rejestruje klucz API.
`import` przygotowuje środowisko Pythona oraz ładuje kategorie, produkty, stany
i zdjęcia przez Webservice. Zachowaj kolejność i uruchamiaj bez opcji `make -j`.

`make init` instaluje także Omnibus Free 1.2.0. Gdy serwer autora jest niedostępny, umieść ZIP tej wersji w `deploy/omnifree.zip` albo ustaw `OMNIFREE_ZIP`.

Sklep działa pod [https://localhost/](https://localhost/). Przy pierwszej wizycie
przeglądarka może poprosić o zaakceptowanie lokalnego certyfikatu. Panel otwórz
pod [https://localhost/admin](https://localhost/admin) i użyj adresu wskazanego
przez PrestaShop. Nazwę katalogu panelu sprawdzisz także poleceniem
`docker compose -f deploy/compose.yaml exec prestashop sh -c 'ls -d admin*'`.

### Ponowny import

Po inicjalizacji wystarczy `make import`. Importer szuka rekordów po identyfikatorach
produktów oraz nazwach i rodzicach kategorii. Zależności instaluje przy pierwszym
uruchomieniu i po zmianie `importer/requirements.txt`. Ręczną reinstalację uruchamia
`make import-setup`.

### Zdjęcia

Importer sprawdza pliki wskazane w `scraper-results/products.json`. Jeśli brakuje
zdjęć lub pliki są uszkodzone, pobiera [archiwum Dane-v1](https://github.com/aCertainProgrammer/grozne_noze/releases/download/Dane-v1/scraper-images.zip)
(ok. 337 MiB), weryfikuje SHA-256 i uzupełnia `scraper-results/images/`.
ZIP jest tymczasowy i znika również po błędzie. Rozpakowane zdjęcia pozostają lokalnie
poza Gitem. Przy pełnym zestawie import pomija pobieranie.

Jeśli masz już `scraper-images/images/` i nie masz nowego katalogu, importer użyje
starej lokalizacji. Możesz też ustawić `IMPORTER_ASSETS_DIR` na katalog **zawierający**
`images/`, np. `make import IMPORTER_ASSETS_DIR=scraper-assets`.

Jeśli archiwum jest niedostępne, zmienione lub niekompletne, importer pobiera brakujące
oryginały z `source_url`, stosując reguły i kompresję scrapera. Odtworzenie całości
tą drogą trwa ponad 35 minut. Po błędzie ponów `make import`. Przy publikacji nowej
paczki zaktualizuj adres i sumę SHA-256 w `importer/assets.py`.

### Promocje i warianty

Na lokalnym sklepie importer grupuje pięć par z katalogu według atrybutu „Długość ostrza”. Każdy wariant ma własny SKU, cenę i stan. Przy przejściu z osobnych kart skrypt przenosi bieżące stany na warianty i wyłącza dawną kartę drugiej długości. Kolejny import aktualizuje ceny wariantów i zachowuje ich stan.

Po imporcie katalogu skrypt uruchamia rabat 10% na 20 dostępnych prostych produktach. Wypisuje ich identyfikatory, ceny bieżące i minima sprzed obniżki. Produkty z innymi cenami specjalnymi pomija. Ponowienie importu rozpoznaje już ustawione rabaty. Jeżeli brakuje udokumentowanej historii dla wymaganej liczby produktów, etap promocji kończy się błędem i cofa nowe rabaty. Import katalogu pozostaje zapisany.

`make import IMPORT_PROMOTION_COUNT=1` uruchamia partię dla jednego produktu, a `make import IMPORT_PROMOTION_COUNT=0` wykonuje sam import katalogu.

## Uruchamianie testów E2E

Po przygotowaniu pliku `.env` i uruchomieniu sklepu wykonaj w głównym katalogu repozytorium:

```bash
make test
```

Przy pierwszym uruchomieniu Make tworzy środowisko wirtualne `tests/.venv`, instaluje pakiety z `tests/requirements.txt` i pobiera Chromium. Następnie uruchamia cały scenariusz w trybie headless. Przy kolejnych uruchomieniach korzysta z przygotowanego środowiska.

Domyślny adres sklepu to `https://localhost/`. Aby uruchomić testy pod innym adresem, podaj go w parametrze `BASE_URL`:

```bash
make test BASE_URL=https://sklep.example.org
```

Wynik testu i czas wykonania pojawiają się w terminalu. Każde uruchomienie zapisuje wyniki w osobnym katalogu `artifacts/<data-czas>/`:

- `junit.xml` — raport JUnit z przebiegu testu.
- `playwright/` — katalog ze zrzutem ekranu w przypadku błędu.
- `faktura.pdf` — faktura zapisana po pomyślnym wykonaniu kroku pobierania.



## Backup
```bash
make backup ARCHIVE=backups/demo.tar.gz
```

## Restore

Użyj osobnego checkoutu z tym samym plikiem `.env` i świeżymi wolumenami
Compose. Skrypt odtwarza również pliki motywu w `shop/themes/grozne-noze`.
Ustaw osobne
`COMPOSE_PROJECT_NAME`. Na czas odtwarzania zwolnij porty usług.

```bash
make restore ARCHIVE=backups/demo.tar.gz
```

## Skład zespołu 
- Jacek Urbanowicz
- Piotr Ceberek
- Szymon Kraśniewski
- Wiktor Kujawiak

# Groźne noże

## Opis produktu

## Wersja PrestaShop
PrestaShop: 8.2.9

## Sposób uruchomienia
Aby uruchomić projekt, upewnij się, że masz zainstalowane i skonfigurowane następujące narzędzia:
- **Docker Engine** lub **Docker Desktop**.
- Narzędzie **Make** (natywne dla Linuksa/Maca). W systemie Windows zalecane użycie **WSL 2**.
- Skonfigurowany plik ze zmiennymi środowiskowymi `.env`. Jeśli go nie posiadasz, skopiuj przykładowy plik:
  ```bash
  cp .env.example .env
  ```
Aby uruchomić gotowy sklep na czystym środowisku, wykonaj poniższe polecenia w głównym katalogu projektu:

1. **Uruchomienie kontenerów:**
   Podnieś środowisko Dockera w tle, zainicjuje to pustą instancję sklepu oraz bazy danych. Znajdując się w folderze projektu `grozne_noze` wykonaj poniższą komendę:
   ```bash
   docker compose -f deploy/compose.yaml up -d --build
   ```
   Przy zastosowaniu flagi `-d` logi nie zostaną wyświetlone. Aby je sprawdzić należy znajdując się w tym samym folderze użyć komendy:
   ```bash
   docker compose -f deploy/compose.yaml logs prestashop
   ```

2. **Inicjalizacja sklepu**

   `make init` instaluje i poprawia Omnibus Free 1.2.0. Używa modułu obecnego w odtworzonym sklepie albo pobiera sprawdzony ZIP od autora. Jeśli masz lokalną kopię ZIP-a, umieść ją w `deploy/omnifree.zip` albo wskaż przez `make init OMNIFREE_ZIP=/ścieżka/omnifree.zip`.
   ```bash
   make init
   ```

3. **Dostęp do aplikacji:**

   **Widok klienta:**
   - **Przy każdym uruchomieniu:** Dostępny pod adresem [https://localhost/](https://localhost/)

   **Panel administratora:**
   - **Przy pierwszym uruchomieniu:** Przejdź pod adres [https://localhost/admin](https://localhost/admin). PrestaShop automatycznie zmieni nazwę tego folderu na losową ze względów bezpieczeństwa (np. `admin12345xyz`) i od razu Cię tam przekieruje.
   - **W przypadku zapomnienia adresu:** Jeśli zamkniesz kartę i nie znasz wygenerowanej nazwy, wpisz w terminalu poniższe polecenie, aby ją odzyskać:
     ```bash
     docker compose -f deploy/compose.yaml exec prestashop bash -c "ls -d admin*"
     ```
     Następnie przejdź pod adres: `https://localhost/[zwrócona_nazwa]`

## Import danych katalogu produktów

Importer (`importer/`) zasila sklep kategoriami, produktami, stanami magazynowymi oraz zdjęciami za pomocą PrestaShop Webservice API. Skrypt jest idempotentny - ponowne uruchomienie aktualizuje istniejące rekordy bez tworzenia duplikatów.

### Wymagania dodatkowe
- **Python 3** (na Linuxie/WSL wymagany również moduł `venv`, np. `sudo apt install python3-venv`).
- Uzupełniona zmienna `PRESTASHOP_API_KEY` w pliku `.env`.
- Pliki danych ze scrapera (pobrane z GitHub Releases - `scraper-images.zip`) umieszczone i rozpakowane w głównym katalogu projektu.

### Uruchomienie importu
Po uruchomieniu kontenerów i załadowaniu bazy (`make init`), wykonaj w głównym katalogu projektu:
```bash
make import
```
Na lokalnym sklepie importer grupuje pięć par z katalogu według atrybutu „Długość ostrza”. Każdy wariant ma własny SKU, cenę i stan. Przy przejściu z osobnych kart skrypt przenosi bieżące stany na warianty i wyłącza dawną kartę drugiej długości. Kolejny import aktualizuje ceny wariantów i zachowuje ich stan.

Po imporcie katalogu skrypt uruchamia rabat 10% na 20 dostępnych prostych produktach. Wypisuje ich identyfikatory, ceny bieżące i minima sprzed obniżki. Produkty z innymi cenami specjalnymi pomija. Ponowienie importu rozpoznaje już ustawione rabaty. Jeżeli brakuje udokumentowanej historii dla wymaganej liczby produktów, etap promocji kończy się błędem i cofa nowe rabaty. Import katalogu pozostaje zapisany.

`make import IMPORT_PROMOTION_COUNT=1` uruchamia partię dla jednego produktu, a `make import IMPORT_PROMOTION_COUNT=0` wykonuje sam import katalogu.

Przy pierwszym uruchomieniu `make` automatycznie utworzy środowisko wirtualne `importer/.venv`, zainstaluje wymagane pakiety z `importer/requirements.txt` i uruchomi import. Jeśli w przyszłości zajdzie potrzeba ręcznego przeinstalowania zależności, użyj:
```bash
make import-setup
```
## Uruchamianie testów E2E

Po przygotowaniu pliku `.env` i uruchomieniu sklepu wykonaj w głównym katalogu repozytorium:

```bash
make test
```

Przy pierwszym uruchomieniu Make tworzy środowisko wirtualne `tests/.venv`, instaluje pakiety z `tests/requirements.txt` i pobiera Chromium. Następnie uruchamia cały scenariusz w trybie headless. Przy kolejnych uruchomieniach korzysta z przygotowanego środowiska.

Domyślny adres sklepu to `https://localhost`. Aby uruchomić testy pod innym adresem, podaj go w parametrze `BASE_URL`:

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
```bash
make restore ARCHIVE=backups/demo.tar.gz
```

## Skład zespołu 
- Jacek Urbanowicz
- Piotr Ceberek
- Szymon Kraśniewski
- Wiktor Kujawiak

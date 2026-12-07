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

2. **Inicjalizacja bazy danych (odtwarzanie zrzutu):**
   Załaduj zapisany stan sklepu, strukturę bazy danych i konfigurację, przy użyciu polecenia:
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
Przy pierwszym uruchomieniu `make` automatycznie utworzy środowisko wirtualne `importer/.venv`, zainstaluje wymagane pakiety z `importer/requirements.txt` i uruchomi import. Jeśli w przyszłości zajdzie potrzeba ręcznego przeinstalowania zależności, użyj:
```bash
make import-setup
```

## Uruchamianie testów E2E

Wszystkie polecenia wykonuj z katalogu głównego repozytorium.

### Jednorazowe przygotowanie

```bash
make test-setup
```

Polecenie tworzy środowisko wirtualne `tests/.venv`, instaluje zależności z `tests/requirements.txt` i pobiera Chromium. Środowisko jest używane automatycznie przy każdym uruchomieniu testów.

## Uruchomienie testów

Polecenia wykonuj z katalogu głównego repozytorium. Przed uruchomieniem testów upewnij się, że plik `.env` jest przygotowany, a sklep działa pod adresem `https://localhost`.

### 1. Przygotuj środowisko testowe

```bash
make test-setup
```

Ten krok wykonaj raz. Makefile tworzy środowisko `tests/.venv`, instaluje zależności z `tests/requirements.txt` i pobiera przeglądarkę Chromium.

### 2. Uruchom testy

```bash
make test
```

Makefile uruchamia `pytest` za pomocą Pythona z `tests/.venv` i przekazuje adres sklepu przez parametr `--base-url`. Domyślna wartość `BASE_URL` to `https://localhost`. Cały test wykonuje się automatycznie w trybie headless. Nie trzeba aktywować środowiska ani klikać w przeglądarce.

### 3. Odczytaj wynik

W terminalu pojawi się wynik testu i czas wykonania. Raport JUnit XML zapisuje się w `artifacts/junit.xml`. Przy błędzie zrzut ekranu zapisuje się w podkatalogu `artifacts/playwright/`. Po pomyślnym pobraniu faktury znajdziesz ją w `artifacts/faktura.pdf`.

## Skład zespołu 
- Jacek Urbanowicz
- Piotr Ceberek
- Szymon Kraśniewski
- Wiktor Kujawiak

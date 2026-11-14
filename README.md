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
   docker compose -f deploy/compose.yaml up -d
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
   - **Przy każdym uruchomieniu:** Dostępny pod adresem [http://localhost:8080/](http://localhost:8080/)

   **Panel administratora:**
   - **Przy pierwszym uruchomieniu:** Przejdź pod adres [http://localhost:8080/admin](http://localhost:8080/admin). PrestaShop automatycznie zmieni nazwę tego folderu na losową ze względów bezpieczeństwa (np. `admin12345xyz`) i od razu Cię tam przekieruje.
   - **W przypadku zapomnienia adresu:** Jeśli zamkniesz kartę i nie znasz wygenerowanej nazwy, wpisz w terminalu poniższe polecenie, aby ją odzyskać:
     ```bash
     docker compose -f deploy/compose.yaml exec prestashop bash -c "ls -d admin*"
     ```
     Następnie przejdź pod adres: `http://localhost:8080/[zwrócona_nazwa]`

## Skład zespołu 
- Jacek Urbanowicz
- Piotr Ceberek
- Szymon Kraśniewski
- Wiktor Kujawiak

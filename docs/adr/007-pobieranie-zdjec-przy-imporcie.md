# ADR 007 — Automatyczne pobieranie zdjęć przy imporcie katalogu

9 grudnia 2026 r.

## Kontekst

[ADR 003](003-zdjecia-poza-git.md) przewiduje przechowywanie pełnego zbioru zdjęć
w GitHub Releases. Zgodnie z [ADR 006](006-data-import.md) osoba uruchamiająca sklep
musiała samodzielnie pobrać i rozpakować archiwum przed importem. Ten krok utrudniał
odtworzenie sklepu z czystego klona. Przy niepełnym katalogu zdjęć importer mógł
pominąć brakujące pliki i utworzyć produkty z niepełną galerią.

Niniejsza decyzja uzupełnia ADR 003 i zastępuje fragment ADR 006 dotyczący ręcznego
przygotowania zdjęć. Sposób importowania katalogu przez PrestaShop Webservice pozostaje
bez zmian.

## Rozważane opcje

1. **Ręczne rozpakowanie ZIP-a.** Proste w implementacji, ale wymaga dodatkowego kroku
   i znajomości układu katalogów.
2. **Pobieranie każdego zdjęcia ze sklepu źródłowego.** Pozwala odtworzyć pojedyncze
   pliki, ale przy pełnym katalogu przekracza limit 15 minut na uruchomienie sklepu.
3. **Automatyczne pobranie wydania i uzupełnienie braków ze źródła.** Pozwala szybko
   odtworzyć ustalony zestaw zdjęć i ponownie wykorzystać poprawne pliki lokalne.

## Decyzja

Wybieramy opcję 3. Przed wysłaniem produktów polecenie `make import` sprawdza zdjęcia
wskazane przez `local_path` w `products.json`. Jeśli wszystkie są poprawne, pomija
pobieranie. W przeciwnym razie importer wykonuje następujące kroki.

1. Pobiera `scraper-images.zip` z wydania `Dane-v1` do pliku tymczasowego i porównuje
   sumę SHA-256 z wartością zapisaną w `importer/assets.py`.
2. Z poprawnego archiwum wypakowuje tylko brakujące lub uszkodzone zdjęcia. Usuwa
   tymczasowy ZIP także w razie błędu.
3. Jeśli nadal brakuje plików, pobiera je z adresów `source_url`. Korzysta z obsługi
   `robots.txt`, ograniczenia tempa zapytań i kompresji zdjęć ze scrapera. Jeśli nie
   uda się odtworzyć kompletu, przerywa import przed wysłaniem produktów.

Domyślnie zdjęcia trafiają do `scraper-results/images/`. Jeśli ten katalog jeszcze
nie istnieje, importer może wykorzystać dotychczasowy `scraper-images/images/`.
Zmienna `IMPORTER_ASSETS_DIR` ma pierwszeństwo i wskazuje katalog zawierający `images/`.

## Konsekwencje

- Po uruchomieniu kontenerów wystarczy `make init import`. Rozpakowane zdjęcia
  pozostają poza Gitem i można je wykorzystać przy kolejnym imporcie.
- Przy publikacji nowej paczki trzeba zaktualizować jej adres i sumę SHA-256.
- Odtworzenie wszystkich zdjęć ze źródła zależy od dostępności oryginałów i trwa
  ponad 35 minut. Aby zmieścić się w limicie odbioru, potrzebujemy dostępnego wydania.

# Weryfikacja wersji startowej

Data: 2026-11-04. Środowisko wykonania: Python 3.12.

- `python -m pytest scraper/tests -q`: 12 testów zaliczonych.
- `python -m ruff check scraper`: brak błędów.
- Sprawdzono rzeczywisty HTML menu, ośmiu wybranych list podkategorii i kart produktów.
- Zapisano 5 kompletnych produktów oraz 6 zdjęć. To próbka do rozpoczęcia prac nad importem.
- Eksport zawiera 4 grupy i 8 podkategorii; część nie ma jeszcze produktów w tej małej próbce.
- Wszystkie rekordy sprawdzono modelem Pydantic, powiązania kategorii wskazują na istniejące klucze.
- Wszystkie wskazane pliki zdjęć istnieją, poprawnie otwierają się jako obrazy, mają dłuższy bok 800–1600 px i wielkość do 300 000 bajtów. Jedno zdjęcie sprawdzono także wizualnie.
- Wznowienie po przerwaniu użyło zapisanych produktów i lokalnego cache. Osobny test offline sprawdza ponowne uruchomienie bez pobierania zapisanego produktu i zdjęć.
- Część zapytań w środowisku wykonania kończyła się przekroczeniem czasu oczekiwania. Udokumentowane błędy zdjęć zachowano w `errors.json`. Przerwano dalsze pobieranie zdjęć problematycznego produktu, aby udostępnić zespołowi gotową próbkę. Ten produkt nie trafił do wyników.

Nie przeprowadzono pełnego pobrania 1000 produktów, importu do PrestaShop, ani testu 50 produktów z dwoma zdjęciami. `report.json` pokazuje te progi jako niespełnione. Testy parsera używają lokalnych wycinków rzeczywistego HTML.

Pełne pobranie: `python -m scraper --limit 1000`. Po jego zakończeniu sprawdź raport i błędy. Przy problemach z siecią można wznowić tę samą komendę.

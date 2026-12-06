# ADR 006 — Import katalogu przez PrestaShop Webservice API
Data: 2026-12-06.

## Kontekst
Katalog sklepu (12 kategorii, 1020 produktów oraz powiązane z nimi zdjęcia) jest generowany przez scraper do plików JSON (`scraper-results/`) oraz paczki zdjęć (`scraper-images/`). Potrzebujemy powtarzalnego, zautomatyzowanego mechanizmu zasilania lokalnej instancji PrestaShop 8.2.9 tymi danymi bez ręcznego wprowadzania ich w panelu administratora i bez ryzyka tworzenia duplikatów przy ponownym uruchomieniu.

## Opcje
1. Bezpośrednie wstrzykiwanie rekordów do bazy MySQL za pomocą skryptów SQL: szybkie, ale bardzo podatne na błędy - wymaga ręcznego utrzymywania spójności kilkunastu powiązanych tabel PrestaShop (w tym indeksów wyszukiwania, stanów magazynowych i miniatur zdjęć) i łatwo psuje sklep przy zmianach danych.
2. Ręczny import plików CSV przez panel administratora PrestaShop: wymaga przekształcania danych ze scrapera do formatu CSV oraz ręcznego przeklikiwania konfiguracji w przeglądarce przy każdym odtworzeniu środowiska.
3. Dedykowany, idempotentny importer w Pythonie (`importer/`) komunikujący się z PrestaShop Webservice API, uruchamiany przez oddzielny target `make import` z automatycznie zarządzanym środowiskiem wirtualnym (`importer/.venv`).

## Decyzja
Wybieramy opcję 3. Zaimplementowano modułowy importer w katalogu `importer/` korzystający z oficjalnego Webservice API PrestaShop (uwierzytelnianego kluczem `PRESTASHOP_API_KEY` z pliku `.env`). Skrypt weryfikuje istnienie kategorii i produktów przed zapisem, dzięki czemu jest w pełni idempotentny (aktualizuje istniejące rekordy zamiast tworzyć duplikaty), oraz sanityzuje nazwy pod kątem reguł walidacji PrestaShop. Proces uruchomienia zautomatyzowano w `Makefile` jako oddzielną komendę `make import` (oraz pomocniczą `make import-setup`), która automatycznie tworzy środowisko `importer/.venv` i instaluje zależności z `requirements.txt`. Rozpakowany katalog `/scraper-images/` dodano do `.gitignore`.

## Konsekwencje
Import całego katalogu (1020 produktów, stany magazynowe, kategorie i zdjęcia) można uruchomić jedną komendą `make import` z głównego katalogu projektu, niezależnie od podnoszenia kontenerów Dockera i bez zaśmiecania globalnego środowiska Pythona (zgodnie z PEP 668 na Linuxie/WSL). Wymaga to od członków zespołu jednorazowego pobrania i rozpakowania paczki `scraper-images.zip` z GitHub Releases, uzupełnienia `PRESTASHOP_API_KEY` w `.env` oraz posiadania pakietu `python3-venv` w środowisku Linux/WSL.
# ADR 003 — Pełne zdjęcia poza Gitem

Data: 2026-11-04. 

## Kontekst

Wymagania ograniczają repozytorium do 200 MB i zabraniają pełnego zbioru zdjęć w Git/Git LFS.
Jednocześnie import z czystego klona ma być odtwarzalny.

## Opcje

1. Zdjęcia w Git lub Git LFS: niezgodne z wymaganiami.
2. Zawsze pobierać ze sklepu źródłowego: import zależy od jego dostępności i czasu odpowiedzi.
3. Archiwum zdjęć jako asset Release oraz adresy źródłowe jako fallback.

## Decyzja

Pełne zdjęcia zapisujemy w ignorowanym scraper-assets/. Do Gita trafiają adresy,
parametry zdjęć i najwyżej 20 przykładów. Archiwum publikujemy ręcznie w Release.
JPEG ma dłuższy bok 800–1600 px i wielkość do 300 000 bajtów.
Odrzucamy zbyt małe oryginały; powiększenie miniatur nie poprawia rzeczywistej ostrości.

## Konsekwencje

Małe repozytorium, zdjęcia gotowe do importu, brak pobierania zapisanych plików przy wznowieniu.
Osoba od inicjalizacji musi obsłużyć pobranie i rozpakowanie archiwum oraz fallback.
Zmiana lub zniknięcie źródła nadal może uniemożliwić odtworzenie brakujących zdjęć.

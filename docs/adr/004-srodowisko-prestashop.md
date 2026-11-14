# ADR 004 — Środowisko Docker i automatyzacja z Makefile
Data: 2026-11-14.

## Kontekst
Projekt wymaga jednolitego środowiska deweloperskiego dla 4-osobowego zespołu. Zespół musi mieć możliwość szybkiego postawienia sklepu (PrestaShop 8.2.9) od zera, z zachowaniem wspólnej konfiguracji, struktury kategorii i produktów, aby uniknąć rozjazdów wersji i problemów "u mnie działa".

## Opcje
1. Lokalne środowiska (np. XAMPP/WAMP) i ręczny import/eksport bazy przez phpMyAdmin: duże ryzyko konfliktów wersji PHP/MySQL między systemami w zespole, czasochłonny proces odtwarzania bazy.
2. Wypychanie całego kodu źródłowego PrestaShop (rdzeń, vendor, wygenerowane pliki – miliony linii kodu) bezpośrednio do repozytorium Git: technicznie możliwe, ale drastycznie zwiększa wagę repozytorium, paraliżuje Code Review i generuje ogromne, bezsensowne konflikty (merge conflicts) przy synchronizacji.
3. Docker Compose (PrestaShop + MySQL + Mailpit) z automatyczną instalacją (`PS_INSTALL_AUTO=1`) oraz Make: pełna konteneryzacja, błyskawiczny start i wersjonowanie w Gicie wyłącznie zrzutów bazy (plik `init.sql`) oraz autorskiej konfiguracji.

## Decyzja
Stosujemy Docker Compose do konteneryzacji usług i narzędzie Make do automatyzacji zarządzania stanem sklepu (Opcja 3). Zespół będzie synchronizował dane za pomocą komend `make dump` (tworzenie zrzutu) oraz `make init` (odtwarzanie bazy i ujednolicanie panelu administratora). Kod rdzenia sklepu jest ignorowany w repozytorium, co zapewnia czystą historię zmian.

## Konsekwencje
Nowi członkowie zespołu mają identyczne, działające środowisko w 2 minuty po pobraniu repozytorium, a samo repozytorium pozostaje lekkie. Zmiany w strukturze sklepu wymuszają robienie zrzutów `make dump` przed zniszczeniem kontenerów (`down -v`). Narzędzie Make wymusza posiadanie środowiska WSL 2 (dla użytkowników Windows) zintegrowanego z Docker Desktop.
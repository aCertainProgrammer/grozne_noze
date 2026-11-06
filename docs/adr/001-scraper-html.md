# ADR 001 — Requests i BeautifulSoup
Data: 2026-11-04.

## Kontekst

W2 wymaga powtarzalnego pobierania danych, limitu tempa i testów na lokalnym HTML.
Sprawdzone karty i listy japonskienoze.pl zawierają dane w odpowiedzi HTML.

## Opcje

1. Requests + BeautifulSoup: proste zapytania i parser HTML, mało zależności.
2. Playwright: przeglądarka i JavaScript, większy koszt uruchamiania i utrzymania.

## Decyzja

Stosujemy Requests i BeautifulSoup, z osobnymi funkcjami parsowania bez dostępu do sieci.
Playwright pozostaje narzędziem E2E sklepu, nie jest zależnością scrapera.

## Konsekwencje

Parser można testować offline. Jeden klient kontroluje tempo i robots także dla zdjęć.
Zmiana selektorów w sklepie wymaga aktualizacji parsera i fixture.

# ADR 008 — Motyw potomny Classic i odtwarzanie wyglądu po imporcie katalogu

09 grudnia 2026 r.

## Kontekst

W sklepie „Groźne Noże” zmieniliśmy nagłówek, baner, karty produktów, koszyk i stopkę. Część zmian mieści się w CSS, ale PrestaShop zapisuje w bazie m.in. wybór kategorii w menu, link banera i treść informacji o dostawie. Było to widoczne już podczas konfiguracji: w katalogu działały cztery główne kategorie, a w nagłówku pojawiały się tylko trzy. Potrzebowaliśmy sposobu na odtworzenie całego widoku z czystego klona, także wtedy, gdy importer nada kategoriom inne ID.

## Rozważane opcje

1. **Edycja Classic i ręczna konfiguracja modułów.** Pozwala szybko poprawić działający sklep. Na następnej instalacji trzeba powtórzyć ustawienia panelu, a przy aktualizacji Classic uważać na własne zmiany w jego plikach.
2. **Odtworzenie pełnego backupu.** Przywraca gotowy wygląd razem z katalogiem, zamówieniami i konfiguracją całej instalacji. Wiąże wdrożenie zmian graficznych z konkretnym stanem bazy.
3. **Motyw potomny i jawna konfiguracja wyglądu w repozytorium.** Classic dostarcza układ stron i obsługę zakupów. Własny motyw zawiera style i grafiki, a skrypt stosuje ustawienia zależne od zaimportowanego katalogu.

## Decyzja

Wybieramy opcję 3. Motyw `grozne-noze` dziedziczy po Classic. W `assets/css/sklep.css` definiujemy m.in. bordowy akcent, odstępy w menu i wygląd kart. Baner, menu i stopka nadal korzystają z modułów PrestaShop.

Lokalny `make import` po pomyślnym imporcie katalogu i wykonaniu włączonych etapów wariantów i promocji uruchamia `deploy/apply-storefront.py`. Skrypt czyta `deploy/storefront/settings.json`, dopasowuje kategorie po nazwie i rodzicu, a następnie używa bieżących ID do ustawienia menu i przypisania miniatur. Kopiuje pliki, zapisuje konfigurację wyglądu i czyści cache. Uzupełnia to proces opisany w [ADR 006](006-data-import.md).

## Konsekwencje

- Zmiana koloru lub odstępów wymaga edycji arkusza motywu. Zmiana listy kategorii w nagłówku wymaga aktualizacji konfiguracji menu.
- Zmianę wykonaną w panelu trzeba przenieść do odpowiednich plików w repozytorium. Następny import ponownie zastosuje zapisaną konfigurację.
- Zmiana nazwy kategorii lub jej rodzica wymaga aktualizacji mapowania. Błąd wcześniejszego etapu importu zatrzymuje proces przed zastosowaniem wyglądu.

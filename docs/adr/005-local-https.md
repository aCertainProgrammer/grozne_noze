# ADR 005 — Lokalny ruch szyfrowany (HTTPS) i certyfikaty Self-Signed
Data: 2026-11-14.

## Kontekst
Zgodnie z wymaganiami projektowymi, sklep musi obsługiwać ruch wyłącznie przez bezpieczne połączenie (HTTPS), a zapytania HTTP mają być automatycznie przekierowywane (kod 301). Jednocześnie środowisko deweloperskie działa lokalnie (`localhost`), co uniemożliwia wykorzystanie standardowych urzędów certyfikacji (CA) do wygenerowania zaufanej "zielonej kłódki".

## Opcje
1. Praca na HTTP lokalnie i wdrażanie SSL tylko na docelowym serwerze produkcyjnym: tworzy rozbieżność między środowiskiem deweloperskim a produkcyjnym, uniemożliwia testowanie przekierowań 301, łamie wymaganie projektowe.
2. Próba podpięcia zewnętrznego certyfikatu pod adres `localhost`: technicznie niemożliwe, ponieważ urzędy certyfikacji nie weryfikują pętli zwrotnej z wiadomych względów.
3. Automatyczne generowanie samopodpisanego certyfikatu (Self-Signed) w procesie budowania obrazu Docker, mapowanie portu 443 i wymuszenie SSL w wewnętrznej konfiguracji PrestaShop.

## Decyzja
Wybieramy opcję 3. Rozszerzono `Dockerfile` o instalację narzędzia `openssl` oraz automatyczne generowanie certyfikatu dla domeny `localhost`. Zmodyfikowano `compose.yaml` mapując porty 80 i 443. Wymuszono SSL na wszystkich stronach z poziomu panelu PrestaShop, co skutkuje automatycznym generowaniem reguł przekierowań 301 w pliku `.htaccess`. Aktualny stan został zamrożony w zrzucie bazy `init.sql`.

## Konsekwencje
Środowisko deweloperskie wiernie symuluje produkcyjny, szyfrowany ruch sieciowy. Ponieważ certyfikat jest wystawiony samodzielnie, przeglądarki internetowe będą wyświetlać ostrzeżenie o "niezaufanym połączeniu" przy pierwszej wizycie (wymaga manualnego zaakceptowania ryzyka przez dewelopera). Zespół musi pamiętać o budowaniu obrazów z flagą `--build`, aby certyfikat wygenerował się w ich lokalnych kontenerach.
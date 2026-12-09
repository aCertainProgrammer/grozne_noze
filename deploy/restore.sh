#!/usr/bin/env bash
set -euo pipefail
umask 077
source "$(dirname -- "${BASH_SOURCE[0]}")/compose-common.sh"

if [[ $# -ne 1 || ! -f "$1" ]]; then
    fail 'Użycie: bash deploy/restore.sh ścieżka.tar.gz'
fi
backup_file="$1"

lock_shop_files
running_shop="$(compose ps --status running -q prestashop)"
if [[ -n "$running_shop" ]]; then
    fail 'Sklep już działa w tym projekcie Compose. Wybierz czysty projekt.'
fi
command -v curl >/dev/null || fail 'Do sprawdzenia sklepu po odtworzeniu potrzebny jest curl.'

# Rozpakuj i sprawdź kopię przed uruchomieniem kontenerów.
work_dir="$(mktemp -d)"
database_dump="$work_dir/database.sql"
shop_files="$work_dir/shop.tar"
trap 'rm -f -- "$database_dump" "$shop_files"; rmdir -- "$work_dir"' EXIT

# Sprawdź również końcówkę gzip, zanim zmienisz stan projektu.
gzip -t -- "$backup_file"
for file in "$database_dump" "$shop_files"; do
    tar -xOzf "$backup_file" -- "${file##*/}" > "$file"
    [[ -s "$file" ]] || fail "Brak danych w ${file##*/}."
done
tar -tf "$shop_files" >/dev/null
config_size="$(tar -xOf "$shop_files" ./app/config/parameters.php | wc -c)" \
    || fail 'Kopia nie zawiera konfiguracji instalacji PrestaShop.'
(( config_size > 0 )) || fail 'Pusta konfiguracja instalacji PrestaShop.'

# Uruchom sam MySQL. PrestaShop ma wystartować dopiero po odtworzeniu danych.
compose up -d db
wait_for_db

table_count="$(db_mysql -N -B --execute='
    SELECT COUNT(*)
    FROM information_schema.tables
    WHERE table_schema = DATABASE()
')"
if [[ "$table_count" != 0 ]]; then
    fail 'Baza docelowa zawiera tabele. Użyj świeżego projektu Compose.'
fi

# Kontener pomocniczy ma ten sam wolumen co sklep. Uruchamia tylko polecenia poniżej.
compose run --rm --no-deps -T --workdir "$shop_root" --entrypoint sh prestashop -ec '
    if [ -e app/config/parameters.php ]; then
        echo "Wolumen sklepu zawiera instalację PrestaShop." >&2
        exit 1
    fi

    tar --numeric-owner --same-permissions --exclude=./install \
        --exclude=./var/cache --exclude=./var/logs -xf -
    # Początkowa zawartość wolumenu może pochodzić z obrazu.
    rm -rf -- ./install ./var/cache ./var/logs
    install -d -o www-data -g www-data var/cache var/logs
' < "$shop_files"

db_mysql < "$database_dump"
compose up -d prestashop mailpit
wait_for_shop
compose exec -T prestashop sh -ec 'test ! -e /var/www/html/install && test ! -L /var/www/html/install' \
    || fail 'Po uruchomieniu sklepu pozostał katalog install.'
printf '%s\n' 'Odtworzony sklep odpowiada na https://localhost/.'

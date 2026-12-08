#!/usr/bin/env bash
set -eu
umask 077
source "$(dirname -- "${BASH_SOURCE[0]}")/compose-common.sh"

if [[ $# -ne 1 || ! -f "$1" ]]; then
    fail 'Użycie: bash deploy/restore.sh ścieżka.tar.gz'
fi
backup_file="$1"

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

tar -xzf "$backup_file" -C "$work_dir" -- database.sql shop.tar
for file in "$database_dump" "$shop_files"; do
    if [[ ! -s "$file" || -L "$file" ]]; then
        fail "Brak danych w $(basename -- "$file")."
    fi
done
if ! tar -tf "$shop_files" ./app/config/parameters.php >/dev/null 2>&1; then
    fail 'Kopia nie zawiera konfiguracji instalacji PrestaShop.'
fi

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

    tar --numeric-owner --same-permissions -xf -
    install -d -o www-data -g www-data var/cache var/logs
' < "$shop_files"

db_mysql < "$database_dump"
compose up -d prestashop mailpit
wait_for_shop
printf '%s\n' 'Odtworzony sklep odpowiada na https://localhost/.'

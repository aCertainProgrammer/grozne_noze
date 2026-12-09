#!/usr/bin/env bash
set -euo pipefail
umask 077
source "$(dirname -- "${BASH_SOURCE[0]}")/compose-common.sh"

(( $# <= 1 )) || fail 'Użycie: bash deploy/backup.sh [ścieżka.tar.gz]'
archive="${1:-"$deploy_dir/../backups/shop-$(date -u +%Y%m%dT%H%M%SZ).tar.gz"}"
archive_dir="$(dirname -- "$archive")"
mkdir -p -- "$archive_dir"
archive="$(cd -- "$archive_dir" && pwd)/$(basename -- "$archive")"
[[ ! -e "$archive" ]] || fail "Kopia już istnieje: $archive"

lock_shop_files
compose exec -T prestashop test -s "$shop_root/app/config/parameters.php" \
    || fail 'Uruchom najpierw zainstalowany sklep.'
wait_for_db
[[ "$(db_mysql -N -B --execute='SELECT 1 FROM ps_shop LIMIT 1')" == 1 ]] || fail 'Brak zainstalowanego sklepu w bazie.'

tmp="$(mktemp -d "$archive_dir/.shop-backup.XXXXXXXX")"
restart_shop=0
cleanup() {
    local status=$?
    if (( restart_shop )); then
        compose start prestashop || status=1
    fi
    rm -rf -- "$tmp"
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Przerwa w działaniu sklepu zapewnia zgodność plików z bazą.
restart_shop=1
compose stop prestashop
compose exec -T db sh -ec '
    export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"
    exec mysqldump --protocol=TCP --host=127.0.0.1 --user=root \
        --single-transaction --no-tablespaces --set-gtid-purged=OFF \
        --default-character-set=utf8mb4 "$MYSQL_DATABASE"
' > "$tmp/database.sql"

compose run --rm --no-deps -T --entrypoint tar prestashop \
    -C "$shop_root" --exclude=./install --exclude=./var/cache --exclude=./var/logs -cf - . > "$tmp/shop.tar"
compose start prestashop
restart_shop=0

tar -C "$tmp" -cf - database.sql shop.tar | gzip -1 > "$tmp/backup.tar.gz"
ln -- "$tmp/backup.tar.gz" "$archive"
printf 'Kopia zapisana w %s\n' "$archive"

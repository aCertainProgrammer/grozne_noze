#!/usr/bin/env bash

deploy_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
shop_root=/var/www/html

compose() {
    docker compose -f "$deploy_dir/compose.yaml" "$@"
}

fail() {
    printf '%s\n' "$*" >&2
    exit 1
}

lock_shop_files() {
    # Jeden checkout współdzieli katalog motywu nawet pomiędzy projektami Compose.
    exec 9<"$deploy_dir"
    flock -n 9 || fail 'Inny backup lub restore już trwa.'
}

db_mysql() {
    compose exec -T db sh -ec '
        export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"
        exec mysql --protocol=TCP --host=127.0.0.1 --user=root \
            --default-character-set=utf8mb4 --database="$MYSQL_DATABASE" "$@"
    ' sh "$@"
}

wait_for_db() {
    local attempt
    for attempt in {1..60}; do
        if db_mysql --execute='SELECT 1' > /dev/null 2>&1; then
            return
        fi
        sleep 2
    done
    fail 'MySQL nie jest gotowy. Sprawdź logi usługi db.'
}

wait_for_shop() {
    local attempt page
    local homepage='<body[^>]*[[:space:]]id="index"'
    for attempt in {1..90}; do
        if page="$(curl -kfSsL --max-redirs 3 --max-time 3 https://localhost/ 2>/dev/null)" &&
            [[ "$page" =~ $homepage ]]; then
            return
        fi
        sleep 2
    done
    fail 'Sklep nie odpowiada po HTTPS. Sprawdź logi usługi prestashop.'
}

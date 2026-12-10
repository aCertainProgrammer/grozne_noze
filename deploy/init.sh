#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/compose-common.sh"

compose exec -T -u root prestashop sh -ec '
    mkdir -p /var/www/html/var/cache /var/www/html/var/logs
    chown -R www-data:www-data /var/www/html/var/cache /var/www/html/var/logs
    chmod -R u+rwX /var/www/html/var/cache /var/www/html/var/logs
    assets=/var/www/html/themes/grozne-noze/assets
    if [ -d "$assets" ]; then
        install -d -o www-data -g www-data -m 0755 "$assets/cache"
    fi
'
wait_for_shop
wait_for_db
db_mysql < "$deploy_dir/init.sql"
db_mysql < "$deploy_dir/cms.sql"
# Blok 2 to „O sklepie” w konfiguracji motywu. Zachowaj jego pozostałe linki.
db_mysql <<'SQL'
UPDATE ps_link_block AS block
JOIN ps_hook AS hook ON hook.id_hook = block.id_hook AND hook.name = 'displayFooter'
SET block.content = JSON_SET(block.content, '$.cms', JSON_ARRAY('4', '3', '2', '1', '5'))
WHERE block.id_link_block = 2;
SQL
compose exec -T -u www-data prestashop php -r 'require "/var/www/html/config/config.inc.php"; Tools::clearAllCache();'

curl -kfSsL --max-redirs 3 --max-time 30 https://localhost/ | python3 "$deploy_dir/check-footer.py"

# Wartość klucza pozostaje w kontenerze i trafia do bazy przez stdin.
compose exec -T db sh -ec '
    key="${PRESTASHOP_API_KEY:-}"
    [ -n "$key" ] || exit 0
    case "$key" in
        *[!A-Za-z0-9]*) printf "%s\n" "Klucz API może zawierać tylko litery i cyfry." >&2; exit 1 ;;
    esac
    [ "${#key}" -eq 32 ] || { printf "%s\n" "Klucz API wymaga 32 znaków." >&2; exit 1; }

    export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"
    mysql --protocol=TCP --host=127.0.0.1 --user=root --database="$MYSQL_DATABASE" <<SQL
START TRANSACTION;
INSERT INTO ps_webservice_account (\`key\`, description, active)
SELECT "$key", "Importer katalogu", 1
WHERE NOT EXISTS (SELECT 1 FROM ps_webservice_account WHERE \`key\` = "$key");
SET @account_id = (SELECT id_webservice_account FROM ps_webservice_account WHERE \`key\` = "$key" LIMIT 1);
UPDATE ps_webservice_account SET active = 1 WHERE id_webservice_account = @account_id;
INSERT IGNORE INTO ps_webservice_account_shop (id_webservice_account, id_shop)
    SELECT @account_id, id_shop FROM ps_shop WHERE active = 1 AND deleted = 0;
INSERT IGNORE INTO ps_webservice_permission (resource, method, id_webservice_account) VALUES
    ("categories", "GET", @account_id), ("categories", "POST", @account_id), ("categories", "PUT", @account_id),
    ("images", "GET", @account_id), ("images", "POST", @account_id), ("images", "DELETE", @account_id),
    ("products", "GET", @account_id), ("products", "POST", @account_id), ("products", "PUT", @account_id),
    ("stock_availables", "GET", @account_id), ("stock_availables", "PUT", @account_id),
    ("tax_rule_groups", "GET", @account_id);
COMMIT;
SQL
'

bash "$deploy_dir/install-omnifree.sh"
docker compose -f deploy/compose.yaml cp deploy/modules/gncookies prestashop:/var/www/html/modules/gncookies
docker compose -f deploy/compose.yaml exec -T prestashop chown -R www-data:www-data /var/www/html/modules/gncookies
docker compose -f deploy/compose.yaml exec -T -u www-data prestashop php bin/console prestashop:module install gncookies

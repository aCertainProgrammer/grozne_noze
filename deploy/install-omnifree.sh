#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/compose-common.sh"

archive="${OMNIFREE_ZIP:-$deploy_dir/omnifree.zip}"
patch_file="$deploy_dir/omnifree-1.2.0.patch"
module_path="$shop_root/modules/omnifree"
work_dir="$(mktemp -d)"
trap 'rm -rf -- "$work_dir"' EXIT

if compose exec -T prestashop test -f "$module_path/omnifree.php"; then
    compose cp "prestashop:$module_path" "$work_dir/omnifree"
    from_backup=1
else
    if [[ ! -f "$archive" ]]; then
        [[ -z "${OMNIFREE_ZIP:-}" ]] || fail "Brak pliku: $archive"
        archive="$work_dir/omnifree.zip"
        curl -fsSL --max-time 30 -o "$archive" \
            'https://mypresta.eu/content/uploads/2026/08/omnifree.zip' \
            || fail 'Nie udało się pobrać Omnibus Free. Ustaw OMNIFREE_ZIP na lokalny ZIP 1.2.0.'
        checksum="$(python3 -c 'from hashlib import sha256; from pathlib import Path; import sys; print(sha256(Path(sys.argv[1]).read_bytes()).hexdigest())' "$archive")"
        [[ "$checksum" = 1bb18db226021627d90c492314b5d75cb7ee445fb7cc87b07fd040422399c4d0 ]] \
            || fail 'Pobrany ZIP różni się od sprawdzonej wersji 1.2.0. Ustaw OMNIFREE_ZIP.'
    fi
    python3 -m zipfile -e "$archive" "$work_dir"
    from_backup=0
fi

# Normalize the working copy before validating the original module patch.
history_patch="$deploy_dir/omnifree-first-price.patch"
had_history_patch=0
if git -C "$work_dir" apply --reverse --check "$history_patch" 2>/dev/null; then
    git -C "$work_dir" apply --reverse "$history_patch"
    had_history_patch=1
fi

if git -C "$work_dir" apply --ignore-space-change --reverse --check "$patch_file" 2>/dev/null; then
    needs_copy="$((1 - from_backup))"
elif git -C "$work_dir" apply --ignore-space-change --check "$patch_file"; then
    git -C "$work_dir" apply --ignore-space-change "$patch_file"
    needs_copy=1
else
    fail 'Poprawka wymaga Omnibus Free 1.2.0 w wersji dla PrestaShop 8.'
fi

git -C "$work_dir" apply "$history_patch"
if [[ "$had_history_patch" = 0 ]]; then
    needs_copy=1
fi

if [[ "$needs_copy" = 1 ]]; then
    if [[ "$from_backup" = 1 ]]; then
        for file in omnifree.php translations/pl.php; do
            compose cp "$work_dir/omnifree/$file" "prestashop:$module_path/$file"
        done
    else
        compose cp "$work_dir/omnifree" "prestashop:$module_path"
    fi
fi

installed="$(db_mysql -NB --execute="SELECT COUNT(*) FROM ps_module WHERE name = 'omnifree'")"
if [[ "$installed" = 0 ]]; then
    compose exec -T --user www-data --workdir "$shop_root" prestashop \
        php bin/console --no-interaction prestashop:module install omnifree
fi

enabled="$(db_mysql -NB --execute="
    SELECT COUNT(*) FROM ps_module AS m
    JOIN ps_module_shop AS ms ON ms.id_module = m.id_module
    JOIN ps_configuration AS cfg ON cfg.name = 'PS_SHOP_DEFAULT' AND cfg.value = ms.id_shop
    WHERE m.name = 'omnifree' AND m.active = 1
")"
if [[ "$enabled" = 0 ]]; then
    compose exec -T --user www-data --workdir "$shop_root" prestashop \
        php bin/console --no-interaction prestashop:module enable omnifree
fi

# W kopiach z Classic domyślny after_price działa na karcie, a lista używa old_price.
db_mysql --execute="
    UPDATE ps_configuration SET value = 'old_price', date_upd = NOW()
    WHERE name = 'OMNIFREE_POSITION_LIST' AND value = 'after_price'
      AND EXISTS (SELECT 1 FROM ps_shop WHERE theme_name = 'classic' AND active = 1)
"

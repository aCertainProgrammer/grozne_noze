import json
import os
import subprocess
import sys
from urllib.parse import urlsplit

from categories import import_categories
from client import PrestaShopClient
from config import PROJECT_ROOT, load_config
from products import import_products


def run_shop_php(script_name: str, *args: str) -> int:
    deploy = PROJECT_ROOT / "deploy"
    command = [
        "docker", "compose", "-f", str(deploy / "compose.yaml"),
        "exec", "-T", "--user", "www-data", "--workdir", "/var/www/html",
        "prestashop", "php", "--", *args,
    ]
    sys.stdout.flush()
    with (deploy / script_name).open("rb") as script:
        return subprocess.run(command, stdin=script).returncode


def main() -> int:
    config = load_config()
    local_shop = urlsplit(config.base_url).hostname in {"localhost", "127.0.0.1", "::1"}
    promotion_count = int(os.getenv("IMPORT_PROMOTION_COUNT", "20" if local_shop else "0"))
    if promotion_count < 0:
        raise ValueError("IMPORT_PROMOTION_COUNT musi być liczbą nieujemną.")
    if promotion_count and not local_shop:
        raise ValueError("Promocje D3 wymagają lokalnego sklepu Docker Compose.")
    client = PrestaShopClient(config)

    print(f"Łączenie z PrestaShop API: {config.base_url}/api ...")
    client.ping()
    print("Połączenie OK.")

    print(f"Import kategorii z: {config.categories_file}")
    category_map, cat_stats = import_categories(client, config)
    print(
        f"Kategorie — utworzono: {cat_stats.created}, "
        f"zaktualizowano: {cat_stats.updated}, odrzucono: {cat_stats.rejected}"
    )

    print(f"Import produktów z: {config.products_file}")
    prod_stats, promotion_candidates, variant_products = import_products(
        client, config, category_map, include_variants=local_shop,
    )
    print(
        f"Produkty — utworzono: {prod_stats.created}, "
        f"zaktualizowano: {prod_stats.updated}, odrzucono: {prod_stats.rejected}"
    )

    if variant_products:
        status = run_shop_php("apply-variants.php", json.dumps(variant_products))
        if status:
            return status

    if promotion_count:
        status = run_shop_php("apply-promotions.php", str(promotion_count), *map(str, promotion_candidates))

        if status:
            return status

    if local_shop:
        return subprocess.run([sys.executable, str(PROJECT_ROOT / "deploy" / "apply-storefront.py")]).returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())

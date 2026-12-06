import sys

from categories import import_categories
from client import PrestaShopClient
from config import load_config
from products import import_products


def main() -> int:
    config = load_config()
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
    prod_stats = import_products(client, config, category_map)
    print(
        f"Produkty — utworzono: {prod_stats.created}, "
        f"zaktualizowano: {prod_stats.updated}, odrzucono: {prod_stats.rejected}"
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
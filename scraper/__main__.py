"""Uruchamiaj z katalogu głównego: python -m scraper --limit 1000."""

import argparse
import json
import logging
import shutil
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from pydantic import TypeAdapter

from .http import Client, atomic_bytes
from .images import download_image
from .models import Category, Product
from .parsers import BASE, canonical, parse_categories, parse_listing, parse_product

LOG = logging.getLogger("scraper")


def save_json(path, value):
    atomic_bytes(path, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


def ancestors(leaf, categories):
    result = []
    by_id = {c.id: c for c in categories}
    while leaf is not None:
        result.append(leaf)
        leaf = by_id[leaf].parent_id
    return result


def export(output, products, categories, assets):
    rows = [
        product.model_dump(mode="json")
        for product in sorted(products.values(), key=lambda product: product.id)
    ]
    save_json(output / "products.json", rows)
    save_json(output / "categories.json", [c.model_dump(mode="json") for c in categories])
    counts = {
        c.id: sum(c.id in product.category_ids for product in products.values()) for c in categories
    }
    images = [i for product in products.values() for i in product.images]
    report = {
        "schema_version": 1,
        "product_count": len(products),
        "products_with_two_images": sum(len(product.images) >= 2 for product in products.values()),
        "image_count": len(images),
        "category_counts": counts,
        "missing_vat": sum(product.vat_rate is None for product in products.values()),
        "missing_weight": sum(product.weight_kg is None for product in products.values()),
        "requirements": {
            "at_least_1000_products": len(products) >= 1000,
            "at_least_50_products_with_two_images": sum(
                len(product.images) >= 2 for product in products.values()
            )
            >= 50,
            "all_selected_categories_nonempty": all(counts.values()),
            "image_dimensions_and_size": all(
                800 <= max(i.width, i.height) <= 1600 and i.size_bytes <= 300_000 for i in images
            ),
        },
    }
    save_json(output / "report.json", report)
    sample_dir = output / "sample-images"
    sample_dir.mkdir(exist_ok=True)
    for old in sample_dir.glob("*.jpg"):
        old.unlink()
    for i, img in enumerate(images[:20], 1):
        shutil.copy2(assets / img.local_path, sample_dir / f"{i:02d}-{Path(img.local_path).name}")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--limit", type=int, default=1000, help="Docelowa liczba produktów w zbiorze"
    )
    parser.add_argument("--output", type=Path, default=Path("scraper-results"))
    parser.add_argument("--assets", type=Path, default=Path("scraper-assets"))
    parser.add_argument("--cache", type=Path, default=Path(".scraper-cache"))
    parser.add_argument("--delay", type=float, default=1.1)
    parser.add_argument("--images-per-product", type=int, default=2)
    args = parser.parse_args()
    if args.limit < 1 or args.images_per_product < 1:
        parser.error("limit i images-per-product muszą być dodatnie")
    args.output.mkdir(parents=True, exist_ok=True)
    args.cache.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(args.cache / "scraper.log", encoding="utf-8"),
        ],
    )
    products = {}
    existing = args.output / "products.json"
    if existing.exists():
        for product in TypeAdapter(list[Product]).validate_json(existing.read_bytes()):
            if all((args.assets / img.local_path).exists() for img in product.images):
                products[str(product.source_url)] = product
    save_json(args.output / "product.schema.json", Product.model_json_schema())
    save_json(args.output / "category.schema.json", Category.model_json_schema())
    client = Client(args.cache / "html", delay=args.delay)
    categories = parse_categories(client.get(BASE + "/category/noze-kuchenne"))
    leafs = [c for c in categories if c.parent_id is not None]
    urls_by_id = {product.id: url for url, product in products.items()}
    memberships = defaultdict(set)
    current = {c.id: str(c.source_url) for c in leafs}
    visited = set()
    attempted = set()
    errors = []
    try:
        while current and len(products) < args.limit:
            queues = {}
            following = {}
            for category in leafs:
                url = current.get(category.id)
                if not url or url in visited:
                    continue
                try:
                    links, next_url = parse_listing(client.get(url), url)
                    visited.add(url)
                    queues[category.id] = links
                    if next_url and next_url not in visited:
                        if canonical(next_url).split("?", 1)[0] != str(category.source_url):
                            raise ValueError("Paginacja prowadzi poza kategorię")
                        following[category.id] = next_url
                    for link in links:
                        memberships[link].update(ancestors(category.id, categories))
                        if link in products:
                            products[link].category_ids = sorted(
                                set(products[link].category_ids) | memberships[link]
                            )
                except Exception as exc:
                    LOG.exception("Błąd kategorii %s", url)
                    errors.append({"url": url, "error": str(exc)})
            max_rows = max((len(q) for q in queues.values()), default=0)
            for row in range(max_rows):
                for links in queues.values():
                    if len(products) >= args.limit:
                        break
                    if row >= len(links):
                        continue
                    url = links[row]
                    if url in products or url in attempted:
                        continue
                    attempted.add(url)
                    try:
                        data = parse_product(client.get(url), url)
                        if data["id"] in urls_by_id:
                            existing_product = products[urls_by_id[data["id"]]]
                            existing_product.category_ids = sorted(
                                set(existing_product.category_ids) | memberships[url]
                            )
                            continue
                        images = []
                        for image_url in data["image_urls"]:
                            try:
                                images.append(
                                    download_image(client, image_url, data["id"], args.assets)
                                )
                            except Exception as exc:
                                LOG.warning("Błąd zdjęcia %s: %s", image_url, exc)
                                errors.append({"url": image_url, "error": str(exc)})
                            if len(images) >= args.images_per_product:
                                break
                        product = Product(
                            **data,
                            category_ids=sorted(memberships[url]),
                            images=images,
                            scraped_at=datetime.now(timezone.utc).isoformat(),
                        )
                        products[url] = product
                        urls_by_id[product.id] = url
                        save_json(
                            existing,
                            [product.model_dump(mode="json") for product in products.values()],
                        )
                        LOG.info("Zapisano %s/%s: %s", len(products), args.limit, product.name)
                    except Exception as exc:
                        LOG.exception("Odrzucony produkt %s", url)
                        errors.append({"url": url, "error": str(exc)})
                if len(products) >= args.limit:
                    break
            current = following
    except KeyboardInterrupt:
        LOG.warning("Przerwano. Ta sama komenda wznowi pobieranie.")
    finally:
        report = export(args.output, products, categories, args.assets)
        save_json(args.output / "errors.json", errors)
        LOG.info("Podsumowanie: %s", json.dumps(report, ensure_ascii=False))
    if len(products) < args.limit:
        LOG.warning(
            "Zbiór jest niepełny: %s/%s. Sprawdź errors.json i log.", len(products), args.limit
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

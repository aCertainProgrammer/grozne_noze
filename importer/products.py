import json
import os
import random
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from requests import RequestException

from assets import prepare_images
from client import PrestaShopAPIError, PrestaShopClient
from config import ImporterConfig
from utils import ImportStats, add_lang_field, gross_to_net, plain_text_to_html, sanitize_catalog_name, slugify


BLADE_LENGTH_PAIRS = (
    ("1220", "18 cm", "1219", "21 cm"),
    ("232", "24 cm", "233", "27 cm"),
    ("2409", "18 cm", "2408", "20 cm"),
    ("137", "24 cm", "381", "27 cm"),
    ("2177", "12 cm", "2178", "15 cm"),
)


def _load_tax_rule_groups(client: PrestaShopClient) -> dict[int, int]:
    """Mapuje stawkę VAT (np. 23, 8, 5, 0) na id_tax_rules_group w PrestaShop."""
    xml_root = client.get_xml("tax_rule_groups", params={"display": "full"})
    rate_map: dict[int, int] = {}

    for group in xml_root.findall("./tax_rule_groups/tax_rule_group"):
        group_id_el = group.find("id")
        name_el = group.find("name")
        active_el = group.find("active")

        if group_id_el is None or not group_id_el.text or name_el is None or not name_el.text:
            continue
        if active_el is not None and active_el.text == "0":
            continue

        match = re.search(r"(\d+)\s*%", name_el.text)
        if match:
            rate = int(match.group(1))
            rate_map.setdefault(rate, int(group_id_el.text))

    return rate_map


def _resolve_tax_group_id(vat_rate: Decimal, tax_map: dict[int, int]) -> int:
    rate_int = int(vat_rate.to_integral_value())
    if rate_int == 0:
        return 0
    return tax_map.get(rate_int, tax_map.get(23, 1))


def _compute_stock_quantity(source_id: str) -> int:
    """Deterministycznie zwraca 0 dla ~12% produktów, a 1–10 dla pozostałych."""
    rng = random.Random(f"grozne-noze-stock-{source_id}")
    if rng.random() < 0.12:
        return 0
    return rng.randint(1, 10)


def _find_existing_product(client: PrestaShopClient, reference: str) -> ET.Element | None:
    response_xml = client.get_xml(
        "products",
        params={
            "filter[reference]": f"[{reference}]",
            "display": "[id,product_type,active,price,weight,id_tax_rules_group,date_add]",
        },
    )
    return response_xml.find("./products/product")


def _extract_product_id(response_xml: ET.Element) -> int:
    id_el = response_xml.find("./product/id")
    if id_el is None or not id_el.text:
        raise ValueError("Odpowiedź API nie zawiera pola product/id.")
    return int(id_el.text)


def _build_product_xml(
    *,
    reference: str,
    name: str,
    description_html: str,
    price_net: Decimal,
    weight_kg: Decimal,
    tax_group_id: int,
    category_ids: list[int],
    language_id: int,
    product_id: int | None = None,
    active: bool = True,
) -> ET.Element:
    root = ET.Element("prestashop")
    prod = ET.SubElement(root, "product")

    if product_id is not None:
        ET.SubElement(prod, "id").text = str(product_id)

    default_cat_id = category_ids[-1]

    ET.SubElement(prod, "id_category_default").text = str(default_cat_id)
    ET.SubElement(prod, "id_tax_rules_group").text = str(tax_group_id)
    ET.SubElement(prod, "reference").text = reference
    ET.SubElement(prod, "price").text = f"{price_net:.6f}"
    ET.SubElement(prod, "weight").text = f"{weight_kg:.3f}"
    ET.SubElement(prod, "active").text = str(int(active))
    ET.SubElement(prod, "state").text = "1"
    ET.SubElement(prod, "minimal_quantity").text = "1"
    ET.SubElement(prod, "available_for_order").text = "1"
    ET.SubElement(prod, "show_price").text = "1"
    ET.SubElement(prod, "visibility").text = "both"

    add_lang_field(prod, "name", name, language_id)
    add_lang_field(prod, "link_rewrite", slugify(name, fallback=f"produkt-{reference}"), language_id)
    add_lang_field(prod, "description", description_html, language_id)

    associations = ET.SubElement(prod, "associations")
    categories_el = ET.SubElement(associations, "categories")
    for cat_id in category_ids:
        cat_el = ET.SubElement(categories_el, "category")
        ET.SubElement(cat_el, "id").text = str(cat_id)

    return root


def _update_stock(client: PrestaShopClient, product_id: int, quantity: int) -> None:
    response_xml = client.get_xml(
        "stock_availables",
        params={
            "filter[id_product]": f"[{product_id}]",
            "filter[id_product_attribute]": "[0]",
            "display": "full",
        },
    )
    stock_el = response_xml.find("./stock_availables/stock_available")
    if stock_el is None:
        raise ValueError(f"Brak rekordu stock_available dla produktu id={product_id}.")

    stock_id_el = stock_el.find("id")
    qty_el = stock_el.find("quantity")
    if stock_id_el is None or not stock_id_el.text or qty_el is None:
        raise ValueError(f"Niekompletny rekord stock_available dla produktu id={product_id}.")

    qty_el.text = str(quantity)

    payload = ET.Element("prestashop")
    payload.append(stock_el)
    client.put_xml(f"stock_availables/{stock_id_el.text}", payload)


def _sync_product_images(
    client: PrestaShopClient,
    product_id: int,
    images: list[dict[str, Any]],
    assets_dir: Path,
    *,
    check_existing: bool,
) -> None:
    if not images:
        return

    if check_existing:
        try:
            existing_xml = client.get_xml(f"images/products/{product_id}")
            if existing_xml.findall(".//declination"):
                return
        except PrestaShopAPIError as exc:
            if exc.status_code != 404:
                raise

    for img in images:
        rel_path = str(img.get("local_path") or "").strip()
        if not rel_path:
            continue
        img_path = assets_dir / rel_path
        if not img_path.is_file():
            raise FileNotFoundError(f"Brak pliku zdjęcia: {img_path}")
        client.post_image(product_id, img_path)


def _upload_images(config: ImporterConfig, jobs: dict, workers: int) -> None:
    if not jobs:
        return

    # Każdy worker ma własną sesję HTTP. Galeria produktu trafia do jednego workera.
    def upload_batch(batch):
        api = PrestaShopClient(config)
        failed = 0
        with api.session:
            for index, (product_id, (images, check_existing)) in enumerate(batch, 1):
                try:
                    _sync_product_images(
                        api, product_id, images, config.assets_dir,
                        check_existing=check_existing,
                    )
                except (PrestaShopAPIError, RequestException, OSError, ET.ParseError) as exc:
                    failed += 1
                    print(f"[IMAGE][ERROR] Produkt {product_id}: {exc}", flush=True)
                if index % 25 == 0:
                    print(f"[IMAGE] Przetworzono {index}/{len(batch)} galerii w partii.", flush=True)
        return failed

    print(f"[IMAGE] Galerie: {len(jobs)}. Równoległe wysyłki: {workers}.", flush=True)
    batches = [[] for _ in range(workers)]
    for index, job in enumerate(jobs.items()):
        batches[index % workers].append(job)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(upload_batch, batch) for batch in batches if batch]
        failed = sum(future.result() for future in as_completed(futures))
    if failed:
        raise RuntimeError(f"Błąd wysyłki zdjęć dla {failed} produktów. Sprawdź wpisy [IMAGE][ERROR].")
    print(f"[IMAGE] Zakończono obsługę {len(jobs)} galerii.", flush=True)


def _parse_decimal(raw: Any, default: Decimal) -> Decimal:
    if raw is None or str(raw).strip() == "":
        return default
    return Decimal(str(raw).strip())


def load_products(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError(f"Plik {path} musi zawierać tablicę JSON.")
    return data


def import_products(
    client: PrestaShopClient,
    config: ImporterConfig,
    category_id_map: dict[str, int],
    *,
    include_variants: bool,
) -> tuple[ImportStats, list[int], list[dict[str, Any]]]:
    image_workers = int(os.getenv("IMPORT_IMAGE_WORKERS", "4"))
    if image_workers < 1:
        raise ValueError("IMPORT_IMAGE_WORKERS musi wynosić co najmniej 1.")

    raw_products = load_products(config.products_file)
    prepare_images(raw_products, config.assets_dir)
    products_by_ref = {str(item.get("id") or "").strip(): item for item in raw_products}
    pairs = {
        primary: (primary_length, alternate, alternate_length)
        for primary, primary_length, alternate, alternate_length in BLADE_LENGTH_PAIRS
        if include_variants and primary in products_by_ref and alternate in products_by_ref
    }
    alternate_refs = {alternate for _, alternate, _ in pairs.values()}
    # A partial catalog can update ordinary products while preserving already grouped pairs.
    incomplete_parents = {
        reference: primary
        for primary, _, alternate, _ in BLADE_LENGTH_PAIRS
        for reference in (primary, alternate)
        if include_variants and reference in products_by_ref and primary not in pairs
    }
    tax_map = _load_tax_rule_groups(client)
    stats = ImportStats()
    image_jobs = {}
    promotion_candidates = []
    variant_products = []

    for idx, item in enumerate(raw_products, start=1):
        source_id = str(item.get("id") or "").strip()
        if source_id in alternate_refs:
            continue
        name = sanitize_catalog_name(str(item.get("name") or ""))

        if not source_id or not name:
            print(f"[PRODUCT][REJECTED] Brak wymaganego 'id' lub 'name' (pozycja {idx}).")
            stats.rejected += 1
            continue

        pair = pairs.get(source_id)
        try:
            price_gross = Decimal(str(item["price_gross"]).strip())
            vat_rate = _parse_decimal(item.get("vat_rate"), config.default_vat_rate)
            weight_kg = _parse_decimal(item.get("weight_kg"), config.default_weight_kg)
            price_net = gross_to_net(price_gross, vat_rate)
            if pair:
                primary_length, alternate_ref, alternate_length = pair
                alternate = products_by_ref[alternate_ref]
                alternate_vat = _parse_decimal(alternate.get("vat_rate"), config.default_vat_rate)
                if alternate_vat != vat_rate:
                    raise ValueError(f"Warianty {source_id} i {alternate_ref} mają różne stawki VAT.")
                alternate_price = gross_to_net(Decimal(str(alternate["price_gross"])), vat_rate)
                alternate_weight = _parse_decimal(alternate.get("weight_kg"), config.default_weight_kg)
                name = name.removesuffix(f" {primary_length}").rstrip()
        except (KeyError, InvalidOperation, ValueError) as exc:
            print(f"[PRODUCT][REJECTED] id={source_id} ({name}): błędna cena/VAT/waga ({exc})")
            stats.rejected += 1
            continue

        mapped_cats = [
            category_id_map[cid]
            for cid in (item.get("category_ids") or [])
            if cid in category_id_map
        ]
        if not mapped_cats:
            mapped_cats = [config.root_category_id]

        tax_group_id = _resolve_tax_group_id(vat_rate, tax_map)
        description_html = plain_text_to_html(str(item.get("description") or ""))
        if pair:
            alternate_description = plain_text_to_html(str(alternate.get("description") or ""))
            description_html = (
                f"<h3>{primary_length}</h3>{description_html}"
                f"<h3>{alternate_length}</h3>{alternate_description}"
            )

        try:
            existing = _find_existing_product(client, source_id)
            incomplete_parent_ref = incomplete_parents.get(source_id)
            if incomplete_parent_ref is not None:
                parent = existing if source_id == incomplete_parent_ref else _find_existing_product(client, incomplete_parent_ref)
                if parent is not None and parent.findtext("product_type") == "combinations":
                    print(f"[VARIANT] Pominięto {source_id}: zgrupowana karta wymaga obu długości w JSON-ie.")
                    continue
            existing_id = int(existing.findtext("id", "")) if existing is not None else None
            has_combinations = existing is not None and existing.findtext("product_type") == "combinations"
            # Keep the existing retail prices until the new base price and impacts can commit together.
            keep_variant_prices = pair is not None and has_combinations
            xml_payload = _build_product_xml(
                product_id=existing_id,
                reference=source_id,
                name=name,
                description_html=description_html,
                price_net=Decimal(existing.findtext("price", "")) if keep_variant_prices else price_net,
                weight_kg=Decimal(existing.findtext("weight", "")) if keep_variant_prices else weight_kg,
                tax_group_id=int(existing.findtext("id_tax_rules_group", "")) if keep_variant_prices else tax_group_id,
                category_ids=mapped_cats,
                language_id=config.language_id,
                active=not pair or (existing is not None and existing.findtext("active") == "1"),
            )
            if existing_id is not None:
                original_date = existing.findtext("date_add")
                if original_date:
                    ET.SubElement(xml_payload.find("product"), "date_add").text = original_date
                client.put_xml(f"products/{existing_id}", xml_payload)
                product_id = existing_id
                stats.updated += 1
            else:
                created_xml = client.post_xml("products", xml_payload)
                product_id = _extract_product_id(created_xml)
                stats.created += 1

            quantity = _compute_stock_quantity(source_id)
            if not pair and not has_combinations:
                _update_stock(client, product_id, quantity)
            if item.get("images"):
                image_jobs.setdefault(product_id, (item["images"], existing_id is not None))

            if pair:
                variant_products.append({
                    "id": product_id,
                    "price_net": f"{price_net:.6f}",
                    "weight_kg": f"{weight_kg:.3f}",
                    "tax_group_id": tax_group_id,
                    "variants": [
                        {
                            "reference": source_id,
                            "length": primary_length,
                            "price_impact": "0",
                            "weight_impact": "0",
                            "initial_stock": quantity,
                        },
                        {
                            "reference": alternate_ref,
                            "length": alternate_length,
                            "price_impact": f"{alternate_price - price_net:.6f}",
                            "weight_impact": f"{alternate_weight - weight_kg:.3f}",
                            "initial_stock": _compute_stock_quantity(alternate_ref),
                        },
                    ],
                })
            elif not has_combinations and quantity > 0 and price_gross > 0:
                promotion_candidates.append(product_id)

            if idx % 50 == 0 or idx == len(raw_products):
                print(f"[PRODUCT] Przetworzono {idx}/{len(raw_products)}...")

        except (PrestaShopAPIError, InvalidOperation, ValueError) as exc:
            print(f"[PRODUCT][REJECTED] id={source_id} ({name}): {exc}")
            stats.rejected += 1

    if len(variant_products) != len(pairs):
        raise ValueError("Import danych wybranych wariantów się nie powiódł. Sprawdź komunikaty [PRODUCT][REJECTED].")
    _upload_images(config, image_jobs, min(image_workers, len(image_jobs) or 1))
    return stats, promotion_candidates, variant_products

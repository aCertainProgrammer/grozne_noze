import json
import random
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from client import PrestaShopAPIError, PrestaShopClient
from config import ImporterConfig
from utils import ImportStats, add_lang_field, gross_to_net, plain_text_to_html, sanitize_catalog_name, slugify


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


def _find_existing_product_id(client: PrestaShopClient, reference: str) -> int | None:
    response_xml = client.get_xml(
        "products",
        params={"filter[reference]": f"[{reference}]", "display": "[id]"},
    )
    prod_el = response_xml.find("./products/product/id")
    if prod_el is not None and prod_el.text:
        return int(prod_el.text)
    return None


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
    ET.SubElement(prod, "active").text = "1"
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
        params={"filter[id_product]": f"[{product_id}]", "display": "full"},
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
) -> None:
    if not images:
        return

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
            print(f"[IMAGE][WARN] Brak pliku zdjęcia: {img_path}")
            continue
        client.post_image(product_id, img_path)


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
) -> ImportStats:
    raw_products = load_products(config.products_file)
    tax_map = _load_tax_rule_groups(client)
    stats = ImportStats()

    for idx, item in enumerate(raw_products, start=1):
        source_id = str(item.get("id") or "").strip()
        name = sanitize_catalog_name(str(item.get("name") or ""))

        if not source_id or not name:
            print(f"[PRODUCT][REJECTED] Brak wymaganego 'id' lub 'name' (pozycja {idx}).")
            stats.rejected += 1
            continue

        try:
            price_gross = Decimal(str(item["price_gross"]).strip())
            vat_rate = _parse_decimal(item.get("vat_rate"), config.default_vat_rate)
            weight_kg = _parse_decimal(item.get("weight_kg"), config.default_weight_kg)
        except (KeyError, InvalidOperation) as exc:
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

        price_net = gross_to_net(price_gross, vat_rate)
        tax_group_id = _resolve_tax_group_id(vat_rate, tax_map)
        description_html = plain_text_to_html(str(item.get("description") or ""))

        try:
            existing_id = _find_existing_product_id(client, source_id)
            if existing_id is not None:
                xml_payload = _build_product_xml(
                    product_id=existing_id,
                    reference=source_id,
                    name=name,
                    description_html=description_html,
                    price_net=price_net,
                    weight_kg=weight_kg,
                    tax_group_id=tax_group_id,
                    category_ids=mapped_cats,
                    language_id=config.language_id,
                )
                client.put_xml(f"products/{existing_id}", xml_payload)
                product_id = existing_id
                stats.updated += 1
            else:
                xml_payload = _build_product_xml(
                    reference=source_id,
                    name=name,
                    description_html=description_html,
                    price_net=price_net,
                    weight_kg=weight_kg,
                    tax_group_id=tax_group_id,
                    category_ids=mapped_cats,
                    language_id=config.language_id,
                )
                created_xml = client.post_xml("products", xml_payload)
                product_id = _extract_product_id(created_xml)
                stats.created += 1

            _update_stock(client, product_id, _compute_stock_quantity(source_id))
            _sync_product_images(client, product_id, item.get("images") or [], config.assets_dir)

            if idx % 50 == 0 or idx == len(raw_products):
                print(f"[PRODUCT] Przetworzono {idx}/{len(raw_products)}...")

        except (PrestaShopAPIError, ValueError) as exc:
            print(f"[PRODUCT][REJECTED] id={source_id} ({name}): {exc}")
            stats.rejected += 1

    return stats
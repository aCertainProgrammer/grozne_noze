import json
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from client import PrestaShopAPIError, PrestaShopClient
from config import ImporterConfig
from utils import ImportStats, add_lang_field, sanitize_catalog_name, slugify


def _build_category_xml(
    *,
    name: str,
    link_rewrite: str,
    parent_id: int,
    language_id: int,
    category_id: int | None = None,
) -> ET.Element:
    root = ET.Element("prestashop")
    cat = ET.SubElement(root, "category")

    if category_id is not None:
        ET.SubElement(cat, "id").text = str(category_id)

    ET.SubElement(cat, "id_parent").text = str(parent_id)
    ET.SubElement(cat, "active").text = "1"
    add_lang_field(cat, "name", name, language_id)
    add_lang_field(cat, "link_rewrite", link_rewrite, language_id)

    return root


def _find_existing_category_id(
    client: PrestaShopClient, name: str, parent_id: int
) -> int | None:
    response_xml = client.get_xml(
        "categories",
        params={
            "filter[name]": f"[{name}]",
            "filter[id_parent]": f"[{parent_id}]",
            "display": "[id]",
        },
    )
    category_el = response_xml.find("./categories/category/id")
    if category_el is not None and category_el.text:
        return int(category_el.text)
    return None


def _extract_category_id(response_xml: ET.Element) -> int:
    id_el = response_xml.find("./category/id")
    if id_el is None or not id_el.text:
        raise ValueError("Odpowiedź API nie zawiera pola category/id.")
    return int(id_el.text)


def load_categories(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError(f"Plik {path} musi zawierać tablicę JSON.")
    return data


def import_categories(
    client: PrestaShopClient, config: ImporterConfig
) -> tuple[dict[str, int], ImportStats]:
    raw_categories = load_categories(config.categories_file)
    stats = ImportStats()
    id_map: dict[str, int] = {}

    pending = list(raw_categories)

    while pending:
        next_pending: list[dict[str, Any]] = []
        progress = False

        for item in pending:
            source_id = str(item.get("id") or "").strip()
            name = sanitize_catalog_name(str(item.get("name") or ""))
            raw_parent = item.get("parent_id")
            parent_key = str(raw_parent).strip() if raw_parent is not None else None

            if not source_id or not name:
                print(f"[CATEGORY][REJECTED] Brak wymaganego 'id' lub 'name': {item}")
                stats.rejected += 1
                progress = True
                continue

            if not parent_key:
                presta_parent_id = config.root_category_id
            elif parent_key in id_map:
                presta_parent_id = id_map[parent_key]
            else:
                next_pending.append(item)
                continue

            progress = True
            link_rewrite = slugify(name, fallback="kategoria")

            try:
                existing_id = _find_existing_category_id(client, name, presta_parent_id)
                if existing_id is not None:
                    xml_payload = _build_category_xml(
                        category_id=existing_id,
                        name=name,
                        link_rewrite=link_rewrite,
                        parent_id=presta_parent_id,
                        language_id=config.language_id,
                    )
                    client.put_xml(f"categories/{existing_id}", xml_payload)
                    id_map[source_id] = existing_id
                    stats.updated += 1
                else:
                    xml_payload = _build_category_xml(
                        name=name,
                        link_rewrite=link_rewrite,
                        parent_id=presta_parent_id,
                        language_id=config.language_id,
                    )
                    created_xml = client.post_xml("categories", xml_payload)
                    created_id = _extract_category_id(created_xml)
                    id_map[source_id] = created_id
                    stats.created += 1
            except (PrestaShopAPIError, ValueError) as exc:
                print(f"[CATEGORY][REJECTED] id={source_id} ({name}): {exc}")
                stats.rejected += 1

        if not progress:
            for orphan in next_pending:
                print(
                    f"[CATEGORY][REJECTED] Nieznany parent_id={orphan.get('parent_id')} "
                    f"dla kategorii id={orphan.get('id')} ({orphan.get('name')})"
                )
                stats.rejected += 1
            break

        pending = next_pending

    return id_map, stats
"""Czyste funkcje: HTML -> dane. Nie wykonują zapytań ani zapisów."""

import json
import re
from decimal import Decimal
from urllib.parse import urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup

from .models import Category

BASE = "https://japonskienoze.pl"
# Cztery istniejące grupy i po dwie rzeczywiste podkategorie.
SCOPE = {
    "/category/specjalistyczne-noze-japonskie": [
        "/category/noze-specjalistyczne-gyuto",
        "/category/noze-specjalne-noze-bunka",
    ],
    "/category/noze-wg-zastosowan": [
        "/category/noze-do-sushi",
        "/category/noze-do-pieczywa-i-ciast",
    ],
    "/pl/menu/stale-nierdzewne-1433.html": ["/category/stal-vg-10", "/category/stal-aus-8"],
    "/pl/menu/stale-rdzewne-weglowe-1425.html": [
        "/category/stal-aogami-super",
        "/category/stal-shirogami-2",
    ],
}


def clean(text):
    return " ".join(text.split())


def canonical(url):
    parsed_url = urlsplit(urljoin(BASE, url))
    if parsed_url.hostname not in {"japonskienoze.pl", "www.japonskienoze.pl"}:
        raise ValueError(f"Obca domena w linku: {url}")
    if parsed_url.scheme != "https":
        raise ValueError(f"Oczekiwano HTTPS: {url}")
    return urlunsplit(("https", "japonskienoze.pl", parsed_url.path, parsed_url.query, ""))


def category_id(url):
    return urlsplit(canonical(url)).path.rstrip("/")


def parse_categories(html):
    soup = BeautifulSoup(html, "html.parser")
    nav = soup.select_one("#menu_categories")
    if nav is None:
        raise ValueError("Brak menu kategorii: zmiana HTML lub strona błędu")
    names = {}
    for link_element in nav.select("a.nav-link[href]"):
        href = link_element["href"]
        if href and not href.startswith("#"):
            try:
                names[category_id(href)] = clean(link_element.get_text(" "))
            except ValueError:
                continue
    categories = []
    for parent, children in SCOPE.items():
        for path in [parent, *children]:
            if not names.get(path):
                raise ValueError(f"Nie znaleziono wybranej kategorii: {path}")
            categories.append(
                Category(
                    id=path,
                    name=names[path],
                    parent_id=None if path == parent else parent,
                    source_url=BASE + path,
                )
            )
    return categories


def parse_listing(html, url):
    soup = BeautifulSoup(html, "html.parser")
    links = list(
        dict.fromkeys(
            canonical(link_element["href"])
            for link_element in soup.select(
                "#search .product[data-product_id] a.product__name[href]"
            )
        )
    )
    if not links:
        raise ValueError(f"Brak produktów na liście {url}: sprawdź HTML")
    nxt = soup.select_one(".pagination__element.--next a[href]")
    return links, canonical(urljoin(url, nxt["href"])) if nxt else None


def json_objects(soup):
    def walk(obj):
        if isinstance(obj, list):
            for v in obj:
                yield from walk(v)
        elif isinstance(obj, dict):
            yield obj
            if "@graph" in obj:
                yield from walk(obj["@graph"])

    for tag in soup.select('script[type="application/ld+json"]'):
        try:
            yield from walk(json.loads(tag.get_text()))
        except json.JSONDecodeError:
            continue


def parse_product(html, url):
    soup = BeautifulSoup(html, "html.parser")
    form = soup.select_one("#projector_form[data-product_id]")
    name = soup.select_one("#projector_productname h1")
    desc = soup.select_one("#projector_longdescription")
    price = soup.select_one("#projector_price_value[data-price]")
    if any(x is None for x in [form, name, desc, price]):
        raise ValueError(f"Niekompletna karta produktu: {url}")
    if form.get("data-price-type") != "gross":
        raise ValueError("Karta nie deklaruje ceny brutto")
    attributes = {}
    for row in soup.select("#projector_dictionary .dictionary__param"):
        # Dane kontaktowe podmiotu odpowiedzialnego pomijamy
        if row.has_attr("data-responsible-entity"):
            continue
        key = row.select_one(".dictionary__name_txt")
        values = [clean(v.get_text(" ")) for v in row.select(".dictionary__value_txt")]
        if key and values:
            key = clean(key.get_text(" "))
            attributes[key] = list(dict.fromkeys(attributes.get(key, []) + values))
    for br in desc.find_all("br"):
        br.replace_with("\n")
    for strong in desc.find_all("strong"):
        label = clean(strong.get_text(" ")).lstrip("- ")
        if not label.endswith(":"):
            continue
        parts = []
        for sibling in strong.next_siblings:
            if getattr(sibling, "name", None) == "strong" or str(sibling) == "\n":
                break
            parts.append(sibling.get_text(" ") if hasattr(sibling, "get_text") else str(sibling))
        value = clean(" ".join(parts))
        if value:
            attributes[label[:-1]] = list(dict.fromkeys(attributes.get(label[:-1], []) + [value]))
    for block in desc.select("p, h1, h2, h3, h4, li"):
        block.append("\n")
    description = "\n".join(clean(line) for line in desc.get_text().splitlines() if clean(line))
    weight = re.search(
        r"\bWaga\s*:\s*(?:ok\.?\s*)?(\d+(?:[,.]\d+)?)\s*(kg|g)\b",
        desc.get_text(" ", strip=True) + " Waga: " + " ".join(attributes.get("Waga", [])),
        re.I,
    )
    weight_kg = None
    if weight:
        weight_kg = Decimal(weight[1].replace(",", "."))
        if weight[2].lower() == "g":
            weight_kg /= 1000
    # VAT brak stawki -> null.
    product_script = next(
        (s.get_text() for s in soup.find_all("script") if "window.product_data" in s.get_text()), ""
    )
    vat = re.search(r"\bvat\s*:\s*[\"\'](\d+(?:\.\d+)?)[\"\']", product_script)
    images = list(
        dict.fromkeys(
            canonical(img["data-img_high_res"])
            for img in soup.select("#projector_photos img[data-img_high_res]")
        )
    )
    available = None
    for obj in json_objects(soup):
        if obj.get("@type") != "Product":
            continue
        offers = obj.get("offers", [])
        offers = offers if isinstance(offers, list) else [offers]
        if offers and offers[0].get("priceCurrency") != "PLN":
            raise ValueError("Nieoczekiwana waluta")
        if offers:
            availability = offers[0].get("availability", "").rsplit("/", 1)[-1]
            if availability in {"InStock", "LimitedAvailability"}:
                available = True
            elif availability in {"OutOfStock", "SoldOut", "Discontinued"}:
                available = False
    if not images or not clean(description):
        raise ValueError("Brak opisu lub dużych zdjęć")
    return dict(
        id=str(int(form["data-product_id"])),
        source_url=canonical(url),
        name=clean(name.get_text(" ")),
        description=description,
        price_gross=Decimal(price["data-price"]),
        vat_rate=Decimal(vat[1]) if vat else None,
        weight_kg=weight_kg,
        attributes=attributes,
        image_urls=images,
        source_available=available,
    )

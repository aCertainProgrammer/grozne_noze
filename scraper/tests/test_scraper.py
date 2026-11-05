import io
from decimal import Decimal
from pathlib import Path
from unittest.mock import Mock

import pytest
from PIL import Image
from pydantic import ValidationError
from scraper.http import Client, Robots
from scraper.images import download_image, encode_image
from scraper.models import Product
from scraper.parsers import BASE, canonical, parse_categories, parse_listing, parse_product

FIXTURES = Path(__file__).parent / "fixtures"
PRODUCT_URL = BASE + "/tojiro-dp3-noz-do-obierania-9cm.html"


@pytest.fixture
def html():
    return (FIXTURES / "product.html").read_text(encoding="utf-8")


def test_real_product(html):
    p = parse_product(html, PRODUCT_URL)
    assert p["id"] == "91"
    assert p["price_gross"] == Decimal("359.00")
    assert p["vat_rate"] == Decimal("23")
    assert p["weight_kg"] == Decimal("0.050")
    assert p["attributes"]["Twardość"] == ["60 HRC +/- 1"]
    assert p["attributes"]["Rodzaj stali"] == ["VG (1,2,5,10,XEOS)", "VG (1,2,5,10)"]
    assert len(p["image_urls"]) == 2
    assert all("pol_pl_" in u for u in p["image_urls"])
    assert "Nóż kuchenny do obierania" in p["description"]
    assert p["source_available"] is True


def test_optional_data_not_invented(html):
    html = html.replace('vat: "23"', 'unknown: "23"').replace("Waga:", "Masa niepodana:")
    p = parse_product(html, PRODUCT_URL)
    assert p["vat_rate"] is None
    assert p["weight_kg"] is None


def test_error_page_rejected():
    with pytest.raises(ValueError):
        parse_product("<h1>503 Service unavailable</h1>", PRODUCT_URL)


def test_schema_rejects_empty_description(html):
    p = parse_product(html, PRODUCT_URL)
    p.update(description=" ", category_ids=["/category/test"], images=[], scraped_at="2026-11-04")
    with pytest.raises(ValidationError):
        Product(**p)


def test_real_categories_and_pagination():
    html = (FIXTURES / "category.html").read_text(encoding="utf-8")
    cats = parse_categories(html)
    assert len(cats) == 12
    roots = [c for c in cats if c.parent_id is None]
    assert len(roots) == 4
    assert all(sum(c.parent_id == root.id for c in cats) == 2 for root in roots)
    links, next_url = parse_listing(html, BASE + "/category/noze-kuchenne")
    assert len(links) == 36
    assert links[0] == PRODUCT_URL
    assert next_url == BASE + "/category/noze-kuchenne?counter=1"
    assert (
        parse_listing(
            html.replace('class="pagination__element --next --button"', 'class="last-page"'), BASE
        )[1]
        is None
    )


def test_real_robots_merges_both_wildcard_groups():
    text = (FIXTURES / "robots.txt").read_text(encoding="utf-8")
    robots = Robots(text)
    assert robots.allowed(PRODUCT_URL)
    assert not robots.allowed(BASE + "/basketedit.php")
    assert not robots.allowed(PRODUCT_URL + "?rec=123")
    assert not robots.allowed(PRODUCT_URL + "?x=1&rec=123")
    assert robots.delay >= 1
    assert not Robots(text, agent="GPTBot").allowed(PRODUCT_URL)


def test_robots_longest_allow():
    robots = Robots("User-agent: *\nDisallow: /private\nAllow: /private/public\n")
    assert not robots.allowed(BASE + "/private/file")
    assert robots.allowed(BASE + "/private/public")


def test_external_url_rejected():
    with pytest.raises(ValueError):
        canonical("https://example.com/file")


def image_bytes(size):
    out = io.BytesIO()
    Image.new("RGB", size, "white").save(out, format="PNG")
    return out.getvalue()


def test_resize_and_reject_thumbnail():
    body, size = encode_image(image_bytes((2400, 1800)))
    assert size == (1600, 1200)
    assert len(body) <= 300_000
    with pytest.raises(ValueError, match="Za mały"):
        encode_image(image_bytes((600, 400)))


def test_image_resume_without_network(tmp_path):
    client = Mock()
    client.get.return_value = image_bytes((1000, 900))
    first = download_image(client, BASE + "/photo.jpg", "91", tmp_path)
    second = download_image(client, BASE + "/photo.jpg", "91", tmp_path)
    assert first == second
    assert client.get.call_count == 1


def test_html_cache_and_robots(tmp_path):
    client = Client.__new__(Client)
    client.cache = tmp_path
    client.robots = Robots("User-agent: *\nDisallow: /private\n")
    client._request = Mock(return_value=b"<html>fixture</html>")
    assert client.get(PRODUCT_URL) == client.get(PRODUCT_URL)
    assert client._request.call_count == 1
    with pytest.raises(PermissionError):
        client.get(BASE + "/private")


def test_command_exports_and_resumes_without_product_download(tmp_path, monkeypatch):
    import json
    import sys

    import scraper.__main__ as command

    category_html = (FIXTURES / "category.html").read_bytes()
    product_html = (FIXTURES / "product.html").read_bytes()
    calls = []

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def get(self, url, cache=True):
            calls.append(url)
            if url == PRODUCT_URL:
                return product_html
            return category_html.replace(
                b"/category/noze-kuchenne?counter=",
                (url.removeprefix(BASE) + "?counter=").encode(),
            )

    assets = tmp_path / "assets"
    output = tmp_path / "results"
    cache = tmp_path / "cache"
    image_client = Mock()
    image_client.get.return_value = image_bytes((1000, 900))

    def fake_download(client, url, product_id, root):
        return download_image(image_client, url, product_id, root)

    monkeypatch.setattr(command, "Client", FakeClient)
    monkeypatch.setattr(command, "download_image", fake_download)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "scraper",
            "--limit",
            "1",
            "--output",
            str(output),
            "--assets",
            str(assets),
            "--cache",
            str(cache),
        ],
    )
    assert command.main() == 0
    rows = json.loads((output / "products.json").read_text())
    assert len(rows) == 1
    assert len(rows[0]["images"]) == 2
    assert len(rows[0]["category_ids"]) == 12
    before = calls.count(PRODUCT_URL)
    assert command.main() == 0
    assert calls.count(PRODUCT_URL) == before == 1
    assert len(json.loads((output / "products.json").read_text())) == 1

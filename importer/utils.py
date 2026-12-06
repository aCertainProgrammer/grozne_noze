import html
import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from xml.etree import ElementTree as ET


@dataclass
class ImportStats:
    created: int = 0
    updated: int = 0
    rejected: int = 0


def slugify(text: str, fallback: str = "element") -> str:
    """Tworzy bezpieczny link_rewrite zgodny z wymaganiami PrestaShop."""
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    return slug[:128] or fallback


def add_lang_field(parent: ET.Element, tag: str, text: str, language_id: int) -> None:
    """Dodaje pole wielojęzyczne XML w formacie wymaganym przez PrestaShop API."""
    field_el = ET.SubElement(parent, tag)
    lang_el = ET.SubElement(field_el, "language", {"id": str(language_id)})
    lang_el.text = text


def plain_text_to_html(text: str) -> str:
    """Escapuje zwykły tekst i zamienia podziały linii na akapity HTML."""
    cleaned = text.strip()
    if not cleaned:
        return ""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", cleaned) if p.strip()]
    html_parts = [
        f"<p>{html.escape(p).replace(chr(10), '<br>')}</p>"
        for p in paragraphs
    ]
    return "".join(html_parts)


def gross_to_net(price_gross: Decimal, vat_rate: Decimal) -> Decimal:
    """Przelicza cenę brutto na netto z dokładnością 6 miejsc po przecinku."""
    divisor = Decimal("1") + (vat_rate / Decimal("100"))
    return (price_gross / divisor).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)

def sanitize_catalog_name(text: str, max_length: int = 128) -> str:
    """Usuwa znaki niedozwolone przez PrestaShop (< > ; = # { }) i przycina nazwę."""
    cleaned = re.sub(r"[<>;=#{}]+", " ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:max_length]
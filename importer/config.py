import os
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class ImporterConfig:
    base_url: str
    api_key: str
    verify_ssl: bool
    categories_file: Path
    products_file: Path
    assets_dir: Path
    default_vat_rate: Decimal
    default_weight_kg: Decimal
    language_id: int
    root_category_id: int
    timeout_seconds: int


def load_config() -> ImporterConfig:
    api_key = os.getenv("PRESTASHOP_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "Brak zmiennej środowiskowej PRESTASHOP_API_KEY. "
            "Ustaw ją w pliku .env lub przekaż w środowisku."
        )

    base_url = os.getenv("PRESTASHOP_URL", "https://localhost").rstrip("/")
    verify_ssl = os.getenv("PRESTASHOP_VERIFY_SSL", "false").lower() == "true"

    legacy = PROJECT_ROOT / "scraper-images"
    default_assets = PROJECT_ROOT / "scraper-results"
    if not (default_assets / "images").exists() and (legacy / "images").is_dir():
        default_assets = legacy

    return ImporterConfig(
        base_url=base_url,
        api_key=api_key,
        verify_ssl=verify_ssl,
        categories_file=Path(
            os.getenv(
                "IMPORTER_CATEGORIES_FILE",
                PROJECT_ROOT / "scraper-results" / "categories.json",
            )
        ),
        products_file=Path(
            os.getenv(
                "IMPORTER_PRODUCTS_FILE",
                PROJECT_ROOT / "scraper-results" / "products.json",
            )
        ),
        assets_dir=Path(os.getenv("IMPORTER_ASSETS_DIR", default_assets)),
        default_vat_rate=Decimal(os.getenv("IMPORTER_DEFAULT_VAT", "23")),
        default_weight_kg=Decimal(os.getenv("IMPORTER_DEFAULT_WEIGHT_KG", "0.25")),
        language_id=int(os.getenv("IMPORTER_LANGUAGE_ID", "1")),
        root_category_id=int(os.getenv("IMPORTER_ROOT_CATEGORY_ID", "2")),
        timeout_seconds=int(os.getenv("IMPORTER_TIMEOUT_SECONDS", "30")),
    )
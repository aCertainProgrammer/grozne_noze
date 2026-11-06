"""Wspólny kontrakt scrapera i przyszłego importera PrestaShop."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Category(Record):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    parent_id: str | None
    source_url: HttpUrl


class Image(Record):
    source_url: HttpUrl
    local_path: str = Field(min_length=1)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    size_bytes: int = Field(gt=0, le=300_000)

    @model_validator(mode="after")
    def check_resolution(self):
        if not 800 <= max(self.width, self.height) <= 1600:
            raise ValueError("Dłuższy bok zdjęcia musi mieć 800–1600 px")
        return self


class Product(Record):
    id: str = Field(min_length=1)
    source_url: HttpUrl
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    price_gross: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    currency: Literal["PLN"] = "PLN"
    vat_rate: Decimal | None = Field(default=None, ge=0, le=100)
    weight_kg: Decimal | None = Field(default=None, gt=0)
    attributes: dict[str, list[str]] = Field(default_factory=dict)
    category_ids: list[str] = Field(min_length=1)
    image_urls: list[HttpUrl] = Field(min_length=1)
    images: list[Image] = Field(min_length=1)
    source_available: bool | None = None
    scraped_at: str

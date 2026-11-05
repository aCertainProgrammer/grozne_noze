"""Pobieranie oryginałów i przygotowanie zdjęć do importu."""

import hashlib
import io
from pathlib import Path

from PIL import Image, ImageOps

from .http import atomic_bytes
from .models import Image as ImageRecord


def encode_image(body):
    with Image.open(io.BytesIO(body)) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    if max(image.size) < 800:
        raise ValueError(f"Za mały oryginał: {image.size}; nie powiększamy miniatur")
    image.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
    for bound in [1600, 1400, 1200, 1000, 800]:
        candidate = image.copy()
        candidate.thumbnail((bound, bound), Image.Resampling.LANCZOS)
        for quality in [90, 85, 80, 75, 65, 55]:
            out = io.BytesIO()
            candidate.save(out, format="JPEG", quality=quality, optimize=True)
            if len(out.getvalue()) <= 300_000:
                return out.getvalue(), candidate.size
    raise ValueError("Nie udało się skompresować zdjęcia do 300 KB")


def download_image(client, url, product_id, assets):
    filename = hashlib.sha256(url.encode()).hexdigest()[:20] + ".jpg"
    relative = Path("images") / product_id / filename
    path = Path(assets) / relative
    if not path.exists():
        body, _ = encode_image(client.get(url, cache=False))
        atomic_bytes(path, body)
    with Image.open(path) as image:
        width, height = image.size
    if not 800 <= max(width, height) <= 1600:
        raise ValueError(f"Nieprawidłowa rozdzielczość: {path}")
    return ImageRecord(
        source_url=url,
        local_path=relative.as_posix(),
        width=width,
        height=height,
        size_bytes=path.stat().st_size,
    )

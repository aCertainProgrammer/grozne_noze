"""Przygotowanie zdjęć katalogu przed zapisem do PrestaShop."""

import hashlib
import io
import sys
import tempfile
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import requests
from PIL import Image

RELEASE_URL = (
    "https://github.com/aCertainProgrammer/grozne_noze/"
    "releases/download/Dane-v1/scraper-images.zip"
)
RELEASE_SHA256 = "4f42d8fb76e29757a66bdfe5d8901442ed92d5621e2a55e0e09298a093477834"
MAX_ARCHIVE_BYTES = 1_000_000_000


def _valid_image(data: bytes) -> bool:
    if not 0 < len(data) <= 300_000:
        return False
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format not in {"JPEG", "WEBP"} or not 800 <= max(image.size) <= 1600:
                return False
            image.load()
            return True
    except (OSError, ValueError, Image.DecompressionBombError):
        return False


def _save(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        temp = Path(folder) / "image"
        temp.write_bytes(data)
        temp.replace(path)


def _download_archive(out) -> None:
    digest = hashlib.sha256()
    with requests.get(RELEASE_URL, stream=True, timeout=(15, 120)) as response:
        response.raise_for_status()
        for chunk in response.iter_content(1024 * 1024):
            if out.tell() + len(chunk) > MAX_ARCHIVE_BYTES:
                raise ValueError("Archiwum przekracza 1 GB")
            digest.update(chunk)
            out.write(chunk)
    if digest.hexdigest() != RELEASE_SHA256:
        raise ValueError("Suma SHA-256 nie zgadza się z wydaniem Dane-v1")


def _from_release(root: Path, missing: dict[str, str]) -> None:
    print(f"Pobieram zdjęcia z GitHub Releases (brakuje {len(missing)}).", flush=True)
    # Plik tymczasowy znika również po przerwanym pobieraniu lub błędzie ZIP.
    with tempfile.TemporaryFile() as archive:
        _download_archive(archive)
        with ZipFile(archive) as images:
            for name in list(missing):
                try:
                    info = images.getinfo(name)
                except KeyError:
                    continue
                if info.file_size > 300_000:
                    continue
                data = images.read(info)
                if _valid_image(data):
                    _save(root / name, data)
                    del missing[name]


def _from_sources(root: Path, missing: dict[str, str]) -> None:
    # Bezpośrednie uruchomienie importer/main.py dodaje do sys.path tylko importer/.
    project = str(Path(__file__).resolve().parents[1])
    if project not in sys.path:
        sys.path.insert(0, project)
    from scraper.http import Client
    from scraper.images import encode_image

    print(f"Pobieram {len(missing)} brakujących zdjęć z adresów w JSON.", flush=True)
    with tempfile.TemporaryDirectory() as cache:
        client = Client(cache)
        try:
            for index, (name, url) in enumerate(missing.items(), 1):
                if not url:
                    raise ValueError(f"Brak source_url dla {name}")
                data, _ = encode_image(client.get(url, cache=False))
                _save(root / name, data)
                if index % 50 == 0:
                    print(f"Pobrano {index}/{len(missing)} zdjęć.", flush=True)
        finally:
            client.session.close()


def prepare_images(products: list[dict], assets_dir: Path) -> None:
    root = assets_dir.resolve()
    missing = {}
    for product in products:
        for image in product.get("images") or []:
            name = str(image.get("local_path") or "").strip()
            path = root / name
            if (
                not name.startswith("images/")
                or "\\" in name
                or ".." in Path(name).parts
                or not path.resolve().is_relative_to(root)
            ):
                raise ValueError(f"Nieprawidłowa ścieżka zdjęcia: {name!r}")
            if path.is_file() and path.stat().st_size <= 300_000 and _valid_image(path.read_bytes()):
                continue
            missing[name] = image.get("source_url") or ""

    if missing:
        try:
            _from_release(root, missing)
        except (requests.RequestException, BadZipFile, ValueError) as exc:
            print(f"Nie udało się użyć archiwum: {exc}")
        if missing:
            _from_sources(root, missing)
    print("Zdjęcia katalogu są gotowe.")

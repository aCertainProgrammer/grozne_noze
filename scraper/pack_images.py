"""Pakuje tylko fotografie używane w eksporcie; nie dodaje cache ani logów."""

import argparse
import json
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("scraper-results/products.json"))
    parser.add_argument("--assets", type=Path, default=Path("scraper-assets"))
    parser.add_argument("--output", type=Path, default=Path("scraper-images.zip"))
    args = parser.parse_args()
    rows = json.loads(args.results.read_text(encoding="utf-8"))
    paths = sorted({image["local_path"] for p in rows for image in p["images"]})
    if not paths:
        raise ValueError("Brak zdjęć w eksporcie")
    for relative in paths:
        path = args.assets / relative
        if not path.resolve().is_relative_to(args.assets.resolve()) or not path.is_file():
            raise ValueError(f"Brak lub nieprawidłowa ścieżka zdjęcia: {relative}")
    temp = args.output.with_suffix(".tmp")
    try:
        with ZipFile(temp, "w", compression=ZIP_STORED) as archive:
            for relative in paths:
                archive.write(args.assets / relative, relative)
        if temp.stat().st_size > 1_000_000_000:
            raise ValueError("Archiwum przekracza limit 1 GB")
        temp.replace(args.output)
    finally:
        temp.unlink(missing_ok=True)
    print(f"{args.output}: {len(paths)} zdjęć")


if __name__ == "__main__":
    main()

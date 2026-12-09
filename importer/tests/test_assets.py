import hashlib
import io
from unittest.mock import patch
from zipfile import ZipFile

import pytest
import requests
from PIL import Image

from importer import assets


def jpeg(color="red"):
    buf = io.BytesIO()
    Image.new("RGB", (800, 600), color).save(buf, "JPEG")
    return buf.getvalue()


def catalog(*names):
    return [{"images": [
        {"local_path": name, "source_url": "https://japonskienoze.pl/" + name}
        for name in names
    ]}]


def release(monkeypatch, files):
    buf = io.BytesIO()
    with ZipFile(buf, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    body = buf.getvalue()
    monkeypatch.setattr(assets, "RELEASE_SHA256", hashlib.sha256(body).hexdigest())
    response = requests.Response()
    response.status_code = 200
    response.raw = io.BytesIO(body)
    monkeypatch.setattr(assets.requests, "get", lambda *a, **kw: response)


def test_archive_repairs_only_missing_or_broken_images(tmp_path, monkeypatch):
    first, second, third = [f"images/1/{n}.jpg" for n in range(3)]
    (tmp_path / first).parent.mkdir(parents=True)
    (tmp_path / first).write_bytes(jpeg("blue"))
    (tmp_path / second).write_bytes(b"broken")
    release(monkeypatch, {first: jpeg(), second: jpeg(), third: jpeg(), "../escape": b"x"})
    products = catalog(first, second, third)
    with patch.object(assets, "_from_sources") as sources:
        assets.prepare_images(products, tmp_path)
        sources.assert_not_called()
    assert (tmp_path / first).read_bytes() == jpeg("blue")
    assert (tmp_path / second).read_bytes() == (tmp_path / third).read_bytes() == jpeg()
    assert not (tmp_path.parent / "escape").exists()
    with patch.object(assets.requests, "get") as get:
        assets.prepare_images(products, tmp_path)
        get.assert_not_called()


@pytest.mark.parametrize("reason", ["network", "checksum", "missing"])
def test_fetch_from_source(tmp_path, monkeypatch, reason):
    name = "images/1/test.jpg"
    release(monkeypatch, {} if reason == "missing" else {name: jpeg()})
    if reason == "network":
        def offline(*args, **kwargs):
            raise requests.Timeout("offline")
        monkeypatch.setattr(assets.requests, "get", offline)
    elif reason == "checksum":
        monkeypatch.setattr(assets, "RELEASE_SHA256", "bad")
    with patch("scraper.http.Client") as client:
        client.return_value.get.return_value = jpeg("blue")
        assets.prepare_images(catalog(name), tmp_path)
        client.return_value.get.assert_called_once_with(
            "https://japonskienoze.pl/" + name, cache=False
        )
    assert assets._valid_image((tmp_path / name).read_bytes())
    assert not list(tmp_path.rglob("*.zip"))


def test_missing_source_stops_import(tmp_path):
    with patch.object(assets.requests, "get", side_effect=requests.Timeout), \
         patch("scraper.http.Client", side_effect=RuntimeError("source offline")), \
         pytest.raises(RuntimeError, match="source offline"):
        assets.prepare_images(catalog("images/1/a.jpg"), tmp_path)
    assert not list(tmp_path.iterdir())


def test_unsafe_path(tmp_path):
    with pytest.raises(ValueError, match="ścieżka"):
        assets.prepare_images(catalog("images/../../escape"), tmp_path)

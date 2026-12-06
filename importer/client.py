from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

import requests
import urllib3

from config import ImporterConfig


class PrestaShopAPIError(RuntimeError):
    """Błąd zwrócony przez PrestaShop Webservice API."""

    def __init__(self, method: str, url: str, status_code: int, body: str) -> None:
        self.method = method
        self.url = url
        self.status_code = status_code
        self.body = body
        super().__init__(f"{method} {url} -> HTTP {status_code}: {body[:400]}")


class PrestaShopClient:
    def __init__(self, config: ImporterConfig) -> None:
        self.config = config
        self.api_base = f"{config.base_url}/api"
        self.session = requests.Session()
        self.session.auth = (config.api_key, "")
        self.session.verify = config.verify_ssl

        if not config.verify_ssl:
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    def _url(self, resource: str) -> str:
        return f"{self.api_base}/{resource.lstrip('/')}"

    def _request(
        self,
        method: str,
        resource: str,
        *,
        params: dict[str, Any] | None = None,
        data: bytes | None = None,
        files: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> requests.Response:
        url = self._url(resource)
        response = self.session.request(
            method=method,
            url=url,
            params=params,
            data=data,
            files=files,
            headers=headers,
            timeout=self.config.timeout_seconds,
        )
        if not response.ok:
            raise PrestaShopAPIError(method, response.url, response.status_code, response.text)
        return response

    def ping(self) -> ET.Element:
        """Sprawdza połączenie z API i zwraca drzewo dostępnych zasobów."""
        response = self._request("GET", "")
        return ET.fromstring(response.content)

    def get_xml(self, resource: str, params: dict[str, Any] | None = None) -> ET.Element:
        response = self._request("GET", resource, params=params)
        return ET.fromstring(response.content)

    def post_xml(self, resource: str, xml_root: ET.Element) -> ET.Element:
        payload = ET.tostring(xml_root, encoding="utf-8", xml_declaration=True)
        response = self._request(
            "POST",
            resource,
            data=payload,
            headers={"Content-Type": "application/xml; charset=utf-8"},
        )
        return ET.fromstring(response.content)

    def put_xml(self, resource: str, xml_root: ET.Element) -> ET.Element:
        payload = ET.tostring(xml_root, encoding="utf-8", xml_declaration=True)
        response = self._request(
            "PUT",
            resource,
            data=payload,
            headers={"Content-Type": "application/xml; charset=utf-8"},
        )
        return ET.fromstring(response.content)

    def delete(self, resource: str) -> None:
        self._request("DELETE", resource)

    def post_image(self, product_id: int, image_path: Path) -> ET.Element:
        with image_path.open("rb") as img_file:
            files = {"image": (image_path.name, img_file, "application/octet-stream")}
            response = self._request("POST", f"images/products/{product_id}", files=files)
        return ET.fromstring(response.content)
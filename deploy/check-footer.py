"""Sprawdza linki CMS w stopce strony głównej odczytanej ze stdin."""

import re
import sys
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit


PAGES = {
    "1": "Dostawa",
    "2": "Polityka prywatności",
    "3": "Regulamin",
    "4": "O sklepie",
    "5": "Formy płatności",
}


class Footer(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_footer = False
        self.href = None
        self.label = []
        self.found = set()

    def handle_starttag(self, tag, attrs):
        if tag == "footer":
            self.in_footer = True
        if self.in_footer and tag == "a":
            self.href = dict(attrs).get("href")
            self.label = []

    def handle_data(self, data):
        if self.href:
            self.label.append(data)

    def handle_endtag(self, tag):
        if tag == "footer":
            self.in_footer = False
        if tag != "a" or not self.href:
            return
        url = urlsplit(self.href)
        query = parse_qs(url.query)
        match = re.search(r"/(\d+)-[^/]+/?$", url.path)
        if query.get("controller") == ["cms"]:
            page_id = query.get("id_cms", [""])[0]
        elif match:
            page_id = match.group(1)
        else:
            page_id = ""
        label = " ".join("".join(self.label).split())
        if PAGES.get(page_id) == label:
            self.found.add(page_id)
        self.href = None


if __name__ == "__main__":
    footer = Footer()
    footer.feed(sys.stdin.buffer.read().decode("utf-8"))
    footer.close()
    missing = [title for page, title in PAGES.items() if page not in footer.found]
    if missing:
        sys.exit("Brak linków CMS w stopce: " + ", ".join(missing))

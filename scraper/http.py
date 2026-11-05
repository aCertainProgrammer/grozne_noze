"""Jeden klient odpowiada za robots, limit tempa, retry i cache."""

import hashlib
import logging
import re
import time
from pathlib import Path
from urllib.parse import urlsplit

import requests

from .parsers import BASE, canonical

LOG = logging.getLogger(__name__)
AGENT = "GrozneNozeStudentScraper/1.0 (educational university project)"


class Robots:
    def __init__(self, text, agent=AGENT):
        groups, agents, rules = [], [], []
        for line in [*text.splitlines(), "User-agent: __end__"]:
            line = line.split("#", 1)[0].strip()
            key, sep, value = line.partition(":")
            if not sep:
                continue
            key, value = key.lower().strip(), value.strip()
            if key == "user-agent":
                if rules:
                    groups.append((agents, rules))
                    agents, rules = [], []
                agents.append(value.lower())
            elif agents and key in {"allow", "disallow", "crawl-delay"}:
                rules.append((key, value))
        specific = [
            (max(len(a) for a in aa if a != "*" and a in agent.lower()), rr)
            for aa, rr in groups
            if any(a != "*" and a in agent.lower() for a in aa)
        ]
        if specific:
            best = max(n for n, _ in specific)
            chosen = [rr for n, rr in specific if n == best]
        else:
            chosen = [rr for aa, rr in groups if "*" in aa]
        self.rules = [r for rr in chosen for r in rr]
        self.delay = max([1.0, *[float(v) for k, v in self.rules if k == "crawl-delay"]])

    def allowed(self, url):
        p = urlsplit(url)
        target = p.path + ("?" + p.query if p.query else "")
        matches = []
        for key, value in self.rules:
            if key not in {"allow", "disallow"} or not value:
                continue
            end = value.endswith("$")
            pattern = value[:-1] if end else value
            pattern = "^" + ".*".join(re.escape(s) for s in pattern.split("*"))
            if re.search(pattern + ("$" if end else ""), target):
                matches.append((len(value.replace("*", "").rstrip("$")), key == "allow"))
        return max(matches)[1] if matches else True


def atomic_bytes(path, body):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_bytes(body)
    temp.replace(path)


class Client:
    def __init__(self, cache, delay=1.1):
        self.cache = Path(cache)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": AGENT, "Accept-Language": "pl-PL,pl;q=0.9"})
        self.delay = max(1.0, delay)
        self.last = 0.0
        self.robots = None
        response = self._request(BASE + "/robots.txt")
        text = response.decode("utf-8-sig")
        if not re.search(r"(?im)^user-agent\s*:", text):
            raise ValueError("Nieprawidłowa odpowiedź robots.txt; pobieranie zatrzymane")
        self.robots = Robots(text)
        self.delay = max(self.delay, self.robots.delay)
        atomic_bytes(self.cache / "robots.txt", response)

    def _request(self, url):
        for attempt in range(3):
            time.sleep(max(0, self.delay - (time.monotonic() - self.last)))
            self.last = time.monotonic()
            LOG.info("GET %s", url)
            try:
                response = self.session.get(url, timeout=(10, 25), allow_redirects=False)
                if response.status_code in {429, 500, 502, 503, 504}:
                    retry = response.headers.get("Retry-After", "")
                    pause = max(2 ** (attempt + 1), float(retry) if retry.isdigit() else 0)
                    LOG.warning("HTTP %s, retry za %s s: %s", response.status_code, pause, url)
                    time.sleep(pause)
                    continue
                response.raise_for_status()
                if 300 <= response.status_code < 400:
                    raise ValueError(f"Przekierowanie {url}; sprawdź adres ręcznie")
                return response.content
            except (requests.Timeout, requests.ConnectionError):
                if attempt == 2:
                    raise
                time.sleep(2 ** (attempt + 1))
        raise RuntimeError(f"Nie udało się pobrać po 3 próbach: {url}")

    def get(self, url, cache=True):
        url = canonical(url)
        if not self.robots.allowed(url):
            raise PermissionError(f"robots.txt zabrania: {url}")
        path = self.cache / (hashlib.sha256(url.encode()).hexdigest() + ".html")
        if cache and path.exists():
            return path.read_bytes()
        body = self._request(url)
        if cache:
            atomic_bytes(path, body)
        return body

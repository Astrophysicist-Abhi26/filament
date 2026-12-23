"""
Offline mode: answer every request from tests/fixtures instead of the internet.

Used by the tests and by `python scraper/scrape.py --offline`, which builds a local
docs/jobs.json from the fixtures so the site can be previewed without network access
(that file is marked "sample" and is never used as the previous state of a real run).
"""

import json
import os
import re

import requests

import common as C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURES = os.path.join(ROOT, "tests", "fixtures")

# (method, URL regex, fixture file or None for "404 Not Found"). First match wins.
ROUTES = [
    ("GET", r"/robots\.txt$", None),
    ("GET", r"inspirehep\.net/api/jobs", "inspire_jobs.json"),
    ("GET", r"inspirehep\.net/api/conferences", "empty_hits.json"),
    ("GET", r"hyperspace\.uni-frankfurt\.de", "hyperspace.xml"),
    ("GET", r"academicjobsonline\.org/ajo/", "ajo.html"),
    ("GET", r"euraxess\.ec\.europa\.eu/jobs/search\?.*\bpage=\d", "empty.html"),
    ("GET", r"euraxess\.ec\.europa\.eu/jobs/search", "euraxess.html"),
    ("GET", r"iucaa\.in/en/opportunities", "iucaa.html"),
    ("GET", r"astron-soc\.in/list-of-jobs", "asi.html"),
    ("GET", r"prl\.res\.in/prl-eng/advertisement", "prl.html"),
    ("GET", r"ncra\.tifr\.res\.in/jobs/academic/pdf", "ncra.html"),
    ("GET", r"eso\.org/sci/meetings/2027\.html", "eso.html"),
    ("GET", r"sexten-cfa\.eu/events/summer-2027", "sexten.html"),
    ("GET", r"eso\.org/sci/meetings/20|sexten-cfa\.eu/events/", None),
    ("GET", r"heasarc\.gsfc\.nasa\.gov/docs/heasarc/meetings", "heasarc.html"),
    ("GET", r"cadc2ical", "empty_meetings.json"),
    ("GET", r"summerschools\.yml", "mlss.yml"),
    ("GET", r"researchseminars\.org/api|/export/categ/", "empty_results.json"),
    ("GET", r"\.ics", "empty.ics"),
    ("GET", r"boards-api\.greenhouse\.io/v1/boards/anthropic/", "greenhouse_ai.json"),
    ("GET", r"boards-api\.greenhouse\.io|api\.ashbyhq\.com|apply\.workable\.com", "empty_jobs.json"),
    ("GET", r"api\.(eu\.)?lever\.co", "empty_list.json"),
    ("GET", r"api\.github\.com/repos/.+/issues", "github_issues.json"),
    ("GET", r"rssFeed|jobsrss|\.rss|/feed/", "empty_rss.xml"),
    ("GET", r"^https?://", "empty.html"),
]
CTYPES = {"json": "application/json", "yml": "text/yaml; charset=utf-8", "ics": "text/calendar; charset=utf-8", "xml": "application/rss+xml; charset=utf-8", "html": "text/html; charset=utf-8"}


class FakeResponse:
    def __init__(self, url, status, body, ctype):
        self.url, self.status_code = url, status
        self.content = body if isinstance(body, bytes) else body.encode()
        self.headers = {"content-type": ctype}
        self.encoding = "utf-8"
        self.apparent_encoding = "utf-8"

    @property
    def text(self):
        return self.content.decode(self.encoding or "utf-8", "replace")

    def json(self):
        return json.loads(self.content)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} for {self.url}", response=self)


class FakeHTTP:
    """Stands in for common.HTTP (a requests.Session)."""

    def __init__(self, routes=None, fixtures=FIXTURES):
        self.routes = routes or ROUTES
        self.fixtures = fixtures
        self.calls = []

    def _answer(self, method, url):
        self.calls.append((method, url))
        for m, rx, name in self.routes:
            if m == method and re.search(rx, url):
                if name is None:
                    return FakeResponse(url, 404, b"", "text/plain")
                with open(os.path.join(self.fixtures, name), "rb") as f:
                    return FakeResponse(url, 200, f.read(), CTYPES[name.rsplit(".", 1)[-1]])
        raise requests.ConnectionError(f"offline: no fixture for {method} {url}")

    def get(self, url, **kw):
        return self._answer("GET", url)

    def post(self, url, **kw):
        return self._answer("POST", url)


def install():
    """Route all of common.HTTP to the fixtures (offline runs)."""
    fake = FakeHTTP()
    C.HTTP = fake
    C.HOST_GAP = 0
    C.reset()
    os.environ.setdefault("FL_TODAY", "2026-12-23")
    os.environ.setdefault("GITHUB_REPOSITORY", "example/filament")
    return fake

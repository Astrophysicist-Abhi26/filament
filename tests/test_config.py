import datetime as dt
import os
import re

import yaml

import events as EV
import scrape as S
import taxonomy as T
from classify import EVENT_KINDS
from geo import COUNTRIES
from sources_ats import ADAPTERS, GROUP_SECTOR
from sources_feeds import PARSERS

SC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scraper")


def load(name):
    with open(os.path.join(SC, name), encoding="utf-8") as f:
        return yaml.safe_load(f)


def _common(s):
    for k in ("include", "exclude", "skip_if", "href_filter", "href", "org_from_href"):
        if s.get(k):
            re.compile(s[k])
    assert all(t in T.NODES for t in s.get("topics") or []), s["name"]
    assert not s.get("country") or s["country"] in COUNTRIES
    assert "verified" in s, s["name"]


def test_sources():
    for s in load("sources.yaml")["sources"]:
        urls = s.get("urls") or [s["url"]]
        assert all(u.startswith("https://") for u in urls) and (s["type"] != "rss" or s["parser"] in PARSERS)
        assert not any("{q}" in u for u in urls) or s["queries"]
        _common(s)
    for s in load("institutes.yaml")["sources"]:
        _common(s)
    for c in load("companies.yaml")["companies"]:
        assert c["ats"] in ADAPTERS and c["group"] in GROUP_SECTOR and isinstance(c["verified"], bool)
    names = [s.name for s in S.build_sources(include_disabled=True)]
    assert len(names) == len(set(names))


def test_events():
    d = load("events.yaml")
    for s in d["sources"]:
        assert s["kind"] in EV.KINDS and s["url"].startswith("https://"), s["name"]
        _common(s)
    for e in d["curated"]:
        assert e["type"] in EVENT_KINDS and isinstance(e["start"], dt.date) and e["start"] <= e.get("end", e["start"]) and e["checked"], e["title"]
        assert not e.get("deadline") or e["deadline"] < e["start"]


def test_programmes():
    ids = set()
    for p in load("programmes.yaml")["programmes"]:
        assert p["id"] not in ids and p["url"].startswith("https://") and p["kind"] in ("visit", "fellowship", "ai", "travel"), p["id"]
        assert p["region"] in ("europe", "india", "global", "north-america", "asia-pacific", "latin-america") and p["who"] and p["fit"]
        ids.add(p["id"])
        for w in p.get("windows") or []:
            assert isinstance(w["deadline"], dt.date) and w["checked"] and p["verified"], p["id"]


def test_the_public_page_gives_only_a_first_name():
    site = load("site.yaml")
    assert " " not in site["person"].strip()
    html = open(os.path.join(SC, "..", "docs", "index.html"), encoding="utf-8").read()
    assert 'content="noindex' in html and "IIT" not in html

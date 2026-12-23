"""
Events: conferences, workshops, schools, seminars and long programmes.

The fetchers marked (EH) come from Event Horizon 2.0, where they have run every day since September 2026;
events.yaml lists every calendar and page. Each fetcher returns raw dicts:
    title, url, start_date, end_date, deadline, location, country, online, description, speaker,
    source, raw_type, declared
and classify.classify_event decides topics, region and kind.
"""

import datetime as dt
import json
import os
import re
import xml.etree.ElementTree as ET
from urllib.parse import urljoin

import yaml
from bs4 import BeautifulSoup

import common as C
from common import JUNK_TITLE, clean, first_url, get, ics_end_date, iso, parse_date_range, parse_ics, today
from events_listing import extract_listing

HERE = os.path.dirname(os.path.abspath(__file__))
HORIZON_DAYS = 560
TALK_DAYS = 45


def ev(cfg, title, url, start, end=None, **kw):
    base = dict(title=clean(title), url=url, start_date=start, end_date=end or start, deadline=None, location=cfg.get("location") or "",
                country=None, online=False, description="", speaker=None, source=cfg["name"], raw_type=cfg.get("type"),
                declared=list(cfg.get("declared") or []))
    base.update({k: v for k, v in kw.items() if v not in (None, "")})
    base["description"] = clean(base["description"])[:4000]
    if not base["deadline"]:
        base["deadline"] = C.deadline_from_text(base["description"])
    return base


# ── HEASARC: the high-energy community's meeting list ───────────────────────
def heasarc(cfg):
    """<h4><a href>Title: 2027 Jan 11 - 15</a></h4> then "Meeting Dates: ...", "Meeting Location: ..." and a description."""
    soup = BeautifulSoup(get(cfg["url"]).text, "html.parser")
    out = []
    for h in soup.find_all(["h3", "h4", "h5"]):
        a = h.find("a", href=True)
        if a is None:
            continue
        parts = []
        for sib in h.find_all_next(string=True):
            if sib.find_parent(["h2", "h3", "h4", "h5"]) not in (None, h):
                break
            if sib.find_parent(h.name) is h:
                continue
            parts.append(str(sib))
            if sum(map(len, parts)) > 3500:
                break
        text = clean(" ".join(parts))
        m = re.search(r"Meeting Dates?:\s*(.{6,60}?)(?=\s+Meeting Location|$)", text)
        start, end = parse_date_range(m.group(1) if m else clean(h.get_text(" ")))
        if not start:
            continue
        loc = re.search(r"Meeting Location:\s*(.+?)(?=\s{2,}|\.\s|\s(?:The|This|We|Join|Website|Meeting|In|Registration|A)\b|$)", text)
        title = re.sub(r":?\s*20\d\d\s+[A-Z][a-z]{2,8}\s+\d.*$", "", clean(a.get_text(" ")))
        out.append(ev(cfg, title, urljoin(cfg["url"], a["href"]), start, end, location=clean(loc.group(1))[:120] if loc else "", description=text))
    return out


# ── CADC International Astronomy Meetings (EH) ──────────────────────────────
CADC_MIRROR = "https://raw.githubusercontent.com/damleborgne/cadc2ical/main/data/meetings.json"
CADC_RSS = ["https://www.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/meetings/rssFeed", "https://www1.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/meetings/rssFeed"]
_CADC_ID = re.compile(r"/meetings/(\d{3,})/?$")


def _cadc_rss(text):
    out = {}
    for item in ET.fromstring(text).iter("item"):
        guid = (item.findtext("guid") or "").strip()
        m = _CADC_ID.search(guid)
        if not m:
            continue
        rows = {}
        for tr in BeautifulSoup(item.findtext("description") or "", "html.parser").find_all("tr"):
            cells = tr.find_all(["td", "th"])
            if len(cells) >= 2:
                rows[clean(cells[0].get_text(" ")).lower()] = cells[1]
        start = end = site = None
        if "date" in rows:
            start, end = parse_date_range(rows["date"].get_text(" "))
        for k in ("web site", "website"):
            if k in rows:
                a = rows[k].find("a", href=True)
                site = a["href"] if a else first_url(rows[k].get_text(" "))
        out[m.group(1)] = dict(title=clean(item.findtext("title")), start_date=start, end_date=end, website=site, cadc_url=guid,
                               location=clean(rows["location"].get_text(" ")) if "location" in rows else None)
    return out


def cadc(cfg):
    meetings, ok, err = {}, False, None
    try:
        for m in get(CADC_MIRROR, feed=True).json().get("meetings", []):
            meetings[str(m["number"])] = m
        ok = True
    except Exception as e:                                          # noqa: BLE001
        err = e
    for url in CADC_RSS:
        try:
            for k, m in _cadc_rss(get(url, feed=True).text).items():
                meetings[k] = {**meetings.get(k, {}), **{a: b for a, b in m.items() if b}}
            ok = True
            break
        except Exception as e:                                      # noqa: BLE001
            err = e
    if not ok:
        raise err
    return [ev(cfg, m.get("title"), m.get("website") or m.get("cadc_url"), m.get("start_date"), m.get("end_date"), location=m.get("location"))
            for m in meetings.values() if m.get("title") and m.get("start_date")]


# ── INSPIRE conferences (EH) ────────────────────────────────────────────────
def inspire(cfg):
    out = []
    for page in range(1, 5):
        hits = get("https://inspirehep.net/api/conferences", feed=True, params={
            "start_date": "upcoming", "sort": "dateasc", "size": 250, "page": page,
            "fields": "titles,acronyms,opening_date,closing_date,addresses,urls,inspire_categories,control_number,short_description"}).json().get("hits", {}).get("hits", [])
        for h in hits:
            md = h.get("metadata", {})
            title = clean((md.get("titles") or [{}])[0].get("title"))
            acr = (md.get("acronyms") or [None])[0]
            if acr and acr.lower() not in title.lower():
                title = f"{title} ({acr})"
            addr = (md.get("addresses") or [{}])[0]
            urls = md.get("urls") or []
            out.append(ev(cfg, title, urls[0].get("value") if urls else f"https://inspirehep.net/conferences/{md.get('control_number')}",
                          iso(md.get("opening_date")), iso(md.get("closing_date")), location=", ".join(addr.get("cities") or []), country=addr.get("country_code"),
                          description=(md.get("short_description") or {}).get("value"), raw_type="conference",
                          declared=[x.get("term") for x in md.get("inspire_categories") or [] if x.get("term") in ("Astrophysics", "Gravitation and Cosmology", "Data Analysis and Statistics")]))
        if len(hits) < 250:
            break
    return out


# ── researchseminars.org talks (EH) ─────────────────────────────────────────
def researchseminars(cfg):
    t0 = today()
    q = {"start_time": json.dumps({"$gte": t0.isoformat(), "$lte": (t0 + dt.timedelta(days=TALK_DAYS)).isoformat() + "T23:59:59"})}
    out = []
    for t in get("https://researchseminars.org/api/0/search/talks", feed=True, params=q, timeout=90).json().get("results", []):
        topics = [str(x) for x in t.get("topics") or []]
        if not any(re.search(r"astro|gr-qc|gr_qc|cs_LG|stat_ML|data-an", x, re.I) for x in topics):
            continue
        title, sp = clean(t.get("title")), clean(t.get("speaker"))
        sid, ctr = t.get("seminar_id"), t.get("seminar_ctr")
        out.append(ev(cfg, f"{title} — {sp}" if sp else title, f"https://researchseminars.org/talk/{sid}/{ctr}/", iso(str(t.get("start_time", ""))[:10]),
                      location=clean(t.get("room")), online=bool(t.get("online")), description=t.get("abstract"), raw_type="seminar",
                      speaker=sp, declared=[x for x in topics if re.search("astro|gr-qc|gr_qc", x)]))
    return out


# ── ML summer schools (EH) ──────────────────────────────────────────────────
def ml_schools(cfg):
    out = []
    for x in yaml.safe_load(get(cfg["url"], feed=True, timeout=60).text) or []:
        start, end = iso(x.get("start")), iso(x.get("end"))
        if not start and x.get("date"):
            start, end = parse_date_range(str(x["date"]))
        if x.get("title") and start:
            d = iso(str(x.get("deadline") or "").split(" ")[0])
            out.append(ev(cfg, x["title"], x.get("link"), start, end, deadline=d, location=clean(x.get("place")), raw_type="school",
                          description=" ".join(clean(x.get(k)) for k in ("full_name", "description", "note") if x.get(k)), declared=["mlss"]))
    return out


# ── calendars, Indico servers and pages (EH) ────────────────────────────────
def _ics(cfg, text):
    t, hi, out = today().isoformat(), (today() + dt.timedelta(days=400)).isoformat(), []
    for e in parse_ics(text):
        title, start = clean(e.get("SUMMARY")), iso(e.get("DTSTART"))
        if not title or not start or e.get("STATUS", "").upper() == "CANCELLED":
            continue
        starts = [start]
        if e.get("RRULE"):
            from dateutil.rrule import rrulestr
            try:
                lo = dt.datetime.combine(today(), dt.time())
                starts = [d.date().isoformat() for d in rrulestr(re.sub(r"(UNTIL=\d{8}T\d{6})Z", r"\1", e["RRULE"]), dtstart=dt.datetime.fromisoformat(start)).between(lo, lo + dt.timedelta(days=TALK_DAYS), inc=True)][:3]
            except (ValueError, TypeError):
                pass
        end = ics_end_date(start, e.get("DTEND"), len(re.sub(r"\D", "", e.get("DTSTART", ""))) == 8)
        desc = clean(e.get("DESCRIPTION"))
        for s in starts:
            fin = end if s == start else s
            if s <= hi and fin >= t:
                out.append(ev(cfg, title, e.get("URL") or first_url(desc) or cfg.get("page") or cfg.get("url"), s, fin, description=desc,
                              online=bool(re.search(r"zoom|meet\.google|teams", e.get("LOCATION") or "", re.I))))
    return out


def ical(cfg):
    return _ics(cfg, get(cfg["url"], feed=True).text)


def google_calendar(cfg):
    return _ics(cfg, get(f"https://calendar.google.com/calendar/ical/{cfg['calendar'].replace('@', '%40')}/public/basic.ics", feed=True).text)


def indico(cfg):
    base, out = cfg["base"].rstrip("/"), []
    frm, to = today().isoformat(), (today() + dt.timedelta(days=HORIZON_DAYS)).isoformat()
    for cat in cfg.get("categories") or [0]:
        try:
            data = get(f"{base}/export/categ/{cat}.json", feed=True, params={"from": frm, "to": to, "limit": 500}).json()
            results = data["results"]
        except Exception:                                           # noqa: BLE001 — some servers want a key for JSON but publish iCal
            out += _ics(dict(cfg, page=f"{base}/category/{cat}/"), get(f"{base}/category/{cat}/events.ics", feed=True).text)
            continue
        for e in results:
            loc = clean(e.get("location") or "")
            out.append(ev(cfg, e.get("title"), e.get("url") or base, iso(e.get("startDate")), iso(e.get("endDate")),
                          location=", ".join(x for x in (loc, "" if cfg.get("location") == "see event" else cfg.get("location")) if x),
                          description=" ".join(clean(x) for x in (e.get("category"), e.get("description")) if isinstance(x, str)), raw_type=e.get("type")))
    return out


def season_urls(cfg):
    """Pages with a year in the address: {year} is 2027, {yy}{zz} is 2627. Last season, this one and the next are tried."""
    if not cfg.get("seasons"):
        return [(cfg["url"], None)]
    y0 = today().year
    return [(t.format(year=y, yy=y % 100, zz=(y + 1) % 100), y if "{year}" in t else None) for t in cfg["seasons"] for y in (y0 - 1, y0, y0 + 1)]


def listing(cfg):
    out, found, last = [], [], None
    urls = season_urls(cfg)
    for url, year in urls:
        try:
            found += extract_listing(url, cfg["name"], cfg.get("location", ""), href_filter=cfg.get("href_filter"), raw_type=cfg.get("type"), year=year)
            last = "read"
        except Exception as e:                                      # noqa: BLE001 - next season's page may not exist yet
            if len(urls) == 1:
                raise
            last = last or e
    if isinstance(last, Exception):
        raise last
    for e in found:
        out.append(ev(cfg, e["title"], e["url"], e["start_date"], e["end_date"], description=e.get("description"), speaker=e.get("speaker")))
    return out


# ── by hand: the curated list in events.yaml and "Add" issues ───────────────
def curated(cfg):
    out = []
    for x in load().get("curated") or []:
        out.append(ev(cfg, x["title"], x["url"], C.parse_date(x["start"]), C.parse_date(x.get("end")), deadline=C.parse_date(x.get("deadline")),
                      location=x.get("location"), description=x.get("notes"), raw_type=x.get("type"), pinned=True, online=bool(x.get("online")),
                      deadline_label=x.get("deadline_label"), why=x.get("why"), checked=str(x.get("checked") or "")))
    return out


def issue_events(cfg):
    from sources_manual import _kind, parse_issue_form
    repo, token = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not repo:
        return []
    h = {"Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {token}"} if token else {})}
    issues = get(f"https://api.github.com/repos/{repo}/issues?labels=add-position&state=open&per_page=100", feed=True, headers=h).json()
    out = []
    for i in issues if isinstance(issues, list) else []:
        f = parse_issue_form(i.get("body", ""))
        url = first_url(f.get("url", ""))
        start = C.parse_date(f.get("start"))
        if url and start and _kind(f.get("kind")) == "event":
            out.append(ev(cfg, f.get("title") or i.get("title"), url, start, C.parse_date(f.get("end")), deadline=C.parse_date(f.get("deadline")),
                          location=f.get("location"), description=f.get("notes"), raw_type=f.get("kind"), pinned=True, issue=i.get("html_url")))
    return out


KINDS = {"heasarc": heasarc, "cadc": cadc, "inspire": inspire, "researchseminars": researchseminars, "ml_schools": ml_schools, "ical": ical,
         "google_calendar": google_calendar, "indico": indico, "listing": listing, "curated": curated, "issues": issue_events}


def load():
    with open(os.path.join(HERE, "events.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def run(cfg):
    out = []
    ex = re.compile(cfg["exclude"], re.I) if cfg.get("exclude") else None
    inc = re.compile(cfg["include"], re.I) if cfg.get("include") else None
    t, hi = today().isoformat(), (today() + dt.timedelta(days=HORIZON_DAYS + 200)).isoformat()
    for e in KINDS[cfg["kind"]](cfg):
        if not e["title"] or not e["start_date"] or JUNK_TITLE.search(e["title"]) or not str(e.get("url") or "").startswith("http"):
            continue
        if (e["end_date"] or e["start_date"]) < t or e["start_date"] > hi or (ex and ex.search(e["title"])) or (inc and not inc.search(e["title"])):
            continue
        out.append(e)
    return out


# ── clean-up: ids, duplicates ───────────────────────────────────────────────
_STOP = re.compile(r"\b(the|a|an|on|of|and|in|for|at|workshop|conference|international|meeting|school|symposium|annual|\d+(st|nd|rd|th))\b")


def _norm(title):
    return re.sub(r"\s+", " ", _STOP.sub(" ", C.fold(title))).strip()


def same(a, b):
    """Two sources describing one meeting: dates within 3 days and most title words shared, or the same page."""
    if C.canonical_url(a["url"]) == C.canonical_url(b["url"]) and a["start_date"] == b["start_date"]:
        return True
    d = abs((dt.date.fromisoformat(a["start_date"]) - dt.date.fromisoformat(b["start_date"])).days)
    if d > 3 or a["start_date"] == a["end_date"] and b["start_date"] == b["end_date"] and d:
        return False
    x, y = set(_norm(a["title"]).split()), set(_norm(b["title"]).split())
    if not x or not y:
        return False
    return len(x & y) >= 0.75 * min(len(x), len(y)) and len(x & y) >= min(2, len(x), len(y))


def dedupe(events):
    out = []
    for e in sorted(events, key=lambda e: (not e.get("pinned"), e["start_date"], -len(e.get("description") or ""))):
        e.setdefault("sources", [e["source"]])
        twin = next((o for o in out if same(o, e)), None)
        if twin is None:
            e["id"] = "e" + C.job_id("", _norm(e["title"]), e["start_date"][:7])
            out.append(e)
            continue
        twin["sources"] = sorted(set(twin["sources"]) | set(e["sources"]))
        for f in ("deadline", "location", "country", "speaker", "issue"):
            if not twin.get(f) and e.get(f):
                twin[f] = e[f]
        if len(e.get("description") or "") > len(twin.get("description") or "") and not twin.get("pinned"):
            twin["description"] = e["description"]
        twin["declared"] = list({*map(str, twin.get("declared") or []), *map(str, e.get("declared") or [])})
    return out

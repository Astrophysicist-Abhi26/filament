"""
Position sources that are web pages or JSON APIs: the AAS Job Register, INSPIRE-HEP jobs,
AcademicJobsOnline, EURAXESS, boards that list job links, and institute notice pages (IUCAA,
NCRA, IIA, TIFR ...) read by a generic extractor. robots.txt is honoured for every web page.

Every parser anchors on what is most stable on the page (the job link pattern, or a
link and a date in the same small block) and reads the rest from the block's text,
so a redesign of the page's CSS does not break it.
"""

import datetime
import re
import time
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

import common as C
from geo import country_name, locate
from sources_feeds import hints_of, posting

_CHROME = ("nav", "header", "footer", "script", "style", "noscript", "form", "aside", "svg")


def _soup(url, src):
    r = C.get(url, insecure_ok=bool(src.get("insecure_ok")))
    return BeautifulSoup(r.text, "html.parser")


def _text(node):
    return C.clean(node.get_text(" ")) if node is not None else ""


def _card(a, link_rx, base="", max_up=8, max_chars=2500):
    """The smallest ancestor of `a` that holds this job's details but no other job link
    (links compared as absolute URLs, so relative and absolute links both count)."""
    node, best = a, a.parent
    for _ in range(max_up):
        node = node.parent
        if node is None or node.name in ("body", "html", "[document]"):
            break
        hrefs = (urljoin(base, x["href"]).split("#")[0] for x in node.find_all("a", href=True))
        links = {h for h in hrefs if link_rx.search(h)}
        if len(links) > 1 or len(_text(node)) > max_chars:
            break
        best = node
    return best


# ---------------------------------------------------------------------------
# EURAXESS
# ---------------------------------------------------------------------------
_EU_JOB = re.compile(r"(?:^|euraxess\.ec\.europa\.eu)/jobs/(\d+)/?$")
_EU_LABELS = r"(?=\s+(?:Department|Work Locations|Research Field|Researcher Profile|Funding Programme|Application Deadline|Posted on)\b|$)"


def _eu_field(text, label):
    m = re.search(label + r":\s*(.+?)" + _EU_LABELS, text)
    return C.clean(m.group(1)) if m else ""


def parse_euraxess_card(card, a, src, base="https://euraxess.ec.europa.eu"):
    text = _text(card)
    title = _text(a)
    posted = C.parse_date((re.search(r"Posted on:?\s*(\d{1,2}\s+\w+\s+\d{4})", text) or [None, None])[1])
    deadline = C.parse_date((re.search(r"Application Deadline:?\s*(\d{1,2}\s+\w+\s+\d{4})", text) or [None, None])[1])
    m = re.search(r"Work Locations:\s*(.+?)" + _EU_LABELS, text)
    work = re.sub(r"^Number of offers:\s*\d+\s*,\s*", "", C.clean(m.group(1)) if m else "")
    parts = [p.strip() for p in work.split(",") if p.strip()]
    country, org = (parts + ["", ""])[:2]
    city = ", ".join(parts[2:])
    publisher = ""
    for x in card.find_all("a", href=True):
        if "/partnering/organisations/profile/" in x["href"]:
            publisher = _text(x)
            break
    fields = _eu_field(text, "Research Field")
    profile = _eu_field(text, "Researcher Profile")
    dept = _eu_field(text, "Department")
    after = text.split(title, 1)[1] if title in text else text
    summary = re.split(r"\s+(?:Department|Work Locations):", after, maxsplit=1)[0]
    hints = hints_of(src)
    if "R2" in profile and "kind" not in hints:
        hints["kind"] = "postdoc"
    return posting(
        title, urljoin(base, a["href"]), src["name"], org=org or publisher, location=", ".join(x for x in (city, country) if x),
        description=" ".join(x for x in (summary, dept) if x), posted=posted, deadline=deadline, hints=hints,
        fields_text=fields, profile_text=profile)


# EURAXESS can be slow, or ask automated readers to wait. One EURAXESS source stops paging after
# this many seconds and keeps what it has, so a slow day cannot hold up the whole run.
EURAXESS_BUDGET_S = 480


def fetch_euraxess(src):
    out, seen, errors = [], set(), []
    t0, budget = time.monotonic(), float(src.get("budget_s", EURAXESS_BUDGET_S))
    for base in src["urls"]:
        if time.monotonic() - t0 > budget:
            break
        for page in range(int(src.get("max_pages", 20))):
            if page and time.monotonic() - t0 > budget:
                break
            url = base if page == 0 else base + ("&" if "?" in base else "?") + f"page={page}"
            try:
                soup = _soup(url, src)
            except Exception as e:                   # noqa: BLE001
                if page == 0:
                    errors.append(e)
                break
            if page == 0:
                n = re.search(r"Search results \((\d+)\)", _text(soup))
                if n and int(n.group(1)) > 2500:
                    C.NOTES[src["name"]] = f"EURAXESS ignored the field filter today ({n.group(1)} results); only astronomy posts are kept"
            new = 0
            for a in soup.find_all("a", href=True):
                m = _EU_JOB.search(a["href"].split("?")[0])
                if not m or m.group(1) in seen or not _text(a):
                    continue
                seen.add(m.group(1))
                card = _card(a, _EU_JOB, url)
                job = parse_euraxess_card(card, a, src)
                profile = job.get("profile_text", "")
                # First-stage-only offers (R1) are PhD positions (dropped later, unless the title says otherwise)
                if profile and "R1" in profile and not re.search(r"R2|R3|R4", profile):
                    job.setdefault("hints", {})["kind"] = "phd"
                out.append(job)
                new += 1
            if not new:
                break
    if errors and len(errors) == len(src["urls"]):
        raise errors[0]
    return out


# ---------------------------------------------------------------------------
# Boards that list links to job pages
# ---------------------------------------------------------------------------
def _slug_name(slug):
    """'ncbs' -> 'NCBS', 'aix-marseille-universite' -> 'Aix Marseille Universite'"""
    words = re.sub(r"[-_]+", " ", slug).split()
    if len(words) == 1 and len(words[0]) <= 5:
        return words[0].upper()
    small = {"of", "for", "and", "the", "de", "der", "di", "du", "la", "le", "und", "van", "von"}
    return " ".join(w if (i and w in small) else w.capitalize() for i, w in enumerate(words))


_POSTED = re.compile(r"(?:posted|published|placed)(?: on)?:?\s*(.{6,30})", re.I)


def fetch_links(src):
    link_rx = re.compile(src["href"])
    org_rx = re.compile(src["org_from_href"]) if src.get("org_from_href") else None
    dayfirst = src.get("dayfirst", True)
    out, seen, errors = [], set(), []
    urls = src.get("urls") or [src["url"]]
    for url in urls:
        try:
            soup = _soup(url, src)
        except Exception as e:                       # noqa: BLE001
            errors.append(e)
            continue
        for bad in soup(_CHROME):
            bad.decompose()
        for a in soup.find_all("a", href=True):
            href = urljoin(url, a["href"]).split("#")[0]
            if not link_rx.search(href) or href in seen:
                continue
            title = _text(a)
            heading = a.find(["h1", "h2", "h3", "h4", "h5"])
            if heading is not None:
                title = _text(heading)
            if len(title) < 8 or re.fullmatch(r"(apply|view|details|read more|more|show more|see more)\W*", title, re.I):
                continue
            seen.add(href)
            card = _card(a, link_rx, url)
            text = _text(card)
            org = src.get("org", "")
            if org_rx and not org:
                m = org_rx.search(href)
                org = _slug_name(m.group(1)) if m else ""
            where = locate(text.replace(title, " "))
            posted = None
            m = _POSTED.search(text)
            if m:
                posted = C.parse_date(m.group(1), dayfirst)
            out.append(posting(
                title, href, src["name"], org=org, location=country_name(where["country"]) if where["country"] else "",
                description=text.replace(title, " ", 1), posted=posted,
                deadline=C.deadline_from_text(text, dayfirst), hints=hints_of(src)))
    if errors and len(errors) == len(urls):
        raise errors[0]
    return out



# ---------------------------------------------------------------------------
# Institute pages: a link and a date in the same small block
# ---------------------------------------------------------------------------
JOB_WORDS = re.compile(
    r"visit(ing|or)|intern|trainee|post-?doc|postdoctoral|research (associate|fellow|scientist|assistant)|project (scientist|associate|assistant|"
    r"coordinator|manager)|scientist|fellowship|\bJRF\b|\bSRF\b|technical (officer|assistant)|technician|"
    r"recruitment|vacanc|advertisement|\badvt\b|walk-?in|positions?\b|faculty|lab manager", re.I)
GENERIC_LINK = re.compile(r"^(click here|here|view|view details?|details|download( detail| details| advertisement| pdf)?|"
                          r"apply( now| online)?|advertisement|more|read more|pdf|notification|link|website)\W*$", re.I)
_CUT = re.compile(r"\s+(?:last date|closing date|deadline|date of interview|walk-?in|download|apply|view|click here|"
                  r"status of recruitment|open|closed)\b.*$", re.I)
_REF = re.compile(r"\b(?:[A-Z]{2,}[-/][A-Z0-9/-]{3,})\b")


def _block(a, max_chars=1200):
    node = a
    for _ in range(6):
        parent = node.parent
        if parent is None or parent.name in ("body", "html", "[document]", "table", "tbody", "ul", "ol"):
            break
        node = parent
        if node.name in ("tr", "li", "article"):
            break
        if node.name in ("p", "div", "section", "dd") and len(_text(node)) >= 40:
            break
    return node if len(_text(node)) <= max_chars else a.parent


def _row_title(row, link_text, cells_wanted=1):
    cells = [_text(c) for c in row.find_all(["td", "th"], recursive=False)] or [_text(c) for c in row.find_all(["td", "th"])]
    picked = []
    for c in cells:
        if not c or GENERIC_LINK.match(c) or C.find_dates(c) and len(c) < 25 or c == link_text:
            continue
        if re.fullmatch(r"[\d\s./-]+|open|closed|unreserved|not available", c, re.I):
            continue
        picked.append(c)
        if len(picked) == cells_wanted:
            break
    return " — ".join(picked)


def extract_listing(soup, url, src):
    for bad in soup(_CHROME):
        bad.decompose()
    href_rx = re.compile(src["href_filter"]) if src.get("href_filter") else None
    include = re.compile(src["include"], re.I) if src.get("include") else None
    exclude = re.compile(src["exclude"], re.I) if src.get("exclude") else None
    skip_if = re.compile(src["skip_if"], re.I) if src.get("skip_if") else None
    dayfirst = src.get("dayfirst", True)
    page_host = urlparse(url).netloc
    max_age, page_deadline = src.get("url_date_days"), None
    if src.get("page_deadline"):                 # one closing date for the whole round, written above the links
        m = C.DEADLINE_CUE.search(_text(soup))
        found = C.find_dates(_text(soup)[m.end():m.end() + 90], dayfirst) if m else []
        if found and found[0][1] < C.today():
            return []                            # the round is over
        page_deadline = found[0][1].isoformat() if found else None
    out, seen, seen_blocks = [], set(), set()
    for a in soup.find_all("a", href=True):
        raw = a["href"].strip()
        if raw.startswith(("mailto:", "javascript:", "tel:", "#")):
            continue
        href = urljoin(url, raw).split("#")[0]
        if href in seen or href.rstrip("/") == url.rstrip("/"):
            continue
        if href_rx and not href_rx.search(href):
            continue
        if max_age:                              # undated notices whose file sits in a /YYYY/MM/DD/ folder
            m = re.search(r"/(20\d\d)/(\d\d)/(\d\d)/", href)
            if not m or (C.today() - datetime.date(*map(int, m.groups()))).days > int(max_age):
                continue
        block = _block(a)
        if id(block) in seen_blocks:
            continue
        text = _text(block)
        if skip_if and skip_if.search(text):
            continue
        link_text = _text(a)
        if block.name == "tr":
            title = _row_title(block, link_text, int(src.get("title_cells", 1)))
        elif GENERIC_LINK.match(link_text) or len(link_text) < 8:
            title = text.replace(link_text, " ")
        else:
            title = link_text
        title = C.clean(_REF.sub(" ", _CUT.sub("", title)))
        title = re.sub(r"^(?:advt\.?|advertisement)\s*(?:no\.?)?\s*[\w./-]*\s*[:\-–]\s*", "", title, flags=re.I)
        title = re.sub(r"^(?:appointment|recruitment|engagement)\s+(?:of|for)\s+(?:an?\s+|the\s+)?", "", title, flags=re.I)
        title = re.sub(r"^[\W\d.)]+", "", title).strip(" -–:|")
        title = title[:1].upper() + title[1:]
        if len(title) < 6:
            continue
        if not JOB_WORDS.search(title + " " + text[:200]):
            continue
        if include and not include.search(title):
            continue
        if exclude and exclude.search(title):
            continue
        dates = [d for _, d in C.find_dates(text, dayfirst)]
        deadline = C.deadline_from_text(text, dayfirst) or page_deadline
        if not deadline and dates and max(dates) >= C.today():
            deadline = max(dates).isoformat()
        if not deadline and dates and max(dates) < C.today() and src.get("drop_past", True):
            continue                         # an old notice whose only dates are in the past
        if not dates and not src.get("undated_ok", True) and urlparse(href).netloc == page_host:
            continue
        seen.add(href)
        seen_blocks.add(id(block))
        out.append(posting(title[:220], href, src["name"], org=src.get("org", ""), location=src.get("location", ""),
                           description=text[:1500], deadline=deadline, hints=hints_of(src)))
    return out


def fetch_listing(src):
    out, errors = [], []
    urls = src.get("urls") or [src["url"]]
    for url in urls:
        try:
            out.extend(extract_listing(_soup(url, src), url, src))
        except Exception as e:                       # noqa: BLE001
            errors.append(e)
    if errors and len(errors) == len(urls):
        raise errors[0]
    return out


# ---------------------------------------------------------------------------
# AAS Job Register: one table per category (Title, Institution, Location(s), Posted, Deadline)
# ---------------------------------------------------------------------------
_AAS_KINDS = [(re.compile(r"post-?doc", re.I), "postdoc"), (re.compile(r"pre-?doc", re.I), "phd"),
              (re.compile(r"tenure-track", re.I), "faculty"), (re.compile(r"visiting", re.I), "faculty"),
              (re.compile(r"scientific|science engineering", re.I), "scientist")]


def fetch_aas(src):
    soup = _soup(src["url"], src)
    out, seen = [], set()
    for table in soup.find_all("table"):
        cap = table.find("caption")
        cat = _text(cap)[:60] if cap else ""
        kind = next((k for rx, k in _AAS_KINDS if rx.search(cat)), None)
        for tr in table.find_all("tr"):
            tds = tr.find_all("td")
            a = tr.find("a", href=re.compile(r"/jobregister/ad/"))
            if a is None or len(tds) < 5:
                continue
            url = urljoin(src["url"], a["href"])
            if url in seen:
                continue
            seen.add(url)
            title = _text(a)
            hints = {**hints_of(src), "kind": kind} if kind else hints_of(src)
            if kind == "faculty" and re.search(r"visitor|summer student", title, re.I):
                hints["kind"] = "visit"
            out.append(posting(title, url, src["name"], org=_text(tds[1]), location=_text(tds[2]),
                               posted=C.parse_date(_text(tds[3])), deadline=C.parse_date(_text(tds[4])), hints=hints))
    return out


# ---------------------------------------------------------------------------
# Astronomical Society of India job register: Title, Category, Posted on, Deadline, Job code
# ---------------------------------------------------------------------------
_ASI_KINDS = [(re.compile(r"post-?doc|research associate", re.I), "postdoc"), (re.compile(r"faculty", re.I), "faculty"),
              (re.compile(r"ph\.?d|JRF|SRF", re.I), "phd"), (re.compile(r"project", re.I), "project"), (re.compile(r"technical", re.I), "scientist")]


def fetch_asi(src):
    soup, out = _soup(src["url"], src), []
    for tr in soup.find_all("tr"):
        a, tds = tr.find("a", href=re.compile(r"/jobdetails/\d+")), [_text(td) for td in tr.find_all("td")]
        if a is None or len(tds) < 4:
            continue
        title = _text(a)
        i = next((k for k, v in enumerate(tds) if v == title), 0)
        cat, posted, deadline = (tds[i + 1:i + 4] + ["", "", ""])[:3]
        kind = next((k for rx, k in _ASI_KINDS if rx.search(cat + " " + title)), None)
        m = re.search(r"\bat (?:the )?(.+?)$", title)
        org = m.group(1).split(",")[0].strip() if m else ""
        out.append(posting(title, urljoin(src["url"], a["href"]), src["name"], org=org, location="India", posted=C.parse_date(posted),
                           deadline=C.parse_date(deadline), hints={**hints_of(src), **({"kind": kind} if kind else {})}))
    return out


# ---------------------------------------------------------------------------
# INSPIRE-HEP jobs (JSON API; at most 15 requests per 5 s)
# ---------------------------------------------------------------------------
_RANKS = {"POSTDOC": "postdoc", "PHD": "phd", "MASTER": "phd", "UNDERGRADUATE": "phd", "JUNIOR": "faculty", "SENIOR": "faculty",
          "STAFF": "scientist", "VISITOR": "visit"}
_IREGION = {"Europe": "europe", "North America": "north-america", "Asia": "asia-pacific", "Australasia": "asia-pacific",
            "South America": "latin-america", "Middle East": "middle-east", "Africa": "africa"}


def inspire_name(v):
    """INSPIRE writes "Kyoto U. (main)" and "IFPU, Trieste"."""
    v = re.sub(r"\s*\(main\)", "", v or "")
    return re.sub(r"\bU\.", "University", v).strip()


def fetch_inspire_jobs(src):
    out = []
    for page in range(1, int(src.get("max_pages", 4)) + 1):
        data = C.get("https://inspirehep.net/api/jobs", feed=True, params={
            "q": src.get("query", "status:open and arxiv_categories:astro-ph*"), "size": 100, "page": page, "sort": "mostrecent",
            "fields": "position,institutions.value,regions,deadline_date,ranks,arxiv_categories,control_number,description"}).json()
        hits = data.get("hits", {}).get("hits", [])
        for h in hits:
            md = h.get("metadata", {})
            ranks = md.get("ranks") or []
            kind = next((_RANKS[r] for r in ("POSTDOC", "VISITOR", "STAFF", "PHD", "JUNIOR", "SENIOR") if r in ranks), None)
            hints = {**hints_of(src), **({"kind": kind} if kind else {})}
            if md.get("regions"):
                hints["region"] = _IREGION.get(md["regions"][0], "unknown")
            dl = md.get("deadline_date") or ""
            org = ", ".join(inspire_name(x.get("value")) for x in (md.get("institutions") or [])[:2])
            out.append(posting(md.get("position", ""), f"https://inspirehep.net/jobs/{md.get('control_number')}", src["name"], org=org, location=org,
                               description=C.html_text(md.get("description", "")), posted=C.parse_date(str(h.get("created", ""))[:10]),
                               deadline=dl if re.fullmatch(r"20\d\d-\d\d-\d\d", dl) else None, hints=hints))
        if len(hits) < 100:
            break
    return out


# ---------------------------------------------------------------------------
# AcademicJobsOnline: <h3>institution, department</h3><ol><li>[<a>CODE</a>] Title (deadline ...)</li></ol>
# ---------------------------------------------------------------------------
def fetch_ajo(src):
    out, seen = [], set()
    for url in src.get("urls") or [src["url"]]:
        soup = _soup(url, src)
        for a in soup.find_all("a", href=re.compile(r"/ajo/jobs/\d+")):
            href = urljoin(url, a["href"]).split("#")[0]
            li = a.find_parent("li")
            if li is None or href in seen:
                continue
            seen.add(href)
            text = _text(li)
            head = li.find_previous(["h3", "h2"])
            code = _text(a)
            title = re.sub(r"^\W*" + re.escape(code) + r"\W*", "", text)
            deadline = C.parse_date((re.search(r"(20\d\d/\d\d/\d\d)", text) or [None, None])[1])
            title = re.sub(r"\s*\([^()]*20\d\d/\d\d/\d\d[^()]*\)?.*$|\s+(Apply|new!?)\s*$", "", title).strip(" -–")
            out.append(posting(title, href, src["name"], org=re.sub(r"\s*,?\s*\(?link\)?$", "", _text(head) if head else ""), description=text,
                               deadline=deadline, hints=hints_of(src)))
    return out

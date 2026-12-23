"""
Shared helpers for every Filament source.

One polite HTTP session (retries, robots.txt, one request per host per second),
a date reader that understands the formats job boards and Indian institute pages
actually use, and small text helpers. Modelled on Event Horizon 2.0's common.py.
"""

import datetime as dt
import hashlib
import html as _html
import os
import re
import threading
import time
import unicodedata
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import requests
from dateutil import parser as dateparser
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

REPO = os.environ.get("GITHUB_REPOSITORY", "Astrophysicist-Abhi26/filament")
UA = f"Filament/1.0 (astronomy opportunity aggregator; +https://github.com/{REPO})"
ROBOTS_TOKEN = "Filament"
TIMEOUT = 30
CONNECT_TIMEOUT = 10
HOST_GAP = float(os.environ.get("FL_HOST_GAP", "1.0"))   # seconds between two requests to one host



RETRY_AFTER_CAP = 20   # seconds; a site that says "come back in an hour" is not waited for


class CappedRetry(Retry):
    """urllib3's Retry obeys a server's Retry-After header for as long as it asks. Here the
    wait is capped, so a busy site is reported as failing instead of stalling the whole run."""
    def get_retry_after(self, response):
        v = super().get_retry_after(response)
        return None if v is None else min(v, RETRY_AFTER_CAP)


def call_with_deadline(seconds, fn, *args, **kw):
    """Run fn on a background thread and give up after `seconds` (TimeoutError). requests'
    timeouts only cover silences, so a server that trickles bytes could otherwise last for ever."""
    box = {}

    def run():
        try:
            box["v"] = fn(*args, **kw)
        except BaseException as e:                                  # noqa: BLE001
            box["e"] = e
    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(seconds)
    if t.is_alive():
        raise TimeoutError(f"no answer within {seconds:.0f} s")
    if "e" in box:
        raise box["e"]
    return box.get("v")


def session():
    s = requests.Session()
    retry = CappedRetry(total=3, connect=1, backoff_factor=1.5,
                  status_forcelist=(429, 500, 502, 503, 504),
                  allowed_methods=("GET", "POST"), respect_retry_after_header=True)
    adapter = HTTPAdapter(max_retries=retry, pool_maxsize=16)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    s.headers.update({"User-Agent": UA})
    return s


HTTP = session()
NOTES = {}          # source name -> remark for the Sources tab, this run


# ---------------------------------------------------------------------------
# robots.txt, dead hosts and pacing
# ---------------------------------------------------------------------------
# robots.txt is a site's published rule book for automated readers (RFC 9309).
# Web pages are only read when it allows them. Feeds and documented job-board
# APIs (RSS, Greenhouse, Lever, Ashby, Workable) are published for programs to
# read, so they are fetched with feed=True and robots.txt is not consulted.
# FL_ROBOTS = enforce (default) | report (read anyway, list what would be skipped) | off
class RobotsDisallowed(requests.exceptions.RequestException):
    """The site's robots.txt asks automated tools not to read this page."""


_ROBOTS = {}
_ROBOTS_LOCK = threading.Lock()
ROBOTS_BLOCKED = []
_DEAD_HOSTS = set()
_LAST_HIT = {}
_HOST_LOCKS = {}
_LOCKS_LOCK = threading.Lock()


def robots_mode():
    return os.environ.get("FL_ROBOTS", "enforce").lower()


def robots_allowed(url):
    from urllib import robotparser
    p = urlparse(url)
    root = f"{p.scheme}://{p.netloc}"
    with _ROBOTS_LOCK:
        rp = _ROBOTS.get(root)
    if rp is None:
        rp = robotparser.RobotFileParser()
        try:
            r = HTTP.get(root + "/robots.txt", timeout=(CONNECT_TIMEOUT, 15))
            text = r.text if r.status_code < 400 else ""
            if "html" in (getattr(r, "headers", None) or {}).get("content-type", "").lower():
                text = ""                       # a "page not found" page served as robots.txt
            rp.parse(text.splitlines())
        except requests.exceptions.ConnectTimeout:
            _DEAD_HOSTS.add(p.netloc.lower())
            rp.parse([])
        except Exception:
            rp.parse([])
        with _ROBOTS_LOCK:
            _ROBOTS[root] = rp
    return rp.can_fetch(ROBOTS_TOKEN, url)


def check_robots(url):
    mode = robots_mode()
    if mode == "off" or robots_allowed(url):
        return
    ROBOTS_BLOCKED.append(url)
    if mode == "enforce":
        raise RobotsDisallowed(f"the site's robots.txt asks automated tools not to read {url}")


def reset():
    """Forget robots files, dead hosts and pacing (tests, doctor)."""
    with _ROBOTS_LOCK:
        _ROBOTS.clear()
    ROBOTS_BLOCKED.clear()
    _DEAD_HOSTS.clear()
    _LAST_HIT.clear()


def _pace(host):
    if HOST_GAP <= 0:
        return
    with _LOCKS_LOCK:
        lock = _HOST_LOCKS.setdefault(host, threading.Lock())
    with lock:
        wait = _LAST_HIT.get(host, 0.0) + HOST_GAP - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _LAST_HIT[host] = time.monotonic()


def _timeout(kw):
    t = kw.pop("timeout", TIMEOUT)
    return (min(CONNECT_TIMEOUT, t), t) if isinstance(t, (int, float)) else t


def _finish(r):
    r.raise_for_status()
    # A server that names no charset gets ISO-8859-1 from requests, which turns UTF-8
    # into mojibake ("Itâs"). Let the bytes decide instead.
    ctype = (getattr(r, "headers", None) or {}).get("content-type", "")
    if "charset" not in ctype.lower() and any(t in ctype for t in ("text", "html", "xml")):
        r.encoding = r.apparent_encoding or "utf-8"
    return r


_CHAINS = {}


def _read_certificates(raw):
    """A certificate file as authorities publish them: PEM, plain DER, or a PKCS #7 package of several."""
    from cryptography import x509
    from cryptography.hazmat.primitives.serialization import pkcs7
    if b"-----BEGIN CERTIFICATE" in raw:
        return x509.load_pem_x509_certificates(raw)
    try:
        return [x509.load_der_x509_certificate(raw)]
    except ValueError:
        return pkcs7.load_pem_pkcs7_certificates(raw) if b"-----BEGIN" in raw else pkcs7.load_der_pkcs7_certificates(raw)


def repaired_bundle(host):
    """Some institute servers forget to send their intermediate certificate. Browsers fetch it from the address printed in the
    server's own certificate; so does this. The finished chain must still lead to a trusted root and match the host name,
    otherwise it raises. Returns a CA bundle file for this host."""
    if host not in _CHAINS:
        import ssl
        import tempfile

        import certifi
        from cryptography import x509
        from cryptography.hazmat.primitives.serialization import Encoding
        from cryptography.x509.verification import PolicyBuilder, Store
        name, _, port = host.partition(":")
        leaf = cert = x509.load_pem_x509_certificate(ssl.get_server_certificate((name, int(port or 443)), timeout=CONNECT_TIMEOUT).encode())
        extra, todo = [], [cert]
        while todo and len(extra) < 12:                  # authorities may publish several cross-signed versions: collect them all
            cert = todo.pop(0)
            try:
                aia = cert.extensions.get_extension_for_class(x509.AuthorityInformationAccess).value
            except x509.ExtensionNotFound:
                continue
            for where in [d.access_location.value for d in aia if d.access_method == x509.AuthorityInformationAccessOID.CA_ISSUERS]:
                for c in _read_certificates(HTTP.get(where, timeout=(CONNECT_TIMEOUT, 15)).content):
                    if c.issuer != c.subject and c not in extra:
                        extra.append(c)
                        todo.append(c)
        with open(certifi.where(), "rb") as fh:
            roots = fh.read()
        try:
            PolicyBuilder().store(Store(x509.load_pem_x509_certificates(roots))).build_server_verifier(x509.DNSName(name)).verify(leaf, extra)
        except Exception as e:                           # noqa: BLE001 - name the authorities, so the cause can be read in the log
            raise ValueError(f"{type(e).__name__}; {name} is signed by {leaf.issuer.rfc4514_string()}, valid to {leaf.not_valid_after_utc:%Y-%m-%d}; "
                             f"found {[c.issuer.rfc4514_string() for c in extra]}") from e
        with tempfile.NamedTemporaryFile(suffix=".pem", delete=False) as out:
            out.write(roots + b"\n" + b"".join(c.public_bytes(Encoding.PEM) for c in extra))
        _CHAINS[host] = out.name
    return _CHAINS[host]


def get(url, feed=False, headers=None, **kw):
    """GET with retries, robots.txt and per-host pacing. A 403 is taken as a no: nothing is retried under another name.
    A server that ships an incomplete certificate chain gets the chain completed and verified (repaired_bundle)."""
    timeout = _timeout(kw)
    headers = dict(headers or {})
    host = urlparse(url).netloc.lower()
    if host in _DEAD_HOSTS:
        raise requests.exceptions.ConnectTimeout(f"{host} did not answer earlier in this run")
    if not feed:
        check_robots(url)
    _pace(host)
    try:
        r = HTTP.get(url, headers=headers, timeout=timeout, verify=_CHAINS.get(host, True), **kw)
    except requests.exceptions.ConnectTimeout:
        _DEAD_HOSTS.add(host)
        raise
    except requests.exceptions.SSLError as e:
        try:
            bundle = repaired_bundle(host)
        except Exception as why:                         # noqa: BLE001 - keep the original error, say why the repair failed
            raise requests.exceptions.SSLError(f"certificate not trusted, and its chain could not be completed ({type(why).__name__}: {str(why)[:600]})") from e
        r = HTTP.get(url, headers=headers, timeout=timeout, verify=bundle, **kw)
    return _finish(r)


def post_json(url, payload, feed=False, headers=None, **kw):
    timeout = _timeout(kw)
    host = urlparse(url).netloc.lower()
    if host in _DEAD_HOSTS:
        raise requests.exceptions.ConnectTimeout(f"{host} did not answer earlier in this run")
    if not feed:
        check_robots(url)
    _pace(host)
    h = {"Accept": "application/json", "Content-Type": "application/json", **(headers or {})}
    r = HTTP.post(url, json=payload, headers=h, timeout=timeout, **kw)
    return _finish(r)


# ---------------------------------------------------------------------------
# Text
# ---------------------------------------------------------------------------
def clean(text):
    if text is None:
        return ""
    text = _html.unescape(str(text)).replace("\u00a0", " ").replace("\u200b", "")
    return re.sub(r"\s+", " ", text).strip()


def html_text(markup):
    """Visible text of an HTML fragment, one space between blocks."""
    if not markup:
        return ""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(_html.unescape(markup) if "&lt;" in markup else markup, "html.parser")
    for bad in soup(["script", "style", "noscript"]):
        bad.decompose()
    return clean(soup.get_text(" "))


def truncate(text, n):
    text = clean(text)
    if len(text) <= n:
        return text
    cut = text[:n].rsplit(" ", 1)[0].rstrip(",;:-–")
    return cut + "…"


def fold(text):
    """Lower-case ASCII skeleton for comparisons ("Münster" -> "munster")."""
    t = unicodedata.normalize("NFKD", clean(text)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


_TRACKING = re.compile(r"^(utm_\w+|gh_src|gh_jid|source|src|ref|lever-source|lever-origin|"
                       r"trk|trackingid|refid|mc_cid|mc_eid|fbclid|gclid)$", re.I)


def canonical_url(url):
    if not url:
        return ""
    p = urlparse(url.strip())
    query = urlencode([(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
                       if not _TRACKING.match(k)])
    path = re.sub(r"/+$", "", p.path) or "/"
    return urlunparse(((p.scheme or "https").lower(), p.netloc.lower().removeprefix("www."),
                       path, "", query, ""))


def job_id(url, title="", org=""):
    key = canonical_url(url) or (fold(title) + "|" + fold(org))
    return hashlib.sha1(key.encode()).hexdigest()[:12]


def text_hash(*parts):
    return hashlib.sha1("\n".join(p or "" for p in parts).encode()).hexdigest()[:12]


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------
def today():
    """Today's date; FL_TODAY=YYYY-MM-DD pins it (tests, reproducible runs)."""
    pinned = os.environ.get("FL_TODAY")
    return dt.date.fromisoformat(pinned) if pinned else dt.date.today()


_MON = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_MONTH = (r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
          r"sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?")
_DATE_RES = [
    ("ymd", re.compile(r"\b(20\d\d)[-/](\d{1,2})[-/](\d{1,2})(?!\d)")),  # 2026-11-05T10:00, 2026/11/05 (AAS)
    ("dmy_num", re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](20\d\d)\b")),
    ("dmy_txt", re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s*(?:of\s+)?" + _MONTH + r",?\s+(20\d\d)\b", re.I)),
    ("mdy_txt", re.compile(r"\b" + _MONTH + r"\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d\d)\b", re.I)),
]


def _mk(y, m, d):
    try:
        return dt.date(int(y), int(m), int(d))
    except ValueError:
        return None


def find_dates(text, dayfirst=True):
    """All dates in `text`, as (position, date), in reading order."""
    out = []
    for kind, rx in _DATE_RES:
        for m in rx.finditer(text or ""):
            g = m.groups()
            if kind == "ymd":
                d = _mk(g[0], g[1], g[2])
            elif kind == "dmy_num":
                a, b, y = int(g[0]), int(g[1]), g[2]
                d = _mk(y, b, a) if (dayfirst or b > 12) and a <= 31 else _mk(y, a, b)
                if d is None:
                    d = _mk(y, a, b)
            elif kind == "dmy_txt":
                d = _mk(g[2], _MON[g[1].lower()[:3]], g[0])
            else:
                d = _mk(g[2], _MON[g[0].lower()[:3]], g[1])
            if d:
                out.append((m.start(), d))
    out.sort(key=lambda x: x[0])
    # the same date found by two patterns at overlapping positions counts once
    dedup, last = [], None
    for pos, d in out:
        if last and abs(pos - last[0]) < 4 and d == last[1]:
            continue
        dedup.append((pos, d))
        last = (pos, d)
    return dedup


def parse_date(value, dayfirst=True):
    """ISO date string from a date-like value (str, struct_time, epoch ms, datetime)."""
    if value in (None, ""):
        return None
    if isinstance(value, dt.datetime):
        return value.date().isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, time.struct_time):
        return dt.date(value.tm_year, value.tm_mon, value.tm_mday).isoformat()
    if isinstance(value, (int, float)):
        secs = value / 1000 if value > 1e11 else value
        return dt.datetime.fromtimestamp(secs, dt.timezone.utc).date().isoformat()
    s = clean(value)
    found = find_dates(s, dayfirst)
    if found:
        return found[0][1].isoformat()
    if len(s) <= 40:
        try:   # an ISO-like "2026-11-05..." is always year-month-day, whatever the source's habit
            return dateparser.parse(s, dayfirst=dayfirst and not re.match(r"\d{4}-", s), fuzzy=True).date().isoformat()
        except (ValueError, OverflowError, TypeError):
            return None
    return None


DEADLINE_CUE = re.compile(
    r"(application deadline|abstract (?:submission )?deadline|deadline for abstracts?|abstracts? due|registration (?:deadline|closes)|closing date|clos(?:es|ing)(?: on)?|deadline(?: for applications?)?|"
    r"last date(?: (?:of|for) (?:receipt|submission|application)s?)?|apply (?:by|before|until|no later than)|"
    r"applications? (?:will be )?(?:accepted|received|considered) (?:until|till|by|before)|"
    r"due (?:by|date)|bewerbungsfrist|date limite|walk-?in(?:[- ]interview)?(?: (?:on|date))?|"
    r"expires?(?: on)?|valid (?:until|through))", re.I)


def deadline_from_text(text, dayfirst=True, horizon_days=550):
    """The date that follows a deadline cue ("Last date: 15.12.2026"), if it is not in
    the past and not absurdly far away."""
    text = text or ""
    t0 = today()
    for cue in DEADLINE_CUE.finditer(text):
        window = text[cue.end(): cue.end() + 90]
        for _, d in find_dates(window, dayfirst):
            if t0 - dt.timedelta(days=1) <= d <= t0 + dt.timedelta(days=horizon_days):
                return d.isoformat()
            break
    return None


def days_until(iso_date):
    if not iso_date:
        return None
    return (dt.date.fromisoformat(iso_date) - today()).days


# ---------------------------------------------------------------------------
# Event dates and calendars (from Event Horizon 2.0, where they run every day)
# ---------------------------------------------------------------------------
JUNK_TITLE = re.compile(
    r"^\W*$|^\W*(?:tba|tbd|tbc|vacant|none|n/?a|no (?:seminar|talk|session)s?|seminars?|talks?|colloquium|"
    r"meetings?|holiday|closed|to be (?:announced|confirmed))\W*$|[:,\-–—]\s*(?:tba|tbd|tbc)\s*$|"
    r"\bcancel+ed\b|\bpostponed\b|\bexams?\b", re.I)


MONTHS = ("jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec|january|"
          "february|march|april|june|july|august|september|october|"
          "november|december")
_M = rf"(?:{MONTHS})\.?"
_SEP = r"\s*(?:-|–|—|to|until|till)\s*"
_WD = r"(?:(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*,?\s+)?"   # optional weekday

# Ordered from most to least specific. Each yields (start_text, end_text).
_RANGE_PATTERNS = [
    # 06 July 2026 to 10 July 2026 / 30 Nov 2026 - 4 Dec 2026
    re.compile(rf"(\d{{1,2}},?\s+{_M},?\s+\d{{4}}){_SEP}{_WD}(\d{{1,2}},?\s+{_M},?\s+\d{{4}})", re.I),
    # November 30, 2025 - December 7, 2025
    re.compile(rf"({_M}\s+\d{{1,2}},?\s+\d{{4}}){_SEP}({_M}\s+\d{{1,2}},?\s+\d{{4}})", re.I),
    # 30 Nov - 4 Dec 2026 / 30 Nov - 4 Dec, 2026
    re.compile(rf"(\d{{1,2}}\s+{_M}){_SEP}(\d{{1,2}}\s+{_M},?\s+(\d{{4}}))", re.I),
    # November 30 - December 7, 2025
    re.compile(rf"({_M}\s+\d{{1,2}}){_SEP}({_M}\s+\d{{1,2}},?\s+(\d{{4}}))", re.I),
    # 7-11 September 2026 / 7 – 11 Sep 2026 / 13 – 17 December, 2025
    re.compile(rf"(\d{{1,2}}){_SEP}(\d{{1,2}})\s+({_M}),?\s+(\d{{4}})", re.I),
    # September 7-11, 2026
    re.compile(rf"({_M})\s+(\d{{1,2}}){_SEP}(\d{{1,2}}),?\s+(\d{{4}})", re.I),
    # ISO range 2026-09-07 to 2026-09-11
    re.compile(rf"(\d{{4}}-\d{{2}}-\d{{2}}){_SEP}(\d{{4}}-\d{{2}}-\d{{2}})"),
    # Indian numeric, day first: 01/02/2027 - 05/02/2027 (also "01/02/2027 05/02/2027"
    # when a table puts start and end in adjacent cells)
    re.compile(r"\b(\d{1,2}[/.]\d{1,2}[/.]\d{4})(?:\s*(?:-|–|—|to|until|till)\s*|\s+)"
               r"(\d{1,2}[/.]\d{1,2}[/.]\d{4})\b"),
    # 12 Feb - Feb 16 2027 (IIT BHU: day-month, then month-day)
    re.compile(rf"(\d{{1,2}}\s+{_M}){_SEP}({_M}\s+\d{{1,2}},?\s+(\d{{4}}))", re.I),
]
_SINGLE_PATTERNS = [
    re.compile(r"(\d{4}-\d{2}-\d{2})"),
    re.compile(r"\b(\d{1,2}[/.]\d{1,2}[/.]\d{4})\b"),
    re.compile(rf"(\d{{1,2}}(?:st|nd|rd|th)?,?\s+{_M},?\s+\d{{4}})", re.I),
    re.compile(rf"({_M}\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+\d{{4}})", re.I),
]


def iso(value, dayfirst=True):
    """Best-effort 'YYYY-MM-DD' or None. Never invents a year."""
    if value is None or value == "":
        return None
    if isinstance(value, dt.datetime):
        return value.date().isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, dict):  # Indico {"date": ..., "time": ...}
        value = value.get("date") or ""
    s = clean(value)
    m = re.match(r"^(\d{4})(\d{2})(\d{2})(?:T|$)", s)  # iCal 20261012 / 20261012T...
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    if not re.search(r"\d{4}", s):
        return None
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)            # ISO: never reinterpret
    if m:
        try:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
        except ValueError:
            return None
    s = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", s)
    # Parse twice with different defaults: if the results differ, the text was
    # missing a day or month and dateutil silently filled it in -> reject.
    try:
        a = dateparser.parse(s, fuzzy=True, dayfirst=dayfirst,
                             default=dt.datetime(2000, 1, 1))
        b = dateparser.parse(s, fuzzy=True, dayfirst=dayfirst,
                             default=dt.datetime(2001, 2, 2))
    except (ValueError, OverflowError, TypeError):
        return None
    if (a.month, a.day) != (b.month, b.day) or a.year != b.year:
        return None
    return a.date().isoformat()


def _dmy(s):
    """'01/02/2027' -> '2027-02-01' (Indian convention: day first). Rejects
    impossible dates instead of guessing."""
    m = re.fullmatch(r"(\d{1,2})[/.](\d{1,2})[/.](\d{4})", s.strip())
    if not m:
        return None
    try:
        return dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
    except ValueError:
        return None


_YMD_WORDS = re.compile(rf"\b(20\d\d)\s+({_M})\s+(\d{{1,2}}){_SEP}(?:({_M})\s+)?(\d{{1,2}})\b", re.I)


def parse_date_range(text):
    """Find the first date or date range in free text -> (start, end)."""
    if not text:
        return None, None
    t = clean(text).replace("\u2009", " ")
    t = re.sub(r"\b(20\d\d)/(\d\d)/(\d\d)\b", r"\1-\2-\3", t)
    m = _YMD_WORDS.search(t)
    if m:
        y, m1, d1, m2, d2 = m.groups()
        a, b = iso(f"{d1} {m1} {y}"), iso(f"{d2} {m2 or m1} {y}")
        if a and b and b < a:
            b = iso(f"{d2} {m2 or m1} {int(y) + 1}")
        if a:
            return a, b or a
    # "8th - 10th December 2026" -> "8 - 10 December 2026", so day ranges written
    # with ordinals are read as ranges, not just their last day
    t = re.sub(r"\b(\d{1,2})(?:st|nd|rd|th)\b", r"\1", t)
    t = t.replace("|", " ")                     # "12 Feb - Feb 16 | 2027"
    for i, pat in enumerate(_RANGE_PATTERNS):
        m = pat.search(t)
        if not m:
            continue
        g = m.groups()
        if i in (0, 1, 6):
            a, b = iso(g[0]), iso(g[1])
        elif i == 7:
            a, b = _dmy(g[0]), _dmy(g[1])
        elif i in (2, 3, 8):
            a, b = iso(f"{g[0]} {g[2]}"), iso(g[1])
        elif i == 4:
            a, b = iso(f"{g[0]} {g[2]} {g[3]}"), iso(f"{g[1]} {g[2]} {g[3]}")
        else:
            a, b = iso(f"{g[1]} {g[0]} {g[3]}"), iso(f"{g[2]} {g[0]} {g[3]}")
        if a and b and b < a:  # "Dec 28 - Jan 3, 2027": start is previous year
            try:
                a = (dt.date.fromisoformat(a).replace(year=int(b[:4]) - 1)).isoformat()
            except ValueError:
                pass
        if a:
            return a, b or a
    for pat in _SINGLE_PATTERNS:
        m = pat.search(t)
        if m:
            d = _dmy(m.group(1)) if re.fullmatch(r"\d{1,2}[/.]\d{1,2}[/.]\d{4}", m.group(1)) \
                else iso(m.group(1))
            if d:
                return d, d
    return None, None


# ---------------------------------------------------------------------------
# iCal (RFC 5545) — small tolerant reader, enough for public calendars
# ---------------------------------------------------------------------------
def parse_ics(text):
    lines = []
    for raw in text.splitlines():
        if raw[:1] in (" ", "\t") and lines:
            lines[-1] += raw[1:]
        else:
            lines.append(raw.rstrip("\r"))
    events, ev = [], None
    for ln in lines:
        if ln == "BEGIN:VEVENT":
            ev = {}
        elif ln == "END:VEVENT" and ev is not None:
            events.append(ev)
            ev = None
        elif ev is not None and ":" in ln:
            key, val = ln.split(":", 1)
            key = key.split(";")[0].upper()
            val = (val.replace("\\,", ",").replace("\\;", ";")
                      .replace("\\n", "\n").replace("\\N", "\n").strip())
            ev[key] = val
    return events


def ics_end_date(start, dtend_raw, all_day):
    """iCal all-day DTEND is exclusive; convert to inclusive end."""
    end = iso(dtend_raw) if dtend_raw else None
    if end and all_day and start and end > start:
        end = (dt.date.fromisoformat(end) - dt.timedelta(days=1)).isoformat()
    return end or start


def first_url(text):
    m = re.search(r"https?://[^\s<>\"')]+", text or "")
    return m.group(0).rstrip(".,;") if m else None

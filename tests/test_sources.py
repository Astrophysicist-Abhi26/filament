import scrape as S
from events import KINDS, run
from sources_feeds import fetch_rss
from sources_manual import fetch_issues, parse_issue_form
from sources_web import fetch_aas, fetch_ajo, fetch_asi, fetch_euraxess, fetch_inspire_jobs, fetch_listing


def test_aas_job_register(fake_http):
    jobs = fetch_aas({"name": "AAS", "url": "https://aas.org/jobregister"})
    j = next(x for x in jobs if x["title"].startswith("Postdoctoral Associate – Observations"))
    assert (j["url"], j["org"], j["posted"], j["deadline"]) == ("https://aas.org/jobregister/ad/ad2973be", "University of Arkansas", "2026-12-01", "2027-01-16")
    assert j["location"] == "Fayetteville, AR United States" and j["hints"]["kind"] == "postdoc"
    kinds = {x["title"]: x["hints"].get("kind") for x in jobs}
    assert kinds["Summer Student Programme"] == "visit" and kinds["Staff Scientist (NED)"] == "scientist"
    assert kinds["Professorship (W3) for High Energy Astrophysics"] == "faculty"


def test_inspire_jobs(fake_http):
    jobs = fetch_inspire_jobs({"name": "INSPIRE"})
    j = jobs[0]
    assert j["org"] == "Kyoto University" and j["deadline"] == "2026-12-23" and j["hints"] == {"kind": "postdoc", "region": "asia-pacific"}
    assert j["url"] == "https://inspirehep.net/jobs/3221095"


def test_hyperspace_feed(fake_http):
    jobs = fetch_rss({"name": "H", "parser": "hyperspace", "url": "https://hyperspace.uni-frankfurt.de/category/jobs/feed/"})
    assert jobs[1]["location"] == "Warsaw, Poland" and jobs[0]["posted"] == "2026-12-22"
    assert [j["deadline"] for j in jobs[2:4]] == ["2027-01-20", "2027-01-08"]


def test_academicjobsonline(fake_http):
    jobs = fetch_ajo({"name": "AJO", "url": "https://academicjobsonline.org/ajo/Astronomy%20and%20Astrophysics"})
    assert [(j["title"], j["deadline"]) for j in jobs][:2] == [("MKI X-Ray Detector Lab Postdoctoral Associate", None),
                                                              ("Postdoctoral position in Theoretical Nuclear and Particle Astrophysics", "2027-02-01")]
    assert "MIT Kavli Institute" in jobs[0]["org"] and "link" not in jobs[0]["org"]


def test_euraxess_and_its_broken_filter(fake_http):
    import common as C
    C.NOTES.clear()
    jobs = fetch_euraxess({"name": "EU", "urls": ["https://euraxess.ec.europa.eu/jobs/search?f%5B0%5D=job_research_field%3A34"], "max_pages": 3})
    assert len(jobs) == 2 and jobs[0]["deadline"] == "2027-01-31" and "Italy" in jobs[0]["location"]
    assert "6959 results" in C.NOTES["EU"]


def test_indian_notice_page(fake_http):
    src = next(s for s in S.load_yaml("institutes.yaml")["sources"] if s["name"].startswith("IUCAA"))
    jobs = fetch_listing(src)
    assert [(j["title"], j["deadline"]) for j in jobs] == [("Scientific Trainee, AstroSat Project", "2027-01-24")]   # office posts and old notices are gone


def test_heasarc_meetings(fake_http):
    evs = run({"name": "HEASARC", "kind": "heasarc", "url": "https://heasarc.gsfc.nasa.gov/docs/heasarc/meetings.html", "declared": ["astrophysics"]})
    assert len(evs) == 19
    x = next(e for e in evs if e["title"].startswith("XPOCO"))
    assert (x["title"], x["start_date"], x["end_date"], x["location"]) == ("XPOCO: X-ray Polarization Of Compact Objects", "2027-01-11", "2027-01-15", "Pune, India")
    assert next(e for e in evs if "Navigating" in e["title"])["end_date"] == "2027-07-02"


def test_issues_become_openings_or_events(fake_http):
    jobs = fetch_issues()
    assert len(jobs) == 1 and jobs[0]["pinned"] and jobs[0]["hints"]["kind"] == "visit" and jobs[0]["deadline"] == "2027-02-28"
    evs = KINDS["issues"]({"name": "Events added by you"})
    assert len(evs) == 1 and (evs[0]["start_date"], evs[0]["end_date"]) == ("2027-09-06", "2027-09-10")
    assert parse_issue_form("### Notes\n\n_No response_\n\n### Location\n\nPune") == {"location": "Pune"}


def test_calendars():
    from events import _ics
    ics = "BEGIN:VEVENT\r\nSUMMARY:Colloquium: gas in clusters\r\nDTSTART;VALUE=DATE:20270105\r\nDTEND;VALUE=DATE:20270106\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nSUMMARY:Old talk\r\nDTSTART:20260105T100000Z\r\nEND:VEVENT\r\n"
    out = _ics({"name": "x", "page": "https://example.org"}, ics)
    assert [(e["title"], e["start_date"], e["end_date"]) for e in out] == [("Colloquium: gas in clusters", "2027-01-05", "2027-01-05")]


def test_asi_job_register(fake_http):
    jobs = fetch_asi({"name": "ASI", "url": "https://astron-soc.in/list-of-jobs"})
    j = jobs[0]
    assert len(jobs) == 6 and (j["url"], j["org"], j["deadline"]) == ("https://astron-soc.in/jobdetails/139", "ARIES", "2027-01-12")
    assert jobs[4]["deadline"] is None and jobs[4]["hints"]["kind"] == "postdoc"


def test_prl_keeps_recent_notices_only(fake_http):
    cfg = {"name": "PRL", "url": "https://www.prl.res.in/prl-eng/advertisement", "href_filter": "websitedocs/", "url_date_days": 60, "exclude": "medical"}
    jobs = fetch_listing(cfg)
    assert [j["url"].rsplit("/", 1)[1] for j in jobs] == ["JRF_USO.pdf"]


def test_ncra_between_rounds_is_empty(fake_http, monkeypatch):
    cfg = {"name": "NCRA", "url": "https://www.ncra.tifr.res.in/jobs/academic/pdf", "href_filter": "/opportunities/", "page_deadline": True}
    assert fetch_listing(cfg) == []
    monkeypatch.setenv("FL_TODAY", "2026-10-01")
    assert [(j["title"], j["deadline"]) for j in fetch_listing(cfg)] == [("Open Post-Doctoral Fellowships", "2026-10-31")]

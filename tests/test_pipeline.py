import json

import common as C
import events as EV
import offline
import scrape as S


def run(tmp_path, monkeypatch, name="jobs.json"):
    monkeypatch.setattr(C, "HTTP", C.HTTP)
    monkeypatch.setattr(C, "HOST_GAP", 0)
    out = tmp_path / name
    assert S.main(["--offline", "--out", str(out), "--notify", str(tmp_path / "notify"), "--workers", "4"]) == 0
    return out, json.loads(out.read_text())


def test_offline_run_builds_the_site_data(tmp_path, monkeypatch):
    _, d = run(tmp_path, monkeypatch)
    titles = [j["title"] for j in d["jobs"]]
    assert d["sample"] is True and d["profiles"]["default"] == "riya" and d["programmes"]
    assert titles[0] == "Postdoctoral Associate – Observations of Galaxy Clusters"
    assert not any(j["kind"] in ("phd", "faculty") for j in d["jobs"])
    for gone in ("PhD positions at the University of Amsterdam", "Research fellowship in health economics", "Software Engineer, Infrastructure", "2027 Clay Postdoctoral Fellowship",
                 "Director of High Energy Physics Division, Argonne National Laboratory", "Tenure-Track Faculty Positions"):
        assert gone not in titles, gone
    nordita = [j for j in d["jobs"] if "primordial magnetic field" in j["title"]]
    assert len(nordita) == 1 and len(nordita[0]["sources"]) == 2                 # AAS and INSPIRE carry the same post
    assert len(d["health"]) == len(S.build_sources())
    assert (tmp_path / "notify" / "digest.md").read_text().startswith("### ")
    xr = [e for e in d["events"] if "XRISM 2027" in e["title"]]
    assert len(xr) == 1 and xr[0]["pinned"] and xr[0]["deadline"] == "2027-02-05" and len(xr[0]["sources"]) == 2
    assert [e["start"] for e in d["events"]] == sorted(e["start"] for e in d["events"])


def test_a_broken_source_keeps_its_entries(tmp_path, monkeypatch):
    out, d = run(tmp_path, monkeypatch)
    d["sample"] = False
    e0 = next(e for e in d["events"] if e["title"].startswith("XPOCO"))
    e0["first_seen"] = "2026-12-01"
    out.write_text(json.dumps(d))
    monkeypatch.setattr(offline, "ROUTES", [("GET", r"heasarc|aas\.org/jobregister$", "missing.html")] + offline.ROUTES)
    _, d2 = run(tmp_path, monkeypatch)
    h = {x["name"]: x for x in d2["health"]}
    assert h["HEASARC high-energy meetings"]["status"] == "error" and h["HEASARC high-energy meetings"]["carried"] > 10
    assert h["AAS Job Register"]["carried"] > 30
    e = next(e for e in d2["events"] if e["title"].startswith("XPOCO"))
    assert e["carried"] and e["first_seen"] == "2026-12-01" and "xray.data" in e["topics"]
    assert any(j["title"].startswith("Postdoctoral Position in Galactic Dynamics") and j["carried"] for j in d2["jobs"])


def test_same_meeting_from_two_calendars():
    a = {"title": "XRISM 2027: 2nd International Conference", "url": "https://a.org/x", "start_date": "2027-06-01", "end_date": "2027-06-04", "source": "A"}
    b = {**a, "title": "The 2nd XRISM International Conference 2027", "url": "https://b.org/y", "source": "B"}
    c = {**a, "title": "Stellar winds 2027", "url": "https://c.org/z", "source": "C"}
    assert EV.same(a, b) and not EV.same(a, c)
    assert len(EV.dedupe([dict(a), dict(b), dict(c)])) == 2


def test_a_stuck_source_does_not_hold_up_the_run():
    import time
    slow = S.Source("Slow", lambda c: time.sleep(5), {}, "x", "rss")
    fast = S.Source("Fast", lambda c: [{"title": "a"}], {}, "x", "rss")
    t0 = time.monotonic()
    raw, evs, health = S.run_sources([slow, fast], [], workers=2, deadline_s=0.6)
    assert time.monotonic() - t0 < 3 and len(raw) == 1 and [h["status"] for h in health] == ["error", "ok"]

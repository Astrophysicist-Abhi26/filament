import pytest

import common as C


def test_dates():
    assert C.parse_date_range("Meeting Dates: 2027 Jan 11 - 15") == ("2027-01-11", "2027-01-15")
    assert C.parse_date_range("2027 Jun 28 - Jul 02") == ("2027-06-28", "2027-07-02")
    assert C.parse_date_range("29 March to 9 April 2027") == ("2027-03-29", "2027-04-09")
    assert C.parse_date("2026/12/22") == "2026-12-22"


def test_deadlines_in_text():
    assert C.deadline_from_text("Abstract deadline: 5 February 2027") == "2027-02-05"
    assert C.deadline_from_text("Last date: 24/01/2027") == "2027-01-24"
    assert C.deadline_from_text("Deadline: 24/01/2024") is None                 # long gone


def test_robots_txt_is_respected(monkeypatch):
    class R:
        status_code, headers = 200, {"content-type": "text/plain"}
        text = "User-agent: *\nDisallow: /private"
    monkeypatch.setenv("FL_ROBOTS", "enforce")
    monkeypatch.setattr(C, "HTTP", type("H", (), {"get": staticmethod(lambda *a, **k: R())}))
    C.reset()
    assert C.robots_allowed("https://x.org/open") and not C.robots_allowed("https://x.org/private/page")
    with pytest.raises(C.RobotsDisallowed):
        C.check_robots("https://x.org/private/page")
    C.reset()

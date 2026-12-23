import json
import os
import shutil
import subprocess

import pytest

import profiles as P
import taxonomy as T
from classify import ALL_KINDS, LEVELS, SECTORS, VISA, WORKS, classify, classify_event
from geo import REGIONS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def items():
    base = [("Postdoc in X-ray observations of galaxy clusters", "XMM-Newton and Chandra spectra of the intracluster medium", "University of Leiden", "Leiden, Netherlands", {}),
            ("Visiting PhD student, cluster mergers", "A stay of 4 months; galaxy clusters; PhD students welcome", "INAF", "Bologna, Italy", {}),
            ("Postdoc in exoplanet atmospheres", "JWST", "X", "Tucson, AZ", {}), ("Senior postdoc in galaxy evolution", "We are unable to sponsor visas.", "Y", "London, UK", {}),
            ("Postdoctoral Fellow in Machine Learning for Astronomical Discovery", "", "UWC", "Cape Town, South Africa", {})]
    out = [classify({"title": t, "description": d, "org": o, "location": loc, "hints": h}) for t, d, o, loc, h in base]
    out[0]["cv"] = 0.62
    out[4]["pinned"] = True
    out.append(classify_event({"title": "School on X-ray spectroscopy", "start_date": "2027-05-01", "end_date": "2027-05-05", "location": "Pune, India"}))
    out[5]["cv"] = 0.3
    return out


def test_rankings_do_what_they_say():
    _, pr = P.load()
    j = items()
    s = {pid: [P.score(x, p)[0] for x in j] for pid, p in pr.items()}
    assert s["riya"][0] > 80 and s["riya"][0] > s["riya"][3] > s["riya"][2]
    assert s["during-phd"][1] > s["during-phd"][0] and s["during-phd"][5] > s["during-phd"][0]      # a visit and a school beat a postdoc
    assert s["postdoc"][0] > s["postdoc"][1]
    assert s["clusters-only"][2] < 40 < s["clusters-only"][0]
    assert max(s["ai-ml"]) == s["ai-ml"][4]


def test_browser_and_python_scores_agree():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    _, pr = P.load()
    j = items()
    ctx = {"taxonomy": {"fields": T.FIELDS, "subfields": {k: {"label": v[0], "field": T.field_of(k)} for k, v in T.SUBFIELDS.items()}},
           "labels": {"kinds": ALL_KINDS, "sectors": SECTORS, "works": WORKS, "visa": VISA, "levels": LEVELS, "regions": REGIONS}, "soft_cap": P.SOFT_CAP, "pin_floor": P.PIN_FLOOR}
    script = ("const S=require(%s);const d=JSON.parse(require('fs').readFileSync(0,'utf8'));const c=S.makeContext(d.ctx);"
              "console.log(JSON.stringify(d.p.map(p=>d.j.map(j=>S.scoreJob(j,p,c)))));" % json.dumps(os.path.join(ROOT, "docs", "score.js")))
    out = subprocess.run([node, "-e", script], input=json.dumps({"j": j, "p": list(pr.values()), "ctx": ctx}), capture_output=True, text=True, check=True)
    for p, row in zip(pr.values(), json.loads(out.stdout)):
        for x, r in zip(j, row):
            score, why = P.score(x, p)
            assert r["score"] == score and [[a, round(b, 9)] for a, b in r["reasons"]] == [[a, round(b, 9)] for a, b in why], (p["id"], x["title"])

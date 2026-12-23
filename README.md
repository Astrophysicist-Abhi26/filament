# Filament

Postdocs, short research visits, events and AI openings for Riya, who studies X-ray emission from galaxy clusters.

Galaxy clusters grow where cosmic filaments meet, fed by whatever flows in along them. This site does the same with
opportunities: every morning a GitHub Action reads 46 public sources, keeps the astronomy, ranks it for her and publishes the page.

| Tab | What it shows |
|---|---|
| **Postdocs** | Postdocs, prize fellowships and scientist posts, worldwide |
| **Visits & projects** | Stays of a few weeks to a year, internships, traineeships, project posts, and the visiting programmes that never reach job boards |
| **Events** | Conferences, workshops, schools, long programmes and seminars on a timeline, with abstract deadlines |
| **AI & ML** | Machine learning for astronomy, AI-lab research programmes, AI schools |
| **Programmes** | Standing fellowships during and after the PhD, and travel money |
| **My tracker** | Her applications, notes and documents, with calendar export. Stays on her device |
| **Search elsewhere** | Ready-made LinkedIn, Google, Bluesky and arXiv searches |
| **Sources** | The health of every source |

No field is hidden. Clusters and X-ray lead the ranking, then galaxy dynamics, galactic centres, AGN, radio and cosmology. The *Rank for*
menu switches to "During the PhD", "Postdocs first", "Strictly clusters and X-ray", "AI and machine learning" or "Explore all of astronomy".
Every card says why it scored what it did. PhD-entry and faculty posts are dropped (`scraper/site.yaml`).

## Change it

| To change | Edit |
|---|---|
| name, avatar on or off, dropped position types | `scraper/site.yaml` |
| how things are ranked | `scraper/profiles.yaml`, or live in the site's **Tune** panel |
| her research description | `scraper/cv/riya.txt` (replace it with her real summary for better matches) |
| visiting programmes and fellowships | `scraper/programmes.yaml` |
| job boards, institutes, AI labs | `scraper/sources.yaml`, `institutes.yaml`, `companies.yaml` |
| event calendars, meetings added by hand | `scraper/events.yaml` |
| topics and their keywords | `scraper/taxonomy.py` |
| the cartoon avatar, the icon | `tools/make_avatar.py`, `tools/make_art.py` |
| the one-liners in her speech bubble | `QUIPS` in `docs/sky.js` |

## Run it locally

```bash
pip install -r requirements.txt pytest
python scraper/scrape.py                       # live run, about 10 minutes
python -m http.server 8000 -d docs             # then open http://localhost:8000
python -m pytest -q tests                      # offline tests
python scraper/doctor.py --only HEASARC        # test one source against the live site
```

First-time setup: [RUNBOOK.md](RUNBOOK.md). All sources: [SOURCES.md](SOURCES.md). Plain Python and plain JavaScript, no database, no build step.
Web pages are read only where robots.txt allows it, a refusal is taken as a no, and boards whose terms forbid copying (AAS, LinkedIn, X) are only linked. The event readers come from Event Horizon 2.0, the job pipeline from Chrysalis.

The spectrum at the bottom of the page is a schematic simulation (a 6 keV continuum, the Fe XXV and Fe XXVI lines, Gaussian detector
resolution), not real data.

"""
Turns one raw posting into the features the site filters and ranks on.

  topics     sub-field ids from taxonomy.py
  kind       postdoc | fellowship | visit | project | scientist | other | phd | faculty
             (PhD and faculty posts are recognised so that the pipeline can drop them, see site.yaml)
  now        True when a current PhD student can take it up (visits, internships, "PhD students welcome")
  months     length of the stay or contract in months, when the text says
  juniors    True when only BSc/MSc students may apply
  sector     academic | agency | industry | ai
  work       data | theory | instrument | ml | unknown
  level      junior | mid | senior
  needs_phd  True when a doctorate is asked for
  visa       sponsors | no-sponsorship | unknown
  relevant   False for off-topic or non-research posts

Events (events.py) use the same topics, regions and scoring, with their own kinds (EVENT_KINDS).
Everything is keyword based and explainable: every card on the site says why it scored what it did.
"""

import os
import re

import yaml

import taxonomy as T
from geo import COUNTRIES, locate

KINDS = {"postdoc": "Postdoc", "fellowship": "Fellowship / funding", "visit": "Visit, internship or traineeship",
         "project": "Project / research-assistant post", "scientist": "Scientist / support astronomer", "other": "Other research post",
         "phd": "PhD position", "faculty": "Faculty / group leader"}
EVENT_KINDS = {"conference": "Conference", "workshop": "Workshop", "school": "School", "talk": "Seminar / talk", "programme": "Long programme"}
ALL_KINDS = {**KINDS, **EVENT_KINDS}
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "site.yaml"), encoding="utf-8") as _f:
    SITE = yaml.safe_load(_f)
DROP_KINDS = set(SITE.get("drop_kinds") or [])
SECTORS = {"academic": "Universities & institutes", "agency": "Space agencies & observatories", "industry": "Industry", "ai": "AI labs"}
WORKS = {"data": "Observations & data", "theory": "Theory & simulations", "instrument": "Instruments", "ml": "Machine learning", "unknown": "Not stated"}
VISA = {"sponsors": "Visa support mentioned", "no-sponsorship": "No visa sponsorship", "unknown": "Not stated"}
LEVELS = {"junior": "Junior", "mid": "Mid-level", "senior": "Senior"}


def _rx(*parts, flags=re.I):
    return re.compile("|".join(parts), flags)


# ── what kind of position ──────────────────────────────────────────────────
POSTDOC = _rx(r"\bpost-?\s?docs?\b", r"\bpost-?\s?doctoral\b", r"\bpostdoktor\w*", r"\bpostdoctorant\w*", r"\bresearch fellows?(hips?)?\b(?! ?\(?(JRF|SRF))",
              r"\bprize fellow(ship)?\b", r"\bwissenschaftliche[rn]? mitarbeiter\w*", r"\bassegn\w+ di ricerca\b")
VISIT = _rx(r"\bintern(ship)?s?\b", r"\btrainee(ship)?s?\b", r"\bvisiting (phd |graduate |doctoral |pre-?doctoral |early[- ]career )?(student|scientist|researcher|scholar|fellow|programme|program)\w*",
            r"\bvisitors?('s?)?( programme| program)?\b", r"\bpre-?doctoral (fellow|program|researcher|position)\w*", r"\bstudentship programme\b", r"\bESO studentship\b",
            r"\bsummer (student|research|program|school of research)\w*", r"\bresidenc(y|ies)\b", r"\bshort[- ]term (visit|scholar|grant|fellow|research)\w*",
            r"\bsecondment\b", r"\bresearch (stay|visit)s?\b", r"\bexchange (programme|program|student)\w*")
PHD_TITLE = _rx(r"\bph\.?\s?d\.?\s*(student|candidate|position|studentship|scholarship|opportunit|project|programme|program|researcher|fellow(ship)?)\w*\b",
                r"\bdoctoral (candidate|student|researcher|position|scholarship|programme|fellowship)s?\b", r"\bstudentships?\b", r"\b(doktorand|doctorant|promovend)\w*",
                r"^ph\.?\s?d\.?\b", r"\bph\.?\s?d\.? (in|on)\b", r"^master'?s? (in|of)\b")
PROJECT = _rx(r"\bJRF\b|\bjunior research fellow", r"\bSRF\b|\bsenior research fellow", r"\bproject (associate|assistant|fellow|engineer|staff|student|trainee)\b",
              r"\bresearch assistants?\b", r"\bscientific (trainee|assistant)\b", r"\bpipeline operator\b", r"\bdata analyst\b", r"\bpre-?doctoral\b")
FACULTY = _rx(r"\bprofessor(ship)?s?\b", r"\blecturer\b", r"\btenure\w*\b", r"\bgroup leaders?\b", r"\bprincipal investigator\b", r"\bfaculty\b", r"\bprofessur\b",
              r"\binstructor\b", r"\bdepartment head\b|\bhead of\b|\bchair\b|\bdirector\b|\bchief\b|\bdean\b|\bmanager\b", r"\bacademic position\b")
FELLOWSHIP = _rx(r"\bfellowships?\b", r"\bfellows (program|programme)\b", r"\bcall for (applications|proposals|nominations)\b", r"\bgrants?\b", r"\bscholarships?\b")
SCIENTIST = _rx(r"\bscientists?\b", r"\bastronomers?\b", r"\bastrophysicists?\b", r"\bresearchers?\b", r"\bscience (associate|officer)\b", r"\bresearch (officer|engineer)\b",
                r"\bmember of (technical|scientific) staff\b")
RESEARCH_ASSOCIATE = _rx(r"\bresearch associates?\b", r"\bproject scientists?\b", r"\bproject researchers?\b")
JUNIORS = _rx(r"\bundergraduates?\b", r"\bbachelor'?s?\b.{0,25}\bmaster'?s?\b.{0,20}\bstudents\b")
JUNIORS_ONLY = _rx(r"(ph\.?\s?d|doctoral) (students?|candidates?|programs?)[^.]{0,60}\b(not|n't|cannot)\b[^.]{0,20}\b(eligible|elligible|apply)",
                   r"\bnot (open|available) to ph\.?\s?d\b", r"\bcurrent doctoral students are ineligible\b")
NOW_CUES = _rx(r"\b(ph\.?\s?d|doctoral|graduate) (students?|candidates?|scholars?)\b[^.]{0,80}\b(welcome|encouraged|eligible|may (also )?apply|can apply|invited|open to)\b",
               r"\b(open to|welcome|encourage|eligible|for)\b[^.]{0,60}\b(ph\.?\s?d|doctoral|graduate) (students?|candidates?|scholars?)\b",
               r"\benrolled in (a|an) (ph\.?\s?d|doctoral)\b", r"\bduring (your|the|their) (ph\.?\s?d|doctoral)\b")

NOT_RESEARCH = _rx(
    r"\baccount(ant|ing|s| executive| manager)\b", r"\bsales\b", r"\bmarketing\b", r"\brecruit(er|ing)\b", r"\btalent\b", r"\bhuman resources\b", r"\blegal\b|\bcounsel\b",
    r"\bfinanc(e|ial)\b", r"\bpayroll\b", r"\bprocurement\b|\bpurchase\b", r"\breceptionist\b", r"\bexecutive assistant\b", r"\badministrat(ive|or|ion)\b", r"\boffice manager\b",
    r"\bcommunications? (officer|manager|specialist)\b", r"\bdesigner\b", r"\bfront-?end\b|\bback-?end\b|\bfull[- ]stack\b|\bdevops\b", r"\bsite reliability\b",
    r"\bsecurity engineer\b", r"\bproduct manager\b", r"\bcustomer\b", r"\bnurse\b|\bphysician\b", r"\bdriver\b|\bchef\b|\bcook\b", r"\blibrarian\b", r"\bpolicy\b",
    r"\bbusiness development\b", r"\btranslator\b", r"\bcreche\b", r"\bteaching (faculty|assistant)\b", r"\bmechanical engineer\b|\belectronics design\b|\bcivil\b",
    r"\bfield sales\b|\bsolutions architect\b", r"\bengineer trainee\b")
# Never a research opening, whatever else the title says: outreach internships, school placements, recruitment talks
NOT_AN_OPENING = _rx(r"\binformation session\b|\bcareers? (fair|day|event)\b|\bwebinar\b", r"\bpupils?\b|sch[uü]lerprakti", r"\bscience (presenter|communication|journalism)\b|\baudiovisual\b|\bpublic outreach\b")

# ── data / theory / instrument / ML ────────────────────────────────────────
_W = {
    "data": [r"\bobserv(ations?|ational|er|ing)\b", r"\bdata (analysis|reduction|processing)\b", r"\bspectr(a|al|oscop\w+|um)\b", r"\bimaging\b", r"\bsurveys?\b", r"\bcatalog\w*\b", r"\barchiv(e|al)\b",
             r"\b(XMM|Chandra|XRISM|eROSITA|JWST|Euclid|GMRT|LOFAR|MeerKAT|HST|Roman|NuSTAR|AstroSat)\b", r"\bphotometr\w+", r"\blight curves?\b"],
    "theory": [r"\btheor(y|etical)\b", r"\bsimulations?\b", r"\bnumerical\b", r"\bmodel(l)?ing\b", r"\bcomputational\b", r"\bhydrodynamic\w*\b", r"\banalytic(al)?\b", r"\bN-body\b"],
    "instrument": [r"\binstrument(s|ation)?\b", r"\bdetectors?\b", r"\bhardware\b", r"\bcryogenic\w*\b", r"\boptics\b", r"\bengineering\b", r"\btestbed\b", r"\bcalibration\b", r"\bpayload\b"],
    "ml": [r"\bmachine learning\b", r"\bdeep learning\b", r"\bartificial intelligence\b", r"\bneural\b", r"\bAI\b", r"\binference\b", r"\bPyTorch\b|\bTensorFlow\b|\bJAX\b", r"\bLLMs?\b"],
}
WORK_RX = {k: [re.compile(p, re.I) for p in v] for k, v in _W.items()}

SENIOR_TITLE = _rx(r"\b(sabbatical|senior|sr\.?|principal|staff|lead|head|director|chief|vice president|manager)\b")
YEARS = re.compile(r"(\d{1,2})\+?\s*(?:-\s*\d{1,2}\s*)?(?:years|yrs)\b[^.]{0,60}?(post-?(?:doc\w*|ph\.?d)|experience)", re.I)
PHD_REQ = _rx(r"\bph\.?\s?d\b", r"\bdoctoral degree\b", r"\bdoctorate\b", r"\bdphil\b")
MASTERS_OK = re.compile(r"\b(m\.?\s?sc|master'?s|m\.?\s?tech|bachelor'?s|b\.?\s?sc|graduate students?)\b", re.I)
VISA_REFUSED = _rx(r"(unable|not able|cannot|can ?not|will not|won'?t|do(es)? not|don'?t|are not able) to "
                   r"(provide|offer|support|sponsor)\s+(visa |work |employment )?(sponsorship|visas?)",
                   r"(unable|not able|cannot|can ?not|will not|won'?t|do(es)? not|don'?t) sponsor\b",
                   r"\bno (visa )?sponsorship\b", r"sponsorship (is )?not (available|provided|offered|possible)",
                   r"without (the need for )?(visa |current or future |employer )?sponsorship")
VISA_RESTRICTED = _rx(r"must (already )?(be|have) (legally )?(eligible|authori[sz]ed) to work",
                      r"work authori[sz]ation (is )?required", r"\b(us|u\.s\.) (citizens?|citizenship) (only|required|is required)\b",
                      r"security clearance", r"(eu|eea) (citizenship|nationality|nationals?) (is )?(required|only|mandatory)",
                      r"only (eu|eea) (citizens|nationals)")
VISA_YES = _rx(r"visa sponsorship (is |may be )?(available|provided|offered|possible)", r"we (do |can |will )?sponsor (work )?visas?",
               r"eligible for (visa |skilled worker )?sponsorship", r"sponsor(ship)? (for )?(a |your )?(skilled worker|work) visa",
               r"skilled worker (visa|route)", r"global talent visa", r"relocation (support|package|assistance|allowance)",
               r"international (applicants|candidates) (are )?(welcome|encouraged)", r"visa (support|assistance)",
               r"\bblue card\b")


# ── sector from the organisation ───────────────────────────────────────────
AGENCY = _rx(r"\bESA\b|European Space Agency", r"\bNASA\b", r"\bISRO\b|\bURSC\b|\bPRL\b", r"\bJAXA\b", r"\bSRON\b", r"\bESO\b|European Southern Observatory", r"\bobservator(y|ies)\b(?!.*universit)",
             r"\bNOIRLab\b|\bNRAO\b|\bASTRON\b|\bSKAO?\b", r"\bSTScI\b|Space Telescope Science", r"\bISSI\b|International Space Science", r"\bUSRA\b")
COMPANY = _rx(r"\b(GmbH|Ltd\.?|Limited|Inc\.?|LLC|S\.?A\.?S?|B\.?V\.?|AG|A/S|AB|Pvt\.?|plc|Corp(oration)?\.?|SE|S\.?r\.?l\.?)\b",
              r"\btherapeutics\b|\bbiosciences?\b|\bpharma(ceuticals?)?\b|\bbiotech\b|\bdiagnostics\b|\bgenomics inc\b")


DURATION = re.compile(r"\b(\d{1,2}|one|two|three|four|five|six|nine|twelve|eighteen)(?:(?:\s*(?:months?|years?|weeks?))?\s*(?:-|–|up to|to|and)\s*(\d{1,2}|two|three|four|five|six|twelve))?[\s-]*(months?|years?|yrs?|weeks?)\b", re.I)
_NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "nine": 9, "twelve": 12, "eighteen": 18}
_DUR_CUE = re.compile(r"duration|contract|appointment|position|fellowship|visit|stay|internship|tenure|term|period|residence|lasts?|up to|initial|funded|employment", re.I)
_DUR_NOT = re.compile(r"experience|within|since|after (the|your|obtaining)|before|post-?ph|old|age|ago|notice|past|last \d", re.I)


def months_of(title, text):
    """Length in months, as [min, max], from "one to four months", "2-year contract", "6 months" ... or None."""
    for src in (title or "", (text or "")[:4000]):
        for m in DURATION.finditer(src):
            around = src[max(0, m.start() - 70): m.end() + 45]
            if src is not title and (not _DUR_CUE.search(around) or _DUR_NOT.search(src[max(0, m.start() - 25): m.end() + 30])):
                continue
            lo = _NUM.get(m.group(1).lower()) or (int(m.group(1)) if m.group(1).isdigit() else 0)
            hi = m.group(2)
            hi = lo if not hi else (_NUM.get(hi.lower()) or (int(hi) if hi.isdigit() else lo))
            unit = m.group(3).lower()
            f = 12 if unit.startswith("y") else (0.25 if unit.startswith("w") else 1)
            lo, hi = sorted((max(1, round(lo * f)), max(1, round(hi * f))))
            if 0 < hi <= 72:
                return [lo, hi]
    return None


def kind_of(title, text, hint=None, country="", sector=""):
    t = title or ""
    pd = POSTDOC.search(t)
    jrf = re.search(r"\b(JRF|SRF|(junior|senior) research fellows?)\b", t, re.I)
    if jrf and (country == "IN" or re.search(r"JRF|SRF|junior", t, re.I)):
        return "project"
    if pd and not re.search(r"\bprofessor|\btenure", t, re.I):
        return "fellowship" if re.search(r"\bfellowships?\b", t, re.I) and not re.search(r"\bpositions?\b", t, re.I) else "postdoc"
    if VISIT.search(t) and not re.search(r"\bprofessor\b|\bteaching\b", t, re.I):
        return "visit"
    if PHD_TITLE.search(t):
        return "phd"
    if FACULTY.search(t) and not re.search(r"\bfellowships?\b", t, re.I):
        return "faculty"
    if PROJECT.search(t):
        return "project"
    if RESEARCH_ASSOCIATE.search(t):
        return "scientist" if hint == "scientist" else "postdoc"
    if hint in ("postdoc", "fellowship", "phd", "visit", "project", "faculty"):
        return hint
    if FELLOWSHIP.search(t):
        return "fellowship"
    if SCIENTIST.search(t):
        return "scientist"
    if hint in KINDS:
        return hint
    if POSTDOC.search((text or "")[:1500]):
        return "postdoc"
    return "other"


def sector_of(org, hint=None):
    if hint in SECTORS:
        return hint
    o = org or ""
    if AGENCY.search(o):
        return "agency"
    if COMPANY.search(o) and not re.search(r"universit|institut|\bcent(re|er)\b", o, re.I):
        return "industry"
    return "academic"


def work_of(title, text, topics=()):
    pts = {k: 3 * sum(1 for r in rx if r.search(title or "")) + sum(1 for r in rx if r.search(text or "")) for k, rx in WORK_RX.items()}
    if any(t.startswith("xray.data") for t in topics):
        pts["data"] += 1
    best = max(pts, key=pts.get)
    return best if pts[best] >= 2 else "unknown"


def level_of(title, text, kind):
    post = [int(m.group(1)) for m in YEARS.finditer(text or "") if re.search(r"post", m.group(2), re.I) and int(m.group(1)) < 30]
    if SENIOR_TITLE.search(title or "") and not re.search(r"senior research fellow|staff scientist", title or "", re.I) or (post and max(post) >= 5):
        return "senior"
    return "junior" if kind in ("visit", "project") else "mid"


def visa_of(text):
    """An explicit refusal beats everything; a welcome beats a generic work-permit line."""
    t = text or ""
    if VISA_REFUSED.search(t):
        return "no-sponsorship"
    if VISA_YES.search(t):
        return "sponsors"
    if VISA_RESTRICTED.search(t):
        return "no-sponsorship"
    return "unknown"


def relevant(title, topics, keep_untagged=False, ai_source=False, kind=""):
    if NOT_AN_OPENING.search(title or ""):
        return False
    if NOT_RESEARCH.search(title or "") and not re.search(r"scien|astro|research|observ", title or "", re.I):
        return False
    core = [t for t in topics if t not in T.CONTEXT_ONLY]
    if ai_source:
        # an AI lab's own board lists hundreds of posts: keep the science ones and the junior research programmes
        return bool(core) or (kind in ("visit", "fellowship") and bool(T.AI_TOPICS & set(topics) or re.search(r"research|fellow", title or "", re.I)))
    return bool(core) or keep_untagged


def classify(job):
    """Adds the feature fields to a normalised job dict in place and returns it."""
    title = job.get("title", "")
    text = " ".join(x for x in (job.get("description", ""), job.get("fields_text", "")) if x)
    hints = job.get("hints") or {}
    topics = [sid for sid, _ in T.tag(title, text[:6000])]
    if not topics or all(t in T.CONTEXT_ONLY for t in topics):
        topics += [t for t in hints.get("topics") or [] if t not in topics]
    where = locate(job.get("location", ""), job.get("org", ""), title)
    if not where["country"] and hints.get("country") in COUNTRIES:
        cc = hints["country"]
        where = {"country": cc, "region": COUNTRIES[cc][1], "remote": where["remote"]}
    if not where["country"] and hints.get("region"):
        where["region"] = hints["region"]
    sector = sector_of(job.get("org", ""), hints.get("sector"))
    kind = kind_of(title, text, hints.get("kind"), where["country"], sector)
    if kind == "faculty" and hints.get("kind") == "visit":
        kind = "faculty"
    needs = kind in ("postdoc", "scientist", "other") or (kind in ("project", "fellowship") and bool(PHD_REQ.search(title + " " + text)) and not MASTERS_OK.search(title + " " + text))
    juniors_only = bool(JUNIORS_ONLY.search(text))
    summer = kind == "visit" and bool(re.search(r"\bsummer (student|research|program)", title, re.I)) and not NOW_CUES.search(text)
    now = not juniors_only and not summer and not re.search(r"sabbatical", title, re.I) and (kind == "visit" or (kind in ("project", "fellowship", "other") and bool(NOW_CUES.search(text))))
    job.update(
        topics=topics, country=where["country"], region=where["region"], remote=where["remote"], sector=sector, kind=kind,
        work=work_of(title, text, topics), level=level_of(title, text, kind), months=months_of(title, text) if kind != "faculty" else None,
        juniors=bool(juniors_only or summer or (kind == "visit" and JUNIORS.search(title + " " + text) and not NOW_CUES.search(text))),
        now=now, needs_phd=bool(needs and not now), visa=visa_of(text),
        relevant=relevant(title, topics, hints.get("keep_untagged", False), hints.get("sector") == "ai", kind) and kind not in DROP_KINDS and not juniors_only)
    return job


# ── events ─────────────────────────────────────────────────────────────────
_EV_RULES = [
    ("school", _rx(r"\bschools?\b", r"\bsummer course\b", r"\bbootcamp\b|\bboot camp\b", r"\btutorials?\b", r"\btraining\b", r"\bMLSS\b")),
    ("talk", _rx(r"\bcolloqui\w+", r"\bseminars?\b", r"\bwebinars?\b", r"\bpublic lecture\b", r"\blectures?\b(?! school)", r"\bjournal club\b", r"^\s*talk\b")),
    ("workshop", _rx(r"\bworkshops?\b", r"\bhackathon\b|\bhack (day|week)\b", r"\bdiscussion meeting\b", r"\bhands-on\b", r"\bmini-?workshop\b")),
    ("conference", _rx(r"\bconference\b", r"\bsymposi\w+", r"\bcongress\b", r"\bmeetings?\b", r"\bassembly\b", r"\bIAUS?\b")),
]


def event_kind(title, raw_type, days):
    if raw_type in EVENT_KINDS and raw_type != "conference":
        return raw_type
    for text in (title or "", raw_type or ""):
        for k, rx in _EV_RULES:
            if rx.search(text):
                return "programme" if days > 24 and k != "talk" else k
    return "programme" if days > 24 else "conference"


def classify_event(e):
    """Topics, region and kind for one event. Astronomy calendars keep events that name no sub-field."""
    title, text = e.get("title", ""), e.get("description") or ""
    topics = [sid for sid, _ in T.tag(title, text[:4000])]
    declared = " ".join(str(x) for x in e.get("declared") or [])
    astro = bool(re.search(r"astro|cosmolog|\bgr[-_ ]qc\b|gravitation", declared, re.I))
    ai = bool(re.search(r"mlss|machine learning|\bml\b|ai[-_ ]?science|\bstat", declared, re.I))
    core = [t for t in topics if t not in T.CONTEXT_ONLY]
    if not core and astro:
        topics.append("astro.general")
    if ai and not any(t.startswith("ml.") for t in topics):
        topics.append("ml.general")
    where = locate(e.get("location") or "", "", title)
    if e.get("country") in COUNTRIES and not where["country"]:
        where = {"country": e["country"], "region": COUNTRIES[e["country"]][1], "remote": False}
    online = bool(e.get("online")) or bool(re.search(r"\b(online|virtual|zoom|hybrid)\b", f"{e.get('location') or ''} {title}", re.I))
    region = where["region"] if where["country"] else ("remote" if online else "unknown")
    a, b = e.get("start_date"), e.get("end_date") or e.get("start_date")
    import datetime as dt
    days = (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days + 1 if a and b else 1
    e.update(topics=topics, country=where["country"], region=region, online=online, kind=event_kind(title, e.get("raw_type"), days),
             relevant=bool(core or astro or ai or e.get("pinned")))
    return e

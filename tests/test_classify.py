from classify import classify, classify_event


def c(title, description="", org="", location="", **hints):
    return classify({"title": title, "description": description, "org": org, "location": location, "hints": hints})


def test_her_own_field_comes_out_on_top():
    j = c("Postdoctoral Associate – Observations of Galaxy Clusters", "High-resolution XRISM spectra of the intracluster medium. PhD required.",
          "University of Arkansas", "Fayetteville, AR, United States")
    assert (j["kind"], j["region"], j["work"], j["needs_phd"], j["now"]) == ("postdoc", "north-america", "data", True, False)
    assert j["topics"][0] == "clusters.icm" and "xray.data" in j["topics"] and j["relevant"]


def test_visits_are_open_during_the_phd_and_have_a_length():
    j = c("Early-Career Scientific Visitor Programme at ESO Chile", "Short-term visits (minimum one month up to four months) by PhD students in astronomy.",
          "European Southern Observatory", "Santiago, Chile")
    assert j["kind"] == "visit" and j["now"] and not j["needs_phd"] and j["months"] == [1, 4] and j["sector"] == "agency"
    assert c("Predoctoral fellow in astrophysics", "Awarded for a period of six months or more")["months"] == [6, 6]
    assert c("Postdoc in cosmology", "This is a two-year contract")["months"] == [24, 24]
    assert c("Postdoc in cosmology", "At least 3 years of experience")["months"] is None


def test_programmes_that_exclude_phd_students_are_dropped():
    j = c("Student Summer Internship 2027 in astronomy", "For bachelor and master students. Students who are already enrolled in PhD programs are not elligible.")
    assert not j["relevant"]
    s = c("Summer Student Programme", "", "ASTRON", "Dwingeloo, Netherlands", topics=["astro.general"], kind="visit")
    assert s["relevant"] and s["juniors"] and not s["now"]                       # kept, but flagged: check who can apply


def test_phd_and_faculty_posts_are_dropped():
    for t in ("PhD position in galaxy clusters", "Assistant Professor of Astrophysics", "Professorship (W3) for High Energy Astrophysics",
              "PhD Studentship: Understanding the Largest Structures in the Universe", "Visiting Assistant Professor of Astronomy"):
        assert not c(t)["relevant"], t


def test_indian_titles():
    assert c("Junior Research Fellow (JRF) in X-ray astronomy", "", "IIT", "Indore, India")["kind"] == "project"
    assert c("Research Associate in astrophysics", "", "IUCAA", "Pune, India")["kind"] == "postdoc"


def test_off_topic_is_dropped():
    for t, d in (("Postdoc in cancer biology", "cell lines"), ("Software Engineer, Infrastructure", "Kubernetes, AI"), ("Machine learning postdoc for oncology", "deep learning"),
                 ("Senior Administrative Officer", "observatory"), ("Two positions in Roman history", "")):
        assert not c(t, d)["relevant"], t


def test_ai_labs_keep_only_junior_research_programmes_and_science():
    assert c("Anthropic Fellows Program, AI for Science", "Four months of machine learning research. Graduate students are welcome.", "Anthropic", "London, UK", sector="ai")["relevant"]
    assert not c("Research Engineer, Pretraining", "PyTorch, machine learning", "Anthropic", "San Francisco, CA", sector="ai")["relevant"]
    assert not c("Account Executive", "AI", "Anthropic", "Bengaluru", sector="ai")["relevant"]


def test_visa_refusal_wins():
    assert c("Postdoc in astronomy", "We are unable to sponsor visas for this role.")["visa"] == "no-sponsorship"


def ev(title, start="2027-03-01", end=None, **kw):
    return classify_event({"title": title, "start_date": start, "end_date": end or start, **kw})


def test_event_kinds_and_topics():
    assert ev("Winter school on X-ray astronomy")["kind"] == "school"
    assert ev("Colloquium: cool cores in clusters")["kind"] == "talk"
    assert ev("Cosmic rays in galaxies", "2027-01-04", "2027-03-11")["kind"] == "programme"
    assert ev("CL2027, a workshop on galaxy clusters")["kind"] == "workshop"
    assert ev("RiekeFest", declared=["astrophysics"])["topics"] == ["astro.general"]
    assert not ev("Annual meeting on dentistry")["relevant"]
    assert ev("Astronomy talk", location="Online")["region"] == "remote"

import classify as K
import scrape as S


def test_menu_words_are_removed():
    t = "Postdoctoral Researcher in AGN and Galaxy Evolution"
    assert S.tidy_page(f"Skip to main content Back to search results {t} The University of Edinburgh - CSE Location: Edinburgh", t).startswith("The University of Edinburgh")
    eso = "Advert. no. 2026_0081 Back to list Share Working at ESO Are you interested in working in areas of frontline technology? Read more.. The European Southern Observatory"
    assert S.tidy_page(eso, "ESO Summer Research Programme – Project A") == "The European Southern Observatory"
    assert S.tidy_page("The group studies clusters.", "Postdoc") == "The group studies clusters."


def test_talks_and_outreach_are_not_openings():
    for t in ("Career Information Session - Chinese Academy of Sciences", "Schülerpraktikum/Pupils Internship", "Internship: Science Presenter", "Audiovisual Media Internship"):
        assert K.NOT_AN_OPENING.search(t), t
    for t in ("ESO Summer Research Programme – Project A", "Engineering & Technology Internship", "Postdoctoral IFPU Fellowship"):
        assert not K.NOT_AN_OPENING.search(t), t

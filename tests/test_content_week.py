from datetime import date

from avp_schedule.domain.content import (
    DEFAULT_CONTENTS,
    canonical_cell,
    canonical_content,
    suggest_content,
    title_key,
)
from avp_schedule.domain.week import french_label, parse_sheet_name, sheet_name, week_start_for


def test_suggest_uses_first_matching_genre():
    assert suggest_content(["Thriller", "Action"]).content == "Suspense"
    assert suggest_content(["Action", "Thriller"]).content == "Action-Adventure"
    assert suggest_content(["Comédie"]).content == "Rom Com"
    assert suggest_content(["Animation", "Familial"]).content == "Forest"
    s = suggest_content(["Drame"])
    assert s.content == "Evergreen 3 (lights)" and "Drame" in s.reason
    assert suggest_content([]).content == "Evergreen 3 (lights)"


def test_canonical_cells_and_contents():
    assert canonical_cell("eod ") == "eod"
    assert canonical_cell("ALL DAY") == "All Day"
    assert canonical_cell("All  Day") == "All Day"
    assert canonical_cell("complete") == "Complete"
    assert canonical_content("Suspence", DEFAULT_CONTENTS) == "Suspense"
    assert canonical_content("rom com", DEFAULT_CONTENTS) == "Rom Com"
    assert canonical_content("Brand new", DEFAULT_CONTENTS) == "Brand new"


def test_title_key():
    assert title_key("L'Odyssée") == title_key("odyssee") == "odyssee"
    assert title_key("The Odyssey") == "odyssey"


def test_weeks():
    assert week_start_for(date(2026, 12, 2)) == date(2026, 12, 2)  # mercredi
    assert week_start_for(date(2026, 12, 8)) == date(2026, 12, 2)  # mardi
    assert week_start_for(date(2026, 12, 9)) == date(2026, 12, 9)
    assert sheet_name(date(2026, 11, 25)) == "25.11 - 01.12"
    assert parse_sheet_name("25.11 - 01.12", 2026) == date(2026, 11, 25)
    assert parse_sheet_name("28.10 - 03.11 ", 2026) == date(2026, 10, 28)
    assert parse_sheet_name("31.12 - 06.01", 2027) == date(2026, 12, 31)
    assert parse_sheet_name("Feuil1", 2026) is None
    assert french_label(date(2026, 12, 9)) == "du mercredi 9 au mardi 15 décembre 2026"
    assert french_label(date(2026, 11, 25)) == "du mercredi 25 novembre au mardi 1 décembre 2026"

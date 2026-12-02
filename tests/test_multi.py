"""Classeur multi-sections (EMEA / USA), saisie manuelle, fichier partagé, liens."""

import os
import shutil
import time as _time
from datetime import date, datetime, time, timedelta
from pathlib import Path

import pytest
import yaml

from avp_schedule import service
from avp_schedule.api.client import ApiShowtime
from avp_schedule.config.settings import AUTO, MANUAL, AppConfig, FilmCatalog
from avp_schedule.domain.content import title_key
from avp_schedule.excel import reader, writer

ROOT = Path(__file__).resolve().parents[1]
US_SAMPLE = ROOT / "samples" / "AVP_Schedule_US_ME_Europe.xlsx"
THU = date(2026, 12, 3)
MOVIE = {"id": "m", "title": "Hunger Games", "originalTitle": "Hunger Games: Sunrise in the Reaping",
         "originalLanguage": "en", "tmdbId": 1300968, "genres": ["Action"]}


@pytest.fixture
def us_workbook(tmp_path):
    if not US_SAMPLE.exists():
        pytest.skip("classeur exemple absent (samples/AVP_Schedule_US_ME_Europe.xlsx)")
    dst = tmp_path / "US.xlsx"
    shutil.copy(US_SAMPLE, dst)
    return dst


def _fetch(cc, week_start):
    return [ApiShowtime(datetime.combine(week_start + timedelta(days=d), time(h)), "DOLBY", MOVIE, "m")
            for d in range(7) for h in (12, 18)]


def _us_config(wb: Path) -> AppConfig:
    cfg = AppConfig()
    reg = cfg.add_region("Monde", "US")
    reg.sections = []
    reg.workbook = str(wb)
    service.import_cinemas(wb, reg, cfg.contents)
    for c in reg.cinemas:  # pays couverts : reliés au service
        if c.name.startswith("AMC") or c.name in ("Odeon West End", "Kinopolis Mathaeser"):
            c.api_id, c.mode = f"id-{c.name}", AUTO
    cfg.current_region = "Monde"
    return cfg


def test_import_reads_sections_week_start_separator_and_sites(us_workbook):
    cfg = _us_config(us_workbook)
    reg = cfg.current()
    assert [s.name for s in reg.sections] == ["EMEA", "USA"]
    assert len(reg.sections[0].cinemas) == 18 and len(reg.sections[1].cinemas) == 10
    assert reg.week_start_day == 3 and reg.sheet_separator == "-"
    by_name = {c.name: c for c in reg.cinemas}
    assert by_name["Pathe Rotterdam De Kuip"].url == "https://www.pathe.nl/bioscoop/dekuip"
    assert by_name["Reel Marina"].url.startswith("http://www.reelcinemas.ae")  # formule HYPERLINK
    assert by_name["AMC Disney Springs"].url.startswith("https://www.amctheatres.com")
    assert by_name["Pathe Rotterdam De Kuip"].mode == MANUAL  # non relié → saisie manuelle
    # Un second import ne duplique rien.
    assert service.import_cinemas(us_workbook, reg, cfg.contents) == 0
    assert service.next_week_start(us_workbook) == THU


def test_new_week_auto_and_manual_blocks(us_workbook):
    cfg = _us_config(us_workbook)
    reg = cfg.current()
    plan = service.build_week_plan(cfg, reg, FilmCatalog(), THU, _fetch)
    assert not plan.update_existing
    rotterdam = next(c for c in plan.cinemas if c.name == "Pathe Rotterdam De Kuip")
    assert rotterdam.manual and [r.title for r in rotterdam.manual_rows][0] == "Focker In-Law"
    assert all(not r.times for r in rotterdam.manual_rows)  # horaires à saisir
    service.save_week(plan, us_workbook, FilmCatalog())

    wb = reader.load(us_workbook)
    ws = wb.worksheets[0]
    assert ws.title == "03.12-09.12"
    assert ws["C1"].value == "Thursday" and ws["O1"].value == "Wednesday"
    parsed = reader.parse_sheet(ws)
    assert [s for s, _ in parsed.sections] == ["EMEA", "USA"]
    assert len(parsed.cinemas) == 28
    old = reader.parse_sheet(wb.worksheets[1])
    # Bloc manuel : mêmes films et vidéos, sans horaires.
    new_r, old_r = parsed.cinema("Pathe Rotterdam De Kuip"), old.cinema("Pathe Rotterdam De Kuip")
    assert [(r.title, r.content) for r in new_r.rows] == [(r.title, r.content) for r in old_r.rows]
    assert all(not r.slots for r in new_r.rows)
    # Note conservée (« Site reopened without AVP »).
    assert parsed.cinema("Reel Al Ghurair").notes == ["Site reopened without AVP"]
    # Cinéma automatique : horaires calculés, lien et couleur de la section conservés.
    amc = parsed.cinema("AMC Empire 25")
    assert amc.rows[0].slots[0] == (time(11, 45), "eod")  # un seul film : une plage
    assert amc.url.startswith("https://www.amctheatres.com")
    head = ws.cell(amc.row, 1)
    assert head.hyperlink.target.startswith("https://www.amctheatres.com")
    assert head.fill.fgColor.rgb == wb.worksheets[1].cell(old.cinema("AMC Empire 25").row, 1).fill.fgColor.rgb


def test_update_existing_week_keeps_team_entries(us_workbook):
    cfg = _us_config(us_workbook)
    reg = cfg.current()
    service.save_week(service.build_week_plan(cfg, reg, FilmCatalog(), THU, _fetch), us_workbook, FilmCatalog())

    # L'équipe complète un cinéma manuel dans Excel.
    wb = reader.load(us_workbook)
    ws = wb.worksheets[0]
    row = reader.parse_sheet(ws).cinema("Pathe Rotterdam De Kuip").rows[0].row
    ws.cell(row, 3, time(10, 15))
    ws.cell(row, 4, "eod")
    wb.save(us_workbook)
    n_sheets = len(wb.sheetnames)

    plan = service.build_week_plan(cfg, reg, FilmCatalog(), THU, _fetch)
    assert plan.update_existing
    rot = next(c for c in plan.cinemas if c.name == "Pathe Rotterdam De Kuip")
    assert rot.manual_rows[0].times[0] == (time(10, 15), "eod")
    service.recompute(plan, cfg, reg, lead_minutes=30)  # les AMC changent
    service.save_week(plan, us_workbook, FilmCatalog())

    wb = reader.load(us_workbook)
    assert len(wb.sheetnames) == n_sheets and wb.sheetnames[0] == "03.12-09.12"
    parsed = reader.parse_sheet(wb.worksheets[0])
    assert parsed.cinema("Pathe Rotterdam De Kuip").rows[0].slots[0] == (time(10, 15), "eod")
    assert parsed.cinema("AMC Empire 25").rows[0].slots[0] == (time(11, 30), "eod")


def test_concurrent_change_is_detected(us_workbook):
    cfg = _us_config(us_workbook)
    plan = service.build_week_plan(cfg, cfg.current(), FilmCatalog(), THU, _fetch)
    # Quelqu'un enregistre le fichier pendant la préparation.
    st = us_workbook.stat()
    os.utime(us_workbook, (st.st_atime, st.st_mtime + 5))
    with pytest.raises(writer.WorkbookChangedError):
        service.save_week(plan, us_workbook, FilmCatalog())
    assert reader.load(us_workbook).sheetnames[0].strip() == "26.11-02.12"  # rien n'a été écrit


def test_old_region_config_with_flat_cinemas_is_migrated(tmp_path):
    p = tmp_path / "config.yaml"
    p.write_text(yaml.safe_dump({"regions": [{"name": "France", "cinemas": [{"name": "Pathé Rennes",
                                                                           "api_id": "c"}]}]}),
                 encoding="utf-8")
    reg = AppConfig.load(p).current()
    assert [s.name for s in reg.sections] == ["France"]
    assert reg.cinemas[0].is_auto  # relié + mode auto par défaut


def test_hyperlink_formula_and_title_variants():
    assert reader.split_hyperlink('=HYPERLINK("https://x.ae/a","Reel Marina")') == ("Reel Marina", "https://x.ae/a")
    assert reader.split_hyperlink("Pathe Palace") == ("Pathe Palace", None)
    assert title_key("Spider man: brand new day (PG12)") == title_key("The Spider-Man: Brand New Day")
    assert title_key("Practical magic 2 (R15)") == "practical magic 2"
    assert title_key("Disney's Hexed") == title_key("Hexed")

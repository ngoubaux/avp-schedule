"""Vue planning : construction depuis une feuille ou un planning, écran et export PDF."""

from datetime import date, datetime, time

import pytest

pytest.importorskip("PySide6")

from avp_schedule.config.settings import AppConfig, FilmCatalog, RegionConfig  # noqa: E402
from avp_schedule.domain.models import (  # noqa: E402
    CinemaPlan, FilmInfo, ManualRow, Row, Segment, WeekPlan,
)
from avp_schedule.domain.planning_view import from_plan, from_sheet  # noqa: E402
from avp_schedule.excel import reader, writer  # noqa: E402

WED = date(2026, 12, 2)


def _plan():
    plan = WeekPlan("France", WED, sections=["France"])
    plan.films = {"a": FilmInfo("a", "A", "Film A", content="Custom"),
                  "b": FilmInfo("b", "B", "Film B", content=None)}
    plan.cinemas = [
        CinemaPlan("Auto", section="France", url="https://x.fr", rows=[
            Row("a", {0: Segment("a", time(13, 45), time(16, 45))}),
            Row("b", {0: Segment("b", time(16, 45), None), 1: Segment("b", None, None, all_day=True)}),
        ]),
        CinemaPlan("Manuel", section="France", manual=True,
                   manual_rows=[ManualRow("Film C", "Forest")]),
        CinemaPlan("Sans mur", section="France", has_wall=False),
    ]
    return plan


def test_view_from_plan():
    v = from_plan(_plan())
    auto, manual, nowall = v.cinemas
    a, b = auto.days[0]
    assert (a.start, a.end, a.film, a.content) == (13 * 60 + 45, 16 * 60 + 45, "Film A", "Custom")
    assert b.open_end and b.to_check and b.label_time() == "16:45 → fin de journée"
    assert auto.days[1][0].all_day
    assert manual.manual and manual.empty and manual.films == [("Film C", "Forest")]
    st = v.stats()
    assert st == {"cinemas": 2, "auto": 1, "manual_todo": 1, "films": 2, "blocks": 3, "to_check": 2}
    assert v.contents() == ["Custom"]
    assert manual.matches("film c") and not auto.matches("film c") and auto.matches("AUTO")


def test_view_from_written_sheet(minimal_workbook):
    wb = reader.load(minimal_workbook)
    writer.write_week(wb, _plan())
    v = from_sheet(reader.parse_sheet(wb.worksheets[0]))
    assert v.week_start == WED
    assert [c.name for c in v.cinemas] == ["Auto", "Manuel", "Sans mur"]
    assert v.cinemas[0].url == "https://x.fr"
    assert v.cinemas[0].days[0][0].film == "Film A"


def test_night_show_and_hour_range():
    plan = _plan()
    plan.cinemas[0].rows[0].slots[2] = Segment("a", time(23, 30), time(0, 40))
    v = from_plan(plan)
    blk = v.cinemas[0].days[2][0]
    assert blk.start == 23 * 60 + 30 and blk.end == 24 * 60 + 40
    lo, hi = v.hour_range()
    assert lo <= 13 and hi >= 25


def test_planning_page_and_pdf(qtbot, minimal_workbook, tmp_path):
    from avp_schedule.gui.planning import PlanningPage, export_pdf
    from avp_schedule.gui.state import AppState

    wb = reader.load(minimal_workbook)
    writer.write_week(wb, _plan())
    wb.save(minimal_workbook)
    cfg = AppConfig(regions=[RegionConfig(name="France", workbook=str(minimal_workbook))])
    page = PlanningPage(AppState(cfg, FilmCatalog()))
    qtbot.addWidget(page)
    page.resize(1200, 800)
    page.show()
    page.show_workbook()
    assert "2 au mardi 8 décembre" in page.week_label.text()
    assert page.next_btn.isEnabled() is False and page.prev_btn.isEnabled()  # semaine la plus récente
    page._set_day(0)  # mercredi
    page.grab()  # dessin sans erreur
    assert any("Film A" in h.tip for h in page.timeline.hits)
    assert any(h.url == "https://x.fr" for h in page.timeline.hits)
    page._set_mode("week")
    page.grab()
    page.search.setText("Manuel")
    assert [c.name for k, c in page.timeline.rows() if k == "cinema"] == ["Manuel"]
    page._go(+1)  # semaine précédente
    assert "25 novembre" in page.week_label.text()
    pdf = tmp_path / "p.pdf"
    assert export_pdf(page.current_view(), pdf, cfg.contents) == 8
    assert pdf.read_bytes()[:4] == b"%PDF"

    page.show_draft(from_plan(_plan()))
    assert page.week_label.text().startswith("Aperçu")

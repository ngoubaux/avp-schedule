from datetime import date, datetime, time, timedelta

import pytest
from openpyxl import load_workbook

from avp_schedule.domain.models import (
    ALL_DAY, EOD, CinemaPlan, FilmInfo, Row, Segment, WeekPlan,
)
from avp_schedule.domain.week import sheet_name
from avp_schedule.excel import reader, writer
from avp_schedule.excel.layout import CINEMA_FILL


def _plan_from_parsed(parsed, week_start):
    """Reconstruit un WeekPlan à partir d'une feuille existante."""
    plan = WeekPlan(parsed.region or "France", week_start)
    for pc in parsed.cinemas:
        cp = CinemaPlan(pc.name, has_wall=pc.has_wall)
        for pr in pc.rows:
            key = f"t:{pr.title}"
            plan.films.setdefault(key, FilmInfo(key, pr.title, pr.title, content=pr.content))
            row = Row(key)
            for d, (s, e) in pr.slots.items():
                if s == ALL_DAY:
                    row.slots[d] = Segment(key, None, None, all_day=True)
                elif isinstance(s, time):
                    row.slots[d] = Segment(key, s, None if e == EOD else e)
            if row.slots:
                cp.rows.append(row)
        plan.cinemas.append(cp)
    return plan


def _norm_slot(v):
    s, e = v
    # Une heure de début sans fin, saisie à la main, est lue comme « eod ».
    return (s, EOD) if isinstance(s, time) and e is None else (s, e)


def _signature(parsed):
    out = []
    for c in parsed.cinemas:
        rows = [
            (r.title, r.content or "TO CHECK", {d: _norm_slot(v) for d, v in sorted(r.slots.items())})
            for r in c.rows if any(isinstance(s, time) or s == ALL_DAY for s, _ in r.slots.values())
        ]
        out.append((c.name, c.has_wall, rows))
    return out


def test_golden_rewrite_of_every_historical_sheet(sample_path):
    """Chaque feuille historique, relue puis réécrite, redonne le même contenu."""
    wb = reader.load(sample_path)
    sheets = reader.week_sheets(wb)
    assert len(sheets) >= 5
    for start, ws in sheets:
        parsed = reader.parse_sheet(ws)
        new_start = sheets[0][0] + timedelta(days=7 * (1 + sheets.index((start, ws))))
        plan = _plan_from_parsed(parsed, new_start)
        out = writer.write_week(wb, plan)
        again = reader.parse_sheet(out)
        assert again.week_start == new_start
        assert _signature(again) == _signature(parsed), ws.title


def test_new_sheet_copies_formatting_and_goes_first(sample_path):
    wb = reader.load(sample_path)
    latest_start, latest = reader.week_sheets(wb)[0]
    start = latest_start + timedelta(days=7)
    plan = WeekPlan("France", start)
    plan.films["k"] = FilmInfo("k", "Le Film", "The Film", content="Suspense")
    plan.cinemas = [
        CinemaPlan("Pathe Massy (Paris Suburb)", rows=[Row("k", {0: Segment("k", time(13, 45), None)})]),
        CinemaPlan("Pathe Palace", has_wall=False),
    ]
    ws = writer.write_week(wb, plan)
    writer.save(wb, sample_path)

    wb2 = load_workbook(sample_path)
    ws = wb2.worksheets[0]
    assert ws.title == sheet_name(start)
    assert ws["C1"].value == "Wednesday" and ws["O1"].value == "Tuesday"
    assert ws["C2"].value == datetime(start.year, start.month, start.day)
    assert "C2:D2" in {str(m) for m in ws.merged_cells.ranges}
    assert ws["A3"].value == "France" and ws["B3"].value == "Content"
    assert ws["A4"].value == "Pathe Massy (Paris Suburb)"
    assert ws["A4"].fill.fgColor.rgb == CINEMA_FILL
    assert ws["A5"].value == "The Film" and ws["B5"].value == "Suspense"
    assert ws["C5"].value == time(13, 45) and ws["C5"].number_format == "h:mm AM/PM"
    assert ws["D5"].value == EOD
    assert ws["A6"].value == "Pathe Palace" and ws["B6"].value == "NO AVP"
    # Mise en forme recopiée depuis la feuille précédente.
    for coord in ("A4", "C1", "C5", "B5"):
        assert ws[coord].font.sz == latest[coord].font.sz
    assert ws.column_dimensions["A"].width == latest.column_dimensions["A"].width
    # Les anciennes feuilles sont intactes.
    assert wb2.worksheets[1].title == latest.title
    assert wb2.worksheets[1]["A4"].value == latest["A4"].value


def test_refuses_existing_week(sample_path):
    wb = reader.load(sample_path)
    start = reader.week_sheets(wb)[0][0]
    with pytest.raises(ValueError, match="existe déjà"):
        writer.write_week(wb, WeekPlan("France", start))


def test_special_rows_on_empty_workbook(tmp_path, minimal_workbook):
    wb = reader.load(minimal_workbook)
    start = date(2026, 12, 2)
    plan = WeekPlan("France", start)
    plan.films["k"] = FilmInfo("k", "X", "X", content=None)
    plan.cinemas = [
        CinemaPlan("Erreur", error="Pas de connexion Internet."),
        CinemaPlan("Vide"),
        CinemaPlan("Nouveau film", rows=[Row("k", {2: Segment("k", None, None, all_day=True)})]),
    ]
    ws = writer.write_week(wb, plan)
    values = {c.coordinate: c.value for row in ws.iter_rows() for c in row if c.value is not None}
    assert values["A5"] == "TO CHECK"
    assert values["C7"] == "No shows in Dolby Cinema"
    assert values["B9"] == "TO CHECK"  # vidéo non choisie
    assert values["G9"] == ALL_DAY
    assert "G9:H9" in {str(m) for m in ws.merged_cells.ranges}
    # Le classeur relu reconnaît bien les cinémas.
    parsed = reader.parse_sheet(ws)
    assert [c.name for c in parsed.cinemas] == ["Erreur", "Vide", "Nouveau film"]


def test_reader_reports_non_canonical_entries(sample_path):
    wb = reader.load(sample_path)
    anomalies = []
    for _, ws in reader.week_sheets(wb):
        anomalies += reader.parse_sheet(ws, ["Suspense", "Custom"]).anomalies
    assert any("Suspence" in a for a in anomalies)
    assert any("eod " in a for a in anomalies)


def test_backup_and_lock(tmp_path, minimal_workbook):
    bkp = writer.backup(minimal_workbook, datetime(2026, 12, 2, 9, 30))
    assert bkp.parent.name == "Sauvegardes" and bkp.exists()
    lock = minimal_workbook.with_name("~$" + minimal_workbook.name)
    lock.write_text("")
    with pytest.raises(writer.WorkbookLockedError):
        writer.save(reader.load(minimal_workbook), minimal_workbook)

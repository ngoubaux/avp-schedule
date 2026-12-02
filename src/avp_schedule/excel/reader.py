"""Lecture des feuilles existantes du classeur.

Sert à : retrouver la dernière semaine, apprendre la vidéo utilisée pour chaque
film (historique), comparer une semaine avant mise à jour, et signaler les
saisies non canoniques.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, time
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.workbook.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from ..domain.content import canonical_cell, canonical_content
from ..domain.models import ALL_DAY, COMPLETE, EOD, NO_AVP
from ..domain.week import parse_sheet_name
from .layout import CINEMA_FILL, COL_CONTENT, COL_STATUS, COL_TITLE, FIRST_DATA_ROW, day_cols

# Valeur d'une cellule horaire : une heure, "eod", "All Day", ou un autre texte.
CellValue = time | str | None


@dataclass
class ParsedRow:
    row: int
    title: str
    content: str | None
    slots: dict[int, tuple[CellValue, CellValue]] = field(default_factory=dict)
    status: str | None = None


@dataclass
class ParsedCinema:
    row: int
    name: str
    has_wall: bool = True
    rows: list[ParsedRow] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)  # « No screening »…


@dataclass
class ParsedSheet:
    name: str
    week_start: date | None
    region: str | None
    cinemas: list[ParsedCinema] = field(default_factory=list)
    anomalies: list[str] = field(default_factory=list)


_TIME_TEXT = re.compile(r"^\s*(\d{1,2})[:h.](\d{2})\s*([AaPp][Mm])?\s*$")


def _parse_time_cell(v) -> CellValue:
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, datetime):
        return v.time()
    if isinstance(v, time):
        return v
    if isinstance(v, str):
        m = _TIME_TEXT.match(v)
        if m:
            h, mi, ap = int(m.group(1)), int(m.group(2)), (m.group(3) or "").lower()
            if ap == "pm" and h < 12:
                h += 12
            if ap == "am" and h == 12:
                h = 0
            if 0 <= h < 24 and 0 <= mi < 60:
                return time(h, mi)
        return canonical_cell(v)
    return str(v)


def _is_cinema_fill(cell) -> bool:
    try:
        return cell.fill.fill_type == "solid" and cell.fill.fgColor.rgb == CINEMA_FILL
    except (AttributeError, TypeError):  # couleurs de thème
        return False


def _reference_year(ws: Worksheet) -> int:
    v = ws.cell(2, 3).value
    if isinstance(v, (datetime, date)):
        return v.year
    return date.today().year


def parse_sheet(ws: Worksheet, contents: list[str] | None = None) -> ParsedSheet:
    contents = contents or []
    week_start = None
    v = ws.cell(2, 3).value
    if isinstance(v, datetime):
        week_start = v.date()
    elif isinstance(v, date):
        week_start = v
    else:
        week_start = parse_sheet_name(ws.title, _reference_year(ws))

    sheet = ParsedSheet(ws.title, week_start, _str(ws.cell(3, COL_TITLE).value))
    current: ParsedCinema | None = None

    for r in range(FIRST_DATA_ROW, ws.max_row + 1):
        a = _str(ws.cell(r, COL_TITLE).value)
        b = _str(ws.cell(r, COL_CONTENT).value)
        slots: dict[int, tuple[CellValue, CellValue]] = {}
        notes: list[str] = []
        for d in range(7):
            cs, ce = day_cols(d)
            s, e = _parse_time_cell(ws.cell(r, cs).value), _parse_time_cell(ws.cell(r, ce).value)
            if s is None and e is None:
                continue
            if isinstance(s, str) and s not in (EOD, ALL_DAY) and e is None:
                notes.append(s)  # « No screening » fusionné sur plusieurs jours
                continue
            slots[d] = (s, e)
            for raw, parsed in ((ws.cell(r, cs).value, s), (ws.cell(r, ce).value, e)):
                if isinstance(raw, str) and isinstance(parsed, str) and raw != parsed:
                    sheet.anomalies.append(f"{ws.title} ligne {r} : « {raw} » → « {parsed} »")
        status = _str(ws.cell(r, COL_STATUS).value)
        if status and status != COMPLETE and canonical_cell(status) == COMPLETE:
            sheet.anomalies.append(f"{ws.title} ligne {r} : « {status} » → « {COMPLETE} »")

        if not a and not b and not slots and not notes:
            continue

        is_cinema = a and (
            _is_cinema_fill(ws.cell(r, COL_TITLE))
            or (not slots and (not b or canonical_cell(b) == NO_AVP))
        )
        if is_cinema:
            current = ParsedCinema(r, a, has_wall=not (b and canonical_cell(b) == NO_AVP))
            sheet.cinemas.append(current)
            current.notes.extend(notes)
            continue
        if current is None:
            continue
        if not a:
            current.notes.extend(notes)
            continue
        content = b
        if b:
            canon = canonical_content(b, contents) if contents else b
            if canon != b:
                sheet.anomalies.append(f"{ws.title} ligne {r} : vidéo « {b} » → « {canon} »")
            content = canon
        current.rows.append(ParsedRow(r, a, content, slots, status))
        current.notes.extend(notes)
    return sheet


def _str(v) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def week_sheets(wb: Workbook) -> list[tuple[date, Worksheet]]:
    """Feuilles de semaine du classeur, de la plus récente à la plus ancienne."""
    out = []
    for ws in wb.worksheets:
        v = ws.cell(2, 3).value
        if isinstance(v, datetime):
            start = v.date()
        elif isinstance(v, date):
            start = v
        else:
            start = parse_sheet_name(ws.title, date.today().year)
        if start:
            out.append((start, ws))
    out.sort(key=lambda x: x[0], reverse=True)
    return out


def load(path: Path) -> Workbook:
    return load_workbook(path)


def learn_history(wb: Workbook, contents: list[str]) -> dict[str, str]:
    """Titre du classeur → vidéo, la plus récente l'emportant."""
    hist: dict[str, str] = {}
    for _, ws in reversed(week_sheets(wb)):  # du plus ancien au plus récent
        for c in parse_sheet(ws, contents).cinemas:
            for r in c.rows:
                if r.content and r.content != NO_AVP:
                    hist[r.title] = r.content
    return hist

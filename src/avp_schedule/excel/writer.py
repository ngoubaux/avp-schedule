"""Écriture d'une feuille de semaine, à l'identique des feuilles existantes.

La mise en forme est recopiée cellule par cellule depuis la feuille la plus
récente du classeur (polices, couleurs de thème, bordures, formats d'heure).
Si le classeur n'a encore aucune feuille, une mise en forme par défaut
équivalente est appliquée.
"""

from __future__ import annotations

import os
import shutil
from copy import copy
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.workbook.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from ..domain.models import (
    ALL_DAY,
    COMPLETE,
    DAY_NAMES_EN,
    EOD,
    NO_AVP,
    NO_SHOWS,
    TO_CHECK,
    CinemaPlan,
    WeekPlan,
)
from ..domain.week import sheet_name, week_days
from .layout import (
    CINEMA_FILL,
    COL_CONTENT,
    COL_STATUS,
    COL_TITLE,
    COLUMN_WIDTHS,
    DATE_FORMAT,
    DAY_COLUMN_WIDTH,
    DAY_HEADER_FILL,
    FIRST_DAY_COL,
    FONT_NAME,
    FONT_SIZE,
    LAST_DAY_COL,
    TIME_FORMAT,
    TO_CHECK_FILL,
    col,
    day_cols,
)
from .reader import parse_sheet, week_sheets

NCOLS = COL_STATUS


class WorkbookLockedError(Exception):
    """Le classeur est ouvert dans Excel (ou verrouillé)."""


# --- Gabarits de style ---------------------------------------------------------


@dataclass
class RowTemplate:
    styles: list  # un StyleArray par colonne A..Q
    height: float | None


@dataclass
class Templates:
    header: list[RowTemplate]  # lignes 1 à 3
    cinema: RowTemplate
    film: RowTemplate
    no_avp: RowTemplate
    widths: dict[str, float]


def _row_template(ws: Worksheet, r: int) -> RowTemplate:
    styles = [copy(ws.cell(r, c)._style) for c in range(1, NCOLS + 1)]
    h = ws.row_dimensions[r].height if r in ws.row_dimensions else None
    return RowTemplate(styles, h)


def _templates_from(ws: Worksheet) -> Templates | None:
    parsed = parse_sheet(ws)
    cinema_row = next((c.row for c in parsed.cinemas if c.has_wall), None)
    film_row = next((r.row for c in parsed.cinemas for r in c.rows), None)
    no_avp_row = next((c.row for c in parsed.cinemas if not c.has_wall), cinema_row)
    if cinema_row is None or film_row is None:
        return None
    widths = {k: v.width for k, v in ws.column_dimensions.items() if v.width}
    return Templates(
        header=[_row_template(ws, r) for r in (1, 2, 3)],
        cinema=_row_template(ws, cinema_row),
        film=_row_template(ws, film_row),
        no_avp=_row_template(ws, no_avp_row),
        widths=widths,
    )


def _apply(ws: Worksheet, r: int, tpl: RowTemplate) -> None:
    for c, st in enumerate(tpl.styles, start=1):
        ws.cell(r, c)._style = copy(st)
    if tpl.height:
        ws.row_dimensions[r].height = tpl.height


# Mise en forme par défaut (classeur vide).
_thin = Side(style="thin")
_border = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)


def _default_style(ws: Worksheet, r: int, kind: str) -> None:
    for c in range(1, NCOLS + 1):
        cell = ws.cell(r, c)
        cell.font = Font(name=FONT_NAME, size=FONT_SIZE, bold=kind in ("days", "dates", "region"))
        cell.border = _border
        if kind == "days" and FIRST_DAY_COL <= c <= LAST_DAY_COL:
            cell.fill = PatternFill("solid", fgColor=DAY_HEADER_FILL)
        if kind in ("cinema", "no_avp") and c == COL_TITLE:
            cell.fill = PatternFill("solid", fgColor=CINEMA_FILL)
        if kind == "film" and FIRST_DAY_COL <= c <= LAST_DAY_COL:
            cell.number_format = TIME_FORMAT
        if kind == "dates":
            cell.number_format = DATE_FORMAT
            cell.alignment = Alignment(horizontal="center")
        if c == COL_CONTENT:
            cell.alignment = Alignment(horizontal="center")


# --- Écriture ------------------------------------------------------------------


def write_week(wb: Workbook, plan: WeekPlan) -> Worksheet:
    """Ajoute la feuille de la semaine en première position et la remplit.

    Lève ``ValueError`` si une feuille de cette semaine existe déjà : les
    feuilles existantes ne sont jamais modifiées ici.
    """
    name = sheet_name(plan.week_start)
    existing = {start: ws for start, ws in week_sheets(wb)}
    if plan.week_start in existing or name in wb.sheetnames:
        raise ValueError(f"La feuille « {name} » existe déjà dans le classeur.")

    tpl = None
    if existing:
        latest = max(existing)
        tpl = _templates_from(existing[latest])

    ws = wb.create_sheet(name, index=0)
    wb.active = 0
    for sheet in wb.worksheets[1:]:
        sheet.sheet_view.tabSelected = False

    # Largeurs de colonnes.
    if tpl:
        for k, w in tpl.widths.items():
            ws.column_dimensions[k].width = w
    else:
        for k, w in COLUMN_WIDTHS.items():
            ws.column_dimensions[k].width = w
    for c in range(FIRST_DAY_COL, LAST_DAY_COL + 1):
        if col(c) not in (tpl.widths if tpl else {}):
            ws.column_dimensions[col(c)].width = DAY_COLUMN_WIDTH

    # En-têtes (lignes 1 à 3).
    for i, kind in enumerate(("days", "dates", "region"), start=1):
        if tpl:
            _apply(ws, i, tpl.header[i - 1])
        else:
            _default_style(ws, i, kind)
    for d, day in enumerate(week_days(plan.week_start)):
        cs, ce = day_cols(d)
        ws.cell(1, cs, DAY_NAMES_EN[d])
        ws.cell(2, cs, datetime.combine(day, datetime.min.time()))
        ws.merge_cells(start_row=2, start_column=cs, end_row=2, end_column=ce)
    ws.cell(1, COL_STATUS, COMPLETE)
    ws.cell(3, COL_TITLE, plan.region)
    ws.cell(3, COL_CONTENT, "Content")

    r = 4
    walls = [c for c in plan.cinemas if c.has_wall]
    no_walls = [c for c in plan.cinemas if not c.has_wall]
    for cinema in walls:
        r = _write_cinema(ws, r, cinema, plan, tpl)
    for cinema in no_walls:
        _style_row(ws, r, tpl, "no_avp")
        ws.cell(r, COL_TITLE, cinema.name)
        ws.cell(r, COL_CONTENT, NO_AVP)
        r += 1

    ws.freeze_panes = "C3"
    return ws


def _style_row(ws: Worksheet, r: int, tpl: Templates | None, kind: str) -> None:
    if tpl:
        _apply(ws, r, {"cinema": tpl.cinema, "film": tpl.film, "no_avp": tpl.no_avp}[kind])
    else:
        _default_style(ws, r, kind)


def _write_cinema(ws: Worksheet, r: int, cinema: CinemaPlan, plan: WeekPlan, tpl) -> int:
    _style_row(ws, r, tpl, "cinema")
    ws.cell(r, COL_TITLE, cinema.name)
    r += 1

    if cinema.error:
        _style_row(ws, r, tpl, "film")
        _highlight_row(ws, r)
        ws.cell(r, COL_TITLE, TO_CHECK)
        ws.cell(r, COL_CONTENT, TO_CHECK)
        return r + 1

    if not cinema.rows:
        _style_row(ws, r, tpl, "film")
        ws.cell(r, FIRST_DAY_COL, NO_SHOWS)
        ws.merge_cells(start_row=r, start_column=FIRST_DAY_COL, end_row=r, end_column=LAST_DAY_COL)
        ws.cell(r, FIRST_DAY_COL).alignment = Alignment(horizontal="center")
        return r + 1

    for row in cinema.rows:
        _style_row(ws, r, tpl, "film")
        film = plan.films.get(row.film_key)
        ws.cell(r, COL_TITLE, film.sheet_title if film else row.film_key)
        content = film.content if film else None
        ws.cell(r, COL_CONTENT, content or TO_CHECK)
        if not content:
            _highlight(ws.cell(r, COL_CONTENT))
        for d, seg in row.slots.items():
            cs, ce = day_cols(d)
            if seg.all_day:
                ws.cell(r, cs, ALL_DAY)
                ws.merge_cells(start_row=r, start_column=cs, end_row=r, end_column=ce)
                ws.cell(r, cs).alignment = Alignment(horizontal="center")
                continue
            ws.cell(r, cs, seg.start).number_format = TIME_FORMAT
            if seg.end is None:
                ws.cell(r, ce, EOD)
            else:
                ws.cell(r, ce, seg.end).number_format = TIME_FORMAT
        r += 1
    return r


def _highlight(cell) -> None:
    cell.fill = PatternFill("solid", fgColor=TO_CHECK_FILL)


def _highlight_row(ws: Worksheet, r: int) -> None:
    for c in range(1, LAST_DAY_COL + 1):
        _highlight(ws.cell(r, c))


# --- Fichier : sauvegarde, verrou, enregistrement atomique ----------------------


def lock_file(path: Path) -> Path:
    """Fichier ``~$nom.xlsx`` créé par Excel quand le classeur est ouvert."""
    return path.with_name("~$" + path.name[2:] if len(path.name) > 2 else "~$" + path.name)


def is_open_in_excel(path: Path) -> bool:
    candidates = [path.with_name("~$" + path.name), lock_file(path)]
    return any(p.exists() for p in candidates)


def backup(path: Path, now: datetime | None = None) -> Path:
    """Copie horodatée dans ``Sauvegardes/`` à côté du classeur."""
    now = now or datetime.now()
    folder = path.parent / "Sauvegardes"
    folder.mkdir(exist_ok=True)
    dest = folder / f"{path.stem} - {now:%Y-%m-%d %H%M%S}{path.suffix}"
    shutil.copy2(path, dest)
    return dest


def save(wb: Workbook, path: Path) -> None:
    """Enregistre via un fichier temporaire puis remplacement atomique."""
    if is_open_in_excel(path):
        raise WorkbookLockedError(str(path))
    tmp = path.with_name(f".{path.stem}.tmp{path.suffix}")
    wb.save(tmp)
    try:
        os.replace(tmp, path)
    except PermissionError as e:
        tmp.unlink(missing_ok=True)
        raise WorkbookLockedError(str(path)) from e

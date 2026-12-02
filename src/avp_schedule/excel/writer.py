"""Écriture d'une feuille de semaine, à l'identique des feuilles existantes.

* La mise en forme est recopiée depuis la feuille la plus récente : chaque
  cinéma garde la sienne (couleur, police, lien), chaque section aussi.
* Les cinémas en **saisie manuelle** sont recopiés bloc par bloc : depuis la
  semaine précédente (films et vidéos, horaires vidés), ou, quand la feuille
  de la semaine existe déjà (fichier partagé), tels que l'équipe les a saisis.
* Si le classeur n'a encore aucune feuille, une mise en forme par défaut
  équivalente est appliquée.
"""

from __future__ import annotations

import os
import shutil
from copy import copy
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.workbook.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from ..domain.models import (
    ALL_DAY,
    COMPLETE,
    EOD,
    NO_AVP,
    NO_SHOWS,
    TO_CHECK,
    WEEKDAY_NAMES_EN,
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
from .reader import ParsedCinema, ParsedSheet, _name_key, parse_sheet, sheet_week_start, week_sheets

NCOLS = COL_STATUS


class WorkbookLockedError(Exception):
    """Le classeur est ouvert dans Excel (ou verrouillé)."""


class WorkbookChangedError(Exception):
    """Le classeur a été modifié par quelqu'un d'autre pendant la préparation."""


# --- Gabarits de style ---------------------------------------------------------


@dataclass
class RowTemplate:
    styles: list  # un StyleArray par colonne A..Q
    height: float | None


@dataclass
class Templates:
    header: list[RowTemplate]  # lignes 1 à 3
    section: RowTemplate  # titre de section (« USA »)
    cinema: RowTemplate  # en-tête de cinéma par défaut
    film: RowTemplate  # ligne de film par défaut
    no_avp: RowTemplate
    widths: dict[str, float]
    by_cinema: dict[str, tuple[RowTemplate, RowTemplate | None]] = field(default_factory=dict)
    by_section: dict[str, tuple[RowTemplate, RowTemplate | None]] = field(default_factory=dict)

    def cinema_rows(self, name: str, section: str) -> tuple[RowTemplate, RowTemplate]:
        """(en-tête, ligne de film) : ceux du cinéma, sinon de sa section, sinon par défaut."""
        hit = self.by_cinema.get(_name_key(name)) or self.by_section.get(section)
        if hit:
            return hit[0], hit[1] or self.film
        return self.cinema, self.film


def _row_template(ws: Worksheet, r: int) -> RowTemplate:
    styles = [copy(ws.cell(r, c)._style) for c in range(1, NCOLS + 1)]
    h = ws.row_dimensions[r].height if r in ws.row_dimensions else None
    return RowTemplate(styles, h)


def _templates_from(ws: Worksheet, parsed: ParsedSheet | None = None) -> Templates | None:
    parsed = parsed or parse_sheet(ws)
    walls = [c for c in parsed.cinemas if c.has_wall]
    film_row = next((r.row for c in parsed.cinemas for r in c.rows), None)
    if not walls or film_row is None:
        return None
    no_avp_row = next((c.row for c in parsed.cinemas if not c.has_wall), walls[0].row)
    section_row = next((r for _, r in parsed.sections if r > 3), 3)
    widths = {k: v.width for k, v in ws.column_dimensions.items() if v.width}
    tpl = Templates(
        header=[_row_template(ws, r) for r in (1, 2, 3)],
        section=_row_template(ws, section_row),
        cinema=_row_template(ws, walls[0].row),
        film=_row_template(ws, film_row),
        no_avp=_row_template(ws, no_avp_row),
        widths=widths,
    )
    for c in parsed.cinemas:
        pair = (_row_template(ws, c.row), _row_template(ws, c.rows[0].row) if c.rows else None)
        tpl.by_cinema[_name_key(c.name)] = pair
        if c.has_wall:
            tpl.by_section.setdefault(c.section, pair)
    return tpl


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
        cell.font = Font(name=FONT_NAME, size=FONT_SIZE,
                         bold=kind in ("days", "dates", "region", "section"))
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


# --- Copie de blocs (cinémas en saisie manuelle) -----------------------------------


def _copy_rows(src: Worksheet, rows: list[int], dst: Worksheet, start: int, *, clear_times: bool) -> int:
    """Recopie des lignes (valeurs, styles, liens, fusions sur une ligne). Renvoie la ligne suivante."""
    merges = [m for m in src.merged_cells.ranges if m.min_row == m.max_row and m.min_row in rows]
    r = start
    for src_row in rows:
        for c in range(1, NCOLS + 1):
            s = src.cell(src_row, c)
            d = dst.cell(r, c)
            d._style = copy(s._style)
            time_col = FIRST_DAY_COL <= c <= LAST_DAY_COL or c == COL_STATUS
            if clear_times and time_col:
                continue
            d.value = s.value
            if s.hyperlink is not None:
                d.hyperlink = copy(s.hyperlink)
        if src_row in src.row_dimensions and src.row_dimensions[src_row].height:
            dst.row_dimensions[r].height = src.row_dimensions[src_row].height
        if not clear_times:
            for m in merges:
                if m.min_row == src_row:
                    dst.merge_cells(start_row=r, start_column=m.min_col, end_row=r, end_column=m.max_col)
        r += 1
    return r


# --- Écriture ------------------------------------------------------------------


def write_week(wb: Workbook, plan: WeekPlan) -> Worksheet:
    """Écrit la feuille de la semaine et la renvoie.

    * Nouvelle semaine : la feuille est ajoutée en première position ; lève
      ``ValueError`` si elle existe déjà.
    * ``plan.update_existing`` : la feuille existante est reconstruite à la même
      place. Seuls les cinémas automatiques sont recalculés ; les blocs des
      cinémas en saisie manuelle sont repris tels que l'équipe les a remplis.
    """
    sheets = week_sheets(wb)
    existing = next((ws for start, ws in sheets if start == plan.week_start), None)
    name = sheet_name(plan.week_start, plan.sheet_separator)

    if existing is not None and not plan.update_existing:
        raise ValueError(f"La feuille « {existing.title.strip()} » existe déjà dans le classeur.")
    if existing is None and name in wb.sheetnames:
        raise ValueError(f"Une feuille « {name} » existe déjà dans le classeur.")

    # Source de la mise en forme et des blocs manuels.
    if existing is not None:
        source, keep_manual_times = existing, True
    else:
        older = [ws for start, ws in sheets if start < plan.week_start]
        source = older[0] if older else (sheets[0][1] if sheets else None)
        keep_manual_times = False
    parsed_source = parse_sheet(source) if source is not None else None
    tpl = _templates_from(source, parsed_source) if source is not None else None

    index = wb.worksheets.index(existing) if existing is not None else 0
    title = existing.title if existing is not None else name
    ws = wb.create_sheet(f"{title}~new" if existing is not None else title, index=index)

    # Largeurs de colonnes.
    widths = tpl.widths if tpl else {}
    for k, w in (widths or COLUMN_WIDTHS).items():
        ws.column_dimensions[k].width = w
    for c in range(FIRST_DAY_COL, LAST_DAY_COL + 1):
        if col(c) not in widths:
            ws.column_dimensions[col(c)].width = DAY_COLUMN_WIDTH

    # En-têtes (lignes 1 à 3).
    for i, kind in enumerate(("days", "dates", "region"), start=1):
        if tpl:
            _apply(ws, i, tpl.header[i - 1])
        else:
            _default_style(ws, i, kind)
    for d, day in enumerate(week_days(plan.week_start)):
        cs, ce = day_cols(d)
        ws.cell(1, cs, WEEKDAY_NAMES_EN[day.weekday()])
        ws.cell(2, cs, datetime.combine(day, datetime.min.time()))
        ws.merge_cells(start_row=2, start_column=cs, end_row=2, end_column=ce)
    ws.cell(1, COL_STATUS, COMPLETE)
    ws.cell(3, COL_CONTENT, "Content")

    r = 4
    for i, (section, cinemas) in enumerate(plan.by_section()):
        if i == 0:
            ws.cell(3, COL_TITLE, section)
        else:
            if tpl:
                _apply(ws, r, tpl.section)
            else:
                _default_style(ws, r, "section")
            ws.cell(r, COL_TITLE, section)
            r += 1
        walls = [c for c in cinemas if c.has_wall]
        others = [c for c in cinemas if not c.has_wall]
        for cinema in walls:
            r = _write_cinema(ws, r, cinema, plan, tpl, parsed_source, source, keep_manual_times)
        for cinema in others:
            if tpl:
                _apply(ws, r, tpl.by_cinema.get(_name_key(cinema.name), (tpl.no_avp, None))[0])
            else:
                _default_style(ws, r, "no_avp")
            _write_name(ws, r, cinema)
            ws.cell(r, COL_CONTENT, NO_AVP)
            r += 1

    ws.freeze_panes = "C3"
    if existing is not None:
        wb.remove(existing)
        ws.title = title
    wb.active = wb.worksheets.index(ws)
    for sheet in wb.worksheets:
        sheet.sheet_view.tabSelected = sheet is ws
    return ws


def _write_name(ws: Worksheet, r: int, cinema: CinemaPlan) -> None:
    cell = ws.cell(r, COL_TITLE, cinema.name)
    if cinema.url:
        cell.hyperlink = cinema.url


def _write_cinema(ws, r, cinema: CinemaPlan, plan: WeekPlan, tpl, parsed_source, source, keep_times) -> int:
    head_tpl, film_tpl = tpl.cinema_rows(cinema.name, cinema.section) if tpl else (None, None)

    def style(row: int, kind: str) -> None:
        if tpl:
            _apply(ws, row, head_tpl if kind == "cinema" else film_tpl)
        else:
            _default_style(ws, row, kind)

    style(r, "cinema")
    _write_name(ws, r, cinema)
    r += 1

    if cinema.manual:
        block: ParsedCinema | None = parsed_source.cinema(cinema.name) if parsed_source else None
        if block is not None and block.end_row > block.row:
            rows = list(range(block.row + 1, block.end_row + 1))
            return _copy_rows(source, rows, ws, r, clear_times=not keep_times)
        for mr in cinema.manual_rows:
            style(r, "film")
            ws.cell(r, COL_TITLE, mr.title)
            ws.cell(r, COL_CONTENT, mr.content)
            r += 1
        return r

    if cinema.error:
        style(r, "film")
        _highlight_row(ws, r)
        ws.cell(r, COL_TITLE, TO_CHECK)
        ws.cell(r, COL_CONTENT, TO_CHECK)
        return r + 1

    if not cinema.rows:
        style(r, "film")
        ws.cell(r, FIRST_DAY_COL, NO_SHOWS)
        ws.merge_cells(start_row=r, start_column=FIRST_DAY_COL, end_row=r, end_column=LAST_DAY_COL)
        ws.cell(r, FIRST_DAY_COL).alignment = Alignment(horizontal="center")
        return r + 1

    for row in cinema.rows:
        style(r, "film")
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


def file_stamp(path: Path) -> float:
    """Date de modification du fichier (détection d'une modification concurrente)."""
    return path.stat().st_mtime


def save(wb: Workbook, path: Path, *, expected_stamp: float | None = None) -> None:
    """Enregistre via un fichier temporaire puis remplacement atomique.

    ``expected_stamp`` : date du fichier au moment où il a été lu. Si quelqu'un
    l'a enregistré entre-temps (fichier partagé), on n'écrase pas son travail.
    """
    if is_open_in_excel(path):
        raise WorkbookLockedError(str(path))
    if expected_stamp is not None and abs(file_stamp(path) - expected_stamp) > 1e-6:
        raise WorkbookChangedError(str(path))
    tmp = path.with_name(f".{path.stem}.tmp{path.suffix}")
    wb.save(tmp)
    try:
        os.replace(tmp, path)
    except PermissionError as e:
        tmp.unlink(missing_ok=True)
        raise WorkbookLockedError(str(path)) from e

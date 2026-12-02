"""Lecture des feuilles existantes du classeur.

Sert à : retrouver la dernière semaine, apprendre la vidéo utilisée pour chaque
film (historique), reprendre les cinémas en saisie manuelle, retrouver les
sites des cinémas, et signaler les saisies non canoniques.

Structure reconnue (classeur France comme classeur multi-sections) ::

    ligne 1   noms des jours            ligne 2   dates
    ligne 3   titre de la 1re section (« France », « EMEA »…) + « Content »
    puis, pour chaque cinéma : une ligne colorée (nom, lien éventuel)
    suivie de ses lignes de films ; d'autres titres de section (« USA »)
    peuvent apparaître plus bas (gras, sans couleur).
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
from .layout import COL_CONTENT, COL_STATUS, COL_TITLE, FIRST_DATA_ROW, day_cols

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
    url: str | None = None
    section: str = ""
    end_row: int = 0  # dernière ligne du bloc (en-tête compris)


@dataclass
class ParsedSheet:
    name: str
    week_start: date | None
    region: str | None  # titre de la 1re section (A3)
    cinemas: list[ParsedCinema] = field(default_factory=list)
    anomalies: list[str] = field(default_factory=list)
    sections: list[tuple[str, int]] = field(default_factory=list)  # (titre, ligne)

    def cinema(self, name: str) -> ParsedCinema | None:
        key = _name_key(name)
        return next((c for c in self.cinemas if _name_key(c.name) == key), None)


_TIME_TEXT = re.compile(r"^\s*(\d{1,2})[:h.](\d{2})\s*([AaPp][Mm])?\s*$")
_HYPERLINK = re.compile(r'^=\s*HYPERLINK\(\s*"([^"]*)"\s*(?:[,;]\s*"([^"]*)")?\s*\)\s*$', re.I)


def _name_key(name: str) -> str:
    return re.sub(r"\s+", " ", name.replace("\xa0", " ")).strip().lower()


def split_hyperlink(value) -> tuple[str | None, str | None]:
    """``=HYPERLINK("url","Nom")`` → (Nom, url) ; texte simple → (texte, None)."""
    s = _str(value)
    if not s:
        return None, None
    m = _HYPERLINK.match(s)
    if m:
        return (m.group(2) or m.group(1)).strip(), m.group(1).strip()
    return s, None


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


def _colored(cell) -> bool:
    """Fond plein d'une couleur autre que le blanc (en-tête de cinéma)."""
    f = cell.fill
    if f is None or f.fill_type != "solid":
        return False
    c = f.fgColor
    if c is None:
        return False
    if c.type == "rgb":
        return isinstance(c.rgb, str) and c.rgb.upper() not in ("FFFFFFFF", "00000000", "00FFFFFF")
    if c.type == "theme":
        return c.theme not in (0, 1)  # 0/1 : fond / texte du thème (blanc, noir)
    return c.type == "indexed" and c.indexed not in (9, 64)


def _bold(cell) -> bool:
    return bool(cell.font and cell.font.b)


def _reference_year(ws: Worksheet) -> int:
    v = ws.cell(2, 3).value
    if isinstance(v, (datetime, date)):
        return v.year
    return date.today().year


def sheet_week_start(ws: Worksheet) -> date | None:
    v = ws.cell(2, 3).value
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    return parse_sheet_name(ws.title, _reference_year(ws))


def _row_info(ws: Worksheet, r: int, sheet: ParsedSheet):
    raw_a = ws.cell(r, COL_TITLE).value
    a, url = split_hyperlink(raw_a)
    cell_a = ws.cell(r, COL_TITLE)
    if cell_a.hyperlink is not None and cell_a.hyperlink.target:
        url = url or cell_a.hyperlink.target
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
                sheet.anomalies.append(f"{ws.title.strip()} ligne {r} : « {raw} » → « {parsed} »")
    return a, url, b, slots, notes


def parse_sheet(ws: Worksheet, contents: list[str] | None = None) -> ParsedSheet:
    contents = contents or []
    region, _ = split_hyperlink(ws.cell(3, COL_TITLE).value)
    sheet = ParsedSheet(ws.title, sheet_week_start(ws), region)
    section = region or ""
    if region:
        sheet.sections.append((region, 3))
    current: ParsedCinema | None = None
    infos = {r: _row_info(ws, r, sheet) for r in range(FIRST_DATA_ROW, ws.max_row + 1)}

    def is_film(r: int) -> bool:
        if r not in infos:
            return False
        a, _, b, slots, _ = infos[r]
        return bool(a) and (bool(b) and canonical_cell(b) != NO_AVP or bool(slots))

    def next_nonempty(r: int) -> int | None:
        for k in range(r + 1, ws.max_row + 1):
            a, _, b, slots, notes = infos[k]
            if a or b or slots or notes:
                return k
        return None

    for r in range(FIRST_DATA_ROW, ws.max_row + 1):
        a, url, b, slots, notes = infos[r]
        status = _str(ws.cell(r, COL_STATUS).value)
        if status and status != COMPLETE and canonical_cell(status) == COMPLETE:
            sheet.anomalies.append(f"{ws.title.strip()} ligne {r} : « {status} » → « {COMPLETE} »")
        if not a and not b and not slots and not notes:
            continue
        cell_a = ws.cell(r, COL_TITLE)
        no_avp = bool(b) and canonical_cell(b) == NO_AVP

        kind = "film"
        if a and (no_avp or (_colored(cell_a) and not b and not slots)):
            kind = "cinema"
        elif a and not slots and not b:
            nxt = next_nonempty(r)
            if _bold(cell_a) and not _colored(cell_a) and (nxt is None or not is_film(nxt)):
                kind = "section"
            elif nxt is not None and is_film(nxt):
                kind = "cinema"
            else:
                kind = "note"
        elif not a:
            kind = "note"

        if kind == "section":
            section = a
            sheet.sections.append((a, r))
            current = None
            continue
        if kind == "cinema":
            current = ParsedCinema(r, a, has_wall=not no_avp, url=url, section=section, end_row=r)
            sheet.cinemas.append(current)
            current.notes.extend(notes)
            continue
        if current is None:
            continue
        current.end_row = r
        if kind == "note":
            current.notes.extend([a] if a else [])
            current.notes.extend(notes)
            continue
        content = b
        if b:
            canon = canonical_content(b, contents) if contents else canonical_cell(b)
            if canon != b:
                sheet.anomalies.append(f"{ws.title.strip()} ligne {r} : vidéo « {b} » → « {canon} »")
            content = canon
        current.rows.append(ParsedRow(r, a, content, slots, status))
        current.notes.extend(notes)
    return sheet


def _str(v) -> str | None:
    if v is None:
        return None
    s = str(v).replace("\xa0", " ").strip()
    return s or None


def week_sheets(wb: Workbook) -> list[tuple[date, Worksheet]]:
    """Feuilles de semaine du classeur, de la plus récente à la plus ancienne."""
    out = []
    for ws in wb.worksheets:
        start = sheet_week_start(ws)
        if start:
            out.append((start, ws))
    out.sort(key=lambda x: x[0], reverse=True)
    return out


def load(path: Path) -> Workbook:
    """Charge le classeur pour le modifier (toujours une copie fraîche)."""
    return load_workbook(path)


_CACHE: dict[str, tuple[float, int, Workbook]] = {}


def load_cached(path: Path) -> Workbook:
    """Classeur en lecture seule, gardé en mémoire tant que le fichier ne change pas.

    Un grand classeur peut demander plusieurs secondes à charger : les écrans
    qui ne font que lire (accueil, préparation) partagent ce chargement. Ne
    jamais modifier le classeur renvoyé : utiliser ``load`` pour écrire.
    """
    st = Path(path).stat()
    key = str(Path(path).resolve())
    hit = _CACHE.get(key)
    if hit and hit[0] == st.st_mtime and hit[1] == st.st_size:
        return hit[2]
    wb = load_workbook(path)
    _CACHE.clear()  # un seul classeur gardé : la mémoire reste raisonnable
    _CACHE[key] = (st.st_mtime, st.st_size, wb)
    return wb


def learn_history(wb: Workbook, contents: list[str]) -> dict[str, str]:
    """Titre du classeur → vidéo, la plus récente l'emportant."""
    hist: dict[str, str] = {}
    for _, ws in reversed(week_sheets(wb)):  # du plus ancien au plus récent
        for c in parse_sheet(ws, contents).cinemas:
            for r in c.rows:
                if r.content and r.content != NO_AVP:
                    hist[r.title] = r.content
    return hist

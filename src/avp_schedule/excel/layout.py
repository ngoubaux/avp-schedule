"""Disposition du classeur « AVP Schedule » (colonnes, couleurs, formats)."""

from __future__ import annotations

from openpyxl.utils import get_column_letter

COL_TITLE = 1  # A
COL_CONTENT = 2  # B
FIRST_DAY_COL = 3  # C (mercredi, début)
COL_STATUS = 17  # Q
HEADER_ROWS = 3
FIRST_DATA_ROW = 4

CINEMA_FILL = "FF92D050"
DAY_HEADER_FILL = "FFA9D08E"
TO_CHECK_FILL = "FFFFC000"
TIME_FORMAT = "h:mm AM/PM"
DATE_FORMAT = "d-mmm"
FONT_NAME = "Calibri"
FONT_SIZE = 13

COLUMN_WIDTHS = {"A": 38.0, "B": 20.86, "Q": 19.86}
DAY_COLUMN_WIDTH = 14.43


def day_cols(day: int) -> tuple[int, int]:
    """Colonnes (début, fin) d'un jour (0 = mercredi)."""
    start = FIRST_DAY_COL + 2 * day
    return start, start + 1


def col(c: int) -> str:
    return get_column_letter(c)


LAST_DAY_COL = day_cols(6)[1]  # P

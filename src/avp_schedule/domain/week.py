"""Semaines de cinéma : du mercredi au mardi."""

from __future__ import annotations

import re
from datetime import date, timedelta

WEDNESDAY = 2  # date.weekday()


def week_start_for(d: date) -> date:
    """Le mercredi qui ouvre la semaine de cinéma contenant ``d``."""
    return d - timedelta(days=(d.weekday() - WEDNESDAY) % 7)


def week_days(start: date) -> list[date]:
    return [start + timedelta(days=i) for i in range(7)]


def sheet_name(start: date) -> str:
    """Nom de feuille ``JJ.MM - JJ.MM`` (ex. ``25.11 - 01.12``)."""
    end = start + timedelta(days=6)
    return f"{start:%d.%m} - {end:%d.%m}"


_SHEET_RE = re.compile(r"^\s*(\d{1,2})\.(\d{1,2})\s*-\s*(\d{1,2})\.(\d{1,2})\s*$")


def parse_sheet_name(name: str, reference_year: int) -> date | None:
    """Retrouve le mercredi d'une feuille à partir de son nom.

    L'année n'est pas dans le nom : on prend celle qui place la date au plus
    près de ``reference_year`` (utile en décembre / janvier).
    """
    m = _SHEET_RE.match(name)
    if not m:
        return None
    day, month = int(m.group(1)), int(m.group(2))
    candidates = []
    for y in (reference_year - 1, reference_year, reference_year + 1):
        try:
            candidates.append(date(y, month, day))
        except ValueError:
            continue
    if not candidates:
        return None
    mid = date(reference_year, 7, 1)
    return min(candidates, key=lambda c: abs((c - mid).days))


def french_label(start: date) -> str:
    """« du mercredi 9 au mardi 15 décembre 2026 »."""
    months = [
        "janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre",
    ]
    end = start + timedelta(days=6)
    if start.month == end.month:
        return f"du mercredi {start.day} au mardi {end.day} {months[end.month - 1]} {end.year}"
    return (
        f"du mercredi {start.day} {months[start.month - 1]} "
        f"au mardi {end.day} {months[end.month - 1]} {end.year}"
    )

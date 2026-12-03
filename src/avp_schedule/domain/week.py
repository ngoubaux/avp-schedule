"""Semaines de cinéma : 7 jours à partir d'un jour fixe (mercredi en France, jeudi ailleurs)."""

from __future__ import annotations

import re
from datetime import date, timedelta

WEDNESDAY = 2  # date.weekday()


def week_start_for(d: date, start_day: int = WEDNESDAY) -> date:
    """Le premier jour de la semaine de cinéma contenant ``d`` (``start_day`` : 0 = lundi)."""
    return d - timedelta(days=(d.weekday() - start_day) % 7)


def week_days(start: date) -> list[date]:
    return [start + timedelta(days=i) for i in range(7)]


def sheet_name(start: date, separator: str = " - ") -> str:
    """Nom de feuille ``JJ.MM - JJ.MM`` (ex. ``25.11 - 01.12``, ou ``26.11-02.12``)."""
    end = start + timedelta(days=6)
    return f"{start:%d.%m}{separator}{end:%d.%m}"


def detect_separator(name: str) -> str:
    """Séparateur utilisé dans un nom de feuille existant."""
    m = re.match(r"^\s*\d{1,2}\.\d{1,2}(\s*-\s*)\d{1,2}\.\d{1,2}", name)
    return m.group(1) if m else " - "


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
    """« du mercredi 9 au mardi 15 décembre 2026 » (jours réels de la semaine)."""
    months = [
        "janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre",
    ]
    days = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
    end = start + timedelta(days=6)
    d1, d2 = days[start.weekday()], days[end.weekday()]
    if start.month == end.month:
        return f"du {d1} {start.day} au {d2} {end.day} {months[end.month - 1]} {end.year}"
    return (
        f"du {d1} {start.day} {months[start.month - 1]} "
        f"au {d2} {end.day} {months[end.month - 1]} {end.year}"
    )


EN_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
EN_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
             "September", "October", "November", "December"]


def english_date(d: date) -> str:
    """« Wednesday 2 December 2026 » (indépendant de la langue du système)."""
    return f"{EN_DAYS[d.weekday()]} {d.day} {EN_MONTHS[d.month - 1]} {d.year}"


def english_label(start: date) -> str:
    """« Wednesday 2 – Tuesday 8 December 2026 » (PDF à partager, en anglais)."""
    end = start + timedelta(days=6)
    d1, d2 = EN_DAYS[start.weekday()], EN_DAYS[end.weekday()]
    if start.month == end.month:
        return f"{d1} {start.day} – {d2} {end.day} {EN_MONTHS[end.month - 1]} {end.year}"
    return f"{d1} {start.day} {EN_MONTHS[start.month - 1]} – {d2} {end.day} {EN_MONTHS[end.month - 1]} {end.year}"


def week_label(start: date) -> str:
    """Libellé de la semaine dans la langue de l'interface."""
    from ..i18n import is_english

    return english_label(start) if is_english() else french_label(start)

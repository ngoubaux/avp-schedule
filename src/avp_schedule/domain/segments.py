"""Règle de calcul des plages du mur d'images.

Règle métier (validée) : pour un cinéma et un jour, on trie les séances Dolby
Cinema ``S1 … Sn``. La séance ``Si`` du film ``Fi`` donne une plage

* début = ``Si − X``
* fin   = ``S(i+1) − X`` (X avant la séance Dolby suivante, quel que soit son
  film), ou ``eod`` pour la dernière séance de la journée.

Les séances consécutives d'un même film sont fusionnées en une seule plage.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, time, timedelta  # noqa: F401

from .models import Row, Segment, Showtime
from ..i18n import tr

MIDNIGHT = time(0, 0)


def _minus(t: datetime, lead: timedelta, day: date) -> datetime:
    """``t − lead``, sans descendre avant minuit du jour de la plage."""
    return max(t - lead, datetime.combine(day, MIDNIGHT))


def compute_day_segments(
    showtimes: list[Showtime],
    lead_minutes: int,
    day: date,
    *,
    all_day: bool = False,
) -> tuple[list[Segment], list[str]]:
    """Calcule les plages d'une journée.

    Retourne ``(plages, avertissements)``. Les avertissements sont rédigés pour
    une personne non technique.
    """
    warnings: list[str] = []
    if not showtimes:
        return [], warnings

    lead = timedelta(minutes=lead_minutes)
    shows = sorted(showtimes, key=lambda s: s.starts_at)

    # Fusion des séances consécutives d'un même film : on ne garde que la
    # première séance de chaque « bloc ».
    blocks: list[Showtime] = []
    for s in shows:
        if blocks and blocks[-1].film_key == s.film_key:
            continue
        blocks.append(s)

    if all_day and len(blocks) == 1:
        return [Segment(blocks[0].film_key, None, None, all_day=True)], warnings

    segments: list[Segment] = []
    for i, s in enumerate(blocks):
        start = _minus(s.starts_at, lead, day)
        end = _minus(blocks[i + 1].starts_at, lead, day) if i + 1 < len(blocks) else None
        if end is not None and end <= start:
            warnings.append(
                tr("{day:%d/%m} : deux séances très rapprochées ({starts_at:%H:%M} et {starts_at2:%H:%M}), une plage a été supprimée", day=day, starts_at=s.starts_at, starts_at2=blocks[i + 1].starts_at)
            )
            continue
        segments.append(Segment(s.film_key, start.time(), end.time() if end else None))

    # Après une suppression, deux plages voisines peuvent concerner le même
    # film : on les fusionne.
    merged: list[Segment] = []
    for seg in segments:
        if merged and merged[-1].film_key == seg.film_key:
            prev = merged.pop()
            seg = Segment(seg.film_key, prev.start, seg.end)
        merged.append(seg)
    return merged, warnings


def group_by_day(
    showtimes: list[Showtime], week_start: date, day_cutoff_hour: int = 4
) -> dict[int, list[Showtime]]:
    """Range les séances par jour de la semaine (0 = mercredi).

    Une séance avant ``day_cutoff_hour`` (ex. 00:30) appartient à la journée de
    cinéma précédente, comme sur un programme papier.
    """
    by_day: dict[int, list[Showtime]] = defaultdict(list)
    for s in showtimes:
        d = s.starts_at.date()
        if s.starts_at.hour < day_cutoff_hour:
            d -= timedelta(days=1)
        idx = (d - week_start).days
        if 0 <= idx < 7:
            by_day[idx].append(s)
    return by_day


def layout_rows(segments_by_day: dict[int, list[Segment]]) -> list[Row]:
    """Range les plages de la semaine en lignes de classeur.

    Comme dans le classeur fait à la main : une ligne par film, réutilisée d'un
    jour à l'autre, en gardant l'ordre chronologique de haut en bas pour chaque
    jour. Une plage va dans la première ligne du même film, libre ce jour-là,
    située sous la ligne de la plage précédente ; sinon une ligne est ajoutée.
    """
    rows: list[Row] = []
    for day in sorted(segments_by_day):
        last = -1
        for seg in segments_by_day[day]:
            target = None
            for i in range(last + 1, len(rows)):
                if rows[i].film_key == seg.film_key and day not in rows[i].slots:
                    target = i
                    break
            if target is None:
                rows.append(Row(seg.film_key))
                target = len(rows) - 1
            rows[target].slots[day] = seg
            last = target
    return rows


def plan_cinema_rows(
    showtimes: list[Showtime],
    week_start: date,
    lead_minutes: int,
    *,
    all_day: bool = False,
    day_cutoff_hour: int = 4,
) -> tuple[list[Row], list[str]]:
    """Séances d'une semaine → lignes du classeur, avec avertissements."""
    by_day = group_by_day(showtimes, week_start, day_cutoff_hour)
    segs: dict[int, list[Segment]] = {}
    warnings: list[str] = []
    for day, shows in by_day.items():
        d = week_start + timedelta(days=day)
        s, w = compute_day_segments(shows, lead_minutes, d, all_day=all_day)
        if s:
            segs[day] = s
        warnings.extend(w)
    return layout_rows(segs), warnings

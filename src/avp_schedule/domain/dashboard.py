"""Données de l'accueil : état des dernières semaines et semaine à préparer."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from .planning_view import from_sheet
from .week import week_start_for


@dataclass
class WeekSummary:
    start: date
    title: str  # nom de la feuille
    films: list[str] = field(default_factory=list)
    contents: list[str] = field(default_factory=list)  # vidéos utilisées, pour la petite frise
    programmed: int = 0  # cinémas avec des horaires
    walls: int = 0  # cinémas avec mur d'images
    to_complete: int = 0  # cinémas avec mur mais sans horaires

    @property
    def complete(self) -> bool:
        return self.walls > 0 and self.to_complete == 0


def summarize(parsed) -> WeekSummary:
    view = from_sheet(parsed)
    walls = [c for c in view.cinemas if c.has_wall]
    films: list[str] = []
    for c in walls:
        for bl in c.days.values():
            for b in bl:
                if b.film not in films:
                    films.append(b.film)
    # Un cinéma « sans séance Dolby » cette semaine (note dans la feuille) n'est pas à compléter.
    to_complete = sum(1 for c in walls if c.empty and not c.remarks)
    return WeekSummary(
        start=view.week_start, title=parsed.name.strip(), films=films, contents=view.contents(),
        programmed=sum(not c.empty for c in walls), walls=len(walls), to_complete=to_complete,
    )


def recent_weeks(sheets, limit: int = 4, contents: list[str] | None = None) -> list[WeekSummary]:
    """Les ``limit`` dernières semaines du classeur (``reader.week_sheets``), de la plus récente."""
    from ..excel import reader

    return [summarize(reader.parse_sheet(ws, contents)) for _, ws in sheets[:limit]]


def next_week(sheets, start_day: int, today: date | None = None) -> date:
    """Semaine à préparer : celle qui suit la plus récente du classeur."""
    today = today or date.today()
    if sheets:
        return sheets[0][0] + timedelta(days=7)
    return week_start_for(today, start_day)


def estimate_requests(auto_cinemas: int, pro: bool | None = True, per_cinema: int = 23, page: int = 50) -> int:
    """Estimation du nombre de requêtes pour préparer une semaine (affichée à l'accueil)."""
    if auto_cinemas <= 0:
        return 0
    if pro is False:
        return auto_cinemas * 9  # lecture cinéma par cinéma, pages de 50 séances
    batches = -(-auto_cinemas // 50)
    return max(batches, -(-auto_cinemas * per_cinema // page))

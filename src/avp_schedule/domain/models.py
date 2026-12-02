"""Modèles métier, indépendants d'Excel, de l'API et de l'interface."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time

# Nombre de jours d'une semaine de cinéma (mercredi → mardi).
WEEK_DAYS = 7
DAY_NAMES_EN = ["Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "Monday", "Tuesday"]
DAY_NAMES_FR = ["Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche", "Lundi", "Mardi"]

# Vocabulaire canonique écrit dans le classeur.
EOD = "eod"
ALL_DAY = "All Day"
NO_AVP = "NO AVP"
NO_SHOWS = "No shows in Dolby Cinema"
TO_CHECK = "TO CHECK"
COMPLETE = "Complete"


@dataclass(frozen=True)
class Showtime:
    """Une séance Dolby Cinema, à l'heure locale du cinéma."""

    starts_at: datetime
    film_key: str  # identifiant stable du film (tmdb:<id> ou movie:<id>)


@dataclass(frozen=True)
class Segment:
    """Une plage d'affichage du mur pour un film, sur une journée.

    ``end`` vaut ``None`` pour « jusqu'à la fin de journée » (eod).
    ``all_day`` est vrai quand la plage est écrite « All Day ».
    """

    film_key: str
    start: time | None
    end: time | None
    all_day: bool = False


@dataclass
class Row:
    """Une ligne du classeur : un film, et sa plage éventuelle pour chaque jour."""

    film_key: str
    slots: dict[int, Segment] = field(default_factory=dict)  # index du jour (0 = mercredi)


@dataclass
class FilmInfo:
    """Ce qu'on sait d'un film, et ce qu'on écrira dans le classeur."""

    key: str
    title: str  # titre affiché par l'API (souvent français)
    sheet_title: str  # titre écrit en colonne A (titre international)
    content: str | None = None  # vidéo du mur (colonne B)
    suggested_content: str | None = None
    suggestion_reason: str = ""
    is_new: bool = True  # film jamais validé auparavant
    original_title: str | None = None
    year: int | None = None
    duration_min: int | None = None
    genres: list[str] = field(default_factory=list)
    synopsis: str | None = None
    poster_url: str | None = None
    tmdb_id: int | None = None


@dataclass
class CinemaPlan:
    """Le planning calculé d'un cinéma pour une semaine."""

    name: str
    has_wall: bool = True
    rows: list[Row] = field(default_factory=list)
    showtimes: list[Showtime] = field(default_factory=list)
    error: str | None = None  # message lisible si la récupération a échoué
    warnings: list[str] = field(default_factory=list)

    @property
    def status(self) -> str:
        if not self.has_wall:
            return "no_wall"
        if self.error:
            return "error"
        if not self.rows:
            return "no_shows"
        return "ok"


@dataclass
class WeekPlan:
    """Tout ce qu'il faut pour écrire la feuille d'une semaine."""

    region: str
    week_start: date  # un mercredi
    cinemas: list[CinemaPlan] = field(default_factory=list)
    films: dict[str, FilmInfo] = field(default_factory=dict)
    lead_minutes: int = 15

    @property
    def warnings(self) -> list[str]:
        out: list[str] = []
        for c in self.cinemas:
            out.extend(f"{c.name} : {w}" for w in c.warnings)
            if c.error:
                out.append(f"{c.name} : {c.error}")
        return out

    def films_missing_content(self) -> list[FilmInfo]:
        used = {r.film_key for c in self.cinemas for r in c.rows}
        return [f for k, f in self.films.items() if k in used and not f.content]

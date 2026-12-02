"""Configuration de l'application et catalogue des films validés.

Les fichiers sont stockés dans le dossier applicatif du système (jamais à côté
de l'exécutable) :

* ``config.yaml`` : région, cinémas, avance d'affichage, bibliothèque de vidéos
* ``films.yaml``  : vidéo choisie pour chaque film, mémorisée d'une semaine à l'autre
"""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from platformdirs import user_cache_dir, user_config_dir, user_log_dir
from pydantic import BaseModel, Field

from ..domain.content import (
    DEFAULT_CONTENTS,
    DEFAULT_FALLBACK_CONTENT,
    DEFAULT_GENRE_RULES,
    title_key,
)

APP_NAME = "AVP Schedule"
APP_AUTHOR = "AVP"


def config_dir() -> Path:
    override = os.environ.get("AVP_SCHEDULE_HOME")
    p = Path(override) if override else Path(user_config_dir(APP_NAME, APP_AUTHOR))
    p.mkdir(parents=True, exist_ok=True)
    return p


def cache_dir() -> Path:
    override = os.environ.get("AVP_SCHEDULE_HOME")
    p = Path(override) / "cache" if override else Path(user_cache_dir(APP_NAME, APP_AUTHOR))
    p.mkdir(parents=True, exist_ok=True)
    return p


def log_dir() -> Path:
    override = os.environ.get("AVP_SCHEDULE_HOME")
    p = Path(override) / "logs" if override else Path(user_log_dir(APP_NAME, APP_AUTHOR))
    p.mkdir(parents=True, exist_ok=True)
    return p


class CinemaConfig(BaseModel):
    name: str  # nom tel qu'écrit dans le classeur
    api_id: str | None = None  # identifiant API Cinéma (jamais montré à l'utilisateur)
    api_label: str | None = None  # nom et ville côté API, pour l'affichage
    has_wall: bool = True
    lead_minutes: int | None = None  # surcharge de l'avance d'affichage


class GenreRule(BaseModel):
    genres: list[str]
    content: str


class AppConfig(BaseModel):
    region: str = "France"
    country: str = "FR"
    lead_minutes: int = 15
    all_day_enabled: bool = False
    day_cutoff_hour: int = 4
    cinemas: list[CinemaConfig] = Field(default_factory=list)
    contents: list[str] = Field(default_factory=lambda: list(DEFAULT_CONTENTS))
    genre_rules: list[GenreRule] = Field(
        default_factory=lambda: [GenreRule(genres=g, content=c) for g, c in DEFAULT_GENRE_RULES]
    )
    fallback_content: str = DEFAULT_FALLBACK_CONTENT
    last_workbook: str | None = None
    first_run_done: bool = False

    def lead_for(self, cinema: CinemaConfig) -> int:
        return cinema.lead_minutes if cinema.lead_minutes is not None else self.lead_minutes

    def rules_tuples(self) -> list[tuple[list[str], str]]:
        return [(r.genres, r.content) for r in self.genre_rules]

    # -- persistance --
    @classmethod
    def load(cls, path: Path | None = None) -> "AppConfig":
        path = path or config_dir() / "config.yaml"
        if not path.exists():
            return cls()
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return cls.model_validate(data)

    def save(self, path: Path | None = None) -> None:
        path = path or config_dir() / "config.yaml"
        _atomic_write(path, yaml.safe_dump(self.model_dump(), allow_unicode=True, sort_keys=False))


class FilmEntry(BaseModel):
    sheet_title: str
    content: str
    tmdb_id: int | None = None
    custom_video: bool = False


class FilmCatalog(BaseModel):
    """Films déjà validés. Clé : ``tmdb:<id>`` ou ``movie:<id>``.

    ``history`` contient les titres/vidéos relus dans les anciennes feuilles
    (sans identifiant), pour proposer la même vidéo à un film déjà programmé.
    """

    films: dict[str, FilmEntry] = Field(default_factory=dict)
    history: dict[str, str] = Field(default_factory=dict)  # title_key → vidéo
    history_titles: dict[str, str] = Field(default_factory=dict)  # title_key → titre du classeur

    def remember(self, key: str, entry: FilmEntry) -> None:
        self.films[key] = entry
        self.history[title_key(entry.sheet_title)] = entry.content
        self.history_titles[title_key(entry.sheet_title)] = entry.sheet_title

    def from_history(self, *titles: str | None) -> tuple[str, str] | None:
        """(titre du classeur, vidéo) d'un film déjà vu dans le classeur."""
        for t in titles:
            if not t:
                continue
            k = title_key(t)
            if k in self.history:
                return self.history_titles.get(k, t), self.history[k]
        return None

    @classmethod
    def load(cls, path: Path | None = None) -> "FilmCatalog":
        path = path or config_dir() / "films.yaml"
        if not path.exists():
            return cls()
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return cls.model_validate(data)

    def save(self, path: Path | None = None) -> None:
        path = path or config_dir() / "films.yaml"
        _atomic_write(path, yaml.safe_dump(self.model_dump(), allow_unicode=True, sort_keys=True))


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)

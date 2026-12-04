"""Configuration de l'application et catalogue des films validés.

Les fichiers sont stockés dans le dossier applicatif du système (jamais à côté
de l'exécutable) :

* ``config.yaml`` : région, cinémas, avance d'affichage, bibliothèque de vidéos
* ``films.yaml``  : vidéo choisie pour chaque film, mémorisée d'une semaine à l'autre
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml
from platformdirs import user_cache_dir, user_config_dir, user_log_dir
from pydantic import BaseModel, Field, model_validator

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


AUTO = "auto"  # horaires calculés avec le service des séances
MANUAL = "manual"  # saisie à la main (pays non couvert, ou choix)


class CinemaConfig(BaseModel):
    name: str  # nom tel qu'écrit dans le classeur
    api_id: str | None = None  # identifiant API Cinéma (jamais montré à l'utilisateur)
    api_label: str | None = None  # nom et ville côté API, pour l'affichage
    country: str | None = None  # pays du cinéma (renseigné à la liaison au service)
    has_wall: bool = True
    mode: str = AUTO
    url: str | None = None  # site du cinéma, pour vérifier les horaires
    lead_minutes: int | None = None  # surcharge de l'avance d'affichage
    # Salle(s) à remonter (ex. la salle Dolby Cinema, pas les salles Atmos ni Dolby Vision).
    # Vide : toutes les séances au format Dolby.
    dolby_rooms: list[str] = Field(default_factory=list)
    room_warning: str | None = None  # plusieurs salles annoncent du Dolby : salle à préciser
    # « format » : format Dolby annoncé + salles cochées ; « room » : salles cochées seules
    # (cinéma qui ne publie pas le format).
    select_by: str = "format"

    @property
    def by_room(self) -> bool:
        """Séances Dolby repérées par la salle (cinéma qui ne publie pas le format)."""
        return self.select_by == "room" and bool(self.dolby_rooms)

    @property
    def is_auto(self) -> bool:
        """Horaires calculés automatiquement (cinéma relié, mode automatique)."""
        return self.has_wall and self.mode == AUTO and bool(self.api_id)


class GenreRule(BaseModel):
    genres: list[str]
    content: str


class LinkRule(BaseModel):
    """Fin d'adresse à ajouter aux sites d'un domaine (ex. pathe.fr → /filters/tags-dolby)."""

    host: str
    suffix: str


# Pays couverts par l'API Cinéma.
COUNTRIES = {
    "FR": "France",
    "DE": "Allemagne",
    "GB": "Royaume-Uni",
    "US": "États-Unis",
    "AU": "Australie",
}


class SectionConfig(BaseModel):
    """Un bloc de la feuille, sous un titre (ex. « France », « EMEA », « USA »)."""

    name: str
    country: str | None = None  # pays des cinémas de la section, s'ils sont tous du même pays
    cinemas: list[CinemaConfig] = Field(default_factory=list)


class RegionConfig(BaseModel):
    """Une région = un classeur Excel, ses sections et leurs cinémas, repris chaque semaine."""

    name: str
    # Pays par défaut (recherche d'un cinéma). Une région peut regrouper plusieurs pays : chaque
    # section, et chaque cinéma, peut avoir le sien (voir ``country_of``).
    country: str = "FR"
    workbook: str | None = None  # chemin du classeur de la région
    sections: list[SectionConfig] = Field(default_factory=list)
    lead_minutes: int | None = None  # surcharge de l'avance par défaut
    week_start_day: int = 2  # jour de début de semaine (0 = lundi, 2 = mercredi, 3 = jeudi)
    sheet_separator: str = " - "  # « 25.11 - 01.12 » ou « 26.11-02.12 »

    @model_validator(mode="before")
    @classmethod
    def _migrate_flat_cinemas(cls, data: Any) -> Any:
        """Ancien format (liste de cinémas sans section) → une section du nom de la région."""
        if isinstance(data, dict) and "cinemas" in data and "sections" not in data:
            data = dict(data)
            cinemas = data.pop("cinemas") or []
            data["sections"] = [{"name": data.get("name") or "France", "cinemas": cinemas}]
        return data

    @property
    def workbook_path(self) -> Path | None:
        return Path(self.workbook) if self.workbook else None

    @property
    def cinemas(self) -> list[CinemaConfig]:
        """Tous les cinémas, section par section (lecture seule)."""
        return [c for s in self.sections for c in s.cinemas]

    @cinemas.setter
    def cinemas(self, value: list[CinemaConfig]) -> None:
        """Remplace la liste par une section unique (usage simple, une seule section)."""
        self.ensure_section(self.sections[0].name if self.sections else None).cinemas = list(value)
        del self.sections[1:]

    def country_of(self, cinema: CinemaConfig) -> str:
        """Pays d'un cinéma : le sien, sinon déduit de son site ou de son nom, sinon celui de
        sa section, sinon celui de la région."""
        from ..domain import countries

        if cinema.country:
            return cinema.country
        sec = self.section_of(cinema)
        return countries.guess(cinema.name, cinema.url) or (sec.country if sec else None) or self.country

    def countries(self) -> list[str]:
        """Pays des cinémas de la région, du plus représenté au moins représenté."""
        seen: dict[str, int] = {}
        for c in self.cinemas:
            k = self.country_of(c)
            seen[k] = seen.get(k, 0) + 1
        return sorted(seen, key=lambda k: -seen[k])

    def section_of(self, cinema: CinemaConfig) -> SectionConfig | None:
        return next((s for s in self.sections if any(c is cinema for c in s.cinemas)), None)

    def ensure_section(self, name: str | None = None) -> SectionConfig:
        name = name or self.name
        sec = next((s for s in self.sections if s.name == name), None)
        if sec is None:
            sec = SectionConfig(name=name)
            self.sections.append(sec)
        return sec


class AppConfig(BaseModel):
    regions: list[RegionConfig] = Field(
        default_factory=lambda: [RegionConfig(name="France", sections=[SectionConfig(name="France")])]
    )
    current_region: str | None = None
    lead_minutes: int = 15
    all_day_enabled: bool = False
    day_cutoff_hour: int = 4
    contents: list[str] = Field(default_factory=lambda: list(DEFAULT_CONTENTS))
    genre_rules: list[GenreRule] = Field(
        default_factory=lambda: [GenreRule(genres=g, content=c) for g, c in DEFAULT_GENRE_RULES]
    )
    fallback_content: str = DEFAULT_FALLBACK_CONTENT
    link_rules: list[LinkRule] = Field(default_factory=list)
    language: str | None = None  # langue de l'interface : « fr », « en », ou None (celle du système)
    theme: str = "system"  # « system », « light » ou « dark »
    font_scale: float = 1.0  # taille du texte (1.0, 1.15, 1.3)
    # Prénom affiché à l'accueil. None : celui du compte de l'ordinateur ; "" : aucun.
    user_name: str | None = None

    def display_name(self) -> str:
        if self.user_name is not None:
            return self.user_name.strip()
        from ..userinfo import system_first_name

        return system_first_name() or ""
    last_page: str = "home"  # écran rouvert au démarrage
    check_updates: bool = True  # vérifier au démarrage s'il existe une nouvelle version
    skipped_version: str | None = None  # version que l'utilisateur a choisi d'ignorer
    announced_version: str | None = None  # dernière version dont les nouveautés ont été montrées
    first_run_done: bool = False

    # -- liens des cinémas --
    def all_cinemas(self) -> list[CinemaConfig]:
        return [c for r in self.regions for c in r.cinemas]

    def find_cinema(self, name: str, region: str | None = None) -> CinemaConfig | None:
        regions = [self.get_region(region)] if region else self.regions
        key = " ".join(name.split()).casefold()
        for r in regions:
            for c in (r.cinemas if r else []):
                if " ".join(c.name.split()).casefold() == key:
                    return c
        return None

    def set_cinema_url(self, cinema: CinemaConfig, url: str | None) -> tuple[str, str, list[CinemaConfig]] | None:
        """Change le site d'un cinéma.

        Si l'utilisateur a ajouté une fin d'adresse (ex. ``/filters/tags-dolby``),
        renvoie ``(domaine, fin, autres cinémas du même site sans cette fin)`` pour
        proposer de l'appliquer à tout le réseau ; sinon ``None``.
        """
        from ..domain.links import added_suffix, host, normalize_url, with_suffix

        old, new = cinema.url, normalize_url(url)
        cinema.url = new
        suffix = added_suffix(old, new)
        if not suffix:
            return None
        h = host(new)
        others = [c for c in self.all_cinemas()
                  if c is not cinema and c.url and host(c.url) == h and with_suffix(c.url, suffix) != c.url]
        return h, suffix, others

    def add_link_rule(self, host_: str, suffix: str, apply_to: list[CinemaConfig]) -> int:
        """Retient la règle et l'applique aux cinémas donnés ; renvoie le nombre modifié."""
        from ..domain.links import with_suffix

        if not any(r.host == host_ and r.suffix == suffix for r in self.link_rules):
            self.link_rules.append(LinkRule(host=host_, suffix=suffix))
        for c in apply_to:
            c.url = with_suffix(c.url, suffix)
        return len(apply_to)

    def apply_link_rules(self, url: str | None) -> str | None:
        from ..domain.links import apply_rules

        return apply_rules(url, self.link_rules)

    @model_validator(mode="before")
    @classmethod
    def _migrate_single_region(cls, data: Any) -> Any:
        """Ancien format (une seule région à la racine) → liste de régions."""
        if not isinstance(data, dict) or "regions" in data:
            return data
        if not any(k in data for k in ("cinemas", "region", "country", "last_workbook")):
            return data
        data = dict(data)
        name = data.pop("region", None) or "France"
        region = {
            "name": name,
            "country": data.pop("country", None) or "FR",
            "workbook": data.pop("last_workbook", None),
            "sections": [{"name": name, "cinemas": data.pop("cinemas", None) or []}],
        }
        data["regions"] = [region]
        data["current_region"] = region["name"]
        return data

    # -- régions --
    def current(self) -> RegionConfig:
        """La région sélectionnée (créée au besoin)."""
        if not self.regions:
            self.regions.append(RegionConfig(name="France", sections=[SectionConfig(name="France")]))
        return self.get_region(self.current_region) or self.regions[0]

    def get_region(self, name: str | None) -> RegionConfig | None:
        return next((r for r in self.regions if r.name == name), None)

    def add_region(self, name: str, country: str = "FR") -> RegionConfig:
        if self.get_region(name):
            raise ValueError(f"La région « {name} » existe déjà.")
        r = RegionConfig(name=name, country=country, sections=[SectionConfig(name=name)])
        self.regions.append(r)
        return r

    def lead_for(self, region: RegionConfig, cinema: CinemaConfig | None = None) -> int:
        """Avance : celle du cinéma, sinon celle de la région, sinon la valeur générale."""
        if cinema is not None and cinema.lead_minutes is not None:
            return cinema.lead_minutes
        if region.lead_minutes is not None:
            return region.lead_minutes
        return self.lead_minutes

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
    # Fiche du film, pour l'écran Planning et le PDF (résumé en anglais quand il existe).
    poster_url: str | None = None
    poster_alt: str | None = None  # autre affiche (fiche anglaise), si la première est refusée
    synopsis: str | None = None  # dans la langue du pays du cinéma
    synopsis_en: str | None = None
    title_en: str | None = None
    genres: list[str] = Field(default_factory=list)
    year: int | None = None
    duration_min: int | None = None
    director: str | None = None


def similar_titles(a: str, b: str) -> bool:
    """Deux clés de titres (``title_key``) presque identiques : une faute de frappe, pas une suite.

    Les nombres doivent être les mêmes (« Part 1 » ≠ « Part 2 »).
    """
    import difflib

    if not a or not b or a == b:
        return a == b and bool(a)
    if re.findall(r"\d+", a) != re.findall(r"\d+", b) or min(len(a), len(b)) < 8:
        return False
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.9


class FilmCatalog(BaseModel):
    """Films déjà validés. Clé : ``tmdb:<id>`` ou ``movie:<id>``.

    ``history`` contient les titres/vidéos relus dans les anciennes feuilles
    (sans identifiant), pour proposer la même vidéo à un film déjà programmé.
    """

    films: dict[str, FilmEntry] = Field(default_factory=dict)
    history: dict[str, str] = Field(default_factory=dict)  # title_key → vidéo
    history_titles: dict[str, str] = Field(default_factory=dict)  # title_key → titre du classeur
    # Fiches retrouvées d'après le seul titre (films saisis à la main dans le classeur) :
    # title_key → fiche (``content`` vide). Une fiche sans ``tmdb_id`` ni affiche = introuvable.
    lookups: dict[str, FilmEntry] = Field(default_factory=dict)

    def remember(self, key: str, entry: FilmEntry) -> None:
        self.films[key] = entry
        self.history[title_key(entry.sheet_title)] = entry.content
        self.history_titles[title_key(entry.sheet_title)] = entry.sheet_title

    def entry_for_title(self, title: str) -> FilmEntry | None:
        """Fiche d'un film d'après le titre écrit dans le classeur.

        Films validés d'abord, puis fiches retrouvées par le titre ; à défaut, un titre presque
        identique (faute de frappe : « Sunrise in the Reaping » pour « Sunrise on the Reaping »).
        """
        k = title_key(title)
        if not k:
            return None
        for e in self.films.values():
            if title_key(e.sheet_title) == k or (e.title_en and title_key(e.title_en) == k):
                return e
        found = self.lookups.get(k)
        if found is not None and (found.tmdb_id or found.poster_url):
            return found
        for e in list(self.films.values()) + list(self.lookups.values()):
            if not (e.tmdb_id or e.poster_url):
                continue
            if any(similar_titles(k, title_key(t)) for t in (e.sheet_title, e.title_en) if t):
                return e
        return None

    def looked_up(self, title: str) -> bool:
        """Fiche déjà cherchée par le titre (trouvée ou non) : ne pas redépenser de requête."""
        return title_key(title) in self.lookups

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


BUNDLE_FORMAT = "avp-schedule-config/1"


def export_bundle(path: Path, config: AppConfig, catalog: FilmCatalog) -> None:
    """Fichier unique (YAML) pour installer la même configuration sur un autre poste.

    La clé d'API n'en fait jamais partie (elle reste dans le trousseau).
    """
    data = {"format": BUNDLE_FORMAT, "config": config.model_dump(), "films": catalog.model_dump()}
    _atomic_write(path, yaml.safe_dump(data, allow_unicode=True, sort_keys=False))


def import_bundle(path: Path) -> tuple[AppConfig, FilmCatalog]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("format") != BUNDLE_FORMAT:
        raise ValueError("format de fichier inconnu")
    return AppConfig.model_validate(data["config"]), FilmCatalog.model_validate(data.get("films") or {})


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)

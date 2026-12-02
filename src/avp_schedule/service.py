"""Orchestration : séances → planning de la semaine → classeur.

Ce module ne dépend ni de Qt ni de la ligne de commande : l'interface
graphique et la CLI appellent les mêmes fonctions.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path

from .api.client import ApiCinemaClient, ApiError, ApiShowtime, film_key
from .config.settings import AppConfig, CinemaConfig, FilmCatalog, FilmEntry, RegionConfig
from .domain.content import suggest_content, title_key
from .domain.models import CinemaPlan, FilmInfo, Showtime, WeekPlan
from .domain.segments import plan_cinema_rows
from .domain.week import week_start_for
from .excel import reader, writer

log = logging.getLogger(__name__)

Fetcher = Callable[[CinemaConfig, date], list[ApiShowtime]]
Progress = Callable[[int, int, str], None]


def next_week_start(wb_path: Path | None, today: date | None = None) -> date:
    """La semaine à créer : celle qui suit la plus récente du classeur."""
    today = today or date.today()
    if wb_path and wb_path.exists():
        sheets = reader.week_sheets(reader.load(wb_path))
        if sheets:
            return sheets[0][0] + timedelta(days=7)
    return week_start_for(today)


def import_history(wb_path: Path, config: AppConfig, catalog: FilmCatalog) -> int:
    """Apprend du classeur la vidéo utilisée pour chaque film déjà programmé."""
    hist = reader.learn_history(reader.load(wb_path), config.contents)
    for title, content in hist.items():
        k = title_key(title)
        catalog.history[k] = content
        catalog.history_titles[k] = title
    return len(hist)


def import_cinemas(wb_path: Path, region: RegionConfig, contents: list[str] | None = None) -> int:
    """Pré-remplit la liste des cinémas de la région à partir de la dernière feuille.

    Les cinémas déjà connus sont conservés (avec leur liaison au service) ;
    seuls les nouveaux sont ajoutés, dans l'ordre de la feuille.
    """
    sheets = reader.week_sheets(reader.load(wb_path))
    if not sheets:
        return 0
    parsed = reader.parse_sheet(sheets[0][1], contents)
    known = {c.name for c in region.cinemas}
    added = 0
    for c in parsed.cinemas:
        if c.name not in known:
            region.cinemas.append(CinemaConfig(name=c.name, has_wall=c.has_wall))
            added += 1
    return added


def sheet_region_name(wb_path: Path) -> str | None:
    """Nom de région écrit en A3 de la dernière feuille, s'il existe."""
    sheets = reader.week_sheets(reader.load(wb_path))
    return reader.parse_sheet(sheets[0][1]).region if sheets else None


def _film_info(movie: dict, key: str, config: AppConfig, catalog: FilmCatalog) -> FilmInfo:
    title = movie.get("title") or movie.get("rawTitle") or "Film inconnu"
    original = movie.get("originalTitle")
    lang = movie.get("originalLanguage")
    genres = list(movie.get("genres") or [])
    sheet_title = original if (original and lang == "en") else title
    info = FilmInfo(
        key=key,
        title=title,
        sheet_title=sheet_title,
        original_title=original,
        year=movie.get("year"),
        duration_min=movie.get("durationMin"),
        genres=genres,
        synopsis=movie.get("synopsis"),
        poster_url=movie.get("posterUrl"),
        tmdb_id=movie.get("tmdbId"),
    )
    known = catalog.films.get(key)
    if known:
        info.sheet_title = known.sheet_title
        info.content = known.content
        info.suggested_content = known.content
        info.suggestion_reason = "vidéo déjà choisie les semaines précédentes"
        info.is_new = False
        return info
    seen = catalog.from_history(original, title, movie.get("rawTitle"))
    if seen:
        info.sheet_title, info.suggested_content = seen
        info.suggestion_reason = "même vidéo que dans les feuilles précédentes"
    else:
        s = suggest_content(genres, config.rules_tuples(), config.fallback_content)
        info.suggested_content, info.suggestion_reason = s.content, s.reason
    info.content = info.suggested_content
    return info


def build_week_plan(
    config: AppConfig,
    region: RegionConfig,
    catalog: FilmCatalog,
    week_start: date,
    fetch: Fetcher,
    progress: Progress | None = None,
) -> WeekPlan:
    """Planning d'une semaine pour les cinémas de la région, dans leur ordre."""
    plan = WeekPlan(region.name, week_start, lead_minutes=config.lead_for(region))
    total = len(region.cinemas)
    for i, cc in enumerate(region.cinemas):
        if progress:
            progress(i, total, cc.name)
        cp = CinemaPlan(cc.name, has_wall=cc.has_wall)
        plan.cinemas.append(cp)
        if not cc.has_wall:
            continue
        if not cc.api_id:
            cp.error = "cinéma non relié au service des séances (voir Paramètres)"
            continue
        try:
            shows = fetch(cc, week_start)
        except ApiError as e:
            log.warning("Échec %s : %s %s", cc.name, e.message, e.detail)
            cp.error = e.message
            if not e.retryable and "clé" in e.message:
                raise
            continue
        for s in shows:
            key = film_key(s.movie, s.movie_id)
            if key not in plan.films:
                plan.films[key] = _film_info(s.movie, key, config, catalog)
            cp.showtimes.append(Showtime(s.starts_at, key))
        recompute_cinema(cp, plan, config, region)
    if progress:
        progress(total, total, "")
    return plan


def recompute_cinema(cp: CinemaPlan, plan: WeekPlan, config: AppConfig, region: RegionConfig) -> None:
    cc = next((c for c in region.cinemas if c.name == cp.name), None)
    # Avance propre au cinéma si elle est définie, sinon celle de la semaine.
    lead = cc.lead_minutes if cc and cc.lead_minutes is not None else plan.lead_minutes
    cp.rows, cp.warnings = plan_cinema_rows(
        cp.showtimes,
        plan.week_start,
        lead,
        all_day=config.all_day_enabled,
        day_cutoff_hour=config.day_cutoff_hour,
    )


def recompute(
    plan: WeekPlan, config: AppConfig, region: RegionConfig, lead_minutes: int | None = None
) -> None:
    """Recalcule toutes les plages (ex. après changement de l'avance X)."""
    if lead_minutes is not None:
        plan.lead_minutes = lead_minutes
    for cp in plan.cinemas:
        if cp.has_wall and not cp.error:
            recompute_cinema(cp, plan, config, region)


def api_fetcher(client: ApiCinemaClient, *, force: bool = False) -> Fetcher:
    def fetch(cc: CinemaConfig, week_start: date) -> list[ApiShowtime]:
        return client.week_showtimes(cc.api_id or "", week_start, force=force)

    return fetch


def remember_films(plan: WeekPlan, catalog: FilmCatalog) -> None:
    used = {r.film_key for c in plan.cinemas for r in c.rows}
    for key, f in plan.films.items():
        if key in used and f.content:
            catalog.remember(
                key,
                FilmEntry(sheet_title=f.sheet_title, content=f.content, tmdb_id=f.tmdb_id,
                          custom_video=f.content == "Custom"),
            )


def save_week(plan: WeekPlan, wb_path: Path, catalog: FilmCatalog) -> Path:
    """Sauvegarde le classeur, écrit la semaine, mémorise les films.

    Retourne le chemin de la sauvegarde (pour « Annuler »).
    """
    if writer.is_open_in_excel(wb_path):
        raise writer.WorkbookLockedError(str(wb_path))
    wb = reader.load(wb_path)
    writer.write_week(wb, plan)
    bkp = writer.backup(wb_path)
    writer.save(wb, wb_path)
    remember_films(plan, catalog)
    return bkp


def summary(plan: WeekPlan) -> str:
    walls = [c for c in plan.cinemas if c.has_wall]
    n_rows = sum(len(c.rows) for c in walls)
    n_warn = len(plan.warnings) + len(plan.films_missing_content())
    s = f"{len(walls)} cinémas, {n_rows} lignes"
    if n_warn:
        s += f", {n_warn} point{'s' if n_warn > 1 else ''} à vérifier"
    return s

"""Orchestration : séances → planning de la semaine → classeur.

Ce module ne dépend ni de Qt ni de la ligne de commande : l'interface
graphique et la CLI appellent les mêmes fonctions.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path

from collections import Counter

from .api.client import ApiCinemaClient, ApiError, ApiShowtime, DolbyTarget, film_key, normalize_room
from .config.settings import MANUAL, AppConfig, CinemaConfig, FilmCatalog, FilmEntry, RegionConfig
from .domain import countries
from .domain.content import suggest_content, title_key
from .domain.models import CinemaPlan, FilmInfo, ManualRow, Showtime, WeekPlan
from .domain.segments import plan_cinema_rows
from .domain.week import country_week_break, country_week_start, day_label, detect_separator, weekday_name, week_start_for
from .excel import reader, writer
from .i18n import tr

log = logging.getLogger(__name__)

Fetcher = Callable[[CinemaConfig, date], list[ApiShowtime]]
Progress = Callable[[int, int, str], None]


def next_week_start(wb_path: Path | None, today: date | None = None, start_day: int = 2) -> date:
    """La semaine à créer : celle qui suit la plus récente du classeur."""
    today = today or date.today()
    if wb_path and wb_path.exists():
        sheets = reader.week_sheets(reader.load_cached(wb_path))
        if sheets:
            return sheets[0][0] + timedelta(days=7)
    return week_start_for(today, start_day)


def import_history(wb_path: Path, config: AppConfig, catalog: FilmCatalog) -> int:
    """Apprend du classeur la vidéo utilisée pour chaque film déjà programmé."""
    hist = reader.learn_history(reader.load_cached(wb_path), config.contents)
    for title, content in hist.items():
        k = title_key(title)
        catalog.history[k] = content
        catalog.history_titles[k] = title
    return len(hist)


def import_cinemas(wb_path: Path, region: RegionConfig, contents: list[str] | None = None,
                   config: AppConfig | None = None) -> int:
    """Reprend de la dernière feuille : sections, cinémas, sites et format de semaine.

    Les cinémas déjà connus sont conservés (liaison au service, mode) et leur
    site est complété s'il manquait ; les nouveaux sont ajoutés dans leur
    section, dans l'ordre de la feuille, en saisie manuelle tant qu'ils ne
    sont pas reliés au service des séances.
    """
    sheets = reader.week_sheets(reader.load_cached(wb_path))
    if not sheets:
        return 0
    start, ws = sheets[0]
    region.week_start_day = start.weekday()
    region.sheet_separator = detect_separator(ws.title)
    parsed = reader.parse_sheet(ws, contents)
    # La section par défaut (créée avec la région) prend le titre réel de la feuille.
    if len(region.sections) == 1 and not region.sections[0].cinemas and parsed.sections:
        region.sections[0].name = parsed.sections[0][0]
    known = {reader._name_key(c.name): c for c in region.cinemas}
    added = 0
    for c in parsed.cinemas:
        url = config.apply_link_rules(c.url) if config else c.url
        existing = known.get(reader._name_key(c.name))
        if existing is not None:
            existing.url = existing.url or url
            continue
        sec = region.ensure_section(c.section or None)
        sec.cinemas.append(CinemaConfig(name=c.name, has_wall=c.has_wall, url=url, mode=MANUAL,
                                        country=countries.guess(c.name, url)))
        added += 1
    # Plusieurs pays possibles dans un même classeur : pays de chaque section (« USA »…), et
    # pays probable de chaque cinéma (site en .nl, .co.uk…) que l'on peut corriger ensuite.
    for sec in region.sections:
        sec.country = sec.country or countries.section_country(sec.name)
        for cc in sec.cinemas:
            cc.country = cc.country or countries.guess(cc.name, cc.url) or sec.country
    found = region.countries()
    if found and region.country not in found:
        region.country = next((k for k in found if countries.is_covered(k)), found[0])
    return added


def sheet_region_name(wb_path: Path) -> str | None:
    """Nom de région écrit en A3 de la dernière feuille, s'il existe."""
    sheets = reader.week_sheets(reader.load_cached(wb_path))
    return reader.parse_sheet(sheets[0][1]).region if sheets else None


def _film_info(movie: dict, key: str, config: AppConfig, catalog: FilmCatalog) -> FilmInfo:
    title = movie.get("title") or movie.get("rawTitle") or tr("Film inconnu")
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
        director=movie.get("director"),
    )
    known = catalog.films.get(key)
    if known:
        info.synopsis_en, info.title_en = known.synopsis_en, known.title_en
        info.poster_url = info.poster_url or known.poster_url
        info.poster_alt = known.poster_alt if known.poster_alt != info.poster_url else known.poster_url
        info.sheet_title = known.sheet_title
        info.content = known.content
        info.suggested_content = known.content
        info.suggestion_reason = tr("vidéo déjà choisie les semaines précédentes")
        info.is_new = False
        return info
    seen = catalog.from_history(original, title, movie.get("rawTitle"))
    if seen:
        # L'historique donne la vidéo ; le titre reste celui du service (titre international),
        # car les feuilles mélangent plusieurs écritures d'un même film.
        info.suggested_content = seen[1]
        info.suggestion_reason = tr("même vidéo que dans les feuilles précédentes")
    else:
        s = suggest_content(genres, config.rules_tuples(), config.fallback_content)
        info.suggested_content, info.suggestion_reason = s.content, s.reason
    info.content = info.suggested_content
    return info


def _reference_sheets(wb_path: Path | None, week_start: date):
    """(feuille de la semaine si elle existe, feuille précédente) déjà analysées."""
    if not wb_path or not wb_path.exists():
        return None, None
    sheets = reader.week_sheets(reader.load_cached(wb_path))
    current = next((ws for s, ws in sheets if s == week_start), None)
    previous = next((ws for s, ws in sheets if s < week_start), None)
    return (reader.parse_sheet(current) if current is not None else None,
            reader.parse_sheet(previous) if previous is not None else None)


def _manual_rows(block, keep_times: bool) -> list[ManualRow]:
    out = []
    for r in block.rows:
        times = {d: v for d, v in r.slots.items()} if keep_times else {}
        out.append(ManualRow(r.title, r.content, times))
    return out


def build_week_plan(
    config: AppConfig,
    region: RegionConfig,
    catalog: FilmCatalog,
    week_start: date,
    fetch: Fetcher,
    progress: Progress | None = None,
) -> WeekPlan:
    """Planning d'une semaine pour les cinémas de la région, section par section.

    * cinémas automatiques : séances Dolby du service → plages du mur ;
    * cinémas en saisie manuelle (ou non reliés) : reprise de leur bloc, sans
      horaires depuis la semaine précédente, ou tel quel si la feuille de la
      semaine existe déjà et a commencé à être remplie par l'équipe.
    """
    wb_path = region.workbook_path
    plan = WeekPlan(region.name, week_start, lead_minutes=config.lead_for(region),
                    sections=[s.name for s in region.sections],
                    sheet_separator=region.sheet_separator)
    if wb_path and wb_path.exists():
        plan.source_mtime = writer.file_stamp(wb_path)
    current, previous = _reference_sheets(wb_path, week_start)
    plan.update_existing = current is not None
    reference = current or previous

    cinemas = [(sec.name, cc) for sec in region.sections for cc in sec.cinemas]
    total = len(cinemas)
    batch: dict[str, list[ApiShowtime] | ApiError] = {}
    if getattr(fetch, "batch", False):
        autos = [cc for _, cc in cinemas if cc.is_auto]
        if autos:
            if progress:
                progress(0, total, tr("Interrogation du service des séances…"))
            batch = fetch(autos, week_start)
    for i, (section, cc) in enumerate(cinemas):
        if progress:
            progress(i, total, cc.name)
        cp = CinemaPlan(cc.name, has_wall=cc.has_wall, section=section, url=cc.url)
        plan.cinemas.append(cp)
        if not cc.has_wall:
            continue
        if not cc.is_auto:
            cp.manual = True
            block = reference.cinema(cc.name) if reference else None
            if block is not None:
                cp.manual_rows = _manual_rows(block, keep_times=current is not None)
            if cc.mode != MANUAL and not cc.api_id:
                cp.warnings.append(tr("non relié au service des séances : horaires à saisir à la main"))
            continue
        try:
            shows = batch.get(cc.name, []) if getattr(fetch, "batch", False) else fetch(cc, week_start)
            if isinstance(shows, ApiError):
                raise shows
        except ApiError as e:
            log.warning("Échec %s : %s %s", cc.name, e.message, e.detail)
            cp.error = e.message
            if not e.retryable and "clé" in e.message:
                raise
            continue
        ignored = getattr(fetch, "ignored", {}).get(cc.name)
        shows = _check_rooms(cc, cp, shows, plan, ignored)
        for s in shows:
            key = film_key(s.movie, s.movie_id)
            if key not in plan.films:
                plan.films[key] = _film_info(s.movie, key, config, catalog)
            cp.showtimes.append(Showtime(s.starts_at, key))
        _check_country_week(cc, cp, plan, config, region)
        recompute_cinema(cp, plan, config, region)
    if progress:
        progress(total, total, "")
    return plan


def _check_country_week(cc: CinemaConfig, cp: CinemaPlan, plan: WeekPlan, config: AppConfig,
                        region: RegionConfig) -> None:
    """Semaine de cinéma du pays décalée par rapport à la feuille (ex. feuille du jeudi, cinéma
    américain dont la semaine commence le vendredi) : si le cinéma n'a encore publié aucune séance
    à partir du début de sa nouvelle semaine, on le signale au lieu de laisser des jours vides.
    """
    start_day = country_week_start(region.country_of(cc), region.week_start_day)
    brk = country_week_break(plan.week_start, start_day)
    if brk is None or not cp.showtimes:
        return
    days = {((s.starts_at - timedelta(hours=config.day_cutoff_hour)).date() - plan.week_start).days
            for s in cp.showtimes}
    if any(d < brk for d in days) and not any(d >= brk for d in days):
        first = plan.week_start + timedelta(days=brk)
        cp.unpublished_from = first
        cp.notes.append(tr(
            "programme à partir du {day} pas encore publié (dans ce pays, la semaine de cinéma "
            "commence le {weekday}) : relancez la préparation quand il sera en ligne",
            day=day_label(first), weekday=weekday_name(start_day)))


def recompute_cinema(cp: CinemaPlan, plan: WeekPlan, config: AppConfig, region: RegionConfig) -> None:
    cc = next((c for c in region.cinemas if c.name == cp.name), None)
    # Avance propre au cinéma si elle est définie, sinon celle de la semaine.
    lead = cc.lead_minutes if cc and cc.lead_minutes is not None else plan.lead_minutes
    cp.rows, warnings = plan_cinema_rows(
        cp.showtimes,
        plan.week_start,
        lead,
        all_day=config.all_day_enabled,
        day_cutoff_hour=config.day_cutoff_hour,
    )
    cp.warnings = list(cp.notes) + warnings


def _check_rooms(cc: CinemaConfig, cp: CinemaPlan, shows: list[ApiShowtime], plan: WeekPlan,
                 ignored: dict[str, int] | None = None) -> list[ApiShowtime]:
    """Salle(s) Dolby Cinema du cinéma : choix automatique quand il est sûr, sinon alerte.

    Un cinéma peut annoncer du « Dolby » dans plusieurs salles (Dolby Cinema,
    Dolby Vision…) : seules les salles retenues remontent. Renvoie les séances
    gardées.
    """
    for room, n in sorted((ignored or {}).items()):
        cp.notes.append(tr("{n} séance(s) Dolby ignorée(s) en « {room} » (salle non retenue)", n=n, room=room))
    if cc.dolby_rooms:
        return shows
    seen = Counter(s.room for s in shows if s.room and s.format == "DOLBY")
    if not seen:
        return shows
    named = [r for r in seen if "dolby cinema" in normalize_room(r)]
    if len(seen) == 1:
        chosen = list(seen)
    elif len(named) == 1:
        chosen = named
    else:
        listing = ", ".join(f"« {r} »" for r in sorted(seen))
        cc.room_warning = listing
        plan.config_changed = True
        cp.notes.append(tr("plusieurs salles annoncent du Dolby ({listing}) : choisissez la salle Dolby Cinema dans Paramètres → Cinémas → Salle Dolby…", listing=listing))
        return shows
    cc.dolby_rooms = chosen
    cc.room_warning = None
    plan.config_changed = True
    keep = {normalize_room(r) for r in chosen}
    kept = [s for s in shows if not s.room or normalize_room(s.room) in keep]
    dropped = Counter(s.room for s in shows if s.room and normalize_room(s.room) not in keep)
    for room, n in sorted(dropped.items()):
        cp.notes.append(tr("{n} séance(s) Dolby ignorée(s) en « {room} » (salle non retenue)", n=n, room=room))
    return kept


def recompute(
    plan: WeekPlan, config: AppConfig, region: RegionConfig, lead_minutes: int | None = None
) -> None:
    """Recalcule toutes les plages (ex. après changement de l'avance X)."""
    if lead_minutes is not None:
        plan.lead_minutes = lead_minutes
    for cp in plan.cinemas:
        if cp.has_wall and not cp.error and not cp.manual:
            recompute_cinema(cp, plan, config, region)


def api_fetcher(client: ApiCinemaClient, *, force: bool = False):
    """Récupération groupée des séances Dolby de tous les cinémas automatiques."""

    def fetch(cinemas: list[CinemaConfig], week_start: date) -> dict[str, list[ApiShowtime] | ApiError]:
        targets = {cc.name: DolbyTarget(cc.api_id or "", tuple(cc.dolby_rooms), cc.by_room)
                   for cc in cinemas}
        res = client.dolby_week(list(targets.values()), week_start, force=force)
        fetch.ignored = {name: getattr(client, "ignored_rooms", {}).get(t.cinema_id, {})
                         for name, t in targets.items()}
        return {name: res.get(t.cinema_id, []) for name, t in targets.items()}

    fetch.batch = True
    fetch.ignored = {}
    return fetch


def remember_films(plan: WeekPlan, catalog: FilmCatalog) -> None:
    used = {r.film_key for c in plan.cinemas for r in c.rows}
    for key, f in plan.films.items():
        if key in used and f.content:
            catalog.remember(
                key,
                FilmEntry(sheet_title=f.sheet_title, content=f.content, tmdb_id=f.tmdb_id,
                          custom_video=f.content == "Custom", poster_url=f.poster_url, poster_alt=f.poster_alt,
                          synopsis=f.synopsis, synopsis_en=f.synopsis_en, title_en=f.title_en,
                          genres=list(f.genres), year=f.year, duration_min=f.duration_min,
                          director=f.director),
            )


def enrich_english(plan: WeekPlan, client, catalog: FilmCatalog, limit: int = 20) -> int:
    """Complète les films de la semaine avec leur fiche anglaise (résumé, titre, affiche).

    Une requête par nouveau film seulement : les fiches déjà connues viennent du catalogue.
    Renvoie le nombre de films complétés.
    """
    used = {r.film_key for c in plan.cinemas for r in c.rows}
    done = 0
    for key, f in plan.films.items():
        if key not in used or not f.tmdb_id or f.synopsis_en or done >= limit:
            continue
        known = catalog.films.get(key)
        if known and known.synopsis_en:
            f.synopsis_en, f.title_en = known.synopsis_en, known.title_en
            continue
        try:
            row = client.english_movie(f.tmdb_id)
        except ApiError as e:
            log.info("Fiche anglaise indisponible pour %s : %s", f.title, e.message)
            if not e.retryable:
                break
            continue
        if row:
            f.synopsis_en = row.get("synopsis") or f.synopsis_en
            f.title_en = row.get("title") or f.title_en
            other = row.get("posterUrl")
            if not f.poster_url:
                f.poster_url = other
            elif other and other != f.poster_url:
                f.poster_alt = other
            done += 1
    return done


def save_week(plan: WeekPlan, wb_path: Path, catalog: FilmCatalog) -> Path:
    """Sauvegarde le classeur, écrit la semaine, mémorise les films.

    Le classeur est relu juste avant l'écriture ; si quelqu'un l'a modifié
    depuis la préparation du planning (fichier partagé), rien n'est écrit.
    Retourne le chemin de la sauvegarde (pour « Annuler »).
    """
    if writer.is_open_in_excel(wb_path):
        raise writer.WorkbookLockedError(str(wb_path))
    stamp = writer.file_stamp(wb_path)
    if plan.source_mtime is not None and abs(stamp - plan.source_mtime) > 1e-6:
        raise writer.WorkbookChangedError(str(wb_path))
    wb = reader.load(wb_path)
    writer.write_week(wb, plan)
    bkp = writer.backup(wb_path)
    writer.save(wb, wb_path, expected_stamp=stamp)
    remember_films(plan, catalog)
    return bkp


def summary(plan: WeekPlan) -> str:
    walls = [c for c in plan.cinemas if c.has_wall]
    auto = [c for c in walls if not c.manual]
    manual = [c for c in walls if c.manual]
    n_rows = sum(len(c.rows) for c in auto)
    n_warn = len(plan.warnings) + len(plan.films_missing_content())
    s = tr("{v} cinémas calculés ({n_rows} lignes)", v=len(auto), n_rows=n_rows)
    if manual:
        s += tr(", {v} en saisie manuelle", v=len(manual))
    if n_warn:
        s += tr(", {n_warn} point{v} à vérifier", n_warn=n_warn, v='s' if n_warn > 1 else '')
    return s

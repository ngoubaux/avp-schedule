"""Ligne de commande de support (tests, dépannage). L'usage normal passe par l'interface."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import typer

from . import service
from .api.client import get_api_key
from .config.settings import AppConfig, FilmCatalog, cache_dir, config_dir
from .domain.week import sheet_name, week_start_for
from .excel import reader

app = typer.Typer(add_completion=False, help="AVP Schedule — outils de support")


def _week(d: str | None, wb: Path) -> date:
    return week_start_for(date.fromisoformat(d)) if d else service.next_week_start(wb)


@app.command("new-week")
def new_week(
    workbook: Path,
    week: str = typer.Option(None, help="Une date de la semaine (AAAA-MM-JJ)"),
    lead_minutes: int = typer.Option(None, help="Avance d'affichage X (minutes)"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Calcule sans écrire"),
):
    """Crée la feuille de la semaine (vidéos proposées automatiquement)."""
    from .api.client import ApiCinemaClient

    cfg, cat = AppConfig.load(), FilmCatalog.load()
    start = _week(week, workbook)
    client = ApiCinemaClient(get_api_key(), cache_dir=cache_dir())
    plan = service.build_week_plan(cfg, cat, start, service.api_fetcher(client),
                                   lambda i, n, name: name and typer.echo(f"  {name}…"))
    if lead_minutes is not None:
        service.recompute(plan, cfg, lead_minutes)
    for c in plan.cinemas:
        typer.echo(f"{c.name}: {c.status} ({len(c.rows)} lignes)")
    for w in plan.warnings:
        typer.echo(f"  ! {w}")
    for f in plan.films.values():
        typer.echo(f"  film {f.sheet_title!r} → {f.content} ({f.suggestion_reason})")
    typer.echo(f"Quota restant : {client.quota.remaining}")
    if dry_run:
        typer.echo(f"[dry-run] {sheet_name(start)} non écrite.")
        return
    bkp = service.save_week(plan, workbook, cat)
    cat.save()
    typer.echo(f"{sheet_name(start)} écrite ({service.summary(plan)}). Sauvegarde : {bkp}")


@app.command()
def check(workbook: Path):
    """Signale les saisies non canoniques des feuilles existantes."""
    cfg = AppConfig.load()
    wb = reader.load(workbook)
    n = 0
    for _, ws in reader.week_sheets(wb):
        for a in reader.parse_sheet(ws, cfg.contents).anomalies:
            typer.echo(a)
            n += 1
    typer.echo(f"{n} saisie(s) à harmoniser.")


@app.command("import")
def import_(workbook: Path):
    """Importe cinémas et historique film → vidéo depuis un classeur."""
    cfg, cat = AppConfig.load(), FilmCatalog.load()
    added = service.import_cinemas(workbook, cfg)
    films = service.import_history(workbook, cfg, cat)
    cfg.last_workbook = str(workbook)
    cfg.save()
    cat.save()
    typer.echo(f"{added} cinéma(s) ajouté(s), {films} film(s) dans l'historique. "
               f"Configuration : {config_dir()}")


if __name__ == "__main__":
    app()

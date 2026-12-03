"""Captures d'écran du parcours, avec des séances simulées (pour la doc et la validation).

Usage : QT_QPA_PLATFORM=offscreen python scripts/screenshots.py <dossier_sortie> [classeur.xlsx]
Sans classeur, un classeur fictif est utilisé (captures publiables).
"""

import os
import shutil
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

os.environ.setdefault("AVP_SCHEDULE_HOME", tempfile.mkdtemp())

from PySide6.QtWidgets import QApplication  # noqa: E402

from avp_schedule import service  # noqa: E402
from avp_schedule.api.client import ApiShowtime, Quota  # noqa: E402
from avp_schedule.config.settings import AppConfig, CinemaConfig, FilmCatalog  # noqa: E402
from avp_schedule.gui import pages  # noqa: E402
from avp_schedule.gui.app import MainWindow  # noqa: E402
from avp_schedule.gui.state import AppState  # noqa: E402

MOVIES = {
    "hg": {"id": "1", "title": "Hunger Games : Lever de soleil sur la moisson", "originalTitle": "Hunger Games: Sunrise in the Reaping",
           "originalLanguage": "en", "genres": ["Science-Fiction", "Aventure"], "tmdbId": 101, "year": 2026, "durationMin": 140},
    "fk": {"id": "2", "title": "Mon beau-père, mes parents et moi", "originalTitle": "Focker In-Law", "originalLanguage": "en",
           "genres": ["Comédie"], "tmdbId": 102, "year": 2026, "durationMin": 112},
    "nw": {"id": "3", "title": "Les Ombres du lac", "originalTitle": "Shadows of the Lake", "originalLanguage": "en",
           "genres": ["Thriller", "Mystère"], "tmdbId": 103, "year": 2026, "durationMin": 118,
           "synopsis": "Une enquêtrice revient dans le village de son enfance, où une disparition réveille de vieux secrets enfouis sous les eaux du lac."},
}
PATTERN = [("hg", 10, 30), ("fk", 14, 15), ("hg", 17, 0), ("nw", 20, 15)]


class FakeClient:
    quota = Quota(100, 88)

    def week_showtimes(self, cinema_id, week_start, force=False):
        out = []
        shift = int(cinema_id[-1]) * 5
        for day in range(7):
            for i, (m, h, mi) in enumerate(PATTERN):
                if (day + i) % 5 == 4:
                    continue
                t = datetime.combine(week_start + timedelta(days=day), datetime.min.time()) + timedelta(hours=h, minutes=mi + shift)
                out.append(ApiShowtime(t, "DOLBY", MOVIES[m], MOVIES[m]["id"], room="Salle DOLBY CINEMA"))
        return out

    requests = 1

    def dolby_week(self, targets, week_start, force=False, progress=None):
        return {t.cinema_id: self.week_showtimes(t.cinema_id, week_start) for t in targets}

    def close(self):
        pass


def synthetic_workbook(path: Path) -> None:
    """Classeur fictif (aucune donnée réelle) pour les captures publiques."""
    from datetime import date

    from openpyxl import Workbook

    from avp_schedule.domain.models import CinemaPlan, FilmInfo, Row, Segment, WeekPlan
    from avp_schedule.excel.writer import write_week
    from datetime import time

    wb = Workbook()
    wb.remove(wb.active)
    names = ["Cinéma Lumière (Paris)", "Cinéma Étoile (Lyon)", "Cinéma Horizon (Nice)",
             "Cinéma Océan (Nantes)"]
    for k in range(3, -1, -1):
        plan = WeekPlan("France", date(2026, 11, 4) + timedelta(days=7 * k))
        plan.films = {"hg": FilmInfo("hg", "", "Hunger Games: Sunrise in the Reaping", content="Custom"),
                      "fk": FilmInfo("fk", "", "Focker In-Law", content="Rom Com")}
        for n in names:
            plan.cinemas.append(CinemaPlan(n, rows=[
                Row("hg", {d: Segment("hg", time(10, 15), time(14, 0)) for d in range(7)}),
                Row("fk", {d: Segment("fk", time(14, 0), None) for d in range(7)})]))
        plan.cinemas.append(CinemaPlan("Cinéma Sans Mur", has_wall=False))
        write_week(wb, plan)
    wb.save(path)


def main(src: str | None, out: str) -> None:
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    wb = Path(tempfile.mkdtemp()) / "AVP_Schedule_France.xlsx"
    if src:
        shutil.copy(src, wb)
    else:
        synthetic_workbook(wb)
    cfg = AppConfig(first_run_done=True, lead_minutes=15, user_name="Marie",
                    theme=os.environ.get("AVP_THEME", "light"))
    reg = cfg.current()
    reg.workbook = str(wb)
    service.import_cinemas(wb, reg)
    other = cfg.add_region("Europe et USA", "DE")
    other.week_start_day = 3
    other.cinemas = [CinemaConfig(name="Kino Beispiel (Berlin)", api_id="c1"),
                     CinemaConfig(name="Bioscoop Voorbeeld (Amsterdam)", mode="manual",
                                  url="https://bioscoop-voorbeeld.nl")]
    for i, c in enumerate(reg.cinemas):
        c.url = f"https://cinema-exemple.fr/{i}/seances"
        if c.has_wall and "Océan" not in c.name:
            c.api_id, c.api_label, c.mode = f"c{i % 10}", c.name, "auto"
    for c in reg.cinemas:
        if "Horizon" in c.name:
            c.room_warning = "Salle 2 (Dolby Atmos), Salle 5 (Dolby Cinema)"
    other.sections[0].name = "EMEA"
    other.ensure_section("USA").cinemas = [CinemaConfig(name="Cinema Example (New York)", api_id="u1")]
    cat = FilmCatalog()
    service.import_history(wb, cfg, cat)
    state = AppState(cfg, cat)
    state.quota = Quota(100, 88)
    AppState.client = lambda self: FakeClient()
    pages._download_posters = lambda films: {}

    app = QApplication.instance() or QApplication([])
    f = app.font(); f.setFamily("DejaVu Sans"); f.setPointSizeF(10); app.setFont(f)
    from avp_schedule.gui import theme
    theme.apply(app, cfg.theme, cfg.font_scale)
    win = MainWindow(state)
    win.resize(1280, 800)
    win.show()

    def shot(name):
        for _ in range(20):
            app.processEvents()
        win.grab().save(str(out_dir / f"{name}.png"))

    win.home.refresh()
    shot("1-accueil")
    if os.environ.get("AVP_THEME") == "dark":
        win.navigate("cinemas"); shot("cinemas-sombre")
        return
    win.navigate("cinemas"); shot("10-cinemas")
    win.navigate("home")
    win.home.create_btn.click()
    from PySide6.QtCore import QThreadPool
    QThreadPool.globalInstance().waitForDone(5000)
    for _ in range(50):
        app.processEvents()
    shot("2-recuperation")
    win.fetch.next.click(); shot("3-films")
    win.films.next.click(); shot("4-apercu")
    win.preview._show_view(1); shot("4b-apercu-tableau"); win.preview._show_view(0)
    win.preview.save_btn.click()
    QThreadPool.globalInstance().waitForDone(5000)
    for _ in range(50):
        app.processEvents()
    shot("5-enregistrement")
    win.done.plan_btn.click()
    win.planning._set_day(1)
    win.planning.day_buttons[1].setChecked(True)
    shot("8-planning-journee")
    win.planning.mode_group.button(1).click()
    shot("9-planning-semaine")
    win.navigate("catalog"); shot("11-films")
    from avp_schedule.gui.settings_dialog import SettingsDialog
    dlg = SettingsDialog(win, state); dlg.resize(1100, 580); dlg.show()
    for tab, name in (("cinemas", "6-parametres-cinemas"), ("regions", "7-parametres-regions")):
        dlg.show_tab(tab)
        for _ in range(20):
            app.processEvents()
        dlg.grab().save(str(out_dir / f"{name}.png"))
    print("result workbook:", wb)


if __name__ == "__main__":
    main(sys.argv[2] if len(sys.argv) > 2 else None, sys.argv[1])

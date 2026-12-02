"""Parcours principal de l'interface, avec le service des séances simulé."""

from datetime import date, datetime, time

import pytest

pytest.importorskip("PySide6")

from avp_schedule.api.client import ApiShowtime, Quota  # noqa: E402
from avp_schedule.config.settings import AppConfig, CinemaConfig, FilmCatalog, RegionConfig  # noqa: E402
from avp_schedule.excel import reader  # noqa: E402
from avp_schedule.gui import pages  # noqa: E402
from avp_schedule.gui.app import MainWindow  # noqa: E402
from avp_schedule.gui.state import AppState  # noqa: E402

MOVIES = {
    "A": {"id": "m1", "title": "Le Grand Film", "originalTitle": "The Big Movie",
          "originalLanguage": "en", "genres": ["Action"], "tmdbId": 1, "year": 2026,
          "durationMin": 128, "synopsis": "Un héros sauve le monde."},
    "B": {"id": "m2", "title": "Rires", "originalTitle": "Rires", "originalLanguage": "fr",
          "genres": ["Comédie"], "tmdbId": 2},
}


class FakeClient:
    quota = Quota(100, 92)

    def week_showtimes(self, cinema_id, week_start, force=False):
        d = week_start.day
        plan = [(0, 14, "A"), (0, 17, "B"), (0, 20, "A"), (1, 15, "B")]
        return [ApiShowtime(datetime(week_start.year, week_start.month, d + day, h), "DOLBY",
                            MOVIES[m], MOVIES[m]["id"]) for day, h, m in plan]

    def close(self):
        pass


@pytest.fixture
def window(qtbot, minimal_workbook, monkeypatch):
    cfg = AppConfig(first_run_done=True, lead_minutes=15, regions=[
        RegionConfig(name="France", workbook=str(minimal_workbook),
                     cinemas=[CinemaConfig(name="Cinéma Test", api_id="c1"),
                              CinemaConfig(name="Sans Mur", has_wall=False)]),
        RegionConfig(name="Deutschland", country="DE",
                     cinemas=[CinemaConfig(name="Kino Berlin", api_id="d1")]),
    ])
    state = AppState(cfg, FilmCatalog())
    monkeypatch.setattr(AppState, "client", lambda self: FakeClient())
    monkeypatch.setattr(pages, "_download_posters", lambda films: {})
    win = MainWindow(state)
    qtbot.addWidget(win)
    win.show()
    return win


def test_create_week_end_to_end(qtbot, window, minimal_workbook):
    w = window
    assert w.home.selected_week() == date(2026, 12, 2)  # semaine suivant la dernière feuille
    assert w.home.create_btn.isEnabled()
    w.home.create_btn.click()
    qtbot.waitUntil(lambda: w.fetch.next.isEnabled(), timeout=5000)
    assert "Cinéma Test" in w.fetch.list.item(0).text()

    w.fetch.next.click()
    assert w.stack.currentWidget() is w.films
    assert w.films.next.isEnabled()  # vidéos proposées pour chaque film
    w.films.next.click()
    assert w.stack.currentWidget() is w.preview

    t = w.preview.table
    # En-têtes, cinéma, puis 1re ligne de film : 13:45 → 16:45
    assert t.item(0, 2).text() == "Wednesday"
    assert t.item(3, 0).text() == "Cinéma Test"
    assert t.item(4, 0).text() == "The Big Movie" and t.item(4, 1).text() == "Action-Adventure"
    assert (t.item(4, 2).text(), t.item(4, 3).text()) == ("13:45", "16:45")

    # Correction manuelle d'un horaire.
    t.item(4, 2).setText("13h40")
    assert w.preview.table.item(4, 2).text() == "13:40"
    # Changement de l'avance : tout est recalculé.
    w.preview.lead.setValue(30)
    assert w.preview.table.item(4, 2).text() == "13:30"

    w.preview.save_btn.click()
    qtbot.waitUntil(lambda: w.stack.currentWidget() is w.done, timeout=5000)
    assert "02.12 - 08.12" in w.done.msg.text()

    ws = reader.load(minimal_workbook).worksheets[0]
    assert ws.title == "02.12 - 08.12"
    assert ws["A5"].value == "The Big Movie" and ws["C5"].value == time(13, 30)
    assert "tmdb:1" in w.state.catalog.films


def test_home_without_workbook(qtbot):
    state = AppState(AppConfig(first_run_done=True), FilmCatalog())
    win = MainWindow(state)
    qtbot.addWidget(win)
    assert not win.home.create_btn.isEnabled()


def test_region_switch_on_home(qtbot, window):
    w = window
    assert w.home.region_combo.count() == 2
    w.home.region_combo.setCurrentIndex(1)
    assert w.state.region.name == "Deutschland"
    # La région allemande n'a pas encore de classeur : on ne peut pas créer la semaine.
    assert not w.home.create_btn.isEnabled()
    assert "1 cinéma," in w.home.region_info.text()
    w.home.region_combo.setCurrentIndex(0)
    assert w.state.region.name == "France" and w.home.create_btn.isEnabled()


def test_settings_regions_and_cinemas_per_region(qtbot, window):
    from avp_schedule.gui.settings_dialog import SettingsDialog

    dlg = SettingsDialog(window, window.state)
    qtbot.addWidget(dlg)
    assert dlg.reg.rowCount() == 2
    assert dlg.cin.rowCount() == 2  # cinémas de la région courante (France)
    dlg.cin_region.setCurrentText("Deutschland")
    assert dlg.cin.rowCount() == 1 and dlg.cin.item(0, 0).text() == "Kino Berlin"
    # Renommer une région depuis le tableau.
    dlg.reg.item(1, 0).setText("Allemagne")
    assert dlg.cfg.get_region("Allemagne") is not None
    assert dlg.cin_region.currentText() == "Allemagne"
    dlg.accept()
    assert window.state.config.get_region("Allemagne").country == "DE"

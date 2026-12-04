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

    requests = 1

    def dolby_week(self, targets, week_start, force=False, progress=None):
        return {t.cinema_id: self.week_showtimes(t.cinema_id, week_start) for t in targets}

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
    pills = [b for b in w.home.pill_group.buttons() if b.isCheckable()]
    assert [b.text() for b in pills] == ["France", "Deutschland"]
    pills[1].click()
    assert w.state.region.name == "Deutschland"
    # La région allemande n'a pas encore de classeur : on ne peut pas créer la semaine.
    assert not w.home.create_btn.isEnabled()
    pills = [b for b in w.home.pill_group.buttons() if b.isCheckable()]
    pills[0].click()
    assert w.state.region.name == "France" and w.home.create_btn.isEnabled()


def test_sidebar_pages(qtbot, window):
    w = window
    w.nav_buttons["cinemas"].click()
    assert w.stack.currentWidget() is w.cinemas
    assert w.state.config.last_page == "cinemas"
    assert "Cinéma Test" in [c.name for c in w.cinemas._visible()]
    w.nav_buttons["catalog"].click()
    assert w.stack.currentWidget() is w.catalog
    w.nav_buttons["planning"].click()
    assert w.stack.currentWidget() is w.planning
    w.nav_buttons["home"].click()
    assert w.stack.currentWidget() is w.home


def test_cinemas_page_attention(qtbot, window):
    w = window
    cin = w.state.region.cinemas[0]
    cin.room_warning = "Salle 1 (Dolby Atmos), Salle 4 (Dolby Cinema)"
    w.navigate("cinemas")
    assert w.cinemas.attention_count() == 1
    assert "1" in w.nav_buttons["cinemas"].text()
    w.cinemas._set_filter("todo")
    assert [c.name for c in w.cinemas._visible()] == ["Cinéma Test"]
    w.cinemas._set(cin, mode="manual")
    assert w.cinemas.attention_count() == 0


def test_home_readiness(qtbot, window):
    from avp_schedule.domain.dashboard import estimate_requests

    w = window
    w.state.network_problem = "Accès bloqué par le proxy"
    w.home.refresh()
    assert estimate_requests(0) == 0 and estimate_requests(4) >= 1
    w.state.note_success()
    assert w.state.network_problem is None and w.state.api_ok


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


@pytest.fixture
def mixed_window(qtbot, minimal_workbook, monkeypatch):
    """Une section, un cinéma automatique et un cinéma en saisie manuelle avec site."""
    cfg = AppConfig(first_run_done=True, lead_minutes=15, regions=[
        RegionConfig(name="France", workbook=str(minimal_workbook),
                     cinemas=[CinemaConfig(name="Cinéma Test", api_id="c1",
                                           url="https://exemple.fr/test"),
                              CinemaConfig(name="Kino Manuel", mode="manual",
                                           url="https://exemple.nl/kino")]),
    ])
    monkeypatch.setattr(AppState, "client", lambda self: FakeClient())
    monkeypatch.setattr(pages, "_download_posters", lambda films: {})
    win = MainWindow(AppState(cfg, FilmCatalog()))
    qtbot.addWidget(win)
    win.show()
    return win


def _run_week(qtbot, w):
    w.home.create_btn.click()
    qtbot.waitUntil(lambda: w.fetch.next.isEnabled(), timeout=10000)
    w.fetch.next.click()
    w.films.next.click()
    w.preview.save_btn.click()
    qtbot.waitUntil(lambda: w.stack.currentWidget() is w.done, timeout=20000)


def test_manual_cinema_and_update_existing_week(qtbot, mixed_window, minimal_workbook, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    w = mixed_window
    _run_week(qtbot, w)
    texts = [w.fetch.list.item(i).text() for i in range(w.fetch.list.count())]
    assert any("Kino Manuel" in t and "saisie manuelle" in t for t in texts)
    assert any("🔗" in t for t in texts)
    ws = reader.load(minimal_workbook).worksheets[0]
    assert ws["A4"].hyperlink.target == "https://exemple.fr/test"
    assert "créée" in w.done.msg.text()

    # Même semaine : l'accueil propose de la mettre à jour.
    w.go(w.home)
    w.home._set_week(date(2026, 12, 2))
    assert w.home.create_btn.text().startswith("Mettre à jour")
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.Yes))
    _run_week(qtbot, w)
    assert w.state.plan.update_existing
    assert "mise à jour" in w.done.msg.text()
    assert reader.load(minimal_workbook).sheetnames.count("02.12 - 08.12") == 1


def test_room_dialog_detects_and_assigns_dolby_room(qtbot, monkeypatch):
    from avp_schedule.api import client as client_mod
    from avp_schedule.config.settings import CinemaConfig
    from avp_schedule.gui import settings_dialog

    monkeypatch.setattr(settings_dialog, "get_api_key", lambda: "k")
    monkeypatch.setattr(client_mod.ApiCinemaClient, "cinema_rooms",
                        lambda self, cid, day: [("Dolby Cinema", "DOLBY", 3), ("Kino 7 Dolby Vision", "DOLBY", 2),
                                                ("Kino 4 Atmos", "2D", 4)])
    cin = CinemaConfig(name="Mathäser", api_id="fs_a0025")
    dlg = settings_dialog.RoomDialog(None, cin)
    qtbot.addWidget(dlg)
    dlg._detect()
    qtbot.waitUntil(lambda: dlg.list.count() == 3, timeout=5000)
    checked = [dlg.list.item(i).data(0x0100) for i in range(3)
               if dlg.list.item(i).checkState() == settings_dialog.Qt.Checked]
    assert checked == ["Dolby Cinema"]
    dlg.by_format.setChecked(False)
    dlg.accept()
    assert cin.dolby_rooms == ["Dolby Cinema"] and cin.by_room


def test_videos_tab_refreshes_lists_and_propagates_renames(qtbot, window):
    from avp_schedule.config.settings import FilmEntry
    from avp_schedule.gui.settings_dialog import SettingsDialog

    window.state.catalog.remember("tmdb:9", FilmEntry(sheet_title="X", content="Suspense"))
    dlg = SettingsDialog(window, window.state)
    qtbot.addWidget(dlg)
    rule_combos = [dlg.rules.cellWidget(r, 1) for r in range(dlg.rules.rowCount())]
    suspense_rule = next(c for c in rule_combos if c.currentText() == "Suspense")

    # Ajout : la nouvelle vidéo apparaît tout de suite dans les listes.
    dlg._add_video()
    assert "Nouvelle vidéo" in [dlg.fallback.itemText(i) for i in range(dlg.fallback.count())]

    # Renommage : les règles qui l'utilisaient suivent.
    item = next(dlg.videos.item(i) for i in range(dlg.videos.count()) if dlg.videos.item(i).text() == "Suspense")
    item.setText("Thriller")
    assert suspense_rule.currentText() == "Thriller"
    assert "Suspense" not in [dlg.fallback.itemText(i) for i in range(dlg.fallback.count())]

    # Retrait : la vidéo disparaît des listes ; une règle qui l'utilisait prend une vidéo existante.
    new_item = next(dlg.videos.item(i) for i in range(dlg.videos.count())
                    if dlg.videos.item(i).text() == "Nouvelle vidéo")
    suspense_rule.setCurrentText("Nouvelle vidéo")
    dlg.videos.setCurrentItem(new_item)
    dlg._remove_video()
    assert "Nouvelle vidéo" not in [dlg.fallback.itemText(i) for i in range(dlg.fallback.count())]
    assert suspense_rule.currentText() in dlg._video_list()
    suspense_rule.setCurrentText("Thriller")

    dlg.accept()
    assert window.state.catalog.films["tmdb:9"].content == "Thriller"


def test_update_dialog_shows_release_notes_once(qtbot, window, monkeypatch):
    from avp_schedule.gui import home
    from avp_schedule.updates import UpdateInfo

    shown = []

    def fake_exec(self):
        shown.append(self.notes.toPlainText())
        return home.UpdateDialog.LATER

    monkeypatch.setattr(home.UpdateDialog, "exec", fake_exec)
    info = UpdateInfo("9.9.0", "https://github.com/o/r/releases/tag/v9.9.0", "https://x/dl.zip",
                      notes="## AVP Schedule 9.9.0\n\n- **Écran Cinémas** corrigé\n\nVoir [le guide](GUIDE.md).")
    w = window
    w.home.show_update(info)
    assert w.home.update_banner.isVisibleTo(w.home)
    assert len(shown) == 1 and "Écran Cinémas corrigé" in shown[0]
    assert w.state.config.announced_version == "9.9.0"
    w.home.show_update(info)  # relancement : bandeau seulement
    assert len(shown) == 1
    w.home.update_notes_btn.click()
    assert len(shown) == 2
    assert "](https://github.com/o/r/blob/main/GUIDE.md)" in home._release_markdown(info)

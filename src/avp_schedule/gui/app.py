"""Fenêtre principale et point d'entrée de l'application graphique."""

from __future__ import annotations

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QGuiApplication, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..config.settings import log_dir
from .common import show_error
from . import icons, theme
from .cinemas_page import CinemasPage
from .films_catalog import FilmsCatalogPage
from .home import HomePage
from .pages import DonePage, FetchPage, FilmsPage
from .theme import tokens
from .planning import PlanningPage
from .preview import PreviewPage
from .settings_dialog import SettingsDialog
from .state import AppState
from ..i18n import language, set_language, tr


GUIDE_URL = "https://github.com/ngoubaux/avp-schedule/blob/main/GUIDE.md"


def setup_logging() -> None:
    handler = RotatingFileHandler(log_dir() / "avp-schedule.log", maxBytes=1_000_000,
                                  backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)


NAV = (("home", "home"), ("planning", "calendar"), ("catalog", "film"), ("cinemas", "cinema"))


class MainWindow(QMainWindow):
    language_changed = Signal()  # langue, thème ou taille du texte changés : fenêtre reconstruite

    def __init__(self, state: AppState | None = None):
        super().__init__()
        self.state = state or AppState.load()
        self.setWindowTitle(tr("AVP Schedule {__version__}", __version__=__version__))
        self.resize(1280, 800)

        central = QWidget()
        row = QHBoxLayout(central)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        self.setCentralWidget(central)
        row.addWidget(self._sidebar())
        self.stack = QStackedWidget()
        row.addWidget(self.stack, 1)

        self.home = HomePage(self.state)
        self.fetch = FetchPage(self.state)
        self.films = FilmsPage(self.state)
        self.preview = PreviewPage(self.state)
        self.done = DonePage(self.state)
        self.planning = PlanningPage(self.state)
        self.catalog = FilmsCatalogPage(self.state)
        self.cinemas = CinemasPage(self.state)
        self._planning_return = self.home
        for p in (self.home, self.fetch, self.films, self.preview, self.done, self.planning, self.catalog,
                  self.cinemas):
            self.stack.addWidget(p)
        self.pages = {"home": self.home, "planning": self.planning, "catalog": self.catalog,
                      "cinemas": self.cinemas}

        self.home.start_week.connect(self._start)
        self.home.open_settings.connect(self.open_settings)
        self.home.manage_regions.connect(lambda: self.open_settings(tab="regions"))
        self.home.go_cinemas.connect(lambda: self.navigate("cinemas"))
        self.home.open_week.connect(lambda week: self.open_planning(self.home, week))
        self.fetch.cancelled.connect(lambda: self.go(self.home))
        self.fetch.finished.connect(lambda: self.go(self.films))
        self.films.back.connect(lambda: self.go(self.home))
        self.films.finished.connect(lambda: self.go(self.preview))
        self.preview.back.connect(lambda: self.go(self.films))
        self.preview.saved.connect(self._saved)
        self.preview.restart.connect(lambda: self._start(self.state.week_start))
        self.done.home.connect(lambda: self.go(self.home))
        self.home.show_planning.connect(lambda: self.open_planning(self.home))
        self.done.show_planning.connect(lambda: self.open_planning(self.done, self.state.week_start))
        self.preview.show_planning.connect(self.open_draft_planning)
        self.planning.back.connect(lambda: self.go(self._planning_return))
        self.cinemas.changed.connect(self._update_sidebar)
        self.cinemas.open_settings.connect(lambda tab: self.open_settings(tab=tab))
        self._shortcuts()

        last = self.state.config.last_page
        if last in ("planning", "catalog", "cinemas") and (last != "planning" or self.state.workbook):
            self.navigate(last)
        else:
            self.go(self.home)
        if self.state.config.check_updates and not os.environ.get("AVP_SCHEDULE_SMOKE_TEST"):
            self.check_updates()

    # ------------------------------------------------------------------ barre latérale
    def _sidebar(self) -> QWidget:
        side = QWidget()
        side.setObjectName("sidebar")
        side.setAttribute(Qt.WA_StyledBackground, True)
        side.setFixedWidth(224)
        lay = QVBoxLayout(side)
        lay.setContentsMargins(14, 18, 14, 16)
        lay.setSpacing(4)
        brand = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(icons.pixmap("wall", "#7ea2ff", 22, 2.0))
        brand.addWidget(logo)
        name = QLabel("<b>AVP Schedule</b>")
        name.setStyleSheet("color: white; font-size: 15px;")
        brand.addWidget(name, 1)
        lay.addLayout(brand)
        lay.addSpacing(18)
        names = {"home": tr("Accueil"), "planning": tr("Planning"), "catalog": tr("Films"),
                 "cinemas": tr("Cinémas")}
        self.nav_group = QButtonGroup(self)
        self.nav_buttons: dict[str, QPushButton] = {}
        for i, (key, icon_name) in enumerate(NAV):
            b = QPushButton(names[key])
            b.setProperty("nav", "true")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            icons.set_icon(b, icon_name, tokens().side_text, 18)
            b.setToolTip(f"Ctrl+{i + 1}")
            b.clicked.connect(lambda _c=False, k=key: self.navigate(k))
            self.nav_group.addButton(b)
            self.nav_buttons[key] = b
            lay.addWidget(b)
        lay.addStretch(1)
        settings = QPushButton(tr("Paramètres"))
        settings.setProperty("nav", "true")
        settings.setCursor(Qt.PointingHandCursor)
        icons.set_icon(settings, "settings", tokens().side_text, 18)
        settings.setToolTip("Ctrl+,")
        settings.clicked.connect(lambda: self.open_settings())
        lay.addWidget(settings)
        guide = QPushButton(tr("Guide d'utilisation"))
        guide.setProperty("nav", "true")
        guide.setCursor(Qt.PointingHandCursor)
        icons.set_icon(guide, "help", tokens().side_text, 18)
        guide.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(GUIDE_URL)))
        lay.addWidget(guide)
        lay.addSpacing(12)
        self.quota_label = QLabel()
        self.quota_label.setWordWrap(True)
        self.quota_label.setStyleSheet("font-size: 12px;")
        lay.addWidget(self.quota_label)
        self.quota_bar = QProgressBar()
        self.quota_bar.setProperty("gauge", "side")
        self.quota_bar.setTextVisible(False)
        self.quota_bar.setFixedHeight(6)
        lay.addWidget(self.quota_bar)
        version = QLabel(tr("Version {v}", v=__version__))
        version.setStyleSheet("font-size: 11px; color: #7a8193;")
        lay.addWidget(version)
        return side

    def _update_sidebar(self) -> None:
        n = self.cinemas.attention_count()
        self.nav_buttons["cinemas"].setText(tr("Cinémas") + (f"   ● {n}" if n else ""))
        self.nav_buttons["cinemas"].setToolTip(
            tr("{n} cinéma(s) à régler", n=n) if n else "Ctrl+4")
        q = self.state.quota
        if q.remaining is not None:
            self.quota_label.setText(tr("{remaining} requêtes restantes cette semaine", remaining=q.remaining))
            self.quota_bar.setMaximum(max(q.limit or q.remaining, 1))
            self.quota_bar.setValue(q.remaining)
            self.quota_bar.show()
        else:
            self.quota_label.setText(tr("Requêtes : affichées après la première préparation"))
            self.quota_bar.hide()

    def navigate(self, key: str) -> None:
        if key == "planning":
            self.open_planning(self.home)
            return
        self.go(self.pages[key])

    def _shortcuts(self) -> None:
        def add(seq, fn):
            QShortcut(QKeySequence(seq), self, activated=fn)

        add("Ctrl+N", self._shortcut_prepare)
        add("Ctrl+P", lambda: self.navigate("planning"))
        add("Ctrl+1", lambda: self.navigate("home"))
        add("Ctrl+2", lambda: self.navigate("planning"))
        add("Ctrl+3", lambda: self.navigate("catalog"))
        add("Ctrl+4", lambda: self.navigate("cinemas"))
        add("Ctrl+,", lambda: self.open_settings())
        add("Ctrl+E", self._shortcut_pdf)
        add("F5", self._shortcut_refresh)

    def _shortcut_prepare(self) -> None:
        if self.stack.currentWidget() in (self.fetch, self.films, self.preview):
            return  # préparation déjà en cours
        self.go(self.home)
        if self.home.create_btn.isEnabled():
            self.home.create_btn.click()

    def _shortcut_pdf(self) -> None:
        if self.stack.currentWidget() is self.planning:
            self.planning._export_pdf()

    def _shortcut_refresh(self) -> None:
        page = self.stack.currentWidget()
        if page is self.fetch and self.fetch.refresh_btn.isEnabled():
            self.fetch.refresh_btn.click()
        elif page is self.planning:
            self.planning.show_workbook()
        elif hasattr(page, "on_enter") and page not in (self.films, self.preview):
            page.on_enter()

    # ------------------------------------------------------------------ navigation
    def check_updates(self) -> None:
        """Vérification en arrière-plan : un échec (hors ligne…) passe inaperçu."""
        from ..updates import check_for_update
        from .common import run_task

        run_task(check_for_update, on_done=self.home.show_update, on_error=lambda _e: None)

    def _select_nav(self, page) -> None:
        key = next((k for k, p in self.pages.items() if p is page), "home")
        self.nav_buttons[key].setChecked(True)
        if page in self.pages.values() and self.state.config.last_page != key:
            self.state.config.last_page = key
            try:
                self.state.config.save()
            except OSError:
                pass

    def go(self, page) -> None:
        self.stack.setCurrentWidget(page)
        self._select_nav(page)
        page.on_enter()
        self._update_sidebar()

    def _start(self, week) -> None:
        self.go(self.fetch)
        self.fetch.start(week)

    def _saved(self, sheet: str, summary: str) -> None:
        self.go(self.done)
        self.done.show_result(sheet, summary)

    def open_planning(self, origin, week=None) -> None:
        self._planning_return = origin
        self.stack.setCurrentWidget(self.planning)
        self._select_nav(self.planning)
        self.planning.show_workbook(week)
        self._update_sidebar()

    def open_draft_planning(self) -> None:
        from ..domain.planning_view import from_plan

        self._planning_return = self.preview
        self.stack.setCurrentWidget(self.planning)
        self.planning.show_draft(from_plan(self.state.plan))

    def open_settings(self, tab: str | None = None) -> None:
        before = (language(), self.state.config.theme, self.state.config.font_scale)
        dlg = SettingsDialog(self, self.state, first_run=not self.state.config.first_run_done)
        if tab:
            dlg.show_tab(tab)
        if dlg.exec():
            cfg = self.state.config
            lang = set_language(cfg.language)
            if (lang, cfg.theme, cfg.font_scale) != before:
                app = QApplication.instance()
                theme.apply(app, cfg.theme, cfg.font_scale)
                self.language_changed.emit()  # la fenêtre est reconstruite (langue, thème, texte)
                return
            page = self.stack.currentWidget()
            if page in self.pages.values():
                page.on_enter()
            self._update_sidebar()


def main() -> int:
    setup_logging()
    app = QApplication(sys.argv)
    app.setApplicationName("AVP Schedule")
    icon = Path(__file__).resolve().parents[1] / "resources" / "icon.png"
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    state = AppState.load()
    set_language(state.config.language)
    theme.apply(app, state.config.theme, state.config.font_scale)
    windows = {"main": None}

    def build() -> None:
        old = windows["main"]
        win = MainWindow(state)
        win.language_changed.connect(build)
        if old is not None:
            win.setGeometry(old.geometry())
            old.close()
            old.deleteLater()
        windows["main"] = win
        win.show()

    def excepthook(exc_type, exc, tb):
        logging.getLogger("avp_schedule").error("Erreur non gérée", exc_info=(exc_type, exc, tb))
        show_error(windows["main"], exc)

    sys.excepthook = excepthook

    def scheme_changed(*_args) -> None:  # thème « comme le système » : suivre le passage clair/sombre
        if state.config.theme in (None, "system"):
            theme.apply(app, state.config.theme, state.config.font_scale)
            build()

    try:
        QGuiApplication.styleHints().colorSchemeChanged.connect(scheme_changed)
    except AttributeError:  # Qt plus ancien
        pass
    build()
    if os.environ.get("AVP_SCHEDULE_SMOKE_TEST"):
        # Vérification de l'exécutable en CI : la fenêtre s'ouvre puis se ferme.
        QTimer.singleShot(2000, app.quit)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

"""Fenêtre principale et point d'entrée de l'application graphique."""

from __future__ import annotations

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtCore import QTimer, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMainWindow, QStackedWidget

from .. import __version__
from ..config.settings import log_dir
from .common import show_error
from .pages import DonePage, FetchPage, FilmsPage, HomePage
from .planning import PlanningPage
from .preview import PreviewPage
from .settings_dialog import SettingsDialog
from .state import AppState
from ..i18n import language, set_language, tr


def setup_logging() -> None:
    handler = RotatingFileHandler(log_dir() / "avp-schedule.log", maxBytes=1_000_000,
                                  backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)


class MainWindow(QMainWindow):
    def __init__(self, state: AppState | None = None):
        super().__init__()
        self.state = state or AppState.load()
        self.setWindowTitle(tr("AVP Schedule {__version__}", __version__=__version__))
        self.resize(1200, 760)

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.home = HomePage(self.state)
        self.fetch = FetchPage(self.state)
        self.films = FilmsPage(self.state)
        self.preview = PreviewPage(self.state)
        self.done = DonePage(self.state)
        self.planning = PlanningPage(self.state)
        self._planning_return = self.home
        for p in (self.home, self.fetch, self.films, self.preview, self.done, self.planning):
            self.stack.addWidget(p)

        self.home.start_week.connect(self._start)
        self.home.open_settings.connect(self.open_settings)
        self.home.manage_regions.connect(lambda: self.open_settings(tab="regions"))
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
        self.go(self.home)
        if self.state.config.check_updates and not os.environ.get("AVP_SCHEDULE_SMOKE_TEST"):
            self.check_updates()

    def check_updates(self) -> None:
        """Vérification en arrière-plan : un échec (hors ligne…) passe inaperçu."""
        from ..updates import check_for_update
        from .common import run_task

        run_task(check_for_update, on_done=self.home.show_update, on_error=lambda _e: None)

    def go(self, page) -> None:
        self.stack.setCurrentWidget(page)
        page.on_enter()

    def _start(self, week) -> None:
        self.go(self.fetch)
        self.fetch.start(week)

    def _saved(self, sheet: str, summary: str) -> None:
        self.go(self.done)
        self.done.show_result(sheet, summary)

    def open_planning(self, origin, week=None) -> None:
        self._planning_return = origin
        self.stack.setCurrentWidget(self.planning)
        self.planning.show_workbook(week)

    def open_draft_planning(self) -> None:
        from ..domain.planning_view import from_plan

        self._planning_return = self.preview
        self.stack.setCurrentWidget(self.planning)
        self.planning.show_draft(from_plan(self.state.plan))

    language_changed = Signal()

    def open_settings(self, tab: str | None = None) -> None:
        before = language()
        dlg = SettingsDialog(self, self.state, first_run=not self.state.config.first_run_done)
        if tab:
            dlg.show_tab(tab)
        if dlg.exec():
            if set_language(self.state.config.language) != before:
                self.language_changed.emit()  # la fenêtre est reconstruite dans la nouvelle langue
                return
            self.home.refresh()


def main() -> int:
    setup_logging()
    app = QApplication(sys.argv)
    app.setApplicationName("AVP Schedule")
    icon = Path(__file__).resolve().parents[1] / "resources" / "icon.png"
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    f = app.font()
    if f.pointSizeF() < 11:
        f.setPointSizeF(11)
        app.setFont(f)
    state = AppState.load()
    set_language(state.config.language)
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
    build()
    if os.environ.get("AVP_SCHEDULE_SMOKE_TEST"):
        # Vérification de l'exécutable en CI : la fenêtre s'ouvre puis se ferme.
        QTimer.singleShot(2000, app.quit)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

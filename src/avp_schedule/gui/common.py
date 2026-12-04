"""Briques communes de l'interface : tâches de fond, messages, aide, couleurs."""

from __future__ import annotations

import logging
import traceback
from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, Signal
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..api.client import ApiError
from ..config.settings import log_dir
from ..excel.writer import WorkbookChangedError, WorkbookLockedError
from ..i18n import tr

log = logging.getLogger("avp_schedule.gui")

GREEN = QColor("#92D050")
DAY_HEADER = QColor("#A9D08E")
TO_CHECK = QColor("#FFC000")
WARN_BG = QColor("#FFE699")
NO_WALL = QColor("#E7E6E6")


# --- Tâches de fond -------------------------------------------------------------


class _Signals(QObject):
    done = Signal(object)
    failed = Signal(object)
    progress = Signal(int, int, str)


class Task(QRunnable):
    """Exécute ``fn`` hors du fil de l'interface (l'écran ne se fige jamais)."""

    _alive: set["Task"] = set()

    def __init__(self, fn: Callable[..., Any], *args, with_progress: bool = False, **kwargs):
        super().__init__()
        self.fn, self.args, self.kwargs = fn, args, kwargs
        self.with_progress = with_progress
        self.signals = _Signals()
        self.setAutoDelete(False)

    def run(self) -> None:
        try:
            if self.with_progress:
                self.kwargs["progress"] = lambda i, n, label: self.signals.progress.emit(i, n, label)
            result = self.fn(*self.args, **self.kwargs)
        except Exception as e:  # noqa: BLE001 — remonté proprement à l'interface
            log.exception("Tâche en échec")
            self._emit(self.signals.failed, e)
        else:
            self._emit(self.signals.done, result)
        finally:
            Task._alive.discard(self)

    @staticmethod
    def _emit(signal, value) -> None:
        try:
            signal.emit(value)
        except RuntimeError:  # l'écran qui attendait le résultat a été fermé entre-temps
            pass


def run_task(
    fn: Callable[..., Any],
    *args,
    on_done: Callable[[Any], None] | None = None,
    on_error: Callable[[Exception], None] | None = None,
    on_progress: Callable[[int, int, str], None] | None = None,
    **kwargs,
) -> Task:
    task = Task(fn, *args, with_progress=on_progress is not None, **kwargs)
    if on_done:
        task.signals.done.connect(on_done, Qt.QueuedConnection)
    if on_error:
        task.signals.failed.connect(on_error, Qt.QueuedConnection)
    if on_progress:
        task.signals.progress.connect(on_progress, Qt.QueuedConnection)
    Task._alive.add(task)
    QThreadPool.globalInstance().start(task)
    return task


# --- Messages pour une personne non technique -------------------------------------


def human_message(err: Exception) -> str:
    if isinstance(err, ApiError):
        return err.message
    if isinstance(err, WorkbookChangedError):
        return (tr("Quelqu'un a modifié le classeur pendant la préparation. Rien n'a été écrit, pour ne pas effacer son travail. Cliquez sur « Réessayer » : les séances sont déjà en mémoire, la préparation sera rapide."))
    if isinstance(err, WorkbookLockedError):
        return tr("Le fichier est ouvert dans Excel. Fermez-le, puis cliquez sur « Réessayer ».")
    if isinstance(err, PermissionError):
        return tr("Le fichier ne peut pas être modifié (il est peut-être ouvert ailleurs ou en lecture seule).")
    if isinstance(err, FileNotFoundError):
        return tr("Le fichier est introuvable. A-t-il été déplacé ou renommé ?")
    if isinstance(err, ValueError) and str(err):
        return str(err)
    return tr("Une erreur inattendue s'est produite. Vous pouvez copier le rapport et l'envoyer au support.")


def support_report(err: Exception | None = None) -> str:
    lines = []
    if err is not None:
        lines.append("".join(traceback.format_exception(err)))
        detail = getattr(err, "detail", "")
        if detail:
            lines.append(tr("Détail : {detail}", detail=detail))
    logf = log_dir() / "avp-schedule.log"
    if logf.exists():
        tail = logf.read_text(encoding="utf-8", errors="replace").splitlines()[-80:]
        lines.append("--- Journal ---")
        lines.extend(tail)
    return "\n".join(lines)


def show_error(parent: QWidget, err: Exception, *, retry: Callable[[], None] | None = None) -> None:
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Warning)
    box.setWindowTitle(tr("Un problème est survenu"))
    box.setText(human_message(err))
    retry_btn = box.addButton(tr("Réessayer"), QMessageBox.AcceptRole) if retry else None
    copy_btn = box.addButton(tr("Copier le rapport pour le support"), QMessageBox.ActionRole)
    box.addButton(tr("Fermer"), QMessageBox.RejectRole)
    box.exec()
    if box.clickedButton() is copy_btn:
        QGuiApplication.clipboard().setText(support_report(err))
        QMessageBox.information(parent, tr("Rapport copié"),
                                tr("Le rapport est copié. Collez-le dans un e-mail au support."))
    elif retry_btn is not None and box.clickedButton() is retry_btn:
        retry()


# --- Mise en page ------------------------------------------------------------------


def title_label(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setProperty("role", "h1")
    return lbl


def help_button(parent: QWidget, title: str, text: str) -> QToolButton:
    btn = QToolButton(parent)
    btn.setText("?")
    btn.setToolTip(tr("Aide"))
    btn.setFixedSize(28, 28)
    btn.clicked.connect(lambda: QMessageBox.information(parent, title, text))
    return btn


def page_header(parent: QWidget, title: str, help_text: str) -> QHBoxLayout:
    row = QHBoxLayout()
    row.addWidget(title_label(title))
    row.addStretch(1)
    row.addWidget(help_button(parent, title, help_text))
    return row


def primary_button(text: str) -> QPushButton:
    btn = QPushButton(text)
    btn.setDefault(True)
    btn.setProperty("kind", "primary")
    btn.setCursor(Qt.PointingHandCursor)
    return btn


def wizard_steps() -> list[str]:
    return [tr("Séances"), tr("Films"), tr("Vérification"), tr("Enregistrement")]


class Page(QWidget):
    """Écran de l'assistant, avec en-tête et aide."""

    def __init__(self, title: str, help_text: str, step: int | None = None):
        super().__init__()
        self.layout_ = QVBoxLayout(self)
        self.layout_.setContentsMargins(28, 20, 28, 20)
        self.layout_.setSpacing(12)
        if step is not None:  # étape du parcours « préparer la semaine »
            from .widgets import Stepper

            self.layout_.addWidget(Stepper(wizard_steps(), step))
        self.layout_.addLayout(page_header(self, title, help_text))

    def on_enter(self) -> None:  # appelé à l'affichage
        pass


# --- Fiches des films saisis à la main ----------------------------------------------

_looking_up: set[str] = set()


def look_up_films(state, titles, on_done: Callable[[int], None] | None = None, limit: int = 15,
                  on_error: Callable[[Exception], None] | None = None) -> int:
    """Cherche en arrière-plan la fiche (affiche, résumé) des films encore inconnus.

    Les films saisis à la main dans le classeur n'ont pas de fiche : on la retrouve d'après le
    titre (1 à 2 requêtes par film, une seule fois). Renvoie le nombre de films cherchés.
    """
    from .. import service
    from ..api.client import get_api_key

    if not get_api_key():
        return 0
    todo = [t for t in service.films_to_look_up(state.catalog, titles)
            if t not in _looking_up][:limit]
    if not todo:
        return 0
    _looking_up.update(todo)

    def job():
        client = state.client()
        try:
            return service.find_films(client, todo, limit), client.quota
        finally:
            client.close()

    def done(result):
        found, quota = result
        _looking_up.difference_update(todo)
        state.catalog.lookups.update(found)
        state.catalog.save()
        state.note_success(quota)
        if on_done:
            try:
                on_done(sum(1 for e in found.values() if e.tmdb_id or e.poster_url))
            except RuntimeError:  # écran fermé entre-temps
                pass

    def failed(err):
        _looking_up.difference_update(todo)
        state.note_error(err)
        if on_error:
            try:
                on_error(err)
            except RuntimeError:
                pass

    run_task(job, on_done=done, on_error=failed)
    return len(todo)

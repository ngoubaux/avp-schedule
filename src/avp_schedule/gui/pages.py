"""Écrans du parcours « créer la semaine »."""

from __future__ import annotations

import logging
import shutil
from datetime import date, timedelta
from pathlib import Path

from PySide6.QtCore import QDate, Qt, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import __version__, net, posters, service
from ..api.client import REQUESTS_PER_CINEMA_FREE
from ..config.settings import COUNTRIES
from ..domain.models import FilmInfo
from ..domain.week import day_label, week_label, week_start_for
from ..excel import reader
from .common import Page, primary_button, run_task, show_error
from .films_catalog import poster_problem_text
from .theme import tokens
from .widgets import button, flow_row, toast
from .state import AppState
from ..i18n import is_english, tr

log = logging.getLogger(__name__)


# =============================================================================
# 2. Récupération des séances
# =============================================================================


class FetchPage(Page):
    finished = Signal()
    cancelled = Signal()

    def __init__(self, state: AppState):
        super().__init__(
            tr("Récupération des séances"),
            tr("L'application interroge le service des séances pour chaque cinéma, et ne garde que les séances en salle Dolby Cinema. Un cinéma en erreur sera à compléter à la main."),
            step=0,
        )
        self.state = state
        self.week_label = QLabel()
        self.layout_.addWidget(self.week_label)
        self.bar = QProgressBar()
        self.layout_.addWidget(self.bar)
        self.list = QListWidget()
        self.list.setToolTip(tr("Double-cliquez sur un cinéma pour ouvrir son site"))
        self.list.itemDoubleClicked.connect(_open_item_url)
        self.layout_.addWidget(self.list, 1)
        self.usage = QLabel()
        self.usage.setStyleSheet("color:gray")
        self.layout_.addWidget(self.usage)
        row = QHBoxLayout()
        self.back = QPushButton(tr("Retour à l'accueil"))
        self.back.clicked.connect(self.cancelled.emit)
        row.addWidget(self.back)
        self.refresh_btn = QPushButton(tr("Actualiser (sans cache)"))
        self.refresh_btn.setToolTip(tr("Redemande toutes les séances au service, sans utiliser celles gardées en mémoire. À utiliser si un cinéma a changé son programme."))
        self.refresh_btn.clicked.connect(lambda: self.start(self.state.week_start, force=True))
        row.addWidget(self.refresh_btn)
        row.addStretch(1)
        self.next = primary_button(tr("Continuer"))
        self.next.clicked.connect(self.finished.emit)
        row.addWidget(self.next)
        self.layout_.addLayout(row)

    def start(self, week: date, force: bool = False) -> None:
        q = self.state.quota
        linked = sum(1 for c in self.state.region.cinemas if c.is_auto)
        need = linked * REQUESTS_PER_CINEMA_FREE
        if q.remaining is not None and q.limit is not None and q.limit <= 150 and q.remaining < need:
            if QMessageBox.question(
                self, tr("Recherches restantes"),
                tr("Il reste {remaining} recherches cette semaine, et une semaine complète en demande environ {need} avec l'offre gratuite. Certains cinémas risquent d'être à compléter à la main. Continuer quand même ?", remaining=q.remaining, need=need),
            ) != QMessageBox.Yes:
                self.cancelled.emit()
                return
        self.state.week_start = week
        self.week_label.setText(tr("{name} — semaine {v}", name=self.state.region.name, v=week_label(week)))
        self.list.clear()
        self.bar.setValue(0)
        self.next.setEnabled(False)
        self.back.setEnabled(False)
        self.refresh_btn.setEnabled(False)
        self.usage.setText("")
        try:
            client = self.state.client()
        except Exception as e:  # noqa: BLE001
            self.back.setEnabled(True)
            self.state.note_error(e)
            show_error(self, e)
            return

        def job(progress):
            try:
                plan = service.build_week_plan(self.state.config, self.state.region,
                                               self.state.catalog, week,
                                               service.api_fetcher(client, force=force), progress)
                if hasattr(client, "english_movie"):
                    service.enrich_english(plan, client, self.state.catalog)
                posters = _download_posters(plan.films.values())
                return plan, posters, client.quota, getattr(client, "requests", 0)
            finally:
                client.close()

        run_task(job, on_done=self._done, on_error=self._failed, on_progress=self._progress)

    def _progress(self, i: int, n: int, name: str) -> None:
        self.bar.setMaximum(max(n, 1))
        self.bar.setValue(i)
        if name:
            self.list.addItem(f"…  {name}")

    def _done(self, result) -> None:
        plan, posters, quota, used = result
        self.state.plan, self.state.posters, self.state.quota = plan, posters, quota
        if plan.config_changed:  # ex. salle Dolby découverte : on la retient
            self.state.config.save()
        rooms = {c.name: c.dolby_rooms for c in self.state.region.cinemas}
        t = tokens()
        autos = [c for c in plan.cinemas if c.has_wall and not c.manual]
        if used or not autos or any(not c.error for c in autos):
            self.state.note_success(quota)
        usage = tr("{used} requête{v} au service des séances", used=used, v='s' if used > 1 else '')
        if used == 0:
            usage = tr("Aucune requête : séances déjà en mémoire (moins de 30 min)")
        if quota.remaining is not None:
            usage += tr(" — {remaining} restantes cette semaine", remaining=quota.remaining)
        self.usage.setText(usage)
        self.list.clear()
        for c in plan.cinemas:
            if not c.has_wall:
                text, color = tr("—  {name} : sans mur d'images", name=c.name), t.text3
            elif c.manual:
                kept = tr(" (saisies de l'équipe conservées)") if plan.update_existing else ""
                text, color = tr("✎  {name} : saisie manuelle{kept}", name=c.name, kept=kept), t.accent
            elif c.error:
                text, color = tr("⚠  {name} : à compléter à la main ({error})", name=c.name, error=c.error), t.warn
            elif not c.rows:
                text, color = tr("✔  {name} : aucune séance Dolby Cinema cette semaine", name=c.name), t.ok
            else:
                n = len(c.showtimes)
                room = f" — {', '.join(rooms.get(c.name) or [])}" if rooms.get(c.name) else ""
                text, color = tr("✔  {name} : {n} séance{v} Dolby{room}", name=c.name, n=n, v='s' if n > 1 else '', room=room), t.ok
                if c.unpublished_from:
                    text = tr("⏳  {name} : {n} séance{v} Dolby — programme à partir du {day} pas encore publié",
                              name=c.name, n=n, v='s' if n > 1 else '', day=day_label(c.unpublished_from))
                    color = t.warn
            if c.url:
                text += "   🔗"
            item = QListWidgetItem(text)
            item.setForeground(QColor(color))
            item.setData(Qt.UserRole, c.url)
            self.list.addItem(item)
        self.next.setEnabled(True)
        self.back.setEnabled(True)
        self.refresh_btn.setEnabled(True)

    def _failed(self, err: Exception) -> None:
        self.back.setEnabled(True)
        self.refresh_btn.setEnabled(True)
        self.state.note_error(err)
        show_error(self, err, retry=lambda: self.start(self.state.week_start))


def _open_item_url(item: QListWidgetItem) -> None:
    url = item.data(Qt.UserRole)
    if url:
        QDesktopServices.openUrl(QUrl(url))


def _download_posters(films, timeout: float = 6.0) -> dict[str, bytes]:
    """Affiches des films, par clé de film (cache disque, au mieux)."""
    from .. import posters

    films = [f for f in films if posters.best_url(f)]
    data = posters.fetch_many([posters.best_url(f) for f in films], timeout=timeout,
                              alternates=posters.alternates_of(films))
    return {f.key: data[posters.best_url(f)] for f in films if posters.best_url(f) in data}


# =============================================================================
# 3. Films de la semaine
# =============================================================================


class FilmCard(QFrame):
    """Une fiche film : de quoi choisir la vidéo du mur sans regarder le film."""

    changed = Signal()

    def __init__(self, film: FilmInfo, contents: list[str], poster: bytes | None, compact: bool):
        super().__init__()
        self.film = film
        self.setProperty("card", "true")
        lay = QHBoxLayout(self)

        if not compact:
            img = QLabel()
            img.setFixedSize(110, 165)
            img.setAlignment(Qt.AlignCenter)
            pm = QPixmap()
            if poster and pm.loadFromData(poster):
                img.setPixmap(pm.scaled(110, 165, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            else:
                img.setText(tr("Pas d'affiche"))
                img.setStyleSheet("background: palette(midlight); color: palette(placeholder-text); border-radius: 6px;")
            lay.addWidget(img)

        body = QVBoxLayout()
        meta = [str(film.year) if film.year else None,
                f"{film.duration_min} min" if film.duration_min else None,
                ", ".join(film.genres) if film.genres else None]
        head = QLabel(tr("<b>{title}</b>  <span style='color:gray'>{v}</span>", title=film.title, v=' · '.join(m for m in meta if m)))
        head.setWordWrap(True)
        body.addWidget(head)
        synopsis = ((film.synopsis_en or film.synopsis) if is_english()
                    else (film.synopsis or film.synopsis_en))
        if synopsis and not compact:
            syn = QLabel(synopsis if len(synopsis) < 420 else synopsis[:417] + "…")
            syn.setWordWrap(True)
            syn.setProperty("role", "muted")
            body.addWidget(syn)

        form = QFormLayout()
        self.title_edit = QLineEdit(film.sheet_title)
        self.title_edit.setToolTip(tr("Titre écrit en colonne A du classeur (titre international)"))
        self.title_edit.textChanged.connect(self._title)
        form.addRow(tr("Titre dans le classeur :"), self.title_edit)
        self.combo = QComboBox()
        self.combo.addItems(contents)
        if film.content and film.content not in contents:
            self.combo.addItem(film.content)
        self.combo.setCurrentText(film.content or "")
        self.combo.currentTextChanged.connect(self._content)
        reason = QLabel(f"<i>{film.suggestion_reason}</i>")
        reason.setStyleSheet("color:gray")
        vid = QHBoxLayout()
        vid.addWidget(self.combo)
        vid.addWidget(reason, 1)
        form.addRow(tr("Vidéo du mur :"), vid)
        if not compact:
            self.custom = QCheckBox(tr("Ce film a une vidéo spécifique (Custom)"))
            self.custom.setChecked(film.content == "Custom")
            self.custom.toggled.connect(self._custom)
            form.addRow("", self.custom)
        body.addLayout(form)
        lay.addLayout(body, 1)

    def _title(self, t: str) -> None:
        self.film.sheet_title = t.strip() or self.film.title
        self.changed.emit()

    def _content(self, c: str) -> None:
        self.film.content = c or None
        if hasattr(self, "custom"):
            self.custom.blockSignals(True)
            self.custom.setChecked(c == "Custom")
            self.custom.blockSignals(False)
        self.changed.emit()

    def _custom(self, on: bool) -> None:
        if on:
            self.combo.setCurrentText(tr("Custom"))
        elif self.combo.currentText() == "Custom":
            self.combo.setCurrentText(self.film.suggested_content
                                      if self.film.suggested_content != "Custom"
                                      else self.combo.itemText(1))


class FilmsPage(Page):
    back = Signal()
    finished = Signal()

    def __init__(self, state: AppState):
        super().__init__(
            tr("Films de la semaine"),
            tr("Pour chaque nouveau film, vérifiez la vidéo proposée pour le mur d'images à l'aide du résumé et des genres. Les films déjà connus reprennent leur vidéo habituelle ; vous pouvez la changer."),
            step=1,
        )
        self.state = state
        self.info = QLabel()
        self.info.setWordWrap(True)
        self.layout_.addWidget(self.info)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.layout_.addWidget(self.scroll, 1)
        row = QHBoxLayout()
        b = QPushButton(tr("Retour"))
        b.clicked.connect(self.back.emit)
        row.addWidget(b)
        row.addStretch(1)
        self.next = primary_button(tr("Valider ces choix et voir l'aperçu"))
        self.next.clicked.connect(self.finished.emit)
        row.addWidget(self.next)
        self.layout_.addLayout(row)

    def on_enter(self) -> None:
        plan = self.state.plan
        used = {r.film_key for c in plan.cinemas for r in c.rows}
        films = [f for k, f in plan.films.items() if k in used]
        new = sorted((f for f in films if f.is_new), key=lambda f: f.title)
        known = sorted((f for f in films if not f.is_new), key=lambda f: f.title)

        holder = QWidget()
        lay = QVBoxLayout(holder)
        contents = self.state.config.contents
        if new:
            lay.addWidget(QLabel(tr("<h3>Nouveaux films ({v})</h3>", v=len(new))))
            for f in new:
                card = FilmCard(f, contents, self.state.posters.get(f.key), compact=False)
                card.changed.connect(self._check)
                lay.addWidget(card)
        if known:
            toggle = QPushButton(tr("▸ Films déjà connus ({v}) — cliquer pour afficher", v=len(known)))
            toggle.setFlat(True)
            toggle.setStyleSheet("text-align:left; font-weight:bold")
            known_box = QWidget()
            kl = QVBoxLayout(known_box)
            kl.setContentsMargins(0, 0, 0, 0)
            for f in known:
                card = FilmCard(f, contents, None, compact=True)
                card.changed.connect(self._check)
                kl.addWidget(card)
            known_box.setVisible(not new)
            toggle.clicked.connect(lambda: (known_box.setVisible(not known_box.isVisible())))
            lay.addWidget(toggle)
            lay.addWidget(known_box)
        if not films:
            lay.addWidget(QLabel(tr("Aucune séance Dolby Cinema cette semaine : rien à choisir.")))
        lay.addStretch(1)
        self.scroll.setWidget(holder)
        info = tr("{v} nouveau{v2} film{v3} à vérifier, {v4} déjà connu{v5}.", v=len(new), v2='x' if len(new) > 1 else '', v3='s' if len(new) > 1 else '', v4=len(known), v5='s' if len(known) > 1 else '')
        missing = [f for f in new if posters.best_url(f) and f.key not in self.state.posters]
        problem = poster_problem_text() if missing else None
        if problem:
            info += "<br><span style='color:gray'>" + problem + "</span>"
        self.info.setText(info)
        self._check()

    def _check(self) -> None:
        missing = self.state.plan.films_missing_content()
        self.next.setEnabled(not missing)
        self.next.setToolTip(tr("Choisissez une vidéo pour chaque film") if missing else "")


# =============================================================================
# 5. Enregistrement
# =============================================================================


class DonePage(Page):
    home = Signal()
    show_planning = Signal()

    def __init__(self, state: AppState):
        super().__init__(
            tr("Enregistrement"),
            tr("La feuille est ajoutée en premier dans le classeur. Une copie du classeur est faite avant chaque enregistrement dans le dossier « Sauvegardes »."),
            step=4,
        )
        self.state = state
        self.msg = QLabel()
        self.msg.setWordWrap(True)
        f = self.msg.font()
        f.setPointSizeF(f.pointSizeF() * 1.2)
        self.msg.setFont(f)
        self.layout_.addWidget(self.msg)
        row_box, row = flow_row(spacing=8)
        self.plan_btn = button(tr("Voir le planning"), "primary", "calendar")
        self.plan_btn.clicked.connect(self.show_planning.emit)
        row.addWidget(self.plan_btn)
        self.open_wb = QPushButton(tr("Ouvrir le classeur"))
        self.open_wb.clicked.connect(lambda: QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(self.state.workbook))))
        row.addWidget(self.open_wb)
        self.open_dir = QPushButton(tr("Ouvrir le dossier"))
        self.open_dir.clicked.connect(lambda: QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(self.state.workbook.parent))))
        row.addWidget(self.open_dir)
        self.undo = QPushButton(tr("Annuler la dernière écriture"))
        self.undo.clicked.connect(self._undo)
        row.addWidget(self.undo)
        self.layout_.addWidget(row_box)
        self.layout_.addStretch(1)
        h = QPushButton(tr("Retour à l'accueil"))
        h.clicked.connect(self.home.emit)
        self.layout_.addWidget(h, 0, Qt.AlignRight)

    def show_result(self, sheet: str, summary: str) -> None:
        verb = tr("mise à jour") if self.state.plan and self.state.plan.update_existing else tr("créée")
        self.msg.setText(tr("✔  Semaine <b>{sheet}</b> {verb} : {summary}.", sheet=sheet, verb=verb, summary=summary))
        self.undo.setEnabled(self.state.last_backup is not None)
        toast(self, tr("Semaine {sheet} enregistrée dans le classeur", sheet=sheet))

    def _undo(self) -> None:
        bkp, wb = self.state.last_backup, self.state.workbook
        if not bkp or not bkp.exists():
            return
        if QMessageBox.question(self, tr("Annuler la dernière écriture"),
                                tr("Le classeur va être remis dans l'état d'avant l'enregistrement. Continuer ?")) != QMessageBox.Yes:
            return
        from ..excel.writer import WorkbookLockedError, is_open_in_excel

        try:
            if is_open_in_excel(wb):
                raise WorkbookLockedError(str(wb))
            shutil.copy2(bkp, wb)
        except Exception as e:  # noqa: BLE001
            show_error(self, e, retry=self._undo)
            return
        self.state.last_backup = None
        self.undo.setEnabled(False)
        self.msg.setText(tr("Le classeur a été remis dans son état précédent."))
        toast(self, tr("Le classeur a été remis dans son état précédent."), "warn")

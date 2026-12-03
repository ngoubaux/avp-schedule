"""Écrans du parcours « créer la semaine »."""

from __future__ import annotations

import logging
import shutil
from datetime import date, timedelta
from pathlib import Path

from PySide6.QtCore import QDate, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QPixmap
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

from .. import __version__, net, service
from ..api.client import REQUESTS_PER_CINEMA_FREE
from ..config.settings import COUNTRIES
from ..domain.models import FilmInfo
from ..domain.week import week_label, week_start_for
from ..excel import reader
from .common import Page, primary_button, run_task, show_error
from .state import AppState
from ..i18n import is_english, tr

log = logging.getLogger(__name__)


# =============================================================================
# 1. Accueil
# =============================================================================


class HomePage(Page):
    start_week = Signal(object)  # date du mercredi
    open_settings = Signal()
    manage_regions = Signal()
    show_planning = Signal()

    def __init__(self, state: AppState):
        super().__init__(
            "AVP Schedule",
            tr("Cet écran prépare la feuille de la semaine à envoyer au programmateur du mur d'images. Choisissez le classeur, vérifiez la semaine proposée, puis cliquez sur « Créer la semaine »."),
        )
        self.state = state
        lay = self.layout_

        # Bandeau « nouvelle version disponible » (caché tant qu'il n'y a rien à proposer).
        self.update_banner = QFrame()
        self.update_banner.setFrameShape(QFrame.StyledPanel)
        self.update_banner.setStyleSheet("QFrame { background:#e8f1fd; border:1px solid #257de0; "
                                         "border-radius:6px; } QLabel { color:#0e3d7e; border:none; }")
        ub = QHBoxLayout(self.update_banner)
        self.update_label = QLabel()
        self.update_label.setWordWrap(True)
        ub.addWidget(self.update_label, 1)
        self.update_dl = QPushButton(tr("Télécharger"))
        self.update_dl.clicked.connect(self._download_update)
        ub.addWidget(self.update_dl)
        later = QPushButton(tr("Plus tard"))
        later.clicked.connect(self.update_banner.hide)
        ub.addWidget(later)
        skip = QPushButton(tr("Ignorer cette version"))
        skip.clicked.connect(self._skip_update)
        ub.addWidget(skip)
        self.update_banner.hide()
        self._update = None
        lay.addWidget(self.update_banner)

        region_row = QHBoxLayout()
        region_row.addWidget(QLabel(tr("<b>Région :</b>")))
        self.region_combo = QComboBox()
        self.region_combo.setMinimumWidth(240)
        self.region_combo.currentIndexChanged.connect(self._region_changed)
        region_row.addWidget(self.region_combo)
        manage = QPushButton(tr("Gérer les régions…"))
        manage.clicked.connect(self.manage_regions.emit)
        region_row.addWidget(manage)
        self.region_info = QLabel()
        self.region_info.setStyleSheet("color:gray")
        region_row.addWidget(self.region_info, 1)
        lay.addLayout(region_row)

        box = QFrame()
        box.setFrameShape(QFrame.StyledPanel)
        form = QGridLayout(box)
        form.addWidget(QLabel(tr("<b>Classeur Excel</b>")), 0, 0)
        self.file_label = QLabel(tr("Aucun classeur choisi"))
        self.file_label.setWordWrap(True)
        form.addWidget(self.file_label, 0, 1)
        choose = QPushButton(tr("Choisir un autre fichier…"))
        choose.clicked.connect(self.choose_file)
        form.addWidget(choose, 0, 2)
        form.addWidget(QLabel(tr("<b>Dernières semaines</b>")), 1, 0, Qt.AlignTop)
        self.weeks_label = QLabel("—")
        form.addWidget(self.weeks_label, 1, 1, 1, 2)
        form.setColumnStretch(1, 1)
        lay.addWidget(box)

        week_row = QHBoxLayout()
        week_row.addWidget(QLabel(tr("Semaine à créer :")))
        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("dd/MM/yyyy")
        self.date_edit.dateChanged.connect(self._date_changed)
        week_row.addWidget(self.date_edit)
        self.week_label = QLabel()
        week_row.addWidget(self.week_label, 1)
        lay.addLayout(week_row)

        self.create_btn = primary_button(tr("Créer la semaine"))
        self.create_btn.clicked.connect(self._create)
        lay.addWidget(self.create_btn)
        self.planning_btn = QPushButton(tr("📅  Voir le planning des semaines"))
        self.planning_btn.setMinimumHeight(36)
        self.planning_btn.setToolTip(tr("Affiche ce que le mur diffuse, cinéma par cinéma, jour par jour"))
        self.planning_btn.clicked.connect(self.show_planning.emit)
        lay.addWidget(self.planning_btn)

        lay.addStretch(1)
        bottom = QHBoxLayout()
        self.quota_label = QLabel()
        self.quota_label.setStyleSheet("color: gray")
        bottom.addWidget(self.quota_label, 1)
        settings = QPushButton(tr("Paramètres"))
        settings.clicked.connect(self.open_settings.emit)
        bottom.addWidget(settings)
        lay.addLayout(bottom)

    def on_enter(self) -> None:
        self.refresh()

    # -- mise à jour de l'application --
    def show_update(self, info) -> None:
        if info is None or info.version == self.state.config.skipped_version:
            return
        self._update = info
        self.update_label.setText(
            tr("<b>Une nouvelle version d'AVP Schedule est disponible : {version}</b> (vous avez la {__version__}). Téléchargez-la, fermez l'application, puis remplacez l'ancienne par la nouvelle : vos réglages sont conservés.", version=info.version, __version__=__version__))
        self.update_banner.show()

    def _download_update(self) -> None:
        if self._update:
            QDesktopServices.openUrl(QUrl(self._update.download_url))
            if self._update.page_url != self._update.download_url:
                QDesktopServices.openUrl(QUrl(self._update.page_url))  # notes de version

    def _skip_update(self) -> None:
        if self._update:
            self.state.config.skipped_version = self._update.version
            self.state.config.save()
        self.update_banner.hide()

    def _fill_regions(self) -> None:
        cfg = self.state.config
        self.region_combo.blockSignals(True)
        self.region_combo.clear()
        for r in cfg.regions:
            country = tr(COUNTRIES.get(r.country, r.country))
            label = r.name if r.name == country else f"{r.name}  ({country})"
            self.region_combo.addItem(label, r.name)
        self.region_combo.setCurrentIndex(max(0, cfg.regions.index(self.state.region)))
        self.region_combo.blockSignals(False)
        reg = self.state.region
        walls = [c for c in reg.cinemas if c.has_wall]
        n_auto = sum(c.is_auto for c in walls)
        n = len(reg.cinemas)
        text = tr("{n} cinéma{v} : {n_auto} calculé{v2} automatiquement", n=n, v='s' if n > 1 else '', n_auto=n_auto, v2='s' if n_auto > 1 else '')
        if len(walls) - n_auto:
            text += tr(", {v} en saisie manuelle", v=len(walls) - n_auto)
        self.region_info.setText(text)

    def _region_changed(self, idx: int) -> None:
        name = self.region_combo.itemData(idx)
        if name and name != self.state.config.current_region:
            self.state.config.current_region = name
            self.state.config.save()
            self.refresh()

    def refresh(self) -> None:
        self._fill_regions()
        wb = self.state.workbook
        if not wb or not wb.exists():
            self.file_label.setText(tr("Aucun classeur choisi. Cliquez sur « Choisir un autre fichier… »."))
            self.weeks_label.setText("—")
            self.create_btn.setEnabled(False)
            self.planning_btn.setEnabled(False)
            self._existing = set()
            self._set_week(week_start_for(date.today(), self.state.region.week_start_day))
            return
        self.file_label.setText(f"{wb.name}\n<small>{wb.parent}</small>".replace("\n", "<br>"))
        self.file_label.setTextFormat(Qt.RichText)
        try:
            sheets = reader.week_sheets(reader.load_cached(wb))
        except Exception as e:  # noqa: BLE001
            show_error(self, e)
            sheets = []
        self.weeks_label.setText("<br>".join(ws.title.strip() for _, ws in sheets[:4]) or "aucune")
        self._existing = {s for s, _ in sheets}
        start_day = sheets[0][0].weekday() if sheets else self.state.region.week_start_day
        nxt = (sheets[0][0] + timedelta(days=7) if sheets
               else week_start_for(date.today(), start_day))
        self._set_week(nxt)
        self._date_changed(self.date_edit.date())
        self.create_btn.setEnabled(True)
        self.planning_btn.setEnabled(bool(sheets))
        q = self.state.quota
        if q.remaining is not None:
            self.quota_label.setText(tr("{remaining} recherches restantes cette semaine", remaining=q.remaining))

    def _set_week(self, d: date) -> None:
        self.date_edit.setDate(QDate(d.year, d.month, d.day))

    def _date_changed(self, qd: QDate) -> None:
        d = week_start_for(date(qd.year(), qd.month(), qd.day()), self.state.region.week_start_day)
        if (qd.year(), qd.month(), qd.day()) != (d.year, d.month, d.day):
            self._set_week(d)  # toujours le premier jour de la semaine de cinéma
            return
        self.week_label.setText(week_label(d))
        if d in getattr(self, "_existing", set()):
            self.create_btn.setText(tr("Mettre à jour la semaine {v}", v=week_label(d)))
        else:
            self.create_btn.setText(tr("Créer la semaine {v}", v=week_label(d)))

    def selected_week(self) -> date:
        qd = self.date_edit.date()
        return date(qd.year(), qd.month(), qd.day())

    def choose_file(self) -> None:
        start = str(self.state.workbook.parent) if self.state.workbook else str(Path.home())
        path, _ = QFileDialog.getOpenFileName(self, tr("Choisir le classeur Excel"), start,
                                              tr("Classeurs Excel (*.xlsx)"))
        if not path:
            return
        region = self.state.region
        region.workbook = path
        p = Path(path)
        try:
            if not region.cinemas:
                n = service.import_cinemas(p, region, self.state.config.contents, self.state.config)
                log.info("%d cinémas importés du classeur pour %s", n, region.name)
            service.import_history(p, self.state.config, self.state.catalog)
        except Exception as e:  # noqa: BLE001
            show_error(self, e)
        self.state.save()
        self.refresh()
        if not self.state.config.first_run_done:
            self.open_settings.emit()

    def _create(self) -> None:
        wk = self.selected_week()
        try:
            sheets = reader.week_sheets(reader.load_cached(self.state.workbook))
        except Exception as e:  # noqa: BLE001
            show_error(self, e)
            return
        if any(s == wk for s, _ in sheets):
            if QMessageBox.question(
                self, "Mettre à jour la semaine",
                "Cette semaine existe déjà dans le classeur.\n\n"
                "Seuls les cinémas calculés automatiquement seront mis à jour. Ce que l'équipe a "
                "saisi pour les cinémas en saisie manuelle est conservé tel quel.\n\nContinuer ?",
            ) != QMessageBox.Yes:
                return
        elif not any(c.is_auto for c in self.state.region.cinemas):
            if QMessageBox.question(
                self, "Aucun cinéma automatique",
                "Aucun cinéma de cette région n'est relié au service des séances : la feuille "
                "sera préparée pour une saisie à la main (films et vidéos de la semaine "
                "précédente, sans horaires).\n\nContinuer ?",
            ) != QMessageBox.Yes:
                return
        self.start_week.emit(wk)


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
                self, "Recherches restantes",
                f"Il reste {q.remaining} recherches cette semaine, et une semaine complète en "
                f"demande environ {need} avec l'offre gratuite. Certains cinémas risquent "
                "d'être à compléter à la main. Continuer quand même ?",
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
        usage = tr("{used} requête{v} au service des séances", used=used, v='s' if used > 1 else '')
        if used == 0:
            usage = tr("Aucune requête : séances déjà en mémoire (moins de 30 min)")
        if quota.remaining is not None:
            usage += tr(" — {remaining} restantes cette semaine", remaining=quota.remaining)
        self.usage.setText(usage)
        self.list.clear()
        for c in plan.cinemas:
            if not c.has_wall:
                text, color = tr("—  {name} : sans mur d'images", name=c.name), Qt.gray
            elif c.manual:
                kept = tr(" (saisies de l'équipe conservées)") if plan.update_existing else ""
                text, color = tr("✎  {name} : saisie manuelle{kept}", name=c.name, kept=kept), Qt.darkBlue
            elif c.error:
                text, color = tr("⚠  {name} : à compléter à la main ({error})", name=c.name, error=c.error), Qt.darkYellow
            elif not c.rows:
                text, color = tr("✔  {name} : aucune séance Dolby Cinema cette semaine", name=c.name), Qt.darkGreen
            else:
                n = len(c.showtimes)
                room = f" — {', '.join(rooms.get(c.name) or [])}" if rooms.get(c.name) else ""
                text, color = tr("✔  {name} : {n} séance{v} Dolby{room}", name=c.name, n=n, v='s' if n > 1 else '', room=room), Qt.darkGreen
            if c.url:
                text += "   🔗"
            item = QListWidgetItem(text)
            item.setForeground(color)
            item.setData(Qt.UserRole, c.url)
            self.list.addItem(item)
        self.next.setEnabled(True)
        self.back.setEnabled(True)
        self.refresh_btn.setEnabled(True)

    def _failed(self, err: Exception) -> None:
        self.back.setEnabled(True)
        self.refresh_btn.setEnabled(True)
        show_error(self, err, retry=lambda: self.start(self.state.week_start))


def _open_item_url(item: QListWidgetItem) -> None:
    url = item.data(Qt.UserRole)
    if url:
        QDesktopServices.openUrl(QUrl(url))


def _download_posters(films, timeout: float = 6.0) -> dict[str, bytes]:
    """Affiches des films, par clé de film (cache disque, au mieux)."""
    from .. import posters

    films = [f for f in films if f.poster_url]
    data = posters.fetch_many([f.poster_url for f in films], timeout=timeout)
    return {f.key: data[f.poster_url] for f in films if f.poster_url in data}


# =============================================================================
# 3. Films de la semaine
# =============================================================================


class FilmCard(QFrame):
    """Une fiche film : de quoi choisir la vidéo du mur sans regarder le film."""

    changed = Signal()

    def __init__(self, film: FilmInfo, contents: list[str], poster: bytes | None, compact: bool):
        super().__init__()
        self.film = film
        self.setFrameShape(QFrame.StyledPanel)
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
                img.setStyleSheet("background:#eee; color:#888")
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
            syn.setStyleSheet("color:#444")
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
        self.info.setText(
            tr("{v} nouveau{v2} film{v3} à vérifier, {v4} déjà connu{v5}.", v=len(new), v2='x' if len(new) > 1 else '', v3='s' if len(new) > 1 else '', v4=len(known), v5='s' if len(known) > 1 else '')
        )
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
        )
        self.state = state
        self.msg = QLabel()
        self.msg.setWordWrap(True)
        f = self.msg.font()
        f.setPointSizeF(f.pointSizeF() * 1.2)
        self.msg.setFont(f)
        self.layout_.addWidget(self.msg)
        row = QHBoxLayout()
        self.plan_btn = primary_button(tr("📅  Voir le planning"))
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
        row.addStretch(1)
        self.layout_.addLayout(row)
        self.layout_.addStretch(1)
        h = QPushButton(tr("Retour à l'accueil"))
        h.clicked.connect(self.home.emit)
        self.layout_.addWidget(h, 0, Qt.AlignRight)

    def show_result(self, sheet: str, summary: str) -> None:
        verb = tr("mise à jour") if self.state.plan and self.state.plan.update_existing else tr("créée")
        self.msg.setText(tr("✔  Semaine <b>{sheet}</b> {verb} : {summary}.", sheet=sheet, verb=verb, summary=summary))
        self.undo.setEnabled(self.state.last_backup is not None)

    def _undo(self) -> None:
        bkp, wb = self.state.last_backup, self.state.workbook
        if not bkp or not bkp.exists():
            return
        if QMessageBox.question(self, "Annuler la dernière écriture",
                                "Le classeur va être remis dans l'état d'avant l'enregistrement. "
                                "Continuer ?") != QMessageBox.Yes:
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

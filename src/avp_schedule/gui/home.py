"""Accueil en tableau de bord : la semaine à préparer, ce qui reste à faire, l'historique."""

from __future__ import annotations

import logging
from datetime import date, timedelta
from pathlib import Path

from PySide6.QtCore import QDate, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QButtonGroup,
    QCalendarWidget,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from .. import __version__, posters, service
from ..api.client import get_api_key
from ..domain import countries
from ..domain.content import title_key
from ..domain.dashboard import estimate_requests, next_week, recent_weeks
from ..domain.week import week_label, week_start_for
from ..excel import reader
from ..i18n import is_english, tr
from .common import look_up_films, run_task, show_error
from .planning import content_color
from .theme import tokens
from .widgets import (
    Card,
    ClickCard,
    EmptyState,
    PosterTile,
    StatTile,
    StatusDot,
    badge,
    button,
    label,
)

log = logging.getLogger(__name__)

FR_DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
FR_MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
             "octobre", "novembre", "décembre"]


def short_day(d: date) -> str:
    """« jeudi 3 décembre » / « Thursday 3 December »."""
    if is_english():
        from ..domain.week import EN_DAYS, EN_MONTHS

        return f"{EN_DAYS[d.weekday()]} {d.day} {EN_MONTHS[d.month - 1]}"
    return f"{FR_DAYS[d.weekday()]} {d.day} {FR_MONTHS[d.month - 1]}"


def clear(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.hide()
            w.setParent(None)
            w.deleteLater()
        elif item.layout():
            clear(item.layout())


class WeekPicker(QDialog):
    """Choisir une autre semaine (premier jour de la semaine de cinéma)."""

    def __init__(self, parent, current: date):
        super().__init__(parent)
        self.setWindowTitle(tr("Choisir une autre semaine"))
        lay = QVBoxLayout(self)
        lay.addWidget(label(tr("Choisissez n'importe quel jour de la semaine voulue."), "muted", wrap=True))
        self.cal = QCalendarWidget()
        self.cal.setSelectedDate(QDate(current.year, current.month, current.day))
        lay.addWidget(self.cal)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(tr("Choisir"))
        bb.button(QDialogButtonBox.Cancel).setText(tr("Annuler"))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def value(self) -> date:
        q = self.cal.selectedDate()
        return date(q.year(), q.month(), q.day())


class HomePage(QWidget):
    start_week = Signal(object)  # premier jour de la semaine à préparer
    open_settings = Signal()
    manage_regions = Signal()
    show_planning = Signal()
    open_week = Signal(object)  # planning d'une semaine précise
    go_cinemas = Signal()

    def __init__(self, state):
        super().__init__()
        self.state = state
        self._existing: set[date] = set()
        self._target: date | None = None
        self._update = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        outer.addWidget(scroll)
        body = QWidget()
        scroll.setWidget(body)
        self.lay = QVBoxLayout(body)
        self.lay.setContentsMargins(28, 22, 28, 22)
        self.lay.setSpacing(18)

        # En-tête : bonjour, région, classeur
        top = QHBoxLayout()
        hello = QVBoxLayout()
        hello.setSpacing(2)
        self.hello = label("", "h1")
        self.subtitle = label("", "muted", wrap=True)
        hello.addWidget(self.hello)
        hello.addWidget(self.subtitle)
        top.addLayout(hello, 1)
        self.pills_box = QFrame()
        self.pills_box.setProperty("card", "true")
        self.pills = QHBoxLayout(self.pills_box)
        self.pills.setContentsMargins(4, 4, 4, 4)
        self.pills.setSpacing(4)
        self.pill_group = QButtonGroup(self)
        self.pill_group.setExclusive(True)
        top.addWidget(self.pills_box, 0, Qt.AlignVCenter)
        self.file_chip = QFrame()
        self.file_chip.setProperty("card", "true")
        fc = QHBoxLayout(self.file_chip)
        fc.setContentsMargins(10, 4, 6, 4)
        self.file_icon = QLabel()
        fc.addWidget(self.file_icon)
        self.file_label = label("")
        self.file_label.setMaximumWidth(260)
        fc.addWidget(self.file_label)
        change = button(tr("Changer"), "link")
        change.clicked.connect(self.choose_file)
        fc.addWidget(change)
        top.addWidget(self.file_chip, 0, Qt.AlignVCenter)
        self.lay.addLayout(top)

        # Bandeau « nouvelle version »
        self.update_banner = Card(margins=(16, 10, 12, 10))
        ub = QHBoxLayout()
        self.update_label = label("", wrap=True)
        ub.addWidget(self.update_label, 1)
        self.update_dl = button(tr("Télécharger"), "primary", "download")
        self.update_dl.clicked.connect(self._download_update)
        ub.addWidget(self.update_dl)
        self.update_notes_btn = button(tr("Nouveautés…"))
        self.update_notes_btn.clicked.connect(self.show_update_notes)
        ub.addWidget(self.update_notes_btn)
        later = button(tr("Plus tard"))
        later.clicked.connect(lambda: self.update_banner.hide())
        ub.addWidget(later)
        skip = button(tr("Ignorer cette version"), "link")
        skip.clicked.connect(self._skip_update)
        ub.addWidget(skip)
        self.update_banner.lay.addLayout(ub)
        self.update_banner.hide()
        self.lay.addWidget(self.update_banner)

        # Contenu (reconstruit à chaque rafraîchissement)
        self.content = QVBoxLayout()
        self.content.setSpacing(18)
        self.lay.addLayout(self.content)
        self.lay.addStretch(1)

        # Boutons gardés d'une reconstruction à l'autre (raccourcis, tests)
        self.create_btn = button("", "primary", "arrow-right")
        self.create_btn.setMinimumHeight(44)
        self.create_btn.clicked.connect(self._create)
        self.planning_btn = button(tr("Planning en cours"), None, "calendar")
        self.planning_btn.setMinimumHeight(44)
        self.planning_btn.clicked.connect(self.show_planning.emit)
        self.other_week_btn = button(tr("Autre semaine…"), "link")
        self.other_week_btn.clicked.connect(self._pick_week)

    def on_enter(self) -> None:
        self.refresh()

    # ------------------------------------------------------------------ données
    def refresh(self) -> None:
        cfg = self.state.config
        name = cfg.display_name()
        self.hello.setText(tr("Bonjour {name}", name=name) if name else tr("Bonjour"))
        self._fill_pills()
        wb = self.state.workbook
        t = tokens()
        sheets = []
        if wb and wb.exists():
            self.file_icon.setPixmap(self._pix("check", t.ok))
            fm = self.file_label.fontMetrics()
            self.file_label.setText(fm.elidedText(wb.name, Qt.ElideMiddle, 250))
            self.file_label.setToolTip(str(wb))
            try:
                sheets = reader.week_sheets(reader.load_cached(wb))
            except Exception as e:  # noqa: BLE001
                show_error(self, e)
        else:
            self.file_icon.setPixmap(self._pix("alert", t.warn))
            self.file_label.setText(tr("Aucun classeur"))
        self._existing = {s for s, _ in sheets}
        self._sheets = sheets
        if self._target is None or self._target in self._existing and self._target != self._next(sheets):
            self._target = self._next(sheets)
        today = date.today()
        self.subtitle.setText(tr("{today} · la semaine du {d} est à préparer", today=short_day(today),
                                 d=short_day(self._target)) if wb and wb.exists() else short_day(today))
        self._build(sheets)

    def _next(self, sheets) -> date:
        return next_week(sheets, self.state.region.week_start_day)

    def _pix(self, name: str, color: str):
        from . import icons

        return icons.pixmap(name, color, 16, 2.4)

    def _fill_pills(self) -> None:
        for b in self.pill_group.buttons():
            self.pill_group.removeButton(b)
        clear(self.pills)
        for r in self.state.config.regions:
            b = QPushButton(r.name)
            b.setProperty("kind", "pill")
            b.setCheckable(True)
            b.setChecked(r is self.state.region)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _c=False, n=r.name: self._region_changed(n))
            self.pill_group.addButton(b)
            self.pills.addWidget(b)
        manage = button("", "link", "settings")
        manage.setToolTip(tr("Gérer les régions…"))
        manage.clicked.connect(self.manage_regions.emit)
        self.pill_group.addButton(manage)
        self.pills.addWidget(manage)

    def _region_changed(self, name: str) -> None:
        if name != self.state.config.current_region:
            self.state.config.current_region = name
            self.state.config.save()
            self._target = None
            self.refresh()

    # ---------------------------------------------------------------- construction
    def _build(self, sheets) -> None:
        clear(self.content)
        wb = self.state.workbook
        if not wb or not wb.exists():
            choose = button(tr("Choisir le classeur Excel…"), "primary", "file")
            choose.clicked.connect(self.choose_file)
            self.create_btn.setEnabled(False)
            self.planning_btn.setEnabled(False)
            card = Card(margins=(24, 34, 24, 34))
            card.lay.addWidget(EmptyState(
                "file", tr("Commencez par choisir le classeur de la région"),
                tr("L'application y reprend les cinémas, leur site, le début de semaine et les vidéos déjà "
                   "utilisées. Rien n'est modifié tant que vous n'enregistrez pas une semaine."), choose))
            self.content.addWidget(card)
            self.content.addWidget(self._readiness())
            return
        # Côte à côte sur un grand écran, l'une sous l'autre sinon (rien n'est coupé).
        self._layout_key = self._layout_for()
        wide = self._layout_key[0]
        row = QHBoxLayout() if wide else QVBoxLayout()
        row.setSpacing(18)
        row.addWidget(self._hero(sheets), 3)
        row.addWidget(self._readiness(), 2)
        self.content.addLayout(row)
        if sheets:
            self.content.addWidget(self._history(sheets))

    def _hero(self, sheets) -> Card:
        t = tokens()
        reg = self.state.region
        card = Card()
        target = self._target
        title = label(tr("Semaine {label}", label=week_label(target)), "h2", wrap=True)
        card.lay.addWidget(title)
        exists = target in self._existing
        walls = [c for c in reg.cinemas if c.has_wall]
        autos = [c for c in walls if c.is_auto]
        line = QHBoxLayout()
        line.addWidget(badge(tr("● Existe : à mettre à jour") if exists else tr("● À préparer"),
                             "warn" if exists else "todo"))
        found = reg.countries()
        info = tr("{n} cinémas · {w} avec mur d'images · {a} calculés automatiquement",
                  n=len(reg.cinemas), w=len(walls), a=len(autos))
        if len(found) > 1:
            info += " · " + tr("{n} pays", n=len(found))
        info_label = label(info, "muted")
        info_label.setToolTip(countries.names(found, 20))
        line.addWidget(info_label)
        line.addStretch(1)
        card.lay.addLayout(line)

        # Affiches : films de la dernière semaine (ceux qui ont le plus de chances de continuer)
        last = recent_weeks(sheets, 1, self.state.config.contents)[0] if sheets else None
        if last and last.films:
            card.lay.addWidget(label(tr("À l'affiche la semaine dernière"), "faint"))
            prow = QHBoxLayout()
            prow.setSpacing(12)
            self._posters = []
            urls, entries = [], []
            library = self.state.config.contents
            missing_fiche = []
            for film in last.films[:self._layout_for()[1]]:
                entry = self.state.catalog.entry_for_title(film)
                if entry is None:
                    missing_fiche.append(film)
                content = (entry.content if entry else None) or self._content_of(film)
                url = posters.best_url(entry) if entry else None
                tile = PosterTile(film, content_color(content, library), posters.cached(url))
                self._posters.append((tile, url))
                if url and not posters.cached(url):
                    urls.append(url)
                    if entry:
                        entries.append(entry)
                prow.addWidget(tile)
            prow.addStretch(1)
            card.lay.addLayout(prow)
            if urls:
                run_task(posters.fetch_many, urls, alternates=posters.alternates_of(entries),
                         on_done=self._posters_ready, on_error=lambda _e: None)
            # Films saisis à la main : fiche retrouvée d'après le titre (une seule fois).
            look_up_films(self.state, missing_fiche, on_done=lambda n: self._rebuild() if n else None)

        stats = QHBoxLayout()
        stats.setSpacing(12)
        if last:
            stats.addWidget(StatTile(f"{last.programmed} / {last.walls}",
                                     tr("cinémas programmés la semaine dernière")))
        est = estimate_requests(len(autos), self.state.client_pro if hasattr(self.state, "client_pro") else True)
        stats.addWidget(StatTile(f"≈ {est}", tr("requêtes pour préparer la semaine")))
        manual = len(walls) - len(autos)
        stats.addWidget(StatTile(str(manual), tr("cinémas à compléter à la main ensuite"), warn=manual > 0))
        card.lay.addLayout(stats)

        actions = QHBoxLayout()
        actions.setSpacing(12)
        d = target
        short = f"{d.day:02d}/{d.month:02d}"
        self.create_btn.setText(tr("Mettre à jour la semaine du {d}", d=short) if exists
                                else tr("Préparer la semaine du {d}", d=short))
        self.create_btn.setEnabled(True)
        self.planning_btn.setEnabled(bool(sheets))
        actions.addWidget(self.create_btn)
        actions.addWidget(self.planning_btn)
        actions.addWidget(self.other_week_btn)
        actions.addStretch(1)
        actions.addWidget(label("Ctrl + N", "faint"))
        card.lay.addLayout(actions)
        _ = t
        return card

    def _content_of(self, film: str) -> str | None:
        k = title_key(film)
        return next((v for t_, v in self.state.catalog.history.items() if t_ == k), None)

    def _posters_ready(self, data: dict) -> None:
        for tile, url in getattr(self, "_posters", []):
            if url and url in data:
                try:
                    tile.set_poster(data[url])
                except RuntimeError:  # écran reconstruit entre-temps
                    pass

    def _readiness(self) -> Card:
        """« Tout est prêt ? » : chaque problème avec son bouton pour le corriger."""
        cfg = self.state.config
        reg = self.state.region
        items: list[tuple[str, str, str, str | None, object]] = []  # (niveau, titre, détail, action, cb)
        wb = self.state.workbook
        if wb and wb.exists():
            items.append(("ok", tr("Classeur trouvé"), wb.name, None, None))
        else:
            items.append(("crit", tr("Aucun classeur choisi"), tr("à faire en premier"), tr("Choisir"),
                          self.choose_file))
        if get_api_key():
            if self.state.api_ok is False and not self.state.network_problem:
                items.append(("crit", tr("Clé d'API refusée"), tr("vérifiez-la dans les Paramètres"),
                              tr("Paramètres"), self.open_settings.emit))
            else:
                q = self.state.quota
                detail = (tr("{n} requêtes restantes cette semaine", n=q.remaining)
                          if q.remaining is not None else tr("enregistrée"))
                low = q.remaining is not None and q.remaining < 50
                items.append(("warn" if low else "ok", tr("Clé d'API"), detail, None, None))
        else:
            items.append(("crit", tr("Clé d'API manquante"), tr("indispensable pour récupérer les séances"),
                          tr("Ajouter"), self.open_settings.emit))
        walls = [c for c in reg.cinemas if c.has_wall]
        unlinked = [c for c in walls if c.mode == "auto" and not c.api_id
                    and countries.is_covered(reg.country_of(c))]
        autos = [c for c in walls if c.is_auto]
        if walls:
            if unlinked:
                items.append(("warn", tr("{n} cinéma(s) à relier au service", n=len(unlinked)),
                              ", ".join(c.name for c in unlinked[:3]) + ("…" if len(unlinked) > 3 else ""),
                              tr("Relier"), self.go_cinemas.emit))
            else:
                items.append(("ok", tr("{n} cinémas reliés au service", n=len(autos)),
                              tr("{m} en saisie manuelle", m=len(walls) - len(autos)), None, None))
        linkable = [c for c in walls if not c.api_id and c.mode != "auto"
                    and countries.is_covered(reg.country_of(c))]
        if linkable:
            items.append(("warn", tr("{n} cinéma(s) en saisie manuelle pourraient être calculés automatiquement",
                                     n=len(linkable)),
                          tr("pays couvert par le service : {v}", v=countries.names(
                              sorted({reg.country_of(c) for c in linkable})))
                          , tr("Voir"), self.go_cinemas.emit))
        ambiguous = [c for c in autos if c.room_warning]
        for c in ambiguous[:2]:
            items.append(("warn", tr("{name} : salle Dolby à préciser", name=c.name),
                          tr("plusieurs salles annoncent du Dolby"), tr("Choisir"), self.go_cinemas.emit))
        if self.state.network_problem:
            items.append(("crit", tr("Réseau : accès au service bloqué"), self.state.network_problem[:90] + "…",
                          tr("Que faire ?"), self._network_help))

        problems = [i for i in items if i[0] != "ok"]
        first_run = not cfg.first_run_done
        card = Card()
        done = len(items) - len(problems)
        if first_run:
            card.lay.addWidget(label(tr("Mise en route ({done}/{total})", done=done, total=len(items)), "h3"))
        else:
            card.lay.addWidget(label(tr("Tout est prêt ?"), "h3"))
        if not problems:
            row = QHBoxLayout()
            row.addWidget(StatusDot("ok"))
            row.addWidget(label(tr("Tout est prêt : clé, cinémas et classeur sont en ordre."), wrap=True), 1)
            card.lay.addLayout(row)
            card.lay.addStretch(1)
            return card
        for level, title, detail, action, cb in items:
            row = QHBoxLayout()
            row.setSpacing(10)
            row.addWidget(StatusDot(level), 0, Qt.AlignTop)
            text = QVBoxLayout()
            text.setSpacing(0)
            text.addWidget(label(title, wrap=True))
            if detail:
                text.addWidget(label(detail, "muted", wrap=True))
            row.addLayout(text, 1)
            if action:
                b = button(action, "link")
                b.clicked.connect(cb)
                row.addWidget(b, 0, Qt.AlignTop)
            card.lay.addLayout(row)
        card.lay.addStretch(1)
        return card

    def _history(self, sheets) -> Card:
        card = Card()
        card.lay.addWidget(label(tr("Semaines précédentes"), "h3"))
        grid = QGridLayout()
        grid.setSpacing(12)
        library = self.state.config.contents
        cols = self._layout_for()[2]
        for i, w in enumerate(recent_weeks(sheets, cols, library)):
            c = ClickCard(margins=(14, 12, 14, 12))
            c.setToolTip(tr("Ouvrir le planning de cette semaine"))
            c.lay.setSpacing(4)
            c.lay.addWidget(label(w.title.replace("-", " – ").replace("  ", " "), "h3"))
            c.lay.addWidget(label(tr("{f} films · {p}/{n} cinémas programmés", f=len(w.films),
                                     p=w.programmed, n=w.walls), "muted", wrap=True))
            if w.complete:
                c.lay.addWidget(badge(tr("✓ Complète"), "ok"))
            else:
                c.lay.addWidget(badge(tr("● {n} cinéma(s) à compléter", n=w.to_complete), "warn"))
            strip = QHBoxLayout()
            strip.setSpacing(3)
            for content in (w.contents or [""])[:6]:
                bar = QFrame()
                bar.setFixedHeight(6)
                bar.setStyleSheet(f"background:{content_color(content or None, library).name()}; border-radius:3px;")
                strip.addWidget(bar)
            c.lay.addLayout(strip)
            c.clicked.connect(lambda s=w.start: self.open_week.emit(s))
            grid.addWidget(c, 0, i)
        card.lay.addLayout(grid)
        return card

    def _layout_for(self) -> tuple[bool, int, int]:
        """(accueil sur deux colonnes, nombre d'affiches, colonnes de l'historique) selon la largeur."""
        width = self.width()
        wide = width >= 1100
        hero = (width - 56) * (3 / 5 if wide else 1) - 60
        return wide, max(3, min(6, int(hero // 108))), max(2, min(4, (width - 100) // 250))

    def _rebuild(self) -> None:
        if getattr(self, "_sheets", None) is not None:
            self._build(self._sheets)

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        if getattr(self, "_sheets", None) and getattr(self, "_layout_key", None) != self._layout_for():
            self._build(self._sheets)

    # ------------------------------------------------------------------ actions
    def selected_week(self) -> date:
        return self._target or self._next(getattr(self, "_sheets", []))

    def _set_week(self, d: date) -> None:
        self._target = week_start_for(d, self.state.region.week_start_day)
        self._build(getattr(self, "_sheets", []))

    def _pick_week(self) -> None:
        dlg = WeekPicker(self, self.selected_week())
        if dlg.exec():
            self._set_week(dlg.value())

    def _network_help(self) -> None:
        QMessageBox.information(self, tr("Accès au service bloqué"), self.state.network_problem or "")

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
        self._target = None
        self.refresh()

    def _create(self) -> None:
        wk = self.selected_week()
        if wk in self._existing:
            if QMessageBox.question(
                self, tr("Mettre à jour la semaine"),
                tr("Cette semaine existe déjà dans le classeur.\n\nSeuls les cinémas calculés automatiquement "
                   "seront mis à jour. Ce que l'équipe a saisi pour les cinémas en saisie manuelle est conservé "
                   "tel quel.\n\nContinuer ?"),
            ) != QMessageBox.Yes:
                return
        elif not any(c.is_auto for c in self.state.region.cinemas):
            if QMessageBox.question(
                self, tr("Aucun cinéma automatique"),
                tr("Aucun cinéma de cette région n'est relié au service des séances : la feuille sera préparée "
                   "pour une saisie à la main (films et vidéos de la semaine précédente, sans horaires).\n\n"
                   "Continuer ?"),
            ) != QMessageBox.Yes:
                return
        self.start_week.emit(wk)

    # -- mise à jour de l'application --
    def show_update(self, info) -> None:
        if info is None or info.version == self.state.config.skipped_version:
            return
        self._update = info
        self.update_label.setText(tr(
            "<b>Une nouvelle version d'AVP Schedule est disponible : {version}</b> (vous avez la {__version__}). "
            "Téléchargez-la, fermez l'application, puis remplacez l'ancienne par la nouvelle : vos réglages sont "
            "conservés.", version=info.version, __version__=__version__))
        self.update_notes_btn.setVisible(bool(info.notes.strip()))
        self.update_banner.show()
        # Les nouveautés s'ouvrent d'elles-mêmes une fois par version, puis par « Nouveautés… ».
        cfg = self.state.config
        if info.notes.strip() and cfg.announced_version != info.version:
            cfg.announced_version = info.version
            cfg.save()
            self.show_update_notes()

    def show_update_notes(self) -> None:
        if not self._update:
            return
        dlg = UpdateDialog(self, self._update)
        choice = dlg.exec()
        if choice == UpdateDialog.DOWNLOAD:
            self._download_update()
        elif choice == UpdateDialog.SKIP:
            self._skip_update()

    def _download_update(self) -> None:
        if self._update:
            QDesktopServices.openUrl(QUrl(self._update.download_url))
            if self._update.page_url != self._update.download_url:
                QDesktopServices.openUrl(QUrl(self._update.page_url))

    def _skip_update(self) -> None:
        if self._update:
            self.state.config.skipped_version = self._update.version
            self.state.config.save()
        self.update_banner.hide()


class UpdateDialog(QDialog):
    """Nouvelle version : le descriptif de la release, et les mêmes choix que le bandeau."""

    LATER, DOWNLOAD, SKIP = 0, 1, 2

    def __init__(self, parent, info):
        super().__init__(parent)
        self.setWindowTitle(tr("Nouvelle version {version}", version=info.version))
        self.resize(640, 560)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 18, 22, 18)
        lay.setSpacing(10)
        lay.addWidget(label(tr("AVP Schedule {version} est disponible", version=info.version), "h2"))
        lay.addWidget(label(tr("Vous avez la version {current}. Voici ce qui change :", current=__version__),
                            "muted", wrap=True))
        self.notes = QTextBrowser()
        self.notes.setOpenExternalLinks(True)
        self.notes.setMarkdown(_release_markdown(info))
        lay.addWidget(self.notes, 1)
        lay.addWidget(label(tr("Téléchargez-la, fermez l'application, puis remplacez l'ancienne par la nouvelle : "
                               "vos réglages, votre clé d'API et vos films sont conservés."), "faint", wrap=True))
        row = QHBoxLayout()
        skip = button(tr("Ignorer cette version"), "link")
        skip.clicked.connect(lambda: self.done(self.SKIP))
        row.addWidget(skip)
        row.addStretch(1)
        later = button(tr("Plus tard"))
        later.clicked.connect(lambda: self.done(self.LATER))
        row.addWidget(later)
        dl = button(tr("Télécharger"), "primary", "download")
        dl.setDefault(True)
        dl.clicked.connect(lambda: self.done(self.DOWNLOAD))
        row.addWidget(dl)
        lay.addLayout(row)


def _release_markdown(info) -> str:
    """Descriptif de la release ; les liens relatifs (GUIDE.md) pointent vers GitHub."""
    import re

    base = info.page_url.split("/releases/")[0] if "/releases/" in info.page_url else ""
    text = info.notes.replace("\r\n", "\n")
    if base:
        text = re.sub(r"\]\((?!https?:|#|mailto:)([^)]+)\)", lambda m: f"]({base}/blob/main/{m.group(1)})", text)
    return text


__all__ = ["HomePage", "UpdateDialog"]
_ = timedelta

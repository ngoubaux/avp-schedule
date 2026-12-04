"""Écran 4 : aperçu de la feuille, modifiable avant l'enregistrement."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import time

from PySide6.QtCore import Qt, QUrl, Signal
from .links import edit_cinema_link
from PySide6.QtGui import QBrush, QDesktopServices, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .. import service
from ..domain.models import (
    ALL_DAY, EOD, NO_AVP, NO_SHOWS, TO_CHECK, WEEKDAY_NAMES_EN, Segment,
)
from ..domain.week import sheet_name, week_days
from ..excel.writer import WorkbookChangedError
from .common import DAY_HEADER, GREEN, NO_WALL, TO_CHECK as TO_CHECK_COLOR, Page, primary_button, run_task, show_error
from .planning import TimelineWidget
from .state import AppState
from .widgets import button, flow_row
from ..i18n import tr

NCOLS = 17  # A..Q


@dataclass
class RowRef:
    kind: str  # header | cinema | film | special
    cinema: int = -1
    row: int = -1


_TIME = re.compile(r"^\s*(\d{1,2})\s*[:hH.]\s*(\d{2})\s*([AaPp][Mm])?\s*$")


def parse_time_text(text: str) -> time | str | None:
    """« 13:45 », « 13h45 », « 1:45 PM », « eod », vide → valeur ; sinon ValueError."""
    t = text.strip()
    if not t:
        return None
    if t.lower() == EOD:
        return EOD
    m = _TIME.match(t)
    if not m:
        raise ValueError(t)
    h, mi, ap = int(m.group(1)), int(m.group(2)), (m.group(3) or "").lower()
    if ap == "pm" and h < 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0
    if not (0 <= h < 24 and 0 <= mi < 60):
        raise ValueError(t)
    return time(h, mi)


def fmt_time(t: time | None) -> str:
    return "" if t is None else f"{t.hour:d}:{t.minute:02d}"


class PreviewPage(Page):
    back = Signal()
    saved = Signal(str, str)  # nom de feuille, résumé
    restart = Signal()  # le classeur a changé : refaire la préparation
    show_planning = Signal()

    def __init__(self, state: AppState):
        super().__init__(
            tr("Aperçu de la feuille"),
            tr("Voici la semaine telle qu'elle sera écrite dans le classeur. La frise montre ce que le mur diffusera ; pour corriger un titre, une vidéo ou un horaire (ex. 13:45 ou eod), passez au « Tableau détaillé » et double-cliquez dessus. Les cases orange sont à vérifier."),
            step=2,
        )
        self.state = state
        self.refs: list[RowRef] = []
        self._filling = False

        top_box, top = flow_row(spacing=8)
        top.addWidget(QLabel(tr("Avance d'affichage avant chaque séance :")))
        self.lead = QSpinBox()
        self.lead.setRange(0, 120)
        self.lead.setSuffix(" min")
        self.lead.setToolTip(tr("Le mur affiche le film X minutes avant la séance"))
        self.lead.valueChanged.connect(self._lead_changed)
        top.addWidget(self.lead)
        self.lead_note = QLabel()
        self.lead_note.setStyleSheet("color:gray")
        self.lead_note.setWordWrap(True)
        # Deux façons de voir la même semaine : la frise (par défaut) ou le tableau à corriger.
        self.view_group = QButtonGroup(self)
        self.timeline_btn = QPushButton(tr("Frise"))
        self.table_btn = QPushButton(tr("Tableau détaillé"))
        for i, b in enumerate((self.timeline_btn, self.table_btn)):
            b.setCheckable(True)
            b.setProperty("kind", "pill")
            self.view_group.addButton(b, i)
            top.addWidget(b)
        self.timeline_btn.setChecked(True)
        self.view_group.idClicked.connect(self._show_view)
        self.layout_.addWidget(top_box)
        self.layout_.addWidget(self.lead_note)

        split = QSplitter(Qt.Horizontal)
        self.views = QStackedWidget()
        self.timeline = TimelineWidget()
        self.timeline.mode = "week"
        self.timeline.edit_link.connect(self._edit_link_by_name)
        tl_scroll = QScrollArea()
        tl_scroll.setWidgetResizable(True)
        tl_scroll.setWidget(self.timeline)
        self.views.addWidget(tl_scroll)
        self.table = QTableWidget(0, NCOLS)
        self.table.horizontalHeader().setVisible(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.itemChanged.connect(self._edited)
        self.table.itemDoubleClicked.connect(self._open_site)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._context_menu)
        self.table.setHorizontalHeaderLabels([chr(ord("A") + i) for i in range(NCOLS)])
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.Interactive)
        self.table.setColumnWidth(0, 260)
        self.table.setColumnWidth(1, 140)
        for c in range(2, NCOLS):
            self.table.setColumnWidth(c, 72)
        self.views.addWidget(self.table)
        split.addWidget(self.views)

        side = QWidget()
        sl = QVBoxLayout(side)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.addWidget(QLabel(tr("<b>Points à vérifier</b>")))
        self.warnings = QListWidget()
        self.warnings.setWordWrap(True)
        self.warnings.itemClicked.connect(self._goto)
        self.warnings.itemDoubleClicked.connect(self._open_warning_site)
        sl.addWidget(self.warnings)
        split.addWidget(side)
        split.setStretchFactor(0, 4)
        split.setStretchFactor(1, 1)
        self.layout_.addWidget(split, 1)

        row = QHBoxLayout()
        b = QPushButton(tr("Retour aux films"))
        b.clicked.connect(self.back.emit)
        row.addWidget(b)
        vis = button(tr("Planning en grand"), None, "calendar")
        vis.setToolTip(tr("Le même planning en plein écran, jour par jour, avec les affiches"))
        vis.clicked.connect(self.show_planning.emit)
        row.addWidget(vis)
        row.addStretch(1)
        self.save_btn = primary_button(tr("Enregistrer dans le classeur"))
        self.save_btn.clicked.connect(self._save)
        row.addWidget(self.save_btn)
        self.layout_.addLayout(row)

    # -- affichage --
    def on_enter(self) -> None:
        self.lead.blockSignals(True)
        self.lead.setValue(self.state.plan.lead_minutes)
        self.lead.blockSignals(False)
        self.lead_note.setText("")
        self.fill()

    def fill(self) -> None:
        plan = self.state.plan
        self._filling = True
        t = self.table
        t.clearSpans()
        t.setRowCount(0)
        self.refs = []
        bold = QFont()
        bold.setBold(True)

        def add(ref: RowRef, values: dict[int, str], bg=None, editable=()) -> int:
            r = t.rowCount()
            t.insertRow(r)
            for c in range(NCOLS):
                it = QTableWidgetItem(values.get(c, ""))
                if c not in editable:
                    it.setFlags(it.flags() & ~Qt.ItemIsEditable)
                if bg is not None and (c == 0 or ref.kind == "header"):
                    it.setBackground(QBrush(bg))
                t.setItem(r, c, it)
            self.refs.append(ref)
            return r

        days = week_days(plan.week_start)
        r = add(RowRef("header"), {2 + 2 * i: WEEKDAY_NAMES_EN[d.weekday()] for i, d in enumerate(days)}
                | {16: tr("Complete")})
        for c in range(2, 16):
            t.item(r, c).setBackground(QBrush(DAY_HEADER))
            t.item(r, c).setFont(bold)
        for i in range(7):
            t.setSpan(r, 2 + 2 * i, 1, 2)
            t.item(r, 2 + 2 * i).setTextAlignment(Qt.AlignCenter)
        r = add(RowRef("header"), {2 + 2 * i: f"{d:%d/%m}" for i, d in enumerate(days)})
        for i in range(7):
            t.setSpan(r, 2 + 2 * i, 1, 2)
            t.item(r, 2 + 2 * i).setTextAlignment(Qt.AlignCenter)
        r = add(RowRef("header"), {0: plan.region, 1: tr("Content")})
        t.item(r, 0).setFont(bold)
        t.item(r, 1).setFont(bold)

        index = {id(c): i for i, c in enumerate(plan.cinemas)}
        for si, (section, cinemas) in enumerate(plan.by_section()):
            if si > 0:
                rr = add(RowRef("header"), {0: section})
                t.item(rr, 0).setFont(bold)
            walls = [(index[id(c)], c) for c in cinemas if c.has_wall]
            others = [(index[id(c)], c) for c in cinemas if not c.has_wall]
            self._fill_section(t, add, walls, others, plan)
        self._filling = False
        self._fill_warnings()
        self._refresh_timeline()

    def _fill_section(self, t, add, walls, others, plan) -> None:
        for ci, c in walls:
            rr = add(RowRef("cinema", ci), {0: c.name + ("   🔗" if c.url else "")}, GREEN)
            if c.url:
                t.item(rr, 0).setToolTip(tr("Double-cliquez pour ouvrir le site : {url}", url=c.url))
            if c.manual:
                if not c.manual_rows:
                    rr = add(RowRef("special", ci), {2: tr("Saisie manuelle : à compléter dans Excel")})
                    t.setSpan(rr, 2, 1, 14)
                for mr in c.manual_rows:
                    vals = {0: mr.title, 1: mr.content or ""}
                    for d, (s_, e_) in mr.times.items():
                        vals[2 + 2 * d] = fmt_time(s_) if isinstance(s_, time) else (s_ or "")
                        vals[3 + 2 * d] = fmt_time(e_) if isinstance(e_, time) else (e_ or "")
                    rr = add(RowRef("special", ci), vals)
                    for col in range(NCOLS):
                        t.item(rr, col).setForeground(QBrush(Qt.darkGray))
                        t.item(rr, col).setToolTip(tr("Saisie manuelle : ligne reprise telle quelle, horaires à compléter dans Excel"))
                continue
            if c.error:
                rr = add(RowRef("special", ci), {0: TO_CHECK, 1: TO_CHECK})
                for col in range(0, 16):
                    t.item(rr, col).setBackground(QBrush(TO_CHECK_COLOR))
                t.item(rr, 0).setToolTip(c.error)
                continue
            if not c.rows:
                rr = add(RowRef("special", ci), {2: NO_SHOWS})
                t.setSpan(rr, 2, 1, 14)
                t.item(rr, 2).setTextAlignment(Qt.AlignCenter)
                continue
            for ri, row in enumerate(c.rows):
                film = plan.films.get(row.film_key)
                vals = {0: film.sheet_title if film else row.film_key,
                        1: (film.content if film and film.content else TO_CHECK)}
                for d, seg in row.slots.items():
                    if seg.all_day:
                        vals[2 + 2 * d] = ALL_DAY
                    else:
                        vals[2 + 2 * d] = fmt_time(seg.start)
                        vals[3 + 2 * d] = EOD if seg.end is None else fmt_time(seg.end)
                editable = set(range(0, 16))
                rr = add(RowRef("film", ci, ri), vals, editable=editable)
                if not (film and film.content):
                    t.item(rr, 1).setBackground(QBrush(TO_CHECK_COLOR))
                for d, seg in row.slots.items():
                    if seg.all_day:
                        t.setSpan(rr, 2 + 2 * d, 1, 2)
        for ci, c in others:
            rr = add(RowRef("cinema", ci), {0: c.name, 1: NO_AVP}, GREEN)
            for col in range(1, 16):
                t.item(rr, col).setBackground(QBrush(NO_WALL))

    def _fill_warnings(self) -> None:
        plan = self.state.plan
        self.warnings.clear()
        if plan.update_existing:
            it = QListWidgetItem(tr("Mise à jour d'une semaine existante : seuls les cinémas automatiques sont recalculés, les saisies de l'équipe sont gardées."))
            it.setForeground(QBrush(Qt.darkBlue))
            self.warnings.addItem(it)
        for ci, c in enumerate(plan.cinemas):
            msgs = list(c.warnings)
            if c.error:
                msgs.insert(0, tr("à compléter à la main : {error}", error=c.error))
            if c.manual and not plan.update_existing and not c.warnings:
                msgs.append(tr("saisie manuelle : horaires à compléter")
                            + (tr(" (double-clic : ouvrir le site)") if c.url else ""))
            for m in msgs:
                it = QListWidgetItem(f"{c.name} — {m}")
                it.setData(Qt.UserRole, ci)
                self.warnings.addItem(it)
        for f in plan.films_missing_content():
            self.warnings.addItem(QListWidgetItem(tr("{title} — choisir une vidéo", title=f.title)))
        if not self.warnings.count():
            self.warnings.addItem(tr("Aucun point à vérifier."))

    def _open_site(self, item: QTableWidgetItem) -> None:
        ref = self.refs[item.row()]
        if ref.kind == "cinema" and item.column() == 0:
            url = self.state.plan.cinemas[ref.cinema].url
            if url:
                QDesktopServices.openUrl(QUrl(url))

    def _context_menu(self, pos) -> None:
        item = self.table.itemAt(pos)
        if item is None or self.refs[item.row()].kind != "cinema":
            return
        cp = self.state.plan.cinemas[self.refs[item.row()].cinema]
        menu = QMenu(self)
        open_act = menu.addAction(tr("Ouvrir le site"))
        open_act.setEnabled(bool(cp.url))
        edit_act = menu.addAction(tr("Modifier le lien…") if cp.url else tr("Ajouter le lien du site…"))
        chosen = menu.exec(self.table.viewport().mapToGlobal(pos))
        if chosen is open_act and cp.url:
            QDesktopServices.openUrl(QUrl(cp.url))
        elif chosen is edit_act:
            cfg = self.state.config
            cc = cfg.find_cinema(cp.name, self.state.region.name)
            if cc is not None and edit_cinema_link(self, cfg, cc):
                cfg.save()
                for other in self.state.plan.cinemas:  # le réseau a pu changer aussi
                    c2 = cfg.find_cinema(other.name, self.state.region.name)
                    if c2 is not None:
                        other.url = c2.url
                self.fill()

    def _open_warning_site(self, item: QListWidgetItem) -> None:
        ci = item.data(Qt.UserRole)
        if ci is not None and self.state.plan.cinemas[ci].url:
            QDesktopServices.openUrl(QUrl(self.state.plan.cinemas[ci].url))

    def _show_view(self, i: int) -> None:
        self.views.setCurrentIndex(i)
        (self.timeline_btn, self.table_btn)[i].setChecked(True)

    def _refresh_timeline(self) -> None:
        from ..domain.planning_view import from_plan

        if self.state.plan is not None:
            self.timeline.set_view(from_plan(self.state.plan), self.state.config.contents)

    def _edit_link_by_name(self, name: str) -> None:
        cfg = self.state.config
        cc = cfg.find_cinema(name, self.state.region.name)
        if cc is not None and edit_cinema_link(self, cfg, cc):
            cfg.save()
            for other in self.state.plan.cinemas:
                c2 = cfg.find_cinema(other.name, self.state.region.name)
                if c2 is not None:
                    other.url = c2.url
            self.fill()

    def _goto(self, item: QListWidgetItem) -> None:
        ci = item.data(Qt.UserRole)
        if ci is None:
            return
        self._show_view(1)
        for r, ref in enumerate(self.refs):
            if ref.kind == "cinema" and ref.cinema == ci:
                self.table.selectRow(r)
                self.table.scrollToItem(self.table.item(r, 0))
                return

    # -- modifications --
    def _lead_changed(self, v: int) -> None:
        service.recompute(self.state.plan, self.state.config, self.state.region, lead_minutes=v)
        self.lead_note.setText(tr("Horaires recalculés (les corrections d'horaires faites à la main sont annulées)."))
        self.fill()

    def _edited(self, item: QTableWidgetItem) -> None:
        if self._filling:
            return
        ref = self.refs[item.row()]
        if ref.kind != "film":
            return
        plan = self.state.plan
        row = plan.cinemas[ref.cinema].rows[ref.row]
        film = plan.films.get(row.film_key)
        col = item.column()
        text = item.text().strip()
        if col == 0 and film:
            # Le titre est celui du film : il change partout dans la feuille.
            film.sheet_title = text or film.title
            self.fill()
            return
        if col == 1 and film:
            film.content = None if text in ("", TO_CHECK) else text
            self.fill()
            return
        if not 2 <= col < 16:
            return
        d, is_end = (col - 2) // 2, (col - 2) % 2 == 1
        try:
            val = parse_time_text(text)
        except ValueError:
            self._status(tr("« {text} » n'est pas un horaire. Écrivez par exemple 13:45, ou eod.", text=text))
            self.fill()
            return
        seg = row.slots.get(d)
        if val is None:
            if not is_end:
                row.slots.pop(d, None)
            elif seg:
                row.slots[d] = Segment(seg.film_key, seg.start, None)
        elif is_end:
            start = seg.start if seg else None
            row.slots[d] = Segment(row.film_key, start, None if val == EOD else val)
        else:
            if val == EOD:
                self._status(tr("« eod » se met dans la colonne de fin."))
            else:
                row.slots[d] = Segment(row.film_key, val, seg.end if seg else None)
        self.fill()

    def _status(self, msg: str) -> None:
        self.lead_note.setText(msg)

    # -- enregistrement --
    def _save(self) -> None:
        plan = self.state.plan
        missing = [r for c in plan.cinemas for r in c.rows
                   for s in r.slots.values() if not s.all_day and s.start is None]
        if missing:
            self._status(tr("Une plage n'a pas d'heure de début : complétez-la avant d'enregistrer."))
            return
        self.save_btn.setEnabled(False)
        self._status(tr("Enregistrement en cours… (quelques secondes pour un grand classeur)"))

        def job():
            bkp = service.save_week(plan, self.state.workbook, self.state.catalog)
            self.state.catalog.save()
            return bkp

        run_task(job, on_done=self._saved, on_error=self._failed)

    def _saved(self, bkp) -> None:
        self.save_btn.setEnabled(True)
        self.state.last_backup = bkp
        self.state.config.save()
        plan = self.state.plan
        self.saved.emit(sheet_name(plan.week_start, plan.sheet_separator), service.summary(plan))

    def _failed(self, err: Exception) -> None:
        self.save_btn.setEnabled(True)
        if isinstance(err, WorkbookChangedError):
            show_error(self, err, retry=self.restart.emit)
            return
        show_error(self, err, retry=self._save)

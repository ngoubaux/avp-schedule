"""Écran « Planning » : la semaine du mur d'images, lisible d'un coup d'œil.

* Vue **Journée** : une frise horaire par cinéma ; chaque bloc est un film, coloré
  selon la vidéo du mur, avec son titre.
* Vue **Semaine** : une ligne par cinéma, une mini-frise par jour.
* Survol : détails du bloc. Clic sur un cinéma : son site. Recherche d'un
  cinéma ou d'un film. Export PDF à partager.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QUrl, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QDesktopServices,
    QFont,
    QFontMetrics,
    QPageLayout,
    QPageSize,
    QPainter,
    QPainterPath,
    QPalette,
    QPdfWriter,
    QPen,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from .. import posters
from ..domain.content import title_key
from ..domain.planning_view import CinemaView, WeekView, from_sheet
from ..domain.week import english_date, english_label, week_days, week_label
from ..i18n import is_english, tr
from ..i18n_en import EN
from .films_panel import FilmStrip, paint_films_page, pick_description, short_text, summaries
from ..excel import reader
from .common import Page, look_up_films, run_task, show_error
from .links import edit_cinema_link
from . import icons
from .state import AppState
from .theme import tokens
from .widgets import button, flow_row, toast

# Palette catégorielle validée (lisibilité, daltonisme) : une couleur par vidéo,
# toujours la même, dans l'ordre de la bibliothèque par défaut.
CONTENT_COLORS = {
    "Custom": "#6a4ce2",
    "Action-Adventure": "#f47230",
    "Suspense": "#257de0",
    "Rom Com": "#ee7fac",
    "Forest": "#008a17",
    "Carbon": "#f2a600",
    "Evergreen 3 (lights)": "#00b894",
}
EXTRA_COLORS = ["#ec4647", "#8a8a8a"]
DARK_TEXT_ON = {"#f2a600"}  # texte foncé sur le jaune
WARNING = QColor("#f59e0b")
DAY_SHORT = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
DAY_SHORT_EN = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def content_color(content: str | None, library: list[str]) -> QColor:
    if not content:
        return QColor("#9e9e9e")
    if content in CONTENT_COLORS:
        return QColor(CONTENT_COLORS[content])
    extras = [c for c in library if c not in CONTENT_COLORS]
    i = extras.index(content) if content in extras else len(extras)
    return QColor(EXTRA_COLORS[min(i, len(EXTRA_COLORS) - 1)])


def text_on(fill: QColor) -> QColor:
    return QColor("#0b0b0b") if fill.name() in DARK_TEXT_ON else QColor("#ffffff")


@dataclass
class Hit:
    rect: QRectF
    tip: str
    url: str | None = None
    cinema: str | None = None  # nom du cinéma (clic droit : lien du site)


class TimelineWidget(QWidget):
    """Frise dessinée sur mesure (journée ou semaine)."""

    edit_link = Signal(str)  # clic droit → « Modifier le lien… » sur un cinéma

    NAME_W = 250
    ROW_H = 34
    SECTION_H = 30
    AXIS_H = 28

    def __init__(self):
        super().__init__()
        self.view: WeekView | None = None
        self.mode = "day"  # « day » ou « week »
        self.day = 0
        self.search = ""
        self.library: list[str] = []
        self.hits: list[Hit] = []
        self.english = False  # PDF : toujours en anglais, quelle que soit la langue de l'interface
        self.descriptions: dict[str, str] = {}  # clé de titre → court résumé (infobulles)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    # -- données --
    def set_view(self, view: WeekView | None, library: list[str]) -> None:
        self.view, self.library = view, library
        self._resize()
        self.update()

    def rows(self) -> list[tuple[str, object]]:
        """Lignes affichées : ("section", nom) ou ("cinema", CinemaView)."""
        out: list[tuple[str, object]] = []
        if not self.view:
            return out
        for section, cinemas in self.view.sections:
            shown = [c for c in cinemas if c.matches(self.search)]
            if not shown:
                continue
            if len(self.view.sections) > 1 or section != self.view.region:
                out.append(("section", section))
            out.extend(("cinema", c) for c in shown)
        return out

    def _resize(self) -> None:
        h = self.AXIS_H + 8
        for kind, _ in self.rows():
            h += self.SECTION_H if kind == "section" else self.ROW_H
        self.setMinimumHeight(max(h + 8, 120))
        self.resize(self.width(), self.minimumHeight())

    def sizeHint(self) -> QSize:
        return QSize(1000, self.minimumHeight())

    # -- dessin --
    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        self.paint(p, self.width())
        p.end()

    def paint(self, p: QPainter, width: int) -> None:
        pal = self.palette()
        bg, fg = pal.color(QPalette.Base), pal.color(QPalette.Text)
        muted = pal.color(QPalette.PlaceholderText)
        grid = QColor(fg)
        grid.setAlpha(28)
        p.fillRect(QRectF(0, 0, width, self.minimumHeight()), bg)
        self.hits = []
        if not self.view:
            p.setPen(muted)
            p.drawText(QRectF(0, 0, width, 100), Qt.AlignCenter, self.t("Aucune semaine à afficher."))
            return
        x0 = self.NAME_W
        plot_w = max(200, width - x0 - 12)
        lo, hi = self.view.hour_range()

        # Axe
        f = p.font()
        small = QFont(f)
        small.setPointSizeF(max(8.0, f.pointSizeF() * 0.85))
        p.setFont(small)
        p.setPen(muted)
        if self.mode == "day":
            span = (hi - lo) * 60
            step = 1 if plot_w / (hi - lo) > 45 else 2
            for h in range(lo, hi + 1, step):
                x = x0 + (h * 60 - lo * 60) / span * plot_w
                p.drawText(QRectF(x - 25, 4, 50, self.AXIS_H - 6), Qt.AlignCenter, f"{h % 24}h")
        else:
            col_w = plot_w / 7
            for d, day in enumerate(week_days(self.view.week_start)):
                r = QRectF(x0 + d * col_w, 2, col_w, self.AXIS_H - 4)
                p.setPen(fg if d == self.day else muted)
                p.drawText(r, Qt.AlignCenter, self.day_short(day))

        y = self.AXIS_H + 4
        bold = QFont(f)
        bold.setBold(True)
        for kind, item in self.rows():
            if kind == "section":
                band = QColor(fg)
                band.setAlpha(14)
                p.fillRect(QRectF(0, y, width, self.SECTION_H), band)
                p.setFont(bold)
                p.setPen(fg)
                p.drawText(QRectF(10, y, width, self.SECTION_H), Qt.AlignVCenter, str(item).upper())
                y += self.SECTION_H
                continue
            cv: CinemaView = item
            self._paint_name(p, cv, QRectF(0, y, x0 - 8, self.ROW_H), f, fg, muted)
            row = QRectF(x0, y + 4, plot_w, self.ROW_H - 8)
            p.setPen(QPen(grid, 1))
            p.drawLine(QPointF(0, y + self.ROW_H), QPointF(width, y + self.ROW_H))
            if self.mode == "day":
                self._grid_day(p, row, lo, hi, grid)
                self._paint_day(p, cv, cv.days.get(self.day, []), row, lo, hi, small, muted)
            else:
                col_w = plot_w / 7
                for d in range(7):
                    cell = QRectF(x0 + d * col_w + 3, y + 7, col_w - 6, self.ROW_H - 14)
                    self._paint_mini(p, cv, d, cell, lo, hi, grid, muted)
            y += self.ROW_H
        p.setFont(f)

    def _paint_name(self, p, cv: CinemaView, r: QRectF, f: QFont, fg, muted) -> None:
        p.setFont(f)
        p.setPen(fg if cv.has_wall else muted)
        name = cv.name + ("  ↗" if cv.url else "")
        text = QFontMetrics(f).elidedText(name, Qt.ElideRight, int(r.width() - 14))
        p.drawText(r.adjusted(10, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, text)
        tip = (self.t("{name}\nClic : ouvrir le site du cinéma · clic droit : modifier le lien", name=cv.name) if cv.url
               else self.t("{name}\nClic droit : ajouter le lien du site", name=cv.name))
        self.hits.append(Hit(r, tip, cv.url, cinema=cv.name))
        if cv.notes:
            dot = QRectF(r.right() - 4, r.center().y() - 4, 8, 8)
            p.setBrush(WARNING)
            p.setPen(Qt.NoPen)
            p.drawEllipse(dot)
            self.hits.append(Hit(dot.adjusted(-6, -6, 6, 6), self.t("À vérifier :\n• ") + "\n• ".join(cv.notes)))

    def _x(self, minutes: int, row: QRectF, lo: int, hi: int) -> float:
        span = (hi - lo) * 60
        return row.left() + max(0.0, min(1.0, (minutes - lo * 60) / span)) * row.width()

    def _grid_day(self, p, row: QRectF, lo: int, hi: int, grid: QColor) -> None:
        p.setPen(QPen(grid, 1))
        for h in range(lo, hi + 1):
            x = self._x(h * 60, row, lo, hi)
            p.drawLine(QPointF(x, row.top()), QPointF(x, row.bottom()))

    def _empty_bar(self, p, cv: CinemaView, row: QRectF, muted: QColor, text: str) -> None:
        hatch = QColor(muted)
        hatch.setAlpha(60)
        p.setPen(QPen(hatch, 1, Qt.DashLine))
        p.setBrush(QBrush(hatch, Qt.BDiagPattern))
        p.drawRoundedRect(row, 4, 4)
        p.setPen(muted)
        p.drawText(row.adjusted(8, 0, -8, 0), Qt.AlignVCenter | Qt.AlignLeft, text)

    def _paint_day(self, p, cv: CinemaView, blocks, row: QRectF, lo, hi, font, muted) -> None:
        p.setFont(font)
        if not cv.has_wall:
            p.setPen(muted)
            p.drawText(row.adjusted(8, 0, 0, 0), Qt.AlignVCenter, self.t("Sans mur d'images"))
            return
        if not blocks:
            if cv.manual:
                films = ", ".join(f for f, _ in cv.films[:3]) + ("…" if len(cv.films) > 3 else "")
                self._empty_bar(p, cv, row, muted, self.t("✎ Saisie manuelle — horaires à compléter dans Excel")
                                + (f"  ({films})" if films else ""))
                self.hits.append(Hit(row, self.t("{name} : saisie manuelle.\nFilms prévus : ", name=cv.name)
                                     + ("\n• " + "\n• ".join(f"{f} — {c or '?'}" for f, c in cv.films)
                                        if cv.films else "aucun")))
            else:
                p.setPen(muted)
                text = " · ".join(cv.remarks) if cv.remarks and cv.empty else self.t("Pas de séance Dolby ce jour")
                p.drawText(row.adjusted(8, 0, 0, 0), Qt.AlignVCenter, text)
            return
        dim = bool(self.search) and self.search.casefold() not in cv.name.casefold()
        for b in blocks:
            x1 = self._x(b.start, row, lo, hi) if not b.all_day else row.left()
            x2 = self._x(b.end, row, lo, hi) if not b.all_day else row.right()
            r = QRectF(x1 + 1, row.top(), max(4.0, x2 - x1 - 2), row.height())  # 2px d'espace entre blocs
            fill = content_color(b.content, self.library)
            if dim and self.search.casefold() not in b.film.casefold():
                fill.setAlpha(60)
            path = QPainterPath()
            path.addRoundedRect(r, 4, 4)
            if b.to_check:
                p.setBrush(QBrush(WARNING.lighter(170)))
                p.setPen(QPen(WARNING, 2, Qt.DashLine))
            else:
                p.setBrush(fill)
                p.setPen(Qt.NoPen)
            p.drawPath(path)
            if b.open_end:  # fondu : « jusqu'à la fin de journée »
                fade = QRectF(r.right() - 14, r.top(), 14, r.height())
                c = QColor(self.palette().color(QPalette.Base))
                c.setAlpha(120)
                p.fillRect(fade, c)
            label = (self.t("⚠ vidéo à choisir — ") if b.to_check else "") + b.film
            p.setPen(QColor("#5a3a00") if b.to_check else text_on(fill))
            text = QFontMetrics(font).elidedText(label, Qt.ElideRight, int(r.width() - 10))
            if r.width() > 28:
                p.drawText(r.adjusted(6, 0, -4, 0), Qt.AlignVCenter | Qt.AlignLeft, text)
            self.hits.append(Hit(r, self._tip(cv, b)))

    def _paint_mini(self, p, cv: CinemaView, d: int, cell: QRectF, lo, hi, grid, muted) -> None:
        p.setPen(QPen(grid, 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(cell, 3, 3)
        if not cv.has_wall:
            return
        blocks = cv.days.get(d, [])
        if not blocks:
            if cv.manual:
                hatch = QColor(muted)
                hatch.setAlpha(70)
                p.fillRect(cell.adjusted(1, 1, -1, -1), QBrush(hatch, Qt.BDiagPattern))
                self.hits.append(Hit(cell, self.t("{name} : horaires à compléter dans Excel", name=cv.name)))
            elif cv.remarks and cv.empty:
                self.hits.append(Hit(cell, f"{cv.name} : " + " · ".join(cv.remarks)))
            else:
                self.hits.append(Hit(cell, self.t("{name} : pas de séance Dolby ce jour", name=cv.name)))
            return
        for b in blocks:
            x1 = self._x(b.start, cell, lo, hi) if not b.all_day else cell.left()
            x2 = self._x(b.end, cell, lo, hi) if not b.all_day else cell.right()
            r = QRectF(x1 + 1, cell.top() + 1, max(3.0, x2 - x1 - 2), cell.height() - 2)
            if b.to_check:
                p.setBrush(QBrush(WARNING.lighter(160)))
                p.setPen(QPen(WARNING, 1.5))
            else:
                fill = content_color(b.content, self.library)
                if self.search and self.search.casefold() not in (b.film + cv.name).casefold():
                    fill.setAlpha(60)
                p.setBrush(fill)
                p.setPen(Qt.NoPen)
            p.drawRoundedRect(r, 2, 2)
            self.hits.append(Hit(r, self._tip(cv, b, d)))

    def t(self, text: str, **values) -> str:
        """Texte de la frise : anglais pour le PDF, sinon langue de l'interface."""
        if self.english:
            out = EN.get(text, text)
            return out.format(**values) if values else out
        return tr(text, **values)

    def day_short(self, d: date) -> str:
        names = DAY_SHORT_EN if (self.english or is_english()) else DAY_SHORT
        return f"{names[d.weekday()]} {d.day}"

    def _tip(self, cv: CinemaView, b, d: int | None = None) -> str:
        day = ""
        if self.view is not None:
            dd = self.view.week_start + timedelta(days=self.day if d is None else d)
            day = f"{self.day_short(dd)}/{dd.month} — "
        video = self.t("⚠ vidéo à choisir") if b.to_check else b.content
        desc = self.descriptions.get(title_key(b.film), "")
        tip = self.t("{film}\nVidéo du mur : {video}\n{day}{time}\n{cinema}", film=b.film, video=video,
                     day=day, time=b.label_time(english=self.english or is_english()), cinema=cv.name)
        return tip + (f"\n\n{desc}" if desc else "")

    # -- interactions --
    def _hit(self, pos) -> Hit | None:
        for h in reversed(self.hits):
            if h.rect.contains(QPointF(pos)):
                return h
        return None

    def mouseMoveEvent(self, e) -> None:
        h = self._hit(e.position())
        self.setCursor(Qt.PointingHandCursor if h and h.url else Qt.ArrowCursor)
        if h:
            QToolTip.showText(e.globalPosition().toPoint(), h.tip, self)
        else:
            QToolTip.hideText()

    def mousePressEvent(self, e) -> None:
        h = self._hit(e.position())
        if e.button() == Qt.LeftButton and h and h.url:
            QDesktopServices.openUrl(QUrl(h.url))

    def contextMenuEvent(self, e) -> None:
        h = next((x for x in reversed(self.hits) if x.cinema and x.rect.contains(QPointF(e.pos()))), None)
        if h is None:
            return
        menu = QMenu(self)
        open_act = menu.addAction(self.t("Ouvrir le site"))
        open_act.setEnabled(bool(h.url))
        edit_act = menu.addAction(self.t("Modifier le lien…") if h.url else self.t("Ajouter le lien du site…"))
        chosen = menu.exec(e.globalPos())
        if chosen is open_act and h.url:
            QDesktopServices.openUrl(QUrl(h.url))
        elif chosen is edit_act:
            self.edit_link.emit(h.cinema)


class Chip(QFrame):
    """Petite carte chiffre clé."""

    def __init__(self):
        super().__init__()
        self.setProperty("card", "soft")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 8, 14, 8)
        lay.setSpacing(0)
        self.value = QLabel("—")
        self.value.setProperty("role", "stat")
        self.caption = QLabel()
        self.caption.setProperty("role", "muted")
        lay.addWidget(self.value)
        lay.addWidget(self.caption)

    def set(self, value, caption: str, warn: bool = False) -> None:
        self.value.setText(str(value))
        self.caption.setText(caption)
        self.value.setProperty("role", "stat-warn" if warn else "stat")
        self.value.style().unpolish(self.value)
        self.value.style().polish(self.value)


class PlanningPage(Page):
    back = Signal()

    def __init__(self, state: AppState):
        super().__init__(
            tr("Planning de la semaine"),
            tr("Ce que le mur d'images diffuse, cinéma par cinéma. Chaque bloc est un film, coloré selon sa vidéo. Survolez un bloc pour les détails, cliquez sur un cinéma pour ouvrir son site. Les flèches changent de semaine ; « Exporter en PDF » prépare un document à partager."),
        )
        self.state = state
        self.weeks: list[tuple[date, object]] = []  # (début, feuille) du classeur
        self.index = 0
        self.draft: WeekView | None = None
        lay = self.layout_

        # Navigation de semaine
        nav = QHBoxLayout()
        self.prev_btn = QPushButton()
        icons.set_icon(self.prev_btn, "arrow-left", tokens().text2, 18)
        self.prev_btn.setToolTip(tr("Semaine précédente"))
        self.prev_btn.clicked.connect(lambda: self._go(+1))
        self.next_btn = QPushButton()
        icons.set_icon(self.next_btn, "arrow-right", tokens().text2, 18)
        self.next_btn.setToolTip(tr("Semaine suivante"))
        self.next_btn.clicked.connect(lambda: self._go(-1))
        self.week_label = QLabel()
        self.week_label.setProperty("role", "h3")
        self.week_label.setWordWrap(True)
        self.week_label.setAlignment(Qt.AlignCenter)
        nav.addWidget(self.prev_btn)
        nav.addWidget(self.week_label, 1)
        nav.addWidget(self.next_btn)
        lay.addLayout(nav)

        # Chiffres clés
        # (rangées qui passent à la ligne : la page tient dans une fenêtre étroite)
        self.chip_cinemas, self.chip_films, self.chip_manual, self.chip_check = (Chip() for _ in range(4))
        chips, _ = flow_row(self.chip_cinemas, self.chip_films, self.chip_manual, self.chip_check, spacing=10)
        lay.addWidget(chips)

        # Vue, jour, recherche
        tools_box, tools = flow_row(spacing=6)
        self.mode_group = QButtonGroup(self)
        for i, (label, mode) in enumerate(((tr("Journée"), "day"), (tr("Semaine"), "week"))):
            b = QPushButton(label)
            b.setCheckable(True)
            b.setProperty("kind", "pill")
            b.setChecked(i == 0)
            b.clicked.connect(lambda _c=False, m=mode: self._set_mode(m))
            self.mode_group.addButton(b, i)
            tools.addWidget(b)
        self.day_group = QButtonGroup(self)
        self.day_buttons: list[QPushButton] = []
        for d in range(7):
            b = QPushButton()
            b.setCheckable(True)
            b.setProperty("kind", "pill")
            b.clicked.connect(lambda _c=False, dd=d: self._set_day(dd))
            self.day_group.addButton(b, d)
            self.day_buttons.append(b)
            tools.addWidget(b)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Rechercher un cinéma ou un film…"))
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumWidth(220)
        self.search.textChanged.connect(self._search)
        tools.addWidget(self.search)
        lay.addWidget(tools_box)

        # Films de la semaine : affiches, vidéo du mur, court résumé
        self.films_strip = FilmStrip()
        self.films_strip.film_clicked.connect(self._film_clicked)
        lay.addWidget(self.films_strip)

        # Frise
        self.timeline = TimelineWidget()
        self.timeline.edit_link.connect(self._edit_link)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.timeline)
        lay.addWidget(self.scroll, 1)

        # Légende + actions
        legend_box, self.legend = flow_row(spacing=14)
        lay.addWidget(legend_box)
        bottom = QHBoxLayout()
        bottom.addStretch(1)
        back = QPushButton(tr("Retour"))
        back.clicked.connect(self.back.emit)
        bottom.addWidget(back)
        self.excel_btn = QPushButton(tr("Ouvrir dans Excel"))
        self.excel_btn.clicked.connect(self._open_excel)
        bottom.addWidget(self.excel_btn)
        pdf = button(tr("Exporter en PDF…"), "primary", "pdf")
        pdf.setToolTip("Ctrl+E")
        pdf.clicked.connect(self._export_pdf)
        bottom.addWidget(pdf)
        lay.addLayout(bottom)

    # -- chargement --
    def show_workbook(self, week: date | None = None) -> None:
        """Semaines du classeur de la région ; ``week`` : celle à afficher d'abord."""
        self.draft = None
        wb = self.state.workbook
        self.weeks = []
        if wb and wb.exists():
            try:
                self.weeks = reader.week_sheets(reader.load_cached(wb))
            except Exception as e:  # noqa: BLE001
                show_error(self, e)
        self.index = 0
        if week is not None:
            self.index = next((i for i, (s, _) in enumerate(self.weeks) if s == week), 0)
        self._render()

    def show_draft(self, view: WeekView) -> None:
        """Planning en préparation (pas encore enregistré)."""
        self.draft = view
        self.weeks = []
        self._render()

    def current_view(self) -> WeekView | None:
        if self.draft is not None:
            return self.draft
        if not self.weeks:
            return None
        start, ws = self.weeks[self.index]
        view = from_sheet(reader.parse_sheet(ws, self.state.config.contents), self.state.region.name)
        self._use_config_links(view)
        return view

    def _use_config_links(self, view: WeekView) -> None:
        """Les liens des Paramètres priment sur ceux écrits dans d'anciennes feuilles."""
        for cv in view.cinemas:
            cc = self.state.config.find_cinema(cv.name, self.state.region.name)
            if cc is not None and cc.url:
                cv.url = cc.url

    def _edit_link(self, name: str) -> None:
        cc = self.state.config.find_cinema(name, self.state.region.name)
        if cc is None:
            QMessageBox.information(self, tr("Site web"), tr("« {name} » n'est pas dans la liste des cinémas de cette région (Paramètres → Cinémas).", name=name))
            return
        if edit_cinema_link(self, self.state.config, cc):
            self.state.config.save()
            if self.draft is not None:
                self._use_config_links(self.draft)
                for cp in (self.state.plan.cinemas if self.state.plan else []):
                    c2 = self.state.config.find_cinema(cp.name, self.state.region.name)
                    if c2 is not None:
                        cp.url = c2.url
            self._render()

    def _render(self) -> None:
        view = self.current_view()
        self.prev_btn.setEnabled(self.draft is None and self.index < len(self.weeks) - 1)
        self.next_btn.setEnabled(self.draft is None and self.index > 0)
        self.excel_btn.setEnabled(self.state.workbook is not None)
        if view is None:
            self.week_label.setText(tr("Aucune semaine dans le classeur"))
            self.timeline.set_view(None, [])
            return
        prefix = tr("Aperçu — ") if view.draft else ""
        self.week_label.setText(tr("{prefix}{region} — semaine {v}", prefix=prefix, region=view.region, v=week_label(view.week_start)))
        today = date.today()
        days = week_days(view.week_start)
        for d, (b, day) in enumerate(zip(self.day_buttons, days)):
            b.setText(self.timeline.day_short(day))
        if self.timeline.view is None or self.timeline.view.week_start != view.week_start:
            self.timeline.day = days.index(today) if today in days else 0
        self.day_buttons[self.timeline.day].setChecked(True)
        st = view.stats()
        self.chip_cinemas.set(f"{st['auto']}/{st['cinemas']}", tr("cinémas programmés"))
        self.chip_films.set(st["films"], tr("film{v} à l'affiche", v='s' if st['films'] > 1 else ''))
        self.chip_manual.set(st["manual_todo"], tr("à compléter à la main"), warn=st["manual_todo"] > 0)
        self.chip_check.set(st["to_check"], tr("point(s) à vérifier"), warn=st["to_check"] > 0)
        self.timeline.set_view(view, self.state.config.contents)
        self._legend(view)
        self._films(view)

    def _films(self, view: WeekView) -> None:
        english = is_english()
        self.films = summaries(view, self.state.catalog, self.state.plan if view.draft else None)
        self.timeline.descriptions = {title_key(s.title): short_text(pick_description(s, english), 220)
                                      for s in self.films}
        texts = {"card_tip": tr("Cliquez pour ne montrer que ce film dans le planning"),
                 "no_video": tr("vidéo à choisir"),
                 "cinemas": lambda n: tr("{n} cinéma", n=n) if n == 1 else tr("{n} cinémas", n=n)}
        library = self.state.config.contents
        self.films_strip.set_films(self.films, lambda c: content_color(c, library), english, texts)
        urls = [s.poster_url for s in self.films if s.poster_url]
        ready = {u: posters.cached(u) for u in urls}
        self.films_strip.set_posters({u: d for u, d in ready.items() if d})
        missing = [u for u, d in ready.items() if not d]
        if missing:
            run_task(posters.fetch_many, missing, alternates=posters.alternates_of(self.films),
                     on_done=self.films_strip.set_posters, on_error=lambda _e: None)
        # Films saisis à la main dans le classeur : fiche retrouvée d'après le titre (une seule fois).
        look_up_films(self.state, [f.title for f in self.films if not f.poster_url],
                      on_done=lambda n: self._render() if n else None)

    def _film_clicked(self, title: str) -> None:
        self.search.setText("" if self.search.text() == title else title)

    def _legend(self, view: WeekView) -> None:
        while self.legend.count():
            item = self.legend.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for content in view.contents():
            color = content_color(content, self.state.config.contents).name()
            lbl = QLabel(f"<span style='color:{color}; font-size:16px'>■</span> {content}")
            self.legend.addWidget(lbl)

    # -- actions --
    def _go(self, delta: int) -> None:
        self.index = max(0, min(len(self.weeks) - 1, self.index + delta))
        self._render()

    def _set_mode(self, mode: str) -> None:
        self.timeline.mode = mode
        for b in self.day_buttons:
            b.setVisible(mode == "day")
        self.timeline.update()

    def _set_day(self, d: int) -> None:
        self.timeline.day = d
        self.timeline.update()

    def _search(self, text: str) -> None:
        self.timeline.search = text
        self.timeline._resize()
        self.timeline.update()

    def _open_excel(self) -> None:
        if self.state.workbook:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.state.workbook)))

    def _export_pdf(self) -> None:
        view = self.current_view()
        if view is None:
            return
        default = Path.home() / tr("Planning mur {region} {week_start:%d-%m-%Y}.pdf", region=view.region, week_start=view.week_start)
        path, _ = QFileDialog.getSaveFileName(self, tr("Exporter en PDF"), str(default), tr("PDF (*.pdf)"))
        if not path:
            return
        try:
            export_pdf(view, Path(path), self.state.config.contents,
                       summaries(view, self.state.catalog, self.state.plan if view.draft else None))
        except Exception as e:  # noqa: BLE001
            show_error(self, e)
            return
        toast(self, tr("PDF créé : {name}", name=Path(path).name))
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))


def export_pdf(view: WeekView, path: Path, library: list[str], films=None) -> int:
    """PDF A4 paysage, **en anglais** (destinataires du classeur) : films de la semaine,
    vue semaine, puis une page par jour. Renvoie le nombre de pages."""
    writer = QPdfWriter(str(path))
    writer.setPageSize(QPageSize(QPageSize.A4))
    writer.setPageOrientation(QPageLayout.Landscape)
    writer.setResolution(110)
    writer.setTitle(tr("Wall schedule — {region} — {v}", region=view.region, v=english_label(view.week_start)))
    p = QPainter(writer)
    page = writer.pageLayout().paintRectPixels(writer.resolution())
    pages = 0
    if films:
        from .. import posters as poster_cache

        images = poster_cache.fetch_many([s.poster_url for s in films if s.poster_url],
                                         alternates=poster_cache.alternates_of(films))
        per_page = 8
        for i in range(0, len(films), per_page):
            if pages:
                writer.newPage()
            paint_films_page(p, QRectF(page), films[i:i + per_page], images,
                             lambda c: content_color(c, library),
                             tr("{region} — films this week ({v})", region=view.region, v=english_label(view.week_start)))
            pages += 1
    w = TimelineWidget()
    w.english = True
    w.descriptions = {title_key(s.title): short_text(pick_description(s, True), 220) for s in (films or [])}
    light = QPalette()
    light.setColor(QPalette.Base, QColor("#ffffff"))
    light.setColor(QPalette.Text, QColor("#111111"))
    light.setColor(QPalette.PlaceholderText, QColor("#6b6b6b"))
    w.setPalette(light)  # papier : toujours clair, même si l'écran est en mode sombre
    w.resize(page.width(), 400)
    w.set_view(view, library)
    for mode, day in [("week", 0)] + [("day", d) for d in range(7)]:
        w.mode, w.day = mode, day
        w._resize()
        if pages:
            writer.newPage()
        dd = view.week_start + timedelta(days=day)
        title = (tr("{region} — week {v}", region=view.region, v=english_label(view.week_start)) if mode == "week" else
                 f"{view.region} — {english_date(dd)}")
        f = QFont()
        f.setPointSize(14)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor("#111111"))
        p.drawText(QRectF(0, 0, page.width(), 40), Qt.AlignVCenter, title)
        p.setFont(QFont())
        scale = min(1.0, (page.height() - 50) / max(1, w.minimumHeight()))
        p.save()
        p.translate(0, 46)
        p.scale(scale, scale)
        w.paint(p, int(page.width() / scale))
        p.restore()
        pages += 1
    p.end()
    return pages

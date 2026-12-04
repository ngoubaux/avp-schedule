"""Cinémas de la région en cartes : ce qui est réglé, ce qui reste à faire, et le bouton pour le faire."""

from __future__ import annotations

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..api.client import get_api_key
from ..config.settings import AUTO, MANUAL, CinemaConfig
from ..domain import countries
from ..domain.week import country_week_start, weekday_name
from ..i18n import tr
from .home import clear
from .links import edit_cinema_link
from .widgets import Card, EmptyState, badge, button, flow_row, label, toast


def cinema_status(c: CinemaConfig, covered: bool = True) -> tuple[str, str]:
    """(texte, niveau) de la pastille d'un cinéma (``covered`` : pays couvert par le service)."""
    if not c.has_wall:
        return tr("Sans mur d'images"), "neutral"
    if not covered and not c.api_id:
        return tr("Saisie manuelle"), "todo"  # pays non couvert : rien d'autre possible
    if c.mode == MANUAL:
        return tr("Saisie manuelle"), "todo"
    if not c.api_id:
        return tr("À relier au service"), "warn"
    if c.room_warning:
        return tr("Salle Dolby à préciser"), "warn"
    return tr("Automatique"), "ok"


def needs_attention(c: CinemaConfig, covered: bool = True) -> bool:
    if not c.has_wall or c.mode != AUTO:
        return False
    return (not c.api_id and covered) or bool(c.room_warning)


class CinemasPage(QWidget):
    changed = Signal()  # un réglage a changé (badge de la barre latérale, accueil)
    open_settings = Signal(str)  # onglet des Paramètres à ouvrir

    FILTERS = ("all", "todo", "auto", "manual")

    def __init__(self, state):
        super().__init__()
        self.state = state
        self.filter = "all"
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 22, 28, 22)
        outer.setSpacing(14)
        head = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        self.title = label("", "h1")
        self.subtitle = label("", "muted")
        titles.addWidget(self.title)
        titles.addWidget(self.subtitle)
        head.addLayout(titles, 1)
        organize = button(tr("Ajouter, ordonner, sections…"), None, "settings")
        organize.setToolTip(tr("Ajouter ou retirer un cinéma, changer l'ordre ou la section : Paramètres → Cinémas"))
        organize.clicked.connect(lambda: self.open_settings.emit("cinemas"))
        head.addWidget(organize, 0, Qt.AlignVCenter)
        outer.addLayout(head)

        bar_box, bar = flow_row(spacing=6)
        self.group = QButtonGroup(self)
        self.filter_buttons: dict[str, QPushButton] = {}
        for key in self.FILTERS:
            b = QPushButton()
            b.setCheckable(True)
            b.setProperty("kind", "pill")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _c=False, k=key: self._set_filter(k))
            self.group.addButton(b)
            self.filter_buttons[key] = b
            bar.addWidget(b)
        self.filter_buttons["all"].setChecked(True)
        self.country_filter = QComboBox()
        self.country_filter.currentIndexChanged.connect(lambda _i: self._fill())
        bar.addWidget(self.country_filter)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Rechercher un cinéma…"))
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumWidth(240)
        self.search.textChanged.connect(lambda _t: self._fill())
        bar.addWidget(self.search)
        outer.addWidget(bar_box)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body = QWidget()
        scroll.setWidget(body)
        self.body = QVBoxLayout(body)
        self.body.setContentsMargins(0, 0, 14, 0)
        self.grid = QGridLayout()
        self.grid.setSpacing(12)
        self.body.addLayout(self.grid)
        self.body.addStretch(1)
        outer.addWidget(scroll, 1)

    def on_enter(self) -> None:
        self.refresh()

    def attention_count(self) -> int:
        reg = self.state.region
        return sum(needs_attention(c, self._covered(c)) for c in reg.cinemas)

    def _covered(self, c: CinemaConfig) -> bool:
        return countries.is_covered(self.state.region.country_of(c))

    def refresh(self) -> None:
        reg = self.state.region
        self.title.setText(tr("Cinémas — {region}", region=reg.name))
        walls = [c for c in reg.cinemas if c.has_wall]
        self.subtitle.setText(tr("{n} cinémas · {w} avec mur d'images · {a} automatiques · {m} en saisie manuelle",
                                 n=len(reg.cinemas), w=len(walls), a=sum(c.is_auto for c in walls),
                                 m=sum(not c.is_auto for c in walls)))
        counts = {"all": len(reg.cinemas), "todo": self.attention_count(),
                  "auto": sum(c.is_auto for c in reg.cinemas),
                  "manual": sum(c.has_wall and not c.is_auto for c in reg.cinemas)}
        names = {"all": tr("Tous"), "todo": tr("À régler"), "auto": tr("Automatiques"),
                 "manual": tr("Saisie manuelle")}
        for k, b in self.filter_buttons.items():
            b.setText(f"{names[k]}  {counts[k]}")
        # Pays présents dans la région (un classeur peut en regrouper plusieurs).
        current = self.country_filter.currentData()
        self.country_filter.blockSignals(True)
        self.country_filter.clear()
        self.country_filter.addItem(tr("Tous les pays"), None)
        for k in reg.countries():
            n = sum(reg.country_of(c) == k for c in reg.cinemas)
            self.country_filter.addItem(f"{countries.name(k)}  {n}", k)
        self.country_filter.setCurrentIndex(max(0, self.country_filter.findData(current)))
        self.country_filter.setVisible(len(reg.countries()) > 1)
        self.country_filter.blockSignals(False)
        self._fill()

    def _set_filter(self, key: str) -> None:
        self.filter = key
        self._fill()

    def _visible(self) -> list[CinemaConfig]:
        q = self.search.text().strip().lower()
        out = []
        for c in self.state.region.cinemas:
            if q and q not in c.name.lower() and q not in (c.api_label or "").lower():
                continue
            if self.filter == "todo" and not needs_attention(c, self._covered(c)):
                continue
            wanted = self.country_filter.currentData()
            if wanted and self.state.region.country_of(c) != wanted:
                continue
            if self.filter == "auto" and not c.is_auto:
                continue
            if self.filter == "manual" and not (c.has_wall and not c.is_auto):
                continue
            out.append(c)
        return out

    def _fill(self) -> None:
        clear(self.grid)
        cinemas = self._visible()
        if not cinemas:
            if not self.state.region.cinemas:
                act = button(tr("Ajouter des cinémas"), "primary", "plus")
                act.clicked.connect(lambda: self.open_settings.emit("cinemas"))
                empty = EmptyState("cinema", tr("Aucun cinéma dans cette région"),
                                   tr("Choisissez le classeur à l'accueil : ses cinémas sont repris automatiquement. "
                                      "Vous pouvez aussi les ajouter un par un."), act)
            elif self.filter == "todo":
                empty = EmptyState("check", tr("Rien à régler"),
                                   tr("Tous les cinémas automatiques sont reliés et leur salle Dolby est connue."))
            else:
                empty = EmptyState("search", tr("Aucun cinéma ne correspond"),
                                   tr("Essayez un autre mot ou un autre filtre."))
            self.grid.addWidget(empty, 0, 0, 1, 3)
            return
        cols = self._columns()
        self._cols = cols
        reg = self.state.region
        shown = {id(c) for c in cinemas}
        row = 0
        for sec in reg.sections:
            group = [c for c in sec.cinemas if id(c) in shown]
            if not group:
                continue
            if len(reg.sections) > 1 or len(reg.countries()) > 1:
                found = []
                for c in sec.cinemas:
                    k = reg.country_of(c)
                    if k not in found:
                        found.append(k)
                head = label(f"{sec.name}  ·  {countries.names(found, 6)}", "h3", wrap=True)
                head.setContentsMargins(2, 10 if row else 0, 0, 0)
                self.grid.addWidget(head, row, 0, 1, cols)
                row += 1
            for i, c in enumerate(group):
                self.grid.addWidget(self._card(c), row + i // cols, i % cols)
            row += (len(group) + cols - 1) // cols
        for col in range(3):
            self.grid.setColumnStretch(col, 1 if col < cols else 0)

    def _columns(self) -> int:
        return max(1, min(3, (self.width() - 70) // 340))

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        if getattr(self, "_cols", None) not in (None, self._columns()):
            self._fill()

    def _card(self, c: CinemaConfig) -> Card:
        card = Card(margins=(16, 14, 16, 14))
        card.lay.setSpacing(6)
        top = QHBoxLayout()
        name = label(c.name, "h3", wrap=True)
        name.setMinimumWidth(120)
        top.addWidget(name, 1)
        covered = self._covered(c)
        text, kind = cinema_status(c, covered)
        top.addWidget(badge(text, kind), 0, Qt.AlignTop | Qt.AlignRight)
        card.lay.addLayout(top)
        reg = self.state.region
        country = reg.country_of(c)
        where = countries.name(country) + ("" if covered else tr(" · non couvert par le service des séances"))
        card.lay.addWidget(label(f"{c.api_label} · {where}" if c.api_label else where, "muted", wrap=True))

        if c.has_wall and c.mode == AUTO and c.api_id:
            if c.dolby_rooms:
                rooms = tr("Salle : {rooms}", rooms=", ".join(c.dolby_rooms))
            elif c.room_warning:
                rooms = tr("Plusieurs salles Dolby : {v}", v=c.room_warning)
            else:
                rooms = tr("Toutes les séances au format Dolby")
            card.lay.addWidget(label(rooms, "faint", wrap=True))
        start = country_week_start(country, reg.week_start_day)
        if c.has_wall and start != reg.week_start_day:
            card.lay.addWidget(label(tr("Semaine de cinéma : à partir du {weekday} (feuille : {sheet})",
                                        weekday=weekday_name(start),
                                        sheet=weekday_name(reg.week_start_day)), "faint", wrap=True))
        site = label(c.url or tr("Aucun site renseigné"), "faint")
        site.setToolTip(c.url or "")
        site.setTextInteractionFlags(Qt.TextSelectableByMouse)
        site.setMaximumWidth(320)
        site.setMinimumWidth(0)
        site.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        card.lay.addWidget(site)

        # Rangées qui passent à la ligne : une fiche étroite n'est jamais coupée.
        actions_box, actions = flow_row(spacing=4)
        if c.has_wall:
            if c.mode == AUTO and not c.api_id and covered:
                b = button(tr("Relier…"), "link", "link")
                b.clicked.connect(lambda _c=False, cc=c: self._link(cc))
                actions.addWidget(b)
            if c.mode == AUTO and c.api_id:
                b = button(tr("Salle Dolby…"), "link", "screen")
                b.clicked.connect(lambda _c=False, cc=c: self._room(cc))
                actions.addWidget(b)
        b = button(tr("Site…"), "link", "external")
        b.setToolTip(tr("Modifier le lien du site (ex. la page filtrée sur les séances Dolby)"))
        b.clicked.connect(lambda _c=False, cc=c: self._edit_link(cc))
        actions.addWidget(b)
        if c.url:
            o = button(tr("Ouvrir"), "link")
            o.clicked.connect(lambda _c=False, u=c.url: QDesktopServices.openUrl(QUrl(u)))
            actions.addWidget(o)
        card.lay.addWidget(actions_box)

        foot_box, foot = flow_row(spacing=10)
        wall = QCheckBox(tr("Mur d'images"))
        wall.setChecked(c.has_wall)
        wall.toggled.connect(lambda on, cc=c: self._set(cc, has_wall=on))
        foot.addWidget(wall)
        from .settings_dialog import country_combo

        pick = country_combo(reg, c, on_change=lambda: self._saved())
        pick.setMaximumWidth(210)
        foot.addWidget(pick)
        if c.has_wall and (covered or c.api_id):
            if c.mode == AUTO:
                m = button(tr("Passer en saisie manuelle"), "link")
                m.clicked.connect(lambda _c=False, cc=c: self._set(cc, mode=MANUAL))
            else:
                m = button(tr("Passer en automatique"), "link")
                m.clicked.connect(lambda _c=False, cc=c: self._to_auto(cc))
            foot.addWidget(m)
        card.lay.addWidget(foot_box)
        return card

    # ------------------------------------------------------------------ actions
    def _saved(self, message: str | None = None) -> None:
        self.state.config.save()
        self.refresh()
        self.changed.emit()
        if message:
            toast(self, message)

    def _set(self, c: CinemaConfig, **values) -> None:
        for k, v in values.items():
            setattr(c, k, v)
        self._saved()

    def _to_auto(self, c: CinemaConfig) -> None:
        c.mode = AUTO
        if not c.api_id:
            self._saved()
            self._link(c)
        else:
            self._saved(tr("{name} : horaires calculés automatiquement", name=c.name))

    def _link(self, c: CinemaConfig) -> None:
        from .settings_dialog import CinemaSearchDialog

        if not get_api_key():
            QMessageBox.information(self, tr("Clé d'API"), tr("Enregistrez d'abord la clé d'API (Paramètres)."))
            self.open_settings.emit("key")
            return
        query = c.name.split("(")[0].split(",")[0].replace("NEW:", "")
        for word in ("Pathé", "Pathe", "Europacorp", "Cinema", "Cinéma", "AMC"):
            query = query.replace(word, "")
        country = self.state.region.country_of(c)
        if not countries.is_covered(country):
            country = self.state.region.country
        dlg = CinemaSearchDialog(self, self.state, query.strip() or c.name, country)
        if dlg.exec() and dlg.result:
            c.api_id, c.api_label = dlg.result.id, dlg.result.label
            c.country = dlg.result.country or dlg.country
            c.mode = AUTO
            c.url = c.url or self.state.config.apply_link_rules(dlg.result.website)
            self._saved(tr("{name} est relié au service des séances", name=c.name))

    def _room(self, c: CinemaConfig) -> None:
        from .settings_dialog import RoomDialog

        if RoomDialog(self, c).exec():
            self._saved(tr("Salle Dolby enregistrée pour {name}", name=c.name))

    def _edit_link(self, c: CinemaConfig) -> None:
        if edit_cinema_link(self, self.state.config, c):
            self._saved(tr("Lien du site enregistré"))

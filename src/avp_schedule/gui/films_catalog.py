"""Films déjà validés : affiche, résumé, et la vidéo du mur qui leur est associée (modifiable)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import posters
from ..config.settings import FilmEntry
from ..domain.content import title_key
from ..i18n import is_english, tr
from .common import run_task
from .films_panel import GENRES_EN, short_text
from .home import clear
from .planning import content_color
from .widgets import Card, EmptyState, PosterTile, label, toast


class FilmsCatalogPage(QWidget):
    """Les films que l'application connaît, pour revoir ou changer leur vidéo."""

    def __init__(self, state):
        super().__init__()
        self.state = state
        self._tiles: list[tuple[PosterTile, str]] = []
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 22, 28, 22)
        outer.setSpacing(14)
        head = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        titles.addWidget(label(tr("Films"), "h1"))
        self.subtitle = label("", "muted")
        titles.addWidget(self.subtitle)
        head.addLayout(titles, 1)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Rechercher un film…"))
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumWidth(240)
        self.search.textChanged.connect(lambda _t: self._fill())
        head.addWidget(self.search, 0, Qt.AlignVCenter)
        outer.addLayout(head)
        outer.addWidget(label(tr("Changer la vidéo d'un film ici vaut pour les prochaines semaines ; "
                                 "les feuilles déjà enregistrées ne sont pas modifiées."), "faint", wrap=True))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body = QWidget()
        scroll.setWidget(body)
        lay = QVBoxLayout(body)
        lay.setContentsMargins(0, 0, 0, 0)
        self.grid = QGridLayout()
        self.grid.setSpacing(12)
        lay.addLayout(self.grid)
        lay.addStretch(1)
        outer.addWidget(scroll, 1)

    def on_enter(self) -> None:
        self._fill()

    def entries(self) -> list[tuple[str, FilmEntry]]:
        q = title_key(self.search.text()) if self.search.text().strip() else ""
        items = sorted(self.state.catalog.films.items(), key=lambda kv: kv[1].sheet_title.lower())
        if q:
            items = [(k, e) for k, e in items
                     if q in title_key(e.sheet_title) or (e.title_en and q in title_key(e.title_en))]
        return items

    def _fill(self) -> None:
        clear(self.grid)
        self._tiles = []
        films = self.state.catalog.films
        self.subtitle.setText(tr("{n} films déjà validés · {v} vidéos", n=len(films),
                                 v=len(self.state.config.contents)))
        items = self.entries()
        if not items:
            if films:
                empty = EmptyState("search", tr("Aucun film ne correspond"), tr("Essayez un autre mot."))
            else:
                empty = EmptyState("film", tr("Aucun film pour l'instant"),
                                   tr("Les films apparaissent ici dès que vous validez leur vidéo en préparant une "
                                      "semaine. Vous pourrez ensuite changer leur vidéo à tout moment."))
            self.grid.addWidget(empty, 0, 0, 1, 2)
            return
        missing = []
        cols = self._columns()
        self._cols = cols
        for i, (key, entry) in enumerate(items):
            self.grid.addWidget(self._card(key, entry, missing), i // cols, i % cols)
        for col in range(3):
            self.grid.setColumnStretch(col, 1 if col < cols else 0)
        if missing:
            run_task(posters.fetch_many, missing, on_done=self._posters_ready, on_error=lambda _e: None)

    def _columns(self) -> int:
        return max(1, min(3, (self.width() - 56) // 460))

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        if getattr(self, "_cols", None) not in (None, self._columns()):
            self._fill()

    def _card(self, key: str, e: FilmEntry, missing: list[str]) -> Card:
        library = self.state.config.contents
        card = Card(margins=(12, 12, 16, 12))
        row = QHBoxLayout()
        row.setSpacing(14)
        data = posters.cached(e.poster_url) if e.poster_url else None
        tile = PosterTile(e.sheet_title, content_color(e.content, library), data)
        if e.poster_url and not data:
            missing.append(e.poster_url)
            self._tiles.append((tile, e.poster_url))
        row.addWidget(tile, 0, Qt.AlignTop)
        text = QVBoxLayout()
        text.setSpacing(4)
        text.addWidget(label(e.sheet_title, "h3", wrap=True))
        english = is_english()
        genres = [GENRES_EN.get(g, g) for g in e.genres[:3]] if english else e.genres[:3]
        meta = " · ".join(str(x) for x in (e.year, ", ".join(genres),
                                           tr("{n} min", n=e.duration_min) if e.duration_min else None) if x)
        if meta:
            text.addWidget(label(meta, "muted"))
        desc = (e.synopsis_en or e.synopsis) if english else (e.synopsis or e.synopsis_en)
        if desc:
            text.addWidget(label(short_text(desc, 170), "faint", wrap=True))
        text.addStretch(1)
        video = QHBoxLayout()
        video.addWidget(label(tr("Vidéo du mur :"), "muted"))
        combo = QComboBox()
        names = list(library)
        if e.content not in names:
            names.append(e.content)
        combo.addItems(names)
        combo.setCurrentText(e.content)
        combo.currentTextChanged.connect(lambda v, k=key: self._set_video(k, v))
        video.addWidget(combo, 1)
        text.addLayout(video)
        row.addLayout(text, 1)
        card.lay.addLayout(row)
        return card

    def _set_video(self, key: str, video: str) -> None:
        cat = self.state.catalog
        entry = cat.films.get(key)
        if entry is None or entry.content == video:
            return
        entry.content = video
        entry.custom_video = video not in self.state.config.contents
        cat.remember(key, entry)
        cat.save()
        toast(self, tr("« {film} » utilisera désormais la vidéo {video}", film=entry.sheet_title, video=video))

    def _posters_ready(self, data: dict) -> None:
        for tile, url in self._tiles:
            if url in data:
                try:
                    tile.set_poster(data[url])
                except RuntimeError:
                    pass

"""Films déjà validés : affiche, résumé, et la vidéo du mur qui leur est associée (modifiable)."""

from __future__ import annotations

import logging
from urllib.parse import urlsplit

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
from .common import run_task, show_error
from .films_panel import GENRES_EN, short_text
from .home import clear
from .planning import content_color
from .widgets import Card, EmptyState, PosterTile, button, label, toast


log = logging.getLogger(__name__)


def poster_problem_text() -> str | None:
    """Pourquoi les affiches ne s'affichent pas, en clair (None si tout va bien)."""
    reason = posters.failure_summary()
    if not reason:
        return None
    hosts = ", ".join(sorted({urlsplit(u).netloc for u in posters.failures}))
    texts = {
        "proxy": tr("Les affiches sont bloquées par le réseau de l'entreprise (filtrage des sites). "
                    "Demandez au service informatique d'autoriser : {hosts}.", hosts=hosts),
        "certificate": tr("Les affiches ne peuvent pas être téléchargées : le certificat du réseau de "
                          "l'entreprise n'est pas reconnu ({hosts}).", hosts=hosts),
        "network": tr("Les affiches ne peuvent pas être téléchargées : pas de connexion aux sites "
                      "d'images ({hosts}).", hosts=hosts),
    }
    return texts.get(reason) or tr("Certains sites refusent de fournir l'affiche ({hosts}).", hosts=hosts)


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
        self.problem = Card(kind="soft", margins=(14, 10, 14, 10))
        prow = QHBoxLayout()
        self.problem_text = label("", "muted", wrap=True)
        prow.addWidget(self.problem_text, 1)
        self.find_btn = button("", "link", "search")
        self.find_btn.clicked.connect(self._find_posters)
        prow.addWidget(self.find_btn)
        self.problem.lay.addLayout(prow)
        self.problem.hide()
        outer.addWidget(self.problem)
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
            run_task(posters.fetch_many, missing, alternates=posters.alternates_of(e for _, e in items),
                     on_done=self._posters_ready, on_error=lambda _e: None)
        self._show_problem()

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
        url = posters.best_url(e)
        data = posters.cached(url)
        tile = PosterTile(e.sheet_title, content_color(e.content, library), data)
        if url and not data:
            missing.append(url)
            self._tiles.append((tile, url))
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
        self._show_problem()

    # -- affiches introuvables : expliquer, et proposer d'autres affiches --
    def _without_poster(self) -> list[FilmEntry]:
        """Films sans affiche affichable, pour lesquels la fiche anglaise peut en donner une."""
        out = []
        for e in self.state.catalog.films.values():
            url = posters.best_url(e)
            if url and posters.cached(url):
                continue
            if e.tmdb_id and not e.poster_alt:
                out.append(e)
        return out

    def _show_problem(self) -> None:
        reason = posters.failure_summary()
        todo = self._without_poster()
        if reason:
            text = poster_problem_text()
        elif todo:
            text = tr("{n} film(s) sans affiche.", n=len(todo))
        else:
            self.problem.hide()
            return
        self.problem_text.setText(text)
        self.find_btn.setVisible(bool(todo))
        self.find_btn.setText(tr("Chercher d'autres affiches ({n} film(s), jusqu'à {r} requêtes)",
                                 n=len(todo), r=3 * len(todo)))
        self.problem.show()

    def _find_posters(self) -> None:
        todo = self._without_poster()
        if not todo:
            return
        self.find_btn.setEnabled(False)
        state = self.state

        def job():
            client = state.client()
            found = 0
            try:
                for e in todo:
                    try:
                        row = client.english_movie(e.tmdb_id)
                    except Exception:  # noqa: BLE001 — au mieux
                        log.info("Fiche anglaise indisponible pour %s", e.sheet_title, exc_info=True)
                        continue
                    url = (row or {}).get("posterUrl")
                    if url and url != e.poster_url:
                        if e.poster_url:
                            e.poster_alt = url
                        else:
                            e.poster_url = url
                        found += 1
                    elif e.poster_url:
                        e.poster_alt = e.poster_url  # rien de mieux : ne plus redemander
                return found, client.quota
            finally:
                client.close()

        def done(result):
            found, quota = result
            state.note_success(quota)
            state.catalog.save()
            self.find_btn.setEnabled(True)
            toast(self, tr("{n} autre(s) affiche(s) trouvée(s)", n=found), "ok" if found else "warn")
            self._fill()

        def failed(err):
            self.find_btn.setEnabled(True)
            state.note_error(err)
            show_error(self, err)

        run_task(job, on_done=done, on_error=failed)

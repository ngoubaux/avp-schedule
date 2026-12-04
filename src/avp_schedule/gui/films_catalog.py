"""Tous les films : ceux validés en préparant une semaine, et ceux repris du classeur.

Pour chacun : affiche, résumé, et la vidéo du mur associée (modifiable). Les films saisis à la
main dans le classeur n'ont pas de fiche : elle est retrouvée d'après le titre.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from urllib.parse import urlsplit

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import posters
from ..config.settings import FilmEntry, similar_titles
from ..domain.content import title_key
from ..domain.dashboard import recent_weeks
from ..excel import reader
from ..i18n import is_english, tr
from .common import look_up_films, run_task, show_error
from .films_panel import GENRES_EN, short_text
from .home import clear
from .planning import content_color
from .widgets import Card, EmptyState, PosterTile, badge, button, flow_row, label, toast


@dataclass
class FilmItem:
    """Un film de l'écran Films."""

    key: str  # clé du catalogue (film validé) ou title_key (film repris du classeur)
    title: str
    video: str
    validated: bool
    info: FilmEntry | None  # fiche : affiche, résumé… (None si on ne l'a pas encore)
    recent: int = 99  # 0 = semaine la plus récente du classeur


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
        self.subtitle = label("", "muted", wrap=True)
        titles.addWidget(self.subtitle)
        head.addLayout(titles, 1)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Rechercher un film…"))
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumWidth(200)
        self.search.textChanged.connect(lambda _t: self._fill())
        head.addWidget(self.search, 0, Qt.AlignVCenter)
        outer.addLayout(head)
        filters_box, filters = flow_row(spacing=6)
        self.filter_group = QButtonGroup(self)
        self.filter = "all"
        self.filter_buttons: dict[str, QPushButton] = {}
        for key in ("all", "recent", "validated", "sheet"):
            b = QPushButton()
            b.setProperty("kind", "pill")
            b.setCheckable(True)
            b.setChecked(key == "all")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _c=False, k=key: self._set_filter(k))
            self.filter_group.addButton(b)
            self.filter_buttons[key] = b
            filters.addWidget(b)
        outer.addWidget(filters_box)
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
                                 "les feuilles déjà enregistrées ne sont pas modifiées. Les films repris du "
                                 "classeur ont été saisis à la main : leur fiche est retrouvée d'après le titre."),
                              "faint", wrap=True))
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
        self._recent = self._recent_titles()
        self._fill()
        # Fiches des films récents saisis à la main : cherchées une seule fois, en arrière-plan.
        recent = [t for t, _ in sorted(self._recent.items(), key=lambda kv: kv[1])]
        look_up_films(self.state, recent, on_done=lambda n: self._fill() if n else None)

    def _recent_titles(self) -> dict[str, int]:
        """Films des 4 dernières semaines du classeur : {titre: rang de la semaine (0 = dernière)}."""
        wb = self.state.workbook
        out: dict[str, int] = {}
        if not wb or not wb.exists():
            return out
        try:
            sheets = reader.week_sheets(reader.load_cached(wb))
            for i, w in enumerate(recent_weeks(sheets, 4, self.state.config.contents)):
                for f in w.films:
                    out.setdefault(f, i)
        except Exception:  # noqa: BLE001 — l'écran reste utilisable sans le classeur
            log.info("Classeur illisible pour l'écran Films", exc_info=True)
        return out

    def items(self) -> list[FilmItem]:
        """Films validés, puis films vus dans le classeur qui ne le sont pas (sans doublon)."""
        cat = self.state.catalog
        recent = getattr(self, "_recent", {})
        recent_keys = {title_key(t): r for t, r in recent.items()}
        out: list[FilmItem] = []
        known: list[str] = []
        for key, e in cat.films.items():
            keys = [title_key(e.sheet_title)] + ([title_key(e.title_en)] if e.title_en else [])
            known += keys
            rank = min((r for k, r in recent_keys.items() if any(k == x or similar_titles(k, x) for x in keys)),
                       default=99)
            out.append(FilmItem(key, e.sheet_title, e.content, True, e, rank))
        titles = dict(cat.history_titles)
        for t in recent:
            titles.setdefault(title_key(t), t)
        for k, title in titles.items():
            if not k or any(k == x or similar_titles(k, x) for x in known):
                continue
            known.append(k)
            video = cat.history.get(k, "")
            out.append(FilmItem(k, title, video, False, cat.entry_for_title(title), recent_keys.get(k, 99)))
        return out

    def entries(self) -> list[FilmItem]:
        q = title_key(self.search.text()) if self.search.text().strip() else ""
        items = self.items()
        if self.filter == "recent":
            items = [i for i in items if i.recent < 99]
        elif self.filter == "validated":
            items = [i for i in items if i.validated]
        elif self.filter == "sheet":
            items = [i for i in items if not i.validated]
        if q:
            items = [i for i in items if q in title_key(i.title)
                     or (i.info and i.info.title_en and q in title_key(i.info.title_en))]
        return sorted(items, key=lambda i: (i.recent, i.title.casefold()))

    def _set_filter(self, key: str) -> None:
        self.filter = key
        self._fill()

    def _fill(self) -> None:
        clear(self.grid)
        self._tiles = []
        every = self.items()
        validated = sum(i.validated for i in every)
        recent = sum(i.recent < 99 for i in every)
        self.subtitle.setText(tr("{n} films · {v} validés · {s} repris du classeur · {c} vidéos", n=len(every),
                                 v=validated, s=len(every) - validated, c=len(self.state.config.contents)))
        labels = {"all": tr("Tous ({n})", n=len(every)), "recent": tr("4 dernières semaines ({n})", n=recent),
                  "validated": tr("Validés ({n})", n=validated),
                  "sheet": tr("Repris du classeur ({n})", n=len(every) - validated)}
        for key, b in self.filter_buttons.items():
            b.setText(labels[key])
        items = self.entries()
        if not items:
            if every:
                empty = EmptyState("search", tr("Aucun film ne correspond"), tr("Essayez un autre mot."))
            else:
                empty = EmptyState("film", tr("Aucun film pour l'instant"),
                                   tr("Les films apparaissent ici dès que le classeur est choisi, ou que vous "
                                      "validez leur vidéo en préparant une semaine. Vous pourrez ensuite changer "
                                      "leur vidéo à tout moment."))
            self.grid.addWidget(empty, 0, 0, 1, 2)
            self._show_problem()
            return
        missing = []
        cols = self._columns()
        self._cols = cols
        shown = items[:120]  # au-delà, la recherche sert mieux qu'un long défilement
        for i, item in enumerate(shown):
            self.grid.addWidget(self._card(item, missing), i // cols, i % cols)
        if len(items) > len(shown):
            self.grid.addWidget(label(tr("… et {n} autres : utilisez la recherche.", n=len(items) - len(shown)),
                                      "faint"), len(shown) // cols + 1, 0, 1, cols)
        for col in range(3):
            self.grid.setColumnStretch(col, 1 if col < cols else 0)
        if missing:
            run_task(posters.fetch_many, missing,
                     alternates=posters.alternates_of(i.info for i in shown if i.info),
                     on_done=self._posters_ready, on_error=lambda _e: None)
        self._show_problem()

    def _columns(self) -> int:
        return max(1, min(3, (self.width() - 56) // 350))

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        if getattr(self, "_cols", None) not in (None, self._columns()):
            self._fill()

    def _card(self, item: FilmItem, missing: list[str]) -> Card:
        library = self.state.config.contents
        e = item.info
        card = Card(margins=(12, 12, 16, 12))
        row = QHBoxLayout()
        row.setSpacing(14)
        url = posters.best_url(e) if e else None
        data = posters.cached(url)
        tile = PosterTile(item.title, content_color(item.video or None, library), data)
        if url and not data:
            missing.append(url)
            self._tiles.append((tile, url))
        row.addWidget(tile, 0, Qt.AlignTop)
        text = QVBoxLayout()
        text.setSpacing(4)
        text.addWidget(label(item.title, "h3", wrap=True))
        tags = QHBoxLayout()
        tags.setSpacing(6)
        tags.addWidget(badge(tr("✓ Validé") if item.validated else tr("Repris du classeur"),
                             "ok" if item.validated else "neutral"))
        if item.recent < 99:
            tags.addWidget(badge(tr("Semaine dernière") if item.recent == 0
                                 else tr("Il y a {n} semaines", n=item.recent + 1) if item.recent > 1
                                 else tr("Il y a 2 semaines"), "todo"))
        tags.addStretch(1)
        text.addLayout(tags)
        english = is_english()
        if e is not None:
            genres = [GENRES_EN.get(g, g) for g in e.genres[:3]] if english else e.genres[:3]
            meta = " · ".join(str(x) for x in (e.year, ", ".join(genres),
                                               tr("{n} min", n=e.duration_min) if e.duration_min else None) if x)
            if meta:
                text.addWidget(label(meta, "muted"))
            desc = (e.synopsis_en or e.synopsis) if english else (e.synopsis or e.synopsis_en)
            if desc:
                text.addWidget(label(short_text(desc, 170), "faint", wrap=True))
        elif not item.validated and self.state.catalog.looked_up(item.title):
            text.addWidget(label(tr("Fiche introuvable d'après ce titre."), "faint", wrap=True))
        text.addStretch(1)
        video = QHBoxLayout()
        video.addWidget(label(tr("Vidéo du mur :"), "muted"))
        combo = QComboBox()
        names = list(library)
        if item.video and item.video not in names:
            names.append(item.video)
        if not item.video:
            names.insert(0, "")
        combo.addItems(names)
        combo.setCurrentText(item.video)
        combo.currentTextChanged.connect(lambda v, it=item: self._set_video(it, v))
        video.addWidget(combo, 1)
        text.addLayout(video)
        row.addLayout(text, 1)
        card.lay.addLayout(row)
        return card

    def _set_video(self, item: FilmItem, video: str) -> None:
        if not video or video == item.video:
            return
        cat = self.state.catalog
        if item.validated:
            entry = cat.films.get(item.key)
            if entry is None:
                return
            entry.content = video
            entry.custom_video = video not in self.state.config.contents
            cat.remember(item.key, entry)
        else:  # film repris du classeur : la vidéo sera proposée la prochaine fois
            cat.history[item.key] = video
            cat.history_titles[item.key] = item.title
        item.video = video
        cat.save()
        toast(self, tr("« {film} » utilisera désormais la vidéo {video}", film=item.title, video=video))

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
        """Films validés sans affiche affichable, pour lesquels la fiche anglaise peut en donner une."""
        out = []
        for e in self.state.catalog.films.values():
            url = posters.best_url(e)
            if url and posters.cached(url):
                continue
            if e.tmdb_id and not e.poster_alt:
                out.append(e)
        return out

    def _without_fiche(self) -> list[str]:
        """Films repris du classeur dont la fiche n'a pas encore été cherchée."""
        from .. import service

        return service.films_to_look_up(self.state.catalog, [i.title for i in self.items() if not i.validated])

    def _show_problem(self) -> None:
        reason = posters.failure_summary()
        todo = self._without_poster()
        every = self._without_fiche()
        fiches = every[:15]  # 15 films par recherche, pour ménager les requêtes
        n = len(todo) + len(fiches)
        if reason:
            text = poster_problem_text()
        elif n:
            text = tr("{n} film(s) sans affiche.", n=len(todo) + len(every))
        else:
            self.problem.hide()
            return
        self.problem_text.setText(text)
        self.find_btn.setVisible(bool(n))
        self.find_btn.setText(tr("Chercher les affiches ({n} film(s), jusqu'à {r} requêtes)",
                                 n=n, r=3 * len(todo) + 2 * len(fiches)))
        self.problem.show()

    def _find_posters(self) -> None:
        todo = self._without_poster()
        fiches = self._without_fiche()
        if fiches:
            self.find_btn.setEnabled(False)

            def found(n: int) -> None:
                self.find_btn.setEnabled(True)
                toast(self, tr("{n} fiche(s) de film trouvée(s)", n=n), "ok" if n else "warn")
                self._fill()

            def failed(err) -> None:
                self.find_btn.setEnabled(True)
                show_error(self, err)

            if not look_up_films(self.state, fiches, on_done=found, on_error=failed):
                self.find_btn.setEnabled(True)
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

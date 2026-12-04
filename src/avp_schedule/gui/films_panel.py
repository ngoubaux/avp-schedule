"""« Films de la semaine » : affiches, vidéo du mur et court résumé.

Utilisé par l'écran Planning (bandeau de cartes cliquables) et par l'export PDF
(page « Films this week », en anglais pour les destinataires du classeur).
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from ..domain.content import title_key
from ..i18n import tr


# Genres TMDB en français → anglais (PDF pour les destinataires anglophones).
GENRES_EN = {
    "Action": "Action", "Aventure": "Adventure", "Animation": "Animation", "Comédie": "Comedy",
    "Crime": "Crime", "Documentaire": "Documentary", "Drame": "Drama", "Familial": "Family",
    "Fantastique": "Fantasy", "Histoire": "History", "Horreur": "Horror", "Musique": "Music",
    "Mystère": "Mystery", "Romance": "Romance", "Science-Fiction": "Science Fiction",
    "Téléfilm": "TV Movie", "Thriller": "Thriller", "Guerre": "War", "Western": "Western",
}


@dataclass
class FilmSummary:
    title: str
    content: str | None
    poster_url: str | None = None
    poster_alt: str | None = None
    description: str = ""
    description_en: str = ""
    year: int | None = None
    duration_min: int | None = None
    genres: tuple[str, ...] = ()
    cinemas: int = 0  # cinémas qui le programment cette semaine

    def meta(self, english: bool = False) -> str:
        genres = [GENRES_EN.get(g, g) for g in self.genres[:2]] if english else list(self.genres[:2])
        parts = [str(self.year) if self.year else "",
                 f"{self.duration_min // 60}h{self.duration_min % 60:02d}" if self.duration_min else "",
                 ", ".join(genres)]
        return " · ".join(p for p in parts if p)


def short_text(text: str | None, limit: int = 190) -> str:
    """Les premières phrases d'un résumé, sans dépasser ``limit`` caractères."""
    if not text:
        return ""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    if end > limit * 0.5:
        return cut[:end + 1]
    return cut[:cut.rfind(" ")].rstrip(",;:") + "…"


def summaries(view, catalog, plan=None) -> list[FilmSummary]:
    """Films de la semaine affichée, avec leur fiche (catalogue, ou planning en préparation)."""
    by_key: dict[str, FilmSummary] = {}
    cinemas: dict[str, set[str]] = {}
    plan_films = {title_key(f.sheet_title): f for f in (plan.films.values() if plan else [])}
    for cv in view.cinemas:
        titles = [(b.film, b.content) for bl in cv.days.values() for b in bl] + list(cv.films)
        for title, content in titles:
            k = title_key(title)
            if not k:
                continue
            cinemas.setdefault(k, set()).add(cv.name)
            if k in by_key:
                if not by_key[k].content and content:
                    by_key[k].content = content
                continue
            s = FilmSummary(title, content)
            f = plan_films.get(k)
            e = catalog.entry_for_title(title) if catalog else None
            src = f or e
            if src is not None:
                s.poster_url = getattr(src, "poster_url", None)
                s.poster_alt = getattr(src, "poster_alt", None)
                s.description = getattr(src, "synopsis", None) or ""
                s.description_en = getattr(src, "synopsis_en", None) or ""
                s.year = getattr(src, "year", None)
                s.duration_min = getattr(src, "duration_min", None)
                s.genres = tuple(getattr(src, "genres", None) or ())
            if e is not None:  # le catalogue complète un planning en préparation
                s.poster_url = s.poster_url or e.poster_url
                s.poster_alt = s.poster_alt or e.poster_alt
                s.description = s.description or (e.synopsis or "")
                s.description_en = s.description_en or (e.synopsis_en or "")
            by_key[k] = s
    for k, s in by_key.items():
        s.cinemas = len(cinemas.get(k, ()))
        s.poster_url = s.poster_url or s.poster_alt
    return sorted(by_key.values(), key=lambda s: (-s.cinemas, s.title.casefold()))


def pick_description(s: FilmSummary, english: bool) -> str:
    """Résumé dans la langue voulue si on l'a, sinon dans l'autre."""
    first, second = (s.description_en, s.description) if english else (s.description, s.description_en)
    return first or second or ""


class FilmCard(QFrame):
    clicked = Signal(str)

    W, H, POSTER_W = 330, 132, 80

    def __init__(self, s: FilmSummary, color: QColor, english: bool, texts: dict):
        super().__init__()
        self.summary = s
        self.setProperty("card", "true")
        self.setFixedSize(QSize(self.W, self.H))
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(texts["card_tip"])
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 6, 8, 6)
        lay.setSpacing(8)
        self.poster = QLabel()
        self.poster.setFixedSize(self.POSTER_W, self.H - 12)
        self.poster.setAlignment(Qt.AlignCenter)
        self.poster.setStyleSheet("background: palette(midlight); border-radius: 4px;")
        self.poster.setText("🎬")
        lay.addWidget(self.poster)
        body = QVBoxLayout()
        body.setSpacing(2)
        title = QLabel(f"<b>{s.title}</b>")
        title.setWordWrap(True)
        body.addWidget(title)
        chip = QLabel(f"<span style='color:{color.name()}; font-size:15px'>■</span> "
                      f"{s.content or texts['no_video']}  ·  {texts['cinemas'](s.cinemas)}")
        body.addWidget(chip)
        if s.meta(english):
            meta = QLabel(s.meta(english))
            meta.setStyleSheet("color: palette(placeholder-text)")
            body.addWidget(meta)
        desc = QLabel(short_text(pick_description(s, english), 115))
        desc.setWordWrap(True)
        f = desc.font()
        f.setPointSizeF(max(8.0, f.pointSizeF() * 0.9))
        desc.setFont(f)
        desc.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        body.addWidget(desc, 1)
        lay.addLayout(body, 1)

    def set_poster(self, data: bytes | None) -> None:
        pm = QPixmap()
        if data and pm.loadFromData(data):
            self.poster.setPixmap(pm.scaled(self.poster.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self.clicked.emit(self.summary.title)


class FilmStrip(QScrollArea):
    """Bandeau horizontal de cartes de films."""

    film_clicked = Signal(str)

    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setFixedHeight(FilmCard.H + 26)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFrameShape(QFrame.NoFrame)
        self.cards: list[FilmCard] = []
        self._holder = QWidget()
        self._row = QHBoxLayout(self._holder)
        self._row.setContentsMargins(0, 0, 0, 0)
        self._row.setSpacing(10)
        self.setWidget(self._holder)

    def set_films(self, films: list[FilmSummary], color_of, english: bool, texts: dict) -> None:
        while self._row.count():
            item = self._row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.cards = []
        for s in films:
            card = FilmCard(s, color_of(s.content), english, texts)
            card.clicked.connect(self.film_clicked.emit)
            self._row.addWidget(card)
            self.cards.append(card)
        self._row.addStretch(1)
        self.setVisible(bool(films))

    def set_posters(self, data: dict[str, bytes]) -> None:
        for card in self.cards:
            if card.summary.poster_url in data:
                card.set_poster(data[card.summary.poster_url])


def paint_films_page(p: QPainter, rect: QRectF, films: list[FilmSummary], posters: dict[str, bytes],
                     color_of, title: str) -> None:
    """Page PDF « Films this week » : affiche, titre, vidéo du mur, résumé (anglais si possible)."""
    p.setPen(QColor("#111111"))
    f = QFont()
    f.setPointSize(14)
    f.setBold(True)
    p.setFont(f)
    p.drawText(QRectF(rect.left(), rect.top(), rect.width(), 40), Qt.AlignVCenter, title)
    cols = 2
    gap = 18
    card_w = (rect.width() - gap) / cols
    card_h = 150
    y0 = rect.top() + 50
    body = QFont()
    body.setPointSize(9)
    bold = QFont(body)
    bold.setBold(True)
    bold.setPointSize(11)
    small = QFont(body)
    small.setPointSize(8)
    for i, s in enumerate(films):
        r, c = divmod(i, cols)
        x = rect.left() + c * (card_w + gap)
        y = y0 + r * (card_h + gap)
        if y + card_h > rect.bottom():
            break
        poster = QRectF(x, y, 96, card_h)
        pm = QPixmap()
        if s.poster_url and s.poster_url in posters and pm.loadFromData(posters[s.poster_url]):
            scaled = pm.scaled(int(poster.width()), int(poster.height()), Qt.KeepAspectRatio,
                               Qt.SmoothTransformation)
            p.drawPixmap(int(poster.left()), int(poster.top()), scaled)
        else:
            p.fillRect(poster, QColor("#eeeeee"))
        tx = x + 108
        tw = card_w - 120
        p.setFont(bold)
        p.setPen(QColor("#111111"))
        p.drawText(QRectF(tx, y, tw, 22), Qt.AlignLeft | Qt.AlignVCenter,
                   QFontMetrics(bold).elidedText(s.title, Qt.ElideRight, int(tw)))
        color = color_of(s.content)
        p.fillRect(QRectF(tx, y + 28, 12, 12), color)
        p.setFont(body)
        line = tr("Wall video: {v}   ·   {cinemas} cinema{v2}", v=s.content or 'to be chosen', cinemas=s.cinemas, v2='s' if s.cinemas > 1 else '')
        p.drawText(QRectF(tx + 18, y + 24, tw - 18, 20), Qt.AlignLeft | Qt.AlignVCenter, line)
        p.setFont(small)
        p.setPen(QColor("#555555"))
        p.drawText(QRectF(tx, y + 46, tw, 16), Qt.AlignLeft | Qt.AlignVCenter, s.meta(english=True))
        p.setPen(QColor("#222222"))
        p.setFont(body)
        box = QRectF(tx, y + 66, tw, card_h - 66)
        p.save()
        p.setClipRect(box)  # le résumé reste dans sa carte
        p.drawText(box, Qt.TextWordWrap | Qt.AlignTop, short_text(pick_description(s, english=True), 330))
        p.restore()



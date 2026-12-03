"""Choix de la vidéo du mur et normalisation du vocabulaire du classeur."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from .models import ALL_DAY, COMPLETE, EOD, NO_AVP
from ..i18n import tr

DEFAULT_CONTENTS = [
    "Custom",
    "Action-Adventure",
    "Suspense",
    "Rom Com",
    "Forest",
    "Carbon",
    "Evergreen 3 (lights)",
]

# Genres TMDB (en français pour la France, en anglais ailleurs) → vidéo du mur.
DEFAULT_GENRE_RULES: list[tuple[list[str], str]] = [
    (["Horreur", "Horror", "Thriller", "Crime", "Mystère", "Mystery"], "Suspense"),
    (
        ["Action", "Aventure", "Adventure", "Science-Fiction", "Science Fiction",
         "Fantastique", "Fantasy", "Guerre", "War", "Western"],
        "Action-Adventure",
    ),
    (["Romance", "Comédie", "Comedy"], "Rom Com"),
    (["Animation", "Familial", "Family"], "Forest"),
]
DEFAULT_FALLBACK_CONTENT = "Evergreen 3 (lights)"


@dataclass(frozen=True)
class Suggestion:
    content: str
    reason: str


def suggest_content(
    genres: list[str],
    rules: list[tuple[list[str], str]] = DEFAULT_GENRE_RULES,
    fallback: str = DEFAULT_FALLBACK_CONTENT,
) -> Suggestion:
    """Propose une vidéo à partir des genres, dans l'ordre où TMDB les donne.

    Le premier genre du film est le plus représentatif : on cherche d'abord une
    règle pour lui, puis pour les suivants.
    """
    lookup: dict[str, str] = {}
    for names, content in rules:
        for n in names:
            lookup.setdefault(normalize_text(n), content)
    for g in genres:
        hit = lookup.get(normalize_text(g))
        if hit:
            return Suggestion(hit, tr("proposé car genre « {g} »", g=g))
    if genres:
        return Suggestion(fallback, tr("aucune règle pour {v} : vidéo par défaut", v=', '.join(genres)))
    return Suggestion(fallback, tr("genres inconnus : vidéo par défaut"))


def normalize_text(s: str) -> str:
    """Minuscules, sans accents ni ponctuation, espaces réduits."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9]+", " ", s.lower())
    return s.strip()


_ARTICLES = {"le", "la", "les", "l", "un", "une", "des", "the", "a", "an"}
_STUDIOS = {"disney", "pixar", "marvel", "dreamworks", "illumination"}


def title_key(title: str) -> str:
    """Clé de comparaison de titres.

    Sans article initial ni classification entre parenthèses : « The Spider-Man:
    Brand New Day » et « Spider man: brand new day (PG12) » sont le même film.
    """
    title = re.sub(r"\((?:PG|R|G|U|NC|M|MA|TV|FSK|ab|\d)[^)]{0,8}\)\s*$", "", title.strip(), flags=re.I)
    words = normalize_text(title).split()
    # Préfixe de studio des titres américains : « Disney's Hexed » = « Hexed ».
    if len(words) > 2 and words[0] in _STUDIOS and words[1] == "s":
        words = words[2:]
    if words and words[0] in _ARTICLES:
        words = words[1:]
    return " ".join(words)


# --- Normalisation des saisies manuelles du classeur --------------------------

_CANONICAL_CELL = {
    "eod": EOD,
    "all day": ALL_DAY,
    "all days": ALL_DAY,
    "complete": COMPLETE,
    "no avp": NO_AVP,
}


def canonical_cell(value: str) -> str:
    """Forme canonique d'une valeur texte de cellule (``eod ``→``eod``…)."""
    key = re.sub(r"\s+", " ", value.strip().lower())
    return _CANONICAL_CELL.get(key, value.strip())


def canonical_content(value: str, contents: list[str]) -> str:
    """Rapproche une vidéo saisie à la main de la bibliothèque (``Suspence``)."""
    v = value.strip()
    by_key = {normalize_text(c): c for c in contents}
    k = normalize_text(v)
    if k in by_key:
        return by_key[k]
    # Fautes de frappe courantes : une lettre de différence.
    for ck, c in by_key.items():
        if len(ck) == len(k) and sum(a != b for a, b in zip(ck, k)) == 1:
            return c
    return v

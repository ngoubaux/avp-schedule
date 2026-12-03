"""Liens vers les sites des cinémas.

Exemple : chez Pathé, ajouter ``/filters/tags-dolby`` à l'adresse d'un cinéma
n'affiche que ses séances Dolby. Quand l'utilisateur fait ce changement pour un
cinéma, on le propose pour tous les cinémas du même site, et on le retient
comme règle pour les cinémas ajoutés plus tard.
"""

from __future__ import annotations

from urllib.parse import urlsplit


def normalize_url(url: str | None) -> str | None:
    """Adresse nettoyée ; ``https://`` ajouté si l'utilisateur l'a oublié."""
    if not url:
        return None
    url = url.strip()
    if not url:
        return None
    if not url.lower().startswith(("http://", "https://")):
        url = "https://" + url
    return url


def host(url: str | None) -> str:
    """Nom de domaine sans « www. » (``pathe.fr``)."""
    if not url:
        return ""
    h = urlsplit(normalize_url(url) or "").hostname or ""
    return h[4:] if h.startswith("www.") else h


def added_suffix(old: str | None, new: str | None) -> str | None:
    """Ce que l'utilisateur a ajouté à la fin de l'adresse (``/filters/tags-dolby``)."""
    old, new = normalize_url(old), normalize_url(new)
    if not old or not new:
        return None
    base = old.rstrip("/")
    if new.startswith(base) and len(new) > len(base):
        suffix = new[len(base):]
        return suffix if suffix.strip("/?#&") else None
    return None


def with_suffix(url: str, suffix: str) -> str:
    """Ajoute ``suffix`` s'il n'y est pas déjà."""
    url = normalize_url(url) or url
    if url.rstrip("/").endswith(suffix.rstrip("/")):
        return url
    if suffix.startswith(("?", "&", "#")):
        return url + suffix
    return url.rstrip("/") + suffix


def apply_rules(url: str | None, rules) -> str | None:
    """Applique les règles (site → fin d'adresse) retenues par l'utilisateur."""
    url = normalize_url(url)
    if not url:
        return url
    for rule in rules:
        if host(url) == rule.host:
            url = with_suffix(url, rule.suffix)
    return url

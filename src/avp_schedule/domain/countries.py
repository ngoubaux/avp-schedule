"""Pays des cinémas : un classeur (une région) peut en regrouper plusieurs, section par section.

Le pays d'un cinéma sert à le chercher dans le service des séances (5 pays couverts), à savoir
quel jour commence sa semaine de cinéma, et à l'afficher. Quand il n'est pas renseigné, on le
déduit prudemment du site du cinéma (``.nl``, ``.co.uk``, amctheatres.com…) ou de son nom.
"""

from __future__ import annotations

import re
from urllib.parse import urlsplit

# Pays couverts par le service des séances.
API_COUNTRIES = ("FR", "DE", "GB", "US", "AU")

# Noms en français (traduits à l'affichage) ; ordre d'affichage par nom.
ALL_COUNTRIES = {
    "FR": "France", "DE": "Allemagne", "GB": "Royaume-Uni", "US": "États-Unis", "AU": "Australie",
    "AT": "Autriche", "BE": "Belgique", "CH": "Suisse", "NL": "Pays-Bas", "LU": "Luxembourg",
    "IE": "Irlande", "IT": "Italie", "ES": "Espagne", "PT": "Portugal", "DK": "Danemark",
    "SE": "Suède", "NO": "Norvège", "FI": "Finlande", "PL": "Pologne", "CZ": "Tchéquie",
    "CA": "Canada", "MX": "Mexique", "NZ": "Nouvelle-Zélande",
    "AE": "Émirats arabes unis", "SA": "Arabie saoudite", "QA": "Qatar", "KW": "Koweït",
    "BH": "Bahreïn", "OM": "Oman", "LB": "Liban", "EG": "Égypte", "TR": "Turquie",
    "CN": "Chine", "JP": "Japon", "KR": "Corée du Sud", "IN": "Inde",
}

_TLD = {
    "fr": "FR", "de": "DE", "uk": "GB", "us": "US", "au": "AU", "at": "AT", "be": "BE", "ch": "CH",
    "nl": "NL", "lu": "LU", "ie": "IE", "it": "IT", "es": "ES", "pt": "PT", "dk": "DK", "se": "SE",
    "no": "NO", "fi": "FI", "pl": "PL", "cz": "CZ", "ca": "CA", "mx": "MX", "nz": "NZ", "ae": "AE",
    "sa": "SA", "qa": "QA", "kw": "KW", "bh": "BH", "om": "OM", "lb": "LB", "eg": "EG", "tr": "TR",
    "cn": "CN", "jp": "JP", "kr": "KR", "in": "IN",
}
# Sites en .com dont le pays est connu.
_DOMAINS = {
    "amctheatres.com": "US", "regmovies.com": "US", "cinemark.com": "US", "muvicinemas.com": "SA",
    "reelcinemas.com": "AE", "odeon.co.uk": "GB", "cineworld.co.uk": "GB", "eventcinemas.com.au": "AU",
}
# Villes repérées dans le nom quand il n'y a pas de site.
_CITIES = {
    "dubai": "AE", "abu dhabi": "AE", "sharjah": "AE", "riyadh": "SA", "jeddah": "SA", "dhahran": "SA",
    "doha": "QA", "kuwait": "KW", "manama": "BH", "muscat": "OM", "amsterdam": "NL", "rotterdam": "NL",
    "vienna": "AT", "wien": "AT", "linz": "AT", "london": "GB", "berlin": "DE", "munich": "DE",
    "münchen": "DE", "hamburg": "DE", "paris": "FR", "sydney": "AU", "melbourne": "AU",
}
# Titres de section qui désignent un pays (« USA », « France »…). « EMEA » n'en est pas un.
_SECTIONS = {
    "usa": "US", "us": "US", "united states": "US", "états-unis": "US", "etats-unis": "US",
    "france": "FR", "germany": "DE", "deutschland": "DE", "allemagne": "DE", "uk": "GB",
    "united kingdom": "GB", "royaume-uni": "GB", "australia": "AU", "australie": "AU",
    "netherlands": "NL", "pays-bas": "NL", "austria": "AT", "autriche": "AT",
}


def from_url(url: str | None) -> str | None:
    if not url:
        return None
    host = (urlsplit(url if "//" in url else f"//{url}").hostname or "").lower()
    host = host.removeprefix("www.")
    for domain, country in _DOMAINS.items():
        if host == domain or host.endswith("." + domain):
            return country
    tld = host.rsplit(".", 1)[-1] if "." in host else ""
    return _TLD.get(tld)


def from_name(name: str | None) -> str | None:
    low = (name or "").lower()
    for city, country in _CITIES.items():
        if re.search(rf"\b{re.escape(city)}\b", low):
            return country
    return None


def guess(name: str | None, url: str | None) -> str | None:
    """Pays probable d'un cinéma d'après son site, sinon son nom (None si on ne sait pas)."""
    return from_url(url) or from_name(name)


def section_country(title: str | None) -> str | None:
    return _SECTIONS.get((title or "").strip().lower())


def is_covered(country: str | None) -> bool:
    """Pays couvert par le service des séances (horaires calculés automatiquement possibles)."""
    return (country or "").upper() in API_COUNTRIES


def name(code: str | None) -> str:
    """Nom du pays dans la langue de l'interface."""
    from ..i18n import tr

    if not code:
        return ""
    return tr(ALL_COUNTRIES.get(code.upper(), code))


def names(codes, limit: int = 4) -> str:
    """« Pays-Bas, Allemagne, Royaume-Uni +3 »."""
    codes = list(codes)
    text = ", ".join(name(c) for c in codes[:limit])
    return text + (f" +{len(codes) - limit}" if len(codes) > limit else "")


def sorted_codes() -> list[str]:
    """Tous les pays, par nom dans la langue de l'interface."""
    return sorted(ALL_COUNTRIES, key=lambda c: name(c).casefold())

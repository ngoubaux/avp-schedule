"""Client de l'API Cinéma (https://api-cinema.com), réduit à nos besoins.

* une requête par cinéma et par semaine (``POST /v1/showtimes/search``)
* filtrage des séances Dolby Cinema côté client (``format == "DOLBY"``)
* cache local pour ne jamais dépenser le quota hebdomadaire inutilement
* erreurs traduites en messages lisibles par une personne non technique
"""

from __future__ import annotations

import hashlib
import json
import os
import time as _time
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx

BASE_URL = "https://api.api-cinema.com"
KEYRING_SERVICE = "AVP Schedule"
KEYRING_USER = "api-cinema"
ENV_KEY = "AVP_API_CINEMA_KEY"
DOLBY = "DOLBY"
CACHE_TTL_SECONDS = 24 * 3600
# Coût observé d'une semaine complète pour un multiplexe avec l'offre gratuite
# (pages de 50 séances) : environ 9 requêtes.
REQUESTS_PER_CINEMA_FREE = 9


class ApiError(Exception):
    """Erreur avec un message destiné à l'utilisateur final."""

    def __init__(self, message: str, *, detail: str = "", retryable: bool = True):
        super().__init__(message)
        self.message = message
        self.detail = detail
        self.retryable = retryable


@dataclass
class Quota:
    limit: int | None = None
    remaining: int | None = None


@dataclass
class ApiShowtime:
    starts_at: datetime
    format: str
    movie: dict[str, Any]
    movie_id: str


@dataclass
class ApiCinema:
    id: str
    name: str
    city: str
    postal_code: str | None = None
    country: str | None = None
    website: str | None = None  # site du cinéma (page programme quand elle est connue)

    @classmethod
    def from_api(cls, c: dict) -> "ApiCinema":
        return cls(c["id"], c.get("name", ""), c.get("city", ""), c.get("postalCode"),
                   c.get("country"), c.get("website") or c.get("ticketingLink") or c.get("ticketingUrl"))

    @property
    def label(self) -> str:
        cp = f" ({self.postal_code})" if self.postal_code else ""
        return f"{self.name} — {self.city}{cp}"


# --- Clé d'API -------------------------------------------------------------------


def get_api_key() -> str | None:
    key = os.environ.get(ENV_KEY)
    if key:
        return key
    try:
        import keyring

        return keyring.get_password(KEYRING_SERVICE, KEYRING_USER)
    except Exception:  # pas de trousseau disponible
        return None


def set_api_key(key: str) -> None:
    import keyring

    keyring.set_password(KEYRING_SERVICE, KEYRING_USER, key.strip())


# --- Client ------------------------------------------------------------------------


class ApiCinemaClient:
    def __init__(
        self,
        api_key: str | None,
        *,
        cache_dir: Path | None = None,
        base_url: str = BASE_URL,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 30.0,
    ):
        if not api_key:
            raise ApiError(
                "Aucune clé d'API n'est enregistrée. Ouvrez les Paramètres pour la saisir.",
                retryable=False,
            )
        self.cache_dir = cache_dir
        self.quota = Quota()
        self._http = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
            timeout=timeout,
            transport=transport,
        )

    def close(self) -> None:
        self._http.close()

    # -- bas niveau --
    def _request(self, method: str, path: str, **kw) -> dict[str, Any]:
        try:
            resp = self._http.request(method, path, **kw)
        except httpx.TimeoutException as e:
            raise ApiError(
                "Le service des séances ne répond pas. Réessayez dans quelques minutes.",
                detail=repr(e),
            ) from e
        except httpx.TransportError as e:
            raise ApiError(
                "Pas de connexion Internet. Vérifiez le Wi-Fi ou le câble réseau, puis réessayez.",
                detail=repr(e),
            ) from e
        self._read_quota(resp)
        if resp.status_code in (401, 403):
            raise ApiError(
                "La clé d'API est refusée. Vérifiez-la dans les Paramètres.",
                detail=resp.text[:500],
                retryable=False,
            )
        if resp.status_code == 429:
            raise ApiError(
                "Le nombre de recherches autorisées cette semaine est atteint. "
                "Il sera renouvelé lundi.",
                detail=resp.text[:500],
                retryable=False,
            )
        if resp.status_code >= 400:
            raise ApiError(
                "Le service des séances a renvoyé une erreur. Réessayez plus tard.",
                detail=f"HTTP {resp.status_code}: {resp.text[:500]}",
            )
        return resp.json()

    def _read_quota(self, resp: httpx.Response) -> None:
        for attr, header in (("limit", "X-Weekly-Quota-Limit"), ("remaining", "X-Weekly-Quota-Remaining")):
            v = resp.headers.get(header)
            if v and v.isdigit():
                setattr(self.quota, attr, int(v))

    # -- cache --
    def _cache_path(self, key: str) -> Path | None:
        if not self.cache_dir:
            return None
        h = hashlib.sha1(key.encode()).hexdigest()[:20]
        return self.cache_dir / f"{h}.json"

    def _cached(self, key: str) -> Any | None:
        p = self._cache_path(key)
        if p and p.exists() and _time.time() - p.stat().st_mtime < CACHE_TTL_SECONDS:
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return None
        return None

    def _store(self, key: str, data: Any) -> None:
        p = self._cache_path(key)
        if p:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    # -- haut niveau --
    def check_key(self) -> Quota:
        """Vérifie la clé avec une requête légère et renvoie le quota."""
        self._request("GET", "/v1/cinemas", params={"limit": 1, "country": "FR"})
        return self.quota

    def search_cinemas(self, query: str, country: str = "FR", limit: int = 20) -> list[ApiCinema]:
        """Cinémas dont le nom contient ``query``, puis ceux de la ville ``query``.

        Certains cinémas sont enregistrés sous un nom court (ex. « Pathe » à
        Massy) : la recherche par ville les retrouve.
        """
        found: dict[str, ApiCinema] = {}
        for body in ({"q": query, "country": country, "limit": limit},
                     {"city": query.strip().title(), "country": country, "limit": limit}):
            try:
                data = self._request("POST", "/v1/cinemas/search", json=body)
            except ApiError as e:
                if not found and not e.retryable:
                    raise
                continue
            for c in data.get("data", []):
                found.setdefault(c["id"], ApiCinema.from_api(c))
        return list(found.values())

    def week_showtimes(
        self, cinema_id: str, week_start: date, *, force: bool = False
    ) -> list[ApiShowtime]:
        """Toutes les séances Dolby Cinema d'un cinéma, du mercredi au mardi.

        La fenêtre va jusqu'au mercredi suivant 04:00 pour inclure les séances
        de nuit du mardi.
        """
        frm = f"{week_start:%Y-%m-%d}T04:00"
        to = f"{week_start + timedelta(days=7):%Y-%m-%d}T04:00"
        cache_key = f"showtimes|{cinema_id}|{frm}|{to}"
        rows = None if force else self._cached(cache_key)
        if rows is None:
            rows = []
            body: dict[str, Any] = {
                "cinemaId": cinema_id, "from": frm, "to": to,
                "include": ["movie"], "limit": 1000,
            }
            while True:
                data = self._request("POST", "/v1/showtimes/search", json=body)
                rows.extend(data.get("data", []))
                nxt = (data.get("meta") or {}).get("nextCursor")
                if not nxt:
                    break
                body = {**body, "cursor": nxt}
            self._store(cache_key, rows)
        out = []
        for s in rows:
            if s.get("format") != DOLBY:
                continue
            out.append(
                ApiShowtime(
                    starts_at=datetime.fromisoformat(s["startsAt"]),
                    format=s["format"],
                    movie=s.get("movie") or {},
                    movie_id=s.get("movieId") or (s.get("movie") or {}).get("id", ""),
                )
            )
        return out


def film_key(movie: dict[str, Any], movie_id: str) -> str:
    tmdb = movie.get("tmdbId")
    return f"tmdb:{tmdb}" if tmdb else f"movie:{movie_id}"

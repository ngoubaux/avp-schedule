"""Client de l'API Cinéma (https://api-cinema.com), réduit à nos besoins.

* séances Dolby Cinema de plusieurs cinémas en un appel (forfait Pro : filtres
  ``format`` et liste de ``cinemaId``), sinon un cinéma à la fois avec tri local ;
* repérage par la salle Dolby quand le cinéma ne publie pas le format ;
* cache local et synchronisation incrémentale (``updatedSince``) pour ne jamais
  dépenser le quota hebdomadaire inutilement ;
* erreurs traduites en messages lisibles par une personne non technique.
"""

from __future__ import annotations

import hashlib
import json
import os
import time as _time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx

from .. import net
from ..i18n import tr

BASE_URL = "https://api.api-cinema.com"
KEYRING_SERVICE = "AVP Schedule"
KEYRING_USER = "api-cinema"
ENV_KEY = "AVP_API_CINEMA_KEY"
DOLBY = "DOLBY"
CACHE_TTL_SECONDS = 24 * 3600  # au-delà : relecture complète
FRESH_SECONDS = 30 * 60  # en deçà : cache utilisé tel quel, aucune requête
MAX_CINEMAS_PER_CALL = 50
# Coût observé d'une semaine complète pour un multiplexe avec l'offre gratuite
# (pages de 50 séances) : environ 9 requêtes.
REQUESTS_PER_CINEMA_FREE = 9


class ApiError(Exception):
    """Erreur avec un message destiné à l'utilisateur final."""

    def __init__(self, message: str, *, detail: str = "", retryable: bool = True,
                 status: int | None = None, kind: str | None = None):
        super().__init__(message)
        self.message = message
        self.kind = kind  # « network » (certificat, proxy) ou « key » (clé refusée), pour l'accueil
        self.detail = detail
        self.retryable = retryable
        self.status = status

    @property
    def plan_required(self) -> bool:
        """Fonction réservée à un forfait supérieur (filtres Pro)."""
        return self.status == 403 and "plan_required" in self.detail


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
    room: str | None = None
    id: str = ""
    cinema_id: str = ""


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
                tr("Aucune clé d'API n'est enregistrée. Ouvrez les Paramètres pour la saisir."),
                retryable=False,
            )
        self.cache_dir = cache_dir
        self.quota = Quota()
        self.requests = 0  # requêtes envoyées par ce client (affichées à l'utilisateur)
        self.pro: bool | None = None  # filtres Pro disponibles ? (découvert au premier appel)
        # Séances Dolby écartées car dans une salle non retenue : {cinéma: {salle: nombre}}.
        self.ignored_rooms: dict[str, dict[str, int]] = {}
        self._http = net.client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
            timeout=timeout,
            transport=transport,
        )

    def close(self) -> None:
        self._http.close()

    # -- bas niveau --
    def _request(self, method: str, path: str, **kw) -> dict[str, Any]:
        self.requests += 1
        try:
            resp = self._http.request(method, path, **kw)
        except httpx.TimeoutException as e:
            raise ApiError(
                tr("Le service des séances ne répond pas. Réessayez dans quelques minutes."),
                detail=repr(e),
            ) from e
        except httpx.TransportError as e:
            if net.is_certificate_error(e):
                raise ApiError(tr(net.CERTIFICATE_MESSAGE), detail=repr(e), retryable=False,
                               kind="network") from e
            raise ApiError(
                tr("Pas de connexion Internet. Vérifiez le Wi-Fi ou le câble réseau, puis réessayez."),
                detail=repr(e),
            ) from e
        self._read_quota(resp)
        if resp.status_code >= 400 and net.is_proxy_block_page(resp):
            raise ApiError(net.proxy_block_message(resp), detail=resp.text[:800], retryable=False,
                           status=resp.status_code, kind="network")
        if resp.status_code == 403 and "plan_required" in resp.text:
            raise ApiError(
                tr("Cette fonction demande un forfait supérieur du service des séances."),
                detail=resp.text[:500], retryable=False, status=403,
            )
        if resp.status_code in (401, 403):
            raise ApiError(
                tr("La clé d'API est refusée. Vérifiez-la dans les Paramètres."),
                detail=resp.text[:500],
                retryable=False,
                status=resp.status_code,
                kind="key",
            )
        if resp.status_code == 429:
            raise ApiError(
                tr("Le nombre de recherches autorisées cette semaine est atteint. Il sera renouvelé lundi."),
                detail=resp.text[:500],
                retryable=False,
            )
        if resp.status_code >= 400:
            raise ApiError(
                tr("Le service des séances a renvoyé une erreur. Réessayez plus tard."),
                detail=f"HTTP {resp.status_code}: {resp.text[:500]}",
            )
        return resp.json()

    def _read_quota(self, resp: httpx.Response) -> None:
        for attr, header in (("limit", "X-Weekly-Quota-Limit"), ("remaining", "X-Weekly-Quota-Remaining")):
            v = resp.headers.get(header)
            if v and v.isdigit():
                setattr(self.quota, attr, int(v))

    # -- haut niveau --
    def check_key(self) -> Quota:
        """Vérifie la clé avec une requête légère et renvoie le quota."""
        self._request("GET", "/v1/cinemas", params={"limit": 1, "country": "FR"})
        return self.quota

    def search_cinemas(self, query: str, country: str = "FR", limit: int = 20) -> list[ApiCinema]:
        """Cinémas dont le nom ou la commune contient les mots de ``query`` (sans accents)."""
        data = self._request("POST", "/v1/cinemas/search",
                             json={"q": query, "country": country, "limit": limit})
        return [ApiCinema.from_api(c) for c in data.get("data", [])]

    def search_movies(self, query: str, limit: int = 100) -> list[dict]:
        """Lignes de films dont le titre contient ``query`` (tous pays : une ligne par cinéma ou chaîne)."""
        data = self._request("GET", "/v1/movies", params={"q": query, "limit": limit})
        return list(data.get("data") or [])

    def english_movie(self, tmdb_id: int) -> dict | None:
        """Fiche anglaise d'un film (titre, résumé, affiche), via sa ligne américaine ou britannique.

        Le service renvoie une ligne de film par pays, dans la langue du pays : un film
        programmé en France a aussi, le plus souvent, une ligne aux États-Unis.
        """
        for country in ("US", "GB", "AU"):
            data = self._request("GET", "/v1/movies",
                                 params={"tmdb_id": tmdb_id, "country": country, "limit": 1})
            rows = data.get("data") or []
            if rows:
                return rows[0]
        return None

    def cinema_rooms(self, cinema_id: str, day: date) -> list[tuple[str, str, int]]:
        """Salles d'un cinéma sur une journée : (salle, format, nombre de séances).

        Sert à repérer la salle Dolby Cinema d'un site (une seule requête).
        """
        rows, _ = self._paginate({"cinemaId": cinema_id, "from": f"{day:%Y-%m-%d}T04:00",
                                  "to": f"{day + timedelta(days=1):%Y-%m-%d}T04:00",
                                  "include": [], "limit": 1000})
        count: dict[tuple[str, str], int] = {}
        for r in rows:
            if r.get("room"):
                k = (r["room"], r.get("format") or "")
                count[k] = count.get(k, 0) + 1
        return sorted(((room, fmt, n) for (room, fmt), n in count.items()),
                      key=lambda x: (x[1] != DOLBY, x[0]))

    def _paginate(self, body: dict[str, Any]) -> tuple[list[dict], str | None]:
        rows: list[dict] = []
        synced = None
        while True:
            data = self._request("POST", "/v1/showtimes/search", json=body)
            meta = data.get("meta") or {}
            synced = synced or meta.get("syncedAt")
            rows.extend(data.get("data", []))
            nxt = meta.get("nextCursor")
            if not nxt:
                return rows, synced
            body = {**body, "cursor": nxt}

    def dolby_week(
        self,
        targets: list[DolbyTarget],
        week_start: date,
        *,
        force: bool = False,
        progress: Callable[[str], None] | None = None,
    ) -> dict[str, list[ApiShowtime] | ApiError]:
        """Séances Dolby Cinema de plusieurs cinémas pour une semaine (7 jours).

        Économie de requêtes, du plus au moins économe :

        1. cache local récent (moins de 30 min) : aucune requête ;
        2. cache plus ancien (moins de 24 h) : synchronisation incrémentale
           (``updatedSince``) — seulement ce qui a changé ;
        3. sinon : lecture groupée (50 cinémas par appel, filtre ``format=DOLBY``
           pour les cinémas repérés par format) ;
        4. si le forfait ne permet pas ces filtres : lecture cinéma par cinéma,
           tri côté application.

        Renvoie, pour chaque cinéma, ses séances Dolby, ou l'erreur rencontrée.
        """
        frm = f"{week_start:%Y-%m-%d}T04:00"
        to = f"{week_start + timedelta(days=7):%Y-%m-%d}T04:00"
        cache = ShowtimeCache(self.cache_dir, frm, to)
        results: dict[str, list[ApiShowtime] | ApiError] = {}
        now = _time.time()

        for by_room in (False, True):
            group = [t for t in targets if t.by_room == by_room]
            fresh, incremental, full = [], [], []
            for t in group:
                entry = cache.get(t)
                age = now - entry["fetched_at"] if entry else None
                if entry and not force and age < FRESH_SECONDS:
                    fresh.append(t)
                elif entry and not force and age < CACHE_TTL_SECONDS and entry.get("synced_at"):
                    incremental.append(t)
                else:
                    full.append(t)
            if progress and (incremental or full):
                progress(tr("{v} cinéma(s) à interroger", v=len(incremental) + len(full)))

            for batch in _chunks(incremental, MAX_CINEMAS_PER_CALL):
                if self.pro is False:
                    full.extend(batch)
                    continue
                since = min(cache.get(t)["synced_at"] for t in batch)
                try:
                    rows, synced = self._paginate(self._body(batch, frm, to, by_room, since=since))
                except ApiError as e:
                    if e.plan_required:
                        self.pro = False
                        full.extend(batch)
                        continue
                    _fail(results, batch, e)
                    continue
                self.pro = True
                for t in batch:
                    entry = cache.get(t)
                    for r in rows:
                        if r.get("cinemaId") == t.cinema_id:
                            if r.get("removedAt") or not t.keeps(r):
                                entry["rows"].pop(r["id"], None)
                            else:
                                entry["rows"][r["id"]] = r
                    cache.put(t, entry["rows"], synced or entry["synced_at"])

            for batch in _chunks(full, MAX_CINEMAS_PER_CALL):
                if self.pro is not False:
                    try:
                        rows, synced = self._paginate(self._body(batch, frm, to, by_room))
                        self.pro = True
                        for t in batch:
                            mine = {r["id"]: r for r in rows if r.get("cinemaId") == t.cinema_id and t.keeps(r)}
                            cache.put(t, mine, synced)
                        continue
                    except ApiError as e:
                        if not e.plan_required:
                            _fail(results, batch, e)
                            continue
                        self.pro = False
                # Forfait sans filtres : un cinéma à la fois, tri côté application.
                for t in batch:
                    try:
                        rows, synced = self._paginate({"cinemaId": t.cinema_id, "from": frm, "to": to,
                                                       "include": ["movie"], "limit": 1000})
                    except ApiError as e:
                        _fail(results, [t], e)
                        continue
                    cache.put(t, {r["id"]: r for r in rows if t.keeps(r)}, synced)

            for t in group:
                if t.cinema_id in results:
                    continue
                entry = cache.get(t)
                rows = list(entry["rows"].values()) if entry else []
                # Sélection des salles à la lecture : changer de salle ne coûte aucune requête.
                kept = [r for r in rows if t.selects(r)]
                ignored: dict[str, int] = {}
                for r in rows:
                    if not t.selects(r) and r.get("format") == DOLBY:
                        room = r.get("room") or tr("salle inconnue")
                        ignored[room] = ignored.get(room, 0) + 1
                self.ignored_rooms[t.cinema_id] = ignored
                results[t.cinema_id] = sorted((_to_showtime(r) for r in kept), key=lambda s: s.starts_at)
        return results

    def _body(self, batch: list[DolbyTarget], frm: str, to: str, by_room: bool,
              since: str | None = None) -> dict[str, Any]:
        ids = [t.cinema_id for t in batch]
        body: dict[str, Any] = {"cinemaId": ids if len(ids) > 1 else ids[0], "from": frm, "to": to,
                                "include": ["movie"], "limit": 1000}
        if not by_room:
            body["format"] = [DOLBY]
        if since:
            body["updatedSince"] = since
        return body

    # Compatibilité : un seul cinéma, repéré par le format.
    def week_showtimes(self, cinema_id: str, week_start: date, *, force: bool = False) -> list[ApiShowtime]:
        res = self.dolby_week([DolbyTarget(cinema_id)], week_start, force=force)[cinema_id]
        if isinstance(res, ApiError):
            raise res
        return res


def _chunks(items: list, n: int):
    for i in range(0, len(items), n):
        yield items[i:i + n]


def _fail(results: dict, batch: list, err: ApiError) -> None:
    if not err.retryable:
        raise err  # clé refusée, quota atteint : inutile de continuer
    for t in batch:
        results[t.cinema_id] = err


def _to_showtime(r: dict) -> ApiShowtime:
    movie = r.get("movie") or {}
    return ApiShowtime(
        starts_at=datetime.fromisoformat(r["startsAt"]),
        format=r.get("format") or "",
        movie=movie,
        movie_id=r.get("movieId") or movie.get("id", ""),
        room=r.get("room"),
        id=r.get("id", ""),
        cinema_id=r.get("cinemaId", ""),
    )


def normalize_room(room: str | None) -> str:
    return " ".join((room or "").casefold().split())


@dataclass(frozen=True)
class DolbyTarget:
    """Un cinéma à interroger, et comment y repérer les séances Dolby Cinema.

    ``rooms`` : salles retenues. Un cinéma peut avoir une salle Dolby Cinema,
    des salles Dolby Vision et des salles Atmos ; seules les salles cochées
    remontent. Sans salle choisie, toutes les séances au format Dolby remontent.
    """

    cinema_id: str
    rooms: tuple[str, ...] = ()  # salles retenues
    by_room: bool = False  # le cinéma ne publie pas le format : repérage par la salle seule

    def keeps(self, row: dict) -> bool:
        """Ce que le cache garde (avant le choix des salles)."""
        if row.get("removedAt"):
            return False
        return self.by_room or row.get("format") == DOLBY

    def selects(self, row: dict) -> bool:
        """Séance retenue pour le mur : bon format et salle cochée."""
        if not self.keeps(row):
            return False
        wanted = {normalize_room(r) for r in self.rooms}
        if self.by_room:
            return normalize_room(row.get("room")) in wanted
        if not wanted or not row.get("room"):
            return True  # aucune salle choisie, ou salle non publiée (ex. AMC)
        return normalize_room(row.get("room")) in wanted


class ShowtimeCache:
    """Cache local des séances Dolby, par cinéma et par semaine.

    Chaque entrée garde les séances (par identifiant), la date de dernière
    lecture et le ``syncedAt`` du service, pour la synchronisation incrémentale.
    """

    def __init__(self, folder: Path | None, frm: str, to: str):
        self.folder = folder
        self.frm, self.to = frm, to
        self._mem: dict[str, dict] = {}

    def _path(self, t: DolbyTarget) -> Path | None:
        if not self.folder:
            return None
        key = f"v3|{t.cinema_id}|{self.frm}|{self.to}|{'all' if t.by_room else 'dolby'}"
        return self.folder / f"st-{hashlib.sha1(key.encode()).hexdigest()[:20]}.json"

    def get(self, t: DolbyTarget) -> dict | None:
        p = self._path(t)
        if p is None:
            return self._mem.get(t.cinema_id)
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return None
        return None

    def put(self, t: DolbyTarget, rows: dict[str, dict], synced_at: str | None) -> None:
        entry = {"rows": rows, "synced_at": synced_at, "fetched_at": _time.time()}
        p = self._path(t)
        if p is None:
            self._mem[t.cinema_id] = entry
            return
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(entry, ensure_ascii=False), encoding="utf-8")
        tmp.replace(p)


def clear_cache(folder: Path) -> int:
    """Vide le cache des séances ; renvoie le nombre de fichiers supprimés."""
    n = 0
    for p in folder.glob("*.json"):
        p.unlink(missing_ok=True)
        n += 1
    return n


def film_key(movie: dict[str, Any], movie_id: str) -> str:
    tmdb = movie.get("tmdbId")
    return f"tmdb:{tmdb}" if tmdb else f"movie:{movie_id}"

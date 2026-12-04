"""Affiches des films, gardées sur le disque (dossier de cache de l'application).

Les affiches viennent des sites des cinémas ou de leurs hébergeurs d'images (Pathé, mk2,
TMDB…). Certains refusent les programmes qui ne se présentent pas comme un navigateur, et un
proxy d'entreprise peut renvoyer une page HTML à la place de l'image : on se présente donc comme
un navigateur, on ne garde que de vraies images, et on retient la raison d'un échec pour
l'expliquer à l'écran.
"""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from . import net
from .config.settings import cache_dir

log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/124.0 Safari/537.36 AVP-Schedule"),
    # Pas d'AVIF : l'interface sait afficher JPEG, PNG, GIF et WebP.
    "Accept": "image/webp,image/jpeg,image/png,image/gif;q=0.9,*/*;q=0.5",
}

# Dernières raisons d'échec, par adresse (affichées dans l'écran Films).
failures: dict[str, str] = {}


def is_image(data: bytes | None) -> bool:
    """Vraie image (JPEG, PNG, GIF, WebP), et non une page d'erreur ou de proxy."""
    if not data or len(data) < 64:
        return False
    return (data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n" or data[:4] == b"GIF8"
            or (data[:4] == b"RIFF" and data[8:12] == b"WEBP"))


def _path(url: str) -> Path:
    folder = cache_dir() / "posters"
    folder.mkdir(parents=True, exist_ok=True)
    ext = ".png" if url.lower().endswith(".png") else ".jpg"
    return folder / (hashlib.sha1(url.encode()).hexdigest()[:24] + ext)


def cached(url: str | None) -> bytes | None:
    """Affiche déjà téléchargée, sans requête (un fichier abîmé est oublié)."""
    if not url:
        return None
    p = _path(url)
    if not p.exists():
        return None
    data = p.read_bytes()
    if is_image(data):
        return data
    p.unlink(missing_ok=True)  # ancienne version : page d'erreur gardée par erreur
    return None


def _reason(resp: httpx.Response | None, err: Exception | None) -> str:
    if err is not None:
        if net.is_certificate_error(err):
            return "certificate"
        return "network"
    assert resp is not None
    if resp.status_code >= 400 and net.is_proxy_block_page(resp):
        return "proxy"
    if resp.status_code in (401, 403):
        return "refused"
    if resp.status_code == 404:
        return "missing"
    if resp.status_code >= 400:
        return f"http {resp.status_code}"
    ctype = resp.headers.get("content-type", "")
    if "html" in ctype:
        return "proxy"  # page à la place de l'image (souvent un filtrage d'entreprise)
    if "avif" in ctype:
        return "format"
    return "not image"


def fetch_many(urls, timeout: float = 8.0, alternates: dict[str, list[str]] | None = None) -> dict[str, bytes]:
    """Télécharge les affiches manquantes (au mieux : une absence n'empêche rien).

    ``alternates`` : pour une adresse, d'autres affiches du même film à essayer si elle échoue
    (ex. celle de la fiche anglaise). L'image trouvée est rangée sous l'adresse demandée.
    """
    out: dict[str, bytes] = {}
    todo = []
    for url in {u for u in urls if u}:
        data = cached(url)
        if data:
            out[url] = data
        else:
            todo.append(url)
    if not todo:
        return out
    _download(todo, out, timeout)
    for url in todo:
        if url in out:
            continue
        for alt in (alternates or {}).get(url, []):
            if not alt or alt == url:
                continue
            got = fetch_many([alt], timeout=timeout)
            if alt in got:
                _path(url).write_bytes(got[alt])
                out[url] = got[alt]
                failures.pop(url, None)
                break
    return out


def _download(todo: list[str], out: dict[str, bytes], timeout: float) -> None:
    with net.client(timeout=timeout, follow_redirects=True, headers=HEADERS) as http:
        for url in todo:
            parts = urlsplit(url)
            resp, err = None, None
            try:
                resp = http.get(url, headers={"Referer": f"{parts.scheme}://{parts.netloc}/"})
            except httpx.HTTPError as e:
                err = e
            if resp is not None and resp.status_code == 200 and is_image(resp.content):
                _path(url).write_bytes(resp.content)
                out[url] = resp.content
                failures.pop(url, None)
                continue
            failures[url] = _reason(resp, err)
            log.warning("Affiche indisponible (%s) %s %s", failures[url], url,
                        err or f"HTTP {resp.status_code} {resp.headers.get('content-type', '')}")


def alternates_of(items) -> dict[str, list[str]]:
    """{affiche principale: [autres affiches]} pour des films (FilmInfo, FilmEntry, FilmSummary)."""
    out: dict[str, list[str]] = {}
    for it in items:
        main, alt = getattr(it, "poster_url", None), getattr(it, "poster_alt", None)
        if main and alt and alt != main:
            out[main] = [alt]
    return out


def best_url(item) -> str | None:
    """Adresse sous laquelle l'affiche d'un film est rangée (principale, sinon l'autre)."""
    return getattr(item, "poster_url", None) or getattr(item, "poster_alt", None)


def failure_summary() -> str | None:
    """Raison principale des échecs récents (« proxy », « certificate », « refused »…)."""
    if not failures:
        return None
    reasons = list(failures.values())
    return max(set(reasons), key=reasons.count)

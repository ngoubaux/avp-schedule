"""Affiches des films, gardées sur le disque (dossier de cache de l'application)."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

import httpx

from . import net
from .config.settings import cache_dir

log = logging.getLogger(__name__)


def _path(url: str) -> Path:
    folder = cache_dir() / "posters"
    folder.mkdir(parents=True, exist_ok=True)
    ext = ".png" if url.lower().endswith(".png") else ".jpg"
    return folder / (hashlib.sha1(url.encode()).hexdigest()[:24] + ext)


def cached(url: str | None) -> bytes | None:
    """Affiche déjà téléchargée, sans requête."""
    if not url:
        return None
    p = _path(url)
    return p.read_bytes() if p.exists() else None


def fetch_many(urls, timeout: float = 8.0) -> dict[str, bytes]:
    """Télécharge les affiches manquantes (au mieux : une absence n'empêche rien)."""
    out: dict[str, bytes] = {}
    todo = []
    for url in {u for u in urls if u}:
        data = cached(url)
        if data:
            out[url] = data
        else:
            todo.append(url)
    if todo:
        with net.client(timeout=timeout, follow_redirects=True) as http:
            for url in todo:
                try:
                    r = http.get(url)
                except httpx.HTTPError as e:
                    log.info("Affiche indisponible %s : %s", url, e)
                    continue
                if r.status_code == 200 and r.content:
                    _path(url).write_bytes(r.content)
                    out[url] = r.content
    return out

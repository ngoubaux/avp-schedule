"""Vérification de mise à jour : la dernière release publiée sur GitHub.

Une seule requête, anonyme, au démarrage ; aucune donnée de l'utilisateur
n'est envoyée. Le remplacement de l'application reste manuel (voir le guide).
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass

import httpx

from . import __version__, net

REPO = "ngoubaux/avp-schedule"
LATEST_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_URL = f"https://api.github.com/repos/{REPO}/releases?per_page=20"
RELEASES_PAGE = f"https://github.com/{REPO}/releases/latest"
ENV_DISABLE = "AVP_SCHEDULE_NO_UPDATE_CHECK"


@dataclass
class UpdateInfo:
    version: str  # « 0.2.0 »
    page_url: str  # page de la release (notes de version)
    download_url: str  # fichier pour ce système, ou la page si introuvable
    notes: str = ""


def parse_version(text: str) -> tuple[int, ...]:
    """« v0.2.0 » → (0, 2, 0) ; une version illisible vaut (0,)."""
    m = re.search(r"(\d+(?:\.\d+)*)", text or "")
    return tuple(int(x) for x in m.group(1).split(".")) if m else (0,)


def is_newer(candidate: str, current: str = __version__) -> bool:
    return parse_version(candidate) > parse_version(current)


def _asset_for_platform(assets: list[dict], platform: str = sys.platform) -> str | None:
    want = ".dmg" if platform == "darwin" else ("windows" if platform.startswith("win") else None)
    if want is None:
        return None
    for a in assets:
        name = (a.get("name") or "").lower()
        if want in name:
            return a.get("browser_download_url")
    return None


def _skipped_notes(http: httpx.Client, latest: str, current: str) -> list[str]:
    """Nouveautés des versions intermédiaires (entre la version installée et la dernière),
    de la plus récente à la plus ancienne : au mieux, une liste vide si GitHub ne répond pas."""
    try:
        resp = http.get(RELEASES_URL)
        rows = resp.json() if resp.status_code == 200 else []
    except (httpx.HTTPError, ValueError):
        return []
    if not isinstance(rows, list):
        return []
    found = [r for r in rows if isinstance(r, dict) and not r.get("draft") and not r.get("prerelease")
             and is_newer(r.get("tag_name") or "", current)
             and parse_version(r.get("tag_name") or "") < parse_version(latest)]
    found.sort(key=lambda r: parse_version(r.get("tag_name") or ""), reverse=True)
    return [(r.get("body") or "").strip() or f"## {r.get('tag_name')}" for r in found]


def check_for_update(
    current: str = __version__,
    *,
    transport: httpx.BaseTransport | None = None,
    platform: str = sys.platform,
    timeout: float = 8.0,
) -> UpdateInfo | None:
    """Renvoie la nouvelle version disponible, ou ``None`` (à jour, hors ligne, désactivé)."""
    if os.environ.get(ENV_DISABLE):
        return None
    try:
        with net.client(timeout=timeout, transport=transport, follow_redirects=True,
                          headers={"Accept": "application/vnd.github+json",
                                   "User-Agent": f"AVP-Schedule/{current}"}) as http:
            resp = http.get(LATEST_URL)
            if resp.status_code != 200:
                return None
            data = resp.json()
            if data.get("draft") or data.get("prerelease"):
                return None
            tag = data.get("tag_name") or ""
            if not is_newer(tag, current):
                return None
            skipped = _skipped_notes(http, tag, current)
    except (httpx.HTTPError, ValueError, AttributeError):
        return None
    page = data.get("html_url") or RELEASES_PAGE
    return UpdateInfo(
        version=".".join(str(x) for x in parse_version(tag)),
        page_url=page,
        download_url=_asset_for_platform(data.get("assets") or [], platform) or page,
        notes="\n\n---\n\n".join(n for n in [(data.get("body") or "").strip(), *skipped] if n)[:12000],
    )

"""Connexions HTTPS de l'application.

Les certificats sont vérifiés avec le **magasin du système** (Windows, trousseau
macOS), comme le fait le navigateur, grâce à ``truststore``. Sur un réseau
d'entreprise, un proxy de sécurité présente souvent un certificat signé par une
autorité interne, connue de Windows mais pas de la liste intégrée à Python :
sans cela, les requêtes échouent avec « CERTIFICATE_VERIFY_FAILED ».
La vérification reste toujours active.
"""

from __future__ import annotations

import logging
import ssl
from functools import lru_cache

import httpx
from .i18n import tr

log = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def ssl_context() -> ssl.SSLContext | bool:
    """Contexte TLS appuyé sur le magasin de certificats du système, sinon celui par défaut."""
    try:
        import truststore

        return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except Exception:  # noqa: BLE001 — système sans magasin lisible : liste intégrée
        log.warning("Magasin de certificats du système indisponible ; liste intégrée utilisée")
        return True


def client(**kwargs) -> httpx.Client:
    """``httpx.Client`` avec la bonne vérification des certificats."""
    if kwargs.get("transport") is None:
        kwargs.setdefault("verify", ssl_context())
    return httpx.Client(**kwargs)


def is_certificate_error(err: BaseException) -> bool:
    """Échec de vérification du certificat (souvent un proxy d'entreprise)."""
    seen = set()
    while err is not None and id(err) not in seen:
        seen.add(id(err))
        if isinstance(err, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(err):
            return True
        err = err.__cause__ or err.__context__
    return False


CERTIFICATE_MESSAGE = (
    "La connexion sécurisée au service des séances a été refusée : le certificat présenté n'est "
    "pas reconnu. C'est souvent le réseau de l'entreprise (proxy de sécurité) qui s'interpose. "
    "Essayez depuis un autre réseau, ou transmettez le rapport au support informatique en "
    "demandant d'autoriser api.api-cinema.com."
)


# Proxys de sécurité d'entreprise qui répondent à la place du service par une page HTML.
_PROXY_MARKERS = {
    "zscaler": "Zscaler",
    "netskope": "Netskope",
    "forcepoint": "Forcepoint",
    "bluecoat": "Blue Coat",
    "fortiguard": "FortiGuard",
    "paloalto": "Palo Alto",
    "umbrella": "Cisco Umbrella",
}


def proxy_name(resp: httpx.Response) -> str | None:
    """Nom du proxy d'entreprise qui a répondu à la place du service, s'il est reconnu."""
    sample = (resp.text[:4000] + " " + " ".join(resp.headers.values())).lower()
    for key, name in _PROXY_MARKERS.items():
        if key in sample.replace(" ", ""):
            return name
    return None


def is_proxy_block_page(resp: httpx.Response) -> bool:
    """Réponse d'erreur en HTML : un proxy a bloqué la requête (l'API répond toujours en JSON)."""
    ctype = resp.headers.get("content-type", "").lower()
    looks_html = "text/html" in ctype or resp.text.lstrip()[:200].lower().startswith(("<!doctype", "<html", "<!--"))
    return looks_html and "json" not in ctype


def proxy_block_message(resp: httpx.Response, host: str = "api.api-cinema.com") -> str:
    who = proxy_name(resp)
    by = tr("le filtre de sécurité de l'entreprise ({who})", who=who) if who else tr("le filtre de sécurité du réseau")
    return (
        tr("L'accès au service des séances est bloqué par {by}, pas par le service lui-même : votre clé n'est pas en cause. Demandez au support informatique d'autoriser le site « {host} » (et « api-cinema.com »). En attendant, l'application fonctionne depuis un autre réseau (domicile, partage de connexion).", by=by, host=host)
    )

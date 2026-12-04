"""Prénom de la personne connectée, déduit du compte Windows, macOS ou Linux.

Sert uniquement à l'accueil (« Bonjour Marie »). Rien n'est envoyé nulle part. En cas de
doute (compte sans nom complet, nom technique), on ne devine pas : l'accueil dit « Bonjour ».
"""

from __future__ import annotations

import getpass
import logging
import os
import re
import subprocess
import sys
from functools import lru_cache

log = logging.getLogger(__name__)


def first_name(full_name: str | None, login: str | None = None) -> str | None:
    """Prénom tiré d'un nom complet : « Marie Dupont », « DUPONT Marie », « Dupont, Marie »."""
    if not full_name:
        return None
    full = re.sub(r"\s*[\(\[].*?[\)\]]", "", full_name).strip()  # « (Externe) », « [Paris] »…
    full = full.split("@")[0].strip()
    if not full or (login and full.lower() == login.lower()):
        return None
    if "," in full:  # annuaire d'entreprise : « Nom, Prénom »
        words = full.split(",", 1)[1].split()
    else:
        words = full.split()
        # « DUPONT Marie » : le nom en majuscules vient d'abord
        if len(words) > 1 and words[0].isupper() and not words[1].isupper():
            words = words[1:]
    if not words:
        return None
    name = words[0].strip(".-_")
    if not re.fullmatch(r"[^\W\d_]+(?:-[^\W\d_]+)*", name) or len(name) < 2:
        return None  # nom technique (« admin01 », « user.name »…)
    if login and name.lower() == login.lower() and len(words) == 1:
        return None
    return name if not name.isupper() else name.capitalize()


def _windows_full_name() -> str | None:
    import ctypes

    # Nom d'affichage du compte (compte d'entreprise, ou compte Microsoft connecté).
    size = ctypes.c_ulong(0)
    secur32 = ctypes.windll.secur32
    secur32.GetUserNameExW(3, None, ctypes.byref(size))  # 3 = NameDisplay
    if size.value:
        buf = ctypes.create_unicode_buffer(size.value)
        if secur32.GetUserNameExW(3, buf, ctypes.byref(size)) and buf.value:
            return buf.value
    # Compte local : nom complet saisi dans les comptes d'utilisateurs.
    from ctypes import wintypes

    class USER_INFO_2(ctypes.Structure):  # noqa: N801 — structure Windows
        _fields_ = [("name", wintypes.LPWSTR), ("password", wintypes.LPWSTR),
                    ("password_age", wintypes.DWORD), ("priv", wintypes.DWORD),
                    ("home_dir", wintypes.LPWSTR), ("comment", wintypes.LPWSTR),
                    ("flags", wintypes.DWORD), ("script_path", wintypes.LPWSTR),
                    ("auth_flags", wintypes.DWORD), ("full_name", wintypes.LPWSTR)]

    netapi = ctypes.windll.netapi32
    ptr = ctypes.POINTER(USER_INFO_2)()
    if netapi.NetUserGetInfo(None, getpass.getuser(), 2, ctypes.byref(ptr)) == 0 and ptr:
        try:
            return ptr.contents.full_name
        finally:
            netapi.NetApiBufferFree(ptr)
    return None


def _mac_full_name() -> str | None:
    out = subprocess.run(["id", "-F"], capture_output=True, text=True, timeout=3)
    return out.stdout.strip() or None


def _unix_full_name() -> str | None:
    import pwd

    gecos = pwd.getpwuid(os.getuid()).pw_gecos
    return gecos.split(",")[0].strip() or None


@lru_cache(maxsize=1)
def system_first_name() -> str | None:
    """Prénom du compte connecté, ou None si on ne peut pas le deviner sans risque."""
    if os.environ.get("AVP_SCHEDULE_NO_SYSTEM_NAME"):
        return None
    try:
        login = getpass.getuser()
    except Exception:  # noqa: BLE001
        login = None
    try:
        if sys.platform == "win32":
            full = _windows_full_name()
        elif sys.platform == "darwin":
            full = _mac_full_name()
        else:
            full = _unix_full_name()
    except Exception:  # noqa: BLE001 — jamais bloquant
        log.info("Nom complet du compte indisponible", exc_info=True)
        return None
    return first_name(full, login)

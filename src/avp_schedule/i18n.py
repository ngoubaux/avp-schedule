"""Langue de l'interface : français ou anglais.

Les textes sont écrits en français dans le code et passent par ``tr()`` :

    tr("Créer la semaine {label}", label=...)

En anglais, ``tr`` renvoie la traduction du dictionnaire ``EN`` (même modèle,
mêmes champs ``{…}``). Un texte sans traduction reste en français : rien ne casse.

Le classeur Excel et le PDF à partager restent toujours en anglais (destinataires
anglophones) : seule l'interface change de langue.
"""

from __future__ import annotations

from .i18n_en import EN

LANGUAGES = {"fr": "Français", "en": "English"}
_lang = "fr"


def set_language(lang: str | None) -> str:
    global _lang
    _lang = lang if lang in LANGUAGES else system_language()
    return _lang


def language() -> str:
    return _lang


def is_english() -> bool:
    return _lang == "en"


def system_language() -> str:
    """Langue du système : français si le poste est en français, sinon anglais."""
    try:
        from PySide6.QtCore import QLocale

        name = QLocale.system().name()
    except Exception:  # noqa: BLE001
        import locale

        name = (locale.getlocale()[0] or "")
    return "fr" if name.lower().startswith("fr") else "en"


def tr(text: str, /, **values) -> str:
    """Texte dans la langue de l'interface, avec ses valeurs ``{nom}`` remplies."""
    out = EN.get(text, text) if _lang == "en" else text
    if values:
        try:
            return out.format(**values)
        except (KeyError, IndexError, ValueError):
            return text.format(**values)
    return out


def plural(n: int, singular: str, plural_form: str) -> str:
    """« 1 cinéma » / « 2 cinémas » (formes déjà traduites)."""
    return singular if n == 1 else plural_form

"""Prénom déduit du nom complet du compte de l'ordinateur."""

import pytest

from avp_schedule.config.settings import AppConfig
from avp_schedule.userinfo import first_name


@pytest.mark.parametrize("full, login, expected", [
    ("Marie Dupont", "mdupont", "Marie"),
    ("Dupont, Marie", "mdupont", "Marie"),            # annuaire d'entreprise
    ("DUPONT Marie", "mdupont", "Marie"),             # nom en majuscules d'abord
    ("Jean-Luc Picard", "jlp", "Jean-Luc"),
    ("Élodie Martin (Externe)", "emartin", "Élodie"),
    ("MARIE", "mdupont", "Marie"),
    ("mdupont", "mdupont", None),                     # pas de nom complet
    ("admin01", "admin01", None),
    ("", "x", None),
    (None, "x", None),
    ("marie.dupont@exemple.fr", "md", None),
])
def test_first_name(full, login, expected):
    assert first_name(full, login) == expected


def test_display_name_choice(monkeypatch):
    import avp_schedule.userinfo as ui

    monkeypatch.setattr(ui, "system_first_name", lambda: "Marie")
    cfg = AppConfig()
    assert cfg.display_name() == "Marie"      # par défaut : le compte de l'ordinateur
    cfg.user_name = "Léa"
    assert cfg.display_name() == "Léa"        # prénom saisi
    cfg.user_name = ""
    assert cfg.display_name() == ""           # effacé : simple « Bonjour »

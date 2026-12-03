"""Liens des sites des cinémas : modification, propagation au réseau, règles."""

import pytest

from avp_schedule.config.settings import AppConfig, CinemaConfig, LinkRule, RegionConfig
from avp_schedule.domain.links import added_suffix, apply_rules, host, normalize_url, with_suffix

MASSY = "https://www.pathe.fr/cinemas/cinema-pathe-massy"
DOLBY = "/filters/tags-dolby"


def test_url_helpers():
    assert normalize_url(" pathe.fr/x ") == "https://pathe.fr/x"
    assert normalize_url("") is None
    assert host(MASSY) == "pathe.fr"
    assert added_suffix(MASSY, MASSY + DOLBY) == DOLBY
    assert added_suffix(MASSY + "/", MASSY + DOLBY) == DOLBY
    assert added_suffix(MASSY, "https://autre.fr/x") is None
    assert added_suffix(MASSY, MASSY + "/") is None
    assert with_suffix(MASSY + "/", DOLBY) == MASSY + DOLBY
    assert with_suffix(MASSY + DOLBY, DOLBY) == MASSY + DOLBY  # pas de doublon
    assert with_suffix("https://x.com/a", "?format=dolby") == "https://x.com/a?format=dolby"
    assert apply_rules("https://www.pathe.fr/cinemas/b", [LinkRule(host="pathe.fr", suffix=DOLBY)]) \
        == "https://www.pathe.fr/cinemas/b" + DOLBY


def _config():
    return AppConfig(regions=[
        RegionConfig(name="France", cinemas=[
            CinemaConfig(name="Pathe Massy", url=MASSY),
            CinemaConfig(name="Pathé Rennes", url="https://www.pathe.fr/cinemas/cinema-pathe-rennes"),
            CinemaConfig(name="Pathé Wilson", url="https://www.pathe.fr/cinemas/cinema-pathe-wilson" + DOLBY),
            CinemaConfig(name="CGR", url="https://www.cgrcinemas.fr/x"),
        ]),
        RegionConfig(name="Monde", cinemas=[
            CinemaConfig(name="Pathe Amsterdam", url="https://www.pathe.nl/bioscoop/demunt"),
            CinemaConfig(name="Pathe Lyon", url="https://www.pathe.fr/cinemas/cinema-pathe-vaise"),
        ]),
    ])


def test_set_url_proposes_same_site_only_and_rule_applies_later():
    cfg = _config()
    massy = cfg.find_cinema("pathe  massy")
    proposal = cfg.set_cinema_url(massy, MASSY + DOLBY)
    assert massy.url == MASSY + DOLBY
    h, suffix, others = proposal
    assert (h, suffix) == ("pathe.fr", DOLBY)
    # Wilson l'a déjà ; pathe.nl et CGR ne sont pas du même site.
    assert sorted(c.name for c in others) == ["Pathe Lyon", "Pathé Rennes"]
    assert cfg.add_link_rule(h, suffix, others) == 2
    assert cfg.find_cinema("Pathé Rennes").url.endswith(DOLBY)
    assert cfg.find_cinema("Pathe Amsterdam").url == "https://www.pathe.nl/bioscoop/demunt"
    # Un cinéma de ce site ajouté plus tard reçoit la règle.
    assert cfg.apply_link_rules("https://www.pathe.fr/cinemas/cinema-pathe-docks-76").endswith(DOLBY)
    # Changer d'adresse sans ajout en fin : pas de proposition.
    assert cfg.set_cinema_url(massy, "https://www.pathe.fr/autre") is None


def test_import_applies_link_rules(sample_path):
    from avp_schedule import service

    cfg = AppConfig(link_rules=[LinkRule(host="pathe.fr", suffix=DOLBY)])
    reg = cfg.current()
    service.import_cinemas(sample_path, reg, cfg.contents, cfg)
    pathe = [c for c in reg.cinemas if c.url and host(c.url) == "pathe.fr"]
    assert pathe and all(c.url.endswith(DOLBY) for c in pathe)


def test_planning_right_click_edit_updates_config(qtbot, minimal_workbook, monkeypatch):
    pytest.importorskip("PySide6")
    from avp_schedule.config.settings import FilmCatalog
    from avp_schedule.gui import links, planning
    from avp_schedule.gui.state import AppState

    cfg = AppConfig(regions=[RegionConfig(name="France", workbook=str(minimal_workbook), cinemas=[
        CinemaConfig(name="Cinéma Test", url="https://www.pathe.fr/cinemas/a"),
        CinemaConfig(name="Autre", url="https://www.pathe.fr/cinemas/b")])])
    page = planning.PlanningPage(AppState(cfg, FilmCatalog()))
    qtbot.addWidget(page)
    page.show_workbook()

    class FakeDialog:
        def __init__(self, parent, cinema):
            self.cinema = cinema

        def exec(self):
            return True

        def value(self):
            return self.cinema.url + DOLBY

    monkeypatch.setattr(links, "LinkDialog", FakeDialog)
    monkeypatch.setattr(links.QMessageBox, "question", staticmethod(lambda *a, **k: links.QMessageBox.Yes))
    monkeypatch.setattr(links.QMessageBox, "information", staticmethod(lambda *a, **k: None))
    page.timeline.edit_link.emit("Cinéma Test")
    assert cfg.find_cinema("Cinéma Test").url.endswith(DOLBY)
    assert cfg.find_cinema("Autre").url.endswith(DOLBY)  # propagé au réseau
    assert cfg.link_rules[0].suffix == DOLBY
    view = page.current_view()
    assert view.cinemas[0].url.endswith(DOLBY)  # le planning affiche le nouveau lien

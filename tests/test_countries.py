"""Plusieurs pays dans un même classeur : pays de chaque cinéma, deviné puis corrigeable."""

from avp_schedule.config.settings import CinemaConfig, RegionConfig, SectionConfig
from avp_schedule.domain import countries


def test_guess_from_website_or_name():
    assert countries.guess("Pathe Amsterdam De Munt", "https://www.pathe.nl/bioscoop/demunt") == "NL"
    assert countries.guess("Odeon West End", "https://www.odeon.co.uk/cinemas/london-west-end/") == "GB"
    assert countries.guess("AMC Empire 25", "https://www.amctheatres.com/movie-theatres/x") == "US"
    assert countries.guess("Cinescape Avenues", "https://www.cinescape.com.kw/") == "KW"
    assert countries.guess("muvi Mall of Dhahran", "https://www.muvicinemas.com/en") == "SA"
    assert countries.guess("Reel Dubai Mall", None) == "AE"  # pas de site : la ville du nom
    assert countries.guess("Cinéma Test", None) is None
    assert countries.section_country("USA") == "US" and countries.section_country("EMEA") is None
    assert countries.is_covered("US") and not countries.is_covered("NL")


def test_region_with_several_countries():
    amc = CinemaConfig(name="AMC Test")  # pays inconnu : celui de sa section « USA »
    pathe = CinemaConfig(name="Pathe Test", url="https://www.pathe.nl/x")
    odeon = CinemaConfig(name="Odeon Test", country="GB")
    kino = CinemaConfig(name="Kino Test")  # rien : pays par défaut de la région
    reg = RegionConfig(name="Europe", country="DE", sections=[
        SectionConfig(name="EMEA", cinemas=[pathe, odeon, kino]),
        SectionConfig(name="USA", country="US", cinemas=[amc]),
    ])
    assert [reg.country_of(c) for c in (amc, pathe, odeon, kino)] == ["US", "NL", "GB", "DE"]
    assert set(reg.countries()) == {"US", "NL", "GB", "DE"}
    pathe.country = "BE"  # correction à la main : elle prime sur le site
    assert reg.country_of(pathe) == "BE"


def test_cinema_week_uses_each_cinema_country():
    from datetime import date, datetime

    from avp_schedule import service
    from avp_schedule.api.client import ApiShowtime
    from avp_schedule.config.settings import AppConfig, FilmCatalog

    amc = CinemaConfig(name="AMC Test", api_id="u1")  # pays : celui de la section USA
    reg = RegionConfig(name="Europe", country="DE", week_start_day=3, sections=[
        SectionConfig(name="USA", country="US", cinemas=[amc])])
    movie = {"id": "m1", "title": "Film", "originalTitle": "Film", "originalLanguage": "en", "genres": []}

    def fetch(cinemas, week_start):
        return {amc.name: [ApiShowtime(datetime(2026, 11, 26, 19), "DOLBY", movie, "m1")]}

    fetch.batch, fetch.ignored = True, {}
    plan = service.build_week_plan(AppConfig(regions=[reg]), reg, FilmCatalog(), date(2026, 11, 26), fetch)
    assert plan.cinemas[0].unpublished_from == date(2026, 11, 27)  # semaine américaine : vendredi

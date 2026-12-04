"""Fiches des films saisis à la main : retrouvées d'après le titre, une seule fois."""

from avp_schedule.config.settings import FilmCatalog, FilmEntry, similar_titles
from avp_schedule.domain.content import title_key
from avp_schedule.service import films_to_look_up, find_film, lookup_films

HG = "The Hunger Games: Sunrise on the Reaping"
ROWS = {
    "hunger games sunrise on the reaping": [],  # faute dans le classeur : rien avec « in »
    "hunger games sunrise in the reaping": [],
    "hunger games sunrise": [
        {"title": "Die Tribute von Panem: Sunrise on the Reaping", "originalTitle": HG, "tmdbId": 7,
         "posterUrl": "https://kinotickets.express/p.jpg", "synopsis": "Deutsch"},
        {"title": HG, "originalTitle": HG, "tmdbId": 7, "posterUrl": "https://image.tmdb.org/t/p/w500/hg.jpg",
         "synopsis": "Return to Panem.", "year": 2026, "genres": ["Action"]},
        {"title": "BABY AND THE BIG SCREEN HUNGER GAMES SUNRISE ON THE REAPING", "tmdbId": None,
         "posterUrl": "https://example.com/x.jpg"},
    ],
    "black phone 2": [{"title": "The Black Phone", "tmdbId": 3, "posterUrl": "https://image.tmdb.org/bp.jpg"}],
    "chainsaw man": [{"title": "Chainsaw Man – Le Film : L'arc de Reze", "tmdbId": 9,
                      "posterUrl": "https://image.tmdb.org/cm.jpg"}],
}


class FakeClient:
    def __init__(self):
        self.queries = []

    def search_movies(self, q, limit=100):
        self.queries.append(q)
        return ROWS.get(q, [])


def test_similar_titles_tolerates_typos_not_sequels():
    assert similar_titles("hunger games sunrise in the reaping", "hunger games sunrise on the reaping")
    assert not similar_titles("black phone 2", "black phone")
    assert not similar_titles("wicked part 1", "wicked part 2")
    assert not similar_titles("hexed", "fixed")


def test_find_film_retries_with_fewer_words_and_prefers_english_tmdb_poster():
    c = FakeClient()
    e = find_film(c, "Hunger Games: Sunrise in the Reaping")
    assert c.queries == ["hunger games sunrise in the reaping", "hunger games sunrise"]
    assert e.tmdb_id == 7 and e.title_en == HG
    assert e.poster_url == "https://image.tmdb.org/t/p/w500/hg.jpg"
    assert e.poster_alt and e.synopsis == "Return to Panem."


def test_find_film_rejects_other_episode_and_accepts_longer_local_title():
    assert find_film(FakeClient(), "Black Phone 2") is None
    assert find_film(FakeClient(), "Chainsaw Man").tmdb_id == 9


def test_lookup_once_and_catalog_uses_it():
    cat = FilmCatalog()
    titles = ["Hunger Games: Sunrise in the Reaping", "Film Inconnu"]
    assert films_to_look_up(cat, titles) == titles
    c = FakeClient()
    assert lookup_films(c, cat, titles) == 1
    assert cat.entry_for_title("Hunger Games: Sunrise in the Reaping").tmdb_id == 7
    assert cat.entry_for_title("Film Inconnu") is None and cat.looked_up("Film Inconnu")
    assert films_to_look_up(cat, titles) == []  # plus de requête la fois suivante
    n = len(c.queries)
    lookup_films(c, cat, titles)
    assert len(c.queries) == n


def test_validated_film_matches_title_with_typo():
    cat = FilmCatalog()
    cat.remember("tmdb:7", FilmEntry(sheet_title=HG, content="Custom", tmdb_id=7, poster_url="u"))
    assert cat.entry_for_title("Hunger Games: Sunrise in the Reaping").content == "Custom"
    assert title_key(HG) == "hunger games sunrise on the reaping"


def test_films_page_lists_workbook_films(qtbot):
    from avp_schedule.config.settings import AppConfig
    from avp_schedule.gui.films_catalog import FilmsCatalogPage
    from avp_schedule.gui.state import AppState

    cat = FilmCatalog()
    cat.remember("tmdb:7", FilmEntry(sheet_title=HG, content="Custom", tmdb_id=7))
    cat.history[title_key("Hunger Games: Sunrise in the Reaping")] = "Custom"  # même film, faute
    cat.history_titles[title_key("Hunger Games: Sunrise in the Reaping")] = "Hunger Games: Sunrise in the Reaping"
    cat.history["ebenezer"] = "Rom Com"
    cat.history_titles["ebenezer"] = "Ebenezer"
    cat.lookups["ebenezer"] = FilmEntry(sheet_title="Ebenezer", content="", tmdb_id=5, poster_url="p")
    page = FilmsCatalogPage(AppState(AppConfig(), cat))
    qtbot.addWidget(page)
    page.on_enter()
    items = {i.title: i for i in page.items()}
    assert set(items) == {HG, "Ebenezer"}
    assert items["Ebenezer"].video == "Rom Com" and not items["Ebenezer"].validated
    assert items["Ebenezer"].info.tmdb_id == 5
    page._set_filter("sheet")
    assert [i.title for i in page.entries()] == ["Ebenezer"]
    page._set_video(items["Ebenezer"], "Custom")
    assert cat.history["ebenezer"] == "Custom"

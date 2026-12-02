from datetime import date, datetime, time

import httpx
import pytest

from avp_schedule.api.client import ApiCinemaClient, ApiError, ApiShowtime
from avp_schedule.config.settings import FilmCatalog, FilmEntry
from avp_schedule import service
from avp_schedule.excel import reader

WED = date(2026, 12, 2)

MOVIE_A = {
    "id": "m1", "title": "Le Grand Film", "originalTitle": "The Big Movie", "originalLanguage": "en",
    "genres": ["Action", "Thriller"], "tmdbId": 111, "year": 2026, "durationMin": 130,
}
MOVIE_B = {
    "id": "m2", "title": "Amour et rires", "originalTitle": "Amour et rires", "originalLanguage": "fr",
    "genres": ["Comédie"], "tmdbId": 222,
}


def _show(day, h, m, movie, fmt="DOLBY"):
    return {"id": f"s{day}{h}{m}", "cinemaId": "c1", "movieId": movie["id"],
            "startsAt": f"2026-12-{day:02d}T{h:02d}:{m:02d}:00", "format": fmt, "movie": movie}


def make_client(handler, tmp_path=None):
    return ApiCinemaClient("ac_live_test", transport=httpx.MockTransport(handler),
                           cache_dir=tmp_path)


def test_week_showtimes_filters_dolby_paginates_and_caches(tmp_path):
    calls = []

    def handler(req: httpx.Request):
        import json
        body = json.loads(req.content)
        calls.append(body)
        assert req.headers["Authorization"] == "Bearer ac_live_test"
        assert body["from"] == "2026-12-02T04:00" and body["to"] == "2026-12-09T04:00"
        if "cursor" not in body:
            return httpx.Response(200, json={"data": [_show(2, 14, 0, MOVIE_A), _show(2, 16, 0, MOVIE_A, "2D")],
                                             "meta": {"nextCursor": "p2", "syncedAt": "x"}},
                                  headers={"X-Weekly-Quota-Limit": "100", "X-Weekly-Quota-Remaining": "97"})
        return httpx.Response(200, json={"data": [_show(3, 20, 0, MOVIE_B)], "meta": {"nextCursor": None}})

    client = make_client(handler, tmp_path)
    shows = client.week_showtimes("c1", WED)
    assert [s.starts_at for s in shows] == [datetime(2026, 12, 2, 14), datetime(2026, 12, 3, 20)]
    assert client.quota.remaining == 97 and client.quota.limit == 100
    assert len(calls) == 2
    client.week_showtimes("c1", WED)  # depuis le cache
    assert len(calls) == 2
    client.week_showtimes("c1", WED, force=True)
    assert len(calls) == 4


@pytest.mark.parametrize("status,needle", [(401, "clé d'API"), (429, "lundi"), (500, "erreur")])
def test_http_errors_are_human(status, needle):
    client = make_client(lambda req: httpx.Response(status, text="nope"))
    with pytest.raises(ApiError) as e:
        client.week_showtimes("c1", WED)
    assert needle in e.value.message


def test_network_error_is_human():
    def handler(req):
        raise httpx.ConnectError("boom")

    with pytest.raises(ApiError, match="connexion Internet"):
        make_client(handler).week_showtimes("c1", WED)


def test_missing_key():
    with pytest.raises(ApiError, match="Paramètres"):
        ApiCinemaClient(None)


def _fake_fetch(cc, week_start):
    if cc.api_id == "c2":
        raise ApiError("Pas de connexion Internet.")
    raw = [_show(2, 14, 0, MOVIE_A), _show(2, 17, 0, MOVIE_B), _show(2, 20, 0, MOVIE_A),
           _show(3, 15, 0, MOVIE_A)]
    return [ApiShowtime(datetime.fromisoformat(s["startsAt"]), "DOLBY", s["movie"], s["movieId"]) for s in raw]


def test_build_week_plan_end_to_end(config, region, minimal_workbook):
    catalog = FilmCatalog()
    catalog.remember("tmdb:222", FilmEntry(sheet_title="Love & Laughs", content="Rom Com"))
    progress = []
    plan = service.build_week_plan(config, region, catalog, WED, _fake_fetch,
                                   lambda i, n, name: progress.append((i, n)))
    assert progress[-1] == (4, 4)
    massy, rennes, wilson, palace = plan.cinemas
    assert rennes.error == "Pas de connexion Internet."
    assert wilson.manual and wilson.status == "manual"
    assert "non relié" in wilson.warnings[0]
    assert palace.status == "no_wall"
    assert [r.film_key for r in massy.rows] == ["tmdb:111", "tmdb:222", "tmdb:111"]
    assert massy.rows[0].slots[0].start == time(13, 45)
    assert massy.rows[0].slots[0].end == time(16, 45)

    a, b = plan.films["tmdb:111"], plan.films["tmdb:222"]
    assert a.is_new and a.sheet_title == "The Big Movie" and a.content == "Action-Adventure"
    assert not b.is_new and b.sheet_title == "Love & Laughs" and b.content == "Rom Com"

    # Changer l'avance recalcule toutes les plages.
    service.recompute(plan, config, region, lead_minutes=30)
    assert massy.rows[0].slots[0].start == time(13, 30)

    service.save_week(plan, minimal_workbook, catalog)
    ws = reader.load(minimal_workbook).worksheets[0]
    assert ws.title == "02.12 - 08.12"
    assert ws["A5"].value == "The Big Movie" and ws["C5"].value == time(13, 30)
    assert "tmdb:111" in catalog.films  # mémorisé pour les semaines suivantes
    assert (minimal_workbook.parent / "Sauvegardes").exists()


def test_history_import_prefills_content(config, sample_path):
    catalog = FilmCatalog()
    n = service.import_history(sample_path, config, catalog)
    assert n > 10
    movie = {"title": "Clayface", "originalTitle": "Clayface", "originalLanguage": "en", "genres": ["Horreur"]}
    info = service._film_info(movie, "tmdb:9", config, catalog)
    assert info.content == "Custom" and "précédentes" in info.suggestion_reason


def test_import_cinemas_and_next_week(sample_path):
    from avp_schedule.config.settings import AppConfig

    reg = AppConfig().current()
    assert service.import_cinemas(sample_path, reg) == 13
    assert sum(not c.has_wall for c in reg.cinemas) == 4
    assert service.import_cinemas(sample_path, reg) == 0  # liste conservée d'une fois à l'autre
    assert service.sheet_region_name(sample_path) == "France"
    assert service.next_week_start(sample_path) == date(2026, 12, 2)


def test_search_cinemas_by_name_then_city():
    import json as _json

    def handler(req):
        body = _json.loads(req.content)
        if "q" in body:
            return httpx.Response(200, json={"data": [{"id": "a", "name": "Cinemassy", "city": "Massy"}]})
        assert body["city"] == "Massy"
        return httpx.Response(200, json={"data": [{"id": "a", "name": "Cinemassy", "city": "Massy"},
                                                  {"id": "b", "name": "Pathe", "city": "Massy"}]})

    res = make_client(handler).search_cinemas("massy")
    assert [c.id for c in res] == ["a", "b"]

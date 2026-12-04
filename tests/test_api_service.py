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


def test_search_cinemas_single_request():
    import json as _json

    calls = []

    def handler(req):
        calls.append(_json.loads(req.content))
        return httpx.Response(200, json={"data": [{"id": "b", "name": "Pathe Massy", "city": "Massy",
                                                   "website": "https://pathe.fr/massy"}]})

    res = make_client(handler).search_cinemas("pathé massy")
    assert [(c.id, c.website) for c in res] == [("b", "https://pathe.fr/massy")]
    assert len(calls) == 1 and calls[0]["q"] == "pathé massy"


# --- Récupération groupée, cache et synchronisation incrémentale ---------------------

from avp_schedule.api import client as client_mod  # noqa: E402
from avp_schedule.api.client import DolbyTarget  # noqa: E402


def _row(i, cid, day, h, fmt="DOLBY", room=None, removed=None):
    return {"id": i, "cinemaId": cid, "movieId": "m1", "startsAt": f"2026-12-{day:02d}T{h:02d}:00:00",
            "format": fmt, "room": room, "movie": MOVIE_A, "removedAt": removed}


class FakeApi:
    """Service simulé : enregistre les corps de requête, applique format / cinemaId."""

    def __init__(self, rows, pro=True):
        self.rows, self.pro, self.calls = rows, pro, []

    def __call__(self, req):
        import json as _json
        body = _json.loads(req.content)
        self.calls.append(body)
        ids = body["cinemaId"] if isinstance(body["cinemaId"], list) else [body["cinemaId"]]
        if not self.pro and ("format" in body or len(ids) > 1 or "updatedSince" in body):
            return httpx.Response(403, json={"error": {"code": "plan_required"}})
        rows = [r for r in self.rows if r["cinemaId"] in ids]
        if "format" in body:
            rows = [r for r in rows if r["format"] in body["format"]]
        if "updatedSince" not in body:
            rows = [r for r in rows if not r.get("removedAt")]
        return httpx.Response(200, json={"data": rows, "meta": {"nextCursor": None,
                                                                "syncedAt": "2026-12-02T10:00:00Z"}})


def test_dolby_week_batches_cinemas_and_uses_cache(tmp_path):
    api = FakeApi([_row("1", "a", 2, 14), _row("2", "b", 2, 15), _row("3", "b", 2, 16, fmt="2D")])
    c = make_client(api, tmp_path)
    res = c.dolby_week([DolbyTarget("a"), DolbyTarget("b")], WED)
    assert len(api.calls) == 1  # un seul appel pour les deux cinémas
    assert api.calls[0]["cinemaId"] == ["a", "b"] and api.calls[0]["format"] == ["DOLBY"]
    assert [s.id for s in res["a"]] == ["1"] and [s.id for s in res["b"]] == ["2"]
    c.dolby_week([DolbyTarget("a"), DolbyTarget("b")], WED)
    assert len(api.calls) == 1  # cache récent : aucune requête


def test_dolby_week_incremental_sync(tmp_path, monkeypatch):
    api = FakeApi([_row("1", "a", 2, 14), _row("2", "a", 3, 14)])
    c = make_client(api, tmp_path)
    c.dolby_week([DolbyTarget("a")], WED)
    # 2 h plus tard : une séance retirée, une ajoutée.
    monkeypatch.setattr(client_mod, "FRESH_SECONDS", -1)
    api.rows = [_row("2", "a", 3, 14, removed="2026-12-02T11:00:00Z"), _row("4", "a", 4, 20)]
    res = c.dolby_week([DolbyTarget("a")], WED)
    assert api.calls[-1]["updatedSince"] == "2026-12-02T10:00:00Z"
    assert [s.id for s in res["a"]] == ["1", "4"]


def test_dolby_week_by_room_when_format_missing(tmp_path):
    api = FakeApi([_row("1", "t", 2, 14, fmt="2D", room="Saal 1 Dolby"),
                   _row("2", "t", 2, 15, fmt="2D", room="Saal 3")])
    c = make_client(api, tmp_path)
    res = c.dolby_week([DolbyTarget("t", rooms=("saal 1  dolby",), by_room=True)], WED)
    assert "format" not in api.calls[0]  # pas de filtre format : tri par la salle
    assert [s.id for s in res["t"]] == ["1"]


def test_dolby_week_falls_back_without_pro_filters(tmp_path):
    api = FakeApi([_row("1", "a", 2, 14), _row("2", "b", 2, 15), _row("3", "a", 2, 16, fmt="2D")], pro=False)
    c = make_client(api, tmp_path)
    res = c.dolby_week([DolbyTarget("a"), DolbyTarget("b")], WED)
    assert c.pro is False
    assert api.calls[-1]["cinemaId"] in ("a", "b") and "format" not in api.calls[-1]
    assert [s.id for s in res["a"]] == ["1"] and [s.id for s in res["b"]] == ["2"]


def test_selected_rooms_filter_out_other_dolby_rooms(tmp_path):
    """Plusieurs salles annoncent du Dolby (Dolby Cinema, Dolby Vision) : seule la salle cochée remonte."""
    api = FakeApi([_row("1", "a", 2, 14, room="Salle DOLBY CINEMA"),
                   _row("2", "a", 2, 15, room="Salle 3 Dolby Vision"),
                   _row("3", "a", 2, 16, fmt="2D", room="Salle 7 Atmos")])
    c = make_client(api, tmp_path)
    res = c.dolby_week([DolbyTarget("a", rooms=("salle dolby cinema",))], WED)
    assert [s.id for s in res["a"]] == ["1"]
    assert c.ignored_rooms["a"] == {"Salle 3 Dolby Vision": 1}
    # Changer de salle ne coûte aucune requête (cache gardé avant le choix des salles).
    n = len(api.calls)
    res = c.dolby_week([DolbyTarget("a", rooms=("Salle 3 Dolby Vision",))], WED)
    assert [s.id for s in res["a"]] == ["2"] and len(api.calls) == n
    # Sans salle choisie : toutes les séances au format Dolby.
    assert [s.id for s in c.dolby_week([DolbyTarget("a")], WED)["a"]] == ["1", "2"]


def _fetcher(shows):
    def fetch(cinemas, week_start):
        return {cc.name: list(shows.get(cc.name, [])) for cc in cinemas}

    fetch.batch = True
    fetch.ignored = {}
    return fetch


def test_service_auto_assigns_only_a_safe_dolby_room(config, region):
    from avp_schedule.config.settings import FilmCatalog

    massy, rennes = region.cinemas[0], region.cinemas[1]
    st = lambda h, room: ApiShowtime(datetime(2026, 12, 2, h), "DOLBY", MOVIE_A, "m1", room=room)  # noqa: E731
    shows = {
        # Une salle s'appelle « Dolby Cinema » : choisie, l'autre est ignorée et signalée.
        massy.name: [st(14, "Salle DOLBY CINEMA"), st(18, "Salle 4 Dolby Vision")],
        # Deux salles sans indice : rien n'est choisi, l'aperçu demande de choisir.
        rennes.name: [st(14, "Salle 1"), st(18, "Salle 2")],
    }
    plan = service.build_week_plan(config, region, FilmCatalog(), WED, _fetcher(shows))
    assert massy.dolby_rooms == ["Salle DOLBY CINEMA"] and plan.config_changed
    m, r = plan.cinemas[0], plan.cinemas[1]
    assert len(m.showtimes) == 1
    assert any("Salle 4 Dolby Vision" in w and "ignorée" in w for w in m.warnings)
    assert rennes.dolby_rooms == [] and len(r.showtimes) == 2
    assert any("plusieurs salles" in w for w in r.warnings)


def test_service_reports_rooms_ignored_by_the_client(config, region):
    from avp_schedule.config.settings import FilmCatalog

    massy = region.cinemas[0]
    massy.dolby_rooms = ["Salle DOLBY CINEMA"]
    fetch = _fetcher({massy.name: [ApiShowtime(datetime(2026, 12, 2, 14), "DOLBY", MOVIE_A, "m1",
                                               room="Salle DOLBY CINEMA")]})
    fetch.ignored = {massy.name: {"Salle 3 Dolby Vision": 5}}
    plan = service.build_week_plan(config, region, FilmCatalog(), WED, fetch)
    assert any("5 séance(s) Dolby ignorée(s) en « Salle 3 Dolby Vision »" in w for w in plan.cinemas[0].warnings)


def test_certificate_error_gets_a_clear_message():
    """Proxy d'entreprise : message explicite, pas « Pas de connexion Internet »."""
    def handler(req):
        raise httpx.ConnectError("[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: "
                                 "unable to get local issuer certificate (_ssl.c:1010)")

    with pytest.raises(ApiError) as e:
        make_client(handler).check_key()
    assert "certificat" in e.value.message and "Internet" not in e.value.message
    assert not e.value.retryable


def test_https_uses_the_system_certificate_store():
    import ssl

    from avp_schedule import net

    ctx = net.ssl_context()
    assert isinstance(ctx, ssl.SSLContext) and type(ctx).__module__.startswith("truststore")
    assert net.is_certificate_error(ssl.SSLCertVerificationError("x"))
    wrapped = httpx.ConnectError("boom")
    wrapped.__cause__ = ssl.SSLCertVerificationError("CERTIFICATE_VERIFY_FAILED")
    assert net.is_certificate_error(wrapped)
    assert not net.is_certificate_error(httpx.ConnectError("Name or service not known"))


def test_corporate_proxy_block_page_is_not_reported_as_a_bad_key():
    page = ('<!--# Z4rVnN0RPZjD-->\n<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01//EN">\n<html><head>'
            '<meta name="description" content="Zscaler makes the internet safe for businesses">'
            '<title>Internet Security by Zscaler</title></head></html>')
    client = make_client(lambda req: httpx.Response(403, text=page, headers={"content-type": "text/html"}))
    with pytest.raises(ApiError) as e:
        client.check_key()
    msg = e.value.message
    assert "Zscaler" in msg and "api.api-cinema.com" in msg and "clé n'est pas en cause" in msg
    # Une vraie réponse de l'API (JSON) reste un refus de clé.
    client = make_client(lambda req: httpx.Response(401, json={"error": {"code": "invalid_key"}}))
    with pytest.raises(ApiError, match="clé d'API est refusée"):
        client.check_key()


def test_country_cinema_week_differs_from_sheet():
    from datetime import date

    from avp_schedule.domain.week import country_week_break, country_week_start

    thu = date(2026, 11, 26)  # feuille du jeudi au mercredi (classeur US / Moyen-Orient / Europe)
    assert country_week_start("US", 3) == 4 and country_week_start("DE", 3) == 3
    assert country_week_start("XX", 3) == 3  # pays inconnu : semaine de la région
    assert country_week_break(thu, 4) == 1  # États-Unis : nouvelle semaine dès le vendredi
    assert country_week_break(thu, 3) is None  # Allemagne : même semaine que la feuille
    assert country_week_break(date(2026, 12, 2), 4) == 2  # feuille du mercredi, Royaume-Uni


def test_unpublished_next_country_week_is_flagged():
    from datetime import date

    from avp_schedule.config.settings import AppConfig, CinemaConfig, FilmCatalog, RegionConfig

    thu = date(2026, 11, 26)
    us = CinemaConfig(name="AMC Test", api_id="u1", country="US")
    de = CinemaConfig(name="Kino Test", api_id="d1", country="DE")
    region = RegionConfig(name="Europe et USA", country="DE", week_start_day=3, cinemas=[us, de])
    cfg = AppConfig(regions=[region])
    shows = {
        # Seul le jeudi est publié côté américain : le programme du vendredi manque.
        us.name: [ApiShowtime(datetime(2026, 11, 26, 19), "DOLBY", MOVIE_A, "m1")],
        de.name: [ApiShowtime(datetime(2026, 11, 26, 19), "DOLBY", MOVIE_A, "m1")],
    }
    plan = service.build_week_plan(cfg, region, FilmCatalog(), thu, _fetcher(shows))
    a, d = plan.cinemas
    assert a.unpublished_from == date(2026, 11, 27)
    assert any("pas encore publié" in w and "vendredi" in w for w in a.warnings)
    assert d.unpublished_from is None  # semaine allemande alignée sur la feuille
    # Programme américain publié : plus d'alerte.
    shows[us.name].append(ApiShowtime(datetime(2026, 11, 28, 14), "DOLBY", MOVIE_A, "m1"))
    plan = service.build_week_plan(cfg, region, FilmCatalog(), thu, _fetcher(shows))
    assert plan.cinemas[0].unpublished_from is None

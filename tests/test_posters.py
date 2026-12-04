"""Téléchargement des affiches : vraies images seulement, autre affiche si la première est refusée."""

import httpx
import pytest

from avp_schedule import net, posters

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 200
HTML = b"<html><body>Zscaler: access denied for this category</body></html>" + b" " * 100


@pytest.fixture
def web(monkeypatch):
    routes = {}
    seen = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        status, ctype, body = routes.get(str(req.url), (404, "text/plain", b"not found"))
        return httpx.Response(status, headers={"content-type": ctype}, content=body)

    real = net.client
    monkeypatch.setattr(net, "client", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    posters.failures.clear()
    yield routes, seen
    posters.failures.clear()


def test_real_image_is_cached_and_browser_headers_sent(web):
    routes, seen = web
    routes["https://img.example/a.jpg"] = (200, "image/jpeg", JPEG)
    assert posters.fetch_many(["https://img.example/a.jpg"]) == {"https://img.example/a.jpg": JPEG}
    assert "Mozilla" in seen[0].headers["user-agent"] and "image/" in seen[0].headers["accept"]
    assert seen[0].headers["referer"] == "https://img.example/"
    assert posters.cached("https://img.example/a.jpg") == JPEG


def test_proxy_page_is_not_kept_as_a_poster(web):
    routes, _ = web
    routes["https://img.example/b.jpg"] = (200, "text/html", HTML)
    assert posters.fetch_many(["https://img.example/b.jpg"]) == {}
    assert posters.cached("https://img.example/b.jpg") is None
    assert posters.failure_summary() == "proxy"


def test_alternate_poster_when_the_first_is_refused(web):
    routes, _ = web
    routes["https://cdn.cinema.example/p.jpg"] = (403, "text/plain", b"forbidden")
    routes["https://image.tmdb.example/p.jpg"] = (200, "image/jpeg", JPEG)
    got = posters.fetch_many(["https://cdn.cinema.example/p.jpg"],
                             alternates={"https://cdn.cinema.example/p.jpg": ["https://image.tmdb.example/p.jpg"]})
    assert got == {"https://cdn.cinema.example/p.jpg": JPEG}
    assert posters.cached("https://cdn.cinema.example/p.jpg") == JPEG  # rangée sous l'adresse demandée
    assert "https://cdn.cinema.example/p.jpg" not in posters.failures


def test_broken_cache_file_is_forgotten(web):
    url = "https://img.example/old.jpg"
    posters._path(url).write_bytes(HTML)  # ancienne version : page d'erreur gardée
    assert posters.cached(url) is None and not posters._path(url).exists()


def test_alternates_of_films():
    from avp_schedule.config.settings import FilmEntry

    e = FilmEntry(sheet_title="X", content="Custom", poster_url="https://a/1.jpg", poster_alt="https://b/1.jpg")
    assert posters.alternates_of([e]) == {"https://a/1.jpg": ["https://b/1.jpg"]}
    assert posters.best_url(FilmEntry(sheet_title="Y", content="C", poster_alt="https://b/2.jpg")) == "https://b/2.jpg"

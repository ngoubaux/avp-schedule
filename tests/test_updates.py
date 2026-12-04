"""Vérification de mise à jour (GitHub simulé, aucun appel réseau)."""

import httpx
import pytest

from avp_schedule import updates


def _release(tag, draft=False, assets=True):
    a = [{"name": "AVP-Schedule-Windows.zip", "browser_download_url": "https://x/win.zip"},
         {"name": "AVP-Schedule-macOS.dmg", "browser_download_url": "https://x/mac.dmg"}] if assets else []
    return {"tag_name": tag, "draft": draft, "prerelease": False,
            "html_url": f"https://github.com/r/releases/tag/{tag}", "assets": a, "body": "Notes"}


def _transport(payload, status=200):
    return httpx.MockTransport(lambda req: httpx.Response(status, json=payload))


@pytest.fixture(autouse=True)
def enable_check(monkeypatch):
    monkeypatch.delenv(updates.ENV_DISABLE, raising=False)


def test_versions():
    assert updates.parse_version("v0.10.1") == (0, 10, 1)
    assert updates.is_newer("v0.2.0", "0.1.0")
    assert not updates.is_newer("v0.2.0", "0.2.0")
    assert not updates.is_newer("v0.1.9", "0.2.0")


def test_newer_release_picks_platform_file():
    info = updates.check_for_update("0.1.0", transport=_transport(_release("v0.2.0")), platform="win32")
    assert (info.version, info.download_url) == ("0.2.0", "https://x/win.zip")
    info = updates.check_for_update("0.1.0", transport=_transport(_release("v0.2.0")), platform="darwin")
    assert info.download_url == "https://x/mac.dmg"
    info = updates.check_for_update("0.1.0", transport=_transport(_release("v0.2.0", assets=False)))
    assert info.download_url == info.page_url  # fichiers pas encore attachés : la page


def test_no_update_cases(monkeypatch):
    assert updates.check_for_update("0.2.0", transport=_transport(_release("v0.2.0"))) is None
    assert updates.check_for_update("0.1.0", transport=_transport(_release("v0.2.0", draft=True))) is None
    assert updates.check_for_update("0.1.0", transport=_transport({}, status=404)) is None

    def boom(req):
        raise httpx.ConnectError("hors ligne")

    assert updates.check_for_update("0.1.0", transport=httpx.MockTransport(boom)) is None
    monkeypatch.setenv(updates.ENV_DISABLE, "1")
    assert updates.check_for_update("0.1.0", transport=_transport(_release("v9.0.0"))) is None


def test_home_banner_and_skip(qtbot):
    pytest.importorskip("PySide6")
    from avp_schedule.config.settings import AppConfig, FilmCatalog
    from avp_schedule.gui.app import MainWindow
    from avp_schedule.gui.state import AppState

    state = AppState(AppConfig(first_run_done=True, check_updates=False), FilmCatalog())
    win = MainWindow(state)
    qtbot.addWidget(win)
    win.show()
    info = updates.UpdateInfo("9.9.9", "https://page", "https://x/win.zip")
    win.home.show_update(info)
    assert win.home.update_banner.isVisible() and "9.9.9" in win.home.update_label.text()
    win.home._skip_update()
    assert not win.home.update_banner.isVisible()
    assert state.config.skipped_version == "9.9.9"
    win.home.show_update(info)  # version ignorée : plus de bandeau
    assert not win.home.update_banner.isVisible()


def test_notes_include_skipped_versions():
    rel = {"v0.4.1": "## 0.4.1\nFix", "v0.4.0": "## 0.4.0\nBig", "v0.3.1": "## 0.3.1\nOld"}

    def handler(req):
        if req.url.path.endswith("/latest"):
            return httpx.Response(200, json={**_release("v0.4.1"), "body": rel["v0.4.1"]})
        return httpx.Response(200, json=[{**_release(t), "body": b} for t, b in rel.items()])

    info = updates.check_for_update("0.3.1", transport=httpx.MockTransport(handler))
    assert info.notes.index("0.4.1") < info.notes.index("Big") and "Old" not in info.notes

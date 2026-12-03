"""Interface bilingue : chaque texte affiché a sa traduction anglaise."""

import ast
import string
from pathlib import Path

import pytest

from avp_schedule import i18n, net
from avp_schedule.i18n_en import EN

SRC = Path(__file__).resolve().parents[1] / "src" / "avp_schedule"
# Textes identiques dans les deux langues (anglais du classeur et du PDF, valeurs techniques).
SAME = {"Custom", "Content", "Complete", "ac_live_…", "PDF (*.pdf)",
        "<b>{title}</b>  <span style='color:gray'>{v}</span>",
        # PDF : toujours en anglais
        "Wall video: {v}   ·   {cinemas} cinema{v2}", "Wall schedule — {region} — {v}",
        "{region} — week {v}", "{region} — films this week ({v})"}


def _keys():
    keys = {}
    for path in sorted(SRC.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant) \
                    and isinstance(node.args[0].value, str):
                f = node.func
                name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
                if name in ("tr", "t"):
                    keys.setdefault(node.args[0].value, f"{path.name}:{node.lineno}")
    keys[net.CERTIFICATE_MESSAGE] = "net.py"
    return keys


def _fields(text: str) -> set[str]:
    return {name.split("!")[0].split(":")[0] for _, name, _, _ in string.Formatter().parse(text) if name}


def test_every_ui_text_has_an_english_translation():
    missing = [f"{where}: {k!r}" for k, where in _keys().items()
               if k not in EN and k not in SAME and not k.isascii()
               or (k not in EN and k not in SAME and any(w in k for w in (" le ", " la ", " les ", " des ")))]
    english_already = [k for k in _keys() if k not in EN and k not in SAME and k.isascii()]
    # Les textes ASCII sans traduction doivent être de l'anglais (PDF) ou des valeurs neutres.
    assert not missing, "Traductions manquantes :\n" + "\n".join(missing)
    for k in english_already:
        assert not any(w in f" {k.lower()} " for w in (" le ", " la ", " de ", " du ", " une ")), k


def test_translations_use_only_known_fields():
    for fr, en in EN.items():
        assert _fields(en) <= _fields(fr), f"{fr!r} → {en!r}"


def test_tr_switches_language():
    try:
        i18n.set_language("en")
        assert i18n.tr("Paramètres") == "Settings"
        assert i18n.tr("{n} cinémas", n=3) == "3 cinemas"
        assert i18n.tr("texte inconnu") == "texte inconnu"
        i18n.set_language("fr")
        assert i18n.tr("Paramètres") == "Paramètres"
    finally:
        i18n.set_language("fr")


def test_planning_screen_in_english(qtbot, minimal_workbook):
    pytest.importorskip("PySide6")
    from avp_schedule.config.settings import AppConfig, FilmCatalog, RegionConfig
    from avp_schedule.gui.app import MainWindow
    from avp_schedule.gui.state import AppState

    try:
        i18n.set_language("en")
        cfg = AppConfig(first_run_done=True, regions=[RegionConfig(name="France", workbook=str(minimal_workbook))])
        win = MainWindow(AppState(cfg, FilmCatalog()))
        qtbot.addWidget(win)
        assert win.home.planning_btn.text() == "Current schedule"
        assert win.nav_buttons["home"].text() == "Home"
        win.open_planning(win.home)
        assert "week" in win.planning.week_label.text() and "semaine" not in win.planning.week_label.text()
        assert win.planning.search.placeholderText() == "Search for a cinema or a film…"
    finally:
        i18n.set_language("fr")

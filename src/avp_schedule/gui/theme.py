"""Thème de l'application : couleurs (clair / sombre), style, taille du texte.

Un seul endroit décide des couleurs : les écrans utilisent des propriétés Qt
(``kind="primary"``, ``card="true"``, ``badge="ok"``…) que la feuille de style
habille, au lieu de couleurs écrites en dur.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication


@dataclass(frozen=True)
class Tokens:
    bg: str
    surface: str
    surface2: str
    line: str
    text: str
    text2: str
    text3: str
    accent: str
    accent_soft: str
    ok: str
    ok_soft: str
    warn: str
    warn_soft: str
    crit: str
    crit_soft: str
    side: str
    side_text: str
    side_active: str
    dark: bool


LIGHT = Tokens(
    bg="#f4f5f7", surface="#ffffff", surface2="#f6f7f9", line="#e3e6eb",
    text="#15171c", text2="#5b6170", text3="#8a90a0",
    accent="#2f5fd0", accent_soft="#e8eefc",
    ok="#1f8a4c", ok_soft="#e6f4ec", warn="#a86400", warn_soft="#fff3df", crit="#c0392b", crit_soft="#fdecea",
    side="#12151f", side_text="#c9cede", side_active="#2a3350", dark=False,
)
DARK = Tokens(
    bg="#14161c", surface="#1c1f27", surface2="#232733", line="#2e3340",
    text="#eceef3", text2="#a7adbd", text3="#7a8193",
    accent="#5b8cff", accent_soft="#1f2a46",
    ok="#4fc08d", ok_soft="#173426", warn="#f0a640", warn_soft="#3a2c12", crit="#ff7b6b", crit_soft="#3d1c19",
    side="#0d0f15", side_text="#b7bdcd", side_active="#25304d", dark=True,
)

_current: Tokens = LIGHT


def tokens() -> Tokens:
    return _current


def system_is_dark() -> bool:
    try:
        return QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except Exception:  # noqa: BLE001 — Qt plus ancien
        return False


def _arrows(t: Tokens) -> dict[str, str]:
    """Petites flèches SVG (listes déroulantes, compteurs), écrites dans le cache, aux couleurs du thème."""
    import tempfile
    from pathlib import Path

    folder = Path(tempfile.gettempdir()) / "avp-schedule-theme"
    folder.mkdir(exist_ok=True)
    out = {}
    for name, d in (("down", "M6 9l6 6 6-6"), ("up", "M6 15l6-6 6 6")):
        path = folder / f"{name}-{t.text2.lstrip('#')}.svg"
        if not path.exists():
            path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
                            f'stroke="{t.text2}" stroke-width="2.4" stroke-linecap="round" '
                            f'stroke-linejoin="round"><path d="{d}"/></svg>', encoding="utf-8")
        out[name] = path.as_posix()
    return out


def stylesheet(t: Tokens, scale: float) -> str:
    base = round(13 * scale)
    arrow = _arrows(t)
    return f"""
    QWidget {{ font-size: {base}px; }}
    QMainWindow, QDialog {{ background: {t.bg}; }}
    QStackedWidget > QWidget {{ background: {t.bg}; }}
    QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
    QLabel {{ color: {t.text}; background: transparent; }}
    QLabel[role="muted"] {{ color: {t.text2}; }}
    QLabel[role="faint"] {{ color: {t.text3}; }}
    QLabel[role="h1"] {{ font-size: {round(24 * scale)}px; font-weight: 700; }}
    QLabel[role="h2"] {{ font-size: {round(19 * scale)}px; font-weight: 700; }}
    QLabel[role="h3"] {{ font-size: {round(15 * scale)}px; font-weight: 700; }}
    QLabel[role="stat"] {{ font-size: {round(24 * scale)}px; font-weight: 700; }}
    QLabel[role="stat-warn"] {{ font-size: {round(24 * scale)}px; font-weight: 700; color: {t.warn}; }}

    QFrame[card="true"] {{ background: {t.surface}; border: 1px solid {t.line}; border-radius: 14px; }}
    QFrame[card="soft"] {{ background: {t.surface2}; border: none; border-radius: 10px; }}
    QFrame[card="click"] {{ background: {t.surface}; border: 1px solid {t.line}; border-radius: 12px; }}
    QFrame[card="click"]:hover {{ border-color: {t.accent}; }}

    QLabel[badge] {{ border-radius: 10px; padding: 2px 9px; font-weight: 600; font-size: {round(12 * scale)}px; }}
    QLabel[badge="ok"] {{ background: {t.ok_soft}; color: {t.ok}; }}
    QLabel[badge="warn"] {{ background: {t.warn_soft}; color: {t.warn}; }}
    QLabel[badge="crit"] {{ background: {t.crit_soft}; color: {t.crit}; }}
    QLabel[badge="todo"] {{ background: {t.accent_soft}; color: {t.accent}; }}
    QLabel[badge="neutral"] {{ background: {t.surface2}; color: {t.text2}; }}

    QPushButton {{ background: {t.surface}; color: {t.text}; border: 1px solid {t.line};
                   border-radius: 8px; padding: 6px 12px; }}
    QPushButton:hover {{ border-color: {t.accent}; }}
    QPushButton:disabled {{ color: {t.text3}; background: {t.surface2}; }}
    QPushButton[kind="primary"] {{ background: {t.accent}; color: white; border: none; font-weight: 600;
                                   padding: 10px 18px; border-radius: 10px; }}
    QPushButton[kind="primary"]:hover {{ background: {QColor(t.accent).lighter(112).name()}; }}
    QPushButton[kind="primary"]:disabled {{ background: {t.line}; color: {t.text3}; }}
    QPushButton[kind="link"] {{ background: transparent; border: none; color: {t.accent}; font-weight: 600;
                                padding: 2px 4px; }}
    QPushButton[kind="link"]:hover {{ text-decoration: underline; }}
    QPushButton[kind="pill"] {{ background: transparent; border: none; color: {t.text2}; padding: 6px 12px;
                                border-radius: 7px; }}
    QPushButton[kind="pill"]:checked {{ background: {t.accent}; color: white; }}
    QPushButton:checked {{ background: {t.accent_soft}; border-color: {t.accent}; color: {t.accent}; }}

    QWidget#sidebar {{ background: {t.side}; }}
    QWidget#sidebar QLabel {{ color: {t.side_text}; }}
    QPushButton[nav="true"] {{ background: transparent; border: none; color: {t.side_text}; text-align: left;
                               padding: 10px 12px; border-radius: 8px; font-size: {round(14 * scale)}px; }}
    QPushButton[nav="true"]:hover {{ background: {t.side_active}; }}
    QPushButton[nav="true"]:checked {{ background: {t.side_active}; color: white; font-weight: 600; }}

    QProgressBar {{ background: {t.surface2}; border: none; border-radius: 4px; height: 8px; text-align: center; }}
    QProgressBar::chunk {{ background: {t.accent}; border-radius: 4px; }}
    QProgressBar[gauge="side"] {{ background: #2a3146; max-height: 6px; }}
    QProgressBar[gauge="side"]::chunk {{ background: #4fc08d; }}

    QLineEdit, QComboBox, QSpinBox, QDateEdit {{ background: {t.surface}; color: {t.text};
        border: 1px solid {t.line}; border-radius: 7px; padding: 5px 8px; }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border-color: {t.accent}; }}
    QComboBox {{ padding-right: 24px; }}
    QComboBox::drop-down {{ border: none; width: 22px; subcontrol-origin: padding; subcontrol-position: center right; }}
    QComboBox::down-arrow {{ image: url("{arrow['down']}"); width: 12px; height: 12px; }}
    QComboBox QAbstractItemView {{ background: {t.surface}; color: {t.text}; border: 1px solid {t.line};
        selection-background-color: {t.accent_soft}; selection-color: {t.text}; }}
    QSpinBox {{ padding-right: 20px; }}
    QSpinBox::up-button, QSpinBox::down-button {{ border: none; width: 18px; background: transparent; }}
    QSpinBox::up-arrow {{ image: url("{arrow['up']}"); width: 10px; height: 10px; }}
    QSpinBox::down-arrow {{ image: url("{arrow['down']}"); width: 10px; height: 10px; }}
    QTableWidget, QListWidget {{ background: {t.surface}; color: {t.text}; border: 1px solid {t.line};
        border-radius: 8px; gridline-color: {t.line}; }}
    QHeaderView::section {{ background: {t.surface2}; color: {t.text2}; border: none; padding: 6px;
        border-bottom: 1px solid {t.line}; }}
    QTabWidget::pane {{ border: 1px solid {t.line}; border-radius: 8px; background: {t.surface}; }}
    QTabBar::tab {{ padding: 8px 14px; color: {t.text2}; }}
    QTabBar::tab:selected {{ color: {t.accent}; border-bottom: 2px solid {t.accent}; }}
    QToolTip {{ background: {t.surface}; color: {t.text}; border: 1px solid {t.line}; padding: 6px; }}
    """


def apply(app: QApplication, mode: str | None = None, scale: float = 1.0) -> Tokens:
    """Applique le thème : ``mode`` = « light », « dark » ou None (celui du système)."""
    global _current
    dark = system_is_dark() if mode in (None, "system") else mode == "dark"
    _current = DARK if dark else LIGHT
    t = _current
    app.setStyle("Fusion")
    pal = QPalette()
    for role, color in ((QPalette.Window, t.bg), (QPalette.Base, t.surface), (QPalette.AlternateBase, t.surface2),
                        (QPalette.Text, t.text), (QPalette.WindowText, t.text), (QPalette.Button, t.surface),
                        (QPalette.ButtonText, t.text), (QPalette.Highlight, t.accent),
                        (QPalette.HighlightedText, "#ffffff"), (QPalette.PlaceholderText, t.text3),
                        (QPalette.ToolTipBase, t.surface), (QPalette.ToolTipText, t.text),
                        (QPalette.Mid, t.line), (QPalette.Midlight, t.surface2)):
        pal.setColor(role, QColor(color))
    app.setPalette(pal)
    app.setStyleSheet(stylesheet(t, scale))
    return t


def polish(widget, **props) -> None:
    """Pose des propriétés de style puis rafraîchit l'apparence du widget."""
    for k, v in props.items():
        widget.setProperty(k, v)
    widget.style().unpolish(widget)
    widget.style().polish(widget)

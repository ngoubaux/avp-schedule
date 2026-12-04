"""Composants visuels communs : cartes, badges, chiffres clés, étapes, notifications."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import icons
from .theme import polish, tokens


def label(text: str = "", role: str | None = None, wrap: bool = False) -> QLabel:
    lbl = QLabel(text)
    if role:
        lbl.setProperty("role", role)
    lbl.setWordWrap(wrap)
    return lbl


def badge(text: str, kind: str = "neutral") -> QLabel:
    """Pastille d'état : « ok », « warn », « crit », « todo » ou « neutral »."""
    b = QLabel(text)
    b.setProperty("badge", kind)
    b.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
    return b


def button(text: str, kind: str | None = None, icon_name: str | None = None) -> QPushButton:
    b = QPushButton(text)
    if kind:
        b.setProperty("kind", kind)
    if icon_name:
        color = "#ffffff" if kind == "primary" else tokens().accent if kind == "link" else tokens().text2
        icons.set_icon(b, icon_name, color, 18 if kind == "primary" else 16)
    b.setCursor(Qt.PointingHandCursor)
    return b


class Card(QFrame):
    """Carte blanche à coins arrondis ; ``kind="soft"`` pour un fond discret."""

    def __init__(self, kind: str = "true", margins: tuple[int, int, int, int] = (20, 18, 20, 18)):
        super().__init__()
        self.setProperty("card", kind)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(*margins)
        self.lay.setSpacing(10)


class ClickCard(Card):
    clicked = Signal()

    def __init__(self, **kw):
        super().__init__(kind="click", **kw)
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self.clicked.emit()


class StatTile(Card):
    def __init__(self, value: str, caption: str, warn: bool = False):
        super().__init__(kind="soft", margins=(14, 10, 14, 10))
        self.value = label(value, "stat-warn" if warn else "stat")
        self.caption = label(caption, "muted", wrap=True)
        self.lay.setSpacing(2)
        self.lay.addWidget(self.value)
        self.lay.addWidget(self.caption)


def icon_label(name: str, color: str, size: int = 18) -> QLabel:
    lbl = QLabel()
    lbl.setPixmap(icons.pixmap(name, color, size))
    lbl.setFixedSize(size + 4, size + 4)
    lbl.setAlignment(Qt.AlignCenter)
    return lbl


class StatusDot(QLabel):
    """Rond coloré avec une icône (✓, !, ✕) pour une liste de vérification."""

    def __init__(self, kind: str):
        super().__init__()
        t = tokens()
        color, soft, name = {"ok": (t.ok, t.ok_soft, "check"), "warn": (t.warn, t.warn_soft, "alert"),
                             "crit": (t.crit, t.crit_soft, "x")}.get(kind, (t.text2, t.surface2, "info"))
        self.setFixedSize(26, 26)
        self.setAlignment(Qt.AlignCenter)
        self.setPixmap(icons.pixmap(name, color, 14, 2.6))
        self.setStyleSheet(f"background:{soft}; border-radius:13px;")


class Stepper(QWidget):
    """Étapes de la préparation : ① Séances → ② Films → ③ Vérification → ④ Enregistrement."""

    def __init__(self, steps: list[str], current: int):
        super().__init__()
        t = tokens()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        for i, name in enumerate(steps):
            done, now = i < current, i == current
            dot = QLabel("✓" if done else str(i + 1))
            dot.setFixedSize(24, 24)
            dot.setAlignment(Qt.AlignCenter)
            bg = t.ok if done else t.accent if now else t.surface2
            fg = "#ffffff" if (done or now) else t.text3
            dot.setStyleSheet(f"background:{bg}; color:{fg}; border-radius:12px; font-weight:700;")
            lay.addWidget(dot)
            name_lbl = QLabel(name)
            name_lbl.setStyleSheet(f"color:{t.text if now else t.text2}; font-weight:{700 if now else 400};")
            lay.addWidget(name_lbl)
            if i < len(steps) - 1:
                line = QFrame()
                line.setFixedSize(28, 2)
                line.setStyleSheet(f"background:{t.ok if done else t.line};")
                lay.addWidget(line)
        lay.addStretch(1)


class EmptyState(QWidget):
    """Écran vide utile : une icône, une phrase, l'action suivante."""

    def __init__(self, icon_name: str, title: str, text: str, action: QPushButton | None = None):
        super().__init__()
        t = tokens()
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(10)
        circle = QLabel()
        circle.setFixedSize(84, 84)
        circle.setAlignment(Qt.AlignCenter)
        circle.setPixmap(icons.pixmap(icon_name, t.accent, 40, 1.6))
        circle.setStyleSheet(f"background:{t.accent_soft}; border-radius:42px;")
        lay.addWidget(circle, 0, Qt.AlignCenter)
        h = label(title, "h2")
        h.setAlignment(Qt.AlignCenter)
        lay.addWidget(h)
        p = label(text, "muted", wrap=True)
        p.setAlignment(Qt.AlignCenter)
        p.setMaximumWidth(520)
        lay.addWidget(p, 0, Qt.AlignCenter)
        if action is not None:
            lay.addSpacing(6)
            lay.addWidget(action, 0, Qt.AlignCenter)


class PosterTile(QLabel):
    """Affiche de film (ou tuile dégradée avec le titre quand l'affiche manque)."""

    W, H = 96, 142

    def __init__(self, title: str, color: QColor, poster: bytes | None = None):
        super().__init__()
        self.setFixedSize(self.W, self.H)
        self.setToolTip(title)
        self._title, self._color = title, color
        self.set_poster(poster)

    def set_poster(self, data: bytes | None) -> None:
        pm = QPixmap()
        ratio = 2.0
        if data and pm.loadFromData(data):
            pm = pm.scaled(int(self.W * ratio), int(self.H * ratio), Qt.KeepAspectRatioByExpanding,
                           Qt.SmoothTransformation)
        else:
            pm = QPixmap(int(self.W * ratio), int(self.H * ratio))
            p = QPainter(pm)
            g = QLinearGradient(0, 0, pm.width(), pm.height())
            g.setColorAt(0, self._color.darker(110))
            g.setColorAt(1, self._color.darker(260))
            p.fillRect(pm.rect(), g)
            p.setPen(QColor("white"))
            f = QFont()
            f.setBold(True)
            f.setPixelSize(int(11 * ratio))
            p.setFont(f)
            p.drawText(QRectF(8 * ratio, 8 * ratio, (self.W - 16) * ratio, (self.H - 16) * ratio),
                       Qt.AlignBottom | Qt.AlignLeft | Qt.TextWordWrap, self._title)
            p.end()
        pm.setDevicePixelRatio(ratio)
        self.setPixmap(pm)
        self.setStyleSheet("border-radius: 8px;")


class Toast(QLabel):
    """Notification discrète en bas à droite, qui disparaît seule."""

    def __init__(self, parent: QWidget, text: str, kind: str = "ok"):
        super().__init__(parent)
        t = tokens()
        mark = {"ok": "✓", "warn": "!", "crit": "✕"}.get(kind, "i")
        color = {"ok": "#4fc08d", "warn": "#f0a640", "crit": "#ff7b6b"}.get(kind, "#9ab4ff")
        self.setText(f"<span style='color:{color}; font-weight:700'>{mark}</span>&nbsp;&nbsp;{text}")
        self.setStyleSheet("background:#12151f; color:white; border-radius:10px; padding:11px 16px;")
        self.setWordWrap(True)
        self.setMaximumWidth(460)
        self.adjustSize()
        self._effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._effect)
        self._place()
        self.show()
        self.raise_()
        self._anim = QPropertyAnimation(self._effect, b"opacity", self)
        self._anim.setDuration(220)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.start()
        QTimer.singleShot(3800, self._fade)
        _ = t

    def _place(self) -> None:
        p = self.parentWidget()
        self.move(p.width() - self.width() - 24, p.height() - self.height() - 24)

    def _fade(self) -> None:
        self._anim = QPropertyAnimation(self._effect, b"opacity", self)
        self._anim.setDuration(400)
        self._anim.setStartValue(1.0)
        self._anim.setEndValue(0.0)
        self._anim.finished.connect(self.deleteLater)
        self._anim.start()


def toast(widget: QWidget, text: str, kind: str = "ok") -> None:
    """Affiche une notification discrète dans la fenêtre de ``widget``."""
    win = widget.window() if widget is not None else None
    if win is None:
        return
    Toast(win, text, kind)


def hline() -> QFrame:
    f = QFrame()
    f.setFixedHeight(1)
    f.setStyleSheet(f"background:{tokens().line};")
    return f


class FlowLayout(QLayout):
    """Rangée qui passe à la ligne quand la place manque (la fenêtre n'est jamais trop large)."""

    def __init__(self, parent: QWidget | None = None, spacing: int = 8):
        super().__init__(parent)
        self._items = []
        self._spacing = spacing
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item) -> None:  # noqa: N802 — API Qt
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, i: int):  # noqa: N802
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i: int):  # noqa: N802
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def expandingDirections(self):  # noqa: N802
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        return self._arrange(QRect(0, 0, width, 0), apply=False)

    def setGeometry(self, rect: QRect) -> None:  # noqa: N802
        super().setGeometry(rect)
        self._arrange(rect, apply=True)

    def sizeHint(self) -> QSize:  # noqa: N802
        return self.minimumSize()

    def minimumSize(self) -> QSize:  # noqa: N802
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        m = self.contentsMargins()
        return size + QSize(m.left() + m.right(), m.top() + m.bottom())

    def _arrange(self, rect: QRect, apply: bool) -> int:
        m = self.contentsMargins()
        area = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x, y, line = area.x(), area.y(), 0
        for item in self._items:
            if item.widget() is not None and item.widget().isHidden():
                continue
            hint = item.sizeHint().expandedTo(item.minimumSize())
            if x > area.x() and x + hint.width() > area.right() + 1:
                x, y, line = area.x(), y + line + self._spacing, 0
            if apply:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x += hint.width() + self._spacing
            line = max(line, hint.height())
        return y + line - rect.y() + m.bottom()


def flow_row(*widgets: QWidget, spacing: int = 8) -> tuple[QWidget, FlowLayout]:
    """Conteneur dont les éléments passent à la ligne au besoin."""
    box = QWidget()
    flow = FlowLayout(box, spacing)
    for w in widgets:
        flow.addWidget(w)
    return box, flow


def fixed_size(w: QWidget, size: QSize) -> QWidget:
    w.setFixedSize(size)
    return w


__all__ = ["Card", "ClickCard", "FlowLayout", "flow_row", "StatTile", "Stepper", "EmptyState", "PosterTile", "StatusDot", "Toast",
           "badge", "button", "label", "icon_label", "toast", "hline", "polish"]

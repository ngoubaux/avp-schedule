"""Dessine l'icône de l'application (src/avp_schedule/resources/icon.png, 1024 px)."""

import sys
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QGuiApplication, QImage, QLinearGradient, QPainter, QPen

app = QGuiApplication(sys.argv)
S = 1024
img = QImage(S, S, QImage.Format_ARGB32)
img.fill(Qt.transparent)
p = QPainter(img)
p.setRenderHint(QPainter.Antialiasing)
# Fond : carré arrondi bleu nuit.
grad = QLinearGradient(0, 0, 0, S)
grad.setColorAt(0, QColor("#1F2A44"))
grad.setColorAt(1, QColor("#0B1020"))
p.setBrush(QBrush(grad))
p.setPen(Qt.NoPen)
p.drawRoundedRect(QRectF(40, 40, S - 80, S - 80), 200, 200)
# Mur d'images : grille 3 × 2 de panneaux lumineux.
colors = ["#92D050", "#A9D08E", "#F4B084", "#FFC000", "#5B9BD5", "#92D050"]
w, h, gap = 230, 150, 28
x0 = (S - (3 * w + 2 * gap)) / 2
y0 = 200
for i, c in enumerate(colors):
    r, col = divmod(i, 3)
    p.setBrush(QColor(c))
    p.drawRoundedRect(QRectF(x0 + col * (w + gap), y0 + r * (h + gap), w, h), 24, 24)
# Texte AVP.
f = QFont("DejaVu Sans")
f.setPixelSize(250)
f.setBold(True)
p.setFont(f)
p.setPen(QPen(QColor("white")))
p.drawText(QRectF(0, 560, S, 330), Qt.AlignCenter, "AVP")
p.end()
out = Path(__file__).resolve().parents[1] / "src" / "avp_schedule" / "resources" / "icon.png"
img.save(str(out))
print(out)

"""Modifier le lien du site d'un cinéma, et l'étendre à tout le réseau."""

from __future__ import annotations

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from ..config.settings import AppConfig, CinemaConfig
from ..domain.links import normalize_url


class LinkDialog(QDialog):
    def __init__(self, parent, cinema: CinemaConfig):
        super().__init__(parent)
        self.setWindowTitle(f"Site web — {cinema.name}")
        self.resize(680, 200)
        lay = QVBoxLayout(self)
        expl = QLabel(
            "Collez l'adresse de la page des séances du cinéma. Astuce : beaucoup de sites "
            "permettent de n'afficher que les séances Dolby (par exemple chez Pathé, ajoutez "
            "<b>/filters/tags-dolby</b> à la fin de l'adresse). Ouvrez la page avec le filtre "
            "dans votre navigateur, puis copiez son adresse ici."
        )
        expl.setWordWrap(True)
        lay.addWidget(expl)
        row = QHBoxLayout()
        self.url = QLineEdit(cinema.url or "")
        self.url.setPlaceholderText("https://…")
        self.url.setClearButtonEnabled(True)
        row.addWidget(self.url, 1)
        test = QPushButton("Ouvrir pour tester")
        test.clicked.connect(self._open)
        row.addWidget(test)
        lay.addLayout(row)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Save).setText("Enregistrer")
        bb.button(QDialogButtonBox.Cancel).setText("Annuler")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def value(self) -> str | None:
        return normalize_url(self.url.text())

    def _open(self) -> None:
        url = self.value()
        if url:
            QDesktopServices.openUrl(QUrl(url))


def propose_network(parent, config: AppConfig, proposal) -> int:
    """Propose d'étendre une fin d'adresse aux autres cinémas du même site."""
    if not proposal:
        return 0
    host, suffix, others = proposal
    if not others:
        config.add_link_rule(host, suffix, [])
        return 0
    names = "\n".join(f"• {c.name}" for c in others[:12]) + ("\n• …" if len(others) > 12 else "")
    answer = QMessageBox.question(
        parent, "Appliquer aux autres cinémas ?",
        f"Vous avez ajouté « {suffix} » à l'adresse.\n\n"
        f"L'ajouter aussi aux {len(others)} autre(s) cinéma(s) du site {host} ?\n{names}\n\n"
        "Les cinémas de ce site ajoutés plus tard le recevront aussi.",
    )
    if answer != QMessageBox.Yes:
        return 0
    return config.add_link_rule(host, suffix, others)


def edit_cinema_link(parent, config: AppConfig, cinema: CinemaConfig) -> bool:
    """Fenêtre de modification ; renvoie vrai si le lien a changé."""
    dlg = LinkDialog(parent, cinema)
    if not dlg.exec():
        return False
    new = dlg.value()
    if new == cinema.url:
        return False
    proposal = config.set_cinema_url(cinema, new)
    n = propose_network(parent, config, proposal)
    if n:
        QMessageBox.information(parent, "Liens mis à jour", f"{n + 1} cinémas ont maintenant ce lien filtré.")
    return True

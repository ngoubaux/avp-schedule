"""Paramètres (et assistant du premier lancement)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..api.client import ApiCinemaClient, get_api_key, set_api_key
from ..config.settings import CinemaConfig, GenreRule, cache_dir
from .common import run_task, show_error
from .state import AppState


class CinemaSearchDialog(QDialog):
    """Relier un cinéma du classeur au service des séances, sans identifiant visible."""

    def __init__(self, parent, state: AppState, query: str):
        super().__init__(parent)
        self.setWindowTitle("Trouver le cinéma")
        self.resize(520, 420)
        self.state = state
        self.result = None
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Tapez une partie du nom ou de la ville, puis cliquez sur Rechercher."))
        row = QHBoxLayout()
        self.q = QLineEdit(query)
        self.q.returnPressed.connect(self.search)
        row.addWidget(self.q, 1)
        b = QPushButton("Rechercher")
        b.clicked.connect(self.search)
        row.addWidget(b)
        lay.addLayout(row)
        self.list = QListWidget()
        self.list.itemDoubleClicked.connect(lambda _: self.accept())
        lay.addWidget(self.list, 1)
        self.status = QLabel()
        self.status.setStyleSheet("color:gray")
        lay.addWidget(self.status)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Choisir ce cinéma")
        bb.button(QDialogButtonBox.Cancel).setText("Annuler")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def search(self) -> None:
        text = self.q.text().strip()
        if not text:
            return
        self.status.setText("Recherche…")
        self.list.clear()

        def job():
            client = ApiCinemaClient(get_api_key(), cache_dir=cache_dir())
            try:
                return client.search_cinemas(text, self.state.config.country)
            finally:
                client.close()

        run_task(job, on_done=self._found, on_error=self._failed)

    def _found(self, cinemas) -> None:
        self.status.setText(f"{len(cinemas)} cinéma(s) trouvé(s)." if cinemas
                            else "Aucun cinéma trouvé : essayez un mot plus court (ex. « Massy »).")
        for c in cinemas:
            it = QListWidgetItem(c.label)
            it.setData(Qt.UserRole, c)
            self.list.addItem(it)
        if cinemas:
            self.list.setCurrentRow(0)

    def _failed(self, err) -> None:
        self.status.setText("")
        show_error(self, err)

    def accept(self) -> None:
        it = self.list.currentItem()
        if it is None:
            return
        self.result = it.data(Qt.UserRole)
        super().accept()


class SettingsDialog(QDialog):
    def __init__(self, parent, state: AppState, first_run: bool = False):
        super().__init__(parent)
        self.state = state
        self.cfg = state.config.model_copy(deep=True)
        self.setWindowTitle("Paramètres" if not first_run else "Bienvenue — premiers réglages")
        self.resize(760, 560)
        lay = QVBoxLayout(self)
        if first_run:
            intro = QLabel(
                "<b>Bienvenue !</b> Trois réglages avant de commencer : "
                "1) collez la clé d'API, 2) reliez chaque cinéma au service des séances, "
                "3) vérifiez l'avance d'affichage du mur (onglet Général)."
            )
            intro.setWordWrap(True)
            lay.addWidget(intro)
        self.tabs = QTabWidget()
        self.tabs.addTab(self._key_tab(), "Clé d'API")
        self.tabs.addTab(self._cinemas_tab(), "Cinémas")
        self.tabs.addTab(self._videos_tab(), "Vidéos du mur")
        self.tabs.addTab(self._general_tab(), "Général")
        lay.addWidget(self.tabs, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Save).setText("Enregistrer")
        bb.button(QDialogButtonBox.Cancel).setText("Annuler")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    # --- Clé d'API ---
    def _key_tab(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        info = QLabel("La clé se crée gratuitement sur api-cinema.com (tableau de bord). "
                      "Elle est rangée dans le trousseau sécurisé de l'ordinateur.")
        info.setWordWrap(True)
        f.addRow(info)
        self.key = QLineEdit()
        self.key.setEchoMode(QLineEdit.Password)
        self.key.setPlaceholderText("ac_live_…")
        has = bool(get_api_key())
        self.key_state = QLabel("Une clé est déjà enregistrée." if has else "Aucune clé enregistrée.")
        f.addRow("Clé d'API :", self.key)
        row = QHBoxLayout()
        test = QPushButton("Tester")
        test.clicked.connect(self._test_key)
        row.addWidget(test)
        row.addWidget(self.key_state, 1)
        f.addRow("", row)
        return w

    def _test_key(self) -> None:
        key = self.key.text().strip() or get_api_key()
        self.key_state.setText("Test en cours…")

        def job():
            c = ApiCinemaClient(key)
            try:
                return c.check_key()
            finally:
                c.close()

        def ok(q):
            rest = f" — {q.remaining} recherches restantes cette semaine" if q.remaining is not None else ""
            self.key_state.setText(f"✔ La clé fonctionne{rest}.")
            self.state.quota = q

        def ko(e):
            self.key_state.setText("✖ La clé ne fonctionne pas.")
            show_error(self, e)

        run_task(job, on_done=ok, on_error=ko)

    # --- Cinémas ---
    def _cinemas_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(QLabel("Les cinémas apparaissent dans la feuille dans cet ordre. "
                             "Décochez « Mur d'images » pour un cinéma « NO AVP »."))
        self.cin = QTableWidget(0, 4)
        self.cin.setHorizontalHeaderLabels(["Nom dans le classeur", "Service des séances",
                                            "Mur d'images", "Avance (min)"])
        self.cin.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.cin.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.cin.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.cin.setSelectionMode(QAbstractItemView.SingleSelection)
        self.cin.verticalHeader().setVisible(False)
        lay.addWidget(self.cin, 1)
        row = QHBoxLayout()
        for label, fn in (("Ajouter…", self._add_cinema), ("Relier au service…", self._link),
                          ("Retirer", self._remove), ("▲ Monter", lambda: self._move(-1)),
                          ("▼ Descendre", lambda: self._move(1))):
            b = QPushButton(label)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        self.cin.itemChanged.connect(self._rename)
        self._fill_cinemas()
        return w

    def _fill_cinemas(self) -> None:
        self.cin.blockSignals(True)
        self.cin.setRowCount(0)
        for c in self.cfg.cinemas:
            r = self.cin.rowCount()
            self.cin.insertRow(r)
            name = QTableWidgetItem(c.name)
            self.cin.setItem(r, 0, name)
            linked = QTableWidgetItem(("✔ " + (c.api_label or "relié")) if c.api_id
                                      else ("—" if not c.has_wall else "⚠ non relié"))
            linked.setFlags(linked.flags() & ~Qt.ItemIsEditable)
            self.cin.setItem(r, 1, linked)
            box = QCheckBox()
            box.setChecked(c.has_wall)
            box.toggled.connect(lambda on, cc=c: (setattr(cc, "has_wall", on), self._fill_cinemas()))
            holder = QWidget()
            hl = QHBoxLayout(holder)
            hl.setContentsMargins(0, 0, 0, 0)
            hl.setAlignment(Qt.AlignCenter)
            hl.addWidget(box)
            self.cin.setCellWidget(r, 2, holder)
            spin = QSpinBox()
            spin.setRange(-1, 120)
            spin.setSpecialValueText("par défaut")
            spin.setValue(-1 if c.lead_minutes is None else c.lead_minutes)
            spin.valueChanged.connect(lambda v, cc=c: setattr(cc, "lead_minutes", None if v < 0 else v))
            self.cin.setCellWidget(r, 3, spin)
        self.cin.blockSignals(False)

    def _rename(self, item: QTableWidgetItem) -> None:
        if item.column() == 0 and 0 <= item.row() < len(self.cfg.cinemas):
            self.cfg.cinemas[item.row()].name = item.text().strip() or self.cfg.cinemas[item.row()].name

    def _current(self) -> int:
        r = self.cin.currentRow()
        return r if 0 <= r < len(self.cfg.cinemas) else -1

    def _add_cinema(self) -> None:
        name, ok = QInputDialog.getText(self, "Ajouter un cinéma",
                                        "Nom du cinéma tel qu'il doit apparaître dans le classeur :")
        if ok and name.strip():
            self.cfg.cinemas.append(CinemaConfig(name=name.strip()))
            self._fill_cinemas()
            self.cin.selectRow(len(self.cfg.cinemas) - 1)
            self._link()

    def _link(self) -> None:
        r = self._current()
        if r < 0:
            QMessageBox.information(self, "Relier", "Sélectionnez d'abord un cinéma dans la liste.")
            return
        if not (self.key.text().strip() or get_api_key()):
            QMessageBox.information(self, "Clé d'API", "Enregistrez d'abord la clé d'API (premier onglet).")
            return
        if self.key.text().strip():
            self._store_key()
        c = self.cfg.cinemas[r]
        query = c.name.split("(")[0].split(",")[0]
        for word in ("Pathé", "Pathe", "Europacorp", "Cinema", "Cinéma"):
            query = query.replace(word, "")
        dlg = CinemaSearchDialog(self, self.state, query.strip() or c.name)
        if dlg.exec() and dlg.result:
            c.api_id, c.api_label = dlg.result.id, dlg.result.label
            self._fill_cinemas()

    def _remove(self) -> None:
        r = self._current()
        if r >= 0 and QMessageBox.question(
            self, "Retirer", f"Retirer « {self.cfg.cinemas[r].name} » de la liste ?"
        ) == QMessageBox.Yes:
            del self.cfg.cinemas[r]
            self._fill_cinemas()

    def _move(self, delta: int) -> None:
        r = self._current()
        n = r + delta
        if r < 0 or not 0 <= n < len(self.cfg.cinemas):
            return
        cs = self.cfg.cinemas
        cs[r], cs[n] = cs[n], cs[r]
        self._fill_cinemas()
        self.cin.selectRow(n)

    # --- Vidéos du mur ---
    def _videos_tab(self) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        left = QVBoxLayout()
        left.addWidget(QLabel("<b>Bibliothèque de vidéos</b>"))
        self.videos = QListWidget()
        for v in self.cfg.contents:
            it = QListWidgetItem(v)
            it.setFlags(it.flags() | Qt.ItemIsEditable)
            self.videos.addItem(it)
        left.addWidget(self.videos, 1)
        row = QHBoxLayout()
        add = QPushButton("Ajouter")
        add.clicked.connect(self._add_video)
        rm = QPushButton("Retirer")
        rm.clicked.connect(lambda: self.videos.takeItem(self.videos.currentRow()))
        row.addWidget(add)
        row.addWidget(rm)
        left.addLayout(row)
        lay.addLayout(left, 1)

        right = QVBoxLayout()
        right.addWidget(QLabel("<b>Proposition selon le genre du film</b> "
                               "(genres séparés par des virgules)"))
        self.rules = QTableWidget(0, 2)
        self.rules.setHorizontalHeaderLabels(["Genres", "Vidéo proposée"])
        self.rules.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.rules.verticalHeader().setVisible(False)
        for rule in self.cfg.genre_rules:
            self._add_rule_row(", ".join(rule.genres), rule.content)
        right.addWidget(self.rules, 1)
        row2 = QHBoxLayout()
        b = QPushButton("Ajouter une règle")
        b.clicked.connect(lambda: self._add_rule_row("", self.cfg.fallback_content))
        row2.addWidget(b)
        b2 = QPushButton("Retirer la règle")
        b2.clicked.connect(lambda: self.rules.removeRow(self.rules.currentRow()))
        row2.addWidget(b2)
        right.addLayout(row2)
        fb = QHBoxLayout()
        fb.addWidget(QLabel("Sinon :"))
        self.fallback = QComboBox()
        self.fallback.addItems(self.cfg.contents)
        self.fallback.setCurrentText(self.cfg.fallback_content)
        fb.addWidget(self.fallback, 1)
        right.addLayout(fb)
        lay.addLayout(right, 2)
        return w

    def _add_video(self) -> None:
        it = QListWidgetItem("Nouvelle vidéo")
        it.setFlags(it.flags() | Qt.ItemIsEditable)
        self.videos.addItem(it)
        self.videos.editItem(it)

    def _add_rule_row(self, genres: str, content: str) -> None:
        r = self.rules.rowCount()
        self.rules.insertRow(r)
        self.rules.setItem(r, 0, QTableWidgetItem(genres))
        combo = QComboBox()
        combo.addItems(self.cfg.contents)
        combo.setCurrentText(content)
        self.rules.setCellWidget(r, 1, combo)

    # --- Général ---
    def _general_tab(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        self.region = QLineEdit(self.cfg.region)
        f.addRow("Région (cellule A3) :", self.region)
        self.lead = QSpinBox()
        self.lead.setRange(0, 120)
        self.lead.setSuffix(" min")
        self.lead.setValue(self.cfg.lead_minutes)
        f.addRow("Avance d'affichage avant chaque séance :", self.lead)
        expl = QLabel("Le mur affiche le film X minutes avant la séance, jusqu'à X minutes avant "
                      "la séance Dolby suivante, ou jusqu'à la fin de journée (eod).")
        expl.setWordWrap(True)
        expl.setStyleSheet("color:gray")
        f.addRow("", expl)
        self.all_day = QCheckBox("Écrire « All Day » quand un seul film est joué dans la journée")
        self.all_day.setChecked(self.cfg.all_day_enabled)
        f.addRow("", self.all_day)
        return w

    # --- Enregistrement ---
    def _store_key(self) -> bool:
        key = self.key.text().strip()
        if not key:
            return True
        try:
            set_api_key(key)
        except Exception:  # noqa: BLE001
            show_error(self, ValueError(
                "La clé n'a pas pu être rangée dans le trousseau de l'ordinateur."))
            return False
        self.key.clear()
        self.key_state.setText("Une clé est déjà enregistrée.")
        return True

    def accept(self) -> None:
        if not self._store_key():
            return
        contents = [self.videos.item(i).text().strip() for i in range(self.videos.count())]
        self.cfg.contents = [c for c in contents if c]
        rules = []
        for r in range(self.rules.rowCount()):
            g = self.rules.item(r, 0).text() if self.rules.item(r, 0) else ""
            genres = [x.strip() for x in g.split(",") if x.strip()]
            if genres:
                rules.append(GenreRule(genres=genres, content=self.rules.cellWidget(r, 1).currentText()))
        self.cfg.genre_rules = rules
        self.cfg.fallback_content = self.fallback.currentText()
        self.cfg.region = self.region.text().strip() or self.cfg.region
        self.cfg.lead_minutes = self.lead.value()
        self.cfg.all_day_enabled = self.all_day.isChecked()
        self.cfg.first_run_done = True
        self.state.config = self.cfg
        self.state.config.save()
        super().accept()

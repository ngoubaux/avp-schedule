"""Paramètres (et assistant du premier lancement)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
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

from pathlib import Path

from .. import service
from ..api.client import ApiCinemaClient, get_api_key, set_api_key
from ..config.settings import (
    COUNTRIES,
    CinemaConfig,
    GenreRule,
    cache_dir,
    export_bundle,
    import_bundle,
)
from .common import run_task, show_error
from .state import AppState


class CinemaSearchDialog(QDialog):
    """Relier un cinéma du classeur au service des séances, sans identifiant visible."""

    def __init__(self, parent, state: AppState, query: str, country: str = "FR"):
        super().__init__(parent)
        self.country = country
        self.setWindowTitle(f"Trouver le cinéma — {COUNTRIES.get(country, country)}")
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
                return client.search_cinemas(text, self.country)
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
                "1) collez la clé d'API, 2) vérifiez les régions (pays et classeur de chacune) "
                "et reliez leurs cinémas au service des séances, "
                "3) vérifiez l'avance d'affichage du mur (onglet Général)."
            )
            intro.setWordWrap(True)
            lay.addWidget(intro)
        self.edit_region = self.cfg.current().name  # région affichée dans l'onglet Cinémas
        self.tabs = QTabWidget()
        self.tabs.addTab(self._key_tab(), "Clé d'API")
        self.tabs.addTab(self._regions_tab(), "Régions")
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

    # --- Régions ---
    def show_tab(self, name: str) -> None:
        idx = {"key": 0, "regions": 1, "cinemas": 2, "videos": 3, "general": 4}.get(name, 0)
        self.tabs.setCurrentIndex(idx)

    def _regions_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        expl = QLabel("Une région = un classeur Excel et sa liste de cinémas. Le nom de la région "
                      "est écrit en haut de chaque feuille (cellule A3). Le pays sert à chercher "
                      "les séances.")
        expl.setWordWrap(True)
        lay.addWidget(expl)
        self.reg = QTableWidget(0, 4)
        self.reg.setHorizontalHeaderLabels(["Région", "Pays", "Classeur Excel", "Avance (min)"])
        self.reg.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.reg.setColumnWidth(0, 170)
        self.reg.setColumnWidth(1, 150)
        self.reg.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.reg.setSelectionMode(QAbstractItemView.SingleSelection)
        self.reg.verticalHeader().setVisible(False)
        self.reg.itemChanged.connect(self._rename_region)
        lay.addWidget(self.reg, 1)
        row = QHBoxLayout()
        for label, fn in (("Ajouter une région…", self._add_region),
                          ("Choisir le classeur…", self._choose_region_workbook),
                          ("Voir ses cinémas", self._show_region_cinemas),
                          ("Retirer", self._remove_region)):
            b = QPushButton(label)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        self._fill_regions()
        return w

    def _fill_regions(self) -> None:
        self.reg.blockSignals(True)
        self.reg.setRowCount(0)
        for reg in self.cfg.regions:
            r = self.reg.rowCount()
            self.reg.insertRow(r)
            self.reg.setItem(r, 0, QTableWidgetItem(reg.name))
            combo = QComboBox()
            for code, label in COUNTRIES.items():
                combo.addItem(label, code)
            combo.setCurrentIndex(max(0, combo.findData(reg.country)))
            combo.currentIndexChanged.connect(
                lambda _i, rg=reg, cb=combo: setattr(rg, "country", cb.currentData()))
            self.reg.setCellWidget(r, 1, combo)
            wb = QTableWidgetItem(reg.workbook_path.name if reg.workbook else "— aucun —")
            wb.setToolTip(reg.workbook or "")
            wb.setFlags(wb.flags() & ~Qt.ItemIsEditable)
            self.reg.setItem(r, 2, wb)
            spin = QSpinBox()
            spin.setRange(-1, 120)
            spin.setSpecialValueText("par défaut")
            spin.setValue(-1 if reg.lead_minutes is None else reg.lead_minutes)
            spin.valueChanged.connect(lambda v, rg=reg: setattr(rg, "lead_minutes", None if v < 0 else v))
            self.reg.setCellWidget(r, 3, spin)
        self.reg.blockSignals(False)

    def _selected_region(self):
        r = self.reg.currentRow()
        return self.cfg.regions[r] if 0 <= r < len(self.cfg.regions) else None

    def _rename_region(self, item: QTableWidgetItem) -> None:
        if item.column() != 0 or not 0 <= item.row() < len(self.cfg.regions):
            return
        reg = self.cfg.regions[item.row()]
        new = item.text().strip()
        if not new or (new != reg.name and self.cfg.get_region(new)):
            QMessageBox.information(self, "Nom de région", "Ce nom est vide ou déjà utilisé.")
            self._fill_regions()
            return
        if self.cfg.current_region == reg.name:
            self.cfg.current_region = new
        if self.edit_region == reg.name:
            self.edit_region = new
        reg.name = new
        self._fill_region_combo()

    def _add_region(self) -> None:
        name, ok = QInputDialog.getText(self, "Ajouter une région",
                                        "Nom de la région (écrit en haut de chaque feuille) :")
        if not ok or not name.strip():
            return
        country, ok = QInputDialog.getItem(self, "Pays", "Pays des cinémas de cette région :",
                                           list(COUNTRIES.values()), 0, False)
        if not ok:
            return
        code = next(k for k, v in COUNTRIES.items() if v == country)
        try:
            reg = self.cfg.add_region(name.strip(), code)
        except ValueError as e:
            QMessageBox.information(self, "Région", str(e))
            return
        self._fill_regions()
        self.reg.selectRow(len(self.cfg.regions) - 1)
        self._fill_region_combo()
        if QMessageBox.question(self, "Classeur",
                                f"Choisir maintenant le classeur Excel de « {reg.name} » ?") == QMessageBox.Yes:
            self._choose_region_workbook()

    def _choose_region_workbook(self) -> None:
        reg = self._selected_region()
        if reg is None:
            QMessageBox.information(self, "Classeur", "Sélectionnez d'abord une région.")
            return
        start = str(reg.workbook_path.parent) if reg.workbook else str(Path.home())
        path, _ = QFileDialog.getOpenFileName(self, f"Classeur de « {reg.name} »", start,
                                              "Classeurs Excel (*.xlsx)")
        if not path:
            return
        reg.workbook = path
        try:
            n = service.import_cinemas(Path(path), reg, self.cfg.contents)
            service.import_history(Path(path), self.cfg, self.state.catalog)
        except Exception as e:  # noqa: BLE001
            show_error(self, e)
            n = 0
        self._fill_regions()
        if n:
            QMessageBox.information(self, "Cinémas importés",
                                    f"{n} cinéma(s) repris de la dernière feuille du classeur. "
                                    "Reliez-les au service des séances dans l'onglet Cinémas.")
            self._show_region_cinemas()

    def _show_region_cinemas(self) -> None:
        reg = self._selected_region()
        if reg is None:
            return
        self.edit_region = reg.name
        self._fill_region_combo()
        self._fill_cinemas()
        self.show_tab("cinemas")

    def _remove_region(self) -> None:
        reg = self._selected_region()
        if reg is None:
            return
        if len(self.cfg.regions) == 1:
            QMessageBox.information(self, "Retirer", "Il faut garder au moins une région.")
            return
        if QMessageBox.question(
            self, "Retirer",
            f"Retirer la région « {reg.name} » et sa liste de cinémas ?\n"
            "Le classeur Excel n'est pas supprimé.",
        ) != QMessageBox.Yes:
            return
        self.cfg.regions.remove(reg)
        if self.cfg.current_region == reg.name:
            self.cfg.current_region = self.cfg.regions[0].name
        if self.edit_region == reg.name:
            self.edit_region = self.cfg.current().name
        self._fill_regions()
        self._fill_region_combo()
        self._fill_cinemas()

    # --- Cinémas ---
    def _cinemas_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        top = QHBoxLayout()
        top.addWidget(QLabel("<b>Région :</b>"))
        self.cin_region = QComboBox()
        self.cin_region.currentTextChanged.connect(self._cin_region_changed)
        top.addWidget(self.cin_region)
        top.addStretch(1)
        lay.addLayout(top)
        lay.addWidget(QLabel("Cette liste est reprise chaque semaine, dans cet ordre, pour la "
                             "feuille de la région. Décochez « Mur d'images » pour un cinéma "
                             "« NO AVP »."))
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
        self._fill_region_combo()
        self._fill_cinemas()
        return w

    def _region(self):
        return self.cfg.get_region(self.edit_region) or self.cfg.current()

    def _cins(self):
        return self._region().cinemas

    def _fill_region_combo(self) -> None:
        self.cin_region.blockSignals(True)
        self.cin_region.clear()
        self.cin_region.addItems([r.name for r in self.cfg.regions])
        self.cin_region.setCurrentText(self._region().name)
        self.cin_region.blockSignals(False)

    def _cin_region_changed(self, name: str) -> None:
        if name:
            self.edit_region = name
            self._fill_cinemas()

    def _fill_cinemas(self) -> None:
        self.cin.blockSignals(True)
        self.cin.setRowCount(0)
        for c in self._cins():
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
        cins = self._cins()
        if item.column() == 0 and 0 <= item.row() < len(cins):
            cins[item.row()].name = item.text().strip() or cins[item.row()].name

    def _current(self) -> int:
        r = self.cin.currentRow()
        return r if 0 <= r < len(self._cins()) else -1

    def _add_cinema(self) -> None:
        name, ok = QInputDialog.getText(self, "Ajouter un cinéma",
                                        "Nom du cinéma tel qu'il doit apparaître dans le classeur :")
        if ok and name.strip():
            self._cins().append(CinemaConfig(name=name.strip()))
            self._fill_cinemas()
            self.cin.selectRow(len(self._cins()) - 1)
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
        c = self._cins()[r]
        query = c.name.split("(")[0].split(",")[0]
        for word in ("Pathé", "Pathe", "Europacorp", "Cinema", "Cinéma"):
            query = query.replace(word, "")
        dlg = CinemaSearchDialog(self, self.state, query.strip() or c.name, self._region().country)
        if dlg.exec() and dlg.result:
            c.api_id, c.api_label = dlg.result.id, dlg.result.label
            self._fill_cinemas()

    def _remove(self) -> None:
        r = self._current()
        if r >= 0 and QMessageBox.question(
            self, "Retirer", f"Retirer « {self._cins()[r].name} » de la liste ?"
        ) == QMessageBox.Yes:
            del self._cins()[r]
            self._fill_cinemas()

    def _move(self, delta: int) -> None:
        r = self._current()
        n = r + delta
        if r < 0 or not 0 <= n < len(self._cins()):
            return
        cs = self._cins()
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
        self.lead = QSpinBox()
        self.lead.setRange(0, 120)
        self.lead.setSuffix(" min")
        self.lead.setValue(self.cfg.lead_minutes)
        f.addRow("Avance d'affichage par défaut :", self.lead)
        expl = QLabel("Le mur affiche le film X minutes avant la séance, jusqu'à X minutes avant "
                      "la séance Dolby suivante, ou jusqu'à la fin de journée (eod). Cette valeur "
                      "peut être changée pour une région (onglet Régions) ou un cinéma "
                      "(onglet Cinémas).")
        expl.setWordWrap(True)
        expl.setStyleSheet("color:gray")
        f.addRow("", expl)
        self.all_day = QCheckBox("Écrire « All Day » quand un seul film est joué dans la journée")
        self.all_day.setChecked(self.cfg.all_day_enabled)
        f.addRow("", self.all_day)

        f.addRow(QLabel("<br><b>Partager la configuration</b>"))
        share = QLabel("Pour installer l'outil sur un autre ordinateur sans tout refaire : exportez "
                       "la configuration (régions, cinémas reliés, vidéos, films déjà choisis), puis "
                       "importez-la sur l'autre poste. La clé d'API n'est pas incluse.")
        share.setWordWrap(True)
        share.setStyleSheet("color:gray")
        f.addRow(share)
        row = QHBoxLayout()
        exp = QPushButton("Exporter la configuration…")
        exp.clicked.connect(self._export)
        imp = QPushButton("Importer une configuration…")
        imp.clicked.connect(self._import)
        row.addWidget(exp)
        row.addWidget(imp)
        row.addStretch(1)
        f.addRow(row)
        return w

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Exporter la configuration",
                                              str(Path.home() / "AVP Schedule - configuration.avp"),
                                              "Configuration AVP Schedule (*.avp)")
        if not path:
            return
        try:
            export_bundle(Path(path), self.cfg, self.state.catalog)
        except Exception as e:  # noqa: BLE001
            show_error(self, e)
            return
        QMessageBox.information(self, "Configuration exportée", f"Fichier créé :\n{path}")

    def _import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Importer une configuration", str(Path.home()),
                                              "Configuration AVP Schedule (*.avp)")
        if not path:
            return
        try:
            cfg, catalog = import_bundle(Path(path))
        except Exception:  # noqa: BLE001
            show_error(self, ValueError("Ce fichier n'est pas une configuration AVP Schedule valide."))
            return
        # Les classeurs sont propres à chaque ordinateur : à rechoisir.
        for reg in cfg.regions:
            reg.workbook = None
        self.cfg = cfg
        self.state.catalog.films.update(catalog.films)
        self.state.catalog.history.update(catalog.history)
        self.state.catalog.history_titles.update(catalog.history_titles)
        self.state.catalog.save()
        self.edit_region = self.cfg.current().name
        self._fill_regions()
        self._fill_region_combo()
        self._fill_cinemas()
        self.lead.setValue(self.cfg.lead_minutes)
        self.all_day.setChecked(self.cfg.all_day_enabled)
        QMessageBox.information(
            self, "Configuration importée",
            f"{len(cfg.regions)} région(s) importée(s). Choisissez maintenant le classeur Excel "
            "de chaque région (onglet Régions), puis cliquez sur Enregistrer.")
        self.show_tab("regions")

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
        names = [r.name.strip() for r in self.cfg.regions]
        if any(not n for n in names) or len(set(names)) != len(names):
            QMessageBox.information(self, "Régions", "Chaque région doit avoir un nom différent.")
            self.show_tab("regions")
            return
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
        self.cfg.lead_minutes = self.lead.value()
        self.cfg.all_day_enabled = self.all_day.isChecked()
        self.cfg.first_run_done = True
        self.state.config = self.cfg
        self.state.config.save()
        super().accept()

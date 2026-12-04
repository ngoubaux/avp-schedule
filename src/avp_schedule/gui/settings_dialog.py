"""Paramètres (et assistant du premier lancement)."""

from __future__ import annotations

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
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
from datetime import date, timedelta

from ..api.client import DOLBY, ApiCinemaClient, clear_cache, get_api_key, set_api_key
from ..config.settings import (
    AUTO,
    COUNTRIES,
    MANUAL,
    CinemaConfig,
    GenreRule,
    cache_dir,
    export_bundle,
    import_bundle,
)
from ..domain import countries
from .common import run_task, show_error
from .links import edit_cinema_link
from .state import AppState
from ..i18n import LANGUAGES, tr


DAYS_FR = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]


def country_combo(region, cinema: CinemaConfig, on_change=None) -> QComboBox:
    """Liste des pays pour un cinéma (le pays deviné est présélectionné)."""
    combo = QComboBox()
    for code in countries.sorted_codes():
        combo.addItem(countries.name(code), code)
        if not countries.is_covered(code):
            combo.setItemData(combo.count() - 1, tr("Pays non couvert par le service des séances : saisie manuelle"),
                              Qt.ToolTipRole)
    combo.setCurrentIndex(max(0, combo.findData(region.country_of(cinema))))
    combo.setToolTip(tr("Pays du cinéma : recherche dans le service des séances et jour de début de sa semaine de cinéma"))

    def changed(_i):
        cinema.country = combo.currentData()
        if on_change:
            on_change()

    combo.currentIndexChanged.connect(changed)
    return combo


class RoomDialog(QDialog):
    """Salle Dolby Cinema d'un cinéma : détection (une requête) et choix du repérage."""

    def __init__(self, parent, cinema: CinemaConfig):
        super().__init__(parent)
        self.cinema = cinema
        self.setWindowTitle(tr("Salle Dolby — {name}", name=cinema.name))
        self.resize(560, 460)
        lay = QVBoxLayout(self)
        expl = QLabel(tr("Cochez <b>seulement</b> la ou les salles dont les séances doivent remonter dans le planning du mur : la salle <b>Dolby Cinema</b>, pas les salles Atmos ni Dolby Vision. Les séances des autres salles sont ignorées.<br>« Détecter » liste les salles publiées demain par le cinéma, avec leur format (une requête au service)."))
        expl.setWordWrap(True)
        lay.addWidget(expl)
        row = QHBoxLayout()
        self.detect_btn = QPushButton(tr("Détecter"))
        self.detect_btn.clicked.connect(self._detect)
        row.addWidget(self.detect_btn)
        self.status = QLabel()
        self.status.setStyleSheet("color:gray")
        row.addWidget(self.status, 1)
        lay.addLayout(row)
        self.list = QListWidget()
        for room in cinema.dolby_rooms:
            self._add(room, "", 0, True)
        lay.addWidget(self.list, 1)
        add = QPushButton(tr("Ajouter une salle à la main…"))
        add.clicked.connect(self._add_manual)
        lay.addWidget(add, 0, Qt.AlignLeft)
        self.by_format = QCheckBox(tr("Le cinéma annonce le format Dolby de ses séances (recommandé)"))
        self.by_format.setChecked(cinema.select_by != "room")
        lay.addWidget(self.by_format)
        note = QLabel(tr("Coché : séances au format Dolby, dans les salles cochées seulement. Décoché : toutes les séances des salles cochées, quel que soit le format annoncé (cinéma qui ne publie pas le format ; un peu plus de requêtes). Aucune salle cochée : toutes les séances au format Dolby."))
        note.setWordWrap(True)
        note.setStyleSheet("color:gray")
        lay.addWidget(note)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(tr("Enregistrer"))
        bb.button(QDialogButtonBox.Cancel).setText(tr("Annuler"))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _add(self, room: str, fmt: str, n: int, checked: bool) -> None:
        for i in range(self.list.count()):
            if self.list.item(i).data(Qt.UserRole) == room:
                return
        label = room + (tr("   — {n} séance(s), format {fmt}", n=n, fmt=fmt) if n else "")
        it = QListWidgetItem(label)
        it.setData(Qt.UserRole, room)
        it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
        it.setCheckState(Qt.Checked if checked else Qt.Unchecked)
        self.list.addItem(it)

    def _add_manual(self) -> None:
        name, ok = QInputDialog.getText(self, tr("Salle"), tr("Nom de la salle, tel que le cinéma le publie :"))
        if ok and name.strip():
            self._add(name.strip(), "", 0, True)

    def _detect(self) -> None:
        self.status.setText(tr("Interrogation du service…"))
        self.detect_btn.setEnabled(False)
        cid = self.cinema.api_id

        def job():
            c = ApiCinemaClient(get_api_key(), cache_dir=cache_dir())
            try:
                return c.cinema_rooms(cid, date.today() + timedelta(days=1))
            finally:
                c.close()

        def ok(rooms):
            self.detect_btn.setEnabled(True)
            if not rooms:
                self.status.setText(tr("Ce cinéma ne publie pas ses salles : repérage par le format seulement."))
                return
            dolby = [r for r, f, _ in rooms if f == DOLBY]
            named = [r for r, _, _ in rooms if "dolby cinema" in " ".join(r.lower().split())]
            preset = set(named) if named else (set(dolby) if len(set(dolby)) == 1 else set())
            already = bool(self.cinema.dolby_rooms)
            for room, fmt, n in rooms:
                self._add(room, fmt, n, (room in preset) and not already)
            if preset and not already:
                self.status.setText(tr("Salle Dolby Cinema pré-cochée : vérifiez, puis Enregistrer."))
            elif len(set(dolby)) > 1:
                self.status.setText(tr("Plusieurs salles annoncent du Dolby : cochez seulement la salle Dolby Cinema."))
            else:
                self.status.setText(tr("{v} salle(s) publiée(s).", v=len(rooms)))

        def ko(e):
            self.detect_btn.setEnabled(True)
            self.status.setText("")
            show_error(self, e)

        run_task(job, on_done=ok, on_error=ko)

    def accept(self) -> None:
        rooms = [self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())
                 if self.list.item(i).checkState() == Qt.Checked]
        if not self.by_format.isChecked() and not rooms:
            QMessageBox.information(self, tr("Salle Dolby"), tr("Cochez au moins une salle : sans format annoncé, seule la salle permet de repérer les séances."))
            return
        self.cinema.dolby_rooms = rooms
        self.cinema.select_by = "format" if self.by_format.isChecked() else "room"
        if rooms:
            self.cinema.room_warning = None
        super().accept()


class CinemaSearchDialog(QDialog):
    """Relier un cinéma du classeur au service des séances, sans identifiant visible."""

    def __init__(self, parent, state: AppState, query: str, country: str = "FR"):
        super().__init__(parent)
        self.country = country
        self.setWindowTitle(tr("Trouver le cinéma — {v}", v=tr(COUNTRIES.get(country, country))))
        self.resize(520, 420)
        self.state = state
        self.result = None
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr("Tapez une partie du nom ou de la ville, puis cliquez sur Rechercher.")))
        row = QHBoxLayout()
        self.country_combo = QComboBox()
        for code, label in COUNTRIES.items():
            self.country_combo.addItem(tr(label), code)
        self.country_combo.setCurrentIndex(max(0, self.country_combo.findData(country)))
        self.country_combo.currentIndexChanged.connect(
            lambda _i: setattr(self, "country", self.country_combo.currentData()))
        row.addWidget(self.country_combo)
        self.q = QLineEdit(query)
        self.q.returnPressed.connect(self.search)
        row.addWidget(self.q, 1)
        b = QPushButton(tr("Rechercher"))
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
        bb.button(QDialogButtonBox.Ok).setText(tr("Choisir ce cinéma"))
        bb.button(QDialogButtonBox.Cancel).setText(tr("Annuler"))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def search(self) -> None:
        text = self.q.text().strip()
        if not text:
            return
        self.status.setText(tr("Recherche…"))
        self.list.clear()

        def job():
            client = ApiCinemaClient(get_api_key(), cache_dir=cache_dir())
            try:
                return client.search_cinemas(text, self.country)
            finally:
                client.close()

        run_task(job, on_done=self._found, on_error=self._failed)

    def _found(self, cinemas) -> None:
        self.status.setText(tr("{v} cinéma(s) trouvé(s).", v=len(cinemas)) if cinemas
                            else tr("Aucun cinéma trouvé : essayez un mot plus court (ex. « Massy »)."))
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
        self.setWindowTitle(tr("Paramètres") if not first_run else tr("Bienvenue — premiers réglages"))
        self.resize(1050, 600)
        lay = QVBoxLayout(self)
        if first_run:
            intro = QLabel(
                tr("<b>Bienvenue !</b> Trois réglages avant de commencer : 1) collez la clé d'API, 2) vérifiez les régions (pays et classeur de chacune) et reliez leurs cinémas au service des séances, 3) vérifiez l'avance d'affichage du mur (onglet Général).")
            )
            intro.setWordWrap(True)
            lay.addWidget(intro)
        self.edit_region = self.cfg.current().name  # région affichée dans l'onglet Cinémas
        self.tabs = QTabWidget()
        self.tabs.addTab(self._key_tab(), tr("Clé d'API"))
        self.tabs.addTab(self._regions_tab(), tr("Régions"))
        self.tabs.addTab(self._cinemas_tab(), tr("Cinémas"))
        self.tabs.addTab(self._videos_tab(), tr("Vidéos du mur"))
        self.tabs.addTab(self._general_tab(), tr("Général"))
        lay.addWidget(self.tabs, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Save).setText(tr("Enregistrer"))
        bb.button(QDialogButtonBox.Cancel).setText(tr("Annuler"))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    # --- Clé d'API ---
    def _key_tab(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        info = QLabel(tr("La clé se crée gratuitement sur api-cinema.com (tableau de bord). Elle est rangée dans le trousseau sécurisé de l'ordinateur."))
        info.setWordWrap(True)
        f.addRow(info)
        self.key = QLineEdit()
        self.key.setEchoMode(QLineEdit.Password)
        self.key.setPlaceholderText(tr("ac_live_…"))
        has = bool(get_api_key())
        self.key_state = QLabel(tr("Une clé est déjà enregistrée.") if has else tr("Aucune clé enregistrée."))
        f.addRow(tr("Clé d'API :"), self.key)
        row = QHBoxLayout()
        test = QPushButton(tr("Tester"))
        test.clicked.connect(self._test_key)
        row.addWidget(test)
        row.addWidget(self.key_state, 1)
        f.addRow("", row)
        return w

    def _test_key(self) -> None:
        key = self.key.text().strip() or get_api_key()
        self.key_state.setText(tr("Test en cours…"))

        def job():
            c = ApiCinemaClient(key)
            try:
                return c.check_key()
            finally:
                c.close()

        def ok(q):
            rest = tr(" — {remaining} recherches restantes cette semaine", remaining=q.remaining) if q.remaining is not None else ""
            self.key_state.setText(tr("✔ La clé fonctionne{rest}.", rest=rest))
            self.state.quota = q
            self.state.api_ok, self.state.network_problem = True, None

        def ko(e):
            self.key_state.setText(tr("✖ La clé ne fonctionne pas."))
            self.state.note_error(e)
            show_error(self, e)

        run_task(job, on_done=ok, on_error=ko)

    # --- Régions ---
    def show_tab(self, name: str) -> None:
        idx = {"key": 0, "regions": 1, "cinemas": 2, "videos": 3, "general": 4}.get(name, 0)
        self.tabs.setCurrentIndex(idx)

    def _regions_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        expl = QLabel(tr("Une région = un classeur Excel, ses sections (titres de blocs dans la feuille, ex. « EMEA », « USA ») et leurs cinémas, qui peuvent être de plusieurs pays : le pays de chaque cinéma se règle dans l'onglet Cinémas (il est deviné d'après son site). Le pays par défaut sert à chercher un nouveau cinéma. Le début de semaine (mercredi, jeudi…) et les sections sont repris du classeur quand vous le choisissez."))
        expl.setWordWrap(True)
        lay.addWidget(expl)
        self.reg = QTableWidget(0, 6)
        self.reg.setHorizontalHeaderLabels([tr("Région"), tr("Pays par défaut"), tr("Classeur Excel"),
                                            tr("Début de semaine"), tr("Avance (min)"), tr("Pays des cinémas")])
        self.reg.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        self.reg.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.reg.setColumnWidth(0, 170)
        self.reg.setColumnWidth(1, 150)
        self.reg.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.reg.setSelectionMode(QAbstractItemView.SingleSelection)
        self.reg.verticalHeader().setVisible(False)
        self.reg.itemChanged.connect(self._rename_region)
        lay.addWidget(self.reg, 1)
        row = QHBoxLayout()
        for label, fn in ((tr("Ajouter une région…"), self._add_region),
                          (tr("Choisir le classeur…"), self._choose_region_workbook),
                          (tr("Voir ses cinémas"), self._show_region_cinemas),
                          (tr("Retirer"), self._remove_region)):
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
                combo.addItem(tr(label), code)
            combo.setCurrentIndex(max(0, combo.findData(reg.country)))
            combo.currentIndexChanged.connect(
                lambda _i, rg=reg, cb=combo: setattr(rg, "country", cb.currentData()))
            self.reg.setCellWidget(r, 1, combo)
            wb = QTableWidgetItem(reg.workbook_path.name if reg.workbook else tr("— aucun —"))
            wb.setToolTip(reg.workbook or "")
            wb.setFlags(wb.flags() & ~Qt.ItemIsEditable)
            self.reg.setItem(r, 2, wb)
            day = QComboBox()
            for code, label in enumerate(tr(d) for d in DAYS_FR):
                day.addItem(label, code)
            day.setCurrentIndex(reg.week_start_day)
            day.currentIndexChanged.connect(
                lambda _i, rg=reg, cb=day: setattr(rg, "week_start_day", cb.currentData()))
            self.reg.setCellWidget(r, 3, day)
            spin = QSpinBox()
            spin.setRange(-1, 120)
            spin.setSpecialValueText(tr("par défaut"))
            spin.setValue(-1 if reg.lead_minutes is None else reg.lead_minutes)
            spin.valueChanged.connect(lambda v, rg=reg: setattr(rg, "lead_minutes", None if v < 0 else v))
            self.reg.setCellWidget(r, 4, spin)
            found = reg.countries()
            item = QTableWidgetItem(countries.names(found) if found else "—")
            item.setToolTip("\n".join(f"{countries.name(k)} : {sum(reg.country_of(c) == k for c in reg.cinemas)}"
                                       for k in found))
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            self.reg.setItem(r, 5, item)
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
            QMessageBox.information(self, tr("Nom de région"), tr("Ce nom est vide ou déjà utilisé."))
            self._fill_regions()
            return
        if self.cfg.current_region == reg.name:
            self.cfg.current_region = new
        if self.edit_region == reg.name:
            self.edit_region = new
        reg.name = new
        self._fill_region_combo()

    def _add_region(self) -> None:
        name, ok = QInputDialog.getText(self, tr("Ajouter une région"),
                                        tr("Nom de la région (écrit en haut de chaque feuille) :"))
        if not ok or not name.strip():
            return
        labels = [tr(v) for v in COUNTRIES.values()]
        country, ok = QInputDialog.getItem(self, tr("Pays"), tr("Pays des cinémas de cette région :"),
                                           labels, 0, False)
        if not ok:
            return
        code = list(COUNTRIES)[labels.index(country)]
        try:
            reg = self.cfg.add_region(name.strip(), code)
        except ValueError as e:
            QMessageBox.information(self, tr("Région"), str(e))
            return
        self._fill_regions()
        self.reg.selectRow(len(self.cfg.regions) - 1)
        self._fill_region_combo()
        if QMessageBox.question(self, tr("Classeur"),
                                tr("Choisir maintenant le classeur Excel de « {name} » ?", name=reg.name)) == QMessageBox.Yes:
            self._choose_region_workbook()

    def _choose_region_workbook(self) -> None:
        reg = self._selected_region()
        if reg is None:
            QMessageBox.information(self, tr("Classeur"), tr("Sélectionnez d'abord une région."))
            return
        start = str(reg.workbook_path.parent) if reg.workbook else str(Path.home())
        path, _ = QFileDialog.getOpenFileName(self, tr("Classeur de « {name} »", name=reg.name), start,
                                              tr("Classeurs Excel (*.xlsx)"))
        if not path:
            return
        reg.workbook = path
        try:
            n = service.import_cinemas(Path(path), reg, self.cfg.contents, self.cfg)
            service.import_history(Path(path), self.cfg, self.state.catalog)
        except Exception as e:  # noqa: BLE001
            show_error(self, e)
            n = 0
        self._fill_regions()
        if n:
            QMessageBox.information(self, tr("Cinémas importés"),
                                    tr("{n} cinéma(s) repris de la dernière feuille du classeur. Reliez-les au service des séances dans l'onglet Cinémas.", n=n))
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
            QMessageBox.information(self, tr("Retirer"), tr("Il faut garder au moins une région."))
            return
        if QMessageBox.question(
            self, tr("Retirer"),
            tr("Retirer la région « {name} » et sa liste de cinémas ?\nLe classeur Excel n'est pas supprimé.", name=reg.name),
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
        top.addWidget(QLabel(tr("<b>Région :</b>")))
        self.cin_region = QComboBox()
        self.cin_region.currentTextChanged.connect(self._cin_region_changed)
        top.addWidget(self.cin_region)
        top.addSpacing(16)
        top.addWidget(QLabel(tr("<b>Section :</b>")))
        self.cin_section = QComboBox()
        self.cin_section.setToolTip(tr("Titre de bloc dans la feuille (ex. « EMEA », « USA »)"))
        self.cin_section.currentIndexChanged.connect(lambda _i: self._fill_cinemas())
        top.addWidget(self.cin_section)
        manage = QPushButton(tr("Gérer les sections…"))
        manage.clicked.connect(self._manage_sections)
        top.addWidget(manage)
        top.addStretch(1)
        lay.addLayout(top)
        expl = QLabel(tr("Cette liste est reprise chaque semaine, dans cet ordre. « Automatique » : horaires calculés avec le service des séances (cinéma relié). « Saisie manuelle » : la ligne est préparée, l'équipe complète les horaires. Décochez « Mur » pour un cinéma « NO AVP ». Double-cliquez sur un site pour modifier son lien (ex. page filtrée sur les séances Dolby)."))
        expl.setWordWrap(True)
        lay.addWidget(expl)
        self.cin = QTableWidget(0, 8)
        self.cin.setHorizontalHeaderLabels([tr("Nom dans le classeur"), tr("Mode"), tr("Service des séances"),
                                            tr("Salle Dolby"), tr("Site web (pour vérifier)"), tr("Mur"),
                                            tr("Avance (min)"), tr("Pays")])
        self.cin.setColumnWidth(7, 170)
        hh = self.cin.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        hh.setSectionResizeMode(4, QHeaderView.Stretch)
        self.cin.setColumnWidth(1, 150)
        self.cin.setColumnWidth(3, 170)
        self.cin.setColumnWidth(5, 50)
        self.cin.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.cin.setSelectionMode(QAbstractItemView.SingleSelection)
        self.cin.verticalHeader().setVisible(False)
        self.cin.itemDoubleClicked.connect(self._cinema_double_click)
        lay.addWidget(self.cin, 1)
        row = QHBoxLayout()
        for label, fn in ((tr("Ajouter…"), self._add_cinema), (tr("Relier au service…"), self._link),
                          (tr("Salle Dolby…"), self._detect_room),
                          (tr("Modifier le lien…"), self._edit_link),
                          (tr("Ouvrir le site"), self._open_site), (tr("Changer de section…"), self._move_section),
                          (tr("Retirer"), self._remove), ("▲", lambda: self._move(-1)),
                          ("▼", lambda: self._move(1))):
            b = QPushButton(label)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        self.cin.itemChanged.connect(self._cinema_edited)
        self._fill_region_combo()
        self._fill_cinemas()
        return w

    def _region(self):
        return self.cfg.get_region(self.edit_region) or self.cfg.current()

    def _section(self):
        reg = self._region()
        if not reg.sections:
            reg.ensure_section()
        i = self.cin_section.currentIndex() if hasattr(self, "cin_section") else 0
        return reg.sections[i] if 0 <= i < len(reg.sections) else reg.sections[0]

    def _cins(self) -> list[CinemaConfig]:
        """Liste modifiable des cinémas de la section affichée."""
        return self._section().cinemas

    def _fill_region_combo(self) -> None:
        self.cin_region.blockSignals(True)
        self.cin_region.clear()
        self.cin_region.addItems([r.name for r in self.cfg.regions])
        self.cin_region.setCurrentText(self._region().name)
        self.cin_region.blockSignals(False)
        self._fill_section_combo()

    def _fill_section_combo(self, select: int = 0) -> None:
        reg = self._region()
        if not reg.sections:
            reg.ensure_section()
        self.cin_section.blockSignals(True)
        self.cin_section.clear()
        for sec in reg.sections:
            self.cin_section.addItem(f"{sec.name}  ({len(sec.cinemas)})")
        self.cin_section.setCurrentIndex(min(select, len(reg.sections) - 1))
        self.cin_section.blockSignals(False)

    def _cin_region_changed(self, name: str) -> None:
        if name:
            self.edit_region = name
            self._fill_section_combo()
            self._fill_cinemas()

    def _fill_cinemas(self) -> None:
        self.cin.blockSignals(True)
        self.cin.setRowCount(0)
        for c in self._cins():
            r = self.cin.rowCount()
            self.cin.insertRow(r)
            self.cin.setItem(r, 0, QTableWidgetItem(c.name))
            mode = QComboBox()
            mode.addItem(tr("Automatique"), AUTO)
            mode.addItem(tr("Saisie manuelle"), MANUAL)
            mode.setCurrentIndex(0 if c.mode == AUTO else 1)
            mode.setEnabled(c.has_wall)
            mode.currentIndexChanged.connect(
                lambda _i, cc=c, cb=mode: (setattr(cc, "mode", cb.currentData()), self._fill_cinemas()))
            self.cin.setCellWidget(r, 1, mode)
            if not c.has_wall:
                status = "—"
            elif c.mode == MANUAL:
                status = tr("saisie à la main") + (tr(" (relié : {api_label})", api_label=c.api_label) if c.api_id else "")
            elif c.api_id:
                status = "✔ " + (c.api_label or tr("relié"))
            else:
                status = tr("⚠ non relié : sera en saisie manuelle")
            linked = QTableWidgetItem(status)
            linked.setFlags(linked.flags() & ~Qt.ItemIsEditable)
            self.cin.setItem(r, 2, linked)
            if c.dolby_rooms:
                room_text = ", ".join(c.dolby_rooms) + (tr("  (sans format)") if c.by_room else "")
            elif c.is_auto:
                room_text = tr("toutes salles Dolby — à préciser")
            else:
                room_text = ""
            room = QTableWidgetItem(room_text)
            room.setToolTip(tr("Salle(s) dont les séances remontent (la salle Dolby Cinema, pas les salles Atmos ni Dolby Vision). Double-clic ou « Salle Dolby… » pour la choisir."))
            room.setFlags(room.flags() & ~Qt.ItemIsEditable)
            self.cin.setItem(r, 3, room)
            site = QTableWidgetItem(c.url or tr("— ajouter un lien —"))
            site.setToolTip(tr("{v}\nDouble-clic : modifier le lien", v=c.url or 'Aucun site'))
            site.setFlags(site.flags() & ~Qt.ItemIsEditable)
            self.cin.setItem(r, 4, site)
            box = QCheckBox()
            box.setChecked(c.has_wall)
            box.toggled.connect(lambda on, cc=c: (setattr(cc, "has_wall", on), self._fill_cinemas()))
            holder = QWidget()
            hl = QHBoxLayout(holder)
            hl.setContentsMargins(0, 0, 0, 0)
            hl.setAlignment(Qt.AlignCenter)
            hl.addWidget(box)
            self.cin.setCellWidget(r, 5, holder)
            spin = QSpinBox()
            spin.setRange(-1, 120)
            spin.setSpecialValueText(tr("par défaut"))
            spin.setValue(-1 if c.lead_minutes is None else c.lead_minutes)
            spin.valueChanged.connect(lambda v, cc=c: setattr(cc, "lead_minutes", None if v < 0 else v))
            self.cin.setCellWidget(r, 6, spin)
            self.cin.setCellWidget(r, 7, country_combo(self._region(), c))
        self.cin.blockSignals(False)

    def _cinema_edited(self, item: QTableWidgetItem) -> None:
        cins = self._cins()
        if not 0 <= item.row() < len(cins):
            return
        c = cins[item.row()]
        if item.column() == 0:
            c.name = item.text().strip() or c.name

    def _cinema_double_click(self, item: QTableWidgetItem) -> None:
        if item.column() == 4:
            self._edit_link()
        elif item.column() == 3:
            self._detect_room()

    def _detect_room(self) -> None:
        r = self._current()
        if r < 0:
            QMessageBox.information(self, tr("Salle Dolby"), tr("Sélectionnez d'abord un cinéma dans la liste."))
            return
        c = self._cins()[r]
        if not c.api_id:
            QMessageBox.information(self, tr("Salle Dolby"), tr("Reliez d'abord ce cinéma au service des séances."))
            return
        if RoomDialog(self, c).exec():
            self._fill_cinemas()

    def _edit_link(self) -> None:
        r = self._current()
        if r < 0:
            QMessageBox.information(self, tr("Site web"), tr("Sélectionnez d'abord un cinéma dans la liste."))
            return
        if edit_cinema_link(self, self.cfg, self._cins()[r]):
            self._fill_cinemas()
            self.cin.selectRow(r)

    def _open_site(self) -> None:
        r = self._current()
        if r < 0:
            return
        url = self._cins()[r].url
        if url:
            QDesktopServices.openUrl(QUrl(url))
        else:
            QMessageBox.information(self, tr("Site web"), tr("Aucun site n'est renseigné pour ce cinéma. Collez son adresse dans la colonne « Site web »."))

    def _current(self) -> int:
        r = self.cin.currentRow()
        return r if 0 <= r < len(self._cins()) else -1

    def _add_cinema(self) -> None:
        name, ok = QInputDialog.getText(self, tr("Ajouter un cinéma"),
                                        tr("Nom du cinéma tel qu'il doit apparaître dans le classeur :"))
        if ok and name.strip():
            self._cins().append(CinemaConfig(name=name.strip(), mode=MANUAL))
            self._fill_cinemas()
            self._fill_section_combo(self.cin_section.currentIndex())
            self.cin.selectRow(len(self._cins()) - 1)
            if QMessageBox.question(self, tr("Relier au service"),
                                    tr("Ce cinéma est-il dans un pays couvert par le service des séances (France, Allemagne, Royaume-Uni, États-Unis, Australie) ? Le relier maintenant ?")) == QMessageBox.Yes:
                self._link()

    def _link(self) -> None:
        r = self._current()
        if r < 0:
            QMessageBox.information(self, tr("Relier"), tr("Sélectionnez d'abord un cinéma dans la liste."))
            return
        if not (self.key.text().strip() or get_api_key()):
            QMessageBox.information(self, tr("Clé d'API"), tr("Enregistrez d'abord la clé d'API (premier onglet)."))
            return
        if self.key.text().strip():
            self._store_key()
        c = self._cins()[r]
        query = c.name.split("(")[0].split(",")[0].replace("NEW:", "")
        for word in ("Pathé", "Pathe", "Europacorp", "Cinema", "Cinéma", "AMC"):
            query = query.replace(word, "")
        country = self._region().country_of(c)
        if not countries.is_covered(country):
            if QMessageBox.question(self, tr("Relier"), tr("{country} n'est pas couvert par le service des séances : ce cinéma reste en saisie manuelle. Chercher quand même dans un pays couvert ?", country=countries.name(country))) != QMessageBox.Yes:
                return
            country = self._region().country
        dlg = CinemaSearchDialog(self, self.state, query.strip() or c.name, country)
        if dlg.exec() and dlg.result:
            c.api_id, c.api_label = dlg.result.id, dlg.result.label
            c.country = dlg.result.country or dlg.country
            c.mode = AUTO
            c.url = c.url or self.cfg.apply_link_rules(dlg.result.website)
            self._fill_cinemas()

    def _remove(self) -> None:
        r = self._current()
        if r >= 0 and QMessageBox.question(
            self, tr("Retirer"), tr("Retirer « {name} » de la liste ?", name=self._cins()[r].name)
        ) == QMessageBox.Yes:
            del self._cins()[r]
            self._fill_cinemas()
            self._fill_section_combo(self.cin_section.currentIndex())

    def _move(self, delta: int) -> None:
        r = self._current()
        n = r + delta
        if r < 0 or not 0 <= n < len(self._cins()):
            return
        cs = self._cins()
        cs[r], cs[n] = cs[n], cs[r]
        self._fill_cinemas()
        self.cin.selectRow(n)

    def _move_section(self) -> None:
        r = self._current()
        reg = self._region()
        if r < 0 or len(reg.sections) < 2:
            QMessageBox.information(self, tr("Section"), tr("Sélectionnez un cinéma ; il faut au moins deux sections."))
            return
        names = [s.name for s in reg.sections]
        target, ok = QInputDialog.getItem(self, tr("Changer de section"), tr("Nouvelle section :"), names,
                                          self.cin_section.currentIndex(), False)
        if not ok:
            return
        c = self._cins().pop(r)
        reg.sections[names.index(target)].cinemas.append(c)
        self._fill_section_combo(self.cin_section.currentIndex())
        self._fill_cinemas()

    def _manage_sections(self) -> None:
        reg = self._region()
        actions = [tr("Ajouter une section"), tr("Renommer la section affichée"),
                   tr("Monter la section affichée"), tr("Retirer la section affichée (si vide)")]
        choice, ok = QInputDialog.getItem(self, tr("Sections"), tr("Sections de « {name} » :", name=reg.name),
                                          actions, 0, False)
        if not ok:
            return
        i = self.cin_section.currentIndex()
        sec = self._section()
        if choice == actions[0]:
            name, ok = QInputDialog.getText(self, tr("Ajouter une section"),
                                            tr("Titre de la section, tel qu'il apparaît dans la feuille :"))
            if ok and name.strip():
                reg.ensure_section(name.strip())
                i = len(reg.sections) - 1
        elif choice == actions[1]:
            name, ok = QInputDialog.getText(self, tr("Renommer"), tr("Nouveau titre :"), text=sec.name)
            if ok and name.strip():
                sec.name = name.strip()
        elif choice == actions[2] and i > 0:
            reg.sections[i - 1], reg.sections[i] = reg.sections[i], reg.sections[i - 1]
            i -= 1
        elif choice == actions[3]:
            if sec.cinemas or len(reg.sections) == 1:
                QMessageBox.information(self, tr("Section"), tr("Seule une section vide peut être retirée, et il en faut au moins une."))
            else:
                reg.sections.remove(sec)
                i = 0
        self._fill_section_combo(i)
        self._fill_cinemas()

    # --- Vidéos du mur ---
    def _videos_tab(self) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        left = QVBoxLayout()
        left.addWidget(QLabel(tr("<b>Bibliothèque de vidéos</b>")))
        self.videos = QListWidget()
        for v in self.cfg.contents:
            it = QListWidgetItem(v)
            it.setFlags(it.flags() | Qt.ItemIsEditable)
            self.videos.addItem(it)
        self._video_names = list(self.cfg.contents)
        self._video_renames: dict[str, str] = {}  # ancien nom → nouveau (reporté aux films)
        self.videos.itemChanged.connect(lambda _it: self._videos_changed())
        left.addWidget(self.videos, 1)
        hint = QLabel(tr("Double-cliquez sur une vidéo pour la renommer."))
        hint.setStyleSheet("color:gray")
        left.addWidget(hint)
        row = QHBoxLayout()
        add = QPushButton(tr("Ajouter"))
        add.clicked.connect(self._add_video)
        rm = QPushButton(tr("Retirer"))
        rm.clicked.connect(self._remove_video)
        row.addWidget(add)
        row.addWidget(rm)
        left.addLayout(row)
        lay.addLayout(left, 1)

        right = QVBoxLayout()
        right.addWidget(QLabel(tr("<b>Proposition selon le genre du film</b> (genres séparés par des virgules)")))
        self.rules = QTableWidget(0, 2)
        self.rules.setHorizontalHeaderLabels([tr("Genres"), tr("Vidéo proposée")])
        self.rules.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.rules.verticalHeader().setVisible(False)
        for rule in self.cfg.genre_rules:
            self._add_rule_row(", ".join(rule.genres), rule.content)
        right.addWidget(self.rules, 1)
        row2 = QHBoxLayout()
        b = QPushButton(tr("Ajouter une règle"))
        b.clicked.connect(lambda: self._add_rule_row("", self.fallback.currentText()))
        row2.addWidget(b)
        b2 = QPushButton(tr("Retirer la règle"))
        b2.clicked.connect(lambda: self.rules.removeRow(self.rules.currentRow()))
        row2.addWidget(b2)
        right.addLayout(row2)
        fb = QHBoxLayout()
        fb.addWidget(QLabel(tr("Sinon :")))
        self.fallback = QComboBox()
        self.fallback.addItems(self.cfg.contents)
        self.fallback.setCurrentText(self.cfg.fallback_content)
        fb.addWidget(self.fallback, 1)
        right.addLayout(fb)
        lay.addLayout(right, 2)
        return w

    def _video_list(self) -> list[str]:
        names = [self.videos.item(i).text().strip() for i in range(self.videos.count())]
        return [n for n in names if n]

    def _add_video(self) -> None:
        self.videos.blockSignals(True)
        it = QListWidgetItem(tr("Nouvelle vidéo"))
        it.setFlags(it.flags() | Qt.ItemIsEditable)
        self.videos.addItem(it)
        self.videos.blockSignals(False)
        self._videos_changed()
        self.videos.setCurrentItem(it)
        self.videos.editItem(it)

    def _remove_video(self) -> None:
        row = self.videos.currentRow()
        if row < 0:
            return
        self.videos.takeItem(row)
        self._videos_changed()

    def _videos_changed(self) -> None:
        """Met à jour toutes les listes qui proposent une vidéo (règles, « Sinon »)."""
        names = self._video_list()
        old = self._video_names
        renames: dict[str, str] = {}
        if len(names) == len(old):
            renames = {o: n for o, n in zip(old, names) if o != n}
        for o, n in renames.items():
            # Renommages successifs : « A » → « B » → « C » donne « A » → « C ».
            for k, v in list(self._video_renames.items()):
                if v == o:
                    self._video_renames[k] = n
            self._video_renames.setdefault(o, n)
        self._video_names = names

        def refill(combo: QComboBox) -> None:
            current = renames.get(combo.currentText(), combo.currentText())
            combo.blockSignals(True)
            combo.clear()
            combo.addItems(names)
            combo.setCurrentText(current if current in names else (names[0] if names else ""))
            combo.blockSignals(False)

        for r in range(self.rules.rowCount()):
            refill(self.rules.cellWidget(r, 1))
        refill(self.fallback)

    def _add_rule_row(self, genres: str, content: str) -> None:
        r = self.rules.rowCount()
        self.rules.insertRow(r)
        self.rules.setItem(r, 0, QTableWidgetItem(genres))
        combo = QComboBox()
        names = self._video_list() if hasattr(self, "videos") else list(self.cfg.contents)
        combo.addItems(names)
        combo.setCurrentText(content if content in names else (names[0] if names else ""))
        self.rules.setCellWidget(r, 1, combo)

    # --- Général ---
    def _general_tab(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        self.lead = QSpinBox()
        self.lead.setRange(0, 120)
        self.lead.setSuffix(" min")
        self.lead.setValue(self.cfg.lead_minutes)
        f.addRow(tr("Avance d'affichage par défaut :"), self.lead)
        expl = QLabel(tr("Le mur affiche le film X minutes avant la séance, jusqu'à X minutes avant la séance Dolby suivante, ou jusqu'à la fin de journée (eod). Cette valeur peut être changée pour une région (onglet Régions) ou un cinéma (onglet Cinémas)."))
        expl.setWordWrap(True)
        expl.setStyleSheet("color:gray")
        f.addRow("", expl)
        self.all_day = QCheckBox(tr("Écrire « All Day » quand un seul film est joué dans la journée"))
        self.all_day.setChecked(self.cfg.all_day_enabled)
        f.addRow("", self.all_day)
        self.language = QComboBox()
        self.language.addItem(tr("Langue du système"), None)
        for code, label in LANGUAGES.items():
            self.language.addItem(label, code)
        self.language.setCurrentIndex(max(0, self.language.findData(self.cfg.language)))
        f.addRow(tr("Langue de l'interface :"), self.language)
        self.user_name = QLineEdit(self.cfg.display_name())
        self.user_name.setPlaceholderText(tr("facultatif : pour « Bonjour Marie » à l'accueil"))
        self.user_name.setToolTip(tr("Repris du compte de l'ordinateur. Corrigez-le, ou effacez-le pour un simple « Bonjour »."))
        f.addRow(tr("Votre prénom :"), self.user_name)
        self.theme = QComboBox()
        for code, label in (("system", tr("Comme le système")), ("light", tr("Clair")), ("dark", tr("Sombre"))):
            self.theme.addItem(label, code)
        self.theme.setCurrentIndex(max(0, self.theme.findData(self.cfg.theme)))
        f.addRow(tr("Apparence :"), self.theme)
        self.font_scale = QComboBox()
        for value, label in ((0.9, tr("Petit")), (1.0, tr("Normal")), (1.15, tr("Grand")), (1.3, tr("Très grand"))):
            self.font_scale.addItem(label, value)
        idx = min(range(self.font_scale.count()), key=lambda i: abs(self.font_scale.itemData(i) - self.cfg.font_scale))
        self.font_scale.setCurrentIndex(idx)
        f.addRow(tr("Taille du texte :"), self.font_scale)
        lang_note = QLabel(tr("Le classeur Excel et le PDF à partager restent toujours en anglais."))
        lang_note.setStyleSheet("color:gray")
        f.addRow("", lang_note)
        self.check_updates = QCheckBox(tr("Vérifier au démarrage s'il existe une nouvelle version"))
        self.check_updates.setChecked(self.cfg.check_updates)
        f.addRow(tr("Mises à jour :"), self.check_updates)

        cache_row = QHBoxLayout()
        clear = QPushButton(tr("Vider le cache des séances"))
        clear.setToolTip(tr("Les séances sont gardées en mémoire pour économiser les requêtes. Videz le cache si un programme semble ne pas se mettre à jour."))
        clear.clicked.connect(self._clear_cache)
        cache_row.addWidget(clear)
        cache_row.addStretch(1)
        f.addRow(tr("Séances en mémoire :"), cache_row)

        f.addRow(QLabel(tr("<br><b>Partager la configuration</b>")))
        share = QLabel(tr("Pour installer l'outil sur un autre ordinateur sans tout refaire : exportez la configuration (régions, cinémas reliés, vidéos, films déjà choisis), puis importez-la sur l'autre poste. La clé d'API n'est pas incluse."))
        share.setWordWrap(True)
        share.setStyleSheet("color:gray")
        f.addRow(share)
        row = QHBoxLayout()
        exp = QPushButton(tr("Exporter la configuration…"))
        exp.clicked.connect(self._export)
        imp = QPushButton(tr("Importer une configuration…"))
        imp.clicked.connect(self._import)
        row.addWidget(exp)
        row.addWidget(imp)
        row.addStretch(1)
        f.addRow(row)
        return w

    def _clear_cache(self) -> None:
        n = clear_cache(cache_dir())
        QMessageBox.information(self, tr("Cache vidé"), tr("{n} fichier(s) supprimé(s). Les séances seront redemandées au service à la prochaine préparation.", n=n))

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, tr("Exporter la configuration"),
                                              str(Path.home() / tr("AVP Schedule - configuration.avp")),
                                              tr("Configuration AVP Schedule (*.avp)"))
        if not path:
            return
        try:
            export_bundle(Path(path), self.cfg, self.state.catalog)
        except Exception as e:  # noqa: BLE001
            show_error(self, e)
            return
        QMessageBox.information(self, tr("Configuration exportée"), tr("Fichier créé :\n{path}", path=path))

    def _import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, tr("Importer une configuration"), str(Path.home()),
                                              tr("Configuration AVP Schedule (*.avp)"))
        if not path:
            return
        try:
            cfg, catalog = import_bundle(Path(path))
        except Exception:  # noqa: BLE001
            show_error(self, ValueError(tr("Ce fichier n'est pas une configuration AVP Schedule valide.")))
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
            self, tr("Configuration importée"),
            tr("{v} région(s) importée(s). Choisissez maintenant le classeur Excel de chaque région (onglet Régions), puis cliquez sur Enregistrer.", v=len(cfg.regions)))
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
                tr("La clé n'a pas pu être rangée dans le trousseau de l'ordinateur.")))
            return False
        self.key.clear()
        self.key_state.setText(tr("Une clé est déjà enregistrée."))
        return True

    def accept(self) -> None:
        names = [r.name.strip() for r in self.cfg.regions]
        if any(not n for n in names) or len(set(names)) != len(names):
            QMessageBox.information(self, tr("Régions"), tr("Chaque région doit avoir un nom différent."))
            self.show_tab("regions")
            return
        if not self._store_key():
            return
        self.cfg.contents = self._video_list()
        # Vidéo renommée : les films déjà validés suivent.
        for old, new in self._video_renames.items():
            if old != new and new in self.cfg.contents:
                for entry in self.state.catalog.films.values():
                    if entry.content == old:
                        entry.content = new
                for k, v in list(self.state.catalog.history.items()):
                    if v == old:
                        self.state.catalog.history[k] = new
        if self._video_renames:
            self.state.catalog.save()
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
        self.cfg.check_updates = self.check_updates.isChecked()
        self.cfg.language = self.language.currentData()
        typed = self.user_name.text().strip()
        if self.cfg.user_name is not None or typed != self.cfg.display_name():
            self.cfg.user_name = typed  # choix explicite (y compris effacé : plus de prénom)
        self.cfg.theme = self.theme.currentData()
        self.cfg.font_scale = self.font_scale.currentData()
        self.cfg.first_run_done = True
        self.state.config = self.cfg
        self.state.config.save()
        super().accept()

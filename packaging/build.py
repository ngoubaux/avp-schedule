"""Construit l'application autonome pour le système courant.

    python packaging/build.py

Résultat : dist/AVP Schedule.exe (Windows) ou dist/AVP Schedule.app (macOS).
"""

import os
import sys
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parents[1]

args = [
    str(ROOT / "packaging" / "launcher.py"),
    "--name", "AVP Schedule",
    "--windowed",
    "--noconfirm",
    "--clean",
    "--paths", str(ROOT / "src"),
    "--icon", str(ROOT / "src" / "avp_schedule" / "resources" / "icon.png"),
    "--add-data", f"{ROOT / 'src' / 'avp_schedule' / 'resources'}{os.pathsep}avp_schedule/resources",
    # Trousseaux du système pour la clé d'API.
    "--collect-submodules", "keyring.backends",
    # Certificats du système (Windows, macOS), indispensables derrière un proxy d'entreprise.
    "--hidden-import", "truststore",
    # Icônes SVG de l'interface (et flèches des listes déroulantes).
    "--hidden-import", "PySide6.QtSvg",
    "--copy-metadata", "keyring",
    # Modules Qt inutiles : exécutable plus léger.
    *[a for m in ("QtWebEngineCore", "QtWebEngineWidgets", "QtQuick", "QtQml", "Qt3DCore",
                  "QtMultimedia", "QtPdf", "QtCharts", "QtDataVisualization")
      for a in ("--exclude-module", f"PySide6.{m}")],
]
if sys.platform == "win32":
    args.append("--onefile")
if sys.platform == "darwin":
    args += ["--osx-bundle-identifier", "fr.avp.schedule"]

PyInstaller.__main__.run(args)

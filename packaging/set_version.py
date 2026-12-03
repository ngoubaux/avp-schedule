"""Écrit le numéro de version dans le code avant la construction d'une release.

    python packaging/set_version.py 0.3.1

Appelé par le workflow sur un tag ``vX.Y.Z`` : l'application affiche et compare
ainsi toujours la version de la release qui la contient (vérification des mises
à jour), même si le numéro du code n'a pas été changé à la main.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(version: str) -> None:
    if not re.fullmatch(r"\d+(\.\d+){1,3}", version):
        sys.exit(f"Numéro de version invalide : {version!r} (attendu par ex. 0.3.1)")
    init = ROOT / "src" / "avp_schedule" / "__init__.py"
    text = re.sub(r'__version__ = "[^"]*"', f'__version__ = "{version}"', init.read_text(encoding="utf-8"))
    init.write_text(text, encoding="utf-8")
    proj = ROOT / "pyproject.toml"
    text = re.sub(r'(?m)^version = "[^"]*"', f'version = "{version}"', proj.read_text(encoding="utf-8"), count=1)
    proj.write_text(text, encoding="utf-8")
    print(f"Version {version}")


if __name__ == "__main__":
    main(sys.argv[1])

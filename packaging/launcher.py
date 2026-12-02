"""Point d'entrée de l'exécutable autonome (PyInstaller)."""

import sys

from avp_schedule.gui.app import main

if __name__ == "__main__":
    sys.exit(main())

"""Gemeinsames: Wurzel im Suchpfad und das Zeitlimit für AppTest."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))          # unter Last (parallele Läufe) reichen 180 s nicht immer

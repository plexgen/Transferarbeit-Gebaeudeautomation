"""Hilfsmodul für die MQTT-Integrationstests: macht src/ importierbar (wie tests/bridge/_pfad.py)."""

import logging
import sys
from pathlib import Path

# Erwartete Fehlermeldungen der Module nicht auf der Konsole ausgeben (assertLogs funktioniert weiterhin).
logging.getLogger("common").addHandler(logging.NullHandler())
logging.getLogger("bridge").addHandler(logging.NullHandler())

PROJEKT = Path(__file__).resolve().parents[2]
SRC = PROJEKT / "src"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

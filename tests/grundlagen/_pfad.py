"""Hilfsmodul für die Tests: macht src/ importierbar und stellt Pfade bereit."""

import logging
import sys
from pathlib import Path

# Erwartete Fehlermeldungen der Module nicht auf der Konsole ausgeben (assertLogs funktioniert weiterhin).
logging.getLogger("common").addHandler(logging.NullHandler())

PROJEKT = Path(__file__).resolve().parents[2]
SRC = PROJEKT / "src"
ORIGINAL = PROJEKT / "original"
ORIGINAL_SIMULATOR = ORIGINAL / "hallenbad_mit_filterfehler_Teams.py"
ORIGINAL_BRIDGE = ORIGINAL / "knx_mqtt_bridge_etsprojekt_licht_dimmer_jalousie_rollladen.py"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def original_lesen(pfad):
    """Originaldateien werden ausschliesslich gelesen."""
    return Path(pfad).read_text(encoding="utf-8")

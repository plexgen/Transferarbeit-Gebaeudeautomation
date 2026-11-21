"""Hilfsmodul für die Simulator-Tests: macht src/ importierbar und stellt Pfade bereit."""

import logging
import sys
from pathlib import Path

PROJEKT = Path(__file__).resolve().parents[2]
SRC = PROJEKT / "src"
HIER = Path(__file__).resolve().parent
ORIGINAL_SIMULATOR = PROJEKT / "original" / "hallenbad_mit_filterfehler_Teams.py"
SIMULATOR = SRC / "simulator" / "hallenbad.py"
FAKE_START = HIER / "_fake_start.py"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

logging.getLogger("common").addHandler(logging.NullHandler())


def original_lesen():
    """Die Originaldatei wird ausschliesslich gelesen."""
    return ORIGINAL_SIMULATOR.read_text(encoding="utf-8")

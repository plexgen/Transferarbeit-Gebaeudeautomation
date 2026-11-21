"""Hilfsmodul für die Tests der Prozessverwaltung: macht src/ importierbar und stellt Pfade bereit."""

import logging
import subprocess
import sys
from pathlib import Path

PROJEKT = Path(__file__).resolve().parents[2]
SRC = PROJEKT / "src"
HIER = Path(__file__).resolve().parent
FAKE_SIMULATOR = HIER / "_fake_simulator.py"
SIMULATOR_FAKE_MQTT = PROJEKT / "tests" / "simulator" / "_fake_start.py"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

logging.getLogger("common").addHandler(logging.NullHandler())
logging.getLogger("dozent").addHandler(logging.NullHandler())
logging.getLogger("dozent").propagate = False


def pid_laeuft(pid):
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH", "/FO", "CSV"],
                         capture_output=True, text=True, errors="replace").stdout
    return f'"{pid}"' in out

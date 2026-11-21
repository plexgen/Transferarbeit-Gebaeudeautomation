"""
Startet den Simulator als eigenen Prozess mit nachgebildetem Paho-Client.
Alle MQTT-Aufrufe werden als JSON-Zeilen in die Datei aus AP4_FAKE_LOG geschrieben.

    python -B tests/simulator/_fake_start.py <Simulator-Argumente>
"""

import sys

import _pfad  # noqa: F401  (src im Suchpfad)
import _fake_mqtt
from common import mqtt_hilfe

mqtt_hilfe.mqtt.Client = _fake_mqtt.FakeClient   # nur in diesem Testprozess

from simulator import hallenbad  # noqa: E402

if __name__ == "__main__":
    sys.exit(hallenbad.main(sys.argv[1:]))

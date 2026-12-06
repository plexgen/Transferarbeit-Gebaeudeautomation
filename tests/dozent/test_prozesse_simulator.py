"""
Prozessverwaltung mit dem echten Simulator src/simulator/hallenbad.py (ohne Netzwerk):
- A19: 10 Teams, MQTT nachgebildet (tests/simulator/_fake_start.py)
- A20: nicht erreichbarer Broker 127.0.0.1:1 → Exit-Code 2 → Neustarts → fehler
"""

import json
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

import _pfad
from dozent.prozesse import SimulatorVerwaltung, Zeiten


def warte(bedingung, sekunden=20):
    ende = time.time() + sekunden
    while time.time() < ende:
        if bedingung():
            return True
        time.sleep(0.05)
    return bedingung()


class TestEchterSimulator(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap5_sim_")
        self.ordner = Path(self._tmp.name)

    def tearDown(self):
        self.assertFalse([t.name for t in threading.enumerate() if t.name.startswith("sim-team")])
        self._tmp.cleanup()

    def test_zehn_teams_fake_mqtt(self):                                  # A19
        def befehl(konfig):   # eigene Protokolldatei pro Team (gleichzeitiges Schreiben in eine Datei vermeiden)
            return [sys.executable, "-B", str(_pfad.HIER / "_sim_fake_mqtt.py"),
                    str(self.ordner / f"mqtt{konfig.team}.jsonl"), *konfig.argumente()]
        v = SimulatorVerwaltung(befehl_bauer=befehl, atexit_registrieren=False,
                                zeiten=Zeiten(start_bestaetigung=2.0, takt=0.05))
        try:
            for nr in range(1, 11):
                self.assertTrue(v.starten({"team": nr, "broker": "broker.test", "intervall": 0.2, "seed": nr})["ok"])
            self.assertTrue(warte(lambda: all(s["zustand"] == "laeuft" for s in v.status()["daten"]), 30))
            # Die Startzeile mit dem Zufallsstartwert kann bei 10 gleichzeitigen Starts später kommen
            # als die (im Test verkürzte) Bestätigungsfrist von 2 s – darauf warten statt sofort prüfen.
            self.assertTrue(warte(lambda: all(s["seed"] is not None for s in v.status()["daten"]), 30))
            self.assertEqual([s["seed"] for s in v.status()["daten"]], list(range(1, 11)))
            time.sleep(1.0)
        finally:
            t0 = time.perf_counter()
            e = v.herunterfahren()
            dauer = time.perf_counter() - t0
        self.assertTrue(e["ok"])
        self.assertEqual(sorted(e["daten"]["gestoppt"]), list(range(1, 11)))
        self.assertEqual((e["daten"]["erzwungen"], e["daten"]["nicht_beendet"]), ([], []))
        self.assertEqual({s["exit_code"] for s in v.status()["daten"]}, {0})
        self.assertLess(dauer, 10)
        for n in range(1, 11):
            eintraege = [json.loads(z) for z in (self.ordner / f"mqtt{n}.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual([x["art"] for x in eintraege][-3:], ["publish", "disconnect", "loop_stop"], f"Team {n}")
            self.assertEqual((eintraege[-3]["topic"], eintraege[-3]["payload"]),
                             (f"B-TGA-23-T-a/team{n}/simulator/status", "offline"))
        ausgabe = " ".join(x["text"] for x in v.ausgabe(3, 200)["daten"])
        self.assertIn("STARTING SIMULATOR FOR TEAM 3", ausgabe)
        self.assertIn("stop über stdin", ausgabe)

    def test_broker_nicht_erreichbar_exit2(self):                         # A20
        v = SimulatorVerwaltung(atexit_registrieren=False,      # echter Befehlsaufbau (simulator_befehl)
                                zeiten=Zeiten(neustart_wartezeiten=(0.2, 0.2, 0.2), team_versatz=0.1, takt=0.05))
        self.assertTrue(v.starten({"team": 4, "broker": "127.0.0.1", "port": 1})["ok"])
        self.assertTrue(warte(lambda: v.status()["daten"][3]["zustand"] == "fehler", 60))
        s = v.status()["daten"][3]
        self.assertEqual((s["starts"], s["exit_code"], s["versuch"]), (4, 2, 3))
        self.assertIn("keine Verbindung zum MQTT-Broker 127.0.0.1:1", s["meldung"])
        ausgabe = " ".join(x["text"] for x in v.ausgabe(4, 200)["daten"])
        self.assertIn("FEHLER:", ausgabe)
        self.assertIn("Versuch 3 von 3", ausgabe)
        v.herunterfahren()


if __name__ == "__main__":
    unittest.main()

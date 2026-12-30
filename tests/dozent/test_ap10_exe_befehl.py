"""
AP10: Simulatorbefehl im Entwicklungs- und im EXE-Betrieb, Betriebsarten des Startskripts scripts/exe_dozent.py.

Offline: keine Verbindung zu einem Broker. Der Prozesstest verbindet nur zu 127.0.0.1 auf einem freien Port
(Verbindung verweigert, Simulator endet mit Exit-Code 2).
"""

import importlib.util
import inspect
import io
import json
import os
import socket
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

import _pfad
from dozent import prozesse
from dozent.prozesse import EXE_MODUS_SIMULATOR, SimulatorKonfig, SimulatorVerwaltung, simulator_befehl

STARTSKRIPT = _pfad.PROJEKT / "scripts" / "exe_dozent.py"
EXE_MIT_LEERZEICHEN = r"C:\Program Files\GA Test Ordner\dozent.exe"


def startskript_laden():
    spec = importlib.util.spec_from_file_location("exe_dozent_test", STARTSKRIPT)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def konfig(**kw):
    werte = dict(team=4, broker="broker.test", port=1884, basis="Kurs A", seed=4711,
                 startwerte={"temp_wasser": 27.5, "co2": 600})
    werte.update(kw)
    return SimulatorKonfig.aus(werte)


def freier_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class TestSimulatorBefehl(unittest.TestCase):

    def test_entwicklungsbetrieb_unveraendert(self):
        k = konfig()
        self.assertFalse(getattr(sys, "frozen", False))
        befehl = simulator_befehl(k)
        self.assertEqual(befehl[:3], [sys.executable, "-B", str(prozesse.SIMULATOR_SKRIPT)])
        self.assertEqual(befehl[3:], k.argumente())
        self.assertNotIn("--modus", befehl)

    def test_exe_betrieb_startet_sich_selbst_als_simulator(self):
        k = konfig()
        with mock.patch.object(sys, "frozen", True, create=True), \
                mock.patch.object(sys, "executable", EXE_MIT_LEERZEICHEN):
            befehl = simulator_befehl(k)
        self.assertEqual(befehl[:3], [EXE_MIT_LEERZEICHEN, "--modus", "simulator"])
        self.assertEqual(befehl[3:], k.argumente())
        self.assertEqual(tuple(befehl[1:3]), EXE_MODUS_SIMULATOR)

    def test_exe_betrieb_ohne_skript_und_entwicklungspfade(self):
        with mock.patch.object(sys, "frozen", True, create=True), \
                mock.patch.object(sys, "executable", EXE_MIT_LEERZEICHEN):
            befehl = simulator_befehl(konfig())
        self.assertNotIn("-B", befehl)
        self.assertFalse([a for a in befehl if a.endswith(".py")], befehl)
        self.assertFalse([a for a in befehl if str(_pfad.SRC) in a or str(_pfad.PROJEKT) in a], befehl)

    def test_kein_ap10_abbruch_mehr(self):
        with mock.patch.object(sys, "frozen", True, create=True):
            simulator_befehl(konfig())                  # früher: RuntimeError «noch nicht umgesetzt (AP10)»

    def test_leerzeichen_bleiben_ein_argument(self):
        k = konfig()
        with mock.patch.object(sys, "frozen", True, create=True), \
                mock.patch.object(sys, "executable", EXE_MIT_LEERZEICHEN):
            befehl = simulator_befehl(k)
        zeile = subprocess.list2cmdline(befehl)
        self.assertTrue(zeile.startswith(f'"{EXE_MIT_LEERZEICHEN}" --modus simulator 4 '), zeile)
        self.assertEqual(befehl[befehl.index("--basis") + 1], "Kurs A")
        startwerte = befehl[befehl.index("--startwerte") + 1]
        self.assertIn(" ", startwerte)
        self.assertEqual(json.loads(startwerte), {"temp_wasser": 27.5, "co2": 600})

    def test_verwaltung_verwendet_den_befehl(self):
        standard = inspect.signature(SimulatorVerwaltung.__init__).parameters["befehl_bauer"].default
        self.assertIs(standard, simulator_befehl)


class TestStartskriptBetriebsarten(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.s = startskript_laden()

    def test_modus_stimmt_mit_prozessverwaltung_ueberein(self):
        self.assertEqual((self.s.MODUS, self.s.MODUS_SIMULATOR), EXE_MODUS_SIMULATOR)

    def test_simulator_erhaelt_genau_die_argumente(self):
        args = konfig().argumente()
        self.assertEqual(self.s.betriebsart([*EXE_MODUS_SIMULATOR, *args]), ("simulator", args))

    def test_ohne_modus_dozenten_anwendung(self):
        self.assertEqual(self.s.betriebsart([]), ("dozent", []))
        self.assertEqual(self.s.betriebsart(["--db", r"C:\Daten mit Leerzeichen\x.db", "--debug"]),
                         ("dozent", ["--db", r"C:\Daten mit Leerzeichen\x.db", "--debug"]))

    def test_modus_nur_als_erstes_argument(self):
        self.assertEqual(self.s.betriebsart(["--debug", "--modus", "simulator"])[0], "dozent")

    def test_unbekannter_oder_fehlender_modus(self):
        for argv in (["--modus"], ["--modus", "bridge"], ["--modus", "Simulator"]):
            with self.subTest(argv=argv):
                with self.assertRaises(ValueError):
                    self.s.betriebsart(argv)
                fehler = io.StringIO()
                with mock.patch.object(sys, "stderr", fehler):
                    self.assertEqual(self.s.main(argv), self.s.EXIT_ARGUMENTE)
                self.assertIn("unbekannte Betriebsart", fehler.getvalue())

    def test_fehlende_stroeme_werden_ersetzt(self):
        with mock.patch.object(sys, "stdout", None), mock.patch.object(sys, "stderr", None), \
                mock.patch.object(sys, "stdin", None):
            self.s.stroeme_sichern()
            ersetzt = (sys.stdin, sys.stdout, sys.stderr)
            print("geht ins Leere")
            for strom in ersetzt:
                self.assertIsNotNone(strom)
            for strom in ersetzt:
                strom.close()


class TestStartskriptProzess(unittest.TestCase):
    """Echter Prozess: Startskript im Simulatormodus mit dem Befehl, den die Prozessverwaltung in der EXE baut."""

    def test_simulatormodus_im_echten_prozess(self):
        k = konfig(broker="127.0.0.1", port=freier_port(), team=3)
        with mock.patch.object(sys, "frozen", True, create=True), \
                mock.patch.object(sys, "executable", EXE_MIT_LEERZEICHEN):
            exe_befehl = simulator_befehl(k)
        # die EXE wird durch «python -B scripts/exe_dozent.py» ersetzt; die übrigen Argumente bleiben gleich
        befehl = [sys.executable, "-B", str(STARTSKRIPT), *exe_befehl[1:]]
        lauf = subprocess.run(befehl, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=60, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.assertIn("STARTING SIMULATOR FOR TEAM 3", lauf.stdout)
        self.assertIn("Zufallsstartwert: 4711", lauf.stdout)
        self.assertIn(f"Broker: 127.0.0.1:{k.port}", lauf.stdout)
        self.assertIn("MQTT PREFIX: Kurs A/team3/hallenbad", lauf.stdout)        # Basis mit Leerzeichen ganz übergeben
        self.assertIn("nicht erreichbar", lauf.stdout)
        self.assertEqual(lauf.returncode, 2, lauf.stdout + lauf.stderr)


if __name__ == "__main__":
    unittest.main()

"""
AP7.5b: Programmeinstieg python -m bridge.gui (bridge.gui.__main__.main) mit echter Tk-Instanz und lokaler
Attrappen-Bridge (P11). Exit-Codes wie die Konsole; die Konsole selbst bleibt unverändert (tests/bridge/test_main).
"""

import io
import json
import signal
import tempfile
import threading
import tkinter as tk
import unittest
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from unittest import mock

import _pfad  # noqa: F401
from bridge.diagnose import DiagnoseAbbild
from bridge.gui import __main__ as gui_einstieg
from bridge.gui import fenster as fm
from bridge.knx_kanal import KnxVersionFehler

TEAM = 3

try:
    _probe = tk.Tk()
    _probe.destroy()
    TK_GRUND = ""
except tk.TclError as e:
    TK_GRUND = f"keine Tk-Bildschirmsitzung: {e}"


class FakeVermittler:
    def abbild(self):
        return DiagnoseAbbild(zeit=0.0, protokoll=(), monitor=(), zaehler=MappingProxyType({}),
                              komponenten=MappingProxyType({}), verbindungen=MappingProxyType({}))

    def aktive_konfiguration(self):
        return None


def bridge_klasse(erfasst, start_fehler=None, ok=True):
    class FakeBridge:
        def __init__(self, konfiguration, ordner, *, hinweise=()):
            self.konfiguration, self.ordner, self.hinweise = konfiguration, ordner, hinweise
            self.vermittler, self.laeuft = FakeVermittler(), False
            self.beenden_aufrufe = 0
            erfasst.append(self)

        def starten(self):
            if start_fehler is not None:
                raise start_fehler
            self.laeuft = True

        def beenden(self):
            self.beenden_aufrufe += 1
            self.laeuft = False
            return SimpleNamespace(ok=ok, fehler=())
    return FakeBridge


@unittest.skipIf(TK_GRUND, TK_GRUND)
class TestEinstieg(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ap75b_gui_")
        self.addCleanup(tmp.cleanup)
        self.stamm = Path(tmp.name)
        (self.stamm / f"team{TEAM}").mkdir()
        self.bridge_json({"team": TEAM, "broker": "broker.test", "port": 1883, "knx_host": "192.0.2.1"})
        self.signal_vorher = signal.getsignal(signal.SIGINT)

    def bridge_json(self, daten):
        (self.stamm / f"team{TEAM}" / "bridge.json").write_text(json.dumps(daten), encoding="utf-8")

    def main(self, *, nach_aufbau=None, **kw):
        self.erfasst, self.meldungen, self.ausgabe = [], [], io.StringIO()

        def aufbau(fenster):
            fenster.root.withdraw()
            if nach_aufbau:
                nach_aufbau(fenster)
        code = gui_einstieg.main(["--team", str(TEAM), "--konfig", str(self.stamm)],
                                 bridge_klasse=bridge_klasse(self.erfasst, **kw), fragen=lambda t, x: True,
                                 melden=lambda t, x: self.meldungen.append((t, x)), konsole=self.ausgabe, takt_ms=30,
                                 nach_aufbau=aufbau)
        self.assertIs(signal.getsignal(signal.SIGINT), self.signal_vorher)    # Signalhandler wiederhergestellt
        return code

    def test_regulaeres_ende_exit_0(self):
        def schliessen(fenster):
            def versuchen():
                if fenster.phase == fm.LAEUFT:
                    fenster.schliessen_anfrage()
                else:
                    fenster.root.after(20, versuchen)
            fenster.root.after(20, versuchen)
        self.assertEqual(self.main(nach_aufbau=schliessen), 0)
        self.assertEqual(self.erfasst[0].beenden_aufrufe, 1)
        self.assertEqual((self.erfasst[0].konfiguration.team, self.erfasst[0].konfiguration.broker), (TEAM, "broker.test"))

    def test_ctrl_c_ueber_signalhandler_exit_0(self):
        def signal_ausloesen(fenster):
            def ausloesen():
                if fenster.phase == fm.LAEUFT:
                    signal.getsignal(signal.SIGINT)(signal.SIGINT, None)         # gesetzter Handler der Oberfläche
                else:
                    fenster.root.after(20, ausloesen)
            fenster.root.after(20, ausloesen)
        self.assertEqual(self.main(nach_aufbau=signal_ausloesen), 0)
        self.assertEqual(self.erfasst[0].beenden_aufrufe, 1)

    def test_10_startfehler_exit_1(self):
        self.assertEqual(self.main(start_fehler=RuntimeError("simuliert")), 1)
        self.assertEqual(self.meldungen[0][0], "Start fehlgeschlagen")
        self.assertIn("Start der Bridge fehlgeschlagen", self.ausgabe.getvalue())

    def test_10_xknx_version_exit_3(self):
        self.assertEqual(self.main(start_fehler=KnxVersionFehler("xknx 9.9.9 ist installiert")), 3)
        self.assertIn("xknx 9.9.9", self.meldungen[0][1])

    def test_beenden_nicht_ok_exit_1(self):
        def schliessen(fenster):
            fenster.root.after(50, lambda: fenster.schliessen_anfrage())
        self.assertEqual(self.main(nach_aufbau=schliessen, ok=False), 1)

    def test_konfigurationsfehler_exit_2_ohne_fenster(self):
        self.bridge_json({"team": TEAM})                                          # broker fehlt (E36)
        self.assertEqual(self.main(), 2)
        self.assertEqual(self.erfasst, [])                                        # keine Bridge erzeugt
        self.assertIn("Feld «broker» fehlt", self.meldungen[0][1])
        self.assertIn("Konfiguration ungültig", self.ausgabe.getvalue())


class TestArgumente(unittest.TestCase):
    def test_argumente_wie_konsole(self):
        with mock.patch("sys.stderr", io.StringIO()) as fehler:
            self.assertEqual(gui_einstieg.main(["--team", "11"]), 2)
            self.assertIn("python -m bridge.gui", fehler.getvalue())
        with mock.patch("sys.stdout", io.StringIO()):
            self.assertEqual(gui_einstieg.main(["--help"]), 0)
        self.assertEqual(gui_einstieg.exit_code_fuer(KnxVersionFehler("x")), 3)
        self.assertEqual(gui_einstieg.exit_code_fuer(RuntimeError("x")), 1)

    def test_konsole_unveraendert(self):
        from bridge import __main__ as konsole
        self.assertEqual(konsole.parser().prog, "python -m bridge")               # nur die eigene Kopie geändert
        self.assertEqual((konsole.EXIT_OK, konsole.EXIT_FEHLER, konsole.EXIT_KONFIGURATION, konsole.EXIT_XKNX),
                         (0, 1, 2, 3))


if __name__ == "__main__":
    unittest.main()

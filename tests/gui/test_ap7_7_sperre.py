"""
AP7.7, S2: Die Oberfläche (python -m bridge.gui) respektiert dieselbe Einzelinstanz-Sperre wie die Konsole
(bridge.lock im Teamordner). Echte Tk-Instanz, Attrappen-Bridge (keine Verbindungen); Muster test_einstieg.py.

- Sperre belegt → Exit 2, Meldung «Bridge läuft bereits», kein Fenster, keine Bridge erzeugt;
- während die Oberfläche läuft, wird ein Konsolenstart im selben Teamordner abgewiesen (Exit 2);
- nach dem Schliessen ist die Sperre frei; ein anderer Teamordner läuft parallel.
"""

import contextlib
import io
import json
import signal
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from types import MappingProxyType, SimpleNamespace

import _pfad  # noqa: F401
from bridge import __main__ as konsole
from bridge.diagnose import DiagnoseAbbild
from bridge.gui import __main__ as gui_einstieg
from bridge.gui import fenster as fm
from common.einzelinstanz import Einzelinstanz, InstanzBereitsAktiv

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


def bridge_klasse(erfasst):
    class FakeBridge:
        def __init__(self, konfiguration, ordner, *, hinweise=()):
            self.konfiguration, self.ordner, self.hinweise = konfiguration, ordner, hinweise
            self.vermittler, self.laeuft = FakeVermittler(), False
            erfasst.append(self)

        def starten(self):
            self.laeuft = True

        def beenden(self):
            self.laeuft = False
            return SimpleNamespace(ok=True, fehler=())
    return FakeBridge


@unittest.skipIf(TK_GRUND, TK_GRUND)
class TestOberflaecheSperre(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ap77_gui_sperre_")
        self.addCleanup(tmp.cleanup)
        self.stamm = Path(tmp.name)
        for team in (TEAM, 4):
            (self.stamm / f"team{team}").mkdir()
            (self.stamm / f"team{team}" / "bridge.json").write_text(
                json.dumps({"team": team, "broker": "broker.test", "knx_host": "192.0.2.1"}), encoding="utf-8")
        self.signal_vorher = signal.getsignal(signal.SIGINT)

    def sperre(self, team=TEAM):
        return Einzelinstanz(self.stamm / f"team{team}" / konsole.SPERRDATEI)

    def main(self, team=TEAM, *, waehrend=None):
        """Oberfläche starten; waehrend(fenster) läuft im Tk-Thread, sobald die Bridge läuft; danach schliessen."""
        self.erfasst, self.meldungen, self.ausgabe = [], [], io.StringIO()

        def aufbau(fenster):
            fenster.root.withdraw()

            def versuchen():
                if fenster.phase == fm.LAEUFT:
                    if waehrend is not None:
                        waehrend(fenster)
                    fenster.schliessen_anfrage()
                else:
                    fenster.root.after(20, versuchen)
            fenster.root.after(20, versuchen)
        code = gui_einstieg.main(["--team", str(team), "--konfig", str(self.stamm)],
                                 bridge_klasse=bridge_klasse(self.erfasst), fragen=lambda t, x: True,
                                 melden=lambda t, x: self.meldungen.append((t, x)), konsole=self.ausgabe,
                                 takt_ms=30, nach_aufbau=aufbau)
        self.assertIs(signal.getsignal(signal.SIGINT), self.signal_vorher)
        return code

    def test_belegte_sperre_exit_2_ohne_fenster(self):
        with self.sperre():
            self.assertEqual(self.main(), 2)
        self.assertEqual(self.erfasst, [])                                        # keine Bridge erzeugt
        self.assertEqual(self.meldungen[0][0], "Bridge läuft bereits")
        self.assertIn("Die Bridge für Team 3 läuft bereits (Teamordner «team3»)", self.meldungen[0][1])
        self.assertNotIn(str(self.stamm), self.meldungen[0][1] + self.ausgabe.getvalue())

    def test_konsole_waehrend_der_oberflaeche_abgewiesen(self):
        ergebnisse = []

        def waehrend(fenster):
            with self.assertRaises(InstanzBereitsAktiv):
                self.sperre().erwerben()
            with contextlib.redirect_stderr(io.StringIO()):
                ergebnisse.append(konsole.main(["--team", str(TEAM), "--konfig", str(self.stamm)],
                                               bridge_klasse=bridge_klasse(ergebnisse), konsole=io.StringIO()))
            with self.sperre(4):                                                  # anderer Teamordner frei
                pass
        self.assertEqual(self.main(waehrend=waehrend), 0)
        self.assertEqual(ergebnisse, [2])                                         # keine zweite Bridge
        with self.sperre():                                                       # nach dem Schliessen frei
            pass

    def test_andere_teamordner_parallel_zur_oberflaeche(self):
        with self.sperre():                                                       # Team 3 «läuft»
            self.assertEqual(self.main(4), 0)
        self.assertEqual(len(self.erfasst), 1)


if __name__ == "__main__":
    unittest.main()

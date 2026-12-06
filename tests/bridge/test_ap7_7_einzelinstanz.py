"""
AP7.7, S2: Einzelinstanz der Bridge je Teamordner (Variante A: Sperrdatei bridge.lock mit msvcrt.locking, Exit 2).

Abnahmekriterien (Festlegungen zu AP7.7):
- ein zweiter Start im selben Teamordner wird abgewiesen (Exit 2), bevor die Bridge erzeugt wird – also vor jeder
  MQTT- und KNX-Verbindung; die erste Instanz läuft unbeeinflusst weiter;
- verschiedene Teamordner (anderes Team, anderes --konfig) laufen parallel;
- nach einem harten Prozessabbruch ist die Sperre frei, ein Neustart gelingt ohne Handarbeit;
- die Oberfläche (python -m bridge.gui) respektiert dieselbe Sperre (tests/gui/test_ap7_7_sperre.py).

In-Prozess-Tests verwenden eine Attrappen-Bridge. Die Prozesstests starten echte Python-Prozesse: Der Halter ruft
bridge.__main__.main() mit einer Attrappen-Bridge auf (keine Verbindungen); der zweite Start ist der echte Befehl
python -m bridge. Dessen bridge.json zeigt nur auf 127.0.0.1 Port 1 (MQTT und KNX), damit selbst bei einem Fehler
der Sperre keine Verbindung nach aussen entstünde.
"""

import contextlib
import io
import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

import _pfad
from bridge import __main__ as einstieg
from common import topics
from common.einzelinstanz import Einzelinstanz, InstanzBereitsAktiv

TEAM = 3
PY = sys.executable
UMGEBUNG = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
BRIDGE_JSON = {"team": TEAM, "broker": "127.0.0.1", "port": 1, "knx_host": "127.0.0.1", "knx_port": 1,
               "basis": "Testbasis"}

# Halter-Prozess: echter Einstieg der Bridge (Sperre, Ablauf), Attrappen-Bridge ohne Verbindungen.
HALTER = r"""
import os, sys, types
sys.path.insert(0, sys.argv[1])
from bridge import __main__ as einstieg

class Attrappe:
    def __init__(self, konfiguration, ordner, hinweise=()):
        self.laeuft = False
    def starten(self):
        self.laeuft = True
        print("BEREIT", os.getpid(), flush=True)          # PID des Interpreters (nicht des venv-Startprogramms)
    def beenden(self):
        self.laeuft = False
        return types.SimpleNamespace(ok=True, fehler=())

sys.exit(einstieg.main(["--team", sys.argv[3], "--konfig", sys.argv[2]], bridge_klasse=Attrappe))
"""


def attrappen_klasse(erfasst, *, start_fehler=None):
    class Attrappe:
        def __init__(self, konfiguration, ordner, *, hinweise=()):
            self.konfiguration, self.ordner, self.laeuft = konfiguration, ordner, False
            erfasst.append(self)

        def starten(self):
            if start_fehler is not None:
                raise start_fehler
            self.laeuft = True

        def beenden(self):
            self.laeuft = False
            return SimpleNamespace(ok=True, fehler=())
    return Attrappe


class Stamm:
    def __init__(self, test, teams=(TEAM,)):
        tmp = tempfile.TemporaryDirectory(prefix="ap77_sperre_")
        test.addCleanup(tmp.cleanup)
        self.test = test
        self.wurzel = Path(tmp.name)
        for team in teams:
            self.anlegen(team)
        self.konsole = io.StringIO()

    def anlegen(self, team):
        ordner = self.ordner(team)
        ordner.mkdir(exist_ok=True)
        (ordner / "bridge.json").write_text(json.dumps(dict(BRIDGE_JSON, team=team)), encoding="utf-8")

    def ordner(self, team=TEAM):
        return self.wurzel / topics.team_segment(team)

    def sperre(self, team=TEAM):
        return Einzelinstanz(self.ordner(team) / einstieg.SPERRDATEI)

    def main(self, team=TEAM, *, waehrend=None, erfasst=None, **kw):
        """main() im Hauptthread; waehrend(bridge) läuft in einem Hilfsthread und löst danach SIGINT aus."""
        erfasst = [] if erfasst is None else erfasst
        hilfe = None
        if waehrend is not None:
            def ablauf():
                ende = time.monotonic() + 10
                while time.monotonic() < ende:
                    if erfasst and erfasst[-1].laeuft:
                        try:
                            waehrend(erfasst[-1])
                        finally:
                            signal.getsignal(signal.SIGINT)(signal.SIGINT, None)
                        return
                    time.sleep(0.005)
            hilfe = threading.Thread(target=ablauf, name="test-waehrend")
            hilfe.start()
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                return einstieg.main(["--team", str(team), "--konfig", str(self.wurzel)],
                                     bridge_klasse=attrappen_klasse(erfasst, **kw), intervall=0.01,
                                     konsole=self.konsole)
        finally:
            if hilfe is not None:
                hilfe.join(10)

    @property
    def ausgabe(self):
        return self.konsole.getvalue()


# ------------------------------------------------------------------
# In-Prozess: Sperre, Abweisung, Freigabe
# ------------------------------------------------------------------

class TestSperreImProzess(unittest.TestCase):
    def test_zweiter_start_vor_der_bridge_abgewiesen(self):
        s = Stamm(self)
        erfasst = []
        with s.sperre():                                               # «erste Instanz»
            self.assertEqual(s.main(erfasst=erfasst), 2)
        self.assertEqual(erfasst, [])                                  # keine Bridge erzeugt → keine Verbindung
        self.assertIn("Die Bridge für Team 3 läuft bereits (Teamordner «team3»); ein zweiter Start ist nicht "
                      "möglich.", s.ausgabe)
        self.assertNotIn(str(s.wurzel), s.ausgabe)

    def test_sperre_waehrend_des_laufs_gehalten_und_danach_frei(self):
        s = Stamm(self)
        beobachtet = []

        def waehrend(bridge):
            with self.assertRaises(InstanzBereitsAktiv):
                s.sperre().erwerben()
            konsole2 = io.StringIO()
            with contextlib.redirect_stderr(io.StringIO()):          # zweiter Start über main(), gleicher Ordner
                beobachtet.append(einstieg.main(["--team", str(TEAM), "--konfig", str(s.wurzel)],
                                                bridge_klasse=attrappen_klasse(beobachtet), konsole=konsole2))
            beobachtet.append(bridge.laeuft)                         # erste Instanz unbeeinflusst
        self.assertEqual(s.main(waehrend=waehrend), 0)
        self.assertEqual(beobachtet, [2, True])
        with s.sperre():                                               # nach dem Ende frei
            pass
        self.assertTrue((s.ordner() / einstieg.SPERRDATEI).exists())  # Datei bleibt liegen, blockiert nicht

    def test_sperre_nach_fehlern_frei(self):
        s = Stamm(self)
        self.assertEqual(s.main(start_fehler=RuntimeError("simuliert")), 1)
        with s.sperre():
            pass
        (s.ordner() / "bridge.json").write_text("{kaputt", encoding="utf-8")
        self.assertEqual(s.main(), 2)                                  # Konfigurationsfehler vor der Sperre
        with s.sperre():
            pass

    def test_ohne_bridge_json_keine_sperrdatei_und_kein_ordner(self):
        s = Stamm(self, teams=())
        self.assertEqual(s.main(), 2)
        self.assertFalse(s.ordner().exists())                          # nichts stillschweigend angelegt

    def test_andere_teamordner_parallel(self):
        s = Stamm(self, teams=(TEAM, 4))
        anderer = Stamm(self)                                          # gleiches Team, anderes --konfig
        with s.sperre():
            self.assertEqual(s.main(4, waehrend=lambda b: None), 0)
            self.assertEqual(anderer.main(TEAM, waehrend=lambda b: None), 0)
        self.assertNotIn("läuft bereits", s.ausgabe + anderer.ausgabe)

    def test_sperrdatei_nicht_nutzbar(self):
        s = Stamm(self)
        (s.ordner() / einstieg.SPERRDATEI).mkdir()                    # Verzeichnis statt Datei → OSError
        erfasst = []
        self.assertEqual(s.main(erfasst=erfasst), 2)
        self.assertEqual(erfasst, [])
        self.assertIn("Einzelinstanz-Sperre im Teamordner nicht möglich", s.ausgabe)
        self.assertNotIn(str(s.wurzel), s.ausgabe)


# ------------------------------------------------------------------
# Echte Prozesse: zweiter Start, paralleler Betrieb, harter Abbruch
# ------------------------------------------------------------------

def pid_laeuft(pid):
    r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH", "/FO", "CSV"], capture_output=True, text=True,
                       encoding="oem", errors="replace")
    return f'"{pid}"' in r.stdout


def hart_beenden(pid):
    """TerminateProcess für genau diesen Prozess (wie Task-Manager «Task beenden»); kein Aufräumen im Prozess."""
    try:
        os.kill(pid, signal.SIGTERM)                                   # Windows: TerminateProcess
    except OSError:
        pass                                                           # bereits beendet


class TestSperreMitProzessen(unittest.TestCase):
    """
    Unter der virtuellen Umgebung ist sys.executable ein Startprogramm, das den eigentlichen Interpreter als
    Kindprozess startet (bekannt aus AP5.2, Kapitel 5). Die Sperre hält der Interpreter; der Halter meldet deshalb
    seine eigene PID, und der harte Abbruch trifft genau diesen Prozess.
    """

    def halter(self, stamm, team=TEAM):
        p = subprocess.Popen([PY, "-B", "-c", HALTER, str(_pfad.SRC), str(stamm.wurzel), str(team)],
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=UMGEBUNG,
                             text=True, encoding="utf-8")
        zeile = p.stdout.readline().split()
        pid = int(zeile[1]) if len(zeile) == 2 and zeile[0] == "BEREIT" else None
        self.addCleanup(self._beenden, p, pid)
        self.assertIsNotNone(pid, p.stderr.read() if p.poll() is not None else zeile)
        return p, pid

    @staticmethod
    def _beenden(p, pid):
        if pid is not None:
            hart_beenden(pid)
        if p.poll() is None:
            p.kill()
        p.wait(10)
        ende = time.monotonic() + 10                                   # Handles erst nach dem Prozessende frei
        while pid is not None and pid_laeuft(pid) and time.monotonic() < ende:
            time.sleep(0.05)
        for strom in (p.stdout, p.stderr):
            strom.close()

    def zweiter_start(self, stamm, team=TEAM):
        start = time.monotonic()
        r = subprocess.run([PY, "-B", "-m", "bridge", "--team", str(team), "--konfig", str(stamm.wurzel)],
                           cwd=_pfad.SRC, stdin=subprocess.DEVNULL, capture_output=True, env=UMGEBUNG, text=True,
                           encoding="utf-8", timeout=60)
        return r, time.monotonic() - start

    def test_echter_zweiter_start_abgewiesen(self):
        s = Stamm(self)
        erster, pid = self.halter(s)
        r, dauer = self.zweiter_start(s)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("läuft bereits (Teamordner «team3»)", r.stderr)
        self.assertNotIn("Bridge Team 3 läuft", r.stderr)              # nie gestartet
        self.assertNotIn("MQTT", r.stderr)
        self.assertNotIn("KNX", r.stderr)
        self.assertLess(dauer, 30)
        self.assertIsNone(erster.poll())                               # erste Instanz läuft weiter
        self.assertTrue(pid_laeuft(pid))

    def test_harter_abbruch_gibt_sperre_frei(self):
        s = Stamm(self)
        erster, pid = self.halter(s)
        with self.assertRaises(InstanzBereitsAktiv):
            s.sperre().erwerben()
        hart_beenden(pid)                                              # TerminateProcess, kein Aufräumen
        erster.wait(10)
        ende = time.monotonic() + 5
        while pid_laeuft(pid) and time.monotonic() < ende:
            time.sleep(0.05)
        self.assertFalse(pid_laeuft(pid))
        with s.sperre():                                               # sofort frei, ohne Handarbeit
            pass
        zweiter, _ = self.halter(s)                                    # Neustart gelingt
        self.assertIsNone(zweiter.poll())

    def test_verschiedene_teamordner_parallel_als_prozesse(self):
        s = Stamm(self, teams=(TEAM, 4))
        anderer = Stamm(self)
        prozesse = [self.halter(s, TEAM), self.halter(s, 4), self.halter(anderer, TEAM)]
        self.assertTrue(all(p.poll() is None and pid_laeuft(pid) for p, pid in prozesse))


if __name__ == "__main__":
    unittest.main()

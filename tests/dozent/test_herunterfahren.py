"""
Herunterfahren der Dozenten-Anwendung (Verwaltung läuft in einem eigenen Prozess):
- normales Programmende ohne expliziten Aufruf → atexit → keine Simulatoren übrig (auch hängende)
- harter Abbruch der Verwaltung → reagierende Simulatoren enden über Ende von stdin;
  hängende bleiben ohne Job Object zurück (D1, bewusste Einschränkung)
"""

import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import _pfad


def warte(bedingung, sekunden=15):
    ende = time.time() + sekunden
    while time.time() < ende:
        if bedingung():
            return True
        time.sleep(0.05)
    return bedingung()


VERWALTUNG = r"""
import sys, time
sys.path.insert(0, {src!r})
from dozent.prozesse import SimulatorVerwaltung, Zeiten
modi = {modi!r}
def befehl(k):
    return [sys.executable, "-B", {fake!r}, str(k.team), "--modus", modi.get(k.team, "normal"),
            "--pid-datei", {ordner!r} + f"/pids{{k.team}}.txt"]
v = SimulatorVerwaltung(befehl_bauer=befehl, zeiten=Zeiten(stopp_frist=1, terminate_frist=1, start_bestaetigung=0.3))
for nr in {teams!r}:
    v.starten({{"team": nr}})
while not all(s["zustand"] == "laeuft" for s in v.status()["daten"] if s["team"] in {teams!r}):
    time.sleep(0.05)
print("BEREIT", flush=True)
{ende}
"""


class TestHerunterfahren(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap5_ende_")
        self.ordner = Path(self._tmp.name)

    def tearDown(self):
        for pid in self.pids():
            if _pfad.pid_laeuft(pid):
                subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
        self._tmp.cleanup()

    def pids(self):
        return [int(z) for d in self.ordner.glob("pids*.txt") for z in d.read_text().split()]

    def verwaltung(self, teams, modi, ende):
        code = VERWALTUNG.format(src=str(_pfad.SRC), fake=str(_pfad.FAKE_SIMULATOR), ordner=str(self.ordner),
                                 modi=modi, teams=teams, ende=ende)
        p = subprocess.Popen([sys.executable, "-B", "-c", code], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8")
        zeile = p.stdout.readline().strip()
        self.assertEqual(zeile, "BEREIT", p.stdout.read() if zeile != "BEREIT" else "")
        return p

    def test_normales_ende_atexit_beendet_alle(self):
        p = self.verwaltung([1, 2, 3, 4], {4: "haengt"}, ende="")     # Skriptende ohne herunterfahren()
        self.assertEqual(p.wait(20), 0)
        self.assertEqual(len(self.pids()), 4)
        for pid in self.pids():
            self.assertTrue(warte(lambda pid=pid: not _pfad.pid_laeuft(pid), 5), f"Simulator {pid} läuft noch")

    def test_harter_abbruch_der_verwaltung(self):
        p = self.verwaltung([1, 2, 3], {3: "haengt"}, ende="time.sleep(60)")
        # Die Testprozesse schreiben ihre PID beim Start; auf einem langsamen Rechner evtl. erst nach «BEREIT».
        self.assertTrue(warte(lambda: all((self.ordner / f"pids{n}.txt").exists()
                                          and (self.ordner / f"pids{n}.txt").read_text().strip() for n in (1, 2, 3)), 15))
        pids = {n: int((self.ordner / f"pids{n}.txt").read_text().split()[0]) for n in (1, 2, 3)}
        p.kill()
        p.wait(10)
        for team in (1, 2):   # reagierende Simulatoren: Ende von stdin → beenden sich selbst
            self.assertTrue(warte(lambda pid=pids[team]: not _pfad.pid_laeuft(pids[team]), 10), f"Team {team}")
        time.sleep(1.0)
        self.assertTrue(_pfad.pid_laeuft(pids[3]),
                        "erwartet (D1, kein Job Object): hängender Simulator bleibt nach hartem Abbruch zurück")


if __name__ == "__main__":
    unittest.main()

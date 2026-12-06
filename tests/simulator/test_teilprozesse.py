"""
Echte Teilprozesse mit nachgebildetem MQTT (tests/simulator/_fake_start.py):
stdin-Stopp, Ende von stdin, Exit-Code 0, Disconnect, Absturz der übergeordneten Anwendung,
zehn unabhängige Simulatorprozesse.
"""

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import _pfad
from common import topics  # noqa: E402  AP5.3 (S5): Client-ID

PYTHON = sys.executable


def lies(log):
    if not Path(log).exists():
        return []
    return [json.loads(z) for z in Path(log).read_text(encoding="utf-8").splitlines() if z.strip()]


def pid_laeuft(pid):
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH", "/FO", "CSV"],
                         capture_output=True, text=True, errors="replace").stdout
    return f'"{pid}"' in out


def warte(bedingung, sekunden=15):
    ende = time.time() + sekunden
    while time.time() < ende:
        if bedingung():
            return True
        time.sleep(0.05)
    return False


class Basis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap4_sim_")
        self.ordner = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def starten(self, team, *args, log=None):
        log = log or self.ordner / f"team{team}.jsonl"
        env = dict(os.environ, AP4_FAKE_LOG=str(log), PYTHONIOENCODING="utf-8")
        p = subprocess.Popen([PYTHON, "-B", str(_pfad.FAKE_START), str(team), "--intervall", "0.05", *args],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", env=env)
        return p, log

    def pruefe_sauberes_ende(self, log, team):
        e = lies(log)
        self.assertEqual([x["art"] for x in e][-3:], ["publish", "disconnect", "loop_stop"])
        self.assertEqual((e[-3]["topic"], e[-3]["payload"], e[-3]["retain"]),
                         (f"B-TGA-23-T-a/team{team}/simulator/status", "offline", True))
        return e


class TestBeenden(Basis):
    def test_stop_ueber_stdin(self):
        p, log = self.starten(3)
        self.assertTrue(warte(lambda: sum(x["art"] == "publish" for x in lies(log)) > 20))
        p.stdin.write("stop\n")
        p.stdin.flush()
        rc = p.wait(10)
        ausgabe = p.stdout.read()
        self.assertEqual(rc, 0, ausgabe)
        self.pruefe_sauberes_ende(log, 3)
        self.assertIn("stop über stdin", ausgabe)

    def test_ende_von_stdin(self):
        p, log = self.starten(4)
        self.assertTrue(warte(lambda: sum(x["art"] == "publish" for x in lies(log)) > 20))
        p.stdin.close()
        rc = p.wait(10)
        self.assertEqual(rc, 0)
        self.pruefe_sauberes_ende(log, 4)
        self.assertIn("Ende von stdin", p.stdout.read())

    def test_stdin_schon_beim_start_geschlossen(self):
        """Ende von stdin noch während des Verbindungsaufbaus → ein Schritt, offline, Exit-Code 0."""
        p, log = self.starten(6)
        p.stdin.close()
        self.assertEqual(p.wait(15), 0)
        e = self.pruefe_sauberes_ende(log, 6)
        werte = [x for x in e if x["art"] == "publish" and "/hallenbad/" in x["topic"]]
        self.assertEqual(len(werte) % 17, 0)

    def test_uebergeordnete_anwendung_stuerzt_ab(self):
        """Eltern-Prozess (Ersatz für die Dozenten-Anwendung) wird hart beendet → Simulator endet selbst."""
        log = self.ordner / "team5.jsonl"
        eltern_code = (
            "import os, subprocess, sys, time;"
            f"env = dict(os.environ, AP4_FAKE_LOG={str(log)!r});"
            # Wie die Dozenten-Anwendung: das Popen-Objekt (und damit die stdin-Pipe) bleibt erhalten.
            f"kind = subprocess.Popen([sys.executable, '-B', {str(_pfad.FAKE_START)!r}, '5', '--intervall', '0.05'],"
            " stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, env=env);"
            "time.sleep(60)"
        )
        diagnose = self.ordner / "eltern.txt"
        with open(diagnose, "w", encoding="utf-8") as aus:
            eltern = subprocess.Popen([PYTHON, "-B", "-c", eltern_code], stdout=aus, stderr=subprocess.STDOUT)
        gestartet = warte(lambda: sum(x["art"] == "publish" for x in lies(log)) > 20)
        if not gestartet:
            eltern.kill()
            eltern.wait(10)
        self.assertTrue(gestartet, f"Eltern: {diagnose.read_text(encoding='utf-8', errors='replace')!r} | "
                                   f"Protokoll ({len(lies(log))} Einträge): {[x['art'] for x in lies(log)]}")
        kind_pid = lies(log)[0]["pid"]
        eltern.kill()
        eltern.wait(10)
        self.assertTrue(warte(lambda: not pid_laeuft(kind_pid), 15), "Simulator läuft nach Absturz weiter")
        self.pruefe_sauberes_ende(log, 5)

    def test_ungueltige_konfiguration_exit_2(self):
        p, _ = self.starten(11)
        self.assertEqual(p.wait(10), 2)
        self.assertIn("Teamnummer", p.stdout.read())


class TestZehnTeams(Basis):
    def test_zehn_unabhaengige_prozesse(self):
        prozesse = {nr: self.starten(nr) for nr in range(1, 11)}
        for nr, (_, log) in prozesse.items():
            self.assertTrue(warte(lambda log=log: sum(x["art"] == "publish" for x in lies(log)) > 100), f"Team {nr}")
        pids = {lies(log)[0]["pid"] for _, log in prozesse.values()}
        for p, _ in prozesse.values():
            p.stdin.write("stop\n")
            p.stdin.flush()
        codes = {nr: p.wait(15) for nr, (p, _) in prozesse.items()}
        self.assertEqual(set(codes.values()), {0}, codes)
        self.assertEqual(len(pids), 10)

        ids, reihen = set(), {}
        for nr, (_, log) in prozesse.items():
            e = self.pruefe_sauberes_ende(log, nr)
            ids.add(e[0]["client_id"])
            fremd = [x["topic"] for x in e if "topic" in x and f"/team{nr}/" not in x["topic"]]
            self.assertEqual(fremd, [], f"Team {nr} nutzt fremde Topics")
            reihen[nr] = tuple(x["payload"] for x in e if x.get("topic", "").endswith("/wetter/temp"))[:5]
        self.assertEqual(ids, {topics.simulator_client_id(nr, "B-TGA-23-T-a") for nr in range(1, 11)})  # AP5.3 (S5): Client-ID
        self.assertEqual(len(set(reihen.values())), 10, "Simulationswerte nicht unabhängig")


if __name__ == "__main__":
    unittest.main()

"""
AP5.2, S3: Härtetests des Windows Job Objects (K-S3-1 bis K-S3-7, Entscheidungsgrundlage vom 05.12.2026).

Aufbau: Eine «Verwaltung» (SimulatorVerwaltung mit echtem Job Object) läuft in einem eigenen Prozess und
startet Fake-Simulatoren (_fake_simulator.py, kein MQTT). Gestartet wird sie wie die Dozenten-Anwendung über
das venv-Startprogramm (sys.executable); es gibt also je Verwaltung und je Simulator ein Startprogramm und
einen Interpreter. Der Test öffnet vor dem Abbruch Handles (SYNCHRONIZE) auf alle Simulatorprozesse –
Startprogramme und Interpreter – und misst mit WaitForSingleObject die Zeit vom harten Abbruch
(TerminateProcess) bis zum Ende des letzten Simulatorprozesses. Gültig ist nur eine fremde Python-Instanz,
die ausserhalb der Verwaltung läuft: Sie muss weiterlaufen.

Abnahmegrenze: höchstens 2,0 s in jeder Wiederholung. Die Messwerte stehen auf stderr (Zeilen «MESSUNG …») und,
falls AP52_MESSUNG gesetzt ist, zusätzlich als JSON in dieser Datei.
"""

import ctypes
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from ctypes import wintypes
from pathlib import Path
from unittest import mock

import _pfad
from dozent import windows_job
from dozent.prozesse import SimulatorVerwaltung, Zeiten

GRENZE_S = 2.0
WIEDERHOLUNGEN_K2, WIEDERHOLUNGEN_K3, WIEDERHOLUNGEN_K4 = 10, 20, 5
SYNCHRONIZE, PROCESS_TERMINATE, PROCESS_QUERY_LIMITED = 0x00100000, 0x0001, 0x1000
WAIT_OBJECT_0, WAIT_TIMEOUT = 0, 0x102

_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
_k32.OpenProcess.restype = wintypes.HANDLE
_k32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
_k32.WaitForSingleObject.restype = wintypes.DWORD
_k32.TerminateProcess.argtypes = (wintypes.HANDLE, wintypes.UINT)
_k32.TerminateProcess.restype = wintypes.BOOL
_k32.CloseHandle.argtypes = (wintypes.HANDLE,)

MESSUNGEN = {}


def messung(schluessel, wert):
    MESSUNGEN[schluessel] = wert
    print(f"MESSUNG {schluessel}: {json.dumps(wert, ensure_ascii=False)}", file=sys.stderr, flush=True)
    ziel = os.environ.get("AP52_MESSUNG")
    if ziel:
        Path(ziel).write_text(json.dumps(MESSUNGEN, ensure_ascii=False, indent=1), encoding="utf-8")


def oeffnen(pid):
    h = _k32.OpenProcess(SYNCHRONIZE | PROCESS_TERMINATE | PROCESS_QUERY_LIMITED, False, pid)
    if not h:
        raise OSError(ctypes.get_last_error(), f"OpenProcess({pid})")
    return h


def laeuft(h):
    return _k32.WaitForSingleObject(h, 0) == WAIT_TIMEOUT


def warte(bedingung, sekunden=15):
    ende = time.time() + sekunden
    while time.time() < ende:
        if bedingung():
            return True
        time.sleep(0.02)
    return bedingung()


VERWALTUNG = r"""
import json, os, sys, time
sys.path.insert(0, {src!r})
from dozent.prozesse import SimulatorVerwaltung, Zeiten
ordner, modus, teams = {ordner!r}, {modus!r}, {teams!r}
def befehl(k):
    return [sys.executable, "-B", {fake!r}, str(k.team), "--modus", modus, "--pid-datei", ordner + f"/pids{{k.team}}.txt"]
v = SimulatorVerwaltung(befehl_bauer=befehl, zeiten=Zeiten(start_bestaetigung=0.2, takt=0.02))
for nr in teams:
    assert v.starten({{"team": nr, "broker": "broker.test"}})["ok"]
def bereit():
    st = [s for s in v.status()["daten"] if s["team"] in teams]
    return all(s["zustand"] == "laeuft" for s in st) and all(
        os.path.exists(ordner + f"/pids{{n}}.txt") and open(ordner + f"/pids{{n}}.txt").read().strip() for n in teams)
while not bereit():
    time.sleep(0.02)
st = {{s["team"]: s for s in v.status()["daten"]}}
interpreter = {{n: int(open(ordner + f"/pids{{n}}.txt").read().split()[0]) for n in teams}}
print(json.dumps({{"app": os.getpid(), "starter": {{n: st[n]["pid_starter"] for n in teams}}, "interpreter": interpreter,
                  "abgesichert": {{n: st[n]["abgesichert"] for n in teams}}, "aktiv_im_job": v.job.aktive_prozesse(),
                  "interpreter_im_job": {{n: v.job.enthaelt(interpreter[n]) for n in teams}},
                  "vererbbar": v.job.handle_vererbbar()}}), flush=True)
time.sleep(120)
"""


@unittest.skipUnless(windows_job.VERFUEGBAR, "Job Objects nur unter Windows")
class TestHarterAbbruch(unittest.TestCase):
    """K-S3-2, K-S3-3, K-S3-4: harter Abbruch der Verwaltung, Messung bis zum Ende aller Simulatorprozesse."""

    def setUp(self):
        self._handles = []

    def tearDown(self):
        for h in self._handles:                 # nur selbst gestartete Prozesse (über ihre Handles)
            if laeuft(h):
                _k32.TerminateProcess(h, 1)
            _k32.CloseHandle(h)

    def handle(self, pid):
        h = oeffnen(pid)
        self._handles.append(h)
        return h

    def lauf(self, teams, modus, abbruch):
        """Eine Wiederholung. abbruch: "interpreter" (Prozess der Verwaltung) oder "starter" (ihr Startprogramm)."""
        with tempfile.TemporaryDirectory(prefix="ap52_job_") as ordner:
            code = VERWALTUNG.format(src=str(_pfad.SRC), fake=str(_pfad.FAKE_SIMULATOR), ordner=ordner,
                                     modus=modus, teams=teams)
            p = subprocess.Popen([sys.executable, "-B", "-c", code], stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, encoding="utf-8")
            try:
                zeile = p.stdout.readline()
                info = json.loads(zeile)
            except ValueError:
                p.kill()
                self.fail(f"Verwaltung nicht bereit: {zeile}{p.stdout.read()}")
            fremd = subprocess.Popen([sys.executable, "-B", "-c", "import time; time.sleep(60)"])
            h_fremd = self.handle(fremd.pid)
            sims = {f"starter{n}": self.handle(info["starter"][str(n)]) for n in teams}
            sims.update({f"interpreter{n}": self.handle(info["interpreter"][str(n)]) for n in teams})
            h_app = self.handle(info["app"])
            self.assertTrue(all(laeuft(h) for h in sims.values()))
            t0 = time.perf_counter()
            if abbruch == "interpreter":
                self.assertTrue(_k32.TerminateProcess(h_app, 1))
            else:
                p.kill()                                         # TerminateProcess auf das Startprogramm
            offen = []
            for name, h in sims.items():
                rest = max(0, int((t0 + 10 - time.perf_counter()) * 1000))
                if _k32.WaitForSingleObject(h, rest) != WAIT_OBJECT_0:
                    offen.append(name)
            dauer = time.perf_counter() - t0
            p.wait(10)
            p.stdout.close()
            fremd_laeuft = laeuft(h_fremd)
            fremd.kill()
            fremd.wait(10)
        self.assertEqual(offen, [], f"nach 10 s noch aktiv: {offen}")
        self.assertTrue(fremd_laeuft, "fremder Python-Prozess wurde beendet")
        self.assertEqual(set(info["abgesichert"].values()), {True})
        self.assertFalse(info["vererbbar"])
        return dauer, info

    def serie(self, schluessel, wiederholungen, teams, modus, abbruch):
        dauern, im_job, aktiv = [], [], []
        for i in range(wiederholungen):
            dauer, info = self.lauf(teams, modus, abbruch)
            dauern.append(round(dauer, 4))
            im_job.append(sum(info["interpreter_im_job"].values()))
            aktiv.append(info["aktiv_im_job"])
        messung(schluessel, {"wiederholungen": wiederholungen, "simulatoren": len(teams), "modus": modus,
                             "abbruch": abbruch, "dauern_s": dauern, "max_s": max(dauern),
                             "mittel_s": round(sum(dauern) / len(dauern), 4),
                             "interpreter_direkt_im_job": im_job, "aktive_prozesse_im_job": aktiv})
        self.assertLessEqual(max(dauern), GRENZE_S, f"{schluessel}: Grenze {GRENZE_S} s überschritten: {dauern}")

    def test_k_s3_2_zehn_reagierende_simulatoren(self):
        self.serie("K-S3-2", WIEDERHOLUNGEN_K2, list(range(1, 11)), "normal", "interpreter")

    def test_k_s3_3_drei_haengende_simulatoren(self):
        self.serie("K-S3-3", WIEDERHOLUNGEN_K3, [1, 2, 3], "haengt", "interpreter")

    def test_k_s3_4_startprogramm_der_verwaltung_beendet(self):
        self.serie("K-S3-4", WIEDERHOLUNGEN_K4, [1, 2, 3], "haengt", "starter")


class Basis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap52_jobv_")
        self.ordner = Path(self._tmp.name)
        self.modus = "normal"

    def tearDown(self):
        self._tmp.cleanup()

    def befehl(self, k):
        return [sys.executable, "-B", str(_pfad.FAKE_SIMULATOR), str(k.team), "--modus", self.modus,
                "--pid-datei", str(self.ordner / f"pids{k.team}.txt")]

    def interpreter_pid(self, team):
        datei = self.ordner / f"pids{team}.txt"
        self.assertTrue(warte(lambda: datei.exists() and datei.read_text().strip(), 15))
        return int(datei.read_text().split()[-1])


@unittest.skipUnless(windows_job.VERFUEGBAR, "Job Objects nur unter Windows")
class TestZuordnung(Basis):
    def test_k_s3_1_fuenfzig_starts(self):
        v = SimulatorVerwaltung(befehl_bauer=self.befehl, atexit_registrieren=False,
                                zeiten=Zeiten(start_bestaetigung=0.2, takt=0.02))
        abgesichert, starter_im_job, interpreter_im_job, aktiv = 0, 0, 0, []
        try:
            for runde in range(5):
                for nr in range(1, 11):
                    self.assertTrue(v.starten({"team": nr, "broker": "broker.test"})["ok"])
                self.assertTrue(warte(lambda: all(s["zustand"] == "laeuft" for s in v.status()["daten"]), 20))
                for s in v.status()["daten"]:
                    abgesichert += s["abgesichert"] is True
                    starter_im_job += v.job.enthaelt(s["pid_starter"])
                    interpreter_im_job += v.job.enthaelt(self.interpreter_pid(s["team"]))
                aktiv.append(v.job.aktive_prozesse())
                e = v.alle_stoppen()
                self.assertEqual((e["daten"]["erzwungen"], e["daten"]["nicht_beendet"]), ([], []))
                for d in self.ordner.glob("pids*.txt"):
                    d.unlink()
            self.assertTrue(warte(lambda: v.job.aktive_prozesse() == 0, 5))
        finally:
            v.herunterfahren()
        messung("K-S3-1", {"starts": 50, "abgesichert": abgesichert, "startprogramm_im_job": starter_im_job,
                           "interpreter_im_job": interpreter_im_job, "aktive_prozesse_je_runde": aktiv,
                           "aktive_prozesse_nach_stopp": v.job.aktive_prozesse()})
        self.assertEqual((abgesichert, starter_im_job), (50, 50))
        # Je Simulator gehören bis zu drei Prozesse zum Job: Startprogramm, Interpreter und conhost.exe (Konsole,
        # die Windows auch mit CREATE_NO_WINDOW anlegt; Diagnose 05.12.2026). conhost entsteht leicht verzögert,
        # daher 20–30 je Runde mit 10 Simulatoren.
        self.assertTrue(all(20 <= a <= 30 for a in aktiv), aktiv)

    def test_k_s3_5_geordnetes_herunterfahren(self):
        v = SimulatorVerwaltung(befehl_bauer=self.befehl, atexit_registrieren=False,
                                zeiten=Zeiten(start_bestaetigung=0.2, takt=0.02))
        for nr in range(1, 11):
            self.assertTrue(v.starten({"team": nr, "broker": "broker.test"})["ok"])
        self.assertTrue(warte(lambda: all(s["zustand"] == "laeuft" for s in v.status()["daten"]), 20))
        t0 = time.perf_counter()
        e = v.herunterfahren()
        dauer = time.perf_counter() - t0
        self.assertEqual(sorted(e["daten"]["gestoppt"]), list(range(1, 11)))
        self.assertEqual((e["daten"]["erzwungen"], e["daten"]["nicht_beendet"]), ([], []))
        self.assertEqual({s["exit_code"] for s in v.status()["daten"]}, {0})
        for nr in range(1, 11):                        # geordnet beendet: Abschlusszeile des Simulators vorhanden
            self.assertIn("Fake-Simulator beendet.", " ".join(x["text"] for x in v.ausgabe(nr, 200)["daten"]))
        self.assertTrue(warte(lambda: v.job.aktive_prozesse() == 0, 5))
        self.assertTrue(v.job.angelegt)                # das Job Object hat nichts beendet, es bleibt bestehen
        messung("K-S3-5", {"simulatoren": 10, "dauer_herunterfahren_s": round(dauer, 3), "exit_codes": [0] * 10,
                           "erzwungen": [], "aktive_prozesse_danach": 0})

    def test_k_s3_6_zuordnung_scheitert(self):
        for art in ("geschlossen", "fehlercode"):
            with self.subTest(art=art):
                job = windows_job.SimulatorJob()
                if art == "geschlossen":
                    job.schliessen()                   # echter Fehlschlag: Job nicht mehr verfügbar
                else:
                    job.zuordnen = mock.Mock(return_value=(False, 5))     # ERROR_ACCESS_DENIED
                v = SimulatorVerwaltung(befehl_bauer=self.befehl, atexit_registrieren=False, job=job,
                                        zeiten=Zeiten(start_bestaetigung=0.2, takt=0.02))
                with self.assertLogs("dozent.prozesse", "WARNING") as cm:
                    self.assertTrue(v.starten({"team": 1, "broker": "broker.test"})["ok"])
                    self.assertTrue(warte(lambda: v.status()["daten"][0]["zustand"] == "laeuft", 15))
                self.assertTrue(any("ohne Absicherung" in z for z in cm.output))
                s = v.status()["daten"][0]
                self.assertIs(s["abgesichert"], False)
                self.assertIn("Ohne Absicherung", " ".join(x["text"] for x in v.ausgabe(1, 50)["daten"]))
                e = v.herunterfahren()                 # Simulator läuft und lässt sich normal stoppen
                self.assertEqual(e["daten"]["gestoppt"], [1])
                for d in self.ordner.glob("pids*.txt"):
                    d.unlink()
        messung("K-S3-6", {"faelle": ["Job geschlossen", "Windows-Fehler 5 (nachgebildet)"],
                           "status_abgesichert": False, "warnung_im_log": True, "simulator_lief": True})

    def test_k_s3_7_handle_nicht_vererbbar(self):
        job = windows_job.SimulatorJob()
        pruefer = (r"import ctypes, sys, time; from ctypes import wintypes; "
                   r"k = ctypes.WinDLL('kernel32', use_last_error=True); "
                   r"k.QueryInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, "
                   r"wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)); buf = ctypes.create_string_buffer(48); "
                   r"ok = k.QueryInformationJobObject(int(sys.argv[1]), 1, buf, 48, None); "
                   r"print('HANDLE_PRUEFUNG', bool(ok), ctypes.get_last_error(), flush=True); "
                   r"sys.stdin.readline()")
        with job._lock:
            job._anlegen()          # Handle vorab anlegen, damit sein Wert dem Prüfprozess übergeben werden kann
        # Gegenprobe: dieselbe Abfrage (Klasse 1, exakt 48 Byte) gelingt im eigenen Prozess mit diesem Handle
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.QueryInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD,
                                                  ctypes.POINTER(wintypes.DWORD))
        puffer = ctypes.create_string_buffer(48)
        self.assertTrue(k32.QueryInformationJobObject(job.handle_wert, 1, puffer, 48, None),
                        f"Gegenprobe im eigenen Prozess fehlgeschlagen ({ctypes.get_last_error()})")
        v = SimulatorVerwaltung(befehl_bauer=lambda k: [sys.executable, "-B", "-c", pruefer, str(job.handle_wert)],
                                atexit_registrieren=False, job=job, zeiten=Zeiten(start_bestaetigung=0.2, takt=0.02))
        self.assertTrue(v.starten({"team": 2, "broker": "broker.test"})["ok"])

        def zeile():
            return next((x["text"] for x in v.ausgabe(2, 50)["daten"] if x["text"].startswith("HANDLE_PRUEFUNG")), None)
        self.assertTrue(warte(lambda: zeile() is not None, 15))
        self.assertTrue(job.enthaelt(v.status()["daten"][1]["pid_starter"]))
        v.herunterfahren()
        _, ok, code = zeile().split()
        vererbbar = job.handle_vererbbar()
        job.schliessen()
        messung("K-S3-7", {"handle_flag_inherit": vererbbar, "abfrage_im_kindprozess_erfolgreich": ok == "True",
                           "windows_fehler_im_kindprozess": int(code)})
        self.assertIs(vererbbar, False)
        self.assertEqual(ok, "False", "das Job-Handle ist im Simulatorprozess gültig – es wurde vererbt")
        self.assertEqual(int(code), 6, "erwartet ERROR_INVALID_HANDLE (6) im Simulatorprozess")


if __name__ == "__main__":
    unittest.main()

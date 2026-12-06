"""
Prozessverwaltung mit dem steuerbaren Testprogramm _fake_simulator.py (echte Prozesse, kein MQTT).
Zeiten verkürzt: Neustart 0,2/0,4/0,6 s (+0,05 s pro Team), Stoppfrist 3 s, terminate-Nachfrist 2 s (Reserve für langsame Rechner).
"""

import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import _pfad
from dozent import prozesse
from dozent.prozesse import SimulatorKonfig, SimulatorVerwaltung, Zeiten

# stabil_nach bewusst lang: Ein Python-Start kann auf einem langsamen Rechner unter Last ≥ 1 s dauern;
# mit kurzer Frist würde der Zähler auch bei «sofort» scheiternden Testprozessen zurückgesetzt.
# Die Rücksetzung selbst prüft test_zaehler_nach_stabilem_lauf_zurueckgesetzt mit eigener Frist.
# AP5.2: kein voreingestellter Broker mehr – die Tests geben einen nie kontaktierten Namen an (Fake-Simulator)
B = "broker.test"

KURZ = Zeiten(neustart_wartezeiten=(0.2, 0.4, 0.6), team_versatz=0.05, stabil_nach=30.0,
              stopp_frist=3.0, terminate_frist=2.0, start_bestaetigung=0.6, takt=0.02)


def warte(bedingung, sekunden=10):
    ende = time.time() + sekunden
    while time.time() < ende:
        if bedingung():
            return True
        time.sleep(0.02)
    return bedingung()


class Basis(unittest.TestCase):
    zeiten = KURZ

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap5_")
        self.ordner = Path(self._tmp.name)
        self.modi = {}            # team -> (modus, zusätzliche Argumente)
        self.aufrufe = []
        self.v = SimulatorVerwaltung(befehl_bauer=self.befehl, zeiten=self.zeiten, atexit_registrieren=False)

    def tearDown(self):
        self.v.herunterfahren()
        for pid in self.echte_pids():
            warte(lambda pid=pid: not _pfad.pid_laeuft(pid), 5)
            self.assertFalse(_pfad.pid_laeuft(pid), f"Prozess {pid} läuft noch")
        self.assertFalse([t.name for t in threading.enumerate() if t.name.startswith("sim-team")],
                         "Überwachungs-Threads laufen noch")
        self._tmp.cleanup()

    def befehl(self, konfig):
        self.aufrufe.append(konfig.team)
        modus, extra = self.modi.get(konfig.team, ("normal", []))
        return [sys.executable, "-B", str(_pfad.FAKE_SIMULATOR), str(konfig.team), "--modus", modus,
                "--pid-datei", str(self.ordner / f"pids{konfig.team}.txt"), *extra]

    def echte_pids(self, team=None):
        dateien = [self.ordner / f"pids{team}.txt"] if team else self.ordner.glob("pids*.txt")
        return [int(z) for d in dateien if d.exists() for z in d.read_text().split()]

    def st(self, team):
        return self.v.status()["daten"][team - 1]

    def starten(self, team, **k):
        e = self.v.starten({"team": team, "broker": B, **k})
        self.assertTrue(e["ok"], e)
        return e

    def warte_zustand(self, team, zustand, sekunden=10):
        self.assertTrue(warte(lambda: self.st(team)["zustand"] == zustand, sekunden),
                        f"Team {team}: erwartet {zustand}, ist {self.st(team)}")


class TestStartUndStopp(Basis):
    def test_start_stopp_ein_team(self):                                   # A1
        e = self.starten(1)
        self.assertEqual(e["daten"]["zustand"], "startet")
        self.warte_zustand(1, "laeuft")
        s = self.st(1)
        self.assertEqual((s["seed"], s["starts"], s["broker"]), (1001, 1, B))
        self.assertTrue(self.v.stoppen(1)["ok"])
        self.warte_zustand(1, "gestoppt")
        s = self.st(1)
        self.assertEqual((s["exit_code"], s["erzwungen_beendet"]), (0, False))
        self.assertTrue(warte(lambda: not self.v._teams[1].threads_laufen(), 3))

    def test_zehn_teams_parallel(self):                                    # A2
        for nr in range(1, 11):
            self.starten(nr)
        for nr in range(1, 11):
            self.warte_zustand(nr, "laeuft")
        t0 = time.perf_counter()
        e = self.v.alle_stoppen()
        dauer = time.perf_counter() - t0
        self.assertTrue(e["ok"])
        self.assertEqual(sorted(e["daten"]["gestoppt"]), list(range(1, 11)))
        self.assertEqual((e["daten"]["erzwungen"], e["daten"]["nicht_beendet"]), ([], []))
        self.assertLess(dauer, 5.0)                                # parallel, nicht 10 × nacheinander
        self.assertEqual({self.st(n)["exit_code"] for n in range(1, 11)}, {0})
        self.assertEqual(len(set(self.echte_pids())), 10)

    def test_status_aller_teams_und_e11(self):
        e = self.v.status()
        self.assertEqual((e["ok"], len(e["daten"])), (True, 10))
        self.assertEqual({s["zustand"] for s in e["daten"]}, {"gestoppt"})
        self.assertEqual(self.v.stoppen(4), {"ok": True, "daten": {"team": 4, "zustand": "gestoppt"}})
        self.assertFalse(self.v.status.__self__ is None)

    def test_ohne_konsolenfenster(self):                                   # A22
        original = prozesse.subprocess.Popen
        aufrufe = []

        def spion(*a, **k):
            aufrufe.append(k)
            return original(*a, **k)
        with mock.patch.object(prozesse.subprocess, "Popen", spion):
            self.starten(2)
            self.warte_zustand(2, "laeuft")
        self.assertEqual(aufrufe[0]["creationflags"] & prozesse.CREATE_NO_WINDOW, prozesse.CREATE_NO_WINDOW)
        self.assertEqual((aufrufe[0]["stdin"], aufrufe[0]["stdout"]), (prozesse.subprocess.PIPE, prozesse.subprocess.PIPE))


class TestNeustartstrategie(Basis):
    def test_exit2_drei_neustarts_dann_fehler(self):                       # A4
        self.modi[2] = ("exit2", ["--dauer", "0.05"])
        beobachtet = []
        t0 = time.perf_counter()
        self.starten(2)

        def fertig():
            s = self.st(2)
            if s["zustand"] == "neustart_geplant" and s["meldung"] not in [b["meldung"] for b in beobachtet]:
                beobachtet.append(s)
            return s["zustand"] == "fehler"
        self.assertTrue(warte(fertig, 20))
        dauer = time.perf_counter() - t0
        s = self.st(2)
        self.assertEqual((s["starts"], s["exit_code"], s["versuch"]), (4, 2, 3))
        self.assertIn("Nach 3 Versuchen keine Verbindung zum MQTT-Broker broker.test:1883", s["meldung"])
        self.assertIn("manuell neu starten", s["meldung"])
        texte = " | ".join(b["meldung"] for b in beobachtet)
        for n, w in ((1, "0.25"), (2, "0.45"), (3, "0.65")):
            self.assertIn(f"Neuer Versuch in {w} s (Versuch {n} von 3)", texte)
        self.assertGreaterEqual(dauer, 0.25 + 0.45 + 0.65)            # Wartezeiten eingehalten
        time.sleep(1.0)
        self.assertEqual(self.st(2)["starts"], 4)                     # keine Endlosschleife

    def test_konfigurationsfehler_kein_neustart(self):                    # A5
        self.modi[3] = ("konfigfehler", [])
        self.starten(3)
        self.warte_zustand(3, "fehler")
        s = self.st(3)
        self.assertEqual(s["starts"], 1)
        self.assertIn("Ungültige Simulator-Konfiguration: Teamnummer muss zwischen 1 und 10", s["meldung"])

    def test_absturz_und_unerwartetes_ende0(self):                        # A6, D6
        self.modi[4] = ("absturz", ["--dauer", "0.05"])
        self.modi[5] = ("ende0", ["--dauer", "0.05"])
        self.starten(4)
        self.starten(5)
        self.warte_zustand(4, "fehler", 20)
        self.warte_zustand(5, "fehler", 20)
        s4, s5 = self.st(4), self.st(5)
        self.assertEqual((s4["starts"], s4["exit_code"], s5["starts"], s5["exit_code"]), (4, 1, 4, 0))
        self.assertIn("Exit-Code 1", s4["meldung"])
        self.assertIn("RuntimeError", s4["meldung"])                  # letzte Ausgabe (Fehlerspur)
        self.assertIn("ohne Stoppbefehl", s5["meldung"])

    def test_zaehler_nach_stabilem_lauf_zurueckgesetzt(self):             # A7
        self.v = SimulatorVerwaltung(befehl_bauer=self.befehl, atexit_registrieren=False,
                                     zeiten=Zeiten(neustart_wartezeiten=(0.2, 0.4, 0.6), team_versatz=0.05,
                                                   stabil_nach=1.5, stopp_frist=3.0, terminate_frist=2.0,
                                                   start_bestaetigung=0.6, takt=0.02))
        self.modi[6] = ("absturz", ["--dauer", "2.0"])               # läuft jeweils länger als stabil_nach
        self.starten(6)
        self.assertTrue(warte(lambda: self.st(6)["starts"] >= 5, 25))
        s = self.st(6)
        self.assertNotEqual(s["zustand"], "fehler")
        self.assertLessEqual(s["versuch"], 1)
        ausgabe = " ".join(x["text"] for x in self.v.ausgabe(6, 200)["daten"])
        self.assertIn("Neustartzähler zurückgesetzt", ausgabe)

    def test_versatz_pro_team(self):
        z = Zeiten()
        self.assertEqual([z.wartezeit(v, 1) for v in (1, 2, 3)], [5.0, 15.0, 30.0])
        self.assertEqual([z.wartezeit(v, 10) for v in (1, 2, 3)], [9.5, 19.5, 34.5])
        self.assertEqual((prozesse.MAX_NEUSTARTS, prozesse.STABIL_NACH, prozesse.STOPP_FRIST,
                          prozesse.TERMINATE_FRIST, prozesse.AUSGABE_ZEILEN), (3, 120.0, 12.0, 3.0, 200))


class TestManuellerNeustart(Basis):
    def test_aus_fehler(self):                                            # A8
        zaehler = self.ordner / "z7.txt"
        self.modi[7] = ("exit2", ["--dauer", "0.05", "--zaehler-datei", str(zaehler), "--erfolg-ab", "5"])
        self.starten(7)
        self.warte_zustand(7, "fehler", 20)
        e = self.v.neu_starten(7)
        self.assertTrue(e["ok"], e)
        self.warte_zustand(7, "laeuft")
        self.assertEqual((self.st(7)["starts"], self.st(7)["versuch"]), (5, 0))

    def test_aus_neustart_geplant_bricht_wartezeit_ab(self):
        self.v = SimulatorVerwaltung(befehl_bauer=self.befehl, atexit_registrieren=False,
                                     zeiten=Zeiten(neustart_wartezeiten=(30, 30, 30), team_versatz=0,
                                                   stopp_frist=3, terminate_frist=2, start_bestaetigung=0.6, takt=0.02))
        zaehler = self.ordner / "z8.txt"
        self.modi[8] = ("exit2", ["--dauer", "0.05", "--zaehler-datei", str(zaehler), "--erfolg-ab", "2"])
        self.starten(8)
        self.warte_zustand(8, "neustart_geplant")
        self.assertGreater(self.st(8)["naechster_versuch_in_s"], 20)
        t0 = time.perf_counter()
        self.assertTrue(self.v.neu_starten(8)["ok"])
        self.warte_zustand(8, "laeuft")
        self.assertLess(time.perf_counter() - t0, 5)
        self.assertEqual((self.st(8)["starts"], self.st(8)["versuch"]), (2, 0))

    def test_aus_laeuft_geordnet(self):
        self.starten(9)
        self.warte_zustand(9, "laeuft")
        self.assertTrue(self.v.neu_starten(9)["ok"])
        self.assertTrue(warte(lambda: self.st(9)["starts"] == 2 and self.st(9)["zustand"] == "laeuft"))
        self.assertEqual((self.st(9)["exit_code"], self.st(9)["erzwungen_beendet"]), (0, False))

    def test_neue_konfiguration_beim_neustart(self):
        self.starten(1)
        self.warte_zustand(1, "laeuft")
        self.v.stoppen(1)
        self.warte_zustand(1, "gestoppt")
        self.assertTrue(self.v.neu_starten(1, {"team": 1, "broker": "localhost"})["ok"])
        self.warte_zustand(1, "laeuft")
        self.assertEqual(self.st(1)["broker"], "localhost")
        self.assertFalse(self.v.neu_starten(1, {"team": 2})["ok"])
        self.assertFalse(self.v.neu_starten(5)["ok"])                  # nie gestartet, keine Konfiguration


class TestAblehnungen(Basis):
    def test_doppelter_start_und_start_waehrend_stopp(self):              # A9
        self.modi[1] = ("langsam", ["--dauer", "0.8"])
        self.starten(1)
        self.warte_zustand(1, "laeuft")
        e = self.v.starten({"team": 1, "broker": B})
        self.assertEqual(e, {"ok": False, "fehler": "Simulator für Team 1 läuft bereits."})
        self.v.stoppen(1)
        self.assertEqual(self.st(1)["zustand"], "stoppt")
        self.assertIn("wird gerade gestoppt", self.v.starten({"team": 1, "broker": B})["fehler"])
        self.assertIn("wird gerade gestoppt", self.v.neu_starten(1)["fehler"])
        self.warte_zustand(1, "gestoppt")
        self.assertFalse(self.st(1)["erzwungen_beendet"])              # A12: langsam, aber innerhalb der Frist

    def test_ungueltige_konfiguration_ohne_prozessstart(self):            # A10
        faelle = [({"team": 11, "broker": B}, "Teamnummer"), ({"team": 1, "broker": B, "port": 0}, "Port"),
                  ({"team": 1, "broker": B, "startwerte": {"co2": 10}}, "ausserhalb"),
                  ({"team": 1, "broker": B, "farbe": "rot"}, "Unbekannte"),
                  ({"team": 1, "broker": "a b"}, "Broker"), ({"team": 1, "broker": B, "intervall": 0}, "Intervall"),
                  ({"team": 1, "broker": B, "seed": "x"}, "Zufallsstartwert"),
                  ({"team": 1, "broker": B, "basis": "a/b"}, "Basis"), ("x", "Objekt"),
                  ({"team": 1}, "Kein MQTT-Broker konfiguriert"),                      # AP5.2: kein Standardbroker
                  ({"team": 1, "broker": None}, "Kein MQTT-Broker konfiguriert")]
        for konfig, teil in faelle:
            with self.subTest(konfig=konfig):
                e = self.v.starten(konfig)
                self.assertFalse(e["ok"])
                self.assertIn(teil, e["fehler"])
        self.assertEqual(self.aufrufe, [])

    def test_nach_herunterfahren_kein_start(self):
        self.v.herunterfahren()
        self.assertIn("heruntergefahren", self.v.starten({"team": 1})["fehler"])

    def test_ungueltige_teamnummer_in_methoden(self):
        for f in (lambda: self.v.stoppen(0), lambda: self.v.neu_starten(11), lambda: self.v.ausgabe(12)):
            self.assertFalse(f()["ok"])


class TestStoppVarianten(Basis):
    def test_haengender_prozess_wird_erzwungen_beendet(self):             # A11, A16
        self.modi[2] = ("haengt", [])
        self.starten(2)
        self.warte_zustand(2, "laeuft")
        echte = self.echte_pids(2)[0]
        t0 = time.perf_counter()
        self.v.stoppen(2)
        self.warte_zustand(2, "gestoppt", 15)
        dauer = time.perf_counter() - t0
        s = self.st(2)
        self.assertTrue(s["erzwungen_beendet"])
        self.assertIn(f"reagierte nicht innerhalb von {self.zeiten.stopp_frist:g} s", s["meldung"])
        self.assertGreaterEqual(dauer, self.zeiten.stopp_frist)
        self.assertTrue(warte(lambda: not _pfad.pid_laeuft(echte), 5), "Interpreter läuft nach terminate() weiter")
        self.assertFalse(_pfad.pid_laeuft(s["pid_starter"]))

    def test_stopp_waehrend_neustart_geplant(self):                       # A13
        self.v = SimulatorVerwaltung(befehl_bauer=self.befehl, atexit_registrieren=False,
                                     zeiten=Zeiten(neustart_wartezeiten=(30, 30, 30), stopp_frist=3,
                                                   terminate_frist=2, takt=0.02))
        self.modi[3] = ("exit2", ["--dauer", "0.05"])
        self.starten(3)
        self.warte_zustand(3, "neustart_geplant")
        self.v.stoppen(3)
        self.warte_zustand(3, "gestoppt", 3)
        time.sleep(0.5)
        self.assertEqual(self.st(3)["starts"], 1)
        self.assertIsNone(self.st(3)["naechster_versuch_in_s"])

    def test_alle_stoppen_gemischt(self):                                  # A14
        self.modi.update({4: ("haengt", []), 5: ("langsam", ["--dauer", "0.5"])})
        for nr in (1, 2, 3, 4, 5):
            self.starten(nr)
        for nr in (1, 2, 3, 4, 5):
            self.warte_zustand(nr, "laeuft")
        t0 = time.perf_counter()
        e = self.v.herunterfahren()
        dauer = time.perf_counter() - t0
        self.assertTrue(e["ok"])
        self.assertEqual((e["daten"]["erzwungen"], e["daten"]["nicht_beendet"]), ([4], []))
        self.assertLessEqual(dauer, self.zeiten.stopp_frist + self.zeiten.terminate_frist + 1.5)
        for pid in self.echte_pids():
            self.assertTrue(warte(lambda pid=pid: not _pfad.pid_laeuft(pid), 5))

    def test_stopp_aus_fehler_quittiert(self):
        self.modi[6] = ("konfigfehler", [])
        self.starten(6)
        self.warte_zustand(6, "fehler")
        self.v.stoppen(6)
        self.warte_zustand(6, "gestoppt")


class TestUeberwachung(Basis):
    def test_viel_ausgabe_blockiert_nicht(self):                          # A15
        self.modi[7] = ("viel_ausgabe", [])
        self.starten(7)
        self.warte_zustand(7, "laeuft")
        time.sleep(1.0)
        self.assertEqual(self.st(7)["zustand"], "laeuft")
        self.assertEqual(len(self.v.ausgabe(7, 500)["daten"]), 200)          # Ringpuffer begrenzt
        self.assertEqual(len(self.v._teams[7]._ausgabe), 200)
        t0 = time.perf_counter()
        self.v.stoppen(7)
        self.warte_zustand(7, "gestoppt")
        self.assertLess(time.perf_counter() - t0, self.zeiten.stopp_frist)    # kein terminate() nötig
        self.assertFalse(self.st(7)["erzwungen_beendet"])

    def test_popen_pid_ist_startprogramm(self):                           # A16
        self.starten(8)
        self.warte_zustand(8, "laeuft")
        echte = self.echte_pids(8)[0]
        starter = self.st(8)["pid_starter"]
        if sys.prefix != sys.base_prefix:
            self.assertNotEqual(starter, echte)          # venv: Startprogramm ≠ Interpreter (AP4 Befund 1)
        self.v.stoppen(8)
        self.warte_zustand(8, "gestoppt")
        self.assertTrue(warte(lambda: not _pfad.pid_laeuft(echte) and not _pfad.pid_laeuft(starter), 5))

    def test_status_aus_mehreren_threads(self):                           # A17
        fehler, stopp = [], threading.Event()

        def abfragen():
            while not stopp.is_set():
                try:
                    e = self.v.status()
                    assert e["ok"] and len(e["daten"]) == 10
                    self.v.ausgabe(1, 10)
                except Exception as x:
                    fehler.append(repr(x))
        threads = [threading.Thread(target=abfragen) for _ in range(8)]
        for t in threads:
            t.start()
        for nr in (1, 2, 3):
            self.starten(nr)
        for nr in (1, 2, 3):
            self.warte_zustand(nr, "laeuft")
        self.v.alle_stoppen()
        stopp.set()
        for t in threads:
            t.join()
        self.assertEqual(fehler, [])

    def test_online_meldung_bestaetigt_start(self):                       # A18
        self.v = SimulatorVerwaltung(befehl_bauer=self.befehl, atexit_registrieren=False,
                                     zeiten=Zeiten(start_bestaetigung=30, stopp_frist=3, terminate_frist=2, takt=0.02))
        self.starten(9)
        time.sleep(0.5)
        self.assertEqual(self.st(9)["zustand"], "startet")
        self.v.online_meldung(9, True)
        self.warte_zustand(9, "laeuft", 2)
        self.assertTrue(self.st(9)["online"])

    def test_fehlerisolation(self):                                       # A3
        self.modi.update({3: ("absturz", ["--dauer", "0.05"]), 5: ("haengt", [])})
        for nr in (1, 2, 3, 4, 5, 6):
            self.starten(nr)
        self.warte_zustand(3, "fehler", 20)
        self.v.stoppen(5)
        self.warte_zustand(5, "gestoppt", 5)
        for nr in (1, 2, 4, 6):
            s = self.st(nr)
            self.assertEqual((s["zustand"], s["starts"], s["versuch"]), ("laeuft", 1, 0), f"Team {nr}")


if __name__ == "__main__":
    unittest.main()

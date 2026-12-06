"""
AP5.2: Team- und Brokerverwaltung, Simulatorsteuerung über die API, Einzelinstanz der App, Logdatei (S6).

- Simulatorprozesse nur mit dem Testprogramm _fake_simulator.py (kein MQTT, kein Netzwerk). Der Broker-Name
  «broker.test» wird nie kontaktiert.
- Sperr- und Logdatei liegen immer in einem eigenen Testordner (LOCALAPPDATA umgeleitet), nie in den echten
  Benutzerdaten.
- Der Skripttest der zweiten Instanz verwendet zusätzlich eine Datenbank unter einem als OneDrive gesetzten
  Ordner: Selbst wenn die Sperre versagte, endete der Start vor jedem Fenster.
"""

import contextlib
import inspect
import io
import logging
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import _pfad
import webview
from common import topics
from common.datenbank import Datenbank
from common.einzelinstanz import Einzelinstanz
from dozent import app
from dozent.api import DozentenApi
from dozent.mappings import EingabeFehler, MappingVerwaltung
from dozent.prozesse import SimulatorVerwaltung, Zeiten, simulator_befehl
from dozent.teams import StartNichtMoeglich, TeamVerwaltung
from simulator import hallenbad

APP_PY = _pfad.SRC / "dozent" / "app.py"
KURZ = Zeiten(neustart_wartezeiten=(0.2, 0.4, 0.6), team_versatz=0.05, stabil_nach=30.0,
              stopp_frist=3.0, terminate_frist=2.0, start_bestaetigung=0.6, takt=0.02)
GEHEIMNAME = "Geheimteam Müller-4711"


def warte(bedingung, sekunden=10):
    ende = time.time() + sekunden
    while time.time() < ende:
        if bedingung():
            return True
        time.sleep(0.02)
    return bedingung()


class DbBasis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap52_")
        self.ordner = Path(self._tmp.name)
        self.v, _ = MappingVerwaltung.oeffnen(self.ordner / "dozent.db")
        self.db = self.v.db
        self.tv = TeamVerwaltung(self.db)

    def tearDown(self):
        self._tmp.cleanup()


# ------------------------------------------------------------------ Teams und Broker (ohne Prozesse)

class TestBrokerUndTeams(DbBasis):
    def test_ohne_broker_kein_start(self):
        b = self.tv.broker()
        self.assertEqual((b["gespeichert"], b["gueltig"]), (None, False))
        with self.assertRaisesRegex(StartNichtMoeglich, "Noch kein MQTT-Broker konfiguriert"):
            self.tv.simulator_konfig(1)

    def test_ungueltiger_broker_wird_nicht_gespeichert(self):
        for host, port, basis in (("::1", 1883, "Kurs"), ("[fe80::1]", 1883, "Kurs"), ("mqtt://x", 1883, "Kurs"),
                                  ("a b", 1883, "Kurs"), ("host:1883", 1883, "Kurs"), ("300.1.1.1", 1883, "Kurs"),
                                  ("broker.schule", 0, "Kurs"), ("broker.schule", 1883, "x" * 33),  # AP5.3 (S5): Grenze 32
                                  ("broker.schule", 1883, "a/b"), ("broker.schule", 1883, "Abnahme 2"),
                                  ("", None, "")):
            with self.subTest(host=host, port=port, basis=basis):
                with self.assertRaises(EingabeFehler) as ctx:
                    self.tv.broker_speichern(host, port, basis)
                self.assertTrue(ctx.exception.daten["fehlerliste"])
                self.assertIsNone(self.db.broker_laden())

    def test_broker_speichern_und_aendern(self):
        self.assertEqual(self.tv.broker_speichern("192.168.1.20", 1883, "Kurs-A"),
                         {"host": "192.168.1.20", "port": 1883, "basis": "Kurs-A"})
        self.tv.broker_speichern("broker.schule.local", 8883, "B-TGA-23-T-a")
        self.assertEqual(self.tv.broker()["gespeichert"],
                         {"host": "broker.schule.local", "port": 8883, "basis": "B-TGA-23-T-a"})
        with self.db.verbindung() as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM broker").fetchone()[0], 1)      # genau eine Zeile

    def test_inaktives_team_nicht_startbar(self):
        self.tv.broker_speichern("broker.test", 1883, "Kurs")
        t = self.tv.teams()[2]
        self.tv.team_speichern(3, t["name"], False, None, None)
        with self.assertRaisesRegex(StartNichtMoeglich, "Team 3 ist inaktiv"):
            self.tv.simulator_konfig(3)

    def test_konfig_aus_datenbank_mit_abgeleiteten_topics(self):
        self.tv.broker_speichern("broker.test", 1884, "Kurs")
        self.tv.team_speichern(4, "Delfine", True, 4711, {"temp_wasser": 27.5})
        k = self.tv.simulator_konfig(4)
        self.assertEqual((k.team, k.broker, k.port, k.basis, k.seed, k.startwerte),
                         (4, "broker.test", 1884, "Kurs", 4711, {"temp_wasser": 27.5}))
        args = k.argumente()
        self.assertEqual(args[:7], ["4", "--broker", "broker.test", "--port", "1884", "--basis", "Kurs"])
        self.assertNotIn(hallenbad.BROKER_STANDARD, args)                 # öffentlicher Standard nie wirksam
        self.assertFalse([a for a in args if "/" in a and a != "Kurs"], args)   # keine freien Topics
        self.assertEqual(simulator_befehl(k)[3:], args)

    def test_team_topics_nur_eigene(self):
        praefixe = {n: TeamVerwaltung.team_topics(n, "Kurs") for n in range(1, 11)}
        for n, t in praefixe.items():
            self.assertEqual(t["praefix"], f"Kurs/team{n}")
            self.assertTrue(t["simulator"].startswith(t["praefix"] + "/"))
            self.assertTrue(t["online_simulator"].startswith(t["praefix"] + "/"))
            for m, u in praefixe.items():
                if m != n:          # team1 ist kein Präfix von team10 (Trenner «/»)
                    self.assertFalse(u["simulator"].startswith(t["praefix"] + "/"), (n, m))

    def test_client_id_grenze_mit_maximaler_basis(self):
        self.assertLessEqual(len(f"{'x' * 12}-team10-sim"), 23)

    def test_team_pruefungen(self):
        faelle = [((0, "A", True, None, None), "Team"), ((11, "A", True, None, None), "Team"),
                  ((True, "A", True, None, None), "ganze Zahl"), ((1, "", True, None, None), "Teamname fehlt"),
                  ((1, "   ", True, None, None), "Teamname fehlt"), ((1, "x" * 41, True, None, None), "40 Zeichen"),
                  ((1, "A", 1, None, None), "aktiv"), ((1, "A", True, -1, None), "Zufallsstartwert"),
                  ((1, "A", True, 2 ** 31, None), "Zufallsstartwert"), ((1, "A", True, "5", None), "Zufallsstartwert"),
                  ((1, "A", True, None, {"gibts_nicht": 1}), ""), ((1, "A", True, None, "x"), "")]
        vorher = self.tv.teams()
        for argumente, teil in faelle:
            with self.subTest(argumente=argumente):
                with self.assertRaisesRegex(EingabeFehler, teil):
                    self.tv.team_speichern(*argumente)
        self.assertEqual(self.tv.teams(), vorher)

    def test_team_speichern_erhaelt_teams_1_bis_10(self):
        neu = self.tv.team_speichern(7, "  Haie  ", True, 0, {"co2": 800})
        self.assertEqual(neu, {"nummer": 7, "name": "Haie", "aktiv": True, "seed": 0, "startwerte": {"co2": 800}})
        self.assertEqual([t["nummer"] for t in self.tv.teams()], list(range(1, 11)))
        self.assertEqual(self.tv.team_speichern(7, "x" * 40, True, None, None)["name"], "x" * 40)

    def test_abweichungen(self):
        self.tv.broker_speichern("broker.test", 1883, "Kurs")
        k = self.tv.simulator_konfig(2)
        team = self.tv.teams()[1]
        gespeichert = self.tv.broker()["gespeichert"]
        self.assertEqual(TeamVerwaltung.abweichungen(team, gespeichert, k), [])
        self.assertEqual(TeamVerwaltung.abweichungen(team, gespeichert, None), [])
        self.assertEqual(TeamVerwaltung.abweichungen(dict(team, seed=5), dict(gespeichert, port=1884), k),
                         ["port", "seed"])


# ------------------------------------------------------------------ API mit echter Prozessverwaltung (Fake)

class TestApiSimulatoren(DbBasis):
    def setUp(self):
        super().setUp()
        self.aufrufe = []
        self.sim = SimulatorVerwaltung(befehl_bauer=self.befehl, zeiten=KURZ, atexit_registrieren=False)
        self.api = DozentenApi(self.v, dateidialog=lambda *a: None, teams=self.tv, simulatoren=self.sim)

    def tearDown(self):
        self.sim.herunterfahren()
        for pid in self.pids():
            self.assertTrue(warte(lambda pid=pid: not _pfad.pid_laeuft(pid), 5), f"Prozess {pid} läuft noch")
        self.sim.job.schliessen()
        super().tearDown()

    def befehl(self, konfig):
        self.aufrufe.append(konfig)
        return [sys.executable, "-B", str(_pfad.FAKE_SIMULATOR), str(konfig.team), "--modus", "normal",
                "--pid-datei", str(self.ordner / f"pids{konfig.team}.txt")]

    def pids(self):
        return [int(z) for d in self.ordner.glob("pids*.txt") for z in d.read_text().split()]

    def status(self, team):
        a = self.api.simulatoren_status()
        self.assertTrue(a["ok"], a)
        return a["daten"]["teams"][team - 1]

    def fehlerart(self, antwort):
        self.assertEqual(set(antwort), {"ok", "daten", "fehler"})
        self.assertFalse(antwort["ok"], antwort)
        return antwort["daten"]["art"]

    def test_start_ohne_broker_abgelehnt(self):
        a = self.api.simulator_starten(1)
        self.assertEqual(self.fehlerart(a), "start_nicht_moeglich")
        self.assertIn("Noch kein MQTT-Broker konfiguriert", a["fehler"])
        self.assertEqual(self.aufrufe, [])
        s = self.status(1)
        self.assertEqual((s["zustand"], s["starts"], s["startbar"]), ("gestoppt", 0, False))   # nie gestartet
        self.assertFalse(self.api.simulatoren_status()["daten"]["broker"]["gueltig"])

    def test_start_inaktives_team_abgelehnt(self):
        self.tv.broker_speichern("broker.test", 1883, "Kurs")
        self.tv.team_speichern(5, "Team 5", False, None, None)
        self.assertEqual(self.fehlerart(self.api.simulator_starten(5)), "start_nicht_moeglich")
        self.assertEqual(self.aufrufe, [])
        self.assertFalse(self.status(5)["startbar"])
        self.assertTrue(self.status(4)["startbar"])

    def test_nur_teamnummer_wird_angenommen(self):
        self.tv.broker_speichern("broker.test", 1883, "Kurs")
        for argumente in (({"team": 1, "broker": "test.mosquitto.org"},), ("1",), (1.0,), (True,), (11,), (),
                          (1, "zu viel")):
            with self.subTest(argumente=argumente):
                self.assertEqual(self.fehlerart(self.api.simulator_starten(*argumente)), "eingabe")
        self.assertEqual(self.aufrufe, [])

    def test_start_mehrfachstart_neustart_stopp(self):
        self.tv.broker_speichern("broker.test", 1883, "Kurs")
        a = self.api.simulator_starten(2)
        self.assertTrue(a["ok"], a)
        self.assertTrue(warte(lambda: self.status(2)["zustand"] == "laeuft"))
        self.assertEqual(len(self.aufrufe), 1)
        k = self.aufrufe[0]
        self.assertEqual((k.team, k.broker, k.port, k.basis), (2, "broker.test", 1883, "Kurs"))
        s = self.status(2)
        self.assertEqual((s["broker"], s["port"], s["basis"], s["abweichungen"], s["startbar"]),
                         ("broker.test", 1883, "Kurs", [], False))
        self.assertIsNotNone(s["laufzeit_s"])
        self.assertIn("abgesichert", s)
        for feld in ("versuch", "max_versuche", "naechster_versuch_in_s", "exit_code"):
            self.assertIn(feld, s)
        # Mehrfachstart: abgelehnt, kein zweiter Prozess
        self.assertEqual(self.fehlerart(self.api.simulator_starten(2)), "simulator")
        self.assertEqual(len(self.aufrufe), 1)
        # Konfiguration ändern: wirkt erst beim nächsten Start, Hinweis in der Statusanzeige
        self.tv.broker_speichern("broker.test", 1884, "Kurs")
        self.assertEqual(self.status(2)["abweichungen"], ["port"])
        self.assertEqual(self.status(2)["port"], 1883)
        self.assertTrue(self.api.simulator_neu_starten(2)["ok"])
        self.assertTrue(warte(lambda: len(self.aufrufe) == 2 and self.status(2)["zustand"] == "laeuft"))
        s = self.status(2)
        self.assertEqual((s["port"], s["abweichungen"], s["starts"]), (1884, [], 2))
        self.assertTrue(self.api.simulator_stoppen(2)["ok"])
        self.assertTrue(warte(lambda: self.status(2)["zustand"] == "gestoppt"))
        self.assertEqual(self.status(2)["exit_code"], 0)

    def test_alle_stoppen(self):
        self.tv.broker_speichern("broker.test", 1883, "Kurs")
        for n in (1, 3):
            self.assertTrue(self.api.simulator_starten(n)["ok"])
        self.assertTrue(warte(lambda: all(self.status(n)["zustand"] == "laeuft" for n in (1, 3))))
        self.assertTrue(self.api.simulatoren_alle_stoppen()["ok"])
        self.assertTrue(warte(lambda: all(self.status(n)["zustand"] == "gestoppt" for n in (1, 3))))

    def test_herunterfahren_nennt_nur_aktive_teams(self):          # Befund B5 der manuellen Abnahme
        self.tv.broker_speichern("broker.test", 1883, "Kurs")
        for n in (1, 2, 4):
            self.assertTrue(self.api.simulator_starten(n)["ok"])
        self.assertTrue(warte(lambda: all(self.status(n)["zustand"] == "laeuft" for n in (1, 2, 4))))
        self.assertTrue(self.api.simulator_stoppen(4)["ok"])
        self.assertTrue(warte(lambda: self.status(4)["zustand"] == "gestoppt"))
        e = self.sim.herunterfahren()
        self.assertTrue(e["ok"], e)
        self.assertEqual((sorted(e["daten"]["gestoppt"]), e["daten"]["erzwungen"], e["daten"]["nicht_beendet"]),
                         ([1, 2], [], []))
        self.assertEqual(self.sim.alle_stoppen()["daten"], {"gestoppt": [], "erzwungen": [], "nicht_beendet": []})

    def test_status_enthaelt_teamdaten(self):
        self.tv.team_speichern(6, "Robben", True, 99, {"co2": 700})
        s = self.status(6)
        for feld in ("team", "zustand", "meldung", "starts", "name", "aktiv", "seed_einstellung", "startwerte_anzahl", "abweichungen", "startbar"):
            self.assertIn(feld, s)
        self.assertEqual((s["name"], s["seed_einstellung"], s["startwerte_anzahl"]), ("Robben", 99, 1))

    def test_einstellungen_und_speichern_ueber_api(self):
        a = self.api.broker_speichern("::1", 1883, "Kurs")
        self.assertEqual(self.fehlerart(a), "eingabe")
        self.assertTrue(a["daten"]["fehlerliste"])
        self.assertTrue(self.api.broker_speichern("10.0.0.5", 1883, "Kurs")["ok"])
        self.assertTrue(self.api.team_speichern(1, "Neu", True, None, None)["ok"])
        e = self.api.simulator_einstellungen()["daten"]
        self.assertEqual(e["broker"]["gespeichert"], {"host": "10.0.0.5", "port": 1883, "basis": "Kurs"})
        self.assertEqual(e["teams"][0]["name"], "Neu")
        st = self.api.simulator_stammdaten()["daten"]
        self.assertEqual((st["teams"], st["max_basis"], st["max_teamname"]), (list(range(1, 11)), 32, 40))  # AP5.3 (S5): Grenze 32

    def test_api_ohne_mqtt_und_ohne_freie_befehle(self):
        namen = [n for n in dir(self.api) if not n.startswith("_")]
        for n in namen:
            self.assertFalse(any(w in n.lower() for w in ("mqtt", "publish", "senden", "befehl", "topic", "ausfuehren")),
                             n)
            parameter = list(inspect.signature(getattr(DozentenApi, n)).parameters)
            self.assertFalse([p for p in parameter if p in ("befehl", "kommando", "topic", "payload", "argumente")],
                             (n, parameter))

    def test_ohne_prozessverwaltung_nicht_verfuegbar(self):
        api = DozentenApi(self.v, teams=self.tv)
        for name, args in (("simulatoren_status", ()), ("simulator_starten", (1,)), ("simulator_stoppen", (1,)),
                           ("simulatoren_alle_stoppen", ())):
            with self.subTest(name=name):
                self.assertEqual(self.fehlerart(getattr(api, name)(*args)), "nicht_verfuegbar")


# ------------------------------------------------------------------ App: Einzelinstanz, Logdatei, M5

class AppBasis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap52_app_")
        self.ordner = Path(self._tmp.name)
        self._appdaten = tempfile.TemporaryDirectory(prefix="ap52_appdaten_")
        self.appdaten = Path(self._appdaten.name)
        self._umgebung = mock.patch.dict(os.environ, {"LOCALAPPDATA": str(self.appdaten)})
        self._umgebung.start()
        self.dozent_ordner = self.appdaten / "Transferarbeit-GA" / app.APP_UNTERORDNER
        self.sperrdatei = self.dozent_ordner / app.SPERRDATEI
        self.logdatei = self.dozent_ordner / app.LOGDATEI
        self._logger_zustand = {n: (list(logging.getLogger(n).handlers), logging.getLogger(n).level,
                                    logging.getLogger(n).propagate) for n in app.DATEI_LOGGER}
        self._pywebview_formatter = [(h, h.formatter) for h in logging.getLogger("pywebview").handlers]
        self._hooks = (sys.excepthook, threading.excepthook)

    def tearDown(self):
        sys.excepthook, threading.excepthook = self._hooks
        for name, (handler, stufe, weiter) in self._logger_zustand.items():
            logger = logging.getLogger(name)
            for h in logger.handlers:
                if getattr(h, "_dozent_datei", False) and h not in handler:
                    h.close()
            logger.handlers[:] = handler
            logger.setLevel(stufe)
            logger.propagate = weiter
        for h, f in self._pywebview_formatter:
            h.setFormatter(f)
        self._umgebung.stop()
        self._appdaten.cleanup()
        self._tmp.cleanup()

    def starten(self, argv, start=None):
        fenster = mock.Mock(name="fenster")
        cw = mock.Mock(return_value=fenster)
        st = start or mock.Mock(return_value=None)
        fehler = io.StringIO()
        with mock.patch.object(webview, "create_window", cw), mock.patch.object(webview, "start", st), \
                contextlib.redirect_stderr(fehler):
            code = app.main(argv)
        return code, fehler.getvalue(), cw, st

    def log_text(self):
        return self.logdatei.read_text(encoding="utf-8") if self.logdatei.exists() else ""


class TestEinzelinstanzApp(AppBasis):
    def test_zweite_instanz_im_prozess(self):
        db = self.ordner / "dozent.db"
        with Einzelinstanz(self.sperrdatei):
            vorbereiten = mock.Mock(wraps=app.vorbereiten)
            with mock.patch.object(app, "vorbereiten", vorbereiten):
                code, fehler, cw, st = self.starten(["--db", str(db)])
        self.assertEqual(code, 1)
        self.assertIn(app.BEREITS_AKTIV, fehler)
        cw.assert_not_called()
        st.assert_not_called()
        vorbereiten.assert_not_called()                  # weder Datenbank noch Simulatorverwaltung
        self.assertFalse(db.exists())
        self.assertEqual(self.log_text(), "")            # zweite Instanz schreibt keine Logdatei

    def test_sperre_nach_regulaerem_ende_frei(self):
        code, _, cw, _ = self.starten(["--db", str(self.ordner / "dozent.db")])
        self.assertEqual(code, 0)
        cw.assert_called_once()
        with Einzelinstanz(self.sperrdatei) as s:          # wieder erwerbbar
            self.assertTrue(s.gehalten)
        code, _, _, _ = self.starten(["--db", str(self.ordner / "dozent.db")])
        self.assertEqual(code, 0)

    def test_sperre_nach_fehler_frei(self):
        st = mock.Mock(side_effect=RuntimeError("Absturz"))
        code, _, _, _ = self.starten(["--db", str(self.ordner / "dozent.db")], start=st)
        self.assertEqual(code, 1)
        with Einzelinstanz(self.sperrdatei) as s:
            self.assertTrue(s.gehalten)

    def test_andere_sperrdatei_blockiert_nicht(self):
        with Einzelinstanz(self.appdaten / "Transferarbeit-GA" / "bridge" / "bridge.lock"):
            code, _, _, _ = self.starten(["--db", str(self.ordner / "dozent.db")])
        self.assertEqual(code, 0)

    def _skript(self, umgebung):
        return subprocess.run([sys.executable, "-B", str(APP_PY), "--db", str(self.ordner / "x" / "dozent.db")],
                              capture_output=True, text=True, encoding="utf-8", env=umgebung, timeout=60)

    def _halter(self, umgebung):
        code = ("import sys; from pathlib import Path; sys.path.insert(0, sys.argv[2]);"
                "from common.einzelinstanz import Einzelinstanz;"
                "sperre = Einzelinstanz(Path(sys.argv[1])).erwerben(); print('bereit', flush=True);"
                "sys.stdin.read()")
        p = subprocess.Popen([sys.executable, "-B", "-c", code, str(self.sperrdatei), str(_pfad.SRC)],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=umgebung)
        self.assertEqual(p.stdout.readline().strip(), "bereit")
        return p

    def test_zweite_instanz_als_skript_und_freigabe_nach_hartem_ende(self):
        # OneDrive = Testordner: Erwirbt app.py die Sperre, endet es mit «OneDrive ist nicht erlaubt» (nie ein Fenster)
        umgebung = dict(os.environ, OneDrive=str(self.ordner), PYTHONIOENCODING="utf-8",
                        LOCALAPPDATA=str(self.appdaten), PYTHONDONTWRITEBYTECODE="1")
        halter = self._halter(umgebung)
        try:
            p = self._skript(umgebung)
            self.assertEqual(p.returncode, 1, p.stderr)
            self.assertIn(app.BEREITS_AKTIV, p.stderr)
            self.assertNotIn("OneDrive", p.stderr)               # vor Datenbank und Fenster abgewiesen
            self.assertNotIn("Traceback", p.stderr)
        finally:
            halter.kill()                                         # hartes Ende des Halters
            halter.wait(10)
            halter.stdin.close()
            halter.stdout.close()
        p = self._skript(umgebung)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("OneDrive ist nicht erlaubt", p.stderr)     # Sperre war frei
        self.assertNotIn(app.BEREITS_AKTIV, p.stderr)


class TestLogdatei(AppBasis):
    def test_start_und_ende_protokolliert(self):
        code, _, _, _ = self.starten(["--db", str(self.ordner / "dozent.db")])
        self.assertEqual(code, 0)
        text = self.log_text()
        for teil in ("INFO dozent.app [MainThread]: Dozenten-Anwendung gestartet (Schema-Version 3",  # AP5.3 (S5): Schema-Version 3
                     "Teams angelegt: 1, 2, 3", "Fenster geschlossen.", "Dozenten-Anwendung beendet (Exit-Code 0)"):
            self.assertIn(teil, text)
        self.assertNotIn("DEBUG", text)
        for name in app.DATEI_LOGGER:                             # Handler entfernt und geschlossen
            self.assertFalse([h for h in logging.getLogger(name).handlers if getattr(h, "_dozent_datei", False)])
        self.assertEqual((sys.excepthook, threading.excepthook), self._hooks)   # Hooks zurückgesetzt

    def test_b6_hilfetext(self):                                    # Befund B6 der manuellen Abnahme
        ausgabe = io.StringIO()
        with contextlib.redirect_stdout(ausgabe), self.assertRaises(SystemExit) as ende:
            app.main(["--help"])
        self.assertEqual(ende.exception.code, 0)
        self.assertIn("Dozenten-Anwendung – Mapping-Verwaltung, Teams, Broker und Simulatoren", ausgabe.getvalue())

    def test_debug_stufe(self):
        h = app.dateilog_einrichten(self.ordner, True)
        self.assertEqual(h.level, logging.DEBUG)
        app.dateilog_entfernen(h)
        h = app.dateilog_einrichten(self.ordner, False)
        self.assertEqual(h.level, logging.INFO)
        self.assertEqual((h.maxBytes, h.backupCount, h.encoding), (1024 * 1024, 4, "utf-8"))
        app.dateilog_entfernen(h)

    def test_fehler_mit_vollstaendigem_traceback_in_datei(self):
        st = mock.Mock(side_effect=RuntimeError("Fehler-im-Fenster-4711"))
        code, fehler, _, _ = self.starten(["--db", str(self.ordner / "dozent.db")], start=st)
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", fehler)                     # Konsole ohne Details
        text = self.log_text()
        self.assertIn("Traceback (most recent call last)", text)
        self.assertIn("RuntimeError: Fehler-im-Fenster-4711", text)
        self.assertIn("ERROR dozent.app [MainThread]: Unerwarteter Fehler in der Oberfläche", text)
        self.assertNotIn("[pywebview] ", text)              # Konsolenformat der pywebview-Handler nicht übernommen

    def test_rotation(self):
        logger = logging.getLogger("dozent.ap52_rotation")
        logging.getLogger("dozent").setLevel(logging.INFO)
        h = app.dateilog_einrichten(self.ordner, False)
        try:
            zeile = "R" * 1000
            for _ in range(6 * 1100):                             # ≈ 6,9 MiB → mehr als 5 Dateien nötig
                logger.info(zeile)
        finally:
            app.dateilog_entfernen(h)
        namen = sorted(p.name for p in self.ordner.glob("dozent.log*"))
        self.assertEqual(namen, ["dozent.log", "dozent.log.1", "dozent.log.2", "dozent.log.3", "dozent.log.4"])
        for p in self.ordner.glob("dozent.log*"):
            self.assertLessEqual(p.stat().st_size, 1024 * 1024)

    def test_ausnahme_hooks(self):
        logging.getLogger("dozent").setLevel(logging.INFO)
        h = app.dateilog_einrichten(self.ordner, False)
        vorher = app._ausnahmen_protokollieren()
        try:
            try:
                raise ValueError("Hauptfehler-4711")
            except ValueError:
                sys.excepthook(*sys.exc_info())

            def kaputt():
                raise KeyError("Threadfehler-4711")
            t = threading.Thread(target=kaputt, name="test-thread")
            t.start()
            t.join()
        finally:
            sys.excepthook, threading.excepthook = vorher
            app.dateilog_entfernen(h)
        text = (self.ordner / app.LOGDATEI).read_text(encoding="utf-8")
        self.assertIn("Unbehandelter Fehler", text)
        self.assertIn("ValueError: Hauptfehler-4711", text)
        self.assertIn("Unbehandelter Fehler im Thread test-thread", text)
        self.assertIn("KeyError: 'Threadfehler-4711'", text)
        self.assertEqual(text.count("Traceback (most recent call last)"), 2)

    def test_datenschutz_teamname_und_pfade(self):
        logging.getLogger("dozent").setLevel(logging.INFO)
        h = app.dateilog_einrichten(self.ordner, False)
        try:
            v, _ = MappingVerwaltung.oeffnen(self.ordner / "dozent.db")
            tv = TeamVerwaltung(v.db)
            tv.team_speichern(3, GEHEIMNAME, True, 12, None)
            tv.team_speichern(3, GEHEIMNAME, False, 12, None)
            profil = os.environ.get("USERPROFILE") or os.path.expanduser("~")
            logging.getLogger("dozent.ap52").error("Pfad %s und %s und %s", Path(profil) / "Dokumente" / "x.db",
                                                   str(Path(profil)).replace("\\", "/").upper() + "/y",
                                                   self.ordner / "z.db")
        finally:
            app.dateilog_entfernen(h)
        text = (self.ordner / app.LOGDATEI).read_text(encoding="utf-8")
        self.assertIn("Team 3: Konfiguration geändert (name, seed)", text)
        self.assertIn("Team 3: Konfiguration geändert (aktiv)", text)
        self.assertNotIn("Geheimteam", text)
        self.assertNotIn(profil.casefold(), text.casefold())
        self.assertNotIn(profil.replace("\\", "/").casefold(), text.casefold())
        self.assertIn("%USERPROFILE%", text)
        self.assertNotIn(str(self.ordner).casefold(), text.casefold())   # Temp-Pfad ebenfalls ersetzt

    def test_m5_simulatoren_nach_fensterende_beendet(self):
        aufrufe = []
        original = app.simulatoren_herunterfahren

        def herunterfahren(api):
            aufrufe.append(api._simulatoren is not None)
            return original(api)
        st = mock.Mock(side_effect=lambda **k: aufrufe.append("fenster"))
        with mock.patch.object(app, "simulatoren_herunterfahren", herunterfahren):
            code, _, _, _ = self.starten(["--db", str(self.ordner / "dozent.db")], start=st)
        self.assertEqual(code, 0)
        self.assertEqual(aufrufe, ["fenster", True])


# ------------------------------------------------------------------ Weboberfläche (statisch)

class TestWeboberflaecheSimulatoren(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        web = _pfad.SRC / "web"
        cls.js = (web / "simulatoren.js").read_text(encoding="utf-8")
        cls.html = (web / "index.html").read_text(encoding="utf-8")

    def test_eingebunden_ohne_inline_skript(self):
        self.assertIn('<script src="simulatoren.js" defer></script>', self.html)
        self.assertIn('id="bereich-simulatoren"', self.html)
        self.assertNotIn("<script>", self.html)

    def test_verbotene_muster(self):
        for muster in ("innerHTML", "outerHTML", "insertAdjacentHTML", "eval(", "new Function", "document.write",
                       "http://", "https://", "url(", "innerText =", ".src =", ".href =", "setAttribute(\"on",
                       "setInterval", "window.confirm", "alert(", "prompt(", "mqtt", "publish", "WebSocket", "fetch("):
            self.assertNotIn(muster, self.js, muster)
        self.assertIn("textContent", self.js)
        self.assertIn("replaceChildren", self.js)

    def test_api_namen_existieren_und_nur_simulatorbereich(self):
        import re
        namen = set(re.findall(r'"((?:simulator|simulatoren|broker|team)_[a-z_]+)"', self.js))
        self.assertEqual(namen, {"simulator_stammdaten", "simulator_einstellungen", "broker_speichern",
                                 "team_speichern", "simulatoren_status", "simulator_starten",
                                 "simulator_neu_starten", "simulator_stoppen", "simulatoren_alle_stoppen"})
        for n in namen:
            self.assertTrue(inspect.isfunction(getattr(DozentenApi, n, None)), n)

    def test_b2_broker_fehler_beim_formular(self):                 # Befund B2 der manuellen Abnahme
        fehler = self.html.index('id="sim-broker-fehler"')
        self.assertLess(self.html.index('id="sim-broker"'), fehler)
        self.assertLess(fehler, self.html.index('id="sim-broker-status"'))
        self.assertLess(fehler, self.html.index('id="sim-tabelle"'))
        self.assertIn('role="alert" hidden', self.html)
        funktion = self.js[self.js.index("async function brokerSpeichern"):self.js.index("async function einstellungenLaden")]
        self.assertIn("brokerFehlerAnzeigen(a);", funktion)
        self.assertIn("brokerFehlerAnzeigen(null);", funktion)
        self.assertNotIn("fehlerMelden(", funktion)
        self.assertNotIn("sim-broker-fehler", self.js[self.js.index("function tabelleAnzeigen"):])  # Abfrage überschreibt nicht

    def test_b1_aktionen_kompakt(self):                             # Befund B1 der manuellen Abnahme
        css = (_pfad.SRC / "web" / "style.css").read_text(encoding="utf-8")
        regel = css[css.index(".sim-aktionen {"):]
        regel = regel[:regel.index("}")]
        self.assertIn("display: grid", regel)
        self.assertIn("grid-template-columns: repeat(2, max-content)", regel)
        self.assertNotIn("nowrap", regel)
        self.assertIn(".sim-meldungstext { overflow-wrap: anywhere; max-width: 18rem; }", css)

    def test_abfrage_im_sekundentakt_ohne_ueberlappung(self):
        self.assertIn("const ABFRAGE_MS = 1000;", self.js)
        self.assertEqual(self.js.count("setTimeout("), 1)
        self.assertIn("if (sichtbar()) sim.timer = setTimeout(abfrageUndPlanen, ABFRAGE_MS);", self.js)


if __name__ == "__main__":
    unittest.main()

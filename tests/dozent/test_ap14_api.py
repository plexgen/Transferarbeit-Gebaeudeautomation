"""
AP14.4: Lese-API des Statusfensters (StatusApi) und Einstieg aus der Dozenten-Anwendung (statusfenster_oeffnen).

Offline: temporäre Datenbank, echter MqttMonitor mit FakeClient (publish verboten), nachgebildete Simulatorverwaltung.

P1  E11 und Aufbau der Antwort
P2  Teamauswahl O-1 mit Datenbank (aktiv / inaktiv mit und ohne Daten)
P3  Bridge-Werte mit Bezeichnungen aus dem Team-Mapping; Übersetzung; Mapping-Fehler (K-10)
P4  Mapping-Zwischenspeicher: Ablauf und Leeren nach einer Mapping-Änderung
P5  genau eine öffentliche Methode, alle Attribute privat, Freigaberegel von pywebview (K-14)
P6  nur lesend: nichts veröffentlicht, Datenbank unverändert, Prozesse nur abgefragt (K-13, K-17)
P7  Fehlerfälle: zu viele Argumente, kein Monitor, Datenbankfehler, unerwarteter Fehler
P8  DozentenApi.statusfenster_oeffnen (E11, nicht verfügbar, Fehlerarten)
"""

import hashlib
import inspect
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _pfad  # noqa: F401 (macht src/ importierbar)
from test_ap5_3_monitor import FakeClient, Uhr

from common.datenbank import DatenbankFehler
from dozent import monitor as mm
from dozent import statusanzeige as sa
from dozent.api import DozentenApi
from dozent.mappings import MappingVerwaltung
from dozent.teams import TeamVerwaltung

BASIS = "Kurs-AP14"
KONFIG = {"host": "broker.test", "port": 1883, "basis": BASIS}


def zo(bezeichnung, topic, ga, richtung="knx_zu_mqtt", dpt="1.001", aktiv=True, uebersetzung=None):
    return {"bezeichnung": bezeichnung, "topic": topic, "gruppenadresse": ga, "dpt": dpt, "richtung": richtung,
            "uebersetzung": uebersetzung, "aktiv": aktiv}


MAPPING = {"name": "Licht EG", "zuordnungen": [
    zo("Büro Status", "Licht/Buero", "1/1/1"),
    zo("Storen", "Storen/Buero", "2/1/1", dpt="5.001", richtung="bidirektional"),
    zo("Lamellen", "Storen/Lamellen", "2/1/2", dpt="5.003"),
    zo("Szene", "Szene/Wahl", "3/1/1", uebersetzung={"Morgen": "ON", "Abend": "OFF"}),
    zo("Keller schalten", "Licht/Keller", "1/1/3", richtung="mqtt_zu_knx"),
]}


class Simulatoren:
    """Nachbildung der SimulatorVerwaltung: nur status() wird erwartet."""

    def __init__(self):
        self.aufrufe = []

    def status(self):
        self.aufrufe.append("status")
        return {"ok": True, "daten": [{"team": t, "zustand": "laeuft" if t == 1 else "gestoppt"} for t in range(1, 11)]}

    def __getattr__(self, name):                                               # jede andere Methode wäre ein Fehler
        raise AssertionError(f"StatusApi darf {name} nicht verwenden")


class Basis(unittest.TestCase):
    def setUp(self):
        FakeClient.instanzen = []
        self._tmp = tempfile.TemporaryDirectory(prefix="ap14_")
        self.ordner = Path(self._tmp.name)
        self.v, _ = MappingVerwaltung.oeffnen(self.ordner / "dozent.db")
        self.monitor = mm.MqttMonitor(client_klasse=FakeClient, uhr=Uhr())
        self.sim = Simulatoren()
        self.uhr = [100.0]
        self.status = sa.StatusApi(self.v, self.monitor, self.sim, uhr=lambda: self.uhr[0])
        self.api = DozentenApi(self.v, teams=TeamVerwaltung(self.v.db), monitor=self.monitor)

    def tearDown(self):
        self.monitor.stoppen(2)
        self._tmp.cleanup()

    def verbunden(self):
        self.monitor.konfigurieren(KONFIG)
        c = FakeClient.instanzen[-1]
        c.verbinde()
        c.abo_bestaetigt()
        return c

    def e11(self, antwort, ok=True):
        self.assertEqual(set(antwort), {"ok", "daten", "fehler"})
        self.assertIs(antwort["ok"], ok, antwort)
        json.dumps(antwort)
        return antwort["daten"]

    def abruf(self):
        return self.e11(self.status.statusanzeige_abrufen())

    def team(self, daten, nummer):
        return next(t for t in daten["teams"] if t["nummer"] == nummer)

    def inaktiv(self, *nummern):
        for n in nummern:
            self.v.db.team_speichern(n, f"Team {n}", False, None, None)


class TestP1Aufbau(Basis):
    def test_p1_e11_und_aufbau(self):
        c = self.verbunden()
        c.sende(f"{BASIS}/team1/hallenbad/schwimmhalle/co2", b"1180")
        d = self.abruf()
        self.assertEqual(set(d), {"monitor", "jetzt_ms", "veraltet_s", "teams"})
        self.assertEqual(d["monitor"], {"zustand": "verbunden", "basis": BASIS, "abonniert": True, "verbunden": True})
        t = self.team(d, 1)
        self.assertEqual(set(t), {"nummer", "name", "aktiv", "daten_empfangen", "hinweis", "prozess", "simulator",
                                  "bridge"})
        self.assertEqual((t["prozess"], t["daten_empfangen"]), ("laeuft", True))
        co2 = t["simulator"]["messwerte"]["schwimmhalle/co2"]
        self.assertEqual((co2["roh"], co2["einheit"], co2["datenstand"], co2["marke"]), ("1180", "ppm", "aktuell", 1000))
        self.assertEqual(t["simulator"]["alarm"]["abgeleitet"][0]["art"], "co2")

    def test_p1_ohne_verbindung(self):
        d = self.abruf()
        self.assertFalse(d["monitor"]["verbunden"])
        self.assertEqual(len(d["teams"]), 10)                                   # alle aktiv (Standard der Datenbank)
        self.assertTrue(all(t["simulator"]["datenstand"] == "keine_verbindung" for t in d["teams"]))


class TestP2Teamauswahl(Basis):
    def test_p2_o1(self):
        self.inaktiv(3, 4, 5, 6, 7, 8, 9, 10)
        c = self.verbunden()
        c.sende(f"{BASIS}/team4/bridge/status", b"online", qos=1, retain=True)
        c.sende(f"{BASIS}/team9/hallenbad/wasser/ph", b"7.2")
        d = self.abruf()
        self.assertEqual([t["nummer"] for t in d["teams"]], [1, 2, 4, 9])
        self.assertEqual([t["hinweis"] for t in d["teams"]],
                         [None, None, sa.HINWEIS_NICHT_KONFIGURIERT, sa.HINWEIS_NICHT_KONFIGURIERT])
        self.assertEqual(self.team(d, 2)["simulator"]["datenstand"], "keine_daten")    # sichtbar, gekennzeichnet


class TestP3Bridge(Basis):
    def test_p3_bezeichnungen_und_darstellung(self):
        self.e11(self.api.team_mapping_speichern(1, MAPPING, 0))
        c = self.verbunden()
        c.sende(f"{BASIS}/team1/bridge/status", b"online", qos=1, retain=False)
        for topic, wert, retain in (("Licht/Buero", b"ON", False), ("Storen/Buero", b"45", True),
                                    ("Storen/Lamellen", b"90", False), ("Szene/Wahl", b"Morgen", False),
                                    ("Unbekannt/Topic", b"1", False)):
            c.sende(f"{BASIS}/team1/{topic}/status", wert, qos=1, retain=retain)
        b = self.team(self.abruf(), 1)["bridge"]
        self.assertEqual((b["status"], b["mapping"]), ("online", {"name": "Licht EG", "version": 1}))
        werte = {w["bezeichnung"]: w for w in b["werte"]}
        self.assertEqual(list(werte), ["Büro Status", "Storen", "Lamellen", "Szene"])   # nur meldende Richtungen
        self.assertEqual((werte["Büro Status"]["darstellung"], werte["Büro Status"]["led"],
                          werte["Büro Status"]["veraltet"]), ("led", "ein", None))
        self.assertEqual((werte["Storen"]["darstellung"], werte["Storen"]["einheit"], werte["Storen"]["quelle"],
                          werte["Storen"]["veraltet"]), ("balken", "%", "gespeichert", "nicht_bestaetigt"))
        self.assertEqual((werte["Lamellen"]["einheit"], werte["Lamellen"]["beschriftung"]), (None, "Winkel"))
        self.assertEqual((werte["Szene"]["darstellung"], werte["Szene"]["uebersetzung"]), ("text", True))
        self.assertEqual([a["topic"] for a in b["ausserhalb_mapping"]], ["Unbekannt/Topic"])
        self.assertNotIn("knx", json.dumps(b["status"]).lower())

    def test_p3_bridge_offline_und_unbekannt(self):
        self.e11(self.api.team_mapping_speichern(1, MAPPING, 0))
        c = self.verbunden()
        c.sende(f"{BASIS}/team1/Licht/Buero/status", b"OFF", qos=1)
        d = self.abruf()
        self.assertEqual(self.team(d, 1)["bridge"]["status"], "unbekannt")
        self.assertEqual(self.team(d, 1)["bridge"]["werte"][0]["veraltet"], "bridge_offline")
        c.sende(f"{BASIS}/team1/bridge/status", b"offline", qos=1, retain=True)
        self.assertEqual(self.team(self.abruf(), 1)["bridge"]["status"], "offline")

    def test_p3_mapping_fehler(self):
        with mock.patch.object(self.v, "_team_mapping_oder_none", side_effect=sqlite3.OperationalError("x")):
            d = self.abruf()
        self.assertTrue(all(t["bridge"]["mapping_fehler"] == sa.MAPPING_FEHLER_TEXT for t in d["teams"]))


class TestP4Zwischenspeicher(Basis):
    def test_p4_ablauf_und_leeren(self):
        aufrufe = []
        original = self.v._team_mapping_oder_none
        with mock.patch.object(self.v, "_team_mapping_oder_none",
                               side_effect=lambda t: aufrufe.append(t) or original(t)):
            self.abruf()
            self.assertEqual(len(aufrufe), 10)
            self.abruf()
            self.assertEqual(len(aufrufe), 10)                                   # aus dem Zwischenspeicher
            self.uhr[0] += sa.MAPPING_CACHE_S + 0.1
            self.abruf()
            self.assertEqual(len(aufrufe), 20)                                   # abgelaufen
            self.status._mapping_cache_leeren()
            self.abruf()
            self.assertEqual(len(aufrufe), 30)

    def test_p4_mapping_aenderung_leert_ueber_die_dozenten_api(self):
        self.api._statusanzeige_setzen(mock.Mock(), self.status)
        self.abruf()
        self.assertIsNone(self.team(self.abruf(), 1)["bridge"]["mapping"])
        self.e11(self.api.team_mapping_speichern(1, MAPPING, 0))                # _mit_abgleich → Speicher leer
        self.assertEqual(self.team(self.abruf(), 1)["bridge"]["mapping"], {"name": "Licht EG", "version": 1})


class TestP5Sichtbarkeit(Basis):
    def test_p5_genau_eine_methode_alle_attribute_privat(self):
        oeffentlich = {n for n in dir(self.status) if not n.startswith("_")}
        self.assertEqual(oeffentlich, {"statusanzeige_abrufen"})
        self.assertTrue(all(n.startswith("_") for n in vars(self.status)), vars(self.status))

    def test_p5_pywebview_freigaberegel(self):
        # Nachbildung von webview.util.get_functions (6.2.1): rekursiv über dir(), «_» übersprungen
        gesehen, funktionen = set(), set()

        def durchlaufen(obj, basis=""):
            if id(obj) in gesehen:
                return
            gesehen.add(id(obj))
            for name in dir(obj):
                if name.startswith("_"):
                    continue
                attr = getattr(obj, name)
                voll = f"{basis}.{name}" if basis else name
                if inspect.ismethod(attr) or inspect.isfunction(attr):
                    funktionen.add(voll)
                elif hasattr(attr, "__module__") and not isinstance(attr, (str, int, float, bool, type(None))):
                    durchlaufen(attr, voll)

        durchlaufen(self.status)
        self.assertEqual(funktionen, {"statusanzeige_abrufen"})


class TestP6NurLesend(Basis):
    def test_p6_nichts_veroeffentlicht_datenbank_unveraendert(self):
        self.e11(self.api.team_mapping_speichern(1, MAPPING, 0))
        c = self.verbunden()
        c.sende(f"{BASIS}/team1/hallenbad/alarm", b"OK")
        pfad = self.ordner / "dozent.db"
        vorher = hashlib.sha256(pfad.read_bytes()).hexdigest()
        for _ in range(5):
            self.abruf()
        self.assertEqual(hashlib.sha256(pfad.read_bytes()).hexdigest(), vorher)
        self.assertFalse(any(k.hat("publish") or k.hat("will_set") for k in FakeClient.instanzen))
        self.assertEqual(set(self.sim.aufrufe), {"status"})
        quelltext = inspect.getsource(sa)
        for verboten in ("publish", ".publizieren", "status_melden", "_speichern(", "starten(", "stoppen("):
            self.assertNotIn(verboten, quelltext, verboten)


class TestP7Fehler(Basis):
    def test_p7_fehlerfaelle(self):
        self.assertEqual(self.e11(self.status.statusanzeige_abrufen(1), ok=False)["art"], "eingabe")
        ohne = sa.StatusApi(self.v, None)
        self.assertEqual(self.e11(ohne.statusanzeige_abrufen(), ok=False)["art"], "nicht_verfuegbar")
        with mock.patch.object(self.v.db, "teams_liste", side_effect=DatenbankFehler("kaputt")):
            a = self.status.statusanzeige_abrufen()
        self.assertEqual((self.e11(a, ok=False)["art"], a["fehler"]), ("datenbank", sa.TEAMS_FEHLER_TEXT))
        with mock.patch.object(self.monitor, "statusanzeige_momentaufnahme", side_effect=RuntimeError("GEHEIM-4711")):
            with self.assertLogs("dozent.statusanzeige", "ERROR"):
                a = self.status.statusanzeige_abrufen()
        self.assertEqual(self.e11(a, ok=False)["art"], "unerwartet")
        self.assertNotIn("GEHEIM-4711", json.dumps(a))

    def test_p7_simulatoren_fehlen_oder_fehlerhaft(self):
        ohne = sa.StatusApi(self.v, self.monitor, None)
        self.assertTrue(all(t["prozess"] is None for t in self.e11(ohne.statusanzeige_abrufen())["teams"]))
        kaputt = mock.Mock()
        kaputt.status.side_effect = RuntimeError("x")
        mit = sa.StatusApi(self.v, self.monitor, kaputt)
        with self.assertLogs("dozent.statusanzeige", "ERROR"):
            self.assertTrue(all(t["prozess"] is None for t in self.e11(mit.statusanzeige_abrufen())["teams"]))


class TestP8Oeffnen(Basis):
    def test_p8_nicht_verfuegbar(self):
        a = self.api.statusfenster_oeffnen()
        self.assertEqual((self.e11(a, ok=False)["art"], a["fehler"]), ("nicht_verfuegbar",
                                                                       "Die Statusanzeige ist nicht verfügbar."))
        self.assertEqual(self.e11(self.api.statusfenster_oeffnen(1), ok=False)["art"], "eingabe")

    def test_p8_weiterleitung_und_fehlerarten(self):
        fenster = mock.Mock()
        fenster.oeffnen.return_value = {"zustand": "neu"}
        self.api._statusanzeige_setzen(fenster, self.status)
        self.assertEqual(self.e11(self.api.statusfenster_oeffnen()), {"zustand": "neu"})
        fenster.oeffnen.side_effect = sa.StatusfensterFehler("beendet", "Die Dozenten-Anwendung wird beendet.")
        self.assertEqual(self.e11(self.api.statusfenster_oeffnen(), ok=False)["art"], "beendet")


if __name__ == "__main__":
    unittest.main()

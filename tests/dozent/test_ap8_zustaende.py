"""
AP8, Etappe 8.1: Zustandsablage im MQTT-Monitor (Konzept docs/arbeitspakete/AP8_konzept_aktorzustaende.md).

Offline: Paho wird durch den FakeClient aus test_ap5_3_monitor.py ersetzt (gleiche Rückruf-Signaturen, echte
MQTTMessage und ReasonCode). Jede Nachricht trägt ein ausdrückliches Retain-Kennzeichen.

Z1   Zustandsablage                      Z5b  leere Nutzlast (P2)
Z2   nur Bridge-Status, Ringpuffer       Z8   Grenze 500 und geschützte Plätze (P3)
Z3   retained / live (P1)                Z8a  Abgleich bekannter Topics im Monitor (P3)
Z4   Bridge online/offline               Z9   Sitzungen
Z5   Bestätigungsregeln (P1)             Z10  Teamtrennung
Z5a  Wiederverbindung (P1)               Z11  Nebenläufigkeit
                                         Z11a Übersicht aller Teams (P4)
Etappe 8.2 (API): Z6 unbekannte Topics, Z7 Zuordnungen und abweichendes Mapping, Z8b Mapping-Abgleich,
Z12 API (E11, Fehlerfälle), Z13 nur lesend.
Etappe 8.3 (Oberfläche, statisch): Z13 zustaende.js ruft nur zustaende_abrufen auf, Z14 Reiter, Bereich,
Skript, verbotene Muster. Die Fälle GZ1–GZ6 stehen im GUI-Selbsttest (gui_selbsttest.py).
"""

import inspect
import json
import re
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import _pfad  # (macht src/ importierbar)
from test_ap5_3_monitor import FakeClient, Uhr

from common.datenbank import DatenbankFehler
from dozent import api as api_modul
from dozent import app
from dozent import monitor as mm
from dozent.api import DozentenApi
from dozent.mappings import MappingVerwaltung
from dozent.teams import TeamVerwaltung

BASIS = "Kurs-AP8"
KONFIG = {"host": "broker.test", "port": 1883, "basis": BASIS}
GEHEIM = "GEHEIMER-INTERNER-TEXT-4711"


def st(team, rel):
    return f"{BASIS}/team{team}/{rel}/status"


def br(team):
    return f"{BASIS}/team{team}/bridge/status"


class FesteUhr:
    """Liefert immer dieselbe Zeit (gleiche Millisekunde für alle Meldungen)."""

    def __call__(self):
        return 1_765_000_000.0


class Basis(unittest.TestCase):
    uhr_klasse = Uhr

    def setUp(self):
        FakeClient.instanzen = []
        self.m = mm.MqttMonitor(client_klasse=FakeClient, uhr=self.uhr_klasse())

    def tearDown(self):
        self.m.stoppen(2)

    def verbunden(self, konfig=KONFIG):
        self.m.konfigurieren(konfig)
        c = FakeClient.instanzen[-1]
        c.verbinde()
        c.abo_bestaetigt()
        return c

    def z(self, team=1):
        return self.m.zustaende(team)

    def eintrag(self, team, rel):
        treffer = [e for e in self.z(team)["zustaende"] if e["topic"] == rel]
        return treffer[0] if treffer else None


# ------------------------------------------------------------------ Z1–Z4

class TestAblage(Basis):
    def test_z1_zustandsablage(self):
        c = self.verbunden()
        c.sende(st(1, "Licht/Buero"), b"ON", qos=1, retain=False)
        e = self.eintrag(1, "Licht/Buero")
        self.assertEqual((e["wert"], e["payload_art"], e["qos"], e["quelle"], e["anzahl"]), ("ON", "text", 1, "live", 1))
        self.assertTrue(e["zeit"] and e["zeit_ms"] > 0)
        erste_folge = e["folge"]
        c.sende(st(1, "Licht/Buero"), b"OFF", qos=1, retain=False)
        e = self.eintrag(1, "Licht/Buero")
        self.assertEqual((e["wert"], e["anzahl"]), ("OFF", 2))
        self.assertGreater(e["folge"], erste_folge)
        self.assertEqual(e["aufnahme"], erste_folge)                       # Aufnahmenummer bleibt
        self.assertEqual(len(self.z(1)["zustaende"]), 1)

    def test_z2_nur_bridge_status_und_ringpuffer_unveraendert(self):
        folge = [(f"{BASIS}/team1/hallenbad/steuerung/pumpe", b"1", 1, False),
                 (f"{BASIS}/team1/Licht/Buero/set", b"ON", 1, False),
                 (f"{BASIS}/team1/irgendwas", b"x", 0, False),
                 (f"{BASIS}/team1/simulator/status", b"online", 1, True),
                 ("fremd/team1/Licht/status", b"ON", 1, False),
                 (f"{BASIS}/team11/Licht/status", b"ON", 1, False),
                 (st(1, "Licht/Buero"), b"ON", 1, False),
                 (br(1), b"online", 1, True)]

        def lauf(stoeren):
            FakeClient.instanzen = []
            m = mm.MqttMonitor(client_klasse=FakeClient, uhr=Uhr())
            try:
                m.konfigurieren(KONFIG)
                c = FakeClient.instanzen[-1]
                c.verbinde()
                c.abo_bestaetigt()
                with mock.patch.object(mm.MqttMonitor, "_zustand_uebernehmen",
                                       side_effect=RuntimeError("Test")) if stoeren else _nichts():
                    for topic, payload, qos, retain in folge:
                        c.sende(topic, payload, qos=qos, retain=retain)
                a = m.abrufen(0, 500)
                return a["nachrichten"], {k: a["monitor"][k] for k in ("empfangen", "verworfen")}, m.zustaende(1)
            finally:
                m.stoppen(2)

        normal, zaehler_normal, z = lauf(False)
        gestoert, zaehler_gestoert, z_gestoert = lauf(True)
        self.assertEqual(normal, gestoert)                                  # Ringpuffer identisch (R-5)
        self.assertEqual(zaehler_normal, zaehler_gestoert)
        self.assertEqual(len(normal), len(folge))
        self.assertEqual([e["topic"] for e in z["zustaende"]], ["Licht/Buero"])
        self.assertEqual(z["bridge"]["status"], "online")
        self.assertEqual(z_gestoert["zustaende"], [])
        for t in mm.TEAMS:
            if t != 1:
                self.assertEqual(self.m.zustaende(t)["zustaende"], [])

    def test_z3_retained_und_live(self):
        c = self.verbunden()
        c.sende(br(1), b"online", qos=1, retain=True)
        c.sende(st(1, "A"), b"ON", qos=1, retain=True)
        c.sende(st(1, "B"), b"ON", qos=1, retain=False)
        self.assertEqual(self.eintrag(1, "A")["quelle"], "gespeichert")
        self.assertEqual(self.eintrag(1, "B")["quelle"], "live")
        self.assertIsNone(self.eintrag(1, "B")["veraltet"])                # live nach «online»: bestätigt
        # gleicher Wert erneut als gespeicherte Meldung → ersetzt, nicht mehr bestätigt (T-2)
        c.sende(st(1, "B"), b"ON", qos=1, retain=True)
        e = self.eintrag(1, "B")
        self.assertEqual((e["quelle"], e["veraltet"], e["anzahl"]), ("gespeichert", "nicht_bestaetigt", 2))

    def test_z4_bridge_online_offline(self):
        c = self.verbunden()
        self.assertIsNone(self.z(1)["bridge"])
        c.sende(br(1), b"online", qos=1, retain=True)
        b = self.z(1)["bridge"]
        self.assertEqual((b["status"], b["quelle"]), ("online", "gespeichert"))
        self.assertEqual(b["online_folge"], b["folge"])
        c.sende(br(1), b"offline", qos=1, retain=False)
        b2 = self.z(1)["bridge"]
        self.assertEqual((b2["status"], b2["quelle"]), ("offline", "live"))
        c.sende(br(1), b"online", qos=1, retain=False)
        b3 = self.z(1)["bridge"]
        self.assertEqual((b3["status"], b3["quelle"]), ("online", "live"))
        self.assertGreater(b3["online_folge"], b["online_folge"])
        # Online-Status des Simulators wird ignoriert
        c.sende(f"{BASIS}/team2/simulator/status", b"online", qos=1, retain=True)
        self.assertIsNone(self.z(2)["bridge"])
        self.assertEqual(self.z(2)["teams"][1]["bridge"], "unbekannt")


# ------------------------------------------------------------------ Z5, Z5a, Z5b

class TestBestaetigung(Basis):
    def test_z5_regeltabelle(self):
        c = self.verbunden()
        c.sende(st(1, "A"), b"1", qos=1, retain=False)
        self.assertEqual(self.eintrag(1, "A")["veraltet"], "bridge_offline")      # Bridge unbekannt
        c.sende(br(1), b"offline", qos=1, retain=True)
        self.assertEqual(self.eintrag(1, "A")["veraltet"], "bridge_offline")
        c.sende(br(1), b"online", qos=1, retain=False)
        self.assertEqual(self.eintrag(1, "A")["veraltet"], "nicht_bestaetigt")    # live vor «online»
        c.sende(st(1, "A"), b"0", qos=1, retain=False)
        self.assertIsNone(self.eintrag(1, "A")["veraltet"])                       # live nach «online»
        c.sende(st(1, "G"), b"1", qos=1, retain=True)
        self.assertEqual(self.eintrag(1, "G")["veraltet"], "nicht_bestaetigt")    # gespeichert
        c.sende(br(1), b"irgendwas", qos=1, retain=False)
        self.assertEqual(self.eintrag(1, "A")["veraltet"], "bridge_offline")      # anderer Text
        # Bridge-Neustart bei verbundenem Monitor
        c.sende(br(1), b"offline", qos=1, retain=False)
        c.sende(br(1), b"online", qos=1, retain=False)
        self.assertEqual(self.eintrag(1, "A")["veraltet"], "nicht_bestaetigt")
        c.sende(st(1, "A"), b"1", qos=1, retain=False)
        self.assertIsNone(self.eintrag(1, "A")["veraltet"])
        c.trenne()                                                                # Monitor getrennt
        self.assertEqual(self.eintrag(1, "A")["veraltet"], "keine_verbindung")
        self.assertEqual(self.eintrag(1, "A")["wert"], "1")                       # Wert bleibt sichtbar

    def test_z5_live_nach_gespeichertem_online_bestaetigt(self):
        c = self.verbunden()
        c.sende(br(1), b"online", qos=1, retain=True)
        c.sende(st(1, "A"), b"ON", qos=1, retain=False)
        self.assertIsNone(self.eintrag(1, "A")["veraltet"])

    def test_z5_veraltet_funktion_direkt(self):
        online = {"status": "online", "online_folge": 10}
        live = {"quelle": "live", "folge": 11}
        self.assertEqual(mm.veraltet_bestimmen(live, online, False), "keine_verbindung")
        self.assertEqual(mm.veraltet_bestimmen(live, None, True), "bridge_offline")
        self.assertEqual(mm.veraltet_bestimmen(live, {"status": "offline", "online_folge": 10}, True), "bridge_offline")
        self.assertEqual(mm.veraltet_bestimmen({"quelle": "gespeichert", "folge": 11}, online, True), "nicht_bestaetigt")
        self.assertEqual(mm.veraltet_bestimmen({"quelle": "live", "folge": 9}, online, True), "nicht_bestaetigt")
        self.assertEqual(mm.veraltet_bestimmen(live, {"status": "online", "online_folge": None}, True), "nicht_bestaetigt")
        self.assertIsNone(mm.veraltet_bestimmen(live, online, True))


class TestGleicheMillisekunde(Basis):
    uhr_klasse = FesteUhr

    def test_z5_reihenfolge_ueber_folge_nicht_uhrzeit(self):
        c = self.verbunden()
        c.sende(st(1, "A"), b"1", qos=1, retain=False)                   # vor «online», gleiche Zeit
        c.sende(br(1), b"online", qos=1, retain=False)
        c.sende(st(1, "B"), b"1", qos=1, retain=False)                   # nach «online», gleiche Zeit
        self.assertEqual(self.eintrag(1, "A")["zeit_ms"], self.eintrag(1, "B")["zeit_ms"])
        self.assertEqual(self.eintrag(1, "A")["veraltet"], "nicht_bestaetigt")
        self.assertIsNone(self.eintrag(1, "B")["veraltet"])


class TestWiederverbindung(Basis):
    def test_z5a_wiederverbindung(self):
        self.m.bekannte_topics_setzen({1: {"A"}})
        c = self.verbunden()
        c.sende(br(1), b"online", qos=1, retain=True)
        c.sende(st(1, "A"), b"ON", qos=1, retain=False)
        c.sende(st(1, "X"), b"1", qos=1, retain=False)                   # später auf dem Broker gelöscht
        c.sende(st(1, "X"), b"", qos=1, retain=False)                    # Zähler «leer» vor der Trennung
        c.sende(st(1, "X"), b"1", qos=1, retain=False)
        c.sende(st(2, "B"), b"5", qos=1, retain=False)
        self.assertIsNone(self.eintrag(1, "A")["veraltet"])
        c.trenne()
        self.assertEqual(self.eintrag(1, "A")["veraltet"], "keine_verbindung")
        self.assertEqual(self.eintrag(1, "A")["wert"], "ON")
        c.verbinde()                                                     # neue Verbindung: Ablage leer
        z = self.z(1)
        self.assertEqual((z["zustaende"], z["bridge"]), ([], None))
        self.assertEqual(self.z(2)["zustaende"], [])
        self.assertEqual(z["zaehler"]["leer"], 1)                        # Zähler erhalten
        self.assertEqual(self.m.bekannte_topics()[1], frozenset({"A"}))  # bekannte Topics erhalten
        self.assertEqual(c.abos[-1], (f"{BASIS}/+/#", 2))                # erneut abonniert
        # erneute Zustellung der gespeicherten Meldungen (X wurde während der Trennung gelöscht)
        c.sende(br(1), b"online", qos=1, retain=True)
        c.sende(st(1, "A"), b"ON", qos=1, retain=True)
        self.assertEqual(self.eintrag(1, "A")["veraltet"], "nicht_bestaetigt")
        self.assertIsNone(self.eintrag(1, "X"))
        c.sende(st(1, "A"), b"OFF", qos=1, retain=False)
        self.assertIsNone(self.eintrag(1, "A")["veraltet"])

    def test_z5a_erneute_zustellung_in_derselben_verbindung(self):
        c = self.verbunden()
        c.sende(br(1), b"online", qos=1, retain=False)
        c.sende(st(1, "A"), b"ON", qos=1, retain=False)
        self.assertIsNone(self.eintrag(1, "A")["veraltet"])
        c.sende(br(1), b"online", qos=1, retain=True)
        c.sende(st(1, "A"), b"ON", qos=1, retain=True)
        self.assertEqual(self.eintrag(1, "A")["veraltet"], "nicht_bestaetigt")

    def test_z5a_abgelehnte_verbindung_leert_nicht(self):
        c = self.verbunden()
        c.sende(st(1, "A"), b"ON", qos=1, retain=False)
        c.trenne()
        c.verbinde("Not authorized")
        self.assertEqual(self.eintrag(1, "A")["wert"], "ON")


class TestLeereNutzlast(Basis):
    def test_z5b_leere_nutzlast(self):
        self.m.bekannte_topics_setzen({1: {"A"}})
        c = self.verbunden()
        c.sende(br(1), b"online", qos=1, retain=True)
        c.sende(st(1, "A"), b"ON", qos=1, retain=True)
        c.sende(st(1, "U"), b"1", qos=1, retain=True)
        c.sende(st(1, "A"), b"", qos=1, retain=False)                    # Löschmeldung bei bestehendem Abo
        self.assertIsNone(self.eintrag(1, "A"))
        self.assertEqual(self.z(1)["zaehler"]["leer"], 1)
        c.sende(st(1, "U"), b"", qos=1, retain=True)                     # nicht regelkonform, gleich behandelt
        self.assertIsNone(self.eintrag(1, "U"))
        z = self.z(1)
        self.assertEqual((z["zaehler"]["leer"], z["teams"][0]["unbekannt"], z["teams"][0]["bekannt"]), (2, 0, 0))
        c.sende(st(1, "N"), b"", qos=1, retain=False)                    # ohne Eintrag: kein Eintrag
        self.assertIsNone(self.eintrag(1, "N"))
        self.assertEqual(self.z(1)["zaehler"]["leer"], 3)
        self.assertEqual(self.z(1)["teams"][0]["unbekannt"], 0)          # kein Platz belegt
        c.sende(br(1), b"", qos=1, retain=False)                         # Bridge-Status unbekannt
        self.assertIsNone(self.z(1)["bridge"])
        self.assertEqual(self.z(1)["teams"][0]["bridge"], "unbekannt")
        self.assertEqual(self.z(1)["zaehler"]["leer"], 4)
        c.sende(st(1, "A"), b"OFF", qos=1, retain=False)                 # danach wieder ein Wert
        self.assertEqual(self.eintrag(1, "A")["wert"], "OFF")
        self.assertEqual(self.eintrag(1, "A")["anzahl"], 1)
        # Ringpuffer zeigt die leeren Meldungen unverändert
        leere = [n for n in self.m.abrufen(0, 500)["nachrichten"] if n["payload_art"] == "leer"]
        self.assertEqual([(n["topic"], n["retained"]) for n in leere],
                         [(st(1, "A"), False), (st(1, "U"), True), (st(1, "N"), False), (br(1), False)])


# ------------------------------------------------------------------ Z8, Z8a

class TestGrenze(Basis):
    def test_z8_grenze_und_geschuetzte_plaetze(self):
        bekannte = {f"K/{i}" for i in range(10)}
        self.m.bekannte_topics_setzen({1: bekannte})
        c = self.verbunden()
        for i in range(490):
            c.sende(st(1, f"U/{i}"), b"1", qos=0, retain=True)
        self.assertEqual(self.z(1)["teams"][0]["unbekannt"], 490)
        c.sende(st(1, "U/490"), b"1", qos=0, retain=True)                # 491. unbekanntes Topic
        c.sende(st(1, "U/490"), b"2", qos=0, retain=False)               # jede weitere Meldung zählt
        z = self.z(1)
        self.assertEqual(z["zaehler"]["verworfen"], 2)
        self.assertEqual(z["zaehler"]["plaetze_unbekannt"], 490)
        for k in sorted(bekannte):                                       # bekannte finden immer Platz
            c.sende(st(1, k), b"ON", qos=1, retain=False)
        z = self.z(1)
        self.assertEqual(len(z["zustaende"]), 500)
        self.assertEqual((z["teams"][0]["bekannt"], z["teams"][0]["unbekannt"]), (10, 490))
        self.assertEqual(z["zaehler"]["verworfen"], 2)
        c.sende(st(1, "U/0"), b"neu", qos=0, retain=False)               # vorhandene weiter aktualisiert
        self.assertEqual(self.eintrag(1, "U/0")["wert"], "neu")
        # andere Teams unbeeinflusst
        c.sende(st(2, "U/0"), b"1", qos=0, retain=False)
        self.assertEqual(len(self.z(2)["zustaende"]), 1)
        self.assertEqual(self.z(2)["zaehler"]["verworfen"], 0)

    def test_z8_bekannte_vor_unbekannten_belegt(self):
        self.m.bekannte_topics_setzen({1: {"K"}})
        c = self.verbunden()
        for i in range(600):                                             # Flut unbekannter Topics zuerst
            c.sende(st(1, f"U/{i}"), b"1", qos=0, retain=True)
        c.sende(st(1, "K"), b"ON", qos=1, retain=False)
        z = self.z(1)
        self.assertIsNotNone(self.eintrag(1, "K"))
        self.assertEqual(len(z["zustaende"]), 500)
        self.assertEqual(z["zaehler"]["verworfen"], 101)

    def test_z8_volles_mapping_keine_unbekannten(self):
        self.m.bekannte_topics_setzen({3: {f"K/{i}" for i in range(500)}})
        c = self.verbunden()
        c.sende(st(3, "U"), b"1", qos=0, retain=False)
        z = self.z(3)
        self.assertEqual((z["zustaende"], z["zaehler"]["plaetze_unbekannt"], z["zaehler"]["verworfen"]), ([], 0, 1))
        for i in range(500):
            c.sende(st(3, f"K/{i}"), b"1", qos=0, retain=False)
        self.assertEqual(len(self.z(3)["zustaende"]), 500)

    def test_z8_ueberlanges_unbekanntes_topic_verworfen(self):
        c = self.verbunden()
        c.sende(st(1, "x" * (mm.MAX_TOPIC_ZEICHEN + 1)), b"1", qos=0, retain=False)
        self.assertEqual(self.z(1)["zustaende"], [])
        self.assertEqual(self.z(1)["zaehler"]["verworfen"], 1)


class TestAbgleich(Basis):
    def test_z8a_neueinteilung_und_verdraengung(self):
        c = self.verbunden()
        for i in range(495):
            c.sende(st(1, f"U/{i:03d}"), b"1", qos=0, retain=True)
        self.assertEqual(self.z(1)["teams"][0]["unbekannt"], 495)
        # U/000 wird bekannt, 10 neue bekannte Topics → Plätze für unbekannte: 500 − 11 = 489
        self.m.bekannte_topics_setzen({1: {"U/000"} | {f"K/{i}" for i in range(10)}})
        z = self.z(1)
        self.assertEqual((z["teams"][0]["bekannt"], z["teams"][0]["unbekannt"]), (1, 489))
        self.assertEqual(z["zaehler"]["verdraengt"], 5)
        verbleibend = {e["topic"] for e in z["zustaende"]}
        for i in range(490, 495):                                        # zuletzt aufgenommene verdrängt
            self.assertNotIn(f"U/{i:03d}", verbleibend)
        self.assertIn("U/489", verbleibend)
        self.assertTrue(self.eintrag(1, "U/000")["bekannt"])
        for i in range(10):
            c.sende(st(1, f"K/{i}"), b"1", qos=0, retain=False)
        self.assertEqual(len(self.z(1)["zustaende"]), 500)
        # Topic wird wieder unbekannt (Mapping geändert)
        self.m.bekannte_topics_setzen({1: {f"K/{i}" for i in range(10)}})
        z = self.z(1)
        self.assertFalse(self.eintrag(1, "U/000")["bekannt"])
        self.assertLessEqual(len(z["zustaende"]), 500)
        self.assertEqual((z["teams"][0]["bekannt"], z["teams"][0]["unbekannt"]), (10, 490))

    def test_z8a_ungueltige_eingaben_aendern_nichts(self):
        self.m.bekannte_topics_setzen({1: {"A"}})
        for falsch in (None, [], {11: {"A"}}, {0: {"A"}}, {True: {"A"}}, {"1": {"A"}}, {1: "A"}, {1: {""}},
                       {1: {1}}, {1: {f"K/{i}" for i in range(501)}}, {1: {"A"}, 2: None}):
            with self.subTest(falsch=falsch):
                with self.assertRaises(mm.ZustandsFehler):
                    self.m.bekannte_topics_setzen(falsch)
                self.assertEqual(self.m.bekannte_topics()[1], frozenset({"A"}))

    def test_z8a_fehlende_teams_leer_und_sitzungswechsel(self):
        self.m.bekannte_topics_setzen({1: {"A"}, 2: ["B", "B"]})
        self.assertEqual(self.m.bekannte_topics()[2], frozenset({"B"}))
        self.m.bekannte_topics_setzen({2: {"B"}})
        self.assertEqual(self.m.bekannte_topics()[1], frozenset())
        self.verbunden()
        self.m.konfigurieren(dict(KONFIG, basis="Andere-Basis"))         # Sitzungswechsel
        self.m.stoppen(2)
        self.assertEqual(self.m.bekannte_topics()[2], frozenset({"B"}))
        self.assertEqual(set(self.m.bekannte_topics()), set(mm.TEAMS))


# ------------------------------------------------------------------ Z9–Z11a

class TestSitzungenUndTeams(Basis):
    def test_z9_sitzungen_leeren_ablage_und_zaehler(self):
        c = self.verbunden()
        c.sende(br(1), b"online", qos=1, retain=True)
        c.sende(st(1, "A"), b"ON", qos=1, retain=True)
        c.sende(st(1, "A"), b"", qos=1, retain=False)
        c.sende(st(1, "B"), b"ON", qos=1, retain=True)
        self.assertEqual(self.z(1)["zaehler"]["leer"], 1)
        self.m.konfigurieren(dict(KONFIG, basis="Andere-Basis"))         # Basiswechsel
        z = self.z(1)
        self.assertEqual((z["zustaende"], z["bridge"], z["zaehler"]["leer"]), ([], None, 0))
        c.sende(st(1, "C"), b"ON", qos=1, retain=False)                  # Rückruf der alten Sitzung
        c.sende(f"Andere-Basis/team1/C/status", b"ON", qos=1, retain=False)
        c.verbinde()
        self.assertEqual(self.z(1)["zustaende"], [])
        neu = FakeClient.instanzen[-1]
        neu.verbinde()
        neu.sende("Andere-Basis/team1/C/status", b"ON", qos=1, retain=False)
        self.assertEqual([e["topic"] for e in self.z(1)["zustaende"]], ["C"])
        self.m.konfigurieren(dict(KONFIG, host="anderer.broker"))        # Brokerwechsel
        self.assertEqual(self.z(1)["zustaende"], [])
        n2 = FakeClient.instanzen[-1]
        n2.verbinde()
        n2.sende(f"{BASIS}/team1/D/status", b"ON", qos=1, retain=False)
        self.assertEqual(len(self.z(1)["zustaende"]), 1)
        self.m.stoppen(2)                                                # stoppen
        z = self.z(1)
        self.assertEqual((z["zustaende"], z["monitor"]["zustand"], z["monitor"]["verbunden"]), ([], "gestoppt", False))
        n2.sende(f"{BASIS}/team1/E/status", b"ON", qos=1, retain=False)
        self.assertEqual(self.z(1)["zustaende"], [])

    def test_z10_teamtrennung(self):
        c = self.verbunden()
        c.sende(st(3, "Licht"), b"ON", qos=1, retain=False)
        c.sende(br(3), b"online", qos=1, retain=False)
        for t in mm.TEAMS:
            z = self.z(t)
            if t == 3:
                self.assertEqual([e["topic"] for e in z["zustaende"]], ["Licht"])
                self.assertEqual(z["bridge"]["status"], "online")
            else:
                self.assertEqual((z["zustaende"], z["bridge"]), ([], None))

    def test_z11a_uebersicht_aller_teams(self):
        c = self.verbunden()
        c.sende(br(7), b"online", qos=1, retain=True)
        c.sende(br(2), b"offline", qos=1, retain=False)
        c.sende(st(7, "A"), b"1", qos=1, retain=False)
        z = self.z(3)
        self.assertEqual([t["nummer"] for t in z["teams"]], list(range(1, 11)))
        uebersicht = {t["nummer"]: t for t in z["teams"]}
        self.assertEqual((uebersicht[7]["bridge"], uebersicht[7]["bridge_quelle"], uebersicht[7]["unbekannt"]),
                         ("online", "gespeichert", 1))
        self.assertEqual((uebersicht[2]["bridge"], uebersicht[2]["bridge_quelle"]), ("offline", "live"))
        self.assertEqual((uebersicht[3]["bridge"], uebersicht[3]["bridge_quelle"]), ("unbekannt", None))
        self.assertEqual(z["team"], 3)
        self.assertIsNone(z["bridge"])
        z7 = self.z(7)
        self.assertEqual(z7["bridge"]["status"], z7["teams"][6]["bridge"])
        self.m.konfigurieren(None)                                       # Monitor aus
        z = self.z(1)
        self.assertEqual(z["monitor"]["zustand"], "aus")
        self.assertTrue(all(t["bridge"] == "unbekannt" for t in z["teams"]))

    def test_z11a_ungueltiges_team(self):
        for falsch in (0, 11, "1", True, None, 1.0):
            with self.subTest(falsch=falsch), self.assertRaises(mm.ZustandsFehler):
                self.m.zustaende(falsch)

    def test_z11_nebenlaeufigkeit(self):
        self.m.bekannte_topics_setzen({1: {f"K/{i}" for i in range(5)}})
        c = self.verbunden()
        fehler, stopp = [], threading.Event()

        def leser():
            try:
                while not stopp.is_set():
                    z = self.m.zustaende(1)
                    t1 = z["teams"][0]
                    if t1["bekannt"] + t1["unbekannt"] != len(z["zustaende"]):
                        fehler.append(("inkonsistent", t1, len(z["zustaende"])))
                    if len(z["zustaende"]) > mm.GRENZE_TOPICS_JE_TEAM:
                        fehler.append(("grenze", len(z["zustaende"])))
                    if (z["bridge"]["status"] if z["bridge"] else "unbekannt") != t1["bridge"]:
                        fehler.append(("bridge", z["bridge"], t1["bridge"]))
            except Exception as e:                                       # pragma: no cover - Fehlerfall
                fehler.append(e)

        def setzer():
            try:
                i = 0
                while not stopp.is_set():
                    i += 1
                    self.m.bekannte_topics_setzen({1: {f"K/{j}" for j in range(i % 50)}})
            except Exception as e:                                       # pragma: no cover - Fehlerfall
                fehler.append(e)

        threads = [threading.Thread(target=leser) for _ in range(3)] + [threading.Thread(target=setzer)]
        for t in threads:
            t.start()
        try:
            for i in range(1000):                                        # «Paho-Thread»
                if i % 200 == 199:
                    c.verbinde()
                if i % 50 == 0:
                    c.sende(br(1), b"online" if i % 100 == 0 else b"offline", qos=1, retain=bool(i % 3))
                c.sende(st(1, f"U/{i % 700}"), str(i).encode(), qos=0, retain=bool(i % 2))
                if i % 10 == 0:
                    c.sende(st(1, f"K/{i % 5}"), b"", qos=0, retain=False)
        finally:
            stopp.set()
            for t in threads:
                t.join(10)
        self.assertEqual(fehler, [])
        self.assertLessEqual(len(self.z(1)["zustaende"]), mm.GRENZE_TOPICS_JE_TEAM)
        self.assertEqual(self.m.abrufen(0, 0)["monitor"]["empfangen"], 1000 + 20 + 100)


# ------------------------------------------------------------------ Etappe 8.2: API (Z6, Z7, Z8b, Z12, Z13)

def zo(bezeichnung, topic, ga, richtung="knx_zu_mqtt", aktiv=True, dpt="1.001"):
    return {"bezeichnung": bezeichnung, "topic": topic, "gruppenadresse": ga, "dpt": dpt, "richtung": richtung,
            "uebersetzung": None, "aktiv": aktiv}


MAPPING_1 = {"name": "Licht EG", "zuordnungen": [
    zo("Büro Status", "Licht/Buero", "1/1/1"),
    zo("Flur Status", "Licht/Flur", "1/1/2", richtung="bidirektional"),
    zo("Keller schalten", "Licht/Keller", "1/1/3", richtung="mqtt_zu_knx"),
    zo("Dimmer Status", "Licht/Dimmer", "1/4/1", aktiv=False, dpt="5.001"),
]}


class Dialog:
    def __init__(self):
        self.antworten = []

    def __call__(self, art, dateiname):
        return self.antworten.pop(0) if self.antworten else None


class ApiBasis(unittest.TestCase):
    def setUp(self):
        FakeClient.instanzen = []
        self._tmp = tempfile.TemporaryDirectory(prefix="ap8_")
        self.ordner = Path(self._tmp.name)
        self.v, _ = MappingVerwaltung.oeffnen(self.ordner / "dozent.db")
        self.monitor = mm.MqttMonitor(client_klasse=FakeClient, uhr=Uhr())
        self.dialog = Dialog()
        self.api = DozentenApi(self.v, dateidialog=self.dialog, teams=TeamVerwaltung(self.v.db),
                               monitor=self.monitor)

    def tearDown(self):
        self.monitor.stoppen(2)
        self._tmp.cleanup()

    def e11(self, antwort, ok=True):
        self.assertEqual(set(antwort), {"ok", "daten", "fehler"})
        self.assertIs(antwort["ok"], ok, antwort)
        json.dumps(antwort)
        return antwort["daten"]

    def verbunden(self):
        self.monitor.konfigurieren(KONFIG)
        c = FakeClient.instanzen[-1]
        c.verbinde()
        c.abo_bestaetigt()
        return c

    def mapping(self, team=1, daten=MAPPING_1, version=0):
        return self.e11(self.api.team_mapping_speichern(team, daten, version))["version"]

    def abruf(self, team=1):
        return self.e11(self.api.zustaende_abrufen(team))


class TestApi(ApiBasis):
    def test_z12_e11_struktur(self):
        self.mapping()
        c = self.verbunden()
        c.sende(br(1), b"online", qos=1, retain=True)
        c.sende(st(1, "Licht/Buero"), b"ON", qos=1, retain=False)
        d = self.abruf(1)
        self.assertEqual(set(d), {"team", "teamname", "teams", "monitor", "bridge", "mapping", "mapping_fehler",
                                  "zuordnungen", "unbekannt", "zaehler"})
        self.assertEqual((d["team"], d["teamname"], d["mapping"], d["mapping_fehler"]),
                         (1, "Team 1", {"name": "Licht EG", "version": 1}, None))
        self.assertEqual(d["monitor"], {"zustand": "verbunden", "basis": BASIS, "abonniert": True, "verbunden": True})
        self.assertEqual(set(d["bridge"]), {"status", "quelle", "zeit", "zeit_ms"})
        self.assertEqual((d["bridge"]["status"], d["bridge"]["quelle"]), ("online", "gespeichert"))
        self.assertEqual(len(d["teams"]), 10)
        self.assertEqual(set(d["teams"][0]), {"nummer", "name", "bridge", "bridge_quelle", "bekannt", "unbekannt",
                                              "hinweis"})
        self.assertEqual(set(d["zaehler"]), {"verworfen", "verdraengt", "leer", "plaetze_unbekannt"})
        self.assertEqual(d["zaehler"]["plaetze_unbekannt"], 497)                 # 3 meldende Zuordnungen
        buero = d["zuordnungen"][0]
        self.assertEqual(set(buero["zustand"]), {"wert", "payload_art", "gekuerzt", "qos", "quelle", "zeit",
                                                 "zeit_ms", "anzahl"})            # keine internen Felder
        self.assertEqual((buero["zustand"]["wert"], buero["veraltet"]), ("ON", None))

    def test_z12_eingabefehler_und_verfuegbarkeit(self):
        for falsch in (0, 11, "1", True, None, 1.5):
            with self.subTest(falsch=falsch):
                self.assertEqual(self.e11(self.api.zustaende_abrufen(falsch), ok=False)["art"], "eingabe")
        self.assertEqual(self.e11(self.api.zustaende_abrufen(1, 2), ok=False)["art"], "eingabe")
        ohne = DozentenApi(self.v, teams=TeamVerwaltung(self.v.db))
        self.assertEqual(self.e11(ohne.zustaende_abrufen(1), ok=False)["art"], "nicht_verfuegbar")
        d = self.abruf(1)                                                        # Monitor aus
        self.assertEqual((d["monitor"]["zustand"], d["monitor"]["verbunden"]), ("aus", False))
        self.assertEqual((d["zuordnungen"], d["unbekannt"], d["bridge"], d["mapping"]), ([], [], None, None))
        self.assertTrue(all(t["bridge"] == "unbekannt" for t in d["teams"]))

    def test_z12_mapping_fehler(self):
        self.mapping()
        c = self.verbunden()
        c.sende(st(1, "Licht/Buero"), b"ON", qos=1, retain=False)
        with mock.patch.object(MappingVerwaltung, "_team_mapping_oder_none",
                               side_effect=DatenbankFehler("kaputt " + GEHEIM)), \
                self.assertLogs("dozent.api", "ERROR"):
            d = self.abruf(1)
        self.assertEqual(d["mapping_fehler"], api_modul.MAPPING_FEHLER_TEXT)
        self.assertNotIn(GEHEIM, json.dumps(d))
        self.assertEqual((d["mapping"], d["zuordnungen"]), (None, []))
        self.assertEqual([(u["topic"], u["grund"]) for u in d["unbekannt"]], [("Licht/Buero", "mapping_fehler")])
        self.assertEqual(self.monitor.bekannte_topics()[1], frozenset({"Licht/Buero", "Licht/Flur", "Licht/Dimmer"}))

    def test_z6_unbekannte_topics(self):
        c = self.verbunden()
        c.sende(st(2, "X"), b"1", qos=1, retain=True)                           # Team 2 ohne Mapping
        self.assertEqual([(u["topic"], u["grund"]) for u in self.abruf(2)["unbekannt"]], [("X", "kein_mapping")])
        self.mapping()
        c.sende(st(1, "Licht/Keller"), b"ON", qos=1, retain=False)              # nur sendende Zuordnung
        c.sende(st(1, "Fremd/Topic"), b"<img src=x>", qos=1, retain=False)      # nicht im Mapping
        c.sende(st(1, "Licht/Buero"), b"ON", qos=1, retain=False)
        d = self.abruf(1)
        self.assertEqual([(u["topic"], u["grund"]) for u in d["unbekannt"]],
                         [("Fremd/Topic", "nicht_im_mapping"), ("Licht/Keller", "nur_sendend")])
        self.assertEqual(d["unbekannt"][0]["wert"], "<img src=x>")               # unverändert als Text
        self.assertEqual(d["unbekannt"][0]["veraltet"], "bridge_offline")

    def test_z7_zuordnungen_und_abweichendes_mapping(self):
        version = self.mapping()
        c = self.verbunden()
        c.sende(br(1), b"online", qos=1, retain=False)
        c.sende(st(1, "Licht/Buero"), b"ON", qos=1, retain=False)
        c.sende(st(1, "Licht/Dimmer"), b"40", qos=1, retain=True)
        d = self.abruf(1)
        self.assertEqual([(z["bezeichnung"], z["gruppenadresse"], z["dpt"], z["richtung"], z["aktiv"])
                          for z in d["zuordnungen"]],
                         [("Büro Status", "1/1/1", "1.001", "knx_zu_mqtt", True),
                          ("Flur Status", "1/1/2", "1.001", "bidirektional", True),
                          ("Dimmer Status", "1/4/1", "5.001", "knx_zu_mqtt", False)])   # Mapping-Reihenfolge
        self.assertIsNone(d["zuordnungen"][1]["zustand"])                        # kein Wert
        self.assertIsNone(d["zuordnungen"][1]["veraltet"])
        self.assertEqual((d["zuordnungen"][2]["zustand"]["quelle"], d["zuordnungen"][2]["veraltet"]),
                         ("gespeichert", "nicht_bestaetigt"))
        self.assertEqual(d["unbekannt"], [])
        # Topic im Mapping umbenannt → Zustand wandert nach «unbekannt»
        neu = json.loads(json.dumps(MAPPING_1))
        neu["zuordnungen"][0]["topic"] = "Licht/Buero2"
        self.mapping(1, neu, version)
        d = self.abruf(1)
        self.assertIsNone(d["zuordnungen"][0]["zustand"])
        self.assertEqual([(u["topic"], u["grund"], u["wert"]) for u in d["unbekannt"]],
                         [("Licht/Buero", "nicht_im_mapping", "ON")])

    def test_z7_teamnamen_und_uebersicht(self):
        self.e11(self.api.team_speichern(4, "Gruppe <b>Nord</b>", True, None, None))
        c = self.verbunden()
        c.sende(br(4), b"online", qos=1, retain=False)
        d = self.abruf(1)
        self.assertEqual((d["teams"][3]["name"], d["teams"][3]["bridge"]), ("Gruppe <b>Nord</b>", "online"))
        self.assertEqual(self.abruf(4)["teamname"], "Gruppe <b>Nord</b>")


class TestAbgleichApi(ApiBasis):
    MELDEND_1 = frozenset({"Licht/Buero", "Licht/Flur", "Licht/Dimmer"})

    def vorlage(self, topics_liste, version=0):
        daten = {"name": "V", "zuordnungen": [zo(f"S {i}", t, f"3/0/{i}") for i, t in enumerate(topics_liste, 1)]}
        return self.e11(self.api.vorlage_speichern(daten, None, version))["version"]

    def zuweisen(self, team, ersetzen=False):
        vorschau = self.e11(self.api.zuweisen_vorschau("V", [team]))
        t = vorschau["teams"][0]
        ziel = {"team": team, "erwartete_version": t["erwartete_version"],
                "erwartete_vorlagenversion": vorschau["vorlagenversion"], "ersetzen": ersetzen,
                "unterschiede_verwerfen": True}
        return self.e11(self.api.vorlage_zuweisen("V", [ziel]))["ergebnisse"][0]

    def bekannt(self, team):
        return self.monitor.bekannte_topics()[team]

    def test_z8b_alle_sechs_methoden(self):
        # team_mapping_speichern
        v1 = self.mapping()
        self.assertEqual(self.bekannt(1), self.MELDEND_1)
        # vorlage_speichern ändert kein Team-Mapping; vorlage_zuweisen schon
        self.vorlage(["A/1", "A/2"])
        self.assertEqual(self.bekannt(2), frozenset())
        self.assertTrue(self.zuweisen(2)["ok"])
        self.assertEqual(self.bekannt(2), frozenset({"A/1", "A/2"}))
        # vorlage_uebernehmen (neue Vorlagenversion)
        self.vorlage(["A/1", "A/3"], 1)
        self.e11(self.api.vorlage_uebernehmen(2, 1, 2, True, True))
        self.assertEqual(self.bekannt(2), frozenset({"A/1", "A/3"}))
        # auf_vorlage_zuruecksetzen nach eigener Änderung
        team2 = self.e11(self.api.team_mapping_laden(2))
        team2["zuordnungen"][0]["topic"] = "A/eigen"
        self.e11(self.api.team_mapping_speichern(2, {"name": team2["name"], "zuordnungen": team2["zuordnungen"]}, 2))
        self.assertEqual(self.bekannt(2), frozenset({"A/eigen", "A/3"}))
        self.e11(self.api.auf_vorlage_zuruecksetzen(2, 3, 2, True, True))
        self.assertEqual(self.bekannt(2), frozenset({"A/1", "A/3"}))
        # import_uebernehmen (Team 1 → Team 3)
        datei = self.ordner / "t1.json"
        self.dialog.antworten = [str(datei)]
        self.e11(self.api.export_team(1))
        self.dialog.antworten = [str(datei)]
        vorschau = self.e11(self.api.import_lesen("team", 3))
        self.e11(self.api.import_uebernehmen("team", vorschau["daten"], 3, 0, False, False, True))
        self.assertEqual(self.bekannt(3), self.MELDEND_1)
        # team_mapping_loeschen
        self.e11(self.api.team_mapping_loeschen(1, v1))
        self.assertEqual(self.bekannt(1), frozenset())
        self.assertEqual(self.bekannt(3), self.MELDEND_1)

    def test_z8b_fehlgeschlagener_aufruf_kein_abgleich(self):
        self.mapping()
        with mock.patch.object(self.monitor, "bekannte_topics_setzen", wraps=self.monitor.bekannte_topics_setzen) as s:
            self.e11(self.api.team_mapping_speichern(1, MAPPING_1, 7), ok=False)          # Versionskonflikt
            self.e11(self.api.team_mapping_loeschen(1, 9), ok=False)
            self.e11(self.api.vorlage_zuweisen("fehlt", []), ok=False)
            self.e11(self.api.vorlage_uebernehmen(1, 1, 1, "ja", True), ok=False)
            self.e11(self.api.auf_vorlage_zuruecksetzen(None), ok=False)
            self.e11(self.api.import_uebernehmen("vorlage", {}, None, 0, 1), ok=False)
            self.assertFalse(s.called)
            self.e11(self.api.team_mapping_speichern(1, MAPPING_1, 1))
            self.assertEqual(s.call_count, 1)

    def test_z8b_fehler_beim_abgleich_aendert_antwort_nicht(self):
        with mock.patch.object(self.monitor, "bekannte_topics_setzen", side_effect=RuntimeError(GEHEIM)), \
                self.assertLogs("dozent.api", "ERROR"):
            antwort = self.api.team_mapping_speichern(1, MAPPING_1, 0)
        self.assertEqual(self.e11(antwort)["version"], 1)
        self.assertNotIn(GEHEIM, json.dumps(antwort))
        self.assertEqual(self.bekannt(1), frozenset())                           # Monitor behält alten Stand

    def test_z8b_absicherung_im_abruf(self):
        self.mapping()
        self.monitor.bekannte_topics_setzen({1: {"falsch"}, 5: {"bleibt"}})      # z. B. verpasster Abgleich
        self.abruf(1)
        self.assertEqual(self.bekannt(1), self.MELDEND_1)
        self.assertEqual(self.bekannt(5), frozenset({"bleibt"}))                 # übrige Teams unverändert
        with mock.patch.object(self.monitor, "bekannte_topics_setzen") as s:     # gleicher Stand: nichts tun
            self.abruf(1)
            self.assertFalse(s.called)

    def test_z8b_startreihenfolge_in_vorbereiten(self):
        self.mapping()
        self.monitor.stoppen(2)
        m2 = mm.MqttMonitor(client_klasse=FakeClient, uhr=Uhr())
        reihenfolge = []
        original = m2.bekannte_topics_setzen
        with mock.patch.object(m2, "bekannte_topics_setzen",
                               side_effect=lambda z: (reihenfolge.append("abgleich"), original(z))), \
                mock.patch.object(m2, "konfigurieren", side_effect=lambda k: reihenfolge.append("konfigurieren")):
            _, api, _ = app.vorbereiten(self.ordner / "dozent.db", simulatoren=mock.Mock(), monitor=m2)
            self.assertEqual(reihenfolge, ["abgleich"])                         # vorbereiten verbindet nicht
            app.monitor_starten(api)
        self.assertEqual(reihenfolge, ["abgleich", "konfigurieren"])
        self.assertEqual(m2.bekannte_topics()[1], self.MELDEND_1)
        m2.stoppen(2)

    def test_z13_nur_lesend(self):
        oeffentlich = {n for n in dir(DozentenApi) if not n.startswith("_")}
        self.assertIn("zustaende_abrufen", oeffentlich)
        self.assertFalse([n for n in oeffentlich if any(w in n.lower() for w in ("publi", "send", "schalt"))])
        quelltext = (_pfad.SRC / "dozent" / "api.py").read_text(encoding="utf-8")
        self.assertNotIn("publish", quelltext)
        self.assertFalse([n for n in dir(mm.MqttMonitor) if not n.startswith("_")
                          and any(w in n.lower() for w in ("publi", "send", "befehl"))])


# ------------------------------------------------------------------ Etappe 8.3: Oberfläche statisch (Z13, Z14)

class TestOberflaecheStatisch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        web = _pfad.SRC / "web"
        cls.html = (web / "index.html").read_text(encoding="utf-8")
        cls.js = (web / "zustaende.js").read_text(encoding="utf-8")
        cls.sim = (web / "simulatoren.js").read_text(encoding="utf-8")
        cls.css = (web / "style.css").read_text(encoding="utf-8")

    def test_z14_reiter_bereich_und_skript(self):
        self.assertIn('<button type="button" class="reiter" id="reiter-zustaende" aria-pressed="false" disabled>'
                      'Zustände</button>', self.html)
        self.assertIn('<section id="bereich-zustaende" class="zustaende"', self.html)
        self.assertIn('<script src="zustaende.js" defer></script>', self.html)
        self.assertNotIn("<script>", self.html)                                 # keine Inline-Skripte
        self.assertEqual(self.html.count("<script"), 4)
        for spalte in ("Bezeichnung", "Gruppenadresse", "DPT", "Wert", "Empfangen", "Quelle", "Hinweis", "Topic",
                       "Grund"):
            self.assertIn(f'<th scope="col">{spalte}</th>', self.html)
        self.assertIn('id="zst-unbekannt-bereich" hidden', self.html)
        self.assertIn('$("reiter-zustaende").addEventListener("click", () => bereichZeigen("zustaende"));', self.sim)
        self.assertIn('body[data-bereich="zustaende"] .zustaende', self.css)
        # Bereich: ausser der Teamauswahl keine Bedienelemente (D-5)
        bereich = re.search(r'<section id="bereich-zustaende".*?</section>', self.html, re.S).group(0)
        self.assertEqual(re.findall(r"<(button|input|textarea|form)\b", bereich), [])
        self.assertEqual(re.findall(r'<select id="([^"]+)"', bereich), ["zst-team"])

    def test_z14_verbotene_muster_und_abfrage(self):
        for muster in ("innerHTML", "outerHTML", "insertAdjacentHTML", "eval(", "new Function", "document.write",
                       "setInterval", "http://", "https://", "fetch(", "WebSocket", "publish", "mqtt"):
            self.assertNotIn(muster, self.js, muster)
        self.assertIn("textContent", self.js)
        self.assertIn("replaceChildren", self.js)
        self.assertIn("const ABFRAGE_MS = 1000;", self.js)                     # E6
        self.assertIn("setTimeout(abfrageUndPlanen, ABFRAGE_MS)", self.js)
        self.assertIn('return document.body.dataset.bereich === "zustaende";', self.js)

    def test_z13_nur_zustaende_abrufen(self):
        aufrufe = set(re.findall(r'rufe\("([a-z_]+)"', self.js))
        self.assertEqual(aufrufe, {"zustaende_abrufen"})
        self.assertEqual(set(re.findall(r"pywebview\.api\.([a-z_]+)", self.js)), {"zustaende_abrufen"})
        self.assertTrue(inspect.isfunction(getattr(DozentenApi, "zustaende_abrufen")))

    def test_z14_veraltet_immer_mit_text(self):
        for schluessel, text in (("keine_verbindung", "keine Verbindung zum Broker"),
                                 ("bridge_offline", "veraltet – Bridge nicht online"),
                                 ("nicht_bestaetigt", "seit Bridge-Start nicht bestätigt")):
            self.assertRegex(self.js, schluessel + r': "' + re.escape(text))


class _nichts:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


if __name__ == "__main__":
    unittest.main()

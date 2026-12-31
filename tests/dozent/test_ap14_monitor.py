"""
AP14.2: Simulator-Ablage im MQTT-Monitor (Konzept docs/arbeitspakete/AP14_konzept_statusanzeige.md, 3.4 und 4.4).

Offline: Paho wird durch den FakeClient aus test_ap5_3_monitor.py ersetzt; publish und will_set lösen dort einen Fehler
aus und werden festgehalten (K-13).

M1  alle 17 Simulator-Topics und der Online-Status je Team (K-01)
M2  Steuer-Topics und Unbekanntes werden nicht abgelegt, nur gezählt (K-02, F-5)
M3  retained / live, leere Nutzlast
M4  Sitzungen: konfigurieren und stoppen leeren alles
M5  Wiederverbindung: Werte bleiben («vor Unterbruch»), Online-Status wird geleert
M6  Ringpuffer und AP8-Ablage unverändert
M7  Teamtrennung (K-12)
M8  Nebenläufigkeit
M9  nie veröffentlicht (K-13)
"""

import threading
import unittest

import _pfad  # noqa: F401 (macht src/ importierbar)
from test_ap5_3_monitor import FakeClient, Uhr

from common import topics
from dozent import monitor as mm
from simulator.hallenbad import HallenbadSimulation

BASIS = "Kurs-AP14"
KONFIG = {"host": "broker.test", "port": 1883, "basis": BASIS}


def sim(team, pfad):
    return f"{BASIS}/team{team}/hallenbad/{pfad}"


def online(team, komponente="simulator"):
    return f"{BASIS}/team{team}/{komponente}/status"


class Basis(unittest.TestCase):
    def setUp(self):
        FakeClient.instanzen = []
        self.m = mm.MqttMonitor(client_klasse=FakeClient, uhr=Uhr())

    def tearDown(self):
        self.m.stoppen(2)

    def verbunden(self, konfig=KONFIG):
        self.m.konfigurieren(konfig)
        c = FakeClient.instanzen[-1]
        c.verbinde()
        c.abo_bestaetigt()
        return c

    def schritt_senden(self, c, team, simulation=None):
        """Sendet einen vollständigen Satz wie der Simulator (Paho wandelt Zahlen mit str() in Text)."""
        simulation = simulation or HallenbadSimulation(team, seed=7)
        simulation.schritt()
        werte = simulation.messwerte()
        for pfad, wert in werte:
            c.sende(sim(team, pfad), str(wert).encode("utf-8"), qos=1, retain=False)
        return dict((p, str(w)) for p, w in werte)

    def team(self, team):
        return self.m.statusanzeige_momentaufnahme()["teams"][team]


class TestM1Ablage(Basis):
    def test_m1_alle_topics_und_online(self):
        c = self.verbunden()
        c.sende(online(2), b"online", qos=1, retain=True)
        gesendet = self.schritt_senden(c, 2)
        t = self.team(2)
        self.assertEqual(set(t["simulator"]), set(topics.SIMULATOR_MESSWERTE + topics.SIMULATOR_STATUS))
        self.assertEqual(len(t["simulator"]), 17)
        for pfad, wert in gesendet.items():
            e = t["simulator"][pfad]
            self.assertEqual((e["wert"], e["quelle"], e["qos"], e["anzahl"]), (wert, "live", 1, 1), pfad)
            self.assertTrue(e["zeit"] and e["zeit_ms"] > 0 and e["folge"] > 0)
        self.assertEqual((t["simulator_online"]["status"], t["simulator_online"]["quelle"]), ("online", "gespeichert"))
        self.assertEqual(t["simulator_zaehler"], {"nicht_abgelegt": 0, "leer": 0})
        # zweiter Satz: Werte ersetzt, Anzahl steigt
        self.schritt_senden(c, 2)
        self.assertEqual(self.team(2)["simulator"]["alarm"]["anzahl"], 2)

    def test_m1_bridge_online_bleibt_in_ap8(self):
        c = self.verbunden()
        c.sende(online(1, "bridge"), b"online", qos=1, retain=False)
        t = self.team(1)
        self.assertIsNone(t["simulator_online"])
        self.assertEqual(t["bridge"]["status"], "online")


class TestM2NichtAbgelegt(Basis):
    def test_m2_steuerung_und_unbekannt(self):
        c = self.verbunden()
        for pfad in topics.SIMULATOR_STEUERUNG:
            c.sende(sim(1, pfad), b"EIN", qos=1)
        c.sende(sim(1, "neu/unbekannt"), b"1", qos=0)
        c.sende(f"{BASIS}/team1/Licht/Buero/set", b"ON", qos=1)
        t = self.team(1)
        self.assertEqual(t["simulator"], {})
        self.assertEqual(t["simulator_zaehler"]["nicht_abgelegt"], 5)
        self.assertEqual(t["zustaende"], [])                                   # …/set nie in der AP8-Ablage
        schnapp = self.m.statusanzeige_momentaufnahme()
        text = repr(schnapp)
        self.assertNotIn("steuerung", text)
        self.assertNotIn("/set", text)


class TestM3QuelleUndLeer(Basis):
    def test_m3_retained_und_leer(self):
        c = self.verbunden()
        c.sende(sim(3, "wasser/ph"), b"7.2", qos=1, retain=True)
        self.assertEqual(self.team(3)["simulator"]["wasser/ph"]["quelle"], "gespeichert")
        c.sende(sim(3, "wasser/ph"), b"7.3", qos=1, retain=False)
        self.assertEqual(self.team(3)["simulator"]["wasser/ph"]["quelle"], "live")
        c.sende(sim(3, "wasser/ph"), b"", qos=1, retain=False)
        self.assertNotIn("wasser/ph", self.team(3)["simulator"])
        c.sende(online(3), b"online", qos=1, retain=False)
        c.sende(online(3), b"", qos=1, retain=True)
        t = self.team(3)
        self.assertIsNone(t["simulator_online"])
        self.assertEqual(t["simulator_zaehler"]["leer"], 2)

    def test_m3_binaer_bleibt_als_hex(self):
        c = self.verbunden()
        c.sende(sim(1, "alarm"), b"\x00\x01", qos=0)
        e = self.team(1)["simulator"]["alarm"]
        self.assertEqual(e["payload_art"], "binaer")


class TestM4Sitzungen(Basis):
    def test_m4_konfigurieren_und_stoppen_leeren(self):
        c = self.verbunden()
        self.schritt_senden(c, 1)
        c.sende(online(1), b"online", qos=1, retain=True)
        c.sende(sim(1, "steuerung/reset"), b"RESET")
        self.m.konfigurieren({"host": "anderer.test", "port": 1883, "basis": BASIS})
        t = self.team(1)
        self.assertEqual((t["simulator"], t["simulator_online"], t["simulator_zaehler"]["nicht_abgelegt"]),
                         ({}, None, 0))
        c2 = FakeClient.instanzen[-1]
        c2.verbinde()
        self.schritt_senden(c2, 1)
        self.m.stoppen(2)
        t = self.team(1)
        self.assertEqual((t["simulator"], t["simulator_online"]), ({}, None))
        self.assertEqual(self.m.statusanzeige_momentaufnahme()["monitor"]["verbunden_folge"], 0)

    def test_m4_alte_sitzung_verworfen(self):
        c = self.verbunden()
        self.m.konfigurieren({"host": "anderer.test", "port": 1883, "basis": BASIS})
        c.sende(sim(1, "wasser/ph"), b"7.2")                                  # Rückruf der alten Sitzung
        self.assertEqual(self.team(1)["simulator"], {})


class TestM5Wiederverbindung(Basis):
    def test_m5_werte_bleiben_online_geleert(self):
        c = self.verbunden()
        self.schritt_senden(c, 1)
        c.sende(online(1), b"online", qos=1, retain=False)
        vorher = self.team(1)["simulator"]["wasser/ph"]
        c.trenne()
        self.assertFalse(self.m.statusanzeige_momentaufnahme()["monitor"]["verbunden"])
        c.verbinde()
        schnapp = self.m.statusanzeige_momentaufnahme()
        t = schnapp["teams"][1]
        self.assertEqual(t["simulator"]["wasser/ph"], vorher)                  # Wert bleibt
        self.assertIsNone(t["simulator_online"])                                # Broker stellt ihn erneut zu
        self.assertGreaterEqual(schnapp["monitor"]["verbunden_folge"], vorher["folge"])
        c.sende(sim(1, "wasser/ph"), b"7.25")
        neu = self.team(1)["simulator"]["wasser/ph"]
        self.assertGreater(neu["folge"], self.m.statusanzeige_momentaufnahme()["monitor"]["verbunden_folge"])


class TestM6Unveraendert(Basis):
    def test_m6_ringpuffer_und_ap8(self):
        c = self.verbunden()
        gesendet = self.schritt_senden(c, 1)
        c.sende(online(1), b"online", qos=1, retain=True)
        abruf = self.m.abrufen(0, 500)
        self.assertEqual(len(abruf["nachrichten"]), len(gesendet) + 1)        # alles weiterhin im Ringpuffer
        self.assertEqual(self.m.zustaende(1)["zustaende"], [])                 # AP8-Ablage ohne Simulatorwerte
        self.assertIsNone(self.m.zustaende(1)["bridge"])
        self.assertFalse([n for n in dir(mm.MqttMonitor) if not n.startswith("_")
                          and any(w in n.lower() for w in ("publi", "send", "befehl"))])


class TestM7Teams(Basis):
    def test_m7_teamtrennung_zehn_teams(self):
        c = self.verbunden()
        for team in range(1, 11):
            c.sende(sim(team, "schwimmhalle/co2"), str(500 + team).encode())
            c.sende(online(team), b"online", qos=1, retain=False)
        schnapp = self.m.statusanzeige_momentaufnahme()
        for team in range(1, 11):
            t = schnapp["teams"][team]
            self.assertEqual(t["simulator"]["schwimmhalle/co2"]["wert"], str(500 + team))
            self.assertEqual(len(t["simulator"]), 1)
        c.sende(f"{BASIS}/team11/hallenbad/wasser/ph", b"7.0")                # ungültiges Team
        c.sende(f"Andere-Basis/team1/hallenbad/wasser/ph", b"7.0")            # fremde Basis
        self.assertNotIn("wasser/ph", self.team(1)["simulator"])


class TestM8Nebenlaeufigkeit(Basis):
    def test_m8_gleichzeitig_senden_und_lesen(self):
        c = self.verbunden()
        fehler, stopp = [], threading.Event()

        def senden(team):
            try:
                for i in range(300):
                    c.sende(sim(team, "wasser/ph"), f"7.{i % 10}".encode())
                    c.sende(sim(team, "steuerung/pumpe"), b"EIN")
            except Exception as e:                                             # noqa: BLE001
                fehler.append(e)

        def lesen():
            try:
                while not stopp.is_set():
                    s = self.m.statusanzeige_momentaufnahme()
                    for t in s["teams"].values():
                        self.assertLessEqual(len(t["simulator"]), 17)
            except Exception as e:                                             # noqa: BLE001
                fehler.append(e)

        leser = [threading.Thread(target=lesen) for _ in range(3)]
        sender = [threading.Thread(target=senden, args=(t,)) for t in (1, 2, 3, 4)]
        for th in leser + sender:
            th.start()
        for th in sender:
            th.join(30)
        stopp.set()
        for th in leser:
            th.join(30)
        self.assertEqual(fehler, [])
        for team in (1, 2, 3, 4):
            t = self.team(team)
            self.assertEqual(t["simulator"]["wasser/ph"]["anzahl"], 300)
            self.assertEqual(t["simulator_zaehler"]["nicht_abgelegt"], 300)


class TestM9NieVeroeffentlicht(Basis):
    def test_m9_kein_publish(self):
        c = self.verbunden()
        self.schritt_senden(c, 1)
        c.sende(online(1), b"online", retain=True)
        c.trenne()
        c.verbinde()
        self.m.statusanzeige_momentaufnahme()
        self.m.stoppen(2)
        for client in FakeClient.instanzen:
            self.assertFalse(client.hat("publish") or client.hat("will_set"))


if __name__ == "__main__":
    unittest.main()

"""
AP5.3: MQTT-Monitor der Dozenten-Anwendung (dozent.monitor, API monitor_abrufen, Start/Stopp in app.py, Oberfläche).

Offline: Paho wird durch FakeClient ersetzt; die Rückrufe werden so aufgerufen, wie Paho 2.2 sie aus seinem Thread
aufruft (gleiche Signaturen, echte MQTTMessage und ReasonCode). Ein Fall verwendet echtes Paho gegen 127.0.0.1:1
(lokal, absichtlich nicht erreichbar, wie A20). Der reale Test mit Mosquitto liegt in
tests/integration_mqtt/test_ap5_3_monitor_mosquitto.py.

M1  normale Nachricht, Team- und Artzuordnung   M9   Wiederverbindung
M2  QoS 0/1/2                                     M10  keine Veröffentlichung
M3  retained / nicht retained                     M11  Thread-Sicherheit
M4  mehrere Nachrichten, fortlaufende id          M12  sauberes Beenden
M5  Puffergrenze 2000                             M13  ungewöhnliche Payloads und Topics
M6  API-Grenze 500                                M14  Abfrage blockiert nicht
M7  Zeitstempel                                   M15  Broker-/Basiswechsel, Start ohne Broker
M8  Trennung                                      M16  API (E11), App-Start/-Ende, Oberfläche
"""

import contextlib
import io
import json
import logging
import os
import re
import tempfile
import threading
import time
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

import _pfad
import paho.mqtt.client as paho
import webview
from paho.mqtt.packettypes import PacketTypes
from paho.mqtt.reasoncodes import ReasonCode

from common import topics
from dozent import app
from dozent import monitor as mm
from dozent.api import DozentenApi
from dozent.mappings import MappingVerwaltung
from dozent.teams import TeamVerwaltung

BASIS = "Kurs-AP53"
KONFIG = {"host": "broker.test", "port": 1883, "basis": BASIS}
WEB = _pfad.SRC / "web"


def warte(bedingung, sekunden=10):
    ende = time.time() + sekunden
    while time.time() < ende:
        if bedingung():
            return True
        time.sleep(0.01)
    return bedingung()


class FakeClient:
    """Nachbildung von paho.mqtt.client.Client für den Monitor; publish und will_set sind verboten."""
    instanzen = []

    def __init__(self, api_version, client_id="", clean_session=None, **kw):
        self.api_version, self.client_id, self.clean_session = api_version, client_id, clean_session
        self.aufrufe, self.abos = [], []
        self.loop_stop_dauer = 0.0
        FakeClient.instanzen.append(self)

    def reconnect_delay_set(self, min_delay=1, max_delay=120):
        self.aufrufe.append(("reconnect_delay_set", min_delay, max_delay))

    def connect_async(self, host, port=1883, keepalive=60, **kw):
        self.aufrufe.append(("connect_async", host, port, keepalive))

    def loop_start(self):
        self.aufrufe.append(("loop_start",))

    def disconnect(self, *a, **k):
        self.aufrufe.append(("disconnect",))

    def loop_stop(self):
        time.sleep(self.loop_stop_dauer)
        self.aufrufe.append(("loop_stop",))

    def subscribe(self, topic, qos=0, **kw):
        self.abos.append((topic, qos))
        return paho.MQTT_ERR_SUCCESS, len(self.abos)

    def publish(self, *a, **k):
        self.aufrufe.append(("publish",) + a)                                # festhalten, auch wenn abgefangen
        raise AssertionError("Der Monitor darf nichts veröffentlichen.")

    def will_set(self, *a, **k):
        self.aufrufe.append(("will_set",) + a)
        raise AssertionError("Der Monitor darf keinen Last Will setzen.")

    # --- Ereignisse wie aus dem Paho-Thread ---

    def verbinde(self, name="Success"):
        self.on_connect(self, None, {}, ReasonCode(PacketTypes.CONNACK, name), None)

    def trenne(self):
        self.on_disconnect(self, None, {}, ReasonCode(PacketTypes.DISCONNECT, "Unspecified error"), None)

    def abo_bestaetigt(self, name="Granted QoS 2"):
        self.on_subscribe(self, None, 1, [ReasonCode(PacketTypes.SUBACK, name)], None)

    def sende(self, topic, payload, qos=0, retain=False):
        n = paho.MQTTMessage(topic=topic.encode("utf-8") if isinstance(topic, str) else topic)
        n.payload, n.qos, n.retain = payload, qos, retain
        self.on_message(self, None, n)

    def hat(self, name):
        return any(a[0] == name for a in self.aufrufe)


class Uhr:
    def __init__(self, start=1_765_000_000.0):
        self.wert = start

    def __call__(self):
        self.wert += 0.001
        return self.wert


class MonitorBasis(unittest.TestCase):
    def setUp(self):
        FakeClient.instanzen = []
        self.uhr = Uhr()
        self.m = mm.MqttMonitor(client_klasse=FakeClient, uhr=self.uhr)

    def tearDown(self):
        self.m.stoppen(2)

    def verbunden(self, konfig=KONFIG):
        self.m.konfigurieren(konfig)
        c = FakeClient.instanzen[-1]
        c.verbinde()
        c.abo_bestaetigt()
        return c

    def alle(self, seit=0):
        """Alle Nachrichten ab seit in Schritten zu 500."""
        ergebnis = []
        while True:
            a = self.m.abrufen(seit, 500)
            ergebnis += a["nachrichten"]
            if a["nachrichten"]:
                seit = a["nachrichten"][-1]["id"]
            if not a["weitere"]:
                return ergebnis, a


# ------------------------------------------------------------------ M1–M4

class TestNachrichten(MonitorBasis):
    def test_m1_normale_nachricht_und_zuordnung(self):
        c = self.verbunden()
        self.assertEqual(c.client_id, topics.dozent_client_id(BASIS))
        self.assertIs(c.clean_session, True)
        self.assertEqual(c.abos, [(f"{BASIS}/+/#", 2)])
        self.assertIn(("connect_async", "broker.test", 1883, mm.KEEPALIVE), c.aufrufe)
        self.assertIn(("reconnect_delay_set", 1, 30), c.aufrufe)
        faelle = [(f"{BASIS}/team3/hallenbad/wasser/ph", "7.2", 3, "simulator", "wasser/ph"),
                  (f"{BASIS}/team10/simulator/status", "online", 10, "online", "simulator"),
                  (f"{BASIS}/team2/bridge/status", "offline", 2, "online", "bridge"),
                  (f"{BASIS}/team1/Licht/Buero/set", "1", 1, "bridge_set", "Licht/Buero"),
                  (f"{BASIS}/team1/Licht/Buero/status", "0", 1, "bridge_status", "Licht/Buero"),
                  (f"{BASIS}/team4/frei", "x", 4, "sonstiges", "frei"),
                  (f"{BASIS}/team11/a/b", "x", None, "fremd", ""),
                  (f"{BASIS}/lehrer/a", "x", None, "fremd", "")]
        for topic, payload, *_ in faelle:
            c.sende(topic, payload.encode())
        liste, a = self.alle()
        self.assertEqual(len(liste), len(faelle))
        for n, (topic, payload, team, art, pfad) in zip(liste, faelle):
            with self.subTest(topic=topic):
                self.assertEqual((n["topic"], n["payload"], n["payload_art"], n["team"], n["art"], n["pfad"]),
                                 (topic, payload, "text", team, art, pfad))
                self.assertEqual(n["bytes"], len(payload.encode()))
        z = a["monitor"]
        self.assertEqual((z["zustand"], z["abonniert"], z["broker"], z["port"], z["basis"], z["abo"]),
                         ("verbunden", True, "broker.test", 1883, BASIS, f"{BASIS}/+/#"))
        self.assertEqual((z["empfangen"], z["puffer"], z["puffer_max"], z["abruf_max"]), (8, 8, 2000, 500))
        json.dumps(a)                                                          # an JavaScript übertragbar

    def test_m2_qos(self):
        c = self.verbunden()
        for qos in (0, 1, 2):
            c.sende(f"{BASIS}/team1/hallenbad/alarm", b"0", qos=qos)
        self.assertEqual([n["qos"] for n in self.alle()[0]], [0, 1, 2])

    def test_m3_retained(self):
        c = self.verbunden()
        c.sende(f"{BASIS}/team1/simulator/status", b"online", qos=1, retain=True)
        c.sende(f"{BASIS}/team1/hallenbad/alarm", b"0", qos=1, retain=False)
        self.assertEqual([n["retained"] for n in self.alle()[0]], [True, False])

    def test_m4_mehrere_nachrichten_ohne_doppelte(self):
        c = self.verbunden()
        for i in range(30):
            c.sende(f"{BASIS}/team{i % 10 + 1}/hallenbad/alarm", str(i).encode())
        a = self.m.abrufen(0, 10)
        self.assertEqual([n["id"] for n in a["nachrichten"]], list(range(1, 11)))
        self.assertTrue(a["weitere"])
        seit = a["nachrichten"][-1]["id"]
        for i in range(30, 35):
            c.sende(f"{BASIS}/team1/hallenbad/alarm", str(i).encode())
        rest, a = self.alle(seit)
        self.assertEqual([n["payload"] for n in rest], [str(i) for i in range(10, 35)])
        self.assertEqual(self.m.abrufen(rest[-1]["id"], 500)["nachrichten"], [])   # nichts doppelt
        self.assertEqual(a["letzte_id"], 35)


# ------------------------------------------------------------------ M5–M7

class TestGrenzenUndZeit(MonitorBasis):
    def test_m5_puffergrenze_2000(self):
        self.assertEqual(mm.PUFFER_MAX, 2000)
        c = self.verbunden()
        for i in range(2500):
            c.sende(f"{BASIS}/team1/hallenbad/alarm", str(i).encode())
        liste, a = self.alle()
        self.assertEqual(len(liste), 2000)
        self.assertEqual((liste[0]["id"], liste[0]["payload"], liste[-1]["id"]), (501, "500", 2500))
        z = a["monitor"]
        self.assertEqual((z["puffer"], z["empfangen"], z["verworfen"]), (2000, 2500, 500))
        self.assertEqual(self.m.abrufen(0, 1)["uebersprungen"], 500)          # Anzeige erfährt die Lücke
        self.assertEqual(self.m.abrufen(600, 1)["uebersprungen"], 0)
        self.assertEqual(self.m.abrufen(400, 1)["uebersprungen"], 100)

    def test_m6_api_grenze_500(self):
        self.assertEqual(mm.ABRUF_MAX, 500)
        c = self.verbunden()
        for i in range(1200):
            c.sende(f"{BASIS}/team1/hallenbad/alarm", b"1")
        a = self.m.abrufen(0, 500)
        self.assertEqual((len(a["nachrichten"]), a["weitere"], a["ausstehend"]), (500, True, 1200))
        a = self.m.abrufen(0, 10_000)                                         # Obergrenze erzwungen
        self.assertEqual(len(a["nachrichten"]), 500)
        a = self.m.abrufen(1000, 500)
        self.assertEqual((len(a["nachrichten"]), a["weitere"], a["ausstehend"]), (200, False, 200))
        a = self.m.abrufen(0, 0)                                              # Pause: nur Zustand
        self.assertEqual((a["nachrichten"], a["ausstehend"], a["weitere"]), ([], 1200, True))
        for seit, anzahl in ((-1, 5), (True, 5), ("1", 5), (1.0, 5), (None, 5), (0, -1), (0, False), (0, "5")):
            with self.subTest(seit=seit, anzahl=anzahl), self.assertRaises(mm.AbrufFehler):
                self.m.abrufen(seit, anzahl)

    def test_m7_zeitstempel(self):
        c = self.verbunden()
        self.uhr.wert = 1_765_012_345.678
        c.sende(f"{BASIS}/team1/hallenbad/alarm", b"1")
        n = self.alle()[0][0]
        self.assertEqual(n["zeit_ms"], 1_765_012_345_679)                     # Empfangszeit (Uhr + 1 ms)
        zeit = datetime.fromisoformat(n["zeit"])
        self.assertIsNotNone(zeit.tzinfo)
        self.assertAlmostEqual(zeit.timestamp(), 1_765_012_345.679, places=3)
        self.assertRegex(n["zeit"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}[+-]\d\d:\d\d$")
        c.sende(f"{BASIS}/team1/hallenbad/alarm", b"2")
        a, b = self.alle()[0]
        self.assertLess(a["zeit_ms"], b["zeit_ms"])


# ------------------------------------------------------------------ M8–M10

class TestVerbindung(MonitorBasis):
    def test_m8_trennung(self):
        c = self.verbunden()
        c.trenne()
        z = self.m.abrufen(0, 0)["monitor"]
        self.assertEqual((z["zustand"], z["unterbrechungen"], z["abonniert"], z["verbunden_seit"]),
                         ("unterbrochen", 1, False, None))
        self.assertIn("Verbindung unterbrochen", z["letzter_fehler"])
        c.trenne()                                                            # doppelte Meldung zählt nicht
        self.assertEqual(self.m.abrufen(0, 0)["monitor"]["unterbrechungen"], 1)

    def test_m9_wiederverbindung_erneuert_abo(self):
        c = self.verbunden()
        c.sende(f"{BASIS}/team1/hallenbad/alarm", b"vorher")
        c.trenne()
        c.verbinde()
        c.abo_bestaetigt()
        c.sende(f"{BASIS}/team1/hallenbad/alarm", b"nachher")
        z = self.m.abrufen(0, 0)["monitor"]
        self.assertEqual((z["zustand"], z["verbindungen"], z["unterbrechungen"], z["letzter_fehler"]),
                         ("verbunden", 2, 1, None))
        self.assertEqual(c.abos, [(f"{BASIS}/+/#", 2)] * 2)
        self.assertEqual([n["payload"] for n in self.alle()[0]], ["vorher", "nachher"])   # Puffer bleibt

    def test_verbindung_gescheitert_und_abgelehnt(self):
        self.m.konfigurieren(KONFIG)
        c = FakeClient.instanzen[-1]
        c.on_connect_fail(c, None)
        z = self.m.abrufen(0, 0)["monitor"]
        self.assertEqual(z["zustand"], "verbindet")
        self.assertIn("nicht erreichbar", z["letzter_fehler"])
        c.verbinde("Not authorized")
        z = self.m.abrufen(0, 0)["monitor"]
        self.assertEqual((z["zustand"], z["verbindungen"]), ("unterbrochen", 0))
        self.assertIn("abgelehnt", z["letzter_fehler"])
        c.verbinde()
        c.abo_bestaetigt("Unspecified error")
        z = self.m.abrufen(0, 0)["monitor"]
        self.assertEqual((z["zustand"], z["abonniert"]), ("verbunden", False))
        self.assertIn("Abonnement vom Broker abgelehnt", z["letzter_fehler"])

    def test_m10_keine_veroeffentlichung(self):
        c = self.verbunden()
        for i in range(5):
            c.sende(f"{BASIS}/team1/hallenbad/steuerung/pumpe", b"1", qos=1)
        c.trenne()
        c.verbinde()
        self.m.stoppen(2)
        # FakeClient hält publish/will_set fest, auch wenn ein Rückruf die AssertionError abfangen würde
        for client in FakeClient.instanzen:
            self.assertFalse(client.hat("publish") or client.hat("will_set"))
        quelltext = (_pfad.SRC / "dozent" / "monitor.py").read_text(encoding="utf-8")
        code = "\n".join(z for z in quelltext.splitlines() if not z.lstrip().startswith("#"))
        code = re.sub(r'""".*?"""', "", code, flags=re.S)
        for verboten in ("publish", "will_set", "evaluate_js", "webview", "open(", "write"):
            self.assertNotIn(verboten, code, verboten)
        self.assertFalse([n for n in dir(mm.MqttMonitor) if not n.startswith("_")
                          and any(w in n.lower() for w in ("publi", "send", "befehl"))])


# ------------------------------------------------------------------ M11–M14

class TestThreadsUndEnde(MonitorBasis):
    def test_m11_thread_sicherheit(self):
        c = self.verbunden()
        erzeuger, je = 4, 1500
        gesehen, fehler = [], []
        fertig = threading.Event()

        def erzeugen(nr):
            for i in range(je):
                c.sende(f"{BASIS}/team{nr + 1}/hallenbad/alarm", f"{nr}:{i}".encode())

        def lesen():
            seit = 0
            try:
                while not fertig.is_set() or self.m.abrufen(seit, 0)["ausstehend"]:
                    a = self.m.abrufen(seit, 500)
                    ids = [n["id"] for n in a["nachrichten"]]
                    if ids != sorted(set(ids)) or (ids and ids[0] <= seit):
                        fehler.append(("Reihenfolge", seit, ids[:3]))
                    gesehen.extend(ids)
                    if ids:
                        seit = ids[-1]
            except Exception as e:                                         # pragma: no cover - Fehlerfall
                fehler.append(repr(e))

        leser = threading.Thread(target=lesen)
        leser.start()
        threads = [threading.Thread(target=erzeugen, args=(n,)) for n in range(erzeuger)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        fertig.set()
        leser.join(10)
        self.assertEqual(fehler, [])
        self.assertEqual(len(gesehen), len(set(gesehen)))                    # keine doppelt
        z = self.m.abrufen(0, 0)["monitor"]
        self.assertEqual(z["empfangen"], erzeuger * je)
        self.assertEqual(z["puffer"] + z["verworfen"], erzeuger * je)
        self.assertLessEqual(z["puffer"], 2000)
        self.assertEqual(self.m.abrufen(0, 0)["letzte_id"], erzeuger * je)

    def test_m12_sauberes_beenden(self):
        c = self.verbunden()
        c.sende(f"{BASIS}/team1/hallenbad/alarm", b"geheim")
        self.assertTrue(self.m.stoppen(2))
        self.assertTrue(c.hat("disconnect") and c.hat("loop_stop"))
        a = self.m.abrufen(0, 500)
        self.assertEqual((a["nachrichten"], a["monitor"]["zustand"], a["monitor"]["puffer"]), ([], "gestoppt", 0))
        c.sende(f"{BASIS}/team1/hallenbad/alarm", b"zu spaet")              # Rückruf nach dem Ende: verworfen
        c.verbinde()
        self.assertEqual(self.m.abrufen(0, 500)["nachrichten"], [])
        self.assertEqual(self.m.abrufen(0, 0)["monitor"]["zustand"], "gestoppt")
        self.assertFalse([t for t in threading.enumerate() if t.name == "mqtt-monitor-stopp"])
        self.assertTrue(self.m.stoppen(1))                                   # zweites Beenden harmlos

    def test_m12_beenden_mit_haengendem_paho_thread(self):
        c = self.verbunden()
        c.loop_stop_dauer = 1.5
        start = time.monotonic()
        self.assertFalse(self.m.stoppen(0.2))                                # meldet «nicht rechtzeitig»
        self.assertLess(time.monotonic() - start, 1.0)
        self.assertTrue(warte(lambda: c.hat("loop_stop"), 5))

    def test_m13_ungewoehnliche_payloads(self):
        c = self.verbunden()
        lang = b"a" + "ä".encode() * 1500                                    # 3001 Bytes, Schnitt im Zeichen
        faelle = [(b"", "", "leer", False), (b"\xff\xfe\x00\x01", "ff fe 00 01", "binaer", False),
                  (b"\x00\x01text", "00 01 74 65 78 74", "binaer", False),
                  ("Zeile 1\nZeile\t2".encode(), "Zeile 1\nZeile\t2", "text", False),
                  (b"<script>alert(1)</script>", "<script>alert(1)</script>", "text", False),
                  ("Grüsse – 😀".encode(), "Grüsse – 😀", "text", False),
                  (lang, "a" + "ä" * 1023, "text", True), (b"a" * 5000, "a" * 2048, "text", True),
                  (bytes(range(256)), " ".join(f"{b:02x}" for b in range(64)), "binaer", True)]
        for payload, *_ in faelle:
            c.sende(f"{BASIS}/team1/hallenbad/alarm", payload)
        liste = self.alle()[0]
        for n, (payload, text, art, gekuerzt) in zip(liste, faelle):
            with self.subTest(payload=payload[:20]):
                self.assertEqual((n["payload"], n["payload_art"], n["gekuerzt"], n["bytes"]),
                                 (text, art, gekuerzt, len(payload)))
        c.sende(b"Kurs-AP53/team1/\xff\xfe", b"1")                          # ungültiges UTF-8 im Topic
        c.sende(f"{BASIS}/team1/" + "x" * 800, b"1")                         # sehr langes Topic
        n1, n2 = self.alle(liste[-1]["id"])[0]
        self.assertEqual((n1["team"], n1["topic"]), (1, "Kurs-AP53/team1/\ufffd\ufffd"))
        self.assertEqual(len(n2["topic"]), mm.MAX_TOPIC_ZEICHEN + 1)
        c.on_message(c, None, object())                                       # defekte Nachricht: kein Absturz
        self.assertEqual(self.m.abrufen(0, 0)["monitor"]["empfangen"], len(faelle) + 2)
        json.dumps(self.alle()[1])

    def test_m14_abfrage_blockiert_nicht(self):
        c = self.verbunden()
        c.loop_stop_dauer = 2.0                                              # langsames Ende der alten Verbindung
        start = time.monotonic()
        self.m.konfigurieren(dict(KONFIG, basis="Andere-Basis"))             # Wechsel kehrt sofort zurück
        self.assertLess(time.monotonic() - start, 0.5)
        neu = FakeClient.instanzen[-1]
        stopp = threading.Event()

        def flut():
            while not stopp.is_set():
                neu.sende("Andere-Basis/team1/hallenbad/alarm", b"1")

        t = threading.Thread(target=flut)
        neu.verbinde()
        t.start()
        try:
            dauern = []
            for _ in range(50):
                s = time.perf_counter()
                self.m.abrufen(0, 500)
                dauern.append(time.perf_counter() - s)
        finally:
            stopp.set()
            t.join()
        self.assertLess(max(dauern), 0.25, max(dauern))
        self.assertTrue(warte(lambda: c.hat("loop_stop"), 5))

    def test_m14_echtes_paho_ohne_broker(self):
        """Echter Paho-Thread gegen 127.0.0.1:1 (lokal, nicht erreichbar): kein Warten, sauberes Ende."""
        m = mm.MqttMonitor()
        try:
            start = time.monotonic()
            self.assertTrue(m.konfigurieren({"host": "127.0.0.1", "port": 1, "basis": "AP53-offline"}))
            self.assertLess(time.monotonic() - start, 0.5)
            self.assertTrue(warte(lambda: m.abrufen(0, 0)["monitor"]["letzter_fehler"] is not None, 10))
            z = m.abrufen(0, 0)["monitor"]
            self.assertEqual((z["zustand"], z["verbindungen"], z["client_id"]),
                             ("verbindet", 0, topics.dozent_client_id("AP53-offline")))
            paho_threads = [t for t in threading.enumerate() if t.name.startswith("paho-mqtt-client-ga-dz-")]
            self.assertEqual(len(paho_threads), 1)
        finally:
            self.assertTrue(m.stoppen(mm.STOPP_WARTEN_S))
        self.assertTrue(warte(lambda: not any(t.is_alive() for t in paho_threads), 5))


# ------------------------------------------------------------------ M15

class TestKonfiguration(MonitorBasis):
    def test_ohne_broker_aus(self):
        self.assertEqual(self.m.abrufen(0, 0)["monitor"]["zustand"], "aus")
        self.assertFalse(self.m.konfigurieren(None))
        self.assertEqual(FakeClient.instanzen, [])

    def test_m15_gleiche_angaben_keine_neue_sitzung(self):
        self.verbunden()
        sitzung = self.m.abrufen(0, 0)["monitor"]["sitzung"]
        self.assertFalse(self.m.konfigurieren(dict(KONFIG)))
        self.assertEqual(len(FakeClient.instanzen), 1)
        self.assertEqual(self.m.abrufen(0, 0)["monitor"]["sitzung"], sitzung)

    def test_m15_wechsel_leert_puffer_und_verbindet_neu(self):
        alt = self.verbunden()
        alt.sende(f"{BASIS}/team1/hallenbad/alarm", b"alt")
        sitzung = self.m.abrufen(0, 0)["monitor"]["sitzung"]
        for neu_konfig in (dict(KONFIG, basis="Kurs-Neu"), dict(KONFIG, basis="Kurs-Neu", port=1884),
                           dict(KONFIG, basis="Kurs-Neu", port=1884, host="10.0.0.9")):
            with self.subTest(neu=neu_konfig):
                self.assertTrue(self.m.konfigurieren(neu_konfig))
                a = self.m.abrufen(0, 500)
                self.assertEqual((a["nachrichten"], a["monitor"]["puffer"], a["monitor"]["zustand"]),
                                 ([], 0, "verbindet"))
                self.assertGreater(a["monitor"]["sitzung"], sitzung)
                sitzung = a["monitor"]["sitzung"]
        self.assertTrue(warte(lambda: alt.hat("disconnect") and alt.hat("loop_stop"), 5))
        neu = FakeClient.instanzen[-1]
        self.assertEqual(neu.client_id, topics.dozent_client_id("Kurs-Neu"))
        self.assertIn(("connect_async", "10.0.0.9", 1884, mm.KEEPALIVE), neu.aufrufe)
        alt.sende(f"{BASIS}/team1/hallenbad/alarm", b"spaet")                # alte Sitzung: verworfen
        alt.verbinde()
        neu.verbinde()
        neu.sende("Kurs-Neu/team2/hallenbad/alarm", b"neu")
        liste, a = self.alle()
        self.assertEqual([(n["payload"], n["team"]) for n in liste], [("neu", 2)])
        self.assertEqual((a["monitor"]["verbindungen"], a["monitor"]["basis"]), (1, "Kurs-Neu"))
        self.assertGreater(liste[0]["id"], 1)                                 # id steigt über Sitzungen
        self.assertEqual(self.m.abrufen(1, 500)["uebersprungen"], 0)          # Wechsel ist keine Lücke

    def test_m15_ausschalten(self):
        c = self.verbunden()
        self.assertTrue(self.m.konfigurieren(None))
        self.assertEqual(self.m.abrufen(0, 0)["monitor"]["zustand"], "aus")
        self.assertTrue(warte(lambda: c.hat("loop_stop"), 5))

    def test_ungueltige_konfiguration_abgelehnt(self):
        with self.assertRaises(ValueError):
            self.m.konfigurieren({"host": "::1", "port": 1883, "basis": BASIS})
        self.assertEqual(FakeClient.instanzen, [])


# ------------------------------------------------------------------ M16 API, App, Oberfläche

class TestApiUndApp(unittest.TestCase):
    def setUp(self):
        FakeClient.instanzen = []
        self._tmp = tempfile.TemporaryDirectory(prefix="ap53_")
        self.ordner = Path(self._tmp.name)
        self.v, _ = MappingVerwaltung.oeffnen(self.ordner / "dozent.db")
        self.monitor = mm.MqttMonitor(client_klasse=FakeClient)
        self.api = DozentenApi(self.v, teams=TeamVerwaltung(self.v.db), monitor=self.monitor)

    def tearDown(self):
        self.monitor.stoppen(2)
        self._tmp.cleanup()

    def e11(self, antwort, ok=True):
        self.assertEqual(set(antwort), {"ok", "daten", "fehler"})
        self.assertIs(antwort["ok"], ok, antwort)
        json.dumps(antwort)
        return antwort["daten"]

    def test_abrufen_e11(self):
        d = self.e11(self.api.monitor_abrufen())
        self.assertEqual((d["nachrichten"], d["monitor"]["zustand"]), ([], "aus"))
        d = self.e11(self.api.monitor_abrufen(0, 0))
        self.assertEqual(d["monitor"]["abruf_max"], 500)
        for args in ((-1, 5), (0, "x"), (True, 1)):
            self.assertEqual(self.e11(self.api.monitor_abrufen(*args), ok=False)["art"], "eingabe")
        self.assertEqual(self.e11(self.api.monitor_abrufen(0, 1, 2), ok=False)["art"], "eingabe")
        ohne = DozentenApi(self.v, teams=TeamVerwaltung(self.v.db))
        self.assertEqual(self.e11(ohne.monitor_abrufen(), ok=False)["art"], "nicht_verfuegbar")

    def test_broker_speichern_verbindet_sofort_neu(self):
        self.e11(self.api.broker_speichern("10.0.0.5", 1883, "Kurs-A"))
        self.assertEqual(len(FakeClient.instanzen), 1)
        c = FakeClient.instanzen[0]
        self.assertEqual(c.client_id, topics.dozent_client_id("Kurs-A"))
        c.verbinde()
        c.sende("Kurs-A/team1/hallenbad/alarm", b"1")
        self.assertEqual(len(self.e11(self.api.monitor_abrufen())["nachrichten"]), 1)
        self.e11(self.api.broker_speichern("10.0.0.5", 1883, "Kurs-A"))           # unverändert: bleibt verbunden
        self.assertEqual(len(FakeClient.instanzen), 1)
        self.e11(self.api.broker_speichern("10.0.0.5", 1883, "x" * 32))           # neue Basis (S5: bis 32)
        self.assertEqual(len(FakeClient.instanzen), 2)
        d = self.e11(self.api.monitor_abrufen())
        self.assertEqual((d["nachrichten"], d["monitor"]["basis"]), ([], "x" * 32))
        self.assertTrue(warte(lambda: c.hat("loop_stop"), 5))
        self.e11(self.api.broker_speichern("::1", 1883, "Kurs-B"), ok=False)      # ungültig: nichts ändert sich
        self.assertEqual(len(FakeClient.instanzen), 2)

    def test_monitorfehler_verhindert_speichern_nicht(self):
        with mock.patch.object(self.monitor, "konfigurieren", side_effect=RuntimeError("defekt")), \
                self.assertLogs("dozent.api", "ERROR"):
            self.e11(self.api.broker_speichern("10.0.0.5", 1883, "Kurs-A"))
        self.assertEqual(self.v.db.broker_laden()["basis"], "Kurs-A")

    def test_vorbereiten_startet_noch_nicht(self):
        self.v.db.broker_speichern("10.0.0.5", 1883, "Kurs-A")
        with mock.patch.object(app, "MqttMonitor", lambda: mm.MqttMonitor(client_klasse=FakeClient)):
            _, api, _ = app.vorbereiten(self.ordner / "dozent.db")
        self.assertIsInstance(api._monitor, mm.MqttMonitor)
        self.assertEqual(FakeClient.instanzen, [])
        app.monitor_starten(api)
        self.assertEqual(len(FakeClient.instanzen), 1)
        app.monitor_herunterfahren(api)
        self.assertTrue(FakeClient.instanzen[0].hat("loop_stop"))
        self.assertEqual(api.monitor_abrufen()["daten"]["monitor"]["zustand"], "gestoppt")

    def test_app_startet_und_beendet_monitor(self):
        self.v.db.broker_speichern("10.0.0.5", 1883, "Kurs-A")
        appdaten = self.ordner / "appdaten"
        logger = {n: (list(logging.getLogger(n).handlers), logging.getLogger(n).level, logging.getLogger(n).propagate)
                  for n in app.EIGENE_LOGGER}
        formatter = [(h, h.formatter) for h in logging.getLogger("pywebview").handlers]
        reihenfolge = []
        start = mock.Mock(side_effect=lambda **k: reihenfolge.append(len(FakeClient.instanzen)))
        try:
            with mock.patch.dict(os.environ, {"LOCALAPPDATA": str(appdaten)}), \
                    mock.patch.object(app, "MqttMonitor", lambda: mm.MqttMonitor(client_klasse=FakeClient)), \
                    mock.patch.object(webview, "create_window", mock.Mock()), \
                    mock.patch.object(webview, "start", start), contextlib.redirect_stderr(io.StringIO()):
                code = app.main(["--db", str(self.ordner / "dozent.db")])
        finally:
            for name, (h, stufe, weiter) in logger.items():
                logging.getLogger(name).handlers[:] = h
                logging.getLogger(name).setLevel(stufe)
                logging.getLogger(name).propagate = weiter
            for h, f in formatter:
                h.setFormatter(f)
        self.assertEqual(code, 0)
        self.assertEqual(reihenfolge, [1])                                    # vor dem Fenster verbunden
        c = FakeClient.instanzen[0]
        self.assertTrue(c.hat("disconnect") and c.hat("loop_stop"))           # nach dem Fenster beendet
        log = (appdaten / "Transferarbeit-GA" / "dozent" / "dozent.log").read_text(encoding="utf-8")
        self.assertIn("MQTT-Monitor verbindet mit 10.0.0.5:1883", log)
        self.assertIn("MQTT-Monitor beendet", log)

    def test_oberflaeche_statisch(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="reiter-monitor"', html)
        self.assertIn('<script src="monitor.js" defer></script>', html)
        self.assertIn('id="mon-pause"', html)
        for spalte in ("Zeit", "Team", "Art", "Topic", "Payload", "QoS", "Retained"):
            self.assertIn(f'<th scope="col">{spalte}</th>', html)
        js = (WEB / "monitor.js").read_text(encoding="utf-8")
        for verboten in ("innerHTML", "outerHTML", "insertAdjacentHTML", "eval(", "new Function", "document.write"):
            self.assertNotIn(verboten, js)
        aufrufe = set(re.findall(r'rufe\("([a-z_]+)"', js))
        self.assertEqual(aufrufe, {"monitor_abrufen"})                       # keine sendende Methode
        self.assertIn("const ABFRAGE_MS = 1000;", js)                         # E6
        self.assertIn("mon.pause ? 0 : 500", js)
        self.assertIn("setTimeout(abfrageUndPlanen, ABFRAGE_MS)", js)
        self.assertNotIn("setInterval", js)
        css = (WEB / "style.css").read_text(encoding="utf-8")
        self.assertIn('body[data-bereich="monitor"] .monitor', css)


if __name__ == "__main__":
    unittest.main()

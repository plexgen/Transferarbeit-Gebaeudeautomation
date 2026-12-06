"""
AP5.3: MQTT-Monitor der Dozenten-Anwendung mit echtem Paho 2.2.0 und einer eigenen Mosquitto-Instanz.

Nicht Teil der Offline-Regression. Nur mit Umgebungsvariable:
    AP53_IT_MOSQUITTO   Pfad zu mosquitto.exe
    AP53_IT_BERICHT     optional: Datei für Messwerte (JSON)

Vorgaben AP5.3:
- ausschliesslich 127.0.0.1:1883; ist der Port belegt, wird das Modul übersprungen (kein fremder Broker);
- eigene Instanz: lauscht nur auf 127.0.0.1, anonym, ohne Persistenz, Konfiguration und Log im Temp-Ordner;
- eigene Topics (zufällige Topic-Basis «AP53-IT-<hex>») und damit eigene Client-ID ga-dz-<hash>; der Sender hat die
  Client-ID «ap53-it-pub-<hex>»; keine Steuer-Topics (…/set, …/steuerung/…);
- Aufräumen: retained Testmeldungen werden gelöscht, Clients getrennt, die Instanz am Ende beendet.
Fälle: R1 Empfang mit QoS 0/1/2, retained und nicht retained, ungewöhnliche Payloads, Team-Zuordnung;
R2 Unterbruch und Wiederverbindung (Broker beendet und auf demselben Port neu gestartet); R3 keine Veröffentlichung
des Monitors (Mosquitto-Protokoll mit log_type all); R4 sauberes Beenden.
"""

import json
import os
import secrets
import socket
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path

import _pfad  # noqa: F401
import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

from common import topics
from dozent import monitor as mm

HOST, PORT = "127.0.0.1", 1883
MOSQUITTO = os.environ.get("AP53_IT_MOSQUITTO", "").strip()
BERICHT = os.environ.get("AP53_IT_BERICHT", "").strip()
MESSWERTE = {}


def warte_bis(bedingung, timeout=10.0, schritt=0.02):
    ende = time.monotonic() + timeout
    while time.monotonic() < ende:
        if bedingung():
            return True
        time.sleep(schritt)
    return bedingung()


def erreichbar():
    try:
        with socket.create_connection((HOST, PORT), timeout=0.2):
            return True
    except OSError:
        return False


def setUpModule():
    if not MOSQUITTO:
        raise unittest.SkipTest("AP53_IT_MOSQUITTO nicht gesetzt – kein realer MQTT-Test")
    if not Path(MOSQUITTO).is_file():
        raise unittest.SkipTest("AP53_IT_MOSQUITTO zeigt auf keine Datei")
    if erreichbar():
        raise unittest.SkipTest("127.0.0.1:1883 ist bereits belegt – fremder Broker wird nicht verwendet")


def tearDownModule():
    if BERICHT and MESSWERTE:
        Path(BERICHT).write_text(json.dumps(MESSWERTE, ensure_ascii=False, indent=1), encoding="utf-8")


class Instanz:
    """Eigene Mosquitto-Instanz auf 127.0.0.1:1883 (anonym, ohne Persistenz, Log mit allen Paketen)."""

    def __init__(self, test):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap53_mosquitto_")
        test.addCleanup(self._tmp.cleanup)
        ordner = Path(self._tmp.name)
        self.log = ordner / "mosquitto.log"
        self.konf = ordner / "mosquitto.conf"
        self.konf.write_text(f"listener {PORT} {HOST}\nallow_anonymous true\npersistence false\n"
                             f"log_dest file {self.log.as_posix()}\nlog_type all\nlog_timestamp true\n"
                             "connection_messages true\n", encoding="utf-8")
        self.prozess = None
        test.addCleanup(self.beenden)

    def starten(self):
        self.prozess = subprocess.Popen([MOSQUITTO, "-c", str(self.konf)], stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL,
                                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if not warte_bis(erreichbar, 10):
            raise RuntimeError("Mosquitto-Instanz auf 127.0.0.1:1883 nicht erreichbar")
        return self

    def beenden(self):
        if self.prozess is not None and self.prozess.poll() is None:
            self.prozess.terminate()
            self.prozess.wait(10)
        warte_bis(lambda: not erreichbar(), 5)

    def text(self):
        return self.log.read_text(encoding="utf-8", errors="replace") if self.log.exists() else ""


class Sender:
    """Testclient, der nur auf Topics der eigenen Basis sendet."""

    def __init__(self, basis):
        self.basis = basis
        self.client = mqtt.Client(CallbackAPIVersion.VERSION2, client_id="ap53-it-pub-" + secrets.token_hex(3))
        self.client.connect(HOST, PORT, keepalive=30)
        self.client.loop_start()
        self.retained = set()

    def senden(self, rel, payload, qos=0, retain=False):
        topic = f"{self.basis}/{rel}"
        assert "/set" not in topic and "/steuerung/" not in topic
        info = self.client.publish(topic, payload, qos=qos, retain=retain)
        info.wait_for_publish(5)
        if retain:
            self.retained.add(topic)

    def aufraeumen(self):
        for topic in self.retained:                                         # retained Testmeldungen löschen
            self.client.publish(topic, b"", qos=1, retain=True).wait_for_publish(5)
        self.client.disconnect()
        self.client.loop_stop()


class TestMonitorMitMosquitto(unittest.TestCase):
    def setUp(self):
        self.basis = "AP53-IT-" + secrets.token_hex(3)
        self.instanz = Instanz(self).starten()
        self.monitor = mm.MqttMonitor()
        self.addCleanup(self.monitor.stoppen)

    def zustand(self):
        return self.monitor.abrufen(0, 0)["monitor"]

    def alle(self):
        liste, seit = [], 0
        while True:
            a = self.monitor.abrufen(seit, 500)
            liste += a["nachrichten"]
            if a["nachrichten"]:
                seit = a["nachrichten"][-1]["id"]
            if not a["weitere"]:
                return liste

    def verbinden(self):
        start = time.monotonic()
        self.monitor.konfigurieren({"host": HOST, "port": PORT, "basis": self.basis})
        self.assertLess(time.monotonic() - start, 0.5)                     # kehrt sofort zurück
        self.assertTrue(warte_bis(lambda: self.zustand()["abonniert"], 10), self.zustand())
        return time.monotonic() - start

    def test_r1_bis_r4(self):
        sender = Sender(self.basis)
        self.addCleanup(sender.aufraeumen)
        sender.senden("team1/simulator/status", b"online", qos=1, retain=True)    # vor dem Monitor: retained
        MESSWERTE["verbindungsaufbau_s"] = round(self.verbinden(), 3)
        cid = topics.dozent_client_id(self.basis)
        self.assertEqual(self.zustand()["client_id"], cid)

        # R1 Empfang
        # (relatives Topic, Payload, QoS, retain, erwartete Art, Payload-Art); jedes Topic nur einmal, weil MQTT die
        # Reihenfolge nur je Topic und QoS zusichert, nicht über verschiedene QoS-Stufen hinweg
        faelle = [("team1/hallenbad/wetter/temp", b"21.5", 0, False, "simulator", "text"),
                  ("team2/hallenbad/wasser/ph", b"7.1", 1, False, "simulator", "text"),
                  ("team10/hallenbad/energie/pv", b"3.3", 2, False, "simulator", "text"),
                  ("team3/bridge/status", b"online", 1, True, "online", "text"),
                  ("team4/Licht/Buero/status", b"1", 2, False, "bridge_status", "text"),
                  ("team5/hallenbad/alarm", b"", 0, False, "simulator", "leer"),
                  ("team6/hallenbad/alarm", b"\xff\x00\x01", 1, False, "simulator", "binaer"),
                  ("team7/frei", "Grüsse 😀".encode(), 0, False, "sonstiges", "text")]
        start = time.monotonic()
        for rel, payload, qos, retain, *_ in faelle:
            sender.senden(rel, payload, qos=qos, retain=retain)
        self.assertTrue(warte_bis(lambda: self.zustand()["empfangen"] >= len(faelle) + 1, 10))
        MESSWERTE["empfang_8_nachrichten_s"] = round(time.monotonic() - start, 3)
        liste = self.alle()
        self.assertEqual(len(liste), len(faelle) + 1)
        erste = liste[0]                                                      # retained: beim Abonnieren zuerst
        self.assertEqual((erste["topic"], erste["retained"], erste["qos"], erste["art"], erste["team"]),
                         (f"{self.basis}/team1/simulator/status", True, 1, "online", 1))
        nach_topic = {n["topic"]: n for n in liste[1:]}
        self.assertEqual(len(nach_topic), len(faelle))
        for rel, payload, qos, retain, art, payload_art in faelle:
            with self.subTest(topic=rel):
                n = nach_topic[f"{self.basis}/{rel}"]
                self.assertEqual((n["qos"], n["retained"], n["bytes"], n["art"], n["payload_art"]),
                                 (qos, False, len(payload), art, payload_art))     # live: retain-Flag 0
                self.assertEqual(n["team"], int(rel.split("/")[0][4:]))
        self.assertEqual(nach_topic[f"{self.basis}/team7/frei"]["payload"], "Grüsse 😀")
        self.assertEqual([n["id"] for n in liste], sorted({n["id"] for n in liste}))
        MESSWERTE["reihenfolge_wie_gesendet"] = [n["topic"] for n in liste[1:]] == [
            f"{self.basis}/{f[0]}" for f in faelle]

        # R2 Unterbruch und Wiederverbindung
        self.instanz.beenden()
        self.assertTrue(warte_bis(lambda: self.zustand()["zustand"] == "unterbrochen", 10), self.zustand())
        z = self.zustand()
        self.assertEqual((z["unterbrechungen"], z["abonniert"]), (1, False))
        start = time.monotonic()
        self.instanz.starten()
        self.assertTrue(warte_bis(lambda: self.zustand()["zustand"] == "verbunden" and self.zustand()["abonniert"],
                                  40), self.zustand())
        MESSWERTE["wiederverbindung_nach_neustart_s"] = round(time.monotonic() - start, 3)
        self.assertEqual(self.zustand()["verbindungen"], 2)
        self.assertTrue(warte_bis(sender.client.is_connected, 40))          # Sender verbindet sich selbst neu
        sender.senden("team8/hallenbad/wetter/wind", b"4", qos=1)
        self.assertTrue(warte_bis(lambda: self.alle()[-1]["topic"].endswith("team8/hallenbad/wetter/wind"), 10))

        # R3 keine Veröffentlichung des Monitors
        log = self.instanz.text()
        self.assertIn(f"as {cid} ", log)
        self.assertIn(f"Received SUBSCRIBE from {cid}", log)
        self.assertNotIn(f"Received PUBLISH from {cid}", log)
        self.assertIn(f"Received PUBLISH from {sender.client._client_id.decode()}", log)

        # R4 sauberes Beenden
        start = time.monotonic()
        self.assertTrue(self.monitor.stoppen())
        MESSWERTE["beenden_s"] = round(time.monotonic() - start, 3)
        self.assertTrue(warte_bis(lambda: f"Received DISCONNECT from {cid}" in self.instanz.text(), 5),
                        [z for z in self.instanz.text().splitlines() if cid in z][-5:])
        self.assertNotIn(f"Received PUBLISH from {cid}", self.instanz.text())
        self.assertEqual(self.monitor.abrufen(0, 500)["nachrichten"], [])
        self.assertFalse([t for t in threading.enumerate() if t.name == f"paho-mqtt-client-{cid}" and t.is_alive()])
        MESSWERTE["client_id"] = "ga-dz-<8 Hex>" if len(cid) == 14 else cid


if __name__ == "__main__":
    unittest.main()

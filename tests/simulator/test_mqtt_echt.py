"""
Integrationstest gegen den echten Testbroker test.mosquitto.org (E12).

Verwendet ein eigenes, zufälliges Basis-Topic (ap4test-<zufall>), damit keine Kurs-Topics
berührt werden, und löscht die retained Online-Meldungen am Ende. Wird übersprungen, wenn
der Broker nicht erreichbar ist.
"""

import socket
import subprocess
import sys
import threading
import time
import unittest
import uuid

import _pfad
from common import topics
from common.mqtt_hilfe import MqttVerbindung

BROKER, PORT = "test.mosquitto.org", 1883


def erreichbar():
    try:
        with socket.create_connection((BROKER, PORT), timeout=5):
            return True
    except OSError:
        return False


@unittest.skipUnless(erreichbar(), f"{BROKER}:{PORT} nicht erreichbar")
class TestEchterBroker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.basis = f"ap4test-{uuid.uuid4().hex[:8]}"
        cls.empfangen = []
        cls.lock = threading.Lock()
        cls.beobachter = MqttVerbindung(topics.client_id("dozent", basis=cls.basis, zusatz="test"), BROKER, PORT)
        cls.beobachter.verbinden()
        cls.beobachter.abonnieren(topics.abo_alle_teams(cls.basis), cls._merken)

    @classmethod
    def _merken(cls, topic, payload):
        with cls.lock:
            cls.empfangen.append((time.time(), topic, payload))

    @classmethod
    def tearDownClass(cls):
        for team in (3, 4):
            cls.beobachter.status_melden(topics.online_topic(team, "simulator", cls.basis), b"")  # retained löschen
        time.sleep(1)
        cls.beobachter.trennen()

    def warte(self, topic, payload, sekunden=20, ab=0.0):
        ende = time.time() + sekunden
        while time.time() < ende:
            with self.lock:
                if any(t >= ab and tp == topic and p == payload for t, tp, p in self.empfangen):
                    return True
            time.sleep(0.05)
        return False

    def starten(self, team):
        return subprocess.Popen([sys.executable, "-B", str(_pfad.SIMULATOR), str(team), "--basis", self.basis,
                                 "--intervall", "0.5", "--seed", "7"],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8")

    def test_online_steuerung_und_stopp(self):
        online = topics.online_topic(3, "simulator", self.basis)
        praefix = topics.simulator_praefix(3, self.basis)
        p = self.starten(3)
        try:
            self.assertTrue(self.warte(online, "online"), "kein online")
            erwartet = {f"{praefix}/{pfad}" for pfad in topics.SIMULATOR_MESSWERTE + topics.SIMULATOR_STATUS}

            def alle_da():
                with self.lock:
                    return erwartet <= {tp for _, tp, _ in self.empfangen}
            ende = time.time() + 20
            while time.time() < ende and not alle_da():
                time.sleep(0.05)
            self.assertTrue(alle_da(), "nicht alle 17 Simulator-Topics empfangen")
            jetzt = time.time()
            self.beobachter.publizieren(f"{praefix}/steuerung/heizung", "EIN")
            self.assertTrue(self.warte(f"{praefix}/status/heizung", "EIN", ab=jetzt), "Steuerung wirkt nicht")
            jetzt = time.time()
            p.stdin.write("stop\n")
            p.stdin.flush()
            self.assertEqual(p.wait(15), 0)
            self.assertTrue(self.warte(online, "offline", ab=jetzt), "kein offline beim Stopp")
        finally:
            if p.poll() is None:
                p.kill()

    def test_last_will_bei_hartem_abbruch(self):
        online = topics.online_topic(4, "simulator", self.basis)
        p = self.starten(4)
        try:
            self.assertTrue(self.warte(online, "online"))
            jetzt = time.time()
            p.kill()
            p.wait(10)
            self.assertTrue(self.warte(online, "offline", sekunden=60, ab=jetzt), "Broker sendet keinen Last Will")
        finally:
            if p.poll() is None:
                p.kill()


if __name__ == "__main__":
    unittest.main()

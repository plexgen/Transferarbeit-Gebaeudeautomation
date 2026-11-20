"""Tests für mqtt_hilfe mit einem nachgebildeten Paho-Client (keine Netzwerkverbindung)."""

import unittest
from types import SimpleNamespace

import paho.mqtt.client as mqtt

import _pfad
from common import mqtt_hilfe, topics
from common.mqtt_hilfe import MqttFehler, MqttVerbindung


class Rc:
    def __init__(self, fehler=False, text="Success"):
        self.is_failure = fehler
        self.text = text

    def __str__(self):
        return self.text


class FakeClient:
    """Bildet die verwendeten Teile von paho.mqtt.client.Client nach."""
    verbindung_ablehnen = False
    connect_fehler = None

    def __init__(self, api, client_id):
        self.api, self.client_id = api, client_id
        self.will = None
        self.abos, self.gesendet, self.aufrufe = [], [], []

    def will_set(self, topic, payload, qos, retain):
        self.will = (topic, payload, qos, retain)

    def reconnect_delay_set(self, **k):
        self.aufrufe.append("reconnect_delay_set")

    def connect(self, host, port, keepalive):
        if self.connect_fehler:
            raise self.connect_fehler
        self.aufrufe.append(("connect", host, port, keepalive))

    def loop_start(self):
        self.aufrufe.append("loop_start")
        self.on_connect(self, None, None, Rc(self.verbindung_ablehnen, "Not authorized" if self.verbindung_ablehnen else "Success"), None)

    def loop_stop(self):
        self.aufrufe.append("loop_stop")

    def subscribe(self, topic, qos):
        self.abos.append((topic, qos))
        return mqtt.MQTT_ERR_SUCCESS, 1

    def unsubscribe(self, topic):
        self.aufrufe.append(("unsubscribe", topic))

    def publish(self, topic, payload, qos, retain):
        self.gesendet.append((topic, payload, qos, retain))
        return SimpleNamespace(rc=mqtt.MQTT_ERR_SUCCESS, wait_for_publish=lambda t=None: None)

    def disconnect(self):
        self.aufrufe.append("disconnect")
        self.on_disconnect(self, None, None, Rc(), None)

    # Hilfen für Tests
    def nachricht(self, topic, payload):
        self.on_message(self, None, SimpleNamespace(topic=topic, payload=payload.encode("utf-8")))


def neue_verbindung(**k):
    FakeClient.verbindung_ablehnen = k.pop("ablehnen", False)
    FakeClient.connect_fehler = k.pop("connect_fehler", None)
    return MqttVerbindung(topics.client_id("bridge", 3), "broker.test", client_klasse=FakeClient, **k)


class TestMqttVerbindung(unittest.TestCase):
    def test_verbinden_mit_last_will(self):
        will = topics.online_topic(3, "bridge")
        v = neue_verbindung(will_topic=will)
        v.verbinden(timeout=1)
        c = v._client
        self.assertTrue(v.ist_verbunden)
        self.assertEqual(c.client_id, "B-TGA-23-T-a-team3-bridge")
        self.assertEqual(c.will, (will, "offline", 1, True))
        self.assertIn((will, "online", 1, True), c.gesendet)
        self.assertIn(("connect", "broker.test", 1883, 30), c.aufrufe)

    def test_verbindung_abgelehnt(self):
        v = neue_verbindung(ablehnen=True)
        with self.assertRaises(MqttFehler) as cm:
            v.verbinden(timeout=0.2)
        self.assertIn("abgelehnt", str(cm.exception))
        self.assertIn("loop_stop", v._client.aufrufe)

    def test_broker_nicht_erreichbar(self):
        v = neue_verbindung(connect_fehler=ConnectionRefusedError("verweigert"))
        with self.assertRaises(MqttFehler) as cm:
            v.verbinden()
        self.assertIn("nicht erreichbar", str(cm.exception))

    def test_ungueltige_parameter(self):
        with self.assertRaises(ValueError):
            MqttVerbindung("", "b", client_klasse=FakeClient)
        with self.assertRaises(ValueError):
            MqttVerbindung("id", "b", port=70000, client_klasse=FakeClient)

    def test_abonnieren_und_empfangen(self):
        v = neue_verbindung()
        v.verbinden()
        empfangen = []
        v.abonnieren(topics.abo_team(3), lambda t, p: empfangen.append((t, p)))
        v._client.nachricht("B-TGA-23-T-a/team3/Licht/Kueche/set", " EIN ")
        v._client.nachricht("B-TGA-23-T-a/team4/Licht/Kueche/set", "AUS")   # fremdes Team
        self.assertEqual(empfangen, [("B-TGA-23-T-a/team3/Licht/Kueche/set", "EIN")])
        self.assertEqual(v._client.abos, [("B-TGA-23-T-a/team3/#", 1)])

    def test_fehler_im_rueckruf_stoppt_nicht(self):
        v = neue_verbindung()
        v.verbinden()
        empfangen = []
        v.abonnieren("a/#", lambda t, p: 1 / 0)
        v.abonnieren("a/b", lambda t, p: empfangen.append(p))
        with self.assertLogs("common.mqtt_hilfe", level="ERROR"):
            v._client.nachricht("a/b", "Störung")
        self.assertEqual(empfangen, ["Störung"])

    def test_wiederanlauf_erneuert_abos(self):
        v = neue_verbindung()
        v.verbinden()
        v.abonnieren("a/#", lambda t, p: None)
        v._client.abos.clear()
        v._client.on_disconnect(v._client, None, None, Rc(True, "Verbindung verloren"), None)
        self.assertFalse(v.ist_verbunden)
        v._client.on_connect(v._client, None, None, Rc(), None)      # Paho verbindet erneut
        self.assertTrue(v.ist_verbunden)
        self.assertEqual(v._client.abos, [("a/#", 1)])

    def test_publizieren_qos_und_retain(self):
        v = neue_verbindung()
        v.verbinden()
        self.assertTrue(v.publizieren("x/set", "ON"))
        self.assertTrue(v.status_melden("x/status", "ON"))
        self.assertEqual(v._client.gesendet[-2:], [("x/set", "ON", 1, False), ("x/status", "ON", 1, True)])

    def test_sauber_trennen(self):
        will = topics.online_topic(3, "bridge")
        v = neue_verbindung(will_topic=will)
        v.verbinden()
        self.assertTrue(v.trennen(timeout=1))
        c = v._client
        self.assertEqual(c.gesendet[-1], (will, "offline", 1, True))
        self.assertEqual(c.aufrufe[-2:], ["disconnect", "loop_stop"])
        self.assertFalse(v.ist_verbunden)

    def test_payload_text(self):
        n = SimpleNamespace(payload=b"\xffBad \xc3\xbc ")
        self.assertEqual(mqtt_hilfe.payload_text(n), "�Bad ü")


if __name__ == "__main__":
    unittest.main()

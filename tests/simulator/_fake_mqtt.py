"""Nachgebildeter Paho-Client für Simulator-Tests (keine Netzwerkverbindung)."""

import json
import os
import threading
from types import SimpleNamespace

import paho.mqtt.client as mqtt


class Rc:
    def __init__(self, fehler=False, text="Success"):
        self.is_failure, self.text = fehler, text

    def __str__(self):
        return self.text


class FakeClient:
    """Zeichnet alle Aufrufe auf. Optional zusätzlich als JSON-Zeilen in eine Datei (für Teilprozesse)."""
    ablehnen = False
    protokoll_datei = os.environ.get("AP4_FAKE_LOG")

    def __init__(self, api, client_id):
        self.client_id = client_id
        self.ereignisse = []
        self.will = None
        self._lock = threading.Lock()
        self._log("init", client_id=client_id, pid=os.getpid())

    def _log(self, art, **daten):
        eintrag = {"art": art, **daten}
        with self._lock:
            self.ereignisse.append(eintrag)
            if self.protokoll_datei:
                with open(self.protokoll_datei, "a", encoding="utf-8") as f:
                    f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")

    def will_set(self, topic, payload, qos, retain):
        self.will = (topic, payload, qos, retain)
        self._log("will", topic=topic, payload=payload, qos=qos, retain=retain)

    def reconnect_delay_set(self, **k):
        pass

    def connect(self, host, port, keepalive):
        self._log("connect", host=host, port=port)

    def loop_start(self):
        self._log("loop_start")
        self.on_connect(self, None, None, Rc(self.ablehnen, "Not authorized" if self.ablehnen else "Success"), None)

    def loop_stop(self):
        self._log("loop_stop")

    def subscribe(self, topic, qos):
        self._log("subscribe", topic=topic, qos=qos)
        return mqtt.MQTT_ERR_SUCCESS, 1

    def unsubscribe(self, topic):
        self._log("unsubscribe", topic=topic)

    def publish(self, topic, payload, qos, retain):
        self._log("publish", topic=topic, payload=payload, qos=qos, retain=retain)
        return SimpleNamespace(rc=mqtt.MQTT_ERR_SUCCESS, wait_for_publish=lambda t=None: None)

    def disconnect(self):
        self._log("disconnect")
        self.on_disconnect(self, None, None, Rc(), None)

    # Hilfen für Tests
    def nachricht(self, topic, payload):
        self.on_message(self, None, SimpleNamespace(topic=topic, payload=payload.encode("utf-8")))

    def verbindung_verloren(self):
        self.on_disconnect(self, None, None, Rc(True, "Verbindung verloren"), None)

    def wieder_verbunden(self):
        self.on_connect(self, None, None, Rc(), None)

    def publizierte(self):
        return [e for e in self.ereignisse if e["art"] == "publish"]

"""
Gemeinsame MQTT-Hilfsfunktionen auf Basis von Paho MQTT 2.2.0 (Callback-API Version 2).

- Verbinden mit eindeutiger Client-ID und optionalem Last Will (Online-Status)
- Abonnieren mit Rückruf; Abonnements werden nach einer Wiederverbindung erneuert
- Publizieren mit QoS 1 für Befehle und Zustände; Statusmeldungen retained
- Sauberes Trennen: optional «offline» melden, disconnect(), loop_stop()

Fehler in Rückrufen werden protokolliert und nicht an Paho weitergereicht.
Für Tests kann statt Paho eine eigene Client-Klasse übergeben werden (client_klasse).
"""

import logging
import threading

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

from . import topics

log = logging.getLogger(__name__)

QOS_BEFEHL = 1
QOS_STATUS = 1
RETAIN_STATUS = True
RETAIN_BEFEHL = False
KEEPALIVE = 30


class MqttFehler(RuntimeError):
    """Verbindungs- oder Übertragungsfehler."""


def payload_text(nachricht):
    """Payload einer Paho-Nachricht als Text (UTF-8, ungültige Zeichen ersetzt, ohne Leerzeichen am Rand)."""
    return nachricht.payload.decode("utf-8", errors="replace").strip()


class MqttVerbindung:
    """Dünne, thread-sichere Hülle um einen Paho-Client."""

    def __init__(self, client_id, broker, port=1883, will_topic=None, client_klasse=None,
                 keepalive=KEEPALIVE):
        if not client_id:
            raise ValueError("Client-ID fehlt.")
        if not broker:
            raise ValueError("Broker fehlt.")
        if not 1 <= int(port) <= 65535:
            raise ValueError(f"Port muss zwischen 1 und 65535 liegen (erhalten: {port}).")
        self.client_id = client_id
        self.broker = broker
        self.port = int(port)
        self.keepalive = keepalive
        self.will_topic = will_topic
        self._lock = threading.Lock()
        self._abos = {}               # topic -> (rückruf, qos)
        self._verbunden = threading.Event()
        self._getrennt = threading.Event()
        self.letzter_fehler = None

        klasse = client_klasse or mqtt.Client
        self._client = klasse(CallbackAPIVersion.VERSION2, client_id=client_id)
        if will_topic:
            # Der Broker sendet «offline», wenn die Verbindung unerwartet abbricht (AP1.4, M5).
            self._client.will_set(will_topic, topics.OFFLINE, qos=QOS_STATUS, retain=RETAIN_STATUS)
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        self._client.on_message = self._on_message
        if hasattr(self._client, "reconnect_delay_set"):
            self._client.reconnect_delay_set(min_delay=1, max_delay=30)

    # --- Rückrufe von Paho (laufen im Paho-Thread) ---

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        if getattr(reason_code, "is_failure", False):
            self.letzter_fehler = f"Verbindung abgelehnt: {reason_code}"
            log.warning("MQTT %s: %s", self.client_id, self.letzter_fehler)
            return
        self._getrennt.clear()
        self._verbunden.set()
        with self._lock:
            abos = list(self._abos.items())
        for topic, (_, qos) in abos:   # Wiederanlauf: Abonnements erneuern
            client.subscribe(topic, qos=qos)
        if self.will_topic:
            client.publish(self.will_topic, topics.ONLINE, qos=QOS_STATUS, retain=RETAIN_STATUS)
        log.info("MQTT %s verbunden mit %s:%s", self.client_id, self.broker, self.port)

    def _on_disconnect(self, client, userdata, flags, reason_code, properties=None):
        self._verbunden.clear()
        self._getrennt.set()
        log.info("MQTT %s getrennt: %s", self.client_id, reason_code)

    def _on_message(self, client, userdata, nachricht):
        with self._lock:
            abos = list(self._abos.items())
        for muster, (rueckruf, _) in abos:
            if mqtt.topic_matches_sub(muster, nachricht.topic):
                try:
                    rueckruf(nachricht.topic, payload_text(nachricht))
                except Exception:  # Fehler im Rückruf dürfen Paho nicht stoppen
                    log.exception("Fehler im MQTT-Rückruf für %s", nachricht.topic)

    # --- Öffentliche Schnittstelle ---

    @property
    def ist_verbunden(self):
        return self._verbunden.is_set()

    def verbinden(self, timeout=15):
        """Verbindet und startet den Paho-Thread. Löst MqttFehler aus, wenn keine Verbindung zustande kommt."""
        try:
            self._client.connect(self.broker, self.port, keepalive=self.keepalive)
        except OSError as e:
            raise MqttFehler(f"Broker {self.broker}:{self.port} nicht erreichbar: {e}") from e
        self._client.loop_start()
        if not self._verbunden.wait(timeout):
            self._client.loop_stop()
            raise MqttFehler(self.letzter_fehler or f"Keine Verbindung zu {self.broker}:{self.port} innerhalb {timeout} s.")

    def abonnieren(self, topic, rueckruf, qos=QOS_BEFEHL):
        """Rückruf erhält (topic, payload_text). Wird nach Wiederverbindung automatisch erneuert."""
        with self._lock:
            self._abos[topic] = (rueckruf, qos)
        if self.ist_verbunden:
            rc, _ = self._client.subscribe(topic, qos=qos)
            if rc != mqtt.MQTT_ERR_SUCCESS:
                raise MqttFehler(f"Abonnieren von {topic} fehlgeschlagen (rc={rc}).")

    def abbestellen(self, topic):
        with self._lock:
            self._abos.pop(topic, None)
        if self.ist_verbunden:
            self._client.unsubscribe(topic)

    def publizieren(self, topic, payload, qos=QOS_BEFEHL, retain=RETAIN_BEFEHL):
        """Gibt True zurück, wenn die Nachricht an Paho übergeben wurde."""
        info = self._client.publish(topic, payload, qos=qos, retain=retain)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            log.warning("Publizieren auf %s fehlgeschlagen (rc=%s)", topic, info.rc)
            return False
        return True

    def status_melden(self, topic, payload):
        """Zustandsmeldung: QoS 1, retained."""
        return self.publizieren(topic, payload, qos=QOS_STATUS, retain=RETAIN_STATUS)

    def trennen(self, timeout=5):
        """Meldet bei Last Will zuerst «offline», trennt sauber und beendet den Paho-Thread."""
        if self.will_topic and self.ist_verbunden:
            info = self._client.publish(self.will_topic, topics.OFFLINE, qos=QOS_STATUS, retain=RETAIN_STATUS)
            try:
                info.wait_for_publish(timeout)
            except (RuntimeError, ValueError):
                pass
        self._client.disconnect()
        getrennt = self._getrennt.wait(timeout)
        self._client.loop_stop()
        self._verbunden.clear()
        return getrennt

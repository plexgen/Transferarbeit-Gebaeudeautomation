"""
Reale MQTT-Integrationstests der Bridge mit Eclipse Mosquitto und echtem Paho 2.2.0 (AP7.4f-5).

Nicht Teil der Bridge-Suite (tests/bridge). Alle Brokeradressen kommen ausschliesslich aus Umgebungsvariablen;
ohne BRIDGE_IT_HOST wird das ganze Modul übersprungen. Keine Zugangsdaten (E12/E36: anonymer Broker im eigenen
Netz; Benutzer/Passwort und TLS sind nicht umgesetzt).

    BRIDGE_IT_HOST            IPv4-Adresse des Brokers (eigene Testinstanz: Loopback-Adresse, z. B. die lokale)
    BRIDGE_IT_PORT            Port eines bestehenden Brokers (ohne BRIDGE_IT_MOSQUITTO Pflicht)
    BRIDGE_IT_DNS             DNS-Name, der lokal auf denselben Broker auflöst (optional)
    BRIDGE_IT_DNS_UNGUELTIG   Name, der nicht auflösbar ist, z. B. unter der reservierten Domain .invalid (optional)
    BRIDGE_IT_MOSQUITTO       Pfad zu mosquitto.exe: die Tests starten eigene, isolierte Instanzen mit
                              temporärer Konfiguration («listener <port> <BRIDGE_IT_HOST>», nur Loopback,
                              anonym, ohne Persistenz); nötig für Neustart, gestoppten Broker und Nachstarten
    BRIDGE_IT_ZWISCHENHALT    lokale Loopback-Adresse des TCP-Zwischenhalts für Netzabbrüche (bei eigener
                              Testinstanz Standard BRIDGE_IT_HOST)

Zwei Betriebsarten:
- eigene Testinstanz (BRIDGE_IT_MOSQUITTO gesetzt, BRIDGE_IT_HOST ist eine Loopback-Adresse): alle Fälle;
- bestehender Broker (BRIDGE_IT_HOST/PORT, z. B. der öffentliche Mosquitto-Testbroker): nur Fälle, die den Broker
  nicht steuern müssen; die übrigen werden mit Begründung übersprungen. Jeder Test nutzt einen eigenen, zufälligen
  Topic-Bereich und löscht seine retained Meldungen am Ende; fremde Topics werden weder gelesen noch verändert.

Echt sind: Mosquitto, Paho, MqttKanal, Bridge-Lebenszyklus. Ersetzt ist nur die KNX-Schnittstelle im
Lebenszyklus-Fall (startet nie, keine KNX-Verbindung). Ein kleiner TCP-Zwischenhalt im Testprozess erzeugt
unerwartete Verbindungsabbrüche, ohne den Broker anzuhalten. Fall 5 (DNS später verfügbar) ersetzt nur die
Namensauflösung (socket.getaddrinfo); Broker und Paho sind echt.
"""

import asyncio
import ipaddress
import logging
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import _pfad
import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion
from xknx import XKNX
from xknx.exceptions import CommunicationError
from xknx.io import ConnectionConfig

from bridge.lebenszyklus import Bridge
from bridge.mqtt_kanal import MqttKanal
from common import konfiguration as konf
from common import topics

HOST = os.environ.get("BRIDGE_IT_HOST", "").strip()
PORT_EXTERN = os.environ.get("BRIDGE_IT_PORT", "").strip()
DNS = os.environ.get("BRIDGE_IT_DNS", "").strip()
DNS_UNGUELTIG = os.environ.get("BRIDGE_IT_DNS_UNGUELTIG", "").strip()
MOSQUITTO = os.environ.get("BRIDGE_IT_MOSQUITTO", "").strip()
TEAM = 9

EIGENE_INSTANZ = bool(MOSQUITTO)
GRUND_INSTANZ = "nur mit eigener Testinstanz (BRIDGE_IT_MOSQUITTO), weil der Broker gesteuert werden muss"
# Lokale Adresse des TCP-Zwischenhalts (Netzabbruch ohne Brokersteuerung); bei eigener Instanz deren Adresse
ZWISCHENHALT = os.environ.get("BRIDGE_IT_ZWISCHENHALT", "").strip() or (HOST if EIGENE_INSTANZ else "")
GRUND_ZWISCHENHALT = "BRIDGE_IT_ZWISCHENHALT (lokale Loopback-Adresse) nicht gesetzt"
SPIELRAUM_S = 0.5 if EIGENE_INSTANZ else 3.0     # Laufzeiten über einen entfernten, gemeinsam genutzten Broker
WETTLAUF = []                          # (Verzögerung, verbunden vor beenden, Verbindungen über den Zwischenhalt)


def tearDownModule():
    if os.environ.get("BRIDGE_IT_BERICHT") and WETTLAUF:
        for verzoegerung, verbunden, verbindungen in WETTLAUF:
            print(f"WETTLAUF verzoegerung={verzoegerung:.2f}s verbunden_vor_beenden={verbunden} "
                  f"verbindungen={verbindungen}", file=sys.stderr)


def setUpModule():
    if not HOST:
        raise unittest.SkipTest("BRIDGE_IT_HOST nicht gesetzt – keine realen MQTT-Tests")
    try:
        ipaddress.IPv4Address(HOST)
    except ValueError:
        raise unittest.SkipTest("BRIDGE_IT_HOST muss eine IPv4-Adresse sein") from None
    if EIGENE_INSTANZ:
        if not ipaddress.IPv4Address(HOST).is_loopback:
            raise unittest.SkipTest("eigene Testinstanz nur auf einer Loopback-Adresse (isoliert)")
        if not Path(MOSQUITTO).is_file():
            raise unittest.SkipTest("BRIDGE_IT_MOSQUITTO zeigt auf keine Datei")
    elif not PORT_EXTERN.isdigit():
        raise unittest.SkipTest("ohne eigene Testinstanz ist BRIDGE_IT_PORT nötig")
    if ZWISCHENHALT and not ipaddress.IPv4Address(ZWISCHENHALT).is_loopback:
        raise unittest.SkipTest("BRIDGE_IT_ZWISCHENHALT muss eine Loopback-Adresse sein")


# ------------------------------------------------------------------
# Hilfen: Mosquitto-Testinstanz, Beobachter, TCP-Zwischenhalt, Schleife
# ------------------------------------------------------------------

def freier_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]


def warte_bis(bedingung, timeout=10.0, schritt=0.02):
    ende = time.monotonic() + timeout
    while time.monotonic() < ende:
        if bedingung():
            return True
        time.sleep(schritt)
    return bedingung()


def basis():
    return "IT-" + secrets.token_hex(3)                 # eigener Topic-Bereich je Test (gemeinsamer Broker)


class Testinstanz:
    """Isolierte Mosquitto-Instanz: lauscht nur auf HOST (Loopback), anonym, ohne Persistenz, Log im Temp-Ordner."""

    def __init__(self, test, port=None):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap74f5_mosquitto_")
        test.addCleanup(self._tmp.cleanup)
        self.ordner = Path(self._tmp.name)
        self.port = port or freier_port()
        self.log = self.ordner / "mosquitto.log"
        self.konf = self.ordner / "mosquitto.conf"
        self.konf.write_text(
            f"listener {self.port} {HOST}\nallow_anonymous true\npersistence false\n"
            f"log_dest file {self.log.as_posix()}\nlog_type error\nlog_type warning\nlog_type notice\n"
            "log_type information\nlog_timestamp true\nconnection_messages true\n", encoding="utf-8")
        self.prozess = None
        test.addCleanup(self.stoppen)

    def starten(self):
        assert self.prozess is None or self.prozess.poll() is not None
        self.prozess = subprocess.Popen([MOSQUITTO, "-c", str(self.konf)], stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL,
                                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if not warte_bis(self.erreichbar, 10):
            raise RuntimeError("Mosquitto-Testinstanz nicht erreichbar")
        return self

    def erreichbar(self):
        try:
            with socket.create_connection((HOST, self.port), timeout=0.2):
                return True
        except OSError:
            return False

    def stoppen(self):
        """Abruptes Ende (TerminateProcess): Clients sehen einen Verbindungsabbruch."""
        if self.prozess is not None and self.prozess.poll() is None:
            self.prozess.kill()
            self.prozess.wait(10)
        warte_bis(lambda: not self.erreichbar(), 5)

    def verbindungen_von(self, client_id):
        text = self.log.read_text(encoding="utf-8", errors="replace") if self.log.exists() else ""
        return sum(1 for z in text.splitlines() if "New client connected" in z and f" as {client_id} " in z)


class Beobachter:
    """Echter Paho-Client, der den Online-Status der Bridge (retained) und Statusmeldungen mitschreibt."""

    def __init__(self, test, port, b, rel_status=None):
        self.meldungen, self._lock = [], threading.Lock()
        self.themen = [topics.online_topic(TEAM, "bridge", b)]
        if rel_status:
            self.themen.append(topics.status_topic(TEAM, rel_status, b))
        self.client = mqtt.Client(CallbackAPIVersion.VERSION2, client_id="it-beob-" + secrets.token_hex(4))
        self.client.on_connect = lambda c, u, f, rc, p=None: [c.subscribe(t, qos=1) for t in self.themen]
        self.client.on_message = self._nachricht
        self.client.reconnect_delay_set(min_delay=1, max_delay=2)
        self.client.connect(HOST, port, keepalive=30)
        self.client.loop_start()
        test.addCleanup(self.beenden)

    def _nachricht(self, c, u, n):
        with self._lock:
            self.meldungen.append((n.topic, n.payload.decode("utf-8", "replace"), bool(n.retain), time.monotonic()))

    def online_status(self):
        with self._lock:
            return [m[1] for m in self.meldungen if m[0] == self.themen[0]]

    def seit(self, zeitpunkt):
        with self._lock:
            return [m[1] for m in self.meldungen if m[0] == self.themen[0] and m[3] > zeitpunkt]

    def senden(self, topic, text):
        self.client.publish(topic, text, qos=1).wait_for_publish(5)

    def beenden(self):
        self.client.disconnect()
        self.client.loop_stop()


class Zwischenhalt:
    """
    TCP-Weiterleitung ZWISCHENHALT:port → Broker (HOST:ziel_port) im Testprozess; trennen() bricht alle Verbindungen
    ab (ohne DISCONNECT). Lauscht nur auf der lokalen Loopback-Adresse.
    """

    def __init__(self, test, ziel_port):
        self.ziel = (HOST, ziel_port)
        self.server = socket.create_server((ZWISCHENHALT, 0))
        self.port = self.server.getsockname()[1]
        self.paare, self.angenommen, self._lock = [], 0, threading.Lock()
        threading.Thread(target=self._annehmen, name="it-zwischenhalt", daemon=True).start()
        test.addCleanup(self.schliessen)

    def _annehmen(self):
        while True:
            try:
                a, _ = self.server.accept()
            except OSError:
                return
            try:
                b = socket.create_connection(self.ziel, timeout=2)
            except OSError:
                a.close()
                continue
            with self._lock:
                self.angenommen += 1
                self.paare.append((a, b))
            for von, nach in ((a, b), (b, a)):
                threading.Thread(target=self._pumpen, args=(von, nach), name="it-zwischenhalt-pumpe",
                                 daemon=True).start()

    @staticmethod
    def _pumpen(von, nach):
        try:
            while True:
                daten = von.recv(65536)
                if not daten:
                    break
                nach.sendall(daten)
        except OSError:
            pass
        finally:
            for s in (von, nach):
                try:
                    s.close()
                except OSError:
                    pass

    def trennen(self):
        with self._lock:
            paare, self.paare = self.paare, []
        for a, b in paare:
            for s in (a, b):
                try:
                    s.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                s.close()

    def schliessen(self):
        self.server.close()
        self.trennen()


class Schleife:
    """asyncio-Schleife in eigenem Thread (Stellvertreter der KNX-Schleife für den MQTT-Kanal)."""

    def __init__(self, test):
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, name="it-schleife", daemon=True)
        self.thread.start()
        test.addCleanup(self.beenden)

    def beenden(self):
        if not self.loop.is_closed():
            self.loop.call_soon_threadsafe(self.loop.stop)
            self.thread.join(5)
            self.loop.close()


class Kanal:
    """Echter MqttKanal mit Aufzeichnung von Empfang und Zustand."""

    def __init__(self, test, host, port, b=None, wiederholung_s=0.2, verbindungs_timeout=5, broker_port=None):
        self.b = b or basis()
        test.addCleanup(retained_loeschen, broker_port or port, self.b)               # läuft als letztes
        self.schleife = Schleife(test)
        self.eingaenge, self.zustaende = [], []
        self.kanal = MqttKanal(TEAM, self.b, host, port, self.schleife.loop, empfang=self.eingaenge.append,
                               zustand=self.zustaende.append, wiederholung_s=wiederholung_s,
                               verbindungs_timeout=verbindungs_timeout)
        self.client_id = topics.bridge_client_id(TEAM, self.b)
        test.addCleanup(self.kanal.beenden, 2)

    def paho_threads(self):
        return [t for t in threading.enumerate() if t.name == f"paho-mqtt-client-{self.client_id}" and t.is_alive()]


def retained_loeschen(port, b, rels=("Halle/Licht",)):
    """Eigene retained Meldungen des Testbereichs löschen (leere retained Nachricht); Fehler nur protokollieren."""
    themen = [topics.online_topic(TEAM, "bridge", b)] + [topics.status_topic(TEAM, r, b) for r in rels]
    c = mqtt.Client(CallbackAPIVersion.VERSION2, client_id="it-aufr-" + secrets.token_hex(4))
    try:
        c.connect(HOST, port, keepalive=30)
        c.loop_start()
        for t in themen:
            c.publish(t, b"", qos=1, retain=True).wait_for_publish(5)
        c.disconnect()
    except (OSError, RuntimeError, ValueError) as e:
        logging.getLogger(__name__).info("retained nicht gelöscht (%s)", e)
    finally:
        c.loop_stop()


def eigene_threads():
    namen = ("mqtt-verbinden", "mqtt-stoppen")
    return [t.name for t in threading.enumerate() if t.is_alive() and t.name in namen]


class Basis(unittest.TestCase):
    """Gemeinsamer Broker: eigene Testinstanz je Klasse oder der bestehende Broker aus der Umgebung."""

    @classmethod
    def setUpClass(cls):
        cls._instanz = None
        if EIGENE_INSTANZ:
            cls._instanz = Testinstanz(cls._Aufraeumer(), port=None).starten()
            cls.port = cls._instanz.port
        else:
            cls.port = int(PORT_EXTERN)

    @classmethod
    def tearDownClass(cls):
        if cls._instanz is not None:
            cls._instanz.stoppen()
            cls._instanz._tmp.cleanup()

    class _Aufraeumer:
        def addCleanup(self, *a, **k):                      # Klassen-Instanz räumt in tearDownClass auf
            pass


# ------------------------------------------------------------------
# 1, 2, 7, 10: Verbindung über IPv4 und DNS-Namen, Senden/Empfangen, sauberes Beenden, Wiederholbarkeit
# ------------------------------------------------------------------

class TestVerbindung(Basis):
    def pruefe_betrieb(self, host):
        k = Kanal(self, host, self.port)
        beob = Beobachter(self, self.port, k.b, rel_status="Halle/Licht")
        k.kanal.abos_setzen({"Halle/Licht"})
        k.kanal.starten()
        self.assertTrue(warte_bis(lambda: k.kanal.ist_verbunden), "keine Verbindung")
        self.assertTrue(warte_bis(lambda: "online" in beob.online_status()), "kein «online»")
        beob.senden(topics.set_topic(TEAM, "Halle/Licht", k.b), "ON")              # Empfang über echten Broker
        self.assertTrue(warte_bis(lambda: len(k.eingaenge) == 1))
        self.assertEqual((k.eingaenge[0].rel, k.eingaenge[0].payload), ("Halle/Licht", "ON"))
        from bridge.engine import MqttStatus
        self.assertTrue(k.kanal.status_melden(MqttStatus("Halle/Licht", "OFF", "Test")))
        status = topics.status_topic(TEAM, "Halle/Licht", k.b)
        self.assertTrue(warte_bis(lambda: any(m[0] == status and m[1] == "OFF" for m in beob.meldungen)))
        spaet = Beobachter(self, self.port, k.b, rel_status="Halle/Licht")         # Status ist retained
        self.assertTrue(warte_bis(lambda: any(m[0] == status and m[1] == "OFF" and m[2] for m in spaet.meldungen)))
        self.assertTrue(k.kanal.beenden(2))                                         # 7. sauber
        self.assertEqual(k.kanal.stopp_fehler, ())
        self.assertTrue(warte_bis(lambda: beob.online_status()[-1:] == ["offline"]))
        self.assertTrue(warte_bis(lambda: not k.paho_threads(), 3))
        nachher = Beobachter(self, self.port, k.b)                                  # retained «offline»
        self.assertTrue(warte_bis(lambda: nachher.online_status() == ["offline"]))
        for _ in range(3):                                                          # 10. wiederholt
            self.assertTrue(k.kanal.beenden(1))
        return k

    def test_01_ipv4(self):
        self.pruefe_betrieb(HOST)

    @unittest.skipUnless(DNS, "BRIDGE_IT_DNS nicht gesetzt")
    def test_02_dns_name(self):
        self.pruefe_betrieb(DNS)
        aufgeloest = {a[4][0] for a in socket.getaddrinfo(DNS, self.port, proto=socket.IPPROTO_TCP)}
        self.assertTrue(aufgeloest, "Name nicht aufgelöst")


# ------------------------------------------------------------------
# 3, 4, 5, 12: Fehler bei der Erstverbindung, Wiederholung, spätere Verbindung
# ------------------------------------------------------------------

class TestErstverbindung(Basis):
    @unittest.skipUnless(DNS_UNGUELTIG, "BRIDGE_IT_DNS_UNGUELTIG nicht gesetzt")
    def test_03_dns_name_nicht_aufloesbar(self):
        k = Kanal(self, DNS_UNGUELTIG, self.port)
        k.kanal.starten()
        self.assertTrue(warte_bis(lambda: k.kanal.zaehler["erstverbindung_fehlgeschlagen"] >= 3, 20))
        self.assertEqual(k.kanal.zaehler["erstverbindung_unerwartet"], 0)        # gaierror → MqttFehler
        self.assertEqual(eigene_threads().count("mqtt-verbinden"), 1)             # Thread lebt, nur einer
        self.assertTrue(k.kanal.beenden(2))
        anzahl = k.kanal.zaehler["erstverbindung_fehlgeschlagen"]
        time.sleep(0.6)
        self.assertEqual(k.kanal.zaehler["erstverbindung_fehlgeschlagen"], anzahl)  # kein weiterer Versuch
        self.assertNotIn("mqtt-verbinden", eigene_threads())

    @unittest.skipUnless(EIGENE_INSTANZ, GRUND_INSTANZ)
    def test_04_ip_nicht_erreichbar_dann_erreichbar(self):
        instanz = Testinstanz(self)                                                 # noch nicht gestartet
        k = Kanal(self, HOST, instanz.port)
        k.kanal.starten()
        self.assertTrue(warte_bis(lambda: k.kanal.zaehler["erstverbindung_fehlgeschlagen"] >= 3, 20))
        self.assertFalse(k.kanal.ist_verbunden)
        self.assertTrue(all("fehlgeschlagen" in z.text for z in k.zustaende if not z.verbunden))
        instanz.starten()                                                           # Broker nachträglich erreichbar
        self.assertTrue(warte_bis(lambda: k.kanal.ist_verbunden, 15))
        self.assertEqual(instanz.verbindungen_von(k.client_id), 1)
        self.assertTrue(k.kanal.beenden(2))

    @unittest.skipUnless(DNS_UNGUELTIG, "BRIDGE_IT_DNS_UNGUELTIG nicht gesetzt")
    def test_05_dns_zuerst_nicht_verfuegbar_dann_verfuegbar(self):
        """Namensauflösung ersetzt (zuerst Fehler, dann HOST); Mosquitto und Paho echt."""
        echt, aufrufe = socket.getaddrinfo, []

        def aufloesen(host, *a, **k):
            if host == DNS_UNGUELTIG:
                aufrufe.append(time.monotonic())
                if len(aufrufe) <= 2:
                    raise socket.gaierror(11001, "simuliert: Name vorübergehend nicht auflösbar")
                return echt(HOST, *a, **k)
            return echt(host, *a, **k)
        with mock.patch("socket.getaddrinfo", side_effect=aufloesen):
            k = Kanal(self, DNS_UNGUELTIG, self.port)
            k.kanal.starten()
            self.assertTrue(warte_bis(lambda: k.kanal.ist_verbunden, 15))
        self.assertGreaterEqual(len(aufrufe), 3)                                    # bei jedem Versuch neu aufgelöst
        self.assertEqual(k.kanal.zaehler["erstverbindung_fehlgeschlagen"], 2)
        self.assertTrue(k.kanal.beenden(2))

    def test_12_unerwarteter_fehler_echt(self):
        """Ungültiger Hostname (Label > 63 Zeichen): UnicodeError aus der echten Namensumwandlung, ohne Anfrage."""
        k = Kanal(self, "a" * 64 + "." + HOST, self.port)
        with self.assertLogs("bridge.mqtt_kanal", level="ERROR") as protokoll:
            k.kanal.starten()
            self.assertTrue(warte_bis(lambda: k.kanal.zaehler["erstverbindung_unerwartet"] >= 2, 20))
            self.assertEqual(eigene_threads().count("mqtt-verbinden"), 1)
            self.assertTrue(k.kanal.beenden(2))
        self.assertTrue(any(r.exc_info for r in protokoll.records))                 # mit Stacktrace
        z = k.kanal.zaehler
        self.assertEqual(z["erstverbindung_fehlgeschlagen"], z["erstverbindung_unerwartet"])
        self.assertTrue(any("unerwartetem Fehler" in s.text for s in k.zustaende))
        self.assertNotIn("mqtt-verbinden", eigene_threads())


# ------------------------------------------------------------------
# 6, 8, 9, 11: Neustart, Beenden im getrennten Zustand, unerwarteter Abbruch mit Last Will, Wettlauf
# ------------------------------------------------------------------

@unittest.skipUnless(EIGENE_INSTANZ, GRUND_INSTANZ)
class TestUnterbruch(unittest.TestCase):
    def test_06_mosquitto_neustart(self):
        instanz = Testinstanz(self).starten()
        k = Kanal(self, HOST, instanz.port)
        k.kanal.abos_setzen({"Halle/Licht"})
        k.kanal.starten()
        self.assertTrue(warte_bis(lambda: k.kanal.ist_verbunden))
        vorher = instanz.verbindungen_von(k.client_id)                              # Log wird fortgeschrieben
        instanz.stoppen()
        self.assertTrue(warte_bis(lambda: not k.kanal.ist_verbunden, 10))
        instanz.starten()
        self.assertTrue(warte_bis(lambda: k.kanal.ist_verbunden, 40), "keine Wiederverbindung nach Neustart")
        beob = Beobachter(self, instanz.port, k.b)
        self.assertTrue(warte_bis(lambda: "online" in beob.online_status()))       # neu gemeldet
        beob.senden(topics.set_topic(TEAM, "Halle/Licht", k.b), "ON")              # Abo erneuert
        self.assertTrue(warte_bis(lambda: len(k.eingaenge) == 1))
        self.assertEqual(instanz.verbindungen_von(k.client_id), vorher + 1)         # genau eine Wiederverbindung
        self.assertTrue(k.kanal.beenden(2))

    def test_08_beenden_getrennt_keine_wiederverbindung(self):
        instanz = Testinstanz(self).starten()
        k = Kanal(self, HOST, instanz.port)
        k.kanal.starten()
        self.assertTrue(warte_bis(lambda: k.kanal.ist_verbunden))
        vorher = instanz.verbindungen_von(k.client_id)
        instanz.stoppen()
        self.assertTrue(warte_bis(lambda: not k.kanal.ist_verbunden, 10))
        self.assertTrue(k.paho_threads())                                           # Paho versucht neu zu verbinden
        self.assertTrue(k.kanal.beenden(3))
        self.assertEqual(k.kanal.stopp_fehler, ())
        self.assertTrue(warte_bis(lambda: not k.paho_threads(), 5))                 # Netzwerkthread beendet
        instanz.starten()
        beob = Beobachter(self, instanz.port, k.b)
        time.sleep(5)                                                               # > Wiederverbindungsabstand
        self.assertEqual(instanz.verbindungen_von(k.client_id), vorher)             # keine Wiederverbindung
        self.assertNotIn("online", beob.online_status())
        self.assertFalse(k.kanal.ist_verbunden)


class TestNetzabbruch(Basis):
    """Unerwarteter Netzabbruch über den lokalen TCP-Zwischenhalt; mit eigener Instanz oder externem Broker."""

    def setUp(self):
        if not ZWISCHENHALT:
            self.skipTest(GRUND_ZWISCHENHALT)

    def test_09_unerwarteter_abbruch_last_will_und_wiederverbindung(self):
        zw = Zwischenhalt(self, self.port)
        k = Kanal(self, ZWISCHENHALT, zw.port, broker_port=self.port)
        beob = Beobachter(self, self.port, k.b)
        k.kanal.starten()
        self.assertTrue(warte_bis(lambda: k.kanal.ist_verbunden, 15))
        self.assertTrue(warte_bis(lambda: beob.online_status()[-1:] == ["online"], 15))
        abbruch = time.monotonic()
        zw.trennen()                                                                # Netzunterbruch ohne DISCONNECT
        self.assertTrue(warte_bis(lambda: "offline" in beob.seit(abbruch), 20), "kein Last Will")
        self.assertTrue(warte_bis(lambda: beob.seit(abbruch)[-1:] == ["online"], 40), "keine Wiederverbindung")
        self.assertTrue(k.kanal.ist_verbunden)
        self.assertGreaterEqual(zw.angenommen, 2)
        self.assertGreaterEqual(k.kanal.zaehler["getrennt"], 1)
        self.assertTrue(k.kanal.beenden(5))
        self.assertTrue(warte_bis(lambda: beob.online_status()[-1:] == ["offline"], 15))

    def test_11_wettlauf_reconnect_und_disconnect(self):
        """Beenden zu verschiedenen Zeitpunkten während der Wiederverbindung: danach nie wieder verbunden."""
        for verzoegerung in (0.0, 0.3, 0.6, 0.8, 0.9, 1.0, 1.05, 1.1, 1.2, 1.5, 2.0, 2.2):
            with self.subTest(verzoegerung=verzoegerung):
                zw = Zwischenhalt(self, self.port)
                k = Kanal(self, ZWISCHENHALT, zw.port, broker_port=self.port)
                beob = Beobachter(self, self.port, k.b)
                k.kanal.starten()
                self.assertTrue(warte_bis(lambda: k.kanal.ist_verbunden, 15))
                zw.trennen()
                time.sleep(verzoegerung)
                ende = time.monotonic()
                verbunden_davor, verbindungen_davor = k.kanal.ist_verbunden, zw.angenommen
                self.assertTrue(k.kanal.beenden(5), k.kanal.stopp_fehler)
                WETTLAUF.append((verzoegerung, verbunden_davor, verbindungen_davor))
                time.sleep(0.2)                                                     # Annahme-Thread des Zwischenhalts
                angenommen = zw.angenommen
                self.assertTrue(warte_bis(lambda: not k.paho_threads(), 5))
                time.sleep(2.0 + SPIELRAUM_S)
                self.assertEqual(zw.angenommen, angenommen)                         # keine spätere Verbindung
                self.assertFalse(k.kanal.ist_verbunden)
                self.assertNotIn("online", beob.seit(ende + SPIELRAUM_S))           # kein falscher Online-Status
                self.assertTrue(warte_bis(lambda: beob.online_status()[-1:] == ["offline"], 15))
                zw.schliessen()

    @unittest.skipUnless(DNS_UNGUELTIG, "BRIDGE_IT_DNS_UNGUELTIG nicht gesetzt")
    def test_13_dns_bei_wiederverbindung_erneut_aufgeloest(self):
        """
        Nach einem Netzabbruch löst Paho den Namen bei jedem Wiederverbindungsversuch neu auf; ein vorübergehender
        Auflösungsfehler führt nicht zum dauerhaften Verbindungsverlust. Namensauflösung ersetzt (Name → Zwischenhalt),
        Broker und Paho echt.
        """
        zw = Zwischenhalt(self, self.port)
        echt, aufrufe, ausfall = socket.getaddrinfo, [], [0]

        def aufloesen(host, *a, **k):
            if host == DNS_UNGUELTIG:
                aufrufe.append(time.monotonic())
                if ausfall[0] > 0:
                    ausfall[0] -= 1
                    raise socket.gaierror(11001, "simuliert: Name vorübergehend nicht auflösbar")
                return echt(ZWISCHENHALT, *a, **k)
            return echt(host, *a, **k)
        with mock.patch("socket.getaddrinfo", side_effect=aufloesen):
            k = Kanal(self, DNS_UNGUELTIG, zw.port, broker_port=self.port)
            beob = Beobachter(self, self.port, k.b)
            k.kanal.starten()
            self.assertTrue(warte_bis(lambda: k.kanal.ist_verbunden, 15))
            vorher = len(aufrufe)
            ausfall[0] = 2                                                          # die nächsten zwei Auflösungen
            abbruch = time.monotonic()
            zw.trennen()
            self.assertTrue(warte_bis(lambda: k.kanal.ist_verbunden and beob.seit(abbruch)[-1:] == ["online"], 40),
                            "keine Wiederverbindung nach vorübergehendem Auflösungsfehler")
            self.assertGreaterEqual(len(aufrufe) - vorher, 3)                       # 2 Fehlschläge + Erfolg
            self.assertEqual(ausfall[0], 0)
            self.assertTrue(k.kanal.beenden(5))


class TestAbsturz(Basis):
    def test_09b_last_will_bei_absturz_des_prozesses(self):
        b = basis()
        self.addCleanup(retained_loeschen, self.port, b)
        beob = Beobachter(self, self.port, b)
        kind = _kindprozess_starten(self, self.port, b)
        self.assertTrue(warte_bis(lambda: beob.online_status()[-1:] == ["online"], 20))
        kind.kill()                                                                 # harter Abbruch
        kind.wait(10)
        self.assertTrue(warte_bis(lambda: beob.online_status()[-1:] == ["offline"], 20), "kein Last Will")


def _kindprozess_starten(test, port, b):
    """Eigener Python-Prozess mit echtem MqttKanal; Adresse nur über die Umgebung."""
    code = (
        "import asyncio, os, sys, threading, time\n"
        "sys.path.insert(0, os.environ['IT_SRC'])\n"
        "from bridge.mqtt_kanal import MqttKanal\n"
        "loop = asyncio.new_event_loop(); threading.Thread(target=loop.run_forever, daemon=True).start()\n"
        "k = MqttKanal(9, os.environ['IT_BASIS'], os.environ['BRIDGE_IT_HOST'], int(os.environ['IT_PORT']), loop,"
        " empfang=lambda e: None)\n"
        "k.starten()\n"
        "time.sleep(60)\n")
    umgebung = dict(os.environ, IT_SRC=str(_pfad.SRC), IT_BASIS=b, IT_PORT=str(port))
    kind = subprocess.Popen([sys.executable, "-B", "-c", code], env=umgebung, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    test.addCleanup(lambda: kind.poll() is None and kind.kill())
    return kind


# ------------------------------------------------------------------
# 2/3 (Bridge): Lebenszyklus startet bei nicht erreichbarem Broker und verbindet später
# ------------------------------------------------------------------

class KeineKnxSchnittstelle:
    """KNX-Schnittstelle, die nie verbindet: keine KNX-Verbindung, keine Telegramme."""

    def __init__(self):
        self.connection_config = ConnectionConfig()

    async def start(self):
        raise CommunicationError("Testattrappe: kein KNX im MQTT-Integrationstest")

    async def stop(self):
        pass


def ohne_knx():
    x = XKNX(rate_limit=0, state_updater=False)
    x.knxip_interface = KeineKnxSchnittstelle()
    return x


@unittest.skipUnless(EIGENE_INSTANZ, GRUND_INSTANZ)
class TestBridgeLebenszyklus(unittest.TestCase):
    def test_bridge_startet_ohne_broker_und_verbindet_spaeter(self):
        instanz = Testinstanz(self)                                                 # noch nicht gestartet
        b = basis()
        tmp = tempfile.TemporaryDirectory(prefix="ap74f5_bridge_")
        self.addCleanup(tmp.cleanup)
        k = konf.pruefe_bridge_konfiguration({"team": TEAM, "broker": HOST, "port": instanz.port, "basis": b})
        bridge = Bridge(k, Path(tmp.name), xknx_fabrik=ohne_knx, logdatei=False, mqtt_wiederholung_s=0.2,
                        mqtt_verbindungs_timeout=2, knx_wiederholung_s=0.5)
        self.addCleanup(bridge.beenden)
        bridge.starten()                                                            # kein Absturz
        self.assertTrue(bridge.laeuft)
        self.assertTrue(warte_bis(lambda: bridge.mqtt.zaehler["erstverbindung_fehlgeschlagen"] >= 2, 20))
        self.assertFalse(bridge.mqtt.ist_verbunden)
        instanz.starten()
        self.assertTrue(warte_bis(lambda: bridge.mqtt.ist_verbunden, 15))
        beob = Beobachter(self, instanz.port, b)
        self.assertTrue(warte_bis(lambda: beob.online_status()[-1:] == ["online"]))
        ergebnis = bridge.beenden()
        self.assertTrue(ergebnis.ok, ergebnis.fehler)
        self.assertTrue(warte_bis(lambda: beob.online_status()[-1:] == ["offline"]))


if __name__ == "__main__":
    logging.basicConfig(level=logging.CRITICAL)
    unittest.main()

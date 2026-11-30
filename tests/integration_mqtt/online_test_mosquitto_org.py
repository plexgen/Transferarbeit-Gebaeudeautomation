"""
SEPARATER ONLINE-MQTT-TEST gegen den öffentlichen Broker test.mosquitto.org:1883 (vorbereitet in AP7.5f4).

!! Dieser Test baut eine Verbindung zu einem fremden, öffentlichen Dienst auf. Er ist NICHT Teil der
!! Offline-Regression und wird von keinem allgemeinen Testmuster erfasst (Dateiname beginnt nicht mit «test»).
!! Ausführung nur nach ausdrücklicher Freigabe des Projektverantwortlichen.

Sicherungen (alle vor der ersten Verbindung, beim Laden der Datei wird nichts verbunden):
- Zielbroker und Port sind fest: BROKER = "test.mosquitto.org", PORT = 1883.
- Freigabe über die Umgebungsvariable BRIDGE_ONLINE_FREIGABE, die genau «test.mosquitto.org:1883» enthalten muss;
  fehlt sie oder nennt sie einen anderen Broker/Port, wird das ganze Modul ohne Verbindung übersprungen.
- Eigener Topic-Bereich je Lauf: Basis «ga-bridge-onlinetest-<8 Hex-Zeichen>», Team 9. Keine Team-Topics der
  Standardbasis, keine Gebäudedaten, keine Zugangsdaten. Testnutzdaten tragen die Kennung «AP7.5f4-onlinetest <lauf>».
- Vorprüfung: Vor dem ersten Testfall wird der eigene Bereich «<basis>/#» kurz abonniert. Liegt dort bereits eine
  Nachricht, ist das Präfix nicht eindeutig: Abbruch.
- Jede Nachricht im eigenen Bereich, die der Test nicht erwartet, bricht den Test ab; die übrigen Fälle werden danach
  übersprungen. Fremde Topics ausserhalb des eigenen Bereichs werden weder abonniert noch verändert.
- Begrenzte Wartezeiten (Verbindung höchstens VERBINDUNG_S).

Retain:
- Die Bridge meldet ihren Online-Status produktiv immer retained (Last Will «offline», nach dem Verbinden «online»,
  `…/team9/bridge/status`). Das lässt sich mit dem echten Kanal nicht abschalten.
- Der Test selbst publiziert keine retained Nachrichten ausser den leeren Löschmeldungen für die eigenen Topics.
- Fall 3 (Retain-Flag von «online»/«offline» bei späten Abonnenten) läuft nur mit BRIDGE_ONLINE_STATUS_RETAINED=1.
- Nach jedem Testfall: eigene retained Topics leeren und mit einem neuen Client NACHPRUEF_S lang prüfen, dass im
  eigenen Bereich keine retained Nachricht mehr ausgeliefert wird. Sonst Testfehler «Bereinigung nicht verifiziert».

Start (Projektordner, PowerShell; nur nach Freigabe):

    $env:BRIDGE_ONLINE_FREIGABE = "test.mosquitto.org:1883"
    python -B -W error::DeprecationWarning -m unittest discover -s tests/integration_mqtt -t tests/integration_mqtt -p "online_test_mosquitto_org.py" -v -f
    Remove-Item Env:BRIDGE_ONLINE_FREIGABE

Wiederverwendet: MqttKanal und Bridge (Produktivcode), gui.status.mqtt_status (Statusableitung der Oberfläche), aus
test_mosquitto.py Schleife, Zwischenhalt, ohne_knx und warte_bis. Der separate Test-Client ist ein einfacher Paho-Client.
"""

import logging
import os
import secrets
import socket
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

import _pfad  # noqa: F401  (src im Suchpfad)
import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

import test_mosquitto as it                                   # nur Hilfen, keine Testklassen übernehmen
from bridge.gui import status as gui_status
from bridge.lebenszyklus import Bridge
from bridge.mqtt_kanal import MqttKanal
from common import konfiguration as konf
from common import topics

# ------------------------------------------------------------------
# Feste Zielangaben und Freigabe
# ------------------------------------------------------------------

BROKER = "test.mosquitto.org"
PORT = 1883
FREIGABE_SOLL = f"{BROKER}:{PORT}"
FREIGABE = os.environ.get("BRIDGE_ONLINE_FREIGABE", "").strip()
STATUS_RETAINED = os.environ.get("BRIDGE_ONLINE_STATUS_RETAINED", "").strip() == "1"

PRAEFIX = "ga-bridge-onlinetest"
LAUF = secrets.token_hex(4)
BASIS = f"{PRAEFIX}-{LAUF}"
TEAM = 9
REL = "Onlinetest/Wert"
KENNUNG = f"AP7.5f4-onlinetest {LAUF}"

VERBINDUNG_S = 15.0          # höchste Wartezeit für eine Verbindung
NACHRICHT_S = 10.0           # höchste Wartezeit für eine Nachricht über den Broker
STILLE_S = 3.0               # Beobachtungszeit für «keine Nachricht» (Vorprüfung)
NACHPRUEF_S = 8.0            # Beobachtungszeit des neuen Clients nach der Bereinigung
SPERRE_S = 5.0               # Fall 4: Dauer der Sperre der lokalen Zwischenstelle
WIEDERVERBINDUNG_S = 40.0    # Paho verbindet nach 1–30 s neu

BRIDGE_STATUS = topics.online_topic(TEAM, "bridge", BASIS)
REL_SET = topics.set_topic(TEAM, REL, BASIS)
REL_STATUS = topics.status_topic(TEAM, REL, BASIS)
EIGENE_RETAINED = (BRIDGE_STATUS, REL_STATUS)                 # nur diese Topics werden geleert

ABBRUCH = []                                                  # Grund des ersten Abbruchs (übrige Fälle überspringen)


def protokoll(text):
    """Zeitgestempelte Ablaufzeile auf stderr (Nachweis von Zeitpunkten und Dauern)."""
    print(f"  [{time.strftime('%H:%M:%S')}.{int(time.time() * 1000) % 1000:03d}] {text}", file=sys.stderr,
          flush=True)


def _pruefe_isolation():
    """Abbruch, wenn der Topic-Bereich nicht eindeutig der eigene ist."""
    if not BASIS.startswith(PRAEFIX + "-") or len(LAUF) != 8 or BASIS == topics.BASIS_STANDARD:
        raise RuntimeError(f"ABBRUCH: Topic-Präfix nicht eindeutig ({BASIS!r})")
    topics.pruefe_basis(BASIS)
    for t in (BRIDGE_STATUS, REL_SET, REL_STATUS):
        if not t.startswith(BASIS + "/"):
            raise RuntimeError(f"ABBRUCH: Topic {t!r} liegt ausserhalb des eigenen Bereichs")


def setUpModule():
    if not FREIGABE:
        raise unittest.SkipTest("BRIDGE_ONLINE_FREIGABE nicht gesetzt – keine Verbindung zum öffentlichen Broker")
    if FREIGABE != FREIGABE_SOLL:
        raise unittest.SkipTest(f"ABBRUCH: Freigabe nennt {FREIGABE!r}, erwartet ist genau {FREIGABE_SOLL!r} "
                                "(falscher Broker oder Port) – keine Verbindung")
    _pruefe_isolation()
    print(f"\nONLINE-TEST gegen {BROKER}:{PORT}, eigener Bereich «{BASIS}/#», Status retained: "
          f"{'ja' if STATUS_RETAINED else 'nein'}", flush=True)
    with Testclient("vorpruefung") as c:                       # Präfix frei?
        time.sleep(STILLE_S)
        if c.alle():
            raise RuntimeError(f"ABBRUCH: Im eigenen Bereich liegen bereits Nachrichten: {c.alle()[:3]!r}")


# ------------------------------------------------------------------
# Separater Test-Client (einfacher Paho-Client, nur eigener Bereich)
# ------------------------------------------------------------------

class Testclient:
    """Abonniert ausschliesslich «<BASIS>/#» und schreibt alle Nachrichten mit."""

    def __init__(self, rolle):
        self.meldungen, self._lock = [], threading.Lock()
        self._verbunden = threading.Event()
        self.client = mqtt.Client(CallbackAPIVersion.VERSION2, client_id=f"ga-ot-{rolle[:6]}-{secrets.token_hex(3)}")
        self.client.on_connect = self._bei_verbindung
        self.client.on_message = self._nachricht

    def _bei_verbindung(self, c, u, f, rc, p=None):
        if not getattr(rc, "is_failure", False):
            c.subscribe(f"{BASIS}/#", qos=1)
            self._verbunden.set()

    def _nachricht(self, c, u, n):
        with self._lock:
            self.meldungen.append((n.topic, bytes(n.payload), bool(n.retain), int(n.qos), time.monotonic()))

    def __enter__(self):
        self.client.connect(BROKER, PORT, keepalive=30)
        self.client.loop_start()
        if not self._verbunden.wait(VERBINDUNG_S):
            self.beenden()
            raise RuntimeError(f"ABBRUCH: Test-Client innert {VERBINDUNG_S:.0f} s nicht mit {BROKER}:{PORT} verbunden")
        time.sleep(0.5)                                       # Abo bestätigen lassen
        return self

    def __exit__(self, *a):
        self.beenden()

    def beenden(self):
        try:
            self.client.disconnect()
        finally:
            self.client.loop_stop()

    def alle(self):
        with self._lock:
            return list(self.meldungen)

    def auf(self, topic):
        return [m for m in self.alle() if m[0] == topic]

    def senden(self, topic, text, qos):
        info = self.client.publish(topic, text.encode("utf-8"), qos=qos, retain=False)
        if qos:
            info.wait_for_publish(NACHRICHT_S)


def bereinigen_und_pruefen():
    """Eigene retained Topics leeren; danach mit neuem Client nachweisen, dass nichts Retained mehr ausgeliefert wird."""
    c = mqtt.Client(CallbackAPIVersion.VERSION2, client_id=f"ga-ot-aufr-{secrets.token_hex(3)}")
    c.connect(BROKER, PORT, keepalive=30)
    c.loop_start()
    try:
        for t in EIGENE_RETAINED:
            c.publish(t, b"", qos=1, retain=True).wait_for_publish(NACHRICHT_S)
        c.disconnect()
    finally:
        c.loop_stop()
    protokoll(f"Bereinigung: leere retained Meldungen auf {', '.join(EIGENE_RETAINED)} gesendet")
    with Testclient("nachpr") as pruef:
        time.sleep(NACHPRUEF_S)
        rest = [m for m in pruef.alle() if m[2] and m[1]]
    protokoll(f"Nachprüfung ({NACHPRUEF_S:.0f} s, neuer Client, «{BASIS}/#»): {len(pruef.alle())} Meldungen, "
              f"{len(rest)} retained mit Inhalt")
    if rest:
        raise AssertionError(f"Bereinigung nicht verifiziert: retained im eigenen Bereich: {rest!r}")


# ------------------------------------------------------------------
# Gemeinsame Basis
# ------------------------------------------------------------------

class OnlineBasis(unittest.TestCase):
    ERWARTET = (BRIDGE_STATUS, REL_SET, REL_STATUS)

    def setUp(self):
        if ABBRUCH:
            self.skipTest(f"nach Abbruch übersprungen: {ABBRUCH[0]}")
        self.addCleanup(self._bereinigen)

    def _bereinigen(self):
        try:
            bereinigen_und_pruefen()
        except Exception as e:
            ABBRUCH.append(str(e))
            raise

    def beobachter(self):
        c = Testclient("beob").__enter__()
        self.addCleanup(c.beenden)
        return c

    def pruefe_nur_eigene(self, beob):
        fremd = [m for m in beob.alle() if m[0] not in self.ERWARTET]
        if fremd:
            ABBRUCH.append(f"unerwartete Nachricht im eigenen Bereich: {fremd[:3]!r}")
            self.fail(ABBRUCH[-1])

    def kanal(self, host=BROKER, port=PORT):
        schleife = it.Schleife(self)
        eingaenge, zustaende = [], []
        k = MqttKanal(TEAM, BASIS, host, port, schleife.loop, empfang=eingaenge.append, zustand=zustaende.append,
                      wiederholung_s=1.0, verbindungs_timeout=VERBINDUNG_S)
        self.addCleanup(k.beenden, 5)
        return k, eingaenge, zustaende

    def online_status(self, beob):
        return [m[1].decode("utf-8", "replace") for m in beob.auf(BRIDGE_STATUS)]


# ------------------------------------------------------------------
# Testfälle
# ------------------------------------------------------------------

class OnlineTest01Verbindung(OnlineBasis):
    """1, 2, 8: Bridge-Lebenszyklus (ohne KNX) verbindet, Statusableitung der Oberfläche, sauberes Beenden."""

    def test_online_01_bridge_verbindet_status_und_beenden(self):
        beob = self.beobachter()
        tmp = tempfile.TemporaryDirectory(prefix="ap75f4_online_")
        self.addCleanup(tmp.cleanup)
        k = konf.pruefe_bridge_konfiguration({"team": TEAM, "broker": BROKER, "port": PORT, "basis": BASIS})
        bridge = Bridge(k, Path(tmp.name), xknx_fabrik=it.ohne_knx, logdatei=False, mqtt_wiederholung_s=1.0,
                        mqtt_verbindungs_timeout=VERBINDUNG_S, knx_wiederholung_s=5.0)
        self.addCleanup(bridge.beenden)
        bridge.starten()
        self.assertTrue(it.warte_bis(lambda: bridge.mqtt.ist_verbunden, VERBINDUNG_S), "keine MQTT-Verbindung")
        self.assertTrue(it.warte_bis(lambda: self.online_status(beob)[-1:] == ["online"], NACHRICHT_S),
                        "kein «online» der Bridge")
        self.assertTrue(it.warte_bis(
            lambda: gui_status.mqtt_status(bridge.vermittler.abbild()).zustand == gui_status.VERBUNDEN, 5),
            "Statusableitung der Oberfläche zeigt nicht «verbunden»")
        ergebnis = bridge.beenden()
        self.assertTrue(ergebnis.ok, ergebnis.fehler)
        self.assertTrue(it.warte_bis(lambda: self.online_status(beob)[-1:] == ["offline"], NACHRICHT_S),
                        "kein «offline» nach dem Beenden")
        self.assertFalse([t.name for t in threading.enumerate() if t.name.startswith("paho-mqtt-client-ga-t9-br")])
        self.pruefe_nur_eigene(beob)


class OnlineTest02Nachrichten(OnlineBasis):
    """3, 4, 5: Befehl vom Test-Client an den Bridge-Kanal; Topic, Payload und QoS 0/1."""

    def test_online_02_set_empfang_topic_payload_qos(self):
        beob = self.beobachter()
        k, eingaenge, zustaende = self.kanal()
        k.abos_setzen({REL})
        k.starten()
        self.assertTrue(it.warte_bis(lambda: k.ist_verbunden, VERBINDUNG_S), "keine MQTT-Verbindung")
        self.assertTrue(it.warte_bis(lambda: self.online_status(beob)[-1:] == ["online"], NACHRICHT_S))
        time.sleep(1.0)                                       # Abo des Kanals bestätigen lassen
        for qos in (1, 0):
            text = f"{KENNUNG} qos{qos} Prüfwert äöü"
            beob.senden(REL_SET, text, qos)
            self.assertTrue(it.warte_bis(lambda: any(e.payload == text for e in eingaenge), NACHRICHT_S),
                            f"Befehl mit QoS {qos} nicht empfangen")
            e = next(e for e in eingaenge if e.payload == text)
            self.assertEqual((e.topic, e.rel, e.rohdaten, e.retain, e.qos),
                             (REL_SET, REL, text.encode("utf-8"), False, qos))
        self.assertEqual(len(eingaenge), 2, "unerwartete Zusatznachrichten am Kanal")
        self.assertEqual(k.zaehler["verworfen_fremd"], 0)
        self.assertTrue(k.beenden(5), k.stopp_fehler)
        self.assertTrue(it.warte_bis(lambda: self.online_status(beob)[-1:] == ["offline"], NACHRICHT_S))
        self.pruefe_nur_eigene(beob)


def spaeter_abonnent(test, topic, erwartet):
    """Neuer Client abonniert den eigenen Bereich; liefert die erste Meldung auf topic (Payload, Retain-Flag)."""
    with Testclient("spaet") as spaet:
        test.assertTrue(it.warte_bis(lambda: spaet.auf(topic), NACHRICHT_S),
                        f"später Abonnent erhält auf {topic} nichts (retained «{erwartet}» erwartet)")
        payload, retain = spaet.auf(topic)[0][1].decode("utf-8", "replace"), spaet.auf(topic)[0][2]
    protokoll(f"später Abonnent: {topic} = «{payload}», retain={retain}")
    return payload, retain


@unittest.skipUnless(STATUS_RETAINED, "BRIDGE_ONLINE_STATUS_RETAINED=1 nicht gesetzt – Fall 3 nicht freigegeben")
class OnlineTest03StatusRetained(OnlineBasis):
    """6: Bridge ohne KNX; Online-Status «online» und nach dem Beenden «offline» retained für späte Abonnenten."""

    def test_online_03_status_retained_und_bereinigt(self):
        beob = self.beobachter()
        tmp = tempfile.TemporaryDirectory(prefix="ap75f4_online_")
        self.addCleanup(tmp.cleanup)
        k = konf.pruefe_bridge_konfiguration({"team": TEAM, "broker": BROKER, "port": PORT, "basis": BASIS})
        bridge = Bridge(k, Path(tmp.name), xknx_fabrik=it.ohne_knx, logdatei=False, mqtt_wiederholung_s=1.0,
                        mqtt_verbindungs_timeout=VERBINDUNG_S, knx_wiederholung_s=5.0)
        self.addCleanup(bridge.beenden)
        bridge.starten()
        self.assertTrue(it.warte_bis(lambda: bridge.mqtt.ist_verbunden, VERBINDUNG_S), "keine MQTT-Verbindung")
        protokoll("Bridge verbunden")
        self.assertTrue(it.warte_bis(lambda: self.online_status(beob)[-1:] == ["online"], NACHRICHT_S))
        self.assertEqual(spaeter_abonnent(self, BRIDGE_STATUS, "online"), ("online", True))
        ergebnis = bridge.beenden()
        self.assertTrue(ergebnis.ok, ergebnis.fehler)
        protokoll("Bridge beendet")
        self.assertTrue(it.warte_bis(lambda: self.online_status(beob)[-1:] == ["offline"], NACHRICHT_S))
        self.assertEqual(spaeter_abonnent(self, BRIDGE_STATUS, "offline"), ("offline", True))
        protokoll(f"Beobachter (live): {[(m[1].decode(), m[2]) for m in beob.auf(BRIDGE_STATUS)]}")
        self.pruefe_nur_eigene(beob)
        # Bereinigung und Nachweis im Cleanup (bereinigen_und_pruefen)


class OnlineTest04Wiederverbindung(OnlineBasis):
    """
    7: Echter MqttKanal (mit /set-Abo) über eine lokale Zwischenstelle auf 127.0.0.1. Unterbruch: bestehende
    Verbindung kappen und neue Verbindungen SPERRE_S lang abweisen; Last Will live und retained; freigeben;
    Wiederverbindung, «online» und Empfang eines Befehls danach.
    """

    def test_online_04_unterbruch_last_will_wiederverbindung(self):
        beob = self.beobachter()
        zwischen = _LokalerZwischenhalt(self)
        k, eingaenge, _ = self.kanal(host="127.0.0.1", port=zwischen.port)
        k.abos_setzen({REL})
        k.starten()
        self.assertTrue(it.warte_bis(lambda: k.ist_verbunden, VERBINDUNG_S), "keine MQTT-Verbindung")
        self.assertTrue(it.warte_bis(lambda: self.online_status(beob)[-1:] == ["online"], NACHRICHT_S))
        protokoll("Kanal verbunden, «online» empfangen")

        zwischen.sperren()
        zwischen.trennen()                                    # nur die eigene lokale Weiterleitung
        t_unterbruch = time.monotonic()
        protokoll("Unterbruch: Zwischenstelle gekappt und gesperrt")
        self.assertTrue(it.warte_bis(lambda: not k.ist_verbunden, NACHRICHT_S), "Unterbruch nicht erkannt")
        protokoll(f"Kanal meldet getrennt nach {time.monotonic() - t_unterbruch:.1f} s")
        self.assertTrue(it.warte_bis(lambda: self.online_status(beob)[-1:] == ["offline"], WIEDERVERBINDUNG_S),
                        "Last Will «offline» nicht ausgeliefert")
        live = [m for m in beob.auf(BRIDGE_STATUS)][-1]
        protokoll(f"Last Will live nach {time.monotonic() - t_unterbruch:.1f} s: «{live[1].decode()}», "
                  f"retain={live[2]}")
        self.assertEqual(spaeter_abonnent(self, BRIDGE_STATUS, "offline"), ("offline", True))
        rest = SPERRE_S - (time.monotonic() - t_unterbruch)
        if rest > 0:
            time.sleep(rest)
        self.assertTrue(it.warte_bis(lambda: zwischen.abgewiesen >= 1, NACHRICHT_S),
                        "kein Verbindungsversuch während der Sperre")
        protokoll(f"Sperre: {zwischen.abgewiesen} Verbindungsversuch(e) abgewiesen, kein Erfolg: "
                  f"{not k.ist_verbunden}")
        self.assertFalse(k.ist_verbunden)

        zwischen.freigeben()
        t_frei = time.monotonic()
        protokoll("Zwischenstelle freigegeben")
        self.assertTrue(it.warte_bis(lambda: k.ist_verbunden, WIEDERVERBINDUNG_S), "keine Wiederverbindung")
        protokoll(f"Wiederverbindung {time.monotonic() - t_frei:.1f} s nach Freigabe, "
                  f"{time.monotonic() - t_unterbruch:.1f} s nach Unterbruch")
        self.assertTrue(it.warte_bis(lambda: self.online_status(beob)[-1:] == ["online"], NACHRICHT_S))
        protokoll("«online» nach Wiederverbindung empfangen")
        time.sleep(1.0)                                       # erneuertes Abo bestätigen lassen
        text = f"{KENNUNG} nach Wiederverbindung äöü"
        beob.senden(REL_SET, text, 1)
        self.assertTrue(it.warte_bis(lambda: any(e.payload == text for e in eingaenge), NACHRICHT_S),
                        "Befehl nach Wiederverbindung nicht empfangen")
        e = next(e for e in eingaenge if e.payload == text)
        self.assertEqual((e.topic, e.rel, e.rohdaten, e.retain, e.qos), (REL_SET, REL, text.encode("utf-8"), False, 1))
        protokoll("Befehl nach Wiederverbindung empfangen (QoS 1, retain=False)")
        self.assertEqual(len(eingaenge), 1, "unerwartete Zusatznachrichten am Kanal")
        self.assertGreaterEqual(k.zaehler["verbunden"], 2)
        self.assertGreaterEqual(k.zaehler["getrennt"], 1)
        protokoll(f"Zähler: {dict((n, k.zaehler[n]) for n in ('verbunden', 'getrennt', 'empfangen', 'uebergeben'))}")
        self.assertTrue(k.beenden(5), k.stopp_fehler)
        self.assertTrue(it.warte_bis(lambda: self.online_status(beob)[-1:] == ["offline"], NACHRICHT_S))
        protokoll("Kanal beendet, «offline» empfangen")
        self.pruefe_nur_eigene(beob)


class _LokalerZwischenhalt(it.Zwischenhalt):
    """Zwischenhalt aus test_mosquitto, hier fest: lauscht auf 127.0.0.1, Ziel BROKER:PORT; zusätzlich sperrbar."""

    def __init__(self, test):                                 # noqa: D401 – eigene Ziel- und Lauschadresse
        self.ziel = (BROKER, PORT)
        self.server = socket.create_server(("127.0.0.1", 0))
        self.port = self.server.getsockname()[1]
        self.paare, self.angenommen, self._lock = [], 0, threading.Lock()
        self.gesperrt, self.abgewiesen = False, 0
        threading.Thread(target=self._annehmen, name="ot-zwischenhalt", daemon=True).start()
        test.addCleanup(self.schliessen)

    def sperren(self):
        self.gesperrt = True

    def freigeben(self):
        self.gesperrt = False

    def _annehmen(self):
        """Wie die Basisklasse, aber ohne Lese-Timeout zum Broker (sonst Abbruch nach 2 s Ruhe, keepalive 30 s);
        während der Sperre wird jede neue lokale Verbindung sofort geschlossen (keine Verbindung zum Broker)."""
        while True:
            try:
                a, _ = self.server.accept()
            except OSError:
                return
            if self.gesperrt:
                with self._lock:
                    self.abgewiesen += 1
                a.close()
                continue
            try:
                b = socket.create_connection(self.ziel, timeout=VERBINDUNG_S)
                b.settimeout(None)
            except OSError:
                a.close()
                continue
            with self._lock:
                self.angenommen += 1
                self.paare.append((a, b))
            for von, nach in ((a, b), (b, a)):
                threading.Thread(target=self._pumpen, args=(von, nach), name="ot-zwischenhalt-pumpe",
                                 daemon=True).start()


if __name__ == "__main__":
    logging.basicConfig(level=logging.CRITICAL)
    unittest.main()

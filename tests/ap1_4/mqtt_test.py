"""
AP1.4 – Machbarkeitstest Paho MQTT gegen den vorgesehenen Testbroker

Prüft Import, Version, Verbinden, Abonnieren, Publizieren, Retained-Nachrichten,
Last Will (bei abgebrochenem Prozess) und sauberes Trennen.

Alle Test-Topics liegen unter B-TGA-23-T-a/ap14test/<zufall>/ und werden am Ende
bereinigt (retained Nachrichten gelöscht). Es werden keine vertraulichen Daten gesendet.

Start:
    python tests/ap1_4/mqtt_test.py
Exit-Code: 0 = alle Tests bestanden, 1 = mindestens ein Test fehlgeschlagen
"""

import subprocess
import sys
import threading
import time
import uuid
from importlib.metadata import version

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

BROKER = "test.mosquitto.org"
PORT = 1883
KENNUNG = uuid.uuid4().hex[:8]
BASIS = f"B-TGA-23-T-a/ap14test/{KENNUNG}"
TIMEOUT = 15


class Client:
    """Kleiner Testclient mit Ereignissen für Verbindung, Trennung und Nachrichten."""

    def __init__(self, name, will=None):
        self.client_id = f"B-TGA-23-T-a-ap14-{KENNUNG}-{name}"
        self.c = mqtt.Client(CallbackAPIVersion.VERSION2, client_id=self.client_id)
        self.verbunden = threading.Event()
        self.getrennt = threading.Event()
        self.connect_rc = None
        self.disconnect_rc = None
        self.nachrichten = []
        self.neu = threading.Condition()
        if will:
            self.c.will_set(*will)
        self.c.on_connect = self._on_connect
        self.c.on_disconnect = self._on_disconnect
        self.c.on_message = self._on_message

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        self.connect_rc = reason_code
        self.verbunden.set()

    def _on_disconnect(self, client, userdata, flags, reason_code, properties):
        self.disconnect_rc = reason_code
        self.getrennt.set()

    def _on_message(self, client, userdata, msg):
        with self.neu:
            self.nachrichten.append((msg.topic, msg.payload.decode("utf-8"), msg.retain, time.perf_counter()))
            self.neu.notify_all()

    def verbinden(self):
        self.c.connect(BROKER, PORT, keepalive=30)
        self.c.loop_start()
        if not self.verbunden.wait(TIMEOUT):
            raise AssertionError(f"keine Verbindung innerhalb {TIMEOUT} s")
        if self.connect_rc.is_failure:
            raise AssertionError(f"Verbindung abgelehnt: {self.connect_rc}")

    def abonnieren(self, topic):
        rc, _ = self.c.subscribe(topic, qos=1)
        if rc != mqtt.MQTT_ERR_SUCCESS:
            raise AssertionError(f"subscribe rc={rc}")
        time.sleep(0.5)  # SUBACK abwarten

    def warte_auf(self, anzahl, sekunden=TIMEOUT):
        ende = time.time() + sekunden
        with self.neu:
            while len(self.nachrichten) < anzahl and time.time() < ende:
                self.neu.wait(0.2)
        return self.nachrichten[:]

    def trennen(self):
        self.c.disconnect()
        ok = self.getrennt.wait(TIMEOUT)
        self.c.loop_stop()
        return ok


def lwt_kind(topic):
    """Wird als Kindprozess gestartet: verbindet mit Last Will und wartet, bis er abgebrochen wird."""
    k = Client("lwt-kind", will=(topic, "offline", 1, False))
    k.verbinden()
    k.c.publish(topic, "online", qos=1).wait_for_publish(TIMEOUT)
    print("BEREIT", flush=True)
    while True:
        time.sleep(1)


# ------------------------------------------------------------------
# Tests
# ------------------------------------------------------------------

def t_m1():
    return f"paho-mqtt {version('paho-mqtt')} importiert; CallbackAPIVersion.VERSION2 verfügbar"


def t_m2(ctx):
    a = Client("a")
    start = time.perf_counter()
    a.verbinden()
    ctx["a"] = a
    return f"verbunden mit {BROKER}:{PORT} als «{a.client_id}» in {(time.perf_counter() - start) * 1000:.0f} ms ({a.connect_rc})"


def t_m3(ctx):
    a = ctx["a"]
    b = Client("b")
    b.verbinden()
    ctx["b"] = b
    b.abonnieren(f"{BASIS}/daten/#")
    texte = ["Büro EIN", "Störung: Filter", "42.5"]
    gesendet = time.perf_counter()
    for i, t in enumerate(texte):
        a.c.publish(f"{BASIS}/daten/{i}", t, qos=1).wait_for_publish(TIMEOUT)
    empfangen = b.warte_auf(len(texte))
    erhalten = [(n[0].rsplit("/", 1)[1], n[1]) for n in empfangen]
    erwartet = [(str(i), t) for i, t in enumerate(texte)]
    if erhalten != erwartet:
        raise AssertionError(f"erhalten {erhalten}, erwartet {erwartet}")
    dauer = (empfangen[-1][3] - gesendet) * 1000
    return f"3 Nachrichten (QoS 1, inkl. Umlaute) von Client A an Client B, Reihenfolge korrekt, {dauer:.0f} ms bis zur letzten"


def t_m4(ctx):
    a = ctx["a"]
    topic = f"{BASIS}/retained/status"
    a.c.publish(topic, "online", qos=1, retain=True).wait_for_publish(TIMEOUT)
    c = Client("c")
    c.verbinden()
    c.abonnieren(topic)
    n = c.warte_auf(1, 10)
    c.trennen()
    # Bereinigen: retained Nachricht löschen
    a.c.publish(topic, b"", qos=1, retain=True).wait_for_publish(TIMEOUT)
    if not n or n[0][1] != "online" or not n[0][2]:
        raise AssertionError(f"retained Nachricht nicht erhalten: {n}")
    return "retained Nachricht von neuem Client erhalten (retain=True); danach auf dem Broker gelöscht"


def t_m5(ctx):
    b = ctx["b"]
    topic = f"{BASIS}/lwt/status"
    vorher = len(b.nachrichten)
    b.abonnieren(topic)
    kind = subprocess.Popen([sys.executable, __file__, "--lwt-kind", topic],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    zeile = kind.stdout.readline().strip()
    if zeile != "BEREIT":
        kind.kill()
        raise AssertionError(f"Kindprozess nicht bereit: {zeile!r}")
    b.warte_auf(vorher + 1, 10)
    abbruch = time.perf_counter()
    kind.kill()  # harter Abbruch ohne disconnect
    kind.wait(10)
    n = b.warte_auf(vorher + 2, 30)
    werte = [x[1] for x in n[vorher:] if x[0] == topic]
    if werte[:2] != ["online", "offline"]:
        raise AssertionError(f"erhalten {werte}")
    dauer = (n[-1][3] - abbruch) * 1000
    return f"Kindprozess meldet «online»; nach hartem Abbruch sendet der Broker den Last Will «offline» nach {dauer:.0f} ms"


def t_m6(ctx):
    meldungen = []
    for name in ("b", "a"):
        cl = ctx.pop(name)
        if not cl.trennen():
            raise AssertionError(f"Client {name}: keine Trennungsbestätigung")
        if cl.disconnect_rc.is_failure:
            raise AssertionError(f"Client {name}: disconnect rc {cl.disconnect_rc}")
        if cl.c.is_connected():
            raise AssertionError(f"Client {name}: noch verbunden")
        meldungen.append(f"{name}: {cl.disconnect_rc}")
    return "disconnect() + loop_stop() sauber, is_connected() = False (" + ", ".join(meldungen) + ")"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) == 3 and sys.argv[1] == "--lwt-kind":
        lwt_kind(sys.argv[2])
        return

    print("=" * 74)
    print(f"AP1.4 – MQTT-Test | Python {sys.version.split()[0]} | Broker {BROKER}:{PORT} | Basis {BASIS}")
    print("=" * 74)
    ctx = {}
    tests = [
        ("M1 Import und Version", lambda: t_m1()),
        ("M2 Verbinden", lambda: t_m2(ctx)),
        ("M3 Abonnieren und Publizieren", lambda: t_m3(ctx)),
        ("M4 Retained-Nachricht", lambda: t_m4(ctx)),
        ("M5 Last Will bei Prozessabbruch", lambda: t_m5(ctx)),
        ("M6 Sauber trennen", lambda: t_m6(ctx)),
    ]
    fehler = 0
    for name, f in tests:
        try:
            print(f"[OK]     {name}: {f()}", flush=True)
        except Exception as e:
            fehler += 1
            print(f"[FEHLER] {name}: {type(e).__name__}: {e}", flush=True)
    for cl in ctx.values():
        try:
            cl.trennen()
        except Exception:
            pass
    print("=" * 74)
    print(f"ERGEBNIS: {len(tests) - fehler}/{len(tests)} bestanden")
    sys.exit(0 if fehler == 0 else 1)


if __name__ == "__main__":
    main()

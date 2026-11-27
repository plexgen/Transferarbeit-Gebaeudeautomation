"""
Tests des MQTT-Kanals, Etappe AP7.4c, offline mit nachgebildetem Paho-Client (kein Broker, kein Netz).

Die Bridge-Schleife ist eine echte asyncio-Schleife in einem eigenen Thread; Paho-Rückrufe werden aus einem
weiteren Thread («paho») ausgelöst, wie im Betrieb.
"""

import ast
import asyncio
import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock

import paho.mqtt.client as mqtt

import _pfad
from bridge import mqtt_kanal as mk
from bridge.engine import MqttStatus
from bridge.mqtt_kanal import MqttKanal
from common import topics

BASIS = "Testbasis"
TEAM = 4


class Rc:
    def __init__(self, fehler=False, text="Success"):
        self.is_failure, self.text = fehler, text

    def __str__(self):
        return self.text


class FakeClient:
    """Bildet die verwendeten Teile von paho.mqtt.client.Client nach."""
    connect_fehler = 0                 # so viele connect()-Aufrufe schlagen fehl
    letzte = None

    def __init__(self, api, client_id):
        self.api, self.client_id = api, client_id
        self.will = None
        self.abos, self.abbestellt, self.gesendet, self.aufrufe = [], [], [], []
        FakeClient.letzte = self

    def will_set(self, topic, payload, qos, retain):
        self.will = (topic, payload, qos, retain)

    def reconnect_delay_set(self, **k):
        self.aufrufe.append(("reconnect_delay_set", k))

    def connect(self, host, port, keepalive):
        self.aufrufe.append(("connect", host, port))
        if FakeClient.connect_fehler > 0:
            FakeClient.connect_fehler -= 1
            raise OSError("simuliert: Broker nicht erreichbar")

    def loop_start(self):
        self.aufrufe.append("loop_start")
        self.on_connect(self, None, None, Rc(), None)

    def loop_stop(self):
        self.aufrufe.append("loop_stop")

    def subscribe(self, topic, qos):
        self.abos.append((topic, qos))
        return mqtt.MQTT_ERR_SUCCESS, 1

    def unsubscribe(self, topic):
        self.abbestellt.append(topic)

    def publish(self, topic, payload, qos, retain):
        self.gesendet.append((topic, payload, qos, retain))
        return SimpleNamespace(rc=mqtt.MQTT_ERR_SUCCESS, wait_for_publish=lambda t=None: None)

    def disconnect(self):
        self.aufrufe.append("disconnect")
        self.on_disconnect(self, None, None, Rc(), None)

    # Hilfen: Rückrufe aus einem eigenen «Paho-Thread» auslösen
    def im_paho_thread(self, funktion, *argumente):
        t = threading.Thread(target=funktion, args=argumente, name="paho")
        t.start()
        t.join(5)

    def nachricht(self, topic, payload, retain=False, qos=1):
        n = SimpleNamespace(topic=topic, payload=payload.encode("utf-8"), retain=retain, qos=qos)
        self.im_paho_thread(self.on_message, self, None, n)

    def trennung_und_wiederverbindung(self):
        self.im_paho_thread(self.on_disconnect, self, None, None, Rc(True, "Connection lost"), None)
        self.im_paho_thread(self.on_connect, self, None, None, Rc(), None)


class Schleife:
    """asyncio-Schleife in eigenem Thread («bridge-schleife»)."""

    def __init__(self, test):
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, name="bridge-schleife", daemon=True)
        self.thread.start()
        test.addCleanup(self.beenden)

    def leeren(self):
        """Wartet, bis alle bisher übergebenen Aufrufe ausgeführt sind."""
        asyncio.run_coroutine_threadsafe(asyncio.sleep(0), self.loop).result(5)
        asyncio.run_coroutine_threadsafe(asyncio.sleep(0), self.loop).result(5)

    def beenden(self):
        if not self.loop.is_closed():
            self.loop.call_soon_threadsafe(self.loop.stop)
            self.thread.join(5)
            self.loop.close()


class Pruefstand:
    def __init__(self, test, connect_fehler=0, **kw):
        FakeClient.connect_fehler = connect_fehler
        self.schleife = Schleife(test)
        self.eingaenge, self.zustaende, self.threads = [], [], []
        self.kanal = MqttKanal(TEAM, BASIS, "broker.test", 1883, self.schleife.loop, empfang=self.empfang,
                               zustand=self.zustand, client_klasse=FakeClient, uhr=lambda: 42.5,
                               wiederholung_s=kw.pop("wiederholung_s", 0.01), **kw)
        self.client = FakeClient.letzte
        test.addCleanup(self.kanal.beenden)

    def empfang(self, eingang):
        self.threads.append(threading.current_thread().name)
        self.eingaenge.append(eingang)

    def zustand(self, z):
        self.threads.append(threading.current_thread().name)
        self.zustaende.append(z)

    def verbinden(self):
        self.kanal.starten()
        assert warte_bis(lambda: self.kanal.ist_verbunden)
        self.schleife.leeren()


def warte_bis(bedingung, timeout=5.0):
    ende = time.monotonic() + timeout
    while time.monotonic() < ende:
        if bedingung():
            return True
        time.sleep(0.005)
    return bedingung()


def set_topic(rel, team=TEAM, basis=BASIS):
    return topics.set_topic(team, rel, basis)


class TestEmpfang(unittest.TestCase):
    def test_uebergabe_threadsicher_in_die_bridge_schleife(self):
        p = Pruefstand(self)
        p.verbinden()
        with mock.patch.object(p.schleife.loop, "call_soon_threadsafe",
                               wraps=p.schleife.loop.call_soon_threadsafe) as uebergabe:
            p.client.nachricht(set_topic("Buero/Licht"), "ON")
            p.schleife.leeren()
        zustellungen = [c for c in uebergabe.call_args_list if c.args[0] == p.kanal._zustellen]
        self.assertEqual(len(zustellungen), 1)                           # genau eine Übergabe der Nachricht
        self.assertEqual(p.threads[-1], "bridge-schleife")                # nicht im Paho-Thread
        self.assertEqual(len(p.eingaenge), 1)

    def test_paho_rueckruf_fuehrt_keine_bridge_logik_aus(self):
        p = Pruefstand(self)
        p.verbinden()
        angehalten = threading.Event()
        p.schleife.loop.call_soon_threadsafe(lambda: angehalten.wait(5))    # Schleife blockieren
        p.client.nachricht(set_topic("Buero/Licht"), "ON")                 # Paho-Rückruf ist zurückgekehrt …
        self.assertEqual(p.eingaenge, [])                                  # … ohne Empfang auszuführen
        angehalten.set()
        p.schleife.leeren()
        self.assertEqual(len(p.eingaenge), 1)

    def test_metadaten_vollstaendig(self):
        p = Pruefstand(self, retained_set=mk.RETAINED_WEITERGEBEN)
        p.verbinden()
        p.client.nachricht(set_topic("Halle/Licht_1"), "  ON ", retain=False, qos=1)
        p.client.nachricht(set_topic("Halle/Licht_1"), "OFF", retain=True, qos=0)
        p.schleife.leeren()
        a, b = p.eingaenge
        self.assertEqual((a.topic, a.rel, a.payload, a.rohdaten, a.retain, a.qos, a.angenommen),
                         (set_topic("Halle/Licht_1"), "Halle/Licht_1", "ON", b"  ON ", False, 1, 42.5))
        self.assertEqual((b.payload, b.retain, b.qos), ("OFF", True, 0))   # Retain-Flag bleibt erhalten

    def test_retained_set_wird_standardmaessig_verworfen(self):
        p = Pruefstand(self)
        p.verbinden()
        p.client.nachricht(set_topic("Halle/Licht_1"), "ON", retain=True)
        p.client.nachricht(set_topic("Halle/Licht_1"), "OFF", retain=False)
        p.schleife.leeren()
        self.assertEqual([e.payload for e in p.eingaenge], ["OFF"])
        z = p.kanal.zaehler
        self.assertEqual((z["empfangen"], z["verworfen_retained"], z["uebergeben"]), (2, 1, 1))
        self.assertTrue(any("Retained Befehl" in s.text and "E-7.4-3" in s.text for s in p.zustaende))

    def test_s2_fremde_topics_verworfen(self):
        p = Pruefstand(self)
        p.verbinden()
        for topic in (topics.status_topic(TEAM, "Halle/Licht_1", BASIS),      # …/status
                      set_topic("Halle/Licht_1", team=TEAM + 1),               # fremdes Team
                      set_topic("Halle/Licht_1", basis="Andere"),              # fremde Basis
                      topics.online_topic(TEAM, "bridge", BASIS), "irgendwas"):
            p.client.nachricht(topic, "ON")
        p.schleife.leeren()
        self.assertEqual(p.eingaenge, [])
        self.assertEqual(p.kanal.zaehler["verworfen_fremd"], 5)

    def test_ungueltige_regel(self):
        with self.assertRaises(ValueError):
            MqttKanal(TEAM, BASIS, "b", 1883, None, empfang=print, retained_set="ausfuehren",
                      client_klasse=FakeClient)


class TestVerbindung(unittest.TestCase):
    def test_client_id_und_last_will(self):
        p = Pruefstand(self)
        p.verbinden()
        will = topics.online_topic(TEAM, "bridge", BASIS)
        self.assertEqual(p.client.client_id, topics.bridge_client_id(TEAM, BASIS))
        self.assertEqual(p.client.will, (will, "offline", 1, True))
        self.assertIn((will, "online", 1, True), p.client.gesendet)

    def test_erstverbindung_mit_wiederholung(self):
        p = Pruefstand(self, connect_fehler=2)
        p.verbinden()
        self.assertEqual(len([a for a in p.client.aufrufe if a[0] == "connect"]), 3)
        self.assertEqual(p.kanal.zaehler["erstverbindung_fehlgeschlagen"], 2)
        fehl = [z for z in p.zustaende if not z.verbunden]
        self.assertEqual(len(fehl), 2)
        self.assertIn("Verbindungsversuch 1 fehlgeschlagen", fehl[0].text)
        self.assertTrue(p.zustaende[-1].verbunden)
        self.assertEqual(mk.WIEDERHOLUNG_S, 3)

    def test_beenden_waehrend_wiederholung(self):
        p = Pruefstand(self, connect_fehler=10 ** 6, wiederholung_s=0.05)
        p.kanal.starten()
        self.assertTrue(warte_bis(lambda: p.kanal.zaehler["erstverbindung_fehlgeschlagen"] >= 2))
        self.assertTrue(p.kanal.beenden())
        anzahl = p.kanal.zaehler["erstverbindung_fehlgeschlagen"]
        time.sleep(0.15)
        self.assertEqual(p.kanal.zaehler["erstverbindung_fehlgeschlagen"], anzahl)   # Wiederholung beendet

    def test_wiederverbindung_nachvollziehbar_und_abos_erneuert(self):
        p = Pruefstand(self)
        p.verbinden()
        p.kanal.abos_setzen({"Halle/Licht_1"})
        p.client.abos.clear()
        p.client.trennung_und_wiederverbindung()
        p.schleife.leeren()
        self.assertEqual([z.verbunden for z in p.zustaende], [True, False, True])
        self.assertIn("Connection lost", p.zustaende[1].text)
        self.assertEqual((p.kanal.zaehler["verbunden"], p.kanal.zaehler["getrennt"]), (2, 1))
        self.assertEqual(p.client.abos, [(set_topic("Halle/Licht_1"), 1)])          # von mqtt_hilfe erneuert
        self.assertTrue(all(t == "bridge-schleife" for t in p.threads))

    def test_beenden_meldet_offline(self):
        p = Pruefstand(self)
        p.verbinden()
        self.assertTrue(p.kanal.beenden())
        self.assertEqual(p.client.gesendet[-1], (topics.online_topic(TEAM, "bridge", BASIS), "offline", 1, True))
        self.assertEqual(p.client.aufrufe[-2:], ["disconnect", "loop_stop"])


class TestAbosUndStatus(unittest.TestCase):
    def test_abos_nur_set_und_unterschied(self):
        p = Pruefstand(self)
        p.verbinden()
        neu, weg = p.kanal.abos_setzen({"A/x", "B/y"})
        self.assertEqual((neu, weg), (["A/x", "B/y"], []))
        neu, weg = p.kanal.abos_setzen(["B/y", "C/z"])
        self.assertEqual((neu, weg), (["C/z"], ["A/x"]))
        self.assertEqual([t for t, _ in p.client.abos], [set_topic("A/x"), set_topic("B/y"), set_topic("C/z")])
        self.assertEqual(p.client.abbestellt, [set_topic("A/x")])
        self.assertTrue(all(t.endswith("/set") and "#" not in t and "+" not in t for t, _ in p.client.abos))
        self.assertEqual(p.kanal.abos, frozenset({"B/y", "C/z"}))

    def test_status_qos1_retained(self):
        p = Pruefstand(self)
        p.verbinden()
        self.assertTrue(p.kanal.status_melden(MqttStatus("Halle/Licht_1", "ON", "Licht")))
        self.assertEqual(p.client.gesendet[-1], (topics.status_topic(TEAM, "Halle/Licht_1", BASIS), "ON", 1, True))
        self.assertEqual(p.kanal.zaehler["status_gemeldet"], 1)


class TestStatisch(unittest.TestCase):
    def test_keine_engine_oder_knx_abhaengigkeit(self):
        baum = ast.parse((_pfad.SRC / "bridge" / "mqtt_kanal.py").read_text(encoding="utf-8"))
        module = {k.module for k in ast.walk(baum) if isinstance(k, ast.ImportFrom)} | \
                 {a.name for k in ast.walk(baum) if isinstance(k, ast.Import) for a in k.names}
        self.assertEqual(module, {"logging", "threading", "time", "dataclasses", "common", "common.mqtt_hilfe"})


if __name__ == "__main__":
    unittest.main()

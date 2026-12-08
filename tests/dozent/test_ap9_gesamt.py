"""
AP9-2: Offline-Integrationstest – echter MQTT-Monitor der Dozenten-Anwendung und echte Bridges mehrerer Teams an
einem gemeinsamen, nachgebildeten Broker (Konzept docs/arbeitspakete/AP9_konzept_gesamttest.md, Kapitel 4.3).

Schliesst die Lücke zwischen den Offline-Tests aus AP7.7 (zwei echte Bridges, aber ohne Monitor) und AP8
(Monitor, aber nur mit einem nachgebildeten Client ohne Bridges): Die Statusmeldungen und der Online-Status, die
der Monitor auswertet, stammen hier von den echten Bridges (Lebenszyklus, Engine, Sendewerk, Vermittler, KnxKanal
mit xknx, MqttKanal).

Aufbau:
- Team 1 und Team 2 mit dem V3-Testmaterial und KNX-Verbindung an einem gemeinsamen, nachgebildeten KNX-Bus;
  Team 3 mit einer Kopie des Team-1-Mappings (nur Teamnummer und Name angepasst) OHNE KNX-Verbindung – wie der
  Gesamtlauf AP9 (Entscheid E-AP9-2).
- Bus und KNX/IP-Schnittstelle stammen unverändert aus tests/bridge/test_ap7_7_mehrteam.py (dort nur geladen).
- Der nachgebildete Broker verteilt jede Veröffentlichung an alle passenden Abonnenten (Platzhalter nach MQTT,
  paho.mqtt.client.topic_matches_sub), merkt sich retained Meldungen und stellt den Last Will bei einem
  nachgebildeten Absturz zu. Der Monitor ist der FakeClient aus test_ap5_3_monitor.py.

Nachweisart ausschliesslich [Offline]: kein Nachweis des realen KNX-Mehrteambetriebs (Konzept AP9, Kapitel 3.3).
Die gemeinsame Gruppenadresse Büro (0/0/2) erscheint hier bei Team 1 und Team 2 – das ist die dokumentierte
Bus-Grenze aus AP7.7 (T3, F1), kein Fehler der Teamtrennung.

A1 Zustände und Bridge-Status je Team getrennt; Übersicht aller zehn Teams
A2 bekannte Topics aus den Team-Mappings: kein Eintrag «Nicht im Team-Mapping»
A3 regulärer Stopp einer Bridge wirkt nur auf ihr Team
A4 Absturz einer Bridge (Last Will) wirkt nur auf ihr Team
A5 Befehl an ein Team ohne KNX-Verbindung: abgewiesen, keine Wirkung auf andere Teams
A6 später verbundener Monitor: gespeicherte Meldungen je Team getrennt und nie bestätigt
"""

import importlib.util
import json
import logging
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

import paho.mqtt.client as paho

import _pfad  # (macht src/ importierbar)
from test_ap5_3_monitor import FakeClient, Uhr

from bridge.aktive_konfig import AktiveKonfiguration
from bridge.engine import EngineTabelle, MappingEngine
from bridge.lebenszyklus import Bridge
from common import konfiguration as konf
from common import mapping, topics
from dozent import monitor as mm

logging.getLogger("bridge").addHandler(logging.NullHandler())   # wie tests/bridge/_pfad.py


def _ap77_laden():
    """Bus und KNX-Nachbildung aus dem AP7.7-Test laden (Datei unverändert, eigener Modulname)."""
    pfad = _pfad.PROJEKT / "tests" / "bridge" / "test_ap7_7_mehrteam.py"
    spec = importlib.util.spec_from_file_location("ap9_hilfe_test_ap7_7_mehrteam", pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


AP77 = _ap77_laden()
BASIS = topics.BASIS_STANDARD
BUERO_1, BUERO_2, FLUR_2 = AP77.BUERO_1, AP77.BUERO_2, AP77.FLUR_2
MONITOR_KONFIG = {"host": "127.0.0.1", "port": 1883, "basis": BASIS}
warte_bis = AP77.warte_bis


class VerteilBroker:
    """Nachgebildeter Broker: verteilt an alle passenden Abonnenten, retained Meldungen, Last Will."""

    def __init__(self):
        self.lock = threading.RLock()
        self.bridge_clients, self.monitore = [], []
        self.retained, self.wills, self.mitschnitt = {}, {}, []

    @staticmethod
    def _text(payload):
        return payload.decode("utf-8") if isinstance(payload, (bytes, bytearray)) else str(payload)

    def verteilen(self, absender, topic, payload, retain):
        text = self._text(payload)
        with self.lock:
            self.mitschnitt.append((absender, topic, text, retain))
            if retain:
                if text == "":
                    self.retained.pop(topic, None)
                else:
                    self.retained[topic] = text
            bridges = [c for c in self.bridge_clients if c.verbunden and topic in c.abos]
            monitore = [m for m in self.monitore if any(paho.topic_matches_sub(a, topic) for a, _ in m.abos)]
        for c in bridges:
            c.zustellen(topic, text)
        for m in monitore:
            m.sende(topic, text.encode("utf-8"), qos=1, retain=False)     # live: ohne Retain-Kennzeichen

    def veroeffentlichen(self, topic, payload):
        """Wie die Anlage eines Teams (Stimulus): Befehl auf …/set."""
        self.verteilen("lernplattform", topic, payload, False)

    def monitor_verbinden(self, fc):
        fc.verbinde()
        fc.abo_bestaetigt()
        with self.lock:
            self.monitore.append(fc)
            gespeichert = sorted(self.retained.items())
        for topic, text in gespeichert:                                   # neues Abo: retained zustellen
            if any(paho.topic_matches_sub(a, topic) for a, _ in fc.abos):
                fc.sende(topic, text.encode("utf-8"), qos=1, retain=True)

    def absturz(self, client_id):
        """Verbindung bricht ohne DISCONNECT ab: Broker stellt den Last Will zu."""
        with self.lock:
            client = next(c for c in self.bridge_clients if c.client_id == client_id)
            client.verbunden = False
            topic, payload, retain = self.wills[client_id]
        self.verteilen(client_id, topic, payload, retain)


def paho_klasse(broker):
    class Client:
        def __init__(self, api, client_id, **kw):
            self.client_id, self.abos, self.verbunden = client_id, set(), False
            with broker.lock:
                broker.bridge_clients.append(self)

        def will_set(self, topic, payload, qos, retain):
            broker.wills[self.client_id] = (topic, payload, retain)

        def reconnect_delay_set(self, **k):
            pass

        def connect(self, host, port, keepalive):
            pass

        def loop_start(self):
            self.verbunden = True
            self.on_connect(self, None, None, AP77.Rc(), None)

        def loop_stop(self):
            pass

        def subscribe(self, topic, qos):
            self.abos.add(topic)
            return 0, 1

        def unsubscribe(self, topic):
            self.abos.discard(topic)
            return 0, 1

        def publish(self, topic, payload, qos, retain):
            if self.verbunden:
                broker.verteilen(self.client_id, topic, payload, retain)
            return SimpleNamespace(rc=0, wait_for_publish=lambda t=None: None)

        def disconnect(self):
            self.verbunden = False
            self.on_disconnect(self, None, None, AP77.Rc(), None)

        def zustellen(self, topic, text):
            n = SimpleNamespace(topic=topic, payload=text.encode("utf-8"), retain=False, qos=1)
            t = threading.Thread(target=self.on_message, args=(self, None, n), name="paho")
            t.start()
            t.join(5)
    return Client


class Pruefstand:
    """Teams 1 und 2 mit KNX, Team 3 ohne KNX; ein Monitor; ein Broker; ein Bus."""

    def __init__(self, test, monitor_zuerst=True):
        self.test, self.bus, self.broker, self.bridges = test, AP77.Bus(), VerteilBroker(), {}
        FakeClient.instanzen = []
        self.monitor = mm.MqttMonitor(client_klasse=FakeClient, uhr=Uhr())
        test.addCleanup(self.monitor.stoppen, 2)
        if monitor_zuerst:
            self.monitor_verbinden()
        for team, verbindbar in ((1, True), (2, True), (3, False)):
            tmp = tempfile.TemporaryDirectory(prefix=f"ap9_team{team}_")
            test.addCleanup(tmp.cleanup)
            ordner = Path(tmp.name)
            quelle = AP77.V3.get(team)
            if quelle is None:                                  # Team 3: Kopie des Team-1-Mappings
                daten = json.loads(AP77.V3[1].read_text(encoding="utf-8"))
                daten["team"], daten["name"] = team, f"Kopie V3 Team 1 für Team {team} (AP9)"
                quelle = ordner / "mapping_kopie.json"
                quelle.write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")
            vorbereitung = AktiveKonfiguration(ordner / "aktive_konfiguration.json", team, MappingEngine(
                EngineTabelle.aus_konfiguration(mapping.MappingKonfiguration(name="leer", team=team))))
            uebernahme = vorbereitung.uebernehmen(quelle)
            test.assertTrue(uebernahme.ok, uebernahme.fehler)
            k = konf.pruefe_bridge_konfiguration({"team": team, "broker": "127.0.0.1", "port": 1883,
                                                  "knx_host": "127.0.0.1", "knx_port": 3671, "basis": BASIS,
                                                  "startabfrage": False})
            b = Bridge(k, ordner, xknx_fabrik=AP77.xknx_fabrik(self.bus, team, verbindbar),
                       client_klasse=paho_klasse(self.broker), knx_wiederholung_s=0.05, mqtt_wiederholung_s=0.02,
                       logdatei=False)
            test.addCleanup(b.beenden)
            b.starten()
            self.bridges[team] = b
        test.assertTrue(warte_bis(lambda: all(b.mqtt.ist_verbunden for b in self.bridges.values())))
        test.assertTrue(warte_bis(lambda: self.bridges[1].knx.verbunden and self.bridges[2].knx.verbunden))
        self.monitor.bekannte_topics_setzen({1: {BUERO_1}, 2: {BUERO_2, FLUR_2}, 3: {BUERO_1}})

    def monitor_verbinden(self):
        self.monitor.konfigurieren(MONITOR_KONFIG)
        fc = FakeClient.instanzen[-1]
        self.broker.monitor_verbinden(fc)
        return fc

    def befehl(self, team, rel, payload):
        self.broker.veroeffentlichen(topics.set_topic(team, rel, BASIS), payload)
        self.ruhe()

    def ruhe(self, sekunden=0.3):
        time.sleep(sekunden)
        for b in self.bridges.values():
            if b.laeuft:
                b._in_schleife(lambda: None)

    def z(self, team):
        return self.monitor.zustaende(team)

    def werte(self, team):
        return {e["topic"]: (e["wert"], e["quelle"], e["veraltet"]) for e in self.z(team)["zustaende"]}

    def uebersicht(self):
        return {t["nummer"]: (t["bridge"], t["unbekannt"]) for t in self.z(1)["teams"]}

    def sendewerk(self, team):
        b = self.bridges[team]
        return b._in_schleife(lambda: dict(b.sendewerk.zaehler))


class TestAp9Gesamt(unittest.TestCase):
    def test_a1_zustaende_und_bridge_status_je_team_getrennt(self):
        p = Pruefstand(self)
        u = p.uebersicht()
        self.assertEqual({t: u[t][0] for t in (1, 2, 3)}, {1: "online", 2: "online", 3: "online"})
        self.assertTrue(all(u[t][0] == "unbekannt" for t in range(4, 11)))
        p.befehl(2, FLUR_2, "ON")
        self.assertTrue(warte_bis(lambda: FLUR_2 in p.werte(2)))
        self.assertEqual(p.werte(2)[FLUR_2], ("ON", "live", None))           # live und bestätigt
        self.assertNotIn(FLUR_2, p.werte(1))
        p.befehl(1, BUERO_1, "ON")
        self.assertTrue(warte_bis(lambda: BUERO_1 in p.werte(1) and BUERO_2 in p.werte(2)))
        self.assertEqual(p.werte(1), {BUERO_1: ("ON", "live", None)})
        # Bus-Grenze (AP7.7 T3, F1): dieselbe Status-GA 0/0/2 meldet auch Team 2 – dokumentiert, kein Fehler
        self.assertEqual(p.werte(2)[BUERO_2], ("ON", "live", None))
        for t in range(3, 11):
            self.assertEqual(p.z(t)["zustaende"], [], f"Team {t}")
        self.assertEqual([(t, ga) for t, ga, _ in p.bus.telegramme], [(2, "0/0/3"), (1, "0/0/1")])  # je Befehl eines

    def test_a2_bekannte_topics_kein_eintrag_nicht_im_team_mapping(self):
        p = Pruefstand(self)
        p.befehl(1, BUERO_1, "ON")
        p.befehl(2, FLUR_2, "OFF")
        self.assertTrue(warte_bis(lambda: FLUR_2 in p.werte(2)))
        u = p.uebersicht()
        self.assertEqual({t: u[t][1] for t in range(1, 11)}, dict.fromkeys(range(1, 11), 0))
        self.assertEqual({t["nummer"]: t["bekannt"] for t in p.z(1)["teams"] if t["bekannt"]}, {1: 1, 2: 2})

    def test_a3_regulaerer_stopp_einer_bridge_nur_eigenes_team(self):
        p = Pruefstand(self)
        p.befehl(1, BUERO_1, "ON")
        p.befehl(2, FLUR_2, "ON")
        self.assertTrue(warte_bis(lambda: FLUR_2 in p.werte(2) and BUERO_1 in p.werte(1)))
        self.assertTrue(p.bridges[2].beenden().ok)
        self.assertTrue(warte_bis(lambda: p.uebersicht()[2][0] == "offline"))
        u = p.uebersicht()
        self.assertEqual((u[1][0], u[2][0], u[3][0]), ("online", "offline", "online"))
        self.assertEqual(p.werte(2)[FLUR_2], ("ON", "live", mm.BRIDGE_OFFLINE))     # veraltet nur bei Team 2
        self.assertEqual(p.werte(1)[BUERO_1], ("ON", "live", None))                 # Team 1 bleibt bestätigt
        self.assertEqual(p.z(2)["bridge"]["status"], "offline")
        p.befehl(1, BUERO_1, "OFF")                                                 # Team 1 arbeitet weiter
        self.assertTrue(warte_bis(lambda: p.werte(1)[BUERO_1][0] == "OFF"))
        self.assertEqual(p.sendewerk(1)["ausgefuehrt"], 2)

    def test_a4_absturz_last_will_nur_eigenes_team(self):
        p = Pruefstand(self)
        p.befehl(1, BUERO_1, "ON")
        self.assertTrue(warte_bis(lambda: BUERO_1 in p.werte(1)))
        p.broker.absturz(topics.bridge_client_id(1, BASIS))
        self.assertTrue(warte_bis(lambda: p.uebersicht()[1][0] == "offline"))
        u = p.uebersicht()
        self.assertEqual((u[1][0], u[2][0], u[3][0]), ("offline", "online", "online"))
        self.assertEqual(p.werte(1)[BUERO_1][2], mm.BRIDGE_OFFLINE)
        self.assertEqual(p.werte(2)[BUERO_2][2], None)                              # Team 2 unberührt
        p.befehl(2, FLUR_2, "ON")
        self.assertTrue(warte_bis(lambda: FLUR_2 in p.werte(2)))
        self.assertEqual(p.werte(2)[FLUR_2], ("ON", "live", None))

    def test_a5_befehl_an_team_ohne_knx_ohne_wirkung_auf_andere(self):
        p = Pruefstand(self)
        vorher = {t: p.sendewerk(t)["eingegangen"] for t in (1, 2)}
        p.befehl(3, BUERO_1, "ON")
        z3 = p.sendewerk(3)
        self.assertEqual((z3["eingegangen"], z3["abgelehnt_getrennt"], z3["ausgefuehrt"]), (1, 1, 0))
        self.assertEqual({t: p.sendewerk(t)["eingegangen"] for t in (1, 2)}, vorher)
        self.assertEqual(p.bus.telegramme, [])
        for t in range(1, 11):
            self.assertEqual(p.z(t)["zustaende"], [], f"Team {t}")
        self.assertEqual(p.uebersicht()[3][0], "online")

    def test_a6_spaeter_verbundener_monitor_gespeicherte_meldungen_je_team(self):
        p = Pruefstand(self, monitor_zuerst=False)
        p.befehl(1, BUERO_1, "ON")
        p.befehl(2, FLUR_2, "ON")
        self.assertTrue(warte_bis(lambda: (BASIS + f"/team2/{FLUR_2}/status") in p.broker.retained))
        p.monitor_verbinden()
        self.assertEqual(p.werte(1), {BUERO_1: ("ON", "gespeichert", mm.NICHT_BESTAETIGT)})
        self.assertEqual(p.werte(2), {BUERO_2: ("ON", "gespeichert", mm.NICHT_BESTAETIGT),
                                      FLUR_2: ("ON", "gespeichert", mm.NICHT_BESTAETIGT)})
        self.assertEqual(p.z(3)["zustaende"], [])
        u = p.uebersicht()
        self.assertEqual({t: u[t][0] for t in (1, 2, 3)}, {1: "online", 2: "online", 3: "online"})
        self.assertEqual({t["nummer"]: t["bridge_quelle"] for t in p.z(1)["teams"] if t["nummer"] <= 3},
                         {1: "gespeichert", 2: "gespeichert", 3: "gespeichert"})
        # AP8-Regel 4: Eine Live-Meldung NACH der letzten Online-Meldung der Bridge (hier die gespeicherte) bestätigt
        p.befehl(1, BUERO_1, "OFF")
        self.assertTrue(warte_bis(lambda: p.werte(1)[BUERO_1][0] == "OFF"))
        self.assertEqual(p.werte(1)[BUERO_1], ("OFF", "live", None))
        self.assertEqual(p.werte(2)[FLUR_2], ("ON", "gespeichert", mm.NICHT_BESTAETIGT))   # Team 2 unverändert


if __name__ == "__main__":
    unittest.main()

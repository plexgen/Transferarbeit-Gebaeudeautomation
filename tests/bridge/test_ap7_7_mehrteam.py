"""
AP7.7: Offline-Mehrteamtest mit dem V3-Testmaterial (config/test/mehrteam_v3_team1.json, …_team2.json).

Zwei vollständige Bridges (Team 1 und Team 2, je eigene bridge.json-Angaben und eigener Teamordner) an einem
gemeinsamen, nachgebildeten MQTT-Broker und einem gemeinsamen, nachgebildeten KNX-Bus – wie der Testaufbau mit
einem gemeinsamen KNX Virtual (temporärer Test-Workaround; Zielarchitektur: KNX Virtual auf jedem Schüler-PC).
Echt sind Lebenszyklus, Engine, Sendewerk, Vermittler, Diagnose, KnxKanal (xknx 3.20.0) und MqttKanal; ersetzt
sind nur die KNX/IP-Schnittstelle und der Paho-Client (Muster test_testprofil_kette.py, P-7.4e-11).

Der nachgebildete Bus stellt jedes Telegramm allen anderen Teilnehmern zu; ein Schaltaktor antwortet auf 0/0/1
mit 0/0/2 und auf 0/0/3 mit 0/0/4 (wie KNX Virtual, AP7.6a). Der Broker stellt eine Nachricht nur den Clients
zu, die genau dieses Topic abonniert haben; jede Veröffentlichung wird mit Client-ID protokolliert (wie ein
Mitschnitt auf «#»).

Prüfpunkte nach dem Testplan AP7.7 (Definition F1 «keine teamfremde Reaktion», DPT 1.001):
- T1 Trennung beim Senden: pro Befehl genau ein Telegramm, beim anderen Team «eingegangen» = 0; Flur nur Team 2;
- T2 Topic-Trennung: Abos nur unter dem eigenen Präfix; fremde Präfixe und …/status lösen nichts aus;
  keine Veröffentlichung unter fremdem Präfix;
- T3 Status: gemeinsame GA (Büro) bei beiden Teams – dokumentierte Bus-Grenze, kein Fehler; Flur nur Team 2;
- T4 Gleichzeitig: beide Teams senden praktisch gleichzeitig → je genau ein Telegramm, kein Verlust;
- T5 Online/Last Will je Team, zwei verschiedene Client-IDs;
- P-B1: Bridge 2 ohne KNX-Verbindung lehnt Befehle mit «abgelehnt_getrennt» ab, Bridge 1 arbeitet ungestört.
Keine Netzwerk-, MQTT- oder KNX-Verbindungen; das Testmaterial wird nur gelesen.
"""

import asyncio
import logging
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

import _pfad
from xknx import XKNX
from xknx.cemi import CEMIFrame, CEMILData, CEMIMessageCode
from xknx.core import XknxConnectionState, XknxConnectionType
from xknx.dpt import DPTBinary
from xknx.exceptions import CommunicationError
from xknx.io import ConnectionConfig
from xknx.telegram import GroupAddress, IndividualAddress, Telegram
from xknx.telegram.apci import GroupValueWrite

from bridge.aktive_konfig import AktiveKonfiguration
from bridge.engine import EngineTabelle, MappingEngine
from bridge.lebenszyklus import Bridge
from common import import_export as ie
from common import konfiguration as konf
from common import mapping, topics

logging.getLogger("xknx").addHandler(logging.NullHandler())

TESTMATERIAL = _pfad.PROJEKT / "config" / "test"
V3 = {1: TESTMATERIAL / "mehrteam_v3_team1.json", 2: TESTMATERIAL / "mehrteam_v3_team2.json"}
BASIS = topics.BASIS_STANDARD                                   # wie python -m bridge --einrichten

BUERO_1 = "Beleuchtung/Erdgeschoss/Buero/EIN_AUS"               # Team 1: Büro
BUERO_2, FLUR_2 = "Licht/Buero/SCHALTEN", "Licht/Flur/SCHALTEN"  # Team 2: Büro (andere Benennung) und Flur
AKTOR = {"0/0/1": "0/0/2", "0/0/3": "0/0/4"}                    # Schalt-GA → Status-GA (Schaltaktor)
AKTOR_ADRESSE = "1.1.2"


def warte_bis(bedingung, timeout=5.0):
    ende = time.monotonic() + timeout
    while time.monotonic() < ende:
        if bedingung():
            return True
        time.sleep(0.005)
    return bedingung()


# ------------------------------------------------------------------
# Gemeinsamer KNX-Bus (nachgebildet)
# ------------------------------------------------------------------

class Bus:
    def __init__(self):
        self.lock = threading.Lock()
        self.teilnehmer = {}                                    # Team → FakeSchnittstelle
        self.telegramme = []                                    # (Absender, GA, Rohwert) in Sendereihenfolge
        self.aktor_aktiv = True

    def senden(self, absender, telegram):
        roh = int(telegram.payload.value.value)
        with self.lock:
            self.telegramme.append((absender, str(telegram.destination_address), roh))
            andere = [s for t, s in self.teilnehmer.items() if t != absender]
        for s in andere:                                        # alle anderen Teilnehmer sehen das Telegramm
            s.zustellen(telegram)
        status = AKTOR.get(str(telegram.destination_address))
        if status and self.aktor_aktiv:                         # Schaltaktor meldet den Zustand an alle
            antwort = Telegram(destination_address=GroupAddress(status),
                               source_address=IndividualAddress(AKTOR_ADRESSE),
                               payload=GroupValueWrite(DPTBinary(roh)))
            with self.lock:
                alle = list(self.teilnehmer.values())
            for s in alle:
                s.zustellen(antwort)

    def von(self, team):
        return [(ga, roh) for t, ga, roh in self.telegramme if t == team]


class FakeSchnittstelle:
    def __init__(self, xknx, bus, team, verbindbar):
        self.xknx, self.bus, self.team, self.verbindbar = xknx, bus, team, verbindbar
        self.connection_config = ConnectionConfig()
        self.verbunden = False
        self.schleife = None

    async def start(self):
        if not self.verbindbar:                                 # P-B1: KNX Virtual nimmt keinen weiteren Tunnel an
            raise CommunicationError("Tunnelverbindung abgelehnt (nachgebildet)")
        self.schleife = asyncio.get_running_loop()
        self.xknx.current_address = IndividualAddress(f"1.1.{250 + self.team}")
        self.verbunden = True
        with self.bus.lock:
            self.bus.teilnehmer[self.team] = self
        self.xknx.connection_manager.connection_state_changed(XknxConnectionState.CONNECTED,
                                                              XknxConnectionType.TUNNEL_UDP)

    async def stop(self):
        self.verbunden = False
        with self.bus.lock:
            self.bus.teilnehmer.pop(self.team, None)
        self.xknx.connection_manager.connection_state_changed(XknxConnectionState.DISCONNECTED)

    async def send_cemi(self, cemi):
        if not self.verbunden:
            raise CommunicationError("KNX/IP interface not connected")
        bestaetigung = CEMIFrame(code=CEMIMessageCode.L_DATA_CON, data=cemi.data).to_knx()
        asyncio.get_running_loop().call_soon(self.xknx.cemi_handler.handle_raw_cemi, bestaetigung)
        self.bus.senden(self.team, cemi.data.telegram())

    def zustellen(self, telegram):                              # aus beliebigem Thread, ohne zu blockieren
        daten = CEMIFrame(code=CEMIMessageCode.L_DATA_IND, data=CEMILData.init_from_telegram(telegram)).to_knx()
        if self.schleife is not None and not self.schleife.is_closed():
            self.schleife.call_soon_threadsafe(self.xknx.cemi_handler.handle_raw_cemi, daten)


def xknx_fabrik(bus, team, verbindbar=True):
    def fabrik():
        x = XKNX(rate_limit=0, state_updater=False)
        x.knxip_interface = FakeSchnittstelle(x, bus, team, verbindbar)
        return x
    return fabrik


# ------------------------------------------------------------------
# Gemeinsamer MQTT-Broker (nachgebildet)
# ------------------------------------------------------------------

class Rc:
    is_failure = False

    def __str__(self):
        return "Success"


class Broker:
    def __init__(self):
        self.lock = threading.Lock()
        self.clients = []
        self.mitschnitt = []                                    # (Client-ID, Topic, Payload, Retain)
        self.wills = {}                                         # Client-ID → (Topic, Payload, Retain)

    def abonnenten(self, topic):
        with self.lock:
            return [c for c in self.clients if topic in c.abos]

    def veroeffentlichen(self, topic, payload, retain=False):
        """Wie ein Lernplattform-Client: Zustellung nur an Clients mit genau diesem Abo."""
        with self.lock:
            self.mitschnitt.append(("lernplattform", topic, payload, retain))
        for c in self.abonnenten(topic):
            c.zustellen(topic, payload, retain)
        return len(self.abonnenten(topic))


def paho_klasse(broker):
    class Client:
        def __init__(self, api, client_id):
            self.client_id, self.abos = client_id, set()
            with broker.lock:
                broker.clients.append(self)

        def will_set(self, topic, payload, qos, retain):
            broker.wills[self.client_id] = (topic, payload, retain)

        def reconnect_delay_set(self, **k):
            pass

        def connect(self, host, port, keepalive):
            pass

        def loop_start(self):
            self.on_connect(self, None, None, Rc(), None)

        def loop_stop(self):
            pass

        def subscribe(self, topic, qos):
            self.abos.add(topic)
            return 0, 1

        def unsubscribe(self, topic):
            self.abos.discard(topic)
            return 0, 1

        def publish(self, topic, payload, qos, retain):
            with broker.lock:
                broker.mitschnitt.append((self.client_id, topic, payload, retain))
            return SimpleNamespace(rc=0, wait_for_publish=lambda t=None: None)

        def disconnect(self):
            self.on_disconnect(self, None, None, Rc(), None)

        def zustellen(self, topic, payload, retain):
            n = SimpleNamespace(topic=topic, payload=payload.encode("utf-8"), retain=retain, qos=1)
            t = threading.Thread(target=self.on_message, args=(self, None, n), name="paho")
            t.start()
            t.join(5)
    return Client


# ------------------------------------------------------------------
# Prüfstand: zwei Bridges, ein Broker, ein Bus
# ------------------------------------------------------------------

class Pruefstand:
    def __init__(self, test, *, knx_team2=True):
        self.test, self.bus, self.broker, self.bridges = test, Bus(), Broker(), {}
        for team, verbindbar in ((1, True), (2, knx_team2)):
            tmp = tempfile.TemporaryDirectory(prefix=f"ap77_team{team}_")
            test.addCleanup(tmp.cleanup)
            ordner = Path(tmp.name)
            vorbereitung = AktiveKonfiguration(ordner / "aktive_konfiguration.json", team, MappingEngine(
                EngineTabelle.aus_konfiguration(mapping.MappingKonfiguration(name="leer", team=team))))
            uebernahme = vorbereitung.uebernehmen(V3[team])           # wie «Mapping-Datei übernehmen»
            test.assertTrue(uebernahme.ok, uebernahme.fehler)
            k = konf.pruefe_bridge_konfiguration({"team": team, "broker": "127.0.0.1", "port": 1883,
                                                  "knx_host": "127.0.0.1", "knx_port": 3671, "basis": BASIS,
                                                  "startabfrage": False})  # Inhalt wie --einrichten
            b = Bridge(k, ordner, xknx_fabrik=xknx_fabrik(self.bus, team, verbindbar),
                       client_klasse=paho_klasse(self.broker), knx_wiederholung_s=0.05, mqtt_wiederholung_s=0.02,
                       logdatei=False)
            test.addCleanup(b.beenden)
            b.starten()
            self.bridges[team] = b
        test.assertTrue(warte_bis(lambda: all(b.mqtt.ist_verbunden for b in self.bridges.values())))
        test.assertTrue(warte_bis(lambda: self.bridges[1].knx.verbunden))
        if knx_team2:
            test.assertTrue(warte_bis(lambda: self.bridges[2].knx.verbunden))

    def befehl(self, team, rel, payload, ziel_team=None):
        """Befehl unter dem Präfix von ziel_team (Standard: team) veröffentlichen und Übergabe abwarten."""
        n = self.broker.veroeffentlichen(topics.set_topic(ziel_team or team, rel, BASIS), payload)
        for b in self.bridges.values():
            b._in_schleife(lambda: None)
        return n

    def ruhe(self, sekunden=0.3):
        time.sleep(sekunden)
        for b in self.bridges.values():
            b._in_schleife(lambda: None)

    def zaehler(self, team, komponente):
        b = self.bridges[team]
        quelle = {"sendewerk": b.sendewerk, "mqtt": b.mqtt, "vermittler": b.vermittler}[komponente]
        return b._in_schleife(lambda: dict(quelle.zaehler))

    def client_id(self, team):
        return topics.bridge_client_id(team, BASIS)

    def status(self, team):
        """Statusmeldungen der Zuordnungen von Team <team> (ohne Online-Status)."""
        online = topics.online_topic(team, "bridge", BASIS)
        return [(t, p) for c, t, p, _ in self.broker.mitschnitt if c == self.client_id(team) and t != online]


# ------------------------------------------------------------------
# Tests
# ------------------------------------------------------------------

class TestTestmaterial(unittest.TestCase):
    def test_v3_definition(self):
        """V3: beide Teams Büro (0/0/1, 0/0/2) mit unterschiedlicher Benennung, nur Team 2 zusätzlich Flur; nur 1.001."""
        k = {team: ie.importiere_datei(pfad, erwartetes_team=team) for team, pfad in V3.items()}
        ga = {team: {z.gruppenadresse for z in kk.zuordnungen} for team, kk in k.items()}
        self.assertEqual(ga, {1: {"0/0/1", "0/0/2"}, 2: {"0/0/1", "0/0/2", "0/0/3", "0/0/4"}})
        self.assertEqual({z.dpt for kk in k.values() for z in kk.zuordnungen}, {"1.001"})
        self.assertTrue(all(z.aktiv for kk in k.values() for z in kk.zuordnungen))
        self.assertFalse({z.topic for z in k[1].zuordnungen} & {z.topic for z in k[2].zuordnungen})
        for kk in k.values():
            self.assertIn("Testmaterial, kein Standard", kk.name)
            self.assertEqual(mapping.hinweise(kk), [])


class TestTrennungBeimSenden(unittest.TestCase):
    def test_t1_buero_je_team_genau_ein_telegramm(self):
        p = Pruefstand(self)
        self.assertEqual(p.befehl(1, BUERO_1, "ON"), 1)                  # genau ein Abonnent: Bridge 1
        self.assertTrue(warte_bis(lambda: len(p.bus.telegramme) == 1))
        p.ruhe()
        self.assertEqual(p.bus.telegramme, [(1, "0/0/1", 1)])
        self.assertEqual(p.zaehler(2, "sendewerk")["eingegangen"], 0)    # Bridge 2 nimmt nichts an
        self.assertEqual(p.befehl(2, BUERO_2, "OFF"), 1)
        self.assertTrue(warte_bis(lambda: len(p.bus.telegramme) == 2))
        p.ruhe()
        self.assertEqual(p.bus.telegramme, [(1, "0/0/1", 1), (2, "0/0/1", 0)])
        self.assertEqual((p.zaehler(1, "sendewerk")["eingegangen"], p.zaehler(2, "sendewerk")["eingegangen"]), (1, 1))

    def test_t1_flur_nur_team_2(self):
        p = Pruefstand(self)
        self.assertEqual(p.befehl(2, FLUR_2, "ON"), 1)
        self.assertTrue(warte_bis(lambda: p.bus.telegramme == [(2, "0/0/3", 1)]))
        self.assertEqual(p.befehl(1, FLUR_2, "ON"), 0)                   # Team 1 hat keinen Flur: kein Abonnent
        self.assertEqual(p.befehl(1, "Beleuchtung/Erdgeschoss/Flur/EIN_AUS", "ON"), 0)
        p.ruhe()
        self.assertEqual(p.bus.telegramme, [(2, "0/0/3", 1)])
        self.assertEqual(p.zaehler(1, "sendewerk")["eingegangen"], 0)

    def test_eingehende_fremdtelegramme_erzeugen_keinen_befehl(self):
        """Bridge 2 sieht das Büro-Telegramm von Bridge 1 auf dem Bus (0/0/1, nur MQTT → KNX): kein Status, kein Befehl."""
        p = Pruefstand(self)
        p.bus.aktor_aktiv = False                                        # nur das Schalttelegramm selbst
        p.befehl(1, BUERO_1, "ON")
        p.ruhe()
        self.assertEqual(p.bus.telegramme, [(1, "0/0/1", 1)])
        self.assertEqual(p.status(1) + p.status(2), [])
        self.assertEqual(p.zaehler(2, "vermittler")["befehle_erzeugt"], 0)


class TestTopicTrennung(unittest.TestCase):
    def test_t2_abos_nur_unter_eigenem_praefix(self):
        p = Pruefstand(self)
        abos = {c.client_id: c.abos for c in p.broker.clients}
        self.assertEqual(abos[p.client_id(1)], {topics.set_topic(1, BUERO_1, BASIS)})
        self.assertEqual(abos[p.client_id(2)], {topics.set_topic(2, BUERO_2, BASIS), topics.set_topic(2, FLUR_2, BASIS)})
        for team in (1, 2):
            self.assertTrue(all(t.startswith(topics.team_praefix(team, BASIS) + "/") and t.endswith("/set")
                                for t in abos[p.client_id(team)]))

    def test_t2_fremde_praefixe_und_status_loesen_nichts_aus(self):
        p = Pruefstand(self)
        fremd = (topics.set_topic(2, BUERO_1, BASIS),                   # Benennung Team 1 unter Team 2
                 topics.set_topic(1, BUERO_2, BASIS),                   # Benennung Team 2 unter Team 1
                 topics.status_topic(1, BUERO_1, BASIS), topics.status_topic(2, BUERO_2, BASIS),
                 topics.set_topic(3, BUERO_1, BASIS),                   # drittes Team
                 topics.set_topic(1, BUERO_1, "Andere-Basis"))          # fremde Basis
        for t in fremd:
            self.assertEqual(p.broker.veroeffentlichen(t, "ON"), 0)
        p.ruhe()
        self.assertEqual(p.bus.telegramme, [])
        for team in (1, 2):
            self.assertEqual(p.zaehler(team, "sendewerk")["eingegangen"], 0)

    def test_t2_keine_veroeffentlichung_unter_fremdem_praefix(self):
        p = Pruefstand(self)
        for team, rel in ((1, BUERO_1), (2, BUERO_2), (2, FLUR_2)):
            p.befehl(team, rel, "ON")
        self.assertTrue(warte_bis(lambda: len(p.status(1)) >= 2 and len(p.status(2)) >= 3))
        p.ruhe()
        for team in (1, 2):
            eigene = [t for c, t, _, _ in p.broker.mitschnitt if c == p.client_id(team)]
            self.assertTrue(eigene)
            self.assertTrue(all(t.startswith(topics.team_praefix(team, BASIS) + "/") for t in eigene), eigene)


class TestStatus(unittest.TestCase):
    def test_t3_gemeinsame_ga_bei_beiden_teams_flur_nur_team_2(self):
        p = Pruefstand(self)
        p.befehl(1, BUERO_1, "ON")                                       # Aktor meldet 0/0/2 = 1 an alle
        self.assertTrue(warte_bis(lambda: p.status(1) and p.status(2)))
        p.ruhe()
        self.assertEqual(p.status(1), [(topics.status_topic(1, BUERO_1, BASIS), "ON")])
        self.assertEqual(p.status(2), [(topics.status_topic(2, BUERO_2, BASIS), "ON")])   # Bus-Grenze, kein Fehler
        p.befehl(2, FLUR_2, "ON")                                        # Aktor meldet 0/0/4 = 1
        self.assertTrue(warte_bis(lambda: len(p.status(2)) == 2))
        p.ruhe()
        self.assertEqual(p.status(2)[-1], (topics.status_topic(2, FLUR_2, BASIS), "ON"))
        self.assertEqual(len(p.status(1)), 1)                            # Flur-Status nur bei Team 2
        for team in (1, 2):                                              # Status retained (wie AP7.6)
            self.assertTrue(all(r for c, t, _, r in p.broker.mitschnitt
                                if c == p.client_id(team) and t.endswith("/status") and "/bridge/" not in t))


class TestGleichzeitig(unittest.TestCase):
    def test_t4_beide_teams_fast_gleichzeitig(self):
        p = Pruefstand(self)
        p.bus.aktor_aktiv = False
        start = threading.Barrier(2)
        zeiten = {}

        def senden(team, rel, wert):
            start.wait(5)
            zeiten[team] = time.monotonic()
            p.broker.veroeffentlichen(topics.set_topic(team, rel, BASIS), wert)
        threads = [threading.Thread(target=senden, args=a) for a in ((1, BUERO_1, "ON"), (2, BUERO_2, "OFF"))]
        for t in threads:
            t.start()
        for t in threads:
            t.join(10)
        self.assertLess(abs(zeiten[1] - zeiten[2]), 0.1)                  # Abstand unter 100 ms
        self.assertTrue(warte_bis(lambda: len(p.bus.telegramme) == 2))
        p.ruhe()
        self.assertEqual((p.bus.von(1), p.bus.von(2)), ([("0/0/1", 1)], [("0/0/1", 0)]))
        for team in (1, 2):
            sw = p.zaehler(team, "sendewerk")
            self.assertEqual((sw["eingegangen"], sw["angenommen"], sw["ausgefuehrt"], sw["sendefehler"]), (1, 1, 1, 0))


class TestOnline(unittest.TestCase):
    def test_t5_client_ids_und_last_will_je_team(self):
        p = Pruefstand(self)
        ids = [c.client_id for c in p.broker.clients]
        self.assertEqual(sorted(ids), sorted([p.client_id(1), p.client_id(2)]))
        self.assertNotEqual(p.client_id(1), p.client_id(2))
        for team in (1, 2):
            will = p.broker.wills[p.client_id(team)]
            self.assertEqual((will[0], will[1], will[2]), (topics.online_topic(team, "bridge", BASIS), "offline", True))
            online = [pl for c, t, pl, _ in p.broker.mitschnitt
                      if c == p.client_id(team) and t == topics.online_topic(team, "bridge", BASIS)]
            self.assertEqual(online[:1], ["online"])


class TestPlanB(unittest.TestCase):
    def test_p_b1_bridge_2_ohne_knx_lehnt_ab_bridge_1_ungestoert(self):
        p = Pruefstand(self, knx_team2=False)
        self.assertFalse(p.bridges[2].knx.verbunden)
        p.befehl(2, BUERO_2, "ON")
        self.assertTrue(warte_bis(lambda: p.zaehler(2, "sendewerk")["abgelehnt_getrennt"] == 1))
        p.befehl(1, BUERO_1, "ON")
        self.assertTrue(warte_bis(lambda: p.bus.telegramme == [(1, "0/0/1", 1)]))
        p.ruhe()
        self.assertEqual(p.bus.telegramme, [(1, "0/0/1", 1)])            # nur Bridge 1 sendet
        sw1 = p.zaehler(1, "sendewerk")
        self.assertEqual((sw1["angenommen"], sw1["ausgefuehrt"]), (1, 1))
        self.assertEqual(p.zaehler(2, "sendewerk")["angenommen"], 0)
        self.assertTrue(p.bridges[1].laeuft)


if __name__ == "__main__":
    unittest.main()

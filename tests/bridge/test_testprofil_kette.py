"""
AP7.6c: Offline-Kettentest mit dem Original-Testprofil (config/test/testprofil_original_bridge.json).

Echt: die ganze Bridge (Lebenszyklus, AktiveKonfiguration, Engine, Sendewerk, Vermittler, Diagnose, KnxKanal mit
xknx 3.20.0, MqttKanal) mit der Beispielkonfiguration config/test/beispiel_bridge.json (Team 3, Basis B-TGA-23-T-a).
Ersetzt sind nur die KNX/IP-Schnittstelle (über xknx_fabrik) und der Paho-Client (über client_klasse); beide sind
nach dem Muster von test_lebenszyklus.py lokal nachgebildet (P-7.4e-11: keine Importe aus anderen Testmodulen).
Die nachgebildete KNX-Schnittstelle zeichnet jedes ausgehende cEMI-Telegramm mit Zieladresse und Rohnutzdaten auf.
Keine Netzwerk-, MQTT- oder KNX-Verbindungen; Testprofil und Beispielkonfiguration werden nur gelesen.

Hinweis zu 0/0/11 und 0/0/14: Die Tests weisen nur die Softwareverarbeitung nach. In KNX Virtual wurde auf diesen
GA keine Positionsrückmeldung beobachtet (AP7.6a); ein realer Telegrammnachweis fehlt.
"""

import asyncio
import json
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
from xknx.dpt import DPTArray, DPTBinary
from xknx.io import ConnectionConfig
from xknx.telegram import GroupAddress, IndividualAddress, Telegram
from xknx.telegram.apci import GroupValueResponse, GroupValueWrite

from bridge import knx_kanal as kk
from bridge.aktive_konfig import AktiveKonfiguration
from bridge.engine import FEHLER, EngineTabelle, MappingEngine
from bridge.lebenszyklus import Bridge
from common import dpt, mapping, topics
from common import konfiguration as konf

logging.getLogger("xknx").addHandler(logging.NullHandler())

PROFIL = _pfad.PROJEKT / "config" / "test" / "testprofil_original_bridge.json"
BEISPIEL = _pfad.PROJEKT / "config" / "test" / "beispiel_bridge.json"
TEAM, BASIS = 3, "B-TGA-23-T-a"
EIGENE_ADRESSE = "1.1.250"

BUERO = "Beleuchtung/Erdgeschoss/Buero/EIN_AUS"
FLUR = "Beleuchtung/Erdgeschoss/Flur/EIN_AUS"
HAUPT = "Beleuchtung/Erdgeschoss/Hauptschalter/EIN_AUS"
DIMMEN = "Beleuchtung/Erdgeschoss/Dimmen/EIN_AUS"
FEEDBACK = "Beleuchtung/Erdgeschoss/Dimmen/FEEDBACK"
CONTROL = "Beleuchtung/Erdgeschoss/Dimmen/CONTROL"
R_BEWEGEN, R_SCHRITT, R_POS = "Beschattung/Rollladen/BEWEGEN", "Beschattung/Rollladen/SCHRITT_STOP", \
    "Beschattung/Rollladen/POSITION"
J_BEWEGEN, J_SCHRITT, J_POS = "Beschattung/Jalousie/BEWEGEN", "Beschattung/Jalousie/SCHRITT_STOP", \
    "Beschattung/Jalousie/POSITION"
WINKEL = "Beschattung/Jalousie/LAMELLEN_WINKEL"

SENDENDE = (BUERO, FLUR, HAUPT, DIMMEN, CONTROL, R_BEWEGEN, R_SCHRITT, J_BEWEGEN, J_SCHRITT)

# (relatives Topic, MQTT-Nutzdaten, erwartete GA, erwartete Rohnutzdaten DPTBinary) – je genau ein Telegramm
BEFEHLE = (
    (BUERO, "ON", "0/0/1", 1), (BUERO, "OFF", "0/0/1", 0),
    (FLUR, "ON", "0/0/3", 1), (FLUR, "OFF", "0/0/3", 0),
    (HAUPT, "ON", "0/0/5", 1), (HAUPT, "OFF", "0/0/5", 0),
    (DIMMEN, "ON", "0/0/6", 1), (DIMMEN, "OFF", "0/0/6", 0),
    # 3.007: Bit 3 = Richtung (1 heller), Bit 0–2 = Schrittcode
    (CONTROL, "UP", "0/0/8", 0b1011), (CONTROL, "DOWN", "0/0/8", 0b0011),
    (CONTROL, "UP:1", "0/0/8", 0b1001), (CONTROL, "UP:5", "0/0/8", 0b1101), (CONTROL, "UP:7", "0/0/8", 0b1111),
    (CONTROL, "DOWN:1", "0/0/8", 0b0001), (CONTROL, "DOWN:5", "0/0/8", 0b0101),
    (CONTROL, "STOP", "0/0/8", 0b0000),
    # 1.008: UP = 0, DOWN = 1
    (R_BEWEGEN, "UP", "0/0/9", 0), (R_BEWEGEN, "DOWN", "0/0/9", 1),
    (J_BEWEGEN, "UP", "0/0/12", 0), (J_BEWEGEN, "DOWN", "0/0/12", 1),
    # 1.007 mit E16-Übersetzung: STEP_UP → DECREASE (0), STEP_DOWN → INCREASE (1), STOP → INCREASE (1, P11)
    (R_SCHRITT, "STEP_UP", "0/0/10", 0), (R_SCHRITT, "STEP_DOWN", "0/0/10", 1), (R_SCHRITT, "STOP", "0/0/10", 1),
    (J_SCHRITT, "STEP_UP", "0/0/13", 0), (J_SCHRITT, "STEP_DOWN", "0/0/13", 1), (J_SCHRITT, "STOP", "0/0/13", 1),
)

# (GA, Nutzdaten, Status-Topic, erwarteter MQTT-Text)
MELDUNGEN = (
    ("0/0/2", DPTBinary(1), BUERO, "ON"), ("0/0/2", DPTBinary(0), BUERO, "OFF"),
    ("0/0/4", DPTBinary(1), FLUR, "ON"), ("0/0/4", DPTBinary(0), FLUR, "OFF"),
    ("0/0/7", DPTArray((0xFF,)), FEEDBACK, "100"), ("0/0/7", DPTArray((0xDF,)), FEEDBACK, "87"),
    ("0/0/7", DPTArray((0x00,)), FEEDBACK, "0"),
    ("0/0/11", DPTArray((0x80,)), R_POS, "50"),          # nur Software (kein realer Nachweis, AP7.6a)
    ("0/0/14", DPTArray((0x40,)), J_POS, "25"),          # nur Software (kein realer Nachweis, AP7.6a)
)


def warte_bis(bedingung, timeout=5.0):
    ende = time.monotonic() + timeout
    while time.monotonic() < ende:
        if bedingung():
            return True
        time.sleep(0.005)
    return bedingung()


# ------------------------------------------------------------------
# Nachgebildete KNX/IP-Schnittstelle (xknx bleibt echt) – Muster test_lebenszyklus.py
# ------------------------------------------------------------------

class KnxSteuerung:
    def __init__(self):
        self.gesendet = []                                   # (GA, Dienst, Rohwert) je ausgehendem cEMI-Telegramm
        self.aktiv = None


class FakeSchnittstelle:
    def __init__(self, xknx, s):
        self.xknx, self.s = xknx, s
        self.connection_config = ConnectionConfig()
        self.verbunden = False

    async def start(self):
        self.xknx.current_address = IndividualAddress(EIGENE_ADRESSE)
        self.verbunden = True
        self.xknx.connection_manager.connection_state_changed(XknxConnectionState.CONNECTED,
                                                              XknxConnectionType.TUNNEL_UDP)
        self.s.aktiv = self

    async def stop(self):
        self.verbunden = False
        self.xknx.connection_manager.connection_state_changed(XknxConnectionState.DISCONNECTED)

    async def send_cemi(self, cemi):
        telegram = cemi.data.telegram()
        nutzdaten = telegram.payload.value
        roh = int(nutzdaten.value) if isinstance(nutzdaten, DPTBinary) else tuple(nutzdaten.value)
        self.s.gesendet.append((str(telegram.destination_address), type(telegram.payload).__name__, roh))
        bestaetigung = CEMIFrame(code=CEMIMessageCode.L_DATA_CON, data=cemi.data).to_knx()
        asyncio.get_running_loop().call_soon(self.xknx.cemi_handler.handle_raw_cemi, bestaetigung)

    def empfangen(self, telegram):                           # in der KNX-Schleife aufrufen
        daten = CEMILData.init_from_telegram(telegram)
        self.xknx.cemi_handler.handle_raw_cemi(CEMIFrame(code=CEMIMessageCode.L_DATA_IND, data=daten).to_knx())


def xknx_fabrik(s):
    def fabrik():
        x = XKNX(rate_limit=0, state_updater=False)
        x.knxip_interface = FakeSchnittstelle(x, s)
        return x
    return fabrik


# ------------------------------------------------------------------
# Nachgebildeter Paho-Client – Muster test_lebenszyklus.py
# ------------------------------------------------------------------

class Rc:
    is_failure = False

    def __str__(self):
        return "Success"


class MqttSteuerung:
    def __init__(self):
        self.clients, self.gesendet, self.abos = [], [], []


def paho_klasse(s):
    class Client:
        def __init__(self, api, client_id):
            self.client_id = client_id
            s.clients.append(self)

        def will_set(self, topic, payload, qos, retain):
            s.will = (topic, payload, qos, retain)

        def reconnect_delay_set(self, **k):
            pass

        def connect(self, host, port, keepalive):
            pass

        def loop_start(self):
            self.on_connect(self, None, None, Rc(), None)

        def loop_stop(self):
            pass

        def subscribe(self, topic, qos):
            s.abos.append((topic, qos))
            return 0, 1

        def unsubscribe(self, topic):
            return 0, 1

        def publish(self, topic, payload, qos, retain):
            s.gesendet.append((topic, payload, qos, retain))
            return SimpleNamespace(rc=0, wait_for_publish=lambda t=None: None)

        def disconnect(self):
            self.on_disconnect(self, None, None, Rc(), None)

        def nachricht(self, topic, payload, retain=False):
            n = SimpleNamespace(topic=topic, payload=payload.encode("utf-8"), retain=retain, qos=1)
            t = threading.Thread(target=self.on_message, args=(self, None, n), name="paho")
            t.start()
            t.join(5)
    return Client


# ------------------------------------------------------------------
# Prüfstand: ganze Bridge mit Testprofil und Beispielkonfiguration
# ------------------------------------------------------------------

class Pruefstand:
    def __init__(self, test):
        tmp = tempfile.TemporaryDirectory(prefix="ap76c_")
        test.addCleanup(tmp.cleanup)
        self.test = test
        self.ordner = Path(tmp.name)
        vorbereitung = AktiveKonfiguration(self.ordner / "aktive_konfiguration.json", TEAM, MappingEngine(
            EngineTabelle.aus_konfiguration(mapping.MappingKonfiguration(name="leer", team=TEAM))))
        uebernahme = vorbereitung.uebernehmen(PROFIL)                      # wie «Mapping-Datei übernehmen»
        test.assertTrue(uebernahme.ok, uebernahme.fehler)
        self.konfiguration = konf.lade_bridge_konfiguration(BEISPIEL)
        test.assertEqual((self.konfiguration.team, self.konfiguration.basis), (TEAM, BASIS))
        self.knx, self.mqtt = KnxSteuerung(), MqttSteuerung()
        self.b = Bridge(self.konfiguration, self.ordner, xknx_fabrik=xknx_fabrik(self.knx),
                        client_klasse=paho_klasse(self.mqtt), knx_wiederholung_s=0.02, mqtt_wiederholung_s=0.02,
                        logdatei=False)
        test.addCleanup(self.b.beenden)
        self.b.starten()
        test.assertTrue(warte_bis(lambda: self.b.knx.verbunden and self.b.mqtt.ist_verbunden), "nicht verbunden")
        test.assertEqual(self.b.start_uebernahme.name, "Testprofil Original-Bridge (Testmaterial, kein Standard)")

    # MQTT → Bridge
    def nachricht(self, topic, payload, retain=False):
        self.mqtt.clients[-1].nachricht(topic, payload, retain)
        self.b._in_schleife(lambda: None)                    # Übergabe an die Schleife abwarten

    def befehl(self, rel, payload):
        self.nachricht(topics.set_topic(TEAM, rel, BASIS), payload)

    # KNX → Bridge
    def knx_ein(self, ga, nutzdaten, quelle="1.1.2", dienst=GroupValueWrite):
        t = Telegram(destination_address=GroupAddress(ga), source_address=IndividualAddress(quelle),
                     payload=dienst(nutzdaten))
        self.b._in_schleife(lambda: self.knx.aktiv.empfangen(t))

    # Auswertung
    def status(self):
        """Veröffentlichte Statusmeldungen der Zuordnungen (ohne Online-Status der Bridge)."""
        online = topics.online_topic(TEAM, "bridge", BASIS)
        return [g for g in self.mqtt.gesendet if g[0] != online]

    def ruhe(self, sekunden=0.3):
        """Kurz warten, damit ein (fälschlich) erzeugtes Telegramm sicher gesendet worden wäre."""
        time.sleep(sekunden)
        self.b._in_schleife(lambda: None)

    def zaehler(self, komponente):
        """Aktuelle Zähler direkt aus der Komponente (in der Schleife gelesen; das Abbild kann älter sein)."""
        quelle = {"sendewerk": self.b.sendewerk, "mqtt": self.b.mqtt, "vermittler": self.b.vermittler}[komponente]
        return self.b._in_schleife(lambda: dict(quelle.zaehler))

    def monitor_ausgehend(self):
        return [(e.ga, e.nutzdaten) for e in self.b.vermittler.abbild().monitor
                if e.richtung == kk.AUSGEHEND and e.art == kk.GESENDET]

    def fehler(self):
        return [e for e in self.b.vermittler.abbild().protokoll if e.stufe == FEHLER]


def status_topic(rel):
    return topics.status_topic(TEAM, rel, BASIS)


# ------------------------------------------------------------------
# Tests
# ------------------------------------------------------------------

class TestAbosUndTabelle(unittest.TestCase):
    def test_abos_genau_die_sendenden_set_topics(self):
        """S1: genau die …/set-Topics der 9 aktiven sendenden Zuordnungen, QoS 1; kein …/status, nicht 0/0/15."""
        p = Pruefstand(self)
        self.assertEqual(sorted(p.mqtt.abos), sorted((topics.set_topic(TEAM, rel, BASIS), 1) for rel in SENDENDE))
        self.assertFalse([t for t, _ in p.mqtt.abos if not t.endswith("/set")])
        self.assertNotIn(topics.set_topic(TEAM, WINKEL, BASIS), [t for t, _ in p.mqtt.abos])

    def test_inaktive_zuordnung_nicht_in_der_engine(self):
        p = Pruefstand(self)
        tabelle = p.b.engine.tabelle
        self.assertEqual(tabelle.sendende_topics, frozenset(SENDENDE))
        self.assertIsNone(tabelle.sendende(WINKEL))
        self.assertEqual(tabelle.meldende("0/0/15"), ())


class TestMqttZuKnx(unittest.TestCase):
    def test_jede_sendende_zuordnung_genau_ein_telegramm(self):
        p = Pruefstand(self)
        for i, (rel, payload, ga, roh) in enumerate(BEFEHLE, start=1):
            p.befehl(rel, payload)
            self.assertTrue(warte_bis(lambda: len(p.knx.gesendet) >= i), f"kein Telegramm für {rel} = {payload}")
            self.assertEqual(p.knx.gesendet[-1], (ga, "GroupValueWrite", roh), f"{rel} = {payload}")
        p.ruhe()
        self.assertEqual(p.knx.gesendet, [(ga, "GroupValueWrite", roh) for _, _, ga, roh in BEFEHLE])
        self.assertEqual(p.monitor_ausgehend(), [(ga, str(roh)) for _, _, ga, roh in BEFEHLE])
        sw = p.zaehler("sendewerk")
        self.assertEqual((sw["angenommen"], sw["ausgefuehrt"], sw["sendefehler"]), (len(BEFEHLE), len(BEFEHLE), 0))
        self.assertEqual(p.status(), [])                                    # Befehle erzeugen keinen Status
        self.assertEqual(p.fehler(), [])
        self.assertEqual({ga for _, _, ga, _ in BEFEHLE},
                         {"0/0/1", "0/0/3", "0/0/5", "0/0/6", "0/0/8", "0/0/9", "0/0/10", "0/0/12", "0/0/13"})

    def test_ungueltige_werte_erzeugen_kein_telegramm(self):
        ungueltig = ((BUERO, "VIELLEICHT"), (BUERO, "1"), (HAUPT, "EIN"), (DIMMEN, ""), (CONTROL, "UP:0"),
                     (CONTROL, "UP:8"), (CONTROL, "HELLER"), (R_BEWEGEN, "STOP"), (J_BEWEGEN, "50"),
                     (R_SCHRITT, "UP"), (J_SCHRITT, "step_up"))
        p = Pruefstand(self)
        for rel, payload in ungueltig:
            p.befehl(rel, payload)
        p.ruhe()
        self.assertEqual(p.knx.gesendet, [])
        self.assertEqual(p.zaehler("sendewerk")["eingegangen"], 0)
        v = p.zaehler("vermittler")
        self.assertEqual((v["mqtt_eingaenge"], v["engine_meldungen"], v["befehle_erzeugt"]),
                         (len(ungueltig), len(ungueltig), 0))                # je Befehl eine Engine-Meldung
        self.assertTrue(p.fehler())
        self.assertTrue(all("abgelehnt" in m.text for m in p.fehler()))

    def test_fremde_und_status_topics_loesen_keinen_befehl_aus(self):
        p = Pruefstand(self)
        fremd = (status_topic(BUERO),                                       # eigener Status (S2)
                 topics.set_topic(4, BUERO, BASIS),                         # fremdes Team
                 topics.set_topic(TEAM, BUERO, "Andere-Basis"),             # fremde Basis
                 topics.online_topic(TEAM, "bridge", BASIS))               # Online-Status der Bridge
        for t in fremd:
            p.nachricht(t, "ON")
        p.befehl("Unbekannt/Topic", "ON")                                   # eigenes …/set ohne Zuordnung
        p.befehl(WINKEL, "45")                                              # inaktive Zuordnung 0/0/15
        p.ruhe()
        self.assertEqual(p.knx.gesendet, [])
        self.assertEqual(p.zaehler("mqtt")["verworfen_fremd"], len(fremd))
        v = p.zaehler("vermittler")
        self.assertEqual((v["mqtt_eingaenge"], v["engine_meldungen"], v["befehle_erzeugt"]), (2, 2, 0))
        texte = [m.text for m in p.fehler()]
        self.assertEqual(len(texte), 2)
        self.assertTrue(all("keine aktive sendende Zuordnung" in t for t in texte), texte)

    def test_retained_befehl_wird_verworfen(self):
        p = Pruefstand(self)
        p.nachricht(topics.set_topic(TEAM, BUERO, BASIS), "ON", retain=True)
        p.ruhe()
        self.assertEqual(p.knx.gesendet, [])
        self.assertEqual(p.zaehler("mqtt")["verworfen_retained"], 1)


class TestKnxZuMqtt(unittest.TestCase):
    def test_jede_meldende_zuordnung(self):
        """Büro, Flur, Dimmen-Feedback und (nur Software) Positionen 0/0/11, 0/0/14: QoS 1, retained."""
        p = Pruefstand(self)
        for i, (ga, nutzdaten, rel, text) in enumerate(MELDUNGEN, start=1):
            p.knx_ein(ga, nutzdaten)
            self.assertTrue(warte_bis(lambda: len(p.status()) >= i), f"kein Status für {ga}")
        self.assertEqual(p.status(), [(status_topic(rel), text, 1, True) for _, _, rel, text in MELDUNGEN])
        self.assertEqual({ga for ga, _, _, _ in MELDUNGEN}, {"0/0/2", "0/0/4", "0/0/7", "0/0/11", "0/0/14"})
        p.ruhe()
        self.assertEqual(p.knx.gesendet, [])                                # S3: kein Telegramm aus KNX
        self.assertEqual(p.fehler(), [])

    def test_groupvalueresponse_wie_write(self):
        p = Pruefstand(self)
        p.knx_ein("0/0/2", DPTBinary(1), dienst=GroupValueResponse)
        self.assertTrue(warte_bis(lambda: p.status() == [(status_topic(BUERO), "ON", 1, True)]))

    def test_ungueltige_nutzdaten_kein_status(self):
        p = Pruefstand(self)
        p.knx_ein("0/0/7", DPTBinary(1))                                        # 5.001 erwartet ein Byte
        p.ruhe()
        self.assertEqual(p.status(), [])
        self.assertEqual(len(p.fehler()), 1)


class TestRueckkopplung(unittest.TestCase):
    def test_t_p1_3_f3_paar_buero(self):
        """Befehl nur an die Schalt-GA; Status nur von der Status-GA; die Schalt-GA erzeugt keinen Status."""
        p = Pruefstand(self)
        p.befehl(BUERO, "ON")
        self.assertTrue(warte_bis(lambda: len(p.knx.gesendet) == 1))
        self.assertEqual(p.knx.gesendet, [("0/0/1", "GroupValueWrite", 1)])
        p.knx_ein("0/0/1", DPTBinary(1), quelle="1.1.1")                        # Taster auf der Schalt-GA
        p.ruhe()
        self.assertEqual(p.status(), [])
        p.knx_ein("0/0/2", DPTBinary(1))                                        # Rückmeldung des Aktors
        self.assertTrue(warte_bis(lambda: len(p.status()) == 1))
        self.assertEqual(p.status(), [(status_topic(BUERO), "ON", 1, True)])
        p.nachricht(status_topic(BUERO), "ON", retain=True)                 # eigener Status zurück an die Bridge
        p.ruhe()
        self.assertEqual(len(p.knx.gesendet), 1)                            # genau ein Telegramm insgesamt
        self.assertEqual(len(p.status()), 1)                                # genau eine Statusmeldung
        self.assertEqual(p.zaehler("vermittler")["s3_verworfen"], 0)

    def test_telegramme_auf_allen_ga_erzeugen_keinen_befehl(self):
        """Jede GA 0/0/1–0/0/15 einmal von KNX: nur die 5 meldenden GA erzeugen Status, kein KnxBefehl."""
        nutzdaten = {"1.001": DPTBinary(1), "1.007": DPTBinary(1), "1.008": DPTBinary(1), "3.007": DPTBinary(8),
                     "5.001": DPTArray((0x80,)), "5.003": DPTArray((0x40,))}
        dpt_je_ga = {z.gruppenadresse: z.dpt for z in mapping.konfiguration_aus_dict(
            json.loads(PROFIL.read_text(encoding="utf-8"))).zuordnungen}
        p = Pruefstand(self)
        for n in range(1, 16):
            ga = f"0/0/{n}"
            p.knx_ein(ga, nutzdaten[dpt_je_ga[ga]])
        self.assertTrue(warte_bis(lambda: len(p.status()) == 5))
        p.ruhe()
        self.assertEqual(sorted(t for t, _, _, _ in p.status()),
                         sorted(status_topic(r) for r in (BUERO, FLUR, FEEDBACK, R_POS, J_POS)))
        self.assertEqual(p.knx.gesendet, [])
        v = p.zaehler("vermittler")
        self.assertEqual((v["knx_empfangen"], v["befehle_erzeugt"], v["s3_verworfen"]), (15, 0, 0))
        self.assertEqual(p.zaehler("sendewerk")["eingegangen"], 0)


class TestDptRohwerte(unittest.TestCase):
    """Dokumentation der tatsächlich von common.dpt erzeugten Rohwerte (Grundlage für AP7.6d)."""

    def roh(self, d, text, tabelle=None):
        return int(dpt.zu_knx(d, dpt.uebersetze_mqtt_zu_knx(d, text, tabelle)).value)

    def test_3_007(self):
        erwartet = {"UP": 11, "DOWN": 3, "UP:1": 9, "UP:5": 13, "UP:7": 15, "DOWN:1": 1, "DOWN:5": 5, "DOWN:7": 7,
                    "STOP": 0}
        self.assertEqual({t: self.roh("3.007", t) for t in erwartet}, erwartet)
        # STOP = «dunkler, Schritt 0» (0). Die Original-Bridge sendet «heller, Schritt 0» (8); KNX Virtual sendete
        # nach «heller» 8 und nach «dunkler» 0 (AP7.6a). Beides ist ein KNX-Stopp (Schrittcode 0), das Byte weicht
        # aber vom Original ab – dokumentiert, nicht geändert.
        self.assertNotEqual(self.roh("3.007", "STOP"), 8)

    def test_1_007_mit_e16(self):
        tabelle = {"STEP_UP": "DECREASE", "STEP_DOWN": "INCREASE", "STOP": "INCREASE"}
        self.assertEqual({t: self.roh("1.007", t, tabelle) for t in ("STEP_UP", "STEP_DOWN", "STOP")},
                         {"STEP_UP": 0, "STEP_DOWN": 1, "STOP": 1})
        # Werte ausserhalb der Tabelle gelten als Standardwert (common.dpt): INCREASE/DECREASE werden ebenfalls
        # angenommen; die Original-Bridge akzeptierte nur STEP_UP/STEP_DOWN/STOP (dafür auch in Kleinschreibung).
        self.assertEqual((self.roh("1.007", "INCREASE", tabelle), self.roh("1.007", "DECREASE", tabelle)), (1, 0))
        with self.assertRaises(dpt.DptFehler):
            self.roh("1.007", "step_up", tabelle)


if __name__ == "__main__":
    unittest.main()

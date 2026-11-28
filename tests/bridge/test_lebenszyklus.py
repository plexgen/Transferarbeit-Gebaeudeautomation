"""
Tests des Lebenszyklus (Bridge), Etappe AP7.4e-4b (L1–L17 und R8), offline.

Echt: alle Bridge-Komponenten (Diagnose, AktiveKonfiguration, Engine, Sendewerk, Vermittler, KnxKanal mit
xknx 3.20.0, MqttKanal). Lokale Fakes (P11): KNX/IP-Schnittstelle (über xknx_fabrik) und Paho-Client (über
client_klasse), je Test mit eigener Steuerung (keine globalen Zustände). Keine Netzwerkverbindungen.
"""

import ast
import asyncio
import logging
import math
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import _pfad
from xknx import XKNX
from xknx.cemi import CEMIFrame, CEMILData, CEMIMessageCode
from xknx.core import XknxConnectionState, XknxConnectionType
from xknx.dpt import DPTBinary
from xknx.exceptions import CommunicationError
from xknx.io import ConnectionConfig
from xknx.telegram import GroupAddress, IndividualAddress, Telegram
from xknx.telegram.apci import GroupValueWrite

from bridge import knx_kanal as kk
from bridge import lebenszyklus as lz
from bridge.aktive_konfig import AktiveKonfiguration
from bridge.engine import EngineTabelle, Ergebnis, MappingEngine
from bridge.knx_kanal import KnxVersionFehler
from bridge.lebenszyklus import STARTSCHRITTE, STOPPSCHRITTE, Bridge
from bridge.vermittler import TEXT_UNVOLLSTAENDIG
from common import import_export as ie
from common import konfiguration as konf
from common import mapping, topics

logging.getLogger("xknx").addHandler(logging.NullHandler())

TEAM, BASIS = 3, "Testbasis"
EIGENE_ADRESSE = "1.1.250"


def z(bezeichnung, topic, ga, richtung="mqtt_zu_knx"):
    return mapping.Zuordnung(bezeichnung=bezeichnung, topic=topic, gruppenadresse=ga, dpt="1.001", richtung=richtung)


KONFIG_A = (z("Licht", "Buero/Licht", "1/0/1"), z("Status", "Buero/Licht", "1/1/1", "knx_zu_mqtt"))
KONFIG_B = (z("Licht neu", "Buero/Licht", "1/0/3"), z("Flur", "Flur/Licht", "1/0/2"))


def set_topic(rel):
    return topics.set_topic(TEAM, rel, BASIS)


class Uhr:
    def __init__(self, t=100.0):
        self.t = t

    def __call__(self):
        return self.t


def warte_bis(bedingung, timeout=5.0):
    ende = time.monotonic() + timeout
    while time.monotonic() < ende:
        if bedingung():
            return True
        time.sleep(0.005)
    return bedingung()


# ------------------------------------------------------------------
# Fake KNX/IP-Schnittstelle (xknx bleibt echt)
# ------------------------------------------------------------------

class KnxSteuerung:
    def __init__(self):
        self.start_fehler = 0            # so viele Starts schlagen fehl (math.inf: immer)
        self.modus = "sofort"            # sofort | manuell (Bestätigung erst mit bestaetigen())
        self.gesendet, self.offen, self.instanzen, self.stops = [], [], [], 0
        self.aktiv = None


class FakeSchnittstelle:
    def __init__(self, xknx, s):
        self.xknx, self.s = xknx, s
        self.connection_config = ConnectionConfig()
        self.verbunden = False

    async def start(self):
        if self.s.start_fehler > 0:
            self.s.start_fehler -= 1
            raise CommunicationError("simuliert: Gateway nicht erreichbar")
        self.xknx.current_address = IndividualAddress(EIGENE_ADRESSE)
        self.verbunden = True
        self.xknx.connection_manager.connection_state_changed(XknxConnectionState.CONNECTED,
                                                              XknxConnectionType.TUNNEL_UDP)
        self.s.aktiv = self

    async def stop(self):
        self.s.stops += 1
        self.verbunden = False
        self.xknx.connection_manager.connection_state_changed(XknxConnectionState.DISCONNECTED)

    async def send_cemi(self, cemi):
        if not self.verbunden:
            raise CommunicationError("KNX/IP interface not connected")
        self.s.gesendet.append(str(cemi.data.telegram().destination_address))
        bestaetigung = CEMIFrame(code=CEMIMessageCode.L_DATA_CON, data=cemi.data).to_knx()
        if self.s.modus == "sofort":
            asyncio.get_running_loop().call_soon(self.xknx.cemi_handler.handle_raw_cemi, bestaetigung)
        else:
            self.s.offen.append(bestaetigung)

    def bestaetigen(self):                                   # in der KNX-Schleife aufrufen
        while self.s.offen:
            self.xknx.cemi_handler.handle_raw_cemi(self.s.offen.pop(0))

    def empfangen(self, telegram):                           # in der KNX-Schleife aufrufen
        daten = CEMILData.init_from_telegram(telegram)
        self.xknx.cemi_handler.handle_raw_cemi(CEMIFrame(code=CEMIMessageCode.L_DATA_IND, data=daten).to_knx())


def xknx_fabrik(s):
    def fabrik():
        x = XKNX(rate_limit=0, state_updater=False)
        x.knxip_interface = FakeSchnittstelle(x, s)
        s.instanzen.append(x)
        return x
    return fabrik


# ------------------------------------------------------------------
# Fake Paho-Client
# ------------------------------------------------------------------

class Rc:
    def __init__(self, fehler=False, text="Success"):
        self.is_failure, self.text = fehler, text

    def __str__(self):
        return self.text


class MqttSteuerung:
    def __init__(self):
        self.connect_fehler = 0
        self.clients, self.gesendet, self.abos, self.abbestellt = [], [], [], []
        self.disconnects = 0
        self.fehler_beim_erzeugen = None


def paho_klasse(s):
    class Client:
        def __init__(self, api, client_id):
            if s.fehler_beim_erzeugen:
                raise s.fehler_beim_erzeugen
            self.client_id = client_id
            s.clients.append(self)

        def will_set(self, topic, payload, qos, retain):
            s.will = (topic, payload, qos, retain)

        def reconnect_delay_set(self, **k):
            pass

        def connect(self, host, port, keepalive):
            if s.connect_fehler > 0:
                s.connect_fehler -= 1
                raise OSError("simuliert: Broker nicht erreichbar")

        def loop_start(self):
            self.on_connect(self, None, None, Rc(), None)

        def loop_stop(self):
            pass

        def subscribe(self, topic, qos):
            s.abos.append(topic)
            return 0, 1

        def unsubscribe(self, topic):
            s.abbestellt.append(topic)
            return 0, 1

        def publish(self, topic, payload, qos, retain):
            s.gesendet.append((topic, payload, qos, retain))
            return SimpleNamespace(rc=0, wait_for_publish=lambda t=None: None)

        def disconnect(self):
            s.disconnects += 1
            self.on_disconnect(self, None, None, Rc(), None)

        def nachricht(self, topic, payload):
            n = SimpleNamespace(topic=topic, payload=payload.encode(), retain=False, qos=1)
            t = threading.Thread(target=self.on_message, args=(self, None, n), name="paho")
            t.start()
            t.join(5)
    return Client


# ------------------------------------------------------------------
# Prüfstand
# ------------------------------------------------------------------

class Pruefstand:
    def __init__(self, test, zuordnungen=KONFIG_A, **kw):
        tmp = tempfile.TemporaryDirectory(prefix="ap74e4b_")
        test.addCleanup(tmp.cleanup)
        self.test = test
        self.ordner = Path(tmp.name)
        if zuordnungen is not None:
            import_datei = self.datei("Konfiguration A", zuordnungen)
            vorbereitung = AktiveKonfiguration(self.ordner / "aktive_konfiguration.json", TEAM,
                                               MappingEngine(EngineTabelle.aus_konfiguration(
                                                   mapping.MappingKonfiguration(name="leer", team=TEAM,
                                                                                zuordnungen=[]))))
            assert vorbereitung.uebernehmen(import_datei).ok
        self.konfiguration = konf.pruefe_bridge_konfiguration({"team": TEAM, "broker": "broker.test", "port": 1883,
                                                               "knx_host": "192.0.2.1", "knx_port": 3671,
                                                               "basis": BASIS})
        self.knx = KnxSteuerung()
        self.mqtt = MqttSteuerung()
        einstellungen = dict(xknx_fabrik=xknx_fabrik(self.knx), client_klasse=paho_klasse(self.mqtt),
                             knx_wiederholung_s=0.02, mqtt_wiederholung_s=0.02, logdatei=False)
        einstellungen.update(kw)
        self.b = Bridge(self.konfiguration, self.ordner, **einstellungen)
        test.addCleanup(self.b.beenden)

    def datei(self, name, zuordnungen):
        pfad = self.ordner / f"{name.replace(' ', '_')}.json"
        ie.exportiere_datei(mapping.MappingKonfiguration(name=name, team=TEAM, zuordnungen=list(zuordnungen)), pfad)
        return pfad

    def starten(self, knx_verbunden=True):
        self.b.starten()
        if knx_verbunden:
            self.test.assertTrue(warte_bis(lambda: self.b.knx.verbunden), "KNX nicht verbunden")
        return self.b

    def nachricht(self, rel, payload):
        self.mqtt.clients[-1].nachricht(set_topic(rel), payload)
        self.b._in_schleife(lambda: None)                    # Verarbeitung in der Schleife abwarten

    def in_schleife(self, funktion, *argumente):
        return self.b._in_schleife(lambda: funktion(*argumente))

    def thread_namen(self):
        return {t.name for t in threading.enumerate() if t.is_alive()}


# ------------------------------------------------------------------
# Start und Ende
# ------------------------------------------------------------------

class TestStartUndEnde(unittest.TestCase):
    def test_l1_regulaerer_start_und_ende(self):
        p = Pruefstand(self, logdatei=None)                  # D7: bridge.log im Teamordner
        b = p.starten()
        self.assertEqual(b.schritte, STARTSCHRITTE)
        self.assertTrue(b.laeuft)
        self.assertTrue(warte_bis(lambda: b.mqtt.ist_verbunden))
        self.assertIn(set_topic("Buero/Licht"), p.mqtt.abos)
        self.assertTrue(b.wartung_aktiv)
        self.assertIs(b.sendewerk.tabelle, b.engine.tabelle)
        self.assertEqual(b.start_uebernahme.name, "Konfiguration A")
        e = b.beenden()
        self.assertEqual((e.ok, e.fehler, e.wechsel_abgeschlossen), (True, (), True))
        self.assertEqual(b.schritte, STARTSCHRITTE + STOPPSCHRITTE)
        self.assertFalse(b.laeuft)
        self.assertFalse(b.knx.laeuft)
        self.assertTrue(b.knx.loop.is_closed())
        self.assertTrue(b.sendewerk.beendet)
        self.assertTrue(b.vermittler.gestoppt)
        self.assertFalse(b.wartung_aktiv)
        will = topics.online_topic(TEAM, "bridge", BASIS)
        self.assertEqual(p.mqtt.gesendet[-1], (will, "offline", 1, True))
        self.assertFalse({"knx-kanal", "mqtt-verbinden"} & p.thread_namen())
        self.assertIn("angenommen", e.zaehler)                                     # Zählerstand des Sendewerks
        log = (p.ordner / "bridge.log").read_text(encoding="utf-8")
        self.assertIn("Bridge Team 3 gestartet.", log)
        self.assertIn("Bridge beendet.", log)
        self.assertFalse(any(isinstance(h, logging.handlers.RotatingFileHandler)
                             for h in logging.getLogger("bridge").handlers))        # Handler wieder entfernt
        self.assertEqual(logging.getLogger("bridge").level, logging.NOTSET)       # Stufe wiederhergestellt
        self.assertIs(b.beenden(), e)                                              # wiederholt: gleiches Ergebnis

    def test_l2_mqtt_nicht_erreichbar(self):
        p = Pruefstand(self)
        p.mqtt.connect_fehler = math.inf
        b = p.starten()
        self.assertTrue(warte_bis(lambda: b.mqtt.zaehler["erstverbindung_fehlgeschlagen"] >= 2))
        self.assertTrue(b.laeuft)
        beginn = time.monotonic()
        self.assertTrue(b.beenden().ok)
        self.assertLess(time.monotonic() - beginn, 5)

    def test_l3_knx_nicht_erreichbar(self):
        p = Pruefstand(self)
        p.knx.start_fehler = math.inf
        b = p.starten(knx_verbunden=False)
        self.assertTrue(warte_bis(lambda: b.knx.versuche >= 2))
        self.assertTrue(b.laeuft)
        self.assertTrue(warte_bis(lambda: b.mqtt.ist_verbunden))
        p.nachricht("Buero/Licht", "ON")
        self.assertEqual(p.in_schleife(lambda: b.sendewerk.zaehler["abgelehnt_getrennt"]), 1)
        self.assertTrue(b.beenden().ok)

    def test_l4_knx_start_scheitert(self):
        p = Pruefstand(self)
        echt = kk.KnxKanal.starten

        def starten_und_scheitern(kanal, frist=5):
            echt(kanal, frist)                                                     # Thread läuft bereits
            raise RuntimeError("simuliert: KNX-Start gescheitert")
        with mock.patch.object(lz.KnxKanal, "starten", starten_und_scheitern):
            with self.assertRaises(RuntimeError) as cm:
                p.b.starten()
        self.assertIn("KNX-Start gescheitert", str(cm.exception))
        b = p.b
        self.assertIsNotNone(b.beendigung)
        self.assertTrue(warte_bis(lambda: not b.knx.laeuft))
        self.assertIsNone(b.mqtt)
        self.assertEqual(p.mqtt.clients, [])
        self.assertTrue(b.vermittler.gestoppt)
        self.assertNotIn("mqtt_beenden", b.schritte)
        self.assertIn("knx_beenden", b.schritte)
        self.assertFalse(b.laeuft)

    def test_l5_falsche_xknx_version(self):
        p = Pruefstand(self, xknx_version="3.21.0")
        vorher = p.thread_namen()
        with self.assertRaises(KnxVersionFehler):
            p.b.starten()
        b = p.b
        self.assertEqual(p.knx.instanzen, [])                                       # keine XKNX-Instanz
        self.assertIsNone(b.knx)
        self.assertIsNone(b.aktive_konfig)
        self.assertIsNone(b.sendewerk)
        self.assertIsNone(b.vermittler)
        self.assertEqual(b.schritte, ("logging", "diagnose", "logging"))
        self.assertEqual(p.thread_namen() - vorher, set())

    def test_l6_fehler_nach_teilweisem_start(self):
        p = Pruefstand(self)
        p.mqtt.fehler_beim_erzeugen = ValueError("simuliert: MQTT-Client nicht erzeugbar")
        with self.assertRaises(ValueError):
            p.b.starten()
        b = p.b
        self.assertTrue(warte_bis(lambda: not b.knx.laeuft))
        self.assertIsNone(b.mqtt)
        self.assertTrue(b.vermittler.gestoppt)
        self.assertTrue(b.sendewerk.beendet)
        self.assertEqual(list(b.schritte[b.schritte.index("vermittler_stoppen"):]),
                         ["vermittler_stoppen", "wechsel_abwarten", "wartung_beenden", "sendewerk_beenden",
                          "knx_beenden", "logging"])
        self.assertTrue(b.beendigung.ok)
        self.assertIs(b.beenden(), b.beendigung)                                   # kein zweites Aufräumen

    def test_starten_nur_einmal_und_beenden_vor_dem_start(self):
        p = Pruefstand(self)
        e = p.b.beenden()
        self.assertTrue(e.ok)
        with self.assertRaises(RuntimeError):
            p.b.starten()


# ------------------------------------------------------------------
# Herunterfahren in besonderen Lagen
# ------------------------------------------------------------------

class TestHerunterfahren(unittest.TestCase):
    def blockierte_uebernahme(self, b):
        freigabe, begonnen, echt = threading.Event(), threading.Event(), b.aktive_konfig.uebernehmen

        def uebernehmen(datei):
            begonnen.set()
            freigabe.wait(10)
            return echt(datei)
        patch = mock.patch.object(b.aktive_konfig, "uebernehmen", side_effect=uebernehmen)
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(freigabe.set)
        return freigabe, begonnen

    def test_l7_ende_waehrend_konfigurationswechsel(self):
        p = Pruefstand(self)
        b = p.starten()
        alt = b.engine.tabelle
        freigabe, begonnen = self.blockierte_uebernahme(b)
        future = b.vermittler.konfiguration_uebernehmen(p.datei("Konfiguration B", KONFIG_B))
        self.assertTrue(begonnen.wait(5))
        ergebnis = []
        t = threading.Thread(target=lambda: ergebnis.append(b.beenden()))
        t.start()
        self.assertTrue(warte_bis(lambda: "vermittler_stoppen" in b.schritte))
        self.assertNotIn("wechsel_abwarten", b.schritte)                           # beenden wartet
        freigabe.set()
        t.join(30)
        (e,) = ergebnis
        self.assertEqual((e.ok, e.wechsel_abgeschlossen), (True, True))
        w = future.result(0)
        self.assertEqual((w.ok, w.aktiv, w.gespeichert, w.fehler[0]), (False, False, True, TEXT_UNVOLLSTAENDIG))
        self.assertIs(b.engine.tabelle, alt)                                        # nicht aktiviert

    def test_l7_wechsel_ueber_der_frist(self):
        p = Pruefstand(self, wechsel_abwarten_s=0.05)
        b = p.starten()
        freigabe, begonnen = self.blockierte_uebernahme(b)
        b.vermittler.konfiguration_uebernehmen(p.datei("Konfiguration B", KONFIG_B))
        self.assertTrue(begonnen.wait(5))
        e = b.beenden()
        freigabe.set()
        self.assertEqual((e.ok, e.wechsel_abgeschlossen), (False, False))
        self.assertTrue(any(f.startswith("wechsel_abwarten:") for f in e.fehler))
        self.assertIn("knx_beenden", b.schritte)                                   # übrige Schritte gelaufen
        self.assertFalse(b.knx.laeuft)
        self.assertTrue(b.vermittler.wechsel_abwarten(15))

    def test_l8_ende_waehrend_knx_sendevorgang(self):
        p = Pruefstand(self)
        p.knx.modus = "manuell"
        b = p.starten()
        self.assertTrue(warte_bis(lambda: b.mqtt.ist_verbunden))
        p.nachricht("Buero/Licht", "ON")
        self.assertTrue(warte_bis(lambda: p.knx.offen))                            # gesendet, unbestätigt
        ergebnis = []
        t = threading.Thread(target=lambda: ergebnis.append(b.beenden()))
        t.start()
        self.assertTrue(warte_bis(lambda: "mqtt_beenden" in b.schritte))           # KNX wartet auf die Sendung
        b.knx.im_kanal(p.knx.aktiv.bestaetigen)
        t.join(30)
        (e,) = ergebnis
        self.assertTrue(e.ok)
        self.assertEqual(b.sendewerk.zaehler["ausgefuehrt"], 1)                     # Sendung abgeschlossen
        self.assertTrue(b.sendewerk.bilanz_ok())
        self.assertEqual(p.knx.gesendet, ["1/0/1"])

    def test_l9_mehrfaches_gleichzeitiges_beenden(self):
        p = Pruefstand(self)
        b = p.starten()
        mqtt_beenden = mock.Mock(wraps=b.mqtt.beenden)
        knx_beenden = mock.Mock(wraps=b.knx.beenden)
        b.mqtt.beenden, b.knx.beenden = mqtt_beenden, knx_beenden
        start, ergebnisse = threading.Barrier(4), []

        def aufruf():
            start.wait(5)
            ergebnisse.append(b.beenden())
        threads = [threading.Thread(target=aufruf) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(30)
        self.assertEqual(len(ergebnisse), 4)
        self.assertTrue(all(e is ergebnisse[0] for e in ergebnisse))
        self.assertEqual((mqtt_beenden.call_count, knx_beenden.call_count), (1, 1))
        self.assertEqual(b.schritte.count("knx_beenden"), 1)

    def test_l10_fehler_in_einem_schritt(self):
        p = Pruefstand(self)
        b = p.starten()
        b.mqtt.beenden = mock.Mock(side_effect=RuntimeError("MQTT kaputt"))
        e = b.beenden()
        self.assertFalse(e.ok)
        self.assertIn("mqtt_beenden: RuntimeError: MQTT kaputt", e.fehler)
        self.assertEqual(b.schritte[-3:], ("mqtt_beenden", "knx_beenden", "logging"))
        self.assertFalse(b.knx.laeuft)                                              # danach trotzdem beendet

    def test_l10_knx_frist_ueberschritten(self):
        p = Pruefstand(self)
        b = p.starten()
        b.knx.beenden = mock.Mock(return_value=False)
        e = b.beenden()
        self.assertFalse(e.ok)
        self.assertTrue(any(f.startswith("knx_beenden:") for f in e.fehler))
        self.assertIn("logging", b.schritte)
        kk.KnxKanal.beenden(b.knx)                                                  # Aufräumen im Test

    def test_l11_tick_und_wartung_enden(self):
        p = Pruefstand(self)
        b = p.starten()

        class Baustein:
            name, topics, beobachtete_ga = "Zeit", frozenset(), frozenset()

            def bei_mqtt(self, *a):
                return Ergebnis()

            def bei_knx(self, *a):
                return Ergebnis()

            def tick(self, zeit):
                return Ergebnis()
        k = mapping.MappingKonfiguration(name="mit Baustein", team=TEAM, zuordnungen=list(KONFIG_A))
        neu = EngineTabelle.aus_konfiguration(k, (lambda kk_: Baustein(),))
        p.in_schleife(lambda: (b.engine.tabelle_ersetzen(neu), b.sendewerk.konfigwechsel(neu),
                               b.vermittler.tick_aktualisieren()))
        self.assertTrue(b.vermittler.tick_aktiv)
        self.assertTrue(b.wartung_aktiv)
        b.beenden()
        self.assertFalse(b.vermittler.tick_aktiv)
        self.assertFalse(b.wartung_aktiv)
        anzahl = b.wartungen
        time.sleep(0.05)
        self.assertEqual(b.wartungen, anzahl)

    def test_l12_keine_neuen_auftraege_nach_beginn_des_endes(self):
        p = Pruefstand(self)
        b = p.starten()
        self.assertTrue(warte_bis(lambda: b.mqtt.ist_verbunden))
        echt = b.mqtt.beenden

        def beenden_nach_nachricht(timeout=5):
            p.nachricht("Buero/Licht", "ON")                                       # nach sendewerk.beenden()
            return echt(timeout)
        b.mqtt.beenden = beenden_nach_nachricht
        e = b.beenden()
        self.assertTrue(e.ok)
        self.assertEqual(b.sendewerk.zaehler["abgelehnt_beenden"], 1)
        self.assertEqual(p.knx.gesendet, [])
        w = b.vermittler.konfiguration_uebernehmen(p.datei("Konfiguration B", KONFIG_B)).result(1)
        self.assertFalse(w.ok)                                                      # kein Wechsel mehr

    def test_beenden_aus_der_knx_schleife_abgewiesen(self):
        p = Pruefstand(self)
        b = p.starten()
        with self.assertRaises(RuntimeError):
            p.in_schleife(b.beenden)
        self.assertIsNone(b.beendigung)


# ------------------------------------------------------------------
# R8: gemeinsame Zeitbasis
# ------------------------------------------------------------------

class TestZeitbasis(unittest.TestCase):
    def test_l13_dieselbe_uhr_fuer_alle_fuenf(self):
        uhr = Uhr()
        p = Pruefstand(self, uhr=uhr)
        b = p.starten()
        for komponente in (b.diagnose, b.sendewerk, b.vermittler, b.knx, b.mqtt):
            with self.subTest(komponente=type(komponente).__name__):
                self.assertIs(komponente._uhr, uhr)

    def test_l13_standard_ist_time_monotonic(self):
        p = Pruefstand(self)
        p.b = Bridge(p.konfiguration, p.ordner, xknx_fabrik=xknx_fabrik(p.knx), client_klasse=paho_klasse(p.mqtt),
                     logdatei=False)                                               # ohne Uhr-Angabe
        self.addCleanup(p.b.beenden)
        b = p.starten()
        self.assertIs(b.uhr, time.monotonic)
        for komponente in (b.diagnose, b.sendewerk, b.vermittler, b.knx, b.mqtt):
            self.assertIs(komponente._uhr, time.monotonic)

    def ende_zu_ende(self, vorstellen):
        uhr = Uhr(100.0)
        p = Pruefstand(self, uhr=uhr)
        p.knx.modus = "manuell"
        b = p.starten()
        self.assertTrue(warte_bis(lambda: b.mqtt.ist_verbunden))
        p.nachricht("Buero/Licht", "ON")                                           # 1. angenommen = 100,0
        self.assertTrue(warte_bis(lambda: p.knx.offen))                            # im Versand
        p.nachricht("Buero/Licht", "OFF")                                          # 2. wartet, angenommen = 100,0
        self.assertEqual(p.in_schleife(lambda: b.sendewerk.zaehler["wartend"]), 1)
        uhr.t = 100.0 + vorstellen                                                 # 3. Uhr vorstellen
        b.knx.im_kanal(p.knx.aktiv.bestaetigen)
        self.assertTrue(warte_bis(lambda: p.in_schleife(lambda: b.sendewerk.zaehler["wartend"]) == 0))
        self.assertTrue(warte_bis(lambda: p.knx.offen or p.in_schleife(
            lambda: b.sendewerk.zaehler["abgelaufen"]) == 1))
        return p, b

    def test_l14_abgelaufen_nach_der_gueltigkeit(self):
        p, b = self.ende_zu_ende(2.5)                                               # g = 2,0 s
        self.assertEqual(p.in_schleife(lambda: b.sendewerk.zaehler["abgelaufen"]), 1)   # 4. verworfen
        self.assertEqual(p.knx.gesendet, ["1/0/1"])

    def test_l14_gegenprobe_innerhalb_der_gueltigkeit(self):
        p, b = self.ende_zu_ende(1.0)
        self.assertTrue(warte_bis(lambda: len(p.knx.gesendet) == 2))               # 5. gesendet
        self.assertEqual(p.in_schleife(lambda: b.sendewerk.zaehler["abgelaufen"]), 0)

    def test_l14_zeitgrenze_beim_konfigurationswechsel(self):
        uhr = Uhr(100.0)
        p = Pruefstand(self, uhr=uhr)
        b = p.starten()
        self.assertTrue(warte_bis(lambda: b.mqtt.ist_verbunden))
        self.assertTrue(b.vermittler.konfiguration_uebernehmen(p.datei("Konfiguration B", KONFIG_B)).result(10).ok)
        p.nachricht("Buero/Licht", "ON")                                           # gestempelt 100,0 ≤ Grenze
        self.assertEqual(b.vermittler.zaehler["verworfen_vor_wechsel"], 1)
        uhr.t = 100.5
        p.nachricht("Buero/Licht", "ON")                                           # danach: neue Konfiguration
        self.assertTrue(warte_bis(lambda: p.knx.gesendet == ["1/0/3"]))


# ------------------------------------------------------------------
# Wartungszyklus und Weiche
# ------------------------------------------------------------------

class FakeSchlaf:
    """Rückt die Testuhr vor; startet erst nach frei; nach stopp_nach Aufrufen bleibt sie stehen."""

    def __init__(self, uhr, stopp_nach):
        self.uhr, self.stopp_nach, self.aufrufe, self.verzoegerung = uhr, stopp_nach, [], {}
        self.frei = threading.Event()

    async def __call__(self, sekunden):
        while not self.frei.is_set() or len(self.aufrufe) >= self.stopp_nach:
            await asyncio.sleep(0.002)
        self.aufrufe.append(sekunden)
        self.uhr.t += sekunden + self.verzoegerung.get(len(self.aufrufe), 0.0)


class TestWartungUndWeiche(unittest.TestCase):
    def test_l15_wartungszyklus(self):
        uhr = Uhr(100.0)
        schlaf = FakeSchlaf(uhr, stopp_nach=7)
        schlaf.verzoegerung[3] = 3.5                                               # Schleife 3,5 s blockiert
        p = Pruefstand(self, uhr=uhr, schlafen=schlaf)
        b = p.starten(knx_verbunden=False)
        zeiten, echt = [], b.vermittler.wartung

        def wartung():
            zeiten.append(uhr())
            if len(zeiten) == 2:
                raise RuntimeError("Wartung kaputt")                                # Zyklus läuft weiter
            echt()
        b.vermittler.wartung = wartung
        schlaf.frei.set()
        self.assertTrue(warte_bis(lambda: len(zeiten) == 7))
        self.assertEqual([round(t - 100, 6) for t in zeiten], [1, 2, 6.5, 7, 8, 9, 10])   # ohne Nachholen
        self.assertEqual((b.wartungen_uebersprungen, b.wartung_fehler), (3, 1))
        self.assertEqual(schlaf.aufrufe[:2], [1.0, 1.0])
        b.vermittler.wartung = echt
        self.assertTrue(b.beenden().ok)
        self.assertFalse(b.wartung_aktiv)

    def test_l15_fehler_in_einem_wartungsschritt_isoliert(self):
        p = Pruefstand(self)
        b = p.starten()
        fortschreiben = mock.Mock(wraps=b.diagnose.fortschreiben)
        with mock.patch.object(b.diagnose, "komponente", side_effect=RuntimeError("kaputt")), \
                mock.patch.object(b.diagnose, "fortschreiben", fortschreiben):
            p.in_schleife(b.vermittler.wartung)
        fortschreiben.assert_called_once()
        self.assertGreaterEqual(b.vermittler.zaehler["rueckruf_fehler"], 2)

    def test_l16_ereignis_vor_dem_anschliessen(self):
        p = Pruefstand(self)
        echt = lz.MqttKanal
        ereignis = kk.KnxEreignis(kk.EMPFANGEN, 0.0, kk.EINGEHEND, "1/1/1", "write", DPTBinary(1), "1.1.5")
        vermittler_aufrufe = []

        def erzeugen(*a, **kw):
            b = p.b
            b.vermittler.knx_ereignis = lambda e: vermittler_aufrufe.append(e)
            p.in_schleife(b._knx_weiche, ereignis)                                  # vor dem Anschliessen
            with mock.patch.object(b.diagnose, "knx_ereignis", side_effect=RuntimeError("Diagnose kaputt")):
                p.in_schleife(b._knx_weiche, ereignis)                              # Ausnahme bleibt in der Weiche
            del b.vermittler.knx_ereignis
            return echt(*a, **kw)
        with mock.patch.object(lz, "MqttKanal", side_effect=erzeugen):
            b = p.starten()
        self.assertEqual(vermittler_aufrufe, [])                                    # nur Diagnose
        self.assertEqual([m.ga for m in b.diagnose.abbild().monitor if m.ga == "1/1/1"], ["1/1/1"])
        self.assertTrue(b.knx.laeuft)                                               # Schleife läuft weiter
        status = topics.status_topic(TEAM, "Buero/Licht", BASIS)
        self.assertFalse(any(g[0] == status for g in p.mqtt.gesendet))

    def test_l17_ereignis_nach_dem_anschliessen(self):
        p = Pruefstand(self)
        b = p.starten()
        self.assertTrue(warte_bis(lambda: b.mqtt.ist_verbunden))
        telegramm = Telegram(GroupAddress("1/1/1"), payload=GroupValueWrite(DPTBinary(1)),
                             source_address=IndividualAddress("1.1.5"))
        b.knx.im_kanal(p.knx.aktiv.empfangen, telegramm)
        status = topics.status_topic(TEAM, "Buero/Licht", BASIS)
        self.assertTrue(warte_bis(lambda: (status, "ON", 1, True) in p.mqtt.gesendet))
        self.assertEqual(b.vermittler.zaehler["knx_empfangen"], 1)


class TestStatisch(unittest.TestCase):
    def test_keine_eigenen_threads_timer_oder_schleifen(self):
        text = (_pfad.SRC / "bridge" / "lebenszyklus.py").read_text(encoding="utf-8")
        baum = ast.parse(text)

        def name(k):
            return k.func.attr if isinstance(k.func, ast.Attribute) else getattr(k.func, "id", "")
        aufrufe = [name(k) for k in ast.walk(baum) if isinstance(k, ast.Call)]
        self.assertFalse(set(aufrufe) & {"Thread", "Timer", "new_event_loop", "run", "run_forever", "call_later",
                                         "call_at", "run_in_executor", "ThreadPoolExecutor", "ensure_future"})
        self.assertEqual(aufrufe.count("create_task"), 1)                           # nur der Wartungszyklus
        literale = [k.value for k in ast.walk(baum) if isinstance(k, ast.Constant) and isinstance(k.value, str)]
        import re
        self.assertFalse([s for s in literale if re.search(r"\b\d+/\d+/\d+\b|team\d", s)])


if __name__ == "__main__":
    unittest.main()

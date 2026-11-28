"""
Tests des Vermittlers, Etappe AP7.4e-2 (V1–V19 der Leseanalyse), offline.

Echt: MappingEngine (Testkonfiguration), Sendewerk (Testuhr), Diagnose (Testuhr), für V7/V12 auch der MqttKanal.
Lokale Fakes (P11, keine Importe aus anderen Testmodulen): asyncio-Schleife in eigenem Thread als «KNX-Schleife»,
FakeKnx (reicht annehmen an das echte Sendewerk weiter), FakeMqtt (zeichnet status_melden auf), FakePaho.
Keine Netzwerk-, MQTT- oder KNX-Verbindungen.
"""

import ast
import asyncio
import re
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

import _pfad
import paho.mqtt.client as paho
from xknx.dpt import DPTArray, DPTBinary

from bridge import knx_kanal as kk
from bridge import vermittler as vm
from bridge.diagnose import Diagnose
from bridge.engine import (FEHLER, HINWEIS, EngineTabelle, Ergebnis, KnxBefehl, MappingEngine, Meldung,
                           MqttStatus)
from bridge.mqtt_kanal import MqttEingang, MqttKanal, RETAINED_WEITERGEBEN
from bridge.sendewerk import Sendewerk
from bridge.vermittler import Vermittler, sendewerk_melder
from common import mapping, topics

TEAM, BASIS = 2, "Testbasis"


# ------------------------------------------------------------------
# Lokale Hilfen und Fakes
# ------------------------------------------------------------------

def z(bezeichnung, topic, ga, dpt_nr="1.001", richtung="mqtt_zu_knx"):
    return mapping.Zuordnung(bezeichnung=bezeichnung, topic=topic, gruppenadresse=ga, dpt=dpt_nr, richtung=richtung)


ZUORDNUNGEN = (
    z("Licht Büro", "Buero/Licht", "1/0/1"),                                  # sendend
    z("Licht Büro Status", "Buero/Licht", "1/1/1", richtung="knx_zu_mqtt"),   # F3-Paar
    z("Anzeige Büro", "Anzeige/Buero", "1/1/1", richtung="knx_zu_mqtt"),      # R-G2: zweites Topic für 1/1/1
    z("Dimmer Halle", "Halle/Dimmer", "1/2/1", "5.001", "bidirektional"),
)


def tabelle(*zuordnungen, fabriken=()):
    konfig = mapping.MappingKonfiguration(name="Test", team=TEAM, zuordnungen=list(zuordnungen or ZUORDNUNGEN))
    return EngineTabelle.aus_konfiguration(konfig, fabriken)


class Uhr:
    def __init__(self, t=100.0):
        self.t = t

    def __call__(self):
        return self.t


class Schleife:
    """Echte asyncio-Schleife in eigenem Thread («knx-schleife»), wie die KNX-Schleife des Kanals."""

    def __init__(self, test):
        self.loop = asyncio.new_event_loop()
        self.fehler = []
        self.loop.set_exception_handler(lambda loop, ctx: self.fehler.append(ctx))
        self.thread = threading.Thread(target=self.loop.run_forever, name="knx-schleife", daemon=True)
        self.thread.start()
        test.addCleanup(self.beenden)

    def aufrufen(self, funktion, *argumente):
        async def lauf():
            return funktion(*argumente)
        return asyncio.run_coroutine_threadsafe(lauf(), self.loop).result(5)

    def leeren(self):
        self.aufrufen(lambda: None)
        self.aufrufen(lambda: None)

    def beenden(self):
        if not self.loop.is_closed():
            self.loop.call_soon_threadsafe(self.loop.stop)
            self.thread.join(5)
            self.loop.close()


class FakeKnx:
    def __init__(self, loop, werk, protokoll):
        self.loop, self.werk, self.protokoll = loop, werk, protokoll
        self.angenommen = []
        self.verbunden, self.versuche, self.verbindungen = True, 1, 1
        self.wirft = None

    def annehmen(self, befehl, angenommen=None, tabelle=None):
        if asyncio.get_running_loop() is not self.loop:
            raise AssertionError("annehmen ausserhalb der Schleife")
        if self.wirft:
            raise self.wirft
        self.protokoll.append(("befehl", befehl.ga))
        self.angenommen.append((befehl, angenommen, tabelle, threading.current_thread().name))
        return self.werk.annehmen(befehl, angenommen=angenommen, tabelle=tabelle)


class FakeMqtt:
    def __init__(self, protokoll):
        self.protokoll = protokoll
        self.status = []
        self.ok = True
        self.wirft = None
        self.zaehler = {"empfangen": 0, "uebergeben": 0}

    def status_melden(self, status):
        if self.wirft:
            raise self.wirft
        self.protokoll.append(("status", status.topic_relativ))
        self.status.append(status)
        return self.ok


class FakePaho:
    """Teile von paho.mqtt.client.Client, die MqttKanal/MqttVerbindung ohne Verbindung benötigen."""

    def __init__(self, api, client_id):
        self.client_id = client_id
        self.gesendet = []

    def will_set(self, *a, **k):
        pass

    def reconnect_delay_set(self, **k):
        pass

    def publish(self, topic, payload, qos, retain):
        self.gesendet.append((topic, payload, qos, retain))
        return SimpleNamespace(rc=paho.MQTT_ERR_SUCCESS)

    def nachricht_aus_paho_thread(self, topic, payload, retain=False):
        n = SimpleNamespace(topic=topic, payload=payload.encode("utf-8"), retain=retain, qos=1)
        t = threading.Thread(target=self.on_message, args=(self, None, n), name="paho")
        t.start()
        t.join(5)


class Pruefstand:
    def __init__(self, test, engine=None, verbunden=True, q=100, mqtt_echt=False, retained_set=None):
        self.test = test
        self.uhr = Uhr()
        self.schleife = Schleife(test)
        self.engine = engine or MappingEngine(tabelle())
        self.diagnose = Diagnose(uhr=self.uhr)
        self.werk = Sendewerk(20, q, 2.0, self.uhr, verbunden=verbunden, tabelle=self.engine.tabelle,
                              melden=sendewerk_melder(self.diagnose))
        self.v = Vermittler(self.engine, self.werk, self.diagnose)
        self.folge = []
        self.knx = FakeKnx(self.schleife.loop, self.werk, self.folge)
        if mqtt_echt:
            kw = {"retained_set": retained_set} if retained_set else {}
            self.mqtt = MqttKanal(TEAM, BASIS, "broker.test", 1883, self.schleife.loop, empfang=self.v.mqtt_eingang,
                                  zustand=self.v.mqtt_zustand, client_klasse=FakePaho, uhr=self.uhr, **kw)
            self.paho = self.mqtt.verbindung._client
        else:
            self.mqtt = FakeMqtt(self.folge)
        self.v.anschliessen(self.knx, self.mqtt)

    def eingang(self, rel, payload, retain=False):
        e = MqttEingang(topic=topics.set_topic(TEAM, rel, BASIS), rel=rel, payload=payload,
                        rohdaten=payload.encode("utf-8"), retain=retain, qos=1, angenommen=self.uhr())
        self.schleife.aufrufen(self.v.mqtt_eingang, e)
        return e

    def knx_ein(self, art, ga, wert=1, dienst="write", quelle="1.1.5", nr=None, befehl=None, text=""):
        e = kk.KnxEreignis(art, self.uhr(), kk.AUSGEHEND if nr is not None else kk.EINGEHEND, ga, dienst,
                           DPTBinary(wert) if wert is not None else None, None if nr is not None else quelle,
                           nr=nr, befehl=befehl, text=text)
        self.schleife.aufrufen(self.v.knx_ereignis, e)
        return e

    def protokoll(self):
        return self.diagnose.abbild().protokoll

    def nach_quelle(self, quelle):
        return [e for e in self.protokoll() if e.quelle == quelle]

    def pruefen_schleife_lebt(self):
        self.test.assertEqual(self.schleife.aufrufen(lambda: 42), 42)
        self.test.assertEqual(self.schleife.fehler, [])


# ------------------------------------------------------------------
# MQTT → KNX
# ------------------------------------------------------------------

class TestMqttZuKnx(unittest.TestCase):
    def test_v1_gueltiger_befehl(self):
        p = Pruefstand(self)
        e = p.eingang("Buero/Licht", "ON")
        ((befehl, angenommen, tab, thread),) = p.knx.angenommen
        self.assertEqual((befehl.ga, befehl.dpt, befehl.quelle), ("1/0/1", "1.001", "Licht Büro"))
        self.assertEqual(angenommen, e.angenommen)                         # R8: Zeitstempel aus dem MQTT-Eingang
        self.assertIs(tab, p.engine.tabelle)                               # E-7.4-7: Tabellenverweis t0
        self.assertEqual(thread, "knx-schleife")
        self.assertEqual(p.werk.zaehler["angenommen"], 1)
        self.assertEqual((p.v.zaehler["mqtt_eingaenge"], p.v.zaehler["befehle_erzeugt"]), (1, 1))
        self.assertEqual(p.protokoll(), ())                                # R5: Erfolg nur gezählt

    def test_v2_ungueltiger_wert(self):
        p = Pruefstand(self)
        p.eingang("Buero/Licht", "VIELLEICHT")
        self.assertEqual(p.knx.angenommen, [])
        (m,) = p.protokoll()
        self.assertEqual((m.stufe, m.quelle, m.kontext, m.gruppe),
                         (FEHLER, "Licht Büro", f"Topic «{topics.set_topic(TEAM, 'Buero/Licht', BASIS)}»",
                          "mqtt:Buero/Licht"))
        self.assertIn("abgelehnt", m.text)
        self.assertEqual(p.v.zaehler["engine_meldungen"], 1)

    def test_v3_unbekanntes_topic(self):
        p = Pruefstand(self)
        p.eingang("Unbekannt/Topic", "ON")
        (m,) = p.protokoll()
        self.assertEqual((m.stufe, m.quelle), (FEHLER, "Engine"))
        self.assertIn("keine aktive sendende Zuordnung", m.text)
        self.assertIn("Unbekannt/Topic", m.kontext)

    def test_v9_ablehnung_nur_einmal_gemeldet(self):
        p = Pruefstand(self, verbunden=False)
        p.eingang("Buero/Licht", "ON")
        self.assertEqual(p.werk.zaehler["abgelehnt_getrennt"], 1)
        self.assertEqual(p.v.zaehler["befehle_abgelehnt"], 1)
        self.assertEqual([e.quelle for e in p.protokoll()], ["Sendewerk"])  # keine Doppelmeldung des Vermittlers
        self.assertIn("KNX getrennt", p.protokoll()[0].text)

    def test_v9_ueberlast(self):
        p = Pruefstand(self, q=1)
        p.eingang("Buero/Licht", "ON")
        p.eingang("Buero/Licht", "OFF")
        self.assertEqual((p.werk.zaehler["abgelehnt_ueberlast"], p.v.zaehler["befehle_abgelehnt"]), (1, 1))
        self.assertEqual(p.nach_quelle(vm.QUELLE), [])

    def test_v10_mehrere_ausgaben_in_reihenfolge(self):
        folge = []

        class Baustein:
            name, topics, beobachtete_ga = "Testbaustein", frozenset({"Buero/Licht"}), frozenset()

            def bei_mqtt(self, rel, text, zeit):
                return Ergebnis((KnxBefehl("1/0/1", "1.001", DPTBinary(1), "Testbaustein"),
                                 MqttStatus("Buero/Licht", "ON", "Testbaustein"),
                                 Meldung(HINWEIS, "Baustein hat geschaltet", "Testbaustein"),
                                 KnxBefehl("1/2/1", "5.001", DPTArray((0,)), "Testbaustein")))

            def bei_knx(self, ga, wert, zeit):
                return Ergebnis()

            def tick(self, zeit):
                return Ergebnis()
        p = Pruefstand(self, engine=MappingEngine(tabelle(*ZUORDNUNGEN, fabriken=(lambda k: Baustein(),))))
        echt = p.diagnose.meldung
        p.diagnose.meldung = lambda m, **kw: (p.folge.append(("meldung", m.quelle)), echt(m, **kw))[1]
        p.eingang("Buero/Licht", "ON")
        self.assertEqual(p.folge, [("befehl", "1/0/1"), ("status", "Buero/Licht"), ("meldung", "Testbaustein"),
                                   ("befehl", "1/2/1")])
        self.assertEqual((p.v.zaehler["befehle_erzeugt"], p.v.zaehler["status_gemeldet"]), (2, 1))

    def test_v16_tabellenwechsel_waehrend_des_aufrufs(self):
        neu = tabelle()

        class WechselEngine(MappingEngine):
            def mqtt_zu_knx(self, rel, text, zeit):
                ergebnis = super().mqtt_zu_knx(rel, text, zeit)
                self.tabelle_ersetzen(neu)
                return ergebnis
        p = Pruefstand(self, engine=WechselEngine(tabelle()))
        p.eingang("Buero/Licht", "ON")
        self.assertEqual(p.knx.angenommen, [])
        self.assertEqual(p.v.zaehler["verworfen_tabellenwechsel"], 1)
        (m,) = p.nach_quelle(vm.QUELLE)
        self.assertIn("Konfiguration wurde während der Verarbeitung gewechselt", m.text)


# ------------------------------------------------------------------
# KNX → MQTT
# ------------------------------------------------------------------

class TestKnxZuMqtt(unittest.TestCase):
    def test_v4_write_und_response_mehrere_topics(self):
        p = Pruefstand(self)
        p.knx_ein(kk.EMPFANGEN, "1/1/1", 1)
        p.knx_ein(kk.EMPFANGEN, "1/1/1", 0, dienst="response")
        texte = [(s.topic_relativ, s.text, s.quelle) for s in p.mqtt.status]
        self.assertEqual(texte, [("Buero/Licht", "ON", "Licht Büro Status"), ("Anzeige/Buero", "ON", "Anzeige Büro"),
                                 ("Buero/Licht", "OFF", "Licht Büro Status"), ("Anzeige/Buero", "OFF", "Anzeige Büro")])
        self.assertEqual((p.v.zaehler["knx_empfangen"], p.v.zaehler["status_gemeldet"]), (2, 4))
        self.assertEqual(p.knx.angenommen, [])                             # S3: kein Befehl
        self.assertEqual(len(p.diagnose.abbild().monitor), 2)              # zuerst in die Diagnose

    def test_f3_schalt_ga_erzeugt_keinen_status(self):
        p = Pruefstand(self)
        p.knx_ein(kk.EMPFANGEN, "1/0/1", 1)
        self.assertEqual(p.mqtt.status, [])

    def test_v5_nicht_zugeordnete_ga(self):
        p = Pruefstand(self)
        p.knx_ein(kk.EMPFANGEN, "5/5/5", 1)
        self.assertEqual((p.mqtt.status, p.protokoll()), ([], ()))
        (m,) = p.diagnose.abbild().monitor
        self.assertEqual((m.ga, m.art), ("5/5/5", kk.EMPFANGEN))

    def test_v6_echo_ignoriert_und_ausgehende_nicht_an_die_engine(self):
        aufrufe = []

        class ZaehlEngine(MappingEngine):
            def knx_zu_mqtt(self, ga, nutzdaten, zeit):
                aufrufe.append(ga)
                return super().knx_zu_mqtt(ga, nutzdaten, zeit)
        p = Pruefstand(self, engine=ZaehlEngine(tabelle()))
        p.knx_ein(kk.ECHO, "1/1/1", 1, quelle="1.1.250")
        p.knx_ein(kk.IGNORIERT, "1/1/1", None, dienst="read")
        befehl = KnxBefehl("1/0/1", "1.001", DPTBinary(1), "Licht Büro")
        p.knx_ein(kk.SENDEVERSUCH, "1/0/1", 1, nr=1, befehl=befehl)
        p.knx_ein(kk.GESENDET, "1/0/1", 1, nr=1, befehl=befehl)
        p.knx_ein(kk.SENDEVERSUCH, "1/0/1", 1, nr=2, befehl=befehl)
        p.knx_ein(kk.SENDEFEHLER, "1/0/1", 1, nr=2, befehl=befehl, text="keine Bestätigung")
        self.assertEqual(aufrufe, [])
        self.assertEqual(p.mqtt.status, [])
        self.assertEqual([(m.art, m.richtung) for m in p.diagnose.abbild().monitor],
                         [(kk.ECHO, kk.EINGEHEND), (kk.IGNORIERT, kk.EINGEHEND), (kk.GESENDET, kk.AUSGEHEND),
                          (kk.SENDEFEHLER, kk.AUSGEHEND)])

    def test_v11_s3_befehl_aus_knx_nie_an_das_sendewerk(self):
        class S3Engine(MappingEngine):
            def knx_zu_mqtt(self, ga, nutzdaten, zeit):
                return Ergebnis((KnxBefehl("1/0/1", "1.001", DPTBinary(1), "Fremd"),
                                 MqttStatus("Buero/Licht", "ON", "Licht Büro Status")))
        p = Pruefstand(self, engine=S3Engine(tabelle()))
        p.knx_ein(kk.EMPFANGEN, "1/1/1", 1)
        self.assertEqual(p.knx.angenommen, [])
        self.assertEqual(p.werk.zaehler["eingegangen"], 0)
        self.assertEqual(p.v.zaehler["s3_verworfen"], 1)
        self.assertEqual(len(p.mqtt.status), 1)                            # übrige Einträge weiter verarbeitet
        (m,) = p.nach_quelle(vm.QUELLE)
        self.assertEqual((m.stufe, m.kontext), (FEHLER, "GA 1/1/1, Quelle 1.1.5"))
        self.assertIn("Rückkopplungsschutz S3", m.text)

    def test_ungueltige_nutzdaten_mit_ga_kontext(self):
        p = Pruefstand(self)
        e = kk.KnxEreignis(kk.EMPFANGEN, 0.0, kk.EINGEHEND, "1/2/1", "write", DPTBinary(1), "1.1.7")   # 5.001
        p.schleife.aufrufen(p.v.knx_ereignis, e)
        (m,) = p.protokoll()
        self.assertEqual((m.stufe, m.quelle, m.kontext, m.gruppe), (FEHLER, "Dimmer Halle", "GA 1/2/1, Quelle 1.1.7",
                                                                    "knx:1/2/1"))

    def test_v15_status_nicht_uebergeben(self):
        p = Pruefstand(self)
        p.mqtt.ok = False
        p.knx_ein(kk.EMPFANGEN, "1/1/1", 1)
        self.assertEqual(p.v.zaehler["status_fehlgeschlagen"], 2)
        ms = p.nach_quelle(vm.QUELLE)
        self.assertEqual(len(ms), 2)                                       # je Topic eine Gruppe
        self.assertIn("konnte nicht an MQTT übergeben werden", ms[0].text)


# ------------------------------------------------------------------
# Echter MQTT-Kanal: Paho-Thread, Retain
# ------------------------------------------------------------------

class TestMitMqttKanal(unittest.TestCase):
    def test_v12_uebergabe_aus_dem_paho_thread(self):
        p = Pruefstand(self, mqtt_echt=True)
        threads = []
        original = p.mqtt._paho_nachricht
        p.mqtt._paho_nachricht = lambda n: (threads.append(threading.current_thread().name), original(n))
        p.paho.nachricht_aus_paho_thread(topics.set_topic(TEAM, "Buero/Licht", BASIS), "ON")
        p.schleife.leeren()
        self.assertEqual(threads, ["paho"])
        ((befehl, angenommen, _, thread),) = p.knx.angenommen
        self.assertEqual((befehl.ga, angenommen, thread), ("1/0/1", 100.0, "knx-schleife"))

    def test_v12_status_ueber_echten_kanal(self):
        p = Pruefstand(self, mqtt_echt=True)
        p.knx_ein(kk.EMPFANGEN, "1/1/1", 1)
        self.assertIn((topics.status_topic(TEAM, "Buero/Licht", BASIS), "ON", 1, True), p.paho.gesendet)
        self.assertEqual(p.v.zaehler["status_gemeldet"], 2)

    def test_v7_retained_verworfen(self):
        p = Pruefstand(self, mqtt_echt=True)
        p.paho.nachricht_aus_paho_thread(topics.set_topic(TEAM, "Buero/Licht", BASIS), "ON", retain=True)
        p.schleife.leeren()
        self.assertEqual(p.knx.angenommen, [])
        self.assertEqual(p.mqtt.zaehler["verworfen_retained"], 1)
        self.assertEqual(p.v.zaehler["mqtt_eingaenge"], 0)
        (m,) = p.protokoll()
        self.assertEqual(m.quelle, "MQTT")                                 # R3: über den Zustandsrückruf

    def test_v7_retained_mit_regel_weitergeben(self):
        p = Pruefstand(self, mqtt_echt=True, retained_set=RETAINED_WEITERGEBEN)
        p.paho.nachricht_aus_paho_thread(topics.set_topic(TEAM, "Buero/Licht", BASIS), "ON", retain=True)
        p.schleife.leeren()
        self.assertEqual(len(p.knx.angenommen), 1)

    def test_mqtt_zustand_in_die_diagnose(self):
        p = Pruefstand(self, mqtt_echt=True)
        p.mqtt._paho_zustand(True, "MQTT verbunden.")
        p.schleife.leeren()
        self.assertEqual(dict(p.diagnose.abbild().verbindungen), {"MQTT": True})


# ------------------------------------------------------------------
# Robustheit (R1)
# ------------------------------------------------------------------

class TestRobustheit(unittest.TestCase):
    def test_v13_status_wirft(self):
        p = Pruefstand(self)
        p.mqtt.wirft = OSError("simuliert")
        p.knx_ein(kk.EMPFANGEN, "1/1/1", 1)                                     # zwei Status, beide werfen
        self.assertEqual(p.v.zaehler["rueckruf_fehler"], 2)
        ms = p.nach_quelle(vm.QUELLE)
        self.assertTrue(ms and "Unerwarteter Fehler bei Ergebnis: OSError: simuliert" in ms[0].text)
        self.assertEqual(ms[0].kontext, "GA 1/1/1, Quelle 1.1.5")
        p.mqtt.wirft = None
        p.knx_ein(kk.EMPFANGEN, "1/1/1", 0)                                     # nächstes Ereignis normal
        self.assertEqual(len(p.mqtt.status), 2)
        p.pruefen_schleife_lebt()

    def test_v13_engine_wirft(self):
        class KaputteEngine(MappingEngine):
            def mqtt_zu_knx(self, rel, text, zeit):
                raise ZeroDivisionError("Fehler in der Engine")
        p = Pruefstand(self, engine=KaputteEngine(tabelle()))
        p.eingang("Buero/Licht", "ON")
        p.eingang("Buero/Licht", "ON")
        self.assertEqual(p.v.zaehler["rueckruf_fehler"], 2)
        self.assertEqual(len(p.nach_quelle(vm.QUELLE)), 1)                 # zweite Meldung zusammengefasst
        p.pruefen_schleife_lebt()

    def test_v13_annehmen_wirft_uebrige_eintraege_laufen(self):
        class Baustein:
            name, topics, beobachtete_ga = "B", frozenset({"Buero/Licht"}), frozenset()

            def bei_mqtt(self, rel, text, zeit):
                return Ergebnis((KnxBefehl("1/0/1", "1.001", DPTBinary(1), "B"), MqttStatus("Buero/Licht", "ON", "B")))

            def bei_knx(self, ga, wert, zeit):
                return Ergebnis()

            def tick(self, zeit):
                return Ergebnis()
        p = Pruefstand(self, engine=MappingEngine(tabelle(*ZUORDNUNGEN, fabriken=(lambda k: Baustein(),))))
        p.knx.wirft = RuntimeError("KNX-Kanal kaputt")
        p.eingang("Buero/Licht", "ON")
        self.assertEqual(p.v.zaehler["rueckruf_fehler"], 1)
        self.assertEqual(len(p.mqtt.status), 1)                            # Status trotzdem gesendet
        p.pruefen_schleife_lebt()

    def test_v13_diagnose_wirft_engine_laeuft_trotzdem(self):
        p = Pruefstand(self)
        with mock.patch.object(p.diagnose, "knx_ereignis", side_effect=ValueError("Diagnose kaputt")):
            p.knx_ein(kk.EMPFANGEN, "1/1/1", 1)
        self.assertEqual(len(p.mqtt.status), 2)
        self.assertEqual(p.v.zaehler["rueckruf_fehler"], 1)

    def test_v13_sendewerk_melder_ausnahmefest(self):
        diagnose = Diagnose()
        melden = sendewerk_melder(diagnose)
        with mock.patch.object(diagnose, "meldung", side_effect=RuntimeError("weg")), \
                self.assertLogs("bridge.vermittler", "ERROR"):
            melden(Meldung(HINWEIS, "x", "Sendewerk"))                     # keine Ausnahme
        werk = Sendewerk(20, 1, 2.0, Uhr(), verbunden=True, melden=melden)
        with mock.patch.object(diagnose, "meldung", side_effect=RuntimeError("weg")), self.assertLogs("bridge.vermittler"):
            werk.annehmen(KnxBefehl("1/0/1", "1.001", DPTBinary(1), "A"))
            self.assertFalse(werk.annehmen(KnxBefehl("1/0/1", "1.001", DPTBinary(1), "B")))   # Meldung wirft intern
        self.assertTrue(werk.bilanz_ok())

    def test_auch_protokollieren_wirft(self):
        p = Pruefstand(self)
        p.mqtt.wirft = OSError("a")
        with mock.patch.object(p.diagnose, "eintragen", side_effect=RuntimeError("b")), \
                self.assertLogs("bridge.vermittler", "ERROR"):
            p.knx_ein(kk.EMPFANGEN, "1/1/1", 1)
        p.pruefen_schleife_lebt()


# ------------------------------------------------------------------
# Diagnose und Wartung
# ------------------------------------------------------------------

class TestDiagnoseUndWartung(unittest.TestCase):
    def test_v14_monitor_und_zusammenfassung(self):
        p = Pruefstand(self)
        befehl = KnxBefehl("1/0/1", "1.001", DPTBinary(1), "Licht Büro")
        p.knx_ein(kk.SENDEVERSUCH, "1/0/1", 1, nr=7, befehl=befehl)
        p.knx_ein(kk.GESENDET, "1/0/1", 1, nr=7, befehl=befehl)
        (m,) = p.diagnose.abbild().monitor
        self.assertEqual((m.sendenr, m.ergebnis, m.bezeichnung), (7, kk.GESENDET, "Licht Büro"))
        for i in range(20):                                                # Flut ungültiger Werte, ein Topic
            p.eingang("Buero/Licht", f"X{i}")
        p.eingang("Halle/Dimmer", "500")                                   # anderes Topic: eigene Gruppe
        self.assertEqual([e.gruppe for e in p.protokoll()], ["mqtt:Buero/Licht", "mqtt:Halle/Dimmer"])
        p.uhr.t += 1
        p.schleife.aufrufen(p.v.wartung)
        z = [e for e in p.protokoll() if e.zusammenfassung]
        self.assertEqual([(e.gruppe, e.anzahl) for e in z], [("mqtt:Buero/Licht", 19)])

    def test_wartung_uebernimmt_zaehler(self):
        p = Pruefstand(self)
        p.eingang("Buero/Licht", "ON")
        p.schleife.aufrufen(p.v.wartung)
        k = p.v.abbild().komponenten
        self.assertEqual(set(k), {"vermittler", "sendewerk", "mqtt", "knx"})
        self.assertEqual((k["vermittler"]["mqtt_eingaenge"], k["sendewerk"]["angenommen"]), (1, 1))
        self.assertEqual(dict(k["knx"]), {"verbunden": True, "versuche": 1, "verbindungen": 1})
        self.assertEqual(set(k["vermittler"]), set(vm.ZAEHLER))

    def test_wartung_startet_keinen_takt(self):
        p = Pruefstand(self)
        vorher = {t.name for t in threading.enumerate()}
        p.schleife.aufrufen(p.v.wartung)
        aufgaben = p.schleife.aufrufen(lambda: len(asyncio.all_tasks(p.schleife.loop)))
        self.assertEqual({t.name for t in threading.enumerate()}, vorher)
        self.assertLessEqual(aufgaben, 1)                                  # nur die Testaufgabe selbst


# ------------------------------------------------------------------
# Schleife, Konstruktor, statische Prüfungen
# ------------------------------------------------------------------

class TestRahmen(unittest.TestCase):
    def test_v17_nur_in_der_schleife(self):
        p = Pruefstand(self)
        e = MqttEingang("t", "Buero/Licht", "ON", b"ON", False, 1, 0.0)
        for aufruf in (lambda: p.v.mqtt_eingang(e), lambda: p.v.knx_ereignis(SimpleNamespace(art="x")),
                       lambda: p.v.mqtt_zustand(SimpleNamespace()), p.v.wartung):
            with self.assertRaises(RuntimeError):
                aufruf()                                                   # Hauptthread, ohne Schleife
        async def falsch():
            p.v.wartung()
        andere = asyncio.new_event_loop()                                  # andere Schleife
        try:
            with self.assertRaises(RuntimeError):
                andere.run_until_complete(falsch())
        finally:
            andere.close()
        ergebnis = []
        t = threading.Thread(target=lambda: ergebnis.append(p.v.abbild()))
        t.start()
        t.join(5)
        self.assertEqual(len(ergebnis), 1)                                 # abbild aus jedem Thread

    def test_nicht_angeschlossen(self):
        uhr = Uhr()
        engine = MappingEngine(tabelle())
        v = Vermittler(engine, Sendewerk(20, 100, 2.0, uhr, tabelle=engine.tabelle), Diagnose())
        with self.assertRaises(RuntimeError):
            v.wartung()
        v.anschliessen(object(), object())
        with self.assertRaises(RuntimeError):
            v.anschliessen(object(), object())

    def test_v18_konstruktor(self):
        engine = MappingEngine(tabelle())
        with self.assertRaises(ValueError) as cm:
            Vermittler(engine, Sendewerk(20, 100, 2.0, Uhr()), Diagnose())             # tabelle=None
        self.assertIn("R2", str(cm.exception))
        with self.assertRaises(ValueError):
            Vermittler(engine, Sendewerk(20, 100, 2.0, Uhr(), tabelle=tabelle()), Diagnose())   # andere Tabelle
        with self.assertRaises(TypeError):
            Vermittler(object(), Sendewerk(20, 100, 2.0, Uhr()), Diagnose())
        with self.assertRaises(TypeError):
            Vermittler(engine, Sendewerk(20, 100, 2.0, Uhr(), tabelle=engine.tabelle), None)
        with self.assertRaises(TypeError):
            Vermittler(engine, Sendewerk(20, 100, 2.0, Uhr(), tabelle=engine.tabelle), Diagnose()).anschliessen(
                None, object())

    def test_v19_statisch(self):
        text = (_pfad.SRC / "bridge" / "vermittler.py").read_text(encoding="utf-8")
        baum = ast.parse(text)
        importe = {("." * k.level) + (k.module or "") for k in ast.walk(baum) if isinstance(k, ast.ImportFrom)} | \
                  {a.name for k in ast.walk(baum) if isinstance(k, ast.Import) for a in k.names}
        # AP7.4e-3 (Konflikt 3, Option A): zusätzlich concurrent.futures (Worker, Future) und time (monotone Uhr)
        self.assertEqual(importe, {"asyncio", "logging", ".engine", "concurrent.futures", "time"})
        literale = [k.value for k in ast.walk(baum) if isinstance(k, ast.Constant) and isinstance(k.value, str)]
        code_literale = [s for s in literale if s != ast.get_docstring(baum)]
        self.assertFalse([s for s in code_literale if re.search(r"\b\d+/\d+/\d+\b", s)])         # keine GA
        self.assertFalse([s for s in code_literale if re.search(r"team\d|/set\b|/status\b", s)])  # keine Topics

        def aufrufname(k):
            return k.func.attr if isinstance(k.func, ast.Attribute) else getattr(k.func, "id", "")
        aufrufe = [k for k in ast.walk(baum) if isinstance(k, ast.Call)]
        namen = {aufrufname(k) for k in aufrufe}
        # weiterhin ausgeschlossen: eigene Threads, Sperren, Dateien und versteckte Timer-/Worker-Alternativen
        self.assertFalse(namen & {"Thread", "Lock", "RLock", "Timer", "open", "call_later", "call_at",
                                  "ensure_future", "run_in_executor", "new_event_loop", "sleep"})

        def aufrufe_in(name, methode):
            funktion = next(k for k in ast.walk(baum) if isinstance(k, (ast.FunctionDef, ast.AsyncFunctionDef))
                            and k.name == methode)
            return [k for k in ast.walk(funktion) if isinstance(k, ast.Call) and aufrufname(k) == name]
        # Tick: genau eine Aufgabe, nur in tick_aktualisieren; Warten über die einspeisbare Funktion schlafen
        self.assertEqual(len([k for k in aufrufe if aufrufname(k) == "create_task"]), 1)
        self.assertEqual(len(aufrufe_in("create_task", "tick_aktualisieren")), 1)
        # Worker: genau ein ThreadPoolExecutor mit max_workers=1, nur in konfiguration_anbinden
        pools = [k for k in aufrufe if aufrufname(k) == "ThreadPoolExecutor"]
        self.assertEqual(len(pools), 1)
        self.assertEqual(aufrufe_in("ThreadPoolExecutor", "konfiguration_anbinden"), pools)
        self.assertEqual({kw.arg: getattr(kw.value, "value", None) for kw in pools[0].keywords}.get("max_workers"), 1)
        self.assertNotIn("threading", text)
        self.assertEqual(vm.EMPFANGEN, kk.EMPFANGEN)


if __name__ == "__main__":
    unittest.main()

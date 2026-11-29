"""
AP7.5b: reine Statusableitung der Oberfläche (bridge.gui.status), ohne Tkinter.
Die Diagnose-Abbilder werden mit den echten Datenklassen der Diagnose gebaut.
"""

import unittest
from datetime import datetime
from types import MappingProxyType

import _pfad  # noqa: F401
from bridge.diagnose import FEHLER, HINWEIS, DiagnoseAbbild, Protokolleintrag
from bridge.gui import status as st


def abbild(verbindungen=None, mqtt=None, knx=None, protokoll=(), zeit=100.0):
    komponenten = {}
    if mqtt is not None:
        komponenten["mqtt"] = MappingProxyType(dict(mqtt))
    if knx is not None:
        komponenten["knx"] = MappingProxyType(dict(knx))
    return DiagnoseAbbild(zeit=zeit, protokoll=tuple(protokoll), monitor=(), zaehler=MappingProxyType({}),
                          komponenten=MappingProxyType(komponenten),
                          verbindungen=MappingProxyType(dict(verbindungen or {})))


def eintrag(nr, quelle, stufe, text, zeit=50.0):
    return Protokolleintrag(nr=nr, zeit=zeit, stufe=stufe, quelle=quelle, text=text)


class TestMqtt(unittest.TestCase):
    def test_1_unbekannt_ohne_schluessel(self):
        for a in (None, abbild(), abbild(mqtt={"erstverbindung_fehlgeschlagen": 3, "verbunden": 0})):
            with self.subTest(a=a):
                self.assertEqual(st.mqtt_status(a).zustand, st.UNBEKANNT)
        self.assertIn("3 Fehlversuche", st.mqtt_status(abbild(mqtt={"erstverbindung_fehlgeschlagen": 3})).detail)

    def test_2_verbunden(self):
        a = st.mqtt_status(abbild({"MQTT": True}, mqtt={"verbunden": 1}))
        self.assertEqual((a.zustand, a.fehler), (st.VERBUNDEN, ""))

    def test_3_getrennt_nach_vorheriger_verbindung(self):
        a = st.mqtt_status(abbild({"MQTT": False}, mqtt={"verbunden": 1, "erstverbindung_fehlgeschlagen": 2}))
        self.assertEqual(a.zustand, st.GETRENNT)
        self.assertIn("früheren Verbindung", a.detail)

    def test_4_verbindet_nur_mit_nachgewiesenen_versuchen(self):
        a = st.mqtt_status(abbild({"MQTT": False}, mqtt={"verbunden": 0, "erstverbindung_fehlgeschlagen": 2}))
        self.assertEqual(a.zustand, st.VERBINDET)
        self.assertIn("2 Fehlversuche", a.detail)
        for ohne_nachweis in (None, {}, {"verbunden": 0, "erstverbindung_fehlgeschlagen": 0}):
            with self.subTest(zaehler=ohne_nachweis):                       # False ist nicht automatisch «verbindet»
                self.assertEqual(st.mqtt_status(abbild({"MQTT": False}, mqtt=ohne_nachweis)).zustand, st.GETRENNT)

    def test_fehlermeldung_nur_solange_juengste_meldung(self):
        protokoll = [eintrag(1, "MQTT", FEHLER, "MQTT-Verbindungsversuch 1 fehlgeschlagen", 40.0)]
        a = st.mqtt_status(abbild({"MQTT": False}, mqtt={"erstverbindung_fehlgeschlagen": 1}, protokoll=protokoll))
        self.assertEqual((a.fehler, a.fehler_zeit), ("MQTT-Verbindungsversuch 1 fehlgeschlagen", 40.0))
        protokoll.append(eintrag(2, "MQTT", HINWEIS, "MQTT verbunden."))
        self.assertEqual(st.mqtt_status(abbild({"MQTT": True}, protokoll=protokoll)).fehler, "")
        fremd = [eintrag(1, "KNX", FEHLER, "KNX kaputt")]
        self.assertEqual(st.mqtt_status(abbild({"MQTT": False}, protokoll=fremd)).fehler, "")   # andere Quelle


class TestKnx(unittest.TestCase):
    def test_5_unbekannt_ohne_schluessel_auch_bei_versuchen(self):
        a = st.knx_status(abbild(knx={"versuche": 4, "verbindungen": 0, "verbunden": False}))
        self.assertEqual(a.zustand, st.UNBEKANNT)                          # Schlüssel fehlt → unbekannt
        self.assertIn("4 Versuche", a.detail)
        self.assertEqual(st.knx_status(None).zustand, st.UNBEKANNT)

    def test_5_verbunden(self):
        self.assertEqual(st.knx_status(abbild({"KNX": True}, knx={"versuche": 1, "verbindungen": 1})).zustand,
                         st.VERBUNDEN)

    def test_5_getrennt_und_verbindet(self):
        getrennt = st.knx_status(abbild({"KNX": False}, knx={"versuche": 2, "verbindungen": 2}))
        self.assertEqual(getrennt.zustand, st.GETRENNT)                    # noch kein Versuch seit dem Verlust
        verbindet = st.knx_status(abbild({"KNX": False}, knx={"versuche": 5, "verbindungen": 2}))
        self.assertEqual(verbindet.zustand, st.VERBINDET)
        self.assertIn("3 Versuche", verbindet.detail)
        self.assertEqual(st.knx_status(abbild({"KNX": False})).zustand, st.GETRENNT)   # ohne Zähler kein «verbindet»

    def test_6_nie_verbunden_ohne_schluessel_true(self):
        faelle = [abbild(), abbild({"MQTT": True}), abbild(knx={"verbunden": True, "versuche": 1, "verbindungen": 1}),
                  abbild({"KNX": False}, knx={"verbunden": True}), abbild({"KNX": 1 == 0})]
        for a in faelle:
            with self.subTest(verbindungen=dict(a.verbindungen)):
                self.assertNotEqual(st.knx_status(a).zustand, st.VERBUNDEN)
        self.assertNotEqual(st.mqtt_status(abbild({"KNX": True})).zustand, st.VERBUNDEN)


class TestZeit(unittest.TestCase):
    def test_7_umrechnung_aus_monotoner_zeit(self):
        wand = datetime(2026, 11, 29, 14, 30, 0).timestamp()
        z = st.Zeitumrechnung(monoton=lambda: 1000.0, wanduhr=lambda: wand)
        self.assertEqual(z.text(1000.0), "14:30:00")
        self.assertEqual(z.text(1065.5), "14:31:05")
        self.assertEqual(z.text(None), "")
        self.assertEqual(z.versatz, wand - 1000.0)                          # einmal bestimmt, danach fest


class TestKonfigurationText(unittest.TestCase):
    def test_texte(self):
        from bridge.vermittler import KonfigurationsAbbild
        from common import mapping
        k = mapping.MappingKonfiguration("Halle", 3, [mapping.Zuordnung("A", "X/A", "1/0/1", "1.001", "mqtt_zu_knx")])
        self.assertEqual(st.konfiguration_text(KonfigurationsAbbild(konfiguration=k, herkunft=None, bekannt=True,
                                                                     stand="vollstaendig")),
                         "«Halle» · 1 Zuordnungen · Stand: vollstaendig")
        self.assertIn("inkonsistent", st.konfiguration_text(KonfigurationsAbbild(konfiguration=None, herkunft=None,
                                                                                 bekannt=False, stand="inkonsistent")))
        self.assertIn("ohne Zuordnungen", st.konfiguration_text(KonfigurationsAbbild(konfiguration=None, herkunft=None,
                                                                                     bekannt=True, stand="vollstaendig")))
        self.assertEqual(st.konfiguration_text(None), "keine Konfiguration angebunden")


if __name__ == "__main__":
    unittest.main()

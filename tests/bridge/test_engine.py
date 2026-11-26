"""
Unit-Tests der Mapping-Engine, Etappe 7.2a (Detailkonzept AP7.0c, Kapitel 4–6, 10 Stufe 1 und 6):
Datentypen, Engine-Tabelle, MQTT → KNX, KNX → MQTT, F3-Paare, sechs DPT und E16.

Testdaten sind neutral (keine Adressen, Topics oder Befehlswörter der Testanlage).
"""

import unittest
from unittest import mock

import _pfad  # noqa: F401
from xknx.dpt import DPTArray, DPTBinary
from xknx.telegram import GroupAddress

from bridge import engine
from bridge.engine import (FEHLER, HINWEIS, EngineTabelle, Ergebnis, KnxBefehl, MappingEngine, Meldung,
                           MqttStatus)
from common import dpt, mapping

GUELTIGE_WERTE = {
    "1.001": ("ON", "OFF"),
    "1.007": ("INCREASE", "DECREASE"),
    "1.008": ("UP", "DOWN"),
    "3.007": tuple(f"{r}:{n}" for r in ("UP", "DOWN") for n in range(1, 8)) + ("UP", "DOWN", "STOP"),
    "5.001": ("0", "1", "33.3", "12,5", "50", "99.6", "100"),
    "5.003": ("0", "1.4", "90", "180", "359", "360"),
}
UNGUELTIGE_WERTE = {
    "1.001": ("EIN", "1", "", "ONN"),
    "1.007": ("UP", "STOP", "0"),
    "1.008": ("ON", "INCREASE", "1"),
    "3.007": ("UP:8", "UP:0", "DOWN:-1", "LEFT", "STOP:1"),
    "5.001": ("101", "-1", "100.1", "abc", "nan", "inf", ""),
    "5.003": ("361", "-0.5", "x", "inf"),
}


def z(bezeichnung, topic, ga, dpt_nr="1.001", richtung="mqtt_zu_knx", uebersetzung=None, aktiv=True):
    return mapping.Zuordnung(bezeichnung=bezeichnung, topic=topic, gruppenadresse=ga, dpt=dpt_nr,
                             richtung=richtung, uebersetzung=uebersetzung, aktiv=aktiv)


def konfig(*zuordnungen, team=1):
    return mapping.MappingKonfiguration(name="Test", team=team, zuordnungen=list(zuordnungen))


def engine_mit(*zuordnungen):
    return MappingEngine(EngineTabelle.aus_konfiguration(konfig(*zuordnungen)))


def nutzdaten(dpt_nr, text):
    return dpt.zu_knx(dpt_nr, dpt.mqtt_zu_wert(dpt_nr, text))


# ------------------------------------------------------------------
# Datentypen
# ------------------------------------------------------------------

class TestDatentypen(unittest.TestCase):
    def test_unveraenderlich(self):
        objekte = (KnxBefehl("1/0/1", "1.001", DPTBinary(1), "A"), MqttStatus("A/B", "ON", "A"),
                   Meldung(HINWEIS, "t", "A"), Ergebnis())
        for o in objekte:
            with self.subTest(o=type(o).__name__), self.assertRaises(AttributeError):
                o.quelle = "X"

    def test_meldungsstufen(self):
        self.assertEqual((engine.HINWEIS, engine.FEHLER), ("hinweis", "fehler"))
        for s in ("Hinweis", "warnung", "", None):
            with self.subTest(s=s), self.assertRaises(ValueError):
                Meldung(s, "t", "q")

    def test_ergebnis_sichten_und_reihenfolge(self):
        b = KnxBefehl("1/0/1", "1.001", DPTBinary(1), "A")
        s1, s2 = MqttStatus("A/B", "ON", "A"), MqttStatus("C/D", "OFF", "C")
        m = Meldung(FEHLER, "t", "q")
        e = Ergebnis([s1, m, b, s2])                     # Liste wird zum Tupel
        self.assertEqual(e.eintraege, (s1, m, b, s2))
        self.assertEqual((e.befehle, e.status, e.meldungen), ((b,), (s1, s2), (m,)))
        self.assertEqual(Ergebnis().eintraege, ())

    def test_ergebnis_nur_drei_typen(self):
        for fremd in ("text", 1, None, {"ga": "1/0/1"}):
            with self.subTest(fremd=fremd), self.assertRaises(TypeError):
                Ergebnis((fremd,))


# ------------------------------------------------------------------
# Engine-Tabelle
# ------------------------------------------------------------------

class TestEngineTabelle(unittest.TestCase):
    def test_aufbau_inaktive_nicht_uebernommen(self):
        t = EngineTabelle.aus_konfiguration(konfig(
            z("A", "Licht/A", "1/0/1"), z("B", "Licht/B", "1/0/2", aktiv=False),
            z("C", "Licht/C", "1/0/3", richtung="knx_zu_mqtt", aktiv=False)))
        self.assertEqual(t.sendende_topics, frozenset({"Licht/A"}))
        self.assertIsNone(t.sendende("Licht/B"))
        self.assertEqual(t.meldende("1/0/3"), ())

    def test_ungueltige_konfiguration_ergibt_keine_tabelle(self):
        faelle = {
            "zwei sendende auf einem Topic": konfig(z("A", "X/Y", "1/0/1"), z("B", "X/Y", "1/0/2")),
            "F3-Paar mit verschiedenem DPT": konfig(z("A", "X/Y", "1/0/1"),
                                                     z("B", "X/Y", "1/0/2", "1.008", "knx_zu_mqtt")),
            "bidirektional und weitere": konfig(z("A", "X/Y", "1/0/1", richtung="bidirektional"),
                                                z("B", "X/Y", "1/0/2", richtung="knx_zu_mqtt")),
            "GA mit zwei DPT": konfig(z("A", "X/A", "1/0/1"), z("B", "X/B", "1/0/1", "1.008")),
            "ungültiger Wert in Übersetzung": konfig(z("A", "X/Y", "1/0/1", uebersetzung={"EIN": "AN"})),
            "E16: mehrdeutig bei knx_zu_mqtt": konfig(z("A", "X/Y", "1/0/1", "1.007", "knx_zu_mqtt",
                                                        {"S1": "INCREASE", "S2": "INCREASE"})),
            "ungültige GA": konfig(z("A", "X/Y", "0/0/0")),
            "Team ausserhalb 1–10": konfig(z("A", "X/Y", "1/0/1"), team=11),
        }
        for name, k in faelle.items():
            with self.subTest(name), self.assertRaises(mapping.ValidierungsFehler):
                EngineTabelle.aus_konfiguration(k)

    def test_falscher_typ_und_direkter_aufbau(self):
        with self.assertRaises(TypeError):
            EngineTabelle.aus_konfiguration({"name": "Test", "zuordnungen": []})
        with self.assertRaises(TypeError):
            EngineTabelle()

    def test_tabelle_unveraenderlich(self):
        t = EngineTabelle.aus_konfiguration(konfig(z("A", "X/Y", "1/0/1", uebersetzung={"EIN": "ON"})))
        with self.assertRaises(AttributeError):
            t._sendend = {}
        with self.assertRaises(TypeError):
            t._sendend["Neu"] = None
        with self.assertRaises(TypeError):
            t.sendende("X/Y").uebersetzung["AUS"] = "OFF"
        with self.assertRaises(AttributeError):
            t.sendende("X/Y").ga = "2/0/1"

    def test_spaetere_aenderung_der_quelle_wirkt_nicht(self):
        uebersetzung = {"EIN": "ON"}
        zuordnung = z("A", "X/Y", "1/0/1", uebersetzung=uebersetzung)
        k = konfig(zuordnung)
        e = MappingEngine(EngineTabelle.aus_konfiguration(k))
        uebersetzung["EIN"] = "OFF"
        zuordnung.gruppenadresse = "2/0/2"
        k.zuordnungen.append(z("B", "X/Z", "1/0/9"))
        befehl = e.mqtt_zu_knx("X/Y", "EIN", 0.0).befehle[0]
        self.assertEqual((befehl.ga, befehl.nutzdaten), ("1/0/1", DPTBinary(1)))
        self.assertEqual(e.tabelle.sendende_topics, frozenset({"X/Y"}))

    def test_sendende_topics(self):
        t = EngineTabelle.aus_konfiguration(konfig(
            z("S", "T/S", "1/0/1"), z("B", "T/B", "1/0/2", richtung="bidirektional"),
            z("M", "T/M", "1/0/3", richtung="knx_zu_mqtt"), z("I", "T/I", "1/0/4", aktiv=False),
            z("P-s", "T/P", "1/0/5"), z("P-m", "T/P", "1/0/6", richtung="knx_zu_mqtt")))
        self.assertIsInstance(t.sendende_topics, frozenset)
        self.assertEqual(t.sendende_topics, frozenset({"T/S", "T/B", "T/P"}))

    def test_leere_konfiguration(self):
        e = engine_mit()
        self.assertEqual(e.tabelle.sendende_topics, frozenset())
        self.assertEqual(e.knx_zu_mqtt("1/0/1", DPTBinary(1), 0.0), Ergebnis())
        self.assertEqual(len(e.mqtt_zu_knx("X/Y", "ON", 0.0).meldungen), 1)

    def test_500_zuordnungen(self):
        richtungen = ("mqtt_zu_knx", "knx_zu_mqtt", "bidirektional")
        zs = [z(f"Z{i}", f"Kanal/{i}", f"1/{i // 256}/{i % 256}", richtung=richtungen[i % 3]) for i in range(1, 501)]
        e = engine_mit(*zs)
        self.assertEqual(len(e.tabelle.sendende_topics), sum(1 for i in range(1, 501) if i % 3 != 1))
        self.assertEqual(e.mqtt_zu_knx("Kanal/500", "ON", 0.0).befehle[0].ga, "1/1/244")
        self.assertEqual(e.knx_zu_mqtt("1/0/1", DPTBinary(0), 0.0).status[0].topic_relativ, "Kanal/1")

    def test_engine_prueft_tabelle(self):
        e = engine_mit(z("A", "X/Y", "1/0/1"))
        for falsch in (None, konfig(), "Tabelle"):
            with self.subTest(falsch=falsch):
                with self.assertRaises(TypeError):
                    MappingEngine(falsch)
                with self.assertRaises(TypeError):
                    e.tabelle_ersetzen(falsch)
        self.assertEqual(e.tabelle.sendende_topics, frozenset({"X/Y"}))   # bisherige Tabelle bleibt

    def test_tabelle_ersetzen(self):
        e = engine_mit(z("A", "X/Y", "1/0/1"))
        alt = e.mqtt_zu_knx("X/Y", "ON", 0.0)
        e.tabelle_ersetzen(EngineTabelle.aus_konfiguration(konfig(z("A", "X/Y", "2/0/1"))))
        self.assertEqual(e.mqtt_zu_knx("X/Y", "ON", 0.0).befehle[0].ga, "2/0/1")
        self.assertEqual(alt.befehle[0].ga, "1/0/1")                       # früheres Ergebnis unverändert

    def test_tabellenwechsel_waehrend_mqtt_aufruf(self):
        """Ein Wechsel während der Verarbeitung beeinflusst das laufende Ereignis nicht."""
        e = engine_mit(z("A", "X/Y", "1/0/1"))
        neu = EngineTabelle.aus_konfiguration(konfig(z("B", "X/Y", "2/0/2", "1.008")))
        original = dpt.uebersetze_mqtt_zu_knx

        def mit_wechsel(*a, **k):
            e.tabelle_ersetzen(neu)
            return original(*a, **k)
        with mock.patch.object(engine.dpt_modul, "uebersetze_mqtt_zu_knx", side_effect=mit_wechsel):
            befehl = e.mqtt_zu_knx("X/Y", "ON", 0.0).befehle[0]
        self.assertEqual((befehl.ga, befehl.dpt, befehl.quelle), ("1/0/1", "1.001", "A"))
        self.assertIs(e.tabelle, neu)
        self.assertEqual(e.mqtt_zu_knx("X/Y", "UP", 0.0).befehle[0].ga, "2/0/2")

    def test_tabellenwechsel_waehrend_knx_aufruf(self):
        e = engine_mit(z("A", "X/Y", "1/0/1", richtung="knx_zu_mqtt"), z("A2", "X/Z", "1/0/1", richtung="knx_zu_mqtt"))
        neu = EngineTabelle.aus_konfiguration(konfig(z("B", "N/N", "1/0/1", richtung="knx_zu_mqtt")))
        original = dpt.uebersetze_knx_zu_mqtt

        def mit_wechsel(*a, **k):
            e.tabelle_ersetzen(neu)
            return original(*a, **k)
        with mock.patch.object(engine.dpt_modul, "uebersetze_knx_zu_mqtt", side_effect=mit_wechsel):
            ergebnis = e.knx_zu_mqtt("1/0/1", DPTBinary(1), 0.0)
        self.assertEqual([s.topic_relativ for s in ergebnis.status], ["X/Y", "X/Z"])
        self.assertEqual([s.topic_relativ for s in e.knx_zu_mqtt("1/0/1", DPTBinary(1), 0.0).status], ["N/N"])

    def test_deterministisch(self):
        e = engine_mit(z("A", "X/Y", "1/0/1", richtung="bidirektional", uebersetzung={"EIN": "ON", "AUS": "OFF"}))
        self.assertEqual(e.mqtt_zu_knx("X/Y", "EIN", 1.0), e.mqtt_zu_knx("X/Y", "EIN", 2.0))
        self.assertEqual(e.knx_zu_mqtt("1/0/1", DPTBinary(0), 1.0), e.knx_zu_mqtt("1/0/1", DPTBinary(0), 9.0))


# ------------------------------------------------------------------
# MQTT → KNX
# ------------------------------------------------------------------

class TestMqttZuKnx(unittest.TestCase):
    def test_t_p1_1_genau_ein_befehl(self):
        e = engine_mit(z("Licht A", "Licht/A", "1/0/1"), z("Licht B", "Licht/B", "1/0/2"))
        r = e.mqtt_zu_knx("Licht/B", "ON", 0.0)
        self.assertEqual(r.eintraege, (KnxBefehl(ga="1/0/2", dpt="1.001", nutzdaten=DPTBinary(1), quelle="Licht B"),))

    def test_sechs_dpt_alle_gueltigen_werte(self):
        for i, (d, werte) in enumerate(GUELTIGE_WERTE.items(), start=1):
            e = engine_mit(z("Z", "Kanal/K", f"2/0/{i}", d))
            for w in werte:
                with self.subTest(dpt=d, wert=w):
                    r = e.mqtt_zu_knx("Kanal/K", w, 0.0)
                    self.assertEqual(r.eintraege, (KnxBefehl(f"2/0/{i}", d, nutzdaten(d, w), "Z"),))

    def test_knx_nutzdaten_stichproben(self):
        faelle = (("1.001", "OFF", DPTBinary(0)), ("1.008", "UP", DPTBinary(0)), ("1.008", "DOWN", DPTBinary(1)),
                  ("1.007", "INCREASE", DPTBinary(1)), ("3.007", "UP:3", DPTBinary(0b1011)),
                  ("3.007", "STOP", DPTBinary(0)), ("5.001", "100", DPTArray((255,))), ("5.001", "0", DPTArray((0,))),
                  ("5.003", "360", DPTArray((255,))))
        for d, w, erwartet in faelle:
            with self.subTest(dpt=d, wert=w):
                self.assertEqual(engine_mit(z("Z", "K/K", "2/0/1", d)).mqtt_zu_knx("K/K", w, 0.0).befehle[0].nutzdaten,
                                 erwartet)

    def test_gross_kleinschreibung_und_leerzeichen(self):
        e = engine_mit(z("Z", "K/K", "2/0/1", "1.008"))
        for w in ("down", " Down ", "DOWN"):
            with self.subTest(w=w):
                self.assertEqual(e.mqtt_zu_knx("K/K", w, 0.0).befehle[0].nutzdaten, DPTBinary(1))

    def test_ungueltige_werte_abgelehnt(self):
        for i, (d, werte) in enumerate(UNGUELTIGE_WERTE.items(), start=1):
            e = engine_mit(z("Zuordnung X", "Kanal/K", f"2/0/{i}", d))
            for w in werte:
                with self.subTest(dpt=d, wert=w):
                    r = e.mqtt_zu_knx("Kanal/K", w, 0.0)
                    self.assertEqual(r.befehle, ())
                    self.assertEqual(len(r.eintraege), 1)
                    m = r.meldungen[0]
                    self.assertEqual((m.stufe, m.quelle), (FEHLER, "Zuordnung X"))
                    self.assertIn("Kanal/K", m.text)
                    self.assertIn(d, m.text)

    def test_text_kein_string(self):
        e = engine_mit(z("Z", "K/K", "2/0/1"))
        for w in (None, b"ON", 1, True):
            with self.subTest(w=w):
                r = e.mqtt_zu_knx("K/K", w, 0.0)
                self.assertEqual((r.befehle, r.meldungen[0].stufe), ((), FEHLER))

    def test_unbekanntes_topic(self):
        e = engine_mit(z("Z", "K/K", "2/0/1"), z("M", "K/M", "2/0/2", richtung="knx_zu_mqtt"),
                       z("I", "K/I", "2/0/3", aktiv=False))
        for rel in ("K/X", "K/M", "K/I", "k/k", "K/K/set", "", None, 5):
            with self.subTest(rel=rel):
                r = e.mqtt_zu_knx(rel, "ON", 0.0)
                self.assertEqual(r.befehle, ())
                self.assertEqual(len(r.meldungen), 1)
                self.assertEqual((r.meldungen[0].stufe, r.meldungen[0].quelle), (FEHLER, engine.QUELLE_ENGINE))

    def test_bidirektional_sendet(self):
        e = engine_mit(z("B", "K/B", "2/0/1", "5.001", "bidirektional"))
        self.assertEqual(e.mqtt_zu_knx("K/B", "50", 0.0).befehle, (KnxBefehl("2/0/1", "5.001", DPTArray((128,)), "B"),))

    def test_e16_mehrdeutige_uebersetzung(self):
        tabelle = {"SCHRITT_AB": "INCREASE", "HALT": "INCREASE", "SCHRITT_AUF": "DECREASE"}
        e = engine_mit(z("S", "Stoeren/S", "3/0/1", "1.007", "mqtt_zu_knx", tabelle))
        for w, bit in (("SCHRITT_AB", 1), ("HALT", 1), ("SCHRITT_AUF", 0), ("INCREASE", 1), ("decrease", 0)):
            with self.subTest(w=w):
                self.assertEqual(e.mqtt_zu_knx("Stoeren/S", w, 0.0).befehle[0].nutzdaten, DPTBinary(bit))
        self.assertEqual(e.mqtt_zu_knx("Stoeren/S", "schritt_ab", 0.0).befehle, ())   # Schlüssel sind genau

    def test_werte_ausserhalb_der_tabelle_gelten_als_standardwert(self):
        e = engine_mit(z("P", "Wert/P", "3/0/2", "5.001", "mqtt_zu_knx", {"HALB": "50", "VOLL": "100"}))
        self.assertEqual(e.mqtt_zu_knx("Wert/P", "HALB", 0.0).befehle[0].nutzdaten, DPTArray((128,)))
        self.assertEqual(e.mqtt_zu_knx("Wert/P", "25", 0.0).befehle[0].nutzdaten, DPTArray((64,)))
        self.assertEqual(e.mqtt_zu_knx("Wert/P", "LEER", 0.0).befehle, ())

    def test_ga_normalisiert(self):
        e = engine_mit(z("Z", "K/K", "01/002/003"))
        self.assertEqual(e.mqtt_zu_knx("K/K", "ON", 0.0).befehle[0].ga, "1/2/3")


# ------------------------------------------------------------------
# KNX → MQTT
# ------------------------------------------------------------------

class TestKnxZuMqtt(unittest.TestCase):
    def test_t_p1_2_genau_ein_status_kein_befehl(self):
        e = engine_mit(z("Status A", "Licht/A", "1/1/1", richtung="knx_zu_mqtt"))
        r = e.knx_zu_mqtt("1/1/1", DPTBinary(1), 0.0)
        self.assertEqual(r.eintraege, (MqttStatus(topic_relativ="Licht/A", text="ON", quelle="Status A"),))
        self.assertEqual(r.befehle, ())

    def test_sechs_dpt_rundlauf(self):
        for i, (d, werte) in enumerate(GUELTIGE_WERTE.items(), start=1):
            e = engine_mit(z("Z", "Kanal/K", f"2/0/{i}", d, "knx_zu_mqtt"))
            for w in werte:
                with self.subTest(dpt=d, wert=w):
                    r = e.knx_zu_mqtt(f"2/0/{i}", nutzdaten(d, w), 0.0)
                    self.assertEqual(r.eintraege, (MqttStatus("Kanal/K", dpt.rundlauf(d, w), "Z"),))

    def test_stichproben_und_rundung(self):
        faelle = (("1.001", DPTBinary(0), "OFF"), ("1.008", DPTBinary(1), "DOWN"), ("1.007", DPTBinary(0), "DECREASE"),
                  ("3.007", DPTBinary(0b1011), "UP:3"), ("3.007", DPTBinary(0b0111), "DOWN:7"),
                  ("3.007", DPTBinary(0), "STOP"), ("5.001", DPTArray((255,)), "100"), ("5.001", DPTArray((128,)), "50"),
                  ("5.001", DPTArray((1,)), "0"), ("5.003", DPTArray((128,)), "181"), ("5.003", DPTArray((255,)), "360"))
        for d, daten, text in faelle:
            with self.subTest(dpt=d, daten=daten):
                r = engine_mit(z("Z", "K/K", "2/0/1", d, "knx_zu_mqtt")).knx_zu_mqtt("2/0/1", daten, 0.0)
                self.assertEqual(r.status[0].text, text)

    def test_mehrere_meldende_je_ga_in_reihenfolge(self):
        e = engine_mit(z("Erst", "Anzeige/1", "1/1/1", richtung="knx_zu_mqtt"),
                       z("Andere", "Anzeige/X", "1/1/2", richtung="knx_zu_mqtt"),
                       z("Zweit", "Anzeige/2", "1/1/1", richtung="bidirektional"),
                       z("Dritt", "Anzeige/3", "1/1/1", richtung="knx_zu_mqtt", uebersetzung={"an": "ON", "aus": "OFF"}))
        r = e.knx_zu_mqtt("1/1/1", DPTBinary(1), 0.0)
        self.assertEqual(r.eintraege, (MqttStatus("Anzeige/1", "ON", "Erst"), MqttStatus("Anzeige/2", "ON", "Zweit"),
                                       MqttStatus("Anzeige/3", "an", "Dritt")))

    def test_rueckuebersetzung(self):
        e = engine_mit(z("B", "K/B", "2/0/1", richtung="bidirektional", uebersetzung={"EIN": "ON", "AUS": "OFF"}),
                       z("P", "K/P", "2/0/2", "5.001", "knx_zu_mqtt", {"HALB": "50", "VOLL": "100"}))
        self.assertEqual(e.knx_zu_mqtt("2/0/1", DPTBinary(0), 0.0).status[0].text, "AUS")
        self.assertEqual(e.knx_zu_mqtt("2/0/2", DPTArray((128,)), 0.0).status[0].text, "HALB")
        self.assertEqual(e.knx_zu_mqtt("2/0/2", DPTArray((64,)), 0.0).status[0].text, "25")   # ohne Eintrag: Standardwert

    def test_ga_ohne_meldende_zuordnung_leer(self):
        e = engine_mit(z("S", "K/S", "2/0/1"), z("I", "K/I", "2/0/2", richtung="knx_zu_mqtt", aktiv=False))
        for ga in ("2/0/1", "2/0/2", "9/7/9"):
            with self.subTest(ga=ga):
                self.assertEqual(e.knx_zu_mqtt(ga, DPTBinary(1), 0.0), Ergebnis())

    def test_bidirektional_nur_status(self):
        e = engine_mit(z("B", "K/B", "2/0/1", "1.008", "bidirektional"))
        r = e.knx_zu_mqtt("2/0/1", DPTBinary(0), 0.0)
        self.assertEqual(r.eintraege, (MqttStatus("K/B", "UP", "B"),))

    def test_ungueltige_nutzdaten(self):
        e = engine_mit(z("S1", "K/1", "2/0/1", richtung="knx_zu_mqtt"), z("S2", "K/2", "2/0/1", richtung="knx_zu_mqtt"),
                       z("P", "K/P", "2/0/2", "5.001", "knx_zu_mqtt"))
        for ga, daten in (("2/0/1", DPTArray((1, 2))), ("2/0/1", DPTBinary(5)), ("2/0/1", None), ("2/0/1", 1),
                          ("2/0/2", DPTBinary(1)), ("2/0/2", DPTArray((1, 2))), ("2/0/2", "50")):
            with self.subTest(ga=ga, daten=daten):
                r = e.knx_zu_mqtt(ga, daten, 0.0)
                self.assertEqual((r.befehle, r.status), ((), ()))
                erwartet = ("S1", "S2") if ga == "2/0/1" else ("P",)
                self.assertEqual(tuple(m.quelle for m in r.meldungen), erwartet)
                self.assertTrue(all(m.stufe == FEHLER for m in r.meldungen))

    def test_ga_schreibweisen(self):
        e = engine_mit(z("S", "K/S", "1/2/3", richtung="knx_zu_mqtt"))
        for ga in ("1/2/3", "01/2/003", GroupAddress("1/2/3")):
            with self.subTest(ga=ga):
                self.assertEqual(e.knx_zu_mqtt(ga, DPTBinary(1), 0.0).status[0].topic_relativ, "K/S")
        for ga in ("1/2", "0/0/0", "32/0/0", "a/b/c", None):
            with self.subTest(ga=ga):
                r = e.knx_zu_mqtt(ga, DPTBinary(1), 0.0)
                self.assertEqual((r.status, r.befehle), ((), ()))
                self.assertEqual((r.meldungen[0].stufe, r.meldungen[0].quelle), (FEHLER, engine.QUELLE_ENGINE))

    def test_nie_ein_befehl_aus_knx(self):
        """Alle Zuordnungsarten, alle sechs DPT, gültige und ungültige Nutzdaten: nie ein KnxBefehl (S3)."""
        richtungen = ("mqtt_zu_knx", "knx_zu_mqtt", "bidirektional")
        for d, werte in GUELTIGE_WERTE.items():
            for richtung in richtungen:
                e = engine_mit(z("Z", "K/K", "2/0/1", d, richtung))
                for daten in [nutzdaten(d, w) for w in werte] + [DPTBinary(0), DPTArray((7,)), None]:
                    with self.subTest(dpt=d, richtung=richtung, daten=daten):
                        self.assertEqual(e.knx_zu_mqtt("2/0/1", daten, 0.0).befehle, ())


# ------------------------------------------------------------------
# F3-Paare
# ------------------------------------------------------------------

class TestF3Paar(unittest.TestCase):
    def setUp(self):
        self.e = engine_mit(z("Schalten", "Raum/Licht", "4/0/1"),
                            z("Status", "Raum/Licht", "4/1/1", richtung="knx_zu_mqtt"))

    def test_t_p1_3(self):
        r = self.e.mqtt_zu_knx("Raum/Licht", "ON", 0.0)
        self.assertEqual(r.eintraege, (KnxBefehl("4/0/1", "1.001", DPTBinary(1), "Schalten"),))
        r = self.e.knx_zu_mqtt("4/1/1", DPTBinary(1), 0.0)
        self.assertEqual(r.eintraege, (MqttStatus("Raum/Licht", "ON", "Status"),))
        self.assertEqual(self.e.knx_zu_mqtt("4/0/1", DPTBinary(1), 0.0), Ergebnis())   # Schalt-GA: kein Status

    def test_sendende_topics_einmal(self):
        self.assertEqual(self.e.tabelle.sendende_topics, frozenset({"Raum/Licht"}))

    def test_unterschiedliche_uebersetzungen_je_richtung(self):
        e = engine_mit(z("Schalten", "Raum/Licht", "4/0/1", uebersetzung={"EIN": "ON", "AUS": "OFF"}),
                       z("Status", "Raum/Licht", "4/1/1", richtung="knx_zu_mqtt", uebersetzung={"an": "ON", "aus": "OFF"}))
        self.assertEqual(e.mqtt_zu_knx("Raum/Licht", "EIN", 0.0).befehle[0].nutzdaten, DPTBinary(1))
        self.assertEqual(e.mqtt_zu_knx("Raum/Licht", "an", 0.0).befehle, ())       # Tabelle der meldenden gilt nicht
        self.assertEqual(e.knx_zu_mqtt("4/1/1", DPTBinary(0), 0.0).status[0].text, "aus")

    def test_schalt_ga_zugleich_meldend_fuer_anderes_topic(self):
        e = engine_mit(z("Schalten", "Raum/Licht", "4/0/1"),
                       z("Status", "Raum/Licht", "4/1/1", richtung="knx_zu_mqtt"),
                       z("Zentral", "Anzeige/Zentral", "4/0/1", richtung="knx_zu_mqtt"))
        r = e.knx_zu_mqtt("4/0/1", DPTBinary(1), 0.0)
        self.assertEqual(r.eintraege, (MqttStatus("Anzeige/Zentral", "ON", "Zentral"),))


if __name__ == "__main__":
    unittest.main()

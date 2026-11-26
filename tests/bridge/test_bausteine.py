"""
Unit-Tests der Funktionsbausteine in der Mapping-Engine, Etappe 7.2b (Detailkonzept AP7.0c, Kapitel 4.3, 6.3 S3):
Schnittstelle und Registrierung, MQTT- und KNX-Aufrufpunkte, S3-Schutz, tick(zeit), Sperren und Tabellenwechsel.

Der Test-Baustein existiert nur hier (kein produktiver Baustein, F4). Testdaten sind neutral.
"""

import ast
import sys
import threading
import time
import unittest
from unittest import mock

import _pfad  # noqa: F401
from xknx.dpt import DPTArray, DPTBinary

from bridge import bausteine, engine
from bridge.engine import FEHLER, HINWEIS, EngineTabelle, Ergebnis, KnxBefehl, MappingEngine, Meldung, MqttStatus
from common import dpt, mapping


def z(bezeichnung, topic, ga, dpt_nr="1.001", richtung="mqtt_zu_knx", uebersetzung=None, aktiv=True):
    return mapping.Zuordnung(bezeichnung=bezeichnung, topic=topic, gruppenadresse=ga, dpt=dpt_nr,
                             richtung=richtung, uebersetzung=uebersetzung, aktiv=aktiv)


def konfig():
    """Neutrale Grundkonfiguration: zwei Topics für Bausteine, ein reguläres F3-Paar, eine inaktive Zuordnung."""
    return mapping.MappingKonfiguration(name="Test", team=1, zuordnungen=[
        z("Fahren", "Kanal/Fahren", "5/0/1", "1.008"),
        z("Position", "Kanal/Position", "5/1/1", "5.001", "knx_zu_mqtt"),
        z("Stufe", "Kanal/Stufe", "5/0/2", "5.001", "bidirektional"),
        z("Licht schalten", "Licht/A", "1/0/1"),
        z("Licht Status", "Licht/A", "1/1/1", richtung="knx_zu_mqtt"),
        z("Ruhend", "Kanal/Ruhend", "5/0/9", aktiv=False),
    ])


class Testbaustein:
    """Konfigurierbarer Test-Baustein; zeichnet alle Aufrufe auf."""

    def __init__(self, name="TB", topics=(), ga=(), mqtt=None, knx=None, tick=None):
        self.name = name
        self.topics = frozenset(topics)
        self.beobachtete_ga = frozenset(ga)
        self.aufrufe = []
        self._mqtt, self._knx, self._tick = mqtt, knx, tick

    def bei_mqtt(self, rel, text, zeit):
        self.aufrufe.append(("bei_mqtt", rel, text, zeit))
        return self._mqtt(self, rel, text, zeit) if self._mqtt else Ergebnis()

    def bei_knx(self, ga, wert, zeit):
        self.aufrufe.append(("bei_knx", ga, wert, zeit))
        return self._knx(self, ga, wert, zeit) if self._knx else Ergebnis()

    def tick(self, zeit):
        self.aufrufe.append(("tick", zeit))
        return self._tick(self, zeit) if self._tick else Ergebnis()


def fabrik(**kw):
    """Fabrik (konfig) -> Testbaustein; erzeugte Instanzen und empfangene Konfigurationen in .instanzen/.konfigs."""
    def f(k):
        f.konfigs.append(k)
        b = Testbaustein(**kw)
        f.instanzen.append(b)
        return b
    f.instanzen, f.konfigs = [], []
    return f


def tabelle(*fabriken, k=None):
    return EngineTabelle.aus_konfiguration(k or konfig(), fabriken)


def engine_mit(*fabriken):
    return MappingEngine(tabelle(*fabriken))


def befehl(ga="5/0/1", d="1.008", text="DOWN", quelle="egal"):
    return KnxBefehl(ga, d, dpt.zu_knx(d, dpt.mqtt_zu_wert(d, text)), quelle)


def fehler_von(aufruf):
    """Führt aufruf aus, verlangt einen ValidierungsFehler und gibt dessen Fehlerliste zurück."""
    try:
        aufruf()
    except mapping.ValidierungsFehler as f:
        return f.fehler
    raise AssertionError("ValidierungsFehler erwartet, aber keiner ausgelöst")


# ------------------------------------------------------------------
# Schnittstelle und Registrierung
# ------------------------------------------------------------------

class TestSchnittstelle(unittest.TestCase):
    def test_verzeichnis_leer_und_protokoll(self):
        self.assertEqual(bausteine.BAUSTEINE, {})
        self.assertEqual(bausteine.METHODEN, ("bei_mqtt", "bei_knx", "tick"))
        self.assertEqual(bausteine.formfehler(Testbaustein()), [])

    def test_leeres_verzeichnis_verhaelt_sich_wie_ohne_bausteine(self):
        ohne = MappingEngine(EngineTabelle.aus_konfiguration(konfig()))
        mit = MappingEngine(EngineTabelle.aus_konfiguration(konfig(), bausteine.BAUSTEINE.values()))
        for aufruf in (lambda e: e.mqtt_zu_knx("Kanal/Fahren", "UP", 1.0), lambda e: e.mqtt_zu_knx("X/Y", "ON", 1.0),
                       lambda e: e.knx_zu_mqtt("5/1/1", DPTArray((128,)), 1.0), lambda e: e.knx_zu_mqtt("1/1/1", DPTBinary(1), 1.0),
                       lambda e: e.knx_zu_mqtt("9/7/9", DPTBinary(1), 1.0), lambda e: e.tick(1.0)):
            self.assertEqual(aufruf(ohne), aufruf(mit))
        self.assertEqual((ohne.tabelle.baustein_namen, ohne.tick(5.0)), ((), Ergebnis()))

    def test_kein_zirkulaerer_laufzeitimport(self):
        """bausteine importiert die Engine nur innerhalb von «if TYPE_CHECKING:» (nie zur Laufzeit)."""
        baum = ast.parse((_pfad.SRC / "bridge" / "bausteine.py").read_text(encoding="utf-8"))
        laufzeit = []
        for knoten in baum.body:
            if isinstance(knoten, ast.If) and isinstance(knoten.test, ast.Name) and knoten.test.id == "TYPE_CHECKING":
                continue
            for k in ast.walk(knoten):
                if isinstance(k, ast.ImportFrom):
                    laufzeit.append(k.module or "")
                elif isinstance(k, ast.Import):
                    laufzeit += [a.name for a in k.names]
        self.assertEqual(laufzeit, ["__future__", "typing"])


class TestRegistrierung(unittest.TestCase):
    def test_gueltiger_baustein(self):
        f = fabrik(topics={"Kanal/Fahren"}, ga={"5/1/1"})
        t = tabelle(f)
        self.assertEqual(t.baustein_namen, ("TB",))
        self.assertEqual(len(f.instanzen), 1)
        k = f.konfigs[0]
        self.assertIsInstance(k, mapping.MappingKonfiguration)
        self.assertEqual(k.als_dict(), konfig().als_dict())                 # Kopie der vollständigen Konfiguration

    def test_fabrik_erhaelt_unabhaengige_kopie(self):
        quelle = konfig()

        def boese(k):
            k.zuordnungen.clear()
            k.name = "verändert"
            return Testbaustein()
        t = EngineTabelle.aus_konfiguration(quelle, [boese])
        self.assertEqual(len(quelle.zuordnungen), 6)
        self.assertEqual(quelle.name, "Test")
        self.assertIn("Kanal/Fahren", t.sendende_topics)

    def test_ungueltige_oder_unvollstaendige_bausteine(self):
        class OhneTick:
            name, topics, beobachtete_ga = "X", frozenset(), frozenset()

            def bei_mqtt(self, *a):
                return Ergebnis()

            def bei_knx(self, *a):
                return Ergebnis()

        def mit(**attr):
            b = Testbaustein()
            for k, v in attr.items():
                setattr(b, k, v)
            return b
        faelle = {
            "Methode fehlt": lambda k: OhneTick(),
            "Name leer": lambda k: mit(name="  "),
            "Name kein Text": lambda k: mit(name=None),
            "topics als Liste": lambda k: mit(topics=["Kanal/Fahren"]),
            "topics als Text": lambda k: mit(topics="Kanal/Fahren"),
            "GA kein Text": lambda k: mit(beobachtete_ga={5}),
            "Methode nicht aufrufbar": lambda k: mit(tick="nein"),
            "Fabrik liefert nichts": lambda k: None,
            "Fabrik löst Fehler aus": lambda k: 1 / 0,
        }
        for name, f in faelle.items():
            with self.subTest(name):
                fehler = fehler_von(lambda: tabelle(f))
                self.assertTrue(fehler)

    def test_doppelte_namen(self):
        fehler = fehler_von(lambda: tabelle(fabrik(name="A"), fabrik(name="A", topics={"Kanal/Fahren"})))
        self.assertTrue(any("bereits vergeben" in f for f in fehler))

    def test_doppeltes_topic(self):
        fehler = fehler_von(lambda: tabelle(fabrik(name="A", topics={"Kanal/Fahren"}),
                                            fabrik(name="B", topics={"Kanal/Fahren"})))
        self.assertTrue(any("gehört bereits Baustein «A»" in f for f in fehler))

    def test_topic_ohne_aktive_sendende_zuordnung(self):
        for t in ("Kanal/Position", "Kanal/Ruhend", "Kanal/Unbekannt"):
            with self.subTest(t=t):
                fehler = fehler_von(lambda: tabelle(fabrik(topics={t})))
                self.assertTrue(any("keine aktive sendende Zuordnung" in f for f in fehler))

    def test_bidirektionales_topic_zulaessig(self):
        self.assertEqual(tabelle(fabrik(topics={"Kanal/Stufe"})).baustein_namen, ("TB",))

    def test_unbekannte_beobachtete_ga(self):
        for ga in ("9/7/9", "5/0/9"):                                      # unbekannt bzw. nur inaktiv
            with self.subTest(ga=ga):
                fehler = fehler_von(lambda: tabelle(fabrik(ga={ga})))
                self.assertTrue(any("in keiner aktiven Zuordnung" in f for f in fehler))

    def test_beobachtete_ga_jeder_richtung_und_schreibweise(self):
        f = fabrik(ga={"05/0/01", "5/1/1", "1/1/1"})
        e = MappingEngine(tabelle(f))
        e.knx_zu_mqtt("5/0/1", DPTBinary(1), 0.0)
        self.assertEqual(f.instanzen[0].aufrufe[0][:2], ("bei_knx", "5/0/1"))

    def test_ungueltige_topics_und_ga(self):
        for kw in ({"topics": {"Kanal//Fahren"}}, {"topics": {"team1/Kanal"}}, {"topics": {"Kanal/Fahren/set"}},
                   {"topics": {""}}, {"ga": {"0/0/0"}}, {"ga": {"1/8/1"}}, {"ga": {"x"}}, {"ga": {"1/0"}}):
            with self.subTest(kw=kw):
                self.assertTrue(fehler_von(lambda: tabelle(fabrik(**kw))))

    def test_alle_fehler_gesammelt(self):
        fehler = fehler_von(lambda: tabelle(fabrik(name="A", topics={"Kanal/Unbekannt"}, ga={"9/7/9"}),
                                            fabrik(name="A"), lambda k: None))
        self.assertGreaterEqual(len(fehler), 4)

    def test_ungueltige_konfiguration_vor_fabrik(self):
        f = fabrik()
        k = konfig()
        k.zuordnungen.append(z("Doppelt", "Kanal/Fahren", "5/0/3", "1.008"))
        with self.assertRaises(mapping.ValidierungsFehler):
            EngineTabelle.aus_konfiguration(k, [f])
        self.assertEqual(f.instanzen, [])                                   # Fabrik nie aufgerufen

    def test_fehlerhafter_wechsel_laesst_alte_tabelle_und_zustand(self):
        zaehlend = fabrik(topics={"Kanal/Fahren"},
                          mqtt=lambda b, rel, text, zeit: Ergebnis((MqttStatus("Kanal/Zaehler", str(len(b.aufrufe)), "x"),)))
        e = MappingEngine(tabelle(zaehlend))
        alt = e.tabelle
        e.mqtt_zu_knx("Kanal/Fahren", "UP", 0.0)
        with self.assertRaises(mapping.ValidierungsFehler):
            e.tabelle_ersetzen(tabelle(fabrik(topics={"Kanal/Unbekannt"})))
        self.assertIs(e.tabelle, alt)
        self.assertEqual(e.mqtt_zu_knx("Kanal/Fahren", "UP", 0.0).status[0].text, "2")   # Zustand erhalten

    def test_neue_instanzen_nach_wechsel(self):
        f = fabrik(topics={"Kanal/Fahren"},
                   mqtt=lambda b, rel, text, zeit: Ergebnis((MqttStatus("Kanal/Zaehler", str(len(b.aufrufe)), "x"),)))
        e = MappingEngine(tabelle(f))
        e.mqtt_zu_knx("Kanal/Fahren", "UP", 0.0)
        e.mqtt_zu_knx("Kanal/Fahren", "UP", 0.0)
        e.tabelle_ersetzen(tabelle(f))
        self.assertEqual(len(f.instanzen), 2)
        self.assertIsNot(f.instanzen[0], f.instanzen[1])
        self.assertEqual(e.mqtt_zu_knx("Kanal/Fahren", "UP", 0.0).status[0].text, "1")   # kein alter Zustand
        self.assertEqual(len(f.instanzen[0].aufrufe), 2)


# ------------------------------------------------------------------
# MQTT-Ereignisse
# ------------------------------------------------------------------

class TestMqtt(unittest.TestCase):
    def test_baustein_uebernimmt_topic(self):
        f = fabrik(name="Fahrlogik", topics={"Kanal/Fahren"},
                   mqtt=lambda b, rel, text, zeit: Ergebnis((befehl("05/0/01", "1.008", "UP", "gefälscht"),
                                                             MqttStatus("Kanal/Fahren", "fährt", "x"),
                                                             Meldung(HINWEIS, "angenommen", "x"))))
        e = engine_mit(f)
        r = e.mqtt_zu_knx("Kanal/Fahren", "DOWN", 7.5)
        self.assertEqual(f.instanzen[0].aufrufe, [("bei_mqtt", "Kanal/Fahren", "DOWN", 7.5)])
        self.assertEqual(r.eintraege, (KnxBefehl("5/0/1", "1.008", DPTBinary(0), "Fahrlogik"),   # GA normalisiert
                                       MqttStatus("Kanal/Fahren", "fährt", "Fahrlogik"),
                                       Meldung(HINWEIS, "angenommen", "Fahrlogik")))
        self.assertNotIn(KnxBefehl("5/0/1", "1.008", DPTBinary(1), "Fahren"), r.eintraege)     # Standardweg nicht

    def test_nicht_passender_baustein_nicht_aufgerufen(self):
        f = fabrik(topics={"Kanal/Fahren"}, ga={"5/1/1"})
        e, ohne = engine_mit(f), MappingEngine(EngineTabelle.aus_konfiguration(konfig()))
        for rel, text in (("Licht/A", "ON"), ("Kanal/Stufe", "40"), ("Kanal/Unbekannt", "ON")):
            with self.subTest(rel=rel):
                self.assertEqual(e.mqtt_zu_knx(rel, text, 0.0), ohne.mqtt_zu_knx(rel, text, 0.0))
        self.assertEqual(f.instanzen[0].aufrufe, [])

    def test_fehler_im_baustein(self):
        anzahl = []

        def wirft(b, rel, text, zeit):
            anzahl.append(1)
            raise RuntimeError("defekt")
        e = engine_mit(fabrik(name="Defekt", topics={"Kanal/Fahren"}, mqtt=wirft))
        r = e.mqtt_zu_knx("Kanal/Fahren", "UP", 0.0)
        self.assertEqual((r.befehle, r.status), ((), ()))
        self.assertEqual(len(r.meldungen), 1)
        m = r.meldungen[0]
        self.assertEqual((m.stufe, m.quelle), (FEHLER, "Defekt"))
        self.assertIn("RuntimeError: defekt", m.text)
        self.assertEqual(e.mqtt_zu_knx("Licht/A", "ON", 0.0).befehle[0].ga, "1/0/1")   # andere unberührt
        e.mqtt_zu_knx("Kanal/Fahren", "UP", 0.0)
        self.assertEqual(len(anzahl), 2)                                               # Baustein bleibt aktiv

    def test_fehlerhafte_ausgaben_verworfen(self):
        gueltig = MqttStatus("Kanal/Ok", "ok", "x")
        faelle = {
            "kein Ergebnis (None)": None,
            "Liste statt Ergebnis": [gueltig],
            "KnxBefehl ungültige GA": Ergebnis((befehl("0/0/0"), gueltig)),
            "KnxBefehl nicht unterstützter DPT": Ergebnis((KnxBefehl("5/0/1", "9.001", DPTArray((1, 2)), "x"), gueltig)),
            "KnxBefehl falsche Nutzdaten": Ergebnis((KnxBefehl("5/0/1", "1.008", DPTArray((1, 2)), "x"), gueltig)),
            "MqttStatus ungültiges Topic": Ergebnis((MqttStatus("Kanal/Ok/status", "x", "x"), gueltig)),
            "MqttStatus Text kein String": Ergebnis((MqttStatus("Kanal/Ok", 5, "x"), gueltig)),
            "Meldung Text kein String": Ergebnis((Meldung(HINWEIS, None, "x"), gueltig)),
        }
        for name, ausgabe in faelle.items():
            with self.subTest(name):
                e = engine_mit(fabrik(name="B", topics={"Kanal/Fahren"}, mqtt=lambda b, r, t, z, a=ausgabe: a))
                r = e.mqtt_zu_knx("Kanal/Fahren", "UP", 0.0)
                self.assertEqual(r.befehle, ())
                self.assertTrue(r.meldungen and all(m.stufe == FEHLER and m.quelle == "B" for m in r.meldungen))
                erwartet = () if name in ("kein Ergebnis (None)", "Liste statt Ergebnis") else (MqttStatus("Kanal/Ok", "ok", "B"),)
                self.assertEqual(r.status, erwartet)                       # gültige Einträge bleiben


# ------------------------------------------------------------------
# KNX-Ereignisse und S3
# ------------------------------------------------------------------

def boese_knx(b, ga, wert, zeit):
    return Ergebnis((befehl(), MqttStatus("Kanal/Abgeleitet", "x", "x"), befehl("1/0/1", "1.001", "ON")))


class TestKnxUndS3(unittest.TestCase):
    def test_beobachtete_ga_nach_standardweg_mit_dekodiertem_wert(self):
        f = fabrik(ga={"5/1/1"}, knx=lambda b, ga, wert, zeit: Ergebnis((MqttStatus("Kanal/Abgeleitet", "x", "y"),)))
        e = engine_mit(f)
        r = e.knx_zu_mqtt("5/1/1", DPTArray((128,)), 3.0)
        self.assertEqual(f.instanzen[0].aufrufe, [("bei_knx", "5/1/1", dpt.von_knx("5.001", DPTArray((128,))), 3.0)])
        self.assertEqual(r.eintraege, (MqttStatus("Kanal/Position", "50", "Position"),
                                       MqttStatus("Kanal/Abgeleitet", "x", "TB")))

    def test_nicht_beobachtete_ga_kein_aufruf(self):
        f = fabrik(ga={"5/1/1"})
        e = engine_mit(f)
        self.assertEqual(e.knx_zu_mqtt("1/1/1", DPTBinary(1), 0.0).status, (MqttStatus("Licht/A", "ON", "Licht Status"),))
        self.assertEqual(e.knx_zu_mqtt("9/7/9", DPTBinary(1), 0.0), Ergebnis())
        self.assertEqual(f.instanzen[0].aufrufe, [])

    def test_beobachtete_ga_ohne_meldende_zuordnung(self):
        f = fabrik(ga={"5/0/1"}, knx=lambda b, ga, wert, zeit: Ergebnis((MqttStatus("Kanal/Fahrt", "aktiv", "x"),)))
        r = engine_mit(f).knx_zu_mqtt("5/0/1", DPTBinary(1), 0.0)
        self.assertEqual(r.eintraege, (MqttStatus("Kanal/Fahrt", "aktiv", "TB"),))

    def test_s3_kein_befehl_ueber_bei_knx(self):
        e = engine_mit(fabrik(name="Böse", ga={"5/1/1"}, knx=boese_knx))
        r = e.knx_zu_mqtt("5/1/1", DPTArray((128,)), 0.0)
        self.assertEqual(r.befehle, ())
        self.assertEqual(r.status, (MqttStatus("Kanal/Position", "50", "Position"), MqttStatus("Kanal/Abgeleitet", "x", "Böse")))
        s3 = [m for m in r.meldungen if "S3" in m.text]
        self.assertEqual(len(s3), 2)
        self.assertTrue(all(m.stufe == FEHLER and m.quelle == "Böse" for m in s3))

    def test_s3_alle_ga_und_nutzdaten(self):
        """Böse Bausteine auf allen aktiven GA; beliebige Telegramme: nie ein KnxBefehl (T-P1-5)."""
        alle_ga = {"5/0/1", "5/1/1", "5/0/2", "1/0/1", "1/1/1"}
        e = engine_mit(fabrik(name="B1", ga=alle_ga, knx=boese_knx), fabrik(name="B2", ga={"5/1/1"}, knx=boese_knx))
        for ga in sorted(alle_ga) + ["9/7/9", "x"]:
            for daten in (DPTBinary(0), DPTBinary(1), DPTArray((0,)), DPTArray((255,)), None):
                with self.subTest(ga=ga, daten=daten):
                    self.assertEqual(e.knx_zu_mqtt(ga, daten, 0.0).befehle, ())

    def test_letzte_schutzstufe(self):
        sauber = engine._ohne_befehle([MqttStatus("A/B", "x", "q"), befehl()])
        self.assertEqual(sauber[0], MqttStatus("A/B", "x", "q"))
        self.assertIsInstance(sauber[1], Meldung)
        self.assertIn("S3", sauber[1].text)

    def test_fehlerhafte_status_ausgaben(self):
        ausgabe = Ergebnis((MqttStatus("", "x", "x"), MqttStatus("Kanal/Ok", b"x", "x"), MqttStatus("Kanal/Ok", "ok", "x")))
        r = engine_mit(fabrik(ga={"5/1/1"}, knx=lambda b, *a: ausgabe)).knx_zu_mqtt("5/1/1", DPTArray((0,)), 0.0)
        self.assertEqual(r.status, (MqttStatus("Kanal/Position", "0", "Position"), MqttStatus("Kanal/Ok", "ok", "TB")))
        self.assertEqual(len(r.meldungen), 2)

    def test_bausteinfehler_laesst_standardstatus(self):
        def wirft(*a):
            raise ValueError("kaputt")
        e = engine_mit(fabrik(name="A", ga={"5/1/1"}, knx=wirft),
                       fabrik(name="B", ga={"5/1/1"}, knx=lambda b, *a: Ergebnis((MqttStatus("Kanal/B", "b", "x"),))))
        r = e.knx_zu_mqtt("5/1/1", DPTArray((255,)), 0.0)
        self.assertEqual(r.status, (MqttStatus("Kanal/Position", "100", "Position"), MqttStatus("Kanal/B", "b", "B")))
        self.assertEqual([(m.quelle, m.stufe) for m in r.meldungen], [("A", FEHLER)])
        self.assertEqual(engine_mit(fabrik(ga={"5/1/1"}, knx=lambda *a: None)).knx_zu_mqtt("5/1/1", DPTArray((0,)), 0.0).status,
                         (MqttStatus("Kanal/Position", "0", "Position"),))

    def test_ungueltige_nutzdaten_baustein_nicht_aufgerufen(self):
        f = fabrik(name="Beob", ga={"5/1/1", "5/0/1"})
        e = engine_mit(f)
        r = e.knx_zu_mqtt("5/1/1", DPTBinary(1), 0.0)                      # 5.001 erwartet DPTArray
        self.assertEqual([m.quelle for m in r.meldungen], ["Position", "Beob"])
        r = e.knx_zu_mqtt("5/0/1", DPTArray((1, 2)), 0.0)
        self.assertEqual([m.quelle for m in r.meldungen], ["Beob"])
        self.assertEqual(f.instanzen[0].aufrufe, [])


# ------------------------------------------------------------------
# tick(zeit)
# ------------------------------------------------------------------

class TestTick(unittest.TestCase):
    def test_tick_an_alle_bausteine_zeit_unveraendert(self):
        f1, f2 = fabrik(name="Eins"), fabrik(name="Zwei", topics={"Kanal/Fahren"})
        e = engine_mit(f1, f2)
        zeiten = (0.0, 1.5, 1e9 + 0.123456789, -5.0, 3)
        for t in zeiten:
            e.tick(t)
        for f in (f1, f2):
            aufrufe = f.instanzen[0].aufrufe
            self.assertEqual([a[0] for a in aufrufe], ["tick"] * len(zeiten))
            self.assertTrue(all(a[1] is t for a, t in zip(aufrufe, zeiten)))   # dasselbe Objekt

    def test_reihenfolge_und_ohne_bausteine(self):
        e = engine_mit(fabrik(name="A", tick=lambda b, t: Ergebnis((MqttStatus("Kanal/A", "a", "x"),))),
                       fabrik(name="B", tick=lambda b, t: Ergebnis((MqttStatus("Kanal/B", "b", "x"),))))
        self.assertEqual([s.quelle for s in e.tick(1.0).status], ["A", "B"])
        self.assertEqual(MappingEngine(EngineTabelle.aus_konfiguration(konfig())).tick(1.0), Ergebnis())

    def test_deterministisch(self):
        def zaehlend(b, t):
            return Ergebnis((MqttStatus("Kanal/Zeit", f"{t}:{len(b.aufrufe)}", "x"),))
        laeufe = []
        for _ in range(2):
            e = engine_mit(fabrik(name="Z", tick=zaehlend))
            laeufe.append([e.tick(t) for t in (0.0, 0.1, 0.2, 0.2, 10.0)])
        self.assertEqual(laeufe[0], laeufe[1])

    def test_fehler_eines_bausteins(self):
        def wirft(*a):
            raise RuntimeError("tick kaputt")
        e = engine_mit(fabrik(name="A", tick=wirft),
                       fabrik(name="B", tick=lambda b, t: Ergebnis((MqttStatus("Kanal/B", "b", "x"),))))
        r = e.tick(1.0)
        self.assertEqual(r.status, (MqttStatus("Kanal/B", "b", "B"),))
        self.assertEqual([(m.quelle, m.stufe) for m in r.meldungen], [("A", FEHLER)])
        self.assertIn("tick kaputt", r.meldungen[0].text)

    def test_befehle_aus_tick_geprueft(self):
        """Gemäss Detailkonzept 4.3 (Entscheid vom 25.11.2026) darf tick KnxBefehl liefern; sie werden geprüft."""
        ausgabe = Ergebnis((befehl("05/0/01", "1.008", "UP", "x"), befehl("0/0/0"),
                            KnxBefehl("5/0/1", "5.001", DPTBinary(1), "x")))
        r = engine_mit(fabrik(name="Zeit", tick=lambda b, t: ausgabe)).tick(2.0)
        self.assertEqual(r.befehle, (KnxBefehl("5/0/1", "1.008", DPTBinary(0), "Zeit"),))
        self.assertEqual(len(r.meldungen), 2)

    def test_fehlerhafte_ausgaben_aus_tick(self):
        for ausgabe in (None, "x", [MqttStatus("Kanal/A", "a", "x")], Ergebnis((MqttStatus("set", "a", "x"),))):
            with self.subTest(ausgabe=ausgabe):
                r = engine_mit(fabrik(name="T", tick=lambda b, t, a=ausgabe: a)).tick(1.0)
                self.assertEqual((r.befehle, r.status), ((), ()))
                self.assertEqual([m.stufe for m in r.meldungen], [FEHLER])

    def test_keine_uhr_und_keine_timer(self):
        def verboten(*a, **k):
            raise AssertionError("Uhr, Timer oder Thread verwendet")
        with mock.patch("time.time", verboten), mock.patch("time.monotonic", verboten), \
                mock.patch("time.perf_counter", verboten), mock.patch("time.sleep", verboten), \
                mock.patch("threading.Timer", verboten), mock.patch.object(threading.Thread, "start", verboten):
            zeitbasiert = fabrik(name="Zeit", topics={"Kanal/Fahren"}, tick=lambda b, t: Ergebnis((befehl(),)))
            beobachtend = fabrik(name="Beob", ga={"5/1/1"}, knx=lambda b, *a: Ergebnis((MqttStatus("Kanal/X", "x", "x"),)))
            e = engine_mit(zeitbasiert, beobachtend)
            e.mqtt_zu_knx("Kanal/Fahren", "UP", 1.0)
            e.mqtt_zu_knx("Licht/A", "ON", 1.0)
            e.knx_zu_mqtt("5/1/1", DPTArray((1,)), 1.0)
            e.tick(1.0)
            e.tabelle_ersetzen(tabelle(zeitbasiert, beobachtend))
            self.assertEqual(len(e.tick(2.0).befehle), 1)


# ------------------------------------------------------------------
# Indirekte Rückkopplung KNX → Zustand → tick → KNX (Prüfauftrag vom 25.11.2026)
# ------------------------------------------------------------------

class Speicherbaustein:
    """Beobachtet die Positions-GA, speichert den Wert und leitet daraus bei tick einen KnxBefehl ab."""

    def __init__(self, k):
        self.name, self.topics, self.beobachtete_ga = "Speicher", frozenset(), frozenset({"5/1/1"})
        self.gespeichert = None

    def bei_mqtt(self, *a):
        return Ergebnis()

    def bei_knx(self, ga, wert, zeit):
        self.gespeichert = wert                                            # 2. KNX-Status intern speichern
        return Ergebnis()

    def tick(self, zeit):
        if self.gespeichert is None:
            return Ergebnis()
        richtung = "DOWN" if self.gespeichert < 50 else "UP"               # 3. Befehl aus gespeichertem Status
        return Ergebnis((befehl("5/0/1", "1.008", richtung, "Speicher"),))


class TestIndirekteRueckkopplung(unittest.TestCase):
    """Option B (Entscheid vom 25.11.2026): Bausteine mit beobachteten GA liefern in tick keinen KnxBefehl."""

    def test_gespeicherter_knx_status_fuehrt_nicht_zu_befehl_in_tick(self):
        e = engine_mit(Speicherbaustein)
        self.assertEqual(e.tick(0.0), Ergebnis())                          # ohne KNX-Status: nichts
        r = e.knx_zu_mqtt("5/1/1", DPTArray((51,)), 1.0)                   # 1. Status über bei_knx (20 %)
        self.assertEqual(r.befehle, ())                                    # direkter Pfad: blockiert (S3)
        self.assertEqual(r.status, (MqttStatus("Kanal/Position", "20", "Position"),))   # Standardstatus bleibt
        r = e.tick(2.0)
        self.assertEqual(r.befehle, (), f"indirekter KNX→KNX-Pfad über tick: {r.befehle}")
        self.assertEqual(len(r.meldungen), 1)
        m = r.meldungen[0]
        self.assertEqual((m.stufe, m.quelle), (FEHLER, "Speicher"))
        self.assertIn("tick", m.text)
        self.assertIn("S3", m.text)

    def test_beobachtender_baustein_tick_status_und_meldungen_bleiben(self):
        ausgabe = Ergebnis((befehl(), MqttStatus("Kanal/Info", "i", "x"), Meldung(HINWEIS, "h", "x"), befehl("1/0/1", "1.001", "ON")))
        r = engine_mit(fabrik(name="Beob", ga={"5/1/1"}, tick=lambda b, t: ausgabe)).tick(1.0)
        self.assertEqual(r.befehle, ())
        self.assertEqual(r.status, (MqttStatus("Kanal/Info", "i", "Beob"),))
        self.assertEqual([m.stufe for m in r.meldungen], [FEHLER, HINWEIS, FEHLER])
        self.assertEqual(sum("S3" in m.text for m in r.meldungen), 2)

    def test_zeitbasierter_baustein_darf_befehle_liefern_und_wird_geprueft(self):
        ausgabe = Ergebnis((befehl("05/0/01", "1.008", "UP", "x"), befehl("0/0/0"), MqttStatus("Kanal/Zeit", "t", "x")))
        r = engine_mit(fabrik(name="Zeit", topics={"Kanal/Fahren"}, tick=lambda b, t: ausgabe)).tick(1.0)
        self.assertEqual(r.befehle, (KnxBefehl("5/0/1", "1.008", DPTBinary(0), "Zeit"),))   # gültig, normalisiert
        self.assertEqual(r.status, (MqttStatus("Kanal/Zeit", "t", "Zeit"),))
        self.assertEqual(len(r.meldungen), 1)                                                 # 0/0/0 verworfen
        self.assertNotIn("S3", r.meldungen[0].text)

    def test_gemischt_beide_arten_gleichzeitig(self):
        zeit = fabrik(name="Zeit", tick=lambda b, t: Ergebnis((befehl(),)))
        e = engine_mit(Speicherbaustein, zeit)
        e.knx_zu_mqtt("5/1/1", DPTArray((200,)), 0.0)
        r = e.tick(1.0)
        self.assertEqual(r.befehle, (KnxBefehl("5/0/1", "1.008", DPTBinary(1), "Zeit"),))   # nur der zeitbasierte
        self.assertEqual([m.quelle for m in r.meldungen], ["Speicher"])
        self.assertEqual(e.mqtt_zu_knx("Licht/A", "ON", 2.0).befehle[0].ga, "1/0/1")         # regulärer Weg unberührt
        self.assertEqual(e.knx_zu_mqtt("1/1/1", DPTBinary(0), 2.0).status, (MqttStatus("Licht/A", "OFF", "Licht Status"),))

    def test_bei_mqtt_eines_beobachtenden_bausteins_darf_befehle_liefern(self):
        f = fabrik(name="Umschalter", topics={"Kanal/Fahren"}, ga={"5/1/1"},
                   mqtt=lambda b, rel, text, zeit: Ergebnis((befehl("5/0/1", "1.008", "DOWN"),)))
        r = engine_mit(f).mqtt_zu_knx("Kanal/Fahren", "egal", 0.0)
        self.assertEqual(r.eintraege, (KnxBefehl("5/0/1", "1.008", DPTBinary(1), "Umschalter"),))

    def test_bei_knx_weiterhin_ohne_befehle(self):
        f = fabrik(name="Beob", topics={"Kanal/Fahren"}, ga={"5/1/1"}, knx=boese_knx)
        r = engine_mit(f).knx_zu_mqtt("5/1/1", DPTArray((0,)), 0.0)
        self.assertEqual(r.befehle, ())
        self.assertEqual(r.status, (MqttStatus("Kanal/Position", "0", "Position"), MqttStatus("Kanal/Abgeleitet", "x", "Beob")))
        self.assertEqual(sum("S3" in m.text for m in r.meldungen), 2)


# ------------------------------------------------------------------
# Nebenläufigkeit
# ------------------------------------------------------------------

class Zaehler:
    """Zustandsbehafteter Baustein mit absichtlich nicht atomarem Zählen; misst gleichzeitige Eintritte."""

    def __init__(self, k):
        self.name, self.topics, self.beobachtete_ga = "Zaehler", frozenset({"Kanal/Fahren"}), frozenset({"5/1/1"})
        self.wert = self.gleichzeitig = self.maximum = 0

    def _zaehlen(self):
        self.gleichzeitig += 1
        self.maximum = max(self.maximum, self.gleichzeitig)
        alt = self.wert
        time.sleep(0)                                                     # Thread-Wechsel provozieren
        self.wert = alt + 1
        self.gleichzeitig -= 1
        return Ergebnis()

    def bei_mqtt(self, *a):
        return self._zaehlen()

    def bei_knx(self, *a):
        return self._zaehlen()

    def tick(self, *a):
        return self._zaehlen()


class TestNebenlaeufigkeit(unittest.TestCase):
    def setUp(self):
        self._intervall = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)

    def tearDown(self):
        sys.setswitchinterval(self._intervall)

    def test_gleichzeitige_ereignisse_konsistenter_zustand(self):
        instanzen = []
        e = engine_mit(lambda k: instanzen.append(Zaehler(k)) or instanzen[-1])
        aufrufe = (lambda: e.mqtt_zu_knx("Kanal/Fahren", "UP", 0.0), lambda: e.knx_zu_mqtt("5/1/1", DPTArray((1,)), 0.0),
                   lambda: e.tick(0.0), lambda: e.mqtt_zu_knx("Licht/A", "ON", 0.0))
        fehler = []

        def arbeiten(i):
            try:
                for n in range(300):
                    aufrufe[(i + n) % len(aufrufe)]()
            except Exception as f:                                         # noqa: BLE001
                fehler.append(f)
        threads = [threading.Thread(target=arbeiten, args=(i,)) for i in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(30)
        self.assertEqual(fehler, [])
        b = instanzen[0]
        self.assertEqual(b.maximum, 1)                                     # nie gleichzeitig im Baustein
        self.assertEqual(b.wert, 6 * 300 * 3 // 4)                         # jeder Baustein-Aufruf gezählt

    def test_tabellenwechsel_waehrend_baustein_aufruf(self):
        instanzen = []

        class Wechsler(Testbaustein):
            def bei_mqtt(self, rel, text, zeit):
                if len(instanzen) == 1:                                    # nur beim ersten Aufruf
                    e.tabelle_ersetzen(tabelle(f))
                return Ergebnis((MqttStatus("Kanal/Instanz", str(instanzen.index(self)), "x"),))

        def f(k):
            instanzen.append(Wechsler(topics={"Kanal/Fahren"}))
            return instanzen[-1]
        e = engine_mit(f)
        self.assertEqual(e.mqtt_zu_knx("Kanal/Fahren", "UP", 0.0).status[0].text, "0")    # alte Instanz
        self.assertEqual(len(instanzen), 2)
        self.assertEqual(e.mqtt_zu_knx("Kanal/Fahren", "UP", 0.0).status[0].text, "1")    # neue Instanz

    def test_langsamer_baustein_blockiert_normalen_weg_nicht(self):
        betreten, freigabe = threading.Event(), threading.Event()

        def langsam(b, *a):
            betreten.set()
            freigabe.wait(10)
            return Ergebnis((MqttStatus("Kanal/Langsam", "fertig", "x"),))
        e = engine_mit(fabrik(name="Langsam", topics={"Kanal/Fahren"}, mqtt=langsam),
                       fabrik(name="Schnell", topics={"Kanal/Stufe"},
                              mqtt=lambda b, *a: Ergebnis((MqttStatus("Kanal/Schnell", "ok", "x"),))))
        ergebnis = []
        t = threading.Thread(target=lambda: ergebnis.append(e.mqtt_zu_knx("Kanal/Fahren", "UP", 0.0)))
        t.start()
        try:
            self.assertTrue(betreten.wait(10))
            # Während «Langsam» seine Sperre hält:
            self.assertEqual(e.mqtt_zu_knx("Licht/A", "ON", 0.0).befehle[0].ga, "1/0/1")
            self.assertEqual(e.knx_zu_mqtt("1/1/1", DPTBinary(1), 0.0).status[0].text, "ON")
            self.assertEqual(e.mqtt_zu_knx("Kanal/Stufe", "10", 0.0).status[0].text, "ok")   # anderer Baustein
            self.assertTrue(t.is_alive() and not ergebnis)
        finally:
            freigabe.set()
            t.join(10)
        self.assertEqual(ergebnis[0].status[0].text, "fertig")


if __name__ == "__main__":
    unittest.main()

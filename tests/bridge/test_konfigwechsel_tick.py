"""
Tests für Konfigurationswechsel und Tick im Vermittler, Etappe AP7.4e-3 (Fälle 1–27 des Auftrags), offline.

Echt: MappingEngine, AktiveKonfiguration (AP7.3, in einem temporären Ordner), Sendewerk, Diagnose, Vermittler.
Lokale Fakes (P11): asyncio-Schleife in eigenem Thread als KNX-Schleife, FakeKnx (reicht annehmen an das
Sendewerk weiter, sendet nicht), FakeMqtt (zeichnet abos_setzen und status_melden auf), Testbausteine,
einspeisbare Uhr und Schlaffunktion für den Tick. Keine Netzwerkverbindungen.
"""

import asyncio
import hashlib
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import _pfad
from xknx.dpt import DPTBinary

from bridge import vermittler as vm
from bridge.aktive_konfig import AktiveKonfiguration
from bridge.diagnose import Diagnose
from bridge.engine import FEHLER, HINWEIS, EngineTabelle, Ergebnis, KnxBefehl, MappingEngine, Meldung, MqttStatus
from bridge.mqtt_kanal import MqttEingang
from bridge.sendewerk import Sendewerk
from bridge.vermittler import TEXT_UNVOLLSTAENDIG, Vermittler, naechster_tick, sendewerk_melder
from common import import_export as ie
from common import mapping, topics

TEAM, BASIS = 3, "Testbasis"


# ------------------------------------------------------------------
# Lokale Hilfen und Fakes
# ------------------------------------------------------------------

def z(bezeichnung, topic, ga, dpt_nr="1.001", richtung="mqtt_zu_knx"):
    return mapping.Zuordnung(bezeichnung=bezeichnung, topic=topic, gruppenadresse=ga, dpt=dpt_nr, richtung=richtung)


KONFIG_A = (z("Licht A", "A/Licht", "1/0/1"), z("Status A", "A/Licht", "1/1/1", richtung="knx_zu_mqtt"))
KONFIG_B = (z("Licht A neu", "A/Licht", "1/0/3"), z("Licht B", "B/Licht", "1/0/2"))


def konfig(name, zuordnungen):
    return mapping.MappingKonfiguration(name=name, team=TEAM, zuordnungen=list(zuordnungen))


def tabelle(zuordnungen, fabriken=()):
    return EngineTabelle.aus_konfiguration(konfig("Tabelle", zuordnungen), fabriken)


class Uhr:
    def __init__(self, t=100.0):
        self.t = t

    def __call__(self):
        return self.t


class Schleife:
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

    def beenden(self):
        if not self.loop.is_closed():
            async def aufraeumen():
                for t in asyncio.all_tasks(self.loop) - {asyncio.current_task()}:
                    t.cancel()
            asyncio.run_coroutine_threadsafe(aufraeumen(), self.loop).result(5)
            self.loop.call_soon_threadsafe(self.loop.stop)
            self.thread.join(5)
            self.loop.close()


class FakeKnx:
    def __init__(self, loop, werk):
        self.loop, self.werk = loop, werk
        self.angenommen, self.geweckt = [], 0
        self.verbunden, self.versuche, self.verbindungen = True, 1, 1

    def annehmen(self, befehl, angenommen=None, tabelle=None):
        assert asyncio.get_running_loop() is self.loop
        self.angenommen.append((befehl, angenommen, tabelle))
        return self.werk.annehmen(befehl, angenommen=angenommen, tabelle=tabelle)

    def wecken(self):
        assert asyncio.get_running_loop() is self.loop
        self.geweckt += 1


class FakeMqtt:
    """
    Bildet den öffentlichen Vertrag von MqttKanal nach: abos (übernommener Stand, frozenset) und
    abos_setzen(soll) → (sorted(neu − alt), sorted(alt − neu)), Fehler als Ausnahme.
    Für Prüfungen eines vertragswidrigen Kanals: abweichung (Anzahl Aufrufe, die nach normaler Rückkehr einen
    vom Soll abweichenden Stand übernehmen) und falsche_rueckgabe (Anzahl Aufrufe mit vertragswidrigem
    Rückgabewert bei korrekt übernommenem Stand).
    """

    def __init__(self):
        self._stand = frozenset()
        self.aufrufe, self.status = [], []   # aufrufe: übernommene Stände nach Rückkehr ohne Ausnahme
        self.abo_fehler = 0                  # so viele abos_setzen-Aufrufe schlagen mit Ausnahme fehl
        self.abweichung = 0
        self.falsche_rueckgabe = 0
        self.beobachter = None
        self.zaehler = {"empfangen": 0}

    @property
    def abos(self):
        return self._stand

    def abos_setzen(self, relative_topics):
        if self.beobachter:
            self.beobachter()
        neu, alt = frozenset(relative_topics), self._stand
        if self.abo_fehler > 0:
            self.abo_fehler -= 1
            raise OSError("simuliert: Abonnieren fehlgeschlagen")
        if self.abweichung > 0:                                                    # ein Topic fehlt danach
            self.abweichung -= 1
            neu = frozenset(sorted(neu)[:-1])
        self._stand = neu
        self.aufrufe.append(neu)
        if self.falsche_rueckgabe > 0:
            self.falsche_rueckgabe -= 1
            return [], []                                                          # passt nicht zum Unterschied
        return sorted(neu - alt), sorted(alt - neu)

    def status_melden(self, status):
        self.status.append(status)
        return True


class Pruefstand:
    """Live-Engine und Bereitstellung starten mit Konfiguration A (gespeichert über AktiveKonfiguration)."""

    def __init__(self, test, start_tabelle=None, uhr=None, schlafen=asyncio.sleep, anschliessen=True):
        self.test = test
        tmp = tempfile.TemporaryDirectory(prefix="ap74e3_")
        test.addCleanup(tmp.cleanup)
        self.ordner = Path(tmp.name)
        self.pfad = self.ordner / "aktive_konfiguration.json"
        self.uhr = uhr or Uhr()
        self.schleife = Schleife(test)
        self.diagnose = Diagnose(uhr=self.uhr)
        if start_tabelle is None:
            self.bereitstellung = MappingEngine(tabelle(()))
            self.ak = AktiveKonfiguration(self.pfad, TEAM, self.bereitstellung)
            assert self.ak.uebernehmen(self.datei("Konfiguration A", KONFIG_A)).ok
        else:
            self.bereitstellung = MappingEngine(start_tabelle)
            self.ak = AktiveKonfiguration(self.pfad, TEAM, self.bereitstellung)
        self.engine = MappingEngine(self.bereitstellung.tabelle)
        self.werk = Sendewerk(20, 100, 2.0, self.uhr, verbunden=True, tabelle=self.engine.tabelle,
                              melden=sendewerk_melder(self.diagnose))
        self.v = Vermittler(self.engine, self.werk, self.diagnose, uhr=self.uhr, schlafen=schlafen)
        self.knx = FakeKnx(self.schleife.loop, self.werk)
        self.mqtt = FakeMqtt()
        if anschliessen:
            self.v.anschliessen(self.knx, self.mqtt)
        self.v.konfiguration_anbinden(self.ak, self.bereitstellung)
        test.addCleanup(self.v.stoppen)

    def datei(self, name, zuordnungen, dateiname=None):
        pfad = self.ordner / (dateiname or f"{name.replace(' ', '_')}.json")
        ie.exportiere_datei(konfig(name, zuordnungen), pfad)
        return pfad

    def ungueltige_datei(self):
        daten = ie.exportiere(konfig("Kaputt", KONFIG_B))
        daten["zuordnungen"][0]["gruppenadresse"] = "1/9/1"               # Mittelgruppe > 7
        pfad = self.ordner / "kaputt.json"
        pfad.write_text(json.dumps(daten), encoding="utf-8")
        return pfad

    def gespeichert(self):
        return hashlib.sha256(self.pfad.read_bytes()).hexdigest()

    def wechseln(self, pfad):
        return self.v.konfiguration_uebernehmen(pfad).result(10)

    def eingang(self, rel, payload, angenommen):
        e = MqttEingang(topic=topics.set_topic(TEAM, rel, BASIS), rel=rel, payload=payload,
                        rohdaten=payload.encode(), retain=False, qos=1, angenommen=angenommen)
        self.schleife.aufrufen(self.v.mqtt_eingang, e)

    def texte(self, stufe=None):
        return [e.text for e in self.diagnose.abbild().protokoll if stufe is None or e.stufe == stufe]

    def unveraendert(self, vorher_hash, vorher_tabelle):
        self.test.assertEqual(self.gespeichert(), vorher_hash)                     # alte Datei erhalten
        self.test.assertIs(self.engine.tabelle, vorher_tabelle)                     # alte Konfiguration aktiv
        self.test.assertIs(self.werk.tabelle, vorher_tabelle)
        self.test.assertIs(self.bereitstellung.tabelle, vorher_tabelle)
        self.test.assertEqual(self.mqtt.aufrufe, [])
        self.test.assertEqual(self.ak.aktiv.name, "Konfiguration A")


# ------------------------------------------------------------------
# Konfigurationswechsel
# ------------------------------------------------------------------

class TestWechsel(unittest.TestCase):
    def test_1_bis_3_erfolgreicher_wechsel(self):
        p = Pruefstand(self)
        alt = p.engine.tabelle
        e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertEqual((e.ok, e.aktiv, e.gespeichert, e.abos_vollstaendig, e.fehler), (True, True, True, True, ()))
        self.assertIsNot(p.engine.tabelle, alt)
        self.assertIs(p.werk.tabelle, p.engine.tabelle)                             # 2. gleiche Referenz
        self.assertIs(p.bereitstellung.tabelle, p.engine.tabelle)
        self.assertEqual(p.mqtt.aufrufe, [frozenset({"A/Licht", "B/Licht"})])         # 3. neue sendende Topics
        self.assertEqual(p.knx.geweckt, 1)
        self.assertEqual(p.ak.aktiv.name, "Konfiguration B")
        self.assertEqual(p.v.zaehler["konfigwechsel"], 1)
        self.assertTrue(any("Konfiguration «Konfiguration B» aktiv (2 sendende Topics)" in t for t in p.texte()))
        with self.assertRaises(AttributeError):
            e.ok = False                                                            # unveränderlich

    def test_4_nicht_angeschlossen(self):
        p = Pruefstand(self, anschliessen=False)
        vorher = (p.gespeichert(), p.engine.tabelle)
        with mock.patch.object(p.ak, "uebernehmen", wraps=p.ak.uebernehmen) as spion:
            e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertEqual((e.ok, e.gespeichert), (False, False))
        self.assertIn("Der Vermittler ist nicht angeschlossen.", e.fehler)
        spion.assert_not_called()                                                   # vor dem Speichern
        p.unveraendert(*vorher)
        self.assertTrue(any("bleibt aktiv und gespeichert" in t for t in p.texte(FEHLER)))

    def test_4_nicht_angebunden(self):
        engine = MappingEngine(tabelle(KONFIG_A))
        v = Vermittler(engine, Sendewerk(20, 100, 2.0, Uhr(), tabelle=engine.tabelle), Diagnose())
        e = v.konfiguration_uebernehmen("x.json").result(1)
        self.assertEqual((e.ok, e.fehler), (False, ("Die Konfiguration ist nicht angebunden.",)))

    def test_5_gestoppt(self):
        p = Pruefstand(self)
        vorher = (p.gespeichert(), p.engine.tabelle)
        p.v.stoppen()
        with mock.patch.object(p.ak, "uebernehmen") as spion:
            e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertFalse(e.ok)
        self.assertIn("gestoppt", e.fehler[0])
        spion.assert_not_called()
        p.unveraendert(*vorher)

    def test_5_knx_schleife_beendet(self):
        p = Pruefstand(self)
        vorher = (p.gespeichert(), p.engine.tabelle)
        p.schleife.beenden()
        e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertIn("Die KNX-Schleife läuft nicht.", e.fehler)
        self.assertEqual(p.gespeichert(), vorher[0])
        self.assertIs(p.engine.tabelle, vorher[1])

    def test_6_sendewerk_beendet(self):
        p = Pruefstand(self)
        vorher = (p.gespeichert(), p.engine.tabelle)
        p.schleife.aufrufen(p.werk.beenden)
        e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertIn("Das Sendewerk ist beendet.", e.fehler)
        p.unveraendert(*vorher)

    def test_7_mqtt_kanal_ohne_abos_setzen(self):
        p = Pruefstand(self, anschliessen=False)
        vorher = (p.gespeichert(), p.engine.tabelle)
        p.v.anschliessen(p.knx, SimpleNamespace(status_melden=lambda s: True, zaehler={}))
        e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertIn("Der MQTT-Kanal kann keine Abos setzen.", e.fehler)
        self.assertEqual(p.gespeichert(), vorher[0])
        self.assertIs(p.engine.tabelle, vorher[1])

    def test_8_neue_tabelle_ungueltig(self):
        p = Pruefstand(self)
        vorher = (p.gespeichert(), p.engine.tabelle)
        e = p.wechseln(p.ungueltige_datei())
        self.assertEqual((e.ok, e.gespeichert, e.aktiv), (False, False, False))
        self.assertTrue(any("1/9/1" in f or "Mittelgruppe" in f for f in e.fehler))
        self.assertIsNotNone(e.uebernahme)
        p.unveraendert(*vorher)
        self.assertEqual(p.v.zaehler["konfigwechsel_abgelehnt"], 1)

    def test_9_sendewerk_nicht_vorbereitbar(self):
        p = Pruefstand(self)
        vorher_hash = p.gespeichert()
        fremd = tabelle(KONFIG_A)
        p.schleife.aufrufen(p.werk.konfigwechsel, fremd)                             # R2 verletzt
        e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertIn("Sendewerk und Engine arbeiten nicht mit derselben Tabelle (R2).", e.fehler)
        self.assertEqual(p.gespeichert(), vorher_hash)
        self.assertEqual(p.ak.aktiv.name, "Konfiguration A")

    def test_10_mqtt_vorpruefung(self):
        p = Pruefstand(self)
        vorher = (p.gespeichert(), p.engine.tabelle)
        p.mqtt.abos_setzen = "kein Aufruf"
        e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertIn("Der MQTT-Kanal kann keine Abos setzen.", e.fehler)
        self.assertEqual(p.gespeichert(), vorher[0])
        self.assertIs(p.engine.tabelle, vorher[1])

    def test_11_fehler_nach_dem_speichern(self):
        p = Pruefstand(self)
        alt, vorher_hash = p.engine.tabelle, p.gespeichert()
        with mock.patch.object(p.werk, "konfigwechsel", side_effect=RuntimeError("Sendewerk kaputt")):
            e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertEqual((e.ok, e.aktiv, e.gespeichert), (False, False, True))
        self.assertEqual(e.fehler[0], TEXT_UNVOLLSTAENDIG)
        self.assertNotEqual(p.gespeichert(), vorher_hash)                           # neue Datei gespeichert
        self.assertIs(p.engine.tabelle, alt)                                        # Engine zurückgeschaltet
        fehler = p.texte(FEHLER)
        self.assertTrue(any(t.startswith(TEXT_UNVOLLSTAENDIG) and "Sendewerk kaputt" in t for t in fehler))
        self.assertFalse(any("bleibt aktiv und gespeichert" in t for t in fehler))  # keine falsche Behauptung
        self.assertEqual(p.v.zaehler["konfigwechsel_unvollstaendig"], 1)

    def test_11_gestoppt_waehrend_der_uebernahme(self):
        p = Pruefstand(self)
        echt = p.ak.uebernehmen

        def uebernehmen_und_stoppen(datei):
            ergebnis = echt(datei)
            p.v.stoppen()
            return ergebnis
        with mock.patch.object(p.ak, "uebernehmen", side_effect=uebernehmen_und_stoppen):
            e = p.v.konfiguration_uebernehmen(p.datei("Konfiguration B", KONFIG_B)).result(10)
        self.assertEqual((e.gespeichert, e.aktiv, e.fehler[0]), (True, False, TEXT_UNVOLLSTAENDIG))
        # gespeichert, nicht aktiv (AP7.4f-4a, M2: «aktiv» nennt die laufende Konfiguration A)
        self.assertEqual((p.ak.gespeichert.name, p.ak.aktiv.name), ("Konfiguration B", "Konfiguration A"))
        self.assertEqual(p.engine.tabelle.sendende_topics, frozenset({"A/Licht"}))

    def test_12_nachricht_vor_dem_wechsel_verworfen(self):
        p = Pruefstand(self)                                                        # Uhr steht bei 100,0
        p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        p.eingang("A/Licht", "ON", 99.5)                                            # vorher empfangen
        p.eingang("A/Licht", "ON", 100.0)                                           # gleich: ebenfalls verworfen
        self.assertEqual(p.knx.angenommen, [])
        self.assertEqual(p.v.zaehler["verworfen_vor_wechsel"], 2)
        self.assertIn("Nachricht verworfen: vor dem Konfigurationswechsel empfangen.", p.texte(HINWEIS))
        p.eingang("A/Licht", "ON", 100.5)                                           # danach: neue Konfiguration
        ((befehl, _, tab),) = p.knx.angenommen
        self.assertEqual(befehl.ga, "1/0/3")
        self.assertIs(tab, p.engine.tabelle)

    def test_13_alte_tabellenreferenzen_verworfen(self):
        p = Pruefstand(self)
        alt = p.engine.tabelle
        p.eingang("A/Licht", "ON", 99.0)                                            # wartet im Sendewerk
        self.assertEqual(p.werk.zaehler["wartend"], 1)
        p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertEqual((p.werk.zaehler["wartend"], p.werk.zaehler["verworfen_konfigwechsel"]), (0, 1))
        befehl = KnxBefehl("1/0/1", "1.001", DPTBinary(1), "spät")
        self.assertFalse(p.schleife.aufrufen(lambda: p.werk.annehmen(befehl, angenommen=101.0, tabelle=alt)))
        self.assertEqual(p.werk.zaehler["verworfen_konfigwechsel"], 2)              # Prüfung im Sendewerk

    def test_14_kein_zwischenzustand(self):
        beobachtet = []
        p = None

        class BeobachtendeEngine(MappingEngine):
            def mqtt_zu_knx(self, rel, text, zeit):
                beobachtet.append(("mqtt", self.tabelle is p.werk.tabelle))
                return super().mqtt_zu_knx(rel, text, zeit)

            def knx_zu_mqtt(self, ga, nutzdaten, zeit):
                beobachtet.append(("knx", self.tabelle is p.werk.tabelle))
                return super().knx_zu_mqtt(ga, nutzdaten, zeit)
        p = Pruefstand(self)
        p.engine.__class__ = BeobachtendeEngine
        p.mqtt.beobachter = lambda: beobachtet.append(("abos", p.engine.tabelle is p.werk.tabelle))
        stopp = threading.Event()
        uhr_echt = [200.0]

        def flut():
            while not stopp.is_set():
                uhr_echt[0] += 1
                e = MqttEingang(topic="t", rel="A/Licht", payload="ON", rohdaten=b"ON", retain=False, qos=1,
                                angenommen=uhr_echt[0])
                p.schleife.loop.call_soon_threadsafe(p.v.mqtt_eingang, e)
                k = SimpleNamespace(art="empfangen", zeit=0.0, richtung="eingehend", ga="1/1/1", dienst="write",
                                    nutzdaten=DPTBinary(1), quelle="1.1.5", nr=None, befehl=None, text="")
                p.schleife.loop.call_soon_threadsafe(p.v.knx_ereignis, k)
                time.sleep(0.0005)
        t = threading.Thread(target=flut)
        t.start()
        try:
            for i in range(4):
                daten = KONFIG_B if i % 2 == 0 else KONFIG_A
                e = p.wechseln(p.datei(f"Konfiguration {i}", daten))
                self.assertTrue(e.ok)
        finally:
            stopp.set()
            t.join(5)
        p.schleife.aufrufen(lambda: None)
        self.assertGreater(len(beobachtet), 10)
        self.assertEqual([b for b in beobachtet if not b[1]], [])                   # nie verschiedene Tabellen
        self.assertEqual(len([b for b in beobachtet if b[0] == "abos"]), 4)
        self.assertTrue(all(tab is not None for _, _, tab in p.knx.angenommen))
        self.assertTrue(p.werk.bilanz_ok())
        self.assertEqual(p.schleife.fehler, [])

    def test_15_bis_17_abo_fehler_und_wiederholung(self):
        p = Pruefstand(self)
        p.mqtt.abo_fehler = 2                                                       # Wechsel + erste Wartung
        e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertEqual((e.ok, e.aktiv, e.gespeichert, e.abos_vollstaendig), (False, True, True, False))
        self.assertIs(p.werk.tabelle, p.engine.tabelle)                             # Bridge intern konsistent
        self.assertFalse(p.v.abos_vollstaendig)
        self.assertEqual(p.v.zaehler["abo_fehler"], 1)                              # 15. gezählt
        self.assertTrue(any("MQTT-Abos nicht vollständig umgestellt" in t for t in p.texte(FEHLER)))
        self.assertFalse(any("aktiv (" in t for t in p.texte(HINWEIS)))           # kein Erfolg gemeldet
        p.schleife.aufrufen(p.v.wartung)                                            # 16. Wiederholung, scheitert
        self.assertEqual((p.v.zaehler["abo_fehler"], p.mqtt.aufrufe), (2, []))
        p.schleife.aufrufen(p.v.wartung)                                            # 17. Wiederholung gelingt
        self.assertTrue(p.v.abos_vollstaendig)
        self.assertEqual(p.mqtt.aufrufe, [frozenset({"A/Licht", "B/Licht"})])
        self.assertEqual(p.v.zaehler["abo_wiederholt"], 1)
        self.assertIn("MQTT-Abos nachträglich vollständig gesetzt.", p.texte(HINWEIS))
        p.schleife.aufrufen(p.v.wartung)                                            # danach keine weiteren Versuche
        self.assertEqual(len(p.mqtt.aufrufe), 1)

    def test_wechsel_nacheinander_im_einen_worker(self):
        p = Pruefstand(self)
        threads = []
        echt = p.ak.uebernehmen
        laufend = []

        def uebernehmen(datei):
            laufend.append(1)
            self.assertEqual(len(laufend), 1)                                       # nie zwei gleichzeitig
            threads.append(threading.current_thread().name)
            time.sleep(0.02)
            try:
                return echt(datei)
            finally:
                laufend.pop()
        with mock.patch.object(p.ak, "uebernehmen", side_effect=uebernehmen):
            futures = [p.v.konfiguration_uebernehmen(p.datei(f"K{i}", KONFIG_B if i % 2 else KONFIG_A))
                       for i in range(3)]
            ergebnisse = [f.result(10) for f in futures]
        self.assertTrue(all(e.ok for e in ergebnisse))
        self.assertEqual(len(set(threads)), 1)
        self.assertTrue(threads[0].startswith("konfig-wechsel"))
        self.assertEqual(p.ak.aktiv.name, "K2")

    def test_anbinden_pruefungen(self):
        engine = MappingEngine(tabelle(KONFIG_A))
        v = Vermittler(engine, Sendewerk(20, 100, 2.0, Uhr(), tabelle=engine.tabelle), Diagnose())
        with self.assertRaises(TypeError):
            v.konfiguration_anbinden(object(), MappingEngine(engine.tabelle))
        with self.assertRaises(ValueError):
            v.konfiguration_anbinden(SimpleNamespace(uebernehmen=print), engine)       # nicht getrennt (P1)
        with self.assertRaises(ValueError):
            v.konfiguration_anbinden(SimpleNamespace(uebernehmen=print), MappingEngine(tabelle(KONFIG_A)))
        v.konfiguration_anbinden(SimpleNamespace(uebernehmen=print), MappingEngine(engine.tabelle))
        with self.assertRaises(RuntimeError):
            v.konfiguration_anbinden(SimpleNamespace(uebernehmen=print), MappingEngine(engine.tabelle))
        v.stoppen()


# ------------------------------------------------------------------
# Tick
# ------------------------------------------------------------------

class TickBaustein:
    """Baustein ohne beobachtete GA: liefert im Tick Befehl, Status und Meldung."""

    def __init__(self, name="Zeit", topic="A/Licht", beobachtet=frozenset(), ausgabe=None, fehler=False,
                 aufzeichnung=None):
        self.name, self.topics, self.beobachtete_ga = name, frozenset(), frozenset(beobachtet)
        self.ausgabe, self.fehler, self.aufzeichnung = ausgabe, fehler, aufzeichnung if aufzeichnung is not None else []

    def bei_mqtt(self, rel, text, zeit):
        return Ergebnis()

    def bei_knx(self, ga, wert, zeit):
        return Ergebnis()

    def tick(self, zeit):
        self.aufzeichnung.append(zeit)
        if self.fehler:
            raise ValueError("Baustein kaputt")
        return Ergebnis(self.ausgabe or ())


class FakeSchlaf:
    """Einspeisbare Schlaffunktion: rückt die Testuhr vor; verzoegerung[n] verlängert den n-ten Schlaf."""

    def __init__(self, uhr, stopp_nach=None, v=None):
        self.uhr, self.aufrufe, self.verzoegerung, self.stopp_nach = uhr, [], {}, stopp_nach
        self.v = v

    async def __call__(self, sekunden):
        self.aufrufe.append(sekunden)
        self.uhr.t += sekunden + self.verzoegerung.get(len(self.aufrufe), 0.0)
        if self.stopp_nach is not None and len(self.aufrufe) >= self.stopp_nach:
            self.v.stoppen()
        await asyncio.sleep(0)


def tick_pruefstand(test, bausteine, schritte=10, verzoegerung=None):
    uhr = Uhr(100.0)
    schlaf = FakeSchlaf(uhr, stopp_nach=schritte)
    fabriken = tuple((lambda b: (lambda k: b))(b) for b in bausteine)
    p = Pruefstand(test, start_tabelle=tabelle(KONFIG_A, fabriken), uhr=uhr, schlafen=schlaf)
    schlaf.v = p.v
    schlaf.verzoegerung.update(verzoegerung or {})
    return p, schlaf


def warte_bis(bedingung, timeout=5.0):
    ende = time.monotonic() + timeout
    while time.monotonic() < ende:
        if bedingung():
            return True
        time.sleep(0.005)
    return bedingung()


class TestTick(unittest.TestCase):
    def test_naechster_tick(self):
        self.assertEqual(naechster_tick(1.0, 1.0, 0.25), (1.25, 0))                 # pünktlich
        self.assertEqual(naechster_tick(1.0, 1.1, 0.25), (1.25, 0))                 # leicht verspätet
        self.assertEqual(naechster_tick(1.0, 1.6, 0.25), (1.75, 2))                 # 1,25 und 1,5 übersprungen
        self.assertEqual(naechster_tick(1.0, 0.99, 0.25), (1.25, 0))                # zu früh geweckt: nie rückwärts
        self.assertEqual(vm.TICK_S, 0.1)

    def test_18_intervall_100_ms(self):
        b = TickBaustein()
        p, schlaf = tick_pruefstand(self, [b], schritte=6)
        p.schleife.aufrufen(p.v.tick_aktualisieren)
        self.assertTrue(warte_bis(lambda: not p.v.tick_aktiv))
        self.assertEqual(len(b.aufzeichnung), 5)
        for a, c in zip(b.aufzeichnung, b.aufzeichnung[1:]):
            self.assertAlmostEqual(c - a, 0.1, places=9)
        self.assertAlmostEqual(b.aufzeichnung[0], 100.1, places=9)
        self.assertEqual(p.v.zaehler["ticks"], 5)

    def test_18_echte_zeit(self):
        b = TickBaustein()
        p = Pruefstand(self, start_tabelle=tabelle(KONFIG_A, (lambda k: b,)), uhr=time.monotonic)
        p.schleife.aufrufen(p.v.tick_aktualisieren)
        time.sleep(0.55)
        p.v.stoppen()
        self.assertTrue(warte_bis(lambda: not p.v.tick_aktiv))
        self.assertGreaterEqual(len(b.aufzeichnung), 4)
        self.assertLessEqual(len(b.aufzeichnung), 6)
        abstaende = [c - a for a, c in zip(b.aufzeichnung, b.aufzeichnung[1:])]
        self.assertTrue(all(0.08 <= x <= 0.2 for x in abstaende), abstaende)

    def test_19_kein_tick_ohne_bausteine(self):
        p = Pruefstand(self)
        p.schleife.aufrufen(p.v.tick_aktualisieren)
        self.assertFalse(p.v.tick_aktiv)
        aufgaben = p.schleife.aufrufen(lambda: len(asyncio.all_tasks(p.schleife.loop)))
        self.assertLessEqual(aufgaben, 1)                                           # nur die Testaufgabe
        self.assertEqual(p.v.zaehler["ticks"], 0)

    def test_20_21_uebersprungen_ohne_aufholserie(self):
        b = TickBaustein()
        p, schlaf = tick_pruefstand(self, [b], schritte=8, verzoegerung={3: 0.35})   # Schleife 350 ms blockiert
        p.schleife.aufrufen(p.v.tick_aktualisieren)
        self.assertTrue(warte_bis(lambda: not p.v.tick_aktiv))
        t = b.aufzeichnung
        self.assertEqual(p.v.zaehler["ticks_uebersprungen"], 3)
        abstaende = [round(c - a, 6) for a, c in zip(t, t[1:])]
        # Ticks bei 100,1 / 100,2 / 100,65 (verspätet) / 100,7 (nächster Rasterpunkt) / 100,8 / 100,9 / 101,0
        self.assertEqual(abstaende, [0.1, 0.45, 0.05, 0.1, 0.1, 0.1])                 # kein Nachholen
        self.assertEqual(len([x for x in abstaende if x < 0.1]), 1)                 # höchstens ein kurzer Abstand

    def test_22_ausgaben_verarbeitet(self):
        b = TickBaustein(ausgabe=(KnxBefehl("1/0/1", "1.001", DPTBinary(1), "Zeit"),
                                  MqttStatus("A/Licht", "ON", "Zeit"), Meldung(HINWEIS, "Zeitschaltung", "Zeit")))
        p, _ = tick_pruefstand(self, [b], schritte=2)
        p.schleife.aufrufen(p.v.tick_aktualisieren)
        self.assertTrue(warte_bis(lambda: not p.v.tick_aktiv))
        ((befehl, angenommen, tab),) = p.knx.angenommen
        self.assertEqual((befehl.ga, tab), ("1/0/1", p.engine.tabelle))
        self.assertAlmostEqual(angenommen, b.aufzeichnung[0], places=9)            # Tick-Zeit = gleiche Uhr
        self.assertEqual([s.text for s in p.mqtt.status], ["ON"])
        (m,) = [e for e in p.diagnose.abbild().protokoll if e.quelle == "Zeit"]
        self.assertEqual((m.kontext, m.gruppe), ("Tick", "tick"))

    def test_23_s3_beobachtender_baustein(self):
        b = TickBaustein(name="Beobachter", beobachtet={"1/1/1"},
                         ausgabe=(KnxBefehl("1/0/1", "1.001", DPTBinary(1), "Beobachter"),))
        p, _ = tick_pruefstand(self, [b], schritte=2)
        p.schleife.aufrufen(p.v.tick_aktualisieren)
        self.assertTrue(warte_bis(lambda: not p.v.tick_aktiv))
        self.assertEqual(p.knx.angenommen, [])
        self.assertTrue(any("S3" in t for t in p.texte(FEHLER)))

    def test_24_fehler_eines_bausteins(self):
        kaputt = TickBaustein(name="Kaputt", fehler=True)
        gut = TickBaustein(name="Gut", ausgabe=(MqttStatus("A/Licht", "ON", "Gut"),))
        p, _ = tick_pruefstand(self, [kaputt, gut], schritte=3)
        p.schleife.aufrufen(p.v.tick_aktualisieren)
        self.assertTrue(warte_bis(lambda: not p.v.tick_aktiv))
        self.assertEqual(len(gut.aufzeichnung), 2)
        self.assertEqual(len(p.mqtt.status), 2)
        self.assertTrue(any("Baustein «Kaputt»" in t for t in p.texte(FEHLER)))
        self.assertEqual(p.v.zaehler["rueckruf_fehler"], 0)                         # Engine fängt den Fehler ab

    def test_25_tick_und_wechsel_serialisiert(self):
        beobachtet = []
        p = None

        class Beobachter(TickBaustein):
            def tick(self, zeit):
                beobachtet.append(p.engine.tabelle is p.werk.tabelle)
                return super().tick(zeit)
        b = Beobachter()
        p = Pruefstand(self, start_tabelle=tabelle(KONFIG_A, (lambda k: b,)), uhr=time.monotonic)
        p.schleife.aufrufen(p.v.tick_aktualisieren)
        self.assertTrue(warte_bis(lambda: len(b.aufzeichnung) >= 2))
        e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))                        # ohne Bausteine (fabriken=())
        self.assertTrue(e.ok)
        self.assertFalse(p.v.tick_aktiv)                                            # Tick-Bedarf aktualisiert
        anzahl = len(b.aufzeichnung)
        time.sleep(0.25)
        self.assertEqual(len(b.aufzeichnung), anzahl)                              # alter Baustein nie mehr gerufen
        self.assertTrue(beobachtet and all(beobachtet))
        self.assertEqual(p.schleife.fehler, [])

    def test_tick_wird_bei_neuer_tabelle_mit_bausteinen_aktiv(self):
        p = Pruefstand(self)
        b = TickBaustein()
        p.schleife.aufrufen(p.v.tick_aktualisieren)
        self.assertFalse(p.v.tick_aktiv)
        neu = tabelle(KONFIG_A, (lambda k: b,))
        p.schleife.aufrufen(lambda: (p.engine.tabelle_ersetzen(neu), p.werk.konfigwechsel(neu),
                                     p.v.tick_aktualisieren()))
        self.assertTrue(p.v.tick_aktiv)
        p.v.stoppen()
        self.assertTrue(warte_bis(lambda: not p.v.tick_aktiv))

    def test_26_tabellenwechsel_waehrend_des_ticks(self):
        b = TickBaustein(ausgabe=(KnxBefehl("1/0/1", "1.001", DPTBinary(1), "Zeit"),))
        p, _ = tick_pruefstand(self, [b], schritte=2)
        andere = tabelle(KONFIG_A)
        echt = p.engine.tick

        def tick_mit_wechsel(zeit):
            ergebnis = echt(zeit)
            p.engine.tabelle_ersetzen(andere)
            return ergebnis
        p.engine.tick = tick_mit_wechsel
        p.schleife.aufrufen(p.v.tick_aktualisieren)
        self.assertTrue(warte_bis(lambda: not p.v.tick_aktiv))
        self.assertEqual(p.knx.angenommen, [])
        self.assertEqual(p.v.zaehler["verworfen_tabellenwechsel"], 1)
        self.assertTrue(any("Tick-Ergebnis verworfen" in t for t in p.texte(HINWEIS)))

    def test_27_stoppen(self):
        b = TickBaustein()
        p = Pruefstand(self, start_tabelle=tabelle(KONFIG_A, (lambda k: b,)), uhr=time.monotonic)
        p.schleife.aufrufen(p.v.tick_aktualisieren)
        self.assertTrue(warte_bis(lambda: len(b.aufzeichnung) >= 1))
        p.v.stoppen()                                                               # aus fremdem Thread
        self.assertTrue(warte_bis(lambda: not p.v.tick_aktiv))
        self.assertTrue(p.v.gestoppt)
        anzahl = len(b.aufzeichnung)
        time.sleep(0.25)
        self.assertEqual(len(b.aufzeichnung), anzahl)
        with mock.patch.object(p.ak, "uebernehmen") as spion:
            e = p.v.konfiguration_uebernehmen(p.datei("Konfiguration B", KONFIG_B)).result(5)
        self.assertFalse(e.ok)
        spion.assert_not_called()
        p.schleife.aufrufen(p.v.tick_aktualisieren)                                 # bleibt aus
        self.assertFalse(p.v.tick_aktiv)


# ------------------------------------------------------------------
# Korrekturen vor der Abnahme: Frist, Teilaktivierung, Abo-Status
# ------------------------------------------------------------------

class TestFrist(unittest.TestCase):
    """Ein nach Fristablauf als «nicht aktiviert» gemeldeter Wechsel wird nie nachträglich aktiv."""

    def blockieren(self, p):
        freigabe, blockiert = threading.Event(), threading.Event()

        def halten():
            blockiert.set()
            freigabe.wait(5)
        p.schleife.loop.call_soon_threadsafe(halten)
        self.assertTrue(blockiert.wait(5))
        return freigabe

    def test_frist_vor_beginn_der_aktivierung(self):
        p = Pruefstand(self)
        alt = p.engine.tabelle
        freigabe = self.blockieren(p)                                               # Schleife beschäftigt
        with mock.patch.object(vm, "WECHSEL_FRIST_S", 0.01):
            e = p.v.konfiguration_uebernehmen(p.datei("Konfiguration B", KONFIG_B)).result(5)   # 1. und 2.
        self.assertEqual((e.ok, e.aktiv, e.gespeichert), (False, False, True))
        self.assertEqual(e.fehler[0], TEXT_UNVOLLSTAENDIG)
        self.assertIn("wird nicht aktiviert", e.fehler[1])
        freigabe.set()                                                              # 3. alter Auftrag läuft jetzt
        p.schleife.aufrufen(lambda: None)
        self.assertIs(p.engine.tabelle, alt)                                        # 4. nicht nachträglich aktiv
        self.assertIs(p.werk.tabelle, alt)
        self.assertEqual(p.mqtt.aufrufe, [])
        self.assertEqual((p.v.zaehler["konfigwechsel"], p.v.zaehler["konfigwechsel_verfallen"]), (0, 1))
        self.assertTrue(any("Verspäteter Wechselauftrag verworfen" in t for t in p.texte(HINWEIS)))
        self.assertEqual(e.aktiv, p.engine.tabelle is not alt)                      # Ergebnis = tatsächlicher Zustand

    def test_frist_nach_beginn_der_aktivierung(self):
        p = Pruefstand(self)
        alt = p.engine.tabelle
        echt_konfigwechsel = p.werk.konfigwechsel
        echt_cancel = vm.concurrent.futures.Future.cancel
        abbrueche, versucht = [], threading.Event()

        def cancel(selbst):
            ergebnis = echt_cancel(selbst)
            abbrueche.append(ergebnis)
            versucht.set()
            return ergebnis

        def langsam(tabelle_):
            self.assertTrue(versucht.wait(5))                                       # erst nach Fristablauf weiter
            return echt_konfigwechsel(tabelle_)
        with mock.patch.object(vm, "WECHSEL_FRIST_S", 0.01), \
                mock.patch.object(p.werk, "konfigwechsel", side_effect=langsam), \
                mock.patch.object(vm.concurrent.futures.Future, "cancel", cancel):
            e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertEqual(abbrueche, [False])                                        # Abbruch war nicht mehr möglich
        self.assertEqual((e.ok, e.aktiv), (True, True))                             # Worker wartete das Ergebnis ab
        self.assertIsNot(p.engine.tabelle, alt)
        self.assertIs(p.werk.tabelle, p.engine.tabelle)
        self.assertEqual(p.v.zaehler["konfigwechsel_verfallen"], 0)

    def test_weitere_wechsel_nach_einer_frist(self):
        p = Pruefstand(self)
        freigabe = self.blockieren(p)
        with mock.patch.object(vm, "WECHSEL_FRIST_S", 0.01):
            e1 = p.v.konfiguration_uebernehmen(p.datei("Konfiguration B", KONFIG_B)).result(5)
        freigabe.set()
        e2 = p.wechseln(p.datei("Konfiguration C", KONFIG_B[1:]))
        e3 = p.wechseln(p.datei("Konfiguration D", KONFIG_A))
        self.assertEqual([(e.ok, e.aktiv) for e in (e1, e2, e3)], [(False, False), (True, True), (True, True)])
        self.assertEqual(p.ak.aktiv.name, "Konfiguration D")
        self.assertIs(p.engine.tabelle, p.bereitstellung.tabelle)
        self.assertIs(p.werk.tabelle, p.engine.tabelle)
        self.assertEqual(p.mqtt.aufrufe, [frozenset({"B/Licht"}), frozenset({"A/Licht"})])
        self.assertEqual(p.v.zaehler["konfigwechsel_verfallen"], 1)

    def test_ergebnisse_nie_widerspruechlich(self):
        p = Pruefstand(self)
        ergebnisse = []
        for i, frist in enumerate((0.01, 10, 0.01, 10)):
            freigabe = self.blockieren(p) if frist < 1 else None
            with mock.patch.object(vm, "WECHSEL_FRIST_S", frist):
                vorher = p.engine.tabelle
                e = p.v.konfiguration_uebernehmen(p.datei(f"K{i}", KONFIG_B if i % 2 else KONFIG_A)).result(5)
            if freigabe:
                freigabe.set()
            p.schleife.aufrufen(lambda: None)
            ergebnisse.append(e)
            self.assertIsInstance(e, vm.Wechselergebnis)
            self.assertEqual(e.aktiv, p.engine.tabelle is not vorher)               # Ergebnis = Zustand
            self.assertFalse(e.ok and not e.aktiv)
            self.assertTrue(e.gespeichert)
        self.assertEqual([e.aktiv for e in ergebnisse], [False, True, False, True])


class TestTeilaktivierung(unittest.TestCase):
    def test_diagnosefehler_aendert_den_status_nicht(self):
        p = Pruefstand(self)
        alt = p.engine.tabelle
        with mock.patch.object(p.diagnose, "eintragen", side_effect=RuntimeError("Diagnose kaputt")):
            e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertEqual((e.ok, e.aktiv, e.abos_vollstaendig, e.tick_korrekt, e.fehler), (True, True, True, True, ()))
        self.assertIsNot(p.engine.tabelle, alt)
        self.assertIs(p.werk.tabelle, p.engine.tabelle)
        self.assertEqual(p.v.zaehler["konfigwechsel_unvollstaendig"], 0)

    def test_tick_umstellung_wirft(self):
        b = TickBaustein()
        p = Pruefstand(self, start_tabelle=tabelle(KONFIG_A, (lambda k: b,)), uhr=time.monotonic)
        p.schleife.aufrufen(p.v.tick_aktualisieren)
        self.assertTrue(p.v.tick_aktiv)
        with mock.patch.object(p.v, "tick_aktualisieren", side_effect=RuntimeError("Tick kaputt")):
            e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))                     # neue Tabelle ohne Bausteine
            self.assertEqual((e.ok, e.aktiv, e.gespeichert, e.abos_vollstaendig, e.tick_korrekt),
                             (False, True, True, True, False))
            self.assertTrue(any("Tick nicht umgestellt (RuntimeError: Tick kaputt)" in f for f in e.fehler))
            self.assertIs(p.werk.tabelle, p.engine.tabelle)                         # neue Tabelle aktiv
            self.assertFalse(p.v.tick_korrekt)                                      # alter Tick läuft noch
            self.assertFalse(p.v.vollstaendig_aktiv)
            self.assertEqual(p.v.zaehler["tick_fehler"], 1)
            self.assertTrue(any("aktiv, aber nicht vollständig" in t for t in p.texte(FEHLER)))
            self.assertFalse(any("Konfiguration «Konfiguration B» aktiv (" in t for t in p.texte(HINWEIS)))
            p.schleife.aufrufen(p.v.wartung)                                        # Korrektur scheitert erneut
            self.assertFalse(p.v.vollstaendig_aktiv)                                # nicht fälschlich vollständig
        p.schleife.aufrufen(p.v.wartung)                                            # Korrektur gelingt
        self.assertTrue(warte_bis(lambda: not p.v.tick_aktiv))
        self.assertTrue(p.v.tick_korrekt)
        self.assertTrue(p.v.vollstaendig_aktiv)

    def test_wecken_wirft(self):
        p = Pruefstand(self)
        p.knx.wecken = mock.Mock(side_effect=RuntimeError("Wecken kaputt"))
        e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertEqual((e.ok, e.aktiv, e.abos_vollstaendig), (False, True, True))
        self.assertTrue(any("KNX-Kanal nicht geweckt" in f for f in e.fehler))
        self.assertIs(p.werk.tabelle, p.engine.tabelle)

    def test_unerwarteter_fehler_nach_der_umschaltung_bleibt_aktiv(self):
        p = Pruefstand(self)
        with mock.patch.object(p.v, "_abos_setzen", side_effect=RuntimeError("unvorhergesehen")):
            e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertEqual((e.ok, e.aktiv, e.gespeichert), (False, True, True))     # nicht «nicht aktiv»
        self.assertIs(p.werk.tabelle, p.engine.tabelle)
        self.assertEqual(p.engine.tabelle.sendende_topics, frozenset({"A/Licht", "B/Licht"}))


class TestAboStatus(unittest.TestCase):
    def test_abo_fehler_und_wiederholung_getrennt_diagnostiziert(self):
        p = Pruefstand(self)
        p.mqtt.abo_fehler = 1
        e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertEqual((e.ok, e.aktiv, e.abos_vollstaendig, e.tick_korrekt), (False, True, False, True))
        self.assertIs(p.werk.tabelle, p.engine.tabelle)                             # Tabellen bleiben aktiv
        self.assertEqual(p.v._abo_soll, frozenset({"A/Licht", "B/Licht"}))          # Sollstand erhalten
        self.assertFalse(p.v.abos_vollstaendig)
        p.schleife.aufrufen(p.v.wartung)
        self.assertTrue(p.v.abos_vollstaendig)
        self.assertEqual(p.mqtt.aufrufe, [frozenset({"A/Licht", "B/Licht"})])
        protokoll = p.diagnose.abbild().protokoll
        fehler = [x for x in protokoll if "MQTT-Abos nicht vollständig umgestellt" in x.text]
        erfolg = [x for x in protokoll if x.text == "MQTT-Abos nachträglich vollständig gesetzt."]
        self.assertEqual((len(fehler), len(erfolg)), (1, 1))                        # beide einzeln sichtbar
        self.assertNotEqual(fehler[0].gruppe, erfolg[0].gruppe)
        self.assertFalse(any(x.zusammenfassung for x in protokoll))

    def test_abweichung_trotz_rueckkehr_ohne_ausnahme(self):
        p = Pruefstand(self)
        p.mqtt.abweichung = 1                                                       # «B/Licht» fehlt danach
        e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertEqual(p.mqtt.abos, frozenset({"A/Licht"}))                       # Kanal kehrte normal zurück
        self.assertEqual((e.ok, e.aktiv, e.abos_vollstaendig), (False, True, False))
        self.assertFalse(p.v.abos_vollstaendig)
        self.assertEqual(p.v._abo_soll, frozenset({"A/Licht", "B/Licht"}))          # vollständiger Sollstand
        self.assertIs(p.werk.tabelle, p.engine.tabelle)                             # Engine/Sendewerk neu
        self.assertEqual(p.engine.tabelle.sendende_topics, frozenset({"A/Licht", "B/Licht"}))
        self.assertEqual(p.v.zaehler["abo_fehler"], 1)
        (fehler,) = [x for x in p.diagnose.abbild().protokoll if "MQTT-Abos nicht vollständig umgestellt" in x.text]
        self.assertIn("1 fehlend: B/Licht, 0 zusätzlich", fehler.text)
        p.schleife.aufrufen(p.v.wartung)                                            # Wiederholung gelingt
        self.assertTrue(p.v.abos_vollstaendig)
        self.assertEqual(p.mqtt.abos, frozenset({"A/Licht", "B/Licht"}))
        self.assertEqual(p.v.zaehler["abo_wiederholt"], 1)
        protokoll = p.diagnose.abbild().protokoll
        erfolg = [x for x in protokoll if x.text == "MQTT-Abos nachträglich vollständig gesetzt."]
        self.assertEqual(len(erfolg), 1)
        self.assertNotEqual(erfolg[0].gruppe, fehler.gruppe)
        self.assertEqual((erfolg[0].stufe, fehler.stufe), (HINWEIS, FEHLER))

    def test_abweichung_bleibt_bis_zur_vollstaendigen_wiederholung(self):
        p = Pruefstand(self)
        p.mqtt.abweichung = 2                                                       # Wechsel und erste Wartung
        p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        p.schleife.aufrufen(p.v.wartung)
        self.assertFalse(p.v.abos_vollstaendig)                                     # Teilerfolg zählt nicht
        self.assertEqual(p.v._abo_soll, frozenset({"A/Licht", "B/Licht"}))
        self.assertEqual((p.v.zaehler["abo_fehler"], p.v.zaehler["abo_wiederholt"]), (2, 0))
        p.schleife.aufrufen(p.v.wartung)
        self.assertTrue(p.v.abos_vollstaendig)
        self.assertEqual(p.v.zaehler["abo_wiederholt"], 1)

    def test_rueckgabe_passt_nicht_zum_unterschied(self):
        p = Pruefstand(self)
        p.mqtt.falsche_rueckgabe = 1                                                # Stand korrekt, Rückgabe nicht
        e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertEqual(p.mqtt.abos, frozenset({"A/Licht", "B/Licht"}))
        self.assertEqual((e.aktiv, e.abos_vollstaendig), (True, False))
        self.assertTrue(any("Rückgabewert von abos_setzen entspricht nicht" in t for t in p.texte(FEHLER)))
        p.schleife.aufrufen(p.v.wartung)                                            # vertragsgemässe Wiederholung
        self.assertTrue(p.v.abos_vollstaendig)

    def rueckgabe_ersetzen(self, p, ersatz):
        """Kanal übernimmt den Stand vertragsgemäss, liefert beim ersten Aufruf aber den Rückgabewert ersatz."""
        echt = p.mqtt.abos_setzen
        aufrufe = []

        def abos_setzen(t):
            ergebnis = echt(t)
            aufrufe.append(1)
            return ersatz if len(aufrufe) == 1 else ergebnis
        p.mqtt.abos_setzen = abos_setzen

    def test_rueckgabe_exakt_geprueft(self):
        faelle = {
            "doppelt in Neuanmeldungen": (["A/Licht", "A/Licht", "B/Licht"], []),
            "doppelt in Abmeldungen": (["A/Licht", "B/Licht"], ["B/Licht", "B/Licht"]),
            "falsche Reihenfolge": (["B/Licht", "A/Licht"], []),
            "Mengen statt Listen": ({"A/Licht", "B/Licht"}, set()),
            "Liste statt Tupel": [["A/Licht", "B/Licht"], []],
            "nicht vergleichbar": None,
        }
        for name, ersatz in faelle.items():
            with self.subTest(name):
                p = Pruefstand(self)
                self.rueckgabe_ersetzen(p, ersatz)
                e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
                self.assertEqual(p.mqtt.abos, frozenset({"A/Licht", "B/Licht"}))   # Stand selbst korrekt
                self.assertEqual((e.aktiv, e.abos_vollstaendig), (True, False))     # 4. vertragswidrig
                self.assertFalse(p.v.abos_vollstaendig)
                self.assertEqual(p.v._abo_soll, frozenset({"A/Licht", "B/Licht"}))   # 5. Sollstand erhalten
                self.assertTrue(any("Rückgabewert von abos_setzen entspricht nicht" in t for t in p.texte(FEHLER)))
                self.assertIs(p.werk.tabelle, p.engine.tabelle)
                p.schleife.aufrufen(p.v.wartung)                                     # korrekte Wiederholung
                self.assertTrue(p.v.abos_vollstaendig)
                self.assertEqual(p.v.zaehler["abo_wiederholt"], 1)

    def test_korrekte_sortierte_listen_akzeptiert(self):
        p = Pruefstand(self)
        self.rueckgabe_ersetzen(p, (["A/Licht", "B/Licht"], []))                     # 3. genau der Vertrag
        e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertEqual((e.ok, e.abos_vollstaendig), (True, True))
        self.assertEqual(p.v.zaehler["abo_fehler"], 0)

    def test_vertragsgemaesse_rueckgabe_beim_wechsel_zwischen_staenden(self):
        p = Pruefstand(self)
        rueckgaben = []
        echt = p.mqtt.abos_setzen
        p.mqtt.abos_setzen = lambda t: rueckgaben.append(echt(t)) or rueckgaben[-1]
        self.assertTrue(p.wechseln(p.datei("Konfiguration B", KONFIG_B)).abos_vollstaendig)
        self.assertTrue(p.wechseln(p.datei("Konfiguration C", KONFIG_B[1:])).abos_vollstaendig)
        self.assertTrue(p.wechseln(p.datei("Konfiguration A2", KONFIG_A)).abos_vollstaendig)
        self.assertEqual(rueckgaben, [(["A/Licht", "B/Licht"], []), ([], ["A/Licht"]), (["A/Licht"], ["B/Licht"])])
        self.assertEqual(p.v.zaehler["abo_fehler"], 0)

    def test_stand_nicht_lesbar_gilt_als_unvollstaendig(self):
        p = Pruefstand(self, anschliessen=False)
        kanal = SimpleNamespace(abos_setzen=lambda t: (sorted(t), []), status_melden=lambda s: True, zaehler={})
        p.v.anschliessen(p.knx, kanal)                                              # ohne Eigenschaft abos
        e = p.wechseln(p.datei("Konfiguration B", KONFIG_B))
        self.assertEqual((e.aktiv, e.abos_vollstaendig), (True, False))
        self.assertTrue(any("nicht lesbar" in t for t in p.texte(FEHLER)))

    def test_bedeutung_ist_dokumentiert(self):
        self.assertIn("Keine Aussage über den Zustand beim Broker", Vermittler.abos_vollstaendig.__doc__)
        self.assertIn("nicht atomar", vm.Wechselergebnis.__doc__)


# ------------------------------------------------------------------
# AP7.4e-4a: wechsel_abwarten(frist)
# ------------------------------------------------------------------

class TestWechselAbwarten(unittest.TestCase):
    def blockierte_uebernahme(self, p):
        """AktiveKonfiguration.uebernehmen hält an, bis freigegeben wird (Worker läuft, Wechsel offen)."""
        freigabe, begonnen, echt = threading.Event(), threading.Event(), p.ak.uebernehmen

        def uebernehmen(datei):
            begonnen.set()
            self.assertTrue(freigabe.wait(5))
            return echt(datei)
        patch = mock.patch.object(p.ak, "uebernehmen", side_effect=uebernehmen)
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(freigabe.set)
        return freigabe, begonnen

    def test_kein_wechsel_sofort_true(self):
        p = Pruefstand(self)
        beginn = time.monotonic()
        self.assertIs(p.v.wechsel_abwarten(5), True)
        self.assertLess(time.monotonic() - beginn, 0.5)
        engine = MappingEngine(tabelle(KONFIG_A))
        v = Vermittler(engine, Sendewerk(20, 100, 2.0, Uhr(), tabelle=engine.tabelle), Diagnose())
        self.assertIs(v.wechsel_abwarten(0), True)                                  # nicht angebunden

    def test_laufender_wechsel_innerhalb_und_ausserhalb_der_frist(self):
        p = Pruefstand(self)
        freigabe, begonnen = self.blockierte_uebernahme(p)
        future = p.v.konfiguration_uebernehmen(p.datei("Konfiguration B", KONFIG_B))
        self.assertTrue(begonnen.wait(5))
        self.assertIs(p.v.wechsel_abwarten(0.01), False)                           # Frist überschritten
        self.assertFalse(future.done())
        freigabe.set()
        self.assertIs(p.v.wechsel_abwarten(5), True)                               # abgeschlossen
        self.assertTrue(future.result(0).ok)
        self.assertIs(p.werk.tabelle, p.engine.tabelle)

    def test_nach_stoppen_laufender_wechsel_wird_abgeschlossen_nicht_aktiviert(self):
        p = Pruefstand(self)
        alt = p.engine.tabelle
        freigabe, begonnen = self.blockierte_uebernahme(p)
        future = p.v.konfiguration_uebernehmen(p.datei("Konfiguration B", KONFIG_B))
        self.assertTrue(begonnen.wait(5))
        p.v.stoppen()
        self.assertIs(p.v.wechsel_abwarten(0.01), False)
        freigabe.set()
        self.assertIs(p.v.wechsel_abwarten(5), True)
        e = future.result(0)
        self.assertEqual((e.ok, e.aktiv, e.gespeichert, e.fehler[0]), (False, False, True, TEXT_UNVOLLSTAENDIG))
        p.schleife.aufrufen(lambda: None)
        self.assertIs(p.engine.tabelle, alt)                                        # keine Aktivierung
        self.assertIs(p.werk.tabelle, alt)
        # AP7.4f-4a (M2): gespeichert (E15), aber nicht aktiv – «aktiv» nennt die laufende Konfiguration
        self.assertEqual((p.ak.gespeichert.name, p.ak.aktiv.name), ("Konfiguration B", "Konfiguration A"))

    def test_fehlgeschlagener_wechsel_gilt_als_abgeschlossen(self):
        p = Pruefstand(self)
        freigabe, begonnen = self.blockierte_uebernahme(p)
        future = p.v.konfiguration_uebernehmen(p.ungueltige_datei())
        self.assertTrue(begonnen.wait(5))
        freigabe.set()
        self.assertIs(p.v.wechsel_abwarten(5), True)
        self.assertEqual((future.result(0).ok, future.result(0).gespeichert), (False, False))

    def test_ausnahme_im_worker_gilt_als_abgeschlossen(self):
        p = Pruefstand(self)
        with mock.patch.object(p.ak, "uebernehmen", side_effect=RuntimeError("kaputt")):
            future = p.v.konfiguration_uebernehmen(p.datei("Konfiguration B", KONFIG_B))
            self.assertIs(p.v.wechsel_abwarten(5), True)
        self.assertIsInstance(future.exception(0), RuntimeError)

    def test_mehrere_aufeinanderfolgende_wechsel(self):
        p = Pruefstand(self)
        freigabe, begonnen = self.blockierte_uebernahme(p)
        futures = [p.v.konfiguration_uebernehmen(p.datei(f"K{i}", KONFIG_B if i % 2 else KONFIG_A))
                   for i in range(3)]
        self.assertTrue(begonnen.wait(5))
        self.assertIs(p.v.wechsel_abwarten(0.01), False)
        freigabe.set()
        self.assertIs(p.v.wechsel_abwarten(5), True)
        self.assertTrue(all(f.done() and f.result(0).ok for f in futures))
        self.assertEqual(p.ak.aktiv.name, "K2")
        self.assertEqual(p.v._offene_wechsel, set())

    def test_stoppen_bricht_wartende_ab_und_laesst_keine_neuen_zu(self):
        p = Pruefstand(self)
        alt = p.engine.tabelle
        freigabe, begonnen = self.blockierte_uebernahme(p)
        laufend = p.v.konfiguration_uebernehmen(p.datei("Konfiguration B", KONFIG_B))
        self.assertTrue(begonnen.wait(5))
        wartend = p.v.konfiguration_uebernehmen(p.datei("Konfiguration C", KONFIG_B[1:]))
        p.v.stoppen()
        self.assertTrue(wartend.cancelled())                                        # abgebrochen, nie gestartet
        neu = p.v.konfiguration_uebernehmen(p.datei("Konfiguration D", KONFIG_A)).result(1)
        self.assertFalse(neu.ok)                                                    # kein neuer Wechsel
        self.assertIn("gestoppt", neu.fehler[0])
        freigabe.set()
        self.assertIs(p.v.wechsel_abwarten(5), True)
        self.assertFalse(laufend.result(0).aktiv)
        p.schleife.aufrufen(lambda: None)
        self.assertIs(p.engine.tabelle, alt)
        # C und D nie übernommen; B gespeichert, aber nicht aktiv (AP7.4f-4a, M2)
        self.assertEqual((p.ak.gespeichert.name, p.ak.aktiv.name), ("Konfiguration B", "Konfiguration A"))

    def test_nach_fristablauf_keine_spaete_aktivierung(self):
        p = Pruefstand(self)
        alt = p.engine.tabelle
        blockiert, frei = threading.Event(), threading.Event()
        p.schleife.loop.call_soon_threadsafe(lambda: (blockiert.set(), frei.wait(5)))
        self.assertTrue(blockiert.wait(5))
        with mock.patch.object(vm, "WECHSEL_FRIST_S", 0.01):
            future = p.v.konfiguration_uebernehmen(p.datei("Konfiguration B", KONFIG_B))
            self.assertIs(p.v.wechsel_abwarten(5), True)                           # Worker meldete «verworfen»
        self.assertFalse(future.result(0).aktiv)
        frei.set()
        p.schleife.aufrufen(lambda: None)
        self.assertIs(p.engine.tabelle, alt)                                        # verspäteter Auftrag verworfen
        self.assertEqual(p.v.zaehler["konfigwechsel_verfallen"], 1)
        self.assertIs(p.v.wechsel_abwarten(0), True)

    def test_in_der_knx_schleife_wird_nicht_gewartet(self):
        p = Pruefstand(self)
        freigabe, begonnen = self.blockierte_uebernahme(p)
        p.v.konfiguration_uebernehmen(p.datei("Konfiguration B", KONFIG_B))
        self.assertTrue(begonnen.wait(5))
        beginn = time.monotonic()
        self.assertIs(p.schleife.aufrufen(p.v.wechsel_abwarten, 5), False)         # sofort, ohne Blockade
        self.assertLess(time.monotonic() - beginn, 1.0)
        freigabe.set()
        self.assertIs(p.v.wechsel_abwarten(5), True)

    def test_ungueltige_frist(self):
        p = Pruefstand(self)
        freigabe, begonnen = self.blockierte_uebernahme(p)
        p.v.konfiguration_uebernehmen(p.datei("Konfiguration B", KONFIG_B))
        self.assertTrue(begonnen.wait(5))
        self.assertIs(p.v.wechsel_abwarten("keine Zahl"), False)
        self.assertIs(p.v.wechsel_abwarten(-1), False)                             # negativ: nicht warten
        freigabe.set()
        self.assertIs(p.v.wechsel_abwarten(5), True)


# ------------------------------------------------------------------
# AP7.4f-4a, M2: gespeicherte und tatsächlich aktive Konfiguration
# ------------------------------------------------------------------

HERKUNFT_A = {"version": 1, "vorlage": "Vorlage A", "vorlage_version": 1}
HERKUNFT_B = {"version": 2, "vorlage": "Vorlage B", "vorlage_version": 5}


class TestAktivUndGespeichert(unittest.TestCase):
    """«aktiv»/«herkunft» nennen immer die laufende Konfiguration, «gespeichert» die Datei (M2)."""

    def pruefstand(self):
        p = Pruefstand(self, start_tabelle=tabelle(()))
        a = self.datei_mit_herkunft(p, "Konfiguration A", KONFIG_A, HERKUNFT_A)
        self.assertTrue(p.wechseln(a).ok)                                           # Ausgangslage über den Vermittler
        self.stand(p, aktiv=("Konfiguration A", HERKUNFT_A), gespeichert=("Konfiguration A", HERKUNFT_A),
                   stand=vm.STAND_VOLLSTAENDIG)
        return p

    @staticmethod
    def datei_mit_herkunft(p, name, zuordnungen, herkunft):
        pfad = p.ordner / f"{name.replace(' ', '_')}_h.json"
        pfad.write_text(json.dumps(ie.exportiere(konfig(name, zuordnungen), herkunft)), encoding="utf-8")
        return pfad

    def stand(self, p, *, aktiv, gespeichert, stand):
        self.assertTrue(p.ak.aktiv_bekannt)
        self.assertEqual((p.ak.aktiv.name, p.ak.herkunft), aktiv)
        self.assertEqual((p.ak.gespeichert.name, p.ak.gespeichert_herkunft), gespeichert)
        self.assertEqual(p.ak.gespeichert_ist_aktiv, aktiv == gespeichert)
        self.assertEqual(p.v.konfigurationsstand, stand)

    def test_1_und_6_erfolgreich_gespeichert_und_aktiviert(self):
        p = self.pruefstand()
        e = p.wechseln(self.datei_mit_herkunft(p, "Konfiguration B", KONFIG_B, HERKUNFT_B))
        self.assertEqual((e.ok, e.aktiv, e.gespeichert), (True, True, True))
        self.assertIs(p.engine.tabelle, p.bereitstellung.tabelle)
        self.stand(p, aktiv=("Konfiguration B", HERKUNFT_B), gespeichert=("Konfiguration B", HERKUNFT_B),
                   stand=vm.STAND_VOLLSTAENDIG)

    def test_2_gespeichert_aber_umschaltung_fehlgeschlagen(self):
        p = self.pruefstand()
        alt = p.engine.tabelle
        with mock.patch.object(p.werk, "konfigwechsel", side_effect=RuntimeError("Sendewerk kaputt")):
            e = p.wechseln(self.datei_mit_herkunft(p, "Konfiguration B", KONFIG_B, HERKUNFT_B))
        self.assertEqual((e.ok, e.aktiv, e.gespeichert), (False, False, True))
        self.assertIs(p.engine.tabelle, alt)
        self.stand(p, aktiv=("Konfiguration A", HERKUNFT_A), gespeichert=("Konfiguration B", HERKUNFT_B),
                   stand=vm.STAND_GESPEICHERT_NICHT_AKTIV)
        # 6. danach vollständige Übernahme: Stand wieder eindeutig
        e = p.wechseln(self.datei_mit_herkunft(p, "Konfiguration C", KONFIG_B[1:], HERKUNFT_A))
        self.assertTrue(e.ok)
        self.stand(p, aktiv=("Konfiguration C", HERKUNFT_A), gespeichert=("Konfiguration C", HERKUNFT_A),
                   stand=vm.STAND_VOLLSTAENDIG)

    def test_3_zeitueberschreitung(self):
        p = self.pruefstand()
        alt = p.engine.tabelle
        freigabe, blockiert = threading.Event(), threading.Event()
        p.schleife.loop.call_soon_threadsafe(lambda: (blockiert.set(), freigabe.wait(5)))
        self.assertTrue(blockiert.wait(5))
        with mock.patch.object(vm, "WECHSEL_FRIST_S", 0.01):
            e = p.v.konfiguration_uebernehmen(self.datei_mit_herkunft(p, "Konfiguration B", KONFIG_B,
                                                                        HERKUNFT_B)).result(5)
        self.assertEqual((e.ok, e.aktiv, e.gespeichert), (False, False, True))
        freigabe.set()
        p.schleife.aufrufen(lambda: None)                                           # verspäteter Auftrag verworfen
        self.assertIs(p.engine.tabelle, alt)
        self.stand(p, aktiv=("Konfiguration A", HERKUNFT_A), gespeichert=("Konfiguration B", HERKUNFT_B),
                   stand=vm.STAND_GESPEICHERT_NICHT_AKTIV)

    def test_4_abbruch_durch_shutdown(self):
        p = self.pruefstand()
        echt = p.ak.uebernehmen

        def uebernehmen_und_stoppen(datei):
            ergebnis = echt(datei)
            p.v.stoppen()                                                           # Herunterfahren beginnt
            return ergebnis
        with mock.patch.object(p.ak, "uebernehmen", side_effect=uebernehmen_und_stoppen):
            e = p.wechseln(self.datei_mit_herkunft(p, "Konfiguration B", KONFIG_B, HERKUNFT_B))
        self.assertEqual((e.ok, e.aktiv, e.gespeichert), (False, False, True))
        self.assertTrue(p.v.wechsel_abwarten(5))
        p.schleife.aufrufen(lambda: None)
        self.stand(p, aktiv=("Konfiguration A", HERKUNFT_A), gespeichert=("Konfiguration B", HERKUNFT_B),
                   stand=vm.STAND_GESPEICHERT_NICHT_AKTIV)
        self.assertIsNot(p.engine.tabelle, p.bereitstellung.tabelle)                # laufende Engine unverändert
        self.assertEqual(p.v.zaehler["konfigwechsel"], 1)                           # nur die Ausgangslage aktiviert

    def test_5_aktiv_aber_abos_unvollstaendig(self):
        p = self.pruefstand()
        p.mqtt.abo_fehler = 1
        e = p.wechseln(self.datei_mit_herkunft(p, "Konfiguration B", KONFIG_B, HERKUNFT_B))
        self.assertEqual((e.ok, e.aktiv, e.gespeichert, e.abos_vollstaendig), (False, True, True, False))
        self.stand(p, aktiv=("Konfiguration B", HERKUNFT_B), gespeichert=("Konfiguration B", HERKUNFT_B),
                   stand=vm.STAND_AKTIV_UNVOLLSTAENDIG)
        p.schleife.aufrufen(p.v.wartung)                                            # Wiederholung gelingt
        self.stand(p, aktiv=("Konfiguration B", HERKUNFT_B), gespeichert=("Konfiguration B", HERKUNFT_B),
                   stand=vm.STAND_VOLLSTAENDIG)

    def test_7_aktiv_folgt_der_laufenden_engine(self):
        p = self.pruefstand()
        a = p.engine.tabelle
        self.assertTrue(p.wechseln(self.datei_mit_herkunft(p, "Konfiguration B", KONFIG_B, HERKUNFT_B)).ok)
        b = p.engine.tabelle
        p.schleife.aufrufen(p.engine.tabelle_ersetzen, a)                           # laufende Engine zurück auf A
        self.assertEqual((p.ak.aktiv.name, p.ak.herkunft), ("Konfiguration A", HERKUNFT_A))
        self.assertEqual(p.v.konfigurationsstand, vm.STAND_GESPEICHERT_NICHT_AKTIV)
        p.schleife.aufrufen(p.engine.tabelle_ersetzen, b)                           # und wieder auf B
        self.stand(p, aktiv=("Konfiguration B", HERKUNFT_B), gespeichert=("Konfiguration B", HERKUNFT_B),
                   stand=vm.STAND_VOLLSTAENDIG)

    def test_bestaetigungsfehler_nach_erfolgter_umschaltung(self):
        """
        AP7.4f-4b: Kennt die AktiveKonfiguration die bereits umgeschaltete Tabelle nicht (verletzte Invariante,
        hier künstlich durch Entfernen ihres Eintrags), nennt «aktiv» nicht die alte Konfiguration, der Wechsel
        gilt nicht als Erfolg und der Stand ist eindeutig «inkonsistent».
        """
        p = self.pruefstand()
        alt = p.engine.tabelle
        echt = p.ak.uebernehmen

        def uebernehmen_ohne_eintrag(datei):
            ergebnis = echt(datei)
            p.ak._bekannt = tuple(x for x in p.ak._bekannt if x[0] is alt)            # Eintrag der neuen Tabelle fehlt
            return ergebnis
        with mock.patch.object(p.ak, "uebernehmen", side_effect=uebernehmen_ohne_eintrag):
            e = p.wechseln(self.datei_mit_herkunft(p, "Konfiguration B", KONFIG_B, HERKUNFT_B))
        self.assertIsNot(p.engine.tabelle, alt)                                     # Engine und Sendewerk umgeschaltet
        self.assertIs(p.werk.tabelle, p.engine.tabelle)
        self.assertEqual((e.ok, e.aktiv, e.gespeichert), (False, True, True))       # kein Erfolg gemeldet
        self.assertIn(vm.TEXT_INKONSISTENT, e.fehler)
        self.assertFalse(any("Konfiguration «Konfiguration B» aktiv (" in t for t in p.texte(HINWEIS)))
        self.assertFalse(p.ak.aktiv_bekannt)
        self.assertIsNone(p.ak.aktiv)                                               # nie die alte Konfiguration A
        self.assertIsNone(p.ak.herkunft)
        self.assertEqual((p.ak.gespeichert.name, p.ak.gespeichert_herkunft), ("Konfiguration B", HERKUNFT_B))
        self.assertFalse(p.ak.gespeichert_ist_aktiv)
        self.assertEqual(p.v.konfigurationsstand, vm.STAND_INKONSISTENT)
        # ein weiterer regulärer Wechsel stellt den eindeutigen Stand wieder her
        e = p.wechseln(self.datei_mit_herkunft(p, "Konfiguration C", KONFIG_A, HERKUNFT_A))
        self.assertTrue(e.ok)
        self.stand(p, aktiv=("Konfiguration C", HERKUNFT_A), gespeichert=("Konfiguration C", HERKUNFT_A),
                   stand=vm.STAND_VOLLSTAENDIG)

    def test_aktivierung_extern_pruefungen(self):
        p = self.pruefstand()
        with self.assertRaises(RuntimeError):
            p.ak.aktivierung_extern(p.engine)                                       # nur einmal
        tmp = tempfile.TemporaryDirectory(prefix="ap74f4b_")
        self.addCleanup(tmp.cleanup)
        ak = AktiveKonfiguration(Path(tmp.name) / "a.json", TEAM, MappingEngine(tabelle(())))
        with self.assertRaises(TypeError):
            ak.aktivierung_extern(object())
        with self.assertRaises(ValueError):
            ak.aktivierung_extern(MappingEngine(tabelle(KONFIG_A)))                 # andere Starttabelle

    def test_ohne_vermittler_unveraendert_ap73(self):
        tmp = tempfile.TemporaryDirectory(prefix="ap74f4a_")
        self.addCleanup(tmp.cleanup)
        engine = MappingEngine(tabelle(()))
        ak = AktiveKonfiguration(Path(tmp.name) / "aktive_konfiguration.json", TEAM, engine)
        pfad = Path(tmp.name) / "b.json"
        pfad.write_text(json.dumps(ie.exportiere(konfig("Konfiguration B", KONFIG_B), HERKUNFT_B)), encoding="utf-8")
        self.assertTrue(ak.uebernehmen(pfad).ok)                                    # Engine = laufende Engine
        self.assertEqual((ak.aktiv.name, ak.herkunft, ak.gespeichert.name, ak.gespeichert_ist_aktiv),
                         ("Konfiguration B", HERKUNFT_B, "Konfiguration B", True))
        neu = AktiveKonfiguration(Path(tmp.name) / "aktive_konfiguration.json", TEAM, MappingEngine(tabelle(())))
        self.assertTrue(neu.starten().ok)                                           # Neustart: Datei = aktiv
        self.assertEqual((neu.aktiv.name, neu.gespeichert.name, neu.gespeichert_ist_aktiv),
                         ("Konfiguration B", "Konfiguration B", True))


if __name__ == "__main__":
    unittest.main()

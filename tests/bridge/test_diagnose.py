"""
Tests der Diagnose, Etappe AP7.4e-1 (D1–D5), offline, mit einspeisbarer Uhr.

Fakes sind lokal (P11): Ereignisse werden als kleine, gleich aufgebaute Objekte nachgebildet; zusätzlich wird die
Verträglichkeit mit den echten Typen aus AP7.4c (knx_kanal.KnxEreignis, mqtt_kanal.MqttZustand) und
engine.Meldung geprüft, ohne deren Testmodule zu importieren.
"""

import ast
import builtins
import dataclasses
import socket
import threading
import unittest
from dataclasses import dataclass
from unittest import mock

import _pfad
from xknx.dpt import DPTArray, DPTBinary

from bridge import diagnose as dg
from bridge.diagnose import Diagnose, pfade_entfernen


class Uhr:
    def __init__(self, t=0.0):
        self.t = t

    def __call__(self):
        return self.t


@dataclass(frozen=True)
class Ereignis:
    """Lokaler Fake mit den Feldern von knx_kanal.KnxEreignis."""
    art: str
    zeit: float = 0.0
    richtung: str | None = None
    ga: str | None = None
    dienst: str | None = None
    nutzdaten: object = None
    quelle: str | None = None
    nr: int | None = None
    befehl: object = None
    verbunden: bool | None = None
    text: str = ""


@dataclass(frozen=True)
class Befehl:
    quelle: str


def versuch(nr, ga="1/0/1", t=0.0, bezeichnung="Licht"):
    return Ereignis(dg.SENDEVERSUCH, t, "ausgehend", ga, "write", DPTBinary(1), nr=nr, befehl=Befehl(bezeichnung))


def ergebnis(nr, art=dg.GESENDET, t=0.1, text=""):
    return Ereignis(art, t, "ausgehend", "1/0/1", "write", DPTBinary(1), nr=nr, text=text)


def empfang(ga="3/0/1", art=dg.EMPFANGEN, dienst="write", quelle="1.1.5", t=0.0, nutzdaten=None):
    return Ereignis(art, t, "eingehend", ga, dienst, DPTBinary(1) if nutzdaten is None else nutzdaten, quelle)


# ------------------------------------------------------------------
# D1 Protokoll-Ringpuffer
# ------------------------------------------------------------------

class TestRingpuffer(unittest.TestCase):
    def test_kapazitaet_1000(self):
        self.assertEqual((dg.PROTOKOLL_MAX, dg.MONITOR_MAX), (1000, 500))

    def test_1_unter_kapazitaet(self):
        d = Diagnose(uhr=Uhr())
        for i in range(10):
            d.eintragen(dg.HINWEIS, "Q", f"M{i}", zusammenfassen=False)
        a = d.abbild()
        self.assertEqual((len(a.protokoll), a.zaehler["protokoll_verloren"]), (10, 0))

    def test_2_genau_voll(self):
        d = Diagnose(uhr=Uhr())
        for i in range(1000):
            d.eintragen(dg.HINWEIS, "Q", f"M{i}", zusammenfassen=False)
        a = d.abbild()
        self.assertEqual((len(a.protokoll), a.zaehler["protokoll_verloren"]), (1000, 0))
        self.assertEqual(a.protokoll[0].text, "M0")

    def test_3_bis_6_ueberschreitung(self):
        uhr = Uhr()
        d = Diagnose(uhr=uhr)
        for i in range(1003):
            uhr.t = i / 1000
            d.eintragen(dg.HINWEIS, "Q", f"M{i}", zusammenfassen=False)
            self.assertLessEqual(len(d._protokoll), 1000)                  # 3. nie über der Kapazität
        a = d.abbild()
        self.assertEqual(len(a.protokoll), 1000)
        self.assertEqual(a.protokoll[0].text, "M3")                        # 4. älteste entfernt
        self.assertEqual(a.protokoll[-1].text, "M1002")
        self.assertEqual(a.zaehler["protokoll_verloren"], 3)               # 5. Verluste gezählt
        self.assertEqual(a.zaehler["protokoll_eintraege"] - a.zaehler["protokoll_verloren"], len(a.protokoll))
        nrn = [e.nr for e in a.protokoll]                                  # 6. Reihenfolge
        self.assertEqual(nrn, list(range(4, 1004)))
        zeiten = [e.zeit for e in a.protokoll]
        self.assertEqual(zeiten, sorted(zeiten))

    def test_ungueltige_parameter(self):
        for kw in ({"protokoll_max": 0}, {"monitor_max": 0}, {"protokoll_max": True}, {"monitor_max": 2.5}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                Diagnose(**kw)
        with self.assertRaises(TypeError):
            Diagnose(uhr=5)
        with self.assertRaises(ValueError):
            Diagnose().eintragen("warnung", "Q", "x")


# ------------------------------------------------------------------
# D2 Zusammenfassung
# ------------------------------------------------------------------

class TestZusammenfassung(unittest.TestCase):
    def setUp(self):
        self.uhr = Uhr()
        self.d = Diagnose(uhr=self.uhr)

    def protokoll(self):
        return self.d.abbild().protokoll

    def test_7_bis_10_ablauf(self):
        e = self.d.eintragen(dg.FEHLER, "Engine", "Wert abgelehnt", gruppe="wert")
        self.assertIsNotNone(e)                                            # 7. erste einzeln
        self.assertFalse(e.zusammenfassung)
        for i in range(5):
            self.uhr.t = 0.1 * (i + 1)
            self.assertIsNone(self.d.eintragen(dg.FEHLER, "Engine", f"Wert {i} abgelehnt", gruppe="wert"))   # 8.
        self.uhr.t = 0.99
        self.assertEqual(self.d.fortschreiben(), ())                       # 9. innerhalb einer Sekunde nichts
        self.assertEqual(len(self.protokoll()), 1)
        self.uhr.t = 1.0
        (z,) = self.d.fortschreiben()                                      # 10. nach einer Sekunde
        self.assertTrue(z.zusammenfassung)
        self.assertEqual((z.anzahl, z.quelle, z.gruppe, z.stufe, z.zeit), (5, "Engine", "wert", dg.FEHLER, 1.0))
        self.assertIn("5 weitere Meldungen", z.text)
        self.assertIn("zuletzt: Wert 4 abgelehnt", z.text)
        self.uhr.t = 1.25                                                  # 0,75 s nach der letzten Meldung
        self.assertIsNone(self.d.eintragen(dg.FEHLER, "Engine", "Wert 9 abgelehnt", gruppe="wert"))
        self.uhr.t = 1.9
        self.assertEqual(self.d.fortschreiben(), ())                       # höchstens eine pro Sekunde
        self.uhr.t = 2.0
        (z2,) = self.d.fortschreiben()
        self.assertEqual(z2.anzahl, 1)
        self.assertIn("1 weitere Meldung dieser Art", z2.text)
        self.uhr.t = 3.0
        self.assertEqual(self.d.fortschreiben(), ())                       # ruhig: Gruppe geschlossen
        self.uhr.t = 3.1
        self.assertIsNotNone(self.d.eintragen(dg.FEHLER, "Engine", "Wert abgelehnt", gruppe="wert"))   # wieder einzeln

    def test_faellige_zusammenfassung_beim_naechsten_eintrag(self):
        self.d.eintragen(dg.HINWEIS, "A", "x")
        self.d.eintragen(dg.HINWEIS, "A", "x")
        self.uhr.t = 1.2
        self.d.eintragen(dg.HINWEIS, "B", "y")                             # andere Gruppe löst Fälliges aus
        texte = [(e.quelle, e.zusammenfassung, e.anzahl) for e in self.protokoll()]
        self.assertEqual(texte, [("A", False, 1), ("A", True, 1), ("B", False, 1)])

    def test_11_quellen_getrennt(self):
        self.assertIsNotNone(self.d.eintragen(dg.FEHLER, "Licht Büro", "Wert abgelehnt"))
        self.assertIsNotNone(self.d.eintragen(dg.FEHLER, "Licht Flur", "Wert abgelehnt"))
        self.assertIsNone(self.d.eintragen(dg.FEHLER, "Licht Büro", "Wert abgelehnt"))
        self.uhr.t = 1
        zs = self.d.fortschreiben()
        self.assertEqual([(z.quelle, z.anzahl) for z in zs], [("Licht Büro", 1)])

    def test_12_zaehler_stimmen(self):
        gesendet = 0
        for k in range(300):
            self.uhr.t = k / 100                                           # 3 s Flut
            self.d.eintragen(dg.FEHLER, "Engine", f"W{k}", gruppe="wert")
            gesendet += 1
        self.d.abschliessen()
        a = self.d.abbild()
        einzeln = [e for e in a.protokoll if not e.zusammenfassung]
        zusammen = [e for e in a.protokoll if e.zusammenfassung]
        self.assertEqual(len(einzeln) + sum(e.anzahl for e in zusammen), gesendet)   # nichts verloren
        self.assertEqual(a.zaehler["meldungen_zusammengefasst"], sum(e.anzahl for e in zusammen))
        self.assertEqual(a.zaehler["zusammenfassungen"], len(zusammen))
        self.assertLessEqual(len(zusammen), 3 + 1)
        zeiten = [e.zeit for e in zusammen][:-1]                           # die letzte stammt aus abschliessen()
        self.assertTrue(all(b - a_ >= 1 for a_, b in zip(zeiten, zeiten[1:])), zeiten)

    def test_13_gruppen_unabhaengig(self):
        self.d.eintragen(dg.FEHLER, "Engine", "a", gruppe="A")
        for _ in range(3):
            self.d.eintragen(dg.FEHLER, "Engine", "a", gruppe="A")
        self.assertIsNotNone(self.d.eintragen(dg.HINWEIS, "Engine", "b", gruppe="B"))   # B nicht betroffen
        self.uhr.t = 1
        zs = self.d.fortschreiben()
        self.assertEqual([(z.gruppe, z.anzahl) for z in zs], [("A", 3)])

    def test_ohne_zusammenfassung_immer_einzeln(self):
        for _ in range(4):
            self.assertIsNotNone(self.d.eintragen(dg.HINWEIS, "Sendewerk", "gleich", zusammenfassen=False))
        self.assertEqual(len(self.protokoll()), 4)

    def test_stufe_der_zusammenfassung_ist_die_schwerste(self):
        self.d.eintragen(dg.HINWEIS, "Q", "t", gruppe="g")
        self.d.eintragen(dg.FEHLER, "Q", "t", gruppe="g")
        self.d.eintragen(dg.HINWEIS, "Q", "t", gruppe="g")
        self.uhr.t = 1
        self.assertEqual(self.d.fortschreiben()[0].stufe, dg.FEHLER)

    def test_engine_meldung_und_stufen_wie_engine(self):
        from bridge import engine
        self.assertEqual((dg.HINWEIS, dg.FEHLER), (engine.HINWEIS, engine.FEHLER))
        e = self.d.meldung(engine.Meldung(engine.FEHLER, "Wert abgelehnt", "Licht"), kontext="Topic Halle/Licht")
        self.assertEqual((e.stufe, e.quelle, e.text, e.kontext), (dg.FEHLER, "Licht", "Wert abgelehnt",
                                                                  "Topic Halle/Licht"))


class TestZusammenfassungRuhe(unittest.TestCase):
    """Korrektur AP7.4e-1: Eine Gruppe schliesst eine Sekunde nach der letzten TATSÄCHLICHEN Meldung."""

    def setUp(self):
        self.uhr = Uhr()
        self.d = Diagnose(uhr=self.uhr)

    def melden(self, t, text="Wert abgelehnt"):
        self.uhr.t = t
        return self.d.eintragen(dg.FEHLER, "Engine", text, gruppe="wert")

    def bis_zur_ersten_zusammenfassung(self):
        """0,0 s erste Meldung, 0,5 s Wiederholung, 1,0 s Zusammenfassung (Werte binär exakt darstellbar)."""
        self.assertIsNotNone(self.melden(0.0))
        self.assertIsNone(self.melden(0.5))
        self.uhr.t = 1.0
        (z,) = self.d.fortschreiben()
        self.assertEqual((z.zeit, z.anzahl), (1.0, 1))

    def test_beispiel_aus_der_pruefung(self):
        """Tabelle der Prüfung: 0,0 / 0,1 / Zusammenfassung 1,0 / 1,5 / 2,6 s."""
        self.assertIsNotNone(self.melden(0.0))
        self.assertIsNone(self.melden(0.1))
        self.uhr.t = 1.0
        self.assertEqual(len(self.d.fortschreiben()), 1)
        # 1,5 s: letzte tatsächliche Meldung bei 0,1 s, also 1,4 s Ruhe → nach der Regel ebenfalls einzeln
        self.assertIsNotNone(self.melden(1.5))
        e = self.melden(2.6, "neu")                                        # 1,1 s Ruhe seit 1,5 s → einzeln
        self.assertIsNotNone(e)
        self.assertFalse(e.zusammenfassung)
        p = self.d.abbild().protokoll
        self.assertEqual([(x.zeit, x.zusammenfassung, x.anzahl) for x in p],
                         [(0.0, False, 1), (1.0, True, 1), (1.5, False, 1), (2.6, False, 1)])

    def test_1_2_wiederholung_nach_zusammenfassung_bleibt_zusammengefasst(self):
        self.bis_zur_ersten_zusammenfassung()
        self.assertIsNone(self.melden(1.25))                               # 1. 0,75 s nach 0,5 s
        self.assertIsNone(self.melden(2.125))                              # 2. 0,875 s nach 1,25 s
        p = self.d.abbild().protokoll
        self.assertEqual([(x.zeit, x.zusammenfassung, x.anzahl) for x in p],
                         [(0.0, False, 1), (1.0, True, 1), (2.125, True, 1)])   # Fenster ab 1,0 s fällig
        self.uhr.t = 3.0
        self.assertEqual(self.d.fortschreiben(), ())                       # 0,875 s Ruhe: noch offen
        self.uhr.t = 3.125
        (z,) = self.d.fortschreiben()                                      # genau 1 s Ruhe: Rest und Schluss
        self.assertEqual((z.anzahl, z.zeit), (1, 3.125))
        self.assertEqual(self.d._gruppen, {})

    def test_3_genau_eine_sekunde_ruhe(self):
        self.bis_zur_ersten_zusammenfassung()
        self.assertIsNone(self.melden(1.25))
        self.uhr.t = 1.875
        self.assertEqual(self.d.fortschreiben(), ())                       # weder Fenster fällig noch ruhig
        e = self.melden(2.25)                                              # genau 1,0 s nach 1,25 s
        self.assertIsNotNone(e)
        self.assertFalse(e.zusammenfassung)
        p = self.d.abbild().protokoll
        self.assertEqual([(x.zeit, x.zusammenfassung, x.anzahl) for x in p][-2:], [(2.25, True, 1), (2.25, False, 1)])

    def test_4_mehr_als_eine_sekunde_ruhe(self):
        self.assertIsNotNone(self.melden(0.0))
        self.assertIsNone(self.melden(0.5))
        e = self.melden(1.6)                                               # 1,1 s nach 0,5 s
        self.assertIsNotNone(e)
        p = self.d.abbild().protokoll
        self.assertEqual([(x.zusammenfassung, x.anzahl) for x in p], [(False, 1), (True, 1), (False, 1)])

    def test_5_fortschreiben_schliesst_ruhende_gruppe(self):
        self.bis_zur_ersten_zusammenfassung()
        self.assertIsNone(self.melden(1.25))
        self.uhr.t = 2.25                                                  # genau 1 s Ruhe seit 1,25 s
        (z,) = self.d.fortschreiben()
        self.assertEqual(z.anzahl, 1)
        self.assertNotIn(("Engine", "wert"), self.d._gruppen)              # Gruppe geschlossen
        self.uhr.t = 2.5
        self.assertEqual(self.d.fortschreiben(), ())
        self.assertIsNotNone(self.melden(2.625))                           # wieder einzeln

    def test_6_abschliessen_sofort(self):
        self.assertIsNotNone(self.melden(0.0))
        self.assertIsNone(self.melden(0.2))
        self.assertIsNone(self.melden(0.3))
        self.uhr.t = 0.4
        (z,) = self.d.abschliessen()
        self.assertEqual((z.zeit, z.anzahl), (0.4, 2))
        self.assertEqual(self.d._gruppen, {})
        self.assertIsNotNone(self.melden(0.5))

    def test_rate_bleibt_eine_pro_sekunde(self):
        zeiten = []
        for k in range(1, 400):                                            # dauernde Flut, alle 10 ms
            self.uhr.t = k / 100
            self.d.eintragen(dg.FEHLER, "Engine", "x", gruppe="wert")
        zs = [e for e in self.d.abbild().protokoll if e.zusammenfassung]
        zeiten = [e.zeit for e in zs]
        self.assertTrue(all(b - a >= 1 for a, b in zip(zeiten, zeiten[1:])), zeiten)
        self.assertEqual(len([e for e in self.d.abbild().protokoll if not e.zusammenfassung]), 1)

    def test_stufe_je_zusammenfassung(self):
        self.assertIsNotNone(self.d.eintragen(dg.HINWEIS, "Q", "t", gruppe="g"))
        self.uhr.t = 0.25
        self.d.eintragen(dg.FEHLER, "Q", "t", gruppe="g")
        self.uhr.t = 1.0
        (z1,) = self.d.fortschreiben()
        self.uhr.t = 1.125                                                 # 0,875 s nach 0,25 s
        self.assertIsNone(self.d.eintragen(dg.HINWEIS, "Q", "t", gruppe="g"))
        self.uhr.t = 2.0
        (z2,) = self.d.fortschreiben()
        self.assertEqual((z1.stufe, z2.stufe), (dg.FEHLER, dg.HINWEIS))   # nur die eigenen Meldungen zählen


# ------------------------------------------------------------------
# D3 Abbild und Thread-Sicherheit
# ------------------------------------------------------------------

class TestAbbild(unittest.TestCase):
    def test_14_unveraenderlich(self):
        d = Diagnose(uhr=Uhr())
        d.eintragen(dg.HINWEIS, "Q", "x")
        d.komponente("sendewerk", {"ausgefuehrt": 1})
        d.knx_ereignis(versuch(1))
        a = d.abbild()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            a.zeit = 5
        with self.assertRaises(dataclasses.FrozenInstanceError):
            a.protokoll[0].text = "y"
        with self.assertRaises(dataclasses.FrozenInstanceError):
            a.monitor[0].ergebnis = "gesendet"
        for abbildung in (a.zaehler, a.komponenten, a.komponenten["sendewerk"], a.verbindungen):
            with self.assertRaises(TypeError):
                abbildung["neu"] = 1
        self.assertIsInstance(a.protokoll, tuple)
        self.assertIsInstance(a.monitor, tuple)

    def test_15_spaetere_aenderungen_wirken_nicht(self):
        d = Diagnose(uhr=Uhr())
        werte = {"ausgefuehrt": 1}
        d.komponente("sendewerk", werte)
        d.eintragen(dg.HINWEIS, "Q", "x")
        d.knx_ereignis(versuch(1))
        a = d.abbild()
        werte["ausgefuehrt"] = 99                                          # Quelle der Werte ändert sich
        d.komponente("sendewerk", {"ausgefuehrt": 2})
        d.eintragen(dg.HINWEIS, "Q", "y", zusammenfassen=False)
        d.knx_ereignis(ergebnis(1))
        d.verbindung("KNX", True)
        self.assertEqual(a.komponenten["sendewerk"]["ausgefuehrt"], 1)
        self.assertEqual(len(a.protokoll), 1)
        self.assertIsNone(a.monitor[0].ergebnis)
        self.assertEqual(dict(a.verbindungen), {})
        self.assertEqual(a.zaehler["protokoll_eintraege"], 1)
        self.assertEqual(d.abbild().monitor[0].ergebnis, dg.GESENDET)

    def test_16_abruf_aus_anderem_thread(self):
        d = Diagnose(uhr=Uhr())
        d.eintragen(dg.HINWEIS, "Q", "x")
        ergebnis_ = []
        t = threading.Thread(target=lambda: ergebnis_.append(d.abbild()))
        t.start()
        t.join(5)
        self.assertEqual(ergebnis_[0].protokoll[0].text, "x")

    def test_17_gleichzeitig_konsistent(self):
        # Monitor fasst alle Einträge des Tests (4 Threads × 600 × 2: empfang und versuch; ergebnis ergänzt den
        # bestehenden Eintrag). So kann kein Versuch vor seinem Ergebnis verdrängt werden (sonst «unzugeordnet»).
        threads, runden = 4, 600
        monitor_platz = threads * runden * 2
        d = Diagnose(protokoll_max=200, monitor_max=monitor_platz)
        stopp = threading.Event()
        fehler = []

        def schreiber(n):
            for i in range(runden):
                d.eintragen(dg.HINWEIS, f"Q{n}", f"M{i}", zusammenfassen=(i % 3 == 0))
                d.komponente("paar", {"a": i, "b": i})
                d.knx_ereignis(empfang(ga=f"3/0/{i % 200}"))
                d.knx_ereignis(versuch(n * 10_000 + i))
                d.knx_ereignis(ergebnis(n * 10_000 + i))

        def leser():
            while not stopp.is_set():
                a = d.abbild()
                try:
                    self.assertLessEqual(len(a.protokoll), 200)
                    self.assertLessEqual(len(a.monitor), monitor_platz)
                    nrn = [e.nr for e in a.protokoll]
                    self.assertEqual(nrn, sorted(nrn))
                    self.assertEqual(len(set(nrn)), len(nrn))
                    self.assertEqual(a.zaehler["protokoll_eintraege"] - a.zaehler["protokoll_verloren"],
                                     len(a.protokoll))
                    self.assertEqual(a.zaehler["monitor_eintraege"] - a.zaehler["monitor_verloren"], len(a.monitor))
                    if "paar" in a.komponenten:
                        self.assertEqual(a.komponenten["paar"]["a"], a.komponenten["paar"]["b"])
                except AssertionError as e:
                    fehler.append(e)
                    return
        schreib = [threading.Thread(target=schreiber, args=(n,)) for n in range(threads)]
        lese = [threading.Thread(target=leser) for _ in range(2)]
        for t in schreib + lese:
            t.start()
        for t in schreib:
            t.join(60)
        stopp.set()
        for t in lese:
            t.join(10)
        self.assertEqual(fehler, [])
        a = d.abbild()
        self.assertEqual(a.zaehler["monitor_doppelt"] + a.zaehler["monitor_unzugeordnet"], 0)

    def test_18_keine_rueckrufe_oder_io_unter_der_sperre(self):
        beobachtet = []
        d = None

        def uhr():
            beobachtet.append(("uhr", d._sperre.locked()))
            return 0.0

        def ausgabe(eintrag):
            beobachtet.append(("ausgabe", d._sperre.locked()))
            d.abbild()                                                     # Rückruf darf die Diagnose nutzen

        def verboten(*a, **k):
            raise AssertionError("I/O in der Diagnose")
        d = Diagnose(uhr=uhr, ausgabe=ausgabe)
        with mock.patch.object(builtins, "open", verboten), mock.patch.object(socket, "socket", verboten):
            d.eintragen(dg.HINWEIS, "Q", "x", gruppe="g")
            d.eintragen(dg.HINWEIS, "Q", "x", gruppe="g")
            d.fortschreiben()
            d.abschliessen()
            d.knx_ereignis(versuch(1))
            d.knx_ereignis(ergebnis(1))
            d.knx_ereignis(empfang())
            d.komponente("k", {"a": 1})
            d.abbild()
        self.assertTrue(any(art == "ausgabe" for art, _ in beobachtet))
        self.assertTrue(all(not gesperrt for _, gesperrt in beobachtet), beobachtet)

    def test_komponente_nur_einfache_werte(self):
        d = Diagnose()
        with self.assertRaises(TypeError):
            d.komponente("x", {"liste": [1, 2]})
        with self.assertRaises(TypeError):
            d.komponente("x", {1: 2})
        d.komponente("x", {"a": None, "b": True, "c": 1.5, "d": "t"})

    def test_statisch_nur_erlaubte_importe(self):
        baum = ast.parse((_pfad.SRC / "bridge" / "diagnose.py").read_text(encoding="utf-8"))
        module = {k.module for k in ast.walk(baum) if isinstance(k, ast.ImportFrom)} | \
                 {a.name for k in ast.walk(baum) if isinstance(k, ast.Import) for a in k.names}
        self.assertEqual(module, {"re", "threading", "time", "collections", "dataclasses", "types"})
        aufrufe = {k.func.id for k in ast.walk(baum) if isinstance(k, ast.Call) and isinstance(k.func, ast.Name)}
        self.assertFalse(aufrufe & {"open", "exec", "eval", "compile", "__import__"})
        self.assertNotIn("Thread(", (_pfad.SRC / "bridge" / "diagnose.py").read_text(encoding="utf-8"))


# ------------------------------------------------------------------
# D4 Telegrammmonitor
# ------------------------------------------------------------------

class TestMonitor(unittest.TestCase):
    def setUp(self):
        self.d = Diagnose(uhr=Uhr())

    def monitor(self):
        return self.d.abbild().monitor

    def test_19_sendeversuch_ein_eintrag(self):
        self.d.knx_ereignis(versuch(7, ga="1/0/7", bezeichnung="Licht Büro"))
        (m,) = self.monitor()
        self.assertEqual((m.richtung, m.art, m.ga, m.sendenr, m.bezeichnung, m.ergebnis, m.quelle, m.nutzdaten),
                         (dg.AUSGEHEND, dg.SENDEVERSUCH, "1/0/7", 7, "Licht Büro", None, None, "1"))

    def test_20_gesendet_gleicher_eintrag(self):
        self.d.knx_ereignis(versuch(1))
        vorher = self.monitor()[0]
        self.d.knx_ereignis(ergebnis(1, t=0.25))
        (m,) = self.monitor()
        self.assertEqual((m.nr, m.zeit, m.ergebnis, m.art, m.ergebnis_zeit), (vorher.nr, vorher.zeit, dg.GESENDET,
                                                                             dg.GESENDET, 0.25))
        self.assertEqual(self.d.abbild().zaehler["monitor_eintraege"], 1)

    def test_21_sendefehler_gleicher_eintrag(self):
        self.d.knx_ereignis(versuch(1))
        self.d.knx_ereignis(versuch(2, ga="1/0/2"))
        self.d.knx_ereignis(ergebnis(1, dg.SENDEFEHLER, text="keine Bestätigung (L_DATA_CON)"))
        m1, m2 = self.monitor()
        self.assertEqual((m1.ergebnis, m1.text), (dg.SENDEFEHLER, "keine Bestätigung (L_DATA_CON)"))
        self.assertIsNone(m2.ergebnis)

    def test_22_unbekannt_oder_doppelt(self):
        self.d.knx_ereignis(versuch(1))
        self.d.knx_ereignis(versuch(1))                                   # doppelter Versuch
        self.d.knx_ereignis(ergebnis(1))
        self.d.knx_ereignis(ergebnis(1, dg.SENDEFEHLER))                  # doppeltes Ergebnis
        self.d.knx_ereignis(ergebnis(99))                                 # unbekannte Nummer
        self.d.knx_ereignis(Ereignis(dg.SENDEVERSUCH, nr=None))           # ohne Nummer
        self.d.knx_ereignis(Ereignis("unbekannt"))                        # unbekannte Art
        a = self.d.abbild()
        self.assertEqual(len(a.monitor), 1)
        self.assertEqual(a.monitor[0].ergebnis, dg.GESENDET)              # erstes Ergebnis bleibt
        self.assertEqual((a.zaehler["monitor_doppelt"], a.zaehler["monitor_unzugeordnet"],
                          a.zaehler["monitor_unbekannte_art"]), (2, 2, 1))
        self.assertEqual(a.protokoll, ())                                 # keine Telegramme im Protokoll

    def test_23_empfangene_unterscheidbar(self):
        self.d.knx_ereignis(versuch(1))
        self.d.knx_ereignis(empfang(ga="3/0/1", quelle="1.1.5", nutzdaten=DPTArray((0x80,))))
        aus, ein = self.monitor()
        self.assertEqual((aus.richtung, ein.richtung), (dg.AUSGEHEND, dg.EINGEHEND))
        self.assertEqual((ein.art, ein.quelle, ein.sendenr, ein.bezeichnung, ein.nutzdaten),
                         (dg.EMPFANGEN, "1.1.5", None, None, "0x80"))
        self.d.knx_ereignis(ergebnis(1))
        self.assertEqual([m.richtung for m in self.monitor()], [dg.AUSGEHEND, dg.EINGEHEND])   # kein Empfang

    def test_24_echo_und_ignoriert(self):
        self.d.knx_ereignis(empfang(art=dg.ECHO, quelle="1.1.250"))
        self.d.knx_ereignis(Ereignis(dg.IGNORIERT, 0.0, "eingehend", "3/0/3", "read", None, "1.1.5",
                                     text="nicht beantwortet"))
        echo, read = self.monitor()
        self.assertEqual((echo.art, echo.richtung, echo.quelle), (dg.ECHO, dg.EINGEHEND, "1.1.250"))
        self.assertEqual((read.art, read.dienst, read.nutzdaten, read.text), (dg.IGNORIERT, "read", None,
                                                                             "nicht beantwortet"))

    def test_25_kapazitaet(self):
        self.d.knx_ereignis(versuch(1))
        for i in range(502):
            self.d.knx_ereignis(empfang(ga=f"3/{i // 256}/{i % 256}"))
        a = self.d.abbild()
        self.assertEqual(len(a.monitor), 500)
        self.assertEqual(a.zaehler["monitor_verloren"], 3)
        self.assertEqual(a.monitor[0].ga, "3/0/2")                        # Versuch und zwei älteste entfernt
        self.d.knx_ereignis(ergebnis(1))                                  # Ergebnis zum entfernten Versuch
        a = self.d.abbild()
        self.assertEqual((len(a.monitor), a.zaehler["monitor_unzugeordnet"]), (500, 1))
        self.assertTrue(all(m.richtung == dg.EINGEHEND for m in a.monitor))

    def test_verbindung_und_fehlversuche_ins_protokoll(self):
        uhr = Uhr()
        d = Diagnose(uhr=uhr)
        d.knx_ereignis(Ereignis(dg.VERSUCH_FEHLGESCHLAGEN, text="KNX-Verbindungsversuch 1 fehlgeschlagen"))
        d.knx_ereignis(Ereignis(dg.VERBINDUNG, verbunden=True, text="KNX verbunden."))
        a = d.abbild()
        self.assertEqual([(e.stufe, e.text) for e in a.protokoll],
                         [(dg.FEHLER, "KNX-Verbindungsversuch 1 fehlgeschlagen"), (dg.HINWEIS, "KNX verbunden.")])
        self.assertEqual(dict(a.verbindungen), {"KNX": True})
        self.assertEqual(a.monitor, ())

    def test_vertraeglich_mit_echten_typen(self):
        from bridge import knx_kanal as kk
        from bridge import mqtt_kanal as mk
        for name in ("SENDEVERSUCH", "GESENDET", "SENDEFEHLER", "EMPFANGEN", "ECHO", "IGNORIERT", "VERBINDUNG",
                     "VERSUCH_FEHLGESCHLAGEN", "EINGEHEND", "AUSGEHEND"):
            self.assertEqual(getattr(dg, name), getattr(kk, name), name)
        self.assertEqual({f.name for f in dataclasses.fields(Ereignis)},
                         {f.name for f in dataclasses.fields(kk.KnxEreignis)})
        d = Diagnose(uhr=Uhr())
        d.knx_ereignis(kk.KnxEreignis(kk.SENDEVERSUCH, 0.0, kk.AUSGEHEND, "1/0/1", "write", DPTBinary(0), nr=1,
                                      befehl=Befehl("X")))
        d.knx_ereignis(kk.KnxEreignis(kk.GESENDET, 0.1, kk.AUSGEHEND, "1/0/1", "write", DPTBinary(0), nr=1))
        d.mqtt_zustand(mk.MqttZustand(False, 0.2, "MQTT-Verbindungsversuch 1 fehlgeschlagen: x"))
        d.mqtt_zustand(mk.MqttZustand(True, 0.3, "MQTT verbunden."))
        a = d.abbild()
        self.assertEqual((len(a.monitor), a.monitor[0].ergebnis, a.monitor[0].nutzdaten), (1, kk.GESENDET, "0"))
        self.assertEqual([e.quelle for e in a.protokoll], ["MQTT", "MQTT"])
        self.assertEqual(dict(a.verbindungen), {"MQTT": True})


# ------------------------------------------------------------------
# D5 Pfadbereinigung
# ------------------------------------------------------------------

class TestPfade(unittest.TestCase):
    def test_26_windows(self):
        faelle = {
            r"Datei C:\Users\linde\AppData\Local\Transferarbeit-GA\bridge\team1\bridge.json fehlt.":
                r"Datei …\bridge.json fehlt.",
            "Datei C:/Users/linde/x/bridge.json fehlt": "Datei …/bridge.json fehlt",
            r"Pfad 'C:\\Users\\linde\\x\\a.json' ungültig": r"Pfad '…\a.json' ungültig",
            r"Freigabe \\server\freigabe\ordner\b.json nicht lesbar": r"Freigabe …\b.json nicht lesbar",
            r"Laufwerk D:\ voll": "Laufwerk … voll",
            r"(C:\Temp\x.tmp)": r"(…\x.tmp)",
        }
        for roh, soll in faelle.items():
            with self.subTest(roh=roh):
                ist = pfade_entfernen(roh)
                self.assertEqual(ist, soll)
                self.assertNotIn("linde", ist)
                self.assertNotIn("Users", ist)

    def test_27_posix(self):
        faelle = {
            "Datei /home/max/projekt/bridge.json fehlt.": "Datei …/bridge.json fehlt.",
            "Fehler in /tmp/abc/": "Fehler in …/abc",
            "«/var/lib/x/y.db»": "«…/y.db»",
        }
        for roh, soll in faelle.items():
            with self.subTest(roh=roh):
                self.assertEqual(pfade_entfernen(roh), soll)

    def test_28_ohne_pfade_unveraendert(self):
        for text in ("Topic «B-TGA-23-T-a/team1/Halle/Licht_1/set» abgelehnt",
                     "Zuordnung «Licht» (Topic «Halle/Licht», GA 1/0/1, DPT 1.001): Wert 'xy' abgelehnt",
                     "Status auf …/status, QoS 1", "Broker mqtt://broker.test:1883 nicht erreichbar",
                     "Rate 20 Telegramme/s, Gültigkeit 2,0 s", "50 % / 100 %", "Endung /set fehlt",
                     "A/B-Test", ""):
            with self.subTest(text=text):
                self.assertEqual(pfade_entfernen(text), text)

    def test_29_bereits_bereinigt_bleibt(self):
        from bridge.aktive_konfig import ohne_pfad
        roh = r"Datei C:\Users\linde\AppData\Local\x\team1\aktive_konfiguration.json ungültig: Zeile 3"
        bereinigt = ohne_pfad(roh, r"C:\Users\linde\AppData\Local\x\team1\aktive_konfiguration.json")
        self.assertEqual(pfade_entfernen(bereinigt), bereinigt)          # Ausgabe von ohne_pfad bleibt
        einmal = pfade_entfernen(roh)
        self.assertEqual(pfade_entfernen(einmal), einmal)                 # idempotent
        self.assertIn("aktive_konfiguration.json ungültig: Zeile 3", einmal)

    def test_posix_korrektur(self):
        faelle = {
            "Ordner /tmp fehlt": "Ordner … fehlt",                                     # 1.
            "Rechte in /etc": "Rechte in …",                                           # 2.
            "Log /var/log/app.log voll": "Log …/app.log voll",                         # 3.
            "Datei /home/max/projekt/datei.json fehlt": "Datei …/datei.json fehlt",    # 4.
            "Ordner /tmp.": "Ordner ….",                                               # 9. Satzzeichen
            "(/etc), /var; /home!": "(…), …; …!",
            "/var/log/app.log.": "…/app.log.",
            "Wechsel nach /tmp/": "Wechsel nach …",
            "/Users": "…",
        }
        for roh, soll in faelle.items():
            with self.subTest(roh=roh):
                ist = pfade_entfernen(roh)
                self.assertEqual(ist, soll)
                self.assertEqual(pfade_entfernen(ist), ist)                            # 10. idempotent
        for text in ("Endung /set fehlt", "nur …/status abonniert", "Topic /status", "/set",   # 5., 6.
                     "Halle/Licht/set", "projekt/datei.json", "./x/y.json", "../a/b", "tmp/x", "var/log",   # 7.
                     "mqtt://broker.test:1883", "http://host/tmp/x", "mqtts://host/etc",          # 8.
                     "/tmpfile ist kein Wurzelordner", "/etcetera", "/tmp-x", "/tmp.bak", "GA 1/0/1"):
            with self.subTest(text=text):
                self.assertEqual(pfade_entfernen(text), text)

    def test_posix_wurzeln_vollstaendig_bereinigt(self):
        for wurzel in dg.POSIX_WURZELN:
            with self.subTest(wurzel=wurzel):
                self.assertEqual(pfade_entfernen(f"Pfad /{wurzel} fehlt."), "Pfad … fehlt.")
        self.assertNotIn("set", dg.POSIX_WURZELN)
        self.assertNotIn("status", dg.POSIX_WURZELN)

    def test_bekannte_pfade_und_diagnose(self):
        ordner = r"C:\Users\linde\AppData\Local\Transferarbeit-GA\bridge\team1"
        d = Diagnose(uhr=Uhr(), bekannte_pfade=(ordner,))
        e = d.eintragen(dg.FEHLER, "Konfig " + ordner, f"Datei {ordner}\\bridge.json fehlt",
                        kontext=ordner.replace("\\", "/") + "/x.json")
        self.assertEqual((e.quelle, e.text, e.kontext), ("Konfig …", r"Datei …\bridge.json fehlt", "…/x.json"))
        d.knx_ereignis(versuch(1))
        d.knx_ereignis(ergebnis(1, dg.SENDEFEHLER, text=r"Fehler bei C:\geheim\pfad\x.log"))
        self.assertEqual(d.abbild().monitor[0].text, r"Fehler bei …\x.log")


if __name__ == "__main__":
    unittest.main()

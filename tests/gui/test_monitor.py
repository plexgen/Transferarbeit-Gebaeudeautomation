"""
AP7.5e: KNX-Monitor der Oberfläche (bridge.gui.monitor).
- Reine Aufbereitung ohne Tk (AP7.5e1): Bezeichnungen, Zeilen, Abgleich nach nr, Verlustzähler.
- Monitoransicht mit echter Tk-Instanz (AP7.5e2); ohne Bildschirmsitzung ausdrücklich übersprungen.
Daten werden mit der echten Diagnose erzeugt (knx_ereignis mit lokal nachgebildeten KnxEreignis-Objekten, P11);
keine Verbindungen.
"""

import gc
import re
import time
import tkinter as tk
import unittest
from dataclasses import dataclass, replace
from types import MappingProxyType

import _pfad  # noqa: F401
from bridge.diagnose import Diagnose, MonitorEintrag
from bridge.gui import monitor as mm
from bridge.gui.status import Zeitumrechnung
from bridge.vermittler import STAND_GESPEICHERT_NICHT_AKTIV, STAND_INKONSISTENT, STAND_VOLLSTAENDIG, KonfigurationsAbbild
from common import mapping

TEAM = 3


@dataclass(frozen=True)
class Ereignis:
    """Lokale Nachbildung von knx_kanal.KnxEreignis (nur die von der Diagnose gelesenen Attribute)."""
    art: str
    zeit: float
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


def eingang(zeit, ga, wert, art="empfangen", dienst="write", quelle="1.1.10"):
    return Ereignis(art, zeit, "eingehend", ga, dienst, wert, quelle)


def sendung(zeit, nr, ga, wert, bezeichnung):
    return Ereignis("sendeversuch", zeit, "ausgehend", ga, "write", wert, nr=nr, befehl=Befehl(bezeichnung))


def ergebnis(zeit, nr, art="gesendet"):
    return Ereignis(art, zeit, "ausgehend", nr=nr)


class Uhr:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


def zeittext(t):
    return f"t{t:.1f}"


def konfig(*zuordnungen):
    return mapping.MappingKonfiguration("K", TEAM, list(zuordnungen))


def z(bez, ga, aktiv=True, richtung="knx_zu_mqtt", topic=None):
    return mapping.Zuordnung(bez, topic or f"T/{bez.replace(' ', '_')}", ga, "1.001", richtung, None, aktiv)


class TestBezeichnungen(unittest.TestCase):
    def test_ga_bezeichnungen_normalisiert_und_in_dateireihenfolge(self):
        k = konfig(z("Licht Büro", "01/0/001"), z("Licht Büro Status", "1/0/1", richtung="mqtt_zu_knx"),
                   z("Alt", "1/0/1", aktiv=False), z("Dimmer", "1/2/3"))
        self.assertEqual(mm.ga_bezeichnungen(k), {"1/0/1": "Licht Büro, Licht Büro Status, Alt (inaktiv)",
                                                  "1/2/3": "Dimmer"})
        self.assertEqual(mm.ga_bezeichnungen(None), {})

    def test_nur_bei_bekannter_konfiguration(self):
        k = konfig(z("Licht", "1/0/1"))
        abbild = lambda **kw: KonfigurationsAbbild(**{"konfiguration": k, "herkunft": None, "bekannt": True,
                                                      "stand": STAND_VOLLSTAENDIG, **kw})
        self.assertEqual(mm.bezeichnungen_aus(abbild()), {"1/0/1": "Licht"})
        self.assertEqual(mm.bezeichnungen_aus(abbild(stand=STAND_GESPEICHERT_NICHT_AKTIV)), {"1/0/1": "Licht"})
        self.assertEqual(mm.bezeichnungen_aus(abbild(bekannt=False)), {})            # keine erfundenen Namen
        self.assertEqual(mm.bezeichnungen_aus(abbild(stand=STAND_INKONSISTENT)), {})
        self.assertEqual(mm.bezeichnungen_aus(abbild(konfiguration=None)), {})
        self.assertEqual(mm.bezeichnungen_aus(None), {})

    def test_konfiguration_wird_nicht_veraendert(self):
        k = konfig(z("Licht", "01/0/1"))
        vorher = k.als_dict()
        mm.ga_bezeichnungen(k)
        self.assertEqual(k.als_dict(), vorher)


class TestZeilen(unittest.TestCase):
    def setUp(self):
        self.uhr = Uhr()
        self.d = Diagnose(uhr=self.uhr)

    def test_eingehend_mit_bezeichnung_und_rohen_nutzdaten(self):
        self.d.knx_ereignis(eingang(5.0, "1/0/1", True))
        self.d.knx_ereignis(eingang(6.0, "1/2/3", (0x4C,), dienst="response", quelle="1.1.20"))
        self.d.knx_ereignis(eingang(7.0, "9/0/9", None, art="ignoriert", dienst="read", quelle="1.1.30"))
        m = self.d.abbild().monitor
        bez = {"1/0/1": "Licht Büro"}
        self.assertEqual(mm.zeile(m[0], zeittext, bez),
                         ("t5.0", "← eingehend", "empfangen", "1/0/1", "write", "1", "1.1.10 · Licht Büro"))
        self.assertEqual(mm.zeile(m[1], zeittext, bez)[2:], ("empfangen", "1/2/3", "response", "0x4C", "1.1.20"))
        self.assertEqual(mm.zeile(m[2], zeittext, bez)[2:], ("ignoriert", "9/0/9", "read", "–", "1.1.30"))
        self.assertEqual([mm.tag(e) for e in m], [mm.TAG_EINGEHEND, mm.TAG_EINGEHEND, mm.TAG_NEBEN])

    def test_echo(self):
        self.d.knx_ereignis(eingang(5.0, "1/0/1", False, art="echo", quelle="15.15.250"))
        (e,) = self.d.abbild().monitor
        self.assertEqual(mm.art_text(e), "Echo (eigene Adresse)")
        self.assertEqual(mm.tag(e), mm.TAG_NEBEN)

    def test_ausgehend_offen_gesendet_sendefehler(self):
        self.d.knx_ereignis(sendung(5.0, 1, "1/0/1", True, "Licht Büro"))
        self.d.knx_ereignis(sendung(5.5, 2, "1/0/2", False, "Licht Halle"))
        (a, b) = self.d.abbild().monitor
        self.assertEqual(mm.zeile(a, zeittext, {"1/0/1": "nicht verwendet"}),
                         ("t5.0", "→ ausgehend", mm.TEXT_OFFEN, "1/0/1", "write", "1", "Licht Büro"))
        self.d.knx_ereignis(ergebnis(6.0, 1))
        self.d.knx_ereignis(ergebnis(6.1, 2, "sendefehler"))
        (a, b) = self.d.abbild().monitor
        self.assertEqual((mm.art_text(a), mm.tag(a)), ("gesendet", mm.TAG_AUSGEHEND))
        self.assertEqual((mm.art_text(b), mm.tag(b)), ("Sendefehler", mm.TAG_FEHLER))


class TestAbgleich(unittest.TestCase):
    def setUp(self):
        self.uhr = Uhr()
        self.d = Diagnose(uhr=self.uhr, monitor_max=5)

    def test_neu_geaendert_entfernt(self):
        for i in range(3):
            self.d.knx_ereignis(eingang(float(i), "1/0/1", i))
        self.d.knx_ereignis(sendung(3.0, 7, "1/0/2", 1, "Licht"))
        m1 = self.d.abbild().monitor
        a = mm.abgleichen({}, m1)
        self.assertEqual(([e.nr for e in a.neu], a.geaendert, a.entfernt), ([1, 2, 3, 4], (), ()))
        angezeigt = {e.nr: e for e in m1}
        self.assertTrue(mm.abgleichen(angezeigt, self.d.abbild().monitor).leer)      # nichts geändert
        self.d.knx_ereignis(ergebnis(4.0, 7))                                        # nachträgliches Ergebnis
        a = mm.abgleichen(angezeigt, self.d.abbild().monitor)
        self.assertEqual(([e.nr for e in a.neu], [e.nr for e in a.geaendert], a.entfernt), ([], [4], ()))
        self.assertEqual(a.geaendert[0].ergebnis, "gesendet")
        angezeigt[4] = a.geaendert[0]
        for i in range(3):                                                           # Ringpuffer (5) läuft über
            self.d.knx_ereignis(eingang(10.0 + i, "1/0/3", i))
        b = self.d.abbild()
        a = mm.abgleichen(angezeigt, b.monitor)
        self.assertEqual(([e.nr for e in a.neu], a.geaendert, a.entfernt), ([5, 6, 7], (), (1, 2)))
        self.assertEqual(mm.verloren(b), 2)

    def test_ansicht_leeren_und_obergrenze(self):
        for i in range(5):
            self.d.knx_ereignis(eingang(float(i), "1/0/1", i))
        m = self.d.abbild().monitor
        a = mm.abgleichen({}, m, ab_nr=3)                                            # nach «Ansicht leeren» bei nr 3
        self.assertEqual([e.nr for e in a.neu], [4, 5])
        a = mm.abgleichen({1: m[0], 2: m[1]}, m, hoechstens=2)                       # nur die neuesten 2
        self.assertEqual(([e.nr for e in a.neu], a.entfernt), ([4, 5], (1, 2)))

    def test_robust_bei_fehlenden_daten(self):
        self.assertTrue(mm.abgleichen({}, None).leer)
        self.assertTrue(mm.abgleichen({}, (object(),)).leer)                        # ohne nr: übergangen
        self.assertEqual(mm.abgleichen({9: object()}, ()).entfernt, (9,))
        self.assertEqual(mm.verloren(None), 0)
        self.assertEqual(mm.verloren(type("A", (), {"zaehler": MappingProxyType({})})()), 0)

    def test_eintraege_sind_unveraenderlich_und_vergleichbar(self):
        e = MonitorEintrag(nr=1, zeit=0.0, richtung="ausgehend", art="sendeversuch", ga="1/0/1", dienst="write",
                           nutzdaten="1", quelle=None, sendenr=1)
        self.assertEqual(e, replace(e))
        self.assertNotEqual(e, replace(e, ergebnis="gesendet"))


# ------------------------------------------------------------------
# Monitoransicht mit echter Tk-Instanz (AP7.5e2)
# ------------------------------------------------------------------

try:
    _probe = tk.Tk()
    _probe.destroy()
    TK_GRUND = ""
except tk.TclError as _e:
    TK_GRUND = f"keine Tk-Bildschirmsitzung: {_e}"


def kabbild(*zuordnungen, bekannt=True):
    return KonfigurationsAbbild(konfiguration=konfig(*zuordnungen), herkunft=None, bekannt=bekannt,
                                stand=STAND_VOLLSTAENDIG)


@unittest.skipIf(TK_GRUND, TK_GRUND)
class TestAnsicht(unittest.TestCase):
    def setUp(self):
        gc.collect()                                                   # Tk-Reste früherer Tests im Hauptthread
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self._zerstoeren)
        self.uhr = Uhr()
        self.d = Diagnose(uhr=self.uhr)
        self.a = mm.Monitoransicht(self.root, zeittext)
        self.a.rahmen.grid(sticky="nsew")

    def _zerstoeren(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass
        gc.collect()

    def eingaenge(self, n, ga="1/0/1", start=0):
        for i in range(start, start + n):
            self.d.knx_ereignis(eingang(float(i), ga, i % 256))

    def test_neueste_oben_und_inhalt(self):
        self.a.aktualisieren(None)
        self.assertEqual(self.a.infotext, "Noch keine Diagnosedaten.")
        self.eingaenge(3)
        self.a.aktualisieren(self.d.abbild(), kabbild(z("Licht Büro", "1/0/1")))
        self.assertEqual([r[0] for r in self.a.zeilen()], ["t2.0", "t1.0", "t0.0"])      # neueste oben
        self.assertEqual(self.a.zeilen()[0], ("t2.0", "← eingehend", "empfangen", "1/0/1", "write", "2",
                                              "1.1.10 · Licht Büro"))
        self.assertEqual(self.a.tabelle.get_children()[0], "3")                         # Zeilen-ID = nr
        self.assertIn("3 Einträge (neueste oben)", self.a.infotext)
        self.assertIn("verloren im Ringpuffer der Diagnose: 0", self.a.infotext)

    def test_gleiches_abbild_keine_aenderung(self):
        self.eingaenge(5)
        for _ in range(4):
            self.a.aktualisieren(self.d.abbild())
        self.assertEqual(self.a.aktualisierungen, 1)

    def test_ergebnis_wird_an_ort_und_stelle_nachgefuehrt(self):
        self.d.knx_ereignis(sendung(1.0, 1, "1/0/2", True, "Licht Halle"))
        self.eingaenge(2, start=2)
        self.a.aktualisieren(self.d.abbild())
        ids = self.a.tabelle.get_children()
        self.assertEqual(self.a.tabelle.set("1", "art"), mm.TEXT_OFFEN)
        self.d.knx_ereignis(ergebnis(5.0, 1, "sendefehler"))
        self.a.aktualisieren(self.d.abbild())
        self.assertEqual(self.a.tabelle.get_children(), ids)                           # gleiche Zeilen, gleiche Reihenfolge
        self.assertEqual(self.a.tabelle.set("1", "art"), "Sendefehler")
        self.assertEqual(list(self.a.tabelle.item("1", "tags")), [mm.TAG_FEHLER])

    def test_ringpuffer_ueberlauf_und_verlust(self):
        d = Diagnose(uhr=self.uhr, monitor_max=10)
        for i in range(10):
            d.knx_ereignis(eingang(float(i), "1/0/1", i))
        self.a.aktualisieren(d.abbild())
        for i in range(10, 14):
            d.knx_ereignis(eingang(float(i), "1/0/1", i))
        self.a.aktualisieren(d.abbild())
        self.assertEqual(len(self.a.zeilen()), 10)
        self.assertFalse(self.a.tabelle.exists("1"))
        self.assertEqual(self.a.tabelle.get_children()[0], "14")
        self.assertIn("verloren im Ringpuffer der Diagnose: 4", self.a.infotext)

    def test_fuenfhundert_eintraege_und_obergrenze(self):
        self.eingaenge(500)
        beginn = time.perf_counter()
        self.a.aktualisieren(self.d.abbild())
        self.root.update()
        dauer = time.perf_counter() - beginn
        self.assertEqual(len(self.a.zeilen()), 500)
        self.assertLess(dauer, 2.0)
        self.eingaenge(50, start=500)                                                  # Diagnose verliert 50
        beginn = time.perf_counter()
        self.a.aktualisieren(self.d.abbild())
        self.root.update()
        self.assertLess(time.perf_counter() - beginn, 1.0)
        self.assertEqual(len(self.a.zeilen()), 500)
        self.assertEqual(self.a.zeilen()[0][0], "t549.0")

    def test_pause_und_fortsetzen(self):
        self.eingaenge(2)
        self.a.aktualisieren(self.d.abbild())
        self.a.pause_umschalten()
        self.assertEqual(self.a.knopf_pause.cget("text"), "Fortsetzen")
        self.eingaenge(3, start=2)
        abbild = self.d.abbild()
        self.a.aktualisieren(abbild)
        self.assertEqual(len(self.a.zeilen()), 2)                                      # Anzeige steht
        self.assertIn("ANGEHALTEN", self.a.infotext)
        self.assertEqual(len(self.d.abbild().monitor), 5)                              # Diagnose läuft weiter
        self.a.pause_umschalten()
        self.a.aktualisieren(self.d.abbild())
        self.assertEqual(len(self.a.zeilen()), 5)
        self.assertEqual(self.a.knopf_pause.cget("text"), "Anhalten")
        self.assertNotIn("ANGEHALTEN", self.a.infotext)

    def test_ansicht_leeren_veraendert_die_diagnose_nicht(self):
        self.eingaenge(4)
        self.a.aktualisieren(self.d.abbild())
        vorher = self.d.abbild()
        self.a.knopf_leeren.invoke()
        self.assertEqual(self.a.zeilen(), [])
        nachher = self.d.abbild()
        self.assertEqual((nachher.monitor, dict(nachher.zaehler)), (vorher.monitor, dict(vorher.zaehler)))
        self.a.aktualisieren(nachher)
        self.assertEqual(self.a.zeilen(), [])                                          # bisherige bleiben aus
        self.eingaenge(1, start=4)
        self.a.aktualisieren(self.d.abbild())
        self.assertEqual([r[0] for r in self.a.zeilen()], ["t4.0"])
        self.assertIn("Ansicht geleert bis Nr. 4", self.a.infotext)

    def test_bezeichnungen_folgen_der_aktiven_konfiguration(self):
        self.eingaenge(1)
        self.a.aktualisieren(self.d.abbild(), kabbild(z("Licht Büro", "1/0/1")))
        self.assertEqual(self.a.tabelle.set("1", "quelle"), "1.1.10 · Licht Büro")
        self.a.aktualisieren(self.d.abbild(), False)                                   # nicht gelesen: unverändert
        self.assertEqual(self.a.tabelle.set("1", "quelle"), "1.1.10 · Licht Büro")
        self.a.aktualisieren(self.d.abbild(), kabbild(z("Licht Halle", "1/0/1")))
        self.assertEqual(self.a.tabelle.set("1", "quelle"), "1.1.10 · Licht Halle")
        self.a.aktualisieren(self.d.abbild(), kabbild(z("Licht Halle", "1/0/1"), bekannt=False))
        self.assertEqual(self.a.tabelle.set("1", "quelle"), "1.1.10")                 # unbekannt: keine Namen
        self.a.aktualisieren(self.d.abbild(), None)
        self.assertEqual(self.a.tabelle.set("1", "quelle"), "1.1.10")

    def test_auswahl_bleibt_und_bildlauf_nur_ohne_auswahl(self):
        self.a.rahmen.pack(fill="both", expand=True)
        self.root.deiconify()
        self.root.geometry("800x300")
        self.eingaenge(100)
        self.a.aktualisieren(self.d.abbild())
        self.root.update()
        self.a.tabelle.yview_moveto(0.5)                                               # nach unten gerollt
        self.root.update()
        self.eingaenge(3, start=100)
        self.a.aktualisieren(self.d.abbild())                                          # ohne Auswahl → nach oben
        self.root.update()
        self.assertEqual(self.a.tabelle.yview()[0], 0.0)
        self.a.tabelle.selection_set("60")
        self.a.tabelle.see("60")
        self.root.update()
        oben_vorher = self.a.tabelle.yview()[0]
        self.eingaenge(5, start=103)
        self.a.aktualisieren(self.d.abbild())
        self.root.update()
        self.assertEqual(self.a.tabelle.selection(), ("60",))                          # Auswahl bleibt
        self.assertNotEqual(self.a.tabelle.yview()[0], 0.0)                            # kein Sprung nach oben
        self.assertGreater(self.a.tabelle.yview()[0], oben_vorher - 0.02)
        self.assertTrue(self.a.tabelle.bbox("60"))                                     # ausgewählte Zeile sichtbar

    def test_echte_zeitumrechnung(self):
        a = mm.Monitoransicht(self.root, Zeitumrechnung().text)
        self.d.knx_ereignis(eingang(time.monotonic(), "1/0/1", 1))
        a.aktualisieren(self.d.abbild())
        self.assertRegex(a.zeilen()[0][0], re.compile(r"^\d\d:\d\d:\d\d$"))


if __name__ == "__main__":
    unittest.main()

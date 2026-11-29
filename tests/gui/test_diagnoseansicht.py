"""
AP7.5e3: Reiter «Diagnose» (bridge.gui.diagnoseansicht).
Reine Aufbereitung ohne Tk und Ansicht mit echter Tk-Instanz (ohne Bildschirmsitzung ausdrücklich übersprungen).
Daten aus der echten Diagnose (eintragen, Zusammenfassung, Verbindungsereignisse, Komponentenzähler); keine Verbindungen.
"""

import gc
import tkinter as tk
import unittest
from dataclasses import dataclass

import _pfad  # noqa: F401
from bridge.diagnose import FEHLER, HINWEIS, Diagnose
from bridge.gui import diagnoseansicht as dm
from bridge.gui import status as st


class Uhr:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


@dataclass(frozen=True)
class Verbindungsereignis:
    """Lokale Nachbildung eines KnxEreignis der Art «verbindung» (P11)."""
    verbunden: bool
    text: str
    art: str = "verbindung"


def zeittext(t):
    return f"t{t:.0f}"


def diagnose_mit_daten(uhr):
    d = Diagnose(uhr=uhr, protokoll_max=50)
    d.knx_ereignis(Verbindungsereignis(True, "KNX verbunden."))
    d.verbindung("MQTT", False)
    d.komponente("knx", {"verbunden": True, "versuche": 3, "verbindungen": 2})
    d.komponente("mqtt", {"verbunden": 0, "erstverbindung_fehlgeschlagen": 2, "empfangen": 0})
    d.komponente("sendewerk", {"wartend": 4, "ausgefuehrt": 10, "sendefehler": 1, "abgelaufen": 0})
    d.komponente("vermittler", {"mqtt_eingaenge": 7, "rueckruf_fehler": 0, "befehle_abgelehnt": 2})
    uhr.t += 1
    d.eintragen(FEHLER, "MQTT", "MQTT-Verbindungsversuch 1 fehlgeschlagen", gruppe="verbindungsversuch")
    for i in range(3):                                                 # Massenmeldung → Zusammenfassung
        d.eintragen(FEHLER, "Vermittler", f"Topic unbekannt ({i})", gruppe="mqtt:x", kontext="Topic «x»")
    uhr.t += 2
    d.fortschreiben()
    d.eintragen(HINWEIS, "Lebenszyklus", "Bridge Team 3 gestartet.")
    return d


class TestAufbereitung(unittest.TestCase):
    def setUp(self):
        self.uhr = Uhr()
        self.d = diagnose_mit_daten(self.uhr)
        self.abbild = self.d.abbild()

    def test_protokollzeilen_und_zusammenfassung(self):
        zeilen = [(dm.protokoll_zeile(e, zeittext), dm.protokoll_tag(e)) for e in self.abbild.protokoll]
        texte = [z[0][3] for z in zeilen]
        self.assertIn("KNX verbunden.", texte)
        self.assertIn("Topic unbekannt (0)", texte)                                   # erste Meldung einzeln
        zusammen = [z for z in zeilen if z[0][3].startswith("Σ 2: ")]
        self.assertEqual(len(zusammen), 1)                                             # die zwei weiteren gezählt
        self.assertEqual(zusammen[0][0][4], "Topic «x»")
        self.assertEqual(zusammen[0][1], dm.TAG_FEHLER)                                # Stufe Fehler hat Vorrang
        einzel = next(z for z in zeilen if z[0][3] == "Bridge Team 3 gestartet.")
        self.assertEqual((einzel[0][1], einzel[0][4], einzel[1]), ("Hinweis", "–", dm.TAG_HINWEIS))

    def test_verbindungen_wie_statusbereich(self):
        v = dict((n, (z, d)) for n, z, d in dm.verbindungen(self.abbild))
        self.assertEqual(v["KNX"][0], st.knx_status(self.abbild).zustand)
        self.assertEqual(v["KNX"], (st.VERBUNDEN, "2 Verbindung(en) seit dem Start"))
        self.assertEqual(v["MQTT"][0], st.VERBINDET)
        self.assertIn("Erstverbindung, 2 Fehlversuche", v["MQTT"][1])
        self.assertIn("letzte Fehlermeldung", v["MQTT"][1])
        self.assertEqual([z for _, z, _ in dm.verbindungen(None)], [st.UNBEKANNT, st.UNBEKANNT])

    def test_zaehler_alle_vorhandenen_und_hervorhebung(self):
        w = dm.zaehlerwerte(self.abbild)
        self.assertEqual(list(w), ["diagnose", "vermittler", "sendewerk", "mqtt", "knx"])
        sendewerk = {n: (v, a) for n, v, a in w["sendewerk"]}
        self.assertEqual(sendewerk["wartend"], ("4", False))
        self.assertEqual(sendewerk["sendefehler"], ("1", True))
        self.assertEqual(sendewerk["abgelaufen"], ("0", False))                        # 0: nicht hervorgehoben
        self.assertEqual({n: a for n, _, a in w["vermittler"]}["befehle_abgelehnt"], True)
        self.assertEqual({n: v for n, v, _ in w["knx"]}["verbunden"], "True")
        diagnose = {n: v for n, v, _ in w["diagnose"]}
        self.assertEqual(set(diagnose), set(self.abbild.zaehler))                      # nichts erfunden, nichts fehlt
        self.assertEqual(dm.zaehlerwerte(None), {})

    def test_uebersicht(self):
        u = dm.uebersicht(self.abbild)
        self.assertIn(f"Protokoll: {len(self.abbild.protokoll)} Einträge", u)
        self.assertIn("Sendewerk wartend: 4", u)
        self.assertEqual(dm.uebersicht(None), "Noch keine Diagnosedaten.")


try:
    _probe = tk.Tk()
    _probe.destroy()
    TK_GRUND = ""
except tk.TclError as _e:
    TK_GRUND = f"keine Tk-Bildschirmsitzung: {_e}"


@unittest.skipIf(TK_GRUND, TK_GRUND)
class TestAnsicht(unittest.TestCase):
    def setUp(self):
        gc.collect()
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self._zerstoeren)
        self.uhr = Uhr()
        self.d = diagnose_mit_daten(self.uhr)
        self.a = dm.Diagnoseansicht(self.root, zeittext)
        self.a.rahmen.grid(sticky="nsew")

    def _zerstoeren(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass
        gc.collect()

    def test_start_ohne_daten(self):
        self.assertEqual(self.a.uebersicht.cget("text"), "Noch keine Diagnosedaten.")
        self.assertEqual(self.a.verbindung_label["KNX"][0].cget("text"), st.UNBEKANNT)
        self.assertEqual(self.a.protokollzeilen(), [])

    def test_anzeige_und_neueste_oben(self):
        self.a.aktualisieren(self.d.abbild())
        zeilen = self.a.protokollzeilen()
        self.assertEqual(zeilen[0][3], "Bridge Team 3 gestartet.")                    # neueste oben
        self.assertEqual(len(zeilen), len(self.d.abbild().protokoll))
        self.assertEqual(self.a.verbindung_label["KNX"][0].cget("text"), st.VERBUNDEN)
        self.assertEqual(str(self.a.verbindung_label["MQTT"][0].cget("foreground")),
                         dm.Diagnoseansicht.FARBE_ZUSTAND[st.VERBINDET])
        self.assertEqual(self.a.zaehlerwert("sendewerk", "wartend"), "4")
        self.assertEqual(list(self.a.zaehler.item("z:sendewerk:sendefehler", "tags")), [dm.TAG_AUFFAELLIG])
        fehlerzeile = next(i for i in self.a.protokoll.get_children()
                           if self.a.protokoll.set(i, "text").startswith("Σ 2: "))
        self.assertEqual(list(self.a.protokoll.item(fehlerzeile, "tags")), [dm.TAG_FEHLER])

    def test_nur_aenderungen_werden_gesetzt(self):
        self.a.aktualisieren(self.d.abbild())
        ids, vorher = self.a.protokoll.get_children(), self.a.aktualisierungen
        for _ in range(3):
            self.a.aktualisieren(self.d.abbild())
        self.assertEqual((self.a.protokoll.get_children(), self.a.aktualisierungen), (ids, vorher))
        self.d.komponente("sendewerk", {"wartend": 0, "ausgefuehrt": 14, "sendefehler": 1, "abgelaufen": 0})
        self.d.eintragen(HINWEIS, "KNX", "neu")
        self.a.aktualisieren(self.d.abbild())
        self.assertEqual(self.a.zaehlerwert("sendewerk", "wartend"), "0")
        self.assertEqual(self.a.protokollzeilen()[0][3], "neu")
        self.assertEqual(self.a.protokoll.get_children()[1:], ids)                    # bestehende Zeilen unverändert

    def test_ringpuffer_des_protokolls(self):
        self.a.aktualisieren(self.d.abbild())
        for i in range(60):                                                            # protokoll_max=50
            self.d.eintragen(HINWEIS, "Test", f"Meldung {i}", gruppe=f"g{i}")
        abbild = self.d.abbild()
        self.a.aktualisieren(abbild)
        self.assertEqual(len(self.a.protokollzeilen()), 50)
        self.assertEqual(self.a.protokollzeilen()[0][3], "Meldung 59")
        self.assertGreater(abbild.zaehler["protokoll_verloren"], 0)
        self.assertIn(f"verloren: {abbild.zaehler['protokoll_verloren']}", self.a.uebersicht.cget("text"))
        self.assertEqual(list(self.a.zaehler.item("z:diagnose:protokoll_verloren", "tags")), [dm.TAG_AUFFAELLIG])

    def test_diagnose_wird_nicht_veraendert(self):
        vorher = self.d.abbild()
        self.a.aktualisieren(vorher)
        nachher = self.d.abbild()
        self.assertEqual((nachher.protokoll, dict(nachher.zaehler), dict(nachher.komponenten)),
                         (vorher.protokoll, dict(vorher.zaehler), dict(vorher.komponenten)))


if __name__ == "__main__":
    unittest.main()

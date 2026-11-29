"""
AP7.5d: Übernahme einer Mapping-Datei über die Oberfläche (bridge.gui.uebernahme, Einbindung in bridge.gui.fenster).

- Reine Auswertung ohne Tk: alle Fälle des Wechselergebnisses, Abbruch, Ausnahme, Kürzung, Pfadvergleich.
- Steuerung mit echter Tk-Instanz und lokalen Fakes (P11): Dialoge eingespeist, Future aus einem Fake-Worker-Thread.
- Hauptfenster: Freigabe nach Phase, Beenden während einer Übernahme, keine Tk-Zugriffe nach destroy.
- Integration ohne Netzwerk: echter Vermittler, echte AktiveKonfiguration (temporärer Ordner), echte Engine,
  echtes Sendewerk, echte Diagnose; KNX-Schleife als asyncio-Schleife im eigenen Thread, Fake-Kanäle.
Tk-Tests werden ohne Bildschirmsitzung ausdrücklich übersprungen (nicht als bestanden gewertet).
"""

import asyncio
import concurrent.futures
import gc
import hashlib
import json
import os
import tempfile
import threading
import time
import tkinter as tk
import types
import unittest
import weakref
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from unittest import mock

import _pfad  # noqa: F401
from bridge.aktive_konfig import AktiveKonfiguration, Uebernahme
from bridge.diagnose import Diagnose, DiagnoseAbbild
from bridge.engine import EngineTabelle, MappingEngine
from bridge.gui import fenster as fm
from bridge.gui import uebernahme as um
from bridge.sendewerk import Sendewerk
from bridge.vermittler import (TEXT_INKONSISTENT, TEXT_UNVOLLSTAENDIG, Vermittler, Wechselergebnis,
                               sendewerk_melder)
from common import import_export as ie
from common import konfiguration as konf
from common import mapping

TEAM = 3

try:
    _probe = tk.Tk()
    _probe.destroy()
    TK_GRUND = ""
except tk.TclError as e:
    TK_GRUND = f"keine Tk-Bildschirmsitzung: {e}"


def ergebnis(ok, aktiv, gespeichert, fehler=(), hinweise=(), name="Konfiguration B", anzahl=2):
    u = Uebernahme(ok=gespeichert, fehler=(), hinweise=tuple(hinweise), name=name, anzahl=anzahl,
                   dateiname="b.json")
    return Wechselergebnis(ok=ok, aktiv=aktiv, gespeichert=gespeichert, abos_vollstaendig=ok, fehler=fehler,
                           hinweise=hinweise, uebernahme=u)


def fertig(wert):
    f = concurrent.futures.Future()
    f.set_result(wert)
    return f


def pumpen(root, bedingung, timeout=5.0):
    ende = time.monotonic() + timeout
    while not bedingung() and time.monotonic() < ende:
        root.update()
        time.sleep(0.005)
    return bedingung()


# ------------------------------------------------------------------
# Reine Auswertung
# ------------------------------------------------------------------

class TestAuswertung(unittest.TestCase):
    def test_7_erfolg(self):
        a = um.auswerten(fertig(ergebnis(True, True, True)))
        self.assertEqual((a.stufe, a.titel, a.dialog), (um.ERFOLG, "Mapping-Datei übernommen", False))
        self.assertEqual(a.zeilen, ("Die Konfiguration «Konfiguration B» mit 2 Zuordnungen ist aktiv und gespeichert.",))
        eins = um.aus_ergebnis(ergebnis(True, True, True, anzahl=1))
        self.assertIn("mit 1 Zuordnung ist", eins.zeilen[0])
        mit_h1 = um.aus_ergebnis(ergebnis(True, True, True, hinweise=("Hinweis: Topic «A»: …",)))
        self.assertEqual(mit_h1.zeilen[1], "Hinweis: Topic «A»: …")
        viele_h1 = um.aus_ergebnis(ergebnis(True, True, True, hinweise=[f"Hinweis {i}" for i in range(4)]))
        self.assertTrue(viele_h1.dialog)                                           # alle Hinweise lesbar

    def test_8_abgelehnt(self):
        a = um.aus_ergebnis(ergebnis(False, False, False, fehler=("Mapping gehört zu Team 4, diese Bridge ist Team 3.",)))
        self.assertEqual((a.stufe, a.titel, a.dialog), (um.FEHLER, "Mapping-Datei abgelehnt", True))
        self.assertEqual(a.zeilen, (um.TEXT_ABGELEHNT, "Mapping gehört zu Team 4, diese Bridge ist Team 3."))
        self.assertEqual(um.TEXT_ABGELEHNT,
                         "Die Datei wurde abgelehnt. Die bisherige Konfiguration bleibt aktiv und gespeichert.")

    # Wortlaut aus bridge.aktive_konfig (Schritt 7 scheitert nach dem Speichern), unverändert übernommen
    KERN_GESPEICHERT = ("Die neue Konfiguration wurde gespeichert, ist aber nicht aktiv; die bisherige Engine-Tabelle "
                        "bleibt in Betrieb. Nach einem Neustart wird die gespeicherte Konfiguration geladen.")

    def test_speicherstand_unklar_bei_widerspruechlicher_meldung(self):
        a = um.aus_ergebnis(ergebnis(False, False, False, fehler=("Unerwarteter Fehler beim Aktivieren: TypeError: x",
                                                                  self.KERN_GESPEICHERT)))
        self.assertEqual((a.stufe, a.titel, a.dialog),
                         (um.WARNUNG, "Übernahme nicht abgeschlossen – Speicherzustand unklar", True))   # 1.
        self.assertEqual(a.zeilen[0], um.TEXT_SPEICHERSTAND_UNKLAR)
        self.assertIn("nicht eindeutig", a.zeilen[0])
        self.assertNotIn(um.TEXT_ABGELEHNT, a.text)                                # 2.
        for falsch in ("bleibt aktiv und gespeichert", "nicht gespeichert", "wurde abgelehnt", "übernommen"):
            self.assertNotIn(falsch, a.text)                                        # 2./3. keine Zustandsaussage
        self.assertEqual(a.zeilen[1:], ("Unerwarteter Fehler beim Aktivieren: TypeError: x", self.KERN_GESPEICHERT))  # 4.

    def test_normale_ablehnung_unveraendert(self):
        for fehler in (("Mapping gehört zu Team 4, diese Bridge ist Team 3.",),
                       ("Speichern fehlgeschlagen: aktive_konfiguration.json (Zugriff verweigert)",
                        "Die bisherige Konfiguration bleibt aktiv und gespeichert."),     # Schritt 6 (enthält «gespeichert»)
                       ("Der Vermittler ist gestoppt.",)):
            with self.subTest(fehler=fehler):
                a = um.aus_ergebnis(ergebnis(False, False, False, fehler=fehler))
                self.assertEqual((a.stufe, a.titel), (um.FEHLER, "Mapping-Datei abgelehnt"))
                self.assertEqual(a.zeilen, (um.TEXT_ABGELEHNT,) + fehler)
        # Marke nur im Ablehnungszweig: mit gespeichert=True bleibt «Gespeichert, aber nicht aktiv»
        b = um.aus_ergebnis(ergebnis(False, False, True, fehler=(self.KERN_GESPEICHERT,)))
        self.assertEqual(b.titel, "Gespeichert, aber nicht aktiv")

    def test_marke_stammt_aus_dem_kern(self):
        quelle = (_pfad.SRC / "bridge" / "aktive_konfig.py").read_text(encoding="utf-8")
        self.assertIn(um.MARKE_GESPEICHERT_NICHT_AKTIV, quelle)
        self.assertIn(um.MARKE_GESPEICHERT_NICHT_AKTIV, self.KERN_GESPEICHERT)

    def test_9_gespeichert_nicht_aktiv(self):
        a = um.aus_ergebnis(ergebnis(False, False, True, fehler=(TEXT_UNVOLLSTAENDIG, "keine Bestätigung …")))
        self.assertEqual((a.stufe, a.titel), (um.WARNUNG, "Gespeichert, aber nicht aktiv"))
        self.assertEqual(a.zeilen[:3], (um.TEXT_GESPEICHERT_NICHT_AKTIV, TEXT_UNVOLLSTAENDIG, "keine Bestätigung …"))
        self.assertNotIn(um.TEXT_ABGELEHNT, a.text)                                # keine gewöhnliche Ablehnung

    def test_10_aktiv_unvollstaendig(self):
        a = um.aus_ergebnis(ergebnis(False, True, True, fehler=("MQTT-Abos nicht vollständig gesetzt; …",),
                                     hinweise=("Hinweis: H1",)))
        self.assertEqual((a.stufe, a.titel), (um.WARNUNG, "Aktiv, aber nicht vollständig"))
        self.assertIn("bereits aktiv und gespeichert", a.zeilen[0])
        self.assertIn("MQTT-Abonnements oder der Tick", a.zeilen[0])
        self.assertEqual(a.zeilen[1:], ("MQTT-Abos nicht vollständig gesetzt; …", "Hinweis: H1"))

    def test_11_inkonsistent(self):
        a = um.aus_ergebnis(ergebnis(False, True, True, fehler=(TEXT_INKONSISTENT,)))
        self.assertEqual((a.stufe, a.titel, a.dialog), (um.FEHLER, "Konfigurationsstand nicht bestimmbar", True))
        self.assertIn("aktiv: ja, gespeichert: ja", a.text)
        for falsch in ("übernommen", "bleibt aktiv", "bisherige Konfiguration"):
            self.assertNotIn(falsch, a.text)

    def test_12_abgebrochen(self):
        f = concurrent.futures.Future()
        self.assertTrue(f.cancel())
        a = um.auswerten(f)
        self.assertEqual((a.stufe, a.titel), (um.WARNUNG, "Übernahme abgebrochen"))
        for falsch in ("wurde gespeichert", "bleibt aktiv", "ist aktiv"):
            self.assertNotIn(falsch, a.text)

    def test_13_ausnahme_ohne_pfad(self):
        pfad = r"C:\Daten\Kurs\team03_licht_v1.json"
        f = concurrent.futures.Future()
        f.set_exception(RuntimeError(f"kaputt beim Lesen von {pfad}"))
        a = um.auswerten(f, pfad)
        self.assertEqual((a.stufe, a.titel), (um.FEHLER, "Übernahme mit unerwartetem Fehler beendet"))
        self.assertEqual(a.zeilen[0], "RuntimeError: kaputt beim Lesen von team03_licht_v1.json")
        self.assertNotIn(r"C:\Daten", a.text)
        self.assertIn(um.TEXT_ZUSTAND_OFFEN, a.zeilen)

    def test_unerwartetes_ergebnis_und_nicht_fertig(self):
        self.assertEqual(um.auswerten(fertig("kein Ergebnis")).titel, "Unerwartetes Ergebnis der Übernahme")
        seltsam = um.aus_ergebnis(ergebnis(True, False, False))
        self.assertEqual(seltsam.stufe, um.FEHLER)
        self.assertIn("ok: ja, aktiv: nein, gespeichert: nein", seltsam.text)
        with self.assertRaises(ValueError):
            um.auswerten(concurrent.futures.Future())                              # nie blockierend warten

    def test_14_lange_fehlerliste(self):
        a = um.aus_ergebnis(ergebnis(False, False, False, fehler=[f"Zuordnung {i}: Fehler" for i in range(1, 26)]))
        self.assertEqual(len(a.zeilen), 1 + 10 + 1)
        self.assertEqual(a.zeilen[-1], "… und 15 weitere Meldungen")
        self.assertEqual(um.gekuerzt(["a"] * 11), ["a"] * 10 + ["… und 1 weitere Meldung"])
        self.assertEqual(um.gekuerzt(["a"] * 10), ["a"] * 10)

    def test_bestaetigungstext(self):
        pfad = str(Path(tempfile.gettempdir()) / "team03_licht_v1.json")
        t = um.bestaetigungstext(pfad, 3)
        for teil in ("für Team 3", "Datei: team03_licht_v1.json", f"Pfad: {pfad}",
                     "wird die laufende Konfiguration ersetzt", "Ablehnung bleibt die bisherige Konfiguration",
                     "gespeichert, aber noch nicht aktiv"):
            self.assertIn(teil, t)

    def test_4_aktive_datei_nach_pfad(self):
        tmp = tempfile.TemporaryDirectory(prefix="ap75d_")
        self.addCleanup(tmp.cleanup)
        ordner = Path(tmp.name)
        aktiv = ordner / "aktive_konfiguration.json"
        aktiv.write_text("{}", encoding="utf-8")
        (ordner / "kopie").mkdir()
        gleichnamig = ordner / "kopie" / "aktive_konfiguration.json"
        gleichnamig.write_text("{}", encoding="utf-8")
        self.assertTrue(um.ist_aktive_datei(str(aktiv), aktiv))
        self.assertTrue(um.ist_aktive_datei(str(aktiv).upper().replace("\\", "/"), aktiv))   # Schreibweise egal
        self.assertTrue(um.ist_aktive_datei(str(ordner / "kopie" / ".." / aktiv.name), aktiv))
        self.assertFalse(um.ist_aktive_datei(str(gleichnamig), aktiv))            # gleicher Name, andere Datei
        self.assertFalse(um.ist_aktive_datei(str(gleichnamig), ordner / "fehlt.json"))
        self.assertFalse(um.ist_aktive_datei("", aktiv))


# ------------------------------------------------------------------
# Steuerung mit echter Tk-Instanz
# ------------------------------------------------------------------

class FakeVermittler:
    """Nur konfiguration_uebernehmen (AP7.5d) sowie die lesenden Schnittstellen für das Hauptfenster."""

    def __init__(self):
        self.aufrufe, self.threads = [], set()
        self.futures = []
        self.ausnahme = None

    def konfiguration_uebernehmen(self, pfad):
        self.threads.add(threading.current_thread().name)
        self.aufrufe.append(pfad)
        if self.ausnahme is not None:
            raise self.ausnahme
        f = concurrent.futures.Future()
        self.futures.append(f)
        return f

    def abbild(self):
        return DiagnoseAbbild(zeit=time.monotonic(), protokoll=(), monitor=(), zaehler=MappingProxyType({}),
                              komponenten=MappingProxyType({}), verbindungen=MappingProxyType({}))

    def aktive_konfiguration(self):
        return None


def im_worker(future, wert=None, ausnahme=None, verzoegerung=0.05):
    """Setzt das Ergebnis wie der Worker des Vermittlers aus einem anderen Thread."""
    def lauf():
        time.sleep(verzoegerung)
        if ausnahme is not None:
            future.set_exception(ausnahme)
        else:
            future.set_result(wert)
    t = threading.Thread(target=lauf, name="fake-worker", daemon=True)
    t.start()
    return t


def aufraeumen_im_hauptthread():
    """
    Liegengebliebene Tk-Objekte früherer Tests (Referenzzyklen) hier im Hauptthread einsammeln, damit
    tkinter.Variable.__del__ nicht später in einem Worker- oder Schleifen-Thread läuft (dort wartet _tkinter bis zu
    1 s auf die Hauptschleife).
    """
    gc.collect()


@unittest.skipIf(TK_GRUND, TK_GRUND)
class TkBasis(unittest.TestCase):
    def setUp(self):
        aufraeumen_im_hauptthread()
        self.addCleanup(aufraeumen_im_hauptthread)               # zuletzt (LIFO)
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self._zerstoeren, self.root)
        tmp = tempfile.TemporaryDirectory(prefix="ap75d_gui_")
        self.addCleanup(tmp.cleanup)
        self.ordner = Path(tmp.name)
        self.aktiv = self.ordner / "aktive_konfiguration.json"
        self.aktiv.write_text('{"inhalt": "aktiv"}', encoding="utf-8")
        self.datei = self.ordner / "team03_licht_v1.json"
        self.datei.write_text("{}", encoding="utf-8")
        self.v = FakeVermittler()
        self.darf = True
        self.auswahl, self.antworten = [str(self.datei)], [True]
        self.gewaehlt_aus, self.fragen, self.meldungen, self.threads = [], [], [], set()
        self.s = um.Uebernahmesteuerung(
            self.root, team=TEAM, vermittler_geben=self._vermittler, aktive_datei_geben=self._aktive,
            darf_starten=self._darf, waehlen=self._waehlen, fragen=self._fragen, melden=self._melden, nachfrage_ms=10)
        self.s.rahmen.grid()
        self.addCleanup(self.s.anhalten)                        # wie das Hauptfenster: vor destroy (LIFO)

    @staticmethod
    def _zerstoeren(root):
        try:
            root.destroy()
        except tk.TclError:
            pass

    def _merken(self):
        self.threads.add(threading.current_thread().name)

    def _vermittler(self):
        self._merken()
        return self.v

    def _aktive(self):
        self._merken()
        return self.aktiv

    def _darf(self):
        self._merken()
        return self.darf

    def _waehlen(self, startordner):
        self._merken()
        self.gewaehlt_aus.append(startordner)
        return self.auswahl.pop(0) if self.auswahl else ""

    def _fragen(self, titel, text):
        self._merken()
        self.fragen.append((titel, text))
        return self.antworten.pop(0) if self.antworten else True

    def _melden(self, stufe, titel, text):
        self._merken()
        self.meldungen.append((stufe, titel, text))

    def abwarten(self):
        self.assertTrue(pumpen(self.root, lambda: self.s.future is None), "Ergebnis nicht abgeholt")


class TestSteuerung(TkBasis):
    def test_1_dialog_abgebrochen(self):
        for abbruch in ("", None, ()):
            with self.subTest(abbruch=abbruch):
                self.auswahl = [abbruch]
                self.s.ausloesen()
                self.assertEqual(self.v.aufrufe, [])
                self.assertEqual(self.fragen, [])
                self.assertTrue(self.s.knopf_aktiv)

    def test_2_bestaetigung_abgelehnt(self):
        self.antworten = [False]
        self.s.ausloesen()
        self.assertEqual(self.v.aufrufe, [])
        self.assertIn("abgebrochen", self.s.meldungstext)
        self.assertTrue(self.s.knopf_aktiv)

    def test_3_bestaetigt_genau_ein_aufruf_und_anzeige(self):
        self.s.ausloesen()
        self.assertEqual(self.v.aufrufe, [str(self.datei)])                        # genau der gewählte Pfad
        titel, text = self.fragen[0]
        self.assertEqual(titel, "Mapping-Datei übernehmen?")
        self.assertIn(f"Pfad: {self.datei}", text)                                  # voller Pfad nur hier
        self.assertIn("für Team 3", text)
        self.assertTrue(self.s.meldungstext.startswith(um.TEXT_LAEUFT))
        self.assertIn("Datei: team03_licht_v1.json", self.s.meldungstext)
        self.assertNotIn(str(self.ordner), self.s.meldungstext)
        self.assertFalse(self.s.knopf_aktiv)
        im_worker(self.v.futures[0], ergebnis(True, True, True))
        self.abwarten()
        self.assertEqual(self.s.letzte_anzeige.stufe, um.ERFOLG)
        self.assertTrue(self.s.meldungstext.startswith("Mapping-Datei übernommen"))
        self.assertEqual(self.meldungen, [])                                        # Erfolg ohne Meldungsfenster
        self.assertTrue(self.s.knopf_aktiv)                                         # wieder frei
        self.assertIsNone(self.s.pfad)

    def test_4_aktive_datei_blockiert(self):
        vorher = self.aktiv.read_bytes()
        self.auswahl = [str(self.aktiv).replace("\\", "/").upper()]
        self.s.ausloesen()
        self.assertEqual(self.v.aufrufe, [])
        self.assertEqual(self.fragen, [])                                           # nicht einmal nachgefragt
        self.assertEqual(self.meldungen[0][:2], (um.HINWEIS, "Aktive Konfigurationsdatei gewählt"))
        self.assertEqual(self.aktiv.read_bytes(), vorher)
        self.assertTrue(self.s.knopf_aktiv)

    def test_4b_pfad_der_aktiven_datei_unbekannt(self):
        self._aktive = lambda: (_ for _ in ()).throw(konf.KonfigurationsFehler("LOCALAPPDATA fehlt"))
        self.s._aktive_datei_geben = self._aktive
        self.s.ausloesen()
        self.assertEqual(self.v.aufrufe, [])
        self.assertEqual(self.meldungen[0][1], "Übernahme nicht gestartet")
        self.s._aktive_datei_geben = lambda: None
        self.auswahl = [str(self.datei)]
        self.s.ausloesen()
        self.assertEqual(self.v.aufrufe, [])

    def test_5_und_18_waehrend_der_uebernahme_gesperrt(self):
        self.s.ausloesen()
        self.assertFalse(self.s.knopf_aktiv)
        self.auswahl = [str(self.datei)] * 3
        self.s.ausloesen()
        self.s.knopf.invoke()                                                       # gesperrter Knopf
        self.s.aktualisieren()                                                      # Takt
        self.assertFalse(self.s.knopf_aktiv)
        self.assertEqual(len(self.v.aufrufe), 1)
        self.assertEqual(len(self.gewaehlt_aus), 1)
        im_worker(self.v.futures[0], ergebnis(False, False, False, fehler=("x",)))
        self.abwarten()
        self.assertTrue(self.s.knopf_aktiv)

    def test_18_kein_verschachtelter_dialog(self):
        def waehlen(startordner):
            self.gewaehlt_aus.append(startordner)
            self.s.ausloesen()                                                      # während der Dialog offen ist
            return str(self.datei)
        self.s._waehlen = waehlen
        self.s.ausloesen()
        self.assertEqual(len(self.gewaehlt_aus), 1)
        self.assertEqual(len(self.v.aufrufe), 1)

    def test_6_ausserhalb_laeuft_gesperrt(self):
        self.darf = False
        self.s.aktualisieren()
        self.assertFalse(self.s.knopf_aktiv)
        self.s.ausloesen()
        self.assertEqual((self.gewaehlt_aus, self.v.aufrufe), ([], []))
        self.darf = True
        self.s.aktualisieren()
        self.assertTrue(self.s.knopf_aktiv)

    def test_6b_phase_waehrend_der_bestaetigung_gewechselt(self):
        def fragen(titel, text):
            self.darf = False                                                       # z. B. Beenden angefordert
            return True
        self.s._fragen = fragen
        self.s.ausloesen()
        self.assertEqual(self.v.aufrufe, [])
        self.assertEqual(self.s.meldungstext, um.TEXT_NICHT_MOEGLICH)
        self.assertFalse(self.s.knopf_aktiv)

    def test_7_bis_13_ergebnisse_im_ablauf(self):
        faelle = [
            (dict(wert=ergebnis(True, True, True)), um.ERFOLG, "Mapping-Datei übernommen", False),
            (dict(wert=ergebnis(False, False, False, fehler=("ungültig",))), um.FEHLER, "Mapping-Datei abgelehnt", True),
            (dict(wert=ergebnis(False, False, True, fehler=(TEXT_UNVOLLSTAENDIG, "Frist"))), um.WARNUNG,
             "Gespeichert, aber nicht aktiv", True),
            (dict(wert=ergebnis(False, True, True, fehler=("Tick",))), um.WARNUNG, "Aktiv, aber nicht vollständig", True),
            (dict(wert=ergebnis(False, True, True, fehler=(TEXT_INKONSISTENT,))), um.FEHLER,
             "Konfigurationsstand nicht bestimmbar", True),
            (dict(ausnahme=RuntimeError("Worker kaputt")), um.FEHLER, "Übernahme mit unerwartetem Fehler beendet", True),
        ]
        for kw, stufe, titel, dialog in faelle:
            with self.subTest(titel=titel):
                self.auswahl, self.antworten, self.meldungen = [str(self.datei)], [True], []
                self.s.ausloesen()
                im_worker(self.v.futures[-1], **kw)
                self.abwarten()
                a = self.s.letzte_anzeige
                self.assertEqual((a.stufe, a.titel), (stufe, titel))
                self.assertEqual(bool(self.meldungen), dialog)
                if dialog:
                    self.assertEqual(self.meldungen[0][:2], (stufe, titel))
                self.assertEqual(str(self.s.meldung.cget("foreground")), um.FARBE[stufe])
                self.assertTrue(self.s.knopf_aktiv)

    def test_speicherstand_unklar_im_ablauf(self):
        for darf_danach in (True, False):
            with self.subTest(darf_danach=darf_danach):
                self.darf, self.auswahl, self.antworten, self.meldungen = True, [str(self.datei)], [True], []
                self.s.ausloesen()
                aufrufe = len(self.v.aufrufe)
                self.darf = darf_danach                                             # Phase während der Übernahme
                im_worker(self.v.futures[-1], ergebnis(False, False, False, fehler=(
                    "Unerwarteter Fehler beim Aktivieren: TypeError: x", TestAuswertung.KERN_GESPEICHERT)))
                self.abwarten()                                                     # 5. kontrolliert beendet
                self.assertEqual(self.s.letzte_anzeige.titel, "Übernahme nicht abgeschlossen – Speicherzustand unklar")
                self.assertTrue(self.s.meldungstext.startswith("Übernahme nicht abgeschlossen"))
                self.assertNotIn(um.TEXT_ABGELEHNT, self.s.meldungstext)
                self.assertEqual(self.meldungen[0][:2], (um.WARNUNG, self.s.letzte_anzeige.titel))
                self.assertIn(TestAuswertung.KERN_GESPEICHERT, self.meldungen[0][2])   # 4. Detail sichtbar
                self.assertEqual(self.s.knopf_aktiv, darf_danach)                  # 6. nach aktueller Phase
                self.assertIsNone(self.s.future)
                pumpen(self.root, lambda: False, timeout=0.2)
                self.assertEqual(len(self.v.aufrufe), aufrufe)                      # 7. keine Wiederholung

    def test_12_abgebrochenes_future_im_ablauf(self):
        self.s.ausloesen()
        self.assertTrue(self.v.futures[0].cancel())                                 # z. B. stoppen() des Vermittlers
        self.abwarten()
        self.assertEqual(self.s.letzte_anzeige.titel, "Übernahme abgebrochen")
        self.assertTrue(self.s.knopf_aktiv)

    def test_13b_aufruf_selbst_wirft_und_vermittler_fehlt(self):
        self.v.ausnahme = RuntimeError(f"nicht möglich: {self.datei}")
        self.s.ausloesen()
        self.assertEqual(self.s.letzte_anzeige.titel, "Übernahme nicht gestartet")
        self.assertNotIn(str(self.ordner), self.meldungen[0][2])
        self.assertTrue(self.s.knopf_aktiv)
        self.s._vermittler_geben = lambda: None
        self.auswahl, self.antworten = [str(self.datei)], [True]
        self.s.ausloesen()
        self.assertIn("Vermittler der Bridge ist nicht verfügbar", self.meldungen[-1][2])
        self.assertTrue(self.s.knopf_aktiv)

    def test_14_lange_fehlerliste_in_leiste_und_fenster(self):
        self.s.ausloesen()
        im_worker(self.v.futures[0], ergebnis(False, False, False, fehler=[f"Fehler {i}" for i in range(1, 31)]))
        self.abwarten()
        zeilen = self.s.meldungstext.split("\n")
        self.assertEqual(zeilen[0], "Mapping-Datei abgelehnt")
        self.assertEqual(len(zeilen), 1 + um.MAX_ZEILEN_LEISTE + 1)
        self.assertEqual(zeilen[-1], "… (alle Angaben im Meldungsfenster)")
        text = self.meldungen[0][2]
        self.assertIn("Fehler 10", text)
        self.assertNotIn("Fehler 11", text)
        self.assertIn("… und 20 weitere Meldungen", text)

    def test_15_alles_im_hauptthread(self):
        self.s.ausloesen()
        worker = im_worker(self.v.futures[0], ergebnis(False, True, True, fehler=("Abos",)))
        self.abwarten()
        worker.join(2)
        self.assertEqual(self.threads, {"MainThread"})                              # Dialoge, Rückfragen, Freigabe
        self.assertEqual(self.v.threads, {"MainThread"})                            # Aufruf des Vermittlers
        self.assertEqual(worker.name, "fake-worker")                                # Ergebnis aus anderem Thread

    def test_startordner_der_letzten_auswahl(self):
        self.s.ausloesen()
        im_worker(self.v.futures[0], ergebnis(True, True, True))
        self.abwarten()
        self.auswahl, self.antworten = [""], [True]
        self.s.ausloesen()
        self.assertEqual(self.gewaehlt_aus, [None, str(self.ordner)])

    def test_17_anhalten_ohne_weitere_rueckrufe(self):
        self.s.ausloesen()
        self.assertIsNotNone(self.s._abfrage_id)
        self.s.anhalten()
        self.assertIsNone(self.s._abfrage_id)
        self.assertFalse(self.s.knopf_aktiv)
        self.assertTrue(self.s.meldungstext.startswith("Die Bridge wird beendet"))
        geplant = self.root.tk.call("after", "info")
        self.assertEqual(geplant, "")                                               # nichts mehr geplant
        self.root.destroy()
        im_worker(self.v.futures[0], ergebnis(True, True, True), verzoegerung=0).join(2)
        self.s._pruefen()                                                           # nach destroy: kein Tk-Zugriff
        self.s.aktualisieren()
        self.assertIsNone(self.s.letzte_anzeige)
        self.assertEqual(self.meldungen, [])


# ------------------------------------------------------------------
# Einbindung im Hauptfenster
# ------------------------------------------------------------------

class FensterBridge:
    def __init__(self, ordner, vermittler):
        self.konfiguration = konf.pruefe_bridge_konfiguration({"team": TEAM, "broker": "broker.test"})
        self.ordner, self.vermittler, self.laeuft = ordner, vermittler, False
        self.beenden_aufrufe = 0

    def starten(self):
        self.laeuft = True

    def beenden(self):
        self.beenden_aufrufe += 1
        self.laeuft = False
        return SimpleNamespace(ok=True, fehler=())


@unittest.skipIf(TK_GRUND, TK_GRUND)
class TestFenster(unittest.TestCase):
    def setUp(self):
        aufraeumen_im_hauptthread()
        self.addCleanup(aufraeumen_im_hauptthread)
        tmp = tempfile.TemporaryDirectory(prefix="ap75d_fenster_")
        self.addCleanup(tmp.cleanup)
        self.ordner = Path(tmp.name)
        self.datei = self.ordner / "team03_b.json"
        self.datei.write_text("{}", encoding="utf-8")
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(TkBasis._zerstoeren, self.root)
        self.v = FakeVermittler()
        self.bridge = FensterBridge(self.ordner, self.v)
        self.auswahl, self.meldungen, self.fehler_rueckrufe = [], [], []
        self.f = fm.BridgeFenster(self.root, self.bridge, fragen=lambda t, x: True, melden=lambda t, x: None,
                                  takt_ms=20, nachfrage_ms=10,
                                  datei_waehlen=lambda s: self.auswahl.pop(0) if self.auswahl else "",
                                  uebernahme_melden=lambda *a: self.meldungen.append(a))
        self.root.report_callback_exception = lambda *a: self.fehler_rueckrufe.append(a)
        self.addCleanup(self.__dict__.pop, "f", None)           # zuletzt: Fenster loslassen (Hauptthread)
        self.addCleanup(self.f.uebernahme.anhalten)             # vor destroy (LIFO), wie _schliessen

    def laufen_lassen(self):
        self.f.starten()
        self.assertTrue(pumpen(self.root, lambda: self.f.phase == fm.LAEUFT and self.f.uebernahme.knopf_aktiv))

    def test_knopf_im_reiter_zuordnungen_und_phasen(self):
        reiter = self.f.reiter.tabs()[0]                                             # AP7.5e: weitere Reiter folgen
        self.assertEqual([self.f.reiter.tab(t, "text") for t in self.f.reiter.tabs()],
                         ["Zuordnungen", "KNX-Monitor", "Diagnose"])
        tab = self.root.nametowidget(reiter)
        self.assertEqual([str(w) for w in tab.winfo_children()],
                         [str(self.f.uebernahme.rahmen), str(self.f.zuordnungen.rahmen)])
        self.assertEqual(self.f.uebernahme.knopf.cget("text"), "Mapping-Datei übernehmen …")
        self.assertFalse(self.f.uebernahme.knopf_aktiv)                             # STARTET
        self.laufen_lassen()
        self.f.schliessen_anfrage()                                                 # WIRD_BEENDET
        self.assertFalse(self.f.uebernahme.knopf_aktiv)
        self.assertTrue(pumpen(self.root, lambda: self.f.phase == fm.FERTIG))

    def test_4_aktive_datei_wie_lebenszyklus(self):
        self.laufen_lassen()
        aktiv = self.ordner / "aktive_konfiguration.json"                           # pfad_aktive_konfig(team, ordner)
        aktiv.write_text("{}", encoding="utf-8")
        self.auswahl = [str(aktiv)]
        self.f.uebernahme.ausloesen()
        self.assertEqual(self.v.aufrufe, [])
        self.assertEqual(self.meldungen[0][1], "Aktive Konfigurationsdatei gewählt")
        self.auswahl = [str(self.datei)]
        self.f.uebernahme.ausloesen()
        self.assertEqual(self.v.aufrufe, [str(self.datei)])

    def test_16_beenden_waehrend_einer_uebernahme(self):
        self.laufen_lassen()
        self.auswahl = [str(self.datei)]
        self.f.uebernahme.ausloesen()
        future = self.v.futures[0]
        self.assertFalse(future.done())
        beginn = time.monotonic()
        self.f.schliessen_anfrage()                                                 # nicht blockierend
        self.assertLess(time.monotonic() - beginn, 0.5)
        self.assertEqual(self.f.phase, fm.WIRD_BEENDET)
        self.assertFalse(self.f.uebernahme.knopf_aktiv)
        self.assertIn("Die Bridge wird beendet", self.f.uebernahme.meldungstext)
        self.assertTrue(pumpen(self.root, lambda: self.f.phase == fm.FERTIG))
        self.assertEqual((self.f.exit_code, self.bridge.beenden_aufrufe), (0, 1))
        im_worker(future, ergebnis(True, True, True), verzoegerung=0).join(2)       # Ergebnis erst danach
        time.sleep(0.05)
        self.f.uebernahme._pruefen()                                                # 17. kein Tk-Zugriff mehr
        self.assertEqual(self.meldungen, [])
        self.assertIsNone(self.f.uebernahme.letzte_anzeige)
        self.assertEqual(self.fehler_rueckrufe, [])

    def test_fenster_ohne_referenzzyklus_freigegeben(self):
        """Tk-Variablen dürfen nie der zyklischen Speicherbereinigung (ggf. in einem fremden Thread) überlassen sein."""
        import weakref
        root = tk.Tk()
        root.withdraw()
        f = fm.BridgeFenster(root, FensterBridge(self.ordner, FakeVermittler()), fragen=lambda t, x: True,
                             melden=lambda t, x: None)
        ref, variablen = weakref.ref(f), [weakref.ref(v) for v in f.var.values()] + [weakref.ref(f.zuordnungen.kopf)]
        aufraeumen_im_hauptthread()
        gc.disable()
        try:
            f._schliessen()
            del f, root
            self.assertIsNone(ref())                                                # ohne gc.collect()
            self.assertEqual([v for v in variablen if v() is not None], [])
        finally:
            gc.enable()

    def test_16b_startfehler_haelt_die_uebernahme_an(self):
        self.bridge.starten = lambda: (_ for _ in ()).throw(RuntimeError("simuliert"))
        self.f.starten()
        self.assertTrue(pumpen(self.root, lambda: self.f.phase == fm.STARTFEHLER))
        self.assertTrue(self.f.uebernahme._angehalten)


@unittest.skipIf(TK_GRUND, TK_GRUND)
class TestFehlerhandler(unittest.TestCase):
    """AP7.5d-Korrekturrunde: root.report_callback_exception über den schwachen Rückruf (_schwach) in fenster.py."""

    def setUp(self):
        aufraeumen_im_hauptthread()
        self.addCleanup(aufraeumen_im_hauptthread)
        tmp = tempfile.TemporaryDirectory(prefix="ap75d_handler_")
        self.addCleanup(tmp.cleanup)
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(TkBasis._zerstoeren, self.root)
        self.f = fm.BridgeFenster(self.root, FensterBridge(Path(tmp.name), FakeVermittler()),
                                  fragen=lambda t, x: True, melden=lambda t, x: None)

    def test_schwacher_rueckruf_protokolliert_wie_bisher_und_haelt_das_fenster_nicht(self):
        handler = self.root.report_callback_exception
        self.assertNotIsInstance(handler, types.MethodType)                        # kein gebundener Verweis
        self.assertNotIn(self.f, [c.cell_contents for c in handler.__closure__ or ()])   # 1./4. nur schwach
        # 2./3. künstlicher Fehler direkt an den Handler → _rueckruf_fehler → log.error mit exc_info
        try:
            raise ValueError("künstlicher Fehler")
        except ValueError as e:
            fehler, verlauf = e, e.__traceback__
        with self.assertLogs("bridge.gui.fenster", level="ERROR") as protokoll:
            self.assertIsNone(handler(ValueError, fehler, verlauf))
        (eintrag,) = protokoll.records
        self.assertEqual(eintrag.getMessage(), "Fehler in der Oberfläche")
        self.assertEqual(eintrag.exc_info, (ValueError, fehler, verlauf))
        # Echter Tk-Rückruf (after) mit Ausnahme: Tk ruft report_callback_exception im Hauptthread auf
        with self.assertLogs("bridge.gui.fenster", level="ERROR") as protokoll:
            self.root.after(0, lambda: 1 / 0)
            self.assertTrue(pumpen(self.root, lambda: bool(protokoll.records), timeout=2))
        self.assertIs(protokoll.records[0].exc_info[0], ZeroDivisionError)
        self.assertEqual(protokoll.records[0].getMessage(), "Fehler in der Oberfläche")
        # 5. Nach Freigabe des Fensters hält die (weiterhin referenzierte) Root das Fenster nicht am Leben
        ref = weakref.ref(self.f)
        gc.disable()
        try:
            self.f._schliessen()
            del self.f
            self.assertIsNone(ref())                                                # ohne gc.collect()
        finally:
            gc.enable()
        self.assertIs(self.root.report_callback_exception, handler)                # Root-Objekt lebt weiter
        with self.assertNoLogs("bridge.gui.fenster", level="ERROR"):
            self.assertIsNone(handler(ValueError, fehler, verlauf))                 # Fenster weg: kein Aufruf mehr


# ------------------------------------------------------------------
# Integration ohne Netzwerk
# ------------------------------------------------------------------

class Schleife:
    """asyncio-Schleife im eigenen Thread als KNX-Schleife (lokal nachgebildet, P11)."""

    def __init__(self, test):
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, name="knx-schleife", daemon=True)
        self.thread.start()
        test.addCleanup(self.beenden)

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
        self.loop, self.werk, self.geweckt = loop, werk, 0

    def annehmen(self, befehl, angenommen=None, tabelle=None):
        return self.werk.annehmen(befehl, angenommen=angenommen, tabelle=tabelle)

    def wecken(self):
        self.geweckt += 1


class FakeMqtt:
    """Vertrag von MqttKanal.abos_setzen: (sorted(neu − alt), sorted(alt − neu)); keine Verbindung."""

    def __init__(self):
        self._stand, self.aufrufe = frozenset(), []

    @property
    def abos(self):
        return self._stand

    def abos_setzen(self, relative_topics):
        neu, alt = frozenset(relative_topics), self._stand
        self._stand = neu
        self.aufrufe.append(neu)
        return sorted(neu - alt), sorted(alt - neu)

    def status_melden(self, status):
        return True


def z(bezeichnung, topic, ga, richtung="mqtt_zu_knx"):
    return mapping.Zuordnung(bezeichnung=bezeichnung, topic=topic, gruppenadresse=ga, dpt="1.001", richtung=richtung)


@unittest.skipIf(TK_GRUND, TK_GRUND)
class TestIntegration(TkBasis):
    def setUp(self):
        super().setUp()
        self.schleife = Schleife(self)
        self.pfad = self.ordner / "bridge" / "aktive_konfiguration.json"
        self.pfad.parent.mkdir()
        self.bereitstellung = MappingEngine(EngineTabelle.aus_konfiguration(
            mapping.MappingKonfiguration("leer", TEAM, [])))
        self.ak = AktiveKonfiguration(self.pfad, TEAM, self.bereitstellung)
        self.assertTrue(self.ak.uebernehmen(self.export("Konfiguration A", [z("Licht A", "A/Licht", "1/0/1")])).ok)
        self.engine = MappingEngine(self.bereitstellung.tabelle)
        self.diagnose = Diagnose()
        self.werk = Sendewerk(20, 100, 2.0, time.monotonic, verbunden=True, tabelle=self.engine.tabelle,
                              melden=sendewerk_melder(self.diagnose))
        self.echt = Vermittler(self.engine, self.werk, self.diagnose)
        self.mqtt = FakeMqtt()
        self.echt.anschliessen(FakeKnx(self.schleife.loop, self.werk), self.mqtt)
        self.echt.konfiguration_anbinden(self.ak, self.bereitstellung)
        self.addCleanup(self.echt.stoppen)
        self.s._vermittler_geben = lambda: self.echt
        self.s._aktive_datei_geben = lambda: self.pfad

    def export(self, name, zuordnungen, team=TEAM, dateiname=None):
        pfad = self.ordner / (dateiname or f"{name.replace(' ', '_')}.json")
        ie.exportiere_datei(mapping.MappingKonfiguration(name, team, list(zuordnungen)), pfad)
        return pfad

    def hash_gespeichert(self):
        return hashlib.sha256(self.pfad.read_bytes()).hexdigest()

    def uebernehmen(self, datei):
        self.auswahl, self.antworten, self.meldungen = [str(datei)], [True], []
        self.s.ausloesen()
        self.abwarten()
        return self.s.letzte_anzeige

    def test_gueltige_datei_wird_uebernommen(self):
        alt = self.engine.tabelle
        a = self.uebernehmen(self.export("Konfiguration B", [z("Licht B", "B/Licht", "1/0/2"),
                                                             z("Licht C", "C/Licht", "1/0/3")]))
        self.assertEqual((a.stufe, a.titel), (um.ERFOLG, "Mapping-Datei übernommen"))
        self.assertIn("«Konfiguration B» mit 2 Zuordnungen", a.zeilen[0])
        self.assertIsNot(self.engine.tabelle, alt)
        self.assertIs(self.werk.tabelle, self.engine.tabelle)
        self.assertEqual(self.ak.aktiv.name, "Konfiguration B")
        self.assertEqual(json.loads(self.pfad.read_text(encoding="utf-8"))["name"], "Konfiguration B")
        self.assertEqual(self.mqtt.aufrufe, [frozenset({"B/Licht", "C/Licht"})])
        self.assertEqual(self.echt.konfigurationsstand, "vollstaendig")

    def pruefe_unveraendert(self, anzeige, hash_vorher, tabelle_vorher):
        self.assertEqual((anzeige.stufe, anzeige.titel), (um.FEHLER, "Mapping-Datei abgelehnt"))
        self.assertEqual(anzeige.zeilen[0], um.TEXT_ABGELEHNT)
        self.assertEqual(self.hash_gespeichert(), hash_vorher)                      # byte-identisch
        self.assertIs(self.engine.tabelle, tabelle_vorher)                          # Engine-Tabelle unverändert
        self.assertIs(self.werk.tabelle, tabelle_vorher)
        self.assertEqual(self.ak.aktiv.name, "Konfiguration A")
        self.assertEqual(self.mqtt.aufrufe, [])
        self.assertEqual(self.echt.zaehler["konfigwechsel"], 0)

    def test_ungueltige_datei_laesst_alles_unveraendert(self):
        vorher, tabelle = self.hash_gespeichert(), self.engine.tabelle
        daten = ie.exportiere(mapping.MappingKonfiguration("Kaputt", TEAM, [z("Licht X", "X/Licht", "1/0/9")]))
        daten["zuordnungen"][0]["gruppenadresse"] = "1/9/1"                         # Mittelgruppe > 7
        kaputt = self.ordner / "kaputt.json"
        kaputt.write_text(json.dumps(daten), encoding="utf-8")
        a = self.uebernehmen(kaputt)
        self.pruefe_unveraendert(a, vorher, tabelle)
        self.assertIn("1/9/1", a.text)
        kein_json = self.ordner / "kein_json.json"
        kein_json.write_text("{ kaputt", encoding="utf-8")
        self.pruefe_unveraendert(self.uebernehmen(kein_json), vorher, tabelle)

    def test_falsches_team_laesst_alles_unveraendert(self):
        vorher, tabelle = self.hash_gespeichert(), self.engine.tabelle
        a = self.uebernehmen(self.export("Fremd", [z("Licht F", "F/Licht", "1/0/4")], team=4))
        self.pruefe_unveraendert(a, vorher, tabelle)
        self.assertIn("Mapping gehört zu Team 4, diese Bridge ist Team 3.", a.text)
        self.assertNotIn(str(self.ordner), a.text)                                  # keine vollständigen Pfade

    def test_aktivierungsfehler_nach_dem_speichern_ergibt_unklaren_zustand(self):
        """Realer Randfall: Schritt 7 (Bereitstellung) scheitert nach dem Speichern; Vermittler meldet gespeichert=False."""
        vorher, tabelle = self.hash_gespeichert(), self.engine.tabelle
        with mock.patch.object(self.bereitstellung, "tabelle_ersetzen", side_effect=RuntimeError("simuliert")):
            a = self.uebernehmen(self.export("Konfiguration B", [z("Licht B", "B/Licht", "1/0/2")]))
        self.assertEqual(a.titel, "Übernahme nicht abgeschlossen – Speicherzustand unklar")
        self.assertNotIn(um.TEXT_ABGELEHNT, a.text)
        self.assertIn("Unerwarteter Fehler beim Aktivieren: RuntimeError: simuliert", a.text)
        self.assertIn(um.MARKE_GESPEICHERT_NICHT_AKTIV, a.text)
        # Tatsächlicher Zustand (dokumentiert, nicht korrigiert): Datei neu, Betrieb alt
        self.assertNotEqual(self.hash_gespeichert(), vorher)
        self.assertEqual(json.loads(self.pfad.read_text(encoding="utf-8"))["name"], "Konfiguration B")
        self.assertIs(self.engine.tabelle, tabelle)
        self.assertEqual(self.ak.aktiv.name, "Konfiguration A")
        self.assertEqual(self.echt.konfigurationsstand, "gespeichert_nicht_aktiv")
        self.assertEqual((self.echt.zaehler["konfigwechsel_abgelehnt"], self.echt.zaehler["konfigwechsel"]), (1, 0))
        self.assertTrue(self.s.knopf_aktiv)

    def test_aktive_datei_wird_nicht_uebernommen(self):
        vorher, tabelle = self.hash_gespeichert(), self.engine.tabelle
        self.auswahl = [str(self.pfad)]
        self.s.ausloesen()
        self.assertIsNone(self.s.future)
        self.assertEqual(self.hash_gespeichert(), vorher)
        self.assertIs(self.engine.tabelle, tabelle)
        self.assertEqual(self.echt.zaehler["konfigwechsel_abgelehnt"], 0)          # gar nicht eingereicht


if __name__ == "__main__":
    unittest.main()

"""
AP7.5c: Zuordnungsübersicht (bridge.gui.zuordnungen) – reine Aufbereitung ohne Tk und Ansicht mit echter Tk-Instanz.
Tk-Tests werden ohne Bildschirmsitzung ausdrücklich übersprungen (nicht als bestanden gewertet).
Fakes und Hilfen lokal nachgebildet (P11). Keine Verbindungen.
"""

import json
import os
import sys
import tempfile
import threading
import time
import tkinter as tk
import unittest
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from unittest import mock

import _pfad  # noqa: F401
from bridge.aktive_konfig import AktiveKonfiguration
from bridge.diagnose import FEHLER, HINWEIS, Diagnose, DiagnoseAbbild, Protokolleintrag
from bridge.engine import EngineTabelle, MappingEngine
from bridge.gui import fenster as fm
from bridge.gui import zuordnungen as zm
from bridge.sendewerk import Sendewerk
from bridge.vermittler import (STAND_AKTIV_UNVOLLSTAENDIG, STAND_GESPEICHERT_NICHT_AKTIV, STAND_INKONSISTENT,
                               STAND_VOLLSTAENDIG, KonfigurationsAbbild, Vermittler)
from common import import_export as ie
from common import konfiguration as konf
from common import mapping, topics

TEAM, BASIS = 3, "Testbasis"
HERKUNFT = {"version": 4, "vorlage": "Vorlage A", "vorlage_version": 2}

try:
    _probe = tk.Tk()
    _probe.destroy()
    TK_GRUND = ""
except tk.TclError as e:
    TK_GRUND = f"keine Tk-Bildschirmsitzung: {e}"


def z(bez, topic, ga, richtung="mqtt_zu_knx", dpt="1.001", uebersetzung=None, aktiv=True):
    return mapping.Zuordnung(bez, topic, ga, dpt, richtung, uebersetzung, aktiv)


def beispiel():
    return mapping.MappingKonfiguration("Halle", TEAM, [
        z("Licht Büro", "Buero/Licht", "1/0/1", uebersetzung={"EIN": "ON", "AUS": "OFF"}),
        z("Status Büro", "Buero/Licht_Status", "1/1/1", "knx_zu_mqtt"),
        z("Dimmer", "Buero/Dimmer", "1/2/1", "bidirektional", dpt="5.001"),
        z("Alt", "Alt/Licht", "1/0/9", aktiv=False)])


def abbild(konfiguration=None, herkunft=None, bekannt=True, stand=STAND_VOLLSTAENDIG):
    return KonfigurationsAbbild(konfiguration=konfiguration, herkunft=herkunft, bekannt=bekannt, stand=stand)


def protokolleintrag(nr, quelle, stufe, text, gruppe="", zusammenfassung=False):
    return Protokolleintrag(nr=nr, zeit=float(nr), stufe=stufe, quelle=quelle, text=text, gruppe=gruppe,
                            zusammenfassung=zusammenfassung)


def texte(hinweise):
    return [t for _, t in hinweise]


# ------------------------------------------------------------------
# Reine Aufbereitung
# ------------------------------------------------------------------

class TestAufbereitung(unittest.TestCase):
    def test_1_bis_3_zeilen_reihenfolge_und_spalten(self):
        zeilen = zm.zeilen(abbild(beispiel(), HERKUNFT))
        self.assertEqual(len(zeilen), 4)                                          # 1.
        self.assertEqual([r[2] for r in zeilen], ["Licht Büro", "Status Büro", "Dimmer", "Alt"])   # 2.
        self.assertEqual(zeilen[0], ("1", "aktiv", "Licht Büro", "MQTT → KNX", "1/0/1", "1.001", "Buero/Licht",
                                     "2 Werte"))                                  # 3.
        self.assertEqual(zeilen[2][3:6], ("bidirektional", "1/2/1", "5.001"))

    def test_4_bis_6_leer_none_und_start(self):
        leer = abbild(mapping.MappingKonfiguration("Leer", TEAM, []))
        self.assertEqual(zm.zeilen(leer), [])                                     # 4.
        self.assertIn("0 Zuordnungen", zm.kopftext(leer))
        self.assertIn("Die laufende Konfiguration enthält keine Zuordnungen.", texte(zm.zustandshinweise(leer, ())))
        ohne = abbild(None)
        self.assertEqual(zm.zeilen(ohne), [])                                     # 5.
        self.assertIn("ohne Zuordnungen", zm.kopftext(ohne))
        self.assertEqual((zm.zeilen(None), zm.kopftext(None)), ([], "–"))        # 6.
        self.assertEqual(zm.zustandshinweise(None, ()), [(zm.INFO, zm.TEXT_START)])

    def test_7_und_8_unbekannt_und_inkonsistent(self):
        for a in (abbild(beispiel(), bekannt=False, stand=STAND_INKONSISTENT),
                  abbild(beispiel(), bekannt=False), abbild(beispiel(), stand=STAND_INKONSISTENT)):
            with self.subTest(a=a):
                self.assertEqual(zm.zeilen(a), [])
                self.assertEqual(zm.kopftext(a), "Aktive Konfiguration nicht bestimmbar")
                self.assertEqual(zm.zustandshinweise(a, ()), [(zm.WARNUNG, zm.TEXT_INKONSISTENT)])
                self.assertEqual(zm.kennung(a), ("inkonsistent",))

    def test_9_und_10_stand(self):
        gespeichert = abbild(beispiel(), stand=STAND_GESPEICHERT_NICHT_AKTIV)
        self.assertEqual(len(zm.zeilen(gespeichert)), 4)                         # laufende bleiben sichtbar
        self.assertIn((zm.WARNUNG, zm.TEXT_GESPEICHERT_NICHT_AKTIV), zm.zustandshinweise(gespeichert, ()))
        self.assertTrue(zm.TEXT_GESPEICHERT_NICHT_AKTIV.startswith("Gespeicherte Konfiguration ist nicht aktiv"))
        unvoll = abbild(beispiel(), stand=STAND_AKTIV_UNVOLLSTAENDIG)
        self.assertEqual(zm.zustandshinweise(unvoll, ()), [(zm.WARNUNG, zm.TEXT_AKTIV_UNVOLLSTAENDIG)])
        self.assertEqual(zm.zustandshinweise(abbild(beispiel()), ()), [])     # vollständig: keine Hinweisfläche

    def test_11_aktive_und_inaktive(self):
        zeilen = zm.zeilen(abbild(beispiel()))
        self.assertEqual([r[1] for r in zeilen], ["aktiv", "aktiv", "aktiv", "inaktiv"])
        self.assertIn("4 Zuordnungen (3 aktiv)", zm.kopftext(abbild(beispiel())))

    def test_12_und_14_richtungen_und_vollstaendige_topics(self):
        k = beispiel()
        self.assertEqual(zm.vollstaendige_topics(k.zuordnungen[0], TEAM, BASIS),
                         [("MQTT-Befehl (…/set)", "Testbasis/team3/Buero/Licht/set")])
        self.assertEqual(zm.vollstaendige_topics(k.zuordnungen[1], TEAM, BASIS),
                         [("MQTT-Status (…/status)", "Testbasis/team3/Buero/Licht_Status/status")])
        self.assertEqual([t for _, t in zm.vollstaendige_topics(k.zuordnungen[2], TEAM, BASIS)],
                         [topics.set_topic(TEAM, "Buero/Dimmer", BASIS), topics.status_topic(TEAM, "Buero/Dimmer", BASIS)])
        self.assertEqual([r[3] for r in zm.zeilen(abbild(k))][:3], [mapping.RICHTUNG_TEXT[r] for r in mapping.RICHTUNGEN])

    def test_13_fehlende_uebersetzung_und_standard_aktiv(self):
        nur_pflicht = mapping.Zuordnung("Nur Pflicht", "A/B", "2/0/1", "1.001", "mqtt_zu_knx")
        (zeile,) = zm.zeilen(abbild(mapping.MappingKonfiguration("K", TEAM, [nur_pflicht])))
        self.assertEqual((zeile[1], zeile[7]), ("aktiv", "–"))
        self.assertEqual(zm.uebersetzung_kurz(z("E", "A", "1/0/1", uebersetzung={"EIN": "ON"})), "1 Wert")
        self.assertIn("Übersetzung:     –", zm.detailtext(nur_pflicht, 1, TEAM, BASIS))

    def test_15_vollstaendige_uebersetzung_im_detail(self):
        t = zm.detailtext(beispiel().zuordnungen[0], 1, TEAM, BASIS)
        for teil in ("Bezeichnung:     Licht Büro", "Richtung:        MQTT → KNX", "Gruppenadresse:  1/0/1",
                     "DPT:             1.001", "Topic (relativ): Buero/Licht", "Testbasis/team3/Buero/Licht/set",
                     "    EIN → ON", "    AUS → OFF", "Nr. 1  ·  aktiv"):
            with self.subTest(teil=teil):
                self.assertIn(teil, t)

    def test_herkunft_nur_vorhandene_angaben(self):
        self.assertEqual(zm.herkunftstext(HERKUNFT), "Herkunft: Vorlage «Vorlage A», Vorlagenversion 2, Version 4")
        self.assertEqual(zm.herkunftstext({"version": 1, "vorlage": None, "vorlage_version": None}),
                         "Herkunft: Version 1")
        self.assertEqual((zm.herkunftstext(None), zm.herkunftstext({})), ("", ""))
        self.assertNotIn("Herkunft", zm.kopftext(abbild(beispiel())))

    def test_26_startmeldungen_nur_relevante_eintraege(self):
        protokoll = [protokolleintrag(1, "Lebenszyklus", HINWEIS, "Bridge Team 3 gestartet."),           # ohne Gruppe
                     protokolleintrag(2, "Vermittler", FEHLER, "anderes", gruppe="start_konfiguration"),
                     protokolleintrag(3, "Lebenszyklus", HINWEIS, "Keine gespeicherte Mapping-Konfiguration "
                                                                  "vorhanden …", gruppe="start_konfiguration"),
                     protokolleintrag(4, "MQTT", FEHLER, "Broker weg")]
        self.assertEqual([e.nr for e in zm.startmeldungen(protokoll)], [3])
        h = texte(zm.zustandshinweise(abbild(None), protokoll))
        self.assertEqual(h[0], "Beim Start wurde keine gespeicherte Mapping-Konfiguration geladen.")
        self.assertIn("Start: Keine gespeicherte Mapping-Konfiguration vorhanden …", h)
        fehler = protokoll + [protokolleintrag(5, "Lebenszyklus", FEHLER, "Datei ungültig", gruppe="start_konfiguration"),
                              protokolleintrag(6, "Lebenszyklus", FEHLER, "2 weitere Meldungen …",
                                               gruppe="start_konfiguration", zusammenfassung=True)]
        h = zm.zustandshinweise(abbild(None), fehler)
        self.assertEqual(h[0], (zm.WARNUNG, "Startproblem: Die gespeicherte Mapping-Konfiguration wurde nicht aktiviert."))
        self.assertIn((zm.WARNUNG, "Start: 2 weitere Meldungen …"), h)              # Zusammenfassung übernommen
        self.assertEqual(texte(zm.zustandshinweise(abbild(None), [protokoll[0], protokoll[3]])), [])   # nichts erfunden
        self.assertNotIn("Start:", " ".join(texte(zm.zustandshinweise(abbild(beispiel()), fehler))))  # nur ohne Zuordnungen

    def test_start_konstanten_wie_lebenszyklus(self):
        from bridge import lebenszyklus
        self.assertEqual(zm.START_QUELLE, lebenszyklus.QUELLE)
        quelle = (_pfad.SRC / "bridge" / "lebenszyklus.py").read_text(encoding="utf-8")
        self.assertIn(f'gruppe="{zm.START_GRUPPE}"', quelle)

    def test_kennung(self):
        a, b = abbild(beispiel(), HERKUNFT), abbild(beispiel(), HERKUNFT)
        self.assertEqual(zm.kennung(a), zm.kennung(b))                           # gleiche Inhalte, andere Kopien
        self.assertEqual(zm.kennung(a), zm.kennung(abbild(beispiel(), HERKUNFT, stand=STAND_AKTIV_UNVOLLSTAENDIG)))
        anders = beispiel()
        anders.zuordnungen[1].gruppenadresse = "1/1/2"
        self.assertNotEqual(zm.kennung(a), zm.kennung(abbild(anders, HERKUNFT)))
        self.assertNotEqual(zm.kennung(a), zm.kennung(abbild(beispiel(), {"version": 5, "vorlage": None,
                                                                          "vorlage_version": None})))


# ------------------------------------------------------------------
# Ansicht mit echter Tk-Instanz
# ------------------------------------------------------------------

def f3_konfig():
    """F3-Paar mit unterschiedlichen Übersetzungen → genau ein Hinweis H1."""
    return mapping.MappingKonfiguration("F3", TEAM, [
        z("Schalten", "Raum/Licht", "4/0/1", uebersetzung={"EIN": "ON", "AUS": "OFF"}),
        z("Status", "Raum/Licht", "4/1/1", "knx_zu_mqtt")])


def viele(n, name="Viele"):
    return mapping.MappingKonfiguration(name, TEAM, [z(f"Zuordnung {i}", f"Bereich{i % 7}/Geraet_{i}", f"{1 + i // 256}/0/{i % 256}",
                                                       aktiv=i % 5 != 0) for i in range(1, n + 1)])


@unittest.skipIf(TK_GRUND, TK_GRUND)
class TkBasis(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.ansicht = zm.Zuordnungsansicht(self.root, TEAM, BASIS)
        self.ansicht.rahmen.grid(sticky="nsew")

    @staticmethod
    def _zerstoeren(root):
        try:
            root.destroy()
        except tk.TclError:
            pass

    def zeilen(self):
        return [tuple(self.ansicht.tabelle.item(i, "values")) for i in self.ansicht.tabelle.get_children()]

    def waehlen(self, bezeichnung):
        for iid in self.ansicht.tabelle.get_children():
            if self.ansicht.tabelle.set(iid, "bezeichnung") == bezeichnung:
                self.ansicht.tabelle.selection_set(iid)
                self.root.update()
                return iid
        raise AssertionError(bezeichnung)

    def hinweistext(self):
        return self.ansicht.hinweis.cget("text") if self.ansicht.hinweisrahmen.winfo_manager() else ""


class TestAnsicht(TkBasis):
    def test_1_11_tabelle_und_graue_inaktive(self):
        self.ansicht.aktualisieren(abbild(beispiel(), HERKUNFT))
        self.assertEqual(self.zeilen(), zm.zeilen(abbild(beispiel())))
        tags = [self.ansicht.tabelle.item(i, "tags") for i in self.ansicht.tabelle.get_children()]
        self.assertEqual([bool(t) and "inaktiv" in t for t in tags], [False, False, False, True])
        self.assertEqual(str(self.ansicht.tabelle.tag_configure("inaktiv", "foreground")), "#8a8a8a")
        self.assertEqual(self.ansicht.kopf.get(), "Laufende Konfiguration «Halle» · 4 Zuordnungen (3 aktiv) · "
                                                  "Herkunft: Vorlage «Vorlage A», Vorlagenversion 2, Version 4")
        self.assertEqual(self.ansicht.detail_text, zm.TEXT_KEINE_AUSWAHL)       # neutral ohne Auswahl
        self.assertEqual(self.hinweistext(), "")                                  # keine leere Warnfläche

    def test_4_bis_8_keine_alten_zeilen(self):
        self.ansicht.aktualisieren(abbild(beispiel()))
        self.waehlen("Dimmer")
        for zustand, erwartet in ((abbild(beispiel(), bekannt=False, stand=STAND_INKONSISTENT), zm.TEXT_INKONSISTENT),
                                  (abbild(None), "ohne Zuordnungen"), (None, zm.TEXT_START),
                                  (abbild(mapping.MappingKonfiguration("Leer", TEAM, [])), "keine Zuordnungen")):
            with self.subTest(zustand=zustand):
                self.ansicht.aktualisieren(abbild(beispiel()))
                self.ansicht.aktualisieren(zustand)
                self.assertEqual(self.zeilen(), [])
                self.assertIn(erwartet, self.ansicht.kopf.get() + "\n" + self.hinweistext())
                self.assertEqual(self.ansicht.detail_text, zm.TEXT_KEINE_AUSWAHL)

    def test_9_gespeichert_nicht_aktiv_sichtbar(self):
        self.ansicht.aktualisieren(abbild(beispiel(), stand=STAND_GESPEICHERT_NICHT_AKTIV))
        self.assertEqual(len(self.zeilen()), 4)
        self.assertIn("Gespeicherte Konfiguration ist nicht aktiv", self.hinweistext())
        self.assertEqual(str(self.ansicht.hinweis.cget("foreground")), zm.Zuordnungsansicht.FARBE[zm.WARNUNG])

    def test_15_detail_und_19_auswahl_bleibt(self):
        self.ansicht.aktualisieren(abbild(beispiel()))
        self.waehlen("Dimmer")
        self.assertIn("Testbasis/team3/Buero/Dimmer/set", self.ansicht.detail_text)
        self.assertIn("Testbasis/team3/Buero/Dimmer/status", self.ansicht.detail_text)
        neu = beispiel()
        neu.zuordnungen.insert(0, z("Neu vorne", "Neu/A", "2/0/1"))
        self.ansicht.aktualisieren(abbild(neu))
        self.assertEqual(self.ansicht.ausgewaehlte_bezeichnung(), "Dimmer")       # 19. trotz neuer Position
        self.assertIn("Nr. 4", self.ansicht.detail_text)
        weg = mapping.MappingKonfiguration("Ohne Dimmer", TEAM, beispiel().zuordnungen[:2])
        self.ansicht.aktualisieren(abbild(weg))
        self.assertIsNone(self.ansicht.ausgewaehlte_bezeichnung())
        self.assertEqual(self.ansicht.detail_text, zm.TEXT_KEINE_AUSWAHL)

    def test_16_lange_topics_und_bezeichnungen(self):
        lang_t, lang_b = "/".join(f"Ebene{i}" for i in range(40)), "B" * 100
        k = mapping.MappingKonfiguration("Lang", TEAM, [z(lang_b, lang_t, "3/0/1")])
        self.ansicht.aktualisieren(abbild(k))
        breite_vorher = self.ansicht.tabelle.column("topic", "width")
        self.assertFalse(self.ansicht.tabelle.column("topic", "stretch"))         # Tabelle wird nicht unbrauchbar breit
        self.assertEqual(self.ansicht.tabelle.column("topic", "width"), breite_vorher)
        self.waehlen(lang_b)
        self.assertIn(lang_b, self.ansicht.detail_text)                           # ungekürzt im Detail
        self.assertIn(topics.set_topic(TEAM, lang_t, BASIS), self.ansicht.detail_text)
        self.assertTrue(self.ansicht.tabelle.cget("xscrollcommand"))              # waagrechtes Rollen angebunden

    def test_16b_lange_texte_verbreitern_die_ansicht_nicht(self):
        self.ansicht.aktualisieren(abbild(mapping.MappingKonfiguration("K", TEAM, [z("A", "A", "1/0/1")])))
        self.root.update_idletasks()
        breite = self.ansicht.rahmen.winfo_reqwidth()
        lang = mapping.MappingKonfiguration("Sehr langer Konfigurationsname " * 6, TEAM, f3_konfig().zuordnungen)
        self.ansicht.aktualisieren(abbild(lang, {"version": 99, "vorlage": "Vorlage " * 10, "vorlage_version": 7},
                                          stand=STAND_GESPEICHERT_NICHT_AKTIV))
        self.root.update_idletasks()
        self.assertTrue(self.hinweistext())
        self.assertEqual(self.ansicht.rahmen.winfo_reqwidth(), breite)          # Kopf und Hinweis umbrechen

    def test_15b_detail_rollbar(self):
        viele_werte = {f"W{i}": f"S{i}" for i in range(30)}
        self.ansicht.aktualisieren(abbild(mapping.MappingKonfiguration("K", TEAM, [
            z("Viele Werte", "A/B", "1/0/1", uebersetzung=viele_werte)])))
        self.waehlen("Viele Werte")
        self.assertIn("    W29 → S29", self.ansicht.detail_text)                  # vollständig enthalten
        self.assertTrue(self.ansicht.detail.cget("yscrollcommand"))               # senkrechtes Rollen angebunden
        self.assertLess(self.ansicht.detail.yview()[1], 1.0)                      # mehr Inhalt als sichtbar

    def test_17_und_22_fuenfhundert_eintraege_und_reaktionsfaehig(self):
        k = viele(500)
        beginn = time.perf_counter()
        self.ansicht.aktualisieren(abbild(k))
        self.root.update()
        dauer = time.perf_counter() - beginn
        if os.environ.get("BRIDGE_GUI_BERICHT"):
            print(f"AUFBAU_500 {dauer * 1000:.1f} ms", file=sys.stderr)
        self.assertEqual(len(self.zeilen()), 500)
        self.assertLess(dauer, 2.0)
        ausgefuehrt = []
        self.root.after(0, lambda: ausgefuehrt.append(threading.current_thread().name))
        k2 = viele(500, "Viele 2")
        self.ansicht.aktualisieren(abbild(k2))                                    # Wechsel mit 500 Einträgen
        ende = time.monotonic() + 2
        while not ausgefuehrt and time.monotonic() < ende:
            self.root.update()
        self.assertEqual(ausgefuehrt, ["MainThread"])                             # 22. Schleife läuft weiter
        self.waehlen("Zuordnung 499")
        self.assertIn("Zuordnung 499", self.ansicht.detail_text)

    def test_18_wechsel_20_gleiche_kennung_21_nur_stand(self):
        self.ansicht.aktualisieren(abbild(beispiel(), HERKUNFT))
        self.assertEqual(self.ansicht.neuaufbauten, 1)
        ids = self.ansicht.tabelle.get_children()
        for _ in range(5):                                                        # 20. neue Kopien, gleicher Inhalt
            self.ansicht.aktualisieren(abbild(beispiel(), HERKUNFT))
        self.assertEqual((self.ansicht.neuaufbauten, self.ansicht.tabelle.get_children()), (1, ids))
        kopf_vorher = self.ansicht.kopf_aktualisierungen
        self.ansicht.aktualisieren(abbild(beispiel(), HERKUNFT, stand=STAND_GESPEICHERT_NICHT_AKTIV))   # 21.
        self.assertEqual((self.ansicht.neuaufbauten, self.ansicht.tabelle.get_children()), (1, ids))
        self.assertEqual(self.ansicht.kopf_aktualisierungen, kopf_vorher)       # Kopf ohne Stand: unverändert
        self.assertIn("Gespeicherte Konfiguration ist nicht aktiv", self.hinweistext())
        self.ansicht.aktualisieren(abbild(beispiel(), HERKUNFT))
        self.assertEqual(self.hinweistext(), "")
        anders = beispiel()                                                       # 18. Wechsel
        anders.zuordnungen[0].dpt = "1.008"
        self.ansicht.aktualisieren(abbild(anders, HERKUNFT))
        self.assertEqual(self.ansicht.neuaufbauten, 2)
        self.assertEqual(self.zeilen()[0][5], "1.008")

    def test_27_h1_hinweise_nur_bei_aenderung_berechnet(self):
        with mock.patch.object(zm.mapping, "hinweise", wraps=mapping.hinweise) as spion:
            for _ in range(4):
                self.ansicht.aktualisieren(abbild(f3_konfig()))
            self.assertEqual(spion.call_count, 1)
            self.ansicht.aktualisieren(abbild(f3_konfig(), stand=STAND_AKTIV_UNVOLLSTAENDIG))
            self.assertEqual(spion.call_count, 1)
            self.ansicht.aktualisieren(abbild(beispiel()))
            self.assertEqual(spion.call_count, 2)
        erwartet = mapping.hinweise(f3_konfig())
        self.assertEqual(len(erwartet), 1)
        self.ansicht.aktualisieren(abbild(f3_konfig()))
        self.assertIn(erwartet[0], self.hinweistext())
        self.assertNotIn("Hinweis: Hinweis:", self.hinweistext())                 # kein doppeltes Präfix
        self.assertTrue(self.hinweistext().startswith("Hinweis"))
        self.ansicht.aktualisieren(abbild(beispiel()))
        self.assertEqual(self.hinweistext(), "")                                  # keine Hinweise → keine Fläche

    def test_startmeldung_in_der_ansicht(self):
        protokoll = (protokolleintrag(1, "Lebenszyklus", FEHLER, "Datei ungültig", gruppe="start_konfiguration"),)
        self.ansicht.aktualisieren(abbild(None), protokoll)
        self.assertIn("Startproblem", self.hinweistext())
        self.assertIn("Start: Datei ungültig", self.hinweistext())


# ------------------------------------------------------------------
# Einbindung im Hauptfenster, Thread und keine Änderung der Konfiguration
# ------------------------------------------------------------------

class NurLesenderVermittler:
    """Erlaubt nur abbild() und aktive_konfiguration(); jeder andere Zugriff schlägt fehl (Test 25)."""

    def __init__(self, abbild_k):
        self._k, self.threads, self.aufrufe = abbild_k, set(), []

    def abbild(self):
        self.threads.add(threading.current_thread().name)
        self.aufrufe.append("abbild")
        return DiagnoseAbbild(zeit=time.monotonic(), protokoll=(), monitor=(), zaehler=MappingProxyType({}),
                              komponenten=MappingProxyType({}), verbindungen=MappingProxyType({}))

    def aktive_konfiguration(self):
        self.threads.add(threading.current_thread().name)
        self.aufrufe.append("aktive_konfiguration")
        return self._k

    def __getattr__(self, name):
        raise AssertionError(f"unzulässiger Zugriff auf den Vermittler: {name}")


class AttrappenBridge:
    def __init__(self, vermittler):
        self.konfiguration = konf.pruefe_bridge_konfiguration({"team": TEAM, "broker": "broker.test", "basis": BASIS})
        self.vermittler, self.laeuft = vermittler, False

    def starten(self):
        self.laeuft = True

    def beenden(self):
        self.laeuft = False
        return SimpleNamespace(ok=True, fehler=())


class TestEinbindung(TkBasis):
    def test_23_25_reiter_hauptthread_und_nur_lesend(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(self._zerstoeren, root)
        v = NurLesenderVermittler(abbild(beispiel(), HERKUNFT))
        f = fm.BridgeFenster(root, AttrappenBridge(v), fragen=lambda *a: True, melden=lambda *a: None, takt_ms=20,
                             nachfrage_ms=10)
        self.assertEqual([root.nametowidget(t).winfo_class() for t in f.reiter.tabs()], ["TFrame"] * 3)   # AP7.5e
        self.assertEqual([f.reiter.tab(t, "text") for t in f.reiter.tabs()], ["Zuordnungen", "KNX-Monitor", "Diagnose"])
        self.assertTrue(f.var["mqtt_zustand"].get())                              # Statusbereich besteht weiter
        f.starten()
        ende = time.monotonic() + 5
        while len(f.zuordnungen.tabelle.get_children()) != 4 and time.monotonic() < ende:
            root.update()
        self.assertEqual(len(f.zuordnungen.tabelle.get_children()), 4)
        self.assertEqual(v.threads, {"MainThread"})                               # 23.
        self.assertEqual(set(v.aufrufe), {"abbild", "aktive_konfiguration"})      # 25.
        self.assertEqual(f.zuordnungen.kopf.get().split(" · ")[0], "Laufende Konfiguration «Halle»")
        f.schliessen_anfrage()                                                    # regulär beenden, kein offener Takt
        ende = time.monotonic() + 5
        while f.phase != fm.FERTIG and time.monotonic() < ende:
            try:
                root.update()
            except tk.TclError:
                break
        self.assertEqual(f.exit_code, 0)

    def test_24_anzeige_veraendert_die_aktive_konfiguration_nicht(self):
        tmp = tempfile.TemporaryDirectory(prefix="ap75c_")
        self.addCleanup(tmp.cleanup)
        ordner = Path(tmp.name)
        bereitstellung = MappingEngine(EngineTabelle.aus_konfiguration(mapping.MappingKonfiguration("leer", TEAM)))
        ak = AktiveKonfiguration(ordner / "aktive_konfiguration.json", TEAM, bereitstellung)
        quelle = ordner / "a.json"
        quelle.write_text(json.dumps(ie.exportiere(f3_konfig(), HERKUNFT)), encoding="utf-8")
        self.assertTrue(ak.uebernehmen(quelle).ok)
        engine = MappingEngine(bereitstellung.tabelle)
        v = Vermittler(engine, Sendewerk(20, 100, 2.0, lambda: 0.0, tabelle=engine.tabelle), Diagnose())
        v.konfiguration_anbinden(ak, bereitstellung)
        self.addCleanup(v.stoppen)
        vorher_aktiv, vorher_tabelle = ak.aktiv.als_dict(), engine.tabelle
        datei_vorher = (ordner / "aktive_konfiguration.json").read_bytes()
        kopie = v.aktive_konfiguration()
        kopie_vorher = kopie.konfiguration.als_dict()
        for _ in range(3):
            self.ansicht.aktualisieren(kopie, v.abbild().protokoll)
        self.waehlen("Schalten")
        self.assertEqual(len(self.zeilen()), 2)
        self.assertIn("Hinweis:", self.hinweistext())                             # H1 auf der Kopie berechnet
        self.assertEqual(kopie.konfiguration.als_dict(), kopie_vorher)            # Kopie unverändert
        self.assertEqual(ak.aktiv.als_dict(), vorher_aktiv)                       # aktive Konfiguration unverändert
        self.assertIs(engine.tabelle, vorher_tabelle)
        self.assertEqual((ordner / "aktive_konfiguration.json").read_bytes(), datei_vorher)
        self.assertEqual(v.zaehler["konfigwechsel"], 0)


if __name__ == "__main__":
    unittest.main()

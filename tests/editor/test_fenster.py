"""
Tk-Tests der Oberfläche des Mapping-Editors (AP13): Hauptfenster mit ersetzten Dialogen und Bearbeitungsdialog.
Ohne Bildschirmsitzung werden die Tests übersprungen. Keine echten Dateidialoge oder Meldungsfenster.
"""

import gc
import tkinter as tk
import unittest

import _pfad  # noqa: F401
from _daten import TempBasis, sha, team_konfig, vorlage_konfig, z

from common import konfiguration as konf
from common import mapping
from editor import fenster as ef
from editor import modell as em
from editor.fenster import EditorFenster, ZuordnungDialog
from editor.modell import EditorModell

try:
    _probe = tk.Tk()
    _probe.destroy()
    TK_GRUND = ""
except tk.TclError as e:
    TK_GRUND = f"keine Tk-Bildschirmsitzung: {e}"


class TestHilfen(unittest.TestCase):
    def test_texte(self):
        self.assertEqual(ef.dpt_text("1.008"), "1.008 – Auf/Ab")
        self.assertEqual(ef.richtung_text("knx_zu_mqtt"), "KNX → MQTT")
        self.assertEqual(ef.uebersetzung_text(None), "keine")
        self.assertEqual(ef.uebersetzung_text({"auf": "UP"}), "auf → UP")

    def test_fehler_nummern(self):
        self.assertEqual(ef.fehler_nummern(["Zuordnung 3 «a»: x", "Zuordnung 12: y", "Allgemein"]), {3, 12})


@unittest.skipIf(TK_GRUND, TK_GRUND)
class TkBasis(TempBasis):
    def setUp(self):
        super().setUp()
        gc.collect()
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self._zerstoeren)
        self.antworten = []            # für fragen / ja_nein_abbrechen
        self.gefragt = []
        self.meldungen = []
        self.dateien = []              # Rückgaben der Dateidialoge
        self.dialoge = []              # Rückgaben des Zuordnungsdialogs
        self.ablage = []
        self.geoeffnet = []
        self.m = EditorModell(1, self.ordner)
        self.f = EditorFenster(
            self.root, self.m,
            fragen=self._antwort, ja_nein_abbrechen=self._antwort,
            melden=lambda s, t, x: self.meldungen.append((s, t, x)),
            datei_oeffnen=lambda start: self.dateien.pop(0),
            datei_speichern_unter=lambda start, vorschlag: self.dateien.pop(0),
            zuordnung_bearbeiten=self._dialog, zwischenablage=self.ablage.append,
            ordner_oeffnen=self.geoeffnet.append)

    def _zerstoeren(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass
        gc.collect()

    def _antwort(self, titel, text):
        self.gefragt.append(titel)
        return self.antworten.pop(0)

    def _dialog(self, titel, zuordnung, pruefen):
        self.letzte_pruefung = pruefen
        return self.dialoge.pop(0)

    def laden(self, konfig, name="datei.json"):
        self.dateien.append(str(self.export(konfig, name)))
        self.assertTrue(self.f.oeffnen())


class TestFensterAblauf(TkBasis):
    def test_start_ohne_dateien(self):
        self.assertTrue(self.f.arbeitsdatei_beim_start())
        self.assertEqual(self.f.zeilen(), [])
        self.assertIn("Noch keine Arbeitsdatei", self.f.meldungstext)

    def test_start_mit_aktiver_konfiguration(self):
        self.export(team_konfig(name="Aktiv"), "aktive_konfiguration.json", ordner=self.ordner)
        self.f.arbeitsdatei_beim_start()
        self.assertEqual(self.m.quelle_art, "aktive")
        self.assertEqual(len(self.f.zeilen()), 2)

    def test_oeffnen_bearbeiten_speichern(self):
        self.laden(team_konfig())
        self.assertEqual(self.f.zeilen()[0][:3], ("1", "ja", "Licht schalten"))
        self.f.tabelle.selection_set("0")
        self.dialoge.append(z("Licht Büro", "Licht/Buero", "1/0/4", "1.001", "bidirektional", {"an": "ON"}))
        self.assertTrue(self.f.bearbeiten())
        self.assertEqual(self.f.zeilen()[0], ("1", "ja", "Licht Büro", "bidirektional", "Licht/Buero", "1/0/4",
                                              "1.001", "an → ON"))
        self.assertTrue(self.f.speichern())
        self.assertIn("Gespeichert", self.f.meldungstext)
        self.assertEqual(konf.lade_json(self.m.arbeitsdatei)["zuordnungen"][0]["bezeichnung"], "Licht Büro")

    def test_hinzufuegen_duplizieren_loeschen_aktiv(self):
        self.dialoge.append(z("Neu", "Neu/A", "1/0/9"))
        self.assertTrue(self.f.hinzufuegen())
        self.assertEqual(self.f.auswahl(), 0)
        self.assertTrue(self.f.duplizieren())
        self.assertEqual(self.f.zeilen()[1][1:3], ("nein", "Neu (Kopie)"))
        self.f.tabelle.selection_set("1")
        self.assertTrue(self.f.aktiv_umschalten())
        self.assertEqual(self.f.zeilen()[1][1], "ja")
        self.antworten.append(False)
        self.assertFalse(self.f.loeschen())                     # abgelehnt
        self.antworten.append(True)
        self.assertTrue(self.f.loeschen())
        self.assertEqual(len(self.f.zeilen()), 1)

    def test_verschieben(self):
        self.laden(team_konfig())
        self.f.tabelle.selection_set("0")
        self.assertTrue(self.f.verschieben(1))
        self.assertEqual(self.f.auswahl(), 1)
        self.assertEqual(self.f.zeilen()[0][2], "Licht Status")

    def test_dialog_abgebrochen(self):
        self.dialoge.append(None)
        self.assertFalse(self.f.hinzufuegen())
        self.assertFalse(self.m.geaendert)

    def test_ungueltig_zeigt_fehler_und_speichert_nicht(self):
        self.laden(team_konfig())
        self.dialoge.append(z("Licht schalten", "Licht/Z", "1/0/9"))
        self.f.hinzufuegen()
        self.assertFalse(self.f.pruefen())
        self.assertIn("ungültig", self.f.meldungstext)
        self.assertIn("fehler", self.f.tabelle.item("2", "tags"))
        self.assertFalse(self.f.speichern())
        self.assertFalse(self.m.arbeitsdatei.exists())

    def test_fremdes_team_wird_nicht_geladen(self):
        self.laden(team_konfig(name="Bisher"))
        self.dateien.append(str(self.export(team_konfig(team=2), "b.json")))
        self.antworten.append(False)                            # ungespeicherte Änderungen verwerfen
        self.assertFalse(self.f.oeffnen())
        self.assertEqual(self.m.name, "Bisher")
        self.assertIn("nicht geladen", self.f.meldungstext)
        self.assertEqual(self.meldungen[-1][0], ef.FEHLER)

    def test_ungespeichert_abbrechen_behaelt_stand(self):
        self.laden(team_konfig())
        self.antworten.append(None)                             # Abbrechen
        self.assertFalse(self.f.neu())
        self.assertEqual(len(self.m.zuordnungen), 2)

    def test_ungespeichert_ja_speichert(self):
        self.laden(team_konfig())
        self.antworten.append(True)
        self.assertTrue(self.f.neu())
        self.assertTrue(self.m.arbeitsdatei.exists())

    def test_ersetzen_nur_nach_bestaetigung(self):
        self.laden(team_konfig())
        self.f.speichern()
        vorher = sha(self.m.arbeitsdatei)
        self.dateien.append(str(self.export(vorlage_konfig(), "v.json")))
        self.assertTrue(self.f.oeffnen())
        self.antworten.append(False)
        self.assertFalse(self.f.speichern())
        self.assertEqual(sha(self.m.arbeitsdatei), vorher)
        self.antworten.append(True)
        self.assertTrue(self.f.speichern())
        self.assertIn("Sicherung", self.f.meldungstext)

    def test_konflikt_abbrechen_neu_laden_ueberschreiben(self):
        self.laden(team_konfig())
        self.f.speichern()
        self.export(team_konfig(name="Aussen"), em.ARBEITSDATEI, ordner=self.ordner)
        self.f.name_var.set("Meins")
        self.antworten.append(None)
        self.assertFalse(self.f.speichern())
        self.assertIn("Konflikt", self.f.meldungstext)
        self.antworten.append(True)
        self.assertTrue(self.f.speichern())
        self.assertEqual(konf.lade_json(self.m.arbeitsdatei)["name"], "Meins")
        self.export(team_konfig(name="Wieder aussen"), em.ARBEITSDATEI, ordner=self.ordner)
        self.f.name_var.set("Nochmals")
        self.antworten.append(False)                            # neu laden
        self.assertFalse(self.f.speichern())
        self.assertEqual(self.m.name, "Wieder aussen")
        self.assertEqual(self.f.name_var.get(), "Wieder aussen")

    def test_export(self):
        self.laden(team_konfig())
        ziel = self.extern / "abgabe.json"
        self.dateien.append(str(ziel))
        self.assertTrue(self.f.exportieren())
        self.assertTrue(ziel.exists())
        self.dateien.append(str(ziel))
        self.antworten.append(False)
        self.assertFalse(self.f.exportieren())
        self.dateien.append(str(self.m.aktive_datei))
        self.assertFalse(self.f.exportieren())
        self.assertFalse(self.m.aktive_datei.exists())
        self.dateien.append("")
        self.assertFalse(self.f.exportieren())                  # Dialog abgebrochen

    def test_pfad_kopieren_und_ordner(self):
        self.f.pfad_kopieren()
        self.assertEqual(self.ablage, [str(self.m.arbeitsdatei)])
        self.assertIn("noch nicht gespeichert", self.f.meldungstext)
        self.f.ordner_oeffnen()
        self.assertEqual(self.geoeffnet, [str(self.ordner)])

    def test_sicherung_oeffnen(self):
        self.laden(team_konfig(name="Eins"))
        self.f.speichern()
        self.f.name_var.set("Zwei")
        self.f.speichern()
        self.dateien.append(str(self.m.sicherungen()[0]))
        self.assertTrue(self.f.sicherung_oeffnen())
        self.assertEqual(self.m.name, "Eins")
        self.assertEqual(self.m.quelle_art, "sicherung")

    def test_aktive_laden(self):
        self.assertFalse(self.f.aktive_laden())
        self.export(team_konfig(name="Aktiv"), "aktive_konfiguration.json", ordner=self.ordner)
        self.assertTrue(self.f.aktive_laden())
        self.assertIn("gleich", self.m.vergleich_aktiv())
        self.assertIn("entspricht", self.f.bridge_label.cget("text"))

    def test_titel_zeigt_aenderungen(self):
        self.laden(team_konfig())
        self.f.speichern()
        self.assertFalse(self.root.title().startswith("●"))
        self.f.name_var.set("x")
        self.assertTrue(self.root.title().startswith("●"))

    def test_knoepfe_ohne_auswahl_gesperrt(self):
        self.laden(team_konfig())
        self.f.tabelle.selection_remove(*self.f.tabelle.selection())
        self.root.update_idletasks()
        self.f._knoepfe_setzen()
        self.assertTrue(self.f.knoepfe["loeschen"].instate(["disabled"]))
        self.assertFalse(self.f.bearbeiten())

    def test_strg_s_speichert(self):
        self.laden(team_konfig())
        self.root.deiconify()
        self.root.focus_force()
        self.root.update()
        self.root.event_generate("<Control-s>")
        self.root.update()
        self.assertTrue(self.m.arbeitsdatei.exists())
        self.assertFalse(self.m.geaendert)

    def test_schliessen(self):
        self.laden(team_konfig())
        self.antworten.append(None)
        self.assertFalse(self.f.schliessen_anfrage())
        self.antworten.append(False)
        self.assertTrue(self.f.schliessen_anfrage())
        self.assertTrue(self.f.geschlossen)


class TestMeldungNachOeffnen(TkBasis):
    """Befund P-3: Die Meldungszeile nennt nach «Öffnen …» den tatsächlichen Ladeort, nicht die vorherige Quelle."""

    def kopfzeile(self):
        return self.f.quelle_label.cget("text")

    def arbeitsdatei_anlegen(self):
        self.laden(team_konfig(name="Arbeit"), "erst.json")
        self.assertTrue(self.f.speichern())
        self.assertTrue(self.f.arbeitsdatei_beim_start())
        self.assertIn("Arbeitsdatei geladen", self.f.meldungstext)

    def test_exportdatei_nach_arbeitsdatei(self):
        self.arbeitsdatei_anlegen()
        self.dateien.append(str(self.export(team_konfig(name="Neu"), "neu.json")))
        self.assertTrue(self.f.oeffnen())
        self.assertTrue(self.f.meldungstext.startswith("Geladen (geöffnete Datei: neu.json)."), self.f.meldungstext)
        self.assertNotIn("Arbeitsdatei)", self.f.meldungstext)
        self.assertIn("geöffnete Datei: neu.json", self.kopfzeile())

    def test_arbeitsdatei_nach_exportdatei(self):
        self.arbeitsdatei_anlegen()
        self.dateien.append(str(self.export(team_konfig(name="Neu"), "neu.json")))
        self.assertTrue(self.f.oeffnen())
        self.antworten.append(False)                            # Änderungen gegenüber der Arbeitsdatei verwerfen
        self.dateien.append(str(self.m.arbeitsdatei))
        self.assertTrue(self.f.oeffnen())
        self.assertTrue(self.f.meldungstext.startswith("Geladen (Arbeitsdatei)."), self.f.meldungstext)

    def test_vorlage(self):
        self.arbeitsdatei_anlegen()
        self.dateien.append(str(self.export(vorlage_konfig(), "v.json")))
        self.assertTrue(self.f.oeffnen())
        self.assertTrue(self.f.meldungstext.startswith("Vorlage als Kopie für Team 1 geladen."), self.f.meldungstext)

    def test_sicherung_ueber_oeffnen(self):
        self.arbeitsdatei_anlegen()
        self.f.name_var.set("Zwei")
        self.assertTrue(self.f.speichern())
        sicherung = self.m.sicherungen()[0]
        self.dateien.append(str(sicherung))
        self.assertTrue(self.f.oeffnen())
        self.assertEqual(self.m.quelle_art, "sicherung")
        self.assertTrue(self.f.meldungstext.startswith(f"Geladen (Sicherung: {sicherung.name})."),
                        self.f.meldungstext)

    def test_abbruch_laesst_stand_und_meldung(self):
        self.arbeitsdatei_anlegen()
        vorher = (self.f.meldungstext, self.kopfzeile(), self.m.quelle_art)
        self.dateien.append("")                                 # Dateidialog abgebrochen
        self.assertFalse(self.f.oeffnen())
        self.assertEqual((self.f.meldungstext, self.kopfzeile(), self.m.quelle_art), vorher)

    def test_ladefehler_meldet_fehler_statt_erfolg(self):
        self.arbeitsdatei_anlegen()
        kopf = self.kopfzeile()
        for pfad in (self.datei("{kein json", "kaputt.json"), self.export(team_konfig(team=2), "team2.json"),
                     self.extern / "fehlt.json"):
            self.dateien.append(str(pfad))
            self.assertFalse(self.f.oeffnen())
            self.assertTrue(self.f.meldungstext.startswith("Die Datei wurde nicht geladen. Der bisherige Stand bleibt."),
                            self.f.meldungstext)
            self.assertNotIn("Geladen (", self.f.meldungstext)
            self.assertEqual(self.meldungen[-1][0], ef.FEHLER)
            self.assertEqual(self.kopfzeile(), kopf)
            self.assertEqual(self.m.quelle_art, "arbeitsdatei")
            self.assertEqual(self.m.name, "Arbeit")


@unittest.skipIf(TK_GRUND, TK_GRUND)
class TestDialog(TkBasis):
    def dialog(self, zuordnung=None, index=None):
        self.m.datei_laden(self.export(team_konfig()))
        zuordnung = zuordnung or mapping.Zuordnung("", "", "", "1.001", "mqtt_zu_knx")
        d = ZuordnungDialog(self.root, "Test", zuordnung, lambda k: self.m.kandidat_pruefen(k, index),
                            fragen=self._antwort)
        return d

    def test_alle_felder(self):
        d = self.dialog()
        d.bezeichnung.set(" Storen Büro ")
        d.topic.set("Storen/Buero")
        d.ga.set("2/1/3")
        d.richtung.set(ef.richtung_text("bidirektional"))
        d.dpt.set(ef.dpt_text("1.008"))
        d._dpt_hinweis_setzen()
        self.assertIn("UP, DOWN", d.dpt_hinweis.cget("text"))
        d.aktiv.set(False)
        d.paar_mqtt.set("auf")
        d.paar_knx.set("UP")
        self.assertTrue(d.paar_hinzufuegen())
        d.paar_mqtt.set("auf")
        d.paar_knx.set("DOWN")
        self.assertFalse(d.paar_hinzufuegen())                  # doppelter MQTT-Wert
        self.assertTrue(d.ok())
        self.assertEqual(d.ergebnis, z("Storen Büro", "Storen/Buero", "2/1/3", "1.008", "bidirektional",
                                       {"auf": "UP"}, aktiv=False))

    def test_vorbelegt_und_paar_entfernen(self):
        d = self.dialog(z("A", "A/B", "1/2/3", "1.008", "knx_zu_mqtt", {"auf": "UP"}))
        self.assertEqual(d.dpt.get(), "1.008 – Auf/Ab")
        self.assertEqual(d.richtung.get(), "KNX → MQTT")
        d.paare.selection_set(d.paare.get_children()[0])
        d.paar_entfernen()
        self.assertIsNone(d.werte().uebersetzung)

    def test_feldfehler_blockiert(self):
        d = self.dialog()
        d.bezeichnung.set("X")
        d.topic.set("Licht/X")
        d.ga.set("1/0/x")
        self.assertFalse(d.ok())
        self.assertTrue(d.fehlertext)
        self.assertIsNone(d.ergebnis)

    def test_konflikt_fragt(self):
        d = self.dialog()
        d.bezeichnung.set("Licht schalten")              # Bezeichnung schon vorhanden
        d.topic.set("Licht/X")
        d.ga.set("1/0/8")
        self.antworten.append(False)
        self.assertFalse(d.ok())
        self.assertEqual(self.gefragt, ["Konflikt mit anderen Zuordnungen"])
        self.antworten.append(True)
        self.assertTrue(d.ok())

    def test_abbrechen(self):
        d = self.dialog()
        d.abbrechen()
        self.assertIsNone(d.ergebnis)


if __name__ == "__main__":
    unittest.main()

"""
Unit-Tests für editor.modell (AP13, E37): Laden, Bearbeiten aller Felder, Anlegen und Löschen, Aktivieren,
Prüfen, Speichern und erneut Laden, Konflikte, Sicherungen, Export und Teamtrennung.

Prüfpunkte des Auftrags (Nummern 1–12) stehen jeweils im Docstring. Alles offline in temporären Ordnern.
"""

import json
import os
import unittest
from unittest import mock

import _pfad  # noqa: F401
from _daten import TempBasis, sha, team_konfig, vorlage_konfig, z

from common import import_export as ie
from common import konfiguration as konf
from common import mapping
from editor import modell as em
from editor.modell import BestaetigungNoetig, EditorFehler, EditorModell, Konflikt


class Basis(TempBasis):
    def setUp(self):
        super().setUp()
        self.m = EditorModell(1, self.ordner)

    def gespeichert(self):
        return ie.importiere(konf.lade_json(self.m.arbeitsdatei), erwartetes_team=1)


class TestLaden(Basis):
    """Prüfpunkt 1: Konfiguration laden."""

    def test_neu_ist_leer_und_nicht_gespeichert(self):
        self.assertEqual(self.m.name, "Team 1")
        self.assertEqual(self.m.zuordnungen, [])
        self.assertEqual(self.m.quelle_art, "neu")
        self.assertFalse(self.m.geaendert)
        self.assertFalse(self.m.arbeitsdatei.exists())

    def test_teamdatei_laden(self):
        self.m.datei_laden(self.export(team_konfig()))
        self.assertEqual(self.m.name, "Mapping A")
        self.assertEqual([x.bezeichnung for x in self.m.zuordnungen], ["Licht schalten", "Licht Status"])
        self.assertEqual(self.m.quelle_art, "datei")
        self.assertTrue(self.m.geaendert)                     # noch nicht in der Arbeitsdatei

    def test_arbeitsdatei_laden(self):
        self.export(team_konfig(), em.ARBEITSDATEI, ordner=self.ordner)
        self.m.arbeitsdatei_laden()
        self.assertEqual(self.m.quelle_art, "arbeitsdatei")
        self.assertFalse(self.m.geaendert)
        self.assertEqual(len(self.m.zuordnungen), 2)

    def test_arbeitsdatei_fehlt(self):
        with self.assertRaises(EditorFehler):
            self.m.arbeitsdatei_laden()

    def test_vorlage_wird_kopie_fuer_das_team(self):
        pfad = self.export(vorlage_konfig())
        vorher = sha(pfad)
        self.m.datei_laden(pfad)
        self.assertEqual(self.m.quelle_art, "vorlage")
        self.assertEqual(self.m.konfiguration().team, 1)
        self.assertIsNone(self.m.herkunft)
        self.assertEqual(len(self.m.zuordnungen), 3)
        self.assertTrue(self.m.geaendert)
        self.assertEqual(sha(pfad), vorher)                   # Prüfpunkt 10: Vorlage unverändert

    def test_aktive_konfiguration_laden(self):
        self.export(team_konfig(name="Aktiv"), "aktive_konfiguration.json", ordner=self.ordner)
        self.m.aktive_laden()
        self.assertEqual(self.m.name, "Aktiv")
        self.assertEqual(self.m.quelle_art, "aktive")

    def test_aktive_fehlt(self):
        with self.assertRaises(EditorFehler):
            self.m.aktive_laden()

    def test_herkunft_bleibt_beim_laden(self):
        herkunft = {"version": 3, "vorlage": "Vorlage Licht", "vorlage_version": 2}
        self.m.datei_laden(self.export(team_konfig(), herkunft=herkunft))
        self.assertEqual(self.m.herkunft, herkunft)


class TestLadenAbgelehnt(Basis):
    """Prüfpunkte 9 und 12: fremde Teams und ungültige Dateien werden nicht geladen; der Stand bleibt."""

    def setUp(self):
        super().setUp()
        self.m.datei_laden(self.export(team_konfig(name="Bisher"), "bisher.json"))

    def pruefe_unveraendert(self):
        self.assertEqual(self.m.name, "Bisher")
        self.assertEqual(len(self.m.zuordnungen), 2)

    def test_anderes_team(self):
        with self.assertRaises(mapping.ValidierungsFehler) as cm:
            self.m.datei_laden(self.export(team_konfig(team=2)))
        self.assertIn("gehört zu Team 2; dieser Editor bearbeitet nur Team 1", cm.exception.fehler[0])
        self.pruefe_unveraendert()

    def test_kein_json(self):
        with self.assertRaises(konf.KonfigurationsFehler):
            self.m.datei_laden(self.datei("{kaputt"))
        self.pruefe_unveraendert()

    def test_nicht_utf8(self):
        with self.assertRaises(konf.KonfigurationsFehler):
            self.m.datei_laden(self.datei(b"\xff\xfe{}"))
        self.pruefe_unveraendert()

    def test_falsches_format(self):
        with self.assertRaises(mapping.ValidierungsFehler):
            self.m.datei_laden(self.datei({"format": "anders", "zuordnungen": []}))
        self.pruefe_unveraendert()

    def test_unbekanntes_feld(self):
        daten = ie.exportiere(team_konfig())
        daten["extra"] = 1
        with self.assertRaises(mapping.ValidierungsFehler):
            self.m.datei_laden(self.datei(daten))
        self.pruefe_unveraendert()

    def test_ungueltiger_inhalt(self):
        daten = ie.exportiere(team_konfig())
        daten["zuordnungen"][0]["gruppenadresse"] = "99/0/1"
        with self.assertRaises(mapping.ValidierungsFehler):
            self.m.datei_laden(self.datei(daten))
        self.pruefe_unveraendert()

    def test_zu_gross(self):
        pfad = self.extern / "gross.json"
        pfad.write_bytes(b" " * (ie.MAX_DATEI_BYTES + 1))
        with self.assertRaises(konf.KonfigurationsFehler):
            self.m.datei_laden(pfad)
        self.pruefe_unveraendert()

    def test_zu_viele_zuordnungen(self):
        daten = ie.exportiere(team_konfig())
        daten["zuordnungen"] = daten["zuordnungen"] * 300
        with self.assertRaises(mapping.ValidierungsFehler):
            self.m.datei_laden(self.datei(daten))
        self.pruefe_unveraendert()

    def test_surrogat(self):
        text = json.dumps(ie.exportiere(team_konfig())).replace("Mapping A", "\\ud800")
        with self.assertRaises(mapping.ValidierungsFehler):
            self.m.datei_laden(self.datei(text))
        self.pruefe_unveraendert()

    def test_fehlende_datei(self):
        with self.assertRaises(konf.KonfigurationsFehler):
            self.m.datei_laden(self.extern / "gibt_es_nicht.json")
        self.pruefe_unveraendert()


class TestBearbeiten(Basis):
    """Prüfpunkte 2–4: alle Felder ändern, Zuordnungen anlegen und löschen, aktivieren und deaktivieren."""

    def setUp(self):
        super().setUp()
        self.m.datei_laden(self.export(team_konfig()))

    def test_alle_felder_aendern(self):
        neu = z("Dimmer Büro", "Beleuchtung/Buero/Dimmer", "3/2/1", "5.001", "bidirektional",
                {"hell": "100", "dunkel": "0"}, aktiv=False)
        self.m.ersetzen(0, neu)
        self.m.name_setzen("Neuer Name")
        self.assertEqual(self.m.zuordnungen[0], neu)
        self.assertTrue(self.m.pruefen().gueltig)
        self.m.speichern(ersetzen_bestaetigt=True)
        k = self.gespeichert()
        self.assertEqual(k.name, "Neuer Name")
        self.assertEqual(k.zuordnungen[0], neu)

    def test_jede_richtung_und_jeder_dpt(self):
        werte = {"1.001": "ON", "1.007": "INCREASE", "1.008": "UP", "3.007": "UP:3", "5.001": "50", "5.003": "90"}
        for i, (d, w) in enumerate(werte.items()):
            for j, r in enumerate(mapping.RICHTUNGEN):
                self.m.hinzufuegen(z(f"Z {d} {r}", f"T{i}/{j}", f"4/{i}/{j}", d, r, {"x": w}))
        ergebnis = self.m.pruefen()
        self.assertTrue(ergebnis.gueltig, ergebnis.fehler)

    def test_hinzufuegen_und_loeschen(self):
        self.m.hinzufuegen(z("Neu", "Neu/A", "1/0/9"), 0)
        self.assertEqual(self.m.zuordnungen[0].bezeichnung, "Neu")
        self.m.loeschen(1)
        self.assertEqual([x.bezeichnung for x in self.m.zuordnungen], ["Neu", "Licht Status"])
        self.m.speichern()
        self.assertEqual([x.bezeichnung for x in self.gespeichert().zuordnungen], ["Neu", "Licht Status"])

    def test_alle_loeschen_ist_gueltig(self):
        self.m.loeschen(0)
        self.m.loeschen(0)
        self.assertTrue(self.m.pruefen().gueltig)

    def test_aktivieren_deaktivieren(self):
        self.m.aktiv_setzen(0, False)
        self.m.speichern()
        self.assertFalse(self.gespeichert().zuordnungen[0].aktiv)
        self.m.aktiv_setzen(0, True)
        self.m.speichern()
        self.assertTrue(self.gespeichert().zuordnungen[0].aktiv)

    def test_verschieben(self):
        self.assertEqual(self.m.verschieben(0, 1), 1)
        self.assertEqual(self.m.zuordnungen[0].bezeichnung, "Licht Status")
        self.assertEqual(self.m.verschieben(0, -1), 0)          # am Rand: bleibt

    def test_duplizieren_eindeutig_und_inaktiv(self):
        i = self.m.duplizieren(0)
        self.assertEqual((i, self.m.zuordnungen[i].bezeichnung), (1, "Licht schalten (Kopie)"))
        j = self.m.duplizieren(0)
        self.assertEqual((j, self.m.zuordnungen[j].bezeichnung), (1, "Licht schalten (Kopie 2)"))
        self.assertFalse(any(x.aktiv for x in self.m.zuordnungen[1:3]))
        self.assertTrue(self.m.pruefen().gueltig)

    def test_ungueltiger_index(self):
        for index in (-1, 2, "0", True, None):
            with self.subTest(index=index), self.assertRaises(EditorFehler):
                self.m.loeschen(index)

    def test_hoechstens_500(self):
        self.m.zuordnungen = [z(f"Z{i}", f"T/{i}", f"1/{i // 256}/{i % 256}") for i in range(ie.MAX_ZUORDNUNGEN)]
        with self.assertRaises(EditorFehler):
            self.m.hinzufuegen(z("zuviel", "T/x", "5/0/1"))

    def test_kopien_sind_unabhaengig(self):
        tabelle = {"a": "ON"}
        self.m.hinzufuegen(z("Ue", "Ue/A", "1/0/7", uebersetzung=tabelle))
        tabelle["b"] = "OFF"
        self.assertEqual(self.m.zuordnungen[-1].uebersetzung, {"a": "ON"})


class TestKandidat(Basis):
    def setUp(self):
        super().setUp()
        self.m.datei_laden(self.export(team_konfig()))

    def test_feldfehler(self):
        feld, neu = self.m.kandidat_pruefen(z("", "Licht/B", "1/0/2"))
        self.assertTrue(feld)
        feld, _ = self.m.kandidat_pruefen(z("X", "Licht/B", "1/0/2", "1.001", uebersetzung={"a": "UP"}))
        self.assertTrue(feld)

    def test_konflikt_mit_anderen(self):
        feld, neu = self.m.kandidat_pruefen(z("Licht schalten", "Licht/B", "1/0/2"))
        self.assertEqual(feld, [])
        self.assertTrue(neu)

    def test_bearbeiten_ohne_neue_konflikte(self):
        feld, neu = self.m.kandidat_pruefen(z("Licht schalten", "Licht/A", "1/0/1", aktiv=False), 0)
        self.assertEqual((feld, neu), ([], []))


class TestPruefenUndSpeichern(Basis):
    """Prüfpunkte 5 und 6: Ungültiges wird nie gespeichert; Gespeichertes lässt sich wieder laden."""

    def test_ungueltig_wird_nicht_gespeichert(self):
        self.m.hinzufuegen(z("A", "Licht/A", "1/0/1"))
        self.m.hinzufuegen(z("A", "Licht/B", "1/0/2"))          # doppelte Bezeichnung
        ergebnis = self.m.pruefen()
        self.assertFalse(ergebnis.gueltig)
        with self.assertRaises(mapping.ValidierungsFehler):
            self.m.speichern()
        self.assertFalse(self.m.arbeitsdatei.exists())

    def test_ungueltig_laesst_bestehende_datei_unveraendert(self):
        self.m.datei_laden(self.export(team_konfig()))
        self.m.speichern()
        vorher = sha(self.m.arbeitsdatei)
        for falsch in (z("B", "/absolut", "1/0/3"), z("C", "Licht/C", "1/0/x"), z("D", "Licht/D", "1/0/4", "9.001"),
                       z("E", "Licht/E", "1/0/5", richtung="seitwaerts")):
            with self.subTest(falsch=falsch):
                self.m.hinzufuegen(falsch)
                with self.assertRaises(mapping.ValidierungsFehler):
                    self.m.speichern()
                self.assertEqual(sha(self.m.arbeitsdatei), vorher)
                self.m.loeschen(len(self.m.zuordnungen) - 1)

    def test_leerer_name_ungueltig(self):
        self.m.name_setzen(" ")
        self.assertFalse(self.m.pruefen().gueltig)

    def test_speichern_und_erneut_laden(self):
        self.m.datei_laden(self.export(team_konfig()))
        ergebnis = self.m.speichern()
        self.assertIsNone(ergebnis.sicherung)
        self.assertFalse(self.m.geaendert)
        self.assertEqual(self.m.quelle_art, "arbeitsdatei")
        neu = EditorModell(1, self.ordner)
        neu.arbeitsdatei_laden()
        self.assertEqual(neu.inhalt(), self.m.inhalt())
        daten = konf.lade_json(self.m.arbeitsdatei)
        self.assertEqual((daten["format"], daten["format_version"], daten["art"], daten["team"]),
                         (ie.FORMAT, 1, "team", 1))

    def test_atomar_bei_schreibfehler(self):
        self.m.datei_laden(self.export(team_konfig()))
        self.m.speichern()
        vorher = sha(self.m.arbeitsdatei)
        self.m.name_setzen("Geändert")
        echt = os.replace

        def ersetzen(quelle, ziel):
            if os.path.basename(ziel) == em.ARBEITSDATEI:
                raise OSError("gesperrt")
            return echt(quelle, ziel)

        with mock.patch("common.konfiguration.os.replace", side_effect=ersetzen):
            with self.assertRaises((OSError, konf.KonfigurationsFehler)):
                self.m.speichern()
        self.assertEqual(sha(self.m.arbeitsdatei), vorher)
        self.assertEqual([p.name for p in self.ordner.iterdir() if p.name.endswith(".tmp")], [])
        self.assertTrue(self.m.geaendert)

    def test_herkunft_nur_bei_unveraendertem_inhalt(self):
        herkunft = {"version": 3, "vorlage": "Vorlage Licht", "vorlage_version": 2}
        self.m.datei_laden(self.export(team_konfig(), herkunft=herkunft))
        self.m.speichern()
        self.assertEqual(konf.lade_json(self.m.arbeitsdatei)["herkunft"], herkunft)
        self.m.aktiv_setzen(0, False)
        self.m.speichern()
        self.assertNotIn("herkunft", konf.lade_json(self.m.arbeitsdatei))

    def test_hinweise(self):
        self.m.hinzufuegen(z("Nur inaktiv", "Licht/X", "1/0/8", aktiv=False))
        ergebnis = self.m.pruefen()
        self.assertTrue(ergebnis.gueltig)
        self.assertIsInstance(ergebnis.hinweise, tuple)


class TestKonfliktUndErsetzen(Basis):
    """Prüfpunkt 12: Versionskonflikte und Überschreiben werden erkannt; nichts geht unbemerkt verloren."""

    def setUp(self):
        super().setUp()
        self.m.datei_laden(self.export(team_konfig()))
        self.m.speichern()

    def test_aussen_geaendert_ist_konflikt(self):
        self.export(team_konfig(name="Von aussen"), em.ARBEITSDATEI, ordner=self.ordner)
        aussen = sha(self.m.arbeitsdatei)
        self.m.name_setzen("Meins")
        with self.assertRaises(Konflikt):
            self.m.speichern()
        self.assertEqual(sha(self.m.arbeitsdatei), aussen)
        ergebnis = self.m.speichern(konflikt_ueberschreiben=True)
        self.assertEqual(self.gespeichert().name, "Meins")
        self.assertEqual(sha(ergebnis.sicherung), aussen)       # fremde Fassung gesichert

    def test_aussen_geloescht_ist_konflikt(self):
        self.m.arbeitsdatei.unlink()
        self.m.name_setzen("Meins")
        with self.assertRaises(Konflikt):
            self.m.speichern()
        self.assertFalse(self.m.arbeitsdatei.exists())

    def test_zwei_editoren_gleiches_team(self):
        zweiter = EditorModell(1, self.ordner)
        zweiter.arbeitsdatei_laden()
        zweiter.name_setzen("Zweiter")
        zweiter.speichern()
        self.m.name_setzen("Erster")
        with self.assertRaises(Konflikt):
            self.m.speichern()

    def test_andere_quelle_braucht_bestaetigung(self):
        vorher = sha(self.m.arbeitsdatei)
        for laden in (lambda: self.m.datei_laden(self.export(team_konfig(name="Andere"), "andere.json")),
                      lambda: self.m.datei_laden(self.export(vorlage_konfig(), "vorlage.json")),
                      lambda: self.m.neu()):
            with self.subTest():
                laden()
                with self.assertRaises(BestaetigungNoetig) as cm:
                    self.m.speichern()
                self.assertEqual(cm.exception.grund, "ersetzen")
                self.assertEqual(sha(self.m.arbeitsdatei), vorher)

    def test_bestaetigt_ersetzt_mit_sicherung(self):
        vorher = sha(self.m.arbeitsdatei)
        self.m.datei_laden(self.export(team_konfig(name="Andere"), "andere.json"))
        ergebnis = self.m.speichern(ersetzen_bestaetigt=True)
        self.assertEqual(self.gespeichert().name, "Andere")
        self.assertEqual(sha(ergebnis.sicherung), vorher)

    def test_gleicher_inhalt_ohne_bestaetigung(self):
        self.m.datei_laden(self.export(team_konfig(), "gleich.json"))
        self.assertFalse(self.m.geaendert)
        self.m.speichern()


class TestSicherungen(Basis):
    def test_sicherung_vor_jedem_ueberschreiben_und_wiederherstellen(self):
        self.m.datei_laden(self.export(team_konfig(name="Eins")))
        self.m.speichern()
        eins = sha(self.m.arbeitsdatei)
        self.m.name_setzen("Zwei")
        ergebnis = self.m.speichern()
        self.assertEqual(sha(ergebnis.sicherung), eins)
        self.assertEqual(self.m.sicherungen(), [ergebnis.sicherung])
        self.m.datei_laden(ergebnis.sicherung)
        self.assertEqual(self.m.quelle_art, "sicherung")
        self.assertEqual(self.m.name, "Eins")
        self.m.speichern(ersetzen_bestaetigt=True)
        self.assertEqual(self.gespeichert().name, "Eins")
        self.assertEqual(len(self.m.sicherungen()), 2)

    def test_hoechstens_max_sicherungen(self):
        self.m.datei_laden(self.export(team_konfig()))
        self.m.speichern()
        for i in range(em.MAX_SICHERUNGEN + 3):
            self.m.name_setzen(f"Stand {i}")
            self.m.speichern()
        liste = self.m.sicherungen()
        self.assertEqual(len(liste), em.MAX_SICHERUNGEN)
        self.assertEqual(liste, sorted(liste, key=lambda p: p.name, reverse=True))

    def test_sicherungsfehler_verhindert_speichern(self):
        self.m.datei_laden(self.export(team_konfig()))
        self.m.speichern()
        vorher = sha(self.m.arbeitsdatei)
        self.m.name_setzen("Neu")
        with mock.patch("editor.modell.os.replace", side_effect=OSError("voll")):
            with self.assertRaises(EditorFehler):
                self.m.speichern()
        self.assertEqual(sha(self.m.arbeitsdatei), vorher)

    def test_fremde_dateien_im_sicherungsordner_bleiben(self):
        self.m.sicherungsordner.mkdir()
        fremd = self.m.sicherungsordner / "notiz.txt"
        fremd.write_text("x", encoding="utf-8")
        self.assertEqual(self.m.sicherungen(), [])
        self.assertTrue(fremd.exists())


class TestExport(Basis):
    def setUp(self):
        super().setUp()
        self.m.datei_laden(self.export(team_konfig()))

    def test_export_und_reimport(self):
        ziel = self.m.exportieren(self.extern / "export.json")
        self.assertEqual(ie.importiere(konf.lade_json(ziel), erwartetes_team=1).name, "Mapping A")
        self.assertFalse(self.m.arbeitsdatei.exists())         # Export schreibt die Arbeitsdatei nicht
        neu = EditorModell(1, self.ordner)
        neu.datei_laden(ziel)
        self.assertEqual(neu.inhalt(), self.m.inhalt())

    def test_bestehende_datei_nur_mit_bestaetigung(self):
        ziel = self.m.exportieren(self.extern / "export.json")
        with self.assertRaises(BestaetigungNoetig):
            self.m.exportieren(ziel)
        self.m.exportieren(ziel, ueberschreiben=True)

    def test_geschuetzte_ziele(self):
        aktiv = self.export(team_konfig(), "aktive_konfiguration.json", ordner=self.ordner)
        vorlage = self.export(vorlage_konfig(), "vorlage.json")
        fremd = self.export(team_konfig(team=2), "team2.json")
        stand = {p: sha(p) for p in (aktiv, vorlage, fremd)}
        for ziel in (aktiv, self.m.arbeitsdatei, vorlage, fremd):
            with self.subTest(ziel=ziel.name), self.assertRaises(EditorFehler):
                self.m.exportieren(ziel, ueberschreiben=True)
        self.assertEqual({p: sha(p) for p in stand}, stand)
        with self.assertRaises(EditorFehler):
            self.m.exportieren(self.extern, ueberschreiben=True)

    def test_ungueltig_wird_nicht_exportiert(self):
        self.m.hinzufuegen(z("Licht schalten", "Licht/Z", "1/0/9"))
        with self.assertRaises(mapping.ValidierungsFehler):
            self.m.exportieren(self.extern / "x.json")
        self.assertFalse((self.extern / "x.json").exists())


class TestVergleichAktiv(Basis):
    def test_zustaende(self):
        self.assertEqual(self.m.vergleich_aktiv(), "keine")
        aktiv = self.m.aktive_datei
        aktiv.write_text("{", encoding="utf-8")
        self.assertEqual(self.m.vergleich_aktiv(), "ungueltig")
        self.export(team_konfig(), aktiv.name, ordner=self.ordner)
        self.assertEqual(self.m.vergleich_aktiv(), "abweichend")
        self.m.datei_laden(aktiv)
        self.assertEqual(self.m.vergleich_aktiv(), "gleich")


class TestTeamtrennung(TempBasis):
    """Prüfpunkt 9: Team A kann die Konfiguration von Team B nicht ändern."""

    def test_eigene_ordner(self):
        ordner2 = self.basis / "team2"
        ordner2.mkdir()
        b = EditorModell(2, ordner2)
        b.datei_laden(self.export(team_konfig(team=2), "b.json"))
        b.speichern()
        stand_b = sha(b.arbeitsdatei)
        a = EditorModell(1, self.ordner)
        with self.assertRaises(mapping.ValidierungsFehler):
            a.datei_laden(b.arbeitsdatei)                     # Teamdatei von B
        with self.assertRaises(EditorFehler):
            a.exportieren(b.arbeitsdatei, ueberschreiben=True)
        a.datei_laden(self.export(team_konfig(team=1), "a.json"))
        a.speichern()
        self.assertEqual(sha(b.arbeitsdatei), stand_b)
        self.assertNotEqual(a.arbeitsdatei, b.arbeitsdatei)

    def test_ungueltige_teamnummer(self):
        for team in (0, 11, "1", True):
            with self.subTest(team=team), self.assertRaises(Exception):
                EditorModell(team, self.ordner)


class TestPruefeWieBridge(TempBasis):
    def test_groesse(self):
        daten = ie.exportiere(team_konfig())
        groesse = len(json.dumps(daten, ensure_ascii=False, indent=2).encode())
        with mock.patch.object(ie, "MAX_DATEI_BYTES", groesse):
            em.pruefe_wie_bridge(daten, 1)                     # genau an der Grenze: zulässig
        with mock.patch.object(ie, "MAX_DATEI_BYTES", groesse - 1), self.assertRaises(mapping.ValidierungsFehler):
            em.pruefe_wie_bridge(daten, 1)

    def test_vorlage_abgelehnt(self):
        with self.assertRaises(mapping.ValidierungsFehler):
            em.pruefe_wie_bridge(ie.exportiere(vorlage_konfig()), 1)

    def test_fingerabdruck(self):
        pfad = self.datei("abc", "f.txt")
        self.assertEqual(em.fingerabdruck(pfad), sha(pfad))
        self.assertIsNone(em.fingerabdruck(self.extern / "fehlt"))


class TestStatisch(unittest.TestCase):
    def test_kein_netz_keine_datenbank(self):
        quelle = "\n".join(p.read_text(encoding="utf-8") for p in (_pfad.SRC / "editor").glob("*.py"))
        for verboten in ("paho", "xknx", "sqlite3", "socket", "dozent", "urllib", "uebernehmen("):
            with self.subTest(verboten=verboten):
                self.assertNotIn(verboten, quelle)

    def test_dateien_lf(self):
        for p in (_pfad.SRC / "editor").glob("*.py"):
            with self.subTest(datei=p.name):
                self.assertNotIn(b"\r\n", p.read_bytes())


if __name__ == "__main__":
    unittest.main()

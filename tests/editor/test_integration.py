"""
Integrationstests AP13 (E37) mit den echten Bausteinen von Bridge und Dozenten-Anwendung, offline:

- Prüfpunkt 7: Die Bridge übernimmt die gespeicherte Arbeitsdatei unverändert (AktiveKonfiguration.uebernehmen).
- Prüfpunkt 8: Nach einem Neustart der Bridge ist die Konfiguration weiter aktiv (AktiveKonfiguration.starten).
- Prüfpunkt 9: Teamtrennung auch in der Bridge (Datei von Team 1 wird von Team 2 abgelehnt).
- Prüfpunkt 10: Die Vorlage in der Datenbank der Lehrperson bleibt unverändert.
- Prüfpunkt 11: Die Lehrperson kann die Datei empfangen, ansehen und importieren (import_lesen/import_uebernehmen).
- Datenhoheit: Weder Export noch Import der Lehrperson verändern die Arbeitsdatei des Teams.
- Gleichwertigkeit: Die Prüfung des Editors entscheidet wie die Übernahme der Bridge.
"""

import json
import unittest

import _pfad  # noqa: F401
from _daten import TempBasis, sha, team_konfig, vorlage_konfig, z

from bridge.aktive_konfig import AktiveKonfiguration
from bridge.engine import EngineTabelle, MappingEngine
from common import import_export as ie
from common import konfiguration as konf
from common import mapping
from dozent.mappings import MappingVerwaltung
from editor import modell as em
from editor.modell import EditorModell


def leere_engine():
    return MappingEngine(EngineTabelle.aus_konfiguration(mapping.MappingKonfiguration(name="leer", team=1)))


def befehl_ga(engine, topic, wert="ON"):
    b = engine.mqtt_zu_knx(topic, wert, 0.0).befehle
    return b[0].ga if b else None


class TestBridge(TempBasis):
    def setUp(self):
        super().setUp()
        self.m = EditorModell(1, self.ordner)
        self.m.datei_laden(self.export(team_konfig()))
        self.m.hinzufuegen(z("Storen", "Storen/B", "2/0/5", "1.008", uebersetzung={"auf": "UP", "ab": "DOWN"}))
        self.m.aktiv_setzen(1, False)
        self.m.speichern()
        self.engine = leere_engine()
        self.bridge = AktiveKonfiguration(self.m.aktive_datei, 1, self.engine)

    def test_uebernahme_und_wirkung(self):
        """Prüfpunkt 7."""
        vorher = sha(self.m.arbeitsdatei)
        ergebnis = self.bridge.uebernehmen(self.m.arbeitsdatei)
        self.assertTrue(ergebnis.ok, ergebnis.fehler)
        self.assertEqual((ergebnis.name, ergebnis.anzahl), ("Mapping A", 3))
        self.assertEqual(sha(self.m.arbeitsdatei), vorher)        # Bridge ändert die Arbeitsdatei nicht
        self.assertEqual(str(befehl_ga(self.engine, "Licht/A")), "1/0/1")
        self.assertEqual(str(befehl_ga(self.engine, "Storen/B", "auf")), "2/0/5")
        self.assertEqual(self.m.vergleich_aktiv(), "gleich")

    def test_neustart(self):
        """Prüfpunkt 8: neue AktiveKonfiguration wie beim Start der Bridge."""
        self.assertTrue(self.bridge.uebernehmen(self.m.arbeitsdatei).ok)
        engine2 = leere_engine()
        start = AktiveKonfiguration(self.m.aktive_datei, 1, engine2).starten()
        self.assertTrue(start.ok, start.fehler)
        self.assertEqual(start.anzahl, 3)
        self.assertEqual(str(befehl_ga(engine2, "Storen/B", "ab")), "2/0/5")
        neu = EditorModell(1, self.ordner)                          # auch der Editor findet seinen Stand wieder
        neu.arbeitsdatei_laden()
        self.assertEqual(neu.inhalt(), self.m.inhalt())

    def test_aenderung_erst_nach_erneuter_uebernahme(self):
        self.assertTrue(self.bridge.uebernehmen(self.m.arbeitsdatei).ok)
        aktiv = sha(self.m.aktive_datei)
        self.m.ersetzen(0, z("Licht schalten", "Licht/A", "1/0/2"))
        self.m.speichern()
        self.assertEqual(sha(self.m.aktive_datei), aktiv)           # Editor schreibt die aktive Datei nie
        self.assertEqual(self.m.vergleich_aktiv(), "abweichend")
        self.assertTrue(self.bridge.uebernehmen(self.m.arbeitsdatei).ok)
        self.assertEqual(str(befehl_ga(self.engine, "Licht/A")), "1/0/2")

    def test_andere_bridge_lehnt_ab(self):
        """Prüfpunkt 9: Die Bridge von Team 2 übernimmt die Datei von Team 1 nicht."""
        ordner2 = self.basis / "team2"
        ordner2.mkdir()
        bridge2 = AktiveKonfiguration(ordner2 / "aktive_konfiguration.json", 2, leere_engine())
        ergebnis = bridge2.uebernehmen(self.m.arbeitsdatei)
        self.assertFalse(ergebnis.ok)
        self.assertIn("Team 1", " ".join(ergebnis.fehler))
        self.assertFalse((ordner2 / "aktive_konfiguration.json").exists())

    def test_editor_aus_aktiver_konfiguration(self):
        self.assertTrue(self.bridge.uebernehmen(self.m.arbeitsdatei).ok)
        aktiv = sha(self.m.aktive_datei)
        neu = EditorModell(1, self.ordner)
        neu.aktive_laden()
        neu.name_setzen("Aus aktiver")
        neu.speichern(ersetzen_bestaetigt=True)
        self.assertEqual(sha(self.m.aktive_datei), aktiv)


class TestGleichwertigkeit(TempBasis):
    """Die Prüfkette des Editors (pruefe_wie_bridge) entscheidet wie AktiveKonfiguration.uebernehmen."""

    def faelle(self):
        gut = ie.exportiere(team_konfig())
        def mit(**aenderung):
            d = json.loads(json.dumps(gut))
            d.update(aenderung)
            return d
        def zuordnung(**aenderung):
            d = json.loads(json.dumps(gut))
            d["zuordnungen"][0].update(aenderung)
            return d
        return {
            "gültig": gut,
            "anderes Team": mit(team=2),
            "Vorlage": ie.exportiere(vorlage_konfig()),
            "Formatversion": mit(format_version=2),
            "Format": mit(format="x"),
            "unbekanntes Feld": mit(extra=1),
            "ohne Team": mit(team=None),
            "leerer Name": mit(name=""),
            "zu viele": mit(zuordnungen=gut["zuordnungen"] * 251),
            "GA": zuordnung(gruppenadresse="32/0/0"),
            "DPT": zuordnung(dpt="9.001"),
            "Richtung": zuordnung(richtung="x"),
            "Topic absolut": zuordnung(topic="/Licht"),
            "Topic Platzhalter": zuordnung(topic="Licht/#"),
            "Übersetzung": zuordnung(uebersetzung={"a": "UP"}),
            "aktiv kein bool": zuordnung(aktiv="ja"),
            "doppelte Bezeichnung": zuordnung(bezeichnung="Licht Status"),
            "inaktiv": zuordnung(aktiv=False),
            "Herkunft": mit(herkunft={"version": 1, "vorlage": "V", "vorlage_version": 1}),
            "Herkunft falsch": mit(herkunft={"version": 0}),
        }

    def test_gleiche_entscheidung(self):
        for name, daten in self.faelle().items():
            with self.subTest(fall=name):
                pfad = self.datei(daten, "fall.json")
                bridge = AktiveKonfiguration(self.ordner / "aktive_konfiguration.json", 1, leere_engine())
                bridge_ok = bridge.uebernehmen(pfad).ok
                try:
                    em.pruefe_wie_bridge(konf.lade_json(pfad), 1)
                    editor_ok = True
                except mapping.ValidierungsFehler:
                    editor_ok = False
                self.assertEqual(editor_ok, bridge_ok)
                (self.ordner / "aktive_konfiguration.json").unlink(missing_ok=True)

    def test_editor_speichert_nur_was_die_bridge_annimmt(self):
        for name, daten in self.faelle().items():
            with self.subTest(fall=name):
                m = EditorModell(1, self.ordner)
                try:
                    m.datei_laden(self.datei(daten, "fall.json"))
                except (mapping.ValidierungsFehler, konf.KonfigurationsFehler):
                    continue
                m.arbeitsdatei.unlink(missing_ok=True)
                m._stempel = None
                m.speichern(ersetzen_bestaetigt=True)
                bridge = AktiveKonfiguration(self.ordner / "aktive_konfiguration.json", 1, leere_engine())
                self.assertTrue(bridge.uebernehmen(m.arbeitsdatei).ok)
                (self.ordner / "aktive_konfiguration.json").unlink(missing_ok=True)


class TestDozent(TempBasis):
    """Prüfpunkte 10 und 11 sowie Datenhoheit gegenüber der Lehrperson."""

    def setUp(self):
        super().setUp()
        self.v, _ = MappingVerwaltung.oeffnen(self.basis / "dozent.db")
        v = vorlage_konfig()
        self.v.vorlage_speichern({"name": v.name, "zuordnungen": [x.als_dict() for x in v.zuordnungen]}, None, 0)
        self.vorlage_datei = self.extern / "vorlage.json"
        self.v.export_vorlage(v.name, self.vorlage_datei)

    def vorlage_stand(self):
        konfig, version = self.v.db.vorlage_laden("Vorlage Licht")
        return [x.als_dict() for x in konfig.zuordnungen], version

    def test_vorlage_bleibt_unveraendert(self):
        """Prüfpunkt 10."""
        db_vorher, datei_vorher = self.vorlage_stand(), sha(self.vorlage_datei)
        m = EditorModell(1, self.ordner)
        m.datei_laden(self.vorlage_datei)
        m.loeschen(0)
        m.ersetzen(0, z("Anders", "Anders/A", "7/0/1"))
        m.speichern()
        with self.assertRaises(em.EditorFehler):
            m.exportieren(self.vorlage_datei, ueberschreiben=True)
        self.assertEqual(self.vorlage_stand(), db_vorher)
        self.assertEqual(sha(self.vorlage_datei), datei_vorher)
        self.assertEqual(konf.lade_json(m.arbeitsdatei)["art"], "team")

    def test_lehrperson_importiert_teamdatei(self):
        """Prüfpunkt 11: empfangen (Export des Teams), ansehen (Vorschau) und importieren."""
        m = EditorModell(1, self.ordner)
        m.datei_laden(self.vorlage_datei)
        m.name_setzen("Team 1 eigen")
        m.speichern()
        abgabe = m.exportieren(self.extern / "abgabe_team1.json")
        arbeit = sha(m.arbeitsdatei)
        vorschau = self.v.import_lesen(str(abgabe), "team", 1)
        self.assertEqual((vorschau["name"], vorschau["team_datei"], vorschau["anzahl"]), ("Team 1 eigen", 1, 3))
        ergebnis = self.v.import_uebernehmen("team", vorschau["daten"], 1, 0)
        self.assertEqual(ergebnis["team"], 1)
        self.assertEqual(self.v.team_mapping_laden(1)["name"], "Team 1 eigen")
        self.assertEqual(sha(m.arbeitsdatei), arbeit)              # Import ändert die Teamdatei nicht

    def test_export_der_lehrperson_ueberschreibt_nicht_unbemerkt(self):
        """Ein Export der Lehrperson verändert die Arbeitsdatei nicht; Ersetzen nur mit Bestätigung."""
        m = EditorModell(1, self.ordner)
        m.datei_laden(self.export(team_konfig(name="Team eigen")))
        m.speichern()
        arbeit = sha(m.arbeitsdatei)
        self.v.import_uebernehmen("team", ie.exportiere(team_konfig(name="Lehrperson")), 1, 0)
        lp_datei = self.extern / "team1_von_lehrperson.json"
        self.v.export_team(1, lp_datei)
        self.assertEqual(sha(m.arbeitsdatei), arbeit)
        m.datei_laden(lp_datei)
        with self.assertRaises(em.BestaetigungNoetig):
            m.speichern()
        self.assertEqual(sha(m.arbeitsdatei), arbeit)

    def test_lehrperson_ist_nicht_noetig(self):
        """Ohne Datenbank und ohne Datei der Lehrperson: neu anlegen, speichern, Bridge übernimmt."""
        m = EditorModell(3, self.basis / "team3")
        (self.basis / "team3").mkdir()
        m.hinzufuegen(z("Licht", "Licht/C", "1/0/3"))
        m.speichern()
        bridge = AktiveKonfiguration(m.aktive_datei, 3, leere_engine())
        self.assertTrue(bridge.uebernehmen(m.arbeitsdatei).ok)


if __name__ == "__main__":
    unittest.main()

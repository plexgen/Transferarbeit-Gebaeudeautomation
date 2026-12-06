"""
AP6, Etappe 6: Rundreise Export → Import zwischen zwei getrennten Test-Datenbanken
(Planung AP6_5d_planung.md, Etappe 6: «Export Vorlage/Team aus DB A → Import in DB B → Inhalt gleich»).

Rein additiv: nutzt nur die öffentliche Schnittstelle von MappingVerwaltung (export_vorlage, export_team,
import_lesen, import_uebernehmen). Ohne MQTT-Broker, ohne KNX Virtual, ohne Netzwerk; beide Datenbanken
liegen in einem eigenen temporären Ordner.
"""

import json
import tempfile
import unittest
from pathlib import Path

import _pfad  # noqa: F401  (macht src/ importierbar)
from dozent.mappings import BestaetigungErforderlich, MappingVerwaltung

VORLAGE = "Rundreise Büro"
TOPIC = "Büro/Licht/Decke"


def vorlage_daten():
    """Vorlage mit Übersetzung, Umlauten und einem Paar MQTT→KNX / KNX→MQTT auf demselben Topic."""
    return {"name": VORLAGE, "zuordnungen": [
        {"bezeichnung": "Büro schalten", "topic": TOPIC, "gruppenadresse": "1/0/1", "dpt": "1.001",
         "richtung": "mqtt_zu_knx", "uebersetzung": {"ein": "ON", "aus": "OFF"}, "aktiv": True},
        {"bezeichnung": "Büro Status", "topic": TOPIC, "gruppenadresse": "1/1/1", "dpt": "1.001",
         "richtung": "knx_zu_mqtt", "uebersetzung": {"ein": "ON", "aus": "OFF"}, "aktiv": True},
        {"bezeichnung": "Büro dimmen", "topic": "Büro/Licht/Dimmer", "gruppenadresse": "1/2/1", "dpt": "5.001",
         "richtung": "mqtt_zu_knx", "uebersetzung": None, "aktiv": False},
    ]}


class TestRundreise(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap6_rundreise_")
        self.ordner = Path(self._tmp.name)
        self.a, _ = MappingVerwaltung.oeffnen(self.ordner / "a.db")
        self.b, _ = MappingVerwaltung.oeffnen(self.ordner / "b.db")
        # Datenbank A: Vorlage, Zuweisung an Team 3, danach eigene Änderung in der Teamkopie
        self.a.vorlage_speichern(vorlage_daten(), "Beschreibung nur in A", 0)
        vorschau = self.a.zuweisen_vorschau(VORLAGE, [3])
        self.a.vorlage_zuweisen_team(VORLAGE, {"team": 3, "erwartete_version": 0,
                                               "erwartete_vorlagenversion": vorschau["vorlagenversion"],
                                               "ersetzen": False, "unterschiede_verwerfen": False})
        kopie = self.a.team_mapping_laden(3)
        geaendert = [dict(z) for z in kopie["zuordnungen"]]
        geaendert[2]["aktiv"] = True
        self.a.team_mapping_speichern(3, {"name": kopie["name"], "team": 3, "zuordnungen": geaendert},
                                      kopie["version"])

    def tearDown(self):
        self._tmp.cleanup()     # schlägt unter Windows fehl, falls eine Verbindung offen geblieben wäre

    def test_vorlage_rundreise(self):
        pfad = self.ordner / "vorlage.json"
        self.a.export_vorlage(VORLAGE, pfad)
        quelle = self.a.vorlage_laden(VORLAGE)

        vorschau = self.b.import_lesen(pfad, "vorlage")
        self.assertEqual(vorschau["name"], VORLAGE)
        self.assertEqual(vorschau["anzahl"], 3)
        self.assertIsNone(vorschau["bestehend"])
        self.assertIsNone(vorschau["namenskonflikt"])
        self.assertEqual(vorschau["bestaetigungen"], [])
        self.assertEqual(vorschau["herkunft"]["version"], quelle["version"])

        ergebnis = self.b.import_uebernehmen("vorlage", vorschau["daten"])
        self.assertEqual(ergebnis["version"], 1)
        ziel = self.b.vorlage_laden(VORLAGE)
        self.assertEqual(ziel["zuordnungen"], quelle["zuordnungen"])        # Inhalt vollständig gleich
        self.assertIsNone(ziel["beschreibung"])                             # Format enthält keine Beschreibung
        self.assertEqual(ziel["teams"], [])                                 # keine Teamkopien mitgenommen

        # Zweite Rundreise B → Datei → B: gleicher Inhalt, nur nach bestätigtem Ersetzen
        pfad2 = self.ordner / "vorlage_b.json"
        self.b.export_vorlage(VORLAGE, pfad2)
        self.assertEqual(json.loads(pfad2.read_text(encoding="utf-8"))["zuordnungen"],
                         json.loads(pfad.read_text(encoding="utf-8"))["zuordnungen"])
        vorschau2 = self.b.import_lesen(pfad2, "vorlage")
        self.assertEqual(vorschau2["bestaetigungen"], ["ersetzen"])
        with self.assertRaises(BestaetigungErforderlich):
            self.b.import_uebernehmen("vorlage", vorschau2["daten"], erwartete_version=1)
        self.assertEqual(self.b.vorlage_laden(VORLAGE)["version"], 1)      # nichts gespeichert

    def test_team_rundreise(self):
        pfad = self.ordner / "team3.json"
        self.a.export_team(3, pfad)
        quelle = self.a.team_mapping_laden(3)
        self.assertEqual(quelle["status"]["status"], "eigene_aenderungen")

        vorschau = self.b.import_lesen(pfad, "team", ziel_team=3)
        self.assertFalse(vorschau["anderes_team"])
        self.assertIsNone(vorschau["bestehend"])
        self.assertEqual(vorschau["bestaetigungen"], [])
        self.assertEqual(vorschau["herkunft"], {"version": quelle["version"], "vorlage": VORLAGE,
                                                "vorlage_version": 1})

        ergebnis = self.b.import_uebernehmen("team", vorschau["daten"], ziel_team=3)
        self.assertEqual(ergebnis["version"], 1)
        ziel = self.b.team_mapping_laden(3)
        self.assertEqual(ziel["zuordnungen"], quelle["zuordnungen"])        # Inhalt inkl. eigener Änderung gleich
        self.assertEqual(ziel["name"], quelle["name"])
        self.assertIsNone(ziel["herkunft"])                                 # F1: Import ohne Vorlagenbezug
        self.assertEqual(ziel["status"]["status"], "ohne_vorlage")
        # R7: nur das Zielteam ist betroffen
        for eintrag in self.b.teams_uebersicht():
            if eintrag["team"] != 3:
                self.assertIsNone(eintrag["mapping"], f"Team {eintrag['team']}")

    def test_team_rundreise_anderes_zielteam(self):
        pfad = self.ordner / "team3.json"
        self.a.export_team(3, pfad)
        quelle = self.a.team_mapping_laden(3)

        vorschau = self.b.import_lesen(pfad, "team", ziel_team=7)
        self.assertTrue(vorschau["anderes_team"])
        self.assertEqual(vorschau["bestaetigungen"], ["anderes_team"])
        with self.assertRaises(BestaetigungErforderlich):
            self.b.import_uebernehmen("team", vorschau["daten"], ziel_team=7)
        self.b.import_uebernehmen("team", vorschau["daten"], ziel_team=7, anderes_team_bestaetigt=True)
        ziel = self.b.team_mapping_laden(7)
        self.assertEqual(ziel["zuordnungen"], quelle["zuordnungen"])
        self.assertEqual(ziel["status"]["status"], "ohne_vorlage")
        self.assertIsNone(self.b.teams_uebersicht()[2]["mapping"])          # Team 3 in B unberührt

    def test_quelle_unveraendert(self):
        vorher = (self.a.vorlage_laden(VORLAGE), self.a.team_mapping_laden(3))
        self.a.export_vorlage(VORLAGE, self.ordner / "v.json")
        self.a.export_team(3, self.ordner / "t.json")
        vorschau = self.b.import_lesen(self.ordner / "t.json", "team", ziel_team=3)
        self.b.import_uebernehmen("team", vorschau["daten"], ziel_team=3)
        self.assertEqual((self.a.vorlage_laden(VORLAGE), self.a.team_mapping_laden(3)), vorher)


if __name__ == "__main__":
    unittest.main()

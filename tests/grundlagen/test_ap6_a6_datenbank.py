"""
AP6, Risiko A6 (Entscheid E-3 vom 06.12.2026): Datenbank.vorlage_speichern legt eine Vorlage nicht mehr still
neu an, wenn eine bestimmte Version erwartet wird, die Vorlage aber fehlt. Gleiche Regel wie
team_mapping_speichern. erwartete_version None (ohne Prüfung) und 0 (neu) legen weiterhin an.
"""

import tempfile
import unittest
from pathlib import Path

import _pfad  # noqa: F401  (macht src/ importierbar)
from common.datenbank import Datenbank, DatenbankFehler, VersionsKonflikt
from common.mapping import MappingKonfiguration, Zuordnung


def konfig(name="Licht", n=2):
    return MappingKonfiguration(name, None, [
        Zuordnung(f"Licht {i}", f"Licht/Raum{i}", f"1/0/{i}", "1.001", "mqtt_zu_knx") for i in range(1, n + 1)])


class TestA6VorlageSpeichern(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap6_a6_db_")
        self.db = Datenbank(Path(self._tmp.name) / "dozent.db").initialisieren()

    def tearDown(self):
        self._tmp.cleanup()   # schlägt unter Windows fehl, falls eine Verbindung offen geblieben wäre

    def anzahl_vorlagen(self):
        with self.db.verbindung() as con:
            return con.execute("SELECT COUNT(*) FROM mapping_vorlagen").fetchone()[0], \
                con.execute("SELECT COUNT(*) FROM vorlage_eintraege").fetchone()[0]

    def test_fehlende_vorlage_mit_erwarteter_version_wird_nicht_angelegt(self):
        for version in (1, 2, 7):
            with self.subTest(version=version):
                with self.assertRaises(VersionsKonflikt) as kontext:
                    self.db.vorlage_speichern(konfig(), "Text", erwartete_version=version)
                self.assertIn("existiert nicht mehr", str(kontext.exception))
                self.assertEqual(self.anzahl_vorlagen(), (0, 0))

    def test_geloeschte_vorlage_mit_alter_version_wird_nicht_neu_angelegt(self):
        self.db.vorlage_speichern(konfig(n=3), "alt", erwartete_version=0)
        self.db.vorlage_speichern(konfig(n=2), "alt", erwartete_version=1)        # Version 2
        self.db.vorlage_loeschen("Licht", 2)
        with self.assertRaises(VersionsKonflikt):
            self.db.vorlage_speichern(konfig(n=4), "alt", erwartete_version=2)
        self.assertEqual(self.anzahl_vorlagen(), (0, 0))
        with self.assertRaises(DatenbankFehler):
            self.db.vorlage_laden("Licht")

    def test_neu_anlegen_bleibt_moeglich(self):
        self.assertEqual(self.db.vorlage_speichern(konfig("A"), None, erwartete_version=0), 1)
        self.assertEqual(self.db.vorlage_speichern(konfig("B")), 1)               # ohne Versionsprüfung (None)
        self.assertEqual(self.anzahl_vorlagen(), (2, 4))

    def test_bestehende_vorlage_unveraendert_geregelt(self):
        self.db.vorlage_speichern(konfig(), None, erwartete_version=0)
        self.assertEqual(self.db.vorlage_speichern(konfig(n=3), None, erwartete_version=1), 2)
        with self.assertRaises(VersionsKonflikt):
            self.db.vorlage_speichern(konfig(n=1), None, erwartete_version=1)
        _, version = self.db.vorlage_laden("Licht")
        self.assertEqual(version, 2)


if __name__ == "__main__":
    unittest.main()

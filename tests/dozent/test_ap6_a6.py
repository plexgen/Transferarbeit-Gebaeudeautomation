"""
AP6, Risiko A6 (Entscheid E-3 vom 06.12.2026): Zeitfenster zwischen der Schreibweise-Prüfung in
MappingVerwaltung und der Transaktion in Datenbank.vorlage_speichern. Wird die Vorlage genau dort gelöscht,
muss ein Versionskonflikt gemeldet werden; die Vorlage darf nicht still mit Version 1 neu entstehen.

Das Zeitfenster wird deterministisch erzwungen: _schreibweise_pruefen läuft normal und löscht danach die
Vorlage (wie ein zweiter Benutzer). Ohne MQTT-Broker, ohne Netzwerk, eigene temporäre Datenbank.
"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _pfad  # noqa: F401  (macht src/ importierbar)
from common.datenbank import DatenbankFehler, VersionsKonflikt
from dozent.mappings import MappingVerwaltung


def vorlage(name="Licht", n=2):
    return {"name": name, "zuordnungen": [
        {"bezeichnung": f"Licht {i}", "topic": f"Licht/Raum{i}", "gruppenadresse": f"1/0/{i}", "dpt": "1.001",
         "richtung": "mqtt_zu_knx", "uebersetzung": None, "aktiv": True} for i in range(1, n + 1)]}


class TestA6Zeitfenster(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap6_a6_")
        self.ordner = Path(self._tmp.name)
        self.v, _ = MappingVerwaltung.oeffnen(self.ordner / "dozent.db")
        self.v.vorlage_speichern(vorlage(n=3), "Beschreibung", 0)

    def tearDown(self):
        self._tmp.cleanup()   # schlägt unter Windows fehl, falls eine Verbindung offen geblieben wäre

    def loeschen_nach_pruefung(self):
        """Ersetzt _schreibweise_pruefen: normale Prüfung, danach löscht «ein anderer Benutzer» die Vorlage."""
        original = MappingVerwaltung._schreibweise_pruefen

        def pruefen_und_loeschen(verwaltung, name, erwartete_version):
            eintrag = original(verwaltung, name, erwartete_version)
            verwaltung.db.vorlage_loeschen(name, eintrag["version"])
            return eintrag
        return mock.patch.object(MappingVerwaltung, "_schreibweise_pruefen", pruefen_und_loeschen)

    def assert_vorlage_fehlt(self):
        self.assertEqual(self.v.vorlagen_liste(), [])
        with self.assertRaises(DatenbankFehler):
            self.v.vorlage_laden("Licht")

    def test_bearbeiten(self):
        with self.loeschen_nach_pruefung(), self.assertRaises(VersionsKonflikt):
            self.v.vorlage_speichern(vorlage(n=2), "Beschreibung", 1)
        self.assert_vorlage_fehlt()

    def test_import_ersetzen(self):
        pfad = self.ordner / "licht.json"
        self.v.export_vorlage("Licht", pfad)
        vorschau = self.v.import_lesen(pfad, "vorlage")
        self.assertEqual(vorschau["bestehend"]["version"], 1)
        with self.loeschen_nach_pruefung(), self.assertRaises(VersionsKonflikt):
            self.v.import_uebernehmen("vorlage", vorschau["daten"], erwartete_version=1, ersetzen=True)
        self.assert_vorlage_fehlt()

    def test_ohne_zeitfenster_unveraendert(self):
        self.assertEqual(self.v.vorlage_speichern(vorlage(n=2), "neu", 1)["version"], 2)
        self.v.vorlage_loeschen("Licht", 2)
        with self.assertRaises(DatenbankFehler):                 # F2: Prüfung vor der Transaktion wie bisher
            self.v.vorlage_speichern(vorlage(n=2), "neu", 2)
        self.assert_vorlage_fehlt()


if __name__ == "__main__":
    unittest.main()

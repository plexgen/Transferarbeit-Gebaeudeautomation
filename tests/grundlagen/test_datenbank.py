import os
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import _pfad
from common import datenbank
from common.datenbank import Datenbank, DatenbankFehler, VersionsKonflikt
from common.mapping import MappingKonfiguration, ValidierungsFehler, Zuordnung


def zuordnungen(n=2, praefix="Licht"):
    return [Zuordnung(f"{praefix} {i}", f"{praefix}/Raum{i}", f"1/0/{i}", "1.001", "bidirektional",
                      {"EIN": "ON", "AUS": "OFF"} if i == 1 else None) for i in range(1, n + 1)]


class Basis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap3_db_")
        self.pfad = Path(self._tmp.name) / "dozent.db"
        self.db = Datenbank(self.pfad).initialisieren()

    def tearDown(self):
        self._tmp.cleanup()   # schlägt unter Windows fehl, falls eine Verbindung offen geblieben wäre


class TestSchema(Basis):
    def test_schema_und_version(self):
        with self.db.verbindung() as con:
            self.assertEqual(con.execute("PRAGMA user_version").fetchone()[0], datenbank.SCHEMA_VERSION)
            tabellen = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertEqual(con.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        self.assertEqual(tabellen, {"teams", "broker", "mapping_vorlagen", "vorlage_eintraege",
                                    "team_mappings", "team_eintraege"})

    def test_erneut_initialisieren(self):
        self.db.team_anlegen(1, "Team 1")
        Datenbank(self.pfad).initialisieren()
        with self.db.verbindung() as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM teams").fetchone()[0], 1)

    def test_falsche_schema_version(self):
        with self.db.verbindung() as con:
            con.execute("PRAGMA user_version = 99")
        with self.assertRaises(DatenbankFehler):
            Datenbank(self.pfad).initialisieren()

    def test_ablage_onedrive_und_netzwerk_abgelehnt(self):
        with mock.patch.dict(os.environ, {"OneDrive": str(self.pfad.parent)}):
            with self.assertRaises(DatenbankFehler):
                Datenbank(self.pfad.parent / "x.db")
        with self.assertRaises(DatenbankFehler):
            Datenbank(r"\\server\freigabe\dozent.db")

    def test_standardpfad(self):
        with mock.patch.dict(os.environ, {"LOCALAPPDATA": str(self.pfad.parent)}):
            self.assertEqual(datenbank.standard_pfad(), self.pfad.parent / "Transferarbeit-GA" / "dozent.db")


class TestTeams(Basis):
    def test_teams_1_bis_10(self):
        for nr in range(1, 11):
            self.db.team_anlegen(nr, f"Team {nr}")
        with self.assertRaises(Exception):
            self.db.team_anlegen(11, "Team 11")
        with self.assertRaises(DatenbankFehler) as cm:
            self.db.team_anlegen(3, "doppelt")
        self.assertIn("existiert bereits", str(cm.exception))

    def test_check_in_der_datenbank(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db.transaktion() as con:
                con.execute("INSERT INTO teams (nummer, name) VALUES (11, 'x')")


class TestTransaktionen(Basis):
    def test_rollback_bei_fehler(self):
        with self.assertRaises(RuntimeError):
            with self.db.transaktion() as con:
                con.execute("INSERT INTO teams (nummer, name) VALUES (1, 'A')")
                raise RuntimeError("Abbruch")
        with self.db.verbindung() as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM teams").fetchone()[0], 0)

    def test_fehler_beim_ersetzen_der_eintraege(self):
        self.db.team_anlegen(1, "Team 1")
        self.db.team_mapping_speichern(MappingKonfiguration("Alt", 1, zuordnungen(2)))
        original = Datenbank._eintraege_schreiben

        def fehlerhaft(con, *args):
            original(con, *args[:3], args[3][:1])
            raise sqlite3.OperationalError("Datenträger voll")
        with mock.patch.object(Datenbank, "_eintraege_schreiben", staticmethod(fehlerhaft)):
            with self.assertRaises(sqlite3.OperationalError):
                self.db.team_mapping_speichern(MappingKonfiguration("Neu", 1, zuordnungen(3, "Neu")))
        konfig, version, _ = self.db.team_mapping_laden(1)
        self.assertEqual((konfig.name, version, len(konfig.zuordnungen)), ("Alt", 1, 2))


class TestVorlagenUndTeamMappings(Basis):
    def setUp(self):
        super().setUp()
        for nr in (1, 2):
            self.db.team_anlegen(nr, f"Team {nr}")

    def test_vorlage_rundlauf(self):
        vorlage = MappingKonfiguration("Standard", None, zuordnungen(3))
        self.assertEqual(self.db.vorlage_speichern(vorlage, "Beschreibung"), 1)
        geladen, version = self.db.vorlage_laden("Standard")
        self.assertEqual((geladen.als_dict(), version), (vorlage.als_dict(), 1))

    def test_ungueltig_wird_nicht_gespeichert(self):
        k = MappingKonfiguration("Standard", None, zuordnungen(1))
        k.zuordnungen[0].dpt = "9.001"
        with self.assertRaises(ValidierungsFehler):
            self.db.vorlage_speichern(k)
        with self.assertRaises(DatenbankFehler):
            self.db.vorlage_laden("Standard")

    def test_team_mapping_eindeutig_und_versioniert(self):
        v1 = self.db.team_mapping_speichern(MappingKonfiguration("A", 1, zuordnungen(1)))
        v2 = self.db.team_mapping_speichern(MappingKonfiguration("B", 1, zuordnungen(2)), erwartete_version=v1)
        self.assertEqual((v1, v2), (1, 2))
        with self.db.verbindung() as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM team_mappings").fetchone()[0], 1)
        with self.assertRaises(sqlite3.IntegrityError):   # team_id UNIQUE in der Datenbank
            with self.db.transaktion() as con:
                con.execute("INSERT INTO team_mappings (team_id, name, geaendert) VALUES (1, 'x', 'y')")

    def test_versionskonflikt(self):
        self.db.team_mapping_speichern(MappingKonfiguration("A", 1, zuordnungen(1)))
        self.db.team_mapping_speichern(MappingKonfiguration("B", 1, zuordnungen(1)), erwartete_version=1)
        with self.assertRaises(VersionsKonflikt) as cm:
            self.db.team_mapping_speichern(MappingKonfiguration("C", 1, zuordnungen(1)), erwartete_version=1)
        self.assertIn("inzwischen geändert", str(cm.exception))
        self.assertEqual(self.db.team_mapping_laden(1)[0].name, "B")

    def test_teams_ueberschreiben_sich_nicht(self):
        self.db.team_mapping_speichern(MappingKonfiguration("Team1", 1, zuordnungen(1)))
        self.db.team_mapping_speichern(MappingKonfiguration("Team2", 2, zuordnungen(3)))
        self.assertEqual(self.db.team_mapping_laden(1)[0].name, "Team1")
        self.assertEqual(len(self.db.team_mapping_laden(2)[0].zuordnungen), 3)

    def test_unbekanntes_team(self):
        with self.assertRaises(DatenbankFehler):
            self.db.team_mapping_speichern(MappingKonfiguration("X", 5, zuordnungen(1)))

    def test_vorlage_zuweisen_als_unabhaengige_kopie(self):
        self.db.vorlage_speichern(MappingKonfiguration("Standard", None, zuordnungen(2)))
        self.db.vorlage_zuweisen("Standard", 1)
        self.db.vorlage_speichern(MappingKonfiguration("Standard", None, zuordnungen(4)), erwartete_version=1)
        team, version, herkunft = self.db.team_mapping_laden(1)
        self.assertEqual(len(team.zuordnungen), 2)          # spätere Vorlagenänderung wirkt nicht
        self.assertEqual(herkunft, ("Standard", 1))
        self.assertEqual(team.team, 1)

    def test_team_loeschen_loescht_mapping(self):
        self.db.team_mapping_speichern(MappingKonfiguration("A", 1, zuordnungen(2)))
        with self.db.transaktion() as con:
            con.execute("DELETE FROM teams WHERE nummer = 1")
        with self.db.verbindung() as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM team_eintraege").fetchone()[0], 0)

    def test_parallele_threads(self):
        for nr in range(3, 11):
            self.db.team_anlegen(nr, f"Team {nr}")
        fehler = []

        def arbeit(nr):
            try:
                for i in range(3):
                    self.db.team_mapping_speichern(MappingKonfiguration(f"T{nr}-{i}", nr, zuordnungen(2)))
            except Exception as e:
                fehler.append(repr(e))
        threads = [threading.Thread(target=arbeit, args=(nr,)) for nr in range(1, 11)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(fehler, [])
        for nr in range(1, 11):
            k, v, _ = self.db.team_mapping_laden(nr)
            self.assertEqual((k.name, v), (f"T{nr}-2", 3))


if __name__ == "__main__":
    unittest.main()

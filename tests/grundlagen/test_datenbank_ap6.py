"""
AP6, Etappe 1: additive Funktionen in common.datenbank (Schema-Version 1 unverändert; seit AP5.2 Version 2,
nur Tabelle broker geändert).

- teams_sicherstellen() / teams_liste()      (O5, T19)
- vorlagen_liste()                           (F1)
- vorlage_loeschen(name, erwartete_version)  (F2, R2, R3)
- team_mapping_loeschen(team, erwartete_version)  (F3, R2, R7)
"""

import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import _pfad
from common import datenbank
from common.datenbank import Datenbank, DatenbankFehler, VersionsKonflikt
from common.mapping import MappingKonfiguration, Zuordnung
from common.topics import TopicFehler

UNGUELTIGE_VERSIONEN = (None, True, False, 0, -1, "1", 1.0)

# Spalten des Schemas Version 1 (AP3) – dürfen sich durch AP6 nicht ändern (O2)
SCHEMA_V1_SPALTEN = {
    "teams": ["id", "nummer", "name", "aktiv", "sim_startwert", "sim_startwerte"],
    "broker": ["id", "name", "host", "port"],
    "mapping_vorlagen": ["id", "name", "beschreibung", "version", "geaendert"],
    "vorlage_eintraege": ["id", "vorlage_id", "position", "bezeichnung", "richtung", "topic_relativ", "ga", "dpt",
                          "uebersetzung", "aktiv"],
    "team_mappings": ["id", "team_id", "name", "vorlage_id", "vorlage_version", "version", "geaendert"],
    "team_eintraege": ["id", "team_mapping_id", "position", "bezeichnung", "richtung", "topic_relativ", "ga", "dpt",
                       "uebersetzung", "aktiv"],
}

# AP5.2 (05.12.2026): Schema-Version 2 ändert nur die Tabelle broker (genau ein Eintrag, Spalte basis);
# alle Tabellen und Spalten der Mapping-Verwaltung bleiben wie in Version 1.
SCHEMA_V2_SPALTEN = dict(SCHEMA_V1_SPALTEN, broker=["id", "name", "host", "port", "basis"])


def zuordnungen(n=2, praefix="Licht"):
    return [Zuordnung(f"{praefix} {i}", f"{praefix}/Raum{i}", f"1/0/{i}", "1.001", "mqtt_zu_knx")
            for i in range(1, n + 1)]


class Basis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap6_db_")
        self.db = Datenbank(Path(self._tmp.name) / "dozent.db").initialisieren()

    def tearDown(self):
        self._tmp.cleanup()   # schlägt unter Windows fehl, falls eine Verbindung offen geblieben wäre

    def anzahl(self, tabelle):
        with self.db.verbindung() as con:
            return con.execute(f"SELECT COUNT(*) FROM {tabelle}").fetchone()[0]


class TestSchemaUnveraendert(Basis):
    def test_schema_version_und_spalten(self):
        self.db.teams_sicherstellen()
        self.assertEqual(datenbank.SCHEMA_VERSION, 3)  # AP5.3 (S5): Spalten unverändert, nur CHECK der Basis
        with self.db.verbindung() as con:
            self.assertEqual(con.execute("PRAGMA user_version").fetchone()[0], 3)  # AP5.3 (S5): Schema-Version 3
            tabellen = sorted(r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"))
            self.assertEqual(tabellen, sorted(SCHEMA_V2_SPALTEN))
            for tabelle, spalten in SCHEMA_V2_SPALTEN.items():
                self.assertEqual([r["name"] for r in con.execute(f"PRAGMA table_info({tabelle})")], spalten, tabelle)

    def test_initialisieren_legt_keine_teams_an(self):
        # O5 wird ausserhalb von initialisieren() umgesetzt (AP3-Tests legen Teams selbst an)
        self.assertEqual(self.db.teams_liste(), [])
        self.db.initialisieren()
        self.assertEqual(self.anzahl("teams"), 0)


class TestTeamsSicherstellen(Basis):
    def test_leere_datenbank(self):
        self.assertEqual(self.db.teams_sicherstellen(), list(range(1, 11)))
        self.assertEqual(self.db.teams_liste(),
                         [{"nummer": n, "name": f"Team {n}", "aktiv": True} for n in range(1, 11)])

    def test_idempotent(self):
        self.db.teams_sicherstellen()
        with self.db.verbindung() as con:
            vorher = [tuple(r) for r in con.execute("SELECT * FROM teams ORDER BY id")]
        self.assertEqual(self.db.teams_sicherstellen(), [])
        self.assertEqual(self.db.teams_sicherstellen(), [])
        with self.db.verbindung() as con:
            nachher = [tuple(r) for r in con.execute("SELECT * FROM teams ORDER BY id")]
        self.assertEqual(nachher, vorher)

    def test_bestehende_daten_bleiben_unveraendert(self):
        self.db.team_anlegen(3, "Delfine")
        self.db.team_anlegen(7, "Haie")
        with self.db.transaktion() as con:
            con.execute("UPDATE teams SET aktiv = 0, sim_startwert = 42, sim_startwerte = '{\"co2\": 800}' "
                        "WHERE nummer = 3")
        self.db.team_mapping_speichern(MappingKonfiguration("Eigen", 3, zuordnungen(2)))
        with self.db.verbindung() as con:
            team3 = tuple(con.execute("SELECT * FROM teams WHERE nummer = 3").fetchone())
        mapping_vorher = self.db.team_mapping_laden(3)

        self.assertEqual(self.db.teams_sicherstellen(), [1, 2, 4, 5, 6, 8, 9, 10])

        with self.db.verbindung() as con:
            self.assertEqual(tuple(con.execute("SELECT * FROM teams WHERE nummer = 3").fetchone()), team3)
        namen = {t["nummer"]: t["name"] for t in self.db.teams_liste()}
        self.assertEqual((namen[3], namen[7], namen[1], len(namen)), ("Delfine", "Haie", "Team 1", 10))
        k, v, h = self.db.team_mapping_laden(3)
        self.assertEqual((k.als_dict(), v, h), (mapping_vorher[0].als_dict(), mapping_vorher[1], mapping_vorher[2]))

    def test_danach_team_anlegen_meldet_doppelt(self):
        self.db.teams_sicherstellen()
        with self.assertRaises(DatenbankFehler) as cm:
            self.db.team_anlegen(4, "doppelt")
        self.assertIn("existiert bereits", str(cm.exception))

    def test_parallel_aufgerufen(self):
        fehler, ergebnisse = [], []

        def arbeit():
            try:
                ergebnisse.append(self.db.teams_sicherstellen())
            except Exception as e:
                fehler.append(repr(e))
        threads = [threading.Thread(target=arbeit) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(fehler, [])
        self.assertEqual(sorted(n for e in ergebnisse for n in e), list(range(1, 11)))  # jedes Team genau einmal
        self.assertEqual(self.anzahl("teams"), 10)


class TestTeamsListe(Basis):
    def test_sortiert_und_aktiv_als_bool(self):
        self.db.team_anlegen(5, "Fünf")
        self.db.team_anlegen(2, "Zwei")
        with self.db.transaktion() as con:
            con.execute("UPDATE teams SET aktiv = 0 WHERE nummer = 5")
        self.assertEqual(self.db.teams_liste(), [{"nummer": 2, "name": "Zwei", "aktiv": True},
                                                 {"nummer": 5, "name": "Fünf", "aktiv": False}])


class TestVorlagenListe(Basis):
    def test_leer(self):
        self.assertEqual(self.db.vorlagen_liste(), [])

    def test_inhalt_sortierung_und_teams(self):
        self.db.teams_sicherstellen()
        self.db.vorlage_speichern(MappingKonfiguration("jalousie", None, zuordnungen(1)), "klein geschrieben")
        self.db.vorlage_speichern(MappingKonfiguration("Licht", None, zuordnungen(3)), "Beschreibung")
        self.db.vorlage_speichern(MappingKonfiguration("Licht", None, zuordnungen(2)), "neu", erwartete_version=1)
        self.db.vorlage_speichern(MappingKonfiguration("Aufbau", None, []))
        self.db.vorlage_zuweisen("Licht", 4)
        self.db.vorlage_zuweisen("Licht", 2)
        self.db.team_mapping_speichern(MappingKonfiguration("ohne Vorlage", 6, zuordnungen(1)))

        liste = self.db.vorlagen_liste()
        self.assertEqual([v["name"] for v in liste], ["Aufbau", "jalousie", "Licht"])
        licht = liste[2]
        self.assertEqual({k: licht[k] for k in ("name", "beschreibung", "version", "anzahl", "teams")},
                         {"name": "Licht", "beschreibung": "neu", "version": 2, "anzahl": 2, "teams": [2, 4]})
        self.assertTrue(licht["geaendert"])
        self.assertEqual((liste[0]["anzahl"], liste[0]["teams"], liste[0]["beschreibung"]), (0, [], None))
        self.assertEqual(liste[1]["teams"], [])


class TestVorlageLoeschen(Basis):
    def setUp(self):
        super().setUp()
        self.db.teams_sicherstellen()
        self.db.vorlage_speichern(MappingKonfiguration("Licht", None, zuordnungen(3)))

    def test_unbenutzt_wird_geloescht(self):
        self.db.vorlage_speichern(MappingKonfiguration("Licht", None, zuordnungen(2)), erwartete_version=1)
        self.assertIsNone(self.db.vorlage_loeschen("Licht", 2))
        self.assertEqual(self.db.vorlagen_liste(), [])
        self.assertEqual(self.anzahl("vorlage_eintraege"), 0)
        with self.assertRaises(DatenbankFehler):
            self.db.vorlage_laden("Licht")

    def test_verwendet_wird_abgelehnt(self):
        self.db.vorlage_zuweisen("Licht", 5)
        self.db.vorlage_zuweisen("Licht", 2)
        with self.assertRaises(DatenbankFehler) as cm:
            self.db.vorlage_loeschen("Licht", 1)
        self.assertNotIsInstance(cm.exception, VersionsKonflikt)
        self.assertIn("Team 2, 5", str(cm.exception))
        self.assertIn("kann nicht gelöscht werden", str(cm.exception))
        # nichts verändert: Vorlage, Einträge, Teamkopien und deren Herkunft
        self.assertEqual(self.db.vorlage_laden("Licht")[1], 1)
        self.assertEqual(self.anzahl("vorlage_eintraege"), 3)
        for team in (2, 5):
            k, v, herkunft = self.db.team_mapping_laden(team)
            self.assertEqual((len(k.zuordnungen), v, herkunft), (3, 1, ("Licht", 1)))

    def test_nach_loeschen_der_teamkopien_loeschbar(self):
        self.db.vorlage_zuweisen("Licht", 1)
        with self.assertRaises(DatenbankFehler):
            self.db.vorlage_loeschen("Licht", 1)
        self.db.team_mapping_loeschen(1, 1)
        self.db.vorlage_loeschen("Licht", 1)
        self.assertEqual(self.db.vorlagen_liste(), [])

    def test_veraltete_version(self):
        self.db.vorlage_speichern(MappingKonfiguration("Licht", None, zuordnungen(1)), erwartete_version=1)
        with self.assertRaises(VersionsKonflikt) as cm:
            self.db.vorlage_loeschen("Licht", 1)
        self.assertIn("inzwischen geändert (Version 2, erwartet 1)", str(cm.exception))
        self.assertEqual(self.db.vorlage_laden("Licht")[1], 2)

    def test_unbekannt(self):
        with self.assertRaises(DatenbankFehler) as cm:
            self.db.vorlage_loeschen("Gibt es nicht", 1)
        self.assertIn("existiert nicht", str(cm.exception))

    def test_erwartete_version_pflicht(self):
        for wert in UNGUELTIGE_VERSIONEN:
            with self.subTest(wert=wert):
                with self.assertRaises(DatenbankFehler) as cm:
                    self.db.vorlage_loeschen("Licht", wert)
                self.assertIn("Erwartete Version", str(cm.exception))
        self.assertEqual(self.db.vorlage_laden("Licht")[1], 1)

    def test_gleichzeitig_zuweisen_und_loeschen(self):
        # R3 auch bei Gleichzeitigkeit: Nie darf eine Teamkopie ihren Vorlagenbezug verlieren.
        self.fehlerarten = set()
        for runde in range(15):
            name = f"Parallel {runde}"
            self.db.vorlage_speichern(MappingKonfiguration(name, None, zuordnungen(1)))
            team = runde % 10 + 1
            ergebnisse = {}
            try:
                vorher = self.db.team_mapping_laden(team)[1]
            except DatenbankFehler:
                vorher = 0

            def zuweisen():
                try:
                    self.db.vorlage_zuweisen(name, team, erwartete_version=vorher)
                    ergebnisse["zuweisen"] = "ok"
                except Exception as e:      # Fehlerart wird mitprotokolliert (siehe Etappenbericht)
                    ergebnisse["zuweisen"] = f"{type(e).__name__}: {e}"

            def loeschen():
                try:
                    self.db.vorlage_loeschen(name, 1)
                    ergebnisse["loeschen"] = "ok"
                except Exception as e:
                    ergebnisse["loeschen"] = f"{type(e).__name__}: {e}"
            threads = [threading.Thread(target=zuweisen), threading.Thread(target=loeschen)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            ok = [k for k, v in ergebnisse.items() if v == "ok"]
            self.assertEqual(len(ergebnisse), 2, ergebnisse)
            self.assertEqual(len(ok), 1, ergebnisse)       # genau eine der beiden Aktionen gelingt
            self.fehlerarten.update(v.split(":")[0] for v in ergebnisse.values() if v != "ok")
            with self.db.verbindung() as con:
                ohne_bezug = con.execute("SELECT COUNT(*) FROM team_mappings m JOIN teams t ON t.id = m.team_id "
                                         "WHERE t.nummer = ? AND m.vorlage_id IS NULL", (team,)).fetchone()[0]
            self.assertEqual(ohne_bezug, 0, ergebnisse)


class TestTeamMappingLoeschen(Basis):
    def setUp(self):
        super().setUp()
        self.db.teams_sicherstellen()
        self.db.team_mapping_speichern(MappingKonfiguration("Eins", 1, zuordnungen(2)))
        self.db.team_mapping_speichern(MappingKonfiguration("Eins", 1, zuordnungen(3)), erwartete_version=1)
        self.db.team_mapping_speichern(MappingKonfiguration("Zwei", 2, zuordnungen(4)))

    def test_loescht_nur_dieses_team(self):
        self.assertIsNone(self.db.team_mapping_loeschen(1, 2))
        with self.assertRaises(DatenbankFehler) as cm:
            self.db.team_mapping_laden(1)
        self.assertIn("noch kein Mapping", str(cm.exception))
        self.assertEqual(self.anzahl("team_eintraege"), 4)        # nur die Einträge von Team 2 bleiben
        self.assertEqual(self.anzahl("teams"), 10)                # das Team selbst bleibt
        k, v, _ = self.db.team_mapping_laden(2)
        self.assertEqual((k.name, len(k.zuordnungen), v), ("Zwei", 4, 1))
        # danach neu anlegbar (erwartete Version 0 = «neu»)
        self.assertEqual(self.db.team_mapping_speichern(MappingKonfiguration("Neu", 1, zuordnungen(1)),
                                                        erwartete_version=0), 1)

    def test_veraltete_version(self):
        with self.assertRaises(VersionsKonflikt) as cm:
            self.db.team_mapping_loeschen(1, 1)
        self.assertIn("Team 1 wurde inzwischen geändert (Version 2, erwartet 1)", str(cm.exception))
        self.assertEqual(self.db.team_mapping_laden(1)[1], 2)

    def test_kein_mapping(self):
        with self.assertRaises(DatenbankFehler) as cm:
            self.db.team_mapping_loeschen(3, 1)
        self.assertIn("Team 3 hat kein Mapping", str(cm.exception))

    def test_ungueltiges_oder_unbekanntes_team(self):
        for team in (0, 11, "1", True):
            with self.subTest(team=team):
                with self.assertRaises(TopicFehler):
                    self.db.team_mapping_loeschen(team, 1)
        leer = Datenbank(Path(self._tmp.name) / "leer.db").initialisieren()
        with self.assertRaises(DatenbankFehler) as cm:
            leer.team_mapping_loeschen(1, 1)
        self.assertIn("Team 1 existiert nicht", str(cm.exception))

    def test_erwartete_version_pflicht(self):
        for wert in UNGUELTIGE_VERSIONEN:
            with self.subTest(wert=wert):
                with self.assertRaises(DatenbankFehler) as cm:
                    self.db.team_mapping_loeschen(1, wert)
                self.assertIn("Erwartete Version", str(cm.exception))
        self.assertEqual(self.db.team_mapping_laden(1)[1], 2)

    def test_vorlage_danach_wieder_loeschbar(self):
        self.db.vorlage_speichern(MappingKonfiguration("V", None, zuordnungen(1)))
        self.db.vorlage_zuweisen("V", 3)
        self.db.team_mapping_loeschen(3, 1)
        self.db.vorlage_loeschen("V", 1)
        self.assertEqual(self.db.vorlagen_liste(), [])

    def test_parallel_verschiedene_teams(self):
        for nr in range(3, 11):
            self.db.team_mapping_speichern(MappingKonfiguration(f"T{nr}", nr, zuordnungen(2)))
        fehler = []

        def arbeit(nr):
            try:
                self.db.team_mapping_loeschen(nr, 2 if nr == 1 else 1)
            except Exception as e:
                fehler.append(repr(e))
        threads = [threading.Thread(target=arbeit, args=(nr,)) for nr in range(1, 11, 2)]   # nur ungerade Teams
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(fehler, [])
        for nr in range(1, 11):
            if nr % 2:
                with self.assertRaises(DatenbankFehler):
                    self.db.team_mapping_laden(nr)
            else:
                self.assertEqual(self.db.team_mapping_laden(nr)[1], 1)


class TestTeamMappingErsetzenOhneVorlage(Basis):
    """F1: vollständiges Ersetzen in einer Transaktion, Vorlagenbezug → NULL."""

    def setUp(self):
        super().setUp()
        self.db.teams_sicherstellen()
        self.db.vorlage_speichern(MappingKonfiguration("Licht", None, zuordnungen(3)))
        self.db.vorlage_zuweisen("Licht", 1)                                   # Team 1: v1, Herkunft Licht v1
        self.db.vorlage_zuweisen("Licht", 2)                                   # Team 2: v1, Herkunft Licht v1

    def zeile(self, team):
        with self.db.verbindung() as con:
            return dict(con.execute("SELECT m.* FROM team_mappings m JOIN teams t ON t.id = m.team_id "
                                    "WHERE t.nummer = ?", (team,)).fetchone())

    def test_ersetzt_und_entfernt_vorlagenbezug(self):
        neu = MappingKonfiguration("Import", 1, zuordnungen(2, "Import"))
        self.assertEqual(self.db.team_mapping_ersetzen_ohne_vorlage(neu, 1), 2)
        k, v, herkunft = self.db.team_mapping_laden(1)
        self.assertEqual((k.als_dict(), v, herkunft), (neu.als_dict(), 2, None))
        z = self.zeile(1)
        self.assertEqual((z["vorlage_id"], z["vorlage_version"]), (None, None))   # ausdrücklich NULL
        self.assertEqual(self.anzahl("team_eintraege"), 2 + 3)                  # Team 1 ersetzt, Team 2 unverändert
        self.assertEqual(self.db.vorlagen_liste()[0]["teams"], [2])             # Team 1 verweist nicht mehr
        self.db.team_mapping_loeschen(2, 1)
        self.db.vorlage_loeschen("Licht", 1)                                    # Vorlage danach löschbar (R3)

    def test_andere_teams_unveraendert(self):
        vorher = self.db.team_mapping_laden(2)
        zeile_vorher = self.zeile(2)
        self.db.team_mapping_ersetzen_ohne_vorlage(MappingKonfiguration("Import", 1, zuordnungen(1)), 1)
        k, v, h = self.db.team_mapping_laden(2)
        self.assertEqual((k.als_dict(), v, h), (vorher[0].als_dict(), vorher[1], vorher[2]))
        self.assertEqual(self.zeile(2), zeile_vorher)

    def test_neu_anlegen_mit_version_0(self):
        neu = MappingKonfiguration("Import", 5, zuordnungen(1))
        self.assertEqual(self.db.team_mapping_ersetzen_ohne_vorlage(neu, 0), 1)
        self.assertEqual(self.db.team_mapping_laden(5)[1:], (1, None))

    def test_versionskonflikte(self):
        alt = self.db.team_mapping_laden(1)
        with self.assertRaises(VersionsKonflikt) as cm:
            self.db.team_mapping_ersetzen_ohne_vorlage(MappingKonfiguration("X", 1, zuordnungen(1)), 2)
        self.assertIn("Team 1 wurde inzwischen geändert (Version 1, erwartet 2)", str(cm.exception))
        with self.assertRaises(VersionsKonflikt):                              # 0 = «neu», es existiert aber eins
            self.db.team_mapping_ersetzen_ohne_vorlage(MappingKonfiguration("X", 1, zuordnungen(1)), 0)
        with self.assertRaises(VersionsKonflikt) as cm:                        # Version erwartet, es existiert keins
            self.db.team_mapping_ersetzen_ohne_vorlage(MappingKonfiguration("X", 6, zuordnungen(1)), 3)
        self.assertIn("Team 6 hat kein Mapping mehr", str(cm.exception))
        k, v, h = self.db.team_mapping_laden(1)
        self.assertEqual((k.als_dict(), v, h), (alt[0].als_dict(), alt[1], alt[2]))
        with self.assertRaises(DatenbankFehler):
            self.db.team_mapping_laden(6)

    def test_erwartete_version_pflicht(self):
        for wert in (None, True, False, -1, "1", 1.0):
            with self.subTest(wert=wert):
                with self.assertRaises(DatenbankFehler) as cm:
                    self.db.team_mapping_ersetzen_ohne_vorlage(MappingKonfiguration("X", 1, zuordnungen(1)), wert)
                self.assertIn("Erwartete Version", str(cm.exception))
        self.assertEqual(self.db.team_mapping_laden(1)[1:], (1, ("Licht", 1)))

    def test_ungueltig_und_vorlage_abgelehnt(self):
        k = MappingKonfiguration("X", 1, zuordnungen(1))
        k.zuordnungen[0].gruppenadresse = "1/9/1"
        from common.mapping import ValidierungsFehler
        with self.assertRaises(ValidierungsFehler):
            self.db.team_mapping_ersetzen_ohne_vorlage(k, 1)
        with self.assertRaises(DatenbankFehler):
            self.db.team_mapping_ersetzen_ohne_vorlage(MappingKonfiguration("X", None, zuordnungen(1)), 1)
        self.assertEqual(self.db.team_mapping_laden(1)[1:], (1, ("Licht", 1)))

    def test_rollback_bei_fehler_waehrend_des_schreibens(self):
        from unittest import mock
        original = Datenbank._eintraege_schreiben

        def fehlerhaft(con, *args):
            original(con, *args[:3], args[3][:1])              # erste Zeile schreiben, dann Abbruch
            raise sqlite3.OperationalError("Datenträger voll")
        vorher = self.db.team_mapping_laden(1)
        zeile_vorher = self.zeile(1)
        with mock.patch.object(Datenbank, "_eintraege_schreiben", staticmethod(fehlerhaft)):
            with self.assertRaises(sqlite3.OperationalError):
                self.db.team_mapping_ersetzen_ohne_vorlage(MappingKonfiguration("Neu", 1, zuordnungen(4, "Neu")), 1)
        k, v, h = self.db.team_mapping_laden(1)
        self.assertEqual((k.als_dict(), v, h), (vorher[0].als_dict(), 1, ("Licht", 1)))   # Herkunft nicht verloren
        self.assertEqual(self.zeile(1), zeile_vorher)
        self.assertEqual(self.anzahl("team_eintraege"), 6)

    def test_parallel_verschiedene_teams(self):
        fehler = []

        def arbeit(nr):
            try:
                for i in range(5):
                    k = MappingKonfiguration(f"T{nr}", nr, zuordnungen(1 + i % 3, f"T{nr}"))
                    self.db.team_mapping_ersetzen_ohne_vorlage(k, i + (1 if nr in (1, 2) else 0))
            except Exception as e:
                fehler.append(repr(e))
        threads = [threading.Thread(target=arbeit, args=(nr,)) for nr in range(1, 11)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(fehler, [])
        for nr in range(1, 11):
            k, v, h = self.db.team_mapping_laden(nr)
            self.assertEqual((k.name, v, h), (f"T{nr}", 6 if nr in (1, 2) else 5, None))
            self.assertTrue(all(z.bezeichnung.startswith(f"T{nr} ") for z in k.zuordnungen))


class TestTeamMappingStand(Basis):
    """Lesefunktion für Version und gespeicherten Änderungszeitpunkt (Konzept 5.2, Feld «geaendert»)."""

    def setUp(self):
        super().setUp()
        self.db.teams_sicherstellen()
        zeiten = iter(f"2026-11-21T10:00:0{i}.000+00:00" for i in range(10))   # deterministische Zeitstempel
        patch = mock.patch.object(datenbank, "jetzt", lambda: next(zeiten))
        patch.start()
        self.addCleanup(patch.stop)

    def test_ohne_mapping(self):
        self.assertIsNone(self.db.team_mapping_stand(1))

    def test_mit_mapping_und_nach_speichern(self):
        self.db.team_mapping_speichern(MappingKonfiguration("A", 1, zuordnungen(1)))
        self.assertEqual(self.db.team_mapping_stand(1), {"version": 1, "geaendert": "2026-11-21T10:00:00.000+00:00"})
        self.db.team_mapping_speichern(MappingKonfiguration("A", 1, zuordnungen(2)), erwartete_version=1)
        self.assertEqual(self.db.team_mapping_stand(1), {"version": 2, "geaendert": "2026-11-21T10:00:01.000+00:00"})
        with self.db.verbindung() as con:                          # gespeicherter Wert, nicht neu berechnet
            gespeichert = con.execute("SELECT geaendert FROM team_mappings").fetchone()[0]
        self.assertEqual(self.db.team_mapping_stand(1)["geaendert"], gespeichert)

    def test_unabhaengig_zwischen_teams(self):
        self.db.team_mapping_speichern(MappingKonfiguration("A", 1, zuordnungen(1)))
        stand1 = self.db.team_mapping_stand(1)
        self.db.team_mapping_speichern(MappingKonfiguration("B", 2, zuordnungen(1)))
        self.db.team_mapping_speichern(MappingKonfiguration("B", 2, zuordnungen(2)), erwartete_version=1)
        self.assertEqual(self.db.team_mapping_stand(1), stand1)
        self.assertEqual(self.db.team_mapping_stand(2)["version"], 2)
        self.assertIsNone(self.db.team_mapping_stand(3))

    def test_ungueltiges_oder_unbekanntes_team(self):
        for team in (0, 11, "1", True):
            with self.subTest(team=team):
                with self.assertRaises(TopicFehler):
                    self.db.team_mapping_stand(team)
        leer = Datenbank(Path(self._tmp.name) / "leer.db").initialisieren()
        with self.assertRaises(DatenbankFehler):
            leer.team_mapping_stand(1)

    def test_ap3_rueckgabe_unveraendert(self):
        self.db.team_mapping_speichern(MappingKonfiguration("A", 1, zuordnungen(1)))
        self.assertEqual(len(self.db.team_mapping_laden(1)), 3)    # (konfig, version, herkunft) wie in AP3


# ======================================================================
# AP7.1 C2: Nachweise A2 und A3 auf Datenbankebene (AP7.0c, 3.5, 3.6)
# ======================================================================

class TestA2Altbestand(Basis):
    """Datenbank mit Altbestand: erneut öffnen, alles laden und validieren; Versionen und Schema 1 unverändert."""

    def setUp(self):
        super().setUp()
        from test_import_export import altbestand, gross
        self.db.teams_sicherstellen()
        self.db.vorlage_speichern(altbestand(), "Altbestand")
        self.db.vorlage_speichern(altbestand(), "Altbestand v2", erwartete_version=1)   # Version 2
        self.db.vorlage_speichern(gross())
        self.db.vorlage_zuweisen("Altbestand", 1)
        self.db.vorlage_zuweisen("Gross", 2)
        kopie, version, _ = self.db.team_mapping_laden(1)
        kopie.zuordnungen[0].gruppenadresse = "1/0/77"                                 # eigene Änderung
        self.db.team_mapping_speichern(kopie, erwartete_version=version)
        self.db.team_mapping_speichern(altbestand(team=3, name="Eigen"), erwartete_version=0)   # ohne Vorlage

    def stand(self, db):
        vorlagen = {v["name"]: v["version"] for v in db.vorlagen_liste()}
        teams = {}
        for t in db.teams_liste():
            try:
                k, version, herkunft = db.team_mapping_laden(t["nummer"])
            except DatenbankFehler:
                continue
            teams[t["nummer"]] = (version, herkunft, k)
        return vorlagen, teams

    def test_a2_erneut_oeffnen_laden_validieren(self):
        from common import mapping
        vorlagen_vorher, teams_vorher = self.stand(self.db)
        db2 = Datenbank(self.db.pfad).initialisieren()
        vorlagen, teams = self.stand(db2)
        self.assertEqual(vorlagen, vorlagen_vorher)
        self.assertEqual(vorlagen, {"Altbestand": 2, "Gross": 1})
        self.assertEqual({t: (v, h) for t, (v, h, _) in teams.items()},
                         {t: (v, h) for t, (v, h, _) in teams_vorher.items()})
        self.assertEqual(sorted(teams), [1, 2, 3])
        for name in vorlagen:
            with self.subTest(vorlage=name):
                k, _ = db2.vorlage_laden(name)
                self.assertIs(mapping.validiere(k), k)
        for t, (_, _, k) in teams.items():
            with self.subTest(team=t):
                self.assertIs(mapping.validiere(k), k)
                self.assertEqual(k.als_dict(), teams_vorher[t][2].als_dict())
        with db2.verbindung() as con:
            self.assertEqual(con.execute("PRAGMA user_version").fetchone()[0], 3)  # AP5.3 (S5): Schema-Version 3
            for tabelle, spalten in SCHEMA_V2_SPALTEN.items():
                self.assertEqual([r["name"] for r in con.execute(f"PRAGMA table_info({tabelle})")], spalten)
        self.assertEqual(datenbank.SCHEMA_VERSION, 3)  # AP5.3 (S5): Schema-Version 3


class TestA3F3PaarDatenbank(Basis):
    def setUp(self):
        super().setUp()
        self.db.teams_sicherstellen()

    def test_a3_speichern_zuweisen_bearbeiten(self):
        from test_import_export import f3_konfig
        self.assertEqual(self.db.vorlage_speichern(f3_konfig()), 1)
        k, version = self.db.vorlage_laden("F3")
        self.assertEqual((k.als_dict(), version), (f3_konfig().als_dict(), 1))
        self.assertEqual(self.db.vorlage_zuweisen("F3", 4), 1)
        kopie, version, herkunft = self.db.team_mapping_laden(4)
        self.assertEqual((kopie.als_dict(), herkunft), (f3_konfig(4).als_dict(), ("F3", 1)))
        kopie.zuordnungen[1].gruppenadresse = "1/1/9"                       # Status-GA der Teamkopie ändern
        self.assertEqual(self.db.team_mapping_speichern(kopie, erwartete_version=1), 2)
        gespeichert, version, herkunft = self.db.team_mapping_laden(4)
        self.assertEqual((gespeichert.zuordnungen[1].gruppenadresse, version, herkunft), ("1/1/9", 2, ("F3", 1)))
        self.assertEqual(self.db.vorlage_laden("F3")[0].als_dict(), f3_konfig().als_dict())   # Vorlage unberührt

    def test_a4_ungueltige_f3_faelle_nicht_gespeichert(self):
        from common.mapping import ValidierungsFehler
        from test_mapping import A4_FAELLE
        for name, zuordnungen, _ in A4_FAELLE:
            with self.subTest(fall=name):
                with self.assertRaises(ValidierungsFehler):
                    self.db.vorlage_speichern(MappingKonfiguration("Kaputt", None, list(zuordnungen)))
                with self.assertRaises(ValidierungsFehler):
                    self.db.team_mapping_speichern(MappingKonfiguration("Kaputt", 5, list(zuordnungen)),
                                                   erwartete_version=0)
        self.assertEqual((self.anzahl("mapping_vorlagen"), self.anzahl("team_mappings")), (0, 0))


if __name__ == "__main__":
    unittest.main()

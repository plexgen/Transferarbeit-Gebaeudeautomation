"""
AP5.3 (S5): Client-IDs von Simulator und Dozenten-Anwendung, Topic-Basis bis 32 Zeichen, Schema-Version 3.

- S5-1  Client-IDs ga-t<n>-sim-<8 Hex> und ga-dz-<8 Hex>: Aufbau, Länge ≤ 23 für jede zulässige Basis, eindeutig
- S5-2  Topic-Basis höchstens 32 Zeichen (common.broker und CHECK in SQLite)
- S5-3  Migration 2 → 3 mit Sicherungskopie dozent.db.v2.bak; Fehler mitten in der Migration ändert nichts
- S5-4  Migration 1 → 3 direkt (nur die v1-Sicherung)

_altbestand_v2.dozentdb wurde mit dem Code des Stands vor AP5.3 (Schema-Version 2) aus _altbestand_v1.dozentdb
migriert; danach wurden Broker (Port 1884, Topic-Basis «Kurs-2026-AB») und Team 7 gespeichert. Die Datei wird nur
in temporäre Ordner kopiert, nie direkt geöffnet.
"""

import hashlib
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _pfad  # noqa: F401
from common import broker, topics
from common.datenbank import SCHEMA_VERSION, Datenbank, DatenbankFehler

ORDNER = Path(__file__).resolve().parent
ALTBESTAND_V1 = ORDNER / "_altbestand_v1.dozentdb"
ALTBESTAND_V2 = ORDNER / "_altbestand_v2.dozentdb"
ALTBESTAND_V2_SHA256 = "87e4e6ff201ac0a2eba97a11cbb8ffebcc1a447b29c7141ae597f99d8c287124"
BROKER_V2 = {"host": "broker.schule.local", "port": 1884, "basis": "Kurs-2026-AB"}


def user_version(pfad):
    con = sqlite3.connect(pfad)
    try:
        return con.execute("PRAGMA user_version").fetchone()[0]
    finally:
        con.close()


def inhalt(pfad, mit_broker=False):
    """Vollständiger Tabelleninhalt als vergleichbares Dict (broker nur auf Wunsch)."""
    con = sqlite3.connect(pfad)
    try:
        tabellen = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]
        return {t: con.execute(f"SELECT * FROM {t} ORDER BY 1").fetchall() for t in tabellen
                if mit_broker or t != "broker"}
    finally:
        con.close()


# ------------------------------------------------------------------ S5-1 Client-IDs

class TestClientIds(unittest.TestCase):
    BASEN = ("B", "B-TGA-23-T-a", "x" * 32, "Kurs_2026.ä-ö", "a" * 31 + "Z")

    def test_simulator_aufbau_und_laenge(self):
        for basis in self.BASEN:
            h = hashlib.sha256(basis.encode("utf-8")).hexdigest()[:8]
            for nr in range(1, 11):
                with self.subTest(basis=basis, team=nr):
                    cid = topics.simulator_client_id(nr, basis)
                    self.assertEqual(cid, f"ga-t{nr}-sim-{h}")
                    self.assertEqual(len(cid), 19 if nr == 10 else 18)
                    self.assertLessEqual(len(cid), 23)
                    self.assertRegex(cid, r"^[a-z0-9-]+$")             # nur Zeichen, die jeder Broker annimmt

    def test_dozent_aufbau_und_laenge(self):
        for basis in self.BASEN:
            with self.subTest(basis=basis):
                cid = topics.dozent_client_id(basis)
                self.assertEqual(cid, "ga-dz-" + hashlib.sha256(basis.encode("utf-8")).hexdigest()[:8])
                self.assertEqual(len(cid), 14)

    def test_eindeutig_innerhalb_einer_basis(self):
        for basis in self.BASEN:
            ids = [topics.simulator_client_id(n, basis) for n in range(1, 11)]
            ids += [topics.bridge_client_id(n, basis) for n in range(1, 11)]
            ids.append(topics.dozent_client_id(basis))
            self.assertEqual(len(set(ids)), 21, basis)

    def test_verschiedene_basen_verschiedene_ids(self):
        self.assertNotEqual(topics.simulator_client_id(1, "Kurs-A"), topics.simulator_client_id(1, "Kurs-B"))
        self.assertNotEqual(topics.dozent_client_id("Kurs-A"), topics.dozent_client_id("Kurs-B"))

    def test_gleicher_hash_wie_bridge(self):                                  # E22/F-F: gleiches Verfahren
        for basis in self.BASEN:
            self.assertEqual(topics.simulator_client_id(3, basis)[-8:], topics.bridge_client_id(3, basis)[-8:])
            self.assertEqual(topics.basis_hash(basis), topics.bridge_client_id(3, basis)[-8:])

    def test_bridge_id_unveraendert(self):                                   # AP7.0c: bekannter Wert
        self.assertEqual(topics.bridge_client_id(1, "B-TGA-23-T-a"),
                         "ga-t1-br-" + hashlib.sha256(b"B-TGA-23-T-a").hexdigest()[:8])

    def test_ungueltige_angaben(self):
        for team in (0, 11, True, "1", None):
            with self.subTest(team=team), self.assertRaises(topics.TopicFehler):
                topics.simulator_client_id(team, "B")
        for basis in ("", " B", "a/b", "a+b", "#", None):
            with self.subTest(basis=basis):
                with self.assertRaises(topics.TopicFehler):
                    topics.simulator_client_id(1, basis)
                with self.assertRaises(topics.TopicFehler):
                    topics.dozent_client_id(basis)

    def test_alte_funktion_bleibt_fuer_hilfsclients(self):
        self.assertEqual(topics.client_id("dozent", None, "B", "test"), "B-dozent-test")


# ------------------------------------------------------------------ S5-2 Topic-Basis bis 32 Zeichen

class TestBasisGrenze(unittest.TestCase):
    def test_grenze_32(self):
        self.assertEqual(broker.MAX_BASIS, 32)
        self.assertIsNone(broker.basis_fehler("x" * 32))
        self.assertEqual(broker.basis_fehler("x" * 33), "Die Topic-Basis darf höchstens 32 Zeichen lang sein.")
        self.assertIsNone(broker.basis_fehler("ä" * 32))                         # Zeichen, nicht Bytes
        self.assertEqual(broker.pruefe_broker("10.0.0.1", 1883, "x" * 32).basis, "x" * 32)

    def test_alle_client_ids_mit_maximaler_basis(self):
        basis = "Z" * broker.MAX_BASIS
        laengen = [len(topics.simulator_client_id(n, basis)) for n in range(1, 11)]
        laengen += [len(topics.bridge_client_id(n, basis)) for n in range(1, 11)]
        laengen.append(len(topics.dozent_client_id(basis)))
        self.assertLessEqual(max(laengen), 23)

    def test_datenbank_check(self):
        with tempfile.TemporaryDirectory(prefix="ap53_db_") as tmp:
            db = Datenbank(Path(tmp) / "dozent.db").initialisieren()
            alt, neu = db.broker_speichern("10.0.0.5", 1883, "y" * 32)
            self.assertEqual(db.broker_laden()["basis"], "y" * 32)
            with self.assertRaises(broker.BrokerFehler):
                db.broker_speichern("10.0.0.5", 1883, "y" * 33)
            with db.verbindung() as con:                                    # CHECK greift auch ohne Python-Prüfung
                with self.assertRaises(sqlite3.IntegrityError):
                    con.execute("UPDATE broker SET basis = ? WHERE id = 1", ("y" * 33,))
                with self.assertRaises(sqlite3.IntegrityError):
                    con.execute("UPDATE broker SET basis = '' WHERE id = 1")
                self.assertEqual(con.execute("PRAGMA user_version").fetchone()[0], 3)
            self.assertEqual(db.broker_laden()["basis"], "y" * 32)


# ------------------------------------------------------------------ S5-3 Migration 2 → 3

class TestMigration2zu3(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap53_mig_")
        self.ordner = Path(self._tmp.name)
        self.pfad = self.ordner / "dozent.db"
        self.assertEqual(hashlib.sha256(ALTBESTAND_V2.read_bytes()).hexdigest(), ALTBESTAND_V2_SHA256)
        shutil.copyfile(ALTBESTAND_V2, self.pfad)
        self.vorher = inhalt(self.pfad, mit_broker=True)

    def tearDown(self):
        self._tmp.cleanup()

    def test_altbestand_ist_version_2_mit_grenze_12(self):
        self.assertEqual(user_version(self.pfad), 2)
        con = sqlite3.connect(self.pfad)
        sql = con.execute("SELECT sql FROM sqlite_master WHERE name = 'broker'").fetchone()[0]
        con.close()
        self.assertIn("BETWEEN 1 AND 12", sql)

    def test_migration_erhaelt_alle_daten(self):
        self.assertEqual(SCHEMA_VERSION, 3)
        db = Datenbank(self.pfad).initialisieren()
        self.assertEqual((db.migriert, db.migriert_von), ("dozent.db.v2.bak", 2))
        self.assertEqual(user_version(self.pfad), 3)
        self.assertEqual(inhalt(self.pfad, mit_broker=True), self.vorher)      # inkl. Broker-Eintrag (id, Name)
        self.assertEqual(db.broker_laden(), BROKER_V2)
        self.assertEqual((db.team_details(7)["name"], db.team_details(7)["seed"]), ("Team Sieben", 99))
        with db.verbindung() as con:
            self.assertEqual(con.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(con.execute("PRAGMA foreign_key_check").fetchall(), [])
            sql = con.execute("SELECT sql FROM sqlite_master WHERE name = 'broker'").fetchone()[0]
            self.assertIn("BETWEEN 1 AND 32", sql)
            self.assertEqual(con.execute("SELECT name FROM sqlite_master WHERE name = 'broker_neu'").fetchall(), [])
        db.broker_speichern("broker.schule.local", 1884, "k" * 32)                # neue Grenze nutzbar
        self.assertEqual(db.broker_laden()["basis"], "k" * 32)

    def test_sicherungskopie_ist_vollstaendige_v2(self):
        Datenbank(self.pfad).initialisieren()
        sicherung = self.ordner / "dozent.db.v2.bak"
        self.assertEqual(user_version(sicherung), 2)
        self.assertEqual(inhalt(sicherung, mit_broker=True), self.vorher)
        self.assertFalse((self.ordner / "dozent.db.v1.bak").exists())

    def test_bestehende_sicherung_wird_nicht_ueberschrieben(self):
        alt = self.ordner / "dozent.db.v2.bak"
        alt.write_bytes(b"fremde Sicherung")
        db = Datenbank(self.pfad).initialisieren()
        self.assertEqual(alt.read_bytes(), b"fremde Sicherung")
        self.assertRegex(db.migriert, r"^dozent\.db\.v2\.\d{8}-\d{6}-1\.bak$")
        self.assertEqual(user_version(self.ordner / db.migriert), 2)

    def test_zweites_oeffnen_migriert_nicht_erneut(self):
        Datenbank(self.pfad).initialisieren()
        db = Datenbank(self.pfad).initialisieren()
        self.assertEqual((db.migriert, db.migriert_von), (None, None))
        self.assertEqual(sorted(p.name for p in self.ordner.iterdir()), ["dozent.db", "dozent.db.v2.bak"])

    def test_fehler_mitten_in_der_migration_laesst_datenbank_unveraendert(self):
        roh_vorher = self.pfad.read_bytes()
        original = Datenbank._migrationsschritt

        def schritt(con, anweisung, parameter=()):
            if anweisung.startswith("PRAGMA user_version"):                   # nach DROP und RENAME
                raise sqlite3.OperationalError("simulierter Abbruch")
            return original(con, anweisung, parameter)

        with mock.patch.object(Datenbank, "_migrationsschritt", staticmethod(schritt)):
            with self.assertRaises(DatenbankFehler) as cm:
                Datenbank(self.pfad).initialisieren()
        self.assertIn("Datenbank unverändert", str(cm.exception))
        self.assertEqual(user_version(self.pfad), 2)
        self.assertEqual(inhalt(self.pfad, mit_broker=True), self.vorher)
        self.assertEqual(self.pfad.read_bytes(), roh_vorher)                    # Datei byte-gleich
        db = Datenbank(self.pfad).initialisieren()                              # danach gelingt sie
        self.assertEqual(user_version(self.pfad), 3)
        self.assertNotEqual(db.migriert, "dozent.db.v2.bak")                    # erste Sicherung bleibt

    def test_neuere_version_wird_abgelehnt(self):
        con = sqlite3.connect(self.pfad)
        con.execute("PRAGMA user_version = 4")
        con.close()
        with self.assertRaisesRegex(DatenbankFehler, "Schema-Version 4, erwartet 3"):
            Datenbank(self.pfad).initialisieren()
        self.assertFalse(list(self.ordner.glob("*.bak")))


# ------------------------------------------------------------------ S5-4 Migration 1 → 3

class TestMigration1zu3(unittest.TestCase):
    def test_direkt_auf_3_nur_v1_sicherung(self):
        with tempfile.TemporaryDirectory(prefix="ap53_mig1_") as tmp:
            pfad = Path(tmp) / "dozent.db"
            shutil.copyfile(ALTBESTAND_V1, pfad)
            db = Datenbank(pfad).initialisieren()
            self.assertEqual((db.migriert, db.migriert_von), ("dozent.db.v1.bak", 1))
            self.assertEqual(user_version(pfad), 3)
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["dozent.db", "dozent.db.v1.bak"])
            self.assertEqual(db.broker_laden()["basis"], topics.BASIS_STANDARD)
            db.broker_speichern("10.0.0.1", 1883, "m" * 32)


if __name__ == "__main__":
    unittest.main()

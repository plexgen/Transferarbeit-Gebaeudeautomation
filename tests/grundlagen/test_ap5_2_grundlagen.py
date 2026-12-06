"""
AP5.2: gemeinsamer Broker (common.broker), Schema-Migration 1 → 2 mit Sicherungskopie, Broker- und
Teamfunktionen der Datenbank (common.datenbank) und Einzelinstanz-Sperre (common.einzelinstanz).

Die Migration wird mit _altbestand_v1.dozentdb geprüft: Diese Datenbank wurde am 05.12.2026 mit dem
bisherigen Code (Schema-Version 1, Stand cc2d7a4) erzeugt und befüllt (Teams 1–10, Team 3 umbenannt und
inaktiv, Team 4 mit Zufallsstartwert und Startwerten, eine Vorlage, Teamkopien für Team 2 und 5 – Team 5
geändert –, ein Broker-Eintrag). Die Datei wird nie verändert; jeder Test arbeitet mit einer Kopie.
"""

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import _pfad
from common import broker, datenbank, topics
from common.datenbank import Datenbank, DatenbankFehler
from common.einzelinstanz import Einzelinstanz, InstanzBereitsAktiv

ALTBESTAND = Path(__file__).resolve().parent / "_altbestand_v1.dozentdb"
ALTBESTAND_SHA256 = "8803109638f1e9d34fffbffc3e63edf7a5ec8be6c72e526d9511619ba68258cb"


def inhalt(pfad):
    """Vollständiger Tabelleninhalt (ohne broker) als vergleichbares Dict."""
    con = sqlite3.connect(pfad)
    try:
        return {t: con.execute(f"SELECT * FROM {t} ORDER BY id").fetchall()
                for t in ("teams", "mapping_vorlagen", "vorlage_eintraege", "team_mappings", "team_eintraege")}
    finally:
        con.close()


def user_version(pfad):
    con = sqlite3.connect(pfad)
    try:
        return con.execute("PRAGMA user_version").fetchone()[0]
    finally:
        con.close()


# ------------------------------------------------------------------ Broker-Prüfung

class TestBrokerPruefung(unittest.TestCase):
    def test_gueltige_hosts(self):
        for host in ("192.168.1.10", "127.0.0.1", "10.0.0.255", "localhost", "broker.schule.local",
                     "test-broker.example.ch", "a", "mqtt1", "x" * 63 + ".ch"):
            with self.subTest(host=host):
                self.assertIsNone(broker.host_fehler(host))

    def test_ungueltige_hosts(self):
        faelle = {
            "": "fehlt", None: "fehlt", 1883: "fehlt",
            " broker.local": "Leerzeichen", "broker .local": "Leerzeichen", "broker.local\t": "Leerzeichen",
            "mqtt://broker.local": "mqtt://", "tcp://1.2.3.4": "mqtt://",
            "broker.local:1883": "eigenen Feld", "1.2.3.4:1883": "eigenen Feld",
            "::1": "IPv6", "fe80::1": "IPv6", "[::1]": "IPv6", "2001:db8::5": "IPv6",
            "256.1.1.1": "keine gültige IPv4", "1.2.3": "keine gültige IPv4", "1.2.3.4.5": "keine gültige IPv4",
            "010.0.0.1": "keine gültige IPv4", "1..2.3": "keine gültige IPv4",
            "-a.ch": "kein gültiger DNS", "a-.ch": "kein gültiger DNS", "bro_ker.ch": "kein gültiger DNS",
            "brökér.ch": "kein gültiger DNS", "a..ch": "leerer Namensteil", "broker.local.": "leerer Namensteil",
            "x" * 64 + ".ch": "länger als 63", ("a." * 127) + "ch": "länger als 253", "host.123": "weder",
        }
        for host, teil in faelle.items():
            with self.subTest(host=host):
                fehler = broker.host_fehler(host)
                self.assertIsNotNone(fehler)
                self.assertIn(teil, fehler)

    def test_port(self):
        for port in (1, 1883, 8883, 65535):
            self.assertIsNone(broker.port_fehler(port))
        for port in (0, 65536, -1, True, False, 1883.0, "1883", None):
            with self.subTest(port=port):
                self.assertIsNotNone(broker.port_fehler(port))

    def test_basis(self):
        self.assertIsNone(broker.basis_fehler(topics.BASIS_STANDARD))       # 12 Zeichen
        self.assertLessEqual(len(topics.BASIS_STANDARD), broker.MAX_BASIS)  # AP5.3 (S5): Grenze 32 statt 12
        for basis, teil in (("A" * 33, "höchstens 32"), ("", "leer"), ("a/b", "«/»"), ("a+b", "+"), (" ab", "Leerzeichen"),
                            (None, "leer")):
            with self.subTest(basis=basis):
                self.assertIn(teil, broker.basis_fehler(basis))

    def test_basis_ohne_leerzeichen_im_inneren(self):              # Befund B4 der manuellen Abnahme
        for basis in ("Abnahme 2", "a\tb", "a\u00a0b", "B-TGA 23"):
            with self.subTest(basis=basis):
                self.assertEqual(broker.basis_fehler(basis), "Die Topic-Basis darf keine Leerzeichen enthalten.")
                with self.assertRaises(broker.BrokerFehler):
                    broker.pruefe_broker("10.1.2.3", 1883, basis)
        for basis in ("Abnahme2", "B-TGA-23-T-a", "a_b.c-d"):     # keine weiteren Zeichenbeschränkungen
            self.assertIsNone(broker.basis_fehler(basis))

    def test_client_ids_bleiben_hoechstens_23_zeichen(self):
        for basis in ("B-TGA-23-T-a", "X" * 12):
            self.assertIsNone(broker.basis_fehler(basis))
            self.assertLessEqual(len(topics.client_id("sim", 10, basis)), 23)
            self.assertLessEqual(len(topics.client_id("dozent", None, basis)), 23)

    def test_alle_fehler_gesammelt(self):
        with self.assertRaises(broker.BrokerFehler) as cm:
            broker.pruefe_broker("::1", 0, "A" * 33)  # AP5.3 (S5): Grenze 32 statt 12
        self.assertEqual(len(cm.exception.fehler), 3)
        self.assertEqual(broker.pruefe_broker("10.1.2.3", 1883, "Basis").als_dict(),
                         {"host": "10.1.2.3", "port": 1883, "basis": "Basis"})

    def test_keine_namensaufloesung(self):
        import socket
        with mock.patch.object(socket, "getaddrinfo", side_effect=AssertionError("Namensauflösung")), \
                mock.patch.object(socket, "gethostbyname", side_effect=AssertionError("Namensauflösung")):
            broker.pruefe_broker("gibt-es-nicht.invalid", 1883, "B")


# ------------------------------------------------------------------ Migration 1 → 2

class TestMigration(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap52_mig_")
        self.ordner = Path(self._tmp.name)
        self.pfad = self.ordner / "dozent.db"
        self.assertEqual(hashlib.sha256(ALTBESTAND.read_bytes()).hexdigest(), ALTBESTAND_SHA256)
        shutil.copyfile(ALTBESTAND, self.pfad)
        self.vorher = inhalt(self.pfad)

    def tearDown(self):
        self._tmp.cleanup()

    def test_altbestand_ist_version_1(self):
        self.assertEqual(user_version(self.pfad), 1)
        self.assertEqual(len(self.vorher["teams"]), 10)
        self.assertEqual(len(self.vorher["team_mappings"]), 2)

    def test_migration_erhaelt_alle_daten(self):
        db = Datenbank(self.pfad).initialisieren()
        self.assertEqual(db.migriert, "dozent.db.v1.bak")
        self.assertEqual(user_version(self.pfad), 3)  # AP5.3 (S5): Migration 1 → 3
        self.assertEqual(inhalt(self.pfad), self.vorher)                    # alle übrigen Tabellen identisch
        # bisheriger Broker übernommen, Topic-Basis = Standard
        self.assertEqual(db.broker_laden(), {"host": "broker.schule.local", "port": 1883,
                                             "basis": topics.BASIS_STANDARD})
        team3, team4 = db.team_details(3), db.team_details(4)
        self.assertEqual((team3["name"], team3["aktiv"]), ("Team Drei", False))
        self.assertEqual((team4["seed"], team4["startwerte"]), (4711, {"temp_wasser": 27.5, "co2": 800}))
        k, version, herkunft = db.team_mapping_laden(5)
        self.assertEqual((version, herkunft, k.zuordnungen[0].gruppenadresse), (2, ("Grundvorlage", 1), "0/0/3"))
        with db.verbindung() as con:
            self.assertEqual(con.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(con.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_sicherungskopie_ist_vollstaendige_v1(self):
        Datenbank(self.pfad).initialisieren()
        sicherung = self.ordner / "dozent.db.v1.bak"
        self.assertEqual(user_version(sicherung), 1)
        self.assertEqual(inhalt(sicherung), self.vorher)
        con = sqlite3.connect(sicherung)
        self.assertEqual(con.execute("SELECT name, host, port FROM broker").fetchall(),
                         [("Schule", "broker.schule.local", 1883)])
        con.close()

    def test_bestehende_sicherung_wird_nicht_ueberschrieben(self):
        alt = self.ordner / "dozent.db.v1.bak"
        alt.write_bytes(b"fremde Sicherung")
        db = Datenbank(self.pfad).initialisieren()
        self.assertEqual(alt.read_bytes(), b"fremde Sicherung")
        self.assertRegex(db.migriert, r"^dozent\.db\.v1\.\d{8}-\d{6}-1\.bak$")
        self.assertEqual(user_version(self.ordner / db.migriert), 1)

    def test_zweites_oeffnen_migriert_nicht_erneut(self):
        Datenbank(self.pfad).initialisieren()
        db = Datenbank(self.pfad).initialisieren()
        self.assertIsNone(db.migriert)
        self.assertEqual(sorted(p.name for p in self.ordner.iterdir()), ["dozent.db", "dozent.db.v1.bak"])

    def test_fehler_mitten_in_der_migration_laesst_datenbank_unveraendert(self):
        roh_vorher = self.pfad.read_bytes()
        original = Datenbank._migrationsschritt

        def schritt(con, anweisung, parameter=()):
            if anweisung.startswith("PRAGMA user_version"):       # nach DROP und RENAME
                raise sqlite3.OperationalError("simulierter Abbruch")
            return original(con, anweisung, parameter)

        with mock.patch.object(Datenbank, "_migrationsschritt", staticmethod(schritt)):
            with self.assertRaises(DatenbankFehler) as cm:
                Datenbank(self.pfad).initialisieren()
        self.assertIn("Datenbank unverändert", str(cm.exception))
        self.assertEqual(user_version(self.pfad), 1)
        self.assertEqual(inhalt(self.pfad), self.vorher)
        con = sqlite3.connect(self.pfad)
        self.assertEqual([r[1] for r in con.execute("PRAGMA table_info(broker)")], ["id", "name", "host", "port"])
        self.assertEqual(con.execute("SELECT name FROM sqlite_master WHERE name = 'broker_neu'").fetchall(), [])  # AP5.3 (S5): Name der Hilfstabelle
        con.close()
        self.assertEqual(self.pfad.read_bytes(), roh_vorher)                # Datei byte-gleich
        # danach gelingt die Migration (bestehende Sicherung bleibt, neue mit Zeitstempel)
        db = Datenbank(self.pfad).initialisieren()
        self.assertEqual(user_version(self.pfad), 3)  # AP5.3 (S5): Migration 1 → 3
        self.assertNotEqual(db.migriert, "dozent.db.v1.bak")

    def test_mehrere_broker_eintraege_brechen_ab(self):
        con = sqlite3.connect(self.pfad)
        con.execute("INSERT INTO broker (name, host, port) VALUES ('Zweiter', 'b2.local', 1883)")
        con.commit()
        con.close()
        vorher = self.pfad.read_bytes()
        with self.assertRaises(DatenbankFehler) as cm:
            Datenbank(self.pfad).initialisieren()
        self.assertIn("2 Einträge", str(cm.exception))
        self.assertEqual(self.pfad.read_bytes(), vorher)
        self.assertEqual(user_version(self.pfad), 1)

    def test_leere_broker_tabelle(self):
        con = sqlite3.connect(self.pfad)
        con.execute("DELETE FROM broker")
        con.commit()
        con.close()
        db = Datenbank(self.pfad).initialisieren()
        self.assertIsNone(db.broker_laden())

    def test_unbekannte_version(self):
        con = sqlite3.connect(self.pfad)
        con.execute("PRAGMA user_version = 4")  # AP5.3 (S5): 3 ist jetzt die aktuelle Version
        con.close()
        with self.assertRaises(DatenbankFehler) as cm:
            Datenbank(self.pfad).initialisieren()
        self.assertIn("Schema-Version 4, erwartet 3", str(cm.exception))
        self.assertFalse((self.ordner / "dozent.db.v1.bak").exists())


# ------------------------------------------------------------------ Broker und Teams in der Datenbank

class TestBrokerUndTeams(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap52_db_")
        self.db = Datenbank(Path(self._tmp.name) / "dozent.db").initialisieren()
        self.db.teams_sicherstellen()

    def tearDown(self):
        self._tmp.cleanup()

    def test_neue_datenbank_ohne_broker(self):
        self.assertIsNone(self.db.broker_laden())
        with self.db.verbindung() as con:
            self.assertEqual(con.execute("PRAGMA user_version").fetchone()[0], 3)  # AP5.3 (S5): Schema-Version 3

    def test_broker_speichern_und_ersetzen(self):
        alt, neu = self.db.broker_speichern("10.0.0.5", 1883, "B-TGA-23-T-a")
        self.assertIsNone(alt)
        self.assertEqual(neu, {"host": "10.0.0.5", "port": 1883, "basis": "B-TGA-23-T-a"})
        alt, neu = self.db.broker_speichern("broker.local", 8883, "Kurs2")
        self.assertEqual(alt["host"], "10.0.0.5")
        self.assertEqual(self.db.broker_laden(), {"host": "broker.local", "port": 8883, "basis": "Kurs2"})
        with self.db.verbindung() as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM broker").fetchone()[0], 1)

    def test_ungueltiger_broker_wird_nicht_gespeichert(self):
        self.db.broker_speichern("10.0.0.5", 1883, "B")
        for host, port, basis in (("::1", 1883, "B"), ("x", 0, "B"), ("x", 1883, "A" * 33)):  # AP5.3 (S5): Grenze 32
            with self.assertRaises(broker.BrokerFehler):
                self.db.broker_speichern(host, port, basis)
        self.assertEqual(self.db.broker_laden()["host"], "10.0.0.5")

    def test_genau_ein_eintrag_in_der_datenbank_erzwungen(self):
        with self.db.verbindung() as con:
            with self.assertRaises(sqlite3.IntegrityError):
                con.execute("INSERT INTO broker (id, name, host, port, basis) VALUES (2, 'x', 'h', 1, 'b')")
            with self.assertRaises(sqlite3.IntegrityError):
                con.execute("INSERT INTO broker (id, name, host, port, basis) VALUES (1, 'x', 'h', 1, ?)", ("A" * 33,))  # AP5.3 (S5): CHECK 32

    def test_team_speichern(self):
        alt, neu = self.db.team_speichern(4, "Blau", False, 12, {"ph": 7.0})
        self.assertEqual((alt["name"], alt["aktiv"], alt["seed"], alt["startwerte"]), ("Team 4", True, None, None))
        self.assertEqual(self.db.team_details(4), {"nummer": 4, "name": "Blau", "aktiv": False, "seed": 12,
                                                   "startwerte": {"ph": 7.0}})
        self.db.team_speichern(4, "Blau", True, None, {})
        self.assertEqual(self.db.team_details(4)["startwerte"], None)
        self.assertEqual([t["nummer"] for t in self.db.teams_details()], list(range(1, 11)))

    def test_team_speichern_ungueltig(self):
        for args, teil in (((4, "", True, None, None), "fehlt"), ((4, "   ", True, None, None), "fehlt"),
                           ((4, " a", True, None, None), "Leerzeichen"), ((4, "x" * 41, True, None, None), "40"),
                           ((4, "a", 1, None, None), "true oder false"), ((4, "a", True, 1.5, None), "ganze Zahl"),
                           ((4, "a", True, True, None), "ganze Zahl"), ((4, "a", True, None, [1]), "Objekt"),
                           ((11, "a", True, None, None), "Teamnummer")):
            with self.subTest(args=args):
                with self.assertRaises(Exception) as cm:
                    self.db.team_speichern(*args)
                self.assertIn(teil, str(cm.exception))
        self.assertEqual(self.db.team_details(4)["name"], "Team 4")
        self.db.team_speichern(4, "x" * 40, True, None, None)                # Grenze 40 erlaubt


# ------------------------------------------------------------------ Einzelinstanz

HALTER = r"""
import sys, time
sys.path.insert(0, {src!r})
from common.einzelinstanz import Einzelinstanz
sperre = Einzelinstanz({pfad!r}).erwerben()     # Referenz halten: sonst schliesst Python die Datei sofort
print("GESPERRT", flush=True)
time.sleep(120)
"""


class TestEinzelinstanz(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap52_sperre_")
        self.pfad = Path(self._tmp.name) / "dozent" / "dozent.lock"

    def tearDown(self):
        self._tmp.cleanup()

    def test_zweite_sperre_im_selben_prozess_abgelehnt(self):
        a = Einzelinstanz(self.pfad).erwerben()
        with self.assertRaises(InstanzBereitsAktiv):
            Einzelinstanz(self.pfad).erwerben()
        a.freigeben()
        b = Einzelinstanz(self.pfad).erwerben()
        self.assertTrue(b.gehalten)
        b.freigeben()

    def test_andere_datei_wird_nicht_blockiert(self):
        with Einzelinstanz(self.pfad):
            with Einzelinstanz(self.pfad.parent.parent / "bridge" / "team1" / "bridge.lock") as andere:
                self.assertTrue(andere.gehalten)

    def test_onedrive_abgelehnt(self):
        from common.konfiguration import KonfigurationsFehler
        with mock.patch.dict(os.environ, {"OneDrive": str(self.pfad.parent.parent)}):
            with self.assertRaises(KonfigurationsFehler):
                Einzelinstanz(self.pfad).erwerben()

    def test_freigabe_nach_hartem_abbruch(self):
        p = subprocess.Popen([sys.executable, "-B", "-c", HALTER.format(src=str(_pfad.SRC), pfad=str(self.pfad))],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
        try:
            self.assertEqual(p.stdout.readline().strip(), "GESPERRT")
            with self.assertRaises(InstanzBereitsAktiv):
                Einzelinstanz(self.pfad).erwerben()
            p.kill()                                     # harter Abbruch (TerminateProcess)
            p.wait(10)
            ende = time.monotonic() + 5
            while True:
                try:
                    sperre = Einzelinstanz(self.pfad).erwerben()
                    break
                except InstanzBereitsAktiv:
                    if time.monotonic() > ende:
                        raise
                    time.sleep(0.05)
            self.assertTrue(self.pfad.exists())          # Datei bleibt liegen und blockiert nicht
            sperre.freigeben()
        finally:
            if p.poll() is None:
                p.kill()
                p.wait(10)
            p.stdout.close()


if __name__ == "__main__":
    unittest.main()

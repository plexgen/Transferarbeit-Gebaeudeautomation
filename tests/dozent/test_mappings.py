"""
AP6, Etappe 3: Mapping-Verwaltung (src/dozent/mappings.py).

Testfälle gemäss Konzept Kapitel 9.1: T1–T17, T19 sowie K (Vorlage während des Zuweisens gelöscht, F0)
und die Entscheide F1–F3. T18 und T20 (API) folgen in Etappe 4.
Alle Zeitfenster-Fälle werden deterministisch erzwungen (mock); echte Threads nur als Zusatznachweis.
Ohne MQTT-Broker, ohne KNX Virtual; jede Testklasse mit eigener temporärer Datenbank.
"""

import json
import os
import sqlite3
import stat
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import _pfad
from common import import_export as ie
from common import mapping as mapping_modul
from common.datenbank import Datenbank, DatenbankFehler, VersionsKonflikt
from common.konfiguration import KonfigurationsFehler
from common.mapping import ValidierungsFehler
from common.topics import TopicFehler
from dozent import mappings as m
from dozent.mappings import BestaetigungErforderlich, EingabeFehler, MappingVerwaltung, VorlageGeloescht

UNGUELTIGE_VERSIONEN = (None, True, False, -1, "1", 1.0)


def zuordnungen(n=2, praefix="Licht", ga_haupt=1):
    return [{"bezeichnung": f"{praefix} {i}", "topic": f"{praefix}/Raum{i}",
             "gruppenadresse": f"{ga_haupt}/{i // 256}/{i % 256}", "dpt": "1.001", "richtung": "mqtt_zu_knx",
             "uebersetzung": None, "aktiv": True} for i in range(1, n + 1)]


def vorlage(name="Licht", n=2, praefix="Licht"):
    return {"name": name, "zuordnungen": zuordnungen(n, praefix)}


def team_daten(team, name="Eigen", n=2, praefix="Eigen"):
    return {"name": name, "team": team, "zuordnungen": zuordnungen(n, praefix, ga_haupt=2)}


def echter_fehler(sql):
    """Erzeugt einen echten sqlite3.IntegrityError (mit sqlite_errorcode) im Arbeitsspeicher."""
    con = sqlite3.connect(":memory:")
    try:
        con.execute("PRAGMA foreign_keys = ON")
        con.execute("CREATE TABLE a (id INTEGER PRIMARY KEY)")
        con.execute("CREATE TABLE b (a_id INTEGER REFERENCES a(id), n TEXT UNIQUE)")
        con.execute("INSERT INTO b VALUES (NULL, 'x')")
        try:
            con.execute(sql)
        except sqlite3.IntegrityError as e:
            return e
    finally:
        con.close()
    raise AssertionError("kein IntegrityError entstanden")


FK_FEHLER = "INSERT INTO b VALUES (99, 'y')"            # sqlite_errorcode 787
UNIQUE_FEHLER = "INSERT INTO b VALUES (NULL, 'x')"      # sqlite_errorcode 2067


class Basis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap6_map_")
        self.ordner = Path(self._tmp.name)
        self.pfad = self.ordner / "dozent.db"
        self.v, self.neu_angelegt = MappingVerwaltung.oeffnen(self.pfad)
        self.db = self.v.db

    def tearDown(self):
        for datei in self.ordner.rglob("*"):            # schreibgeschützte Testdateien wieder freigeben
            try:
                os.chmod(datei, stat.S_IWRITE | stat.S_IREAD)
            except OSError:
                pass
        self._tmp.cleanup()     # schlägt unter Windows fehl, falls eine Verbindung offen geblieben wäre

    # --- Hilfen ---

    def schnappschuss(self):
        """Vollständiger Inhalt aller Tabellen (ohne Zeitstempel-Unterschiede zu verbergen)."""
        with self.db.verbindung() as con:
            return {t: [tuple(r) for r in con.execute(f"SELECT * FROM {t} ORDER BY id")]
                    for t in ("teams", "mapping_vorlagen", "vorlage_eintraege", "team_mappings", "team_eintraege")}

    def neue_vorlage(self, name="Licht", n=2, praefix="Licht", beschreibung=None):
        return self.v.vorlage_speichern(vorlage(name, n, praefix), beschreibung, 0)["version"]

    def zuweisen(self, name, team, ersetzen=False, verwerfen=False, erwartete_version=None, vorlagenversion=None):
        vorschau = self.v.zuweisen_vorschau(name, [team])
        eintrag = vorschau["teams"][0]
        return self.v.vorlage_zuweisen_team(name, {
            "team": team,
            "erwartete_version": eintrag["erwartete_version"] if erwartete_version is None else erwartete_version,
            "erwartete_vorlagenversion": vorschau["vorlagenversion"] if vorlagenversion is None else vorlagenversion,
            "ersetzen": ersetzen, "unterschiede_verwerfen": verwerfen})

    def team(self, team):
        return self.v.team_mapping_laden(team)

    def datei(self, name, daten):
        pfad = self.ordner / name
        pfad.write_text(daten if isinstance(daten, str) else json.dumps(daten, ensure_ascii=False), encoding="utf-8")
        return pfad


# ------------------------------------------------------------------
# T19 – Teams 1–10 (O5)
# ------------------------------------------------------------------

class TestT19TeamsSicherstellen(Basis):
    def test_erster_start_und_idempotent(self):
        self.assertEqual(self.neu_angelegt, list(range(1, 11)))
        self.assertEqual([t["team"] for t in self.v.teams_uebersicht()], list(range(1, 11)))
        vorher = self.schnappschuss()
        _, neu = MappingVerwaltung.oeffnen(self.pfad)
        self.assertEqual(neu, [])
        self.assertEqual(self.schnappschuss(), vorher)
        with self.db.verbindung() as con:
            self.assertEqual(con.execute("PRAGMA user_version").fetchone()[0], 3)      # O2 (Schema v3 seit AP5.3, S5)

    def test_bestehende_daten_bleiben(self):
        pfad = self.ordner / "alt.db"
        alt = Datenbank(pfad).initialisieren()
        alt.team_anlegen(4, "Delfine")
        alt.team_mapping_speichern(mapping_modul.konfiguration_aus_dict(dict(team_daten(4), team=4)))
        v, neu = MappingVerwaltung.oeffnen(pfad)
        self.assertEqual(neu, [1, 2, 3, 5, 6, 7, 8, 9, 10])
        team4 = next(t for t in v.teams_uebersicht() if t["team"] == 4)
        self.assertEqual((team4["teamname"], team4["mapping"]["version"], team4["status"]["status"]),
                         ("Delfine", 1, "ohne_vorlage"))


# ------------------------------------------------------------------
# T1–T3 – Vorlagen
# ------------------------------------------------------------------

class TestT1VorlageErstellen(Basis):
    def test_neu(self):
        e = self.v.vorlage_speichern(vorlage(), "Beschreibung", 0)
        self.assertEqual(e, {"name": "Licht", "version": 1, "teams_betroffen": []})
        geladen = self.v.vorlage_laden("Licht")
        self.assertEqual((geladen["version"], geladen["beschreibung"], geladen["zuordnungen"]),
                         (1, "Beschreibung", zuordnungen(2)))
        self.assertEqual([x["name"] for x in self.v.vorlagen_liste()], ["Licht"])

    def test_doppelt_und_andere_schreibweise(self):
        self.neue_vorlage()
        vorher = self.schnappschuss()
        with self.assertRaises(DatenbankFehler) as cm:
            self.v.vorlage_speichern(vorlage(), None, 0)
        self.assertIn("existiert bereits", str(cm.exception))
        for name in ("licht", "LICHT"):
            with self.subTest(name=name):
                with self.assertRaises(DatenbankFehler) as cm:
                    self.v.vorlage_speichern(vorlage(name), None, 0)
                self.assertIn("Es gibt bereits die Vorlage «Licht»", str(cm.exception))
        self.assertEqual(self.schnappschuss(), vorher)

    def test_ungueltige_eingaben(self):
        for wert in UNGUELTIGE_VERSIONEN:
            with self.subTest(erwartete_version=wert):
                with self.assertRaises(EingabeFehler):
                    self.v.vorlage_speichern(vorlage(), None, wert)
        for beschreibung in (5, "x" * 1001):
            with self.assertRaises(EingabeFehler):
                self.v.vorlage_speichern(vorlage(), beschreibung, 0)
        with self.assertRaises(ValidierungsFehler):            # Vorlage darf keine Teamnummer haben
            self.v.vorlage_speichern(dict(vorlage(), team=3), None, 0)
        self.assertEqual(self.v.vorlagen_liste(), [])


class TestT2VorlageBearbeiten(Basis):
    def test_bearbeiten(self):
        self.neue_vorlage()
        vorher = self.v.vorlage_laden("Licht")["geaendert"]
        e = self.v.vorlage_speichern(vorlage(n=3), "neu", 1)
        self.assertEqual(e["version"], 2)
        geladen = self.v.vorlage_laden("Licht")
        self.assertEqual((len(geladen["zuordnungen"]), geladen["beschreibung"]), (3, "neu"))
        self.assertGreater(geladen["geaendert"], vorher)

    def test_betroffene_teams_werden_genannt(self):
        self.neue_vorlage()
        self.zuweisen("Licht", 3)
        self.zuweisen("Licht", 1)
        self.assertEqual(self.v.vorlage_speichern(vorlage(n=3), None, 1)["teams_betroffen"], [1, 3])

    def test_nicht_existierend(self):
        with self.assertRaises(DatenbankFehler) as cm:
            self.v.vorlage_speichern(vorlage(), None, 2)
        self.assertIn("existiert nicht (mehr)", str(cm.exception))
        self.assertEqual(self.v.vorlagen_liste(), [])

    def test_f2_restzeitfenster_dokumentiert(self):
        """
        F2-Zeitfenster: Wird die Vorlage zwischen der Vorprüfung in mappings.py und
        Datenbank.vorlage_speichern gelöscht, meldet die Datenbank seit der A6-Korrektur (Entscheid E-3,
        06.12.2026) einen Versionskonflikt. Früher legte sie die Vorlage still als Version 1 neu an.
        Geprüft wird zusätzlich, dass keine neue Vorlage entstanden ist.
        """
        self.neue_vorlage()
        original = Datenbank.vorlage_speichern

        def dazwischen(db, konfig, beschreibung=None, erwartete_version=None):
            db.vorlage_loeschen("Licht", 1)
            return original(db, konfig, beschreibung, erwartete_version)
        with mock.patch.object(Datenbank, "vorlage_speichern", dazwischen):
            with self.assertRaises(VersionsKonflikt) as cm:
                self.v.vorlage_speichern(vorlage(n=3), None, 1)
        self.assertIn("existiert nicht mehr", str(cm.exception))
        self.assertEqual(self.v.vorlagen_liste(), [])                    # keine neue Vorlage (Version 1)
        with self.db.verbindung() as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM mapping_vorlagen").fetchone()[0], 0)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM vorlage_eintraege").fetchone()[0], 0)


class TestT3VorlageLoeschen(Basis):
    def test_loeschen(self):
        self.neue_vorlage()
        self.assertEqual(self.v.vorlage_loeschen("Licht", 1), {"name": "Licht"})
        self.assertEqual(self.v.vorlagen_liste(), [])

    def test_verwendet_abgelehnt(self):
        self.neue_vorlage()
        self.zuweisen("Licht", 2)
        vorher = self.schnappschuss()
        with self.assertRaises(DatenbankFehler) as cm:
            self.v.vorlage_loeschen("Licht", 1)
        self.assertIn("Team 2", str(cm.exception))
        self.assertEqual(self.schnappschuss(), vorher)

    def test_version(self):
        self.neue_vorlage()
        self.v.vorlage_speichern(vorlage(n=3), None, 1)
        with self.assertRaises(VersionsKonflikt):
            self.v.vorlage_loeschen("Licht", 1)
        for wert in (0, True, None, "2"):
            with self.subTest(wert=wert):
                with self.assertRaises(EingabeFehler):
                    self.v.vorlage_loeschen("Licht", wert)
        self.assertEqual(self.v.vorlage_laden("Licht")["version"], 2)


# ------------------------------------------------------------------
# T4–T9 – Zuweisen, Unabhängigkeit, Status, Übernehmen, Schutz
# ------------------------------------------------------------------

class TestT4Zuweisen(Basis):
    def test_einzeln(self):
        self.neue_vorlage()
        e = self.zuweisen("Licht", 1)
        self.assertEqual(e, {"team": 1, "version": 1, "vorlagenversion": 1})
        t = self.team(1)
        self.assertEqual((t["herkunft"], t["status"]["status"], t["zuordnungen"]),
                         ({"vorlage": "Licht", "vorlage_version": 1}, "entspricht_vorlage", zuordnungen(2)))

    def test_mehrere_teams_je_eigenes_ergebnis(self):
        self.neue_vorlage()
        self.v.team_mapping_speichern(2, team_daten(2), 0)           # Team 2 hat schon ein Mapping
        vorschau = self.v.zuweisen_vorschau("Licht", [1, 2, 3])
        self.assertEqual([t["aktion"] for t in vorschau["teams"]], ["neu", "ersetzen", "neu"])
        self.assertEqual(vorschau["teams"][1]["bestaetigungen"], ["ersetzen", "unterschiede_verwerfen"])
        ziele = [{"team": t["team"], "erwartete_version": t["erwartete_version"],
                  "erwartete_vorlagenversion": vorschau["vorlagenversion"], "ersetzen": False,
                  "unterschiede_verwerfen": False} for t in vorschau["teams"]]
        e = self.v.vorlage_zuweisen("Licht", ziele)["ergebnisse"]
        self.assertEqual([(x["team"], x["ok"]) for x in e], [(1, True), (2, False), (3, True)])
        self.assertEqual(e[1]["grund"], "ersetzen")
        self.assertEqual(self.team(2)["herkunft"], None)               # Team 2 unverändert
        self.assertEqual(self.team(3)["status"]["status"], "entspricht_vorlage")

    def test_formfehler_verhindern_alles(self):
        self.neue_vorlage()
        gut = {"team": 1, "erwartete_version": 0, "erwartete_vorlagenversion": 1, "ersetzen": False,
               "unterschiede_verwerfen": False}
        faelle = [[], "x", [gut, gut], [gut, dict(gut, team=11)], [gut, dict(gut, extra=1)],
                  [gut, {k: v for k, v in gut.items() if k != "ersetzen"}], [dict(gut, ersetzen=1)],
                  [dict(gut, erwartete_vorlagenversion=0)], [dict(gut, erwartete_vorlagenversion=True)],
                  [dict(gut, erwartete_version=True)]]
        for ziele in faelle:
            with self.subTest(ziele=ziele):
                with self.assertRaises((EingabeFehler, TopicFehler)):
                    self.v.vorlage_zuweisen("Licht", ziele)
        self.assertIsNone(self.v.teams_uebersicht()[0]["mapping"])


class TestT5T6Unabhaengigkeit(Basis):
    def setUp(self):
        super().setUp()
        self.neue_vorlage()
        self.zuweisen("Licht", 1)
        self.zuweisen("Licht", 2)

    def test_t5_teamkopie_aendern(self):
        vorlage_vorher, team2_vorher = self.v.vorlage_laden("Licht"), self.team(2)
        geaendert = dict(vorlage(n=3), team=1)
        self.assertEqual(self.v.team_mapping_speichern(1, geaendert, 1)["version"], 2)
        self.assertEqual(self.v.vorlage_laden("Licht"), vorlage_vorher)
        self.assertEqual(self.team(2), team2_vorher)
        self.assertEqual(self.team(1)["herkunft"], {"vorlage": "Licht", "vorlage_version": 1})   # Bezug bleibt

    def test_t6_vorlage_aendern(self):
        vorher = {t: self.team(t) for t in (1, 2)}
        self.v.vorlage_speichern(vorlage(n=4), None, 1)
        for t in (1, 2):
            nachher = self.team(t)
            for feld in ("version", "herkunft", "zuordnungen", "name"):
                self.assertEqual(nachher[feld], vorher[t][feld], (t, feld))


class TestT7StatusUndVergleich(Basis):
    def setUp(self):
        super().setUp()
        self.neue_vorlage(n=3)
        for t in (1, 2, 3):
            self.zuweisen("Licht", t)

    def test_alle_status(self):
        kopie = self.team(2)
        kopie["zuordnungen"][0]["topic"] = "Licht/Anders"
        self.v.team_mapping_speichern(2, {"name": "Licht", "zuordnungen": kopie["zuordnungen"]}, 1)
        self.v.team_mapping_speichern(5, team_daten(5), 0)
        status = {t["team"]: t["status"]["status"] for t in self.v.teams_uebersicht()}
        self.assertEqual((status[1], status[2], status[4], status[5]),
                         ("entspricht_vorlage", "eigene_aenderungen", "kein_mapping", "ohne_vorlage"))
        # nur die Beschreibung ändern → neue Version, gleicher Inhalt
        self.v.vorlage_speichern(vorlage(n=3), "nur Beschreibung", 1)
        status = {t["team"]: t["status"] for t in self.v.teams_uebersicht()}
        self.assertEqual((status[1]["status"], status[2]["status"]), ("neue_version_inhalt_gleich", "neue_version"))
        self.assertIn("Unterschiede können eigene Änderungen enthalten", status[2]["text"])
        self.assertEqual((status[1]["vorlage_version_kopie"], status[1]["vorlage_version_aktuell"]), (1, 2))

    def test_vergleich(self):
        neu = vorlage(n=3)["zuordnungen"]
        neu[0]["gruppenadresse"] = "1/0/99"                       # geändert
        neu[1]["bezeichnung"] = "licht 2"                          # nur Schreibweise
        del neu[2]                                                 # nur in der Teamkopie
        neu.append(zuordnungen(4)[3])                              # nur in der Vorlage
        self.v.vorlage_speichern({"name": "Licht", "zuordnungen": neu}, None, 1)
        v = self.v.vergleich(1)
        u = v["unterschiede"]
        self.assertEqual(v["status"]["status"], "neue_version")
        self.assertEqual((u["nur_bisher"], u["nur_neu"], u["gleich"], u["inhalt_gleich"]),
                         (["Licht 3"], ["Licht 4"], 0, False))
        self.assertEqual({g["bezeichnung"]: [f["feld"] for f in g["felder"]] for g in u["geaendert"]},
                         {"Licht 1": ["gruppenadresse"], "Licht 2": ["bezeichnung"]})
        self.assertEqual(u["geaendert"][0]["felder"][0], {"feld": "gruppenadresse", "bisher": "1/0/1", "neu": "1/0/99"})

    def test_reihenfolge(self):
        z = zuordnungen(3)
        self.v.vorlage_speichern({"name": "Licht", "zuordnungen": [z[2], z[0], z[1]]}, None, 1)
        u = self.v.vergleich(1)["unterschiede"]
        self.assertEqual((u["reihenfolge_geaendert"], u["inhalt_gleich"], u["geaendert"], u["gleich"]),
                         (True, False, [], 3))


class TestT8T9UebernehmenUndSchutz(Basis):
    def setUp(self):
        super().setUp()
        self.neue_vorlage()
        self.zuweisen("Licht", 1)

    def test_t8_nur_ausdruecklich(self):
        self.v.vorlage_speichern(vorlage(n=3), None, 1)
        self.assertEqual(self.team(1)["zuordnungen"], zuordnungen(2))           # ohne Aufruf keine Änderung
        e = self.v.vorlage_uebernehmen(1, 1, 2, ersetzen=True, unterschiede_verwerfen=True)
        self.assertEqual((e["version"], e["vorlagenversion"]), (2, 2))
        t = self.team(1)
        self.assertEqual((t["zuordnungen"], t["herkunft"]["vorlage_version"], t["status"]["status"]),
                         (zuordnungen(3), 2, "entspricht_vorlage"))

    def test_t8_inhalt_gleich_braucht_nur_erste_bestaetigung(self):
        self.v.vorlage_speichern(vorlage(), "andere Beschreibung", 1)
        self.assertEqual(self.v.vergleich(1)["status"]["status"], "neue_version_inhalt_gleich")
        with self.assertRaises(BestaetigungErforderlich) as cm:
            self.v.vorlage_uebernehmen(1, 1, 2, ersetzen=False, unterschiede_verwerfen=False)
        self.assertEqual(cm.exception.grund, "ersetzen")
        self.assertEqual(self.v.vorlage_uebernehmen(1, 1, 2, ersetzen=True, unterschiede_verwerfen=False)["version"], 2)

    def test_t9_eigene_aenderungen_geschuetzt(self):
        eigen = self.team(1)
        eigen["zuordnungen"][0]["topic"] = "Licht/Eigen"
        self.v.team_mapping_speichern(1, {"name": "Licht", "zuordnungen": eigen["zuordnungen"]}, 1)
        self.assertEqual(self.team(1)["status"]["status"], "eigene_aenderungen")
        for vorlagen_aenderung in (False, True):
            with self.subTest(nach_vorlagenaenderung=vorlagen_aenderung):
                if vorlagen_aenderung:
                    self.v.vorlage_speichern(vorlage(n=3), None, 1)
                vv = self.v.vorlage_laden("Licht")["version"]
                vorher = self.schnappschuss()
                with self.assertRaises(BestaetigungErforderlich) as cm:
                    self.zuweisen("Licht", 1, ersetzen=False, verwerfen=False)
                self.assertEqual(cm.exception.grund, "ersetzen")
                with self.assertRaises(BestaetigungErforderlich) as cm:
                    self.zuweisen("Licht", 1, ersetzen=True, verwerfen=False)
                self.assertEqual(cm.exception.grund, "unterschiede_verwerfen")
                self.assertIn("können eigene Änderungen enthalten", str(cm.exception))
                geaendert = [g["bezeichnung"] for g in cm.exception.daten["unterschiede"]["geaendert"]]
                self.assertIn("Licht 1", geaendert)                                  # konkrete Liste
                with self.assertRaises(BestaetigungErforderlich):
                    self.v.vorlage_uebernehmen(1, 2, vv, ersetzen=True, unterschiede_verwerfen=False)
                self.assertEqual(self.schnappschuss(), vorher)                       # byte-gleich, gleiche Version
        e = self.zuweisen("Licht", 1, ersetzen=True, verwerfen=True)
        self.assertEqual(self.team(1)["zuordnungen"], zuordnungen(3))
        self.assertEqual(e["version"], 3)


# ------------------------------------------------------------------
# T10 und F3 – Versionskonflikte
# ------------------------------------------------------------------

class TestT10Versionskonflikte(Basis):
    def setUp(self):
        super().setUp()
        self.neue_vorlage()
        self.zuweisen("Licht", 1)

    def test_alle_aenderungen(self):
        self.v.vorlage_speichern(vorlage(n=3), None, 1)                # Benutzer A
        self.v.team_mapping_speichern(1, dict(vorlage(n=1), team=1), 1)
        vorher = self.schnappschuss()
        faelle = [
            ("Vorlage speichern", lambda: self.v.vorlage_speichern(vorlage(n=4), None, 1)),
            ("Vorlage löschen", lambda: self.v.vorlage_loeschen("Licht", 1)),
            ("Teamkopie speichern", lambda: self.v.team_mapping_speichern(1, dict(vorlage(), team=1), 1)),
            ("Teamkopie löschen", lambda: self.v.team_mapping_loeschen(1, 1)),
            ("Zuweisen", lambda: self.zuweisen("Licht", 1, True, True, erwartete_version=1)),
            ("Neu statt bestehend", lambda: self.v.team_mapping_speichern(1, dict(vorlage(), team=1), 0)),
            ("Zuweisen, Team hat kein Mapping mehr", lambda: self.zuweisen("Licht", 4, True, True, erwartete_version=1)),
        ]
        for name, aktion in faelle:
            with self.subTest(fall=name):
                with self.assertRaises(VersionsKonflikt) as cm:
                    aktion()
                self.assertTrue(str(cm.exception))
                self.assertEqual(self.schnappschuss(), vorher)

    def test_f3_vorlage_seit_vorschau_geaendert(self):
        vorschau = self.v.zuweisen_vorschau("Licht", [2])
        self.assertEqual(vorschau["vorlagenversion"], 1)
        self.v.vorlage_speichern(vorlage(n=3), None, 1)                # Vorlage ändert sich danach
        ziel = {"team": 2, "erwartete_version": 0, "erwartete_vorlagenversion": 1, "ersetzen": False,
                "unterschiede_verwerfen": False}
        e = self.v.vorlage_zuweisen("Licht", [ziel])["ergebnisse"][0]
        self.assertFalse(e["ok"])
        self.assertIn("seit der Vorschau geändert (Version 2, Vorschau zeigte 1)", e["fehler"])
        self.assertIn("neue Vorschau", e["fehler"])
        self.assertIsNone(self.v.teams_uebersicht()[1]["mapping"])
        e = self.v.vorlage_zuweisen("Licht", [dict(ziel, erwartete_vorlagenversion=2)])["ergebnisse"][0]
        self.assertEqual((e["ok"], e["vorlagenversion"]), (True, 2))           # tatsächlich zugewiesene Version


# ------------------------------------------------------------------
# K / F0 – Vorlage während des Zuweisens gelöscht (Variante b)
# ------------------------------------------------------------------

class TestKVorlageGeloescht(Basis):
    def setUp(self):
        super().setUp()
        self.neue_vorlage("Alt", praefix="Alt")
        self.zuweisen("Alt", 1)                                         # Team 1 hat eine Kopie von «Alt»
        self.neue_vorlage("Neu", praefix="Neu")

    def vorher_team1(self):
        return self.team(1)

    def test_fremdschluessel_fall_787(self):
        original = mapping_modul.kopie_fuer_team

        def dazwischen(v, t):
            self.db.vorlage_loeschen("Neu", 1)                          # Löschen zwischen Lesen und Schreiben
            return original(v, t)
        for team, ersetzen in ((2, False), (1, True)):                  # ohne und mit bestehender Kopie
            with self.subTest(team=team):
                if not any(x["name"] == "Neu" for x in self.v.vorlagen_liste()):
                    self.neue_vorlage("Neu", praefix="Neu")
                vorher = self.schnappschuss()
                with mock.patch.object(mapping_modul, "kopie_fuer_team", dazwischen):
                    with self.assertRaises(VorlageGeloescht) as cm:
                        self.zuweisen("Neu", team, ersetzen=ersetzen, verwerfen=ersetzen)
                self.assertEqual(str(cm.exception), "Vorlage wurde inzwischen gelöscht – nichts gespeichert")
                self.assertIsInstance(cm.exception.__cause__, sqlite3.IntegrityError)
                self.assertEqual(cm.exception.__cause__.sqlite_errorcode, sqlite3.SQLITE_CONSTRAINT_FOREIGNKEY)
                nachher = self.schnappschuss()
                vorher["mapping_vorlagen"] = [z for z in vorher["mapping_vorlagen"] if z[1] != "Neu"]
                vorher["vorlage_eintraege"] = [z for z in vorher["vorlage_eintraege"]
                                               if z[1] in {r[0] for r in vorher["mapping_vorlagen"]}]
                self.assertEqual(nachher, vorher)                       # vollständiger Rollback
        self.assertEqual(self.team(1)["herkunft"], {"vorlage": "Alt", "vorlage_version": 1})
        self.assertIsNone(self.v.teams_uebersicht()[1]["mapping"])

    def test_typeerror_fall_zweites_zeitfenster(self):
        original = Datenbank.vorlage_laden

        def laden(db, name):
            ergebnis = original(db, name)
            if sys._getframe(1).f_code.co_name == "vorlage_zuweisen":   # nur beim Lesen in vorlage_zuweisen
                db.vorlage_loeschen(name, 1)
            return ergebnis
        for team, ersetzen in ((2, False), (1, True)):
            with self.subTest(team=team):
                if not any(x["name"] == "Neu" for x in self.v.vorlagen_liste()):
                    self.neue_vorlage("Neu", praefix="Neu")
                team1 = self.team(1)
                with mock.patch.object(Datenbank, "vorlage_laden", laden):
                    with self.assertRaises(VorlageGeloescht) as cm:
                        self.zuweisen("Neu", team, ersetzen=ersetzen, verwerfen=ersetzen)
                self.assertIsInstance(cm.exception.__cause__, TypeError)
                self.assertEqual(self.team(1), team1)
                self.assertIsNone(self.v.teams_uebersicht()[1]["mapping"])

    def test_gegenprobe_unique_fehler_unveraendert(self):
        fehler = echter_fehler(UNIQUE_FEHLER)
        with mock.patch.object(mapping_modul, "kopie_fuer_team", side_effect=fehler):
            with self.assertRaises(sqlite3.IntegrityError) as cm:
                self.zuweisen("Neu", 2)
        self.assertIs(cm.exception, fehler)
        self.assertNotIsInstance(cm.exception, VorlageGeloescht)

    def test_gegenprobe_fremdschluessel_aber_vorlage_existiert(self):
        fehler = echter_fehler(FK_FEHLER)
        self.assertEqual(fehler.sqlite_errorcode, 787)
        with mock.patch.object(mapping_modul, "kopie_fuer_team", side_effect=fehler):
            with self.assertRaises(sqlite3.IntegrityError) as cm:
                self.zuweisen("Neu", 2)
        self.assertIs(cm.exception, fehler)

    def test_gegenprobe_typeerror_nicht_unmittelbar_aus_vorlage_zuweisen(self):
        def anderer_fehler(v, t):
            self.db.vorlage_loeschen("Neu", 1)          # Vorlage fehlt danach tatsächlich …
            raise TypeError("anderer Fehler")           # … aber der TypeError stammt nicht aus vorlage_zuweisen
        with mock.patch.object(mapping_modul, "kopie_fuer_team", anderer_fehler):
            with self.assertRaises(TypeError) as cm:
                self.zuweisen("Neu", 2)
        self.assertEqual(str(cm.exception), "anderer Fehler")

    def test_gegenprobe_typeerror_aber_vorlage_existiert_wieder(self):
        # echter TypeError aus vorlage_zuweisen; danach existiert die Vorlage wieder → kein VorlageGeloescht
        original = Datenbank.vorlage_laden

        def laden(db, name):
            ergebnis = original(db, name)
            if sys._getframe(1).f_code.co_name == "vorlage_zuweisen":
                db.vorlage_loeschen(name, 1)
            return ergebnis
        # Ausnahme direkt abfangen: assertRaises entfernt den Traceback, der für die Herkunftsprüfung nötig ist
        fehler = None
        with mock.patch.object(Datenbank, "vorlage_laden", laden):
            try:
                self.db.vorlage_zuweisen("Neu", 2, erwartete_version=0)
            except TypeError as e:
                fehler = e
        self.assertIsInstance(fehler, TypeError)
        self.assertTrue(self.v._ist_geloeschte_vorlage(fehler, "Neu"))
        self.neue_vorlage("Neu", praefix="Neu")
        self.assertFalse(self.v._ist_geloeschte_vorlage(fehler, "Neu"))
        self.assertFalse(self.v._ist_geloeschte_vorlage(fehler.with_traceback(None), "Gibt es nicht"))
        self.assertFalse(self.v._ist_geloeschte_vorlage(echter_fehler(UNIQUE_FEHLER), "Gibt es nicht"))
        self.assertFalse(self.v._ist_geloeschte_vorlage(ValueError("x"), "Gibt es nicht"))

    def test_unerwarteter_fehler_haelt_andere_teams_nicht_auf(self):
        fehler = echter_fehler(UNIQUE_FEHLER)
        original = mapping_modul.kopie_fuer_team

        def nur_team_2(v, t):
            if t == 2:
                raise fehler
            return original(v, t)
        ziele = [{"team": t, "erwartete_version": 0, "erwartete_vorlagenversion": 1, "ersetzen": False,
                  "unterschiede_verwerfen": False} for t in (2, 3)]
        with mock.patch.object(mapping_modul, "kopie_fuer_team", nur_team_2), \
                self.assertLogs("dozent.mappings", "ERROR") as logs:
            e = self.v.vorlage_zuweisen("Neu", ziele)["ergebnisse"]
        self.assertEqual([(x["team"], x["ok"], x.get("unerwartet")) for x in e], [(2, False, True), (3, True, None)])
        self.assertNotIn("UNIQUE", e[0]["fehler"])                       # Details nur im Log
        self.assertIn("UNIQUE constraint failed", "\n".join(logs.output))

    def test_zusatz_echte_threads(self):
        # Zusatznachweis mit echter Gleichzeitigkeit (der Nachweis selbst sind die deterministischen Tests oben)
        for runde in range(12):
            name = f"P{runde}"
            self.neue_vorlage(name, praefix="P")
            ergebnisse = {}
            ziel = {"team": 5, "erwartete_version": self.v.teams_uebersicht()[4]["mapping"]["version"]
                    if self.v.teams_uebersicht()[4]["mapping"] else 0,
                    "erwartete_vorlagenversion": 1, "ersetzen": True, "unterschiede_verwerfen": True}
            t1 = threading.Thread(target=lambda: ergebnisse.update(z=self.v.vorlage_zuweisen(name, [ziel])))
            t2 = threading.Thread(target=lambda: ergebnisse.update(l=self._loeschen(name)))
            t1.start(), t2.start(), t1.join(), t2.join()
            zuweisen = ergebnisse["z"]["ergebnisse"][0]
            self.assertNotIn("unerwartet", zuweisen, zuweisen)              # nie roher IntegrityError/TypeError
            self.assertEqual([zuweisen["ok"], ergebnisse["l"]].count(True), 1, (zuweisen, ergebnisse["l"]))
            herkunft = self.v.teams_uebersicht()[4]["mapping"]
            if herkunft:
                self.assertIsNotNone(herkunft["herkunft"])                  # nie ohne Vorlagenbezug

    def _loeschen(self, name):
        try:
            self.v.vorlage_loeschen(name, 1)
            return True
        except DatenbankFehler:
            return False


# ------------------------------------------------------------------
# T11–T16 – Import, Export, Grenzen, Rollback
# ------------------------------------------------------------------

class TestT11VorlageJson(Basis):
    def test_export_und_import(self):
        self.v.vorlage_speichern(vorlage(n=3), "Beschreibung bleibt", 0)
        daten, dateiname = self.v.export_daten_vorlage("Licht")
        self.assertEqual((daten["herkunft"], dateiname), ({"version": 1, "vorlage": None, "vorlage_version": None},
                                                          "vorlage_Licht_v1.json"))
        pfad = self.ordner / dateiname
        self.assertEqual(self.v.export_vorlage("Licht", pfad), {"pfad": str(pfad)})
        vorschau = self.v.import_lesen(pfad, "vorlage")
        self.assertEqual((vorschau["bestehend"]["version"], vorschau["bestaetigungen"], vorschau["anzahl"]),
                         (1, ["ersetzen"], 3))
        self.assertTrue(vorschau["unterschiede"]["inhalt_gleich"])
        # als Ersatz: erst ohne Bestätigung, dann mit
        with self.assertRaises(BestaetigungErforderlich):
            self.v.import_uebernehmen("vorlage", vorschau["daten"], erwartete_version=1)
        with self.assertRaises(BestaetigungErforderlich):           # Version 0 bei bestehender Vorlage
            self.v.import_uebernehmen("vorlage", vorschau["daten"], erwartete_version=0)
        e = self.v.import_uebernehmen("vorlage", vorschau["daten"], erwartete_version=1, ersetzen=True)
        self.assertEqual(e["version"], 2)
        geladen = self.v.vorlage_laden("Licht")
        self.assertEqual((geladen["beschreibung"], geladen["zuordnungen"]), ("Beschreibung bleibt", zuordnungen(3)))
        # als neue Vorlage
        self.v.vorlage_loeschen("Licht", 2)
        vorschau = self.v.import_lesen(pfad, "vorlage")
        self.assertIsNone(vorschau["bestehend"])
        self.assertEqual(self.v.import_uebernehmen("vorlage", vorschau["daten"])["version"], 1)
        self.assertEqual(self.v.vorlage_laden("Licht")["zuordnungen"], zuordnungen(3))

    def test_andere_schreibweise_abgelehnt(self):
        self.neue_vorlage("licht")
        pfad = self.datei("v.json", ie.exportiere(mapping_modul.konfiguration_aus_dict(vorlage())))
        vorschau = self.v.import_lesen(pfad, "vorlage")
        self.assertEqual(vorschau["namenskonflikt"], "licht")
        with self.assertRaises(DatenbankFehler):
            self.v.import_uebernehmen("vorlage", vorschau["daten"])

    def test_falsche_art(self):
        self.neue_vorlage()
        pfad = self.ordner / "v.json"
        self.v.export_vorlage("Licht", pfad)
        with self.assertRaises(ValidierungsFehler) as cm:
            self.v.import_lesen(pfad, "team", 1)
        self.assertIn("enthält eine Vorlage", " ".join(cm.exception.fehler))


class TestT12TeamJson(Basis):
    def setUp(self):
        super().setUp()
        self.neue_vorlage()
        self.zuweisen("Licht", 3)

    def test_export_mit_herkunft_und_bridge(self):
        daten, dateiname = self.v.export_daten_team(3)
        self.assertEqual((daten["herkunft"], dateiname),
                         ({"version": 1, "vorlage": "Licht", "vorlage_version": 1}, "team03_Licht_v1.json"))
        pfad = self.ordner / dateiname
        self.v.export_team(3, pfad)
        roh = json.loads(pfad.read_text(encoding="utf-8"))
        self.assertEqual(ie.importiere(roh, 3).team, 3)                  # Bridge-Seite (AP3-Signatur)
        with self.assertRaises(ValidierungsFehler):
            ie.importiere(roh, 4)

    def test_import_in_anderes_team_ohne_vorlagenbezug(self):
        pfad = self.ordner / "t3.json"
        self.v.export_team(3, pfad)
        self.v.team_mapping_speichern(4, team_daten(4), 0)
        team3 = self.team(3)
        vorschau = self.v.import_lesen(pfad, "team", 4)
        self.assertEqual((vorschau["anderes_team"], vorschau["bestaetigungen"]),
                         (True, ["anderes_team", "ersetzen", "unterschiede_verwerfen"]))
        vorher = self.schnappschuss()
        for kwargs, grund in (({}, "anderes_team"), ({"anderes_team_bestaetigt": True}, "ersetzen"),
                              ({"anderes_team_bestaetigt": True, "ersetzen": True}, "unterschiede_verwerfen")):
            with self.subTest(grund=grund):
                with self.assertRaises(BestaetigungErforderlich) as cm:
                    self.v.import_uebernehmen("team", vorschau["daten"], 4, 1, **kwargs)
                self.assertEqual(cm.exception.grund, grund)
                self.assertEqual(self.schnappschuss(), vorher)
        e = self.v.import_uebernehmen("team", vorschau["daten"], 4, 1, True, True, True)
        self.assertEqual((e["version"], e["status"]["status"]), (2, "ohne_vorlage"))
        t4 = self.team(4)
        self.assertEqual((t4["herkunft"], t4["zuordnungen"], t4["status"]["status"]),
                         (None, zuordnungen(2), "ohne_vorlage"))
        self.assertEqual(self.team(3), team3)                            # nur das Zielteam geändert

    def test_import_ersetzt_kopie_mit_vorlagenbezug_atomar(self):
        # F1: Teamkopie mit Vorlagenbezug wird ersetzt → Bezug entfernt (eine Transaktion)
        pfad = self.datei("t3.json", ie.exportiere(mapping_modul.konfiguration_aus_dict(team_daten(3))))
        vorschau = self.v.import_lesen(pfad, "team", 3)
        self.assertFalse(vorschau["anderes_team"])
        e = self.v.import_uebernehmen("team", vorschau["daten"], 3, 1, ersetzen=True, unterschiede_verwerfen=True)
        self.assertEqual(e["version"], 2)
        self.assertIsNone(self.team(3)["herkunft"])
        self.assertEqual(self.v.vorlagen_liste()[0]["teams"], [])
        self.v.vorlage_loeschen("Licht", 1)                              # Vorlage nicht mehr verwendet (R3)


class TestT13T14T15UngueltigeDaten(Basis):
    def setUp(self):
        super().setUp()
        self.neue_vorlage()
        self.zuweisen("Licht", 1)
        self.vorher = self.schnappschuss()

    def unveraendert(self):
        self.assertEqual(self.schnappschuss(), self.vorher)

    def test_t13_ungueltige_dateien(self):
        faelle = [("kaputt.json", "{ kein json", KonfigurationsFehler, "kein gültiges JSON"),
                  ("leer.json", "", KonfigurationsFehler, "kein gültiges JSON"),
                  ("liste.json", "[1, 2]", ValidierungsFehler, "kein JSON-Objekt")]
        for name, inhalt, art, teil in faelle:
            with self.subTest(datei=name):
                with self.assertRaises(art) as cm:
                    self.v.import_lesen(self.datei(name, inhalt), "vorlage")
                self.assertIn(teil, str(cm.exception))
        latin = self.ordner / "latin.json"
        latin.write_bytes('{"name": "K\xfcche"}'.encode("latin-1"))
        with self.assertRaises(KonfigurationsFehler):
            self.v.import_lesen(latin, "vorlage")
        with self.assertRaises(KonfigurationsFehler):
            self.v.import_lesen(self.ordner / "fehlt.json", "team", 1)
        self.unveraendert()

    def test_t14_formatversion(self):
        gut = ie.exportiere(mapping_modul.konfiguration_aus_dict(vorlage()))
        for version in (0, 2, "1", None):
            with self.subTest(version=version):
                d = dict(gut, format_version=version) if version is not None else \
                    {k: v for k, v in gut.items() if k != "format_version"}
                with self.assertRaises(ValidierungsFehler) as cm:
                    self.v.import_lesen(self.datei("v.json", d), "vorlage")
                self.assertIn("Formatversion", " ".join(cm.exception.fehler))
                with self.assertRaises(ValidierungsFehler):
                    self.v.import_uebernehmen("vorlage", d)
        self.unveraendert()

    def test_t15_ungueltige_mappings(self):
        z = zuordnungen(4)
        z[0]["gruppenadresse"] = "1/9/1"
        z[1]["dpt"] = "9.001"
        z[2]["bezeichnung"] = "Licht 1"                  # doppelt
        z[3]["richtung"] = "hin_und_zurueck"             # ungültige Richtung (AP7.1 C1: statt 0/0/5)
        daten = {"name": "Kaputt", "zuordnungen": z}
        p = self.v.pruefen(daten)
        self.assertFalse(p["gueltig"])
        self.assertGreaterEqual(len(p["fehlerliste"]), 4)
        for aktion in (lambda: self.v.vorlage_speichern(daten, None, 0),
                       lambda: self.v.team_mapping_speichern(2, daten, 0),
                       lambda: self.v.import_uebernehmen("vorlage", ie.exportiere(
                           mapping_modul.konfiguration_aus_dict(vorlage())) | {"zuordnungen": z})):
            with self.assertRaises(ValidierungsFehler) as cm:
                aktion()
            self.assertGreaterEqual(len(cm.exception.fehler), 4)
        self.assertEqual(self.v.pruefen(vorlage()), {"gueltig": True, "fehlerliste": [], "anzahl": 2})
        with self.assertRaises(ValidierungsFehler):
            self.v.team_mapping_speichern(2, team_daten(3), 0)          # Teamnummer passt nicht
        self.unveraendert()


class TestGrenzen500Und1MB(Basis):
    def test_speichern_500_501(self):
        self.assertEqual(self.v.vorlage_speichern(vorlage("Gross", 500), None, 0)["version"], 1)
        with self.assertRaises(ValidierungsFehler) as cm:
            self.v.vorlage_speichern(vorlage("Zu gross", 501), None, 0)
        self.assertEqual(cm.exception.fehler, ["Zu viele Zuordnungen (501, höchstens 500)."])
        with self.assertRaises(ValidierungsFehler):
            self.v.team_mapping_speichern(1, team_daten(1, n=501), 0)
        self.assertEqual(self.v.pruefen(vorlage("X", 501))["fehlerliste"], ["Zu viele Zuordnungen (501, höchstens 500)."])

    def test_zurueckgesendete_vorschau_daten(self):
        pfad = self.datei("500.json", ie.exportiere(mapping_modul.konfiguration_aus_dict(vorlage("Gross", 500))))
        vorschau = self.v.import_lesen(pfad, "vorlage")
        self.assertEqual(vorschau["anzahl"], 500)
        daten = json.loads(json.dumps(vorschau["daten"]))
        daten["zuordnungen"].append(dict(daten["zuordnungen"][0], bezeichnung="Nr. 501", topic="X/501",
                                         gruppenadresse="3/0/1"))
        with self.assertRaises(ValidierungsFehler) as cm:
            self.v.import_uebernehmen("vorlage", daten)
        self.assertEqual(cm.exception.fehler, ["Zu viele Zuordnungen (501, höchstens 500)."])
        self.assertEqual(self.v.vorlagen_liste(), [])
        self.assertEqual(self.v.import_uebernehmen("vorlage", vorschau["daten"])["version"], 1)

    def test_datei_grenzen(self):
        d = ie.exportiere(mapping_modul.konfiguration_aus_dict(vorlage("Gross", 501)))
        with self.assertRaises(ValidierungsFehler):
            self.v.import_lesen(self.datei("501.json", d), "vorlage")
        text = json.dumps(ie.exportiere(mapping_modul.konfiguration_aus_dict(vorlage())))
        gross = self.datei("gross.json", text + " " * (ie.MAX_DATEI_BYTES + 1 - len(text.encode("utf-8"))))
        with self.assertRaises(KonfigurationsFehler) as cm:
            self.v.import_lesen(gross, "vorlage")
        self.assertIn("zu gross", str(cm.exception))
        self.assertEqual(self.v.vorlagen_liste(), [])


class TestT16Rollback(Basis):
    def setUp(self):
        super().setUp()
        self.neue_vorlage()
        self.zuweisen("Licht", 1)
        self.v.team_mapping_speichern(2, team_daten(2), 0)

    def fehlerhaft(self):
        original = Datenbank._eintraege_schreiben

        def schreiben(con, *args):
            original(con, *args[:3], args[3][:1])            # erste Zeile schreiben, dann Abbruch
            raise sqlite3.OperationalError("Datenträger voll")
        return mock.patch.object(Datenbank, "_eintraege_schreiben", staticmethod(schreiben))

    def test_rollback_aller_schreibwege(self):
        self.v.vorlage_speichern(vorlage(n=3), None, 1)
        vorher = self.schnappschuss()
        roh = ie.exportiere(mapping_modul.konfiguration_aus_dict(team_daten(1, n=3)))
        faelle = [
            ("Vorlage speichern", lambda: self.v.vorlage_speichern(vorlage(n=4), None, 2)),
            ("Teamkopie speichern", lambda: self.v.team_mapping_speichern(1, dict(vorlage(n=3), team=1), 1)),
            ("Zuweisen", lambda: self.zuweisen("Licht", 1, True, True)),
            ("Import Teamkopie (F1)", lambda: self.v.import_uebernehmen("team", roh, 1, 1, True, True)),
            ("Import Vorlage", lambda: self.v.import_uebernehmen(
                "vorlage", ie.exportiere(mapping_modul.konfiguration_aus_dict(vorlage(n=4))), None, 2, True)),
        ]
        for name, aktion in faelle:
            with self.subTest(fall=name):
                with self.fehlerhaft(), self.assertRaises(sqlite3.OperationalError):
                    aktion()
                self.assertEqual(self.schnappschuss(), vorher)
        self.assertEqual(self.team(1)["herkunft"], {"vorlage": "Licht", "vorlage_version": 1})

    def test_export_fehler_bestehende_datei_bleibt(self):
        pfad = self.ordner / "export.json"
        self.v.export_vorlage("Licht", pfad)
        inhalt = pfad.read_bytes()
        self.v.vorlage_speichern(vorlage(n=3), None, 1)
        os.chmod(pfad, stat.S_IREAD)                         # Ziel schreibgeschützt → os.replace scheitert
        with self.assertRaises(KonfigurationsFehler):
            self.v.export_vorlage("Licht", pfad)
        self.assertEqual(pfad.read_bytes(), inhalt)
        self.assertEqual([p.name for p in self.ordner.iterdir() if p.suffix == ".tmp"], [])
        with self.assertRaises(EingabeFehler):
            self.v.export_vorlage("Licht", "")


# ------------------------------------------------------------------
# T17 – Teamtrennung bei parallelen Zugriffen
# ------------------------------------------------------------------

class TestT17Teamtrennung(Basis):
    def test_zehn_teams_parallel(self):
        fehler = []

        def arbeit(team):
            try:
                for i in range(20):
                    self.v.team_mapping_speichern(team, team_daten(team, f"T{team}", 1 + i % 3, f"T{team}"), i)
            except Exception as e:
                fehler.append(f"Team {team}: {e!r}")
        threads = [threading.Thread(target=arbeit, args=(t,)) for t in range(1, 11)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(fehler, [])
        for team in range(1, 11):
            t = self.team(team)
            self.assertEqual((t["name"], t["version"]), (f"T{team}", 20))
            self.assertTrue(all(z["bezeichnung"].startswith(f"T{team} ") for z in t["zuordnungen"]))

    def test_paralleles_zuweisen_verschiedene_teams(self):
        self.neue_vorlage()
        ergebnisse, fehler = {}, []

        def arbeit(team):
            try:
                ergebnisse[team] = self.zuweisen("Licht", team)
            except Exception as e:
                fehler.append(repr(e))
        threads = [threading.Thread(target=arbeit, args=(t,)) for t in range(1, 11)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(fehler, [])
        self.assertEqual(sorted(ergebnisse), list(range(1, 11)))
        self.assertEqual(self.v.vorlagen_liste()[0]["teams"], list(range(1, 11)))


# ------------------------------------------------------------------
# Abschlusskorrekturen Etappe 3: Änderungszeitpunkt, Beschreibung, Fehlerarten
# ------------------------------------------------------------------

class TestAenderungszeitpunkt(Basis):
    """Konzept 5.2: «geaendert» je Teamkopie in teams_uebersicht() und team_mapping_laden()."""

    def setUp(self):
        super().setUp()
        zeiten = iter(f"2026-11-21T10:00:{i:02d}.000+00:00" for i in range(60))   # deterministisch
        patch = mock.patch("common.datenbank.jetzt", lambda: next(zeiten))
        patch.start()
        self.addCleanup(patch.stop)

    def uebersicht(self, team):
        return self.v.teams_uebersicht()[team - 1]

    def test_ohne_mapping(self):
        self.assertIsNone(self.uebersicht(1)["mapping"])

    def test_mit_mapping_und_nach_speicherungen(self):
        self.v.team_mapping_speichern(1, team_daten(1), 0)
        self.assertEqual(self.uebersicht(1)["mapping"]["geaendert"], "2026-11-21T10:00:00.000+00:00")
        self.assertEqual(self.team(1)["geaendert"], "2026-11-21T10:00:00.000+00:00")
        self.v.team_mapping_speichern(1, team_daten(1, n=3), 1)
        self.assertEqual(self.uebersicht(1)["mapping"]["geaendert"], "2026-11-21T10:00:01.000+00:00")
        self.v.team_mapping_speichern(1, team_daten(1, n=1), 2)
        m = self.uebersicht(1)["mapping"]
        self.assertEqual((m["version"], m["geaendert"]), (3, "2026-11-21T10:00:02.000+00:00"))
        self.assertEqual(set(m), {"name", "version", "geaendert", "anzahl", "herkunft"})

    def test_zuweisen_und_import_setzen_zeitpunkt(self):
        self.neue_vorlage()                                              # verbraucht 10:00:00
        self.zuweisen("Licht", 2)
        self.assertEqual(self.uebersicht(2)["mapping"]["geaendert"], "2026-11-21T10:00:01.000+00:00")
        roh = ie.exportiere(mapping_modul.konfiguration_aus_dict(team_daten(2)))
        self.v.import_uebernehmen("team", roh, 2, 1, True, True)
        self.assertEqual(self.uebersicht(2)["mapping"]["geaendert"], "2026-11-21T10:00:02.000+00:00")

    def test_unabhaengig_zwischen_teams(self):
        self.v.team_mapping_speichern(1, team_daten(1), 0)
        vorher = self.uebersicht(1)
        self.v.team_mapping_speichern(2, team_daten(2), 0)
        self.v.team_mapping_speichern(2, team_daten(2, n=3), 1)
        self.assertEqual(self.uebersicht(1), vorher)
        self.assertEqual(self.uebersicht(2)["mapping"]["geaendert"], "2026-11-21T10:00:02.000+00:00")
        self.assertIsNone(self.uebersicht(3)["mapping"])

    def test_gleichzeitige_aenderung_wird_neu_gelesen(self):
        self.v.team_mapping_speichern(1, team_daten(1), 0)
        original = Datenbank.team_mapping_stand
        aufrufe = []

        def stand(db, team):
            if not aufrufe:                                              # erster Aufruf: Version passt nicht
                aufrufe.append(1)
                return {"version": 99, "geaendert": "falsch"}
            return original(db, team)
        with mock.patch.object(Datenbank, "team_mapping_stand", stand):
            self.assertEqual(self.team(1)["geaendert"], "2026-11-21T10:00:00.000+00:00")
        with mock.patch.object(Datenbank, "team_mapping_stand", lambda db, team: {"version": 99, "geaendert": "x"}):
            with self.assertRaises(DatenbankFehler) as cm:
                self.team(1)
        self.assertIn("wird gerade geändert", str(cm.exception))


class TestBeschreibung1000(Basis):
    def test_genau_1000_zulaessig(self):
        self.v.vorlage_speichern(vorlage(), "x" * 1000, 0)
        self.assertEqual(len(self.v.vorlage_laden("Licht")["beschreibung"]), 1000)

    def test_1001_abgelehnt_bestehende_vorlage_unveraendert(self):
        self.v.vorlage_speichern(vorlage(), "alt", 0)
        vorher = self.schnappschuss()
        with self.assertRaises(EingabeFehler) as cm:
            self.v.vorlage_speichern(vorlage(n=3), "x" * 1001, 1)
        self.assertEqual(str(cm.exception), "Beschreibung ist zu lang (1001 Zeichen, höchstens 1000) – nichts gespeichert.")
        with self.assertRaises(EingabeFehler):
            self.v.vorlage_speichern(vorlage("Neu"), "x" * 1001, 0)
        with self.assertRaises(EingabeFehler) as cm:
            self.v.vorlage_speichern(vorlage(), 42, 1)
        self.assertIn("muss leer oder ein Text sein", str(cm.exception))
        self.assertEqual(self.schnappschuss(), vorher)


class TestMehrfachzuweisungFehlerarten(Basis):
    """Erwartbare Fehler bleiben fachlich erkennbar; «unerwartet» nur bei tatsächlich unerwarteten Fehlern."""

    def test_erwartbare_fehler_ohne_unerwartet_und_ohne_fehlerprotokoll(self):
        self.neue_vorlage()
        self.v.team_mapping_speichern(2, team_daten(2), 0)
        self.v.team_mapping_speichern(3, team_daten(3), 0)
        ziel = lambda team, **k: {"team": team, "erwartete_version": 0, "erwartete_vorlagenversion": 1,
                                  "ersetzen": False, "unterschiede_verwerfen": False, **k}
        ziele = [ziel(1),                                                  # ok
                 ziel(2, erwartete_version=1),                             # Bestätigung «ersetzen» fehlt
                 ziel(3, erwartete_version=5, ersetzen=True),              # Versionskonflikt
                 ziel(4, erwartete_vorlagenversion=7),                     # F3: Vorlage seit Vorschau geändert
                 ziel(5, erwartete_version=1, ersetzen=True, unterschiede_verwerfen=True)]   # kein Mapping mehr
        with self.assertNoLogs("dozent.mappings", "ERROR"):
            e = self.v.vorlage_zuweisen("Licht", ziele)["ergebnisse"]
        self.assertEqual([x["ok"] for x in e], [True, False, False, False, False])
        self.assertTrue(all("unerwartet" not in x for x in e), e)
        self.assertEqual(e[1]["grund"], "ersetzen")
        self.assertIn("inzwischen geändert (Version 1, erwartet 5)", e[2]["fehler"])
        self.assertIn("seit der Vorschau geändert", e[3]["fehler"])
        self.assertIn("Team 5 hat kein Mapping mehr", e[4]["fehler"])

    def test_vorlage_geloescht_ist_erwartbar(self):
        self.neue_vorlage()
        original = mapping_modul.kopie_fuer_team

        def dazwischen(v, t):
            self.db.vorlage_loeschen("Licht", 1)
            return original(v, t)
        ziele = [{"team": t, "erwartete_version": 0, "erwartete_vorlagenversion": 1, "ersetzen": False,
                  "unterschiede_verwerfen": False} for t in (1, 2)]
        with mock.patch.object(mapping_modul, "kopie_fuer_team", dazwischen), \
                self.assertNoLogs("dozent.mappings", "ERROR"):
            e = self.v.vorlage_zuweisen("Licht", ziele)["ergebnisse"]
        self.assertEqual(e[0], {"team": 1, "ok": False, "fehler": VorlageGeloescht.TEXT})
        self.assertEqual((e[1]["ok"], "unerwartet" in e[1]), (False, False))   # Vorlage existiert nicht mehr
        self.assertIn("existiert nicht", e[1]["fehler"])


# ------------------------------------------------------------------
# Hilfsfunktionen und Eingaben
# ------------------------------------------------------------------

class TestHilfen(Basis):
    def test_export_dateiname(self):
        self.assertEqual(m.export_dateiname("vorlage", "Licht EG / Büro:1", 4), "vorlage_Licht_EG_Büro_1_v4.json")
        self.assertEqual(m.export_dateiname("team", "Licht", 2, 7), "team07_Licht_v2.json")
        self.assertEqual(m.export_dateiname("vorlage", "///", 1), "vorlage_mapping_v1.json")

    def test_teamnummern(self):
        for team in (0, 11, "1", True, None):
            with self.subTest(team=team):
                with self.assertRaises(TopicFehler):
                    self.v.team_mapping_laden(team)
                with self.assertRaises(TopicFehler):
                    self.v.team_mapping_speichern(team, team_daten(1), 0)

    def test_kein_mapping(self):
        with self.assertRaises(DatenbankFehler) as cm:
            self.v.team_mapping_laden(6)
        self.assertIn("noch kein Mapping", str(cm.exception))
        with self.assertRaises(DatenbankFehler):
            self.v.vergleich(6)
        with self.assertRaises(DatenbankFehler):
            self.v.vorlage_uebernehmen(6, 1, 1, True, True)

    def test_import_eingaben(self):
        with self.assertRaises(EingabeFehler):
            self.v.import_lesen(self.ordner / "x.json", "irgendwas")
        with self.assertRaises(EingabeFehler):
            self.v.import_lesen(self.ordner / "x.json", "vorlage", 3)
        with self.assertRaises(TopicFehler):
            self.v.import_lesen(self.ordner / "x.json", "team")
        for kwargs in ({"ersetzen": 1}, {"unterschiede_verwerfen": "ja"}, {"anderes_team_bestaetigt": None},
                       {"erwartete_version": True}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(EingabeFehler):
                    self.v.import_uebernehmen("vorlage", {}, **kwargs)


# ======================================================================
# AP7.1 C2: Nachweise A3–A6 in der Mapping-Verwaltung (AP7.0c, 3.5, 3.6)
# ======================================================================

F3_TOPIC = "Licht/Buero/EIN_AUS"


def f3_zuordnung(vorgabe, extra):
    z = {"topic": F3_TOPIC, "dpt": "1.001", "uebersetzung": None, "aktiv": True, **vorgabe}
    z.update(extra)
    return z


def schalten(**k):
    return f3_zuordnung({"bezeichnung": "Büro schalten", "richtung": "mqtt_zu_knx", "gruppenadresse": "1/0/1"}, k)


def status_z(**k):
    return f3_zuordnung({"bezeichnung": "Büro Status", "richtung": "knx_zu_mqtt", "gruppenadresse": "1/1/1"}, k)


def bidi(**k):
    return f3_zuordnung({"bezeichnung": "Büro bidirektional", "richtung": "bidirektional", "gruppenadresse": "1/0/2"}, k)


def f3_daten(name="F3", team=None):
    d = {"name": name, "zuordnungen": [schalten(), status_z(), {
        "bezeichnung": "Flur", "topic": "Licht/Flur", "gruppenadresse": "1/0/5", "dpt": "1.001",
        "richtung": "bidirektional", "uebersetzung": None, "aktiv": True}]}
    if team is not None:
        d["team"] = team
    return d


# A4: die sieben ungültigen F3-Fälle (AP7.0c, 3.5) mit erwartetem Teil der Fehlermeldung
A4_FAELLE = [
    ("verschiedener DPT", [schalten(), status_z(dpt="5.001")], "müssen denselben DPT haben"),
    ("zwei sendende", [schalten(), schalten(bezeichnung="Büro schalten 2", gruppenadresse="1/0/3")],
     "hat bereits eine sendende Zuordnung (Nr. 1)"),
    ("zwei meldende", [status_z(), status_z(bezeichnung="Büro Status 2", gruppenadresse="1/1/2")],
     "hat bereits eine meldende Zuordnung (Nr. 1)"),
    ("bidirektional + mqtt_zu_knx", [bidi(), schalten()], "bidirektionale Zuordnung belegt ihr Topic allein"),
    ("bidirektional + knx_zu_mqtt", [bidi(), status_z()], "bidirektionale Zuordnung belegt ihr Topic allein"),
    ("drei Zuordnungen auf einem Topic",
     [schalten(), status_z(), status_z(bezeichnung="Büro Status 2", gruppenadresse="1/1/2")],
     "hat bereits eine meldende Zuordnung (Nr. 2)"),
    ("E16-Verstoss in der meldenden Zuordnung", [schalten(), status_z(uebersetzung={"EIN": "ON", "AN": "ON"})],
     "Rückrichtung KNX→MQTT wäre nicht eindeutig"),
]


class TestA3F3PaarVerwaltung(Basis):
    """A3: F3-Paare lassen sich speichern, exportieren, importieren, zuweisen und als Teamkopie bearbeiten."""

    def test_a3_vollstaendiger_ablauf(self):
        self.assertEqual(self.v.pruefen(f3_daten()), {"gueltig": True, "fehlerliste": [], "anzahl": 3})
        self.assertEqual(self.v.vorlage_speichern(f3_daten(), "F3-Paar", 0)["version"], 1)
        self.assertEqual(self.v.vorlage_laden("F3")["zuordnungen"], f3_daten()["zuordnungen"])
        # Export und Import der Vorlage (Ersatz derselben Vorlage und als neue Vorlage)
        daten, _ = self.v.export_daten_vorlage("F3")
        vorschau = self.v.import_lesen(self.datei("f3.json", daten), "vorlage")
        self.assertEqual((vorschau["anzahl"], vorschau["unterschiede"]["inhalt_gleich"]), (3, True))
        self.assertEqual(self.v.import_uebernehmen("vorlage", vorschau["daten"], None, 1, ersetzen=True)["version"], 2)
        e = self.v.import_uebernehmen("vorlage", dict(daten, name="F3 Kopie"))
        self.assertEqual((e["name"], e["version"]), ("F3 Kopie", 1))
        self.assertEqual(self.v.vorlage_laden("F3 Kopie")["zuordnungen"], f3_daten()["zuordnungen"])
        # Zuweisen an ein Team, Teamkopie bearbeiten (nur Status-GA) und exportieren
        self.assertEqual(self.zuweisen("F3", 4)["version"], 1)
        kopie = self.team(4)
        self.assertEqual((kopie["zuordnungen"], kopie["status"]["status"]), (f3_daten()["zuordnungen"], "entspricht_vorlage"))
        kopie["zuordnungen"][1]["gruppenadresse"] = "1/1/9"
        self.assertEqual(self.v.team_mapping_speichern(4, {"name": "F3", "zuordnungen": kopie["zuordnungen"]}, 1)
                         ["version"], 2)
        team_daten_export, _ = self.v.export_daten_team(4)
        self.assertEqual(team_daten_export["zuordnungen"][1]["gruppenadresse"], "1/1/9")
        # Teamkopie als Datei in ein anderes Team importieren
        vorschau = self.v.import_lesen(self.datei("team4.json", team_daten_export), "team", 5)
        self.assertEqual(vorschau["bestaetigungen"], ["anderes_team"])
        e = self.v.import_uebernehmen("team", vorschau["daten"], 5, 0, anderes_team_bestaetigt=True)
        self.assertEqual((e["team"], e["version"]), (5, 1))
        self.assertEqual(self.team(5)["zuordnungen"], kopie["zuordnungen"])


class TestA4UngueltigeF3Paare(Basis):
    """A4: die sieben ungültigen Fälle werden beim Prüfen, Speichern und Import abgelehnt; nichts geändert."""

    def setUp(self):
        super().setUp()
        self.v.vorlage_speichern(f3_daten(), None, 0)
        self.zuweisen("F3", 2)
        self.vorher = self.schnappschuss()

    def test_a4_pruefen_speichern_import(self):
        export, _ = self.v.export_daten_vorlage("F3")
        export_team, _ = self.v.export_daten_team(2)
        for name, zuordnungen_fall, teil in A4_FAELLE:
            with self.subTest(fall=name):
                daten = {"name": "F3", "zuordnungen": zuordnungen_fall}
                p = self.v.pruefen(daten)
                self.assertFalse(p["gueltig"])
                self.assertIn(teil, " ".join(p["fehlerliste"]))
                for aktion in (lambda: self.v.vorlage_speichern(daten, None, 1),            # Speichern Vorlage
                               lambda: self.v.vorlage_speichern(dict(daten, name="Neu"), None, 0),
                               lambda: self.v.team_mapping_speichern(2, daten, 1),          # Speichern Teamkopie
                               lambda: self.v.import_lesen(self.datei("v.json", dict(export, zuordnungen=zuordnungen_fall)),
                                                           "vorlage"),                      # Import
                               lambda: self.v.import_uebernehmen("vorlage", dict(export, zuordnungen=zuordnungen_fall),
                                                                 None, 1, ersetzen=True),
                               lambda: self.v.import_uebernehmen("team", dict(export_team, zuordnungen=zuordnungen_fall),
                                                                 2, 1, ersetzen=True, unterschiede_verwerfen=True)):
                    with self.assertRaises(ValidierungsFehler) as cm:
                        aktion()
                    self.assertIn(teil, " ".join(cm.exception.fehler))
                self.assertEqual(self.schnappschuss(), self.vorher)


class TestA5VergleichMitF3Paar(Basis):
    """A5: Vergleich/Status mit F3-Paar; eine Änderung nur der Status-GA wird als Abweichung erkannt."""

    def setUp(self):
        super().setUp()
        self.v.vorlage_speichern(f3_daten(), None, 0)
        self.zuweisen("F3", 1)
        self.zuweisen("F3", 2)

    def test_a5_aktuell(self):
        v = self.v.vergleich(1)
        self.assertEqual(v["status"]["status"], "entspricht_vorlage")
        u = v["unterschiede"]
        self.assertEqual((u["inhalt_gleich"], u["geaendert"], u["gleich"], u["nur_bisher"], u["nur_neu"]),
                         (True, [], 3, [], []))

    def test_a5_nur_status_ga_in_der_teamkopie(self):
        kopie = self.team(1)["zuordnungen"]
        kopie[1]["gruppenadresse"] = "1/1/9"
        self.v.team_mapping_speichern(1, {"name": "F3", "zuordnungen": kopie}, 1)
        v = self.v.vergleich(1)
        self.assertEqual(v["status"]["status"], "eigene_aenderungen")
        self.assertEqual(v["unterschiede"]["geaendert"], [{"bezeichnung": "Büro Status", "felder": [
            {"feld": "gruppenadresse", "bisher": "1/1/9", "neu": "1/1/1"}]}])
        self.assertFalse(v["unterschiede"]["inhalt_gleich"])
        status = {t["team"]: t["status"]["status"] for t in self.v.teams_uebersicht()}
        self.assertEqual((status[1], status[2]), ("eigene_aenderungen", "entspricht_vorlage"))

    def test_a5_nur_status_ga_in_der_vorlage(self):
        daten = f3_daten()
        daten["zuordnungen"][1]["gruppenadresse"] = "1/1/8"
        self.v.vorlage_speichern(daten, None, 1)
        v = self.v.vergleich(2)
        self.assertEqual(v["status"]["status"], "neue_version")
        self.assertEqual(v["unterschiede"]["geaendert"], [{"bezeichnung": "Büro Status", "felder": [
            {"feld": "gruppenadresse", "bisher": "1/1/1", "neu": "1/1/8"}]}])


class TestA6UngueltigerImportMitF3(Basis):
    """A6: ein ungültiger Import (auch mit ungültigem F3-Paar) ersetzt nichts; Inhalt und Versionen unverändert."""

    def setUp(self):
        super().setUp()
        self.v.vorlage_speichern(f3_daten(), None, 0)
        self.zuweisen("F3", 3)
        self.v.team_mapping_speichern(6, f3_daten("Eigen", team=6), 0)
        self.vorher = self.schnappschuss()

    def test_a6_vorlagen_und_teamimport(self):
        export, _ = self.v.export_daten_vorlage("F3")
        export_team, _ = self.v.export_daten_team(3)
        versionen = ([(v["name"], v["version"]) for v in self.v.vorlagen_liste()],
                     {t: self.team(t)["version"] for t in (3, 6)})
        for name, zuordnungen_fall, _ in A4_FAELLE:
            with self.subTest(fall=name):
                vorlage_kaputt = dict(export, zuordnungen=zuordnungen_fall)
                team_kaputt = dict(export_team, zuordnungen=zuordnungen_fall)
                for aktion in (lambda: self.v.import_uebernehmen("vorlage", vorlage_kaputt, None, 1, ersetzen=True),
                               lambda: self.v.import_uebernehmen("vorlage", dict(vorlage_kaputt, name="Neu")),
                               lambda: self.v.import_uebernehmen("team", team_kaputt, 3, 1, ersetzen=True,
                                                                 unterschiede_verwerfen=True),
                               lambda: self.v.import_uebernehmen("team", team_kaputt, 6, 1, ersetzen=True,
                                                                 unterschiede_verwerfen=True,
                                                                 anderes_team_bestaetigt=True),
                               lambda: self.v.import_lesen(self.datei("t.json", team_kaputt), "team", 3)):
                    with self.assertRaises(ValidierungsFehler):
                        aktion()
                self.assertEqual(self.schnappschuss(), self.vorher)
        self.assertEqual(([(v["name"], v["version"]) for v in self.v.vorlagen_liste()],
                          {t: self.team(t)["version"] for t in (3, 6)}), versionen)


if __name__ == "__main__":
    unittest.main()

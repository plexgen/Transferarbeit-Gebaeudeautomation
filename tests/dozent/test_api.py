"""
AP6, Etappe 4: Python-API der Dozenten-Anwendung (src/dozent/api.py).

Testgruppen gemäss Auftrag: A E11-Format · B Sichtbarkeit/Sicherheit · C Eingabeprüfung ·
D Versionen/Bestätigungen · E Teamtrennung/Parallelität (T18) · F Import/Export mit Dialog-Ersatz ·
G Fehlerbehandlung (T20). Ohne Fenster, ohne MQTT, ohne KNX; eigene temporäre Datenbank pro Test.
"""

import inspect
import json
import os
import stat
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import _pfad
from common import dpt as dpt_modul
from common import import_export as ie
from common import mapping as mapping_modul
from common import topics
from dozent import api as api_modul
from dozent import mappings as m
from dozent.api import DozentenApi
from dozent.mappings import MappingVerwaltung

OEFFENTLICH_MAPPINGS = {
    "stammdaten", "vorlagen_liste", "vorlage_laden", "pruefen", "vorlage_speichern", "vorlage_loeschen",
    "teams_uebersicht", "team_mapping_laden", "team_mapping_speichern", "team_mapping_loeschen", "vergleich",
    "zuweisen_vorschau", "vorlage_zuweisen", "vorlage_uebernehmen", "auf_vorlage_zuruecksetzen",
    "export_vorlage", "export_team", "import_lesen", "import_uebernehmen",
}
# AP5.2: Teams, Broker und Simulatorsteuerung (Erfolgs- und Fehlerfälle in test_ap5_2_verwaltung.py)
OEFFENTLICH_SIMULATOREN = {
    "simulator_stammdaten", "simulator_einstellungen", "broker_speichern", "team_speichern", "simulatoren_status",
    "simulator_starten", "simulator_neu_starten", "simulator_stoppen", "simulatoren_alle_stoppen",
}
OEFFENTLICH_MONITOR = {"monitor_abrufen"}                                    # AP5.3: MQTT-Monitor (nur lesen)
OEFFENTLICH_ZUSTAENDE = {"zustaende_abrufen"}                                 # AP8: KNX-Aktorzustände (nur lesen)
OEFFENTLICH_STATUS = {"statusfenster_oeffnen"}                               # AP14: Statusfenster öffnen (Freigabe 31.12.2026)
OEFFENTLICH = (OEFFENTLICH_MAPPINGS | OEFFENTLICH_SIMULATOREN | OEFFENTLICH_MONITOR | OEFFENTLICH_ZUSTAENDE
               | OEFFENTLICH_STATUS)
GEHEIM = "GEHEIMER-INTERNER-TEXT-4711"


def zuordnungen(n=2, praefix="Licht", ga_haupt=1):
    return [{"bezeichnung": f"{praefix} {i}", "topic": f"{praefix}/Raum{i}",
             "gruppenadresse": f"{ga_haupt}/{i // 256}/{i % 256}", "dpt": "1.001", "richtung": "mqtt_zu_knx",
             "uebersetzung": None, "aktiv": True} for i in range(1, n + 1)]


def vorlage(name="Licht", n=2):
    return {"name": name, "zuordnungen": zuordnungen(n)}


def team_daten(team, n=2):
    return {"name": "Eigen", "team": team, "zuordnungen": zuordnungen(n, "Eigen", 2)}


class Dialog:
    """Ersatz für den nativen Dialog: liefert vorbereitete Antworten und protokolliert die Aufrufe."""

    def __init__(self):
        self.antworten = []
        self.aufrufe = []

    def __call__(self, art, dateiname):
        self.aufrufe.append((art, dateiname))
        antwort = self.antworten.pop(0) if self.antworten else None
        return antwort() if callable(antwort) else antwort


class Basis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap6_api_")
        self.ordner = Path(self._tmp.name)
        self.v, _ = MappingVerwaltung.oeffnen(self.ordner / "dozent.db")
        self.dialog = Dialog()
        self.api = DozentenApi(self.v, dateidialog=self.dialog)

    def tearDown(self):
        for datei in self.ordner.rglob("*"):
            try:
                os.chmod(datei, stat.S_IWRITE | stat.S_IREAD)
            except OSError:
                pass
        self._tmp.cleanup()      # schlägt unter Windows fehl, falls eine Verbindung offen geblieben wäre

    def e11(self, antwort):
        """Prüft das E11-Format exakt und gibt die Antwort zurück."""
        self.assertIsInstance(antwort, dict)
        self.assertEqual(set(antwort), {"ok", "daten", "fehler"}, antwort)
        self.assertIsInstance(antwort["ok"], bool)
        if antwort["ok"]:
            self.assertIsNone(antwort["fehler"])
        else:
            self.assertIsInstance(antwort["fehler"], str)
            self.assertTrue(antwort["fehler"].strip())
            self.assertIsInstance(antwort["daten"], dict)
            self.assertIn("art", antwort["daten"])
        json.dumps(antwort, ensure_ascii=False)
        return antwort

    def ok(self, antwort):
        self.e11(antwort)
        self.assertTrue(antwort["ok"], antwort)
        return antwort["daten"]

    def fehler(self, antwort, art):
        self.e11(antwort)
        self.assertFalse(antwort["ok"], antwort)
        self.assertEqual(antwort["daten"]["art"], art, antwort)
        return antwort

    def schnappschuss(self):
        with self.v.db.verbindung() as con:
            return {t: [tuple(r) for r in con.execute(f"SELECT * FROM {t} ORDER BY id")]
                    for t in ("teams", "mapping_vorlagen", "vorlage_eintraege", "team_mappings", "team_eintraege")}

    def vorlage_anlegen(self, name="Licht", n=2):
        return self.ok(self.api.vorlage_speichern(vorlage(name, n), None, 0))["version"]

    def zuweisen(self, name, team, ersetzen=False, verwerfen=False):
        vorschau = self.ok(self.api.zuweisen_vorschau(name, [team]))
        t = vorschau["teams"][0]
        ziel = {"team": team, "erwartete_version": t["erwartete_version"],
                "erwartete_vorlagenversion": vorschau["vorlagenversion"], "ersetzen": ersetzen,
                "unterschiede_verwerfen": verwerfen}
        return self.ok(self.api.vorlage_zuweisen(name, [ziel]))["ergebnisse"][0]


# ------------------------------------------------------------------
# A – E11-Format
# ------------------------------------------------------------------

class TestA_E11(Basis):
    def setUp(self):
        super().setUp()
        self.vorlage_anlegen()
        self.zuweisen("Licht", 1)
        self.export = self.ordner / "export.json"

    def faelle(self):
        """(Methode, Argumente für Erfolg, Argumente für einen erwartbaren Fehler, erwartete Fehlerart)."""
        ziel = {"team": 2, "erwartete_version": 0, "erwartete_vorlagenversion": 1, "ersetzen": False,
                "unterschiede_verwerfen": False}
        return [
            ("stammdaten", (), (1,), "eingabe"),
            ("vorlagen_liste", (), (1,), "eingabe"),
            ("vorlage_laden", ("Licht",), ("Gibt es nicht",), "datenbank"),
            ("pruefen", (vorlage(),), (vorlage(), 0), "eingabe"),
            ("vorlage_speichern", (vorlage("Neu"), None, 0), (vorlage("Licht"), None, 7), "versionskonflikt"),
            ("vorlage_loeschen", ("Neu", 1), ("Licht", 1), "datenbank"),               # verwendet von Team 1
            ("teams_uebersicht", (), (1,), "eingabe"),
            ("team_mapping_laden", (1,), (11,), "eingabe"),
            ("team_mapping_speichern", (3, team_daten(3), 0), (3, team_daten(3), 0), "versionskonflikt"),
            ("team_mapping_loeschen", (3, 1), (3, 1), "datenbank"),                     # danach kein Mapping
            ("vergleich", (1,), (4,), "datenbank"),
            ("zuweisen_vorschau", ("Licht", [2]), ("Licht", [2, 2]), "eingabe"),
            ("vorlage_zuweisen", ("Licht", [ziel]), ("Licht", []), "eingabe"),
            ("vorlage_uebernehmen", (1, 1, 1, True, False), (1, 7, 1, True, False), "versionskonflikt"),
            ("auf_vorlage_zuruecksetzen", (1, 2, 1, True, False), (5, 1, 1, True, True), "datenbank"),  # v2 nach Übernehmen
            ("export_vorlage", ("Licht",), ("Gibt es nicht",), "datenbank"),
            ("export_team", (1,), (6,), "datenbank"),
            ("import_lesen", ("vorlage",), ("irgendwas",), "eingabe"),
            ("import_uebernehmen", ("vorlage", ie.exportiere(mapping_modul.konfiguration_aus_dict(vorlage("Imp")))),
             ("vorlage", {"format": "x"}, None, 0), "validierung"),
        ]

    def test_jede_methode_erfolg_und_fehler(self):
        self.assertEqual({f[0] for f in self.faelle()}, OEFFENTLICH_MAPPINGS)
        for name, gut, schlecht, art in self.faelle():
            with self.subTest(methode=name):
                self.dialog.antworten = [str(self.export)]
                if name == "import_lesen":
                    self.export.write_text(json.dumps(ie.exportiere(mapping_modul.konfiguration_aus_dict(
                        vorlage("Imp")))), encoding="utf-8")
                if name == "import_uebernehmen":
                    gut = gut + (None, 0)
                self.ok(getattr(self.api, name)(*gut))
                self.fehler(getattr(self.api, name)(*schlecht), art)

    def test_erfolg_hat_fehler_null(self):
        a = self.api.vorlagen_liste()
        self.assertEqual((a["ok"], a["fehler"]), (True, None))
        self.assertEqual(a["daten"][0]["name"], "Licht")

    def test_unerwartet_ebenfalls_e11(self):
        # _keine_zusatzargumente wird von jeder öffentlichen Methode innerhalb der Fehlerhülle aufgerufen
        for name in OEFFENTLICH:
            with self.subTest(methode=name), mock.patch.object(
                    api_modul, "_keine_zusatzargumente", side_effect=RuntimeError(GEHEIM)), \
                    self.assertLogs("dozent.api", "ERROR"):
                antwort = getattr(self.api, name)()
            self.fehler(antwort, "unerwartet")
            self.assertNotIn(GEHEIM, json.dumps(antwort))


# ------------------------------------------------------------------
# B – Sichtbarkeit und Sicherheit
# ------------------------------------------------------------------

class TestB_Sichtbarkeit(Basis):
    def test_nur_vorgesehene_methoden_oeffentlich(self):
        oeffentlich = {n for n in dir(self.api) if not n.startswith("_")}
        self.assertEqual(oeffentlich, OEFFENTLICH)
        for n in oeffentlich:
            self.assertTrue(inspect.ismethod(getattr(self.api, n)), n)

    def test_alle_attribute_privat(self):
        self.api._fenster_setzen(object())
        self.assertTrue(all(n.startswith("_") for n in vars(self.api)), vars(self.api))
        self.assertTrue(all(n.startswith("_") or inspect.isfunction(w) for n, w in vars(DozentenApi).items()))

    def test_pywebview_freigaberegel_erreicht_keine_internen_objekte(self):
        # Nachbildung von webview.util.get_functions (6.2.1): rekursiv über dir(), «_» übersprungen,
        # Objekte mit __module__ werden durchlaufen. Es dürfen nur die API-Methoden herauskommen.
        gesehen, funktionen = set(), set()

        def durchlaufen(obj, basis=""):
            if id(obj) in gesehen:
                return
            gesehen.add(id(obj))
            for name in dir(obj):
                if name.startswith("_"):
                    continue
                wert = getattr(obj, name)
                voll = f"{basis}.{name}" if basis else name
                if inspect.ismethod(wert) or inspect.isfunction(wert):
                    funktionen.add(voll)
                elif inspect.isclass(wert) or (not callable(wert) and hasattr(wert, "__module__")):
                    durchlaufen(wert, voll)
        self.api._fenster_setzen(mock.Mock())
        durchlaufen(self.api)
        self.assertEqual(funktionen, OEFFENTLICH)

    def test_keine_methode_nimmt_einen_pfad(self):
        for name in OEFFENTLICH:
            parameter = list(inspect.signature(getattr(DozentenApi, name)).parameters)
            self.assertFalse([p for p in parameter if "pfad" in p.lower() or "path" in p.lower()
                              or "datei" in p.lower()], (name, parameter))

    def test_fehlende_und_ueberzaehlige_argumente(self):
        for name in OEFFENTLICH_MAPPINGS - {"stammdaten", "vorlagen_liste", "teams_uebersicht", "pruefen"}:
            with self.subTest(methode=name):
                vorher = self.schnappschuss()
                self.fehler(getattr(self.api, name)(), "eingabe")
                self.assertEqual(self.schnappschuss(), vorher)
        p = self.ok(self.api.pruefen())                      # Prüfen scheitert nie, meldet aber «ungültig»
        self.assertEqual((p["gueltig"], p["fehlerliste"]), (False, ["Mapping-Daten müssen ein Objekt sein."]))
        anzahl = {n: len(inspect.signature(getattr(DozentenApi, n)).parameters) for n in OEFFENTLICH}
        for name in OEFFENTLICH:
            with self.subTest(zuviel=name):
                argumente = [None] * (anzahl[name] - 1) + ["zu viel"]       # -1: *zuviel selbst
                self.fehler(getattr(self.api, name)(*argumente), "eingabe")
        self.assertEqual(self.dialog.aufrufe, [])                            # kein Dialog bei Formfehlern

    def test_stammdaten_aus_common(self):
        s = self.ok(self.api.stammdaten())
        self.assertEqual([r["wert"] for r in s["richtungen"]], list(mapping_modul.RICHTUNGEN))
        self.assertEqual([r["text"] for r in s["richtungen"]], [mapping_modul.RICHTUNG_TEXT[r] for r in mapping_modul.RICHTUNGEN])
        self.assertEqual([d["wert"] for d in s["dpt"]], list(dpt_modul.UNTERSTUETZTE_DPT))
        self.assertEqual(s["dpt"][0]["name"], dpt_modul.DPT_INFO["1.001"].name)
        self.assertEqual((s["max_name"], s["max_bezeichnung"], s["max_beschreibung"], s["max_zuordnungen"],
                          s["max_importdatei_bytes"], s["teams"]),
                         (mapping_modul.MAX_NAME, mapping_modul.MAX_BEZEICHNUNG, 1000, 500, 1024 * 1024,
                          list(range(topics.MIN_TEAM, topics.MAX_TEAM + 1))))
        self.assertEqual(s["status"], list(m.STATUS_TEXT))


# ------------------------------------------------------------------
# C – Eingabeprüfung
# ------------------------------------------------------------------

class TestC_Eingaben(Basis):
    def setUp(self):
        super().setUp()
        self.vorlage_anlegen()
        self.zuweisen("Licht", 1)
        self.vorher = self.schnappschuss()

    def tearDown(self):
        self.assertEqual(self.schnappschuss(), self.vorher)          # keine Datenänderung bei Fehlern
        super().tearDown()

    def test_teamnummern(self):
        for team in (0, 11, -1, "1", True, None, 1.0, [1]):
            with self.subTest(team=team):
                self.fehler(self.api.team_mapping_laden(team), "eingabe")
                self.fehler(self.api.team_mapping_speichern(team, team_daten(1), 0), "eingabe")
                self.fehler(self.api.vergleich(team), "eingabe")

    def test_versionen(self):
        for version in (True, False, None, "1", 1.5, -1, [1]):
            with self.subTest(version=version):
                self.fehler(self.api.vorlage_speichern(vorlage(n=3), None, version), "eingabe")
                self.fehler(self.api.vorlage_loeschen("Licht", version), "eingabe")
                self.fehler(self.api.team_mapping_speichern(1, dict(vorlage(), team=1), version), "eingabe")
                self.fehler(self.api.team_mapping_loeschen(1, version), "eingabe")
                self.fehler(self.api.vorlage_uebernehmen(1, version, 1, True, True), "eingabe")
                self.fehler(self.api.vorlage_uebernehmen(1, 1, version, True, True), "eingabe")
        self.fehler(self.api.vorlage_loeschen("Licht", 0), "eingabe")             # Löschen: ab 1

    def test_typen(self):
        self.fehler(self.api.vorlage_laden(42), "eingabe")
        self.fehler(self.api.vorlage_speichern([1, 2], None, 0), "validierung")
        self.fehler(self.api.vorlage_speichern(vorlage("X"), 42, 0), "eingabe")
        self.fehler(self.api.vorlage_speichern(vorlage("X"), "x" * 1001, 0), "eingabe")
        self.fehler(self.api.zuweisen_vorschau("Licht", "1"), "eingabe")
        self.fehler(self.api.vorlage_uebernehmen(1, 1, 1, "ja", True), "eingabe")
        self.fehler(self.api.import_uebernehmen("vorlage", {}, None, 0, 1), "eingabe")

    def test_ungueltige_mapping_daten_strukturiert(self):
        z = zuordnungen(3)
        z[0]["gruppenadresse"] = "1/9/1"
        z[1]["dpt"] = "9.001"
        z[2]["richtung"] = "seitwaerts"
        a = self.fehler(self.api.vorlage_speichern({"name": "Kaputt", "zuordnungen": z}, None, 0), "validierung")
        self.assertEqual(a["fehler"], "3 Fehler gefunden – nichts gespeichert.")
        self.assertEqual(len(a["daten"]["fehlerliste"]), 3)
        self.assertTrue(any("1/9/1" in t for t in a["daten"]["fehlerliste"]))
        einzeln = self.fehler(self.api.vorlage_speichern({"name": "Kaputt", "zuordnungen": z[:1]}, None, 0),
                              "validierung")
        self.assertEqual(einzeln["fehler"], einzeln["daten"]["fehlerliste"][0])
        p = self.ok(self.api.pruefen({"name": "Kaputt", "zuordnungen": z}))
        self.assertEqual((p["gueltig"], len(p["fehlerliste"])), (False, 3))


# ------------------------------------------------------------------
# D – Versionen und Bestätigungen
# ------------------------------------------------------------------

class TestD_VersionenUndBestaetigungen(Basis):
    def setUp(self):
        super().setUp()
        self.vorlage_anlegen()
        self.zuweisen("Licht", 1)

    def test_versionskonflikt(self):
        self.ok(self.api.vorlage_speichern(vorlage(n=3), None, 1))
        a = self.fehler(self.api.vorlage_speichern(vorlage(n=4), None, 1), "versionskonflikt")
        self.assertIn("inzwischen geändert (Version 2, erwartet 1)", a["fehler"])
        self.fehler(self.api.team_mapping_loeschen(1, 5), "versionskonflikt")

    def test_bestaetigungen(self):
        eigen = self.ok(self.api.team_mapping_laden(1))
        eigen["zuordnungen"][0]["topic"] = "Licht/Eigen"
        self.ok(self.api.team_mapping_speichern(1, {"name": "Licht", "zuordnungen": eigen["zuordnungen"]}, 1))
        vorher = self.schnappschuss()
        a = self.fehler(self.api.vorlage_uebernehmen(1, 2, 1, False, False), "bestaetigung")
        self.assertEqual(a["daten"]["grund"], "ersetzen")
        a = self.fehler(self.api.vorlage_uebernehmen(1, 2, 1, True, False), "bestaetigung")
        self.assertEqual(a["daten"]["grund"], "unterschiede_verwerfen")
        self.assertEqual([g["bezeichnung"] for g in a["daten"]["details"]["unterschiede"]["geaendert"]], ["Licht 1"])
        self.assertEqual(self.schnappschuss(), vorher)
        self.assertEqual(self.ok(self.api.auf_vorlage_zuruecksetzen(1, 2, 1, True, True))["version"], 3)

    def test_veraltete_vorschau(self):
        vorschau = self.ok(self.api.zuweisen_vorschau("Licht", [2]))
        self.ok(self.api.vorlage_speichern(vorlage(n=3), None, 1))
        ziel = {"team": 2, "erwartete_version": 0, "erwartete_vorlagenversion": vorschau["vorlagenversion"],
                "ersetzen": False, "unterschiede_verwerfen": False}
        e = self.ok(self.api.vorlage_zuweisen("Licht", [ziel]))["ergebnisse"][0]
        self.assertFalse(e["ok"])
        self.assertIn("seit der Vorschau geändert", e["fehler"])
        self.assertNotIn("unerwartet", e)
        a = self.fehler(self.api.vorlage_uebernehmen(1, 1, 1, True, True), "versionskonflikt")
        self.assertIn("seit der Vorschau geändert", a["fehler"])

    def test_fehlerarten_unterscheidbar(self):
        self.ok(self.api.team_mapping_speichern(2, team_daten(2), 0))
        ziele = [{"team": 2, "erwartete_version": 1, "erwartete_vorlagenversion": 1, "ersetzen": False,
                  "unterschiede_verwerfen": False},
                 {"team": 3, "erwartete_version": 4, "erwartete_vorlagenversion": 1, "ersetzen": True,
                  "unterschiede_verwerfen": True}]
        e = self.ok(self.api.vorlage_zuweisen("Licht", ziele))["ergebnisse"]
        self.assertEqual((e[0]["grund"], "unerwartet" in e[0], "unerwartet" in e[1]), ("ersetzen", False, False))
        self.assertIn("kein Mapping mehr", e[1]["fehler"])

    def test_vorlage_geloescht(self):
        original = mapping_modul.kopie_fuer_team

        def dazwischen(v, t):
            self.v.db.vorlage_loeschen("Neu", 1)
            return original(v, t)
        self.vorlage_anlegen("Neu")
        with mock.patch.object(mapping_modul, "kopie_fuer_team", dazwischen):
            vorschau = self.ok(self.api.zuweisen_vorschau("Neu", [2]))
            antwort = self.api.vorlage_zuweisen("Neu", [{"team": 2, "erwartete_version": 0, "erwartete_vorlagenversion":
                                                        vorschau["vorlagenversion"], "ersetzen": False,
                                                        "unterschiede_verwerfen": False}])
        e = self.ok(antwort)["ergebnisse"][0]
        self.assertEqual(e["fehler"], m.VorlageGeloescht.TEXT)
        # einzelne Methode mit VorlageGeloescht → eigene Fehlerart
        with mock.patch.object(MappingVerwaltung, "vorlage_uebernehmen", side_effect=m.VorlageGeloescht("X")):
            self.fehler(self.api.vorlage_uebernehmen(1, 1, 1, True, True), "vorlage_geloescht")


# ------------------------------------------------------------------
# E – Teamtrennung und Parallelität (T18)
# ------------------------------------------------------------------

class TestE_Parallel(Basis):
    def test_gleiches_team_gleiche_version_genau_einer_erfolgreich(self):
        for runde in range(5):
            version = self.ok(self.api.team_mapping_laden(1))["version"] if runde else 0
            sperre = threading.Barrier(2)
            antworten = []

            def arbeit(n):
                sperre.wait()
                antworten.append(self.api.team_mapping_speichern(1, team_daten(1, n), version))
            threads = [threading.Thread(target=arbeit, args=(n,)) for n in (1, 2)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            for a in antworten:
                self.e11(a)
            self.assertEqual(sorted(a["ok"] for a in antworten), [False, True], antworten)
            verlierer = next(a for a in antworten if not a["ok"])
            self.assertEqual(verlierer["daten"]["art"], "versionskonflikt", verlierer)
            self.assertEqual(self.ok(self.api.team_mapping_laden(1))["version"], version + 1)

    def test_gemischte_aufrufe_parallel(self):
        self.vorlage_anlegen()
        antworten, fehler = [], []

        def arbeit(team):
            try:
                antworten.append(self.api.team_mapping_speichern(team, team_daten(team, 1), 0))
                for i in range(1, 4):
                    antworten.append(self.api.team_mapping_speichern(team, team_daten(team, 1 + i), i))
                    antworten.append(self.api.teams_uebersicht())
                    antworten.append(self.api.vorlagen_liste())
            except Exception as e:
                fehler.append(repr(e))
        threads = [threading.Thread(target=arbeit, args=(t,)) for t in range(1, 11)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(fehler, [])
        self.assertEqual(len(antworten), 100)
        for a in antworten:
            self.e11(a)
            self.assertTrue(a["ok"], a)
            self.assertNotIn("locked", json.dumps(a))
        for team in range(1, 11):
            t = self.ok(self.api.team_mapping_laden(team))
            self.assertEqual((t["version"], len(t["zuordnungen"])), (4, 4))
            self.assertTrue(all(z["topic"].startswith("Eigen/") for z in t["zuordnungen"]))

    def test_teamtrennung(self):
        for t in (1, 2, 3):
            self.ok(self.api.team_mapping_speichern(t, team_daten(t), 0))
        vorher = {t: self.ok(self.api.team_mapping_laden(t)) for t in (1, 2)}
        self.ok(self.api.team_mapping_speichern(3, team_daten(3, 4), 1))
        self.ok(self.api.team_mapping_loeschen(3, 2))
        for t in (1, 2):
            self.assertEqual(self.ok(self.api.team_mapping_laden(t)), vorher[t])


# ------------------------------------------------------------------
# F – Import und Export mit Dialog-Ersatz
# ------------------------------------------------------------------

class TestF_ImportExport(Basis):
    def setUp(self):
        super().setUp()
        self.vorlage_anlegen(n=3)
        self.zuweisen("Licht", 3)

    def test_export_vorlage_und_abbruch(self):
        ziel = self.ordner / "aus" / "v.json"
        self.dialog.antworten = [(str(ziel),)]
        d = self.ok(self.api.export_vorlage("Licht"))
        self.assertEqual(d, {"dateiname": "v.json", "version": 1})
        self.assertEqual(self.dialog.aufrufe, [("speichern", "vorlage_Licht_v1.json")])
        inhalt = json.loads(ziel.read_text(encoding="utf-8"))
        self.assertEqual((inhalt["herkunft"], len(inhalt["zuordnungen"])),
                         ({"version": 1, "vorlage": None, "vorlage_version": None}, 3))
        vorher = self.schnappschuss()
        self.dialog.antworten = [None]
        self.assertIsNone(self.ok(self.api.export_vorlage("Licht")))
        self.assertEqual([p.name for p in self.ordner.rglob("*.json")], ["v.json"])
        self.assertEqual(self.schnappschuss(), vorher)

    def test_export_team_rueckgabeformen(self):
        for i, antwort in enumerate((lambda p: (p,), lambda p: [p], lambda p: p)):
            with self.subTest(form=i):
                ziel = self.ordner / f"t{i}.json"
                self.dialog.antworten = [antwort(str(ziel))]
                self.assertEqual(self.ok(self.api.export_team(3))["dateiname"], ziel.name)
                self.assertEqual(json.loads(ziel.read_text(encoding="utf-8"))["herkunft"],
                                 {"version": 1, "vorlage": "Licht", "vorlage_version": 1})
        self.assertEqual(self.dialog.aufrufe[0], ("speichern", "team03_Licht_v1.json"))
        for leer in ((), []):
            self.dialog.antworten = [leer]
            self.assertIsNone(self.ok(self.api.export_team(3)))                # leer = Abbruch
        for falsch in ((42,), "", "   ", 7):
            self.dialog.antworten = [falsch]
            self.fehler(self.api.export_team(3), "dialog")                     # unbrauchbare Rückgabe

    def test_export_fehler_ohne_pfad_in_meldung(self):
        ziel = self.ordner / "schreibgeschuetzt.json"
        ziel.write_text("alt", encoding="utf-8")
        os.chmod(ziel, stat.S_IREAD)
        self.dialog.antworten = [str(ziel)]
        with self.assertLogs("dozent.api", "WARNING"):
            a = self.fehler(self.api.export_vorlage("Licht"), "datei")
        self.assertIn("schreibgeschuetzt.json", a["fehler"])
        # verschärft (Korrektur 5d-1): auch nicht in verdoppelter Schreibweise, kein Backslash, keine temporäre Datei
        for v in (str(self.ordner), str(self.ordner).replace("\\", "\\\\"), self.ordner.name, "\\", ".tmp"):
            self.assertNotIn(v, a["fehler"])
        self.assertEqual(ziel.read_text(encoding="utf-8"), "alt")

    def test_import_vorlage_mit_vorschau_und_bestaetigung(self):
        datei = self.ordner / "v.json"
        self.dialog.antworten = [str(datei)]
        self.ok(self.api.export_vorlage("Licht"))
        self.dialog.antworten = [str(datei)]
        vorschau = self.ok(self.api.import_lesen("vorlage"))
        self.assertEqual((vorschau["dateiname"], vorschau["bestehend"]["version"], vorschau["bestaetigungen"]),
                         ("v.json", 1, ["ersetzen"]))
        self.assertNotIn(str(self.ordner), json.dumps(vorschau))
        a = self.fehler(self.api.import_uebernehmen("vorlage", vorschau["daten"], None, 1), "bestaetigung")
        self.assertEqual(a["daten"]["grund"], "ersetzen")
        self.assertEqual(self.ok(self.api.import_uebernehmen("vorlage", vorschau["daten"], None, 1, True))["version"], 2)

    def test_import_team_anderes_team(self):
        datei = self.ordner / "t3.json"
        self.dialog.antworten = [str(datei)]
        self.ok(self.api.export_team(3))
        self.dialog.antworten = [str(datei)]
        vorschau = self.ok(self.api.import_lesen("team", 5))
        self.assertEqual(vorschau["bestaetigungen"], ["anderes_team"])
        a = self.fehler(self.api.import_uebernehmen("team", vorschau["daten"], 5, 0), "bestaetigung")
        self.assertEqual(a["daten"]["grund"], "anderes_team")
        d = self.ok(self.api.import_uebernehmen("team", vorschau["daten"], 5, 0, False, False, True))
        self.assertEqual((d["team"], d["status"]["status"]), (5, "ohne_vorlage"))

    def test_import_abbruch_und_wiederholt(self):
        vorher = self.schnappschuss()
        self.dialog.antworten = [None, None, None]
        for _ in range(3):
            self.assertIsNone(self.ok(self.api.import_lesen("team", 2)))
        self.assertEqual(self.dialog.aufrufe, [("oeffnen", None)] * 3)
        self.assertEqual(self.schnappschuss(), vorher)

    def test_kein_dialog_bei_ungueltigem_aufruf(self):
        for args in (("x",), ("team",), ("team", 11), ("vorlage", 3)):
            with self.subTest(args=args):
                self.fehler(self.api.import_lesen(*args), "eingabe")
        self.assertEqual(self.dialog.aufrufe, [])
        self.fehler(self.api.export_vorlage("Gibt es nicht"), "datenbank")
        self.assertEqual(self.dialog.aufrufe, [])

    def test_fehlerhafter_import_aendert_nichts(self):
        vorher = self.schnappschuss()
        faelle = [("kaputt.json", "{ kein json", "datei"), ("liste.json", "[1]", "validierung"),
                  ("v2.json", json.dumps(dict(ie.exportiere(mapping_modul.konfiguration_aus_dict(vorlage())),
                                              format_version=2)), "validierung")]
        for name, inhalt, art in faelle:
            with self.subTest(datei=name):
                datei = self.ordner / name
                datei.write_text(inhalt, encoding="utf-8")
                self.dialog.antworten = [str(datei)]
                a = self.fehler(self.api.import_lesen("vorlage"), art)
                self.assertNotIn(str(self.ordner), json.dumps(a))
        self.dialog.antworten = [str(self.ordner / "fehlt.json")]
        a = self.fehler(self.api.import_lesen("vorlage"), "datei")
        self.assertIn("fehlt.json", a["fehler"])
        self.assertNotIn(str(self.ordner), a["fehler"])
        self.assertEqual(self.schnappschuss(), vorher)

    def test_grenzen(self):
        gross = self.ordner / "gross.json"
        text = json.dumps(ie.exportiere(mapping_modul.konfiguration_aus_dict(vorlage("G"))))
        gross.write_text(text + " " * (ie.MAX_DATEI_BYTES + 1 - len(text.encode("utf-8"))), encoding="utf-8")
        self.dialog.antworten = [str(gross)]
        self.assertIn("zu gross", self.fehler(self.api.import_lesen("vorlage"), "datei")["fehler"])
        d501 = ie.exportiere(mapping_modul.konfiguration_aus_dict(vorlage("G", 500)))
        d501["zuordnungen"].append(dict(d501["zuordnungen"][0], bezeichnung="X", topic="X/1", gruppenadresse="3/0/1"))
        a = self.fehler(self.api.import_uebernehmen("vorlage", d501, None, 0), "validierung")
        self.assertEqual(a["daten"]["fehlerliste"], ["Zu viele Zuordnungen (501, höchstens 500)."])
        zu_gross = ie.exportiere(mapping_modul.konfiguration_aus_dict(vorlage("G")))
        zu_gross["zuordnungen"][0]["uebersetzung"] = {"x" * 1000: "ON"}
        zu_gross["name"] = "G" + " " * (ie.MAX_DATEI_BYTES + 10)          # Vorschau-Daten > 1 MB
        a = self.fehler(self.api.import_uebernehmen("vorlage", zu_gross, None, 0), "validierung")
        self.assertIn("Vorschau-Daten sind zu gross", a["fehler"])
        d500 = ie.exportiere(mapping_modul.konfiguration_aus_dict(vorlage("G", 500)))
        self.assertEqual(self.ok(self.api.import_uebernehmen("vorlage", d500, None, 0))["version"], 1)

    def test_sperre_gegen_parallele_dialoge(self):
        offen, freigabe = threading.Event(), threading.Event()

        def langsam():
            offen.set()
            freigabe.wait(10)
            return None
        self.dialog.antworten = [langsam]
        erster = []
        t = threading.Thread(target=lambda: erster.append(self.api.import_lesen("vorlage")))
        t.start()
        self.assertTrue(offen.wait(10))
        a = self.fehler(self.api.export_vorlage("Licht"), "dialog_offen")
        self.assertIn("bereits geöffnet", a["fehler"])
        self.fehler(self.api.import_lesen("team", 1), "dialog_offen")
        freigabe.set()
        t.join(10)
        self.assertIsNone(self.ok(erster[0]))
        self.dialog.antworten = [None]
        self.assertIsNone(self.ok(self.api.import_lesen("vorlage")))            # Sperre wieder frei
        self.assertEqual(len(self.dialog.aufrufe), 2)

    def test_sperre_nach_ausnahme_im_dialog_frei(self):
        def kaputt():
            raise ValueError("Filter ungültig")          # wie pywebview bei ungültigem file_types
        self.dialog.antworten = [kaputt, None]
        with self.assertLogs("dozent.api", "ERROR"):
            self.fehler(self.api.import_lesen("vorlage"), "unerwartet")
        self.assertIsNone(self.ok(self.api.import_lesen("vorlage")))

    def test_echter_dialogaufruf_mit_fenster_ersatz(self):
        import webview
        api = DozentenApi(self.v)                         # ohne Dialog-Ersatz → pywebview-Aufruf
        self.fehler(api.import_lesen("vorlage"), "dialog")                     # Fenster fehlt
        fenster = mock.Mock()
        fenster.create_file_dialog.return_value = None
        api._fenster_setzen(fenster)
        self.assertIsNone(self.ok(api.import_lesen("vorlage")))
        self.assertIsNone(self.ok(api.export_vorlage("Licht")))
        aufrufe = fenster.create_file_dialog.call_args_list
        self.assertEqual(aufrufe[0], mock.call(webview.FileDialog.OPEN, file_types=("JSON Dateien (*.json)",)))
        self.assertEqual(aufrufe[1], mock.call(webview.FileDialog.SAVE, save_filename="vorlage_Licht_v1.json",
                                               file_types=("JSON Dateien (*.json)",)))
        from webview.util import parse_file_type
        self.assertEqual(parse_file_type(api_modul.DATEIFILTER[0]), ("JSON Dateien", "*.json"))


# ------------------------------------------------------------------
# G – Fehlerbehandlung (T20)
# ------------------------------------------------------------------

class TestF2_DateifehlerOhnePfad(Basis):
    """
    Korrektur zu 5d-1: Windows-Fehlertexte enthalten Pfade – auch mit verdoppelten Backslashes (repr) und mit
    temporären Dateinamen. An JavaScript gehen nur Dateiname und verständlicher Grund; Fehlerart bleibt «datei».
    """

    def setUp(self):
        super().setUp()
        self.v.vorlage_speichern(vorlage("Licht", 3), None, 0)

    @staticmethod
    def _texte(obj):
        """Alle Texte einer Antwort (rekursiv), damit kein Feld ungeprüft bleibt."""
        if isinstance(obj, str):
            yield obj
        elif isinstance(obj, dict):
            for k, v in obj.items():
                yield str(k)
                yield from TestF2_DateifehlerOhnePfad._texte(v)
        elif isinstance(obj, (list, tuple)):
            for v in obj:
                yield from TestF2_DateifehlerOhnePfad._texte(v)

    def pfadfrei(self, antwort, dateiname):
        """Keine Pfadangabe in irgendeiner Schreibweise; Dateiname enthalten; Fehlerart «datei»; E11 exakt."""
        self.fehler(antwort, "datei")
        self.assertIn(dateiname, antwort["fehler"])
        ordner, heim = str(self.ordner), str(Path.home())
        verboten = {ordner, ordner.replace("\\", "\\\\"), ordner.replace("\\", "/"), self.ordner.name,
                    heim, heim.replace("\\", "\\\\"), heim.replace("\\", "/"), ".tmp", "WinError", "Errno"}
        for text in self._texte(antwort):
            for v in verboten:
                self.assertNotIn(v, text, f"{v!r} in {text!r}")
            self.assertNotRegex(text, r"[A-Za-z]:[\\/]", text)            # Laufwerk
            self.assertNotIn("\\", text, text)                               # jeder Backslash (einfach oder doppelt)
            self.assertNotRegex(text, r"(?i)/(users|home)/", text)

    def pfade_im_text(self, ziel):
        """Rohtext wie von Windows: einfache und verdoppelte Backslashes, temporäre Datei, Benutzerverzeichnis."""
        tmp = ziel.parent / f".{ziel.name}.ab12cd34.tmp"
        doppelt = lambda p: str(p).replace("\\", "\\\\")
        return (f"Speichern fehlgeschlagen: {ziel} ([WinError 5] Zugriff verweigert: '{doppelt(tmp)}' -> "
                f"'{doppelt(ziel)}') {Path.home() / 'Dokumente' / 'x.json'} {doppelt(Path.home())} "
                f"{str(ziel).replace(chr(92), '/')}")

    # --- Schreiben ---

    def test_schreibfehler_echt_ursache_und_bereinigung(self):
        ziel = self.ordner / "schreibgeschuetzt.json"
        ziel.write_text("alt", encoding="utf-8")
        os.chmod(ziel, stat.S_IREAD)
        # Ursache reproduzieren: der Rohtext aus common enthält den Pfad (hier mit verdoppelten Backslashes)
        with self.assertRaises(api_modul.KonfigurationsFehler) as roh:
            api_modul.konf.speichere_json_atomar(ziel, {"x": 1})
        self.assertTrue(any(s in str(roh.exception) for s in api_modul._schreibweisen(str(self.ordner))),
                        f"Ursache nicht reproduziert: {roh.exception}")
        self.dialog.antworten = [str(ziel)]
        with self.assertLogs("dozent.api", "WARNING") as log:
            a = self.api.export_vorlage("Licht")
        self.pfadfrei(a, "schreibgeschuetzt.json")
        self.assertEqual(a["fehler"], api_modul.SCHREIBFEHLER_TEXT.format(name="schreibgeschuetzt.json"))
        self.assertTrue(any(str(self.ordner.name) in z for z in log.output), "Details nicht im Log")
        self.assertEqual(ziel.read_text(encoding="utf-8"), "alt")                       # Zieldatei unverändert
        self.assertEqual(sorted(p.name for p in self.ordner.iterdir() if p.suffix != ".db"),
                         ["schreibgeschuetzt.json"])                                   # keine temporäre Datei

    def test_schreibfehler_alle_schreibweisen(self):
        ziel = self.ordner / "unterordner" / "team03_Licht_v1.json"
        self.v.vorlage_zuweisen_team("Licht", {"team": 3, "erwartete_version": 0, "erwartete_vorlagenversion": 1,
                                               "ersetzen": False, "unterschiede_verwerfen": False})
        fehler = api_modul.KonfigurationsFehler(self.pfade_im_text(ziel))
        for methode, argument in (("export_vorlage", "Licht"), ("export_team", 3)):
            with self.subTest(methode=methode):
                self.dialog.antworten = [str(ziel)]
                with mock.patch.object(api_modul.konf, "speichere_json_atomar", side_effect=fehler), \
                        self.assertLogs("dozent.api", "WARNING"):
                    a = getattr(self.api, methode)(argument)
                self.pfadfrei(a, ziel.name)
                self.assertEqual(a["fehler"], api_modul.SCHREIBFEHLER_TEXT.format(name=ziel.name))

    # --- Lesen ---

    def test_lesefehler_echt_ursache_und_bereinigung(self):
        ordner_statt_datei = self.ordner / "mapping.json"                 # Öffnen eines Ordners → OSError
        ordner_statt_datei.mkdir()
        with self.assertRaises(api_modul.KonfigurationsFehler) as roh:
            ie.lade_importdatei(ordner_statt_datei)
        self.assertTrue(any(s in str(roh.exception) for s in api_modul._schreibweisen(str(self.ordner))),
                        f"Ursache nicht reproduziert: {roh.exception}")
        vorher = self.schnappschuss()
        for art, team in (("vorlage", None), ("team", 2)):
            with self.subTest(art=art):
                self.dialog.antworten = [str(ordner_statt_datei)]
                with self.assertLogs("dozent.api", "WARNING"):
                    a = self.api.import_lesen(art, team)
                self.pfadfrei(a, "mapping.json")
                self.assertEqual(a["fehler"], api_modul.LESEFEHLER_TEXT.format(name="mapping.json"))
        self.assertEqual(self.schnappschuss(), vorher)

    def test_lesefehler_nicht_gefunden(self):
        self.dialog.antworten = [str(self.ordner / "fehlt" / "mapping.json")]
        with self.assertLogs("dozent.api", "WARNING"):
            a = self.api.import_lesen("vorlage")
        self.pfadfrei(a, "mapping.json")
        self.assertEqual(a["fehler"], api_modul.LESEFEHLER_TEXT.format(name="mapping.json"))

    def test_lesefehler_alle_schreibweisen(self):
        ziel = self.ordner / "unterordner" / "mapping.json"
        text = self.pfade_im_text(ziel)

        def mit_os_ursache(pfad):
            raise api_modul.KonfigurationsFehler(text) from PermissionError(13, "Zugriff verweigert", str(pfad))

        def ohne_os_ursache(pfad):                                       # Sicherheitsnetz: Pfadrest ohne OSError
            raise api_modul.KonfigurationsFehler(text)
        for funktion, erwartet in ((mit_os_ursache, api_modul.LESEFEHLER_TEXT),
                                   (ohne_os_ursache, api_modul.DATEIFEHLER_TEXT)):
            with self.subTest(funktion=funktion.__name__):
                self.dialog.antworten = [str(ziel)]
                with mock.patch.object(m.ie, "lade_importdatei", side_effect=funktion), \
                        self.assertLogs("dozent.api", "WARNING"):
                    a = self.api.import_lesen("team", 4)
                self.pfadfrei(a, "mapping.json")
                self.assertEqual(a["fehler"], erwartet.format(name="mapping.json"))

    def test_verstaendliche_dateifehler_bleiben(self):
        """Grösse, UTF-8 und JSON: weiterhin die genaue Meldung, nur mit Dateinamen."""
        gross = self.ordner / "gross.json"
        gross.write_bytes(b" " * (ie.MAX_DATEI_BYTES + 1))
        kaputt = self.ordner / "kaputt.json"
        kaputt.write_text("{ kein json", encoding="utf-8")
        latin = self.ordner / "latin.json"
        latin.write_bytes('{"name": "Gr\xfcn"}'.encode("latin-1"))
        for datei, erwartet in ((gross, "zu gross"), (kaputt, "kein gültiges JSON"), (latin, "nicht in UTF-8")):
            with self.subTest(datei=datei.name):
                self.dialog.antworten = [str(datei)]
                a = self.api.import_lesen("vorlage")
                self.pfadfrei(a, datei.name)
                self.assertIn(erwartet, a["fehler"])

    def test_ohne_pfad_schreibweisen(self):
        pfad = Path("C:/Users/jemand/Dokumente/Ordner") / "datei.json"
        text = self.pfade_im_text(pfad).replace(str(Path.home()), "").replace(str(Path.home()).replace("\\", "\\\\"), "")
        bereinigt = api_modul._ohne_pfad(text, pfad)
        for s in api_modul._schreibweisen(str(pfad)) + api_modul._schreibweisen(str(pfad.parent)):
            self.assertNotIn(s, bereinigt)
        self.assertIn("datei.json", bereinigt)


class TestG_Fehlerbehandlung(Basis):
    def test_unerwarteter_fehler(self):
        with mock.patch.object(MappingVerwaltung, "vorlagen_liste", side_effect=RuntimeError(GEHEIM)), \
                self.assertLogs("dozent.api", "ERROR") as logs:
            a = self.fehler(self.api.vorlagen_liste(), "unerwartet")
        self.assertEqual(a["fehler"], api_modul.UNERWARTET_TEXT)
        self.assertNotIn(GEHEIM, json.dumps(a))
        self.assertNotIn("Traceback", json.dumps(a))
        self.assertNotIn("RuntimeError", json.dumps(a))
        protokoll = "\n".join(logs.output)
        self.assertIn("Traceback", protokoll)
        self.assertIn(GEHEIM, protokoll)
        self.assertEqual(self.ok(self.api.vorlagen_liste()), [])                 # nächster Aufruf funktioniert

    def test_nicht_serialisierbares_ergebnis(self):
        with mock.patch.object(MappingVerwaltung, "vorlagen_liste", return_value=[object()]), \
                self.assertLogs("dozent.api", "ERROR"):
            a = self.fehler(self.api.vorlagen_liste(), "unerwartet")
        self.assertIn("nicht an die Oberfläche übertragen", a["fehler"])

    def test_nicht_serialisierbare_fehlerdetails(self):
        fehler = m.BestaetigungErforderlich("ersetzen", "Bitte bestätigen.", {"x": object()})
        with mock.patch.object(MappingVerwaltung, "vorlage_uebernehmen", side_effect=fehler), \
                self.assertLogs("dozent.api", "ERROR"):
            a = self.fehler(self.api.vorlage_uebernehmen(1, 1, 1, True, True), "bestaetigung")
        self.assertEqual((a["fehler"], a["daten"]), ("Bitte bestätigen.", {"art": "bestaetigung"}))

    def test_andere_ausnahmen_aus_common(self):
        from common.konfiguration import KonfigurationsFehler
        for ausnahme, art in ((KonfigurationsFehler("Datei kaputt"), "datei"),
                              (topics.TopicFehler("Team falsch"), "eingabe"),
                              (m.EingabeFehler("falsch"), "eingabe")):
            with self.subTest(art=art), mock.patch.object(MappingVerwaltung, "vorlagen_liste", side_effect=ausnahme):
                self.assertEqual(self.fehler(self.api.vorlagen_liste(), art)["fehler"], str(ausnahme))


if __name__ == "__main__":
    unittest.main()

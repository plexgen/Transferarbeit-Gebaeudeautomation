"""
AP6, Etappe 5a: Start der Dozenten-Anwendung und statische Prüfung der Weboberfläche (S1–S15, 5c-1, 5c-2, 5c-3, 5d-1, 5d-2).

Ohne echtes Fenster: webview.create_window und webview.start werden ersetzt. Ein zusätzlicher Test
startet app.py als echtes Skript (Prozess) für --help und für einen Startfehler ohne Fenster.
"""

import contextlib
import hashlib
import io
import json
import logging
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import _pfad
import webview
from common.datenbank import Datenbank
from common.mapping import MappingKonfiguration, Zuordnung
from dozent import app
from dozent.api import DozentenApi

WEB = _pfad.SRC / "web"
APP_PY = _pfad.SRC / "dozent" / "app.py"
GEHEIM = "GEHEIMER-INTERNER-TEXT-4711"
VERBOTEN = ("innerHTML", "outerHTML", "insertAdjacentHTML", "eval(", "new Function", "document.write")
IMPORT_FUNKTIONEN = ("importAusTeamAktion", "importVorschauAnzeigen", "importHerkunftText", "importBestaetigt",
                     "importFreigabeAktualisieren", "importUebernehmenAktion", "importFehlerAnzeigen")
VORLAGE_IMPORT_FUNKTIONEN = ("vorlageImportKnopfEinfuegen", "vorlageImportPlatzhalter", "vorlageImportVerwerfen",
                             "vorlageImportZurueck", "vorlageImportAktion", "vorlageImportVorschauAnzeigen",
                             "vorlageImportBestaetigt", "vorlageImportFreigabeAktualisieren",
                             "vorlageImportUebernehmenAktion", "vorlageImportFehlerAnzeigen",
                             "vorlageImportAbbrechenAktion")
# 5d-3a: Einstieg und Vorschau – ohne Übernahme (import_uebernehmen nur in vorlageImportUebernehmenAktion, 5d-3b)
VORLAGE_IMPORT_VORSCHAU = tuple(f for f in VORLAGE_IMPORT_FUNKTIONEN
                                if f not in ("vorlageImportUebernehmenAktion", "vorlageImportFehlerAnzeigen"))
# 5d-2 (Team-Import): Wortlaut dieser Funktionen seit Commit 91a411f unverändert (SHA-256 über den Funktionstext)
TEAM_IMPORT_TEILE = ("importKnopfErstellen", "teamnameVon", "importAusTeamAktion", "importHerkunftText",
                     "importVorschauAnzeigen", "importBestaetigt", "importFreigabeAktualisieren",
                     "importUebernehmenAktion", "importFehlerAnzeigen")
TEAM_IMPORT_SHA256 = "ea62ae14f60a4e5535bf71dbb8d12097ed89f715a16b1ee0ffc6383ccfa347b9"


class Basis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap6_app_")
        self.ordner = Path(self._tmp.name)
        self.db_pfad = self.ordner / "dozent.db"
        # AP5.2: Sperr- und Logdatei der Anwendung in einen eigenen Testordner (nie in die echten Benutzerdaten;
        # bewusst nicht unter self.ordner, das in test_s4 als OneDrive-Ordner dient)
        self._appdaten = tempfile.TemporaryDirectory(prefix="ap52_appdaten_")
        self.appdaten = Path(self._appdaten.name)
        self._umgebung = mock.patch.dict(os.environ, {"LOCALAPPDATA": str(self.appdaten)})
        self._umgebung.start()
        # Logging-Zustand sichern (main() richtet Handler ein)
        self._logger_zustand = {n: (list(logging.getLogger(n).handlers), logging.getLogger(n).level,
                                    logging.getLogger(n).propagate) for n in app.EIGENE_LOGGER}
        self._pywebview_formatter = [(h, h.formatter) for h in logging.getLogger("pywebview").handlers]

    def tearDown(self):
        for name, (handler, stufe, weiter) in self._logger_zustand.items():
            logger = logging.getLogger(name)
            logger.handlers[:] = handler
            logger.setLevel(stufe)
            logger.propagate = weiter
        for h, f in self._pywebview_formatter:
            h.setFormatter(f)
        self._umgebung.stop()
        self._appdaten.cleanup()    # schlägt fehl, falls Sperr- oder Logdatei offen geblieben wäre
        self._tmp.cleanup()     # schlägt unter Windows fehl, falls eine Verbindung offen geblieben wäre

    def starten(self, argv, start=None, create_window=None):
        """main() mit ersetztem pywebview; gibt (Exit-Code, stderr, create_window-Mock, start-Mock) zurück."""
        fenster = mock.Mock(name="fenster")
        cw = create_window or mock.Mock(return_value=fenster)
        st = start or mock.Mock(return_value=None)
        fehler = io.StringIO()
        with mock.patch.object(webview, "create_window", cw), mock.patch.object(webview, "start", st), \
                contextlib.redirect_stderr(fehler):
            code = app.main(argv)
        return code, fehler.getvalue(), cw, st

    def teams(self, pfad):
        with sqlite3.connect(pfad) as con:
            ergebnis = con.execute("SELECT * FROM teams ORDER BY nummer").fetchall()
        con.close()
        return ergebnis


# ------------------------------------------------------------------ S1–S3: Start und Teams

class TestStart(Basis):
    def test_s1_initialisieren_vor_teams_sicherstellen(self):
        reihenfolge = []
        init, teams = Datenbank.initialisieren, Datenbank.teams_sicherstellen

        def init_protokoll(db):
            reihenfolge.append("initialisieren")
            return init(db)

        def teams_protokoll(db):
            reihenfolge.append("teams_sicherstellen")
            return teams(db)
        with mock.patch.object(Datenbank, "initialisieren", init_protokoll), \
                mock.patch.object(Datenbank, "teams_sicherstellen", teams_protokoll):
            app.vorbereiten(self.db_pfad)
        self.assertEqual(reihenfolge, ["initialisieren", "teams_sicherstellen"])

    def test_s2_teams_1_bis_10(self):
        verwaltung, api, neu = app.vorbereiten(self.db_pfad)
        self.assertEqual(neu, list(range(1, 11)))
        self.assertIsInstance(api, DozentenApi)
        self.assertEqual([t[1] for t in self.teams(self.db_pfad)], list(range(1, 11)))
        self.assertEqual(app.vorbereiten(self.db_pfad)[2], [])                  # zweiter Start: idempotent
        antwort = api.teams_uebersicht()
        self.assertEqual((antwort["ok"], len(antwort["daten"])), (True, 10))

    def test_s3_bestehende_teamdaten_unveraendert(self):
        db = Datenbank(self.db_pfad).initialisieren()
        db.team_anlegen(4, "Delfine")
        db.team_mapping_speichern(MappingKonfiguration("Eigen", 4, [
            Zuordnung("Licht", "Licht/A", "2/0/1", "1.001", "mqtt_zu_knx")]))
        vorher_team = [t for t in self.teams(self.db_pfad) if t[1] == 4]
        vorher_mapping = db.team_mapping_laden(4)
        code, _, _, _ = self.starten(["--db", str(self.db_pfad)])
        self.assertEqual(code, 0)
        self.assertEqual([t for t in self.teams(self.db_pfad) if t[1] == 4], vorher_team)
        nachher = db.team_mapping_laden(4)
        self.assertEqual((nachher[0].als_dict(), nachher[1], nachher[2]),
                         (vorher_mapping[0].als_dict(), vorher_mapping[1], vorher_mapping[2]))
        self.assertEqual(len(self.teams(self.db_pfad)), 10)


# ------------------------------------------------------------------ S4–S7, S10: Startfehler

class TestStartfehler(Basis):
    def pruefe_kein_fenster(self, code, fehler, cw, st, teil):
        self.assertEqual(code, 1)
        self.assertIn("Dozenten-Anwendung kann nicht gestartet werden:", fehler)
        self.assertIn(teil, fehler)
        self.assertNotIn("Traceback", fehler)
        cw.assert_not_called()
        st.assert_not_called()

    def test_s4_datenbank_in_onedrive(self):
        with mock.patch.dict(os.environ, {"OneDrive": str(self.ordner)}):
            code, fehler, cw, st = self.starten(["--db", str(self.ordner / "x" / "dozent.db")])
        self.pruefe_kein_fenster(code, fehler, cw, st, "OneDrive ist nicht erlaubt")
        self.assertFalse((self.ordner / "x").exists())

    def test_s5_falsche_schema_version(self):
        Datenbank(self.db_pfad).initialisieren()
        con = sqlite3.connect(self.db_pfad)
        con.execute("PRAGMA user_version = 4")  # AP5.3 (S5): 3 ist jetzt die aktuelle Version
        con.close()
        code, fehler, cw, st = self.starten(["--db", str(self.db_pfad)])
        self.pruefe_kein_fenster(code, fehler, cw, st, "Schema-Version 4, erwartet 3")
        con = sqlite3.connect(self.db_pfad)
        self.assertEqual(con.execute("PRAGMA user_version").fetchone()[0], 4)        # unverändert
        self.assertEqual(con.execute("SELECT COUNT(*) FROM teams").fetchone()[0], 0)  # keine Teams angelegt
        con.close()

    def test_s6_localappdata_fehlt(self):
        umgebung = {k: v for k, v in os.environ.items() if k != "LOCALAPPDATA"}
        with mock.patch.dict(os.environ, umgebung, clear=True):
            code, fehler, cw, st = self.starten([])
        self.pruefe_kein_fenster(code, fehler, cw, st, "LOCALAPPDATA ist nicht gesetzt")

    def test_s7_beschaedigte_datenbankdatei(self):
        self.db_pfad.write_text("das ist keine SQLite-Datenbank " * 50, encoding="utf-8")
        code, fehler, cw, st = self.starten(["--db", str(self.db_pfad)])
        self.pruefe_kein_fenster(code, fehler, cw, st, "Datenbankdatei kann nicht geöffnet werden")
        self.assertNotIn("file is not a database", fehler)          # kein interner SQLite-Text

    def test_unerwarteter_fehler_beim_vorbereiten(self):
        with mock.patch.object(app.MappingVerwaltung, "oeffnen", side_effect=ValueError(GEHEIM)):
            code, fehler, cw, st = self.starten(["--db", str(self.db_pfad)])
        self.pruefe_kein_fenster(code, fehler, cw, st, app.UNERWARTET)
        self.assertNotIn(GEHEIM, fehler)
        self.assertIn("Unerwarteter Fehler beim Vorbereiten", fehler)       # protokolliert, ohne Details

    def test_s10_fehler_in_webview_start(self):
        st = mock.Mock(side_effect=RuntimeError(GEHEIM))
        code, fehler, cw, _ = self.starten(["--db", str(self.db_pfad)], start=st)
        self.assertEqual(code, 1)
        self.assertIn("wurde wegen eines Fehlers beendet", fehler)
        self.assertNotIn(GEHEIM, fehler)
        self.assertNotIn("Traceback", fehler)
        cw.assert_called_once()

    def test_debug_zeigt_details(self):
        st = mock.Mock(side_effect=RuntimeError(GEHEIM))
        code, fehler, _, _ = self.starten(["--db", str(self.db_pfad), "--debug"], start=st)
        self.assertEqual(code, 1)
        self.assertIn("Traceback", fehler)
        self.assertIn(GEHEIM, fehler)

    def test_als_skript_startfehler_ohne_fenster(self):
        # echter Prozess: Pfad-Ergänzung für «python src/dozent/app.py», Startfehler vor jedem Fenster
        umgebung = dict(os.environ, OneDrive=str(self.ordner), PYTHONIOENCODING="utf-8",
                        LOCALAPPDATA=str(self.appdaten))
        p = subprocess.run([sys.executable, "-B", str(APP_PY), "--db", str(self.ordner / "dozent.db")],
                           capture_output=True, text=True, encoding="utf-8", env=umgebung, timeout=60)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("OneDrive ist nicht erlaubt", p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        hilfe = subprocess.run([sys.executable, "-B", str(APP_PY), "--help"], capture_output=True, text=True,
                               encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"), timeout=60)
        self.assertEqual(hilfe.returncode, 0, hilfe.stderr)
        self.assertIn("--db PFAD", hilfe.stdout)


# ------------------------------------------------------------------ S8, S9: Fenster und Schliessen

class TestFenster(Basis):
    def test_s8_fenster_mit_richtiger_api(self):
        erstellt = {}
        original = app.vorbereiten

        def vorbereiten(pfad):
            erstellt["ergebnis"] = original(pfad)
            return erstellt["ergebnis"]
        with mock.patch.object(app, "vorbereiten", vorbereiten):
            code, _, cw, st = self.starten(["--db", str(self.db_pfad)])
        self.assertEqual(code, 0)
        cw.assert_called_once()
        args, kwargs = cw.call_args
        api = erstellt["ergebnis"][1]
        self.assertEqual(args, ("Transferarbeit Gebäudeautomation",))
        self.assertIs(kwargs["js_api"], api)
        self.assertEqual(Path(kwargs["url"]), WEB / "index.html")
        self.assertTrue(Path(kwargs["url"]).is_file())
        self.assertEqual((kwargs["width"], kwargs["height"], kwargs["min_size"], kwargs["text_select"],
                          kwargs["maximized"]), (1280, 800, (1024, 700), True, True))
        self.assertIs(api._fenster, cw.return_value)                 # privat gesetzt, nach dem Erstellen
        self.assertFalse([n for n in vars(api) if not n.startswith("_")])
        st.assert_called_once_with(debug=False)

    def test_fenster_maximiert_mit_bisheriger_konfiguration(self):
        _, api, _ = app.vorbereiten(self.db_pfad)
        fenster = mock.Mock(name="fenster")
        cw = mock.Mock(return_value=fenster)
        with mock.patch.object(webview, "create_window", cw), \
                mock.patch.object(DozentenApi, "_fenster_setzen", autospec=True) as setzen:
            self.assertIs(app.fenster_erstellen(api), fenster)
        cw.assert_called_once_with("Transferarbeit Gebäudeautomation", url=str(WEB / "index.html"), js_api=api,
                                   width=1280, height=800, min_size=(1024, 700), text_select=True, maximized=True,
                                   confirm_close=True, localization={"global.quitConfirmation": app.SCHLIESSEN_TEXT})
        setzen.assert_called_once_with(api, fenster)

    def test_s14_schliessschutz(self):
        # O-5b-1: Rückfrage beim Schliessen (immer), deutscher Text über die Fenster-Lokalisierung
        self.assertEqual(app.SCHLIESSEN_TEXT, "Dozenten-Anwendung schliessen? Ungespeicherte Änderungen gehen verloren.")
        self.assertIs(app.FENSTER_OPTIONEN["confirm_close"], True)
        self.assertEqual(app.FENSTER_OPTIONEN["localization"], {"global.quitConfirmation": app.SCHLIESSEN_TEXT})
        code, _, cw, st = self.starten(["--db", str(self.db_pfad)])
        self.assertEqual(code, 0)
        kwargs = cw.call_args.kwargs
        self.assertEqual((kwargs["confirm_close"], kwargs["localization"]["global.quitConfirmation"]),
                         (True, app.SCHLIESSEN_TEXT))
        st.assert_called_once_with(debug=False)                    # keine globale Änderung der Lokalisierung

    def test_fenster_wird_vor_start_gesetzt(self):
        _, api, _ = app.vorbereiten(self.db_pfad)
        reihenfolge = []
        cw = mock.Mock(side_effect=lambda *a, **k: reihenfolge.append("create_window") or "FENSTER")
        with mock.patch.object(webview, "create_window", cw), \
                mock.patch.object(DozentenApi, "_fenster_setzen", lambda s, f: reihenfolge.append(("setzen", f))):
            app.fenster_erstellen(api)
        self.assertEqual(reihenfolge, ["create_window", ("setzen", "FENSTER")])

    def test_s9_kontrolliertes_schliessen(self):
        threads_vorher = set(threading.enumerate())
        code, fehler, _, st = self.starten(["--db", str(self.db_pfad)])
        self.assertEqual(code, 0)
        st.assert_called_once()
        self.assertIn("Fenster geschlossen.", fehler)
        self.assertEqual(set(threading.enumerate()) - threads_vorher, set())
        os.replace(self.db_pfad, self.ordner / "verschoben.db")       # gelingt nur ohne offene Verbindung

    def test_pywebview_logging_ohne_traceback(self):
        self.starten(["--db", str(self.db_pfad)])
        for h in logging.getLogger("pywebview").handlers:
            self.assertIsInstance(h.formatter, app._OhneTraceback)
        record = logging.LogRecord("pywebview", logging.ERROR, __file__, 1, "Fehler im Dialog", None, None)
        try:
            raise RuntimeError(GEHEIM)
        except RuntimeError:
            record.exc_info = sys.exc_info()
        text = app._OhneTraceback("[pywebview] %(message)s").format(record)
        self.assertEqual(text, "[pywebview] Fehler im Dialog")


# ------------------------------------------------------------------ S11, S12: Weboberfläche statisch

class TestWeboberflaeche(unittest.TestCase):
    def setUp(self):
        self.html = (WEB / "index.html").read_text(encoding="utf-8")
        self.js = (WEB / "app.js").read_text(encoding="utf-8")
        self.css = (WEB / "style.css").read_text(encoding="utf-8")

    def test_s11_verweise_und_verbotene_muster(self):
        self.assertIn('<script src="app.js" defer></script>', self.html)
        self.assertIn('<link rel="stylesheet" href="style.css">', self.html)
        for datei in re.findall(r'(?:src|href)="([^"]+)"', self.html):
            self.assertTrue((WEB / datei).is_file(), datei)
        self.assertNotIn("<script>", self.html)                         # keine Inline-Skripte
        for name, inhalt in (("index.html", self.html), ("app.js", self.js), ("style.css", self.css)):
            for muster in VERBOTEN + ("http://", "https://", "@import", "url("):
                self.assertNotIn(muster, inhalt, f"{muster} in {name}")
        self.assertIn("<title>Transferarbeit Gebäudeautomation</title>", self.html)
        self.assertIn(">Transferarbeit Gebäudeautomation</h1>", self.html)
        for id_ in ("vorlagen", "teams", "hauptbereich", "meldungen", "btn-aktualisieren"):
            self.assertIn(f'id="{id_}"', self.html)
        self.assertIn('data-aktion="aktualisieren" disabled', self.html)  # vor pywebviewready gesperrt

    def test_s11_sichere_darstellung(self):
        # dynamische Inhalte nur über createElement/textContent/replaceChildren (Hilfsfunktion neu())
        self.assertIn("element.textContent = String(text)", self.js)
        self.assertIn("replaceChildren", self.js)
        for muster in ("innerText =", ".src =", ".href =", "setAttribute(\"on", "setAttribute('on"):
            self.assertNotIn(muster, self.js, muster)

    def test_s12_api_namen_existieren(self):
        namen = set(re.findall(r'aufrufen\("([a-z_]+)"', self.js))
        self.assertEqual(namen, {"stammdaten", "vorlagen_liste", "teams_uebersicht", "vorlage_laden",    # 5b-1
                                 "pruefen", "vorlage_speichern", "vorlage_loeschen",                     # 5b-2
                                 "team_mapping_laden", "vergleich",                                      # 5c-1
                                 "team_mapping_speichern", "team_mapping_loeschen",                      # 5c-2
                                 "zuweisen_vorschau",                                                    # 5c-3a
                                 "vorlage_zuweisen",                                                     # 5c-3b
                                 "export_vorlage", "export_team",                                        # 5d-1
                                 "import_lesen", "import_uebernehmen",                                   # 5d-2
                                 "statusfenster_oeffnen"})                                               # AP14
        oeffentlich = {n for n in dir(DozentenApi) if not n.startswith("_")}
        self.assertLessEqual(namen, oeffentlich)
        self.assertEqual(set(re.findall(r"pywebview\.api\.([a-z_]+)", self.js)), {"stammdaten"})

    def test_5d2_import_einstieg_und_vorschau(self):
        def rumpf(name):
            return re.search(r"(?:async )?function " + name + r"\([^)]*\) \{(.*?)\n\}", self.js, re.S).group(1)
        code = re.sub(r"//[^\n]*", "", self.js)            # nur Programmcode, ohne Kommentare
        # import_lesen genau zweimal (5d-3a): je genau einmal im Team-Import (mit der Teamnummer aus dem Einstieg)
        # und im Vorlagen-Import – kein weiterer Aufruf an anderer Stelle
        self.assertEqual(code.count('aufrufen("import_lesen"'), 2)
        einstieg = rumpf("importAusTeamAktion")
        self.assertEqual(einstieg.count('aufrufen("import_lesen"'), 1)
        self.assertIn('aufrufen("import_lesen", "team", team)', einstieg)
        self.assertEqual(rumpf("vorlageImportAktion").count('aufrufen("import_lesen"'), 1)
        # ungespeicherte Änderungen: ausdrückliche Rückfrage VOR dem Dialog, Abbrechen ohne Dialog (F-5d2-1)
        self.assertIn('frage("Ungespeicherte Änderungen verwerfen?", "Änderungen verwerfen und Import fortsetzen"', einstieg)
        self.assertLess(einstieg.index("frage("), einstieg.index('aufrufen("import_lesen"'))
        self.assertLess(einstieg.index("if (!weiter)"), einstieg.index('aufrufen("import_lesen"'))
        # Zielteam steht vor dem Dialog fest und wird angezeigt
        self.assertLess(einstieg.index('meldung("Importdatei für " + teamTitel(team'), einstieg.index('aufrufen("import_lesen"'))
        # Dialog abgebrochen (null) und Fehler werden unterschieden; Einstieg über die Belegt-Sperre
        self.assertIn("if (antwort.daten === null)", einstieg)
        self.assertIn("mitSperre(() => importAusTeamAktion(team))", rumpf("importKnopfErstellen"))
        # L4: Vorschau-Antwort in keiner Import-Funktion verändern (keine Zuweisung an Felder, kein delete/assign/Spread)
        import_code = "".join(rumpf(f) for f in IMPORT_FUNKTIONEN)
        self.assertNotRegex(import_code, r"\bvorschau\.[\w.]+\s*=(?!=)|\bantwort\.daten(\.[\w.]+)?\s*=(?!=)")
        self.assertNotRegex(import_code, r"\bdelete\s|Object\.assign\(|\.\.\.\w|JSON\.(parse|stringify)")
        self.assertNotIn(".daten.daten", code)
        self.assertNotIn("importVorschau.vorschau.", code)       # gespeicherte Vorschau wird nicht verändert
        # Häkchen genau nach den von Python verlangten Bestätigungen; «Importieren» anfangs gesperrt
        anzeigen = rumpf("importVorschauAnzeigen")
        self.assertIn("for (const bestaetigung of vorschau.bestaetigungen)", anzeigen)
        self.assertIn('importieren.dataset.gesperrt = "ja";', anzeigen)
        self.assertIn("mitSperre(importUebernehmenAktion)", anzeigen)
        # Vergleich «Bisher»/«Import»; Standardbeschriftung «Teamkopie»/«Vorlage» unverändert
        self.assertIn('{ bisher: "Bisher", neu: "Import"', self.js)
        self.assertIn('{ bisher: "Teamkopie", neu: "Vorlage",', self.js)
        self.assertIn("vergleichTabelle(u, VERGLEICH_IMPORT)", anzeigen)
        self.assertIn("const tabelle = vergleichTabelle(u);", rumpf("vergleichAnzeigen"))
        self.assertIn("const tabelle = vergleichTabelle(u);", rumpf("zuweisenTeamBlock"))
        # Hinweis L6 und «übernommen wird der angezeigte Inhalt»
        self.assertIn("keinen Vorlagenbezug mehr", anzeigen)
        self.assertIn("dieser Bezug geht verloren", anzeigen)
        self.assertIn("Übernommen wird der angezeigte Inhalt", anzeigen)

    def test_5d2_import_uebernahme_abgesichert(self):
        def rumpf(name):
            return re.search(r"(?:async )?function " + name + r"\([^)]*\) \{(.*?)\n\}", self.js, re.S).group(1)
        code = re.sub(r"//[^\n]*", "", self.js)
        # import_uebernehmen genau zweimal (5d-3b): je genau einmal im Team-Import (importUebernehmenAktion) und im
        # Vorlagen-Import (vorlageImportUebernehmenAktion), jeweils nur nach der Abschlussrückfrage
        self.assertEqual(code.count("import_uebernehmen"), 2)
        uebernahme = rumpf("importUebernehmenAktion")
        self.assertEqual(uebernahme.count("import_uebernehmen"), 1)
        self.assertEqual(rumpf("vorlageImportUebernehmenAktion").count("import_uebernehmen"), 1)
        aufruf = ('aufrufen("import_uebernehmen", "team", vorschau.daten, team, erwarteteVersion, ersetzen,\n'
                  '                                 verwerfen, anderesTeam)')
        self.assertIn(aufruf, uebernahme)
        self.assertLess(uebernahme.index("await frage("), uebernahme.index('aufrufen("import_uebernehmen"'))
        self.assertIn('"Importieren", zusatz))) {', uebernahme)            # nur bei ausdrücklichem OK weiter
        # vorschau.daten: genau zweimal im ganzen Programm – je einmal als unverändertes Argument der beiden Aufrufe
        self.assertEqual(code.count("vorschau.daten"), 2)
        self.assertEqual(uebernahme.count("vorschau.daten"), 1)
        self.assertEqual(rumpf("vorlageImportUebernehmenAktion").count("vorschau.daten"), 1)
        self.assertIn("const iv = zustand.importVorschau;", uebernahme)
        self.assertIn("const vorschau = iv.vorschau;", uebernahme)
        self.assertIn("const team = iv.team;", uebernahme)
        # Version nur aus der Vorschau; Bestätigungen nur verlangt UND gesetzt; nichts wird automatisch angehakt
        self.assertIn("const bestehend = vorschau.bestehend;", uebernahme)
        self.assertIn("const erwarteteVersion = bestehend ? bestehend.version : 0;", uebernahme)
        self.assertIn("const gesetzt = (b) => vorschau.bestaetigungen.includes(b) && importBestaetigt(b);", uebernahme)
        for flag, name in (("ersetzen", "ersetzen"), ("verwerfen", "unterschiede_verwerfen"), ("anderesTeam", "anderes_team")):
            self.assertIn(f'const {flag} = gesetzt("{name}");', uebernahme)
        self.assertIn("return !!box && box.checked === true;", rumpf("importBestaetigt"))
        self.assertNotRegex("".join(rumpf(f) for f in IMPORT_FUNKTIONEN), r"\.checked\s*=(?!=)")
        # Freigabe nur mit allen Häkchen und nicht nach einem Fehler; nach Fehler keine Wiederholung
        freigabe = rumpf("importFreigabeAktualisieren")
        self.assertIn("iv.vorschau.bestaetigungen.every(importBestaetigt)", freigabe)
        self.assertIn("const frei = alle && !iv.verbraucht;", freigabe)
        self.assertIn("if (!iv || iv.verbraucht) return;", uebernahme)
        self.assertIn("if (iv) iv.verbraucht = true;", rumpf("importFehlerAnzeigen"))
        # Fehleranzeige wird abgewartet: die Belegt-Sperre (mitSperre) bleibt bis zu ihrem Abschluss aktiv
        self.assertRegex(uebernahme, r"if \(!antwort\.ok\) \{\n    await importFehlerAnzeigen\(antwort\);[^\n]*\n    return;\n  \}")
        self.assertNotRegex(uebernahme, r"(?<!await )importFehlerAnzeigen\(")
        self.assertIn("async function importFehlerAnzeigen(antwort)", self.js)
        # Erfolgsmeldung nennt «kein Vorlagenbezug» nur, wenn Python «ohne_vorlage» meldet
        self.assertIn('const ohneVorlage = status && status.status === "ohne_vorlage";', uebernahme)

    def test_g52d_manipulierte_vorschau_statisch(self):
        """G52d (statisch): keine Veränderung der Vorschau-Daten, keine Umgehung der Bestätigungen in der GUI."""
        def rumpf(name):
            return re.search(r"(?:async )?function " + name + r"\([^)]*\) \{(.*?)\n\}", self.js, re.S).group(1)
        code = re.sub(r"//[^\n]*", "", self.js)
        # Dateiinhalt wird nirgends gelesen oder verändert – weder vorschau.daten.<feld> noch indizierter Zugriff
        self.assertNotRegex(code, r"vorschau\.daten\s*[.\[]")
        self.assertNotRegex(code, r"importVorschau\.vorschau\.daten")
        # Bestätigungstexte genau für die drei Bestätigungen, die Python kennt
        texte = re.search(r"const IMPORT_BESTAETIGUNG_TEXT = \{(.*?)\n\};", self.js, re.S).group(1)
        self.assertEqual(set(re.findall(r"^  (\w+):", texte, re.M)), {"anderes_team", "ersetzen", "unterschiede_verwerfen"})
        # Flags ausschliesslich aus den gesetzten Häkchen – nicht aus Anzeigewerten (team_datei, Dateiname, Herkunft)
        uebernahme = rumpf("importUebernehmenAktion")
        for zeile in re.findall(r"const (?:ersetzen|verwerfen|anderesTeam) = [^;]+;", uebernahme):
            self.assertRegex(zeile, r'= gesetzt\("\w+"\);$', zeile)
        # Schreibende Aufrufe nur in genau der zuständigen Aktion – kein alternativer Weg an den Bestätigungen vorbei
        # (import_uebernehmen seit 5d-3b zweimal: Team-Import und Vorlagen-Import, je in der eigenen Aktion)
        for api_name, funktionen in (("import_uebernehmen", ("importUebernehmenAktion", "vorlageImportUebernehmenAktion")),
                                     ("team_mapping_speichern", ("teamSpeichernAktion",)),
                                     ("team_mapping_loeschen", ("teamLoeschenAktion",)),
                                     ("vorlage_zuweisen", ("zuweisenAusfuehrenAktion",))):
            self.assertEqual(code.count(f'aufrufen("{api_name}"'), len(funktionen), api_name)
            for funktion in funktionen:
                self.assertEqual(rumpf(funktion).count(f'aufrufen("{api_name}"'), 1, (api_name, funktion))
        self.assertEqual(set(re.findall(r"pywebview\.api\.([a-z_]+)", self.js)), {"stammdaten"})

    def test_5d3a_vorlagen_import_einstieg_und_vorschau(self):
        """5d-3a (Kapitel 12.10): Einstieg, Schaltfläche und Vorschau nur lesend; keine Übernahme."""
        def rumpf(name):
            return re.search(r"(?:async )?function " + name + r"\([^)]*\) \{(.*?)\n\}", self.js, re.S).group(1)
        code = re.sub(r"//[^\n]*", "", self.js)
        neu_code = "".join(rumpf(f) for f in VORLAGE_IMPORT_FUNKTIONEN)
        vorschau_code = "".join(rumpf(f) for f in VORLAGE_IMPORT_VORSCHAU)
        # import_lesen nur «vorlage», ohne Zielteam, genau einmal im Einstieg; Einstieg und Vorschau ohne Übernahme
        einstieg = rumpf("vorlageImportAktion")
        self.assertIn('aufrufen("import_lesen", "vorlage")', einstieg)
        self.assertEqual(vorschau_code.count("aufrufen("), 1)
        self.assertNotIn("import_uebernehmen", vorschau_code)
        # Rückfrage bei ungespeicherten Änderungen VOR dem Dialog; Abbrechen ohne Dialog (O-5d3-2)
        self.assertIn('frage("Ungespeicherte Änderungen verwerfen?", "Änderungen verwerfen und Import fortsetzen"', einstieg)
        self.assertLess(einstieg.index("if (!weiter)"), einstieg.index('aufrufen("import_lesen"'))
        self.assertLess(einstieg.index("vorlageImportVerwerfen(editor)"), einstieg.index('aufrufen("import_lesen"'))
        self.assertIn("if (antwort.daten === null)", einstieg)
        # L4: Vorschau-Antwort nie verändern, Dateiinhalt (vorschau.daten) nie lesen; Häkchen nie setzen
        self.assertNotRegex(neu_code, r"\bvorschau\.[\w.]+\s*=(?!=)|\bantwort\.daten(\.[\w.]+)?\s*=(?!=)")
        # (Spread nur der DOM-Liste «inhalt» an hauptbereichSetzen; kein Spread von Vorschau, Antwort oder Daten)
        self.assertNotRegex(neu_code, r"\bdelete\s|Object\.assign\(|\.\.\.\s*(vorschau|antwort|daten|vi)\b|"
                                      r"JSON\.(parse|stringify)")
        self.assertEqual(re.findall(r"\.\.\.\s*\w+", neu_code), ["...inhalt"])
        self.assertNotIn("vorschau.daten", vorschau_code)
        self.assertNotIn(".daten.daten", neu_code)
        self.assertNotRegex(neu_code, r"\.checked\s*=(?!=)")
        self.assertNotRegex(neu_code, r"\.name\s*=(?!=)")                    # kein Umbenennen (O-5d-3)
        self.assertIn("return !!box && box.checked === true;", rumpf("vorlageImportBestaetigt"))
        # Fälle nur aus den Vorschau-Feldern; K hat Vorrang und erzeugt weder Häkchen noch «Importieren»
        anzeigen = rumpf("vorlageImportVorschauAnzeigen")
        self.assertIn('const fall = konflikt ? "K" : b ? "E" : "N";', anzeigen)
        self.assertLess(anzeigen.index('if (fall !== "K") {'), anzeigen.index("for (const bestaetigung of vorschau.bestaetigungen)"))
        self.assertLess(anzeigen.index('if (fall !== "K") {'), anzeigen.index('knopf("Importieren"'))
        self.assertEqual(anzeigen.count('knopf("Importieren"'), 1)
        self.assertIn('importieren.dataset.gesperrt = "ja";', anzeigen)
        self.assertIn("vergleichTabelle(u, VERGLEICH_IMPORT)", anzeigen)
        self.assertIn("for (const nummer of b.teams)", anzeigen)            # betroffene Teams (L5)
        for text in ("Wird als neue Vorlage angelegt (Version 1, ohne Beschreibung).", "Die bisherige Beschreibung "
                     "bleibt erhalten.", "Die Vorlage wird von keinem Team verwendet.", "die Datei wird nicht umbenannt",
                     "Übernommen wird der angezeigte Inhalt"):
            self.assertIn(text, anzeigen)
        texte = re.search(r"const VORLAGE_IMPORT_BESTAETIGUNG_TEXT = \{(.*?)\n\};", self.js, re.S).group(1)
        self.assertEqual(set(re.findall(r"^  (\w+):", texte, re.M)), {"ersetzen"})
        freigabe = rumpf("vorlageImportFreigabeAktualisieren")
        self.assertIn("vi.vorschau.bestaetigungen.every(vorlageImportBestaetigt)", freigabe)
        # Zustand vorlage_import wird beim Verlassen aufgeräumt; «Abbrechen» zur vorherigen Auswahl
        setzen = rumpf("hauptbereichSetzen")
        self.assertIn('if (zustandName !== "vorlage_import") {', setzen)
        self.assertIn("zustand.vorlageImport = null;", setzen)
        self.assertIn("vorlageImportZurueck()", einstieg)
        abbrechen = rumpf("vorlageImportAbbrechenAktion")
        self.assertIn("teamLaden(ziel.team)", abbrechen)
        self.assertIn("vorlageLaden(ziel.vorlage)", abbrechen)
        # Schaltfläche (12.4 Punkt 1): eine Erzeugungsstelle, Duplikatschutz, unmittelbar nach «Neu», data-aktion,
        # Belegt-Sperre; Aufruf genau einmal und nur in start() nach der Startsperre und vor sperreSetzen()
        self.assertEqual(code.count('"btn-vorlage-import"'), 2)            # Prüfung und Zuweisung der ID
        self.assertEqual(code.count('b.id = "btn-vorlage-import";'), 1)
        einfuegen = rumpf("vorlageImportKnopfEinfuegen")
        self.assertLess(einfuegen.index('if (el("btn-vorlage-import")) return;'), einfuegen.index("knopf("))
        self.assertIn('const neuKnopf = el("btn-neu");', einfuegen)
        self.assertIn('knopf("Importieren …", "vorlage-import")', einfuegen)
        self.assertIn("mitSperre(vorlageImportAktion)", einfuegen)
        self.assertIn("neuKnopf.after(b);", einfuegen)
        self.assertEqual(code.count("vorlageImportKnopfEinfuegen("), 2)      # Definition und genau ein Aufruf
        self.assertEqual(code.count("vorlageImportKnopfEinfuegen();"), 1)
        start = rumpf("start")
        self.assertLess(start.index("if (zustand.bereit) return;"), start.index("vorlageImportKnopfEinfuegen()"))
        self.assertLess(start.index("vorlageImportKnopfEinfuegen()"), start.index("sperreSetzen();"))
        self.assertIn("#btn-neu { margin-left: auto; }", self.css)
        html = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("btn-vorlage-import", html)
        self.assertNotIn("Importieren", html)

    def test_5d3b_vorlagen_import_uebernahme_abgesichert(self):
        """5d-3b (Kapitel 12.10): genau eine Übernahme mit unveränderten Vorschau-Daten; Verbrauch nach Fehler."""
        def rumpf(name):
            return re.search(r"(?:async )?function " + name + r"\([^)]*\) \{(.*?)\n\}", self.js, re.S).group(1)
        code = re.sub(r"//[^\n]*", "", self.js)
        uebernahme = re.sub(r"//[^\n]*", "", rumpf("vorlageImportUebernehmenAktion"))
        # genau ein neuer Aufruf, mit vorschau.daten unverändert, ohne Zielteam, nur nach der Abschlussrückfrage
        aufruf = 'aufrufen("import_uebernehmen", "vorlage", vorschau.daten, null, erwarteteVersion, ersetzen)'
        self.assertEqual(code.count(aufruf), 1)
        self.assertEqual(uebernahme.count("aufrufen("), 1)
        self.assertIn(aufruf, uebernahme)
        self.assertLess(uebernahme.index("await frage("), uebernahme.index(aufruf))
        self.assertIn('"Importieren",\n                    zusatz))) {', uebernahme)   # nur bei ausdrücklichem OK
        # vorschau.daten: nur dieses eine Argument – kein Lesen, Kopieren, Serialisieren oder Zusammensetzen
        self.assertEqual(uebernahme.count("vorschau.daten"), 1)
        self.assertNotRegex(code, r"vorschau\.daten\s*[.\[]")
        self.assertNotRegex(uebernahme, r"\bdelete\s|Object\.assign\(|\.\.\.|JSON\.(parse|stringify)|structuredClone")
        self.assertNotRegex(uebernahme, r"\bvorschau\.[\w.]+\s*=(?!=)")
        # Version ausschliesslich aus der Vorschau (neu: 0); «ersetzen» nur aus dem gesetzten Häkchen
        self.assertIn("const vorschau = vi.vorschau;", uebernahme)
        self.assertIn('const bestehend = vi.fall === "E" ? vorschau.bestehend : null;', uebernahme)
        self.assertIn("const erwarteteVersion = bestehend ? bestehend.version : 0;", uebernahme)
        self.assertEqual(re.findall(r"const erwarteteVersion = [^;]+;", uebernahme),
                         ["const erwarteteVersion = bestehend ? bestehend.version : 0;"])
        self.assertIn("const gesetzt = (b) => vorschau.bestaetigungen.includes(b) && vorlageImportBestaetigt(b);",
                      uebernahme)
        self.assertEqual(re.findall(r"const ersetzen = [^;]+;", uebernahme), ['const ersetzen = gesetzt("ersetzen");'])
        self.assertNotRegex("".join(rumpf(f) for f in VORLAGE_IMPORT_FUNKTIONEN), r"\.checked\s*=(?!=)")
        # Fall K und verbrauchte Vorschau: keine Übernahme
        self.assertIn('if (!vi || vi.verbraucht || vi.fall === "K") return;', uebernahme)
        self.assertLess(uebernahme.index('vi.fall === "K") return;'), uebernahme.index(aufruf))
        # Fehler: Vorschau verbraucht, Anzeige abgewartet, «Datei erneut wählen …» erst danach sichtbar
        fehler = rumpf("vorlageImportFehlerAnzeigen")
        self.assertIn("if (vi) vi.verbraucht = true;", fehler)
        self.assertIn("if (erneut) erneut.hidden = false;", fehler)
        self.assertRegex(uebernahme, r"if \(!antwort\.ok\) \{\n    await vorlageImportFehlerAnzeigen\(antwort\);[^\n]*"
                                     r"\n    return;\n  \}")
        self.assertNotRegex(uebernahme, r"(?<!await )vorlageImportFehlerAnzeigen\(")
        self.assertIn("async function vorlageImportFehlerAnzeigen(antwort)", self.js)
        self.assertIn("const frei = alle && !vi.verbraucht;", rumpf("vorlageImportFreigabeAktualisieren"))
        anzeigen = rumpf("vorlageImportVorschauAnzeigen")
        self.assertIn("erneut.hidden = true;", anzeigen)
        self.assertIn("erneut.addEventListener(\"click\", () => mitSperre(vorlageImportAktion));", anzeigen)
        self.assertNotIn("verbraucht = false", fehler + uebernahme)
        # Erfolg: Listen neu laden, importierte Vorlage öffnen, betroffene Teams aus der frisch geladenen Vorlage
        self.assertLess(uebernahme.index("await ladeListen();"), uebernahme.index("await vorlageLaden(name)"))
        self.assertIn("const betroffen = zustand.editor ? zustand.editor.teams : [];", uebernahme)
        self.assertEqual(uebernahme.count('"Beschreibung bleibt erhalten."'), 1)     # Erfolgsmeldung beim Ersetzen
        # Team-Import aus 5d-2: Wortlaut unverändert
        teile = [re.search(r"\nconst IMPORT_BESTAETIGUNG_TEXT = \{.*?\n\};", self.js, re.S).group(0)]
        teile += [re.search(r"\n(?:async )?function " + n + r"\([^)]*\) \{.*?\n\}", self.js, re.S).group(0)
                  for n in TEAM_IMPORT_TEILE]
        self.assertEqual(hashlib.sha256("".join(teile).encode("utf-8")).hexdigest(), TEAM_IMPORT_SHA256)

    def test_g59a_vorlagen_import_daten_statisch(self):
        """G59a (statisch, 5d-3c): Die GUI liest und verändert die Vorschau-Daten beim Vorlagen-Import nie (A5)."""
        def rumpf(name):
            return re.search(r"(?:async )?function " + name + r"\([^)]*\) \{(.*?)\n\}", self.js, re.S).group(1)
        neu_code = re.sub(r"//[^\n]*", "", "".join(rumpf(f) for f in VORLAGE_IMPORT_FUNKTIONEN))
        # vorschau.daten genau einmal – als unverändertes Argument des einzigen Übernahme-Aufrufs
        self.assertEqual(re.findall(r"\bvorschau\.daten\b", neu_code), ["vorschau.daten"])
        self.assertIn('aufrufen("import_uebernehmen", "vorlage", vorschau.daten, null, erwarteteVersion, ersetzen)',
                      neu_code)
        # Dateiinhalt (vorschau.daten bzw. antwort.daten.daten): kein Lesen von Feldern oder Indizes, kein Zuweisen,
        # kein Aliasieren oder Entpacken, keine Kopie. (antwort.daten selbst ist die Vorschau-Antwort von Python.)
        self.assertNotRegex(neu_code, r"vorschau\.daten\s*[.\[]|\.daten\.daten\b|\bvorschau\s*\[")
        self.assertNotRegex(neu_code, r"\bdaten\s*=(?!=)|=\s*vorschau\.daten\b|\[\s*[\"']daten[\"']\s*\]")
        self.assertNotRegex(neu_code, r"\{[^{}]*\bdaten\b[^{}]*\}\s*=")
        self.assertNotRegex(neu_code, r"\bantwort\.daten(\.[\w.]+)?\s*=(?!=)|\bvorschau\.[\w.]+\s*=(?!=)")
        self.assertNotRegex(neu_code, r"JSON\.(parse|stringify)|structuredClone|Object\.(assign|entries|keys|values)\(")
        # die Vorschau-Antwort wird nur als Ganzes gespeichert, nie zusammengesetzt
        self.assertIn("zustand.vorlageImport = { vorschau: vorschau, verbraucht: false, zurueck: zurueck, fall: fall };",
                      neu_code)
        # keine API-Änderung: nur die bekannten öffentlichen Methoden (S12)
        self.assertLessEqual(set(re.findall(r'aufrufen\("([a-z_]+)"', neu_code)), {"import_lesen", "import_uebernehmen"})

    def test_5d1_export(self):
        def rumpf(name):
            return re.search(r"(?:async )?function " + name + r"\([^)]*\) \{(.*?)\n\}", self.js, re.S).group(1)
        # Keine Dateipfade in der Oberfläche: kein Pfad-Bezeichner, keine Laufwerks-, file:- oder Benutzerpfade
        code = re.sub(r"//[^\n]*", "", self.js)            # nur Programmcode, ohne Kommentare
        for muster in (r"\bpfad\b", r"\bpath\b", r"[A-Za-z]:\\", r"file:", r"\\Users", r"/Users/"):
            self.assertNotRegex(code, re.compile(muster, re.I), muster)
        # Export nur über aufrufen() mit Name bzw. Teamnummer aus dem Editor – nie mit einem Pfad
        export = rumpf("exportAktion")
        self.assertIn('aufrufen("export_team", editor.team)', export)
        self.assertIn('aufrufen("export_vorlage", editor.name)', export)
        self.assertEqual(len(re.findall(r'aufrufen\("export_', self.js)), 2)
        # Erfolg, Abbruch (null) und Fehler werden unterschieden
        self.assertIn("if (!antwort.ok)", export)
        self.assertIn("if (d === null)", export)
        # L3: gesperrt bei ungespeicherten Änderungen (Schaltfläche und zusätzlich in der Aktion)
        self.assertIn('exportKnopf.dataset.gesperrt = wert ? "ja" : "nein";', rumpf("geaendertSetzen"))
        self.assertIn("if (editor.geaendert)", export)
        self.assertIn("Bitte zuerst speichern oder Änderungen verwerfen.", self.js)
        self.assertIn("mitSperre(exportAktion)", rumpf("exportElemente"))

    def test_5c3_zuweisen_vorschau_und_senden(self):
        def rumpf(name):
            return re.search(r"(?:async )?function " + name + r"\([^)]*\) \{(.*?)\n\}", self.js, re.S).group(1)
        self.assertIn('aufrufen("zuweisen_vorschau", name, teams)', rumpf("zuweisenVorschauAktion"))
        # 5c-3b: genau ein Aufruf von vorlage_zuweisen – nur nach der Abschlussrückfrage, nur mit zuweisenZiele()
        self.assertEqual(self.js.count('aufrufen("vorlage_zuweisen"'), 1)
        senden = rumpf("zuweisenAusfuehrenAktion")
        self.assertIn("const { ziele, nichtGesendet } = zuweisenZiele();", senden)
        self.assertIn('aufrufen("vorlage_zuweisen", vorschau.vorlage, ziele)', senden)
        self.assertLess(senden.index("frage("), senden.index('aufrufen("vorlage_zuweisen"'))
        self.assertIn("if (ziele.length === 0) return;", senden)
        # «Zuweisen» nur mit bestätigten Teams frei; Klick über die Belegt-Sperre
        self.assertIn('zuweisen.dataset.gesperrt = ziele.length > 0 ? "nein" : "ja";', rumpf("zuweisenSendenAktualisieren"))
        self.assertIn("mitSperre(zuweisenAusfuehrenAktion)", rumpf("zuweisenVorschauAnzeigen"))
        # Erfolg nur pro Team aus daten.ergebnisse – nie aus antwort.ok allein; Fehlertexte nicht ausgewertet
        auswerten = rumpf("zuweisenErgebnisAuswerten")
        self.assertIn("e.ok === true && Number.isInteger(e.version)", auswerten)
        self.assertIn('art: "keine_antwort"', auswerten)
        self.assertIn("treffer.length === 1", auswerten)
        self.assertNotRegex(auswerten + rumpf("zuweisenGesamt") + rumpf("zuweisenErgebnisAnzeigen"),
                            r"fehler\.(includes|indexOf|match|startsWith|search)|RegExp|/\^")
        self.assertIn('zeilen.length > 0 && zahl("erfolgreich") === zeilen.length', rumpf("zuweisenGesamt"))
        # Erneuter Versuch nur für nicht erfolgreiche Teams; keiner bei gelöschter Vorlage (F0)
        anzeigen = rumpf("zuweisenErgebnisAnzeigen")
        self.assertIn('["fehlgeschlagen", "unerwartet", "keine_antwort"].includes(z.art)', anzeigen)
        self.assertLess(anzeigen.index("if (!vorlageVorhanden)"), anzeigen.index("knopfErneut"))
        # Ziele: Versionen nur aus der Vorschau; Bestätigungen nur über die Häkchen, alle verlangten nötig
        ziele = rumpf("zuweisenZiele")
        self.assertIn("erwartete_version: t.erwartete_version", ziele)
        self.assertIn("erwartete_vorlagenversion: vorschau.vorlagenversion", ziele)
        self.assertIn('ersetzen: bestaetigt("ersetzen"), unterschiede_verwerfen: bestaetigt("unterschiede_verwerfen")',
                      ziele)
        self.assertIn("!t.bestaetigungen.every(bestaetigt)", ziele)
        self.assertIn("box.checked === true", ziele)
        # Häkchen genau nach den von Python verlangten Bestätigungen
        self.assertIn("for (const bestaetigung of t.bestaetigungen)", rumpf("zuweisenTeamBlock"))
        # Einstieg aus dem Vorlagen-Editor nur nach Rückfrage bei ungespeicherten Änderungen
        self.assertIn("verwerfenErlaubt()", rumpf("zuweisenAusVorlageAktion"))
        # gemeinsame Vergleichstabelle
        self.assertIn("const tabelle = vergleichTabelle(u);", rumpf("vergleichAnzeigen"))
        self.assertIn("const tabelle = vergleichTabelle(u);", rumpf("zuweisenTeamBlock"))

    def test_5c2_teamkopie_schreiben_geschuetzt(self):
        def rumpf(name):
            return re.search(r"(?:async )?function " + name + r"\([^)]*\) \{(.*?)\n\}", self.js, re.S).group(1)
        # Speichern und Löschen nur mit der geladenen Version aus zustand.editor.version, nie unter 1
        speichern, loeschen = rumpf("teamSpeichernAktion"), rumpf("teamLoeschenAktion")
        for text in (speichern, loeschen):
            self.assertIn("const version = zustand.editor.version;", text)
            self.assertIn("if (!geladeneVersionGueltig(version)) return;", text)
        self.assertIn('aufrufen("team_mapping_speichern", team, daten, version)', speichern)
        self.assertIn('aufrufen("team_mapping_loeschen", team, version)', loeschen)
        self.assertLess(loeschen.index("frage("), loeschen.index('aufrufen("team_mapping_loeschen"'))
        self.assertIn("Ungespeicherte Änderungen gehen ebenfalls verloren.", loeschen)
        self.assertIn("Number.isInteger(version) && version >= 1", rumpf("geladeneVersionGueltig"))
        # Neu laden / Verwerfen nur nach Rückfrage bei ungespeicherten Änderungen
        self.assertIn("verwerfenErlaubt()", rumpf("teamNeuLadenAktion"))
        # Konflikt: Versionskonflikt oder (nur beim Löschen) genau «Team n hat kein Mapping.»
        konflikt = rumpf("teamKonflikt")
        self.assertIn('art === "versionskonflikt"', konflikt)
        self.assertIn('aktion === "loeschen" && art === "datenbank" && antwort.fehler === "Team " + team + " hat kein Mapping."',
                      konflikt)
        # Teamkopie: Prüfen mit Teamnummer; Name aus dem Zustand, keine Beschreibung
        self.assertIn('aufrufen("pruefen", daten, zustand.editor.team)', self.js)
        self.assertIn("daten: { name: zustand.editor.name, zuordnungen: zuordnungen }, beschreibung: null", self.js)
        # Vorlagen-Editor unverändert an seine Aktionen gebunden
        for bindung in ("mitSperre(speichernAktion)", "mitSperre(loeschenAktion)", "mitSperre(verwerfenAktion)",
                        "mitSperre(neuLadenAktion)", "mitSperre(teamSpeichernAktion)", "mitSperre(teamLoeschenAktion)"):
            self.assertIn(bindung, self.js)

    def test_5c1_teamansicht_nur_lesend(self):
        # Teams über eine Schaltfläche in der Teamzelle wählbar (O-5c-8), gesperrt wie alle Aktionen
        self.assertIn('knopf(null, "team-auswahl", "team-knopf")', self.js)
        self.assertIn("b.disabled = zustand.belegt > 0 || !zustand.bereit;", self.js)
        self.assertIn("mitSperre(() => teamWaehlen(eintrag.team))", self.js)
        rumpf = re.search(r"async function teamWaehlen\([^)]*\) \{(.*?)\n\}", self.js, re.S).group(1)
        self.assertIn("verwerfenErlaubt()", rumpf)
        # Aufrufe späterer Etappen (5c-4, 5d-2 ff.) kommen noch nicht vor
        for name in ("vorlage_uebernehmen", "auf_vorlage_zuruecksetzen"):
            self.assertNotIn(name, self.js, name)
        # Vorlage und Teamkopie klar gekennzeichnet; Vergleich als aufklappbarer Bereich (O-5c-7)
        self.assertIn('kennzeichen("vorlage")', self.js)
        self.assertIn('kennzeichen("team")', self.js)
        self.assertIn('neu("details", null, "vergleich")', self.js)
        self.assertIn(".team-knopf", self.css)
        self.assertIn(".kennzeichen-team", self.css)

    def test_s13_statusspalte_ohne_flex(self):
        regeln = re.findall(r"([^{}]+)\{([^}]*)\}", re.sub(r"/\*.*?\*/", "", self.css, flags=re.S))
        status_regeln = {sel.strip(): body for sel, body in regeln if re.search(r"\.status(?![-\w])", sel)}
        self.assertTrue(status_regeln, "keine Regeln für .status gefunden")
        for selektor, body in status_regeln.items():
            self.assertNotRegex(body, r"display\s*:\s*flex", selektor)
        self.assertIn(".teams td.status", status_regeln)
        self.assertRegex(status_regeln[".teams td.status"], r"text-indent\s*:\s*-1\.3em")
        self.assertRegex(status_regeln[".status .symbol"], r"display\s*:\s*inline-block")

    def test_s15_dialoge_und_editor(self):
        # Rückfragen nur über HTML-<dialog> («Abbrechen» als Standard), nie über Browser-Dialoge
        self.assertIn('<dialog id="dialog"', self.html)
        self.assertRegex(self.html, r'id="dialog-abbrechen" value="abbrechen" autofocus')
        self.assertIn('id="dialog-ok" value="ok"', self.html)
        for muster in ("window.confirm", "confirm(", "alert(", "prompt("):
            self.assertNotIn(muster, self.js, muster)
        self.assertIn("dialog.showModal()", self.js)
        self.assertIn('id="btn-neu" data-aktion="neu" disabled', self.html)
        # Beschreibung ohne maxlength (O-5b-6), Name bestehender Vorlagen nur lesbar (O-5b-4)
        self.assertNotIn("maxlength", self.js + self.html)
        self.assertNotIn("maxLength", self.js)
        self.assertIn("name.readOnly = !!vorlage", self.js)
        # Speichern/Löschen mit der geladenen Version, neue Vorlage mit Version 0
        self.assertIn('zustand.editor.modus === "neu" ? 0 : zustand.editor.version', self.js)
        self.assertIn('aufrufen("vorlage_loeschen", editor.name, editor.version)', self.js)
        # Rückfrage bei ungespeicherten Änderungen vor Wechsel, Neu, Aktualisieren, Neu laden, Verwerfen
        for funktion in ("aktualisierenAktion", "vorlageWaehlen", "neuAktion", "neuLadenAktion", "verwerfenAktion"):
            rumpf = re.search(r"async function " + funktion + r"\([^)]*\) \{(.*?)\n\}", self.js, re.S).group(1)
            self.assertIn("verwerfenErlaubt()", rumpf, funktion)
        # E11 wird weiterhin vollständig geprüft
        self.assertIn('schluessel.join(",") !== "daten,fehler,ok"', self.js)
        self.assertIn("if (antwort.ok) return antwort.fehler === null;", self.js)

    def test_aufrufe_nur_nach_bereitschaft(self):
        self.assertIn('window.addEventListener("pywebviewready", start);', self.js)
        self.assertIn("!zustand.bereit", self.js)
        self.assertIn("istE11(roh)", self.js)
        self.assertIn('schluessel.join(",") !== "daten,fehler,ok"', self.js)


if __name__ == "__main__":
    unittest.main()

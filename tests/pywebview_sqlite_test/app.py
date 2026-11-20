"""
AP1.3 – Machbarkeitstest JavaScript → Python → SQLite über pywebview

Simuliert eine vereinfachte Mapping-Verwaltung (Bezeichnung → Wert).
Reiner Test: kein produktives Modul, kein endgültiges Datenmodell.

SQLite-Verbindungen werden pro Python-Aufruf geöffnet und wieder geschlossen,
weil pywebview die API-Aufrufe in eigenen Threads ausführt.

Start (manueller Test, DB in %TEMP%\\ap13_pywebview_sqlite\\):
    python tests/pywebview_sqlite_test/app.py

Manuelle Test-DB kontrolliert löschen:
    python tests/pywebview_sqlite_test/app.py --aufraeumen

Automatischer Test (wird von selbsttest.py aufgerufen):
    python tests/pywebview_sqlite_test/app.py --db <pfad> --phase 1|2 --ergebnis <json>
"""

import argparse
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import webview

HIER = Path(__file__).resolve().parent
PROJEKT_ORDNER = HIER.parents[1]
HTML_DATEI = HIER / "index.html"
MANUELLER_ORDNER = Path(tempfile.gettempdir()) / "ap13_pywebview_sqlite"
MAX_LAENGE = 100


# ------------------------------------------------------------------
# Hilfsfunktionen
# ------------------------------------------------------------------

def log(text):
    zeit = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    print(f"[{zeit}] {text}", flush=True)


def norm(pfad):
    return os.path.normcase(os.path.realpath(pfad))


def liegt_in(pfad, basis):
    p, b = norm(pfad), norm(basis)
    return p == b or p.startswith(b.rstrip("\\/") + os.sep)


def ablage_pruefen(db_pfad):
    """Bricht ab, falls die DB im Projekt oder in OneDrive liegen würde."""
    if liegt_in(db_pfad, PROJEKT_ORDNER):
        raise SystemExit(f"ABBRUCH: DB-Pfad liegt im Projektordner: {db_pfad}")
    for var in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer"):
        if os.environ.get(var) and liegt_in(db_pfad, os.environ[var]):
            raise SystemExit(f"ABBRUCH: DB-Pfad liegt in {var}: {db_pfad}")


def jetzt_utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


_zaehler_lock = threading.Lock()
verbindungen = {"geoeffnet": 0, "geschlossen": 0}


@contextmanager
def verbindung(db_pfad):
    """Eine Verbindung pro Aufruf: öffnen, verwenden, sicher schliessen."""
    con = sqlite3.connect(db_pfad, timeout=5)  # 5 s = Standardwert von sqlite3
    con.row_factory = sqlite3.Row
    with _zaehler_lock:
        verbindungen["geoeffnet"] += 1
    try:
        yield con
    finally:
        con.close()
        with _zaehler_lock:
            verbindungen["geschlossen"] += 1


def db_initialisieren(db_pfad):
    with verbindung(db_pfad) as con:
        with con:
            con.execute("""
                CREATE TABLE IF NOT EXISTS test_eintraege (
                    id          INTEGER PRIMARY KEY,
                    bezeichnung TEXT NOT NULL UNIQUE,
                    wert        TEXT NOT NULL,
                    erstellt    TEXT NOT NULL
                )
            """)


def ok(daten):
    return {"ok": True, "daten": daten}


def fehler(text):
    return {"ok": False, "fehler": text}


# ------------------------------------------------------------------
# Python-API für JavaScript (window.pywebview.api.*)
# Attribute mit "_" werden von pywebview nicht an JavaScript übergeben.
# ------------------------------------------------------------------

class Api:
    def __init__(self, db_pfad):
        self._db = str(db_pfad)
        self._aufrufe = []
        self._lock = threading.Lock()

    @contextmanager
    def _aufruf(self, methode, *args):
        eintrag = {
            "methode": methode,
            "args": list(args),
            "typen": [type(a).__name__ for a in args],
            "thread": threading.get_ident(),
            "start": time.perf_counter(),
        }
        log(f"API {methode}{tuple(args)!r} | Typen {eintrag['typen']} | Thread {eintrag['thread']}")
        try:
            yield eintrag
        finally:
            eintrag["ende"] = time.perf_counter()
            with self._lock:
                self._aufrufe.append(eintrag)

    def ping(self):
        with self._aufruf("ping") as a:
            a["ok"] = True
            return ok({
                "python": sys.version.split()[0],
                "sqlite": sqlite3.sqlite_version,
                "thread": threading.get_ident(),
            })

    def speichern(self, bezeichnung, wert):
        with self._aufruf("speichern", bezeichnung, wert) as a:
            a["ok"] = False
            if not isinstance(bezeichnung, str) or not isinstance(wert, str):
                return fehler("Bezeichnung und Wert müssen Text sein "
                              f"(erhalten: {type(bezeichnung).__name__}, {type(wert).__name__}).")
            b, w = bezeichnung.strip(), wert.strip()
            if not b:
                return fehler("Bezeichnung darf nicht leer sein.")
            if not w:
                return fehler("Wert darf nicht leer sein.")
            if len(b) > MAX_LAENGE or len(w) > MAX_LAENGE:
                return fehler(f"Bezeichnung und Wert dürfen höchstens {MAX_LAENGE} Zeichen lang sein.")
            try:
                with verbindung(self._db) as con:
                    with con:
                        neu_id = con.execute(
                            "INSERT INTO test_eintraege (bezeichnung, wert, erstellt) VALUES (?, ?, ?)",
                            (b, w, jetzt_utc())).lastrowid
                    zeile = con.execute(
                        "SELECT id, bezeichnung, wert, erstellt FROM test_eintraege WHERE id = ?",
                        (neu_id,)).fetchone()
            except sqlite3.IntegrityError as e:
                log(f"API speichern: IntegrityError: {e}")
                if "UNIQUE" in str(e):
                    return fehler(f"Bezeichnung «{b}» existiert bereits.")
                return fehler("Eintrag verletzt eine Datenbankregel.")
            except sqlite3.Error as e:
                log(f"API speichern: SQLite-Fehler: {e!r}")
                a["sqlite_fehler"] = repr(e)
                return fehler(f"Datenbankfehler ({type(e).__name__}): {e}")
            daten = dict(zeile)
            a["rueckgelesen_gleich"] = daten["bezeichnung"] == b and daten["wert"] == w
            a["ok"] = True
            return ok(daten)

    def liste(self):
        with self._aufruf("liste") as a:
            try:
                with verbindung(self._db) as con:
                    zeilen = con.execute(
                        "SELECT id, bezeichnung, wert, erstellt FROM test_eintraege ORDER BY id").fetchall()
            except sqlite3.Error as e:
                a["ok"] = False
                log(f"API liste: SQLite-Fehler: {e!r}")
                return fehler(f"Datenbankfehler ({type(e).__name__}): {e}")
            a["ok"] = True
            return ok([dict(z) for z in zeilen])

    def fehler_ausloesen(self):
        """Absichtlich NICHT abgefangener Fehler (T10d)."""
        with self._aufruf("fehler_ausloesen") as a:
            a["ok"] = False
            raise RuntimeError("Absichtlicher Testfehler (T10d)")


# ------------------------------------------------------------------
# Automatischer Ablauf im Fenster (nur mit --phase)
# ------------------------------------------------------------------

class Automatik:
    def __init__(self, window, api, phase, db_pfad):
        self.w = window
        self.api = api
        self.phase = phase
        self.db = db_pfad
        self.ergebnisse = []
        self.extra = {}

    # --- Werkzeuge ---
    def js(self, ausdruck):
        return self.w.evaluate_js(ausdruck)

    def warte(self, ausdruck, sekunden=15, text=""):
        ende = time.time() + sekunden
        while time.time() < ende:
            try:
                if self.js(ausdruck):
                    return True
            except Exception:
                pass
            time.sleep(0.05)
        raise AssertionError(f"Zeitüberschreitung ({sekunden} s): {text or ausdruck}")

    def antworten(self):
        return int(self.js("document.body.dataset.antworten") or 0)

    def klick(self, knopf_id, erwartete_antworten=1):
        vorher = self.antworten()
        self.js(f"document.getElementById({json.dumps(knopf_id)}).click()")
        self.warte(f"Number(document.body.dataset.antworten) >= {vorher + erwartete_antworten}",
                   text=f"Antwort auf {knopf_id}")

    def felder(self, bezeichnung, wert):
        self.js(f"document.getElementById('bezeichnung').value = {json.dumps(bezeichnung)}")
        self.js(f"document.getElementById('wert').value = {json.dumps(wert)}")

    def meldung(self):
        return (self.js("document.getElementById('meldung').textContent"),
                self.js("document.getElementById('meldung').className"))

    def letzte_antwort(self):
        return json.loads(self.js("document.getElementById('antwort-json').textContent"))

    def tabelle(self):
        return json.loads(self.js(
            "JSON.stringify([...document.querySelectorAll('#tabelle tbody tr')]"
            ".map(tr => [...tr.cells].map(td => td.textContent)))"))

    def db_abfrage(self, sql, param=()):
        with verbindung(self.db) as con:
            return [tuple(z) for z in con.execute(sql, param).fetchall()]

    def db_anzahl(self):
        return self.db_abfrage("SELECT COUNT(*) FROM test_eintraege")[0][0]

    def letzter_aufruf(self, methode):
        return [a for a in self.api._aufrufe if a["methode"] == methode][-1]

    def test(self, nr, name, funktion):
        try:
            info = funktion()
            self.ergebnisse.append({"nr": nr, "name": name, "ok": True, "info": info})
            log(f"TEST [OK]     {nr} {name}: {info}")
        except Exception as e:
            self.ergebnisse.append({"nr": nr, "name": name, "ok": False,
                                    "info": f"{type(e).__name__}: {e}"})
            log(f"TEST [FEHLER] {nr} {name}: {type(e).__name__}: {e}")

    @staticmethod
    def pruefe(bedingung, meldung):
        if not bedingung:
            raise AssertionError(meldung)

    # --- Phase 1: T1–T11 ---
    def t1(self):
        self.warte("document.readyState === 'complete'", text="Seite geladen")
        renderer = getattr(webview, "renderer", None)
        ua = self.js("navigator.userAgent")
        self.pruefe(renderer == "edgechromium", f"Renderer {renderer}")
        self.pruefe("Edg/" in ua, f"User-Agent {ua}")
        titel = self.js("document.title")
        return f"Renderer {renderer}, Fenstertitel «{self.w.title}», HTML-Titel «{titel}»"

    def t2(self):
        vor = self.js("document.body.dataset.vorReady")
        self.pruefe(vor == "gesperrt", f"Buttons vor pywebviewready: {vor}")
        self.warte("document.body.dataset.bereit === 'ja'", text="pywebviewready")
        self.warte("Number(document.body.dataset.antworten) >= 1", text="erste Liste geladen")
        alle_aktiv = self.js("[...document.querySelectorAll('button')].every(b => !b.disabled)")
        status = self.js("document.getElementById('status').textContent")
        self.pruefe(alle_aktiv, "nicht alle Buttons aktiv")
        self.pruefe("bereit" in status, f"Status: {status}")
        return f"vor Ready: Buttons gesperrt; nach Ready: alle aktiv, Status «{status}»"

    def t3(self):
        self.klick("btn-ping")
        text, klasse = self.meldung()
        a = self.letzter_aufruf("ping")
        self.pruefe(klasse == "ok", f"Meldung: {text}")
        self.pruefe(sys.version.split()[0] in text and sqlite3.sqlite_version in text, f"Meldung: {text}")
        return f"Python-Aufruf in Thread {a['thread']}; Anzeige «{text}»"

    def t4(self):
        self.felder("Büro Licht", "0/0/1")
        self.klick("btn-speichern")
        a = self.letzter_aufruf("speichern")
        self.pruefe(a["args"] == ["Büro Licht", "0/0/1"], f"Python erhielt {a['args']!r}")
        self.pruefe(a["typen"] == ["str", "str"], f"Typen {a['typen']}")
        return f"Python erhielt {a['args']!r} mit Typen {a['typen']}"

    def t5(self):
        zeilen = self.db_abfrage(
            "SELECT id, bezeichnung, wert, erstellt FROM test_eintraege WHERE bezeichnung = ?", ("Büro Licht",))
        self.pruefe(len(zeilen) == 1, f"{len(zeilen)} Zeilen in der DB")
        zid, b, w, erstellt = zeilen[0]
        self.pruefe(w == "0/0/1" and erstellt, f"DB-Zeile {zeilen[0]}")
        return f"DB enthält (id={zid}, «{b}», «{w}», {erstellt}) – unabhängige Verbindung"

    def t6(self):
        a = self.letzter_aufruf("speichern")
        self.pruefe(a.get("rueckgelesen_gleich") is True, "Rücklesen ungleich")
        return "Python hat den Datensatz per ID zurückgelesen: identisch mit der Eingabe"

    def t7(self):
        r = self.letzte_antwort()
        self.pruefe(r.get("ok") is True, f"Antwort {r}")
        self.pruefe(set(r["daten"]) == {"id", "bezeichnung", "wert", "erstellt"}, f"Felder {r['daten']}")
        self.pruefe(r["daten"]["bezeichnung"] == "Büro Licht", f"Antwort {r}")
        return f"JS erhielt {json.dumps(r, ensure_ascii=False)}"

    def t8(self):
        text, klasse = self.meldung()
        tab = self.tabelle()
        self.pruefe(klasse == "ok" and "Büro Licht" in text, f"Meldung {klasse}: {text}")
        self.pruefe([z[1:3] for z in tab] == [["Büro Licht", "0/0/1"]], f"Tabelle {tab}")
        return f"Meldung «{text}»; Tabelle 1 Zeile"

    def t9(self):
        self.felder("Flur Licht", "0/0/3")
        self.klick("btn-speichern")
        tab = self.tabelle()
        self.pruefe([z[1] for z in tab] == ["Büro Licht", "Flur Licht"], f"Tabelle {tab}")
        self.pruefe(self.db_anzahl() == 2, f"DB-Anzahl {self.db_anzahl()}")
        return "Tabelle: Büro Licht, Flur Licht (sortiert nach ID); DB: 2 Einträge"

    def fehlerfall(self, aktion, erwartet_im_text):
        vorher = self.db_anzahl()
        aktion()
        text, klasse = self.meldung()
        r = self.letzte_antwort()
        self.pruefe(r.get("ok") is False, f"Antwort {r}")
        self.pruefe(klasse == "fehler" and erwartet_im_text in text, f"Meldung {klasse}: {text}")
        self.pruefe(self.db_anzahl() == vorher, "DB-Anzahl verändert")
        return text, r

    def t10a(self):
        def aktion():
            self.felder("   ", "0/0/5")
            self.klick("btn-speichern")
        text, _ = self.fehlerfall(aktion, "nicht leer")
        return f"Meldung «{text}»; DB unverändert"

    def t10b(self):
        def aktion():
            self.felder("Büro Licht", "0/0/9")
            self.klick("btn-speichern")
        text, _ = self.fehlerfall(aktion, "existiert bereits")
        return f"Meldung «{text}»; DB unverändert"

    def t10c(self):
        def aktion():
            vorher = self.antworten()
            self.js("void speichernAufruf(42, '0/0/9')")
            self.warte(f"Number(document.body.dataset.antworten) >= {vorher + 1}")
        text, _ = self.fehlerfall(aktion, "müssen Text sein")
        a = self.letzter_aufruf("speichern")
        self.pruefe(a["typen"] == ["int", "str"], f"Typen {a['typen']}")
        return f"Python erhielt Typen {a['typen']}; Meldung «{text}»; DB unverändert"

    def t10d(self):
        def aktion():
            self.klick("btn-fehler")
        text, r = self.fehlerfall(aktion, "Unerwarteter Python-Fehler")
        self.pruefe(r.get("unerwartet") is True, f"Antwort {r}")
        self.klick("btn-ping")
        text2, klasse2 = self.meldung()
        self.pruefe(klasse2 == "ok" and "Ping ok" in text2, f"Ping danach: {text2}")
        return f"Meldung «{text}»; danach Ping erfolgreich: «{text2}»"

    def t10e(self):
        self.felder("HTML-Test", "<b>x</b>")
        self.klick("btn-speichern")
        zelle = self.js("[...document.querySelectorAll('#tabelle tbody tr')]"
                        ".find(tr => tr.cells[1].textContent === 'HTML-Test').cells[2].textContent")
        kein_b = self.js("document.querySelector('#tabelle b') === null && document.querySelector('#meldung b') === null")
        self.pruefe(zelle == "<b>x</b>", f"Zelle {zelle!r}")
        self.pruefe(kein_b, "<b>-Element wurde erzeugt")
        return "Wert «<b>x</b>» als Text angezeigt, kein <b>-Element im DOM"

    def t11a(self):
        antworten = []
        for i in range(1, 6):
            self.felder(f"Serie {i}", f"0/1/{i}")
            self.klick("btn-speichern")
            antworten.append(self.letzte_antwort().get("ok"))
            self.klick("btn-liste")
            antworten.append(self.letzte_antwort().get("ok"))
        tab = self.tabelle()
        anzahl_db = self.db_anzahl()
        self.pruefe(all(x is True for x in antworten), f"Antworten {antworten}")
        self.pruefe(len(tab) == anzahl_db, f"Tabelle {len(tab)} ≠ DB {anzahl_db}")
        anzeige = int(self.js("document.getElementById('anzahl').textContent"))
        self.pruefe(anzeige == anzahl_db, f"Zähler {anzeige} ≠ DB {anzahl_db}")
        return f"10 Aufrufe nacheinander (5× speichern, 5× liste) alle ok; Tabelle = Zähler = DB = {anzahl_db}"

    def t11b(self):
        start_index = len(self.api._aufrufe)
        vorher = self.db_anzahl()
        self.js("document.getElementById('parallel').textContent = ''")
        self.js("document.getElementById('btn-parallel').click()")
        self.warte("document.getElementById('parallel').textContent.startsWith('Parallel:')",
                   text="parallele Aufrufe")
        r = self.letzte_antwort()
        aufrufe = [a for a in self.api._aufrufe[start_index:] if a["methode"] == "speichern"]
        threads = sorted({a["thread"] for a in aufrufe})
        # maximale Überlappung der Aufrufe (wie viele gleichzeitig aktiv waren)
        punkte = sorted([(a["start"], 1) for a in aufrufe] + [(a["ende"], -1) for a in aufrufe])
        aktiv = max_aktiv = 0
        for _, d in punkte:
            aktiv += d
            max_aktiv = max(max_aktiv, aktiv)
        fehler_texte = [x.get("fehler") for x in r if not x.get("ok")]
        self.extra["t11b"] = {"threads": threads, "max_gleichzeitig": max_aktiv,
                              "fehler": fehler_texte, "sqlite_fehler": [a.get("sqlite_fehler") for a in aufrufe if a.get("sqlite_fehler")]}
        info = (f"{sum(1 for x in r if x.get('ok'))}/5 ok; {len(threads)} verschiedene Threads; "
                f"max. {max_aktiv} Aufrufe gleichzeitig aktiv")
        self.pruefe(len(aufrufe) == 5, f"{len(aufrufe)} Aufrufe in Python registriert")
        self.pruefe(not fehler_texte, f"{info}; Fehler: {fehler_texte}")
        self.pruefe(self.db_anzahl() == vorher + 5, f"DB +{self.db_anzahl() - vorher} statt +5")
        return info

    def verbindungen_pruefen(self):
        g, z = verbindungen["geoeffnet"], verbindungen["geschlossen"]
        self.pruefe(g == z, f"geöffnet {g}, geschlossen {z}")
        return f"{g} Verbindungen geöffnet, {z} geschlossen – keine offen"

    def phase1(self):
        for nr, name, f in [
            ("T1", "Fenster starten", self.t1),
            ("T2", "pywebviewready", self.t2),
            ("T3", "JS ruft Python auf (ping)", self.t3),
            ("T4", "Python erhält Wert aus JS", self.t4),
            ("T5", "Python speichert in SQLite", self.t5),
            ("T6", "Python liest Datensatz zurück", self.t6),
            ("T7", "Rückgabe an JS", self.t7),
            ("T8", "Anzeige im Fenster", self.t8),
            ("T9", "Zweiter Datensatz", self.t9),
            ("T10a", "Fehler: leere Bezeichnung", self.t10a),
            ("T10b", "Fehler: doppelte Bezeichnung", self.t10b),
            ("T10c", "Fehler: falscher Datentyp", self.t10c),
            ("T10d", "Nicht abgefangener Python-Fehler", self.t10d),
            ("T10e", "HTML wird als Text angezeigt", self.t10e),
            ("T11a", "10 Aufrufe nacheinander", self.t11a),
            ("T11b", "5 parallele Aufrufe", self.t11b),
            ("V", "Verbindungen pro Aufruf geschlossen", self.verbindungen_pruefen),
        ]:
            self.test(nr, name, f)

    # --- Phase 2: T12 (neuer Prozess, gleiche DB) ---
    def phase2(self):
        def t12():
            self.warte("document.body.dataset.bereit === 'ja'", text="pywebviewready")
            self.warte("Number(document.body.dataset.antworten) >= 1", text="erste Liste geladen")
            self.klick("btn-liste")
            tab = self.tabelle()
            self.extra["tabelle_phase2"] = tab
            integritaet = self.db_abfrage("PRAGMA integrity_check")[0][0]
            self.extra["integrity_check"] = integritaet
            self.pruefe(integritaet == "ok", f"integrity_check {integritaet}")
            self.pruefe(len(tab) == self.db_anzahl(), "Tabelle ≠ DB")
            return f"Neuer Prozess (PID {os.getpid()}): {len(tab)} Einträge geladen; integrity_check ok"
        self.test("T12", "Persistenz nach Neustart (Anzeige)", t12)
        self.test("V", "Verbindungen pro Aufruf geschlossen", self.verbindungen_pruefen)

    def ausfuehren(self, ergebnis_datei):
        try:
            self.phase1() if self.phase == 1 else self.phase2()
        except Exception as e:
            self.ergebnisse.append({"nr": "ABBRUCH", "name": "Automatik", "ok": False, "info": repr(e)})
        finally:
            Path(ergebnis_datei).write_text(json.dumps(
                {"phase": self.phase, "pid": os.getpid(), "ergebnisse": self.ergebnisse, "extra": self.extra},
                ensure_ascii=False, indent=2), encoding="utf-8")
            self.w.destroy()


# ------------------------------------------------------------------
# Start
# ------------------------------------------------------------------

def aufraeumen():
    ziel = MANUELLER_ORDNER
    if not liegt_in(ziel, tempfile.gettempdir()) or ziel.name != "ap13_pywebview_sqlite":
        raise SystemExit(f"ABBRUCH: unerwarteter Pfad {ziel}")
    if not ziel.exists():
        log(f"Nichts zu löschen: {ziel} existiert nicht.")
        return 0
    inhalt = sorted(p.name for p in ziel.iterdir())
    try:
        shutil.rmtree(ziel)
    except PermissionError as e:
        log(f"FEHLER: {ziel} konnte nicht gelöscht werden (läuft die Anwendung noch?): {e}")
        return 1
    if ziel.exists():
        log(f"FEHLER: {ziel} existiert nach dem Löschen noch.")
        return 1
    log(f"Gelöscht: {ziel} (Inhalt: {', '.join(inhalt) or 'leer'})")
    return 0


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    p = argparse.ArgumentParser(description="AP1.3 – JavaScript → Python → SQLite")
    p.add_argument("--db", help="Pfad zur Test-DB (Standard: %%TEMP%%\\ap13_pywebview_sqlite\\test.db)")
    p.add_argument("--phase", type=int, choices=(1, 2), help="automatischer Ablauf (selbsttest.py)")
    p.add_argument("--ergebnis", help="JSON-Datei für Ergebnisse der Phase")
    p.add_argument("--aufraeumen", action="store_true", help="manuelle Test-DB kontrolliert löschen")
    args = p.parse_args()

    if args.aufraeumen:
        sys.exit(aufraeumen())

    if args.phase and not (args.db and args.ergebnis):
        p.error("--phase benötigt --db und --ergebnis")

    db_pfad = Path(args.db) if args.db else MANUELLER_ORDNER / "test.db"
    ablage_pruefen(db_pfad)
    db_pfad.parent.mkdir(parents=True, exist_ok=True)
    db_initialisieren(db_pfad)

    modus = f"automatisch, Phase {args.phase}" if args.phase else "manuell"
    log(f"Start ({modus}) | PID {os.getpid()} | Python {sys.version.split()[0]} | "
        f"SQLite {sqlite3.sqlite_version} | Hauptthread {threading.get_ident()}")
    log(f"Datenbank: {db_pfad}")

    api = Api(db_pfad)
    window = webview.create_window(
        "AP1.3 – JavaScript → Python → SQLite",
        url=str(HTML_DATEI),
        js_api=api,
        width=900,
        height=720,
    )

    if args.phase:
        automatik = Automatik(window, api, args.phase, db_pfad)
        webview.start(automatik.ausfuehren, (args.ergebnis,))
    else:
        webview.start()

    log(f"Fenster geschlossen | Verbindungen geöffnet {verbindungen['geoeffnet']}, "
        f"geschlossen {verbindungen['geschlossen']}")
    if not args.phase:
        log(f"Daten bleiben erhalten in {db_pfad}. Löschen mit: app.py --aufraeumen")


if __name__ == "__main__":
    main()

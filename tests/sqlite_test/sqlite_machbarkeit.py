"""
AP1.2 – Machbarkeitstest SQLite

Isolierter Test des Standardmoduls sqlite3 in der Projekt-venv.
Die Testdatenbank entsteht ausschliesslich in einem temporären Ordner
ausserhalb von OneDrive und wird am Ende gelöscht.

Die Tabellen (test_gruppen, test_eintraege) sind reine Testtabellen und
kein Vorgriff auf das spätere Datenmodell.

Start:
    python tests/sqlite_test/sqlite_machbarkeit.py
    python tests/sqlite_test/sqlite_machbarkeit.py --behalten   # DB für manuelle Kontrolle aufbewahren

Exit-Code: 0 = alle Tests bestanden, 1 = mindestens ein Test fehlgeschlagen
"""

import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

ERWARTETE_VENV = Path(os.path.expandvars(r"%USERPROFILE%\.venvs\transferarbeit-ga"))
PROJEKT_ORDNER = Path(__file__).resolve().parents[2]

# Wird in T2 gesetzt
tmp_ordner = None
db_pfad = None
offene_verbindungen = []


class TestFehler(Exception):
    pass


class AbsichtlicherAbbruch(Exception):
    """Wird in T4 ausgelöst, um ein Rollback zu erzwingen."""


def pruefe(bedingung, meldung):
    if not bedingung:
        raise TestFehler(meldung)


def norm(pfad):
    return os.path.normcase(os.path.realpath(pfad))


def liegt_in(pfad, basis):
    p, b = norm(pfad), norm(basis)
    return p == b or p.startswith(b.rstrip("\\/") + os.sep)


def verbinden(**kwargs):
    con = sqlite3.connect(db_pfad, **kwargs)
    con.execute("PRAGMA foreign_keys = ON")
    offene_verbindungen.append(con)
    return con


def anzahl(con, tabelle="test_eintraege"):
    return con.execute(f"SELECT COUNT(*) FROM {tabelle}").fetchone()[0]


# ------------------------------------------------------------------
# Tests
# ------------------------------------------------------------------

def t1_umgebung():
    exe = Path(sys.executable)
    details = [
        f"Python {sys.version.split()[0]}",
        f"SQLite {sqlite3.sqlite_version}",
        f"Interpreter {exe}",
    ]
    pruefe(sys.prefix != sys.base_prefix, "keine virtuelle Umgebung aktiv")
    pruefe(norm(sys.prefix) == norm(ERWARTETE_VENV),
           f"falsche venv: {sys.prefix} (erwartet {ERWARTETE_VENV})")
    pruefe(liegt_in(exe, ERWARTETE_VENV), f"Interpreter liegt nicht in {ERWARTETE_VENV}")
    pruefe(sys.version_info[:3] == (3, 14, 4), f"Python-Version {sys.version.split()[0]} statt 3.14.4")
    return " | ".join(details)


def t2_anlegen():
    global tmp_ordner, db_pfad
    tmp_ordner = Path(tempfile.mkdtemp(prefix="ap12_sqlite_"))
    db_pfad = tmp_ordner / "machbarkeit.db"

    pruefe(not liegt_in(tmp_ordner, PROJEKT_ORDNER), "Temp-Ordner liegt im Projektordner")
    for var in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer"):
        if os.environ.get(var):
            pruefe(not liegt_in(tmp_ordner, os.environ[var]), f"Temp-Ordner liegt in {var}")

    con = verbinden()
    with con:
        con.executescript("""
            CREATE TABLE test_gruppen (
                id   INTEGER PRIMARY KEY,
                name TEXT NOT NULL UNIQUE
            );
            CREATE TABLE test_eintraege (
                id        INTEGER PRIMARY KEY,
                gruppe_id INTEGER NOT NULL REFERENCES test_gruppen(id),
                text      TEXT NOT NULL,
                wert      REAL,
                zeitpunkt TEXT
            );
        """)
    tabellen = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    pruefe(tabellen == ["test_eintraege", "test_gruppen"], f"Tabellen: {tabellen}")
    pruefe(db_pfad.exists(), "DB-Datei wurde nicht erstellt")
    return f"DB: {db_pfad}"


def t3_grundfunktionen():
    con = offene_verbindungen[0]
    with con:
        gid = con.execute("INSERT INTO test_gruppen (name) VALUES (?)", ("Gruppe A",)).lastrowid
        eid = con.execute(
            "INSERT INTO test_eintraege (gruppe_id, text, wert) VALUES (?, ?, ?)",
            (gid, "Eintrag 1", 21.5)).lastrowid
    zeile = con.execute("SELECT text, wert FROM test_eintraege WHERE id = ?", (eid,)).fetchone()
    pruefe(zeile == ("Eintrag 1", 21.5), f"Lesen: {zeile}")

    with con:
        con.execute("UPDATE test_eintraege SET wert = ? WHERE id = ?", (22.0, eid))
    wert = con.execute("SELECT wert FROM test_eintraege WHERE id = ?", (eid,)).fetchone()[0]
    pruefe(wert == 22.0, f"Ändern: {wert}")

    with con:
        con.execute("DELETE FROM test_eintraege WHERE id = ?", (eid,))
    pruefe(anzahl(con) == 0, "Löschen: Eintrag noch vorhanden")

    # Platzhalter schützen vor Einschleusen von SQL
    boeser_text = "x'); DROP TABLE test_eintraege; --"
    with con:
        con.execute("INSERT INTO test_eintraege (gruppe_id, text) VALUES (?, ?)", (gid, boeser_text))
    pruefe(con.execute("SELECT text FROM test_eintraege").fetchone()[0] == boeser_text,
           "Platzhalter: Text verändert")
    with con:
        con.execute("DELETE FROM test_eintraege")
    return "INSERT, SELECT, UPDATE, DELETE mit Platzhaltern ok"


def t4_transaktionen():
    con = offene_verbindungen[0]
    gid = con.execute("SELECT id FROM test_gruppen WHERE name = 'Gruppe A'").fetchone()[0]

    with con:
        con.execute("INSERT INTO test_eintraege (gruppe_id, text) VALUES (?, 'commit')", (gid,))
    pruefe(anzahl(con) == 1, "Commit: Eintrag fehlt")

    try:
        with con:
            con.execute("INSERT INTO test_eintraege (gruppe_id, text) VALUES (?, 'rollback 1')", (gid,))
            con.execute("INSERT INTO test_eintraege (gruppe_id, text) VALUES (?, 'rollback 2')", (gid,))
            raise AbsichtlicherAbbruch()
    except AbsichtlicherAbbruch:
        pass
    pruefe(anzahl(con) == 1, f"Rollback: {anzahl(con)} statt 1 Eintrag")
    return "Commit bleibt erhalten, Rollback verwirft 2 Einträge"


def t5_regeln():
    con = offene_verbindungen[0]
    gid = con.execute("SELECT id FROM test_gruppen WHERE name = 'Gruppe A'").fetchone()[0]
    faelle = {
        "NOT NULL": ("INSERT INTO test_eintraege (gruppe_id, text) VALUES (?, NULL)", (gid,)),
        "UNIQUE": ("INSERT INTO test_gruppen (name) VALUES (?)", ("Gruppe A",)),
        "FOREIGN KEY": ("INSERT INTO test_eintraege (gruppe_id, text) VALUES (?, 'x')", (9999,)),
    }
    meldungen = []
    for name, (sql, param) in faelle.items():
        try:
            with con:
                con.execute(sql, param)
        except sqlite3.IntegrityError as fehler:
            meldungen.append(f"{name}: abgelehnt ({fehler})")
        else:
            raise TestFehler(f"{name}: Verstoss wurde NICHT abgelehnt")
    pruefe(anzahl(con) == 1, "Nach Regelverstössen falsche Anzahl")
    return "; ".join(meldungen)


def t6_persistenz():
    con = offene_verbindungen.pop(0)
    con.close()
    con = verbinden()
    offene_verbindungen.insert(0, offene_verbindungen.pop())
    pruefe(anzahl(con) == 1, "Nach Neuöffnen fehlt der Eintrag")
    pruefe(anzahl(con, "test_gruppen") == 1, "Nach Neuöffnen fehlt die Gruppe")
    text = con.execute("SELECT text FROM test_eintraege").fetchone()[0]
    pruefe(text == "commit", f"Inhalt nach Neuöffnen: {text}")
    return "Verbindung geschlossen und neu geöffnet, Daten vorhanden"


def t7_umlaute():
    con = offene_verbindungen[0]
    texte = ["Büro", "Störung", "Lüftung", "Rückspülung", "Ära", "Strasse", "Grösse 20 °C", "→ ✓"]
    with con:
        gid = con.execute("INSERT INTO test_gruppen (name) VALUES ('Umlaute')").lastrowid
        con.executemany("INSERT INTO test_eintraege (gruppe_id, text) VALUES (?, ?)",
                        [(gid, t) for t in texte])
    zurueck = [r[0] for r in con.execute(
        "SELECT text FROM test_eintraege WHERE gruppe_id = ? ORDER BY id", (gid,))]
    pruefe(zurueck == texte, f"Abweichung: {zurueck}")
    laengen = [r[0] for r in con.execute(
        "SELECT length(text) FROM test_eintraege WHERE gruppe_id = ? ORDER BY id", (gid,))]
    pruefe(laengen == [len(t) for t in texte], "SQLite zählt Zeichen anders als Python")
    return f"{len(texte)} Texte unverändert: {', '.join(texte)}"


def t8_zeitstempel():
    con = offene_verbindungen[0]
    jetzt = datetime.now(timezone.utc)
    text = jetzt.isoformat(timespec="milliseconds")
    gid = con.execute("SELECT id FROM test_gruppen WHERE name = 'Gruppe A'").fetchone()[0]
    with con:
        eid = con.execute("INSERT INTO test_eintraege (gruppe_id, text, zeitpunkt) VALUES (?, 'zeit', ?)",
                          (gid, text)).lastrowid
    gelesen = con.execute("SELECT zeitpunkt FROM test_eintraege WHERE id = ?", (eid,)).fetchone()[0]
    pruefe(isinstance(gelesen, str) and gelesen == text, f"Gelesen: {gelesen!r}")
    pruefe(datetime.fromisoformat(gelesen) == jetzt.replace(microsecond=jetzt.microsecond // 1000 * 1000),
           "Zeitpunkt nach Rückumwandlung verschieden")
    return f"ISO-Text gespeichert und zurückgelesen: {gelesen}"


def t9_threads():
    # a) Gemeinsame Verbindung aus dem Hauptthread in einem anderen Thread verwenden
    geteilt = offene_verbindungen[0]
    ergebnis = {}

    def fremder_zugriff():
        try:
            geteilt.execute("SELECT 1").fetchone()
            ergebnis["a"] = "kein Fehler"
        except sqlite3.ProgrammingError as fehler:
            ergebnis["a"] = fehler

    t = threading.Thread(target=fremder_zugriff)
    t.start()
    t.join()
    pruefe(isinstance(ergebnis.get("a"), sqlite3.ProgrammingError),
           f"Geteilte Verbindung wurde nicht abgelehnt: {ergebnis.get('a')}")

    # b) Getrennte Verbindung pro Thread
    anzahl_threads, pro_thread = 4, 25
    vorher = anzahl(geteilt)
    gid = geteilt.execute("SELECT id FROM test_gruppen WHERE name = 'Gruppe A'").fetchone()[0]
    fehler_liste = []

    def eigener_zugriff(nr):
        try:
            con = sqlite3.connect(db_pfad, timeout=5)
            try:
                con.execute("PRAGMA foreign_keys = ON")
                for i in range(pro_thread):
                    with con:
                        con.execute("INSERT INTO test_eintraege (gruppe_id, text) VALUES (?, ?)",
                                    (gid, f"thread {nr} / {i}"))
            finally:
                con.close()
        except Exception as fehler:
            fehler_liste.append(f"Thread {nr}: {fehler!r}")

    threads = [threading.Thread(target=eigener_zugriff, args=(n,)) for n in range(anzahl_threads)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    pruefe(not fehler_liste, "; ".join(fehler_liste))
    neu = anzahl(geteilt) - vorher
    pruefe(neu == anzahl_threads * pro_thread, f"{neu} statt {anzahl_threads * pro_thread} Einträge")
    return (f"a) geteilte Verbindung abgelehnt: ProgrammingError ({ergebnis['a']}) | "
            f"b) {anzahl_threads} Threads mit eigener Verbindung: {neu} Einträge, keine Fehler")


def t10_wal():
    con = offene_verbindungen[0]
    modus = con.execute("PRAGMA journal_mode = WAL").fetchone()[0]
    pruefe(modus == "wal", f"journal_mode = {modus}")

    leser = verbinden(isolation_level=None, timeout=1)
    schreiber = verbinden(isolation_level=None, timeout=1)
    gid = con.execute("SELECT id FROM test_gruppen WHERE name = 'Gruppe A'").fetchone()[0]
    vorher = anzahl(con)

    # Leser startet eine Lesetransaktion (Momentaufnahme)
    leser.execute("BEGIN")
    stand_leser = anzahl(leser)

    # Schreiber schreibt und bestätigt, während die Lesetransaktion offen ist.
    # Im klassischen Journal-Modus würde das Commit hier mit "database is locked" scheitern.
    schreiber.execute("BEGIN IMMEDIATE")
    schreiber.execute("INSERT INTO test_eintraege (gruppe_id, text) VALUES (?, 'wal')", (gid,))
    schreiber.execute("COMMIT")

    pruefe((tmp_ordner / "machbarkeit.db-wal").exists(), "WAL-Datei fehlt")
    pruefe(anzahl(leser) == stand_leser == vorher, "Leser sieht während seiner Transaktion neue Daten")
    leser.execute("COMMIT")
    pruefe(anzahl(leser) == vorher + 1, "Leser sieht nach seiner Transaktion die neuen Daten nicht")
    return ("journal_mode = wal; Schreiben + Commit während offener Lesetransaktion ok; "
            "Leser sieht konsistente Momentaufnahme, danach den neuen Eintrag")


def t11_geschwindigkeit():
    con = offene_verbindungen[0]
    n = 1000
    with con:
        gid = con.execute("INSERT INTO test_gruppen (name) VALUES ('Massendaten')").lastrowid
    start = time.perf_counter()
    with con:
        con.executemany("INSERT INTO test_eintraege (gruppe_id, text, wert) VALUES (?, ?, ?)",
                        [(gid, f"wert {i}", i * 0.5) for i in range(n)])
    dauer = (time.perf_counter() - start) * 1000
    pruefe(anzahl(con) >= n, "Einträge fehlen")
    pruefe(con.execute("SELECT COUNT(*) FROM test_eintraege WHERE gruppe_id = ?", (gid,)).fetchone()[0] == n,
           "Anzahl Massendaten falsch")
    return f"{n} Einträge in einer Transaktion: {dauer:.1f} ms (nur Orientierungswert)"


def t12_aufraeumen(behalten):
    con = offene_verbindungen[0]
    integritaet = con.execute("PRAGMA integrity_check").fetchone()[0]
    pruefe(integritaet == "ok", f"integrity_check: {integritaet}")
    gesamt = anzahl(con)

    while offene_verbindungen:
        offene_verbindungen.pop().close()

    if behalten:
        pruefe(db_pfad.exists(), "DB-Datei fehlt")
        return f"integrity_check ok, {gesamt} Einträge; DB BEHALTEN: {db_pfad}"

    shutil.rmtree(tmp_ordner)
    pruefe(not tmp_ordner.exists(), "Temp-Ordner konnte nicht gelöscht werden")
    return f"integrity_check ok, {gesamt} Einträge; alle Verbindungen geschlossen, Temp-Ordner gelöscht"


# ------------------------------------------------------------------
# Ablauf
# ------------------------------------------------------------------

def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    behalten = "--behalten" in sys.argv

    tests = [
        ("T1  Umgebung", t1_umgebung),
        ("T2  Datenbank anlegen", t2_anlegen),
        ("T3  Grundfunktionen", t3_grundfunktionen),
        ("T4  Transaktionen", t4_transaktionen),
        ("T5  Regeln (Constraints)", t5_regeln),
        ("T6  Persistenz", t6_persistenz),
        ("T7  Umlaute", t7_umlaute),
        ("T8  Zeitstempel", t8_zeitstempel),
        ("T9  Threads", t9_threads),
        ("T10 WAL", t10_wal),
        ("T11 Geschwindigkeit", t11_geschwindigkeit),
        ("T12 Aufräumen", lambda: t12_aufraeumen(behalten)),
    ]

    print("=" * 70)
    print(f"AP1.2 – SQLite-Machbarkeitstest | {datetime.now():%d.%m.%Y %H:%M:%S} | behalten={behalten}")
    print("=" * 70)

    fehler = 0
    for name, funktion in tests:
        try:
            info = funktion()
            print(f"[OK]     {name}: {info}")
        except Exception as e:
            fehler += 1
            print(f"[FEHLER] {name}: {type(e).__name__}: {e}")

    # Notfall-Aufräumen, falls T12 nicht durchgelaufen ist
    while offene_verbindungen:
        offene_verbindungen.pop().close()
    if not behalten and tmp_ordner and tmp_ordner.exists():
        shutil.rmtree(tmp_ordner, ignore_errors=True)

    print("=" * 70)
    print(f"ERGEBNIS: {len(tests) - fehler}/{len(tests)} bestanden – "
          + ("ALLE TESTS ERFOLGREICH" if fehler == 0 else f"{fehler} FEHLGESCHLAGEN"))
    sys.exit(0 if fehler == 0 else 1)


if __name__ == "__main__":
    main()

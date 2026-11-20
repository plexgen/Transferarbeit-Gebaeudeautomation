"""
AP1.3 – Automatischer Selbsttest JavaScript → Python → SQLite

Ablauf:
1. Temporären Ordner ausserhalb von OneDrive anlegen.
2. app.py als eigenen Prozess starten (Phase 1: T1–T11, Verbindungen).
3. DB-Stand nach Phase 1 unabhängig auslesen.
4. app.py als NEUEN Prozess mit derselben DB starten (Phase 2: T12).
5. Anzeige aus Phase 2 mit dem DB-Stand nach Phase 1 vergleichen.
6. Temporären Ordner löschen.

Start:
    python tests/pywebview_sqlite_test/selbsttest.py

Exit-Code: 0 = alle Tests bestanden, 1 = mindestens ein Test fehlgeschlagen
"""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from datetime import datetime
from pathlib import Path

HIER = Path(__file__).resolve().parent
APP = HIER / "app.py"
PROJEKT_ORDNER = HIER.parents[1]
ERWARTETE_VENV = Path(os.path.expandvars(r"%USERPROFILE%\.venvs\transferarbeit-ga"))
ERWARTETE_ANZAHL = 13  # Büro, Flur, HTML-Test, 5× Serie, 5× Parallel


def norm(p):
    return os.path.normcase(os.path.realpath(p))


def liegt_in(pfad, basis):
    p, b = norm(pfad), norm(basis)
    return p == b or p.startswith(b.rstrip("\\/") + os.sep)


def phase_starten(nr, db, ergebnis):
    print(f"\n--- Phase {nr}: Start von app.py als eigener Prozess ---", flush=True)
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    proc = subprocess.run(
        [sys.executable, str(APP), "--db", str(db), "--phase", str(nr), "--ergebnis", str(ergebnis)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180, env=env)
    for zeile in (proc.stdout + proc.stderr).splitlines():
        print(f"  | {zeile}")
    print(f"--- Phase {nr}: beendet, Exit-Code {proc.returncode} ---", flush=True)
    if not Path(ergebnis).exists():
        return {"ergebnisse": [{"nr": f"P{nr}", "name": "Phase", "ok": False,
                                "info": f"keine Ergebnisdatei, Exit-Code {proc.returncode}"}], "extra": {}}
    return json.loads(Path(ergebnis).read_text(encoding="utf-8"))


def db_stand(db):
    with closing(sqlite3.connect(db)) as con:
        return [[str(z[0]), z[1], z[2], z[3]] for z in con.execute(
            "SELECT id, bezeichnung, wert, erstellt FROM test_eintraege ORDER BY id")]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    print("=" * 78)
    print(f"AP1.3 – Selbsttest JavaScript → Python → SQLite | {datetime.now():%d.%m.%Y %H:%M:%S}")
    print("=" * 78)
    print(f"Interpreter: {sys.executable}")
    print(f"Python {sys.version.split()[0]} | SQLite {sqlite3.sqlite_version}")

    vorab = []
    vorab.append(("venv", norm(sys.prefix) == norm(ERWARTETE_VENV) and sys.prefix != sys.base_prefix,
                  f"sys.prefix = {sys.prefix}"))

    tmp = Path(tempfile.mkdtemp(prefix="ap13_selbsttest_"))
    db = tmp / "test.db"
    ausserhalb = not liegt_in(tmp, PROJEKT_ORDNER) and not any(
        os.environ.get(v) and liegt_in(tmp, os.environ[v])
        for v in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer"))
    vorab.append(("Ablage", ausserhalb, f"Temp-Ordner {tmp} (ausserhalb Projekt/OneDrive: {ausserhalb})"))

    ergebnisse = []
    try:
        if all(ok for _, ok, _ in vorab):
            p1 = phase_starten(1, db, tmp / "phase1.json")
            stand1 = db_stand(db)
            p2 = phase_starten(2, db, tmp / "phase2.json")
            stand2 = db_stand(db)

            ergebnisse += [dict(e, phase=1) for e in p1["ergebnisse"]]
            ergebnisse += [dict(e, phase=2) for e in p2["ergebnisse"]]

            # T12 Gesamtprüfung durch den Selbsttest (unabhängig von der Anwendung)
            tab2 = p2.get("extra", {}).get("tabelle_phase2")
            pids = (p1.get("pid"), p2.get("pid"))
            t12_ok = (tab2 == stand1 == stand2 and len(stand1) == ERWARTETE_ANZAHL and pids[0] != pids[1])
            ergebnisse.append({
                "phase": "-", "nr": "T12", "name": "Persistenz: Anzeige Phase 2 = DB nach Phase 1",
                "ok": t12_ok,
                "info": (f"PIDs {pids[0]} → {pids[1]}; DB nach Phase 1: {len(stand1)} Einträge "
                         f"(erwartet {ERWARTETE_ANZAHL}); Anzeige Phase 2: {len(tab2 or [])} Einträge; "
                         f"identisch: {tab2 == stand1}; DB unverändert durch Phase 2: {stand1 == stand2}")})
            t11b = p1.get("extra", {}).get("t11b")
            if t11b:
                print(f"\nT11b Details: Threads {t11b['threads']}, max. gleichzeitig {t11b['max_gleichzeitig']}, "
                      f"Fehler {t11b['fehler'] or 'keine'}, SQLite-Fehler {t11b['sqlite_fehler'] or 'keine'}")
            print("\nDB-Stand nach Phase 1:")
            for z in stand1:
                print(f"  {z}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        vorab.append(("Aufräumen", not tmp.exists(), f"Temp-Ordner gelöscht: {not tmp.exists()}"))

    print("\n" + "=" * 78)
    print("ERGEBNISSE")
    print("=" * 78)
    alle = [{"phase": "-", "nr": n, "name": n, "ok": ok, "info": info} for n, ok, info in vorab] + ergebnisse
    for e in alle:
        status = "[OK]    " if e["ok"] else "[FEHLER]"
        print(f"{status} P{e['phase']} {e['nr']:<9} {e['name']}: {e['info']}")
    fehler = sum(1 for e in alle if not e["ok"])
    print("=" * 78)
    print(f"ERGEBNIS: {len(alle) - fehler}/{len(alle)} Prüfungen bestanden – "
          + ("ALLE TESTS ERFOLGREICH" if fehler == 0 else f"{fehler} FEHLGESCHLAGEN"))
    sys.exit(0 if fehler == 0 else 1)


if __name__ == "__main__":
    main()

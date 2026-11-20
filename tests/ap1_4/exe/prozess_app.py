"""
AP1.4 – Testprogramm: Kindprozess aus einer EXE starten und kontrolliert beenden

Eine einzige EXE (PyInstaller, onedir, ohne Konsole) mit mehreren Betriebsarten:

  --kind --protokoll <datei> [--ignoriere-stop]
      Kleines Testprogramm (NICHT der Simulator). Meldet «BEREIT» über stdout, liest stdin.
      Bei der Zeile «stop» oder bei Ende von stdin beendet es sich mit Exit-Code 0.
      Mit --ignoriere-stop reagiert es auf nichts (simuliert ein hängendes Programm).
      Alle Ereignisse werden zusätzlich in die Protokolldatei geschrieben.

  --eltern --ergebnis <json> --ordner <ordner>
      Startet Kindprozesse aus derselben EXE (sys.executable) und prüft Start, Status,
      kontrolliertes Beenden sowie Timeout mit erzwungenem Beenden.

  --eltern-verlassen --ordner <ordner> [--ignoriere-stop]
      Startet einen Kindprozess, schreibt dessen PID und beendet sich sofort, ohne den
      Kindprozess zu stoppen (Test: Schliessen der übergeordneten Anwendung).

  --eltern-warten --ordner <ordner> [--ignoriere-stop]
      Startet einen Kindprozess und wartet, bis er von aussen hart beendet wird
      (Test: Absturz der übergeordneten Anwendung).
"""

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path


def arg(name, standard=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else standard


def jetzt():
    return time.strftime("%H:%M:%S")


# ------------------------------------------------------------------
# Kindprozess
# ------------------------------------------------------------------

def kind():
    protokoll = Path(arg("--protokoll"))
    ignorieren = "--ignoriere-stop" in sys.argv

    def notiere(text):
        with open(protokoll, "a", encoding="utf-8") as f:
            f.write(f"{jetzt()} PID {os.getpid()} {text}\n")

    notiere(f"gestartet (ignoriere-stop={ignorieren}, frozen={getattr(sys, 'frozen', False)}, "
            f"stdout={'vorhanden' if sys.stdout else 'None'}, stdin={'vorhanden' if sys.stdin else 'None'})")
    if sys.stdout:
        print(f"BEREIT {os.getpid()}", flush=True)

    if ignorieren:
        notiere("ignoriere stop und Ende von stdin")
        while True:
            time.sleep(0.5)

    grund = "Ende von stdin"
    if sys.stdin:
        for zeile in sys.stdin:
            if zeile.strip() == "stop":
                grund = "stop empfangen"
                break
    else:
        grund = "kein stdin vorhanden"
    notiere(f"{grund} – aufräumen und beenden mit Exit-Code 0")
    sys.exit(0)


# ------------------------------------------------------------------
# Elternprozess
# ------------------------------------------------------------------

def kind_starten(ordner, name, ignorieren=False):
    protokoll = Path(ordner) / f"kind_{name}.log"
    befehl = [sys.executable, "--kind", "--protokoll", str(protokoll)]
    if ignorieren:
        befehl.append("--ignoriere-stop")
    p = subprocess.Popen(befehl, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    return p, protokoll


def bereit_lesen(p, sekunden=20):
    zeile = {}
    t = threading.Thread(target=lambda: zeile.setdefault("z", p.stdout.readline().strip()), daemon=True)
    t.start()
    t.join(sekunden)
    return zeile.get("z")


def eltern():
    ordner = arg("--ordner")
    ziel = arg("--ergebnis")
    ergebnisse = []

    def test(nr, name, funktion):
        try:
            ergebnisse.append({"nr": nr, "name": name, "ok": True, "info": funktion()})
        except Exception as e:
            ergebnisse.append({"nr": nr, "name": name, "ok": False, "info": f"{type(e).__name__}: {e}"})

    zustand = {}

    def p1():
        start = time.perf_counter()
        p, log = kind_starten(ordner, "normal")
        zustand["p"], zustand["log"] = p, log
        z = bereit_lesen(p)
        dauer = (time.perf_counter() - start) * 1000
        if not z or not z.startswith("BEREIT"):
            raise AssertionError(f"keine BEREIT-Meldung: {z!r}")
        return f"Kindprozess aus derselben EXE gestartet (PID {p.pid}), «{z}» nach {dauer:.0f} ms; Befehl: {Path(sys.executable).name} --kind"

    def p2():
        p = zustand["p"]
        laeuft = p.poll() is None
        if not laeuft:
            raise AssertionError(f"Prozess bereits beendet, Exit-Code {p.returncode}")
        return "poll() = None → Prozess läuft"

    def p3():
        p = zustand["p"]
        start = time.perf_counter()
        p.stdin.write("stop\n")
        p.stdin.flush()
        rc = p.wait(timeout=5)
        dauer = (time.perf_counter() - start) * 1000
        log = Path(zustand["log"]).read_text(encoding="utf-8")
        if rc != 0 or "stop empfangen" not in log:
            raise AssertionError(f"Exit-Code {rc}, Protokoll: {log}")
        return f"«stop» über stdin → beendet nach {dauer:.0f} ms, Exit-Code {rc}; poll() danach = {p.poll()}"

    def p4():
        p, log = kind_starten(ordner, "haengt", ignorieren=True)
        z = bereit_lesen(p)
        if not z or not z.startswith("BEREIT"):
            raise AssertionError(f"keine BEREIT-Meldung: {z!r}")
        p.stdin.write("stop\n")
        p.stdin.flush()
        frist = 3
        try:
            p.wait(timeout=frist)
            raise AssertionError("Prozess hat sich trotz --ignoriere-stop beendet")
        except subprocess.TimeoutExpired:
            pass
        start = time.perf_counter()
        p.terminate()
        rc = p.wait(timeout=5)
        dauer = (time.perf_counter() - start) * 1000
        return (f"kein Ende innerhalb der Frist von {frist} s → terminate() → beendet nach {dauer:.0f} ms, "
                f"Exit-Code {rc}")

    test("P1", "Kindprozess starten", p1)
    test("P2", "Prozessstatus erkennen", p2)
    test("P3", "Kontrolliert beenden über stdin", p3)
    test("P4", "Timeout und erzwungenes Beenden", p4)

    with open(ziel, "w", encoding="utf-8") as f:
        json.dump({"eltern_pid": os.getpid(), "sys_executable": sys.executable,
                   "stdout_vorhanden": sys.stdout is not None, "ergebnisse": ergebnisse},
                  f, ensure_ascii=False, indent=2)
    sys.exit(0 if all(e["ok"] for e in ergebnisse) else 1)


def eltern_verlassen():
    ordner = arg("--ordner")
    ignorieren = "--ignoriere-stop" in sys.argv
    name = "verlassen_haengt" if ignorieren else "verlassen"
    p, _ = kind_starten(ordner, name, ignorieren)
    bereit_lesen(p)
    Path(ordner, f"{name}.pid").write_text(str(p.pid), encoding="utf-8")
    sys.exit(0)  # ohne Kindprozess zu stoppen


def eltern_warten():
    ordner = arg("--ordner")
    ignorieren = "--ignoriere-stop" in sys.argv
    name = "absturz_haengt" if ignorieren else "absturz"
    p, _ = kind_starten(ordner, name, ignorieren)
    bereit_lesen(p)
    Path(ordner, f"{name}.pid").write_text(str(p.pid), encoding="utf-8")
    while True:
        time.sleep(0.5)


def main():
    if "--kind" in sys.argv:
        kind()
    elif "--eltern" in sys.argv:
        eltern()
    elif "--eltern-verlassen" in sys.argv:
        eltern_verlassen()
    elif "--eltern-warten" in sys.argv:
        eltern_warten()
    else:
        sys.exit(2)


if __name__ == "__main__":
    main()

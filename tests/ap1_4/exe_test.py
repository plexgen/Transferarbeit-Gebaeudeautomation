"""
AP1.4 – EXE-Machbarkeitstest mit PyInstaller

1. Baut zwei Test-EXE (onedir, ohne Konsole) aus tests/ap1_4/exe/:
   - bibliotheken_app.py → prüft sqlite3, xknx, paho-mqtt, tkinter, pywebview in der EXE
   - prozess_app.py      → prüft Kindprozess-Start und -Beenden aus der EXE
2. Startet die EXE auf dem Entwicklungs-PC und wertet die Ergebnisse aus.

Alle Build-Ausgaben liegen ausserhalb von Projekt und OneDrive unter %TEMP%\\ap14_build\\.
Keine Verteilung der EXE.

Start:
    python tests/ap1_4/exe_test.py               # bauen und testen
    python tests/ap1_4/exe_test.py --aufraeumen  # Build-Ordner löschen
Exit-Code: 0 = alle Tests bestanden, 1 = mindestens ein Test fehlgeschlagen
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from importlib.metadata import version
from pathlib import Path

HIER = Path(__file__).resolve().parent
PROJEKT = HIER.parents[1]
BUILD = Path(tempfile.gettempdir()) / "ap14_build"
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")

ergebnisse = []


def norm(p):
    return os.path.normcase(os.path.realpath(p))


def liegt_in(pfad, basis):
    p, b = norm(pfad), norm(basis)
    return p == b or p.startswith(b.rstrip("\\/") + os.sep)


def notiere(nr, name, ok, info):
    ergebnisse.append((nr, name, ok, info))
    status = {True: "[OK]    ", False: "[FEHLER]", None: "[INFO]  "}[ok]
    print(f"{status} {nr:<4} {name}: {info}", flush=True)


def pid_laeuft(pid):
    out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH", "/FO", "CSV"],
                         capture_output=True, text=True, errors="replace").stdout
    return f'"{pid}"' in out


def pid_beenden(pid):
    subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)


def warte_bis(bedingung, sekunden):
    ende = time.time() + sekunden
    while time.time() < ende:
        if bedingung():
            return True
        time.sleep(0.2)
    return bedingung()


def ordnergroesse(pfad):
    dateien = [p for p in Path(pfad).rglob("*") if p.is_file()]
    return len(dateien), sum(p.stat().st_size for p in dateien) / 1024 / 1024


def bauen(skript, name):
    log = BUILD / f"{name}_build.log"
    befehl = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--windowed",
              "--name", name, "--distpath", str(BUILD / "dist"), "--workpath", str(BUILD / "work"),
              "--specpath", str(BUILD / "spec"), str(skript)]
    start = time.perf_counter()
    proc = subprocess.run(befehl, capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV)
    dauer = time.perf_counter() - start
    log.write_text(proc.stdout + proc.stderr, encoding="utf-8")
    exe = BUILD / "dist" / name / f"{name}.exe"
    warnungen = [z for z in (proc.stdout + proc.stderr).splitlines() if " WARNING: " in z]
    return proc.returncode, exe, dauer, warnungen, log


def dll_vorhanden(ordner, muster):
    return sorted({p.name for m in muster for p in Path(ordner).rglob(m)})


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--aufraeumen" in sys.argv:
        shutil.rmtree(BUILD, ignore_errors=True)
        print(f"Build-Ordner gelöscht: {BUILD} (existiert noch: {BUILD.exists()})")
        return

    print("=" * 78)
    print(f"AP1.4 – EXE-Test | Python {sys.version.split()[0]} | PyInstaller {version('pyinstaller')}")
    print(f"Build-Ordner: {BUILD}")
    print("=" * 78)

    ausserhalb = not liegt_in(BUILD, PROJEKT) and not any(
        os.environ.get(v) and liegt_in(BUILD, os.environ[v]) for v in ("OneDrive", "OneDriveCommercial"))
    notiere("E0", "Build-Ordner ausserhalb Projekt/OneDrive", ausserhalb, str(BUILD))
    if not ausserhalb:
        sys.exit(1)
    shutil.rmtree(BUILD, ignore_errors=True)
    BUILD.mkdir(parents=True)
    notiere("E1", "PyInstaller verfügbar", True, f"PyInstaller {version('pyinstaller')}, "
            f"pyinstaller-hooks-contrib {version('pyinstaller-hooks-contrib')}")

    # ---------------- Bibliotheken-EXE ----------------
    rc, exe, dauer, warn, log = bauen(HIER / "exe" / "bibliotheken_app.py", "ap14_bibliotheken")
    if rc == 0 and exe.exists():
        n, mb = ordnergroesse(exe.parent)
        dlls = dll_vorhanden(exe.parent, ["Python.Runtime.dll", "WebView2Loader.dll", "*WebView2*.dll",
                                          "_tkinter.pyd", "tcl86t.dll", "tk86t.dll", "_sqlite3.pyd", "sqlite3.dll"])
        notiere("E2", "Bibliotheken-EXE bauen", True,
                f"{dauer:.0f} s, {n} Dateien, {mb:.0f} MB, {len(warn)} Build-Warnungen; enthaltene Laufzeitdateien: {', '.join(dlls)}")
    else:
        notiere("E2", "Bibliotheken-EXE bauen", False, f"Exit-Code {rc}, siehe {log}")

    if exe.exists():
        ziel = BUILD / "bibliotheken_ergebnis.json"
        start = time.perf_counter()
        try:
            proc = subprocess.run([str(exe), "--ergebnis", str(ziel)], timeout=180, env=ENV)
            wand = time.perf_counter() - start
            daten = json.loads(ziel.read_text(encoding="utf-8")) if ziel.exists() else None
            if daten is None:
                notiere("E3", "Bibliotheken-EXE starten", False, f"keine Ergebnisdatei, Exit-Code {proc.returncode}")
            else:
                notiere("E3", "Bibliotheken-EXE starten", proc.returncode == 0,
                        f"Exit-Code {proc.returncode}, Laufzeit {wand:.1f} s (davon Tests {daten['dauer_s']} s)")
                for e in daten["ergebnisse"]:
                    notiere(e["nr"], e["name"], e["ok"], e["info"])
        except subprocess.TimeoutExpired:
            notiere("E3", "Bibliotheken-EXE starten", False, "Zeitüberschreitung 180 s")

    # ---------------- Prozess-EXE ----------------
    rc, pexe, dauer, warn, log = bauen(HIER / "exe" / "prozess_app.py", "ap14_prozess")
    if rc == 0 and pexe.exists():
        n, mb = ordnergroesse(pexe.parent)
        notiere("E4", "Prozess-EXE bauen", True, f"{dauer:.0f} s, {n} Dateien, {mb:.0f} MB, {len(warn)} Build-Warnungen")
    else:
        notiere("E4", "Prozess-EXE bauen", False, f"Exit-Code {rc}, siehe {log}")
        pexe = None

    if pexe:
        ordner = BUILD / "prozess"
        ordner.mkdir()

        # P1–P4 im Elternprozess
        ziel = ordner / "eltern_ergebnis.json"
        proc = subprocess.run([str(pexe), "--eltern", "--ergebnis", str(ziel), "--ordner", str(ordner)],
                              timeout=120, env=ENV)
        if ziel.exists():
            daten = json.loads(ziel.read_text(encoding="utf-8"))
            notiere("E5", "Eltern-EXE ausführen", proc.returncode == 0,
                    f"Exit-Code {proc.returncode}; Eltern-EXE ohne Konsole: sys.stdout vorhanden = {daten['stdout_vorhanden']}")
            for e in daten["ergebnisse"]:
                notiere(e["nr"], e["name"], e["ok"], e["info"])
        else:
            notiere("E5", "Eltern-EXE ausführen", False, f"keine Ergebnisdatei, Exit-Code {proc.returncode}")

        # P5a: Eltern beendet sich normal, ohne den Kindprozess zu stoppen
        subprocess.run([str(pexe), "--eltern-verlassen", "--ordner", str(ordner)], timeout=60, env=ENV)
        pid = int((ordner / "verlassen.pid").read_text())
        beendet = warte_bis(lambda: not pid_laeuft(pid), 10)
        log = (ordner / "kind_verlassen.log").read_text(encoding="utf-8")
        notiere("P5a", "Eltern schliesst normal (Kind ohne Stopp)", beendet and "Ende von stdin" in log,
                f"Kind PID {pid} {'hat sich selbst beendet (Ende von stdin erkannt)' if beendet else 'läuft weiter'}; "
                f"Protokoll: «{log.strip().splitlines()[-1]}»")
        if not beendet:
            pid_beenden(pid)

        # P5b: Eltern wird hart beendet (Absturz), Kind reagiert auf Ende von stdin
        eltern = subprocess.Popen([str(pexe), "--eltern-warten", "--ordner", str(ordner)], env=ENV)
        pidf = ordner / "absturz.pid"
        warte_bis(pidf.exists, 30)
        pid = int(pidf.read_text())
        eltern.kill()
        eltern.wait(10)
        beendet = warte_bis(lambda: not pid_laeuft(pid), 10)
        log = (ordner / "kind_absturz.log").read_text(encoding="utf-8")
        notiere("P5b", "Eltern wird hart beendet", beendet and "Ende von stdin" in log,
                f"Kind PID {pid} {'hat sich selbst beendet (Ende von stdin erkannt)' if beendet else 'läuft weiter'}; "
                f"Protokoll: «{log.strip().splitlines()[-1]}»")
        if not beendet:
            pid_beenden(pid)

        # P5c: Eltern schliesst, Kind hängt (reagiert nicht auf stdin) – Beobachtung
        subprocess.run([str(pexe), "--eltern-verlassen", "--ordner", str(ordner), "--ignoriere-stop"],
                       timeout=60, env=ENV)
        pid = int((ordner / "verlassen_haengt.pid").read_text())
        time.sleep(3)
        laeuft = pid_laeuft(pid)
        pid_beenden(pid)
        aufgeraeumt = warte_bis(lambda: not pid_laeuft(pid), 10)
        notiere("P5c", "Eltern schliesst, Kind hängt (Beobachtung)", None,
                f"Kind PID {pid} läuft nach Ende der Eltern-EXE {'weiter (verwaist)' if laeuft else 'nicht mehr'}; "
                f"vom Test mit taskkill beendet: {aufgeraeumt}")

    # ---------------- Zusammenfassung ----------------
    rest = [p for p in PROJEKT.rglob("*") if p.suffix in (".spec",) or p.name in ("build", "dist", "__pycache__")
            if ".git" not in p.parts]
    notiere("E6", "Keine Build-Reste im Projekt", not rest, "keine" if not rest else ", ".join(map(str, rest)))

    fehler = sum(1 for e in ergebnisse if e[2] is False)
    gezaehlt = sum(1 for e in ergebnisse if e[2] is not None)
    print("=" * 78)
    print(f"ERGEBNIS: {gezaehlt - fehler}/{gezaehlt} bestanden, {fehler} Fehler "
          f"(+{len(ergebnisse) - gezaehlt} Beobachtung)")
    print(f"Build-Ordner bleibt zur Kontrolle erhalten: {BUILD}  (löschen mit --aufraeumen)")
    sys.exit(0 if fehler == 0 else 1)


if __name__ == "__main__":
    main()

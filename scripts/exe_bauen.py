"""
Bauskript für die EXE-Programme (AP10): Dozenten-Anwendung und Bridge; seit AP13 auch der Mapping-Editor.

    python -B scripts/exe_bauen.py [--ziel ORDNER] [--nur dozent|bridge|editor]

- PyInstaller (requirements-dev.txt, 6.22.3) als onedir-Fenster-EXE ohne Konsole, wie in AP1.4 geprüft.
- Zielordner Standard: %LOCALAPPDATA%\\Temp\\transferarbeit_exe. Er muss ausserhalb von OneDrive und ausserhalb
  des Projektordners liegen (common.konfiguration.pruefe_lokaler_pfad); keine EXE und keine Build-Dateien im
  Repository.
- Ergebnis: <ziel>\\dist\\dozent\\dozent.exe, <ziel>\\dist\\bridge\\bridge.exe und (AP13)
  <ziel>\\dist\\editor\\editor.exe, Bauprotokolle in <ziel>\\protokoll.
- Die Web-Oberfläche (src/web) wird als Daten unter «web» eingebettet; dozent.app findet sie über den
  Modulpfad (in der EXE: <_internal>\\web\\index.html).
- Nach jedem Bau: Pflichtdateien vorhanden, Anzahl Dateien, Grösse, Warnungen, und Suche nach eingebetteten
  Entwicklungspfaden (Projektordner, OneDrive, Benutzerordner).

Exit-Code 0 nur, wenn alle angeforderten Builds und Nachprüfungen gelungen sind.
"""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

PROJEKT = Path(__file__).resolve().parents[1]
SRC = PROJEKT / "src"
SKRIPTE = Path(__file__).resolve().parent
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from common.konfiguration import KonfigurationsFehler, pruefe_lokaler_pfad  # noqa: E402

PROGRAMME = {
    "dozent": {"skript": SKRIPTE / "exe_dozent.py",
               "daten": [(SRC / "web", "web")],
               "pflicht": ["dozent.exe", "_internal/web/index.html", "_internal/web/app.js"]},
    "bridge": {"skript": SKRIPTE / "exe_bridge.py",
               "daten": [],
               "pflicht": ["bridge.exe"]},
    "editor": {"skript": SKRIPTE / "exe_editor.py",           # AP13
               "daten": [],
               "pflicht": ["editor.exe"]},
}


def standard_ziel():
    basis = os.environ.get("LOCALAPPDATA")
    if not basis:
        raise KonfigurationsFehler("Umgebungsvariable LOCALAPPDATA ist nicht gesetzt.")
    return Path(basis) / "Temp" / "transferarbeit_exe"


def ziel_pruefen(ziel):
    ziel = Path(ziel).resolve()
    pruefe_lokaler_pfad(ziel)
    if ziel == PROJEKT or PROJEKT in ziel.parents:
        raise KonfigurationsFehler(f"Zielordner liegt im Projektordner: {ziel}")
    return ziel


def pyinstaller_befehl(name, ziel):
    p = PROGRAMME[name]
    befehl = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--windowed",
              "--name", name, "--paths", str(SRC),
              "--distpath", str(ziel / "dist"), "--workpath", str(ziel / "work"), "--specpath", str(ziel / "spec")]
    for quelle, unterordner in p["daten"]:
        befehl += ["--add-data", f"{quelle}{os.pathsep}{unterordner}"]
    return befehl + [str(p["skript"])]


def verbotene_texte():
    """Zeichenfolgen, die nicht in den gebauten Dateien stehen sollen (Entwicklungs- und OneDrive-Pfade)."""
    texte = {str(PROJEKT), str(SRC)}
    for var in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer", "USERPROFILE"):
        if os.environ.get(var):
            texte.add(os.environ[var])
    return sorted(t for t in texte if len(t) > 3)


def pfade_suchen(ordner, texte):
    """Sucht die Texte (UTF-8 und UTF-16-LE, ohne Gross-/Kleinschreibung) in allen Dateien; liefert Treffer."""
    muster = []
    for t in texte:
        for kodierung in ("utf-8", "utf-16-le"):
            muster.append((t, t.lower().encode(kodierung)))
            muster.append((t, t.lower().replace("\\", "/").encode(kodierung)))
    treffer = set()
    for datei in ordner.rglob("*"):
        if datei.is_file():
            inhalt = datei.read_bytes().lower()
            for t, m in muster:
                if m in inhalt:
                    treffer.add((str(datei.relative_to(ordner)), t))
    return sorted(treffer)


def bauen(name, ziel, protokoll):
    befehl = pyinstaller_befehl(name, ziel)
    start = time.monotonic()
    with open(protokoll / f"bau_{name}.txt", "w", encoding="utf-8") as aus:
        aus.write("Befehl: " + subprocess.list2cmdline(befehl) + "\n\n")
        aus.flush()
        code = subprocess.run(befehl, cwd=str(ziel), stdout=aus, stderr=subprocess.STDOUT).returncode
    dauer = time.monotonic() - start
    ordner = ziel / "dist" / name
    ergebnis = {"name": name, "exit": code, "dauer_s": round(dauer, 1), "ordner": ordner}
    if code != 0 or not ordner.is_dir():
        ergebnis["ok"] = False
        return ergebnis
    dateien = [d for d in ordner.rglob("*") if d.is_file()]
    fehlend = [p for p in PROGRAMME[name]["pflicht"] if not (ordner / p).is_file()]
    warnungen = ziel / "work" / name / f"warn-{name}.txt"
    warnzeilen = [z for z in warnungen.read_text(encoding="utf-8", errors="replace").splitlines()
                  if z.startswith("missing module")] if warnungen.is_file() else []
    pfade = pfade_suchen(ordner, verbotene_texte())
    ergebnis.update(dateien=len(dateien), mb=round(sum(d.stat().st_size for d in dateien) / 2**20, 1),
                    fehlend=fehlend, fehlende_module=len(warnzeilen), pfadtreffer=pfade,
                    ok=not fehlend and not pfade)
    return ergebnis


def main(argv=None):
    p = argparse.ArgumentParser(description="EXE-Programme bauen (AP10)")
    p.add_argument("--ziel", help="Zielordner ausserhalb von OneDrive (Standard %%LOCALAPPDATA%%\\Temp\\transferarbeit_exe)")
    p.add_argument("--nur", choices=sorted(PROGRAMME), help="nur dieses Programm bauen")
    a = p.parse_args(argv)
    try:
        ziel = ziel_pruefen(a.ziel or standard_ziel())
    except KonfigurationsFehler as fehler:
        print(f"Abbruch: {fehler}", file=sys.stderr)
        return 2
    protokoll = ziel / "protokoll"
    protokoll.mkdir(parents=True, exist_ok=True)
    import PyInstaller
    print(f"AP10 – EXE bauen | Python {sys.version.split()[0]} | PyInstaller {PyInstaller.__version__}")
    print(f"Zielordner: {ziel}")
    alle_ok = True
    for name in ([a.nur] if a.nur else list(PROGRAMME)):
        e = bauen(name, ziel, protokoll)
        alle_ok &= e["ok"]
        if "dateien" not in e:
            print(f"[FEHLER] {name}: PyInstaller Exit-Code {e['exit']} nach {e['dauer_s']} s "
                  f"(Protokoll {protokoll / ('bau_' + name + '.txt')})")
            continue
        print(f"[{'OK' if e['ok'] else 'FEHLER'}] {name}: Exit-Code {e['exit']}, {e['dauer_s']} s, {e['dateien']} Dateien, "
              f"{e['mb']} MB, fehlende Pflichtdateien {e['fehlend'] or 'keine'}, "
              f"Hinweise «missing module» {e['fehlende_module']}, eingebettete Entwicklungspfade "
              f"{len(e['pfadtreffer'])}")
        for datei, text in e["pfadtreffer"][:20]:
            print(f"         Pfadtreffer: {datei} enthält {text}")
    return 0 if alle_ok else 1


if __name__ == "__main__":
    sys.exit(main())

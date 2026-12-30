"""
Startskript der Dozenten-EXE (AP10; PyInstaller onedir, Fenster-EXE ohne Konsole).

Betriebsarten – getrennt, entschieden vor jedem Import der Anwendung:

    dozent.exe [--db PFAD] [--debug]                       Dozenten-Anwendung (dozent.app.main)
    dozent.exe --modus simulator TEAM --broker … [...]     ein Hallenbad-Simulator (simulator.hallenbad.main)

Die zweite Form ruft die Dozenten-Anwendung selbst auf, wenn sie aus der EXE einen Simulator startet
(dozent.prozesse.simulator_befehl, EXE_MODUS_SIMULATOR; P3 aus AP1.4). Ein Simulator erwirbt deshalb weder die
Einzelinstanz-Sperre noch die Logdatei der Dozenten-Anwendung.

Warum ein eigenes Startskript statt einer Weiche in dozent/app.py: Die Weiche betrifft nur die EXE; im
Entwicklungsbetrieb bleiben «python src/dozent/app.py» und «python src/simulator/hallenbad.py» unverändert.

Zum Prüfen läuft das Skript auch im Entwicklungsbetrieb: python -B scripts/exe_dozent.py [--modus simulator …].
Die Daten liegen in beiden Betriebsarten unter %LOCALAPPDATA%\\Transferarbeit-GA (common.konfiguration).
"""

import os
import sys
from pathlib import Path

MODUS = "--modus"
MODUS_SIMULATOR = "simulator"
BEKANNTE_MODI = (MODUS_SIMULATOR,)
EXIT_ARGUMENTE = 2


def _suchpfad_einrichten():
    """Nur im Entwicklungsbetrieb: src/ in den Suchpfad. In der EXE sind alle Module eingebettet."""
    if not getattr(sys, "frozen", False):
        src = Path(__file__).resolve().parents[1] / "src"
        if str(src) not in sys.path:
            sys.path.insert(0, str(src))


def stroeme_sichern():
    """Fenster-EXE ohne Konsole: fehlende Standardströme (None, AP1.4) durch os.devnull ersetzen.

    Vom Dozenten gestartete Simulatoren erhalten Pipes und sind davon nicht betroffen.
    """
    for name, modus in (("stdin", "r"), ("stdout", "w"), ("stderr", "w")):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, modus, encoding="utf-8"))


def betriebsart(argv):
    """(«simulator», übrige Argumente) oder («dozent», alle Argumente). Unbekannter Modus → ValueError."""
    argv = list(argv)
    if argv and argv[0] == MODUS:
        if len(argv) < 2 or argv[1] not in BEKANNTE_MODI:
            gefunden = argv[1] if len(argv) > 1 else "(fehlt)"
            raise ValueError(f"unbekannte Betriebsart {gefunden!r}; erlaubt: {', '.join(BEKANNTE_MODI)}")
        return argv[1], argv[2:]
    return "dozent", argv


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    _suchpfad_einrichten()
    stroeme_sichern()
    try:
        art, rest = betriebsart(argv)
    except ValueError as fehler:
        print(f"Dozenten-Anwendung: {fehler}", file=sys.stderr)
        return EXIT_ARGUMENTE
    if art == MODUS_SIMULATOR:
        from simulator import hallenbad
        return hallenbad.main(rest)
    from dozent import app
    return app.main(rest)


if __name__ == "__main__":
    sys.exit(main())

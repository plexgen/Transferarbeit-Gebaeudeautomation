"""
Startskript der Bridge-EXE (AP10; PyInstaller onedir, Fenster-EXE ohne Konsole).

    bridge.exe --team N [--konfig ORDNER]

startet die Bridge mit Oberfläche – gleich wie «python -m bridge.gui --team N» (gleiche Argumente, gleiche
Prüfung von bridge.json, gleiche Exit-Codes; Startfehler zeigt die Oberfläche in einem Meldungsfenster).

Nötig ist das Skript, weil bridge/gui/__main__.py relative Importe verwendet und PyInstaller ein Startskript
ausserhalb des Pakets braucht. Die Konsolenform (python -m bridge, auch --einrichten) bleibt dem
Entwicklungsbetrieb vorbehalten.

Zum Prüfen läuft das Skript auch im Entwicklungsbetrieb: python -B scripts/exe_bridge.py --team N.
Die Daten liegen in beiden Betriebsarten unter %LOCALAPPDATA%\\Transferarbeit-GA\\bridge\\team<N>.
"""

import os
import sys
from pathlib import Path


def _suchpfad_einrichten():
    """Nur im Entwicklungsbetrieb: src/ in den Suchpfad. In der EXE sind alle Module eingebettet."""
    if not getattr(sys, "frozen", False):
        src = Path(__file__).resolve().parents[1] / "src"
        if str(src) not in sys.path:
            sys.path.insert(0, str(src))


def stroeme_sichern():
    """Fenster-EXE ohne Konsole: fehlende Standardströme (None, AP1.4) durch os.devnull ersetzen."""
    for name, modus in (("stdin", "r"), ("stdout", "w"), ("stderr", "w")):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, modus, encoding="utf-8"))


def main(argv=None):
    _suchpfad_einrichten()
    stroeme_sichern()
    from bridge.gui.__main__ import main as gui_main
    return gui_main(argv)


if __name__ == "__main__":
    sys.exit(main())

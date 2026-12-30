"""
Startskript der Editor-EXE (AP13; PyInstaller onedir, Fenster-EXE ohne Konsole, wie AP10).

    editor.exe --team N [--konfig ORDNER]

startet den Mapping-Editor der Teams – gleich wie «python -m editor --team N» (gleiche Argumente, gleicher
Teamordner, gleiche Exit-Codes; Startfehler erscheinen in einem Meldungsfenster).

Nötig ist das Skript, weil editor/__main__.py relative Importe verwendet und PyInstaller ein Startskript
ausserhalb des Pakets braucht.

Zum Prüfen läuft das Skript auch im Entwicklungsbetrieb: python -B scripts/exe_editor.py --team N.
Die Daten liegen in beiden Betriebsarten unter %LOCALAPPDATA%\\Transferarbeit-GA\\bridge\\team<N>
(derselbe Teamordner wie die Bridge).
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
    from editor.__main__ import main as editor_main
    return editor_main(argv)


if __name__ == "__main__":
    sys.exit(main())

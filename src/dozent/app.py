"""
Dozenten-Anwendung – Start (AP6, Etappe 5a: minimales GUI-Grundgerüst, Bereich «Mappings»).

Start:  python src/dozent/app.py [--db PFAD] [--debug]

Ablauf (Konzept AP6, Kapitel 3; O1, O5):
1. Datenbank öffnen über MappingVerwaltung.oeffnen(): initialisieren() → danach teams_sicherstellen()
2. DozentenApi(verwaltung) erzeugen (API aus Etappe 4, unverändert)
3. pywebview-Fenster mit dieser API erstellen, danach api._fenster_setzen(fenster)
4. webview.start() – blockiert, bis das Fenster geschlossen ist → Exit-Code 0

Fehler:
- Startfehler (Datenordner, Datenbank, Schema, beschädigte Datei) → verständliche Meldung, Exit-Code 1,
  kein Fenster.
- Unerwartete Fehler → feste, sichere Meldung, Exit-Code 1.
- Ausgabe auf der Konsole ohne Tracebacks (D5: keine separate Log-Datei; Entscheid 5a). Vollständige
  Details (Tracebacks) nur mit --debug.

AP5 (Prozessverwaltung) wird in AP6 nicht angebunden. Seit Etappe 5b-2 (bearbeitbare Vorlagen) fragt das
Fenster vor dem Schliessen nach (confirm_close).
"""

import argparse
import logging
import sqlite3
import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from common.datenbank import DatenbankFehler  # noqa: E402
from common.konfiguration import KonfigurationsFehler  # noqa: E402
from dozent.api import DozentenApi  # noqa: E402
from dozent.mappings import MappingVerwaltung  # noqa: E402

log = logging.getLogger("dozent.app")

TITEL = "Transferarbeit Gebäudeautomation"
HTML_DATEI = _SRC / "web" / "index.html"
SCHLIESSEN_TEXT = "Dozenten-Anwendung schliessen? Ungespeicherte Änderungen gehen verloren."
# maximized: auch bei 125 % Skalierung auf 1080p vollständig sichtbar (M-5a); width/height gelten nach dem
# Wiederherstellen des Fensters.
# confirm_close (5b-2, O-5b-1): Rückfrage beim Schliessen; sie erscheint immer, auch ohne Änderungen
# (bewusst akzeptiert, keine API-Änderung). Text über die fensterbezogene Lokalisierung von pywebview.
FENSTER_OPTIONEN = {"width": 1280, "height": 800, "min_size": (1024, 700), "text_select": True, "maximized": True,
                    "confirm_close": True, "localization": {"global.quitConfirmation": SCHLIESSEN_TEXT}}
EIGENE_LOGGER = ("dozent", "common")
UNERWARTET = "Unerwarteter Fehler – für Details mit --debug starten."


class _OhneTraceback(logging.Formatter):
    """Gibt nur die Meldung aus, nie einen Traceback oder Stack (Konsole ohne technische Details)."""

    def format(self, record):
        kopie = logging.makeLogRecord(record.__dict__)
        kopie.exc_info, kopie.exc_text, kopie.stack_info = None, None, None
        return super().format(kopie)


def _logging_einrichten(debug):
    format_ = "%(asctime)s %(levelname)s %(name)s: %(message)s"
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(format_, "%H:%M:%S") if debug else _OhneTraceback(format_, "%H:%M:%S"))
    for name in EIGENE_LOGGER:
        logger = logging.getLogger(name)
        for alt in [h for h in logger.handlers if getattr(h, "_dozent_app", False)]:
            logger.removeHandler(alt)
        handler._dozent_app = True
        logger.addHandler(handler)
        logger.setLevel(logging.DEBUG if debug else logging.INFO)
        logger.propagate = False
    return handler


def _pywebview_logging_anpassen(debug):
    """pywebview hat einen eigenen Konsolen-Handler; ohne --debug ebenfalls ohne Tracebacks."""
    if debug:
        return
    for handler in logging.getLogger("pywebview").handlers:
        handler.setFormatter(_OhneTraceback("[pywebview] %(message)s"))


def _startfehler_text(fehler):
    """Verständliche, sichere Meldung für einen Startfehler."""
    if isinstance(fehler, (KonfigurationsFehler, DatenbankFehler)):
        return str(fehler)                      # fachliche Meldungen aus common (verständlich formuliert)
    if isinstance(fehler, sqlite3.Error):
        return "Die Datenbankdatei kann nicht geöffnet werden (beschädigt, gesperrt oder keine Datenbank)."
    if isinstance(fehler, OSError):
        return "Der Datenordner kann nicht angelegt oder gelesen werden."
    return UNERWARTET


def vorbereiten(db_pfad=None):
    """
    Datenbank und API ohne Fenster vorbereiten.
    MappingVerwaltung.oeffnen() ruft Datenbank.initialisieren() und danach teams_sicherstellen() auf.
    Gibt (verwaltung, api, neu_angelegte_teams) zurück.
    """
    verwaltung, neu_angelegt = MappingVerwaltung.oeffnen(db_pfad)
    return verwaltung, DozentenApi(verwaltung), neu_angelegt


def fenster_erstellen(api):
    """Fenster mit der übergebenen API-Instanz; die API erhält das Fenster nur privat."""
    import webview
    fenster = webview.create_window(TITEL, url=str(HTML_DATEI), js_api=api, **FENSTER_OPTIONEN)
    api._fenster_setzen(fenster)
    return fenster


def _argumente(argv):
    parser = argparse.ArgumentParser(prog="app.py", description="Dozenten-Anwendung – Mapping-Verwaltung")
    parser.add_argument("--db", metavar="PFAD",
                        help="Datenbankdatei (Standard: %%LOCALAPPDATA%%\\Transferarbeit-GA\\dozent.db)")
    parser.add_argument("--debug", action="store_true", help="vollständige technische Details auf der Konsole")
    return parser.parse_args(argv)


def main(argv=None):
    args = _argumente(argv)
    _logging_einrichten(args.debug)
    try:
        _, api, neu_angelegt = vorbereiten(args.db)
    except Exception as fehler:
        if isinstance(fehler, (KonfigurationsFehler, DatenbankFehler, sqlite3.Error, OSError)):
            log.debug("Startfehler", exc_info=True)
        else:
            log.error("Unerwarteter Fehler beim Vorbereiten", exc_info=True)
        print(f"Dozenten-Anwendung kann nicht gestartet werden: {_startfehler_text(fehler)}", file=sys.stderr)
        return 1
    if neu_angelegt:
        log.info("Teams angelegt: %s", ", ".join(map(str, neu_angelegt)))
    try:
        import webview
        _pywebview_logging_anpassen(args.debug)
        fenster_erstellen(api)
        log.info("Fenster wird geöffnet.")
        webview.start(debug=False)
    except Exception:
        log.error("Unerwarteter Fehler in der Oberfläche", exc_info=True)
        print(f"Dozenten-Anwendung wurde wegen eines Fehlers beendet: {UNERWARTET}", file=sys.stderr)
        return 1
    log.info("Fenster geschlossen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

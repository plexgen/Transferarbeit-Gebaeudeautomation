"""
Dozenten-Anwendung – Start (AP6, Etappe 5a; erweitert in AP5.2).

Start:  python src/dozent/app.py [--db PFAD] [--debug]

Ablauf:
1. Einzelinstanz-Sperre %LOCALAPPDATA%\\Transferarbeit-GA\\dozent\\dozent.lock erwerben (AP5.2). Läuft die
   Anwendung bereits: Meldung, Exit-Code 1 – vor jedem Fenster, jeder Datenbankänderung und jedem Simulator.
2. Logdatei %LOCALAPPDATA%\\Transferarbeit-GA\\dozent\\dozent.log einrichten (S6, revidiert D5): 1 MiB,
   4 Sicherungen, UTF-8, vollständige Tracebacks, Benutzerpfade anonymisiert; INFO, mit --debug DEBUG.
3. Datenbank öffnen über MappingVerwaltung.oeffnen(): initialisieren() (ggf. Migration 1 oder 2 → 3 mit
   Sicherungskopie, AP5.3) → danach teams_sicherstellen()
4. DozentenApi mit Mapping-, Team- und Simulatorverwaltung erzeugen
5. pywebview-Fenster mit dieser API erstellen, danach api._fenster_setzen(fenster)
6. webview.start() – blockiert, bis das Fenster geschlossen ist
7. Danach (M5): alle Simulatoren geordnet herunterfahren, Ende protokollieren, Sperre freigeben → Exit-Code 0.
   Bei hartem Abbruch beendet das Job Object die Simulatoren (S3) und Windows gibt die Sperre frei.

AP5.3: Vor dem Fenster startet der MQTT-Monitor, sofern ein gültiger Broker gespeichert ist (verbindet im
Hintergrund, blockiert nicht). Nach dem Schliessen wird er vor den Simulatoren beendet; seine Nachrichten
werden verworfen.

Fehler:
- Startfehler (Datenordner, Datenbank, Schema, beschädigte Datei) → verständliche Meldung, Exit-Code 1,
  kein Fenster.
- Unerwartete Fehler → feste, sichere Meldung, Exit-Code 1.
- Konsole ohne Tracebacks (Entscheid 5a); vollständige Details in der Logdatei und mit --debug auch auf der
  Konsole.

Seit Etappe 5b-2 (bearbeitbare Vorlagen) fragt das Fenster vor dem Schliessen nach (confirm_close).

AP14 (Statusanzeige, E38): Nach dem Erstellen des Hauptfensters richtet statusanzeige_einrichten() die Lese-API und
die Fensterverwaltung des Statusfensters ein (nur mit einem echten webview.Window). Das Ereignis «closed» des
Hauptfensters schliesst ein offenes Statusfenster mit; erst dann kehrt webview.start() zurück (pywebview beendet sich
erst, wenn alle Fenster geschlossen sind). Ein Fehler dabei sperrt nur die Statusanzeige, nicht die Anwendung.
"""

import argparse
import logging
import logging.handlers
import os
import re
import sqlite3
import sys
import threading
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from common import konfiguration as konf  # noqa: E402
from common.datenbank import SCHEMA_VERSION, DatenbankFehler  # noqa: E402
from common.einzelinstanz import Einzelinstanz, InstanzBereitsAktiv  # noqa: E402
from common.konfiguration import KonfigurationsFehler  # noqa: E402
from dozent.api import DozentenApi  # noqa: E402
from dozent.mappings import MappingVerwaltung  # noqa: E402
from dozent.monitor import MqttMonitor  # noqa: E402
from dozent.prozesse import SimulatorVerwaltung  # noqa: E402
from dozent.statusanzeige import StatusApi, Statusfenster  # noqa: E402
from dozent.teams import TeamVerwaltung  # noqa: E402

log = logging.getLogger("dozent.app")

TITEL = "Transferarbeit Gebäudeautomation"
HTML_DATEI = _SRC / "web" / "index.html"
STATUS_HTML_DATEI = _SRC / "web" / "statusanzeige.html"      # AP14: gleicher Ordner wie index.html (Server-Wurzel)
SCHLIESSEN_TEXT = "Dozenten-Anwendung schliessen? Ungespeicherte Änderungen gehen verloren."
# maximized: auch bei 125 % Skalierung auf 1080p vollständig sichtbar (M-5a); width/height gelten nach dem
# Wiederherstellen des Fensters.
# confirm_close (5b-2, O-5b-1): Rückfrage beim Schliessen; sie erscheint immer, auch ohne Änderungen
# (bewusst akzeptiert, keine API-Änderung). Text über die fensterbezogene Lokalisierung von pywebview.
FENSTER_OPTIONEN = {"width": 1280, "height": 800, "min_size": (1024, 700), "text_select": True, "maximized": True,
                    "confirm_close": True, "localization": {"global.quitConfirmation": SCHLIESSEN_TEXT}}
EIGENE_LOGGER = ("dozent", "common")
DATEI_LOGGER = EIGENE_LOGGER + ("pywebview",)
UNERWARTET = "Unerwarteter Fehler – für Details mit --debug starten."
BEREITS_AKTIV = "Die Dozenten-Anwendung läuft bereits. Bitte das geöffnete Fenster verwenden."

# AP5.2: eigener Unterordner im Datenordner (Datenbank bleibt in %LOCALAPPDATA%\Transferarbeit-GA\dozent.db)
APP_UNTERORDNER = "dozent"
SPERRDATEI = "dozent.lock"
LOGDATEI = "dozent.log"
LOG_MAX_BYTES = 1024 * 1024             # S6: 1 MiB
LOG_SICHERUNGEN = 4                     # S6: dozent.log.1 … dozent.log.4
LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s [%(threadName)s]: %(message)s"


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


class _DateiFormatter(logging.Formatter):
    """
    Vollständige Meldungen mit Traceback für die Logdatei (S6) – Benutzerpfade werden ersetzt
    (Datenschutz): %LOCALAPPDATA%, %USERPROFILE% in allen Schreibweisen (\\, \\\\, /), ohne Gross/Klein.
    """

    def __init__(self, fmt=LOG_FORMAT):
        super().__init__(fmt)
        ersetzungen = []
        for variable in ("LOCALAPPDATA", "APPDATA", "TEMP", "TMP", "USERPROFILE"):
            wert = os.environ.get(variable)
            if wert and len(wert) > 3:
                ersetzungen.append((wert, f"%{variable}%"))
        heim = os.path.expanduser("~")
        if heim and heim != "~" and len(heim) > 3:
            ersetzungen.append((heim, "%USERPROFILE%"))
        muster = {}
        for pfad, ersatz in ersetzungen:
            for schreibweise in (pfad, pfad.replace("\\", "\\\\"), pfad.replace("\\", "/")):
                muster.setdefault(schreibweise.casefold(), (schreibweise, ersatz))
        teile = sorted(muster.values(), key=lambda m: len(m[0]), reverse=True)
        self._ersatz = {s.casefold(): e for s, e in teile}
        self._regex = re.compile("|".join(re.escape(s) for s, _ in teile), re.IGNORECASE) if teile else None

    def anonymisieren(self, text):
        if self._regex is None:
            return text
        return self._regex.sub(lambda m: self._ersatz[m.group(0).casefold()], text)

    def format(self, record):
        return self.anonymisieren(super().format(record))


def app_unterordner():
    """%LOCALAPPDATA%\\Transferarbeit-GA\\dozent (geprüft: lokal, nicht OneDrive, keine Netzwerkfreigabe)."""
    ordner = konf.pruefe_lokaler_pfad(konf.app_datenordner() / APP_UNTERORDNER)
    ordner.mkdir(parents=True, exist_ok=True)
    return ordner


def dateilog_einrichten(ordner, debug):
    """RotatingFileHandler (S6) für die eigenen Logger und pywebview; gibt den Handler zurück."""
    handler = logging.handlers.RotatingFileHandler(Path(ordner) / LOGDATEI, maxBytes=LOG_MAX_BYTES,
                                                   backupCount=LOG_SICHERUNGEN, encoding="utf-8")
    handler.setFormatter(_DateiFormatter())
    handler.setLevel(logging.DEBUG if debug else logging.INFO)
    handler._dozent_datei = True
    for name in DATEI_LOGGER:
        logger = logging.getLogger(name)
        for alt in [h for h in logger.handlers if getattr(h, "_dozent_datei", False)]:
            logger.removeHandler(alt)
            alt.close()
        logger.addHandler(handler)
    return handler


def dateilog_entfernen(handler):
    if handler is None:
        return
    for name in DATEI_LOGGER:
        logging.getLogger(name).removeHandler(handler)
    handler.close()


def _ausnahmen_protokollieren():
    """sys.excepthook und threading.excepthook schreiben unbehandelte Fehler ins Log (Datei mit Traceback)."""
    vorher = (sys.excepthook, threading.excepthook)

    def haupt(art, wert, spur):
        if issubclass(art, KeyboardInterrupt):
            return vorher[0](art, wert, spur)
        log.error("Unbehandelter Fehler", exc_info=(art, wert, spur))

    def thread(args):
        if issubclass(args.exc_type, SystemExit):
            return
        name = args.thread.name if args.thread is not None else "?"
        log.error("Unbehandelter Fehler im Thread %s", name, exc_info=(args.exc_type, args.exc_value,
                                                                      args.exc_traceback))

    sys.excepthook, threading.excepthook = haupt, thread
    return vorher


def _pywebview_logging_anpassen(debug):
    """pywebview hat einen eigenen Konsolen-Handler; ohne --debug ebenfalls ohne Tracebacks."""
    if debug:
        return
    for handler in logging.getLogger("pywebview").handlers:
        if getattr(handler, "_dozent_datei", False):        # AP5.2: Logdatei behält Traceback und Anonymisierung
            continue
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


def vorbereiten(db_pfad=None, simulatoren=None, monitor=None):
    """
    Datenbank und API ohne Fenster vorbereiten.
    MappingVerwaltung.oeffnen() ruft Datenbank.initialisieren() (ggf. Migration) und danach
    teams_sicherstellen() auf. Die Simulatorverwaltung startet erst auf Anforderung Prozesse; der MQTT-Monitor
    wird nur erzeugt und erst mit monitor_starten() verbunden (AP5.3).
    Gibt (verwaltung, api, neu_angelegte_teams) zurück.
    """
    verwaltung, neu_angelegt = MappingVerwaltung.oeffnen(db_pfad)
    if verwaltung.db.migriert:
        log.info("Datenbank von Schema-Version %s auf %s migriert; Sicherungskopie «%s».",
                 verwaltung.db.migriert_von, SCHEMA_VERSION, verwaltung.db.migriert)
    simulatoren = simulatoren if simulatoren is not None else SimulatorVerwaltung()
    monitor = monitor if monitor is not None else MqttMonitor()
    api = DozentenApi(verwaltung, teams=TeamVerwaltung(verwaltung.db), simulatoren=simulatoren, monitor=monitor)
    api._bekannte_topics_abgleichen()           # AP8 (Konzept 2.7): vor dem ersten Verbinden des Monitors
    return verwaltung, api, neu_angelegt


def simulatoren_herunterfahren(api):
    """M5: nach dem Schliessen des Fensters alle Simulatoren geordnet beenden und das Ergebnis protokollieren."""
    simulatoren = getattr(api, "_simulatoren", None)
    if simulatoren is None:
        return
    e = simulatoren.herunterfahren()
    if e["ok"] and e["daten"]["gestoppt"]:
        log.info("Simulatoren beendet: gestoppt %s, erzwungen %s, nicht beendet %s.", e["daten"]["gestoppt"],
                 e["daten"]["erzwungen"], e["daten"]["nicht_beendet"])
    elif not e["ok"]:
        log.error("Herunterfahren der Simulatoren fehlgeschlagen: %s", e["fehler"])


def monitor_starten(api):
    """AP5.3: Monitor mit dem gespeicherten, gültigen Broker verbinden (im Hintergrund); ohne Broker aus."""
    api._monitor_aktualisieren()


def monitor_herunterfahren(api):
    """AP5.3: Monitor trennen und Nachrichten verwerfen; Fehler nur protokollieren."""
    try:
        if not api._monitor_stoppen():
            log.warning("MQTT-Monitor: Paho-Thread wurde nicht rechtzeitig beendet (endet mit dem Prozess).")
    except Exception:
        log.error("Beenden des MQTT-Monitors fehlgeschlagen", exc_info=True)


def fenster_erstellen(api):
    """Fenster mit der übergebenen API-Instanz; die API erhält das Fenster nur privat."""
    import webview
    fenster = webview.create_window(TITEL, url=str(HTML_DATEI), js_api=api, **FENSTER_OPTIONEN)
    api._fenster_setzen(fenster)
    return fenster


def statusanzeige_einrichten(api, hauptfenster):
    """
    AP14: StatusApi und Statusfenster einrichten und an das Hauptfenster hängen. Gibt das Statusfenster zurück oder
    None, wenn die Statusanzeige nicht verfügbar ist (z. B. nachgebildetes Fenster in Tests, Fehler – nur protokolliert).
    """
    try:
        status_api = StatusApi(api._verwaltung, api._monitor, api._simulatoren)
        statusfenster = Statusfenster(status_api, STATUS_HTML_DATEI)
        if not statusfenster.haupt_einhaengen(hauptfenster):
            return None
        api._statusanzeige_setzen(statusfenster, status_api)
        return statusfenster
    except Exception:
        log.error("Statusanzeige konnte nicht eingerichtet werden – sie bleibt gesperrt", exc_info=True)
        return None


def _argumente(argv):
    parser = argparse.ArgumentParser(prog="app.py", description="Dozenten-Anwendung – Mapping-Verwaltung, Teams, Broker und Simulatoren")
    parser.add_argument("--db", metavar="PFAD",
                        help="Datenbankdatei (Standard: %%LOCALAPPDATA%%\\Transferarbeit-GA\\dozent.db)")
    parser.add_argument("--debug", action="store_true", help="vollständige technische Details auf der Konsole")
    return parser.parse_args(argv)


def main(argv=None):
    args = _argumente(argv)
    _logging_einrichten(args.debug)
    # 1. Einzelinstanz – vor Logdatei, Datenbank, Fenster und Simulatoren (eine zweite Instanz schreibt nichts)
    try:
        sperre = Einzelinstanz(app_unterordner() / SPERRDATEI).erwerben()
    except InstanzBereitsAktiv:
        print(BEREITS_AKTIV, file=sys.stderr)
        return 1
    except Exception as fehler:
        log.debug("Startfehler (Datenordner)", exc_info=True)
        print(f"Dozenten-Anwendung kann nicht gestartet werden: {_startfehler_text(fehler)}", file=sys.stderr)
        return 1
    datei_handler, hooks = None, None
    try:
        try:
            datei_handler = dateilog_einrichten(sperre.pfad.parent, args.debug)
        except OSError:
            log.warning("Logdatei kann nicht geöffnet werden – Protokoll nur auf der Konsole.")
        hooks = _ausnahmen_protokollieren()
        log.info("Dozenten-Anwendung gestartet (Schema-Version %s, Python %s).", SCHEMA_VERSION,
                 sys.version.split()[0])
        code = _ausfuehren(args)
        log.info("Dozenten-Anwendung beendet (Exit-Code %s).", code)
        return code
    finally:
        if hooks is not None:
            sys.excepthook, threading.excepthook = hooks
        dateilog_entfernen(datei_handler)
        sperre.freigeben()


def _ausfuehren(args):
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
        fenster = fenster_erstellen(api)
        statusanzeige_einrichten(api, fenster)                  # AP14
        monitor_starten(api)
        log.info("Fenster wird geöffnet.")
        webview.start(debug=False)
    except Exception:
        log.error("Unerwarteter Fehler in der Oberfläche", exc_info=True)
        print(f"Dozenten-Anwendung wurde wegen eines Fehlers beendet: {UNERWARTET}", file=sys.stderr)
        monitor_herunterfahren(api)
        simulatoren_herunterfahren(api)
        return 1
    log.info("Fenster geschlossen.")
    monitor_herunterfahren(api)
    simulatoren_herunterfahren(api)
    return 0


if __name__ == "__main__":
    sys.exit(main())

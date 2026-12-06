"""
Programmeinstieg der Bridge mit Oberfläche (AP7.5b):

    python -m bridge.gui --team N [--konfig ORDNER]          (mit «src» im Suchpfad)

Gleiche Argumente, gleicher Teamordner, gleiche Prüfung von bridge.json und gleiche Exit-Codes wie die Konsole
(python -m bridge); dafür werden deren Funktionen wiederverwendet (parser, teamordner, Konsolen-Logging,
Signalhandler, Fehlerkette). Die Konsole selbst bleibt unverändert.

Ablauf: Argumente → Teamordner → bridge.json → Einzelinstanz (AP7.7, S2: dieselbe Sperre bridge.lock im Teamordner
wie die Konsole) → Konsolen-Logging → Signale → Hauptfenster → Bridge.starten() im Hilfsthread → Tk-Ereignisschleife
→ Fenster schliessen (Rückfrage) bzw. Ctrl+C → Bridge.beenden() im Hilfsthread → Fenster schliessen → Sperre
freigeben → Signale und Logging wiederherstellen. --einrichten gibt es nur in der Konsole.

Exit-Codes: 0 regulär beendet; 1 Start-, Laufzeit- oder Shutdown-Fehler, KNX-Thread unerwartet beendet;
2 ungültige Argumente, Pfade oder bridge.json, Bridge im selben Teamordner läuft bereits; 3 inkompatible xknx-Version.
"""

import logging
import sys
import threading
import tkinter as tk
from tkinter import messagebox

from common import konfiguration as konf
from common.einzelinstanz import InstanzBereitsAktiv

from .. import einstellungen
from ..__main__ import (EXIT_FEHLER, EXIT_KONFIGURATION, EXIT_XKNX, _fehlerkette, _konsole_abschliessen,
                        _konsole_einrichten, _signale_setzen, _signale_wiederherstellen, instanz_sperren, parser,
                        teamordner)
from ..knx_kanal import KnxVersionFehler
from ..lebenszyklus import Bridge
from .fenster import TAKT_MS, BridgeFenster

log = logging.getLogger("bridge.gui")


def exit_code_fuer(fehler):
    """Exit-Code eines Startfehlers wie in der Konsole: 3 bei falscher xknx-Version, sonst 1."""
    return EXIT_XKNX if isinstance(fehler, KnxVersionFehler) else EXIT_FEHLER


def main(argv=None, *, bridge_klasse=Bridge, bridge_optionen=None, tk_fabrik=None, fragen=None, melden=None,
         konsole=None, takt_ms=TAKT_MS, nach_aufbau=None):
    """
    Programmeinstieg; gibt den Exit-Code zurück. bridge_klasse, bridge_optionen, tk_fabrik, fragen, melden,
    konsole, takt_ms und nach_aufbau(fenster) nur für Tests.
    """
    p = parser(mit_einrichten=False)
    p.prog = "python -m bridge.gui"
    try:
        args = p.parse_args(argv)
    except SystemExit as e:                                # argparse: 2 bei Fehlern, 0 bei --help
        return e.code if isinstance(e.code, int) else EXIT_KONFIGURATION
    konsole_handler, stufe_vorher = _konsole_einrichten(konsole)
    try:
        return _ausfuehren(args, bridge_klasse, bridge_optionen or {}, tk_fabrik or tk.Tk, fragen, melden, takt_ms,
                           nach_aufbau)
    finally:
        _konsole_abschliessen(konsole_handler, stufe_vorher)


def _ausfuehren(args, bridge_klasse, bridge_optionen, tk_fabrik, fragen, melden, takt_ms, nach_aufbau):
    try:
        ordner = teamordner(args.team, args.konfig)
        geladen = einstellungen.lade_einstellungen(einstellungen.pfad_bridge_json(args.team, ordner),
                                                   erwartetes_team=args.team)
    except konf.KonfigurationsFehler as e:
        log.error("Konfiguration ungültig: %s", e)
        _melden_ohne_fenster(melden, tk_fabrik, "Konfiguration ungültig", str(e))
        return EXIT_KONFIGURATION
    try:
        sperre = instanz_sperren(args.team, ordner)           # S2: vor Fenster, MQTT- und KNX-Verbindung
    except InstanzBereitsAktiv as e:
        log.error("%s", e)
        _melden_ohne_fenster(melden, tk_fabrik, "Bridge läuft bereits", str(e))
        return EXIT_KONFIGURATION
    except konf.KonfigurationsFehler as e:
        log.error("%s", e)
        _melden_ohne_fenster(melden, tk_fabrik, "Start nicht möglich", str(e))
        return EXIT_KONFIGURATION
    try:
        return _betreiben(args, geladen, ordner, bridge_klasse, bridge_optionen, tk_fabrik, fragen, melden, takt_ms,
                          nach_aufbau)
    finally:
        sperre.freigeben()


def _betreiben(args, geladen, ordner, bridge_klasse, bridge_optionen, tk_fabrik, fragen, melden, takt_ms, nach_aufbau):
    ende = threading.Event()
    signale_vorher = _signale_setzen(ende)
    root = fenster = bridge = None
    try:
        bridge = bridge_klasse(geladen.konfiguration, ordner, hinweise=geladen.hinweise, **bridge_optionen)
        root = tk_fabrik()
        log.info("Oberfläche: Tk %s, Tcl %s", root.tk.call("info", "patchlevel"), tk.TclVersion)
        fenster = BridgeFenster(root, bridge, ende=ende, fragen=fragen, melden=melden, exit_code_fuer=exit_code_fuer,
                                takt_ms=takt_ms)
        if nach_aufbau is not None:
            nach_aufbau(fenster)
        fenster.starten()
        root.mainloop()
        if fenster.exit_code is None:                      # Schleife ohne regulären Abschluss verlassen
            return _notfall_beenden(bridge, fenster)
        return fenster.exit_code
    except KeyboardInterrupt:                              # nur, wenn kein Signalhandler gesetzt werden konnte
        return _notfall_beenden(bridge, fenster, ok_code=0)
    except Exception as e:                                 # noqa: BLE001
        _fehlerkette("Unerwarteter Fehler der Oberfläche", e)
        _notfall_beenden(bridge, fenster)
        return EXIT_FEHLER
    finally:
        _signale_wiederherstellen(signale_vorher)
        if root is not None:
            try:
                root.destroy()
            except tk.TclError:                            # bereits zerstört
                pass


def _notfall_beenden(bridge, fenster, ok_code=EXIT_FEHLER):
    """Bridge beenden, falls die Oberfläche das nicht mehr selbst tun konnte (höchstens einmal, idempotent)."""
    if bridge is None or (fenster is not None and fenster.start_fehler is not None):
        return EXIT_FEHLER if fenster is not None and fenster.start_fehler is not None else ok_code
    if fenster is not None and fenster.beenden_laeuft:
        return EXIT_FEHLER                                 # Hilfsthread beendet noch; kein zweiter Aufruf
    try:
        ergebnis = bridge.beenden()                        # Bridge.beenden() ist idempotent
    except Exception as e:                                 # noqa: BLE001
        _fehlerkette("Herunterfahren fehlgeschlagen", e)
        return EXIT_FEHLER
    return ok_code if getattr(ergebnis, "ok", False) else EXIT_FEHLER


def _melden_ohne_fenster(melden, tk_fabrik, titel, text):
    """Fehlerdialog vor dem Hauptfenster (Konfigurationsfehler); ohne Bildschirmsitzung nur Logging."""
    if melden is not None:
        melden(titel, text)
        return
    try:
        root = tk_fabrik()
    except tk.TclError:
        return
    try:
        root.withdraw()
        messagebox.showerror(titel, text, parent=root)
    finally:
        root.destroy()


if __name__ == "__main__":
    sys.exit(main())

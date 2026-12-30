"""
Programmeinstieg des Mapping-Editors (AP13):

    python -m editor --team N [--konfig ORDNER]          (mit «src» im Suchpfad)

--team N     Teamnummer 1–10 (Pflicht); der Editor bearbeitet nur Dateien dieses Teams.
--konfig     Basisordner statt %LOCALAPPDATA%\\Transferarbeit-GA\\bridge (wie bei der Bridge; Teamordner team<n>).

Ablauf: Argumente → Teamordner (wird angelegt) → Einzelinstanz (editor.lock im Teamordner; ein zweiter Editor für
dasselbe Team wird abgelehnt) → Fenster → Arbeitsdatei laden, sonst aktive Bridge-Konfiguration als Ausgangspunkt,
sonst leer → Tk-Ereignisschleife → Sperre freigeben.

Exit-Codes: 0 regulär beendet; 2 ungültige Argumente oder Pfade, Editor für dieses Team läuft bereits, keine
Bildschirmsitzung.
"""

import argparse
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from bridge import einstellungen
from bridge.aktive_konfig import ohne_pfad
from common import konfiguration as konf
from common import topics
from common.einzelinstanz import Einzelinstanz, InstanzBereitsAktiv

from .fenster import EditorFenster
from .modell import SPERRDATEI, EditorModell

EXIT_OK = 0
EXIT_KONFIGURATION = 2


def _team(text):
    try:
        return topics.pruefe_team(int(text))
    except (ValueError, topics.TopicFehler):
        raise argparse.ArgumentTypeError(f"Teamnummer {topics.MIN_TEAM}–{topics.MAX_TEAM} erwartet "
                                         f"(erhalten: {text!r}).") from None


def parser():
    p = argparse.ArgumentParser(prog="python -m editor",
                                description="Mapping-Editor: Mapping-Datei eines Teams bearbeiten, prüfen und "
                                            "speichern (Austauschformat 1).")
    p.add_argument("--team", type=_team, required=True, help="Teamnummer 1–10")
    p.add_argument("--konfig", metavar="ORDNER",
                   help="Basisordner statt %%LOCALAPPDATA%%\\Transferarbeit-GA\\bridge (Teamordner team<n>)")
    return p


def teamordner(team, konfig=None):
    """Teamordner wie bei der Bridge bestimmen, prüfen und anlegen (KonfigurationsFehler ohne vollständigen Pfad)."""
    if konfig is None:
        return einstellungen.bridge_ordner(team, anlegen=True)
    ordner = Path(konfig) / topics.team_segment(team)
    try:
        konf.pruefe_lokaler_pfad(ordner)
        ordner.mkdir(parents=True, exist_ok=True)
    except konf.KonfigurationsFehler as e:
        raise konf.KonfigurationsFehler(ohne_pfad(e, ordner, konfig)) from None
    except OSError as e:
        raise konf.KonfigurationsFehler(ohne_pfad(f"Teamordner kann nicht angelegt werden ({e}).", ordner,
                                                  konfig)) from None
    return ordner


def instanz_sperren(team, ordner):
    pfad = Path(ordner) / SPERRDATEI
    try:
        return Einzelinstanz(pfad).erwerben()
    except InstanzBereitsAktiv:
        raise InstanzBereitsAktiv(f"Der Mapping-Editor für Team {team} ist bereits geöffnet; ein zweiter Start ist "
                                  "nicht möglich.") from None
    except (OSError, konf.KonfigurationsFehler) as e:
        raise konf.KonfigurationsFehler(f"Einzelinstanz-Sperre im Teamordner nicht möglich: "
                                        f"{ohne_pfad(e, pfad, ordner)}") from None


def _melden_ohne_fenster(melden, tk_fabrik, titel, text):
    print(f"{titel}: {text}", file=sys.stderr)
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


def main(argv=None, *, tk_fabrik=None, melden=None, fenster_optionen=None, nach_aufbau=None):
    """Programmeinstieg; gibt den Exit-Code zurück. tk_fabrik, melden, fenster_optionen, nach_aufbau nur für Tests."""
    try:
        args = parser().parse_args(argv)
    except SystemExit as e:                                # argparse: 2 bei Fehlern, 0 bei --help
        return e.code if isinstance(e.code, int) else EXIT_KONFIGURATION
    tk_fabrik = tk_fabrik or tk.Tk
    try:
        ordner = teamordner(args.team, args.konfig)
    except konf.KonfigurationsFehler as e:
        _melden_ohne_fenster(melden, tk_fabrik, "Teamordner ungültig", str(e))
        return EXIT_KONFIGURATION
    try:
        sperre = instanz_sperren(args.team, ordner)
    except InstanzBereitsAktiv as e:
        _melden_ohne_fenster(melden, tk_fabrik, "Mapping-Editor läuft bereits", str(e))
        return EXIT_KONFIGURATION
    except konf.KonfigurationsFehler as e:
        _melden_ohne_fenster(melden, tk_fabrik, "Mapping-Editor kann nicht starten", str(e))
        return EXIT_KONFIGURATION
    try:
        try:
            root = tk_fabrik()
        except tk.TclError as e:
            print(f"Keine Bildschirmsitzung: {e}", file=sys.stderr)
            return EXIT_KONFIGURATION
        fenster = EditorFenster(root, EditorModell(args.team, ordner), **(fenster_optionen or {}))
        fenster.arbeitsdatei_beim_start()
        if nach_aufbau is not None:
            root.after(0, nach_aufbau, fenster)
        root.mainloop()
        return EXIT_OK
    finally:
        sperre.freigeben()


if __name__ == "__main__":
    sys.exit(main())

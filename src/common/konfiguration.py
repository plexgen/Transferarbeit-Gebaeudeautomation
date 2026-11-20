"""
Konfigurationen laden, prüfen und speichern.

- JSON atomar speichern: temporäre Datei im selben Ordner → flush/fsync → os.replace (E15)
- KonfigurationsSpeicher: neustartfeste aktive Konfiguration nach E15
- BridgeKonfiguration: Einstellungen der Bridge auf dem Team-PC (E1, E3)
- Lokale Ablage: %LOCALAPPDATA%\\Transferarbeit-GA, nie OneDrive oder Netzwerkfreigaben (E5)

Änderungen an Broker, Port oder KNX-Gateway werden erst nach einem Neustart der
Anwendung wirksam (Leitplanke 4); dieses Modul lädt sie nur beim Start.
"""

import ctypes
import json
import logging
import os
import tempfile
import threading
from dataclasses import asdict, dataclass
from pathlib import Path

from . import topics

log = logging.getLogger(__name__)

APP_ORDNER_NAME = "Transferarbeit-GA"


class KonfigurationsFehler(RuntimeError):
    """Konfiguration kann nicht gelesen, geprüft oder gespeichert werden."""


# ------------------------------------------------------------------
# Lokale Pfade (E5)
# ------------------------------------------------------------------

def _norm(p):
    return os.path.normcase(os.path.realpath(p))


def _liegt_in(pfad, basis):
    p, b = _norm(pfad), _norm(basis)
    return p == b or p.startswith(b.rstrip("\\/") + os.sep)


def _ist_netzlaufwerk(pfad):
    s = str(pfad)
    if s.startswith("\\\\") or s.startswith("//"):
        return True
    if os.name == "nt":
        laufwerk = os.path.splitdrive(os.path.abspath(s))[0]
        if laufwerk:
            DRIVE_REMOTE = 4
            return ctypes.windll.kernel32.GetDriveTypeW(laufwerk + "\\") == DRIVE_REMOTE
    return False


def pruefe_lokaler_pfad(pfad):
    """Löst KonfigurationsFehler aus, wenn der Pfad in OneDrive oder auf einer Netzwerkfreigabe liegt."""
    pfad = Path(pfad)
    for var in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer"):
        wert = os.environ.get(var)
        if wert and _liegt_in(pfad, wert):
            raise KonfigurationsFehler(f"Ablage in OneDrive ist nicht erlaubt: {pfad}")
    if _ist_netzlaufwerk(pfad):
        raise KonfigurationsFehler(f"Ablage auf einer Netzwerkfreigabe ist nicht erlaubt: {pfad}")
    return pfad


def app_datenordner(anlegen=True):
    """%LOCALAPPDATA%\\Transferarbeit-GA (E5)."""
    basis = os.environ.get("LOCALAPPDATA")
    if not basis:
        raise KonfigurationsFehler("Umgebungsvariable LOCALAPPDATA ist nicht gesetzt.")
    ordner = pruefe_lokaler_pfad(Path(basis) / APP_ORDNER_NAME)
    if anlegen:
        ordner.mkdir(parents=True, exist_ok=True)
    return ordner


# ------------------------------------------------------------------
# JSON laden und atomar speichern
# ------------------------------------------------------------------

def lade_json(pfad):
    """Liest eine JSON-Datei. Löst KonfigurationsFehler mit verständlicher Meldung aus."""
    pfad = Path(pfad)
    try:
        text = pfad.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise KonfigurationsFehler(f"Datei nicht gefunden: {pfad}") from None
    except UnicodeDecodeError:
        raise KonfigurationsFehler(f"Datei ist nicht in UTF-8 gespeichert: {pfad}") from None
    except OSError as e:
        raise KonfigurationsFehler(f"Datei kann nicht gelesen werden: {pfad} ({e})") from e
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise KonfigurationsFehler(f"Datei enthält kein gültiges JSON (Zeile {e.lineno}, Spalte {e.colno}): {pfad}") from None


def speichere_json_atomar(pfad, daten):
    """
    Speichert JSON so, dass die bisherige Datei bei einem Abbruch unbeschädigt bleibt:
    1. in temporäre Datei im selben Ordner schreiben, 2. flush + fsync, 3. os.replace.
    Bei Fehlern wird die temporäre Datei entfernt und KonfigurationsFehler ausgelöst.
    """
    pfad = Path(pfad)
    pfad.parent.mkdir(parents=True, exist_ok=True)
    try:
        text = json.dumps(daten, ensure_ascii=False, indent=2)
    except (TypeError, ValueError) as e:
        raise KonfigurationsFehler(f"Daten lassen sich nicht als JSON speichern: {e}") from e
    fd, tmp = tempfile.mkstemp(prefix=f".{pfad.name}.", suffix=".tmp", dir=pfad.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, pfad)
    except OSError as e:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise KonfigurationsFehler(f"Speichern fehlgeschlagen: {pfad} ({e})") from e


# ------------------------------------------------------------------
# Neustartfeste aktive Konfiguration (E15)
# ------------------------------------------------------------------

class KonfigurationsSpeicher:
    """
    Verwaltet eine aktive, dauerhaft gespeicherte Konfiguration nach E15.

    pruefen(daten: dict) -> objekt   löst bei ungültigen Daten eine Exception mit Meldung aus
    als_dict(objekt) -> dict          für die Speicherung

    starten():     gespeicherte Konfiguration laden und erneut prüfen (Neustart)
    uebernehmen(): neue Konfiguration prüfen → atomar speichern → erst dann aktivieren
    Rückgaben im Format E11 ({ok, daten | fehler}).
    """

    def __init__(self, pfad, pruefen, als_dict):
        self.pfad = Path(pfad)
        self._pruefen = pruefen
        self._als_dict = als_dict
        self._lock = threading.Lock()
        self._aktiv = None

    @property
    def aktiv(self):
        return self._aktiv

    def starten(self):
        from .ergebnis import fehler, ok
        with self._lock:
            if not self.pfad.exists():
                self._aktiv = None
                return fehler(f"Keine gespeicherte Konfiguration vorhanden ({self.pfad}).")
            try:
                objekt = self._pruefen(lade_json(self.pfad))
            except Exception as e:
                self._aktiv = None
                log.error("Gespeicherte Konfiguration ungültig: %s", e)
                return fehler(f"Gespeicherte Konfiguration ist ungültig und wurde nicht aktiviert: {e}")
            self._aktiv = objekt
            return ok(objekt)

    def uebernehmen(self, daten):
        from .ergebnis import fehler, ok
        with self._lock:
            try:
                objekt = self._pruefen(daten)
            except Exception as e:
                return fehler(f"Neue Konfiguration ist ungültig; die bisherige bleibt aktiv: {e}")
            try:
                speichere_json_atomar(self.pfad, self._als_dict(objekt))
            except KonfigurationsFehler as e:
                return fehler(f"{e}; die bisherige Konfiguration bleibt aktiv.")
            self._aktiv = objekt
            return ok(objekt)


# ------------------------------------------------------------------
# Bridge-Konfiguration (Team-PC)
# ------------------------------------------------------------------

@dataclass
class BridgeKonfiguration:
    team: int
    broker: str = "test.mosquitto.org"
    port: int = 1883
    knx_host: str = "127.0.0.1"
    knx_port: int = 3671
    basis: str = topics.BASIS_STANDARD

    def als_dict(self):
        return asdict(self)


def pruefe_bridge_konfiguration(daten):
    """Dict → BridgeKonfiguration; löst KonfigurationsFehler mit allen Fehlern aus."""
    if not isinstance(daten, dict):
        raise KonfigurationsFehler("Bridge-Konfiguration muss ein Objekt sein.")
    bekannt = set(BridgeKonfiguration.__dataclass_fields__)
    fehler = [f"unbekanntes Feld «{f}»" for f in daten if f not in bekannt]
    if "team" not in daten:
        fehler.append("Feld «team» fehlt")
    else:
        try:
            topics.pruefe_team(daten["team"])
        except topics.TopicFehler as e:
            fehler.append(str(e))
    for feld in ("broker", "knx_host"):
        if feld in daten and (not isinstance(daten[feld], str) or not daten[feld].strip()):
            fehler.append(f"«{feld}» darf nicht leer sein")
    for feld in ("port", "knx_port"):
        if feld in daten:
            w = daten[feld]
            if isinstance(w, bool) or not isinstance(w, int) or not 1 <= w <= 65535:
                fehler.append(f"«{feld}» muss eine ganze Zahl zwischen 1 und 65535 sein")
    if "basis" in daten:
        try:
            topics.pruefe_basis(daten["basis"])
        except topics.TopicFehler as e:
            fehler.append(str(e))
    if fehler:
        raise KonfigurationsFehler("Bridge-Konfiguration ungültig: " + "; ".join(fehler) + ".")
    return BridgeKonfiguration(**daten)


def lade_bridge_konfiguration(pfad):
    return pruefe_bridge_konfiguration(lade_json(pfad))

"""
Konfigurationen laden, prüfen und speichern.

- JSON atomar speichern: temporäre Datei im selben Ordner → flush/fsync → os.replace (E15)
- KonfigurationsSpeicher: neustartfeste aktive Konfiguration nach E15
- BridgeKonfiguration: Einstellungen der Bridge auf dem Team-PC (E1, E3); ab AP7.1 zusätzlich
  startabfrage, telegrammrate, warteschlange_max, gueltigkeit_s (optional, mit Standardwerten); ab AP7.4f-5
  (E36) ist «broker» Pflicht, ohne Standardwert: IPv4-Adresse oder DNS-Name des MQTT-Brokers, z. B. eines
  Mosquitto im eigenen Netz
- Lokale Ablage: %LOCALAPPDATA%\\Transferarbeit-GA, nie OneDrive oder Netzwerkfreigaben (E5)

Änderungen an Broker, Port oder KNX-Gateway werden erst nach einem Neustart der
Anwendung wirksam (Leitplanke 4); dieses Modul lädt sie nur beim Start.
"""

import ctypes
import json
import logging
import math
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


class DateiBestehtBereits(KonfigurationsFehler):
    """Zieldatei besteht schon; speichere_json_atomar(..., ueberschreiben=False) hat nichts verändert (AP7.7)."""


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


def speichere_json_atomar(pfad, daten, ueberschreiben=True):
    """
    Speichert JSON so, dass die bisherige Datei bei einem Abbruch unbeschädigt bleibt:
    1. in temporäre Datei im selben Ordner schreiben, 2. flush + fsync, 3. os.replace.
    Bei Fehlern wird die temporäre Datei entfernt und KonfigurationsFehler ausgelöst.

    ueberschreiben=False (AP7.7, --einrichten): Schritt 3 legt die Datei nur an, wenn sie noch nicht besteht –
    ohne Lücke zwischen Prüfen und Anlegen (Windows: os.rename schlägt bei bestehendem Ziel fehl; sonst
    os.link). Besteht sie, bleibt sie unverändert und DateiBestehtBereits wird ausgelöst.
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
        if ueberschreiben:
            os.replace(tmp, pfad)
        elif os.name == "nt":
            os.rename(tmp, pfad)                   # Windows: FileExistsError, wenn das Ziel besteht
        else:                                      # pragma: no cover – Projekt läuft unter Windows
            os.link(tmp, pfad)
            os.remove(tmp)
    except FileExistsError:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise DateiBestehtBereits(f"Datei besteht bereits und wurde nicht verändert: {pfad}") from None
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
    broker: str                     # Pflicht (E36): IPv4-Adresse oder DNS-Name, kein Standardwert
    port: int = 1883
    knx_host: str = "127.0.0.1"
    knx_port: int = 3671
    basis: str = topics.BASIS_STANDARD
    # AP7.0c, Kapitel 7.1/7.3 (F6, F-G, O-2, O-3): optional, Standardwerte für bestehende Dateien
    startabfrage: bool = False      # KNX-Leseabfragen beim Start (F6)
    telegrammrate: int = 20         # Telegramme/s, 1–50
    warteschlange_max: int = 100    # ausstehende Befehle, 1–1000
    gueltigkeit_s: float = 2.0      # Gültigkeitsdauer angenommener Befehle in s, 0,5–30

    def als_dict(self):
        return asdict(self)


# Wertebereiche der Sendewerk-Felder (AP7.0c, 7.3, O-3), jeweils einschliesslich der Grenzen
TELEGRAMMRATE_BEREICH = (1, 50)
WARTESCHLANGE_BEREICH = (1, 1000)
GUELTIGKEIT_BEREICH = (0.5, 30.0)


def _ist_ganzzahl(w):
    return isinstance(w, int) and not isinstance(w, bool)


def _ist_endliche_zahl(w):
    # Ganzzahlen sind immer endlich (math.isfinite würde bei sehr grossen int überlaufen);
    # Dezimalzahlen ohne NaN und ±unendlich; bool ist ausgeschlossen.
    if _ist_ganzzahl(w):
        return True
    return isinstance(w, float) and math.isfinite(w)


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
    if "broker" not in daten:                      # E36: kein öffentlicher Standard-Broker mehr
        fehler.append("Feld «broker» fehlt (Adresse des MQTT-Brokers: IPv4-Adresse oder DNS-Name)")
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
    if "startabfrage" in daten and not isinstance(daten["startabfrage"], bool):
        fehler.append("«startabfrage» muss true oder false sein")
    for feld, (unten, oben) in (("telegrammrate", TELEGRAMMRATE_BEREICH),
                                ("warteschlange_max", WARTESCHLANGE_BEREICH)):
        if feld in daten:
            w = daten[feld]
            if not _ist_ganzzahl(w) or not unten <= w <= oben:
                fehler.append(f"«{feld}» muss eine ganze Zahl zwischen {unten} und {oben} sein")
    if "gueltigkeit_s" in daten:
        w = daten["gueltigkeit_s"]
        unten, oben = GUELTIGKEIT_BEREICH
        if not _ist_endliche_zahl(w) or not unten <= w <= oben:
            fehler.append("«gueltigkeit_s» muss eine Zahl zwischen 0,5 und 30 (Sekunden) sein")
    if fehler:
        raise KonfigurationsFehler("Bridge-Konfiguration ungültig: " + "; ".join(fehler) + ".")
    werte = dict(daten)
    if "gueltigkeit_s" in werte:
        werte["gueltigkeit_s"] = float(werte["gueltigkeit_s"])  # Ganzzahl 2 → 2.0
    return BridgeKonfiguration(**werte)


def lade_bridge_konfiguration(pfad):
    return pruefe_bridge_konfiguration(lade_json(pfad))

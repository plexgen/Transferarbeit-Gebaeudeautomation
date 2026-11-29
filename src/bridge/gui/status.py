"""
Statusableitung für die Oberfläche (AP7.5b) – reine Funktionen ohne Tkinter, ohne Threads, ohne Netz.

Grundlage ist ausschliesslich das Diagnose-Abbild (Vermittler.abbild()):
    verbindungen   {"KNX": bool, "MQTT": bool}; ein Schlüssel fehlt, solange es kein Verbindungsereignis gab
    komponenten    Zähler der Komponenten, übernommen von der Wartung (bis etwa 1 s alt):
                   "mqtt": u. a. verbunden (erfolgreiche Verbindungen), erstverbindung_fehlgeschlagen
                   "knx":  verbunden, versuche, verbindungen (erfolgreiche Verbindungen)
    protokoll      Protokolleinträge mit Quelle «KNX» bzw. «MQTT» für Verbindungsmeldungen

Zustandsregeln (AP7.5a, verbindlich):
    - Schlüssel fehlt → UNBEKANNT (auch wenn bereits Versuche gezählt sind; diese erscheinen nur im Detailtext).
    - True → VERBUNDEN.
    - False → VERBINDET nur mit Nachweis durch Zähler, sonst GETRENNT:
        MQTT: noch nie verbunden (verbunden = 0) und erstverbindung_fehlgeschlagen > 0 → VERBINDET;
              nach einer früheren Verbindung → GETRENNT (die Wiederverbindung übernimmt Paho, ohne eigene Zähler).
        KNX:  versuche > verbindungen (mindestens ein Versuch seit der letzten erfolgreichen Verbindung) → VERBINDET;
              sonst GETRENNT.
    - «verbunden» erscheint nie ohne den Schlüssel mit Wert True.
Da die Zähler bis etwa 1 s älter sein können als verbindungen, kann kurz nach einem Ereignis «getrennt» statt
«verbindet» erscheinen; das ist die vorsichtigere Anzeige.

Zeit: Diagnose und Monitor verwenden time.monotonic(), nicht die Wanduhrzeit. Zeitumrechnung bestimmt beim
Erzeugen einmal den Versatz zur Systemzeit; eine spätere Änderung der Windows-Systemzeit (manuell oder durch die
Zeitsynchronisation) wird nicht berücksichtigt. Die Umrechnung in Ortszeit (Zeitzone, Sommerzeit) erfolgt über
datetime.fromtimestamp.
"""

import time
from dataclasses import dataclass
from datetime import datetime

from ..diagnose import FEHLER, QUELLE_KNX, QUELLE_MQTT

UNBEKANNT = "unbekannt"
VERBINDET = "verbindet"
VERBUNDEN = "verbunden"
GETRENNT = "getrennt"
ZUSTAENDE = (UNBEKANNT, VERBINDET, VERBUNDEN, GETRENNT)


@dataclass(frozen=True)
class Verbindungsanzeige:
    zustand: str                      # einer der ZUSTAENDE
    detail: str = ""                  # erklärender Text (Zähler)
    fehler: str = ""                  # letzte Fehlermeldung der Quelle, solange sie die jüngste Meldung ist
    fehler_zeit: float | None = None  # monotone Zeit der Fehlermeldung


def _zahl(werte, name):
    try:
        wert = werte.get(name, 0) if werte is not None else 0
    except AttributeError:
        return 0
    return wert if isinstance(wert, int) and not isinstance(wert, bool) else 0


def letzte_fehlermeldung(protokoll, quelle):
    """Jüngster Protokolleintrag der Quelle, falls er ein FEHLER ist (sonst None: der Fehler ist überholt)."""
    for eintrag in reversed(tuple(protokoll or ())):
        if getattr(eintrag, "quelle", None) == quelle:
            return eintrag if getattr(eintrag, "stufe", None) == FEHLER else None
    return None


def _mit_fehler(anzeige_zustand, detail, abbild, quelle):
    eintrag = letzte_fehlermeldung(getattr(abbild, "protokoll", ()), quelle)
    if eintrag is None:
        return Verbindungsanzeige(anzeige_zustand, detail)
    return Verbindungsanzeige(anzeige_zustand, detail, eintrag.text, eintrag.zeit)


def _verbindungswert(abbild, quelle):
    verbindungen = getattr(abbild, "verbindungen", None)
    if verbindungen is None or quelle not in verbindungen:
        return None
    return bool(verbindungen[quelle])


def _komponente(abbild, name):
    komponenten = getattr(abbild, "komponenten", None)
    try:
        return komponenten.get(name) if komponenten is not None else None
    except AttributeError:
        return None


def mqtt_status(abbild):
    """Verbindungsanzeige MQTT aus dem Diagnose-Abbild (Regeln siehe Modulbeschreibung)."""
    wert = _verbindungswert(abbild, QUELLE_MQTT)
    z = _komponente(abbild, "mqtt")
    fehlversuche, verbindungen = _zahl(z, "erstverbindung_fehlgeschlagen"), _zahl(z, "verbunden")
    if wert is None:
        detail = f"noch kein Verbindungsereignis; {fehlversuche} Fehlversuche" if fehlversuche else \
            "noch kein Verbindungsereignis"
        return _mit_fehler(UNBEKANNT, detail, abbild, QUELLE_MQTT)
    if wert:
        return Verbindungsanzeige(VERBUNDEN, f"{verbindungen} Verbindung(en) seit dem Start" if verbindungen else "")
    if verbindungen == 0 and fehlversuche > 0:
        return _mit_fehler(VERBINDET, f"Erstverbindung, {fehlversuche} Fehlversuche", abbild, QUELLE_MQTT)
    detail = "nach einer früheren Verbindung getrennt" if verbindungen > 0 else "getrennt"
    return _mit_fehler(GETRENNT, detail, abbild, QUELLE_MQTT)


def knx_status(abbild):
    """Verbindungsanzeige KNX aus dem Diagnose-Abbild (Regeln siehe Modulbeschreibung)."""
    wert = _verbindungswert(abbild, QUELLE_KNX)
    z = _komponente(abbild, "knx")
    versuche, verbindungen = _zahl(z, "versuche"), _zahl(z, "verbindungen")
    if wert is None:
        detail = f"noch keine Verbindung; {versuche} Versuche" if versuche else "noch kein Verbindungsereignis"
        return _mit_fehler(UNBEKANNT, detail, abbild, QUELLE_KNX)
    if wert:
        return Verbindungsanzeige(VERBUNDEN, f"{verbindungen} Verbindung(en) seit dem Start" if verbindungen else "")
    seit_letzter = versuche - verbindungen
    if seit_letzter > 0:
        return _mit_fehler(VERBINDET, f"{seit_letzter} Versuche seit der letzten Verbindung", abbild, QUELLE_KNX)
    return _mit_fehler(GETRENNT, "getrennt", abbild, QUELLE_KNX)


def konfiguration_text(abbild_konfiguration):
    """Kurztext zur aktiven Konfiguration aus Vermittler.aktive_konfiguration() (oder None)."""
    if abbild_konfiguration is None:
        return "keine Konfiguration angebunden"
    if not abbild_konfiguration.bekannt:
        return "aktive Konfiguration nicht bestimmbar (inkonsistent)"
    k = abbild_konfiguration.konfiguration
    if k is None:
        return f"ohne Zuordnungen · Stand: {abbild_konfiguration.stand}"
    anzahl = len(getattr(k, "zuordnungen", ()) or ())
    return f"«{k.name}» · {anzahl} Zuordnungen · Stand: {abbild_konfiguration.stand}"


class Zeitumrechnung:
    """Monotone Diagnosezeit → Ortszeit über einen einmal bestimmten Versatz (siehe Modulbeschreibung)."""

    def __init__(self, monoton=time.monotonic, wanduhr=time.time):
        self.versatz = wanduhr() - monoton()

    def ortszeit(self, monoton_s):
        return datetime.fromtimestamp(monoton_s + self.versatz)

    def text(self, monoton_s):
        """«HH:MM:SS» der Ortszeit; leer bei fehlender Zeit."""
        if monoton_s is None:
            return ""
        return self.ortszeit(monoton_s).strftime("%H:%M:%S")

"""
Python-API der Dozenten-Anwendung für JavaScript (AP6, Etappe 4).

Sichere Übersetzungsschicht zwischen der Weboberfläche (pywebview) und der Mapping-Verwaltung
(dozent.mappings). Keine Fachlogik, keine SQL-Anweisungen.

Rückgabeformat (E11, verbindlich, immer alle drei Schlüssel):
    Erfolg: {"ok": true,  "daten": …,                  "fehler": null}
    Fehler: {"ok": false, "daten": {"art": …, …},      "fehler": "verständliche Meldung"}
common.ergebnis bleibt unverändert; der jeweils fehlende Schlüssel wird hier ergänzt.

Sicherheit:
- pywebview 6.2.1 gibt öffentliche Attribute rekursiv an JavaScript frei; deshalb sind alle Attribute
  privat (beginnen mit «_») und öffentlich sind nur die API-Methoden.
- Nicht abgefangene Ausnahmen würde pywebview samt Stacktrace an JavaScript senden; deshalb fängt jede
  Methode ausnahmslos alles ab. Stacktraces stehen nur im Python-Log.
- Dateipfade kommen nie aus JavaScript, sondern nur aus dem nativen Dialog (Python). In Meldungen an
  JavaScript erscheint statt des Pfads nur der Dateiname.
- Fehlende oder überzählige Argumente aus JavaScript ergeben eine E11-Fehlerantwort (keine TypeError).

AP5.2 (Teams, Broker, Simulatoren): Die Oberfläche übergibt für Simulatoren nur die Teamnummer; Broker,
Topic-Basis und Startwerte liest Python aus SQLite (dozent.teams). Es gibt keine Methode, die MQTT-Nachrichten
sendet oder einen frei wählbaren Prozess startet.

AP5.3 (MQTT-Monitor): monitor_abrufen liefert Nachrichten aus dem Ringpuffer (höchstens 500 pro Aufruf) und den
Verbindungszustand. Der Monitor ist rein beobachtend; nach dem Speichern eines geänderten Brokers verbindet er
sich sofort neu (Puffer wird geleert). Auch hier gibt es keine Methode, die etwas veröffentlicht.

AP8 (KNX-Aktorzustände): zustaende_abrufen(team) verbindet die Zustandsablage des Monitors mit dem Team-Mapping
(Bezeichnung, Gruppenadresse, DPT) und liefert die Bridge-Status aller Teams. Die bekannten meldenden Topics
aller Team-Mappings werden dem Monitor mitgeteilt (_bekannte_topics_abgleichen): beim Start, nach jeder
erfolgreichen Mapping-Änderung und als Absicherung bei jedem Abruf. Nur lesend; keine sendende Methode.

AP14 (Statusanzeige, E38): statusfenster_oeffnen() öffnet das Statusfenster oder holt es hervor (dozent.statusanzeige).
Das Statusfenster hat eine eigene Lese-API (StatusApi) und kann keine Methode dieser Klasse aufrufen. Nach einer
erfolgreichen Mapping-Änderung wird zusätzlich deren Mapping-Zwischenspeicher geleert.

Dateidialoge (Machbarkeit AP6 Etappe 4.0): direkt aus dem API-Thread; Filter «JSON Dateien (*.json)»
(ein Bindestrich in der Bezeichnung wird von pywebview abgelehnt); None = Abbruch; nur ein Dialog
gleichzeitig. Einschränkung: Ein Fehler innerhalb von ShowDialog wird von pywebview nur protokolliert
und ebenfalls als None zurückgegeben – er erscheint hier deshalb als Abbruch.
"""

import json
import logging
import re
import sqlite3
import threading
from pathlib import Path

from common import dpt as dpt_modul
from common import ergebnis
from common import import_export as ie
from common import konfiguration as konf
from common import mapping, topics
from common.datenbank import DatenbankFehler, VersionsKonflikt
from common.konfiguration import KonfigurationsFehler
from common.mapping import ValidierungsFehler
from common.topics import TopicFehler

from simulator import hallenbad

from . import mappings as m
from . import monitor as monitor_modul
from .mappings import BestaetigungErforderlich, EingabeFehler, VorlageGeloescht
from .prozesse import AKTIV as SIM_AKTIV
from .statusanzeige import StatusfensterFehler
from .teams import MAX_SEED, StartNichtMoeglich, TeamVerwaltung
from common import broker as broker_modul
from common.datenbank import MAX_TEAMNAME

log = logging.getLogger(__name__)

DATEIFILTER = ("JSON Dateien (*.json)",)
MAX_VORSCHAU_BYTES = ie.MAX_DATEI_BYTES             # zurückgesendete Vorschau-Daten (JSON) höchstens 1 MB
OEFFNEN, SPEICHERN = "oeffnen", "speichern"
UNERWARTET_TEXT = "Unerwarteter Fehler – Details im Log; es wurde nichts gespeichert."

# Meldungen bei Dateifehlern (Korrektur zu 5d-1): nur Dateiname und verständlicher Grund. Windows-Fehlertexte
# enthalten Pfade, teils mit verdoppelten Backslashes und mit temporären Dateinamen; sie gehen nur ins Log.
SCHREIBFEHLER_TEXT = ("Die Datei «{name}» konnte nicht geschrieben werden (schreibgeschützt, geöffnet oder kein "
                      "Zugriff). Die bestehende Datei bleibt unverändert.")
LESEFEHLER_TEXT = ("Die Datei «{name}» konnte nicht gelesen werden. Bitte prüfe, ob die Datei vorhanden und "
                   "zugänglich ist.")
DATEIFEHLER_TEXT = "Bei der Datei «{name}» ist ein Fehler aufgetreten – Details im Log; es wurde nichts gespeichert."
# AP8
MELDENDE_RICHTUNGEN = ("knx_zu_mqtt", "bidirektional")      # nur diese erzeugen …/status (T-5)
MAPPING_FEHLER_TEXT = "Das Team-Mapping konnte nicht gelesen werden – Details im Log. Die Zustände bleiben sichtbar."
_ZUSTANDSFELDER = ("wert", "payload_art", "gekuerzt", "qos", "quelle", "zeit", "zeit_ms", "anzahl")
# Rest eines Pfads nach der Bereinigung: Laufwerk, Backslash, UNC, typische Verzeichnisse, temporäre Datei
_PFADREST = re.compile(r"[A-Za-z]:[\\/]|\\|//|/(?:Users|home|tmp|var)/|\.tmp\b", re.IGNORECASE)


class _ApiFehler(Exception):
    """Fehler der API-Schicht selbst (z. B. Dialog bereits offen) mit eigener Fehlerart."""

    def __init__(self, art, text):
        super().__init__(text)
        self.art = art


def _erfolg(daten):
    antwort = ergebnis.ok(daten)
    antwort["fehler"] = None
    return antwort


def _fehler(text, daten):
    antwort = ergebnis.fehler(text)
    antwort["daten"] = daten
    return {"ok": antwort["ok"], "daten": antwort["daten"], "fehler": antwort["fehler"]}


def _serialisierbar(daten):
    json.dumps(daten, ensure_ascii=False)       # wie pywebview (json.dumps); löst TypeError/ValueError aus
    return daten


def _schreibweisen(text):
    """Schreibweisen, in denen ein Windows-Pfad in Meldungen vorkommt (auch repr mit verdoppelten Backslashes)."""
    return sorted({text, text.replace("\\", "\\\\"), text.replace("\\", "/")}, key=len, reverse=True)


def _ohne_pfad(text, pfad):
    """
    Ersetzt einen vollständigen Pfad in einer Meldung durch den Dateinamen und den Ordner durch «…» –
    in allen Schreibweisen (einfache und verdoppelte Backslashes, Schrägstriche).
    """
    if pfad is None:
        return text
    name = Path(pfad).name
    for voll in _schreibweisen(str(pfad)):
        text = text.replace(voll, name)
    ordner = str(Path(pfad).parent)
    if len(ordner) > 3:                                   # nie nur «C:\» ersetzen
        for schreibweise in _schreibweisen(ordner):
            text = text.replace(schreibweise, "…")
    return text


def _enthaelt_pfad(text):
    return bool(_PFADREST.search(text))


def _keine_zusatzargumente(zuviel):
    if zuviel:
        raise EingabeFehler(f"Zu viele Argumente ({len(zuviel)} überzählig).")


class DozentenApi:
    """
    Öffentliche Methoden = JavaScript-API (window.pywebview.api.<methode>). Alle Parameter haben
    Standardwerte, damit fehlende Argumente als E11-Fehler gemeldet werden statt als TypeError.
    """

    def __init__(self, verwaltung, dateidialog=None, teams=None, simulatoren=None, monitor=None):
        self._verwaltung = verwaltung
        self._dateidialog = dateidialog          # Ersatz für Tests: (art, dateiname) → None | str | (str, …)
        self._teams = teams if teams is not None else TeamVerwaltung(verwaltung.db)     # AP5.2
        self._simulatoren = simulatoren          # AP5.2: SimulatorVerwaltung (None → Simulatorfunktionen gesperrt)
        self._monitor = monitor                  # AP5.3: MqttMonitor (None → Monitor nicht verfügbar)
        self._fenster = None
        self._dialog_sperre = threading.Lock()
        self._statusfenster = None               # AP14: dozent.statusanzeige.Statusfenster (None → nicht verfügbar)
        self._status_api = None                  # AP14: StatusApi des Statusfensters (Mapping-Zwischenspeicher)

    def _fenster_setzen(self, fenster):
        self._fenster = fenster

    # ------------------------------------------------------------------ Fehlerhülle

    def _aufruf(self, funktion):
        """Führt funktion() aus und liefert immer E11 mit allen drei Schlüsseln."""
        try:
            daten = funktion()
        except BestaetigungErforderlich as e:
            return self._fehlerantwort(str(e), {"art": "bestaetigung", "grund": e.grund, "details": e.daten})
        except EingabeFehler as e:
            details = {"art": "eingabe"}
            if isinstance(e.daten, dict) and isinstance(e.daten.get("fehlerliste"), list):
                details["fehlerliste"] = e.daten["fehlerliste"]                  # AP5.2: Broker-Prüfung
            return self._fehlerantwort(str(e), details)
        except StartNichtMoeglich as e:                   # AP5.2: kein Broker, inaktives Team
            return self._fehlerantwort(str(e), {"art": "start_nicht_moeglich"})
        except _ApiFehler as e:
            return self._fehlerantwort(str(e), {"art": e.art})
        except VorlageGeloescht as e:                     # vor DatenbankFehler (Unterklasse)
            return self._fehlerantwort(str(e), {"art": "vorlage_geloescht"})
        except VersionsKonflikt as e:                     # vor DatenbankFehler (Unterklasse)
            return self._fehlerantwort(str(e), {"art": "versionskonflikt"})
        except DatenbankFehler as e:
            return self._fehlerantwort(str(e), {"art": "datenbank"})
        except ValidierungsFehler as e:
            liste = list(e.fehler)
            text = liste[0] if len(liste) == 1 else f"{len(liste)} Fehler gefunden – nichts gespeichert."
            return self._fehlerantwort(text, {"art": "validierung", "fehlerliste": liste})
        except TopicFehler as e:
            return self._fehlerantwort(str(e), {"art": "eingabe"})
        except KonfigurationsFehler as e:
            return self._fehlerantwort(str(e), {"art": "datei"})
        except Exception:
            log.exception("Unerwarteter Fehler in der Dozenten-API")
            return _fehler(UNERWARTET_TEXT, {"art": "unerwartet"})
        try:
            return _erfolg(_serialisierbar(daten))
        except (TypeError, ValueError):
            log.exception("Ergebnis der Dozenten-API ist nicht als JSON darstellbar")
            return _fehler("Das Ergebnis konnte nicht an die Oberfläche übertragen werden.", {"art": "unerwartet"})

    @staticmethod
    def _rufe(zuviel, funktion):
        _keine_zusatzargumente(zuviel)
        return funktion()

    @staticmethod
    def _fehlerantwort(text, daten):
        try:
            return _fehler(text, _serialisierbar(daten))
        except (TypeError, ValueError):               # Details nicht darstellbar → nur die Art melden
            log.exception("Fehlerdetails der Dozenten-API sind nicht als JSON darstellbar")
            return _fehler(text, {"art": daten.get("art", "unerwartet")})

    # ------------------------------------------------------------------ Dateidialog

    def _dialog(self, art, dateiname=None):
        """Nativer Dialog (nur einer gleichzeitig). Gibt einen Pfad (str) oder None (Abbruch) zurück."""
        if not self._dialog_sperre.acquire(blocking=False):
            raise _ApiFehler("dialog_offen", "Ein Dateidialog ist bereits geöffnet. Bitte diesen zuerst schliessen.")
        try:
            if self._dateidialog is not None:
                rueckgabe = self._dateidialog(art, dateiname)
            else:
                rueckgabe = self._pywebview_dialog(art, dateiname)
        finally:
            self._dialog_sperre.release()
        if rueckgabe is None or rueckgabe == () or rueckgabe == []:
            return None
        if isinstance(rueckgabe, (tuple, list)):
            rueckgabe = rueckgabe[0]
        if not isinstance(rueckgabe, str) or not rueckgabe.strip():
            raise _ApiFehler("dialog", "Der Dateidialog hat keinen gültigen Pfad geliefert.")
        return rueckgabe

    def _pywebview_dialog(self, art, dateiname):
        if self._fenster is None:
            raise _ApiFehler("dialog", "Das Fenster ist noch nicht bereit – bitte erneut versuchen.")
        import webview                                  # erst hier: Modul bleibt ohne Fenster testbar
        if art == OEFFNEN:
            return self._fenster.create_file_dialog(webview.FileDialog.OPEN, file_types=DATEIFILTER)
        return self._fenster.create_file_dialog(webview.FileDialog.SAVE, save_filename=dateiname or "",
                                                file_types=DATEIFILTER)

    # ------------------------------------------------------------------ Stammdaten

    def stammdaten(self, *zuviel):
        def f():
            _keine_zusatzargumente(zuviel)
            return {
                "richtungen": [{"wert": r, "text": mapping.RICHTUNG_TEXT[r]} for r in mapping.RICHTUNGEN],
                "dpt": [{"wert": d, "name": dpt_modul.DPT_INFO[d].name, "werte": dpt_modul.DPT_INFO[d].werte}
                        for d in dpt_modul.UNTERSTUETZTE_DPT],
                "teams": list(range(topics.MIN_TEAM, topics.MAX_TEAM + 1)),
                "max_name": mapping.MAX_NAME,
                "max_bezeichnung": mapping.MAX_BEZEICHNUNG,
                "max_beschreibung": m.MAX_BESCHREIBUNG,
                "max_zuordnungen": m.MAX_ZUORDNUNGEN,
                "max_importdatei_bytes": ie.MAX_DATEI_BYTES,
                "vergleichsfelder": list(m.VERGLEICHSFELDER),
                "status": list(m.STATUS_TEXT),
            }
        return self._aufruf(f)

    # ------------------------------------------------------------------ Vorlagen

    def vorlagen_liste(self, *zuviel):
        return self._aufruf(lambda: self._rufe(zuviel, lambda: self._verwaltung.vorlagen_liste()))

    def vorlage_laden(self, name=None, *zuviel):
        return self._aufruf(lambda: self._rufe(zuviel, lambda: self._verwaltung.vorlage_laden(name)))

    def pruefen(self, daten=None, team=None, *zuviel):
        return self._aufruf(lambda: self._rufe(zuviel, lambda: self._verwaltung.pruefen(daten, team)))

    def vorlage_speichern(self, daten=None, beschreibung=None, erwartete_version=None, *zuviel):
        return self._aufruf(lambda: self._rufe(zuviel, lambda: self._verwaltung.vorlage_speichern(daten, beschreibung, erwartete_version)))

    def vorlage_loeschen(self, name=None, erwartete_version=None, *zuviel):
        return self._aufruf(lambda: self._rufe(zuviel, lambda: self._verwaltung.vorlage_loeschen(name, erwartete_version)))

    # ------------------------------------------------------------------ Teamkopien

    def teams_uebersicht(self, *zuviel):
        return self._aufruf(lambda: self._rufe(zuviel, lambda: self._verwaltung.teams_uebersicht()))

    def team_mapping_laden(self, team=None, *zuviel):
        return self._aufruf(lambda: self._rufe(zuviel, lambda: self._verwaltung.team_mapping_laden(team)))

    def team_mapping_speichern(self, team=None, daten=None, erwartete_version=None, *zuviel):
        return self._mit_abgleich(self._aufruf(lambda: self._rufe(zuviel, lambda: self._verwaltung.team_mapping_speichern(team, daten, erwartete_version))))

    def team_mapping_loeschen(self, team=None, erwartete_version=None, *zuviel):
        return self._mit_abgleich(self._aufruf(lambda: self._rufe(zuviel, lambda: self._verwaltung.team_mapping_loeschen(team, erwartete_version))))

    def vergleich(self, team=None, *zuviel):
        return self._aufruf(lambda: self._rufe(zuviel, lambda: self._verwaltung.vergleich(team)))

    # ------------------------------------------------------------------ Zuweisen, Übernehmen, Zurücksetzen

    def zuweisen_vorschau(self, name=None, teams=None, *zuviel):
        return self._aufruf(lambda: self._rufe(zuviel, lambda: self._verwaltung.zuweisen_vorschau(name, teams)))

    def vorlage_zuweisen(self, name=None, ziele=None, *zuviel):
        """Ergebnis pro Team in daten.ergebnisse (O7); ok bezieht sich auf den Aufruf als Ganzes."""
        return self._mit_abgleich(self._aufruf(lambda: self._rufe(zuviel, lambda: self._verwaltung.vorlage_zuweisen(name, ziele))))

    def vorlage_uebernehmen(self, team=None, erwartete_version=None, erwartete_vorlagenversion=None,
                            ersetzen=False, unterschiede_verwerfen=False, *zuviel):
        return self._mit_abgleich(self._aufruf(lambda: self._rufe(zuviel, lambda: self._verwaltung.vorlage_uebernehmen(
            team, erwartete_version, erwartete_vorlagenversion, ersetzen, unterschiede_verwerfen))))

    def auf_vorlage_zuruecksetzen(self, team=None, erwartete_version=None, erwartete_vorlagenversion=None,
                                  ersetzen=False, unterschiede_verwerfen=False, *zuviel):
        return self._mit_abgleich(self._aufruf(lambda: self._rufe(zuviel, lambda: self._verwaltung.auf_vorlage_zuruecksetzen(
            team, erwartete_version, erwartete_vorlagenversion, ersetzen, unterschiede_verwerfen))))

    # ------------------------------------------------------------------ Export

    def _export(self, export_daten):
        """
        Exportdaten zuerst erzeugen (prüft, liefert Dateinamensvorschlag), dann Speichern-Dialog, dann
        genau diese Daten atomar schreiben (Dateiinhalt passt zur Version im Dateinamen).
        """
        daten, dateiname = export_daten()
        pfad = self._dialog(SPEICHERN, dateiname)
        if pfad is None:
            return None                                   # Abbruch: keine Datei, keine Änderung
        try:
            konf.speichere_json_atomar(pfad, daten)
        except KonfigurationsFehler as e:
            # Details (mit Pfad) nur ins Log; an JavaScript nur Dateiname und verständlicher Grund
            log.warning("Export: Datei konnte nicht geschrieben werden: %s", e)
            raise KonfigurationsFehler(SCHREIBFEHLER_TEXT.format(name=Path(pfad).name)) from e
        return {"dateiname": Path(pfad).name, "version": daten["herkunft"]["version"]}

    def export_vorlage(self, name=None, *zuviel):
        return self._aufruf(lambda: self._rufe(zuviel, lambda: self._export(lambda: self._verwaltung.export_daten_vorlage(name))))

    def export_team(self, team=None, *zuviel):
        return self._aufruf(lambda: self._rufe(zuviel, lambda: self._export(lambda: self._verwaltung.export_daten_team(team))))

    # ------------------------------------------------------------------ Import

    def import_lesen(self, art=None, ziel_team=None, *zuviel):
        """Öffnen-Dialog → Vorschau (speichert nichts). Abbruch → daten: null."""
        zustand = {}

        def f():
            _keine_zusatzargumente(zuviel)
            # Form vor dem Dialog prüfen (kein Dialog bei ungültigem Aufruf); mappings prüft erneut.
            if art not in ("vorlage", "team"):
                raise EingabeFehler(f"«art» muss «vorlage» oder «team» sein (erhalten: {art!r}).")
            if art == "team":
                topics.pruefe_team(ziel_team)
            elif ziel_team is not None:
                raise EingabeFehler("Beim Import einer Vorlage gibt es kein Zielteam.")
            pfad = self._dialog(OEFFNEN)
            if pfad is None:
                return None
            zustand["pfad"] = pfad
            try:
                vorschau = self._verwaltung.import_lesen(pfad, art, ziel_team)
            except KonfigurationsFehler as e:
                # Lesefehler des Betriebssystems (nicht gefunden, kein Zugriff, Ordner statt Datei …): Meldung
                # ohne Systemtext; Grösse, UTF-8 und JSON behalten ihre verständliche Meldung (ohne OSError).
                if isinstance(e.__cause__ or e.__context__, OSError):
                    log.warning("Import: Datei konnte nicht gelesen werden: %s", e)
                    raise KonfigurationsFehler(LESEFEHLER_TEXT.format(name=Path(pfad).name)) from e
                raise
            vorschau["dateiname"] = Path(pfad).name
            return vorschau
        antwort = self._aufruf(f)
        if not antwort["ok"] and "pfad" in zustand:      # Pfad aus Meldungen entfernen (nur Dateiname)
            pfad = zustand["pfad"]
            antwort["fehler"] = _ohne_pfad(antwort["fehler"], pfad)
            if isinstance(antwort["daten"], dict) and "fehlerliste" in antwort["daten"]:
                antwort["daten"]["fehlerliste"] = [_ohne_pfad(t, pfad) for t in antwort["daten"]["fehlerliste"]]
            # Sicherheitsnetz für Dateifehler: bleibt trotzdem ein Pfadrest, nur eine allgemeine Meldung senden
            if isinstance(antwort["daten"], dict) and antwort["daten"].get("art") == "datei" \
                    and _enthaelt_pfad(antwort["fehler"]):
                log.warning("Import: Meldung mit Pfadrest ersetzt: %s", antwort["fehler"])
                antwort["fehler"] = DATEIFEHLER_TEXT.format(name=Path(pfad).name)
        return antwort

    def import_uebernehmen(self, art=None, daten=None, ziel_team=None, erwartete_version=None, ersetzen=False,
                           unterschiede_verwerfen=False, anderes_team_bestaetigt=False, *zuviel):
        """Übernimmt die Vorschau-Daten (höchstens 1 MB als JSON); mappings prüft vollständig erneut."""
        def f():
            _keine_zusatzargumente(zuviel)
            try:
                groesse = len(json.dumps(daten, ensure_ascii=False).encode("utf-8"))
            except (TypeError, ValueError):
                raise ValidierungsFehler(["Vorschau-Daten sind kein gültiges JSON."]) from None
            if groesse > MAX_VORSCHAU_BYTES:
                raise ValidierungsFehler([f"Vorschau-Daten sind zu gross ({groesse} Bytes, höchstens "
                                          f"{MAX_VORSCHAU_BYTES} Bytes) – nichts gespeichert."])
            return self._verwaltung.import_uebernehmen(art, daten, ziel_team, erwartete_version, ersetzen,
                                                       unterschiede_verwerfen, anderes_team_bestaetigt)
        return self._mit_abgleich(self._aufruf(f))

    # ------------------------------------------------------------------ AP5.2: Teams, Broker, Simulatoren

    def _sim(self):
        if self._simulatoren is None:
            raise _ApiFehler("nicht_verfuegbar", "Die Simulatorsteuerung ist nicht verfügbar.")
        return self._simulatoren

    @staticmethod
    def _sim_ergebnis(antwort):
        if not antwort.get("ok"):
            raise _ApiFehler("simulator", antwort.get("fehler") or "Unbekannter Fehler der Simulatorsteuerung.")
        return antwort.get("daten")

    def simulator_stammdaten(self, *zuviel):
        def f():
            _keine_zusatzargumente(zuviel)
            return {"teams": list(range(topics.MIN_TEAM, topics.MAX_TEAM + 1)), "max_teamname": MAX_TEAMNAME,
                    "max_basis": broker_modul.MAX_BASIS, "standard_basis": topics.BASIS_STANDARD,
                    "standard_port": 1883, "max_seed": MAX_SEED, "startwert_namen": list(hallenbad.STARTWERT_NAMEN),
                    "standard_startwerte": dict(hallenbad.STARTWERTE),
                    "startwert_bereiche": {k: list(v) for k, v in hallenbad.STARTWERT_BEREICHE.items()},
                    "ganzzahlig": list(hallenbad.GANZZAHLIG)}
        return self._aufruf(f)

    def simulator_einstellungen(self, *zuviel):
        """Gespeicherter Broker (mit Prüfergebnis) und Teams 1–10 mit Name, aktiv, Zufallsstartwert, Startwerten."""
        def f():
            _keine_zusatzargumente(zuviel)
            return {"broker": self._teams.broker(), "teams": self._teams.teams()}
        return self._aufruf(f)

    def broker_speichern(self, host=None, port=None, basis=None, *zuviel):
        def f():
            _keine_zusatzargumente(zuviel)
            neu = self._teams.broker_speichern(host, port, basis)
            self._monitor_aktualisieren()                # AP5.3: anderer Broker → sofort neu verbinden
            return neu
        return self._aufruf(f)

    def team_speichern(self, nummer=None, name=None, aktiv=None, seed=None, startwerte=None, *zuviel):
        return self._aufruf(lambda: self._rufe(
            zuviel, lambda: self._teams.team_speichern(nummer, name, aktiv, seed, startwerte)))

    def simulatoren_status(self, *zuviel):
        """Abfrage im Sekundentakt (E6): Prozesszustand aller Teams mit Teamdaten und Konfigurationsabweichungen."""
        def f():
            _keine_zusatzargumente(zuviel)
            sim = self._sim()
            b = self._teams.broker()
            teams = {t["nummer"]: t for t in self._teams.teams()}
            liste = []
            for s in self._sim_ergebnis(sim.status()):
                t = teams[s["team"]]
                laufend = s["zustand"] in {z.value for z in SIM_AKTIV}
                eintrag = dict(s)
                eintrag.update({"name": t["name"], "aktiv": t["aktiv"], "seed_einstellung": t["seed"],
                                "startwerte_anzahl": len(t["startwerte"] or {}),
                                "abweichungen": TeamVerwaltung.abweichungen(t, b["gespeichert"],
                                                                            sim.aktive_konfig(s["team"]))
                                if laufend else [],
                                "startbar": (not laufend) and t["aktiv"] and b["gueltig"]})
                liste.append(eintrag)
            return {"broker": {"gueltig": b["gueltig"], "fehler": b["fehler"], "gespeichert": b["gespeichert"]},
                    "teams": liste}
        return self._aufruf(f)

    def simulator_starten(self, nummer=None, *zuviel):
        def f():
            _keine_zusatzargumente(zuviel)
            sim = self._sim()
            return self._sim_ergebnis(sim.starten(self._teams.simulator_konfig(nummer)))
        return self._aufruf(f)

    def simulator_neu_starten(self, nummer=None, *zuviel):
        """Manueller Neustart mit der aktuell gespeicherten Konfiguration (keine automatische Neustartaktion)."""
        def f():
            _keine_zusatzargumente(zuviel)
            sim = self._sim()
            konfig = self._teams.simulator_konfig(nummer)
            return self._sim_ergebnis(sim.neu_starten(konfig.team, konfig))
        return self._aufruf(f)

    def simulator_stoppen(self, nummer=None, *zuviel):
        def f():
            _keine_zusatzargumente(zuviel)
            from .teams import _team
            return self._sim_ergebnis(self._sim().stoppen(_team(nummer)))
        return self._aufruf(f)

    def simulatoren_alle_stoppen(self, *zuviel):
        """Allen Simulatoren den Stopp senden, ohne in der Oberfläche auf das Ende zu warten."""
        def f():
            _keine_zusatzargumente(zuviel)
            return self._sim_ergebnis(self._sim().alle_stoppen(warten=False))
        return self._aufruf(f)

    # ------------------------------------------------------------------ AP5.3: MQTT-Monitor

    def _monitor_aktualisieren(self):
        """
        Monitor auf den gespeicherten, gültigen Broker einstellen (beim Start und nach broker_speichern).
        Fehler des Monitors werden nur protokolliert: Das Speichern des Brokers bleibt gültig.
        """
        if self._monitor is None:
            return
        try:
            b = self._teams.broker()
            self._monitor.konfigurieren(b["gespeichert"] if b["gueltig"] else None)
        except Exception:
            log.exception("MQTT-Monitor konnte nicht auf den gespeicherten Broker eingestellt werden")

    def _monitor_stoppen(self, timeout=monitor_modul.STOPP_WARTEN_S):
        if self._monitor is None:
            return True
        return self._monitor.stoppen(timeout)

    def monitor_abrufen(self, seit=0, max_anzahl=monitor_modul.ABRUF_MAX, *zuviel):
        """
        Abfrage im Sekundentakt (E6): Nachrichten mit id > seit (höchstens 500, älteste zuerst) und Zustand.
        max_anzahl = 0: nur Zustand (Pause der Anzeige).
        """
        def f():
            _keine_zusatzargumente(zuviel)
            if self._monitor is None:
                raise _ApiFehler("nicht_verfuegbar", "Der MQTT-Monitor ist nicht verfügbar.")
            try:
                return self._monitor.abrufen(seit, max_anzahl)
            except monitor_modul.AbrufFehler as e:
                raise EingabeFehler(str(e)) from None
        return self._aufruf(f)

    # ------------------------------------------------------------------ AP8: KNX-Aktorzustände

    def _team_mapping_oder_none(self, team):
        """(konfig, version, herkunft) oder None (Team ohne Mapping) – wie mappings.MappingVerwaltung."""
        return self._verwaltung._team_mapping_oder_none(team)

    @staticmethod
    def _meldende_topics(konfig):
        return frozenset(z.topic for z in konfig.zuordnungen if z.richtung in MELDENDE_RICHTUNGEN)

    def _bekannte_topics_abgleichen(self):
        """
        AP8 (Konzept 2.7, T-9): meldende Topics aller zehn Team-Mappings dem Monitor mitteilen (vollständiger
        Ersatz). Fehler werden nur protokolliert; der Monitor behält dann den bisherigen Stand.
        """
        if self._monitor is None:
            return False
        try:
            zuordnung = {}
            for team in range(topics.MIN_TEAM, topics.MAX_TEAM + 1):
                gefunden = self._team_mapping_oder_none(team)
                zuordnung[team] = self._meldende_topics(gefunden[0]) if gefunden else frozenset()
            self._monitor.bekannte_topics_setzen(zuordnung)
            return True
        except Exception:
            log.exception("AP8: Bekannte Topics konnten nicht an den MQTT-Monitor übergeben werden")
            return False

    def _mit_abgleich(self, antwort):
        """Nach einer erfolgreichen Mapping-Änderung abgleichen; die Antwort bleibt unverändert."""
        if isinstance(antwort, dict) and antwort.get("ok"):
            self._bekannte_topics_abgleichen()
            if self._status_api is not None:             # AP14
                self._status_api._mapping_cache_leeren()
        return antwort

    def _absicherung(self, team, menge):
        """Abgleich 2.7 Punkt 3: weicht die Menge des Teams im Monitor ab, wird sie nachgeführt."""
        try:
            bekannte = self._monitor.bekannte_topics()
            if bekannte.get(team) != menge:
                bekannte[team] = menge
                self._monitor.bekannte_topics_setzen(bekannte)
                log.info("AP8: bekannte Topics von Team %s im Monitor nachgeführt.", team)
        except Exception:
            log.exception("AP8: Absicherung des Mapping-Abgleichs fehlgeschlagen")

    @staticmethod
    def _zustand(eintrag):
        return {k: eintrag[k] for k in _ZUSTANDSFELDER} if eintrag else None

    def zustaende_abrufen(self, team=None, *zuviel):
        """
        AP8: Abfrage im Sekundentakt (E6). KNX-Aktorzustände des Teams mit Bezeichnung, Gruppenadresse und DPT
        aus dem Team-Mapping, Bridge-Status aller Teams, Zähler. Nur lesend.
        """
        def f():
            _keine_zusatzargumente(zuviel)
            topics.pruefe_team(team)
            if self._monitor is None:
                raise _ApiFehler("nicht_verfuegbar", "Der MQTT-Monitor ist nicht verfügbar.")
            # 1. Datenbank (ausserhalb jeder Sperre des Monitors)
            mapping_fehler, namen, gefunden = None, {}, None
            try:
                namen = {t["nummer"]: t["name"] for t in self._verwaltung.db.teams_liste()}
                gefunden = self._team_mapping_oder_none(team)
            except (DatenbankFehler, sqlite3.Error, OSError):
                log.exception("AP8: Team-Mapping von Team %s konnte nicht gelesen werden", team)
                mapping_fehler, gefunden = MAPPING_FEHLER_TEXT, None
            konfig = gefunden[0] if gefunden else None
            # 2. Absicherung des Abgleichs (nur mit gelesenem Mapping)
            if mapping_fehler is None:
                self._absicherung(team, self._meldende_topics(konfig) if konfig else frozenset())
            # 3. Momentaufnahme des Monitors (Team + alle Teams, eine Sperrnahme)
            schnapp = self._monitor.zustaende(team)
            eintraege = {e["topic"]: e for e in schnapp["zustaende"]}
            zuordnungen, sendend = [], set()
            if konfig is not None:
                for z in konfig.zuordnungen:
                    if z.richtung not in MELDENDE_RICHTUNGEN:
                        sendend.add(z.topic)
                        continue
                    e = eintraege.pop(z.topic, None)
                    zuordnungen.append({"bezeichnung": z.bezeichnung, "topic": z.topic,
                                        "gruppenadresse": z.gruppenadresse, "dpt": z.dpt, "richtung": z.richtung,
                                        "aktiv": z.aktiv, "zustand": self._zustand(e),
                                        "veraltet": e["veraltet"] if e else None})
            if mapping_fehler is not None:
                grund_ohne = "mapping_fehler"
            elif konfig is None:
                grund_ohne = "kein_mapping"
            else:
                grund_ohne = None
            unbekannt = []
            for topic in sorted(eintraege):
                e = eintraege[topic]
                grund = grund_ohne or ("nur_sendend" if topic in sendend else "nicht_im_mapping")
                unbekannt.append(dict(self._zustand(e), topic=topic, grund=grund, veraltet=e["veraltet"]))
            b = schnapp["bridge"]
            zaehler = schnapp["zaehler"]
            return {
                "team": team, "teamname": namen.get(team, f"Team {team}"),
                "teams": [{"nummer": t["nummer"], "name": namen.get(t["nummer"], f"Team {t['nummer']}"),
                           "bridge": t["bridge"], "bridge_quelle": t["bridge_quelle"], "bekannt": t["bekannt"],
                           "unbekannt": t["unbekannt"], "hinweis": any(t["zaehler"].values())}
                          for t in schnapp["teams"]],
                "monitor": {k: schnapp["monitor"][k] for k in ("zustand", "basis", "abonniert", "verbunden")},
                "bridge": {k: b[k] for k in ("status", "quelle", "zeit", "zeit_ms")} if b else None,
                "mapping": {"name": konfig.name, "version": gefunden[1]} if konfig is not None else None,
                "mapping_fehler": mapping_fehler,
                "zuordnungen": zuordnungen,
                "unbekannt": unbekannt,
                "zaehler": {k: zaehler[k] for k in ("verworfen", "verdraengt", "leer", "plaetze_unbekannt")},
            }
        return self._aufruf(f)

    # ------------------------------------------------------------------ AP14: Statusanzeige

    def _statusanzeige_setzen(self, statusfenster, status_api):
        self._statusfenster, self._status_api = statusfenster, status_api

    def statusfenster_oeffnen(self, *zuviel):
        """AP14: Statusfenster öffnen bzw. hervorholen. Öffnet nur ein Fenster; sendet und schaltet nichts."""
        def f():
            _keine_zusatzargumente(zuviel)
            if self._statusfenster is None:
                raise _ApiFehler("nicht_verfuegbar", "Die Statusanzeige ist nicht verfügbar.")
            try:
                return self._statusfenster.oeffnen()
            except StatusfensterFehler as e:
                raise _ApiFehler(e.art, str(e)) from None
        return self._aufruf(f)

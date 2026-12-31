"""
Statusanzeige der Dozenten-Anwendung (AP14; Konzept docs/arbeitspakete/AP14_konzept_statusanzeige.md, Entscheid E38).

Drei Teile:
1. Statusmodell (reine Funktionen, ohne Zustand und ohne Netz): Skalen und Balken, Einheiten, LED-Zustände, Filter,
   Alarmstufe, abgeleitete Grenzwerte, DPT-Darstellung der Bridge-Rückmeldungen, Datenstände, Teamauswahl.
2. StatusApi: JS-API des Statusfensters mit genau einer öffentlichen Methode, statusanzeige_abrufen(). Sie liest nur:
   Momentaufnahme des MqttMonitor, Teams und Team-Mappings aus der Datenbank, Prozesszustand der Simulatoren.
3. Statusfenster: Fensterverwaltung (Öffnen, Hervorholen, Schliessen zusammen mit dem Hauptfenster).

Grundsätze:
- Rein lesend (E38, F-5): keine Steuerfunktion, keine MQTT-Publikation, kein Schreiben in die Datenbank. Steuer-Topics
  (…/hallenbad/steuerung/…, …/set) erscheinen nirgends; der Monitor legt sie nicht ab.
- Einheiten nur soweit belegt (F-1): CO₂ in ppm, Filter-Restlebensdauer und DPT 5.001 in %; DPT 5.003 als «Winkel»
  ohne Gradzeichen (O-2); alle übrigen Werte ohne Einheit.
- Abgeleitete Prüfungen (F-4) heissen «Einstufung durch die Anzeige» und sind von der Meldung des Simulators getrennt.
- Kein KNX-Verbindungsstatus: Die Bridge meldet über MQTT nur ihre MQTT-Verbindung (bridge/status).
- pywebview 6.2.1 gibt öffentliche Attribute rekursiv an JavaScript frei; deshalb sind in StatusApi alle Attribute
  privat (wie DozentenApi).
"""

import logging
import math
import re
import sqlite3
import threading
import time

from common import topics
from common.datenbank import DatenbankFehler
from simulator import hallenbad

log = logging.getLogger(__name__)

# ------------------------------------------------------------------ Festwerte

INTERVALL_S = hallenbad.INTERVALL_STANDARD           # 5 s: die Dozenten-Anwendung übergibt kein Intervall (teams.py)
VERALTET_S = 3 * INTERVALL_S                         # F-3: 15 s ohne Aktualisierung → «veraltet»
MAPPING_CACHE_S = 10.0                               # Team-Mappings höchstens so lange zwischengespeichert
MELDENDE_RICHTUNGEN = ("knx_zu_mqtt", "bidirektional")

# Alarmgrenzen wie im Simulator (hallenbad.py, HallenbadSimulation._schritt, Abschnitt «Alarme»)
CO2_GRENZE = 1000                                    # alarm, wenn co2 > 1000
PH_UNTEN, PH_OBEN = 6.8, 7.8                         # alarm, wenn ph < 6.8 oder ph > 7.8

# Abgeleitete Bereiche (F-2), hergeleitet aus HallenbadSimulation._schritt; Test K-03 prüft sie gegen den Simulator:
#   strom  = 220, + 40 (Ventilator EIN), + 20 (Heizung EIN), + 15 (Pumpe EIN)   → 220 … 295
#   waerme = 450, + 100 (Heizung EIN)                                           → 450 … 550
#   pv     = max(0, int(120 · sin(…) · (1 + uniform(-0.15, 0.05)))), nachts 0  → 0 … 126
STROM_BEREICH = (220, 295)
WAERME_BEREICH = (450, 550)
PV_BEREICH = (0, 126)


def _begrenzung(name):
    """Belegte Begrenzung des Simulators (hallenbad.STARTWERT_BEREICHE = Begrenzung im Original)."""
    return tuple(hallenbad.STARTWERT_BEREICHE[name])


# Pfad unter hallenbad/ → Darstellung. «bereich_herkunft»: begrenzung (im Code begrenzt) oder abgeleitet (F-2).
MESSWERTE = {
    "schwimmhalle/temp_wasser": {"bezeichnung": "Wassertemperatur", "bereich": _begrenzung("temp_wasser"),
                                 "bereich_herkunft": "begrenzung"},
    "schwimmhalle/temp_luft": {"bezeichnung": "Lufttemperatur", "bereich": _begrenzung("temp_luft"),
                               "bereich_herkunft": "begrenzung"},
    "schwimmhalle/co2": {"bezeichnung": "CO₂", "bereich": _begrenzung("co2"), "bereich_herkunft": "begrenzung",
                         "einheit": "ppm", "marke": CO2_GRENZE},
    "schwimmhalle/feuchte": {"bezeichnung": "Feuchte", "bereich": _begrenzung("feuchte"),
                             "bereich_herkunft": "begrenzung"},
    "wasser/ph": {"bezeichnung": "pH", "bereich": _begrenzung("ph"), "bereich_herkunft": "begrenzung",
                  "band": (PH_UNTEN, PH_OBEN)},
    "wasser/chlor": {"bezeichnung": "Chlor", "bereich": _begrenzung("chlor"), "bereich_herkunft": "begrenzung"},
    "energie/strom": {"bezeichnung": "Strom", "bereich": STROM_BEREICH, "bereich_herkunft": "abgeleitet"},
    "energie/waerme": {"bezeichnung": "Wärme", "bereich": WAERME_BEREICH, "bereich_herkunft": "abgeleitet"},
    "energie/pv": {"bezeichnung": "PV", "bereich": PV_BEREICH, "bereich_herkunft": "abgeleitet"},
    "wetter/temp": {"bezeichnung": "Aussentemperatur", "bereich": None, "bereich_herkunft": None},
    "wetter/wind": {"bezeichnung": "Wind", "bereich": None, "bereich_herkunft": None},
}
# Pfad → (Bezeichnung, Art der LED)
ZUSTAENDE = {
    "wasser/pumpe": ("Pumpe", "einaus"),
    "wasser/filter": ("Filter", "filter"),
    "status/ventilator": ("Ventilator", "einaus"),
    "status/heizung": ("Heizung", "einaus"),
    "wetter/regen": ("Regen", "regen"),
}
ALARM_PFAD = "alarm"
assert set(MESSWERTE) | set(ZUSTAENDE) | {ALARM_PFAD} == set(topics.SIMULATOR_MESSWERTE + topics.SIMULATOR_STATUS)

# Datenstände
AKTUELL, VERALTET, VOR_UNTERBRUCH, KEINE_DATEN, KEINE_VERBINDUNG = (
    "aktuell", "veraltet", "vor_unterbruch", "keine_daten", "keine_verbindung")
# LED-Zustände
EIN, AUS, OK, STOERUNG, JA, NEIN, BINAER, UNBEKANNT, KEINE = (
    "ein", "aus", "ok", "stoerung", "ja", "nein", "binaer", "unbekannt", "keine")
# Alarmstufen
ST_STOERUNG, ST_GRENZWERT, ST_HINWEIS, ST_NORMAL, ST_UNBEKANNT, ST_KEINE = (
    "stoerung", "grenzwert", "hinweis", "normal", "unbekannt", "keine")

_FILTER = re.compile(r"(OK|AUS|STÖRUNG) \((\d{1,3})%\)")
_ZAHL = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?")
HINWEIS_NICHT_KONFIGURIERT = "nicht konfiguriert – Daten empfangen"


# ------------------------------------------------------------------ 1. Statusmodell

def zahl_lesen(text):
    """Text → endliche Zahl (float) oder None. Nur Dezimalschreibweise wie vom Simulator gesendet."""
    if not isinstance(text, str) or not _ZAHL.fullmatch(text.strip()):
        return None
    try:
        wert = float(text)
    except ValueError:                                   # pragma: no cover – durch den regulären Ausdruck ausgeschlossen
        return None
    return wert if math.isfinite(wert) else None


def balken(zahl, bereich):
    """{min, max, anteil 0…1, ausserhalb: None|"unter"|"ueber"} oder None ohne Bereich bzw. ohne Zahl (B-1 bis B-3)."""
    if bereich is None or zahl is None:
        return None
    unten, oben = bereich
    ausserhalb = "unter" if zahl < unten else ("ueber" if zahl > oben else None)
    anteil = (min(max(zahl, unten), oben) - unten) / (oben - unten)
    return {"min": unten, "max": oben, "anteil": round(anteil, 4), "ausserhalb": ausserhalb}


def datenstand(eintrag, jetzt_ms, verbunden, verbunden_folge):
    """
    Datenstand eines Simulatorwerts (Konzept 3.4), die erste zutreffende Regel gilt:
    D-0 keine Verbindung · D-5 keine Daten · D-2 veraltet (> 15 s) · D-3 vor Unterbruch · D-1 aktuell.
    """
    if not verbunden:
        return KEINE_VERBINDUNG
    if eintrag is None:
        return KEINE_DATEN
    if alter_s(eintrag, jetzt_ms) > VERALTET_S:
        return VERALTET
    if eintrag.get("folge", 0) <= verbunden_folge:
        return VOR_UNTERBRUCH
    return AKTUELL


def alter_s(eintrag, jetzt_ms):
    return max(0.0, (jetzt_ms - eintrag["zeit_ms"]) / 1000.0) if eintrag else None


def led_einaus(text):
    if text is None:
        return KEINE
    return {"EIN": EIN, "AUS": AUS}.get(text, UNBEKANNT)


def led_regen(text):
    if text is None:
        return KEINE
    return {"1": JA, "0": NEIN}.get(text, UNBEKANNT)


def filter_lesen(text):
    """«OK (12%)», «AUS (12%)», «STÖRUNG (0%)» → (LED, Lebensdauer 0–100 | None)."""
    if text is None:
        return KEINE, None
    treffer = _FILTER.fullmatch(text)
    if not treffer or int(treffer.group(2)) > 100:
        return UNBEKANNT, None
    led = {"OK": OK, "AUS": AUS, "STÖRUNG": STOERUNG}[treffer.group(1)]
    return led, int(treffer.group(2))


def alarmstufe(text):
    """Einstufung des gesendeten Alarmtexts durch die Anzeige (A-2)."""
    if text is None:
        return ST_KEINE
    if text == "OK":
        return ST_NORMAL
    if text.startswith("ALARM:"):
        return ST_STOERUNG
    if text.startswith("CO2 zu hoch") or text.startswith("pH-Wert ausserhalb"):
        return ST_GRENZWERT
    if text.startswith("Hinweis:"):
        return ST_HINWEIS
    return ST_UNBEKANNT


def abgeleitete_alarme(co2, ph, alarmtext, co2_stand, ph_stand):
    """
    A-3 bis A-6: Grenzwerte aus aktuellen Messwerten, ohne Doppelmeldung zur Meldung des Simulators.
    co2, ph: Zahl oder None; *_stand: Datenstand. Rückgabe: Liste {art, wert, grenze}.
    """
    text = alarmtext or ""
    ergebnis = []
    if co2 is not None and co2_stand == AKTUELL and co2 > CO2_GRENZE and not text.startswith("CO2 zu hoch"):
        ergebnis.append({"art": "co2", "wert": co2, "grenze": f"über {CO2_GRENZE} ppm"})
    if (ph is not None and ph_stand == AKTUELL and (ph < PH_UNTEN or ph > PH_OBEN)
            and not text.startswith("pH-Wert ausserhalb")):
        ergebnis.append({"art": "ph", "wert": ph, "grenze": f"ausserhalb {PH_UNTEN}–{PH_OBEN}"})
    return ergebnis


def bridge_darstellung(dpt, uebersetzung, text):
    """
    Darstellung einer KNX-Rückmeldung (Konzept 3.6): {darstellung: led|balken|text, led, balken, einheit,
    beschriftung, unerwartet}. Mit Wertübersetzung immer Text (K-R1); unpassender Wert → Text (K-R2).
    """
    ergebnis = {"darstellung": "text", "led": None, "balken": None, "einheit": None, "beschriftung": None,
                "unerwartet": False}
    if text is None:
        ergebnis["darstellung"] = "keine"
        return ergebnis
    if uebersetzung:
        return ergebnis
    gross = text.strip().upper()
    if dpt == "1.001":
        if gross in ("ON", "OFF"):
            ergebnis.update(darstellung="led", led=EIN if gross == "ON" else AUS)
            return ergebnis
    elif dpt in ("1.007", "1.008"):
        if gross in (("INCREASE", "DECREASE") if dpt == "1.007" else ("UP", "DOWN")):
            ergebnis.update(darstellung="led", led=BINAER)
            return ergebnis
    elif dpt == "3.007":
        return ergebnis
    elif dpt in ("5.001", "5.003"):
        zahl = zahl_lesen(text)
        if zahl is not None:
            bereich = (0, 100) if dpt == "5.001" else (0, 360)
            ergebnis.update(darstellung="balken", balken=balken(zahl, bereich), zahl=zahl,
                            einheit="%" if dpt == "5.001" else None,
                            beschriftung="Winkel" if dpt == "5.003" else None)
            return ergebnis
    ergebnis["unerwartet"] = True
    return ergebnis


def team_anzeigen(aktiv, daten_empfangen):
    """O-1: (anzeigen, hinweis)."""
    if aktiv:
        return True, None
    if daten_empfangen:
        return True, HINWEIS_NICHT_KONFIGURIERT
    return False, None


# ------------------------------------------------------------------ Aufbereitung eines Teams

def _simulator_aufbereiten(roh, online, jetzt_ms, verbunden, verbunden_folge):
    def stand(e):
        return datenstand(e, jetzt_ms, verbunden, verbunden_folge)

    def basis(e):
        return {"roh": e["wert"] if e else None, "datenstand": stand(e), "alter_s": alter_s(e, jetzt_ms),
                "gespeichert": bool(e and e["quelle"] == "gespeichert"), "zeit": e["zeit"] if e else None}

    messwerte = {}
    for pfad, spez in MESSWERTE.items():
        e = roh.get(pfad)
        eintrag = basis(e)
        zahl = zahl_lesen(e["wert"]) if e else None
        eintrag.update({"bezeichnung": spez["bezeichnung"], "zahl": zahl, "einheit": spez.get("einheit"),
                        "balken": balken(zahl, spez["bereich"]), "bereich_herkunft": spez["bereich_herkunft"],
                        "marke": spez.get("marke"), "band": list(spez["band"]) if spez.get("band") else None,
                        "unerwartet": bool(e) and zahl is None})
        messwerte[pfad] = eintrag
    zustaende = {}
    for pfad, (bezeichnung, art) in ZUSTAENDE.items():
        e = roh.get(pfad)
        eintrag = basis(e)
        text = e["wert"] if e else None
        lebensdauer = None
        if art == "einaus":
            led = led_einaus(text)
        elif art == "regen":
            led = led_regen(text)
        else:
            led, lebensdauer = filter_lesen(text)
        eintrag.update({"bezeichnung": bezeichnung, "led": led, "lebensdauer": lebensdauer,
                        "lebensdauer_balken": balken(lebensdauer, (0, 100)) if lebensdauer is not None else None})
        zustaende[pfad] = eintrag
    e_alarm = roh.get(ALARM_PFAD)
    alarm = basis(e_alarm)
    alarm.update({"text": e_alarm["wert"] if e_alarm else None,
                  "stufe": alarmstufe(e_alarm["wert"] if e_alarm else None)})
    co2, ph = messwerte["schwimmhalle/co2"], messwerte["wasser/ph"]
    alarm["abgeleitet"] = abgeleitete_alarme(co2["zahl"], ph["zahl"], alarm["text"] if alarm["datenstand"] == AKTUELL
                                             else None, co2["datenstand"], ph["datenstand"])
    letzte = max((e["zeit_ms"] for e in roh.values()), default=None)
    if not verbunden:
        gesamt = KEINE_VERBINDUNG
    elif letzte is None:
        gesamt = KEINE_DATEN
    elif (jetzt_ms - letzte) / 1000.0 > VERALTET_S:
        gesamt = VERALTET
    elif max(e["folge"] for e in roh.values()) <= verbunden_folge:
        gesamt = VOR_UNTERBRUCH
    else:
        gesamt = AKTUELL
    return {"online": ({k: online[k] for k in ("status", "quelle", "zeit", "zeit_ms")} if online else None),
            "letzte_daten_ms": letzte, "alter_s": ((jetzt_ms - letzte) / 1000.0 if letzte is not None else None),
            "datenstand": gesamt, "messwerte": messwerte, "zustaende": zustaende, "alarm": alarm}


def _bridge_aufbereiten(bridge, eintraege, konfig, version, mapping_fehler):
    eintraege = {e["topic"]: e for e in eintraege}
    werte = []
    if konfig is not None:
        # Erst lesen, dann entfernen: Bei einem F3-Paar (Schalt- und Status-GA auf demselben Topic) darf die sendende
        # Zuordnung den Wert der meldenden nicht vorher wegnehmen (Befund R-2, 31.12.2026).
        for z in konfig.zuordnungen:
            if z.richtung not in MELDENDE_RICHTUNGEN:
                continue                                     # nur sendend: kein eigener Wert
            e = eintraege.get(z.topic)
            darstellung = bridge_darstellung(z.dpt, z.uebersetzung, e["wert"] if e else None)
            werte.append(dict(darstellung, bezeichnung=z.bezeichnung, topic=z.topic, ga=z.gruppenadresse, dpt=z.dpt,
                              aktiv=z.aktiv, uebersetzung=bool(z.uebersetzung), roh=e["wert"] if e else None,
                              quelle=e["quelle"] if e else None, zeit=e["zeit"] if e else None,
                              veraltet=e["veraltet"] if e else None))
        for z in konfig.zuordnungen:                         # Topics im Mapping zählen nicht als «ausserhalb»
            eintraege.pop(z.topic, None)
    ausserhalb = [{"topic": t, "roh": e["wert"], "quelle": e["quelle"], "zeit": e["zeit"], "veraltet": e["veraltet"]}
                  for t, e in sorted(eintraege.items())]
    return {"status": bridge["status"] if bridge else "unbekannt",
            "quelle": bridge["quelle"] if bridge else None, "zeit": bridge["zeit"] if bridge else None,
            "werte": werte, "ausserhalb_mapping": ausserhalb,
            "mapping": {"name": konfig.name, "version": version} if konfig is not None else None,
            "mapping_fehler": mapping_fehler}


def teams_aufbereiten(schnapp, teams_db, mappings, prozesse):
    """
    Gesamte Antwort aus der Momentaufnahme des Monitors (statusanzeige_momentaufnahme), den Teams der Datenbank
    ({nummer: {name, aktiv}}), den Mappings ({nummer: (konfig|None, version|None, fehler|None)}) und den
    Prozesszuständen ({nummer: zustand} oder None).
    """
    m = schnapp["monitor"]
    jetzt_ms, verbunden, vf = schnapp["jetzt_ms"], m["verbunden"], m["verbunden_folge"]
    liste = []
    for nummer in range(topics.MIN_TEAM, topics.MAX_TEAM + 1):
        roh = schnapp["teams"][nummer]
        db = teams_db.get(nummer, {"name": f"Team {nummer}", "aktiv": False})
        daten = bool(roh["simulator"] or roh["simulator_online"] or roh["bridge"] or roh["zustaende"])
        anzeigen, hinweis = team_anzeigen(db["aktiv"], daten)
        if not anzeigen:
            continue
        konfig, version, fehler = mappings.get(nummer, (None, None, None))
        liste.append({"nummer": nummer, "name": db["name"], "aktiv": db["aktiv"], "daten_empfangen": daten,
                      "hinweis": hinweis, "prozess": prozesse.get(nummer) if prozesse is not None else None,
                      "simulator": _simulator_aufbereiten(roh["simulator"], roh["simulator_online"], jetzt_ms,
                                                          verbunden, vf),
                      "bridge": _bridge_aufbereiten(roh["bridge"], roh["zustaende"], konfig, version, fehler)})
    return {"monitor": {k: m[k] for k in ("zustand", "basis", "abonniert", "verbunden")},
            "jetzt_ms": jetzt_ms, "veraltet_s": VERALTET_S, "teams": liste}


# ------------------------------------------------------------------ 2. Lese-API des Statusfensters

MAPPING_FEHLER_TEXT = "Das Team-Mapping konnte nicht gelesen werden – Details im Log."
TEAMS_FEHLER_TEXT = "Die Teams konnten nicht gelesen werden – Details im Log."
UNERWARTET_TEXT = "Unerwarteter Fehler der Statusanzeige – Details im Log."


def _antwort(ok, daten, fehler):
    return {"ok": ok, "daten": daten, "fehler": fehler}                    # E11, immer alle drei Schlüssel


class StatusApi:
    """
    JS-API des Statusfensters: genau eine öffentliche Methode, statusanzeige_abrufen(). Alle Attribute privat.
    Liest Monitor, Datenbank und Prozesszustand; schreibt, steuert und sendet nichts.
    """

    def __init__(self, verwaltung, monitor, simulatoren=None, uhr=time.monotonic):
        self._verwaltung = verwaltung
        self._monitor = monitor
        self._simulatoren = simulatoren
        self._uhr = uhr
        self._cache = {}                              # Team → (Zeitpunkt, (konfig, version, fehler))
        self._cache_sperre = threading.Lock()

    def _mapping_cache_leeren(self):
        """Nach einer Mapping-Änderung in der Dozenten-Anwendung (DozentenApi._mit_abgleich)."""
        with self._cache_sperre:
            self._cache.clear()

    def _mapping(self, team):
        jetzt = self._uhr()
        with self._cache_sperre:
            treffer = self._cache.get(team)
            if treffer and jetzt - treffer[0] <= MAPPING_CACHE_S:
                return treffer[1]
        try:
            gefunden = self._verwaltung._team_mapping_oder_none(team)
            wert = (gefunden[0], gefunden[1], None) if gefunden else (None, None, None)
        except (DatenbankFehler, sqlite3.Error, OSError):
            log.exception("AP14: Team-Mapping von Team %s konnte nicht gelesen werden", team)
            return (None, None, MAPPING_FEHLER_TEXT)                         # Fehler nicht zwischenspeichern
        with self._cache_sperre:
            self._cache[team] = (jetzt, wert)
        return wert

    def _prozesse(self):
        if self._simulatoren is None:
            return None
        try:
            antwort = self._simulatoren.status()
            if not antwort.get("ok"):
                return None
            return {s["team"]: s["zustand"] for s in antwort["daten"]}
        except Exception:
            log.exception("AP14: Prozesszustand der Simulatoren konnte nicht gelesen werden")
            return None

    def statusanzeige_abrufen(self, *zuviel):
        """Abfrage im Sekundentakt (E6). Nur lesend. Rückgabe E11 {ok, daten, fehler}."""
        try:
            if zuviel:
                return _antwort(False, {"art": "eingabe"}, f"Zu viele Argumente ({len(zuviel)} überzählig).")
            if self._monitor is None:
                return _antwort(False, {"art": "nicht_verfuegbar"}, "Der MQTT-Monitor ist nicht verfügbar.")
            try:                                                                # 1. Datenbank, ausserhalb des Monitors
                teams_db = {t["nummer"]: t for t in self._verwaltung.db.teams_liste()}
            except (DatenbankFehler, sqlite3.Error, OSError):
                log.exception("AP14: Teams konnten nicht gelesen werden")
                return _antwort(False, {"art": "datenbank"}, TEAMS_FEHLER_TEXT)
            prozesse = self._prozesse()
            schnapp = self._monitor.statusanzeige_momentaufnahme()            # 2. eine Sperrnahme im Monitor
            mappings = {}
            for nummer in range(topics.MIN_TEAM, topics.MAX_TEAM + 1):      # 3. Mappings nur angezeigter Teams
                roh = schnapp["teams"][nummer]
                daten = bool(roh["simulator"] or roh["simulator_online"] or roh["bridge"] or roh["zustaende"])
                if team_anzeigen(teams_db.get(nummer, {}).get("aktiv", False), daten)[0]:
                    mappings[nummer] = self._mapping(nummer)
            daten = teams_aufbereiten(schnapp, teams_db, mappings, prozesse)
            return _antwort(True, daten, None)
        except Exception:
            log.exception("AP14: Unerwarteter Fehler in statusanzeige_abrufen")
            return _antwort(False, {"art": "unerwartet"}, UNERWARTET_TEXT)


# ------------------------------------------------------------------ 3. Fensterverwaltung

TITEL = "Statusanzeige – Transferarbeit Gebäudeautomation"
FENSTER_OPTIONEN = {"width": 1600, "height": 900, "min_size": (900, 600), "text_select": True,
                    "confirm_close": False}


class StatusfensterFehler(RuntimeError):
    def __init__(self, art, text):
        super().__init__(text)
        self.art = art


class Statusfenster:
    """
    Öffnen, Hervorholen und Schliessen des Statusfensters (Konzept 4.2, L-1 bis L-8).
    Unter WinForms endet die Anwendung erst, wenn alle Fenster geschlossen sind (pywebview 6.2.1, winforms.py);
    deshalb schliesst das Ereignis «closed» des Hauptfensters das Statusfenster mit (L-4). Das Ereignis «closing»
    kommt vor der Rückfrage und wird bewusst nicht verwendet (L-5). Nachweis: AP14.1.
    """

    def __init__(self, status_api, url, webview_modul=None):
        self._api = status_api
        self._url = str(url)
        self._webview = webview_modul
        self._sperre = threading.Lock()
        self._fenster = None
        self._bereit = False
        self._beendet = False

    @property
    def bereit(self):
        return self._bereit

    @property
    def offen(self):
        return self._fenster is not None

    def haupt_einhaengen(self, hauptfenster):
        """Nur mit einem echten webview.Window (nachgebildete Fenster in Tests: Statusanzeige bleibt gesperrt)."""
        webview = self._webview_laden()
        if not isinstance(hauptfenster, webview.Window):
            log.info("Statusanzeige nicht verfügbar: kein echtes Hauptfenster.")
            return False
        hauptfenster.events.closed += self._haupt_geschlossen
        self._bereit = True
        return True

    def _webview_laden(self):
        if self._webview is None:
            import webview                                   # erst hier: Modul bleibt ohne Fenster testbar
            self._webview = webview
        return self._webview

    def oeffnen(self):
        """L-1/L-2/L-6: {"zustand": "neu"|"vorhanden"} oder StatusfensterFehler."""
        with self._sperre:
            if self._beendet:
                raise StatusfensterFehler("beendet", "Die Dozenten-Anwendung wird beendet.")
            if not self._bereit:
                raise StatusfensterFehler("nicht_verfuegbar", "Die Statusanzeige ist nicht verfügbar.")
            if self._fenster is not None:
                try:
                    self._fenster.restore()
                    self._fenster.show()
                except Exception:
                    log.warning("Statusfenster konnte nicht hervorgeholt werden", exc_info=True)
                return {"zustand": "vorhanden"}
            webview = self._webview_laden()
            fenster = webview.create_window(TITEL, url=self._url, js_api=self._api, **FENSTER_OPTIONEN)
            if fenster is None:
                raise StatusfensterFehler("fenster", "Das Statusfenster konnte nicht geöffnet werden.")
            fenster.events.closed += lambda: self._status_geschlossen(fenster)
            self._fenster = fenster
        log.info("Statusfenster geöffnet.")
        return {"zustand": "neu"}

    def _status_geschlossen(self, fenster):
        with self._sperre:
            if self._fenster is fenster:
                self._fenster = None
        log.info("Statusfenster geschlossen.")

    def _haupt_geschlossen(self):
        """L-4: Ereignis «closed» des Hauptfensters (Thread von pywebview)."""
        with self._sperre:
            self._beendet = True
            fenster = self._fenster
        if fenster is not None:
            log.info("Hauptfenster geschlossen – Statusfenster wird mit geschlossen.")
            try:
                fenster.destroy()
            except Exception:
                log.error("Statusfenster konnte nicht geschlossen werden", exc_info=True)

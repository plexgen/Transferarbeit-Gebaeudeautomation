"""
Mapping-Verwaltung der Dozenten-Anwendung (AP6, Etappe 3).

Abläufe für Vorlagen und Teamkopien auf Basis von common.datenbank, common.mapping und
common.import_export (Konzept AP6, Kapitel 5–8). Keine SQL-Anweisungen in diesem Modul.

Rückgaben sind normale Python-Werte; Fehler werden als verständliche Ausnahmen ausgelöst.
Das Rückgabeformat E11 {ok, daten, fehler} erzeugt erst die Python-API (api.py, Etappe 4).

Verbindliche Regeln (Konzept Kapitel 0):
- Jede Änderung und Löschung verlangt die erwartete Version (R2); 0 = «es darf noch nichts existieren».
- Eine bestehende Teamkopie wird nur mit ausdrücklicher Bestätigung ersetzt (R1, R5). Unterscheidet sich
  ihr Inhalt vom neuen, ist eine zweite Bestätigung nötig (R4, Schutzregel 6.2): Bei einer älteren
  Vorlagenversion ist nicht feststellbar, ob ein Unterschied vom Team oder von der Vorlage stammt –
  jeder Unterschied gilt deshalb als möglicherweise eigene Änderung.
- Jede Teamänderung in einer eigenen Transaktion; ein Fehler bei einem Team hält die anderen nicht auf (R7).
- Vorlagenvergleich nur mit der aktuellen Vorlagenversion (O4), keine Historie, Schema 1 (O2).

Entscheide F0–F3 (Etappe 3):
- F0/Variante b: Wird die Vorlage während des Zuweisens gelöscht, meldet VorlageGeloescht
  «Vorlage wurde inzwischen gelöscht – nichts gespeichert». Behandelt werden nur ein Fremdschlüsselfehler
  (sqlite_errorcode 787) und ein TypeError unmittelbar aus Datenbank.vorlage_zuweisen, jeweils nur wenn die
  Vorlage danach tatsächlich fehlt. Alle anderen Fehler werden unverändert weitergegeben.
- F1: Import einer Teamkopie ersetzt atomar und entfernt den Vorlagenbezug.
- F2: Existenz- und Schreibweisenprüfung vor dem Speichern einer Vorlage (Restzeitfenster dokumentiert).
- F3: Zuweisen prüft die Vorlagenversion aus der Vorschau (erwartete_vorlagenversion).
"""

import logging
import os
import re
import sqlite3
import traceback
from dataclasses import replace

from common import import_export as ie
from common import konfiguration as konf
from common import mapping, topics
from common.datenbank import Datenbank, DatenbankFehler, VersionsKonflikt

log = logging.getLogger(__name__)

MAX_ZUORDNUNGEN = ie.MAX_ZUORDNUNGEN
MAX_BESCHREIBUNG = 1000
VERGLEICHSFELDER = ("bezeichnung", "topic", "gruppenadresse", "dpt", "richtung", "uebersetzung", "aktiv")
ZIEL_FELDER = ("team", "erwartete_version", "erwartete_vorlagenversion", "ersetzen", "unterschiede_verwerfen")

STATUS_TEXT = {
    "kein_mapping": "kein Mapping",
    "ohne_vorlage": "ohne Vorlage",
    "entspricht_vorlage": "entspricht Vorlage v{aktuell}",
    "eigene_aenderungen": "eigene Änderungen (Vorlage v{aktuell})",
    "neue_version_inhalt_gleich": "neue Vorlagenversion v{aktuell} (Inhalt gleich)",
    "neue_version": "neue Vorlagenversion v{aktuell} – Unterschiede können eigene Änderungen enthalten",
}


# ------------------------------------------------------------------
# Ausnahmen
# ------------------------------------------------------------------

class MappingFehler(Exception):
    """Verständlicher Fehler der Mapping-Verwaltung; daten enthält strukturierte Angaben (für O7)."""

    def __init__(self, text, daten=None):
        super().__init__(text)
        self.daten = daten


class EingabeFehler(MappingFehler):
    """Ungültiger Aufrufwert (Typ oder Wertebereich)."""


class BestaetigungErforderlich(MappingFehler):
    """
    Eine ausdrückliche Bestätigung fehlt; es wurde nichts gespeichert.
    grund: "ersetzen" | "unterschiede_verwerfen" | "anderes_team"
    """

    def __init__(self, grund, text, daten=None):
        super().__init__(text, daten)
        self.grund = grund


class VorlageGeloescht(DatenbankFehler):
    """F0: Die Vorlage wurde zwischen Lesen und Schreiben gelöscht."""

    TEXT = "Vorlage wurde inzwischen gelöscht – nichts gespeichert"

    def __init__(self, name=None):
        super().__init__(self.TEXT)
        self.name = name


# ------------------------------------------------------------------
# Eingabeprüfung
# ------------------------------------------------------------------

def _version(wert, feld="erwartete_version", minimum=0):
    if isinstance(wert, bool) or not isinstance(wert, int) or wert < minimum:
        raise EingabeFehler(f"«{feld}» muss eine ganze Zahl ab {minimum} sein (erhalten: {wert!r}).")
    return wert


def _bool(wert, feld):
    if not isinstance(wert, bool):
        raise EingabeFehler(f"«{feld}» muss true oder false sein (erhalten: {wert!r}).")
    return wert


def _text(wert, feld):
    if not isinstance(wert, str) or not wert.strip():
        raise EingabeFehler(f"«{feld}» muss ein nicht leerer Text sein (erhalten: {wert!r}).")
    return wert


def _team(team):
    return topics.pruefe_team(team)


def _art(art):
    if art not in ("vorlage", "team"):
        raise EingabeFehler(f"«art» muss «vorlage» oder «team» sein (erhalten: {art!r}).")
    return art


def _beschreibung(wert):
    """Beschreibung einer Vorlage: null oder Text mit höchstens MAX_BESCHREIBUNG (1000) Zeichen (Vorgabe Auftraggeber)."""
    if wert is None:
        return None
    if not isinstance(wert, str):
        raise EingabeFehler(f"Beschreibung muss leer oder ein Text sein (erhalten: {type(wert).__name__}).")
    if len(wert) > MAX_BESCHREIBUNG:
        raise EingabeFehler(f"Beschreibung ist zu lang ({len(wert)} Zeichen, höchstens {MAX_BESCHREIBUNG}) "
                            "– nichts gespeichert.")
    return wert


def _konfig_aus_daten(daten, team):
    """
    Dict aus der Oberfläche → vollständig geprüfte MappingKonfiguration.
    team: None für Vorlagen, sonst die Teamnummer; eine abweichende Teamnummer in den Daten wird abgelehnt.
    """
    if not isinstance(daten, dict):
        raise mapping.ValidierungsFehler(["Mapping-Daten müssen ein Objekt sein."])
    ie.pruefe_anzahl_zuordnungen(daten)                       # O8: höchstens 500, auch beim Speichern
    konfig = mapping.konfiguration_aus_dict(daten)
    if "team" in daten and daten["team"] != team:
        erwartet = "keine Teamnummer (Vorlage)" if team is None else f"Team {team}"
        raise mapping.ValidierungsFehler([f"Teamnummer in den Daten ({daten['team']!r}) passt nicht: erwartet {erwartet}."])
    konfig = replace(konfig, team=team)
    mapping.validiere(konfig)
    return konfig


def _inhalt(konfig):
    return [z.als_dict() for z in konfig.zuordnungen]


def _schluessel(z):
    return z.bezeichnung.strip().casefold()


def unterschiede(bisher, neu):
    """
    Vergleich zweier Konfigurationen paarweise nach Bezeichnung (ohne Gross/Klein).
    bisher: z. B. die Teamkopie, neu: z. B. die aktuelle Vorlage oder der Importinhalt.
    """
    a = {_schluessel(z): z for z in bisher.zuordnungen}
    b = {_schluessel(z): z for z in neu.zuordnungen}
    geaendert, gleich = [], 0
    for s, z in a.items():
        if s not in b:
            continue
        felder = [{"feld": f, "bisher": getattr(z, f), "neu": getattr(b[s], f)}
                  for f in VERGLEICHSFELDER if getattr(z, f) != getattr(b[s], f)]
        if felder:
            geaendert.append({"bezeichnung": z.bezeichnung, "felder": felder})
        else:
            gleich += 1
    gemeinsam_a = [s for s in a if s in b]
    gemeinsam_b = [s for s in b if s in a]
    return {
        "nur_bisher": [z.bezeichnung for s, z in a.items() if s not in b],
        "nur_neu": [z.bezeichnung for s, z in b.items() if s not in a],
        "geaendert": geaendert,
        "gleich": gleich,
        "reihenfolge_geaendert": gemeinsam_a != gemeinsam_b,
        "inhalt_gleich": _inhalt(bisher) == _inhalt(neu),
    }


def export_dateiname(art, name, version, team=None):
    """Vorschlag für den Dateinamen (J7): vorlage_<name>_v<n>.json bzw. team<nn>_<name>_v<n>.json."""
    sauber = re.sub(r"[^0-9A-Za-zÄÖÜäöüÉÈÀéèà._-]+", "_", name).strip("._") or "mapping"
    sauber = sauber[:80]
    if art == "vorlage":
        return f"vorlage_{sauber}_v{version}.json"
    return f"team{_team(team):02d}_{sauber}_v{version}.json"


# ------------------------------------------------------------------
# Mapping-Verwaltung
# ------------------------------------------------------------------

class MappingVerwaltung:
    def __init__(self, db):
        self.db = db

    @classmethod
    def oeffnen(cls, pfad=None):
        """
        Datenbank öffnen (initialisieren) und Teams 1–10 sicherstellen (O5; nach initialisieren(), nicht darin).
        Gibt (MappingVerwaltung, neu angelegte Teamnummern) zurück.
        """
        db = Datenbank(pfad).initialisieren()
        return cls(db), db.teams_sicherstellen()

    # --- Hilfen ---

    def _team_mapping_oder_none(self, team):
        """(konfig, version, herkunft) oder None, wenn das (vorhandene) Team kein Mapping hat."""
        _team(team)
        try:
            return self.db.team_mapping_laden(team)
        except DatenbankFehler:
            if team in [t["nummer"] for t in self.db.teams_liste()]:
                return None
            raise

    def _team_mapping_mit_stand(self, team, versuche=3):
        """
        ((konfig, version, herkunft), geaendert) oder None. Der Änderungszeitpunkt wird nur übernommen,
        wenn seine Version zur gelesenen Teamkopie passt; sonst (gleichzeitige Änderung) wird neu gelesen.
        """
        for _ in range(versuche):
            gefunden = self._team_mapping_oder_none(team)
            if gefunden is None:
                return None
            stand = self.db.team_mapping_stand(team)
            if stand is not None and stand["version"] == gefunden[1]:
                return gefunden, stand["geaendert"]
        raise DatenbankFehler(f"Das Mapping von Team {team} wird gerade geändert – bitte neu laden.")

    def _vorlage_eintrag(self, name):
        return next((v for v in self.db.vorlagen_liste() if v["name"] == name), None)

    def _vorlage_existiert(self, name):
        return self._vorlage_eintrag(name) is not None

    def _status(self, konfig, herkunft, cache=None):
        if konfig is None:
            return {"status": "kein_mapping", "text": STATUS_TEXT["kein_mapping"], "vorlage": None,
                    "vorlage_version_kopie": None, "vorlage_version_aktuell": None, "inhalt_gleich": None}
        if herkunft is None:
            return {"status": "ohne_vorlage", "text": STATUS_TEXT["ohne_vorlage"], "vorlage": None,
                    "vorlage_version_kopie": None, "vorlage_version_aktuell": None, "inhalt_gleich": None}
        name, kopie_version = herkunft
        if cache is not None and name in cache:
            vorlage, aktuell = cache[name]
        else:
            try:
                vorlage, aktuell = self.db.vorlage_laden(name)
            except DatenbankFehler:       # nur bei gleichzeitigem Löschen möglich (R3 verhindert es sonst)
                return self._status(konfig, None)
            if cache is not None:
                cache[name] = (vorlage, aktuell)
        gleich = _inhalt(konfig) == _inhalt(vorlage)
        if kopie_version == aktuell:      # Vorlage seit dem Zuweisen unverändert → Unterschiede sind eigene Änderungen
            status = "entspricht_vorlage" if gleich else "eigene_aenderungen"
        else:                             # ältere (oder unerwartet neuere) Vorlagenversion: Herkunft der
            status = "neue_version_inhalt_gleich" if gleich else "neue_version"   # Unterschiede nicht bestimmbar
        return {"status": status, "text": STATUS_TEXT[status].format(aktuell=aktuell), "vorlage": name,
                "vorlage_version_kopie": kopie_version, "vorlage_version_aktuell": aktuell, "inhalt_gleich": gleich}

    @staticmethod
    def _herkunft_dict(herkunft):
        return {"vorlage": herkunft[0], "vorlage_version": herkunft[1]} if herkunft else None

    # --- Prüfen ---

    def pruefen(self, daten, team=None):
        """Prüft ohne zu speichern: {gueltig, fehlerliste}."""
        if team is not None:
            _team(team)
        try:
            konfig = _konfig_aus_daten(daten, team)
        except mapping.ValidierungsFehler as e:
            return {"gueltig": False, "fehlerliste": list(e.fehler)}
        return {"gueltig": True, "fehlerliste": [], "anzahl": len(konfig.zuordnungen)}

    # --- Vorlagen ---

    def vorlagen_liste(self):
        return self.db.vorlagen_liste()

    def vorlage_laden(self, name):
        _text(name, "name")
        konfig, version = self.db.vorlage_laden(name)
        eintrag = self._vorlage_eintrag(name)
        if eintrag is None:
            raise DatenbankFehler(f"Vorlage «{name}» existiert nicht.")
        return {"name": name, "beschreibung": eintrag["beschreibung"], "version": version,
                "geaendert": eintrag["geaendert"], "teams": eintrag["teams"], "zuordnungen": _inhalt(konfig)}

    def _schreibweise_pruefen(self, name, erwartete_version):
        """F2: Existenz und Schreibweise vor dem Speichern prüfen. Gibt den Listeneintrag oder None zurück."""
        liste = self.db.vorlagen_liste()
        genau = next((v for v in liste if v["name"] == name), None)
        aehnlich = next((v for v in liste if v["name"] != name and v["name"].casefold() == name.casefold()), None)
        if aehnlich:
            raise DatenbankFehler(f"Es gibt bereits die Vorlage «{aehnlich['name']}»; Vorlagennamen werden ohne "
                                  f"Unterscheidung von Gross-/Kleinschreibung verglichen – nichts gespeichert.")
        if erwartete_version == 0 and genau:
            raise DatenbankFehler(f"Vorlage «{name}» existiert bereits – nichts gespeichert.")
        if erwartete_version > 0 and not genau:
            raise DatenbankFehler(f"Vorlage «{name}» existiert nicht (mehr) – nichts gespeichert.")
        return genau

    def vorlage_speichern(self, daten, beschreibung, erwartete_version):
        """Neue Vorlage (erwartete_version 0) oder Änderung (zuletzt gelesene Version). Kopien bleiben unverändert (E8)."""
        _version(erwartete_version)
        beschreibung = _beschreibung(beschreibung)
        konfig = _konfig_aus_daten(daten, None)
        eintrag = self._schreibweise_pruefen(konfig.name, erwartete_version)
        version = self.db.vorlage_speichern(konfig, beschreibung, erwartete_version=erwartete_version)
        return {"name": konfig.name, "version": version, "teams_betroffen": eintrag["teams"] if eintrag else []}

    def vorlage_loeschen(self, name, erwartete_version):
        _text(name, "name")
        _version(erwartete_version, minimum=1)
        self.db.vorlage_loeschen(name, erwartete_version)
        return {"name": name}

    # --- Teamkopien ---

    def teams_uebersicht(self):
        cache, ergebnis = {}, []
        for t in self.db.teams_liste():
            gefunden = self._team_mapping_mit_stand(t["nummer"])
            if gefunden is None:
                ergebnis.append({"team": t["nummer"], "teamname": t["name"], "mapping": None,
                                 "status": self._status(None, None)})
                continue
            (konfig, version, herkunft), geaendert = gefunden
            ergebnis.append({"team": t["nummer"], "teamname": t["name"],
                             "mapping": {"name": konfig.name, "version": version, "geaendert": geaendert,
                                         "anzahl": len(konfig.zuordnungen), "herkunft": self._herkunft_dict(herkunft)},
                             "status": self._status(konfig, herkunft, cache)})
        return ergebnis

    def team_mapping_laden(self, team):
        gefunden = self._team_mapping_mit_stand(team)
        if gefunden is None:
            raise DatenbankFehler(f"Team {team} hat noch kein Mapping.")
        (konfig, version, herkunft), geaendert = gefunden
        return {"team": team, "name": konfig.name, "version": version, "geaendert": geaendert,
                "herkunft": self._herkunft_dict(herkunft), "status": self._status(konfig, herkunft),
                "zuordnungen": _inhalt(konfig)}

    def team_mapping_speichern(self, team, daten, erwartete_version):
        """Teamkopie bearbeiten (nur dieses Team, R7); der Vorlagenbezug bleibt erhalten."""
        _team(team)
        _version(erwartete_version)
        konfig = _konfig_aus_daten(daten, team)
        version = self.db.team_mapping_speichern(konfig, erwartete_version=erwartete_version)
        gespeichert, _, herkunft = self.db.team_mapping_laden(team)
        return {"team": team, "version": version, "status": self._status(gespeichert, herkunft)}

    def team_mapping_loeschen(self, team, erwartete_version):
        _team(team)
        _version(erwartete_version, minimum=1)
        self.db.team_mapping_loeschen(team, erwartete_version)
        return {"team": team}

    def vergleich(self, team):
        """Teamkopie ↔ aktuelle Vorlage (O4). bisher = Teamkopie, neu = Vorlage."""
        gefunden = self._team_mapping_oder_none(team)
        if gefunden is None:
            raise DatenbankFehler(f"Team {team} hat noch kein Mapping.")
        konfig, version, herkunft = gefunden
        status = self._status(konfig, herkunft)
        ergebnis = {"team": team, "version": version, "status": status, "unterschiede": None}
        if status["vorlage"]:
            vorlage, _ = self.db.vorlage_laden(status["vorlage"])
            ergebnis["unterschiede"] = unterschiede(konfig, vorlage)
        return ergebnis

    # --- Zuweisen, Übernehmen, Zurücksetzen ---

    def zuweisen_vorschau(self, name, teams):
        """Vorschau je Team für die Bestätigungsdialoge; liefert die Vorlagenversion (F3)."""
        _text(name, "name")
        if not isinstance(teams, list) or not teams:
            raise EingabeFehler("«teams» muss eine nicht leere Liste von Teamnummern sein.")
        for t in teams:
            _team(t)
        if len(set(teams)) != len(teams):
            raise EingabeFehler("Jedes Team darf nur einmal vorkommen.")
        vorlage, vorlagenversion = self.db.vorlage_laden(name)
        ergebnis = []
        for team in teams:
            gefunden = self._team_mapping_oder_none(team)
            if gefunden is None:
                ergebnis.append({"team": team, "aktion": "neu", "erwartete_version": 0, "bestehend": None,
                                 "unterschiede": None, "bestaetigungen": []})
                continue
            konfig, version, herkunft = gefunden
            u = unterschiede(konfig, vorlage)
            ergebnis.append({"team": team, "aktion": "ersetzen", "erwartete_version": version,
                             "bestehend": {"version": version, "herkunft": self._herkunft_dict(herkunft),
                                           "status": self._status(konfig, herkunft)},
                             "unterschiede": u,
                             "bestaetigungen": ["ersetzen"] + ([] if u["inhalt_gleich"] else ["unterschiede_verwerfen"])})
        return {"vorlage": name, "vorlagenversion": vorlagenversion, "teams": ergebnis}

    @staticmethod
    def _ziel_pruefen(ziel):
        if not isinstance(ziel, dict):
            raise EingabeFehler("Jedes Ziel muss ein Objekt sein.")
        fehlend = [f for f in ZIEL_FELDER if f not in ziel]
        unbekannt = [f for f in ziel if f not in ZIEL_FELDER]
        if fehlend or unbekannt:
            raise EingabeFehler("Ziel ungültig: " + "; ".join(
                [f"Feld «{f}» fehlt" for f in fehlend] + [f"unbekanntes Feld «{f}»" for f in unbekannt]) + ".")
        _team(ziel["team"])
        _version(ziel["erwartete_version"])
        _version(ziel["erwartete_vorlagenversion"], "erwartete_vorlagenversion", minimum=1)
        _bool(ziel["ersetzen"], "ersetzen")
        _bool(ziel["unterschiede_verwerfen"], "unterschiede_verwerfen")
        return ziel

    def _ist_geloeschte_vorlage(self, fehler, name):
        """
        F0: Nur diese zwei Fälle gelten als «Vorlage inzwischen gelöscht», jeweils nur wenn die Vorlage
        danach tatsächlich fehlt:
        - sqlite3.IntegrityError mit sqlite_errorcode 787 (SQLITE_CONSTRAINT_FOREIGNKEY)
        - TypeError, der unmittelbar in Datenbank.vorlage_zuweisen entstanden ist (innerster Rahmen)
        """
        if isinstance(fehler, sqlite3.IntegrityError):
            passt = getattr(fehler, "sqlite_errorcode", None) == sqlite3.SQLITE_CONSTRAINT_FOREIGNKEY
        elif isinstance(fehler, TypeError):
            rahmen = traceback.extract_tb(fehler.__traceback__)
            passt = bool(rahmen) and rahmen[-1].name == "vorlage_zuweisen" and \
                os.path.normcase(os.path.abspath(rahmen[-1].filename)) == \
                os.path.normcase(os.path.abspath(Datenbank.vorlage_zuweisen.__code__.co_filename))
        else:
            passt = False
        return passt and not self._vorlage_existiert(name)

    def vorlage_zuweisen_team(self, name, ziel):
        """
        Zuweisen an genau ein Team (eigene Transaktion). Ablauf:
        Vorlagenversion = Vorschau (F3) → Teamversion = erwartet (R2) → bestehende Kopie nur mit «ersetzen»
        (R1, R5) → Unterschiede nur mit «unterschiede_verwerfen» (R4) → Datenbank.vorlage_zuweisen.
        Unerwartete Fehler werden unverändert weitergegeben.
        """
        _text(name, "name")
        self._ziel_pruefen(ziel)
        team, erwartet = ziel["team"], ziel["erwartete_version"]
        vorlage, vorlagenversion = self.db.vorlage_laden(name)
        if vorlagenversion != ziel["erwartete_vorlagenversion"]:
            raise VersionsKonflikt(f"Vorlage «{name}» wurde seit der Vorschau geändert (Version {vorlagenversion}, "
                                   f"Vorschau zeigte {ziel['erwartete_vorlagenversion']}). Bitte eine neue Vorschau "
                                   "erstellen – nichts gespeichert.")
        gefunden = self._team_mapping_oder_none(team)
        if gefunden is None:
            if erwartet != 0:
                raise VersionsKonflikt(f"Team {team} hat kein Mapping mehr (erwartet Version {erwartet}) – "
                                       "nichts gespeichert.")
        else:
            konfig, version, herkunft = gefunden
            if version != erwartet:
                raise VersionsKonflikt(f"Mapping von Team {team} wurde inzwischen geändert (Version {version}, "
                                       f"erwartet {erwartet}) – nichts gespeichert.")
            u = unterschiede(konfig, vorlage)
            daten = {"team": team, "version": version, "status": self._status(konfig, herkunft), "unterschiede": u}
            if not ziel["ersetzen"]:
                raise BestaetigungErforderlich("ersetzen", f"Team {team} hat bereits ein Mapping (Version {version}). "
                                               "Ersetzen muss ausdrücklich bestätigt werden – nichts gespeichert.", daten)
            if not u["inhalt_gleich"] and not ziel["unterschiede_verwerfen"]:
                raise BestaetigungErforderlich(
                    "unterschiede_verwerfen", f"Die Teamkopie von Team {team} unterscheidet sich von der Vorlage. Diese "
                    "Unterschiede können eigene Änderungen enthalten und gehen beim Ersetzen verloren. Verwerfen muss "
                    "ausdrücklich bestätigt werden – nichts gespeichert.", daten)
        try:
            neue_version = self.db.vorlage_zuweisen(name, team, erwartete_version=erwartet)
        except (sqlite3.IntegrityError, TypeError) as e:
            if self._ist_geloeschte_vorlage(e, name):
                raise VorlageGeloescht(name) from e
            raise
        konfig, version, herkunft = self.db.team_mapping_laden(team)
        # Restzeitfenster F3: Datenbank.vorlage_zuweisen liest die Vorlage erneut; die tatsächlich
        # zugewiesene Version wird deshalb aus der gespeicherten Herkunft gemeldet.
        return {"team": team, "version": neue_version,
                "vorlagenversion": herkunft[1] if version == neue_version and herkunft else None}

    def vorlage_zuweisen(self, name, ziele):
        """
        Zuweisen an mehrere Teams. Alle Ziele werden zuerst auf Form geprüft (sonst wird nichts getan);
        danach jedes Team einzeln in einer eigenen Transaktion. Ergebnis pro Team:
        {team, ok: True, version, vorlagenversion} oder {team, ok: False, fehler, grund?, daten?, unerwartet?}.
        """
        _text(name, "name")
        if not isinstance(ziele, list) or not ziele:
            raise EingabeFehler("«ziele» muss eine nicht leere Liste sein.")
        for ziel in ziele:
            self._ziel_pruefen(ziel)
        if len({z["team"] for z in ziele}) != len(ziele):
            raise EingabeFehler("Jedes Team darf nur einmal vorkommen.")
        ergebnisse = []
        for ziel in ziele:
            try:
                ergebnisse.append(dict(self.vorlage_zuweisen_team(name, ziel), ok=True))
            except (DatenbankFehler, MappingFehler, mapping.ValidierungsFehler, topics.TopicFehler) as e:
                eintrag = {"team": ziel["team"], "ok": False, "fehler": str(e)}
                if isinstance(e, BestaetigungErforderlich):
                    eintrag.update(grund=e.grund, daten=e.daten)
                ergebnisse.append(eintrag)
            except Exception:
                # Fehler bei einem Team darf die anderen nicht aufhalten (R7); Details nur im Log (E11).
                log.exception("Unerwarteter Fehler beim Zuweisen von «%s» an Team %s", name, ziel["team"])
                ergebnisse.append({"team": ziel["team"], "ok": False, "unerwartet": True,
                                   "fehler": "Unerwarteter Fehler – Details im Log; für dieses Team nichts gespeichert."})
        return {"ergebnisse": ergebnisse}

    def vorlage_uebernehmen(self, team, erwartete_version, erwartete_vorlagenversion, ersetzen, unterschiede_verwerfen):
        """
        Neue Vorlagenversion übernehmen bzw. auf die Vorlage zurücksetzen: erneutes Zuweisen der aktuellen
        Version derselben Vorlage (O4: eine ältere ist nicht verfügbar). Vorschau: vergleich(team).
        """
        gefunden = self._team_mapping_oder_none(team)
        if gefunden is None or gefunden[2] is None:
            raise DatenbankFehler(f"Team {team} hat keine Teamkopie mit Vorlagenbezug – nichts gespeichert.")
        return self.vorlage_zuweisen_team(gefunden[2][0], {
            "team": team, "erwartete_version": erwartete_version, "erwartete_vorlagenversion": erwartete_vorlagenversion,
            "ersetzen": ersetzen, "unterschiede_verwerfen": unterschiede_verwerfen})

    auf_vorlage_zuruecksetzen = vorlage_uebernehmen

    # --- Export ---

    def export_daten_vorlage(self, name):
        _text(name, "name")
        konfig, version = self.db.vorlage_laden(name)
        herkunft = {"version": version, "vorlage": None, "vorlage_version": None}
        return ie.exportiere(konfig, herkunft), export_dateiname("vorlage", name, version)

    def export_daten_team(self, team):
        gefunden = self._team_mapping_oder_none(team)
        if gefunden is None:
            raise DatenbankFehler(f"Team {team} hat noch kein Mapping.")
        konfig, version, h = gefunden
        herkunft = {"version": version, "vorlage": h[0] if h else None, "vorlage_version": h[1] if h else None}
        return ie.exportiere(konfig, herkunft), export_dateiname("team", konfig.name, version, team)

    @staticmethod
    def _schreiben(pfad, daten):
        if not isinstance(pfad, (str, os.PathLike)) or not str(pfad).strip():
            raise EingabeFehler("Zielpfad fehlt.")
        konf.speichere_json_atomar(pfad, daten)          # atomar (E15): bestehende Datei bleibt bei Fehlern
        return {"pfad": str(pfad)}

    def export_vorlage(self, name, pfad):
        return self._schreiben(pfad, self.export_daten_vorlage(name)[0])

    def export_team(self, team, pfad):
        return self._schreiben(pfad, self.export_daten_team(team)[0])

    # --- Import ---

    def import_lesen(self, pfad, art, ziel_team=None):
        """
        Importdatei lesen und vollständig prüfen (1 MB vor und beim Lesen, 500 Zuordnungen, Format 1,
        Herkunft, Inhalt); speichert nichts. Gibt eine Vorschau zurück, deren «daten» unverändert
        an import_uebernehmen zurückgegeben werden.
        """
        _art(art)
        if art == "team":
            _team(ziel_team)
        elif ziel_team is not None:
            raise EingabeFehler("Beim Import einer Vorlage gibt es kein Zielteam.")
        if not isinstance(pfad, (str, os.PathLike)) or not str(pfad).strip():
            raise EingabeFehler("Dateipfad fehlt.")
        roh = ie.lade_importdatei(pfad)
        ie.pruefe_anzahl_zuordnungen(roh)
        konfig, herkunft = ie.importiere_mit_herkunft(roh)
        self._art_passt(konfig, art)
        vorschau = {"art": art, "name": konfig.name, "team_datei": konfig.team, "ziel_team": ziel_team,
                    "anzahl": len(konfig.zuordnungen), "herkunft": herkunft, "daten": roh,
                    "bestehend": None, "unterschiede": None, "bestaetigungen": []}
        if art == "vorlage":
            eintrag = self._vorlage_eintrag(konfig.name)
            aehnlich = next((v["name"] for v in self.db.vorlagen_liste()
                             if v["name"] != konfig.name and v["name"].casefold() == konfig.name.casefold()), None)
            vorschau["namenskonflikt"] = aehnlich
            if eintrag:
                bisher, _ = self.db.vorlage_laden(konfig.name)
                vorschau.update(bestehend={"version": eintrag["version"], "teams": eintrag["teams"]},
                                unterschiede=unterschiede(bisher, konfig), bestaetigungen=["ersetzen"])
        else:
            vorschau["anderes_team"] = konfig.team != ziel_team
            if vorschau["anderes_team"]:
                vorschau["bestaetigungen"].append("anderes_team")
            gefunden = self._team_mapping_oder_none(ziel_team)
            if gefunden:
                bisher, version, h = gefunden
                u = unterschiede(bisher, replace(konfig, team=ziel_team))
                vorschau.update(bestehend={"version": version, "herkunft": self._herkunft_dict(h),
                                           "status": self._status(bisher, h)}, unterschiede=u)
                vorschau["bestaetigungen"] += ["ersetzen"] + ([] if u["inhalt_gleich"] else ["unterschiede_verwerfen"])
        return vorschau

    @staticmethod
    def _art_passt(konfig, art):
        if art == "vorlage" and not konfig.ist_vorlage:
            raise mapping.ValidierungsFehler(["Die Datei enthält eine Teamkopie, erwartet wird eine Vorlage."])
        if art == "team" and konfig.ist_vorlage:
            raise mapping.ValidierungsFehler(["Die Datei enthält eine Vorlage, erwartet wird eine Teamkopie."])

    def import_uebernehmen(self, art, daten, ziel_team=None, erwartete_version=0, ersetzen=False,
                           unterschiede_verwerfen=False, anderes_team_bestaetigt=False):
        """
        Übernimmt die Vorschau-Daten nach erneuter vollständiger Prüfung (inkl. 500 Zuordnungen) in einer
        Transaktion. Vorlage: neu oder Ersatz (Beschreibung bleibt erhalten). Teamkopie: atomar ersetzt,
        ohne Vorlagenbezug (F1); nur das Zielteam wird geändert (R7).
        """
        _art(art)
        _version(erwartete_version)
        _bool(ersetzen, "ersetzen")
        _bool(unterschiede_verwerfen, "unterschiede_verwerfen")
        _bool(anderes_team_bestaetigt, "anderes_team_bestaetigt")
        if not isinstance(daten, dict):
            raise mapping.ValidierungsFehler(["Datei enthält kein JSON-Objekt."])
        ie.pruefe_anzahl_zuordnungen(daten)
        konfig, herkunft = ie.importiere_mit_herkunft(daten)
        self._art_passt(konfig, art)

        if art == "vorlage":
            if ziel_team is not None:
                raise EingabeFehler("Beim Import einer Vorlage gibt es kein Zielteam.")
            if erwartete_version == 0:                       # als neue Vorlage
                bestehend = self._vorlage_eintrag(konfig.name)
                if bestehend:
                    raise BestaetigungErforderlich(
                        "ersetzen", f"Vorlage «{konfig.name}» existiert bereits (Version {bestehend['version']}). "
                        "Ersetzen muss ausdrücklich bestätigt werden – nichts gespeichert.",
                        {"version": bestehend["version"], "teams": bestehend["teams"]})
                self._schreibweise_pruefen(konfig.name, 0)  # andere Schreibweise vorhanden → abgelehnt (D6)
                beschreibung = None
            else:                                            # bestehende Vorlage ersetzen
                eintrag = self._schreibweise_pruefen(konfig.name, erwartete_version)
                if not ersetzen:
                    raise BestaetigungErforderlich(
                        "ersetzen", f"Vorlage «{konfig.name}» wird ersetzt. Ersetzen muss ausdrücklich bestätigt "
                        "werden – nichts gespeichert.", {"version": eintrag["version"], "teams": eintrag["teams"]})
                beschreibung = eintrag["beschreibung"]       # das Format enthält keine Beschreibung
            version = self.db.vorlage_speichern(konfig, beschreibung, erwartete_version=erwartete_version)
            return {"art": art, "name": konfig.name, "version": version}

        _team(ziel_team)
        if konfig.team != ziel_team:
            if not anderes_team_bestaetigt:
                raise BestaetigungErforderlich(
                    "anderes_team", f"Die Datei gehört zu Team {konfig.team}, Ziel ist Team {ziel_team}. Das muss "
                    "ausdrücklich bestätigt werden – nichts gespeichert.", {"team_datei": konfig.team})
            konfig = replace(konfig, team=ziel_team)
        gefunden = self._team_mapping_oder_none(ziel_team)
        if gefunden is None:
            if erwartete_version != 0:
                raise VersionsKonflikt(f"Team {ziel_team} hat kein Mapping mehr (erwartet Version {erwartete_version}) "
                                       "– nichts gespeichert.")
        else:
            bisher, version, h = gefunden
            if version != erwartete_version:
                raise VersionsKonflikt(f"Mapping von Team {ziel_team} wurde inzwischen geändert (Version {version}, "
                                       f"erwartet {erwartete_version}) – nichts gespeichert.")
            u = unterschiede(bisher, konfig)
            daten_b = {"team": ziel_team, "version": version, "status": self._status(bisher, h), "unterschiede": u}
            if not ersetzen:
                raise BestaetigungErforderlich("ersetzen", f"Team {ziel_team} hat bereits ein Mapping (Version {version}). "
                                               "Ersetzen muss ausdrücklich bestätigt werden – nichts gespeichert.", daten_b)
            if not u["inhalt_gleich"] and not unterschiede_verwerfen:
                raise BestaetigungErforderlich(
                    "unterschiede_verwerfen", f"Die Teamkopie von Team {ziel_team} unterscheidet sich vom Import. "
                    "Diese Unterschiede gehen verloren. Verwerfen muss ausdrücklich bestätigt werden – nichts "
                    "gespeichert.", daten_b)
        version = self.db.team_mapping_ersetzen_ohne_vorlage(konfig, erwartete_version)
        return {"art": art, "name": konfig.name, "team": ziel_team, "version": version,
                "status": self._status(konfig, None)}

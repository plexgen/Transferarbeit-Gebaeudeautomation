"""
Logik des Mapping-Editors der Teams (AP13, E37) ohne Tkinter.

Ein EditorModell gehört genau einem Team und arbeitet nur in dessen Teamordner
(%LOCALAPPDATA%\\Transferarbeit-GA\\bridge\\team<n>, derselbe Ordner wie die Bridge):

    team_mapping.json          Arbeitsdatei des Teams (massgebend, E37); schreibt nur der Editor
    editor_sicherungen\\        vorherige Fassungen der Arbeitsdatei (höchstens MAX_SICHERUNGEN)
    aktive_konfiguration.json  aktive Konfiguration der Bridge (E15); der Editor liest sie nur

Format: Austauschformat 1 (common.import_export), Art «team», eigene Teamnummer. Vor jedem Speichern und Exportieren
läuft dieselbe Prüfkette wie bei der Übernahme in die Bridge (pruefe_wie_bridge); ungültige Konfigurationen werden
nie geschrieben. Geschrieben wird atomar (common.konfiguration.speichere_json_atomar).

Schutz (Konzept AP13, Kapitel 4):
- Teamtrennung: nur Teamdateien des eigenen Teams; eine Vorlage wird nur als Kopie für das Team geöffnet.
- Konflikt: Fingerabdruck der Arbeitsdatei beim Laden; weicht er vor dem Speichern ab, wird nicht gespeichert
  (Konflikt), bis das Team neu lädt oder das Überschreiben ausdrücklich wählt.
- Ersetzen: Stammt der Inhalt nicht aus der Arbeitsdatei (Neu, andere Datei, Vorlage, aktive Konfiguration,
  Sicherung) und unterscheidet er sich von ihr, verlangt das Speichern eine Bestätigung.
- Sicherung: vor jedem Überschreiben der Arbeitsdatei eine Kopie in editor_sicherungen.
- Export: nie auf die aktive Datei der Bridge, die Arbeitsdatei, eine Vorlage oder die Datei eines anderen Teams.
"""

import hashlib
import json
import os
import re
import tempfile
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

from bridge import einstellungen
from bridge.aktive_konfig import _pruefe_kodierbar
from bridge.engine import EngineTabelle
from common import import_export as ie
from common import konfiguration as konf
from common import mapping, topics

ARBEITSDATEI = "team_mapping.json"
SICHERUNGSORDNER = "editor_sicherungen"
SPERRDATEI = "editor.lock"
MAX_SICHERUNGEN = 20
SICHERUNG_MUSTER = re.compile(r"^team_mapping_(\d{8}-\d{6}-\d{6})\.json$")

QUELLE_TEXT = {
    "neu": "neue Konfiguration",
    "arbeitsdatei": "Arbeitsdatei",
    "datei": "geöffnete Datei",
    "vorlage": "Vorlage (als Kopie für das Team)",
    "aktive": "aktive Konfiguration der Bridge",
    "sicherung": "Sicherung",
}


class EditorFehler(RuntimeError):
    """Verständlicher Fehler für die Anzeige (nichts wurde geschrieben)."""


class Konflikt(EditorFehler):
    """Die Arbeitsdatei wurde seit dem Laden ausserhalb dieses Editors geändert, angelegt oder gelöscht."""


class BestaetigungNoetig(EditorFehler):
    """Die Aktion ist nur nach ausdrücklicher Bestätigung erlaubt (grund: «ersetzen» oder «ueberschreiben»)."""

    def __init__(self, grund, text):
        self.grund = grund
        super().__init__(text)


@dataclass(frozen=True)
class Pruefergebnis:
    gueltig: bool
    fehler: tuple = ()
    hinweise: tuple = ()
    daten: dict | None = None          # Exportdaten (nur wenn gültig)


@dataclass(frozen=True)
class Speicherergebnis:
    pfad: Path
    sicherung: Path | None
    hinweise: tuple = ()


def fingerabdruck(pfad):
    """SHA-256 des Dateiinhalts oder None, wenn die Datei fehlt."""
    try:
        return hashlib.sha256(Path(pfad).read_bytes()).hexdigest()
    except FileNotFoundError:
        return None
    except OSError as e:
        raise EditorFehler(f"Datei «{Path(pfad).name}» kann nicht gelesen werden ({e}).") from e


def _json_text(daten):
    """Wie speichere_json_atomar (ensure_ascii=False, indent=2): Grundlage für die Grössenprüfung."""
    return json.dumps(daten, ensure_ascii=False, indent=2)


def pruefe_wie_bridge(daten, team):
    """
    Prüfkette der Bridge-Übernahme (bridge.aktive_konfig.AktiveKonfiguration.uebernehmen, Schritte 1–5) ohne
    Speichern: Kodierbarkeit, Grösse (1 MB), Anzahl (500), Format/Art/eigenes Team/Inhalt, Engine-Tabelle.
    Gibt (konfig, herkunft, hinweise) zurück oder löst mapping.ValidierungsFehler aus.
    """
    _pruefe_kodierbar(daten)
    groesse = len(_json_text(daten).encode("utf-8"))
    if groesse > ie.MAX_DATEI_BYTES:
        raise mapping.ValidierungsFehler([f"Die Konfiguration ist zu gross ({groesse} Bytes, höchstens "
                                          f"{ie.MAX_DATEI_BYTES} Bytes); die Bridge würde sie nicht annehmen."])
    ie.pruefe_anzahl_zuordnungen(daten)
    if isinstance(daten, dict) and daten.get("art") == "team" and isinstance(daten.get("team"), int) \
            and not isinstance(daten.get("team"), bool) and daten.get("team") != team:
        raise mapping.ValidierungsFehler([f"Die Datei gehört zu Team {daten['team']}; dieser Editor bearbeitet nur "
                                          f"Team {team}."])
    konfig, herkunft = ie.importiere_mit_herkunft(daten, erwartetes_team=team)
    EngineTabelle.aus_konfiguration(konfig)
    return konfig, herkunft, tuple(mapping.hinweise(konfig))


def _kopie(z):
    return replace(z, uebersetzung=dict(z.uebersetzung) if z.uebersetzung else None)


def _gleicher_pfad(a, b):
    try:
        return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))
    except (TypeError, ValueError):
        return False


class EditorModell:
    """Bearbeitungsstand eines Teams. Alle Änderungen bleiben im Speicher, bis speichern() oder exportieren()."""

    def __init__(self, team, ordner):
        self.team = topics.pruefe_team(team)
        self.ordner = Path(ordner)
        self.arbeitsdatei = self.ordner / ARBEITSDATEI
        self.aktive_datei = einstellungen.pfad_aktive_konfig(self.team, self.ordner)
        self.sicherungsordner = self.ordner / SICHERUNGSORDNER
        self.neu()

    # --- Zustand ---

    @property
    def quelle_text(self):
        text = QUELLE_TEXT[self.quelle_art]
        return f"{text}: {self.quelle.name}" if self.quelle is not None and self.quelle_art != "arbeitsdatei" else text

    def inhalt(self):
        """Vergleichbarer Inhalt (Name und Zuordnungen in Reihenfolge)."""
        return (self.name, [z.als_dict() for z in self.zuordnungen])

    def konfiguration(self):
        return mapping.MappingKonfiguration(name=self.name, team=self.team,
                                            zuordnungen=[_kopie(z) for z in self.zuordnungen])

    def _setzen(self, konfig, herkunft, quelle, art):
        self.name = konfig.name
        self.zuordnungen = [_kopie(z) for z in konfig.zuordnungen]
        self.herkunft = dict(herkunft) if herkunft else None
        self.quelle, self.quelle_art = quelle, art
        self._geladen = self.inhalt()
        self._stempel = fingerabdruck(self.arbeitsdatei)       # Stand der Arbeitsdatei, gegen den gespeichert wird
        self.geaendert = False

    def _geaendert(self):
        self.geaendert = True

    # --- Laden ---

    def neu(self, name=None):
        """Leere Konfiguration für das Team (noch nicht gespeichert)."""
        self._setzen(mapping.MappingKonfiguration(name=name or f"Team {self.team}", team=self.team), None, None, "neu")

    def arbeitsdatei_vorhanden(self):
        return self.arbeitsdatei.is_file()

    def arbeitsdatei_laden(self):
        if not self.arbeitsdatei.is_file():
            raise EditorFehler("Es gibt noch keine Arbeitsdatei. Mit «Speichern» wird sie angelegt.")
        self._laden(self.arbeitsdatei, "arbeitsdatei")

    def aktive_laden(self):
        """Aktive Konfiguration der Bridge als Ausgangspunkt (nur lesen; gespeichert wird in die Arbeitsdatei)."""
        if not self.aktive_datei.is_file():
            raise EditorFehler("Die Bridge dieses Teams hat noch keine aktive Konfiguration.")
        self._laden(self.aktive_datei, "aktive")

    def datei_laden(self, pfad):
        """Teamdatei des eigenen Teams oder Vorlage (wird zur Kopie für das Team). Andere Dateien: Fehler."""
        pfad = Path(pfad)
        if _gleicher_pfad(pfad, self.arbeitsdatei):
            return self.arbeitsdatei_laden()
        if _gleicher_pfad(pfad, self.aktive_datei):
            art = "aktive"
        elif _gleicher_pfad(pfad.parent, self.sicherungsordner):
            art = "sicherung"
        else:
            art = "datei"
        self._laden(pfad, art)

    def _laden(self, pfad, art):
        daten = ie.lade_importdatei(pfad)                       # KonfigurationsFehler bei Lesefehlern
        if isinstance(daten, dict) and daten.get("art") == "vorlage":
            vorlage, _ = ie.importiere_mit_herkunft(daten)      # vollständig geprüft
            kopie = mapping.kopie_fuer_team(vorlage, self.team)
            pruefe_wie_bridge(ie.exportiere(kopie), self.team)
            self._setzen(kopie, None, pfad, "vorlage")
            self.geaendert = True                               # Inhalt steht noch nicht in der Arbeitsdatei
            return
        konfig, herkunft, _ = pruefe_wie_bridge(daten, self.team)
        self._setzen(konfig, herkunft, pfad, art)
        if art != "arbeitsdatei":
            self.geaendert = self.inhalt() != self._inhalt_arbeitsdatei()

    def _inhalt_arbeitsdatei(self):
        """Inhalt der gespeicherten Arbeitsdatei oder None (fehlt oder unlesbar)."""
        try:
            k = ie.importiere(konf.lade_json(self.arbeitsdatei), erwartetes_team=self.team)
        except (konf.KonfigurationsFehler, mapping.ValidierungsFehler):
            return None
        return (k.name, [z.als_dict() for z in k.zuordnungen])

    # --- Bearbeiten ---

    def name_setzen(self, name):
        if name != self.name:
            self.name = name
            self._geaendert()

    def _index(self, index):
        if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < len(self.zuordnungen):
            raise EditorFehler("Keine gültige Zuordnung ausgewählt.")
        return index

    def hinzufuegen(self, zuordnung, position=None):
        if len(self.zuordnungen) >= ie.MAX_ZUORDNUNGEN:
            raise EditorFehler(f"Höchstens {ie.MAX_ZUORDNUNGEN} Zuordnungen.")
        position = len(self.zuordnungen) if position is None else max(0, min(position, len(self.zuordnungen)))
        self.zuordnungen.insert(position, _kopie(zuordnung))
        self._geaendert()
        return position

    def ersetzen(self, index, zuordnung):
        self.zuordnungen[self._index(index)] = _kopie(zuordnung)
        self._geaendert()

    def loeschen(self, index):
        entfernt = self.zuordnungen.pop(self._index(index))
        self._geaendert()
        return entfernt

    def aktiv_setzen(self, index, aktiv):
        z = self.zuordnungen[self._index(index)]
        if z.aktiv is not bool(aktiv):
            self.zuordnungen[index] = replace(z, aktiv=bool(aktiv))
            self._geaendert()

    def verschieben(self, index, schritt):
        index = self._index(index)
        ziel = max(0, min(index + schritt, len(self.zuordnungen) - 1))
        if ziel != index:
            self.zuordnungen.insert(ziel, self.zuordnungen.pop(index))
            self._geaendert()
        return ziel

    def duplizieren(self, index):
        """Kopie direkt darunter, inaktiv (sonst verletzte sie die Topic-Regeln), mit eindeutiger Bezeichnung."""
        z = self.zuordnungen[self._index(index)]
        vorhanden = {x.bezeichnung.strip().casefold() for x in self.zuordnungen if isinstance(x.bezeichnung, str)}
        basis = f"{z.bezeichnung} (Kopie"
        name, n = f"{basis})", 2
        while name.casefold() in vorhanden:
            name, n = f"{basis} {n})", n + 1
        return self.hinzufuegen(replace(_kopie(z), bezeichnung=name[:mapping.MAX_BEZEICHNUNG], aktiv=False), index + 1)

    def kandidat_pruefen(self, zuordnung, index=None):
        """
        Prüfung für den Bearbeitungsdialog: (feldfehler, neue_konflikte).
        feldfehler: Fehler der Zuordnung selbst (verhindern das Übernehmen);
        neue_konflikte: Fehler der Gesamtkonfiguration, die erst durch diese Änderung entstehen.
        """
        nr = (len(self.zuordnungen) if index is None else self._index(index)) + 1
        feld = mapping.pruefe_zuordnung(zuordnung, nr)
        vorher = mapping.pruefe_konfiguration(self.konfiguration())
        liste = [_kopie(z) for z in self.zuordnungen]
        if index is None:
            liste.append(_kopie(zuordnung))
        else:
            liste[index] = _kopie(zuordnung)
        nachher = mapping.pruefe_konfiguration(mapping.MappingKonfiguration(self.name, self.team, liste))
        neu = [f for f in nachher if f not in vorher and f not in feld]
        return feld, neu

    # --- Prüfen, Speichern, Export ---

    def _herkunft_fuer_datei(self):
        """Herkunft nur, solange der Inhalt dem geladenen Stand entspricht (Konzept AP13, Kapitel 3)."""
        return self.herkunft if self.herkunft and self.inhalt() == self._geladen else None

    def pruefen(self):
        konfig = self.konfiguration()
        fehler = mapping.pruefe_konfiguration(konfig)
        if fehler:
            return Pruefergebnis(False, tuple(fehler), tuple(self._hinweise_sicher(konfig)))
        try:
            daten = ie.exportiere(konfig, self._herkunft_fuer_datei())
            _, _, hinweise = pruefe_wie_bridge(daten, self.team)
        except mapping.ValidierungsFehler as e:
            return Pruefergebnis(False, tuple(e.fehler))
        return Pruefergebnis(True, (), hinweise, daten)

    @staticmethod
    def _hinweise_sicher(konfig):
        try:
            return mapping.hinweise(konfig)
        except Exception:                                       # noqa: BLE001 – Hinweise nur bei gültigen Daten
            return []

    def unterscheidet_sich_von_arbeitsdatei(self):
        return self.inhalt() != self._inhalt_arbeitsdatei()

    def speichern(self, ersetzen_bestaetigt=False, konflikt_ueberschreiben=False):
        """
        In die Arbeitsdatei speichern. Reihenfolge: prüfen → Konflikt (Fingerabdruck) → Ersetzen bestätigt →
        Sicherung der bisherigen Datei → atomar schreiben. Bei jedem Fehler bleibt die Arbeitsdatei unverändert.
        """
        ergebnis = self.pruefen()
        if not ergebnis.gueltig:
            raise mapping.ValidierungsFehler(ergebnis.fehler)
        jetzt = fingerabdruck(self.arbeitsdatei)
        if jetzt != self._stempel and not konflikt_ueberschreiben:
            raise Konflikt("Die Arbeitsdatei wurde seit dem Laden ausserhalb dieses Editors geändert "
                           f"({'gelöscht' if jetzt is None else 'neuer Inhalt'}). Es wurde nichts gespeichert.")
        if (jetzt is not None and self.quelle_art != "arbeitsdatei" and not ersetzen_bestaetigt
                and not konflikt_ueberschreiben and self.unterscheidet_sich_von_arbeitsdatei()):
            raise BestaetigungNoetig("ersetzen", f"Die bisherige Arbeitsdatei wird durch die {self.quelle_text} "
                                                 "ersetzt. Vorher wird eine Sicherung angelegt.")
        sicherung = self._sichern() if jetzt is not None else None
        konf.speichere_json_atomar(self.arbeitsdatei, ergebnis.daten)
        self.herkunft = ergebnis.daten.get("herkunft")
        self.quelle, self.quelle_art = self.arbeitsdatei, "arbeitsdatei"
        self._geladen = self.inhalt()
        self._stempel = fingerabdruck(self.arbeitsdatei)
        self.geaendert = False
        return Speicherergebnis(self.arbeitsdatei, sicherung, ergebnis.hinweise)

    def exportieren(self, pfad, ueberschreiben=False):
        """Gültige Konfiguration als Teamdatei an einen frei gewählten Ort (z. B. für die Lehrperson)."""
        ergebnis = self.pruefen()
        if not ergebnis.gueltig:
            raise mapping.ValidierungsFehler(ergebnis.fehler)
        ziel = Path(pfad)
        if _gleicher_pfad(ziel, self.aktive_datei):
            raise EditorFehler("Die aktive Konfiguration der Bridge wird nur über «Mapping-Datei übernehmen …» in der "
                               "Bridge geändert. Bitte einen anderen Dateinamen wählen.")
        if _gleicher_pfad(ziel, self.arbeitsdatei):
            raise EditorFehler("Für die Arbeitsdatei bitte «Speichern» verwenden.")
        if ziel.exists():
            if ziel.is_dir():
                raise EditorFehler(f"«{ziel.name}» ist ein Ordner.")
            try:
                vorhanden = konf.lade_json(ziel)
            except konf.KonfigurationsFehler:
                vorhanden = None
            if isinstance(vorhanden, dict) and vorhanden.get("format") == ie.FORMAT:
                if vorhanden.get("art") == "vorlage":
                    raise EditorFehler(f"«{ziel.name}» enthält eine Vorlage und wird nicht überschrieben.")
                if vorhanden.get("art") == "team" and vorhanden.get("team") != self.team:
                    raise EditorFehler(f"«{ziel.name}» gehört zu Team {vorhanden.get('team')} und wird nicht "
                                       "überschrieben.")
            if not ueberschreiben:
                raise BestaetigungNoetig("ueberschreiben", f"«{ziel.name}» besteht bereits und wird überschrieben.")
        konf.speichere_json_atomar(ziel, ergebnis.daten)
        return ziel

    # --- Sicherungen ---

    def _sichern(self):
        """Bisherige Arbeitsdatei byteweise nach editor_sicherungen kopieren (atomar); älteste über dem Limit löschen."""
        self.sicherungsordner.mkdir(parents=True, exist_ok=True)
        ziel = self.sicherungsordner / f"team_mapping_{datetime.now():%Y%m%d-%H%M%S-%f}.json"
        inhalt = self.arbeitsdatei.read_bytes()
        fd, tmp = tempfile.mkstemp(prefix=".sicherung.", suffix=".tmp", dir=self.sicherungsordner)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(inhalt)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, ziel)
        except OSError as e:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise EditorFehler(f"Sicherung nicht möglich ({e}); es wurde nichts gespeichert.") from e
        for alt in self.sicherungen()[MAX_SICHERUNGEN:]:
            try:
                alt.unlink()
            except OSError:
                pass
        return ziel

    def sicherungen(self):
        """Sicherungen, neueste zuerst."""
        if not self.sicherungsordner.is_dir():
            return []
        return sorted((p for p in self.sicherungsordner.iterdir() if SICHERUNG_MUSTER.match(p.name)),
                      key=lambda p: p.name, reverse=True)

    # --- Abgleich mit der Bridge ---

    def vergleich_aktiv(self):
        """«keine», «ungueltig», «gleich» oder «abweichend»: aktueller Inhalt gegenüber der aktiven Bridge-Datei."""
        if not self.aktive_datei.is_file():
            return "keine"
        try:
            k = ie.importiere(konf.lade_json(self.aktive_datei), erwartetes_team=self.team)
        except (konf.KonfigurationsFehler, mapping.ValidierungsFehler):
            return "ungueltig"
        return "gleich" if (k.name, [z.als_dict() for z in k.zuordnungen]) == self.inhalt() else "abweichend"

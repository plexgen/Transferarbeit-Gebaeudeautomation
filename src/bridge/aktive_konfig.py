"""
Aktive Mapping-Konfiguration der Bridge nach E15 (AP7.3b; Detailkonzept AP7.0c, Kapitel 7.1, 7.2, 8.3).

Die aktive Konfiguration ist eine Team-Datei im Format 1 (AP6) unter
%LOCALAPPDATA%\\Transferarbeit-GA\\bridge\\team<n>\\aktive_konfiguration.json (Pfad aus bridge.einstellungen).

Übernahme einer neuen Datei (uebernehmen), Reihenfolge verbindlich:
    1. lesen mit 1-MB-Importgrenze (import_export.lade_importdatei)
    2. höchstens 500 Zuordnungen (import_export.pruefe_anzahl_zuordnungen)
    3. Format, Version, Art, eigenes Team und Inhalt (import_export.importiere_mit_herkunft)
    4. Hinweise H1 (mapping.hinweise)
    5. neue EngineTabelle vollständig aufbauen, noch nicht aktivieren
    6. atomar speichern (konfiguration.speichere_json_atomar, Export mit Herkunft)
    7. erst jetzt die vorbereitete Tabelle aktivieren (MappingEngine.tabelle_ersetzen)
    8. aktive Konfiguration und Ergebnis aktualisieren
Jeder Fehler vor Schritt 7 lässt die aktive Tabelle und die gespeicherte Datei unverändert.

Gespeichert und aktiv (AP7.4f-4a/4b, M2): `gespeichert` ist die zuletzt gültig gespeicherte Konfiguration (Datei),
`aktiv` die Konfiguration, mit der die laufende Engine tatsächlich arbeitet; `gespeichert_ist_aktiv` zeigt, ob
beide übereinstimmen. Ohne weitere Angabe ist die Engine dieses Objekts die laufende Engine (AP7.3), und Schritt 8
setzt `aktiv`. In der Bridge ist sie dagegen nur die Bereitstellungs-Engine des Vermittlers (P1): Mit
`aktivierung_extern(laufende_engine)` (einmalig, durch den Vermittler) wird `aktiv` aus der Tabelle abgeleitet, mit
der die laufende Engine gerade arbeitet. Dazu merkt sich das Objekt zu jeder Tabelle, die es gebaut hat
(Starttabelle und jede vorbereitete Tabelle), die zugehörige Konfiguration und Herkunft. `aktiv` kann der laufenden
Tabelle deshalb nie widersprechen: Wird umgeschaltet, gilt die neue Konfiguration ohne weiteren Schritt; scheitert
die Umschaltung (Frist, Stopp, Fehler), bleibt `aktiv` die bisherige und `gespeichert` die neue («gespeichert, aber
nicht aktiv»; nach einem Neustart wird die gespeicherte geladen). Arbeitet die laufende Engine mit einer Tabelle,
die nicht von hier stammt (verletzte Invariante), ist `aktiv_bekannt` False und `aktiv` None – nie eine andere
Konfiguration.

Neustart (starten): gespeicherte Datei lesen (interne Grössengrenze, siehe INTERNE_MAX_BYTES), erneut vollständig
prüfen (auch Team und Herkunft) und aktivieren. Fehlt sie, startet die Bridge ohne Zuordnungen mit Hinweis; ist
sie ungültig, ohne Zuordnungen mit Fehler. Ungültige Dateien werden nie gelöscht, repariert oder überschrieben;
temporäre Dateien eines abgebrochenen Speicherns werden nicht beachtet.

Meldungen enthalten keine vollständigen lokalen Pfade, nur Dateinamen (wie AP6). Bausteine: fabriken=() (O-5).
Keine Netz-, KNX-, MQTT- oder Oberflächenzugriffe.
"""

import json
import os
import re
import threading
from dataclasses import dataclass
from pathlib import Path

from common import import_export as ie
from common import konfiguration as konf
from common import mapping, topics

from .engine import EngineTabelle, MappingEngine

# Interne Grössengrenze für aktive_konfiguration.json (nur beim Neustart; die Importgrenze von 1 MB bleibt).
# Begründung (Messung AP7.3b, 26.11.2026):Die gespeicherte Datei entsteht aus einer gültigen Importdatei
# (≤ 1 MB, ≤ 500 Zuordnungen) über import_export.exportiere mit Einrückung (indent=2), den ergänzten Feldern
# «uebersetzung»/«aktiv» und der Herkunft. Texte werden dabei nie länger (ensure_ascii=False). Gemessen:
#   - 500 Zuordnungen ohne optionale Felder:                    0,05 MB → 0,10 MB (Faktor 1,96)
#   - 500 umfangreiche Zuordnungen (lange Texte, Herkunft):     0,21 MB → 0,26 MB (Faktor 1,21)
#   - Grenzfall 1 MB mit ~80 000 kurzen Übersetzungsschlüsseln: 1,00 MB → 1,80 MB (Faktor 1,80)
# Rechnerische Obergrenze (Nachweis AP7.3c, Protokoll AP7_3_konfiguration.md, Kapitel 7):
#   - Zeichenketten werden nie länger (ensure_ascii=False wählt je Zeichen die kürzeste JSON-Darstellung);
#     Zahlen und true/false/null bleiben gleich lang oder werden kürzer.
#   - indent=2 fügt je Element «\n» + Einrückung (+ Leerzeichen nach «:») hinzu; der kleinste Eintrag ist ein
#     Übersetzungseintrag «"a":"0",» (8 B) in Tiefe 3 → 18 B: Faktor ≤ 2,25 für jedes Element.
#   - Zuschläge ohne Gegenstück in der Eingabe: je Zuordnung ≤ 68 B (fehlende «uebersetzung»/«aktiv», Zeilen-
#     umbrüche vor schliessenden Klammern), Kopf ≤ 200 B (u. a. «exportiert»).
#   → gespeichert ≤ 2,25 · 1 048 576 + 500 · 68 + 200 = 2 393 496 B (≈ 2,28 MiB). 4 MiB lässt 1,75-fache
#     Reserve und begrenzt das Einlesen dennoch.
INTERNE_MAX_BYTES = 4 * 1024 * 1024

QUELLE_KEINE = "Keine Konfiguration"     # Name der leeren Konfiguration beim Start ohne gültige Datei


@dataclass(frozen=True)
class Uebernahme:
    """Ergebnis von starten() bzw. uebernehmen() für Anzeige und Protokoll (Meldungen ohne lokale Pfade)."""
    ok: bool
    fehler: tuple = ()
    hinweise: tuple = ()
    name: str | None = None
    anzahl: int | None = None          # Anzahl der Zuordnungen in der Datei (aktive und inaktive)
    dateiname: str | None = None


# ------------------------------------------------------------------
# Pfade in Meldungen (E-7.3-5; lokal, analog AP6 dozent.api._ohne_pfad)
# ------------------------------------------------------------------

_LAUFWERKSPFAD = re.compile(r"[A-Za-z]:[\\/]+[^\s'\"«»()]*")
_NETZPFAD = re.compile(r"(?:\\\\|//)[^\s'\"«»()\\/]+[\\/][^\s'\"«»()]*")


def _schreibweisen(text):
    return sorted({text, text.replace("\\", "\\\\"), text.replace("\\", "/")}, key=len, reverse=True)


def ohne_pfad(text, *pfade):
    """
    Ersetzt bekannte Pfade durch den Dateinamen und ihren Ordner durch «…» (alle Schreibweisen) und entfernt
    danach verbleibende absolute Pfade (Laufwerk oder Netzwerkfreigabe) als Sicherheitsnetz.
    """
    text = str(text)
    for pfad in pfade:
        if pfad is None:
            continue
        p = Path(pfad)
        for voll in _schreibweisen(str(p)):
            text = text.replace(voll, p.name)
        ordner = str(p.parent)
        if len(ordner) > 3:                                # nie nur «C:\» ersetzen
            for schreibweise in _schreibweisen(ordner):
                text = text.replace(schreibweise, "…")
    text = _NETZPFAD.sub("…", text)
    return _LAUFWERKSPFAD.sub("…", text)


# ------------------------------------------------------------------
# Lesen der internen Datei (Grössengrenze vor und beim Lesen)
# ------------------------------------------------------------------

def _lade_intern(pfad):
    """
    Liest aktive_konfiguration.json mit INTERNE_MAX_BYTES: os.stat vor dem Lesen, höchstens Grenze + 1 Byte lesen,
    UTF-8, JSON. Fehler → KonfigurationsFehler (Aufbau wie import_export.lade_importdatei, dort mit fester 1-MB-
    Grenze, die hier nicht passt; common bleibt unverändert).
    """
    zahl = lambda n: f"{n:,}".replace(",", "'")
    grenze = f"höchstens {zahl(INTERNE_MAX_BYTES)} Bytes"
    try:
        groesse = os.stat(pfad).st_size
        if groesse > INTERNE_MAX_BYTES:
            raise konf.KonfigurationsFehler(f"Gespeicherte Konfiguration ist zu gross ({zahl(groesse)} Bytes, {grenze}).")
        with open(pfad, "rb") as f:
            inhalt = f.read(INTERNE_MAX_BYTES + 1)
    except konf.KonfigurationsFehler:
        raise
    except OSError as e:
        raise konf.KonfigurationsFehler(f"Gespeicherte Konfiguration kann nicht gelesen werden ({e}).") from e
    if len(inhalt) > INTERNE_MAX_BYTES:
        raise konf.KonfigurationsFehler(f"Gespeicherte Konfiguration ist beim Lesen grösser als erlaubt ({grenze}).")
    try:
        text = inhalt.decode("utf-8")
    except UnicodeDecodeError:
        raise konf.KonfigurationsFehler("Gespeicherte Konfiguration ist nicht in UTF-8 gespeichert.") from None
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise konf.KonfigurationsFehler(
            f"Gespeicherte Konfiguration enthält kein gültiges JSON (Zeile {e.lineno}, Spalte {e.colno}).") from None


# ------------------------------------------------------------------
# Aktive Konfiguration
# ------------------------------------------------------------------

class AktiveKonfiguration:
    """
    Verwaltet die aktive Mapping-Konfiguration einer Bridge (E15) und aktiviert sie in der übergebenen Engine.

    Eine eigene Sperre schützt starten() und uebernehmen() jeweils als Ganzes; gleichzeitige Übernahmen laufen
    nacheinander, sodass gespeicherte Datei und aktive Engine-Tabelle immer derselben Konfiguration entsprechen.
    """

    def __init__(self, pfad, team, engine):
        if not isinstance(engine, MappingEngine):
            raise TypeError("Erwartet wird eine MappingEngine.")
        self._pfad = Path(pfad)
        self._team = topics.pruefe_team(team)
        self._engine = engine
        self._sperre = threading.Lock()
        self._aktiv = None
        self._herkunft = None
        self._gespeichert = None          # zuletzt gültig gespeicherte Konfiguration (Datei)
        self._gespeichert_herkunft = None
        self._laufend = None              # laufende Engine (aktivierung_extern), sonst None: self._engine
        self._bekannt = ()                # ((tabelle, konfig, herkunft), …) aller selbst gebauten Tabellen

    def _laufender_stand(self):
        """(bekannt, konfig, herkunft) der laufenden Tabelle; ohne aktivierung_extern die eigene Engine (AP7.3)."""
        laufend = self._laufend
        if laufend is None:
            return True, self._aktiv, self._herkunft
        tabelle = laufend.tabelle
        for t, konfig, herkunft in self._bekannt:          # unveränderliches Tupel: ohne Sperre lesbar
            if t is tabelle:
                return True, konfig, herkunft
        return False, None, None

    @property
    def aktiv(self):
        """
        Kopie der tatsächlich aktiven MappingKonfiguration (die der laufenden Engine-Tabelle) oder None (keine
        gültige Konfiguration aktiv bzw. laufende Tabelle unbekannt, siehe aktiv_bekannt).
        """
        _, k, _ = self._laufender_stand()
        return None if k is None else mapping.konfiguration_aus_dict(k.als_dict())

    @property
    def herkunft(self):
        """Herkunft der tatsächlich aktiven Konfiguration (nur zur Information, E-7.3-6) oder None."""
        _, _, h = self._laufender_stand()
        return None if h is None else dict(h)

    @property
    def aktiv_bekannt(self):
        """False, wenn die laufende Engine mit einer Tabelle arbeitet, die nicht von diesem Objekt stammt."""
        return self._laufender_stand()[0]

    @property
    def gespeichert(self):
        """Kopie der zuletzt gültig gespeicherten MappingKonfiguration (nach Neustart geladen) oder None."""
        k = self._gespeichert
        return None if k is None else mapping.konfiguration_aus_dict(k.als_dict())

    @property
    def gespeichert_herkunft(self):
        """Herkunft der gespeicherten Konfiguration oder None."""
        return None if self._gespeichert_herkunft is None else dict(self._gespeichert_herkunft)

    @property
    def gespeichert_ist_aktiv(self):
        """
        True, wenn die gespeicherte Konfiguration auch die tatsächlich aktive ist (beide None: ohne Zuordnungen).
        False bei unbekannter laufender Tabelle.
        """
        bekannt, konfig, _ = self._laufender_stand()
        return bekannt and self._gespeichert is konfig

    # --- Aktivierung durch eine andere Engine (Bereitstellung, P1) ---

    def aktivierung_extern(self, laufende_engine):
        """
        Ab jetzt aktiviert uebernehmen() nur in der eigenen (Bereitstellungs-)Engine; aktiv richtet sich nach der
        Tabelle von «laufende_engine». Einmalig, bevor die laufende Engine umgeschaltet wird; die laufende Engine
        muss dann mit derselben Tabelle arbeiten wie die eigene (Vermittler.konfiguration_anbinden).
        """
        if not isinstance(laufende_engine, MappingEngine):
            raise TypeError("Erwartet wird die laufende MappingEngine.")
        with self._sperre:
            if self._laufend is not None:
                raise RuntimeError("Die laufende Engine ist bereits angegeben.")
            if laufende_engine.tabelle is not self._engine.tabelle:
                raise ValueError("Die laufende Engine muss mit der Tabelle dieser Konfiguration beginnen.")
            self._bekannt = ((self._engine.tabelle, self._aktiv, self._herkunft),)
            self._laufend = laufende_engine

    # --- Neustart ---

    def starten(self):
        """Gespeicherte Konfiguration laden, erneut prüfen und aktivieren; sonst ohne Zuordnungen starten."""
        with self._sperre:
            dateiname = self._pfad.name
            if not self._pfad.exists():
                self._leer()
                return Uebernahme(ok=False, hinweise=(f"Keine gespeicherte Mapping-Konfiguration vorhanden "
                                                      f"({dateiname}); die Bridge startet ohne Zuordnungen.",),
                                  dateiname=dateiname)
            try:
                daten = _lade_intern(self._pfad)
                ie.pruefe_anzahl_zuordnungen(daten)
                konfig, herkunft = ie.importiere_mit_herkunft(daten, erwartetes_team=self._team)
                tabelle = EngineTabelle.aus_konfiguration(konfig)
            except (konf.KonfigurationsFehler, mapping.ValidierungsFehler) as e:
                return self._start_fehler(_fehlerliste(e), dateiname)
            except Exception as e:                                                   # noqa: BLE001
                return self._start_fehler((f"Unerwarteter Fehler beim Laden: {type(e).__name__}: {e}",), dateiname)
            try:
                self._engine.tabelle_ersetzen(tabelle)
            except Exception as e:                                                   # noqa: BLE001
                return self._start_fehler((f"Unerwarteter Fehler beim Aktivieren: {type(e).__name__}: {e}",), dateiname)
            self._aktiv, self._herkunft = konfig, herkunft
            self._gespeichert, self._gespeichert_herkunft = konfig, herkunft      # Datei = aktiv
            return Uebernahme(ok=True, hinweise=self._saubere(mapping.hinweise(konfig)), name=konfig.name,
                              anzahl=len(konfig.zuordnungen), dateiname=dateiname)

    def _start_fehler(self, fehler, dateiname):
        self._leer()                                    # keine gültige gespeicherte Konfiguration
        meldung = ("Gespeicherte Mapping-Konfiguration wurde nicht aktiviert; die Bridge startet ohne Zuordnungen.",)
        return Uebernahme(ok=False, fehler=self._saubere(tuple(fehler) + meldung), dateiname=dateiname)

    def _leer(self):
        """Leere Tabelle (keine Zuordnungen) aktivieren; die gespeicherte Datei bleibt unberührt."""
        leer = mapping.MappingKonfiguration(name=QUELLE_KEINE, team=self._team, zuordnungen=[])
        self._engine.tabelle_ersetzen(EngineTabelle.aus_konfiguration(leer))
        self._aktiv = self._herkunft = None
        self._gespeichert = self._gespeichert_herkunft = None

    # --- Übernahme einer neuen Datei ---

    def uebernehmen(self, quelldatei):
        """Neue Mapping-Datei nach E15 übernehmen (siehe Modulbeschreibung)."""
        with self._sperre:
            quelle = Path(quelldatei)
            dateiname = quelle.name

            def fehlschlag(fehler):
                return Uebernahme(ok=False, fehler=self._saubere(tuple(fehler), quelle), dateiname=dateiname)

            try:
                daten = ie.lade_importdatei(quelle)                                  # 1. ≤ 1 MB
                ie.pruefe_anzahl_zuordnungen(daten)                                  # 2. ≤ 500
                konfig, herkunft = ie.importiere_mit_herkunft(daten, erwartetes_team=self._team)   # 3.
                _pruefe_kodierbar(daten)                                             # 3. (AP7.3c)
            except (konf.KonfigurationsFehler, mapping.ValidierungsFehler) as e:
                return fehlschlag(_fehlerliste(e))
            except Exception as e:                                                   # noqa: BLE001
                return fehlschlag((f"Unerwarteter Fehler beim Prüfen: {type(e).__name__}: {e}",))
            hinweise = tuple(mapping.hinweise(konfig))                               # 4.
            try:
                tabelle = EngineTabelle.aus_konfiguration(konfig)                    # 5. vorbereiten
            except mapping.ValidierungsFehler as e:
                return fehlschlag(_fehlerliste(e))
            except Exception as e:                                                   # noqa: BLE001
                return fehlschlag((f"Unerwarteter Fehler beim Aufbau der Engine-Tabelle: {type(e).__name__}: {e}",))
            try:
                konf.speichere_json_atomar(self._pfad, ie.exportiere(konfig, herkunft))   # 6. atomar
            except (konf.KonfigurationsFehler, mapping.ValidierungsFehler, OSError) as e:
                return fehlschlag(_fehlerliste(e) + ("Die bisherige Konfiguration bleibt aktiv und gespeichert.",))
            except Exception as e:                                                   # noqa: BLE001
                return fehlschlag((f"Unerwarteter Fehler beim Speichern: {type(e).__name__}: {e}",
                                   "Die bisherige Konfiguration bleibt aktiv."))
            self._gespeichert, self._gespeichert_herkunft = konfig, herkunft         # Datei ab jetzt neu
            try:
                self._engine.tabelle_ersetzen(tabelle)                               # 7. aktivieren
            except Exception as e:                                                   # noqa: BLE001
                return fehlschlag((f"Unerwarteter Fehler beim Aktivieren: {type(e).__name__}: {e}",
                                   "Die neue Konfiguration wurde gespeichert, ist aber nicht aktiv; die bisherige "
                                   "Engine-Tabelle bleibt in Betrieb. Nach einem Neustart wird die gespeicherte "
                                   "Konfiguration geladen."))
            laufend = self._laufend
            if laufend is not None:                                                  # 8. (Bereitstellung, P1)
                # aktiv folgt der laufenden Engine: Tabelle mit Konfiguration merken; behalten wird daneben nur
                # der Eintrag der Tabelle, mit der die laufende Engine gerade arbeitet.
                jetzt = laufend.tabelle
                self._bekannt = tuple(e for e in self._bekannt if e[0] is jetzt) + ((tabelle, konfig, herkunft),)
            else:
                self._aktiv, self._herkunft = konfig, herkunft                       # 8.
            return Uebernahme(ok=True, hinweise=self._saubere(hinweise, quelle), name=konfig.name,
                              anzahl=len(konfig.zuordnungen), dateiname=dateiname)

    def _saubere(self, texte, *weitere_pfade):
        return tuple(ohne_pfad(t, self._pfad, *weitere_pfade) for t in texte)


def _pruefe_kodierbar(daten):
    """
    AP7.3c: JSON erlaubt Escapes einzelner Surrogate (z. B. «\\ud800»); sie bestehen die Prüfung in common, lassen
    sich aber nicht als UTF-8 speichern. speichere_json_atomar fängt den UnicodeEncodeError nicht ab (nur OSError)
    und hinterliesse eine Temporärdatei. Deshalb wird die Datei vor dem Speichern als ungültig abgelehnt.
    """
    try:
        json.dumps(daten, ensure_ascii=False).encode("utf-8")
    except UnicodeEncodeError:
        raise mapping.ValidierungsFehler(["Die Datei enthält ungültige Unicode-Zeichen (einzelne Surrogate, z. B. "
                                          "«\\ud800») und kann nicht gespeichert werden."]) from None


def _fehlerliste(e):
    if isinstance(e, mapping.ValidierungsFehler):
        return tuple(e.fehler)
    return (str(e),)

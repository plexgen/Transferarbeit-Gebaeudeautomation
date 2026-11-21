"""
SQLite-Grundlagen der Dozenten-Anwendung (E3, E5, E8, Architektur 4.1/4.2/6.4).

- Ablage: %LOCALAPPDATA%\\Transferarbeit-GA\\dozent.db; nie OneDrive oder Netzwerkfreigaben
- Eine Verbindung pro Aufruf (AP1.3): öffnen → verwenden → schliessen. Damit wird nie eine
  Verbindung zwischen Threads geteilt; jeder Arbeitsthread verwendet eigene Verbindungen.
- Zusammengehörige Änderungen in einer Transaktion (BEGIN IMMEDIATE … COMMIT / ROLLBACK)
- Fremdschlüssel pro Verbindung eingeschaltet, Zeitstempel als ISO-Text (UTC)
- Team-Mappings gehören genau einem Team (team_id UNIQUE); Änderungen mit Versionsprüfung

Ergänzungen AP6 (additiv, Schema-Version 1 unverändert): Vorlagen und Teams auflisten,
Vorlage löschen (nur wenn keine Teamkopie sie verwendet), Team-Mapping löschen,
Teams 1–10 idempotent sicherstellen. Löschen verlangt immer die erwartete Version.
Entscheid F1: Team-Mapping vollständig ersetzen und dabei den Vorlagenbezug entfernen.
Lesefunktion team_mapping_stand: Version und Änderungszeitpunkt einer Teamkopie.
"""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from . import dpt as dpt_modul
from . import konfiguration as konf
from . import mapping
from . import topics

DATEINAME = "dozent.db"
SCHEMA_VERSION = 1
TIMEOUT = 5

_DPT_LISTE = ", ".join(f"'{d}'" for d in dpt_modul.UNTERSTUETZTE_DPT)
_RICHTUNGEN = ", ".join(f"'{r}'" for r in mapping.RICHTUNGEN)
_EINTRAG_SPALTEN = f"""
    position       INTEGER NOT NULL,
    bezeichnung    TEXT NOT NULL,
    richtung       TEXT NOT NULL CHECK (richtung IN ({_RICHTUNGEN})),
    topic_relativ  TEXT NOT NULL,
    ga             TEXT NOT NULL,
    dpt            TEXT NOT NULL CHECK (dpt IN ({_DPT_LISTE})),
    uebersetzung   TEXT,
    aktiv          INTEGER NOT NULL DEFAULT 1 CHECK (aktiv IN (0, 1))
"""

SCHEMA = f"""
CREATE TABLE teams (
    id             INTEGER PRIMARY KEY,
    nummer         INTEGER NOT NULL UNIQUE CHECK (nummer BETWEEN {topics.MIN_TEAM} AND {topics.MAX_TEAM}),
    name           TEXT NOT NULL,
    aktiv          INTEGER NOT NULL DEFAULT 1 CHECK (aktiv IN (0, 1)),
    sim_startwert  INTEGER,
    sim_startwerte TEXT
);
CREATE TABLE broker (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL UNIQUE,
    host  TEXT NOT NULL,
    port  INTEGER NOT NULL CHECK (port BETWEEN 1 AND 65535)
);
CREATE TABLE mapping_vorlagen (
    id           INTEGER PRIMARY KEY,
    name         TEXT NOT NULL UNIQUE,
    beschreibung TEXT,
    version      INTEGER NOT NULL DEFAULT 1,
    geaendert    TEXT NOT NULL
);
CREATE TABLE vorlage_eintraege (
    id         INTEGER PRIMARY KEY,
    vorlage_id INTEGER NOT NULL REFERENCES mapping_vorlagen(id) ON DELETE CASCADE,
    {_EINTRAG_SPALTEN},
    UNIQUE (vorlage_id, bezeichnung)
);
CREATE TABLE team_mappings (
    id              INTEGER PRIMARY KEY,
    team_id         INTEGER NOT NULL UNIQUE REFERENCES teams(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    vorlage_id      INTEGER REFERENCES mapping_vorlagen(id) ON DELETE SET NULL,
    vorlage_version INTEGER,
    version         INTEGER NOT NULL DEFAULT 1,
    geaendert       TEXT NOT NULL
);
CREATE TABLE team_eintraege (
    id              INTEGER PRIMARY KEY,
    team_mapping_id INTEGER NOT NULL REFERENCES team_mappings(id) ON DELETE CASCADE,
    {_EINTRAG_SPALTEN},
    UNIQUE (team_mapping_id, bezeichnung)
);
"""


class DatenbankFehler(RuntimeError):
    """Allgemeiner Datenbankfehler mit verständlicher Meldung."""


class VersionsKonflikt(DatenbankFehler):
    """Der Datensatz wurde seit dem Lesen verändert (Architektur 6.4.3)."""


def jetzt():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def standard_pfad():
    return konf.app_datenordner() / DATEINAME


def _pruefe_erwartete_version(wert):
    """AP6: Pflichtangabe beim Löschen – ganze Zahl ≥ 1 (kein bool)."""
    if isinstance(wert, bool) or not isinstance(wert, int) or wert < 1:
        raise DatenbankFehler(f"Erwartete Version muss eine ganze Zahl ab 1 sein (erhalten: {wert!r}).")
    return wert


class Datenbank:
    def __init__(self, pfad=None):
        self.pfad = Path(pfad) if pfad else standard_pfad()
        try:
            konf.pruefe_lokaler_pfad(self.pfad)
        except konf.KonfigurationsFehler as e:
            raise DatenbankFehler(str(e)) from None
        self.pfad.parent.mkdir(parents=True, exist_ok=True)

    # --- Verbindungen und Transaktionen ---

    @contextmanager
    def verbindung(self):
        """Neue Verbindung für genau einen Aufruf; wird immer geschlossen."""
        con = sqlite3.connect(self.pfad, timeout=TIMEOUT, isolation_level=None)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        try:
            yield con
        finally:
            con.close()

    @contextmanager
    def transaktion(self):
        """Alle Anweisungen im Block werden gemeinsam übernommen oder gemeinsam verworfen."""
        with self.verbindung() as con:
            con.execute("BEGIN IMMEDIATE")
            try:
                yield con
            except BaseException:
                con.execute("ROLLBACK")
                raise
            else:
                con.execute("COMMIT")

    def initialisieren(self):
        """Legt das Schema an (falls neu) und prüft die Schema-Version."""
        with self.transaktion() as con:
            version = con.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                # Einzeln ausführen: executescript() würde die offene Transaktion vorher bestätigen.
                for anweisung in (a.strip() for a in SCHEMA.split(";")):
                    if anweisung:
                        con.execute(anweisung)
                con.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            elif version != SCHEMA_VERSION:
                raise DatenbankFehler(f"Datenbank hat Schema-Version {version}, erwartet {SCHEMA_VERSION}.")
        return self

    # --- Teams ---

    def team_anlegen(self, nummer, name):
        topics.pruefe_team(nummer)
        if not isinstance(name, str) or not name.strip():
            raise DatenbankFehler("Teamname fehlt.")
        try:
            with self.transaktion() as con:
                return con.execute("INSERT INTO teams (nummer, name) VALUES (?, ?)", (nummer, name.strip())).lastrowid
        except sqlite3.IntegrityError:
            raise DatenbankFehler(f"Team {nummer} existiert bereits.") from None

    def _team_id(self, con, nummer):
        topics.pruefe_team(nummer)
        zeile = con.execute("SELECT id FROM teams WHERE nummer = ?", (nummer,)).fetchone()
        if not zeile:
            raise DatenbankFehler(f"Team {nummer} existiert nicht.")
        return zeile["id"]

    def teams_liste(self):
        """AP6: alle Teams, nach Nummer sortiert: [{nummer, name, aktiv}]."""
        with self.verbindung() as con:
            return [{"nummer": r["nummer"], "name": r["name"], "aktiv": bool(r["aktiv"])}
                    for r in con.execute("SELECT nummer, name, aktiv FROM teams ORDER BY nummer")]

    def teams_sicherstellen(self):
        """
        AP6 (O5): legt fehlende Teams 1–10 mit dem Namen «Team n» an – in einer Transaktion.
        Bestehende Teams (Name, aktiv, Startwerte) und ihre Mappings bleiben unverändert;
        ein erneuter Aufruf ändert nichts (idempotent). Gibt die neu angelegten Nummern zurück.
        Wird von der Dozenten-Anwendung nach initialisieren() aufgerufen, nicht darin.
        """
        neu = []
        with self.transaktion() as con:
            for nummer in range(topics.MIN_TEAM, topics.MAX_TEAM + 1):
                cur = con.execute("INSERT INTO teams (nummer, name) SELECT ?, ? "
                                  "WHERE NOT EXISTS (SELECT 1 FROM teams WHERE nummer = ?)",
                                  (nummer, f"Team {nummer}", nummer))
                if cur.rowcount == 1:
                    neu.append(nummer)
        return neu

    # --- Einträge ---

    @staticmethod
    def _eintraege_schreiben(con, tabelle, fremdschluessel, fk_wert, zuordnungen):
        for pos, z in enumerate(zuordnungen, start=1):
            con.execute(
                f"INSERT INTO {tabelle} ({fremdschluessel}, position, bezeichnung, richtung, topic_relativ, "
                f"ga, dpt, uebersetzung, aktiv) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (fk_wert, pos, z.bezeichnung, z.richtung, z.topic, mapping.pruefe_gruppenadresse(z.gruppenadresse),
                 z.dpt, json.dumps(z.uebersetzung, ensure_ascii=False) if z.uebersetzung else None,
                 1 if z.aktiv else 0))

    @staticmethod
    def _eintraege_lesen(con, tabelle, fremdschluessel, fk_wert):
        return [
            mapping.Zuordnung(
                bezeichnung=r["bezeichnung"], topic=r["topic_relativ"], gruppenadresse=r["ga"], dpt=r["dpt"],
                richtung=r["richtung"], uebersetzung=json.loads(r["uebersetzung"]) if r["uebersetzung"] else None,
                aktiv=bool(r["aktiv"]))
            for r in con.execute(f"SELECT * FROM {tabelle} WHERE {fremdschluessel} = ? ORDER BY position", (fk_wert,))
        ]

    # --- Vorlagen ---

    def vorlage_speichern(self, konfig, beschreibung=None, erwartete_version=None):
        """
        Speichert eine Vorlage (neu oder ersetzt sie vollständig) in einer Transaktion.
        erwartete_version: bei bestehender Vorlage die zuletzt gelesene Version (sonst VersionsKonflikt).
        Gibt die neue Version zurück.
        """
        if not konfig.ist_vorlage:
            raise DatenbankFehler("Eine Vorlage darf keine Teamnummer haben.")
        mapping.validiere(konfig)
        with self.transaktion() as con:
            zeile = con.execute("SELECT id, version FROM mapping_vorlagen WHERE name = ?", (konfig.name,)).fetchone()
            if zeile is None:
                vid = con.execute("INSERT INTO mapping_vorlagen (name, beschreibung, version, geaendert) "
                                  "VALUES (?, ?, 1, ?)", (konfig.name, beschreibung, jetzt())).lastrowid
                neue_version = 1
            else:
                if erwartete_version is not None and zeile["version"] != erwartete_version:
                    raise VersionsKonflikt(f"Vorlage «{konfig.name}» wurde inzwischen geändert "
                                           f"(Version {zeile['version']}, erwartet {erwartete_version}).")
                vid, neue_version = zeile["id"], zeile["version"] + 1
                con.execute("UPDATE mapping_vorlagen SET beschreibung = ?, version = ?, geaendert = ? WHERE id = ?",
                            (beschreibung, neue_version, jetzt(), vid))
                con.execute("DELETE FROM vorlage_eintraege WHERE vorlage_id = ?", (vid,))
            self._eintraege_schreiben(con, "vorlage_eintraege", "vorlage_id", vid, konfig.zuordnungen)
        return neue_version

    def vorlage_laden(self, name):
        """Gibt (MappingKonfiguration, version) zurück."""
        with self.verbindung() as con:
            zeile = con.execute("SELECT id, version FROM mapping_vorlagen WHERE name = ?", (name,)).fetchone()
            if not zeile:
                raise DatenbankFehler(f"Vorlage «{name}» existiert nicht.")
            zuordnungen = self._eintraege_lesen(con, "vorlage_eintraege", "vorlage_id", zeile["id"])
        return mapping.MappingKonfiguration(name=name, team=None, zuordnungen=zuordnungen), zeile["version"]

    def vorlagen_liste(self):
        """
        AP6: alle Vorlagen, nach Name sortiert (ohne Gross/Klein):
        [{name, beschreibung, version, geaendert, anzahl, teams: [Teamnummern, die sie verwenden]}]
        """
        with self.verbindung() as con:
            vorlagen = con.execute(
                "SELECT v.id, v.name, v.beschreibung, v.version, v.geaendert, "
                "(SELECT COUNT(*) FROM vorlage_eintraege e WHERE e.vorlage_id = v.id) AS anzahl "
                "FROM mapping_vorlagen v").fetchall()
            teams = {}
            for r in con.execute("SELECT m.vorlage_id, t.nummer FROM team_mappings m "
                                 "JOIN teams t ON t.id = m.team_id WHERE m.vorlage_id IS NOT NULL ORDER BY t.nummer"):
                teams.setdefault(r["vorlage_id"], []).append(r["nummer"])
        liste = [{"name": v["name"], "beschreibung": v["beschreibung"], "version": v["version"],
                  "geaendert": v["geaendert"], "anzahl": v["anzahl"], "teams": teams.get(v["id"], [])}
                 for v in vorlagen]
        return sorted(liste, key=lambda v: (v["name"].casefold(), v["name"]))

    def vorlage_loeschen(self, name, erwartete_version):
        """
        AP6 (R2, R3): löscht eine Vorlage samt Einträgen in einer Transaktion.
        Abgelehnt, wenn eine Teamkopie die Vorlage verwendet (sonst ginge ihre Herkunft verloren)
        oder die Version seit dem Lesen geändert wurde.
        """
        _pruefe_erwartete_version(erwartete_version)
        with self.transaktion() as con:
            zeile = con.execute("SELECT id, version FROM mapping_vorlagen WHERE name = ?", (name,)).fetchone()
            if not zeile:
                raise DatenbankFehler(f"Vorlage «{name}» existiert nicht.")
            if zeile["version"] != erwartete_version:
                raise VersionsKonflikt(f"Vorlage «{name}» wurde inzwischen geändert "
                                       f"(Version {zeile['version']}, erwartet {erwartete_version}).")
            teams = [r["nummer"] for r in con.execute(
                "SELECT t.nummer FROM team_mappings m JOIN teams t ON t.id = m.team_id "
                "WHERE m.vorlage_id = ? ORDER BY t.nummer", (zeile["id"],))]
            if teams:
                raise DatenbankFehler(f"Vorlage «{name}» wird von Team {', '.join(map(str, teams))} verwendet "
                                      "und kann nicht gelöscht werden.")
            con.execute("DELETE FROM mapping_vorlagen WHERE id = ?", (zeile["id"],))

    # --- Team-Mappings ---

    def team_mapping_speichern(self, konfig, erwartete_version=None, vorlage=None):
        """
        Speichert das Mapping genau eines Teams (konfig.team) in einer Transaktion.
        erwartete_version: zuletzt gelesene Version; bei Abweichung VersionsKonflikt (kein stilles Überschreiben).
        vorlage: optional (vorlage_id, vorlage_version) beim Zuweisen einer Vorlage (E8).
        Gibt die neue Version zurück.
        """
        if konfig.ist_vorlage:
            raise DatenbankFehler("Ein Team-Mapping braucht eine Teamnummer.")
        mapping.validiere(konfig)
        with self.transaktion() as con:
            team_id = self._team_id(con, konfig.team)
            zeile = con.execute("SELECT id, version FROM team_mappings WHERE team_id = ?", (team_id,)).fetchone()
            vid, vversion = vorlage if vorlage else (None, None)
            if zeile is None:
                if erwartete_version not in (None, 0):
                    raise VersionsKonflikt(f"Team {konfig.team} hat noch kein Mapping (erwartet Version {erwartete_version}).")
                mid = con.execute("INSERT INTO team_mappings (team_id, name, vorlage_id, vorlage_version, version, geaendert) "
                                  "VALUES (?, ?, ?, ?, 1, ?)", (team_id, konfig.name, vid, vversion, jetzt())).lastrowid
                neue_version = 1
            else:
                if erwartete_version is not None and zeile["version"] != erwartete_version:
                    raise VersionsKonflikt(f"Mapping von Team {konfig.team} wurde inzwischen geändert "
                                           f"(Version {zeile['version']}, erwartet {erwartete_version}).")
                mid, neue_version = zeile["id"], zeile["version"] + 1
                if vorlage:
                    con.execute("UPDATE team_mappings SET name = ?, vorlage_id = ?, vorlage_version = ?, version = ?, "
                                "geaendert = ? WHERE id = ?", (konfig.name, vid, vversion, neue_version, jetzt(), mid))
                else:
                    con.execute("UPDATE team_mappings SET name = ?, version = ?, geaendert = ? WHERE id = ?",
                                (konfig.name, neue_version, jetzt(), mid))
                con.execute("DELETE FROM team_eintraege WHERE team_mapping_id = ?", (mid,))
            self._eintraege_schreiben(con, "team_eintraege", "team_mapping_id", mid, konfig.zuordnungen)
        return neue_version

    def team_mapping_laden(self, team):
        """Gibt (MappingKonfiguration, version, herkunft) zurück; herkunft = (vorlage_name, vorlage_version) oder None."""
        with self.verbindung() as con:
            team_id = self._team_id(con, team)
            zeile = con.execute(
                "SELECT m.*, v.name AS vorlage_name FROM team_mappings m "
                "LEFT JOIN mapping_vorlagen v ON v.id = m.vorlage_id WHERE m.team_id = ?", (team_id,)).fetchone()
            if not zeile:
                raise DatenbankFehler(f"Team {team} hat noch kein Mapping.")
            zuordnungen = self._eintraege_lesen(con, "team_eintraege", "team_mapping_id", zeile["id"])
        herkunft = (zeile["vorlage_name"], zeile["vorlage_version"]) if zeile["vorlage_name"] else None
        return (mapping.MappingKonfiguration(name=zeile["name"], team=team, zuordnungen=zuordnungen),
                zeile["version"], herkunft)

    def team_mapping_stand(self, team):
        """
        AP6: Version und gespeicherter Änderungszeitpunkt der Teamkopie genau eines Teams:
        {"version", "geaendert"} oder None, wenn das Team kein Mapping hat (nur lesen).
        """
        with self.verbindung() as con:
            team_id = self._team_id(con, team)
            zeile = con.execute("SELECT version, geaendert FROM team_mappings WHERE team_id = ?", (team_id,)).fetchone()
        return {"version": zeile["version"], "geaendert": zeile["geaendert"]} if zeile else None

    def team_mapping_loeschen(self, team, erwartete_version):
        """AP6 (R2, R7): löscht das Mapping genau eines Teams samt Einträgen; das Team selbst bleibt."""
        _pruefe_erwartete_version(erwartete_version)
        with self.transaktion() as con:
            team_id = self._team_id(con, team)
            zeile = con.execute("SELECT id, version FROM team_mappings WHERE team_id = ?", (team_id,)).fetchone()
            if not zeile:
                raise DatenbankFehler(f"Team {team} hat kein Mapping.")
            if zeile["version"] != erwartete_version:
                raise VersionsKonflikt(f"Mapping von Team {team} wurde inzwischen geändert "
                                       f"(Version {zeile['version']}, erwartet {erwartete_version}).")
            con.execute("DELETE FROM team_mappings WHERE id = ?", (zeile["id"],))

    def team_mapping_ersetzen_ohne_vorlage(self, konfig, erwartete_version):
        """
        AP6 (F1): ersetzt das Mapping genau eines Teams vollständig und entfernt den Vorlagenbezug
        (vorlage_id und vorlage_version → NULL), z. B. beim Import einer Teamkopie.
        Alles in einer Transaktion; die erwartete Version wird darin geprüft.
        erwartete_version: 0 = Team hat noch kein Mapping (wird neu angelegt), sonst die zuletzt gelesene Version.
        Gibt die neue Version zurück.
        """
        if isinstance(erwartete_version, bool) or not isinstance(erwartete_version, int) or erwartete_version < 0:
            raise DatenbankFehler(f"Erwartete Version muss eine ganze Zahl ab 0 sein (erhalten: {erwartete_version!r}).")
        if konfig.ist_vorlage:
            raise DatenbankFehler("Ein Team-Mapping braucht eine Teamnummer.")
        mapping.validiere(konfig)
        with self.transaktion() as con:
            team_id = self._team_id(con, konfig.team)
            zeile = con.execute("SELECT id, version FROM team_mappings WHERE team_id = ?", (team_id,)).fetchone()
            if zeile is None:
                if erwartete_version != 0:
                    raise VersionsKonflikt(f"Team {konfig.team} hat kein Mapping mehr "
                                           f"(erwartet Version {erwartete_version}).")
                mid = con.execute("INSERT INTO team_mappings (team_id, name, vorlage_id, vorlage_version, version, "
                                  "geaendert) VALUES (?, ?, NULL, NULL, 1, ?)",
                                  (team_id, konfig.name, jetzt())).lastrowid
                neue_version = 1
            else:
                if zeile["version"] != erwartete_version:
                    raise VersionsKonflikt(f"Mapping von Team {konfig.team} wurde inzwischen geändert "
                                           f"(Version {zeile['version']}, erwartet {erwartete_version}).")
                mid, neue_version = zeile["id"], zeile["version"] + 1
                con.execute("UPDATE team_mappings SET name = ?, vorlage_id = NULL, vorlage_version = NULL, "
                            "version = ?, geaendert = ? WHERE id = ?", (konfig.name, neue_version, jetzt(), mid))
                con.execute("DELETE FROM team_eintraege WHERE team_mapping_id = ?", (mid,))
            self._eintraege_schreiben(con, "team_eintraege", "team_mapping_id", mid, konfig.zuordnungen)
        return neue_version

    def vorlage_zuweisen(self, vorlage_name, team, erwartete_version=None):
        """E8: unabhängige Kopie der Vorlage für ein Team; vermerkt Vorlage und Vorlagenversion."""
        vorlage, vversion = self.vorlage_laden(vorlage_name)
        with self.verbindung() as con:
            vid = con.execute("SELECT id FROM mapping_vorlagen WHERE name = ?", (vorlage_name,)).fetchone()["id"]
        kopie = mapping.kopie_fuer_team(vorlage, team)
        return self.team_mapping_speichern(kopie, erwartete_version=erwartete_version, vorlage=(vid, vversion))

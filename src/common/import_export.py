"""
JSON-Import und -Export von Mapping-Konfigurationen (E4).

Austauschformat (Formatversion 1):

    {
      "format": "transferarbeit-ga-mapping",
      "format_version": 1,
      "art": "vorlage" | "team",
      "team": null | 1–10,
      "name": "…",
      "exportiert": "2026-11-20T19:00:00.000+00:00",
      "herkunft": { "version": 5, "vorlage": "…" | null, "vorlage_version": 4 | null },   (optional, AP6)
      "zuordnungen": [ { bezeichnung, topic, gruppenadresse, dpt, richtung, uebersetzung, aktiv }, … ]
    }

Import: vollständige Prüfung vor der Übernahme; bei Fehlern wird nichts übernommen und
ValidierungsFehler mit allen Meldungen ausgelöst. Keine Zugangsdaten im Export (E12).

Ergänzung AP6 (O3, O8), Formatversion bleibt 1:
- «herkunft» ist optional, wird beim Import ausdrücklich erkannt und vollständig geprüft.
  Es dient der Information (Version und Herkunft beim Export) und wird nicht übernommen.
- importiere() behält Signatur und Rückgabe; importiere_mit_herkunft() liefert zusätzlich die Herkunft.
- importiere_datei_mit_herkunft(): Grenzen für Importdateien der Dozenten-Anwendung –
  höchstens MAX_DATEI_BYTES (geprüft vor und beim Lesen) und MAX_ZUORDNUNGEN.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from . import konfiguration as konf
from . import mapping

FORMAT = "transferarbeit-ga-mapping"
FORMAT_VERSION = 1
KOPF_FELDER = ("format", "format_version", "art", "team", "name", "exportiert", "herkunft", "zuordnungen")
HERKUNFT_FELDER = ("version", "vorlage", "vorlage_version")
MAX_DATEI_BYTES = 1024 * 1024      # 1 MB (O8): genau 1 048 576 Bytes zulässig
MAX_ZUORDNUNGEN = 500              # O8


def _ist_ganzzahl_ab_1(wert):
    return isinstance(wert, int) and not isinstance(wert, bool) and wert >= 1


def pruefe_herkunft(herkunft, art):
    """
    Prüft das optionale Feld «herkunft» (O3) und gibt eine Liste verständlicher Fehler zurück.
    art: "vorlage" oder "team" (bei anderem Wert entfällt nur die artabhängige Regel).
    Alle drei Felder müssen vorhanden sein; «vorlage» und «vorlage_version» dürfen null sein.
    """
    if not isinstance(herkunft, dict):
        return ["«herkunft» muss ein Objekt sein."]
    fehler = [f"«herkunft»: unbekanntes Feld «{f}»." for f in herkunft if f not in HERKUNFT_FELDER]
    fehler += [f"«herkunft»: Feld «{f}» fehlt." for f in HERKUNFT_FELDER if f not in herkunft]
    if fehler:
        return fehler
    version, vorlage, vorlage_version = (herkunft[f] for f in HERKUNFT_FELDER)
    if not _ist_ganzzahl_ab_1(version):
        fehler.append(f"«herkunft»: «version» muss eine ganze Zahl ab 1 sein (erhalten: {version!r}).")
    if vorlage is not None and (not isinstance(vorlage, str) or not vorlage.strip()
                                or len(vorlage) > mapping.MAX_NAME):
        fehler.append(f"«herkunft»: «vorlage» muss null oder ein Text mit 1–{mapping.MAX_NAME} Zeichen sein.")
    if vorlage_version is not None and not _ist_ganzzahl_ab_1(vorlage_version):
        fehler.append("«herkunft»: «vorlage_version» muss null oder eine ganze Zahl ab 1 sein "
                      f"(erhalten: {vorlage_version!r}).")
    if (vorlage is None) != (vorlage_version is None):
        fehler.append("«herkunft»: «vorlage» und «vorlage_version» müssen beide gesetzt oder beide null sein.")
    if art == "vorlage" and (vorlage is not None or vorlage_version is not None):
        fehler.append("«herkunft»: Bei einer Vorlage müssen «vorlage» und «vorlage_version» null sein.")
    return fehler


def exportiere(konfig, herkunft=None):
    """
    MappingKonfiguration → Export-Dict. Prüft vorher (keine ungültigen Exporte).
    herkunft (optional, AP6): {"version", "vorlage", "vorlage_version"}; ohne Angabe wie bisher.
    """
    mapping.validiere(konfig)
    art = "vorlage" if konfig.ist_vorlage else "team"
    daten = {
        "format": FORMAT,
        "format_version": FORMAT_VERSION,
        "art": art,
        "team": konfig.team,
        "name": konfig.name,
        "exportiert": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
    }
    if herkunft is not None:
        fehler = pruefe_herkunft(herkunft, art)
        if fehler:
            raise mapping.ValidierungsFehler(fehler)
        daten["herkunft"] = {f: herkunft[f] for f in HERKUNFT_FELDER}
    daten["zuordnungen"] = [z.als_dict() for z in konfig.zuordnungen]
    return daten


def importiere(daten, erwartetes_team=None):
    """
    Export-Dict → geprüfte MappingKonfiguration.
    erwartetes_team: bei der Bridge die eigene Teamnummer; ein Team-Mapping eines anderen
    Teams wird abgelehnt (Architektur 6.4). Ein vorhandenes Feld «herkunft» wird geprüft,
    aber nicht zurückgegeben (dafür importiere_mit_herkunft).
    """
    return _importiere(daten, erwartetes_team)[0]


def importiere_mit_herkunft(daten, erwartetes_team=None):
    """AP6: wie importiere(), gibt aber (MappingKonfiguration, herkunft | None) zurück."""
    return _importiere(daten, erwartetes_team)


def _importiere(daten, erwartetes_team):
    if not isinstance(daten, dict):
        raise mapping.ValidierungsFehler(["Datei enthält kein JSON-Objekt."])
    fehler = []
    if daten.get("format") != FORMAT:
        fehler.append(f"Unbekanntes Format «{daten.get('format')}» (erwartet «{FORMAT}»).")
    if daten.get("format_version") != FORMAT_VERSION:
        fehler.append(f"Formatversion «{daten.get('format_version')}» wird nicht unterstützt (erwartet {FORMAT_VERSION}).")
    fehler += [f"Unbekanntes Feld «{f}»." for f in daten if f not in KOPF_FELDER]
    art, team = daten.get("art"), daten.get("team")
    if art not in ("vorlage", "team"):
        fehler.append(f"«art» muss «vorlage» oder «team» sein (erhalten: {art!r}).")
    elif art == "vorlage" and team is not None:
        fehler.append("Eine Vorlage darf keine Teamnummer haben.")
    elif art == "team" and team is None:
        fehler.append("Ein Team-Mapping braucht eine Teamnummer.")
    herkunft = daten.get("herkunft")
    if "herkunft" in daten:
        fehler += pruefe_herkunft(herkunft, art)
    if fehler:
        raise mapping.ValidierungsFehler(fehler)

    konfig = mapping.konfiguration_aus_dict(daten)
    mapping.validiere(konfig)
    if erwartetes_team is not None:
        if konfig.ist_vorlage:
            raise mapping.ValidierungsFehler(["Die Bridge kann nur ein Team-Mapping laden, keine Vorlage."])
        if konfig.team != erwartetes_team:
            raise mapping.ValidierungsFehler(
                [f"Mapping gehört zu Team {konfig.team}, diese Bridge ist Team {erwartetes_team}."])
    return konfig, (dict(herkunft) if "herkunft" in daten else None)


def exportiere_datei(konfig, pfad):
    """Export atomar in eine Datei schreiben."""
    konf.speichere_json_atomar(pfad, exportiere(konfig))


def importiere_datei(pfad, erwartetes_team=None):
    """Datei lesen und prüfen. Lesefehler → KonfigurationsFehler, Inhaltsfehler → ValidierungsFehler."""
    return importiere(konf.lade_json(pfad), erwartetes_team)


def lade_importdatei(pfad):
    """
    AP6 (O8): liest eine Importdatei der Dozenten-Anwendung mit Grössengrenze.
    1. os.stat vor dem Lesen, 2. höchstens MAX_DATEI_BYTES + 1 Byte lesen und die tatsächlich
    gelesene Menge prüfen (fängt eine Datei ab, die nach der Prüfung grösser wurde),
    3. erst dann UTF-8 dekodieren und JSON verarbeiten. Fehler → KonfigurationsFehler.
    """
    pfad = Path(pfad)
    zahl = lambda n: f"{n:,}".replace(",", "'")      # Schweizer Tausendertrennzeichen
    grenze = f"höchstens {zahl(MAX_DATEI_BYTES)} Bytes (1 MB)"
    try:
        groesse = os.stat(pfad).st_size
        if groesse > MAX_DATEI_BYTES:
            raise konf.KonfigurationsFehler(f"Datei ist zu gross ({zahl(groesse)} Bytes, {grenze}): {pfad}")
        with open(pfad, "rb") as f:
            inhalt = f.read(MAX_DATEI_BYTES + 1)
    except FileNotFoundError:
        raise konf.KonfigurationsFehler(f"Datei nicht gefunden: {pfad}") from None
    except konf.KonfigurationsFehler:
        raise
    except OSError as e:
        raise konf.KonfigurationsFehler(f"Datei kann nicht gelesen werden: {pfad} ({e})") from e
    if len(inhalt) > MAX_DATEI_BYTES:
        raise konf.KonfigurationsFehler(f"Datei ist beim Lesen grösser als erlaubt ({grenze}): {pfad}")
    try:
        text = inhalt.decode("utf-8")
    except UnicodeDecodeError:
        raise konf.KonfigurationsFehler(f"Datei ist nicht in UTF-8 gespeichert: {pfad}") from None
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise konf.KonfigurationsFehler(
            f"Datei enthält kein gültiges JSON (Zeile {e.lineno}, Spalte {e.colno}): {pfad}") from None


def pruefe_anzahl_zuordnungen(daten):
    """AP6 (O8): höchstens MAX_ZUORDNUNGEN Zuordnungen; löst ValidierungsFehler aus."""
    if isinstance(daten, dict) and isinstance(daten.get("zuordnungen"), list) \
            and len(daten["zuordnungen"]) > MAX_ZUORDNUNGEN:
        raise mapping.ValidierungsFehler([f"Zu viele Zuordnungen ({len(daten['zuordnungen'])}, "
                                          f"höchstens {MAX_ZUORDNUNGEN})."])


def importiere_datei_mit_herkunft(pfad, erwartetes_team=None):
    """
    AP6: Importdatei der Dozenten-Anwendung lesen und vollständig prüfen, mit den Grenzen aus O8.
    Gibt (MappingKonfiguration, herkunft | None) zurück.
    Lesefehler/Grösse → KonfigurationsFehler; Inhalt/Anzahl → ValidierungsFehler.
    """
    daten = lade_importdatei(pfad)
    pruefe_anzahl_zuordnungen(daten)
    return importiere_mit_herkunft(daten, erwartetes_team)


def aktiver_speicher_fuer_bridge(pfad, team):
    """
    KonfigurationsSpeicher (E15) für die aktive Mapping-Konfiguration einer Bridge.
    Gespeichert wird im Exportformat; beim Start wird erneut geprüft, auch die Teamnummer.
    """
    return konf.KonfigurationsSpeicher(
        pfad,
        pruefen=lambda daten: importiere(daten, erwartetes_team=team),
        als_dict=exportiere,
    )

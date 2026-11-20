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
      "zuordnungen": [ { bezeichnung, topic, gruppenadresse, dpt, richtung, uebersetzung, aktiv }, … ]
    }

Import: vollständige Prüfung vor der Übernahme; bei Fehlern wird nichts übernommen und
ValidierungsFehler mit allen Meldungen ausgelöst. Keine Zugangsdaten im Export (E12).
"""

from datetime import datetime, timezone

from . import konfiguration as konf
from . import mapping

FORMAT = "transferarbeit-ga-mapping"
FORMAT_VERSION = 1
KOPF_FELDER = ("format", "format_version", "art", "team", "name", "exportiert", "zuordnungen")


def exportiere(konfig):
    """MappingKonfiguration → Export-Dict. Prüft vorher (keine ungültigen Exporte)."""
    mapping.validiere(konfig)
    return {
        "format": FORMAT,
        "format_version": FORMAT_VERSION,
        "art": "vorlage" if konfig.ist_vorlage else "team",
        "team": konfig.team,
        "name": konfig.name,
        "exportiert": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "zuordnungen": [z.als_dict() for z in konfig.zuordnungen],
    }


def importiere(daten, erwartetes_team=None):
    """
    Export-Dict → geprüfte MappingKonfiguration.
    erwartetes_team: bei der Bridge die eigene Teamnummer; ein Team-Mapping eines anderen
    Teams wird abgelehnt (Architektur 6.4).
    """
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
    return konfig


def exportiere_datei(konfig, pfad):
    """Export atomar in eine Datei schreiben."""
    konf.speichere_json_atomar(pfad, exportiere(konfig))


def importiere_datei(pfad, erwartetes_team=None):
    """Datei lesen und prüfen. Lesefehler → KonfigurationsFehler, Inhaltsfehler → ValidierungsFehler."""
    return importiere(konf.lade_json(pfad), erwartetes_team)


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

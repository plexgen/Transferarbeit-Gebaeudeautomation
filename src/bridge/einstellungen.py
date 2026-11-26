"""
Einstellungen der Bridge aus bridge.json (AP7.3b; Detailkonzept AP7.0c, Kapitel 7.1, 8.2, 9.2).

Ablage teamgetrennt (E-7.3-2), nie in OneDrive oder auf Netzwerkfreigaben (E5):

    %LOCALAPPDATA%\\Transferarbeit-GA\\bridge\\team<n>\\bridge.json
    %LOCALAPPDATA%\\Transferarbeit-GA\\bridge\\team<n>\\aktive_konfiguration.json

Die zehn Felder, Standardwerte und Wertebereiche prüft ausschliesslich common.konfiguration
(BridgeKonfiguration, pruefe_bridge_konfiguration): team, broker, port, knx_host, knx_port, basis, startabfrage
(false), telegrammrate (20, 1–50), warteschlange_max (100, 1–1000), gueltigkeit_s (2,0, 0,5–30 s).

Die Einstellungen werden nur beim Start geladen; Änderungen wirken erst nach einem Neustart (Leitplanke 4).
startabfrage = true erzeugt nur einen Hinweis; der Wert bleibt unverändert, eine Leseabfrage gibt es nicht
(V-4 offen, E-7.3-4a). Meldungen enthalten keine vollständigen lokalen Pfade.
"""

from dataclasses import dataclass
from pathlib import Path

from common import konfiguration as konf
from common import topics

from .aktive_konfig import ohne_pfad

ORDNER_NAME = "bridge"
BRIDGE_JSON = "bridge.json"
AKTIVE_KONFIG = "aktive_konfiguration.json"

HINWEIS_STARTABFRAGE = ("«startabfrage» ist auf true gesetzt: Leseabfragen beim Start sind noch nicht freigegeben "
                        "(offener Punkt V-4) und werden nicht ausgeführt.")


@dataclass(frozen=True)
class Einstellungen:
    konfiguration: konf.BridgeKonfiguration
    hinweise: tuple = ()


def bridge_ordner(team, anlegen=True):
    """
    %LOCALAPPDATA%\\Transferarbeit-GA\\bridge\\team<n> (geprüft: lokal, nicht OneDrive, keine Netzwerkfreigabe).
    team ist nötig, weil jede Bridge ihren eigenen Ordner hat (E-7.3-2). Löst KonfigurationsFehler aus.
    """
    try:
        segment = topics.team_segment(team)
    except topics.TopicFehler as e:
        raise konf.KonfigurationsFehler(str(e)) from None
    try:
        ordner = konf.pruefe_lokaler_pfad(konf.app_datenordner(anlegen=anlegen) / ORDNER_NAME / segment)
        if anlegen:
            ordner.mkdir(parents=True, exist_ok=True)
    except konf.KonfigurationsFehler as e:
        raise konf.KonfigurationsFehler(ohne_pfad(e)) from e
    except OSError as e:
        raise konf.KonfigurationsFehler(ohne_pfad(f"Ordner der Bridge kann nicht angelegt werden ({e}).")) from e
    return ordner


def pfad_bridge_json(team, ordner=None):
    return Path(ordner if ordner is not None else bridge_ordner(team, anlegen=False)) / BRIDGE_JSON


def pfad_aktive_konfig(team, ordner=None):
    return Path(ordner if ordner is not None else bridge_ordner(team, anlegen=False)) / AKTIVE_KONFIG


def lade_einstellungen(pfad, erwartetes_team=None):
    """
    bridge.json laden und vollständig prüfen (common.konfiguration). erwartetes_team: Team des Ordners bzw. des
    Starts; eine Datei eines anderen Teams wird abgelehnt. Löst KonfigurationsFehler mit allen Fehlern aus
    (Meldung ohne vollständigen Pfad).
    """
    try:
        konfiguration = konf.lade_bridge_konfiguration(pfad)
    except konf.KonfigurationsFehler as e:
        raise konf.KonfigurationsFehler(ohne_pfad(e, pfad)) from e
    if erwartetes_team is not None and konfiguration.team != erwartetes_team:
        raise konf.KonfigurationsFehler(f"{Path(pfad).name} gehört zu Team {konfiguration.team}, "
                                        f"erwartet wird Team {erwartetes_team}.")
    hinweise = (HINWEIS_STARTABFRAGE,) if konfiguration.startabfrage else ()
    return Einstellungen(konfiguration=konfiguration, hinweise=hinweise)

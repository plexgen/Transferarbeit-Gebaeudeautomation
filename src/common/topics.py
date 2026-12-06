"""
MQTT-Topic-Aufbau, Teamnummern, Client-IDs und Topic-Prüfung.

Grundlagen (Architektur, Kapitel 3):
- Aufbau: <basis>/team<n>/<bereich>/...                      (E2)
- Bridge und neue Topics: getrennte .../set und .../status    (E7)
- Bestehende Simulator-Topics bleiben unverändert              (E7.1)
- Online-Status: <basis>/team<n>/simulator/status bzw. .../bridge/status
- Bridge-Client-ID: ga-t<n>-br-<8 Hex> (AP7.0c, F2/F-F), höchstens 23 Zeichen
- Simulator- und Dozenten-Client-ID (S5, AP5.3): ga-t<n>-sim-<8 Hex> bzw. ga-dz-<8 Hex>,
  höchstens 19 Zeichen, unabhängig von der Länge der Topic-Basis
"""

import hashlib
from dataclasses import dataclass

BASIS_STANDARD = "B-TGA-23-T-a"
MIN_TEAM = 1
MAX_TEAM = 10

SET = "set"
STATUS = "status"

SIMULATOR_BEREICH = "hallenbad"
ONLINE_KOMPONENTEN = ("simulator", "bridge")
ONLINE = "online"
OFFLINE = "offline"

# Erste Topic-Segmente, die in Mappings nicht verwendet werden dürfen,
# weil sie für den Simulator bzw. den Online-Status reserviert sind.
RESERVIERTE_BEREICHE = (SIMULATOR_BEREICH,) + ONLINE_KOMPONENTEN

# --- Bestehende Simulator-Topics (unverändert aus dem Original, E7.1) -----------
# Relativ zu <basis>/team<n>/hallenbad/
SIMULATOR_MESSWERTE = (
    "alarm",
    "wetter/temp", "wetter/wind", "wetter/regen",
    "schwimmhalle/temp_wasser", "schwimmhalle/temp_luft",
    "schwimmhalle/co2", "schwimmhalle/feuchte",
    "wasser/ph", "wasser/chlor", "wasser/pumpe", "wasser/filter",
    "energie/strom", "energie/waerme", "energie/pv",
)
SIMULATOR_STATUS = ("status/ventilator", "status/heizung")
SIMULATOR_STEUERUNG = ("steuerung/ventilator", "steuerung/heizung", "steuerung/pumpe", "steuerung/reset")

MAX_TOPIC_BYTES = 65535  # Grenze laut MQTT-Spezifikation


class TopicFehler(ValueError):
    """Ungültige Teamnummer, Basis oder ungültiges Topic."""


# ------------------------------------------------------------------
# Teamnummer und Basis
# ------------------------------------------------------------------

def pruefe_team(nr):
    """Gibt die Teamnummer (1–10) als int zurück oder löst TopicFehler aus."""
    if isinstance(nr, bool) or not isinstance(nr, int):
        raise TopicFehler(f"Teamnummer muss eine ganze Zahl sein (erhalten: {nr!r}).")
    if not MIN_TEAM <= nr <= MAX_TEAM:
        raise TopicFehler(f"Teamnummer muss zwischen {MIN_TEAM} und {MAX_TEAM} liegen (erhalten: {nr}).")
    return nr


def team_segment(nr):
    """team1 … team10"""
    return f"team{pruefe_team(nr)}"


def team_aus_segment(segment):
    """«team3» → 3; sonst None."""
    if not isinstance(segment, str) or not segment.startswith("team"):
        return None
    rest = segment[4:]
    if not rest.isdigit() or (len(rest) > 1 and rest[0] == "0"):
        return None
    nr = int(rest)
    return nr if MIN_TEAM <= nr <= MAX_TEAM else None


def pruefe_basis(basis):
    """Basis-Topic, z. B. «B-TGA-23-T-a»: ein Segment ohne Platzhalter."""
    if not isinstance(basis, str) or not basis.strip():
        raise TopicFehler("Basis-Topic darf nicht leer sein.")
    if basis != basis.strip():
        raise TopicFehler("Basis-Topic darf keine Leerzeichen am Anfang oder Ende enthalten.")
    if "/" in basis:
        raise TopicFehler("Basis-Topic darf keinen «/» enthalten.")
    _pruefe_zeichen(basis, "Basis-Topic")
    return basis


def team_praefix(nr, basis=BASIS_STANDARD):
    """<basis>/team<n>"""
    return f"{pruefe_basis(basis)}/{team_segment(nr)}"


# ------------------------------------------------------------------
# Relative Topics (für Mappings der Bridge)
# ------------------------------------------------------------------

def _pruefe_zeichen(text, was):
    if "+" in text or "#" in text:
        raise TopicFehler(f"{was} darf keine Platzhalter «+» oder «#» enthalten.")
    if "\x00" in text:
        raise TopicFehler(f"{was} darf kein Nullzeichen enthalten.")
    if text.startswith("$"):
        raise TopicFehler(f"{was} darf nicht mit «$» beginnen (reserviert für den Broker).")


def pruefe_relatives_topic(rel):
    """
    Prüft ein relatives Mapping-Topic wie «Beleuchtung/Erdgeschoss/Buero/EIN_AUS».

    Regeln: nicht leer; kein «/» am Anfang oder Ende; keine leeren Segmente; keine
    Platzhalter; kein Teampräfix; nicht in reservierten Bereichen (hallenbad, simulator,
    bridge); nicht auf «/set» oder «/status» endend (wird automatisch ergänzt, E7).
    Gibt das Topic zurück oder löst TopicFehler mit verständlicher Meldung aus.
    """
    if not isinstance(rel, str) or not rel.strip():
        raise TopicFehler("Topic fehlt.")
    if rel != rel.strip():
        raise TopicFehler(f"Topic «{rel}» darf keine Leerzeichen am Anfang oder Ende enthalten.")
    if rel.startswith("/") or rel.endswith("/"):
        raise TopicFehler(f"Topic «{rel}» darf nicht mit «/» beginnen oder enden.")
    segmente = rel.split("/")
    if any(s == "" for s in segmente):
        raise TopicFehler(f"Topic «{rel}» enthält ein leeres Segment («//»).")
    if any(s != s.strip() for s in segmente):
        raise TopicFehler(f"Topic «{rel}» enthält Leerzeichen am Anfang oder Ende eines Segments.")
    _pruefe_zeichen(rel, f"Topic «{rel}»")
    if segmente[0][:4] == "team" and segmente[0][4:].isdigit():
        raise TopicFehler(f"Topic «{rel}» muss relativ sein; das Teamsegment wird automatisch ergänzt.")
    if segmente[0] in RESERVIERTE_BEREICHE:
        raise TopicFehler(f"Topic «{rel}»: Bereich «{segmente[0]}» ist reserviert.")
    if segmente[-1] in (SET, STATUS):
        raise TopicFehler(f"Topic «{rel}» darf nicht auf «/{segmente[-1]}» enden; "
                          f"«/set» und «/status» werden automatisch ergänzt.")
    if len(rel.encode("utf-8")) > MAX_TOPIC_BYTES - 100:
        raise TopicFehler(f"Topic «{rel[:40]}…» ist zu lang.")
    return rel


def topic_absolut(nr, rel, basis=BASIS_STANDARD):
    """<basis>/team<n>/<rel>"""
    return f"{team_praefix(nr, basis)}/{pruefe_relatives_topic(rel)}"


def set_topic(nr, rel, basis=BASIS_STANDARD):
    """Befehlstopic einer Bridge-Zuordnung (E7)."""
    return f"{topic_absolut(nr, rel, basis)}/{SET}"


def status_topic(nr, rel, basis=BASIS_STANDARD):
    """Statustopic einer Bridge-Zuordnung (E7)."""
    return f"{topic_absolut(nr, rel, basis)}/{STATUS}"


# ------------------------------------------------------------------
# Simulator und Online-Status
# ------------------------------------------------------------------

def simulator_praefix(nr, basis=BASIS_STANDARD):
    """<basis>/team<n>/hallenbad – identisch mit dem Original-Simulator."""
    return f"{team_praefix(nr, basis)}/{SIMULATOR_BEREICH}"


def simulator_topic(nr, pfad, basis=BASIS_STANDARD):
    """Bestehendes Simulator-Topic, z. B. pfad «wasser/ph» oder «steuerung/pumpe»."""
    bekannt = SIMULATOR_MESSWERTE + SIMULATOR_STATUS + SIMULATOR_STEUERUNG
    if pfad not in bekannt:
        raise TopicFehler(f"«{pfad}» ist kein bestehendes Simulator-Topic.")
    return f"{simulator_praefix(nr, basis)}/{pfad}"


def online_topic(nr, komponente, basis=BASIS_STANDARD):
    """<basis>/team<n>/<simulator|bridge>/status"""
    if komponente not in ONLINE_KOMPONENTEN:
        raise TopicFehler(f"Komponente muss «simulator» oder «bridge» sein (erhalten: {komponente!r}).")
    return f"{team_praefix(nr, basis)}/{komponente}/{STATUS}"


def abo_alle_teams(basis=BASIS_STANDARD):
    """Abonnement der Dozenten-Anwendung für alle Teams."""
    return f"{pruefe_basis(basis)}/+/#"


def abo_team(nr, basis=BASIS_STANDARD):
    """Abonnement für ein Team (z. B. Simulator oder Bridge)."""
    return f"{team_praefix(nr, basis)}/#"


# ------------------------------------------------------------------
# Zerlegen (Dozenten-Anwendung, beide Topic-Strukturen, E7.1)
# ------------------------------------------------------------------

@dataclass(frozen=True)
class TopicInfo:
    team: int
    art: str        # "simulator", "online", "bridge_set", "bridge_status", "sonstiges"
    pfad: str       # relativ zum Team (Simulator: relativ zu hallenbad/)
    komponente: str = ""  # bei art == "online": simulator|bridge


def zerlege(topic, basis=BASIS_STANDARD):
    """
    Ordnet ein empfangenes Topic einem Team und einer Art zu.
    Gibt None zurück, wenn das Topic nicht zur Basis oder zu keinem gültigen Team gehört.
    """
    if not isinstance(topic, str):
        return None
    teile = topic.split("/")
    if len(teile) < 3 or teile[0] != basis:
        return None
    team = team_aus_segment(teile[1])
    if team is None:
        return None
    rest = teile[2:]
    if rest[0] == SIMULATOR_BEREICH and len(rest) > 1:
        return TopicInfo(team, "simulator", "/".join(rest[1:]))
    if rest[0] in ONLINE_KOMPONENTEN and rest[1:] == [STATUS]:
        return TopicInfo(team, "online", rest[0], rest[0])
    if len(rest) >= 2 and rest[-1] == SET:
        return TopicInfo(team, "bridge_set", "/".join(rest[:-1]))
    if len(rest) >= 2 and rest[-1] == STATUS:
        return TopicInfo(team, "bridge_status", "/".join(rest[:-1]))
    return TopicInfo(team, "sonstiges", "/".join(rest))


# ------------------------------------------------------------------
# Client-IDs
# ------------------------------------------------------------------

ROLLEN_MIT_TEAM = ("sim", "bridge")


def client_id(rolle, team=None, basis=BASIS_STANDARD, zusatz=""):
    """
    Eindeutige MQTT-Client-ID (Architektur 3.3):
        <basis>-team<n>-sim, <basis>-team<n>-bridge, <basis>-dozent
    zusatz: optionales Suffix (z. B. für Tests), nur [A-Za-z0-9-].
    Seit S5 (AP5.3) verwenden Simulator, Bridge und Dozenten-Anwendung simulator_client_id,
    bridge_client_id bzw. dozent_client_id. Diese Funktion bleibt unverändert für bestehende
    Hilfs- und Testclients erhalten; ihre Länge hängt von der Basis ab.
    """
    pruefe_basis(basis)
    if zusatz and not all(c.isalnum() or c == "-" for c in zusatz):
        raise TopicFehler("Zusatz der Client-ID darf nur Buchstaben, Ziffern und «-» enthalten.")
    if rolle in ROLLEN_MIT_TEAM:
        cid = f"{basis}-{team_segment(team)}-{rolle}"
    elif rolle == "dozent":
        if team is not None:
            raise TopicFehler("Die Dozenten-Anwendung hat keine Teamnummer.")
        cid = f"{basis}-dozent"
    else:
        raise TopicFehler(f"Unbekannte Rolle {rolle!r} (erlaubt: sim, bridge, dozent).")
    return f"{cid}-{zusatz}" if zusatz else cid


BRIDGE_CLIENT_ID_HEX = 8  # Länge des Hash-Anteils (F-F)


def bridge_client_id(team, basis):
    """
    Standardkonforme MQTT-Client-ID der Bridge (AP7.0c, F2/F-F):

        ga-t<n>-br-<h>

    <h> sind die ersten 8 Hex-Zeichen (klein) von SHA-256 über die Basis (UTF-8).
    Die Länge beträgt 17 bzw. 18 Zeichen, unabhängig von der Länge der Basis, also
    immer höchstens 23 (MQTT 3.1.1). Innerhalb einer Basis eindeutig über die
    Teamnummer; verschiedene Basen werden über den Hash-Anteil unterschieden.
    Simulator und Dozenten-Anwendung verwenden seit S5 (AP5.3) dasselbe Schema
    (simulator_client_id, dozent_client_id).
    """
    nr = pruefe_team(team)
    return f"ga-t{nr}-br-{basis_hash(basis)}"


def basis_hash(basis):
    """Erste 8 Hex-Zeichen (klein) von SHA-256 über die geprüfte Basis (UTF-8), wie F-F."""
    pruefe_basis(basis)
    return hashlib.sha256(basis.encode("utf-8")).hexdigest()[:BRIDGE_CLIENT_ID_HEX]


def simulator_client_id(team, basis):
    """
    MQTT-Client-ID des Simulators (S5, AP5.3; Schema analog zur Bridge, F-F):

        ga-t<n>-sim-<h>

    Länge 18 bzw. 19 Zeichen, unabhängig von der Länge der Basis (MQTT 3.1.1: höchstens 23).
    """
    nr = pruefe_team(team)
    return f"ga-t{nr}-sim-{basis_hash(basis)}"


def dozent_client_id(basis):
    """
    MQTT-Client-ID der Dozenten-Anwendung (MQTT-Monitor, S5, AP5.3):

        ga-dz-<h>

    Immer 14 Zeichen. Die Einzelinstanz-Sperre (AP5.2) stellt sicher, dass pro Rechner nur eine
    Dozenten-Anwendung läuft.
    """
    return f"ga-dz-{basis_hash(basis)}"

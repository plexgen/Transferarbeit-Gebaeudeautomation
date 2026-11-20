"""
Mapping-Datenmodell und Validierung.

Eine Zuordnung verbindet ein relatives MQTT-Topic mit einer KNX-Gruppenadresse:

    Zuordnung(bezeichnung, topic, gruppenadresse, dpt, richtung, uebersetzung=None, aktiv=True)

    richtung: "mqtt_zu_knx"   …/set empfangen → KNX schreiben
              "knx_zu_mqtt"   KNX empfangen   → …/status veröffentlichen
              "bidirektional" beides (E7: getrennte set-/status-Topics, keine Rückkopplung)

    Wertübersetzung (E16): Bei "mqtt_zu_knx" dürfen mehrere MQTT-Werte auf denselben KNX-Wert
    zeigen (z. B. STEP_DOWN und STOP → INCREASE). Bei "knx_zu_mqtt" und "bidirektional" muss
    die Übersetzung eindeutig umkehrbar sein.

Eine MappingKonfiguration ist entweder eine Vorlage (team = None) oder ein Team-Mapping
(team = 1–10, Leitplanke 5). Die Validierung liefert alle Fehler auf einmal mit
verständlichen Meldungen.
"""

from dataclasses import dataclass, field, replace

from . import dpt as dpt_modul
from . import topics

RICHTUNGEN = ("mqtt_zu_knx", "knx_zu_mqtt", "bidirektional")
RICHTUNG_TEXT = {"mqtt_zu_knx": "MQTT → KNX", "knx_zu_mqtt": "KNX → MQTT", "bidirektional": "bidirektional"}
MAX_BEZEICHNUNG = 100
MAX_NAME = 100

# --- Eingebaute Funktionen der Original-Bridge (nur gelesen aus original/) ----------
# Gruppenadressen 0/0/1–0/0/15 und Topics (relativ, ohne Basis/Team und ohne set/status).
EINGEBAUTE_GA = tuple(f"0/0/{i}" for i in range(1, 16))
EINGEBAUTE_TOPICS = (
    "Beleuchtung/Erdgeschoss/Buero/EIN_AUS",
    "Beleuchtung/Erdgeschoss/Flur/EIN_AUS",
    "Beleuchtung/Erdgeschoss/Hauptschalter/EIN_AUS",
    "Beleuchtung/Erdgeschoss/Dimmen/EIN_AUS",
    "Beleuchtung/Erdgeschoss/Dimmen/FEEDBACK",
    "Beleuchtung/Erdgeschoss/Dimmen/CONTROL",
    "Beschattung/Rollladen/BEWEGEN",
    "Beschattung/Rollladen/SCHRITT_STOP",
    "Beschattung/Rollladen/POSITION",
    "Beschattung/Jalousie/BEWEGEN",
    "Beschattung/Jalousie/SCHRITT_STOP",
    "Beschattung/Jalousie/POSITION",
    "Beschattung/Jalousie/LAMELLEN_WINKEL",
)


class ValidierungsFehler(ValueError):
    """Enthält alle gefundenen Fehler als Liste verständlicher Meldungen."""

    def __init__(self, fehler):
        self.fehler = list(fehler)
        super().__init__("; ".join(self.fehler) if self.fehler else "Ungültige Konfiguration.")


# ------------------------------------------------------------------
# Gruppenadresse
# ------------------------------------------------------------------

def pruefe_gruppenadresse(ga):
    """
    Dreistufige Gruppenadresse Haupt/Mittel/Unter: 0–31 / 0–7 / 0–255.
    0/0/0 ist nicht zulässig. Gibt die normalisierte Adresse zurück oder löst ValueError aus.
    """
    if not isinstance(ga, str) or not ga.strip():
        raise ValueError("Gruppenadresse fehlt.")
    teile = ga.strip().split("/")
    if len(teile) != 3:
        raise ValueError(f"Gruppenadresse «{ga}» muss dreistufig sein (Haupt/Mittel/Unter, z. B. 1/2/3).")
    if not all(t.isdigit() and t.isascii() for t in teile):
        raise ValueError(f"Gruppenadresse «{ga}» darf nur Zahlen enthalten.")
    haupt, mittel, unter = (int(t) for t in teile)
    if not 0 <= haupt <= 31:
        raise ValueError(f"Gruppenadresse «{ga}»: Hauptgruppe muss 0–31 sein.")
    if not 0 <= mittel <= 7:
        raise ValueError(f"Gruppenadresse «{ga}»: Mittelgruppe muss 0–7 sein.")
    if not 0 <= unter <= 255:
        raise ValueError(f"Gruppenadresse «{ga}»: Untergruppe muss 0–255 sein.")
    if (haupt, mittel, unter) == (0, 0, 0):
        raise ValueError("Gruppenadresse 0/0/0 ist nicht zulässig.")
    return f"{haupt}/{mittel}/{unter}"


# ------------------------------------------------------------------
# Datenmodell
# ------------------------------------------------------------------

@dataclass
class Zuordnung:
    bezeichnung: str
    topic: str
    gruppenadresse: str
    dpt: str
    richtung: str
    uebersetzung: dict | None = None
    aktiv: bool = True

    def als_dict(self):
        return {
            "bezeichnung": self.bezeichnung,
            "topic": self.topic,
            "gruppenadresse": self.gruppenadresse,
            "dpt": self.dpt,
            "richtung": self.richtung,
            "uebersetzung": dict(self.uebersetzung) if self.uebersetzung else None,
            "aktiv": self.aktiv,
        }

    @property
    def mqtt_zu_knx(self):
        return self.richtung in ("mqtt_zu_knx", "bidirektional")

    @property
    def knx_zu_mqtt(self):
        return self.richtung in ("knx_zu_mqtt", "bidirektional")


@dataclass
class MappingKonfiguration:
    name: str
    team: int | None = None          # None = Vorlage, 1–10 = Team-Mapping
    zuordnungen: list = field(default_factory=list)

    @property
    def ist_vorlage(self):
        return self.team is None

    def als_dict(self):
        return {"name": self.name, "team": self.team,
                "zuordnungen": [z.als_dict() for z in self.zuordnungen]}

    def aktive(self):
        return [z for z in self.zuordnungen if z.aktiv]


ZUORDNUNG_FELDER = ("bezeichnung", "topic", "gruppenadresse", "dpt", "richtung", "uebersetzung", "aktiv")
PFLICHTFELDER = ("bezeichnung", "topic", "gruppenadresse", "dpt", "richtung")


def zuordnung_aus_dict(d, nr=None):
    """Dict → Zuordnung. Löst ValidierungsFehler bei Strukturfehlern aus (fehlende/unbekannte Felder)."""
    wo = f"Zuordnung {nr}" if nr is not None else "Zuordnung"
    if not isinstance(d, dict):
        raise ValidierungsFehler([f"{wo}: muss ein Objekt sein."])
    fehler = [f"{wo}: Feld «{f}» fehlt." for f in PFLICHTFELDER if f not in d]
    fehler += [f"{wo}: unbekanntes Feld «{f}»." for f in d if f not in ZUORDNUNG_FELDER]
    if fehler:
        raise ValidierungsFehler(fehler)
    return Zuordnung(
        bezeichnung=d["bezeichnung"], topic=d["topic"], gruppenadresse=d["gruppenadresse"],
        dpt=d["dpt"], richtung=d["richtung"], uebersetzung=d.get("uebersetzung"),
        aktiv=d.get("aktiv", True))


def konfiguration_aus_dict(d):
    """Dict → MappingKonfiguration (ohne inhaltliche Prüfung; dafür pruefe_konfiguration)."""
    if not isinstance(d, dict):
        raise ValidierungsFehler(["Konfiguration muss ein Objekt sein."])
    fehler = [f"Feld «{f}» fehlt." for f in ("name", "zuordnungen") if f not in d]
    if fehler:
        raise ValidierungsFehler(fehler)
    if not isinstance(d["zuordnungen"], list):
        raise ValidierungsFehler(["«zuordnungen» muss eine Liste sein."])
    zuordnungen, fehler = [], []
    for i, z in enumerate(d["zuordnungen"], start=1):
        try:
            zuordnungen.append(zuordnung_aus_dict(z, i))
        except ValidierungsFehler as e:
            fehler += e.fehler
    if fehler:
        raise ValidierungsFehler(fehler)
    return MappingKonfiguration(name=d["name"], team=d.get("team"), zuordnungen=zuordnungen)


# ------------------------------------------------------------------
# Validierung
# ------------------------------------------------------------------

def _wo(nr, z):
    name = z.bezeichnung if isinstance(z.bezeichnung, str) and z.bezeichnung.strip() else "ohne Bezeichnung"
    return f"Zuordnung {nr} «{name}»"


def pruefe_zuordnung(z, nr=1):
    """Prüft eine einzelne Zuordnung; gibt eine Liste von Fehlermeldungen zurück."""
    wo = _wo(nr, z)
    fehler = []
    if not isinstance(z.bezeichnung, str) or not z.bezeichnung.strip():
        fehler.append(f"Zuordnung {nr}: Bezeichnung fehlt.")
    elif len(z.bezeichnung) > MAX_BEZEICHNUNG:
        fehler.append(f"{wo}: Bezeichnung ist länger als {MAX_BEZEICHNUNG} Zeichen.")
    try:
        topics.pruefe_relatives_topic(z.topic)
    except topics.TopicFehler as e:
        fehler.append(f"{wo}: {e}")
    try:
        pruefe_gruppenadresse(z.gruppenadresse)
    except ValueError as e:
        fehler.append(f"{wo}: {e}")
    dpt_ok = z.dpt in dpt_modul.UNTERSTUETZTE_DPT
    if not dpt_ok:
        fehler.append(f"{wo}: DPT «{z.dpt}» wird nicht unterstützt "
                      f"(erlaubt: {', '.join(dpt_modul.UNTERSTUETZTE_DPT)}).")
    if z.richtung not in RICHTUNGEN:
        fehler.append(f"{wo}: Richtung «{z.richtung}» ist ungültig (erlaubt: {', '.join(RICHTUNGEN)}).")
    if not isinstance(z.aktiv, bool):
        fehler.append(f"{wo}: «aktiv» muss true oder false sein.")
    if z.uebersetzung is not None and dpt_ok:
        # E16: Nur bei reinem MQTT→KNX dürfen mehrere MQTT-Werte auf denselben KNX-Wert zeigen.
        # KNX→MQTT und bidirektional (sowie ungültige Richtung) verlangen eine eindeutige Umkehrung.
        eindeutig = z.richtung != "mqtt_zu_knx"
        fehler += [f"{wo}: {f}" for f in dpt_modul.pruefe_uebersetzung(z.dpt, z.uebersetzung, eindeutig)]
    return fehler


def pruefe_konfiguration(konfig, eingebaute_pruefen=True):
    """
    Prüft eine MappingKonfiguration vollständig und gibt alle Fehler als Liste zurück.

    Zusätzlich zu den Einzelprüfungen:
    - Name vorhanden; Team None (Vorlage) oder 1–10
    - Bezeichnungen eindeutig
    - Topics unter den aktiven Zuordnungen eindeutig (sonst widersprüchliche set/status-Topics)
    - gleiche Gruppenadresse nur mit gleichem DPT
    - keine Überschneidung mit den eingebauten Bridge-Funktionen (P7)
    """
    fehler = []
    if not isinstance(konfig.name, str) or not konfig.name.strip():
        fehler.append("Name der Konfiguration fehlt.")
    elif len(konfig.name) > MAX_NAME:
        fehler.append(f"Name der Konfiguration ist länger als {MAX_NAME} Zeichen.")
    if konfig.team is not None:
        try:
            topics.pruefe_team(konfig.team)
        except topics.TopicFehler as e:
            fehler.append(str(e))

    bezeichnungen, topic_von, ga_dpt = {}, {}, {}
    for nr, z in enumerate(konfig.zuordnungen, start=1):
        einzel = pruefe_zuordnung(z, nr)
        fehler += einzel
        wo = _wo(nr, z)
        if isinstance(z.bezeichnung, str) and z.bezeichnung.strip():
            schluessel = z.bezeichnung.strip().casefold()
            if schluessel in bezeichnungen:
                fehler.append(f"{wo}: Bezeichnung ist bereits bei Zuordnung {bezeichnungen[schluessel]} vergeben.")
            else:
                bezeichnungen[schluessel] = nr
        if einzel or not z.aktiv:
            continue
        ga = pruefe_gruppenadresse(z.gruppenadresse)
        if z.topic in topic_von:
            fehler.append(f"{wo}: Topic «{z.topic}» wird bereits von Zuordnung {topic_von[z.topic]} verwendet.")
        else:
            topic_von[z.topic] = nr
        if ga in ga_dpt and ga_dpt[ga][0] != z.dpt:
            fehler.append(f"{wo}: Gruppenadresse {ga} ist bei Zuordnung {ga_dpt[ga][1]} mit DPT "
                          f"{ga_dpt[ga][0]} hinterlegt, hier mit DPT {z.dpt} – widersprüchlich.")
        else:
            ga_dpt.setdefault(ga, (z.dpt, nr))
        if eingebaute_pruefen:
            if ga in EINGEBAUTE_GA:
                fehler.append(f"{wo}: Gruppenadresse {ga} wird bereits von einer eingebauten Bridge-Funktion verwendet.")
            if z.topic in EINGEBAUTE_TOPICS:
                fehler.append(f"{wo}: Topic «{z.topic}» wird bereits von einer eingebauten Bridge-Funktion verwendet.")
    return fehler


def validiere(konfig, eingebaute_pruefen=True):
    """Wie pruefe_konfiguration, löst aber ValidierungsFehler aus, wenn Fehler vorliegen."""
    fehler = pruefe_konfiguration(konfig, eingebaute_pruefen)
    if fehler:
        raise ValidierungsFehler(fehler)
    return konfig


def kopie_fuer_team(vorlage, team):
    """E8: unabhängige Kopie einer Vorlage für ein Team (tiefe Kopie aller Zuordnungen)."""
    topics.pruefe_team(team)
    if not vorlage.ist_vorlage:
        raise ValueError("Nur eine Vorlage (ohne Team) kann einem Team zugewiesen werden.")
    return MappingKonfiguration(
        name=vorlage.name, team=team,
        zuordnungen=[replace(z, uebersetzung=dict(z.uebersetzung) if z.uebersetzung else None)
                     for z in vorlage.zuordnungen])

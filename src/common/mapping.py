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

# AP7.1 C1 (F10, O-6): Es gibt keine eingebauten Gruppenadressen oder Topics. Konflikte werden
# ausschliesslich aus der geladenen Konfiguration abgeleitet; die Adressen und Topics der
# ETS-Testanlage sind gewöhnliche, frei verwendbare Werte (Testmaterial, kein Standard).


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


def _pruefe_topic_rolle(belegung, nr, z, wo):
    """
    Topic-Regeln R-T1 bis R-T4 für eine aktive, einzeln gültige Zuordnung (AP7.0c, 3.1).
    belegung: Topic → {"sendend": (nr, z), "meldend": (nr, z), "bidirektional": nr, "erste": nr};
    wird nur bei fehlerfreier Zuordnung ergänzt (die zuerst eingetragene Zuordnung behält das Topic).
    """
    t = z.topic
    b = belegung.get(t)
    if b is not None and b["bidirektional"] is not None:                       # R-T4
        return [f"{wo}: Topic «{t}» wird bereits von Zuordnung {b['bidirektional']} verwendet; eine "
                f"bidirektionale Zuordnung belegt ihr Topic allein (sendend und meldend)."]
    if b is not None and z.richtung == "bidirektional":                        # R-T4
        return [f"{wo}: Topic «{t}» wird bereits von Zuordnung {b['erste']} verwendet; eine "
                f"bidirektionale Zuordnung belegt ihr Topic allein (sendend und meldend)."]
    if b is None:
        b = belegung[t] = {"sendend": None, "meldend": None, "bidirektional": None, "erste": nr}
    if z.richtung == "bidirektional":
        b.update(sendend=(nr, z), meldend=(nr, z), bidirektional=nr)
        return []
    rolle, text = ("sendend", "sendende") if z.richtung == "mqtt_zu_knx" else ("meldend", "meldende")
    if b[rolle] is not None:                                                    # R-T1 bzw. R-T2
        return [f"{wo}: Topic «{t}» hat bereits eine {text} Zuordnung (Nr. {b[rolle][0]})."]
    b[rolle] = (nr, z)
    if b["sendend"] and b["meldend"]:                                           # R-T3: F3-Paar
        (ns, zs), (nm, zm) = b["sendend"], b["meldend"]
        if zs.dpt != zm.dpt:
            return [f"{wo}: Topic «{t}»: Die sendende Zuordnung (Nr. {ns}, DPT {zs.dpt}) und die meldende "
                    f"Zuordnung (Nr. {nm}, DPT {zm.dpt}) müssen denselben DPT haben."]
    return []


def hinweise(konfig) -> list[str]:
    """
    Hinweise zu einer Konfiguration (H1, F-B); sie machen die Konfiguration nicht ungültig und
    sind getrennt von pruefe_konfiguration (AP7.0c, 3.1).

    H1: F3-Paar (genau eine nur sendende und genau eine nur meldende aktive Zuordnung auf demselben
    Topic, gleicher DPT) mit unterschiedlichen Übersetzungstabellen – einschliesslich des Falls,
    dass nur eine der beiden eine Übersetzung hat.

    Berücksichtigt werden nur aktive, einzeln gültige Zuordnungen und Topics, die genau ein
    regelkonformes F3-Paar bilden. Rückgabe: Liste verständlicher Meldungen (leer = keine Hinweise),
    in der Reihenfolge der Topics in der Konfiguration.
    """
    gruppen = {}
    for nr, z in enumerate(konfig.zuordnungen, start=1):
        if z.aktiv is True and not pruefe_zuordnung(z, nr):
            gruppen.setdefault(z.topic, []).append((nr, z))
    ergebnis = []
    for t, eintraege in gruppen.items():
        if len(eintraege) != 2:
            continue
        sendend = [e for e in eintraege if e[1].richtung == "mqtt_zu_knx"]
        meldend = [e for e in eintraege if e[1].richtung == "knx_zu_mqtt"]
        if len(sendend) != 1 or len(meldend) != 1:
            continue
        (ns, zs), (nm, zm) = sendend[0], meldend[0]
        if zs.dpt != zm.dpt:
            continue                                     # Fehler nach R-T3, kein Hinweis
        us, um = zs.uebersetzung or None, zm.uebersetzung or None
        if us == um:
            continue
        if us is None or um is None:
            welche = "sendende" if um is None else "meldende"
            grund = f"nur die {welche} Zuordnung hat eine Übersetzung"
        else:
            grund = "die Übersetzungstabellen sind unterschiedlich"
        ergebnis.append(f"Hinweis: Topic «{t}»: F3-Paar aus sendender {_wo(ns, zs)} und meldender "
                        f"{_wo(nm, zm)} – {grund}. Die Konfiguration ist gültig; bitte prüfen, ob "
                        f"das beabsichtigt ist.")
    return ergebnis


def pruefe_konfiguration(konfig):
    """
    Prüft eine MappingKonfiguration vollständig und gibt alle Fehler als Liste zurück.

    Zusätzlich zu den Einzelprüfungen:
    - Name vorhanden; Team None (Vorlage) oder 1–10
    - Bezeichnungen eindeutig
    - Topic-Regeln unter den aktiven Zuordnungen, abhängig von der Richtung (AP7.0c, 3.1; F3):
        R-T1  höchstens eine sendende Zuordnung (mqtt_zu_knx, bidirektional) pro Topic
        R-T2  höchstens eine meldende Zuordnung (knx_zu_mqtt, bidirektional) pro Topic
        R-T3  F3-Paar: genau eine nur sendende + genau eine nur meldende Zuordnung auf demselben
              Topic ist erlaubt, wenn beide denselben DPT haben (GA dürfen verschieden sein)
        R-T4  eine bidirektionale Zuordnung belegt ihr Topic allein
    - gleiche Gruppenadresse nur mit gleichem DPT

    Es gibt keine eingebauten, reservierten Gruppenadressen oder Topics (F10; die frühere
    Prüfung P7 ist aufgehoben). Hinweise (H1) liefert die getrennte Funktion hinweise().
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

    bezeichnungen, belegung, ga_dpt = {}, {}, {}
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
        fehler += _pruefe_topic_rolle(belegung, nr, z, wo)
        if ga in ga_dpt and ga_dpt[ga][0] != z.dpt:
            fehler.append(f"{wo}: Gruppenadresse {ga} ist bei Zuordnung {ga_dpt[ga][1]} mit DPT "
                          f"{ga_dpt[ga][0]} hinterlegt, hier mit DPT {z.dpt} – widersprüchlich.")
        else:
            ga_dpt.setdefault(ga, (z.dpt, nr))
    return fehler


def validiere(konfig):
    """Wie pruefe_konfiguration, löst aber ValidierungsFehler aus, wenn Fehler vorliegen."""
    fehler = pruefe_konfiguration(konfig)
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

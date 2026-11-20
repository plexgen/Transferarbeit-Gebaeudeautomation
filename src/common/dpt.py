"""
Konvertierung der sechs unterstützten KNX-DPT (E13) und Wertübersetzung.

Drei Ebenen:
    MQTT-Text  ⇄  Standardwert (Text)  ⇄  KNX-Wert (xknx)  ⇄  KNX-Nutzdaten (DPTBinary/DPTArray)
         Übersetzung (optional)    mqtt_zu_wert / wert_zu_mqtt     zu_knx / von_knx

Standardwerte (an der Original-Bridge ausgerichtet, Gross-/Kleinschreibung egal):

    1.001  Schalten          ON | OFF
    1.007  Schritt           INCREASE | DECREASE
    1.008  Auf/Ab            UP | DOWN
    3.007  Dimmen relativ    UP:n | DOWN:n (n = 1–7) | UP | DOWN (= Schritt 3) | STOP
    5.001  Prozent           0 … 100   (Auflösung 100/255 ≈ 0,39 %)
    5.003  Winkel            0 … 360   (Auflösung 360/255 ≈ 1,41°)

Werte ausserhalb des Bereichs werden abgelehnt (nicht begrenzt).
Für 5.001/5.003 liefert KNX→MQTT ganze Zahlen; xknx rundet beim Zurücklesen auf ganze Einheiten.
"""

from dataclasses import dataclass

from xknx.dpt import DPTBase
from xknx.dpt.dpt_1 import Step, Switch, UpDown
from xknx.dpt.dpt_3 import ControlDimming, Step as DimmSchritt
from xknx.exceptions import ConversionError

UNTERSTUETZTE_DPT = ("1.001", "1.007", "1.008", "3.007", "5.001", "5.003")

AUFLOESUNG = {"5.001": 100 / 255, "5.003": 360 / 255}
BEREICH = {"5.001": (0, 100), "5.003": (0, 360)}
DIMM_STANDARD_SCHRITT = 3   # wie Original-Bridge bei «UP»/«DOWN»


@dataclass(frozen=True)
class DptInfo:
    nummer: str
    name: str
    werte: str


DPT_INFO = {
    "1.001": DptInfo("1.001", "Schalten", "ON, OFF"),
    "1.007": DptInfo("1.007", "Schritt", "INCREASE, DECREASE"),
    "1.008": DptInfo("1.008", "Auf/Ab", "UP, DOWN"),
    "3.007": DptInfo("3.007", "Dimmen relativ", "UP:1–7, DOWN:1–7, UP, DOWN, STOP"),
    "5.001": DptInfo("5.001", "Prozent", "0–100"),
    "5.003": DptInfo("5.003", "Winkel", "0–360"),
}

_ENUM_WERTE = {
    "1.001": {"ON": Switch.ON, "OFF": Switch.OFF},
    "1.007": {"INCREASE": Step.INCREASE, "DECREASE": Step.DECREASE},
    "1.008": {"UP": UpDown.UP, "DOWN": UpDown.DOWN},
}


class DptFehler(ValueError):
    """Nicht unterstützter DPT oder ungültiger Wert."""


def pruefe_dpt(dpt):
    if dpt not in UNTERSTUETZTE_DPT:
        raise DptFehler(f"DPT «{dpt}» wird nicht unterstützt (erlaubt: {', '.join(UNTERSTUETZTE_DPT)}).")
    return dpt


def _transcoder(dpt):
    return DPTBase.parse_transcoder(pruefe_dpt(dpt))


# ------------------------------------------------------------------
# MQTT-Text ⇄ KNX-Wert
# ------------------------------------------------------------------

def mqtt_zu_wert(dpt, text):
    """Standardwert als Text → KNX-Wert für xknx. Löst DptFehler mit verständlicher Meldung aus."""
    pruefe_dpt(dpt)
    if not isinstance(text, str):
        raise DptFehler(f"DPT {dpt}: Wert muss Text sein (erhalten: {type(text).__name__}).")
    roh = text.strip()
    t = roh.upper()
    if dpt in _ENUM_WERTE:
        if t not in _ENUM_WERTE[dpt]:
            raise DptFehler(f"DPT {dpt}: «{roh}» ist ungültig (erlaubt: {DPT_INFO[dpt].werte}).")
        return _ENUM_WERTE[dpt][t]
    if dpt == "3.007":
        if t == "STOP":
            return ControlDimming(DimmSchritt.DECREASE, 0)
        richtung, _, schritt = t.partition(":")
        if richtung not in ("UP", "DOWN"):
            raise DptFehler(f"DPT 3.007: «{roh}» ist ungültig (erlaubt: {DPT_INFO[dpt].werte}).")
        if schritt == "":
            n = DIMM_STANDARD_SCHRITT
        elif schritt.isdigit() and 1 <= int(schritt) <= 7:
            n = int(schritt)
        else:
            raise DptFehler(f"DPT 3.007: Schrittweite in «{roh}» muss 1 bis 7 sein.")
        return ControlDimming(DimmSchritt.INCREASE if richtung == "UP" else DimmSchritt.DECREASE, n)
    # 5.001 / 5.003
    try:
        zahl = float(roh.replace(",", "."))
    except ValueError:
        raise DptFehler(f"DPT {dpt}: «{roh}» ist keine Zahl (erlaubt: {DPT_INFO[dpt].werte}).") from None
    if zahl != zahl or zahl in (float("inf"), float("-inf")):
        raise DptFehler(f"DPT {dpt}: «{roh}» ist keine gültige Zahl.")
    unten, oben = BEREICH[dpt]
    if not unten <= zahl <= oben:
        raise DptFehler(f"DPT {dpt}: {roh} liegt ausserhalb von {unten}–{oben}.")
    return zahl


def wert_zu_mqtt(dpt, wert):
    """KNX-Wert (von xknx) → Standardwert als Text."""
    pruefe_dpt(dpt)
    if dpt in _ENUM_WERTE:
        for text, enum in _ENUM_WERTE[dpt].items():
            if wert == enum or (isinstance(wert, bool) and wert == enum.value):
                return text
        raise DptFehler(f"DPT {dpt}: unerwarteter Wert {wert!r}.")
    if dpt == "3.007":
        if not isinstance(wert, ControlDimming):
            raise DptFehler(f"DPT 3.007: unerwarteter Wert {wert!r}.")
        if wert.step_code == 0:
            return "STOP"
        return f"{'UP' if wert.control == DimmSchritt.INCREASE else 'DOWN'}:{wert.step_code}"
    if isinstance(wert, bool) or not isinstance(wert, (int, float)):
        raise DptFehler(f"DPT {dpt}: unerwarteter Wert {wert!r}.")
    return str(round(wert))


# ------------------------------------------------------------------
# KNX-Wert ⇄ KNX-Nutzdaten (über xknx)
# ------------------------------------------------------------------

def zu_knx(dpt, wert):
    """KNX-Wert → DPTBinary/DPTArray (xknx)."""
    try:
        return _transcoder(dpt).to_knx(wert)
    except ConversionError as e:
        raise DptFehler(f"DPT {dpt}: Wert {wert!r} kann nicht umgewandelt werden.") from e


def von_knx(dpt, nutzdaten):
    """DPTBinary/DPTArray → KNX-Wert (xknx)."""
    try:
        return _transcoder(dpt).from_knx(nutzdaten)
    except ConversionError as e:
        raise DptFehler(f"DPT {dpt}: empfangene Daten {nutzdaten!r} sind ungültig.") from e


def rundlauf(dpt, text):
    """MQTT-Text → KNX → zurück: zeigt, welcher Wert nach der Übertragung tatsächlich ankommt."""
    return wert_zu_mqtt(dpt, von_knx(dpt, zu_knx(dpt, mqtt_zu_wert(dpt, text))))


def ist_gueltig(dpt, text):
    try:
        mqtt_zu_wert(dpt, text)
        return True
    except DptFehler:
        return False


# ------------------------------------------------------------------
# Wertübersetzung (optional, z. B. EIN/AUS ⇄ ON/OFF)
# ------------------------------------------------------------------

def pruefe_uebersetzung(dpt, tabelle, eindeutig=True):
    """
    Tabelle {MQTT-Wert: Standardwert}. Gibt eine Liste verständlicher Fehlermeldungen zurück.

    Regeln: Schlüssel und Werte sind nicht leerer Text; jeder Zielwert ist ein gültiger
    Standardwert des DPT; ein Schlüssel, der selbst ein Standardwert ist, muss auf sich selbst zeigen.
    eindeutig=True (Standard): Zielwerte müssen auch nach der KNX-Rundung eindeutig sein, damit die
    Rückrichtung KNX→MQTT möglich ist. eindeutig=False erlaubt mehrere MQTT-Werte für denselben
    KNX-Wert (nur für die Richtung MQTT→KNX, E16).
    """
    fehler = []
    if tabelle is None:
        return fehler
    if not isinstance(tabelle, dict):
        return ["Übersetzung muss eine Tabelle {MQTT-Wert: Standardwert} sein."]
    if not tabelle:
        return ["Übersetzung ist leer; Feld weglassen, wenn keine Übersetzung nötig ist."]
    gesehen = {}
    for mqtt_wert, standard in tabelle.items():
        if not isinstance(mqtt_wert, str) or not mqtt_wert.strip():
            fehler.append(f"Übersetzung: MQTT-Wert {mqtt_wert!r} muss nicht leerer Text sein.")
            continue
        if not isinstance(standard, str) or not standard.strip():
            fehler.append(f"Übersetzung «{mqtt_wert}»: Zielwert muss nicht leerer Text sein.")
            continue
        try:
            mqtt_zu_wert(dpt, standard)
        except DptFehler as e:
            fehler.append(f"Übersetzung «{mqtt_wert}» → «{standard}»: {e}")
            continue
        norm = rundlauf(dpt, standard)
        if eindeutig and norm in gesehen:
            fehler.append(f"Übersetzung: «{gesehen[norm]}» und «{mqtt_wert}» zeigen beide auf «{norm}»; "
                          f"die Rückrichtung KNX→MQTT wäre nicht eindeutig.")
        gesehen[norm] = mqtt_wert
        if ist_gueltig(dpt, mqtt_wert) and rundlauf(dpt, mqtt_wert) != norm:
            fehler.append(f"Übersetzung «{mqtt_wert}» → «{standard}» ist widersprüchlich: "
                          f"«{mqtt_wert}» ist selbst ein Standardwert von DPT {dpt}.")
    return fehler


def uebersetze_mqtt_zu_knx(dpt, text, tabelle=None):
    """Empfangener MQTT-Text → KNX-Wert. Werte ausserhalb der Tabelle gelten als Standardwert."""
    if tabelle:
        text = tabelle.get(text.strip(), text) if isinstance(text, str) else text
    return mqtt_zu_wert(dpt, text)


def uebersetze_knx_zu_mqtt(dpt, wert, tabelle=None):
    """KNX-Wert → MQTT-Text für das status-Topic, mit Rückübersetzung falls vorhanden."""
    text = wert_zu_mqtt(dpt, wert)
    if tabelle:
        rueck = {rundlauf(dpt, standard): mqtt_wert for mqtt_wert, standard in tabelle.items()}
        return rueck.get(text, text)
    return text

"""
Generische Mapping-Engine der Bridge ohne Ein- und Ausgabe (AP7.2; Detailkonzept AP7.0c, Kapitel 4–6).

Die Engine übersetzt Ereignisse anhand einer unveränderlichen Engine-Tabelle:

    MQTT …/set  (relatives Topic, Text)   → mqtt_zu_knx → KnxBefehl oder Meldung
    KNX-Telegramm (GA, Nutzdaten)         → knx_zu_mqtt → MqttStatus und/oder Meldung
    periodischer Aufruf (Zeit)            → tick        → Ausgaben der Funktionsbausteine

Grundsätze:
- Reine Verarbeitung: kein Netz, keine Dateien, keine Uhr (die Zeit wird übergeben), keine Oberfläche,
  kein Protokoll. Abhängigkeiten nur zu common.mapping, common.dpt, common.topics und bridge.bausteine.
- Keine festen Gruppenadressen, Topics oder Zuordnungen: alles stammt aus der geladenen Konfiguration
  (Kapitel 0, F10).
- Die Engine-Tabelle wird nur aus einer gültigen Konfiguration gebaut (mapping.validiere) und ist danach
  unveränderlich; sie enthält auch die Instanzen der Funktionsbausteine. Ein Tabellenwechsel ersetzt sie
  als Ganzes. Jeder Aufruf arbeitet mit genau einer Tabellenversion.
- Rückkopplungsschutz S3 (P1): knx_zu_mqtt liefert nie einen KnxBefehl – weder aus dem Standardweg noch aus
  bei_knx eines Bausteins; ein solcher Befehl wird verworfen und gemeldet. Zusätzlich (Option B, Entscheid
  vom 25.11.2026): Ein Baustein mit beobachteten GA darf auch in tick keinen KnxBefehl liefern, damit kein
  indirekter Pfad KNX → gespeicherter Zustand → tick → KNX entsteht.
- F3-Paare (R-T3): sendende Zuordnungen werden nach Topic, meldende nach GA nachgeschlagen; ein Telegramm
  auf der Schalt-GA erzeugt deshalb keinen Status.
- DPT-Umwandlung und Wertübersetzung (E13, E16) ausschliesslich über common.dpt.

Funktionsbausteine (P4, Kapitel 4.3; Schnittstelle in bridge.bausteine):
- Ein Topic, das ein Baustein übernimmt, wird nur von dessen bei_mqtt verarbeitet (nicht von der
  Standardzuordnung, die aber vorhanden sein muss).
- bei_knx wird nach dem Standardweg für jede beobachtete GA aufgerufen, mit dem nach DPT dekodierten Wert.
- tick(zeit) reicht die Zeit unverändert an alle Bausteine weiter; KnxBefehl aus tick nur für Bausteine ohne
  beobachtete GA (Option B).
- Jede Ausgabe wird geprüft (KnxBefehl: gültige GA, unterstützter DPT, passende Nutzdaten; MqttStatus:
  gültiges relatives Topic und Text); ungültige Einträge werden verworfen und gemeldet.
- Ein Fehler eines Bausteins verwirft nur dessen Anteil; der Baustein bleibt aktiv.
- Sperren: jede Baustein-Instanz hat eine eigene threading.Lock, die nur während ihrer Aufrufe gehalten wird.
  Der normale Mapping-Weg verwendet keine Sperre.
"""

import threading
from dataclasses import dataclass, replace
from types import MappingProxyType

from common import dpt as dpt_modul
from common import mapping, topics

from . import bausteine as bausteine_modul

# Stufen einer Meldung (O-7.2-11)
HINWEIS = "hinweis"
FEHLER = "fehler"
STUFEN = (HINWEIS, FEHLER)

QUELLE_ENGINE = "Engine"   # Quelle von Meldungen, die keiner Zuordnung zugeordnet werden können


# ------------------------------------------------------------------
# Datentypen (Kapitel 4.3), alle unveränderlich
# ------------------------------------------------------------------

@dataclass(frozen=True)
class KnxBefehl:
    """Schreibtelegramm; geht immer über das Sendewerk (Rate, Warteschlange, Gültigkeit, AP7.4)."""
    ga: str
    dpt: str
    nutzdaten: object          # DPTBinary/DPTArray aus common.dpt.zu_knx
    quelle: str                # Bezeichnung der Zuordnung bzw. Name des Bausteins


@dataclass(frozen=True)
class MqttStatus:
    """Veröffentlichung auf <basis>/team<n>/<topic_relativ>/status (Topic-Aufbau in AP7.4, S4)."""
    topic_relativ: str
    text: str
    quelle: str


@dataclass(frozen=True)
class Meldung:
    """Diagnose und Protokoll."""
    stufe: str
    text: str
    quelle: str

    def __post_init__(self):
        if self.stufe not in STUFEN:
            raise ValueError(f"Stufe «{self.stufe}» ist ungültig (erlaubt: {', '.join(STUFEN)}).")


_EINTRAGSTYPEN = (KnxBefehl, MqttStatus, Meldung)


@dataclass(frozen=True)
class Ergebnis:
    """Rückgabe jeder Verarbeitung: Tupel aus KnxBefehl, MqttStatus und Meldung in Entstehungsreihenfolge."""
    eintraege: tuple = ()

    def __post_init__(self):
        eintraege = tuple(self.eintraege)
        for e in eintraege:
            if not isinstance(e, _EINTRAGSTYPEN):
                raise TypeError(f"Ergebnis darf nur KnxBefehl, MqttStatus und Meldung enthalten, nicht {type(e).__name__}.")
        object.__setattr__(self, "eintraege", eintraege)

    @property
    def befehle(self):
        return tuple(e for e in self.eintraege if isinstance(e, KnxBefehl))

    @property
    def status(self):
        return tuple(e for e in self.eintraege if isinstance(e, MqttStatus))

    @property
    def meldungen(self):
        return tuple(e for e in self.eintraege if isinstance(e, Meldung))


LEER = Ergebnis()


# ------------------------------------------------------------------
# Engine-Tabelle
# ------------------------------------------------------------------

@dataclass(frozen=True)
class _Eintrag:
    """Unveränderliche Kopie einer aktiven, gültigen Zuordnung."""
    bezeichnung: str
    topic: str
    ga: str                    # normalisiert (mapping.pruefe_gruppenadresse)
    dpt: str
    richtung: str
    uebersetzung: object       # MappingProxyType oder None


class _Baustein:
    """Eine Baustein-Instanz der Tabelle mit eingefrorenen Angaben und eigener Sperre."""

    __slots__ = ("instanz", "name", "topics", "beobachtete_ga", "sperre")

    def __init__(self, instanz, name, topics_, beobachtete_ga):
        self.instanz = instanz
        self.name = name
        self.topics = topics_
        self.beobachtete_ga = beobachtete_ga
        self.sperre = threading.Lock()


def _eingefroren(tabelle):
    return MappingProxyType(dict(tabelle)) if tabelle else None


class EngineTabelle:
    """
    Unveränderliche Nachschlagetabelle einer gültigen Mapping-Konfiguration samt Baustein-Instanzen.

    Aufbau nur über aus_konfiguration(): die Konfiguration wird vollständig validiert (O-7.2-2);
    inaktive Zuordnungen werden nicht übernommen. Spätere Änderungen am Konfigurationsobjekt wirken
    nicht auf die Tabelle. Ist die Konfiguration oder ein Baustein ungültig, entsteht keine Tabelle.
    """

    __slots__ = ("_sendend", "_meldend", "_ga_dpt", "_bausteine", "_baustein_topic", "_baustein_ga")

    def __init__(self, *_, **__):
        raise TypeError("EngineTabelle wird über EngineTabelle.aus_konfiguration(konfig) erzeugt.")

    @classmethod
    def aus_konfiguration(cls, konfig, fabriken=()):
        """
        MappingKonfiguration (+ Fabriken für Funktionsbausteine) → EngineTabelle.

        Jede Fabrik wird mit einer unabhängigen Kopie der Konfiguration aufgerufen und liefert eine neue
        Baustein-Instanz. Löst mapping.ValidierungsFehler mit allen gefundenen Fehlern aus, wenn die
        Konfiguration oder ein Baustein ungültig ist.
        """
        if not isinstance(konfig, mapping.MappingKonfiguration):
            raise TypeError("Erwartet wird eine MappingKonfiguration.")
        mapping.validiere(konfig)
        sendend, meldend, ga_dpt = {}, {}, {}
        for z in konfig.aktive():
            e = _Eintrag(bezeichnung=z.bezeichnung, topic=z.topic,
                         ga=mapping.pruefe_gruppenadresse(z.gruppenadresse), dpt=z.dpt,
                         richtung=z.richtung, uebersetzung=_eingefroren(z.uebersetzung))
            ga_dpt.setdefault(e.ga, e.dpt)                # R-G1: eine GA hat genau einen DPT
            if z.mqtt_zu_knx:
                sendend[e.topic] = e                       # R-T1: höchstens eine je Topic
            if z.knx_zu_mqtt:
                meldend.setdefault(e.ga, []).append(e)     # R-G2: mehrere Topics je GA möglich
        liste, nach_topic, nach_ga = _bausteine_erzeugen(konfig, fabriken, sendend, ga_dpt)
        tabelle = object.__new__(cls)
        for name, wert in (("_sendend", MappingProxyType(sendend)),
                           ("_meldend", MappingProxyType({ga: tuple(es) for ga, es in meldend.items()})),
                           ("_ga_dpt", MappingProxyType(ga_dpt)),
                           ("_bausteine", liste),
                           ("_baustein_topic", MappingProxyType(nach_topic)),
                           ("_baustein_ga", MappingProxyType(nach_ga))):
            object.__setattr__(tabelle, name, wert)
        return tabelle

    def __setattr__(self, name, wert):
        raise AttributeError("EngineTabelle ist unveränderlich.")

    @property
    def sendende_topics(self):
        """Relative Topics der aktiven sendenden Zuordnungen (Grundlage für die Abos nach S1, AP7.4)."""
        return frozenset(self._sendend)

    @property
    def baustein_namen(self):
        """Namen der Baustein-Instanzen dieser Tabelle in Aufrufreihenfolge."""
        return tuple(b.name for b in self._bausteine)

    def sendende(self, topic):
        return self._sendend.get(topic)

    def meldende(self, ga):
        return self._meldend.get(ga, ())


def _bausteine_erzeugen(konfig, fabriken, sendend, ga_dpt):
    """Erzeugt und prüft die Baustein-Instanzen; löst ValidierungsFehler mit allen Fehlern aus."""
    fehler, liste, nach_topic, nach_ga, namen = [], [], {}, {}, set()
    for nr, fabrik in enumerate(fabriken, start=1):
        try:
            instanz = fabrik(mapping.konfiguration_aus_dict(konfig.als_dict()))   # unabhängige Kopie
        except Exception as f:                                                    # noqa: BLE001
            fehler.append(f"Baustein-Fabrik {nr}: Fehler beim Erzeugen – {type(f).__name__}: {f}")
            continue
        form = bausteine_modul.formfehler(instanz)
        if form:
            fehler += form
            continue
        name = instanz.name
        wo = f"Baustein «{name}»"
        if name in namen:
            fehler.append(f"{wo}: Name ist bereits vergeben.")
            continue
        namen.add(name)
        eigene_topics, eigene_ga = [], []
        for t in sorted(instanz.topics):
            try:
                topics.pruefe_relatives_topic(t)
            except topics.TopicFehler as f:
                fehler.append(f"{wo}: {f}")
                continue
            if t not in sendend:
                fehler.append(f"{wo}: Topic «{t}» hat keine aktive sendende Zuordnung.")
            elif t in nach_topic:
                fehler.append(f"{wo}: Topic «{t}» gehört bereits Baustein «{nach_topic[t].name}».")
            else:
                eigene_topics.append(t)
        for ga in sorted(instanz.beobachtete_ga):
            try:
                norm = mapping.pruefe_gruppenadresse(ga)
            except ValueError as f:
                fehler.append(f"{wo}: {f}")
                continue
            if norm not in ga_dpt:
                fehler.append(f"{wo}: beobachtete Gruppenadresse {norm} kommt in keiner aktiven Zuordnung vor.")
            else:
                eigene_ga.append(norm)
        b = _Baustein(instanz, name, frozenset(eigene_topics), frozenset(eigene_ga))
        liste.append(b)
        for t in eigene_topics:
            nach_topic[t] = b
        for ga in eigene_ga:
            nach_ga.setdefault(ga, []).append(b)
    if fehler:
        raise mapping.ValidierungsFehler(fehler)
    return tuple(liste), nach_topic, {ga: tuple(bs) for ga, bs in nach_ga.items()}


# ------------------------------------------------------------------
# Prüfung von Baustein-Ausgaben
# ------------------------------------------------------------------

def _aufrufen(b, methode, *argumente, befehle_erlaubt):
    """Ruft eine Baustein-Methode unter dessen Sperre auf und gibt die geprüften Einträge zurück."""
    try:
        with b.sperre:
            ausgabe = getattr(b.instanz, methode)(*argumente)
    except Exception as f:                                                        # noqa: BLE001
        return [Meldung(FEHLER, f"Baustein «{b.name}»: Fehler in {methode} – {type(f).__name__}: {f}; "
                                f"sein Beitrag wird verworfen.", b.name)]
    return _pruefe_ausgabe(b.name, methode, ausgabe, befehle_erlaubt)


def _pruefe_ausgabe(name, methode, ausgabe, befehle_erlaubt):
    if not isinstance(ausgabe, Ergebnis):
        return [Meldung(FEHLER, f"Baustein «{name}»: {methode} hat kein Ergebnis geliefert "
                                f"({type(ausgabe).__name__}); Ausgabe verworfen.", name)]
    gueltig = []
    for e in ausgabe.eintraege:
        if isinstance(e, KnxBefehl):
            if not befehle_erlaubt:
                gueltig.append(Meldung(FEHLER, f"Baustein «{name}»: KnxBefehl aus {methode} an {e.ga} verworfen "
                                               f"(Rückkopplungsschutz S3).", name))
                continue
            grund = _befehl_fehler(e)
            if grund:
                gueltig.append(Meldung(FEHLER, f"Baustein «{name}»: ungültiger KnxBefehl aus {methode} verworfen – "
                                               f"{grund}.", name))
                continue
            gueltig.append(replace(e, ga=mapping.pruefe_gruppenadresse(e.ga), quelle=name))
        elif isinstance(e, MqttStatus):
            grund = _status_fehler(e)
            if grund:
                gueltig.append(Meldung(FEHLER, f"Baustein «{name}»: ungültiger MqttStatus aus {methode} verworfen – "
                                               f"{grund}.", name))
                continue
            gueltig.append(replace(e, quelle=name))
        elif not isinstance(e.text, str):
            gueltig.append(Meldung(FEHLER, f"Baustein «{name}»: ungültige Meldung aus {methode} verworfen – "
                                           f"Text muss eine Zeichenkette sein.", name))
        else:
            gueltig.append(replace(e, quelle=name))
    return gueltig


def _befehl_fehler(e):
    try:
        mapping.pruefe_gruppenadresse(e.ga)
    except ValueError as f:
        return str(f)
    if e.dpt not in dpt_modul.UNTERSTUETZTE_DPT:
        return f"DPT «{e.dpt}» wird nicht unterstützt"
    try:
        dpt_modul.von_knx(e.dpt, e.nutzdaten)
    except Exception:                                                             # noqa: BLE001
        return f"Nutzdaten {e.nutzdaten!r} passen nicht zu DPT {e.dpt}"
    return None


def _status_fehler(e):
    try:
        topics.pruefe_relatives_topic(e.topic_relativ)
    except topics.TopicFehler as f:
        return str(f)
    if not isinstance(e.text, str):
        return f"Text muss eine Zeichenkette sein (erhalten: {type(e.text).__name__})"
    return None


def _ohne_befehle(eintraege):
    """Letzte Schutzstufe für S3: entfernt jeden KnxBefehl aus einem KNX-Ergebnis und meldet ihn."""
    sauber = []
    for e in eintraege:
        if isinstance(e, KnxBefehl):
            sauber.append(Meldung(FEHLER, f"KnxBefehl an {e.ga} aus einem KNX-Ereignis verworfen "
                                          f"(Rückkopplungsschutz S3).", QUELLE_ENGINE))
        else:
            sauber.append(e)
    return tuple(sauber)


# ------------------------------------------------------------------
# Engine
# ------------------------------------------------------------------

class MappingEngine:
    """
    Verarbeitet Ereignisse mit der aktuellen Engine-Tabelle.

    Thread-Modell: mqtt_zu_knx, knx_zu_mqtt und tick können aus verschiedenen Threads aufgerufen werden.
    Jeder Aufruf liest die Tabelle genau einmal und arbeitet danach nur mit dieser Version und deren
    Baustein-Instanzen; tabelle_ersetzen tauscht die Referenz in einem Schritt aus. Der normale Mapping-Weg
    verwendet keine Sperre; Aufrufe derselben Baustein-Instanz werden über deren Sperre nacheinander
    ausgeführt.
    """

    def __init__(self, tabelle):
        self._tabelle = self._pruefe_tabelle(tabelle)

    @staticmethod
    def _pruefe_tabelle(tabelle):
        if not isinstance(tabelle, EngineTabelle):
            raise TypeError("Erwartet wird eine EngineTabelle.")
        return tabelle

    @property
    def tabelle(self):
        return self._tabelle

    def tabelle_ersetzen(self, neu):
        """Ersetzt die Engine-Tabelle als Ganzes; laufende Aufrufe arbeiten mit ihrer bisherigen Version weiter."""
        self._tabelle = self._pruefe_tabelle(neu)

    # --- MQTT → KNX (Kapitel 5) ---

    def mqtt_zu_knx(self, rel, text, zeit):
        """
        Nachricht auf …/set (relatives Topic rel, Text) → Ergebnis.
        Gehört das Topic einem Baustein, verarbeitet nur dessen bei_mqtt die Nachricht; sonst entsteht aus der
        sendenden Zuordnung genau ein KnxBefehl oder eine Meldung.
        """
        tabelle = self._tabelle
        if isinstance(rel, str):
            b = tabelle._baustein_topic.get(rel)
            if b is not None:
                return Ergebnis(tuple(_aufrufen(b, "bei_mqtt", rel, text, zeit, befehle_erlaubt=True)))
        e = tabelle.sendende(rel) if isinstance(rel, str) else None
        if e is None:
            return Ergebnis((Meldung(FEHLER, f"Topic «{rel}»: keine aktive sendende Zuordnung – Nachricht "
                                             f"verworfen.", QUELLE_ENGINE),))
        try:
            wert = dpt_modul.uebersetze_mqtt_zu_knx(e.dpt, text, e.uebersetzung)
            nutzdaten = dpt_modul.zu_knx(e.dpt, wert)
        except dpt_modul.DptFehler as f:
            return Ergebnis((Meldung(FEHLER, f"{_wo(e)}: Wert {_kurz(text)} abgelehnt – {f}", e.bezeichnung),))
        return Ergebnis((KnxBefehl(ga=e.ga, dpt=e.dpt, nutzdaten=nutzdaten, quelle=e.bezeichnung),))

    # --- KNX → MQTT (Kapitel 6) ---

    def knx_zu_mqtt(self, ga, nutzdaten, zeit):
        """
        Telegramm (GroupValueWrite/-Response) an GA ga → Ergebnis mit MqttStatus und/oder Meldung.
        Zuerst der Standardweg, danach bei_knx der beobachtenden Bausteine. Erzeugt nie einen KnxBefehl (S3).
        GA ohne meldende Zuordnung und ohne beobachtenden Baustein → leeres Ergebnis (O-7.2-3).
        """
        tabelle = self._tabelle
        try:
            ga_norm = mapping.pruefe_gruppenadresse(str(ga))
        except ValueError as f:
            return Ergebnis((Meldung(FEHLER, f"KNX-Telegramm mit ungültiger Gruppenadresse: {f}", QUELLE_ENGINE),))
        eintraege = tabelle.meldende(ga_norm)
        beobachter = tabelle._baustein_ga.get(ga_norm, ())
        if not eintraege and not beobachter:
            return LEER
        dpt_nr = tabelle._ga_dpt[ga_norm]                  # R-G1: eine GA hat genau einen DPT
        try:
            wert = dpt_modul.von_knx(dpt_nr, nutzdaten)
        except Exception as f:                             # noqa: BLE001 – auch xknx-Parserfehler (z. B. falscher Typ)
            grund = f if isinstance(f, dpt_modul.DptFehler) else f"Nutzdaten {nutzdaten!r} passen nicht zu DPT {dpt_nr}"
            ausgabe = [Meldung(FEHLER, f"{_wo(e)}: Telegramm verworfen – {grund}", e.bezeichnung) for e in eintraege]
            ausgabe += [Meldung(FEHLER, f"Baustein «{b.name}»: Telegramm an {ga_norm} nicht weitergegeben – {grund}",
                                b.name) for b in beobachter]
            return Ergebnis(tuple(ausgabe))
        ausgabe = []
        for e in eintraege:
            try:
                text = dpt_modul.uebersetze_knx_zu_mqtt(e.dpt, wert, e.uebersetzung)
            except dpt_modul.DptFehler as f:
                ausgabe.append(Meldung(FEHLER, f"{_wo(e)}: Telegramm verworfen – {f}", e.bezeichnung))
            else:
                ausgabe.append(MqttStatus(topic_relativ=e.topic, text=text, quelle=e.bezeichnung))
        for b in beobachter:
            ausgabe += _aufrufen(b, "bei_knx", ga_norm, wert, zeit, befehle_erlaubt=False)
        return Ergebnis(_ohne_befehle(ausgabe))

    # --- zeitabhängige Verarbeitung (Kapitel 4.3) ---

    def tick(self, zeit):
        """
        Reicht die übergebene Zeit unverändert an alle Bausteine der aktuellen Tabelle weiter (in deren
        Reihenfolge) und gibt die geprüften Ausgaben zusammen zurück. Ohne Bausteine: leeres Ergebnis.

        KnxBefehl aus tick sind nur für zeitbasierte Bausteine ohne beobachtete GA zulässig. Beobachtet ein
        Baustein mindestens eine GA, werden seine KnxBefehl aus tick verworfen und als S3-Fehler gemeldet.
        """
        tabelle = self._tabelle
        ausgabe = []
        for b in tabelle._bausteine:
            # Option B (Entscheid vom 25.11.2026): Ein Baustein mit beobachteten GA darf in tick keinen KnxBefehl
            # liefern, sonst entstünde der indirekte Pfad KNX → gespeicherter Zustand → tick → KNX (S3).
            ausgabe += _aufrufen(b, "tick", zeit, befehle_erlaubt=not b.beobachtete_ga)
        return Ergebnis(tuple(ausgabe)) if ausgabe else LEER


def _wo(e):
    return f"Zuordnung «{e.bezeichnung}» (Topic «{e.topic}», GA {e.ga}, DPT {e.dpt})"


def _kurz(text, laenge=60):
    t = repr(text)
    return t if len(t) <= laenge else t[:laenge - 1] + "…"

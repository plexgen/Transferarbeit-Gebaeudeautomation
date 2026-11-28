"""
Diagnose der Bridge, Etappe AP7.4e-1 (Detailkonzept AP7.0c, Kapitel 4.1, 7.5.3; E-7.4-10a, E-7.4-14; P6, P7, P10).

Bausteine:
- Protokoll-Ringpuffer (1000 Einträge, D1): älteste Einträge fallen heraus, Verluste werden gezählt.
- Zusammenfassung von Massenmeldungen (D2, P6): je Meldungsgruppe (Quelle + Gruppe) erscheint die erste Meldung
  einzeln; weitere Meldungen derselben Gruppe werden gezählt und höchstens einmal pro Sekunde als
  Zusammenfassung ausgegeben. Gruppen verschiedener Quellen sind getrennt. Bereits zusammengefasste Meldungen
  (z. B. des Sendewerks) werden mit zusammenfassen=False unverändert übernommen.
- Telegrammmonitor (500 Einträge, D4): KnxEreignis aus AP7.4c. Ausgehende Telegramme bilden je Sendenummer genau
  einen Eintrag (Sendeversuch, später ergänzt um «gesendet» oder «sendefehler»); eingehende Telegramme
  («empfangen», «echo», «ignoriert») sind als «eingehend» gekennzeichnet. Doppelte oder nicht zuordenbare
  Ergebnisse erzeugen keinen Eintrag, sie werden gezählt.
- Thread-sicheres Abbild (D3, P10): unveränderliche Kopie aller Daten, aus jedem Thread abrufbar.
- Schutz lokaler Pfade (D5): Texte werden vor der Aufnahme bereinigt (siehe pfade_entfernen).

Thread-Regeln: Eine einzige Sperre schützt den Zustand und wird nur für Zustandsänderung und Kopieren gehalten.
Uhr, Pfadbereinigung und der optionale Ausgabe-Rückruf (z. B. Logging) laufen ausserhalb der Sperre. Kein eigener
Thread, keine Schleife, keine Datei- oder Netzzugriffe. Die Diagnose startet oder stoppt keine Komponente.

Zeit: Die Uhr ist einspeisbar (Standard time.monotonic). Fällige Zusammenfassungen werden bei jedem neuen Eintrag
und mit fortschreiben() ausgegeben; der Vermittler ruft fortschreiben() regelmässig auf (AP7.4e-2/3).

Ereignisformate: KnxEreignis, Meldung und MqttZustand werden nur über ihre vorhandenen Attribute gelesen; die
Diagnose importiert weder xknx noch Paho (auch nicht mittelbar über engine oder die Kanäle).
"""

import re
import threading
import time
from collections import OrderedDict, deque
from dataclasses import dataclass, replace
from types import MappingProxyType

PROTOKOLL_MAX = 1000                  # P7
MONITOR_MAX = 500                     # P7
ZUSAMMENFASSUNG_S = 1                 # höchstens eine Zusammenfassung je Gruppe und Sekunde

# Stufen wie engine.HINWEIS / engine.FEHLER (hier ohne Import, damit kein xknx geladen wird)
HINWEIS = "hinweis"
FEHLER = "fehler"
STUFEN = (HINWEIS, FEHLER)

# Arten der KnxEreignis aus AP7.4c (knx_kanal)
SENDEVERSUCH = "sendeversuch"
GESENDET = "gesendet"
SENDEFEHLER = "sendefehler"
EMPFANGEN = "empfangen"
ECHO = "echo"
IGNORIERT = "ignoriert"
VERBINDUNG = "verbindung"
VERSUCH_FEHLGESCHLAGEN = "verbindungsversuch_fehlgeschlagen"
EINGEHENDE_ARTEN = (EMPFANGEN, ECHO, IGNORIERT)
ERGEBNIS_ARTEN = (GESENDET, SENDEFEHLER)
EINGEHEND = "eingehend"
AUSGEHEND = "ausgehend"

QUELLE_KNX = "KNX"
QUELLE_MQTT = "MQTT"

ZAEHLER = ("protokoll_eintraege", "protokoll_verloren", "meldungen_zusammengefasst", "zusammenfassungen",
           "monitor_eintraege", "monitor_verloren", "monitor_doppelt", "monitor_unzugeordnet",
           "monitor_unbekannte_art")


# ------------------------------------------------------------------
# Datenstrukturen (unveränderlich)
# ------------------------------------------------------------------

@dataclass(frozen=True)
class Protokolleintrag:
    nr: int                           # laufende Nummer (zeitliche Reihenfolge)
    zeit: float
    stufe: str
    quelle: str
    text: str
    kontext: str = ""                 # z. B. Topic oder GA
    gruppe: str = ""
    zusammenfassung: bool = False
    anzahl: int = 1                   # Anzahl der vertretenen Meldungen (Zusammenfassung: n)


@dataclass(frozen=True)
class MonitorEintrag:
    nr: int                           # laufende Monitornummer
    zeit: float
    richtung: str                     # «eingehend» / «ausgehend»
    art: str                          # empfangen/echo/ignoriert bzw. sendeversuch/gesendet/sendefehler
    ga: str | None
    dienst: str | None
    nutzdaten: str | None             # Textdarstellung (unveränderlich)
    quelle: str | None                # physikalische Adresse (eingehend)
    bezeichnung: str | None = None    # Quelle des KnxBefehl (ausgehend)
    sendenr: int | None = None
    ergebnis: str | None = None       # None (offen), «gesendet» oder «sendefehler»
    ergebnis_zeit: float | None = None
    text: str = ""


@dataclass(frozen=True)
class DiagnoseAbbild:
    zeit: float
    protokoll: tuple                  # Protokolleintrag, älteste zuerst
    monitor: tuple                    # MonitorEintrag, älteste zuerst
    zaehler: MappingProxyType
    komponenten: MappingProxyType     # Name → schreibgeschützte Zähler/Werte der Komponenten
    verbindungen: MappingProxyType    # «KNX»/«MQTT» → bool


# ------------------------------------------------------------------
# Pfadbereinigung (D5)
# ------------------------------------------------------------------

_ZEICHEN = r"[^\s'\"«»()<>]"
_LAUFWERK = re.compile(rf"(?<![\w])[A-Za-z]:[\\/]+{_ZEICHEN}*")
_NETZ = re.compile(rf"(?<![\w:/\\])(?:\\\\|//)[^\s'\"«»()<>\\/]+[\\/]{_ZEICHEN}*")
_POSIX = re.compile(rf"(?<![\w.…/\\:\-])/(?:[^\s'\"«»()<>/]+/)+[^\s'\"«»()<>/]*")
_SCHLUSSZEICHEN = ".,;:!?"

# Absolute POSIX-Pfade mit nur EINER Komponente sind von Topic-Endungen wie «/set» oder «/status» nicht zu
# unterscheiden. Erkannt werden sie deshalb nur, wenn die Komponente ein übliches Wurzelverzeichnis ist
# (Filesystem Hierarchy Standard, dazu macOS); «/set», «/status» und andere Wörter bleiben unverändert.
POSIX_WURZELN = ("bin", "boot", "dev", "etc", "home", "lib", "lib32", "lib64", "libx32", "media", "mnt", "opt",
                 "proc", "root", "run", "sbin", "srv", "sys", "tmp", "usr", "var",
                 "Applications", "Library", "System", "Users", "Volumes", "private", "cores")
_POSIX_WURZEL = re.compile(r"(?<![\w.…/\\:\-])/(?:" + "|".join(POSIX_WURZELN) + r")(?![\w\-/]|\.\w)")


def _ersetzen(treffer):
    pfad = treffer.group(0)
    rest = ""
    while pfad and pfad[-1] in _SCHLUSSZEICHEN:            # Satzzeichen gehören nicht zum Pfad
        pfad, rest = pfad[:-1], pfad[-1] + rest
    trenner = "\\" if "\\" in pfad else "/"
    name = re.split(r"[\\/]+", pfad.rstrip("\\/"))[-1] if pfad.rstrip("\\/") else ""
    if not name or name.endswith(":"):
        return "…" + rest
    return f"…{trenner}{name}{rest}"


def _ersetzen_posix(treffer):
    pfad = treffer.group(0)
    rest = ""
    while pfad and pfad[-1] in _SCHLUSSZEICHEN:            # Satzzeichen gehören nicht zum Pfad
        pfad, rest = pfad[:-1], pfad[-1] + rest
    teile = [t for t in pfad.split("/") if t]
    if len(teile) <= 1:                                    # nur ein Wurzelverzeichnis: nichts offenlegen
        return "…" + rest
    return f"…/{teile[-1]}{rest}"


def pfade_entfernen(text, bekannte=()):
    """
    Entfernt lokale Pfade aus einem Text, ohne ihn unverständlich zu machen:
    - bekannte Pfade (z. B. Teamordner) werden in allen Schreibweisen durch «…» ersetzt;
    - verbleibende absolute Pfade (Laufwerk «C:\\…», Netzwerkfreigabe «\\\\server\\…», POSIX «/a/b») werden auf
      «…\\<Dateiname>» bzw. «…/<Dateiname>» gekürzt; der Ordner wird nie offengelegt;
    - POSIX-Pfade mit nur einer Komponente («/tmp», «/etc») werden zu «…», sofern die Komponente ein übliches
      Wurzelverzeichnis ist (POSIX_WURZELN); sonst wären sie von Topic-Endungen wie «/set» nicht zu unterscheiden.
    Relative Angaben wie Topics («Halle/Licht/set») oder Gruppenadressen («1/0/1») bleiben unverändert; bereits
    bereinigte Texte bleiben gleich (idempotent). Gleiches Muster wie aktive_konfig.ohne_pfad, aber mit Dateinamen
    und zusätzlich für POSIX-Pfade.
    """
    text = str(text)
    for pfad in bekannte:
        if not pfad:
            continue
        p = str(pfad).rstrip("\\/")
        if len(p) <= 3:                                    # nie nur «C:\» oder «/» ersetzen
            continue
        for schreibweise in sorted({p, p.replace("\\", "\\\\"), p.replace("\\", "/")}, key=len, reverse=True):
            text = text.replace(schreibweise, "…")
    text = _NETZ.sub(_ersetzen, text)
    text = _LAUFWERK.sub(_ersetzen, text)
    text = _POSIX.sub(_ersetzen_posix, text)
    return _POSIX_WURZEL.sub(_ersetzen_posix, text)


def _nutzdaten_text(nutzdaten):
    """DPTBinary/DPTArray (xknx) → kurzer, unveränderlicher Text, ohne xknx zu importieren."""
    if nutzdaten is None:
        return None
    wert = getattr(nutzdaten, "value", nutzdaten)
    if isinstance(wert, bool):
        return str(int(wert))
    if isinstance(wert, int):
        return str(wert)
    if isinstance(wert, (tuple, list, bytes, bytearray)):
        return "0x" + "".join(f"{int(b) & 0xFF:02X}" for b in wert)
    return str(wert)


# ------------------------------------------------------------------
# Diagnose
# ------------------------------------------------------------------

class _Gruppe:
    """Offene Meldungsgruppe: start = Beginn des Zusammenfassungsfensters, zuletzt = letzte tatsächliche Meldung."""
    __slots__ = ("start", "zuletzt", "anzahl", "letzter", "stufe", "kontext")

    def __init__(self, start):
        self.start = self.zuletzt = start
        self.anzahl, self.letzter, self.stufe, self.kontext = 0, "", HINWEIS, ""


class Diagnose:
    """
    Protokoll, Telegrammmonitor, Zähler und Abbild der Bridge.

    ausgabe: optionaler Rückruf für jeden neu aufgenommenen Protokolleintrag (z. B. Logging); er läuft ausserhalb
    der Sperre im Thread des Aufrufers. bekannte_pfade: Pfade, die in Texten immer durch «…» ersetzt werden.
    """

    def __init__(self, *, uhr=time.monotonic, ausgabe=None, bekannte_pfade=(), protokoll_max=PROTOKOLL_MAX,
                 monitor_max=MONITOR_MAX):
        if not callable(uhr):
            raise TypeError("uhr muss aufrufbar sein.")
        for name, wert in (("protokoll_max", protokoll_max), ("monitor_max", monitor_max)):
            if isinstance(wert, bool) or not isinstance(wert, int) or wert < 1:
                raise ValueError(f"{name} muss eine ganze Zahl ≥ 1 sein.")
        self._uhr = uhr
        self._ausgabe = ausgabe
        self._bekannte = tuple(str(p) for p in bekannte_pfade if p)
        self._sperre = threading.Lock()
        self._protokoll = deque(maxlen=protokoll_max)
        self._monitor = OrderedDict()                     # Monitornummer → MonitorEintrag
        self._monitor_max = monitor_max
        self._sendenr = {}                                # Sendenummer → Monitornummer
        self._gruppen = {}                                # (Quelle, Gruppe) → _Gruppe
        self._zaehler = dict.fromkeys(ZAEHLER, 0)
        self._komponenten = {}
        self._verbindungen = {}
        self._nr_protokoll = 0
        self._nr_monitor = 0

    # --- Protokoll ---

    def eintragen(self, stufe, quelle, text, *, gruppe=None, kontext="", zusammenfassen=True):
        """
        Nimmt eine Meldung auf. gruppe: Schlüssel der Meldungsgruppe innerhalb der Quelle (Standard: der Text);
        zusammenfassen=False übernimmt die Meldung immer einzeln (bereits zusammengefasste Quellen).
        Gibt den Protokolleintrag zurück oder None, wenn die Meldung in eine Zusammenfassung einging.
        """
        if stufe not in STUFEN:
            raise ValueError(f"Stufe «{stufe}» ist ungültig (erlaubt: {', '.join(STUFEN)}).")
        jetzt = self._uhr()
        quelle = pfade_entfernen(quelle, self._bekannte)
        text = pfade_entfernen(text, self._bekannte)
        kontext = pfade_entfernen(kontext, self._bekannte) if kontext else ""
        gruppe = pfade_entfernen(gruppe, self._bekannte) if gruppe is not None else text
        with self._sperre:
            neu = self._faellige_zusammenfassungen(jetzt)
            eintrag = None
            g = self._gruppen.get((quelle, gruppe)) if zusammenfassen else None
            if g is not None:
                g.zuletzt = jetzt
                g.anzahl += 1
                g.letzter, g.stufe, g.kontext = text, (FEHLER if FEHLER in (g.stufe, stufe) else stufe), kontext
                self._zaehler["meldungen_zusammengefasst"] += 1
            else:
                if zusammenfassen:
                    self._gruppen[(quelle, gruppe)] = _Gruppe(jetzt)
                eintrag = self._aufnehmen(jetzt, stufe, quelle, text, kontext, gruppe if zusammenfassen else "")
                neu.append(eintrag)
        self._ausgeben(neu)
        return eintrag

    def meldung(self, m, *, gruppe=None, kontext="", zusammenfassen=True):
        """engine.Meldung (oder gleich aufgebautes Objekt mit stufe, text, quelle) aufnehmen."""
        return self.eintragen(m.stufe, m.quelle, m.text, gruppe=gruppe, kontext=kontext, zusammenfassen=zusammenfassen)

    def fortschreiben(self):
        """Gibt fällige Zusammenfassungen aus (regelmässig aufrufen); Rückgabe: neue Einträge."""
        jetzt = self._uhr()
        with self._sperre:
            neu = self._faellige_zusammenfassungen(jetzt)
        self._ausgeben(neu)
        return tuple(neu)

    def abschliessen(self):
        """
        Gibt alle offenen Zusammenfassungen sofort aus, ohne den Sekundenabstand abzuwarten (nur beim Beenden,
        wie Sendewerk.meldungen_abschliessen); danach beginnt jede Gruppe wieder mit einer Einzelmeldung.
        """
        jetzt = self._uhr()
        with self._sperre:
            neu = self._faellige_zusammenfassungen(jetzt, alle=True)
            self._gruppen.clear()
        self._ausgeben(neu)
        return tuple(neu)

    # --- Komponenten und Verbindungen ---

    def komponente(self, name, werte):
        """Zähler bzw. Werte einer Komponente (z. B. Sendewerk.zaehler) als schreibgeschützte Kopie übernehmen."""
        kopie = {}
        for k, v in dict(werte).items():
            if not isinstance(k, str) or not (v is None or isinstance(v, (bool, int, float, str))):
                raise TypeError(f"Komponente «{name}»: nur Texte als Schlüssel und einfache Werte erlaubt ({k!r}).")
            kopie[k] = v
        with self._sperre:
            self._komponenten[str(name)] = MappingProxyType(kopie)

    def verbindung(self, name, verbunden):
        with self._sperre:
            self._verbindungen[str(name)] = bool(verbunden)

    # --- Ereignisse der Kanäle ---

    def knx_ereignis(self, e):
        """KnxEreignis (AP7.4c): Telegramme in den Monitor, Verbindungszustände ins Protokoll."""
        art = getattr(e, "art", None)
        if art == VERBINDUNG:
            self.verbindung(QUELLE_KNX, bool(e.verbunden))
            return self.eintragen(HINWEIS if e.verbunden else FEHLER, QUELLE_KNX, e.text or art, zusammenfassen=False)
        if art == VERSUCH_FEHLGESCHLAGEN:
            return self.eintragen(FEHLER, QUELLE_KNX, e.text or art, gruppe=VERSUCH_FEHLGESCHLAGEN)
        if art in EINGEHENDE_ARTEN or art == SENDEVERSUCH:
            return self._monitor_neu(e)
        if art in ERGEBNIS_ARTEN:
            return self._monitor_ergebnis(e)
        with self._sperre:
            self._zaehler["monitor_unbekannte_art"] += 1
        return None

    def mqtt_zustand(self, z):
        """MqttZustand (AP7.4c) ins Protokoll; Verbindungsstand ins Abbild."""
        self.verbindung(QUELLE_MQTT, z.verbunden)
        stufe = HINWEIS if z.verbunden else FEHLER
        gruppe = "verbindungsversuch" if "Verbindungsversuch" in z.text else None
        return self.eintragen(stufe, QUELLE_MQTT, z.text, gruppe=gruppe, zusammenfassen=gruppe is not None)

    # --- Abbild ---

    def abbild(self):
        """Unveränderliche Kopie (aus jedem Thread); die Sperre wird nur für das Kopieren gehalten."""
        jetzt = self._uhr()
        with self._sperre:
            protokoll = tuple(self._protokoll)
            monitor = tuple(self._monitor.values())
            zaehler = dict(self._zaehler)
            komponenten = dict(self._komponenten)
            verbindungen = dict(self._verbindungen)
        return DiagnoseAbbild(zeit=jetzt, protokoll=protokoll, monitor=monitor, zaehler=MappingProxyType(zaehler),
                              komponenten=MappingProxyType(komponenten), verbindungen=MappingProxyType(verbindungen))

    # --- intern (Sperre gehalten) ---

    def _aufnehmen(self, jetzt, stufe, quelle, text, kontext, gruppe, zusammenfassung=False, anzahl=1):
        if len(self._protokoll) == self._protokoll.maxlen:
            self._zaehler["protokoll_verloren"] += 1
        self._nr_protokoll += 1
        eintrag = Protokolleintrag(nr=self._nr_protokoll, zeit=jetzt, stufe=stufe, quelle=quelle, text=text,
                                   kontext=kontext, gruppe=gruppe, zusammenfassung=zusammenfassung, anzahl=anzahl)
        self._protokoll.append(eintrag)
        self._zaehler["protokoll_eintraege"] += 1
        return eintrag

    def _faellige_zusammenfassungen(self, jetzt, alle=False):
        neu = []
        for schluessel, g in list(self._gruppen.items()):
            ruhig = jetzt - g.zuletzt >= ZUSAMMENFASSUNG_S      # Ruhe seit der letzten tatsächlichen Meldung
            faellig = jetzt - g.start >= ZUSAMMENFASSUNG_S      # Fenster der Zusammenfassung abgelaufen
            if g.anzahl and (alle or ruhig or faellig):
                quelle, gruppe = schluessel
                text = (f"{g.anzahl} weitere Meldung{'en' if g.anzahl != 1 else ''} dieser Art in der letzten "
                        f"Sekunde zusammengefasst; zuletzt: {g.letzter}")
                neu.append(self._aufnehmen(jetzt, g.stufe, quelle, text, g.kontext, gruppe, True, g.anzahl))
                self._zaehler["zusammenfassungen"] += 1
                g.start, g.anzahl, g.stufe = jetzt, 0, HINWEIS
            if alle or ruhig:
                del self._gruppen[schluessel]               # ruhige Gruppe: nächste Meldung wieder einzeln
        return neu

    def _monitor_neu(self, e):
        jetzt = self._uhr()
        ausgehend = e.art == SENDEVERSUCH
        befehl = getattr(e, "befehl", None)
        eintrag_text = pfade_entfernen(getattr(e, "text", "") or "", self._bekannte)
        with self._sperre:
            if ausgehend:
                if e.nr is None or e.nr in self._sendenr:
                    self._zaehler["monitor_doppelt" if e.nr is not None else "monitor_unzugeordnet"] += 1
                    return None
            if len(self._monitor) >= self._monitor_max:
                alt_nr, alt = self._monitor.popitem(last=False)
                if alt.sendenr is not None:
                    self._sendenr.pop(alt.sendenr, None)
                self._zaehler["monitor_verloren"] += 1
            self._nr_monitor += 1
            eintrag = MonitorEintrag(
                nr=self._nr_monitor, zeit=e.zeit if getattr(e, "zeit", None) is not None else jetzt,
                richtung=AUSGEHEND if ausgehend else EINGEHEND, art=e.art, ga=e.ga, dienst=e.dienst,
                nutzdaten=_nutzdaten_text(e.nutzdaten), quelle=None if ausgehend else e.quelle,
                bezeichnung=getattr(befehl, "quelle", None) if ausgehend else None,
                sendenr=e.nr if ausgehend else None, text=eintrag_text)
            self._monitor[eintrag.nr] = eintrag
            if ausgehend:
                self._sendenr[e.nr] = eintrag.nr
            self._zaehler["monitor_eintraege"] += 1
            return eintrag

    def _monitor_ergebnis(self, e):
        text = pfade_entfernen(getattr(e, "text", "") or "", self._bekannte)
        with self._sperre:
            monitor_nr = self._sendenr.get(e.nr)
            alt = self._monitor.get(monitor_nr) if monitor_nr is not None else None
            if alt is None:
                self._zaehler["monitor_unzugeordnet"] += 1
                return None
            if alt.ergebnis is not None:
                self._zaehler["monitor_doppelt"] += 1
                return None
            neu = replace(alt, art=e.art, ergebnis=e.art, ergebnis_zeit=e.zeit, text=text)
            self._monitor[monitor_nr] = neu                   # gleicher Platz, gleiche Reihenfolge
            return neu

    def _ausgeben(self, eintraege):
        if self._ausgabe is None:
            return
        for eintrag in eintraege:
            self._ausgabe(eintrag)

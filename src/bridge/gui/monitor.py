"""
KNX-Monitor der Oberfläche (AP7.5e). Nur lesend: Datenquelle ist ausschliesslich DiagnoseAbbild.monitor aus
Vermittler.abbild() (Ringpuffer der Diagnose, höchstens 500 Einträge) sowie für die Bezeichnungen die Kopie der aktiven
Konfiguration aus Vermittler.aktive_konfiguration(). Keine Engine, kein Sendewerk, keine Kanäle, keine Threads, keine
dekodierten Werte (Nutzdaten erscheinen roh, wie die Diagnose sie speichert).

AP7.5e1 – reine Aufbereitung ohne Tk (testbar):
- ga_bezeichnungen(): Gruppenadresse → Bezeichnungen der Zuordnungen (Dateireihenfolge, inaktive gekennzeichnet).
- zeile(): Tabellenzeile eines MonitorEintrag.
- abgleichen(): Abgleich anhand der eindeutigen Nummer nr: neue, geänderte (z. B. nachträglich ergänztes Ergebnis
  eines ausgehenden Telegramms) und entfernte (aus dem Ringpuffer gefallene) Einträge.
- verloren(): Verlustzähler der Diagnose (monitor_verloren).

AP7.5e2 – Monitoransicht (Tk, nur Hauptthread, aus dem 500-ms-Takt des Hauptfensters):
- Treeview, neueste Einträge oben, höchstens 500 Zeilen; Zeilen-ID = Monitornummer nr.
- Je Takt nur der Abgleich: neue Zeilen einfügen, geänderte gezielt nachführen, entfernte löschen; kein Neuaufbau.
  Ändern sich die Bezeichnungen (andere aktive Konfiguration), werden nur die Quellenspalten nachgeführt.
- Automatischer Bildlauf nach oben nur ohne Auswahl; mit Auswahl bleibt der sichtbare Ausschnitt stehen.
- «Anhalten»: die Anzeige bleibt stehen (die Diagnose läuft unverändert weiter); «Fortsetzen» holt per Abgleich nach.
- «Ansicht leeren»: blendet alle bisherigen Einträge aus (Grenze = höchste bekannte nr); die Diagnose bleibt
  unverändert.
"""

from dataclasses import dataclass
from tkinter import font as tkfont
from tkinter import ttk

from common import mapping

from ..diagnose import AUSGEHEND, ECHO, EINGEHEND, EMPFANGEN, GESENDET, IGNORIERT, SENDEFEHLER
from ..vermittler import STAND_INKONSISTENT

MAX_ZEILEN = 500                      # wie diagnose.MONITOR_MAX

SPALTEN = ("zeit", "richtung", "art", "ga", "dienst", "nutzdaten", "quelle")
UEBERSCHRIFTEN = {"zeit": "Zeit", "richtung": "Richtung", "art": "Art / Ergebnis", "ga": "GA", "dienst": "Dienst",
                  "nutzdaten": "Nutzdaten (roh)", "quelle": "Quelle / Bezeichnung"}
RICHTUNG_TEXT = {EINGEHEND: "← eingehend", AUSGEHEND: "→ ausgehend"}
ART_TEXT = {EMPFANGEN: "empfangen", ECHO: "Echo (eigene Adresse)", IGNORIERT: "ignoriert",
            GESENDET: "gesendet", SENDEFEHLER: "Sendefehler"}
TEXT_OFFEN = "Sendeversuch – Ergebnis offen"
LEER = "–"

# Tags der Zeilen (Darstellung in der Ansicht)
TAG_EINGEHEND, TAG_AUSGEHEND, TAG_FEHLER, TAG_NEBEN = "eingehend", "ausgehend", "fehler", "neben"


# ------------------------------------------------------------------
# Reine Aufbereitung (ohne Tk)
# ------------------------------------------------------------------

def ga_bezeichnungen(konfiguration):
    """
    MappingKonfiguration (Kopie) → {normalisierte GA: «Bezeichnung1, Bezeichnung2 (inaktiv)»} in Dateireihenfolge.
    Ungültige Gruppenadressen werden übergangen (die laufende Konfiguration ist geprüft; reine Vorsicht).
    """
    if konfiguration is None:
        return {}
    namen = {}
    for z in getattr(konfiguration, "zuordnungen", ()) or ():
        try:
            ga = mapping.pruefe_gruppenadresse(z.gruppenadresse)
        except (ValueError, TypeError):
            continue
        namen.setdefault(ga, []).append(f"{z.bezeichnung}{'' if z.aktiv else ' (inaktiv)'}")
    return {ga: ", ".join(liste) for ga, liste in namen.items()}


def bezeichnungen_aus(konfigurations_abbild):
    """KonfigurationsAbbild → GA-Bezeichnungen; bei unbekannter oder inkonsistenter Konfiguration keine (leer)."""
    if konfigurations_abbild is None or not getattr(konfigurations_abbild, "bekannt", False) \
            or getattr(konfigurations_abbild, "stand", None) == STAND_INKONSISTENT:
        return {}
    return ga_bezeichnungen(getattr(konfigurations_abbild, "konfiguration", None))


def art_text(e):
    if e.richtung == AUSGEHEND:
        return ART_TEXT.get(e.ergebnis, e.ergebnis) if e.ergebnis else TEXT_OFFEN
    return ART_TEXT.get(e.art, e.art or LEER)


def quelle_text(e, bezeichnungen):
    """Eingehend: physikalische Adresse · Bezeichnung(en) der GA; ausgehend: Bezeichnung der sendenden Zuordnung."""
    if e.richtung == AUSGEHEND:
        return e.bezeichnung or LEER
    bez = bezeichnungen.get(e.ga) if e.ga else None
    quelle = e.quelle or LEER
    return f"{quelle} · {bez}" if bez else quelle


def tag(e):
    if e.richtung == AUSGEHEND:
        return TAG_FEHLER if e.ergebnis == SENDEFEHLER else TAG_AUSGEHEND
    return TAG_NEBEN if e.art in (ECHO, IGNORIERT) else TAG_EINGEHEND


def zeile(e, zeit_text, bezeichnungen):
    """MonitorEintrag → Werte der Tabellenspalten (SPALTEN). zeit_text: monotone Zeit → Text (Zeitumrechnung)."""
    return (zeit_text(e.zeit), RICHTUNG_TEXT.get(e.richtung, e.richtung or LEER), art_text(e), e.ga or LEER,
            e.dienst or LEER, e.nutzdaten if e.nutzdaten not in (None, "") else LEER, quelle_text(e, bezeichnungen))


@dataclass(frozen=True)
class Abgleich:
    """Ergebnis von abgleichen(): neue Einträge (aufsteigend nach nr), geänderte Einträge, entfernte Nummern."""
    neu: tuple = ()
    geaendert: tuple = ()
    entfernt: tuple = ()

    @property
    def leer(self):
        return not (self.neu or self.geaendert or self.entfernt)


def abgleichen(angezeigt, eintraege, ab_nr=0, hoechstens=MAX_ZEILEN):
    """
    angezeigt: {nr: Eintrag} der bisher angezeigten Zeilen; eintraege: aktuelle Einträge (z. B. abbild.monitor,
    älteste zuerst). Berücksichtigt nur Einträge mit nr > ab_nr («Ansicht leeren») und höchstens die neuesten
    «hoechstens». Geändert heisst: gleiche nr, anderer Inhalt (unveränderliche Datenklassen, Vergleich feldweise).
    """
    aktuell = {}
    for e in eintraege or ():
        nr = getattr(e, "nr", None)
        if isinstance(nr, int) and nr > ab_nr:
            aktuell[nr] = e
    if len(aktuell) > hoechstens:
        behalten = sorted(aktuell)[-hoechstens:]
        aktuell = {nr: aktuell[nr] for nr in behalten}
    neu = tuple(aktuell[nr] for nr in sorted(aktuell) if nr not in angezeigt)
    geaendert = tuple(aktuell[nr] for nr in sorted(aktuell) if nr in angezeigt and angezeigt[nr] != aktuell[nr])
    entfernt = tuple(sorted(nr for nr in angezeigt if nr not in aktuell))
    return Abgleich(neu, geaendert, entfernt)


def verloren(abbild):
    """Anzahl Monitoreinträge, die aus dem Ringpuffer der Diagnose gefallen sind (seit Start der Bridge)."""
    zaehler = getattr(abbild, "zaehler", None) or {}
    wert = zaehler.get("monitor_verloren", 0) if hasattr(zaehler, "get") else 0
    return wert if isinstance(wert, int) else 0


def hoechste_nr(eintraege):
    nummern = [e.nr for e in eintraege or () if isinstance(getattr(e, "nr", None), int)]
    return max(nummern) if nummern else 0


# ------------------------------------------------------------------
# Tk-Ansicht (nur Hauptthread)
# ------------------------------------------------------------------

class Monitoransicht:
    """Reiter «KNX-Monitor». zeit_text: monotone Diagnosezeit → Text (status.Zeitumrechnung.text)."""

    BREITE_ZEICHEN = {"zeit": 9, "richtung": 12, "art": 22, "ga": 9, "dienst": 9, "nutzdaten": 14, "quelle": 34}
    FARBE = {TAG_EINGEHEND: "#000000", TAG_AUSGEHEND: "#1d4f91", TAG_FEHLER: "#b00020", TAG_NEBEN: "#8a8a8a"}

    def __init__(self, eltern, zeit_text):
        self._zeit_text = zeit_text
        self._angezeigt = {}                  # nr → MonitorEintrag der sichtbaren Zeilen
        self._bezeichnungen = {}
        self._ab_nr = 0                       # «Ansicht leeren»: nur Einträge mit nr > _ab_nr
        self._hoechste = 0                    # höchste bisher gesehene nr
        self._verloren = 0
        self._daten = False                   # mindestens ein Abbild erhalten
        self.angehalten = False
        self.aktualisierungen = 0             # Takte mit Änderungen an der Tabelle (für Tests)

        self.rahmen = ttk.Frame(eltern, padding=8)
        self.rahmen.columnconfigure(0, weight=1)
        self.rahmen.rowconfigure(1, weight=1)
        leiste = ttk.Frame(self.rahmen)
        leiste.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        leiste.columnconfigure(2, weight=1)
        self.knopf_pause = ttk.Button(leiste, text="Anhalten", command=self.pause_umschalten)
        self.knopf_pause.grid(row=0, column=0, sticky="w")
        self.knopf_leeren = ttk.Button(leiste, text="Ansicht leeren", command=self.leeren)
        self.knopf_leeren.grid(row=0, column=1, sticky="w", padx=(6, 0))
        self.info = ttk.Label(leiste, text="", foreground="#555555")
        self.info.grid(row=0, column=2, sticky="w", padx=(10, 0))

        zeichen = tkfont.nametofont("TkDefaultFont").measure("0")
        self.tabelle = ttk.Treeview(self.rahmen, columns=SPALTEN, show="headings", selectmode="browse", height=15)
        for spalte in SPALTEN:
            self.tabelle.heading(spalte, text=UEBERSCHRIFTEN[spalte], anchor="w")
            self.tabelle.column(spalte, width=self.BREITE_ZEICHEN[spalte] * zeichen + 12, minwidth=3 * zeichen,
                                stretch=spalte == "quelle", anchor="w")
        for name, farbe in self.FARBE.items():
            self.tabelle.tag_configure(name, foreground=farbe)
        senkrecht = ttk.Scrollbar(self.rahmen, orient="vertical", command=self.tabelle.yview)
        waagrecht = ttk.Scrollbar(self.rahmen, orient="horizontal", command=self.tabelle.xview)
        self.tabelle.configure(yscrollcommand=senkrecht.set, xscrollcommand=waagrecht.set)
        self.tabelle.grid(row=1, column=0, sticky="nsew")
        senkrecht.grid(row=1, column=1, sticky="ns")
        waagrecht.grid(row=2, column=0, sticky="ew")
        self._info_setzen()

    # --- Aktualisierung ---

    def aktualisieren(self, abbild, konfiguration=False):
        """
        Aus dem Takt (Hauptthread). abbild: DiagnoseAbbild oder None; konfiguration: KonfigurationsAbbild, None
        (nicht angebunden) oder False (in diesem Takt nicht gelesen → Bezeichnungen unverändert).
        """
        if konfiguration is not False:
            neu = bezeichnungen_aus(konfiguration)
            if neu != self._bezeichnungen:
                self._bezeichnungen = neu
                if not self.angehalten:
                    self._quellen_nachfuehren()
        if abbild is None:
            self._info_setzen()
            return
        self._daten = True
        monitor = getattr(abbild, "monitor", ()) or ()
        self._hoechste = max(self._hoechste, hoechste_nr(monitor))
        self._verloren = verloren(abbild)
        if not self.angehalten:
            a = abgleichen(self._angezeigt, monitor, self._ab_nr)
            if not a.leer:
                self._anwenden(a)
        self._info_setzen()

    def _anwenden(self, a):
        self.aktualisierungen += 1
        auswahl = self.tabelle.selection()
        vorher_oben, vorher_anzahl = self.tabelle.yview()[0], len(self._angezeigt)
        for nr in a.entfernt:
            if self.tabelle.exists(str(nr)):
                self.tabelle.delete(str(nr))
            self._angezeigt.pop(nr, None)
        for e in a.geaendert:
            self.tabelle.item(str(e.nr), values=zeile(e, self._zeit_text, self._bezeichnungen), tags=(tag(e),))
            self._angezeigt[e.nr] = e
        for e in a.neu:                                                   # aufsteigend: jeweils oben einfügen
            self.tabelle.insert("", 0, iid=str(e.nr), values=zeile(e, self._zeit_text, self._bezeichnungen),
                                tags=(tag(e),))
            self._angezeigt[e.nr] = e
        if not self.tabelle.selection():
            self.tabelle.yview_moveto(0.0)                                # ohne Auswahl: neueste sichtbar
        elif a.neu and auswahl and vorher_anzahl:
            erste = round(vorher_oben * vorher_anzahl) + len(a.neu)       # sichtbaren Ausschnitt halten
            self.tabelle.yview_moveto(erste / max(1, len(self._angezeigt)))

    def _quellen_nachfuehren(self):
        for nr, e in self._angezeigt.items():
            self.tabelle.set(str(nr), "quelle", quelle_text(e, self._bezeichnungen))

    # --- Bedienung ---

    def pause_umschalten(self):
        self.angehalten = not self.angehalten
        self.knopf_pause.configure(text="Fortsetzen" if self.angehalten else "Anhalten")
        if not self.angehalten:
            self._quellen_nachfuehren()                                   # Abgleich folgt im nächsten Takt
        self._info_setzen()

    def leeren(self):
        """Nur die Anzeige: alle bis jetzt bekannten Einträge ausblenden; die Diagnose bleibt unverändert."""
        self._ab_nr = max(self._ab_nr, self._hoechste, max(self._angezeigt, default=0))
        kinder = self.tabelle.get_children()
        if kinder:
            self.tabelle.delete(*kinder)
        self._angezeigt.clear()
        self._info_setzen()

    # --- Anzeige ---

    def _info_setzen(self):
        if not self._daten:
            text = "Noch keine Diagnosedaten."
        else:
            teile = [f"{len(self._angezeigt)} Einträge (neueste oben)",
                     f"verloren im Ringpuffer der Diagnose: {self._verloren}"]
            if self._ab_nr:
                teile.append(f"Ansicht geleert bis Nr. {self._ab_nr}")
            if self.angehalten:
                teile.append("ANGEHALTEN – die Diagnose läuft weiter")
            text = " · ".join(teile)
        if self.info.cget("text") != text:
            self.info.configure(text=text)

    @property
    def infotext(self):
        return self.info.cget("text")

    def zeilen(self):
        """Sichtbare Zeilen von oben nach unten (für Tests)."""
        return [tuple(self.tabelle.item(i, "values")) for i in self.tabelle.get_children()]

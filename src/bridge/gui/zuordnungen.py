"""
Zuordnungsübersicht der Oberfläche (AP7.5c): Tabelle und Detailbereich der tatsächlich laufenden Konfiguration.

Datenquelle ist ausschliesslich das KonfigurationsAbbild aus Vermittler.aktive_konfiguration() (eigene Kopie) und
für Startmeldungen das Protokoll aus Vermittler.abbild(). Die Ansicht liest nur: kein Aufruf von
konfiguration_uebernehmen, keine Änderung der Kopie, keine Engine, kein Sendewerk, keine Kanäle, keine Verbindung,
keine Threads. Alle Tk-Aufrufe laufen im Hauptthread (Aufruf aus dem root.after-Takt des Hauptfensters).

Aufbau:
- reine Aufbereitung ohne Tk (testbar): zeilen(), kennung(), kopftext(), zustandshinweise(), startmeldungen(),
  vollstaendige_topics(), detailtext(); Richtungstexte aus mapping.RICHTUNG_TEXT, Topics über
  topics.set_topic/status_topic, Hinweise H1 über mapping.hinweise() auf der Kopie.
- Zuordnungsansicht: ttk.Treeview mit Rollbalken und ein nur lesbarer Detailbereich.

Aktualisierung (aktualisieren(), etwa alle 2 s aus dem Takt): Die Kennung (bekannt, Name, Herkunft, alle
Zuordnungen) entscheidet über einen Neuaufbau der Tabelle; H1 wird nur dann neu berechnet. Ändert sich nur der
Stand, werden nur Kopf und Hinweise neu gesetzt; sonst ändert sich nichts. Die Markierung bleibt über die
eindeutige Bezeichnung erhalten. Reihenfolge wie in der Datei; keine Sortierung, kein Filter.
"""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from common import mapping, topics

from ..diagnose import FEHLER
from ..vermittler import STAND_AKTIV_UNVOLLSTAENDIG, STAND_GESPEICHERT_NICHT_AKTIV, STAND_INKONSISTENT

# Startmeldungen des Lebenszyklus (bridge.lebenszyklus: QUELLE, Gruppe in _uebernahme_melden)
START_QUELLE = "Lebenszyklus"
START_GRUPPE = "start_konfiguration"

SPALTEN = ("nr", "status", "bezeichnung", "richtung", "ga", "dpt", "topic", "uebersetzung")
UEBERSCHRIFTEN = {"nr": "Nr.", "status": "Status", "bezeichnung": "Bezeichnung", "richtung": "Richtung",
                  "ga": "GA", "dpt": "DPT", "topic": "Topic", "uebersetzung": "Übersetzung"}
# Breite in Zeichen (wird mit der tatsächlichen Schrift in Pixel umgerechnet: DPI-Skalierung)
BREITE_ZEICHEN = {"nr": 4, "status": 7, "bezeichnung": 24, "richtung": 13, "ga": 9, "dpt": 6, "topic": 28,
                  "uebersetzung": 11}

TEXT_START = "Bridge startet – noch keine Konfiguration angebunden."
TEXT_INKONSISTENT = ("Aktive Konfiguration nicht bestimmbar (inkonsistent): Die laufende Engine-Tabelle ist der "
                     "aktiven Konfiguration unbekannt. Es werden keine Zuordnungen angezeigt.")
TEXT_GESPEICHERT_NICHT_AKTIV = ("Gespeicherte Konfiguration ist nicht aktiv – angezeigt wird die laufende "
                                "Konfiguration; die gespeicherte wird nach einem Neustart geladen.")
TEXT_AKTIV_UNVOLLSTAENDIG = ("Konfiguration aktiv, aber nicht vollständig umgesetzt (MQTT-Abos oder Tick); die "
                             "Bridge wiederholt dies bei der Wartung.")
TEXT_KEINE_AUSWAHL = "Keine Zuordnung ausgewählt. Eine Zeile anklicken, um alle Angaben zu sehen."

WARNUNG, HINWEIS_STUFE, INFO = "warnung", "hinweis", "info"


# ------------------------------------------------------------------
# Reine Aufbereitung (ohne Tk)
# ------------------------------------------------------------------

def ist_inkonsistent(abbild):
    return abbild is not None and (not abbild.bekannt or abbild.stand == STAND_INKONSISTENT)


def kennung(abbild):
    """
    Vergleichbare Kennung der angezeigten Zuordnungen: None (kein Abbild), («inkonsistent»,) oder
    (Name, Herkunft, Zuordnungen). Zuordnungen sind Datenklassen und werden feldweise verglichen (keine Kopie).
    """
    if abbild is None:
        return None
    if ist_inkonsistent(abbild):
        return ("inkonsistent",)
    k = abbild.konfiguration
    if k is None:
        return ("ohne", abbild.herkunft)
    return (k.name, abbild.herkunft, tuple(k.zuordnungen))


def uebersetzung_kurz(z):
    if not z.uebersetzung:
        return "–"
    return "1 Wert" if len(z.uebersetzung) == 1 else f"{len(z.uebersetzung)} Werte"


def zeilen(abbild):
    """Tabellenzeilen (Nr., Status, Bezeichnung, Richtung, GA, DPT, Topic, Übersetzung) in Dateireihenfolge."""
    if abbild is None or ist_inkonsistent(abbild) or abbild.konfiguration is None:
        return []
    return [(str(nr), "aktiv" if z.aktiv else "inaktiv", z.bezeichnung, mapping.RICHTUNG_TEXT.get(z.richtung, z.richtung),
             z.gruppenadresse, z.dpt, z.topic, uebersetzung_kurz(z))
            for nr, z in enumerate(abbild.konfiguration.zuordnungen, start=1)]


def herkunftstext(herkunft):
    """Nur tatsächlich vorhandene Angaben der Herkunft (version, vorlage, vorlage_version)."""
    if not herkunft:
        return ""
    teile = []
    if herkunft.get("vorlage"):
        vorlage = f"Vorlage «{herkunft['vorlage']}»"
        if herkunft.get("vorlage_version") is not None:
            vorlage += f", Vorlagenversion {herkunft['vorlage_version']}"
        teile.append(vorlage)
    if herkunft.get("version") is not None:
        teile.append(f"Version {herkunft['version']}")
    return "Herkunft: " + ", ".join(teile) if teile else ""


def kopftext(abbild):
    if abbild is None:
        return "–"
    if ist_inkonsistent(abbild):
        return "Aktive Konfiguration nicht bestimmbar"
    k = abbild.konfiguration
    if k is None:
        return "Keine aktive Konfiguration – die Bridge läuft ohne Zuordnungen"
    aktive = sum(1 for z in k.zuordnungen if z.aktiv)
    teile = [f"Laufende Konfiguration «{k.name}»", f"{len(k.zuordnungen)} Zuordnungen ({aktive} aktiv)"]
    herkunft = herkunftstext(abbild.herkunft)
    if herkunft:
        teile.append(herkunft)
    return " · ".join(teile)


def startmeldungen(protokoll):
    """Einträge des Lebenszyklus mit Gruppe «start_konfiguration» (auch deren Zusammenfassungen), älteste zuerst."""
    return [e for e in (protokoll or ()) if getattr(e, "quelle", None) == START_QUELLE
            and getattr(e, "gruppe", None) == START_GRUPPE]


def zustandshinweise(abbild, protokoll, h1=()):
    """
    Liste (stufe, text) für die Hinweisfläche. Nur belegte Aussagen: Stand aus dem Abbild, Startmeldungen aus dem
    Protokoll (nur bei fehlender bzw. leerer Konfiguration), Hinweise H1 aus mapping.hinweise().
    """
    if abbild is None:
        return [(INFO, TEXT_START)]
    if ist_inkonsistent(abbild):
        return [(WARNUNG, TEXT_INKONSISTENT)]
    hinweise = []
    if abbild.stand == STAND_GESPEICHERT_NICHT_AKTIV:
        hinweise.append((WARNUNG, TEXT_GESPEICHERT_NICHT_AKTIV))
    elif abbild.stand == STAND_AKTIV_UNVOLLSTAENDIG:
        hinweise.append((WARNUNG, TEXT_AKTIV_UNVOLLSTAENDIG))
    k = abbild.konfiguration
    if k is None or not k.zuordnungen:
        meldungen = startmeldungen(protokoll)
        if any(getattr(e, "stufe", None) == FEHLER for e in meldungen):
            hinweise.append((WARNUNG, "Startproblem: Die gespeicherte Mapping-Konfiguration wurde nicht aktiviert."))
        elif meldungen:
            hinweise.append((INFO, "Beim Start wurde keine gespeicherte Mapping-Konfiguration geladen."))
        elif k is not None:
            hinweise.append((INFO, "Die laufende Konfiguration enthält keine Zuordnungen."))
        for e in meldungen:
            hinweise.append((WARNUNG if getattr(e, "stufe", None) == FEHLER else INFO, f"Start: {e.text}"))
    for text in h1:
        # mapping.hinweise() liefert den Text bereits mit «Hinweis:» – kein doppeltes Präfix.
        hinweise.append((HINWEIS_STUFE, text if text.startswith("Hinweis") else f"Hinweis: {text}"))
    return hinweise


def vollstaendige_topics(z, team, basis):
    """Vollständige Topics nach Richtung: mqtt_zu_knx → …/set, knx_zu_mqtt → …/status, bidirektional → beide."""
    ergebnis = []
    if z.mqtt_zu_knx:
        ergebnis.append(("MQTT-Befehl (…/set)", topics.set_topic(team, z.topic, basis)))
    if z.knx_zu_mqtt:
        ergebnis.append(("MQTT-Status (…/status)", topics.status_topic(team, z.topic, basis)))
    return ergebnis


def detailtext(z, nr, team, basis):
    zeilen_ = [f"Nr. {nr}  ·  {'aktiv' if z.aktiv else 'inaktiv'}",
               f"Bezeichnung:     {z.bezeichnung}",
               f"Richtung:        {mapping.RICHTUNG_TEXT.get(z.richtung, z.richtung)}",
               f"Gruppenadresse:  {z.gruppenadresse}",
               f"DPT:             {z.dpt}",
               f"Topic (relativ): {z.topic}"]
    try:
        for titel, topic in vollstaendige_topics(z, team, basis):
            zeilen_.append(f"{titel + ':':<16} {topic}")
    except (topics.TopicFehler, ValueError) as e:                        # Anzeige darf nie abbrechen
        zeilen_.append(f"Vollständiges Topic nicht bildbar: {e}")
    if z.uebersetzung:
        zeilen_.append("Übersetzung (MQTT-Wert → Standardwert):")
        zeilen_.extend(f"    {mqtt_wert} → {standard}" for mqtt_wert, standard in z.uebersetzung.items())
    else:
        zeilen_.append("Übersetzung:     –")
    return "\n".join(zeilen_)


# ------------------------------------------------------------------
# Tk-Ansicht (nur Hauptthread)
# ------------------------------------------------------------------

class Zuordnungsansicht:
    """Reiter «Zuordnungen»: Kopf, Hinweise, Tabelle mit Rollbalken, Detailbereich. team/basis: aus bridge.json."""

    FARBE = {WARNUNG: "#a85a00", HINWEIS_STUFE: "#1d4f91", INFO: "#555555"}
    UMBRUCH_PX = 700

    def __init__(self, eltern, team, basis):
        self._team, self._basis = team, basis
        self._kennung = object()                                         # erster Aufruf baut immer auf
        self._abbild = None
        self._h1 = ()
        self._hinweise_angezeigt = None
        self.neuaufbauten = 0
        self.kopf_aktualisierungen = 0
        self.rahmen = ttk.Frame(eltern, padding=8)
        self.rahmen.columnconfigure(0, weight=1)
        self.rahmen.rowconfigure(2, weight=3)
        self.rahmen.rowconfigure(4, weight=1)

        self.kopf = tk.StringVar(master=self.rahmen, value="–")
        # Feste Umbruchbreite: lange Kopf- oder Hinweistexte dürfen das Fenster nicht verbreitern.
        ttk.Label(self.rahmen, textvariable=self.kopf, font=("Segoe UI", 10, "bold"), justify="left",
                  wraplength=self.UMBRUCH_PX).grid(row=0, column=0, columnspan=2, sticky="w")
        self.hinweisrahmen = ttk.Frame(self.rahmen)
        self.hinweisrahmen.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 4))
        self.hinweis = ttk.Label(self.hinweisrahmen, text="", justify="left", wraplength=self.UMBRUCH_PX)
        self.hinweis.grid(row=0, column=0, sticky="w")

        zeichen = tkfont.nametofont("TkDefaultFont").measure("0")
        self.tabelle = ttk.Treeview(self.rahmen, columns=SPALTEN, show="headings", selectmode="browse", height=12)
        for spalte in SPALTEN:
            self.tabelle.heading(spalte, text=UEBERSCHRIFTEN[spalte], anchor="w")
            self.tabelle.column(spalte, width=BREITE_ZEICHEN[spalte] * zeichen + 12, minwidth=3 * zeichen,
                                stretch=False, anchor="w")
        self.tabelle.tag_configure("inaktiv", foreground="#8a8a8a")
        senkrecht = ttk.Scrollbar(self.rahmen, orient="vertical", command=self.tabelle.yview)
        waagrecht = ttk.Scrollbar(self.rahmen, orient="horizontal", command=self.tabelle.xview)
        self.tabelle.configure(yscrollcommand=senkrecht.set, xscrollcommand=waagrecht.set)
        self.tabelle.grid(row=2, column=0, sticky="nsew")
        senkrecht.grid(row=2, column=1, sticky="ns")
        waagrecht.grid(row=3, column=0, sticky="ew")
        self.tabelle.bind("<<TreeviewSelect>>", self._auswahl_geaendert)

        self.detail = tk.Text(self.rahmen, height=10, wrap="word", relief="flat", background="#f7f7f7",
                              font=("Consolas", 9), borderwidth=1)
        detail_rollen = ttk.Scrollbar(self.rahmen, orient="vertical", command=self.detail.yview)
        self.detail.configure(yscrollcommand=detail_rollen.set)
        self.detail.grid(row=4, column=0, sticky="nsew", pady=(6, 0))
        detail_rollen.grid(row=4, column=1, sticky="ns", pady=(6, 0))
        self._detail_setzen(TEXT_KEINE_AUSWAHL)

    # --- Aktualisierung ---

    def aktualisieren(self, abbild, protokoll=()):
        """Aus dem Takt (Hauptthread): abbild = KonfigurationsAbbild oder None; protokoll = abbild().protokoll."""
        neu = kennung(abbild)
        self._abbild = abbild
        if neu != self._kennung:
            auswahl = self.ausgewaehlte_bezeichnung()
            self._kennung = neu
            k = abbild.konfiguration if abbild is not None and not ist_inkonsistent(abbild) else None
            self._h1 = tuple(mapping.hinweise(k)) if k is not None else ()      # nur bei Änderung, auf der Kopie
            self._tabelle_aufbauen(abbild, auswahl)
        kopf = kopftext(abbild)
        if kopf != self.kopf.get():
            self.kopf.set(kopf)
            self.kopf_aktualisierungen += 1
        self._hinweise_setzen(zustandshinweise(abbild, protokoll, self._h1))

    def _tabelle_aufbauen(self, abbild, auswahl):
        self.neuaufbauten += 1
        kinder = self.tabelle.get_children()
        if kinder:
            self.tabelle.delete(*kinder)
        wieder = None
        for zeile in zeilen(abbild):
            iid = self.tabelle.insert("", "end", values=zeile, tags=() if zeile[1] == "aktiv" else ("inaktiv",))
            if zeile[2] == auswahl:
                wieder = iid
        if wieder is not None:
            self.tabelle.selection_set(wieder)
            self.tabelle.see(wieder)
        self._auswahl_geaendert()

    def _hinweise_setzen(self, hinweise):
        if hinweise == self._hinweise_angezeigt:
            return
        self._hinweise_angezeigt = hinweise
        if not hinweise:
            self.hinweisrahmen.grid_remove()                             # keine leere Warnfläche
            self.hinweis.configure(text="")
            return
        stufe = WARNUNG if any(s == WARNUNG for s, _ in hinweise) else (
            HINWEIS_STUFE if any(s == HINWEIS_STUFE for s, _ in hinweise) else INFO)
        self.hinweis.configure(text="\n".join(t for _, t in hinweise), foreground=self.FARBE[stufe])
        self.hinweisrahmen.grid()

    # --- Auswahl und Detail ---

    def ausgewaehlte_bezeichnung(self):
        auswahl = self.tabelle.selection()
        return self.tabelle.set(auswahl[0], "bezeichnung") if auswahl else None

    def _auswahl_geaendert(self, _ereignis=None):
        auswahl = self.tabelle.selection()
        k = self._abbild.konfiguration if self._abbild is not None and not ist_inkonsistent(self._abbild) else None
        if not auswahl or k is None:
            self._detail_setzen(TEXT_KEINE_AUSWAHL)
            return
        nr = int(self.tabelle.set(auswahl[0], "nr"))
        self._detail_setzen(detailtext(k.zuordnungen[nr - 1], nr, self._team, self._basis))

    def _detail_setzen(self, text):
        self.detail.configure(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("1.0", text)
        self.detail.configure(state="disabled")

    @property
    def detail_text(self):
        return self.detail.get("1.0", "end-1c")

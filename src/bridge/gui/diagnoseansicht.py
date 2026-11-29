"""
Reiter «Diagnose» der Oberfläche (AP7.5e3). Nur lesend: Datenquelle ist ausschliesslich das DiagnoseAbbild aus
Vermittler.abbild() (Protokoll, Zähler, Komponenten, Verbindungen). Keine neuen Kernfelder, keine Engine, kein
Sendewerk, keine Kanäle, keine Threads.

Inhalt:
- Verbindungen KNX und MQTT mit Versuchen und Verbindungen; Ableitung unverändert aus status.knx_status/mqtt_status
  (Regeln AP7.5a).
- Protokoll (Ringpuffer der Diagnose, höchstens 1000 Einträge), neueste oben; Fehler rot, zusammengefasste Meldungen
  gekennzeichnet («Σ n»). Aktualisierung per Abgleich nach nr (monitor.abgleichen), kein Neuaufbau.
- Zähler: alle vorhandenen Zähler der Diagnose und der Komponenten (Vermittler, Sendewerk, MQTT, KNX), darunter die
  Sendewerk-Warteschlange «wartend». Verlust- und Fehlerzähler mit Wert > 0 sind hervorgehoben. Nur geänderte
  Werte werden neu gesetzt.
"""

from tkinter import font as tkfont
from tkinter import ttk

from ..diagnose import FEHLER
from . import status as st
from .monitor import abgleichen

PROTOKOLL_MAX = 1000                  # wie diagnose.PROTOKOLL_MAX
PROTOKOLL_SPALTEN = ("zeit", "stufe", "quelle", "text", "kontext")
PROTOKOLL_UEBERSCHRIFTEN = {"zeit": "Zeit", "stufe": "Stufe", "quelle": "Quelle", "text": "Meldung",
                            "kontext": "Kontext"}
STUFE_TEXT = {FEHLER: "Fehler", "hinweis": "Hinweis"}
LEER = "–"

KOMPONENTEN = ("diagnose", "vermittler", "sendewerk", "mqtt", "knx")
KOMPONENTE_TEXT = {"diagnose": "Diagnose", "vermittler": "Vermittler", "sendewerk": "Sendewerk", "mqtt": "MQTT-Kanal",
                   "knx": "KNX-Kanal"}
# Verlust- und Fehlerzähler (vorhandene Namen); Wert > 0 wird hervorgehoben
AUFFAELLIG = {
    "diagnose": {"protokoll_verloren", "monitor_verloren", "monitor_doppelt", "monitor_unzugeordnet",
                 "monitor_unbekannte_art"},
    "vermittler": {"befehle_abgelehnt", "status_fehlgeschlagen", "rueckruf_fehler", "s3_verworfen",
                   "verworfen_tabellenwechsel", "verworfen_vor_wechsel", "konfigwechsel_abgelehnt",
                   "konfigwechsel_unvollstaendig", "konfigwechsel_verfallen", "abo_fehler", "tick_fehler",
                   "ticks_uebersprungen"},
    "sendewerk": {"abgelehnt_ueberlast", "abgelehnt_getrennt", "abgelehnt_beenden", "sendefehler", "abgelaufen",
                  "verworfen_abhaengig", "verworfen_unterbruch", "verworfen_konfigwechsel", "verworfen_beenden"},
    "mqtt": {"verworfen_fremd", "uebergabe_fehlgeschlagen", "status_waehrend_trennung", "status_fehlgeschlagen",
             "erstverbindung_fehlgeschlagen", "erstverbindung_unerwartet", "verworfen_beendet"},
    "knx": set(),
}
TAG_FEHLER, TAG_ZUSAMMENFASSUNG, TAG_HINWEIS, TAG_AUFFAELLIG = "fehler", "zusammenfassung", "hinweis", "auffaellig"


# ------------------------------------------------------------------
# Reine Aufbereitung (ohne Tk)
# ------------------------------------------------------------------

def protokoll_zeile(e, zeit_text):
    text = f"Σ {e.anzahl}: {e.text}" if getattr(e, "zusammenfassung", False) else e.text
    return (zeit_text(e.zeit), STUFE_TEXT.get(e.stufe, e.stufe), e.quelle or LEER, text, e.kontext or LEER)


def protokoll_tag(e):
    if e.stufe == FEHLER:
        return TAG_FEHLER
    return TAG_ZUSAMMENFASSUNG if getattr(e, "zusammenfassung", False) else TAG_HINWEIS


def verbindungen(abbild):
    """[(Name, Zustand, Detail)] für KNX und MQTT, abgeleitet wie im Statusbereich (status.py)."""
    ergebnis = []
    for name, anzeige in (("KNX", st.knx_status(abbild)), ("MQTT", st.mqtt_status(abbild))):
        detail = anzeige.detail
        if anzeige.fehler:
            detail = f"{detail} – letzte Fehlermeldung: {anzeige.fehler}" if detail else anzeige.fehler
        ergebnis.append((name, anzeige.zustand, detail or LEER))
    return ergebnis


def zaehlerwerte(abbild):
    """{Komponente: [(Zähler, Wert, auffällig)]} aus abbild.zaehler (Diagnose) und abbild.komponenten."""
    if abbild is None:
        return {}
    quellen = {"diagnose": getattr(abbild, "zaehler", None) or {}}
    for name, werte in (getattr(abbild, "komponenten", None) or {}).items():
        quellen[str(name)] = werte or {}
    ergebnis = {}
    for komponente in sorted(quellen, key=lambda k: (KOMPONENTEN.index(k) if k in KOMPONENTEN else 99, k)):
        zeilen = []
        for name, wert in sorted(dict(quellen[komponente]).items()):
            if isinstance(wert, bool) or not isinstance(wert, (int, float)):
                anzeige_wert, auffaellig = str(wert), False
            else:
                anzeige_wert = str(wert)
                auffaellig = wert > 0 and name in AUFFAELLIG.get(komponente, set())
            zeilen.append((name, anzeige_wert, auffaellig))
        ergebnis[komponente] = zeilen
    return ergebnis


def uebersicht(abbild):
    if abbild is None:
        return "Noch keine Diagnosedaten."
    protokoll = getattr(abbild, "protokoll", ()) or ()
    fehler = sum(1 for e in protokoll if e.stufe == FEHLER)
    zusammen = sum(1 for e in protokoll if getattr(e, "zusammenfassung", False))
    zaehler = getattr(abbild, "zaehler", None) or {}
    sendewerk = (getattr(abbild, "komponenten", None) or {}).get("sendewerk") or {}
    teile = [f"Protokoll: {len(protokoll)} Einträge", f"davon Fehler: {fehler}", f"Zusammenfassungen: {zusammen}",
             f"verloren: {zaehler.get('protokoll_verloren', 0)}"]
    if "wartend" in sendewerk:
        teile.append(f"Sendewerk wartend: {sendewerk['wartend']}")
    return " · ".join(teile)


# ------------------------------------------------------------------
# Tk-Ansicht (nur Hauptthread)
# ------------------------------------------------------------------

class Diagnoseansicht:
    """Reiter «Diagnose». zeit_text: monotone Diagnosezeit → Text (status.Zeitumrechnung.text)."""

    BREITE_ZEICHEN = {"zeit": 9, "stufe": 8, "quelle": 12, "text": 60, "kontext": 18}
    FARBE_ZUSTAND = {st.VERBUNDEN: "#1b7a1b", st.VERBINDET: "#a86400", st.GETRENNT: "#b00020", st.UNBEKANNT: "#555555"}

    def __init__(self, eltern, zeit_text):
        self._zeit_text = zeit_text
        self._angezeigt = {}                  # nr → Protokolleintrag
        self._zaehler = {}                    # (Komponente, Zähler) → (Wert, auffällig)
        self.aktualisierungen = 0             # Takte mit Änderungen am Protokoll (für Tests)

        self.rahmen = ttk.Frame(eltern, padding=8)
        self.rahmen.columnconfigure(0, weight=1)
        self.rahmen.rowconfigure(3, weight=3)
        self.rahmen.rowconfigure(5, weight=2)

        verbindung = ttk.Frame(self.rahmen)
        verbindung.grid(row=0, column=0, columnspan=2, sticky="ew")
        verbindung.columnconfigure(2, weight=1)
        self.verbindung_label = {}
        for zeile_nr, name in enumerate(("KNX", "MQTT")):
            ttk.Label(verbindung, text=name, width=6, font=("Segoe UI", 10, "bold")).grid(row=zeile_nr, column=0,
                                                                                         sticky="w")
            zustand = ttk.Label(verbindung, text="", width=12)
            zustand.grid(row=zeile_nr, column=1, sticky="w")
            detail = ttk.Label(verbindung, text="", foreground="#555555", wraplength=600, justify="left")
            detail.grid(row=zeile_nr, column=2, sticky="w")
            self.verbindung_label[name] = (zustand, detail)
        self.uebersicht = ttk.Label(self.rahmen, text="", foreground="#555555")
        self.uebersicht.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 2))

        ttk.Label(self.rahmen, text="Protokoll (neueste oben)", font=("Segoe UI", 9, "bold")).grid(
            row=2, column=0, sticky="w")
        zeichen = tkfont.nametofont("TkDefaultFont").measure("0")
        self.protokoll = ttk.Treeview(self.rahmen, columns=PROTOKOLL_SPALTEN, show="headings", selectmode="browse",
                                      height=10)
        for spalte in PROTOKOLL_SPALTEN:
            self.protokoll.heading(spalte, text=PROTOKOLL_UEBERSCHRIFTEN[spalte], anchor="w")
            self.protokoll.column(spalte, width=self.BREITE_ZEICHEN[spalte] * zeichen + 12, minwidth=3 * zeichen,
                                  stretch=spalte == "text", anchor="w")
        self.protokoll.tag_configure(TAG_FEHLER, foreground="#b00020")
        self.protokoll.tag_configure(TAG_ZUSAMMENFASSUNG, foreground="#1d4f91")
        p_senkrecht = ttk.Scrollbar(self.rahmen, orient="vertical", command=self.protokoll.yview)
        self.protokoll.configure(yscrollcommand=p_senkrecht.set)
        self.protokoll.grid(row=3, column=0, sticky="nsew")
        p_senkrecht.grid(row=3, column=1, sticky="ns")

        ttk.Label(self.rahmen, text="Zähler (Verlust- und Fehlerzähler > 0 hervorgehoben)",
                  font=("Segoe UI", 9, "bold")).grid(row=4, column=0, sticky="w", pady=(8, 0))
        self.zaehler = ttk.Treeview(self.rahmen, columns=("wert",), show="tree headings", selectmode="none",
                                    height=6)
        self.zaehler.heading("#0", text="Komponente / Zähler", anchor="w")
        self.zaehler.heading("wert", text="Wert", anchor="w")
        self.zaehler.column("#0", width=40 * zeichen, stretch=True)
        self.zaehler.column("wert", width=12 * zeichen, stretch=False, anchor="w")
        self.zaehler.tag_configure(TAG_AUFFAELLIG, foreground="#b00020")
        z_senkrecht = ttk.Scrollbar(self.rahmen, orient="vertical", command=self.zaehler.yview)
        self.zaehler.configure(yscrollcommand=z_senkrecht.set)
        self.zaehler.grid(row=5, column=0, sticky="nsew")
        z_senkrecht.grid(row=5, column=1, sticky="ns")
        self.aktualisieren(None)

    # --- Aktualisierung (Hauptthread, aus dem Takt) ---

    def aktualisieren(self, abbild):
        for name, zustand, detail in verbindungen(abbild):
            z_label, d_label = self.verbindung_label[name]
            self._setzen(z_label, zustand, self.FARBE_ZUSTAND.get(zustand, "#555555"))
            self._setzen(d_label, detail)
        self._setzen(self.uebersicht, uebersicht(abbild))
        if abbild is None:
            return
        self._protokoll_abgleichen(getattr(abbild, "protokoll", ()) or ())
        self._zaehler_setzen(zaehlerwerte(abbild))

    def _protokoll_abgleichen(self, protokoll):
        a = abgleichen(self._angezeigt, protokoll, hoechstens=PROTOKOLL_MAX)
        if a.leer:
            return
        self.aktualisierungen += 1
        mit_auswahl = bool(self.protokoll.selection())
        for nr in a.entfernt:
            if self.protokoll.exists(f"p{nr}"):
                self.protokoll.delete(f"p{nr}")
            self._angezeigt.pop(nr, None)
        for e in a.geaendert:                                               # Protokolleinträge sind unveränderlich
            self.protokoll.item(f"p{e.nr}", values=protokoll_zeile(e, self._zeit_text), tags=(protokoll_tag(e),))
            self._angezeigt[e.nr] = e
        for e in a.neu:
            self.protokoll.insert("", 0, iid=f"p{e.nr}", values=protokoll_zeile(e, self._zeit_text),
                                  tags=(protokoll_tag(e),))
            self._angezeigt[e.nr] = e
        if not mit_auswahl:
            self.protokoll.yview_moveto(0.0)

    def _zaehler_setzen(self, werte):
        for komponente, zeilen in werte.items():
            eltern = f"k:{komponente}"
            if not self.zaehler.exists(eltern):
                self.zaehler.insert("", "end", iid=eltern, text=KOMPONENTE_TEXT.get(komponente, komponente),
                                    open=True)
            for name, wert, auffaellig in zeilen:
                iid, neu = f"z:{komponente}:{name}", (wert, auffaellig)
                if self._zaehler.get((komponente, name)) == neu:
                    continue
                tags = (TAG_AUFFAELLIG,) if auffaellig else ()
                if self.zaehler.exists(iid):
                    self.zaehler.item(iid, values=(wert,), tags=tags)
                else:
                    self.zaehler.insert(eltern, "end", iid=iid, text=name, values=(wert,), tags=tags)
                self._zaehler[(komponente, name)] = neu

    @staticmethod
    def _setzen(label, text, farbe=None):
        if label.cget("text") != text:
            label.configure(text=text)
        if farbe is not None and str(label.cget("foreground")) != farbe:
            label.configure(foreground=farbe)

    # --- Für Tests ---

    def protokollzeilen(self):
        return [tuple(self.protokoll.item(i, "values")) for i in self.protokoll.get_children()]

    def zaehlerwert(self, komponente, name):
        iid = f"z:{komponente}:{name}"
        return self.zaehler.set(iid, "wert") if self.zaehler.exists(iid) else None

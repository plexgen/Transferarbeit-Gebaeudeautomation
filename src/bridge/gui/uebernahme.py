"""
Übernahme einer Mapping-Datei über die Oberfläche (AP7.5d).

Die Prüfung, das atomare Speichern und die Aktivierung leistet ausschliesslich der bestehende Vermittler:
vermittler.konfiguration_uebernehmen(pfad) gibt sofort ein concurrent.futures.Future zurück; die Arbeit läuft im
Worker des Vermittlers und in der KNX-Schleife (AP7.4e-3). Dieses Modul prüft und speichert selbst nichts.

Aufbau:
- Reine Auswertung ohne Tk (testbar): auswerten(future), aus_ergebnis(wechselergebnis), gekuerzt(),
  ist_aktive_datei(), bestaetigungstext(). Sie liefert eine Anzeige (Stufe, Titel, Zeilen, Dialog ja/nein).
- Uebernahmesteuerung: Knopf «Mapping-Datei übernehmen …», Dateidialog, Bestätigung, Start und Abfrage des
  Futures über after() im Hauptthread, Ergebnisanzeige.

Thread-Regeln: Alle Tk-Aufrufe im Hauptthread. Kein eigener Thread, kein add_done_callback mit Tk-Zugriff, kein
blockierendes future.result() vor future.done(). anhalten() (beim Beenden der Bridge) bricht die Abfrage ab und
plant keine weiteren Rückrufe; auf das Future wird nie gewartet. Zuständig für einen laufenden Wechsel beim Beenden
bleibt der Lebenszyklus (stoppen, wechsel_abwarten).

Aussagen über den Zustand der Konfiguration stammen nur aus dem Wechselergebnis. Bei Abbruch, Ausnahme oder einem
nicht auswertbaren Ergebnis wird kein Zustand behauptet. Meldet das Ergebnis eine Ablehnung (gespeichert=False),
belegt aber eine Kernmeldung bereits erfolgtes Speichern (MARKE_GESPEICHERT_NICHT_AKTIV), gilt der Speicherzustand
als unklar (TEXT_SPEICHERSTAND_UNKLAR) statt «bisherige Konfiguration bleibt aktiv und gespeichert».
"""

import os
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from ..vermittler import TEXT_INKONSISTENT

# Stufen der Anzeige
ERFOLG, INFO, HINWEIS, WARNUNG, FEHLER = "erfolg", "info", "hinweis", "warnung", "fehler"
FARBE = {ERFOLG: "#1b7a1b", INFO: "#555555", HINWEIS: "#1d4f91", WARNUNG: "#a85a00", FEHLER: "#b00020"}

KNOPF_TEXT = "Mapping-Datei übernehmen …"
DATEIFILTER = (("JSON-Dateien", "*.json"), ("Alle Dateien", "*.*"))
NACHFRAGE_MS = 100
MAX_MELDUNGEN = 10                    # je Liste (Fehler bzw. Hinweise) im Meldungsfenster
MAX_ZEILEN_LEISTE = 3                 # Zeilen unter dem Titel in der Meldungsleiste

TEXT_LAEUFT = "Mapping-Datei wird geprüft und übernommen …"
TEXT_ABGELEHNT = "Die Datei wurde abgelehnt. Die bisherige Konfiguration bleibt aktiv und gespeichert."
TEXT_SPEICHERSTAND_UNKLAR = ("Die Übernahme konnte nicht abgeschlossen werden. Der Speicherzustand ist aufgrund "
                             "widersprüchlicher Rückmeldungen nicht eindeutig. Bitte prüfe die aktive und gespeicherte "
                             "Konfiguration, bevor du weitere Änderungen vornimmst.")
# Wortlaut aus bridge.aktive_konfig (AktiveKonfiguration.uebernehmen, Fehler in Schritt 7 nach dem Speichern). Der
# Vermittler meldet diesen Fall über _abgelehnt mit gespeichert=False; dieser Text belegt das Gegenteil (AP7.5d,
# Korrekturrunde). Ein Test prüft, dass der Wortlaut in aktive_konfig.py unverändert vorkommt.
MARKE_GESPEICHERT_NICHT_AKTIV = "wurde gespeichert, ist aber nicht aktiv"
TEXT_GESPEICHERT_NICHT_AKTIV = ("Die neue Konfiguration wurde gespeichert, konnte aber nicht aktiviert werden. "
                                "Sie wird beim nächsten Start geladen.")
TEXT_ZUSTAND_OFFEN = ("Über den Zustand der Konfiguration liegt kein Ergebnis vor; massgebend sind die Diagnose und "
                      "der Reiter «Zuordnungen».")
TEXT_ABGEBROCHEN = ("Die Übernahme wurde abgebrochen, bevor ein Ergebnis vorlag (zum Beispiel weil die Bridge "
                    "beendet wird). " + TEXT_ZUSTAND_OFFEN)
TEXT_AKTIVE_DATEI = ("Die gewählte Datei ist die aktive Konfigurationsdatei dieser Bridge. Sie kann nicht erneut "
                     "übernommen werden. Bitte eine exportierte Mapping-Datei wählen.")
TEXT_AKTIVE_DATEI_UNBEKANNT = ("Der Pfad der aktiven Konfigurationsdatei ist nicht bestimmbar; die Übernahme wurde "
                               "zur Sicherheit nicht gestartet.")
TEXT_NICHT_MOEGLICH = "Eine Übernahme ist im Moment nicht möglich (die Bridge läuft nicht oder wird beendet)."
TEXT_ANGEHALTEN = ("Die Bridge wird beendet – das Ergebnis der laufenden Übernahme wird nicht mehr angezeigt. "
                   + TEXT_ZUSTAND_OFFEN)


@dataclass(frozen=True)
class Anzeige:
    """Ergebnis für die Oberfläche: stufe (ERFOLG … FEHLER), titel, zeilen (Texte), dialog (Meldungsfenster)."""
    stufe: str
    titel: str
    zeilen: tuple = ()
    dialog: bool = False

    @property
    def text(self):
        return "\n".join((self.titel,) + tuple(self.zeilen))


# ------------------------------------------------------------------
# Reine Auswertung (ohne Tk)
# ------------------------------------------------------------------

def gekuerzt(meldungen, hoechstens=MAX_MELDUNGEN):
    """Höchstens «hoechstens» Meldungen; der Rest als «… und n weitere Meldungen»."""
    meldungen = [str(m) for m in meldungen]
    if len(meldungen) <= hoechstens:
        return meldungen
    rest = len(meldungen) - hoechstens
    return meldungen[:hoechstens] + [f"… und {rest} weitere Meldung{'en' if rest != 1 else ''}"]


def ohne_pfad(text, pfad):
    """Ersetzt den gewählten Pfad (alle Schreibweisen) durch den Dateinamen; nur für Ausnahmetexte."""
    text = str(text)
    if pfad:
        p = str(pfad)
        for schreibweise in sorted({p, p.replace("\\", "/"), p.replace("/", "\\"), p.replace("\\", "\\\\")},
                                   key=len, reverse=True):
            text = text.replace(schreibweise, Path(p).name)
    return text


def ist_aktive_datei(gewaehlt, aktiv):
    """True, wenn «gewaehlt» dieselbe Datei ist wie die aktive Konfigurationsdatei (Pfad, nicht nur Name)."""
    if not gewaehlt or not aktiv:
        return False
    try:
        if os.path.samefile(gewaehlt, aktiv):
            return True
    except OSError:                                    # eine der Dateien fehlt: Pfadvergleich
        pass
    normal = lambda p: os.path.normcase(os.path.realpath(os.path.abspath(p)))
    return normal(gewaehlt) == normal(aktiv)


def bestaetigungstext(pfad, team):
    return (f"Soll die Mapping-Datei für Team {team} übernommen werden?\n\n"
            f"Datei: {Path(pfad).name}\nPfad: {pfad}\n\n"
            "Bei erfolgreicher Übernahme wird die laufende Konfiguration ersetzt. Bei einer Ablehnung bleibt die "
            "bisherige Konfiguration unverändert. Bei einem Fehler nach dem Speichern kann die neue Konfiguration "
            "gespeichert, aber noch nicht aktiv sein.")


def _ja_nein(wert):
    return "ja" if wert else "nein"


def aus_ergebnis(ergebnis):
    """Wechselergebnis (vermittler) → Anzeige. Aussagen nur aus den Feldern des Ergebnisses."""
    try:
        ok, aktiv, gespeichert = bool(ergebnis.ok), bool(ergebnis.aktiv), bool(ergebnis.gespeichert)
        fehler = tuple(str(f) for f in (ergebnis.fehler or ()))
        hinweise = tuple(str(h) for h in (ergebnis.hinweise or ()))
    except Exception:                                  # noqa: BLE001 – kein Wechselergebnis
        return Anzeige(FEHLER, "Unerwartetes Ergebnis der Übernahme",
                       (f"Das Ergebnis ist nicht auswertbar ({type(ergebnis).__name__}).", TEXT_ZUSTAND_OFFEN), True)
    uebernahme = getattr(ergebnis, "uebernahme", None)
    name, anzahl = getattr(uebernahme, "name", None), getattr(uebernahme, "anzahl", None)
    beschreibung = f"«{name or '?'}»" + (f" mit {anzahl} Zuordnung{'en' if anzahl != 1 else ''}"
                                          if isinstance(anzahl, int) else "")
    fehlerzeilen, hinweiszeilen = tuple(gekuerzt(fehler)), tuple(gekuerzt(hinweise))

    if TEXT_INKONSISTENT in fehler:                    # nie als Erfolg und ohne Aussage über die alte Konfiguration
        return Anzeige(FEHLER, "Konfigurationsstand nicht bestimmbar",
                       ("Die Übernahme meldet einen inkonsistenten Zustand.",
                        f"Laut Ergebnis: aktiv: {_ja_nein(aktiv)}, gespeichert: {_ja_nein(gespeichert)}. "
                        "Welche Konfiguration tatsächlich arbeitet, ist nicht gesichert; massgebend sind die "
                        "Diagnose und der Reiter «Zuordnungen».") + fehlerzeilen + hinweiszeilen, True)
    if ok and aktiv and gespeichert:
        zeilen = (f"Die Konfiguration {beschreibung} ist aktiv und gespeichert.",) + hinweiszeilen
        return Anzeige(ERFOLG, "Mapping-Datei übernommen", zeilen, len(zeilen) > MAX_ZEILEN_LEISTE)
    if not ok and not aktiv and not gespeichert:
        if any(MARKE_GESPEICHERT_NICHT_AKTIV in f for f in fehler):        # widersprüchlich: keine Zustandsaussage
            return Anzeige(WARNUNG, "Übernahme nicht abgeschlossen – Speicherzustand unklar",
                           (TEXT_SPEICHERSTAND_UNKLAR,) + fehlerzeilen + hinweiszeilen, True)
        return Anzeige(FEHLER, "Mapping-Datei abgelehnt", (TEXT_ABGELEHNT,) + fehlerzeilen, True)
    if not ok and not aktiv and gespeichert:
        return Anzeige(WARNUNG, "Gespeichert, aber nicht aktiv",
                       (TEXT_GESPEICHERT_NICHT_AKTIV,) + fehlerzeilen + hinweiszeilen, True)
    if not ok and aktiv and gespeichert:
        return Anzeige(WARNUNG, "Aktiv, aber nicht vollständig",
                       (f"Die neue Konfiguration {beschreibung} ist bereits aktiv und gespeichert, aber "
                        "MQTT-Abonnements oder der Tick sind möglicherweise unvollständig. Die Bridge wiederholt "
                        "dies bei der Wartung.",) + fehlerzeilen + hinweiszeilen, True)
    return Anzeige(FEHLER, "Unerwartetes Ergebnis der Übernahme",
                   (f"Laut Ergebnis: ok: {_ja_nein(ok)}, aktiv: {_ja_nein(aktiv)}, gespeichert: "
                    f"{_ja_nein(gespeichert)}.", TEXT_ZUSTAND_OFFEN) + fehlerzeilen, True)


def auswerten(future, pfad=None):
    """Abgeschlossenes Future → Anzeige. Nur nach future.done() aufrufen (blockiert dann nie)."""
    if not future.done():
        raise ValueError("Das Future ist noch nicht abgeschlossen.")
    if future.cancelled():
        return Anzeige(WARNUNG, "Übernahme abgebrochen", (TEXT_ABGEBROCHEN,), True)
    ausnahme = future.exception(timeout=0)
    if ausnahme is not None:
        return Anzeige(FEHLER, "Übernahme mit unerwartetem Fehler beendet",
                       (f"{type(ausnahme).__name__}: {ohne_pfad(ausnahme, pfad)}", TEXT_ZUSTAND_OFFEN), True)
    return aus_ergebnis(future.result(timeout=0))


# ------------------------------------------------------------------
# Steuerung (Tk, nur Hauptthread)
# ------------------------------------------------------------------

class Uebernahmesteuerung:
    """
    Knopf und Meldungsleiste für die Übernahme. eltern: Tk-Container.
    vermittler_geben() -> Vermittler oder None; aktive_datei_geben() -> Pfad der aktiven Konfigurationsdatei;
    darf_starten() -> bool (Bridge in Phase «läuft» und nicht im Beenden).
    Für Tests ersetzbar: waehlen(startordner) -> Pfad oder ""/None, fragen(titel, text) -> bool,
    melden(stufe, titel, text).
    """

    def __init__(self, eltern, *, team, vermittler_geben, aktive_datei_geben, darf_starten, waehlen=None,
                 fragen=None, melden=None, nachfrage_ms=NACHFRAGE_MS):
        self._team = team
        self._vermittler_geben, self._aktive_datei_geben = vermittler_geben, aktive_datei_geben
        self._darf_starten = darf_starten
        self._waehlen = waehlen or self._dateidialog
        self._fragen = fragen or (lambda titel, text: messagebox.askyesno(titel, text, icon="warning",
                                                                          parent=self.rahmen.winfo_toplevel()))
        self._melden = melden or self._meldungsfenster
        self._nachfrage_ms = nachfrage_ms
        self.future = None
        self.pfad = None
        self.letzte_anzeige = None
        self._abfrage_id = None
        self._dialog_offen = False
        self._angehalten = False
        self._startordner = None

        self.rahmen = ttk.Frame(eltern, padding=(8, 8, 8, 0))
        self.rahmen.columnconfigure(1, weight=1)
        self.knopf = ttk.Button(self.rahmen, text=KNOPF_TEXT, command=self.ausloesen)
        self.knopf.grid(row=0, column=0, sticky="nw")
        self.meldung = ttk.Label(self.rahmen, text="", justify="left", wraplength=560)
        self.meldung.grid(row=0, column=1, sticky="w", padx=(10, 0))
        self.aktualisieren()

    # --- Zustand ---

    @property
    def laeuft(self):
        """True, solange eine Übernahme auf ihr Ergebnis wartet."""
        return self.future is not None

    @property
    def bereit(self):
        return (not self._angehalten and not self._dialog_offen and self.future is None
                and bool(self._darf_starten()))

    def aktualisieren(self):
        """Knopf passend zum Zustand freigeben oder sperren (aus dem Takt des Hauptfensters)."""
        if self._angehalten:
            return
        self.knopf.state(["!disabled"] if self.bereit else ["disabled"])

    @property
    def knopf_aktiv(self):
        return not self.knopf.instate(["disabled"])

    # --- Ablauf ---

    def ausloesen(self):
        """Knopf: Datei wählen, prüfen, bestätigen lassen, Übernahme starten."""
        if not self.bereit:
            return
        self._dialog_offen = True
        self.knopf.state(["disabled"])
        try:
            pfad = self._waehlen(self._startordner)
            if not pfad:
                return                                                     # Abbruch: keine Nebenwirkung
            pfad = str(pfad)
            self._startordner = str(Path(pfad).parent)
            name = Path(pfad).name
            self._leiste(Anzeige(INFO, f"Ausgewählt: {name}"))
            try:
                aktiv = self._aktive_datei_geben()
            except Exception:                                              # noqa: BLE001
                self._zeigen(Anzeige(WARNUNG, "Übernahme nicht gestartet", (TEXT_AKTIVE_DATEI_UNBEKANNT,), True))
                return
            if aktiv is None:
                self._zeigen(Anzeige(WARNUNG, "Übernahme nicht gestartet", (TEXT_AKTIVE_DATEI_UNBEKANNT,), True))
                return
            if ist_aktive_datei(pfad, aktiv):
                self._zeigen(Anzeige(HINWEIS, "Aktive Konfigurationsdatei gewählt", (TEXT_AKTIVE_DATEI,), True))
                return
            if not self._fragen("Mapping-Datei übernehmen?", bestaetigungstext(pfad, self._team)):
                self._leiste(Anzeige(INFO, f"Übernahme von «{name}» abgebrochen."))
                return
            if self._angehalten or not self._darf_starten():               # Zustand nach dem Dialog erneut prüfen
                self._leiste(Anzeige(INFO, TEXT_NICHT_MOEGLICH))
                return
            self._starten(pfad)
        finally:
            self._dialog_offen = False
            self.aktualisieren()

    def _starten(self, pfad):
        name = Path(pfad).name
        self.knopf.state(["disabled"])
        self._leiste(Anzeige(INFO, TEXT_LAEUFT, (f"Datei: {name}",)))
        vermittler = self._vermittler_geben()
        if vermittler is None:
            self._zeigen(Anzeige(FEHLER, "Übernahme nicht gestartet", ("Der Vermittler der Bridge ist nicht "
                                                                         "verfügbar.",), True))
            return
        try:
            future = vermittler.konfiguration_uebernehmen(pfad)
        except Exception as e:                                             # noqa: BLE001
            self._zeigen(Anzeige(FEHLER, "Übernahme nicht gestartet",
                                 (f"{type(e).__name__}: {ohne_pfad(e, pfad)}", TEXT_ZUSTAND_OFFEN), True))
            return
        self.future, self.pfad = future, pfad
        self._abfrage_planen()

    def _abfrage_planen(self):
        if not self._angehalten:
            self._abfrage_id = self.rahmen.after(self._nachfrage_ms, self._pruefen)

    def _pruefen(self):
        self._abfrage_id = None
        if self._angehalten or self.future is None:
            return
        if not self.future.done():
            self._abfrage_planen()
            return
        try:
            anzeige = auswerten(self.future, self.pfad)
        except Exception as e:                                             # noqa: BLE001 – GUI bleibt bedienbar
            anzeige = Anzeige(FEHLER, "Ergebnis der Übernahme nicht auswertbar",
                              (f"{type(e).__name__}: {ohne_pfad(e, self.pfad)}", TEXT_ZUSTAND_OFFEN), True)
        self.future = self.pfad = None
        self._zeigen(anzeige)
        self.aktualisieren()

    def anhalten(self):
        """Beim Beenden: keine weitere Abfrage, keine weiteren Rückrufe, Knopf gesperrt; nie blockierend."""
        if self._angehalten:
            return
        self._angehalten = True
        if self._abfrage_id is not None:
            try:
                self.rahmen.after_cancel(self._abfrage_id)
            except Exception:                                              # noqa: BLE001 – Fenster bereits weg
                pass
            self._abfrage_id = None
        try:
            self.knopf.state(["disabled"])
            if self.future is not None:
                self._leiste(Anzeige(INFO, TEXT_ANGEHALTEN))
        except Exception:                                                  # noqa: BLE001 – Fenster bereits weg
            pass

    # --- Anzeige ---

    def _leiste(self, anzeige):
        zeilen = list(anzeige.zeilen)
        if len(zeilen) > MAX_ZEILEN_LEISTE:
            zeilen = zeilen[:MAX_ZEILEN_LEISTE] + ["… (alle Angaben im Meldungsfenster)"]
        self.meldung.configure(text="\n".join([anzeige.titel] + zeilen), foreground=FARBE[anzeige.stufe])

    def _zeigen(self, anzeige):
        self.letzte_anzeige = anzeige
        self._leiste(anzeige)
        if anzeige.dialog:
            self._melden(anzeige.stufe, anzeige.titel, "\n\n".join(anzeige.zeilen) if anzeige.zeilen
                         else anzeige.titel)

    @property
    def meldungstext(self):
        return self.meldung.cget("text")

    # --- Standarddialoge ---

    def _dateidialog(self, startordner):
        optionen = {"parent": self.rahmen.winfo_toplevel(), "title": "Mapping-Datei wählen",
                    "filetypes": DATEIFILTER}
        if startordner and os.path.isdir(startordner):
            optionen["initialdir"] = startordner
        return filedialog.askopenfilename(**optionen)

    def _meldungsfenster(self, stufe, titel, text):
        eltern = self.rahmen.winfo_toplevel()
        if stufe == FEHLER:
            messagebox.showerror(titel, text, parent=eltern)
        elif stufe == WARNUNG:
            messagebox.showwarning(titel, text, parent=eltern)
        else:
            messagebox.showinfo(titel, text, parent=eltern)

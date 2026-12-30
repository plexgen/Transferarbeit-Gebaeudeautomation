"""
Tkinter-Oberfläche des Mapping-Editors (AP13). Alle Daten und Prüfungen liegen im EditorModell (editor.modell);
dieses Modul zeigt nur an, fragt nach und ruft das Modell auf. Alles läuft im Hauptthread, ohne Netz.

Für Tests ersetzbar (Schlüsselwörter von EditorFenster): fragen(titel, text) -> bool,
ja_nein_abbrechen(titel, text) -> True/False/None, melden(stufe, titel, text), datei_oeffnen(startordner) -> Pfad,
datei_speichern_unter(startordner, vorschlag) -> Pfad, zuordnung_bearbeiten(titel, zuordnung, pruefen) ->
Zuordnung oder None, zwischenablage(text), ordner_oeffnen(pfad).
"""

import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from common import dpt as dpt_modul
from common import import_export as ie
from common import konfiguration as konf
from common import mapping

from .modell import BestaetigungNoetig, EditorFehler, Konflikt

TITEL = "Mapping-Editor"
ERFOLG, INFO, HINWEIS, WARNUNG, FEHLER = "erfolg", "info", "hinweis", "warnung", "fehler"
FARBE = {ERFOLG: "#1b7a1b", INFO: "#555555", HINWEIS: "#1d4f91", WARNUNG: "#a85a00", FEHLER: "#b00020"}

SPALTEN = ("nr", "aktiv", "bezeichnung", "richtung", "topic", "ga", "dpt", "uebersetzung")
UEBERSCHRIFTEN = {"nr": "Nr.", "aktiv": "Aktiv", "bezeichnung": "Bezeichnung", "richtung": "Richtung",
                  "topic": "MQTT-Topic", "ga": "Gruppenadresse", "dpt": "DPT", "uebersetzung": "Übersetzung"}
BREITE = {"nr": 40, "aktiv": 50, "bezeichnung": 200, "richtung": 110, "topic": 230, "ga": 110, "dpt": 60,
          "uebersetzung": 180}
DATEIFILTER = (("Mapping-Dateien (JSON)", "*.json"), ("Alle Dateien", "*.*"))

VERGLEICH_TEXT = {
    "keine": "Bridge: noch keine aktive Konfiguration.",
    "ungueltig": "Bridge: aktive Konfiguration nicht lesbar.",
    "gleich": "Bridge: Die aktive Konfiguration entspricht diesem Stand.",
    "abweichend": "Bridge: Die aktive Konfiguration weicht von diesem Stand ab. Zum Verwenden speichern und in der "
                  "Bridge «Mapping-Datei übernehmen …» wählen.",
}
ANLEITUNG = ("So verwendet die Bridge diese Datei: 1. «Speichern». 2. «Pfad kopieren». 3. In der Bridge «Mapping-Datei "
             "übernehmen …» wählen, im Feld «Dateiname» den Pfad einfügen (Strg+V) und «Öffnen».")


def richtung_text(wert):
    return mapping.RICHTUNG_TEXT.get(wert, str(wert))


def dpt_text(wert):
    info = dpt_modul.DPT_INFO.get(wert)
    return f"{wert} – {info.name}" if info else str(wert)


def uebersetzung_text(tabelle):
    if not tabelle:
        return "keine"
    return ", ".join(f"{m} → {k}" for m, k in tabelle.items())


def zeile(nr, z):
    return (nr, "ja" if z.aktiv else "nein", z.bezeichnung, richtung_text(z.richtung), z.topic, z.gruppenadresse,
            z.dpt, uebersetzung_text(z.uebersetzung))


def fehler_nummern(fehler):
    """Nummern der Zuordnungen, die in den Fehlermeldungen genannt sind («Zuordnung 3 …»)."""
    return {int(n) for f in fehler for n in re.findall(r"^Zuordnung (\d+)\b", f)}


class EditorFenster:
    def __init__(self, root, modell, *, fragen=None, ja_nein_abbrechen=None, melden=None, datei_oeffnen=None,
                 datei_speichern_unter=None, zuordnung_bearbeiten=None, zwischenablage=None, ordner_oeffnen=None):
        self.root, self.modell = root, modell
        self._fragen = fragen or (lambda t, x: messagebox.askyesno(t, x, icon="warning", parent=self.root))
        self._jna = ja_nein_abbrechen or (lambda t, x: messagebox.askyesnocancel(t, x, parent=self.root))
        self._melden = melden or self._meldungsfenster
        self._datei_oeffnen = datei_oeffnen or self._oeffnen_dialog
        self._datei_speichern_unter = datei_speichern_unter or self._speichern_dialog
        self._zuordnung_bearbeiten = zuordnung_bearbeiten or self._dialog
        self._zwischenablage = zwischenablage or self._in_zwischenablage
        self._ordner_oeffnen = ordner_oeffnen or (lambda p: os.startfile(p))      # noqa: S606 – Windows-Explorer
        self.meldungstext = ""
        self.geschlossen = False
        self._name_setzen_laeuft = False
        self._aufbauen()
        self.anzeigen()

    # ------------------------------------------------------------------ Aufbau

    def _aufbauen(self):
        r = self.root
        r.title(f"{TITEL} – Team {self.modell.team}")
        r.minsize(900, 560)
        r.protocol("WM_DELETE_WINDOW", self.schliessen_anfrage)
        r.bind("<Control-s>", lambda _e: self.speichern())          # Strg+S speichert (wie «Speichern»)
        r.bind("<Control-S>", lambda _e: self.speichern())
        r.columnconfigure(0, weight=1)
        r.rowconfigure(3, weight=1)

        kopf = ttk.Frame(r, padding=(10, 8, 10, 0))
        kopf.grid(row=0, column=0, sticky="ew")
        kopf.columnconfigure(1, weight=1)
        ttk.Label(kopf, text=f"{TITEL} – Team {self.modell.team}", font=("TkDefaultFont", 12, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w")
        ttk.Label(kopf, text="Name der Konfiguration:").grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.name_var = tk.StringVar()
        self.name_eingabe = ttk.Entry(kopf, textvariable=self.name_var, width=50)
        self.name_eingabe.grid(row=1, column=1, sticky="w", pady=(6, 0), padx=(6, 0))
        self.name_var.trace_add("write", self._name_geaendert)
        self.quelle_label = ttk.Label(kopf, text="")
        self.quelle_label.grid(row=2, column=0, columnspan=3, sticky="w", pady=(4, 0))
        self.stand_label = ttk.Label(kopf, text="")
        self.stand_label.grid(row=3, column=0, columnspan=3, sticky="w")
        self.bridge_label = ttk.Label(kopf, text="", wraplength=860, justify="left")
        self.bridge_label.grid(row=4, column=0, columnspan=3, sticky="w")

        leiste = ttk.Frame(r, padding=(10, 8, 10, 0))
        leiste.grid(row=1, column=0, sticky="ew")
        self.knoepfe = {}
        for schluessel, text, befehl in (
                ("neu", "Neu", self.neu), ("oeffnen", "Öffnen …", self.oeffnen),
                ("aktive", "Aktive Bridge-Konfiguration laden", self.aktive_laden),
                ("sicherung", "Sicherung öffnen …", self.sicherung_oeffnen), ("pruefen", "Prüfen", self.pruefen),
                ("speichern", "Speichern (Strg+S)", self.speichern), ("export", "Exportieren …", self.exportieren),
                ("pfad", "Pfad kopieren", self.pfad_kopieren), ("ordner", "Ordner öffnen", self.ordner_oeffnen)):
            b = ttk.Button(leiste, text=text, command=befehl)
            b.pack(side="left", padx=(0, 6))
            self.knoepfe[schluessel] = b

        ttk.Label(r, text=ANLEITUNG, wraplength=860, justify="left", foreground=FARBE[INFO],
                  padding=(10, 6, 10, 0)).grid(row=2, column=0, sticky="ew")

        tabellenrahmen = ttk.Frame(r, padding=(10, 6, 10, 0))
        tabellenrahmen.grid(row=3, column=0, sticky="nsew")
        tabellenrahmen.columnconfigure(0, weight=1)
        tabellenrahmen.rowconfigure(0, weight=1)
        self.tabelle = ttk.Treeview(tabellenrahmen, columns=SPALTEN, show="headings", selectmode="browse", height=12)
        for s in SPALTEN:
            self.tabelle.heading(s, text=UEBERSCHRIFTEN[s], anchor="w")
            self.tabelle.column(s, width=BREITE[s], anchor="w", stretch=s in ("bezeichnung", "topic", "uebersetzung"))
        self.tabelle.tag_configure("inaktiv", foreground="#777777")
        self.tabelle.tag_configure("fehler", background="#fde7ea")
        rollen = ttk.Scrollbar(tabellenrahmen, orient="vertical", command=self.tabelle.yview)
        self.tabelle.configure(yscrollcommand=rollen.set)
        self.tabelle.grid(row=0, column=0, sticky="nsew")
        rollen.grid(row=0, column=1, sticky="ns")
        self.tabelle.bind("<Double-1>", lambda _e: self.bearbeiten())
        self.tabelle.bind("<<TreeviewSelect>>", lambda _e: self._knoepfe_setzen())

        zeilenleiste = ttk.Frame(r, padding=(10, 6, 10, 0))
        zeilenleiste.grid(row=4, column=0, sticky="ew")
        for schluessel, text, befehl in (
                ("hinzufuegen", "Hinzufügen …", self.hinzufuegen), ("bearbeiten", "Bearbeiten …", self.bearbeiten),
                ("duplizieren", "Duplizieren", self.duplizieren), ("loeschen", "Löschen", self.loeschen),
                ("aktiv", "Aktiv ein/aus", self.aktiv_umschalten),
                ("hoch", "Nach oben", lambda: self.verschieben(-1)), ("runter", "Nach unten", lambda: self.verschieben(1))):
            b = ttk.Button(zeilenleiste, text=text, command=befehl)
            b.pack(side="left", padx=(0, 6))
            self.knoepfe[schluessel] = b

        meldungsrahmen = ttk.Frame(r, padding=(10, 8, 10, 10))
        meldungsrahmen.grid(row=5, column=0, sticky="ew")
        meldungsrahmen.columnconfigure(0, weight=1)
        self.meldung_label = ttk.Label(meldungsrahmen, text="", wraplength=860, justify="left")
        self.meldung_label.grid(row=0, column=0, sticky="w")
        self.meldung_liste = tk.Text(meldungsrahmen, height=5, wrap="word", relief="flat", background=r.cget("bg"))
        self.meldung_liste.grid(row=1, column=0, sticky="ew")
        self.meldung_liste.configure(state="disabled")

    # ------------------------------------------------------------------ Anzeige

    def anzeigen(self, auswahl=None, fehlerhaft=()):
        """Tabelle und Angaben aus dem Modell neu aufbauen; auswahl: Index der zu markierenden Zeile."""
        m = self.modell
        self._name_setzen_laeuft = True
        try:
            if self.name_var.get() != m.name:
                self.name_var.set(m.name)
        finally:
            self._name_setzen_laeuft = False
        self.tabelle.delete(*self.tabelle.get_children())
        for i, z in enumerate(m.zuordnungen):
            tags = (("inaktiv",) if not z.aktiv else ()) + (("fehler",) if i + 1 in fehlerhaft else ())
            self.tabelle.insert("", "end", iid=str(i), values=zeile(i + 1, z), tags=tags)
        if auswahl is not None and 0 <= auswahl < len(m.zuordnungen):
            self.tabelle.selection_set(str(auswahl))
            self.tabelle.see(str(auswahl))
        self._angaben_setzen()
        self._knoepfe_setzen()

    def _angaben_setzen(self):
        m = self.modell
        self.quelle_label.configure(text=f"Geladen: {m.quelle_text} · Arbeitsdatei: {m.arbeitsdatei}")
        anzahl = len(m.zuordnungen)
        stand = f"{anzahl} Zuordnung{'en' if anzahl != 1 else ''} · "
        stand += "● Ungespeicherte Änderungen" if m.geaendert else "gespeichert" if m.quelle_art == "arbeitsdatei" \
            else "nicht gespeichert"
        self.stand_label.configure(text=stand, foreground=FARBE[WARNUNG] if m.geaendert else FARBE[INFO])
        self.bridge_label.configure(text=VERGLEICH_TEXT[m.vergleich_aktiv()])
        self.root.title(f"{'● ' if m.geaendert else ''}{TITEL} – Team {m.team}")

    def _knoepfe_setzen(self):
        gewaehlt = self.auswahl() is not None
        for s in ("bearbeiten", "duplizieren", "loeschen", "aktiv", "hoch", "runter"):
            self.knoepfe[s].state(["!disabled"] if gewaehlt else ["disabled"])
        self.knoepfe["sicherung"].state(["!disabled"] if self.modell.sicherungen() else ["disabled"])

    def auswahl(self):
        gewaehlt = self.tabelle.selection()
        return int(gewaehlt[0]) if gewaehlt else None

    def zeilen(self):
        return [tuple(str(v) for v in self.tabelle.item(i, "values")) for i in self.tabelle.get_children()]

    def melden_leiste(self, stufe, titel, liste=()):
        self.meldungstext = titel + ("\n" + "\n".join(liste) if liste else "")
        self.meldung_label.configure(text=titel, foreground=FARBE[stufe])
        self.meldung_liste.configure(state="normal")
        self.meldung_liste.delete("1.0", "end")
        self.meldung_liste.insert("1.0", "\n".join(f"• {z}" for z in liste))
        self.meldung_liste.configure(state="disabled")

    def _name_geaendert(self, *_):
        if not self._name_setzen_laeuft:
            self.modell.name_setzen(self.name_var.get())
            self._angaben_setzen()

    # ------------------------------------------------------------------ Laden

    def _verwerfen_erlaubt(self):
        """Bei ungespeicherten Änderungen: speichern (Ja), verwerfen (Nein) oder abbrechen."""
        if not self.modell.geaendert:
            return True
        antwort = self._jna("Ungespeicherte Änderungen", "Es gibt ungespeicherte Änderungen. Vorher speichern?\n\n"
                                                         "Ja = speichern, Nein = verwerfen, Abbrechen = zurück")
        if antwort is None:
            return False
        return self.speichern() if antwort else True

    def _laden_ausfuehren(self, aktion, erfolgstext):
        # erfolgstext: Text oder Funktion; eine Funktion wird erst nach erfolgreichem Laden aufgerufen (P-3).
        try:
            aktion()
        except (konf.KonfigurationsFehler, mapping.ValidierungsFehler, EditorFehler) as e:
            liste = list(e.fehler) if isinstance(e, mapping.ValidierungsFehler) else [str(e)]
            self.melden_leiste(FEHLER, "Die Datei wurde nicht geladen. Der bisherige Stand bleibt.", liste)
            self._melden(FEHLER, "Nicht geladen", "\n".join(liste[:10]))
            return False
        self.anzeigen(auswahl=0)
        self.melden_leiste(INFO, erfolgstext() if callable(erfolgstext) else erfolgstext)
        return True

    def neu(self):
        if not self._verwerfen_erlaubt():
            return False
        self.modell.neu()
        self.anzeigen()
        self.melden_leiste(INFO, "Neue, leere Konfiguration. «Hinzufügen …» legt eine Zuordnung an.")
        return True

    def oeffnen(self):
        if not self._verwerfen_erlaubt():
            return False
        pfad = self._datei_oeffnen(str(self.modell.ordner))
        if not pfad:
            return False
        return self._laden_ausfuehren(lambda: self.modell.datei_laden(pfad), self._geladen_text)

    def aktive_laden(self):
        if not self._verwerfen_erlaubt():
            return False
        return self._laden_ausfuehren(self.modell.aktive_laden, "Aktive Konfiguration der Bridge geladen. "
                                      "Änderungen gelangen erst mit «Speichern» in die Arbeitsdatei.")

    def sicherung_oeffnen(self):
        if not self._verwerfen_erlaubt():
            return False
        pfad = self._datei_oeffnen(str(self.modell.sicherungsordner))
        if not pfad:
            return False
        return self._laden_ausfuehren(lambda: self.modell.datei_laden(pfad), "Sicherung geladen. Mit «Speichern» "
                                      "wird sie wieder zur Arbeitsdatei (die bisherige wird vorher gesichert).")

    def arbeitsdatei_beim_start(self):
        """Beim Start: Arbeitsdatei laden, sonst aktive Konfiguration der Bridge als Ausgangspunkt, sonst leer."""
        if self.modell.arbeitsdatei_vorhanden():
            return self._laden_ausfuehren(self.modell.arbeitsdatei_laden, "Arbeitsdatei geladen.")
        if self.modell.aktive_datei.is_file():
            return self._laden_ausfuehren(self.modell.aktive_laden, "Noch keine Arbeitsdatei: Die aktive Konfiguration "
                                          "der Bridge wurde als Ausgangspunkt geladen. «Speichern» legt die "
                                          "Arbeitsdatei an.")
        self.melden_leiste(INFO, "Noch keine Arbeitsdatei. «Öffnen …» lädt eine Datei der Lehrperson, «Hinzufügen …» "
                                 "legt eine Zuordnung an.")
        return True

    def _geladen_text(self):
        m = self.modell
        if m.quelle_art == "vorlage":
            return "Vorlage als Kopie für Team " + str(m.team) + " geladen. Die Vorlage selbst bleibt unverändert."
        return f"Geladen ({m.quelle_text}). Änderungen gelangen erst mit «Speichern» in die Arbeitsdatei."

    # ------------------------------------------------------------------ Zuordnungen

    def hinzufuegen(self):
        vorlage = mapping.Zuordnung(bezeichnung="", topic="", gruppenadresse="", dpt=dpt_modul.UNTERSTUETZTE_DPT[0],
                                    richtung="mqtt_zu_knx")
        z = self._zuordnung_bearbeiten("Zuordnung hinzufügen", vorlage, lambda k: self.modell.kandidat_pruefen(k))
        if z is None:
            return False
        try:
            index = self.modell.hinzufuegen(z)
        except EditorFehler as e:
            self.melden_leiste(FEHLER, str(e))
            return False
        self.anzeigen(auswahl=index)
        self.melden_leiste(INFO, f"Zuordnung «{z.bezeichnung}» hinzugefügt (noch nicht gespeichert).")
        return True

    def bearbeiten(self):
        index = self.auswahl()
        if index is None:
            return False
        z = self._zuordnung_bearbeiten("Zuordnung bearbeiten", self.modell.zuordnungen[index],
                                       lambda k: self.modell.kandidat_pruefen(k, index))
        if z is None:
            return False
        self.modell.ersetzen(index, z)
        self.anzeigen(auswahl=index)
        self.melden_leiste(INFO, f"Zuordnung «{z.bezeichnung}» geändert (noch nicht gespeichert).")
        return True

    def duplizieren(self):
        index = self.auswahl()
        if index is None:
            return False
        neu = self.modell.duplizieren(index)
        self.anzeigen(auswahl=neu)
        self.melden_leiste(INFO, "Kopie angelegt; sie ist inaktiv, bis Topic oder Richtung angepasst sind.")
        return True

    def loeschen(self):
        index = self.auswahl()
        if index is None:
            return False
        name = self.modell.zuordnungen[index].bezeichnung
        if not self._fragen("Zuordnung löschen", f"Zuordnung «{name}» löschen?"):
            return False
        self.modell.loeschen(index)
        self.anzeigen(auswahl=min(index, len(self.modell.zuordnungen) - 1))
        self.melden_leiste(INFO, f"Zuordnung «{name}» gelöscht (noch nicht gespeichert).")
        return True

    def aktiv_umschalten(self):
        index = self.auswahl()
        if index is None:
            return False
        z = self.modell.zuordnungen[index]
        self.modell.aktiv_setzen(index, not z.aktiv)
        self.anzeigen(auswahl=index)
        self.melden_leiste(INFO, f"Zuordnung «{z.bezeichnung}» ist jetzt {'inaktiv' if z.aktiv else 'aktiv'} "
                                 "(noch nicht gespeichert).")
        return True

    def verschieben(self, schritt):
        index = self.auswahl()
        if index is None:
            return False
        self.anzeigen(auswahl=self.modell.verschieben(index, schritt))
        return True

    # ------------------------------------------------------------------ Prüfen, Speichern, Export

    def pruefen(self):
        e = self.modell.pruefen()
        if e.gueltig:
            self.anzeigen(auswahl=self.auswahl())
            self.melden_leiste(HINWEIS if e.hinweise else ERFOLG, "Die Konfiguration ist gültig." +
                               (" Hinweise:" if e.hinweise else ""), e.hinweise)
        else:
            self.anzeigen(auswahl=self.auswahl(), fehlerhaft=fehler_nummern(e.fehler))
            self.melden_leiste(FEHLER, f"Die Konfiguration ist ungültig ({len(e.fehler)} Fehler):", e.fehler)
        return e.gueltig

    def speichern(self):
        """Gibt True zurück, wenn gespeichert wurde."""
        try:
            try:
                ergebnis = self.modell.speichern()
            except BestaetigungNoetig as e:
                if not self._fragen("Arbeitsdatei ersetzen", str(e) + "\n\nFortfahren?"):
                    self.melden_leiste(INFO, "Nicht gespeichert.")
                    return False
                ergebnis = self.modell.speichern(ersetzen_bestaetigt=True)
            except Konflikt as e:
                antwort = self._jna("Konflikt", str(e) + "\n\nJa = trotzdem überschreiben (die andere Fassung wird "
                                                        "vorher gesichert)\nNein = Arbeitsdatei neu laden (Ihre "
                                                        "Änderungen gehen verloren)\nAbbrechen = nichts tun "
                                                        "(z. B. zuerst «Exportieren …»)")
                if antwort is None:
                    self.melden_leiste(WARNUNG, "Konflikt: nicht gespeichert.", [str(e)])
                    return False
                if antwort is False:
                    self.modell.geaendert = False
                    if self.modell.arbeitsdatei_vorhanden():
                        self._laden_ausfuehren(self.modell.arbeitsdatei_laden, "Arbeitsdatei neu geladen.")
                    else:
                        self.modell.neu()
                        self.anzeigen()
                        self.melden_leiste(INFO, "Die Arbeitsdatei gibt es nicht mehr; neue Konfiguration.")
                    return False
                ergebnis = self.modell.speichern(konflikt_ueberschreiben=True)
        except mapping.ValidierungsFehler as e:
            self.anzeigen(auswahl=self.auswahl(), fehlerhaft=fehler_nummern(e.fehler))
            self.melden_leiste(FEHLER, f"Nicht gespeichert: Die Konfiguration ist ungültig ({len(e.fehler)} Fehler).",
                               e.fehler)
            return False
        except (konf.KonfigurationsFehler, EditorFehler, OSError) as e:
            self.melden_leiste(FEHLER, "Nicht gespeichert.", [str(e)])
            self._melden(FEHLER, "Nicht gespeichert", str(e))
            return False
        self.anzeigen(auswahl=self.auswahl())
        text = "Gespeichert in der Arbeitsdatei." + (f" Sicherung der vorherigen Fassung: {ergebnis.sicherung.name}."
                                                     if ergebnis.sicherung else "")
        self.melden_leiste(HINWEIS if ergebnis.hinweise else ERFOLG, text, ergebnis.hinweise)
        return True

    def exportieren(self):
        vorschlag = f"team{self.modell.team}_mapping.json"
        pfad = self._datei_speichern_unter(os.path.expanduser("~"), vorschlag)
        if not pfad:
            return False
        try:
            try:
                ziel = self.modell.exportieren(pfad)
            except BestaetigungNoetig as e:
                if not self._fragen("Datei überschreiben", str(e) + "\n\nFortfahren?"):
                    return False
                ziel = self.modell.exportieren(pfad, ueberschreiben=True)
        except mapping.ValidierungsFehler as e:
            self.anzeigen(auswahl=self.auswahl(), fehlerhaft=fehler_nummern(e.fehler))
            self.melden_leiste(FEHLER, "Nicht exportiert: Die Konfiguration ist ungültig.", e.fehler)
            return False
        except (konf.KonfigurationsFehler, EditorFehler, OSError) as e:
            self.melden_leiste(FEHLER, "Nicht exportiert.", [str(e)])
            self._melden(FEHLER, "Nicht exportiert", str(e))
            return False
        self.melden_leiste(ERFOLG, f"Exportiert: {ziel}. Die Arbeitsdatei bleibt unverändert.")
        return True

    def pfad_kopieren(self):
        self._zwischenablage(str(self.modell.arbeitsdatei))
        self.melden_leiste(INFO, "Pfad der Arbeitsdatei kopiert. In der Bridge «Mapping-Datei übernehmen …» wählen und "
                                 "im Feld «Dateiname» einfügen (Strg+V)." +
                           ("" if self.modell.arbeitsdatei_vorhanden() else " Hinweis: Die Arbeitsdatei ist noch "
                                                                             "nicht gespeichert."))

    def ordner_oeffnen(self):
        try:
            self._ordner_oeffnen(str(self.modell.ordner))
        except OSError as e:
            self.melden_leiste(FEHLER, "Ordner kann nicht geöffnet werden.", [str(e)])

    # ------------------------------------------------------------------ Schliessen

    def schliessen_anfrage(self):
        if not self._verwerfen_erlaubt():
            return False
        self.geschlossen = True
        self.root.destroy()
        return True

    # ------------------------------------------------------------------ Standarddialoge

    def _meldungsfenster(self, stufe, titel, text):
        if stufe == FEHLER:
            messagebox.showerror(titel, text, parent=self.root)
        elif stufe == WARNUNG:
            messagebox.showwarning(titel, text, parent=self.root)
        else:
            messagebox.showinfo(titel, text, parent=self.root)

    def _oeffnen_dialog(self, startordner):
        optionen = {"parent": self.root, "title": "Mapping-Datei öffnen", "filetypes": DATEIFILTER}
        if startordner and os.path.isdir(startordner):
            optionen["initialdir"] = startordner
        return filedialog.askopenfilename(**optionen)

    def _speichern_dialog(self, startordner, vorschlag):
        # Keine Überschreib-Rückfrage im Windows-Dialog (P-1): exportieren() fragt selbst, und zwar erst nach den
        # Schutzprüfungen des Modells; geschützte Ziele werden ohne Rückfrage abgelehnt.
        return filedialog.asksaveasfilename(parent=self.root, title="Exportieren", filetypes=DATEIFILTER,
                                            defaultextension=".json", initialdir=startordner, initialfile=vorschlag,
                                            confirmoverwrite=False)

    def _in_zwischenablage(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)

    def _dialog(self, titel, zuordnung, pruefen):
        d = ZuordnungDialog(self.root, titel, zuordnung, pruefen, fragen=self._fragen)
        return d.zeigen()


class ZuordnungDialog:
    """Modaler Dialog für eine Zuordnung. ergebnis: Zuordnung nach «Übernehmen», sonst None."""

    def __init__(self, eltern, titel, zuordnung, pruefen, *, fragen):
        self._pruefen, self._fragen = pruefen, fragen
        self.ergebnis = None
        self.fehlertext = ""
        top = self.top = tk.Toplevel(eltern)
        top.title(titel)
        top.transient(eltern)
        top.resizable(True, False)
        top.protocol("WM_DELETE_WINDOW", self.abbrechen)
        rahmen = ttk.Frame(top, padding=12)
        rahmen.grid(row=0, column=0, sticky="nsew")
        rahmen.columnconfigure(1, weight=1)

        self.bezeichnung = tk.StringVar(value=zuordnung.bezeichnung or "")
        self.topic = tk.StringVar(value=zuordnung.topic or "")
        self.ga = tk.StringVar(value=zuordnung.gruppenadresse or "")
        self.richtung = tk.StringVar(value=richtung_text(zuordnung.richtung))
        self.dpt = tk.StringVar(value=dpt_text(zuordnung.dpt))
        self.aktiv = tk.BooleanVar(value=zuordnung.aktiv is not False)

        def feld(zeile_nr, text, widget, hinweis=""):
            ttk.Label(rahmen, text=text).grid(row=zeile_nr, column=0, sticky="w", pady=3)
            widget.grid(row=zeile_nr, column=1, sticky="ew", pady=3, padx=(8, 0))
            if hinweis:
                ttk.Label(rahmen, text=hinweis, foreground=FARBE[INFO]).grid(row=zeile_nr, column=2, sticky="w",
                                                                              padx=(8, 0))

        feld(0, "Bezeichnung", ttk.Entry(rahmen, textvariable=self.bezeichnung, width=40), "eindeutig, z. B. «Licht Büro»")
        self.richtung_auswahl = ttk.Combobox(rahmen, textvariable=self.richtung, state="readonly",
                                             values=[richtung_text(r) for r in mapping.RICHTUNGEN])
        feld(1, "Richtung", self.richtung_auswahl, "MQTT → KNX: Befehl …/set; KNX → MQTT: Meldung …/status")
        feld(2, "MQTT-Topic", ttk.Entry(rahmen, textvariable=self.topic, width=40),
             "relativ, z. B. Beleuchtung/Buero/Licht")
        feld(3, "Gruppenadresse", ttk.Entry(rahmen, textvariable=self.ga, width=16), "Haupt/Mittel/Unter, z. B. 1/2/3")
        self.dpt_auswahl = ttk.Combobox(rahmen, textvariable=self.dpt, state="readonly",
                                        values=[dpt_text(d) for d in dpt_modul.UNTERSTUETZTE_DPT])
        feld(4, "DPT", self.dpt_auswahl)
        feld(5, "Aktiv", ttk.Checkbutton(rahmen, variable=self.aktiv))
        self.dpt_hinweis = ttk.Label(rahmen, text="", foreground=FARBE[INFO])
        self.dpt_hinweis.grid(row=6, column=1, columnspan=2, sticky="w")
        self.dpt_auswahl.bind("<<ComboboxSelected>>", lambda _e: self._dpt_hinweis_setzen())

        ue = ttk.LabelFrame(rahmen, text="Wertübersetzung (MQTT-Wert → Standardwert des DPT; leer = keine)",
                            padding=8)
        ue.grid(row=7, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        ue.columnconfigure(0, weight=1)
        self.paare = ttk.Treeview(ue, columns=("mqtt", "knx"), show="headings", height=4, selectmode="browse")
        self.paare.heading("mqtt", text="MQTT-Wert", anchor="w")
        self.paare.heading("knx", text="Standardwert", anchor="w")
        self.paare.grid(row=0, column=0, columnspan=4, sticky="ew")
        for mqtt_wert, knx_wert in (zuordnung.uebersetzung or {}).items():
            self.paare.insert("", "end", values=(mqtt_wert, knx_wert))
        self.paar_mqtt, self.paar_knx = tk.StringVar(), tk.StringVar()
        ttk.Entry(ue, textvariable=self.paar_mqtt, width=16).grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Entry(ue, textvariable=self.paar_knx, width=16).grid(row=1, column=1, sticky="w", pady=(6, 0), padx=6)
        ttk.Button(ue, text="Paar hinzufügen", command=self.paar_hinzufuegen).grid(row=1, column=2, pady=(6, 0))
        ttk.Button(ue, text="Paar entfernen", command=self.paar_entfernen).grid(row=1, column=3, pady=(6, 0), padx=6)

        self.fehler_label = ttk.Label(rahmen, text="", foreground=FARBE[FEHLER], wraplength=640, justify="left")
        self.fehler_label.grid(row=8, column=0, columnspan=3, sticky="w", pady=(8, 0))
        knoepfe = ttk.Frame(rahmen)
        knoepfe.grid(row=9, column=0, columnspan=3, sticky="e", pady=(10, 0))
        ttk.Button(knoepfe, text="Übernehmen", command=self.ok).pack(side="left", padx=(0, 6))
        ttk.Button(knoepfe, text="Abbrechen", command=self.abbrechen).pack(side="left")
        top.bind("<Escape>", lambda _e: self.abbrechen())
        self._dpt_hinweis_setzen()

    def _dpt_wert(self):
        return self.dpt.get().split(" – ")[0].strip()

    def _richtung_wert(self):
        text = self.richtung.get()
        return next((r for r in mapping.RICHTUNGEN if richtung_text(r) == text), text)

    def _dpt_hinweis_setzen(self):
        info = dpt_modul.DPT_INFO.get(self._dpt_wert())
        self.dpt_hinweis.configure(text=f"Gültige Standardwerte für {info.nummer} ({info.name}): {info.werte}"
                                   if info else "")

    def paar_hinzufuegen(self):
        m, k = self.paar_mqtt.get().strip(), self.paar_knx.get().strip()
        if not m or not k:
            self._fehler_zeigen(["Für ein Paar MQTT-Wert und Standardwert eingeben."])
            return False
        if m in [self.paare.item(i, "values")[0] for i in self.paare.get_children()]:
            self._fehler_zeigen([f"Der MQTT-Wert «{m}» ist bereits vorhanden."])
            return False
        self.paare.insert("", "end", values=(m, k))
        self.paar_mqtt.set("")
        self.paar_knx.set("")
        self._fehler_zeigen([])
        return True

    def paar_entfernen(self):
        for i in self.paare.selection():
            self.paare.delete(i)

    def werte(self):
        tabelle = {str(self.paare.item(i, "values")[0]): str(self.paare.item(i, "values")[1])
                   for i in self.paare.get_children()}
        return mapping.Zuordnung(bezeichnung=self.bezeichnung.get().strip(), topic=self.topic.get().strip(),
                                 gruppenadresse=self.ga.get().strip(), dpt=self._dpt_wert(),
                                 richtung=self._richtung_wert(), uebersetzung=tabelle or None,
                                 aktiv=bool(self.aktiv.get()))

    def _fehler_zeigen(self, liste):
        self.fehlertext = "\n".join(liste)
        self.fehler_label.configure(text=self.fehlertext)

    def ok(self):
        z = self.werte()
        feld, konflikte = self._pruefen(z)
        if feld:
            self._fehler_zeigen(feld)
            return False
        if konflikte and not self._fragen("Konflikt mit anderen Zuordnungen",
                                          "\n".join(konflikte[:8]) + "\n\nTrotzdem übernehmen? Vor dem Speichern muss "
                                                                     "der Konflikt bereinigt sein."):
            self._fehler_zeigen(konflikte)
            return False
        self.ergebnis = z
        self.top.destroy()
        return True

    def abbrechen(self):
        self.ergebnis = None
        self.top.destroy()

    def zeigen(self):
        self.top.grab_set()
        self.top.wait_window()
        return self.ergebnis

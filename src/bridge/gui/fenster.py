"""
Hauptfenster der Bridge (AP7.5b): Verbindungsstatus, Takt über root.after, Start und kontrolliertes Herunterfahren.

Thread-Regeln:
- Alle Tkinter-Aufrufe ausschliesslich im Hauptthread (Ereignisschleife und root.after-Rückrufe).
- Bridge.starten() und Bridge.beenden() laufen je in einem kurzen Hilfsthread («gui-start», «gui-beenden»), damit
  die Ereignisschleife bedienbar bleibt. Die Hilfsthreads berühren kein Widget; sie legen ihr Ergebnis in einem
  Attribut ab und setzen ein threading.Event. Der Hauptthread fragt dieses Ereignis über root.after ab.
- Signalhandler (Ctrl+C, Ctrl+Break) setzen nur ein threading.Event (wie die Konsole); der Takt prüft es. Weil der
  Takt regelmässig Python-Code ausführt, kann Python die Signalhandler auch während der Tk-Schleife ausführen.

Zugriffe auf die Bridge: nur starten(), beenden(), laeuft, konfiguration (geladene Einstellungen) und über
bridge.vermittler die lesenden Schnittstellen abbild() und aktive_konfiguration(). Keine Engine, kein Sendewerk,
keine Kanäle, keine eigene Verbindung.
AP7.5d: Die Übernahme einer Mapping-Datei steuert uebernahme.Uebernahmesteuerung (Knopf im Reiter «Zuordnungen»);
dieses Fenster liefert ihr nur den Vermittler, den Pfad der aktiven Konfigurationsdatei (wie der Lebenszyklus:
einstellungen.pfad_aktive_konfig(team, bridge.ordner)) und die Freigabe (Phase «läuft», nicht im Beenden).

Ablauf (Phasen): STARTET → LAEUFT → WIRD_BEENDET → FERTIG; bei einem Startfehler STARTET → STARTFEHLER (die Bridge
räumt nach einem Startfehler selbst auf). bridge.beenden() wird höchstens einmal aufgerufen.
"""

import logging
import threading
import tkinter as tk
import weakref
from tkinter import messagebox, ttk

from ..einstellungen import pfad_aktive_konfig
from . import status as st
from .diagnoseansicht import Diagnoseansicht
from .monitor import Monitoransicht
from .uebernahme import Uebernahmesteuerung
from .zuordnungen import Zuordnungsansicht

log = logging.getLogger(__name__)

TAKT_MS = 500                         # Aktualisierung der Statusanzeige
NACHFRAGE_MS = 100                    # Abfrage der Hilfsthreads
KONFIG_JEDER_N_TAKT = 4               # aktive Konfiguration seltener lesen (Kopie bis zu 500 Zuordnungen)

STARTET, LAEUFT, WIRD_BEENDET, FERTIG, STARTFEHLER = "startet", "laeuft", "wird_beendet", "fertig", "startfehler"

SYMBOL = {st.VERBUNDEN: "● verbunden", st.VERBINDET: "◐ verbindet", st.GETRENNT: "○ getrennt",
          st.UNBEKANNT: "? unbekannt"}
FARBE = {st.VERBUNDEN: "#1b7a1b", st.VERBINDET: "#a86400", st.GETRENNT: "#b00020", st.UNBEKANNT: "#555555"}


def _schwach(methode):
    """
    Rückruf auf eine Methode des Fensters ohne starke Referenz (AP7.5d). So bilden Root bzw. Übernahmesteuerung
    keinen Referenzzyklus mit dem Fenster: Das Fenster und seine Tk-Variablen werden beim Loslassen sofort im
    Hauptthread freigegeben und nicht später von der zyklischen Speicherbereinigung in einem anderen Thread
    (tkinter.Variable.__del__ ruft Tcl auf und wartet ausserhalb des Hauptthreads bis zu 1 s).
    """
    ref = weakref.WeakMethod(methode)

    def aufruf(*argumente):
        m = ref()
        return None if m is None else m(*argumente)
    return aufruf


class BridgeFenster:
    """
    root: Tk-Hauptfenster; bridge: Bridge (oder gleichartige Attrappe). ende: threading.Event der Signalhandler.
    fragen(titel, text) -> bool und melden(titel, text): Dialoge (Standard: tkinter.messagebox; für Tests ersetzbar).
    exit_code_fuer(fehler) -> int: Exit-Code eines Startfehlers (Standard 1).
    datei_waehlen(startordner) und uebernahme_melden(stufe, titel, text): Dialoge der Übernahme (AP7.5d; Standard:
    tkinter.filedialog bzw. tkinter.messagebox; für Tests ersetzbar). Die Bestätigung nutzt fragen.
    """

    def __init__(self, root, bridge, *, ende=None, fragen=None, melden=None, exit_code_fuer=None, takt_ms=TAKT_MS,
                 nachfrage_ms=NACHFRAGE_MS, zeit=None, datei_waehlen=None, uebernahme_melden=None):
        self.root = root
        self._bridge = bridge
        self._ende = ende or threading.Event()
        self._fragen = fragen or (lambda titel, text: messagebox.askyesno(titel, text, parent=self.root))
        self._melden = melden or (lambda titel, text: messagebox.showerror(titel, text, parent=self.root))
        self._exit_code_fuer = exit_code_fuer or (lambda fehler: 1)
        self._takt_ms, self._nachfrage_ms = takt_ms, nachfrage_ms
        self._zeit = zeit or st.Zeitumrechnung()
        self.phase = STARTET
        self.exit_code = None
        self.start_fehler = None
        self.unerwartet = False
        self.takte = 0
        self._beenden_gewuenscht = False
        self._beenden_angefordert = False
        self._start_fertig, self._beenden_fertig = threading.Event(), threading.Event()
        self._start_ergebnis = self._beendigung = self._beenden_fehler = None
        self._datei_waehlen, self._uebernahme_melden = datei_waehlen, uebernahme_melden
        self._aufbauen()

    # ------------------------------------------------------------------
    # Aufbau (einmalig; danach werden nur Texte geändert)
    # ------------------------------------------------------------------

    def _aufbauen(self):
        k = self._bridge.konfiguration
        self.root.title(f"KNX-MQTT-Bridge – Team {k.team}")
        self.root.protocol("WM_DELETE_WINDOW", self.schliessen_anfrage)
        self.root.report_callback_exception = _schwach(self._rueckruf_fehler)   # AP7.5d: ohne Referenzzyklus
        rahmen = ttk.Frame(self.root, padding=12)
        rahmen.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)                                # die Reiter wachsen mit dem Fenster
        self.root.minsize(760, 640)                                        # Status oben, Tabelle darunter
        rahmen.columnconfigure(1, weight=1)

        self.var = {name: tk.StringVar(master=self.root) for name in (
            "team", "mqtt_zustand", "mqtt_detail", "mqtt_fehler", "mqtt_ziel", "knx_zustand", "knx_detail",
            "knx_fehler", "knx_ziel", "konfiguration", "stand", "banner")}
        self.var["team"].set(f"Team {k.team}")
        self.var["mqtt_ziel"].set(f"Broker {k.broker}:{k.port}")
        self.var["knx_ziel"].set(f"KNX-Ziel {k.knx_host}:{k.knx_port}")

        ttk.Label(rahmen, textvariable=self.var["team"], font=("Segoe UI", 12, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))
        self.zustand_label = {}
        for basis, (name, titel) in ((1, ("mqtt", "MQTT")), (4, ("knx", "KNX"))):    # je drei Zeilen
            ttk.Label(rahmen, text=titel, width=6, font=("Segoe UI", 10, "bold")).grid(row=basis, column=0,
                                                                                        sticky="nw")
            self.zustand_label[name] = ttk.Label(rahmen, textvariable=self.var[f"{name}_zustand"], width=16)
            self.zustand_label[name].grid(row=basis, column=1, sticky="w")
            ttk.Label(rahmen, textvariable=self.var[f"{name}_ziel"]).grid(row=basis, column=2, sticky="w")
            ttk.Label(rahmen, textvariable=self.var[f"{name}_detail"], foreground="#555555").grid(
                row=basis + 1, column=1, columnspan=2, sticky="w")
            ttk.Label(rahmen, textvariable=self.var[f"{name}_fehler"], foreground="#b00020", wraplength=520).grid(
                row=basis + 2, column=1, columnspan=2, sticky="w")
        ttk.Separator(rahmen).grid(row=7, column=0, columnspan=3, sticky="ew", pady=8)
        ttk.Label(rahmen, text="Konfiguration", font=("Segoe UI", 10, "bold")).grid(row=8, column=0, sticky="nw")
        ttk.Label(rahmen, textvariable=self.var["konfiguration"]).grid(row=8, column=1, columnspan=2, sticky="w")
        ttk.Label(rahmen, textvariable=self.var["stand"], foreground="#555555").grid(row=9, column=0, columnspan=3,
                                                                                    sticky="w", pady=(8, 0))
        ttk.Label(rahmen, textvariable=self.var["banner"], font=("Segoe UI", 10, "bold")).grid(
            row=10, column=0, columnspan=3, sticky="w", pady=(8, 0))
        self.knopf_beenden = ttk.Button(rahmen, text="Bridge beenden", command=self.schliessen_anfrage)
        self.knopf_beenden.grid(row=11, column=2, sticky="e", pady=(12, 0))

        # AP7.5c: Reiter unterhalb des Statusbereichs; zunächst nur «Zuordnungen» (nur lesend)
        # AP7.5d: im selben Reiter oben die Übernahme einer Mapping-Datei, darunter die Zuordnungsübersicht
        self.reiter = ttk.Notebook(self.root)
        self.reiter.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        reiter_zuordnungen = ttk.Frame(self.reiter)
        reiter_zuordnungen.columnconfigure(0, weight=1)
        reiter_zuordnungen.rowconfigure(1, weight=1)
        self.uebernahme = Uebernahmesteuerung(
            reiter_zuordnungen, team=k.team, vermittler_geben=_schwach(self._vermittler),
            aktive_datei_geben=_schwach(self._aktive_datei), darf_starten=_schwach(self._uebernahme_erlaubt),
            waehlen=self._datei_waehlen, fragen=self._fragen, melden=self._uebernahme_melden,
            nachfrage_ms=self._nachfrage_ms)
        self.uebernahme.rahmen.grid(row=0, column=0, sticky="ew")
        self.zuordnungen = Zuordnungsansicht(reiter_zuordnungen, k.team, k.basis)
        self.zuordnungen.rahmen.grid(row=1, column=0, sticky="nsew")
        self.reiter.add(reiter_zuordnungen, text="Zuordnungen")
        # AP7.5e: KNX-Monitor und Diagnose (nur lesend, dasselbe Abbild wie der Statusbereich)
        self.monitor = Monitoransicht(self.reiter, self._zeit.text)
        self.reiter.add(self.monitor.rahmen, text="KNX-Monitor")
        self.diagnose = Diagnoseansicht(self.reiter, self._zeit.text)
        self.reiter.add(self.diagnose.rahmen, text="Diagnose")
        self._status_setzen(None, None)

    def _uebernahme_erlaubt(self):
        """Übernahme nur in Phase «läuft» und solange kein Beenden angefordert oder gewünscht ist."""
        return self.phase == LAEUFT and not self._beenden_angefordert and not self._beenden_gewuenscht

    def _vermittler(self):
        return getattr(self._bridge, "vermittler", None)

    def _aktive_datei(self):
        """Pfad der aktiven Konfigurationsdatei, berechnet wie im Lebenszyklus (pfad_aktive_konfig)."""
        return pfad_aktive_konfig(self._bridge.konfiguration.team, getattr(self._bridge, "ordner", None))

    # ------------------------------------------------------------------
    # Start
    # ------------------------------------------------------------------

    def starten(self):
        """Startet die Bridge im Hilfsthread «gui-start» und den Takt (nur einmal, im Hauptthread)."""
        self.var["banner"].set("Bridge startet …")
        threading.Thread(target=self._start_im_hilfsthread, name="gui-start", daemon=True).start()
        self.root.after(self._nachfrage_ms, self._start_pruefen)
        self.root.after(self._takt_ms, self._takt)

    def _start_im_hilfsthread(self):
        # Kein Tkinter-Aufruf hier: nur Ergebnis ablegen.
        try:
            self._bridge.starten()
        except BaseException as e:                                         # noqa: BLE001 – an den Hauptthread
            self._start_ergebnis = e
        self._start_fertig.set()

    def _start_pruefen(self):
        if not self._start_fertig.is_set():
            self.root.after(self._nachfrage_ms, self._start_pruefen)
            return
        if self._start_ergebnis is not None:
            self.start_fehler = self._start_ergebnis
            self.phase = STARTFEHLER
            self.exit_code = self._exit_code_fuer(self.start_fehler)
            self._status_setzen(None, None)                                # nie ein Online-Status nach einem Fehler
            self.var["banner"].set("Start fehlgeschlagen")
            self.knopf_beenden.state(["disabled"])
            log.error("Start der Bridge fehlgeschlagen: %s: %s", type(self.start_fehler).__name__, self.start_fehler)
            self._melden("Start fehlgeschlagen", f"Die Bridge konnte nicht gestartet werden:\n"
                                                 f"{type(self.start_fehler).__name__}: {self.start_fehler}")
            self._schliessen()
            return
        self.phase = LAEUFT
        self.var["banner"].set("")
        if self._beenden_gewuenscht:
            self._beenden_beginnen()
        self.uebernahme.aktualisieren()

    # ------------------------------------------------------------------
    # Takt (Hauptthread)
    # ------------------------------------------------------------------

    def _takt(self):
        if self.phase in (FERTIG, STARTFEHLER):
            return
        self.takte += 1
        if self._ende.is_set() and not self._beenden_angefordert:          # Signal: ohne Rückfrage beenden
            self._beenden_gewuenscht = True
            if self.phase == LAEUFT:
                self._beenden_beginnen()
        if self.phase == LAEUFT and not self._bridge.laeuft:
            self.unerwartet = True
            log.error("Der KNX-Kanal wurde unerwartet beendet; die Bridge wird heruntergefahren.")
            self._beenden_beginnen("Bridge unerwartet beendet – wird heruntergefahren …")
        self._anzeigen()
        self.uebernahme.aktualisieren()
        self.root.after(self._takt_ms, self._takt)

    def _anzeigen(self):
        vermittler = getattr(self._bridge, "vermittler", None) if self.phase != STARTET else None
        if vermittler is None:
            self._status_setzen(None, None)
            return
        abbild = vermittler.abbild()
        konfiguration = vermittler.aktive_konfiguration() if self.takte % KONFIG_JEDER_N_TAKT == 1 else False
        self._status_setzen(abbild, konfiguration)

    def _status_setzen(self, abbild, konfiguration):
        """konfiguration: KonfigurationsAbbild, None (nicht angebunden) oder False (diesmal nicht gelesen)."""
        for name, anzeige in (("mqtt", st.mqtt_status(abbild)), ("knx", st.knx_status(abbild))):
            self.var[f"{name}_zustand"].set(SYMBOL[anzeige.zustand])
            self.zustand_label[name].configure(foreground=FARBE[anzeige.zustand])
            self.var[f"{name}_detail"].set(anzeige.detail)
            fehler = f"{self._zeit.text(anzeige.fehler_zeit)}  {anzeige.fehler}" if anzeige.fehler else ""
            self.var[f"{name}_fehler"].set(fehler)
        if konfiguration is not False:
            self.var["konfiguration"].set(st.konfiguration_text(konfiguration) if abbild is not None else "–")
            # Zuordnungsübersicht: nur mit Abbild der Diagnose (sonst «Start läuft»); baut nur bei Änderung neu auf
            self.zuordnungen.aktualisieren(konfiguration if abbild is not None else None,
                                           abbild.protokoll if abbild is not None else ())
        stand = f"Stand der Anzeige: {self._zeit.text(abbild.zeit)}" if abbild is not None else ""
        self.var["stand"].set(stand)
        # AP7.5e: dasselbe Abbild (ein abbild()-Aufruf je Takt); konfiguration nur für die GA-Bezeichnungen
        self.monitor.aktualisieren(abbild, konfiguration if abbild is not None else None)
        self.diagnose.aktualisieren(abbild)

    # ------------------------------------------------------------------
    # Schliessen und Herunterfahren
    # ------------------------------------------------------------------

    def schliessen_anfrage(self):
        """Fenster schliessen bzw. «Bridge beenden»: Rückfrage, dann kontrolliert herunterfahren."""
        if self._beenden_angefordert or self._beenden_gewuenscht or self.phase in (FERTIG, STARTFEHLER):
            return                                                         # läuft bereits: keine weitere Aktion
        if not self._fragen("Bridge beenden?", "Soll die Bridge kontrolliert beendet werden?"):
            return                                                         # Abbruch: Bridge läuft weiter
        if self.phase == STARTET:
            self._beenden_gewuenscht = True
            self.uebernahme.anhalten()
            self.knopf_beenden.state(["disabled"])
            self.var["banner"].set("Bridge wird nach dem Start beendet …")
            return
        self._beenden_beginnen()

    def _beenden_beginnen(self, text="Bridge wird beendet …"):
        if self._beenden_angefordert:
            return
        self._beenden_angefordert = True
        self.phase = WIRD_BEENDET
        self.uebernahme.anhalten()                                         # keine weitere Abfrage, nie blockierend
        self.knopf_beenden.state(["disabled"])
        self.var["banner"].set(text)
        threading.Thread(target=self._beenden_im_hilfsthread, name="gui-beenden", daemon=True).start()
        self.root.after(self._nachfrage_ms, self._beenden_pruefen)

    def _beenden_im_hilfsthread(self):
        # Kein Tkinter-Aufruf hier: nur Ergebnis ablegen.
        try:
            self._beendigung = self._bridge.beenden()
        except BaseException as e:                                         # noqa: BLE001 – an den Hauptthread
            self._beenden_fehler = e
        self._beenden_fertig.set()

    def _beenden_pruefen(self):
        if not self._beenden_fertig.is_set():
            self.root.after(self._nachfrage_ms, self._beenden_pruefen)
            return
        ok = self._beenden_fehler is None and bool(getattr(self._beendigung, "ok", False))
        if self._beenden_fehler is not None:
            log.error("Herunterfahren fehlgeschlagen: %s: %s", type(self._beenden_fehler).__name__,
                      self._beenden_fehler)
        for fehler in getattr(self._beendigung, "fehler", ()) or ():
            log.error("Herunterfahren: %s", fehler)
        self.exit_code = 0 if ok and not self.unerwartet else 1
        self._schliessen()

    def _schliessen(self):
        if self.phase != STARTFEHLER:
            self.phase = FERTIG
        self.uebernahme.anhalten()                                         # vor destroy: keine Rückrufe danach
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    @property
    def beenden_laeuft(self):
        return self._beenden_angefordert and not self._beenden_fertig.is_set()

    def _rueckruf_fehler(self, typ, wert, verlauf):
        """Ausnahme in einem Tk-Rückruf: protokollieren; die Ereignisschleife läuft weiter."""
        log.error("Fehler in der Oberfläche", exc_info=(typ, wert, verlauf))

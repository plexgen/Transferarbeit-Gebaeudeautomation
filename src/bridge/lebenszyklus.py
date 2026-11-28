"""
Lebenszyklus der Bridge, Etappe AP7.4e-4b (Detailkonzept AP7.0c, Kapitel 8.2, 8.3; Leseanalyse AP7.4e-4,
Entscheide D1–D7; R8).

Die Klasse Bridge baut die vorhandenen Komponenten auf, startet sie in einer sicheren Reihenfolge, betreibt den
Wartungszyklus und fährt alles kontrolliert herunter. Argumente, Signale, Exit-Codes und der Programmeinstieg
folgen in AP7.4e-4c; hier werden Startfehler unverändert an den Aufrufer weitergegeben.

Start (starten()):
     1. Konfiguration (BridgeKonfiguration) und Teamordner sind vom Aufrufer geprüft.
     2. Logging (D7: bridge.log im Teamordner, rotierend 5 × 1 MB) und Diagnose (Ausgabe ins Logging).
     3. xknx-Version prüfen (KnxVersionFehler), bevor irgendeine Komponente gestartet wird.
     4. Eine gemeinsame monotone Uhr für alle Komponenten (R8; Standard time.monotonic).
     5. Bereitstellungs-Engine (leer) und AktiveKonfiguration.
     6. Aktive Konfiguration laden; fehlt sie oder ist sie ungültig: ohne Zuordnungen, mit Meldung.
     7. MappingEngine mit der geladenen Tabelle.
     8. Sendewerk (gleiche Tabelle, R2) und dessen Startmeldungen.
     9. Vermittler, Konfiguration anbinden (P1).
    10. KnxKanal erzeugen und starten (eigener Thread; verbindet im Hintergrund).
    11. KNX-Ereignis-Weiche: zunächst nur Diagnose (D6).
    12. MqttKanal mit der KNX-Schleife (verbindungs_timeout 5 s, D4).
    13. Vermittler an beide Kanäle anschliessen.
    14. Weiche auf den Vermittler umschalten (eine Zuweisung, kein Zwischenzustand).
    15. MQTT-Abos auf die sendenden Topics setzen (vor der ersten Verbindung).
    16. Tick und Wartungszyklus (D2: jede Sekunde, ohne Nachholen) in der KNX-Schleife starten.
    17. MQTT-Kanal starten.
Scheitert ein Schritt, werden nur die bereits vorhandenen Komponenten aufgeräumt; der Fehler wird weitergegeben.

Herunterfahren (beenden(), genau einmal; weitere oder gleichzeitige Aufrufe liefern dasselbe Ergebnis):
    1. vermittler.stoppen()             keine neuen Wechsel, wartende abgebrochen, Tick beendet
    2. vermittler.wechsel_abwarten()    laufenden Wechsel mit Frist abwarten (im Aufrufer-Thread, nie in der Schleife)
    3. Wartungszyklus abbrechen und dessen Ende abwarten
    4. in der KNX-Schleife: sendewerk.beenden(), letzte vermittler.wartung(), diagnose.abschliessen()
    5. mqtt_kanal.beenden()
    6. knx_kanal.beenden(10 s, D5)      zuletzt, weil er die Schleife stellt; laufende Sendung wird abgeschlossen
    7. Logging abschliessen; Ergebnis (Beendigung) bereitstellen
Jeder Schritt ist einzeln geschützt; Fehler und Fristüberschreitungen werden gesammelt (ok=False, D3), die
übrigen Schritte laufen trotzdem.

Threads: keine eigenen; es laufen nur der KNX-Thread, die MQTT-Threads (Paho, Erstverbindung) und der Worker des
Vermittlers. Wartungszyklus und Tick sind Aufgaben in der bestehenden KNX-Schleife.
"""

import asyncio
import logging
import logging.handlers
import threading
import time
from pathlib import Path

from common import mapping

from . import einstellungen
from .aktive_konfig import QUELLE_KEINE, AktiveKonfiguration
from .diagnose import FEHLER, HINWEIS, Diagnose
from .engine import EngineTabelle, MappingEngine
from .knx_kanal import KNX_PORT_STANDARD, XKNX_VERSION, KnxKanal, pruefe_xknx_version
from .knx_kanal import WIEDERHOLUNG_S as KNX_WIEDERHOLUNG_S
from .mqtt_kanal import WIEDERHOLUNG_S as MQTT_WIEDERHOLUNG_S
from .mqtt_kanal import MqttKanal
from .sendewerk import Sendewerk
from .vermittler import WECHSEL_FRIST_S, Vermittler, naechster_tick, sendewerk_melder

log = logging.getLogger(__name__)

QUELLE = "Lebenszyklus"
WARTUNG_S = 1.0                       # D2
MQTT_VERBINDUNGS_TIMEOUT_S = 5        # D4
MQTT_STOPP_S = 5                      # Timeout für mqtt_kanal.beenden (MqttVerbindung.trennen)
KNX_STOPP_S = 10                      # D5
KNX_START_S = 5
WECHSEL_ABWARTEN_S = WECHSEL_FRIST_S + 2   # Worker wartet selbst höchstens WECHSEL_FRIST_S auf die Schleife
SCHLEIFE_S = 5                        # Frist für Aufträge an die KNX-Schleife beim Start und Beenden
LOGDATEI = "bridge.log"
LOG_MAX_BYTES = 1024 * 1024           # D7
LOG_ANZAHL = 5                        # D7: bridge.log + 4 Sicherungen

STARTSCHRITTE = ("logging", "diagnose", "xknx_version", "uhr", "bereitstellung", "aktive_konfiguration", "engine",
                 "sendewerk", "vermittler", "knx_kanal", "weiche_diagnose", "mqtt_kanal", "anschliessen",
                 "weiche_vermittler", "abos", "tick_wartung", "mqtt_start")
STOPPSCHRITTE = ("vermittler_stoppen", "wechsel_abwarten", "wartung_beenden", "sendewerk_beenden",
                 "mqtt_beenden", "knx_beenden", "logging")


class Beendigung:
    """Unveränderliches Ergebnis von Bridge.beenden(): ok nur, wenn alle Schritte ohne Fehler und Frist endeten."""
    __slots__ = ("ok", "fehler", "schritte", "zaehler", "wechsel_abgeschlossen")

    def __init__(self, *, ok, fehler, schritte, zaehler, wechsel_abgeschlossen):
        for name, wert in (("ok", bool(ok)), ("fehler", tuple(fehler)), ("schritte", tuple(schritte)),
                           ("zaehler", dict(zaehler) if zaehler else {}),
                           ("wechsel_abgeschlossen", wechsel_abgeschlossen)):
            object.__setattr__(self, name, wert)

    def __setattr__(self, name, wert):
        raise AttributeError("Beendigung ist unveränderlich.")

    def __repr__(self):
        return f"Beendigung(ok={self.ok}, fehler={self.fehler!r})"


class Bridge:
    """
    Lebenszyklus einer Bridge (ein Team).

    konfiguration: geprüfte BridgeKonfiguration; ordner: geprüfter Teamordner (bridge.json,
    aktive_konfiguration.json, bridge.log). hinweise: Hinweise aus dem Laden der Einstellungen (z. B. startabfrage).
    Einspeisbar für Tests: uhr (monoton), schlafen (asyncio-kompatibel), xknx_fabrik, client_klasse, xknx_version,
    Wiederholungs- und Zeitfristen, logdatei (False = keine Datei).
    """

    def __init__(self, konfiguration, ordner, *, hinweise=(), uhr=time.monotonic, schlafen=asyncio.sleep,
                 xknx_fabrik=None, client_klasse=None, xknx_version=XKNX_VERSION,
                 knx_wiederholung_s=KNX_WIEDERHOLUNG_S, mqtt_wiederholung_s=MQTT_WIEDERHOLUNG_S,
                 mqtt_verbindungs_timeout=MQTT_VERBINDUNGS_TIMEOUT_S, mqtt_stopp_s=MQTT_STOPP_S,
                 knx_stopp_s=KNX_STOPP_S, knx_start_s=KNX_START_S, wechsel_abwarten_s=WECHSEL_ABWARTEN_S,
                 schleife_s=SCHLEIFE_S, wartung_s=WARTUNG_S, logdatei=None):
        if not callable(uhr) or not callable(schlafen):
            raise TypeError("uhr und schlafen müssen aufrufbar sein.")
        self.konfiguration = konfiguration
        self.ordner = Path(ordner)
        self._hinweise = tuple(hinweise)
        self.uhr = uhr                                     # die einzige Zeitfunktion (R8)
        self._schlafen = schlafen
        self._xknx_fabrik = xknx_fabrik
        self._client_klasse = client_klasse
        self._xknx_version = xknx_version
        self._knx_wiederholung = knx_wiederholung_s
        self._mqtt_wiederholung = mqtt_wiederholung_s
        self._mqtt_timeout = mqtt_verbindungs_timeout
        self._mqtt_stopp = mqtt_stopp_s
        self._knx_stopp = knx_stopp_s
        self._knx_start = knx_start_s
        self._wechsel_abwarten = wechsel_abwarten_s
        self._schleife_s = schleife_s
        self._wartung_s = wartung_s
        self._logdatei = (self.ordner / LOGDATEI) if logdatei is None else logdatei
        self._log_handler = None
        # Komponenten (None = nicht erzeugt); Reihenfolge der Erzeugung in self.schritte
        self.diagnose = self.bereitstellung = self.aktive_konfig = self.engine = None
        self.sendewerk = self.vermittler = self.knx = self.mqtt = None
        self.start_uebernahme = None
        self._weiche_ziel = None                           # None: nur Diagnose; sonst der Vermittler
        self._angeschlossen = False
        self._wartung_aufgabe = None
        self.wartungen = 0
        self.wartungen_uebersprungen = 0
        self.wartung_fehler = 0
        self._schritte = []
        self._gestartet = False
        self._beenden_sperre = threading.Lock()
        self._beendigung = None

    # ------------------------------------------------------------------
    # Abfragen
    # ------------------------------------------------------------------

    @property
    def schritte(self):
        """Ausgeführte Start- und Stoppschritte in ihrer Reihenfolge."""
        return tuple(self._schritte)

    @property
    def laeuft(self):
        """Gestartet, noch nicht beendet und der KNX-Thread lebt."""
        return self._gestartet and self._beendigung is None and self.knx is not None and self.knx.laeuft

    @property
    def beendigung(self):
        return self._beendigung

    @property
    def wartung_aktiv(self):
        aufgabe = self._wartung_aufgabe
        return aufgabe is not None and not aufgabe.done()

    # ------------------------------------------------------------------
    # Start
    # ------------------------------------------------------------------

    def starten(self):
        """Startet alle Komponenten (Reihenfolge siehe Modulbeschreibung). Ein Fehler wird nach dem Aufräumen weitergegeben."""
        if self._gestartet or self._schritte:
            raise RuntimeError("Die Bridge wurde bereits gestartet.")
        try:
            self._starten()
        except BaseException:
            self.beenden()                                 # nur Vorhandenes; Fehler des Starts bleibt massgebend
            raise
        self._gestartet = True

    def _starten(self):
        k = self.konfiguration
        self._logging_einrichten()
        self._schritt("logging")
        self.diagnose = Diagnose(uhr=self.uhr, ausgabe=_protokollieren, bekannte_pfade=(self.ordner,))
        self._schritt("diagnose")
        for text in self._hinweise:
            self.diagnose.eintragen(HINWEIS, QUELLE, text, zusammenfassen=False)
        pruefe_xknx_version(self._xknx_version)            # vor jedem Start einer Komponente
        self._schritt("xknx_version")
        uhr = self.uhr                                     # R8: genau diese Funktion für alle Komponenten
        self._schritt("uhr")
        leer = mapping.MappingKonfiguration(name=QUELLE_KEINE, team=k.team, zuordnungen=[])
        self.bereitstellung = MappingEngine(EngineTabelle.aus_konfiguration(leer))
        self.aktive_konfig = AktiveKonfiguration(einstellungen.pfad_aktive_konfig(k.team, self.ordner), k.team,
                                                 self.bereitstellung)
        self._schritt("bereitstellung")
        self.start_uebernahme = self.aktive_konfig.starten()
        self._uebernahme_melden(self.start_uebernahme)
        self._schritt("aktive_konfiguration")
        self.engine = MappingEngine(self.bereitstellung.tabelle)
        self._schritt("engine")
        self.sendewerk = Sendewerk(k.telegrammrate, k.warteschlange_max, k.gueltigkeit_s, uhr,
                                   tabelle=self.engine.tabelle, melden=sendewerk_melder(self.diagnose))
        for m in self.sendewerk.startmeldungen():
            self.diagnose.meldung(m, zusammenfassen=False)
        self._schritt("sendewerk")
        self.vermittler = Vermittler(self.engine, self.sendewerk, self.diagnose, uhr=uhr, schlafen=self._schlafen)
        self.vermittler.konfiguration_anbinden(self.aktive_konfig, self.bereitstellung)
        self._schritt("vermittler")
        knx = KnxKanal(self.sendewerk, k.knx_host, k.knx_port or KNX_PORT_STANDARD, xknx_fabrik=self._xknx_fabrik,
                       ereignis=self._knx_weiche, wiederholung_s=self._knx_wiederholung, uhr=uhr,
                       xknx_version=self._xknx_version)
        self.knx = knx                                     # vor starten() registriert: wird sicher beendet
        knx.starten(self._knx_start)
        self._schritt("knx_kanal")
        self._weiche_ziel = None                           # Weiche: nur Diagnose
        self._schritt("weiche_diagnose")
        self.mqtt = MqttKanal(k.team, k.basis, k.broker, k.port, knx.loop, empfang=self.vermittler.mqtt_eingang,
                              zustand=self.vermittler.mqtt_zustand, client_klasse=self._client_klasse, uhr=uhr,
                              wiederholung_s=self._mqtt_wiederholung, verbindungs_timeout=self._mqtt_timeout)
        self._schritt("mqtt_kanal")
        self.vermittler.anschliessen(knx, self.mqtt)
        self._angeschlossen = True
        self._schritt("anschliessen")
        self._weiche_ziel = self.vermittler                # eine Zuweisung: ab jetzt Vermittler
        self._schritt("weiche_vermittler")
        self.mqtt.abos_setzen(self.engine.tabelle.sendende_topics)
        self._schritt("abos")
        self._in_schleife(self._tick_und_wartung_starten)
        self._schritt("tick_wartung")
        self.mqtt.starten()
        self._schritt("mqtt_start")
        self.diagnose.eintragen(HINWEIS, QUELLE, f"Bridge Team {k.team} gestartet.", zusammenfassen=False)

    def _uebernahme_melden(self, u):
        for text in u.hinweise:
            self.diagnose.eintragen(HINWEIS, QUELLE, text, gruppe="start_konfiguration")
        for text in u.fehler:
            self.diagnose.eintragen(FEHLER, QUELLE, text, gruppe="start_konfiguration")
        if u.ok:
            self.diagnose.eintragen(HINWEIS, QUELLE, f"Mapping-Konfiguration «{u.name}» aktiv ({u.anzahl} "
                                                     f"Zuordnungen).", zusammenfassen=False)

    # ------------------------------------------------------------------
    # KNX-Ereignis-Weiche (D6)
    # ------------------------------------------------------------------

    def _knx_weiche(self, ereignis):
        """Rückruf des KNX-Kanals (KNX-Schleife). Gibt nie eine Ausnahme an den Kanal weiter."""
        try:
            ziel = self._weiche_ziel
            if ziel is not None:
                ziel.knx_ereignis(ereignis)
            elif self.diagnose is not None:
                self.diagnose.knx_ereignis(ereignis)
        except Exception:                                  # noqa: BLE001 – darf die KNX-Schleife nie beenden
            log.exception("KNX-Ereignis konnte nicht verarbeitet werden")

    # ------------------------------------------------------------------
    # Tick und Wartung (D2) – in der KNX-Schleife
    # ------------------------------------------------------------------

    def _tick_und_wartung_starten(self):
        self.vermittler.tick_aktualisieren()
        self._wartung_aufgabe = asyncio.get_running_loop().create_task(self._wartungsablauf())

    async def _wartungsablauf(self):
        geplant = self.uhr() + self._wartung_s
        while True:
            warten = geplant - self.uhr()
            if warten > 0:
                await self._schlafen(warten)
            jetzt = self.uhr()
            try:
                self.vermittler.wartung()                  # schützt jeden eigenen Schritt (R1)
            except Exception:                              # noqa: BLE001 – Zyklus läuft weiter
                self.wartung_fehler += 1
                log.exception("Wartung fehlgeschlagen")
            self.wartungen += 1
            geplant, uebersprungen = naechster_tick(geplant, jetzt, self._wartung_s)
            self.wartungen_uebersprungen += uebersprungen

    def _wartung_beenden(self):
        aufgabe, self._wartung_aufgabe = self._wartung_aufgabe, None
        if aufgabe is None or aufgabe.done():
            return None
        aufgabe.cancel()
        return aufgabe

    # ------------------------------------------------------------------
    # Herunterfahren
    # ------------------------------------------------------------------

    def beenden(self):
        """Fährt die Bridge genau einmal kontrolliert herunter; weitere oder gleichzeitige Aufrufe: gleiches Ergebnis."""
        if self._in_knx_schleife():                         # würde auf die eigene Schleife warten
            raise RuntimeError("beenden() darf nicht aus der KNX-Schleife aufgerufen werden.")
        with self._beenden_sperre:
            if self._beendigung is None:
                self._beendigung = self._herunterfahren()
            return self._beendigung

    def _herunterfahren(self):
        fehler, zaehler, wechsel_ok = [], {}, None

        def schritt(name, funktion):
            try:
                ergebnis = funktion()
            except Exception as e:                         # noqa: BLE001 – übrige Schritte laufen weiter
                fehler.append(f"{name}: {type(e).__name__}: {e}")
                log.exception("Herunterfahren, Schritt %s fehlgeschlagen", name)
                ergebnis = None
            self._schritte.append(name)
            return ergebnis

        v, knx, mqtt = self.vermittler, self.knx, self.mqtt
        if v is not None:
            schritt("vermittler_stoppen", v.stoppen)
            wechsel_ok = schritt("wechsel_abwarten", lambda: v.wechsel_abwarten(self._wechsel_abwarten))
            if wechsel_ok is False:
                fehler.append(f"wechsel_abwarten: laufender Konfigurationswechsel innert {self._wechsel_abwarten} s "
                              f"nicht abgeschlossen")
        if self._schleife_laeuft():
            schritt("wartung_beenden", self._wartung_in_schleife_beenden)
        if self.sendewerk is not None:
            zaehler = schritt("sendewerk_beenden", self._sendewerk_beenden) or {}
        if mqtt is not None:
            ok = schritt("mqtt_beenden", lambda: mqtt.beenden(self._mqtt_stopp))
            if ok is False:
                fehler.append(f"mqtt_beenden: MQTT-Kanal innert {self._mqtt_stopp} s nicht sauber getrennt")
        if knx is not None:
            ok = schritt("knx_beenden", lambda: knx.beenden(self._knx_stopp))
            if ok is not None and ok is not True:
                fehler.append(f"knx_beenden: KNX-Thread innert {self._knx_stopp} s nicht beendet")
        if self.diagnose is not None:
            text = "Bridge beendet." if not fehler else f"Bridge beendet, {len(fehler)} Fehler beim Herunterfahren."
            try:
                self.diagnose.eintragen(HINWEIS if not fehler else FEHLER, QUELLE, text, zusammenfassen=False)
            except Exception:                              # noqa: BLE001
                log.exception("Abschlussmeldung fehlgeschlagen")
        schritt("logging", self._logging_abschliessen)
        return Beendigung(ok=not fehler, fehler=fehler, schritte=self._schritte, zaehler=zaehler,
                          wechsel_abgeschlossen=wechsel_ok)

    def _wartung_in_schleife_beenden(self):
        async def beenden():
            aufgabe = self._wartung_beenden()
            if aufgabe is not None:
                try:
                    await aufgabe
                except asyncio.CancelledError:
                    pass
        self._koroutine_in_schleife(beenden())

    def _sendewerk_beenden(self):
        def abschluss():
            zaehler = self.sendewerk.beenden()             # neue Befehle abgelehnt, wartende verworfen, Zählerstand
            if self._angeschlossen:
                self.vermittler.wartung()                  # letzte Übernahme der Zähler
            self.diagnose.abschliessen()
            return zaehler
        if self._schleife_laeuft():
            return self._in_schleife(abschluss)
        return abschluss()                                 # keine Schleife: niemand sonst greift auf das Sendewerk zu

    # ------------------------------------------------------------------
    # Hilfen
    # ------------------------------------------------------------------

    def _schritt(self, name):
        self._schritte.append(name)
        log.debug("Start: %s", name)

    def _in_knx_schleife(self):
        loop = getattr(self.knx, "loop", None)
        try:
            return loop is not None and asyncio.get_running_loop() is loop
        except RuntimeError:
            return False

    def _schleife_laeuft(self):
        loop = getattr(self.knx, "loop", None)
        return loop is not None and not loop.is_closed() and loop.is_running()

    def _in_schleife(self, funktion):
        """Führt funktion in der KNX-Schleife aus und wartet auf das Ergebnis (aus einem fremden Thread)."""
        async def lauf():
            return funktion()
        return self._koroutine_in_schleife(lauf())

    def _koroutine_in_schleife(self, koroutine):
        try:
            future = asyncio.run_coroutine_threadsafe(koroutine, self.knx.loop)
        except Exception:
            koroutine.close()
            raise
        return future.result(self._schleife_s)

    def _logging_einrichten(self):
        if not self._logdatei:
            return
        handler = logging.handlers.RotatingFileHandler(self._logdatei, maxBytes=LOG_MAX_BYTES,
                                                       backupCount=LOG_ANZAHL - 1, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        logger = logging.getLogger("bridge")
        self._log_stufe_vorher = logger.level
        if logger.getEffectiveLevel() > logging.INFO:        # Hinweise der Diagnose (INFO) in die Datei
            logger.setLevel(logging.INFO)
        logger.addHandler(handler)
        self._log_handler = handler

    def _logging_abschliessen(self):
        handler, self._log_handler = self._log_handler, None
        if handler is not None:
            logger = logging.getLogger("bridge")
            logger.removeHandler(handler)
            logger.setLevel(self._log_stufe_vorher)
            handler.close()


def _protokollieren(eintrag):
    """Ausgabe der Diagnose ins Logging (ausserhalb der Diagnosesperre)."""
    stufe = logging.WARNING if eintrag.stufe == FEHLER else logging.INFO
    kontext = f" [{eintrag.kontext}]" if eintrag.kontext else ""
    log.log(stufe, "%s: %s%s", eintrag.quelle, eintrag.text, kontext)

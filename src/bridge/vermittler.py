"""
Vermittler der Bridge, Etappe AP7.4e-2 (Detailkonzept AP7.0c, Kapitel 4.2, 5, 6, 7.5.3; Leseanalyse AP7.4e-2,
Entscheide R1–R8).

Der Vermittler verbindet MQTT-Kanal, KNX-Kanal, Mapping-Engine, Sendewerk und Diagnose, ohne deren Aufgaben zu
übernehmen. Er arbeitet ausschliesslich in der KNX-Schleife; dort liefern beide Kanäle ihre Ereignisse ab
(MQTT-Kanal über loop.call_soon_threadsafe, KNX-Kanal direkt).

MQTT → KNX (mqtt_eingang):
    Tabelle t0 lesen → engine.mqtt_zu_knx(rel, payload, angenommen) → Tabelle erneut lesen; hat sie gewechselt,
    wird das ganze Ergebnis verworfen (E-7.4-7). Sonst die Einträge in Entstehungsreihenfolge:
    KnxBefehl → knx_kanal.annehmen(befehl, angenommen, tabelle=t0) (Ablehnungen meldet das Sendewerk selbst),
    MqttStatus → mqtt_kanal.status_melden, Meldung → Diagnose mit Kontext «Topic …», Gruppe «mqtt:<rel>».
    Erfolgreiche Eingänge werden nur gezählt (R5).
KNX → MQTT (knx_ereignis):
    Jedes Ereignis zuerst in die Diagnose (Monitor bzw. Protokoll). Nur «empfangen» geht an
    engine.knx_zu_mqtt; MqttStatus → mqtt_kanal.status_melden, Meldung → Diagnose mit Kontext «GA …, Quelle …»,
    Gruppe «knx:<ga>». Ein KnxBefehl in einem KNX-Ergebnis wird nie übergeben, sondern verworfen und gemeldet (S3).
Zustände (mqtt_zustand): unverändert an die Diagnose (R3).
wartung(): Zähler von Vermittler, Sendewerk und Kanälen in die Diagnose übernehmen, fällige Zusammenfassungen
    ausgeben; ohne eigenen Takt (R6, Takt in AP7.4e-4).

Robustheit (R1): Kein Einstieg gibt eine Ausnahme an den Aufrufer (Kanal, xknx, Sendewerk) weiter. Jede
Ausnahme wird gezählt (rueckruf_fehler) und als FEHLER mit Kontext protokolliert; ein fehlerhafter Eintrag
verhindert die übrigen Einträge desselben Ergebnisses und nachfolgende Ereignisse nicht. Ausnahme: Aufrufe
ausserhalb der KNX-Schleife sind ein Programmierfehler und lösen RuntimeError aus.

Konfigurationswechsel (AP7.4e-3; P1, E15 Option A, Atomarität innerhalb der Bridge):
    konfiguration_uebernehmen(datei) liefert ein concurrent.futures.Future mit einem Wechselergebnis.
    1. Worker (ein einziger Thread, ThreadPoolExecutor mit max_workers=1; Wechsel laufen nacheinander):
       Vorbedingungen prüfen (angeschlossen, nicht gestoppt, KNX-Schleife läuft, Sendewerk vorhanden, nicht beendet
       und mit der Tabelle der Engine, MQTT-Kanal mit aufrufbarem abos_setzen). Erst dann
       AktiveKonfiguration.uebernehmen() mit der Bereitstellungs-Engine (prüfen, Tabelle bauen, atomar speichern,
       in der Bereitstellung aktivieren; AP7.3 unverändert). Danach aus der neuen Tabelle die sendenden Topics und
       den Tick-Bedarf bestimmen und den Wechselzeitpunkt (Uhr) festhalten.
    2. KNX-Schleife, ein einziger Aufruf ohne await: Engine-Tabelle ersetzen, Sendewerk.konfigwechsel (gleiche
       Referenz), KNX-Kanal wecken, MQTT-Abos setzen, Tick ein/aus. Kein anderes Ereignis, kein Tick und keine
       MQTT-Verarbeitung kann dazwischen laufen.
    Zustandsmodell Worker ↔ Schleife (ein concurrent.futures.Future je Auftrag, dessen Übergänge intern gesperrt
    sind): AUSSTEHEND → LAUFEND (Schleife: set_running_or_notify_cancel() gelingt; erst dann wird umgeschaltet) →
    FERTIG (Ergebnis); oder AUSSTEHEND → ABGEBROCHEN (Worker nach Ablauf der Frist: cancel() gelingt; der Auftrag
    wird nie mehr aktiviert). Gelingt cancel() nicht, läuft der Auftrag bereits und der Worker wartet auf dessen
    Ergebnis. Damit kann ein als «nicht aktiviert» gemeldeter Wechsel nie nachträglich aktiv werden.
    Fehler vor dem Speichern lassen alles unverändert. Fehler nach dem Speichern, aber vor der Umschaltung von
    Engine und Sendewerk werden eindeutig als TEXT_UNVOLLSTAENDIG gemeldet. Nach der Umschaltung gilt aktiv=True
    fest; Wecken, Abos und Tick werden einzeln geprüft (ok nur, wenn alle gelingen); Diagnosefehler ändern den
    Status nie. Scheitern die Abos (Broker-Grenze, asynchron), bleiben Engine und Sendewerk auf
    der neuen Konfiguration; der Sollstand wird gemerkt und bei jeder wartung() erneut gesetzt.
    MQTT-Nachrichten mit angenommen ≤ Wechselzeitpunkt werden nach dem Wechsel verworfen und gezählt; der
    Tabellenvergleich (E-7.4-7) und die Prüfung im Sendewerk bleiben bestehen.
    Gespeichert und aktiv (AP7.4f-4a/4b, M2): konfiguration_anbinden() übergibt der AktiveKonfiguration die
    laufende Engine (aktivierung_extern); deren aktiv folgt damit der Tabelle, mit der die laufende Engine arbeitet,
    ohne eigenen Bestätigungsschritt. AktiveKonfiguration.aktiv nennt so nie eine nur gespeicherte Konfiguration.
    konfigurationsstand unterscheidet «gespeichert, aber nicht aktiv», «aktiv, aber nicht vollständig»,
    «vollständig» und «inkonsistent» (laufende Tabelle unbekannt; dann auch ok=False im Wechselergebnis).
Tick (AP7.4e-3; E-7.4-12a): eine Aufgabe in der KNX-Schleife ruft engine.tick alle 100 ms auf, nur solange die
    Tabelle Bausteine enthält. Verspätete Takte werden übersprungen (kein Nachholen); Ausgaben laufen wie MQTT → KNX
    mit Tabellenvergleich; S3/Option B erzwingt die Engine.

Threads: Worker nur für die Vorbereitung des Wechsels; keine eigenen Sperren. Von aussen dürfen abbild(),
zaehler, konfiguration_uebernehmen() und stoppen() aufgerufen werden, ab AP7.5b auch aktive_konfiguration() (lesend).
Voraussetzungen (R2, R8): Das Sendewerk arbeitet mit derselben Engine-Tabelle wie die Engine
(sendewerk.tabelle is engine.tabelle) und mit derselben Uhr (time.monotonic) wie der MQTT-Kanal; die Uhr des
Vermittlers (Tick, Wechselzeitpunkt) ist dieselbe. Die Verdrahtung im Betrieb folgt in AP7.4e-4.
Keine festen Gruppenadressen, Topics oder Teamnummern.
"""

import asyncio
import concurrent.futures
import logging
import time

from .engine import FEHLER, HINWEIS, KnxBefehl, MappingEngine, Meldung, MqttStatus

log = logging.getLogger(__name__)

QUELLE = "Vermittler"
EMPFANGEN = "empfangen"               # KnxEreignis.art (knx_kanal.EMPFANGEN), ohne Import des KNX-Kanals
TICK_S = 0.1                          # Tick-Intervall (E-7.4-12a)
WECHSEL_FRIST_S = 10                  # Frist für die Bestätigung des Wechsels aus der KNX-Schleife
TEXT_UNVOLLSTAENDIG = "Gespeichert, aber nicht vollständig aktiv; nach Neustart geladen."
STAND_GESPEICHERT_NICHT_AKTIV = "gespeichert_nicht_aktiv"   # Vermittler.konfigurationsstand (M2)
STAND_AKTIV_UNVOLLSTAENDIG = "aktiv_unvollstaendig"
STAND_VOLLSTAENDIG = "vollstaendig"
STAND_INKONSISTENT = "inkonsistent"
TEXT_INKONSISTENT = ("Laufende Engine-Tabelle in der aktiven Konfiguration unbekannt (verletzte Invariante); "
                     "die aktive Konfiguration ist nicht bestimmbar.")

ZAEHLER = ("mqtt_eingaenge", "befehle_erzeugt", "befehle_abgelehnt", "status_gemeldet", "status_fehlgeschlagen",
           "engine_meldungen", "knx_empfangen", "verworfen_tabellenwechsel", "s3_verworfen", "rueckruf_fehler",
           "konfigwechsel", "konfigwechsel_abgelehnt", "konfigwechsel_unvollstaendig", "verworfen_vor_wechsel",
           "abo_fehler", "abo_wiederholt", "ticks", "ticks_uebersprungen", "konfigwechsel_verfallen",
           "tick_fehler")


class Wechselergebnis:
    """
    Unveränderliches Ergebnis eines Konfigurationswechsels.
    ok: alle Aktivierungsschritte gelungen (Engine, Sendewerk, Wecken, Abos, Tick).
    aktiv: Engine und Sendewerk arbeiten mit der neuen Tabelle (auch wenn spätere Schritte scheiterten).
    gespeichert: AktiveKonfiguration.uebernehmen() war erfolgreich (E15; nach Neustart geladen).
    abos_vollstaendig: der MQTT-Kanal hat den Abo-Sollstand ohne Fehler übernommen (abos_setzen); das sagt nichts
    darüber, wann der Broker die Änderung wirksam macht (asynchron, nicht atomar).
    tick_korrekt: der Tick läuft genau dann, wenn die Tabelle Bausteine enthält.
    """
    __slots__ = ("ok", "aktiv", "gespeichert", "abos_vollstaendig", "tick_korrekt", "fehler", "hinweise",
                 "uebernahme")

    def __init__(self, *, ok, aktiv, gespeichert, abos_vollstaendig, tick_korrekt=True, fehler=(), hinweise=(),
                 uebernahme=None):
        for name, wert in (("ok", bool(ok)), ("aktiv", bool(aktiv)), ("gespeichert", bool(gespeichert)),
                           ("abos_vollstaendig", bool(abos_vollstaendig)), ("tick_korrekt", bool(tick_korrekt)),
                           ("fehler", tuple(fehler)), ("hinweise", tuple(hinweise)), ("uebernahme", uebernahme)):
            object.__setattr__(self, name, wert)

    def __setattr__(self, name, wert):
        raise AttributeError("Wechselergebnis ist unveränderlich.")

    def __repr__(self):
        return (f"Wechselergebnis(ok={self.ok}, aktiv={self.aktiv}, gespeichert={self.gespeichert}, "
                f"abos_vollstaendig={self.abos_vollstaendig}, tick_korrekt={self.tick_korrekt}, "
                f"fehler={self.fehler!r})")


class KonfigurationsAbbild:
    """
    Unveränderliches, lesendes Abbild der tatsächlich aktiven Konfiguration für die Oberfläche (AP7.5b).
    konfiguration: eigene Kopie der laufenden MappingKonfiguration (AktiveKonfiguration.aktiv) oder None;
    herkunft: eigene Kopie der Herkunft oder None; bekannt: False bei unbekannter laufender Tabelle;
    stand: Vermittler.konfigurationsstand (STAND_*). Änderungen an den Kopien wirken nie auf die Bridge.
    """
    __slots__ = ("konfiguration", "herkunft", "bekannt", "stand")

    def __init__(self, *, konfiguration, herkunft, bekannt, stand):
        for name, wert in (("konfiguration", konfiguration), ("herkunft", herkunft), ("bekannt", bool(bekannt)),
                           ("stand", stand)):
            object.__setattr__(self, name, wert)

    def __setattr__(self, name, wert):
        raise AttributeError("KonfigurationsAbbild ist unveränderlich.")

    def __repr__(self):
        name = getattr(self.konfiguration, "name", None)
        return f"KonfigurationsAbbild(name={name!r}, bekannt={self.bekannt}, stand={self.stand!r})"


def _beispiele(topics_, anzahl=5):
    """Bis zu «anzahl» relative Topics für eine Diagnosemeldung."""
    if not topics_:
        return ""
    mehr = " …" if len(topics_) > anzahl else ""
    return ": " + ", ".join(topics_[:anzahl]) + mehr


def naechster_tick(geplant, jetzt, intervall=TICK_S):
    """
    Nächster Tick-Zeitpunkt nach einem Tick, der für «geplant» vorgesehen war und um «jetzt» lief:
    der kleinste Rasterpunkt geplant + n·intervall (n ≥ 1) nach jetzt. Rückgabe (naechster, übersprungen);
    verpasste Rasterpunkte werden nicht nachgeholt.
    """
    n = max(1, int((jetzt - geplant) // intervall) + 1)
    return geplant + n * intervall, n - 1


def sendewerk_melder(diagnose):
    """
    Ausnahmefester Rückruf für Sendewerk(…, melden=…): Meldungen des Sendewerks unverändert und einzeln in die
    Diagnose (sie sind dort bereits zusammengefasst). Ein Fehler der Diagnose erreicht das Sendewerk nicht.
    """
    def melden(meldung):
        try:
            diagnose.meldung(meldung, zusammenfassen=False)
        except Exception:                                  # noqa: BLE001 – darf das Sendewerk nie unterbrechen
            log.exception("Meldung des Sendewerks konnte nicht in die Diagnose übernommen werden")
    return melden


class Vermittler:
    """
    Vermittelt die Datenflüsse zwischen den Kanälen, der Engine, dem Sendewerk und der Diagnose.

    Verwendung: Vermittler(engine, sendewerk, diagnose) erzeugen, die Kanäle mit dessen Rückrufen
    (knx_ereignis; empfang=mqtt_eingang, zustand=mqtt_zustand) erzeugen und mit anschliessen() verbinden.
    """

    def __init__(self, engine, sendewerk, diagnose, *, uhr=time.monotonic, schlafen=asyncio.sleep):
        if not callable(uhr) or not callable(schlafen):
            raise TypeError("uhr und schlafen müssen aufrufbar sein.")
        if not isinstance(engine, MappingEngine):
            raise TypeError("Erwartet wird eine MappingEngine.")
        if diagnose is None or sendewerk is None:
            raise TypeError("Sendewerk und Diagnose sind erforderlich.")
        if getattr(sendewerk, "tabelle", None) is not engine.tabelle:
            raise ValueError("Das Sendewerk muss mit der aktuellen Engine-Tabelle erzeugt werden "
                             "(sendewerk.tabelle is engine.tabelle); sonst würde jeder Befehl als "
                             "Konfigurationswechsel verworfen (R2).")
        self._engine = engine
        self._sendewerk = sendewerk
        self._diagnose = diagnose
        self._knx = None
        self._mqtt = None
        self._zaehler = dict.fromkeys(ZAEHLER, 0)
        self._uhr = uhr
        self._schlafen = schlafen
        self._aktive_konfig = None
        self._bereitstellung = None
        self._worker = None
        self._offene_wechsel = set()      # Futures eingereichter, noch nicht abgeschlossener Wechsel
        self._gestoppt = False
        self._wechsel_grenze = None       # Zeitpunkt des letzten Wechselauftrags (Uhr)
        self._abo_soll = None             # Sollstand der Abos, solange nicht vollständig gesetzt
        self._tick_aufgabe = None

    # ------------------------------------------------------------------
    # Verbinden und Abfragen
    # ------------------------------------------------------------------

    def anschliessen(self, knx_kanal, mqtt_kanal):
        """Verbindet die Kanäle (einmalig). Der KNX-Kanal stellt die Schleife (loop), in der alles läuft."""
        if self._knx is not None:
            raise RuntimeError("Der Vermittler ist bereits angeschlossen.")
        if knx_kanal is None or mqtt_kanal is None:
            raise TypeError("KNX- und MQTT-Kanal sind erforderlich.")
        self._knx, self._mqtt = knx_kanal, mqtt_kanal

    @property
    def zaehler(self):
        """Kopie der Vermittler-Zähler (Momentaufnahme; konsistent mit den übrigen Komponenten über abbild())."""
        return dict(self._zaehler)

    def abbild(self):
        """Thread-sicheres Abbild der Diagnose (Werte der Komponenten Stand der letzten wartung())."""
        return self._diagnose.abbild()

    def aktive_konfiguration(self):
        """
        Lesend, aus jedem Thread (AP7.5b): KonfigurationsAbbild der tatsächlich aktiven Konfiguration mit eigenen
        Kopien, oder None, solange keine Konfiguration angebunden ist. Ändert nichts am Zustand der Bridge.
        """
        ak = self._aktive_konfig
        if ak is None:
            return None
        konfiguration = getattr(ak, "aktiv", None)                    # AktiveKonfiguration liefert bereits Kopien
        herkunft = getattr(ak, "herkunft", None)
        return KonfigurationsAbbild(konfiguration=konfiguration,
                                    herkunft=dict(herkunft) if isinstance(herkunft, dict) else None,
                                    bekannt=self._aktiv_bekannt(), stand=self.konfigurationsstand)

    # ------------------------------------------------------------------
    # Rückrufe (nur in der KNX-Schleife)
    # ------------------------------------------------------------------

    def mqtt_eingang(self, eingang):
        """Rückruf empfang des MQTT-Kanals (MqttEingang)."""
        self._pruefe_schleife()
        self._sicher("MQTT-Eingang", self._kontext_mqtt(eingang), self._mqtt_verarbeiten, eingang)

    def mqtt_zustand(self, zustand):
        """Rückruf zustand des MQTT-Kanals (MqttZustand): unverändert in die Diagnose (R3)."""
        self._pruefe_schleife()
        self._sicher("MQTT-Zustand", "", self._diagnose.mqtt_zustand, zustand)

    def knx_ereignis(self, ereignis):
        """Rückruf ereignis des KNX-Kanals (KnxEreignis)."""
        self._pruefe_schleife()
        kontext = self._kontext_knx(ereignis)
        self._sicher("KNX-Diagnose", kontext, self._diagnose.knx_ereignis, ereignis)
        if getattr(ereignis, "art", None) == EMPFANGEN:
            self._sicher("KNX-Eingang", kontext, self._knx_verarbeiten, ereignis, kontext)

    def wartung(self):
        """Zähler in die Diagnose übernehmen und fällige Zusammenfassungen ausgeben (ohne eigenen Takt, R6)."""
        self._pruefe_schleife()
        self._sicher("Wartung", "", self._diagnose.komponente, "vermittler", self._zaehler)
        self._sicher("Wartung", "", self._diagnose.komponente, "sendewerk", self._sendewerk.zaehler)
        self._sicher("Wartung", "", self._komponente_mqtt)
        self._sicher("Wartung", "", self._komponente_knx)
        if self._abo_soll is not None:                     # fehlgeschlagene Abo-Änderung erneut versuchen
            self._sicher("Wartung", "", self._abos_wiederholen)
        if not self.tick_korrekt:                          # fehlgeschlagene Tick-Umstellung erneut versuchen
            self._sicher("Wartung", "", self.tick_aktualisieren)
        self._sicher("Wartung", "", self._diagnose.fortschreiben)

    # ------------------------------------------------------------------
    # Verarbeitung
    # ------------------------------------------------------------------

    def _mqtt_verarbeiten(self, eingang):
        self._zaehler["mqtt_eingaenge"] += 1
        kontext = self._kontext_mqtt(eingang)
        grenze = self._wechsel_grenze
        if grenze is not None and eingang.angenommen <= grenze:
            # vor dem Wechselauftrag empfangen, danach verarbeitet: nie nach der neuen Konfiguration ausführen
            self._zaehler["verworfen_vor_wechsel"] += 1
            self._melden(HINWEIS, "Nachricht verworfen: vor dem Konfigurationswechsel empfangen.", kontext=kontext,
                         gruppe="vor_wechsel")
            return
        t0 = self._engine.tabelle
        ergebnis = self._engine.mqtt_zu_knx(eingang.rel, eingang.payload, eingang.angenommen)
        if self._engine.tabelle is not t0:                 # E-7.4-7: Konfiguration während des Aufrufs gewechselt
            self._zaehler["verworfen_tabellenwechsel"] += 1
            self._melden(HINWEIS, "Ergebnis verworfen: die Konfiguration wurde während der Verarbeitung "
                                  "gewechselt.", kontext=kontext, gruppe="tabellenwechsel")
            return
        self._ergebnis_verarbeiten(ergebnis, tabelle=t0, angenommen=eingang.angenommen, kontext=kontext,
                                   gruppe=f"mqtt:{eingang.rel}", aus_knx=False)

    def _knx_verarbeiten(self, ereignis, kontext):
        self._zaehler["knx_empfangen"] += 1
        ergebnis = self._engine.knx_zu_mqtt(ereignis.ga, ereignis.nutzdaten, ereignis.zeit)
        self._ergebnis_verarbeiten(ergebnis, tabelle=None, angenommen=None, kontext=kontext,
                                   gruppe=f"knx:{ereignis.ga}", aus_knx=True)

    def _ergebnis_verarbeiten(self, ergebnis, *, tabelle, angenommen, kontext, gruppe, aus_knx):
        """Einträge in Entstehungsreihenfolge; jeder einzeln geschützt."""
        for eintrag in ergebnis.eintraege:
            self._sicher("Ergebnis", kontext, self._eintrag_verarbeiten, eintrag, tabelle, angenommen, kontext,
                         gruppe, aus_knx)

    def _eintrag_verarbeiten(self, eintrag, tabelle, angenommen, kontext, gruppe, aus_knx):
        if isinstance(eintrag, KnxBefehl):
            if aus_knx:                                    # S3: nie ein Befehl aus einem KNX-Ereignis
                self._zaehler["s3_verworfen"] += 1
                self._melden(FEHLER, f"KnxBefehl an {eintrag.ga} aus einem KNX-Ereignis verworfen "
                                     f"(Rückkopplungsschutz S3).", kontext=kontext, gruppe="s3")
            else:
                self._befehl_uebergeben(eintrag, angenommen, tabelle)
        elif isinstance(eintrag, MqttStatus):
            self._status_senden(eintrag, kontext)
        elif isinstance(eintrag, Meldung):
            self._zaehler["engine_meldungen"] += 1
            self._diagnose.meldung(eintrag, gruppe=gruppe, kontext=kontext)
        else:
            raise TypeError(f"Unbekannter Eintrag im Ergebnis: {type(eintrag).__name__}")

    def _befehl_uebergeben(self, befehl, angenommen, tabelle):
        self._zaehler["befehle_erzeugt"] += 1
        if not self._knx.annehmen(befehl, angenommen=angenommen, tabelle=tabelle):
            self._zaehler["befehle_abgelehnt"] += 1        # gemeldet hat das Sendewerk (keine Doppelmeldung)

    def _status_senden(self, status, kontext):
        if self._mqtt.status_melden(status):
            self._zaehler["status_gemeldet"] += 1
            return
        self._zaehler["status_fehlgeschlagen"] += 1
        self._melden(FEHLER, f"Status «{status.text}» für «{status.topic_relativ}» konnte nicht an MQTT übergeben "
                             f"werden.", kontext=kontext, gruppe=f"status:{status.topic_relativ}")

    def _komponente_mqtt(self):
        if self._mqtt is not None:
            self._diagnose.komponente("mqtt", self._mqtt.zaehler)

    def _komponente_knx(self):
        if self._knx is not None:
            self._diagnose.komponente("knx", {"verbunden": bool(getattr(self._knx, "verbunden", False)),
                                              "versuche": int(getattr(self._knx, "versuche", 0)),
                                              "verbindungen": int(getattr(self._knx, "verbindungen", 0))})

    # ------------------------------------------------------------------
    # Konfigurationswechsel (AP7.4e-3)
    # ------------------------------------------------------------------

    def konfiguration_anbinden(self, aktive_konfig, bereitstellung):
        """
        Bindet AktiveKonfiguration und die Bereitstellungs-Engine (P1) an. aktive_konfig muss mit genau dieser
        Bereitstellungs-Engine erzeugt sein; sie beginnt mit derselben Tabelle wie die Engine des Vermittlers.
        """
        if self._aktive_konfig is not None:
            raise RuntimeError("Die Konfiguration ist bereits angebunden.")
        if not callable(getattr(aktive_konfig, "uebernehmen", None)):
            raise TypeError("Erwartet wird eine AktiveKonfiguration (Methode uebernehmen).")
        if not isinstance(bereitstellung, MappingEngine):
            raise TypeError("Die Bereitstellung muss eine MappingEngine sein.")
        if bereitstellung is self._engine:
            raise ValueError("Die Bereitstellungs-Engine muss von der Engine des Vermittlers getrennt sein (P1).")
        if bereitstellung.tabelle is not self._engine.tabelle:
            raise ValueError("Bereitstellung und Engine müssen mit derselben Tabelle beginnen.")
        extern = getattr(aktive_konfig, "aktivierung_extern", None)
        if callable(extern):                               # M2: «aktiv» folgt der Tabelle der laufenden Engine
            extern(self._engine)
        self._aktive_konfig, self._bereitstellung = aktive_konfig, bereitstellung
        self._worker = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix="konfig-wechsel")

    def konfiguration_uebernehmen(self, datei):
        """
        Neue Mapping-Datei übernehmen (aus jedem Thread). Rückgabe: concurrent.futures.Future mit Wechselergebnis.
        Die Vorbereitung läuft im Worker, die Umschaltung als ein Aufruf in der KNX-Schleife.
        """
        worker = self._worker
        if worker is None or self._gestoppt:
            grund = ("Der Vermittler ist gestoppt; es werden keine Konfigurationswechsel mehr angenommen."
                     if self._gestoppt else "Die Konfiguration ist nicht angebunden.")
            return self._erledigt(self._abgelehnt(grund))
        try:
            future = worker.submit(self._wechsel_durchfuehren, datei)
            self._offene_wechsel.add(future)
            future.add_done_callback(self._offene_wechsel.discard)   # läuft sofort, falls schon abgeschlossen
            return future
        except RuntimeError:                               # Worker bereits geschlossen (stoppen)
            return self._erledigt(self._abgelehnt("Der Vermittler ist gestoppt; es werden keine "
                                                  "Konfigurationswechsel mehr angenommen."))

    def wechsel_abwarten(self, frist):
        """
        Wartet höchstens «frist» Sekunden, bis alle eingereichten Konfigurationswechsel abgeschlossen sind
        (erfolgreich, fehlgeschlagen oder durch stoppen() abgebrochen). True: keiner mehr offen; False: Frist
        abgelaufen oder kein eindeutiger Abschluss feststellbar. Aus jedem Thread erlaubt; in der KNX-Schleife
        selbst wird nicht gewartet (ein laufender Wechsel braucht diese Schleife), dort zählt nur der Moment.
        Das Warten verändert keinen Wechsel: Ergebnisse und Zustandsübergänge (AP7.4e-3) bleiben unberührt.
        """
        offen = self._offene_kopie()
        if offen is None:
            return False
        if not offen:
            return True
        if self._in_schleife():
            return all(f.done() for f in offen)
        try:
            _, nicht_fertig = concurrent.futures.wait(offen, timeout=max(0.0, float(frist)))
        except Exception:                                  # noqa: BLE001 – z. B. ungültige Frist
            return False
        return not nicht_fertig

    def _offene_kopie(self):
        """Momentaufnahme der offenen Wechsel; None, wenn sie nicht eindeutig gelesen werden kann."""
        for _ in range(100):
            try:
                return [f for f in tuple(self._offene_wechsel) if not f.done()]
            except RuntimeError:                           # Menge änderte sich während des Kopierens
                continue
        return None

    def stoppen(self):
        """
        Lehnt weitere Konfigurationswechsel ab (auch wartende) und beendet den Tick. Aus jedem Thread erlaubt;
        kein vollständiges Herunterfahren (AP7.4e-4).
        """
        self._gestoppt = True
        if self._worker is not None:
            self._worker.shutdown(wait=False, cancel_futures=True)
        loop = getattr(self._knx, "loop", None)
        if loop is None or loop.is_closed():
            return
        if self._in_schleife():
            self._tick_beenden()
        else:
            try:
                loop.call_soon_threadsafe(self._tick_beenden)
            except RuntimeError:                           # Schleife inzwischen beendet
                pass

    @property
    def gestoppt(self):
        return self._gestoppt

    @property
    def abos_vollstaendig(self):
        """
        True, wenn der MQTT-Kanal den letzten Abo-Sollstand ohne Fehler übernommen hat; False, solange eine
        Änderung aussteht (wird bei wartung() wiederholt). Keine Aussage über den Zustand beim Broker.
        """
        return self._abo_soll is None

    @property
    def tick_korrekt(self):
        """True, wenn der Tick genau dann läuft, wenn die aktuelle Tabelle Bausteine enthält (und nicht gestoppt)."""
        noetig = bool(self._engine.tabelle.baustein_namen) and not self._gestoppt
        return noetig == self.tick_aktiv

    @property
    def vollstaendig_aktiv(self):
        """Aktuelle Konfiguration vollständig in Betrieb: Abo-Sollstand übernommen und Tick passend."""
        return self.abos_vollstaendig and self.tick_korrekt

    @property
    def konfigurationsstand(self):
        """
        Stand der Konfiguration (M2, aus jedem Thread lesbar):
        STAND_INKONSISTENT – die laufende Engine arbeitet mit einer Tabelle, die die AktiveKonfiguration nicht kennt
        (verletzte Invariante; aktiv ist dann None, nie eine andere Konfiguration);
        STAND_GESPEICHERT_NICHT_AKTIV – die gespeicherte Konfiguration ist nicht die laufende (z. B. Umschaltung nach
        dem Speichern gescheitert, Frist, Stopp); STAND_AKTIV_UNVOLLSTAENDIG – gespeichert und laufend gleich, aber
        Abos oder Tick noch nicht umgesetzt; STAND_VOLLSTAENDIG – gleich und vollständig umgesetzt.
        """
        if not self._aktiv_bekannt():
            return STAND_INKONSISTENT
        if getattr(self._aktive_konfig, "gespeichert_ist_aktiv", True) is False:
            return STAND_GESPEICHERT_NICHT_AKTIV
        return STAND_VOLLSTAENDIG if self.vollstaendig_aktiv else STAND_AKTIV_UNVOLLSTAENDIG

    @property
    def tick_aktiv(self):
        return self._tick_aufgabe is not None and not self._tick_aufgabe.done()

    # --- Worker ---

    def _wechsel_durchfuehren(self, datei):
        name = getattr(datei, "name", None) or str(datei).replace("\\", "/").rsplit("/", 1)[-1]
        fehler = self._vorbedingungen()
        if fehler:
            return self._abgelehnt(*fehler, datei=name)
        uebernahme = self._aktive_konfig.uebernehmen(datei)   # E15: prüfen, bauen, speichern, bereitstellen
        if not uebernahme.ok:
            return self._abgelehnt(*uebernahme.fehler, datei=name, uebernahme=uebernahme)
        try:
            neu = self._bereitstellung.tabelle
            topics_soll = frozenset(neu.sendende_topics)
            tick_noetig = bool(neu.baustein_namen)
            loop = self._knx.loop
            auftrag = concurrent.futures.Future()          # AUSSTEHEND
            grenze = self._uhr()
            loop.call_soon_threadsafe(self._wechsel_anwenden, neu, topics_soll, tick_noetig, grenze, uebernahme,
                                      auftrag)
        except Exception as e:                             # noqa: BLE001 – nach dem Speichern, vor dem Einreihen
            return self._unvollstaendig(f"{type(e).__name__}: {e}", uebernahme)
        try:
            return auftrag.result(WECHSEL_FRIST_S)
        except TimeoutError:
            if auftrag.cancel():                           # AUSSTEHEND → ABGEBROCHEN: wird nie mehr aktiviert
                return self._unvollstaendig(f"keine Bestätigung aus der KNX-Schleife innert {WECHSEL_FRIST_S} s; "
                                            f"der Wechselauftrag wurde verworfen und wird nicht aktiviert",
                                            uebernahme)
            return auftrag.result()                        # bereits LAUFEND: läuft ohne await zu Ende

    def _vorbedingungen(self):
        fehler = []
        if self._gestoppt:
            fehler.append("Der Vermittler ist gestoppt.")
        if self._knx is None or self._mqtt is None:
            fehler.append("Der Vermittler ist nicht angeschlossen.")
        else:
            loop = getattr(self._knx, "loop", None)
            if loop is None or loop.is_closed() or not loop.is_running():
                fehler.append("Die KNX-Schleife läuft nicht.")
            if not callable(getattr(self._mqtt, "abos_setzen", None)):
                fehler.append("Der MQTT-Kanal kann keine Abos setzen.")
        werk = self._sendewerk
        if werk is None:
            fehler.append("Kein Sendewerk vorhanden.")
        elif getattr(werk, "beendet", False):
            fehler.append("Das Sendewerk ist beendet.")
        elif getattr(werk, "tabelle", None) is not self._engine.tabelle:
            fehler.append("Sendewerk und Engine arbeiten nicht mit derselben Tabelle (R2).")
        return fehler

    def _abgelehnt(self, *fehler, datei="", uebernahme=None):
        self._zaehler["konfigwechsel_abgelehnt"] += 1
        erster = fehler[0] if fehler else "unbekannter Grund"
        weitere = f" (insgesamt {len(fehler)} Fehler)" if len(fehler) > 1 else ""
        self._melden_sicher(FEHLER, f"Konfigurationswechsel abgelehnt, die bisherige Konfiguration bleibt aktiv und "
                                    f"gespeichert: {erster}{weitere}", kontext=f"Datei «{datei}»" if datei else "",
                            gruppe="konfigwechsel_abgelehnt")
        return Wechselergebnis(ok=False, aktiv=False, gespeichert=False, abos_vollstaendig=self.abos_vollstaendig,
                               fehler=fehler, uebernahme=uebernahme)

    def _unvollstaendig(self, grund, uebernahme, aktiv=False):
        self._zaehler["konfigwechsel_unvollstaendig"] += 1
        self._melden_sicher(FEHLER, f"{TEXT_UNVOLLSTAENDIG} Ursache: {grund}", gruppe="konfigwechsel_unvollstaendig")
        return Wechselergebnis(ok=False, aktiv=aktiv, gespeichert=True, abos_vollstaendig=self.abos_vollstaendig,
                               fehler=(TEXT_UNVOLLSTAENDIG, grund), hinweise=uebernahme.hinweise,
                               uebernahme=uebernahme)

    @staticmethod
    def _erledigt(wert):
        f = concurrent.futures.Future()
        f.set_result(wert)
        return f

    # --- KNX-Schleife: ein einziger Aufruf ohne await ---

    def _wechsel_anwenden(self, neu, topics_soll, tick_noetig, grenze, uebernahme, auftrag):
        if not auftrag.set_running_or_notify_cancel():     # ABGEBROCHEN (Frist): nie nachträglich aktivieren
            self._zaehler["konfigwechsel_verfallen"] += 1
            self._melden_sicher(HINWEIS, "Verspäteter Wechselauftrag verworfen (Frist abgelaufen); die neue "
                                         "Konfiguration wurde nicht aktiviert.", gruppe="konfigwechsel_verfallen")
            return
        try:                                               # LAUFEND: immer mit Ergebnis abschliessen
            ergebnis = self._wechsel_ausfuehren(neu, topics_soll, tick_noetig, grenze, uebernahme)
        except Exception as e:                             # noqa: BLE001 – nur unvorhergesehene Fehler
            ergebnis = self._unvollstaendig(f"{type(e).__name__}: {e}", uebernahme,
                                            aktiv=self._engine.tabelle is neu and self._sendewerk.tabelle is neu)
        auftrag.set_result(ergebnis)

    def _wechsel_ausfuehren(self, neu, topics_soll, tick_noetig, grenze, uebernahme):
        """Ein Aufruf in der KNX-Schleife ohne await; jeder Schritt mit eigener Fehlerbehandlung."""
        if self._gestoppt:
            return self._unvollstaendig("Der Vermittler wurde während des Wechsels gestoppt.", uebernahme)
        alt = self._engine.tabelle
        try:                                               # Schritte 1 und 2: Engine und Sendewerk gemeinsam
            self._engine.tabelle_ersetzen(neu)
            self._sendewerk.konfigwechsel(neu)
        except Exception as e:                             # noqa: BLE001
            self._engine.tabelle_ersetzen(alt)              # Engine nicht ohne Sendewerk umschalten
            return self._unvollstaendig(f"Umschaltung von Engine und Sendewerk fehlgeschlagen – "
                                        f"{type(e).__name__}: {e}", uebernahme)
        # Ab hier ist die neue Konfiguration aktiv; spätere Fehler ändern das nicht.
        self._wechsel_grenze = grenze
        self._zaehler["konfigwechsel"] += 1
        fehler = []
        if not self._aktiv_bekannt():                      # M2: verletzte Invariante, nie als Erfolg melden
            fehler.append(TEXT_INKONSISTENT)
        wecken = getattr(self._knx, "wecken", None)        # Schritt 3
        if callable(wecken):
            try:
                wecken()
            except Exception as e:                         # noqa: BLE001
                self._zaehler["rueckruf_fehler"] += 1
                fehler.append(f"KNX-Kanal nicht geweckt ({type(e).__name__}: {e}).")
        abos_ok = self._abos_setzen(topics_soll)            # Schritt 4
        if not abos_ok:
            fehler.append("MQTT-Abos nicht vollständig gesetzt; Wiederholung bei der Wartung.")
        tick_fehler = False
        try:                                               # Schritt 5
            self.tick_aktualisieren()
        except Exception as e:                             # noqa: BLE001
            tick_fehler = True
            self._zaehler["tick_fehler"] += 1
            fehler.append(f"Tick nicht umgestellt ({type(e).__name__}: {e}); Wiederholung bei der Wartung.")
        tick_ok = self.tick_korrekt
        if not tick_ok and not tick_fehler:
            fehler.append("Tick-Zustand passt nicht zum Bausteinbestand; Wiederholung bei der Wartung.")
        name = uebernahme.name or "?"
        if fehler:
            self._melden_sicher(FEHLER, f"Konfiguration «{name}» aktiv, aber nicht vollständig: {' '.join(fehler)}",
                                gruppe="konfigwechsel_teilweise")
        else:
            self._melden_sicher(HINWEIS, f"Konfiguration «{name}» aktiv ({len(topics_soll)} sendende Topics"
                                         f"{', Tick aktiv' if tick_noetig else ''}).", gruppe="konfigwechsel_aktiv")
        return Wechselergebnis(ok=not fehler, aktiv=True, gespeichert=True, abos_vollstaendig=abos_ok,
                               tick_korrekt=tick_ok, fehler=fehler, hinweise=uebernahme.hinweise,
                               uebernahme=uebernahme)

    def _aktiv_bekannt(self):
        """True, wenn die AktiveKonfiguration die laufende Tabelle kennt (ohne diese Angabe: True)."""
        try:
            return getattr(self._aktive_konfig, "aktiv_bekannt", True) is not False
        except Exception:                                  # noqa: BLE001 – nicht feststellbar: nicht bekannt
            log.exception("Vermittler: Stand der aktiven Konfiguration nicht lesbar")
            return False

    def _abos_setzen(self, topics_soll):
        """
        Abos auf den Sollstand setzen und das Ergebnis am öffentlichen Vertrag von MqttKanal prüfen:
        abos_setzen(soll) gibt (sorted(neu − alt), sorted(alt − neu)) zurück, Fehler als Ausnahme; die Eigenschaft
        abos ist danach der übernommene Stand. Vollständig ist der Stand nur, wenn der Kanal ohne Ausnahme
        zurückkehrt, der Rückgabewert exakt (sorted(soll − vorher), sorted(vorher − soll)) ist und abos
        danach exakt dem Soll gleicht. Sonst bleibt der volle Sollstand für die Wiederholung in wartung().
        Keine Aussage über den Broker.
        """
        soll = frozenset(topics_soll)
        try:
            vorher = self._kanal_abos()
            rueckgabe = self._mqtt.abos_setzen(soll)
        except Exception as e:                             # noqa: BLE001 – Broker-Grenze, siehe Modulbeschreibung
            return self._abo_fehler(soll, f"{type(e).__name__}: {e}")
        abweichung = self._abo_abweichung(soll, vorher, rueckgabe)
        if abweichung:
            return self._abo_fehler(soll, abweichung)
        self._abo_soll = None
        return True

    def _kanal_abos(self):
        """Öffentlich übernommener Abo-Stand des MQTT-Kanals als frozenset oder None (nicht lesbar)."""
        try:
            stand = self._mqtt.abos
            return frozenset(stand) if isinstance(stand, (set, frozenset)) else None
        except Exception:                                  # noqa: BLE001
            return None

    def _abo_abweichung(self, soll, vorher, rueckgabe):
        """Leerer Text, wenn der Kanal den Sollstand nachweislich vertragsgemäss übernommen hat; sonst die Abweichung."""
        nachher = self._kanal_abos()
        if vorher is None or nachher is None:
            return "der übernommene Abo-Stand des MQTT-Kanals ist nicht lesbar (Eigenschaft abos)"
        if nachher != soll:
            fehlend, zusaetzlich = sorted(soll - nachher), sorted(nachher - soll)
            return (f"übernommener Stand weicht vom Soll ab ({len(fehlend)} fehlend{_beispiele(fehlend)}, "
                    f"{len(zusaetzlich)} zusätzlich{_beispiele(zusaetzlich)})")
        erwartet = (sorted(soll - vorher), sorted(vorher - soll))      # Vertrag: (sorted(neu − alt), sorted(alt − neu))
        try:                                               # exakt: Typ, Reihenfolge und Doppel werden nicht verdeckt
            stimmt = bool(rueckgabe == erwartet)
        except Exception:                                  # noqa: BLE001 – nicht vergleichbare Rückgabe
            stimmt = False
        if not stimmt:
            return "Rückgabewert von abos_setzen entspricht nicht dem Unterschied zwischen bisherigem Stand und Soll"
        return ""

    def _abo_fehler(self, soll, grund):
        self._abo_soll = soll                              # immer der vollständige gewünschte Sollstand
        self._zaehler["abo_fehler"] += 1
        self._melden_sicher(FEHLER, f"MQTT-Abos nicht vollständig umgestellt ({grund}); Engine und Sendewerk arbeiten "
                                    f"mit der neuen Konfiguration. Neuer Versuch bei der Wartung.", gruppe="abos_fehler")
        return False

    def _abos_wiederholen(self):
        if self._abos_setzen(self._abo_soll):
            self._zaehler["abo_wiederholt"] += 1
            self._melden_sicher(HINWEIS, "MQTT-Abos nachträglich vollständig gesetzt.", gruppe="abos_gesetzt")

    # ------------------------------------------------------------------
    # Tick (AP7.4e-3)
    # ------------------------------------------------------------------

    def tick_aktualisieren(self):
        """Tick nach dem Bausteinbestand der aktuellen Tabelle ein- oder ausschalten (nur in der KNX-Schleife)."""
        self._pruefe_schleife()
        noetig = bool(self._engine.tabelle.baustein_namen) and not self._gestoppt
        if noetig and not self.tick_aktiv:
            self._tick_aufgabe = self._knx.loop.create_task(self._tick_ablauf())
        elif not noetig:
            self._tick_beenden()

    def _tick_beenden(self):
        aufgabe, self._tick_aufgabe = self._tick_aufgabe, None
        if aufgabe is not None and not aufgabe.done():
            aufgabe.cancel()

    async def _tick_ablauf(self):
        geplant = self._uhr() + TICK_S
        while not self._gestoppt:
            warten = geplant - self._uhr()
            if warten > 0:
                await self._schlafen(warten)
            if self._gestoppt:
                return
            jetzt = self._uhr()
            self._sicher("Tick", "Tick", self._tick_einmal, jetzt)
            geplant, uebersprungen = naechster_tick(geplant, jetzt)
            self._zaehler["ticks_uebersprungen"] += uebersprungen

    def _tick_einmal(self, jetzt):
        self._zaehler["ticks"] += 1
        t0 = self._engine.tabelle
        ergebnis = self._engine.tick(jetzt)
        if self._engine.tabelle is not t0:
            self._zaehler["verworfen_tabellenwechsel"] += 1
            self._melden(HINWEIS, "Tick-Ergebnis verworfen: die Konfiguration wurde während der Verarbeitung "
                                  "gewechselt.", kontext="Tick", gruppe="tabellenwechsel")
            return
        self._ergebnis_verarbeiten(ergebnis, tabelle=t0, angenommen=jetzt, kontext="Tick", gruppe="tick",
                                   aus_knx=False)

    # ------------------------------------------------------------------
    # Hilfen
    # ------------------------------------------------------------------

    def _melden_sicher(self, stufe, text, **kw):
        try:
            self._melden(stufe, text, **kw)
        except Exception:                                  # noqa: BLE001
            log.exception("Vermittler: Meldung konnte nicht protokolliert werden")

    def _in_schleife(self):
        try:
            return asyncio.get_running_loop() is getattr(self._knx, "loop", None)
        except RuntimeError:
            return False

    def _melden(self, stufe, text, *, kontext="", gruppe=None):
        self._diagnose.eintragen(stufe, QUELLE, text, kontext=kontext, gruppe=gruppe)

    def _sicher(self, wo, kontext, funktion, *argumente):
        """Führt funktion aus; jede Ausnahme wird gezählt und protokolliert, nie weitergegeben (R1)."""
        try:
            funktion(*argumente)
        except Exception as e:                             # noqa: BLE001
            self._zaehler["rueckruf_fehler"] += 1
            log.exception("Vermittler: unerwarteter Fehler bei %s (%s)", wo, kontext)
            try:
                self._melden(FEHLER, f"Unerwarteter Fehler bei {wo}: {type(e).__name__}: {e}", kontext=kontext,
                             gruppe=f"fehler:{wo}")
            except Exception:                              # noqa: BLE001 – auch die Diagnose darf nicht stoppen
                log.exception("Vermittler: Fehler konnte nicht protokolliert werden")

    def _pruefe_schleife(self):
        if self._knx is None:
            raise RuntimeError("Der Vermittler ist noch nicht angeschlossen.")
        try:
            laufend = asyncio.get_running_loop()
        except RuntimeError:
            laufend = None
        if laufend is None or laufend is not self._knx.loop:
            raise RuntimeError("Vermittler-Aufruf nur in der KNX-Schleife erlaubt (über im_kanal übergeben).")

    @staticmethod
    def _kontext_mqtt(eingang):
        return f"Topic «{getattr(eingang, 'topic', '?')}»"

    @staticmethod
    def _kontext_knx(ereignis):
        ga, quelle = getattr(ereignis, "ga", None), getattr(ereignis, "quelle", None)
        teile = [f"GA {ga}" if ga else "", f"Quelle {quelle}" if quelle else ""]
        return ", ".join(t for t in teile if t)

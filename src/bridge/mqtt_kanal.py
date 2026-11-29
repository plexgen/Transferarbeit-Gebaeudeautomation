"""
MQTT-Kanal der Bridge, Etappe AP7.4c (Detailkonzept AP7.0c, Kapitel 4.1, 4.2, 5, 6.3, 8.2, 8.3;
E-7.4-3, E-7.4-4, E-7.4-9).

Aufbau:
- Grundlage ist common.mqtt_hilfe.MqttVerbindung (unverändert). Eine Unterklasse übernimmt die Paho-Rückrufe für
  Nachrichten und Verbindungszustand, damit Topic, Payload, Zeitstempel und Retain-Flag vollständig erhalten
  bleiben (MqttVerbindung gibt nur Topic und Text weiter).
- Client-ID nach F-F (`topics.bridge_client_id`), Last Will `…/team<n>/bridge/status` = `offline`, bei Erfolg
  `online` (über MqttVerbindung).
- Paho-Rückrufe laufen im Paho-Thread und tun dort nur das Nötigste: Zeitstempel «angenommen» setzen (Uhr des
  Sendewerks, monotonic), Prüfung S2 (eigener Teampräfix und Endung `/set`), dann Übergabe an die zuständige
  Bridge-Schleife ausschliesslich über `loop.call_soon_threadsafe`. Engine und Sendewerk laufen nie im Paho-Thread.
- Retained `…/set` (E-7.4-3a): Das Flag wird weitergegeben; mit der Standardregel «verwerfen» wird eine solche
  Nachricht in der Bridge-Schleife verworfen, gezählt und gemeldet (kein alter Befehl nach einem Neustart).
- Erste Verbindung (E-7.4-4a): eigene Wiederholung im Hintergrund (Standard alle 3 s); danach übernimmt Paho die
  Wiederverbindung (1–30 s, Abos werden von MqttVerbindung erneuert). Zustandswechsel werden gezählt und als
  MqttZustand an die Bridge-Schleife übergeben.
- Abos (S1): genau die `…/set`-Topics der übergebenen relativen Topics, nie `…/status`, keine Platzhalter; bei
  einer Änderung wird der Unterschied abonniert bzw. abbestellt.
- Status (S4): `…/<rel>/status`, QoS 1, retained. Während einer Trennung reiht Paho ein (E-7.4-9: Standard
  behalten); die Zahl der so übergebenen Meldungen wird gezählt.

- Beenden (AP7.4f-4a, M1): beenden() nimmt danach keine Nachrichten mehr an, beendet die Erstverbindung und
  stoppt den Paho-Netzwerkthread in jedem Zustand (verbunden: «offline» melden und trennen; getrennt: disconnect()
  gegen die Wiederverbindung und loop_stop()). Jede Wartezeit ist begrenzt; True nur bei tatsächlichem Stopp.

Der Kanal kennt weder Engine noch Sendewerk; der Vermittler (AP7.4e) verbindet ihn.
"""

import logging
import threading
import time
from dataclasses import dataclass

from common import topics
from common.mqtt_hilfe import QOS_STATUS, RETAIN_STATUS, MqttFehler, MqttVerbindung

log = logging.getLogger(__name__)

WIEDERHOLUNG_S = 3
VERBINDUNGS_TIMEOUT_S = 15
RETAINED_VERWERFEN = "verwerfen"      # E-7.4-3a (Standard)
RETAINED_WEITERGEBEN = "weitergeben"  # nur für Tests und Diagnose

ZAEHLER = ("empfangen", "verworfen_fremd", "verworfen_retained", "uebergeben", "uebergabe_fehlgeschlagen",
           "status_gemeldet", "status_waehrend_trennung", "status_fehlgeschlagen", "verbunden", "getrennt",
           "erstverbindung_fehlgeschlagen", "erstverbindung_unerwartet", "verworfen_beendet")


@dataclass(frozen=True)
class MqttEingang:
    """Empfangene Befehlsnachricht mit allen relevanten Metadaten."""
    topic: str
    rel: str
    payload: str                      # Text (UTF-8, wie mqtt_hilfe.payload_text)
    rohdaten: bytes
    retain: bool
    qos: int
    angenommen: float                 # Zeitstempel beim Empfang im Paho-Thread (Uhr des Sendewerks)


@dataclass(frozen=True)
class MqttZustand:
    verbunden: bool
    zeit: float
    text: str


class _KanalVerbindung(MqttVerbindung):
    """MqttVerbindung, deren Paho-Rückrufe an den Kanal weitergehen (Verhalten der Basisklasse bleibt erhalten)."""

    def __init__(self, kanal, *args, **kwargs):
        self._kanal = kanal
        super().__init__(*args, **kwargs)

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        super()._on_connect(client, userdata, flags, reason_code, properties)
        if not getattr(reason_code, "is_failure", False):
            self._kanal._paho_zustand(True, "MQTT verbunden.")

    def _on_disconnect(self, client, userdata, flags, reason_code, properties=None):
        super()._on_disconnect(client, userdata, flags, reason_code, properties)
        self._kanal._paho_zustand(False, f"MQTT getrennt: {reason_code}")

    def _on_message(self, client, userdata, nachricht):
        try:
            self._kanal._paho_nachricht(nachricht)
        except Exception:                                  # darf Paho nicht stoppen
            log.exception("Fehler im MQTT-Rückruf für %s", getattr(nachricht, "topic", "?"))

    def stoppen(self, timeout):
        """
        Beendet die Verbindung vollständig, auch wenn sie bereits getrennt ist (AP7.4f-4a, M1). Paho 2.2.0 beendet
        seinen Netzwerkthread nur nach disconnect() (Zustand «getrennt», keine Wiederverbindung) bzw. loop_stop();
        trennen() aus mqtt_hilfe ruft beides nur im verbundenen Zustand auf. Ablauf:
            1. verbunden: «offline» (retained) melden und höchstens timeout s auf die Übergabe warten;
            2. disconnect() immer – im getrennten Zustand beendet das die Wiederverbindungsversuche von Paho;
            3. verbunden: höchstens timeout s auf die Bestätigung der Trennung warten;
            4. loop_stop() in einem Hilfsthread, höchstens timeout s (Paho wartet dort ohne Frist auf seinen Thread).
        Nicht aus einem Paho-Rückruf aufrufen. Rückgabe: Liste der Fehler (leer = vollständig gestoppt).
        """
        fehler = []
        verbunden = self.ist_verbunden
        if verbunden and self.will_topic:
            try:
                info = self._client.publish(self.will_topic, topics.OFFLINE, qos=QOS_STATUS, retain=RETAIN_STATUS)
                info.wait_for_publish(timeout)
            except (RuntimeError, ValueError):             # wie trennen(): Übergabe nicht abwartbar
                pass
            except Exception as e:                         # noqa: BLE001 – Trennen trotzdem versuchen
                fehler.append(f"«offline» nicht gemeldet ({type(e).__name__}: {e})")
        try:
            self._client.disconnect()
        except Exception as e:                             # noqa: BLE001 – Netzwerkthread trotzdem stoppen
            fehler.append(f"disconnect() fehlgeschlagen ({type(e).__name__}: {e})")
        if verbunden and not self._getrennt.wait(timeout):
            fehler.append(f"Trennung innert {timeout} s nicht bestätigt")
        stopp_fehler = []

        def loop_stoppen():
            try:
                self._client.loop_stop()
            except Exception as e:                         # noqa: BLE001
                stopp_fehler.append(f"loop_stop() fehlgeschlagen ({type(e).__name__}: {e})")
        stopper = threading.Thread(target=loop_stoppen, name="mqtt-stoppen", daemon=True)
        stopper.start()
        stopper.join(timeout)
        if stopper.is_alive():
            fehler.append(f"Paho-Netzwerkthread innert {timeout} s nicht beendet")
        fehler.extend(stopp_fehler)
        self._verbunden.clear()
        return fehler


class MqttKanal:
    """
    MQTT-Kanal einer Bridge (ein Team). `empfang(MqttEingang)` und `zustand(MqttZustand)` laufen in der
    übergebenen asyncio-Schleife (in der Regel die KNX-Schleife), nie im Paho-Thread.
    """

    def __init__(self, team, basis, broker, port, loop, *, empfang, zustand=None, retained_set=RETAINED_VERWERFEN,
                 client_klasse=None, uhr=time.monotonic, wiederholung_s=WIEDERHOLUNG_S,
                 verbindungs_timeout=VERBINDUNGS_TIMEOUT_S):
        if retained_set not in (RETAINED_VERWERFEN, RETAINED_WEITERGEBEN):
            raise ValueError(f"Unbekannte Regel für retained …/set: {retained_set!r}")
        if not wiederholung_s > 0:
            raise ValueError("Die Wartezeit für Verbindungsversuche muss grösser als 0 sein.")
        self.team = topics.pruefe_team(team)
        self.basis = topics.pruefe_basis(basis)
        self._loop = loop
        self._empfang = empfang
        self._zustand = zustand or (lambda z: None)
        self._retained = retained_set
        self._uhr = uhr
        self._wiederholung = wiederholung_s
        self._timeout = verbindungs_timeout
        self._lock = threading.Lock()
        self._zaehler = dict.fromkeys(ZAEHLER, 0)
        self._abos = set()                                 # relative Topics
        self._stopp = threading.Event()
        self._verbinder = None
        self._beenden_sperre = threading.Lock()
        self._gestoppt = False                             # True: vollständig gestoppt (beenden() erfolgreich)
        self.stopp_fehler = ()                             # Fehler des letzten beenden() (Diagnose)
        self.verbindung = _KanalVerbindung(self, topics.bridge_client_id(self.team, self.basis), broker, port,
                                           will_topic=topics.online_topic(self.team, "bridge", self.basis),
                                           client_klasse=client_klasse)

    # ------------------------------------------------------------------
    # Öffentliche Schnittstelle
    # ------------------------------------------------------------------

    @property
    def zaehler(self):
        with self._lock:
            return dict(self._zaehler)

    @property
    def ist_verbunden(self):
        return self.verbindung.ist_verbunden

    @property
    def abos(self):
        with self._lock:
            return frozenset(self._abos)

    def starten(self):
        """Startet die Erstverbindung im Hintergrund (Wiederholung bis Erfolg oder beenden())."""
        if self._verbinder is not None:
            raise RuntimeError("Der MQTT-Kanal wurde bereits gestartet.")
        self._verbinder = threading.Thread(target=self._erstverbindung, name="mqtt-verbinden", daemon=True)
        self._verbinder.start()

    def beenden(self, timeout=5):
        """
        Beendet den Kanal vollständig (AP7.4f-4a, M1): keine neuen Nachrichten mehr annehmen, Erstverbindung
        beenden, bei bestehender Verbindung «offline» melden und trennen, in jedem Fall den Paho-Netzwerkthread
        stoppen (keine Wiederverbindung). Jede Wartezeit ist begrenzt.
        Rückgabe True nur bei tatsächlichem Stopp; sonst False, die Gründe stehen in stopp_fehler (und im Log).
        Wiederholbar und thread-sicher: nach einem erfolgreichen Stopp sofort True; nach einem gescheiterten wird
        erneut versucht. Wurde der Kanal nie gestartet, gibt es nichts zu stoppen (True).
        """
        with self._beenden_sperre:
            self._stopp.set()
            if self._gestoppt:
                return True
            if self._verbinder is None:                    # nie gestartet: kein Paho-Thread
                self._gestoppt, self.stopp_fehler = True, ()
                return True
            fehler = []
            self._verbinder.join(self._timeout + timeout)
            if self._verbinder.is_alive():
                fehler.append(f"Erstverbindung innert {self._timeout + timeout} s nicht beendet "
                              f"(wird nach ihrem Ende selbst gestoppt)")
            fehler.extend(self.verbindung.stoppen(timeout))
            self.stopp_fehler = tuple(fehler)
            self._gestoppt = not fehler
            for text in fehler:
                log.warning("MQTT-Kanal beenden: %s", text)
            return self._gestoppt

    def abos_setzen(self, relative_topics):
        """S1: genau die …/set-Topics dieser relativen Topics abonnieren; Unterschied ab- bzw. neu bestellen."""
        neu = {topics.pruefe_relatives_topic(r) for r in relative_topics}
        with self._lock:
            alt = set(self._abos)
        for rel in sorted(alt - neu):
            self.verbindung.abbestellen(topics.set_topic(self.team, rel, self.basis))
        for rel in sorted(neu - alt):
            self.verbindung.abonnieren(topics.set_topic(self.team, rel, self.basis), self._unbenutzt)
        with self._lock:
            self._abos = neu
        return sorted(neu - alt), sorted(alt - neu)

    def status_melden(self, status):
        """S4: MqttStatus auf …/<rel>/status, QoS 1, retained. True, wenn an Paho übergeben."""
        topic = topics.status_topic(self.team, status.topic_relativ, self.basis)
        verbunden = self.verbindung.ist_verbunden
        ok = self.verbindung.status_melden(topic, status.text)
        self._zaehlen("status_gemeldet" if ok else "status_fehlgeschlagen")
        if ok and not verbunden:
            self._zaehlen("status_waehrend_trennung")      # von Paho eingereiht (E-7.4-9)
        return ok

    # ------------------------------------------------------------------
    # Paho-Thread
    # ------------------------------------------------------------------

    @staticmethod
    def _unbenutzt(topic, text):                           # Rückruf der Basisklasse wird ersetzt
        raise AssertionError("nicht verwendet")

    def _paho_nachricht(self, nachricht):
        angenommen = self._uhr()
        self._zaehlen("empfangen")
        if self._stopp.is_set():                           # nach beenden(): keine neuen Nachrichten (M1)
            self._zaehlen("verworfen_beendet")
            return
        info = topics.zerlege(nachricht.topic, self.basis)
        if info is None or info.team != self.team or info.art != "bridge_set":     # S2
            self._zaehlen("verworfen_fremd")
            log.info("MQTT-Nachricht auf %s verworfen (nicht …/set des eigenen Teams).", nachricht.topic)
            return
        rohdaten = bytes(nachricht.payload)
        eingang = MqttEingang(topic=nachricht.topic, rel=info.pfad,
                              payload=rohdaten.decode("utf-8", errors="replace").strip(), rohdaten=rohdaten,
                              retain=bool(getattr(nachricht, "retain", False)),
                              qos=int(getattr(nachricht, "qos", 0)), angenommen=angenommen)
        self._uebergeben(self._zustellen, eingang)

    def _paho_zustand(self, verbunden, text):
        self._zaehlen("verbunden" if verbunden else "getrennt")
        self._uebergeben(self._zustand, MqttZustand(verbunden, self._uhr(), text))

    def _uebergeben(self, funktion, wert):
        try:
            self._loop.call_soon_threadsafe(funktion, wert)
        except RuntimeError:                               # Schleife geschlossen (Beenden)
            self._zaehlen("uebergabe_fehlgeschlagen")

    def _erstverbindung(self):
        """
        Thread «mqtt-verbinden»: Erstverbindung mit Wiederholung bis Erfolg oder beenden().
        AP7.4f-4b (N3): Auch eine unerwartete Ausnahme (nicht MqttFehler, z. B. TypeError oder ValueError aus Paho)
        beendet den Thread nicht still: Sie wird mit Stacktrace protokolliert, gezählt (erstverbindung_fehlgeschlagen
        und zusätzlich erstverbindung_unerwartet), als MqttZustand an die Diagnose gemeldet, ein womöglich gestarteter
        Paho-Netzwerkthread wird gestoppt, und nach der üblichen Wartezeit folgt ein neuer Versuch. Nach beenden()
        gibt es keinen weiteren Versuch.
        """
        versuch = 0
        while not self._stopp.is_set():
            versuch += 1
            try:
                self.verbindung.verbinden(timeout=self._timeout)
            except MqttFehler as e:
                self._zaehlen("erstverbindung_fehlgeschlagen")
                self._versuch_melden(f"MQTT-Verbindungsversuch {versuch} fehlgeschlagen: {e}; "
                                     f"neuer Versuch in {self._wiederholung} s.")
            except Exception as e:                         # noqa: BLE001 – Thread darf nicht still enden (N3)
                self._zaehlen("erstverbindung_fehlgeschlagen")
                self._zaehlen("erstverbindung_unerwartet")
                log.exception("Unerwarteter Fehler beim MQTT-Verbindungsversuch %d", versuch)
                self._nach_unerwartetem_fehler_aufraeumen()
                self._versuch_melden(f"MQTT-Verbindungsversuch {versuch} mit unerwartetem Fehler abgebrochen "
                                     f"({type(e).__name__}: {e}); neuer Versuch in {self._wiederholung} s.")
            else:
                if self._stopp.is_set():                   # beenden() lief während des Verbindens (M1)
                    for text in self.verbindung.stoppen(self._timeout):
                        log.warning("MQTT-Kanal nach spätem Verbindungsaufbau gestoppt: %s", text)
                return
            if self._stopp.wait(self._wiederholung):
                return

    def _versuch_melden(self, text):
        """Fehlgeschlagenen Versuch an die Bridge-Schleife melden; ein Fehler dabei beendet den Thread nicht."""
        try:
            self._uebergeben(self._zustand, MqttZustand(False, self._uhr(), text))
        except Exception:                                  # noqa: BLE001
            log.exception("MQTT-Verbindungsversuch konnte nicht gemeldet werden")

    def _nach_unerwartetem_fehler_aufraeumen(self):
        """Einen bereits gestarteten Paho-Netzwerkthread beenden, damit kein zweiter neben dem nächsten Versuch läuft."""
        try:
            for text in self.verbindung.stoppen(self._timeout):
                log.warning("MQTT-Verbindung nach unerwartetem Fehler nicht vollständig gestoppt: %s", text)
        except Exception:                                  # noqa: BLE001
            log.exception("MQTT-Verbindung nach unerwartetem Fehler nicht gestoppt")

    # ------------------------------------------------------------------
    # Bridge-Schleife
    # ------------------------------------------------------------------

    def _zustellen(self, eingang):
        if eingang.retain and self._retained == RETAINED_VERWERFEN:
            self._zaehlen("verworfen_retained")
            self._zustand(MqttZustand(self.verbindung.ist_verbunden, self._uhr(),
                                      f"Retained Befehl auf {eingang.topic} verworfen (E-7.4-3)."))
            return
        self._zaehlen("uebergeben")
        self._empfang(eingang)

    def _zaehlen(self, name):
        with self._lock:
            self._zaehler[name] += 1

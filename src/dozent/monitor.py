"""
MQTT-Monitor der Dozenten-Anwendung (AP5.3; Gesamtarchitektur 3.4 und 7: ein Paho-Thread für die Überwachung).

Rein beobachtend:
- Abonniert <basis>/+/# (alle Teams, beide Topic-Strukturen E7.1) mit QoS 2, damit die Dienstgüte jeder
  Nachricht so angezeigt wird, wie sie veröffentlicht wurde (zugestellt wird min(QoS Sender, QoS Abo)).
- Veröffentlicht nichts: kein publish(), kein Last Will, keine Online-Meldung (OA-3 bleibt offen).
  Das Modul enthält bewusst keine Sendefunktion.
- Keine Zugangsdaten (die Broker-Konfiguration kennt nur Host, Port und Topic-Basis).

Ablauf und Threads:
- Paho mit connect_async() und loop_start(): Verbindungsaufbau, Empfang und automatische Wiederverbindung
  (1 s bis 30 s) laufen im Paho-Thread; kein Aufruf aus der Oberfläche wartet auf das Netz.
- Der Paho-Thread schreibt nur in den Ringpuffer (deque, höchstens 2000 Nachrichten) und in den Zustand,
  beides unter einer Sperre. Er greift nie auf die Oberfläche zu (kein evaluate_js).
- Die Oberfläche fragt im Sekundentakt (E6) über die API ab (abrufen): höchstens 500 Nachrichten pro Aufruf,
  fortlaufende Nummern (id), damit keine Nachricht doppelt geliefert wird.
- Jede Verbindung bildet eine Sitzung. Wechselt Broker oder Topic-Basis, wird die alte Verbindung in einem
  Hilfsthread beendet, der Puffer geleert und eine neue Sitzung begonnen. Rückrufe einer alten Sitzung
  werden verworfen.

Datenschutz: Nachrichten liegen nur im Arbeitsspeicher; sie werden weder protokolliert noch gespeichert und
beim Beenden verworfen. Das Log enthält nur Verbindungsereignisse (Broker, Port, Topic-Basis).
"""

import itertools
import logging
import threading
import time
from collections import deque
from datetime import datetime

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

from common import broker as broker_modul
from common import topics

log = logging.getLogger(__name__)

PUFFER_MAX = 2000               # Ringpuffer (AP5.3)
ABRUF_MAX = 500                 # höchstens pro API-Aufruf (AP5.3)
ABO_QOS = 2                     # höchste Dienstgüte: angezeigte QoS = QoS des Senders
KEEPALIVE = 30
WIEDERVERBINDUNG_S = (1, 30)    # wie common.mqtt_hilfe
STOPP_WARTEN_S = 6              # Paho-Verbindungsaufbau dauert höchstens 5 s (connect_timeout)

MAX_PAYLOAD_BYTES = 2048        # angezeigter Anteil der Nutzdaten; der Rest wird nicht aufbewahrt
MAX_BINAER_BYTES = 64           # Hex-Darstellung binärer Nutzdaten
MAX_TOPIC_ZEICHEN = 500

AUS, VERBINDET, VERBUNDEN, UNTERBROCHEN, GESTOPPT = "aus", "verbindet", "verbunden", "unterbrochen", "gestoppt"
_STEUERZEICHEN = {c for c in range(32) if c not in (9, 10, 13)} | {127}


class AbrufFehler(ValueError):
    """Ungültige Angaben beim Abrufen (seit, max_anzahl)."""


def _jetzt_text(sekunden):
    return datetime.fromtimestamp(sekunden).astimezone().isoformat(timespec="milliseconds")


def payload_darstellung(payload):
    """
    Nutzdaten für die Anzeige: (text, art, gekuerzt) mit art «leer», «text» oder «binaer».
    Text: gültiges UTF-8 ohne Steuerzeichen (ausser Tab, Zeilenumbruch); höchstens MAX_PAYLOAD_BYTES.
    Binär: die ersten MAX_BINAER_BYTES als Hex.
    """
    if payload is None:
        payload = b""
    if isinstance(payload, str):                                 # Testclients; Paho liefert immer bytes
        payload = payload.encode("utf-8")
    payload = bytes(payload)
    if not payload:
        return "", "leer", False
    gekuerzt = len(payload) > MAX_PAYLOAD_BYTES
    teil = payload[:MAX_PAYLOAD_BYTES]
    try:
        text = teil.decode("utf-8")
    except UnicodeDecodeError as e:
        # Abgeschnitten mitten in einem Zeichen: nur dann Text, wenn der Fehler ganz am Ende liegt
        if gekuerzt and e.start >= len(teil) - 3 and e.reason == "unexpected end of data":
            text = teil[:e.start].decode("utf-8")
        else:
            text = None
    if text is not None and not any(ord(z) in _STEUERZEICHEN for z in text):
        return text, "text", gekuerzt
    hex_text = " ".join(f"{b:02x}" for b in payload[:MAX_BINAER_BYTES])
    return hex_text, "binaer", len(payload) > MAX_BINAER_BYTES


def _topic_text(nachricht):
    try:
        topic = nachricht.topic
    except UnicodeDecodeError:                                    # ungültiges UTF-8 im Topic
        topic = bytes(getattr(nachricht, "_topic", b"")).decode("utf-8", errors="replace")
    if not isinstance(topic, str):
        topic = str(topic)
    return topic


def pruefe_abruf(seit, max_anzahl):
    """seit: ganze Zahl ≥ 0; max_anzahl: ganze Zahl ≥ 0, wird auf ABRUF_MAX begrenzt."""
    if isinstance(seit, bool) or not isinstance(seit, int) or seit < 0:
        raise AbrufFehler("«seit» muss eine ganze Zahl ab 0 sein.")
    if isinstance(max_anzahl, bool) or not isinstance(max_anzahl, int) or max_anzahl < 0:
        raise AbrufFehler("«max_anzahl» muss eine ganze Zahl ab 0 sein.")
    return seit, min(max_anzahl, ABRUF_MAX)


class MqttMonitor:
    """Beobachtet alle Teams einer Topic-Basis. Öffentliche Methoden sind thread-sicher."""

    def __init__(self, client_klasse=None, puffer_max=PUFFER_MAX, uhr=time.time):
        self._client_klasse = client_klasse or mqtt.Client
        self._uhr = uhr
        self._sperre = threading.Lock()              # Puffer und Zustand (Paho-Thread ↔ API-Threads)
        self._steuerung = threading.Lock()           # Start, Wechsel und Stopp nacheinander
        self._puffer = deque(maxlen=puffer_max)
        self._puffer_max = puffer_max
        self._letzte_id = 0                          # steigt über alle Sitzungen, wird nie zurückgesetzt
        self._sitzung = 0
        self._sitzung_erste_id = 1
        self._client = None
        self._konfig = None
        self._beender = []                           # Hilfsthreads, die alte Verbindungen beenden
        self._zustand = self._neuer_zustand(AUS)

    # ------------------------------------------------------------------ Zustand

    def _neuer_zustand(self, zustand, konfig=None, client_id=None):
        return {"zustand": zustand, "broker": konfig["host"] if konfig else None,
                "port": konfig["port"] if konfig else None, "basis": konfig["basis"] if konfig else None,
                "abo": topics.abo_alle_teams(konfig["basis"]) if konfig else None, "client_id": client_id,
                "abonniert": False, "verbunden_seit": None, "geaendert": _jetzt_text(self._uhr()),
                "verbindungen": 0, "unterbrechungen": 0, "letzter_fehler": None, "empfangen": 0, "verworfen": 0}

    def _setze(self, sitzung, **werte):
        """Zustand nur für die aktuelle Sitzung ändern (unter der Sperre aufrufen)."""
        if sitzung != self._sitzung:
            return False
        if "zustand" in werte and werte["zustand"] != self._zustand["zustand"]:
            werte["geaendert"] = _jetzt_text(self._uhr())
        self._zustand.update(werte)
        return True

    # ------------------------------------------------------------------ Steuerung

    @staticmethod
    def _konfig_aus(konfig):
        if konfig is None:
            return None
        k = broker_modul.pruefe_broker(konfig.get("host"), konfig.get("port"), konfig.get("basis"))
        return k.als_dict()

    def konfigurieren(self, konfig):
        """
        Broker-Angaben {host, port, basis} oder None (kein gültiger Broker). Gleiche Angaben bei laufender
        Sitzung ändern nichts; sonst wird die bisherige Verbindung beendet, der Puffer geleert und – falls
        Angaben vorliegen – sofort neu verbunden. Kehrt ohne Warten auf das Netz zurück.
        Gibt True zurück, wenn eine neue Sitzung begonnen oder der Monitor ausgeschaltet wurde.
        """
        neu = self._konfig_aus(konfig)
        with self._steuerung:
            if neu == self._konfig and (neu is None or self._client is not None):
                return False
            alt = self._client
            self._client, self._konfig = None, neu
            with self._sperre:
                self._sitzung += 1
                sitzung = self._sitzung
                self._puffer.clear()
                self._sitzung_erste_id = self._letzte_id + 1
                self._zustand = self._neuer_zustand(AUS if neu is None else VERBINDET, neu,
                                                    topics.dozent_client_id(neu["basis"]) if neu else None)
            if alt is not None:
                self._beenden(alt)
            if neu is None:
                log.info("MQTT-Monitor ausgeschaltet (kein gültiger Broker gespeichert).")
                return True
            self._client = self._starten(sitzung, neu)
            return True

    def _starten(self, sitzung, konfig):
        client_id = topics.dozent_client_id(konfig["basis"])
        client = self._client_klasse(CallbackAPIVersion.VERSION2, client_id=client_id, clean_session=True)
        abo = topics.abo_alle_teams(konfig["basis"])
        client.on_connect = lambda c, u, f, rc, p=None: self._verbunden(sitzung, c, abo, rc)
        client.on_connect_fail = lambda c, u: self._verbindung_gescheitert(sitzung)
        client.on_disconnect = lambda c, u, f, rc, p=None: self._getrennt(sitzung, rc)
        client.on_subscribe = lambda c, u, mid, codes, p=None: self._abonniert(sitzung, codes)
        client.on_message = lambda c, u, n: self._nachricht(sitzung, n)
        client.reconnect_delay_set(min_delay=WIEDERVERBINDUNG_S[0], max_delay=WIEDERVERBINDUNG_S[1])
        try:
            client.connect_async(konfig["host"], konfig["port"], keepalive=KEEPALIVE)
            client.loop_start()
        except Exception as e:                                        # z. B. Thread kann nicht starten
            with self._sperre:
                self._setze(sitzung, zustand=UNTERBROCHEN, letzter_fehler=f"Monitor konnte nicht starten: {e}")
            log.warning("MQTT-Monitor konnte nicht starten: %s", e)
            return client
        log.info("MQTT-Monitor verbindet mit %s:%s (Topic-Basis %s, Client-ID %s).", konfig["host"],
                 konfig["port"], konfig["basis"], client_id)
        return client

    def _beenden(self, client):
        """Trennt einen Client in einem Hilfsthread (Paho wartet beim Verbindungsaufbau bis 5 s)."""
        def ende():
            for schritt in (client.disconnect, client.loop_stop):
                try:
                    schritt()
                except Exception:
                    log.debug("MQTT-Monitor: Fehler beim Beenden", exc_info=True)
        t = threading.Thread(target=ende, name="mqtt-monitor-stopp", daemon=True)
        self._beender = [b for b in self._beender if b.is_alive()] + [t]
        t.start()

    def stoppen(self, timeout=STOPP_WARTEN_S):
        """Beendet die Verbindung, verwirft alle Nachrichten. Gibt True zurück, wenn alles beendet ist."""
        with self._steuerung:
            alt, self._client, self._konfig = self._client, None, None
            with self._sperre:
                self._sitzung += 1
                self._puffer.clear()
                self._sitzung_erste_id = self._letzte_id + 1
                self._zustand = self._neuer_zustand(GESTOPPT)
            if alt is not None:
                self._beenden(alt)
            ende = time.monotonic() + timeout
            for t in list(self._beender):
                t.join(max(0.0, ende - time.monotonic()))
            fertig = not any(t.is_alive() for t in self._beender)
        if alt is not None:
            log.info("MQTT-Monitor beendet%s.", "" if fertig else " (Paho-Thread endet im Hintergrund)")
        return fertig

    # ------------------------------------------------------------------ Rückrufe (Paho-Thread)

    def _verbunden(self, sitzung, client, abo, reason_code):
        try:
            if getattr(reason_code, "is_failure", False):
                with self._sperre:
                    neu = self._setze(sitzung, zustand=UNTERBROCHEN, abonniert=False,
                                      letzter_fehler=f"Verbindung abgelehnt: {reason_code}")
                if neu:
                    log.warning("MQTT-Monitor: Verbindung abgelehnt (%s).", reason_code)
                return
            with self._sperre:
                if sitzung != self._sitzung:
                    return
                anzahl = self._zustand["verbindungen"] + 1
                self._setze(sitzung, zustand=VERBUNDEN, verbindungen=anzahl, abonniert=False,
                            verbunden_seit=_jetzt_text(self._uhr()), letzter_fehler=None)
                k = dict(self._zustand)
            client.subscribe(abo, qos=ABO_QOS)                       # nach jeder (Wieder-)Verbindung
            log.info("MQTT-Monitor %s mit %s:%s (Abo %s).", "verbunden" if anzahl == 1 else "wieder verbunden",
                     k["broker"], k["port"], abo)
        except Exception:
            log.exception("MQTT-Monitor: Fehler im Rückruf on_connect")

    def _verbindung_gescheitert(self, sitzung):
        try:
            with self._sperre:
                erster = self._zustand["letzter_fehler"] is None
                neu = self._setze(sitzung, zustand=UNTERBROCHEN if self._zustand["verbindungen"] else VERBINDET,
                                  letzter_fehler="Broker nicht erreichbar – neuer Versuch folgt automatisch.")
            if neu and erster:                                       # Wiederholungen nicht einzeln protokollieren
                log.warning("MQTT-Monitor: Broker nicht erreichbar; automatische Wiederholung.")
        except Exception:
            log.exception("MQTT-Monitor: Fehler im Rückruf on_connect_fail")

    def _getrennt(self, sitzung, reason_code):
        try:
            with self._sperre:
                if sitzung != self._sitzung or self._zustand["zustand"] != VERBUNDEN:
                    return
                self._setze(sitzung, zustand=UNTERBROCHEN, abonniert=False, verbunden_seit=None,
                            unterbrechungen=self._zustand["unterbrechungen"] + 1,
                            letzter_fehler=f"Verbindung unterbrochen ({reason_code}) – Wiederverbindung läuft.")
            log.warning("MQTT-Monitor: Verbindung unterbrochen (%s); automatische Wiederverbindung.", reason_code)
        except Exception:
            log.exception("MQTT-Monitor: Fehler im Rückruf on_disconnect")

    def _abonniert(self, sitzung, codes):
        try:
            abgelehnt = [c for c in (codes or []) if getattr(c, "is_failure", False)]
            with self._sperre:
                if abgelehnt:
                    neu = self._setze(sitzung, abonniert=False,
                                      letzter_fehler=f"Abonnement vom Broker abgelehnt: {abgelehnt[0]}")
                else:
                    neu = self._setze(sitzung, abonniert=True)
            if neu and abgelehnt:
                log.warning("MQTT-Monitor: Abonnement abgelehnt (%s).", abgelehnt[0])
        except Exception:
            log.exception("MQTT-Monitor: Fehler im Rückruf on_subscribe")

    def _nachricht(self, sitzung, nachricht):
        """Nur Puffer und Zähler – keine Anzeige, kein Log, keine Datei."""
        try:
            zeit = self._uhr()
            topic = _topic_text(nachricht)
            text, art, gekuerzt = payload_darstellung(nachricht.payload)
            with self._sperre:
                if sitzung != self._sitzung:
                    return
                basis = self._zustand["basis"]
            info = topics.zerlege(topic, basis)
            eintrag = {"topic": topic if len(topic) <= MAX_TOPIC_ZEICHEN else topic[:MAX_TOPIC_ZEICHEN] + "…",
                       "payload": text, "payload_art": art, "bytes": len(nachricht.payload or b""),
                       "gekuerzt": gekuerzt, "qos": int(nachricht.qos), "retained": bool(nachricht.retain),
                       "zeit": _jetzt_text(zeit), "zeit_ms": int(round(zeit * 1000)),
                       "team": info.team if info else None, "art": info.art if info else "fremd",
                       "pfad": info.pfad if info else ""}
            with self._sperre:
                if sitzung != self._sitzung:
                    return
                if len(self._puffer) == self._puffer.maxlen:
                    self._zustand["verworfen"] += 1
                self._letzte_id += 1
                eintrag["id"] = self._letzte_id
                self._puffer.append(eintrag)
                self._zustand["empfangen"] += 1
        except Exception:
            log.exception("MQTT-Monitor: Nachricht konnte nicht übernommen werden")

    # ------------------------------------------------------------------ Abfrage (API-Threads)

    def abrufen(self, seit=0, max_anzahl=ABRUF_MAX):
        """
        Nachrichten mit id > seit (älteste zuerst), höchstens max_anzahl (≤ 500), und der Zustand.
        max_anzahl = 0 liefert nur den Zustand (Pause der Anzeige). Die Einträge werden nicht verändert.
        """
        seit, max_anzahl = pruefe_abruf(seit, max_anzahl)
        with self._sperre:
            letzte = self._letzte_id
            erste_im_puffer = self._puffer[0]["id"] if self._puffer else letzte + 1
            ab = max(seit + 1, self._sitzung_erste_id)
            uebersprungen = max(0, erste_im_puffer - ab) if ab <= letzte else 0
            start = max(0, ab - erste_im_puffer)
            ausstehend = max(0, len(self._puffer) - start)
            nachrichten = list(itertools.islice(self._puffer, start, start + max_anzahl)) if max_anzahl else []
            zustand = dict(self._zustand)
            zustand.update({"sitzung": self._sitzung, "puffer": len(self._puffer), "puffer_max": self._puffer_max,
                            "abruf_max": ABRUF_MAX})
        return {"nachrichten": nachrichten, "weitere": ausstehend > len(nachrichten), "ausstehend": ausstehend,
                "uebersprungen": uebersprungen, "letzte_id": letzte, "monitor": zustand}

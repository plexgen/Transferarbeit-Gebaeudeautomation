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

AP8 (Zustandsablage, Konzept docs/arbeitspakete/AP8_konzept_aktorzustaende.md, Kapitel 2):
- Zusätzlich zum Ringpuffer hält der Monitor je Team den letzten Wert jedes Status-Topics der Bridge
  (<basis>/team<n>/<rel>/status) und den Online-Status der Bridge (<basis>/team<n>/bridge/status).
- Jede Meldung mit Nutzlast ersetzt den Eintrag; retain = 1 heisst «gespeicherte Meldung» und gilt nie als
  bestätigt. Bestätigt ist ein Wert nur, wenn er live nach der letzten Meldung «online» der Bridge eintraf
  (Reihenfolge über die fortlaufende Nummer, nicht über die Uhrzeit).
- Leere Nutzlast entfernt den Eintrag, unabhängig vom Retain-Kennzeichen (MQTT 3.1.1: eine Löschmeldung kommt
  bei bestehenden Abonnements mit retain = 0 an und ist von einer gewöhnlichen leeren Meldung nicht zu
  unterscheiden).
- Bei jeder erfolgreichen (Wieder-)Verbindung wird die Ablage geleert; der Broker stellt die gespeicherten
  Meldungen beim Abonnieren erneut zu.
- Höchstens 500 Topics je Team: Jedes bekannte meldende Topic des Team-Mappings hat einen reservierten Platz,
  unbekannte Topics erhalten den Rest. Die bekannten Topics teilt die API mit (bekannte_topics_setzen); der
  Monitor greift nicht auf die Datenbank zu.

AP14 (Statusanzeige, Konzept docs/arbeitspakete/AP14_konzept_statusanzeige.md, Abschnitte 3 und 4.4):
- Getrennt vom Ringpuffer und von der AP8-Ablage hält der Monitor je Team den letzten Wert der bekannten
  Simulator-Topics (topics.SIMULATOR_MESSWERTE und SIMULATOR_STATUS, höchstens 17 je Team) und den Online-Status des
  Simulators (<basis>/team<n>/simulator/status). Andere Topics unter hallenbad/ – auch die Steuer-Topics – werden nicht
  abgelegt, nur gezählt (F-5).
- Neue Sitzung (konfigurieren, stoppen): alles leeren. Wiederverbindung: die Werte bleiben (sie sind nicht retained
  und kämen sonst erst mit dem nächsten Schritt wieder) und gelten bis zu einer neuen Meldung als «vor Unterbruch»
  (Folgenummer ≤ verbunden_folge); der Online-Status wird geleert, der Broker stellt ihn erneut zu.
- Leere Nutzlast entfernt den Eintrag (wie AP8).
- statusanzeige_momentaufnahme() liefert Simulator-Ablage, AP8-Ablage und Bridge-Status aller Teams unter einer
  Sperrnahme. Weiterhin keine Sendefunktion.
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

# AP8: Zustandsablage
GRENZE_TOPICS_JE_TEAM = 500     # T-1 / P3: Gesamtgrenze je Team (= O8, höchstens 500 Zuordnungen)
TEAMS = tuple(range(topics.MIN_TEAM, topics.MAX_TEAM + 1))
LIVE, GESPEICHERT = "live", "gespeichert"
KEINE_VERBINDUNG, BRIDGE_OFFLINE, NICHT_BESTAETIGT = "keine_verbindung", "bridge_offline", "nicht_bestaetigt"

# AP14: Simulator-Ablage
SIMULATOR_PFADE = frozenset(topics.SIMULATOR_MESSWERTE + topics.SIMULATOR_STATUS)


class AbrufFehler(ValueError):
    """Ungültige Angaben beim Abrufen (seit, max_anzahl)."""


class ZustandsFehler(ValueError):
    """Ungültige Angaben für die Zustandsablage (Team, bekannte Topics)."""


def _team_pruefen(team):
    if isinstance(team, bool) or not isinstance(team, int) or team not in TEAMS:
        raise ZustandsFehler(f"Team muss eine ganze Zahl von {TEAMS[0]} bis {TEAMS[-1]} sein.")
    return team


def veraltet_bestimmen(eintrag, bridge, verbunden):
    """
    AP8, Konzept 2.4 – die erste zutreffende Regel gilt:
    1. Monitor nicht verbunden → «keine_verbindung»
    2. Bridge nicht online (offline, anderer Text, unbekannt) → «bridge_offline»
    3. gespeicherte Meldung → «nicht_bestaetigt»
    4. live, aber vor der letzten Meldung «online» der Bridge empfangen → «nicht_bestaetigt»
    5. sonst None (bestätigt)
    """
    if not verbunden:
        return KEINE_VERBINDUNG
    if bridge is None or bridge.get("status") != topics.ONLINE:
        return BRIDGE_OFFLINE
    if eintrag["quelle"] != LIVE:
        return NICHT_BESTAETIGT
    online_folge = bridge.get("online_folge")
    if online_folge is None or eintrag["folge"] < online_folge:
        return NICHT_BESTAETIGT
    return None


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
        # AP8: Zustandsablage (unter _sperre); bekannte Topics bleiben über Sitzungen erhalten
        self._bekannte = {t: frozenset() for t in TEAMS}
        self._zustaende = {t: {} for t in TEAMS}     # Team → relatives Topic → Eintrag
        self._unbekannte_anzahl = {t: 0 for t in TEAMS}
        self._bridge = {}                            # Team → Bridge-Eintrag
        self._zaehler_zustaende = self._neue_zaehler()
        # AP14: Simulator-Ablage (unter _sperre)
        self._simulator = {t: {} for t in TEAMS}       # Team → Pfad unter hallenbad/ → Eintrag
        self._simulator_online = {}                  # Team → Online-Eintrag des Simulators
        self._zaehler_simulator = self._neue_simulator_zaehler()
        self._verbunden_folge = 0                    # letzte Folgenummer vor der letzten erfolgreichen Verbindung

    # ------------------------------------------------------------------ Zustand

    @staticmethod
    def _neue_zaehler():
        return {t: {"verworfen": 0, "verdraengt": 0, "leer": 0} for t in TEAMS}

    @staticmethod
    def _neue_simulator_zaehler():
        return {t: {"nicht_abgelegt": 0, "leer": 0} for t in TEAMS}

    def _simulator_leeren(self, nur_online=False):
        """AP14: Simulator-Ablage leeren (unter der Sperre aufrufen); nur_online bei einer Wiederverbindung."""
        self._simulator_online.clear()
        if nur_online:
            return
        for t in TEAMS:
            self._simulator[t].clear()
        self._zaehler_simulator = self._neue_simulator_zaehler()
        self._verbunden_folge = 0

    def _zustaende_leeren(self, zaehler=False):
        """AP8: Werte und Bridge-Status aller Teams verwerfen (unter der Sperre aufrufen)."""
        for t in TEAMS:
            self._zustaende[t].clear()
            self._unbekannte_anzahl[t] = 0
        self._bridge.clear()
        if zaehler:
            self._zaehler_zustaende = self._neue_zaehler()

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
                self._zustaende_leeren(zaehler=True)                 # AP8: neue Sitzung
                self._simulator_leeren()                             # AP14: neue Sitzung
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
                self._zustaende_leeren(zaehler=True)                 # AP8
                self._simulator_leeren()                             # AP14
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
                # AP8 (P1): neuer Verbindungsstand – der Broker stellt die gespeicherten Meldungen beim
                # folgenden Abonnieren erneut zu; während der Trennung gelöschte Werte bleiben nicht stehen.
                self._zustaende_leeren()
                self._simulator_leeren(nur_online=True)              # AP14: Werte bleiben, «vor Unterbruch»
                self._verbunden_folge = self._letzte_id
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
                if info is not None and info.art in ("bridge_status", "online"):
                    try:                                             # AP8: Fehler hier lassen den Puffer unberührt
                        self._zustand_uebernehmen(info, eintrag)
                    except Exception:
                        log.exception("MQTT-Monitor: Zustand konnte nicht übernommen werden")
                if info is not None and (info.art == "simulator"
                                         or (info.art == "online" and info.komponente == "simulator")):
                    try:                                             # AP14: Fehler hier lassen alles andere unberührt
                        self._simulator_uebernehmen(info, eintrag)
                    except Exception:
                        log.exception("MQTT-Monitor: Simulatorwert konnte nicht übernommen werden")
        except Exception:
            log.exception("MQTT-Monitor: Nachricht konnte nicht übernommen werden")

    def _zustand_uebernehmen(self, info, eintrag):
        """AP8: Status-Topic oder Bridge-Online-Status in die Zustandsablage (unter der Sperre, Paho-Thread)."""
        team, folge = info.team, eintrag["id"]
        leer = eintrag["payload_art"] == "leer"
        quelle = GESPEICHERT if eintrag["retained"] else LIVE
        if info.art == "online":
            if info.komponente != "bridge":                          # Simulator-Online-Status: nicht AP8
                return
            if leer:                                                 # P2: kein Wert → Bridge-Status unbekannt
                self._zaehler_zustaende[team]["leer"] += 1
                self._bridge.pop(team, None)
                return
            alt = self._bridge.get(team)
            online_folge = folge if eintrag["payload"] == topics.ONLINE else (alt["online_folge"] if alt else None)
            self._bridge[team] = {"status": eintrag["payload"], "payload_art": eintrag["payload_art"],
                                  "quelle": quelle, "zeit": eintrag["zeit"], "zeit_ms": eintrag["zeit_ms"],
                                  "folge": folge, "online_folge": online_folge}
            return
        rel = info.pfad
        ablage = self._zustaende[team]
        alt = ablage.get(rel)
        if leer:                                                     # P2: Eintrag entfernen, nichts behaupten
            self._zaehler_zustaende[team]["leer"] += 1
            if alt is not None:
                del ablage[rel]
                if not alt["bekannt"]:
                    self._unbekannte_anzahl[team] -= 1
            return
        if alt is None:                                              # neues Topic: Platz prüfen (P3)
            bekannt = rel in self._bekannte[team]
            if not bekannt:
                frei = GRENZE_TOPICS_JE_TEAM - len(self._bekannte[team]) - self._unbekannte_anzahl[team]
                if frei <= 0 or len(rel) > MAX_TOPIC_ZEICHEN:
                    self._zaehler_zustaende[team]["verworfen"] += 1
                    return
                self._unbekannte_anzahl[team] += 1
            aufnahme, anzahl = folge, 0
        else:
            bekannt, aufnahme, anzahl = alt["bekannt"], alt["aufnahme"], alt["anzahl"]
        ablage[rel] = {"topic": rel, "wert": eintrag["payload"], "payload_art": eintrag["payload_art"],
                       "gekuerzt": eintrag["gekuerzt"], "qos": eintrag["qos"], "quelle": quelle,
                       "zeit": eintrag["zeit"], "zeit_ms": eintrag["zeit_ms"], "folge": folge,
                       "aufnahme": aufnahme, "bekannt": bekannt, "anzahl": anzahl + 1}

    def _simulator_uebernehmen(self, info, eintrag):
        """AP14: Simulatorwert oder Simulator-Online-Status in die Simulator-Ablage (unter der Sperre, Paho-Thread)."""
        team, folge = info.team, eintrag["id"]
        leer = eintrag["payload_art"] == "leer"
        quelle = GESPEICHERT if eintrag["retained"] else LIVE
        if info.art == "online":
            if leer:
                self._zaehler_simulator[team]["leer"] += 1
                self._simulator_online.pop(team, None)
                return
            self._simulator_online[team] = {"status": eintrag["payload"], "payload_art": eintrag["payload_art"],
                                            "quelle": quelle, "zeit": eintrag["zeit"], "zeit_ms": eintrag["zeit_ms"],
                                            "folge": folge}
            return
        pfad = info.pfad
        if pfad not in SIMULATOR_PFADE:                              # Steuer-Topics und Unbekanntes (F-5)
            self._zaehler_simulator[team]["nicht_abgelegt"] += 1
            return
        ablage = self._simulator[team]
        if leer:
            self._zaehler_simulator[team]["leer"] += 1
            ablage.pop(pfad, None)
            return
        alt = ablage.get(pfad)
        ablage[pfad] = {"pfad": pfad, "wert": eintrag["payload"], "payload_art": eintrag["payload_art"],
                        "gekuerzt": eintrag["gekuerzt"], "qos": eintrag["qos"], "quelle": quelle,
                        "zeit": eintrag["zeit"], "zeit_ms": eintrag["zeit_ms"], "folge": folge,
                        "anzahl": (alt["anzahl"] if alt else 0) + 1}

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

    # ------------------------------------------------------------------ AP8: Zustandsablage (API-Threads)

    @staticmethod
    def _bekannte_pruefen(zuordnung):
        """{Team → Menge relativer Topics}; fehlende Teams = leere Menge. Gibt {Team → frozenset} zurück."""
        if not isinstance(zuordnung, dict):
            raise ZustandsFehler("Die bekannten Topics müssen als Zuordnung Team → Topics angegeben werden.")
        neu = {t: frozenset() for t in TEAMS}
        for team, menge in zuordnung.items():
            _team_pruefen(team)
            if isinstance(menge, (str, bytes)) or not isinstance(menge, (set, frozenset, list, tuple)):
                raise ZustandsFehler(f"Team {team}: die bekannten Topics müssen eine Menge von Texten sein.")
            if not all(isinstance(t, str) and t for t in menge):
                raise ZustandsFehler(f"Team {team}: jedes bekannte Topic muss ein nicht leerer Text sein.")
            menge = frozenset(menge)
            if len(menge) > GRENZE_TOPICS_JE_TEAM:
                raise ZustandsFehler(f"Team {team}: höchstens {GRENZE_TOPICS_JE_TEAM} bekannte Topics "
                                     f"({len(menge)} angegeben).")
            neu[team] = menge
        return neu

    def bekannte_topics_setzen(self, zuordnung):
        """
        AP8 (P3, Konzept 2.6/2.7): bekannte meldende Topics aller Teams vollständig ersetzen. Die Einträge werden
        neu eingeteilt; übersteigen die unbekannten Einträge eines Teams danach die freien Plätze, werden die
        zuletzt aufgenommenen entfernt und als «verdraengt» gezählt. Ungültige Angaben ändern nichts.
        """
        neu = self._bekannte_pruefen(zuordnung)
        with self._sperre:
            for t in TEAMS:
                menge, ablage = neu[t], self._zustaende[t]
                for rel, e in ablage.items():
                    e["bekannt"] = rel in menge
                unbekannte = sorted((e["aufnahme"], rel) for rel, e in ablage.items() if not e["bekannt"])
                plaetze = GRENZE_TOPICS_JE_TEAM - len(menge)
                while len(unbekannte) > plaetze:
                    _, rel = unbekannte.pop()                         # höchste Aufnahmenummer zuerst
                    del ablage[rel]
                    self._zaehler_zustaende[t]["verdraengt"] += 1
                self._unbekannte_anzahl[t] = len(unbekannte)
                self._bekannte[t] = menge

    def bekannte_topics(self):
        """AP8: Kopie der bekannten Topics je Team (Team → frozenset)."""
        with self._sperre:
            return dict(self._bekannte)

    def zustaende(self, team):
        """
        AP8 (Konzept 3.1, P4): eine Momentaufnahme unter einer Sperrnahme – Monitorzustand, alle Einträge und
        der Bridge-Status des gewählten Teams sowie eine Übersicht aller zehn Teams. «veraltet» wird danach
        ausserhalb der Sperre berechnet (Konzept 2.4). Kein Netzzugriff, keine Änderung.
        """
        team = _team_pruefen(team)
        with self._sperre:
            z = self._zustand
            monitor = {"zustand": z["zustand"], "basis": z["basis"], "abonniert": z["abonniert"],
                       "sitzung": self._sitzung, "verbunden": z["zustand"] == VERBUNDEN}
            eintraege = [dict(e) for e in self._zustaende[team].values()]
            bridge = dict(self._bridge[team]) if team in self._bridge else None
            uebersicht = []
            for t in TEAMS:
                b = self._bridge.get(t)
                unbekannt = self._unbekannte_anzahl[t]
                uebersicht.append({"nummer": t, "bridge": b["status"] if b else "unbekannt",
                                   "bridge_quelle": b["quelle"] if b else None,
                                   "bekannt": len(self._zustaende[t]) - unbekannt, "unbekannt": unbekannt,
                                   "zaehler": dict(self._zaehler_zustaende[t])})
            plaetze = GRENZE_TOPICS_JE_TEAM - len(self._bekannte[team])
            zaehler = dict(self._zaehler_zustaende[team])
            zaehler.update({"plaetze_unbekannt": plaetze, "bekannte_topics": len(self._bekannte[team])})
        for e in eintraege:
            e["veraltet"] = veraltet_bestimmen(e, bridge, monitor["verbunden"])
        eintraege.sort(key=lambda e: e["topic"])
        return {"team": team, "monitor": monitor, "bridge": bridge, "zustaende": eintraege, "zaehler": zaehler,
                "teams": uebersicht}

    # ------------------------------------------------------------------ AP14: Statusanzeige (API-Threads)

    def statusanzeige_momentaufnahme(self):
        """
        AP14 (Konzept 4.4): eine Momentaufnahme unter einer Sperrnahme – Monitorzustand, Simulator-Ablage, Online-Status
        der Simulatoren, AP8-Einträge und Bridge-Status aller zehn Teams. «veraltet» der Bridge-Werte wird danach
        ausserhalb der Sperre mit veraltet_bestimmen berechnet. Kein Netzzugriff, keine Änderung.
        """
        with self._sperre:
            z = self._zustand
            monitor = {"zustand": z["zustand"], "basis": z["basis"], "abonniert": z["abonniert"],
                       "sitzung": self._sitzung, "verbunden": z["zustand"] == VERBUNDEN,
                       "verbunden_folge": self._verbunden_folge, "letzter_fehler": z["letzter_fehler"]}
            jetzt_ms = int(round(self._uhr() * 1000))
            teams = {}
            for t in TEAMS:
                bridge = self._bridge.get(t)
                teams[t] = {"simulator": {p: dict(e) for p, e in self._simulator[t].items()},
                            "simulator_online": dict(self._simulator_online[t]) if t in self._simulator_online else None,
                            "simulator_zaehler": dict(self._zaehler_simulator[t]),
                            "bridge": dict(bridge) if bridge else None,
                            "zustaende": [dict(e) for e in self._zustaende[t].values()]}
        for daten in teams.values():
            for e in daten["zustaende"]:
                e["veraltet"] = veraltet_bestimmen(e, daten["bridge"], monitor["verbunden"])
            daten["zustaende"].sort(key=lambda e: e["topic"])
        return {"monitor": monitor, "jetzt_ms": jetzt_ms, "teams": teams}

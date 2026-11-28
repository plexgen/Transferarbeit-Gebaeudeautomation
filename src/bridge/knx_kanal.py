"""
KNX-Kanal der Bridge, Etappe AP7.4c (Detailkonzept AP7.0c, Kapitel 4.1, 4.2, 6, 7.3, 8.2, 8.3; E-7.4-5, E-7.4-6).

Aufbau:
- Eigener Thread mit eigener asyncio-Schleife; xknx läuft ausschliesslich in dieser Schleife.
- Verbinden (TUNNELING/UDP): erster Versuch beim Start, danach Wiederholung und Wiederverbindung alle 3 s,
  gesteuert durch diesen Kanal (xknx-`auto_reconnect` aus). Für jeden Versuch eine neue XKNX-Instanz.
- Verbindungszustand über `connection_manager.register_connection_state_changed_cb`; Weitergabe an das Sendewerk
  (`verbindung()`), dort werden bei einem Unterbruch alle ausstehenden Befehle verworfen (AP7.4b).
- Empfang über `telegram_queue.register_telegram_received_cb`: nur GroupValueWrite und GroupValueResponse werden
  als «empfangen» weitergegeben; GroupValueRead wird nicht beantwortet (nur Monitor); Telegramme mit der eigenen
  Adresse als Quelle gehen nur in den Monitor (S5). Keine Leseanforderungen beim Start (F6, E26).
- Senden: ausschliesslich über das Sendewerk. Ein einziger Sendeablauf entnimmt mit `entnehmen()`, sendet und
  meldet das tatsächliche Ergebnis mit `gesendet()`. Es gibt nie mehr als einen Sendevorgang gleichzeitig.

Senden über eine INTERNE xknx-Schnittstelle (Entscheidung Option B, AP7.4c):
    await xknx.cemi_handler.send_telegram(telegram)
- Kehrt erst nach der Bestätigung L_DATA_CON zurück; sonst `CommunicationError` (z. B. nicht verbunden) oder
  `ConfirmationError` (keine Bestätigung innert 3 s). Damit gibt es eine echte Erfolgs-/Fehlerrückmeldung, und
  FIFO, Gültigkeit und Mindestabstand bleiben vollständig beim Sendewerk (keine zweite Warteschlange in xknx).
- `cemi_handler` ist ein Implementierungsdetail von xknx und KEINE öffentlich dokumentierte API. Unterstützt wird
  deshalb ausschliesslich xknx 3.20.0; bei einer anderen Version startet der Kanal nicht (KnxVersionFehler).
  Vor jedem xknx-Upgrade sind die Vertragstests (tests/bridge/test_knx_kanal.py) erneut zu prüfen.
- Tunneling: L_DATA_CON bestätigt die Übertragung auf den Bus. Routing: xknx erzeugt die Bestätigung selbst;
  Erfolg heisst dann nur «ins Netzwerk gesendet».
- Bekannte Grenze von xknx 3.20.0: Das Bestätigungsbit einer L_DATA_CON wird nicht ausgewertet; auch eine
  negative Bestätigung des Gateways gilt als Erfolg.

Monitor: Alle Vorgänge erscheinen als KnxEreignis über den Rückruf `ereignis` (in der KNX-Schleife). Ausgehende
Telegramme sind als «ausgehend» gekennzeichnet; Sendeversuch und Ergebnis tragen dieselbe laufende Nummer und sind
über die Art unterscheidbar («sendeversuch», «gesendet», «sendefehler»). Es werden keine künstlichen
Empfangsereignisse erzeugt; die Erfolgsmeldung folgt erst nach der Rückkehr von `send_telegram`.

Der Kanal kennt die Engine nicht; der Vermittler (AP7.4e) verbindet ihn mit Engine, MQTT-Kanal und Diagnose.
"""

import asyncio
import logging
import threading
import time
from dataclasses import dataclass

from xknx import XKNX
from xknx.__version__ import __version__ as XKNX_VERSION
from xknx.core import XknxConnectionState
from xknx.exceptions import CommunicationError, ConfirmationError, XKNXException
from xknx.io import ConnectionConfig, ConnectionType
from xknx.telegram import GroupAddress, Telegram, TelegramDirection
from xknx.telegram.apci import GroupValueRead, GroupValueResponse, GroupValueWrite

log = logging.getLogger(__name__)

UNTERSTUETZTE_XKNX_VERSION = "3.20.0"
WIEDERHOLUNG_S = 3                    # erster Versuch und Wiederverbindung (E-7.4-5)
STOPP_FRIST_S = 10                    # Frist für das Beenden des Threads (Konzept 8.2)
AUFRAEUM_FRIST_S = 2                  # Frist je Runde für abgebrochene Aufgaben vor dem Schliessen der Schleife
AUFRAEUM_RUNDEN = 3                   # Aufgaben dürfen beim Abbrechen neue Aufgaben anlegen
KNX_PORT_STANDARD = 3671

# Arten der Ereignisse
VERBINDUNG = "verbindung"             # Zustandswechsel verbunden/getrennt
VERSUCH_FEHLGESCHLAGEN = "verbindungsversuch_fehlgeschlagen"
EMPFANGEN = "empfangen"               # GroupValueWrite/Response, weiterzugeben
IGNORIERT = "ignoriert"               # z. B. GroupValueRead (nicht beantwortet)
ECHO = "echo"                         # eigene Adresse als Quelle (S5), nur Monitor
SENDEVERSUCH = "sendeversuch"
GESENDET = "gesendet"                 # bestätigt (Rückkehr von send_telegram)
SENDEFEHLER = "sendefehler"

EINGEHEND = "eingehend"
AUSGEHEND = "ausgehend"


class _StoppAngefordert:
    """Rückgabe von beenden() aus dem eigenen KNX-Thread: Stopp angefordert, Beenden noch NICHT abgeschlossen."""

    def __bool__(self):
        return False                  # «if kanal.beenden():» gilt nicht als abgeschlossen

    def __repr__(self):
        return "STOPP_ANGEFORDERT"


STOPP_ANGEFORDERT = _StoppAngefordert()


class KnxVersionFehler(RuntimeError):
    """Die installierte xknx-Version ist für die interne Sendeschnittstelle nicht geprüft."""


@dataclass(frozen=True)
class KnxEreignis:
    art: str
    zeit: float                       # Uhr des Kanals (monotonic)
    richtung: str | None = None       # «eingehend» / «ausgehend» bei Telegrammen
    ga: str | None = None
    dienst: str | None = None         # «write», «response», «read»
    nutzdaten: object = None          # DPTBinary/DPTArray
    quelle: str | None = None         # physikalische Adresse des Absenders
    nr: int | None = None             # laufende Nummer eines Sendevorgangs
    befehl: object = None             # KnxBefehl bei ausgehenden Telegrammen
    verbunden: bool | None = None
    text: str = ""


def pruefe_xknx_version(version=XKNX_VERSION):
    """Löst KnxVersionFehler aus, wenn nicht genau die geprüfte xknx-Version installiert ist."""
    if version != UNTERSTUETZTE_XKNX_VERSION:
        raise KnxVersionFehler(
            f"xknx {version} ist installiert, geprüft und unterstützt ist nur xknx {UNTERSTUETZTE_XKNX_VERSION}. "
            "Die Bridge sendet über eine interne xknx-Schnittstelle (cemi_handler.send_telegram), deren Verhalten "
            "nur für diese Version nachgewiesen ist. Die KNX-Kommunikation wird nicht gestartet.")


def standard_xknx(host, port=KNX_PORT_STANDARD):
    """XKNX für Tunneling über UDP; ohne xknx-Ratenbegrenzung, ohne Zustandsabfragen, ohne auto_reconnect."""
    return XKNX(connection_config=ConnectionConfig(connection_type=ConnectionType.TUNNELING, gateway_ip=host,
                                                   gateway_port=port, auto_reconnect=False),
                rate_limit=0, state_updater=False)


def _offene_aufgaben_beenden(loop):
    """
    Bricht alle noch ausstehenden Aufgaben der (nicht mehr laufenden) KNX-Schleife ab und arbeitet sie ab,
    einschliesslich ihrer finally-Blöcke, bevor die Schleife geschlossen wird (z. B. Wartungszyklus und Tick, die
    der Lebenszyklus bzw. der Vermittler in dieser Schleife betreiben). Läuft im KNX-Thread nach dem Hauptablauf.
    Je Runde höchstens AUFRAEUM_FRIST_S (keine Selbstblockade durch eine Aufgabe, die den Abbruch ignoriert);
    Fehler einzelner Aufgaben werden protokolliert. Rückgabe: Aufgaben, die danach noch ausstehen (sonst leer).
    """
    for _ in range(AUFRAEUM_RUNDEN):
        offen = {t for t in asyncio.all_tasks(loop) if not t.done()}
        if not offen:
            return set()
        for aufgabe in offen:
            aufgabe.cancel()
        loop.run_until_complete(asyncio.wait(offen, timeout=AUFRAEUM_FRIST_S))
        for aufgabe in offen:
            if not aufgabe.done() or aufgabe.cancelled():
                continue
            fehler = aufgabe.exception()
            if fehler is not None:
                log.warning("Aufgabe %s endete beim Aufräumen mit %s: %s", aufgabe.get_name(),
                            type(fehler).__name__, fehler)
    rest = {t for t in asyncio.all_tasks(loop) if not t.done()}
    if rest:
        log.warning("%d Aufgabe(n) der KNX-Schleife reagierten nicht auf den Abbruch.", len(rest))
    return rest


async def sende_telegramm(xknx, telegram):
    """
    Einzige Stelle mit der internen xknx-Sendeschnittstelle (Option B). Kehrt nach L_DATA_CON zurück; löst sonst
    CommunicationError bzw. ConfirmationError aus. Nur für xknx 3.20.0 geprüft.
    """
    await xknx.cemi_handler.send_telegram(telegram)


class KnxKanal:
    """
    KNX-Thread mit asyncio-Schleife, Verbindungssteuerung, Empfang und dem einzigen Sendeablauf des Sendewerks.

    Thread-Regeln: `starten()` und `im_kanal()` dürfen aus jedem Thread aufgerufen werden, `beenden()` ebenfalls:
    aus einem fremden Thread wartet es bis zum Ende des KNX-Threads (mit Frist); aus dem KNX-Thread selbst (z. B. in
    einem Ereignis-Rückruf) fordert es den Stopp nur an und kehrt sofort mit STOPP_ANGEFORDERT zurück.
    `annehmen()` und alle Zugriffe auf das Sendewerk nur in der KNX-Schleife (z. B. über `im_kanal()`).
    Der Rückruf `ereignis(KnxEreignis)` läuft in der KNX-Schleife. Die Uhr muss dieselbe sein wie die des
    Sendewerks.
    """

    def __init__(self, sendewerk, host=None, port=KNX_PORT_STANDARD, *, xknx_fabrik=None, ereignis=None,
                 wiederholung_s=WIEDERHOLUNG_S, uhr=time.monotonic, xknx_version=XKNX_VERSION):
        if xknx_fabrik is None:
            if not host:
                raise ValueError("KNX-Host fehlt.")
            xknx_fabrik = lambda: standard_xknx(host, port)          # noqa: E731
        if not wiederholung_s > 0:
            raise ValueError("Die Wartezeit für Verbindungsversuche muss grösser als 0 sein.")
        self._sendewerk = sendewerk
        self._fabrik = xknx_fabrik
        self._melden = ereignis or (lambda e: None)
        self._wiederholung = wiederholung_s
        self._uhr = uhr
        self._version = xknx_version
        self._thread = None
        self._thread_id = None
        self._loop = None
        self._bereit = threading.Event()
        self._xknx = None                 # nur gesetzt, solange xknx gestartet und verbunden ist
        self._verbunden = False
        self._nr = 0
        self.versuche = 0                 # Verbindungsversuche (Diagnose)
        self.verbindungen = 0             # erfolgreiche Verbindungen (Diagnose)

    # ------------------------------------------------------------------
    # Thread und Schleife
    # ------------------------------------------------------------------

    @property
    def loop(self):
        """asyncio-Schleife des KNX-Threads (für call_soon_threadsafe, z. B. aus dem MQTT-Kanal)."""
        return self._loop

    @property
    def laeuft(self):
        return self._thread is not None and self._thread.is_alive()

    @property
    def verbunden(self):
        return self._verbunden

    def starten(self, frist=5):
        """Prüft die xknx-Version und startet Thread und Schleife; verbindet im Hintergrund."""
        pruefe_xknx_version(self._version)
        if self._thread is not None:
            raise RuntimeError("Der KNX-Kanal wurde bereits gestartet.")
        self._thread = threading.Thread(target=self._thread_lauf, name="knx-kanal", daemon=True)
        self._thread.start()
        if not self._bereit.wait(frist):
            raise RuntimeError("Die KNX-Schleife ist nicht rechtzeitig gestartet.")

    def beenden(self, frist=STOPP_FRIST_S):
        """
        Beendet Sendeablauf, xknx und Schleife. Mehrfacher Aufruf ist erlaubt.

        Rückgabe:
        - True: der KNX-Thread ist beendet (oder wurde nie gestartet);
        - False: Aufruf aus einem fremden Thread, der KNX-Thread lief nach Ablauf der Frist noch;
        - STOPP_ANGEFORDERT (Wahrheitswert False): Aufruf aus dem KNX-Thread selbst. Der Stopp ist angefordert,
          das Beenden aber noch nicht abgeschlossen; es wird nicht gewartet (ein Thread kann nicht auf sich selbst
          warten). Die Schleife endet regulär, sobald der aufrufende Rückruf zurückgekehrt ist.
        """
        if self._thread is None:
            return True
        if threading.get_ident() == self._thread_id:
            self._stopp_anfordern()                       # bereits in der KNX-Schleife: direkt, ohne join
            return STOPP_ANGEFORDERT
        loop = self._loop
        if loop is not None and not loop.is_closed():
            try:
                loop.call_soon_threadsafe(self._stopp_anfordern)
            except RuntimeError:          # Schleife bereits beendet
                pass
        self._thread.join(frist)
        return not self._thread.is_alive()

    def im_kanal(self, funktion, *argumente):
        """Thread-sichere Übergabe eines Aufrufs in die KNX-Schleife (loop.call_soon_threadsafe)."""
        self._loop.call_soon_threadsafe(funktion, *argumente)

    def annehmen(self, befehl, angenommen=None, tabelle=None):
        """Übergibt einen KnxBefehl an das Sendewerk (nur in der KNX-Schleife) und weckt den Sendeablauf."""
        self._pruefe_thread()
        ok = self._sendewerk.annehmen(befehl, angenommen=angenommen, tabelle=tabelle)
        self._wecker.set()
        return ok

    def wecken(self):
        """Nach direkten Sendewerk-Aufrufen in der KNX-Schleife (z. B. konfigwechsel) den Sendeablauf wecken."""
        self._pruefe_thread()
        self._wecker.set()

    def _pruefe_thread(self):
        if threading.get_ident() != self._thread_id:
            raise RuntimeError("Aufruf nur in der KNX-Schleife erlaubt (über im_kanal übergeben).")

    def _thread_lauf(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        self._thread_id = threading.get_ident()
        try:
            loop.run_until_complete(self._hauptablauf())
        except Exception:
            log.exception("KNX-Kanal unerwartet beendet")
        finally:
            try:
                _offene_aufgaben_beenden(loop)            # auch nach einem unerwarteten Ende
            except Exception:                             # noqa: BLE001 – Schliessen darf nicht ausbleiben
                log.exception("Ausstehende Aufgaben der KNX-Schleife konnten nicht beendet werden")
            try:
                loop.run_until_complete(loop.shutdown_asyncgens())
            except Exception:                             # noqa: BLE001
                log.exception("Asynchrone Generatoren der KNX-Schleife konnten nicht beendet werden")
            finally:
                loop.close()

    def _stopp_anfordern(self):
        if getattr(self, "_stopp", None) is None:          # Schleife noch nicht im Hauptablauf
            return
        self._stopp.set()
        self._wecker.set()
        self._getrennt.set()

    # ------------------------------------------------------------------
    # Verbindung
    # ------------------------------------------------------------------

    async def _hauptablauf(self):
        self._stopp = asyncio.Event()
        self._wecker = asyncio.Event()
        self._getrennt = asyncio.Event()
        self._bereit.set()
        sender = asyncio.create_task(self._sendeablauf())
        try:
            while not self._stopp.is_set():
                await self._verbindung_halten()
                if not self._stopp.is_set():
                    await self._warten(self._wiederholung)
        finally:
            self._stopp.set()
            self._wecker.set()
            await sender                                  # laufender Sendevorgang wird abgeschlossen
            self._zustand_setzen(False, "KNX-Kanal beendet.")

    async def _verbindung_halten(self):
        """Ein Verbindungsversuch; bei Erfolg warten bis Unterbruch oder Stopp, danach xknx sauber beenden."""
        self.versuche += 1
        xknx = self._fabrik()
        abmelden = xknx.connection_manager.register_connection_state_changed_cb(
            lambda zustand: self._xknx_zustand(xknx, zustand))
        empfang = xknx.telegram_queue.register_telegram_received_cb(self._telegramm_empfangen)
        self._getrennt.clear()
        try:
            try:
                await xknx.start()
            except (XKNXException, OSError) as e:
                self._melden(KnxEreignis(VERSUCH_FEHLGESCHLAGEN, self._uhr(), verbunden=False,
                                         text=f"KNX-Verbindungsversuch {self.versuche} fehlgeschlagen: {e}; "
                                              f"neuer Versuch in {self._wiederholung} s."))
                return
            if xknx.connection_manager.state is XknxConnectionState.CONNECTED and not self._stopp.is_set():
                self._xknx = xknx
                self.verbindungen += 1
                self._zustand_setzen(True, "KNX verbunden.")
                await self._getrennt.wait()
        finally:
            await self._sendung_abwarten()
            self._xknx = None
            self._zustand_setzen(False, "KNX getrennt.")
            abmelden()
            xknx.telegram_queue.unregister_telegram_received_cb(empfang)
            try:
                await xknx.stop()
            except Exception as e:                        # Aufräumen darf den Kanal nicht beenden
                log.warning("xknx.stop() fehlgeschlagen: %s", e)

    def _xknx_zustand(self, xknx, zustand):
        """Rückruf von xknx (KNX-Schleife). Nur der Verlust der aktiven Verbindung ist hier massgebend."""
        if xknx is self._xknx and zustand is not XknxConnectionState.CONNECTED:
            self._xknx = None
            self._zustand_setzen(False, f"KNX-Verbindung unterbrochen ({zustand.value}).")
            self._getrennt.set()

    def _zustand_setzen(self, verbunden, text):
        if verbunden == self._verbunden:
            return
        self._verbunden = verbunden
        self._sendewerk.verbindung(verbunden)             # getrennt: ausstehende Befehle verwerfen (AP7.4b)
        self._melden(KnxEreignis(VERBINDUNG, self._uhr(), verbunden=verbunden, text=text))
        self._wecker.set()

    async def _warten(self, sekunden):
        try:
            await asyncio.wait_for(self._stopp.wait(), sekunden)
        except TimeoutError:
            pass

    # ------------------------------------------------------------------
    # Empfang
    # ------------------------------------------------------------------

    def _telegramm_empfangen(self, telegram):
        """Rückruf von xknx (KNX-Schleife) für jedes verarbeitete Gruppentelegramm."""
        if telegram.direction is not TelegramDirection.INCOMING:
            return                                        # ausgehende werden selbst erfasst (kein Doppel)
        if not isinstance(telegram.destination_address, GroupAddress):
            return
        payload = telegram.payload
        quelle = str(telegram.source_address)
        if isinstance(payload, GroupValueWrite):
            dienst = "write"
        elif isinstance(payload, GroupValueResponse):
            dienst = "response"
        elif isinstance(payload, GroupValueRead):
            dienst = "read"
        else:
            dienst = type(payload).__name__
        xknx = self._xknx
        if xknx is not None and telegram.source_address == xknx.current_address:
            art, text = ECHO, "eigenes Telegramm (S5), nur Monitor"
        elif dienst in ("write", "response"):
            art, text = EMPFANGEN, ""
        else:
            art, text = IGNORIERT, "nicht beantwortet" if dienst == "read" else "nicht unterstützter Dienst"
        self._melden(KnxEreignis(art, self._uhr(), richtung=EINGEHEND, ga=str(telegram.destination_address),
                                 dienst=dienst, nutzdaten=getattr(payload, "value", None), quelle=quelle,
                                 text=text))

    # ------------------------------------------------------------------
    # Senden (einziger Sendeablauf)
    # ------------------------------------------------------------------

    async def _sendeablauf(self):
        self._sendet = asyncio.Event()
        self._sendet.set()                                # «nicht beschäftigt»
        while not self._stopp.is_set():
            befehl = self._sendewerk.entnehmen() if self._xknx is not None else None
            if befehl is None:
                self._wecker.clear()
                faellig = self._sendewerk.faellig_ab()
                warten = None if faellig is None or self._xknx is None else max(0.0, float(faellig) - self._uhr())
                try:
                    await asyncio.wait_for(self._wecker.wait(), warten)
                except TimeoutError:
                    pass
                continue
            await self._senden(self._xknx, befehl)

    async def _senden(self, xknx, befehl):
        self._sendet.clear()
        self._nr += 1
        nr = self._nr
        self._melden(KnxEreignis(SENDEVERSUCH, self._uhr(), richtung=AUSGEHEND, ga=befehl.ga, dienst="write",
                                 nutzdaten=befehl.nutzdaten, nr=nr, befehl=befehl))
        fehler = None
        try:
            telegram = Telegram(destination_address=GroupAddress(befehl.ga), payload=GroupValueWrite(befehl.nutzdaten))
            await sende_telegramm(xknx, telegram)
        except ConfirmationError as e:
            fehler = f"keine Bestätigung (L_DATA_CON): {e}"
        except CommunicationError as e:
            fehler = f"Kommunikationsfehler: {e}"
        except XKNXException as e:
            fehler = f"xknx-Fehler: {e}"
        except asyncio.CancelledError:
            self._abschliessen(befehl, nr, "Senden abgebrochen")
            raise
        except Exception as e:                            # z. B. ungültige Nutzdaten
            log.exception("Unerwarteter Fehler beim Senden")
            fehler = f"unerwarteter Fehler: {e!r}"
        self._abschliessen(befehl, nr, fehler)

    def _abschliessen(self, befehl, nr, fehler):
        self._sendewerk.gesendet(befehl, fehler)          # erst nach dem tatsächlichen Abschluss
        self._melden(KnxEreignis(GESENDET if fehler is None else SENDEFEHLER, self._uhr(), richtung=AUSGEHEND,
                                 ga=befehl.ga, dienst="write", nutzdaten=befehl.nutzdaten, nr=nr, befehl=befehl,
                                 text=fehler or ""))
        self._sendet.set()

    async def _sendung_abwarten(self):
        sendet = getattr(self, "_sendet", None)
        if sendet is not None:
            await sendet.wait()

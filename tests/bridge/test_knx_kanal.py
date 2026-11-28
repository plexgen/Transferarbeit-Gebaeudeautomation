"""
Tests des KNX-Kanals, Etappe AP7.4c, offline.

Verwendet wird das installierte xknx 3.20.0 mit allen eigenen Schichten (XKNX, CEMIHandler, TelegramQueue,
ConnectionManager); ersetzt ist nur die KNX/IP-Schnittstelle (`xknx.knxip_interface`) durch eine Fälschung, die
CEMI-Frames entgegennimmt und Bestätigungen bzw. Empfangstelegramme als rohe CEMI-Bytes zurückgibt – wie ein
Tunnel-Gateway. Netzwerkzugriffe der asyncio-Schleife sind in allen Tests gesperrt.

Vertragstests Option B (Abschnitt «TestVertragOptionB»):
1. send_telegram kehrt erst nach L_DATA_CON zurück;
2. getrennt → CommunicationError (auch mit der echten, nicht gestarteten KNX/IP-Schnittstelle) → Sendefehler;
3. keine Bestätigung → ConfirmationError nach dem xknx-Timeout von 3 s → Sendefehler.
"""

import ast
import asyncio
import logging
import threading
import time
import unittest
from unittest import mock

import _pfad
from xknx import XKNX
from xknx.cemi import CEMIFrame, CEMILData, CEMIMessageCode
from xknx.cemi import cemi_handler as xknx_cemi_handler
from xknx.core import XknxConnectionState, XknxConnectionType
from xknx.dpt import DPTArray, DPTBinary
from xknx.exceptions import CommunicationError, ConfirmationError
from xknx.io import ConnectionConfig
from xknx.telegram import GroupAddress, IndividualAddress, Telegram, TelegramDirection
from xknx.telegram.apci import GroupValueRead, GroupValueResponse, GroupValueWrite

from bridge import knx_kanal as kk
from bridge.engine import KnxBefehl
from bridge.knx_kanal import KnxKanal, KnxVersionFehler
from bridge.sendewerk import Sendewerk

logging.getLogger("xknx").addHandler(logging.NullHandler())   # erwartete xknx-Warnungen nicht auf der Konsole

EIGENE_ADRESSE = "1.1.250"
FREMDE_ADRESSE = "1.1.5"


def befehl(ga="1/0/1", wert=1, quelle="Test"):
    return KnxBefehl(ga=ga, dpt="1.001", nutzdaten=DPTBinary(wert), quelle=quelle)


class Steuerung:
    """Gemeinsamer Zustand der gefälschten Schnittstellen eines Tests."""

    def __init__(self):
        self.start_fehler = 0          # so viele Starts schlagen fehl
        self.modus = "bestaetigen"     # bestaetigen | getrennt | still | Funktion(ga) → einer davon
        self.verzoegerung = 0.01       # bis zur Bestätigung L_DATA_CON
        self.versuche = []             # Zeitpunkte der Startversuche
        self.gesendet = []             # (Zeit, GA, CEMI)
        self.stops = 0
        self.aktiv = None              # zuletzt erfolgreich gestartete Schnittstelle
        self.instanzen = []


class FakeSchnittstelle:
    """Ersatz für xknx.io.KNXIPInterface: keine Sockets, Verhalten wie ein Tunnel-Gateway."""

    def __init__(self, xknx, s):
        self.xknx, self.s = xknx, s
        self.connection_config = ConnectionConfig()
        self.verbunden = False

    async def start(self):
        self.s.versuche.append(time.monotonic())
        if self.s.start_fehler > 0:
            self.s.start_fehler -= 1
            raise CommunicationError("simuliert: Gateway nicht erreichbar")
        self.xknx.current_address = IndividualAddress(EIGENE_ADRESSE)
        self.verbunden = True
        self.xknx.connection_manager.connection_state_changed(XknxConnectionState.CONNECTED,
                                                              XknxConnectionType.TUNNEL_UDP)
        self.s.aktiv = self

    async def stop(self):
        self.s.stops += 1
        self.verbunden = False
        self.xknx.connection_manager.connection_state_changed(XknxConnectionState.DISCONNECTED)

    async def send_cemi(self, cemi):
        ga = str(cemi.data.telegram().destination_address)
        self.s.gesendet.append((time.monotonic(), ga, cemi))
        modus = self.s.modus(ga) if callable(self.s.modus) else self.s.modus
        if modus == "getrennt" or not self.verbunden:
            raise CommunicationError("KNX/IP interface not connected")
        if modus == "bestaetigen":
            bestaetigung = CEMIFrame(code=CEMIMessageCode.L_DATA_CON, data=cemi.data).to_knx()
            asyncio.get_running_loop().call_later(self.s.verzoegerung, self.xknx.cemi_handler.handle_raw_cemi,
                                                  bestaetigung)
        # «still»: keine Bestätigung

    # Hilfen für Tests (in der KNX-Schleife aufrufen)
    def unterbrechen(self):
        self.verbunden = False
        self.xknx.connection_manager.connection_state_changed(XknxConnectionState.DISCONNECTED)

    def empfangen(self, telegram):
        daten = CEMILData.init_from_telegram(telegram)
        self.xknx.cemi_handler.handle_raw_cemi(CEMIFrame(code=CEMIMessageCode.L_DATA_IND, data=daten).to_knx())


def fabrik_fuer(s):
    def fabrik():
        x = XKNX(rate_limit=0, state_updater=False)
        x.knxip_interface = FakeSchnittstelle(x, s)
        s.instanzen.append(x)
        return x
    return fabrik


def warte_bis(bedingung, timeout=5.0):
    ende = time.monotonic() + timeout
    while time.monotonic() < ende:
        if bedingung():
            return True
        time.sleep(0.005)
    return bedingung()


def netz_sperren(test):
    def verboten(*a, **k):
        raise AssertionError("Netzwerkzugriff im Test")
    for name in ("create_datagram_endpoint", "create_connection", "sock_connect"):
        p = mock.patch.object(asyncio.BaseEventLoop, name, verboten)
        p.start()
        test.addCleanup(p.stop)


class Pruefstand:
    def __init__(self, test, r=20, q=100, g=2.0, wiederholung_s=0.05, **kw):
        self.test = test
        self.s = Steuerung()
        self.meldungen = []
        self.werk = Sendewerk(r, q, g, time.monotonic, melden=self.meldungen.append)
        self.ereignisse = []
        self.kanal = KnxKanal(self.werk, xknx_fabrik=fabrik_fuer(self.s), ereignis=self.ereignisse.append,
                              wiederholung_s=wiederholung_s, **kw)
        test.addCleanup(self.kanal.beenden)

    def starten(self, verbunden=True):
        self.kanal.starten()
        if verbunden:
            self.test.assertTrue(warte_bis(lambda: self.kanal.verbunden), "keine Verbindung")

    def im_loop(self, funktion, *argumente):
        async def lauf():
            return funktion(*argumente)
        return asyncio.run_coroutine_threadsafe(lauf(), self.kanal.loop).result(5)

    def annehmen(self, *befehle):
        return [self.im_loop(self.kanal.annehmen, b) for b in befehle]

    def arten(self, *arten):
        return [e for e in list(self.ereignisse) if e.art in arten]


# ------------------------------------------------------------------
# Versionsschutz
# ------------------------------------------------------------------

class TestVersion(unittest.TestCase):
    def test_installierte_version_ist_die_gepruefte(self):
        self.assertEqual(kk.XKNX_VERSION, "3.20.0")
        self.assertEqual(kk.UNTERSTUETZTE_XKNX_VERSION, "3.20.0")
        kk.pruefe_xknx_version()

    def test_andere_version_startet_nicht(self):
        for version in ("3.21.0", "3.19.2", "4.0.0", ""):
            with self.subTest(version=version):
                aufrufe = []
                kanal = KnxKanal(Sendewerk(20, 100, 2.0, time.monotonic), xknx_fabrik=lambda: aufrufe.append(1),
                                 xknx_version=version)
                with self.assertRaises(KnxVersionFehler) as cm:
                    kanal.starten()
                self.assertIn(f"xknx {version} ist installiert", str(cm.exception))
                self.assertIn("nicht gestartet", str(cm.exception))
                self.assertFalse(kanal.laeuft)
                self.assertIsNone(kanal.loop)
                self.assertEqual(aufrufe, [])               # keine XKNX-Instanz erzeugt

    def test_standard_xknx_ohne_eigene_rate_und_ohne_auto_reconnect(self):
        x = kk.standard_xknx("192.0.2.1", 3671)             # nur erzeugt, nicht gestartet
        cfg = x.knxip_interface.connection_config
        self.assertEqual((x.rate_limit, cfg.auto_reconnect, cfg.gateway_ip, cfg.gateway_port, cfg.connection_type.name),
                         (0, False, "192.0.2.1", 3671, "TUNNELING"))
        self.assertEqual(kk.WIEDERHOLUNG_S, 3)


# ------------------------------------------------------------------
# Vertragstests Option B (verbindlich)
# ------------------------------------------------------------------

class TestVertragOptionB(unittest.TestCase):
    def setUp(self):
        netz_sperren(self)

    def test_1_erfolg_erst_nach_l_data_con(self):
        s = Steuerung()
        s.verzoegerung = 0.3

        async def ablauf():
            x = fabrik_fuer(s)()
            x.knxip_interface.verbunden = True
            t = Telegram(destination_address=GroupAddress("1/0/1"), payload=GroupValueWrite(DPTBinary(1)))
            beginn = time.monotonic()
            aufgabe = asyncio.create_task(kk.sende_telegramm(x, t))
            await asyncio.sleep(0.15)
            vorher = (aufgabe.done(), len(s.gesendet), x.connection_manager.cemi_count_outgoing)
            await aufgabe                                    # löst keine Ausnahme aus
            return vorher, time.monotonic() - beginn, x.connection_manager.cemi_count_outgoing
        vorher, dauer, gezaehlt = asyncio.run(ablauf())
        self.assertEqual(vorher, (False, 1, 0))             # CEMI übergeben, aber noch nicht bestätigt
        self.assertGreaterEqual(dauer, 0.29)
        self.assertEqual(gezaehlt, 1)

    def test_1_im_kanal_ausgefuehrt_erst_nach_bestaetigung(self):
        p = Pruefstand(self)
        p.s.verzoegerung = 0.3
        p.starten()
        p.annehmen(befehl())
        self.assertTrue(warte_bis(lambda: p.arten(kk.SENDEVERSUCH)))
        self.assertEqual((p.werk.zaehler["ausgefuehrt"], p.werk.im_versand is not None), (0, True))
        self.assertEqual(p.arten(kk.GESENDET), [])
        self.assertTrue(warte_bis(lambda: p.werk.zaehler["ausgefuehrt"] == 1))
        g = p.arten(kk.GESENDET)[0]
        self.assertGreaterEqual(g.zeit - p.arten(kk.SENDEVERSUCH)[0].zeit, 0.29)
        self.assertEqual((g.richtung, g.ga, g.nr, p.werk.zaehler["sendefehler"]), (kk.AUSGEHEND, "1/0/1", 1, 0))

    def test_2_getrennt_communication_error(self):
        async def ablauf():
            x = XKNX(rate_limit=0, state_updater=False)     # echte KNX/IP-Schnittstelle, nicht gestartet
            t = Telegram(destination_address=GroupAddress("1/0/1"), payload=GroupValueWrite(DPTBinary(1)))
            with self.assertRaises(CommunicationError) as cm:
                await kk.sende_telegramm(x, t)
            self.assertNotIsInstance(cm.exception, ConfirmationError)
            return str(cm.exception), x.connection_manager.cemi_count_outgoing_error
        text, fehler = asyncio.run(ablauf())
        self.assertIn("not connected", text)
        self.assertEqual(fehler, 1)

    def test_2_im_kanal_als_sendefehler(self):
        p = Pruefstand(self)
        p.s.modus = "getrennt"
        p.starten()
        p.annehmen(befehl(quelle="A"), befehl(ga="1/0/2", quelle="B"))
        self.assertTrue(warte_bis(lambda: p.werk.zaehler["sendefehler"] == 2))
        self.assertEqual((p.werk.zaehler["ausgefuehrt"], len(p.s.gesendet)), (0, 2))   # keine Wiederholung
        self.assertTrue(all("Kommunikationsfehler" in e.text for e in p.arten(kk.SENDEFEHLER)))
        self.assertTrue(any("«A»: Sendefehler (Kommunikationsfehler" in m.text for m in p.meldungen))
        self.assertTrue(p.werk.bilanz_ok())

    def test_3_ohne_bestaetigung_confirmation_error_nach_3_s(self):
        self.assertEqual(xknx_cemi_handler.REQUEST_TO_CONFIRMATION_TIMEOUT, 3)
        s = Steuerung()
        s.modus = "still"

        async def ablauf():
            x = fabrik_fuer(s)()
            x.knxip_interface.verbunden = True
            t = Telegram(destination_address=GroupAddress("1/0/1"), payload=GroupValueWrite(DPTBinary(1)))
            beginn = time.monotonic()
            with self.assertRaises(ConfirmationError):
                await kk.sende_telegramm(x, t)
            return time.monotonic() - beginn, x.connection_manager.cemi_count_outgoing_error
        dauer, fehler = asyncio.run(ablauf())
        self.assertGreaterEqual(dauer, 2.95)
        self.assertLess(dauer, 4.0)
        self.assertEqual(fehler, 1)

    def test_3_im_kanal_als_sendefehler(self):
        p = Pruefstand(self, g=10.0)
        p.s.modus = "still"
        p.starten()
        p.annehmen(befehl(quelle="A"), befehl(ga="1/0/2", quelle="B"))
        self.assertTrue(warte_bis(lambda: p.werk.zaehler["sendefehler"] == 1, timeout=5))
        fehler = p.arten(kk.SENDEFEHLER)[0]
        versuch = p.arten(kk.SENDEVERSUCH)[0]
        self.assertGreaterEqual(fehler.zeit - versuch.zeit, 2.95)
        self.assertIn("keine Bestätigung (L_DATA_CON)", fehler.text)
        self.assertEqual(len(p.arten(kk.SENDEVERSUCH)), 2)  # B erst nach Abschluss von A, nicht parallel
        self.assertEqual(p.werk.zaehler["ausgefuehrt"], 0)


# ------------------------------------------------------------------
# Thread, Schleife, Verbindung
# ------------------------------------------------------------------

class TestLebenszyklus(unittest.TestCase):
    def setUp(self):
        netz_sperren(self)

    def test_starten_und_beenden(self):
        p = Pruefstand(self)
        p.starten()
        self.assertTrue(p.kanal.laeuft)
        self.assertTrue(p.kanal.loop.is_running())
        self.assertTrue(p.werk.verbunden)
        threads = {t.name for t in threading.enumerate()}
        self.assertIn("knx-kanal", threads)
        self.assertTrue(p.kanal.beenden(frist=5))
        self.assertFalse(p.kanal.laeuft)
        self.assertTrue(p.kanal.loop.is_closed())
        self.assertEqual(p.s.stops, 1)                       # xknx.stop() → Schnittstelle gestoppt
        self.assertFalse(p.werk.verbunden)
        self.assertTrue(p.kanal.beenden())                   # wiederholbar

    def test_beenden_wartet_laufenden_sendevorgang_ab(self):
        p = Pruefstand(self)
        p.s.verzoegerung = 0.3
        p.starten()
        p.annehmen(befehl())
        self.assertTrue(warte_bis(lambda: p.arten(kk.SENDEVERSUCH)))
        self.assertTrue(p.kanal.beenden(frist=5))
        self.assertEqual((p.werk.zaehler["ausgefuehrt"], p.werk.im_versand), (1, None))
        self.assertTrue(p.werk.bilanz_ok())

    def test_erstverbindung_scheitert_dann_erfolg(self):
        p = Pruefstand(self)
        p.s.start_fehler = 2
        p.starten()
        self.assertEqual((p.kanal.versuche, p.kanal.verbindungen), (3, 1))
        fehl = p.arten(kk.VERSUCH_FEHLGESCHLAGEN)
        self.assertEqual(len(fehl), 2)
        self.assertIn("Gateway nicht erreichbar", fehl[0].text)
        self.assertEqual([e.verbunden for e in p.arten(kk.VERBINDUNG)], [True])
        self.assertEqual(len(p.s.instanzen), 3)              # jede Wiederholung mit neuer XKNX-Instanz

    def test_takt_drei_sekunden(self):
        p = Pruefstand(self, wiederholung_s=kk.WIEDERHOLUNG_S)
        p.s.start_fehler = 1
        p.kanal.starten()
        self.assertTrue(warte_bis(lambda: p.kanal.verbunden, timeout=5))
        abstand = p.s.versuche[1] - p.s.versuche[0]
        self.assertGreaterEqual(abstand, 2.95)
        self.assertLess(abstand, 3.5)

    def test_unterbruch_und_wiederverbindung(self):
        p = Pruefstand(self)
        p.starten()
        erste = p.s.aktiv
        p.im_loop(erste.unterbrechen)
        self.assertTrue(warte_bis(lambda: p.kanal.verbindungen == 2 and p.kanal.verbunden))
        self.assertEqual([e.verbunden for e in p.arten(kk.VERBINDUNG)], [True, False, True])
        self.assertIn("unterbrochen", p.arten(kk.VERBINDUNG)[1].text)
        self.assertIsNot(p.s.aktiv, erste)
        self.assertGreaterEqual(p.s.stops, 1)                # alte Instanz sauber gestoppt

    def test_unterbruch_verwirft_wartende_und_sendet_nichts_nach(self):
        p = Pruefstand(self, r=1)
        p.starten()
        p.annehmen(befehl(quelle="A"), befehl(ga="1/0/2", quelle="B"), befehl(ga="1/0/3", quelle="C"))
        self.assertTrue(warte_bis(lambda: p.werk.zaehler["ausgefuehrt"] == 1))
        p.im_loop(p.s.aktiv.unterbrechen)
        self.assertTrue(warte_bis(lambda: p.werk.zaehler["verworfen_unterbruch"] == 2))
        self.assertTrue(warte_bis(lambda: p.kanal.verbunden))
        time.sleep(1.3)                                       # länger als der Mindestabstand 1/r
        self.assertEqual([ga for _, ga, _ in p.s.gesendet], ["1/0/1"])
        self.assertTrue(any("KNX getrennt: 2 ausstehende Befehle verworfen." == m.text for m in p.meldungen))
        self.assertEqual(p.annehmen(befehl(ga="1/0/9")), [True])           # nach Wiederverbindung angenommen
        self.assertTrue(warte_bis(lambda: p.werk.zaehler["ausgefuehrt"] == 2))
        self.assertTrue(p.werk.bilanz_ok())

    def test_waehrend_getrennt_abgelehnt(self):
        p = Pruefstand(self)
        p.s.start_fehler = 1000
        p.starten(verbunden=False)
        self.assertTrue(warte_bis(lambda: p.kanal.versuche >= 2))
        self.assertEqual(p.annehmen(befehl()), [False])
        self.assertEqual(p.werk.zaehler["abgelehnt_getrennt"], 1)
        self.assertEqual(p.s.gesendet, [])

    def test_keine_leseanforderungen_beim_start(self):
        p = Pruefstand(self)
        p.starten()
        time.sleep(0.2)
        self.assertEqual(p.s.gesendet, [])

    def test_annehmen_nur_in_der_knx_schleife(self):
        p = Pruefstand(self)
        p.starten()
        with self.assertRaises(RuntimeError):
            p.kanal.annehmen(befehl())
        with self.assertRaises(RuntimeError):
            p.kanal.wecken()


class TestBeenden(unittest.TestCase):
    """Korrektur AP7.4c: beenden() aus fremdem und aus dem eigenen KNX-Thread, wiederholt."""

    def setUp(self):
        netz_sperren(self)

    def test_aus_fremdem_thread(self):
        p = Pruefstand(self)
        p.starten()
        ergebnis, fehler = [], []

        def fremd():
            try:
                ergebnis.append(p.kanal.beenden(frist=5))
            except Exception as e:                       # pragma: no cover – darf nicht auftreten
                fehler.append(e)
        t = threading.Thread(target=fremd, name="fremd")
        t.start()
        t.join(10)
        self.assertEqual((fehler, ergebnis), ([], [True]))       # wartet bis zum Ende
        self.assertFalse(p.kanal.laeuft)
        self.assertTrue(p.kanal.loop.is_closed())
        self.assertEqual(p.s.stops, 1)

    def test_aus_dem_knx_thread_im_rueckruf(self):
        p = Pruefstand(self)
        ergebnisse, fehler, threads = [], [], []
        original = p.kanal._melden

        def rueckruf(ereignis):
            original(ereignis)
            if ereignis.art == kk.VERBINDUNG and ereignis.verbunden and not ergebnisse:
                threads.append(threading.current_thread().name)
                try:
                    ergebnisse.append(p.kanal.beenden())          # aus dem eigenen Thread
                    ergebnisse.append(p.kanal.beenden(frist=0))   # wiederholt, ebenfalls ohne Fehler
                except Exception as e:
                    fehler.append(e)
        p.kanal._melden = rueckruf
        p.kanal.starten()
        self.assertTrue(warte_bis(lambda: not p.kanal.laeuft), "KNX-Thread endet nicht")
        self.assertEqual(fehler, [])                             # kein «cannot join current thread»
        self.assertEqual(threads, ["knx-kanal"])
        self.assertEqual(ergebnisse, [kk.STOPP_ANGEFORDERT, kk.STOPP_ANGEFORDERT])
        self.assertTrue(all(e is kk.STOPP_ANGEFORDERT and not e for e in ergebnisse))
        self.assertIsNot(ergebnisse[0], True)                   # «noch nicht abgeschlossen»
        self.assertIsNot(ergebnisse[0], False)                  # eindeutig von «Frist abgelaufen» getrennt
        # Kontrolliertes Ende der Schleife: xknx gestoppt, Verbindung abgemeldet, Schleife geschlossen
        self.assertTrue(p.kanal.loop.is_closed())
        self.assertEqual(p.s.stops, 1)
        self.assertFalse(p.werk.verbunden)
        self.assertEqual([e.verbunden for e in p.arten(kk.VERBINDUNG)], [True, False])
        self.assertTrue(p.kanal.beenden())                       # danach aus fremdem Thread: abgeschlossen

    def test_aus_dem_knx_thread_ueber_im_kanal_mit_laufendem_sendevorgang(self):
        p = Pruefstand(self)
        p.s.verzoegerung = 0.3
        p.starten()
        p.annehmen(befehl())
        self.assertTrue(warte_bis(lambda: p.arten(kk.SENDEVERSUCH)))
        ergebnis = []
        p.kanal.im_kanal(lambda: ergebnis.append(p.kanal.beenden()))
        self.assertTrue(warte_bis(lambda: not p.kanal.laeuft))
        self.assertEqual(ergebnis, [kk.STOPP_ANGEFORDERT])
        self.assertEqual((p.werk.zaehler["ausgefuehrt"], p.werk.im_versand), (1, None))   # Sendung abgeschlossen
        self.assertTrue(p.werk.bilanz_ok())

    def test_wiederholtes_beenden(self):
        p = Pruefstand(self)
        self.assertIs(p.kanal.beenden(), True)                  # nie gestartet
        p.starten()
        self.assertIs(p.kanal.beenden(frist=5), True)
        for _ in range(3):
            self.assertIs(p.kanal.beenden(frist=0), True)       # bereits beendet, ohne Fehler
        ergebnis = []
        t = threading.Thread(target=lambda: ergebnis.append(p.kanal.beenden()))
        t.start()
        t.join(5)
        self.assertEqual(ergebnis, [True])
        self.assertEqual(p.s.stops, 1)                           # xknx nur einmal gestoppt

    def test_frist_abgelaufen_ist_false_nicht_angefordert(self):
        p = Pruefstand(self)
        p.s.verzoegerung = 0.5
        p.starten()
        p.annehmen(befehl())
        self.assertTrue(warte_bis(lambda: p.arten(kk.SENDEVERSUCH)))
        ergebnis = p.kanal.beenden(frist=0.05)                   # Sendevorgang läuft noch
        self.assertIs(ergebnis, False)
        self.assertIsNot(ergebnis, kk.STOPP_ANGEFORDERT)
        self.assertIs(p.kanal.beenden(frist=5), True)


# ------------------------------------------------------------------
# Senden und Empfang
# ------------------------------------------------------------------

class TestSendenUndEmpfang(unittest.TestCase):
    def setUp(self):
        netz_sperren(self)

    def test_reihenfolge_abstand_und_nie_parallel(self):
        p = Pruefstand(self, r=20)
        p.starten()
        gas = [f"1/0/{i}" for i in range(1, 7)]
        p.annehmen(*[befehl(ga=ga, quelle=ga) for ga in gas])
        self.assertTrue(warte_bis(lambda: p.werk.zaehler["ausgefuehrt"] == 6))
        self.assertEqual([ga for _, ga, _ in p.s.gesendet], gas)          # Reihenfolge des Sendewerks
        zeiten = [z for z, _, _ in p.s.gesendet]
        self.assertTrue(all(b - a >= 0.045 for a, b in zip(zeiten, zeiten[1:])), zeiten)   # ≥ 1/r (Uhr-Toleranz)
        folge = [(e.art, e.nr) for e in p.arten(kk.SENDEVERSUCH, kk.GESENDET, kk.SENDEFEHLER)]
        self.assertEqual(folge, [x for n in range(1, 7) for x in ((kk.SENDEVERSUCH, n), (kk.GESENDET, n))])
        self.assertTrue(p.werk.bilanz_ok())

    def test_erfolg_und_fehler_gemischt(self):
        p = Pruefstand(self)
        p.s.modus = lambda ga: "getrennt" if ga == "1/0/2" else "bestaetigen"
        p.starten()
        p.annehmen(befehl(ga="1/0/1"), befehl(ga="1/0/2", quelle="Fehler"), befehl(ga="1/0/3"))
        self.assertTrue(warte_bis(lambda: p.werk.zaehler["ausgefuehrt"] + p.werk.zaehler["sendefehler"] == 3))
        self.assertEqual((p.werk.zaehler["ausgefuehrt"], p.werk.zaehler["sendefehler"]), (2, 1))
        self.assertEqual([(e.art, e.ga) for e in p.arten(kk.GESENDET, kk.SENDEFEHLER)],
                         [(kk.GESENDET, "1/0/1"), (kk.SENDEFEHLER, "1/0/2"), (kk.GESENDET, "1/0/3")])
        self.assertEqual(len(p.s.gesendet), 3)                              # keine Wiederholung

    def test_ausgehende_erscheinen_nicht_als_empfang(self):
        p = Pruefstand(self)
        p.starten()
        p.annehmen(befehl())
        self.assertTrue(warte_bis(lambda: p.werk.zaehler["ausgefuehrt"] == 1))
        time.sleep(0.05)
        self.assertEqual([e for e in p.ereignisse if e.richtung == kk.EINGEHEND], [])
        self.assertEqual(len(p.arten(kk.GESENDET)), 1)                     # genau ein Eintrag, kein Doppel

    def test_empfang_klassifiziert(self):
        p = Pruefstand(self)
        p.starten()
        fremd = IndividualAddress(FREMDE_ADRESSE)
        telegramme = [
            Telegram(GroupAddress("3/0/1"), payload=GroupValueWrite(DPTBinary(1)), source_address=fremd),
            Telegram(GroupAddress("3/0/2"), payload=GroupValueResponse(DPTArray((0x80,))), source_address=fremd),
            Telegram(GroupAddress("3/0/3"), payload=GroupValueRead(), source_address=fremd),
            Telegram(GroupAddress("3/0/4"), payload=GroupValueWrite(DPTBinary(0)),
                     source_address=IndividualAddress(EIGENE_ADRESSE)),
        ]
        for t in telegramme:
            p.im_loop(p.s.aktiv.empfangen, t)
        self.assertTrue(warte_bis(lambda: len([e for e in p.ereignisse if e.richtung == kk.EINGEHEND]) == 4))
        ein = [e for e in p.ereignisse if e.richtung == kk.EINGEHEND]
        self.assertEqual([(e.art, e.ga, e.dienst, e.quelle) for e in ein], [
            (kk.EMPFANGEN, "3/0/1", "write", FREMDE_ADRESSE),
            (kk.EMPFANGEN, "3/0/2", "response", FREMDE_ADRESSE),
            (kk.IGNORIERT, "3/0/3", "read", FREMDE_ADRESSE),
            (kk.ECHO, "3/0/4", "write", EIGENE_ADRESSE)])
        self.assertEqual((ein[0].nutzdaten, ein[1].nutzdaten), (DPTBinary(1), DPTArray((0x80,))))
        self.assertEqual(p.s.gesendet, [])                                  # Read nicht beantwortet

    def test_ereignis_rueckruf_in_der_knx_schleife(self):
        threads = []
        p = Pruefstand(self)
        p.kanal._melden = lambda e: threads.append(threading.current_thread().name)
        p.starten()
        self.assertTrue(threads)
        self.assertEqual(set(threads), {"knx-kanal"})


class TestAufgabenBeimEnde(unittest.TestCase):
    """Korrektur AP7.4e-4c: ausstehende Aufgaben der KNX-Schleife werden vor dem Schliessen beendet."""

    def setUp(self):
        netz_sperren(self)

    @staticmethod
    def aufgabe_anlegen(loop, name, finally_fehler=None, ignoriert=False):
        """Legt in der KNX-Schleife eine hängende Aufgabe an (wie Wartungszyklus oder Tick)."""
        zustand = {"abgebrochen": False, "finally": False}

        async def lauf():
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                zustand["abgebrochen"] = True
                while ignoriert:                                   # ignoriert jeden Abbruch
                    try:
                        await asyncio.sleep(10)
                    except asyncio.CancelledError:
                        pass
                raise
            finally:
                if not ignoriert:                                  # (sture Aufgabe: kein await beim Schliessen)
                    await asyncio.sleep(0)                         # finally mit await wird ganz abgearbeitet
                zustand["finally"] = True
                if finally_fehler is not None:
                    raise finally_fehler

        async def anlegen():
            return asyncio.get_running_loop().create_task(lauf(), name=name)
        return asyncio.run_coroutine_threadsafe(anlegen(), loop).result(5), zustand

    def test_1_regulaeres_ende_mit_ausstehender_aufgabe(self):
        p = Pruefstand(self)
        p.starten()
        loop = p.kanal.loop
        aufgabe, zustand = self.aufgabe_anlegen(loop, "wartung")
        self.assertIs(p.kanal.beenden(frist=5), True)
        self.assertTrue(aufgabe.cancelled())
        self.assertEqual(zustand, {"abgebrochen": True, "finally": True})
        self.assertTrue(loop.is_closed())
        self.assertEqual(asyncio.all_tasks(loop), set())                       # 6. nichts mehr ausstehend

    def test_2_unerwartetes_ende_mit_wartungsaufgabe(self):
        s = Steuerung()
        aufrufe = []

        def fabrik():
            aufrufe.append(1)
            if len(aufrufe) == 1:
                s.start_fehler = 1                                             # erster Versuch scheitert normal
                return fabrik_fuer(s)()
            raise RuntimeError("simuliert: unerwarteter Fehler im KNX-Thread")
        werk = Sendewerk(20, 100, 2.0, time.monotonic)
        kanal = KnxKanal(werk, xknx_fabrik=fabrik, wiederholung_s=0.3)
        self.addCleanup(kanal.beenden)
        with self.assertLogs("bridge.knx_kanal", "ERROR") as protokoll:
            kanal.starten()
            loop = kanal.loop
            aufgabe, zustand = self.aufgabe_anlegen(loop, "wartung")
            self.assertTrue(warte_bis(lambda: not kanal.laeuft, timeout=5))
        self.assertTrue(any("KNX-Kanal unerwartet beendet" in z for z in protokoll.output))
        self.assertTrue(aufgabe.cancelled())
        self.assertEqual(zustand, {"abgebrochen": True, "finally": True})
        self.assertTrue(loop.is_closed())
        self.assertEqual(asyncio.all_tasks(loop), set())

    def test_3_4_mehrere_aufgaben_mit_finally(self):
        p = Pruefstand(self)
        p.starten()
        loop = p.kanal.loop
        aufgaben = [self.aufgabe_anlegen(loop, f"aufgabe-{i}") for i in range(3)]
        self.assertIs(p.kanal.beenden(frist=5), True)
        self.assertTrue(all(a.cancelled() and z["finally"] for a, z in aufgaben))
        self.assertEqual(asyncio.all_tasks(loop), set())

    def test_5_fehler_beim_aufraeumen_verhindert_das_schliessen_nicht(self):
        p = Pruefstand(self)
        p.starten()
        loop = p.kanal.loop
        kaputt, zustand = self.aufgabe_anlegen(loop, "kaputt", finally_fehler=ValueError("finally kaputt"))
        gut, zustand_gut = self.aufgabe_anlegen(loop, "gut")
        with self.assertLogs("bridge.knx_kanal", "WARNING") as protokoll:
            self.assertIs(p.kanal.beenden(frist=5), True)
        self.assertTrue(any("kaputt endete beim Aufräumen mit ValueError: finally kaputt" in z
                            for z in protokoll.output))
        self.assertTrue(zustand["finally"] and zustand_gut["finally"])
        self.assertTrue(gut.cancelled())
        self.assertTrue(loop.is_closed())
        self.assertEqual(asyncio.all_tasks(loop), set())

    def test_keine_selbstblockade_bei_ignoriertem_abbruch(self):
        p = Pruefstand(self)
        p.starten()
        loop = p.kanal.loop
        aufgabe, _ = self.aufgabe_anlegen(loop, "stur", ignoriert=True)
        aufgabe._log_destroy_pending = False                                    # erwartete Ausnahme im Test
        beginn = time.monotonic()
        with mock.patch.object(kk, "AUFRAEUM_FRIST_S", 0.05), self.assertLogs("bridge.knx_kanal", "WARNING") as pr:
            self.assertIs(p.kanal.beenden(frist=5), True)
        self.assertLess(time.monotonic() - beginn, 3)
        self.assertTrue(any("reagierten nicht auf den Abbruch" in z for z in pr.output))
        self.assertTrue(loop.is_closed())

    def test_7_regulaeres_beenden_unveraendert(self):
        p = Pruefstand(self)
        p.s.verzoegerung = 0.3
        p.starten()
        aufgabe, zustand = self.aufgabe_anlegen(p.kanal.loop, "wartung")
        p.annehmen(befehl())
        self.assertTrue(warte_bis(lambda: p.arten(kk.SENDEVERSUCH)))
        self.assertIs(p.kanal.beenden(frist=5), True)                           # laufende Sendung abgeschlossen
        self.assertEqual((p.werk.zaehler["ausgefuehrt"], p.werk.im_versand), (1, None))
        self.assertTrue(p.werk.bilanz_ok())
        self.assertFalse(p.werk.verbunden)
        self.assertTrue(zustand["finally"])
        self.assertEqual(p.s.stops, 1)


class TestStatisch(unittest.TestCase):
    def test_interne_schnittstelle_nur_an_einer_stelle(self):
        text = (_pfad.SRC / "bridge" / "knx_kanal.py").read_text(encoding="utf-8")
        baum = ast.parse(text)
        zugriffe = [k for k in ast.walk(baum) if isinstance(k, ast.Attribute) and k.attr == "cemi_handler"]
        self.assertEqual(len(zugriffe), 1)
        funktion = next(k for k in ast.walk(baum) if isinstance(k, ast.AsyncFunctionDef) and k.name == "sende_telegramm")
        self.assertIn(zugriffe[0], list(ast.walk(funktion)))
        self.assertNotIn("group_value_write", text.replace("`group_value_write`", ""))
        self.assertIn("KEINE öffentlich dokumentierte API", text)

    def test_kein_engine_import(self):
        baum = ast.parse((_pfad.SRC / "bridge" / "knx_kanal.py").read_text(encoding="utf-8"))
        module = {k.module for k in ast.walk(baum) if isinstance(k, ast.ImportFrom)} | \
                 {a.name for k in ast.walk(baum) if isinstance(k, ast.Import) for a in k.names}
        self.assertFalse({m for m in module if m and ("engine" in m or "mqtt" in m or "paho" in m)})


if __name__ == "__main__":
    unittest.main()

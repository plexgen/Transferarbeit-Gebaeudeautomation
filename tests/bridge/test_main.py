"""
Tests des Programmeinstiegs (python -m bridge), Etappe AP7.4e-4c (C1–C4 und Exit-Codes), offline.

main() läuft im Hauptthread des Tests (Signal-Handler lassen sich nur dort setzen). Ein Hilfsthread wartet, bis
die Bridge läuft, und löst dann das Ende aus: über den von main() gesetzten Signal-Handler (wie bei Ctrl+C bzw.
Ctrl+Break) oder durch Beenden des KNX-Kanals. Lokale Fakes (P11): KNX/IP-Schnittstelle und Paho-Client.
Keine Netzwerkverbindungen; alle Ordner temporär.
"""

import asyncio
import contextlib
import io
import json
import logging
import os
import signal
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import _pfad
from xknx import XKNX
from xknx.cemi import CEMIFrame, CEMIMessageCode
from xknx.core import XknxConnectionState, XknxConnectionType
from xknx.exceptions import CommunicationError
from xknx.io import ConnectionConfig
from xknx.telegram import IndividualAddress

from bridge import __main__ as einstieg
from bridge import einstellungen
from bridge.aktive_konfig import AktiveKonfiguration
from bridge.engine import EngineTabelle, MappingEngine
from bridge.lebenszyklus import Bridge
from common import import_export as ie
from common import mapping

logging.getLogger("xknx").addHandler(logging.NullHandler())

TEAM = 3


# ------------------------------------------------------------------
# Lokale Fakes
# ------------------------------------------------------------------

class FakeSchnittstelle:
    def __init__(self, xknx):
        self.xknx = xknx
        self.connection_config = ConnectionConfig()
        self.verbunden = False

    async def start(self):
        self.xknx.current_address = IndividualAddress("1.1.250")
        self.verbunden = True
        self.xknx.connection_manager.connection_state_changed(XknxConnectionState.CONNECTED,
                                                              XknxConnectionType.TUNNEL_UDP)

    async def stop(self):
        self.verbunden = False
        self.xknx.connection_manager.connection_state_changed(XknxConnectionState.DISCONNECTED)

    async def send_cemi(self, cemi):
        if not self.verbunden:
            raise CommunicationError("KNX/IP interface not connected")
        bestaetigung = CEMIFrame(code=CEMIMessageCode.L_DATA_CON, data=cemi.data).to_knx()
        asyncio.get_running_loop().call_soon(self.xknx.cemi_handler.handle_raw_cemi, bestaetigung)


def fake_xknx():
    x = XKNX(rate_limit=0, state_updater=False)
    x.knxip_interface = FakeSchnittstelle(x)
    return x


class Rc:
    is_failure = False

    def __str__(self):
        return "Success"


def paho_klasse(fehler_beim_erzeugen=None):
    class Client:
        def __init__(self, api, client_id):
            if fehler_beim_erzeugen:
                raise fehler_beim_erzeugen

        def will_set(self, *a, **k):
            pass

        def reconnect_delay_set(self, **k):
            pass

        def connect(self, host, port, keepalive):
            pass

        def loop_start(self):
            self.on_connect(self, None, None, Rc(), None)

        def loop_stop(self):
            pass

        def subscribe(self, topic, qos):
            return 0, 1

        def unsubscribe(self, topic):
            return 0, 1

        def publish(self, topic, payload, qos, retain):
            return SimpleNamespace(rc=0, wait_for_publish=lambda t=None: None)

        def disconnect(self):
            self.on_disconnect(self, None, None, Rc(), None)
    return Client


def bridge_klasse(erfasst, *, nach_start=None):
    """Bridge-Unterklasse, die ihre Instanz für den Test erfasst (keine Änderung am Lebenszyklus)."""
    class ErfassteBridge(Bridge):
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            erfasst.append(self)

        def starten(self):
            super().starten()
            if nach_start:
                nach_start(self)
    return ErfassteBridge


# ------------------------------------------------------------------
# Prüfstand
# ------------------------------------------------------------------

class Pruefstand:
    def __init__(self, test, bridge_json=None, aktive=True, team=TEAM):
        tmp = tempfile.TemporaryDirectory(prefix="ap74e4c_")
        test.addCleanup(tmp.cleanup)
        self.test = test
        self.wurzel = Path(tmp.name)
        self.ordner = self.wurzel / f"team{team}"
        self.ordner.mkdir()
        daten = {"team": team, "broker": "broker.test", "port": 1883, "knx_host": "192.0.2.1", "knx_port": 3671,
                 "basis": "Testbasis"} if bridge_json is None else bridge_json
        if daten is not False:
            text = daten if isinstance(daten, str) else json.dumps(daten)
            (self.ordner / "bridge.json").write_text(text, encoding="utf-8")
        if aktive is True:
            quelle = self.wurzel / "import.json"
            ie.exportiere_datei(mapping.MappingKonfiguration(name="Konfiguration A", team=TEAM, zuordnungen=[
                mapping.Zuordnung(bezeichnung="Licht", topic="Buero/Licht", gruppenadresse="1/0/1", dpt="1.001",
                                  richtung="mqtt_zu_knx")]), quelle)
            leer = mapping.MappingKonfiguration(name="leer", team=TEAM, zuordnungen=[])
            ak = AktiveKonfiguration(self.ordner / "aktive_konfiguration.json", TEAM,
                                     MappingEngine(EngineTabelle.aus_konfiguration(leer)))
            assert ak.uebernehmen(quelle).ok
        elif isinstance(aktive, str):
            (self.ordner / "aktive_konfiguration.json").write_text(aktive, encoding="utf-8")
        self.konsole = io.StringIO()
        self.bridges = []

    def optionen(self, **kw):
        o = dict(xknx_fabrik=fake_xknx, client_klasse=paho_klasse(), knx_wiederholung_s=0.02,
                 mqtt_wiederholung_s=0.02)
        o.update(kw)
        return o

    def main(self, argv=None, *, ausloesen=None, nach_start=None, klasse=None, **optionen):
        """main() im Hauptthread; ausloesen(bridge) läuft in einem Hilfsthread, sobald die Bridge läuft."""
        argv = ["--team", str(TEAM), "--konfig", str(self.wurzel)] if argv is None else argv
        hilfe = None
        if ausloesen is not None:
            def warten_und_ausloesen():
                ende = time.monotonic() + 10
                while time.monotonic() < ende:
                    if self.bridges and self.bridges[-1].laeuft:
                        ausloesen(self.bridges[-1])
                        return
                    time.sleep(0.005)
            hilfe = threading.Thread(target=warten_und_ausloesen, name="test-ausloeser")
            hilfe.start()
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                code = einstieg.main(argv, bridge_klasse=klasse or bridge_klasse(self.bridges, nach_start=nach_start),
                                     bridge_optionen=self.optionen(**optionen), intervall=0.01,
                                     konsole=self.konsole)
        finally:
            if hilfe is not None:
                hilfe.join(10)
        return code

    @property
    def ausgabe(self):
        return self.konsole.getvalue()


def signal_ausloesen(signum):
    def ausloesen(bridge):
        signal.getsignal(signum)(signum, None)             # der von main() gesetzte Handler (wie Ctrl+C)
    return ausloesen


# ------------------------------------------------------------------
# C1/C2: Argumente, Pfade, bridge.json → Exit 2
# ------------------------------------------------------------------

class TestArgumenteUndKonfiguration(unittest.TestCase):
    def test_c1_fehlendes_team(self):
        p = Pruefstand(self)
        self.assertEqual(p.main(["--konfig", str(p.wurzel)]), 2)
        self.assertEqual(p.bridges, [])

    def test_c1_team_ausserhalb(self):
        p = Pruefstand(self)
        for team in ("0", "11", "-1", "drei", "3.5"):
            with self.subTest(team=team):
                self.assertEqual(p.main(["--team", team, "--konfig", str(p.wurzel)]), 2)
        self.assertEqual(p.bridges, [])

    def test_c1_onedrive_pfad(self):
        p = Pruefstand(self)
        with mock.patch.dict(os.environ, {"OneDrive": str(p.wurzel)}):
            self.assertEqual(p.main(), 2)
        self.assertIn("OneDrive ist nicht erlaubt", p.ausgabe)
        self.assertNotIn(str(p.wurzel), p.ausgabe)                                  # kein vollständiger Pfad
        self.assertEqual(p.bridges, [])

    def test_c1_netzwerkfreigabe(self):
        p = Pruefstand(self)
        self.assertEqual(p.main(["--team", str(TEAM), "--konfig", r"\\server\freigabe\bridge"]), 2)
        self.assertIn("Netzwerkfreigabe ist nicht erlaubt", p.ausgabe)
        self.assertNotIn("freigabe\\bridge", p.ausgabe)
        self.assertEqual(p.bridges, [])

    def test_c2_bridge_json_fehlt(self):
        p = Pruefstand(self, bridge_json=False)
        self.assertEqual(p.main(), 2)
        self.assertFalse((p.ordner / "bridge.json").exists())                      # nichts stillschweigend erzeugt
        self.assertIn("Konfiguration ungültig", p.ausgabe)
        self.assertNotIn(str(p.ordner), p.ausgabe)
        self.assertEqual(p.bridges, [])

    def test_c2_bridge_json_ungueltig(self):
        for inhalt in ("{kaputt", json.dumps({"team": TEAM, "port": "keine Zahl"}), json.dumps([1, 2])):
            with self.subTest(inhalt=inhalt):
                p = Pruefstand(self, bridge_json=inhalt)
                self.assertEqual(p.main(), 2)
                self.assertEqual(p.bridges, [])

    def test_c2_falsches_team(self):
        p = Pruefstand(self, bridge_json={"team": 4, "broker": "broker.test"})
        self.assertEqual(p.main(), 2)
        self.assertIn("gehört zu Team 4, erwartet wird Team 3", p.ausgabe)

    def test_standardordner_ohne_konfig(self):
        p = Pruefstand(self)
        with mock.patch.object(einstellungen, "bridge_ordner", return_value=p.ordner) as ordner:
            code = p.main(["--team", str(TEAM)], ausloesen=signal_ausloesen(signal.SIGINT))
        ordner.assert_called_once_with(TEAM, anlegen=False)                         # bestehender Helfer, nichts angelegt
        self.assertEqual(code, 0)


# ------------------------------------------------------------------
# C3/C4: Betrieb, Signale, Exit 0/1/3
# ------------------------------------------------------------------

class TestBetrieb(unittest.TestCase):
    def test_c3_aktive_konfiguration_fehlt(self):
        p = Pruefstand(self, aktive=False)
        self.assertEqual(p.main(ausloesen=signal_ausloesen(signal.SIGINT)), 0)
        (b,) = p.bridges
        self.assertEqual(b.engine.tabelle.sendende_topics, frozenset())              # ohne Zuordnungen
        self.assertFalse(b.start_uebernahme.ok)
        self.assertTrue(any("ohne Zuordnungen" in e.text for e in b.diagnose.abbild().protokoll))

    def test_c3_aktive_konfiguration_ungueltig(self):
        p = Pruefstand(self, aktive="{ungültig")
        self.assertEqual(p.main(ausloesen=signal_ausloesen(signal.SIGINT)), 0)
        (b,) = p.bridges
        self.assertEqual(b.engine.tabelle.sendende_topics, frozenset())
        fehler = [e for e in b.diagnose.abbild().protokoll if e.stufe == "fehler"]
        self.assertTrue(any("nicht aktiviert" in e.text for e in fehler))

    def test_c4_sigint_regulaer(self):
        p = Pruefstand(self)
        self.assertEqual(p.main(ausloesen=signal_ausloesen(signal.SIGINT)), 0)
        (b,) = p.bridges
        self.assertTrue(b.beendigung.ok)
        self.assertFalse(b.knx.laeuft)
        self.assertEqual(b.engine.tabelle.sendende_topics, frozenset({"Buero/Licht"}))
        log = (p.ordner / "bridge.log").read_text(encoding="utf-8")
        self.assertIn("Bridge Team 3 gestartet.", log)                             # INFO der Diagnose in der Datei
        self.assertIn("Bridge Team 3 läuft; Ende mit Ctrl+C.", p.ausgabe)          # Konsole

    @unittest.skipUnless(hasattr(signal, "SIGBREAK"), "SIGBREAK nur unter Windows")
    def test_c4_sigbreak_regulaer(self):
        p = Pruefstand(self)
        self.assertEqual(p.main(ausloesen=signal_ausloesen(signal.SIGBREAK)), 0)
        self.assertTrue(p.bridges[0].beendigung.ok)

    def test_mehrere_signale_ein_herunterfahren(self):
        p = Pruefstand(self)
        aufrufe = []

        def zweimal(bridge):
            echt = bridge.beenden
            bridge.beenden = lambda: (aufrufe.append(1), echt())[1]
            for s in (signal.SIGINT, signal.SIGINT) + ((signal.SIGBREAK,) if hasattr(signal, "SIGBREAK") else ()):
                signal.getsignal(s)(s, None)
        self.assertEqual(p.main(ausloesen=zweimal), 0)
        self.assertEqual(aufrufe, [1])                                             # nur im Hauptthread, einmal

    def test_knx_thread_unerwartet_beendet(self):
        p = Pruefstand(self)
        self.assertEqual(p.main(ausloesen=lambda b: b.knx.beenden(5)), 1)
        (b,) = p.bridges
        self.assertIsNotNone(b.beendigung)                                         # trotzdem heruntergefahren
        self.assertIn("unerwartet beendet", p.ausgabe)

    def test_xknx_version_inkompatibel(self):
        p = Pruefstand(self)
        self.assertEqual(p.main(xknx_version="3.21.0"), 3)
        (b,) = p.bridges
        self.assertIsNone(b.knx)                                                    # nichts gestartet
        self.assertIsNotNone(b.beendigung)
        self.assertIn("xknx 3.21.0 ist installiert", p.ausgabe)

    def test_startfehler_raeumt_auf(self):
        p = Pruefstand(self)
        code = p.main(client_klasse=paho_klasse(ValueError("MQTT-Client nicht erzeugbar")))
        self.assertEqual(code, 1)
        (b,) = p.bridges
        self.assertIsNotNone(b.beendigung)
        self.assertFalse(b.knx.laeuft)
        self.assertIn("Start der Bridge fehlgeschlagen: ValueError: MQTT-Client nicht erzeugbar", p.ausgabe)

    def test_shutdown_fehler_exit_1(self):
        p = Pruefstand(self)

        def kaputt(bridge):
            bridge.mqtt.beenden = mock.Mock(side_effect=RuntimeError("MQTT kaputt"))
        self.assertEqual(p.main(nach_start=kaputt, ausloesen=signal_ausloesen(signal.SIGINT)), 1)
        self.assertIn("Herunterfahren: mqtt_beenden: RuntimeError: MQTT kaputt", p.ausgabe)
        self.assertFalse(p.bridges[0].knx.laeuft)

    def test_aufraeumfehler_verdeckt_startfehler_nicht(self):
        p = Pruefstand(self)
        erfasst = []

        class Kaputt(Bridge):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                erfasst.append(self)

            def beenden(self):
                super().beenden()
                raise RuntimeError("Aufräumen kaputt")
        code = p.main(klasse=Kaputt, client_klasse=paho_klasse(ValueError("ursprünglicher Startfehler")))
        self.assertEqual(code, 1)
        self.assertIn("RuntimeError: Aufräumen kaputt", p.ausgabe)
        self.assertIn("ValueError: ursprünglicher Startfehler", p.ausgabe)          # bleibt nachvollziehbar
        self.assertFalse(erfasst[0].knx.laeuft)


# ------------------------------------------------------------------
# Globale Zustände: Logger und Signale
# ------------------------------------------------------------------

class TestGlobaleZustaende(unittest.TestCase):
    def test_keine_doppelten_handler_und_stufe_wiederhergestellt(self):
        logger = logging.getLogger("bridge")
        vorher_handler, vorher_stufe = list(logger.handlers), logger.level
        p = Pruefstand(self)
        for _ in range(3):
            self.assertEqual(p.main(ausloesen=signal_ausloesen(signal.SIGINT)), 0)
            self.assertEqual(logger.handlers, vorher_handler)
            self.assertEqual(logger.level, vorher_stufe)
        self.assertEqual(p.main(["--team", "0"]), 2)                               # auch bei frühem Abbruch
        self.assertEqual(logger.handlers, vorher_handler)

    def test_signalhandler_wiederhergestellt(self):
        vorher = {s: signal.getsignal(s) for s in einstieg.SIGNALE}
        p = Pruefstand(self)
        gesetzt = {}

        def merken(bridge):
            for s in einstieg.SIGNALE:
                gesetzt[s] = signal.getsignal(s)
            signal_ausloesen(signal.SIGINT)(bridge)
        self.assertEqual(p.main(ausloesen=merken), 0)
        self.assertTrue(all(gesetzt[s] is not vorher[s] for s in einstieg.SIGNALE))   # während des Laufs gesetzt
        self.assertEqual({s: signal.getsignal(s) for s in einstieg.SIGNALE}, vorher)
        self.assertEqual(p.main(xknx_version="3.21.0"), 3)                          # auch nach einem Fehler
        self.assertEqual({s: signal.getsignal(s) for s in einstieg.SIGNALE}, vorher)

    def test_handler_setzt_nur_das_ereignis(self):
        ende = threading.Event()
        vorher = einstieg._signale_setzen(ende)
        try:
            signal.getsignal(signal.SIGINT)(signal.SIGINT, None)
            self.assertTrue(ende.is_set())
        finally:
            einstieg._signale_wiederherstellen(vorher)

    def test_modul_startet_nichts_beim_import(self):
        text = (_pfad.SRC / "bridge" / "__main__.py").read_text(encoding="utf-8")
        self.assertIn('if __name__ == "__main__":\n    sys.exit(main())', text)


if __name__ == "__main__":
    unittest.main()

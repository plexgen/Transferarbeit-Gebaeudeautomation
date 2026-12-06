"""
AP7.7, S1: Bridge-Einrichtung mit python -m bridge --einrichten --team N --broker … --knx … [--ersetzen]
(Variante B der Entscheidungsgrundlage vom 05.12.2026; Festlegungen zu AP7.7).

Abnahmekriterien:
- eine erzeugte bridge.json startet ohne Nacharbeit (echte Bridge, KNX/IP-Schnittstelle und Paho lokal nachgebildet);
- fehlende oder ungültige Pflichtangaben (Team, Broker, KNX) → Exit-Code 2, keine Datei geschrieben;
- eine bestehende bridge.json bleibt ohne --ersetzen unverändert (Exit 2); mit --ersetzen atomar ersetzt;
- Ablage in OneDrive oder auf einer Netzwerkfreigabe → Exit 2;
- solange eine Bridge im Teamordner läuft (S2), wird bridge.json nicht verändert;
- Meldungen ohne vollständige lokale Pfade.
Keine Netzwerk-, MQTT- oder KNX-Verbindungen.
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
from xknx.io import ConnectionConfig
from xknx.telegram import IndividualAddress

from bridge import __main__ as einstieg
from bridge import einstellungen
from bridge.lebenszyklus import Bridge
from common import konfiguration as konf
from common import topics
from common.einzelinstanz import Einzelinstanz

logging.getLogger("xknx").addHandler(logging.NullHandler())

TEAM = 2


# ------------------------------------------------------------------
# Lokale Nachbildungen (Muster test_main.py; P-7.4e-11: keine Importe aus anderen Testmodulen)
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


def paho_klasse(verbindungen):
    class Client:
        def __init__(self, api, client_id):
            self.client_id = client_id

        def will_set(self, *a, **k):
            pass

        def reconnect_delay_set(self, **k):
            pass

        def connect(self, host, port, keepalive):
            verbindungen.append((self.client_id, host, port))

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


class Stamm:
    """Temporäres Stammverzeichnis für --konfig; Teamordner <stamm>/team<N>."""

    def __init__(self, test):
        tmp = tempfile.TemporaryDirectory(prefix="ap77_einrichten_")
        test.addCleanup(tmp.cleanup)
        self.wurzel = Path(tmp.name)
        self.konsole = io.StringIO()

    def ordner(self, team=TEAM):
        return self.wurzel / topics.team_segment(team)

    def datei(self, team=TEAM):
        return self.ordner(team) / "bridge.json"

    def main(self, *argumente, konfig=True, **kw):
        argv = list(argumente) + (["--konfig", str(self.wurzel)] if konfig else [])
        with contextlib.redirect_stderr(io.StringIO()):
            return einstieg.main(argv, konsole=self.konsole, **kw)

    def einrichten(self, *zusatz, team=TEAM, broker="127.0.0.1", knx="127.0.0.1", konfig=True):
        argv = ["--einrichten", "--team", str(team)]
        if broker is not None:
            argv += ["--broker", broker]
        if knx is not None:
            argv += ["--knx", knx]
        return self.main(*argv, *zusatz, konfig=konfig)

    @property
    def ausgabe(self):
        return self.konsole.getvalue()

    def dateien(self):
        return sorted(p.relative_to(self.wurzel).as_posix() for p in self.wurzel.rglob("*"))


# ------------------------------------------------------------------
# Erfolgsfälle
# ------------------------------------------------------------------

class TestEinrichten(unittest.TestCase):
    def test_erzeugt_bridge_json_mit_standardports(self):
        s = Stamm(self)
        self.assertEqual(s.einrichten(), 0)
        daten = json.loads(s.datei().read_text(encoding="utf-8"))
        self.assertEqual(daten, {"team": TEAM, "broker": "127.0.0.1", "port": 1883, "knx_host": "127.0.0.1",
                                 "knx_port": 3671, "basis": topics.BASIS_STANDARD, "startabfrage": False})
        roh = s.datei().read_bytes()
        self.assertNotIn(b"\r\n", roh)                                    # wie speichere_json_atomar (LF)
        geladen = einstellungen.lade_einstellungen(s.datei(), erwartetes_team=TEAM)   # bestehender Lader
        self.assertEqual(geladen.konfiguration.broker, "127.0.0.1")
        self.assertEqual(s.dateien(), ["team2", "team2/bridge.json", "team2/bridge.lock"])  # keine .tmp-Reste
        self.assertIn("bridge.json für Team 2 geschrieben", s.ausgabe)
        self.assertIn("Start mit: python -m bridge --team 2 --konfig …", s.ausgabe)
        self.assertNotIn(str(s.wurzel), s.ausgabe)

    def test_eigene_ports_und_dns_namen(self):
        s = Stamm(self)
        self.assertEqual(s.einrichten(broker="mqtt.schule.local:1884", knx="knx-virtual.local:3672"), 0)
        k = konf.lade_bridge_konfiguration(s.datei())
        self.assertEqual((k.broker, k.port, k.knx_host, k.knx_port), ("mqtt.schule.local", 1884,
                                                                      "knx-virtual.local", 3672))

    def test_alle_teams(self):
        s = Stamm(self)
        for team in range(topics.MIN_TEAM, topics.MAX_TEAM + 1):
            with self.subTest(team=team):
                self.assertEqual(s.einrichten(team=team), 0)
                self.assertEqual(konf.lade_bridge_konfiguration(s.datei(team)).team, team)

    def test_standardordner_ohne_konfig(self):
        s = Stamm(self)
        with mock.patch.dict(os.environ, {"LOCALAPPDATA": str(s.wurzel)}):
            self.assertEqual(s.einrichten(konfig=False), 0)
        ziel = s.wurzel / konf.APP_ORDNER_NAME / einstellungen.ORDNER_NAME / "team2" / "bridge.json"
        self.assertEqual(konf.lade_bridge_konfiguration(ziel).team, TEAM)
        self.assertIn("Start mit: python -m bridge --team 2\n", s.ausgabe)             # ohne --konfig
        self.assertNotIn(str(s.wurzel), s.ausgabe)

    def test_erzeugte_datei_startet_ohne_nacharbeit(self):
        """Echte Bridge mit der erzeugten Datei: startet, verbindet (nachgebildet) mit den Angaben, Exit 0."""
        s = Stamm(self)
        self.assertEqual(s.einrichten(broker="127.0.0.1:1884", knx="127.0.0.1"), 0)
        verbindungen, bridges = [], []

        class ErfassteBridge(Bridge):
            def __init__(self, *a, **kw):
                super().__init__(*a, **kw)
                bridges.append(self)

        def ausloesen():
            ende = time.monotonic() + 10
            while time.monotonic() < ende:
                if bridges and bridges[-1].laeuft and verbindungen:
                    signal.getsignal(signal.SIGINT)(signal.SIGINT, None)
                    return
                time.sleep(0.005)
        hilfe = threading.Thread(target=ausloesen, name="test-ausloeser")
        hilfe.start()
        try:
            code = s.main("--team", str(TEAM), bridge_klasse=ErfassteBridge, intervall=0.01,
                          bridge_optionen=dict(xknx_fabrik=fake_xknx, client_klasse=paho_klasse(verbindungen),
                                               knx_wiederholung_s=0.02, mqtt_wiederholung_s=0.02))
        finally:
            hilfe.join(10)
        self.assertEqual(code, 0, s.ausgabe)
        self.assertEqual(len(bridges), 1)
        self.assertEqual([(h, p) for _, h, p in verbindungen], [("127.0.0.1", 1884)])
        self.assertEqual(verbindungen[0][0], topics.bridge_client_id(TEAM, topics.BASIS_STANDARD))
        self.assertTrue(any("ohne Zuordnungen" in e.text for e in bridges[0].diagnose.abbild().protokoll))


# ------------------------------------------------------------------
# Fehlende oder ungültige Angaben → Exit 2, keine Datei
# ------------------------------------------------------------------

class TestUngueltigeAngaben(unittest.TestCase):
    def pruefe_nichts_geschrieben(self, s):
        self.assertEqual(s.dateien(), [])                                 # auch kein Teamordner angelegt

    def test_pflichtangaben_fehlen(self):
        for broker, knx, erwartet in ((None, "127.0.0.1", ["--broker (MQTT-Broker) fehlt"]),
                                      ("127.0.0.1", None, ["--knx (KNX/IP-Gateway) fehlt"]),
                                      (None, None, ["--broker (MQTT-Broker) fehlt", "--knx (KNX/IP-Gateway) fehlt"]),
                                      ("", "  ", ["--broker (MQTT-Broker) fehlt", "--knx (KNX/IP-Gateway) fehlt"])):
            with self.subTest(broker=broker, knx=knx):
                s = Stamm(self)
                self.assertEqual(s.einrichten(broker=broker, knx=knx), 2)
                for text in erwartet:
                    self.assertIn(text, s.ausgabe)                        # alle Fehler auf einmal
                self.assertIn("Keine Datei geschrieben", s.ausgabe)
                self.pruefe_nichts_geschrieben(s)

    def test_team_fehlt_oder_ungueltig(self):
        for argv in (["--einrichten", "--broker", "127.0.0.1", "--knx", "127.0.0.1"],
                     ["--einrichten", "--team", "0", "--broker", "127.0.0.1", "--knx", "127.0.0.1"],
                     ["--einrichten", "--team", "11", "--broker", "127.0.0.1", "--knx", "127.0.0.1"],
                     ["--einrichten", "--team", "zwei", "--broker", "127.0.0.1", "--knx", "127.0.0.1"]):
            with self.subTest(argv=argv):
                s = Stamm(self)
                self.assertEqual(s.main(*argv), 2)
                self.pruefe_nichts_geschrieben(s)

    def test_ungueltige_adressen_und_ports(self):
        faelle = (
            ("::1", "127.0.0.1", "IPv6-Adressen werden nicht unterstützt"),
            ("[::1]:1883", "127.0.0.1", "IPv6-Adressen werden nicht unterstützt"),
            ("mqtt://127.0.0.1", "127.0.0.1", "ohne «mqtt://»"),
            ("broker schule", "127.0.0.1", "keine Leerzeichen"),
            ("300.1.1.1", "127.0.0.1", "keine gültige IPv4-Adresse"),
            ("broker_1.local", "127.0.0.1", "kein gültiger DNS-Name"),
            ("mqtt://127.0.0.1:1883", "127.0.0.1", "ohne «mqtt://»"),
            ("127.0.0.1:0", "127.0.0.1", "Port muss eine ganze Zahl zwischen 1 und 65535"),
            ("127.0.0.1:65536", "127.0.0.1", "Port muss eine ganze Zahl zwischen 1 und 65535"),
            ("127.0.0.1:abc", "127.0.0.1", "Port muss eine ganze Zahl zwischen 1 und 65535"),
            ("127.0.0.1:", "127.0.0.1", "Port muss eine ganze Zahl zwischen 1 und 65535"),
            ("127.0.0.1", "127.0.0.1:-1", "--knx (KNX/IP-Gateway): Port"),
            ("127.0.0.1", "fe80::1", "--knx (KNX/IP-Gateway): IPv6"),
            ("127.0.0.1", "knx gateway", "--knx (KNX/IP-Gateway): Die Adresse darf keine Leerzeichen"),
        )
        for broker, knx, text in faelle:
            with self.subTest(broker=broker, knx=knx):
                s = Stamm(self)
                self.assertEqual(s.einrichten(broker=broker, knx=knx), 2)
                self.assertIn(text, s.ausgabe)
                self.pruefe_nichts_geschrieben(s)

    def test_beide_ungueltig_beide_gemeldet(self):
        s = Stamm(self)
        self.assertEqual(s.einrichten(broker="::1", knx="1.2.3.4:99999"), 2)
        self.assertIn("--broker (MQTT-Broker): IPv6", s.ausgabe)
        self.assertIn("--knx (KNX/IP-Gateway): Port", s.ausgabe)

    def test_einrichten_argumente_ohne_einrichten(self):
        s = Stamm(self)
        s.ordner().mkdir()
        for argv in (["--team", "2", "--broker", "127.0.0.1"], ["--team", "2", "--knx", "127.0.0.1"],
                     ["--team", "2", "--ersetzen"]):
            with self.subTest(argv=argv):
                bridges = []
                self.assertEqual(s.main(*argv, bridge_klasse=lambda *a, **k: bridges.append(a)), 2)
                self.assertEqual(bridges, [])                             # Bridge nicht gestartet
        self.assertIn("nur zusammen mit --einrichten", s.ausgabe)
        self.assertFalse(s.datei().exists())

    def test_onedrive_und_netzwerkfreigabe(self):
        s = Stamm(self)
        with mock.patch.dict(os.environ, {"OneDrive": str(s.wurzel)}):
            self.assertEqual(s.einrichten(), 2)
        self.assertIn("OneDrive ist nicht erlaubt", s.ausgabe)
        self.assertNotIn(str(s.wurzel), s.ausgabe)
        self.pruefe_nichts_geschrieben(s)
        s2 = Stamm(self)
        argv = ["--einrichten", "--team", "2", "--broker", "127.0.0.1", "--knx", "127.0.0.1",
                "--konfig", r"\\server\freigabe\bridge"]
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(einstieg.main(argv, konsole=s2.konsole), 2)
        self.assertIn("Netzwerkfreigabe ist nicht erlaubt", s2.ausgabe)
        self.assertNotIn("freigabe\\bridge", s2.ausgabe)


# ------------------------------------------------------------------
# Bestehende Datei, --ersetzen, atomares Schreiben, laufende Bridge
# ------------------------------------------------------------------

class TestBestehendeDatei(unittest.TestCase):
    def test_ohne_ersetzen_unveraendert(self):
        s = Stamm(self)
        s.ordner().mkdir()
        alt = b'{"team": 2, "broker": "alt.example"}'
        s.datei().write_bytes(alt)
        zeit = s.datei().stat().st_mtime_ns
        self.assertEqual(s.einrichten(), 2)
        self.assertEqual(s.datei().read_bytes(), alt)
        self.assertEqual(s.datei().stat().st_mtime_ns, zeit)
        self.assertIn("besteht bereits und bleibt unverändert; zum Überschreiben --ersetzen angeben", s.ausgabe)
        self.assertEqual(s.dateien(), ["team2", "team2/bridge.json", "team2/bridge.lock"])   # keine .tmp-Reste

    def test_ungueltige_bestehende_datei_bleibt_auch_unveraendert(self):
        s = Stamm(self)
        s.ordner().mkdir()
        s.datei().write_bytes(b"{kaputt")
        self.assertEqual(s.einrichten(), 2)
        self.assertEqual(s.datei().read_bytes(), b"{kaputt")

    def test_mit_ersetzen(self):
        s = Stamm(self)
        self.assertEqual(s.einrichten(broker="10.0.0.1"), 0)
        self.assertEqual(s.einrichten("--ersetzen", broker="10.0.0.2"), 0)
        self.assertEqual(konf.lade_bridge_konfiguration(s.datei()).broker, "10.0.0.2")
        self.assertEqual(s.dateien(), ["team2", "team2/bridge.json", "team2/bridge.lock"])

    def test_ersetzen_mit_ungueltigen_angaben_laesst_datei_unveraendert(self):
        s = Stamm(self)
        self.assertEqual(s.einrichten(broker="10.0.0.1"), 0)
        vorher = s.datei().read_bytes()
        self.assertEqual(s.einrichten("--ersetzen", broker="::1"), 2)
        self.assertEqual(s.datei().read_bytes(), vorher)

    def test_schreibfehler_atomar(self):
        """Abbruch beim Schreiben: bestehende Datei unverändert, neue Datei nicht angelegt, keine .tmp-Reste."""
        for vorhanden in (False, True):
            with self.subTest(vorhanden=vorhanden):
                s = Stamm(self)
                if vorhanden:
                    self.assertEqual(s.einrichten(broker="10.0.0.1"), 0)
                vorher = s.datei().read_bytes() if vorhanden else None
                with mock.patch.object(konf.os, "fsync", side_effect=OSError("Datenträger voll (simuliert)")):
                    self.assertEqual(s.einrichten("--ersetzen", broker="10.0.0.9"), 2)
                self.assertIn("bridge.json konnte nicht geschrieben werden", s.ausgabe)
                if vorhanden:
                    self.assertEqual(s.datei().read_bytes(), vorher)
                else:
                    self.assertFalse(s.datei().exists())
                self.assertFalse([p for p in s.ordner().iterdir() if p.suffix == ".tmp"])
                self.assertNotIn(str(s.wurzel), s.ausgabe)

    def test_laufende_bridge_blockiert_einrichten(self):
        s = Stamm(self)
        self.assertEqual(s.einrichten(broker="10.0.0.1"), 0)
        vorher = s.datei().read_bytes()
        with Einzelinstanz(s.ordner() / einstieg.SPERRDATEI):              # wie eine laufende Bridge (S2)
            self.assertEqual(s.einrichten("--ersetzen", broker="10.0.0.2"), 2)
        self.assertEqual(s.datei().read_bytes(), vorher)
        self.assertIn("läuft bereits", s.ausgabe)
        self.assertIn("bridge.json wird nicht verändert", s.ausgabe)
        self.assertEqual(s.einrichten("--ersetzen", broker="10.0.0.2"), 0)  # Sperre frei → möglich


class TestOberflaeche(unittest.TestCase):
    def test_einrichten_nur_in_der_konsole(self):
        from bridge.gui import __main__ as gui_einstieg
        with mock.patch("sys.stderr", io.StringIO()) as fehler:
            self.assertEqual(gui_einstieg.main(["--einrichten", "--team", "2", "--broker", "127.0.0.1",
                                                "--knx", "127.0.0.1"]), 2)
        self.assertIn("unrecognized arguments", fehler.getvalue())
        hilfe = einstieg.parser().format_help()
        for argument in ("--einrichten", "--broker", "--knx", "--ersetzen"):
            self.assertIn(argument, hilfe)
        self.assertNotIn("--einrichten", einstieg.parser(mit_einrichten=False).format_help())


if __name__ == "__main__":
    unittest.main()

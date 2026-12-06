"""SimulatorProzess im selben Prozess mit nachgebildetem Paho-Client: MQTT-Verhalten und Beenden."""

import contextlib
import io
import threading
import time
import unittest

import _fake_mqtt
import _pfad  # noqa: F401
from common import topics
from simulator import hallenbad
from simulator.hallenbad import KonfigFehler, SimulatorProzess


class Eingabe:
    """stdin-Ersatz: liefert Zeilen erst, wenn der Test sie freigibt."""

    def __init__(self):
        self._zeilen, self._ende, self._cv = [], False, threading.Condition()

    def senden(self, zeile):
        with self._cv:
            self._zeilen.append(zeile)
            self._cv.notify_all()

    def schliessen(self):
        with self._cv:
            self._ende = True
            self._cv.notify_all()

    def __iter__(self):
        while True:
            with self._cv:
                while not self._zeilen and not self._ende:
                    self._cv.wait()
                if self._zeilen:
                    zeile = self._zeilen.pop(0)
                else:
                    return
            yield zeile


def prozess(team=3, **k):
    _fake_mqtt.FakeClient.protokoll_datei = None
    _fake_mqtt.FakeClient.ablehnen = k.pop("ablehnen", False)
    return SimulatorProzess(team, intervall=k.pop("intervall", 0.05), seed=k.pop("seed", 1),
                            client_klasse=_fake_mqtt.FakeClient, **k)


def starten(p, eingabe):
    ergebnis = {}

    def lauf():
        with contextlib.redirect_stdout(io.StringIO()) as aus:
            ergebnis["rc"] = p.ausfuehren(eingabe)
        ergebnis["ausgabe"] = aus.getvalue()
    t = threading.Thread(target=lauf)
    t.start()
    return t, ergebnis


def warte(bedingung, sekunden=5):
    ende = time.time() + sekunden
    while time.time() < ende:
        if bedingung():
            return True
        time.sleep(0.01)
    return False


class TestKonfiguration(unittest.TestCase):
    def test_teams_1_bis_10_eindeutig(self):
        ids, praefixe, wills = set(), set(), set()
        for nr in range(1, 11):
            p = prozess(nr)
            ids.add(p.mqtt.client_id)
            praefixe.add(p.praefix)
            wills.add(p.mqtt._client.will)
            self.assertEqual(p.praefix, f"B-TGA-23-T-a/team{nr}/hallenbad")
            self.assertEqual(p.mqtt.client_id, topics.simulator_client_id(nr, "B-TGA-23-T-a"))  # AP5.3 (S5): Client-ID
            self.assertRegex(p.mqtt.client_id, rf"^ga-t{nr}-sim-[0-9a-f]{{8}}$")
            self.assertEqual(p.mqtt._client.will, (f"B-TGA-23-T-a/team{nr}/simulator/status", "offline", 1, True))
        self.assertEqual((len(ids), len(praefixe), len(wills)), (10, 10, 10))

    def test_konfigurierbar(self):
        p = prozess(4, broker="localhost", port=1884, basis="Kurs2026", startwerte={"ph": 7.4})
        self.assertEqual((p.mqtt.broker, p.mqtt.port), ("localhost", 1884))
        self.assertEqual(p.praefix, "Kurs2026/team4/hallenbad")
        self.assertEqual(p.simulation.ph, 7.4)

    def test_ungueltige_konfiguration(self):
        for k in ({"intervall": 0}, {"intervall": 4000}, {"basis": "a/b"}, {"startwerte": {"x": 1}}):
            with self.subTest(k=k), self.assertRaises(ValueError):
                prozess(1, **k)
        with self.assertRaises(ValueError):
            prozess(11)

    def test_zufallsstart_ohne_seed_unabhaengig(self):
        seeds = {SimulatorProzess(1, client_klasse=_fake_mqtt.FakeClient).seed for _ in range(10)}
        self.assertEqual(len(seeds), 10)

    def test_kommandozeile(self):
        _, a, start = hallenbad.argumente(["7", "--seed", "5", "--intervall", "1.5", "--startwerte", '{"co2": 800}'])
        self.assertEqual((a.team, a.seed, a.intervall, start), (7, 5, 1.5, {"co2": 800}))
        _, a, _ = hallenbad.argumente([])
        self.assertEqual((a.team, a.broker, a.port, a.intervall), (1, "test.mosquitto.org", 1883, 5.0))
        for argv in (["0"], ["11"], ["3", "--startwerte", "{kaputt"], ["3", "--intervall", "0"]):
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
                hallenbad.main(argv, eingabe=io.StringIO(""))
            self.assertEqual(cm.exception.code, 2)


class TestMqttVerhalten(unittest.TestCase):
    def test_ablauf_von_start_bis_stopp(self):
        p = prozess(3)
        e = Eingabe()
        t, erg = starten(p, e)
        c = p.mqtt._client
        self.assertTrue(warte(lambda: len(c.publizierte()) >= 35))    # online + 2 Schritte à 17 Werte
        e.senden("stop\n")
        t.join(5)
        self.assertFalse(t.is_alive())
        self.assertEqual(erg["rc"], 0)
        arten = [x["art"] for x in c.ereignisse]
        self.assertEqual(arten[:5], ["init", "will", "connect", "loop_start", "publish"])
        self.assertEqual(c.ereignisse[4], {"art": "publish", "topic": "B-TGA-23-T-a/team3/simulator/status",
                                           "payload": "online", "qos": 1, "retain": True})
        self.assertIn({"art": "subscribe", "topic": "B-TGA-23-T-a/team3/hallenbad/steuerung/#", "qos": 1}, c.ereignisse)
        self.assertEqual(arten[-3:], ["publish", "disconnect", "loop_stop"])
        self.assertEqual(c.ereignisse[-3], {"art": "publish", "topic": "B-TGA-23-T-a/team3/simulator/status",
                                            "payload": "offline", "qos": 1, "retain": True})
        werte = [x for x in c.publizierte() if "/hallenbad/" in x["topic"]]
        self.assertTrue(all(x["qos"] == 1 and x["retain"] is False for x in werte))
        pfade = {x["topic"].split("/hallenbad/", 1)[1] for x in werte}
        self.assertEqual(pfade, set(topics.SIMULATOR_MESSWERTE + topics.SIMULATOR_STATUS))
        self.assertEqual(len(werte) % 17, 0)                           # 17 Werte pro Schritt wie im Original
        self.assertIn("stop über stdin", erg["ausgabe"])

    def test_ende_von_stdin(self):
        p = prozess(5)
        e = Eingabe()
        t, erg = starten(p, e)
        self.assertTrue(warte(lambda: p.schritte >= 1))
        e.schliessen()
        t.join(5)
        self.assertEqual(erg["rc"], 0)
        self.assertIn("Ende von stdin", erg["ausgabe"])
        self.assertEqual([x["art"] for x in p.mqtt._client.ereignisse][-2:], ["disconnect", "loop_stop"])

    def test_steuerung_ueber_mqtt(self):
        p = prozess(2)
        e = Eingabe()
        t, erg = starten(p, e)
        c = p.mqtt._client
        self.assertTrue(warte(lambda: p.schritte >= 1))
        c.nachricht("B-TGA-23-T-a/team2/hallenbad/steuerung/heizung", "EIN")
        self.assertTrue(warte(lambda: any(x["topic"].endswith("/status/heizung") and x["payload"] == "EIN"
                                          for x in c.publizierte())))
        c.nachricht("B-TGA-23-T-a/team9/hallenbad/steuerung/ventilator", "EIN")   # fremdes Team
        e.senden("stop\n")
        t.join(5)
        self.assertEqual((p.simulation.heizung, p.simulation.ventilator), ("EIN", "AUS"))

    def test_wiederverbindung_abonniert_erneut(self):
        p = prozess(6)
        e = Eingabe()
        t, _ = starten(p, e)
        c = p.mqtt._client
        self.assertTrue(warte(lambda: p.schritte >= 1))
        c.verbindung_verloren()
        anzahl = len(c.ereignisse)
        c.wieder_verbunden()
        neu = c.ereignisse[anzahl:]
        self.assertIn({"art": "subscribe", "topic": "B-TGA-23-T-a/team6/hallenbad/steuerung/#", "qos": 1}, neu)
        self.assertIn({"art": "publish", "topic": "B-TGA-23-T-a/team6/simulator/status", "payload": "online",
                       "qos": 1, "retain": True}, neu)
        e.senden("stop\n")
        t.join(5)

    def test_verbindung_beim_stopp_verloren(self):
        p = prozess(7)
        e = Eingabe()
        t, erg = starten(p, e)
        c = p.mqtt._client
        self.assertTrue(warte(lambda: p.schritte >= 1))
        c.verbindung_verloren()
        e.senden("stop\n")
        t.join(10)
        self.assertEqual(erg["rc"], 0)
        offline = [x for x in c.publizierte() if x["payload"] == "offline"]
        self.assertEqual(offline, [])          # nicht verbunden → kein offline (übernimmt der Last Will)
        self.assertEqual([x["art"] for x in c.ereignisse][-2:], ["disconnect", "loop_stop"])

    def test_verbindung_abgelehnt(self):
        p = prozess(8, ablehnen=True)
        with contextlib.redirect_stdout(io.StringIO()) as aus:
            rc = p.ausfuehren(io.StringIO("stop\n"))
        self.assertEqual(rc, 2)
        self.assertEqual(p.schritte, 0)
        self.assertIn("FEHLER", aus.getvalue())

    def test_stopp_unterbricht_wartezeit(self):
        p = prozess(9, intervall=30)
        e = Eingabe()
        t, _ = starten(p, e)
        self.assertTrue(warte(lambda: p.schritte >= 1))
        start = time.perf_counter()
        e.senden("stop\n")
        t.join(5)
        self.assertLess(time.perf_counter() - start, 2)


if __name__ == "__main__":
    unittest.main()

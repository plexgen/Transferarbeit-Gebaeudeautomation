"""
AP7.5b: Hauptfenster mit echter Tk-Instanz (Bildschirmsitzung nötig) und lokaler Attrappen-Bridge (P11).
Die Ereignisschleife wird mit root.update() schrittweise betrieben, wie sie mainloop() ausführen würde.
Ohne Bildschirmsitzung werden diese Tests ausdrücklich übersprungen (nicht als bestanden gewertet).
"""

import threading
import time
import tkinter as tk
import unittest
from types import MappingProxyType, SimpleNamespace

import _pfad  # noqa: F401
from bridge.diagnose import FEHLER, DiagnoseAbbild, Protokolleintrag
from bridge.gui import fenster as fm
from bridge.gui import status as st
from common import konfiguration as konf

try:
    _probe = tk.Tk()
    _probe.destroy()
    TK_GRUND = ""
except tk.TclError as e:                                                  # keine Bildschirmsitzung
    TK_GRUND = f"keine Tk-Bildschirmsitzung: {e}"


def abbild(verbindungen=None, mqtt=None, knx=None, protokoll=()):
    komponenten = {"mqtt": MappingProxyType(dict(mqtt or {})), "knx": MappingProxyType(dict(knx or {}))}
    return DiagnoseAbbild(zeit=time.monotonic(), protokoll=tuple(protokoll), monitor=(), zaehler=MappingProxyType({}),
                          komponenten=MappingProxyType(komponenten),
                          verbindungen=MappingProxyType(dict(verbindungen or {})))


class FakeVermittler:
    def __init__(self):
        self.aktuell = abbild()
        self.aufrufe, self.threads = 0, set()

    def abbild(self):
        self.aufrufe += 1
        self.threads.add(threading.current_thread().name)
        return self.aktuell

    def aktive_konfiguration(self):
        self.threads.add(threading.current_thread().name)
        return None


class FakeBridge:
    """Bildet die von der Oberfläche genutzten Teile von Bridge nach; zeichnet Threads und Aufrufe auf."""

    def __init__(self, start_fehler=None, start_sperre=None, beenden_sperre=None, ok=True):
        self.konfiguration = konf.pruefe_bridge_konfiguration({"team": 3, "broker": "broker.test", "port": 1883,
                                                               "knx_host": "192.0.2.1", "knx_port": 3671})
        self.vermittler = FakeVermittler()
        self._start_fehler, self._start_sperre, self._beenden_sperre, self._ok = (start_fehler, start_sperre,
                                                                                  beenden_sperre, ok)
        self.laeuft_wert = False
        self.starten_threads, self.beenden_threads = [], []

    @property
    def laeuft(self):
        return self.laeuft_wert

    def starten(self):
        self.starten_threads.append(threading.current_thread().name)
        if self._start_sperre is not None:
            self._start_sperre.wait(10)
        if self._start_fehler is not None:
            raise self._start_fehler
        self.laeuft_wert = True

    def beenden(self):
        self.beenden_threads.append(threading.current_thread().name)
        if self._beenden_sperre is not None:
            self._beenden_sperre.wait(10)
        self.laeuft_wert = False
        return SimpleNamespace(ok=self._ok, fehler=() if self._ok else ("mqtt_beenden: simuliert",))


def pumpen(root, bedingung, timeout=5.0):
    ende = time.monotonic() + timeout
    while time.monotonic() < ende:
        try:
            root.update()
        except tk.TclError:                                               # Fenster zerstört
            return bedingung()
        if bedingung():
            return True
        time.sleep(0.01)
    return bedingung()


@unittest.skipIf(TK_GRUND, TK_GRUND)
class Basis(unittest.TestCase):
    def fenster(self, bridge=None, antworten=(True,), **kw):
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self._zerstoeren)
        self.bridge = bridge or FakeBridge()
        self.fragen, self.meldungen = [], []
        antworten = list(antworten)

        def fragen(titel, text):
            self.fragen.append((titel, threading.current_thread().name))
            return antworten.pop(0) if antworten else True
        self.f = fm.BridgeFenster(self.root, self.bridge, fragen=fragen,
                                  melden=lambda titel, text: self.meldungen.append((titel, text)),
                                  takt_ms=kw.pop("takt_ms", 50), nachfrage_ms=10, **kw)
        return self.f

    def _zerstoeren(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def zerstoert(self):
        try:
            self.root.winfo_exists()
            return False
        except tk.TclError:
            return True


class TestStart(Basis):
    def test_9_start_mit_attrappe_und_statusanzeige(self):
        f = self.fenster()
        self.bridge.vermittler.aktuell = abbild({"MQTT": True, "KNX": False}, mqtt={"verbunden": 1},
                                                knx={"versuche": 3, "verbindungen": 1})
        self.assertEqual(f.var["mqtt_zustand"].get(), fm.SYMBOL[st.UNBEKANNT])   # vor dem Start
        f.starten()
        self.assertTrue(pumpen(self.root, lambda: f.phase == fm.LAEUFT))
        self.assertTrue(pumpen(self.root, lambda: f.var["mqtt_zustand"].get() == fm.SYMBOL[st.VERBUNDEN]))
        self.assertEqual(f.var["knx_zustand"].get(), fm.SYMBOL[st.VERBINDET])
        self.assertEqual(f.var["team"].get(), "Team 3")
        self.assertEqual((f.var["mqtt_ziel"].get(), f.var["knx_ziel"].get()),
                         ("Broker broker.test:1883", "KNX-Ziel 192.0.2.1:3671"))
        self.assertTrue(f.var["stand"].get().startswith("Stand der Anzeige: "))
        self.assertEqual(self.bridge.starten_threads, ["gui-start"])              # nicht im Hauptthread
        self.assertEqual(self.bridge.vermittler.threads, {"MainThread"})          # Abfragen im Hauptthread

    def test_10_startfehler_sichtbar_ohne_online_status(self):
        f = self.fenster(FakeBridge(start_fehler=RuntimeError("simuliert: Start kaputt")),
                         exit_code_fuer=lambda e: 7)
        self.bridge.vermittler.aktuell = abbild({"MQTT": True, "KNX": True})      # dürfte nie erscheinen
        f.starten()
        self.assertTrue(pumpen(self.root, self.zerstoert))
        self.assertEqual((f.phase, f.exit_code), (fm.STARTFEHLER, 7))
        self.assertEqual(self.meldungen[0][0], "Start fehlgeschlagen")
        self.assertIn("RuntimeError: simuliert: Start kaputt", self.meldungen[0][1])
        self.assertEqual(self.bridge.beenden_threads, [])                         # Bridge räumt selbst auf
        self.assertEqual(self.bridge.vermittler.aufrufe, 0)                       # nie ein Status angezeigt

    def test_fehlermeldung_der_quelle_mit_ortszeit(self):
        f = self.fenster()
        jetzt = time.monotonic()
        self.bridge.vermittler.aktuell = abbild({"MQTT": False}, mqtt={"erstverbindung_fehlgeschlagen": 2},
                                                protokoll=[Protokolleintrag(1, jetzt, FEHLER, "MQTT", "Broker weg")])
        f.starten()
        self.assertTrue(pumpen(self.root, lambda: "Broker weg" in f.var["mqtt_fehler"].get()))
        self.assertRegex(f.var["mqtt_fehler"].get(), r"^\d\d:\d\d:\d\d  Broker weg$")
        self.assertEqual(f.var["mqtt_zustand"].get(), fm.SYMBOL[st.VERBINDET])


class TestBeenden(Basis):
    def gestartet(self, **kw):
        f = self.fenster(**kw)
        f.starten()
        self.assertTrue(pumpen(self.root, lambda: f.phase == fm.LAEUFT))
        return f

    def test_11_beenden_nur_einmal(self):
        sperre = threading.Event()
        f = self.gestartet(bridge=FakeBridge(beenden_sperre=sperre))
        f.schliessen_anfrage()
        self.assertTrue(pumpen(self.root, lambda: self.bridge.beenden_threads))
        for _ in range(3):                                                         # weitere Versuche wirkungslos
            f.schliessen_anfrage()
            self.root.update()
        self.f._ende.set()                                                         # auch ein Signal
        pumpen(self.root, lambda: False, timeout=0.2)
        sperre.set()
        self.assertTrue(pumpen(self.root, self.zerstoert))
        self.assertEqual(self.bridge.beenden_threads, ["gui-beenden"])
        self.assertEqual(len(self.fragen), 1)
        self.assertEqual(f.exit_code, 0)

    def test_12_abbruch_der_rueckfrage(self):
        f = self.gestartet(antworten=(False,))
        f.schliessen_anfrage()
        pumpen(self.root, lambda: False, timeout=0.3)
        self.assertEqual(self.bridge.beenden_threads, [])
        self.assertEqual(f.phase, fm.LAEUFT)
        self.assertFalse(self.zerstoert())
        self.assertEqual(self.fragen, [("Bridge beenden?", "MainThread")])
        self.assertFalse(f.knopf_beenden.instate(["disabled"]))

    def test_13_ereignisschleife_bleibt_beim_beenden_bedienbar(self):
        sperre = threading.Event()
        f = self.gestartet(bridge=FakeBridge(beenden_sperre=sperre))
        f.schliessen_anfrage()
        self.assertTrue(pumpen(self.root, lambda: self.bridge.beenden_threads))
        self.assertEqual(f.var["banner"].get(), "Bridge wird beendet …")
        self.assertTrue(f.knopf_beenden.instate(["disabled"]))
        ausgefuehrt = []
        self.root.after(20, lambda: ausgefuehrt.append(threading.current_thread().name))
        takte = f.takte
        self.assertTrue(pumpen(self.root, lambda: ausgefuehrt and f.takte >= takte + 3))   # Schleife läuft weiter
        self.assertTrue(f.beenden_laeuft)
        self.assertEqual(ausgefuehrt, ["MainThread"])
        sperre.set()
        self.assertTrue(pumpen(self.root, self.zerstoert))
        self.assertEqual(f.phase, fm.FERTIG)

    def test_beenden_nicht_ok_ergibt_exit_1(self):
        f = self.gestartet(bridge=FakeBridge(ok=False))
        with self.assertLogs("bridge.gui.fenster", level="ERROR"):
            f.schliessen_anfrage()
            self.assertTrue(pumpen(self.root, self.zerstoert))
        self.assertEqual(f.exit_code, 1)

    def test_schliessen_waehrend_des_starts(self):
        sperre = threading.Event()
        f = self.fenster(FakeBridge(start_sperre=sperre))
        f.starten()
        pumpen(self.root, lambda: False, timeout=0.1)
        f.schliessen_anfrage()                                                      # Bridge startet noch
        self.assertEqual(f.var["banner"].get(), "Bridge wird nach dem Start beendet …")
        self.assertEqual(self.bridge.beenden_threads, [])
        sperre.set()
        self.assertTrue(pumpen(self.root, self.zerstoert))
        self.assertEqual((self.bridge.beenden_threads, f.exit_code), (["gui-beenden"], 0))

    def test_signal_beendet_ohne_rueckfrage(self):
        f = self.gestartet()
        f._ende.set()                                                               # wie der Signalhandler
        self.assertTrue(pumpen(self.root, self.zerstoert))
        self.assertEqual((self.fragen, self.bridge.beenden_threads, f.exit_code), ([], ["gui-beenden"], 0))

    def test_unerwartetes_ende_ergibt_exit_1(self):
        f = self.gestartet()
        self.bridge.laeuft_wert = False                                             # KNX-Thread beendet
        with self.assertLogs("bridge.gui.fenster", level="ERROR"):
            self.assertTrue(pumpen(self.root, self.zerstoert))
        self.assertEqual((f.unerwartet, f.exit_code), (True, 1))


class TestTakt(Basis):
    def test_14_aktualisierung_ueber_root_after_ohne_neue_widgets(self):
        f = self.fenster(takt_ms=40)
        f.starten()
        self.assertTrue(pumpen(self.root, lambda: f.phase == fm.LAEUFT))
        widgets_vorher = self._alle_widgets()
        aufrufe = self.bridge.vermittler.aufrufe
        self.assertTrue(pumpen(self.root, lambda: self.bridge.vermittler.aufrufe >= aufrufe + 5))
        self.bridge.vermittler.aktuell = abbild({"MQTT": False}, mqtt={"verbunden": 2})
        self.assertTrue(pumpen(self.root, lambda: f.var["mqtt_zustand"].get() == fm.SYMBOL[st.GETRENNT]))
        self.assertEqual(self._alle_widgets(), widgets_vorher)                       # nur Texte geändert
        self.assertEqual(self.bridge.vermittler.threads, {"MainThread"})

    def test_14_takt_verwendet_root_after(self):
        f = self.fenster(takt_ms=500)
        geplant = []
        echt = self.root.after
        self.root.after = lambda ms, fn=None, *a: geplant.append((ms, getattr(fn, "__name__", ""))) or echt(ms, fn, *a)
        f.starten()
        self.assertIn((500, "_takt"), geplant)
        self.assertIn((10, "_start_pruefen"), geplant)

    def _alle_widgets(self):
        gefunden, offen = [], [self.root]
        while offen:
            w = offen.pop()
            gefunden.append(str(w))
            offen.extend(w.winfo_children())
        return sorted(gefunden)


if __name__ == "__main__":
    unittest.main()

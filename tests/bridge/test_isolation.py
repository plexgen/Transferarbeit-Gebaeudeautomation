"""
Isolations- und Architekturtests der Bridge-Engine, Etappe 7.2c (Detailkonzept AP7.0c, Kapitel 0, 4.2, 4.3, 6.3).

Statisch (Syntaxbaum von src/bridge/engine.py und src/bridge/bausteine.py):
- nur erlaubte Importe; keine Netz-, KNX-, GUI-, Datei-, Datenbank-, Prozess-, Uhr- oder Timer-Abhängigkeiten;
- keine fest eingetragenen Gruppenadressen, Topics oder Teamnummern;
- Zugriffe auf common.mapping / common.topics / common.dpt / threading nur auf die vorgesehenen Namen;
- S3 und Option B im Aufbau der Aufrufe sichtbar.
Dynamisch:
- vollständiger Ablauf ohne Netz, Dateien, Datenbank, Prozesse, Uhr, Timer und Thread-Start;
- Matrix der Befehlsrechte je Aufrufpunkt (Option B);
- Engine verwendet ausschliesslich die übergebene Konfiguration; kein versteckter Baustein-Bestand.
Dokumentierte Grenze: gemeinsamer Python-Zustand zwischen Bausteinen ist durch die Engine nicht isolierbar.
"""

import ast
import builtins
import inspect
import json
import re
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import _pfad
from xknx.dpt import DPTArray, DPTBinary

from bridge import bausteine, engine
from bridge.engine import FEHLER, EngineTabelle, Ergebnis, KnxBefehl, MappingEngine, MqttStatus
from common import dpt, mapping, topics
from common import import_export as ie

BRIDGE = _pfad.SRC / "bridge"
MODULE = {"engine": BRIDGE / "engine.py", "bausteine": BRIDGE / "bausteine.py"}


def baum(name):
    return ast.parse(MODULE[name].read_text(encoding="utf-8"))


def ist_type_checking(knoten):
    return isinstance(knoten, ast.If) and isinstance(knoten.test, ast.Name) and knoten.test.id == "TYPE_CHECKING"


def importe(name, laufzeit=True):
    """Importierte Module (absolut, «.x» relativ); laufzeit=True: ohne Blöcke unter «if TYPE_CHECKING:»."""
    gefunden = []
    for knoten in baum(name).body:
        if laufzeit and ist_type_checking(knoten):
            continue
        for k in ast.walk(knoten):
            if isinstance(k, ast.Import):
                gefunden += [a.name for a in k.names]
            elif isinstance(k, ast.ImportFrom):
                punkte = "." * k.level
                if k.module is None:                                         # «from . import x»
                    gefunden += [punkte + a.name for a in k.names]
                elif k.module == "common":                                   # «from common import x»
                    gefunden += [f"common.{a.name}" for a in k.names]
                else:
                    gefunden.append(punkte + k.module)
    return gefunden


def attribute(name, objekt):
    """Alle Namen, auf die im Modul über «objekt.xyz» zugegriffen wird."""
    return {k.attr for k in ast.walk(baum(name))
            if isinstance(k, ast.Attribute) and isinstance(k.value, ast.Name) and k.value.id == objekt}


def zeichenketten(name):
    return [k.value for k in ast.walk(baum(name)) if isinstance(k, ast.Constant) and isinstance(k.value, str)]


def funktion(name, funktionsname):
    for k in ast.walk(baum(name)):
        if isinstance(k, ast.FunctionDef) and k.name == funktionsname:
            return k
    raise AssertionError(f"Funktion {funktionsname} nicht gefunden")


def z(bezeichnung, topic, ga, dpt_nr="1.001", richtung="mqtt_zu_knx", aktiv=True):
    return mapping.Zuordnung(bezeichnung=bezeichnung, topic=topic, gruppenadresse=ga, dpt=dpt_nr,
                             richtung=richtung, aktiv=aktiv)


def konfig(*zs):
    return mapping.MappingKonfiguration(name="Isolation", team=3, zuordnungen=list(zs))


def grundkonfig():
    return konfig(z("Fahren", "Achse/Fahren", "6/0/1", "1.008"), z("Wert", "Achse/Wert", "6/1/1", "5.001", "knx_zu_mqtt"),
                  z("Schalten", "Achse/Schalter", "6/0/2"), z("Rueck", "Achse/Schalter", "6/1/2", richtung="knx_zu_mqtt"))


def befehl(ga="6/0/1", d="1.008", text="DOWN"):
    return KnxBefehl(ga, d, dpt.zu_knx(d, dpt.mqtt_zu_wert(d, text)), "x")


class Allesbefehler:
    """Baustein, der aus jedem Aufrufpunkt genau einen gültigen KnxBefehl liefert."""

    def __init__(self, name, topics_=(), ga=()):
        self.name, self.topics, self.beobachtete_ga = name, frozenset(topics_), frozenset(ga)

    def bei_mqtt(self, rel, text, zeit):
        return Ergebnis((befehl(),))

    def bei_knx(self, ga, wert, zeit):
        return Ergebnis((befehl(),))

    def tick(self, zeit):
        return Ergebnis((befehl(),))


# ------------------------------------------------------------------
# Abhängigkeiten (statisch)
# ------------------------------------------------------------------

VERBOTENE_MODULE = ("paho", "xknx", "webview", "tkinter", "sqlite3", "socket", "ssl", "http", "urllib", "asyncio",
                    "subprocess", "multiprocessing", "concurrent", "signal", "os", "sys", "pathlib", "io", "shutil",
                    "tempfile", "json", "pickle", "logging", "time", "datetime", "sched", "select", "selectors",
                    "queue", "common.mqtt_hilfe", "common.konfiguration", "common.datenbank", "common.import_export",
                    "common.ergebnis", "dozent", "simulator", "web")


class TestAbhaengigkeiten(unittest.TestCase):
    def test_laufzeitimporte_engine(self):
        self.assertEqual(sorted(set(importe("engine"))),
                         [".bausteine", "common.dpt", "common.mapping", "common.topics", "dataclasses", "threading", "types"])

    def test_laufzeitimporte_bausteine(self):
        self.assertEqual(sorted(set(importe("bausteine"))), ["__future__", "typing"])
        self.assertEqual(sorted(set(importe("bausteine", laufzeit=False)) - set(importe("bausteine"))),
                         [".engine", "common.mapping"])                      # nur für Typangaben

    def test_keine_verbotenen_module(self):
        for name in MODULE:
            for imp in importe(name, laufzeit=False):
                modul = imp.lstrip(".")
                with self.subTest(modul=name, imp=imp):
                    self.assertFalse(any(modul == v or modul.startswith(v + ".") for v in VERBOTENE_MODULE))

    def test_keine_ein_ausgabe_aufrufe(self):
        verboten = {"open", "exec", "eval", "compile", "__import__", "input", "print", "breakpoint", "globals"}
        for name in MODULE:
            aufrufe = {k.func.id for k in ast.walk(baum(name)) if isinstance(k, ast.Call) and isinstance(k.func, ast.Name)}
            with self.subTest(modul=name):
                self.assertEqual(aufrufe & verboten, set())

    def test_threading_nur_lock(self):
        self.assertEqual(attribute("engine", "threading"), {"Lock"})          # kein Thread, Timer, Event
        self.assertEqual(attribute("bausteine", "threading"), set())

    def test_common_nur_vorgesehene_namen(self):
        self.assertEqual(attribute("engine", "mapping"),
                         {"MappingKonfiguration", "validiere", "pruefe_gruppenadresse", "ValidierungsFehler",
                          "konfiguration_aus_dict"})
        self.assertEqual(attribute("engine", "topics"), {"pruefe_relatives_topic", "TopicFehler"})
        self.assertEqual(attribute("engine", "dpt_modul"),
                         {"uebersetze_mqtt_zu_knx", "zu_knx", "von_knx", "uebersetze_knx_zu_mqtt", "DptFehler",
                          "UNTERSTUETZTE_DPT"})
        self.assertEqual(attribute("engine", "bausteine_modul"), {"formfehler"})   # BAUSTEINE wird nicht gelesen


# ------------------------------------------------------------------
# Generische Architektur (statisch und dynamisch)
# ------------------------------------------------------------------

GA_MUSTER = re.compile(r"\b\d{1,2}/\d/\d{1,3}\b")


class TestGenerisch(unittest.TestCase):
    def test_keine_festen_gruppenadressen(self):
        for name in MODULE:
            with self.subTest(modul=name):
                self.assertEqual([s for s in zeichenketten(name) if GA_MUSTER.search(s)], [])

    def test_keine_festen_topics_teams_oder_testmaterial(self):
        verdaechtig = re.compile(r"team\d|hallenbad|B-TGA|Buero|EIN_AUS|Jalousie|Rollladen|Dimmer", re.IGNORECASE)
        projekt_topics = set(topics.SIMULATOR_MESSWERTE + topics.SIMULATOR_STATUS + topics.SIMULATOR_STEUERUNG)
        for name in MODULE:
            texte = zeichenketten(name)
            with self.subTest(modul=name):
                self.assertEqual([s for s in texte if verdaechtig.search(s)], [])
                self.assertEqual([s for s in texte if any(t in s for t in projekt_topics)], [])

    def test_keine_teamnummer_oder_basis(self):
        for name in MODULE:
            zahlen = [k.value for k in ast.walk(baum(name)) if isinstance(k, ast.Constant)
                      and isinstance(k.value, int) and not isinstance(k.value, bool)]
            with self.subTest(modul=name):
                self.assertEqual([n for n in zahlen if n not in (1, 60)], [])  # nur Zählbeginn und Kürzungslänge
        self.assertNotIn("BASIS_STANDARD", attribute("engine", "topics"))
        self.assertNotIn("pruefe_team", attribute("engine", "topics"))

    def test_keine_veraenderlichen_modulzustaende(self):
        erlaubt = (str, int, tuple, frozenset, Ergebnis)
        for wert_name, wert in vars(engine).items():
            if wert_name.startswith("__") or inspect.ismodule(wert) or inspect.isclass(wert) or callable(wert):
                continue
            with self.subTest(name=wert_name):
                self.assertIsInstance(wert, erlaubt)

    def test_baustein_verzeichnis_leer_und_nicht_automatisch(self):
        self.assertEqual(bausteine.BAUSTEINE, {})
        parameter = inspect.signature(EngineTabelle.aus_konfiguration).parameters
        self.assertEqual(list(parameter), ["konfig", "fabriken"])
        self.assertEqual(parameter["fabriken"].default, ())
        # Auch ein (nur im Test) eingetragener Baustein wird ohne «fabriken» nicht aktiviert.
        with mock.patch.dict(bausteine.BAUSTEINE, {"Versteckt": lambda k: Allesbefehler("Versteckt", ga={"6/1/1"})}):
            t = EngineTabelle.aus_konfiguration(grundkonfig())
        self.assertEqual(t.baustein_namen, ())

    def test_nur_die_uebergebene_konfiguration_zaehlt(self):
        a = MappingEngine(EngineTabelle.aus_konfiguration(grundkonfig()))
        b = MappingEngine(EngineTabelle.aus_konfiguration(konfig(z("Anderes", "Achse/Fahren", "7/0/7", "1.008"))))
        self.assertEqual(a.mqtt_zu_knx("Achse/Fahren", "UP", 0.0).befehle[0].ga, "6/0/1")
        self.assertEqual(b.mqtt_zu_knx("Achse/Fahren", "UP", 0.0).befehle[0].ga, "7/0/7")
        self.assertEqual(b.mqtt_zu_knx("Achse/Schalter", "ON", 0.0).befehle, ())     # nur in a konfiguriert
        self.assertEqual(b.knx_zu_mqtt("6/1/1", DPTArray((1,)), 0.0), Ergebnis())
        self.assertEqual(a.tabelle.sendende_topics, frozenset({"Achse/Fahren", "Achse/Schalter"}))
        leer = MappingEngine(EngineTabelle.aus_konfiguration(konfig()))
        self.assertEqual((leer.tabelle.sendende_topics, leer.tick(1.0)), (frozenset(), Ergebnis()))

    def test_teamnummer_der_konfiguration_ohne_einfluss(self):
        ergebnisse = []
        for team in (None, 1, 10):
            k = grundkonfig()
            k.team = team
            e = MappingEngine(EngineTabelle.aus_konfiguration(k))
            ergebnisse.append((e.mqtt_zu_knx("Achse/Fahren", "DOWN", 0.0), e.knx_zu_mqtt("6/1/2", DPTBinary(1), 0.0)))
        self.assertEqual(ergebnisse[0], ergebnisse[1])
        self.assertEqual(ergebnisse[0], ergebnisse[2])


# ------------------------------------------------------------------
# S3 und Option B (statisch und dynamisch)
# ------------------------------------------------------------------

def aufrufe_von(funktionsknoten, name):
    return [k for k in ast.walk(funktionsknoten) if isinstance(k, ast.Call) and isinstance(k.func, ast.Name)
            and k.func.id == name]


def schluessel(aufruf, name):
    return next(kw.value for kw in aufruf.keywords if kw.arg == name)


class TestS3UndOptionB(unittest.TestCase):
    def test_statisch_knx_zu_mqtt_ohne_befehl(self):
        f = funktion("engine", "knx_zu_mqtt")
        self.assertEqual(aufrufe_von(f, "KnxBefehl"), [])                     # erzeugt nie selbst einen Befehl
        aufrufe = aufrufe_von(f, "_aufrufen")
        self.assertEqual(len(aufrufe), 1)
        self.assertEqual(aufrufe[0].args[1].value, "bei_knx")
        wert = schluessel(aufrufe[0], "befehle_erlaubt")
        self.assertIsInstance(wert, ast.Constant)
        self.assertIs(wert.value, False)
        self.assertTrue(aufrufe_von(f, "_ohne_befehle"))                       # letzte Schutzstufe

    def test_statisch_tick_option_b(self):
        aufrufe = aufrufe_von(funktion("engine", "tick"), "_aufrufen")
        self.assertEqual(len(aufrufe), 1)
        self.assertEqual(ast.unparse(schluessel(aufrufe[0], "befehle_erlaubt")), "not b.beobachtete_ga")

    def test_statisch_bei_mqtt_mit_befehlen(self):
        aufrufe = aufrufe_von(funktion("engine", "mqtt_zu_knx"), "_aufrufen")
        self.assertEqual(len(aufrufe), 1)
        self.assertIs(schluessel(aufrufe[0], "befehle_erlaubt").value, True)

    def test_matrix_befehlsrechte(self):
        """Option B (Entscheid vom 25.11.2026): wer darf einen KnxBefehl liefern?"""
        faelle = (  # (Aufrufpunkt, beobachtet der Baustein GA?, Befehl erlaubt?)
            ("bei_mqtt", False, True),
            ("bei_mqtt", True, True),
            ("bei_knx", True, False),
            ("tick", False, True),
            ("tick", True, False),
        )
        for punkt, beobachtet, erlaubt in faelle:
            with self.subTest(punkt=punkt, beobachtet=beobachtet):
                b = lambda k, x=beobachtet: Allesbefehler("B", topics_={"Achse/Fahren"}, ga={"6/1/1"} if x else ())
                e = MappingEngine(EngineTabelle.aus_konfiguration(grundkonfig(), [b]))
                r = {"bei_mqtt": lambda: e.mqtt_zu_knx("Achse/Fahren", "UP", 1.0),
                     "bei_knx": lambda: e.knx_zu_mqtt("6/1/1", DPTArray((10,)), 1.0),
                     "tick": lambda: e.tick(1.0)}[punkt]()
                if erlaubt:
                    self.assertEqual(r.befehle, (KnxBefehl("6/0/1", "1.008", DPTBinary(1), "B"),))
                    self.assertEqual(r.meldungen, ())
                else:
                    self.assertEqual(r.befehle, ())
                    self.assertTrue(r.meldungen and all("S3" in m.text and m.stufe == FEHLER for m in r.meldungen))

    def test_topic_vollstaendig_uebernommen(self):
        stumm = lambda k: type("Stumm", (Allesbefehler,), {"bei_mqtt": lambda self, *a: Ergebnis()})("S", {"Achse/Fahren"})
        e = MappingEngine(EngineTabelle.aus_konfiguration(grundkonfig(), [stumm]))
        self.assertEqual(e.mqtt_zu_knx("Achse/Fahren", "UP", 0.0), Ergebnis())          # Standardweg nicht ausgeführt
        self.assertEqual(e.mqtt_zu_knx("Achse/Schalter", "ON", 0.0).befehle[0].ga, "6/0/2")

    def test_fehler_und_ungueltige_ausgaben_isoliert(self):
        def kaputt(k):
            b = Allesbefehler("Kaputt", ga={"6/1/1"})
            b.bei_knx = lambda *a: (_ for _ in ()).throw(RuntimeError("x"))
            b.tick = lambda *a: "keine Ausgabe"
            return b
        gut = lambda k: Allesbefehler("Gut", topics_={"Achse/Fahren"})
        e = MappingEngine(EngineTabelle.aus_konfiguration(grundkonfig(), [kaputt, gut]))
        r = e.knx_zu_mqtt("6/1/1", DPTArray((255,)), 0.0)
        self.assertEqual(r.status, (MqttStatus("Achse/Wert", "100", "Wert"),))
        self.assertEqual([m.quelle for m in r.meldungen], ["Kaputt"])
        r = e.tick(1.0)
        self.assertEqual(r.befehle, (KnxBefehl("6/0/1", "1.008", DPTBinary(1), "Gut"),))   # anderer Baustein unberührt
        self.assertEqual([m.quelle for m in r.meldungen], ["Kaputt"])

    def test_grenze_gemeinsamer_zustand_nicht_isolierbar(self):
        """
        Dokumentierte Grenze von Option B: Zwei Bausteine, die über gemeinsamen Python-Zustand zusammenarbeiten,
        kann die Engine nicht trennen. Der beobachtende Baustein speichert den KNX-Wert, der zeitbasierte (ohne
        beobachtete GA) liest ihn und liefert in tick einen Befehl. Dieser Test hält das Verhalten fest; verhindert
        wird es nur durch die Prüfung des Bausteincodes vor einer Aktivierung (O-5).
        """
        gemeinsam = {}

        class Beobachter(Allesbefehler):
            def bei_knx(self, ga, wert, zeit):
                gemeinsam["wert"] = wert
                return Ergebnis()

        class Zeitgeber(Allesbefehler):
            def tick(self, zeit):
                return Ergebnis((befehl(),)) if "wert" in gemeinsam else Ergebnis()

        e = MappingEngine(EngineTabelle.aus_konfiguration(
            grundkonfig(), [lambda k: Beobachter("Beob", ga={"6/1/1"}), lambda k: Zeitgeber("Zeit")]))
        self.assertEqual(e.tick(0.0).befehle, ())
        e.knx_zu_mqtt("6/1/1", DPTArray((40,)), 1.0)
        self.assertEqual(len(e.tick(2.0).befehle), 1)                         # nicht durch die Engine verhinderbar


# ------------------------------------------------------------------
# Laufzeit-Isolation (dynamisch)
# ------------------------------------------------------------------

class TestLaufzeitIsolation(unittest.TestCase):
    def test_vollstaendiger_ablauf_ohne_ein_ausgabe(self):
        def verboten(*a, **k):
            raise AssertionError("unerlaubte Ein-/Ausgabe, Uhr, Timer oder Thread")
        sperren = [mock.patch.object(socket.socket, "connect", verboten), mock.patch("socket.create_connection", verboten),
                   mock.patch("socket.getaddrinfo", verboten), mock.patch.object(sqlite3, "connect", verboten),
                   mock.patch.object(subprocess, "Popen", verboten), mock.patch.object(builtins, "open", verboten),
                   mock.patch("time.time", verboten), mock.patch("time.monotonic", verboten),
                   mock.patch("time.perf_counter", verboten), mock.patch("time.sleep", verboten),
                   mock.patch.object(threading, "Timer", verboten), mock.patch.object(threading.Thread, "start", verboten)]
        for s in sperren:
            s.start()
        try:
            fabriken = [lambda k: Allesbefehler("Zeit", topics_={"Achse/Fahren"}), lambda k: Allesbefehler("Beob", ga={"6/1/1"})]
            e = MappingEngine(EngineTabelle.aus_konfiguration(grundkonfig(), fabriken))
            ausgaben = [e.mqtt_zu_knx("Achse/Fahren", "UP", 1.0), e.mqtt_zu_knx("Achse/Schalter", "ON", 1.0),
                        e.mqtt_zu_knx("Achse/Unbekannt", "ON", 1.0), e.knx_zu_mqtt("6/1/1", DPTArray((9,)), 1.0),
                        e.knx_zu_mqtt("6/1/2", DPTBinary(1), 1.0), e.knx_zu_mqtt("6/1/1", None, 1.0), e.tick(2.0)]
            e.tabelle_ersetzen(EngineTabelle.aus_konfiguration(grundkonfig(), fabriken))
            ausgaben.append(e.tick(3.0))
        finally:
            for s in reversed(sperren):
                s.stop()
        self.assertTrue(all(isinstance(a, Ergebnis) for a in ausgaben))
        self.assertEqual(len(ausgaben[-1].befehle), 1)                        # nur der zeitbasierte Baustein


# ------------------------------------------------------------------
# AP7.3c: Konfigurationsmodule einstellungen und aktive_konfig
# ------------------------------------------------------------------

KONFIG_MODULE = {"einstellungen": BRIDGE / "einstellungen.py", "aktive_konfig": BRIDGE / "aktive_konfig.py"}
KONFIG_VERBOTEN = ("paho", "xknx", "webview", "tkinter", "sqlite3", "dozent", "socket", "ssl", "http", "urllib",
                   "asyncio", "subprocess", "multiprocessing", "importlib", "common.mqtt_hilfe", "common.datenbank")


def baum_konfig(name):
    return ast.parse(KONFIG_MODULE[name].read_text(encoding="utf-8"))


def importe_konfig(name):
    gefunden = []
    for k in ast.walk(baum_konfig(name)):
        if isinstance(k, ast.Import):
            gefunden += [a.name for a in k.names]
        elif isinstance(k, ast.ImportFrom):
            punkte = "." * k.level
            if k.module == "common":
                gefunden += [f"common.{a.name}" for a in k.names]
            else:
                gefunden.append(punkte + (k.module or ""))
    return sorted(set(gefunden))


def prozess(code):
    """Führt code in einem eigenen Python-Prozess aus (src im Suchpfad, Netz gesperrt); gibt stdout zurück."""
    vorspann = ("import sys, socket\n"
                f"sys.path.insert(0, {str(_pfad.SRC)!r})\n"
                "def _verboten(*a, **k):\n    raise AssertionError('Netzwerkzugriff')\n"
                "socket.socket.connect = _verboten\nsocket.create_connection = _verboten\n")
    r = subprocess.run([sys.executable, "-I", "-B", "-c", vorspann + code], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise AssertionError(f"Prozess fehlgeschlagen ({r.returncode}): {r.stderr[-2000:]}")
    return r.stdout


class TestKonfigurationsmodule(unittest.TestCase):
    def test_importe_statisch(self):
        self.assertEqual(importe_konfig("einstellungen"),
                         [".aktive_konfig", "common.konfiguration", "common.topics", "dataclasses", "pathlib"])
        self.assertEqual(importe_konfig("aktive_konfig"),
                         [".engine", "common.import_export", "common.konfiguration", "common.mapping", "common.topics",
                          "dataclasses", "json", "os", "pathlib", "re", "threading"])
        for name in KONFIG_MODULE:
            for imp in importe_konfig(name):
                with self.subTest(modul=name, imp=imp):
                    self.assertFalse(any(imp.lstrip(".") == v or imp.lstrip(".").startswith(v + ".") for v in KONFIG_VERBOTEN))

    def test_kein_zyklus_im_importgraphen(self):
        """einstellungen → aktive_konfig → engine → bausteine (bausteine → engine nur unter TYPE_CHECKING)."""
        self.assertNotIn(".einstellungen", importe_konfig("aktive_konfig"))
        self.assertNotIn(".einstellungen", importe("engine", laufzeit=False))
        self.assertNotIn(".aktive_konfig", importe("engine", laufzeit=False))
        self.assertEqual([i for i in importe("bausteine") if i.startswith(".")], [])

    def test_keine_dynamischen_importe_oder_ausfuehrung(self):
        eingebaut = {"__import__", "exec", "eval", "compile", "globals", "setattr"}      # eingebaute Funktionen
        for name in KONFIG_MODULE:
            aufrufe = [k for k in ast.walk(baum_konfig(name)) if isinstance(k, ast.Call)]
            namen = {k.func.id for k in aufrufe if isinstance(k.func, ast.Name)}
            attribute_ = {k.func.attr for k in aufrufe if isinstance(k.func, ast.Attribute)}   # z. B. re.compile erlaubt
            with self.subTest(modul=name):
                self.assertEqual(namen & eingebaut, set())
                self.assertNotIn("import_module", attribute_)

    def test_keine_festen_werte(self):
        verdaechtig = re.compile(r"team\d|hallenbad|B-TGA|Buero|EIN_AUS|Jalousie|Rollladen|Dimmer|mosquitto", re.I)
        for name in KONFIG_MODULE:
            texte = [k.value for k in ast.walk(baum_konfig(name)) if isinstance(k, ast.Constant) and isinstance(k.value, str)]
            with self.subTest(modul=name):
                self.assertEqual([t for t in texte if GA_MUSTER.search(t)], [])
                self.assertEqual([t for t in texte if verdaechtig.search(t)], [])

    def test_keine_fest_eingebaute_teamnummer(self):
        """Teamprüfungen erhalten immer eine Variable, nie eine Zahl."""
        for name in KONFIG_MODULE:
            for k in ast.walk(baum_konfig(name)):
                if isinstance(k, ast.Call) and isinstance(k.func, ast.Attribute) and k.func.attr in ("pruefe_team", "team_segment"):
                    with self.subTest(modul=name, aufruf=ast.unparse(k)):
                        self.assertTrue(all(isinstance(a, ast.Name) for a in k.args))

    def test_bausteine_nicht_automatisch_aktiviert(self):
        from bridge import aktive_konfig
        with tempfile.TemporaryDirectory(prefix="ap73c_iso_") as t:
            ordner = Path(t)
            quelle = ordner / "q.json"
            quelle.write_text(json.dumps(ie.exportiere(konfig(z("Fahren", "Achse/Fahren", "6/0/1", "1.008")))),
                              encoding="utf-8")
            e = MappingEngine(EngineTabelle.aus_konfiguration(konfig()))
            with mock.patch.dict(bausteine.BAUSTEINE, {"Versteckt": lambda k: Allesbefehler("Versteckt")}):
                ak = aktive_konfig.AktiveKonfiguration(ordner / "team3" / "aktive_konfiguration.json", 3, e)
                self.assertTrue(ak.uebernehmen(quelle).ok)
                self.assertEqual(e.tabelle.baustein_namen, ())
                self.assertTrue(aktive_konfig.AktiveKonfiguration(ordner / "team3" / "aktive_konfiguration.json", 3, e).starten().ok)
                self.assertEqual(e.tabelle.baustein_namen, ())

    def test_importreihenfolgen_in_eigenen_prozessen(self):
        reihen = ("bridge", "bridge.einstellungen", "bridge.aktive_konfig", "bridge.engine", "bridge.bausteine",
                  "bridge.bausteine bridge.engine", "bridge.aktive_konfig bridge.einstellungen",
                  "bridge.einstellungen bridge.aktive_konfig bridge.engine bridge.bausteine")
        for reihe in reihen:
            with self.subTest(reihe=reihe):
                aus = prozess("import importlib, threading, os\n"
                              "vorher = set(sys.modules)\n"
                              f"for m in {reihe.split()!r}: importlib.import_module(m)\n"
                              "neu = {n.split('.')[0] for n in set(sys.modules) - vorher}\n"
                              "print(threading.active_count(), sorted(neu & {'paho', 'webview', 'tkinter', 'sqlite3', 'dozent'}))\n")
                self.assertEqual(aus.split(), ["1", "[]"])                      # kein Thread, keine verbotenen Module

    def test_konfigurationsverwaltung_ohne_netz_in_eigenem_prozess(self):
        with tempfile.TemporaryDirectory(prefix="ap73c_netz_") as t:
            aus = prozess(
                "import json, os, threading\nfrom pathlib import Path\n"
                f"os.environ['LOCALAPPDATA'] = {t!r}\n"
                "from bridge import einstellungen as eg, aktive_konfig as akm\n"
                "from bridge.engine import EngineTabelle, MappingEngine\n"
                "from common import import_export as ie, mapping\n"
                "o = eg.bridge_ordner(4)\n"
                "eg.pfad_bridge_json(4).write_text(json.dumps({'team': 4, 'broker': 'broker.test', 'startabfrage': True}), encoding='utf-8')\n"
                "e = eg.lade_einstellungen(eg.pfad_bridge_json(4), erwartetes_team=4)\n"
                "k = mapping.MappingKonfiguration('K', 4, [mapping.Zuordnung('A', 'X/A', '2/0/1', '1.001', 'mqtt_zu_knx')])\n"
                "q = Path(os.environ['LOCALAPPDATA']) / 'q.json'; q.write_text(json.dumps(ie.exportiere(k)), encoding='utf-8')\n"
                "m = MappingEngine(EngineTabelle.aus_konfiguration(mapping.MappingKonfiguration('leer', 4)))\n"
                "a = akm.AktiveKonfiguration(eg.pfad_aktive_konfig(4), 4, m)\n"
                "print(a.uebernehmen(q).ok, akm.AktiveKonfiguration(eg.pfad_aktive_konfig(4), 4, m).starten().ok,"
                " len(e.hinweise), threading.active_count())\n")
        self.assertEqual(aus.split(), ["True", "True", "1", "1"])


if __name__ == "__main__":
    unittest.main()

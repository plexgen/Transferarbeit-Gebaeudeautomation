"""
AP7.5b: statische Grenzen der Oberfläche (nur ast.parse, kein Import).
- status.py ohne Tkinter, ohne Threads, ohne Kanäle;
- kein GUI-Modul importiert Engine, Sendewerk, MQTT- oder KNX-Kanal (Ausnahme: KnxVersionFehler im Einstieg);
- das Fenster nutzt von der Bridge nur starten/beenden/laeuft/konfiguration/vermittler und vom Vermittler nur
  abbild/aktive_konfiguration;
- die Hilfsthreads berühren kein Widget und keine Tk-Methode.
"""

import ast
import unittest

import _pfad

GUI = _pfad.SRC / "bridge" / "gui"


def baum(name):
    return ast.parse((GUI / name).read_text(encoding="utf-8"))


def importe(b):
    gefunden = set()
    for k in ast.walk(b):
        if isinstance(k, ast.Import):
            gefunden |= {a.name for a in k.names}
        elif isinstance(k, ast.ImportFrom):
            modul = ("." * k.level) + (k.module or "")
            gefunden |= {modul} | {f"{modul}.{a.name}" for a in k.names}
    return gefunden


class TestGrenzen(unittest.TestCase):
    def test_status_ohne_tkinter_und_threads(self):
        i = importe(baum("status.py"))
        self.assertFalse({m for m in i if "tkinter" in m or "threading" in m or "kanal" in m or "engine" in m})
        self.assertEqual({m for m in i if not m.startswith("..diagnose")}, {"time", "dataclasses", "datetime",
                                                                            "dataclasses.dataclass",
                                                                            "datetime.datetime"})

    def test_keine_kernkomponenten(self):
        verboten = ("engine", "sendewerk", "mqtt_kanal", "bausteine", "aktive_konfig", "paho", "xknx")
        for datei in ("__init__.py", "status.py", "fenster.py", "__main__.py", "zuordnungen.py"):
            with self.subTest(datei=datei):
                i = importe(baum(datei))
                self.assertFalse([m for m in i if any(v in m for v in verboten)], i)
        knx = [m for m in importe(baum("__main__.py")) if "knx_kanal" in m]
        self.assertEqual(sorted(knx), ["..knx_kanal", "..knx_kanal.KnxVersionFehler"])
        self.assertFalse([m for m in importe(baum("fenster.py")) if "knx_kanal" in m or "lebenszyklus" in m])

    def test_fenster_nutzt_nur_erlaubte_schnittstellen(self):
        b = baum("fenster.py")
        bridge = {k.attr for k in ast.walk(b) if isinstance(k, ast.Attribute) and isinstance(k.value, ast.Attribute)
                  and k.value.attr == "_bridge"}
        self.assertEqual(bridge, {"starten", "beenden", "laeuft", "konfiguration"})
        getattr_zugriffe = {k.args[1].value for k in ast.walk(b) if isinstance(k, ast.Call)
                            and getattr(k.func, "id", None) == "getattr" and len(k.args) > 1
                            and isinstance(k.args[0], ast.Attribute) and k.args[0].attr == "_bridge"}
        self.assertEqual(getattr_zugriffe, {"vermittler"})
        vermittler = {k.func.attr for k in ast.walk(b) if isinstance(k, ast.Call) and isinstance(k.func, ast.Attribute)
                      and isinstance(k.func.value, ast.Name) and k.func.value.id == "vermittler"}
        self.assertEqual(vermittler, {"abbild", "aktive_konfiguration"})

    def test_hilfsthreads_ohne_tk(self):
        b = baum("fenster.py")
        for name in ("_start_im_hilfsthread", "_beenden_im_hilfsthread"):
            with self.subTest(funktion=name):
                f = next(k for k in ast.walk(b) if isinstance(k, ast.FunctionDef) and k.name == name)
                attribute = {k.attr for k in ast.walk(f) if isinstance(k, ast.Attribute)}
                self.assertFalse(attribute & {"root", "var", "knopf_beenden", "zustand_label", "after", "_melden",
                                              "_fragen"}, attribute)
                self.assertTrue(attribute <= {"_bridge", "starten", "beenden", "_start_ergebnis", "_start_fertig",
                                              "_beendigung", "_beenden_fehler", "_beenden_fertig", "set"}, attribute)

    def test_thread_ziele_sind_die_hilfsthreads(self):
        b = baum("fenster.py")
        ziele = sorted(ast.unparse(kw.value) for k in ast.walk(b) if isinstance(k, ast.Call)
                       and getattr(k.func, "attr", None) == "Thread" for kw in k.keywords if kw.arg == "target")
        self.assertEqual(ziele, ["self._beenden_im_hilfsthread", "self._start_im_hilfsthread"])

    def test_zuordnungen_nur_lesend_ohne_threads(self):
        """AP7.5c: Zuordnungsübersicht ohne Threads, ohne Bridge-Zugriff, ohne Lebenszyklus-Import."""
        b = baum("zuordnungen.py")
        i = importe(b)
        self.assertEqual(sorted(m for m in i if not m.startswith(("tkinter", "common"))),
                         ["..diagnose", "..diagnose.FEHLER", "..vermittler", "..vermittler.STAND_AKTIV_UNVOLLSTAENDIG",
                          "..vermittler.STAND_GESPEICHERT_NICHT_AKTIV", "..vermittler.STAND_INKONSISTENT"])
        self.assertEqual(sorted(m for m in i if m.startswith("common")),
                         ["common", "common.mapping", "common.topics"])
        namen = {k.attr for k in ast.walk(b) if isinstance(k, ast.Attribute)} | \
                {k.id for k in ast.walk(b) if isinstance(k, ast.Name)}
        self.assertFalse(namen & {"threading", "Thread", "_bridge", "bridge", "vermittler", "after"}, namen)
        aufrufe = {k.func.attr for k in ast.walk(b) if isinstance(k, ast.Call) and isinstance(k.func, ast.Attribute)
                   and isinstance(k.func.value, ast.Name) and k.func.value.id == "mapping"}
        self.assertEqual(aufrufe, {"hinweise"})                                   # nur lesende Prüfung H1

    def test_keine_konfigurationsuebernahme_in_der_oberflaeche(self):
        for datei in sorted(p.name for p in GUI.glob("*.py")):
            with self.subTest(datei=datei):
                b = baum(datei)
                namen = {k.attr for k in ast.walk(b) if isinstance(k, ast.Attribute)} | \
                        {k.id for k in ast.walk(b) if isinstance(k, ast.Name)}
                self.assertFalse(namen & {"konfiguration_uebernehmen", "uebernehmen", "speichern",
                                          "konfiguration_anbinden"}, namen)

    def test_einstieg_wie_konsole(self):
        text = (GUI / "__main__.py").read_text(encoding="utf-8")
        self.assertIn('if __name__ == "__main__":\n    sys.exit(main())', text)
        i = importe(baum("__main__.py"))                                         # Wiederverwendung, kein Nachbau
        for name in ("parser", "teamordner", "_signale_setzen", "_konsole_einrichten"):
            self.assertIn(f"..__main__.{name}", i)


if __name__ == "__main__":
    unittest.main()

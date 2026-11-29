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
        # AP7.5d: einzige Ausnahme – die Pfadfunktion aus bridge.einstellungen (enthält «aktive_konfig» nur im
        # Funktionsnamen); damit bestimmt das Fenster den Pfad der aktiven Datei genau wie der Lebenszyklus.
        ausnahmen = {"fenster.py": {"..einstellungen.pfad_aktive_konfig"}}
        for datei in ("__init__.py", "status.py", "fenster.py", "__main__.py", "zuordnungen.py", "uebernahme.py",
                      "monitor.py", "diagnoseansicht.py"):
            with self.subTest(datei=datei):
                i = importe(baum(datei))
                self.assertFalse([m for m in i if any(v in m for v in verboten)
                                  and m not in ausnahmen.get(datei, set())], i)
        self.assertEqual(sorted(m for m in importe(baum("fenster.py")) if "einstellungen" in m),
                         ["..einstellungen", "..einstellungen.pfad_aktive_konfig"])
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
        self.assertEqual(getattr_zugriffe, {"vermittler", "ordner"})               # AP7.5d: ordner für den Pfad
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
        # AP7.5d (E1): konfiguration_uebernehmen ausschliesslich in uebernahme.py; sonst unverändert verboten.
        erlaubt = {"uebernahme.py": {"konfiguration_uebernehmen"}}
        dateien = sorted(p.name for p in GUI.glob("*.py"))
        self.assertIn("uebernahme.py", dateien)
        for datei in dateien:
            with self.subTest(datei=datei):
                b = baum(datei)
                namen = {k.attr for k in ast.walk(b) if isinstance(k, ast.Attribute)} | \
                        {k.id for k in ast.walk(b) if isinstance(k, ast.Name)}
                self.assertFalse(namen & ({"konfiguration_uebernehmen", "uebernehmen", "speichern",
                                           "konfiguration_anbinden"} - erlaubt.get(datei, set())), namen)

    def test_uebernahme_nur_ueber_den_vermittler(self):
        """AP7.5d: genau ein Aufruf vermittler.konfiguration_uebernehmen(pfad); keine weitere Kern-Schnittstelle."""
        b = baum("uebernahme.py")
        zugriffe = [k for k in ast.walk(b) if isinstance(k, ast.Attribute) and k.attr == "konfiguration_uebernehmen"]
        self.assertEqual(len(zugriffe), 1)
        aufrufe = [k for k in ast.walk(b) if isinstance(k, ast.Call) and k.func is zugriffe[0]]
        self.assertEqual(len(aufrufe), 1)                                           # nur als Aufruf
        self.assertEqual(ast.unparse(aufrufe[0]), "vermittler.konfiguration_uebernehmen(pfad)")
        zuweisungen = [ast.unparse(k.value) for k in ast.walk(b) if isinstance(k, ast.Assign)
                       and any(isinstance(z, ast.Name) and z.id == "vermittler" for z in k.targets)]
        self.assertEqual(zuweisungen, ["self._vermittler_geben()"])                  # der Vermittler der Bridge
        vermittler = {k.func.attr for k in ast.walk(b) if isinstance(k, ast.Call) and isinstance(k.func, ast.Attribute)
                      and isinstance(k.func.value, ast.Name) and k.func.value.id == "vermittler"}
        self.assertEqual(vermittler, {"konfiguration_uebernehmen"})
        namen = {k.attr for k in ast.walk(b) if isinstance(k, ast.Attribute)} | \
                {k.id for k in ast.walk(b) if isinstance(k, ast.Name)}
        self.assertFalse(namen & {"threading", "Thread", "_bridge", "bridge", "add_done_callback", "wechsel_abwarten",
                                  "abbild", "aktive_konfiguration", "stoppen", "engine", "sendewerk"}, namen)
        self.assertEqual(sorted(m for m in importe(b) if not m.startswith("tkinter")),
                         ["..vermittler", "..vermittler.TEXT_INKONSISTENT", "dataclasses", "dataclasses.dataclass",
                          "os", "pathlib", "pathlib.Path"])
        # Kein blockierendes Warten: result() und exception() nur mit timeout=0 (nach done())
        for k in ast.walk(b):
            if isinstance(k, ast.Call) and isinstance(k.func, ast.Attribute) and k.func.attr in ("result", "exception"):
                self.assertEqual([ast.unparse(kw) for kw in k.keywords], ["timeout=0"], ast.unparse(k))

    def test_monitor_und_diagnose_nur_lesend_ohne_threads(self):
        """AP7.5e: nur Aufbereitung und Anzeige des übergebenen DiagnoseAbbild; kein Kernzugriff, keine Threads."""
        erwartet = {
            "monitor.py": ["..diagnose", "..diagnose.AUSGEHEND", "..diagnose.ECHO", "..diagnose.EINGEHEND",
                           "..diagnose.EMPFANGEN", "..diagnose.GESENDET", "..diagnose.IGNORIERT",
                           "..diagnose.SENDEFEHLER", "..vermittler", "..vermittler.STAND_INKONSISTENT", "common",
                           "common.mapping", "dataclasses", "dataclasses.dataclass"],
            "diagnoseansicht.py": [".", "..diagnose", "..diagnose.FEHLER", "..status", ".monitor",
                                   ".monitor.abgleichen"],
        }
        for datei, importliste in erwartet.items():
            with self.subTest(datei=datei):
                b = baum(datei)
                self.assertEqual(sorted(m for m in importe(b) if not m.startswith("tkinter")), importliste)
                namen = {k.attr for k in ast.walk(b) if isinstance(k, ast.Attribute)} | \
                        {k.id for k in ast.walk(b) if isinstance(k, ast.Name)}
                self.assertFalse(namen & {"threading", "Thread", "_bridge", "bridge", "vermittler", "_vermittler",
                                          "knx_kanal", "mqtt_kanal", "_engine", "_sendewerk"}, namen)
                methodenaufrufe = {k.func.attr for k in ast.walk(b) if isinstance(k, ast.Call)
                                   and isinstance(k.func, ast.Attribute)}
                self.assertFalse(methodenaufrufe & {"abbild", "aktive_konfiguration", "konfiguration_uebernehmen",
                                                    "add_done_callback", "after", "eintragen", "knx_ereignis",
                                                    "komponente", "verbindung", "mqtt_zustand", "meldung",
                                                    "fortschreiben", "abschliessen"},
                                 methodenaufrufe)                                     # kein Abruf, kein Schreiben
        aufrufe = {k.func.attr for k in ast.walk(baum("monitor.py")) if isinstance(k, ast.Call)
                   and isinstance(k.func, ast.Attribute) and isinstance(k.func.value, ast.Name)
                   and k.func.value.id == "mapping"}
        self.assertEqual(aufrufe, {"pruefe_gruppenadresse"})                        # nur lesende Prüfung

    def test_fenster_ein_abbild_je_takt_fuer_alle_ansichten(self):
        b = baum("fenster.py")
        abbild = [k for k in ast.walk(b) if isinstance(k, ast.Call) and getattr(k.func, "attr", None) == "abbild"]
        self.assertEqual(len(abbild), 1)                                             # ein Abruf im Takt
        f = next(k for k in ast.walk(b) if isinstance(k, ast.FunctionDef) and k.name == "_status_setzen")
        aufrufe = sorted(ast.unparse(k.func) for k in ast.walk(f) if isinstance(k, ast.Call)
                         and getattr(k.func, "attr", None) == "aktualisieren")
        self.assertEqual(aufrufe, ["self.diagnose.aktualisieren", "self.monitor.aktualisieren",
                                   "self.zuordnungen.aktualisieren"])

    def test_fenster_ruft_die_uebernahme_nicht_selbst_auf(self):
        b = baum("fenster.py")
        namen = {k.attr for k in ast.walk(b) if isinstance(k, ast.Attribute)}
        self.assertNotIn("konfiguration_uebernehmen", namen)
        self.assertIn("anhalten", namen)                                             # beim Beenden aufgerufen

    def test_einstieg_wie_konsole(self):
        text = (GUI / "__main__.py").read_text(encoding="utf-8")
        self.assertIn('if __name__ == "__main__":\n    sys.exit(main())', text)
        i = importe(baum("__main__.py"))                                         # Wiederverwendung, kein Nachbau
        for name in ("parser", "teamordner", "_signale_setzen", "_konsole_einrichten"):
            self.assertIn(f"..__main__.{name}", i)


if __name__ == "__main__":
    unittest.main()

"""
Führt die Simulationslogik des Originals isoliert aus, ohne die Originaldatei zu verändern
oder als Programm zu starten (kein Broker, kein Thread, keine Endlosschleife).

Aus original/hallenbad_mit_filterfehler_Teams.py werden per AST übernommen:
- die Startwerte auf Modulebene (Konstanten)
- der Rumpf der Schleife in simulate() ohne publish() und time.sleep(5)  → schritt()
- publish() und on_message()
und in einem eigenen Namensraum ausgeführt. Zufall und Uhrzeit werden von aussen vorgegeben.
"""

import ast
import math
from types import SimpleNamespace

import _pfad

ZUSTAND = ("temp_aussen", "wind", "regen", "temp_wasser", "temp_luft", "co2", "feuchte", "ph", "chlor",
           "pumpe", "filterstatus", "steuerung_pumpe", "stoerung_aktiv", "betriebsstunden",
           "strom", "waerme", "pv", "ventilator", "heizung", "alarm")


def _baum():
    return ast.parse(_pfad.original_lesen())


def startwerte():
    """Konstante Zuweisungen auf Modulebene des Originals (z. B. temp_wasser = 28.0, BROKER = …)."""
    werte = {}
    for knoten in _baum().body:
        if (isinstance(knoten, ast.Assign) and len(knoten.targets) == 1
                and isinstance(knoten.targets[0], ast.Name) and isinstance(knoten.value, ast.Constant)):
            werte[knoten.targets[0].id] = knoten.value.value
    return werte


class OriginalSimulation:
    def __init__(self, zufall, jetzt, praefix="P", team_nr="3"):
        baum = _baum()
        funktionen = {n.name: n for n in baum.body if isinstance(n, ast.FunctionDef)}
        simulate = funktionen["simulate"]
        globale = [s for s in simulate.body if isinstance(s, ast.Global)]
        schleife = next(s for s in simulate.body if isinstance(s, ast.While))

        def weglassen(s):
            if isinstance(s, ast.Expr) and isinstance(s.value, ast.Call):
                f = s.value.func
                return getattr(f, "id", None) == "publish" or getattr(f, "attr", None) == "sleep"
            return False
        self.weggelassen = [ast.unparse(s) for s in schleife.body if weglassen(s)]
        rumpf = [s for s in schleife.body if not weglassen(s)]

        schritt = ast.FunctionDef(
            name="schritt", args=ast.arguments(posonlyargs=[], args=[], kwonlyargs=[], kw_defaults=[], defaults=[]),
            body=globale + rumpf, decorator_list=[], returns=None, type_params=[])
        modul = ast.Module(body=[schritt, funktionen["publish"], funktionen["on_message"]], type_ignores=[])
        ast.fix_missing_locations(modul)

        self.gesendet = []
        client = SimpleNamespace(publish=lambda topic, payload: self.gesendet.append((topic, payload)))
        self.ns = dict(startwerte())
        self.ns.update(random=zufall, math=math, client=client, PREFIX=praefix, team_nr=team_nr,
                       datetime=SimpleNamespace(datetime=SimpleNamespace(now=jetzt)))
        exec(compile(modul, str(_pfad.ORIGINAL_SIMULATOR), "exec"), self.ns)

    def schritt(self):
        self.ns["schritt"]()

    def publish(self):
        self.gesendet.clear()
        self.ns["publish"]()
        return list(self.gesendet)

    def steuerung(self, topic, payload):
        nachricht = SimpleNamespace(topic=topic, payload=payload.encode("utf-8"))
        self.ns["on_message"](None, None, nachricht)

    def zustand(self):
        return {n: self.ns[n] for n in ZUSTAND}

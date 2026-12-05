"""
AP7.6b: Testprofil der Original-Funktionen (config/test/testprofil_original_bridge.json) und Beispiel-bridge.json.

Offline, ohne KNX, MQTT oder Netz. Referenzen werden ausschliesslich gelesen:
- Original-Bridge original/knx_mqtt_bridge_etsprojekt_licht_dimmer_jalousie_rollladen.py per AST (wie
  tests/simulator/_original.py): GA-Konstanten, Topic-Konstanten, DPT-Tabelle (xknx.group_address_dpt.set),
  in mqtt_on_message ausgewertete Topics und Befehlswörter, veröffentlichte Status-Topics.
- ETS-Testprojekt config/test/KNX Virtual Schalter.knxproj (ZIP, nur im Speicher gelesen): Gruppenadressen und DPT.

Die Paarung «Topic-Konstante ↔ GA-Konstante» der Original-Bridge steht unten ausdrücklich (PAARUNG); der Test prüft,
dass sie jede GA- und jede Topic-Konstante des Originals genau einmal verwendet. Die Richtung folgt daraus
(nur …/set: mqtt_zu_knx, nur …/status: knx_zu_mqtt, beides: bidirektional).
"""

import ast
import hashlib
import io
import json
import re
import tempfile
import unittest
import zipfile
from pathlib import Path

import _pfad
from bridge.aktive_konfig import AktiveKonfiguration
from bridge.engine import EngineTabelle, MappingEngine
from common import dpt, mapping, topics
from common import import_export as ie
from common import konfiguration as konf

ORIGINAL = _pfad.PROJEKT / "original" / "knx_mqtt_bridge_etsprojekt_licht_dimmer_jalousie_rollladen.py"
ETS = _pfad.PROJEKT / "config" / "test" / "KNX Virtual Schalter.knxproj"
ETS_SHA256 = "f24b546c909027acc7635f65664ad669591d2ca2b562be7e075c159930c1b4b2"   # config/test/LIESMICH.md
PROFIL = _pfad.PROJEKT / "config" / "test" / "testprofil_original_bridge.json"
BEISPIEL = _pfad.PROJEKT / "config" / "test" / "beispiel_bridge.json"
TEAM = 3

# (Topic-Konstante …/set oder None, Topic-Konstante …/status oder None, GA-Konstante) – Struktur der Original-Bridge
PAARUNG = (
    ("TOPIC_BUERO_SET", None, "GA_BUERO_SET"),
    (None, "TOPIC_BUERO_STATUS", "GA_BUERO_STATUS"),
    ("TOPIC_FLUR_SET", None, "GA_FLUR_SET"),
    (None, "TOPIC_FLUR_STATUS", "GA_FLUR_STATUS"),
    ("TOPIC_HAUPTSCHALTER_SET", None, "GA_HAUPTSCHALTER"),
    ("TOPIC_DIMMEN_ONOFF_SET", None, "GA_DIMMEN_ONOFF"),
    (None, "TOPIC_DIMMEN_FEEDBACK_STATUS", "GA_DIMMEN_FEEDBACK"),
    ("TOPIC_DIMMEN_CONTROL_SET", None, "GA_DIMMEN_CONTROL"),
    ("TOPIC_ROLLLADEN_MOVE_SET", None, "GA_ROLLLADEN_MOVE"),
    ("TOPIC_ROLLLADEN_STEP_SET", None, "GA_ROLLLADEN_STEP"),
    (None, "TOPIC_ROLLLADEN_POSITION_STATUS", "GA_ROLLLADEN_FEEDBACK"),
    ("TOPIC_JALOUSIE_MOVE_SET", None, "GA_JALOUSIE_MOVE"),
    ("TOPIC_JALOUSIE_STEP_SET", None, "GA_JALOUSIE_STEP"),
    (None, "TOPIC_JALOUSIE_POSITION_STATUS", "GA_JALOUSIE_FEEDBACK"),
    ("TOPIC_JALOUSIE_ANGLE_SET", "TOPIC_JALOUSIE_ANGLE_STATUS", "GA_JALOUSIE_ANGLE"),
)

# E16 für DPT 1.007 wie die Original-Bridge (xknx Cover: STEP_UP = set_short_up, STEP_DOWN = set_short_down,
# STOP über die Schritt-GA mit demselben Bit wie STEP_DOWN, P11; Nachweis gegen xknx in tests/grundlagen/test_dpt.py)
UEBERSETZUNG_1_007 = {"STEP_UP": "DECREASE", "STEP_DOWN": "INCREASE", "STOP": "INCREASE"}

ETS_DPT = {"DPST-1-1": "1.001", "DPST-1-7": "1.007", "DPST-1-8": "1.008", "DPST-3-7": "3.007",
           "DPST-5-1": "5.001", "DPST-5-3": "5.003"}


# ------------------------------------------------------------------
# Referenzen (nur lesen)
# ------------------------------------------------------------------

def _baum():
    return ast.parse(ORIGINAL.read_text(encoding="utf-8"))


def _text(knoten, werte):
    """Konstante oder f-String aus Konstanten und bekannten Namen (z. B. MQTT_BASE) auswerten."""
    if isinstance(knoten, ast.Constant) and isinstance(knoten.value, str):
        return knoten.value
    if isinstance(knoten, ast.JoinedStr):
        teile = []
        for t in knoten.values:
            if isinstance(t, ast.Constant):
                teile.append(t.value)
            elif isinstance(t, ast.FormattedValue) and isinstance(t.value, ast.Name):
                teile.append(werte[t.value.id])
            else:
                raise AssertionError(f"Unerwarteter f-String-Teil: {ast.unparse(t)}")
        return "".join(teile)
    raise AssertionError(f"Unerwarteter Ausdruck: {ast.unparse(knoten)}")


def original_referenz():
    """Konstanten, DPT-Tabelle, Abo-/Status-Topics und Befehlswörter der Original-Bridge (per AST)."""
    baum = _baum()
    konst = {}
    for k in baum.body:
        if isinstance(k, ast.Assign) and len(k.targets) == 1 and isinstance(k.targets[0], ast.Name):
            name = k.targets[0].id
            textwert = isinstance(k.value, ast.JoinedStr) or (isinstance(k.value, ast.Constant)
                                                              and isinstance(k.value.value, str))
            if textwert and (name == "MQTT_BASE" or name.startswith(("GA_", "TOPIC_"))):   # nicht GA_NAMES (dict)
                konst[name] = _text(k.value, konst)
    dpt_tabelle = None
    for k in ast.walk(baum):
        if (isinstance(k, ast.Call) and isinstance(k.func, ast.Attribute) and k.func.attr == "set"
                and isinstance(k.func.value, ast.Attribute) and k.func.value.attr == "group_address_dpt"):
            dpt_tabelle = {konst[s.id]: wert.value for s, wert in zip(k.args[0].keys, k.args[0].values)}
    funktionen = {f.name: f for f in ast.walk(baum) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))}
    on_message = funktionen["mqtt_on_message"]
    in_on_message = {n.id for n in ast.walk(on_message) if isinstance(n, ast.Name) and n.id.startswith("TOPIC_")}
    veroeffentlicht = set()
    for name, f in funktionen.items():
        if name == "mqtt_on_message":
            continue
        for k in ast.walk(f):
            if isinstance(k, ast.Call) and isinstance(k.func, ast.Attribute) and k.func.attr == "publish":
                veroeffentlicht |= {n.id for n in ast.walk(k) if isinstance(n, ast.Name) and n.id.startswith("TOPIC_")}
                veroeffentlicht |= {n.id for n in ast.walk(f) if isinstance(n, ast.Name)
                                    and n.id.startswith("TOPIC_") and n.id.endswith("_STATUS")}
    woerter = set()
    for k in ast.walk(on_message):
        if isinstance(k, ast.Constant) and isinstance(k.value, str) and re.fullmatch(r"[A-Z_]+", k.value):
            woerter.add(k.value)
    return konst, dpt_tabelle, in_on_message, veroeffentlicht, woerter


def ets_referenz():
    """GA → DPT aus dem ETS-Projekt (ZIP im Speicher; die Datei wird nur gelesen)."""
    daten = ETS.read_bytes()
    with zipfile.ZipFile(io.BytesIO(daten)) as z:
        texte = [z.read(n).decode("utf-8", "replace") for n in z.namelist() if re.search(r"P-[^/]+/0\.xml$", n)]
    gas = {}
    for text in texte:
        for adresse, typ in re.findall(r'<GroupAddress [^>]*Address="(\d+)"[^>]*DatapointType="([^"]+)"', text):
            a = int(adresse)
            gas[f"{a >> 11}/{(a >> 8) & 7}/{a & 255}"] = ETS_DPT.get(typ, typ)
    return hashlib.sha256(daten).hexdigest(), gas


def rel_topic(absolut, basis):
    praefix = basis + "/"
    assert absolut.startswith(praefix), absolut
    rest = absolut[len(praefix):]
    for endung in ("/set", "/status"):
        if rest.endswith(endung):
            return rest[: -len(endung)]
    raise AssertionError(f"Topic ohne /set oder /status: {absolut}")


def erwartete_zuordnungen():
    """Aus PAARUNG und Original abgeleitete Soll-Zuordnungen: (topic, ga, dpt, richtung, uebersetzung, aktiv)."""
    konst, dpt_tabelle, _, _, _ = original_referenz()
    _, ets = ets_referenz()
    basis = konst["MQTT_BASE"]
    soll = []
    for setz, status, ga_name in PAARUNG:
        rels = {rel_topic(konst[t], basis) for t in (setz, status) if t}
        assert len(rels) == 1, rels
        richtung = "bidirektional" if setz and status else ("mqtt_zu_knx" if setz else "knx_zu_mqtt")
        ga = konst[ga_name]
        d = dpt_tabelle[ga]
        uebersetzung = UEBERSETZUNG_1_007 if d == "1.007" else None
        soll.append((rels.pop(), ga, d, richtung, uebersetzung, ga in ets))      # aktiv nur, wenn GA im ETS-Projekt
    return soll


def profil_daten():
    return json.loads(PROFIL.read_text(encoding="utf-8"))


def profil():
    return ie.importiere(profil_daten(), erwartetes_team=TEAM)


def ist(konfig):
    return [(z.topic, z.gruppenadresse, z.dpt, z.richtung, z.uebersetzung, z.aktiv) for z in konfig.zuordnungen]


# ------------------------------------------------------------------
# Tests
# ------------------------------------------------------------------

class TestReferenz(unittest.TestCase):
    """Die Referenzen selbst: Original und ETS-Projekt passen zur PAARUNG; ETS-Projekt unverändert."""

    def test_ets_projekt_unveraendert(self):
        sha, _ = ets_referenz()
        self.assertEqual(sha, ETS_SHA256)

    def test_paarung_verwendet_jede_konstante_des_originals_genau_einmal(self):
        konst, _, _, _, _ = original_referenz()
        ga_namen = [g for _, _, g in PAARUNG]
        topic_namen = [t for s, st, _ in PAARUNG for t in (s, st) if t]
        self.assertEqual(sorted(ga_namen), sorted(n for n in konst if n.startswith("GA_")))
        self.assertEqual(sorted(topic_namen), sorted(n for n in konst if n.startswith("TOPIC_")))
        self.assertEqual(len(set(ga_namen)), 15)
        self.assertEqual(len(set(topic_namen)), 16)

    def test_richtungen_wie_im_original(self):
        """…/set-Topics wertet mqtt_on_message aus; …/status-Topics werden ausserhalb veröffentlicht."""
        _, _, in_on_message, veroeffentlicht, _ = original_referenz()
        for setz, status, _ in PAARUNG:
            if setz:
                self.assertIn(setz, in_on_message)
            if status:
                self.assertIn(status, veroeffentlicht)
                self.assertNotIn(status, in_on_message)

    def test_dpt_tabelle_des_originals_vollstaendig(self):
        konst, dpt_tabelle, _, _, _ = original_referenz()
        self.assertEqual(set(dpt_tabelle), {konst[g] for _, _, g in PAARUNG})
        self.assertTrue(set(dpt_tabelle.values()) <= set(dpt.UNTERSTUETZTE_DPT))

    def test_ets_projekt_wie_original_ohne_0_0_15(self):
        konst, dpt_tabelle, _, _, _ = original_referenz()
        _, ets = ets_referenz()
        self.assertEqual(sorted(ets), sorted(f"0/0/{n}" for n in range(1, 15)))
        for ga, d in ets.items():
            self.assertEqual(d, dpt_tabelle[ga], ga)
        self.assertEqual(konst["GA_JALOUSIE_ANGLE"], "0/0/15")
        self.assertNotIn("0/0/15", ets)                                           # F7

    def test_befehlswoerter_des_originals_sind_gueltig(self):
        """Wörter in mqtt_on_message: ON/OFF (1.001), UP/DOWN (1.008, 3.007), STOP (3.007), STEP_* (1.007, E16)."""
        _, _, _, _, woerter = original_referenz()
        self.assertTrue({"ON", "OFF", "UP", "DOWN", "STOP", "STEP_UP", "STEP_DOWN"} <= woerter)
        for d, w in (("1.001", "ON"), ("1.001", "OFF"), ("1.008", "UP"), ("1.008", "DOWN"),
                     ("3.007", "UP"), ("3.007", "DOWN"), ("3.007", "STOP"), ("3.007", "UP:4")):
            self.assertTrue(dpt.ist_gueltig(d, w), (d, w))
        self.assertEqual(set(UEBERSETZUNG_1_007), {"STEP_UP", "STEP_DOWN", "STOP"})


class TestProfilGegenReferenz(unittest.TestCase):
    def test_zuordnungen_wie_original(self):
        """GA, Topic, DPT, Richtung, Übersetzung und Aktivierung je Zuordnung, in der Reihenfolge des Originals."""
        self.assertEqual(ist(profil()), erwartete_zuordnungen())

    def test_kopf(self):
        d = profil_daten()
        self.assertEqual((d["format"], d["format_version"], d["art"], d["team"]),
                         (ie.FORMAT, ie.FORMAT_VERSION, "team", TEAM))
        self.assertIn("Testmaterial", d["name"])
        self.assertNotIn("herkunft", d)

    def test_genau_eine_inaktive_zuordnung_0_0_15(self):
        inaktiv = [z for z in profil().zuordnungen if not z.aktiv]
        self.assertEqual([(z.gruppenadresse, z.dpt, z.richtung) for z in inaktiv], [("0/0/15", "5.003", "bidirektional")])

    def test_f3_paare_buero_und_flur(self):
        nach_topic = {}
        for z in profil().aktive():
            nach_topic.setdefault(z.topic, []).append(z)
        for topic, schalt, status in (("Beleuchtung/Erdgeschoss/Buero/EIN_AUS", "0/0/1", "0/0/2"),
                                      ("Beleuchtung/Erdgeschoss/Flur/EIN_AUS", "0/0/3", "0/0/4")):
            self.assertEqual(sorted((z.richtung, z.gruppenadresse) for z in nach_topic[topic]),
                             [("knx_zu_mqtt", status), ("mqtt_zu_knx", schalt)])
        self.assertEqual([t for t, zs in nach_topic.items() if len(zs) > 1],
                         ["Beleuchtung/Erdgeschoss/Buero/EIN_AUS", "Beleuchtung/Erdgeschoss/Flur/EIN_AUS"])


class TestValidierung(unittest.TestCase):
    def test_import_mit_teampruefung(self):
        self.assertEqual(len(profil().zuordnungen), 15)
        with self.assertRaises(mapping.ValidierungsFehler):
            ie.importiere(profil_daten(), erwartetes_team=4)

    def test_vollstaendige_validierung_ohne_fehler(self):
        self.assertEqual(mapping.pruefe_konfiguration(profil()), [])

    def test_keine_hinweise_h1(self):
        """Die F3-Paare Büro/Flur haben beidseitig keine Übersetzung: kein Hinweis H1."""
        self.assertEqual(mapping.hinweise(profil()), [])

    def test_e16_uebersetzungen(self):
        for z in profil().zuordnungen:
            if z.uebersetzung is None:
                continue
            self.assertEqual((z.dpt, z.richtung, z.uebersetzung), ("1.007", "mqtt_zu_knx", UEBERSETZUNG_1_007))
            self.assertEqual(dpt.pruefe_uebersetzung(z.dpt, z.uebersetzung, eindeutig=False), [])
            self.assertNotEqual(dpt.pruefe_uebersetzung(z.dpt, z.uebersetzung, eindeutig=True), [])   # E16: mehrdeutig
            self.assertEqual(dpt.uebersetze_mqtt_zu_knx(z.dpt, "STOP", z.uebersetzung),
                             dpt.uebersetze_mqtt_zu_knx(z.dpt, "STEP_DOWN", z.uebersetzung))           # P11

    def test_inaktive_zuordnung_nicht_in_der_engine(self):
        tabelle = EngineTabelle.aus_konfiguration(profil())
        self.assertEqual(tabelle.sendende_topics, frozenset(
            z.topic for z in profil().aktive() if z.richtung == "mqtt_zu_knx"))
        self.assertNotIn("Beschattung/Jalousie/LAMELLEN_WINKEL", tabelle.sendende_topics)
        self.assertEqual(tabelle.meldende("0/0/15"), ())
        self.assertEqual(len(tabelle.sendende_topics), 9)
        self.assertEqual({e.ga for ga in ("0/0/2", "0/0/4", "0/0/7", "0/0/11", "0/0/14")
                          for e in tabelle.meldende(ga)}, {"0/0/2", "0/0/4", "0/0/7", "0/0/11", "0/0/14"})

    def test_uebernahmepruefung_der_bridge(self):
        """Wie die Bridge (E15) in einem temporären Ordner: Übernahme ok, ohne Fehler und ohne Hinweise."""
        with tempfile.TemporaryDirectory(prefix="ap76b_") as tmp:
            engine = MappingEngine(EngineTabelle.aus_konfiguration(mapping.MappingKonfiguration(name="leer", team=TEAM)))
            ak = AktiveKonfiguration(Path(tmp) / "aktive_konfiguration.json", TEAM, engine)
            ergebnis = ak.uebernehmen(PROFIL)
            self.assertTrue(ergebnis.ok, ergebnis.fehler)
            self.assertEqual((ergebnis.fehler, ergebnis.hinweise, ergebnis.anzahl), ((), (), 15))
            self.assertEqual(engine.tabelle.sendende_topics, EngineTabelle.aus_konfiguration(profil()).sendende_topics)
            andere = AktiveKonfiguration(Path(tmp) / "andere.json", 4, MappingEngine(EngineTabelle.aus_konfiguration(
                mapping.MappingKonfiguration(name="leer", team=4))))
            self.assertFalse(andere.uebernehmen(PROFIL).ok)                         # falsches Team

    def test_beispiel_bridge_json(self):
        k = konf.lade_bridge_konfiguration(BEISPIEL)
        self.assertEqual((k.team, k.basis, k.broker, k.knx_host, k.startabfrage), (TEAM, "B-TGA-23-T-a",
                                                                                  "127.0.0.1", "127.0.0.1", False))
        self.assertEqual(k.team, profil().team)
        self.assertEqual(k.basis, original_referenz()[0]["MQTT_BASE"])
        for wert in (k.broker, k.knx_host):
            self.assertTrue(re.fullmatch(r"127\.\d+\.\d+\.\d+", wert))               # nur lokal, Testmaterial
        roh = json.loads(BEISPIEL.read_text(encoding="utf-8"))
        self.assertFalse({"benutzer", "passwort", "user", "password", "tls"} & {f.lower() for f in roh})

    def test_topics_der_bridge_mit_teamsegment(self):
        """E2: Original ohne Teamsegment (B-TGA-23-T-a/…), Bridge mit Team 3 (B-TGA-23-T-a/team3/…)."""
        k = konf.lade_bridge_konfiguration(BEISPIEL)
        self.assertEqual(topics.set_topic(TEAM, "Beleuchtung/Erdgeschoss/Buero/EIN_AUS", k.basis),
                         "B-TGA-23-T-a/team3/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/set")


if __name__ == "__main__":
    unittest.main()

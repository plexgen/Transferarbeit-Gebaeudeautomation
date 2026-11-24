import json
import tempfile
import unittest
from pathlib import Path

import _pfad
from common import import_export as ie
from common.konfiguration import KonfigurationsFehler
from common.mapping import MappingKonfiguration, ValidierungsFehler, Zuordnung


def beispiel(team=3):
    return MappingKonfiguration(name="Beispiel", team=team, zuordnungen=[
        Zuordnung("Licht Küche", "Licht/Kueche", "1/0/1", "1.001", "bidirektional", {"EIN": "ON", "AUS": "OFF"}),
        Zuordnung("Rollo", "Beschattung/Rollo", "2/0/1", "5.001", "mqtt_zu_knx", None, False),
    ])


class TestImportExport(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap3_ie_")
        self.ordner = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_rundlauf_team(self):
        daten = ie.exportiere(beispiel())
        self.assertEqual(daten["format"], ie.FORMAT)
        self.assertEqual(daten["art"], "team")
        self.assertEqual(ie.importiere(json.loads(json.dumps(daten))).als_dict(), beispiel().als_dict())

    def test_rundlauf_vorlage(self):
        daten = ie.exportiere(beispiel(team=None))
        self.assertEqual((daten["art"], daten["team"]), ("vorlage", None))
        self.assertTrue(ie.importiere(daten).ist_vorlage)

    def test_kopf_fehler(self):
        gut = ie.exportiere(beispiel())
        faelle = [({"format": "anders"}, "Unbekanntes Format"), ({"format_version": 2}, "Formatversion"),
                  ({"extra": 1}, "Unbekanntes Feld"), ({"art": "x"}, "«art»"),
                  ({"art": "vorlage"}, "keine Teamnummer"), ({"team": None}, "braucht eine Teamnummer")]
        for aenderung, teil in faelle:
            with self.subTest(aenderung=aenderung), self.assertRaises(ValidierungsFehler) as cm:
                ie.importiere(dict(gut, **aenderung))
            self.assertIn(teil, " ".join(cm.exception.fehler))
        with self.assertRaises(ValidierungsFehler):
            ie.importiere([1, 2])

    def test_ungueltige_zuordnung_wird_nicht_uebernommen(self):
        daten = ie.exportiere(beispiel())
        daten["zuordnungen"][1]["gruppenadresse"] = "40/0/0"
        daten["zuordnungen"][1]["dpt"] = "9.001"
        with self.assertRaises(ValidierungsFehler) as cm:
            ie.importiere(daten)
        self.assertEqual(len(cm.exception.fehler), 2)

    def test_bridge_nur_eigenes_team(self):
        daten = ie.exportiere(beispiel(team=3))
        self.assertEqual(ie.importiere(daten, erwartetes_team=3).team, 3)
        with self.assertRaises(ValidierungsFehler) as cm:
            ie.importiere(daten, erwartetes_team=4)
        self.assertIn("gehört zu Team 3", cm.exception.fehler[0])
        with self.assertRaises(ValidierungsFehler):
            ie.importiere(ie.exportiere(beispiel(team=None)), erwartetes_team=3)

    def test_export_ungueltig_wird_abgelehnt(self):
        k = beispiel()
        k.zuordnungen[0].dpt = "9.001"
        pfad = self.ordner / "x.json"
        with self.assertRaises(ValidierungsFehler):
            ie.exportiere_datei(k, pfad)
        self.assertFalse(pfad.exists())

    def test_datei(self):
        pfad = self.ordner / "team3.json"
        ie.exportiere_datei(beispiel(), pfad)
        self.assertEqual(ie.importiere_datei(pfad, 3).als_dict(), beispiel().als_dict())
        self.assertIn("Küche", pfad.read_text(encoding="utf-8"))   # UTF-8, nicht \u-kodiert

    def test_datei_fehler(self):
        kaputt = self.ordner / "kaputt.json"
        kaputt.write_text("{ kein json", encoding="utf-8")
        with self.assertRaises(KonfigurationsFehler) as cm:
            ie.importiere_datei(kaputt)
        self.assertIn("kein gültiges JSON", str(cm.exception))
        with self.assertRaises(KonfigurationsFehler):
            ie.importiere_datei(self.ordner / "fehlt.json")


# ======================================================================
# AP7.1 C2: Nachweise A1, A3, A4, A6 für Import/Export (AP7.0c, 3.5, 3.6)
# ======================================================================

def altbestand(team=None, name="Altbestand"):
    """
    Repräsentative Konfiguration, die schon im Stand ece9700 gültig war: alle sechs DPT, alle Richtungen,
    Übersetzungen (auch mehrdeutig bei mqtt_zu_knx, E16), inaktive Zuordnungen (auch mit doppeltem Topic).
    """
    Z = Zuordnung
    return MappingKonfiguration(name=name, team=team, zuordnungen=[
        Z("Licht Büro", "Licht/Buero", "1/0/1", "1.001", "bidirektional", {"EIN": "ON", "AUS": "OFF"}),
        Z("Licht Flur", "Licht/Flur", "1/0/2", "1.001", "mqtt_zu_knx", {"EIN": "ON", "AN": "ON", "AUS": "OFF"}),
        Z("Licht Status", "Licht/Status", "1/1/1", "1.001", "knx_zu_mqtt"),
        Z("Storen fahren", "Storen/Sued/Fahren", "2/0/1", "1.008", "mqtt_zu_knx", {"HOCH": "UP", "RUNTER": "DOWN"}),
        Z("Storen Schritt", "Storen/Sued/Schritt", "2/0/2", "1.007", "mqtt_zu_knx",
          {"STEP_UP": "DECREASE", "STEP_DOWN": "INCREASE", "STOP": "INCREASE"}),
        Z("Dimmen relativ", "Licht/Dimmen", "3/0/1", "3.007", "mqtt_zu_knx"),
        Z("Dimmwert", "Licht/Dimmwert", "3/1/1", "5.001", "knx_zu_mqtt"),
        Z("Lamellen", "Storen/Sued/Winkel", "2/1/1", "5.003", "bidirektional"),
        Z("Licht alt", "Licht/Buero", "1/0/9", "1.001", "bidirektional", None, False),   # inaktiv, gleiches Topic
        Z("Reserve", "Reserve/Eins", "4/0/1", "5.001", "mqtt_zu_knx", None, False),
    ])


def gross(team=None, n=500):
    return MappingKonfiguration(name="Gross", team=team, zuordnungen=[
        Zuordnung(f"Licht {i}", f"Licht/Raum{i}", f"1/{i // 256}/{i % 256}", "1.001",
                  ("mqtt_zu_knx", "knx_zu_mqtt", "bidirektional")[i % 3]) for i in range(1, n + 1)])


def f3_konfig(team=None):
    from test_mapping import schalten, status
    return MappingKonfiguration(name="F3", team=team, zuordnungen=[
        schalten(uebersetzung={"EIN": "ON", "AUS": "OFF"}), status(uebersetzung={"EIN": "ON", "AUS": "OFF"}),
        Zuordnung("Flur", "Licht/Flur", "1/0/5", "1.001", "bidirektional")])


def ohne_zeitstempel(daten):
    return {k: v for k, v in daten.items() if k != "exportiert"}


class TestA1Altbestand(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from test_mapping import _p7_werte, alte_pruefung
        cls.alt_gueltig = staticmethod(lambda k: alte_pruefung(k, *_p7_werte()) == [])

    def test_altbestand_war_alt_gueltig(self):
        # Voraussetzung: Die Altbestand-Dateien waren im Stand ece9700 gültig (Referenzfunktion aus A1)
        for k in (altbestand(), altbestand(team=4), gross(), gross(team=2)):
            with self.subTest(team=k.team, anzahl=len(k.zuordnungen)):
                self.assertTrue(self.alt_gueltig(k))

    def test_import_und_rundlauf_inhaltsgleich(self):
        for k in (altbestand(), altbestand(team=4), gross(), gross(team=2)):
            with self.subTest(team=k.team, anzahl=len(k.zuordnungen)):
                daten = json.loads(json.dumps(ie.exportiere(k), ensure_ascii=False))
                importiert = ie.importiere(daten)
                self.assertEqual(importiert.als_dict(), k.als_dict())
                self.assertEqual(ohne_zeitstempel(ie.exportiere(importiert)), ohne_zeitstempel(daten))

    def test_dateien(self):
        with tempfile.TemporaryDirectory(prefix="ap7_a1_") as ordner:
            for k in (altbestand(), altbestand(team=4), gross(team=2)):
                pfad = Path(ordner) / f"{k.name}_{k.team}.json"
                ie.exportiere_datei(k, pfad)
                ie.pruefe_anzahl_zuordnungen(ie.lade_importdatei(pfad))
                self.assertEqual(ie.importiere_datei(pfad, k.team).als_dict(), k.als_dict())


class TestA3A4A6F3Paar(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap7_f3_")
        self.ordner = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_a3_rundlauf_vorlage_und_team(self):
        for team in (None, 6):
            with self.subTest(team=team):
                k = f3_konfig(team)
                daten = json.loads(json.dumps(ie.exportiere(k), ensure_ascii=False))
                self.assertEqual(ie.importiere(daten).als_dict(), k.als_dict())
                pfad = self.ordner / f"f3_{team}.json"
                ie.exportiere_datei(k, pfad)
                self.assertEqual(ie.importiere_datei(pfad, team).als_dict(), k.als_dict())

    def test_a4_import_lehnt_ungueltige_f3_faelle_ab(self):
        from test_mapping import A4_FAELLE
        for name, zuordnungen, teil in A4_FAELLE:
            with self.subTest(fall=name):
                daten = ie.exportiere(f3_konfig(3))
                daten["zuordnungen"] = [x.als_dict() for x in zuordnungen]
                with self.assertRaises(ValidierungsFehler) as cm:
                    ie.importiere(daten)
                self.assertIn(teil, " ".join(cm.exception.fehler))

    def test_a6_ungueltige_datei_ersetzt_nichts(self):
        from test_mapping import A4_FAELLE
        pfad = self.ordner / "aktiv.json"
        ie.exportiere_datei(f3_konfig(3), pfad)
        vorher = pfad.read_bytes()
        for name, zuordnungen, teil in A4_FAELLE:
            with self.subTest(fall=name):
                kaputt = MappingKonfiguration(name="F3", team=3, zuordnungen=list(zuordnungen))
                with self.assertRaises(ValidierungsFehler):
                    ie.exportiere_datei(kaputt, pfad)       # Export prüft vor dem Schreiben
                self.assertEqual(pfad.read_bytes(), vorher)
                datei = self.ordner / "ungueltig.json"
                datei.write_text(json.dumps(dict(ie.exportiere(f3_konfig(3)),
                                                 zuordnungen=[x.als_dict() for x in zuordnungen])), encoding="utf-8")
                with self.assertRaises(ValidierungsFehler):
                    ie.importiere_datei(datei, 3)
        self.assertEqual(ie.importiere_datei(pfad, 3).als_dict(), f3_konfig(3).als_dict())


if __name__ == "__main__":
    unittest.main()

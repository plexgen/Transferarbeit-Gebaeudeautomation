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


if __name__ == "__main__":
    unittest.main()

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _pfad
from common import import_export as ie
from common import konfiguration as konf
from common.konfiguration import KonfigurationsFehler
from common.mapping import MappingKonfiguration, Zuordnung


def team_mapping(team=3, name="Stand A"):
    return MappingKonfiguration(name=name, team=team, zuordnungen=[
        Zuordnung("Licht", "Licht/Kueche", "1/0/1", "1.001", "bidirektional")])


class Basis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap3_konf_")
        self.ordner = Path(self._tmp.name)
        self.pfad = self.ordner / "aktiv.json"

    def tearDown(self):
        self._tmp.cleanup()

    def tmp_reste(self):
        return [p.name for p in self.ordner.iterdir() if p.suffix == ".tmp"]


class TestAtomaresSpeichern(Basis):
    def test_schreiben_und_ueberschreiben(self):
        konf.speichere_json_atomar(self.pfad, {"a": 1, "text": "Störung"})
        konf.speichere_json_atomar(self.pfad, {"a": 2})
        self.assertEqual(konf.lade_json(self.pfad), {"a": 2})
        self.assertEqual(self.tmp_reste(), [])

    def test_fehler_beim_ersetzen(self):
        konf.speichere_json_atomar(self.pfad, {"stand": "alt"})
        with mock.patch("common.konfiguration.os.replace", side_effect=PermissionError("gesperrt")):
            with self.assertRaises(KonfigurationsFehler) as cm:
                konf.speichere_json_atomar(self.pfad, {"stand": "neu"})
        self.assertIn("Speichern fehlgeschlagen", str(cm.exception))
        self.assertEqual(konf.lade_json(self.pfad), {"stand": "alt"})
        self.assertEqual(self.tmp_reste(), [])

    def test_fehler_beim_schreiben(self):
        konf.speichere_json_atomar(self.pfad, {"stand": "alt"})
        with mock.patch("common.konfiguration.os.fsync", side_effect=OSError("Datenträger voll")):
            with self.assertRaises(KonfigurationsFehler):
                konf.speichere_json_atomar(self.pfad, {"stand": "neu"})
        self.assertEqual(konf.lade_json(self.pfad), {"stand": "alt"})
        self.assertEqual(self.tmp_reste(), [])

    def test_nicht_serialisierbar(self):
        konf.speichere_json_atomar(self.pfad, {"stand": "alt"})
        with self.assertRaises(KonfigurationsFehler):
            konf.speichere_json_atomar(self.pfad, {"x": object()})
        self.assertEqual(konf.lade_json(self.pfad), {"stand": "alt"})

    def test_programmabbruch_waehrend_des_speicherns(self):
        """Echter Prozessabbruch nach dem Schreiben der temporären Datei, vor os.replace."""
        konf.speichere_json_atomar(self.pfad, {"stand": "alt"})
        skript = (
            "import os, sys; sys.path.insert(0, sys.argv[1]);"
            "from common import konfiguration as k;"
            "k.os.replace = lambda *a: os._exit(3);"
            "k.speichere_json_atomar(sys.argv[2], {'stand': 'neu', 'gross': 'x' * 100000})"
        )
        rc = subprocess.run([sys.executable, "-B", "-c", skript, str(_pfad.SRC), str(self.pfad)]).returncode
        self.assertEqual(rc, 3)
        self.assertEqual(konf.lade_json(self.pfad), {"stand": "alt"})   # bisherige Datei unbeschädigt
        self.assertEqual(len(self.tmp_reste()), 1)                       # verwaiste temporäre Datei bleibt liegen

    def test_lade_fehler(self):
        with self.assertRaises(KonfigurationsFehler) as cm:
            konf.lade_json(self.ordner / "fehlt.json")
        self.assertIn("nicht gefunden", str(cm.exception))
        self.pfad.write_text('{"a": ', encoding="utf-8")
        with self.assertRaises(KonfigurationsFehler) as cm:
            konf.lade_json(self.pfad)
        self.assertIn("Zeile 1", str(cm.exception))
        self.pfad.write_bytes(b'{"a": "\xff"}')
        with self.assertRaises(KonfigurationsFehler) as cm:
            konf.lade_json(self.pfad)
        self.assertIn("UTF-8", str(cm.exception))


class TestNeustartfesteKonfiguration(Basis):
    """E15 mit der aktiven Mapping-Konfiguration einer Bridge (Team 3)."""

    def speicher(self, team=3):
        return ie.aktiver_speicher_fuer_bridge(self.pfad, team)

    def test_ohne_gespeicherte_konfiguration(self):
        s = self.speicher()
        e = s.starten()
        self.assertFalse(e["ok"])
        self.assertIn("Keine gespeicherte Konfiguration", e["fehler"])
        self.assertIsNone(s.aktiv)

    def test_uebernehmen_und_neustart(self):
        s = self.speicher()
        e = s.uebernehmen(ie.exportiere(team_mapping(name="Stand A")))
        self.assertTrue(e["ok"])
        self.assertEqual(s.aktiv.name, "Stand A")
        neu = self.speicher()           # Neustart
        self.assertTrue(neu.starten()["ok"])
        self.assertEqual(neu.aktiv.name, "Stand A")

    def test_ungueltige_konfiguration_aendert_nichts(self):
        s = self.speicher()
        s.uebernehmen(ie.exportiere(team_mapping(name="Stand A")))
        vorher = self.pfad.read_bytes()
        kaputt = ie.exportiere(team_mapping(name="Stand B"))
        kaputt["zuordnungen"][0]["gruppenadresse"] = "0/0/0"
        e = s.uebernehmen(kaputt)
        self.assertFalse(e["ok"])
        self.assertIn("bisherige bleibt aktiv", e["fehler"])
        self.assertEqual(s.aktiv.name, "Stand A")
        self.assertEqual(self.pfad.read_bytes(), vorher)

    def test_falsches_team_wird_abgelehnt(self):
        s = self.speicher(team=3)
        e = s.uebernehmen(ie.exportiere(team_mapping(team=4)))
        self.assertFalse(e["ok"])
        self.assertIn("Team 4", e["fehler"])
        self.assertFalse(self.pfad.exists())

    def test_speicherfehler_aktiviert_nicht(self):
        s = self.speicher()
        s.uebernehmen(ie.exportiere(team_mapping(name="Stand A")))
        with mock.patch("common.konfiguration.os.replace", side_effect=OSError("gesperrt")):
            e = s.uebernehmen(ie.exportiere(team_mapping(name="Stand B")))
        self.assertFalse(e["ok"])
        self.assertIn("bisherige Konfiguration bleibt aktiv", e["fehler"])
        self.assertEqual(s.aktiv.name, "Stand A")
        neu = self.speicher()
        neu.starten()
        self.assertEqual(neu.aktiv.name, "Stand A")   # letzte gültige Konfiguration wiederhergestellt

    def test_ungueltige_datei_beim_start(self):
        for inhalt in ('{ kein json', json.dumps({"format": "anders"}),
                       json.dumps(dict(ie.exportiere(team_mapping()), team=5))):
            with self.subTest(inhalt=inhalt[:30]):
                self.pfad.write_text(inhalt, encoding="utf-8")
                s = self.speicher()
                e = s.starten()
                self.assertFalse(e["ok"])
                self.assertIn("ungültig", e["fehler"])
                self.assertIsNone(s.aktiv)
                self.assertEqual(self.pfad.read_text(encoding="utf-8"), inhalt)   # Datei bleibt unverändert

    def test_neue_gueltige_konfiguration_nach_ungueltigem_start(self):
        self.pfad.write_text("{ kaputt", encoding="utf-8")
        s = self.speicher()
        s.starten()
        self.assertTrue(s.uebernehmen(ie.exportiere(team_mapping(name="Neu")))["ok"])
        self.assertEqual(konf.lade_json(self.pfad)["name"], "Neu")


class TestLokalePfade(Basis):
    def test_temp_erlaubt(self):
        self.assertEqual(konf.pruefe_lokaler_pfad(self.pfad), self.pfad)

    def test_onedrive_abgelehnt(self):
        with mock.patch.dict(os.environ, {"OneDrive": str(self.ordner)}):
            with self.assertRaises(KonfigurationsFehler) as cm:
                konf.pruefe_lokaler_pfad(self.ordner / "db" / "dozent.db")
        self.assertIn("OneDrive", str(cm.exception))

    def test_netzwerkfreigabe_abgelehnt(self):
        for p in (r"\\server\freigabe\dozent.db", "//server/freigabe/dozent.db"):
            with self.subTest(p=p), self.assertRaises(KonfigurationsFehler) as cm:
                konf.pruefe_lokaler_pfad(p)
            self.assertIn("Netzwerkfreigabe", str(cm.exception))

    def test_app_datenordner(self):
        with mock.patch.dict(os.environ, {"LOCALAPPDATA": str(self.ordner)}):
            self.assertEqual(konf.app_datenordner(), self.ordner / "Transferarbeit-GA")
            self.assertTrue((self.ordner / "Transferarbeit-GA").is_dir())
        with mock.patch.dict(os.environ, {"LOCALAPPDATA": str(self.ordner), "OneDrive": str(self.ordner)}):
            with self.assertRaises(KonfigurationsFehler):
                konf.app_datenordner()


class TestBridgeKonfiguration(Basis):
    def test_standardwerte(self):
        k = konf.pruefe_bridge_konfiguration({"team": 2})
        self.assertEqual((k.broker, k.port, k.knx_host, k.knx_port, k.basis),
                         ("test.mosquitto.org", 1883, "127.0.0.1", 3671, "B-TGA-23-T-a"))

    def test_ungueltig(self):
        faelle = [({}, "team"), ({"team": 11}, "zwischen 1 und 10"), ({"team": 1, "port": 0}, "port"),
                  ({"team": 1, "knx_port": "3671"}, "knx_port"), ({"team": 1, "broker": ""}, "broker"),
                  ({"team": 1, "passwort": "x"}, "unbekanntes Feld"), ({"team": 1, "basis": "a/b"}, "«/»")]
        for daten, teil in faelle:
            with self.subTest(daten=daten), self.assertRaises(KonfigurationsFehler) as cm:
                konf.pruefe_bridge_konfiguration(daten)
            self.assertIn(teil, str(cm.exception))

    def test_laden(self):
        konf.speichere_json_atomar(self.pfad, {"team": 7, "broker": "localhost"})
        self.assertEqual(konf.lade_bridge_konfiguration(self.pfad).team, 7)


if __name__ == "__main__":
    unittest.main()

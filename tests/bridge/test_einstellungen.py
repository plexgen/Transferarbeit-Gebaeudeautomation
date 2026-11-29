"""
Unit-Tests für bridge.einstellungen, Etappe 7.3b (Detailkonzept AP7.0c, Kapitel 7.1, 8.2, 9.2; Entscheide
E-7.3-2, E-7.3-4a): bridge.json, Wertebereiche, Fehlerlisten ohne Pfade, teamgetrennte Ablage, V-4-Hinweis.
"""

import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _pfad  # noqa: F401

from bridge import einstellungen as eg
from common import konfiguration as konf

LAUFWERKSPFAD = re.compile(r"[A-Za-z]:[\\/]")

VOLL = {"team": 2, "broker": "broker.example", "port": 8883, "knx_host": "192.168.1.20", "knx_port": 3672,
        "basis": "Kurs-B", "startabfrage": False, "telegrammrate": 7, "warteschlange_max": 33, "gueltigkeit_s": 4.5}


class Basis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap73_einst_")
        self.addCleanup(self._tmp.cleanup)
        self.ordner = Path(self._tmp.name)
        self.pfad = self.ordner / "bridge.json"

    def schreibe(self, daten, pfad=None):
        (pfad or self.pfad).write_text(daten if isinstance(daten, str) else json.dumps(daten), encoding="utf-8")
        return pfad or self.pfad

    def fehler(self, daten=None, **kw):
        if daten is not None:
            self.schreibe(daten)
        with self.assertRaises(konf.KonfigurationsFehler) as cm:
            eg.lade_einstellungen(self.pfad, **kw)
        text = str(cm.exception)
        self.assertNotIn(str(self.ordner), text)                       # nie der vollständige Pfad
        self.assertIsNone(LAUFWERKSPFAD.search(text), text)
        return text


class TestLaden(Basis):
    def test_standardwerte(self):
        self.schreibe({"team": 1, "broker": "broker.test"})
        e = eg.lade_einstellungen(self.pfad)
        self.assertIsInstance(e, eg.Einstellungen)
        self.assertEqual(e.konfiguration.als_dict(),
                         {"team": 1, "broker": "broker.test", "port": 1883, "knx_host": "127.0.0.1",
                          "knx_port": 3671, "basis": "B-TGA-23-T-a", "startabfrage": False, "telegrammrate": 20,
                          "warteschlange_max": 100, "gueltigkeit_s": 2.0})
        self.assertEqual(e.hinweise, ())

    def test_alle_felder_gueltig(self):
        self.schreibe(VOLL)
        self.assertEqual(eg.lade_einstellungen(self.pfad).konfiguration.als_dict(), VOLL)

    def test_unveraenderlich(self):
        self.schreibe({"team": 1, "broker": "broker.test"})
        e = eg.lade_einstellungen(self.pfad)
        with self.assertRaises(AttributeError):
            e.hinweise = ("x",)

    def test_wertebereiche_grenzen_gueltig(self):
        for feld, werte in (("telegrammrate", (1, 50)), ("warteschlange_max", (1, 1000)), ("gueltigkeit_s", (0.5, 30, 2)),
                            ("port", (1, 65535)), ("knx_port", (1, 65535)), ("team", (1, 10))):
            for w in werte:
                with self.subTest(feld=feld, wert=w):
                    self.schreibe({"team": 1, "broker": "broker.test", feld: w})
                    self.assertEqual(getattr(eg.lade_einstellungen(self.pfad).konfiguration, feld), w)

    def test_wertebereiche_ungueltig(self):
        for feld, werte in (("telegrammrate", (0, 51, 2.5, True)), ("warteschlange_max", (0, 1001, "100")),
                            ("gueltigkeit_s", (0.4, 30.1, "2", False)), ("port", (0, 65536)), ("knx_port", (0, "3671")),
                            ("team", (0, 11, "1")), ("broker", ("", "  ", 5)), ("knx_host", ("",)),
                            ("basis", ("", "a/b")), ("startabfrage", (1, "true", None))):
            for w in werte:
                with self.subTest(feld=feld, wert=w):
                    text = self.fehler({"team": 1, feld: w} if feld != "team" else {"team": w})
                    self.assertIn("Bridge-Konfiguration ungültig", text)

    def test_unbekannte_felder(self):
        self.assertIn("unbekanntes Feld «passwort»", self.fehler({"team": 1, "passwort": "x"}))

    def test_vollstaendige_fehlerliste(self):
        text = self.fehler({"team": 0, "port": 0, "telegrammrate": 99, "gueltigkeit_s": 0, "startabfrage": "ja", "neu": 1})
        for teil in ("unbekanntes Feld «neu»", "Teamnummer", "«port»", "«telegrammrate»", "«gueltigkeit_s»",
                     "«startabfrage»"):
            with self.subTest(teil=teil):
                self.assertIn(teil, text)

    def test_fehlende_beschaedigte_und_falsch_codierte_datei(self):
        self.assertIn("bridge.json", self.fehler())                    # fehlt
        self.assertIn("kein gültiges JSON", self.fehler('{"team": 1,'))
        self.pfad.write_bytes(b'{"team": 1, "broker": "\xff"}')
        self.assertIn("UTF-8", self.fehler())
        self.assertIn("muss ein Objekt sein", self.fehler("[1, 2]"))

    def test_falsches_team(self):
        self.schreibe({"team": 2, "broker": "broker.test"})
        text = self.fehler(erwartetes_team=1)
        self.assertIn("Team 2", text)
        self.assertEqual(eg.lade_einstellungen(self.pfad, erwartetes_team=2).konfiguration.team, 2)

    def test_startabfrage_true_nur_hinweis(self):
        self.schreibe({"team": 1, "broker": "broker.test", "startabfrage": True})
        e = eg.lade_einstellungen(self.pfad)
        self.assertIs(e.konfiguration.startabfrage, True)              # Wert bleibt unverändert
        self.assertEqual(e.hinweise, (eg.HINWEIS_STARTABFRAGE,))
        self.assertIn("V-4", e.hinweise[0])
        self.assertIn("nicht ausgeführt", e.hinweise[0])

    def test_keine_leseabfrage_moeglich(self):
        """Das Modul hat keinerlei KNX-Anbindung; eine Leseabfrage kann nicht ausgelöst werden."""
        quelle = (_pfad.SRC / "bridge" / "einstellungen.py").read_text(encoding="utf-8")
        for verboten in ("xknx", "knx_kanal", "GroupValueRead", "read("):
            self.assertNotIn(verboten, quelle.split('"""', 2)[2])      # Code ohne Modul-Docstring


class TestAblage(Basis):
    def umgebung(self, **extra):
        return mock.patch.dict(os.environ, {"LOCALAPPDATA": str(self.ordner), **extra})

    def test_teamgetrennte_ordner(self):
        with self.umgebung():
            o1, o2 = eg.bridge_ordner(1), eg.bridge_ordner(2)
            self.assertEqual(o1, self.ordner / "Transferarbeit-GA" / "bridge" / "team1")
            self.assertEqual(o2, self.ordner / "Transferarbeit-GA" / "bridge" / "team2")
            self.assertTrue(o1.is_dir() and o2.is_dir())
            self.assertEqual((eg.pfad_bridge_json(1), eg.pfad_aktive_konfig(1)),
                             (o1 / "bridge.json", o1 / "aktive_konfiguration.json"))
            self.assertEqual(eg.pfad_aktive_konfig(10).parent.name, "team10")
            self.schreibe({"team": 1, "broker": "broker.test"}, eg.pfad_bridge_json(1))
            self.schreibe({"team": 2, "broker": "broker.test"}, eg.pfad_bridge_json(2))
            self.assertEqual(eg.lade_einstellungen(eg.pfad_bridge_json(1), erwartetes_team=1).konfiguration.team, 1)
            self.assertEqual(eg.lade_einstellungen(eg.pfad_bridge_json(2), erwartetes_team=2).konfiguration.team, 2)
            self.assertNotEqual(eg.pfad_bridge_json(1), eg.pfad_bridge_json(2))
            self.assertNotEqual(eg.pfad_aktive_konfig(1), eg.pfad_aktive_konfig(2))

    def test_ohne_anlegen_und_mit_eigenem_ordner(self):
        with self.umgebung():
            o = eg.bridge_ordner(3, anlegen=False)
            self.assertFalse(o.exists())
        self.assertEqual(eg.pfad_bridge_json(3, ordner=self.ordner), self.ordner / "bridge.json")
        self.assertEqual(eg.pfad_aktive_konfig(3, ordner=self.ordner), self.ordner / "aktive_konfiguration.json")

    def test_ungueltiges_team(self):
        with self.umgebung():
            for team in (0, 11, "1", None, True):
                with self.subTest(team=team), self.assertRaises(konf.KonfigurationsFehler):
                    eg.bridge_ordner(team)

    def test_onedrive_und_netzwerk_abgelehnt(self):
        with self.umgebung(OneDrive=str(self.ordner)), self.assertRaises(konf.KonfigurationsFehler) as cm:
            eg.bridge_ordner(1)
        self.assertIn("OneDrive", str(cm.exception))
        self.assertNotIn(str(self.ordner), str(cm.exception))
        with mock.patch.dict(os.environ, {"LOCALAPPDATA": r"\\server\freigabe"}), \
                self.assertRaises(konf.KonfigurationsFehler) as cm:
            eg.bridge_ordner(1)
        self.assertIn("Netzwerkfreigabe", str(cm.exception))
        self.assertNotIn("server", str(cm.exception))
        self.assertFalse((self.ordner / "Transferarbeit-GA" / "bridge").exists())


if __name__ == "__main__":
    unittest.main()

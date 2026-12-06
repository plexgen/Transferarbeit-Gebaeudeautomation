"""
AP7.7 (S1): speichere_json_atomar(..., ueberschreiben=False) – Datei nur anlegen, nie überschreiben.
Das bisherige Verhalten (ueberschreiben=True, Standard) bleibt unverändert (test_konfiguration.py).
"""

import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import _pfad  # noqa: F401
from common import konfiguration as konf


class TestOhneUeberschreiben(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ap77_konf_")
        self.addCleanup(tmp.cleanup)
        self.ordner = Path(tmp.name)
        self.pfad = self.ordner / "bridge.json"

    def test_neue_datei_wird_angelegt(self):
        konf.speichere_json_atomar(self.pfad, {"a": 1}, ueberschreiben=False)
        self.assertEqual(json.loads(self.pfad.read_text(encoding="utf-8")), {"a": 1})
        self.assertEqual([p.name for p in self.ordner.iterdir()], ["bridge.json"])     # keine .tmp-Reste

    def test_bestehende_datei_bleibt_unveraendert(self):
        self.pfad.write_bytes(b"alt")
        with self.assertRaises(konf.DateiBestehtBereits) as e:
            konf.speichere_json_atomar(self.pfad, {"a": 1}, ueberschreiben=False)
        self.assertIsInstance(e.exception, konf.KonfigurationsFehler)
        self.assertEqual(self.pfad.read_bytes(), b"alt")
        self.assertEqual([p.name for p in self.ordner.iterdir()], ["bridge.json"])

    def test_standard_ueberschreibt_weiterhin(self):
        self.pfad.write_bytes(b"alt")
        konf.speichere_json_atomar(self.pfad, {"a": 2})
        self.assertEqual(json.loads(self.pfad.read_text(encoding="utf-8")), {"a": 2})

    def test_gleichzeitig_genau_einer_gewinnt(self):
        """Zwei Schreiber ohne Überschreiben: genau eine Datei entsteht, der andere erhält DateiBestehtBereits."""
        for _ in range(20):
            if self.pfad.exists():
                self.pfad.unlink()
            start, ergebnisse = threading.Barrier(2), []

            def schreiben(wert):
                start.wait(5)
                try:
                    konf.speichere_json_atomar(self.pfad, {"wert": wert}, ueberschreiben=False)
                    ergebnisse.append(("ok", wert))
                except konf.DateiBestehtBereits:
                    ergebnisse.append(("besteht", wert))
            threads = [threading.Thread(target=schreiben, args=(w,)) for w in (1, 2)]
            for t in threads:
                t.start()
            for t in threads:
                t.join(10)
            gewinner = [w for art, w in ergebnisse if art == "ok"]
            self.assertEqual(len(gewinner), 1, ergebnisse)
            self.assertEqual(json.loads(self.pfad.read_text(encoding="utf-8")), {"wert": gewinner[0]})
            self.assertEqual([p.name for p in self.ordner.iterdir()], ["bridge.json"])

    def test_schreibfehler_ohne_reste(self):
        with mock.patch.object(konf.os, "fsync", side_effect=OSError("simuliert")):
            with self.assertRaises(konf.KonfigurationsFehler) as e:
                konf.speichere_json_atomar(self.pfad, {"a": 1}, ueberschreiben=False)
        self.assertNotIsInstance(e.exception, konf.DateiBestehtBereits)
        self.assertEqual(list(self.ordner.iterdir()), [])


if __name__ == "__main__":
    unittest.main()

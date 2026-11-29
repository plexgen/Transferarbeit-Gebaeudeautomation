"""
AP7.5b: lesende Schnittstelle Vermittler.aktive_konfiguration() liefert sichere Kopien.
Echt: MappingEngine, AktiveKonfiguration (temporärer Ordner), Sendewerk, Diagnose, Vermittler. Keine Kanäle,
keine Verbindungen.
"""

import json
import tempfile
import threading
import unittest
from pathlib import Path

import _pfad  # noqa: F401
from bridge.aktive_konfig import AktiveKonfiguration
from bridge.diagnose import Diagnose
from bridge.engine import EngineTabelle, MappingEngine
from bridge.sendewerk import Sendewerk
from bridge.vermittler import STAND_VOLLSTAENDIG, KonfigurationsAbbild, Vermittler
from common import import_export as ie
from common import mapping

TEAM = 3
HERKUNFT = {"version": 4, "vorlage": "Vorlage A", "vorlage_version": 2}


def konfig():
    return mapping.MappingKonfiguration("Konfiguration A", TEAM, [
        mapping.Zuordnung("Licht", "Halle/Licht", "1/0/1", "1.001", "mqtt_zu_knx", {"EIN": "ON", "AUS": "OFF"}),
        mapping.Zuordnung("Status", "Halle/Licht", "1/1/1", "1.001", "knx_zu_mqtt")])


class Pruefstand:
    def __init__(self, test, anbinden=True):
        tmp = tempfile.TemporaryDirectory(prefix="ap75b_")
        test.addCleanup(tmp.cleanup)
        ordner = Path(tmp.name)
        self.bereitstellung = MappingEngine(EngineTabelle.aus_konfiguration(mapping.MappingKonfiguration("leer", TEAM)))
        self.ak = AktiveKonfiguration(ordner / "aktive_konfiguration.json", TEAM, self.bereitstellung)
        quelle = ordner / "a.json"
        quelle.write_text(json.dumps(ie.exportiere(konfig(), HERKUNFT)), encoding="utf-8")
        assert self.ak.uebernehmen(quelle).ok
        self.engine = MappingEngine(self.bereitstellung.tabelle)
        werk = Sendewerk(20, 100, 2.0, lambda: 0.0, tabelle=self.engine.tabelle)
        self.v = Vermittler(self.engine, werk, Diagnose())
        if anbinden:
            self.v.konfiguration_anbinden(self.ak, self.bereitstellung)
        test.addCleanup(self.v.stoppen)


class TestAktiveKonfiguration(unittest.TestCase):
    def test_8_sichere_kopie(self):
        p = Pruefstand(self)
        a = p.v.aktive_konfiguration()
        self.assertIsInstance(a, KonfigurationsAbbild)
        self.assertEqual((a.konfiguration.name, len(a.konfiguration.zuordnungen), a.herkunft, a.bekannt, a.stand),
                         ("Konfiguration A", 2, HERKUNFT, True, STAND_VOLLSTAENDIG))
        self.assertEqual(a.konfiguration.zuordnungen[0].uebersetzung, {"EIN": "ON", "AUS": "OFF"})
        a.konfiguration.zuordnungen.clear()                                  # Kopie verändern …
        a.konfiguration.name = "verändert"
        a.herkunft["version"] = 99
        b = p.v.aktive_konfiguration()                                       # … wirkt nicht auf die Bridge
        self.assertEqual((b.konfiguration.name, len(b.konfiguration.zuordnungen), b.herkunft["version"]),
                         ("Konfiguration A", 2, 4))
        self.assertIsNot(a.konfiguration, b.konfiguration)
        self.assertEqual(p.ak.aktiv.name, "Konfiguration A")
        self.assertIs(p.engine.tabelle, p.bereitstellung.tabelle)           # Engine unberührt

    def test_8_unveraenderlich(self):
        a = Pruefstand(self).v.aktive_konfiguration()
        for feld in ("konfiguration", "herkunft", "bekannt", "stand", "neu"):
            with self.subTest(feld=feld), self.assertRaises(AttributeError):
                setattr(a, feld, None)

    def test_8_ohne_anbindung(self):
        self.assertIsNone(Pruefstand(self, anbinden=False).v.aktive_konfiguration())

    def test_8_aus_fremdem_thread(self):
        p = Pruefstand(self)
        ergebnis = []
        t = threading.Thread(target=lambda: ergebnis.append(p.v.aktive_konfiguration()))
        t.start()
        t.join(5)
        self.assertEqual(ergebnis[0].konfiguration.name, "Konfiguration A")


if __name__ == "__main__":
    unittest.main()

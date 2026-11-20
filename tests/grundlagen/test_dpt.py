import unittest

import _pfad
from common import dpt
from common.dpt import DptFehler


class TestUnterstuetzteDpt(unittest.TestCase):
    def test_genau_sechs_dpt(self):
        self.assertEqual(dpt.UNTERSTUETZTE_DPT, ("1.001", "1.007", "1.008", "3.007", "5.001", "5.003"))

    def test_nicht_unterstuetzt(self):
        for d in ("9.001", "1.002", "5.004", "", None):
            with self.subTest(d=d), self.assertRaises(DptFehler):
                dpt.mqtt_zu_wert(d, "1")


class TestDpt1(unittest.TestCase):
    def test_rundlauf_alle_werte(self):
        for d, werte in (("1.001", ("ON", "OFF")), ("1.007", ("INCREASE", "DECREASE")), ("1.008", ("UP", "DOWN"))):
            for w in werte:
                with self.subTest(d=d, w=w):
                    self.assertEqual(dpt.rundlauf(d, w), w)
                    self.assertEqual(dpt.rundlauf(d, w.lower()), w)       # Gross-/Kleinschreibung egal
                    self.assertEqual(dpt.rundlauf(d, f"  {w} "), w)        # Leerzeichen am Rand egal

    def test_knx_bits(self):
        self.assertTrue(dpt.zu_knx("1.001", dpt.mqtt_zu_wert("1.001", "ON")).value)
        self.assertFalse(dpt.zu_knx("1.008", dpt.mqtt_zu_wert("1.008", "UP")).value)   # DPT 1.008: UP = 0
        self.assertTrue(dpt.zu_knx("1.007", dpt.mqtt_zu_wert("1.007", "INCREASE")).value)

    def test_ungueltige_werte(self):
        for d, w in (("1.001", "EIN"), ("1.001", "1"), ("1.001", "true"), ("1.007", "UP"), ("1.008", "ON"), ("1.001", "")):
            with self.subTest(d=d, w=w), self.assertRaises(DptFehler) as cm:
                dpt.mqtt_zu_wert(d, w)
            self.assertIn("erlaubt", str(cm.exception))

    def test_kein_text(self):
        with self.assertRaises(DptFehler):
            dpt.mqtt_zu_wert("1.001", True)


class TestDpt3007(unittest.TestCase):
    def test_schritte(self):
        for n in range(1, 8):
            self.assertEqual(dpt.rundlauf("3.007", f"UP:{n}"), f"UP:{n}")
            self.assertEqual(dpt.rundlauf("3.007", f"down:{n}"), f"DOWN:{n}")
        self.assertEqual(dpt.rundlauf("3.007", "UP"), "UP:3")      # wie Original-Bridge
        self.assertEqual(dpt.rundlauf("3.007", "DOWN"), "DOWN:3")
        self.assertEqual(dpt.rundlauf("3.007", "stop"), "STOP")

    def test_ungueltig(self):
        for w in ("UP:0", "UP:8", "DOWN:-1", "UP:x", "LEFT:2", "UP:2:3", "", "50"):
            with self.subTest(w=w), self.assertRaises(DptFehler):
                dpt.mqtt_zu_wert("3.007", w)


class TestDpt5Rundung(unittest.TestCase):
    """AP1.4: begrenzte Auflösung 5.001 ≈ 0,39 %, 5.003 ≈ 1,41°."""

    def test_aufloesung(self):
        self.assertAlmostEqual(dpt.AUFLOESUNG["5.001"], 0.392, places=3)
        self.assertAlmostEqual(dpt.AUFLOESUNG["5.003"], 1.412, places=3)

    def test_alle_ganzzahligen_werte_mit_toleranz(self):
        for d, (unten, oben) in dpt.BEREICH.items():
            toleranz = dpt.AUFLOESUNG[d] / 2 + 0.5   # halber KNX-Schritt + Rundung auf ganze Zahl
            for v in range(unten, oben + 1):
                with self.subTest(d=d, v=v):
                    r = int(dpt.rundlauf(d, str(v)))
                    self.assertLessEqual(abs(r - v), toleranz)

    def test_grenzwerte_exakt(self):
        self.assertEqual(dpt.rundlauf("5.001", "0"), "0")
        self.assertEqual(dpt.rundlauf("5.001", "100"), "100")
        self.assertEqual(dpt.rundlauf("5.003", "0"), "0")
        self.assertEqual(dpt.rundlauf("5.003", "360"), "360")
        self.assertEqual(dpt.zu_knx("5.001", 100).value, (255,))
        self.assertEqual(dpt.zu_knx("5.003", 360).value, (255,))
        self.assertEqual(dpt.zu_knx("5.001", 0).value, (0,))

    def test_bekannte_rundungen(self):
        self.assertEqual(dpt.rundlauf("5.003", "180"), "181")   # Befund AP1.4
        self.assertEqual(dpt.rundlauf("5.001", "50"), "50")
        self.assertEqual(dpt.rundlauf("5.001", "0.2"), "0")     # kleiner als ein KNX-Schritt
        self.assertEqual(dpt.rundlauf("5.001", "50,5"), "51")   # Komma als Dezimaltrenner

    def test_ausserhalb_des_bereichs(self):
        for d, w in (("5.001", "-0.1"), ("5.001", "100.1"), ("5.003", "360.5"), ("5.003", "-1"),
                     ("5.001", "nan"), ("5.001", "inf"), ("5.001", "abc"), ("5.001", "")):
            with self.subTest(d=d, w=w), self.assertRaises(DptFehler):
                dpt.mqtt_zu_wert(d, w)

    def test_knx_zu_mqtt_ganze_zahl(self):
        self.assertEqual(dpt.wert_zu_mqtt("5.001", 49.8), "50")
        with self.assertRaises(DptFehler):
            dpt.wert_zu_mqtt("5.001", True)


class TestUebersetzung(unittest.TestCase):
    EIN_AUS = {"EIN": "ON", "AUS": "OFF"}

    def test_gueltige_uebersetzung(self):
        self.assertEqual(dpt.pruefe_uebersetzung("1.001", self.EIN_AUS), [])
        self.assertEqual(dpt.pruefe_uebersetzung("5.001", {"offen": "0", "zu": "100"}), [])
        self.assertEqual(dpt.pruefe_uebersetzung("1.008", {"AUF": "UP", "AB": "DOWN"}), [])

    def test_mqtt_zu_knx(self):
        self.assertEqual(dpt.uebersetze_mqtt_zu_knx("1.001", "EIN", self.EIN_AUS), dpt.mqtt_zu_wert("1.001", "ON"))
        self.assertEqual(dpt.uebersetze_mqtt_zu_knx("1.001", " AUS ", self.EIN_AUS), dpt.mqtt_zu_wert("1.001", "OFF"))
        # Werte ausserhalb der Tabelle gelten als Standardwert
        self.assertEqual(dpt.uebersetze_mqtt_zu_knx("1.001", "ON", self.EIN_AUS), dpt.mqtt_zu_wert("1.001", "ON"))
        self.assertEqual(dpt.uebersetze_mqtt_zu_knx("5.001", "40", {"zu": "100"}), 40.0)
        with self.assertRaises(DptFehler):
            dpt.uebersetze_mqtt_zu_knx("1.001", "VIELLEICHT", self.EIN_AUS)

    def test_knx_zu_mqtt(self):
        wert = dpt.von_knx("1.001", dpt.zu_knx("1.001", dpt.mqtt_zu_wert("1.001", "ON")))
        self.assertEqual(dpt.uebersetze_knx_zu_mqtt("1.001", wert, self.EIN_AUS), "EIN")
        self.assertEqual(dpt.uebersetze_knx_zu_mqtt("1.001", wert), "ON")
        self.assertEqual(dpt.uebersetze_knx_zu_mqtt("5.001", 100, {"zu": "100"}), "zu")
        self.assertEqual(dpt.uebersetze_knx_zu_mqtt("5.001", 40, {"zu": "100"}), "40")
        self.assertEqual(dpt.uebersetze_knx_zu_mqtt("3.007", dpt.mqtt_zu_wert("3.007", "UP:3"), {"heller": "UP"}), "heller")

    def test_ungueltige_uebersetzungen(self):
        faelle = [
            ({"EIN": "AN"}, "ungültig"),                         # Ziel kein Standardwert
            ({"EIN": "ON", "AN": "ON"}, "nicht eindeutig"),      # Rückrichtung mehrdeutig
            ({"ON": "OFF"}, "widersprüchlich"),                  # Standardwert umgedeutet
            ({}, "leer"),
            ("EIN=ON", "Tabelle"),
            ({"": "ON"}, "nicht leerer Text"),
            ({"EIN": ""}, "nicht leerer Text"),
        ]
        for tabelle, teil in faelle:
            with self.subTest(tabelle=tabelle):
                fehler = dpt.pruefe_uebersetzung("1.001", tabelle)
                self.assertTrue(fehler)
                self.assertIn(teil, " ".join(fehler))

    def test_rundung_in_uebersetzung_mehrdeutig(self):
        # 180 und 181 ergeben nach der KNX-Rundung denselben Wert 181
        fehler = dpt.pruefe_uebersetzung("5.003", {"halb": "180", "fast_halb": "181"})
        self.assertIn("nicht eindeutig", " ".join(fehler))


class TestKompatibilitaetOriginalBridge(unittest.TestCase):
    """
    Die Original-Bridge sendet Rollladen-/Jalousie-Befehle über xknx Cover:
    STEP_UP → set_short_up(), STEP_DOWN → set_short_down(), UP → set_up(), DOWN → set_down().
    Verglichen werden die tatsächlich erzeugten Telegramme (ohne Netzwerk, aus der xknx-Warteschlange).
    """
    STEP = {"STEP_UP": "DECREASE", "STEP_DOWN": "INCREASE"}

    @staticmethod
    def cover_bit(befehl):
        import asyncio
        from xknx import XKNX
        from xknx.devices import Cover

        async def senden():
            x = XKNX()
            c = Cover(x, name="Rollladen", group_address_long="0/0/9", group_address_short="0/0/10",
                      group_address_stop="0/0/10", group_address_position_state="0/0/11",
                      travel_time_down=22, travel_time_up=22)
            await getattr(c, befehl)()
            return bool(x.telegrams.get_nowait().payload.value.value)
        return asyncio.run(senden())

    def test_step_up_down_ueber_uebersetzung(self):
        self.assertEqual(dpt.pruefe_uebersetzung("1.007", self.STEP), [])
        for mqtt_wert, befehl in (("STEP_UP", "set_short_up"), ("STEP_DOWN", "set_short_down")):
            with self.subTest(mqtt_wert=mqtt_wert):
                wert = dpt.uebersetze_mqtt_zu_knx("1.007", mqtt_wert, self.STEP)
                self.assertEqual(bool(dpt.zu_knx("1.007", wert).value), self.cover_bit(befehl))
                zurueck = dpt.von_knx("1.007", dpt.zu_knx("1.007", wert))
                self.assertEqual(dpt.uebersetze_knx_zu_mqtt("1.007", zurueck, self.STEP), mqtt_wert)
        self.assertEqual(dpt.uebersetze_mqtt_zu_knx("1.007", "step_up".upper(), self.STEP),
                         dpt.mqtt_zu_wert("1.007", "DECREASE"))

    def test_up_down_standardwerte(self):
        for mqtt_wert, befehl in (("UP", "set_up"), ("DOWN", "set_down")):
            with self.subTest(mqtt_wert=mqtt_wert):
                self.assertEqual(bool(dpt.zu_knx("1.008", dpt.mqtt_zu_wert("1.008", mqtt_wert)).value),
                                 self.cover_bit(befehl))

    def test_stop_auf_schritt_ga_nicht_unterscheidbar(self):
        """P11: STOP sendet auf der Schritt-GA dasselbe Bit wie STEP_DOWN."""
        self.assertEqual(self.cover_bit("stop"), self.cover_bit("set_short_down"))
        mit_stop = dict(self.STEP, STOP="INCREASE")
        # Standard (eindeutig) – für KNX→MQTT und bidirektional
        self.assertIn("nicht eindeutig", " ".join(dpt.pruefe_uebersetzung("1.007", mit_stop)))
        # E16: für reines MQTT→KNX zulässig; STOP sendet dann dasselbe Bit wie die Original-Bridge
        self.assertEqual(dpt.pruefe_uebersetzung("1.007", mit_stop, eindeutig=False), [])
        wert = dpt.uebersetze_mqtt_zu_knx("1.007", "STOP", mit_stop)
        self.assertEqual(bool(dpt.zu_knx("1.007", wert).value), self.cover_bit("stop"))


if __name__ == "__main__":
    unittest.main()

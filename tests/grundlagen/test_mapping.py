import re
import unittest

import _pfad
from common import mapping
from common.mapping import MappingKonfiguration, ValidierungsFehler, Zuordnung


def z(**k):
    basis = dict(bezeichnung="Licht Küche", topic="Beleuchtung/OG/Kueche/EIN_AUS", gruppenadresse="1/0/1",
                 dpt="1.001", richtung="bidirektional")
    basis.update(k)
    return Zuordnung(**basis)


def konfig(*zuordnungen, team=3):
    return MappingKonfiguration(name="Test", team=team, zuordnungen=list(zuordnungen))


class TestGruppenadresse(unittest.TestCase):
    def test_gueltig(self):
        for ga in ("1/2/3", "0/0/1", "31/7/255", " 1/2/3 "):
            self.assertEqual(mapping.pruefe_gruppenadresse(ga), ga.strip())

    def test_ungueltig(self):
        faelle = {"32/0/1": "Hauptgruppe", "0/8/0": "Mittelgruppe", "0/0/256": "Untergruppe",
                  "0/0/0": "nicht zulässig", "1/2": "dreistufig", "1/2/3/4": "dreistufig",
                  "a/b/c": "Zahlen", "1/-2/3": "Zahlen", "١/٢/٣": "Zahlen", "": "fehlt", None: "fehlt"}
        for ga, teil in faelle.items():
            with self.subTest(ga=ga), self.assertRaises(ValueError) as cm:
                mapping.pruefe_gruppenadresse(ga)
            self.assertIn(teil, str(cm.exception))


class TestZuordnung(unittest.TestCase):
    def test_gueltige_konfiguration(self):
        k = konfig(z(), z(bezeichnung="Rollo", topic="Beschattung/OG/Rollo", gruppenadresse="2/1/0", dpt="5.001",
                          richtung="mqtt_zu_knx"),
                   z(bezeichnung="Lampe", topic="Licht/EG/Lampe", gruppenadresse="1/0/2",
                     uebersetzung={"EIN": "ON", "AUS": "OFF"}, richtung="knx_zu_mqtt"))
        self.assertEqual(mapping.pruefe_konfiguration(k), [])
        self.assertIs(mapping.validiere(k), k)

    def test_richtungen(self):
        self.assertTrue(z(richtung="mqtt_zu_knx").mqtt_zu_knx)
        self.assertFalse(z(richtung="mqtt_zu_knx").knx_zu_mqtt)
        self.assertTrue(z(richtung="knx_zu_mqtt").knx_zu_mqtt)
        self.assertTrue(z(richtung="bidirektional").mqtt_zu_knx and z(richtung="bidirektional").knx_zu_mqtt)

    def test_einzelfehler(self):
        faelle = [
            (z(bezeichnung=""), "Bezeichnung fehlt"),
            (z(bezeichnung="x" * 101), "länger als"),
            (z(topic=""), "Topic fehlt"),
            (z(topic="hallenbad/wasser/ph"), "reserviert"),
            (z(topic="Licht/set"), "/set"),
            (z(gruppenadresse="0/8/1"), "Mittelgruppe"),
            (z(dpt="9.001"), "nicht unterstützt"),
            (z(richtung="hin"), "Richtung"),
            (z(aktiv="ja"), "true oder false"),
            (z(uebersetzung={"EIN": "AN"}), "Übersetzung"),
        ]
        for zuordnung, teil in faelle:
            with self.subTest(teil=teil):
                fehler = mapping.pruefe_konfiguration(konfig(zuordnung))
                self.assertTrue(fehler)
                self.assertIn(teil, " ".join(fehler))

    def test_meldungen_verstaendlich(self):
        fehler = mapping.pruefe_konfiguration(konfig(z(), z(bezeichnung="Zweite", gruppenadresse="0/8/1",
                                                            topic="A/B")))
        self.assertEqual(fehler, ["Zuordnung 2 «Zweite»: Gruppenadresse «0/8/1»: Mittelgruppe muss 0–7 sein."])

    def test_alle_fehler_auf_einmal(self):
        fehler = mapping.pruefe_konfiguration(konfig(z(topic="", gruppenadresse="99/0/0", dpt="2.001")))
        self.assertEqual(len(fehler), 3)


class TestWidersprueche(unittest.TestCase):
    def test_doppelte_bezeichnung(self):
        fehler = mapping.pruefe_konfiguration(konfig(z(), z(bezeichnung="licht küche", topic="A/B", gruppenadresse="1/0/9")))
        self.assertIn("bereits bei Zuordnung 1 vergeben", " ".join(fehler))

    def test_doppeltes_topic(self):
        fehler = mapping.pruefe_konfiguration(konfig(z(), z(bezeichnung="Zwei", gruppenadresse="1/0/9")))
        self.assertIn("bereits von Zuordnung 1 verwendet", " ".join(fehler))

    def test_doppeltes_topic_inaktiv_erlaubt(self):
        self.assertEqual(mapping.pruefe_konfiguration(konfig(z(), z(bezeichnung="Zwei", gruppenadresse="1/0/9", aktiv=False))), [])

    def test_gleiche_ga_anderer_dpt(self):
        fehler = mapping.pruefe_konfiguration(konfig(z(), z(bezeichnung="Zwei", topic="A/B", dpt="5.001")))
        self.assertIn("widersprüchlich", " ".join(fehler))

    def test_gleiche_ga_gleicher_dpt_erlaubt(self):
        self.assertEqual(mapping.pruefe_konfiguration(konfig(z(), z(bezeichnung="Zwei", topic="A/B"))), [])

    def test_team_ungueltig(self):
        self.assertIn("zwischen 1 und 10", " ".join(mapping.pruefe_konfiguration(konfig(z(), team=11))))

    def test_name_fehlt(self):
        k = konfig(z())
        k.name = " "
        self.assertIn("Name der Konfiguration fehlt.", mapping.pruefe_konfiguration(k))

    def test_validiere_loest_fehler_aus(self):
        with self.assertRaises(ValidierungsFehler) as cm:
            mapping.validiere(konfig(z(dpt="9.001")))
        self.assertEqual(len(cm.exception.fehler), 1)


class TestEingebauteFunktionen(unittest.TestCase):
    """P7: Überschneidung mit den eingebauten Funktionen der Original-Bridge."""

    @classmethod
    def setUpClass(cls):
        cls.quelle = _pfad.original_lesen(_pfad.ORIGINAL_BRIDGE)

    def test_konstanten_wie_original(self):
        gas = set(re.findall(r'^GA_\w+ = "(\d+/\d+/\d+)"', self.quelle, re.M))
        self.assertEqual(gas, set(mapping.EINGEBAUTE_GA))
        topics = set(re.findall(r'f"\{MQTT_BASE\}/(.+?)/(?:set|status)"', self.quelle))
        self.assertEqual(topics, set(mapping.EINGEBAUTE_TOPICS))

    def test_konflikt_ga(self):
        fehler = mapping.pruefe_konfiguration(konfig(z(gruppenadresse="0/0/5")))
        self.assertIn("eingebauten Bridge-Funktion", " ".join(fehler))

    def test_konflikt_topic(self):
        fehler = mapping.pruefe_konfiguration(konfig(z(topic="Beleuchtung/Erdgeschoss/Buero/EIN_AUS")))
        self.assertIn("eingebauten Bridge-Funktion", " ".join(fehler))

    def test_pruefung_abschaltbar(self):
        self.assertEqual(mapping.pruefe_konfiguration(konfig(z(gruppenadresse="0/0/5")), eingebaute_pruefen=False), [])


class TestUebersetzungRichtungsabhaengig(unittest.TestCase):
    """E16 (P11): Eindeutigkeit der Wertübersetzung abhängig von der Richtung."""

    STEP = {"STEP_UP": "DECREASE", "STEP_DOWN": "INCREASE"}
    STEP_STOP = {"STEP_UP": "DECREASE", "STEP_DOWN": "INCREASE", "STOP": "INCREASE"}

    def schritt(self, richtung, tabelle):
        return z(bezeichnung="Rollo Schritt", topic="Beschattung/OG/Rollo/SCHRITT_STOP", gruppenadresse="2/1/1",
                 dpt="1.007", richtung=richtung, uebersetzung=tabelle)

    def test_step_up_down_in_allen_richtungen(self):
        for richtung in mapping.RICHTUNGEN:
            with self.subTest(richtung=richtung):
                self.assertEqual(mapping.pruefe_konfiguration(konfig(self.schritt(richtung, self.STEP))), [])

    def test_mqtt_zu_knx_mehrere_werte_auf_denselben_knx_wert(self):
        self.assertEqual(mapping.pruefe_konfiguration(konfig(self.schritt("mqtt_zu_knx", self.STEP_STOP))), [])
        from common import dpt
        bits = {w: bool(dpt.zu_knx("1.007", dpt.uebersetze_mqtt_zu_knx("1.007", w, self.STEP_STOP)).value)
                for w in self.STEP_STOP}
        self.assertEqual(bits, {"STEP_UP": False, "STEP_DOWN": True, "STOP": True})   # wie Original-Bridge

    def test_knx_zu_mqtt_muss_eindeutig_sein(self):
        fehler = mapping.pruefe_konfiguration(konfig(self.schritt("knx_zu_mqtt", self.STEP_STOP)))
        self.assertEqual(len(fehler), 1)
        self.assertIn("nicht eindeutig", fehler[0])
        self.assertIn("Zuordnung 1 «Rollo Schritt»", fehler[0])

    def test_bidirektional_muss_eindeutig_sein(self):
        fehler = mapping.pruefe_konfiguration(konfig(self.schritt("bidirektional", self.STEP_STOP)))
        self.assertEqual(len(fehler), 1)
        self.assertIn("nicht eindeutig", fehler[0])

    def test_rundung_nur_bei_mqtt_zu_knx_erlaubt(self):
        tabelle = {"halb": "180", "fast_halb": "181"}       # beide ergeben nach KNX-Rundung 181
        for richtung, erwartet_ok in (("mqtt_zu_knx", True), ("knx_zu_mqtt", False), ("bidirektional", False)):
            with self.subTest(richtung=richtung):
                fehler = mapping.pruefe_konfiguration(konfig(z(dpt="5.003", richtung=richtung, uebersetzung=tabelle)))
                self.assertEqual(fehler == [], erwartet_ok, fehler)

    def test_andere_regeln_gelten_in_allen_richtungen(self):
        for richtung in mapping.RICHTUNGEN:
            for tabelle, teil in (({"EIN": "AN"}, "ungültig"), ({"ON": "OFF"}, "widersprüchlich"), ({}, "leer")):
                with self.subTest(richtung=richtung, tabelle=tabelle):
                    fehler = mapping.pruefe_konfiguration(konfig(z(richtung=richtung, uebersetzung=tabelle)))
                    self.assertIn(teil, " ".join(fehler))

    def test_ungueltige_richtung_bleibt_streng(self):
        fehler = " ".join(mapping.pruefe_konfiguration(konfig(self.schritt("hin", self.STEP_STOP))))
        self.assertIn("Richtung «hin» ist ungültig", fehler)
        self.assertIn("nicht eindeutig", fehler)

    def test_richtungswechsel_wird_erneut_geprueft(self):
        zuordnung = self.schritt("mqtt_zu_knx", self.STEP_STOP)
        self.assertEqual(mapping.pruefe_konfiguration(konfig(zuordnung)), [])
        zuordnung.richtung = "bidirektional"
        self.assertTrue(mapping.pruefe_konfiguration(konfig(zuordnung)))

    def test_import_export_mehrdeutig_nur_mqtt_zu_knx(self):
        from common import import_export as ie
        k = konfig(self.schritt("mqtt_zu_knx", self.STEP_STOP))
        self.assertEqual(ie.importiere(ie.exportiere(k)).als_dict(), k.als_dict())
        daten = ie.exportiere(k)
        daten["zuordnungen"][0]["richtung"] = "bidirektional"
        with self.assertRaises(ValidierungsFehler):
            ie.importiere(daten)


class TestAusDictUndKopie(unittest.TestCase):
    def test_strukturfehler(self):
        with self.assertRaises(ValidierungsFehler) as cm:
            mapping.konfiguration_aus_dict({"name": "x", "zuordnungen": [{"topic": "a", "farbe": "rot"}]})
        text = " ".join(cm.exception.fehler)
        self.assertIn("Feld «bezeichnung» fehlt", text)
        self.assertIn("unbekanntes Feld «farbe»", text)
        for d in ("x", {"name": "x"}, {"name": "x", "zuordnungen": "a"}):
            with self.subTest(d=d), self.assertRaises(ValidierungsFehler):
                mapping.konfiguration_aus_dict(d)

    def test_kopie_fuer_team_unabhaengig(self):
        vorlage = konfig(z(uebersetzung={"EIN": "ON", "AUS": "OFF"}), team=None)
        kopie = mapping.kopie_fuer_team(vorlage, 4)
        self.assertEqual(kopie.team, 4)
        kopie.zuordnungen[0].uebersetzung["EIN"] = "OFF"
        kopie.zuordnungen[0].bezeichnung = "geändert"
        self.assertEqual(vorlage.zuordnungen[0].uebersetzung["EIN"], "ON")
        self.assertEqual(vorlage.zuordnungen[0].bezeichnung, "Licht Küche")
        with self.assertRaises(ValueError):
            mapping.kopie_fuer_team(kopie, 5)   # nur Vorlagen


if __name__ == "__main__":
    unittest.main()

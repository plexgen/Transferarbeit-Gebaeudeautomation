"""Simulationslogik: Vergleich mit dem Original, Startwerte, Zufallsstart, Filterfehler."""

import contextlib
import datetime
import io
import random
import unittest

import _original
import _pfad
from simulator import hallenbad
from simulator.hallenbad import HallenbadSimulation, KonfigFehler

MITTAG = datetime.datetime(2026, 6, 21, 12, 30)
NACHT = datetime.datetime(2026, 6, 21, 22, 15)


def zustand(sim):
    return {n: getattr(sim, n) for n in _original.ZUSTAND}


def leise(f, *a):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a)


class TestVergleichMitOriginal(unittest.TestCase):
    """Gleicher Zufall, gleiche Uhrzeit, gleiche Steuerbefehle → identischer Zustand und identische Werte."""

    STEUERUNG = {  # Schritt: (Topic-Ende, Payload)
        15: ("steuerung/ventilator", "EIN"),
        40: ("steuerung/heizung", "EIN"),
        90: ("steuerung/pumpe", "AUS"),
        120: ("steuerung/pumpe", "EIN"),
        200: ("steuerung/ventilator", "AUS"),
        260: ("steuerung/heizung", "AUS"),
        330: ("steuerung/reset", "RESET"),
        331: ("steuerung/reset", "falsch"),
    }

    def vergleiche(self, seed, uhrzeit, schritte=400):
        original = _original.OriginalSimulation(random.Random(seed), lambda: uhrzeit, praefix="P", team_nr="3")
        neu = HallenbadSimulation(3, seed=seed, jetzt=lambda: uhrzeit)
        self.assertEqual(zustand(neu), original.zustand(), "Startzustand")
        fehler_gesehen = False
        for i in range(schritte):
            if i in self.STEUERUNG:
                ende, payload = self.STEUERUNG[i]
                leise(original.steuerung, f"P/{ende}", payload)
                leise(neu.steuerung, f"P/{ende}", payload)
            original.schritt()
            neu.schritt()
            self.assertEqual(zustand(neu), original.zustand(), f"Zustand nach Schritt {i + 1}")
            erwartet = original.publish()
            erhalten = [(f"P/{pfad}", wert) for pfad, wert in neu.messwerte()]
            self.assertEqual(erhalten, erwartet, f"Publizierte Werte nach Schritt {i + 1}")
            fehler_gesehen |= neu.stoerung_aktiv
        return fehler_gesehen

    def test_identisch_mit_original_mittag(self):
        treffer = [self.vergleiche(seed, MITTAG) for seed in range(1, 11)]
        self.assertTrue(any(treffer), "in keinem Lauf trat ein automatischer Filterfehler auf")

    def test_identisch_mit_original_nacht(self):
        for seed in (101, 202, 303):
            self.vergleiche(seed, NACHT)

    def test_nur_publish_und_sleep_weggelassen(self):
        o = _original.OriginalSimulation(random.Random(1), lambda: MITTAG)
        self.assertEqual(o.weggelassen, ["publish()", "time.sleep(5)"])

    def test_startwerte_wie_original(self):
        start = _original.startwerte()
        for name, wert in hallenbad.STARTWERTE.items():
            self.assertEqual(start[name], wert, name)
        self.assertEqual(start["BROKER"], hallenbad.BROKER_STANDARD)
        self.assertEqual(start["PORT"], hallenbad.PORT_STANDARD)


class TestTopics(unittest.TestCase):
    def test_topic_namen_wie_original(self):
        quelle = _pfad.original_lesen()
        import re
        original = re.findall(r'client\.publish\(f"\{PREFIX\}/([^"]+)"', quelle)
        neu = [pfad for pfad, _ in HallenbadSimulation(1, seed=1).messwerte()]
        self.assertEqual(neu, original)          # gleiche Namen, gleiche Reihenfolge
        self.assertIn('PREFIX = f"B-TGA-23-T-a/team{team_nr}/hallenbad"', quelle)


class TestStartwerte(unittest.TestCase):
    def test_individuelle_startwerte(self):
        sim = HallenbadSimulation(2, {"temp_wasser": 26.5, "co2": 900, "ph": 7.0, "betriebsstunden": 45}, seed=1)
        self.assertEqual((sim.temp_wasser, sim.co2, sim.ph, sim.betriebsstunden), (26.5, 900, 7.0, 45))
        self.assertEqual(sim.feuchte, 55.0)      # nicht angegebene Werte wie Original

    def test_ungueltige_startwerte(self):
        faelle = [({"temperatur": 1}, "unbekannter Startwert"), ({"co2": 300}, "ausserhalb"),
                  ({"ph": "7"}, "Zahl"), ({"chlor": True}, "Zahl"), ({"co2": 700.5}, "ganze Zahl"),
                  ({"betriebsstunden": 1.5}, "ganze Zahl"),
                  ({"temp_wasser": float("nan")}, "endliche Zahl"), ({"temp_aussen": float("inf")}, "endliche Zahl"),
                  ({"wind": float("-inf")}, "endliche Zahl"), ({"betriebsstunden": 10 ** 400}, "endliche Zahl"),
                  ({"temp_aussen": None}, "Zahl"), ([1, 2], "JSON-Objekt")]
        for werte, teil in faelle:
            with self.subTest(werte=str(werte)[:40]), self.assertRaises(KonfigFehler) as cm:
                HallenbadSimulation(1, werte)
            self.assertIn(teil, str(cm.exception))

    def test_grenzen_des_originals_erlaubt(self):
        for name, (unten, oben) in hallenbad.STARTWERT_BEREICHE.items():
            for w in (unten, oben):
                HallenbadSimulation(1, {name: w})

    def test_bereiche_entsprechen_begrenzungen_des_originals(self):
        import re
        quelle = _pfad.original_lesen()
        original = {name: (float(u), float(o)) for name, u, o in
                    re.findall(r"(\w+) = max\(([\d.]+), min\(\1, ([\d.]+)\)\)", quelle)}
        self.assertEqual({k: (float(u), float(o)) for k, (u, o) in hallenbad.STARTWERT_BEREICHE.items()}, original)

    def test_keine_fachlichen_grenzen_aussen_wind_betriebsstunden(self):
        """E19: temp_aussen, wind, betriebsstunden ohne fachliche Grenzen; Simulation läuft weiter."""
        for werte in ({"temp_aussen": -80.0}, {"temp_aussen": 1e6}, {"wind": -5.0}, {"wind": 500.0},
                      {"betriebsstunden": -10}, {"betriebsstunden": 10 ** 6}):
            with self.subTest(werte=werte):
                sim = HallenbadSimulation(1, werte, seed=1)
                name, wert = next(iter(werte.items()))
                self.assertEqual(getattr(sim, name), wert)
                for _ in range(5):
                    sim.schritt()
                sim.messwerte()
        sim = HallenbadSimulation(1, {"wind": -5.0}, seed=1)
        sim.schritt()
        self.assertGreaterEqual(sim.wind, 0)      # Original begrenzt wind in jedem Schritt auf >= 0

    def test_standardwerte_unveraendert(self):
        sim = HallenbadSimulation(1)
        self.assertEqual({n: getattr(sim, n) for n in hallenbad.STARTWERTE}, hallenbad.STARTWERTE)


class TestZufallUndFilterfehler(unittest.TestCase):
    @staticmethod
    def fehlerschritt(seed, max_schritte=2000):
        sim = HallenbadSimulation(1, seed=seed, jetzt=lambda: MITTAG)
        for i in range(1, max_schritte + 1):
            sim.schritt()
            if sim.stoerung_aktiv:
                return i, sim
        return None, sim

    def test_gleicher_seed_reproduzierbar(self):
        a, b = HallenbadSimulation(1, seed=7), HallenbadSimulation(5, seed=7)
        for _ in range(50):
            a.schritt(); b.schritt()
        self.assertEqual(zustand(a), zustand(b))

    def test_unabhaengige_zufallsstarts(self):
        schritte = [self.fehlerschritt(seed)[0] for seed in range(1, 11)]
        self.assertTrue(all(schritte), schritte)
        self.assertGreaterEqual(len(set(schritte)), 6, f"Fehlerzeitpunkte zu ähnlich: {schritte}")
        laeufe = []
        for seed in range(1, 11):
            sim = HallenbadSimulation(1, seed=seed)
            sim.schritt()
            laeufe.append(sim.temp_aussen)
        self.assertEqual(len(set(laeufe)), 10)

    def test_keine_gemeinsamen_daten(self):
        a, b = HallenbadSimulation(1, seed=1), HallenbadSimulation(2, seed=1)
        leise(a.steuerung, "x/steuerung/heizung", "EIN")
        self.assertEqual((a.heizung, b.heizung), ("EIN", "AUS"))
        self.assertIsNot(a.random, b.random)

    def test_automatischer_filterfehler(self):
        schritt, sim = self.fehlerschritt(3)
        self.assertIsNotNone(schritt)
        self.assertGreater(sim.betriebsstunden, 50)
        self.assertEqual((sim.pumpe, sim.filterstatus), ("AUS", "STÖRUNG"))
        self.assertEqual(sim.alarm, "ALARM: Umwälzung abgebrochen - Filterdruck-Überwachung ausgelöst!")
        werte = dict(sim.messwerte())
        self.assertEqual((werte["wasser/filter"], werte["wasser/pumpe"]), ("STÖRUNG (0%)", "AUS"))
        stunden = sim.betriebsstunden
        sim.schritt()
        self.assertEqual(sim.betriebsstunden, stunden)       # kein weiterer Verschleiss während der Störung
        leise(sim.steuerung, "x/steuerung/reset", "RESET")
        self.assertEqual((sim.stoerung_aktiv, sim.betriebsstunden), (False, 0))
        sim.schritt()
        self.assertEqual((sim.pumpe, sim.filterstatus), ("EIN", "OK"))

    def test_pumpe_aus_kein_verschleiss(self):
        sim = HallenbadSimulation(1, seed=1)
        leise(sim.steuerung, "x/steuerung/pumpe", "AUS")
        for _ in range(100):
            sim.schritt()
        self.assertEqual((sim.betriebsstunden, sim.stoerung_aktiv, sim.filterstatus), (0, False, "AUS"))
        self.assertEqual(sim.alarm, "Hinweis: Pumpe manuell ausgeschaltet.")


class TestTeamnummern(unittest.TestCase):
    def test_teams_1_bis_10(self):
        for nr in range(1, 11):
            self.assertEqual(HallenbadSimulation(nr).team_nr, nr)

    def test_ungueltige_teams(self):
        for nr in (0, 11, "3", None):
            with self.subTest(nr=nr), self.assertRaises(ValueError):
                HallenbadSimulation(nr)


if __name__ == "__main__":
    unittest.main()

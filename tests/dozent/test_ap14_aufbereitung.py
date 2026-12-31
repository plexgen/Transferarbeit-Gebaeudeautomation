"""
AP14.3: Statusmodell der Statusanzeige (dozent/statusanzeige.py; Konzept AP14, Abschnitte 3.2 bis 3.6).

A1  Bereiche: belegte Begrenzungen und abgeleitete Bereiche gegen den Simulator (K-03)
A2  Zahlen, Balken, ausserhalb der Skala, unerwartetes Format (K-04)
A3  Einheiten nur soweit belegt (K-05, F-1, O-2)
A4  LED-Zustände und Filter (K-06)
A5  Alarmstufe aus allen Texten des Simulators (K-07)
A6  abgeleitete Prüfungen an den Grenzen, ohne Doppelmeldung, nicht aus veralteten Werten (K-08, F-4)
A7  Datenstände, 15 s (K-09, F-3)
A8  Bridge-Darstellung nach DPT, Übersetzung, kein KNX-Status (K-10, K-11)
A9  Teamauswahl O-1 und Gesamtaufbereitung mehrerer Teams (K-12)
"""

import datetime
import inspect
import json
import random
import unittest
from types import SimpleNamespace

import _pfad  # noqa: F401 (macht src/ importierbar)

from common import topics
from dozent import statusanzeige as sa
from simulator import hallenbad
from simulator.hallenbad import HallenbadSimulation


def eintrag(wert, zeit_ms=1_000_000, folge=10, quelle="live"):
    return {"wert": wert, "zeit_ms": zeit_ms, "zeit": "2026-12-31T12:00:00.000+01:00", "folge": folge,
            "quelle": quelle, "payload_art": "text"}


class TestA1Bereiche(unittest.TestCase):
    def test_a1_begrenzungen_aus_dem_simulator(self):
        for pfad, name in (("schwimmhalle/temp_wasser", "temp_wasser"), ("schwimmhalle/temp_luft", "temp_luft"),
                           ("schwimmhalle/co2", "co2"), ("schwimmhalle/feuchte", "feuchte"), ("wasser/ph", "ph"),
                           ("wasser/chlor", "chlor")):
            self.assertEqual(sa.MESSWERTE[pfad]["bereich"], tuple(hallenbad.STARTWERT_BEREICHE[name]), pfad)
            self.assertEqual(sa.MESSWERTE[pfad]["bereich_herkunft"], "begrenzung")
        self.assertEqual(sa.MESSWERTE["energie/strom"]["bereich"], (220, 295))
        self.assertEqual(sa.MESSWERTE["energie/waerme"]["bereich"], (450, 550))
        self.assertEqual(sa.MESSWERTE["energie/pv"]["bereich"], (0, 126))
        self.assertIsNone(sa.MESSWERTE["wetter/temp"]["bereich"])
        self.assertIsNone(sa.MESSWERTE["wetter/wind"]["bereich"])
        alle = set(sa.MESSWERTE) | set(sa.ZUSTAENDE) | {sa.ALARM_PFAD}
        self.assertEqual(alle, set(topics.SIMULATOR_MESSWERTE + topics.SIMULATOR_STATUS))

    def test_a1_abgeleitete_bereiche_gegen_den_simulator(self):
        """Alle Kombinationen von Ventilator, Heizung und Pumpe; PV über 24 Stunden mit vielen Zufallswerten."""
        strom, waerme, pv = set(), set(), []
        for ventilator in ("EIN", "AUS"):
            for heizung in ("EIN", "AUS"):
                for pumpe in ("EIN", "AUS"):
                    s = HallenbadSimulation(1, seed=1, jetzt=lambda: datetime.datetime(2026, 12, 31, 12, 0))
                    s.ventilator, s.heizung, s.steuerung_pumpe = ventilator, heizung, pumpe
                    s.schritt()
                    werte = dict(s.messwerte())
                    strom.add(werte["energie/strom"])
                    waerme.add(werte["energie/waerme"])
        self.assertEqual((min(strom), max(strom)), (220, 295))
        self.assertEqual((min(waerme), max(waerme)), (450, 550))
        for minute in range(0, 24 * 60, 5):
            zeit = datetime.datetime(2026, 12, 31, minute // 60, minute % 60)
            for seed in range(40):
                s = HallenbadSimulation(1, seed=seed, jetzt=lambda z=zeit: z)
                s.schritt()
                pv.append(dict(s.messwerte())["energie/pv"])
        self.assertEqual(min(pv), 0)
        self.assertLessEqual(max(pv), 126)
        self.assertGreaterEqual(max(pv), 120)                                  # Bereich wird auch ausgeschöpft

    def test_a1_zufaellige_laeufe_bleiben_in_den_bereichen(self):
        rnd = random.Random(14)
        for _ in range(30):
            s = HallenbadSimulation(1, seed=rnd.randint(0, 10 ** 6))
            for _ in range(200):
                s.ventilator = rnd.choice(("EIN", "AUS"))
                s.heizung = rnd.choice(("EIN", "AUS"))
                s.schritt()
                for pfad, wert in s.messwerte():
                    spez = sa.MESSWERTE.get(pfad)
                    if spez and spez["bereich"]:
                        b = sa.balken(sa.zahl_lesen(str(wert)), spez["bereich"])
                        self.assertIsNone(b["ausserhalb"], (pfad, wert))


class TestA2ZahlenUndBalken(unittest.TestCase):
    def test_a2_zahl_lesen(self):
        for text, erwartet in (("28.4", 28.4), ("700", 700.0), ("-3.5", -3.5), ("0", 0.0), (" 7.2 ", 7.2)):
            self.assertEqual(sa.zahl_lesen(text), erwartet, text)
        for text in ("", "OK", "nan", "inf", "1,5", "EIN", None, "7.2.1", "0x10"):
            self.assertIsNone(sa.zahl_lesen(text), text)

    def test_a2_balken(self):
        self.assertEqual(sa.balken(27, (22, 32)), {"min": 22, "max": 32, "anteil": 0.5, "ausserhalb": None})
        self.assertEqual(sa.balken(22, (22, 32))["anteil"], 0.0)
        self.assertEqual(sa.balken(32, (22, 32))["anteil"], 1.0)
        self.assertEqual(sa.balken(40, (22, 32)), {"min": 22, "max": 32, "anteil": 1.0, "ausserhalb": "ueber"})
        self.assertEqual(sa.balken(10, (22, 32))["ausserhalb"], "unter")
        self.assertIsNone(sa.balken(None, (22, 32)))
        self.assertIsNone(sa.balken(5, None))

    def test_a2_aufbereitung_zeigt_rohtext_und_unerwartet(self):
        roh = {"schwimmhalle/temp_wasser": eintrag("28.40"), "schwimmhalle/co2": eintrag("viel")}
        s = sa._simulator_aufbereiten(roh, None, 1_000_500, True, 0)
        w = s["messwerte"]["schwimmhalle/temp_wasser"]
        self.assertEqual((w["roh"], w["zahl"], w["balken"]["anteil"]), ("28.40", 28.4, 0.64))     # wie gesendet
        c = s["messwerte"]["schwimmhalle/co2"]
        self.assertEqual((c["zahl"], c["balken"], c["unerwartet"]), (None, None, True))
        leer = s["messwerte"]["schwimmhalle/feuchte"]
        self.assertEqual((leer["roh"], leer["datenstand"], leer["unerwartet"]), (None, "keine_daten", False))


class TestA3Einheiten(unittest.TestCase):
    def test_a3_nur_belegte_einheiten(self):
        einheiten = {p: s.get("einheit") for p, s in sa.MESSWERTE.items()}
        self.assertEqual({p: e for p, e in einheiten.items() if e}, {"schwimmhalle/co2": "ppm"})
        self.assertEqual(sa.bridge_darstellung("5.001", None, "45")["einheit"], "%")
        winkel = sa.bridge_darstellung("5.003", None, "90")
        self.assertEqual((winkel["einheit"], winkel["beschriftung"]), (None, "Winkel"))        # O-2
        quelltext = inspect.getsource(sa)
        for verboten in ("°C", "°", "m/s", "km/h", "kW", "mg/l"):
            self.assertNotIn(verboten, quelltext, verboten)
        js = (_pfad.SRC / "web" / "statusanzeige.js").read_text(encoding="utf-8")
        for verboten in ("°C", "°", "m/s", "km/h", "kW", "mg/l"):
            self.assertNotIn(verboten, js, verboten)


class TestA4Leds(unittest.TestCase):
    def test_a4_einaus_regen(self):
        self.assertEqual([sa.led_einaus(t) for t in ("EIN", "AUS", "ein", "AN", "", None)],
                         ["ein", "aus", "unbekannt", "unbekannt", "unbekannt", "keine"])
        self.assertEqual([sa.led_regen(t) for t in ("1", "0", "2", None)], ["ja", "nein", "unbekannt", "keine"])

    def test_a4_filter(self):
        self.assertEqual(sa.filter_lesen("OK (12%)"), ("ok", 12))
        self.assertEqual(sa.filter_lesen("AUS (100%)"), ("aus", 100))
        self.assertEqual(sa.filter_lesen("STÖRUNG (0%)"), ("stoerung", 0))
        for text in ("OK", "OK (101%)", "OK(12%)", "STOERUNG (0%)", "ok (12%)", "OK (-1%)", ""):
            self.assertEqual(sa.filter_lesen(text), ("unbekannt", None), text)
        self.assertEqual(sa.filter_lesen(None), ("keine", None))

    def test_a4_alle_filtertexte_des_simulators(self):
        s = HallenbadSimulation(1, seed=3)
        gesehen = set()
        s.steuerung_pumpe = "AUS"
        s.schritt()
        gesehen.add(sa.filter_lesen(dict(s.messwerte())["wasser/filter"])[0])
        s.steuerung_pumpe = "EIN"
        s.schritt()
        gesehen.add(sa.filter_lesen(dict(s.messwerte())["wasser/filter"])[0])
        s.stoerung_aktiv = True
        s.schritt()
        gesehen.add(sa.filter_lesen(dict(s.messwerte())["wasser/filter"])[0])
        self.assertEqual(gesehen, {"ok", "aus", "stoerung"})

    def test_a4_aufbereitung_mit_lebensdauer(self):
        roh = {"wasser/filter": eintrag("OK (40%)"), "status/heizung": eintrag("vielleicht")}
        z = sa._simulator_aufbereiten(roh, None, 1_000_500, True, 0)["zustaende"]
        self.assertEqual((z["wasser/filter"]["led"], z["wasser/filter"]["lebensdauer"]), ("ok", 40))
        self.assertEqual(z["wasser/filter"]["lebensdauer_balken"]["anteil"], 0.4)
        self.assertEqual((z["status/heizung"]["led"], z["status/heizung"]["roh"]), ("unbekannt", "vielleicht"))
        self.assertEqual(z["wasser/pumpe"]["led"], "keine")


class TestA5Alarmstufe(unittest.TestCase):
    def test_a5_texte_des_simulators(self):
        self.assertEqual(sa.alarmstufe("OK"), "normal")
        self.assertEqual(sa.alarmstufe("CO2 zu hoch (1180 ppm)"), "grenzwert")
        self.assertEqual(sa.alarmstufe("pH-Wert ausserhalb Toleranz (7.91)"), "grenzwert")
        self.assertEqual(sa.alarmstufe("Hinweis: Pumpe manuell ausgeschaltet."), "hinweis")
        self.assertEqual(sa.alarmstufe("ALARM: Umwälzung abgebrochen - Filterdruck-Überwachung ausgelöst!"),
                         "stoerung")
        self.assertEqual(sa.alarmstufe("Etwas anderes"), "unbekannt")
        self.assertEqual(sa.alarmstufe(""), "unbekannt")
        self.assertEqual(sa.alarmstufe(None), "keine")

    def test_a5_echte_texte_aus_dem_simulator(self):
        s = HallenbadSimulation(1, seed=5)
        stufen = set()
        s.co2 = 1500
        s.schritt()
        stufen.add(sa.alarmstufe(dict(s.messwerte())["alarm"]))
        s.steuerung_pumpe = "AUS"
        s.schritt()
        stufen.add(sa.alarmstufe(dict(s.messwerte())["alarm"]))
        s.stoerung_aktiv = True
        s.schritt()
        stufen.add(sa.alarmstufe(dict(s.messwerte())["alarm"]))
        s2 = HallenbadSimulation(2, seed=5)
        s2.ventilator = "EIN"
        s2.co2 = 600
        s2.schritt()
        stufen.add(sa.alarmstufe(dict(s2.messwerte())["alarm"]))
        self.assertEqual(stufen, {"grenzwert", "hinweis", "stoerung", "normal"})

    def test_a5_text_woertlich(self):
        text = "ALARM: Umwälzung abgebrochen - Filterdruck-Überwachung ausgelöst!"
        a = sa._simulator_aufbereiten({"alarm": eintrag(text)}, None, 1_000_100, True, 0)["alarm"]
        self.assertEqual((a["text"], a["stufe"]), (text, "stoerung"))


class TestA6Abgeleitet(unittest.TestCase):
    def test_a6_grenzen(self):
        akt = sa.AKTUELL
        self.assertEqual(sa.abgeleitete_alarme(1000, 7.2, "OK", akt, akt), [])
        self.assertEqual([a["art"] for a in sa.abgeleitete_alarme(1001, 7.2, "OK", akt, akt)], ["co2"])
        self.assertEqual(sa.abgeleitete_alarme(700, 6.8, "OK", akt, akt), [])
        self.assertEqual(sa.abgeleitete_alarme(700, 7.8, "OK", akt, akt), [])
        self.assertEqual([a["art"] for a in sa.abgeleitete_alarme(700, 6.79, "OK", akt, akt)], ["ph"])
        self.assertEqual([a["art"] for a in sa.abgeleitete_alarme(700, 7.81, "OK", akt, akt)], ["ph"])
        beide = sa.abgeleitete_alarme(1500, 7.9, "ALARM: Umwälzung abgebrochen", akt, akt)
        self.assertEqual([(a["art"], a["wert"]) for a in beide], [("co2", 1500), ("ph", 7.9)])

    def test_a6_keine_doppelmeldung(self):
        akt = sa.AKTUELL
        self.assertEqual(sa.abgeleitete_alarme(1180, 7.2, "CO2 zu hoch (1180 ppm)", akt, akt), [])
        self.assertEqual(sa.abgeleitete_alarme(700, 7.9, "pH-Wert ausserhalb Toleranz (7.9)", akt, akt), [])
        # pH-Alarm überschreibt CO2 (Reihenfolge im Simulator): CO2 erscheint abgeleitet
        a = sa.abgeleitete_alarme(1180, 7.9, "pH-Wert ausserhalb Toleranz (7.9)", akt, akt)
        self.assertEqual([x["art"] for x in a], ["co2"])

    def test_a6_nicht_aus_veralteten_werten(self):
        for stand in (sa.VERALTET, sa.VOR_UNTERBRUCH, sa.KEINE_VERBINDUNG, sa.KEINE_DATEN):
            self.assertEqual(sa.abgeleitete_alarme(1500, 7.9, "OK", stand, stand), [], stand)
        self.assertEqual(sa.abgeleitete_alarme(None, None, "OK", sa.AKTUELL, sa.AKTUELL), [])

    def test_a6_in_der_aufbereitung_getrennt_vom_text(self):
        roh = {"alarm": eintrag("pH-Wert ausserhalb Toleranz (7.9)"), "schwimmhalle/co2": eintrag("1180"),
               "wasser/ph": eintrag("7.9")}
        a = sa._simulator_aufbereiten(roh, None, 1_000_100, True, 0)["alarm"]
        self.assertEqual(a["text"], "pH-Wert ausserhalb Toleranz (7.9)")
        self.assertEqual(a["abgeleitet"], [{"art": "co2", "wert": 1180.0, "grenze": "über 1000 ppm"}])

    def test_a6_vergleich_mit_dem_simulator(self):
        """Wo der Simulator einen CO2- oder pH-Alarm meldet, ergibt die Ableitung aus den gesendeten Werten dasselbe."""
        rnd = random.Random(4)
        for _ in range(400):
            s = HallenbadSimulation(1, seed=rnd.randint(0, 10 ** 6))
            s.co2 = rnd.randint(800, 1200)
            s.ph = round(rnd.uniform(6.6, 8.0), 2)
            s.schritt()
            werte = dict(s.messwerte())
            co2, ph = sa.zahl_lesen(str(werte["schwimmhalle/co2"])), sa.zahl_lesen(str(werte["wasser/ph"]))
            abgeleitet = {a["art"] for a in sa.abgeleitete_alarme(co2, ph, None, sa.AKTUELL, sa.AKTUELL)}
            if werte["alarm"].startswith("CO2 zu hoch"):
                self.assertIn("co2", abgeleitet)
            if werte["alarm"].startswith("pH-Wert ausserhalb") and abs(s.ph - ph) < 1e-9:
                self.assertIn("ph", abgeleitet)


class TestA7Datenstand(unittest.TestCase):
    def test_a7_regeln(self):
        e = eintrag("1", zeit_ms=1_000_000, folge=10)
        self.assertEqual(sa.datenstand(e, 1_015_000, True, 0), "aktuell")              # genau 15 s
        self.assertEqual(sa.datenstand(e, 1_015_001, True, 0), "veraltet")
        self.assertEqual(sa.datenstand(e, 1_000_000, True, 10), "vor_unterbruch")
        self.assertEqual(sa.datenstand(e, 1_000_000, True, 9), "aktuell")
        self.assertEqual(sa.datenstand(e, 1_000_000, False, 0), "keine_verbindung")
        self.assertEqual(sa.datenstand(None, 1_000_000, True, 0), "keine_daten")
        self.assertEqual(sa.datenstand(None, 1_000_000, False, 0), "keine_verbindung")
        self.assertEqual(sa.VERALTET_S, 15.0)

    def test_a7_gesamtstand_des_simulators(self):
        roh = {"alarm": eintrag("OK", zeit_ms=1_000_000, folge=5)}
        self.assertEqual(sa._simulator_aufbereiten(roh, None, 1_010_000, True, 0)["datenstand"], "aktuell")
        self.assertEqual(sa._simulator_aufbereiten(roh, None, 1_016_000, True, 0)["datenstand"], "veraltet")
        self.assertEqual(sa._simulator_aufbereiten(roh, None, 1_010_000, True, 5)["datenstand"], "vor_unterbruch")
        self.assertEqual(sa._simulator_aufbereiten({}, None, 1_010_000, True, 0)["datenstand"], "keine_daten")
        self.assertEqual(sa._simulator_aufbereiten(roh, None, 1_010_000, False, 0)["datenstand"], "keine_verbindung")
        g = sa._simulator_aufbereiten({"wasser/ph": eintrag("7.2", quelle="gespeichert")}, None, 1_000_000, True, 0)
        self.assertTrue(g["messwerte"]["wasser/ph"]["gespeichert"])


class TestA8Bridge(unittest.TestCase):
    def test_a8_dpt(self):
        d = sa.bridge_darstellung
        self.assertEqual((d("1.001", None, "ON")["darstellung"], d("1.001", None, "ON")["led"]), ("led", "ein"))
        self.assertEqual(d("1.001", None, "OFF")["led"], "aus")
        self.assertEqual((d("1.001", None, "AN")["darstellung"], d("1.001", None, "AN")["unerwartet"]), ("text", True))
        self.assertEqual(d("1.007", None, "INCREASE")["led"], "binaer")
        self.assertEqual(d("1.008", None, "DOWN")["led"], "binaer")
        self.assertTrue(d("1.008", None, "INCREASE")["unerwartet"])
        self.assertEqual((d("3.007", None, "UP:3")["darstellung"], d("3.007", None, "UP:3")["unerwartet"]),
                         ("text", False))
        p = d("5.001", None, "45")
        self.assertEqual((p["darstellung"], p["balken"]["anteil"], p["einheit"]), ("balken", 0.45, "%"))
        w = d("5.003", None, "90")
        self.assertEqual((w["darstellung"], w["balken"]["anteil"], w["beschriftung"]), ("balken", 0.25, "Winkel"))
        self.assertTrue(d("5.001", None, "viel")["unerwartet"])
        self.assertEqual(d("1.001", None, None)["darstellung"], "keine")

    def test_a8_uebersetzung_ergibt_text(self):
        for dpt, wert in (("1.001", "ON"), ("5.001", "45"), ("1.008", "UP")):
            r = sa.bridge_darstellung(dpt, {"auf": "UP"}, wert)
            self.assertEqual((r["darstellung"], r["unerwartet"]), ("text", False), dpt)

    def test_a8_aufbereitung_mit_mapping(self):
        z = lambda b, t, dpt="1.001", r="knx_zu_mqtt", u=None, a=True: SimpleNamespace(   # noqa: E731
            bezeichnung=b, topic=t, gruppenadresse="1/1/1", dpt=dpt, richtung=r, uebersetzung=u, aktiv=a)
        konfig = SimpleNamespace(name="Licht", zuordnungen=[z("Büro", "Licht/Buero"), z("Dimmer", "Licht/Dim", "5.001"),
                                                            z("Schalten", "Licht/Schalten", r="mqtt_zu_knx")])
        eintraege = [{"topic": "Licht/Buero", "wert": "ON", "quelle": "live", "zeit": "z", "veraltet": None},
                     {"topic": "Licht/Schalten", "wert": "ON", "quelle": "live", "zeit": "z", "veraltet": None},
                     {"topic": "Fremd/Topic", "wert": "1", "quelle": "gespeichert", "zeit": "z",
                      "veraltet": "nicht_bestaetigt"}]
        b = sa._bridge_aufbereiten({"status": "online", "quelle": "live", "zeit": "z"}, eintraege, konfig, 3, None)
        self.assertEqual([(w["bezeichnung"], w["darstellung"], w["veraltet"]) for w in b["werte"]],
                         [("Büro", "led", None), ("Dimmer", "keine", None)])
        self.assertEqual([a["topic"] for a in b["ausserhalb_mapping"]], ["Fremd/Topic"])      # nur sendend zählt nicht
        self.assertEqual((b["status"], b["mapping"]), ("online", {"name": "Licht", "version": 3}))
        ohne = sa._bridge_aufbereiten(None, [], None, None, None)
        self.assertEqual((ohne["status"], ohne["werte"], ohne["mapping"]), ("unbekannt", [], None))

    def test_a8_f3_paar_auf_demselben_topic(self):
        """Befund R-2: sendende Zuordnung vor der meldenden auf demselben Topic (config/test/mehrteam_v3_team1.json)."""
        z = lambda b, ga, r: SimpleNamespace(bezeichnung=b, topic="Beleuchtung/Buero", gruppenadresse=ga,  # noqa: E731
                                             dpt="1.001", richtung=r, uebersetzung=None, aktiv=True)
        for reihenfolge in ((z("Schalten", "0/0/1", "mqtt_zu_knx"), z("Status", "0/0/2", "knx_zu_mqtt")),
                            (z("Status", "0/0/2", "knx_zu_mqtt"), z("Schalten", "0/0/1", "mqtt_zu_knx"))):
            konfig = SimpleNamespace(name="F3", zuordnungen=list(reihenfolge))
            e = [{"topic": "Beleuchtung/Buero", "wert": "ON", "quelle": "live", "zeit": "z", "veraltet": None}]
            b = sa._bridge_aufbereiten(None, e, konfig, 1, None)
            self.assertEqual([(w["bezeichnung"], w["led"], w["roh"]) for w in b["werte"]], [("Status", "ein", "ON")])
            self.assertEqual(b["ausserhalb_mapping"], [])

    def test_a8_kein_knx_status(self):
        b = sa._bridge_aufbereiten({"status": "online", "quelle": "live", "zeit": "z"}, [], None, None, None)
        self.assertFalse([k for k in json.dumps(b).lower().split('"') if "knx" in k])


class TestA9Teams(unittest.TestCase):
    def schnapp(self, mit_daten=()):
        teams = {t: {"simulator": {}, "simulator_online": None, "simulator_zaehler": {}, "bridge": None,
                     "zustaende": []} for t in range(1, 11)}
        for t in mit_daten:
            teams[t]["simulator"] = {"wasser/ph": eintrag("7.2", zeit_ms=1_000_000, folge=20 + t)}
        return {"monitor": {"zustand": "verbunden", "basis": "B", "abonniert": True, "verbunden": True,
                            "verbunden_folge": 0}, "jetzt_ms": 1_001_000, "teams": teams}

    def test_a9_o1(self):
        self.assertEqual(sa.team_anzeigen(True, False), (True, None))
        self.assertEqual(sa.team_anzeigen(True, True), (True, None))
        self.assertEqual(sa.team_anzeigen(False, True), (True, "nicht konfiguriert – Daten empfangen"))
        self.assertEqual(sa.team_anzeigen(False, False), (False, None))

    def test_a9_auswahl_und_reihenfolge(self):
        teams_db = {t: {"name": f"Team {t}", "aktiv": t in (1, 2)} for t in range(1, 11)}
        d = sa.teams_aufbereiten(self.schnapp(mit_daten=(2, 7)), teams_db, {}, {1: "laeuft", 2: "gestoppt"})
        self.assertEqual([t["nummer"] for t in d["teams"]], [1, 2, 7])
        t1, t2, t7 = d["teams"]
        self.assertEqual((t1["daten_empfangen"], t1["hinweis"], t1["simulator"]["datenstand"]),
                         (False, None, "keine_daten"))
        self.assertEqual((t2["prozess"], t2["simulator"]["datenstand"]), ("gestoppt", "aktuell"))
        self.assertEqual((t7["hinweis"], t7["aktiv"]), ("nicht konfiguriert – Daten empfangen", False))
        self.assertEqual(d["veraltet_s"], 15.0)
        json.dumps(d)

    def test_a9_zehn_teams(self):
        teams_db = {t: {"name": f"Team {t}", "aktiv": True} for t in range(1, 11)}
        d = sa.teams_aufbereiten(self.schnapp(mit_daten=range(1, 11)), teams_db, {}, None)
        self.assertEqual(len(d["teams"]), 10)
        self.assertTrue(all(t["prozess"] is None for t in d["teams"]))
        self.assertEqual(len({t["simulator"]["messwerte"]["wasser/ph"]["roh"] for t in d["teams"]}), 1)


if __name__ == "__main__":
    unittest.main()

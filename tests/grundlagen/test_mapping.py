import inspect
import random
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


class TestKeineEingebautenVorgaben(unittest.TestCase):
    """
    AP7.1 C1 (F10, O-6): keine eingebauten Gruppenadressen oder Topics mehr; P7 aufgehoben.
    Die Adressen und Topics der Original-Bridge (ETS-Testanlage) sind gewöhnliche Werte.
    Sie werden aus der Originaldatei gelesen (nur lesend), nicht im Test fest hinterlegt.
    """

    @classmethod
    def setUpClass(cls):
        quelle = _pfad.original_lesen(_pfad.ORIGINAL_BRIDGE)
        cls.gas = sorted(set(re.findall(r'^GA_\w+ = "(\d+/\d+/\d+)"', quelle, re.M)))
        cls.topics = sorted(set(re.findall(r'f"\{MQTT_BASE\}/(.+?)/(?:set|status)"', quelle)))

    def test_original_werte_gefunden(self):
        # Voraussetzung der folgenden Tests: die Werte der Testanlage wurden gelesen
        self.assertEqual(self.gas, sorted(f"0/0/{i}" for i in range(1, 16)))
        self.assertEqual(len(self.topics), 13)

    def test_adressen_der_testanlage_erlaubt(self):
        for ga in self.gas:
            with self.subTest(ga=ga):
                self.assertEqual(mapping.pruefe_konfiguration(konfig(z(gruppenadresse=ga))), [])

    def test_topics_der_original_bridge_erlaubt(self):
        for topic in self.topics:
            with self.subTest(topic=topic):
                self.assertEqual(mapping.pruefe_konfiguration(konfig(z(topic=topic))), [])
        # alle Original-Topics und -Adressen gemeinsam in einer Konfiguration
        zuordnungen = [z(bezeichnung=f"Original {i}", topic=t, gruppenadresse=ga)
                       for i, (t, ga) in enumerate(zip(self.topics, self.gas), start=1)]
        self.assertIs(mapping.validiere(konfig(*zuordnungen)).zuordnungen[0], zuordnungen[0])

    def test_schnittstelle_ohne_eingebaute_pruefen(self):
        self.assertFalse(hasattr(mapping, "EINGEBAUTE_GA"))
        self.assertFalse(hasattr(mapping, "EINGEBAUTE_TOPICS"))
        for funktion in (mapping.pruefe_konfiguration, mapping.validiere):
            with self.subTest(funktion=funktion.__name__):
                self.assertEqual(list(inspect.signature(funktion).parameters), ["konfig"])
                with self.assertRaises(TypeError):
                    funktion(konfig(z()), eingebaute_pruefen=False)

    def test_allgemeine_regeln_gelten_auch_fuer_diese_werte(self):
        # gleiche GA mit anderem DPT (R-G1) bleibt ein Fehler
        fehler = mapping.pruefe_konfiguration(konfig(
            z(gruppenadresse="0/0/5"), z(bezeichnung="Zwei", topic="A/B", gruppenadresse="0/0/5", dpt="5.001")))
        self.assertIn("widersprüchlich", " ".join(fehler))
        # zwei bidirektionale Zuordnungen auf demselben Topic bleiben ein Fehler (seit C2: R-T4)
        t = self.topics[0]
        fehler = mapping.pruefe_konfiguration(konfig(
            z(topic=t, gruppenadresse="0/0/1"), z(bezeichnung="Zwei", topic=t, gruppenadresse="0/0/2")))
        self.assertIn("wird bereits von Zuordnung 1 verwendet", " ".join(fehler))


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


# ======================================================================
# AP7.1 C2: richtungsabhängige Topic-Regeln R-T1–R-T4, Hinweis H1, Nachweise A1 und A4
# (AP7.0c, Kapitel 3.1, 3.5, 3.6)
# ======================================================================

T = "Licht/Buero/EIN_AUS"


def schalten(**k):
    """nur sendende Zuordnung (Schalt-GA)"""
    return z(**{"bezeichnung": "Büro schalten", "topic": T, "gruppenadresse": "1/0/1", "richtung": "mqtt_zu_knx",
                **k})


def status(**k):
    """nur meldende Zuordnung (Status-GA)"""
    return z(**{"bezeichnung": "Büro Status", "topic": T, "gruppenadresse": "1/1/1", "richtung": "knx_zu_mqtt",
                **k})


def bidi(**k):
    return z(**{"bezeichnung": "Büro bidirektional", "topic": T, "gruppenadresse": "1/0/2", "richtung": "bidirektional",
                **k})


MEHRDEUTIG = {"EIN": "ON", "AN": "ON"}    # E16: nur bei mqtt_zu_knx erlaubt

# A4: die sieben ungültigen F3-Fälle (AP7.0c, 3.5) mit erwartetem Teil der Fehlermeldung
A4_FAELLE = [
    ("verschiedener DPT", [schalten(), status(dpt="5.001")], "müssen denselben DPT haben"),
    ("zwei sendende", [schalten(), schalten(bezeichnung="Büro schalten 2", gruppenadresse="1/0/3")],
     "hat bereits eine sendende Zuordnung (Nr. 1)"),
    ("zwei meldende", [status(), status(bezeichnung="Büro Status 2", gruppenadresse="1/1/2")],
     "hat bereits eine meldende Zuordnung (Nr. 1)"),
    ("bidirektional + mqtt_zu_knx", [bidi(), schalten()], "bidirektionale Zuordnung belegt ihr Topic allein"),
    ("bidirektional + knx_zu_mqtt", [bidi(), status()], "bidirektionale Zuordnung belegt ihr Topic allein"),
    ("drei Zuordnungen auf einem Topic",
     [schalten(), status(), status(bezeichnung="Büro Status 2", gruppenadresse="1/1/2")],
     "hat bereits eine meldende Zuordnung (Nr. 2)"),
    ("E16-Verstoss in der meldenden Zuordnung", [schalten(), status(uebersetzung=MEHRDEUTIG)],
     "Rückrichtung KNX→MQTT wäre nicht eindeutig"),
]


class TestTopicRegeln(unittest.TestCase):
    def fehler(self, *zuordnungen):
        return " ".join(mapping.pruefe_konfiguration(konfig(*zuordnungen)))

    def test_f3_paar_erlaubt(self):
        # R-T3: Schalt-GA und Status-GA auf demselben Topic, gleicher DPT, verschiedene GA
        k = konfig(schalten(), status())
        self.assertEqual(mapping.pruefe_konfiguration(k), [])
        self.assertIs(mapping.validiere(k), k)
        # Reihenfolge egal; gleiche GA ebenfalls erlaubt
        self.assertEqual(mapping.pruefe_konfiguration(konfig(status(), schalten())), [])
        self.assertEqual(mapping.pruefe_konfiguration(konfig(schalten(), status(gruppenadresse="1/0/1"))), [])

    def test_f3_paar_alle_dpt(self):
        for dpt in ("1.001", "1.007", "1.008", "3.007", "5.001", "5.003"):
            with self.subTest(dpt=dpt):
                self.assertEqual(mapping.pruefe_konfiguration(konfig(schalten(dpt=dpt), status(dpt=dpt))), [])

    def test_a4_ungueltige_f3_faelle(self):
        for name, zuordnungen, teil in A4_FAELLE:
            with self.subTest(fall=name):
                fehler = mapping.pruefe_konfiguration(konfig(*zuordnungen))
                self.assertEqual(len(fehler), 1, fehler)
                self.assertIn(teil, fehler[0])
                with self.assertRaises(ValidierungsFehler):
                    mapping.validiere(konfig(*zuordnungen))

    def test_meldetexte_mit_nummer_und_rolle(self):
        self.assertEqual(mapping.pruefe_konfiguration(konfig(schalten(), schalten(bezeichnung="Zwei", gruppenadresse="1/0/3"))),
                         [f"Zuordnung 2 «Zwei»: Topic «{T}» hat bereits eine sendende Zuordnung (Nr. 1)."])
        self.assertEqual(mapping.pruefe_konfiguration(konfig(status(), status(bezeichnung="Zwei", gruppenadresse="1/1/2"))),
                         [f"Zuordnung 2 «Zwei»: Topic «{T}» hat bereits eine meldende Zuordnung (Nr. 1)."])
        self.assertEqual(mapping.pruefe_konfiguration(konfig(schalten(), status(dpt="5.001"))),
                         [f"Zuordnung 2 «Büro Status»: Topic «{T}»: Die sendende Zuordnung (Nr. 1, DPT 1.001) und die "
                          f"meldende Zuordnung (Nr. 2, DPT 5.001) müssen denselben DPT haben."])
        self.assertEqual(mapping.pruefe_konfiguration(konfig(schalten(), bidi())),
                         [f"Zuordnung 2 «Büro bidirektional»: Topic «{T}» wird bereits von Zuordnung 1 verwendet; eine "
                          f"bidirektionale Zuordnung belegt ihr Topic allein (sendend und meldend)."])

    def test_r_t4_beide_reihenfolgen_und_zwei_bidirektionale(self):
        for zuordnungen in ([bidi(), schalten()], [schalten(), bidi()], [bidi(), status()], [status(), bidi()],
                            [bidi(), bidi(bezeichnung="Zwei")]):
            with self.subTest(richtungen=[x.richtung for x in zuordnungen]):
                self.assertIn("bidirektionale Zuordnung belegt ihr Topic allein", self.fehler(*zuordnungen))

    def test_jede_ueberzaehlige_zuordnung_einzeln_gemeldet(self):
        fehler = mapping.pruefe_konfiguration(konfig(
            schalten(), status(), schalten(bezeichnung="S2", gruppenadresse="1/0/3"),
            status(bezeichnung="M2", gruppenadresse="1/1/2"), bidi()))
        self.assertEqual([f.split(":")[0] for f in fehler],
                         ["Zuordnung 3 «S2»", "Zuordnung 4 «M2»", "Zuordnung 5 «Büro bidirektional»"])

    def test_inaktive_zuordnungen_nicht_beruecksichtigt(self):
        self.assertEqual(mapping.pruefe_konfiguration(konfig(
            schalten(), status(), schalten(bezeichnung="S2", gruppenadresse="1/0/3", aktiv=False),
            bidi(aktiv=False), status(bezeichnung="M2", dpt="5.001", gruppenadresse="1/1/2", aktiv=False))), [])

    def test_einzeln_ungueltige_zuordnung_belegt_kein_topic(self):
        # wie bisher: eine Zuordnung mit Einzelfehler nimmt nicht an der Topic-Prüfung teil
        fehler = mapping.pruefe_konfiguration(konfig(schalten(gruppenadresse="40/0/0"),
                                                     schalten(bezeichnung="S2", gruppenadresse="1/0/3"), status()))
        self.assertEqual(len(fehler), 1)
        self.assertIn("Hauptgruppe", fehler[0])

    def test_verschiedene_topics_unabhaengig(self):
        self.assertEqual(mapping.pruefe_konfiguration(konfig(
            schalten(), status(), bidi(topic="Licht/Flur"), schalten(bezeichnung="S2", topic="Licht/Gang",
                                                                     gruppenadresse="1/0/3"))), [])

    def test_uebrige_regeln_unveraendert_im_f3_paar(self):
        # R-G1 gleiche GA nur mit gleichem DPT gilt auch topicübergreifend; Bezeichnungen eindeutig
        self.assertIn("widersprüchlich", self.fehler(schalten(), status(),
                                                     z(bezeichnung="Anders", topic="X/Y", gruppenadresse="1/1/1",
                                                       dpt="5.001")))
        self.assertIn("bereits bei Zuordnung 1 vergeben", self.fehler(schalten(), status(bezeichnung="büro schalten")))
        # E16 in der sendenden Zuordnung bleibt erlaubt
        self.assertEqual(mapping.pruefe_konfiguration(konfig(schalten(uebersetzung=MEHRDEUTIG), status())), [])


class TestHinweise(unittest.TestCase):
    """H1 (F-B): F3-Paar mit unterschiedlichen Übersetzungen ist ein Hinweis, kein Fehler."""

    UE = {"EIN": "ON", "AUS": "OFF"}

    def test_schnittstelle(self):
        self.assertEqual(list(inspect.signature(mapping.hinweise).parameters), ["konfig"])
        self.assertEqual(mapping.hinweise(konfig(schalten(), status())), [])

    def test_unterschiedliche_tabellen(self):
        k = konfig(schalten(uebersetzung=self.UE), status(uebersetzung={"AN": "ON", "AUS": "OFF"}))
        self.assertEqual(mapping.pruefe_konfiguration(k), [])               # gültig
        self.assertEqual(mapping.hinweise(k), [
            f"Hinweis: Topic «{T}»: F3-Paar aus sendender Zuordnung 1 «Büro schalten» und meldender Zuordnung 2 "
            f"«Büro Status» – die Übersetzungstabellen sind unterschiedlich. Die Konfiguration ist gültig; bitte "
            f"prüfen, ob das beabsichtigt ist."])

    def test_nur_eine_hat_uebersetzung(self):
        for k, welche in ((konfig(schalten(uebersetzung=self.UE), status()), "nur die sendende"),
                          (konfig(schalten(), status(uebersetzung=self.UE)), "nur die meldende"),
                          (konfig(status(uebersetzung=self.UE), schalten()), "nur die meldende")):
            with self.subTest(welche=welche):
                self.assertEqual(mapping.pruefe_konfiguration(k), [])
                h = mapping.hinweise(k)
                self.assertEqual(len(h), 1)
                self.assertIn(f"{welche} Zuordnung hat eine Übersetzung", h[0])

    def test_keine_hinweise(self):
        faelle = [konfig(schalten(uebersetzung=self.UE), status(uebersetzung=dict(self.UE))),   # gleiche Tabelle
                  konfig(z()), konfig(bidi(uebersetzung=self.UE)),                              # kein F3-Paar
                  konfig(schalten(uebersetzung=self.UE), status(aktiv=False)),                  # inaktiv
                  konfig(schalten(uebersetzung=self.UE), status(dpt="5.001")),                  # Fehler R-T3
                  konfig(schalten(uebersetzung=self.UE), status(),                              # drei auf dem Topic
                         status(bezeichnung="M2", gruppenadresse="1/1/2"))]
        for k in faelle:
            with self.subTest(k=[(x.richtung, x.aktiv) for x in k.zuordnungen]):
                self.assertEqual(mapping.hinweise(k), [])

    def test_mehrere_paare(self):
        k = konfig(schalten(uebersetzung=self.UE), status(),
                   schalten(bezeichnung="Flur schalten", topic="Licht/Flur", gruppenadresse="1/0/5"),
                   status(bezeichnung="Flur Status", topic="Licht/Flur", gruppenadresse="1/1/5", uebersetzung=self.UE))
        h = mapping.hinweise(k)
        self.assertEqual(len(h), 2)
        self.assertIn(f"«{T}»", h[0])
        self.assertIn("«Licht/Flur»", h[1])

    def test_hinweise_veraendern_pruefung_nicht(self):
        k = konfig(schalten(uebersetzung=self.UE), status())
        vorher = mapping.pruefe_konfiguration(k)
        mapping.hinweise(k)
        self.assertEqual(mapping.pruefe_konfiguration(k), vorher)
        self.assertIs(mapping.validiere(k), k)


# ----------------------------------------------------------------------
# A1: Differenzialtest alt ⇒ neu
# ----------------------------------------------------------------------

def _p7_werte():
    """P7-Werte des Stands ece9700 – wie dort aus der Original-Bridge (nur lesend)."""
    quelle = _pfad.original_lesen(_pfad.ORIGINAL_BRIDGE)
    return (set(re.findall(r'^GA_\w+ = "(\d+/\d+/\d+)"', quelle, re.M)),
            set(re.findall(r'f"\{MQTT_BASE\}/(.+?)/(?:set|status)"', quelle)))


def alte_pruefung(k, p7_ga, p7_topics):
    """
    Nachbildung von common.mapping.pruefe_konfiguration im Stand ece9700 (vor AP7.1) als Referenz:
    Topics unter aktiven Zuordnungen pauschal eindeutig, P7 aktiv. pruefe_zuordnung ist seither unverändert.
    """
    fehler = []
    if not isinstance(k.name, str) or not k.name.strip():
        fehler.append("Name der Konfiguration fehlt.")
    elif len(k.name) > mapping.MAX_NAME:
        fehler.append("Name zu lang.")
    if k.team is not None:
        try:
            mapping.topics.pruefe_team(k.team)
        except mapping.topics.TopicFehler as e:
            fehler.append(str(e))
    bezeichnungen, topic_von, ga_dpt = {}, {}, {}
    for nr, x in enumerate(k.zuordnungen, start=1):
        einzel = mapping.pruefe_zuordnung(x, nr)
        fehler += einzel
        if isinstance(x.bezeichnung, str) and x.bezeichnung.strip():
            s = x.bezeichnung.strip().casefold()
            if s in bezeichnungen:
                fehler.append(f"ALT-BEZEICHNUNG {nr}")
            else:
                bezeichnungen[s] = nr
        if einzel or not x.aktiv:
            continue
        ga = mapping.pruefe_gruppenadresse(x.gruppenadresse)
        if x.topic in topic_von:
            fehler.append(("ALT-TOPIC", x.topic))
        else:
            topic_von[x.topic] = nr
        if ga in ga_dpt and ga_dpt[ga][0] != x.dpt:
            fehler.append(f"ALT-GA-DPT {nr}")
        else:
            ga_dpt.setdefault(ga, (x.dpt, nr))
        if ga in p7_ga:
            fehler.append(("ALT-P7", ga))
        if x.topic in p7_topics:
            fehler.append(("ALT-P7", x.topic))
    return fehler


def ist_regelkonformes_f3_paar(k, topic):
    aktive = [x for nr, x in enumerate(k.zuordnungen, 1)
              if x.aktiv and x.topic == topic and not mapping.pruefe_zuordnung(x, nr)]
    richtungen = sorted(x.richtung for x in aktive)
    return richtungen == ["knx_zu_mqtt", "mqtt_zu_knx"] and aktive[0].dpt == aktive[1].dpt


class TestA1Differenzialtest(unittest.TestCase):
    STARTWERT = 20261124
    ANZAHL = 2000
    TOPICS = ("Licht/Buero", "Licht/Flur", "Storen/Sued")
    GA_DPT = {"1/0/1": "1.001", "1/1/1": "1.001", "1/0/2": "1.001", "2/0/1": "1.008", "2/0/2": "1.007",
              "3/0/1": "5.001", "3/0/2": "5.003", "4/0/1": "3.007"}
    UEBERSETZUNGEN = {"1.001": [{"EIN": "ON", "AUS": "OFF"}, {"AN": "ON", "AUS": "OFF"}, MEHRDEUTIG],
                      "1.008": [{"HOCH": "UP", "RUNTER": "DOWN"}], "5.001": [{"VOLL": "100"}]}

    @classmethod
    def setUpClass(cls):
        cls.p7_ga, cls.p7_topics = _p7_werte()

    def zuordnung(self, rnd, n, topic=None, ga=None, richtung=None):
        p7_topics, p7_gas = sorted(self.p7_topics)[:2], ["0/0/1", "0/0/5"]
        if ga is None:                                   # Adressen der Testanlage selten (F10-Fälle)
            ga = rnd.choice(p7_gas) if rnd.random() < 0.08 else rnd.choice(list(self.GA_DPT))
        if topic is None:
            topic = rnd.choice(p7_topics) if rnd.random() < 0.08 else rnd.choice(self.TOPICS)
        dpt = self.GA_DPT.get(ga, "1.001") if rnd.random() < 0.9 else rnd.choice(
            ("1.001", "1.007", "1.008", "3.007", "5.001", "5.003"))
        ue = None
        if dpt in self.UEBERSETZUNGEN and rnd.random() < 0.3:
            ue = dict(rnd.choice(self.UEBERSETZUNGEN[dpt]))
        return Zuordnung(
            bezeichnung=f"Z{n}" if rnd.random() < 0.95 else "Z0",
            topic=topic, gruppenadresse=ga if rnd.random() < 0.97 else "40/0/0",
            dpt=dpt, richtung=richtung or rnd.choice(mapping.RICHTUNGEN), uebersetzung=ue,
            aktiv=rnd.random() < 0.85)

    def erzeuge(self, rnd, i):
        zuordnungen = [self.zuordnung(rnd, n) for n in range(rnd.randint(1, 6))]
        if rnd.random() < 0.35:
            # gezielt ein mögliches F3-Paar (Schalt- und Status-GA, je nach Zufall gleicher oder anderer DPT)
            topic, ga = rnd.choice(self.TOPICS), rnd.choice(["1/0/1", "2/0/1", "3/0/1"])
            status_ga = {"1/0/1": "1/1/1", "2/0/1": "2/0/1", "3/0/1": "3/0/1"}[ga]
            for richtung, g in (("mqtt_zu_knx", ga), ("knx_zu_mqtt", status_ga)):
                zuordnungen.insert(rnd.randint(0, len(zuordnungen)),
                                   self.zuordnung(rnd, len(zuordnungen) + 10, topic, g, richtung))
        return MappingKonfiguration(name=f"K{i}", team=rnd.choice((None, 1, 5, 10)), zuordnungen=zuordnungen)

    def test_alt_gueltig_folgt_neu_gueltig(self):
        rnd = random.Random(self.STARTWERT)
        zaehler = {"alt_gueltig": 0, "neu_gueltig": 0, "gelockert_f3": 0, "gelockert_f10": 0, "beide_ungueltig": 0}
        for i in range(self.ANZAHL):
            k = self.erzeuge(rnd, i)
            alt = alte_pruefung(k, self.p7_ga, self.p7_topics)
            neu = mapping.pruefe_konfiguration(k)
            if not alt:
                zaehler["alt_gueltig"] += 1
                self.assertEqual(neu, [], f"Konfiguration {i}: alt gültig, neu ungültig: {neu} – {k}")
            if not neu:
                zaehler["neu_gueltig"] += 1
            if neu and alt:
                zaehler["beide_ungueltig"] += 1
            if not neu and alt:
                # nur die beschlossenen Lockerungen: F3-Paar (R-T3) und F10 (P7 entfällt)
                for f in alt:
                    with self.subTest(konfiguration=i, alter_fehler=f):
                        self.assertIsInstance(f, tuple, f"nicht erklärbarer Unterschied: {f} – {k}")
                        art, wert = f
                        if art == "ALT-TOPIC":
                            self.assertTrue(ist_regelkonformes_f3_paar(k, wert), f"{wert} – {k}")
                            zaehler["gelockert_f3"] += 1
                        else:
                            self.assertEqual(art, "ALT-P7")
                            zaehler["gelockert_f10"] += 1
        self.assertGreaterEqual(self.ANZAHL, 1000)
        # Aussagekraft: alle Fälle kommen in der erzeugten Menge tatsächlich vor
        for schluessel in zaehler:
            with self.subTest(zaehler=schluessel):
                self.assertGreater(zaehler[schluessel], 50, zaehler)


if __name__ == "__main__":
    unittest.main()

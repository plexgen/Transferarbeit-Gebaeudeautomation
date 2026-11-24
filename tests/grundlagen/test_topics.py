import hashlib
import re
import unittest

import _pfad
from common import topics
from common.topics import TopicFehler


class TestTeamnummern(unittest.TestCase):
    def test_teams_1_bis_10_gueltig(self):
        for nr in range(1, 11):
            self.assertEqual(topics.pruefe_team(nr), nr)
            self.assertEqual(topics.team_segment(nr), f"team{nr}")
            self.assertEqual(topics.team_aus_segment(f"team{nr}"), nr)

    def test_ungueltige_teamnummern(self):
        for nr in (0, 11, -1, 100, "3", 3.0, True, None):
            with self.subTest(nr=nr), self.assertRaises(TopicFehler):
                topics.pruefe_team(nr)

    def test_team_aus_segment_ungueltig(self):
        for s in ("team0", "team11", "team01", "Team3", "team", "teamx", "3", None):
            self.assertIsNone(topics.team_aus_segment(s), s)

    def test_praefix(self):
        self.assertEqual(topics.team_praefix(3), "B-TGA-23-T-a/team3")
        self.assertEqual(topics.team_praefix(10, "Kurs"), "Kurs/team10")

    def test_ungueltige_basis(self):
        for b in ("", " ", "a/b", "a+", "#", " B", "$SYS"):
            with self.subTest(b=b), self.assertRaises(TopicFehler):
                topics.pruefe_basis(b)


class TestRelativeTopics(unittest.TestCase):
    def test_gueltige_topics(self):
        for t in ("Beleuchtung/Erdgeschoss/Buero/EIN_AUS", "Licht/Küche", "Teamraum/Licht", "a"):
            self.assertEqual(topics.pruefe_relatives_topic(t), t)

    def test_ungueltige_topics(self):
        faelle = {
            "": "fehlt", " ": "fehlt", None: "fehlt",
            "/a": "beginnen", "a/": "enden", "a//b": "leeres Segment",
            "a/+/b": "Platzhalter", "a/#": "Platzhalter", "$SYS/x": "«$»",
            "team3/x": "relativ", "hallenbad/x": "reserviert", "simulator/x": "reserviert",
            "bridge/x": "reserviert", "a/set": "/set", "a/status": "/status",
            " a": "Leerzeichen", "a /b": "Leerzeichen", "a\x00b": "Nullzeichen",
        }
        for t, teil in faelle.items():
            with self.subTest(t=t):
                with self.assertRaises(TopicFehler) as cm:
                    topics.pruefe_relatives_topic(t)
                self.assertIn(teil, str(cm.exception))

    def test_set_und_status_getrennt(self):
        self.assertEqual(topics.set_topic(3, "Licht/Kueche"), "B-TGA-23-T-a/team3/Licht/Kueche/set")
        self.assertEqual(topics.status_topic(3, "Licht/Kueche"), "B-TGA-23-T-a/team3/Licht/Kueche/status")

    def test_ungueltiges_team_in_topic(self):
        with self.assertRaises(TopicFehler):
            topics.set_topic(11, "Licht")


class TestSimulatorTopicsUnveraendert(unittest.TestCase):
    """E7.1: Die bestehenden Simulator-Topics entsprechen exakt dem Original."""

    @classmethod
    def setUpClass(cls):
        cls.quelle = _pfad.original_lesen(_pfad.ORIGINAL_SIMULATOR)

    def test_praefix_wie_original(self):
        self.assertIn('PREFIX = f"B-TGA-23-T-a/team{team_nr}/hallenbad"', self.quelle)
        for nr in range(1, 11):
            self.assertEqual(topics.simulator_praefix(nr), f"B-TGA-23-T-a/team{nr}/hallenbad")

    def test_publizierte_topics_wie_original(self):
        original = set(re.findall(r'client\.publish\(f"\{PREFIX\}/([^"]+)"', self.quelle))
        self.assertEqual(original, set(topics.SIMULATOR_MESSWERTE + topics.SIMULATOR_STATUS))

    def test_steuer_topics_wie_original(self):
        original = set(re.findall(r'msg\.topic\.endswith\("(steuerung/[^"]+)"\)', self.quelle))
        self.assertIn('client.subscribe(f"{PREFIX}/steuerung/#")', self.quelle)
        self.assertEqual(original, set(topics.SIMULATOR_STEUERUNG))

    def test_simulator_topic(self):
        self.assertEqual(topics.simulator_topic(2, "wasser/ph"), "B-TGA-23-T-a/team2/hallenbad/wasser/ph")
        with self.assertRaises(TopicFehler):
            topics.simulator_topic(2, "wasser/neu")


class TestZerlegen(unittest.TestCase):
    """Die Dozenten-Anwendung muss beide Topic-Strukturen erkennen (E7.1)."""

    def test_arten(self):
        b = "B-TGA-23-T-a"
        faelle = {
            f"{b}/team3/hallenbad/wasser/ph": (3, "simulator", "wasser/ph"),
            f"{b}/team3/hallenbad/steuerung/pumpe": (3, "simulator", "steuerung/pumpe"),
            f"{b}/team3/hallenbad/status/heizung": (3, "simulator", "status/heizung"),
            f"{b}/team10/simulator/status": (10, "online", "simulator"),
            f"{b}/team1/bridge/status": (1, "online", "bridge"),
            f"{b}/team4/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/set": (4, "bridge_set", "Beleuchtung/Erdgeschoss/Buero/EIN_AUS"),
            f"{b}/team4/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/status": (4, "bridge_status", "Beleuchtung/Erdgeschoss/Buero/EIN_AUS"),
            f"{b}/team5/irgendwas": (5, "sonstiges", "irgendwas"),
        }
        for topic, (team, art, pfad) in faelle.items():
            with self.subTest(topic=topic):
                info = topics.zerlege(topic)
                self.assertEqual((info.team, info.art, info.pfad), (team, art, pfad))

    def test_fremde_topics(self):
        for t in ("andere/team3/x", "B-TGA-23-T-a/team11/x", "B-TGA-23-T-a/team3", "B-TGA-23-T-a/lehrer/x", None):
            self.assertIsNone(topics.zerlege(t), t)

    def test_abos(self):
        self.assertEqual(topics.abo_alle_teams(), "B-TGA-23-T-a/+/#")
        self.assertEqual(topics.abo_team(7), "B-TGA-23-T-a/team7/#")

    def test_online_topic(self):
        self.assertEqual(topics.online_topic(3, "simulator"), "B-TGA-23-T-a/team3/simulator/status")
        with self.assertRaises(TopicFehler):
            topics.online_topic(3, "hallenbad")


class TestClientIds(unittest.TestCase):
    def test_eindeutig_fuer_alle_teams(self):
        ids = {topics.client_id("dozent")}
        for nr in range(1, 11):
            ids.add(topics.client_id("sim", nr))
            ids.add(topics.client_id("bridge", nr))
        self.assertEqual(len(ids), 21)
        self.assertEqual(topics.client_id("bridge", 3), "B-TGA-23-T-a-team3-bridge")
        self.assertEqual(topics.client_id("dozent"), "B-TGA-23-T-a-dozent")

    def test_ungueltige_client_ids(self):
        for args in (("sim", None), ("bridge", 11), ("dozent", 1), ("lehrer", 1)):
            with self.subTest(args=args), self.assertRaises(TopicFehler):
                topics.client_id(*args)
        with self.assertRaises(TopicFehler):
            topics.client_id("sim", 1, zusatz="a b")


# Sehr lange, noch gültige Basis: Zusammen mit dem kürzesten relativen Topic ergibt sie
# ein Statustopic von genau MAX_TOPIC_BYTES Bytes (Grenze laut MQTT-Spezifikation).
_LANGER_ZUSATZ = len("/team10/x/status")
LANGE_BASIS = "B" * (topics.MAX_TOPIC_BYTES - _LANGER_ZUSATZ)

# Kurze, mittlere und sehr lange gültige Basen (inkl. Umlaut: Hash über UTF-8).
BASEN = ("K", "B-TGA-23-T-a", "Schulhaus-Zürich-Gebäudetechnik-Klasse-2026-Kurs-A", LANGE_BASIS)

FORMAT = re.compile(r"^ga-t(10|[1-9])-br-[0-9a-f]{8}$")


class TestBridgeClientId(unittest.TestCase):
    """AP7.1 C3: bridge_client_id nach F2/F-F (AP7.0c, Kapitel 3.4)."""

    def test_lange_basis_ist_gueltig(self):
        # Voraussetzung des Längentests: die Basis ist gültig und das Topic genau an der Grenze.
        self.assertEqual(topics.pruefe_basis(LANGE_BASIS), LANGE_BASIS)
        self.assertEqual(len(topics.status_topic(10, "x", LANGE_BASIS).encode("utf-8")), topics.MAX_TOPIC_BYTES)

    def test_beispielwerte(self):
        # Sollwerte unabhängig berechnet: SHA-256("B-TGA-23-T-a") beginnt mit 53475435,
        # SHA-256("Kurs") mit 034ea08a.
        self.assertEqual(topics.bridge_client_id(3, "B-TGA-23-T-a"), "ga-t3-br-53475435")
        self.assertEqual(topics.bridge_client_id(10, "B-TGA-23-T-a"), "ga-t10-br-53475435")
        self.assertEqual(topics.bridge_client_id(1, "Kurs"), "ga-t1-br-034ea08a")

    def test_format_und_laenge(self):
        for basis in BASEN:
            for nr in range(1, 11):
                with self.subTest(basis=basis[:20], laenge=len(basis), team=nr):
                    cid = topics.bridge_client_id(nr, basis)
                    self.assertRegex(cid, FORMAT)
                    self.assertTrue(cid.startswith(f"ga-t{nr}-br-"))
                    # 17 Zeichen (Teams 1–9) bzw. 18 (Team 10), unabhängig von der Basislänge
                    self.assertEqual(len(cid), 18 if nr == 10 else 17)
                    self.assertLessEqual(len(cid), 23)
                    self.assertTrue(cid.isascii())

    def test_hash_anteil_aus_sha256_der_basis(self):
        for basis in BASEN:
            with self.subTest(laenge=len(basis)):
                erwartet = hashlib.sha256(basis.encode("utf-8")).hexdigest()[:8]
                self.assertEqual(topics.bridge_client_id(5, basis).rsplit("-", 1)[1], erwartet)

    def test_verschiedene_teams_verschiedene_ids(self):
        for basis in BASEN:
            with self.subTest(laenge=len(basis)):
                ids = {topics.bridge_client_id(nr, basis) for nr in range(1, 11)}
                self.assertEqual(len(ids), 10)

    def test_verschiedene_basen_verschiedene_hash_anteile(self):
        anteile = {topics.bridge_client_id(1, b).rsplit("-", 1)[1] for b in BASEN}
        self.assertEqual(len(anteile), len(BASEN))
        # alle 40 IDs (4 Basen × 10 Teams) verschieden
        alle = {topics.bridge_client_id(nr, b) for b in BASEN for nr in range(1, 11)}
        self.assertEqual(len(alle), 40)

    def test_deterministisch(self):
        self.assertEqual(topics.bridge_client_id(7, LANGE_BASIS), topics.bridge_client_id(7, LANGE_BASIS))

    def test_ungueltige_eingaben(self):
        for team in (0, 11, -1, "3", 3.0, True, None):
            with self.subTest(team=team), self.assertRaises(TopicFehler):
                topics.bridge_client_id(team, "B-TGA-23-T-a")
        for basis in ("", " ", "a/b", "a+", "#", " B", "$SYS", None):
            with self.subTest(basis=basis), self.assertRaises(TopicFehler):
                topics.bridge_client_id(1, basis)

    def test_basis_ist_pflicht(self):
        # Schnittstelle laut AP7.0c, Kapitel 3.3: bridge_client_id(team, basis) ohne Standardwert
        with self.assertRaises(TypeError):
            topics.bridge_client_id(1)

    def test_client_id_unveraendert(self):
        # F-C: bestehende Client-IDs von Simulator, Bridge-Rolle und Dozenten-Anwendung unverändert
        self.assertEqual(topics.client_id("sim", 10), "B-TGA-23-T-a-team10-sim")
        self.assertEqual(topics.client_id("bridge", 10), "B-TGA-23-T-a-team10-bridge")
        self.assertEqual(topics.client_id("dozent"), "B-TGA-23-T-a-dozent")
        self.assertEqual(topics.client_id("sim", 2, "Kurs", zusatz="test"), "Kurs-team2-sim-test")


if __name__ == "__main__":
    unittest.main()

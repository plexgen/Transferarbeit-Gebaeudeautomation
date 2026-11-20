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


if __name__ == "__main__":
    unittest.main()

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _pfad
from common import import_export as ie
from common import konfiguration as konf
from common.konfiguration import KonfigurationsFehler
from common.mapping import MappingKonfiguration, Zuordnung


def team_mapping(team=3, name="Stand A"):
    return MappingKonfiguration(name=name, team=team, zuordnungen=[
        Zuordnung("Licht", "Licht/Kueche", "1/0/1", "1.001", "bidirektional")])


class Basis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap3_konf_")
        self.ordner = Path(self._tmp.name)
        self.pfad = self.ordner / "aktiv.json"

    def tearDown(self):
        self._tmp.cleanup()

    def tmp_reste(self):
        return [p.name for p in self.ordner.iterdir() if p.suffix == ".tmp"]


class TestAtomaresSpeichern(Basis):
    def test_schreiben_und_ueberschreiben(self):
        konf.speichere_json_atomar(self.pfad, {"a": 1, "text": "Störung"})
        konf.speichere_json_atomar(self.pfad, {"a": 2})
        self.assertEqual(konf.lade_json(self.pfad), {"a": 2})
        self.assertEqual(self.tmp_reste(), [])

    def test_fehler_beim_ersetzen(self):
        konf.speichere_json_atomar(self.pfad, {"stand": "alt"})
        with mock.patch("common.konfiguration.os.replace", side_effect=PermissionError("gesperrt")):
            with self.assertRaises(KonfigurationsFehler) as cm:
                konf.speichere_json_atomar(self.pfad, {"stand": "neu"})
        self.assertIn("Speichern fehlgeschlagen", str(cm.exception))
        self.assertEqual(konf.lade_json(self.pfad), {"stand": "alt"})
        self.assertEqual(self.tmp_reste(), [])

    def test_fehler_beim_schreiben(self):
        konf.speichere_json_atomar(self.pfad, {"stand": "alt"})
        with mock.patch("common.konfiguration.os.fsync", side_effect=OSError("Datenträger voll")):
            with self.assertRaises(KonfigurationsFehler):
                konf.speichere_json_atomar(self.pfad, {"stand": "neu"})
        self.assertEqual(konf.lade_json(self.pfad), {"stand": "alt"})
        self.assertEqual(self.tmp_reste(), [])

    def test_nicht_serialisierbar(self):
        konf.speichere_json_atomar(self.pfad, {"stand": "alt"})
        with self.assertRaises(KonfigurationsFehler):
            konf.speichere_json_atomar(self.pfad, {"x": object()})
        self.assertEqual(konf.lade_json(self.pfad), {"stand": "alt"})

    def test_programmabbruch_waehrend_des_speicherns(self):
        """Echter Prozessabbruch nach dem Schreiben der temporären Datei, vor os.replace."""
        konf.speichere_json_atomar(self.pfad, {"stand": "alt"})
        skript = (
            "import os, sys; sys.path.insert(0, sys.argv[1]);"
            "from common import konfiguration as k;"
            "k.os.replace = lambda *a: os._exit(3);"
            "k.speichere_json_atomar(sys.argv[2], {'stand': 'neu', 'gross': 'x' * 100000})"
        )
        rc = subprocess.run([sys.executable, "-B", "-c", skript, str(_pfad.SRC), str(self.pfad)]).returncode
        self.assertEqual(rc, 3)
        self.assertEqual(konf.lade_json(self.pfad), {"stand": "alt"})   # bisherige Datei unbeschädigt
        self.assertEqual(len(self.tmp_reste()), 1)                       # verwaiste temporäre Datei bleibt liegen

    def test_lade_fehler(self):
        with self.assertRaises(KonfigurationsFehler) as cm:
            konf.lade_json(self.ordner / "fehlt.json")
        self.assertIn("nicht gefunden", str(cm.exception))
        self.pfad.write_text('{"a": ', encoding="utf-8")
        with self.assertRaises(KonfigurationsFehler) as cm:
            konf.lade_json(self.pfad)
        self.assertIn("Zeile 1", str(cm.exception))
        self.pfad.write_bytes(b'{"a": "\xff"}')
        with self.assertRaises(KonfigurationsFehler) as cm:
            konf.lade_json(self.pfad)
        self.assertIn("UTF-8", str(cm.exception))


class TestNeustartfesteKonfiguration(Basis):
    """E15 mit der aktiven Mapping-Konfiguration einer Bridge (Team 3)."""

    def speicher(self, team=3):
        return ie.aktiver_speicher_fuer_bridge(self.pfad, team)

    def test_ohne_gespeicherte_konfiguration(self):
        s = self.speicher()
        e = s.starten()
        self.assertFalse(e["ok"])
        self.assertIn("Keine gespeicherte Konfiguration", e["fehler"])
        self.assertIsNone(s.aktiv)

    def test_uebernehmen_und_neustart(self):
        s = self.speicher()
        e = s.uebernehmen(ie.exportiere(team_mapping(name="Stand A")))
        self.assertTrue(e["ok"])
        self.assertEqual(s.aktiv.name, "Stand A")
        neu = self.speicher()           # Neustart
        self.assertTrue(neu.starten()["ok"])
        self.assertEqual(neu.aktiv.name, "Stand A")

    def test_ungueltige_konfiguration_aendert_nichts(self):
        s = self.speicher()
        s.uebernehmen(ie.exportiere(team_mapping(name="Stand A")))
        vorher = self.pfad.read_bytes()
        kaputt = ie.exportiere(team_mapping(name="Stand B"))
        kaputt["zuordnungen"][0]["gruppenadresse"] = "0/0/0"
        e = s.uebernehmen(kaputt)
        self.assertFalse(e["ok"])
        self.assertIn("bisherige bleibt aktiv", e["fehler"])
        self.assertEqual(s.aktiv.name, "Stand A")
        self.assertEqual(self.pfad.read_bytes(), vorher)

    def test_falsches_team_wird_abgelehnt(self):
        s = self.speicher(team=3)
        e = s.uebernehmen(ie.exportiere(team_mapping(team=4)))
        self.assertFalse(e["ok"])
        self.assertIn("Team 4", e["fehler"])
        self.assertFalse(self.pfad.exists())

    def test_speicherfehler_aktiviert_nicht(self):
        s = self.speicher()
        s.uebernehmen(ie.exportiere(team_mapping(name="Stand A")))
        with mock.patch("common.konfiguration.os.replace", side_effect=OSError("gesperrt")):
            e = s.uebernehmen(ie.exportiere(team_mapping(name="Stand B")))
        self.assertFalse(e["ok"])
        self.assertIn("bisherige Konfiguration bleibt aktiv", e["fehler"])
        self.assertEqual(s.aktiv.name, "Stand A")
        neu = self.speicher()
        neu.starten()
        self.assertEqual(neu.aktiv.name, "Stand A")   # letzte gültige Konfiguration wiederhergestellt

    def test_ungueltige_datei_beim_start(self):
        for inhalt in ('{ kein json', json.dumps({"format": "anders"}),
                       json.dumps(dict(ie.exportiere(team_mapping()), team=5))):
            with self.subTest(inhalt=inhalt[:30]):
                self.pfad.write_text(inhalt, encoding="utf-8")
                s = self.speicher()
                e = s.starten()
                self.assertFalse(e["ok"])
                self.assertIn("ungültig", e["fehler"])
                self.assertIsNone(s.aktiv)
                self.assertEqual(self.pfad.read_text(encoding="utf-8"), inhalt)   # Datei bleibt unverändert

    def test_neue_gueltige_konfiguration_nach_ungueltigem_start(self):
        self.pfad.write_text("{ kaputt", encoding="utf-8")
        s = self.speicher()
        s.starten()
        self.assertTrue(s.uebernehmen(ie.exportiere(team_mapping(name="Neu")))["ok"])
        self.assertEqual(konf.lade_json(self.pfad)["name"], "Neu")


class TestLokalePfade(Basis):
    def test_temp_erlaubt(self):
        self.assertEqual(konf.pruefe_lokaler_pfad(self.pfad), self.pfad)

    def test_onedrive_abgelehnt(self):
        with mock.patch.dict(os.environ, {"OneDrive": str(self.ordner)}):
            with self.assertRaises(KonfigurationsFehler) as cm:
                konf.pruefe_lokaler_pfad(self.ordner / "db" / "dozent.db")
        self.assertIn("OneDrive", str(cm.exception))

    def test_netzwerkfreigabe_abgelehnt(self):
        for p in (r"\\server\freigabe\dozent.db", "//server/freigabe/dozent.db"):
            with self.subTest(p=p), self.assertRaises(KonfigurationsFehler) as cm:
                konf.pruefe_lokaler_pfad(p)
            self.assertIn("Netzwerkfreigabe", str(cm.exception))

    def test_app_datenordner(self):
        with mock.patch.dict(os.environ, {"LOCALAPPDATA": str(self.ordner)}):
            self.assertEqual(konf.app_datenordner(), self.ordner / "Transferarbeit-GA")
            self.assertTrue((self.ordner / "Transferarbeit-GA").is_dir())
        with mock.patch.dict(os.environ, {"LOCALAPPDATA": str(self.ordner), "OneDrive": str(self.ordner)}):
            with self.assertRaises(KonfigurationsFehler):
                konf.app_datenordner()


class TestBridgeKonfiguration(Basis):
    def test_standardwerte(self):
        k = konf.pruefe_bridge_konfiguration({"team": 2, "broker": "broker.test"})
        self.assertEqual((k.broker, k.port, k.knx_host, k.knx_port, k.basis),
                         ("broker.test", 1883, "127.0.0.1", 3671, "B-TGA-23-T-a"))

    def test_broker_pflicht_ohne_standard(self):
        # AP7.4f-5, E36: kein öffentlicher Standard-Broker; IPv4-Adresse und DNS-Name über dasselbe Feld
        with self.assertRaises(KonfigurationsFehler) as cm:
            konf.pruefe_bridge_konfiguration({"team": 2})
        self.assertIn("Feld «broker» fehlt", str(cm.exception))
        for adresse in ("192.0.2.10", "mqtt-broker.test"):
            with self.subTest(adresse=adresse):
                self.assertEqual(konf.pruefe_bridge_konfiguration({"team": 2, "broker": adresse}).broker, adresse)

    def test_ungueltig(self):
        faelle = [({}, "team"), ({"team": 11}, "zwischen 1 und 10"), ({"team": 1, "port": 0}, "port"),
                  ({"team": 1, "knx_port": "3671"}, "knx_port"), ({"team": 1, "broker": ""}, "broker"),
                  ({"team": 1, "passwort": "x"}, "unbekanntes Feld"), ({"team": 1, "basis": "a/b"}, "«/»")]
        for daten, teil in faelle:
            with self.subTest(daten=daten), self.assertRaises(KonfigurationsFehler) as cm:
                konf.pruefe_bridge_konfiguration(daten)
            self.assertIn(teil, str(cm.exception))

    def test_laden(self):
        konf.speichere_json_atomar(self.pfad, {"team": 7, "broker": "localhost"})
        self.assertEqual(konf.lade_bridge_konfiguration(self.pfad).team, 7)


class TestBridgeKonfigurationSendewerk(Basis):
    """AP7.1 C4: neue Felder nach AP7.0c, Kapitel 3.6, 7.1, 7.3 (O-2, O-3) und T-LAST-8."""

    ALT = {"team": 4, "broker": "localhost", "port": 1884, "knx_host": "192.168.1.10",
           "knx_port": 3671, "basis": "Kurs"}

    def pruefe_gueltig(self, **felder):
        return konf.pruefe_bridge_konfiguration({"team": 1, "broker": "broker.test", **felder})

    def pruefe_ungueltig(self, feld, wert, teil):
        with self.subTest(feld=feld, wert=wert), self.assertRaises(KonfigurationsFehler) as cm:
            konf.pruefe_bridge_konfiguration({"team": 1, feld: wert})
        self.assertIn(teil, str(cm.exception))
        self.assertIn(f"«{feld}»", str(cm.exception))

    def test_alte_bridge_json_ohne_neue_felder(self):
        # bestehende Datei mit allen bisherigen Feldern, gespeichert und geladen wie bisher
        konf.speichere_json_atomar(self.pfad, self.ALT)
        k = konf.lade_bridge_konfiguration(self.pfad)
        self.assertEqual((k.team, k.broker, k.port, k.knx_host, k.knx_port, k.basis),
                         (4, "localhost", 1884, "192.168.1.10", 3671, "Kurs"))
        self.assertEqual((k.startabfrage, k.telegrammrate, k.warteschlange_max, k.gueltigkeit_s),
                         (False, 20, 100, 2.0))

    def test_standardwerte(self):
        k = konf.pruefe_bridge_konfiguration({"team": 2, "broker": "broker.test"})
        self.assertIs(k.startabfrage, False)
        self.assertEqual(k.telegrammrate, 20)
        self.assertEqual(k.warteschlange_max, 100)
        self.assertEqual(k.gueltigkeit_s, 2.0)
        self.assertIsInstance(k.gueltigkeit_s, float)
        self.assertEqual(k.als_dict(), {"team": 2, "broker": "broker.test", "port": 1883,
                                        "knx_host": "127.0.0.1", "knx_port": 3671, "basis": "B-TGA-23-T-a",
                                        "startabfrage": False, "telegrammrate": 20,
                                        "warteschlange_max": 100, "gueltigkeit_s": 2.0})

    def test_t_last_8_telegrammrate(self):
        for w in (1, 50):
            self.assertEqual(self.pruefe_gueltig(telegrammrate=w).telegrammrate, w)
        for w in (0, 51):
            self.pruefe_ungueltig("telegrammrate", w, "ganze Zahl zwischen 1 und 50")

    def test_t_last_8_warteschlange(self):
        for w in (1, 1000):
            self.assertEqual(self.pruefe_gueltig(warteschlange_max=w).warteschlange_max, w)
        for w in (0, 1001):
            self.pruefe_ungueltig("warteschlange_max", w, "ganze Zahl zwischen 1 und 1000")

    def test_t_last_8_gueltigkeit(self):
        for w in (0.5, 30):
            self.assertEqual(self.pruefe_gueltig(gueltigkeit_s=w).gueltigkeit_s, w)
        for w in (0.4, 30.1):
            self.pruefe_ungueltig("gueltigkeit_s", w, "Zahl zwischen 0,5 und 30")

    def test_ganzzahlfelder_nur_echte_ganzzahlen(self):
        for feld in ("telegrammrate", "warteschlange_max"):
            for w in (True, False, 20.0, "20", None, [20], -5, 10 ** 400):
                self.pruefe_ungueltig(feld, w, "ganze Zahl")

    def test_gueltigkeit_ganz_und_dezimalzahl(self):
        k = self.pruefe_gueltig(gueltigkeit_s=2)
        self.assertEqual(k.gueltigkeit_s, 2.0)
        self.assertIsInstance(k.gueltigkeit_s, float)
        self.assertEqual(self.pruefe_gueltig(gueltigkeit_s=1.25).gueltigkeit_s, 1.25)
        self.assertEqual(self.pruefe_gueltig(gueltigkeit_s=30.0).gueltigkeit_s, 30.0)

    def test_gueltigkeit_ungueltige_typen_und_werte(self):
        for w in (True, False, float("nan"), float("inf"), float("-inf"), "2.0", None, [2.0], 10 ** 400):
            self.pruefe_ungueltig("gueltigkeit_s", w, "Zahl zwischen 0,5 und 30")

    def test_gueltigkeit_nan_und_unendlich_aus_json(self):
        # Pythons json-Modul liest NaN/Infinity als Zahl; die Prüfung muss sie trotzdem ablehnen.
        for text in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(text=text):
                self.pfad.write_text('{"team": 1, "broker": "broker.test", "gueltigkeit_s": ' + text + '}', encoding="utf-8")
                with self.assertRaises(KonfigurationsFehler) as cm:
                    konf.lade_bridge_konfiguration(self.pfad)
                self.assertIn("«gueltigkeit_s»", str(cm.exception))

    def test_startabfrage_nur_boolean(self):
        self.assertIs(self.pruefe_gueltig(startabfrage=True).startabfrage, True)
        self.assertIs(self.pruefe_gueltig(startabfrage=False).startabfrage, False)
        for w in (0, 1, "true", "false", "", None, 1.0):
            self.pruefe_ungueltig("startabfrage", w, "true oder false")

    def test_startabfrage_aus_json(self):
        self.pfad.write_text('{"team": 1, "broker": "broker.test", "startabfrage": true}', encoding="utf-8")
        self.assertIs(konf.lade_bridge_konfiguration(self.pfad).startabfrage, True)

    def test_alle_neuen_felder_gemeinsam(self):
        k = self.pruefe_gueltig(startabfrage=True, telegrammrate=5, warteschlange_max=3, gueltigkeit_s=0.5)
        self.assertEqual((k.startabfrage, k.telegrammrate, k.warteschlange_max, k.gueltigkeit_s),
                         (True, 5, 3, 0.5))

    def test_alle_fehler_auf_einmal(self):
        with self.assertRaises(KonfigurationsFehler) as cm:
            konf.pruefe_bridge_konfiguration({"team": 1, "startabfrage": 1, "telegrammrate": 0,
                                              "warteschlange_max": 1001, "gueltigkeit_s": float("nan")})
        for feld in ("startabfrage", "telegrammrate", "warteschlange_max", "gueltigkeit_s"):
            self.assertIn(f"«{feld}»", str(cm.exception))

    def test_unbekannte_felder_weiterhin_abgelehnt(self):
        for feld in ("passwort", "Telegrammrate", "gueltigkeit", "rate_limit"):
            with self.subTest(feld=feld), self.assertRaises(KonfigurationsFehler) as cm:
                konf.pruefe_bridge_konfiguration({"team": 1, feld: 1})
            self.assertIn(f"unbekanntes Feld «{feld}»", str(cm.exception))

    def test_bisherige_meldungen_unveraendert(self):
        # Wortlaut der bisherigen Meldungen bleibt bestehen (keine unbeabsichtigte Änderung)
        with self.assertRaises(KonfigurationsFehler) as cm:
            konf.pruefe_bridge_konfiguration({"team": 1, "port": 0, "broker": ""})
        self.assertEqual(str(cm.exception), "Bridge-Konfiguration ungültig: «broker» darf nicht leer sein; "
                                            "«port» muss eine ganze Zahl zwischen 1 und 65535 sein.")


if __name__ == "__main__":
    unittest.main()

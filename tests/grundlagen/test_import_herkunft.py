"""
AP6, Etappe 2 (T21): optionales Feld «herkunft» im Format 1 (O3) und Grenzen für Importdateien (O8).
Die bestehenden AP3-Tests in test_import_export.py bleiben unverändert.
"""

import inspect
import json
import os
import subprocess
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import _pfad
from common import import_export as ie
from common.konfiguration import KonfigurationsFehler
from common.mapping import MappingKonfiguration, ValidierungsFehler, Zuordnung

H_VORLAGE = {"version": 4, "vorlage": None, "vorlage_version": None}
H_TEAM = {"version": 5, "vorlage": "Licht EG", "vorlage_version": 4}
H_OHNE_VORLAGE = {"version": 2, "vorlage": None, "vorlage_version": None}


def konfig(team=3, n=2):
    return MappingKonfiguration(name="Licht EG", team=team, zuordnungen=[
        Zuordnung(f"Licht {i}", f"Licht/Raum{i}", f"1/{i // 256}/{i % 256}", "1.001", "mqtt_zu_knx")
        for i in range(1, n + 1)])


def fehlertext(cm):
    return " ".join(cm.exception.fehler)


class TestExport(unittest.TestCase):
    def test_ohne_herkunft_wie_bisher(self):
        d = ie.exportiere(konfig())
        self.assertNotIn("herkunft", d)
        self.assertEqual(list(d), ["format", "format_version", "art", "team", "name", "exportiert", "zuordnungen"])
        self.assertEqual((d["format"], d["format_version"]), ("transferarbeit-ga-mapping", 1))

    def test_vorlage(self):
        d = ie.exportiere(konfig(team=None), H_VORLAGE)
        self.assertEqual((d["art"], d["herkunft"]), ("vorlage", H_VORLAGE))
        self.assertEqual(d["format_version"], 1)

    def test_teamkopie_mit_vorlagenbezug(self):
        d = ie.exportiere(konfig(team=3), H_TEAM)
        self.assertEqual((d["art"], d["team"], d["herkunft"]), ("team", 3, H_TEAM))
        self.assertEqual(list(d)[-2:], ["herkunft", "zuordnungen"])

    def test_teamkopie_ohne_vorlagenbezug(self):
        self.assertEqual(ie.exportiere(konfig(team=7), H_OHNE_VORLAGE)["herkunft"], H_OHNE_VORLAGE)

    def test_herkunft_ist_kopie(self):
        h = dict(H_TEAM)
        d = ie.exportiere(konfig(), h)
        h["version"] = 99
        self.assertEqual(d["herkunft"]["version"], 5)

    def test_ungueltige_herkunft_beim_export(self):
        with self.assertRaises(ValidierungsFehler) as cm:
            ie.exportiere(konfig(team=None), H_TEAM)       # Vorlage mit Vorlagenbezug
        self.assertIn("Bei einer Vorlage", fehlertext(cm))
        with self.assertRaises(ValidierungsFehler):
            ie.exportiere(konfig(), {"version": 0, "vorlage": None, "vorlage_version": None})


class TestImport(unittest.TestCase):
    def test_gueltige_herkunft(self):
        for team, h in ((None, H_VORLAGE), (3, H_TEAM), (3, H_OHNE_VORLAGE)):
            with self.subTest(team=team, herkunft=h):
                daten = json.loads(json.dumps(ie.exportiere(konfig(team), h)))
                k, herkunft = ie.importiere_mit_herkunft(daten)
                self.assertEqual((k.als_dict(), herkunft), (konfig(team).als_dict(), h))

    def test_ohne_herkunft(self):
        k, herkunft = ie.importiere_mit_herkunft(ie.exportiere(konfig()))
        self.assertIsNone(herkunft)
        self.assertEqual(k.als_dict(), konfig().als_dict())

    def test_importiere_rueckgabe_unveraendert(self):
        # Signatur: siehe TestAP3Referenz (Vergleich mit der Fassung aus Commit 117195d)
        for d in (ie.exportiere(konfig()), ie.exportiere(konfig(), H_TEAM)):
            ergebnis = ie.importiere(d)
            self.assertIsInstance(ergebnis, MappingKonfiguration)      # kein Tupel
            self.assertEqual(ergebnis.als_dict(), konfig().als_dict())
        self.assertEqual(ie.importiere(ie.exportiere(konfig(), H_TEAM), erwartetes_team=3).team, 3)
        with self.assertRaises(ValidierungsFehler):
            ie.importiere(ie.exportiere(konfig(), H_TEAM), erwartetes_team=4)

    def test_importiere_prueft_herkunft_ebenfalls(self):
        d = dict(ie.exportiere(konfig()), herkunft={"version": True, "vorlage": None, "vorlage_version": None})
        with self.assertRaises(ValidierungsFehler):
            ie.importiere(d)

    def test_herkunft_rueckgabe_ist_kopie(self):
        d = ie.exportiere(konfig(), H_TEAM)
        _, h = ie.importiere_mit_herkunft(d)
        h["version"] = 99
        self.assertEqual(d["herkunft"]["version"], 5)

    def test_ungueltige_herkunft(self):
        gut = ie.exportiere(konfig())
        faelle = [
            (None, "muss ein Objekt sein"),
            ([5, "Licht", 4], "muss ein Objekt sein"),
            ("v5", "muss ein Objekt sein"),
            ({}, "Feld «version» fehlt"),
            ({"version": 5, "vorlage": "Licht"}, "Feld «vorlage_version» fehlt"),
            (dict(H_TEAM, extra=1), "unbekanntes Feld «extra»"),
            (dict(H_TEAM, Version=5), "unbekanntes Feld «Version»"),
            (dict(H_TEAM, version=0), "«version» muss eine ganze Zahl ab 1"),
            (dict(H_TEAM, version=-3), "«version» muss eine ganze Zahl ab 1"),
            (dict(H_TEAM, version="5"), "«version» muss eine ganze Zahl ab 1"),
            (dict(H_TEAM, version=5.0), "«version» muss eine ganze Zahl ab 1"),
            (dict(H_TEAM, version=None), "«version» muss eine ganze Zahl ab 1"),
            (dict(H_TEAM, vorlage=""), "«vorlage» muss null oder ein Text"),
            (dict(H_TEAM, vorlage="   "), "«vorlage» muss null oder ein Text"),
            (dict(H_TEAM, vorlage="x" * 101), "«vorlage» muss null oder ein Text"),
            (dict(H_TEAM, vorlage=12), "«vorlage» muss null oder ein Text"),
            (dict(H_TEAM, vorlage_version=0), "«vorlage_version» muss null oder eine ganze Zahl"),
            (dict(H_TEAM, vorlage_version="4"), "«vorlage_version» muss null oder eine ganze Zahl"),
            (dict(H_TEAM, vorlage=None), "beide gesetzt oder beide null"),
            (dict(H_TEAM, vorlage_version=None), "beide gesetzt oder beide null"),
        ]
        for herkunft, teil in faelle:
            with self.subTest(herkunft=herkunft):
                with self.assertRaises(ValidierungsFehler) as cm:
                    ie.importiere_mit_herkunft(dict(gut, herkunft=herkunft))
                self.assertIn(teil, fehlertext(cm))

    def test_bool_wird_nicht_als_ganzzahl_akzeptiert(self):
        gut = ie.exportiere(konfig())
        for feld in ("version", "vorlage_version"):
            for wert in (True, False):
                with self.subTest(feld=feld, wert=wert):
                    with self.assertRaises(ValidierungsFehler) as cm:
                        ie.importiere_mit_herkunft(dict(gut, herkunft=dict(H_TEAM, **{feld: wert})))
                    self.assertIn(f"«{feld}»", fehlertext(cm))

    def test_vorlage_mit_vorlagenbezug_abgelehnt(self):
        gut = ie.exportiere(konfig(team=None))
        with self.assertRaises(ValidierungsFehler) as cm:
            ie.importiere_mit_herkunft(dict(gut, herkunft=H_TEAM))
        self.assertIn("Bei einer Vorlage müssen «vorlage» und «vorlage_version» null sein", fehlertext(cm))

    def test_x100_zeichen_zulaessig(self):
        d = dict(ie.exportiere(konfig()), herkunft=dict(H_TEAM, vorlage="x" * 100))
        self.assertEqual(ie.importiere_mit_herkunft(d)[1]["vorlage"], "x" * 100)

    def test_alle_fehler_auf_einmal(self):
        d = dict(ie.exportiere(konfig()), format_version=2,
                 herkunft={"version": 0, "vorlage": "", "vorlage_version": True})
        with self.assertRaises(ValidierungsFehler) as cm:
            ie.importiere_mit_herkunft(d)
        self.assertGreaterEqual(len(cm.exception.fehler), 4)

    def test_kopffelder_weiterhin_streng(self):
        with self.assertRaises(ValidierungsFehler) as cm:
            ie.importiere_mit_herkunft(dict(ie.exportiere(konfig()), Herkunft=H_TEAM))
        self.assertIn("Unbekanntes Feld «Herkunft»", fehlertext(cm))


AP3_COMMIT = "117195d"      # «AP3: Gemeinsame Grundlagenmodule» – einziger Commit von import_export.py vor AP6


def lade_ap3_fassung():
    """
    Lädt import_export.py in der Fassung aus dem AP3-Commit als eigenes Modul im Paket «common»
    (relative Importe wie «from . import mapping» zeigen damit auf die heutigen, unveränderten Module).
    Quelle ist ausschliesslich «git show»; die Arbeitskopie wird nicht berührt.
    """
    try:
        quelle = subprocess.run(["git", "show", f"{AP3_COMMIT}:src/common/import_export.py"], cwd=_pfad.PROJEKT,
                                capture_output=True, encoding="utf-8", check=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError) as e:
        raise unittest.SkipTest(f"AP3-Referenz aus Git nicht verfügbar ({e})")
    modul = types.ModuleType("common._ap3_referenz_import_export")
    modul.__package__ = "common"
    exec(compile(quelle, f"{AP3_COMMIT}:src/common/import_export.py", "exec"), modul.__dict__)
    return modul


def parameter(funktion):
    """Reihenfolge, Name, Art und Standardwert aller Parameter."""
    return [(p.name, p.kind, p.default) for p in inspect.signature(funktion).parameters.values()]


class TestAP3Referenz(unittest.TestCase):
    """Vergleich mit der tatsächlichen AP3-Implementierung aus Commit 117195d."""

    @classmethod
    def setUpClass(cls):
        cls.ap3 = lade_ap3_fassung()

    def test_referenz_ist_ap3_fassung(self):
        self.assertNotIn("herkunft", self.ap3.KOPF_FELDER)            # wirklich der Stand vor AP6
        self.assertFalse(hasattr(self.ap3, "importiere_mit_herkunft"))
        self.assertEqual((self.ap3.FORMAT, self.ap3.FORMAT_VERSION), (ie.FORMAT, ie.FORMAT_VERSION))

    def test_signatur_importiere_identisch(self):
        self.assertEqual(parameter(ie.importiere), parameter(self.ap3.importiere))
        self.assertEqual(str(inspect.signature(ie.importiere)), str(inspect.signature(self.ap3.importiere)))

    def test_signatur_importiere_datei_identisch(self):
        self.assertEqual(parameter(ie.importiere_datei), parameter(self.ap3.importiere_datei))

    def test_exportiere_nur_um_optionalen_parameter_erweitert(self):
        alt, neu = parameter(self.ap3.exportiere), parameter(ie.exportiere)
        self.assertEqual(neu[:len(alt)], alt)
        self.assertEqual([(n, d) for n, _, d in neu[len(alt):]], [("herkunft", None)])

    def ergebnis(self, funktion, *args):
        """Rückgabe (Typ + Inhalt) bzw. Fehler (Typ + Meldungen) vergleichbar machen."""
        try:
            r = funktion(*args)
        except Exception as e:
            return ("Fehler", type(e).__name__, getattr(e, "fehler", str(e)))
        return ("Rückgabe", type(r).__name__, r.als_dict())

    def test_rueckgabeverhalten_identisch_fuer_ap3_daten(self):
        team, vorlage = ie.exportiere(konfig(3)), ie.exportiere(konfig(None))
        kaputt = dict(team, zuordnungen=[dict(team["zuordnungen"][0], dpt="9.001")])
        faelle = [
            ("Team ohne Teamprüfung", (team,)),
            ("Team, eigenes Team", (team, 3)),
            ("Team, fremdes Team", (team, 4)),
            ("Vorlage", (vorlage,)),
            ("Vorlage an Bridge", (vorlage, 3)),
            ("Team, erwartetes_team=None", (team, None)),
            ("unbekanntes Kopffeld", (dict(team, extra=1),)),
            ("Formatversion 2", (dict(team, format_version=2),)),
            ("ungültige Zuordnung", (kaputt,)),
            ("kein Objekt", ([1, 2],)),
        ]
        for name, args in faelle:
            with self.subTest(fall=name):
                neu, alt = self.ergebnis(ie.importiere, *args), self.ergebnis(self.ap3.importiere, *args)
                self.assertEqual(neu, alt)
                if neu[0] == "Rückgabe":
                    self.assertEqual(neu[1], "MappingKonfiguration")          # kein Tupel
        self.assertEqual(self.ergebnis(ie.importiere, team, 3)[0], "Rückgabe")
        self.assertEqual(self.ergebnis(ie.importiere, team, 4)[0], "Fehler")

    def test_export_ohne_herkunft_wie_ap3(self):
        alt, neu = self.ap3.exportiere(konfig()), ie.exportiere(konfig())
        alt.pop("exportiert"), neu.pop("exportiert")
        self.assertEqual(list(neu), list(alt))
        self.assertEqual(neu, alt)
        self.assertEqual(self.ergebnis(self.ap3.importiere, ie.exportiere(konfig())),
                         self.ergebnis(ie.importiere, ie.exportiere(konfig())))

    def test_einziger_unterschied_herkunft(self):
        # beabsichtigt (O3): AP3 lehnte «herkunft» als unbekanntes Feld ab, AP6 erkennt und prüft es
        d = ie.exportiere(konfig(), H_TEAM)
        self.assertEqual(self.ergebnis(self.ap3.importiere, d)[2], ["Unbekanntes Feld «herkunft»."])
        self.assertEqual(self.ergebnis(ie.importiere, d)[0], "Rückgabe")


class TestImportMitHerkunftTeam(unittest.TestCase):
    def test_ohne_erwartetes_team(self):
        k, h = ie.importiere_mit_herkunft(ie.exportiere(konfig(5), H_TEAM))
        self.assertEqual((k.team, h), (5, H_TEAM))

    def test_mit_teampruefung(self):
        d = ie.exportiere(konfig(5), H_TEAM)
        self.assertEqual(ie.importiere_mit_herkunft(d, 5)[0].team, 5)
        with self.assertRaises(ValidierungsFehler) as cm:
            ie.importiere_mit_herkunft(d, 6)
        self.assertIn("gehört zu Team 5, diese Bridge ist Team 6", fehlertext(cm))
        with self.assertRaises(ValidierungsFehler):
            ie.importiere_mit_herkunft(ie.exportiere(konfig(None), H_VORLAGE), 5)


class TestBridgeKompatibilitaet(unittest.TestCase):
    def test_e15_speicher_unveraendert_ohne_herkunft(self):
        with tempfile.TemporaryDirectory(prefix="ap6_ie_") as ordner:
            pfad = Path(ordner) / "aktiv.json"
            s = ie.aktiver_speicher_fuer_bridge(pfad, 3)
            self.assertTrue(s.uebernehmen(ie.exportiere(konfig(), H_TEAM))["ok"])   # Datei aus der Dozenten-Anwendung
            gespeichert = json.loads(pfad.read_text(encoding="utf-8"))
            self.assertNotIn("herkunft", gespeichert)                                 # E15-Speicher wie bisher
            self.assertTrue(s.starten()["ok"])
            self.assertEqual(s.aktiv.als_dict(), konfig().als_dict())


class TestGrenzen(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap6_ie_")
        self.ordner = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def datei(self, name, inhalt):
        pfad = self.ordner / name
        pfad.write_bytes(inhalt if isinstance(inhalt, bytes) else inhalt.encode("utf-8"))
        return pfad

    def json_mit_groesse(self, groesse):
        """Gültige Export-Datei, mit Leerzeichen auf genau «groesse» Bytes aufgefüllt."""
        text = json.dumps(ie.exportiere(konfig()), ensure_ascii=False)
        rest = groesse - len(text.encode("utf-8"))
        self.assertGreaterEqual(rest, 0)
        return self.datei(f"g{groesse}.json", text + " " * rest)

    def test_konstanten(self):
        self.assertEqual((ie.MAX_DATEI_BYTES, ie.MAX_ZUORDNUNGEN), (1024 * 1024, 500))

    def test_genau_500_zuordnungen_zulaessig(self):
        pfad = self.datei("500.json", json.dumps(ie.exportiere(konfig(n=500)), ensure_ascii=False))
        k, h = ie.importiere_datei_mit_herkunft(pfad)
        self.assertEqual((len(k.zuordnungen), h), (500, None))

    def test_501_zuordnungen_abgelehnt(self):
        daten = ie.exportiere(konfig(n=500))
        daten["zuordnungen"].append(dict(daten["zuordnungen"][0], bezeichnung="Nr. 501", topic="Licht/X501",
                                         gruppenadresse="3/0/1"))
        pfad = self.datei("501.json", json.dumps(daten, ensure_ascii=False))
        with self.assertRaises(ValidierungsFehler) as cm:
            ie.importiere_datei_mit_herkunft(pfad)
        self.assertEqual(cm.exception.fehler, ["Zu viele Zuordnungen (501, höchstens 500)."])

    def test_genau_1_mb_zulaessig(self):
        pfad = self.json_mit_groesse(ie.MAX_DATEI_BYTES)
        self.assertEqual(pfad.stat().st_size, 1024 * 1024)
        self.assertEqual(ie.importiere_datei_mit_herkunft(pfad)[0].als_dict(), konfig().als_dict())

    def test_mehr_als_1_mb_abgelehnt(self):
        pfad = self.json_mit_groesse(ie.MAX_DATEI_BYTES + 1)
        with self.assertRaises(KonfigurationsFehler) as cm:
            ie.importiere_datei_mit_herkunft(pfad)
        self.assertIn("zu gross (1'048'577 Bytes, höchstens 1'048'576 Bytes (1 MB))", str(cm.exception))

    def test_tatsaechlich_gelesene_menge_wird_geprueft(self):
        # Simuliert eine Datei, die nach der Grössenprüfung grösser geworden ist:
        # os.stat meldet 100 Bytes, gelesen werden aber mehr als 1 MB.
        pfad = self.json_mit_groesse(ie.MAX_DATEI_BYTES + 10)
        echtes_stat = os.stat

        def kleines_stat(p, *a, **k):
            ergebnis = echtes_stat(p, *a, **k)
            if Path(p) == pfad:
                return os.stat_result((ergebnis.st_mode, ergebnis.st_ino, ergebnis.st_dev, ergebnis.st_nlink,
                                       ergebnis.st_uid, ergebnis.st_gid, 100, ergebnis.st_atime,
                                       ergebnis.st_mtime, ergebnis.st_ctime))
            return ergebnis
        gelesen = []
        echtes_open = open

        def protokoll_open(p, *a, **k):
            f = echtes_open(p, *a, **k)
            urspruenglich = f.read

            def read(n=-1):
                gelesen.append(n)
                return urspruenglich(n)
            f.read = read
            return f
        with mock.patch("common.import_export.os.stat", kleines_stat), \
                mock.patch("builtins.open", protokoll_open):
            with self.assertRaises(KonfigurationsFehler) as cm:
                ie.lade_importdatei(pfad)
        self.assertIn("beim Lesen grösser als erlaubt", str(cm.exception))
        self.assertEqual(gelesen, [ie.MAX_DATEI_BYTES + 1])      # nie mehr als Grenze + 1 Byte gelesen

    def test_lesefehler_verstaendlich(self):
        faelle = [("kaputt.json", "{ kein json", "kein gültiges JSON (Zeile 1"),
                  ("leer.json", "", "kein gültiges JSON"),
                  ("latin1.json", "{\"name\": \"K\xfcche\"}".encode("latin-1"), "nicht in UTF-8")]
        for name, inhalt, teil in faelle:
            with self.subTest(name=name):
                with self.assertRaises(KonfigurationsFehler) as cm:
                    ie.importiere_datei_mit_herkunft(self.datei(name, inhalt))
                self.assertIn(teil, str(cm.exception))
        with self.assertRaises(KonfigurationsFehler) as cm:
            ie.importiere_datei_mit_herkunft(self.ordner / "fehlt.json")
        self.assertIn("Datei nicht gefunden", str(cm.exception))

    def test_kein_objekt_und_falsche_formatversion(self):
        with self.assertRaises(ValidierungsFehler) as cm:
            ie.importiere_datei_mit_herkunft(self.datei("liste.json", "[1, 2]"))
        self.assertIn("kein JSON-Objekt", fehlertext(cm))
        for version in (0, 2, "1"):
            with self.subTest(version=version):
                d = dict(ie.exportiere(konfig()), format_version=version)
                with self.assertRaises(ValidierungsFehler) as cm:
                    ie.importiere_datei_mit_herkunft(self.datei("v.json", json.dumps(d)))
                self.assertIn("Formatversion", fehlertext(cm))

    def test_datei_mit_herkunft(self):
        pfad = self.datei("team.json", json.dumps(ie.exportiere(konfig(), H_TEAM), ensure_ascii=False))
        k, h = ie.importiere_datei_mit_herkunft(pfad, erwartetes_team=3)
        self.assertEqual((k.team, h), (3, H_TEAM))

    def test_importiere_datei_unveraendert(self):
        # bestehende Funktion: keine Grenzen, Rückgabe nur die Konfiguration (Bridge, AP3)
        pfad = self.datei("t.json", json.dumps(ie.exportiere(konfig(), H_TEAM), ensure_ascii=False))
        self.assertIsInstance(ie.importiere_datei(pfad, 3), MappingKonfiguration)


# ======================================================================
# AP7.1 C2: Nachweise A1, A3, A4, A6 mit Herkunft (AP7.0c, 3.5, 3.6)
# ======================================================================

class TestC2MitHerkunft(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap7_h_")
        self.ordner = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_a1_altbestand_mit_herkunft(self):
        from test_import_export import altbestand, ohne_zeitstempel
        for k, h in ((altbestand(), H_VORLAGE), (altbestand(team=5), H_TEAM), (altbestand(team=7), H_OHNE_VORLAGE)):
            with self.subTest(team=k.team):
                daten = json.loads(json.dumps(ie.exportiere(k, h), ensure_ascii=False))
                gelesen, herkunft = ie.importiere_mit_herkunft(daten)
                self.assertEqual((gelesen.als_dict(), herkunft), (k.als_dict(), h))
                self.assertEqual(ohne_zeitstempel(ie.exportiere(gelesen, herkunft)), ohne_zeitstempel(daten))

    def test_a3_f3_paar_mit_herkunft_rundlauf(self):
        from test_import_export import f3_konfig
        for k, h in ((f3_konfig(), H_VORLAGE), (f3_konfig(5), H_TEAM)):
            with self.subTest(team=k.team):
                pfad = self.ordner / f"f3_{k.team}.json"
                pfad.write_text(json.dumps(ie.exportiere(k, h), ensure_ascii=False), encoding="utf-8")
                ie.pruefe_anzahl_zuordnungen(ie.lade_importdatei(pfad))      # O8-Grenzen wie in AP6
                gelesen, herkunft = ie.importiere_datei_mit_herkunft(pfad, k.team)
                self.assertEqual((gelesen.als_dict(), herkunft), (k.als_dict(), h))

    def test_a4_und_a6_ungueltige_f3_faelle_mit_herkunft(self):
        from test_import_export import f3_konfig
        from test_mapping import A4_FAELLE
        for name, zuordnungen, teil in A4_FAELLE:
            with self.subTest(fall=name):
                daten = dict(ie.exportiere(f3_konfig(5), H_TEAM), zuordnungen=[x.als_dict() for x in zuordnungen])
                with self.assertRaises(ValidierungsFehler) as cm:
                    ie.importiere_mit_herkunft(daten)
                self.assertIn(teil, fehlertext(cm))
                pfad = self.ordner / "ungueltig.json"
                pfad.write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")
                with self.assertRaises(ValidierungsFehler):
                    ie.importiere_datei_mit_herkunft(pfad, 5)


if __name__ == "__main__":
    unittest.main()

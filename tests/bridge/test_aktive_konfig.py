"""
Unit-Tests für bridge.aktive_konfig, Etappe 7.3b (E15; Detailkonzept AP7.0c, Kapitel 7.2, 8.3; A6 Bridge-Teil;
Entscheide E-7.3-1, -3, -4b, -5, -6 und interne Grössengrenze).

Alle Tests laufen offline in temporären Verzeichnissen; Speicherfehler werden mit Mocks erzeugt.
"""

import ast
import hashlib
import json
import re
import tempfile
import threading
import types
import unittest
from pathlib import Path
from unittest import mock

import _pfad
from xknx.dpt import DPTBinary

from bridge import aktive_konfig as ak
from bridge.aktive_konfig import AktiveKonfiguration, Uebernahme
from bridge.engine import EngineTabelle, MappingEngine
from common import import_export as ie
from common import konfiguration as konf
from common import mapping

LAUFWERKSPFAD = re.compile(r"[A-Za-z]:[\\/]")


def z(bezeichnung, topic, ga, dpt_nr="1.001", richtung="mqtt_zu_knx", uebersetzung=None, aktiv=True):
    return mapping.Zuordnung(bezeichnung=bezeichnung, topic=topic, gruppenadresse=ga, dpt=dpt_nr,
                             richtung=richtung, uebersetzung=uebersetzung, aktiv=aktiv)


def konfig(ga="1/0/1", team=1, name="Mapping A", zusatz=()):
    return mapping.MappingKonfiguration(name=name, team=team, zuordnungen=[
        z("Licht schalten", "Licht/A", ga), z("Licht Status", "Licht/A", "1/1/1", richtung="knx_zu_mqtt"), *zusatz])


def leere_engine():
    return MappingEngine(EngineTabelle.aus_konfiguration(mapping.MappingKonfiguration(name="leer", team=1)))


def befehl_ga(engine, topic="Licht/A"):
    b = engine.mqtt_zu_knx(topic, "ON", 0.0).befehle
    return b[0].ga if b else None


class Basis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap73_aktiv_")
        self.addCleanup(self._tmp.cleanup)
        self.ordner = Path(self._tmp.name)
        self.ablage = self.ordner / "team1"
        self.ablage.mkdir()
        self.ziel = self.ablage / "aktive_konfiguration.json"
        self.engine = leere_engine()
        self.ak = AktiveKonfiguration(self.ziel, 1, self.engine)

    def datei(self, inhalt, name="import.json"):
        pfad = self.ordner / name
        if isinstance(inhalt, bytes):
            pfad.write_bytes(inhalt)
        elif isinstance(inhalt, str):
            pfad.write_text(inhalt, encoding="utf-8")
        else:
            pfad.write_text(json.dumps(inhalt, ensure_ascii=False), encoding="utf-8")
        return pfad

    def export(self, k=None, herkunft=None, name="import.json"):
        return self.datei(ie.exportiere(k or konfig(), herkunft), name)

    @staticmethod
    def hash(pfad):
        return hashlib.sha256(Path(pfad).read_bytes()).hexdigest() if Path(pfad).exists() else None

    def ohne_pfade(self, ergebnis):
        for text in ergebnis.fehler + ergebnis.hinweise:
            self.assertNotIn(str(self.ordner), text)
            self.assertIsNone(LAUFWERKSPFAD.search(text), text)

    def gueltig_uebernommen(self):
        r = self.ak.uebernehmen(self.export())
        self.assertTrue(r.ok, r.fehler)
        return self.hash(self.ziel)

    def unveraendert(self, hash_vorher, ga_vorher="1/0/1"):
        self.assertEqual(self.hash(self.ziel), hash_vorher)
        self.assertEqual(befehl_ga(self.engine), ga_vorher)


# ------------------------------------------------------------------
# Übernahme
# ------------------------------------------------------------------

class TestUebernahme(Basis):
    def test_gueltiger_import(self):
        r = self.ak.uebernehmen(self.export())
        self.assertEqual(r, Uebernahme(ok=True, fehler=(), hinweise=(), name="Mapping A", anzahl=2, dateiname="import.json"))
        gespeichert = json.loads(self.ziel.read_text(encoding="utf-8"))
        self.assertEqual((gespeichert["format"], gespeichert["format_version"], gespeichert["art"], gespeichert["team"]),
                         (ie.FORMAT, 1, "team", 1))
        self.assertEqual(befehl_ga(self.engine), "1/0/1")
        self.assertEqual(self.engine.knx_zu_mqtt("1/1/1", DPTBinary(1), 0.0).status[0].text, "ON")
        self.assertEqual(self.ak.aktiv.als_dict(), konfig().als_dict())

    def test_aktiv_ist_kopie_und_schreibgeschuetzt(self):
        self.gueltig_uebernommen()
        self.ak.aktiv.zuordnungen.clear()
        self.assertEqual(len(self.ak.aktiv.zuordnungen), 2)
        with self.assertRaises(AttributeError):
            self.ak.aktiv = None

    def test_konstruktor_prueft(self):
        with self.assertRaises(TypeError):
            AktiveKonfiguration(self.ziel, 1, object())
        with self.assertRaises(ValueError):
            AktiveKonfiguration(self.ziel, 11, self.engine)

    def test_fremdes_team_und_vorlage(self):
        h = self.gueltig_uebernommen()
        for name, inhalt, teil in (("fremdes Team", ie.exportiere(konfig(team=2)), "Team 2"),
                                   ("Vorlage", ie.exportiere(konfig(team=None)), "Vorlage")):
            with self.subTest(name):
                r = self.ak.uebernehmen(self.datei(inhalt))
                self.assertFalse(r.ok)
                self.assertTrue(any(teil in f for f in r.fehler), r.fehler)
                self.unveraendert(h)

    def test_importgrenze_1_mb(self):
        text = json.dumps(ie.exportiere(konfig(ga="2/0/2")))
        genau = self.datei(text + " " * (ie.MAX_DATEI_BYTES - len(text.encode())), "genau.json")
        self.assertEqual(genau.stat().st_size, ie.MAX_DATEI_BYTES)
        r = self.ak.uebernehmen(genau)
        self.assertTrue(r.ok, r.fehler)
        h = self.hash(self.ziel)
        zu_gross = self.datei(text + " " * (ie.MAX_DATEI_BYTES + 1 - len(text.encode())), "gross.json")
        r = self.ak.uebernehmen(zu_gross)
        self.assertFalse(r.ok)
        self.assertIn("zu gross", r.fehler[0])
        self.assertIn("gross.json", r.fehler[0])
        self.ohne_pfade(r)
        self.unveraendert(h, "2/0/2")

    def test_500_und_501_zuordnungen(self):
        def mit(n):
            return mapping.MappingKonfiguration(name="Viele", team=1, zuordnungen=[
                z(f"Z{i}", f"Kanal/{i}", f"3/{i // 256}/{i % 256}") for i in range(1, n + 1)])
        r = self.ak.uebernehmen(self.export(mit(500)))
        self.assertTrue(r.ok, r.fehler)
        self.assertEqual(r.anzahl, 500)
        h = self.hash(self.ziel)
        daten = ie.exportiere(mit(500))
        daten["zuordnungen"].append(dict(daten["zuordnungen"][0], bezeichnung="Z501", topic="Kanal/501",
                                         gruppenadresse="3/1/245"))
        r = self.ak.uebernehmen(self.datei(daten))
        self.assertFalse(r.ok)
        self.assertIn("Zu viele Zuordnungen (501", r.fehler[0])
        self.assertEqual(self.hash(self.ziel), h)
        self.assertEqual(befehl_ga(self.engine, "Kanal/500"), "3/1/244")

    def test_ungueltige_dateien_a6(self):
        """A6 (Bridge-Teil): ungültige Dateien ersetzen weder die aktive noch die gespeicherte Konfiguration."""
        h = self.gueltig_uebernommen()
        kaputt_format = dict(ie.exportiere(konfig(ga="5/0/5")), format="anders", format_version=2)
        inhalt = ie.exportiere(konfig(ga="5/0/5"))
        inhalt["zuordnungen"].append(dict(inhalt["zuordnungen"][0], bezeichnung="Doppelt", gruppenadresse="5/0/6"))
        faelle = {
            "kein JSON": ('{"format": ', "kein gültiges JSON"),
            "kein UTF-8": (b'{"name": "\xff\xfe"}', "UTF-8"),
            "kein Objekt": ("[1, 2, 3]", "kein JSON-Objekt"),
            "Format und Version": (kaputt_format, "Unbekanntes Format"),
            "Inhalt (zwei sendende auf einem Topic)": (inhalt, "sendende Zuordnung"),
        }
        for name, (daten, teil) in faelle.items():
            with self.subTest(name):
                r = self.ak.uebernehmen(self.datei(daten, "kaputt.json"))
                self.assertFalse(r.ok)
                self.assertEqual((r.name, r.anzahl, r.dateiname), (None, None, "kaputt.json"))
                self.assertTrue(any(teil in f for f in r.fehler), r.fehler)
                self.ohne_pfade(r)
                self.unveraendert(h)
                self.assertEqual(self.ak.aktiv.name, "Mapping A")
        for name, quelle in (("Datei fehlt", self.ordner / "fehlt.json"), ("Ordner statt Datei", self.ablage)):
            with self.subTest(name):
                r = self.ak.uebernehmen(quelle)
                self.assertFalse(r.ok)
                self.ohne_pfade(r)
                self.unveraendert(h)

    def test_vollstaendige_validierungsfehler(self):
        daten = ie.exportiere(konfig())
        daten["zuordnungen"] += [dict(daten["zuordnungen"][0], bezeichnung="A", topic="X//Y", gruppenadresse="0/0/0"),
                                 dict(daten["zuordnungen"][0], bezeichnung="B", topic="X/B", dpt="9.001"),
                                 dict(daten["zuordnungen"][0], bezeichnung="C", topic="X/C", richtung="seitwaerts")]
        r = self.ak.uebernehmen(self.datei(daten))
        self.assertFalse(r.ok)
        self.assertGreaterEqual(len(r.fehler), 4)
        for teil in ("Zuordnung 3", "Zuordnung 4", "Zuordnung 5", "0/0/0", "9.001", "seitwaerts"):
            with self.subTest(teil=teil):
                self.assertTrue(any(teil in f for f in r.fehler), r.fehler)

    def test_h1_hinweise(self):
        k = mapping.MappingKonfiguration(name="F3", team=1, zuordnungen=[
            z("Schalten", "Raum/Licht", "4/0/1", uebersetzung={"EIN": "ON", "AUS": "OFF"}),
            z("Status", "Raum/Licht", "4/1/1", richtung="knx_zu_mqtt")])
        r = self.ak.uebernehmen(self.export(k))
        self.assertTrue(r.ok)
        self.assertEqual(len(r.hinweise), 1)
        self.assertIn("Hinweis", r.hinweise[0])
        self.assertIn("Zuordnung 1 «Schalten»", r.hinweise[0])

    def test_herkunft_erhalten(self):
        herkunft = {"version": 7, "vorlage": "Grundlage", "vorlage_version": 3}
        r = self.ak.uebernehmen(self.export(herkunft=herkunft))
        self.assertTrue(r.ok, r.fehler)
        self.assertEqual(json.loads(self.ziel.read_text(encoding="utf-8"))["herkunft"], herkunft)
        self.assertEqual(self.ak.herkunft, herkunft)
        neu = AktiveKonfiguration(self.ziel, 1, leere_engine())
        self.assertTrue(neu.starten().ok)
        self.assertEqual(neu.herkunft, herkunft)
        ohne = AktiveKonfiguration(self.ablage / "b.json", 1, leere_engine())
        ohne.uebernehmen(self.export(name="ohne.json"))
        self.assertIsNone(ohne.herkunft)
        self.assertNotIn("herkunft", json.loads((self.ablage / "b.json").read_text(encoding="utf-8")))


# ------------------------------------------------------------------
# E15: Reihenfolge und Fehler beim Speichern und Aktivieren
# ------------------------------------------------------------------

class TestE15(Basis):
    def test_reihenfolge_aufbau_speichern_aktivieren(self):
        protokoll = mock.Mock()
        with mock.patch.object(ak.EngineTabelle, "aus_konfiguration", wraps=EngineTabelle.aus_konfiguration) as bau, \
                mock.patch.object(ak.konf, "speichere_json_atomar", wraps=konf.speichere_json_atomar) as speichern, \
                mock.patch.object(self.engine, "tabelle_ersetzen", wraps=self.engine.tabelle_ersetzen) as aktivieren:
            protokoll.attach_mock(bau, "bau")
            protokoll.attach_mock(speichern, "speichern")
            protokoll.attach_mock(aktivieren, "aktivieren")
            self.assertTrue(self.ak.uebernehmen(self.export()).ok)
        self.assertEqual([c[0] for c in protokoll.mock_calls], ["bau", "speichern", "aktivieren"])

    def test_aktivierte_tabelle_ist_die_vorbereitete(self):
        erzeugt = []
        original = EngineTabelle.aus_konfiguration

        def merken(*a, **k):
            erzeugt.append(original(*a, **k))
            return erzeugt[-1]
        with mock.patch.object(ak.EngineTabelle, "aus_konfiguration", side_effect=merken):
            self.ak.uebernehmen(self.export())
        self.assertIs(self.engine.tabelle, erzeugt[0])

    def test_fehler_beim_tabellenaufbau(self):
        h = self.gueltig_uebernommen()
        for fehler in (mapping.ValidierungsFehler(["Baustein X ungültig"]), RuntimeError("defekt")):
            with self.subTest(fehler=type(fehler).__name__), \
                    mock.patch.object(ak.EngineTabelle, "aus_konfiguration", side_effect=fehler), \
                    mock.patch.object(ak.konf, "speichere_json_atomar") as speichern:
                r = self.ak.uebernehmen(self.export(konfig(ga="6/0/6")))
                self.assertFalse(r.ok)
                speichern.assert_not_called()
            self.unveraendert(h)

    def test_fehler_beim_schreiben_und_ersetzen(self):
        h = self.gueltig_uebernommen()
        for name, ziel in (("Schreiben (fsync)", "common.konfiguration.os.fsync"),
                           ("os.replace", "common.konfiguration.os.replace")):
            with self.subTest(name), mock.patch(ziel, side_effect=PermissionError(13, "Zugriff verweigert")):
                r = self.ak.uebernehmen(self.export(konfig(ga="6/0/6")))
            self.assertFalse(r.ok)
            self.assertTrue(any("Speichern fehlgeschlagen" in f for f in r.fehler), r.fehler)
            self.assertTrue(any("bisherige Konfiguration bleibt" in f for f in r.fehler))
            self.ohne_pfade(r)
            self.unveraendert(h)
            self.assertEqual([p.name for p in self.ablage.iterdir()], ["aktive_konfiguration.json"])   # keine .tmp

    def test_unerwarteter_fehler_beim_aktivieren(self):
        h = self.gueltig_uebernommen()
        alt = self.engine.tabelle
        with mock.patch.object(self.engine, "tabelle_ersetzen", side_effect=RuntimeError("Programmierfehler")):
            r = self.ak.uebernehmen(self.export(konfig(ga="6/0/6")))
        self.assertFalse(r.ok)
        self.assertTrue(any("Programmierfehler" in f for f in r.fehler))
        self.assertTrue(any("nicht aktiv" in f for f in r.fehler))
        self.assertIs(self.engine.tabelle, alt)
        self.assertEqual(self.ak.aktiv.zuordnungen[0].gruppenadresse, "1/0/1")
        self.assertNotEqual(self.hash(self.ziel), h)                   # gespeichert (so gemeldet)


# ------------------------------------------------------------------
# Neustart
# ------------------------------------------------------------------

class TestNeustart(Basis):
    def neu(self, engine=None):
        return AktiveKonfiguration(self.ziel, 1, engine or leere_engine())

    def test_uebernahme_und_wiederherstellung(self):
        self.ak.uebernehmen(self.export(konfig(ga="7/0/7")))
        engine = leere_engine()
        r = self.neu(engine).starten()
        self.assertEqual(r, Uebernahme(ok=True, name="Mapping A", anzahl=2, dateiname="aktive_konfiguration.json"))
        gespeichert = ie.importiere(json.loads(self.ziel.read_text(encoding="utf-8")), erwartetes_team=1)
        tabelle = EngineTabelle.aus_konfiguration(gespeichert)
        self.assertEqual(engine.tabelle.sendende_topics, tabelle.sendende_topics)
        self.assertEqual(befehl_ga(engine), "7/0/7")
        self.assertEqual(engine.knx_zu_mqtt("1/1/1", DPTBinary(0), 0.0), MappingEngine(tabelle).knx_zu_mqtt("1/1/1", DPTBinary(0), 0.0))

    def test_fehlende_datei_hinweis(self):
        engine = MappingEngine(EngineTabelle.aus_konfiguration(konfig()))
        r = self.neu(engine).starten()
        self.assertEqual((r.ok, r.fehler, r.dateiname), (False, (), "aktive_konfiguration.json"))
        self.assertEqual(len(r.hinweise), 1)
        self.assertIn("ohne Zuordnungen", r.hinweise[0])
        self.assertEqual(engine.tabelle.sendende_topics, frozenset())             # leere Tabelle
        self.ohne_pfade(r)

    def pruefe_startfehler(self, inhalt, teil):
        if isinstance(inhalt, bytes):
            self.ziel.write_bytes(inhalt)
        else:
            self.ziel.write_text(inhalt if isinstance(inhalt, str) else json.dumps(inhalt), encoding="utf-8")
        h = self.hash(self.ziel)
        engine = MappingEngine(EngineTabelle.aus_konfiguration(konfig()))
        s = self.neu(engine)
        r = s.starten()
        self.assertFalse(r.ok)
        self.assertTrue(any(teil in f for f in r.fehler), r.fehler)
        self.assertTrue(any("ohne Zuordnungen" in f for f in r.fehler))
        self.assertEqual(engine.tabelle.sendende_topics, frozenset())
        self.assertIsNone(s.aktiv)
        self.assertEqual(self.hash(self.ziel), h)                                 # nie gelöscht oder überschrieben
        self.ohne_pfade(r)

    def test_ungueltige_dateien_beim_start(self):
        ungueltig = ie.exportiere(konfig())
        ungueltig["zuordnungen"][0]["gruppenadresse"] = "0/0/0"
        falsche_herkunft = dict(ie.exportiere(konfig()), herkunft={"version": 0, "vorlage": None, "vorlage_version": None})
        faelle = {
            "ungültiger Inhalt": (ungueltig, "0/0/0"),
            "beschädigtes JSON": ('{"format": "transferarbeit-ga-mapping", ', "kein gültiges JSON"),
            "kein UTF-8": (b"\xff\xfe\x00", "UTF-8"),
            "fremdes Team": (ie.exportiere(konfig(team=2)), "Team 2"),
            "Vorlage": (ie.exportiere(konfig(team=None)), "Vorlage"),
            "ungültige Herkunft": (falsche_herkunft, "«herkunft»"),
            "zu viele Zuordnungen": (dict(ie.exportiere(konfig()), zuordnungen=[{}] * 501), "Zu viele Zuordnungen"),
        }
        for name, (inhalt, teil) in faelle.items():
            with self.subTest(name):
                self.pruefe_startfehler(inhalt, teil)

    def test_interne_groessengrenze(self):
        text = json.dumps(ie.exportiere(konfig()), indent=2).encode()           # Bytes: keine \r\n-Umwandlung
        self.pruefe_startfehler(text + b" " * (ak.INTERNE_MAX_BYTES + 1 - len(text)), "zu gross")
        self.ziel.write_bytes(text + b" " * (ak.INTERNE_MAX_BYTES - len(text)))
        self.assertEqual(self.ziel.stat().st_size, ak.INTERNE_MAX_BYTES)
        self.assertTrue(self.neu().starten().ok)                                  # genau an der Grenze gültig

    def test_grenze_auch_beim_lesen(self):
        text = json.dumps(ie.exportiere(konfig()))
        self.ziel.write_text(text + " " * (ak.INTERNE_MAX_BYTES + 10), encoding="utf-8")
        echt = ak.os.stat
        with mock.patch.object(ak.os, "stat", side_effect=lambda p, *a, **k: types.SimpleNamespace(st_size=10)
                               if Path(p) == self.ziel else echt(p, *a, **k)):
            r = self.neu().starten()
        self.assertFalse(r.ok)
        self.assertTrue(any("beim Lesen grösser" in f for f in r.fehler), r.fehler)

    def test_temporaere_datei_wird_ignoriert(self):
        (self.ablage / ".aktive_konfiguration.json.abc123.tmp").write_text(json.dumps(ie.exportiere(konfig())),
                                                                          encoding="utf-8")
        engine = leere_engine()
        r = self.neu(engine).starten()
        self.assertFalse(r.ok)
        self.assertEqual(r.fehler, ())
        self.assertEqual(engine.tabelle.sendende_topics, frozenset())

    def test_interne_grenze_begruendet(self):
        """Gespeicherte Datei bleibt weit unter der Grenze (Faktor ≤ 2,25 auf 1 MB, siehe aktive_konfig)."""
        self.assertEqual(ak.INTERNE_MAX_BYTES, 4 * 1024 * 1024)
        self.assertGreater(ak.INTERNE_MAX_BYTES, 2.25 * ie.MAX_DATEI_BYTES + 150_000)
        zuordnungen = [z(f"{i}", f"a/{i}", f"1/{i // 256}/{i % 256}",
                         uebersetzung={f"k{i}x{j}": "ON" for j in range(8)}) for i in range(1, 501)]
        k = mapping.MappingKonfiguration(name="Kurz", team=1, zuordnungen=zuordnungen)
        eingabe = len(json.dumps(ie.exportiere(k), ensure_ascii=False, separators=(",", ":")).encode())
        self.assertTrue(self.ak.uebernehmen(self.export(k)).ok)
        self.assertLess(self.ziel.stat().st_size / eingabe, 2.25)


# ------------------------------------------------------------------
# Nebenläufigkeit, Pfade, Isolation
# ------------------------------------------------------------------

class TestNebenlaeufigkeit(Basis):
    def test_parallele_uebernahmen_konsistent(self):
        a, b = self.export(konfig(ga="8/0/1", name="A"), name="a.json"), self.export(konfig(ga="8/0/2", name="B"), name="b.json")
        gleichzeitig, maximum, sperre = [0], [0], threading.Lock()
        echt = konf.speichere_json_atomar

        def zaehlend(*arg, **kw):
            with sperre:
                gleichzeitig[0] += 1
                maximum[0] = max(maximum[0], gleichzeitig[0])
            try:
                return echt(*arg, **kw)
            finally:
                with sperre:
                    gleichzeitig[0] -= 1
        ergebnisse = []
        with mock.patch.object(ak.konf, "speichere_json_atomar", side_effect=zaehlend):
            threads = [threading.Thread(target=lambda q=q: [ergebnisse.append(self.ak.uebernehmen(q)) for _ in range(15)])
                       for q in (a, b, a, b)]
            for t in threads:
                t.start()
            for t in threads:
                t.join(60)
        self.assertTrue(all(r.ok for r in ergebnisse) and len(ergebnisse) == 60)
        self.assertEqual(maximum[0], 1)                                           # nie gleichzeitig gespeichert
        gespeichert = ie.importiere(json.loads(self.ziel.read_text(encoding="utf-8")), erwartetes_team=1)
        self.assertEqual(befehl_ga(self.engine), gespeichert.zuordnungen[0].gruppenadresse)
        self.assertEqual(self.ak.aktiv.als_dict(), gespeichert.als_dict())


class TestOhnePfad(unittest.TestCase):
    def test_schreibweisen_und_sicherheitsnetz(self):
        pfad = Path(r"C:\Users\x\AppData\Local\Transferarbeit-GA\bridge\team1\aktive_konfiguration.json")
        for text in (f"Speichern fehlgeschlagen: {pfad} (x)", f"Fehler: {str(pfad)!r}", f"in {pfad.parent}\\.tmp",
                     str(pfad).replace("\\", "/")):
            with self.subTest(text=text):
                ergebnis = ak.ohne_pfad(text, pfad)
                self.assertNotIn("Users", ergebnis)
                self.assertIsNone(LAUFWERKSPFAD.search(ergebnis), ergebnis)
        self.assertEqual(ak.ohne_pfad(f"nicht gefunden: {pfad}", pfad), "nicht gefunden: aktive_konfiguration.json")
        self.assertEqual(ak.ohne_pfad(r"fremd D:\geheim\ordner\datei.txt bleibt?"), "fremd … bleibt?")
        self.assertEqual(ak.ohne_pfad(r"Netz \\server\freigabe\x.json Ende"), "Netz … Ende")
        self.assertEqual(ak.ohne_pfad("Zuordnung 3 «A»: Gruppenadresse 1/2/3"), "Zuordnung 3 «A»: Gruppenadresse 1/2/3")


class TestPruefungen7_3c(Basis):
    """Gezielte Prüfungen AP7.3c: Surrogate, Grössengrenze (Worst Case), Fehler nach dem Speichern."""

    def test_einzelnes_surrogat_wird_vor_dem_speichern_abgelehnt(self):
        h = self.gueltig_uebernommen()
        roh = json.dumps(ie.exportiere(konfig(ga="9/0/9"))).encode()
        boese = self.ordner / "surrogat.json"
        boese.write_bytes(roh.replace(b'"bezeichnung": "Licht schalten"', b'"bezeichnung": "' + bytes([92]) + b'ud800"', 1))
        with mock.patch.object(ak.konf, "speichere_json_atomar") as speichern:
            r = self.ak.uebernehmen(boese)
            speichern.assert_not_called()
        self.assertFalse(r.ok)
        self.assertIn("Surrogate", r.fehler[0])
        self.unveraendert(h)
        r = self.ak.uebernehmen(boese)                                           # ohne Mock: ebenso
        self.assertFalse(r.ok)
        self.assertEqual([p.name for p in self.ablage.iterdir()], ["aktive_konfiguration.json"])   # keine .tmp

    def test_worst_case_grenze_rechnerisch(self):
        """Nachweis aus aktive_konfig: gespeichert ≤ 2,25 · 1 MB + 500 · 68 + 200 B < INTERNE_MAX_BYTES."""
        schranke = 2.25 * ie.MAX_DATEI_BYTES + ie.MAX_ZUORDNUNGEN * 68 + 200
        self.assertEqual(int(schranke), 2_393_496)
        self.assertGreater(ak.INTERNE_MAX_BYTES / schranke, 1.7)

    def test_worst_case_kurzeste_eintraege(self):
        """Grösste Einrückungswirkung: einbuchstabige Schlüssel auf «0» (5.001, mqtt_zu_knx), keine optionalen Felder."""
        zeichen = [c for c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ!#$%&()*+-.;<=>?@[]^_`{|}~"]
        zuordnungen = [{"bezeichnung": f"{i}", "topic": f"a/{i}", "gruppenadresse": f"1/0/{i}", "dpt": "5.001",
                        "richtung": "mqtt_zu_knx", "uebersetzung": {c: "0" for c in zeichen}} for i in range(1, 41)]
        daten = {"format": ie.FORMAT, "format_version": 1, "art": "team", "team": 1, "name": "W", "zuordnungen": zuordnungen}
        eingabe = json.dumps(daten, ensure_ascii=False, separators=(",", ":")).encode()
        r = self.ak.uebernehmen(self.datei(eingabe, "worst.json"))
        self.assertTrue(r.ok, r.fehler)
        gespeichert = self.ziel.stat().st_size
        self.assertLessEqual(gespeichert, 2.25 * len(eingabe) + len(zuordnungen) * 68 + 200)
        self.assertGreater(gespeichert / len(eingabe), 2.0)                       # Fall liegt nahe an der Schranke

    def test_nach_aktivierungsfehler_erneuter_versuch_und_neustart(self):
        self.gueltig_uebernommen()
        neu = self.export(konfig(ga="6/0/6", name="Neu"), herkunft={"version": 2, "vorlage": None, "vorlage_version": None})
        with mock.patch.object(self.engine, "tabelle_ersetzen", side_effect=RuntimeError("Programmierfehler")):
            r = self.ak.uebernehmen(neu)
        self.assertFalse(r.ok)
        self.assertEqual((self.ak.aktiv.name, self.ak.herkunft), ("Mapping A", None))   # aktiv/herkunft = laufende Tabelle
        self.assertEqual(befehl_ga(self.engine), "1/0/1")
        r = self.ak.uebernehmen(neu)                                             # erneuter Versuch gelingt
        self.assertTrue(r.ok, r.fehler)
        self.assertEqual((befehl_ga(self.engine), self.ak.aktiv.name, self.ak.herkunft["version"]), ("6/0/6", "Neu", 2))
        with mock.patch.object(self.engine, "tabelle_ersetzen", side_effect=RuntimeError("Programmierfehler")):
            self.assertFalse(self.ak.uebernehmen(self.export(konfig(ga="6/0/7"), name="dritte.json")).ok)
        engine = leere_engine()
        s = AktiveKonfiguration(self.ziel, 1, engine)
        self.assertTrue(s.starten().ok)                                          # Neustart: gespeicherte Datei
        self.assertEqual(befehl_ga(engine), "6/0/7")


class TestIsolation(unittest.TestCase):
    VERBOTEN =("paho", "xknx", "webview", "tkinter", "sqlite3", "dozent", "socket", "subprocess", "common.mqtt_hilfe",
                "common.datenbank")

    def test_importe_und_keine_festen_werte(self):
        for name in ("einstellungen", "aktive_konfig"):
            baum = ast.parse((_pfad.SRC / "bridge" / f"{name}.py").read_text(encoding="utf-8"))
            importe = [a.name for k in ast.walk(baum) if isinstance(k, ast.Import) for a in k.names]
            importe += [("." * k.level) + (k.module or "") for k in ast.walk(baum) if isinstance(k, ast.ImportFrom)]
            texte = [k.value for k in ast.walk(baum) if isinstance(k, ast.Constant) and isinstance(k.value, str)]
            with self.subTest(modul=name):
                for imp in importe:
                    self.assertFalse(any(imp.lstrip(".") == v or imp.lstrip(".").startswith(v + ".") for v in self.VERBOTEN), imp)
                self.assertEqual([t for t in texte if re.search(r"\b\d{1,2}/\d/\d{1,3}\b", t)], [])
                self.assertEqual([t for t in texte if re.search(r"team\d|hallenbad|B-TGA|Buero|EIN_AUS", t, re.I)], [])

    def test_bausteine_bleiben_leer(self):
        quelle = (_pfad.SRC / "bridge" / "aktive_konfig.py").read_text(encoding="utf-8")
        self.assertNotIn("fabriken=", quelle.split('"""', 2)[2])                 # immer Standard fabriken=()
        self.assertNotIn("BAUSTEINE", quelle)


if __name__ == "__main__":
    unittest.main()

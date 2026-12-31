"""
AP14.5 und AP14.6/AP14.7: Fensterverwaltung des Statusfensters (mit nachgebildetem webview) und Oberfläche statisch.

Das echte Fensterverhalten von pywebview 6.2.1 (zweites Fenster, getrennte JS-API, Rückfrage, Beenden) ist im
Machbarkeitstest tests/pywebview_test/ap14_zweites_fenster.py nachgewiesen (AP14.1).

F1  L-1/L-2: Öffnen, erneutes Öffnen holt hervor, gleichzeitiges Öffnen ergibt ein Fenster
F2  L-3: Statusfenster schliessen, danach neu öffnen
F3  L-4/L-6: Hauptfenster «closed» schliesst das Statusfenster mit; danach kein Öffnen mehr
F4  Einhängen nur mit echtem webview.Window; app.statusanzeige_einrichten; bestehender Start unverändert
F5  Oberfläche statisch: Knopf, Skripte, Aufrufe, verbotene Muster (K-14)
"""

import re
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import _pfad  # noqa: F401 (macht src/ importierbar)
from test_app import VERBOTEN

from dozent import app
from dozent import statusanzeige as sa
from dozent.mappings import MappingVerwaltung

WEB = _pfad.SRC / "web"


class Ereignis:
    def __init__(self):
        self.handler = []

    def __iadd__(self, h):
        self.handler.append(h)
        return self

    def ausloesen(self):
        for h in list(self.handler):
            h()


class FakeFenster:
    def __init__(self, titel="", **kw):
        self.titel, self.kw = titel, kw
        self.events = mock.Mock()
        self.events.closed = Ereignis()
        self.aufrufe = []

    def restore(self):
        self.aufrufe.append("restore")

    def show(self):
        self.aufrufe.append("show")

    def destroy(self):
        self.aufrufe.append("destroy")
        self.events.closed.ausloesen()


class FakeWebview:
    Window = FakeFenster

    def __init__(self):
        self.erstellt = []

    def create_window(self, titel, url=None, js_api=None, **kw):
        f = FakeFenster(titel, url=url, js_api=js_api, **kw)
        self.erstellt.append(f)
        return f


class Basis(unittest.TestCase):
    def setUp(self):
        self.wv = FakeWebview()
        self.api = object()
        self.sf = sa.Statusfenster(self.api, WEB / "statusanzeige.html", webview_modul=self.wv)
        self.haupt = FakeFenster("Haupt")
        self.assertTrue(self.sf.haupt_einhaengen(self.haupt))


class TestF1Oeffnen(Basis):
    def test_f1_oeffnen_und_hervorholen(self):
        self.assertEqual(self.sf.oeffnen(), {"zustand": "neu"})
        f = self.wv.erstellt[0]
        self.assertEqual(f.titel, sa.TITEL)
        self.assertIs(f.kw["js_api"], self.api)
        self.assertEqual(f.kw["url"], str(WEB / "statusanzeige.html"))
        self.assertIs(f.kw["confirm_close"], False)
        self.assertEqual(self.sf.oeffnen(), {"zustand": "vorhanden"})
        self.assertEqual(f.aufrufe, ["restore", "show"])
        self.assertEqual(len(self.wv.erstellt), 1)

    def test_f1_gleichzeitig(self):
        ergebnisse = []
        faeden = [threading.Thread(target=lambda: ergebnisse.append(self.sf.oeffnen()["zustand"])) for _ in range(8)]
        for t in faeden:
            t.start()
        for t in faeden:
            t.join(5)
        self.assertEqual(sorted(ergebnisse), ["neu"] + ["vorhanden"] * 7)
        self.assertEqual(len(self.wv.erstellt), 1)

    def test_f1_nicht_bereit(self):
        sf = sa.Statusfenster(self.api, "x.html", webview_modul=self.wv)
        with self.assertRaises(sa.StatusfensterFehler) as k:
            sf.oeffnen()
        self.assertEqual(k.exception.art, "nicht_verfuegbar")


class TestF2Schliessen(Basis):
    def test_f2_schliessen_und_neu_oeffnen(self):
        self.sf.oeffnen()
        self.wv.erstellt[0].destroy()
        self.assertFalse(self.sf.offen)
        self.assertEqual(self.sf.oeffnen(), {"zustand": "neu"})
        self.assertEqual(len(self.wv.erstellt), 2)
        self.assertEqual(self.haupt.aufrufe, [])                                 # Hauptfenster unberührt


class TestF3Beenden(Basis):
    def test_f3_hauptfenster_schliesst_statusfenster(self):
        self.sf.oeffnen()
        status = self.wv.erstellt[0]
        self.haupt.events.closed.ausloesen()
        self.assertEqual(status.aufrufe, ["destroy"])
        self.assertFalse(self.sf.offen)
        with self.assertRaises(sa.StatusfensterFehler) as k:
            self.sf.oeffnen()
        self.assertEqual(k.exception.art, "beendet")

    def test_f3_ohne_offenes_statusfenster(self):
        self.haupt.events.closed.ausloesen()
        with self.assertRaises(sa.StatusfensterFehler):
            self.sf.oeffnen()
        self.assertEqual(self.wv.erstellt, [])

    def test_f3_fehler_beim_schliessen_nur_protokolliert(self):
        self.sf.oeffnen()
        self.wv.erstellt[0].destroy = mock.Mock(side_effect=RuntimeError("x"))
        with self.assertLogs("dozent.statusanzeige", "ERROR"):
            self.haupt.events.closed.ausloesen()


class TestF4Einrichten(unittest.TestCase):
    def test_f4_nur_mit_echtem_fenster(self):
        sf = sa.Statusfenster(object(), "x.html", webview_modul=FakeWebview())
        self.assertFalse(sf.haupt_einhaengen(mock.Mock(name="fenster")))
        self.assertFalse(sf.bereit)

    def test_f4_app_einrichten(self):
        with tempfile.TemporaryDirectory(prefix="ap14_") as ordner:
            _, api, _ = app.vorbereiten(Path(ordner) / "dozent.db", simulatoren=mock.Mock(), monitor=mock.Mock())
            self.assertIsNone(app.statusanzeige_einrichten(api, mock.Mock(name="fenster")))   # nachgebildet: gesperrt
            self.assertIsNone(api._statusfenster)
            echt = FakeFenster()
            with mock.patch("dozent.statusanzeige.Statusfenster._webview_laden", return_value=FakeWebview()):
                sf = app.statusanzeige_einrichten(api, echt)
            self.assertIsNotNone(sf)
            self.assertIs(api._statusfenster, sf)
            self.assertIsInstance(api._status_api, sa.StatusApi)
            self.assertEqual(len(echt.events.closed.handler), 1)
            self.assertEqual(app.STATUS_HTML_DATEI, app.HTML_DATEI.parent / "statusanzeige.html")
            self.assertTrue(app.STATUS_HTML_DATEI.is_file())

    def test_f4_fehler_sperrt_nur_die_statusanzeige(self):
        with mock.patch.object(app, "StatusApi", side_effect=RuntimeError("x")):
            with self.assertLogs("dozent.app", "ERROR"):
                self.assertIsNone(app.statusanzeige_einrichten(mock.Mock(), mock.Mock()))


class TestF5Oberflaeche(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (WEB / "statusanzeige.html").read_text(encoding="utf-8")
        cls.js = (WEB / "statusanzeige.js").read_text(encoding="utf-8")
        cls.css = (WEB / "statusanzeige.css").read_text(encoding="utf-8")
        cls.index = (WEB / "index.html").read_text(encoding="utf-8")
        cls.app_js = (WEB / "app.js").read_text(encoding="utf-8")

    def test_f5_knopf_im_hauptfenster(self):
        self.assertIn('<button type="button" id="btn-statusanzeige" data-aktion="statusanzeige" disabled>'
                      'Statusanzeige öffnen</button>', self.index)
        self.assertEqual(self.index.count("<script"), 4)                         # kein zusätzliches Skript
        self.assertEqual(self.app_js.count('aufrufen("statusfenster_oeffnen")'), 1)
        self.assertIn('el("btn-statusanzeige").addEventListener("click", () => mitSperre(statusanzeigeOeffnenAktion))',
                      self.app_js)

    def test_f5_eigene_seite(self):
        self.assertIn('<script src="statusanzeige.js" defer></script>', self.html)
        self.assertIn('<link rel="stylesheet" href="statusanzeige.css">', self.html)
        self.assertNotIn("<script>", self.html)
        for datei in re.findall(r'(?:src|href)="([^"]+)"', self.html):
            self.assertTrue((WEB / datei).is_file(), datei)
        for name, inhalt in (("statusanzeige.html", self.html), ("statusanzeige.js", self.js),
                             ("statusanzeige.css", self.css)):
            for muster in VERBOTEN + ("http://", "https://", "@import", "url("):
                self.assertNotIn(muster, inhalt, f"{muster} in {name}")

    def test_f5_nur_lesender_aufruf(self):
        self.assertEqual(set(re.findall(r"pywebview\.api\.([a-z_]+)", self.js)), {"statusanzeige_abrufen"})
        for muster in ("aufrufen(", "fetch(", "XMLHttpRequest", "WebSocket", "innerText =", ".src =", ".href ="):
            self.assertNotIn(muster, self.js, muster)
        self.assertIn("element.textContent = String(text)", self.js)
        self.assertIn("setTimeout(abfrageUndPlanen, ABFRAGE_MS)", self.js)
        self.assertIn("if (st.laeuft) return;", self.js)                        # nie zwei Abfragen gleichzeitig

    def test_f5_hinweise_und_kennzeichnungen(self):
        for text in ("Nur Anzeige – es wird nichts geschaltet oder gesendet.",
                     "Der KNX-Verbindungszustand wird nicht über", "Einstufung durch die Anzeige",
                     "spätere Regeln überschreiben frühere", "nach 15 s ohne Aktualisierung als veraltet"):
            self.assertIn(text, re.sub(r"\s+", " ", self.html), text)
        for text in ("Einstufung durch die Anzeige (keine Meldung des Simulators)", "Meldung des Simulators",
                     "Bridge (MQTT-Verbindung)", "gespeicherte Meldung", "veraltet seit", "nicht bestätigt",
                     "Keine Verbindung zum Broker"):
            self.assertIn(text, self.js, text)
        # keine Animation und kein Übergang (Entscheid 31.12.2026 nach Lastmessung R-5: Puls entfernt)
        for muster in ("animation", "@keyframes", "transition"):
            self.assertNotIn(muster, self.css.replace("Keine Animation", ""), muster)


if __name__ == "__main__":
    unittest.main()

"""
Unit-Tests des Sendewerks, Etappe 7.4b (Detailkonzept AP7.0c, Kapitel 7.3–7.5.3, 10: T-P2, T-AB, T-LAST).

Alle Tests laufen offline mit simulierter Uhr (exakte Brüche) und einem Fake-KNX-Sender (Sendedauer 0, r_eff = r).
In jedem Test wird die Bilanz (7.5.3) nach jedem Verarbeitungsschritt geprüft, dazu die Regeln «kein ausgeführter
Befehl älter als g», «Reihenfolge erhalten» und «Abstand ≥ 1/r».

Zuordnung: T-LAST-8 (Grenzwerte von bridge.json) ist in AP7.1 erledigt (tests/grundlagen/test_konfiguration.py).
Die Übergabe aus dem Paho-Thread (call_soon_threadsafe), das tatsächliche Senden über xknx und die Protokollierung
folgen in AP7.4c bzw. AP7.4e. Testdaten sind neutral.
"""

import ast
import unittest
from fractions import Fraction
from unittest import mock

import _pfad

from bridge import sendewerk as sw
from bridge.engine import FEHLER, HINWEIS, KnxBefehl, Meldung
from bridge.sendewerk import ZAEHLER, Sendewerk
from common import dpt, konfiguration

F = Fraction
WERT = {"1.001": "ON", "1.007": "INCREASE", "1.008": "DOWN", "5.001": "50"}
_NUTZDATEN = {d: dpt.zu_knx(d, dpt.mqtt_zu_wert(d, w)) for d, w in WERT.items()}


def befehl(quelle, dpt_nr="1.001", ga="1/0/1"):
    return KnxBefehl(ga=ga, dpt=dpt_nr, nutzdaten=_NUTZDATEN[dpt_nr], quelle=quelle)


def fahr(quelle, ga="2/0/1"):
    return befehl(quelle, "1.008", ga)


def stop(quelle, ga="2/1/1"):
    return befehl(quelle, "1.007", ga)


class Uhr:
    def __init__(self):
        self.t = F(0)

    def __call__(self):
        return self.t


class Pruefstand:
    """Sendewerk mit simulierter Uhr, Fake-KNX-Sender und Prüfung von Bilanz und Regeln nach jedem Schritt."""

    def __init__(self, test, r=20, q=100, g=2.0, verbunden=True, tabelle=None):
        self.test = test
        self.uhr = Uhr()
        self.meldungen = []          # (Zeit, Meldung)
        self.werk = Sendewerk(r, q, g, self.uhr, verbunden=verbunden, tabelle=tabelle,
                              melden=lambda m: self.meldungen.append((self.uhr.t, m)))
        self.r, self.g = r, F(g)
        self.annahme = {}            # Quelle → Zeitstempel
        self.gesendet = []           # (Zeit, Befehl)
        self.reihenfolge = []        # Quelle in Annahmereihenfolge (nur angenommene)
        self.fehler_fuer = set()     # Quellen mit simuliertem Sendefehler
        self.automatisch = True      # vor dem Vorstellen der Uhr alle früher fälligen Sendungen ausführen

    def pruefen(self):
        self.test.assertTrue(self.werk.bilanz_ok(), self.werk.zaehler)

    def an(self, b, t=None, tabelle=None):
        if t is not None:
            if self.automatisch:
                self.senden_bis(t, inklusiv=False)                 # gleichzeitig: Annahme zuerst
            self.uhr.t = F(t)
        ok = self.werk.annehmen(b, angenommen=self.uhr.t, tabelle=tabelle if tabelle is not None else self.werk.tabelle)
        self.annahme[b.quelle] = self.uhr.t
        if ok:
            self.reihenfolge.append(b.quelle)
        self.pruefen()
        return ok

    def senden_bis(self, t, inklusiv=True):
        """Führt alle Sendeschritte bis Zeit t (einschliesslich bzw. ausschliesslich) aus (Fake-KNX, Sendedauer 0)."""
        t = F(t)
        for _ in range(100_000):
            f = self.werk.faellig_ab()
            if f is None or max(F(f), self.uhr.t) > t or (not inklusiv and max(F(f), self.uhr.t) == t):
                break
            self.uhr.t = max(F(f), self.uhr.t)
            b = self.werk.entnehmen()
            self.pruefen()
            if b is not None:
                self.gesendet.append((self.uhr.t, b))
                self.werk.gesendet(b, "simuliert" if b.quelle in self.fehler_fuer else None)
                self.pruefen()
        self.uhr.t = max(self.uhr.t, t)
        self.regeln()

    def regeln(self):
        zeiten = [z for z, _ in self.gesendet]
        for a, b in zip(zeiten, zeiten[1:]):
            self.test.assertGreaterEqual(b - a, F(1, self.r))                        # Abstand ≥ 1/r
        for z, b in self.gesendet:
            self.test.assertLessEqual(z - self.annahme[b.quelle], self.g)            # nie älter als g
        quellen = [b.quelle for _, b in self.gesendet]
        positionen = [self.reihenfolge.index(q) for q in quellen]
        self.test.assertEqual(positionen, sorted(positionen))                       # Reihenfolge erhalten

    @property
    def z(self):
        return self.werk.zaehler

    @property
    def gesendete_quellen(self):
        return [b.quelle for _, b in self.gesendet]

    def texte(self):
        return [m.text for _, m in self.meldungen]


def simuliere(test, r, q, g, zeiten, reihenfolge="annahme_zuerst"):
    """
    Ereignisdiskreter Lauf: Eingänge zu den Zeitpunkten `zeiten` (Brüche), Senden so früh wie erlaubt, bis die
    Warteschlange leer ist. Gleichzeitige Ereignisse in der angegebenen Reihenfolge. Bilanz nach jedem Schritt.
    """
    uhr = Uhr()
    werk = Sendewerk(r, q, g, uhr, verbunden=True)
    annahme, gesendet = [], []
    erste = {"abgelehnt_ueberlast": None, "abgelaufen": None}
    vorher = dict(werk.zaehler)
    i, n = 0, len(zeiten)
    while True:
        f = werk.faellig_ab()
        ta = zeiten[i] if i < n else None
        if ta is None and f is None:
            break
        ts = None if f is None else max(F(f), uhr.t)
        if ta is not None and (ts is None or ta < ts or (ta == ts and reihenfolge == "annahme_zuerst")):
            uhr.t = ta
            werk.annehmen(KnxBefehl("1/0/1", "1.001", _NUTZDATEN["1.001"], str(i)), angenommen=ta)
            annahme.append(ta)
            i += 1
        else:
            uhr.t = ts
            b = werk.entnehmen()
            if b is not None:
                gesendet.append((uhr.t, int(b.quelle)))
                werk.gesendet(b)
        z = werk.zaehler
        for k in erste:
            if erste[k] is None and z[k] > vorher[k]:
                erste[k] = uhr.t
        vorher = z
        if not werk.bilanz_ok():
            test.fail(f"Bilanz verletzt bei t={uhr.t}: {z}")
    for (a, ia), (b, ib) in zip(gesendet, gesendet[1:]):
        test.assertGreaterEqual(b - a, F(1, r))
        test.assertLess(ia, ib)
    for t, nr in gesendet:
        test.assertLessEqual(t - annahme[nr], F(g))
    return {"z": werk.zaehler, "erste_ablehnung": erste["abgelehnt_ueberlast"], "erster_ablauf": erste["abgelaufen"],
            "gesendet": gesendet}


def gleichmaessig(lam, T):
    lam = F(lam)
    zeiten, k = [], 0
    while F(k) / lam < T:
        zeiten.append(F(k) / lam)
        k += 1
    return zeiten


# ------------------------------------------------------------------
# Schnittstelle und Grundverhalten
# ------------------------------------------------------------------

class TestSchnittstelle(unittest.TestCase):
    def test_zwoelf_zaehler_und_wartend(self):
        self.assertEqual(ZAEHLER, ("eingegangen", "angenommen", "abgelehnt_ueberlast", "abgelehnt_getrennt",
                                   "abgelehnt_beenden", "ausgefuehrt", "sendefehler", "abgelaufen",
                                   "verworfen_abhaengig", "verworfen_unterbruch", "verworfen_konfigwechsel",
                                   "verworfen_beenden"))
        p = Pruefstand(self)
        self.assertEqual(p.z, dict.fromkeys(ZAEHLER, 0) | {"wartend": 0})

    def test_ungueltige_parameter(self):
        for kw in ({"telegrammrate": 0}, {"telegrammrate": 2.5}, {"telegrammrate": True}, {"warteschlange_max": 0},
                   {"gueltigkeit_s": 0}, {"gueltigkeit_s": -1}, {"gueltigkeit_s": "2"}):
            args = {"telegrammrate": 20, "warteschlange_max": 100, "gueltigkeit_s": 2.0} | kw
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                Sendewerk(args["telegrammrate"], args["warteschlange_max"], args["gueltigkeit_s"], Uhr())
        with self.assertRaises(TypeError):
            Sendewerk(20, 100, 2.0, uhr=5)

    def test_nur_knx_befehle(self):
        p = Pruefstand(self)
        with self.assertRaises(TypeError):
            p.werk.annehmen(("1/0/1", "ON"))

    def test_gesendet_nur_fuer_entnommenen_befehl(self):
        p = Pruefstand(self)
        p.an(befehl("A"))
        with self.assertRaises(RuntimeError):
            p.werk.gesendet(befehl("A"))
        b = p.werk.entnehmen()
        self.assertIsNone(p.werk.entnehmen())                     # bis zur Bestätigung nichts weiter
        self.assertIsNone(p.werk.faellig_ab())
        self.assertIs(p.werk.im_versand, b)
        self.assertTrue(p.werk.bilanz_ok())                       # Befehl im Versand zählt mit
        with self.assertRaises(RuntimeError):
            p.werk.gesendet(befehl("A"))                          # anderes Objekt
        p.werk.gesendet(b)
        self.assertEqual(p.z["ausgefuehrt"], 1)

    def test_standard_getrennt_bis_zur_meldung(self):
        werk = Sendewerk(20, 100, 2.0, Uhr())
        self.assertFalse(werk.verbunden)
        self.assertFalse(werk.annehmen(befehl("A")))
        self.assertEqual(werk.zaehler["abgelehnt_getrennt"], 1)

    def test_keine_uhr_threads_oder_netz(self):
        baum = ast.parse((_pfad.SRC / "bridge" / "sendewerk.py").read_text(encoding="utf-8"))
        importe = sorted({("." * k.level) + (k.module or "") for k in ast.walk(baum) if isinstance(k, ast.ImportFrom)}
                         | {a.name for k in ast.walk(baum) if isinstance(k, ast.Import) for a in k.names})
        self.assertEqual(importe, [".engine", "collections", "dataclasses", "fractions"])

        def verboten(*a, **k):
            raise AssertionError("Uhr, Timer oder Thread verwendet")
        with mock.patch("time.time", verboten), mock.patch("time.monotonic", verboten), \
                mock.patch("time.sleep", verboten), mock.patch("threading.Thread.start", verboten):
            p = Pruefstand(self)
            for i in range(5):
                p.an(befehl(f"X{i}"))
            p.senden_bis(1)
            p.werk.beenden()
        self.assertEqual(p.z["ausgefuehrt"], 5)


# ------------------------------------------------------------------
# T-P2
# ------------------------------------------------------------------

class TestP2(unittest.TestCase):
    def test_t_p2_1_ueberlast(self):
        p = Pruefstand(self)
        self.assertTrue(all(p.an(befehl(f"X{i}")) for i in range(100)))
        self.assertFalse(p.an(befehl("X100")))
        self.assertEqual((p.z["abgelehnt_ueberlast"], p.z["wartend"]), (1, 100))
        self.assertTrue(any("Warteschlange voll (100 Befehle)" in t for t in p.texte()))

    def test_t_p2_2_abgelaufen_vor_dem_senden(self):
        p = Pruefstand(self, r=1, g=2.0)
        for q in "ABCD":
            p.an(befehl(q), 0)
        p.senden_bis(10)
        self.assertEqual(p.gesendete_quellen, ["A", "B", "C"])
        self.assertEqual(p.z["abgelaufen"], 1)
        self.assertTrue(any("«D» abgelaufen (wartete 3 s, Gültigkeit 2 s)" in t for t in p.texte()))

    def test_t_p2_3_gemischte_folge(self):
        p = Pruefstand(self, r=1, g=2.0)
        for q in "ABCD":
            p.an(befehl(q), 0)
        p.senden_bis(F(5, 2))
        p.an(befehl("E"), 3)
        p.senden_bis(10)
        self.assertEqual(p.gesendete_quellen, ["A", "B", "C", "E"])
        self.assertEqual(p.z["abgelaufen"], 1)

    def test_t_p2_4_bereinigung_bei_voller_warteschlange(self):
        p = Pruefstand(self, r=1, q=3, g=1.0)
        p.automatisch = False                                     # Sender steht (nur die Annahmeseite wird geprüft)
        p.an(befehl("A"), 0)
        p.an(befehl("B"), 0)
        p.an(befehl("C"), 1)
        self.assertFalse(p.an(befehl("Voll"), 1))                 # voll, nichts abgelaufen
        self.assertTrue(p.an(befehl("D"), F(3, 2)))                # A, B abgelaufen → Platz
        self.assertEqual((p.z["abgelaufen"], p.z["wartend"], p.z["abgelehnt_ueberlast"]), (2, 2, 1))

    def test_t_p2_5_rate(self):
        p = Pruefstand(self, r=20)
        for i in range(40):
            p.an(befehl(f"X{i}"), 0)
        p.senden_bis(10)
        zeiten = [z for z, _ in p.gesendet]
        self.assertEqual(len(zeiten), 40)
        self.assertTrue(all(b - a == F(1, 20) for a, b in zip(zeiten, zeiten[1:])))   # genau 50 ms
        self.assertEqual(zeiten[-1] - zeiten[0], F(39, 20))                          # etwa 2 s

    def test_t_p2_6_unterbruch(self):
        p = Pruefstand(self)
        for i in range(5):
            p.an(befehl(f"X{i}"), 0)
        p.werk.verbindung(False)
        self.assertEqual((p.z["verworfen_unterbruch"], p.z["wartend"]), (5, 0))
        self.assertIn("KNX getrennt: 5 ausstehende Befehle verworfen.", p.texte())
        self.assertFalse(p.an(befehl("Y"), 1))
        self.assertEqual(p.z["abgelehnt_getrennt"], 1)
        p.werk.verbindung(True)
        p.senden_bis(5)
        self.assertEqual(p.gesendet, [])                           # nichts nachgesendet

    def test_t_p2_7_sendefehler_ohne_wiederholung(self):
        p = Pruefstand(self)
        p.fehler_fuer = {"A"}
        p.an(befehl("A"), 0)
        p.an(befehl("B"), 0)
        p.senden_bis(1)
        self.assertEqual(p.gesendete_quellen, ["A", "B"])          # A einmal versucht, nicht wiederholt
        self.assertEqual((p.z["sendefehler"], p.z["ausgefuehrt"]), (1, 1))
        self.assertTrue(any("«A»: Sendefehler (simuliert) – keine Wiederholung" in t for t in p.texte()))

    def test_t_p2_8_andere_werte_aus_bridge_json(self):
        k = konfiguration.pruefe_bridge_konfiguration({"team": 1, "broker": "broker.test", "telegrammrate": 2, "warteschlange_max": 3,
                                                        "gueltigkeit_s": 0.5})
        p = Pruefstand(self, r=k.telegrammrate, q=k.warteschlange_max, g=k.gueltigkeit_s)
        self.assertTrue(all(p.an(befehl(q), 0) for q in "ABC"))
        self.assertFalse(p.an(befehl("D"), 0))                    # q = 3
        p.senden_bis(5)
        self.assertEqual(p.gesendet[0][0], 0)
        self.assertEqual([z for z, _ in p.gesendet], [0, F(1, 2)])                # Abstand 1/r = 0,5 s
        self.assertEqual((p.gesendete_quellen, p.z["abgelaufen"]), (["A", "B"], 1))  # C: 1 s > g = 0,5 s

    def test_t_p2_9_einzelbefehl_ohne_verzoegerung(self):
        p = Pruefstand(self)
        p.an(befehl("A"), 0)
        p.senden_bis(0)
        p.an(befehl("B"), 10)
        self.assertLessEqual(p.werk.faellig_ab(), 10)             # sofort sendbar
        p.senden_bis(10)
        p.an(befehl("C"), F(1001, 100))                            # 10 ms nach B
        p.senden_bis(11)
        self.assertEqual([z for z, _ in p.gesendet], [0, 10, F(201, 20)])   # C nach genau einem Abstand (10,05 s)

    def test_t_p2_10_beenden(self):
        p = Pruefstand(self)
        for q in "ABC":
            p.an(befehl(q), 0)
        z = p.werk.beenden()
        self.assertEqual((z["verworfen_beenden"], z["wartend"]), (3, 0))
        self.assertFalse(p.an(befehl("D"), 1))
        self.assertEqual(p.z["abgelehnt_beenden"], 1)
        p.senden_bis(5)
        self.assertEqual(p.gesendet, [])
        self.assertIsNone(p.werk.entnehmen())
        self.assertIn("Beenden: 3 ausstehende Befehle verworfen.", p.texte())
        self.assertTrue(any(t.startswith("Sendewerk beendet, Zählerstand: eingegangen 3") for t in p.texte()))
        self.assertEqual(p.werk.beenden(), p.z)                    # wiederholbar, ohne Wirkung

    def test_beenden_mit_befehl_im_versand(self):
        p = Pruefstand(self)
        p.an(befehl("A"), 0)
        p.an(befehl("B"), 0)
        b = p.werk.entnehmen()
        p.werk.beenden()
        self.assertTrue(p.werk.bilanz_ok())
        p.werk.gesendet(b)
        self.assertEqual((p.z["ausgefuehrt"], p.z["verworfen_beenden"]), (1, 1))
        self.assertTrue(p.werk.bilanz_ok())

    def test_t_p2_11_abhaengig_und_abgelaufen_einmal_gezaehlt(self):
        p = Pruefstand(self, r=1, g=2.0)
        for q in ("X1", "X2", "X3"):
            p.an(befehl(q), 0)
        p.an(fahr("F"), 0)
        p.an(stop("S"), F(1, 2))
        p.senden_bis(10)
        self.assertEqual((p.z["abgelaufen"], p.z["verworfen_abhaengig"]), (2, 0))
        self.assertNotIn("S", p.gesendete_quellen)

    def test_t_p2_12_abgelehnter_fahrbefehl_einmal_gezaehlt(self):
        p = Pruefstand(self, q=1)
        p.an(befehl("X"), 0)
        self.assertFalse(p.an(fahr("F"), 0))
        self.assertEqual(p.z["abgelehnt_ueberlast"], 1)
        self.assertEqual(sum(p.z[k] for k in sw.ENDZUSTAENDE), 0)  # Vermerk «verworfen» in keinem Zähler

    def test_t_p2_13_konfigwechsel(self):
        t1, t2 = object(), object()
        p = Pruefstand(self, tabelle=t1)
        for i in range(4):
            p.an(befehl(f"X{i}"), 0, tabelle=t1)
        p.werk.konfigwechsel(t2)
        self.assertEqual((p.z["verworfen_konfigwechsel"], p.z["wartend"]), (4, 0))
        self.assertIn("Konfigurationswechsel: 4 ausstehende Befehle verworfen.", p.texte())
        self.assertTrue(p.werk.bilanz_ok())


class TestTabellenverweis(unittest.TestCase):
    """E-7.4-7: Befehle einer älteren Engine-Tabelle werden nie gesendet, auch wenn sie nach dem Wechsel eintreffen."""

    def test_spaeter_eintreffender_alter_befehl(self):
        alt, neu = object(), object()
        p = Pruefstand(self, tabelle=alt)
        p.werk.konfigwechsel(neu)
        self.assertFalse(p.an(befehl("Alt"), 0, tabelle=alt))
        self.assertTrue(p.an(befehl("Neu"), 0, tabelle=neu))
        p.senden_bis(1)
        self.assertEqual(p.gesendete_quellen, ["Neu"])
        self.assertEqual((p.z["angenommen"], p.z["verworfen_konfigwechsel"], p.z["ausgefuehrt"]), (2, 1, 1))
        self.assertTrue(any("«Alt» verworfen: er stammt aus einer früheren Konfiguration" in t for t in p.texte()))

    def test_alter_fahrbefehl_wirkt_auf_abhaengigkeitsregel(self):
        alt, neu = object(), object()
        p = Pruefstand(self, tabelle=neu)
        p.an(fahr("F"), 0, tabelle=alt)
        p.an(stop("S"), F(1, 2), tabelle=neu)
        p.senden_bis(1)
        self.assertEqual(p.gesendet, [])
        self.assertEqual(p.z["verworfen_abhaengig"], 1)

    def test_ohne_tabellen_bleibt_alles_wie_bisher(self):
        werk = Sendewerk(20, 100, 2.0, Uhr(), verbunden=True)
        self.assertTrue(werk.annehmen(befehl("A")))
        self.assertIsNone(werk.tabelle)


def zusammengefasst(p):
    """Summe der in Zusammenfassungen gemeldeten Ereignisse."""
    return sum(int(teil.split(" Befehle")[0]) for _, m in p.meldungen if m.text.startswith("Zusammenfassung")
               for teil in m.text.split(": ", 1)[1].rstrip(".").split(", "))


class TestStopMeldungen(unittest.TestCase):
    """
    Ergänzung AP7.4b, Korrektur 1: Ein verworfener STOP (DPT 1.007) erzeugt auf jedem Verwerfungsweg genau eine
    Einzelmeldung und zählt nicht zu den zusammengefassten Ereignissen – auch bei bereits offenem
    Zusammenfassungsfenster.
    """

    def vorbereiten(self, **kw):
        """A und S warten; B (Einzelmeldung, öffnet das Fenster) und C (zusammengefasst) abgelehnt."""
        p = Pruefstand(self, q=2, **kw)
        p.automatisch = False
        p.an(befehl("A"), 0)
        p.an(stop("S"), 0)
        self.assertFalse(p.an(befehl("B"), 0))
        self.assertFalse(p.an(befehl("C"), 0))
        self.assertEqual(len(p.meldungen), 1)                      # nur B einzeln, C gesammelt
        return p

    def pruefe(self, p, teil, zusammengefasst_soll, stufe=FEHLER):
        p.werk.meldungen_abschliessen()
        stop_meldungen = [m for _, m in p.meldungen if "«S»" in m.text]
        self.assertEqual(len(stop_meldungen), 1, [m.text for _, m in p.meldungen])   # genau eine, keine doppelte
        self.assertEqual(stop_meldungen[0].stufe, stufe)
        self.assertTrue(stop_meldungen[0].text.startswith("STOP «S» nicht "))
        self.assertIn(teil, stop_meldungen[0].text)
        self.assertEqual(zusammengefasst(p), zusammengefasst_soll)  # STOP nicht in der Zusammenfassung
        self.assertTrue(p.werk.bilanz_ok())

    def test_ablauf(self):
        p = self.vorbereiten()
        p.uhr.t = F(3)
        self.assertIsNone(p.werk.entnehmen())                     # A und S abgelaufen
        self.assertEqual(p.z["abgelaufen"], 2)
        self.pruefe(p, "(abgelaufen nach 3 s)", 2)                # C und A zusammengefasst, S einzeln

    def test_abhaengigkeitsregel(self):
        p = Pruefstand(self, q=2)
        p.an(befehl("X1"), 0)
        p.an(befehl("X2"), 0)
        self.assertFalse(p.an(fahr("F"), 0))                      # Einzelmeldung, Fenster offen
        self.assertFalse(p.an(befehl("C"), 0))                    # zusammengefasst
        p.an(stop("S"), F(1, 2))
        p.senden_bis(F(1, 2))
        self.assertEqual(p.z["verworfen_abhaengig"], 1)
        self.pruefe(p, "nicht gesendet: ein Fahrbefehl wurde kurz zuvor verworfen (Fahr-GA 2/0/1)", 1,
                    HINWEIS)                              # Schutzregel wirkte wie vorgesehen

    def test_unterbruch(self):
        p = self.vorbereiten()
        p.werk.verbindung(False)
        self.assertEqual(p.z["verworfen_unterbruch"], 2)
        self.assertIn("KNX getrennt: 2 ausstehende Befehle verworfen.", p.texte())
        self.pruefe(p, "(verworfen: KNX getrennt)", 1)

    def test_konfigwechsel(self):
        t1, t2 = object(), object()
        p = self.vorbereiten(tabelle=t1)
        p.werk.konfigwechsel(t2)
        self.assertEqual(p.z["verworfen_konfigwechsel"], 2)
        self.assertIn("Konfigurationswechsel: 2 ausstehende Befehle verworfen.", p.texte())
        self.pruefe(p, "(verworfen: Konfigurationswechsel)", 1)

    def test_stop_aus_alter_tabelle(self):
        t1, t2 = object(), object()
        p = Pruefstand(self, q=1, tabelle=t2)
        p.automatisch = False
        p.an(befehl("A"), 0)
        self.assertFalse(p.an(befehl("B"), 0))                    # Einzelmeldung, Fenster offen
        self.assertFalse(p.an(befehl("C"), 0))                    # zusammengefasst
        self.assertFalse(p.an(stop("S"), 0, tabelle=t1))
        self.assertEqual(p.z["verworfen_konfigwechsel"], 1)
        self.pruefe(p, "(verworfen: er stammt aus einer früheren Konfiguration)", 1)

    def test_beenden(self):
        p = self.vorbereiten()
        p.werk.beenden()
        self.assertEqual(p.z["verworfen_beenden"], 2)
        self.assertIn("Beenden: 2 ausstehende Befehle verworfen.", p.texte())
        self.pruefe(p, "(verworfen: Beenden)", 1)

    def test_ablehnung_nach_beenden(self):
        p = Pruefstand(self)
        p.werk.beenden()
        self.assertFalse(p.an(stop("S"), 0))
        self.pruefe(p, "(abgelehnt: das Sendewerk wird beendet)", 0)

    def test_nicht_stop_bleibt_ohne_einzelmeldung(self):
        p = self.vorbereiten()
        p.werk.verbindung(False)
        p.werk.meldungen_abschliessen()
        self.assertEqual([m.text for _, m in p.meldungen if "«A»" in m.text], [])   # A nur in der Sammelmeldung


class TestAnnahmereihenfolge(unittest.TestCase):
    """Ergänzung AP7.4b, Korrektur 2: annehmen() bereinigt den Kopf zuerst, dann Beenden, Tabelle, KNX, Limit."""

    def protokolliert(self, p):
        reihenfolge = []
        werk = p.werk
        original_bereinigen, original_ablehnen = werk._bereinigen, werk._ablehnen

        def bereinigen(jetzt):
            reihenfolge.append("bereinigen")
            return original_bereinigen(jetzt)

        def ablehnen(zaehler, *a):
            reihenfolge.append(zaehler)
            return original_ablehnen(zaehler, *a)
        return reihenfolge, mock.patch.multiple(werk, _bereinigen=bereinigen, _ablehnen=ablehnen)

    def test_bereinigung_auch_wenn_beendet(self):
        p = Pruefstand(self)
        p.werk.beenden()
        reihenfolge, patch = self.protokolliert(p)
        with patch:
            self.assertFalse(p.an(befehl("A"), 0))
        self.assertEqual(reihenfolge, ["bereinigen", "abgelehnt_beenden"])
        self.assertTrue(p.werk.bilanz_ok())

    def test_bereinigung_vor_tabellenpruefung(self):
        t1, t2 = object(), object()
        p = Pruefstand(self, tabelle=t2)
        p.automatisch = False
        p.an(befehl("A"), 0)
        p.an(befehl("B"), 0)
        p.an(befehl("C"), 2)
        reihenfolge, patch = self.protokolliert(p)
        with patch:
            self.assertFalse(p.an(befehl("Alt"), 3, tabelle=t1))
        self.assertEqual(reihenfolge, ["bereinigen"])
        self.assertEqual((p.z["abgelaufen"], p.z["wartend"], p.z["verworfen_konfigwechsel"]), (2, 1, 1))
        self.assertTrue(p.werk.bilanz_ok())

    def test_bereinigung_vor_verbindungs_und_limitpruefung(self):
        p = Pruefstand(self, q=1)
        p.automatisch = False
        p.an(befehl("A"), 0)
        p.uhr.t = F(3)
        p.werk.verbindung(False)
        p.werk.verbindung(True)
        p.an(befehl("B"), 3)
        self.assertFalse(p.an(befehl("C"), 3))                    # B wartet, C abgelehnt (Limit)
        reihenfolge, patch = self.protokolliert(p)
        with patch:
            self.assertTrue(p.an(befehl("D"), 6))                 # B abgelaufen → Platz für D
        self.assertEqual(reihenfolge, ["bereinigen"])
        self.assertEqual((p.z["abgelaufen"], p.z["abgelehnt_ueberlast"], p.z["wartend"]), (1, 1, 1))
        p.werk.verbindung(False)
        reihenfolge, patch = self.protokolliert(p)
        with patch:
            self.assertFalse(p.an(befehl("E"), 7))
        self.assertEqual(reihenfolge, ["bereinigen", "abgelehnt_getrennt"])
        self.assertTrue(p.werk.bilanz_ok())


# ------------------------------------------------------------------
# T-AB: Abhängigkeit Fahr-/STOP-Befehle (7.4.3)
# ------------------------------------------------------------------

class TestAbhaengigkeit(unittest.TestCase):
    def stau(self, p, n=3):
        for i in range(n):
            p.an(befehl(f"X{i}"), 0)

    def test_t_ab_1_beide_gesendet(self):
        p = Pruefstand(self)
        p.an(fahr("F"), 0)
        p.an(stop("S"), F(1, 2))
        p.senden_bis(5)
        self.assertEqual(p.gesendete_quellen, ["F", "S"])

    def test_t_ab_2_fahrbefehl_abgelaufen_stop_gueltig(self):
        p = Pruefstand(self, r=1, g=2.0)
        self.stau(p)
        p.an(fahr("F"), 0)
        p.an(stop("S"), F(3, 2))
        p.senden_bis(10)
        self.assertEqual(p.gesendete_quellen, ["X0", "X1", "X2"])
        self.assertEqual((p.z["abgelaufen"], p.z["verworfen_abhaengig"]), (1, 1))
        self.assertTrue(any("STOP «S» nicht gesendet: ein Fahrbefehl wurde kurz zuvor verworfen (Fahr-GA 2/0/1)" in t
                            for t in p.texte()))

    def test_t_ab_3_ueberlast_waehrend_fahrt(self):
        for name, flut, erwartet_gesendet, teil in (("a) STOP gültig", 10, True, None),
                                                    ("b) STOP abgelehnt", 100, False, "abgelehnt"),
                                                    ("c) STOP abgelaufen", 60, False, "abgelaufen")):
            with self.subTest(name):
                p = Pruefstand(self)
                p.an(fahr("F"), 0)
                p.senden_bis(0)
                for i in range(flut):
                    p.an(befehl(f"X{i}"), F(1, 100))
                p.an(stop("S"), F(2, 100))
                p.senden_bis(20)
                self.assertEqual("S" in p.gesendete_quellen, erwartet_gesendet)
                if teil:
                    meldung = next(m for _, m in p.meldungen if "«S»" in m.text)
                    self.assertEqual(meldung.stufe, FEHLER)
                    self.assertIn("nicht ausgeführt", meldung.text)
                    self.assertIn(teil, meldung.text)
                    self.assertIn("G-2", meldung.text)
                    self.assertEqual(p.gesendete_quellen.count("S"), 0)                # keine Wiederholung

    def test_t_ab_4_unterbruch(self):
        with self.subTest("a) Fahrbefehl noch ausstehend"):
            p = Pruefstand(self)
            p.an(fahr("F"), 0)
            p.an(stop("S"), 0)
            p.werk.verbindung(False)
            p.werk.verbindung(True)
            p.senden_bis(5)
            self.assertEqual((p.gesendet, p.z["verworfen_unterbruch"]), ([], 2))
        with self.subTest("b) STOP während Unterbruch"):
            p = Pruefstand(self)
            p.an(fahr("F"), 0)
            p.senden_bis(0)
            p.werk.verbindung(False)
            self.assertFalse(p.an(stop("S"), F(1, 2)))
            self.assertEqual(p.z["abgelehnt_getrennt"], 1)
            self.assertTrue(any("«S» nicht ausgeführt (abgelehnt: KNX getrennt)" in t for t in p.texte()))
        with self.subTest("c) Fenster nach Wiederverbindung (g = 30 s)"):
            p = Pruefstand(self, g=30.0)
            p.an(fahr("F"), 0)
            p.uhr.t = F(1)
            p.werk.verbindung(False)                              # F verworfen, Fenster [0, 31]
            p.uhr.t = F(2)
            p.werk.verbindung(True)
            p.an(stop("S_im_Fenster"), 5)
            p.senden_bis(6)
            p.an(stop("S_danach"), 40)
            p.senden_bis(41)
            self.assertEqual(p.gesendete_quellen, ["S_danach"])
            self.assertEqual(p.z["verworfen_abhaengig"], 1)

    def test_t_ab_5_konfigwechsel(self):
        t1, t2 = object(), object()
        p = Pruefstand(self, tabelle=t1)
        p.an(fahr("F"), 0, tabelle=t1)
        p.an(stop("S1"), 0, tabelle=t1)
        p.werk.konfigwechsel(t2)
        self.assertEqual(p.z["verworfen_konfigwechsel"], 2)
        p.an(stop("S2"), F(1, 2), tabelle=t2)                     # im Fenster nach dem Wechsel
        p.senden_bis(1)
        p.an(stop("S3"), 5, tabelle=t2)                           # danach normal
        p.senden_bis(6)
        self.assertEqual(p.gesendete_quellen, ["S3"])
        self.assertEqual(p.z["verworfen_abhaengig"], 1)

    def test_t_ab_6_abgelehnter_fahrbefehl(self):
        p = Pruefstand(self, q=1)
        p.an(befehl("X"), 0)
        self.assertFalse(p.an(fahr("F"), 0))
        p.senden_bis(0)
        p.an(stop("S"), F(1, 2))
        p.senden_bis(5)
        self.assertEqual(p.gesendete_quellen, ["X"])
        self.assertEqual(p.z["verworfen_abhaengig"], 1)

    def test_t_ab_7_abgeloeste_verwerfung(self):
        p = Pruefstand(self, r=1, g=2.0)
        self.stau(p)
        p.an(fahr("F1"), 0)
        p.senden_bis(3)                                           # F1 abgelaufen bei t = 3
        p.an(fahr("F2"), F(7, 2))                                 # gleiche Fahr-GA, gesendet
        p.senden_bis(F(7, 2))
        p.an(stop("S"), F(18, 5))
        p.senden_bis(10)
        self.assertEqual(p.gesendete_quellen, ["X0", "X1", "X2", "F2", "S"])

    def test_t_ab_8_ohne_fahrbefehl_und_ausserhalb_des_fensters(self):
        p = Pruefstand(self, r=1, g=2.0)
        p.an(stop("S0"), 0)
        p.senden_bis(0)
        self.stau(p, 2)
        p.an(fahr("F"), 0)
        p.senden_bis(4)                                           # S0@0, X0@1, X1@2; F abgelaufen bei t = 3 (bis 5)
        p.an(stop("S1"), 6)
        p.senden_bis(10)
        self.assertEqual(p.gesendete_quellen, ["S0", "X0", "X1", "S1"])
        self.assertEqual((p.z["abgelaufen"], p.z["verworfen_abhaengig"]), (1, 0))

    def test_t_ab_9_zwei_behaenge(self):
        p = Pruefstand(self, q=2)
        p.an(fahr("F_B", ga="2/0/2"), 0)
        p.senden_bis(0)                                           # B fährt
        p.an(befehl("X"), F(1, 100))
        p.an(befehl("Y"), F(1, 100))
        self.assertFalse(p.an(fahr("F_A", ga="2/0/1"), F(1, 100)))   # A verworfen (Überlast)
        p.senden_bis(F(1, 2))
        p.an(stop("S_B", ga="2/1/2"), 1)                          # für den fahrenden Behang B, im Fenster
        p.senden_bis(5)
        self.assertNotIn("S_B", p.gesendete_quellen)
        self.assertTrue(any("«S_B» nicht gesendet" in t and "Fahr-GA 2/0/1" in t for t in p.texte()))

    def test_t_ab_10_andere_dpt_unberuehrt(self):
        p = Pruefstand(self)
        p.an(fahr("F"), 0)
        p.an(befehl("X", "1.001"), F(1, 10))
        p.an(befehl("Y", "5.001"), F(2, 10))
        p.an(stop("S"), F(3, 10))
        p.senden_bis(5)
        self.assertEqual(p.gesendete_quellen, ["F", "X", "Y", "S"])

    def test_t_ab_11_gegenfall(self):
        p = Pruefstand(self, q=2)
        p.an(befehl("X1"), 0)
        p.an(befehl("X2"), 0)
        self.assertFalse(p.an(fahr("F_A", ga="2/0/1"), 0))        # (1) A verworfen
        p.senden_bis(F(1, 2))
        p.an(fahr("F_B", ga="2/0/2"), F(6, 10))                   # (2) B angenommen und gesendet
        p.senden_bis(F(6, 10))
        p.an(stop("S_A", ga="2/1/1"), F(7, 10))                   # (3) STOP für A im Fenster
        p.senden_bis(5)
        self.assertEqual(p.gesendete_quellen, ["X1", "X2", "F_B"])
        self.assertEqual(p.z["verworfen_abhaengig"], 1)
        # Kontrollfall Fassung 4 («Bezug = letzter Fahrbefehl der letzten g s»): letzter Fahrbefehl F_B gesendet
        # → STOP würde gesendet (Nachweis des behobenen Fehlers).
        fahrbefehle = [("F_A", "verworfen", F(0)), ("F_B", "gesendet", F(6, 10))]
        letzter = max((f for f in fahrbefehle if F(7, 10) - f[2] <= 2), key=lambda f: f[2])
        self.assertEqual(letzter[1], "gesendet")

    def test_t_ab_12_zentral_ga_loest_nicht_ab(self):
        p = Pruefstand(self, q=2)
        p.an(befehl("X1"), 0)
        p.an(befehl("X2"), 0)
        self.assertFalse(p.an(fahr("F_A", ga="2/0/1"), 0))
        p.senden_bis(F(1, 2))
        p.an(fahr("F_Zentral", ga="2/0/9"), F(6, 10))
        p.senden_bis(F(6, 10))
        p.an(stop("S"), F(7, 10))
        p.senden_bis(5)
        self.assertNotIn("S", p.gesendete_quellen)


# ------------------------------------------------------------------
# T-LAST: Last und Parameterkombinationen (7.5)
# ------------------------------------------------------------------

class TestLast(unittest.TestCase):
    def test_t_last_1_gleichmaessig_100_pro_s(self):
        e = simuliere(self, 20, 100, 2.0, gleichmaessig(100, 5))
        while_eingang = [t for t, _ in e["gesendet"] if t < 5]
        self.assertAlmostEqual(len(while_eingang) / 5, 20, delta=0.5)        # etwa 20/s
        self.assertAlmostEqual(float(e["erste_ablehnung"]), 1.25, delta=0.05)  # t_q
        self.assertAlmostEqual(float(e["erster_ablauf"]), 2.5, delta=0.05)     # t*

    def test_t_last_2_knapp_unter_r(self):
        e = simuliere(self, 20, 100, 2.0, gleichmaessig(19, 10))
        self.assertEqual((e["z"]["ausgefuehrt"], e["z"]["abgelaufen"], e["z"]["abgelehnt_ueberlast"]), (190, 0, 0))

    def test_t_last_3_zwischen_r_und_schwelle(self):
        e = simuliere(self, 20, 100, 2.0, gleichmaessig(30, 10))
        self.assertEqual(e["z"]["abgelehnt_ueberlast"], 0)
        self.assertGreater(e["z"]["abgelaufen"], 0)
        self.assertAlmostEqual(float(e["erster_ablauf"]), 6.0, delta=0.05)     # t* = 6 s

    def test_t_last_4_stoss_tabelle(self):
        # (r, q, g): (ausgeführt, abgelaufen, abgelehnt) ohne bzw. mit vorheriger Entnahme (Annahme c)
        tabelle = {(20, 100, 2.0): ((41, 59, 0), (41, 59, 0)), (50, 100, 2.0): ((100, 0, 0), (100, 0, 0)),
                   (20, 10, 0.5): ((10, 0, 90), (11, 0, 89)), (1, 1000, 30.0): ((31, 69, 0), (31, 69, 0)),
                   (50, 1, 0.5): ((1, 0, 99), (2, 0, 98))}
        for (r, q, g), erwartet in tabelle.items():
            for reihenfolge, soll in zip(("annahme_zuerst", "senden_zuerst"), erwartet):
                with self.subTest(r=r, q=q, g=g, reihenfolge=reihenfolge):
                    z = simuliere(self, r, q, g, [F(0)] * 100, reihenfolge)["z"]
                    self.assertEqual((z["ausgefuehrt"], z["abgelaufen"], z["abgelehnt_ueberlast"]), soll)

    def test_t_last_5_matrix(self):
        """27 Parametersätze × 5 Muster: Bilanz und Regeln; Ablehnungen nur bei «über» und Stoss q+1 (≤ 1)."""
        T = 10
        for r in (1, 20, 50):
            for q in (1, 100, 1000):
                for g in (0.5, 2.0, 30.0):
                    grenz = max(F(q) / F(g), r + F(q, T))
                    muster = {"stoss_q": [F(0)] * q, "stoss_q+1": [F(0)] * (q + 1),
                              "unter": gleichmaessig(F(9, 10) * r, T), "mitte": gleichmaessig((r + grenz) / 2, T),
                              "ueber": gleichmaessig(F(3, 2) * grenz, T)}
                    for name, zeiten in muster.items():
                        with self.subTest(r=r, q=q, g=g, muster=name):
                            z = simuliere(self, r, q, g, zeiten)["z"]
                            abgelehnt = z["abgelehnt_ueberlast"]
                            if name == "ueber":
                                self.assertGreater(abgelehnt, 0)
                            elif name == "stoss_q+1":
                                self.assertLessEqual(abgelehnt, 1)
                            else:
                                self.assertEqual(abgelehnt, 0)
                            if q <= r * g:
                                self.assertEqual(z["abgelaufen"], 0)

    def test_t_last_6_startmeldungen(self):
        werk = Sendewerk(20, 100, 2.0, Uhr())
        m = werk.startmeldungen()
        self.assertEqual([x.text for x in m], [
            "Hinweis: Die Warteschlange (100) ist grösser als die Zahl der Befehle, die innerhalb der Gültigkeitsdauer "
            "gesendet werden können (etwa 40). Bei Stau verfallen Befehle.",
            "Sendewerk: 20 Telegramme/s, Warteschlange 100, Gültigkeit 2 s; Überlast-Ablehnungen bei Stössen über 100 "
            "Befehle oder dauerhaft ab etwa 50 Befehlen/s."])
        m = Sendewerk(50, 100, 2.0, Uhr()).startmeldungen()                     # q ≤ r·g: kein Hinweis
        self.assertEqual(len(m), 1)
        self.assertIn("dauerhaft ab etwa 50 Befehlen/s", m[0].text)               # max(q/g ; r) = r = 50
        self.assertIn("ab etwa 20 Befehlen/s", Sendewerk(20, 10, 2.0, Uhr()).startmeldungen()[0].text)
        self.assertIn("Gültigkeit 0,5 s", Sendewerk(5, 3, 0.5, Uhr()).startmeldungen()[-1].text)

    def test_t_last_7_meldungen_bei_flut(self):
        p = Pruefstand(self, r=1, q=1, g=0.5)
        for k in range(300):                                     # 300 Befehle in 3 s → Überlast und Abläufe
            p.an(befehl(f"X{k}"), F(k, 100))
            p.senden_bis(F(k, 100))
        p.senden_bis(10)
        p.werk.meldungen_abschliessen()
        einzel = [(t, m) for t, m in p.meldungen if not m.text.startswith("Zusammenfassung")]
        zusammen = [t for t, m in p.meldungen if m.text.startswith("Zusammenfassung")]
        self.assertFalse(p.meldungen[0][1].text.startswith("Zusammenfassung"))   # erste Meldung einzeln
        self.assertTrue(all(b - a >= 1 for a, b in zip(zusammen, zusammen[1:])))   # höchstens eine pro Sekunde
        self.assertLessEqual(len(p.meldungen), 1 + 3 + 2)
        gezaehlt = sum(int(teil.split(" Befehle")[0]) for t, m in p.meldungen if m.text.startswith("Zusammenfassung")
                       for teil in m.text.split(": ", 1)[1].rstrip(".").split(", "))
        ereignisse = p.z["abgelehnt_ueberlast"] + p.z["abgelaufen"]
        self.assertEqual(len(einzel) + gezaehlt, ereignisse)       # nichts geht verloren

    def test_t_last_9_kurze_eingangsdauer(self):
        ergebnisse = {lam: simuliere(self, 20, 100, 2.0, gleichmaessig(lam, 2))["z"]["abgelehnt_ueberlast"]
                      for lam in (68, 70, 72)}
        self.assertEqual(ergebnisse[68], 0)
        self.assertLessEqual(ergebnisse[70], 1)
        self.assertGreater(ergebnisse[72], 0)

    def test_t_last_10_mittlere_eingangsdauer(self):
        ergebnisse = {lam: simuliere(self, 20, 100, 2.0, gleichmaessig(lam, 3))["z"]["abgelehnt_ueberlast"]
                      for lam in (F(52), F(160, 3), F(55))}
        self.assertEqual(ergebnisse[F(52)], 0)
        self.assertLessEqual(ergebnisse[F(160, 3)], 1)
        self.assertGreater(ergebnisse[F(55)], 0)

    def test_t_last_11_dauerbetrieb(self):
        e48 = simuliere(self, 20, 100, 2.0, gleichmaessig(48, 20))
        e52 = simuliere(self, 20, 100, 2.0, gleichmaessig(52, 20))
        self.assertEqual(e48["z"]["abgelehnt_ueberlast"], 0)
        self.assertGreater(e52["z"]["abgelehnt_ueberlast"], 0)
        self.assertGreaterEqual(float(e52["erste_ablehnung"]), 3.1)              # nicht vor t_q ≈ 3,1 s
        e50 = simuliere(self, 20, 100, 2.0, gleichmaessig(50, 20))               # genau auf der Schwelle
        if e50["erste_ablehnung"] is not None:
            self.assertGreaterEqual(float(e50["erste_ablehnung"]), 3.3)          # nicht vor t_q ≈ 3,3 s
        e21 = simuliere(self, 20, 100, 2.0, gleichmaessig(21, 100))              # knapp über r
        self.assertEqual(e21["z"]["abgelehnt_ueberlast"], 0)
        self.assertAlmostEqual(float(e21["erster_ablauf"]), 42.0, delta=0.2)     # t* ≈ 42 s


if __name__ == "__main__":
    unittest.main()

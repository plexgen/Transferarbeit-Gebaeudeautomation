"""
GUI-Selbsttest der Dozenten-Anwendung (AP6; Grundlage für T22, wird in 5c bis 5e ergänzt).

Start:  python tests/dozent/gui_selbsttest.py
Öffnet ein echtes pywebview-Fenster (wie app.py: vorbereiten + fenster_erstellen) mit einer eigenen,
temporären Datenbank und bedient die Oberfläche über evaluate_js. Bewusst kein test_*.py, damit
«unittest discover» kein Fenster öffnet. Eine zweite, unabhängige MappingVerwaltung auf derselben
Test-Datenbank prüft die Ergebnisse in Python und erzeugt «Fremdänderungen» für Versionskonflikte.

Fälle:  G1  Vorlagen laden, auswählen, Details; leere Liste; Fehlerzustand          (5b-1, angepasst an 5b-2)
        G2  Neue Vorlage                     G9  Löschen abbrechen / bestätigen
        G3  Ungültiger Name                  G10 Verwendete Vorlage geschützt (GUI und API)
        G4  Beschreibung 1000 / 1001         G11 Versionskonflikt beim Löschen
        G5  Bearbeiten: ändern, hinzufügen, entfernen   G12 Fehlerhafte API-Antworten
        G6  E16 und doppelte MQTT-Werte      G13 Doppelklickschutz
        G7  Ungültig ersetzt nichts          G14 HTML-artige Werte nur als Text      (5b-1, angepasst)
        G8  Versionskonflikt beim Speichern  G15 Rückfrage bei ungespeicherten Änderungen
        G16 Trennlinien der Teamtabelle      G17 Schliessschutz (native Rückfrage: Abbrechen, dann OK)
        5c-1 (Teamkopie nur lesen; alle sechs Status; keine schreibenden Aufrufe, Datenbank unverändert):
        G18 Team ohne Kopie                  G21 Vergleich mit Unterschieden (≠ / − / +, Reihenfolge)
        G19 Team mit Kopie (alle Angaben)    G22 HTML-artige Werte in Teamkopie und Teamname; Rückfrage
        G20 Vergleich ohne Unterschiede          bei ungespeicherten Änderungen vor dem Wechsel zu einem Team
        5c-2 (Teamkopie bearbeiten; jede schreibende Aktion mit Schnappschuss der übrigen neun Teams):
        G23 Bearbeiten und Speichern         G27 Versionskonflikte Speichern/Löschen, inzwischen gelöscht
        G24 Ungültig ersetzt nichts; Version G28 Team-Isolation (Zusammenfassung)
        G25 E16 in der Teamkopie             G29 Ungespeicherte Änderungen Team ↔ Team / Vorlage
        G26 Löschen; Vorlage danach löschbar G30 Doppelklickschutz
        5c-3a (Zuweisen: Auswahl und Vorschau, nur lesen; vorlage_zuweisen wird nie aufgerufen):
        G31 neue Kopien, beide Einstiege     G35  Abbrechen in Schritt 1 und 2
        G32/G34 Unterschiede, 2 Bestätigungen G38d Rückfrage bei ungespeicherten Änderungen
        G33 Inhalt gleich, 1 Bestätigung     G38e HTML-artige Werte; 0 Schreibaufrufe, Datenbank gleich
        G38 Vorschau: Vorlage inzwischen gelöscht
        5c-3b (Zuweisen ausführen; jede Zuweisung mit Schnappschuss der nicht ausgewählten Teams):
        G31–G35 Senden, Bestätigungen, Abbruch in der Rückfrage   G36 drei Teams, eines mit Versionskonflikt
        G37 F3 (Vorlage nach Vorschau geändert)  G38 F0 (gelöscht)  G38a gemischte/fehlerhafte Ergebnisse
        G38b Aufruf abgelehnt (ok:false)          G38c Doppelklick    G38f Isolation
        5d-1 (Export; nativer Dialog im Testprozess über den Testanschluss _dateidialog ersetzt):
        G45 Vorlage und Teamkopie, Inhalt/herkunft  G45a Abbruch  G45b Schreibfehler
        G45c gesperrt bei ungespeicherten Änderungen             G45d Mehrfachauslösung
        5d-3a (Vorlagen-Import, Einstieg und Vorschau, nur lesend; import_uebernehmen wird nie aufgerufen):
        G53 neue Vorlage (Fall N)   G53a ungespeicherte Änderungen   G53b HTML-artige Werte   G54 ersetzen (Fall E)
        G55 Namenskonflikt (Fall K) G56 Teamkopie-/ungültige Dateien G58 Abbruch   G58a Mehrfachklicks
        G53c Schaltfläche (neun Ansichten, Bildlauf, Belegt-Sperre, Duplikate)   G59 0 Schreibaufrufe, Isolation
        5d-3b (Vorlagen-Import, Übernahme; jede Übernahme mit Schnappschuss aller Teams und übrigen Vorlagen):
        G53 neue Vorlage   G54b gleicher Inhalt   G54 Unterschiede   G54a ohne Teams   G57 Versionskonflikt
        G58 Abbruch der Rückfrage   G58a Mehrfachklicks   G59 Isolation
        5d-3c (Konflikt- und Grenzfälle; jeder Versuch mit Schnappschuss und Statusvergleich aller Teams):
        G57a nach der Vorschau angelegt   G57b nach der Vorschau gelöscht   G59a Restrisiko A5 (direkte API)
        G56a 500/501 bei bestehender Vorlage   G59 Isolation
        AP7.1 C2: G60 F3-Paar (Schalt-GA und Status-GA auf demselben Topic) im Vorlagen-Editor speichern (A3)
        AP8 (Reiter «Zustände»; MQTT-Monitor mit Fake-Client, Nachrichten im Prozess eingespeist, kein Broker):
        GZ1 Reiter aktiv, Umschalten zwischen vier Reitern    GZ4 Tabelle «Nicht im Team-Mapping» nur bei Bedarf
        GZ2 Teamauswahl, Angaben aus dem Team-Mapping          GZ5 HTML-artige Topics und Werte nur als Text
        GZ3 gespeichert → live → veraltet → keine Verbindung   GZ6 keine Abfrage bei verdecktem Reiter, nur Auswahl

Exit-Code: 0 = alle Fälle bestanden, 1 = mindestens ein Fall fehlgeschlagen, 2 = Abbruch,
           3 = kontrollierter Abbruch nach der ersten Zeitüberschreitung beim Warten auf «Oberfläche frei».

Diagnose (AP7.1, nur Ausgaben, Ablauf und Wartebedingungen unverändert): Zeilen «[DIAG hh:mm:ss.mmm]» mit
Beginn/Ende jedes Falls, Verwerfen-Klick, Rückfrage (Z1 nicht geöffnet, Z2 geöffnet, Z3 Knopf geklickt,
Z4 geschlossen, Z5 Python-Aufruf zurückgekehrt = Antwortzähler gestiegen, Z6 Oberfläche frei) und einem
vollständigen Zustandsbericht bei jeder Zeitüberschreitung in warte(). Nicht auslesbare Werte: «unbekannt».
"""

import sys

sys.dont_write_bytecode = True          # keine __pycache__-Ordner im Projekt

import ctypes  # noqa: E402
import ctypes.wintypes as wt  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import tempfile  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
from datetime import datetime  # noqa: E402
from pathlib import Path  # noqa: E402

HIER = Path(__file__).resolve().parent
SRC = HIER.parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import webview  # noqa: E402
from dataclasses import replace  # noqa: E402
from common import konfiguration as konf  # noqa: E402
from common import mapping  # noqa: E402
from dozent import app  # noqa: E402
from dozent.mappings import MappingVerwaltung  # noqa: E402
from dozent.monitor import MqttMonitor  # noqa: E402
import paho.mqtt.client as paho  # noqa: E402
from paho.mqtt.packettypes import PacketTypes  # noqa: E402
from paho.mqtt.reasoncodes import ReasonCode  # noqa: E402

ZEITLIMIT = 300
XSS_NAME = '<img src=x onerror="window.__xss=1">'
XSS_BESCHREIBUNG = '<b>fett</b><script>window.__xss=2</script>\nzweite Zeile'
XSS_TEAMNAME = '<img src=x onerror="window.__xss=3">'
XSS_TEAMNAME_10 = '<b onmouseover="window.__xss=5">Team zehn</b>'
XSS_TOPIC = '<script>window.__xss=4</script>'
EDITOR_ZEILEN = "document.querySelectorAll('#ed-tabelle tbody.eintrag')"

# AP7.1 (G53c): Sichtbarkeit eines Elements im Scrollbereich mit Rundungstoleranz. Chromium setzt die Scroll-Position
# auf ganze Gerätepixel; nach scrollIntoView kann das Element deshalb um einen Bruchteil eines Gerätepixels über die
# Kante ragen (isolierte Messung vom 25.11.2026). Toleranz höchstens ein Gerätepixel und höchstens ein CSS-Pixel,
# an Ober- und Unterkante gleich. Ungültiges devicePixelRatio → null (weder sichtbar noch unsichtbar, keine Toleranz).
SICHTBAR_IM_BEREICH_JS = (
    "function sichtbarImBereich(r, rs, dpr) { "
    "if (typeof dpr !== 'number' || !Number.isFinite(dpr) || dpr <= 0) return null; "
    "const tol = Math.min(1 / dpr, 1); "
    "return r.top >= rs.top - tol && r.bottom <= rs.bottom + tol; }"
)
# Ungültige devicePixelRatio-Werte für S15 (als JavaScript-Literale, da NaN/Infinity nicht über JSON übertragbar sind)
DPR_UNGUELTIG = ("undefined", "null", "NaN", "Infinity", "-Infinity", "0", "-0", "-1", "'1.5'")


def sichtbarkeit_selbstpruefung():
    """
    Selbstprüfung S1–S15 für sichtbarImBereich (G53c): gibt (JavaScript-Ausdruck, erwartete Ergebnisse, Bezeichnungen)
    zurück. Toleranz und Grenzwerte werden hier unabhängig in Python berechnet (IEEE-754, identisch zu JavaScript),
    die Grenzfälle S3/S7 liegen damit exakt auf der Grenze.
    """
    faelle, erwartet, namen = [], [], []

    def fall(name, top, bottom, rs, dpr, soll):
        faelle.append({"r": {"top": top, "bottom": bottom}, "rs": rs, "dpr": dpr})
        erwartet.append(soll)
        namen.append(name)

    rs = {"top": 100.0, "bottom": 260.0}
    hoehe = 35.0
    for dpr in (0.5, 1, 1.25, 1.5, 1.75, 2):
        tol = min(1 / dpr, 1.0)
        oben, unten = rs["top"], rs["bottom"]
        fall(f"S1 vollständig sichtbar (dpr {dpr})", 120.0, 155.0, rs, dpr, True)
        fall(f"S2 oben weniger als die Toleranz ausserhalb (dpr {dpr})", oben - tol / 2, oben - tol / 2 + hoehe, rs, dpr, True)
        fall(f"S3 oben genau auf der Grenze (dpr {dpr})", oben - tol, oben - tol + hoehe, rs, dpr, True)
        fall(f"S4 oben knapp über der Grenze (dpr {dpr})", oben - tol - 1 / 64, oben - tol - 1 / 64 + hoehe, rs, dpr, False)
        fall(f"S5 oben deutlich ausserhalb (dpr {dpr})", 90.0, 125.0, rs, dpr, False)
        fall(f"S6 unten weniger als die Toleranz ausserhalb (dpr {dpr})", unten + tol / 2 - hoehe, unten + tol / 2, rs, dpr, True)
        fall(f"S7 unten genau auf der Grenze (dpr {dpr})", unten + tol - hoehe, unten + tol, rs, dpr, True)
        fall(f"S8 unten knapp über der Grenze (dpr {dpr})", unten + tol + 1 / 64 - hoehe, unten + tol + 1 / 64, rs, dpr, False)
        fall(f"S9 unten deutlich ausserhalb (dpr {dpr})", 235.0, 270.0, rs, dpr, False)
        fall(f"S14 Element höher als der Bereich (dpr {dpr})", 90.0, 270.0, rs, dpr, False)
    # Messwerte der isolierten Messung (150 %) und nachgestellter Fehlerlauf (scrollTop 21 bei dpr 1)
    rs_mess = {"top": 56.10416793823242, "bottom": 216.10416793823242}
    fall("S10 weit ausserhalb (Messwert vor scrollIntoView)", -585.1041870117188, -550.1875190734863, rs_mess, 1.5, False)
    fall("S11 Messwert nach scrollIntoView (+0,125 px, dpr 1.5)", 56.22916793823242, 91.14583587646484, rs_mess, 1.5, True)
    fall("S12 Fehlerlauf nachgestellt (−0,2083 px, dpr 1)", 100.0 - 0.2083, 100.0 - 0.2083 + hoehe, rs, 1, True)
    fall("S13 1,01 px ausserhalb (dpr 1)", 100.0 - 1.01, 100.0 - 1.01 + hoehe, rs, 1, False)
    for d in DPR_UNGUELTIG:
        erwartet.append(None)
        namen.append(f"S15 ungültiges devicePixelRatio {d}")
    ausdruck = ("(() => { " + SICHTBAR_IM_BEREICH_JS + f" const faelle = {json.dumps(faelle)}; "
                f"const ungueltig = [{', '.join(DPR_UNGUELTIG)}]; "
                "return faelle.map(f => sichtbarImBereich(f.r, f.rs, f.dpr)).concat(ungueltig.map(d => "
                "sichtbarImBereich({top: 120, bottom: 155}, {top: 100, bottom: 260}, d))); })()")
    return ausdruck, erwartet, namen


STATUS_SYMBOL = {"kein_mapping": "–", "ohne_vorlage": "○", "entspricht_vorlage": "●", "eigene_aenderungen": "✎",
                 "neue_version_inhalt_gleich": "▲", "neue_version": "▲"}
FELD_TEXT = {"bezeichnung": "Bezeichnung", "topic": "MQTT-Topic", "gruppenadresse": "Gruppenadresse", "dpt": "DPT",
             "richtung": "Richtung", "uebersetzung": "Übersetzung", "aktiv": "Aktiv"}
# Schreibende API-Methoden; in G18–G22 überwacht (5c-1 darf keine davon aufrufen)
SCHREIBEND = ("vorlage_speichern", "vorlage_loeschen", "team_mapping_speichern", "team_mapping_loeschen",
              "vorlage_zuweisen", "vorlage_uebernehmen", "auf_vorlage_zuruecksetzen", "import_uebernehmen")


def feld_text(feld, wert):
    """Erwartete Anzeige eines Feldwerts (wie feldText() in app.js)."""
    if feld == "aktiv":
        return "nein" if wert is False else "ja"
    if feld == "richtung":
        return mapping.RICHTUNG_TEXT.get(wert, str(wert))
    if feld == "uebersetzung":
        return ", ".join(f"{k} → {v}" for k, v in wert.items()) if wert else "keine"
    return "–" if wert is None else str(wert)

# ------------------------------------------------------------------ Win32 (Schliessen und native Rückfrage)

user32 = ctypes.WinDLL("user32")
_EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
user32.EnumWindows.argtypes = [_EnumProc, wt.LPARAM]
user32.EnumChildWindows.argtypes = [wt.HWND, _EnumProc, wt.LPARAM]
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
WM_CLOSE, WM_COMMAND, IDOK, IDCANCEL = 0x0010, 0x0111, 1, 2


def _klasse(h):
    puffer = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(h, puffer, 256)
    return puffer.value


def _text(h):
    puffer = ctypes.create_unicode_buffer(1024)
    user32.GetWindowTextW(h, puffer, 1024)
    return puffer.value


def _eigene_fenster():
    liste = []

    def cb(h, _):
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value == os.getpid() and user32.IsWindowVisible(h):
            liste.append(h)
        return True
    user32.EnumWindows(_EnumProc(cb), 0)
    return liste


def hauptfenster():
    return next((h for h in _eigene_fenster() if _text(h) == app.TITEL and _klasse(h) != "#32770"), None)


def rueckfrage_fenster():
    """Native Rückfrage (MessageBox, Klasse #32770) mit allen Texten ihrer Steuerelemente."""
    for h in _eigene_fenster():
        if _klasse(h) == "#32770":
            texte = []

            def cb(k, _):
                texte.append(_text(k))
                return True
            user32.EnumChildWindows(h, _EnumProc(cb), 0)
            return h, texte
    return None, []


def schliessen_mit_antwort(ok, sekunden=15):
    """WM_CLOSE an das Hauptfenster, auf die Rückfrage warten und mit OK oder Abbrechen beantworten."""
    h = hauptfenster()
    if not h:
        raise AssertionError("Hauptfenster nicht gefunden")
    user32.PostMessageW(h, WM_CLOSE, 0, 0)
    ende = time.time() + sekunden
    while time.time() < ende:
        box, texte = rueckfrage_fenster()
        if box:
            user32.PostMessageW(box, WM_COMMAND, IDOK if ok else IDCANCEL, 0)
            return texte
        time.sleep(0.1)
    raise AssertionError("keine Rückfrage beim Schliessen erschienen")


# ------------------------------------------------------------------ Hilfen

def zuordnung(nr, praefix="Licht", **extra):
    z = {"bezeichnung": f"{praefix} {nr}", "topic": f"{praefix}/Raum{nr}", "gruppenadresse": f"1/0/{nr}",
         "dpt": "1.001", "richtung": "mqtt_zu_knx", "uebersetzung": None, "aktiv": True}
    z.update(extra)
    return z


class FakeMqttClient:
    """
    AP8: Ersatz für paho.mqtt.client.Client im MQTT-Monitor des Selbsttests (kein Netz). Ohne Aufruf von
    konfigurieren() bleibt der Monitor wie bisher «aus». publish und will_set sind verboten und werden festgehalten.
    """
    instanzen = []

    def __init__(self, api_version, client_id="", clean_session=None, **kw):
        self.aufrufe, self.abos = [], []
        FakeMqttClient.instanzen.append(self)

    def reconnect_delay_set(self, **kw):
        pass

    def connect_async(self, *a, **kw):
        pass

    def loop_start(self):
        pass

    def disconnect(self, *a, **kw):
        pass

    def loop_stop(self):
        pass

    def subscribe(self, topic, qos=0, **kw):
        self.abos.append((topic, qos))
        return paho.MQTT_ERR_SUCCESS, len(self.abos)

    def publish(self, *a, **kw):
        self.aufrufe.append("publish")
        raise AssertionError("Der Monitor darf nichts veröffentlichen.")

    def will_set(self, *a, **kw):
        self.aufrufe.append("will_set")
        raise AssertionError("Der Monitor darf keinen Last Will setzen.")

    def verbinde(self):
        self.on_connect(self, None, {}, ReasonCode(PacketTypes.CONNACK, "Success"), None)
        self.on_subscribe(self, None, 1, [ReasonCode(PacketTypes.SUBACK, "Granted QoS 2")], None)

    def trenne(self):
        self.on_disconnect(self, None, {}, ReasonCode(PacketTypes.DISCONNECT, "Unspecified error"), None)

    def sende(self, topic, payload, retain=False, qos=1):
        n = paho.MQTTMessage(topic=topic.encode("utf-8"))
        n.payload, n.qos, n.retain = payload.encode("utf-8") if isinstance(payload, str) else payload, qos, retain
        self.on_message(self, None, n)


ZST_BASIS = "Kurs-GZ"
ZST_TEAM = 8


class Selbsttest:
    def __init__(self, fenster, verwaltung, api):
        self.f = fenster
        self.v = verwaltung                     # zweite, unabhängige Verwaltung auf derselben Test-Datenbank
        self.api = api                          # API-Instanz des Fensters (für G12/G13 vorübergehend ersetzt)
        self.ergebnisse = []
        self.geschlossen = False
        # --- nur Diagnose (AP7.1) ---
        self.fall_aktuell = None                # (Nr, Name) des laufenden Falls
        self.letzter_wechsel = None             # (Zeit, Beschreibung) der letzten erfüllten Wartebedingung
        self.antworten_vor_klick = None         # Antwortzähler unmittelbar vor dem letzten Rückfrage-Klick
        self.abbruch = None                     # gesetzt bei der ersten Zeitüberschreitung «Oberfläche frei»

    # --- Diagnose (nur Ausgaben; verändert keinen Ablauf) ---

    @staticmethod
    def uhrzeit():
        return datetime.now().strftime("%H:%M:%S.%f")[:-3]

    def diag(self, text):
        fall = f"{self.fall_aktuell[0]} " if self.fall_aktuell else ""
        print(f"[DIAG {self.uhrzeit()}] {fall}{text}", flush=True)

    def zustand_lesen(self):
        """Liest den Zustand der Oberfläche einmal aus (ohne Warten); nicht lesbare Werte → «unbekannt»."""
        unbekannt = {"beschaeftigt": "unbekannt", "dialog_offen": "unbekannt", "dialog_text": "unbekannt",
                     "antworten": "unbekannt", "geaendert": "unbekannt"}
        try:
            roh = self.js("JSON.stringify((() => { const d = document.getElementById('dialog'); "
                          "const t = document.getElementById('dialog-text'); return {"
                          "beschaeftigt: document.body.dataset.beschaeftigt ?? null, "
                          "dialog_offen: d ? d.open : null, dialog_text: t ? t.textContent : null, "
                          "antworten: document.body.dataset.antworten ?? null, "
                          "geaendert: document.body.dataset.geaendert ?? null}; })())")
            werte = json.loads(roh)
        except Exception as e:
            unbekannt["fehler"] = f"{type(e).__name__}: {e}"
            return unbekannt
        return {k: ("unbekannt" if v is None else v) for k, v in werte.items()}

    def zeitueberschreitung_melden(self, bedingung, sekunden, beginn):
        z = self.zustand_lesen()
        fall = f"{self.fall_aktuell[0]} «{self.fall_aktuell[1]}»" if self.fall_aktuell else "unbekannt"
        print(f"[DIAG {self.uhrzeit()}] ZEITÜBERSCHREITUNG", flush=True)
        print(f"    Fall: {fall}", flush=True)
        print(f"    Wartebedingung: {bedingung}", flush=True)
        print(f"    verstrichene Wartezeit: {time.time() - beginn:.3f} s (Grenze {sekunden} s)", flush=True)
        print(f"    beschaeftigt: {z['beschaeftigt']}", flush=True)
        print(f"    dialog.open: {z['dialog_offen']}", flush=True)
        offen = z["dialog_offen"] is True
        print(f"    Text der Rückfrage: {z['dialog_text'] if offen else '(keine Rückfrage offen)' if z['dialog_offen'] is False else 'unbekannt'}",
              flush=True)
        print(f"    Antwortzähler: {z['antworten']}; vor dem letzten Rückfrage-Klick: "
              f"{'unbekannt' if self.antworten_vor_klick is None else self.antworten_vor_klick}", flush=True)
        if self.antworten_vor_klick is not None and str(z["antworten"]).isdigit():
            zurueck = int(z["antworten"]) > self.antworten_vor_klick
            print(f"    Python-Aufruf seit dem Klick zurückgekehrt: {'ja' if zurueck else 'nein'}", flush=True)
        else:
            print("    Python-Aufruf seit dem Klick zurückgekehrt: unbekannt", flush=True)
        print(f"    Änderungsmerker: {z['geaendert']}", flush=True)
        if "fehler" in z:
            print(f"    Zustand nicht lesbar: {z['fehler']}", flush=True)
        if self.letzter_wechsel:
            print(f"    letzte erfüllte Wartebedingung: {self.letzter_wechsel[0]} – {self.letzter_wechsel[1]}", flush=True)
        else:
            print("    letzte erfüllte Wartebedingung: unbekannt", flush=True)

    # --- Werkzeuge ---

    def js(self, ausdruck):
        return self.f.evaluate_js(ausdruck)

    def warte(self, ausdruck, sekunden=30, text=""):
        beginn = time.time()                     # Diagnose
        ende = time.time() + sekunden
        while time.time() < ende:
            try:
                if self.js(ausdruck):
                    self.letzter_wechsel = (self.uhrzeit(), text or ausdruck[:80])     # Diagnose
                    return True
            except Exception:
                pass
            time.sleep(0.1)
        self.zeitueberschreitung_melden(text or ausdruck, sekunden, beginn)          # Diagnose
        raise AssertionError(f"Zeitüberschreitung ({sekunden} s): {text or ausdruck}")

    @staticmethod
    def pruefe(bedingung, text):
        if not bedingung:
            raise AssertionError(text)

    def antworten(self):
        return int(self.js("document.body.dataset.antworten") or 0)

    def ruhig(self):
        try:
            self.warte("document.body.dataset.beschaeftigt === 'nein' && !document.getElementById('dialog').open",
                       text="Oberfläche frei")
        except AssertionError as e:
            # Kontrollierter Abbruch (AP7.1): Merkmal setzen; nach diesem Fall werden keine weiteren Fälle gestartet.
            if self.abbruch is None:
                self.abbruch = {"fall": self.fall_aktuell, "zeit": self.uhrzeit(), "meldung": str(e)}
            raise

    def aktion(self, element_js):
        """Klickt ein Element und wartet, bis die Aktion beendet ist oder eine Rückfrage offen ist."""
        self.js(f"({element_js}).click()")
        self.warte("document.body.dataset.beschaeftigt === 'nein' || document.getElementById('dialog').open",
                   text=f"Aktion {element_js}")

    def dialog_offen(self):
        return bool(self.js("document.getElementById('dialog').open"))

    def dialog_antwort(self, ok):
        self.pruefe(self.dialog_offen(), "keine Rückfrage offen")
        text = self.js("document.getElementById('dialog-text').textContent")
        self.diag(f"Z2 Rückfrage geöffnet erkannt: «{text}»")                                     # Diagnose
        z = self.zustand_lesen()                                                                # Diagnose
        self.antworten_vor_klick = int(z["antworten"]) if str(z["antworten"]).isdigit() else None
        self.js(f"document.getElementById('{'dialog-ok' if ok else 'dialog-abbrechen'}').click()")
        z = self.zustand_lesen()                                                                # Diagnose, einmalig
        self.diag(f"Z3 «{'OK' if ok else 'Abbrechen'}» geklickt; unmittelbar danach: dialog.open={z['dialog_offen']}, "
                  f"beschaeftigt={z['beschaeftigt']}, Antwortzähler={z['antworten']} "
                  f"(vor dem Klick {self.antworten_vor_klick if self.antworten_vor_klick is not None else 'unbekannt'})")
        self.ruhig()
        z = self.zustand_lesen()                                                                # Diagnose
        self.diag("Z4 Rückfrage geschlossen (Wartebedingung erfüllt)")
        if self.antworten_vor_klick is not None and str(z["antworten"]).isdigit():
            neu = int(z["antworten"]) - self.antworten_vor_klick
            self.diag(f"Z5 Python-Aufruf zurückgekehrt: {neu} Antwort(en) seit dem Klick" if neu > 0
                      else "Z5 seit dem Klick keine Antwort von Python (kein Aufruf nötig oder keiner erfolgt)")
        else:
            self.diag("Z5 Python-Aufruf zurückgekehrt: unbekannt")
        self.diag("Z6 Oberfläche frei; Rückkehr aus dialog_antwort")
        return text

    def knopf(self, id_):
        return f"document.getElementById('{id_}')"

    def vorlage_knopf(self, name):
        return f"[...document.querySelectorAll('.vorlage-knopf')].find(b => b.dataset.name === {json.dumps(name)})"

    def waehlen(self, name):
        self.aktion(self.vorlage_knopf(name))
        self.pruefe(not self.dialog_offen(), f"unerwartete Rückfrage beim Wählen von {name}")
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.vorlage") == name, f"{name} nicht geladen")

    def feld(self, zeile, feld):
        return f"{EDITOR_ZEILEN}[{zeile}].querySelector('.haupt-zeile [data-feld=\"{feld}\"]')"

    def setze(self, element_js, wert):
        self.js(f"(() => {{ const e = {element_js}; e.value = {json.dumps(wert)}; "
                f"e.dispatchEvent(new Event('input', {{bubbles: true}})); "
                f"e.dispatchEvent(new Event('change', {{bubbles: true}})); }})()")

    def zeile_fuellen(self, zeile, **werte):
        for feld, wert in werte.items():
            self.setze(self.feld(zeile, feld), wert)

    def zeile_plus(self):
        self.js("document.querySelector('[data-aktion=\"zeile-plus\"]').click()")

    def paar_hinzufuegen(self, zeile, mqtt, knx):
        self.js(f"(() => {{ const e = {EDITOR_ZEILEN}[{zeile}]; const u = e.querySelector('tr.uebersetzung-zeile'); "
                f"if (u.hidden) e.querySelector('.uebersetzung-schalter').click(); "
                f"[...u.querySelectorAll('button')].find(b => b.textContent === 'Paar +').click(); }})()")
        paar = f"[...{EDITOR_ZEILEN}[{zeile}].querySelectorAll('.paar')].at(-1)"
        self.setze(f"{paar}.querySelector('[data-feld=\"mqtt\"]')", mqtt)
        self.setze(f"{paar}.querySelector('[data-feld=\"knx\"]')", knx)

    def meldung(self):
        return self.js("[document.getElementById('meldungen').className, document.getElementById('meldung-text').textContent, "
                       "[...document.querySelectorAll('#meldung-liste li')].map(li => li.textContent)]")

    def editor_zeilen(self):
        return json.loads(self.js(f"JSON.stringify([...{EDITOR_ZEILEN}].map(e => Object.fromEntries("
                                  "[...e.querySelectorAll('.haupt-zeile [data-feld]')].map(f => "
                                  "[f.dataset.feld, f.type === 'checkbox' ? f.checked : f.value]))))"))

    def angaben(self):
        return json.loads(self.js("JSON.stringify(Object.fromEntries([...document.querySelectorAll('.angaben dt')]"
                                  ".map(dt => [dt.textContent, dt.nextElementSibling.textContent])))"))

    def db_tabellen(self):
        with self.v.db.verbindung() as con:
            return {t: [tuple(r) for r in con.execute(f"SELECT * FROM {t} ORDER BY id")]
                    for t in ("mapping_vorlagen", "vorlage_eintraege", "team_mappings", "team_eintraege")}

    def verwerfen(self):
        """Editor verwerfen (mit Rückfrage, falls geändert)."""
        self.diag("Klick auf «Verwerfen»")                                                    # Diagnose
        self.aktion(self.knopf("btn-verwerfen"))
        offen = self.dialog_offen()
        self.diag("Verwerfen: Rückfrage geöffnet" if offen else "Z1 Verwerfen: keine Rückfrage geöffnet")   # Diagnose
        if offen:
            self.dialog_antwort(True)

    def fall(self, nr, name, funktion):
        self.fall_aktuell = (nr, name)                                                          # Diagnose
        self.diag("Beginn")
        try:
            self.ruhig()
            info = funktion()
            self.ergebnisse.append({"nr": nr, "name": name, "ok": True, "info": info})
            print(f"[OK]     {nr} {name}: {info}", flush=True)
            self.diag("Ende (bestanden)")
        except Exception as e:
            self.ergebnisse.append({"nr": nr, "name": name, "ok": False, "info": f"{type(e).__name__}: {e}"})
            print(f"[FEHLER] {nr} {name}: {type(e).__name__}: {e}", flush=True)
            traceback.print_exc()
            self.diag("Ende (fehlgeschlagen)")
            if self.abbruch is not None:
                # Kontrollierter Abbruch: keine Bereinigung (kein weiterer Klick, keine weitere Wartezeit),
                # der Zustand der Oberfläche bleibt für die Diagnose so, wie er beim Fehler war.
                return
            try:                                     # Zustand für die folgenden Fälle bereinigen
                if self.dialog_offen():
                    self.dialog_antwort(True)
                self.ruhig()
            except Exception:
                pass

    # --- Testdaten (über die Mapping-Verwaltung) ---

    def testdaten_anlegen(self):
        v = self.v
        v.vorlage_speichern({"name": "Licht EG", "zuordnungen": [
            zuordnung(1, uebersetzung={"EIN": "ON", "AUS": "OFF"}, richtung="bidirektional"),
            zuordnung(2, aktiv=False), zuordnung(3)]}, "Beleuchtung Erdgeschoss\nzweite Zeile", 0)
        for team in (1, 3):
            vorschau = v.zuweisen_vorschau("Licht EG", [team])
            v.vorlage_zuweisen_team("Licht EG", {"team": team, "erwartete_version": 0, "ersetzen": False,
                                                 "erwartete_vorlagenversion": vorschau["vorlagenversion"],
                                                 "unterschiede_verwerfen": False})
        v.vorlage_speichern({"name": "Licht EG", "zuordnungen": [
            zuordnung(1, uebersetzung={"EIN": "ON", "AUS": "OFF"}, richtung="bidirektional"),
            zuordnung(2, aktiv=False), zuordnung(3), zuordnung(4)]}, "Beleuchtung Erdgeschoss\nzweite Zeile", 1)
        v.vorlage_speichern({"name": XSS_NAME, "zuordnungen": [
            zuordnung(1, "X", bezeichnung="<i>kursiv</i>", topic="Raum/<u>x</u>",
                      uebersetzung={"<b>EIN</b>": "ON"})]}, XSS_BESCHREIBUNG, 0)
        v.vorlage_speichern({"name": "Wird gelöscht", "zuordnungen": []}, None, 0)
        with v.db.transaktion() as con:            # Testdaten: Teamname mit HTML-artigem Inhalt
            con.execute("UPDATE teams SET name = ? WHERE nummer = 6", (XSS_TEAMNAME,))

    # ------------------------------------------------------------------ G1

    def g1_leer(self):
        self.warte("document.body.dataset.bereit === 'ja'", text="pywebviewready")
        self.warte("Number(document.body.dataset.antworten) >= 3", text="erste Daten")
        self.ruhig()
        liste = self.js("[...document.querySelectorAll('#vorlagen li')].map(li => li.textContent)")
        self.pruefe(liste == ["Noch keine Vorlagen vorhanden."], f"Vorlagenliste {liste}")
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "leer", "Hauptbereich nicht «leer»")
        self.pruefe(self.js("document.querySelectorAll('#teams tbody tr').length") == 10, "nicht 10 Teams")
        return "leere Liste und Hauptbereich «Noch keine Vorlagen vorhanden.»; 10 Teams"

    def g1_auswahl(self):
        self.testdaten_anlegen()
        self.aktion(self.knopf("btn-aktualisieren"))
        namen = self.js("[...document.querySelectorAll('.vorlage-knopf')].map(b => b.dataset.name)")
        self.pruefe(namen == [XSS_NAME, "Licht EG", "Wird gelöscht"], f"Liste {namen}")
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "keine_auswahl",
                    "ohne Auswahl kein Hinweis")
        self.waehlen("Licht EG")
        self.pruefe(self.js("document.querySelector('.vorlage-titel').textContent") == "Licht EG", "Titel")
        a = self.angaben()
        self.pruefe(a["Version"] == "v2", f"Version {a}")
        self.pruefe(re.fullmatch(r"\d{2}\.\d{2}\.\d{4}, \d{2}:\d{2}", a["Geändert"]), f"Datum {a['Geändert']!r}")
        self.pruefe(a["Zuordnungen"] == "4 Zuordnungen" and a["Verwendet von"] == "Teams 1, 3", f"Angaben {a}")
        self.pruefe(self.js("document.getElementById('ed-beschreibung').value") == "Beleuchtung Erdgeschoss\nzweite Zeile",
                    "Beschreibung")
        self.pruefe(self.js("document.getElementById('ed-name').readOnly") is True, "Name nicht schreibgeschützt")
        zeilen = self.editor_zeilen()
        erwartet = self.v.vorlage_laden("Licht EG")["zuordnungen"]
        self.pruefe(len(zeilen) == len(erwartet) == 4, f"{len(zeilen)} Zeilen")
        for z, e in zip(zeilen, erwartet):
            self.pruefe({k: z[k] for k in ("bezeichnung", "topic", "gruppenadresse", "dpt", "richtung", "aktiv")}
                        == {k: e[k] for k in ("bezeichnung", "topic", "gruppenadresse", "dpt", "richtung", "aktiv")},
                        f"Zeile {z} ≠ {e}")
        paare = self.js(f"[...{EDITOR_ZEILEN}[0].querySelectorAll('.paar')].map(p => "
                        "[...p.querySelectorAll('input')].map(i => i.value).join('→'))")
        self.pruefe(paare == ["EIN→ON", "AUS→OFF"], f"Übersetzung {paare}")
        self.pruefe(self.js(f"{EDITOR_ZEILEN}[0].querySelector('.uebersetzung-schalter').textContent") == "▸ 2 Werte",
                    "Übersetzungsschalter")
        gewaehlt = self.js("[...document.querySelectorAll('.vorlage-knopf[aria-pressed=\"true\"]')].map(b => b.dataset.name)")
        self.pruefe(gewaehlt == ["Licht EG"], f"Auswahl markiert {gewaehlt}")
        self.waehlen("Wird gelöscht")
        self.pruefe(self.js("document.getElementById('ed-leer').hidden") is False, "leere Vorlage ohne Hinweis")
        self.v.vorlage_loeschen("Wird gelöscht", 1)                # Fehlerzustand: inzwischen gelöscht
        self.waehlen("Licht EG")
        self.aktion(self.vorlage_knopf("Wird gelöscht"))
        zustand = self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                          "document.getElementById('meldungen').className, document.getElementById('meldung-text').textContent]")
        self.pruefe(zustand[0] == "fehler" and "fehler" in zustand[1] and "existiert nicht" in zustand[2], f"Fehler {zustand}")
        self.aktion(self.knopf("btn-aktualisieren"))
        namen = self.js("[...document.querySelectorAll('.vorlage-knopf')].map(b => b.dataset.name)")
        self.pruefe(namen == [XSS_NAME, "Licht EG"] and
                    self.js("document.getElementById('hauptbereich').dataset.zustand") == "keine_auswahl",
                    f"nach Aktualisieren {namen}")
        return "Liste, Details im Editor (Angaben, Beschreibung, 4 Zeilen, Übersetzung), leere Vorlage, Fehlerzustand"

    # ------------------------------------------------------------------ G14

    def g14_html_als_text(self):
        titel = self.js("document.title")
        self.waehlen(XSS_NAME)
        time.sleep(0.5)                                  # Zeit für ein (unerwünschtes) onerror
        self.pruefe(self.js("window.__xss === undefined"), "Skript aus Daten wurde ausgeführt")
        self.pruefe(self.js("document.title") == titel, "Fenstertitel verändert")
        elemente = self.js("document.querySelectorAll('img, b, i, u, script:not([src])').length")
        self.pruefe(elemente == 0, f"{elemente} Elemente aus Daten erzeugt")
        self.pruefe(self.js("document.querySelector('.vorlage-titel').textContent") == XSS_NAME, "Titel nicht als Text")
        self.pruefe(self.js("document.getElementById('ed-name').value") == XSS_NAME, "Name nicht als Wert")
        self.pruefe(self.js("document.getElementById('ed-beschreibung').value") == XSS_BESCHREIBUNG, "Beschreibung")
        zeile = self.editor_zeilen()[0]
        self.pruefe(zeile["bezeichnung"] == "<i>kursiv</i>" and zeile["topic"] == "Raum/<u>x</u>", f"Zuordnung {zeile}")
        paar = self.js(f"{EDITOR_ZEILEN}[0].querySelector('.paar [data-feld=\"mqtt\"]').value")
        self.pruefe(paar == "<b>EIN</b>", f"Übersetzung {paar!r}")
        knopf = self.js(f"({self.vorlage_knopf(XSS_NAME)}).querySelector('.name').textContent")
        self.pruefe(knopf == XSS_NAME, "Listeneintrag nicht als Text")
        team6 = self.js("document.querySelector('#teams tr[data-team=\"6\"] .teamname').textContent")
        self.pruefe(team6 == XSS_TEAMNAME, f"Teamname {team6!r}")
        return "Titel, Name, Beschreibung, Bezeichnung, Topic, Übersetzung, Liste, Teamname als Text/Wert; 0 Elemente"

    # ------------------------------------------------------------------ G2–G7

    def g2_neu(self):
        self.aktion(self.knopf("btn-neu"))
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "neu", "Editor nicht «neu»")
        self.pruefe(self.js("document.getElementById('ed-name').readOnly") is False, "Name schreibgeschützt")
        self.setze("document.getElementById('ed-name')", "Neu A")
        self.setze("document.getElementById('ed-beschreibung')", "Testvorlage")
        self.zeile_plus()
        self.zeile_plus()
        self.zeile_fuellen(0, bezeichnung="A1", topic="Test/A1", gruppenadresse="2/0/1")
        self.zeile_fuellen(1, bezeichnung="A2", topic="Test/A2", gruppenadresse="2/0/2", dpt="5.001",
                           richtung="knx_zu_mqtt")
        self.pruefe(self.js("document.body.dataset.geaendert") == "ja", "Änderungsmerker nicht gesetzt")
        self.aktion(self.knopf("btn-speichern"))
        v = self.v.vorlage_laden("Neu A")
        self.pruefe(v["version"] == 1 and v["beschreibung"] == "Testvorlage", f"DB {v}")
        self.pruefe([(z["bezeichnung"], z["gruppenadresse"], z["dpt"], z["richtung"]) for z in v["zuordnungen"]]
                    == [("A1", "2/0/1", "1.001", "mqtt_zu_knx"), ("A2", "2/0/2", "5.001", "knx_zu_mqtt")], f"DB {v}")
        m = self.meldung()
        self.pruefe("ok" in m[0] and "gespeichert (Version 1)" in m[1], f"Meldung {m}")
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.vorlage") == "Neu A", "nicht ausgewählt")
        self.pruefe(self.js("document.body.dataset.geaendert") == "nein", "Merker nach Speichern")
        self.pruefe("Neu A" in self.js("[...document.querySelectorAll('.vorlage-knopf')].map(b => b.dataset.name)"),
                    "nicht in der Liste")
        return "«Neu A» mit 2 Zuordnungen als Version 1 gespeichert, ausgewählt, Liste aktualisiert"

    def g60_f3_paar(self):
        """AP7.1 C2, Nachweis A3: F3-Paar (Schalt-GA und Status-GA auf demselben Topic) im Vorlagen-Editor."""
        topic = "Licht/Buero/EIN_AUS"
        self.aktion(self.knopf("btn-neu"))
        if self.dialog_offen():                      # ungespeicherte Änderungen eines vorherigen Falls verwerfen
            self.dialog_antwort(True)
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "neu", "Editor nicht «neu»")
        self.setze("document.getElementById('ed-name')", "F3 Paar")
        self.zeile_plus()
        self.zeile_plus()
        self.zeile_fuellen(0, bezeichnung="Büro schalten", topic=topic, gruppenadresse="1/0/1", dpt="1.001",
                           richtung="mqtt_zu_knx")
        self.zeile_fuellen(1, bezeichnung="Büro Status", topic=topic, gruppenadresse="1/1/1", dpt="1.001",
                           richtung="knx_zu_mqtt")
        self.aktion(self.knopf("btn-speichern"))
        m = self.meldung()
        self.pruefe("ok" in m[0] and "gespeichert (Version 1)" in m[1], f"Meldung {m}")
        v = self.v.vorlage_laden("F3 Paar")
        self.pruefe([(z["bezeichnung"], z["topic"], z["gruppenadresse"], z["richtung"]) for z in v["zuordnungen"]]
                    == [("Büro schalten", topic, "1/0/1", "mqtt_zu_knx"), ("Büro Status", topic, "1/1/1", "knx_zu_mqtt")],
                    f"DB {v}")
        self.pruefe(self.js("document.body.dataset.geaendert") == "nein", "Merker nach Speichern")
        return "F3-Paar «F3 Paar» (Schalt-GA 1/0/1, Status-GA 1/1/1, gleiches Topic) als Version 1 gespeichert"

    def g3_name_ungueltig(self):
        vorher = self.db_tabellen()
        ergebnisse = []
        for name, erwartet in (("", "Name der Konfiguration fehlt"), ("licht eg", "Es gibt bereits die Vorlage «Licht EG»"),
                               ("Licht EG", "existiert bereits")):
            self.aktion(self.knopf("btn-neu"))
            if self.dialog_offen():
                self.dialog_antwort(True)
            self.setze("document.getElementById('ed-name')", name)
            self.aktion(self.knopf("btn-speichern"))
            m = self.meldung()
            self.pruefe("fehler" in m[0] and erwartet in m[1], f"Name {name!r}: {m}")
            ergebnisse.append(m[1][:40])
        self.pruefe(self.db_tabellen() == vorher, "Datenbank verändert")
        self.verwerfen()
        return f"leer / «licht eg» / «Licht EG» abgelehnt; Datenbank unverändert"

    def g4_beschreibung(self):
        self.waehlen("Neu A")
        self.setze("document.getElementById('ed-beschreibung')", "x" * 1000)
        z = self.js("[document.getElementById('ed-zaehler').textContent, document.getElementById('ed-zaehler').className]")
        self.pruefe(z[0] == "1000 / 1000" and "zu-lang" not in z[1], f"Zähler {z}")
        self.aktion(self.knopf("btn-speichern"))
        v = self.v.vorlage_laden("Neu A")
        self.pruefe(v["version"] == 2 and len(v["beschreibung"]) == 1000, f"1000 Zeichen: {v['version']}")
        self.setze("document.getElementById('ed-beschreibung')", "y" * 1001)
        self.pruefe(self.js("document.getElementById('ed-beschreibung').value.length") == 1001, "1001 Zeichen gekürzt")
        z = self.js("[document.getElementById('ed-zaehler').textContent, document.getElementById('ed-zaehler').className]")
        self.pruefe(z[0] == "1001 / 1000" and "zu-lang" in z[1], f"Zähler {z}")
        self.aktion(self.knopf("btn-speichern"))
        m = self.meldung()
        self.pruefe("fehler" in m[0] and "Beschreibung ist zu lang (1001 Zeichen, höchstens 1000)" in m[1], f"Meldung {m}")
        v = self.v.vorlage_laden("Neu A")
        self.pruefe(v["version"] == 2 and v["beschreibung"] == "x" * 1000, "bestehende Vorlage verändert")
        self.pruefe(self.js("document.getElementById('ed-beschreibung').value") == "y" * 1001, "Editorinhalt verloren")
        self.verwerfen()
        return "1000 gespeichert (v2); 1001 abgelehnt, Zähler rot, Text nicht gekürzt, Vorlage unverändert"

    def g5_bearbeiten(self):
        self.waehlen("Neu A")
        self.zeile_fuellen(0, gruppenadresse="2/0/9")
        self.js(f"{EDITOR_ZEILEN}[1].querySelector('.haupt-zeile td:last-child button').click()")   # Zeile 2 entfernen
        self.zeile_plus()
        self.zeile_fuellen(1, bezeichnung="B3", topic="Test/B3", gruppenadresse="2/0/3")
        self.js(f"{EDITOR_ZEILEN}[1].querySelector('[data-feld=\"aktiv\"]').click()")          # inaktiv
        self.aktion(self.knopf("btn-speichern"))
        v = self.v.vorlage_laden("Neu A")
        self.pruefe(v["version"] == 3, f"Version {v['version']}")
        self.pruefe([(z["bezeichnung"], z["gruppenadresse"], z["aktiv"]) for z in v["zuordnungen"]]
                    == [("A1", "2/0/9", True), ("B3", "2/0/3", False)], f"Inhalt {v['zuordnungen']}")
        nummern = self.js(f"[...{EDITOR_ZEILEN}].map(e => e.querySelector('td.nr').textContent)")
        self.pruefe(nummern == ["1", "2"], f"Nummern {nummern}")
        return "Zeile geändert, entfernt, hinzugefügt (inaktiv) → Version 3 mit genau diesem Inhalt"

    def g6_e16(self):
        self.waehlen("Neu A")
        self.zeile_fuellen(0, dpt="1.007", richtung="mqtt_zu_knx")
        self.paar_hinzufuegen(0, "STEP_DOWN", "INCREASE")
        self.paar_hinzufuegen(0, "STOP", "INCREASE")
        self.aktion(self.knopf("btn-pruefen"))
        m = self.meldung()
        self.pruefe("ok" in m[0] and "Prüfung bestanden" in m[1], f"Prüfen MQTT→KNX {m}")
        self.aktion(self.knopf("btn-speichern"))
        v = self.v.vorlage_laden("Neu A")
        self.pruefe(v["version"] == 4 and v["zuordnungen"][0]["uebersetzung"] == {"STEP_DOWN": "INCREASE", "STOP": "INCREASE"},
                    f"E16 MQTT→KNX nicht gespeichert: {v['zuordnungen'][0]}")
        self.zeile_fuellen(0, richtung="knx_zu_mqtt")
        self.aktion(self.knopf("btn-pruefen"))
        m = self.meldung()
        self.pruefe("fehler" in m[0] and any("Rückrichtung" in t for t in m[2]), f"Prüfen KNX→MQTT {m}")
        self.pruefe(self.js(f"{EDITOR_ZEILEN}[0].classList.contains('fehlerhaft')"), "Zeile 1 nicht markiert")
        self.aktion(self.knopf("btn-speichern"))
        m = self.meldung()
        self.pruefe("fehler" in m[0], f"Speichern KNX→MQTT nicht abgelehnt {m}")
        v = self.v.vorlage_laden("Neu A")
        self.pruefe(v["version"] == 4 and v["zuordnungen"][0]["richtung"] == "mqtt_zu_knx", "gültige Vorlage verändert")
        self.verwerfen()
        # doppelte MQTT-Werte: strukturell erkannt, nichts gesendet
        self.waehlen("Neu A")
        self.paar_hinzufuegen(1, "EIN", "ON")
        self.paar_hinzufuegen(1, "EIN", "OFF")
        vorher = self.antworten()
        self.aktion(self.knopf("btn-speichern"))
        m = self.meldung()
        self.pruefe("fehler" in m[0] and "Doppelte MQTT-Werte" in m[1] and self.antworten() == vorher,
                    f"Doppelte Werte {m}, Antworten {vorher}→{self.antworten()}")
        self.pruefe(self.js("document.querySelectorAll('#ed-tabelle input.doppelt').length") == 2, "nicht markiert")
        self.verwerfen()
        return "MQTT→KNX mit STEP_DOWN/STOP→INCREASE gültig und gespeichert; KNX→MQTT abgelehnt (markiert, DB v4); " \
               "doppelte MQTT-Werte ohne API-Aufruf markiert"

    def g7_ungueltig(self):
        self.waehlen("Neu A")
        vorher = self.db_tabellen()
        self.zeile_fuellen(1, gruppenadresse="1/9/1")
        self.aktion(self.knopf("btn-speichern"))
        m = self.meldung()
        self.pruefe("fehler" in m[0] and "Mittelgruppe" in m[1], f"Meldung {m}")
        self.pruefe(self.js(f"{EDITOR_ZEILEN}[1].classList.contains('fehlerhaft')"), "Zeile 2 nicht markiert")
        self.pruefe(self.db_tabellen() == vorher, "Datenbank verändert")
        self.pruefe(self.editor_zeilen()[1]["gruppenadresse"] == "1/9/1", "Editorinhalt verloren")
        self.verwerfen()
        return "GA 1/9/1 abgelehnt, Zeile 2 markiert, Datenbank zeilengleich, Editorinhalt erhalten"

    # ------------------------------------------------------------------ G8–G13

    def g8_konflikt_speichern(self):
        self.waehlen("Neu A")
        self.setze("document.getElementById('ed-beschreibung')", "GUI-Änderung")
        fremd = self.v.vorlage_laden("Neu A")
        self.v.vorlage_speichern({"name": "Neu A", "zuordnungen": fremd["zuordnungen"]}, "Fremdänderung", fremd["version"])
        self.aktion(self.knopf("btn-speichern"))
        m = self.meldung()
        self.pruefe("fehler" in m[0] and "inzwischen geändert" in m[1], f"Meldung {m}")
        self.pruefe(self.js("document.getElementById('ed-konflikt').hidden") is False, "Konflikthinweis fehlt")
        self.pruefe(self.js("document.getElementById('ed-beschreibung').value") == "GUI-Änderung", "Editorinhalt verloren")
        v = self.v.vorlage_laden("Neu A")
        self.pruefe(v["beschreibung"] == "Fremdänderung" and v["version"] == 5, "Fremdänderung überschrieben")
        self.aktion("document.querySelector('[data-aktion=\"neu-laden\"]')")
        self.dialog_antwort(False)                                   # Abbrechen: Editor unverändert
        self.pruefe(self.js("document.getElementById('ed-beschreibung').value") == "GUI-Änderung", "nach Abbrechen verändert")
        self.pruefe(self.js("document.getElementById('ed-konflikt').hidden") is False, "Konflikthinweis verschwunden")
        self.aktion("document.querySelector('[data-aktion=\"neu-laden\"]')")
        self.dialog_antwort(True)
        self.pruefe(self.js("document.getElementById('ed-beschreibung').value") == "Fremdänderung", "nicht neu geladen")
        self.pruefe(self.angaben()["Version"] == "v5" and self.js("document.body.dataset.geaendert") == "nein", "Zustand")
        return "Konflikt gemeldet, Editor und Fremdänderung erhalten; Neu laden: Abbrechen behält, OK lädt v5"

    def g9_loeschen(self):
        self.v.vorlage_speichern({"name": "Temp", "zuordnungen": []}, None, 0)
        self.aktion(self.knopf("btn-aktualisieren"))
        self.waehlen("Temp")
        self.aktion(self.knopf("btn-loeschen"))
        text = self.dialog_antwort(False)
        self.pruefe(text == "Vorlage «Temp» wirklich löschen?", f"Dialogtext {text!r}")
        self.pruefe(any(v["name"] == "Temp" for v in self.v.vorlagen_liste()), "trotz Abbrechen gelöscht")
        self.aktion(self.knopf("btn-loeschen"))
        self.dialog_antwort(True)
        self.pruefe(not any(v["name"] == "Temp" for v in self.v.vorlagen_liste()), "nicht gelöscht")
        self.pruefe("Temp" not in self.js("[...document.querySelectorAll('.vorlage-knopf')].map(b => b.dataset.name)"),
                    "noch in der Liste")
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "keine_auswahl", "Auswahl")
        return "Abbrechen behält «Temp»; Bestätigen löscht, Liste und Auswahl zurückgesetzt"

    def g10_verwendet(self):
        self.waehlen("Licht EG")
        zustand = self.js("[document.getElementById('btn-loeschen').disabled, document.getElementById('btn-loeschen').dataset.gesperrt,"
                          " document.getElementById('ed-loesch-hinweis').textContent]")
        self.pruefe(zustand[0] is True and zustand[1] == "ja" and "Teams 1, 3" in zustand[2], f"Sperre {zustand}")
        vorher = self.db_tabellen()
        self.js("window.pywebview.api.vorlage_loeschen('Licht EG', 2).then(r => window.__erzwungen = r)")
        self.warte("window.__erzwungen !== undefined", text="erzwungener Aufruf")
        r = json.loads(self.js("JSON.stringify(window.__erzwungen)"))
        self.pruefe(r["ok"] is False and r["daten"]["art"] == "datenbank" and "verwendet" in r["fehler"], f"API {r}")
        self.pruefe(self.db_tabellen() == vorher, "Datenbank verändert")
        return "Löschen gesperrt mit Hinweis «Teams 1, 3»; erzwungener API-Aufruf abgelehnt"

    def g11_konflikt_loeschen(self):
        self.v.vorlage_speichern({"name": "Temp2", "zuordnungen": []}, None, 0)
        self.aktion(self.knopf("btn-aktualisieren"))
        self.waehlen("Temp2")
        self.v.vorlage_speichern({"name": "Temp2", "zuordnungen": []}, "fremd", 1)
        self.aktion(self.knopf("btn-loeschen"))
        self.dialog_antwort(True)
        m = self.meldung()
        self.pruefe("fehler" in m[0] and "inzwischen geändert" in m[1], f"Meldung {m}")
        v = self.v.vorlage_laden("Temp2")
        self.pruefe(v["version"] == 2, "Vorlage gelöscht oder verändert")
        return "Versionskonflikt gemeldet, Vorlage (v2) bleibt erhalten"

    def g12_fehlerhafte_antworten(self):
        try:
            self.api.vorlagen_liste = lambda *a: {"ok": True}                       # kein vollständiges E11
            self.aktion(self.knopf("btn-aktualisieren"))
            m1 = self.meldung()

            def kaputt(*a):
                raise RuntimeError("interner Fehler")
            self.api.vorlagen_liste = kaputt                                        # abgelehnter Aufruf
            self.aktion(self.knopf("btn-aktualisieren"))
            m2 = self.meldung()
        finally:
            del self.api.vorlagen_liste
        self.pruefe("fehler" in m1[0] and m1[1] == "Ungültige Antwort von Python.", f"Format {m1}")
        self.pruefe("fehler" in m2[0] and m2[1] == "Die Verbindung zu Python ist fehlgeschlagen.", f"Verbindung {m2}")
        self.pruefe("interner Fehler" not in json.dumps(m2), "interner Text angezeigt")
        self.aktion(self.knopf("btn-aktualisieren"))
        m3 = self.meldung()
        self.pruefe("ok" in m3[0], f"danach nicht bedienbar {m3}")
        return "ungültiges Format und abgelehnter Aufruf mit festen Meldungen; danach wieder bedienbar"

    def g13_doppelklick(self):
        self.waehlen("Neu A")
        version = self.v.vorlage_laden("Neu A")["version"]
        self.setze("document.getElementById('ed-beschreibung')", "Doppelklick")
        original = self.api.vorlage_speichern
        aufrufe = []

        def gezaehlt(*a):
            aufrufe.append(1)
            time.sleep(0.6)
            return original(*a)
        self.api.vorlage_speichern = gezaehlt
        try:
            self.js("for (let i = 0; i < 10; i++) document.getElementById('btn-speichern').click()")
            self.ruhig()
        finally:
            del self.api.vorlage_speichern
        self.pruefe(len(aufrufe) == 1, f"{len(aufrufe)} Aufrufe")
        self.pruefe(self.v.vorlage_laden("Neu A")["version"] == version + 1, "nicht genau einmal gespeichert")
        return "10 Klicks → genau 1 Aufruf von vorlage_speichern, Version +1"

    # ------------------------------------------------------------------ G15–G17

    def g15_ungespeichert(self):
        self.waehlen("Neu A")
        self.zeile_fuellen(0, gruppenadresse="3/3/3")
        self.pruefe(self.js("document.body.dataset.geaendert") == "ja" and
                    self.js("document.getElementById('ed-geaendert').hidden") is False, "Merker «● geändert» fehlt")
        for ausloeser in (self.vorlage_knopf("Licht EG"), self.knopf("btn-neu"), self.knopf("btn-aktualisieren"),
                          self.knopf("btn-verwerfen")):
            self.aktion(ausloeser)
            text = self.dialog_antwort(False)
            self.pruefe(text == "Ungespeicherte Änderungen verwerfen?", f"Dialogtext {text!r}")
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.vorlage") == "Neu A", "Editor gewechselt")
            self.pruefe(self.editor_zeilen()[0]["gruppenadresse"] == "3/3/3", "Änderung verloren")
        self.aktion(self.vorlage_knopf("Licht EG"))
        self.dialog_antwort(True)
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.vorlage") == "Licht EG", "nicht gewechselt")
        self.pruefe(self.js("document.body.dataset.geaendert") == "nein", "Merker nicht zurückgesetzt")
        self.pruefe(self.v.vorlage_laden("Neu A")["zuordnungen"][0]["gruppenadresse"] == "2/0/9", "verworfen gespeichert")
        return "Rückfrage bei Wechsel, Neu, Aktualisieren, Verwerfen; Abbrechen behält alles; Bestätigen wechselt"

    def g16_trennlinien(self):
        messung = json.loads(self.js("""JSON.stringify([...document.querySelectorAll('#teams tbody tr')].map(tr => {
            const r = tr.getBoundingClientRect();
            return {team: tr.dataset.team, zeile: [r.top, r.bottom],
                    zellen: [...tr.cells].map(td => { const z = td.getBoundingClientRect();
                        return [z.top, z.bottom, getComputedStyle(td).display]; })};
        }))"""))
        for zeile in messung:
            for oben, unten, anzeige in zeile["zellen"]:
                self.pruefe(anzeige == "table-cell", f"Team {zeile['team']}: Zelle mit display {anzeige}")
                self.pruefe(abs(oben - zeile["zeile"][0]) < 0.5 and abs(unten - zeile["zeile"][1]) < 0.5,
                            f"Team {zeile['team']}: Zelle {oben}-{unten} statt {zeile['zeile']}")
        return f"{len(messung)} Zeilen, alle Zellen table-cell und bündig"

    # ------------------------------------------------------------------ G18–G22 (5c-1)

    def zuweisen(self, name, team):
        vorschau = self.v.zuweisen_vorschau(name, [team])
        self.v.vorlage_zuweisen_team(name, {"team": team, "erwartete_version": 0, "ersetzen": False,
                                            "erwartete_vorlagenversion": vorschau["vorlagenversion"],
                                            "unterschiede_verwerfen": False})

    def kopie_aendern(self, team, zuordnungen):
        kopie = self.v.team_mapping_laden(team)
        self.v.team_mapping_speichern(team, {"name": kopie["name"], "zuordnungen": zuordnungen}, kopie["version"])

    def teamdaten_anlegen(self):
        """Alle sechs Status (Teams 1 und 3 haben bereits Kopien von «Licht EG» v1, die Vorlage ist v2)."""
        v = self.v
        licht = v.vorlage_laden("Licht EG")["zuordnungen"]               # v2: Licht 1–4
        l1, l2, l3, _ = [dict(z) for z in licht]
        # Team 3: neue Vorlagenversion und eigene Änderungen (Feld, Übersetzung, eigene Zeile, Reihenfolge)
        self.kopie_aendern(3, [dict(l1, topic="Licht/Raum1/neu", uebersetzung={"EIN": "ON"}), l3, l2,
                               zuordnung(9, "Eigen")])
        self.zuweisen("Licht EG", 2)                                     # Team 2: entspricht Vorlage
        self.zuweisen("Licht EG", 4)                                     # Team 4: eigene Änderungen
        self.kopie_aendern(4, [l1, l2, dict(l3, gruppenadresse="1/0/33", aktiv=False)])
        v.vorlage_speichern({"name": "Gleich", "zuordnungen": [zuordnung(1, "G")]}, None, 0)
        self.zuweisen("Gleich", 9)                                       # Team 9: neue Version, Inhalt gleich
        v.vorlage_speichern({"name": "Gleich", "zuordnungen": [zuordnung(1, "G")]}, "nur Beschreibung", 1)
        konfig = mapping.konfiguration_aus_dict({"name": "Frei", "zuordnungen": [
            zuordnung(1, "Frei"), zuordnung(2, "Frei", dpt="5.001", richtung="knx_zu_mqtt")]})
        v.db.team_mapping_ersetzen_ohne_vorlage(replace(konfig, team=8), 0)   # Team 8: ohne Vorlage
        self.zuweisen(XSS_NAME, 10)                                      # Team 10: HTML-artige Werte
        xss = dict(v.vorlage_laden(XSS_NAME)["zuordnungen"][0], topic=XSS_TOPIC)
        self.kopie_aendern(10, [xss])
        with v.db.transaktion() as con:
            con.execute("UPDATE teams SET name = ? WHERE nummer = 10", (XSS_TEAMNAME_10,))
        # Teams 5, 6 (HTML-artiger Name) und 7: kein Mapping

    def schreibschutz_setzen(self):
        self.schreibaufrufe = []
        for name in SCHREIBEND:
            def gesperrt(*a, _name=name):
                self.schreibaufrufe.append(_name)
                return {"ok": False, "daten": {"art": "unerwartet"}, "fehler": "im Test gesperrt"}
            setattr(self.api, name, gesperrt)

    def schreibschutz_beenden(self):
        for name in SCHREIBEND:
            self.api.__dict__.pop(name, None)
        return getattr(self, "schreibaufrufe", [])

    def team_knopf(self, nr):
        return f"document.querySelector('.team-knopf[data-team=\"{nr}\"]')"

    def team_waehlen(self, nr):
        self.aktion(self.team_knopf(nr))
        self.pruefe(not self.dialog_offen(), f"unerwartete Rückfrage beim Wählen von Team {nr}")
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.team") == str(nr), f"Team {nr} nicht geladen")

    def hauptbereich_ohne_eingaben(self):
        """Team ohne Kopie: keine Eingabefelder; Aktionen «Vorlage zuweisen …» (5c-3a) und «Importieren …» (5d-2)."""
        anzahl = self.js("document.querySelectorAll('#hauptbereich input, #hauptbereich select, "
                         "#hauptbereich textarea, #hauptbereich [contenteditable]').length")
        self.pruefe(anzahl == 0, f"{anzahl} Eingabeelemente in der Teamansicht")
        knoepfe = self.js("[...document.querySelectorAll('#hauptbereich button')].map(b => [b.id, b.textContent])")
        self.pruefe(knoepfe == [["btn-team-zuweisen", "Vorlage zuweisen …"], ["btn-import", "Importieren …"]],
                    f"Schaltflächen {knoepfe}")

    def tabelle(self, selektor):
        return json.loads(self.js(f"JSON.stringify([...document.querySelectorAll('{selektor}')].map(tr => "
                                  "[tr.dataset.art || '', ...[...tr.cells].map(td => td.textContent)]))"))

    def erwarteter_vergleich(self, team):
        u = self.v.vergleich(team)["unterschiede"]
        zeilen = [["geaendert", "≠", g["bezeichnung"], FELD_TEXT[f["feld"]], feld_text(f["feld"], f["bisher"]),
                   feld_text(f["feld"], f["neu"])] for g in u["geaendert"] for f in g["felder"]]
        zeilen += [["nur_bisher", "−", b, "", "vorhanden", "fehlt"] for b in u["nur_bisher"]]
        zeilen += [["nur_neu", "+", b, "", "fehlt", "vorhanden"] for b in u["nur_neu"]]
        text = (f"{u['gleich']} gleich · {len(u['geaendert'])} geändert · {len(u['nur_bisher'])} nur in der Teamkopie"
                f" · {len(u['nur_neu'])} nur in der Vorlage" + (" · Reihenfolge geändert" if u["reihenfolge_geaendert"] else ""))
        return u, zeilen, text

    def g18_team_ohne_kopie(self):
        self.teamdaten_anlegen()
        self.aktion(self.knopf("btn-aktualisieren"))
        self.db_vorher = self.db_tabellen()
        self.schreibschutz_setzen()
        # Teamliste: alle sechs Status mit Symbol und Text wie teams_uebersicht()
        liste = json.loads(self.js("JSON.stringify([...document.querySelectorAll('#teams tbody tr')].map(tr => "
                                   "[tr.dataset.team, tr.querySelector('td.status').className, "
                                   "tr.querySelector('td.status').textContent]))"))
        uebersicht = {e["team"]: e["status"] for e in self.v.teams_uebersicht()}
        for team, klasse, text in liste:
            s = uebersicht[int(team)]
            self.pruefe(klasse == "status status-" + s["status"] and text == STATUS_SYMBOL[s["status"]] + s["text"],
                        f"Team {team}: {klasse} {text!r} statt {s}")
        alle = {s["status"] for s in uebersicht.values()}
        self.pruefe(alle == set(STATUS_SYMBOL), f"nicht alle sechs Status: {sorted(alle)}")
        vorher = self.antworten()
        self.team_waehlen(7)
        self.pruefe(self.antworten() == vorher, "Aufruf für ein Team ohne Kopie")
        b = self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                    "document.querySelector('#hauptbereich .kennzeichen').textContent, "
                    "document.querySelector('#hauptbereich .team-titel').textContent, "
                    "document.getElementById('hauptbereich').textContent]")
        self.pruefe(b[0] == "team_leer" and b[1] == "TEAMKOPIE" and b[2] == "Team 7", f"Ansicht {b[:3]}")
        self.pruefe("Team 7 hat noch keine Teamkopie." in b[3], "Hinweis fehlt")
        self.hauptbereich_ohne_eingaben()
        markiert = self.js("[[...document.querySelectorAll('.team-knopf[aria-pressed=\"true\"]')].map(b => b.dataset.team), "
                           "[...document.querySelectorAll('#teams tr.gewaehlt')].map(tr => tr.dataset.team), "
                           "document.querySelectorAll('.vorlage-knopf[aria-pressed=\"true\"]').length]")
        self.pruefe(markiert == [["7"], ["7"], 0], f"Markierung {markiert}")
        # Tastatur: Team-Schaltflächen sind fokussierbar
        self.pruefe(self.js(f"(() => {{ const b = {self.team_knopf(5)}; b.focus(); "
                            "return document.activeElement === b; })()"), "Team-Schaltfläche nicht fokussierbar")
        return "Teamliste mit allen sechs Status wie teams_uebersicht(); Team 7: Hinweis ohne Eingaben, einzige Aktion " \
               "«Vorlage zuweisen …», ohne Aufruf, markiert"

    def g19_team_mit_kopie(self):
        geprueft = []
        for team in (1, 2, 3, 4, 8, 9, 10):
            self.team_waehlen(team)
            k = self.v.team_mapping_laden(team)
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "team", "Zustand")
            self.pruefe(self.js("[...document.querySelectorAll('#hauptbereich .kennzeichen')].map(e => e.textContent)")
                        == ["TEAMKOPIE"], "Kennzeichen")
            a = self.angaben()
            h = k["herkunft"]
            erwartet = {"Mapping": k["name"], "Eigene Version": f"v{k['version']}",
                        "Zuordnungen": f"{len(k['zuordnungen'])} Zuordnung" + ("" if len(k["zuordnungen"]) == 1 else "en"),
                        "Herkunft": f"Vorlage «{h['vorlage']}», Version {h['vorlage_version']}" if h else "ohne Vorlage",
                        "Status": STATUS_SYMBOL[k["status"]["status"]] + k["status"]["text"]}
            if h:
                erwartet["Aktuelle Vorlage"] = f"Version {k['status']['vorlage_version_aktuell']}"
            self.pruefe(re.fullmatch(r"\d{2}\.\d{2}\.\d{4}, \d{2}:\d{2}", a.pop("Geändert", "")), f"Team {team}: Datum")
            self.pruefe(a == erwartet, f"Team {team}: Angaben {a} statt {erwartet}")
            self.pruefe(self.js("document.querySelector('#hauptbereich dd.status').className")
                        == "status status-" + k["status"]["status"], f"Team {team}: Statusklasse")
            # 5c-2: Zuordnungen im bearbeitbaren Editor (Werte wie team_mapping_laden); Name nur in den Angaben
            self.pruefe(self.team_editor_inhalt() == self.team_soll(k["zuordnungen"]),
                        f"Team {team}: Editor {self.team_editor_inhalt()} statt {self.team_soll(k['zuordnungen'])}")
            self.pruefe(self.js("document.querySelectorAll('#ed-name, #ed-beschreibung').length") == 0,
                        f"Team {team}: Name oder Beschreibung bearbeitbar")
            self.pruefe(self.js("document.body.dataset.geaendert") == "nein", f"Team {team}: Merker gesetzt")
            geprueft.append(f"{team}:{k['status']['status']}")
        self.pruefe(self.js("document.querySelector('#hauptbereich .team-titel').textContent")
                    == "Team 10 – " + XSS_TEAMNAME_10, "Teamname im Titel")
        self.waehlen("Licht EG")                                       # Gegenprobe: Vorlage gekennzeichnet
        self.pruefe(self.js("[...document.querySelectorAll('#hauptbereich .kennzeichen')].map(e => e.textContent)")
                    == ["VORLAGE"], "Vorlage nicht gekennzeichnet")
        self.pruefe(self.js("document.querySelectorAll('.team-knopf[aria-pressed=\"true\"]').length") == 0,
                    "Teamauswahl nicht aufgehoben")
        return "Angaben, Status, Editorzeilen wie team_mapping_laden(); Name/Beschreibung nicht bearbeitbar; " + \
               ", ".join(geprueft)

    def g20_vergleich_gleich(self):
        for team in (2, 9):
            self.team_waehlen(team)
            v = self.js("[document.getElementById('team-vergleich').tagName, document.getElementById('team-vergleich').open, "
                        "document.getElementById('team-vergleich').dataset.ergebnis, "
                        "document.querySelector('#team-vergleich summary').textContent, "
                        "document.querySelector('.vergleich-zusammenfassung').textContent, "
                        "document.querySelectorAll('#team-vergleich table').length]")
            u = self.v.vergleich(team)["unterschiede"]
            s = self.v.vergleich(team)["status"]
            self.pruefe(not (u["geaendert"] or u["nur_bisher"] or u["nur_neu"] or u["reihenfolge_geaendert"]),
                        f"Testdaten Team {team}")
            self.pruefe(v == ["DETAILS", False, "gleich",
                              f"Vergleich mit Vorlage «{s['vorlage']}» (Version {s['vorlage_version_aktuell']})",
                              "Kein Unterschied zwischen Teamkopie und Vorlage.", 0], f"Team {team}: {v}")
        self.js("document.querySelector('#team-vergleich summary').click()")       # aufklappen und wieder zu
        self.pruefe(self.js("document.getElementById('team-vergleich').open") is True, "nicht aufklappbar")
        self.js("document.querySelector('#team-vergleich summary').click()")
        self.pruefe(self.js("document.getElementById('team-vergleich').open") is False, "nicht zuklappbar")
        self.team_waehlen(8)
        v = self.js("[document.getElementById('team-vergleich').dataset.ergebnis, "
                    "document.getElementById('team-vergleich').textContent]")
        self.pruefe(v[0] == "ohne_vorlage" and "Keine Vorlage zugeordnet – kein Vergleich möglich." in v[1], f"Team 8: {v}")
        return "Team 2 (entspricht) und 9 (neue Version, Inhalt gleich): «Kein Unterschied», aufklappbar; Team 8 ohne Vorlage"

    def g21_vergleich_unterschiede(self):
        info = []
        for team in (1, 3, 4, 10):
            self.team_waehlen(team)
            u, soll, text = self.erwarteter_vergleich(team)
            ist = self.tabelle("#team-vergleich tbody tr")
            self.pruefe(ist == soll, f"Team {team}: {ist} statt {soll}")
            zusammenfassung = self.js("document.querySelector('.vergleich-zusammenfassung').textContent")
            self.pruefe(zusammenfassung == text, f"Team {team}: {zusammenfassung!r} statt {text!r}")
            status = self.v.vergleich(team)["status"]["status"]
            hinweis = self.js("document.getElementById('team-vergleich').textContent.includes("
                              "'Unterschiede können eigene Änderungen enthalten')")
            self.pruefe(hinweis == (status == "neue_version"), f"Team {team}: Hinweis neue Version {hinweis}")
            info.append(f"{team}:{''.join(z[1] for z in ist)}")
        u3 = self.v.vergleich(3)["unterschiede"]
        self.pruefe(u3["reihenfolge_geaendert"] and u3["geaendert"] and u3["nur_bisher"] and u3["nur_neu"],
                    "Testdaten Team 3 decken nicht alle Arten ab")
        return "Zeilen und Zusammenfassung identisch mit vergleich(); " + " ".join(info)

    def g22_html_und_rueckfrage(self):
        titel = self.js("document.title")
        self.team_waehlen(10)
        self.js("document.getElementById('team-vergleich').open = true")
        time.sleep(0.5)                                  # Zeit für ein (unerwünschtes) onerror
        self.pruefe(self.js("window.__xss === undefined"), "Skript aus Daten wurde ausgeführt")
        self.pruefe(self.js("document.title") == titel, "Fenstertitel verändert")
        elemente = self.js("document.querySelectorAll('img, b, i, u, script:not([src])').length")
        self.pruefe(elemente == 0, f"{elemente} Elemente aus Daten erzeugt")
        zeile = self.team_editor_inhalt()[0]                    # 5c-2: Werte in Eingabefeldern
        self.pruefe(zeile["bezeichnung"] == "<i>kursiv</i>" and zeile["topic"] == XSS_TOPIC and
                    zeile["paare"] == [["<b>EIN</b>", "ON"]], f"Zeile {zeile}")
        diff = self.tabelle("#team-vergleich tbody tr")
        self.pruefe(diff == [["geaendert", "≠", "<i>kursiv</i>", "MQTT-Topic", XSS_TOPIC, "Raum/<u>x</u>"]], f"Vergleich {diff}")
        liste = self.js("document.querySelector('#teams tr[data-team=\"10\"] .teamname').textContent")
        self.pruefe(liste == XSS_TEAMNAME_10, f"Teamname Liste {liste!r}")
        self.team_waehlen(6)
        self.pruefe(self.js("document.querySelector('#hauptbereich .team-titel').textContent") == "Team 6 – " + XSS_TEAMNAME,
                    "Teamname Team 6")
        # Rückfrage bei ungespeicherten Änderungen vor dem Wechsel zu einem Team
        self.waehlen("Neu A")
        self.zeile_fuellen(0, gruppenadresse="4/4/4")
        self.aktion(self.team_knopf(4))
        self.pruefe(self.dialog_antwort(False) == "Ungespeicherte Änderungen verwerfen?", "keine Rückfrage")
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.vorlage") == "Neu A" and
                    self.editor_zeilen()[0]["gruppenadresse"] == "4/4/4", "nach Abbrechen gewechselt")
        self.aktion(self.team_knopf(4))
        self.dialog_antwort(True)
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.team") == "4", "nicht gewechselt")
        self.pruefe(self.js("document.body.dataset.geaendert") == "nein", "Merker nach Teamwechsel")
        # Aktualisieren lädt das gewählte Team erneut
        self.aktion(self.knopf("btn-aktualisieren"))
        self.pruefe(self.dialog_offen() is False and
                    self.js("document.getElementById('hauptbereich').dataset.team") == "4", "Team nach Aktualisieren")
        aufrufe = self.schreibschutz_beenden()
        self.pruefe(aufrufe == [], f"schreibende Aufrufe: {aufrufe}")
        self.pruefe(self.db_tabellen() == self.db_vorher, "Datenbank in G18–G22 verändert")
        return "HTML-artige Werte und Teamnamen nur als Text, 0 Elemente; Rückfrage vor Teamwechsel; " \
               "0 schreibende Aufrufe, Datenbank zeilengleich"

    # ------------------------------------------------------------------ G23–G30 (5c-2)

    def team_editor_inhalt(self):
        """Editorzeilen der Teamkopie: Felder der Hauptzeile und Übersetzungspaare (Werte aus den Eingabefeldern)."""
        return json.loads(self.js(
            f"JSON.stringify([...{EDITOR_ZEILEN}].map(e => {{ const o = Object.fromEntries("
            "[...e.querySelectorAll('.haupt-zeile [data-feld]')].map(f => "
            "[f.dataset.feld, f.type === 'checkbox' ? f.checked : f.value])); "
            "o.paare = [...e.querySelectorAll('.paar')].map(p => [p.querySelector('[data-feld=\"mqtt\"]').value, "
            "p.querySelector('[data-feld=\"knx\"]').value]); return o; }))"))

    @staticmethod
    def team_soll(zuordnungen):
        return [{"bezeichnung": z["bezeichnung"], "richtung": z["richtung"], "topic": z["topic"],
                 "gruppenadresse": z["gruppenadresse"], "dpt": z["dpt"], "aktiv": z["aktiv"],
                 "paare": [[k, v] for k, v in (z["uebersetzung"] or {}).items()]} for z in zuordnungen]

    def team_schnappschuss(self):
        """Je Team: (Mapping-Zeile, Einträge) oder None; dazu alle Vorlagen mit Einträgen."""
        with self.v.db.verbindung() as con:
            teams = {}
            for tid, nummer in [tuple(r) for r in con.execute("SELECT id, nummer FROM teams")]:
                m = con.execute("SELECT id, * FROM team_mappings WHERE team_id = ?", (tid,)).fetchone()
                teams[nummer] = None if m is None else (
                    tuple(m), [tuple(e) for e in con.execute(
                        "SELECT * FROM team_eintraege WHERE team_mapping_id = ? ORDER BY id", (m[0],))])
            vorlagen = [tuple(r) for r in con.execute("SELECT * FROM mapping_vorlagen ORDER BY id")] + \
                       [tuple(r) for r in con.execute("SELECT * FROM vorlage_eintraege ORDER BY id")]
        return teams, vorlagen

    def isoliert(self, team, text, ablauf):
        """G28: Ablauf ausführen; die übrigen neun Teams und alle Vorlagen müssen zeilengleich bleiben."""
        vorher_teams, vorher_vorlagen = self.team_schnappschuss()
        ablauf()
        nachher_teams, nachher_vorlagen = self.team_schnappschuss()
        for t in range(1, 11):
            if t != team:
                self.pruefe(vorher_teams[t] == nachher_teams[t], f"{text}: Team {t} verändert")
        self.pruefe(vorher_vorlagen == nachher_vorlagen, f"{text}: Vorlagen verändert")
        self.isolationen.append(text)

    def zusatz(self):
        return self.js("document.getElementById('dialog-zusatz').textContent")

    def konflikt_sichtbar(self):
        return self.js("!!document.getElementById('ed-konflikt') && !document.getElementById('ed-konflikt').hidden")

    def g23_team_speichern(self):
        self.isolationen = []
        self.start_teams, _ = self.team_schnappschuss()
        self.team_waehlen(2)
        vorher = self.v.team_mapping_laden(2)
        self.pruefe(vorher["status"]["status"] == "entspricht_vorlage", f"Testdaten Team 2: {vorher['status']}")

        def bearbeiten():
            self.zeile_fuellen(0, gruppenadresse="1/0/21")
            self.js(f"{EDITOR_ZEILEN}[1].querySelector('[data-feld=\"aktiv\"]').click()")       # Licht 2 aktiv
            self.paar_hinzufuegen(2, "EIN", "ON")
            self.zeile_plus()
            self.zeile_fuellen(4, bezeichnung="Neu 5", topic="Licht/Raum5", gruppenadresse="1/0/5")
            self.pruefe(self.js("document.body.dataset.geaendert") == "ja" and
                        self.js("document.getElementById('ed-geaendert').hidden") is False, "Merker fehlt")
            self.aktion(self.knopf("btn-pruefen"))
            m = self.meldung()
            self.pruefe("ok" in m[0] and "Prüfung bestanden: 5 Zuordnungen" in m[1], f"Prüfen {m}")
            self.aktion(self.knopf("btn-speichern"))
        self.isoliert(2, "G23 Speichern", bearbeiten)
        k = self.v.team_mapping_laden(2)
        self.pruefe(k["version"] == vorher["version"] + 1, f"Version {vorher['version']} → {k['version']}")
        self.pruefe(k["status"]["status"] == "eigene_aenderungen", f"Status {k['status']}")
        self.pruefe(k["herkunft"] == vorher["herkunft"], f"Herkunft {vorher['herkunft']} → {k['herkunft']}")
        z = k["zuordnungen"]
        self.pruefe(len(z) == 5 and z[0]["gruppenadresse"] == "1/0/21" and z[1]["aktiv"] is True and
                    z[2]["uebersetzung"] == {"EIN": "ON"} and z[4]["bezeichnung"] == "Neu 5", f"Inhalt {z}")
        self.pruefe(self.team_editor_inhalt() == self.team_soll(z), "Editor nach Speichern ≠ Datenbank")
        m = self.meldung()
        self.pruefe("ok" in m[0] and m[1].startswith(f"Teamkopie von Team 2 gespeichert (Version {k['version']})"),
                    f"Meldung {m}")
        self.pruefe(self.angaben()["Eigene Version"] == f"v{k['version']}" and
                    self.js("document.body.dataset.geaendert") == "nein", "Angaben/Merker nach Speichern")
        liste = self.js("document.querySelector('#teams tr[data-team=\"2\"] td.status').className")
        self.pruefe(liste == "status status-eigene_aenderungen", f"Teamtabelle {liste}")
        self.pruefe(self.js("document.getElementById('team-vergleich').dataset.ergebnis") == "unterschiede",
                    "Vergleich nicht aktualisiert")
        self.isoliert(2, "G23 unverändert speichern", lambda: self.aktion(self.knopf("btn-speichern")))
        k2 = self.v.team_mapping_laden(2)
        self.pruefe(k2["version"] == k["version"] + 1 and k2["zuordnungen"] == z, "unverändert: Version nicht +1")
        return f"v{vorher['version']} → v{k['version']} (Feld, aktiv, Paar, neue Zeile), eigene_aenderungen, " \
               f"Herkunft erhalten, Liste/Vergleich aktualisiert; unverändert → v{k2['version']}"

    def g24_team_ungueltig(self):
        self.team_waehlen(4)
        vorher = self.db_tabellen()

        def ungueltig():
            self.zeile_fuellen(1, gruppenadresse="1/9/1")
            self.aktion(self.knopf("btn-pruefen"))
            m = self.meldung()
            self.pruefe("fehler" in m[0] and any("Mittelgruppe" in t for t in m[2] + [m[1]]), f"Prüfen {m}")
            self.aktion(self.knopf("btn-speichern"))
            m = self.meldung()
            self.pruefe("fehler" in m[0] and "Mittelgruppe" in m[1], f"Speichern {m}")
            self.pruefe(self.js(f"{EDITOR_ZEILEN}[1].classList.contains('fehlerhaft')"), "Zeile 2 nicht markiert")
            self.pruefe(self.team_editor_inhalt()[1]["gruppenadresse"] == "1/9/1", "Editorinhalt verloren")
            # Versionsschutz: geladene Version 0 → weder Speichern noch Löschen wird gesendet
            self.zeile_fuellen(1, gruppenadresse="1/0/2")
            self.js("zustand.editor.version = 0")
            antworten = self.antworten()
            self.aktion(self.knopf("btn-speichern"))
            m1 = self.meldung()
            self.aktion(self.knopf("btn-loeschen"))
            self.dialog_antwort(True)
            m2 = self.meldung()
            self.pruefe(self.antworten() == antworten, f"bei Version 0 gesendet ({antworten} → {self.antworten()})")
            for m in (m1, m2):
                self.pruefe("fehler" in m[0] and "Es wurde nichts gesendet" in m[1], f"Versionsschutz {m}")
        self.isoliert(4, "G24 ungültig", ungueltig)
        self.pruefe(self.db_tabellen() == vorher, "Datenbank verändert")
        self.verwerfen()
        self.pruefe(self.angaben()["Eigene Version"] == f"v{self.v.team_mapping_laden(4)['version']}", "nach Verwerfen")
        return "GA 1/9/1: Prüfen/Speichern abgelehnt, Zeile markiert, Editor erhalten; Version 0: nichts gesendet; " \
               "Datenbank zeilengleich"

    def g25_team_e16(self):
        self.team_waehlen(4)
        version = self.v.team_mapping_laden(4)["version"]

        def e16():
            self.zeile_fuellen(1, dpt="1.007", richtung="mqtt_zu_knx")
            self.paar_hinzufuegen(1, "STEP_DOWN", "INCREASE")
            self.paar_hinzufuegen(1, "STOP", "INCREASE")
            self.aktion(self.knopf("btn-pruefen"))
            m = self.meldung()
            self.pruefe("ok" in m[0] and "Prüfung bestanden" in m[1], f"Prüfen MQTT→KNX {m}")
            self.aktion(self.knopf("btn-speichern"))
            self.zeile_fuellen(1, richtung="knx_zu_mqtt")
            self.aktion(self.knopf("btn-pruefen"))
            m = self.meldung()
            self.pruefe("fehler" in m[0] and any("Rückrichtung" in t for t in m[2]), f"Prüfen KNX→MQTT {m}")
            self.aktion(self.knopf("btn-speichern"))
            m = self.meldung()
            self.pruefe("fehler" in m[0] and self.js(f"{EDITOR_ZEILEN}[1].classList.contains('fehlerhaft')"),
                        f"Speichern KNX→MQTT {m}")
        self.isoliert(4, "G25 E16", e16)
        k = self.v.team_mapping_laden(4)
        self.pruefe(k["version"] == version + 1 and k["zuordnungen"][1]["richtung"] == "mqtt_zu_knx" and
                    k["zuordnungen"][1]["uebersetzung"] == {"STEP_DOWN": "INCREASE", "STOP": "INCREASE"},
                    f"Datenbank {k['version']} {k['zuordnungen'][1]}")
        self.verwerfen()
        return f"MQTT→KNX STEP_DOWN/STOP→INCREASE gespeichert (v{k['version']}); KNX→MQTT abgelehnt, Datenbank unverändert"

    def g26_team_loeschen(self):
        self.team_waehlen(9)
        version = self.v.team_mapping_laden(9)["version"]
        vorlage = self.v.team_mapping_laden(9)["herkunft"]["vorlage"]

        def loeschen():
            self.aktion(self.knopf("btn-loeschen"))
            self.pruefe(self.js("document.activeElement && document.activeElement.id") == "dialog-abbrechen",
                        "Abbrechen nicht vorausgewählt")
            z1 = self.zusatz()
            text = self.dialog_antwort(False)
            self.pruefe(text == "Teamkopie von Team 9 wirklich löschen?", f"Dialogtext {text!r}")
            self.pruefe(z1 == f"Version {version}. Team 9 hat danach kein Mapping; die Vorlage bleibt unverändert.",
                        f"Zusatz {z1!r}")
            self.pruefe(self.v.team_mapping_laden(9)["version"] == version, "trotz Abbrechen gelöscht")
            self.zeile_fuellen(0, gruppenadresse="1/0/99")                    # ungespeicherte Änderung
            self.aktion(self.knopf("btn-loeschen"))
            z2 = self.zusatz()
            self.pruefe(z2.endswith(" Ungespeicherte Änderungen gehen ebenfalls verloren."), f"Zusatz {z2!r}")
            self.dialog_antwort(True)
        self.isoliert(9, "G26 Löschen", loeschen)
        team9 = next(t for t in self.v.teams_uebersicht() if t["team"] == 9)
        self.pruefe(team9["mapping"] is None, "Teamkopie nicht gelöscht")
        a = self.js("[document.getElementById('hauptbereich').dataset.zustand, document.getElementById('hauptbereich')"
                    ".textContent, document.body.dataset.geaendert, document.querySelector('#teams tr[data-team=\"9\"] "
                    "td.status').className]")
        self.pruefe(a[0] == "team_leer" and "Team 9 hat noch keine Teamkopie." in a[1] and a[2] == "nein" and
                    a[3] == "status status-kein_mapping", f"Ansicht {a}")
        m = self.meldung()
        self.pruefe("ok" in m[0] and "gelöscht" in m[1], f"Meldung {m}")
        eintrag = next(v for v in self.v.vorlagen_liste() if v["name"] == vorlage)
        self.pruefe(eintrag["teams"] == [], f"Vorlage {eintrag}")
        self.waehlen(vorlage)                                    # R3: Vorlage jetzt löschbar
        self.pruefe(self.js("[document.getElementById('btn-loeschen').disabled, "
                            "document.getElementById('btn-loeschen').dataset.gesperrt === undefined]") == [False, True],
                    "Vorlage weiterhin gesperrt")
        self.aktion(self.knopf("btn-loeschen"))
        self.dialog_antwort(True)
        self.pruefe(not any(v["name"] == vorlage for v in self.v.vorlagen_liste()), "Vorlage nicht löschbar")
        return f"Abbrechen (vorausgewählt) behält v{version}; Bestätigen (mit Hinweis auf ungespeicherte Änderungen) " \
               f"löscht nur Team 9; Vorlage «{vorlage}» danach freigegeben und gelöscht"

    def g27_team_konflikte(self):
        self.team_waehlen(3)

        def fremd_aendern(topic):
            k = self.v.team_mapping_laden(3)
            z = [dict(x) for x in k["zuordnungen"]]
            z[1]["topic"] = topic
            self.v.team_mapping_speichern(3, {"name": k["name"], "zuordnungen": z}, k["version"])
            return k["version"] + 1

        def speichern_konflikt():
            self.zeile_fuellen(0, gruppenadresse="1/0/77")
            fremd = fremd_aendern("Fremd/A")
            self.aktion(self.knopf("btn-speichern"))
            m = self.meldung()
            self.pruefe("fehler" in m[0] and "inzwischen geändert" in m[1] and self.konflikt_sichtbar(), f"Konflikt {m}")
            k = self.v.team_mapping_laden(3)
            self.pruefe(k["version"] == fremd and k["zuordnungen"][1]["topic"] == "Fremd/A" and
                        k["zuordnungen"][0]["gruppenadresse"] != "1/0/77", "Fremdänderung überschrieben")
            self.pruefe(self.team_editor_inhalt()[0]["gruppenadresse"] == "1/0/77", "Editorinhalt verloren")
            self.aktion("document.querySelector('[data-aktion=\"neu-laden\"]')")
            self.pruefe(self.dialog_antwort(False) == "Ungespeicherte Änderungen verwerfen?", "keine Rückfrage")
            self.pruefe(self.team_editor_inhalt()[0]["gruppenadresse"] == "1/0/77" and self.konflikt_sichtbar(),
                        "nach Abbrechen verändert")
            self.aktion("document.querySelector('[data-aktion=\"neu-laden\"]')")
            self.dialog_antwort(True)
            self.pruefe(self.team_editor_inhalt()[1]["topic"] == "Fremd/A" and not self.konflikt_sichtbar() and
                        self.angaben()["Eigene Version"] == f"v{fremd}", "nicht neu geladen")

        def loeschen_konflikt():
            fremd = fremd_aendern("Fremd/B")
            self.aktion(self.knopf("btn-loeschen"))
            self.dialog_antwort(True)
            m = self.meldung()
            self.pruefe("fehler" in m[0] and "inzwischen geändert" in m[1] and self.konflikt_sichtbar(), f"Konflikt {m}")
            self.pruefe(self.v.team_mapping_laden(3)["version"] == fremd, "trotz Konflikt gelöscht")
            self.aktion("document.querySelector('[data-aktion=\"neu-laden\"]')")      # ohne Änderungen: ohne Rückfrage
            self.pruefe(not self.dialog_offen() and self.angaben()["Eigene Version"] == f"v{fremd}", "nicht neu geladen")

        def inzwischen_geloescht():
            self.zeile_fuellen(0, gruppenadresse="1/0/78")
            self.v.team_mapping_loeschen(3, self.v.team_mapping_laden(3)["version"])
            self.aktion(self.knopf("btn-speichern"))
            m = self.meldung()
            self.pruefe("fehler" in m[0] and self.konflikt_sichtbar(), f"Speichern gelöscht {m}")
            self.js("document.getElementById('ed-konflikt').hidden = true")
            self.aktion(self.knopf("btn-loeschen"))
            self.dialog_antwort(True)
            m = self.meldung()
            self.pruefe("fehler" in m[0] and m[1] == "Team 3 hat kein Mapping." and self.konflikt_sichtbar(),
                        f"Löschen gelöscht {m}")
            self.pruefe(self.team_editor_inhalt()[0]["gruppenadresse"] == "1/0/78", "Editorinhalt verloren")
            self.aktion("document.querySelector('[data-aktion=\"neu-laden\"]')")
            self.dialog_antwort(True)
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "team_leer",
                        "nach Neu laden nicht «ohne Teamkopie»")
        self.isoliert(3, "G27 Konflikt Speichern", speichern_konflikt)
        self.isoliert(3, "G27 Konflikt Löschen", loeschen_konflikt)
        self.isoliert(3, "G27 inzwischen gelöscht", inzwischen_geloescht)
        # Andere Datenbankfehler sind kein Versionskonflikt (Antworten simuliert, Datenbank unberührt)
        self.team_waehlen(10)
        vorher = self.db_tabellen()
        gesperrt = {"ok": False, "daten": {"art": "datenbank"}, "fehler": "Die Datenbank ist gesperrt."}
        fehlt = {"ok": False, "daten": {"art": "datenbank"}, "fehler": "Team 10 hat kein Mapping."}
        try:
            self.api.team_mapping_loeschen = lambda *a: gesperrt
            self.aktion(self.knopf("btn-loeschen"))
            self.dialog_antwort(True)
            m1, k1 = self.meldung(), self.konflikt_sichtbar()
            self.api.team_mapping_speichern = lambda *a: fehlt          # beim Speichern kein Konfliktfall
            self.aktion(self.knopf("btn-speichern"))
            m2, k2 = self.meldung(), self.konflikt_sichtbar()
        finally:
            self.api.__dict__.pop("team_mapping_loeschen", None)
            self.api.__dict__.pop("team_mapping_speichern", None)
        self.pruefe("fehler" in m1[0] and m1[1] == "Die Datenbank ist gesperrt." and not k1, f"anderer Fehler {m1} {k1}")
        self.pruefe("fehler" in m2[0] and not k2, f"Speichern {m2} {k2}")
        self.pruefe(self.db_tabellen() == vorher, "Datenbank verändert")
        return "Speichern/Löschen nach Fremdänderung: Konflikt, Editor und Fremdänderung erhalten, Neu laden mit " \
               "Rückfrage; inzwischen gelöscht: Konflikt, danach «ohne Teamkopie»; andere Fehler ohne Konfliktbox"

    def g28_isolation(self):
        jetzt, _ = self.team_schnappschuss()
        unberuehrt = [t for t in (1, 5, 6, 7, 8) if self.start_teams[t] == jetzt[t]]
        self.pruefe(unberuehrt == [1, 5, 6, 7, 8], f"nie bearbeitete Teams verändert: {unberuehrt}")
        self.pruefe(len(self.isolationen) >= 8, f"nur {len(self.isolationen)} Isolationsprüfungen")
        return f"{len(self.isolationen)} Aktionen je mit Schnappschuss: übrige neun Teams und Vorlagen zeilengleich; " \
               "Teams 1, 5–8 seit G23 unverändert"

    def g29_team_ungespeichert(self):
        self.team_waehlen(10)
        vorher, _ = self.team_schnappschuss()
        self.zeile_fuellen(0, gruppenadresse="9/9/9")
        for ausloeser in (self.team_knopf(4), self.vorlage_knopf("Licht EG"), self.knopf("btn-aktualisieren"),
                          self.knopf("btn-neu"), self.knopf("btn-verwerfen")):
            self.aktion(ausloeser)
            text = self.dialog_antwort(False)
            self.pruefe(text == "Ungespeicherte Änderungen verwerfen?", f"Dialogtext {text!r}")
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.team") == "10" and
                        self.team_editor_inhalt()[0]["gruppenadresse"] == "9/9/9", f"nach Abbrechen ({ausloeser})")
        self.aktion(self.team_knopf(4))                              # Team → Team bestätigen
        self.dialog_antwort(True)
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.team") == "4" and
                    self.js("document.body.dataset.geaendert") == "nein", "Team → Team")
        self.zeile_fuellen(0, gruppenadresse="9/9/8")
        self.aktion(self.vorlage_knopf("Licht EG"))                  # Team → Vorlage bestätigen
        self.dialog_antwort(True)
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.vorlage") == "Licht EG", "Team → Vorlage")
        self.zeile_fuellen(0, gruppenadresse="9/9/7")
        self.aktion(self.team_knopf(2))                              # Vorlage → Team
        self.dialog_antwort(False)
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.vorlage") == "Licht EG", "Vorlage → Team")
        self.aktion(self.team_knopf(2))
        self.dialog_antwort(True)
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.team") == "2", "Vorlage → Team")
        nachher, _ = self.team_schnappschuss()
        self.pruefe(nachher == vorher, "verworfene Änderungen gespeichert")
        return "Rückfrage bei Team→Team, Team→Vorlage, Aktualisieren, Neu, Verwerfen und Vorlage→Team; " \
               "Abbrechen behält alles, Bestätigen wechselt; nichts gespeichert"

    def g30_team_doppelklick(self):
        self.team_waehlen(2)
        version = self.v.team_mapping_laden(2)["version"]
        self.zeile_fuellen(0, topic="Doppel/Klick")
        original = self.api.team_mapping_speichern
        aufrufe = []

        def gezaehlt(*a):
            aufrufe.append(1)
            time.sleep(0.6)
            return original(*a)
        self.api.team_mapping_speichern = gezaehlt
        try:
            self.js("for (let i = 0; i < 10; i++) document.getElementById('btn-speichern').click()")
            self.ruhig()
        finally:
            self.api.__dict__.pop("team_mapping_speichern", None)
        self.pruefe(len(aufrufe) == 1, f"{len(aufrufe)} Aufrufe")
        self.pruefe(self.v.team_mapping_laden(2)["version"] == version + 1, "nicht genau einmal gespeichert")
        return "10 Klicks → genau 1 Aufruf von team_mapping_speichern, Version +1"

    # ------------------------------------------------------------------ G31–G38 (5c-3a: Auswahl und Vorschau)

    @staticmethod
    def diff_soll(u):
        """Erwartete Zeilen und Zusammenfassung der Unterschiede (wie vergleichTabelle/vergleichZusammenfassung)."""
        zeilen = [["geaendert", "≠", g["bezeichnung"], FELD_TEXT[f["feld"]], feld_text(f["feld"], f["bisher"]),
                   feld_text(f["feld"], f["neu"])] for g in u["geaendert"] for f in g["felder"]]
        zeilen += [["nur_bisher", "−", b, "", "vorhanden", "fehlt"] for b in u["nur_bisher"]]
        zeilen += [["nur_neu", "+", b, "", "fehlt", "vorhanden"] for b in u["nur_neu"]]
        text = (f"{u['gleich']} gleich · {len(u['geaendert'])} geändert · {len(u['nur_bisher'])} nur in der Teamkopie"
                f" · {len(u['nur_neu'])} nur in der Vorlage" + (" · Reihenfolge geändert" if u["reihenfolge_geaendert"] else ""))
        return zeilen, text

    def zw_schritt(self):
        return self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                       "document.getElementById('hauptbereich').dataset.schritt || null]")

    def zw_teams_waehlen(self, nummern):
        self.js(f"(() => {{ for (const c of document.querySelectorAll('#zw-teams input[data-team]')) "
                f"c.checked = {json.dumps(list(nummern))}.includes(Number(c.dataset.team)); "
                "document.getElementById('zw-teams').dispatchEvent(new Event('change', {bubbles: true})); })()")

    def zw_bestaetigen(self, team, bestaetigung, wert=True):
        self.js(f"(() => {{ const c = document.querySelector('.zw-team[data-team=\"{team}\"] "
                f"[data-bestaetigung=\"{bestaetigung}\"]'); c.checked = {json.dumps(wert)}; "
                "c.dispatchEvent(new Event('change', {bubbles: true})); })()")

    def zw_vorschau_knopf_frei(self):
        return self.js("!document.getElementById('btn-zw-vorschau').disabled")

    def zw_ziele(self):
        return json.loads(self.js("JSON.stringify(zuweisenZiele())"))

    def zw_bloecke(self):
        return json.loads(self.js(
            "JSON.stringify([...document.querySelectorAll('.zw-team')].map(b => { "
            "const t = (s) => b.querySelector(s) ? b.querySelector(s).textContent : null; "
            "const st = b.querySelector('p.status'); return {team: Number(b.dataset.team), "
            "aktion: b.dataset.vorschauAktion, senden: b.dataset.senden, titel: t('h3'), aktion_text: t('.zw-aktion'), "
            "status: st ? [st.className, st.textContent] : null, warnung: !!b.querySelector('.zw-warnung'), "
            "gleich: !!b.querySelector('.zw-inhalt-gleich'), zusammenfassung: t('.vergleich-zusammenfassung'), "
            "bestaetigungen: [...b.querySelectorAll('[data-bestaetigung]')].map(c => c.dataset.bestaetigung), "
            "senden_text: t('.zw-senden')}; }))"))

    def vorschau_pruefen(self, name, teams):
        """Vorschau in der GUI vollständig gegen zuweisen_vorschau() (Python) prüfen; gibt die Vorschau zurück."""
        soll = self.v.zuweisen_vorschau(name, teams)
        namen = {t["team"]: t["teamname"] for t in self.v.teams_uebersicht()}
        self.pruefe(self.zw_schritt() == ["zuweisen", "vorschau"], f"nicht in der Vorschau: {self.zw_schritt()}")
        kopf = self.js("document.querySelector('#hauptbereich .zw-vorlage-text').textContent")
        self.pruefe(kopf == f"Vorlage «{name}», Version {soll['vorlagenversion']} (Stand der Vorschau).", f"Kopf {kopf!r}")
        bloecke = self.zw_bloecke()
        self.pruefe([b["team"] for b in bloecke] == [t["team"] for t in soll["teams"]], f"Teams {bloecke}")
        for b, t in zip(bloecke, soll["teams"]):
            n = t["team"]
            standard = f"Team {n}"
            titel = standard if not namen[n] or namen[n] == standard else f"{standard} – {namen[n]}"
            self.pruefe(b["titel"] == titel and b["aktion"] == t["aktion"] and
                        b["bestaetigungen"] == t["bestaetigungen"], f"Team {n}: {b} ≠ {t}")
            if t["aktion"] == "neu":
                self.pruefe(b["aktion_text"] == f"Neue Teamkopie – Team {n} hat noch kein Mapping." and
                            b["status"] is None and b["zusammenfassung"] is None, f"Team {n} neu: {b}")
                continue
            h = t["bestehend"]["herkunft"]
            herkunft = f"Vorlage «{h['vorlage']}», Version {h['vorlage_version']}" if h else "ohne Vorlage"
            s = t["bestehend"]["status"]
            self.pruefe(b["aktion_text"] == f"Ersetzt die bestehende Teamkopie (Version {t['bestehend']['version']}, "
                                          f"Herkunft: {herkunft}).", f"Team {n}: {b['aktion_text']!r}")
            self.pruefe(b["status"] == ["status status-" + s["status"], STATUS_SYMBOL[s["status"]] + s["text"]],
                        f"Team {n}: Status {b['status']}")
            u = t["unterschiede"]
            if u["inhalt_gleich"]:
                self.pruefe(b["gleich"] and not b["warnung"] and b["zusammenfassung"] is None, f"Team {n} gleich: {b}")
            else:
                zeilen, text = self.diff_soll(u)
                ist = self.tabelle(f".zw-team[data-team=\"{n}\"] .vergleich-tabelle tbody tr")
                self.pruefe(b["warnung"] and b["zusammenfassung"] == text and ist == zeilen,
                            f"Team {n}: Unterschiede {ist} / {b['zusammenfassung']!r} statt {zeilen} / {text!r}")
        # frisch erstellte Vorschau: keine Häkchen → «Zuweisen» nur frei, wenn ein Team keine Bestätigung braucht
        frei = any(not t["bestaetigungen"] for t in soll["teams"])
        zuweisen = self.js("[document.getElementById('btn-zw-zuweisen').disabled, "
                           "document.getElementById('btn-zw-zuweisen').dataset.gesperrt]")
        self.pruefe(zuweisen == [not frei, "nein" if frei else "ja"], f"«Zuweisen» {zuweisen}, erwartet frei={frei}")
        return soll

    def g31_zw_neu(self):
        self.zuweisen("Temp2", 5)                    # Testdaten für G33: Kopie mit gleichem Inhalt wie die Vorlage
        self.aktion(self.knopf("btn-aktualisieren"))
        self.zw_vorher = self.db_tabellen()
        self.schreibschutz_setzen()                  # ab hier bis G38e: jeder schreibende API-Aufruf wird erfasst
        # Einstieg 1: Vorlagen-Editor
        self.waehlen("Licht EG")
        self.aktion(self.knopf("btn-zuweisen"))
        self.pruefe(self.zw_schritt() == ["zuweisen", "auswahl"], f"Schritt {self.zw_schritt()}")
        wahl = json.loads(self.js("JSON.stringify([...document.querySelectorAll('.zw-team-wahl')].map(l => [Number("
                                  "l.querySelector('input').dataset.team), l.querySelector('input').checked, "
                                  "l.querySelector('.status').className, l.querySelector('.status').textContent]))"))
        uebersicht = {t["team"]: t["status"] for t in self.v.teams_uebersicht()}
        self.pruefe([w[0] for w in wahl] == list(range(1, 11)) and not any(w[1] for w in wahl), f"Auswahl {wahl}")
        for team, _, klasse, text in wahl:
            s = uebersicht[team]
            self.pruefe(klasse == "status status-" + s["status"] and text == STATUS_SYMBOL[s["status"]] + s["text"],
                        f"Team {team}: Status {klasse} {text!r}")
        self.pruefe(not self.zw_vorschau_knopf_frei(), "Vorschau ohne Auswahl möglich")
        self.zw_teams_waehlen([3, 7])
        self.pruefe(self.zw_vorschau_knopf_frei(), "Vorschau trotz Auswahl gesperrt")
        self.aktion(self.knopf("btn-zw-vorschau"))
        self.vorschau_pruefen("Licht EG", [3, 7])
        self.pruefe([b["senden"] for b in self.zw_bloecke()] == ["ja", "ja"], "neue Kopien nicht «würde gesendet»")
        vv = self.v.zuweisen_vorschau("Licht EG", [3, 7])["vorlagenversion"]
        self.pruefe(self.zw_ziele()["ziele"] == [
            {"team": t, "erwartete_version": 0, "erwartete_vorlagenversion": vv, "ersetzen": False,
             "unterschiede_verwerfen": False} for t in (3, 7)], f"Ziele {self.zw_ziele()}")
        self.pruefe(self.js("document.getElementById('btn-zw-zuweisen').textContent") == "Zuweisen (2 Teams)" and
                    self.js("document.getElementById('zw-zusammenfassung').textContent") == "Würde gesendet: Teams 3, 7",
                    "Zusammenfassung")
        # Einstieg 2: Team ohne Kopie (Team 9 vorausgewählt, Vorlage wählen)
        self.team_waehlen(9)
        self.aktion(self.knopf("btn-team-zuweisen"))
        gewaehlt = self.js("[...document.querySelectorAll('#zw-teams input:checked')].map(c => Number(c.dataset.team))")
        self.pruefe(gewaehlt == [9] and self.js("document.getElementById('zw-vorlage').value") == "" and
                    not self.zw_vorschau_knopf_frei(), f"Team-Einstieg {gewaehlt}")
        self.setze("document.getElementById('zw-vorlage')", "Licht EG")
        self.pruefe(self.zw_vorschau_knopf_frei(), "Vorschau nach Vorlagenwahl gesperrt")
        self.aktion(self.knopf("btn-zw-vorschau"))
        self.vorschau_pruefen("Licht EG", [9])
        return "Einstieg Vorlage (Teams 3, 7) und Team 9 (vorausgewählt): «neu», ohne Häkchen, würde gesendet; " \
               "Ziele mit Version 0 und Vorlagenversion aus der Vorschau; nichts gesendet"

    def g34_zw_unterschiede(self):
        self.waehlen("Licht EG")
        self.aktion(self.knopf("btn-zuweisen"))
        self.zw_teams_waehlen([1, 2])
        self.aktion(self.knopf("btn-zw-vorschau"))
        soll = self.vorschau_pruefen("Licht EG", [1, 2])
        self.pruefe(all(t["bestaetigungen"] == ["ersetzen", "unterschiede_verwerfen"] for t in soll["teams"]),
                    f"Testdaten {[t['bestaetigungen'] for t in soll['teams']]}")
        self.pruefe([b["senden"] for b in self.zw_bloecke()] == ["nein", "nein"] and self.zw_ziele()["ziele"] == [],
                    "ohne Häkchen gesendet")
        self.zw_bestaetigen(1, "ersetzen")                    # G32: nur «Ersetzen» → weiterhin nicht gesendet
        self.pruefe(self.zw_bloecke()[0]["senden"] == "nein" and self.zw_ziele()["nichtGesendet"] == [1, 2],
                    "nur «Ersetzen» genügt nicht")
        self.zw_bestaetigen(1, "unterschiede_verwerfen")
        t1 = soll["teams"][0]
        self.pruefe(self.zw_ziele() == {"ziele": [{"team": 1, "erwartete_version": t1["erwartete_version"],
                                                   "erwartete_vorlagenversion": soll["vorlagenversion"],
                                                   "ersetzen": True, "unterschiede_verwerfen": True}],
                                        "nichtGesendet": [2]}, f"Ziele {self.zw_ziele()}")
        b = self.zw_bloecke()
        self.pruefe(b[0]["senden"] == "ja" and b[0]["senden_text"] == "✓ würde gesendet" and
                    b[1]["senden_text"] == "✗ würde nicht gesendet – Bestätigung fehlt", f"Anzeige {b}")
        self.pruefe(self.js("document.getElementById('zw-zusammenfassung').textContent") ==
                    "Würde gesendet: Team 1 · nicht gesendet (Bestätigung fehlt): Team 2", "Zusammenfassung")
        self.zw_bestaetigen(1, "ersetzen", False)             # Häkchen wieder entfernt → nicht gesendet
        self.pruefe(self.zw_bloecke()[0]["senden"] == "nein" and
                    self.js("document.getElementById('btn-zw-zuweisen').textContent") == "Zuweisen (0 Teams)" and
                    self.js("document.getElementById('btn-zw-zuweisen').disabled") is True,
                    "nach Entfernen weiterhin gesendet oder «Zuweisen» frei")
        return "Teams 1, 2: Unterschiede zeichengleich mit zuweisen_vorschau(); zwei Häkchen nötig (nur «Ersetzen» → " \
               "nicht gesendet, G32); Ziele mit Versionen aus der Vorschau"

    def g33_zw_inhalt_gleich(self):
        self.waehlen("Temp2")
        self.aktion(self.knopf("btn-zuweisen"))
        self.zw_teams_waehlen([5])
        self.aktion(self.knopf("btn-zw-vorschau"))
        soll = self.vorschau_pruefen("Temp2", [5])
        self.pruefe(soll["teams"][0]["bestaetigungen"] == ["ersetzen"], f"Testdaten {soll['teams'][0]}")
        self.pruefe(self.zw_bloecke()[0]["senden"] == "nein", "ohne Häkchen gesendet")
        self.zw_bestaetigen(5, "ersetzen")
        self.pruefe(self.zw_ziele()["ziele"] == [{"team": 5, "erwartete_version": soll["teams"][0]["erwartete_version"],
                                                  "erwartete_vorlagenversion": soll["vorlagenversion"],
                                                  "ersetzen": True, "unterschiede_verwerfen": False}],
                    f"Ziele {self.zw_ziele()}")
        return "Team 5 (Inhalt gleich): nur «Ersetzen bestätigen», Hinweis «keine Zuordnungen verloren»; " \
               "mit Häkchen würde gesendet (unterschiede_verwerfen false)"

    def g35_zw_abbrechen(self):
        self.waehlen("Licht EG")
        self.aktion(self.knopf("btn-zuweisen"))
        self.aktion(self.knopf("btn-zw-abbrechen"))                         # Schritt 1
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.vorlage") == "Licht EG" and
                    "abgebrochen" in self.meldung()[1], "Abbrechen in Schritt 1")
        self.aktion(self.knopf("btn-zuweisen"))
        self.zw_teams_waehlen([1, 4, 7])
        self.aktion(self.knopf("btn-zw-vorschau"))
        self.zw_bestaetigen(1, "ersetzen")
        self.aktion(self.knopf("btn-zw-zurueck"))                           # Zurück: Auswahl bleibt
        gewaehlt = self.js("[...document.querySelectorAll('#zw-teams input:checked')].map(c => Number(c.dataset.team))")
        self.pruefe(self.zw_schritt() == ["zuweisen", "auswahl"] and gewaehlt == [1, 4, 7], f"Zurück {gewaehlt}")
        self.aktion(self.knopf("btn-zw-vorschau"))
        self.pruefe(self.zw_bloecke()[0]["senden"] == "nein", "Häkchen nach neuer Vorschau noch gesetzt")
        self.aktion(self.knopf("btn-zw-abbrechen"))                         # Schritt 2
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.vorlage") == "Licht EG", "Abbrechen Schritt 2")
        self.team_waehlen(9)                                               # Einstieg Team: zurück zum Team
        self.aktion(self.knopf("btn-team-zuweisen"))
        self.aktion(self.knopf("btn-zw-abbrechen"))
        self.pruefe(self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                            "document.getElementById('hauptbereich').dataset.team]") == ["team_leer", "9"], "Team-Einstieg")
        return "Abbrechen in Schritt 1 und 2 (Vorlage und Team); «Zurück» behält die Auswahl, neue Vorschau ohne Häkchen"

    def g38d_zw_ungespeichert(self):
        self.waehlen("Neu A")
        self.setze("document.getElementById('ed-beschreibung')", "ungespeichert vor dem Zuweisen")
        self.aktion(self.knopf("btn-zuweisen"))
        self.pruefe(self.dialog_antwort(False) == "Ungespeicherte Änderungen verwerfen?", "keine Rückfrage")
        self.pruefe(self.js("document.getElementById('ed-beschreibung').value") == "ungespeichert vor dem Zuweisen" and
                    self.zw_schritt()[0] == "vorlage", "nach Abbrechen verändert")
        self.aktion(self.knopf("btn-zuweisen"))
        self.dialog_antwort(True)
        self.pruefe(self.zw_schritt() == ["zuweisen", "auswahl"] and
                    "Vorlage «Neu A», Version" in self.js("document.querySelector('.zw-vorlage-text').textContent"),
                    "nach Bestätigen nicht im Zuweisen-Ablauf")
        self.pruefe(self.v.vorlage_laden("Neu A")["beschreibung"] != "ungespeichert vor dem Zuweisen", "gespeichert")
        return "Rückfrage vor «Zuweisen an Teams …»: Abbrechen behält den Editor, Bestätigen startet mit dem " \
               "gespeicherten Stand"

    def g38e_zw_html(self):
        titel = self.js("document.title")
        self.waehlen(XSS_NAME)
        self.aktion(self.knopf("btn-zuweisen"))
        namen = self.js("[...document.querySelectorAll('.zw-teamname')].map(s => s.textContent)")
        self.pruefe(f"Team 6 – {XSS_TEAMNAME}" in namen and f"Team 10 – {XSS_TEAMNAME_10}" in namen, f"Namen {namen}")
        self.zw_teams_waehlen([6, 10])
        self.aktion(self.knopf("btn-zw-vorschau"))
        self.vorschau_pruefen(XSS_NAME, [6, 10])
        time.sleep(0.5)
        self.pruefe(self.js("window.__xss === undefined") and self.js("document.title") == titel, "Skript ausgeführt")
        elemente = self.js("document.querySelectorAll('img, b, i, u, script:not([src])').length")
        self.pruefe(elemente == 0, f"{elemente} Elemente aus Daten erzeugt")
        self.aktion(self.knopf("btn-zw-abbrechen"))
        aufrufe = self.schreibschutz_beenden()
        self.pruefe(aufrufe == [], f"schreibende Aufrufe in 5c-3a: {aufrufe}")
        self.pruefe(self.db_tabellen() == self.zw_vorher, "Datenbank in G31–G38e verändert")
        return "Vorlagenname, Teamnamen und Unterschiede nur als Text, 0 Elemente; G31–G38e: 0 schreibende Aufrufe " \
               "(auch kein vorlage_zuweisen), Datenbank zeilengleich"

    def g38_zw_vorschau_geloescht(self):
        self.v.vorlage_speichern({"name": "Weg", "zuordnungen": [zuordnung(1, "Weg")]}, None, 0)
        self.aktion(self.knopf("btn-aktualisieren"))
        self.waehlen("Weg")
        self.aktion(self.knopf("btn-zuweisen"))
        self.zw_teams_waehlen([7])
        self.v.vorlage_loeschen("Weg", 1)                                  # gelöscht vor der Vorschau
        vorher = self.db_tabellen()
        self.aktion(self.knopf("btn-zw-vorschau"))
        m = self.meldung()
        b = self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                    "document.getElementById('hauptbereich').textContent]")
        self.pruefe("fehler" in m[0] and "Weg" in m[1], f"Meldung {m}")
        self.pruefe(b[0] == "fehler" and "existiert nicht mehr" in b[1], f"Ansicht {b}")
        self.pruefe("Weg" not in self.js("[...document.querySelectorAll('.vorlage-knopf')].map(k => k.dataset.name)"),
                    "Liste nicht aktualisiert")
        self.pruefe(self.db_tabellen() == vorher, "Datenbank verändert")
        return "Vorlage vor der Vorschau gelöscht: Meldung aus Python, Liste aktualisiert, keine Vorschau, nichts gespeichert"

    # ------------------------------------------------------------------ G31–G38f (5c-3b: Senden und Ergebnis)

    def zw_starten(self, vorlage, teams):
        self.waehlen(vorlage)
        self.aktion(self.knopf("btn-zuweisen"))
        self.zw_teams_waehlen(teams)
        self.aktion(self.knopf("btn-zw-vorschau"))
        return self.vorschau_pruefen(vorlage, teams)

    def zw_senden(self, ok=True):
        """«Zuweisen» klicken, Abschlussrückfrage lesen und beantworten. Gibt (Text, Zusatz, Vorauswahl) zurück."""
        self.aktion(self.knopf("btn-zw-zuweisen"))
        self.pruefe(self.dialog_offen(), "keine Abschlussrückfrage")
        vorauswahl = self.js("document.activeElement && document.activeElement.id")
        zusatz = self.zusatz()
        text = self.dialog_antwort(ok)
        return text, zusatz, vorauswahl

    def zw_ergebnis(self):
        return json.loads(self.js(
            "JSON.stringify({gesamt: [document.getElementById('zw-gesamt').className, "
            "document.getElementById('zw-gesamt').textContent], zeilen: [...document.querySelectorAll('.zw-ergebnis')]"
            ".map(b => [Number(b.dataset.team), b.dataset.art, b.querySelector('.zw-ergebnis-art').textContent, "
            "b.querySelector('.zw-ergebnis-text').textContent]), erneut: document.getElementById('btn-zw-erneut') ? "
            "document.getElementById('btn-zw-erneut').textContent : null})"))

    def zw_isoliert(self, teams, text, ablauf, vorlagen=True):
        """G38f: Ablauf ausführen; alle nicht ausgewählten Teams (und optional alle Vorlagen) bleiben zeilengleich."""
        vorher_teams, vorher_vorlagen = self.team_schnappschuss()
        ablauf()
        nachher_teams, nachher_vorlagen = self.team_schnappschuss()
        for t in range(1, 11):
            if t not in teams:
                self.pruefe(vorher_teams[t] == nachher_teams[t], f"{text}: nicht ausgewähltes Team {t} verändert")
        if vorlagen:
            self.pruefe(vorher_vorlagen == nachher_vorlagen, f"{text}: Vorlagen verändert")
        self.zw_isolationen.append(text)

    def vorlage_inhalt(self, name):
        """Eigener Inhalt einer Vorlage ohne die Liste der verwendenden Teams (die sich beim Zuweisen ändert)."""
        v = self.v.vorlage_laden(name)
        return {k: v[k] for k in ("name", "beschreibung", "version", "geaendert", "zuordnungen")}

    def zw_aufzeichnen(self):
        """Echte Zuweisung, aber jeder Aufruf von vorlage_zuweisen wird mit seinen Argumenten aufgezeichnet."""
        self.zw_gesendet = []
        original = self.api.vorlage_zuweisen

        def aufzeichnen(*a):
            self.zw_gesendet.append(json.loads(json.dumps(a)))
            return original(*a)
        self.api.vorlage_zuweisen = aufzeichnen

    def g31b_zw_neu_senden(self):
        self.zw_isolationen = []
        self.zw_start_teams, _ = self.team_schnappschuss()
        self.zw_start_vorlagen = {n: self.vorlage_inhalt(n) for n in ("Licht EG", XSS_NAME, "Neu A")}
        self.zw_aufzeichnen()
        soll = self.zw_starten("Licht EG", [3])

        def senden():
            text, zusatz, vorauswahl = self.zw_senden()
            self.pruefe(text == f"Vorlage «Licht EG» (Version {soll['vorlagenversion']}) an Team 3 zuweisen?",
                        f"Dialogtext {text!r}")
            self.pruefe(zusatz.startswith("Neue Teamkopie: Team 3.") and vorauswahl == "dialog-abbrechen",
                        f"Zusatz {zusatz!r}, Vorauswahl {vorauswahl}")
        self.zw_isoliert({3}, "G31 neue Kopie", senden)
        self.pruefe(self.zw_gesendet == [["Licht EG", [{"team": 3, "erwartete_version": 0,
                                                         "erwartete_vorlagenversion": soll["vorlagenversion"],
                                                         "ersetzen": False, "unterschiede_verwerfen": False}]]],
                    f"gesendet {self.zw_gesendet}")
        k = self.v.team_mapping_laden(3)
        self.pruefe(k["version"] == 1 and k["herkunft"] == {"vorlage": "Licht EG",
                                                           "vorlage_version": soll["vorlagenversion"]} and
                    k["status"]["status"] == "entspricht_vorlage", f"Team 3 {k['version']} {k['herkunft']} {k['status']}")
        e = self.zw_ergebnis()
        self.pruefe(e["zeilen"] == [[3, "erfolgreich", "erfolgreich",
                                     f"Zugewiesen: Teamkopie Version 1, Vorlage Version {soll['vorlagenversion']}."]],
                    f"Ergebnis {e}")
        self.pruefe(e["gesamt"] == ["zw-gesamt zw-gesamt-ok", "Zuweisung abgeschlossen – Vorlage «Licht EG»: 1 erfolgreich."]
                    and e["erneut"] is None and "ok" in self.meldung()[0], f"Gesamt {e['gesamt']}")
        self.pruefe(self.js("document.querySelector('#teams tr[data-team=\"3\"] td.status').className") ==
                    "status status-entspricht_vorlage", "Teamliste nicht aktualisiert")
        self.aktion(self.knopf("btn-zw-fertig"))
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.vorlage") == "Licht EG" and
                    "3" in self.js("document.getElementById('ed-loesch-hinweis').textContent"), "Fertig / Löschsperre")
        # Einstieg «Team ohne Kopie»
        self.team_waehlen(9)
        self.aktion(self.knopf("btn-team-zuweisen"))
        self.setze("document.getElementById('zw-vorlage')", "Neu A")
        self.aktion(self.knopf("btn-zw-vorschau"))
        self.vorschau_pruefen("Neu A", [9])
        self.zw_isoliert({9}, "G31 Team-Einstieg", lambda: self.zw_senden())
        self.pruefe(self.v.team_mapping_laden(9)["herkunft"]["vorlage"] == "Neu A", "Team 9 nicht zugewiesen")
        self.aktion(self.knopf("btn-zw-fertig"))
        self.pruefe(self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                            "document.getElementById('hauptbereich').dataset.team]") == ["team", "9"], "Fertig → Team 9")
        return "Team 3 (Vorlage) und Team 9 (Team-Einstieg): Rückfrage mit Abbrechen vorausgewählt; gesendet genau " \
               "{team, erwartete_version 0, Vorlagenversion der Vorschau}; Kopie v1, Herkunft, Liste und Löschsperre aktuell"

    def g32b_zw_ohne_bestaetigung(self):
        self.zw_starten("Licht EG", [1, 7])
        self.zw_bestaetigen(1, "ersetzen")                     # «Unterschiede verwerfen» fehlt
        n = len(self.zw_gesendet)

        def senden():
            _, zusatz, _ = self.zw_senden()
            self.pruefe("Nicht gesendet (Bestätigung fehlt): Team 1." in zusatz, f"Zusatz {zusatz!r}")
        self.zw_isoliert({7}, "G32 ohne Bestätigung", senden)
        self.pruefe([z["team"] for z in self.zw_gesendet[n][1]] == [7], f"gesendet {self.zw_gesendet[n:]}")
        e = self.zw_ergebnis()
        self.pruefe([z[:2] for z in e["zeilen"]] == [[1, "nicht_gesendet"], [7, "erfolgreich"]], f"Ergebnis {e}")
        self.pruefe(e["gesamt"] == ["zw-gesamt zw-gesamt-hinweis",
                                    "Zuweisung nicht vollständig – Vorlage «Licht EG»: 1 erfolgreich · 1 nicht zugewiesen."]
                    and e["erneut"] is None, f"Gesamt {e}")
        return "Team 1 nur mit «Ersetzen» → nicht gesendet, Kopie unverändert; Team 7 zugewiesen; Gesamt nicht grün"

    def g33b_zw_gleich_senden(self):
        soll = self.zw_starten("Temp2", [5])
        vorher = self.v.team_mapping_laden(5)
        self.zw_bestaetigen(5, "ersetzen")
        n = len(self.zw_gesendet)
        self.zw_isoliert({5}, "G33 Inhalt gleich", lambda: self.zw_senden())
        self.pruefe(self.zw_gesendet[n] == ["Temp2", [{"team": 5, "erwartete_version": vorher["version"],
                                                        "erwartete_vorlagenversion": soll["vorlagenversion"],
                                                        "ersetzen": True, "unterschiede_verwerfen": False}]],
                    f"gesendet {self.zw_gesendet[n:]}")
        k = self.v.team_mapping_laden(5)
        self.pruefe(k["version"] == vorher["version"] + 1 and k["status"]["status"] == "entspricht_vorlage" and
                    self.zw_ergebnis()["zeilen"][0][1] == "erfolgreich", f"Team 5 {k['version']} {k['status']}")
        return f"Team 5: eine Bestätigung genügt; ersetzt v{vorher['version']} → v{k['version']}, entspricht Vorlage"

    def g34b_zw_unterschiede_senden(self):
        soll = self.zw_starten("Licht EG", [1])
        vorher = self.v.team_mapping_laden(1)
        self.zw_bestaetigen(1, "ersetzen")
        self.zw_bestaetigen(1, "unterschiede_verwerfen")
        n = len(self.zw_gesendet)
        self.zw_isoliert({1}, "G34 Unterschiede", lambda: self.zw_senden())
        self.pruefe(self.zw_gesendet[n][1] == [{"team": 1, "erwartete_version": vorher["version"],
                                                "erwartete_vorlagenversion": soll["vorlagenversion"],
                                                "ersetzen": True, "unterschiede_verwerfen": True}], "gesendet")
        k = self.v.team_mapping_laden(1)
        self.pruefe(k["zuordnungen"] == self.v.vorlage_laden("Licht EG")["zuordnungen"] and
                    k["status"]["status"] == "entspricht_vorlage" and
                    k["herkunft"]["vorlage_version"] == soll["vorlagenversion"], f"Team 1 {k['status']}")
        return f"Team 1: beide Bestätigungen; Kopie v{vorher['version']} (alt) durch Vorlage v{soll['vorlagenversion']} ersetzt"

    def g35b_zw_abbrechen_rueckfrage(self):
        self.zw_starten("Licht EG", [2])
        self.zw_bestaetigen(2, "ersetzen")
        self.zw_bestaetigen(2, "unterschiede_verwerfen")
        vorher = self.db_tabellen()
        n = len(self.zw_gesendet)
        self.zw_senden(ok=False)
        self.pruefe(len(self.zw_gesendet) == n and self.db_tabellen() == vorher, "trotz Abbrechen gesendet")
        self.pruefe(self.zw_schritt() == ["zuweisen", "vorschau"] and self.zw_bloecke()[0]["senden"] == "ja" and
                    "abgebrochen" in self.meldung()[1], "Vorschau nach Abbrechen verändert")
        self.aktion(self.knopf("btn-zw-zurueck"))
        self.aktion(self.knopf("btn-zw-abbrechen"))
        self.pruefe(len(self.zw_gesendet) == n and self.db_tabellen() == vorher, "Zurück/Abbrechen hat gesendet")
        return "Abschlussrückfrage abgebrochen: kein Aufruf, Datenbank gleich, Vorschau mit Häkchen bleibt; " \
               "Zurück und Abbrechen ohne Aufruf"

    def g36_zw_teilkonflikt(self):
        soll = self.zw_starten("Licht EG", [2, 4, 6])
        for t in (2, 4):
            self.zw_bestaetigen(t, "ersetzen")
            self.zw_bestaetigen(t, "unterschiede_verwerfen")
        k4 = self.v.team_mapping_laden(4)                     # Fremdänderung an Team 4 nach der Vorschau
        z = [dict(x) for x in k4["zuordnungen"]]
        z[0]["topic"] = "Fremd/G36"
        self.v.team_mapping_speichern(4, {"name": k4["name"], "zuordnungen": z}, k4["version"])
        fremd = self.v.team_mapping_laden(4)
        self.zw_isoliert({2, 4, 6}, "G36 drei Teams", lambda: self.zw_senden())
        e = self.zw_ergebnis()
        self.pruefe([z[:2] for z in e["zeilen"]] == [[2, "erfolgreich"], [4, "fehlgeschlagen"], [6, "erfolgreich"]],
                    f"Ergebnis {e}")
        self.pruefe("Team 4" in e["zeilen"][1][3], f"Fehlertext {e['zeilen'][1][3]!r}")
        self.pruefe(e["gesamt"] == ["zw-gesamt zw-gesamt-fehler",
                                    "Zuweisung nicht vollständig – Vorlage «Licht EG»: 2 erfolgreich · 1 fehlgeschlagen."]
                    and "fehler" in self.meldung()[0], f"Gesamt {e['gesamt']}")
        self.pruefe(self.v.team_mapping_laden(4) == fremd, "Fremdänderung an Team 4 überschrieben")
        for t in (2, 6):
            self.pruefe(self.v.team_mapping_laden(t)["herkunft"]["vorlage"] == "Licht EG", f"Team {t} nicht zugewiesen")
        # Neue Vorschau nur für Team 4: frische Daten, alle Bestätigungen erneut nötig
        self.pruefe(e["erneut"] == "Neue Vorschau für nicht erfolgreiche Teams (Team 4)", f"Knopf {e['erneut']!r}")
        stand_2_6 = {t: self.v.team_mapping_laden(t) for t in (2, 6)}
        self.aktion(self.knopf("btn-zw-erneut"))
        neu = self.vorschau_pruefen("Licht EG", [4])
        self.pruefe(neu["teams"][0]["erwartete_version"] == fremd["version"] and
                    self.zw_bloecke()[0]["senden"] == "nein", "neue Vorschau nicht aktuell oder mit Häkchen")
        self.zw_bestaetigen(4, "ersetzen")
        self.zw_bestaetigen(4, "unterschiede_verwerfen")
        self.zw_isoliert({4}, "G36 erneuter Versuch", lambda: self.zw_senden())
        self.pruefe(self.zw_ergebnis()["zeilen"][0][:2] == [4, "erfolgreich"], "erneuter Versuch")
        self.pruefe({t: self.v.team_mapping_laden(t) for t in (2, 6)} == stand_2_6, "erfolgreiche Teams erneut geändert")
        return f"Teams 2, 6 erfolgreich, Team 4 Konflikt (Fremdänderung v{fremd['version']} bleibt); Gesamt rot; " \
               "neue Vorschau nur für Team 4 mit aktueller Version, danach erfolgreich; Teams 2, 6 unberührt"

    def g37_zw_f3(self):
        soll = self.zw_starten("Temp2", [8])
        self.zw_bestaetigen(8, "ersetzen")
        self.zw_bestaetigen(8, "unterschiede_verwerfen")
        t2 = self.v.vorlage_laden("Temp2")                    # Vorlage nach der Vorschau geändert (F3)
        self.v.vorlage_speichern({"name": "Temp2", "zuordnungen": t2["zuordnungen"]}, "nach der Vorschau geändert",
                                 t2["version"])
        vorher8 = self.v.team_mapping_laden(8)
        self.zw_isoliert({8}, "G37 F3", lambda: self.zw_senden(), vorlagen=False)
        e = self.zw_ergebnis()
        self.pruefe(e["zeilen"][0][:2] == [8, "fehlgeschlagen"] and e["zeilen"][0][3].strip() != "" and
                    e["gesamt"][0] == "zw-gesamt zw-gesamt-fehler", f"Ergebnis {e}")
        self.pruefe(self.v.team_mapping_laden(8) == vorher8, "Team 8 trotz F3 verändert")
        self.aktion(self.knopf("btn-zw-erneut"))
        neu = self.vorschau_pruefen("Temp2", [8])
        self.pruefe(neu["vorlagenversion"] == soll["vorlagenversion"] + 1, f"Version {neu['vorlagenversion']}")
        self.aktion(self.knopf("btn-zw-abbrechen"))
        return f"Vorlage nach der Vorschau v{soll['vorlagenversion']} → v{neu['vorlagenversion']}: Team 8 abgelehnt, " \
               "nichts gespeichert; neue Vorschau zeigt die neue Version"

    def g38_zw_f0(self):
        self.v.vorlage_speichern({"name": "Weg2", "zuordnungen": [zuordnung(1, "Weg")]}, None, 0)
        self.aktion(self.knopf("btn-aktualisieren"))
        self.zw_starten("Weg2", [10])
        self.zw_bestaetigen(10, "ersetzen")
        self.zw_bestaetigen(10, "unterschiede_verwerfen")
        self.v.vorlage_loeschen("Weg2", 1)                     # nach der Vorschau gelöscht (F0)
        vorher10 = self.v.team_mapping_laden(10)
        self.zw_isoliert({10}, "G38 F0", lambda: self.zw_senden(), vorlagen=False)
        e = self.zw_ergebnis()
        self.pruefe(e["zeilen"][0][:2] == [10, "fehlgeschlagen"] and e["erneut"] is None and
                    e["gesamt"][0] == "zw-gesamt zw-gesamt-fehler", f"Ergebnis {e}")
        self.pruefe("existiert nicht mehr – keine neue Vorschau möglich" in
                    self.js("document.getElementById('hauptbereich').textContent"), "Hinweis F0 fehlt")
        self.pruefe("Weg2" not in self.js("[...document.querySelectorAll('.vorlage-knopf')].map(k => k.dataset.name)"),
                    "Liste nicht aktualisiert")
        self.pruefe(self.v.team_mapping_laden(10) == vorher10, "Kopie trotz gelöschter Vorlage verändert")
        self.aktion(self.knopf("btn-zw-fertig"))
        self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "keine_auswahl", "Fertig nach F0")
        return f"Vorlage nach der Vorschau gelöscht: Team 10 fehlgeschlagen ({e['zeilen'][0][3]!r}), keine Kopie " \
               "verändert, Listen aktualisiert, keine neue Vorschau"

    def g38a_zw_gemischt(self):
        soll = self.zw_starten("Licht EG", [1, 2, 3, 4, 8])
        for t in (1, 2, 3, 4):
            for b in next(x for x in soll["teams"] if x["team"] == t)["bestaetigungen"]:
                self.zw_bestaetigen(t, b)
        vorher = self.db_tabellen()
        vv = soll["vorlagenversion"]
        fehlertext = "<b>Fehler</b> für Team 2 – nichts gespeichert"
        varianten = [
            ({"ergebnisse": [{"team": 1, "ok": True, "version": 41, "vorlagenversion": vv},
                             {"team": 2, "ok": False, "fehler": fehlertext},
                             {"team": 3, "ok": False, "unerwartet": True,
                              "fehler": "Unerwarteter Fehler – Details im Log; für dieses Team nichts gespeichert."},
                             {"team": 99, "ok": True, "version": 1}]},          # Team 4 fehlt; Team 99 nicht gefragt
             [[1, "erfolgreich", f"Zugewiesen: Teamkopie Version 41, Vorlage Version {vv}."],
              [2, "fehlgeschlagen", fehlertext],
              [3, "unerwartet", "Unerwarteter Fehler – Details im Log; für dieses Team nichts gespeichert."],
              [4, "keine_antwort", None], [8, "nicht_gesendet", None]],
             "Zuweisung nicht vollständig – Vorlage «Licht EG»: 1 erfolgreich · 1 fehlgeschlagen · 1 unerwarteter "
             "Fehler · 1 keine verwertbare Antwort · 1 nicht zugewiesen.", "Teams 2, 3, 4"),
            ({"ergebnisse": "kaputt"}, [[1, "keine_antwort", None], [2, "keine_antwort", None],
                                        [3, "keine_antwort", None], [4, "keine_antwort", None],
                                        [8, "nicht_gesendet", None]],
             "Zuweisung nicht vollständig – Vorlage «Licht EG»: 4 keine verwertbare Antwort · 1 nicht zugewiesen.",
             "Teams 1, 2, 3, 4"),
            ({"ergebnisse": [{"team": 1, "ok": True, "version": 7, "vorlagenversion": vv + 1},
                             {"team": 2, "ok": "true", "version": 3}, {"team": 3, "ok": False, "fehler": ""},
                             {"team": 4, "ok": True, "version": 2}, {"team": 4, "ok": True, "version": 2}]},
             [[1, "erfolgreich", f"Zugewiesen: Teamkopie Version 7, Vorlage Version {vv + 1}. Achtung: abweichend "
                                 f"von der Vorschau (Version {vv})."],
              [2, "keine_antwort", None], [3, "keine_antwort", None], [4, "keine_antwort", None],
              [8, "nicht_gesendet", None]],
             "Zuweisung nicht vollständig – Vorlage «Licht EG»: 1 erfolgreich · 3 keine verwertbare Antwort · "
             "1 nicht zugewiesen.", "Teams 2, 3, 4"),
        ]
        geprueft = 0
        try:
            for daten, zeilen, gesamt, erneut in varianten:
                self.api.vorlage_zuweisen = lambda *a, d=daten: {"ok": True, "daten": d, "fehler": None}
                self.zw_senden()
                e = self.zw_ergebnis()
                ist = [[z[0], z[1], z[3]] if soll_z[2] is not None else [z[0], z[1], None]
                       for z, soll_z in zip(e["zeilen"], zeilen)]
                self.pruefe(ist == zeilen and len(e["zeilen"]) == len(zeilen), f"Zeilen {e['zeilen']}")
                self.pruefe(e["gesamt"] == ["zw-gesamt zw-gesamt-fehler", gesamt], f"Gesamt {e['gesamt']}")
                self.pruefe(e["erneut"] == f"Neue Vorschau für nicht erfolgreiche Teams ({erneut})", f"{e['erneut']!r}")
                self.pruefe(self.js("document.querySelectorAll('#zw-ergebnisse b').length") == 0, "HTML aus Fehlertext")
                geprueft += 1
                self.aktion(self.knopf("btn-zw-fertig"))            # zurück und neue Vorschau mit Häkchen
                self.zw_starten("Licht EG", [1, 2, 3, 4, 8])
                for t in (1, 2, 3, 4):
                    for b in next(x for x in soll["teams"] if x["team"] == t)["bestaetigungen"]:
                        self.zw_bestaetigen(t, b)
        finally:
            self.api.__dict__.pop("vorlage_zuweisen", None)
            self.zw_aufzeichnen()                                  # Aufzeichnung für die folgenden Fälle
        self.aktion(self.knopf("btn-zw-abbrechen"))
        self.pruefe(self.db_tabellen() == vorher, "Datenbank verändert (simulierte Antworten)")
        return f"{geprueft} simulierte Antworten (gemischt, kaputt, abweichend/doppelt/ungültig): jede Zeile richtig, " \
               "Gesamt nie grün, erneuter Versuch nur für nicht erfolgreiche Teams, Fehlertext als Text"

    def g38b_zw_abgelehnt(self):
        self.zw_starten("Licht EG", [7])
        self.zw_bestaetigen(7, "ersetzen")
        self.zw_bestaetigen(7, "unterschiede_verwerfen") if self.js(
            "!!document.querySelector('.zw-team[data-team=\"7\"] [data-bestaetigung=\"unterschiede_verwerfen\"]')") else None
        vorher = self.db_tabellen()
        try:
            self.api.vorlage_zuweisen = lambda *a: {"ok": False, "daten": {"art": "eingabe"},
                                                    "fehler": "Ziel ungültig: Feld «team» fehlt."}
            self.zw_senden()
        finally:
            self.api.__dict__.pop("vorlage_zuweisen", None)
            self.zw_aufzeichnen()
        m = self.meldung()
        self.pruefe("fehler" in m[0] and m[1] == "Ziel ungültig: Feld «team» fehlt.", f"Meldung {m}")
        self.pruefe(self.zw_schritt() == ["zuweisen", "vorschau"] and
                    self.js("document.getElementById('zw-ergebnisse')") is None and
                    self.zw_bloecke()[0]["senden"] == "ja", "Ergebnisansicht oder Häkchen verloren")
        self.pruefe(self.db_tabellen() == vorher, "Datenbank verändert")
        self.aktion(self.knopf("btn-zw-abbrechen"))
        return "Aufruf als Ganzes abgelehnt (ok:false): Meldung aus Python, keine Ergebnis- oder Erfolgsanzeige, " \
               "Vorschau mit Häkchen bleibt, nichts gespeichert"

    def g38c_zw_doppelklick(self):
        soll = self.zw_starten("Licht EG", [6])
        for b in soll["teams"][0]["bestaetigungen"]:
            self.zw_bestaetigen(6, b)
        version = self.v.team_mapping_laden(6)["version"]
        original = self.api.vorlage_zuweisen
        aufrufe = []

        def gezaehlt(*a):
            aufrufe.append(1)
            time.sleep(0.6)
            return original(*a)
        self.api.vorlage_zuweisen = gezaehlt
        try:
            self.js("for (let i = 0; i < 10; i++) document.getElementById('btn-zw-zuweisen').click()")
            self.warte("document.getElementById('dialog').open", text="Abschlussrückfrage")
            self.js("for (let i = 0; i < 10; i++) document.getElementById('btn-zw-zuweisen').click()")
            self.js("document.getElementById('dialog-ok').click()")
            self.js("for (let i = 0; i < 10; i++) { const b = document.getElementById('btn-zw-zuweisen'); "
                    "if (b) b.click(); }")
            self.ruhig()
        finally:
            self.api.__dict__.pop("vorlage_zuweisen", None)
            self.zw_aufzeichnen()
        self.pruefe(len(aufrufe) == 1, f"{len(aufrufe)} Aufrufe")
        self.pruefe(self.v.team_mapping_laden(6)["version"] == version + 1, "nicht genau einmal zugewiesen")
        return "30 Klicks vor, während und nach der Rückfrage → genau 1 Aufruf von vorlage_zuweisen, Version +1"

    def g38f_zw_isolation(self):
        jetzt, _ = self.team_schnappschuss()
        for t in (8, 10):                                          # nur fehlgeschlagene/abgelehnte Ziele
            self.pruefe(jetzt[t] == self.zw_start_teams[t], f"Team {t} trotz Fehlschlag verändert")
        for name, stand in self.zw_start_vorlagen.items():
            self.pruefe(self.vorlage_inhalt(name) == stand, f"Vorlage «{name}» verändert")
        anzahl = len(self.zw_isolationen)
        self.pruefe(anzahl == 9, f"{anzahl} statt 9 Isolationsprüfungen (G31 ×2, G32, G33, G34, G36 ×2, G37, G38)")
        self.schreibschutz_beenden()                               # Aufzeichnung entfernen
        return f"{anzahl} Zuweisungen je mit Schnappschuss: nicht ausgewählte Teams zeilengleich; Teams 8, 10 " \
               "(abgelehnt) unverändert; Vorlagen Licht EG, Neu A und HTML-Vorlage unverändert"

    # ------------------------------------------------------------------ G45–G45d (5d-1: Export)

    def export_dialog(self, rueckgabe, verzoegerung=0.0):
        """Ersetzt den nativen Dialog nur im Testprozess (Testanschluss _dateidialog der API, api.py unverändert)."""
        self.export_aufrufe = []

        def dialog(art, dateiname):
            self.export_aufrufe.append((art, dateiname))
            if verzoegerung:
                time.sleep(verzoegerung)
            return rueckgabe
        self.api._dateidialog = dialog

    def export_dialog_entfernen(self):
        self.api._dateidialog = None

    def export_knopf(self):
        return self.js("[!!document.getElementById('btn-export'), document.getElementById('btn-export') ? "
                       "document.getElementById('btn-export').disabled : null, document.getElementById('btn-export') ? "
                       "document.getElementById('btn-export').dataset.gesperrt : null, "
                       "document.getElementById('ed-export-hinweis') ? document.getElementById('ed-export-hinweis').hidden "
                       ": null, document.getElementById('ed-export-hinweis') ? "
                       "document.getElementById('ed-export-hinweis').textContent : null]")

    @staticmethod
    def ohne_zeitstempel(daten):
        return {k: v for k, v in daten.items() if k != "exportiert"}

    def export_pruefen(self, ziel, soll_daten, soll_name, ordner):
        self.pruefe(self.export_aufrufe == [("speichern", soll_name)], f"Dialog {self.export_aufrufe}")
        inhalt = json.loads(Path(ziel).read_text(encoding="utf-8"))
        self.pruefe(self.ohne_zeitstempel(inhalt) == self.ohne_zeitstempel(soll_daten), f"Inhalt {inhalt}")
        self.pruefe(inhalt["format"] == "transferarbeit-ga-mapping" and inhalt["format_version"] == 1 and
                    isinstance(inhalt["exportiert"], str), "Formatkopf")
        m = self.meldung()
        self.pruefe(ordner not in json.dumps(m, ensure_ascii=False) and str(Path(ordner)) not in m[1],
                    f"Pfad in der Meldung {m}")
        return inhalt, m

    def g45_export(self):
        vorher = self.db_tabellen()
        info = []
        with tempfile.TemporaryDirectory(prefix="ap6_export_") as ordner:
            try:
                for vorlage in ("Licht EG", XSS_NAME):                           # Vorlagen
                    ziel = Path(ordner) / f"vorlage_{len(info)}.json"
                    self.waehlen(vorlage)
                    self.pruefe(self.export_knopf()[:4] == [True, False, "nein", True], f"Knopf {self.export_knopf()}")
                    soll, name = self.v.export_daten_vorlage(vorlage)
                    self.export_dialog(str(ziel))
                    self.aktion(self.knopf("btn-export"))
                    inhalt, m = self.export_pruefen(ziel, soll, name, ordner)
                    self.pruefe(inhalt["art"] == "vorlage" and inhalt["herkunft"] == {
                        "version": soll["herkunft"]["version"], "vorlage": None, "vorlage_version": None}, "Herkunft")
                    self.pruefe("ok" in m[0] and m[1] == f"Vorlage «{vorlage}», Version {soll['herkunft']['version']}, "
                                                        f"exportiert als «{ziel.name}».", f"Meldung {m}")
                    info.append(name)
                for team in (2, 8):                                              # mit und ohne Vorlagenbezug
                    ziel = Path(ordner) / f"team_{team}.json"
                    self.team_waehlen(team)
                    soll, name = self.v.export_daten_team(team)
                    k = self.v.team_mapping_laden(team)
                    self.export_dialog(str(ziel))
                    self.aktion(self.knopf("btn-export"))
                    inhalt, m = self.export_pruefen(ziel, soll, name, ordner)
                    h = k["herkunft"]
                    self.pruefe(inhalt["art"] == "team" and inhalt["team"] == team and inhalt["herkunft"] == {
                        "version": k["version"], "vorlage": h["vorlage"] if h else None,
                        "vorlage_version": h["vorlage_version"] if h else None}, f"Team {team}: {inhalt['herkunft']}")
                    self.pruefe("ok" in m[0] and m[1] == f"Teamkopie von Team {team} («{k['name']}»), Version "
                                                        f"{k['version']}, exportiert als «{ziel.name}».", f"Meldung {m}")
                    info.append(name)
                self.pruefe(self.js("document.querySelectorAll('img, b, i, u, script:not([src])').length") == 0 and
                            self.js("window.__xss === undefined"), "HTML aus Vorlagennamen erzeugt")
            finally:
                self.export_dialog_entfernen()
        self.pruefe(self.db_tabellen() == vorher, "Datenbank durch Export verändert")
        return "Vorlagen und Teamkopien (mit/ohne Vorlagenbezug): Vorschlag J7, Inhalt = export_daten_*, herkunft, " \
               "Format 1; Meldung nur mit Dateinamen; Datenbank unverändert – " + ", ".join(info)

    def g45a_export_abbruch(self):
        with tempfile.TemporaryDirectory(prefix="ap6_export_") as ordner:
            try:
                self.waehlen("Licht EG")
                self.export_dialog(None)                                         # Abbruch im Dialog
                self.aktion(self.knopf("btn-export"))
                m = self.meldung()
                self.pruefe(len(self.export_aufrufe) == 1 and "hinweis" in m[0] and
                            m[1] == "Export abgebrochen – es wurde keine Datei geschrieben.", f"Meldung {m}")
                self.team_waehlen(2)
                self.aktion(self.knopf("btn-export"))
                self.pruefe("abgebrochen" in self.meldung()[1], "Abbruch Team")
                self.pruefe(list(Path(ordner).iterdir()) == [], "Datei trotz Abbruch geschrieben")
            finally:
                self.export_dialog_entfernen()
        return "Abbruch im Dialog (Vorlage und Team): Hinweis, keine Datei"

    def g45b_export_schreibfehler(self):
        with tempfile.TemporaryDirectory(prefix="ap6_export_") as ordner:
            ziel = Path(ordner) / "schreibgeschuetzt.json"
            ziel.write_text("alt", encoding="utf-8")
            os.chmod(ziel, 0o444)
            try:
                self.waehlen("Licht EG")
                self.export_dialog(str(ziel))
                self.aktion(self.knopf("btn-export"))
                m = self.meldung()
            finally:
                self.export_dialog_entfernen()
                os.chmod(ziel, 0o666)
            self.pruefe("fehler" in m[0] and "schreibgeschuetzt.json" in m[1], f"Meldung {m}")
            # Pfad in jeder Schreibweise ausschliessen (auch mit verdoppelten Backslashes aus Python-Fehlertexten)
            ordnername = Path(ordner).name
            self.pruefe(ordnername not in m[1] and not re.search(r"[A-Za-z]:\\|\\Users|\\\\", m[1]),
                        f"Pfad in der Meldung: {m[1]!r}")
            self.pruefe(ziel.read_text(encoding="utf-8") == "alt", "bestehende Zieldatei verändert")
            self.pruefe(sorted(p.name for p in Path(ordner).iterdir()) == ["schreibgeschuetzt.json"],
                        "temporäre Datei zurückgeblieben")
        return f"schreibgeschützte Zieldatei: Fehlermeldung nur mit Dateinamen ({m[1][:60]}…), Datei unverändert"

    def g45c_export_gesperrt(self):
        info = []
        with tempfile.TemporaryDirectory(prefix="ap6_export_") as ordner:
            ziel = Path(ordner) / "export.json"
            try:
                self.export_dialog(str(ziel))
                # Vorlage: ändern → gesperrt; Speichern → frei
                self.waehlen("Neu A")
                self.setze("document.getElementById('ed-beschreibung')", "Export-Sperre")
                k = self.export_knopf()
                self.pruefe(k == [True, True, "ja", False, "Export gesperrt: Bitte zuerst speichern oder Änderungen "
                                  "verwerfen."], f"nicht gesperrt: {k}")
                self.js("document.getElementById('btn-export').click()")
                self.js("exportAktion()")                                         # Umgehung der Schaltfläche
                self.ruhig()
                self.pruefe(self.export_aufrufe == [] and not ziel.exists(), "trotz ungespeicherter Änderungen exportiert")
                self.pruefe("Bitte zuerst speichern" in self.meldung()[1], "Hinweis bei direktem Aufruf fehlt")
                self.aktion(self.knopf("btn-speichern"))
                self.pruefe(self.export_knopf()[:4] == [True, False, "nein", True], "nach Speichern gesperrt")
                self.aktion(self.knopf("btn-export"))
                self.pruefe(len(self.export_aufrufe) == 1 and
                            json.loads(ziel.read_text(encoding="utf-8"))["name"] == "Neu A", "Export nach Speichern")
                info.append("Vorlage: Speichern")
                # Vorlage: ändern → gesperrt; Verwerfen → frei
                self.setze("document.getElementById('ed-beschreibung')", "wieder geändert")
                self.pruefe(self.export_knopf()[1] is True, "nicht gesperrt")
                self.verwerfen()
                self.pruefe(self.export_knopf()[:4] == [True, False, "nein", True], "nach Verwerfen gesperrt")
                info.append("Verwerfen")
                # Teamkopie: ändern → gesperrt; Verwerfen → frei
                self.team_waehlen(2)
                self.zeile_fuellen(0, gruppenadresse="7/7/7")
                self.pruefe(self.export_knopf()[1:4] == [True, "ja", False], "Team nicht gesperrt")
                self.verwerfen()
                self.pruefe(self.export_knopf()[1:4] == [False, "nein", True], "Team nach Verwerfen gesperrt")
                info.append("Team: Verwerfen")
            finally:
                self.export_dialog_entfernen()
        return "Export gesperrt mit Hinweis «Bitte zuerst speichern oder Änderungen verwerfen.» (auch bei direktem " \
               "Aufruf kein Dialog); wieder frei nach " + ", ".join(info)

    def g45d_export_doppelklick(self):
        with tempfile.TemporaryDirectory(prefix="ap6_export_") as ordner:
            ziel = Path(ordner) / "doppelt.json"
            original = self.api.export_vorlage
            api_aufrufe = []

            def gezaehlt(*a):
                api_aufrufe.append(1)
                return original(*a)
            try:
                self.waehlen("Licht EG")
                self.export_dialog(str(ziel), verzoegerung=0.6)
                self.api.export_vorlage = gezaehlt
                self.js("for (let i = 0; i < 10; i++) document.getElementById('btn-export').click()")
                self.ruhig()
                self.js("for (let i = 0; i < 10; i++) document.getElementById('btn-export').click()")   # danach erneut
                self.ruhig()
            finally:
                self.api.__dict__.pop("export_vorlage", None)
                self.export_dialog_entfernen()
            self.pruefe(len(api_aufrufe) == 2 and len(self.export_aufrufe) == 2,
                        f"{len(api_aufrufe)} API-Aufrufe, {len(self.export_aufrufe)} Dialoge (erwartet je 2 für 2 Serien)")
            self.pruefe([p.name for p in Path(ordner).iterdir()] == ["doppelt.json"], "Dateien")
        return "2 Serien à 10 Klicks → je genau 1 Dialog und 1 Aufruf von export_vorlage"

    # ------------------------------------------------------------------ 5d-2, Unteretappe 1: Import-Einstieg und Vorschau

    def im_datei(self, name, inhalt):
        """Testdatei im temporären Import-Ordner (Dict → JSON, str → Text, bytes → Bytes)."""
        pfad = Path(self.im_ordner) / name
        if isinstance(inhalt, dict):
            pfad.write_text(json.dumps(inhalt, ensure_ascii=False), encoding="utf-8")
        elif isinstance(inhalt, bytes):
            pfad.write_bytes(inhalt)
        else:
            pfad.write_text(inhalt, encoding="utf-8")
        return str(pfad)

    def teamtitel(self, team):
        name = next(t["teamname"] for t in self.v.teams_uebersicht() if t["team"] == team)
        return f"Team {team}" if not name or name == f"Team {team}" else f"Team {team} – {name}"

    def im_starten(self, team, datei, editor=True):
        """Team wählen, Dialog-Ersatz setzen, «Importieren …» klicken."""
        self.team_waehlen(team)
        self.export_dialog(datei)
        self.aktion(self.knopf("btn-import"))

    def im_vorschau_pruefen(self, team, datei):
        """Import-Vorschau in der GUI vollständig gegen MappingVerwaltung.import_lesen (nur lesend) prüfen."""
        soll = self.v.import_lesen(datei, "team", team)
        self.pruefe(self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                            "document.getElementById('hauptbereich').dataset.team]") == ["import", str(team)],
                    "keine Import-Vorschau")
        self.pruefe(self.export_aufrufe == [("oeffnen", None)], f"Dialog {self.export_aufrufe}")
        a = self.angaben()
        h = soll["herkunft"]
        herkunft = "keine Angabe" if not h else f"exportiert als Version {h['version']}, " + (
            f"Vorlage «{h['vorlage']}», Version {h['vorlage_version']}" if h["vorlage"] else "ohne Vorlage")
        b = soll["bestehend"]
        erwartet = {"Ziel": self.teamtitel(team), "Datei": Path(datei).name, "Mapping": soll["name"],
                    "Zuordnungen": f"{soll['anzahl']} Zuordnung" + ("" if soll["anzahl"] == 1 else "en"),
                    "Team in der Datei": f"Team {soll['team_datei']}" + (" – anderes Team als das Ziel"
                                                                        if soll["anderes_team"] else ""),
                    "Herkunft der Datei": herkunft,
                    "Teamkopie": f"Bestehende Teamkopie Version {b['version']} wird ersetzt" if b else "Neue Teamkopie"}
        if b:
            s = b["status"]
            erwartet["Bisheriger Status"] = STATUS_SYMBOL[s["status"]] + s["text"]
            erwartet["Bisherige Herkunft"] = (f"Vorlage «{b['herkunft']['vorlage']}», Version "
                                              f"{b['herkunft']['vorlage_version']}" if b["herkunft"] else "ohne Vorlage")
        self.pruefe(a == erwartet, f"Angaben {a} statt {erwartet}")
        self.pruefe(self.js("document.querySelector('#hauptbereich .team-titel').textContent") ==
                    "Import in " + self.teamtitel(team), "Titel/Zielteam")
        # Hinweis L6 und verlorener Vorlagenbezug
        l6 = self.js("document.getElementById('im-ohne-vorlage').textContent")
        self.pruefe("keinen Vorlagenbezug mehr" in l6, f"Hinweis L6 {l6!r}")
        verlust = self.js("document.getElementById('im-bezug-verloren') ? "
                          "document.getElementById('im-bezug-verloren').textContent : null")
        soll_verlust = (f"Bisher: Vorlage «{b['herkunft']['vorlage']}», Version {b['herkunft']['vorlage_version']} – "
                        "dieser Bezug geht verloren.") if b and b["herkunft"] else None
        self.pruefe(verlust == soll_verlust, f"Bezug {verlust!r} statt {soll_verlust!r}")
        # Vergleich «Bisher» ↔ «Import»
        u = soll["unterschiede"]
        text = self.js("document.getElementById('im-vergleich').textContent")
        if not b:
            self.pruefe(f"Neue Teamkopie – Team {team} hat noch keine Kopie" in text, f"Vergleich {text!r}")
        elif u["inhalt_gleich"]:
            self.pruefe("Inhalt gleich wie die bisherige Teamkopie." in text, f"Vergleich {text!r}")
        else:
            zeilen, _ = self.diff_soll(u)
            zusammenfassung = (f"{u['gleich']} gleich · {len(u['geaendert'])} geändert · {len(u['nur_bisher'])} nur "
                               f"bisher · {len(u['nur_neu'])} nur im Import" +
                               (" · Reihenfolge geändert" if u["reihenfolge_geaendert"] else ""))
            ist = self.tabelle("#im-vergleich .vergleich-tabelle tbody tr")
            kopf = self.js("[...document.querySelectorAll('#im-vergleich .vergleich-tabelle th')].map(t => t.textContent)")
            self.pruefe(ist == zeilen and kopf == ["", "Bezeichnung", "Feld", "Bisher", "Import"] and
                        self.js("document.querySelector('#im-vergleich .vergleich-zusammenfassung').textContent")
                        == zusammenfassung, f"Unterschiede {ist} {kopf}")
        # Bestätigungen genau nach Python; «Importieren» gesperrt; Hinweis «angezeigter Inhalt»
        haekchen = self.js("[...document.querySelectorAll('#im-bestaetigungen [data-bestaetigung]')]"
                           ".map(c => c.dataset.bestaetigung)")
        self.pruefe(haekchen == soll["bestaetigungen"], f"Bestätigungen {haekchen} statt {soll['bestaetigungen']}")
        if soll["anderes_team"]:
            self.pruefe(f"Datei von Team {soll['team_datei']} in Team {team} übernehmen" in
                        self.js("document.getElementById('im-bestaetigungen').textContent"), "Text anderes Team")
        self.pruefe(self.js("[document.getElementById('btn-im-importieren').disabled, "
                            "document.getElementById('btn-im-importieren').dataset.gesperrt]") == [True, "ja"],
                    "«Importieren» nicht gesperrt")
        self.pruefe("Übernommen wird der angezeigte Inhalt" in self.js("document.getElementById('hauptbereich').textContent"),
                    "Hinweis «angezeigter Inhalt» fehlt")
        return soll

    def gi1_import_bestehend(self):
        self.im_tmp = tempfile.TemporaryDirectory(prefix="ap6_import_")
        self.im_ordner = self.im_tmp.name
        # Testdaten (Backend, vor dem Schnappschuss): Team 5 ohne Kopie; Dateien aus Exporten
        k5 = self.v.team_mapping_laden(5)
        self.v.team_mapping_loeschen(5, k5["version"])
        self.im_team2 = self.im_datei("team02_export.json", self.v.export_daten_team(2)[0])
        self.im_team3 = self.im_datei("team03_export.json", self.v.export_daten_team(3)[0])
        self.im_team8 = self.im_datei("team08_export.json", self.v.export_daten_team(8)[0])   # anderer Inhalt
        self.aktion(self.knopf("btn-aktualisieren"))
        self.im_vorher = self.db_tabellen()
        self.schreibschutz_setzen()                        # bis GI9: jeder schreibende API-Aufruf wird erfasst
        try:
            self.im_starten(3, self.im_team3)                # eigene Datei: Inhalt gleich → nur «ersetzen»
            soll = self.im_vorschau_pruefen(3, self.im_team3)
            self.pruefe(soll["bestaetigungen"] == ["ersetzen"], f"Testdaten {soll['bestaetigungen']}")
            self.im_starten(3, self.im_team2)                # Datei aus Team 2 (gleicher Inhalt): anderes Team
            soll = self.im_vorschau_pruefen(3, self.im_team2)
            self.pruefe("anderes_team" in soll["bestaetigungen"], f"Testdaten {soll['bestaetigungen']}")
            self.im_starten(3, self.im_team8)                # Datei aus Team 8: anderes Team, Unterschiede, Bezug
            soll = self.im_vorschau_pruefen(3, self.im_team8)
            self.pruefe(soll["bestaetigungen"] == ["anderes_team", "ersetzen", "unterschiede_verwerfen"] and
                        soll["bestehend"]["herkunft"], f"Testdaten {soll['bestaetigungen']}")
        finally:
            self.export_dialog_entfernen()
        return "Team 3 (Kopie mit Vorlagenbezug): eigene Datei → nur «ersetzen», Inhalt gleich; Datei aus Team 2 → " \
               "anderes Team; Datei aus Team 8 → anderes Team, ersetzen, Unterschiede «Bisher ↔ Import» zeichengleich, " \
               "verlorener Bezug genannt; «Importieren» gesperrt"

    def gi2_import_ohne_kopie(self):
        try:
            self.team_waehlen(5)
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "team_leer", "Team 5 hat Kopie")
            self.im_starten(5, self.im_team2)
            soll = self.im_vorschau_pruefen(5, self.im_team2)
            self.pruefe(soll["bestehend"] is None and soll["bestaetigungen"] == ["anderes_team"], f"Testdaten {soll}")
            self.aktion(self.knopf("btn-im-abbrechen"))      # zurück zur Ansicht ohne Kopie
            self.pruefe(self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                                "document.getElementById('hauptbereich').dataset.team]") == ["team_leer", "5"],
                        "Abbrechen der Vorschau")
        finally:
            self.export_dialog_entfernen()
        return "Team 5 ohne Kopie: Einstieg in der leeren Ansicht, Vorschau «Neue Teamkopie», nur «anderes Team»; " \
               "Abbrechen zurück zu Team 5"

    def gi3_import_abbruch(self):
        try:
            for team in (3, 5):                              # Editor und Ansicht ohne Kopie
                self.im_starten(team, None)
                zustand = "team" if team == 3 else "team_leer"
                m = self.meldung()
                self.pruefe(self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                                    "document.getElementById('hauptbereich').dataset.team]") == [zustand, str(team)] and
                            "hinweis" in m[0] and m[1].startswith("Import abgebrochen – es wurde nichts geändert."),
                            f"Team {team}: {m}")
                self.pruefe(self.export_aufrufe == [("oeffnen", None)], "Dialog")
        finally:
            self.export_dialog_entfernen()
        return "Dialog abgebrochen (Team 3 und Team 5): Hinweis, Ansicht unverändert, keine Vorschau"

    def gi4_import_fehler(self):
        vorlage_datei = self.im_datei("vorlage_licht.json", self.v.export_daten_vorlage("Licht EG")[0])
        v2 = dict(self.v.export_daten_team(2)[0], format_version=2)
        # (Datei, erwarteter Text, Dateiname in der Meldung?) – Dateifehler nennen die Datei, Inhaltsfehler nicht
        faelle = [(self.im_datei("kaputt.json", "{ kein json"), "kein gültiges JSON", True),
                  (self.im_datei("latin.json", '{"name": "Gr\xfcn"}'.encode("latin-1")), "nicht in UTF-8", True),
                  (self.im_datei("version2.json", v2), "Formatversion «2» wird nicht unterstützt", False),
                  (vorlage_datei, "enthält eine Vorlage", False),
                  (self.im_datei("zu_gross.json", b" " * (1024 * 1024 + 1)), "zu gross", True)]
        ordner_statt_datei = Path(self.im_ordner) / "ordner.json"
        ordner_statt_datei.mkdir()
        faelle.append((str(ordner_statt_datei), "konnte nicht gelesen werden", True))
        try:
            for datei, erwartet, mit_name in faelle:
                self.im_starten(3, datei)
                m = self.meldung()
                texte = [m[1]] + list(m[2])
                self.pruefe("fehler" in m[0] and any(erwartet in t for t in texte) and
                            (Path(datei).name in m[1] or not mit_name), f"{Path(datei).name}: {m}")
                for t in texte:
                    self.pruefe(self.im_ordner not in t and Path(self.im_ordner).name not in t and
                                not re.search(r"[A-Za-z]:[\\/]|\\|\.tmp\b", t), f"Pfad in der Meldung: {t!r}")
                self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "team", "Vorschau trotz Fehler")
        finally:
            self.export_dialog_entfernen()
        return f"{len(faelle)} fehlerhafte Dateien (JSON, UTF-8, Formatversion 2, Vorlage-Datei, > 1 MB, Ordner): " \
               "verständliche Meldung (Dateifehler mit Dateiname), ohne Pfad, keine Vorschau"

    def gi5_import_html(self):
        xss = self.im_datei("html_werte.json", self.v.export_daten_team(10)[0])    # Name, Bezeichnung, Topic HTML-artig
        titel = self.js("document.title")
        try:
            self.im_starten(4, xss)
            self.im_vorschau_pruefen(4, xss)
            time.sleep(0.5)
            self.pruefe(self.js("window.__xss === undefined") and self.js("document.title") == titel, "Skript ausgeführt")
            elemente = self.js("document.querySelectorAll('img, b, i, u, script:not([src])').length")
            self.pruefe(elemente == 0, f"{elemente} Elemente aus Daten erzeugt")
            self.pruefe(self.angaben()["Mapping"] == XSS_NAME, "Name nicht als Text")
        finally:
            self.export_dialog_entfernen()
        return "HTML-artiger Mapping-Name, Bezeichnungen und Topics in Angaben und Unterschieden nur als Text, 0 Elemente"

    def gi6_import_ungespeichert(self):
        try:
            self.team_waehlen(3)
            gespeichert = self.v.team_mapping_laden(3)
            self.zeile_fuellen(0, gruppenadresse="6/6/6")
            self.export_dialog(self.im_team2)
            self.aktion(self.knopf("btn-import"))
            self.pruefe(self.dialog_offen(), "keine Rückfrage")
            ok_text = self.js("document.getElementById('dialog-ok').textContent")
            vorauswahl = self.js("document.activeElement && document.activeElement.id")
            text = self.dialog_antwort(False)                    # Abbrechen
            self.pruefe(text == "Ungespeicherte Änderungen verwerfen?" and
                        ok_text == "Änderungen verwerfen und Import fortsetzen" and vorauswahl == "dialog-abbrechen",
                        f"Rückfrage {text!r} / {ok_text!r} / {vorauswahl}")
            self.pruefe(self.export_aufrufe == [] and self.team_editor_inhalt()[0]["gruppenadresse"] == "6/6/6" and
                        self.js("document.body.dataset.geaendert") == "ja", "Abbrechen: Dialog geöffnet oder Änderung verloren")
            self.pruefe("Änderungen bleiben erhalten" in self.meldung()[1], "Meldung nach Abbrechen")
            self.aktion(self.knopf("btn-import"))
            self.dialog_antwort(True)                            # ausdrücklich verwerfen
            self.pruefe(self.export_aufrufe == [("oeffnen", None)], "nach Bestätigen kein Dialog")
            self.im_vorschau_pruefen(3, self.im_team2)
            self.pruefe(self.v.team_mapping_laden(3) == gespeichert, "verworfene Änderung gespeichert")
            # Mit verworfenen Änderungen und abgebrochenem Dialog: gespeicherter Stand im Editor
            self.team_waehlen(3)
            self.zeile_fuellen(0, gruppenadresse="6/6/7")
            self.export_dialog(None)
            self.aktion(self.knopf("btn-import"))
            self.dialog_antwort(True)
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "team" and
                        self.team_editor_inhalt()[0]["gruppenadresse"] == gespeichert["zuordnungen"][0]["gruppenadresse"],
                        "nach Verwerfen nicht der gespeicherte Stand")
        finally:
            self.export_dialog_entfernen()
        return "Rückfrage «Änderungen verwerfen und Import fortsetzen» (Abbrechen vorausgewählt): Abbrechen behält " \
               "die Änderung und öffnet keinen Dialog; Bestätigen verwirft (gespeicherter Stand) und öffnet den Dialog"

    def gi7_import_mehrfach(self):
        try:
            self.team_waehlen(3)
            self.export_dialog(self.im_team2, verzoegerung=0.6)
            self.js("for (let i = 0; i < 10; i++) document.getElementById('btn-import').click()")
            self.ruhig()
            self.pruefe(len(self.export_aufrufe) == 1, f"{len(self.export_aufrufe)} Dialoge")
            self.js("document.getElementById('btn-im-importieren').click()")      # gesperrt: keine Wirkung
            self.ruhig()
        finally:
            self.export_dialog_entfernen()
        return "10 Klicks → genau 1 Dialog; gesperrtes «Importieren» ohne Wirkung"

    def gi8_import_isolation(self):
        try:
            aufrufe = self.schreibschutz_beenden()
            self.pruefe(aufrufe == [], f"schreibende Aufrufe: {aufrufe}")
            self.pruefe(self.db_tabellen() == self.im_vorher, "Datenbank durch Vorschau/Abbruch verändert")
        finally:
            self.im_tmp.cleanup()
        return "Einstieg, Vorschau, Abbrüche und Fehler: 0 schreibende API-Aufrufe (auch kein import_uebernehmen); " \
               "alle Teams und Vorlagen zeilengleich"

    # ------------------------------------------------------------------ 5d-2, Unteretappe 2: Importübernahme

    def gu_aufzeichnen(self):
        """Echte Übernahme, aber jeder Aufruf von import_uebernehmen wird mit allen Argumenten aufgezeichnet."""
        self.gu_aufrufe = []
        self.gu_antworten = []
        original = self.api.import_uebernehmen

        def aufzeichnen(*a):
            self.gu_aufrufe.append(json.loads(json.dumps(a)))
            antwort = original(*a)
            self.gu_antworten.append(antwort)
            return antwort
        self.api.import_uebernehmen = aufzeichnen

    def gu_ersetzen_entfernen(self):
        self.api.__dict__.pop("import_uebernehmen", None)

    def gu_haken(self, bestaetigung, wert=True):
        self.js(f"(() => {{ const c = document.querySelector('#im-bestaetigungen [data-bestaetigung=\"{bestaetigung}\"]'); "
                f"c.checked = {json.dumps(wert)}; c.dispatchEvent(new Event('change', {{bubbles: true}})); }})()")

    def gu_frei(self):
        return self.js("[document.getElementById('btn-im-importieren').disabled, "
                       "document.getElementById('btn-im-importieren').dataset.gesperrt, "
                       "document.getElementById('im-freigabe').textContent]")

    def gu_importieren(self, ok=True):
        """«Importieren» klicken; Abschlussrückfrage lesen und beantworten. Gibt (Text, Zusatz, Vorauswahl) zurück."""
        self.aktion(self.knopf("btn-im-importieren"))
        self.pruefe(self.dialog_offen(), "keine Abschlussrückfrage")
        vorauswahl = self.js("document.activeElement && document.activeElement.id")
        zusatz = self.zusatz()
        return self.dialog_antwort(ok), zusatz, vorauswahl

    def gu_vorschau(self, team, datei):
        self.im_starten(team, datei)
        return self.im_vorschau_pruefen(team, datei)

    def gu1_neue_kopie(self):
        self.gu_tmp = tempfile.TemporaryDirectory(prefix="ap6_import2_")
        self.im_ordner = self.gu_tmp.name
        self.gu_team8 = self.im_datei("team08_export.json", self.v.export_daten_team(8)[0])
        self.gu_team2 = self.im_datei("team02_export.json", self.v.export_daten_team(2)[0])
        self.zw_isolationen = []
        self.gu_aufzeichnen()
        try:
            self.pruefe(self.v.teams_uebersicht()[4]["mapping"] is None, "Testdaten: Team 5 hat eine Kopie")
            soll = self.gu_vorschau(5, self.gu_team8)                      # Team ohne Kopie, Datei aus Team 8
            self.pruefe(soll["bestaetigungen"] == ["anderes_team"], f"Testdaten {soll['bestaetigungen']}")
            self.pruefe(self.gu_frei()[:2] == [True, "ja"], "frei ohne Bestätigung")
            self.gu_haken("anderes_team")
            self.pruefe(self.gu_frei() == [False, "nein", "✓ Alle nötigen Bestätigungen gesetzt."], f"{self.gu_frei()}")

            def importieren():
                text, zusatz, vorauswahl = self.gu_importieren()
                self.pruefe(text == f"Datei «team08_export.json» in {self.teamtitel(5)} importieren?" and
                            vorauswahl == "dialog-abbrechen", f"Rückfrage {text!r} {vorauswahl}")
                self.pruefe("Es wird eine neue Teamkopie angelegt." in zusatz and "Teamnummer wird auf 5 gesetzt" in zusatz
                            and "keinen Vorlagenbezug mehr" in zusatz, f"Zusatz {zusatz!r}")
            self.zw_isoliert({5}, "GU1 neue Kopie", importieren)
            datei = json.loads(Path(self.gu_team8).read_text(encoding="utf-8"))
            self.pruefe(self.gu_aufrufe == [["team", datei, 5, 0, False, False, True]],
                        f"Argumente {self.gu_aufrufe}")                  # Daten unverändert, Version 0
            k = self.v.team_mapping_laden(5)
            self.pruefe(k["version"] == 1 and k["herkunft"] is None and k["status"]["status"] == "ohne_vorlage" and
                        [z["bezeichnung"] for z in k["zuordnungen"]] == [z["bezeichnung"] for z in datei["zuordnungen"]],
                        f"Team 5 {k['version']} {k['herkunft']} {k['status']}")
            m = self.meldung()
            self.pruefe("ok" in m[0] and m[1] == f"Datei «team08_export.json» in {self.teamtitel(5)} importiert: "
                        f"«{datei['name']}», Version 1. Die Teamkopie hat keinen Vorlagenbezug (Status «ohne Vorlage»).",
                        f"Meldung {m}")
            self.pruefe(self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                                "document.getElementById('hauptbereich').dataset.team]") == ["team", "5"] and
                        self.angaben()["Herkunft"] == "ohne Vorlage" and
                        self.js("document.querySelector('#teams tr[data-team=\"5\"] td.status').className") ==
                        "status status-ohne_vorlage", "Editor/Teamliste nach dem Import")
        finally:
            self.gu_ersetzen_entfernen()
            self.export_dialog_entfernen()
        return "Team 5 ohne Kopie, Datei aus Team 8: «Importieren» erst mit Häkchen «anderes Team»; Rückfrage " \
               "(Abbrechen vorausgewählt); genau 1 Aufruf mit Dateiinhalt unverändert, Version 0; Kopie v1 «ohne Vorlage»"

    def gu2_abbrueche(self):
        self.gu_aufzeichnen()
        try:
            vorher = self.db_tabellen()
            soll = self.gu_vorschau(4, self.gu_team8)
            self.pruefe(soll["bestaetigungen"] == ["anderes_team", "ersetzen", "unterschiede_verwerfen"], "Testdaten")
            self.gu_haken("anderes_team")
            self.gu_haken("ersetzen")
            self.pruefe(self.gu_frei()[:2] == [True, "ja"], "frei mit zwei von drei Häkchen")
            self.js("document.getElementById('btn-im-importieren').click()")
            self.js("importUebernehmenAktion()")                          # Umgehung der Schaltfläche
            self.ruhig()
            self.pruefe(not self.dialog_offen() and self.gu_aufrufe == [], "ohne alle Häkchen weiter")
            self.gu_haken("unterschiede_verwerfen")
            self.pruefe(self.gu_frei()[:2] == [False, "nein"], "nicht frei mit allen Häkchen")
            self.gu_haken("anderes_team", False)                          # zusätzliche Bestätigung zurückgenommen
            self.pruefe(self.gu_frei()[:2] == [True, "ja"], "frei nach Zurücknehmen")
            self.gu_haken("anderes_team")
            text, _, _ = self.gu_importieren(ok=False)                    # Abschlussrückfrage abbrechen
            self.pruefe(self.gu_aufrufe == [] and self.db_tabellen() == vorher, "trotz Abbruch übernommen")
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "import" and
                        self.gu_frei()[:2] == [False, "nein"] and "Vorschau bleibt" in self.meldung()[1],
                        "Vorschau nach Abbruch verloren")
            self.aktion(self.knopf("btn-im-abbrechen"))
            self.pruefe(self.gu_aufrufe == [] and self.db_tabellen() == vorher, "Abbrechen hat übernommen")
        finally:
            self.gu_ersetzen_entfernen()
            self.export_dialog_entfernen()
        return "Fehlende/zurückgenommene Bestätigung sperrt «Importieren» (auch direkter Aufruf ohne Wirkung); " \
               "Abbruch der Rückfrage: Vorschau mit Häkchen bleibt, 0 Aufrufe, Datenbank gleich"

    def gu3_ersatz(self):
        self.gu_aufzeichnen()
        try:
            soll = self.gu_vorschau(4, self.gu_team8)                     # Kopie mit Vorlagenbezug ersetzen
            vorher = self.v.team_mapping_laden(4)
            self.pruefe(vorher["herkunft"] is not None, "Testdaten: Team 4 ohne Vorlagenbezug")
            for b in soll["bestaetigungen"]:
                self.gu_haken(b)
            self.zw_isoliert({4}, "GU3 Ersatz", lambda: self.gu_importieren())
            datei = json.loads(Path(self.gu_team8).read_text(encoding="utf-8"))
            self.pruefe(self.gu_aufrufe == [["team", datei, 4, soll["bestehend"]["version"], True, True, True]],
                        f"Argumente {self.gu_aufrufe}")
            k = self.v.team_mapping_laden(4)
            self.pruefe(k["version"] == vorher["version"] + 1 and k["herkunft"] is None and
                        k["status"]["status"] == "ohne_vorlage", f"Team 4 {k}")
            # gleiche Datei des eigenen Teams: nur «ersetzen»
            soll2 = self.gu_vorschau(2, self.gu_team2)
            self.pruefe(soll2["bestaetigungen"] == ["ersetzen"], f"Testdaten {soll2['bestaetigungen']}")
            self.gu_haken("ersetzen")
            self.zw_isoliert({2}, "GU3 eigene Datei", lambda: self.gu_importieren())
            self.pruefe(self.gu_aufrufe[1][2:] == [2, soll2["bestehend"]["version"], True, False, False],
                        f"Argumente {self.gu_aufrufe[1][2:]}")
        finally:
            self.gu_ersetzen_entfernen()
            self.export_dialog_entfernen()
        return f"Team 4: erwartete Version {soll['bestehend']['version']} aus der Vorschau, alle drei Bestätigungen, " \
               "Vorlagenbezug entfernt; Team 2 eigene Datei: nur «ersetzen» (False für die übrigen)"

    def gu4_konflikt(self):
        self.gu_aufzeichnen()
        try:
            soll = self.gu_vorschau(3, self.gu_team8)
            for b in soll["bestaetigungen"]:
                self.gu_haken(b)
            k = self.v.team_mapping_laden(3)                              # Fremdänderung nach der Vorschau
            z = [dict(x) for x in k["zuordnungen"]]
            z[0]["topic"] = "Fremd/Import"
            self.v.team_mapping_speichern(3, {"name": k["name"], "zuordnungen": z}, k["version"])
            fremd = self.v.team_mapping_laden(3)
            self.gu_importieren()
            m = self.meldung()
            self.pruefe("fehler" in m[0] and "inzwischen geändert" in m[1], f"Meldung {m}")
            self.pruefe(self.v.team_mapping_laden(3) == fremd, "Fremdänderung überschrieben")
            self.pruefe(len(self.gu_aufrufe) == 1, f"{len(self.gu_aufrufe)} Aufrufe")
            zust = self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                           "document.getElementById('im-fehler').hidden, document.getElementById('btn-im-erneut').hidden, "
                           "document.getElementById('im-fehler').textContent]")
            self.pruefe(zust[0] == "import" and zust[1] is False and zust[2] is False and "erneut wählen" in zust[3],
                        f"Fehleranzeige {zust}")
            self.pruefe(self.gu_frei()[:2] == [True, "ja"], "verbrauchte Vorschau erneut freigegeben")
            self.js("importUebernehmenAktion()")                          # kein zweiter Versuch mit derselben Vorschau
            self.ruhig()
            self.pruefe(not self.dialog_offen() and len(self.gu_aufrufe) == 1, "zweiter Versuch mit alter Vorschau")
            # Datei erneut wählen → neue Vorschau mit aktueller Version, ohne Häkchen
            self.export_dialog(self.gu_team8)
            self.aktion(self.knopf("btn-im-erneut"))
            neu_soll = self.im_vorschau_pruefen(3, self.gu_team8)
            self.pruefe(neu_soll["bestehend"]["version"] == fremd["version"] and self.gu_frei()[:2] == [True, "ja"] and
                        not self.js("[...document.querySelectorAll('#im-bestaetigungen input')].some(c => c.checked)"),
                        "neue Vorschau nicht aktuell oder mit Häkchen")
            for b in neu_soll["bestaetigungen"]:
                self.gu_haken(b)
            self.zw_isoliert({3}, "GU4 nach Konflikt", lambda: self.gu_importieren())
            self.pruefe(len(self.gu_aufrufe) == 2 and self.gu_aufrufe[1][3] == fremd["version"] and
                        self.v.team_mapping_laden(3)["status"]["status"] == "ohne_vorlage", "Import nach neuer Vorschau")
        finally:
            self.gu_ersetzen_entfernen()
            self.export_dialog_entfernen()
        return f"Fremdänderung nach der Vorschau: Konflikt, Fremdänderung (v{fremd['version']}) bleibt, Vorschau " \
               "verbraucht (kein 2. Versuch); «Datei erneut wählen» → neue Vorschau mit aktueller Version, danach erfolgreich"

    def gu5_serverpruefung(self):
        """Veränderte Vorschau-Daten (nur im Test): Python prüft und entscheidet erneut."""
        self.gu_aufzeichnen()
        info = []
        try:
            for name, eingriff, art in (
                    ("ungültig", "z[0].gruppenadresse = '1/9/1'", "validierung"),
                    ("anderer Inhalt", "z[0].topic = 'Manipuliert/1'", "bestaetigung")):
                soll = self.gu_vorschau(2, self.gu_team2)                 # Inhalt gleich → nur «ersetzen»
                self.pruefe(soll["bestaetigungen"] == ["ersetzen"], f"Testdaten {soll['bestaetigungen']}")
                vorher = self.v.team_mapping_laden(2)
                self.js(f"(() => {{ const z = zustand.importVorschau.vorschau.daten.zuordnungen; {eingriff}; }})()")
                self.gu_haken("ersetzen")
                self.gu_importieren()
                m = self.meldung()
                self.pruefe("fehler" in m[0] and self.gu_aufrufe[-1][0] == "team", f"{name}: {m}")
                antwort = self.gu_antworten[-1]
                self.pruefe(antwort["ok"] is False and antwort["daten"]["art"] == art and m[1] == antwort["fehler"],
                            f"{name}: Antwort {antwort}")
                self.pruefe(self.v.team_mapping_laden(2) == vorher, f"{name}: Teamkopie verändert")
                self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "import" and
                            "Import fehlgeschlagen" in self.js("document.getElementById('im-fehler').textContent"),
                            f"{name}: Fehleranzeige")
                info.append(f"{name} → {art}")
            # Datenbankfehler (simuliert): keine Erfolgsmeldung
            soll = self.gu_vorschau(2, self.gu_team2)
            self.gu_haken("ersetzen")
            vorher = self.db_tabellen()
            self.api.import_uebernehmen = lambda *a: {"ok": False, "daten": {"art": "datenbank"},
                                                      "fehler": "Die Datenbank ist gesperrt."}
            self.gu_importieren()
            m = self.meldung()
            self.pruefe("fehler" in m[0] and m[1] == "Die Datenbank ist gesperrt." and "importiert" not in m[1] and
                        self.db_tabellen() == vorher and
                        self.js("document.getElementById('hauptbereich').dataset.zustand") == "import", f"Datenbank {m}")
            info.append("Datenbankfehler ohne Erfolgsmeldung")
        finally:
            self.gu_ersetzen_entfernen()
            self.export_dialog_entfernen()
        return "; ".join(info) + "; Teamkopie jeweils unverändert, Vorschau mit Fehleranzeige bleibt"

    def gu6_mehrfach(self):
        original = self.api.import_uebernehmen
        aufrufe = []

        def gezaehlt(*a):
            aufrufe.append(1)
            time.sleep(0.6)
            return original(*a)
        try:
            soll = self.gu_vorschau(2, self.gu_team2)
            self.gu_haken("ersetzen")
            version = self.v.team_mapping_laden(2)["version"]
            self.api.import_uebernehmen = gezaehlt
            self.js("for (let i = 0; i < 10; i++) document.getElementById('btn-im-importieren').click()")
            self.warte("document.getElementById('dialog').open", text="Abschlussrückfrage")
            self.js("for (let i = 0; i < 10; i++) document.getElementById('btn-im-importieren').click()")
            self.js("document.getElementById('dialog-ok').click()")
            self.js("for (let i = 0; i < 10; i++) { const b = document.getElementById('btn-im-importieren'); "
                    "if (b) b.click(); }")
            self.ruhig()
        finally:
            self.gu_ersetzen_entfernen()
            self.export_dialog_entfernen()
        self.pruefe(len(aufrufe) == 1 and self.v.team_mapping_laden(2)["version"] == version + 1,
                    f"{len(aufrufe)} Aufrufe")
        return "30 Klicks vor, während und nach der Rückfrage → genau 1 Aufruf von import_uebernehmen, Version +1"

    def gu7_isolation(self):
        try:
            self.pruefe(len(self.zw_isolationen) == 4, f"{len(self.zw_isolationen)} Isolationsprüfungen")
        finally:
            self.gu_tmp.cleanup()
        return f"{len(self.zw_isolationen)} Übernahmen je mit Schnappschuss: übrige Teams und alle Vorlagen zeilengleich"

    # ------------------------------------------------------------------ 5d-2: Grenzfälle G50, G50a, G52d

    @staticmethod
    def gg_zuordnungen(anzahl):
        return [{"bezeichnung": f"G50 {i}", "topic": f"G50/Raum{i}", "gruppenadresse": f"4/{i // 250}/{i % 250 + 1}",
                 "dpt": "1.001", "richtung": "mqtt_zu_knx", "uebersetzung": None, "aktiv": True} for i in range(anzahl)]

    def gg_ohne_pfad(self, texte):
        for t in texte:
            self.pruefe(self.im_ordner not in t and Path(self.im_ordner).name not in t and
                        not re.search(r"[A-Za-z]:[\\/]|\\|\.tmp\b", t), f"Pfad in der Meldung: {t!r}")

    def g50_anzahl(self):
        self.gg_tmp = tempfile.TemporaryDirectory(prefix="ap6_grenzen_")
        self.im_ordner = self.gg_tmp.name
        basis = self.v.export_daten_team(8)[0]
        f500 = self.im_datei("g50_500.json", dict(basis, zuordnungen=self.gg_zuordnungen(500)))
        f501 = self.im_datei("g50_501.json", dict(basis, zuordnungen=self.gg_zuordnungen(501)))
        vorher = self.db_tabellen()
        self.schreibschutz_setzen()
        try:
            soll = self.gu_vorschau(8, f500)                                  # genau 500: Vorschau
            self.pruefe(soll["anzahl"] == 500 and self.angaben()["Zuordnungen"] == "500 Zuordnungen", "500")
            self.aktion(self.knopf("btn-im-abbrechen"))
            self.im_starten(8, f501)                                          # 501: abgelehnt, keine Vorschau
            m = self.meldung()
            self.pruefe("fehler" in m[0] and "Zu viele Zuordnungen (501, höchstens 500)." in [m[1]] + list(m[2]),
                        f"501: {m}")
            self.pruefe(self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                                "document.getElementById('hauptbereich').dataset.team]") == ["team", "8"], "Vorschau trotz 501")
            self.gg_ohne_pfad([m[1]] + list(m[2]))
            aufrufe = self.schreibschutz_beenden()
            self.pruefe(aufrufe == [] and self.db_tabellen() == vorher, f"Schreibaufrufe {aufrufe} oder Datenbank verändert")
        finally:
            self.schreibschutz_beenden()
            self.export_dialog_entfernen()
        return "genau 500 Zuordnungen: Vorschau «500 Zuordnungen»; 501: «Zu viele Zuordnungen (501, höchstens 500).», " \
               "keine Vorschau, ohne Pfad, 0 Schreibaufrufe, Datenbank (Kopie von Team 8) unverändert"

    def g50a_groesse(self):
        """
        A2 echt reproduziert: Datei kompakt geschrieben (ohne Leerzeichen) und ≤ 1 MB; Python serialisiert die
        Vorschau-Daten beim Übernehmen mit ", " und ": " neu – dadurch über 1 MB → Ablehnung beim Übernehmen.
        """
        import common.import_export as ie
        grenze = ie.MAX_DATEI_BYTES
        basis = dict(self.v.export_daten_team(2)[0])                          # Team 2, damit Bestätigungen nötig sind
        # 2000 Übersetzungspaare mit langen MQTT-Werten: Datei knapp unter der Grenze (jede Verlängerung um ein
        # Zeichen pro Schlüssel kostet 2000 Bytes); die Neuserialisierung fügt pro Paar 2 Bytes hinzu (≈ 4000).
        paare = 2000
        def daten_mit(laenge):
            z = {"bezeichnung": "Gross 1", "topic": "G50a/Gross1", "gruppenadresse": "3/0/1", "dpt": "1.001",
                 "richtung": "mqtt_zu_knx", "aktiv": True,
                 "uebersetzung": {f"k{i:04d}-" + "x" * laenge: "ON" for i in range(paare)}}
            return dict(basis, zuordnungen=[z])
        kompakt = lambda d: json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        python = lambda d: json.dumps(d, ensure_ascii=False).encode("utf-8")   # wie api.import_uebernehmen
        laenge = 400
        while len(kompakt(daten_mit(laenge + 1))) <= grenze:
            laenge += 1
        daten = daten_mit(laenge)
        roh = kompakt(daten)
        pfad = Path(self.im_ordner) / "g50a_gross.json"
        pfad.write_bytes(roh)
        self.pruefe(len(roh) <= grenze < len(python(daten)),
                    f"Randfall nicht erreicht: Datei {len(roh)}, neu serialisiert {len(python(daten))}, Grenze {grenze}")
        vorher = self.db_tabellen()
        team2 = self.v.team_mapping_laden(2)
        self.gu_aufzeichnen()
        try:
            soll = self.gu_vorschau(2, str(pfad))                             # 1. Vorschau wird angezeigt
            self.pruefe(soll["bestaetigungen"] == ["ersetzen", "unterschiede_verwerfen"], f"2. {soll['bestaetigungen']}")
            self.pruefe(self.gu_frei()[:2] == [True, "ja"], "frei ohne Bestätigungen")
            for b in soll["bestaetigungen"]:
                self.gu_haken(b)
            text, _, _ = self.gu_importieren()                                # 3. Rückfrage erscheint
            self.pruefe(text == f"Datei «g50a_gross.json» in {self.teamtitel(2)} importieren?", f"3. {text!r}")
            a = self.gu_antworten[0]                                          # 4. Python lehnt ab
            self.pruefe(len(self.gu_aufrufe) == 1 and a["ok"] is False and a["daten"]["art"] == "validierung" and
                        "Vorschau-Daten sind zu gross" in a["fehler"], f"4. {a['fehler'] if not a['ok'] else a}")
            self.pruefe(self.gu_aufrufe[0][1] == daten, "Daten nicht unverändert übergeben")
            m = self.meldung()                                                # 5. keine Erfolgsmeldung
            self.pruefe("fehler" in m[0] and "importiert" not in m[1], f"5. {m}")
            self.pruefe(self.v.team_mapping_laden(2) == team2, "6. Teamkopie verändert")
            self.pruefe(self.gu_frei()[:2] == [True, "ja"] and                # 7. Vorschau verbraucht
                        "nicht mehr verwendbar" in self.gu_frei()[2], f"7. {self.gu_frei()}")
            self.js("importUebernehmenAktion()")
            self.ruhig()
            self.pruefe(len(self.gu_aufrufe) == 1 and not self.dialog_offen(), "9. zweiter Versuch")
            self.export_dialog(str(pfad))                                     # 8. Datei erneut wählen
            self.aktion(self.knopf("btn-im-erneut"))
            self.im_vorschau_pruefen(2, str(pfad))
            self.pruefe(len(self.gu_aufrufe) == 1 and self.gu_frei()[:2] == [True, "ja"], "9. automatischer Versuch")
            self.aktion(self.knopf("btn-im-abbrechen"))
            self.pruefe(self.db_tabellen() == vorher, "10. Datenbank verändert")
            self.pruefe(sorted(p.name for p in Path(self.im_ordner).iterdir()) ==
                        ["g50_500.json", "g50_501.json", "g50a_gross.json"], "10. zusätzliche Dateien")
        finally:
            self.gu_ersetzen_entfernen()
            self.export_dialog_entfernen()
        return f"Datei {len(roh):,} Bytes (≤ {grenze:,}), von Python neu serialisiert {len(python(daten)):,} Bytes; " \
               f"Vorschau und Bestätigungen ok, Rückfrage, Übernahme abgelehnt («{a['fehler'][:45]}…»), keine " \
               "Erfolgsmeldung, Kopie unverändert, Vorschau verbraucht, neue Vorschau über «Datei erneut wählen», " \
               "1 Aufruf".replace(",", "'")

    def g52d_restrisiko_a1(self):
        """
        G52d (Dokumentation, direkter API-Aufruf AUSSERHALB der GUI): Python prüft Inhalt und Bestätigungen neu.
        Restrisiko A1: Wird die Teamnummer in den Daten auf das Zielteam gesetzt, verlangt Python die Bestätigung
        «anderes Team» nicht mehr – das wird hier ausdrücklich gezeigt, nicht verhindert.
        """
        datei = self.im_datei("g52d_team08.json", self.v.export_daten_team(8)[0])
        vorschau = self.v.import_lesen(datei, "team", 6)
        self.pruefe(vorschau["bestaetigungen"] == ["anderes_team", "ersetzen", "unterschiede_verwerfen"], "Testdaten")
        version = vorschau["bestehend"]["version"]
        daten = vorschau["daten"]
        vorher6 = self.v.team_mapping_laden(6)
        # a) unveränderte Daten ohne «anderes Team» → abgelehnt
        a = self.api.import_uebernehmen("team", daten, 6, version, True, True, False)
        self.pruefe(a["ok"] is False and a["daten"]["art"] == "bestaetigung" and a["daten"]["grund"] == "anderes_team",
                    f"a) {a}")
        # b) Inhalt verändert (anderes Topic), «Unterschiede verwerfen» fehlt → abgelehnt
        anders = json.loads(json.dumps(daten))
        anders["team"] = 6
        a = self.api.import_uebernehmen("team", anders, 6, version, True, False, True)
        self.pruefe(a["ok"] is False and a["daten"]["grund"] == "unterschiede_verwerfen", f"b) {a}")
        self.pruefe(self.v.team_mapping_laden(6) == vorher6, "a/b) Teamkopie verändert")
        # c) A1: Teamnummer auf das Zielteam gesetzt → «anderes Team» wird NICHT mehr verlangt (Restrisiko)
        def c():
            a = self.api.import_uebernehmen("team", anders, 6, version, True, True, False)
            self.pruefe(a["ok"] is True and a["daten"]["team"] == 6, f"c) {a}")
        self.zw_isolationen = []
        self.zw_isoliert({6}, "G52d A1", c)
        self.pruefe(self.v.team_mapping_laden(6)["status"]["status"] == "ohne_vorlage", "c) Status")
        self.gg_tmp.cleanup()
        return "direkt über die API (nicht über die GUI): a) ohne «anderes Team» abgelehnt; b) veränderter Inhalt ohne " \
               "«Unterschiede verwerfen» abgelehnt; c) RESTRISIKO A1 bestätigt: mit Teamnummer = Ziel wird «anderes Team» " \
               "nicht verlangt (nur Team 6 betroffen, übrige Teams und Vorlagen zeilengleich)"

    # ------------------------------------------------------------------ 5d-3a: Vorlagen-Import – Einstieg und Vorschau

    def vi_starten(self, datei, verzoegerung=0.0):
        """Dialog-Ersatz setzen und «Importieren …» neben «Neu» klicken."""
        self.export_dialog(datei, verzoegerung)
        self.aktion(self.knopf("btn-vorlage-import"))

    def vi_ansicht(self):
        return self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                       "document.getElementById('hauptbereich').dataset.fall || null]")

    def vi_vorschau_pruefen(self, datei):
        """Vorlagen-Import-Vorschau vollständig gegen MappingVerwaltung.import_lesen (nur lesend) prüfen."""
        soll = self.v.import_lesen(datei, "vorlage")
        k = soll["namenskonflikt"]
        b = None if k else soll["bestehend"]
        fall = "K" if k else ("E" if b else "N")
        self.pruefe(self.vi_ansicht() == ["vorlage_import", fall], f"Ansicht {self.vi_ansicht()} statt Fall {fall}")
        self.pruefe(self.export_aufrufe == [("oeffnen", None)], f"Dialog {self.export_aufrufe}")
        h = soll["herkunft"]
        herkunft = "keine Angabe" if not h else f"exportiert als Version {h['version']}, " + (
            f"Vorlage «{h['vorlage']}», Version {h['vorlage_version']}" if h["vorlage"] else "ohne Vorlage")
        ziel = {"K": "Import nicht möglich – Namenskonflikt", "N": "Neue Vorlage"}.get(fall) or \
            f"Bestehende Vorlage Version {b['version']} wird ersetzt"
        erwartet = {"Datei": Path(datei).name, "Mapping": soll["name"],
                    "Zuordnungen": f"{soll['anzahl']} Zuordnung" + ("" if soll["anzahl"] == 1 else "en"),
                    "Herkunft der Datei": herkunft, "Ziel": ziel}
        a = self.angaben()
        self.pruefe(a == erwartet, f"Angaben {a} statt {erwartet}")
        kopf = self.js("[document.querySelector('#hauptbereich .kennzeichen').textContent, "
                       "document.querySelector('#hauptbereich .vorlage-titel').textContent]")
        self.pruefe(kopf == ["VORLAGE", "Vorlage importieren"], f"Kopf {kopf}")
        felder = self.js("document.querySelectorAll('#hauptbereich input:not([type=checkbox]), #hauptbereich select, "
                         "#hauptbereich textarea, #hauptbereich [contenteditable]').length")
        self.pruefe(felder == 0, f"{felder} Eingabefelder in der Vorschau (kein Umbenennen)")
        text = self.js("document.getElementById('hauptbereich').textContent")
        self.pruefe("Übernommen wird der angezeigte Inhalt; spätere Änderungen an der Datei wirken nicht." in text and
                    "Vorschau – es wurde noch nichts gespeichert." in text, "Hinweise der Vorschau fehlen")
        haekchen = self.js("[...document.querySelectorAll('#vi-bestaetigungen [data-bestaetigung]')].map(c => "
                           "[c.dataset.bestaetigung, c.checked, c.parentElement.textContent])")
        knoepfe = self.js("[...document.querySelectorAll('#hauptbereich button:not([hidden])')].map(b => "
                          "[b.id, b.textContent, b.disabled])")
        freigabe = self.js("document.getElementById('vi-freigabe').textContent")
        if fall == "K":
            konflikt = self.js("document.getElementById('vi-namenskonflikt') ? "
                               "document.getElementById('vi-namenskonflikt').textContent : null")
            soll_k = (f"Es gibt bereits die Vorlage «{k}». Vorlagennamen werden ohne Unterscheidung von Gross-/Klein"
                      f"schreibung verglichen. Ein Import unter dem Namen «{soll['name']}» ist nicht möglich; die Datei "
                      "wird nicht umbenannt.")
            self.pruefe(konflikt == soll_k, f"Namenskonflikt {konflikt!r}")
            self.pruefe(haekchen == [] and knoepfe == [["btn-vi-abbrechen", "Abbrechen", False]] and
                        freigabe == "✗ Import nicht möglich – Namenskonflikt.", f"K: {haekchen} {knoepfe} {freigabe!r}")
            self.pruefe(self.js("document.getElementById('vi-vergleich') === null && "
                                "document.getElementById('vi-teams') === null"), "Vergleich/Teams trotz Namenskonflikt")
            return soll, fall
        vergleich = self.js("document.getElementById('vi-vergleich').textContent")
        u = soll["unterschiede"]
        if fall == "N":
            self.pruefe("Neue Vorlage – es gibt nichts zu vergleichen." in vergleich and
                        "Wird als neue Vorlage angelegt (Version 1, ohne Beschreibung)." in text and
                        self.js("document.getElementById('vi-teams') === null"), f"N: {vergleich!r}")
        elif u["inhalt_gleich"]:
            self.pruefe("Inhalt gleich wie die bisherige Vorlage – Ersetzen erhöht trotzdem die Version." in vergleich,
                        f"Vergleich {vergleich!r}")
        else:
            zeilen, _ = self.diff_soll(u)
            zusammenfassung = (f"{u['gleich']} gleich · {len(u['geaendert'])} geändert · {len(u['nur_bisher'])} nur "
                               f"bisher · {len(u['nur_neu'])} nur im Import" +
                               (" · Reihenfolge geändert" if u["reihenfolge_geaendert"] else ""))
            ist = self.tabelle("#vi-vergleich .vergleich-tabelle tbody tr")
            spalten = self.js("[...document.querySelectorAll('#vi-vergleich .vergleich-tabelle th')].map(t => t.textContent)")
            self.pruefe(ist == zeilen and spalten == ["", "Bezeichnung", "Feld", "Bisher", "Import"] and
                        self.js("document.querySelector('#vi-vergleich .vergleich-zusammenfassung').textContent")
                        == zusammenfassung, f"Unterschiede {ist} {spalten}")
        if fall == "E":
            teams = self.js("[...document.querySelectorAll('#vi-teams li')].map(li => li.textContent)")
            self.pruefe(teams == [self.teamtitel(n) for n in b["teams"]], f"betroffene Teams {teams} statt {b['teams']}")
            tt = self.js("document.getElementById('vi-teams').textContent")
            self.pruefe(("Die Teamkopien dieser Teams bleiben unverändert und zeigen danach «neue Vorlagenversion»." in tt)
                        == bool(b["teams"]) and ("Die Vorlage wird von keinem Team verwendet." in tt) == (not b["teams"])
                        and "Die bisherige Beschreibung bleibt erhalten." in tt, f"Teams/Hinweise {tt!r}")
        self.pruefe([x[0] for x in haekchen] == soll["bestaetigungen"] and not any(x[1] for x in haekchen),
                    f"Bestätigungen {haekchen} statt {soll['bestaetigungen']}")
        if fall == "E":
            self.pruefe(haekchen[0][2] == "Ersetzen der Vorlage bestätigen", f"Text {haekchen}")
        gesperrt = bool(soll["bestaetigungen"])
        self.pruefe(knoepfe == [["btn-vi-importieren", "Importieren", gesperrt], ["btn-vi-abbrechen", "Abbrechen", False]],
                    f"Schaltflächen {knoepfe}")
        self.pruefe(freigabe == ("✗ Noch nicht alle nötigen Bestätigungen gesetzt." if gesperrt
                                 else "✓ Alle nötigen Bestätigungen gesetzt."), f"Freigabe {freigabe!r}")
        return soll, fall

    def vi_haken(self, wert):
        self.js(f"(() => {{ const c = document.querySelector('#vi-bestaetigungen [data-bestaetigung=\"ersetzen\"]'); "
                f"c.checked = {json.dumps(wert)}; c.dispatchEvent(new Event('change', {{bubbles: true}})); }})()")

    def vi_knopf(self):
        return self.js("[document.getElementById('btn-vi-importieren').disabled, "
                       "document.getElementById('btn-vi-importieren').dataset.gesperrt, "
                       "document.getElementById('vi-freigabe').textContent]")

    def vi_importieren(self, ok=True):
        """«Importieren» klicken; Abschlussrückfrage lesen und beantworten. Gibt (Text, Zusatz, Vorauswahl) zurück."""
        self.aktion(self.knopf("btn-vi-importieren"))
        self.pruefe(self.dialog_offen(), "keine Abschlussrückfrage")
        vorauswahl = self.js("document.activeElement && document.activeElement.id")
        zusatz = self.zusatz()
        return self.dialog_antwort(ok), zusatz, vorauswahl

    def vi_knopf_pruefen(self, ansicht):
        """«Importieren …» genau einmal, unmittelbar nach «Neu» im Kopf der Vorlagenliste, sichtbar, frei, auslösbar."""
        z = self.js("(() => { const alle = document.querySelectorAll('#btn-vorlage-import'); const k = alle[0]; "
                    "const s = document.querySelector('aside.seite'); if (!k) return [alle.length]; s.scrollTop = 0; "
                    "const kopf = k.parentElement; const r = k.getBoundingClientRect(), rs = s.getBoundingClientRect(); "
                    "return [alle.length, kopf.classList.contains('abschnitt-kopf') && s.contains(kopf) && "
                    "kopf.querySelector('h2') !== null && kopf.querySelector('h2').id === 'titel-vorlagen', "
                    "k.previousElementSibling ? k.previousElementSibling.id : null, k.hidden, k.offsetParent !== null, "
                    "k.disabled, k.dataset.aktion, k.textContent, r.width > 0 && r.height > 0 && r.top >= rs.top && "
                    "r.bottom <= rs.bottom && r.left >= rs.left && r.right <= rs.right && r.bottom <= window.innerHeight "
                    "&& r.right <= window.innerWidth]; })()")
        self.pruefe(z == [1, True, "btn-neu", False, True, False, "vorlage-import", "Importieren …", True],
                    f"{ansicht}: Schaltfläche {z}")
        zustand = self.js("document.getElementById('hauptbereich').dataset.zustand")
        self.export_dialog(None)
        self.aktion(self.knopf("btn-vorlage-import"))
        m = self.meldung()
        self.pruefe(not self.dialog_offen() and self.export_aufrufe == [("oeffnen", None)] and
                    m[1].startswith("Import abgebrochen – es wurde nichts geändert.") and
                    self.js("document.getElementById('hauptbereich').dataset.zustand") == zustand,
                    f"{ansicht}: Klick {m} {self.export_aufrufe}")
        return zustand

    @staticmethod
    def index_hash():
        return hashlib.sha256((SRC / "web" / "index.html").read_bytes()).hexdigest()

    def g53_vi_neu(self):
        self.vi_tmp = tempfile.TemporaryDirectory(prefix="ap6_vimport_")
        self.im_ordner = self.vi_tmp.name
        self.vi_index = self.index_hash()
        # Testdaten (Backend, vor dem Schnappschuss): eine Vorlage ohne Teams und ein Team ohne Kopie sicherstellen
        if all(v["teams"] for v in self.v.vorlagen_liste()):
            self.v.vorlage_speichern({"name": "Ohne Teams 5d3", "zuordnungen": [zuordnung(1, "OT")]}, "bleibt", 0)
        if all(t["mapping"] for t in self.v.teams_uebersicht()):
            k7 = self.v.team_mapping_laden(7)
            self.v.team_mapping_loeschen(7, k7["version"])
        liste = self.v.vorlagen_liste()
        teams = self.v.teams_uebersicht()
        self.vi_verwendet = next(v["name"] for v in liste if v["teams"] and v["anzahl"] and v["name"] != XSS_NAME)
        self.vi_unbenutzt = next(v["name"] for v in liste if not v["teams"])
        self.vi_team = next(t["team"] for t in teams if t["mapping"] and self.v.team_mapping_laden(t["team"])["zuordnungen"])
        self.vi_team_leer = next(t["team"] for t in teams if not t["mapping"])
        export = self.v.export_daten_vorlage(self.vi_verwendet)[0]
        geaendert = json.loads(json.dumps(export))
        geaendert["zuordnungen"][0]["gruppenadresse"] = "7/7/201"
        variante = self.vi_verwendet.swapcase()
        self.pruefe(variante != self.vi_verwendet and variante not in [v["name"] for v in liste], "Testdaten Variante")
        self.vi_dateien = {
            "neu": self.im_datei("vorlage_neu.json", dict(export, name="Neu Import 5d3")),
            "geaendert": self.im_datei("vorlage_geaendert.json", geaendert),
            "gleich": self.im_datei("vorlage_gleich.json", export),
            "unbenutzt": self.im_datei("vorlage_unbenutzt.json", self.v.export_daten_vorlage(self.vi_unbenutzt)[0]),
            "konflikt": self.im_datei("vorlage_konflikt.json", dict(export, name=variante)),
            "team": self.im_datei("team_als_vorlage.json", self.v.export_daten_team(self.vi_team)[0]),
        }
        self.aktion(self.knopf("btn-aktualisieren"))
        self.vi_vorher = self.db_tabellen()
        self.vi_teams_vorher = self.team_schnappschuss()
        self.schreibschutz_setzen()                        # bis G59: jeder schreibende API-Aufruf wird erfasst
        try:
            self.waehlen(self.vi_verwendet)
            self.vi_starten(self.vi_dateien["neu"])
            soll, fall = self.vi_vorschau_pruefen(self.vi_dateien["neu"])
            self.pruefe(fall == "N" and soll["bestaetigungen"] == [], f"Testdaten {fall}")
            m = self.meldung()
            self.pruefe("hinweis" in m[0] and m[1] == "Vorschau für den Import der Vorlage «Neu Import 5d3» – es wurde "
                                                      "nichts gespeichert.", f"Meldung {m}")
            # «Importieren» → Abschlussrückfrage (seit 5d-3b); hier abgebrochen, unter Schreibschutz
            text, zusatz, vorauswahl = self.vi_importieren(ok=False)
            self.pruefe(text == "Datei «vorlage_neu.json» als Vorlage «Neu Import 5d3» importieren?" and
                        zusatz == "Es wird eine neue Vorlage angelegt (Version 1, ohne Beschreibung)." and
                        vorauswahl == "dialog-abbrechen", f"Rückfrage {text!r} {zusatz!r} {vorauswahl}")
            m = self.meldung()
            self.pruefe(m[1] == "Import abgebrochen – es wurde nichts gespeichert; die Vorschau bleibt." and
                        self.vi_ansicht() == ["vorlage_import", "N"] and self.vi_knopf()[:2] == [False, "nein"],
                        f"nach Abbrechen der Rückfrage {m}")
            self.aktion(self.knopf("btn-vi-abbrechen"))      # zurück zur vorherigen Auswahl (Vorlagen-Editor)
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.vorlage") == self.vi_verwendet and
                        self.meldung()[1] == "Import abgebrochen – es wurde nichts geändert.", "Abbrechen der Vorschau")
        finally:
            self.export_dialog_entfernen()
        return f"Fall N aus dem Vorlagen-Editor «{self.vi_verwendet}»: Angaben, Hinweise, kein Häkchen, «Importieren» " \
               "frei; Abschlussrückfrage (Abbrechen vorausgewählt) abgebrochen, Vorschau bleibt nutzbar; Abbrechen " \
               "zurück zur Vorlage"

    def g53a_vi_ungespeichert(self):
        info = []
        try:
            # 1) Vorlagen-Editor
            self.waehlen(self.vi_unbenutzt)
            gespeichert = self.v.vorlage_laden(self.vi_unbenutzt)
            self.setze("document.getElementById('ed-beschreibung')", "GUI-Änderung 5d3")
            self.vi_starten(self.vi_dateien["neu"])
            self.pruefe(self.dialog_offen(), "Vorlage: keine Rückfrage")
            ok_text = self.js("document.getElementById('dialog-ok').textContent")
            vorauswahl = self.js("document.activeElement && document.activeElement.id")
            text = self.dialog_antwort(False)
            self.pruefe(text == "Ungespeicherte Änderungen verwerfen?" and
                        ok_text == "Änderungen verwerfen und Import fortsetzen" and vorauswahl == "dialog-abbrechen",
                        f"Rückfrage {text!r} / {ok_text!r} / {vorauswahl}")
            self.pruefe(self.export_aufrufe == [] and
                        self.js("document.getElementById('ed-beschreibung').value") == "GUI-Änderung 5d3" and
                        self.js("document.body.dataset.geaendert") == "ja" and
                        "Änderungen bleiben erhalten" in self.meldung()[1], "Vorlage: Abbrechen")
            self.aktion(self.knopf("btn-vorlage-import"))
            self.dialog_antwort(True)
            self.vi_vorschau_pruefen(self.vi_dateien["neu"])
            self.aktion(self.knopf("btn-vi-abbrechen"))      # zurück: gespeicherter Stand der Vorlage
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.vorlage") == self.vi_unbenutzt and
                        self.js("document.getElementById('ed-beschreibung').value") == (gespeichert["beschreibung"] or ""),
                        "Vorlage: nach Verwerfen nicht der gespeicherte Stand")
            info.append("Vorlage")
            # 2) neue, ungespeicherte Vorlage
            self.aktion(self.knopf("btn-neu"))
            self.setze("document.getElementById('ed-name')", "Ungespeichert 5d3")
            self.vi_starten(None)
            self.dialog_antwort(False)
            self.pruefe(self.export_aufrufe == [] and self.js("document.getElementById('ed-name').value") ==
                        "Ungespeichert 5d3", "neue Vorlage: Abbrechen")
            self.aktion(self.knopf("btn-vorlage-import"))
            self.dialog_antwort(True)
            self.pruefe(self.export_aufrufe == [("oeffnen", None)] and
                        self.js("document.getElementById('hauptbereich').dataset.zustand") == "keine_auswahl" and
                        self.meldung()[1].startswith("Import abgebrochen – es wurde nichts geändert."),
                        "neue Vorlage: nach Verwerfen kein Platzhalter")
            info.append("neue Vorlage")
            # 3) Team-Editor
            self.team_waehlen(self.vi_team)
            gespeichert = self.v.team_mapping_laden(self.vi_team)
            self.zeile_fuellen(0, gruppenadresse="6/6/201")
            self.vi_starten(self.vi_dateien["neu"])
            self.dialog_antwort(False)
            self.pruefe(self.export_aufrufe == [] and self.team_editor_inhalt()[0]["gruppenadresse"] == "6/6/201",
                        "Team: Abbrechen")
            self.aktion(self.knopf("btn-vorlage-import"))
            self.dialog_antwort(True)
            self.vi_vorschau_pruefen(self.vi_dateien["neu"])
            self.aktion(self.knopf("btn-vi-abbrechen"))      # zurück zum Team, gespeicherter Stand
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.team") == str(self.vi_team) and
                        self.team_editor_inhalt()[0]["gruppenadresse"] == gespeichert["zuordnungen"][0]["gruppenadresse"],
                        "Team: nach Verwerfen nicht der gespeicherte Stand")
            info.append(f"Team {self.vi_team}")
        finally:
            self.export_dialog_entfernen()
        return "Rückfrage «Änderungen verwerfen und Import fortsetzen» (Abbrechen vorausgewählt) in " + ", ".join(info) + \
               ": Abbrechen behält die Änderung ohne Dialog; Bestätigen lädt den gespeicherten Stand, dann Dialog"

    def g53b_vi_html(self):
        html_neu = '<i onmouseover="window.__xss=7">Neu 5d3</i>'
        dateien = [self.im_datei("vorlage_&amp;_'x'.json", dict(self.v.export_daten_vorlage(XSS_NAME)[0], name=html_neu)),
                   self.im_datei("vorlage_html.json", self.v.export_daten_vorlage(XSS_NAME)[0])]
        ungueltig = json.loads(json.dumps(self.v.export_daten_vorlage(XSS_NAME)[0]))
        ungueltig["zuordnungen"][0].update(bezeichnung=XSS_TOPIC, gruppenadresse="99/99/999")
        ungueltig["zuordnungen"].append(dict(ungueltig["zuordnungen"][0], bezeichnung=XSS_TOPIC + " 2",
                                             topic="Html/5d3", gruppenadresse="98/98/998"))   # zwei Fehler → Liste
        datei_fehler = self.im_datei("vorlage_html_fehler.json", ungueltig)
        titel = self.js("document.title")
        try:
            faelle = []
            for datei in dateien:
                self.vi_starten(datei)
                soll, fall = self.vi_vorschau_pruefen(datei)
                faelle.append(fall)
                self.pruefe(self.angaben()["Mapping"] == soll["name"] and self.angaben()["Datei"] == Path(datei).name,
                            "Name/Dateiname nicht als Text")
            self.vi_starten(datei_fehler)
            m = self.meldung()
            self.pruefe("fehler" in m[0] and any(XSS_TOPIC in t for t in [m[1]] + list(m[2])), f"Fehlertext {m}")
            time.sleep(0.5)
            self.pruefe(self.js("window.__xss === undefined") and self.js("document.title") == titel, "Skript ausgeführt")
            elemente = self.js("document.querySelectorAll('img, b, i, u, script:not([src])').length")
            self.pruefe(elemente == 0, f"{elemente} Elemente aus Daten erzeugt")
            self.pruefe(faelle == ["N", "E"], f"Fälle {faelle}")
        finally:
            self.export_dialog_entfernen()
        return "HTML-artiger Dateiname und Mapping-Name (Fall N), HTML-Vorlage mit HTML-artigem Teamnamen in der " \
               "Teamliste (Fall E) und HTML-artiger Fehlertext nur als Text, 0 Elemente"

    def g54_vi_ersetzen(self):
        try:
            self.vi_starten(self.vi_dateien["geaendert"])
            soll, fall = self.vi_vorschau_pruefen(self.vi_dateien["geaendert"])
            self.pruefe(fall == "E" and soll["bestehend"]["teams"] and not soll["unterschiede"]["inhalt_gleich"],
                        f"Testdaten {fall}")
            self.pruefe(self.vi_knopf() == [True, "ja", "✗ Noch nicht alle nötigen Bestätigungen gesetzt."], "nicht gesperrt")
            self.js("vorlageImportUebernehmenAktion()")      # Umgehung der Schaltfläche ohne Häkchen
            self.ruhig()
            self.pruefe(self.meldung()[1] == "Bitte zuerst alle nötigen Bestätigungen setzen.", "direkter Aufruf")
            self.vi_haken(True)
            self.pruefe(self.vi_knopf() == [False, "nein", "✓ Alle nötigen Bestätigungen gesetzt."], "mit Häkchen gesperrt")
            text, zusatz, vorauswahl = self.vi_importieren(ok=False)     # Rückfrage nennt die betroffenen Teams (L5)
            b = soll["bestehend"]
            soll_zusatz = (f"Die Vorlage «{soll['name']}» (Version {b['version']}) wird vollständig ersetzt; die "
                           "Beschreibung bleibt erhalten. Betroffen: " + ", ".join(self.teamtitel(n) for n in b["teams"]) +
                           " – deren Teamkopien bleiben unverändert und zeigen danach «neue Vorlagenversion».")
            self.pruefe(zusatz == soll_zusatz and vorauswahl == "dialog-abbrechen", f"Rückfrage {zusatz!r} {vorauswahl}")
            self.pruefe(self.meldung()[1] == "Import abgebrochen – es wurde nichts gespeichert; die Vorschau bleibt.",
                        "Abbrechen der Rückfrage")
            self.vi_haken(False)
            self.pruefe(self.vi_knopf()[:2] == [True, "ja"], "Häkchen zurückgenommen: nicht gesperrt")
            info = [f"«{self.vi_verwendet}» mit Unterschieden, Teams {soll['bestehend']['teams']}"]
            for name in ("gleich", "unbenutzt"):
                self.vi_starten(self.vi_dateien[name])
                soll, fall = self.vi_vorschau_pruefen(self.vi_dateien[name])
                self.pruefe(fall == "E", f"{name}: Fall {fall}")
                info.append("Inhalt gleich" if name == "gleich" else f"«{self.vi_unbenutzt}» von keinem Team verwendet")
            self.pruefe(soll["bestehend"]["teams"] == [], "Testdaten unbenutzt")
        finally:
            self.export_dialog_entfernen()
        return "Fall E: " + "; ".join(info) + " – Unterschiede «Bisher ↔ Import» zeichengleich, betroffene Teams mit " \
               "Namen, Hinweise E8 und Beschreibung; «Importieren» nur mit Häkchen; Rückfrage mit Teamliste abgebrochen"

    def g55_vi_namenskonflikt(self):
        try:
            self.waehlen(self.vi_verwendet)
            self.vi_starten(self.vi_dateien["konflikt"])
            soll, fall = self.vi_vorschau_pruefen(self.vi_dateien["konflikt"])
            self.pruefe(fall == "K" and soll["namenskonflikt"] == self.vi_verwendet, f"Testdaten {fall}")
            m = self.meldung()
            self.pruefe("fehler" in m[0] and m[1] == f"Import nicht möglich: Es gibt bereits die Vorlage "
                                                     f"«{self.vi_verwendet}» – es wurde nichts gespeichert.", f"Meldung {m}")
            self.js("vorlageImportUebernehmenAktion()")      # direkter Aufruf: ohne Wirkung
            self.ruhig()
            self.pruefe(self.meldung() == m, "direkter Aufruf im Fall K mit Wirkung")
            self.aktion(self.knopf("btn-vi-abbrechen"))
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.vorlage") == self.vi_verwendet,
                        "Abbrechen")
        finally:
            self.export_dialog_entfernen()
        return f"«{soll['name']}» gegen «{self.vi_verwendet}»: Hinweis hervorgehoben, kein Häkchen, keine Schaltfläche " \
               "«Importieren», direkter Aufruf ohne Wirkung, kein Umbenennen"

    def g56_vi_ungueltig(self):
        v2 = dict(self.v.export_daten_vorlage(self.vi_verwendet)[0], format_version=2)
        faelle = [(self.vi_dateien["team"], "Die Datei enthält eine Teamkopie, erwartet wird eine Vorlage.", False),
                  (self.im_datei("vi_kaputt.json", "{ kein json"), "kein gültiges JSON", True),
                  (self.im_datei("vi_version2.json", v2), "Formatversion «2» wird nicht unterstützt", False),
                  (self.im_datei("vi_zu_gross.json", b" " * (1024 * 1024 + 1)), "zu gross", True)]
        try:
            self.waehlen(self.vi_verwendet)
            for datei, erwartet, mit_name in faelle:
                self.vi_starten(datei)
                m = self.meldung()
                texte = [m[1]] + list(m[2])
                self.pruefe("fehler" in m[0] and any(erwartet in t for t in texte) and
                            (Path(datei).name in m[1] or not mit_name), f"{Path(datei).name}: {m}")
                for t in texte:
                    self.pruefe(self.im_ordner not in t and Path(self.im_ordner).name not in t and
                                not re.search(r"[A-Za-z]:[\\/]|\\|\.tmp\b", t), f"Pfad in der Meldung: {t!r}")
                self.pruefe(self.js("document.getElementById('hauptbereich').dataset.vorlage") == self.vi_verwendet,
                            "Vorschau trotz Fehler")
        finally:
            self.export_dialog_entfernen()
        return f"{len(faelle)} Dateien (Teamkopie-Datei, kein JSON, Formatversion 2, > 1 MB): verständliche Meldung " \
               "ohne Pfad, keine Vorschau, Editor bleibt"

    def g58_vi_abbruch(self):
        info = []
        try:
            # Dialog abgebrochen: Vorlagen-Editor und Team-Editor bleiben
            for waehle, merkmal in ((lambda: self.waehlen(self.vi_verwendet), "vorlage"),
                                    (lambda: self.team_waehlen(self.vi_team), "team")):
                waehle()
                vorher = self.js(f"document.getElementById('hauptbereich').dataset.{merkmal}")
                self.vi_starten(None)
                self.pruefe(self.js(f"document.getElementById('hauptbereich').dataset.{merkmal}") == vorher and
                            self.meldung()[1].startswith("Import abgebrochen – es wurde nichts geändert."),
                            f"Dialog abgebrochen ({merkmal})")
            info.append("Dialog")
            # Vorschau «Abbrechen» zurück zur vorherigen Auswahl: keine Auswahl, Team ohne Kopie, Zuweisen-Ansicht
            self.aktion(self.knopf("btn-neu"))
            self.verwerfen()
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "keine_auswahl", "Ausgang")
            self.vi_starten(self.vi_dateien["neu"])
            self.aktion(self.knopf("btn-vi-abbrechen"))
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "keine_auswahl",
                        "Abbrechen ohne vorherige Auswahl")
            self.team_waehlen(self.vi_team_leer)
            self.vi_starten(self.vi_dateien["gleich"])
            self.aktion(self.knopf("btn-vi-abbrechen"))
            self.pruefe(self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                                "document.getElementById('hauptbereich').dataset.team]") ==
                        ["team_leer", str(self.vi_team_leer)], "Abbrechen zurück zum Team ohne Kopie")
            self.waehlen(self.vi_verwendet)
            self.aktion(self.knopf("btn-zuweisen"))
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "zuweisen", "Zuweisen")
            self.vi_starten(self.vi_dateien["neu"])
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zwVorlage") is None and
                        self.js("zustand.zuweisen === null"), "Zuweisen-Zustand nicht aufgeräumt")
            self.aktion(self.knopf("btn-vi-abbrechen"))
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.vorlage") == self.vi_verwendet,
                        "Abbrechen aus Zuweisen zurück zur Vorlage")
            info.append("Vorschau (keine Auswahl, Team ohne Kopie, Zuweisen → Vorlage)")
            # Vorschau verlassen über die Seitenleiste: Zustand aufgeräumt, keine Rückfrage
            self.vi_starten(self.vi_dateien["geaendert"])
            self.vi_haken(True)
            self.team_waehlen(self.vi_team)
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.fall") is None and
                        self.js("zustand.vorlageImport === null"), "Vorschau-Zustand nicht aufgeräumt")
            info.append("Verlassen über die Seitenleiste")
        finally:
            self.export_dialog_entfernen()
        return "Abbruch: " + ", ".join(info) + " – jeweils nichts geändert"

    def g58a_vi_mehrfach(self):
        try:
            self.waehlen(self.vi_verwendet)
            self.export_dialog(self.vi_dateien["geaendert"], verzoegerung=0.6)
            self.js("for (let i = 0; i < 10; i++) document.getElementById('btn-vorlage-import').click()")
            self.ruhig()
            self.pruefe(len(self.export_aufrufe) == 1 and self.vi_ansicht() == ["vorlage_import", "E"],
                        f"{len(self.export_aufrufe)} Dialoge")
            m = self.meldung()
            self.js("for (let i = 0; i < 10; i++) document.getElementById('btn-vi-importieren').click()")   # gesperrt
            self.ruhig()
            self.pruefe(self.meldung() == m, "gesperrtes «Importieren» mit Wirkung")
        finally:
            self.export_dialog_entfernen()
        return "10 Klicks → genau 1 Dialog und 1 Vorschau; gesperrtes «Importieren» ohne Wirkung"

    def g53c_vi_schaltflaeche(self):
        ansichten = []
        try:
            # 1) keine Auswahl
            self.aktion(self.knopf("btn-neu"))
            self.verwerfen()
            ansichten.append(self.vi_knopf_pruefen("keine Auswahl"))
            # 2) leere Vorlagenliste (Antwort von vorlagen_liste im Testprozess ersetzt)
            self.api.vorlagen_liste = lambda *a: {"ok": True, "daten": [], "fehler": None}
            try:
                self.aktion(self.knopf("btn-aktualisieren"))
                self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "leer", "leere Liste")
                ansichten.append(self.vi_knopf_pruefen("leere Vorlagenliste"))
            finally:
                self.api.__dict__.pop("vorlagen_liste", None)
            self.aktion(self.knopf("btn-aktualisieren"))
            # 3) Vorlagen-Editor, 4) neue Vorlage, 5) Team-Editor, 6) Team ohne Kopie, 7) Zuweisen
            self.waehlen(self.vi_verwendet)
            ansichten.append(self.vi_knopf_pruefen("Vorlagen-Editor"))
            self.aktion(self.knopf("btn-neu"))
            ansichten.append(self.vi_knopf_pruefen("neue Vorlage"))
            self.team_waehlen(self.vi_team)
            ansichten.append(self.vi_knopf_pruefen("Team-Editor"))
            # Selbstprüfung der Sichtbarkeitsprüfung (S1–S15) in der laufenden WebView2 (AP7.1)
            ausdruck, erwartet, namen = sichtbarkeit_selbstpruefung()
            ist = self.js(ausdruck)
            abweichend = [f"{n}: {i!r} statt {e!r}" for n, i, e in zip(namen, ist or [], erwartet) if i is not e]
            self.pruefe(isinstance(ist, list) and len(ist) == len(erwartet) and not abweichend,
                        f"Selbstprüfung Sichtbarkeit: {abweichend or ist}")
            # Bildlauf: Seitenleiste künstlich verkürzt und ganz nach unten gescrollt → Schaltfläche ausserhalb;
            # Fokus und scrollIntoView holen sie zurück (Sichtbarkeit mit Rundungstoleranz, SICHTBAR_IM_BEREICH_JS)
            for zurueck in ("focus", "scrollIntoView"):
                lage = self.js("(() => { " + SICHTBAR_IM_BEREICH_JS + " const s = document.querySelector('aside.seite'); "
                               "const k = document.getElementById('btn-vorlage-import'); const dpr = window.devicePixelRatio; "
                               "s.style.maxHeight = '160px'; s.scrollTop = s.scrollHeight; "
                               "const sichtbar = () => sichtbarImBereich(k.getBoundingClientRect(), "
                               "s.getBoundingClientRect(), dpr); "
                               "const vorher = [s.scrollHeight > s.clientHeight, sichtbar()]; "
                               f"if ('{zurueck}' === 'focus') k.focus(); else k.scrollIntoView({{block: 'nearest'}}); "
                               "const r = k.getBoundingClientRect(), rs = s.getBoundingClientRect(); "
                               "const nachher = [sichtbar(), s.scrollTop, dpr, r.top - rs.top, rs.bottom - r.bottom]; "
                               "k.blur(); s.scrollTop = 0; s.style.maxHeight = ''; return vorher.concat(nachher); })()")
                self.pruefe(lage[:3] == [True, False, True], f"Bildlauf ({zurueck}): {lage}")
            self.team_waehlen(self.vi_team_leer)
            ansichten.append(self.vi_knopf_pruefen("Team ohne Kopie"))
            self.waehlen(self.vi_verwendet)
            self.aktion(self.knopf("btn-zuweisen"))
            ansichten.append(self.vi_knopf_pruefen("Zuweisen"))
            # 8) Team-Import-Vorschau, 9) Vorlagen-Import-Vorschau
            self.im_starten(self.vi_team, self.im_datei("vi_team_import.json", self.v.export_daten_team(self.vi_team)[0]))
            self.pruefe(self.js("document.getElementById('hauptbereich').dataset.zustand") == "import", "Team-Import")
            ansichten.append(self.vi_knopf_pruefen("Team-Import-Vorschau"))
            self.vi_starten(self.vi_dateien["neu"])
            ansichten.append(self.vi_knopf_pruefen("Vorlagen-Import-Vorschau"))
            self.pruefe(ansichten == ["keine_auswahl", "leer", "vorlage", "neu", "team", "team_leer", "zuweisen", "import",
                                      "vorlage_import"], f"Ansichten {ansichten}")
            # Belegt-Sperre: während einer laufenden Aktion gesperrt, Mehrfachklicks ohne Wirkung, danach frei
            self.export_dialog(None, verzoegerung=1.0)
            self.js("document.getElementById('btn-vorlage-import').click()")
            gesperrt = self.js("[document.body.dataset.beschaeftigt, document.getElementById('btn-vorlage-import').disabled, "
                               "document.getElementById('btn-neu').disabled]")
            self.js("for (let i = 0; i < 10; i++) document.getElementById('btn-vorlage-import').click()")
            self.ruhig()
            self.pruefe(gesperrt == ["ja", True, True] and len(self.export_aufrufe) == 1 and
                        self.js("document.getElementById('btn-vorlage-import').disabled") is False,
                        f"Belegt-Sperre {gesperrt}, {len(self.export_aufrufe)} Dialoge")
            # Keine Duplikate: erneuter Start und erneutes Einfügen; danach Neuladen der Seite
            anzahl = self.js("start(); vorlageImportKnopfEinfuegen(); vorlageImportKnopfEinfuegen(); "
                             "document.querySelectorAll('#btn-vorlage-import').length")
            self.pruefe(anzahl == 1, f"{anzahl} Schaltflächen nach erneutem Start")
            self.js("window.__vorNeuladen = 1; setTimeout(() => location.reload(), 50); true")
            self.warte("window.__vorNeuladen === undefined && document.body.dataset.bereit === 'ja'", text="Neuladen")
            self.warte("Number(document.body.dataset.antworten) >= 3", text="Daten nach dem Neuladen")
            self.ruhig()
            ansichten.append(self.vi_knopf_pruefen("nach Neuladen"))
            self.pruefe(self.index_hash() == self.vi_index, "index.html verändert")
        finally:
            self.api.__dict__.pop("vorlagen_liste", None)
            self.export_dialog_entfernen()
        return "neun Ansichten (keine Auswahl, leere Liste, Vorlagen-Editor, neue Vorlage, Team-Editor, Team ohne Kopie, " \
               "Zuweisen, Team-Import- und Vorlagen-Import-Vorschau): genau einmal direkt nach «Neu», sichtbar, frei, " \
               "auslösbar; nach Scrollen über Fokus/scrollIntoView sichtbar; Belegt-Sperre (10 Klicks → 1 Dialog); " \
               "kein Duplikat nach erneutem Start und Neuladen; index.html unverändert (SHA-256)"

    def g59_vi_isolation(self):
        try:
            aufrufe = self.schreibschutz_beenden()
            self.pruefe(aufrufe == [], f"schreibende Aufrufe: {aufrufe}")
            self.pruefe(self.db_tabellen() == self.vi_vorher, "Datenbank durch Vorschau/Abbruch verändert")
            self.pruefe(self.team_schnappschuss() == self.vi_teams_vorher, "Teams oder Vorlagen verändert")
            self.pruefe(self.index_hash() == self.vi_index, "index.html verändert")
        finally:
            self.vi_tmp.cleanup()
        return "Einstieg, Vorschau (N, E, K), Fehler, Abbrüche, Neuladen: 0 schreibende API-Aufrufe (auch kein " \
               "import_uebernehmen); alle zehn Teams und alle Vorlagen zeilengleich"

    # ------------------------------------------------------------------ 5d-3b: Vorlagen-Import – Übernahme und Ergebnis

    def vu_aufzeichnen(self):
        """Echte Übernahme; jeder Aufruf von import_uebernehmen wird mit allen Argumenten aufgezeichnet."""
        self.vu_aufrufe = []
        self.vu_antworten = []
        self.vu_verzoegerung = 0.0
        original = self.api.import_uebernehmen

        def aufzeichnen(*a):
            self.vu_aufrufe.append(json.loads(json.dumps(a)))
            if self.vu_verzoegerung:
                time.sleep(self.vu_verzoegerung)
            antwort = original(*a)
            self.vu_antworten.append(antwort)
            return antwort
        self.api.import_uebernehmen = aufzeichnen

    def vu_andere_vorlagen(self, name):
        """Alle Vorlagenzeilen ausser der Vorlage «name» (falls vorhanden)."""
        with self.v.db.verbindung() as con:
            zeile = con.execute("SELECT id FROM mapping_vorlagen WHERE name = ?", (name,)).fetchone()
            vid = zeile[0] if zeile else -1
            return ([tuple(r) for r in con.execute("SELECT * FROM mapping_vorlagen WHERE id != ? ORDER BY id", (vid,))],
                    [tuple(r) for r in con.execute("SELECT * FROM vorlage_eintraege WHERE vorlage_id != ? ORDER BY id",
                                                   (vid,))])

    def vu_isoliert(self, name, text, ablauf, betroffen=()):
        """
        Ablauf ausführen; alle zehn Teamkopien zeilengleich; alle übrigen Vorlagen zeilengleich (name=None: alle).
        Status: Teams in «betroffen» zeigen danach «neue Vorlagenversion» der aktuellen Version von «name»;
        alle übrigen Teams haben unveränderten Status.
        """
        teams_vorher, vorlagen_vorher = self.team_schnappschuss()
        andere_vorher = self.vu_andere_vorlagen(name) if name else None
        status_vorher = self.vu_status()
        ablauf()
        teams_nachher, vorlagen_nachher = self.team_schnappschuss()
        self.pruefe(teams_vorher == teams_nachher, f"{text}: Teamkopien verändert")
        if name:
            self.pruefe(self.vu_andere_vorlagen(name) == andere_vorher, f"{text}: andere Vorlagen verändert")
        else:
            self.pruefe(vorlagen_vorher == vorlagen_nachher, f"{text}: Vorlagen verändert")
        aktuell = self.v.vorlage_laden(name)["version"] if betroffen else None
        for t, s in self.vu_status().items():
            if t in betroffen:
                self.pruefe(s["status"] in ("neue_version", "neue_version_inhalt_gleich") and
                            s["vorlage_version_aktuell"] == aktuell, f"{text}: Status des betroffenen Teams {t} {s}")
            else:
                self.pruefe(s == status_vorher[t], f"{text}: Status des nicht betroffenen Teams {t} verändert")
        self.vu_isolationen.append(text)

    @staticmethod
    def vu_teams_text(teams):
        return ("Team " if len(teams) == 1 else "Teams ") + ", ".join(str(t) for t in teams)

    def vu_status(self):
        return {t["team"]: t["status"] for t in self.v.teams_uebersicht()}

    def vu_ersetzen(self, name, datei, text):
        """Fall E vollständig: Vorschau, Häkchen, Rückfrage OK; prüft Version, Beschreibung, Teams, Aufruf und Meldung."""
        vorher = self.v.vorlage_laden(name)
        self.vi_starten(datei)
        soll, fall = self.vi_vorschau_pruefen(datei)
        self.pruefe(fall == "E" and soll["bestehend"]["version"] == vorher["version"], f"{text}: Fall {fall}")
        self.vi_haken(True)
        anzahl = len(self.vu_aufrufe)
        self.vu_isoliert(name, text, lambda: self.vi_importieren(ok=True), betroffen=vorher["teams"])
        nachher = self.v.vorlage_laden(name)
        inhalt = json.loads(Path(datei).read_text(encoding="utf-8"))
        self.pruefe(self.vu_aufrufe[anzahl:] == [["vorlage", inhalt, None, vorher["version"], True]],
                    f"{text}: Aufruf {self.vu_aufrufe[anzahl:]}")
        self.pruefe(nachher["version"] == vorher["version"] + 1 and nachher["beschreibung"] == vorher["beschreibung"]
                    and self.v.export_daten_vorlage(name)[0]["zuordnungen"] == inhalt["zuordnungen"],
                    f"{text}: Version/Beschreibung/Inhalt")
        status = self.vu_status()                        # Statusprüfung der Teams in vu_isoliert (betroffen/übrige)
        # Gerenderte Teamtabelle (Seitenleiste): Zeile, Symbol «▲», Statustext mit neuer Version und Statusklasse
        soll_text = {"neue_version_inhalt_gleich": f"neue Vorlagenversion v{nachher['version']} (Inhalt gleich)",
                     "neue_version": f"neue Vorlagenversion v{nachher['version']} – Unterschiede können eigene "
                                     "Änderungen enthalten"}
        for t in vorher["teams"]:
            zeile = self.js(f"(() => {{ const tr = document.querySelector('#teams tr[data-team=\"{t}\"]'); if (!tr) "
                            "return null; const z = tr.querySelector('td.status'); return [z.className, "
                            "z.querySelector('.symbol').textContent, z.querySelector('.text').textContent]; })()")
            art = status[t]["status"]
            self.pruefe(zeile == [f"status status-{art}", "▲", soll_text.get(art)] and zeile[2] == status[t]["text"],
                        f"{text}: Teamtabelle Team {t} {zeile} (Status {art})")
        m = self.meldung()
        soll_m = (f"Vorlage «{name}» aus «{Path(datei).name}» ersetzt (Version {nachher['version']}); die Beschreibung "
                  "bleibt erhalten.")
        if vorher["teams"]:
            soll_m += (f" Die Kopien von {self.vu_teams_text(vorher['teams'])} bleiben unverändert und zeigen nun «neue "
                       "Vorlagenversion».")
        self.pruefe("ok" in m[0] and m[1] == soll_m, f"{text}: Meldung {m}")
        self.pruefe(self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                            "document.getElementById('hauptbereich').dataset.vorlage]") == ["vorlage", name],
                    f"{text}: nicht im Vorlagen-Editor")
        version_liste = self.js(f"{self.vorlage_knopf(name)}.querySelector('.version').textContent")
        self.pruefe(version_liste == f"v{nachher['version']}", f"{text}: Liste {version_liste}")
        return vorher, nachher, status

    def g53b_vu_neu(self):
        self.vu_tmp = tempfile.TemporaryDirectory(prefix="ap6_vimport2_")
        self.im_ordner = self.vu_tmp.name
        self.vu_isolationen = []
        self.vu_aufzeichnen()
        export = self.v.export_daten_vorlage(self.vi_verwendet)[0]
        datei = self.im_datei("vu_neu.json", dict(export, name="Neu Import 5d3b"))
        try:
            self.waehlen(self.vi_verwendet)
            self.vi_starten(datei)
            soll, fall = self.vi_vorschau_pruefen(datei)
            self.pruefe(fall == "N", f"Fall {fall}")
            ergebnis = {}

            def importieren():
                ergebnis["rueckfrage"] = self.vi_importieren(ok=True)
            self.vu_isoliert("Neu Import 5d3b", "G53 neue Vorlage", importieren)
            text, zusatz, vorauswahl = ergebnis["rueckfrage"]
            self.pruefe(text == "Datei «vu_neu.json» als Vorlage «Neu Import 5d3b» importieren?" and
                        zusatz == "Es wird eine neue Vorlage angelegt (Version 1, ohne Beschreibung)." and
                        vorauswahl == "dialog-abbrechen", f"Rückfrage {text!r} {zusatz!r} {vorauswahl}")
            inhalt = json.loads(Path(datei).read_text(encoding="utf-8"))
            self.pruefe(self.vu_aufrufe == [["vorlage", inhalt, None, 0, False]], f"Aufruf {self.vu_aufrufe}")
            neu_v = self.v.vorlage_laden("Neu Import 5d3b")
            self.pruefe(neu_v["version"] == 1 and neu_v["beschreibung"] is None and neu_v["teams"] == [] and
                        self.v.export_daten_vorlage("Neu Import 5d3b")[0]["zuordnungen"] == inhalt["zuordnungen"],
                        f"neue Vorlage {neu_v['version']} {neu_v['beschreibung']!r}")
            m = self.meldung()
            self.pruefe("ok" in m[0] and m[1] == "Datei «vu_neu.json» als neue Vorlage «Neu Import 5d3b» importiert "
                                                 "(Version 1, ohne Beschreibung).", f"Meldung {m}")
            self.pruefe(self.js("[document.getElementById('hauptbereich').dataset.zustand, "
                                "document.getElementById('hauptbereich').dataset.vorlage, "
                                "document.getElementById('ed-beschreibung').value]") == ["vorlage", "Neu Import 5d3b", ""],
                        "nicht im Vorlagen-Editor der neuen Vorlage")
            self.pruefe(self.js(f"!!{self.vorlage_knopf('Neu Import 5d3b')}"), "neue Vorlage fehlt in der Liste")
        finally:
            self.export_dialog_entfernen()
        return "Fall N: Rückfrage (Abbrechen vorausgewählt) → genau 1 Aufruf [vorlage, Dateiinhalt unverändert, null, " \
               "0, false]; Version 1, ohne Beschreibung, in der Liste, Vorlagen-Editor geöffnet; Teams und übrige " \
               "Vorlagen zeilengleich"

    def g54b_vu_gleich(self):
        liste = {v["name"]: v for v in self.v.vorlagen_liste()}
        name = "Gleich" if liste.get("Gleich", {}).get("teams") else self.vi_verwendet
        datei = self.im_datei("vu_gleich.json", self.v.export_daten_vorlage(name)[0])
        try:
            soll = self.v.import_lesen(datei, "vorlage")
            self.pruefe(soll["unterschiede"]["inhalt_gleich"], "Testdaten: Inhalt nicht gleich")
            vorher, nachher, status = self.vu_ersetzen(name, datei, "G54b Inhalt gleich")
        finally:
            self.export_dialog_entfernen()
        return f"«{name}» mit gleichem Inhalt: Version {vorher['version']} → {nachher['version']}, Beschreibung " \
               f"{vorher['beschreibung']!r} bleibt, Teams {vorher['teams']} danach " + \
               ", ".join(status[t]["text"] for t in vorher["teams"])

    def g54_vu_ersetzen(self):
        name = self.vi_verwendet
        # Testdaten (Backend, vor dem Schnappschuss; vorgesehener Weg wie teamdaten_anlegen): genau zwei Teams
        # verwenden die Vorlage – eines mit unveränderter Kopie, eines mit eigenen Änderungen
        bisher = self.v.vorlage_laden(name)["teams"]
        self.pruefe(len(bisher) == 1, f"Testdaten: Teams {bisher}")
        unveraendert = bisher[0]
        k = self.v.team_mapping_laden(unveraendert)
        self.v.team_mapping_loeschen(unveraendert, k["version"])
        self.zuweisen(name, unveraendert)
        frei = [t["team"] for t in self.v.teams_uebersicht() if not t["mapping"]]
        if not frei:                                       # wie in G53: ein Team ohne Kopie bereitstellen
            k7 = self.v.team_mapping_laden(7)
            self.v.team_mapping_loeschen(7, k7["version"])
            frei = [7]
        eigen = frei[0]
        self.zuweisen(name, eigen)
        z = self.v.team_mapping_laden(eigen)["zuordnungen"]
        self.kopie_aendern(eigen, [dict(z[0], topic="G54/eigen")] + z[1:])
        self.aktion(self.knopf("btn-aktualisieren"))
        status_vorher = self.vu_status()
        self.pruefe(sorted(self.v.vorlage_laden(name)["teams"]) == sorted([unveraendert, eigen]) and
                    status_vorher[unveraendert]["status"] == "entspricht_vorlage" and
                    status_vorher[eigen]["status"] == "eigene_aenderungen", f"Testdaten Status {status_vorher}")
        export = self.v.export_daten_vorlage(name)[0]
        export["zuordnungen"][0]["gruppenadresse"] = "7/7/202"
        datei = self.im_datei("vu_geaendert.json", export)
        try:
            vorher, nachher, status = self.vu_ersetzen(name, datei, "G54 Ersetzen mit Unterschieden, zwei Teams")
            self.pruefe(sorted(vorher["teams"]) == sorted([unveraendert, eigen]), f"Teams {vorher['teams']}")
            for t in (unveraendert, eigen):
                self.pruefe(status[t]["status"] == "neue_version" and status[t]["vorlage_version_aktuell"] ==
                            nachher["version"], f"Team {t}: {status[t]}")
            uebrige = [t for t in status if t not in (unveraendert, eigen)]
            self.pruefe(len(uebrige) == 8 and all(status[t] == status_vorher[t] for t in uebrige), "übrige Teams")
        finally:
            self.export_dialog_entfernen()
        werte = "; ".join(f"Team {t}: {status_vorher[t]['text']} → {status[t]['text']}" for t in (unveraendert, eigen))
        return f"«{name}» mit Unterschieden: Version {vorher['version']} → {nachher['version']}, Inhalt = Datei, " \
               f"Beschreibung bleibt; zwei betroffene Teams ({werte}); beide Teamkopien zeilengleich; Teamtabelle zeigt " \
               "je «▲» und den Statustext mit der neuen Version; übrige acht Teams mit unverändertem Status"

    def g54a_vu_ohne_teams(self):
        datei = self.im_datei("vu_ohne_teams.json", self.v.export_daten_vorlage(self.vi_unbenutzt)[0])
        try:
            vorher, nachher, _ = self.vu_ersetzen(self.vi_unbenutzt, datei, "G54a ohne Teams")
            self.pruefe(vorher["teams"] == [], "Testdaten: Teams vorhanden")
        finally:
            self.export_dialog_entfernen()
        return f"«{self.vi_unbenutzt}» (von keinem Team verwendet): Version {vorher['version']} → {nachher['version']}, " \
               "Meldung ohne Teamhinweis"

    def g57_vu_konflikt(self):
        name = self.vi_unbenutzt
        datei = self.im_datei("vu_konflikt.json", self.v.export_daten_vorlage(name)[0])
        try:
            self.vi_starten(datei)
            soll, fall = self.vi_vorschau_pruefen(datei)
            self.pruefe(fall == "E", f"Fall {fall}")
            fremd = self.v.vorlage_laden(name)                   # Fremdänderung nach der Vorschau (zweites Fenster)
            self.v.vorlage_speichern({"name": name, "zuordnungen": fremd["zuordnungen"]}, "Fremdänderung 5d3b",
                                     fremd["version"])
            fremdstand = self.vorlage_inhalt(name)
            self.vi_haken(True)
            anzahl = len(self.vu_aufrufe)
            self.vu_isoliert(None, "G57 Versionskonflikt", lambda: self.vi_importieren(ok=True))
            self.pruefe(len(self.vu_aufrufe) == anzahl + 1 and self.vorlage_inhalt(name) == fremdstand,
                        "Fremdstand überschrieben")
            m = self.meldung()
            self.pruefe("fehler" in m[0] and "inzwischen geändert" in m[1], f"Meldung {m}")
            fehler = self.js("document.getElementById('vi-fehler').hidden ? null : "
                             "document.getElementById('vi-fehler').textContent")
            self.pruefe(fehler is not None and fehler.startswith("Import fehlgeschlagen: ") and
                        "Die Vorlage wurde seit der Vorschau geändert. Es wurde nichts gespeichert." in fehler,
                        f"Fehlerkasten {fehler!r}")
            verbraucht = "✗ Diese Vorschau ist nach dem Fehler nicht mehr verwendbar – bitte die Datei erneut wählen."
            self.pruefe(self.vi_knopf() == [True, "ja", verbraucht] and self.vi_ansicht() == ["vorlage_import", "E"] and
                        self.js("document.getElementById('btn-vi-erneut').hidden") is False, f"verbraucht {self.vi_knopf()}")
            # keine Wiederholung mit denselben Daten: Häkchen neu setzen, Schaltfläche und direkter Aufruf ohne Wirkung
            self.vi_haken(False)
            self.vi_haken(True)
            self.js("document.getElementById('btn-vi-importieren').click(); vorlageImportUebernehmenAktion()")
            self.ruhig()
            self.pruefe(self.vi_knopf()[:2] == [True, "ja"] and len(self.vu_aufrufe) == anzahl + 1 and
                        not self.dialog_offen(), "zweiter Versuch mit derselben Vorschau möglich")
            # «Datei erneut wählen …» → neue Vorschau mit der neuen Version, ohne Häkchen, nicht verbraucht
            self.export_dialog(datei)
            self.aktion(self.knopf("btn-vi-erneut"))
            soll, fall = self.vi_vorschau_pruefen(datei)
            self.pruefe(fall == "E" and soll["bestehend"]["version"] == fremdstand["version"] and
                        self.js("document.getElementById('vi-fehler').hidden") is True and
                        self.js("document.getElementById('btn-vi-erneut').hidden") is True, "neue Vorschau")
            self.aktion(self.knopf("btn-vi-abbrechen"))
        finally:
            self.export_dialog_entfernen()
        return f"«{name}» nach der Vorschau anderswo gespeichert → versionskonflikt, Fremdstand v{fremdstand['version']} " \
               "bleibt, Teams und Vorlagen zeilengleich; Vorschau verbraucht (gesperrt, auch nach neuem Häkchen und bei " \
               "direktem Aufruf kein zweiter Aufruf); «Datei erneut wählen …» → neue Vorschau mit neuer Version"

    def g58_vu_abbruch(self):
        datei = self.im_datei("vu_abbruch.json", self.v.export_daten_vorlage(self.vi_verwendet)[0])
        try:
            self.vi_starten(datei)
            self.vi_vorschau_pruefen(datei)
            self.vi_haken(True)
            vorher = self.db_tabellen()
            anzahl = len(self.vu_aufrufe)
            text, _, vorauswahl = self.vi_importieren(ok=False)
            self.pruefe(len(self.vu_aufrufe) == anzahl and self.db_tabellen() == vorher and vorauswahl == "dialog-abbrechen",
                        "Abbrechen der Rückfrage mit Wirkung")
            self.pruefe(self.meldung()[1] == "Import abgebrochen – es wurde nichts gespeichert; die Vorschau bleibt." and
                        self.vi_knopf() == [False, "nein", "✓ Alle nötigen Bestätigungen gesetzt."], "Vorschau nicht nutzbar")
            self.aktion(self.knopf("btn-vi-abbrechen"))
            self.pruefe(len(self.vu_aufrufe) == anzahl and self.db_tabellen() == vorher, "Abbrechen der Vorschau")
        finally:
            self.export_dialog_entfernen()
        return "Abschlussrückfrage abgebrochen (Abbrechen vorausgewählt): kein Aufruf, Datenbank gleich, Vorschau " \
               "bleibt nutzbar; danach Vorschau abgebrochen"

    def g58a_vu_mehrfach(self):
        name = "Neu Import 5d3b"
        datei = self.im_datei("vu_mehrfach.json", self.v.export_daten_vorlage(name)[0])
        try:
            version = self.v.vorlage_laden(name)["version"]
            self.vi_starten(datei)
            self.vi_vorschau_pruefen(datei)
            self.vi_haken(True)
            anzahl = len(self.vu_aufrufe)
            self.vu_verzoegerung = 0.6

            def mehrfach():
                self.js("for (let i = 0; i < 10; i++) document.getElementById('btn-vi-importieren').click()")
                self.warte("document.getElementById('dialog').open", text="Abschlussrückfrage")
                self.js("for (let i = 0; i < 10; i++) document.getElementById('btn-vi-importieren').click()")
                self.js("document.getElementById('dialog-ok').click()")
                self.js("for (let i = 0; i < 10; i++) { const b = document.getElementById('btn-vi-importieren'); "
                        "if (b) b.click(); }")
                self.ruhig()
            self.vu_isoliert(name, "G58a Mehrfachklicks", mehrfach)
        finally:
            self.vu_verzoegerung = 0.0
            self.export_dialog_entfernen()
        self.pruefe(len(self.vu_aufrufe) == anzahl + 1 and self.v.vorlage_laden(name)["version"] == version + 1,
                    f"{len(self.vu_aufrufe) - anzahl} Aufrufe")
        return "30 Klicks vor, während und nach der Rückfrage → genau 1 Aufruf von import_uebernehmen, Version +1"

    def g59b_vu_isolation(self):
        try:
            self.pruefe(len(self.vu_isolationen) == 6, f"{len(self.vu_isolationen)} Isolationsprüfungen")
            self.pruefe(self.index_hash() == self.vi_index, "index.html verändert")
        finally:
            self.api.__dict__.pop("import_uebernehmen", None)
            self.vu_tmp.cleanup()
        return f"{len(self.vu_isolationen)} Übernahmen bzw. Versuche je mit Schnappschuss: alle zehn Teamkopien " \
               "zeilengleich, übrige Vorlagen zeilengleich (" + ", ".join(self.vu_isolationen) + ")"

    # ------------------------------------------------------------------ 5d-3c: Konflikt- und Grenzfälle

    VC_VERBRAUCHT = "✗ Diese Vorschau ist nach dem Fehler nicht mehr verwendbar – bitte die Datei erneut wählen."

    def vc_fehler_abwarten(self, text):
        """
        «Importieren» → Abschlussrückfrage OK. Die Fehleranzeige wird künstlich verlängert (teams_uebersicht beim
        Neuladen der Listen um 1 s verzögert); während dieser Zeit darf die Belegt-Sperre nie aufgehoben sein, solange
        der Fehlerkasten noch nicht angezeigt ist (E-5d2-3).
        """
        original = self.api.teams_uebersicht
        verzoegern = {"an": True}

        def langsam(*a):
            if verzoegern["an"]:
                verzoegern["an"] = False
                time.sleep(1.0)
            return original(*a)
        self.aktion(self.knopf("btn-vi-importieren"))
        self.pruefe(self.dialog_offen(), f"{text}: keine Abschlussrückfrage")
        self.api.teams_uebersicht = langsam
        verlauf = []
        try:
            self.js("document.getElementById('dialog-ok').click()")
            ende = time.time() + 2.5
            while time.time() < ende:
                verlauf.append(tuple(self.js("[document.body.dataset.beschaeftigt, "
                                             "document.getElementById('vi-fehler').hidden]")))
                time.sleep(0.1)
            self.ruhig()
        finally:
            self.api.__dict__.pop("teams_uebersicht", None)
        frei_vorher = sum(1 for belegt, verborgen in verlauf if belegt == "nein" and verborgen)
        gesperrt = sum(1 for belegt, verborgen in verlauf if belegt == "ja" and verborgen)
        self.pruefe(frei_vorher == 0 and gesperrt > 0 and verlauf[-1] == ("nein", False),
                    f"{text}: Belegt-Sperre vor Abschluss der Fehleranzeige aufgehoben: {verlauf}")
        return gesperrt

    def vc_verbraucht_pruefen(self, text, hinweis):
        """Nach einem Fehler: Meldung, Fehlerkasten, Vorschau verbraucht, kein zweiter Versuch mit denselben Daten."""
        m = self.meldung()
        fehler = self.js("document.getElementById('vi-fehler').hidden ? null : "
                         "document.getElementById('vi-fehler').textContent")
        self.pruefe("fehler" in m[0] and fehler is not None and fehler.startswith("Import fehlgeschlagen: ") and
                    hinweis in fehler, f"{text}: Meldung {m} / Fehlerkasten {fehler!r}")
        self.pruefe(self.vi_knopf() == [True, "ja", self.VC_VERBRAUCHT] and self.vi_ansicht()[0] == "vorlage_import" and
                    self.js("document.getElementById('btn-vi-erneut').hidden") is False, f"{text}: {self.vi_knopf()}")
        anzahl = len(self.vu_aufrufe)
        if self.js("document.querySelector('#vi-bestaetigungen [data-bestaetigung]') !== null"):
            self.vi_haken(False)
            self.vi_haken(True)
        self.js("document.getElementById('btn-vi-importieren').click(); vorlageImportUebernehmenAktion()")
        self.ruhig()
        self.pruefe(len(self.vu_aufrufe) == anzahl and not self.dialog_offen() and self.vi_knopf()[:2] == [True, "ja"],
                    f"{text}: zweiter Versuch mit derselben Vorschau möglich")

    def g57a_vc_angelegt(self):
        self.vc_tmp = tempfile.TemporaryDirectory(prefix="ap6_vimport3_")
        self.im_ordner = self.vc_tmp.name
        self.vu_isolationen = []
        self.vu_aufzeichnen()
        name = "Angelegt G57a"
        datei = self.im_datei("vc_angelegt.json", dict(self.v.export_daten_vorlage(self.vi_verwendet)[0], name=name))
        ergebnis = {}
        try:
            self.waehlen(self.vi_verwendet)
            self.vi_starten(datei)
            soll, fall = self.vi_vorschau_pruefen(datei)
            self.pruefe(fall == "N", f"Fall {fall}")
            # nach der Vorschau in einem zweiten Fenster angelegt (anderer Inhalt, mit Beschreibung)
            self.v.vorlage_speichern({"name": name, "zuordnungen": [zuordnung(1, "G57a")]}, "zweites Fenster", 0)
            fremdstand = self.vorlage_inhalt(name)
            anzahl = len(self.vu_aufrufe)
            self.vu_isoliert(None, "G57a nach der Vorschau angelegt",
                             lambda: ergebnis.update(gesperrt=self.vc_fehler_abwarten("G57a")))
            inhalt = json.loads(Path(datei).read_text(encoding="utf-8"))
            a = self.vu_antworten[anzahl:]
            self.pruefe(self.vu_aufrufe[anzahl:] == [["vorlage", inhalt, None, 0, False]] and len(a) == 1 and
                        a[0]["ok"] is False and a[0]["daten"]["art"] == "bestaetigung" and
                        a[0]["daten"]["grund"] == "ersetzen" and "existiert bereits" in a[0]["fehler"], f"Antwort {a}")
            self.pruefe(self.vorlage_inhalt(name) == fremdstand, "zwischenzeitlich angelegte Vorlage verändert")
            self.vc_verbraucht_pruefen("G57a", "Inzwischen gibt es eine Vorlage mit diesem Namen")
            self.export_dialog(datei)                            # «Datei erneut wählen …» → Fall E, aktuelle Version
            self.aktion(self.knopf("btn-vi-erneut"))
            soll, fall = self.vi_vorschau_pruefen(datei)
            self.pruefe(fall == "E" and soll["bestehend"]["version"] == fremdstand["version"] and
                        self.js("document.getElementById('vi-fehler').hidden") is True, f"neue Vorschau {fall}")
            self.aktion(self.knopf("btn-vi-abbrechen"))
            self.pruefe(self.vorlage_inhalt(name) == fremdstand, "Vorlage nach neuer Vorschau verändert")
        finally:
            self.export_dialog_entfernen()
        return f"Fall N, danach «{name}» in einem zweiten Fenster angelegt → bestaetigung (grund ersetzen), nichts " \
               f"überschrieben; Fehleranzeige abgewartet ({ergebnis.get('gesperrt')} Messungen gesperrt, 0 frei vor der " \
               "Anzeige); Vorschau verbraucht, kein zweiter Aufruf; «Datei erneut wählen …» → Fall E mit Version " \
               f"{fremdstand['version']}; Teams und Vorlagen zeilengleich"

    def g57b_vc_geloescht(self):
        name = "Geloescht G57b"
        self.v.vorlage_speichern({"name": name, "zuordnungen": [zuordnung(1, "G57b")]}, "wird gelöscht", 0)  # Testdaten
        datei = self.im_datei("vc_geloescht.json", self.v.export_daten_vorlage(name)[0])
        self.aktion(self.knopf("btn-aktualisieren"))
        try:
            self.vi_starten(datei)
            soll, fall = self.vi_vorschau_pruefen(datei)
            self.pruefe(fall == "E" and soll["bestehend"]["teams"] == [], f"Fall {fall}")
            stand = self.v.vorlage_laden(name)                   # nach der Vorschau in einem zweiten Fenster gelöscht
            self.v.vorlage_loeschen(name, stand["version"])
            self.vi_haken(True)
            anzahl = len(self.vu_aufrufe)
            self.vu_isoliert(None, "G57b nach der Vorschau gelöscht", lambda: self.vi_importieren(ok=True))
            inhalt = json.loads(Path(datei).read_text(encoding="utf-8"))
            a = self.vu_antworten[anzahl:]
            self.pruefe(self.vu_aufrufe[anzahl:] == [["vorlage", inhalt, None, stand["version"], True]] and len(a) == 1 and
                        a[0]["ok"] is False and a[0]["daten"]["art"] == "datenbank" and
                        "existiert nicht (mehr)" in a[0]["fehler"], f"Antwort {a}")
            self.pruefe(name not in [v["name"] for v in self.v.vorlagen_liste()], "gelöschte Vorlage wieder angelegt")
            self.vc_verbraucht_pruefen("G57b", "Die Vorlage konnte nicht gespeichert werden")
            self.export_dialog(datei)                            # «Datei erneut wählen …» → Fall N
            self.aktion(self.knopf("btn-vi-erneut"))
            soll, fall = self.vi_vorschau_pruefen(datei)
            self.pruefe(fall == "N" and soll["bestehend"] is None, f"neue Vorschau {fall}")
            self.aktion(self.knopf("btn-vi-abbrechen"))
        finally:
            self.export_dialog_entfernen()
        return f"Fall E, danach «{name}» in einem zweiten Fenster gelöscht → datenbank («existiert nicht (mehr)»), " \
               "nichts gespeichert (Vorlage nicht wieder angelegt); Vorschau verbraucht, kein zweiter Aufruf; «Datei " \
               "erneut wählen …» → Fall N; Teams und Vorlagen zeilengleich (Zeitfenster A6 nicht nachgestellt)"

    def g59a_vc_restrisiko_a5(self):
        """
        G59a (Dokumentation, direkter API-Aufruf AUSSERHALB der GUI): Python bestimmt den Namen aus den übergebenen
        Daten. Restrisiko A5 wird hier ausdrücklich gezeigt, nicht verhindert (keine API-Änderung).
        """
        quelle, ziel, anders = "Quelle G59a", "Ziel G59a", "Anders G59a"
        self.v.vorlage_speichern({"name": quelle, "zuordnungen": [zuordnung(1, "Quelle")]}, "Quelle", 0)   # Testdaten
        self.v.vorlage_speichern({"name": ziel, "zuordnungen": [zuordnung(1, "Ziel")]}, "Ziel", 0)
        vorschau = self.v.import_lesen(self.im_datei("vc_quelle.json", self.v.export_daten_vorlage(quelle)[0]), "vorlage")
        version = vorschau["bestehend"]["version"]
        self.pruefe(vorschau["bestaetigungen"] == ["ersetzen"] and version == self.v.vorlage_laden(ziel)["version"],
                    "Testdaten")
        quelle_vorher = self.vorlage_inhalt(quelle)
        ergebnis = {}

        def mit_name(neuer_name):
            d = json.loads(json.dumps(vorschau["daten"]))
            d["name"] = neuer_name
            return d
        # a) wie die GUI im Fall E (Version aus der Vorschau, «ersetzen»), aber mit unbekanntem Namen → abgelehnt
        self.vu_isoliert(None, "G59a a) unbekannter Name, Version aus der Vorschau", lambda: ergebnis.update(
            a=self.api.import_uebernehmen("vorlage", mit_name(anders), None, version, True)))
        self.pruefe(ergebnis["a"]["ok"] is False and ergebnis["a"]["daten"]["art"] == "datenbank" and
                    "existiert nicht (mehr)" in ergebnis["a"]["fehler"], f"a) {ergebnis['a']}")
        # b) direkter Aufruf mit Version 0 → Python legt eine ANDERE Vorlage mit dem veränderten Namen an
        self.vu_isoliert(anders, "G59a b) veränderter Name als neue Vorlage", lambda: ergebnis.update(
            b=self.api.import_uebernehmen("vorlage", mit_name(anders), None, 0, False)))
        b = self.v.vorlage_laden(anders)
        self.pruefe(ergebnis["b"]["ok"] is True and ergebnis["b"]["daten"]["name"] == anders and b["version"] == 1 and
                    b["zuordnungen"] == quelle_vorher["zuordnungen"], f"b) {ergebnis['b']}")
        # c) Name einer anderen bestehenden Vorlage mit zufällig gleicher Version und «ersetzen» → diese wird ersetzt
        ziel_vorher = self.vorlage_inhalt(ziel)
        self.vu_isoliert(ziel, "G59a c) Name einer anderen Vorlage", lambda: ergebnis.update(
            c=self.api.import_uebernehmen("vorlage", mit_name(ziel), None, version, True)))
        z = self.vorlage_inhalt(ziel)
        self.pruefe(ergebnis["c"]["ok"] is True and z["version"] == ziel_vorher["version"] + 1 and
                    z["zuordnungen"] == quelle_vorher["zuordnungen"] and z["beschreibung"] == "Ziel", f"c) {ergebnis['c']}")
        self.pruefe(self.vorlage_inhalt(quelle) == quelle_vorher, "Ausgangsvorlage verändert")
        return f"direkt über die API (nicht über die GUI), Vorschau von «{quelle}» v{version}: a) veränderter, " \
               "unbekannter Name mit Version und «ersetzen» aus der Vorschau → abgelehnt (datenbank); RESTRISIKO A5 " \
               f"bestätigt: b) mit Version 0 legt Python «{anders}» neu an; c) mit dem Namen «{ziel}» (zufällig gleiche " \
               f"Version) wird diese Vorlage ersetzt (v{z['version']}, Beschreibung bleibt); «{quelle}» unverändert; " \
               "Teams und übrige Vorlagen zeilengleich"

    def g56a_vc_grenzen(self):
        """500/501 beim Vorlagen-Import mit einer BESTEHENDEN Vorlage (Lücke: bisher nur ohne bestehende Vorlage)."""
        name = "Neu Import 5d3b"
        basis = self.v.export_daten_vorlage(name)[0]
        f500 = self.im_datei("vc_500.json", dict(basis, zuordnungen=self.gg_zuordnungen(500)))
        f501 = self.im_datei("vc_501.json", dict(basis, zuordnungen=self.gg_zuordnungen(501)))
        try:
            self.waehlen(name)
            vorher = self.vorlage_inhalt(name)
            self.vu_isoliert(None, "G56a 501 beim Lesen", lambda: self.vi_starten(f501))   # keine Vorschau
            m = self.meldung()
            self.pruefe("fehler" in m[0] and "Zu viele Zuordnungen (501, höchstens 500)." in [m[1]] + list(m[2]) and
                        self.js("document.getElementById('hauptbereich').dataset.vorlage") == name, f"501: {m}")
            self.gg_ohne_pfad([m[1]] + list(m[2]))
            d501 = json.loads(Path(f501).read_text(encoding="utf-8"))
            ergebnis = {}
            self.vu_isoliert(None, "G56a 501 beim Übernehmen", lambda: ergebnis.update(
                r=self.api.import_uebernehmen("vorlage", d501, None, vorher["version"], True)))
            r = ergebnis["r"]
            self.pruefe(r["ok"] is False and r["daten"]["art"] == "validierung" and
                        r["daten"]["fehlerliste"] == ["Zu viele Zuordnungen (501, höchstens 500)."], f"501 Übernahme {r}")
            self.pruefe(self.vorlage_inhalt(name) == vorher, "bestehende Vorlage nach Ablehnung verändert")
            _, nachher, _ = self.vu_ersetzen(name, f500, "G56a 500 ersetzt")
            self.pruefe(nachher["version"] == vorher["version"] + 1 and len(nachher["zuordnungen"]) == 500,
                        f"500: v{nachher['version']}, {len(nachher['zuordnungen'])} Zuordnungen")
        finally:
            self.export_dialog_entfernen()
        return f"«{name}» (bestehend): 501 beim Lesen abgelehnt (keine Vorschau, ohne Pfad) und beim Übernehmen über " \
               "die API abgelehnt (validierung) – Vorlage jeweils unverändert; 500: Vorschau «500 Zuordnungen», " \
               f"ersetzt v{vorher['version']} → v{nachher['version']}"

    def g59c_vc_isolation(self):
        try:
            self.pruefe(len(self.vu_isolationen) == 8, f"{len(self.vu_isolationen)} Isolationsprüfungen")
            self.pruefe(self.index_hash() == self.vi_index, "index.html verändert")
        finally:
            self.api.__dict__.pop("import_uebernehmen", None)
            self.vc_tmp.cleanup()
        return f"{len(self.vu_isolationen)} Versuche bzw. Übernahmen je mit Schnappschuss und Statusvergleich: alle " \
               "zehn Teamkopien zeilengleich, übrige Vorlagen zeilengleich, Status aller Teams unverändert (" + \
               ", ".join(self.vu_isolationen) + ")"

    def g17_schliessschutz(self):
        self.waehlen("Neu A")
        self.zeile_fuellen(0, bezeichnung="vor dem Schliessen")
        texte = schliessen_mit_antwort(ok=False)
        self.pruefe(any(app.SCHLIESSEN_TEXT == t for t in texte), f"Rückfragetext {texte}")
        time.sleep(1.0)
        self.pruefe(hauptfenster() is not None, "Fenster trotz Abbrechen geschlossen")
        self.pruefe(self.js("1 + 1") == 2 and self.editor_zeilen()[0]["bezeichnung"] == "vor dem Schliessen",
                    "nach Abbrechen nicht bedienbar oder Inhalt verloren")
        return "native Rückfrage mit deutschem Text; Abbrechen lässt Fenster und Editorinhalt bestehen"

    # ------------------------------------------------------------------ Ablauf

    # --- AP8: Reiter «Zustände» (GZ1–GZ6) ---

    def zst_monitor(self):
        return self.api._monitor

    def zst_verbinden(self):
        """Monitor des Fensters ohne Broker «verbinden» (Fake-Client); gibt den Client zurück."""
        m = self.zst_monitor()
        m.konfigurieren({"host": "broker.gz", "port": 1883, "basis": ZST_BASIS})
        c = FakeMqttClient.instanzen[-1]
        c.verbinde()
        return c

    @staticmethod
    def zst_topic(team, rel):
        return f"{ZST_BASIS}/team{team}/{rel}/status"

    @staticmethod
    def zst_bridge(team):
        return f"{ZST_BASIS}/team{team}/bridge/status"

    def zst_reiter(self, name):
        self.js(f"document.getElementById('reiter-{name}').click()")
        self.warte(f"document.body.dataset.bereich === '{name}'", 10, f"Reiter {name}")

    def zst_team(self, nr):
        self.js(f"(() => {{ const s = document.getElementById('zst-team'); s.value = '{nr}'; "
                "s.dispatchEvent(new Event('change')); })()")
        self.warte(f"document.body.dataset.zustaendeTeam === '{nr}'", 10, f"Zustände Team {nr}")

    def zst_zeilen(self, tabelle="zst-tabelle"):
        return self.js(f"[...document.querySelectorAll('#{tabelle} tbody tr:not(.leer-zeile)')]"
                       ".map(tr => [...tr.cells].map(td => td.textContent))")

    def zst_warte_zeile(self, topic, bedingung_js, text, tabelle="zst-tabelle"):
        """Wartet, bis die Zeile mit data-topic die Bedingung (Variable z = Zeile) erfüllt."""
        self.warte(f"(() => {{ const z = [...document.querySelectorAll('#{tabelle} tbody tr')]"
                   f".find(tr => tr.dataset.topic === {json.dumps(topic)}); return !!z && ({bedingung_js}); }})()",
                   10, text)

    def zst_mapping(self):
        """Team-Mapping für ZST_TEAM über die zweite Verwaltung (die API gleicht beim Abruf ab, 2.7 Punkt 3)."""
        z = [dict(zuordnung(1, "Licht"), bezeichnung="Büro Status", topic="Licht/Buero", gruppenadresse="4/1/1",
                  richtung="knx_zu_mqtt"),
             dict(zuordnung(2, "Licht"), bezeichnung="Flur Status", topic="Licht/Flur", gruppenadresse="4/1/2",
                  richtung="bidirektional"),
             dict(zuordnung(3, "Licht"), bezeichnung="Keller schalten", topic="Licht/Keller",
                  gruppenadresse="4/1/3", richtung="mqtt_zu_knx")]
        try:
            version = self.v.team_mapping_laden(ZST_TEAM)["version"]
        except Exception:
            version = 0
        self.v.team_mapping_speichern(ZST_TEAM, {"name": "GZ Licht", "zuordnungen": z}, version)

    def zst_bereit(self):
        """Reiter «Zustände» mit ZST_TEAM (unabhängig vom Ausgang des vorherigen Falls)."""
        if self.js("document.body.dataset.bereich") != "zustaende":
            self.zst_reiter("zustaende")
        self.zst_team(ZST_TEAM)

    def gz1_reiter(self):
        self.warte("!document.getElementById('reiter-zustaende').disabled", 10, "Reiter «Zustände» aktiv")
        sichtbar = ("(() => { const s = (q) => getComputedStyle(document.querySelector(q)).display !== 'none'; "
                    "return [s('#hauptbereich'), s('#bereich-simulatoren'), s('#bereich-monitor'), "
                    "s('#bereich-zustaende')]; })()")
        soll = {"zustaende": [False, False, False, True], "monitor": [False, False, True, False],
                "simulatoren": [False, True, False, False], "mappings": [True, False, False, False]}
        for name in ("zustaende", "monitor", "zustaende", "simulatoren", "mappings"):
            self.zst_reiter(name)
            self.pruefe(self.js(sichtbar) == soll[name], f"Sichtbarkeit bei «{name}»: {self.js(sichtbar)}")
            aktiv = self.js("[...document.querySelectorAll('.kopf nav .reiter.aktiv')].map(r => r.id)")
            self.pruefe(aktiv == [f"reiter-{name}"], f"aktiver Reiter {aktiv}")
        self.zst_reiter("zustaende")
        self.warte("document.getElementById('zst-monitor').textContent.startsWith('aus')", 10, "Monitor «aus»")
        self.pruefe(self.js("document.getElementById('zst-bridge').textContent").startswith("○ unbekannt"),
                    "Bridge nicht «unbekannt»")
        self.zst_reiter("mappings")
        return "Reiter aktiv; vier Bereiche einzeln sichtbar; Monitor «aus», Bridge «unbekannt»"

    def gz2_teamauswahl(self):
        self.zst_mapping()
        c = self.zst_verbinden()
        c.sende(self.zst_bridge(2), "online", retain=True)
        c.sende(self.zst_topic(2, "Fremd/T2"), "ON", retain=True)
        c.sende(self.zst_topic(ZST_TEAM, "Licht/Buero"), "ON", retain=True)
        self.zst_reiter("zustaende")
        self.warte("document.getElementById('zst-team').options.length === 10", 10, "zehn Teams")
        self.warte("document.getElementById('zst-team').options[1].textContent.includes('Bridge online')", 10,
                   "Team 2 «Bridge online» in der Auswahl")
        self.zst_team(ZST_TEAM)
        self.zst_warte_zeile("Licht/Buero", "z.cells[3].textContent === 'ON'", "Wert Büro")
        zeilen = self.zst_zeilen()
        self.pruefe([z[:3] for z in zeilen] == [["Büro Status", "4/1/1", "1.001"], ["Flur Status", "4/1/2", "1.001"]],
                    f"Zuordnungen {zeilen}")
        self.pruefe(zeilen[1][3] == "–" and "kein Wert" in zeilen[1][6], f"Flur ohne Wert: {zeilen[1]}")
        self.pruefe(self.js("document.getElementById('zst-mapping').textContent").startswith("«GZ Licht», Version"),
                    "Team-Mapping in der Kopfzeile")
        self.pruefe("Fremd/T2" not in self.js("document.getElementById('bereich-zustaende').textContent"),
                    "Topic von Team 2 bei Team 8 sichtbar")
        try:                                             # Team 2 kann aus früheren Fällen ein Mapping haben
            self.v.team_mapping_laden(2)
            grund = "nicht im Team-Mapping"
        except Exception:
            grund = "kein Team-Mapping"
        self.zst_team(2)
        self.zst_warte_zeile("Fremd/T2", f"z.cells[4].textContent === {json.dumps(grund)}", "Team 2 unbekannt",
                             "zst-unbekannt")
        self.zst_team(ZST_TEAM)
        return "Team 8 zeigt Bezeichnung, GA, DPT; Team 2 getrennt; Auswahl mit Bridge-Status aller Teams"

    def gz3_veraltet(self):
        c = FakeMqttClient.instanzen[-1]
        self.zst_bereit()
        c.sende(self.zst_bridge(ZST_TEAM), "online", retain=True)
        c.sende(self.zst_topic(ZST_TEAM, "Licht/Buero"), "OFF", retain=True)
        self.zst_warte_zeile("Licht/Buero", "z.cells[3].textContent === 'OFF' && z.cells[5].textContent === "
                             "'gespeicherte Meldung' && z.cells[6].textContent === 'seit Bridge-Start nicht bestätigt'"
                             " && z.classList.contains('veraltet')", "gespeichert, nicht bestätigt")
        c.sende(self.zst_topic(ZST_TEAM, "Licht/Buero"), "ON", retain=False)
        self.zst_warte_zeile("Licht/Buero", "z.cells[3].textContent === 'ON' && z.cells[5].textContent === 'live' "
                             "&& z.cells[6].textContent === '' && !z.classList.contains('veraltet')", "live, bestätigt")
        self.warte("document.getElementById('zst-bridge').textContent.startsWith('● online')", 10, "Bridge online")
        c.sende(self.zst_bridge(ZST_TEAM), "offline", retain=False)
        self.zst_warte_zeile("Licht/Buero", "z.cells[6].textContent === 'veraltet – Bridge nicht online' "
                             "&& z.classList.contains('veraltet')", "Bridge offline")
        self.warte("document.getElementById('zst-bridge').textContent.startsWith('○ offline')", 10, "Bridge offline")
        c.trenne()
        self.zst_warte_zeile("Licht/Buero", "z.cells[6].textContent.startsWith('keine Verbindung zum Broker')",
                             "keine Verbindung")
        self.warte("document.getElementById('zst-hinweis').textContent.includes('Keine Verbindung zum Broker')", 10,
                   "Hinweis keine Verbindung")
        c.verbinde()                                   # neue Verbindung: Ablage leer, Broker stellt erneut zu
        self.zst_warte_zeile("Licht/Buero", "z.cells[3].textContent === '–'", "nach Wiederverbindung kein Wert")
        c.sende(self.zst_bridge(ZST_TEAM), "online", retain=True)
        c.sende(self.zst_topic(ZST_TEAM, "Licht/Buero"), "ON", retain=True)
        self.zst_warte_zeile("Licht/Buero", "z.cells[6].textContent === 'seit Bridge-Start nicht bestätigt'",
                             "erneut zugestellt: nicht bestätigt")
        return "gespeichert → live (bestätigt) → Bridge offline → keine Verbindung → neu zugestellt, alles als Text"

    def gz4_unbekannt(self):
        c = FakeMqttClient.instanzen[-1]
        self.zst_bereit()
        self.warte("document.getElementById('zst-unbekannt-bereich').hidden", 10, "Tabelle zunächst verborgen")
        c.sende(self.zst_topic(ZST_TEAM, "Licht/Keller"), "ON", retain=False)
        self.zst_warte_zeile("Licht/Keller", "z.cells[4].textContent === 'nur sendende Zuordnung (MQTT → KNX)'",
                             "nur sendend", "zst-unbekannt")
        self.pruefe(not self.js("document.getElementById('zst-unbekannt-bereich').hidden"), "Tabelle verborgen")
        self.pruefe(self.js("document.getElementById('zst-unbekannt-anzahl').textContent") == "1", "Anzahl")
        c.sende(self.zst_topic(ZST_TEAM, "Licht/Keller"), "", retain=False)          # leere Meldung
        self.warte("document.getElementById('zst-unbekannt-bereich').hidden", 10, "Tabelle wieder verborgen")
        self.warte("document.getElementById('zst-hinweis').textContent.includes('leere Meldung')", 10,
                   "Hinweis leere Meldung")
        return "nur bei Einträgen sichtbar; Grund als Text; leere Meldung entfernt, Zähler als Text"

    def gz5_html(self):
        c = FakeMqttClient.instanzen[-1]
        self.zst_bereit()
        topic = "Fremd/<img src=x onerror=window.__xss_gz=1>"
        wert = "<b>fett</b><script>window.__xss_gz=2</script>"
        c.sende(self.zst_topic(ZST_TEAM, topic), wert, retain=False)
        c.sende(self.zst_topic(ZST_TEAM, "Licht/Flur"), "<img src=y onerror=window.__xss_gz=3>", retain=False)
        self.zst_warte_zeile(topic, f"z.cells[1].textContent === {json.dumps(wert)}", "HTML-artiges Topic",
                             "zst-unbekannt")
        self.zst_warte_zeile("Licht/Flur", "z.cells[3].textContent.startsWith('<img')", "HTML-artiger Wert")
        elemente = self.js("document.querySelectorAll('#bereich-zustaende img, #bereich-zustaende b, "
                           "#bereich-zustaende script').length")
        self.pruefe(elemente == 0, f"{elemente} Elemente aus fremden Daten im DOM")
        self.pruefe(self.js("window.__xss_gz === undefined"), "Skript ausgeführt")
        return "Topics und Werte als Text; keine Elemente, kein Skript"

    def gz6_abfrage(self):
        m = self.zst_monitor()
        anzahl = {"n": 0}
        original = m.zustaende

        def zaehlend(team):
            anzahl["n"] += 1
            return original(team)
        m.zustaende = zaehlend                          # nur Instanzattribut des Testmonitors
        try:
            self.warte("true", 1)
            time.sleep(1.5)
            self.pruefe(anzahl["n"] >= 1, "keine Abfrage bei sichtbarem Reiter")
            self.zst_reiter("mappings")
            time.sleep(1.2)                             # eine evtl. laufende Abfrage endet
            vorher = anzahl["n"]
            time.sleep(2.5)
            self.pruefe(anzahl["n"] == vorher, f"{anzahl['n'] - vorher} Abfrage(n) bei verdecktem Reiter")
            self.zst_reiter("zustaende")
            time.sleep(1.5)
            self.pruefe(anzahl["n"] > vorher, "Abfrage nach dem Zurückwechseln nicht wieder aufgenommen")
        finally:
            del m.zustaende
        bedienung = self.js("[...document.querySelectorAll('#bereich-zustaende button, #bereich-zustaende input, "
                            "#bereich-zustaende select, #bereich-zustaende textarea')].map(e => e.id)")
        self.pruefe(bedienung == ["zst-team"], f"Bedienelemente {bedienung}")
        gesendet = [c for c in FakeMqttClient.instanzen if c.aufrufe]
        self.pruefe(not gesendet, "publish/will_set aufgerufen")
        groesse = self.zst_kleinstes_fenster()
        m.konfigurieren(None)                           # Monitor wieder «aus» wie vor GZ1
        self.zst_reiter("mappings")
        return (f"Abfragen nur bei sichtbarem Reiter; einziges Bedienelement «zst-team»; nichts gesendet; "
                f"kleinstes Fenster {groesse}")

    def zst_kleinstes_fenster(self):
        """R-6: bei 1024 × 700 (min_size) sind alle Reiter und die Teamauswahl sichtbar, der Bereich läuft nicht
        über; breite Tabellen rollen in ihrer Hülle waagrecht. Danach wieder maximiert."""
        try:
            self.f.restore()
            self.f.resize(1024, 700)
            time.sleep(1.5)
            messung = self.js(
                "(() => { const w = window.innerWidth; const r = (id) => document.getElementById(id)"
                ".getBoundingClientRect(); const b = document.getElementById('bereich-zustaende'); "
                "return {w: w, h: window.innerHeight, reiter: ['mappings','simulatoren','monitor','zustaende']"
                ".map(n => r('reiter-' + n)).every(x => x.width > 0 && x.right <= w + 1), "
                "team: r('zst-team').right <= w + 1 && r('zst-team').width > 0, "
                "ueberlauf: b.scrollWidth - b.clientWidth}; })()")
            self.pruefe(messung["reiter"], f"Reiter bei 1024 × 700 nicht vollständig sichtbar: {messung}")
            self.pruefe(messung["team"], f"Teamauswahl bei 1024 × 700 nicht sichtbar: {messung}")
            self.pruefe(messung["ueberlauf"] <= 1, f"Bereich läuft waagrecht über: {messung}")
            return f"{messung['w']} × {messung['h']} CSS-Pixel"
        finally:
            self.f.maximize()
            time.sleep(1.0)

    def abbruch_melden(self, anzahl):
        a = self.abbruch
        fall = f"{a['fall'][0]} «{a['fall'][1]}»" if a["fall"] else "unbekannt"
        print(f"\nKONTROLLIERTER ABBRUCH ({a['zeit']}): erste Zeitüberschreitung beim Warten auf «Oberfläche frei»",
              flush=True)
        print(f"    betroffener Fall: {fall}", flush=True)
        print(f"    ursprüngliche Meldung: {a['meldung']}", flush=True)
        print(f"    ausgeführt: {len(self.ergebnisse)} von {anzahl} Fällen; nicht ausgeführt: "
              f"{len(a['nicht_ausgefuehrt'])} ({', '.join(a['nicht_ausgefuehrt'])})", flush=True)

    def ausfuehren(self):
        try:
            faelle = [
                ("G1a", "Leere Vorlagenliste", self.g1_leer),
                ("G1b", "Vorlagen laden, auswählen, Details, Fehlerzustand", self.g1_auswahl),
                ("G14", "HTML-artige Werte nur als Text", self.g14_html_als_text),
                ("G2", "Neue Vorlage", self.g2_neu),
                ("G3", "Ungültiger Name", self.g3_name_ungueltig),
                ("G4", "Beschreibung 1000/1001", self.g4_beschreibung),
                ("G5", "Bearbeiten", self.g5_bearbeiten),
                ("G6", "E16 und doppelte MQTT-Werte", self.g6_e16),
                ("G7", "Ungültig ersetzt nichts", self.g7_ungueltig),
                ("G8", "Versionskonflikt beim Speichern", self.g8_konflikt_speichern),
                ("G9", "Löschen", self.g9_loeschen),
                ("G10", "Verwendete Vorlage geschützt", self.g10_verwendet),
                ("G11", "Versionskonflikt beim Löschen", self.g11_konflikt_loeschen),
                ("G12", "Fehlerhafte API-Antworten", self.g12_fehlerhafte_antworten),
                ("G13", "Doppelklickschutz", self.g13_doppelklick),
                ("G15", "Rückfrage bei ungespeicherten Änderungen", self.g15_ungespeichert),
                ("G18", "Team ohne Kopie, Teamliste mit allen Status", self.g18_team_ohne_kopie),
                ("G19", "Team mit Kopie (alle Angaben, Editorzeilen)", self.g19_team_mit_kopie),
                ("G20", "Vergleich ohne Unterschiede", self.g20_vergleich_gleich),
                ("G21", "Vergleich mit Unterschieden", self.g21_vergleich_unterschiede),
                ("G22", "HTML-artige Werte in der Teamkopie; Rückfrage vor Teamwechsel", self.g22_html_und_rueckfrage),
                ("G23", "Teamkopie bearbeiten und speichern", self.g23_team_speichern),
                ("G24", "Teamkopie ungültig ersetzt nichts; Versionsschutz", self.g24_team_ungueltig),
                ("G25", "E16 in der Teamkopie", self.g25_team_e16),
                ("G26", "Teamkopie löschen; Vorlage danach löschbar", self.g26_team_loeschen),
                ("G27", "Versionskonflikte Teamkopie", self.g27_team_konflikte),
                ("G28", "Team-Isolation", self.g28_isolation),
                ("G29", "Ungespeicherte Änderungen Team ↔ Team / Vorlage", self.g29_team_ungespeichert),
                ("G30", "Doppelklickschutz Teamkopie", self.g30_team_doppelklick),
                ("G31", "Zuweisen-Vorschau: neue Teamkopien, beide Einstiege (5c-3a)", self.g31_zw_neu),
                ("G32/G34", "Zuweisen-Vorschau: Unterschiede, zwei Bestätigungen (5c-3a)", self.g34_zw_unterschiede),
                ("G33", "Zuweisen-Vorschau: Inhalt gleich, eine Bestätigung (5c-3a)", self.g33_zw_inhalt_gleich),
                ("G35", "Zuweisen: Abbrechen in Schritt 1 und 2 (5c-3a)", self.g35_zw_abbrechen),
                ("G38d", "Zuweisen: Rückfrage bei ungespeicherten Änderungen (5c-3a)", self.g38d_zw_ungespeichert),
                ("G38e", "Zuweisen: HTML-artige Werte; keine Schreibaufrufe (5c-3a)", self.g38e_zw_html),
                ("G38", "Zuweisen-Vorschau: Vorlage inzwischen gelöscht (5c-3a)", self.g38_zw_vorschau_geloescht),
                ("G31", "Zuweisen: neue Teamkopie, beide Einstiege (5c-3b)", self.g31b_zw_neu_senden),
                ("G32", "Zuweisen: ohne Bestätigung nicht gesendet (5c-3b)", self.g32b_zw_ohne_bestaetigung),
                ("G33", "Zuweisen: Ersetzen bei gleichem Inhalt (5c-3b)", self.g33b_zw_gleich_senden),
                ("G34", "Zuweisen: Ersetzen mit Unterschieden (5c-3b)", self.g34b_zw_unterschiede_senden),
                ("G35", "Zuweisen: Abbruch in der Abschlussrückfrage (5c-3b)", self.g35b_zw_abbrechen_rueckfrage),
                ("G36", "Zuweisen: drei Teams, eines mit Versionskonflikt (5c-3b)", self.g36_zw_teilkonflikt),
                ("G37", "Zuweisen: Vorlage nach der Vorschau geändert, F3 (5c-3b)", self.g37_zw_f3),
                ("G38", "Zuweisen: Vorlage nach der Vorschau gelöscht, F0 (5c-3b)", self.g38_zw_f0),
                ("G38a", "Zuweisen: gemischte und fehlerhafte Ergebnisse (5c-3b)", self.g38a_zw_gemischt),
                ("G38b", "Zuweisen: Aufruf insgesamt abgelehnt (5c-3b)", self.g38b_zw_abgelehnt),
                ("G38c", "Zuweisen: Doppelklick (5c-3b)", self.g38c_zw_doppelklick),
                ("G38f", "Zuweisen: Isolation (5c-3b)", self.g38f_zw_isolation),
                ("G45", "Export Vorlage und Teamkopie (5d-1)", self.g45_export),
                ("G45a", "Export abbrechen (5d-1)", self.g45a_export_abbruch),
                ("G45b", "Export: Schreibfehler (5d-1)", self.g45b_export_schreibfehler),
                ("G45c", "Export gesperrt bei ungespeicherten Änderungen (5d-1)", self.g45c_export_gesperrt),
                ("G45d", "Export: Mehrfachauslösung (5d-1)", self.g45d_export_doppelklick),
                ("GI1", "Import-Vorschau: bestehende Kopie (5d-2.1)", self.gi1_import_bestehend),
                ("GI2", "Import-Vorschau: Team ohne Kopie (5d-2.1)", self.gi2_import_ohne_kopie),
                ("GI3", "Import: Dialog abgebrochen (5d-2.1)", self.gi3_import_abbruch),
                ("GI4", "Import: fehlerhafte Dateien ohne Pfad (5d-2.1)", self.gi4_import_fehler),
                ("GI5", "Import-Vorschau: HTML-artige Werte (5d-2.1)", self.gi5_import_html),
                ("GI6", "Import: ungespeicherte Änderungen (5d-2.1)", self.gi6_import_ungespeichert),
                ("GI7", "Import: Mehrfachklicks (5d-2.1)", self.gi7_import_mehrfach),
                ("GI8", "Import: keine Schreibaufrufe, Isolation (5d-2.1)", self.gi8_import_isolation),
                ("GU1", "Import: neue Kopie mit Bestätigung «anderes Team» (5d-2.2)", self.gu1_neue_kopie),
                ("GU2", "Import: fehlende Bestätigung, Abbruch der Rückfrage (5d-2.2)", self.gu2_abbrueche),
                ("GU3", "Import: Ersatz bestehender Kopien (5d-2.2)", self.gu3_ersatz),
                ("GU4", "Import: Versionskonflikt, Datei erneut wählen (5d-2.2)", self.gu4_konflikt),
                ("GU5", "Import: Serverprüfung, Datenbankfehler (5d-2.2)", self.gu5_serverpruefung),
                ("GU6", "Import: Mehrfachklicks (5d-2.2)", self.gu6_mehrfach),
                ("GU7", "Import: Isolation (5d-2.2)", self.gu7_isolation),
                ("G50", "Import: 500 / 501 Zuordnungen (5d-2)", self.g50_anzahl),
                ("G50a", "Import: Grössenrandfall beim Übernehmen, echt (5d-2)", self.g50a_groesse),
                ("G52d", "Import: Serverprüfung und Restrisiko A1, direkte API (5d-2)", self.g52d_restrisiko_a1),
                ("G53", "Vorlagen-Import-Vorschau: neue Vorlage (5d-3a)", self.g53_vi_neu),
                ("G53a", "Vorlagen-Import: ungespeicherte Änderungen in drei Editoren (5d-3a)", self.g53a_vi_ungespeichert),
                ("G53b", "Vorlagen-Import: HTML-artige Werte (5d-3a)", self.g53b_vi_html),
                ("G54", "Vorlagen-Import-Vorschau: bestehende Vorlage ersetzen (5d-3a)", self.g54_vi_ersetzen),
                ("G55", "Vorlagen-Import: Namenskonflikt gesperrt (5d-3a)", self.g55_vi_namenskonflikt),
                ("G56", "Vorlagen-Import: Teamkopie-Datei und ungültige Dateien (5d-3a)", self.g56_vi_ungueltig),
                ("G58", "Vorlagen-Import: Abbruch (5d-3a)", self.g58_vi_abbruch),
                ("G58a", "Vorlagen-Import: Mehrfachklicks (5d-3a)", self.g58a_vi_mehrfach),
                ("G53c", "Vorlagen-Import: Schaltfläche in neun Ansichten, Sperre, Duplikate (5d-3a)",
                 self.g53c_vi_schaltflaeche),
                ("G59", "Vorlagen-Import: keine Schreibaufrufe, Isolation (5d-3a)", self.g59_vi_isolation),
                ("G53", "Vorlagen-Import: neue Vorlage übernehmen (5d-3b)", self.g53b_vu_neu),
                ("G54b", "Vorlagen-Import: Ersetzen mit gleichem Inhalt (5d-3b)", self.g54b_vu_gleich),
                ("G54", "Vorlagen-Import: Ersetzen mit Unterschieden (5d-3b)", self.g54_vu_ersetzen),
                ("G54a", "Vorlagen-Import: Ersetzen ohne Teams (5d-3b)", self.g54a_vu_ohne_teams),
                ("G57", "Vorlagen-Import: Versionskonflikt, Datei erneut wählen (5d-3b)", self.g57_vu_konflikt),
                ("G58", "Vorlagen-Import: Abbruch der Abschlussrückfrage (5d-3b)", self.g58_vu_abbruch),
                ("G58a", "Vorlagen-Import: Mehrfachklicks (5d-3b)", self.g58a_vu_mehrfach),
                ("G59", "Vorlagen-Import: Isolation (5d-3b)", self.g59b_vu_isolation),
                ("G57a", "Vorlagen-Import: nach der Vorschau angelegt (5d-3c)", self.g57a_vc_angelegt),
                ("G57b", "Vorlagen-Import: nach der Vorschau gelöscht (5d-3c)", self.g57b_vc_geloescht),
                ("G59a", "Vorlagen-Import: Restrisiko A5, direkte API (5d-3c)", self.g59a_vc_restrisiko_a5),
                ("G56a", "Vorlagen-Import: 500 / 501 Zuordnungen bei bestehender Vorlage (5d-3c)", self.g56a_vc_grenzen),
                ("G59", "Vorlagen-Import: Isolation (5d-3c)", self.g59c_vc_isolation),
                ("G60", "F3-Paar im Vorlagen-Editor anlegen und speichern (AP7.1 C2, A3)", self.g60_f3_paar),
                ("GZ1", "Zustände: Reiter aktiv, Umschalten zwischen vier Reitern (AP8)", self.gz1_reiter),
                ("GZ2", "Zustände: Teamauswahl, Angaben aus dem Team-Mapping (AP8)", self.gz2_teamauswahl),
                ("GZ3", "Zustände: gespeichert, live, veraltet, keine Verbindung (AP8)", self.gz3_veraltet),
                ("GZ4", "Zustände: Tabelle «Nicht im Team-Mapping» nur bei Bedarf (AP8)", self.gz4_unbekannt),
                ("GZ5", "Zustände: HTML-artige Topics und Werte nur als Text (AP8)", self.gz5_html),
                ("GZ6", "Zustände: keine Abfrage bei verdecktem Reiter, nur Teamauswahl (AP8)", self.gz6_abfrage),
                ("G16", "Trennlinien der Teamtabelle bündig", self.g16_trennlinien),
                ("G17", "Schliessschutz", self.g17_schliessschutz),
            ]
            for i, (nr, name, funktion) in enumerate(faelle):
                self.fall(nr, name, funktion)
                if self.abbruch is not None:
                    self.abbruch["nicht_ausgefuehrt"] = [f[0] for f in faelle[i + 1:]]
                    self.abbruch_melden(len(faelle))
                    break
        except Exception:
            self.ergebnisse.append({"nr": "ABBRUCH", "name": "Ablauf", "ok": False, "info": traceback.format_exc()})
        finally:
            self.schreibschutz_beenden()             # falls G22 nicht bis zum Ende lief
            try:                                     # Schliessen über die Rückfrage mit OK
                schliessen_mit_antwort(ok=True)
                self.geschlossen = True
            except Exception as e:
                print(f"Schliessen über die Rückfrage fehlgeschlagen: {e}", flush=True)
                os._exit(2)


def wachhund():
    time.sleep(ZEITLIMIT)
    print(f"ABBRUCH: Zeitüberschreitung nach {ZEITLIMIT} s", flush=True)
    os._exit(2)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    threading.Thread(target=wachhund, daemon=True, name="wachhund").start()
    with tempfile.TemporaryDirectory(prefix="ap6_gui_") as ordner:
        db_pfad = Path(ordner) / "dozent.db"
        try:                                         # Schutz: nie die produktive Datenbank verwenden
            produktiv = konf.app_datenordner(anlegen=False)
            if str(db_pfad.resolve()).lower().startswith(str(produktiv.resolve()).lower()):
                print("ABBRUCH: Test-Datenbank läge im produktiven Datenordner.")
                return 2
        except konf.KonfigurationsFehler:
            pass
        # AP8: Monitor mit Fake-Client (ohne konfigurieren() «aus» wie bisher; GZ1–GZ6 speisen Nachrichten ein)
        _, api, _ = app.vorbereiten(db_pfad, monitor=MqttMonitor(client_klasse=FakeMqttClient))
        verwaltung, _ = MappingVerwaltung.oeffnen(db_pfad)
        fenster = app.fenster_erstellen(api)
        test = Selbsttest(fenster, verwaltung, api)
        start = time.time()
        webview.start(test.ausfuehren)
        dauer = time.time() - start
    ok = [e for e in test.ergebnisse if e["ok"]]
    print(f"\nGUI-Selbsttest: {len(ok)}/{len(test.ergebnisse)} Fälle bestanden ({dauer:.1f} s)")
    if test.abbruch is not None:
        print(f"Kontrollierter Abbruch in Fall {test.abbruch['fall'][0] if test.abbruch['fall'] else 'unbekannt'}: "
              f"{test.abbruch['meldung']} – Exit-Code 3", flush=True)
        return 3
    if not test.ergebnisse or not test.geschlossen:
        return 2
    return 0 if len(ok) == len(test.ergebnisse) else 1


if __name__ == "__main__":
    sys.exit(main())

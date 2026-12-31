"""
Selbsttest des Statusfensters (AP14.8; Konzept docs/arbeitspakete/AP14_konzept_statusanzeige.md, Abschnitt 8).

Start:  python tests/dozent/statusanzeige_selbsttest.py [--bilder <Ordner>] [--ergebnis <datei.json>]

Halbautomatisch: öffnet die echte Dozenten-Anwendung (app.vorbereiten, fenster_erstellen, statusanzeige_einrichten)
mit einer temporären Datenbank. Der MQTT-Monitor ist echt, der Paho-Client nachgebildet (FakeClient aus
test_ap5_3_monitor.py): Simulatornachrichten werden im Prozess eingespeist, es gibt keinen Broker und nichts wird
veröffentlicht. Bewusst kein test_*.py, damit «unittest discover» kein Fenster öffnet.

Fälle:  SF1  Knopf im Hauptfenster öffnet das Statusfenster; zweiter Klick holt hervor (ein Fenster)    L-1, L-2
        SF2  eigene JS-API: nur statusanzeige_abrufen                                                 K-14
        SF3  2 Teams: volle Kacheln, Störung hervorgehoben, Sammelzeile, Balken, LEDs, Einheiten       K-01…K-07
        SF4  4 Teams: mittlere Dichte, abgeleitete CO2-Einstufung, Team mit aktiv=false und Daten       K-08, O-1
        SF5  10 Teams: kompakte Kacheln, alle zehn sichtbar                                            K-12
        SF6  HTML-artige Nutzlast nur als Text                                                        K-14
        SF7  Detailansicht: Klick, Esc, Enter; Fokus                                                   O-10
        SF8  veraltet nach 15 s                                                                       K-09
        SF9  Brokerunterbruch: Band, «vor Unterbruch»; Wiederverbindung                               K-09
        SF10 Statusfenster schliessen, Hauptfenster bleibt; erneut öffnen                              L-3
        SF11 Hauptfenster schliessen (Rückfrage Abbrechen, dann OK): Statusfenster schliesst mit,
             webview.start() kehrt zurück                                                              L-4…L-6
        SF12 nichts veröffentlicht, Datenbank unverändert                                              K-13

Bildschirmaufnahmen (PNG, ohne zusätzliche Pakete: PrintWindow über ctypes, PNG mit zlib) nur mit --bilder.
Exit-Code: 0 = alle Fälle bestanden, 1 = mindestens einer nicht bestanden, 3 = Wachhund ausgelöst.
"""

import argparse
import ctypes
import hashlib
import importlib.metadata
import json
import os
import struct
import sys
import tempfile
import threading
import time
import zlib
from ctypes import wintypes
from datetime import datetime
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
import _pfad  # noqa: E402,F401 (macht src/ importierbar)
from test_ap5_3_monitor import FakeClient  # noqa: E402

import webview  # noqa: E402

from dozent import app  # noqa: E402
from dozent import monitor as mm  # noqa: E402
from dozent import statusanzeige as sa  # noqa: E402
from simulator.hallenbad import HallenbadSimulation  # noqa: E402

BASIS = "Selbsttest-AP14"
WACHHUND_S = 240
_ergebnisse, _protokoll = [], []


def log(text):
    zeile = f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {text}"
    _protokoll.append(zeile)
    print(zeile, flush=True)


def pruefung(nr, ok, text):
    _ergebnisse.append({"nr": nr, "ok": bool(ok), "text": text})
    log(f"{nr}: {'BESTANDEN' if ok else 'NICHT BESTANDEN'} – {text}")


def warten(bedingung, frist=15, takt=0.1):
    ende = time.monotonic() + frist
    while time.monotonic() < ende:
        try:
            if bedingung():
                return True
        except Exception:                                     # noqa: BLE001 – Fenster noch nicht bereit
            pass
        time.sleep(takt)
    return False


# ------------------------------------------------------------------ Windows-API (Rückfrage, Bildschirmaufnahme)

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
_ENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
_user32.EnumWindows.argtypes = [_ENUMPROC, wintypes.LPARAM]
_user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.IsWindowVisible.argtypes = [wintypes.HWND]
_user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
_user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_user32.GetWindowDC.argtypes = [wintypes.HWND]
_user32.GetWindowDC.restype = wintypes.HDC
_user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
_user32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
_gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
_gdi32.CreateCompatibleDC.restype = wintypes.HDC
_gdi32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
_gdi32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
_gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
_gdi32.SelectObject.restype = wintypes.HGDIOBJ
_gdi32.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p,
                             ctypes.c_void_p, wintypes.UINT]
_gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
_gdi32.DeleteDC.argtypes = [wintypes.HDC]
WM_COMMAND, IDOK, IDCANCEL = 0x0111, 1, 2


def eigene_fenster(klasse=None, titel=None):
    gefunden, eigene = [], os.getpid()

    def rueckruf(hwnd, _):
        pid = wintypes.DWORD()
        _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value != eigene or not _user32.IsWindowVisible(hwnd):
            return True
        k, t = ctypes.create_unicode_buffer(128), ctypes.create_unicode_buffer(256)
        _user32.GetClassNameW(hwnd, k, 128)
        _user32.GetWindowTextW(hwnd, t, 256)
        if (klasse is None or k.value == klasse) and (titel is None or t.value == titel):
            gefunden.append(hwnd)
        return True

    _user32.EnumWindows(_ENUMPROC(rueckruf), 0)
    return gefunden


def rueckfrage_beantworten(knopf):
    if not warten(lambda: eigene_fenster("#32770", app.TITEL), frist=10):
        return False
    hwnd = eigene_fenster("#32770", app.TITEL)[0]
    time.sleep(0.3)
    return bool(_user32.PostMessageW(hwnd, WM_COMMAND, knopf, 0))


def _png(breite, hoehe, bgra):
    zeilen = bytearray()
    for y in range(hoehe):
        zeile = bgra[y * breite * 4:(y + 1) * breite * 4]
        rgb = bytearray(breite * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = zeile[2::4], zeile[1::4], zeile[0::4]
        zeilen += b"\x00" + rgb

    def block(art, daten):
        return struct.pack(">I", len(daten)) + art + daten + struct.pack(">I", zlib.crc32(art + daten) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + block(b"IHDR", struct.pack(">IIBBBBB", breite, hoehe, 8, 2, 0, 0, 0))
            + block(b"IDAT", zlib.compress(bytes(zeilen), 9)) + block(b"IEND", b""))


def aufnahme(titel, datei):
    """Fensterinhalt mit PrintWindow (PW_RENDERFULLCONTENT) als PNG; gibt True zurück, wenn geschrieben."""
    fenster = eigene_fenster(titel=titel)
    if not fenster:
        return False
    hwnd = fenster[0]
    r = wintypes.RECT()
    _user32.GetWindowRect(hwnd, ctypes.byref(r))
    breite, hoehe = r.right - r.left, r.bottom - r.top
    fdc = _user32.GetWindowDC(hwnd)
    mdc = _gdi32.CreateCompatibleDC(fdc)
    bild = _gdi32.CreateCompatibleBitmap(fdc, breite, hoehe)
    alt = _gdi32.SelectObject(mdc, bild)
    try:
        if not _user32.PrintWindow(hwnd, mdc, 2):
            return False
        kopf = struct.pack("<IiiHHIIiiII", 40, breite, -hoehe, 1, 32, 0, 0, 0, 0, 0, 0)
        info = ctypes.create_string_buffer(kopf + b"\x00" * 16)
        puffer = ctypes.create_string_buffer(breite * hoehe * 4)
        if not _gdi32.GetDIBits(mdc, bild, 0, hoehe, puffer, info, 0):
            return False
        Path(datei).write_bytes(_png(breite, hoehe, puffer.raw))
        return True
    finally:
        _gdi32.SelectObject(mdc, alt)
        _gdi32.DeleteObject(bild)
        _gdi32.DeleteDC(mdc)
        _user32.ReleaseDC(hwnd, fdc)


# ------------------------------------------------------------------ Testdaten

def sim(team, pfad):
    return f"{BASIS}/team{team}/hallenbad/{pfad}"


class Einspeisung:
    def __init__(self, client):
        self.c = client
        self.sims = {}

    def satz(self, team, **aenderungen):
        """Ein vollständiger Satz wie vom Simulator (str() der Werte wie Paho); Änderungen als Attribute."""
        s = self.sims.setdefault(team, HallenbadSimulation(team, seed=100 + team))
        for name, wert in aenderungen.items():
            setattr(s, name, wert)
        s.schritt()
        for pfad, wert in s.messwerte():
            self.c.sende(sim(team, pfad), str(wert).encode("utf-8"), qos=1, retain=False)

    def online(self, team, komponente="simulator", status=b"online", retain=True):
        self.c.sende(f"{BASIS}/team{team}/{komponente}/status", status, qos=1, retain=retain)

    def bridge_wert(self, team, topic, wert, retain=False):
        self.c.sende(f"{BASIS}/team{team}/{topic}/status", wert, qos=1, retain=retain)


def zo(bezeichnung, topic, ga, dpt="1.001", richtung="knx_zu_mqtt"):
    return {"bezeichnung": bezeichnung, "topic": topic, "gruppenadresse": ga, "dpt": dpt, "richtung": richtung,
            "uebersetzung": None, "aktiv": True}


MAPPING = {"name": "Selbsttest", "zuordnungen": [
    zo("Licht Büro", "Licht/Buero", "1/1/1"), zo("Licht Flur", "Licht/Flur", "1/1/2"),
    zo("Storen Büro", "Storen/Buero", "2/1/1", dpt="5.001", richtung="bidirektional"),
    zo("Lamellen Büro", "Storen/Lamellen", "2/1/2", dpt="5.003"),
    zo("Licht schalten", "Licht/Schalten", "1/1/9", richtung="mqtt_zu_knx")]}


# ------------------------------------------------------------------ Ablauf

class Selbsttest:
    def __init__(self, haupt, api, verwaltung, client, db_pfad, bilder):
        self.haupt, self.api, self.v, self.c, self.db_pfad, self.bilder = haupt, api, verwaltung, client, db_pfad, bilder
        self.e = Einspeisung(client)
        self.sf = api._statusfenster

    @property
    def status(self):
        return self.sf._fenster

    def js(self, ausdruck):
        return self.status.evaluate_js(ausdruck)

    def antworten(self):
        return int(self.js("document.body.dataset.antworten || '0'"))

    def frisch(self, n=2):
        """Wartet, bis n weitere Antworten gezeichnet wurden."""
        start = self.antworten()
        return warten(lambda: self.antworten() >= start + n, frist=10)

    def kacheln(self):
        return json.loads(self.js("JSON.stringify([...document.querySelectorAll('#st-raster .kachel')]"
                                  ".map(k => ({team: k.dataset.team, klasse: k.className})))"))

    def teams_setzen(self, aktive):
        for n in range(1, 11):
            self.v.db.team_speichern(n, f"Team {n}", n in aktive, None, None)

    def bild(self, name):
        if self.bilder:
            ok = aufnahme(sa.TITEL, self.bilder / name)
            log(f"Bildschirmaufnahme {name}: {'geschrieben' if ok else 'fehlgeschlagen'}")

    def lauf(self):
        if not warten(lambda: self.haupt.evaluate_js("!document.getElementById('btn-statusanzeige').disabled"), 30):
            pruefung("Start", False, "Knopf «Statusanzeige öffnen» wurde nicht freigegeben")
            return
        db_vorher = hashlib.sha256(self.db_pfad.read_bytes()).hexdigest()

        # SF1 – öffnen und hervorholen
        self.haupt.evaluate_js("document.getElementById('btn-statusanzeige').click()")
        ok = warten(lambda: self.status is not None and self.js("document.body.dataset.bereit") == "ja", 20)
        pruefung("SF1a", ok and len(webview.windows) == 2, f"Knopf öffnet das Statusfenster (Fenster: {len(webview.windows)})")
        if not ok:
            return
        erstes = self.status
        self.haupt.evaluate_js("document.getElementById('btn-statusanzeige').click()")
        ok = warten(lambda: "bereits geöffnet" in self.haupt.evaluate_js(
            "document.getElementById('meldung-text').textContent"), 10)
        pruefung("SF1b", ok and self.status is erstes and len(webview.windows) == 2,
                 "zweiter Klick: Meldung «bereits geöffnet», weiterhin ein Statusfenster")
        pruefung("SF1c", self.status.real_url.endswith("/statusanzeige.html")
                 and self.status.real_url.rsplit("/", 1)[0] == self.haupt.real_url.rsplit("/", 1)[0],
                 f"vom selben lokalen Server ({self.status.real_url})")

        # SF2 – eigene API
        namen = json.loads(self.js("JSON.stringify(Object.keys(window.pywebview.api).sort())"))
        pruefung("SF2", namen == ["statusanzeige_abrufen"], f"JS-API des Statusfensters: {namen}")

        # SF3 – zwei Teams
        self.teams_setzen({1, 2})
        self.api.team_mapping_speichern(1, MAPPING, 0)
        for t in (1, 2):
            self.e.online(t)
        self.e.online(1, "bridge")
        self.e.bridge_wert(1, "Licht/Buero", b"ON")
        self.e.bridge_wert(1, "Licht/Flur", b"OFF")
        self.e.bridge_wert(1, "Storen/Buero", b"45", retain=True)
        self.e.bridge_wert(1, "Storen/Lamellen", b"90")
        self.e.satz(1, co2=650, ph=7.2)
        self.e.satz(2, stoerung_aktiv=True)
        self.frisch()
        k = self.kacheln()
        pruefung("SF3a", [x["team"] for x in k] == ["1", "2"] and self.js("document.body.dataset.dichte") == "voll",
                 f"zwei Kacheln, volle Dichte ({k})")
        pruefung("SF3b", "kachel-stoerung" in k[1]["klasse"] and "kachel-stoerung" not in k[0]["klasse"],
                 "Störung nur bei Team 2 hervorgehoben")
        sammel = self.js("document.getElementById('st-sammel').textContent")
        pruefung("SF3c", "Störung: Team 2" in sammel, f"Sammelzeile: {sammel!r}")
        zahlen = json.loads(self.js("JSON.stringify({balken: document.querySelectorAll('[data-team=\"1\"] .balken').length,"
                                    " leds: document.querySelectorAll('[data-team=\"1\"] .led').length,"
                                    " einheiten: [...new Set([...document.querySelectorAll('.einheit')].map(e => e.textContent))],"
                                    " text: document.querySelector('[data-team=\"1\"]').textContent})"))
        pruefung("SF3d", zahlen["balken"] >= 10 and zahlen["leds"] >= 8 and zahlen["einheiten"] == ["ppm"],
                 f"Team 1: {zahlen['balken']} Balken, {zahlen['leds']} LEDs, Einheiten {zahlen['einheiten']}")
        t1 = zahlen["text"]
        pruefung("SF3e", all(s in t1 for s in ("Licht Büro", "Storen Büro", "45 %", "Lamellen Büro", "Winkel",
                                                "gespeicherte Meldung", "Bridge (MQTT-Verbindung)"))
                 and "Licht schalten" not in t1, "Bridge-Werte mit Bezeichnungen, % und «Winkel»; sendende Zuordnung fehlt")
        t2 = self.js("document.querySelector('[data-team=\"2\"]').textContent")
        pruefung("SF3f", "ALARM: Umwälzung abgebrochen" in t2 and "STÖRUNG" in t2, "Störungstext und Filter-LED Team 2")
        self.bild("ap14_2_teams.png")

        # SF4 – vier Teams, mittel, abgeleitet, O-1
        self.teams_setzen({1, 2, 3})
        self.e.satz(3, co2=1180, ph=7.9)                            # Simulator meldet pH, CO2 wird abgeleitet
        self.e.satz(5, ph=7.3)                                     # Team 5 inaktiv, sendet aber
        self.frisch()
        k = self.kacheln()
        pruefung("SF4a", [x["team"] for x in k] == ["1", "2", "3", "5"], f"Kacheln {[x['team'] for x in k]}")
        t3 = self.js("document.querySelector('[data-team=\"3\"]').textContent")
        pruefung("SF4b", "Einstufung durch die Anzeige (keine Meldung des Simulators)" in t3 and "CO₂ über 1000 ppm" in t3
                 and "pH-Wert ausserhalb Toleranz" in t3, "Team 3: pH-Meldung des Simulators und abgeleitete CO₂-Einstufung")
        t5 = self.js("document.querySelector('[data-team=\"5\"]').textContent")
        pruefung("SF4c", sa.HINWEIS_NICHT_KONFIGURIERT in t5, "Team 5 (aktiv=false, Daten): Hinweis sichtbar")
        mehr = self.js("document.querySelector('[data-team=\"1\"] .bridge').textContent")
        pruefung("SF4d", "Licht Büro" in mehr, "mittlere Dichte: Bridge-Zeilen weiterhin sichtbar")
        self.bild("ap14_4_teams.png")

        # SF5 – zehn Teams
        self.teams_setzen(set(range(1, 11)))
        for t in range(1, 11):
            self.e.online(t)
            self.e.satz(t, **({"steuerung_pumpe": "AUS"} if t == 7 else {}))
        self.frisch()
        k = self.kacheln()
        sichtbar = json.loads(self.js(
            "JSON.stringify([...document.querySelectorAll('#st-raster .kachel')].map(k => {const r = k.getBoundingClientRect();"
            " return r.top >= 0 && r.bottom <= window.innerHeight + 1;}))"))
        pruefung("SF5a", len(k) == 10 and self.js("document.body.dataset.dichte") == "kompakt",
                 f"zehn Kacheln, kompakt (innerHeight {self.js('window.innerHeight')})")
        log(f"SF5 Hinweis: vollständig ohne Bildlauf sichtbar {sum(sichtbar)}/10 (nur gemessen)")
        pruefung("SF5b", "kachel-hinweis" in k[6]["klasse"], "Team 7: Hinweis «Pumpe manuell ausgeschaltet» hervorgehoben")
        self.bild("ap14_10_teams.png")

        # SF6 – HTML-artige Nutzlast
        self.e.c.sende(sim(4, "alarm"), b'<img src=x onerror="document.title=1">', qos=1)
        self.frisch()
        t4 = self.js("document.querySelector('[data-team=\"4\"] .meldung').textContent")
        bilder = self.js("document.querySelectorAll('#st-raster img').length")
        pruefung("SF6", "<img src=x" in t4 and bilder == 0 and self.js("document.title") != "1",
                 "HTML-artige Meldung nur als Text (Stufe unbekannt)")

        # SF7 – Detailansicht
        self.js("document.querySelector('[data-team=\"1\"]').click()")
        ok = warten(lambda: self.js("document.body.dataset.ansicht") == "detail"
                    and not self.js("document.getElementById('st-detail').hidden"), 5)
        detail = self.js("document.getElementById('st-detail-inhalt').textContent")
        pruefung("SF7a", ok and "1/1/1 · DPT 1.001" in detail and "Licht Büro" in detail,
                 "Klick öffnet die Detailansicht mit GA und DPT")
        self.frisch()
        pruefung("SF7b", self.js("document.body.dataset.ansicht") == "detail", "Detailansicht bleibt bei Aktualisierung")
        self.js("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape'}))")
        ok = warten(lambda: self.js("document.body.dataset.ansicht") == "uebersicht", 5)
        pruefung("SF7c", ok and self.js("document.activeElement.dataset.team") == "1", "Esc schliesst, Fokus auf Kachel 1")
        self.js("document.querySelector('[data-team=\"2\"]').dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter'}))")
        ok = warten(lambda: self.js("document.getElementById('st-detail-titel').textContent") == "Team 2 – Detailansicht", 5)
        self.bild("ap14_detail.png")
        self.js("document.getElementById('st-detail-zurueck').click()")
        pruefung("SF7d", ok and warten(lambda: self.js("document.body.dataset.ansicht") == "uebersicht", 5),
                 "Enter öffnet, Knopf «Zurück» schliesst")

        # SF8 – veraltet nach 15 s (Team 1 erhält keine Werte mehr, Team 2 schon)
        self.teams_setzen({1, 2})
        self.e.satz(1)
        self.e.satz(2)
        time.sleep(8)
        self.e.satz(2)
        time.sleep(8.5)
        self.e.satz(2)
        self.frisch()
        f1 = self.js("document.querySelector('[data-team=\"1\"] .kachel-fuss').textContent")
        f2 = self.js("document.querySelector('[data-team=\"2\"] .kachel-fuss').textContent")
        pruefung("SF8", "veraltet" in f1 and "veraltet" not in f2 and "kachel-ohne-daten" in self.kacheln()[0]["klasse"],
                 f"Team 1: {f1!r}; Team 2: {f2!r}")

        # SF9 – Brokerunterbruch
        self.e.satz(1)
        self.c.trenne()
        self.frisch()
        band = self.js("document.getElementById('st-band')")
        band_text = self.js("document.getElementById('st-band').textContent")
        versteckt = self.js("document.getElementById('st-band').hidden")
        fuss = self.js("document.querySelector('[data-team=\"1\"] .kachel-fuss').textContent")
        pruefung("SF9a", band is not None and not versteckt and "Keine Verbindung zum Broker" in band_text
                 and "Keine Verbindung" in fuss, f"Band sichtbar; Fuss {fuss!r}")
        self.bild("ap14_unterbruch.png")
        self.c.verbinde()
        self.frisch()
        fuss = self.js("document.querySelector('[data-team=\"1\"] .kachel-fuss').textContent")
        pruefung("SF9b", self.js("document.getElementById('st-band').hidden") and "vor dem Unterbruch" in fuss,
                 f"nach Wiederverbindung: {fuss!r}")
        self.e.satz(1)
        self.frisch()
        fuss = self.js("document.querySelector('[data-team=\"1\"] .kachel-fuss').textContent")
        pruefung("SF9c", fuss.startswith("Simulatordaten vor ") and "Unterbruch" not in fuss, f"neue Werte: {fuss!r}")

        # SF10 – Statusfenster schliessen und erneut öffnen
        self.status.destroy()
        ok = warten(lambda: self.status is None and len(webview.windows) == 1, 10)
        weiter = warten(lambda: self.haupt.evaluate_js("1 + 1") == 2, 5)
        pruefung("SF10a", ok and weiter, "Statusfenster geschlossen, Hauptfenster bedienbar")
        self.haupt.evaluate_js("document.getElementById('btn-statusanzeige').click()")
        ok = warten(lambda: self.status is not None and self.js("document.body.dataset.bereit") == "ja", 20)
        pruefung("SF10b", ok and len(webview.windows) == 2, "erneut geöffnet")
        ok = self.frisch()
        # Teams 1 und 2 aktiv; die Teams 3–10 haben in SF5 Daten gesendet und bleiben nach O-1 mit Hinweis sichtbar
        k = self.kacheln()
        hinweise = json.loads(self.js("JSON.stringify([...document.querySelectorAll('#st-raster .kachel')]"
                                      ".map(k => k.textContent.includes('nicht konfiguriert – Daten empfangen')))"))
        pruefung("SF10c", ok and [x["team"] for x in k] == [str(n) for n in range(1, 11)]
                 and hinweise == [False, False] + [True] * 8,
                 "neues Fenster zeigt sofort den aktuellen Stand (Teams 3–10 mit Hinweis O-1)")

        # SF12 – nichts veröffentlicht, Datenbank nur durch die Testvorbereitung verändert
        pruefung("SF12a", not any(k.hat("publish") or k.hat("will_set") for k in FakeClient.instanzen),
                 "kein publish, kein will_set")
        self.db_nachher_lesen = lambda: hashlib.sha256(self.db_pfad.read_bytes()).hexdigest()
        stand = self.db_nachher_lesen()
        self.frisch(3)
        pruefung("SF12b", self.db_nachher_lesen() == stand and stand != db_vorher,
                 "Datenbank während reiner Anzeige unverändert (Änderungen nur durch die Testvorbereitung)")

        # SF11 – Hauptfenster schliessen: erst Abbrechen, dann OK
        status = self.status
        threading.Thread(target=self.haupt.destroy, daemon=True).start()
        abgebrochen = rueckfrage_beantworten(IDCANCEL)
        time.sleep(1.0)
        pruefung("SF11a", abgebrochen and len(webview.windows) == 2 and status.evaluate_js("1 + 1") == 2,
                 "Rückfrage «Abbrechen»: beide Fenster bleiben offen")
        self.ende_beginn = time.monotonic()
        threading.Thread(target=self.haupt.destroy, daemon=True).start()
        pruefung("SF11b", rueckfrage_beantworten(IDOK), "Rückfrage «OK» beantwortet")
        ok = warten(lambda: self.status is None and len(webview.windows) == 0, 15)
        pruefung("SF11c", ok, "Statusfenster schliesst mit dem Hauptfenster")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--bilder")
    p.add_argument("--ergebnis")
    args = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    bilder = Path(args.bilder) if args.bilder else None
    if bilder:
        bilder.mkdir(parents=True, exist_ok=True)
    log(f"Python {sys.version.split()[0]}, pywebview {importlib.metadata.version('pywebview')}")

    def wachhund():
        time.sleep(WACHHUND_S)
        log("Wachhund ausgelöst")
        os._exit(3)

    threading.Thread(target=wachhund, daemon=True).start()
    FakeClient.instanzen = []
    with tempfile.TemporaryDirectory(prefix="ap14_selbsttest_") as ordner:
        db_pfad = Path(ordner) / "dozent.db"
        monitor = mm.MqttMonitor(client_klasse=FakeClient)
        verwaltung, api, _ = app.vorbereiten(db_pfad, monitor=monitor)
        monitor.konfigurieren({"host": "selbsttest.invalid", "port": 1883, "basis": BASIS})
        client = FakeClient.instanzen[-1]
        client.verbinde()
        client.abo_bestaetigt()
        haupt = app.fenster_erstellen(api)
        pruefung("SF0", app.statusanzeige_einrichten(api, haupt) is not None, "Statusanzeige eingerichtet")
        test = Selbsttest(haupt, api, verwaltung, client, db_pfad, bilder)
        test.ende_beginn = None

        def ablauf():
            try:
                test.lauf()
            except Exception as e:                            # noqa: BLE001
                pruefung("Abbruch", False, f"{type(e).__name__}: {e}")
                for f in list(webview.windows):
                    try:
                        f.confirm_close = False
                        f.destroy()
                    except Exception:                         # noqa: BLE001
                        pass

        webview.start(ablauf)
        if test.ende_beginn is not None:
            dauer = time.monotonic() - test.ende_beginn
            pruefung("SF11d", dauer < 15, f"webview.start() kehrte {dauer:.2f} s nach «OK» zurück")
        app.monitor_herunterfahren(api)
        app.simulatoren_herunterfahren(api)
    bestanden = sum(e["ok"] for e in _ergebnisse)
    log(f"Ergebnis: {bestanden}/{len(_ergebnisse)} bestanden")
    if args.ergebnis:
        Path(args.ergebnis).write_text(json.dumps({"ergebnisse": _ergebnisse, "protokoll": _protokoll},
                                                  ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return 0 if bestanden == len(_ergebnisse) else 1


if __name__ == "__main__":
    sys.exit(main())

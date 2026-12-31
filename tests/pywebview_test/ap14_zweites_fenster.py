"""
AP14.1 – Machbarkeitstest: zweites pywebview-Fenster in einem Prozess (Konzept AP14, Abschnitt 4).

Prüft mit pywebview 6.2.1 unter Windows (WinForms/WebView2) ohne Bedienung durch eine Person:

    P-1  Ein zweites Fenster lässt sich nach webview.start() aus einem API-Thread (JS-Aufruf) erstellen.
    S-3  Das zweite Fenster sieht nur seine eigene JS-API (keine Methode des Hauptfensters).
    S-4  Die zweite HTML-Datei wird vom laufenden lokalen Server (gemeinsame Wurzel) ausgeliefert.
    L-2  Zweimaliges, gleichzeitiges Öffnen ergibt genau ein Statusfenster; das zweite holt es nur hervor.
    L-3  Schliessen des Statusfensters lässt das Hauptfenster weiterlaufen.
    L-5  Rückfrage beim Schliessen des Hauptfensters mit «Abbrechen»: beide Fenster bleiben offen.
    L-4  Rückfrage mit «OK»: das Ereignis «closed» des Hauptfensters schliesst das Statusfenster,
         webview.start() kehrt zurück (ohne diese Massnahme liefe der Prozess weiter, P-2).
    L-6  Nach dem Beginn des Beendens wird ein weiteres Öffnen abgelehnt.

Die Rückfrage (MessageBox «OK/Abbrechen») wird über die Windows-API beantwortet (WM_COMMAND an das Dialogfenster
mit dem Titel des Hauptfensters). Ein Wachhund beendet den Prozess nach WACHHUND_S mit Exit-Code 3, falls
webview.start() nicht zurückkehrt (Befund «Anwendung beendet sich nicht»).

Die beiden HTML-Seiten entstehen zur Laufzeit in einem temporären Ordner; im Projekt wird nichts geschrieben.
Kein Netz ausser dem lokalen Server von pywebview (127.0.0.1), kein MQTT, keine Datenbank.

Start (aus dem Projektordner, mit der Projekt-venv):
    python -B tests/pywebview_test/ap14_zweites_fenster.py [--ergebnis DATEI.json]

Gegenprobe zu P-2 (ohne die Massnahme L-4, das Ereignis «closed» des Hauptfensters bleibt ohne Handler):
    python -B tests/pywebview_test/ap14_zweites_fenster.py --ohne-massnahme [--ergebnis DATEI.json]
    Erwartet: Nach dem bestätigten Schliessen des Hauptfensters bleibt das Statusfenster offen und webview.start()
    kehrt nicht zurück (Prüfung P-2). Danach schliesst das Skript das Statusfenster selbst.

Exit-Codes: 0 = alle Prüfungen bestanden, 1 = mindestens eine Prüfung nicht bestanden, 3 = Wachhund ausgelöst.
"""

import argparse
import ctypes
import importlib.metadata
import json
import os
import sys
import tempfile
import threading
import time
from ctypes import wintypes
from datetime import datetime
from pathlib import Path

import webview

TITEL_HAUPT = "AP14 Machbarkeit Hauptfenster"
TITEL_STATUS = "AP14 Machbarkeit Statusfenster"
RUECKFRAGE = "AP14-Machbarkeit: Hauptfenster schliessen?"
WACHHUND_S = 90
WARTEN_S = 15

HAUPT_HTML = """<!doctype html><html lang="de-CH"><head><meta charset="utf-8"><title>AP14-Haupt</title></head>
<body><h1>Hauptfenster</h1><p id="p">bereit</p>
<script>window.addEventListener("pywebviewready", function () { document.title = "AP14-Haupt-bereit"; });</script>
</body></html>
"""
STATUS_HTML = """<!doctype html><html lang="de-CH"><head><meta charset="utf-8"><title>AP14-Status</title></head>
<body><h1>Statusfenster</h1>
<script>window.addEventListener("pywebviewready", function () { document.title = "AP14-Status-bereit"; });</script>
</body></html>
"""

_ergebnisse = []
_protokoll = []


def log(text):
    zeile = f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {text}"
    _protokoll.append(zeile)
    print(zeile, flush=True)


def pruefung(nr, ok, text):
    _ergebnisse.append({"nr": nr, "ok": bool(ok), "text": text})
    log(f"{nr}: {'BESTANDEN' if ok else 'NICHT BESTANDEN'} – {text}")


def warten(bedingung, frist=WARTEN_S, takt=0.05):
    ende = time.monotonic() + frist
    while time.monotonic() < ende:
        try:
            if bedingung():
                return True
        except Exception:                                     # noqa: BLE001 – Fenster noch nicht bereit
            pass
        time.sleep(takt)
    return False


# ------------------------------------------------------------------ Fensterverwaltung (wie im Konzept 4.2)

class Fensterverwaltung:
    def __init__(self, status_url):
        self._sperre = threading.Lock()
        self._status_url = status_url
        self.status = None
        self.beendet = False
        self.erstellt = 0
        self.ereignisse = []

    def oeffnen(self):
        with self._sperre:
            if self.beendet:
                return "abgelehnt"
            if self.status is not None:
                try:
                    self.status.restore()
                    self.status.show()
                except Exception as e:                        # noqa: BLE001
                    log(f"Hervorholen fehlgeschlagen: {type(e).__name__}: {e}")
                return "vorhanden"
            fenster = webview.create_window(TITEL_STATUS, url=self._status_url, js_api=StatusApi(),
                                            width=900, height=600, confirm_close=False)
            fenster.events.closed += lambda: self._status_geschlossen(fenster)
            self.status = fenster
            self.erstellt += 1
            return "neu"

    def _status_geschlossen(self, fenster):
        with self._sperre:
            if self.status is fenster:
                self.status = None
        self.ereignisse.append("status_closed")

    def haupt_geschlossen(self):
        """Ereignis «closed» des Hauptfensters (eigener Thread von pywebview)."""
        self.ereignisse.append("haupt_closed")
        with self._sperre:
            self.beendet = True
            status = self.status
        if status is not None:
            log("Hauptfenster geschlossen – schliesse Statusfenster")
            status.destroy()


class HauptApi:
    def __init__(self):
        self._verwaltung = None

    def oeffnen(self):
        return self._verwaltung.oeffnen()

    def haupt_nur(self):
        return "haupt"


class StatusApi:
    def lesen(self):
        return {"ok": True, "daten": "status"}


# ------------------------------------------------------------------ Rückfrage über die Windows-API beantworten

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_ENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
_user32.EnumWindows.argtypes = [_ENUMPROC, wintypes.LPARAM]
_user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.IsWindowVisible.argtypes = [wintypes.HWND]
_user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
WM_COMMAND, IDOK, IDCANCEL = 0x0111, 1, 2


def rueckfrage_finden():
    gefunden = []
    eigene = os.getpid()

    def rueckruf(hwnd, _):
        pid = wintypes.DWORD()
        _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value != eigene or not _user32.IsWindowVisible(hwnd):
            return True
        klasse, titel = ctypes.create_unicode_buffer(64), ctypes.create_unicode_buffer(256)
        _user32.GetClassNameW(hwnd, klasse, 64)
        _user32.GetWindowTextW(hwnd, titel, 256)
        if klasse.value == "#32770" and titel.value == TITEL_HAUPT:
            gefunden.append(hwnd)
        return True

    _user32.EnumWindows(_ENUMPROC(rueckruf), 0)
    return gefunden[0] if gefunden else None


def rueckfrage_beantworten(knopf):
    hwnd = None
    if not warten(lambda: rueckfrage_finden() is not None, frist=10):
        return False
    hwnd = rueckfrage_finden()
    time.sleep(0.3)                                           # sichtbar lassen, dann beantworten
    return bool(_user32.PostMessageW(hwnd, WM_COMMAND, knopf, 0))


# ------------------------------------------------------------------ Ablauf

def ablauf(haupt, verwaltung, haupt_api):
    try:
        if not warten(lambda: haupt.evaluate_js("document.title") == "AP14-Haupt-bereit"):
            pruefung("Start", False, "Hauptfenster wurde nicht bereit")
            return

        # P-1: Öffnen aus einem API-Thread (JS ruft oeffnen() auf)
        haupt.evaluate_js("window.pywebview.api.oeffnen().then(function (r) { window._r1 = r; })")
        ok = warten(lambda: haupt.evaluate_js("window._r1 || ''") == "neu" and verwaltung.status is not None)
        pruefung("P-1", ok, "Statusfenster aus dem API-Thread erstellt (Rückgabe «neu»)")
        status = verwaltung.status
        if not ok:
            return
        ok = warten(lambda: status.evaluate_js("document.title") == "AP14-Status-bereit")
        pruefung("S-4a", ok, "zweite HTML-Seite geladen und pywebviewready ausgelöst")
        url = status.real_url or ""
        haupt_url = haupt.real_url or ""
        gleich = url.startswith("http://127.0.0.1:") and url.rsplit("/", 1)[0] == haupt_url.rsplit("/", 1)[0]
        pruefung("S-4b", gleich, f"vom selben lokalen Server ausgeliefert ({url!r} / {haupt_url!r})")

        # S-3: nur eigene API sichtbar
        namen = json.loads(status.evaluate_js("JSON.stringify(Object.keys(window.pywebview.api).sort())"))
        pruefung("S-3a", namen == ["lesen"], f"JS-API des Statusfensters: {namen}")
        art = status.evaluate_js("typeof window.pywebview.api.oeffnen + '/' + typeof window.pywebview.api.haupt_nur")
        pruefung("S-3b", art == "undefined/undefined", f"Methoden des Hauptfensters im Statusfenster: {art}")
        status.evaluate_js("window.pywebview.api.lesen().then(function (r) { window._l = JSON.stringify(r); })")
        ok = warten(lambda: status.evaluate_js("window._l || ''") == '{"ok": true, "daten": "status"}'
                    or status.evaluate_js("window._l || ''") == '{"ok":true,"daten":"status"}')
        pruefung("S-3c", ok, "Lesemethode des Statusfensters aufrufbar")

        # L-2: zweimal gleichzeitig öffnen
        haupt.evaluate_js("Promise.all([window.pywebview.api.oeffnen(), window.pywebview.api.oeffnen()])"
                          ".then(function (r) { window._r2 = r.join(','); })")
        ok = warten(lambda: haupt.evaluate_js("window._r2 || ''") == "vorhanden,vorhanden")
        pruefung("L-2", ok and verwaltung.erstellt == 1 and len(webview.windows) == 2,
                 f"zweimal öffnen: Rückgaben {haupt.evaluate_js('window._r2 || \"\"')!r}, erstellt {verwaltung.erstellt}, "
                 f"Fenster {len(webview.windows)}")

        # L-3: Statusfenster schliessen, Hauptfenster läuft weiter
        status.destroy()
        ok = warten(lambda: verwaltung.status is None and "status_closed" in verwaltung.ereignisse)
        weiter = warten(lambda: haupt.evaluate_js("1 + 1") == 2)
        pruefung("L-3", ok and weiter and len(webview.windows) == 1,
                 f"Statusfenster geschlossen, Hauptfenster antwortet ({weiter}), Fenster {len(webview.windows)}")

        # erneut öffnen (für L-5/L-4)
        haupt.evaluate_js("window.pywebview.api.oeffnen().then(function (r) { window._r3 = r; })")
        ok = warten(lambda: haupt.evaluate_js("window._r3 || ''") == "neu" and verwaltung.status is not None)
        pruefung("L-1", ok and verwaltung.erstellt == 2, "nach dem Schliessen erneut geöffnet (neues Fenster)")
        status = verwaltung.status
        warten(lambda: status.evaluate_js("document.title") == "AP14-Status-bereit")

        # L-5: Schliessen des Hauptfensters, Rückfrage «Abbrechen»
        t = threading.Thread(target=haupt.destroy, name="haupt-schliessen-abbrechen", daemon=True)
        t.start()
        beantwortet = rueckfrage_beantworten(IDCANCEL)
        t.join(10)
        time.sleep(0.5)
        beide = (len(webview.windows) == 2 and verwaltung.status is not None and not verwaltung.beendet
                 and "haupt_closed" not in verwaltung.ereignisse)
        antwortet = warten(lambda: haupt.evaluate_js("1 + 1") == 2 and status.evaluate_js("2 + 2") == 4)
        pruefung("L-5", beantwortet and beide and antwortet,
                 f"Rückfrage gefunden und abgebrochen ({beantwortet}); beide Fenster offen ({beide}, {antwortet})")

        # L-4: Schliessen des Hauptfensters, Rückfrage «OK»
        _phase["l4_start"] = time.monotonic()
        t = threading.Thread(target=haupt.destroy, name="haupt-schliessen-ok", daemon=True)
        t.start()
        beantwortet = rueckfrage_beantworten(IDOK)
        _phase["l4_beantwortet"] = beantwortet
        if _phase.get("ohne"):
            geschlossen = warten(lambda: "haupt_closed" in verwaltung.ereignisse, frist=10)
            time.sleep(OHNE_WARTEN_S)
            offen = verwaltung.status is not None and len(webview.windows) == 1 and webview.windows[0] is status
            antwortet = warten(lambda: status.evaluate_js("3 + 3") == 6, frist=3)
            _phase["p2"] = beantwortet and geschlossen and offen and antwortet
            _phase["p2_text"] = (f"ohne Massnahme: Hauptfenster geschlossen ({geschlossen}); {OHNE_WARTEN_S} s danach "
                                 f"Statusfenster noch offen und antwortet ({offen}, {antwortet}); webview.start() "
                                 f"noch nicht zurückgekehrt")
            log(_phase["p2_text"] + " – Skript schliesst das Statusfenster jetzt selbst")
            status.destroy()
            return
        ok = warten(lambda: verwaltung.beendet)
        abgelehnt = verwaltung.oeffnen() if ok else None
        pruefung("L-6", abgelehnt == "abgelehnt", f"Öffnen nach Beginn des Beendens: {abgelehnt!r}")
    except Exception as e:                                    # noqa: BLE001
        pruefung("Ablauf", False, f"Ausnahme {type(e).__name__}: {e}")
        for f in list(webview.windows):
            try:
                f.destroy()
            except Exception:                                 # noqa: BLE001
                pass


_phase = {}
PYWEBVIEW = importlib.metadata.version("pywebview")
OHNE_WARTEN_S = 5


def main(argv=None):
    p = argparse.ArgumentParser(description="AP14.1 – Machbarkeitstest zweites pywebview-Fenster")
    p.add_argument("--ergebnis", help="Ergebnis zusätzlich als JSON-Datei schreiben")
    p.add_argument("--ohne-massnahme", action="store_true", help="Gegenprobe P-2: kein Handler für «closed»")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    _phase["ohne"] = a.ohne_massnahme

    def wachhund():
        time.sleep(WACHHUND_S)
        log(f"WACHHUND: webview.start() ist nach {WACHHUND_S} s nicht zurückgekehrt – Abbruch mit Exit-Code 3")
        schreiben(a.ergebnis, 3)
        os._exit(3)

    threading.Thread(target=wachhund, name="wachhund", daemon=True).start()
    log(f"pywebview {PYWEBVIEW}, Python {sys.version.split()[0]}")
    with tempfile.TemporaryDirectory(prefix="ap14_1_") as ordner:
        haupt_pfad, status_pfad = Path(ordner) / "haupt.html", Path(ordner) / "status.html"
        haupt_pfad.write_text(HAUPT_HTML, encoding="utf-8")
        status_pfad.write_text(STATUS_HTML, encoding="utf-8")
        verwaltung = Fensterverwaltung(str(status_pfad))
        haupt_api = HauptApi()
        haupt_api._verwaltung = verwaltung
        haupt = webview.create_window(TITEL_HAUPT, url=str(haupt_pfad), js_api=haupt_api, width=900, height=600,
                                      confirm_close=True, localization={"global.quitConfirmation": RUECKFRAGE})
        if a.ohne_massnahme:
            haupt.events.closed += lambda: verwaltung.ereignisse.append("haupt_closed")
        else:
            haupt.events.closed += verwaltung.haupt_geschlossen
        t0 = time.monotonic()
        webview.start(ablauf, (haupt, verwaltung, haupt_api), debug=False)
        dauer = time.monotonic() - (_phase.get("l4_start") or t0)
        log(f"webview.start() zurückgekehrt; Ereignisse {verwaltung.ereignisse}")
        if a.ohne_massnahme:
            pruefung("P-2", _phase.get("p2") is True, _phase.get("p2_text", "Gegenprobe nicht erreicht"))
        else:
            ok = (_phase.get("l4_beantwortet") is True and len(webview.windows) == 0
                  and verwaltung.ereignisse[-2:] == ["haupt_closed", "status_closed"])
            pruefung("L-4", ok, f"Rückfrage bestätigt, Statusfenster mit geschlossen, webview.start() nach {dauer:.2f} s "
                                f"zurück")
    code = 0 if _ergebnisse and all(e["ok"] for e in _ergebnisse) else 1
    schreiben(a.ergebnis, code)
    log(f"Ergebnis: {sum(e['ok'] for e in _ergebnisse)}/{len(_ergebnisse)} bestanden, Exit-Code {code}")
    return code


def schreiben(pfad, code):
    if not pfad:
        return
    daten = {"exit_code": code, "pywebview": PYWEBVIEW, "python": sys.version.split()[0],
             "pruefungen": _ergebnisse, "protokoll": _protokoll}
    Path(pfad).write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sys.exit(main())

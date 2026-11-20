"""
AP1.4 – Testprogramm für die EXE-Paketierung der Bibliotheken

Wird mit PyInstaller als Fenster-Anwendung (onedir, ohne Konsole) gebaut und prüft
innerhalb der EXE: sqlite3, xknx (DPT), paho-mqtt (Verbindung zum Testbroker),
tkinter und pywebview (Fenster mit JavaScript-Aufruf).

Ergebnisse werden als JSON in die mit --ergebnis angegebene Datei geschrieben, weil eine
Fenster-Anwendung keine Konsole hat.
"""

import json
import sqlite3
import sys
import threading
import time
import traceback
import uuid
from importlib.metadata import version

ergebnisse = []


def test(nr, name, funktion):
    try:
        info = funktion()
        ergebnisse.append({"nr": nr, "name": name, "ok": True, "info": info})
    except Exception as e:
        ergebnisse.append({"nr": nr, "name": name, "ok": False,
                           "info": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()})


def b1():
    eingefroren = getattr(sys, "frozen", False)
    if not eingefroren:
        raise AssertionError("läuft nicht als EXE (sys.frozen fehlt)")
    return f"sys.frozen=True, sys.executable={sys.executable}, Python {sys.version.split()[0]}"


def b2():
    with sqlite3.connect(":memory:") as con:
        con.execute("CREATE TABLE t (x TEXT)")
        con.execute("INSERT INTO t VALUES ('Büro')")
        wert = con.execute("SELECT x FROM t").fetchone()[0]
    if wert != "Büro":
        raise AssertionError(wert)
    return f"SQLite {sqlite3.sqlite_version}: Tabelle angelegt, Umlaut gelesen"


def b3():
    from xknx import XKNX
    from xknx.dpt import DPTBase
    XKNX()
    t = DPTBase.parse_transcoder("5.001")
    if t.from_knx(t.to_knx(50)) != 50:
        raise AssertionError("DPT 5.001")
    return f"xknx {version('xknx')}: XKNX-Objekt erstellt, DPT 5.001 umgewandelt"


def b4():
    import paho.mqtt.client as mqtt
    from paho.mqtt.enums import CallbackAPIVersion
    verbunden = threading.Event()
    getrennt = threading.Event()
    c = mqtt.Client(CallbackAPIVersion.VERSION2, client_id=f"B-TGA-23-T-a-ap14-exe-{uuid.uuid4().hex[:6]}")
    c.on_connect = lambda *a: verbunden.set()
    c.on_disconnect = lambda *a: getrennt.set()
    c.connect("test.mosquitto.org", 1883, keepalive=30)
    c.loop_start()
    if not verbunden.wait(15):
        raise AssertionError("keine Verbindung")
    c.disconnect()
    getrennt.wait(10)
    c.loop_stop()
    return f"paho-mqtt {version('paho-mqtt')}: verbunden mit test.mosquitto.org und sauber getrennt"


def b5():
    import tkinter as tk
    root = tk.Tk()
    root.title("AP1.4 Tkinter")
    tk.Label(root, text="Tkinter in der EXE").pack()
    root.update()
    tk_version = tk.TkVersion
    root.destroy()
    return f"tkinter (Tk {tk_version}): Fenster erstellt und geschlossen"


def b6():
    import webview
    ergebnis = {}

    def ablauf(window):
        try:
            for _ in range(100):
                try:
                    if window.evaluate_js("document.readyState") == "complete":
                        break
                except Exception:
                    pass
                time.sleep(0.1)
            ergebnis["js"] = window.evaluate_js("21 * 2")
            ergebnis["ua"] = window.evaluate_js("navigator.userAgent")
            ergebnis["renderer"] = getattr(webview, "renderer", None)
        finally:
            window.destroy()

    w = webview.create_window("AP1.4 pywebview", html="<h1>pywebview in der EXE</h1>", width=400, height=200)
    webview.start(ablauf, w)
    if ergebnis.get("js") != 42:
        raise AssertionError(f"evaluate_js lieferte {ergebnis.get('js')!r}")
    if ergebnis.get("renderer") != "edgechromium":
        raise AssertionError(f"Renderer {ergebnis.get('renderer')}")
    return f"pywebview {version('pywebview')}: Fenster, JavaScript 21*2={ergebnis['js']}, Renderer {ergebnis['renderer']}"


def main():
    ziel = sys.argv[sys.argv.index("--ergebnis") + 1] if "--ergebnis" in sys.argv else None
    start = time.perf_counter()
    test("B1", "Als EXE gestartet", b1)
    test("B2", "sqlite3", b2)
    test("B3", "xknx", b3)
    test("B4", "paho-mqtt", b4)
    test("B5", "tkinter", b5)
    test("B6", "pywebview", b6)
    daten = {"dauer_s": round(time.perf_counter() - start, 2), "ergebnisse": ergebnisse}
    if ziel:
        with open(ziel, "w", encoding="utf-8") as f:
            json.dump(daten, f, ensure_ascii=False, indent=2)
    sys.exit(0 if all(e["ok"] for e in ergebnisse) else 1)


if __name__ == "__main__":
    main()

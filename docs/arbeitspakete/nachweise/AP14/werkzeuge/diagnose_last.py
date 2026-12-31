"""
AP14 Diagnose (nur messen, keine Dateiänderung): CPU der WebView2-Prozesse des Statusfensters je Zustand.
Offline wie der Selbsttest (FakeClient, 10 Teams, Daten alle 5 s). Zustände:
  A  10 Teams ohne Störung                       (keine Animation)
  B  10 Teams, Team 3 Störung                     (Puls-Animation aktiv)
  C  wie B, Animation per evaluate_js abgeschaltet (nur im laufenden Fenster, Datei unverändert)
  D  wie B, Abfrage angehalten (kein Neuaufbau), Animation aktiv
"""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
import tempfile

PROJEKT = Path(sys.argv[1])
DAUER = float(sys.argv[2]) if len(sys.argv) > 2 else 30
sys.path.insert(0, str(PROJEKT / "tests" / "dozent"))
sys.path.insert(0, str(PROJEKT / "src"))
import statusanzeige_selbsttest as st  # noqa: E402
from statusanzeige_selbsttest import FakeClient, Einspeisung, warten, BASIS  # noqa: E402
import webview  # noqa: E402
from dozent import app, monitor as mm  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
ERG = {}


def webview2_cpu():
    befehl = ("Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,Name,KernelModeTime,"
              "UserModeTime | ConvertTo-Json -Compress")
    liste = json.loads(subprocess.run(["powershell", "-NoProfile", "-Command", befehl], capture_output=True,
                                      text=True, creationflags=subprocess.CREATE_NO_WINDOW).stdout)
    kinder, offen, summe = {}, [os.getpid()], 0.0
    for x in liste:
        kinder.setdefault(x["ParentProcessId"], []).append(x)
    while offen:
        for k in kinder.get(offen.pop(), []):
            offen.append(k["ProcessId"])
            if k["Name"].lower().startswith("msedgewebview2"):
                summe += (k["KernelModeTime"] + k["UserModeTime"]) / 1e7
    return summe


def messen(name, speisen):
    stopp = threading.Event()

    def takt():
        while not stopp.is_set():
            speisen()
            stopp.wait(5)
    t = threading.Thread(target=takt, daemon=True)
    t.start()
    time.sleep(3)
    a, t0 = webview2_cpu(), time.monotonic()
    time.sleep(DAUER)
    b, t1 = webview2_cpu(), time.monotonic()
    stopp.set()
    ERG[name] = round(100 * (b - a) / (t1 - t0), 1)
    print(f"{name}: WebView2 {b - a:.2f} s CPU in {t1 - t0:.1f} s = {ERG[name]} % eines Kerns", flush=True)


def main():
    FakeClient.instanzen = []
    with tempfile.TemporaryDirectory() as ordner:
        monitor = mm.MqttMonitor(client_klasse=FakeClient)
        v, api, _ = app.vorbereiten(Path(ordner) / "d.db", monitor=monitor)
        monitor.konfigurieren({"host": "x.invalid", "port": 1883, "basis": BASIS})
        c = FakeClient.instanzen[-1]
        c.verbinde()
        c.abo_bestaetigt()
        haupt = app.fenster_erstellen(api)
        app.statusanzeige_einrichten(api, haupt)
        e = Einspeisung(c)

        def ablauf():
            try:
                warten(lambda: haupt.evaluate_js("!document.getElementById('btn-statusanzeige').disabled"), 30)
                haupt.evaluate_js("document.getElementById('btn-statusanzeige').click()")
                sf = api._statusfenster
                warten(lambda: sf._fenster is not None and sf._fenster.evaluate_js("document.body.dataset.bereit") == "ja", 20)
                s = sf._fenster
                for n in range(1, 11):
                    e.online(n)
                messen("A_ohne_stoerung", lambda: [e.satz(n, stoerung_aktiv=False) for n in range(1, 11)])
                messen("B_stoerung_puls", lambda: [e.satz(n, stoerung_aktiv=(n == 3)) for n in range(1, 11)])
                s.evaluate_js("(() => { const x = document.createElement('style'); x.id = 'diag';"
                              " x.textContent = '*{animation:none !important}'; document.head.append(x); })()")
                messen("C_stoerung_ohne_animation", lambda: [e.satz(n, stoerung_aktiv=(n == 3)) for n in range(1, 11)])
                s.evaluate_js("document.getElementById('diag').remove(); clearTimeout(st_timer_dummy = 0);")
                s.evaluate_js("st.bereit = true; st.laeuft = true; clearTimeout(st.timer);")   # Abfrage anhalten
                messen("D_puls_ohne_neuaufbau", lambda: None)
                s.evaluate_js("(() => { const x = document.createElement('style');"
                              " x.textContent = '*{animation:none !important}'; document.head.append(x); })()")
                messen("E_ohne_neuaufbau_ohne_animation", lambda: None)
            finally:
                for f in list(webview.windows):
                    f.confirm_close = False
                    f.destroy()
        webview.start(ablauf)
        app.monitor_herunterfahren(api)
        app.simulatoren_herunterfahren(api)
    print(json.dumps(ERG, ensure_ascii=False))


main()

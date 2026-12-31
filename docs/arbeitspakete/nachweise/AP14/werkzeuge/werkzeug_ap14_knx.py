"""
AP14.8 Realtest R-2 – Statusanzeige mit einer echten Bridge an KNX Virtual (G1: genau ein Tunnel).

Aufbau wie AP9 Lauf 5: eigene Mosquitto-Instanz nur auf 127.0.0.1:1883; eine Bridge (Team 1) als eigener Prozess in
der AP9-Hülle (regulärer Stopp mit CTRL_BREAK), eingerichtet mit --einrichten, KNX-Ziel 127.0.0.1:3671, Mapping
config/test/mehrteam_v3_team1.json (nur gelesen); dasselbe Mapping als Team-Mapping in der Test-Datenbank der
Dozenten-Anwendung. Der Stimulus (…/set) kommt vom Testclient des Werkzeugs, nie von der Dozenten-Anwendung.

R-2a Bridge online, KNX verbunden (bridge.log); Statusfenster «Bridge (MQTT-Verbindung): online»
R-2b Befehl EIN → KNX-Rückmeldung «Büro Status» als LED «ein», bestätigt
R-2c Befehl AUS → LED «aus»
R-2d Bridge regulär gestoppt → «offline», Wert «Bridge offline»
R-2e Broker-Log: eine Client-ID der Dozenten-Anwendung, kein PUBLISH von ihr
"""

import argparse
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--projekt", required=True)
p.add_argument("--aus", required=True)
p.add_argument("--mosquitto", required=True)
p.add_argument("--huelle", required=True)
ARGS = p.parse_args()

AUS = Path(ARGS.aus).resolve()
AUS.mkdir(parents=True, exist_ok=True)
(AUS / "localappdata").mkdir(exist_ok=True)
os.environ["LOCALAPPDATA"] = str(AUS / "localappdata")
PROJEKT = Path(ARGS.projekt).resolve()
sys.path.insert(0, str(PROJEKT / "tests" / "dozent"))
sys.path.insert(0, str(PROJEKT / "src"))

import paho.mqtt.client as paho  # noqa: E402
import webview  # noqa: E402
from statusanzeige_selbsttest import aufnahme, rueckfrage_beantworten, IDOK  # noqa: E402

from bridge import einstellungen  # noqa: E402
from bridge.aktive_konfig import AktiveKonfiguration  # noqa: E402
from bridge.engine import EngineTabelle, MappingEngine  # noqa: E402
from common import mapping, topics  # noqa: E402
from dozent import app  # noqa: E402
from dozent import statusanzeige as sa  # noqa: E402

PY = sys.executable
BASIS = topics.BASIS_STANDARD
HOST, PORT = "127.0.0.1", 1883
KV = ("127.0.0.1", 3671)
V3 = PROJEKT / "config" / "test" / "mehrteam_v3_team1.json"
STAMM = AUS / "teams"
KIND_ENV = {"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
_ergebnisse, _protokoll = [], []
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def log(text):
    zeile = f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {text}"
    _protokoll.append(zeile)
    print(zeile, flush=True)


def pruefung(nr, ok, text):
    _ergebnisse.append({"nr": nr, "ok": bool(ok), "text": text})
    log(f"{nr}: {'BESTANDEN' if ok else 'NICHT BESTANDEN'} – {text}")


def warten(bedingung, frist=30, takt=0.2):
    ende = time.monotonic() + frist
    while time.monotonic() < ende:
        try:
            if bedingung():
                return True
        except Exception:                                     # noqa: BLE001
            pass
        time.sleep(takt)
    return False


def andere_bridges():
    befehl = ("Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Select-Object ProcessId,CommandLine "
              "| ConvertTo-Json -Compress")
    roh = subprocess.run(["powershell", "-NoProfile", "-Command", befehl], capture_output=True, text=True,
                         creationflags=subprocess.CREATE_NO_WINDOW).stdout.strip()
    liste = json.loads(roh) if roh else []
    liste = liste if isinstance(liste, list) else [liste]
    return [x["ProcessId"] for x in liste if x.get("CommandLine") and "-m bridge" in x["CommandLine"]
            or (x.get("CommandLine") or "").find("bridge.exe") >= 0]


def udp_belegt(port):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.bind(("0.0.0.0", port))
            return False
        except OSError:
            return True


class Bridge:
    def __init__(self):
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0
        befehl = [PY, "-B", "-m", "bridge", "--team", "1", "--konfig", str(STAMM)]
        self.konsole = AUS / "konsole_team1.txt"
        self.exit = None
        self.huelle = subprocess.Popen(
            [PY, "-B", ARGS.huelle, json.dumps({"befehl": befehl, "cwd": str(PROJEKT / "src"), "env": KIND_ENV}),
             str(self.konsole)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
            creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=si, env={**os.environ, **KIND_ENV})
        self.pid = json.loads(self.huelle.stdout.readline())["pid"]
        threading.Thread(target=self._lesen, daemon=True).start()
        log(f"Bridge Team 1 gestartet (PID {self.pid})")

    def _lesen(self):
        for zeile in self.huelle.stdout:
            try:
                d = json.loads(zeile)
            except json.JSONDecodeError:
                continue
            if "exit" in d:
                self.exit = d["exit"]

    def stoppen(self):
        if self.exit is None and self.huelle.poll() is None:
            self.huelle.stdin.write("stopp\n")
            self.huelle.stdin.flush()
        warten(lambda: self.exit is not None, 30)
        log(f"Bridge Team 1 beendet (Exit-Code {self.exit})")
        return self.exit

    def log_text(self):
        datei = STAMM / "team1" / "bridge.log"
        return datei.read_text(encoding="utf-8", errors="replace") if datei.exists() else ""


class Lauf:
    def __init__(self, haupt, api, bridge, client):
        self.haupt, self.api, self.bridge, self.client = haupt, api, bridge, client
        self.sf = api._statusfenster

    @property
    def status(self):
        return self.sf._fenster

    def js(self, a):
        return self.status.evaluate_js(a)

    def bridge_daten(self):
        return json.loads(self.js(
            "JSON.stringify((() => { const k = document.querySelector('[data-team=\"1\"]');"
            " const zeilen = [...k.querySelectorAll('.bridge-zeilen > span')].map(s => s.textContent);"
            " const led = [...k.querySelectorAll('.bridge .led')].map(l => l.className);"
            " return {text: k.textContent, zeilen: zeilen, led: led}; })())"))

    def senden(self, wert):
        topic = f"{BASIS}/team1/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/set"
        self.client.publish(topic, wert, qos=1, retain=False).wait_for_publish(5)
        log(f"Stimulus des Werkzeugs: {topic} = {wert}")

    def lauf(self):
        warten(lambda: self.haupt.evaluate_js("!document.getElementById('btn-statusanzeige').disabled"), 30)
        self.haupt.evaluate_js("document.getElementById('btn-statusanzeige').click()")
        if not warten(lambda: self.status is not None and self.js("document.body.dataset.bereit") == "ja", 20):
            pruefung("Start", False, "Statusfenster nicht geöffnet")
            return
        knx = warten(lambda: "KNX verbunden" in self.bridge.log_text(), 60)
        online = warten(lambda: "Bridge(MQTT-Verbindung):online" in self.bridge_daten()["text"].replace(" ", ""), 30)
        pruefung("R-2a", knx and online, f"KNX verbunden (bridge.log): {knx}; Statusfenster Bridge online: {online}")
        self.senden("ON")
        ok = warten(lambda: any("led-ein" in c for c in self.bridge_daten()["led"]), 20)
        d = self.bridge_daten()
        pruefung("R-2b", ok and "Büro Status" in d["text"] and "✓ bestätigt" in d["text"],
                 f"Rückmeldung EIN als LED: {d['zeilen']}")
        self.bild = aufnahme(sa.TITEL, AUS / "ap14_real_knx_ein.png")
        self.senden("OFF")
        ok = warten(lambda: any("led-aus" in c for c in self.bridge_daten()["led"]), 20)
        pruefung("R-2c", ok, f"Rückmeldung AUS als LED: {self.bridge_daten()['zeilen']}")
        code = self.bridge.stoppen()
        ok = warten(lambda: "Bridge(MQTT-Verbindung):offline" in self.bridge_daten()["text"].replace(" ", "")
                    and "Bridge offline" in self.bridge_daten()["text"], 20)
        pruefung("R-2d", ok and code == 0, f"Bridge regulär beendet (Exit-Code {code}); Anzeige offline: {ok}")
        aufnahme(sa.TITEL, AUS / "ap14_real_knx_bridge_offline.png")
        threading.Thread(target=self.haupt.destroy, daemon=True).start()
        pruefung("R-Ende", rueckfrage_beantworten(IDOK), "Hauptfenster geschlossen (Rückfrage OK)")


def main():
    log(f"Werkzeug AP14 R-2 – Python {sys.version.split()[0]}")
    threading.Thread(target=lambda: (time.sleep(600), log("Wachhund"), os._exit(3)), daemon=True).start()
    with socket.socket() as s:
        if s.connect_ex((HOST, PORT)) == 0:
            log("Port 1883 belegt – Abbruch ohne Änderung")
            return 2
    if not udp_belegt(KV[1]):
        log("Auf UDP 3671 lauscht nichts (KNX Virtual nicht gestartet) – Abbruch")
        return 2
    fremd = andere_bridges()
    if fremd:
        log(f"G1: andere Bridge-Prozesse laufen {fremd} – Abbruch")
        return 2
    conf = AUS / "mosquitto_1.conf"
    conf.write_text(f"listener {PORT} {HOST}\nallow_anonymous true\npersistence false\n"
                    f"log_dest file {(AUS / 'mosquitto_1.log').as_posix()}\nlog_type all\n"
                    "log_timestamp_format %H:%M:%S\n", encoding="utf-8", newline="\n")
    broker = subprocess.Popen([ARGS.mosquitto, "-c", str(conf)], creationflags=subprocess.CREATE_NO_WINDOW)
    time.sleep(1.5)
    bridge = None
    client = paho.Client(paho.CallbackAPIVersion.VERSION2, client_id="ap14-werkzeug-stimulus")
    try:
        r = subprocess.run([PY, "-B", "-m", "bridge", "--einrichten", "--team", "1", "--broker", HOST, "--knx",
                            f"{KV[0]}:{KV[1]}", "--konfig", str(STAMM)], cwd=PROJEKT / "src", capture_output=True,
                           text=True, encoding="utf-8", errors="replace", env={**os.environ, **KIND_ENV}, timeout=30,
                           stdin=subprocess.DEVNULL)
        log(f"einrichten: Exit-Code {r.returncode} {r.stderr.strip()[-200:]}")
        leer = mapping.MappingKonfiguration(name="leer", team=1)
        ordner = STAMM / "team1"
        ak = AktiveKonfiguration(einstellungen.pfad_aktive_konfig(1, ordner), 1,
                                 MappingEngine(EngineTabelle.aus_konfiguration(leer)))
        log(f"Bridge-Mapping übernommen: {ak.uebernehmen(V3).ok}")
        verwaltung, api, _ = app.vorbereiten(AUS / "dozent.db")
        vorschau = verwaltung.import_lesen(str(V3), "team", 1)
        erg = verwaltung.import_uebernehmen("team", vorschau["daten"], 1, 0, False, False, False)
        log(f"Team-Mapping in der Dozenten-Anwendung: Version {erg.get('version')}")
        for n in range(1, 11):
            api.team_speichern(n, f"Team {n}", n == 1, None, None)
        log(f"Broker gespeichert: {api.broker_speichern(HOST, PORT, BASIS)['ok']}")
        client.connect(HOST, PORT)
        client.loop_start()
        bridge = Bridge()
        haupt = app.fenster_erstellen(api)
        pruefung("R-0", app.statusanzeige_einrichten(api, haupt) is not None, "Statusanzeige eingerichtet")
        app.monitor_starten(api)
        lauf = Lauf(haupt, api, bridge, client)

        def ablauf():
            try:
                lauf.lauf()
            except Exception as e:                            # noqa: BLE001
                pruefung("Abbruch", False, f"{type(e).__name__}: {e}")
                for f in list(webview.windows):
                    try:
                        f.confirm_close = False
                        f.destroy()
                    except Exception:                         # noqa: BLE001
                        pass

        webview.start(ablauf)
        app.monitor_herunterfahren(api)
        app.simulatoren_herunterfahren(api)
    finally:
        if bridge is not None and bridge.exit is None:
            bridge.stoppen()
        client.loop_stop()
        client.disconnect()
        broker.terminate()
        broker.wait(10)
        log(f"Broker gestoppt (Exit-Code {broker.returncode})")
    text = (AUS / "mosquitto_1.log").read_text(encoding="utf-8", errors="replace")
    dz = sorted(set(re.findall(r"New client connected from \S+ as (ga-dz-\S+)", text)))
    pub = len(re.findall(r"Received PUBLISH from ga-dz-", text))
    pruefung("R-2e", len(dz) == 1 and pub == 0, f"Broker-Log: Dozenten-Client-IDs {dz}, PUBLISH von ihr {pub}")
    bestanden = sum(e["ok"] for e in _ergebnisse)
    log(f"Ergebnis: {bestanden}/{len(_ergebnisse)} bestanden")
    (AUS / "ergebnis.json").write_text(json.dumps({"ergebnisse": _ergebnisse, "protokoll": _protokoll},
                                                  ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return 0 if bestanden == len(_ergebnisse) else 1


if __name__ == "__main__":
    sys.exit(main())

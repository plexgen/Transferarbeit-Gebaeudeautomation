"""
AP14.8 Realtest-Werkzeug (R-1, R-3, R-4, R-5) – Statusanzeige mit echtem Broker und echten Simulatoren.

Aufbau wie AP9: eigene Mosquitto-Instanz nur auf 127.0.0.1:1883 (anonym, ohne Persistenz, log_type all, temporäre
Konfiguration im Ausgabeordner); Dienst «mosquitto» bleibt unberührt. Dozenten-Anwendung aus dem Quelltext
(app.vorbereiten, fenster_erstellen, statusanzeige_einrichten) mit echtem MqttMonitor (Paho) und echter
Simulatorverwaltung; Test-Datenbank und LOCALAPPDATA im Ausgabeordner. Kein KNX.

R-1  3 Simulatoren: Statusfenster zeigt alle Werte aktuell; eine Client-ID der Dozenten-Anwendung; nichts von ihr
     veröffentlicht (Broker-Log)
R-3  Filterstörung real (Startwert betriebsstunden 48 für Team 3): Störung hervorgehoben, Text wörtlich
R-4  Broker gestoppt und neu gestartet: Band, «Keine Verbindung», danach «vor Unterbruch» und wieder aktuell
R-5  10 Simulatoren: CPU-Zeit und Working Set mit offenem und mit geschlossenem Statusfenster (nur gemessen)

Aufruf:  python werkzeug_ap14.py --projekt <Repo> --aus <Ordner> --mosquitto <mosquitto.exe>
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
p.add_argument("--messung_s", type=float, default=60.0)
ARGS = p.parse_args()

AUS = Path(ARGS.aus).resolve()
AUS.mkdir(parents=True, exist_ok=True)
(AUS / "localappdata").mkdir(exist_ok=True)
os.environ["LOCALAPPDATA"] = str(AUS / "localappdata")          # wie AP9: nichts im echten Benutzerprofil
PROJEKT = Path(ARGS.projekt).resolve()
sys.path.insert(0, str(PROJEKT / "tests" / "dozent"))
sys.path.insert(0, str(PROJEKT / "src"))

import webview  # noqa: E402
from statusanzeige_selbsttest import aufnahme, rueckfrage_beantworten, IDOK  # noqa: E402

from dozent import app  # noqa: E402
from dozent import statusanzeige as sa  # noqa: E402

BASIS = "Realtest-AP14"
HOST, PORT = "127.0.0.1", 1883
WACHHUND_S = 900
_ergebnisse, _protokoll, _messungen = [], [], {}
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


# ------------------------------------------------------------------ Broker

class Broker:
    def __init__(self):
        self.nr = 0
        self.proz = None

    def starten(self):
        self.nr += 1
        conf = AUS / f"mosquitto_{self.nr}.conf"
        logdatei = AUS / f"mosquitto_{self.nr}.log"
        conf.write_text(f"listener {PORT} {HOST}\nallow_anonymous true\npersistence false\n"
                        f"log_dest file {logdatei.as_posix()}\nlog_type all\nlog_timestamp_format %H:%M:%S\n",
                        encoding="utf-8", newline="\n")
        self.proz = subprocess.Popen([ARGS.mosquitto, "-c", str(conf)], creationflags=subprocess.CREATE_NO_WINDOW)
        ok = warten(lambda: _port_offen(), 10)
        log(f"Broker {self.nr} gestartet (PID {self.proz.pid}, bereit: {ok})")
        return ok

    def stoppen(self):
        if self.proz and self.proz.poll() is None:
            self.proz.terminate()
            self.proz.wait(10)
            log(f"Broker {self.nr} gestoppt (Exit-Code {self.proz.returncode})")

    def log_text(self, nr=None):
        datei = AUS / f"mosquitto_{nr or self.nr}.log"
        return datei.read_text(encoding="utf-8", errors="replace") if datei.exists() else ""


def _port_offen():
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex((HOST, PORT)) == 0


def _port_frei():
    with socket.socket() as s:
        try:
            s.bind((HOST, PORT))
            return True
        except OSError:
            return False


# ------------------------------------------------------------------ Messung (Win32_Process)

def prozesse():
    befehl = ("Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,Name,KernelModeTime,"
              "UserModeTime,WorkingSetSize | ConvertTo-Json -Compress")
    roh = subprocess.run(["powershell", "-NoProfile", "-Command", befehl], capture_output=True, text=True,
                         creationflags=subprocess.CREATE_NO_WINDOW).stdout
    return json.loads(roh)


def baum(liste, wurzel):
    kinder = {}
    for p_ in liste:
        kinder.setdefault(p_["ParentProcessId"], []).append(p_)
    ergebnis, offen = [], [wurzel]
    while offen:
        pid = offen.pop()
        for k in kinder.get(pid, []):
            if k["ProcessId"] != pid:
                ergebnis.append(k)
                offen.append(k["ProcessId"])
    return ergebnis


def schnappschuss():
    liste = prozesse()
    eigen = next(p_ for p_ in liste if p_["ProcessId"] == os.getpid())
    nachkommen = baum(liste, os.getpid())
    gruppen = {"dozent_python": [eigen], "webview2": [], "simulatoren": [], "andere": []}
    for p_ in nachkommen:
        name = p_["Name"].lower()
        if name.startswith("msedgewebview2"):
            gruppen["webview2"].append(p_)
        elif name.startswith("python"):
            gruppen["simulatoren"].append(p_)
        else:
            gruppen["andere"].append(p_)
    return {g: {"anzahl": len(v), "cpu_s": sum((x["KernelModeTime"] + x["UserModeTime"]) / 1e7 for x in v),
                "working_set_mb": sum(x["WorkingSetSize"] for x in v) / 2 ** 20,
                "pids": sorted(x["ProcessId"] for x in v)} for g, v in gruppen.items()}


def messen(name, dauer):
    a, t0 = schnappschuss(), time.monotonic()
    time.sleep(dauer)
    b, t1 = schnappschuss(), time.monotonic()
    ergebnis = {"dauer_s": round(t1 - t0, 2)}
    for g in a:
        gemeinsame = set(a[g]["pids"]) & set(b[g]["pids"])
        ergebnis[g] = {"anzahl": b[g]["anzahl"], "pids_gleich": a[g]["pids"] == b[g]["pids"],
                       "cpu_s": round(b[g]["cpu_s"] - a[g]["cpu_s"], 3),
                       "kernanteil_prozent": round(100 * (b[g]["cpu_s"] - a[g]["cpu_s"]) / (t1 - t0), 2),
                       "working_set_mb": round(b[g]["working_set_mb"], 1), "gemeinsame_pids": len(gemeinsame)}
    _messungen[name] = ergebnis
    log(f"Messung {name}: " + json.dumps(ergebnis, ensure_ascii=False))
    return ergebnis


# ------------------------------------------------------------------ Ablauf

class Lauf:
    def __init__(self, haupt, api, broker):
        self.haupt, self.api, self.broker = haupt, api, broker
        self.sf = api._statusfenster

    @property
    def status(self):
        return self.sf._fenster

    def js(self, a):
        return self.status.evaluate_js(a)

    def daten(self):
        return json.loads(self.js("JSON.stringify([...document.querySelectorAll('#st-raster .kachel')].map(k => ({"
                                  "team: k.dataset.team, klasse: k.className,"
                                  " fuss: (k.querySelector('.kachel-fuss') || {}).textContent,"
                                  " meldung: (k.querySelector('.meldung .text') || {}).textContent,"
                                  " striche: [...k.querySelectorAll('.wert-zahl')].filter(z => z.textContent === '–').length,"
                                  " text: k.textContent})))"))

    def bild(self, name):
        log(f"Bildschirmaufnahme {name}: {'geschrieben' if aufnahme(sa.TITEL, AUS / name) else 'fehlgeschlagen'}")

    def teams(self, aktive, startwerte=None):
        for n in range(1, 11):
            sw = (startwerte or {}).get(n)
            r = self.api.team_speichern(n, f"Team {n}", n in aktive, 100 + n, sw)
            assert r["ok"], r

    def starten(self, teams):
        for n in teams:
            r = self.api.simulator_starten(n)
            log(f"Simulator {n} starten: ok={r['ok']} {r['fehler'] or ''}")

    def alle_aktuell(self, anzahl):
        d = self.daten()
        return (len(d) == anzahl and all(x["fuss"].startswith("Simulatordaten vor ") and "Unterbruch" not in x["fuss"]
                                          and x["striche"] == 0 and "Simulator:online" in x["text"].replace(" ", "")
                                          for x in d))

    def lauf(self):
        if not warten(lambda: self.haupt.evaluate_js("!document.getElementById('btn-statusanzeige').disabled"), 30):
            pruefung("Start", False, "Knopf nicht freigegeben")
            return
        self.haupt.evaluate_js("document.getElementById('btn-statusanzeige').click()")
        if not warten(lambda: self.status is not None and self.js("document.body.dataset.bereit") == "ja", 20):
            pruefung("Start", False, "Statusfenster nicht geöffnet")
            return

        # R-1 / R-3
        self.teams({1, 2, 3}, {3: {"betriebsstunden": 48}})
        self.starten((1, 2, 3))
        ok = warten(lambda: self.alle_aktuell(3), 40)
        d = self.daten()
        pruefung("R-1a", ok, "3 Teams: alle 17 Werte vorhanden, aktuell, Simulator online "
                 + str([(x["team"], x["fuss"]) for x in d]))
        ok = warten(lambda: "kachel-stoerung" in self.daten()[2]["klasse"], 40)
        d = self.daten()
        pruefung("R-3a", ok and d[2]["meldung"].startswith("ALARM:") and "STÖRUNG" in d[2]["text"],
                 f"Team 3 Filterstörung: Meldung {d[2]['meldung']!r}")
        pruefung("R-3b", "Störung: Team 3" in self.js("document.getElementById('st-sammel').textContent")
                 and all("kachel-stoerung" not in x["klasse"] for x in d[:2]), "Sammelzeile, nur Team 3 hervorgehoben")
        self.bild("ap14_real_3_teams.png")
        time.sleep(6)
        text = self.broker.log_text()
        dz = sorted(set(re.findall(r"New client connected from \S+ as (ga-dz-\S+)", text)))
        pub = len(re.findall(r"Received PUBLISH from ga-dz-", text))
        pruefung("R-1b", len(dz) == 1 and pub == 0, f"Broker-Log: Client-IDs der Dozenten-Anwendung {dz}, PUBLISH von ihr: {pub}")
        sims = sorted(set(re.findall(r"New client connected from \S+ as (\S+)", text)) - set(dz))
        log(f"weitere Client-IDs: {sims}")

        # R-4 Brokerunterbruch
        self.broker.stoppen()
        ok = warten(lambda: not self.js("document.getElementById('st-band').hidden")
                    and all("Keine Verbindung zum Broker" in x["fuss"] for x in self.daten()), 20)
        pruefung("R-4a", ok, "Broker gestoppt: Band und «Keine Verbindung» in allen Kacheln")
        self.bild("ap14_real_unterbruch.png")
        time.sleep(3)
        self.broker.starten()
        ok = warten(lambda: self.js("document.getElementById('st-band').hidden"), 60)
        zwischen = [x["fuss"] for x in self.daten()]
        pruefung("R-4b", ok, f"Wiederverbindung: Band ausgeblendet; Stand {zwischen}")
        ok = warten(lambda: self.alle_aktuell(3), 60)
        pruefung("R-4c", ok, "nach der Wiederverbindung alle drei Teams wieder aktuell")
        text = self.broker.log_text()
        pruefung("R-4d", len(re.findall(r"Received PUBLISH from ga-dz-", text)) == 0
                 and len(set(re.findall(r"as (ga-dz-\S+)", text))) == 1, "Broker 2: eine Dozenten-Client-ID, kein PUBLISH")

        # R-5 zehn Simulatoren
        self.teams(set(range(1, 11)))
        self.starten(range(4, 11))
        ok = warten(lambda: len(self.daten()) == 10 and all(
            "Simulator:online" in x["text"].replace(" ", "") and x["fuss"].startswith("Simulatordaten vor ")
            and "Unterbruch" not in x["fuss"] for x in self.daten()), 90)
        pruefung("R-5a", ok, "10 Simulatoren online, alle Kacheln aktuell")
        self.bild("ap14_real_10_teams.png")
        time.sleep(10)
        messen("offen", ARGS.messung_s)
        self.status.destroy()
        warten(lambda: self.status is None, 10)
        time.sleep(5)
        messen("geschlossen", ARGS.messung_s)
        pruefung("R-5b", "offen" in _messungen and "geschlossen" in _messungen, "Messung offen/geschlossen erfasst (ohne Bewertung)")
        text = self.broker.log_text()
        pruefung("R-5c", len(re.findall(r"Received PUBLISH from ga-dz-", text)) == 0, "kein PUBLISH der Dozenten-Anwendung")

        r = self.api.simulatoren_alle_stoppen()
        log(f"alle Simulatoren stoppen: ok={r['ok']}")
        warten(lambda: all(s["zustand"] == "gestoppt" for s in self.api.simulatoren_status()["daten"]["teams"]), 30)
        self.haupt_schliessen = time.monotonic()
        threading.Thread(target=self.haupt.destroy, daemon=True).start()
        pruefung("R-Ende", rueckfrage_beantworten(IDOK), "Hauptfenster geschlossen (Rückfrage OK)")


def main():
    log(f"Werkzeug AP14 – Python {sys.version.split()[0]}")
    threading.Thread(target=lambda: (time.sleep(WACHHUND_S), log("Wachhund"), os._exit(3)), daemon=True).start()
    if not _port_frei():
        log("Port 1883 auf 127.0.0.1 belegt – Abbruch ohne Änderung")
        return 2
    broker = Broker()
    if not broker.starten():
        return 2
    try:
        verwaltung, api, _ = app.vorbereiten(AUS / "dozent.db")
        r = api.broker_speichern(HOST, PORT, BASIS)
        log(f"Broker gespeichert: ok={r['ok']}")
        haupt = app.fenster_erstellen(api)
        pruefung("R-0", app.statusanzeige_einrichten(api, haupt) is not None, "Statusanzeige eingerichtet")
        app.monitor_starten(api)
        lauf = Lauf(haupt, api, broker)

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
        broker.stoppen()
    # die PowerShell-Abfrage des Werkzeugs selbst (powershell.exe mit conhost.exe) ist kein Restprozess
    rest = [p_ for p_ in baum(prozesse(), os.getpid()) if p_["Name"].lower() not in ("powershell.exe", "conhost.exe")]
    pruefung("R-Rest", not rest, f"keine Restprozesse ({[(p_['Name'], p_['ProcessId']) for p_ in rest]})")
    bestanden = sum(e["ok"] for e in _ergebnisse)
    log(f"Ergebnis: {bestanden}/{len(_ergebnisse)} bestanden")
    (AUS / "ergebnis.json").write_text(json.dumps({"ergebnisse": _ergebnisse, "messungen": _messungen,
                                                   "protokoll": _protokoll}, ensure_ascii=False, indent=2) + "\n",
                                       encoding="utf-8", newline="\n")
    return 0 if bestanden == len(_ergebnisse) else 1


if __name__ == "__main__":
    sys.exit(main())

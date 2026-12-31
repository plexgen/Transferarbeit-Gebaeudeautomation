"""
AP10 – Prüfung der gebauten EXE-Programme (U-6). Läuft mit der Projekt-venv:

    python -B docs/arbeitspakete/nachweise/AP10/werkzeug/exe_pruefung.py PHASE [...]

Phasen: vorbereiten, simulator, dozent, bridge (einzeln oder mehrere, in dieser Reihenfolge).

Voraussetzungen: EXE aus scripts/exe_bauen.py unter %LOCALAPPDATA%\\Temp\\transferarbeit_exe\\dist; lokaler
Broker auf 127.0.0.1:1883 (keine Verbindung zu öffentlichen Brokern). KNX wird nicht verwendet; die Bridge
versucht nur 127.0.0.1:3671 (keine KNX-Software aktiv, also kein Tunnel).

Alle Programme laufen mit umgeleitetem LOCALAPPDATA im Prüfordner %LOCALAPPDATA%\\Temp\\transferarbeit_ap10\\appdata;
die echten Anwendungsdaten werden nicht berührt. Ergebnisse: Prüfordner\\ergebnis_<phase>.json und Konsole.
Bedienung der Oberflächen über Windows UI Automation (PowerShell, uia.ps1 in diesem Ordner); es werden nur
Fenster des jeweils gestarteten Prozesses angesprochen (Prozess-ID).
"""

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

HIER = Path(r"<Projekt>\docs\arbeitspakete\nachweise\AP10\werkzeug")  # AP14: Original-Werkzeugordner (uia.ps1)
PROJEKT = HIER.parents[4]
SRC = PROJEKT / "src"
sys.path.insert(0, str(SRC))

import paho.mqtt.client as mqtt  # noqa: E402

ECHT_LOCALAPPDATA = os.environ["LOCALAPPDATA"]
DIST = Path(ECHT_LOCALAPPDATA) / "Temp" / "transferarbeit_exe_ap14" / "dist"  # AP14
PRUEF = Path(ECHT_LOCALAPPDATA) / "Temp" / "transferarbeit_ap14_ap10pruefung"  # AP14
APPDATA = PRUEF / "appdata"
DOZENT_EXE = DIST / "dozent" / "dozent.exe"
BRIDGE_EXE = DIST / "bridge" / "bridge.exe"
BROKER, PORT, BASIS = "127.0.0.1", 1883, "AP10-Test"
UIA = HIER / "uia.ps1"


def umgebung():
    return dict(os.environ, LOCALAPPDATA=str(APPDATA), PYTHONIOENCODING="utf-8")


def notiz(text):
    print(f"{time.strftime('%H:%M:%S')}  {text}", flush=True)


class Mitschnitt:
    """Abonniert BASIS/# am lokalen Broker und zählt Nachrichten je Topic."""

    def __init__(self, filter_=f"{BASIS}/#"):
        self.nachrichten = []
        self._lock = threading.Lock()
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="ga-ap10-pruefung")
        self.c.on_message = self._nachricht
        self.c.connect(BROKER, PORT)
        self.c.subscribe(filter_, qos=1)
        self.c.loop_start()

    def _nachricht(self, _c, _u, m):
        with self._lock:
            self.nachrichten.append((time.time(), m.topic, m.payload.decode("utf-8", "replace"), m.retain))

    def seit(self, t0, enthaelt=""):
        """Nur live gesendete Nachrichten (keine retained-Nachrichten früherer Läufe)."""
        with self._lock:
            return [n for n in self.nachrichten if n[0] >= t0 and enthaelt in n[1] and not n[3]]

    def letzte(self, topic):
        with self._lock:
            treffer = [n for n in self.nachrichten if n[1] == topic and not n[3]]
        return treffer[-1][2] if treffer else None

    def ende(self):
        self.c.loop_stop()
        self.c.disconnect()


def warten(bedingung, sekunden, takt=0.25):
    ende = time.time() + sekunden
    while time.time() < ende:
        wert = bedingung()
        if wert:
            return wert
        time.sleep(takt)
    return bedingung()


def prozesse(name):
    """[(pid, eltern_pid, kommandozeile)] aller Prozesse mit diesem Programmnamen (Win32_Process)."""
    ps = (f"Get-CimInstance Win32_Process -Filter \"Name='{name}'\" | "
          "ForEach-Object { \"$($_.ProcessId)`t$($_.ParentProcessId)`t$($_.CommandLine)\" }")
    aus = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                         encoding="utf-8", errors="replace").stdout
    zeilen = [z.split("\t", 2) for z in aus.splitlines() if z.strip()]
    return [(int(z[0]), int(z[1]), z[2] if len(z) > 2 else "") for z in zeilen]


def uia(*args):
    """Ruft uia.ps1 auf; Ergebnis: (Exit-Code, Ausgabe)."""
    lauf = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(UIA), *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    return lauf.returncode, (lauf.stdout + lauf.stderr).strip()


def speichern(phase, daten):
    datei = PRUEF / f"ergebnis_{phase}.json"
    datei.write_text(json.dumps(daten, ensure_ascii=False, indent=2), encoding="utf-8")
    notiz(f"Ergebnis abgelegt: {datei.name}")


# ---------------------------------------------------------------------------------------------------------------
def vorbereiten():
    """Datenbank und Bridge-Konfiguration im umgeleiteten Datenordner anlegen (mit dem Code aus src/)."""
    APPDATA.mkdir(parents=True, exist_ok=True)
    os.environ["LOCALAPPDATA"] = str(APPDATA)
    try:
        from dozent.mappings import MappingVerwaltung
        from dozent.teams import TeamVerwaltung
        verwaltung, _ = MappingVerwaltung.oeffnen(None)
        tv = TeamVerwaltung(verwaltung.db)
        tv.broker_speichern(BROKER, PORT, BASIS)
        tv.team_speichern(1, "Team 1", True, 4711, None)
        db = str(verwaltung.db.pfad)
    finally:
        os.environ["LOCALAPPDATA"] = ECHT_LOCALAPPDATA
    einrichten = subprocess.run([sys.executable, "-B", "-m", "bridge", "--einrichten", "--team", "1",
                                 "--broker", f"{BROKER}:{PORT}", "--knx", "127.0.0.1:3671", "--ersetzen"],
                                cwd=str(SRC), env=umgebung(), capture_output=True, text=True, encoding="utf-8",
                                errors="replace")
    daten = {"appdata": str(APPDATA), "db": db, "broker": f"{BROKER}:{PORT}", "basis": BASIS,
             "bridge_einrichten_exit": einrichten.returncode, "bridge_einrichten_ausgabe": einrichten.stdout[-2000:]
             + einrichten.stderr[-2000:]}
    notiz(f"vorbereitet: {daten['db']}; bridge --einrichten Exit {einrichten.returncode}")
    speichern("vorbereiten", daten)
    return einrichten.returncode == 0


def simulator_direkt():
    """dozent.exe --modus simulator: Start, Nachrichten am Broker, geordneter Stopp über stdin."""
    m = Mitschnitt()
    t0 = time.time()
    befehl = [str(DOZENT_EXE), "--modus", "simulator", "2", "--broker", BROKER, "--port", str(PORT), "--basis", BASIS,
              "--seed", "4711", "--intervall", "1"]
    p = subprocess.Popen(befehl, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace", env=umgebung(), creationflags=0x08000000)
    ausgabe = []
    threading.Thread(target=lambda: ausgabe.extend(p.stdout), daemon=True).start()
    messwerte = warten(lambda: len(m.seit(t0, "/team2/hallenbad/")) >= 5, 30)
    online = m.letzte(f"{BASIS}/team2/simulator/status")
    p.stdin.write("stop\n")
    p.stdin.close()
    try:
        code = p.wait(20)
    except subprocess.TimeoutExpired:
        p.kill()
        code = "Zeitüberschreitung"
    time.sleep(1)
    daten = {"befehl": subprocess.list2cmdline(befehl), "exit": code,
             "nachrichten_team2": len(m.seit(t0, "/team2/")), "messwerte_ok": bool(messwerte),
             "status_waehrend_lauf": online, "status_nach_stopp": m.letzte(f"{BASIS}/team2/simulator/status"),
             "ausgabe": [z.rstrip() for z in ausgabe][:40]}
    m.ende()
    ok = code == 0 and messwerte and online == "online" and daten["status_nach_stopp"] == "offline"
    daten["ergebnis"] = "bestanden" if ok else "nicht bestanden"
    notiz(f"Simulator direkt: Exit {code}, {daten['nachrichten_team2']} Nachrichten, Status {online} → "
          f"{daten['status_nach_stopp']} → {daten['ergebnis']}")
    speichern("simulator", daten)
    return ok


def kinder(eltern_pid):
    return [p for p in prozesse("dozent.exe") if p[1] == eltern_pid]


def dozent_oberflaeche():
    """Dozenten-EXE mit Oberfläche: Start und Stopp eines Simulators über die Knöpfe; Ende ohne verwaiste Simulatoren."""
    daten = {"schritte": []}

    def schritt(name, ok, details=""):
        daten["schritte"].append({"schritt": name, "ok": bool(ok), "details": details})
        notiz(f"{'OK ' if ok else 'NOK'} {name} {details}")
        return ok

    m = Mitschnitt()
    vorher = {p[0] for p in prozesse("dozent.exe")}
    p = subprocess.Popen([str(DOZENT_EXE)], env=umgebung())
    haupt = p.pid
    try:
        code, aus = uia("warte-fenster", str(haupt), "60")
        if not schritt("Fenster der Dozenten-EXE erscheint", code == 0, aus):
            return speichern_und_ende("dozent", daten, m, False)
        code, aus = uia("klick", str(haupt), "Simulatoren", "1", "60")
        schritt("Reiter «Simulatoren» gewählt", code == 0, aus)
        # 1. Start über die Oberfläche
        t0 = time.time()
        code, aus = uia("klick", str(haupt), "Start", "1", "30")
        schritt("Knopf «Start» (Team 1) ausgelöst", code == 0, aus)
        kind = warten(lambda: kinder(haupt), 30)
        schritt("Kindprozess dozent.exe --modus simulator gestartet", kind and "--modus simulator 1 " in kind[0][2] + " ",
                kind[0][2] if kind else "kein Kindprozess")
        daten["kindprozess"] = kind[0][2] if kind else None
        nachrichten = warten(lambda: len(m.seit(t0, "/team1/hallenbad/")) >= 5, 30)
        schritt("Messwerte von Team 1 am Broker", nachrichten, f"{len(m.seit(t0, '/team1/'))} Nachrichten")
        schritt("Online-Status Team 1", m.letzte(f"{BASIS}/team1/simulator/status") == "online",
                str(m.letzte(f"{BASIS}/team1/simulator/status")))
        # 2. Stopp über die Oberfläche
        code, aus = uia("klick", str(haupt), "Stopp", "1", "30")
        schritt("Knopf «Stopp» (Team 1) ausgelöst", code == 0, aus)
        weg = warten(lambda: not kinder(haupt), 30)
        schritt("Simulator nach «Stopp» beendet", weg)
        schritt("Offline-Status Team 1 nach «Stopp»", warten(
            lambda: m.letzte(f"{BASIS}/team1/simulator/status") == "offline", 10),
            str(m.letzte(f"{BASIS}/team1/simulator/status")))
        # 3. erneut starten, dann Dozenten-EXE hart beenden: Job Object beendet den Simulator (S3, P5c)
        code, aus = uia("klick", str(haupt), "Start", "1", "30")
        kind2 = warten(lambda: kinder(haupt), 30)
        schritt("Zweiter Start (erster aktiver Start-Knopf)", code == 0 and kind2, kind2[0][2] if kind2 else aus)
        kind_pid = kind2[0][0] if kind2 else None
        subprocess.run(["taskkill", "/PID", str(haupt), "/F"], capture_output=True)
        p.wait(15)
        verwaist = warten(lambda: kind_pid is None or not [x for x in prozesse("dozent.exe") if x[0] == kind_pid], 15)
        schritt("Nach hartem Beenden der Dozenten-EXE kein Simulator mehr (Job Object)", verwaist,
                f"Kind-PID {kind_pid}")
        uebrig = [x for x in prozesse("dozent.exe") if x[0] not in vorher]
        schritt("Keine dozent.exe aus dieser Prüfung mehr aktiv", not uebrig, str(uebrig))
    finally:
        if p.poll() is None:
            subprocess.run(["taskkill", "/PID", str(haupt), "/T", "/F"], capture_output=True)
    return speichern_und_ende("dozent", daten, m, all(s["ok"] for s in daten["schritte"]))


def bridge_pruefen():
    """Bridge-EXE: --help, Argumentfehler, Start mit --team 1, MQTT-Verbindung, geordnetes Schliessen."""
    daten = {"schritte": []}

    def schritt(name, ok, details=""):
        daten["schritte"].append({"schritt": name, "ok": bool(ok), "details": details})
        notiz(f"{'OK ' if ok else 'NOK'} {name} {details}")
        return ok

    hilfe = subprocess.run([str(BRIDGE_EXE), "--help"], env=umgebung(), timeout=60)
    schritt("bridge.exe --help: Exit-Code 0", hilfe.returncode == 0, f"Exit {hilfe.returncode}")
    ohne = subprocess.run([str(BRIDGE_EXE)], env=umgebung(), timeout=60)
    schritt("bridge.exe ohne --team: Exit-Code 2, kein Fenster", ohne.returncode == 2, f"Exit {ohne.returncode}")
    m = Mitschnitt(filter_="#")
    t0 = time.time()
    p = subprocess.Popen([str(BRIDGE_EXE), "--team", "1"], env=umgebung())
    try:
        code, aus = uia("warte-fenster", str(p.pid), "60")
        schritt("Fenster der Bridge-EXE erscheint", code == 0, aus)
        status = warten(lambda: [n for n in m.seit(t0, "/team1/bridge/status") if n[2] == "online"], 30)
        schritt("Bridge meldet sich am Broker online", status, status[-1][1] if status else "keine Meldung")
        daten["online_topic"] = status[-1][1] if status else None
        code, aus = uia("schliessen", str(p.pid), "60")
        schritt("Fenster geschlossen (mit Rückfrage)", code == 0, aus)
        try:
            ende = p.wait(30)
        except subprocess.TimeoutExpired:
            ende = None
        schritt("bridge.exe beendet mit Exit-Code 0", ende == 0, f"Exit {ende}")
        schritt("Offline-Meldung nach dem Schliessen", warten(
            lambda: [n for n in m.seit(t0, "/team1/bridge/status") if n[2] == "offline"], 10))
    finally:
        if p.poll() is None:
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
    return speichern_und_ende("bridge", daten, m, all(s["ok"] for s in daten["schritte"]))


def speichern_und_ende(phase, daten, m, ok):
    m.ende()
    daten["ergebnis"] = "bestanden" if ok else "nicht bestanden"
    speichern(phase, daten)
    return ok


PHASEN = {"vorbereiten": vorbereiten, "simulator": simulator_direkt, "dozent": dozent_oberflaeche,
          "bridge": bridge_pruefen}

if __name__ == "__main__":
    PRUEF.mkdir(parents=True, exist_ok=True)
    gesamt = True
    for phase in sys.argv[1:] or list(PHASEN):
        notiz(f"--- Phase {phase}")
        gesamt &= bool(PHASEN[phase]())
    sys.exit(0 if gesamt else 1)

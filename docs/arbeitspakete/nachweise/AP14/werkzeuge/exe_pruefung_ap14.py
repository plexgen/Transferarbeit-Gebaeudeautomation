"""
AP14.8 – Prüfung der gebauten dozent.exe (X-1 bis X-4, X-6; X-5 über die angepasste Kopie des AP10-Werkzeugs).

Voraussetzungen: Build mit scripts/exe_bauen.py --nur dozent --ziel %LOCALAPPDATA%\\Temp\\transferarbeit_exe_ap14.
Eigene Mosquitto-Instanz nur auf 127.0.0.1:1883 (anonym, ohne Persistenz); KNX wird nicht verwendet (O-9).
Alle Programme laufen mit umgeleitetem LOCALAPPDATA im Prüfordner; die echten Anwendungsdaten bleiben unberührt.
Bedienung über Windows UI Automation (uia14.ps1), nur Fenster des gestarteten Prozesses.

    python -B exe_pruefung_ap14.py --projekt <Repo> --dist <...\\dist> --pruef <Prüfordner> --mosquitto <exe>
           --ap10 <angepasste Kopie exe_pruefung.py>
"""

import argparse
import ctypes
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--projekt", required=True)
p.add_argument("--dist", required=True)
p.add_argument("--pruef", required=True)
p.add_argument("--mosquitto", required=True)
p.add_argument("--ap10", required=True)
ARGS = p.parse_args()
PROJEKT, DIST, PRUEF = Path(ARGS.projekt), Path(ARGS.dist), Path(ARGS.pruef)
APPDATA = PRUEF / "appdata_ap14"
HIER = Path(__file__).resolve().parent
UIA = HIER / "uia14.ps1"
DOZENT_EXE = DIST / "dozent" / "dozent.exe"
ECHT_LOCALAPPDATA = os.environ["LOCALAPPDATA"]
BROKER, PORT, BASIS = "127.0.0.1", 1883, "AP14-EXE"
TITEL_STATUS = "Statusanzeige – Transferarbeit Gebäudeautomation"
sys.path.insert(0, str(PROJEKT / "src"))
sys.path.insert(0, str(PROJEKT / "tests" / "dozent"))
import statusanzeige_selbsttest as st  # noqa: E402  (nur PNG- und GDI-Hilfen)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))   # Aufnahmen in voller Grösse (Per-Monitor v2)
_schritte = []
_texte = {}


def notiz(text):
    print(f"{time.strftime('%H:%M:%S')}  {text}", flush=True)


def schritt(nr, ok, details=""):
    _schritte.append({"nr": nr, "ok": bool(ok), "details": details})
    notiz(f"{'OK ' if ok else 'NOK'} {nr} {details}")
    return ok


def warten(bedingung, sekunden, takt=0.5):
    ende = time.time() + sekunden
    while time.time() < ende:
        try:
            wert = bedingung()
            if wert:
                return wert
        except Exception:                                     # noqa: BLE001
            pass
        time.sleep(takt)
    return False


def uia(*args, timeout=120):
    lauf = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(UIA), *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    return lauf.returncode, (lauf.stdout + lauf.stderr).strip()


def fenster(pid):
    code, aus = uia("fenster", str(pid))
    return json.loads(aus) if code == 0 and aus else []


def texte(pid):
    code, aus = uia("texte", str(pid), TITEL_STATUS)
    try:
        return json.loads(aus) if aus else []
    except json.JSONDecodeError:
        return []


def prozesse(name):
    ps = (f"Get-CimInstance Win32_Process -Filter \"Name='{name}'\" | "
          "ForEach-Object { \"$($_.ProcessId)`t$($_.ParentProcessId)`t$($_.CommandLine)\" }")
    aus = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                         encoding="utf-8", errors="replace").stdout
    zeilen = [z.split("\t", 2) for z in aus.splitlines() if z.strip()]
    return [(int(z[0]), int(z[1]), z[2] if len(z) > 2 else "") for z in zeilen]


def aufnahme_pid(pid, titel, datei):
    gefunden = []

    def rueckruf(hwnd, _):
        pp = wintypes.DWORD()
        st._user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pp))
        t = ctypes.create_unicode_buffer(256)
        st._user32.GetWindowTextW(hwnd, t, 256)
        if pp.value == pid and t.value == titel and st._user32.IsWindowVisible(hwnd):
            gefunden.append(hwnd)
        return True

    st._user32.EnumWindows(st._ENUMPROC(rueckruf), 0)
    if not gefunden:
        return False
    alt = st.eigene_fenster
    st.eigene_fenster = lambda klasse=None, titel=None: gefunden       # nur für diesen Aufruf
    try:
        return st.aufnahme(titel, datei)
    finally:
        st.eigene_fenster = alt


def sha(datei):
    return hashlib.sha256(Path(datei).read_bytes()).hexdigest()


# ------------------------------------------------------------------ X-1 und X-6
def x1_x6():
    web = DIST / "dozent" / "_internal" / "web"
    pflicht = ["dozent.exe", "_internal/web/index.html", "_internal/web/app.js", "_internal/web/statusanzeige.html",
               "_internal/web/statusanzeige.js", "_internal/web/statusanzeige.css"]
    fehlend = [x for x in pflicht if not (DIST / "dozent" / x).is_file()]
    schritt("X-1a", not fehlend, f"Pflichtdateien vorhanden (fehlend: {fehlend})")
    gleich = {n: sha(web / n) == sha(PROJEKT / "src" / "web" / n)
              for n in ("index.html", "app.js", "statusanzeige.html", "statusanzeige.js", "statusanzeige.css",
                        "style.css")}
    schritt("X-1b", all(gleich.values()), f"eingebettete Webdateien gleich wie src/web: {gleich}")
    zeilen = []
    for datei in sorted((DIST / "dozent").rglob("*")):
        if datei.is_file():
            zeilen.append(f"{sha(datei)}  {datei.relative_to(DIST).as_posix()}")
    (PRUEF / "SHA256_dist_dozent.txt").write_text("\n".join(zeilen) + "\n", encoding="utf-8", newline="\n")
    schritt("X-6", len(zeilen) > 0, f"Prüfsummen von {len(zeilen)} Dateien festgehalten; dozent.exe "
            f"{sha(DOZENT_EXE)}")


# ------------------------------------------------------------------ X-2 bis X-4
def vorbereiten():
    APPDATA.mkdir(parents=True, exist_ok=True)
    os.environ["LOCALAPPDATA"] = str(APPDATA)
    try:
        from dozent.mappings import MappingVerwaltung
        from dozent.teams import TeamVerwaltung
        verwaltung, _ = MappingVerwaltung.oeffnen(None)
        tv = TeamVerwaltung(verwaltung.db)
        tv.broker_speichern(BROKER, PORT, BASIS)
        for n in range(1, 11):
            tv.team_speichern(n, f"Team {n}", n in (1, 2), 4700 + n, None)
        notiz(f"Datenbank vorbereitet: {verwaltung.db.pfad}")
    finally:
        os.environ["LOCALAPPDATA"] = ECHT_LOCALAPPDATA


def statusfenster_zahl(pid):
    return sum(1 for n in fenster(pid) if n == TITEL_STATUS)


def x2_x4():
    vorbereiten()
    vorher = {x[0] for x in prozesse("dozent.exe")}
    umgebung = dict(os.environ, LOCALAPPDATA=str(APPDATA))
    proz = subprocess.Popen([str(DOZENT_EXE)], env=umgebung)
    pid = proz.pid
    try:
        code, aus = uia("warte-fenster", str(pid), "60")
        if not schritt("X-2a", code == 0, f"Hauptfenster der EXE: {aus}"):
            return
        uia("klick", str(pid), "Simulatoren", "1", "60")
        for _ in (1, 2):
            code, aus = uia("klick", str(pid), "Start", "1", "30")
            time.sleep(2.5)
        kinder = warten(lambda: [x for x in prozesse("dozent.exe") if x[1] == pid and "--modus simulator" in x[2]]
                        if len([x for x in prozesse("dozent.exe") if x[1] == pid]) >= 2 else None, 30)
        schritt("X-2b", kinder and len(kinder) == 2, f"zwei Simulatoren aus der EXE: {[k[2] for k in kinder or []]}")
        code, aus = uia("klick", str(pid), "Statusanzeige öffnen", "1", "30")
        offen = warten(lambda: statusfenster_zahl(pid) == 1, 30)
        schritt("X-2c", code == 0 and offen, f"Statusfenster geöffnet ({aus})")

        def daten_da(name="X-2d"):
            t = texte(pid)
            _texte[name] = t
            # Kachelinhalt ist über UIA nicht sichtbar (role="button" mit aria-label, Befund AP14); geprüft werden die
            # sichtbaren Merkmale: beide Teams, Monitor «verbunden», je Team 10 Balken (9 Messwerte und Filter; nur bei gültigen Zahlenwerten)
            balken = sum(1 for x in t if x.startswith("Bereich "))
            return t if ("Team 1" in t and "Team 2" in t and "verbunden" in t and balken >= 20) else None
        t = warten(daten_da, 40)
        schritt("X-2d", t, "Statusfenster zeigt Daten der Teams 1 und 2 (Texte über UI Automation)"
                + (f": {[x for x in (t or []) if x.startswith('Simulatordaten') or x.startswith('Team ')]}" if t else ""))
        time.sleep(3)
        schritt("X-2e", aufnahme_pid(pid, TITEL_STATUS, PRUEF / "ap14_exe_statusfenster.png"),
                "Bildschirmaufnahme des Statusfensters aus der EXE")
        # L-2: erneut öffnen
        code, aus = uia("klick", str(pid), "Statusanzeige öffnen", "1", "30")
        time.sleep(2)
        schritt("X-3a", code == 0 and statusfenster_zahl(pid) == 1, "zweiter Klick: weiterhin genau ein Statusfenster")
        # L-3: Statusfenster schliessen, Hauptfenster bleibt; erneut öffnen
        code, aus = uia("schliessen-titel", str(pid), TITEL_STATUS)
        zu = warten(lambda: statusfenster_zahl(pid) == 0, 15)
        schritt("X-3b", code == 0 and zu and proz.poll() is None and "Transferarbeit Gebäudeautomation" in fenster(pid),
                "Statusfenster geschlossen, Hauptfenster und Prozess laufen weiter")
        code, aus = uia("klick", str(pid), "Statusanzeige öffnen", "1", "30")
        schritt("X-3c", code == 0 and warten(lambda: statusfenster_zahl(pid) == 1, 30) and warten(lambda: daten_da("X-3c"), 30),
                "erneut geöffnet, zeigt Daten")
        # L-4/L-5: Hauptfenster schliessen (Rückfrage OK) → Statusfenster schliesst mit, Prozess endet
        code, aus = uia("schliessen", str(pid), "30")
        try:
            exit_code = proz.wait(30)
        except subprocess.TimeoutExpired:
            exit_code = "Zeitüberschreitung"
        schritt("X-3d", code == 0 and exit_code == 0, f"Hauptfenster geschlossen ({aus}); Exit-Code {exit_code}")
        time.sleep(2)
        uebrig = [x for x in prozesse("dozent.exe") if x[0] not in vorher]
        schritt("X-4", exit_code == 0 and not uebrig, f"Exit-Code {exit_code}; verbliebene dozent.exe: {uebrig}")
    finally:
        if proz.poll() is None:
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
            notiz("Prozess hart beendet (Aufräumen)")


def main():
    PRUEF.mkdir(parents=True, exist_ok=True)
    conf = PRUEF / "mosquitto.conf"
    conf.write_text(f"listener {PORT} {BROKER}\nallow_anonymous true\npersistence false\n"
                    f"log_dest file {(PRUEF / 'mosquitto.log').as_posix()}\nlog_type all\n"
                    "log_timestamp_format %H:%M:%S\n", encoding="utf-8", newline="\n")
    broker = subprocess.Popen([ARGS.mosquitto, "-c", str(conf)], creationflags=subprocess.CREATE_NO_WINDOW)
    time.sleep(1.5)
    try:
        x1_x6()
        x2_x4()
        notiz("X-5: AP10-Prüfung (angepasste Kopie) – Phasen vorbereiten, simulator, dozent")
        lauf = subprocess.run([sys.executable, "-B", ARGS.ap10, "vorbereiten", "simulator", "dozent"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600,
                              env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        (PRUEF / "lauf_ap10_pruefung.txt").write_text(lauf.stdout + lauf.stderr, encoding="utf-8", newline="\n")
        print(lauf.stdout[-3000:])
        schritt("X-5", lauf.returncode == 0, f"AP10-Prüfung Exit-Code {lauf.returncode}")
    finally:
        broker.terminate()
        broker.wait(10)
    text = (PRUEF / "mosquitto.log").read_text(encoding="utf-8", errors="replace")
    pub = re.findall(r"Received PUBLISH from (ga-dz-\S+)", text)
    ids = sorted(set(re.findall(r"New client connected from \S+ as (ga-dz-\S+)", text)))
    schritt("X-2f", not pub, f"Broker-Log: Dozenten-Client-IDs {ids}; PUBLISH der Dozenten-EXE: {len(pub)}")
    ok = all(s["ok"] for s in _schritte)
    (PRUEF / "ergebnis_exe_ap14.json").write_text(json.dumps({"schritte": _schritte, "uia_texte": _texte}, ensure_ascii=False, indent=2)
                                                  + "\n", encoding="utf-8", newline="\n")
    notiz(f"Ergebnis: {sum(s['ok'] for s in _schritte)}/{len(_schritte)} – {'bestanden' if ok else 'nicht bestanden'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

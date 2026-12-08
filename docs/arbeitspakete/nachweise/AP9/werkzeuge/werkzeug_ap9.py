"""
AP9 – Steuer- und Messwerkzeug für den Integrations- und Gesamttest (Konzept AP9, Kapitel 3 und 4).
Nur Arbeitsordner (Scratchpad), kein Projektcode, nicht versioniert (E-AP9-3). Muster: Werkzeuge AP7.7 und AP8.

Aufbau (ein PC): Mosquitto nur 127.0.0.1:1883 (ohne Persistenz, mit Log); Dozenten-Anwendung als echter Prozess
(Test-Datenbank und LOCALAPPDATA im Arbeitsordner); 10 Simulatoren über die Oberfläche gestartet (UI Automation);
Bridges Team 1–3 als GETRENNTE Prozesse `python -B -m bridge --team N --konfig <Arbeitsordner>/teams`, je in einer
Hülle mit eigener verborgener Konsole (regulärer Stopp mit CTRL_BREAK, Exit-Code 0).

G1-Regeln (Konzept 3.1), technisch durchgesetzt:
- Tunnel-Sperre: Vor jedem Bridge-Start wird das KNX-Ziel aus bridge.json gelesen. Ist es KNX Virtual
  (127.0.0.1:3671) und läuft bereits eine andere Bridge mit diesem Ziel, wird der Start verweigert (kein Prozess).
- «Ohne KNX-Tunnel» = Ziel 127.0.0.1:3699 (UDP). Vor jedem Start geprüft: auf UDP 3699 lauscht nichts.
- Eine Bridge mit KNX-Virtual-Ziel wird nie hart beendet (Tunnel bliebe in KNX Virtual offen).
- KNX Virtual wird nie beendet oder bedient.

Testbefehle (Stimulus) werden auf …/set veröffentlicht; Nachweis ist immer die Reaktion der Bridge (bridge.log,
Broker-Log, Rückmeldungen). Hilfsnachrichten im Sinn des Konzepts werden nicht verwendet, ausser dem retained
…/set für V-AP9-7 (als Stimulus gekennzeichnet).

Aufruf: python -B werkzeug_ap9.py <projekt> <ausgabeordner> (--selbsttest | --trocken | --gesamt | --knx | --knx_neustart)
"""

import asyncio
import ctypes
import ctypes.wintypes as wt
import hashlib
import json
import os
import queue
import re
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
import zlib
from pathlib import Path

PROJEKT, AUS = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
OPTIONEN = sys.argv[3:]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(PROJEKT / "src"))

from bridge import einstellungen  # noqa: E402
from bridge.aktive_konfig import AktiveKonfiguration  # noqa: E402
from bridge.engine import EngineTabelle, MappingEngine  # noqa: E402
from common import mapping, topics  # noqa: E402

HIER = Path(__file__).resolve().parent
PY = sys.executable
MOSQUITTO = r"C:\Program Files\mosquitto\mosquitto.exe"
HOST, PORT = "127.0.0.1", 1883
KV = ("127.0.0.1", 3671)
OHNE = ("127.0.0.1", 3699)
BASIS = topics.BASIS_STANDARD
FENSTERTITEL = "Transferarbeit Gebäudeautomation"
V3 = {1: PROJEKT / "config" / "test" / "mehrteam_v3_team1.json", 2: PROJEKT / "config" / "test" / "mehrteam_v3_team2.json"}
BUERO = {1: "Beleuchtung/Erdgeschoss/Buero/EIN_AUS", 2: "Licht/Buero/SCHALTEN", 3: "Beleuchtung/Erdgeschoss/Buero/EIN_AUS"}
FLUR2 = "Licht/Flur/SCHALTEN"
PRUEFSUMMEN = {
    "config/test/KNX Virtual Schalter.knxproj": "f24b546c909027acc7635f65664ad669591d2ca2b562be7e075c159930c1b4b2",
    "config/test/mehrteam_v3_team1.json": None, "config/test/mehrteam_v3_team2.json": None,
    "original/Python_und_MQTT.py": "18bb2bd950ad770a91fbc0ea5d5258340ab11abdd0cf03ea99c1d99275fe04c6",
    "original/hallenbad_mit_filterfehler_Teams.py": "3f322dd900a45cddb65c7187f594899e2529334cf2aefeb98df010905caa2d51",
    "original/knx_mqtt_bridge_etsprojekt_licht_dimmer_jalousie_rollladen.py":
        "18c6ce740e8bf240e0bf7a9ca43543b1676146b530f4e9c816058d7bbc944801",
    "original/sabotage_lernplattform_automatisiert_True_statt_true.py":
        "902dbf52181dbc2f08114d5d5af010306d566b05ccae8d6bb70b3ab90c1c968a",
}
KIND_ENV = {"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}

_schreib_sperre = threading.Lock()
ZUSTAND = {"abbruch": None, "verweigerungen": [], "befunde": []}


# ====================================================================== Protokoll
def zeitstempel(t=None):
    t = time.time() if t is None else t
    return time.strftime("%H:%M:%S", time.localtime(t)) + f".{int(t * 1000) % 1000:03d}"


def schreiben(typ, /, **daten):
    eintrag = {"zeit": zeitstempel(), "typ": typ, **daten}
    with _schreib_sperre:
        with (AUS / "ablauf.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
    if typ not in ("mqtt",):
        print(json.dumps(eintrag, ensure_ascii=False), flush=True)


def abbrechen(grund, **daten):
    if ZUSTAND["abbruch"] is None:
        ZUSTAND["abbruch"] = grund
        schreiben("ABBRUCH", grund=grund, **daten)


def pruefen(kriterium, ok, **daten):
    """Ein Prüfpunkt mit Ergebnis; sammelt Befunde."""
    schreiben("pruefung", kriterium=kriterium, ergebnis="bestanden" if ok else "NICHT bestanden", **daten)
    ZUSTAND["befunde"].append({"kriterium": kriterium, "ok": bool(ok), **{k: v for k, v in daten.items()
                                                                          if k in ("text",)}})
    return ok


# ====================================================================== reine Hilfsfunktionen (Selbsttest)
def tunnel_erlaubt(team, ziel, laufende):
    """G1: ziel=(host, port); laufende={team: ziel} der laufenden Bridges. (erlaubt, grund)."""
    if tuple(ziel) != KV:
        return True, ""
    andere = sorted(t for t, z in laufende.items() if t != team and tuple(z) == KV)
    if andere:
        return False, f"Bridge Team {andere} hat bereits das KNX-Virtual-Ziel {KV[0]}:{KV[1]} (G1)"
    return True, ""


ZAEHLER_RE = re.compile(r"Zählerstand: (.*)\.$")


def zaehlerstand(logtext):
    """Letzter Zählerstand des Sendewerks aus bridge.log → dict oder None."""
    treffer = None
    for zeile in logtext.splitlines():
        m = ZAEHLER_RE.search(zeile.strip())
        if m:
            treffer = {k: int(v) for k, v in (t.strip().rsplit(" ", 1) for t in m.group(1).split(","))}
    return treffer


def broker_log_auswerten(text):
    """Mosquitto-Log → {'verbunden': [(zeit, id)], 'getrennt': [(zeit, id, art)], 'abos': {id: [topic]}}."""
    erg = {"verbunden": [], "getrennt": [], "abos": {}}
    aktuell = None
    for zeile in text.splitlines():
        m = re.match(r"^(\d+): (.*)$", zeile)
        if not m:
            continue
        t, rest = int(m.group(1)), m.group(2)
        v = re.match(r"New client connected from \S+ as (\S+) ", rest)
        if v:
            erg["verbunden"].append((t, v.group(1)))
            aktuell = None
            continue
        s = re.match(r"Received SUBSCRIBE from (\S+)$", rest)
        if s:
            aktuell = s.group(1)
            erg["abos"].setdefault(aktuell, [])
            continue
        a = re.match(r"^\t(\S+) \(QoS \d\)$", rest)
        if a and aktuell:
            erg["abos"][aktuell].append(a.group(1))
            continue
        g = re.match(r"Client (\S+) (disconnected|closed its connection)", rest)
        if g:
            erg["getrennt"].append((t, g.group(1), g.group(2)))
            continue
        aktuell = None if not rest.startswith("\t") else aktuell
    return erg


def platzhalter(text):
    """Persönliche Pfade → neutrale Platzhalter (für die Übernahme der Rohdaten)."""
    ersetzungen = []
    for var, ph in (("LOCALAPPDATA", "<LOCALAPPDATA>"), ("APPDATA", "<APPDATA>"), ("USERPROFILE", "<BENUTZER>")):
        wert = os.environ.get(var)
        if wert:
            ersetzungen.append((wert, ph))
    ersetzungen.append((str(PROJEKT), "<PROJEKT>"))
    ersetzungen.append((str(Path(PY).parent.parent), "<VENV>"))
    for alt, neu in sorted(ersetzungen, key=lambda x: -len(x[0])):
        for form in {alt, alt.replace("\\", "/"), alt.replace("\\", "\\\\")}:
            text = re.sub(re.escape(form), neu.replace("\\", "\\\\"), text, flags=re.IGNORECASE)
    name = os.environ.get("USERNAME")
    if name and len(name) >= 3:
        text = re.sub(rf"\b{re.escape(name)}\b", "<BENUTZERNAME>", text, flags=re.IGNORECASE)
    return text


def png_bytes(breite, hoehe, bgra):
    zeilen = bytearray()
    for y in range(hoehe):
        zeile = bgra[y * breite * 4:(y + 1) * breite * 4]
        rgb = bytearray(breite * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = zeile[2::4], zeile[1::4], zeile[0::4]
        zeilen += b"\x00" + rgb

    def block(art, daten):
        return struct.pack(">I", len(daten)) + art + daten + struct.pack(">I", zlib.crc32(art + daten) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + block(b"IHDR", struct.pack(">IIBBBBB", breite, hoehe, 8, 2, 0, 0, 0))
            + block(b"IDAT", zlib.compress(bytes(zeilen), 6)) + block(b"IEND", b""))


def pruefsummen():
    return {rel: hashlib.sha256((PROJEKT / rel).read_bytes()).hexdigest() for rel in PRUEFSUMMEN}


PRUEF_START = None


def pruefsummen_ok():
    ist = pruefsummen()
    return all(ist[k] == (v if v is not None else PRUEF_START[k]) for k, v in PRUEFSUMMEN.items())


# ====================================================================== Netz und Prozesse
def tcp_belegt(port, host=HOST):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def udp_endpunkte():
    try:
        aus = subprocess.run(["netstat", "-ano", "-p", "UDP"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    ports = set()
    for z in aus.splitlines():
        m = re.match(r"^\s*UDP\s+\S+:(\d+)\s", z)
        if m:
            ports.add(int(m.group(1)))
    return ports


def udp_lauscht(port):
    ports = udp_endpunkte()
    return None if ports is None else port in ports


def prozesse(muster=None):
    """Python-Prozesse mit Kommandozeile, Speicher und CPU (CIM). muster: Regex auf die Kommandozeile."""
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe' or Name='pythonw.exe'\" | "
          "Select-Object ProcessId,ParentProcessId,ExecutablePath,CommandLine,WorkingSetSize,PrivatePageCount,"
          "KernelModeTime,UserModeTime | ConvertTo-Json -Compress")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60)
    try:
        daten = json.loads(r.stdout or "[]")
    except json.JSONDecodeError:
        return None
    if isinstance(daten, dict):
        daten = [daten]
    eigen = {os.getpid()}
    return [d for d in daten if d.get("ProcessId") not in eigen
            and (muster is None or re.search(muster, d.get("CommandLine") or ""))]


def fremde_testprozesse():
    """Python-Prozesse mit Bridge, Simulator oder Dozenten-Anwendung (vor dem Start: es darf keinen geben)."""
    p = prozesse(r"-m bridge|hallenbad\.py|dozent[\\/]app\.py|huelle\.py")
    return None if p is None else [(d["ProcessId"], (d.get("CommandLine") or "")[-120:]) for d in p]


# ====================================================================== Fenster (Aufnahme)
user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:                                              # noqa: BLE001
    pass


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wt.DWORD), ("cntThreads", wt.DWORD),
                ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", wt.LONG), ("dwFlags", wt.DWORD),
                ("szExeFile", wt.WCHAR * 260)]


def prozess_und_kinder(pid):
    k32 = ctypes.windll.kernel32
    k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    eltern = {}
    e = PROCESSENTRY32W()
    e.dwSize = ctypes.sizeof(e)
    ok = k32.Process32FirstW(snap, ctypes.byref(e))
    while ok:
        eltern[e.th32ProcessID] = e.th32ParentProcessID
        ok = k32.Process32NextW(snap, ctypes.byref(e))
    k32.CloseHandle(snap)
    menge = {pid}
    while True:
        neu = {k for k, v in eltern.items() if v in menge and k not in menge and k != v}
        if not neu:
            return menge
        menge |= neu


def fenster_finden(pid):
    gefunden = []
    pids = prozess_und_kinder(pid)
    WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def cb(h, _):
        if not user32.IsWindowVisible(h):
            return True
        puffer = ctypes.create_unicode_buffer(512)
        user32.GetWindowTextW(h, puffer, 512)
        if puffer.value == FENSTERTITEL:
            p = wt.DWORD()
            user32.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value in pids:
                gefunden.append((h, p.value))
        return True
    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return gefunden[0] if gefunden else (None, None)


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG), ("biPlanes", wt.WORD),
                ("biBitCount", wt.WORD), ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD),
                ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD),
                ("biClrImportant", wt.DWORD)]


def fenster_bild(hwnd):
    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    b, h = r.right - r.left, r.bottom - r.top
    hdc_f = user32.GetWindowDC(hwnd)
    hdc = gdi32.CreateCompatibleDC(hdc_f)
    bmp = gdi32.CreateCompatibleBitmap(hdc_f, b, h)
    alt = gdi32.SelectObject(hdc, bmp)
    try:
        if not user32.PrintWindow(hwnd, hdc, 2):
            raise OSError("PrintWindow fehlgeschlagen")
        info = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), b, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        puffer = ctypes.create_string_buffer(b * h * 4)
        if gdi32.GetDIBits(hdc, bmp, 0, h, puffer, ctypes.byref(info), 0) != h:
            raise OSError("GetDIBits fehlgeschlagen")
        return b, h, png_bytes(b, h, puffer.raw)
    finally:
        gdi32.SelectObject(hdc, alt)
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(hdc)
        user32.ReleaseDC(hwnd, hdc_f)


# ====================================================================== Komponenten
class Broker:
    def __init__(self):
        self.prozess, self.nr, self.start_t = None, 0, None

    def starten(self):
        if tcp_belegt(PORT):
            raise RuntimeError("127.0.0.1:1883 ist belegt")
        self.nr += 1
        konf, log = AUS / f"mosquitto_{self.nr}.conf", AUS / f"mosquitto_{self.nr}.log"
        konf.write_text(f"listener {PORT} {HOST}\nallow_anonymous true\npersistence false\n"
                        f"log_dest file {log.as_posix()}\nlog_type all\nlog_timestamp true\n"
                        "connection_messages true\n", encoding="utf-8")
        self.prozess = subprocess.Popen([MOSQUITTO, "-c", str(konf)], stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        ende = time.monotonic() + 10
        while time.monotonic() < ende and not tcp_belegt(PORT):
            time.sleep(0.05)
        self.start_t = time.time()
        schreiben("broker", text="gestartet", instanz=self.nr, pid=self.prozess.pid)

    def beenden(self):
        if self.prozess is not None and self.prozess.poll() is None:
            self.prozess.terminate()
            self.prozess.wait(10)
            schreiben("broker", text="beendet", instanz=self.nr)

    def log(self, nr=None):
        p = AUS / f"mosquitto_{nr or self.nr}.log"
        return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""


class Client:
    def __init__(self, name, abo=None):
        import paho.mqtt.client as mqtt
        from paho.mqtt.enums import CallbackAPIVersion
        self.meldungen, self.verbunden, self.name = [], threading.Event(), name
        self.verbindungen = 0
        self.c = mqtt.Client(CallbackAPIVersion.VERSION2, client_id=f"ap9-{name}")

        def bei_verbindung(c, u, f, rc, p=None):
            if getattr(rc, "is_failure", False):
                return
            if abo:
                c.subscribe(abo, qos=1)
            self.verbindungen += 1
            self.verbunden.set()
            schreiben("client", client=name, text="verbunden", nr=self.verbindungen)

        def bei_trennung(c, u, f, rc, p=None):
            self.verbunden.clear()
            schreiben("client", client=name, text=f"getrennt: {rc}")

        def bei_nachricht(c, u, n):
            m = {"topic": n.topic, "payload": n.payload.decode("utf-8", "replace"), "retain": bool(n.retain),
                 "zeit": time.time()}
            self.meldungen.append(m)
            schreiben("mqtt", client=name, topic=m["topic"], payload=m["payload"], retain=m["retain"])
        self.c.on_connect, self.c.on_disconnect, self.c.on_message = bei_verbindung, bei_trennung, bei_nachricht
        self.c.reconnect_delay_set(min_delay=1, max_delay=2)
        self.c.connect(HOST, PORT, keepalive=30)
        self.c.loop_start()
        if not self.verbunden.wait(5):
            raise RuntimeError(f"{name} nicht verbunden")

    def senden(self, topic, payload, retain=False, art="testbefehl"):
        if not self.verbunden.wait(15):
            raise RuntimeError("Sender nicht verbunden")
        self.c.publish(topic, payload, qos=1, retain=retain).wait_for_publish(5)
        schreiben("gesendet_mqtt", art=art, topic=topic, payload=payload, retain=retain)

    def seit(self, t, topic=None, praefix=None):
        return [m for m in self.meldungen if m["zeit"] >= t and (topic is None or m["topic"] == topic)
                and (praefix is None or m["topic"].startswith(praefix))]

    def beenden(self):
        self.c.disconnect()
        self.c.loop_stop()


class BridgeProzess:
    """Eine Bridge als eigener Prozess in einer Hülle mit eigener verborgener Konsole."""

    def __init__(self, team, stamm, ziel, nr):
        self.team, self.ziel, self.nr = team, tuple(ziel), nr
        self.ordner = stamm / topics.team_segment(team)
        self.log_start = len(self.logtext())               # bridge.log wächst über mehrere Starts
        self.ausgaben = queue.Queue()
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0
        befehl = [PY, "-B", "-m", "bridge", "--team", str(team), "--konfig", str(stamm)]
        self.konsole = AUS / f"konsole_team{team}_{nr}.txt"
        self.huelle = subprocess.Popen(
            [PY, "-B", str(HIER / "huelle.py"), json.dumps({"befehl": befehl, "cwd": str(PROJEKT / "src"),
                                                             "env": KIND_ENV}), str(self.konsole)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
            creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=si, env={**os.environ, **KIND_ENV})
        threading.Thread(target=self._lesen, daemon=True).start()
        erste = self.ausgaben.get(timeout=20)
        self.pid, self.exit, self.start_t = erste.get("pid"), None, time.time()

    def _lesen(self):
        for zeile in self.huelle.stdout:
            try:
                d = json.loads(zeile)
            except json.JSONDecodeError:
                continue
            if "exit" in d:
                self.exit = d["exit"]
            self.ausgaben.put(d)

    @property
    def laeuft(self):
        return self.exit is None and self.huelle.poll() is None

    def warten_auf_ende(self, timeout):
        ende = time.monotonic() + timeout
        while time.monotonic() < ende and self.exit is None:
            time.sleep(0.05)
        return self.exit

    def stoppen(self, timeout=30):
        t0 = time.monotonic()
        if self.laeuft:
            self.huelle.stdin.write("stopp\n")
            self.huelle.stdin.flush()
        code = self.warten_auf_ende(timeout)
        return code, round(time.monotonic() - t0, 2)

    def hart_beenden(self):
        if self.ziel == KV:
            raise RuntimeError("Bridge mit KNX-Virtual-Ziel wird nie hart beendet (G1, offener Tunnel)")
        t0 = time.monotonic()
        subprocess.run(["taskkill", "/PID", str(self.pid), "/T", "/F"], capture_output=True, timeout=15)
        code = self.warten_auf_ende(15)
        return code, round(time.monotonic() - t0, 2)

    def logtext(self):
        p = self.ordner / "bridge.log"
        return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""

    def eigenes_log(self):
        """Nur der Teil von bridge.log, der seit dem Start dieser Instanz entstand."""
        return self.logtext()[self.log_start:]


class App:
    def __init__(self, db, lad):
        self.db, self.lad, self.p, self.fpid, self.nr = db, lad, None, None, 0

    def starten(self):
        self.nr += 1
        log = (AUS / f"app_konsole_{self.nr}.txt").open("w", encoding="utf-8")
        env = {**os.environ, **KIND_ENV, "LOCALAPPDATA": str(self.lad)}
        self.p = subprocess.Popen([PY, "-B", str(PROJEKT / "src" / "dozent" / "app.py"), "--db", str(self.db)],
                                  cwd=str(PROJEKT), stdout=log, stderr=subprocess.STDOUT, env=env,
                                  stdin=subprocess.DEVNULL)
        ende = time.monotonic() + 60
        while time.monotonic() < ende and fenster_finden(self.p.pid)[0] is None:
            time.sleep(0.2)
        self.fpid = fenster_finden(self.p.pid)[1]
        schreiben("app", text="gestartet", pid=self.p.pid, fenster=self.fpid is not None)
        time.sleep(3)
        return self.fpid is not None

    def uia(self, art, name="", index=0, versuche=3):
        for v in range(versuche):
            r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                                str(HIER / "uia9.ps1"), "-ProzessId", str(self.fpid or self.p.pid), "-Art", art,
                                "-Name", name, "-Index", str(index)], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=60)
            text = (r.stdout + r.stderr).strip()
            schreiben("uia", art=art, name=name, index=index, exit=r.returncode, versuch=v + 1, ausgabe=text[-600:])
            if r.returncode == 0:
                time.sleep(1.5)
                return text
            time.sleep(1.5)
        return None

    def eintraege(self):
        """Liste der Teamauswahl; bei 0 Einträgen (bekannte UIA-Unzuverlässigkeit, AP8 B4) bis zu 3 Versuche."""
        for versuch in range(3):
            text = self.uia("eintraege")
            liste = [] if text is None else [z[len("EINTRAG: "):] for z in text.splitlines() if z.startswith("EINTRAG: ")]
            if liste:
                return liste
            schreiben("uia_wiederholung", art="eintraege", versuch=versuch + 1, grund="0 Einträge")
            time.sleep(2)
        return []

    def foto(self, name):
        h, _ = fenster_finden(self.p.pid)
        if h is None:
            schreiben("foto", name=name, ok=False, grund="Fenster nicht gefunden")
            return None
        try:
            b, hh, png = fenster_bild(h)
        except OSError as e:
            schreiben("foto", name=name, ok=False, grund=str(e))
            return None
        ziel = AUS / "bilder" / f"{name}.png"
        ziel.parent.mkdir(exist_ok=True)
        ziel.write_bytes(png)
        schreiben("foto", name=name, ok=True, datei=ziel.name, pixel=f"{b}x{hh}", sha256=hashlib.sha256(png).hexdigest())
        return ziel

    def beenden(self):
        if self.p is None or self.p.poll() is not None:
            return
        subprocess.run(["taskkill", "/PID", str(self.p.pid), "/T", "/F"], capture_output=True, timeout=15)
        self.p.wait(15)
        schreiben("app", text="beendet (hart, wie AP8)", exit=self.p.returncode)


# ====================================================================== Lauf-Kontext
class Lauf:
    def __init__(self):
        self.stamm = AUS / "teams"
        self.broker, self.beob, self.sender = Broker(), None, None
        self.bridges = {}
        self.bridge_nr = 0
        self.app = App(AUS / "dozent" / "dozent.db", AUS / "localappdata")

    # ---------------- Einrichtung
    def einrichten(self, team, ziel, ersetzen=False):
        befehl = [PY, "-B", "-m", "bridge", "--einrichten", "--team", str(team), "--broker", HOST,
                  "--knx", f"{ziel[0]}:{ziel[1]}", "--konfig", str(self.stamm)] + (["--ersetzen"] if ersetzen else [])
        r = subprocess.run(befehl, cwd=PROJEKT / "src", capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env={**os.environ, **KIND_ENV}, timeout=30, stdin=subprocess.DEVNULL)
        schreiben("einrichten", team=team, ziel=f"{ziel[0]}:{ziel[1]}", ersetzen=ersetzen, exit=r.returncode,
                  meldung=r.stderr.strip()[-300:])
        return r.returncode == 0

    def mapping_bridge(self, team):
        ordner = self.stamm / topics.team_segment(team)
        quelle = V3.get(team)
        if quelle is None:                       # Team 3: Kopie des Team-1-Mappings (Entscheid 08.12.2026)
            daten = json.loads(V3[1].read_text(encoding="utf-8"))
            daten["team"] = team
            daten["name"] = f"Kopie Mehrteamtest V3 Team 1 für Team {team} (AP9)"
            quelle = AUS / f"mapping_team{team}.json"
            quelle.write_text(json.dumps(daten, ensure_ascii=False, indent=2), encoding="utf-8")
        leer = mapping.MappingKonfiguration(name="leer", team=team)
        ak = AktiveKonfiguration(einstellungen.pfad_aktive_konfig(team, ordner), team,
                                 MappingEngine(EngineTabelle.aus_konfiguration(leer)))
        u = ak.uebernehmen(quelle)
        schreiben("mapping_bridge", team=team, ok=u.ok, quelle=quelle.name)
        return quelle

    def dozent_db(self, mappings):
        from dozent.mappings import MappingVerwaltung
        from dozent.teams import TeamVerwaltung
        self.app.db.parent.mkdir(parents=True, exist_ok=True)
        self.app.lad.mkdir(parents=True, exist_ok=True)
        v, _ = MappingVerwaltung.oeffnen(self.app.db)
        TeamVerwaltung(v.db).broker_speichern(HOST, PORT, BASIS)
        for team, datei in mappings.items():
            vorschau = v.import_lesen(str(datei), "team", team)
            erg = v.import_uebernehmen("team", vorschau["daten"], team, 0, False, False, False)
            schreiben("mapping_dozent", team=team, version=erg.get("version"), quelle=Path(datei).name)

    # ---------------- Bridges
    def laufende_ziele(self):
        return {t: b.ziel for t, b in self.bridges.items() if b.laeuft}

    def ziel_aus_json(self, team):
        d = json.loads((self.stamm / topics.team_segment(team) / "bridge.json").read_text(encoding="utf-8"))
        return d["knx_host"], int(d["knx_port"])

    def bridge_starten(self, team, warten_online=True, erwartet_exit=None):
        ziel = self.ziel_aus_json(team)
        erlaubt, grund = tunnel_erlaubt(team, ziel, self.laufende_ziele())
        if not erlaubt:
            ZUSTAND["verweigerungen"].append({"team": team, "grund": grund, "zeit": zeitstempel()})
            schreiben("TUNNEL_SPERRE", team=team, ziel=f"{ziel[0]}:{ziel[1]}", verweigert=True, grund=grund)
            return None
        if ziel == OHNE:
            lauscht = udp_lauscht(OHNE[1])
            schreiben("pruefung_ohne_ziel", team=team, port=OHNE[1], lauscht=lauscht)
            if lauscht is not False:
                abbrechen(f"Auf UDP {OHNE[1]} lauscht etwas (oder nicht prüfbar) – kein Start")
                return None
        elif ziel != KV:
            abbrechen(f"Unerwartetes KNX-Ziel {ziel}")
            return None
        if team in self.bridges and self.bridges[team].laeuft:
            schreiben("verweigert", befehl="bridge_starten", team=team, grund="läuft bereits (Werkzeug)")
            return None
        self.bridge_nr += 1
        t0 = time.time()
        b = BridgeProzess(team, self.stamm, ziel, self.bridge_nr)
        self.bridges[team] = b
        schreiben("bridge", team=team, text="gestartet", pid=b.pid, ziel=f"{ziel[0]}:{ziel[1]}")
        if erwartet_exit is not None:
            code = b.warten_auf_ende(20)
            schreiben("bridge", team=team, text="beendet (erwartet)", exit=code)
            return b
        if warten_online:
            topic = topics.online_topic(team, "bridge", BASIS)
            ende = time.monotonic() + 30
            while time.monotonic() < ende:
                if any(m["payload"] == "online" for m in self.beob.seit(t0, topic)):
                    break
                if not b.laeuft:
                    break
                time.sleep(0.1)
            online = any(m["payload"] == "online" for m in self.beob.seit(t0, topic))
            schreiben("bridge", team=team, text="online" if online else "NICHT online", dauer_s=round(time.time() - t0, 2),
                      laeuft=b.laeuft, exit=b.exit)
            if not online:
                abbrechen(f"Bridge Team {team} nicht online", konsole=b.konsole.read_text(encoding="utf-8",
                                                                                           errors="replace")[-800:])
        return b

    def knx_verbunden_abwarten(self, team, timeout=60):
        b = self.bridges[team]
        ende = time.monotonic() + timeout
        while time.monotonic() < ende:
            if "KNX: KNX verbunden." in b.eigenes_log():
                schreiben("bridge", team=team, text="KNX verbunden (laut bridge.log)")
                return True
            if not b.laeuft:
                return False
            time.sleep(0.2)
        return False

    def bridge_stoppen(self, team):
        b = self.bridges.get(team)
        if b is None or not b.laeuft:
            return None
        t0 = time.time()
        code, dauer = b.stoppen()
        z = zaehlerstand(b.eigenes_log())
        schreiben("bridge", team=team, text="regulär beendet", exit=code, dauer_s=dauer, zaehlerstand=z)
        return {"exit": code, "dauer_s": dauer, "zaehler": z, "t0": t0}

    # ---------------- Simulatoren über die Oberfläche
    def simulatoren_starten(self, teams):
        self.app.uia("klick", "Simulatoren")
        time.sleep(1.5)
        t0 = time.time()
        for t in teams:
            self.app.uia("knopf_index", "Start", index=t - 1)
            time.sleep(0.3)
        ende = time.monotonic() + 90
        while time.monotonic() < ende:
            online = self.simulatoren_online(t0)
            if online >= set(teams):
                break
            time.sleep(0.5)
        online = self.simulatoren_online(t0)
        schreiben("simulatoren", text="gestartet", online=sorted(online), dauer_s=round(time.time() - t0, 2))
        return online >= set(teams), t0

    def simulatoren_online(self, t0):
        erg = set()
        for t in range(1, 11):
            ms = self.beob.seit(t0, topics.online_topic(t, "simulator", BASIS))
            if ms and ms[-1]["payload"] == "online":
                erg.add(t)
        return erg

    def simulatoren_alle_stoppen(self):
        self.app.uia("klick", "Simulatoren")
        t0 = time.monotonic()
        self.app.uia("klick", "Alle stoppen")
        ende = time.monotonic() + 60
        rest = None
        while time.monotonic() < ende:
            rest = prozesse(r"hallenbad\.py")
            if rest is not None and not rest:
                break
            time.sleep(0.25)
        dauer = round(time.monotonic() - t0, 2)
        schreiben("simulatoren", text="alle gestoppt", dauer_s_inkl_uia=dauer, rest=len(rest or []))
        return dauer, rest

    # ---------------- Zustände (Oberfläche)
    def zustaende_ansicht(self, praefix, teams):
        self.app.uia("klick", "Zustände")
        time.sleep(2.5)
        eintraege = self.app.eintraege()
        schreiben("zustaende_uebersicht", eintraege=eintraege)
        for t in teams:
            if self.app.uia("team", f"Team {t}") is not None:
                time.sleep(2.5)
                self.app.foto(f"{praefix}_team{t}")
        return eintraege

    # ---------------- Grundaufbau
    def vorpruefung(self, knx_noetig):
        global PRUEF_START
        PRUEF_START = pruefsummen()
        fremd = fremde_testprozesse()
        kv = udp_lauscht(KV[1])
        ohne = udp_lauscht(OHNE[1])
        ok = (all(PRUEF_START[k] == v for k, v in PRUEFSUMMEN.items() if v) and not tcp_belegt(PORT)
              and fremd == [] and ohne is False and (kv is True or not knx_noetig))
        schreiben("vorpruefung", pruefsummen_ok=all(PRUEF_START[k] == v for k, v in PRUEFSUMMEN.items() if v),
                  port_1883_frei=not tcp_belegt(PORT), fremde_testprozesse=fremd, knx_virtual_udp_3671=kv,
                  udp_3699_lauscht=ohne, python=placeholder_py(), ok=ok)
        if not ok:
            abbrechen("Vorprüfung nicht bestanden")
        return ok

    def grundaufbau(self, teams_mapping, ziele, dozent_ersatz=None):
        self.broker.starten()
        self.beob = Client("beobachter", f"{BASIS}/#")
        self.sender = Client("testbefehle")
        quellen = {}
        for team in teams_mapping:
            if not self.einrichten(team, ziele[team]):
                abbrechen(f"Einrichtung Team {team} fehlgeschlagen")
                return False
            quellen[team] = self.mapping_bridge(team)
        self.dozent_db({**quellen, **(dozent_ersatz or {})})
        return True

    # ---------------- Bereinigung (wie G9)
    def bereinigen(self):
        for team in list(self.bridges):
            b = self.bridges[team]
            if b.laeuft:
                try:
                    self.bridge_stoppen(team)
                except Exception as e:                       # noqa: BLE001
                    schreiben("FEHLER", text=f"Bridge {team} beenden: {e}")
            if b.laeuft and b.ziel != KV:
                b.hart_beenden()
        try:
            if self.app.p is not None and self.app.p.poll() is None:
                if prozesse(r"hallenbad\.py"):
                    self.simulatoren_alle_stoppen()
                self.app.beenden()
        except Exception as e:                               # noqa: BLE001
            schreiben("FEHLER", text=f"App/Simulatoren beenden: {e}")
        try:
            if self.broker.prozess is not None and self.broker.prozess.poll() is None and self.beob is not None:
                gesehen = {m["topic"] for m in self.beob.meldungen if m["retain"]}
                pruefer = Client("pruefer1", f"{BASIS}/#")
                time.sleep(1.5)
                gesehen |= {m["topic"] for m in pruefer.meldungen if m["retain"]}
                pruefer.beenden()
                for topic in sorted(gesehen):
                    self.sender.senden(topic, "", retain=True, art="bereinigung")
                time.sleep(1.0)
                pruefer = Client("pruefer2", f"{BASIS}/#")
                time.sleep(1.5)
                rest = [m["topic"] for m in pruefer.meldungen if m["retain"]]
                pruefer.beenden()
                schreiben("bereinigung", retained_geleert=len(gesehen), retained_rest=rest)
        except Exception as e:                               # noqa: BLE001
            schreiben("FEHLER", text=f"Bereinigung retained: {e}")
        for c in (self.beob, self.sender):
            if c is not None:
                try:
                    c.beenden()
                except Exception:                            # noqa: BLE001
                    pass
        self.broker.beenden()
        time.sleep(1.0)
        rest = fremde_testprozesse()
        schreiben("bereinigung", port_1883_frei=not tcp_belegt(PORT), pruefsummen_ok=pruefsummen_ok(),
                  restprozesse=rest, kv_udp_3671=udp_lauscht(KV[1]), udp_3699=udp_lauscht(OHNE[1]))
        ZUSTAND["bereinigung_ok"] = (not tcp_belegt(PORT)) and pruefsummen_ok() and rest == []


def placeholder_py():
    return platzhalter(PY)


# ====================================================================== Messung P8
def messen_p8(dauer_lang=120, dauer_kurz=20):
    def schnappschuss():
        p = prozesse(r"hallenbad\.py") or []
        venv_scripts = str(Path(PY).parent).lower()
        erg = {}
        for d in p:
            pfad = (d.get("ExecutablePath") or "").lower()
            art = "starter" if pfad.startswith(venv_scripts) else "interpreter"
            team = re.search(r"hallenbad\.py\"?\s+(\d+)", d.get("CommandLine") or "")
            erg[d["ProcessId"]] = {"art": art, "team": int(team.group(1)) if team else None,
                                   "ws": int(d.get("WorkingSetSize") or 0),
                                   "privat": int(d.get("PrivatePageCount") or 0),
                                   "cpu": (int(d.get("KernelModeTime") or 0) + int(d.get("UserModeTime") or 0)) / 1e7}
        return time.monotonic(), erg

    def auswerten(a, b):
        ta, pa = a
        tb, pb = b
        inter = [pid for pid in pa if pa[pid]["art"] == "interpreter" and pid in pb]
        cpu = sum(pb[p]["cpu"] - pa[p]["cpu"] for p in inter)
        return {"dauer_s": round(tb - ta, 1), "interpreter": len(inter), "cpu_s": round(cpu, 3),
                "kern_anteil_prozent": round(100 * cpu / (tb - ta), 2) if tb > ta else None}

    def speicher(s):
        _, p = s
        i = [v for v in p.values() if v["art"] == "interpreter"]
        st = [v for v in p.values() if v["art"] == "starter"]
        mb = 1024 * 1024
        return {"interpreter": len(i), "starter": len(st),
                "ws_je_interpreter_mb_min": round(min(v["ws"] for v in i) / mb, 1) if i else None,
                "ws_je_interpreter_mb_max": round(max(v["ws"] for v in i) / mb, 1) if i else None,
                "ws_interpreter_summe_mb": round(sum(v["ws"] for v in i) / mb, 1),
                "ws_je_starter_mb_max": round(max(v["ws"] for v in st) / mb, 1) if st else None,
                "ws_starter_summe_mb": round(sum(v["ws"] for v in st) / mb, 1),
                "privat_interpreter_summe_mb": round(sum(v["privat"] for v in i) / mb, 1)}

    s0 = schnappschuss()
    time.sleep(dauer_kurz)
    s1 = schnappschuss()
    time.sleep(max(0, dauer_lang - dauer_kurz))
    s2 = schnappschuss()
    zusatz = {}
    mb = 1024 * 1024
    for name, muster in (("bridges", r"-m bridge --team"), ("dozenten_anwendung", r"dozent[\\/]app\.py")):
        p = prozesse(muster) or []
        zusatz[name] = {"prozesse": len(p), "ws_summe_mb": round(sum(int(d.get("WorkingSetSize") or 0) for d in p) / mb, 1)}
    erg = {"speicher_t0": speicher(s0), "speicher_t20": speicher(s1), "speicher_t120": speicher(s2),
           "cpu_20s": auswerten(s0, s1), "cpu_120s": auswerten(s0, s2), "zusatz": zusatz,
           "teams": sorted(v["team"] for v in s0[1].values() if v["art"] == "interpreter")}
    schreiben("messung_p8", **erg)
    return erg


# ====================================================================== Lauf AP9-1: Trockenlauf
def lauf_trocken():
    L = Lauf()
    if not L.vorpruefung(knx_noetig=False):
        return 1
    try:
        if not L.grundaufbau((1, 2, 3), {1: OHNE, 2: OHNE, 3: OHNE}):
            return 1
        for t in (1, 2, 3):
            if L.bridge_starten(t) is None or ZUSTAND["abbruch"]:
                return 1
        # Stabilität 30 s: Prozesse laufen, kein offline
        t0 = time.time()
        time.sleep(30)
        stabil = all(L.bridges[t].laeuft for t in (1, 2, 3))
        offline = [m for m in L.beob.seit(t0) if m["topic"].endswith("/bridge/status") and m["payload"] != "online"]
        versuche = {t: len(re.findall(r"KNX-Verbindungsversuch \d+ fehlgeschlagen", L.bridges[t].logtext()))
                    for t in (1, 2, 3)}
        pruefen("T-1 Bridge ohne KNX-Tunnel als eigener Prozess stabil (30 s)", stabil and not offline,
                laufen=stabil, offline_meldungen=len(offline), knx_versuche_im_log=versuche)
        # je ein Befehl: nur eigene Bridge lehnt ab
        t1 = time.time()
        for t in (1, 2, 3):
            L.sender.senden(topics.set_topic(t, BUERO[t], BASIS), "ON")
            time.sleep(0.5)
        time.sleep(2)
        abl = {t: len(re.findall(r"Befehl «[^»]+» abgelehnt: KNX getrennt", L.bridges[t].logtext())) for t in (1, 2, 3)}
        pruefen("T-2 je Befehl nur die eigene Bridge lehnt ab (KNX getrennt)", abl == {1: 1, 2: 1, 3: 1}, abgelehnt=abl)
        # Tunnel-Sperre (Werkzeug), ohne Tunnel: Simulation der Laufliste, kein Prozessstart
        ok1 = tunnel_erlaubt(2, KV, {1: KV, 3: OHNE})[0] is False
        ok2 = tunnel_erlaubt(2, KV, {1: OHNE, 3: OHNE})[0] is True
        pruefen("T-3 Tunnel-Sperre der Werkzeuglogik", ok1 and ok2)
        # App + 2 Simulatoren
        if not L.app.starten():
            abbrechen("Dozenten-Anwendung ohne Fenster")
            return 1
        ok, _ = L.simulatoren_starten([1, 2])
        pruefen("T-4 Simulatoren 1 und 2 über die Oberfläche gestartet", ok)
        eintraege = L.zustaende_ansicht("AP9_1_trocken", [1])
        pruefen("T-5 Zustandsübersicht lesbar (UIA)", len(eintraege) == 10, eintraege=eintraege)
        # regulärer Stopp
        stopps = {t: L.bridge_stoppen(t) for t in (1, 2, 3)}
        pruefen("T-6 regulärer Stopp aller Bridges mit Exit-Code 0",
                all(s and s["exit"] == 0 for s in stopps.values()),
                exit={t: s["exit"] for t, s in stopps.items()}, dauer={t: s["dauer_s"] for t, s in stopps.items()})
    finally:
        L.bereinigen()
        schreiben("ENDE", abbruch=ZUSTAND["abbruch"], befunde=ZUSTAND["befunde"])
    return 0 if ZUSTAND["abbruch"] is None and all(b["ok"] for b in ZUSTAND["befunde"]) else 1


# ====================================================================== Lauf AP9-3/AP9-4: Gesamtlauf MQTT
def abgelehnt(b):
    """Einzelzeilen plus Sammelzeilen («Zusammenfassung der letzten Sekunde: N Befehle abgelehnt (KNX getrennt)»).
    Lauf 2 zeigte: Die Bridge fasst gleichartige Meldungen je Sekunde zusammen; die Sammelzeile erscheint erst
    beim nächsten Ereignis oder beim Stopp. Massgeblich bleibt der Zählerstand beim regulären Stopp."""
    text = b.logtext()
    einzeln = len(re.findall(r"Befehl «[^»]+» abgelehnt: KNX getrennt", text))
    summe = sum(int(n) for n in re.findall(r"Zusammenfassung der letzten Sekunde: (\d+) Befehle abgelehnt \(KNX getrennt\)",
                                             text))
    return einzeln + summe


def lauf_gesamt():
    L = Lauf()
    if not L.vorpruefung(knx_noetig=False):
        return 1
    try:
        if not L.grundaufbau((1, 2, 3), {1: OHNE, 2: OHNE, 3: OHNE}):
            return 1
        if not L.app.starten():
            abbrechen("Dozenten-Anwendung ohne Fenster")
            return 1
        ok, sim_t0 = L.simulatoren_starten(list(range(1, 11)))
        pruefen("G-0 zehn Simulatoren über die Oberfläche gestartet und online", ok)
        L.app.foto("AP9_3_simulatoren_laufen")
        for t in (1, 2, 3):
            if L.bridge_starten(t) is None or ZUSTAND["abbruch"]:
                return 1
        time.sleep(3)
        # ---------- V-AP9-1
        bl = broker_log_auswerten(L.broker.log())
        br_ids = sorted({cid for _, cid in bl["verbunden"] if re.match(r"ga-t\d+-br-", cid)})
        sim_ids = sorted({cid for _, cid in bl["verbunden"] if re.match(r"ga-t\d+-sim-", cid)})
        dz_ids = sorted({cid for _, cid in bl["verbunden"] if cid.startswith("ga-dz-")})
        pids = {t: L.bridges[t].pid for t in (1, 2, 3)}
        online = {t: (L.beob.seit(0, topics.online_topic(t, "bridge", BASIS)) or [{}])[-1].get("payload") for t in (1, 2, 3)}
        pruefen("V-AP9-1 drei getrennte Bridge-Prozesse, 10 Simulatoren und Dozenten-Anwendung am Broker",
                len(br_ids) == 3 and len(set(pids.values())) == 3 and all(v == "online" for v in online.values())
                and len(sim_ids) == 10 and len(dz_ids) == 1 and L.simulatoren_online(sim_t0) == set(range(1, 11)),
                bridge_client_ids=br_ids, bridge_pids=pids, bridge_status=online, simulator_client_ids=len(sim_ids),
                dozent_client_ids=dz_ids)
        # ---------- V-AP9-2 (Abos und Zustellung)
        abos_ok = True
        abos = {}
        for cid in br_ids:
            team = int(re.match(r"ga-t(\d+)-br-", cid).group(1))
            liste = bl["abos"].get(cid, [])
            abos[cid] = liste
            if not liste or not all(a.startswith(f"{BASIS}/team{team}/") and a.endswith("/set") for a in liste):
                abos_ok = False
        vorher = {t: abgelehnt(L.bridges[t]) for t in (1, 2, 3)}
        befehle = [(1, BUERO[1], "ON"), (2, BUERO[2], "ON"), (2, FLUR2, "ON"), (3, BUERO[3], "ON"),
                   (4, BUERO[1], "ON"), (1, BUERO[2], "ON")]
        for team, rel, wert in befehle:
            L.sender.senden(topics.set_topic(team, rel, BASIS), wert)
            time.sleep(1.5)                                  # > 1 s: keine Sammelzeile (siehe abgelehnt())
        time.sleep(2.5)
        nachher = {t: abgelehnt(L.bridges[t]) - vorher[t] for t in (1, 2, 3)}
        # Team 1: nur «Büro schalten» abonniert; Topic von Team 2 unter team1 ist nicht abonniert → keine Wirkung
        pruefen("V-AP9-2 Befehl an team<n> erreicht nur die Bridge von Team n",
                abos_ok and nachher == {1: 1, 2: 2, 3: 1}, abos=abos, abgelehnt_je_bridge=nachher,
                befehle=[f"team{t}/{r}/set={w}" for t, r, w in befehle])
        # ---------- V-AP9-3/4 (Oberfläche)
        eintraege = L.zustaende_ansicht("AP9_3_zustaende", [1, 2, 3, 4])
        erwartet = {1: "online", 2: "online", 3: "online"}
        stimmt = len(eintraege) == 10 and all(
            (f"Bridge {erwartet[i + 1]}" if i + 1 in erwartet else "Bridge unbekannt") in e for i, e in enumerate(eintraege))
        pruefen("V-AP9-4 Übersicht zeigt Status aller Bridges gleichzeitig", stimmt, eintraege=eintraege)
        # ---------- V-AP9-9 P8
        time.sleep(5)
        mess = messen_p8()
        pruefen("V-AP9-9 P8-Messung vollständig (10 Interpreter, 20 s und 120 s)",
                mess["speicher_t0"]["interpreter"] == 10 and mess["speicher_t120"]["interpreter"] == 10, text="Messwerte")
        # ---------- V-AP9-5 Lebenszyklus
        t5 = time.time()
        L.broker_log_vor_v5 = broker_log_auswerten(L.broker.log())
        s2 = L.bridge_stoppen(2)
        time.sleep(3)
        st = {t: [m["payload"] for m in L.beob.seit(t5, topics.online_topic(t, "bridge", BASIS))] for t in (1, 2, 3)}
        bl2 = broker_log_auswerten(L.broker.log())
        neu_verb = [cid for _, cid in bl2["verbunden"][len(L.broker_log_vor_v5["verbunden"]):]]
        ok_a = s2["exit"] == 0 and st[2] == ["offline"] and st[1] == [] and st[3] == [] and \
            all(L.bridges[t].laeuft for t in (1, 3)) and not neu_verb
        pruefen("V-AP9-5a regulärer Stopp Bridge 2: offline nur bei Team 2, andere unverändert", ok_a,
                exit=s2["exit"], statusmeldungen=st, neue_verbindungen=neu_verb)
        L.app.uia("klick", "Zustände")
        e5 = L.app.eintraege()
        L.app.uia("team", "Team 2")
        time.sleep(2.5)
        L.app.foto("AP9_4_bridge2_gestoppt_team2")
        pruefen("V-AP9-5a' Oberfläche: Team 2 offline, Teams 1 und 3 online",
                len(e5) == 10 and "Bridge offline" in e5[1] and "Bridge online" in e5[0] and "Bridge online" in e5[2],
                eintraege=e5[:4])
        t6 = time.time()
        L.bridge_starten(2)
        st = {t: [m["payload"] for m in L.beob.seit(t6, topics.online_topic(t, "bridge", BASIS))] for t in (1, 2, 3)}
        pruefen("V-AP9-5b Neustart Bridge 2: online nur bei Team 2", st[2] == ["online"] and st[1] == [] and st[3] == [],
                statusmeldungen=st)
        t7 = time.time()
        n_vor = len(broker_log_auswerten(L.broker.log())["verbunden"])
        code3, dauer3 = L.bridges[3].hart_beenden()
        ende = time.monotonic() + 15
        while time.monotonic() < ende and not L.beob.seit(t7, topics.online_topic(3, "bridge", BASIS)):
            time.sleep(0.1)
        time.sleep(2)
        st = {t: [(m["payload"], round(m["zeit"] - t7, 2)) for m in L.beob.seit(t7, topics.online_topic(t, "bridge", BASIS))]
              for t in (1, 2, 3)}
        neu_verb = [cid for _, cid in broker_log_auswerten(L.broker.log())["verbunden"][n_vor:]]
        pruefen("V-AP9-5c harter Abbruch Bridge 3: Last Will nur bei Team 3, andere unverändert",
                [p for p, _ in st[3]] == ["offline"] and st[1] == [] and st[2] == [] and not neu_verb
                and L.bridges[1].laeuft and L.bridges[2].laeuft, exit=code3, dauer_s=dauer3, statusmeldungen=st,
                neue_verbindungen=neu_verb)
        L.bridge_starten(3)
        # ---------- V-AP9-6 Isolation
        t8 = time.time()
        n_vor = len(broker_log_auswerten(L.broker.log())["verbunden"])
        ordner4 = L.stamm / "team4"
        ordner4.mkdir(parents=True, exist_ok=True)
        (ordner4 / "bridge.json").write_text(json.dumps({"team": 5, "broker": HOST, "port": PORT, "knx_host": OHNE[0],
                                                          "knx_port": OHNE[1], "basis": BASIS}), encoding="utf-8")
        b4 = L.bridge_starten(4, erwartet_exit=2)
        zweit = BridgeProzess(1, L.stamm, OHNE, 99)            # S2: zweiter Start Team 1 (gleicher Teamordner)
        code_zweit = zweit.warten_auf_ende(20)
        schreiben("bridge", team=1, text="Zweitstart (S2)", exit=code_zweit)
        time.sleep(2)
        st = {t: [m["payload"] for m in L.beob.seit(t8, topics.online_topic(t, "bridge", BASIS))] for t in (1, 2, 3, 4)}
        neu_verb = [cid for _, cid in broker_log_auswerten(L.broker.log())["verbunden"][n_vor:]]
        konsole4 = b4.konsole.read_text(encoding="utf-8", errors="replace").strip()[-300:] if b4 else ""
        pruefen("V-AP9-6 Fehler eines Teams (ungültige bridge.json, Zweitstart, KNX unerreichbar) ohne Wirkung auf andere",
                b4 is not None and b4.exit == 2 and code_zweit == 2 and not any(st.values()) and not neu_verb
                and all(L.bridges[t].laeuft for t in (1, 2, 3)), exit_team4=b4.exit if b4 else None,
                meldung_team4=platzhalter(konsole4), exit_zweitstart_team1=code_zweit, statusmeldungen=st,
                neue_verbindungen=neu_verb)
        # ---------- V-AP9-7 Broker-Neustart
        vorher = {t: abgelehnt(L.bridges[t]) for t in (1, 2, 3)}
        L.sender.senden(topics.set_topic(1, BUERO[1], BASIS), "OFF")
        time.sleep(2)
        vor_aus = {t: abgelehnt(L.bridges[t]) for t in (1, 2, 3)}
        alt_nr = L.broker.nr
        L.broker.beenden()
        time.sleep(5)
        L.broker.starten()
        tb = L.broker.start_t                                # Zeitpunkt: Port 1883 nimmt Verbindungen an
        ende = time.monotonic() + 60
        erwartet_ids = set(br_ids) | set(sim_ids) | set(dz_ids)
        zeiten = {}                                          # erste Sichtung im Broker-Log, Abfrage alle 0,1 s
        while time.monotonic() < ende:
            for _, cid in broker_log_auswerten(L.broker.log())["verbunden"]:
                if cid in erwartet_ids and cid not in zeiten:
                    zeiten[cid] = round(time.time() - tb, 1)
            if erwartet_ids <= set(zeiten):
                break
            time.sleep(0.1)
        fehlend = sorted(erwartet_ids - set(zeiten))
        time.sleep(10)
        nach = {t: abgelehnt(L.bridges[t]) for t in (1, 2, 3)}
        pruefen("V-AP9-7a alle Komponenten verbinden sich ohne Eingriff wieder", not fehlend,
                wiederverbindung_s=zeiten, fehlend=fehlend, broker_instanz_alt=alt_nr, broker_instanz_neu=L.broker.nr)
        pruefen("V-AP9-7b kein Steuerbefehl nach der Wiederverbindung erneut verarbeitet",
                nach == vor_aus and vor_aus[1] == vorher[1] + 1, vor_befehl=vorher, nach_befehl=vor_aus, nach_neustart=nach)
        # retained …/set (Stimulus): Eine laufende, abonnierte Bridge erhält die Nachricht nach MQTT 3.1.1 3.3.1.3
        # OHNE Retain-Kennzeichen (normaler Befehl, einmal). Bei einem neuen Abonnement (Neustart) wird sie mit
        # Retain-Kennzeichen zugestellt und muss verworfen werden (E-7.4-3) – kein alter Befehl nach dem Neustart.
        def verworfen(b):
            return len(re.findall(r"Retained Befehl auf \S+ verworfen", b.eigenes_log()))
        tr = time.time()
        abl2_a = abgelehnt(L.bridges[2])
        L.sender.senden(topics.set_topic(2, BUERO[2], BASIS), "ON", retain=True, art="stimulus_retained_set")
        time.sleep(2)
        abl2_b = abgelehnt(L.bridges[2])
        verworfen_laufend = verworfen(L.bridges[2])
        L.bridge_stoppen(2)
        L.bridge_starten(2)
        time.sleep(3)
        verworfen_neu = verworfen(L.bridges[2])
        abl2_c = abgelehnt(L.bridges[2])
        L.sender.senden(topics.set_topic(2, BUERO[2], BASIS), "", retain=True, art="bereinigung")
        time.sleep(1)
        pruefen("V-AP9-7c retained …/set: laufende Bridge einmal als Befehl, nach Neustart verworfen (keine Wiedergabe)",
                abl2_b - abl2_a == 1 and verworfen_laufend == 0 and verworfen_neu == 1 and abl2_c == abl2_b,
                abgelehnt_live=abl2_b - abl2_a, verworfen_laufend=verworfen_laufend, verworfen_nach_neustart=verworfen_neu,
                abgelehnt_nach_neustart=abl2_c - abl2_b, seit_s=round(time.time() - tr, 1))
        status_wiederholt = [m for m in L.beob.seit(tb) if m["topic"].endswith("/status") and "/bridge/" not in m["topic"]
                             and "/simulator/" not in m["topic"] and "/hallenbad/" not in m["topic"]]
        schreiben("beobachtung_v7", aktor_statusmeldungen_nach_neustart=len(status_wiederholt),
                  beobachter_verbindungen=L.beob.verbindungen)
        L.zustaende_ansicht("AP9_4_nach_brokerneustart", [1])
        # ---------- Ende: regulärer Stopp, Simulatoren stoppen
        stopps = {t: L.bridge_stoppen(t) for t in (1, 2, 3)}
        schreiben("bridges_ende", stopps={t: {"exit": s["exit"], "zaehler": s["zaehler"]} for t, s in stopps.items() if s})
        # Abgleich mit dem massgeblichen Zählerstand: Bridge 1 lief durchgehend (V-AP9-2: 1 Befehl, V-AP9-7: 1 Befehl);
        # die erste Instanz von Bridge 2 (bis V-AP9-5a) erhielt die 2 Befehle aus V-AP9-2.
        z1, z2a = (stopps[1] or {}).get("zaehler") or {}, (s2 or {}).get("zaehler") or {}
        pruefen("V-AP9-2/7b Abgleich Zählerstand: jeder Befehl genau einmal bei der eigenen Bridge",
                (z1.get("eingegangen"), z1.get("abgelehnt_getrennt"), z2a.get("eingegangen"), z2a.get("abgelehnt_getrennt"))
                == (2, 2, 2, 2), bridge1=z1, bridge2_erste_instanz=z2a)
        dauer, rest = L.simulatoren_alle_stoppen()
        L.app.foto("AP9_3_simulatoren_gestoppt")
        pruefen("G-9 Stopp aller Bridges (Exit 0) und aller Simulatoren", all(s and s["exit"] == 0 for s in stopps.values())
                and rest == [], stoppdauer_simulatoren_s=dauer)
    finally:
        L.bereinigen()
        schreiben("ENDE", abbruch=ZUSTAND["abbruch"], befunde=ZUSTAND["befunde"],
                  verweigerungen=ZUSTAND["verweigerungen"])
    return 0 if ZUSTAND["abbruch"] is None and all(b["ok"] for b in ZUSTAND["befunde"]) else 1


# ====================================================================== Lauf AP9-5: KNX sequenziell
def knx_verbindungstest():
    """W8: nur verbinden und trennen, KEIN Telegramm (Muster tests/ap1_4/knx_test.py)."""
    from xknx import XKNX
    from xknx.io import ConnectionConfig, ConnectionType

    async def probe():
        cfg = ConnectionConfig(connection_type=ConnectionType.TUNNELING, gateway_ip=KV[0], gateway_port=KV[1],
                               auto_reconnect=False)
        x = XKNX(connection_config=cfg)
        t0 = time.perf_counter()
        await asyncio.wait_for(x.start(), timeout=15)
        verbunden = x.connection_manager.connected.is_set()
        await x.stop()
        return verbunden, round((time.perf_counter() - t0) * 1000)
    try:
        return asyncio.run(probe())
    except Exception as e:                                     # noqa: BLE001
        return False, f"{type(e).__name__}: {e}"


def status_seit(L, team, rel, t):
    return [m["payload"] for m in L.beob.seit(t, topics.status_topic(team, rel, BASIS)) if not m["retain"]]


def lauf_knx():
    L = Lauf()
    if not L.vorpruefung(knx_noetig=True):
        return 1
    try:
        if not L.grundaufbau((1, 2, 3), {1: KV, 2: OHNE, 3: OHNE}):
            return 1
        if not L.app.starten():
            abbrechen("Dozenten-Anwendung ohne Fenster")
            return 1
        ok, _ = L.simulatoren_starten(list(range(1, 11)))
        pruefen("K-0 zehn Simulatoren laufen (Gesamtsystem)", ok)
        for t in (2, 3, 1):
            if L.bridge_starten(t) is None or ZUSTAND["abbruch"]:
                return 1
        if not L.knx_verbunden_abwarten(1):
            abbrechen("Bridge 1: KNX Virtual nimmt innert 60 s keinen Tunnel an")
            return 1
        schreiben("phase", text="A: Team 1 mit Tunnel, Teams 2 und 3 ohne Tunnel")
        # Tunnel-Sperre real: Team 4 mit KV-Ziel einrichten und Start versuchen → muss verweigert werden
        L.einrichten(4, KV)
        b4 = L.bridge_starten(4)
        pruefen("K-1 Tunnel-Sperre verweigert einen zweiten KNX-Virtual-Start (kein Prozess)",
                b4 is None and len(ZUSTAND["verweigerungen"]) == 1 and fremde_testprozesse() is not None
                and not [p for p in fremde_testprozesse() if "--team 4" in p[1]], verweigerungen=ZUSTAND["verweigerungen"])
        # Phase A
        ta = time.time()
        abl_vor = {t: abgelehnt(L.bridges[t]) for t in (2, 3)}
        for wert in ("ON", "OFF", "ON"):
            L.sender.senden(topics.set_topic(1, BUERO[1], BASIS), wert)
            time.sleep(2.5)
        L.sender.senden(topics.set_topic(2, BUERO[2], BASIS), "OFF")
        time.sleep(2.5)
        rueck1 = status_seit(L, 1, BUERO[1], ta)
        rueck2 = status_seit(L, 2, BUERO[2], ta) + status_seit(L, 2, FLUR2, ta)
        rueck3 = status_seit(L, 3, BUERO[3], ta)
        abl_nach = {t: abgelehnt(L.bridges[t]) - abl_vor[t] for t in (2, 3)}
        schreiben("phase_a", rueckmeldungen_team1=rueck1, team2=rueck2, team3=rueck3, abgelehnt=abl_nach)
        e_a = L.zustaende_ansicht("AP9_5_phaseA", [1, 2])
        # Wechsel W1–W8
        schreiben("wechsel", schritt="W1", text="keine Befehle mehr an Team 1; 2 s warten")
        time.sleep(2)
        tw2 = time.time()
        s1 = L.bridge_stoppen(1)
        log1 = L.bridges[1].eigenes_log()
        offline1 = [m["payload"] for m in L.beob.seit(tw2, topics.online_topic(1, "bridge", BASIS))]
        w2_ok = (s1 and s1["exit"] == 0 and "KNX: KNX getrennt." in log1 and "Lebenszyklus: Bridge beendet." in log1
                 and " ERROR " not in log1 and offline1 == ["offline"])
        schreiben("wechsel", schritt="W2", ok=w2_ok, exit=s1 and s1["exit"], zaehler=s1 and s1["zaehler"],
                  offline=offline1, log_ende=log1.strip().splitlines()[-6:])
        pruefen("K-2 Phase A: je Befehl genau ein Telegramm, Rückmeldung nur bei Team 1",
                s1 is not None and s1["zaehler"] is not None and s1["zaehler"].get("ausgefuehrt") == 3
                and s1["zaehler"].get("eingegangen") == 3 and rueck1 == ["ON", "OFF", "ON"] and rueck2 == []
                and rueck3 == [] and abl_nach == {2: 1, 3: 0}, zaehler_team1=s1 and s1["zaehler"],
                rueckmeldungen_team1=rueck1, rueckmeldungen_team2=rueck2, rueckmeldungen_team3=rueck3,
                abgelehnt_team2_3=abl_nach)
        if not w2_ok:
            abbrechen("W2 nicht bestanden – kein Tunnelwechsel")
            return 1
        schreiben("wechsel", schritt="W3", text="Ruhezeit 5 s")
        time.sleep(5)
        p1 = [p for p in (fremde_testprozesse() or []) if "--team 1 " in p[1] + " "]
        laufend_kv = [t for t, z in L.laufende_ziele().items() if z == KV]
        w4_ok = not p1 and not laufend_kv
        schreiben("wechsel", schritt="W4", ok=w4_ok, prozesse_team1=p1, laufende_kv_bridges=laufend_kv)
        if not w4_ok:
            abbrechen("W4 nicht bestanden")
            return 1
        s2 = L.bridge_stoppen(2)
        L.einrichten(2, KV, ersetzen=True)
        tw5 = time.time()
        b2 = L.bridge_starten(2)
        w5_ok = b2 is not None and s2["exit"] == 0 and L.knx_verbunden_abwarten(2)
        schreiben("wechsel", schritt="W5", ok=w5_ok, exit_bridge2_vorher=s2["exit"], dauer_s=round(time.time() - tw5, 2))
        if not w5_ok:
            abbrechen("W5: Bridge 2 ohne KNX-Verbindung")
            return 1
        L.einrichten(1, OHNE, ersetzen=True)
        b1 = L.bridge_starten(1)
        schreiben("wechsel", schritt="W6", ok=b1 is not None, ziel=f"{OHNE[0]}:{OHNE[1]}")
        # W7 Phase B
        schreiben("phase", text="B: Team 2 mit Tunnel, Teams 1 und 3 ohne Tunnel")
        tb = time.time()
        abl1_vor, abl3_vor = abgelehnt(L.bridges[1]), abgelehnt(L.bridges[3])
        for rel, wert in ((BUERO[2], "ON"), (FLUR2, "ON"), (BUERO[2], "OFF"), (FLUR2, "OFF")):
            L.sender.senden(topics.set_topic(2, rel, BASIS), wert)
            time.sleep(2.5)
        L.sender.senden(topics.set_topic(1, BUERO[1], BASIS), "ON")
        time.sleep(2.5)
        rb2 = {"buero": status_seit(L, 2, BUERO[2], tb), "flur": status_seit(L, 2, FLUR2, tb)}
        rb1 = status_seit(L, 1, BUERO[1], tb)
        rb3 = status_seit(L, 3, BUERO[3], tb)
        abl = {1: abgelehnt(L.bridges[1]) - abl1_vor, 3: abgelehnt(L.bridges[3]) - abl3_vor}
        e_b = L.zustaende_ansicht("AP9_5_phaseB", [1, 2])
        # W8
        tw8 = time.time()
        s2b = L.bridge_stoppen(2)
        pruefen("K-3 Phase B: je Befehl genau ein Telegramm, Rückmeldung nur bei Team 2",
                s2b is not None and s2b["zaehler"] is not None and s2b["zaehler"].get("ausgefuehrt") == 4
                and s2b["zaehler"].get("eingegangen") == 4 and rb2 == {"buero": ["ON", "OFF"], "flur": ["ON", "OFF"]}
                and rb1 == [] and rb3 == [] and abl == {1: 1, 3: 0}, zaehler_team2=s2b and s2b["zaehler"],
                rueckmeldungen_team2=rb2, rueckmeldungen_team1=rb1, rueckmeldungen_team3=rb3, abgelehnt=abl)
        time.sleep(5)
        noch_kv = [t for t, z in L.laufende_ziele().items() if z == KV]
        if s2b and s2b["exit"] == 0 and not noch_kv:
            verbunden, info = knx_verbindungstest()
        else:
            verbunden, info = None, "nicht durchgeführt (Bridge 2 nicht regulär beendet oder KV-Bridge läuft)"
        schreiben("wechsel", schritt="W8", exit_bridge2=s2b and s2b["exit"], dauer_s=round(time.time() - tw8, 2),
                  knx_verbindungstest=verbunden, info=info)
        pruefen("K-4 W8: Bridge 2 regulär beendet, KNX Virtual nimmt danach einen Tunnel an (ohne Telegramm)",
                s2b and s2b["exit"] == 0 and verbunden is True, info=info)
        pruefen("K-5 Tunnelwechsel W1–W8 vollständig, nie zwei KNX-Virtual-Bridges gleichzeitig",
                w2_ok and w4_ok and w5_ok and b1 is not None, verweigerungen=len(ZUSTAND["verweigerungen"]))
        schreiben("anzeige", phase_a=e_a, phase_b=e_b)
        L.zustaende_ansicht("AP9_5_nachW8", [1, 2])
        for t in (1, 3):
            L.bridge_stoppen(t)
        L.simulatoren_alle_stoppen()
    finally:
        L.bereinigen()
        schreiben("ENDE", abbruch=ZUSTAND["abbruch"], befunde=ZUSTAND["befunde"],
                  verweigerungen=ZUSTAND["verweigerungen"])
    return 0 if ZUSTAND["abbruch"] is None and all(b["ok"] for b in ZUSTAND["befunde"]) else 1


# ====================================================================== Lauf AP9-5 Ergänzung: Broker-Neustart mit KNX
def lauf_knx_neustart():
    """V-AP9-7 für Team 1 mit KNX (Konzept Kap. 6: «Für Team 1 wird das nur in AP9-5 mit KNX geprüft»).
    Nur EIN Tunnel (Bridge 1); Bridges 2 und 3 ohne Tunnel. Erwartung: 2 Befehle vor dem Neustart, keine Ausführung
    und keine Rückmeldung allein durch die Wiederverbindung, 2 Befehle danach → Zählerstand eingegangen 4,
    ausgefuehrt 4; KNX-Verbindung von Bridge 1 bleibt während des Broker-Neustarts bestehen."""
    L = Lauf()
    if not L.vorpruefung(knx_noetig=True):
        return 1
    try:
        if not L.grundaufbau((1, 2, 3), {1: KV, 2: OHNE, 3: OHNE}):
            return 1
        if not L.app.starten():
            abbrechen("Dozenten-Anwendung ohne Fenster")
            return 1
        ok, _ = L.simulatoren_starten(list(range(1, 11)))
        pruefen("N-0 zehn Simulatoren laufen (Gesamtsystem)", ok)
        for t in (2, 3, 1):
            if L.bridge_starten(t) is None or ZUSTAND["abbruch"]:
                return 1
        if not L.knx_verbunden_abwarten(1):
            abbrechen("Bridge 1: KNX Virtual nimmt innert 60 s keinen Tunnel an")
            return 1
        time.sleep(2)
        bl = broker_log_auswerten(L.broker.log())
        erwartet_ids = ({cid for _, cid in bl["verbunden"] if re.match(r"ga-t\d+-(br|sim)-", cid)}
                        | {cid for _, cid in bl["verbunden"] if cid.startswith("ga-dz-")})
        # vor dem Neustart: zwei Befehle an Team 1
        ta = time.time()
        for wert in ("ON", "OFF"):
            L.sender.senden(topics.set_topic(1, BUERO[1], BASIS), wert)
            time.sleep(2.5)
        rueck_vor = status_seit(L, 1, BUERO[1], ta)
        pruefen("N-1 vor dem Neustart: zwei Befehle an Team 1 mit KNX-Rückmeldung", rueck_vor == ["ON", "OFF"],
                rueckmeldungen_team1=rueck_vor)
        # Broker-Neustart
        alt_nr = L.broker.nr
        L.broker.beenden()
        time.sleep(5)
        L.broker.starten()
        tb = L.broker.start_t
        ende = time.monotonic() + 60
        zeiten = {}
        while time.monotonic() < ende:
            for _, cid in broker_log_auswerten(L.broker.log())["verbunden"]:
                if cid in erwartet_ids and cid not in zeiten:
                    zeiten[cid] = round(time.time() - tb, 1)
            if erwartet_ids <= set(zeiten):
                break
            time.sleep(0.1)
        fehlend = sorted(erwartet_ids - set(zeiten))
        pruefen("N-2 (V-AP9-7a) alle Komponenten verbinden sich nach dem Broker-Neustart ohne Eingriff wieder",
                not fehlend and len(erwartet_ids) == 14, wiederverbindung_s=zeiten, fehlend=fehlend,
                broker_instanz_alt=alt_nr, broker_instanz_neu=L.broker.nr)
        time.sleep(10)                                       # Beobachtungsfenster ohne Befehle
        still = {t: status_seit(L, t, BUERO[t], tb) for t in (1, 2, 3)}
        still[2] += status_seit(L, 2, FLUR2, tb)
        pruefen("N-3 (V-AP9-7b) nach der Wiederverbindung keine Ausführung und keine Rückmeldung ohne neuen Befehl",
                still == {1: [], 2: [], 3: []}, rueckmeldungen_seit_neustart=still, fenster_s=10)
        # nach dem Neustart: zwei neue Befehle (Funktion nach Wiederverbindung)
        tn = time.time()
        for wert in ("ON", "OFF"):
            L.sender.senden(topics.set_topic(1, BUERO[1], BASIS), wert)
            time.sleep(2.5)
        rueck_nach = status_seit(L, 1, BUERO[1], tn)
        andere = {t: status_seit(L, t, BUERO[t], tn) for t in (2, 3)}
        L.zustaende_ansicht("AP9_5_nach_brokerneustart", [1])
        tw = time.time()
        s1 = L.bridge_stoppen(1)
        log1 = L.bridges[1].eigenes_log()
        zeilen = log1.splitlines()
        i_ende = next((i for i, z in enumerate(zeilen) if "Sendewerk beendet" in z), len(zeilen))
        knx_unterbruch = [z for z in zeilen[:i_ende] if "KNX getrennt" in z]
        mqtt = {"getrennt": sum("MQTT: MQTT getrennt" in z for z in zeilen[:i_ende]),
                "verbunden": sum("MQTT: MQTT verbunden" in z for z in zeilen[:i_ende])}
        z1 = (s1 or {}).get("zaehler") or {}
        pruefen("N-4 (V-AP9-7b/V-AP9-8) Zählerstand Bridge 1: genau 4 Befehle, je einmal ausgeführt; KNX ohne Unterbruch",
                s1 is not None and s1["exit"] == 0 and z1.get("eingegangen") == 4 and z1.get("ausgefuehrt") == 4
                and rueck_nach == ["ON", "OFF"] and andere == {2: [], 3: []} and not knx_unterbruch
                and mqtt == {"getrennt": 1, "verbunden": 2}, zaehler=z1, rueckmeldungen_nach=rueck_nach,
                rueckmeldungen_andere=andere, knx_getrennt_vor_stopp=knx_unterbruch, mqtt_log=mqtt,
                log_ende=zeilen[-6:])
        time.sleep(5)
        noch_kv = [t for t, z in L.laufende_ziele().items() if z == KV]
        if s1 and s1["exit"] == 0 and not noch_kv:
            verbunden, info = knx_verbindungstest()
        else:
            verbunden, info = None, "nicht durchgeführt"
        pruefen("N-5 Bridge 1 regulär beendet, KNX Virtual nimmt danach einen Tunnel an (ohne Telegramm)",
                verbunden is True, info=info, dauer_s=round(time.time() - tw, 2))
        stopps = {t: L.bridge_stoppen(t) for t in (2, 3)}
        dauer, rest = L.simulatoren_alle_stoppen()
        pruefen("N-6 Stopp Bridges 2 und 3 (Exit 0) und aller Simulatoren",
                all(s and s["exit"] == 0 for s in stopps.values()) and rest == [], stoppdauer_simulatoren_s=dauer)
    finally:
        L.bereinigen()
        schreiben("ENDE", abbruch=ZUSTAND["abbruch"], befunde=ZUSTAND["befunde"],
                  verweigerungen=ZUSTAND["verweigerungen"])
    return 0 if ZUSTAND["abbruch"] is None and all(b["ok"] for b in ZUSTAND["befunde"]) else 1


# ====================================================================== Lauf AP9-5 Ergänzung: «Nicht im Team-Mapping»
def lauf_knx_abweichung():
    """V-AP9-3 Teilpunkt «Nicht im Team-Mapping» mit echter KNX-Rückmeldung. Nur EIN Tunnel (Bridge 2).
    Bridge 2 arbeitet mit dem vollständigen V3-Mapping Team 2; in der Dozenten-Datenbank fehlt dem Team-Mapping
    von Team 2 das Flurlicht (beide Zuordnungen, Kopie im Ausgabeordner). Erwartung: Die echte Rückmeldung
    «Licht/Flur/SCHALTEN» erscheint nur bei Team 2 unter «Nicht im Team-Mapping», nicht bei den Teams 1 und 3."""
    L = Lauf()
    if not L.vorpruefung(knx_noetig=True):
        return 1
    try:
        daten = json.loads(V3[2].read_text(encoding="utf-8"))
        daten["zuordnungen"] = [z for z in daten["zuordnungen"] if z["topic"] != FLUR2]
        daten["name"] = "Mehrteamtest V3 Team 2 ohne Flurlicht (AP9, abweichendes Dozenten-Mapping)"
        AUS.mkdir(parents=True, exist_ok=True)
        abw = AUS / "mapping_team2_ohne_flur.json"
        abw.write_text(json.dumps(daten, ensure_ascii=False, indent=2), encoding="utf-8")
        if not L.grundaufbau((1, 2, 3), {1: OHNE, 2: KV, 3: OHNE}, dozent_ersatz={2: abw}):
            return 1
        if not L.app.starten():
            abbrechen("Dozenten-Anwendung ohne Fenster")
            return 1
        ok, _ = L.simulatoren_starten(list(range(1, 11)))
        pruefen("M-0 zehn Simulatoren laufen (Gesamtsystem)", ok)
        for t in (1, 3, 2):
            if L.bridge_starten(t) is None or ZUSTAND["abbruch"]:
                return 1
        if not L.knx_verbunden_abwarten(2):
            abbrechen("Bridge 2: KNX Virtual nimmt innert 60 s keinen Tunnel an")
            return 1
        t0 = time.time()
        for rel, wert in ((FLUR2, "ON"), (BUERO[2], "ON"), (FLUR2, "OFF"), (BUERO[2], "OFF")):
            L.sender.senden(topics.set_topic(2, rel, BASIS), wert)
            time.sleep(2.5)
        r2 = {"flur": status_seit(L, 2, FLUR2, t0), "buero": status_seit(L, 2, BUERO[2], t0)}
        andere = {t: [m["topic"] for m in L.beob.seit(t0) if m["topic"].startswith(f"{BASIS}/team{t}/")
                      and m["topic"].endswith("/status") and "/bridge/" not in m["topic"]
                      and "/simulator/" not in m["topic"] and "/hallenbad/" not in m["topic"]] for t in (1, 3)}
        pruefen("M-1 echte Rückmeldungen nur unter team2 (Flur nicht im Dozenten-Mapping)",
                r2 == {"flur": ["ON", "OFF"], "buero": ["ON", "OFF"]} and andere == {1: [], 3: []},
                rueckmeldungen_team2=r2, statusmeldungen_andere=andere)
        L.zustaende_ansicht("AP9_5_abweichung", [1, 2, 3])
        s2 = L.bridge_stoppen(2)
        z2 = (s2 or {}).get("zaehler") or {}
        pruefen("M-2 Zählerstand Bridge 2: 4 Befehle, je einmal ausgeführt",
                s2 is not None and s2["exit"] == 0 and z2.get("eingegangen") == 4 and z2.get("ausgefuehrt") == 4,
                zaehler=z2)
        time.sleep(5)
        noch_kv = [t for t, z in L.laufende_ziele().items() if z == KV]
        verbunden, info = knx_verbindungstest() if (s2 and s2["exit"] == 0 and not noch_kv) else (None, "nicht durchgeführt")
        pruefen("M-3 KNX Virtual nimmt danach einen Tunnel an (ohne Telegramm)", verbunden is True, info=info)
        stopps = {t: L.bridge_stoppen(t) for t in (1, 3)}
        dauer, rest = L.simulatoren_alle_stoppen()
        pruefen("M-4 Stopp Bridges 1 und 3 (Exit 0) und aller Simulatoren",
                all(s and s["exit"] == 0 for s in stopps.values()) and rest == [], stoppdauer_simulatoren_s=dauer)
    finally:
        L.bereinigen()
        schreiben("ENDE", abbruch=ZUSTAND["abbruch"], befunde=ZUSTAND["befunde"],
                  verweigerungen=ZUSTAND["verweigerungen"])
    return 0 if ZUSTAND["abbruch"] is None and all(b["ok"] for b in ZUSTAND["befunde"]) else 1


# ====================================================================== Selbsttest
def selbsttest():
    fehler = []

    def soll(b, text):
        if not b:
            fehler.append(text)
    soll(tunnel_erlaubt(1, KV, {})[0], "erster KV-Start erlaubt")
    soll(not tunnel_erlaubt(2, KV, {1: KV})[0], "zweiter KV-Start verweigert")
    soll(tunnel_erlaubt(2, OHNE, {1: KV})[0], "ohne-Ziel neben KV erlaubt")
    soll(tunnel_erlaubt(1, KV, {1: KV, 2: OHNE})[0], "gleiches Team (Neustart) erlaubt")
    soll(not tunnel_erlaubt(3, ("127.0.0.1", 3671), {2: ("127.0.0.1", 3671)})[0], "Tupelvergleich")
    z = zaehlerstand("x\n2026 INFO a: Sendewerk: Sendewerk beendet, Zählerstand: eingegangen 2, angenommen 2, "
                     "abgelehnt_getrennt 0, ausgefuehrt 2, wartend 0.\n")
    soll(z == {"eingegangen": 2, "angenommen": 2, "abgelehnt_getrennt": 0, "ausgefuehrt": 2, "wartend": 0}, f"Zähler {z}")
    soll(zaehlerstand("nichts") is None, "Zähler leer")
    bl = broker_log_auswerten("1: New client connected from 127.0.0.1:5 as ga-t1-br-1 (p4, c1, k30).\n"
                              "1: Received SUBSCRIBE from ga-t1-br-1\n1: \tB/team1/x/set (QoS 1)\n"
                              "2: Client ga-t1-br-1 disconnected.\n")
    soll(bl["verbunden"] == [(1, "ga-t1-br-1")] and bl["abos"] == {"ga-t1-br-1": ["B/team1/x/set"]}
         and bl["getrennt"] == [(2, "ga-t1-br-1", "disconnected")], f"Broker-Log {bl}")
    soll("<PROJEKT>" in platzhalter(str(PROJEKT / "src")), "Platzhalter Projekt")
    soll(os.environ.get("USERNAME", "x") not in platzhalter(os.environ.get("USERPROFILE", "")), "Platzhalter Benutzer")
    png = png_bytes(2, 1, bytes([0, 0, 255, 0, 255, 0, 0, 0]))
    soll(zlib.decompress(png[png.index(b"IDAT") + 4:-16]) == b"\x00\xff\x00\x00\x00\x00\xff", "PNG")
    soll(all(p.exists() for p in V3.values()) and Path(MOSQUITTO).exists(), "Dateien")
    global PRUEF_START
    PRUEF_START = pruefsummen()
    soll(pruefsummen_ok(), "Prüfsummen")
    soll(udp_lauscht(OHNE[1]) is False, f"UDP {OHNE[1]} frei")
    try:
        BridgeProzess.hart_beenden(type("X", (), {"ziel": KV})())
        fehler.append("hart_beenden bei KV nicht gesperrt")
    except RuntimeError:
        pass
    for f in fehler:
        print("SELBSTTEST FEHLER:", f)
    print("SELBSTTEST", "OK" if not fehler else f"FEHLER ({len(fehler)})")
    return not fehler


def main():
    AUS.mkdir(parents=True, exist_ok=True)
    if "--selbsttest" in OPTIONEN:
        return 0 if selbsttest() else 1
    for name, f in (("--trocken", lauf_trocken), ("--gesamt", lauf_gesamt), ("--knx_neustart", lauf_knx_neustart),
                    ("--knx_abweichung", lauf_knx_abweichung),
                    ("--knx", lauf_knx)):
        if name in OPTIONEN:
            return f()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())

"""
Steuerbares Testprogramm, das sich nach aussen wie der Simulator verhält
(stdin «stop»/Ende von stdin, Ausgabe, Exit-Codes). Keine MQTT-Verbindung.

    python _fake_simulator.py <team> --modus <modus> [--dauer s] [--pid-datei pfad]
                              [--zaehler-datei pfad --erfolg-ab n]

Modi:
  normal        endet bei «stop» oder Ende von stdin mit 0
  exit2         meldet «FEHLER: Broker … nicht erreichbar», Exit-Code 2
  konfigfehler  meldet «error: …» wie argparse, Exit-Code 2
  absturz       Exit-Code 1 nach --dauer s (mit Fehlerspur)
  ende0         Exit-Code 0 nach --dauer s ohne Stopp
  haengt        ignoriert «stop» und Ende von stdin
  langsam       braucht nach «stop» --dauer s bis zum Ende
  viel_ausgabe  schreibt sehr viele Zeilen, verhält sich sonst wie normal
--erfolg-ab n: die ersten n−1 Starts verhalten sich gemäss --modus, ab dem n-ten Start wie «normal»
"""

import argparse
import os
import sys
import threading
import time
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("team", type=int)
p.add_argument("--modus", default="normal")
p.add_argument("--dauer", type=float, default=0.3)
p.add_argument("--pid-datei")
p.add_argument("--zaehler-datei")
p.add_argument("--erfolg-ab", type=int, default=0)
a, _ = p.parse_known_args()

if a.pid_datei:
    with open(a.pid_datei, "a", encoding="utf-8") as f:
        f.write(f"{os.getpid()}\n")

modus = a.modus
if a.zaehler_datei:
    z = Path(a.zaehler_datei)
    n = int(z.read_text()) + 1 if z.exists() else 1
    z.write_text(str(n))
    if a.erfolg_ab and n >= a.erfolg_ab:
        modus = "normal"

print("==================================================", flush=True)
print(f" FAKE-SIMULATOR TEAM {a.team} | Modus {modus}", flush=True)
print(f" Zufallsstartwert: {1000 + a.team}", flush=True)

if modus == "exit2":
    time.sleep(a.dauer)
    print(f"[Team {a.team}] FEHLER: Broker test.invalid:1883 nicht erreichbar: verweigert", flush=True)
    sys.exit(2)
if modus == "konfigfehler":
    print("usage: hallenbad.py [-h] [team]", flush=True)
    print("hallenbad.py: error: Teamnummer muss zwischen 1 und 10 liegen (erhalten: 11).", flush=True)
    sys.exit(2)
if modus == "absturz":
    time.sleep(a.dauer)
    raise RuntimeError("Absichtlicher Testabsturz")
if modus == "ende0":
    time.sleep(a.dauer)
    print(f"[Team {a.team}] beendet sich ohne Stopp", flush=True)
    sys.exit(0)
if modus == "haengt":
    print(f"[Team {a.team}] reagiert nicht auf stop", flush=True)
    while True:
        time.sleep(0.2)

stopp = threading.Event()


def lesen():
    for zeile in sys.stdin:
        if zeile.strip().lower() == "stop":
            break
    stopp.set()


threading.Thread(target=lesen, daemon=True).start()
i = 0
while not stopp.is_set():
    if modus == "viel_ausgabe":
        for _ in range(500):
            i += 1
            print(f"[Team {a.team}] Zeile {i} " + "x" * 80, flush=False)
        sys.stdout.flush()
    else:
        stopp.wait(0.05)
if modus == "langsam":
    time.sleep(a.dauer)
print(f"[Team {a.team}] Fake-Simulator beendet.", flush=True)
sys.exit(0)

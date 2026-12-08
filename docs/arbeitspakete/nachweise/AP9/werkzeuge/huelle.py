"""
AP9 – Hülle für einen Bridge-Prozess (Werkzeug, nicht versioniert).

Läuft in einer eigenen, verborgenen Konsole (vom Werkzeug mit CREATE_NEW_CONSOLE gestartet). Startet die Bridge
`python -B -m bridge --team N --konfig STAMM` als eigenen Prozess in einer eigenen Prozessgruppe dieser Konsole.
Steuerung über stdin:
  stopp  → CTRL_BREAK_EVENT an die Prozessgruppe der Bridge (regulärer Stopp, SIGBREAK, Exit-Code 0 erwartet)
Ausgabe auf stdout (JSON je Zeile): {"pid": …} nach dem Start, {"exit": …} nach dem Ende.
Konsolenausgabe der Bridge → Datei (argv[2]).
"""
import json
import os
import signal
import subprocess
import sys
import threading

signal.signal(signal.SIGBREAK, signal.SIG_IGN)
angaben = json.loads(sys.argv[1])
with open(sys.argv[2], "w", encoding="utf-8") as ausgabe:
    p = subprocess.Popen(angaben["befehl"], cwd=angaben.get("cwd"), stdout=ausgabe, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, env={**os.environ, **angaben.get("env", {})},
                         creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    print(json.dumps({"pid": p.pid}), flush=True)

    def lesen():
        for zeile in sys.stdin:
            if zeile.strip() == "stopp" and p.poll() is None:
                os.kill(p.pid, signal.CTRL_BREAK_EVENT)

    threading.Thread(target=lesen, daemon=True).start()
    p.wait()
print(json.dumps({"exit": p.returncode}), flush=True)

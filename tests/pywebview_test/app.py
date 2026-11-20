"""
AP1.1 – Machbarkeitstest pywebview

Minimales Fenster: Eine HTML-Oberfläche ruft über pywebview eine
Python-Funktion auf und zeigt deren Antwort an.

Start (manueller Test):
    python tests/pywebview_test/app.py

Start (automatischer Selbsttest, schliesst das Fenster selbst):
    python tests/pywebview_test/app.py --selbsttest
"""

import sys
import time
from datetime import datetime
from pathlib import Path

import webview

ANTWORT = "Verbindung zwischen HTML und Python erfolgreich!"
HTML_DATEI = Path(__file__).parent / "index.html"


def log(text):
    zeit = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    print(f"[{zeit}] {text}", flush=True)


class Api:
    """Alle öffentlichen Methoden sind in JavaScript unter
    window.pywebview.api verfügbar."""

    def python_aufrufen(self):
        log("Python: python_aufrufen() wurde von JavaScript aufgerufen")
        return ANTWORT


def selbsttest(window, ergebnis):
    """Klickt den Button über die Oberfläche, wartet auf die Antwort
    im DOM und schliesst danach das Fenster."""
    try:
        # Warten, bis pywebviewready ausgelöst und der Button aktiv ist
        for _ in range(100):
            if window.evaluate_js("!document.getElementById('btn').disabled"):
                break
            time.sleep(0.1)
        else:
            log("Selbsttest: Button wurde nicht aktiv (pywebviewready fehlt?)")
            return

        log("Selbsttest: pywebviewready erkannt, klicke Button")
        window.evaluate_js("document.getElementById('btn').click()")

        for _ in range(100):
            text = window.evaluate_js("document.getElementById('antwort').textContent")
            if text == ANTWORT:
                log(f"Selbsttest: Antwort im Fenster angezeigt: «{text}»")
                ergebnis["ok"] = True
                return
            time.sleep(0.1)
        log(f"Selbsttest: erwartete Antwort nicht erhalten, zuletzt: «{text}»")
    except Exception as fehler:
        log(f"Selbsttest: Fehler: {fehler!r}")
    finally:
        window.destroy()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    auto = "--selbsttest" in sys.argv
    log(f"Python {sys.version.split()[0]} | pywebview gestartet | Selbsttest: {auto}")

    window = webview.create_window(
        "AP1.1 – pywebview Machbarkeitstest",
        url=str(HTML_DATEI),
        js_api=Api(),
        width=640,
        height=420,
    )

    ergebnis = {"ok": False}
    if auto:
        webview.start(selbsttest, (window, ergebnis))
    else:
        webview.start()

    log(f"Fenster geschlossen | GUI-Backend: {getattr(webview, 'guilib', None)}")

    if auto:
        log("SELBSTTEST " + ("ERFOLGREICH" if ergebnis["ok"] else "FEHLGESCHLAGEN"))
        sys.exit(0 if ergebnis["ok"] else 1)


if __name__ == "__main__":
    main()

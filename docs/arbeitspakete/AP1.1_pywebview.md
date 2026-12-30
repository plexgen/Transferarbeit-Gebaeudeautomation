# AP1.1 – Machbarkeitstest pywebview

| | |
|---|---|
| **Datum** | 20.11.2026 |
| **Status** | geprüft – technisch erfolgreich. **Nachtrag 29.12.2026:** Der Auftraggeber hat die gemeinsame formelle Abnahme dieses Pakets mit AP1.1, AP2.1, AP3, AP4 und AP7.4 für die Schlussabnahme genehmigt (E-R-11; Auftrag «Etappe 5»); **vollzogen am 30.12.2026** mit der persönlichen Bestätigung des Auftraggebers für dieses Paket ([Schlussabnahmeprotokoll](nachweise/Schlussabnahme_Transferarbeit.md) Abschnitt 2). Die Gesamtschlussabnahme der Transferarbeit ist am 30.12.2026 erteilt (Schlussabnahmeprotokoll Abschnitt 8). Dokumentierte Einschränkungen und offene Nachweise bleiben bestehen |
| **Vorgänger** | AP0.1 – Entwicklungsumgebung |
| **Ergebnis** | ✅ machbar – JavaScript → Python → JavaScript funktioniert |

## Ziel

Prüfen, ob pywebview unter Windows mit der bestehenden virtuellen Umgebung
(Python 3.14.4) funktioniert: Eine HTML-Oberfläche ruft eine Python-Funktion auf
und zeigt deren Antwort an.

## Umgebung

| Komponente | Version / Wert |
|---|---|
| Betriebssystem | Windows 11 (10.0.26200) |
| Python | 3.14.4 (64 bit), venv `%USERPROFILE%\.venvs\transferarbeit-ga` |
| pywebview | 6.2.1 |
| GUI-Backend | WinForms (`webview.platforms.winforms`) via pythonnet |
| Renderer | `edgechromium` (Microsoft Edge WebView2) |
| WebView2-Runtime | 157.0.4341.60 (bereits vorhanden, nichts installiert) |

## Vorbereitung

| Prüfung | Ergebnis |
|---|---|
| Interpreter | `C:\Users\Jarno TEKO\.venvs\transferarbeit-ga\Scripts\python.exe`, aktive venv |
| Pakete vorher | nur `pip 26.0.1` |
| Git | Branch `main`, sauber, synchron mit `origin/main` (Stand `e32d1b8`) |
| `tests/pywebview_test/` | existierte nicht |
| WebView2 | per Registry gefunden (Version 157.0.4341.60) |

## Installation

```powershell
& "$env:USERPROFILE\.venvs\transferarbeit-ga\Scripts\python.exe" -m pip install pywebview==6.2.1
```

**Beobachtung:** Ein erster Probelauf mit `--only-binary=:all:` (nur fertige Wheels) fiel
auf die veraltete Version pywebview 3.4 zurück. Grund: Die Abhängigkeit `proxy_tools 0.1.0`
ist nur als Quellpaket verfügbar. Sie ist reines Python und wird ohne Compiler gebaut.
Deshalb wurde pywebview mit fixierter Version 6.2.1 ohne diese Einschränkung installiert.

### Tatsächlich installierte Pakete

| Paket | Version | Herkunft |
|---|---|---|
| pywebview | 6.2.1 | direkt |
| pythonnet | 3.2.1 | Abhängigkeit (WinForms unter Windows) |
| clr_loader | 0.3.1 | Abhängigkeit von pythonnet |
| cffi | 2.1.1 | Abhängigkeit von clr_loader (Wheel cp314) |
| pycparser | 3.12 | Abhängigkeit von cffi |
| bottle | 0.13.4 | Abhängigkeit (lokaler HTTP-Server für HTML-Dateien) |
| proxy_tools | 0.1.0 | Abhängigkeit (aus Quellpaket gebaut) |
| typing_extensions | 4.16.0 | Abhängigkeit |

`pip check`: keine Konflikte.

### Festgestellter Stand der venv nach AP1.1

Festgelegte Version für das Projekt: **pywebview 6.2.1** (in `requirements.txt` fixiert).

`pip list` nach der Installation:

```
bottle            0.13.4
cffi              2.1.1
clr_loader        0.3.1
pip               26.0.1
proxy_tools       0.1.0
pycparser         3.12
pythonnet         3.2.1
pywebview         6.2.1
typing_extensions 4.16.0
```

Die Abhängigkeiten von pywebview werden nicht separat in `requirements.txt`
aufgeführt; pip löst sie über `pywebview==6.2.1` automatisch auf.

## Testdateien

| Datei | Inhalt |
|---|---|
| `tests/pywebview_test/app.py` | Einstiegspunkt, Klasse `Api` mit `python_aufrufen()`, optionaler Selbsttest |
| `tests/pywebview_test/index.html` | Überschrift, Button «Python aufrufen», Statuszeile, Antwortfeld |
| `tests/pywebview_test/app.js` | Wartet auf `pywebviewready`, ruft `window.pywebview.api.python_aufrufen()` auf, zeigt die Antwort an |

Ablauf:
1. Der Button ist beim Laden deaktiviert.
2. Beim Ereignis `pywebviewready` wird er aktiviert (zusätzlich wird geprüft, ob die API
   schon vorher verfügbar war).
3. Klick → `await window.pywebview.api.python_aufrufen()` → Python gibt
   «Verbindung zwischen HTML und Python erfolgreich!» zurück → Anzeige im Antwortfeld.

Start:
```powershell
# manueller Test
& "$env:USERPROFILE\.venvs\transferarbeit-ga\Scripts\python.exe" tests\pywebview_test\app.py

# automatischer Selbsttest (klickt den Button selbst, liest die Antwort aus dem DOM, schliesst das Fenster)
& "$env:USERPROFILE\.venvs\transferarbeit-ga\Scripts\python.exe" tests\pywebview_test\app.py --selbsttest
```

## Testergebnis

Selbsttest unter Windows, Ausgabe:

```
[18:37:41.327] Python 3.14.4 | pywebview gestartet | Selbsttest: True
[18:37:45.039] Selbsttest: pywebviewready erkannt, klicke Button
[18:37:45.060] Python: python_aufrufen() wurde von JavaScript aufgerufen
[18:37:45.065] Selbsttest: Antwort im Fenster angezeigt: «Verbindung zwischen HTML und Python erfolgreich!»
[18:37:46.543] Fenster geschlossen | GUI-Backend: webview.platforms.winforms
[18:37:46.543] SELBSTTEST ERFOLGREICH
Exit-Code: 0
```

Nachgewiesen:
- `pywebviewready` wird ausgelöst, die API ist danach verfügbar.
- JavaScript → Python: Der Klick führt die Python-Methode aus (Log-Zeile von Python).
- Python → JavaScript: Der Rückgabewert erscheint im DOM des Fensters.
- Antwortzeit Klick → Anzeige: ca. 25 ms.

Zusätzliche Prüfung des Renderers: `webview.renderer = edgechromium`,
User-Agent `... Chrome/157.0.0.0 ... Edg/157.0.0.0`.

## Einschränkungen und Hinweise

- **Startzeit:** ca. 3–4 s vom Programmstart bis `pywebviewready` (Laden von .NET/WinForms
  und WebView2). Für eine Desktop-Anwendung akzeptabel.
- **WebView2 ist Voraussetzung:** Auf dem Testsystem vorhanden. Auf Zielrechnern ohne
  WebView2-Runtime würde pywebview nicht mit `edgechromium` laufen; das ist bei der
  EXE-Paketierung (AP1) zu berücksichtigen.
- **`proxy_tools`** ist nur als Quellpaket verfügbar; bei einer Installation mit
  `--only-binary` fällt pip auf eine alte pywebview-Version zurück. pywebview muss daher
  mit fixierter Version installiert werden.
- **`requirements.txt`**: `pywebview==6.2.1` wurde nach der Prüfung von AP1.1 fixiert.
- **Manueller Test:** Durch den Anwender unter Windows erfolgreich durchgeführt. Nach dem
  Klick auf «Python aufrufen» wurde die Python-Antwort korrekt in der HTML-Oberfläche
  angezeigt. Der automatische Selbsttest verwendet denselben Weg über den Button und `app.js`.

## Nicht Teil von AP1.1

Keine Dozentenoberfläche, keine MQTT- oder KNX-Funktionen.

## Änderungen an bestehenden Dateien

- Während der ursprünglichen Durchführung von AP1.1 wurden keine bestehenden
  Projektdateien verändert.
- Nach der Prüfung wurden folgende Änderungen ausdrücklich freigegeben; sie gehören
  ebenfalls zu AP1.1:
  - `requirements.txt`: `pywebview==6.2.1` fixiert, Kopfkommentar angepasst.
  - `README.md`: Projektstand (AP0.1 abgeschlossen, AP1 laufend, AP1.1 technisch
    erfolgreich), installierte Abhängigkeit pywebview 6.2.1, GitHub-Repository verbunden.
- Originaldateien in `original/` blieben unverändert (SHA-256 geprüft).

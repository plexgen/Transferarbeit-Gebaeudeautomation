# AP10 – Konzept: EXE-Builds der beiden Anwendungen

| | |
|---|---|
| **Datum** | 29.12.2026 |
| **Status** | freigegeben und **umgesetzt** am 29.12.2026 (Auftrag «AP10 – Umsetzung gemäss Konzept und anschliessende Schlussregression SA-3»); Ergebnis im [Protokoll AP10](AP10_exe.md). Das Konzept bleibt als Planungsstand unverändert |
| **Auftrag** | «Etappe 5 – Entscheidumsetzung und Vorbereitung der Schlussabnahme» (29.12.2026): AP10 wieder aufnehmen und vor der Abgabe umsetzen; bei Änderungen ausserhalb des genehmigten Umfangs anhalten und fragen |
| **Ziel** | Kann-Ziel (Plan [AP2.1](AP2.1_architektur.md) Nr. AP10: «EXE-Builds der beiden Anwendungen und Verteilung (E10)», 0,5–1 AT) |

## 1. Dokumentierter Umfang [Beleg]

| Quelle | Aussage |
|---|---|
| [Entscheidungsprotokoll](../architektur/entscheidungsprotokoll.md) E10 | zwei Windows-Anwendungen: Dozenten-Anwendung und Bridge; EXE erst nach den Machbarkeitstests; Simulatorstart aus der EXE muss geprüft werden |
| Entscheidungsprotokoll P2, P3 | P2 onedir-EXE «grundsätzlich nachgewiesen» mit Testprogrammen, **offen:** eigentliche Anwendungen, andere PCs; P3 Kindprozess aus derselben EXE mit Betriebsart-Argument nachgewiesen. Beide an AP10 übergeben |
| [AP1.4](AP1.4_machbarkeit.md) Kap. 3, 4 | PyInstaller 6.22.3, onedir, `--windowed`; alle Bibliotheken (pywebview mit pythonnet/WebView2, tkinter, xknx, paho-mqtt, sqlite3) laufen in der EXE; in einer Fenster-EXE ist `sys.stdout` `None`; Kindprozess über `sys.executable --kind` funktioniert; Beobachtung P5c: ein Kind kann nach dem Ende der Eltern-EXE verwaist weiterlaufen |
| [AP5-Konzept](AP5_konzept_prozessverwaltung.md), [AP5](AP5_prozessverwaltung.md) Nr. 5 | Befehl in der EXE `[sys.executable, --modus, simulator, …]`; «Verhalten in der EXE erst in AP10»; `simulator_befehl()` meldet in der EXE bewusst einen Fehler |
| `src/dozent/prozesse.py` `simulator_befehl()` | `if sys.frozen: raise RuntimeError("Start der Simulatoren aus der EXE ist noch nicht umgesetzt (AP10).")` |
| `requirements-dev.txt` | `pyinstaller==6.22.3`; im venv installiert (geprüft 29.12.2026) – **keine Paketinstallation nötig** |
| Datenablage | `%LOCALAPPDATA%\Transferarbeit-GA` (`common/konfiguration.py`, E5): unabhängig vom Programmordner, also auch für die EXE gültig |

Nicht im dokumentierten Umfang: Installationsprogramm, Code-Signatur, automatische Updates, Veröffentlichung der EXE
(z. B. als GitHub-Release), Tests auf anderen PCs.

## 2. Vorgeschlagene Umsetzung

| Nr. | Schritt | Dateien | Bereich |
|---|---|---|---|
| U-1 | Simulatorbefehl in der EXE: `[sys.executable, "--modus", "simulator", *argumente]` statt Fehler | `src/dozent/prozesse.py` (`simulator_befehl`) | **geschützt (`src/`), Freigabe nötig** |
| U-2 | Betriebsart in der Dozenten-EXE: beginnt die Kommandozeile mit `--modus simulator`, startet `simulator.hallenbad.main(rest)`, sonst wie bisher die Dozenten-Anwendung | `src/dozent/app.py` (`main`) oder ein neues Startskript (U-3) | **geschützt bzw. neu, Freigabe nötig** |
| U-3 | Startskripte für PyInstaller (die Bridge-Oberfläche nutzt relative Importe und braucht ein Startskript) | neu: `scripts/exe_dozent.py`, `scripts/exe_bridge.py` | neu in `scripts/` |
| U-4 | Bauskript: zwei onedir-Fenster-EXE, Web-Dateien (`src/web/`) als Daten; Build- und Ausgabeordner **ausserhalb von OneDrive** (`%LOCALAPPDATA%\Temp\transferarbeit_exe\`); keine EXE im Repository | neu: `scripts/exe_bauen.py` | neu in `scripts/` |
| U-5 | Offline-Tests für U-1/U-2 (neuer Zweig, bestehende Tests unverändert) | neu: `tests/dozent/test_ap10_exe_befehl.py` | **geschützt (`tests/`), Freigabe nötig** |
| U-6 | EXE-Prüfung am Testrechner: Bau ohne Fehler; Dozenten-EXE startet; ein Simulator startet aus der EXE und meldet sich am lokalen Broker; «Stopp» beendet ihn; beim Schliessen der Dozenten-EXE endet der Simulator (Job Object, P5c); Bridge-EXE startet mit `--team 1` und zeigt die Oberfläche; `bridge.exe --help` | Protokoll AP10, Nachweise | manuell bzw. teilautomatisch; Broker `127.0.0.1` |
| U-7 | Dokumentation: Abschnitt «EXE-Programme» in `installation.md`, `einschraenkungen.md` (keine Signatur, SmartScreen, nur dieser PC), Protokoll AP10 | `docs/` | Dokumentation |
| U-8 | Schlussregression SA-3 nach der Umsetzung (fünf Bereiche nach `tests/LIESMICH.md` 3.1, zweimal; GUI-Selbsttest; `pip check`; Prüfsummen) | Nachweise | – |

## 3. Abhängigkeiten und Voraussetzungen

- Freigabe der Änderungen in `src/` (U-1, U-2) und `tests/` (U-5). Ohne U-1 kann die Dozenten-EXE keine Simulatoren
  starten; die EXE wäre dann für den Unterricht unbrauchbar.
- Freigabe für neue Dateien in `scripts/` und für einen Nachweisordner `docs/arbeitspakete/nachweise/AP10/` (`CLAUDE.md` 4).
- Lokaler Broker auf `127.0.0.1:1883` für U-6; keine Verbindung zu öffentlichen Brokern.
- Kein KNX nötig; falls die Bridge-EXE mit KNX geprüft werden soll: KNX Virtual mit **einem** Tunnel, ETS nicht gleichzeitig.
- Nach jeder Codeänderung gilt die AP11-Regel: T-2a und T-2b wiederholen (U-8).

## 4. Prüfkriterien (Vorschlag)

| Nr. | Kriterium |
|---|---|
| V-AP10-1 | beide EXE bauen ohne Fehler; Bauprotokoll abgelegt |
| V-AP10-2 | Dozenten-EXE startet; Simulator aus der EXE startet, sendet und stoppt; nach dem Schliessen läuft kein Simulator weiter |
| V-AP10-3 | Bridge-EXE startet mit `--team N`; `--help` liefert Exit-Code 0 |
| V-AP10-4 | Regression SA-3 zweimal grün, bestehende Tests unverändert |
| V-AP10-5 | keine EXE und keine Build-Dateien im Repository; Prüfsummen und geschützte Dateien unverändert |
| V-AP10-6 | Grenzen dokumentiert: nur dieser PC, ohne Code-Signatur, andere PCs ungeprüft |

## 5. Zeitbedarf [Einschätzung]

Technische Arbeit etwa **1,0 bis 1,5 AT**: U-1 bis U-5 etwa 0,5 AT, U-6 und U-7 etwa 0,5 AT, U-8 mit zwei
Regressionen etwa 0,25 AT, Reserve für Bauprobleme (pythonnet/WebView2, Datendateien) 0,25 AT. Plan AP2.1: 0,5–1 AT.
Ist-Aufwand wird nicht geschätzt (E-R-3).

## 6. Risiken

| Risiko | Umgang |
|---|---|
| Virenscanner oder SmartScreen blockieren die unsignierte EXE | dokumentieren; Start aus dem venv bleibt der Regelweg |
| Datendateien (Web-Oberfläche) fehlen in der EXE | in U-6 prüfen |
| Konsolenausgabe in der Fenster-EXE (`sys.stdout` `None`, AP1.4) | Simulator bekommt Pipes von der Dozenten-Anwendung; Bridge-EXE in U-6 prüfen |
| Umsetzung verzögert die Abgabe | Abbruchpunkt: wenn U-6 bis zum 08.01.2027 nicht bestanden ist, AP10 als «begonnen, nicht abgeschlossen» dokumentieren (Entscheid Auftraggeber) |

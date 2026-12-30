# AP10 – EXE-Builds der beiden Anwendungen (Protokoll)

| | |
|---|---|
| **Datum** | 29.12.2026 |
| **Status** | **umgesetzt und geprüft am 29.12.2026** (V-AP10-1 bis -6 erfolgreich, Grenzen gemäss Kapitel 8); **formell abgenommen** durch den Auftraggeber am 29.12.2026 (Entscheid des Auftraggebers, bestätigt am 30.12.2026; Kapitel 9). Nicht committet |
| **Auftrag** | «AP10 – Umsetzung gemäss Konzept und anschliessende Schlussregression SA-3» (29.12.2026) |
| **Konzept** | [AP10_konzept_exe.md](AP10_konzept_exe.md) (U-1 bis U-8, V-AP10-1 bis -6) |
| **Ziel** | Kann-Ziel (Plan [AP2.1](AP2.1_architektur.md) Nr. AP10, E10) |
| **Nachweise** | [nachweise/AP10/](nachweise/AP10/LIESMICH.md) |
| **Ist-Aufwand** | nicht erfasst (E-R-3) |

## 1. Ergebnis in Kürze

- Beide Anwendungen sind als Windows-Programme (PyInstaller 6.22.3, onedir, Fenster-EXE) gebaut, ohne Fehler.
- Die Dozenten-EXE startet Simulatoren aus der EXE heraus (`dozent.exe --modus simulator …`). Start, Messwerte am
  Broker, «Stopp» und das Ende der Simulatoren beim harten Beenden der Dozenten-EXE (Job Object) sind über die
  Oberfläche nachgewiesen.
- Die Bridge-EXE startet mit `--team 1`, verbindet sich mit dem lokalen Broker, meldet `online` und nach dem
  Schliessen mit Rückfrage `offline` (Exit-Code 0). `--help` liefert Exit-Code 0.
- Geprüft wurde **nur auf dem Testrechner** (Windows 11 Home), mit lokalem Broker `127.0.0.1:1883` und **ohne KNX**.
- Programmcode: eine Änderung in `src/dozent/prozesse.py`; `src/dozent/app.py` bleibt unverändert (Kapitel 3).

## 2. Umsetzung U-1 bis U-8

| Nr. | Schritt | Ergebnis | Dateien |
|---|---|---|---|
| U-1 | Simulatorbefehl in der EXE | **erledigt:** im EXE-Betrieb `[sys.executable, "--modus", "simulator", *argumente]` statt Abbruch; Entwicklungsbetrieb unverändert | `src/dozent/prozesse.py` (`EXE_MODUS_SIMULATOR`, `simulator_befehl`) |
| U-2 | Betriebsart der Dozenten-EXE | **erledigt, im Startskript** statt in `app.py` (Kapitel 3, T-1) | `scripts/exe_dozent.py` |
| U-3 | Startskripte | **erledigt** | `scripts/exe_dozent.py`, `scripts/exe_bridge.py` |
| U-4 | Bauskript | **erledigt:** zwei onedir-Fenster-EXE, `src/web` als Daten, Ziel ausserhalb von OneDrive und ausserhalb des Projektordners, Prüfung der Pflichtdateien und Suche nach eingebetteten Entwicklungspfaden | `scripts/exe_bauen.py` |
| U-5 | Offline-Tests | **erledigt:** 13 neue Tests, bestehende Tests unverändert | `tests/dozent/test_ap10_exe_befehl.py` |
| U-6 | EXE-Prüfung | **erledigt** (Kapitel 5), teilautomatisch über Windows UI Automation | Prüfwerkzeug `nachweise/AP10/werkzeug/` |
| U-7 | Dokumentation | **erledigt** | [installation.md](../bedienung/installation.md) 4.5, [einschraenkungen.md](../bedienung/einschraenkungen.md) 6 und 7, dieses Protokoll |
| U-8 | Schlussregression SA-3 | **erledigt:** zweimal 1348 OK, GUI-Selbsttest 103/103, Prüfsummen gültig (Kapitel 6) | Nachweise `nachweise/AP10/sa3/` |

## 3. Technische Entscheide und Abweichungen

| Nr. | Entscheid | Begründung |
|---|---|---|
| T-1 | Betriebsart im **Startskript** `scripts/exe_dozent.py`, nicht in `src/dozent/app.py` | Die Umschaltung betrifft nur die EXE. Ein Simulator darf weder die Einzelinstanz-Sperre noch die Protokolldatei der Dozenten-Anwendung übernehmen; die Weiche muss deshalb vor `app.main()` greifen. Die Startwege der Entwicklung bleiben unverändert, `app.py` bleibt unangetastet |
| T-2 | Die Betriebsart gilt nur, wenn `--modus` das **erste** Argument ist; eine unbekannte oder fehlende Betriebsart endet mit Exit-Code 2 und Meldung | keine Verwechslung mit Argumenten der Dozenten-Anwendung; klare Fehlermeldung |
| T-3 | In der Fenster-EXE fehlende Standardströme (`None`) werden durch `os.devnull` ersetzt | AP1.4: `sys.stdout` ist in einer Fenster-EXE `None`; ein Simulator erhält von der Dozenten-Anwendung Pipes und schreibt dorthin |
| T-4 | Bridge-EXE nur mit Oberfläche (`bridge.gui`) | Die Oberfläche nutzt relative Importe und braucht ein Startskript. `--einrichten` und die Konsolenform bleiben in der venv (Fenster-EXE hat keine Konsole) |
| T-5 | Bauziel `%LOCALAPPDATA%\Temp\transferarbeit_exe`; OneDrive, Netzpfade und der Projektordner werden abgelehnt | `CLAUDE.md` 3 (OneDrive); keine EXE im Repository |
| T-6 | Prüfwerkzeug (UIA) im Nachweisordner, nicht in `tests/` | reine Prüfhilfe für U-6, keine Offline-Testsuite; kein Eingriff in `tests/` über die Freigabe hinaus |

Abweichungen vom Konzept: keine im Umfang. Neu gegenüber dem Konzept ist nur die Form von U-2 (T-1), die der Auftrag
ausdrücklich zur Wahl stellte.

## 4. Build (V-AP10-1)

Bau am 29.12.2026 mit `python -B scripts\exe_bauen.py`, Python 3.14.10, PyInstaller 6.22.3, Ziel
`%LOCALAPPDATA%\Temp\transferarbeit_exe`.

| Programm | Exit-Code | Dauer | Dateien | Grösse | Pflichtdateien | eingebettete Entwicklungs-, OneDrive- oder Benutzerpfade | Warnungen im Bauprotokoll |
|---|---|---|---|---|---|---|---|
| dozent | 0 | 12,1 s | 67 | 39,5 MB (37,7 MiB) | `dozent.exe`, `_internal/web/index.html`, `app.js` vorhanden | 0 | 2 (`pycparser.lextab`/`yacctab` nicht gefunden: Hinweis des PyInstaller-Hooks, ohne Folge in U-6) |
| bridge | 0 | 8,3 s | 43 | 39,1 MB (37,3 MiB) | `bridge.exe` vorhanden | 0 | 0 |

SHA-256 der geprüften EXE und Bauprotokolle (persönliche Pfade durch Platzhalter ersetzt):
[nachweise/AP10/bau/](nachweise/AP10/bau/build_bestand.txt). Die EXE selbst liegen nicht im Repository.

## 5. EXE-Prüfung (U-6)

Durchgeführt am 29.12.2026 mit `nachweise/AP10/werkzeug/exe_pruefung.py` (Phasen `vorbereiten`, `simulator`,
`dozent`, `bridge`), lokaler Broker Mosquitto 2.1.4 auf `127.0.0.1:1883`, Topic-Basis `AP10-Test`, Datenordner auf
einen Prüfordner umgeleitet (`LOCALAPPDATA`), damit die echten Daten unberührt bleiben. Die Oberflächen wurden über
Windows UI Automation bedient (Knöpfe auslösen, Fenster schliessen, Rückfrage bestätigen). Zusammenhängender
Schlusslauf 11:40 Uhr: alle Phasen bestanden.

### 5.1 Simulator direkt aus der Dozenten-EXE

`dozent.exe --modus simulator 2 --broker 127.0.0.1 --port 1883 --basis AP10-Test --seed 4711 --intervall 1`:
Startmeldung mit Topic-Basis `AP10-Test/team2/hallenbad`, 19 Nachrichten am Broker, Status `online`, nach `stop`
über die Standardeingabe Status `offline` und Exit-Code 0.

### 5.2 Simulatorstart über die Oberfläche der Dozenten-EXE (V-AP10-2)

| Nr. | Schritt | Ergebnis |
|---|---|---|
| 1 | Fenster «Transferarbeit Gebäudeautomation» erscheint | OK |
| 2 | Reiter «Simulatoren» | OK |
| 3 | Knopf «Start» Team 1 | OK |
| 4 | Kindprozess `dozent.exe --modus simulator 1 --broker 127.0.0.1 --port 1883 --basis AP10-Test --intervall 5.0 --seed 4711` mit der Dozenten-EXE als Elternprozess | OK |
| 5 | Messwerte von Team 1 am Broker (nur live gesendete Nachrichten gezählt) | OK, 18 Nachrichten |
| 6 | Status Team 1 `online` | OK |
| 7 | Knopf «Stopp» | OK |
| 8 | Simulator beendet (Protokoll: «Gestoppt (Exit-Code 0)») | OK |
| 9 | Status Team 1 `offline` | OK |
| 10 | erneuter Start (erster aktiver Start-Knopf, Team 2) | OK |
| 11 | Dozenten-EXE hart beendet (`taskkill /F`): Simulator endet mit (Job Object, P5c); Protokoll: «Job Object: zugeordnet» | OK |
| 12 | keine `dozent.exe` aus der Prüfung mehr aktiv | OK |

Nicht geprüft: geordnetes Schliessen der Dozenten-EXE über das Fenster bei laufendem Simulator (im
Entwicklungsbetrieb seit AP5.2 belegt); Dauerbetrieb; mehrere gleichzeitig laufende Simulatoren aus der EXE.

### 5.3 Bridge-EXE (V-AP10-3)

| Nr. | Schritt | Ergebnis |
|---|---|---|
| 1 | `bridge.exe --help`: Exit-Code 0 | OK |
| 2 | `bridge.exe` ohne `--team`: Exit-Code 2, kein Fenster | OK |
| 3 | `bridge.exe --team 1`: Fenster «KNX-MQTT-Bridge - Team 1» | OK |
| 4 | Bridge meldet `online` auf `B-TGA-23-T-a/team1/bridge/status` | OK (Standard-Basis aus `--einrichten`, AP7.7-OP-3) |
| 5 | Fenster schliessen, Rückfrage mit «Ja» bestätigt | OK |
| 6 | Exit-Code 0 | OK |
| 7 | Meldung `offline` | OK |

Ohne KNX Virtual: Die Bridge meldete erwartungsgemäss fehlgeschlagene Tunnelversuche. KNX-Funktion aus der EXE ist
**nicht geprüft**.

### 5.4 Datenablage

Die EXE schrieben nur in den umgeleiteten Datenordner (`…\Transferarbeit-GA\dozent.db`, `dozent\`,
`bridge\team1\`). Der echte Ordner `%LOCALAPPDATA%\Transferarbeit-GA` blieb unverändert (keine Datei nach
11:00 Uhr geändert).

### 5.5 Befunde während der Prüfung

| Nr. | Befund | Umgang |
|---|---|---|
| B-1 | `bridge.exe --help` nennt als Aufruf «python -m bridge.gui» (Programmname im argparse fest) | dokumentiert ([einschraenkungen.md](../bedienung/einschraenkungen.md) 6); Korrektur wäre eine Änderung in `src/bridge/` ausserhalb des Umfangs |
| B-2 | Werkzeugfehler: Reiterknöpfe mit `aria-pressed` und die Knöpfe der Windows-Rückfrage bieten kein InvokePattern | nur im Prüfwerkzeug behoben (TogglePattern bzw. `BM_CLICK`); keine Änderung am Programm. Erste Läufe dadurch mit «NOK» bei Reiter bzw. Schliessen, danach Schlusslauf vollständig |
| B-3 | Werkzeug: Die Zählung schloss zunächst retained-Nachrichten nicht aus; der «zweite Start» war als Team 1 bezeichnet, traf aber Team 2 | im Werkzeug korrigiert, Schlusslauf mit korrigierter Zählung |

## 6. Regression und SA-3 (V-AP10-4, U-8)

Durchgeführt am 29.12.2026, 11:41 bis 11:50 Uhr, Stand: `a5e8b69` mit den AP10-Änderungen (uncommittet), venv Python
3.14.10, ohne laufenden Broker und ohne KNX Virtual. Befehle nach [tests/LIESMICH.md](../../tests/LIESMICH.md) 3.1
mit `-B -W error::DeprecationWarning`.

| Prüfung | Lauf 1 | Lauf 2 | Erwartet |
|---|---|---|---|
| grundlagen | 312 OK | 312 OK | 312 |
| bridge | 539 OK | 539 OK | 539 |
| gui | 146 OK | 146 OK | 146 |
| dozent | 315 OK | 315 OK | 302 + 13 neue AP10-Tests |
| simulator (`test_[pst]*.py`) | 36 OK | 36 OK | 36 |
| **Summe** | **1348 OK** | **1348 OK** | 1335 + 13 |
| GUI-Selbsttest | 103/103 bestanden | – | 103/103 |
| `pip check` | «No broken requirements found.» | – | ohne Befund |
| statische Prüfungen (Isolation, V19, `TestStatisch`) | 33 OK | – | 33 OK |

Hinweis: Der Broker aus U-6 wurde kurz nach dem Start von Lauf 1 beendet; der Bereich `grundlagen` in Lauf 1 lief
deshalb teilweise mit laufendem Broker. Lauf 2 lief vollständig ohne Broker; beide Läufe sind gleich.

Prüfsummen und geschützte Bereiche (29.12.2026):

| Prüfung | Ergebnis |
|---|---|
| SHA-256 ETS-Datei `config/test/KNX Virtual Schalter.knxproj` | `F24B546C…1B4B2`, unverändert |
| Sammelprüfsumme `bewertung/` (nur Hash, kein Inhalt gelesen) | `c27a9b1d…de961`, unverändert |
| `SHA256SUMS.txt` AP7.7 / AP9 / AP11 / S4 | 96/96, 169/169, 33/33, 26/26 gültig |
| `git diff --stat 051a377 -- src tests config original` | nur `src/dozent/prozesse.py` (+11/−2); neu nur `tests/dozent/test_ap10_exe_befehl.py` |
| EXE oder Build-Dateien im Repository (`*.exe`, `*.spec`, `*.pyd`, `build/`, `dist/`) | keine |

Ausgaben: [nachweise/AP10/sa3/](nachweise/AP10/sa3/zusammenfassung.txt).

## 7. Prüfkriterien V-AP10-1 bis -6

| Nr. | Kriterium | Beurteilung | Nachweis |
|---|---|---|---|
| V-AP10-1 | beide EXE bauen ohne Fehler; Bauprotokoll abgelegt | **erfolgreich** | Kapitel 4; `nachweise/AP10/bau/` |
| V-AP10-2 | Dozenten-EXE startet; Simulator aus der EXE startet, sendet und stoppt; nach dem Schliessen läuft kein Simulator weiter | **erfolgreich** für den geprüften Ablauf (Start, Senden, «Stopp», hartes Beenden der Dozenten-EXE). Geordnetes Schliessen über das Fenster bei laufendem Simulator in der EXE nicht eigens geprüft | Kapitel 5.1, 5.2; `nachweise/AP10/exe_pruefung/` |
| V-AP10-3 | Bridge-EXE startet mit `--team N`; `--help` liefert Exit-Code 0 | **erfolgreich** (Team 1, MQTT online/offline, Exit-Code 0); KNX aus der EXE nicht geprüft | Kapitel 5.3 |
| V-AP10-4 | Regression SA-3 zweimal grün, bestehende Tests unverändert | **erfolgreich** (2 × 1348 OK; bestehende Testdateien unverändert) | Kapitel 6 |
| V-AP10-5 | keine EXE und keine Build-Dateien im Repository; Prüfsummen und geschützte Dateien unverändert | **erfolgreich** | Kapitel 6 |
| V-AP10-6 | Grenzen dokumentiert: nur dieser PC, ohne Code-Signatur, andere PCs ungeprüft | **erfolgreich** | Kapitel 8; [installation.md](../bedienung/installation.md) 4.5; [einschraenkungen.md](../bedienung/einschraenkungen.md) 6 |

Die Abnahme von AP10 entscheidet der Auftraggeber. Er hat AP10 am 29.12.2026 formell abgenommen (Kapitel 9).

## 8. Grenzen (V-AP10-6)

- Geprüft nur auf dem Testrechner (Windows 11 Home); andere PCs, Windows 10 und Rechner ohne WebView2 sind ungeprüft.
  *Nachtrag 30.12.2026:* `bridge.exe` und `editor.exe` liefen zusätzlich im Zweitrechner-Test auf einem zweiten Rechner
  (VM auf separatem Notebook, Windows-Version nicht dokumentiert; [AP13-Protokoll](AP13_team_mapping_editor.md)
  Kapitel 6e). `dozent.exe` lief nur auf dem Testrechner. Weitere PCs, Windows 10 und Rechner ohne WebView2 bleiben
  ungeprüft. Die Prüfung von AP10 selbst und ihre Beurteilung sind unverändert.
- Keine Code-Signatur; SmartScreen oder Virenscanner können warnen oder blockieren.
- Kein Installationsprogramm, keine automatischen Updates, keine Veröffentlichung der EXE (z. B. GitHub-Release).
- Bridge-EXE nur mit Oberfläche; `--einrichten` und die Konsolenform nur aus der venv.
- KNX-Funktion aus der Bridge-EXE nicht geprüft (Prüfung ohne KNX Virtual).
  *Nachtrag 30.12.2026:* Im Zweitrechner-Test (AP13, Szenario L) lief `bridge.exe` auf Rechner 2 zusammen mit KNX
  Virtual (ein Tunnel, Team 1, Gruppenadressen 0/0/1 und 0/0/2, DPT 1.001). Über Broker-Log und MQTT-Mitschnitt auf
  Rechner 1 belegt sind Statusmeldungen der Bridge auf Befehle (ZR-5, ZR-14) und nach direkten Schaltungen in KNX
  Virtual (ZR-6). Bedienung und Anzeigen in KNX Virtual beruhen auf Angaben des Auftraggebers
  ([AP13-Protokoll](AP13_team_mapping_editor.md) Kapitel 6e). Die AP10-Prüfung, ihre Beurteilung und die Abnahme
  bleiben unverändert. Ein realer KNX-Bus, Telegramme auf Busebene, mehrere Tunnel oder Teams und weitere PCs sind
  ungeprüft.
- Die EXE werden aus dem Quellcode gebaut und sind nicht Teil des Repositorys; jede Codeänderung erfordert einen
  Neubau.

## 9. Abnahme (29.12.2026)

**Entscheid des Auftraggebers** (Entscheid F-2, bestätigt am 30.12.2026):

> AP10 wurde umgesetzt und geprüft am 29.12.2026 (V-AP10-1 bis -6 erfolgreich, Grenzen gemäss Kapitel 8).
>
> Formell abgenommen durch den Auftraggeber am 29.12.2026 (Entscheid des Auftraggebers, bestätigt am 30.12.2026).

| Punkt | Festlegung |
|---|---|
| Fachliche Fertigstellung | umgesetzt und geprüft am 29.12.2026; V-AP10-1 bis -6 erfolgreich (Kapitel 7) |
| Fachliche und formelle Abnahme | durch den Auftraggeber am 29.12.2026 |
| Dokumentation der Abnahme | Entscheid vom Auftraggeber am 30.12.2026 bestätigt und an diesem Tag hier festgehalten; bis dahin stand im Kopf dieses Protokolls «Abnahme ausstehend» |
| Grenzen | Kapitel 8 gilt unverändert; die Abnahme erweitert den geprüften Umfang nicht (u. a. KNX aus der Bridge-EXE ungeprüft, ohne Code-Signatur, weitere PCs ungeprüft) |

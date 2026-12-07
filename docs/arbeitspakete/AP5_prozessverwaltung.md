# AP5 – Prozessverwaltung der Hallenbad-Simulatoren

| | |
|---|---|
| **Datum** | 21.11.2026 |
| **Status** | **abgeschlossen** (Abschlussfreigabe des Auftraggebers vom 07.12.2026, Kapitel «Abschluss»); umgesetzt und fachlich freigegeben; manuelle Tests M1–M4, M6, M7 durchgeführt (21.11.2026); M5 mit der Oberfläche in AP5.2 (G14, 05.12.2026) bestanden – Nachtrag 06.12.2026, Kapitel «Nachtrag M5» |
| **Grundlage** | [AP5_konzept_prozessverwaltung.md](AP5_konzept_prozessverwaltung.md), Entscheide D1–D6 |
| **Vorgänger** | AP4 (Git `05d7984`) |
| **Ergebnis** | ✅ `src/dozent/prozesse.py`; **30/30 AP5-Tests** (4 Läufe nach Test-Korrekturen); manuelle Tests M1–M4, M6, M7 bestanden (M2 als Nachbildung), M5 in AP5.2 (G14) bestanden (Nachtrag); Regression Simulator 38/38, Grundlagen 127/127 |

## Verbindliche Festlegungen (Freigabe)

> **Nachtrag 05.12.2026 (AP5.2):** D1 und D5 sind durch die Soll-Ziele S3 (Windows Job Object) und S6
> (Logdatei) revidiert; ausserdem gibt es keinen voreingestellten Broker mehr (`SimulatorKonfig.broker` ohne
> Standardwert) und M5 ist mit der Oberfläche umgesetzt. Der folgende Text beschreibt den Stand von AP5 und bleibt
> unverändert; aktueller Stand: [AP5_2_dozenten_verwaltung.md](AP5_2_dozenten_verwaltung.md).

| Punkt | Umsetzung |
|---|---|
| D1 Job Object | **nicht** umgesetzt (Einschränkung dokumentiert und getestet) |
| D2 Neustarts | 3 automatische Versuche **zusätzlich** zum ursprünglichen Start; Wartezeiten 5 / 15 / 30 s + Versatz; Rücksetzung nach 120 s stabilem Lauf |
| Versatz | **0,5 s × (Team − 1)** gemäss Konzept (Team 1: +0 s, Team 10: +4,5 s) – siehe Hinweis unten |
| D3 Stopp | Frist 12 s, danach `terminate()` mit 3 s Nachfrist (danach `kill()` als letzte Absicherung) |
| D4 Umfang | Prozessverwaltung, Python-Schnittstelle, Tests – keine GUI, kein MQTT-Monitor |
| D5 Logging | Python-Logging (`dozent.prozesse`) und Ringpuffer mit 200 Zeilen pro Team; keine Log-Datei |
| D6 Exit-Code 0 | ohne angeforderten Stopp = unerwartetes Ende (Neustartstrategie) |

**Versatz – verbindlich bestätigt (21.11.2026):** `0,5 s × (Teamnummer − 1)`; Team 1 erhält 0 s,
Team 10 erhält 4,5 s. Entspricht der Umsetzung in `Zeiten.wartezeit()` und wurde in M3 mit echten Zeiten
gemessen (Team 10: 9,51 / 19,50 / 34,52 s).

## Dateien

| Datei | Art | Inhalt |
|---|---|---|
| `src/dozent/__init__.py` | neu | Paketkennzeichnung |
| `src/dozent/prozesse.py` | neu | `Zustand`, `SimulatorKonfig`, `Zeiten`, `einordnen()`, `simulator_befehl()`, `TeamProzess`, `SimulatorVerwaltung` |
| `tests/dozent/_pfad.py` | neu | Pfade, `src` im Suchpfad, PID-Prüfung |
| `tests/dozent/_fake_simulator.py` | neu | steuerbares Testprogramm (8 Betriebsarten) |
| `tests/dozent/_sim_fake_mqtt.py` | neu | echter Simulator mit nachgebildetem MQTT und eigener Protokolldatei pro Prozess |
| `tests/dozent/test_prozesse.py` | neu | 26 Tests mit dem Testprogramm |
| `tests/dozent/test_prozesse_simulator.py` | neu | 2 Tests mit dem echten Simulator |
| `tests/dozent/test_herunterfahren.py` | neu | 2 Tests: Verwaltung als eigener Prozess |
| `docs/arbeitspakete/AP5_prozessverwaltung.md` | neu | dieses Protokoll |

Nicht verändert: `original/`, `src/common/`, `src/simulator/`, Bridge, GUI, AP4-Tests. Keine Pakete.

## Architektur und Implementierung

```
SimulatorVerwaltung                          (eine Instanz; Sperre für die Team-Tabelle)
  starten(konfig) · stoppen(team) · neu_starten(team, konfig=None) · alle_stoppen() · herunterfahren()
  status() · ausgabe(team, zeilen) · online_meldung(team, online)        → alle {ok, daten | fehler} (E11)
  └── TeamProzess (höchstens einer pro Team, RLock pro Team)
        Popen  (dauerhaft gehalten; alle Operationen über das Objekt: Pipes, poll, terminate, kill)
        Steuer-Thread  «sim-team<n>-steuerung»: Start → Überwachung → Auswertung → Neustart/Ende
        Lese-Thread    «sim-team<n>-ausgabe»:   Ausgabe → Ringpuffer (200 Zeilen), Zufallsstartwert
```

### Konfiguration und Start

- `SimulatorKonfig` (Team, Broker, Port, Basis, Zufallsstartwert, Intervall, Startwerte) wird **vor**
  dem Start geprüft – mit `common.topics` und `simulator.hallenbad.pruefe_startwerte` / `INTERVALL_BEREICH`
  (unverändert verwendet). Ungültig → `{ok: false}` ohne Prozessstart. Auch als Dict (spätere GUI) möglich.
- `simulator_befehl()` → `[sys.executable, -B, src/simulator/hallenbad.py, <Argumente>]`.
  In der EXE wird bewusst ein Fehler gemeldet (Umsetzung in AP10).
- `Popen(…, stdin=PIPE, stdout=PIPE, stderr=STDOUT, text, utf-8, errors="replace", bufsize=1,
  creationflags=CREATE_NO_WINDOW)` – kein Konsolenfenster pro Simulator, Ctrl+C der Dozenten-Konsole
  trifft die Simulatoren nicht direkt.

### Überwachung

- Massgebend ist ausschliesslich `Popen.poll()`; die PID (`pid_starter`) dient nur zur Anzeige.
- `startet` → `laeuft`, sobald `online_meldung(team, True)` eintrifft oder der Prozess 20 s lebt.
- Läuft ein Prozess 120 s im Zustand `laeuft`, wird der Neustartzähler auf 0 gesetzt.
- Der Lese-Thread verhindert eine volle Pipe (getestet mit sehr viel Ausgabe).

### Einordnung des Prozessendes (`einordnen()`)

| Exit-Code / Ausgabe | Art | Neustart |
|---|---|---|
| 2 + «error:» (Kommandozeile) | Konfiguration | nein → `fehler` |
| 2 + «FEHLER:» | Erstverbindung (E18) | ja |
| 2 sonst | Absturz | ja |
| 0 ohne Stopp | unerwartetes Ende (D6) | ja |
| 1 / anderer Code | Absturz (letzte Ausgabezeile in der Meldung) | ja |
| `Popen` scheitert (OSError) | Startfehler | nein → `fehler` |

Nach dem 3. erfolglosen automatischen Versuch: `fehler`, keine weiteren Versuche.

### Stopp und Herunterfahren

- `stoppen()`: Zustand `stoppt`, im Steuer-Thread `stop\n` + Schliessen von stdin; nach 12 s
  `terminate()`, nach weiteren 3 s `kill()`. Kehrt sofort zurück; Fortschritt im Status.
- `stoppen()` während `neustart_geplant` bricht die Wartezeit ab → `gestoppt`; aus `fehler` → quittiert (`gestoppt`).
- `neu_starten()`: aus `laeuft`/`startet` geordnet stoppen und neu starten; aus `neustart_geplant`
  Wartezeit abbrechen; aus `gestoppt`/`fehler` neu starten; jeweils Zähler auf 0. Während `stoppt` abgelehnt.
- `alle_stoppen()`: allen Teams gleichzeitig den Stopp senden, gemeinsam höchstens
  12 + 2 × 3 + 2 s warten; Ergebnis mit gestoppten, erzwungen beendeten und nicht beendeten Teams.
- `herunterfahren()`: keine neuen Starts mehr, dann `alle_stoppen()`; zusätzlich über `atexit`
  registriert (idempotent).
- Nach dem Ende eines Prozesses werden Lese-Thread und Pipes geschlossen; die Threads enden, sobald
  kein Neustart mehr vorgesehen ist (in jedem Test geprüft).

### Thread-Sicherheit und Fehlerbehandlung

- Eine Sperre für die Team-Tabelle, eine `RLock` pro Team; `status()` liefert Kopien.
- Wartezeiten über ein `Event` pro Team (sofort unterbrechbar durch Stopp oder manuellen Neustart).
- Ausnahmen im Steuer-Thread betreffen nur das eigene Team: Prozess wird beendet, Zustand `fehler`.
- Öffentliche Methoden fangen Fehler ab und liefern verständliche Meldungen (E11).

### Status pro Team (`status()`)

`team, zustand, seit, exit_code, meldung, versuch, max_versuche, naechster_versuch_in_s, online,
erzwungen_beendet, pid_starter, seed, starts, broker, port, basis` – für alle zehn Teams
(nicht gestartete als `gestoppt`).

## Automatisierte Tests

```powershell
& "$env:USERPROFILE\.venvs\transferarbeit-ga\Scripts\python.exe" -B -W error::DeprecationWarning -m unittest discover -s tests\dozent -t tests\dozent -v
```

Zeiten in den Tests verkürzt (Neustart 0,2/0,4/0,6 s + 0,05 s pro Team, stabil nach 30 s – im
Rücksetzungstest 1,5 s –, Stoppfrist 3 s, Nachfrist 2 s). Alle Tests starten echte Prozesse über das
venv-Startprogramm und prüfen am Ende, dass keine Prozesse und keine Überwachungs-Threads übrig sind.

| Konzept | Test | Ergebnis |
|---|---|---|
| A1 | Start/Stopp eines Teams (Zustände, Exit-Code 0, Zufallsstartwert erkannt, Threads beendet) | OK |
| A2 | 10 Teams parallel, `alle_stoppen()` < 5 s (parallel statt nacheinander), alle Exit-Code 0, 10 verschiedene Interpreter | OK |
| A3 | Fehlerisolation: Team 3 stürzt ab, Team 5 hängt – Teams 1, 2, 4, 6 laufen unverändert (1 Start, Zähler 0) | OK |
| A4 | Exit-Code 2: Meldungen «Versuch 1/2/3 von 3» mit 0,25/0,45/0,65 s, Wartezeiten eingehalten, danach `fehler`, 4 Starts, **keine weiteren Starts** | OK |
| A5 | Konfigurationsfehler: kein Neustart, verständliche Meldung | OK |
| A6 | Exit-Code 1 und unerwartete 0: je 4 Starts, `fehler`, Meldung mit letzter Ausgabe | OK |
| A7 | Zähler-Rücksetzung nach stabilem Lauf: wiederholte Abstürze nach 2 s führen nicht zu `fehler` | OK |
| – | Konstanten: 5/15/30 s, Team 10 = 9,5/19,5/34,5 s, 3 Versuche, 120 s, 12 s, 3 s, 200 Zeilen | OK |
| A8 | manueller Neustart aus `fehler`, aus `neustart_geplant` (Wartezeit 30 s abgebrochen), aus `laeuft` (geordnet), mit neuer Konfiguration | OK (4 Tests) |
| A9 | doppelter Start, Start und Neustart während `stoppt` abgelehnt | OK |
| A10 | 9 ungültige Konfigurationen abgelehnt, **kein** Prozess gestartet | OK |
| – | nach `herunterfahren()` kein Start; ungültige Teamnummern | OK (2 Tests) |
| A11 | hängender Prozess: nach Frist `terminate()`, «erzwungen beendet», Interpreter **und** Startprogramm beendet | OK |
| A12 | langsamer Stopp innerhalb der Frist: kein `terminate()` | OK |
| A13 | Stopp während `neustart_geplant`: kein weiterer Start | OK |
| A14 | `herunterfahren()` mit normalen, langsamen und hängendem Prozess: Dauer ≤ Frist + Nachfrist + 1,5 s, nur das hängende Team erzwungen | OK |
| – | Stopp aus `fehler` quittiert | OK |
| A15 | sehr viel Ausgabe: kein Blockieren, Ringpuffer genau 200 Zeilen, Stopp ohne `terminate()` | OK |
| A16 | `Popen.pid` ≠ Interpreter-PID (venv); nach Stopp beide beendet | OK |
| A17 | Status- und Ausgabe-Abfragen aus 8 Threads während Start/Stopp | OK |
| A18 | Online-Meldung bestätigt den Start vor Ablauf der Frist | OK |
| – | Status aller 10 Teams im E11-Format | OK |
| A22 | `CREATE_NO_WINDOW` und Pipes werden verwendet | OK |
| A19 | **echter Simulator**, MQTT nachgebildet: 10 Teams starten, Zufallsstartwerte 1–10 erkannt, Herunterfahren < 10 s, alle Exit-Code 0, jedes Team meldet `offline` vor dem Trennen | OK |
| A20 | **echter Simulator**, Broker `127.0.0.1:1`: Exit-Code 2 erkannt, 3 Neustarts, `fehler` «keine Verbindung zum MQTT-Broker 127.0.0.1:1» | OK |
| – | Verwaltung als eigener Prozess endet normal: **`atexit` beendet alle Simulatoren, auch einen hängenden** | OK |
| – | Verwaltung hart beendet: reagierende Simulatoren enden über Ende von stdin; **hängender bleibt zurück** (D1, erwartet) | OK |
| A21 | Job Object | entfällt (D1) |

**Ergebnis bei der Umsetzung (21.11.2026):**

```
Lauf 1: Ran 30 tests in 81.690s  OK
Lauf 2: Ran 30 tests in 81.793s  OK
```

Während der Umsetzung schlug ein Test zunächst fehl: Im Testaufbau schrieben alle 10 Simulatoren in
eine gemeinsame Protokolldatei, wodurch gleichzeitige Zeilen ineinander gerieten. Die fachlichen
Prüfungen waren bereits erfolgreich; der Test verwendet jetzt eine Datei pro Team (`_sim_fake_mqtt.py`).

### Stabilität der Tests (Abschlusskontrolle nach den manuellen Tests)

In den Abschlussläufen traten einzelne **zeitbedingte** Fehlschläge auf. Ursache war jeweils eine zu knappe
Zeitannahme **im Test** auf diesem eher langsamen Rechner (Start eines Python-Prozesses unter Last ≥ 1 s),
nicht die Prozessverwaltung. Der Code in `src/dozent/prozesse.py` wurde **nicht** geändert.

| Test | Beobachtung | Korrektur (nur Test) |
|---|---|---|
| A19 `test_zehn_teams_fake_mqtt` | Zufallsstartwerte noch nicht gelesen, als die (im Test auf 2 s verkürzte) Bestätigung «laeuft» meldete; danach kein Herunterfahren → Threads übrig | auf die Startzeilen warten; Herunterfahren in `finally` |
| A4 `test_exit2_drei_neustarts_dann_fehler` | 6 statt 4 Starts: Testprozesse lebten unter Last > 1,5 s (verkürzte Frist «stabil») → Zähler zu Recht zurückgesetzt. Mit den echten Zeiten (Fehler nach ≤ 16 s, «stabil» nach 120 s) nicht möglich; M3 zeigte genau 4 Starts | «stabil» in den Tests 30 s; Rücksetzungstest mit eigener Frist 1,5 s |
| `test_harter_abbruch_der_verwaltung` | PID-Datei eines Testprozesses noch nicht geschrieben, als die Verwaltung «bereit» meldete | auf die PID-Dateien warten |
| A9/A12 `test_doppelter_start_und_start_waehrend_stopp` | langsamer Stopp (0,8 s) überschritt unter Last die Test-Stoppfrist 1 s | Test-Stoppfrist 3 s, Nachfrist 2 s; feste Obergrenzen an die Frist gekoppelt |

Fachliche Erwartungen (Anzahl Starts, Wartezeiten, «nicht erzwungen», keine Reste) blieben unverändert.

**Ergebnis nach den Korrekturen:**

```
Lauf 1: Ran 30 tests in 100.618s  OK
Lauf 2: Ran 30 tests in 92.491s   OK
Lauf 3: Ran 30 tests in 94.028s   OK
Lauf 4: Ran 30 tests in 92.409s   OK
```

## Manuelle Tests (durchgeführt am 21.11.2026)

### Testumgebung und Vorgehen

| | |
|---|---|
| Rechner | Microsoft Windows 11 Home 10.0.26200, Intel Pentium Gold 7505 @ 2,00 GHz, 7,8 GB RAM |
| Python / Pakete | 3.14.4 in `%USERPROFILE%\.venvs\transferarbeit-ga`, paho-mqtt 2.2.0 |
| Broker | `test.mosquitto.org:1883` (echt), je Test eigenes Basis-Topic `ap5m-<zufall>`; retained Online-Meldungen danach gelöscht |
| Simulatoren | echter `src/simulator/hallenbad.py` über `SimulatorVerwaltung` mit den **echten** Zeiten (5/15/30 s, 12 s, 3 s, 20 s, 120 s); in M6 zusätzlich das hängende Testprogramm |
| Testskripte | ausschliesslich im Scratchpad (nicht Teil des Projekts) |

Die Tests wurden nicht von Hand am Bildschirm ausgeführt, sondern mit gleichwertigen, protokollierten Mitteln:
«Im Task-Manager beenden» = `taskkill /F` (dasselbe `TerminateProcess`); Ctrl+C = echtes Konsolenereignis
(`GenerateConsoleCtrlEvent`); Ressourcen über `Win32_Process`/`Get-Process`. M2 ist eine **Nachbildung**
(siehe dort). Beendet wurden nur selbst gestartete Testprozesse (Kommandozeile mit `ap5m-…` geprüft).

### Ergebnisse

| Nr. | Szenario | Ergebnis | Messwerte / Beobachtungen |
|---|---|---|---|
| M1 | 10 Simulatoren, Ressourcen, Stopp | **bestanden** | alle 10 `laeuft` nach 2,3 s (online über MQTT bestätigt), je 34 Messwerte in 12 s, `herunterfahren()` in 0,27 s, alle Exit-Code 0, 10/10 `offline`, danach kein Prozess übrig. Speicher siehe unten |
| M2 | Netzunterbruch | **bestanden (Nachbildung)** | Unterbruch 40 s über lokalen TCP-Weiterleiter; Verwaltung: durchgehend `laeuft`, **1 Start**, Versuch 0, `online` true → false → true; Broker meldete `offline` (Last Will) nach dem Abbruch; erste Messwerte 0,6 s nach der Wiederherstellung |
| M3 | ungültiger Broker `broker.ungueltig.invalid` (Teams 1 und 10) | **bestanden** | Exit-Code 2 erkannt («getaddrinfo failed»); je 4 Starts; Pausen Team 1: **5,01 / 15,01 / 30,01 s**, Team 10: **9,51 / 19,50 / 34,52 s**; danach `fehler` mit Meldung «Nach 3 Versuchen keine Verbindung …»; in 45 s danach **kein** weiterer Start |
| M4 | Simulator «im Task-Manager» beenden | **bestanden** | Team 2: Interpreter beendet → Exit-Code 1 erkannt → Neustart nach 5,5 s → `laeuft`; Team 3: Startprogramm beendet → ebenso, Neustart nach 6,0 s; Online-Verlauf online → offline → online; Team 1 unbeeinträchtigt (1 Start, 51 Messwerte während des Tests) |
| M5 | Dozenten-GUI schliessen | **offen** (21.11.2026); **bestanden** in AP5.2, G14 (Nachtrag 06.12.2026) | abhängig von der späteren GUI (pywebview-Ereignis); wird bei der GUI-Integration getestet. Nachtrag: siehe Kapitel «Nachtrag M5» |
| M6 | Verwaltung hart beenden (`taskkill /F`) | **bestanden** (Verhalten gemäss D1) | reagierender Simulator beendet sich **0,5 s** danach selbst (Ende von stdin), `offline` gemeldet; hängender Simulator (Startprogramm + Interpreter) **bleibt zurück** – gemäss **D1 (kein Job Object) akzeptiert**; danach gezielt beendet |
| M7 | Ctrl+C in der Konsole der Verwaltung | **bestanden** | Verwaltung in eigener (unsichtbarer) Konsole; Ende 0,6 s nach Ctrl+C (Exit-Code `0xC000013A` = Windows-Standard für Ctrl+C); über `atexit` alle 3 Simulatoren `gestoppt`, Exit-Code 0, nicht erzwungen, Grund «stop über stdin»; keine Überwachungs-Threads und keine Prozesse übrig; Simulatoren vom Ctrl+C nicht direkt getroffen (`CREATE_NO_WINDOW`) |

### M1 – Ressourcen (10 Simulatoren, echter Broker, Intervall 5 s)

| Prozessart | Anzahl | je Prozess | Summe |
|---|---|---|---|
| Interpreter `python.exe` | 10 | 32,9–33,6 MB | 333 MB |
| venv-Startprogramm `python.exe` | 10 | 4,1 MB | 41 MB |
| Konsolen-Host `conhost.exe` | 10 | 7,1–7,2 MB | 72 MB |
| **gesamt** | 30 | | **446 MB** |

CPU aller 30 Prozesse: 0,28 s in 30 s ≈ **0,9 % eines Kerns**.

**Abweichung zur Erwartung (≈ 350 MB):** +96 MB, davon 72 MB für einen unsichtbaren Konsolen-Host je
Simulator (entsteht durch `CREATE_NO_WINDOW`; in AP4 ohne dieses Flag gemessen) und ca. 2 MB mehr je
Interpreter durch den echten Netzverkehr. Bei 7,8 GB RAM unkritisch.

### M2 – Nachbildung des Netzunterbruchs

Eine echte Trennung des Netzwerkadapters wurde **nicht** durchgeführt (würde die Arbeitssitzung
unterbrechen und Administratorrechte erfordern). Stattdessen lief die Verbindung des Simulators über
einen lokalen TCP-Weiterleiter (`127.0.0.1:18830` → `test.mosquitto.org:1883`), der für den Unterbruch
alle Verbindungen schloss und 40 s keine neuen annahm. Das bildet den Verbindungsverlust auf MQTT-Ebene
nach, nicht aber z. B. DNS-Ausfall oder Adapterwechsel. **Ein Test mit echter Netztrennung steht aus.**

Status-Verlauf (s ab Start): 0,0 startet · 1,5 laeuft (online) · 13,8 laeuft (offline, Unterbruch) ·
54,5 laeuft (online) – durchgehend 1 Start.

### Abweichungen und Probleme

| Nr. | Beobachtung | Bewertung |
|---|---|---|
| B1 | Konsolen-Host je Simulator (+72 MB) durch `CREATE_NO_WINDOW` | erwartbar, unkritisch; dokumentiert |
| B2 | **Nachgesendete Messwerte nach einem Unterbruch (M2):** Paho puffert QoS-1-Nachrichten, die während des Unterbruchs nicht gesendet werden konnten (`rc=4`, «nicht verbunden»), und sendet sie nach der Wiederverbindung nach (153 Nachrichten in den ersten Sekunden). Zusätzlich je eine Warnung pro fehlgeschlagener Veröffentlichung in der Ausgabe. | betrifft `src/common/mqtt_hilfe.py` bzw. den Simulator, nicht AP5; nicht verändert. Für die spätere Anzeige relevant (veraltete Werte kurz nach einem Unterbruch) – **Entscheid für ein späteres Arbeitspaket** |
| B3 | In der Meldung «Letzte Ausgabe: …» erscheint die letzte **Zeile des Ringpuffers**, die auch eine Notiz der Verwaltung sein kann (M4: «[Verwaltung] Simulator läuft.») statt der letzten Simulator-Zeile | kosmetisch; nicht verändert (keine Freigabe für Codeänderungen); Korrekturvorschlag: Notizen der Verwaltung bei der Auswahl überspringen |
| B4 | M7 erster Versuch: Ctrl+C kam nicht an, weil die Werkzeugumgebung das Ignorieren von Ctrl+C an Kindprozesse vererbt. Mit dem Normalzustand einer Benutzerkonsole (`SetConsoleCtrlHandler(NULL, FALSE)` im Testskript) bestanden. Die Verwaltung des ersten Versuchs wurde gezielt beendet; ihre Simulatoren beendeten sich selbst (wie M6). | Testumgebung, kein Projektfehler |
| B5 | M6 erster Lauf: das Testskript brach wegen der Konsolenkodierung vor dem Aufräumen ab; die hängenden Testprozesse wurden nach Prüfung der Kommandozeile gezielt beendet; Wiederholung mit UTF-8-Ausgabe bestanden | Testskript, kein Projektfehler |

### Aufräum- und Prozesskontrolle

Nach jedem Test: Prüfung aller `python.exe` mit `ap5m-` in der Kommandozeile → jeweils **0**;
Startprogramme, Interpreter und Konsolen-Hosts der Tests nicht mehr aktiv; retained Online-Meldungen
auf dem Broker gelöscht.

## Bekannte Risiken und Einschränkungen

| Nr. | Punkt |
|---|---|
| 1 | **Kein Job Object (D1):** Wird die Dozenten-Anwendung hart beendet (Absturz, Task-Manager) **und** hängt gleichzeitig ein Simulator, bleibt dieser zurück (getestet). Reagierende Simulatoren beenden sich selbst. |
| 2 | `atexit` läuft bei hartem Beenden nicht; dann gilt nur das Ende von stdin. |
| 3 | Die Erkennung «Konfiguration» vs. «Erstverbindung» bei Exit-Code 2 stützt sich auf die Ausgabe des Simulators («error:» bzw. «FEHLER:»). Ändert sich diese Ausgabe, müssen `einordnen()` und die Tests angepasst werden. Konfigurationsfehler werden zudem vorab geprüft. |
| 4 | Ohne MQTT-Monitor bleibt ein Team bis zu 20 s im Zustand `startet`. |
| 5 | EXE-Betrieb (Start ohne Python-Skript) ist nicht umgesetzt; `simulator_befehl()` meldet das (AP10). |
| 6 | Die Tests sind zeitabhängig (verkürzte Fristen); auf einem stark ausgelasteten Rechner sind Zeitüberschreitungen denkbar. Die Wartefristen in den Tests sind deshalb grosszügig bemessen. |
| 7 | Bei festem Zufallsstartwert beginnt ein Neustart mit derselben Zufallsfolge (gewollt: reproduzierbar). |
| 8 | ~~Versatz-Formel~~ – bestätigt (siehe oben). |
| 9 | Nachgesendete veraltete Messwerte nach einem Verbindungsunterbruch (B2). |
| 10 | M2 nur als Nachbildung geprüft; echte Netztrennung steht aus. M5 (GUI) ist seit AP5.2 (G14) erledigt (Nachtrag 06.12.2026). |
| 11 | Zeitabhängige Tests: auf langsamen Rechnern unter Last empfindlich; Testfristen wurden mit Reserve versehen (siehe «Stabilität der Tests»). |

## Regressions- und Integritätsprüfungen

| Prüfung | Ergebnis |
|---|---|
| AP5-Tests | 30/30 in 4 aufeinanderfolgenden Läufen nach den Test-Korrekturen (vorher 2 Läufe 30/30 bei der Umsetzung) |
| Regression Simulator (`tests/simulator`) | 38/38 (echter Broker 2/2 ausgeführt) |
| Regression Grundlagen (`tests/grundlagen`) | 127/127 |
| `pip check` | keine Konflikte; Paketliste unverändert (20) |
| SHA-256 der vier Originaldateien | unverändert |
| Übrige Simulator-/Testprozesse | 0 |
| Reste im Projekt / im temporären Ordner | keine |
| Veränderte bestehende Dateien | keine |
| Commits, Pushes | keine |

## Nachtrag M5 und Abschluss (06.12.2026)

Der am 21.11.2026 offene manuelle Test M5 «Dozenten-GUI schliessen» wurde mit der Oberfläche in AP5.2
durchgeführt und ist dort als **G14** dokumentiert ([AP5_2_dozenten_verwaltung.md](AP5_2_dozenten_verwaltung.md),
Kapitel 6a). Dieser Nachtrag ergänzt nur den Verweis; der Text oben bleibt als Stand vom 21.11.2026 erhalten.

| | |
|---|---|
| **Nachweis** | AP5.2, Kapitel 6a, G14 (05.12.2026): Teams 1 und 2 laufend, Fenster der Dozenten-Anwendung geschlossen |
| **Soll** | alle Simulatoren geordnet beendet, Anwendung mit Exit-Code 0 |
| **Ist** | Log «Fenster geschlossen»; beide Simulatoren in 0,11 s gestoppt (Exit-Code 0), «erzwungen [], nicht beendet []»; Anwendung Exit-Code 0; alle Prozess-IDs beendet |
| **Ergebnis** | **bestanden** (in AP5.2 «bestanden mit Befund B5») |
| **Befund B5** | betraf nur den Logtext (auch vorher gestoppte Teams wurden genannt); in AP5.2 behoben (Kapitel 6b, Test `test_herunterfahren_nennt_nur_aktive_teams`). Das geordnete Stoppen selbst war nicht betroffen. |
| **Testumgebung** | echte Dozenten-Anwendung im pywebview-Fenster, lokaler Mosquitto auf `127.0.0.1:1883`, echte Simulatoren (AP5.2, Kapitel 6a) |

Ergänzend gilt seit AP5.2 S3 (Windows Job Object): Bei hartem Abbruch der Anwendung beendet Windows alle
Simulatoren (AP5.2, Z2: höchstens 0,0177 s). Die Einschränkung zu M6 (hängender Simulator bleibt zurück) ist damit
überholt; M6 wurde hier nicht wiederholt.

**Stand AP5:** alle manuellen Tests M1–M7 durchgeführt (M2 als Nachbildung, M5 über AP5.2 G14). Offen ist nur
noch die **Abschlussfreigabe durch den Auftraggeber**. Bekannte Einschränkung bleibt Punkt 10 (echte Netztrennung
für M2 nicht geprüft).

## Abschluss (07.12.2026)

Der Auftraggeber hat AP5 einschliesslich M5 am 07.12.2026 als abgeschlossen und abgenommen bestätigt (Auftrag
«Statusbereinigung nach AP8»). Die Aussage «Offen ist nur noch die Abschlussfreigabe» im Nachtrag vom 06.12.2026
ist damit erledigt. Bekannte Einschränkung bleibt Punkt 10 (echte Netztrennung für M2 nicht geprüft).

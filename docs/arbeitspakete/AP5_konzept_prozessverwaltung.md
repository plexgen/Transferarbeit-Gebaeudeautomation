# AP5 – Konzept: Prozessverwaltung der Hallenbad-Simulatoren

| | |
|---|---|
| **Datum** | 21.11.2026 |
| **Status** | Konzept freigegeben; umgesetzt in AP5 (siehe [AP5_prozessverwaltung.md](AP5_prozessverwaltung.md)); endgültige Entscheide in Kapitel 18 |
| **Vorgänger** | AP4 – Hallenbad-Simulator (abgeschlossen, Git `05d7984`) |
| **Grundlagen** | E9, E11, E12, E17–E19; Gesamtarchitektur 5.1–5.3; AP1.4 (P1–P5c); AP4 (Befunde 1–3, P4, P8) |

## 1. Ziel und Abgrenzung

**Ziel:** Auf dem Dozenten-PC bis zu zehn Hallenbad-Simulatoren (je ein Prozess, E9) unabhängig
voneinander starten, überwachen, begrenzt automatisch neu starten, manuell neu starten und
zuverlässig stoppen – ohne zurückbleibende Prozesse.

**Im Umfang (Vorschlag):**
- Modul `src/dozent/prozesse.py` (Prozessverwaltung) mit einer Python-Schnittstelle im Format E11,
  die die spätere Dozenten-GUI direkt verwenden kann.
- Automatisierte Tests unter `tests/dozent/` und manuelle Testszenarien.

**Nicht im Umfang (Vorschlag, Entscheid D4):** Oberfläche (HTML/JS), MQTT-Überwachung der Messwerte,
Teamverwaltung in der Datenbank, EXE. Die Schnittstellen dafür werden so vorbereitet, dass die GUI
und der MQTT-Monitor sie ohne Änderung nutzen können.

**Unverändert:** `original/`, `src/simulator/`, `src/common/`, Bridge.

## 2. Architektur und Verantwortlichkeiten

```
Dozenten-GUI (später)  ──Abfrage 1 s (E6)──►  API-Schicht (später, E11)
                                                  │
                                                  ▼
                                  SimulatorVerwaltung  (eine Instanz, thread-sicher)
                                  ├── TeamProzess team1 ── Popen + Überwacher-Thread ──► hallenbad.py 1
                                  ├── TeamProzess team2 ── Popen + Überwacher-Thread ──► hallenbad.py 2
                                  │   …                                                  …
                                  └── TeamProzess team10
                                  (optional: Windows-Job für alle Simulatoren, Entscheid D1)
MQTT-Monitor (später) ──online/offline je Team──► SimulatorVerwaltung.online_meldung()
```

| Baustein | Verantwortung |
|---|---|
| `SimulatorKonfig` | Startparameter eines Teams (Team, Broker, Port, Basis, Zufallsstartwert, Intervall, Startwerte); wird **vor** dem Start geprüft (mit den vorhandenen Prüffunktionen aus `common.topics` und `simulator.hallenbad`, ohne diese zu ändern) |
| `TeamProzess` | genau ein Team: hält das `Popen`-Objekt **dauerhaft**, liest die Ausgabe, erkennt das Prozessende, führt die Neustartlogik aus, liefert den Status |
| `SimulatorVerwaltung` | höchstens ein `TeamProzess` pro Team (1–10); öffentliche Methoden für Start, Stopp, Neustart, Status, alle stoppen; eine Sperre schützt die Tabelle der Teams |
| Befehlsaufbau | erzeugt die Kommandozeile: in der venv `[sys.executable, -B, src/simulator/hallenbad.py, <team>, …]`; später in der EXE `[sys.executable, --modus, simulator, …]` (P3, AP1.4) |
| Windows-Job (optional) | stellt sicher, dass Simulatoren auch nach einem Absturz der Dozenten-Anwendung beendet werden (Kapitel 9) |

**Fehlerisolation:** Jeder `TeamProzess` hat eigene Pipes, einen eigenen Überwacher-Thread, einen
eigenen Zähler und einen eigenen Zustand. Ausnahmen in einem Überwacher werden abgefangen und nur
dem betroffenen Team als Fehler zugeordnet. Kein Team wartet auf ein anderes, ausser beim
gemeinsamen Herunterfahren, das parallel erfolgt.

## 3. Status- und Datenmodell pro Team

```
TeamStatus
  team             1–10
  zustand          gestoppt | startet | laeuft | stoppt | neustart_geplant | fehler
  seit             Zeitpunkt des letzten Zustandswechsels (ISO, UTC)
  konfig           SimulatorKonfig (ohne Zugangsdaten, E12)
  seed             tatsächlich verwendeter Zufallsstartwert
  exit_code        letzter Exit-Code oder leer
  meldung          verständlicher Text für die GUI (letzter Fehler oder Hinweis)
  versuch          Nummer des automatischen Neustartversuchs (0–3)
  naechster_versuch_um   Zeitpunkt des nächsten automatischen Versuchs oder leer
  online           letzte Online-Meldung über MQTT (ja/nein/unbekannt; vom späteren Monitor)
  erzwungen_beendet      true, wenn beim Stopp terminiert werden musste
  pid_starter      Popen.pid (nur zur Anzeige, nicht zur Steuerung)
  ausgabe          letzte 200 Zeilen der Simulator-Ausgabe (Ringpuffer, mit Zeitstempel)
```

`status()` liefert eine Kopie aller Teams als Liste von Dicts (für die Abfrage im Sekundentakt, E6).

## 4. Prozesszustände und Übergänge

```
             starten                      bestätigt (online oder 20 s am Leben)
 gestoppt ───────────► startet ──────────────────────────────► laeuft
    ▲   ▲                │  │                                    │  │
    │   │   stoppen      │  │ beendet (rc ≠ 0 / unerwartet)      │  │ beendet (unerwartet)
    │   └──── stoppt ◄───┘  ▼                                    │  ▼
    │           ▲      neustart_geplant ◄──────────────────────────┘
    │           │         │      │ Wartezeit abgelaufen → startet
    │   stoppen │         │      └ Versuche erschöpft / nicht wiederholbar
    │           │         ▼
    └─(Ende)────┴──── fehler ── manuell starten/neu starten ──► startet
```

| Von | Ereignis | Nach | Bemerkung |
|---|---|---|---|
| gestoppt, fehler | `starten` / `neu_starten` | startet | Zähler auf 0 |
| startet | Online-Meldung oder Prozess lebt 20 s | laeuft | 20 s = Verbindungs-Timeout 15 s (`common.mqtt_hilfe`) + Startzeit |
| startet, laeuft | Prozess endet, nicht angefordert | neustart_geplant oder fehler | Neustartregeln Kapitel 6 |
| laeuft | 120 s stabil | laeuft | Zähler auf 0 |
| startet, laeuft, neustart_geplant | `stoppen` | stoppt → gestoppt | bei neustart_geplant: Wartezeit abbrechen, direkt gestoppt |
| stoppt | Prozess endet innerhalb der Frist | gestoppt | Exit-Code 0 erwartet |
| stoppt | Frist abgelaufen | gestoppt (erzwungen) | `terminate()`, Hinweis «erzwungen beendet» |
| laeuft | `neu_starten` | stoppt → startet | geordnet stoppen, dann neu starten |
| neustart_geplant | `neu_starten` | startet | Wartezeit abbrechen, sofort starten, Zähler auf 0 |
| startet, laeuft, stoppt | `starten` | – | abgelehnt: «Simulator für Team n läuft bereits» |

## 5. Start-, Überwachungs- und Stopplogik

### 5.1 Start

1. Konfiguration prüfen (Team 1–10, Basis, Port, Intervall, Startwerte nach E19). Ungültig → Fehler
   ohne Prozessstart.
2. `subprocess.Popen(befehl, stdin=PIPE, stdout=PIPE, stderr=STDOUT, text=True, encoding="utf-8",
   errors="replace", bufsize=1, creationflags=CREATE_NO_WINDOW)`.
   - `CREATE_NO_WINDOW`: keine Konsolenfenster pro Simulator, wenn die Dozenten-Anwendung ohne Konsole
     läuft; zudem erreicht ein Ctrl+C in der Konsole der Dozenten-Anwendung die Simulatoren nicht.
3. Das `Popen`-Objekt wird im `TeamProzess` **bis zum Ende gehalten** (AP4, Befund 2).
4. Überwacher-Thread starten.

### 5.2 Überwachung

- Der Überwacher-Thread liest die Ausgabe zeilenweise in den Ringpuffer. Das Lesen ist **nötig**,
  damit die Pipe nicht vollläuft und der Simulator blockiert.
- Ende der Ausgabe (EOF) → `Popen.wait()` → Exit-Code auswerten.
- Massgebend für «Prozess läuft» ist ausschliesslich das **Popen-Handle** (`poll()`/`wait()`), nicht die PID.
- Die Online-Meldung über MQTT (vom späteren Monitor) ist ein **zusätzliches** Signal: Sie bestätigt
  den Start früher und zeigt «läuft, aber offline» an (z. B. Broker getrennt; der Simulator
  verbindet sich dann selbst neu – kein Neustart durch die Verwaltung).

### 5.3 Stopp eines Teams

1. Zustand `stoppt`; `stop\n` auf stdin schreiben und stdin schliessen (EOF als zweites Signal).
   Ist die Pipe schon geschlossen (`BrokenPipeError`/`OSError`), ist der Prozess bereits beendet.
2. Warten bis **12 s** (Stoppfrist). Begründung: Normalfall 0,03–0,2 s (AP1.4, AP4). Ungünstigster
   Fall: Broker nicht erreichbar → `common.mqtt_hilfe.trennen()` wartet bis 5 s auf die
   `offline`-Bestätigung und bis 5 s auf die Trennung = 10 s, dazu Reserve.
3. Frist abgelaufen → `terminate()` (unter Windows `TerminateProcess`), bis 3 s warten.
   Das beendet auch den eigentlichen Interpreter hinter dem venv-Startprogramm (geprüft, Kapitel 8).
   Der Broker meldet dann über den Last Will `offline` (E17).
4. Zustand `gestoppt`, ggf. Hinweis «erzwungen beendet».

Der Stopp läuft im Hintergrund: `stoppen()` kehrt sofort zurück; der Fortschritt ist im Status sichtbar.

### 5.4 Herunterfahren der Dozenten-Anwendung

- `alle_stoppen()` sendet allen laufenden Simulatoren **gleichzeitig** `stop` und wartet
  **gemeinsam** höchstens 12 s, danach `terminate()` für die übrigen und bis 3 s Nachfrist.
  Gesamtdauer höchstens ca. 15 s, im Normalfall unter 1 s (AP4: 10 Prozesse in 0,19 s).
- Geplante Neustarts werden vorher abgebrochen; während des Herunterfahrens wird nichts neu gestartet.
- Aufruf beim Schliessen des Fensters (pywebview-Ereignis) und zusätzlich über `atexit`.
- Kontrolle danach: alle `Popen`-Objekte haben einen Exit-Code.

## 6. Exit-Codes und begrenzte Neustartstrategie

### 6.1 Einordnung des Prozessendes

| Situation | Erkennung | Folge |
|---|---|---|
| Ende nach `stoppen` | Zustand `stoppt` | `gestoppt` (Exit-Code 0 erwartet; sonst Hinweis) |
| Exit-Code 2, Ausgabe enthält «FEHLER:» (Broker nicht erreichbar) | Simulator: Erstverbindung fehlgeschlagen (E18) | **automatischer Neustart** gemäss 6.2 |
| Exit-Code 2, Ausgabe enthält «error:» (Kommandozeile) | ungültige Konfiguration | **kein** Neustart → `fehler` («Konfiguration prüfen») |
| Exit-Code 1 oder anderer Code ≠ 0 | Absturz (z. B. Ausnahme) | automatischer Neustart gemäss 6.2 |
| Exit-Code 0 ohne Stoppbefehl | unerwartetes Ende | automatischer Neustart gemäss 6.2 (Entscheid D6) |
| Start nicht möglich (`OSError`, z. B. Interpreter fehlt) | Ausnahme bei `Popen` | **kein** Neustart → `fehler` |

Die Vorabprüfung der Konfiguration (5.1) macht Konfigurationsfehler zur Laufzeit praktisch unmöglich;
die Unterscheidung über die Ausgabe ist eine zusätzliche Absicherung.

### 6.2 Neustartstrategie (Vorschlag, Entscheid D2)

| Parameter | Wert | Begründung |
|---|---|---|
| automatische Versuche pro Störung | **3** | deckt kurze Netz- oder Broker-Unterbrüche ab; bei dauerhaftem Fehler (falscher Host, kein Netz) nach rund 2 Minuten klare Fehlermeldung statt Endlosschleife |
| Wartezeit vor Versuch 1 / 2 / 3 | **5 s / 15 s / 30 s** | ansteigend, damit sich ein kurzer Unterbruch erholen kann und der öffentliche Broker nicht belastet wird |
| Versatz pro Team | **+0,5 s × (Team − 1)** | Fällt der Broker für alle aus, starten die zehn Simulatoren nicht im selben Augenblick neu |
| Zähler zurücksetzen | nach **120 s** stabilem Lauf | eine spätere, neue Störung erhält wieder 3 Versuche; verhindert schleichendes Dauer-Neustarten |
| nach dem 3. erfolglosen Versuch | Zustand `fehler`, kein weiterer automatischer Versuch | Anforderung «keine Endlosschleife» |

Zeitbedarf bis zur Fehlermeldung bei dauerhaftem Brokerfehler: höchstens 5 + 15 + 30 s Wartezeit plus
4 × bis 15 s Verbindungsversuch ≈ 110 s; bei sofort abgelehnter Verbindung ≈ 50 s.
Belastung des Brokers: höchstens 4 Verbindungsversuche pro Team, 40 für zehn Teams in rund 2 Minuten.

Die Werte sind Konstanten in `prozesse.py` und für Tests übergebbar (z. B. 0,1 s statt 5 s).

### 6.3 Manueller Neustart

- Möglich in `gestoppt`, `fehler`, `neustart_geplant` (Wartezeit wird abgebrochen) und `laeuft`
  (geordneter Stopp, danach Start).
- Setzt den Versuchszähler auf 0. Abgelehnt während `stoppt` («wird gerade gestoppt»).

## 7. Meldungen und Logging

| Situation | Meldung im Status (Beispiel) |
|---|---|
| Erstverbindung fehlgeschlagen, Neustart geplant | «Team 3: Keine Verbindung zum MQTT-Broker test.mosquitto.org:1883. Neuer Versuch in 15 s (Versuch 2 von 3).» |
| Versuche erschöpft | «Team 3: Nach 3 Versuchen keine Verbindung zum MQTT-Broker. Broker-Einstellungen prüfen und manuell neu starten.» |
| Konfigurationsfehler | «Team 3: Ungültige Simulator-Konfiguration: Teamnummer muss zwischen 1 und 10 liegen.» |
| Absturz | «Team 3: Simulator unerwartet beendet (Exit-Code 1). Letzte Ausgabe: …» |
| unerwartetes Ende mit 0 | «Team 3: Simulator hat sich ohne Stoppbefehl beendet. Neuer Versuch in 5 s (Versuch 1 von 3).» |
| Stopp erzwungen | «Team 3: Simulator reagierte nicht innerhalb von 12 s auf den Stoppbefehl und wurde beendet.» |
| doppelter Start | «Simulator für Team 3 läuft bereits.» |

- Pro Team ein Ringpuffer mit den letzten 200 Zeilen (Simulator-Ausgabe und Ereignisse der Verwaltung).
- Python-`logging` (Logger `dozent.prozesse`) für alle Zustandswechsel.
- Log-Datei unter `%LOCALAPPDATA%\Transferarbeit-GA\logs\` ist ein Kann-Ziel (Entscheid D5).
- Alle öffentlichen Methoden liefern `{ok, daten | fehler}` (E11).

## 8. Umgang mit `Popen.pid` und dem tatsächlichen Kindprozess

**Befund (AP4) und Prüfung für dieses Konzept (Wegwerf-Versuch, 21.11.2026):**

| Prüfung | Ergebnis |
|---|---|
| `Popen.pid` bei Start über `Scripts\python.exe` | PID des venv-**Startprogramms**, Interpreter hat eine andere PID |
| `terminate()` auf das Startprogramm | Startprogramm **und** Interpreter beendet |
| stdin geschlossen, Kind reagiert nicht | Startprogramm und Interpreter laufen weiter, bis `kill()` |
| `kill()` auf das Startprogramm | Interpreter beendet |
| stdin/stdout über das Startprogramm | funktioniert (in AP4 nachgewiesen: Stopp, Ende von stdin, Exit-Codes 0/2 kommen an) |

**Folgerung:**
- Steuerung und Überwachung laufen nur über das `Popen`-Objekt (Pipes, `poll()`, `wait()`,
  `terminate()`), nie über eine PID-Suche.
- Die PID wird nur zur Anzeige gespeichert.
- In der EXE (AP10) entfällt das Startprogramm; die Logik bleibt gleich.

## 9. Sind Windows Job Objects nötig?

| Fall | Ohne Job Object | Mit Job Object |
|---|---|---|
| Normales Schliessen der Dozenten-Anwendung | `alle_stoppen()` → keine Reste | gleich |
| Absturz der Dozenten-Anwendung, Simulator reagiert | Ende von stdin → Simulator beendet sich (AP1.4 P5b, AP4) | gleich |
| Absturz der Dozenten-Anwendung, **Simulator hängt** | **Simulator bleibt zurück** (AP1.4 P5c) | Betriebssystem beendet ihn |
| Beenden über den Task-Manager | wie Absturz | wie Absturz |

**Variante A – ohne Job Object:** einfachste Lösung; erfüllt «beim Herunterfahren keine Reste».
Restrisiko nur beim Zusammentreffen von Absturz **und** hängendem Simulator.

**Variante B – zusätzlich ein Job Object nur für die Simulatoren (Empfehlung):**
- Mit `ctypes` und `kernel32` (keine Installation): einmal `CreateJobObjectW` mit
  `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`; jeder Simulator wird direkt nach dem Start mit
  `AssignProcessToJobObject` zugeordnet. Endet die Dozenten-Anwendung – auch durch Absturz –, schliesst
  Windows das Job-Handle und beendet alle zugeordneten Prozesse.
- Umfang ca. 40 Zeilen in einer eigenen Datei; Fehler bei der Zuordnung werden protokolliert, die
  Prozessverwaltung arbeitet dann wie Variante A weiter.
- Mögliche Lücke: Das venv-Startprogramm kann den Interpreter starten, bevor es dem Job zugeordnet ist.
  Der Interpreter wird dann trotzdem beendet, weil er mit dem Startprogramm verknüpft ist (Kapitel 8).
  In der EXE gibt es kein Startprogramm. **Muss in AP5 getestet werden.**
- Nur die Simulatoren gehören zum Job, nicht die Dozenten-Anwendung selbst; andere von ihr gestartete
  Programme (z. B. ein Browser) sind nicht betroffen.

**Empfehlung:** Variante A als Grundlage (Muss) und Variante B als kleine, zusätzliche Absicherung.
Entscheid D1.

## 10. Ressourcen

Aus AP4 (P8): je Simulator ca. 31 MB Interpreter + 4 MB Startprogramm, für 10 Teams rund **350 MB**;
CPU ≈ 2 % eines Kerns. Die Verwaltung braucht zusätzlich 10 Überwacher-Threads (schlafend auf der
Pipe) und 10 Ringpuffer à 200 Zeilen – vernachlässigbar. Keine Einschränkung nötig.

## 11. Integration in die spätere Dozenten-GUI

| Methode (Python-API, E11) | Zweck |
|---|---|
| `simulator_starten(team, konfig)` | Start eines Teams |
| `simulator_stoppen(team)` | geordneter Stopp (kehrt sofort zurück) |
| `simulator_neu_starten(team)` | manueller Neustart |
| `alle_simulatoren_stoppen()` | z. B. Schaltfläche «alle stoppen» |
| `simulator_status()` | Liste der 10 Teams für die Abfrage im Sekundentakt (E6) |
| `simulator_ausgabe(team, zeilen=50)` | letzte Ausgabezeilen für eine Detailansicht |
| `online_meldung(team, online)` | Eingang vom späteren MQTT-Monitor |

Die Konfiguration pro Team (Startwerte, Zufallsstartwert) kommt später aus der Tabelle `teams`
(`sim_startwert`, `sim_startwerte`, T7); in AP5 wird sie als `SimulatorKonfig` übergeben.
Die GUI aktiviert Schaltflächen anhand von `zustand` (z. B. «Stoppen» nur in startet/laeuft/neustart_geplant).

## 12. Dateien

| Datei | Art | Inhalt |
|---|---|---|
| `src/dozent/__init__.py` | neu | Paketkennzeichnung |
| `src/dozent/prozesse.py` | neu | `SimulatorKonfig`, `Zustand`, `TeamStatus`, `TeamProzess`, `SimulatorVerwaltung`, Befehlsaufbau |
| `src/dozent/windows_job.py` | neu, nur bei D1 = B | Job Object über `ctypes` |
| `tests/dozent/_pfad.py` | neu | Pfade |
| `tests/dozent/_fake_simulator.py` | neu | steuerbares Testprogramm (Betriebsarten siehe 13.1) |
| `tests/dozent/test_prozesse.py` | neu | Zustände, Neustartstrategie, Stopp, Fehlerisolation (mit Testprogramm) |
| `tests/dozent/test_prozesse_simulator.py` | neu | mit dem echten `hallenbad.py` (MQTT nachgebildet bzw. nicht erreichbarer Broker) |
| `tests/dozent/test_windows_job.py` | neu, nur bei D1 = B | Absturz der Verwaltung → keine Reste |
| `docs/arbeitspakete/AP5_prozessverwaltung.md` | neu | Protokoll nach der Umsetzung |

Keine Änderungen an `src/simulator/`, `src/common/`, Bridge, `original/`. Keine neuen Pakete.

## 13. Testplan

### 13.1 Testprogramm `_fake_simulator.py`

Verhält sich nach aussen wie der Simulator (liest stdin, schreibt Ausgabe, Exit-Codes) und schreibt seine
echte PID in eine Datei. Betriebsarten: `normal` (endet bei `stop`/EOF mit 0), `exit2` (meldet
«FEHLER: Broker … nicht erreichbar», Exit-Code 2), `konfigfehler` (meldet «error: …», Exit-Code 2),
`absturz` (Exit-Code 1 nach n s), `ende0` (Exit-Code 0 nach n s ohne Stopp), `haengt` (ignoriert
`stop` und EOF), `langsam` (braucht n s zum Stoppen), `viel_ausgabe` (schreibt schnell sehr viele Zeilen).

### 13.2 Automatisierte Tests

| Nr. | Test | Erwartung |
|---|---|---|
| A1 | Start/Stopp eines Teams | startet → laeuft → stoppt → gestoppt, Exit-Code 0 |
| A2 | 10 Teams parallel starten und stoppen | alle laufen; `alle_stoppen()` < 2 s; alle Exit-Code 0 |
| A3 | Fehlerisolation | Team 3 stürzt ab bzw. hängt; Teams 1, 2, 4–10 laufen unverändert weiter |
| A4 | Exit-Code 2 (Broker) | Neustartversuche mit Wartezeiten 1/2/3 (verkürzt), danach `fehler` mit Meldung; keine weiteren Versuche |
| A5 | Exit-Code 2 (Konfiguration) | kein Neustart, sofort `fehler` |
| A6 | Exit-Code 1 / unerwartete 0 | Neustartstrategie wie A4 |
| A7 | Zähler-Rücksetzung | nach stabiler Laufzeit (verkürzt) wieder 3 Versuche |
| A8 | manueller Neustart | aus `fehler`, aus `neustart_geplant` (Wartezeit abgebrochen), aus `laeuft` (geordnet) |
| A9 | doppelter Start, Start während `stoppt` | abgelehnt mit Meldung |
| A10 | ungültige Konfiguration | abgelehnt ohne Prozessstart |
| A11 | Stopp bei hängendem Prozess | nach Stoppfrist (verkürzt) `terminate()`, «erzwungen beendet», echte PID aus dem Testprogramm danach nicht mehr aktiv |
| A12 | langsamer Stopp innerhalb der Frist | kein `terminate()` |
| A13 | Stopp während `neustart_geplant` | kein Neustart mehr, `gestoppt` |
| A14 | `alle_stoppen()` mit hängenden und normalen Prozessen | Gesamtdauer ≤ Frist + Nachfrist; keine Prozesse übrig (echte PIDs geprüft) |
| A15 | viel Ausgabe | Simulator blockiert nicht; Ringpuffer auf 200 Zeilen begrenzt |
| A16 | Startprogramm vs. Interpreter | `Popen.pid` ≠ echte PID; nach Stopp/`terminate()` beide beendet |
| A17 | Status-Abfrage aus mehreren Threads | konsistente Kopien, keine Ausnahmen |
| A18 | Online-Meldung | `startet` → `laeuft` vor Ablauf der 20 s |
| A19 | echter Simulator, MQTT nachgebildet | Start/Stopp für 10 Teams, Exit-Code 0, `offline` gemeldet |
| A20 | echter Simulator, nicht erreichbarer Broker (`127.0.0.1`, freier Port) | Exit-Code 2 wird erkannt, Neustartversuche, danach `fehler` |
| A21 | nur bei D1 = B: Verwaltung hart beendet, Simulator hängt | Simulator-Prozesse werden vom Betriebssystem beendet |
| A22 | Fenster ohne Konsole (`CREATE_NO_WINDOW`) | Pipes funktionieren, kein Konsolenfenster |

Alle Tests ohne Netzwerk; optional ein Test gegen den echten Broker (übersprungen, wenn nicht erreichbar).
Zeiten in den Tests verkürzt (Neustart 0,1–0,3 s, Stoppfrist 1 s).

### 13.3 Manuelle Testszenarien

| Nr. | Szenario | Erwartung |
|---|---|---|
| M1 | 10 Teams starten, im Task-Manager prüfen | 10 Simulatoren (+ Startprogramme), ca. 350 MB |
| M2 | WLAN/Netz während des Betriebs trennen und wieder verbinden | Simulatoren laufen weiter und verbinden sich selbst neu; kein Neustart durch die Verwaltung |
| M3 | Falschen Broker-Namen eintragen und starten | nach ca. 50–110 s `fehler` mit verständlicher Meldung; manueller Neustart nach Korrektur |
| M4 | Einen Simulator im Task-Manager beenden | Neustartversuch, danach `laeuft` |
| M5 | Dozenten-Anwendung normal schliessen | innerhalb weniger Sekunden keine Simulatoren mehr im Task-Manager |
| M6 | Dozenten-Anwendung im Task-Manager beenden | Simulatoren enden (Ende von stdin bzw. Job Object) |
| M7 | Ctrl+C in der Konsole der Dozenten-Anwendung | Simulatoren werden nicht direkt getroffen; geordnetes Herunterfahren |

## 14. Nachweisstand

| Punkt | Stand |
|---|---|
| Simulator stoppt über `stop` / Ende von stdin mit Exit-Code 0 | **nachgewiesen** (AP4, P4) |
| Simulator endet bei Absturz der Eltern-Anwendung selbst (Ende von stdin) | **nachgewiesen** (AP1.4 P5b, AP4) |
| Exit-Code 2 bei fehlgeschlagener Erstverbindung | **nachgewiesen** (AP4) |
| Last Will `offline` bei hartem Abbruch | **nachgewiesen** (AP1.4 M5, AP4, echter Broker) |
| Ressourcen für 10 Simulatoren | **nachgewiesen** (AP4, P8) |
| `Popen.pid` = Startprogramm; `terminate()`/`kill()` beendet auch den Interpreter | **beobachtet** (AP4, Versuch für dieses Konzept) – in AP5 als Test A16 |
| Neustartstrategie, Zustände, Fehlerisolation, `alle_stoppen()` | **erst in AP5** testbar |
| Verhalten mit `CREATE_NO_WINDOW` | **erst in AP5** |
| Job Object inkl. Startprogramm-Lücke | **erst in AP5** (nur bei D1 = B) |
| Schliessen des pywebview-Fensters löst `alle_stoppen()` aus | **erst mit der GUI** (nicht in AP5, D4) |
| Verhalten in der EXE | **erst in AP10** |

## 15. Technische Risiken

| Risiko | Einschätzung | Massnahme |
|---|---|---|
| Verhalten des venv-Startprogramms auf anderen PCs/Python-Versionen | gering; in der EXE entfällt es | Test A16; keine PID-Abhängigkeit |
| Pipe läuft voll, Simulator blockiert | ohne Lesen real; mit Überwacher-Thread behoben | Test A15 |
| Absturz der Dozenten-Anwendung bei hängendem Simulator | selten | Variante B (D1) |
| Öffentlicher Broker drosselt viele Verbindungen | möglich | gestaffelte, begrenzte Neustarts (6.2) |
| Virenscanner verzögert Prozessstarts | möglich | Bestätigungsfrist 20 s; Meldung statt Fehlinterpretation |
| Gleiches Team doppelt (zweite Dozenten-Instanz oder anderer PC) | Client-ID-Konflikt am Broker | ausserhalb AP5; später über retained Online-Status erkennbar |
| `atexit` läuft bei hartem Beenden nicht | sicher | Ende von stdin (bewiesen), optional Job Object |

## 16. Entscheide des Auftraggebers

| Nr. | Frage | Vorschlag |
|---|---|---|
| D1 | Job Object für die Simulatoren? | **Ja (Variante B)** als zusätzliche Absicherung; Variante A bleibt Grundlage |
| D2 | Neustartstrategie | **3 Versuche, 5/15/30 s, Versatz 0,5 s pro Team, Rücksetzung nach 120 s** |
| D3 | Stoppfrist / Nachfrist | **12 s / 3 s** |
| D4 | Umfang AP5 | **Prozessverwaltung mit Python-API und Tests; GUI-Grundgerüst und MQTT-Monitor in einem eigenen Schritt** |
| D5 | Log-Datei unter `%LOCALAPPDATA%\Transferarbeit-GA\logs\` | **später** (Kann-Ziel); in AP5 Ringpuffer + `logging` |
| D6 | Exit-Code 0 ohne Stoppbefehl | **als unerwartetes Ende behandeln** (Neustartstrategie) |

## 17. Aufwand

Geschätzt 1,0–1,25 Arbeitstage für die Prozessverwaltung inkl. Tests (bei D1 = B zusätzlich ca. 0,25 Tage).
Im Zeitplan (AP2.1) ist AP5 mit 2,0 Tagen inkl. GUI-Grundgerüst vorgesehen; bei D4 wie vorgeschlagen
verbleiben ca. 0,75 Tage für das GUI-Grundgerüst und den Monitor im Folgeschritt.

## 18. Endgültige Entscheide des Auftraggebers (21.11.2026)

| Nr. | Entscheid |
|---|---|
| D1 | **Kein** Windows Job Object in der ersten Umsetzung. Ein hängender Simulator kann nach einem harten Abbruch der Dozenten-Anwendung zurückbleiben (in M6 bestätigt und akzeptiert). |
| D2 | 3 automatische Neustartversuche zusätzlich zum ursprünglichen Start; Wartezeiten 5 / 15 / 30 s; Versatz **0,5 s × (Teamnummer − 1)** (Team 1: 0 s, Team 10: 4,5 s); Zähler nach 120 s stabilem Lauf zurücksetzen. |
| D3 | Stoppfrist 12 s, danach `terminate()` mit 3 s Nachfrist. |
| D4 | AP5 umfasst Prozessverwaltung, Python-Schnittstelle und Tests; keine GUI, kein MQTT-Monitor. M5 folgt mit der GUI. |
| D5 | Python-Logging und Ringpuffer mit höchstens 200 Zeilen pro Team; keine separate Log-Datei. |
| D6 | Exit-Code 0 ohne angeforderten Stopp gilt als unerwartetes Ende. |

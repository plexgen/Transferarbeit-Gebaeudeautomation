# AP4 – Hallenbad-Simulator erweitern

| | |
|---|---|
| **Datum** | 21.11.2026 |
| **Status** | geprüft; Entscheide E17–E19 umgesetzt und dokumentiert (21.11.2026); abschliessende Freigabe ausstehend (historischer Stand vom 21.11.2026, siehe Nachtrag 30.12.2026). **Nachtrag 29.12.2026:** Der Auftraggeber hat die gemeinsame formelle Abnahme dieses Pakets mit AP1.1, AP2.1, AP3, AP4 und AP7.4 für die Schlussabnahme genehmigt (E-R-11; Auftrag «Etappe 5»); **vollzogen am 30.12.2026** mit der persönlichen Bestätigung des Auftraggebers für dieses Paket ([Schlussabnahmeprotokoll](nachweise/Schlussabnahme_Transferarbeit.md) Abschnitt 2). Die Gesamtschlussabnahme der Transferarbeit ist am 30.12.2026 erteilt (Schlussabnahmeprotokoll Abschnitt 8). Dokumentierte Einschränkungen und offene Nachweise bleiben bestehen. Die offenen Punkte aus AP4 sind in AP5 und AP9 erledigt ([Restarbeitsplanung](../planung/Restarbeitsplanung_Abschluss_Transferarbeit.md) 2.7). **Nachtrag 30.12.2026:** Entscheid des Auftraggebers: Für AP4 genügt die gemeinsame formale Abnahme gemäss E-R-11 (genehmigt am 29.12.2026, vollzogen am 30.12.2026 mit der persönlichen Bestätigung des Auftraggebers). Eine zusätzliche separate Prüfung und Freigabe ist nicht erforderlich. Der Vermerk «abschliessende Freigabe ausstehend» vom 21.11.2026 ist damit durch E-R-11 abgedeckt |
| **Vorgänger** | AP3 – Gemeinsame Grundlagenmodule (freigegeben, Git `117195d`) |
| **Nachfolger** | AP5 – **nicht begonnen** |
| **Ergebnis** | ✅ Simulator in `src/simulator/hallenbad.py`; **38/38 Tests** (davon 2 gegen den echten Testbroker); Simulationslogik nachweislich identisch mit dem Original; Grundlagen-Tests weiterhin 127/127; P4 und P8 nachgewiesen |

## Ziel

Den bestehenden Hallenbad-Simulator additiv für bis zu zehn unabhängig laufende Teams erweitern
(E9: ein Prozess pro Team), ohne die Originaldatei zu verändern.

## Dateien

| Datei | Inhalt |
|---|---|
| `src/simulator/__init__.py` | Paketkennzeichnung |
| `src/simulator/hallenbad.py` | Simulator (419 Zeilen): `HallenbadSimulation` (Logik aus dem Original), `SimulatorProzess` (MQTT, Schleife, Beenden), Kommandozeile |
| `tests/simulator/_pfad.py` | Pfade, `src` im Suchpfad, Original nur lesend |
| `tests/simulator/_original.py` | führt Schleifenrumpf, `publish()` und `on_message()` des Originals isoliert aus (per AST, ohne das Original zu verändern oder zu starten) |
| `tests/simulator/_fake_mqtt.py` | nachgebildeter Paho-Client (Protokoll aller Aufrufe) |
| `tests/simulator/_fake_start.py` | startet den Simulator als eigenen Prozess mit nachgebildetem Paho-Client |
| `tests/simulator/test_simulation.py` | Vergleich mit dem Original, Startwerte, Zufall, Filterfehler, Teams |
| `tests/simulator/test_prozess.py` | MQTT-Verhalten und Beenden (im selben Prozess, nachgebildetes MQTT) |
| `tests/simulator/test_teilprozesse.py` | echte Teilprozesse: stdin, Exit-Code, Absturz der Eltern-Anwendung, zehn Teams |
| `tests/simulator/test_mqtt_echt.py` | Integrationstest gegen `test.mosquitto.org` |

## Aufbau

```
HallenbadSimulation          Zustand + Logik eines Teams (aus dem Original)
  schritt()                  Rumpf der Schleife in simulate()        – zeilengleich
  messwerte()                Werte von publish() (17 Topics)          – zeilengleich
  steuerung(topic, payload)  on_message()                             – zeilengleich

SimulatorProzess             ein Prozess = ein Team (E9)
  MqttVerbindung (common.mqtt_hilfe): Client-ID, Last Will, QoS 1, Wiederanlauf, Trennen
  Abo   <basis>/team<n>/hallenbad/steuerung/#
  Schleife: schritt() → 17× publizieren → warten (unterbrechbar)
  stdin-Leser (eigener Thread): «stop» oder Ende von stdin → Stopp

main()                       Kommandozeile → SimulatorProzess.ausfuehren(sys.stdin) → Exit-Code
```

## Konfiguration

```powershell
& "$env:USERPROFILE\.venvs\transferarbeit-ga\Scripts\python.exe" src\simulator\hallenbad.py 3 `
    --broker test.mosquitto.org --port 1883 --basis B-TGA-23-T-a `
    --seed 42 --intervall 5 --startwerte '{"temp_wasser": 27.5, "co2": 800}'
```

| Parameter | Standard (= Original) | Prüfung |
|---|---|---|
| Team (1. Argument) | 1 | 1–10 (Original: beliebiger Text) |
| `--broker` | `test.mosquitto.org` | nicht leer |
| `--port` | 1883 | 1–65535 |
| `--basis` | `B-TGA-23-T-a` | ein Segment ohne `/`, `+`, `#` |
| `--seed` | zufällig (32 Bit), wird beim Start angezeigt | ganze Zahl |
| `--intervall` | 5 s (Original: `time.sleep(5)`) | 0,05–3600 s |
| `--startwerte` | Werte des Originals | JSON-Objekt, siehe unten |

**Individuelle Startwerte (E19):**

| Startwert | Prüfung | Begründung |
|---|---|---|
| `temp_wasser` 22–32, `temp_luft` 15–35, `co2` 400–2500, `feuchte` 20–90, `ph` 6,5–8,0, `chlor` 0,1–2,0 | Bereich | identisch mit der Begrenzung des Originals in jedem Schritt (Test gleicht mit `original/` ab) |
| `temp_aussen`, `wind`, `betriebsstunden` | **kein Bereich** | E19; im Original nicht begrenzt (`wind` setzt das Original nach jedem Schritt auf ≥ 0) |
| alle | Zahl (kein `bool`), endlich als Gleitkommazahl | technisch: NaN, Inf und zu grosse Ganzzahlen (z. B. 10⁴⁰⁰) würden die Berechnung stören (Überlauf) |
| `co2`, `betriebsstunden` | ganze Zahl | Datentyp wie im Original |

Nicht angegebene Werte entsprechen dem Original.

Die zunächst angenommenen Grenzen −30–45 (`temp_aussen`), 0–50 (`wind`) und 0–1000
(`betriebsstunden`) waren fachlich nicht begründet und wurden nach E19 entfernt.

**Topics:** `<basis>/team<n>/hallenbad/<Pfad wie im Original>` (E2, E7.1).

Ungültige Konfiguration → Meldung und Exit-Code 2.

## MQTT-Verhalten

| Punkt | Umsetzung |
|---|---|
| Client-ID | `<basis>-team<n>-sim` (T3), eindeutig für alle 10 Teams |
| Last Will | `<basis>/team<n>/simulator/status` = `offline`, QoS 1, retained (T1) |
| Verbinden | `online` auf demselben Topic, QoS 1, retained |
| Abonnement | `<basis>/team<n>/hallenbad/steuerung/#`, QoS 1; wird nach Wiederverbindung erneuert |
| Messwerte und Zustände | 17 Topics wie im Original, QoS 1, **nicht retained** (wie im Original, E17) |
| Befehle | unverändert unter `steuerung/` (ventilator, heizung, pumpe, reset); keine Bestätigungstopics |
| Zustände | unverändert unter `status/` (ventilator, heizung) |
| Beenden | `offline` (falls verbunden) → `disconnect()` → `loop_stop()` |
| Verbindungsfehler beim Start | Meldung, Exit-Code 2 (kein automatischer Neuversuch im Simulator); begrenzte Neustartversuche durch die Dozenten-Anwendung in AP5 (E18) |
| Verbindungsabbruch im Betrieb | Paho verbindet automatisch neu; `online` und Abonnement werden erneuert |

## Kontrolliertes Beenden

- Ein eigener Thread liest stdin. Bei der Zeile `stop` (Gross-/Kleinschreibung egal) oder bei
  **Ende von stdin** wird das Stopp-Ereignis gesetzt.
- Die Simulationsschleife wartet mit `Event.wait(intervall)` und endet sofort nach dem Stopp
  (gemessen: unter 2 s auch bei Intervall 30 s).
- Danach: `offline` publizieren (falls die Verbindung noch besteht), sauber trennen, **Exit-Code 0**.
- Zusätzlich: `Ctrl+C` beendet ebenfalls kontrolliert.
- **Schliessen oder Absturz der übergeordneten Anwendung:** Die stdin-Pipe wird vom Betriebssystem
  geschlossen → Ende von stdin → kontrolliertes Beenden (getestet mit hart beendetem Elternprozess).
- **Erzwungenes Beenden** bleibt Aufgabe der späteren Prozessverwaltung (AP5): `terminate()`/`kill()`;
  der Broker meldet dann `offline` über den Last Will (getestet gegen den echten Broker).

## Vergleich mit dem Original

### Methode

`tests/simulator/_original.py` liest `original/hallenbad_mit_filterfehler_Teams.py` (nur lesend) und
übernimmt per AST den Rumpf der Schleife in `simulate()`, `publish()` und `on_message()` sowie die
Startwerte. Weggelassen werden ausschliesslich `publish()` und `time.sleep(5)` aus der Schleife
(vom Test geprüft). Original und neue Klasse laufen mit **derselben Zufallsfolge**, derselben
Uhrzeit und denselben Steuerbefehlen (Ventilator, Heizung, Pumpe aus/ein, Reset, falscher Reset).

### Ergebnis

- **Zustand nach jedem Schritt identisch** (alle 20 Zustandsvariablen) – 10 Läufe à 400 Schritte
  um 12:30 (mit PV) und 3 Läufe um 22:15 (ohne PV), mit automatischen Filterfehlern.
- **Publizierte Topics und Werte nach jedem Schritt identisch** (Namen, Reihenfolge, Werte).
- **Startwerte, Broker und Port identisch** mit dem Original.
- Die 17 Topic-Namen und ihre Reihenfolge entsprechen exakt `client.publish(f"{PREFIX}/…")` des Originals.

### Abweichungen vom Original

| Nr. | Abweichung | Begründung / Auswirkung |
|---|---|---|
| A1 | Zustand als Attribute der Klasse `HallenbadSimulation` statt globaler Variablen; Rechenschritte zeilengleich (mit `self.`) | testbar, keine gemeinsam veränderlichen Daten; Logik nachweislich identisch |
| A2 | Eigene Zufallsquelle `random.Random(seed)` statt des Moduls `random` | unabhängiger, reproduzierbarer Zufallsstart; gleiche Aufrufe in gleicher Reihenfolge |
| A3 | Uhrzeit für PV über eine austauschbare Funktion (Standard `datetime.datetime.now`) | für Tests; Verhalten unverändert |
| A4 | Teamnummer 1–10 geprüft (Original: beliebiger Text, z. B. `team abc`) | E2 |
| A5 | Broker, Port, Basis, Intervall, Zufallsstartwert, Startwerte konfigurierbar; Standardwerte wie Original | Auftrag |
| A6 | QoS 1 für Messwerte, Zustände und Abonnement (Original: QoS 0) | Auftrag |
| A7 | Feste Client-ID `<basis>-team<n>-sim` (Original: zufällige ID von Paho) | T3 |
| A8 | Last Will und `online`/`offline` auf `…/simulator/status` (neu) | T1 |
| A9 | Abonnement wird nach Wiederverbindung erneuert (Original: nur einmal beim Start) | Steuerung funktioniert nach Verbindungsabbruch weiter |
| A10 | Payload wird von Leerzeichen am Rand befreit (`common.mqtt_hilfe`); Original: ungekürzt | `" EIN "` wirkt wie `"EIN"` |
| A11 | Sperre zwischen Steuerung (MQTT-Thread) und Simulationsschritt | verhindert gleichzeitige Änderung desselben Zustands; Rechenlogik unverändert |
| A12 | Kontrolliertes Beenden (stdin, Ende von stdin, Ctrl+C); Original: Endlosschleife ohne Trennen | Auftrag, Architektur 5.3 |
| A13 | Verbindungsfehler beim Start: verständliche Meldung, Exit-Code 2; Original: Programmabbruch mit Fehlerspur | Prozessverwaltung kann den Fehler erkennen |
| A14 | Simulationsschleife im Hauptthread, stdin im Nebenthread; Original: Simulation im Nebenthread, Hauptthread schläft | nötig für kontrolliertes Beenden; Ablauf (erst Schritt, dann warten) unverändert |
| A15 | Banner um Broker, Client-ID, Zufallsstartwert und Intervall ergänzt; Ausgaben mit `flush` | Nachvollziehbarkeit |

**Unverändert:** alle Berechnungen, Grenzen, Alarmtexte, der automatische Filterfehler
(Betriebsstunden > 50, 8 % pro Schritt), Reset nur mit `RESET`, Annahme beliebiger Steuerwerte
für Ventilator/Heizung/Pumpe wie im Original, keine neuen Fehlertypen, keine neuen Steuer- oder
Bestätigungstopics.

## Tests

```powershell
& "$env:USERPROFILE\.venvs\transferarbeit-ga\Scripts\python.exe" -B -W error::DeprecationWarning -m unittest discover -s tests\simulator -t tests\simulator -v
```

| Datei | Tests | Inhalt |
|---|---|---|
| `test_simulation.py` | 18 | Vergleich mit dem Original (Zustand, Werte, Startwerte, nur `publish`/`sleep` weggelassen), Topic-Namen, individuelle/ungültige Startwerte (inkl. NaN, Inf, Überlauf), **Bereiche = Begrenzungen des Originals**, **keine fachlichen Grenzen für temp_aussen/wind/betriebsstunden (E19)**, Standardwerte unverändert, gleicher Seed reproduzierbar, unabhängige Zufallsstarts (10 Seeds → ≥ 6 verschiedene Fehlerzeitpunkte), keine gemeinsamen Daten, automatischer Filterfehler mit Reset, Pumpe aus, Teams 1–10 |
| `test_prozess.py` | 12 | Client-IDs/Präfixe/Last Will für Teams 1–10 eindeutig, Konfiguration, ungültige Konfiguration, Zufallsstart ohne Seed, Kommandozeile (Exit-Code 2), Ablauf online → Abo → Werte (QoS 1, nicht retained, 17 pro Schritt) → offline → disconnect → loop_stop, Ende von stdin, Steuerung über MQTT (fremdes Team ignoriert), **erneutes Abonnieren nach Wiederverbindung**, Verbindung beim Stopp verloren, Verbindung abgelehnt (Exit-Code 2), Stopp unterbricht Wartezeit |
| `test_teilprozesse.py` | 6 | echte Prozesse: `stop` über stdin (Exit-Code 0), Ende von stdin (Exit-Code 0), stdin schon beim Start geschlossen, **hart beendete Eltern-Anwendung → Simulator beendet sich selbst**, ungültiges Team → Exit-Code 2, **zehn Prozesse gleichzeitig** (eindeutige Client-IDs und PIDs, nur eigene Topics, unabhängige Werte, alle Exit-Code 0) |
| `test_mqtt_echt.py` | 2 | **echter Broker:** `online` (retained), alle 17 Topics empfangen, Steuerung `heizung = EIN` wirkt, `stop` → Exit-Code 0 und `offline`; **Last Will** nach hartem Abbruch. Eigenes Basis-Topic `ap4test-<zufall>`, retained Meldungen werden gelöscht; übersprungen, falls der Broker nicht erreichbar ist |
| **Summe** | **38** | |

Ergebnis (nach Umsetzung von E19, 21.11.2026):

```
Ran 38 tests in 30.244s

OK
```

Erster Lauf vor E19: `Ran 35 tests … OK`.

Die beiden Tests gegen den echten Broker wurden ausgeführt (nicht übersprungen).
Grundlagen-Tests (`tests/grundlagen`): weiterhin `Ran 127 tests … OK`.

## Ressourcenbedarf (P8)

Gemessen mit 10 gleichzeitigen Simulator-Prozessen, Intervall 5 s, nachgebildetes MQTT,
Messdauer 20 s (Einzelmessung auf dem Entwicklungsrechner):

| Messgrösse | Wert |
|---|---|
| Arbeitsspeicher je Interpreter-Prozess | 31,1–31,6 MB |
| Arbeitsspeicher 10 Interpreter gesamt | 314 MB |
| zusätzlich je Startprogramm der venv (`Scripts\python.exe`) | 4,1 MB |
| CPU-Zeit aller 10 Prozesse | 0,39 s in 20 s (≈ 2 % eines Kerns) |
| Stopp aller 10 über stdin | alle Exit-Code 0, kein Interpreter-Prozess übrig |

Mit echtem Paho-Netzwerkverkehr kommt ein geringer Mehrbedarf hinzu (nicht separat gemessen).

## Befunde

1. **Startprogramm der venv:** `Scripts\python.exe` startet den eigentlichen Interpreter als eigenen
   Prozess. `Popen.pid` ist daher die PID des Startprogramms, nicht des Interpreters. Ein harter
   Abbruch des Startprogramms beendete in den Tests auch den Interpreter (Last Will kam an).
   In der EXE (AP1.4) gibt es kein Startprogramm. **Relevant für die Prozessverwaltung in AP5.**
2. **Popen-Objekt halten:** Wird das `Popen`-Objekt nicht gehalten, schliesst Python die stdin-Pipe
   sofort; der Simulator beendet sich dann (korrekt) nach einem Schritt mit `offline`. Die
   Prozessverwaltung in AP5 muss die `Popen`-Objekte bis zum Stopp halten. Dieser Effekt trat
   zunächst in einem Testaufbau auf; der Test wurde entsprechend korrigiert.
3. **17 Werte pro Schritt:** Das Original publiziert pro Schritt 17 Topics (15 Messwerte, 2 Zustände).

## Übereinstimmung mit der Architektur

| Bezug | Umsetzung |
|---|---|
| E2 | Teamsegment `team1`–`team10` automatisch |
| E7 / E7.1 | Simulator-Topics unverändert (`steuerung/`, `status/`, Messwerte); `set`/`status` nur für neue Topics (Online-Status) |
| E9 | ein Prozess pro Team; keine gemeinsamen Daten |
| E11 | – (keine Python-API für JavaScript in AP4) |
| E12 | öffentlicher Broker ohne Zugangsdaten; Integrationstest mit eigenem Basis-Topic |
| T1, T3 | Online-Status und Client-ID über `common.topics` / `common.mqtt_hilfe` |
| Gesamtarchitektur 5.3 | stdin-Stopp, Ende von stdin, `offline`, Trennen, Exit-Code 0, erzwungenes Beenden als Rückfall |
| E17 | Messwerte und `status/*` nicht retained; nur Online-Status retained, Last Will retained `offline` |
| E18 | Exit-Code 2 bei fehlgeschlagener Erstverbindung |
| E19 | Startwerte: Standardwerte wie Original, keine fachlichen Grenzen für `temp_aussen`/`wind`/`betriebsstunden`, technische Prüfung |
| P4 | **nachgewiesen** durch AP4 (Teilprozesse und echter Broker) |
| P8 | **nachgewiesen** durch AP4 (Messung siehe oben) |

Die Architekturdokumente sind nachgeführt: Entscheidungsprotokoll (E17–E19, P4, P8) und
Gesamtarchitektur (Status E1–E19, Topic-Regel retained, Kapitel 5.3 «Stand nach AP4»).

## Entscheide des Auftraggebers zu den offenen Punkten (21.11.2026)

| Nr. | Offener Punkt | Entscheid | Umsetzung |
|---|---|---|---|
| 1 | Retained-Meldungen | **E17:** Simulator-Topics unverändert; Messwerte und `status/*` nicht retained; nur Online-Status retained mit QoS 1; Last Will retained `offline` | entspricht der Umsetzung; Test `test_ablauf_von_start_bis_stopp` prüft QoS/retain; keine Codeänderung |
| 2 | Fehlgeschlagene Erstverbindung | **E18:** Exit-Code 2 bleibt; Dozenten-Anwendung meldet den Fehler und erhält begrenzte automatische Neustartversuche (keine endlose Schleife); Anzahl/Abstände in AP5 | entspricht der Umsetzung; Neustartversuche folgen in AP5 |
| 3 | Startwerte | **E19:** Standardwerte wie Original; keine unbegründeten fachlichen Grenzen für `temp_aussen`, `wind`, `betriebsstunden`; technische Validierung zulässig | **Code geändert:** drei Grenzen entfernt, Prüfung auf endliche Zahl ergänzt; 3 neue Tests |
| 4 | Entscheidungsprotokoll | P4 und P8 als nachgewiesen markieren, Messwerte dokumentieren | nachgeführt |

## Offene Punkte

| Nr. | Punkt |
|---|---|
| 1 | Startprogramm der venv vs. Interpreter-PID (Befund 1) – bei der Prozessverwaltung in AP5 berücksichtigen. |
| 2 | Anzahl und Zeitabstände der Neustartversuche bei Exit-Code 2 – in AP5 festzulegen (E18). |
| 3 | P8 mit echtem Broker im Gesamttest (AP9) bestätigen. |

## Kontrollprüfungen

| Prüfung | Ergebnis |
|---|---|
| SHA-256 der vier Originaldateien | unverändert |
| `pip check` | keine Konflikte; Paketliste unverändert (20) |
| Reste im Projekt (`__pycache__`, `*.pyc`, `*.jsonl`, `*.tmp`) | keine |
| Temporäre Testordner (`%TEMP%\ap4_*`) | keine |
| Verbleibende Testprozesse | keine |
| Bridge, Dozenten-GUI, `src/common` | nicht verändert |
| Architekturdokumente | nach den Entscheiden E17–E19 nachgeführt |
| Pakete, EXE, Commits, Pushes | keine |

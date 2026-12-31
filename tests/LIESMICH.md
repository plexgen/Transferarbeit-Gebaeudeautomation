# Tests – Übersicht und Startbefehle

Stand: 31.12.2026 (AP14: neue Offline-Tests `tests/dozent/test_ap14_*.py`, halbautomatischer Selbsttest `tests/dozent/statusanzeige_selbsttest.py`, Machbarkeitsskript `tests/pywebview_test/ap14_zweites_fenster.py`, Abschnitte 2 und 3.2); zuvor 29.12.2026 (AP13: neuer Bereich `tests/editor` für den Mapping-Editor der Teams, Abschnitte 1, 2, 3.1 und 3.2); zuvor 08.12.2026 (AP9: neuer Offline-Integrationstest `tests/dozent/test_ap9_gesamt.py`, Abschnitte 2 und 3.2); zuvor 06.12.2026 (AP5.3: neue Offline-Tests `tests/grundlagen/test_ap5_3_s5.py` und `tests/dozent/test_ap5_3_monitor.py`, Testdatenbank `_altbestand_v2.dozentdb`, realer Monitor-Test `tests/integration_mqtt/test_ap5_3_monitor_mosquitto.py`, Abschnitte 2, 3.2 und 4.4); zuvor am selben Tag (AP7.7: neue Offline-Tests `test_ap7_7_*.py` in `tests/grundlagen`, `tests/bridge` und `tests/gui`, Abschnitt 3.2); zuvor 05.12.2026 (AP7.7-0: nur Stand-Zeile nachgeführt); zuvor 30.11.2026 (AP7.6c: Offline-Kettentest mit dem Testprofil; AP7.6b: Testprofil-Test; beide in `tests/bridge`, Abschnitt 3.2); zuvor AP7.5f4 (Abschnitt 5 «Separater Online-MQTT-Test» ergänzt, Fälle 3 und 4 angepasst); erstellt 29.11.2026 (AP7.5f3). Zentrale Anleitung für alle Testbereiche unter `tests/`. Für die realen
MQTT-Integrationstests gilt zusätzlich `tests/integration_mqtt/LIESMICH.md`; diese Anleitung wiederholt deren
Einzelheiten nicht.

> **Warnung – unbeabsichtigte Verbindungen zum öffentlichen Broker.** `unittest discover` verwendet ohne
> `-p` das Muster `test*.py`. Im Ordner `tests/simulator` erfasst dieses Muster auch `test_mqtt_echt.py`. Diese
> Datei baut **bereits beim Laden** (während der Testsuche, in `@unittest.skipUnless(erreichbar(), …)`) eine
> TCP-Verbindung zu `test.mosquitto.org:1883` auf und führt bei Erreichbarkeit echte MQTT-Tests aus. Genau
> das ist in AP7.5c versehentlich geschehen (siehe `docs/arbeitspakete/AP7_5_bridge_gui.md`, Kapitel 5 und
> 11, Nr. 4). Deshalb:
>
> - **Immer** ein ausdrückliches Muster mit `-p` angeben; nie `test*.py` oder ein Muster ohne Einschränkung
>   über `tests/simulator` oder über ganz `tests/` laufen lassen.
> - Im Ordner `tests/simulator` **nur** `-p "test_[pst]*.py"` verwenden.
> - `discover` nie auf `tests/` als Ganzes anwenden.

## 1. Voraussetzungen

- Python und Pakete gemäss `requirements.txt` in der Projekt-venv (ausserhalb von OneDrive, siehe
  `README.md`). Im Folgenden steht `python` für den Interpreter dieser venv.
- Testwerkzeug ist `unittest` aus der Standardbibliothek. `pytest` ist in `requirements-dev.txt` aufgeführt,
  aber nicht installiert und wird nicht verwendet.
- Alle Befehle vom Projektordner aus starten.
- Immer mit `-B` (keine `.pyc`-Dateien im synchronisierten Projektordner) und `-W error::DeprecationWarning`
  (veraltete Aufrufe gelten als Fehler).
- Für `tests/gui` und die Oberflächentests in `tests/editor` eine Windows-Bildschirmsitzung (Tk). Ohne Bildschirmsitzung werden die GUI-Tests mit
  Begründung übersprungen, nicht als bestanden gewertet.

## 2. Testbereiche

| Bereich | Ordner | Art | Netz / externe Dienste |
|---|---|---|---|
| Grundlagen (`src/common/`) | `tests/grundlagen` | automatisiert (`unittest`) | offline |
| Bridge-Kern (`src/bridge/`) | `tests/bridge` | automatisiert; Kanäle mit Fakes; `test_testprofil.py` prüft das Testprofil `config/test/` gegen Original-Bridge und ETS-Projekt (beide nur gelesen); `test_testprofil_kette.py` prüft die ganze Bridge mit dem Testprofil (MQTT → KNX, KNX → MQTT, Rückkopplungsschutz) | offline |
| Statische Architekturprüfungen der Bridge | `tests/bridge` (Auswahl, Abschnitt 3.3) | automatisiert; Quelltextanalyse | offline |
| Bridge-GUI (`src/bridge/gui/`) | `tests/gui` | automatisiert mit echter Tk-Instanz und Fake-Bridge; enthält `test_statisch.py` | offline; Bildschirmsitzung nötig |
| Dozenten-Anwendung (`src/dozent/`) | `tests/dozent` | automatisiert; AP5.2: `test_ap5_2_verwaltung.py` (Teams, Broker, Simulatorsteuerung über die API, Einzelinstanz, Logdatei, Weboberfläche statisch), `test_windows_job.py` (Härtetests K-S3-1…7 zum Job Object, startet und beendet echte Testprozesse hart); AP5.3: `test_ap5_3_monitor.py` (MQTT-Monitor mit nachgebildetem Paho-Client, API, App-Start und -Ende, Oberfläche statisch; ein Fall mit echtem Paho gegen `127.0.0.1:1`); AP9: `test_ap9_gesamt.py` (echter Monitor mit drei echten Bridges an einem nachgebildeten Broker, Abschnitt 3.2) | offline; A20 in `test_prozesse_simulator.py` startet den echten Simulator gegen `127.0.0.1:1` (lokal, absichtlich nicht erreichbar). Sperr- und Logdatei der App werden in den Tests immer in einen temporären `LOCALAPPDATA`-Ordner umgeleitet |
| Mapping-Editor der Teams (`src/editor/`, AP13) | `tests/editor` | automatisiert; Modell, Integration mit den echten Bausteinen der Bridge (`AktiveKonfiguration`) und der Dozenten-Anwendung (`MappingVerwaltung` mit temporärer Datenbank), Tk-Oberfläche mit ersetzten Dialogen, Programmeinstieg (`test_main.py` startet einmal `python -m editor --help` als Unterprozess) | offline; Bildschirmsitzung für `test_fenster.py` und `test_main.TestStart` |
| Simulator (`src/simulator/`) | `tests/simulator`, Muster `test_[pst]*.py` | automatisiert; MQTT nachgebildet | offline |
| Simulator mit öffentlichem Broker | `tests/simulator/test_mqtt_echt.py` | automatisiert, **nicht** Teil der Offline-Regression | **extern:** `test.mosquitto.org:1883` (E12) |
| Reale MQTT-Integration der Bridge | `tests/integration_mqtt/test_mosquitto.py` | automatisiert, nur mit Umgebungsvariablen | **lokal** (eigene Mosquitto-Instanz) oder **extern** (bestehender Broker) |
| Realer Test des MQTT-Monitors der Dozenten-Anwendung (AP5.3) | `tests/integration_mqtt/test_ap5_3_monitor_mosquitto.py` | automatisiert, nur mit `AP53_IT_MOSQUITTO` (Abschnitt 4.4) | **lokal:** eigene Mosquitto-Instanz ausschliesslich auf `127.0.0.1:1883` |
| Separater Online-MQTT-Test der Bridge | `tests/integration_mqtt/online_test_mosquitto_org.py` | automatisiert, nur nach Freigabe über Umgebungsvariable; von keinem `test*`-Muster erfasst (Abschnitt 5) | **extern:** `test.mosquitto.org:1883` |
| Dozenten-GUI-Selbsttest | `tests/dozent/gui_selbsttest.py` | halbautomatisch; öffnet ein pywebview-Fenster; bewusst kein `test_*.py` | offline |
| Selbsttest des Statusfensters (AP14) | `tests/dozent/statusanzeige_selbsttest.py` | halbautomatisch; öffnet die echte Dozenten-Anwendung mit Statusfenster (35 Prüfungen SF0–SF12, darunter 2, 4 und 10 Teams, Detailansicht, veraltet nach 15 s, Unterbruch, Lebenszyklus mit beantworteter Schliessrückfrage); optional `--bilder <Ordner>` und `--ergebnis <datei.json>`; bewusst kein `test_*.py`; Dauer etwa 45 s | offline (nachgebildeter Paho-Client, nichts wird veröffentlicht) |
| Machbarkeitstests AP1.4 | `tests/ap1_4/` (`knx_test.py`, `mqtt_test.py`, `exe_test.py`) | Einzelskripte, keine Suite | `knx_test`: KNX Virtual `127.0.0.1:3671` (nur verbinden, nichts senden); `mqtt_test`: **extern** `test.mosquitto.org`; `exe_test`: baut EXE unter `%TEMP%` |
| Machbarkeitstests AP1.1–AP1.3 | `tests/pywebview_test`, `tests/pywebview_sqlite_test`, `tests/sqlite_test` | Einzelskripte, keine Suite; teilweise mit Fenster | offline |
| Machbarkeitstest AP14.1 | `tests/pywebview_test/ap14_zweites_fenster.py` | Einzelskript mit zwei Fenstern (zweites Fenster aus dem API-Thread, getrennte JS-API, Lebenszyklus); `--ohne-massnahme` zeigt den Gegenfall P-2; `--ergebnis <datei.json>` | offline |
| KNX-Virtual-Abnahme der Bridge-GUI | – | **manuelle Abnahme**, kein automatisierter Test (Abschnitt 6) | KNX Virtual lokal |

## 3. Offline-Regression

Diese Läufe bauen keine Verbindung zu einem externen Dienst auf. Jeder Bereich wird einzeln gestartet.

### 3.1 Befehle

```powershell
python -B -W error::DeprecationWarning -m unittest discover -s tests/grundlagen -t tests/grundlagen -p "test_*.py"
python -B -W error::DeprecationWarning -m unittest discover -s tests/bridge     -t tests/bridge     -p "test_*.py"
python -B -W error::DeprecationWarning -m unittest discover -s tests/gui        -t tests/gui        -p "test_*.py"
python -B -W error::DeprecationWarning -m unittest discover -s tests/dozent     -t tests/dozent     -p "test_*.py"
python -B -W error::DeprecationWarning -m unittest discover -s tests/simulator  -t tests/simulator  -p "test_[pst]*.py"
python -B -W error::DeprecationWarning -m unittest discover -s tests/editor     -t tests/editor     -p "test_*.py"
```

Der Bereich `tests/editor` ist seit AP13 (29.12.2026) Teil der Offline-Regression und von SA-3.

In `tests/grundlagen`, `tests/bridge`, `tests/gui` und `tests/dozent` erfasst `test_*.py` dieselben Dateien
wie das in älteren Protokollen verwendete `test*.py`. Für neue Läufe gilt einheitlich `test_*.py`, damit
das Muster nie versehentlich auf `tests/simulator` übertragen wird.

### 3.2 Laufzeiten und Hinweise

- `tests/dozent` dauert deutlich länger als die übrigen Bereiche (historisch etwa 85–90 s, seit AP5.2 etwa
  105 s), weil echte Prozesse gestartet werden. `test_windows_job.py` beendet dabei Testprozesse hart und
  gibt Messwerte als Zeilen `MESSUNG K-S3-…` auf stderr aus; mit der Umgebungsvariable `AP52_MESSUNG=<Datei>`
  werden sie zusätzlich als JSON gespeichert. Fremde Python-Prozesse werden nie beendet (geprüft).
- `tests/grundlagen/_altbestand_v1.dozentdb` ist eine mit dem Code der Schema-Version 1 erzeugte Datenbank
  (Migrationstest AP5.2); sie wird nur in temporäre Ordner kopiert, nie direkt geöffnet.
- `tests/grundlagen/_altbestand_v2.dozentdb` (AP5.3) ist entsprechend eine mit dem Code der Schema-Version 2 aus
  dem v1-Altbestand migrierte Datenbank mit Broker-Port 1884 und Topic-Basis `Kurs-2026-AB` (Migrationstest 2 → 3,
  `test_ap5_3_s5.py`); ebenfalls nur in temporäre Ordner kopiert.
- `tests/gui`: Auf der Fehlerausgabe kann die Tcl-Meldung `invalid command name "…_takt"` erscheinen. Sie ist
  bekannt, führt nicht zu einem Testfehler und ist nicht behoben (Abschnitt 7).
- Einige Tests prüfen Meldungstexte mit `test.mosquitto.org` (z. B. Standardwerte des Simulators und der
  Dozenten-Anwendung). Dabei wird nur der Text verglichen; die Verbindung ist durch Fakes ersetzt.
- `tests/bridge/test_testprofil.py` (AP7.6b) liest die Original-Bridge unter `original/` per AST und das
  ETS-Projekt `config/test/KNX Virtual Schalter.knxproj` als ZIP im Speicher; beide Dateien werden nicht
  verändert, der SHA-256 des ETS-Projekts wird geprüft. Die Übernahmeprüfung schreibt nur in einen temporären
  Ordner. Keine Verbindung zu KNX oder MQTT.
- `tests/bridge/test_testprofil_kette.py` (AP7.6c) startet die echte Bridge (xknx 3.20.0 echt) mit dem Testprofil
  und `config/test/beispiel_bridge.json`; ersetzt sind nur KNX/IP-Schnittstelle und Paho-Client (lokal
  nachgebildet, P-7.4e-11). Die Positionsrückmeldungen 0/0/11 und 0/0/14 sind damit nur in der Software
  geprüft, nicht im echten Verkehr (AP7.6a).
- AP7.7 (alle offline, keine Verbindung zu MQTT oder KNX):
  - `tests/grundlagen/test_ap7_7_konfiguration.py`: atomares Schreiben ohne Überschreiben
    (`speichere_json_atomar(..., ueberschreiben=False)`), auch mit zwei gleichzeitigen Schreibern.
  - `tests/bridge/test_ap7_7_einrichten.py`: `python -m bridge --einrichten` (S1): gültige und ungültige Angaben,
    Exit 2 ohne Datei, keine Änderung ohne `--ersetzen`, OneDrive und Netzwerkfreigabe, erzeugte Datei startet die
    echte Bridge (KNX/IP-Schnittstelle und Paho-Client nachgebildet).
  - `tests/bridge/test_ap7_7_einzelinstanz.py`: Einzelinstanz (S2) im Prozess und mit **echten Python-Prozessen**:
    zweiter Start Exit 2, paralleler Betrieb anderer Teamordner, Freigabe der Sperre nach hartem Beenden
    (`TerminateProcess` auf den eigenen Testprozess; fremde Prozesse werden nie beendet). Dauer einige Sekunden.
  - `tests/bridge/test_ap7_7_mehrteam.py`: zwei echte Bridges mit den V3-Mapping-Dateien aus `config/test/`,
    gemeinsamer nachgebildeter KNX-Bus und nachgebildeter Broker (Teamtrennung T1–T5 und Plan B P-B1).
  - `tests/gui/test_ap7_7_sperre.py`: die Oberfläche respektiert dieselbe Sperre (echte Tk-Instanz).
- AP9 (offline, keine Verbindung zu MQTT oder KNX): `tests/dozent/test_ap9_gesamt.py`, Fälle A1–A6, etwa 4 s.
  - Aufbau: der echte `MqttMonitor` der Dozenten-Anwendung und drei echte Bridges an einem gemeinsamen
    nachgebildeten Broker (Wildcard-Verteilung, retained Meldungen, Last Will). Teams 1 und 2 haben einen
    nachgebildeten KNX-Bus, Team 3 hat kein KNX.
  - Die Hilfen aus `tests/bridge/test_ap7_7_mehrteam.py` werden nur geladen, nicht verändert.
  - Geprüft: Zustände und Bridge-Status je Team getrennt, Übersicht, Stopp und Last Will nur beim eigenen Team,
    Abweisung ohne KNX, später verbundener Monitor.
  - Nachweisart ausschliesslich offline. Kein Nachweis des echten KNX-Mehrteambetriebs; der reale Gesamttest ist
    im Protokoll `docs/arbeitspakete/AP9_gesamttest.md` beschrieben.
- AP13 (offline, keine Verbindung zu MQTT oder KNX): `tests/editor`, 115 Tests (seit der Behebung P-3 am 29.12.2026; zuvor 109), etwa 3 s.
  - `test_modell.py`: Laden, Bearbeiten aller Felder, Anlegen und Löschen, Aktivieren, Ablehnen ungültiger und
    fremder Dateien, atomares Speichern, Konflikt, Sicherungen, Export, Teamtrennung.
  - `test_integration.py`: Übernahme der gespeicherten Datei mit dem echten `AktiveKonfiguration.uebernehmen`, Start
    nach Neustart (`starten`), Ablehnung durch die Bridge eines anderen Teams, Gleichwertigkeit der Prüfung mit der
    Bridge (20 Fälle), Vorlage in der Datenbank unverändert, Import der Teamdatei durch die Dozenten-Anwendung.
  - `test_fenster.py`, `test_main.py`: Oberfläche und Programmeinstieg; Dialoge sind ersetzt, nur temporäre Ordner.
- AP14 (offline, keine Verbindung zu MQTT oder KNX): `tests/dozent/test_ap14_*.py`, 70 Tests, unter 1 s.
  - `test_ap14_monitor.py`: Simulator-Ablage im echten `MqttMonitor` mit nachgebildetem Paho-Client (17 Topics und
    Online-Status je Team, Steuer-Topics nicht abgelegt, Sitzungen, Wiederverbindung, Teamtrennung, Nebenläufigkeit,
    kein `publish`).
  - `test_ap14_aufbereitung.py`: Statusmodell (Bereiche gegen den echten Simulator, Balken, Einheiten, LEDs,
    Alarmstufen, abgeleitete Einstufung an den Grenzen, 15-s-Regel, Bridge-Darstellung nach DPT, F3-Paar, O-1).
  - `test_ap14_api.py`: `StatusApi` mit temporärer Datenbank (E11, Teamauswahl, Mapping-Zwischenspeicher,
    Freigaberegel von pywebview, nur lesend, Fehlerfälle) und `DozentenApi.statusfenster_oeffnen`.
  - `test_ap14_fenster.py`: Fensterverwaltung mit nachgebildetem `webview`, Einrichtung in `app`, Oberfläche statisch.
  - Das echte Fensterverhalten belegen der Machbarkeitstest AP14.1 und `statusanzeige_selbsttest.py` (Abschnitt 2).

### 3.3 Statische Architekturprüfungen

Die statischen Prüfungen der Bridge liegen in `tests/bridge` und laufen mit der Bridge-Suite mit. Einzeln
(im Ordner `tests/bridge` starten):

```powershell
cd tests/bridge
python -B -W error::DeprecationWarning -m unittest test_isolation test_vermittler.TestRahmen.test_v19_statisch test_knx_kanal.TestStatisch test_lebenszyklus.TestStatisch
```

Die statischen Prüfungen der GUI (`tests/gui/test_statisch.py`) laufen mit der GUI-Suite mit. Sie prüfen
unter anderem: keine Kernkomponenten (Engine, Sendewerk, Kanäle) in der Oberfläche, Hilfsthreads ohne
Tk-Zugriff, keine Threads in Zuordnungs-, Monitor- und Diagnoseansicht, nur lesender Zugriff auf die
Diagnose, ein Abbild je Takt für alle Ansichten, `konfiguration_uebernehmen` nur in `uebernahme.py`.

## 4. Tests mit externen oder realen Diensten

Diese Tests gehören **nicht** zur Offline-Regression und werden nur nach ausdrücklicher Freigabe ausgeführt.

### 4.1 Simulator gegen den öffentlichen Broker

`tests/simulator/test_mqtt_echt.py` verbindet sich mit `test.mosquitto.org:1883` (E12), sobald die Datei
geladen wird – also auch dann, wenn sie nur durch ein zu weites Muster in die Testsuche gerät (Warnung oben).
Ein gezielter Lauf geschieht ausschliesslich bewusst und einzeln:

```powershell
python -B -W error::DeprecationWarning -m unittest discover -s tests/simulator -t tests/simulator -p "test_mqtt_echt.py"
```

Ist der Broker nicht erreichbar, werden die Tests übersprungen. Retained Testmeldungen werden laut Testcode
am Ende gelöscht.

### 4.2 Reale MQTT-Integration der Bridge

Startbefehl, Umgebungsvariablen und Sicherheitsregeln: `tests/integration_mqtt/LIESMICH.md`. Ohne
`BRIDGE_IT_HOST` werden alle Tests übersprungen. Ob die Verbindung lokal oder extern ist, hängt allein von
den gesetzten Variablen ab:

- mit `BRIDGE_IT_MOSQUITTO` und einer Loopback-Adresse: eigene, isolierte Mosquitto-Instanzen, nur lokal;
- ohne `BRIDGE_IT_MOSQUITTO`: Verbindung zu dem Broker, der in `BRIDGE_IT_HOST`/`BRIDGE_IT_PORT` steht –
  gegebenenfalls ein öffentlicher Broker.

Gesetzte `$env:`-Variablen bleiben in der PowerShell-Sitzung bestehen. Nach dem Lauf entfernen oder eine neue
Sitzung verwenden, damit spätere Läufe nicht unbeabsichtigt extern verbinden.

### 4.3 Machbarkeitsskripte AP1.4

`tests/ap1_4/mqtt_test.py` verbindet sich mit `test.mosquitto.org`; `tests/ap1_4/knx_test.py` versucht eine
Verbindung zu KNX Virtual auf `127.0.0.1:3671` (ohne zu senden; fehlt KNX Virtual, meldet es K4 als offen).
Beide sind Nachweise aus AP1.4, keine Regressionstests. Start und Ablauf stehen jeweils im Kopf der Datei.

### 4.4 Realer Test des MQTT-Monitors (AP5.3)

Nicht Teil der Offline-Regression. Ohne `AP53_IT_MOSQUITTO` wird das Modul übersprungen; es wird deshalb auch vom
Befehl in `tests/integration_mqtt/LIESMICH.md` erfasst, läuft dort aber nur mit dieser Variable.

- Ausschliesslich `127.0.0.1:1883` mit einer eigenen Mosquitto-Instanz (nur Loopback, anonym, ohne Persistenz,
  Konfiguration und Log im Temp-Ordner, `log_type all`). Ist der Port belegt, wird übersprungen; ein fremder
  Broker wird nie verwendet. Der Mosquitto-Dienst bleibt gestoppt.
- Eigene, zufällige Topic-Basis `AP53-IT-<hex>` (damit eigene Client-ID `ga-dz-<8 Hex>`), Sender
  `ap53-it-pub-<hex>`; keine Steuer-Topics (`…/set`, `…/steuerung/…`). Retained Testmeldungen werden gelöscht,
  die Instanz am Ende beendet.
- Fälle: R1 Empfang (QoS 0/1/2, retained, ungewöhnliche Payloads, Team-Zuordnung), R2 Unterbruch und
  Wiederverbindung (Broker beendet und neu gestartet), R3 keine Veröffentlichung des Monitors (Mosquitto-Log),
  R4 sauberes Beenden.

```powershell
$env:AP53_IT_MOSQUITTO = "$env:ProgramFiles\mosquitto\mosquitto.exe"
C:\Users\<Benutzer>\venvs\transferarbeit\Scripts\python.exe -B -W error::DeprecationWarning -m unittest discover -s tests/integration_mqtt -t tests/integration_mqtt -p "test_ap5_3_monitor_mosquitto.py" -v
Remove-Item Env:AP53_IT_MOSQUITTO
```

## 5. Separater Online-MQTT-Test (nicht Teil der Offline-Regression)

> **Warnung – Verbindung zu einem fremden, öffentlichen Dienst.** Dieser Test verbindet sich mit
> `test.mosquitto.org:1883`. Der Broker wird von Dritten betrieben: keine Garantie für Verfügbarkeit,
> keine Vertraulichkeit (alle Nachrichten sind für jeden Teilnehmer lesbar), keine störungsfreien
> Testbedingungen. **Die Ausführung braucht eine eigene, ausdrückliche Freigabe des
> Projektverantwortlichen.** Vorbereitet in AP7.5f4, dort **nicht** ausgeführt.

### 5.1 Zweck und Grenzen

Prüft die Bridge-Seite der MQTT-Kommunikation über einen echten, entfernten Broker: Verbindung, abgeleitete
Statusanzeige, Empfang von Befehlen mit Topic, Nutzdaten und QoS, Unterbruch mit Last Will und
Wiederverbindung, sauberes Beenden. Verwendet wird der Produktivcode (`MqttKanal`, `Bridge` ohne KNX,
`bridge.gui.status.mqtt_status`); der Gegenpart ist ein einfacher Paho-Test-Client.

Der Test beweist **nicht**: KNX-Kommunikation, korrekte Gruppenadress-Zuordnungen, ausgehende
KNX-Telegramme, DPT-Umwandlung, die Tk-Oberfläche selbst. Die KNX-Seite ist im Lebenszyklus-Fall durch eine
Attrappe ersetzt, die nie verbindet.

### 5.2 Datei, Einordnung und Voraussetzungen

- Datei: `tests/integration_mqtt/online_test_mosquitto_org.py`. Der Name beginnt bewusst nicht mit `test`;
  keines der Muster `test*.py`, `test_*.py` oder `test_[pst]*.py` erfasst ihn. Auch die Befehle aus
  `tests/integration_mqtt/LIESMICH.md` starten ihn nicht.
- Zielbroker und Port sind fest im Code: `BROKER = "test.mosquitto.org"`, `PORT = 1883`.
- Freigabe über die Umgebungsvariable `BRIDGE_ONLINE_FREIGABE`, Wert genau `test.mosquitto.org:1883`. Fehlt sie
  oder nennt sie anderes, wird das ganze Modul **vor jeder Verbindung** übersprungen (beim Laden der Datei wird
  nichts verbunden).
- Ausgehende Verbindung zu TCP 1883 und Namensauflösung müssen möglich sein. Für Fall 4 öffnet der Test
  zusätzlich einen lokalen Port auf `127.0.0.1`.
- Wiederverwendet aus `test_mosquitto.py`: `Schleife`, `Zwischenhalt`, `ohne_knx`, `warte_bis`. Dessen
  Testklassen werden nicht übernommen.

### 5.3 Startbefehl (nur nach Freigabe)

```powershell
$env:BRIDGE_ONLINE_FREIGABE = "test.mosquitto.org:1883"
python -B -W error::DeprecationWarning -m unittest discover -s tests/integration_mqtt -t tests/integration_mqtt -p "online_test_mosquitto_org.py" -v -f
Remove-Item Env:BRIDGE_ONLINE_FREIGABE
```

`-f` beendet den Lauf beim ersten Fehler. Fall 3 läuft nur mit zusätzlich `$env:BRIDGE_ONLINE_STATUS_RETAINED = "1"`
(Abschnitt 5.6); danach ebenfalls entfernen. Ist nur ein Teil der Fälle freigegeben, den Befehl mit `-k`
einschränken, z. B. `-k test_online_01 -k test_online_02` (`-k` wählt nach Teilstring des Testnamens).

### 5.4 Test-Topics

- Eigene Basis je Lauf: `ga-bridge-onlinetest-<8 Hex-Zeichen>` (zufällige Laufkennung), Team 9. Damit ist auch
  die Client-ID der Bridge (`ga-t9-br-<Hash der Basis>`) je Lauf eigen.
- Verwendete Topics (alle unter der eigenen Basis):
  - `…/team9/bridge/status` – Online-Status der Bridge (`online`/`offline`);
  - `…/team9/Onlinetest/Wert/set` – Testbefehle des Test-Clients;
  - `…/team9/Onlinetest/Wert/status` – wird nicht beschrieben; nur vorsorglich in die Bereinigung einbezogen.
- Nutzdaten enthalten die Kennung `AP7.5f4-onlinetest <Laufkennung>`. Keine Standardbasis `B-TGA-23-T-a`,
  keine bestehenden Team-Topics, keine Gebäudedaten, keine Zugangsdaten.
- Der Test-Client abonniert nur `<eigene Basis>/#`; fremde Topics werden weder gelesen noch verändert.

### 5.5 Testfälle

| Fall | Test | Inhalt |
|---|---|---|
| Vorprüfung | `setUpModule` | Freigabe prüfen, Präfix prüfen, eigenen Bereich 3 s abonnieren: liegt dort schon etwas, Abbruch |
| 1 | `test_online_01_bridge_verbindet_status_und_beenden` | `Bridge` (ohne KNX) verbindet; `online` beim Test-Client; `mqtt_status(abbild())` ergibt «verbunden»; `beenden()` ok, `offline`, kein Paho-Thread übrig |
| 2 | `test_online_02_set_empfang_topic_payload_qos` | Test-Client sendet je einen Befehl mit QoS 1 und QoS 0 (UTF-8 mit Umlauten); der Kanal liefert Topic, relatives Topic, Rohdaten, `retain=False` und QoS unverändert; keine Zusatznachrichten |
| 3 | `test_online_03_status_retained_und_bereinigt` | nur mit `BRIDGE_ONLINE_STATUS_RETAINED=1`: `Bridge` (ohne KNX) verbindet; ein später Abonnent erhält `online` mit Retain-Flag; nach `beenden()` erhält ein neuer Abonnent `offline` mit Retain-Flag |
| 4 | `test_online_04_unterbruch_last_will_wiederverbindung` | echter `MqttKanal` mit `/set`-Abo über eine lokale TCP-Zwischenstelle auf `127.0.0.1` (kein Eingriff in fremde Infrastruktur): Verbindung kappen und neue Verbindungen 5 s abweisen; Last Will `offline` live und retained bei spätem Abonnenten; freigeben; Wiederverbindung durch Paho, wieder `online`; Befehl nach der Wiederverbindung empfangen; Zeitpunkte und Dauern im Ablaufprotokoll |

Die Fälle 3 und 4 wurden am 30.11.2026 auf Entscheid des Projektverantwortlichen an den freigegebenen Ablauf
angepasst (zuvor: Fall 3 mit Statusmeldung S4 über den Kanal, Fall 4 ohne Sperrphase und ohne Empfangsprüfung).
Ein Befehlsempfang ist mit der ganzen `Bridge` ohne Mapping-Datei nicht möglich (kein `/set`-Abo); Fall 4
verwendet deshalb den Kanal der Bridge direkt.

QoS 2 wird nicht geprüft: Die Bridge abonniert Befehle mit QoS 1 und meldet Status mit QoS 1.
Retained Befehle (`…/set`) werden nicht geprüft, weil der Test dafür selbst retained publizieren müsste; das
Verwerfen ist offline in `tests/bridge` abgedeckt.

### 5.6 Retain und Bereinigung

- Die Bridge meldet ihren Online-Status **produktiv immer retained** (Last Will `offline`, nach dem Verbinden
  `online`). Mit dem echten Kanal lässt sich das nicht abschalten; deshalb entstehen in jedem Fall retained
  Meldungen auf `…/team9/bridge/status` der eigenen Basis.
- Der Test selbst publiziert retained nur leere Löschmeldungen für die eigenen Topics. Fall 3 ist ohne
  `BRIDGE_ONLINE_STATUS_RETAINED=1` übersprungen.
- Nach **jedem** Fall: eigene retained Topics leeren, dann mit einem neuen Client 8 s lang den eigenen Bereich
  abonnieren. Kommt noch eine retained Meldung mit Inhalt an, schlägt der Fall mit «Bereinigung nicht
  verifiziert» fehl, und die übrigen Fälle werden übersprungen.

### 5.7 Abbruchbedingungen

| Bedingung | Verhalten |
|---|---|
| Freigabe fehlt oder nennt anderen Broker/Port | Modul übersprungen, keine Verbindung |
| Präfix nicht eindeutig (Aufbau oder vorhandene Nachrichten im eigenen Bereich) | Abbruch in `setUpModule` |
| Verbindung nicht innert 15 s | Testfehler bzw. Abbruch |
| Unerwartete Nachricht im eigenen Bereich | Testfehler; übrige Fälle übersprungen |
| Bereinigung nicht verifizierbar | Testfehler; übrige Fälle übersprungen |

Fremde Nachrichten werden nie gelöscht oder überschrieben.

### 5.8 Mögliche Fehlerursachen

- Broker nicht erreichbar, überlastet oder verzögert; Firewall oder Netz sperrt TCP 1883 oder die
  Namensauflösung. Ausfälle des öffentlichen Brokers sind nicht automatisch Fehler der Bridge.
- Wiederverbindung in Fall 4 dauert länger als 40 s (Paho wartet 1–30 s zwischen Versuchen).
- Ein anderer Teilnehmer publiziert zufällig in den eigenen Bereich (sehr unwahrscheinlich; führt zum Abbruch).
- Nach einem harten Abbruch des Testprozesses kann die retained Meldung `offline` im eigenen Bereich
  zurückbleiben; sie enthält keine Projektdaten.

### 5.9 Verhältnis zu `tests/integration_mqtt/test_mosquitto.py`

`test_mosquitto.py` kann laut `tests/integration_mqtt/LIESMICH.md` ebenfalls gegen einen bestehenden Broker
laufen. Für eine Prüfung gegen `test.mosquitto.org` ist dieser separate Online-Test vorgesehen: Er hat feste
Zieladresse, Freigabevariable, Vorprüfung und verifizierte Bereinigung.

## 6. Manuelle KNX-Virtual-Abnahme der Bridge-GUI

Für die Bridge mit echtem KNX gibt es **keine automatisierte Suite**. Die bisherige Prüfung mit KNX Virtual
ist eine **manuelle Abnahme** (AP7.5e5, 29.11.2026): Bridge-GUI für ein Team mit `bridge.json` unter
`%LOCALAPPDATA%`, KNX Virtual vom Benutzer bedient, MQTT bewusst nicht erreichbar, keine Mapping-Datei aktiv,
keine Telegramme gesendet. Ablauf und Ergebnisse: `docs/arbeitspakete/AP7_5_bridge_gui.md`, Kapitel 10;
Einordnung als teilweiser Nachweis von K4: Entscheidungsprotokoll, Hinweis zu P1/K4.

Nicht geprüft wurden dabei: Senden an KNX über reale Zuordnungen, GA-Bezeichnungen mit realen Zuordnungen,
dekodierte Werte der übrigen DPT (P6).

## 7. Ergebnisse einordnen

- **Historische Ergebnisse:** Die Testzahlen in den Protokollen unter `docs/arbeitspakete/` gelten für den
  dort genannten Stand und Zeitpunkt. Sie sind keine aktuelle Bestätigung. Die Zahlen der Bridge-GUI-Etappen
  stehen in `docs/arbeitspakete/AP7_5_bridge_gui.md`, Kapitel 9.3 (Stand 29.11.2026, berichtet); die
  Offline-Regression von AP7.5f4 (30.11.2026, 1114/1114) und die Online-MQTT-Abnahme stehen dort in Kapitel 13.
  Spätere Läufe mit den AP7.6-Tests: `docs/arbeitspakete/AP7_6_testprofil_integration.md`, Kapitel 8.
- **Übersprungene Tests** (`skipped`) sind kein Nachweis. Bei den GUI-Tests bedeutet ein Überspringen in der
  Regel, dass keine Bildschirmsitzung vorhanden war; bei `test_mqtt_echt.py` und `tests/integration_mqtt`,
  dass kein Broker erreichbar bzw. keine Umgebungsvariable gesetzt war.
- **Bekannte Einschränkungen**, die beim Testen auffallen können (dokumentiert, nicht behoben; Einzelheiten
  in `docs/arbeitspakete/AP7_5_bridge_gui.md`, Kapitel 11):
  - Tcl-Meldung `invalid command name "…_takt"` in den GUI-Tests;
  - DPI-Skalierung und Fenstergrössen nicht praktisch geprüft;
  - Speicherstatus-Randfall bei der Mapping-Übernahme (GUI zeigt «Speicherzustand unklar»);
  - KNX-Unterbruch wird erst nach etwa 80–110 s erkannt;
  - Bildlauf mit Auswahl kann sich bei hoher Telegrammfrequenz um einzelne Zeilen verschieben;
  - ausgehende Telegramme und GA-Bezeichnungen nur offline, nicht mit echtem KNX geprüft.

# Manueller Prüftermin: Ablauf für S4, OA-4 und AP12

| | |
|---|---|
| **Stand** | 11.12.2026, vorbereitet. **Nachtrag 29.12.2026:** Der Prüftermin hat am 28.12.2026 stattgefunden; die Ergebnisse stehen in den [S4-Nachweisen](../arbeitspakete/nachweise/S4/LIESMICH.md), im AP5.2-Protokoll (Kapitel 8b) und im AP12-Protokoll (Kapitel 3c). Dieser Ablauf ist historisch und wird nicht nachträglich ausgefüllt. Abweichend von Schritt A-7 bleibt `C:\GA-Bilder\` vorerst bestehen (Entscheid 29.12.2026); die offenen Fragen OF-3 (IV-6: Version genügt) und OF-4 (IV-9: Testdaten genügen) sind am 29.12.2026 entschieden |
| **Wer** | Auftraggeber bedient und urteilt |
| **Massgebend** | [Prüfliste S4/OA-4](../arbeitspakete/nachweise/S4/pruefliste.md), [Aufnahmeaufträge BA-1 bis BA-12](../bedienung/bilder/LIESMICH.md), [installation.md](../bedienung/installation.md) Kapitel 9. Dieser Plan ordnet sie nur; bei Abweichungen gelten sie |

**So ausfüllen:** In die leeren Spalten schreiben. Ergebnis: **B** bestanden, **BB** bestanden mit Befund, **N** nicht
bestanden, **–** nicht geprüft. Leer heisst nicht geprüft. Claude Code überträgt danach alles in die Formulare.

## 1. Überblick

| Block | Inhalt | Skalierung | Dauer |
|---|---|---|---|
| 1 | Vorbereiten | 150 % | in Block 2 enthalten |
| 2 | S4 und OA-4 bei 150 %, dann 125 % | 150, 125 % | S4/OA-4 zusammen mit dem S4-Teil von Block 3: **1 bis 1,5 Stunden** |
| 3 | S4 bei 100 %, gleich mit den Aufnahmen ohne KNX | 100 % | Aufnahmen **zusätzlich**, nicht geschätzt |
| 4 | IV-9 Sichtprüfung | 100 % | **zusätzlich** etwa 15 Minuten |
| 5 | KNX Virtual: IV-6, BA-8, BA-11 | 100 % | **zusätzlich**, nicht geschätzt |
| 6 | Abschliessen | zurück auf 150 % | nicht geschätzt |

**Möglicher Unterbruch:** nach Block 2 oder Block 4. Dann A-1 bis A-3 ausführen. Beim Weiterfahren V-1 und V-5
wiederholen und die Skalierung des nächsten Blocks einstellen (3.5).

**Wichtig:** Entscheiden Sie später, die Bridge-Anzeige zu korrigieren (E-R-12), sind BA-9 bis BA-12 zu wiederholen.

**Material:**

- dieser Rechner mit Netzteil, Projekt in VS Code
- Prüfordner `%LOCALAPPDATA%\Temp\transferarbeit_s4\` (am 11.12.2026 vorhanden)
- Mosquitto und `mosquitto_pub.exe` (vorhanden)
- KNX Virtual, erst in Block 5
- Snipping Tool, Modus «Fenster». Vor jeder Aufnahme: keine Namen, persönlichen Pfade oder fremden Fenster sichtbar

## 2. Block 1: Vorbereiten

Alle Befehle in VS Code im PowerShell-Terminal eingeben; es öffnet im Projektordner. Nötig sind vier Terminals:
**T1** Broker, **T2** Dozenten-Anwendung, **T3** Bridge, **T4** übrige Befehle. In **jedem** zuerst:

```powershell
$s4 = "$env:LOCALAPPDATA\Temp\transferarbeit_s4"
```

| ID | Vorbereitung | Aktion | Soll | Ist | Ergebnis | Nachweis | Bemerkung |
|---|---|---|---|---|---|---|---|
| V-1 | Windows | Dozenten-Anwendung, Bridges, KNX Virtual und ETS schliessen | keines offen | | | – | |
| V-2 | T4 | Befehl V-2 unten | `Stopped`; fünf Skripte; Ordner `aufnahmen` leer | | | – | |
| V-3 | T4 | Befehl V-3 unten | Skalierung notiert (bisher 150 %) | | | `skalierung_vorher.txt` | |
| V-4 | T4 | Befehl V-4 unten | zwei JSON-Dateien aufgelistet | | | – | |
| V-5 | T1, T2, T3 | je einen Startbefehl unten | T1 zeigt keine Meldung und keine neue Eingabezeile (Broker läuft); beide Fenster erscheinen | | | – | |
| V-6 | Bridge | «Zuordnungen» → «Mapping-Datei übernehmen …» → `C:\GA-Bilder\mehrteam_v3_team1.json` → «Ja» | 2 Zuordnungen; MQTT verbunden; KNX **nicht** verbunden (richtig so) | | | – | |

```powershell
# V-2 (T4)
(Get-Service mosquitto).Status; Get-ChildItem $s4 -Filter *.ps1 | Select-Object Name; Get-ChildItem "$s4\aufnahmen"
# V-3 (T4)
powershell -ExecutionPolicy Bypass -File "$s4\4_skalierung_anzeigen.ps1" > "$s4\aufnahmen\skalierung_vorher.txt"; Get-Content "$s4\aufnahmen\skalierung_vorher.txt"
# V-4 (T4)
New-Item -ItemType Directory -Force C:\GA-Bilder | Out-Null
Copy-Item config\test\mehrteam_v3_team1.json, config\test\mehrteam_v3_team2.json C:\GA-Bilder; Get-ChildItem C:\GA-Bilder
# V-5: Start (nach jedem Skalierungswechsel T2 und T3 wiederholen)
powershell -ExecutionPolicy Bypass -File "$s4\1_broker_starten.ps1"    # T1
powershell -ExecutionPolicy Bypass -File "$s4\2_dozent_starten.ps1"    # T2
powershell -ExecutionPolicy Bypass -File "$s4\3_bridge_starten.ps1"    # T3
```

`1_broker_starten.ps1` und die Anwendungsskripte wurden bisher nur auf Schreibfehler geprüft, nicht ausgeführt. Läuft
V-5 nicht, hier stoppen und melden. Zeigt V-2 `Running`, den Dienst zuerst beenden.

**Aufnahmen** immer speichern unter `%LOCALAPPDATA%\Temp\transferarbeit_s4\aufnahmen\`, mit dem Namen aus der Tabelle.

## 3. Block 2: S4 bei 150 % und 125 %, OA-4

**In jeder Zelle prüfen:**

| | | | |
|---|---|---|---|
| **P1** | Text ganz lesbar oder per Bildlauf erreichbar | **P5** | Schrift lesbar; unscharf = **BB** |
| **P2** | nichts überlappt | **P6** | Statuszeile bzw. Statusbereich sichtbar |
| **P3** | nirgends fehlt eine Bildlaufleiste | **P7** | Fenster ganz auf dem Bildschirm, Titelleiste erreichbar |
| **P4** | alle Knöpfe erreichbar | | |

**Mindestgrösse:** Fenster wiederherstellen und an der rechten unteren Ecke verkleinern, bis es nicht weiter geht.

**Wenn etwas nicht stimmt:** Aufnahme machen, notieren, weiterfahren; nichts korrigieren. Bei einem zweiten Simulator,
einer unerwarteten Verbindung oder Datenverlust **abbrechen** (Prüfliste Kapitel 6).

### 3.1 Dozenten-Anwendung, 150 %

| ID | Anwendung | Aktion | Soll | Ist | Ergebnis | Nachweis | Bemerkung |
|---|---|---|---|---|---|---|---|
| D-150-max | maximiert | «Mappings» (links «S4-Prüfvorlage» anklicken), «Simulatoren», «MQTT-Monitor», «Zustände» ansehen | P1–P6 | | | `S4_D_150_max_mappings.png`, `S4_D_150_max_simulatoren.png`, `S4_D_150_max_monitor.png`, `S4_D_150_max_zustaende.png` | |
| D-150-std | wiederhergestellt | alle vier Reiter ansehen | P1–P7 | | | `S4_D_150_std_mappings.png` | |
| D-150-min | Mindestgrösse | alle vier Reiter; «S4-Prüfvorlage» anklicken und Editor ansehen; «Zuweisen an Teams …» ansehen, **abbrechen** | P1–P7; Editor und Zuweisen ganz bedienbar | | | `S4_D_150_min_mappings.png`, `S4_D_150_min_simulatoren.png`, `S4_D_150_min_monitor.png`, `S4_D_150_min_zustaende.png`, `S4_D_150_min_editor.png` | |

### 3.2 OA-4 B1: waagrechter Bildlauf

**Ausgangslage:** Dozenten-Anwendung noch auf Mindestgrösse, 150 %, Reiter «Simulatoren», kein Simulator gestartet. Ein
manuelles Ergebnis gibt es noch nicht; die automatische Vorprüfung zählt nicht als solches.

| ID | Anwendung | Aktion | Soll | Ist | Ergebnis | Nachweis | Bemerkung |
|---|---|---|---|---|---|---|---|
| B1-1 | Dozent | unter der Tabelle nach einer waagrechten Bildlaufleiste suchen | Leiste vorhanden. Voraussichtlich erscheint keine; dann «nicht auslösbar» notieren und B1-2 ohne Rollen prüfen | | | `OA4_B1_links.png` | |
| B1-2 | Dozent | ganz nach rechts rollen | Spalte «Aktionen» erreichbar, alle Knöpfe bedienbar; Seitenkopf und Broker-Formular bewegen sich nicht | | | `OA4_B1_rechts.png` | |

- **Bestanden:** Bildlaufleiste vorhanden, beide Schritte wie im Soll.
- **Nicht bestanden:** Ein Knopf ist nicht erreichbar, oder Seitenkopf oder Formular rollen mit.
- **Keine Leiste, aber alle Spalten sichtbar:** «nicht auslösbar» eintragen. Ob B1 damit erledigt ist, entscheiden
  **Sie**: ☐ ja ☐ nein

### 3.3 OA-4 G8: Knopf «Start» beim Doppelstart

**Ausgangslage:** Reiter «Simulatoren», Team 1 «gestoppt». Broker `127.0.0.1`, Port `1883`, Basis `B-TGA-23-T-a`. Seit
dem Brokerstart lief noch kein Simulator. Snipping Tool bereit halten: «startet …» steht nur etwa 20 Sekunden.

| ID | Anwendung | Aktion | Soll | Ist | Ergebnis | Nachweis | Bemerkung |
|---|---|---|---|---|---|---|---|
| G8-1 | Dozent | Zeile Team 1 und Broker-Formular ansehen | «Start» anklickbar | | | – | |
| G8-2 | Dozent | Team 1: «Start» klicken | «startet …»; «Start» **sofort** grau, «Stopp» anklickbar | | | `OA4_G8_startet.png` | |
| G8-3 | Dozent | während «startet …» mehrmals auf «Start» klicken | keine Wirkung | | | – | |
| G8-4 | Dozent | bei «läuft» nochmals auf «Start» klicken | keine Wirkung; «Start» bleibt grau; Neustarts unverändert | | | `OA4_G8_laeuft.png` | |
| G8-5 | T4 | Befehl unten | **genau eine** Zeile | | | `mosquitto_s4.log` | |
| G8-6 | Dozent | «Stopp» klicken | «gestoppt»; «Start» wieder anklickbar | | | – | |

```powershell
Select-String -Path "$s4\mosquitto_s4.log" -Pattern "New client connected.*ga-t1-sim"
```

- **Bestanden:** alle sechs Schritte wie im Soll. **Nicht bestanden:** sonst.
- Zwei `python.exe` im Task-Manager sind **kein** Doppelstart. Lief Team 1 schon früher, zählt nur die neue Zeile.

### 3.4 Bridge, 150 %

| ID | Anwendung | Aktion | Soll | Ist | Ergebnis | Nachweis | Bemerkung |
|---|---|---|---|---|---|---|---|
| B-150-std | Startgrösse | Statusbereich, «Zuordnungen», «KNX-Monitor», «Diagnose» ansehen | P1–P7; voraussichtlich unscharf | | | `S4_B_150_std_zuordnungen.png`, `S4_B_150_std_monitor.png`, `S4_B_150_std_diagnose.png` | |
| B-150-min | Mindestgrösse | alle drei Reiter. Beurteilen: Stört die niedrige Tabelle im Unterricht? | P1–P7 | | | `S4_B_150_min_zuordnungen.png`, `S4_B_150_min_monitor.png`, `S4_B_150_min_diagnose.png` | |
| B-150-max | maximiert | «Zuordnungen» ansehen | Tabelle nutzt die Fläche, nichts verschoben | | | `S4_B_150_max_zuordnungen.png` | |
| B-150-dlg | beliebig | «Mapping-Datei übernehmen …» → nach `C:\GA-Bilder\` wechseln → Aufnahme → **Abbrechen** | Dialog ganz sichtbar; Zuordnungen unverändert | | | `S4_B_150_dlg.png` | |

### 3.5 Skalierung umstellen

1. Dozenten-Anwendung schliessen und bestätigen; Bridge: «Bridge beenden» → «Ja». Der Broker läuft weiter.
2. Windows-Einstellungen → System → Anzeige → Skalierung.
3. T2 und T3: Startbefehl wiederholen (Pfeiltaste nach oben, Eingabe).

Verlangt Windows eine Abmeldung: abmelden, danach ab V-5 weiterfahren.

### 3.6 Skalierung 125 %

| ID | Anwendung | Aktion | Soll | Ist | Ergebnis | Nachweis | Bemerkung |
|---|---|---|---|---|---|---|---|
| S-125 | beide | nach 3.5 auf **125 %** | beide neu gestartet | | | – | |
| D-125-max | Dozent maximiert | alle vier Reiter | P1–P6 | | | `S4_D_125_max_mappings.png` | |
| D-125-min | Dozent Mindestgrösse | alle vier Reiter | P1–P7 | | | `S4_D_125_min_simulatoren.png` | |
| B-125-std | Bridge Startgrösse | alle drei Reiter | P1–P7 | | | `S4_B_125_std_zuordnungen.png` | |
| B-125-min | Bridge Mindestgrösse | alle drei Reiter | P1–P7 | | | `S4_B_125_min_zuordnungen.png` | |

## 4. Block 3: S4 bei 100 % und Aufnahmen ohne KNX

Bei den BA-Zeilen heisst **B**: Aufnahme erstellt, alles im Soll ist lesbar, nichts Persönliches sichtbar, kein fremdes
Fenster im Bild. Ausschnitt ist immer das ganze Anwendungsfenster. Alle BA-Zeilen dieses Blocks gehen **ohne KNX**.

### 4.1 Dozenten-Anwendung

| ID | Anwendung | Aktion | Soll | Ist | Ergebnis | Nachweis | Bemerkung |
|---|---|---|---|---|---|---|---|
| S-100 | beide | nach 3.5 auf **100 %** | beide neu gestartet | | | – | |
| D-100-max | maximiert | alle vier Reiter | P1–P6 | | | `S4_D_100_max_mappings.png` | |
| **BA-1** | wiederhergestellt; bleibt so bis BA-7 | «Mappings», links «S4-Prüfvorlage» anklicken | Vorlagen mit Version und Anzahl; Teamkopien Team 1–10 mit Status; rechts «VORLAGE»; alle vier Reiter | | | `BA-01_dozent_mappings_uebersicht.png` | |
| **BA-2** | Editor | Zeile «Rollladen Schritt/Stopp»: «▸ 3 Werte» aufklappen; bei «Büro schalten» die Bezeichnung ändern, **nicht speichern**; Aufnahme; «Verwerfen» | «● geändert», Tabelle, Wertpaare, «Prüfen», «Speichern», «Verwerfen». Nicht alles gleichzeitig sichtbar: Fenster vergrössern | | | `BA-02_dozent_vorlage_bearbeiten.png` | |
| **BA-3** | Vorlage | «Zuweisen an Teams …»; Team 2 und 4 wählen; «Vorschau»; Aufnahme; **abbrechen** | Team 2 wird ersetzt (mit Häkchen), Team 4 neu | | | `BA-03_dozent_zuweisen_vorschau.png` | |
| **BA-4** | Teamkopien | Team 4 anklicken; «Importieren …» **in der Teamansicht**; `C:\GA-Bilder\mehrteam_v3_team2.json`; Aufnahme der Vorschau; **abbrechen** | Ziel, Datei, Mapping, Anzahl Zuordnungen, Häkchen «anderes Team» | | | `BA-04_dozent_import_vorschau.png` | |
| **BA-5** | Teamkopien | Team 3 anklicken | «TEAMKOPIE», «Team 3», Status «ohne Vorlage», Zuordnungen, Knöpfe | | | `BA-05_dozent_teamkopie.png` | |
| **BA-6** | «Simulatoren» | Team 1 und 2 starten; warten, bis beide «läuft» zeigen (etwa 20 s); Team 3 starten, **sofort** aufnehmen | Broker-Formular; Spalte «Aktionen»; «läuft», «startet …», «gestoppt» | | | `BA-06_dozent_simulatoren.png` | |
| **BA-7** | «MQTT-Monitor» | einige Nachrichten abwarten; «Pause»; Aufnahme | «verbunden seit …»; Zeilen mit Team und Art «Simulator»; möglichst «Online-Status» | | | `BA-07_dozent_mqtt_monitor.png` | |
| – | «Simulatoren» | «Alle stoppen» | alle «gestoppt» | | | – | |
| D-100-min | Mindestgrösse | alle vier Reiter; «Mappings»: «Importieren …» neben «Neu», nach `C:\GA-Bilder\` wechseln, Aufnahme, **abbrechen** | P1–P7; Dialog ganz sichtbar, nichts importiert | | | `S4_D_100_min_simulatoren.png`, `S4_D_100_import.png` | |

### 4.2 Bridge

| ID | Anwendung | Aktion | Soll | Ist | Ergebnis | Nachweis | Bemerkung |
|---|---|---|---|---|---|---|---|
| B-100-std | Startgrösse | alle drei Reiter | P1–P7; Schrift scharf | | | `S4_B_100_std_zuordnungen.png` | |
| **BA-10** | «Zuordnungen» | «Mapping-Datei übernehmen …» → `C:\GA-Bilder\mehrteam_v3_team1.json`; Aufnahme der Rückfrage; «Ja» | Team 1, Dateiname, neutraler Pfad | | | `BA-10_bridge_mapping_uebernehmen.png` | |
| **BA-9** | «Zuordnungen» | erste Zeile anklicken | MQTT «● verbunden»; Tabelle; vollständige Topics unten. KNX ist nicht verbunden (Bildunterschrift) | | | `BA-09_bridge_zuordnungen.png` | |
| **BA-12** | «Diagnose» | Reiter öffnen | KNX-/MQTT-Zustand, Übersicht, Protokoll, Zähler | | | `BA-12_bridge_diagnose.png` | |
| B-100-min | Mindestgrösse | alle drei Reiter | P1–P7 | | | `S4_B_100_min_zuordnungen.png` | |
| – | beide | Dozenten-Anwendung schliessen, Bridge beenden | beide geschlossen; Broker läuft weiter | | | – | |

175 % ist freiwillig (Prüfliste Kapitel 3.3); wer es prüfen will, tut es jetzt und stellt danach wieder auf 100 %.

## 5. Block 4: IV-9 Sichtprüfung

Nur mit **Kopien von Testdaten**: Ihr echter Datenordner wird nicht berührt. Ein **neues Terminal T5** öffnen und danach
wieder schliessen; es arbeitet mit einem umgeleiteten Datenordner. Befehle blockweise einfügen.

```powershell
# IV-9a: Testdaten bereitstellen, sichern, wiederherstellen (Ablauf wie installation.md 5.2 und 5.3)
$s4  = "$env:LOCALAPPDATA\Temp\transferarbeit_s4"
$alt = "$env:LOCALAPPDATA\Temp\transferarbeit_ap12_iv9\upd_sicherung_vor_update.db"
$py  = "$env:USERPROFILE\venvs\transferarbeit\Scripts\python.exe"
$env:LOCALAPPDATA = "$s4\iv9"; $env:PYTHONPATH = "src"
$quelle = "$env:LOCALAPPDATA\Transferarbeit-GA"; $ziel = "$s4\iv9_sicherung"
New-Item -ItemType Directory -Force "$quelle\bridge", $ziel | Out-Null
Copy-Item "$s4\dozent\s4.db" "$quelle\dozent.db"; Copy-Item "$s4\bridge\team1" "$quelle\bridge" -Recurse
Copy-Item "$quelle\*" $ziel -Recurse
Rename-Item $quelle "Transferarbeit-GA.alt"; New-Item -ItemType Directory $quelle | Out-Null
Copy-Item "$ziel\*" $quelle -Recurse; Get-ChildItem $quelle -Recurse | Select-Object Name, Length
```

```powershell
# IV-9b: Dozenten-Anwendung (nach dem Ansehen schliessen)
& $py -B src\dozent\app.py
# IV-9c: Bridge (nach dem Ansehen beenden)
& $py -B -m bridge.gui --team 1
# IV-9d: Datenbank im alten Format öffnen, wie nach einem Update
Copy-Item $alt "$quelle\dozent.db" -Force; & $py -B src\dozent\app.py; Test-Path "$quelle\dozent.db.v2.bak"
```

| ID | Anwendung | Aktion | Soll | Ist | Ergebnis | Nachweis | Bemerkung |
|---|---|---|---|---|---|---|---|
| IV-9a | T5 | Befehle ausführen | `dozent.db`, `bridge.json`, `aktive_konfiguration.json` aufgelistet | | | – | |
| IV-9b | Dozent | «Simulatoren» und «Mappings» ansehen | Broker `127.0.0.1:1883`, Teams 1–10; «S4-Prüfvorlage», Teamkopien 1 bis 3 | | | – | |
| IV-9c | Bridge | «Zuordnungen» ansehen | Kopfzeile: Mapping Team 1, 2 Zuordnungen | | | – | |
| IV-9d | Dozent | wie IV-9b; Fenster schliessen | Basis `Kurs-A`, Teamkopie Team 3 vorhanden; danach `True` (Sicherungskopie angelegt) | | | – | |

Danach T5 schliessen. Für eine Wiederholung vorher die Ordner `iv9` und `iv9_sicherung` im Prüfordner löschen.

## 6. Block 5: KNX Virtual (IV-6, BA-8, BA-11)

**Regeln:** Nur **eine** Bridge (ein Tunnel, G1). **ETS bleibt geschlossen.** Die Datei in `config\test\` nie öffnen und
speichern. Skalierung bleibt 100 %.

```powershell
# K-2 (T4): lauscht KNX Virtual?
Get-NetUDPEndpoint -LocalPort 3671
# K-4 (T3): Bridge mit KNX Virtual einrichten und starten
$py = "$env:USERPROFILE\venvs\transferarbeit\Scripts\python.exe"; $env:PYTHONPATH = "src"; $ordner = "$s4\bridge_knx"
& $py -B -m bridge --einrichten --team 1 --broker 127.0.0.1 --knx 127.0.0.1:3671 --konfig $ordner --ersetzen
& $py -B -m bridge.gui --team 1 --konfig $ordner
# BA-11 (T4): Befehl über MQTT
& "$env:ProgramFiles\mosquitto\mosquitto_pub.exe" -h 127.0.0.1 -t "B-TGA-23-T-a/team1/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/set" -m ON
```

| ID | Anwendung | Aktion | Soll | Ist | Ergebnis | Nachweis | Bemerkung |
|---|---|---|---|---|---|---|---|
| K-1 | Windows | Bridge und Dozenten-Anwendung geschlossen? KNX Virtual starten, Testprojekt sichtbar? | «Büro» vorhanden; sonst KNX-Teil als **–** eintragen, weiter mit Block 6 | | | – | |
| K-2 | T4 | Befehl K-2 | ein Eintrag mit Port 3671 | | | – | |
| **IV-6** | Task-Manager | «Details» → `KV.exe` → Eigenschaften → «Details» | Version notiert. Installieren und Laden: siehe Frage OF-3 | | | Version in «Ist» | |
| K-3 | T2 | Dozenten-Anwendung starten (wie V-5) | Fenster erscheint | | | – | |
| K-4 | T3 | Befehle K-4; Mapping `C:\GA-Bilder\mehrteam_v3_team1.json` übernehmen | KNX und MQTT «● verbunden». Nach 1 Minute kein KNX: Bridge beenden, KNX Virtual neu starten, **einmal** wiederholen | | | – | |
| **BA-8** (KNX) | Dozent | in KNX Virtual «Büro» einmal schalten; Reiter «Zustände», Team 1 | «Bridge ● online»; «Büro Status» `ON` oder `OFF`, Quelle `live`, «Hinweis» leer | | | `BA-08_dozent_zustaende.png` | |
| **BA-11** (KNX) | Bridge | in KNX Virtual «Büro» schalten; Befehl BA-11; Reiter «KNX-Monitor» | je mindestens ein «← eingehend» und «→ ausgehend» mit «gesendet»; KNX «● verbunden» | | | `BA-11_bridge_knx_monitor.png` | |
| K-5 | alle | 1. Bridge beenden. 2. Dozenten-Anwendung schliessen. 3. KNX Virtual schliessen, **nichts speichern** | alles geschlossen | | | – | |

## 7. Block 6: Abschliessen

| ID | Vorbereitung | Aktion | Soll | Ist | Ergebnis | Nachweis | Bemerkung |
|---|---|---|---|---|---|---|---|
| A-1 | Anwendungen | Simulatoren gestoppt? Dozenten-Anwendung und Bridge schliessen | geschlossen | | | – | |
| A-2 | T1 | `Strg` + `C` | Broker beendet | | | – | |
| A-3 | Windows | Skalierung auf den Wert aus V-3; Befehl A-3 unten | gleicher Wert wie V-3 | | | `skalierung_nachher.txt` | |
| A-4 | T4 | Befehl A-4 unten | Prüfsumme `F24B546C…C1B4B2`; keine Zeile «python» oder «mosquitto» | | | – | |
| A-5 | Aufnahmen | alle durchsehen; unbrauchbare wiederholen (MN-1) | S4: 27, OA-4: 4, BA: 12; nichts Persönliches sichtbar | | | – | |
| A-6 | dieser Plan | Kapitel 8 ausfüllen, Claude Code melden | Claude überträgt in Formular und Protokolle | | | – | |
| A-7 | Windows | `C:\GA-Bilder\` löschen. Den Prüfordner **behalten**, bis Claude die Nachweise abgelegt hat | gelöscht | | | – | |

```powershell
# A-3
powershell -ExecutionPolicy Bypass -File "$s4\4_skalierung_anzeigen.ps1" > "$s4\aufnahmen\skalierung_nachher.txt"; Get-Content "$s4\aufnahmen\skalierung_nachher.txt"
# A-4
(Get-FileHash "config\test\KNX Virtual Schalter.knxproj").Hash; Get-Process python, mosquitto -ErrorAction SilentlyContinue
```

Zeigt A-3 noch einen alten Wert, gilt die Anzeige in den Windows-Einstellungen; der Wert kann sich erst nach dem
Abmelden ändern. Ein `python` in A-4 kann auch von VS Code stammen.

## 8. Ergebnis und Urteil

| Punkt | Ihr Eintrag |
|---|---|
| Datum, von – bis | |
| **S4:** bestanden / mit Befund / nicht bestanden | |
| **OA-4 B1:** bestanden / nicht bestanden / nicht auslösbar (erledigt ja oder nein) | |
| **OA-4 G8:** bestanden / nicht bestanden | |
| **E-R-12:** Bridge-Schärfe annehmen / korrigieren lassen | |
| **BA:** freigegebene Aufnahmen | |
| **IV-9**, **IV-6** | |
| Offene oder fehlgeschlagene Zeilen (IDs) | |

**Damit AP11 abgenommen werden kann:** S4- und OA-4-Ergebnis, E-R-12 und der Entscheid zu B1 liegen vor; Claude Code
ordnet die Befunde Q-4, Q-8 und Q-13 ein. Wird Code geändert, folgen zwei neue Regressionen.

**Damit AP12 abgenommen werden kann:** alle zwölf Aufnahmen sind freigegeben und eingebunden (V-AP12-4), die S4-Befunde
in der Einschränkungsliste (V-AP12-3), und IV-9 ist angesehen (V-AP12-2).

## 9. Installationsprüfungen: was geht wo?

| Wo | Nr. | Hinweis |
|---|---|---|
| erledigt | IV-3, IV-4 | keine Wiederholung |
| **dieser Rechner, dieser Termin** | IV-9 (Sichtprüfung), IV-6 (Version) | Block 4 und 5 |
| **weiterer Rechner** | IV-1, IV-2, IV-7, IV-8 (E1), IV-10 | IV-1 ohne Python, IV-7 ohne WebView2, IV-10 mit Windows 10, IV-8 mit KNX Virtual; IV-2 erst nach dem Push |
| **Schulnetz** | IV-5 | zweiter Rechner, Administratorrechte |

Alle ausser IV-3 und IV-4 sind vorerst **offen**. Die letzten beiden Zeilen verhindern die Abgabe nicht.

## 10. Offene Fragen

Diese Punkte sind in den Unterlagen nicht eindeutig. Sie blockieren den Termin nicht.

| Nr. | Frage | Vorgehen im Termin |
|---|---|---|
| OF-1 | Fenstergrösse der Aufnahmen BA: nicht festgelegt | normales, nicht maximiertes Fenster |
| OF-2 | Prüfliste D-150-min nennt bei der Vorlage «Bearbeiten»; diesen Knopf gibt es dort nicht | Anklicken öffnet den Editor |
| OF-3 | IV-6: Wie KNX Virtual installiert und das Projekt geladen wird, ist nirgends beschrieben. Laden über ETS bräuchte eine **Kopie** der Projektdatei und einen Moment ohne laufende Bridge | nur Version notieren; IV-6 bleibt teilweise offen |
| OF-4 | IV-9: Im echten Datenordner dieses Rechners gibt es keine `dozent.db` | Testdaten (Block 4); ob das genügt, entscheiden Sie bei der Abnahme |

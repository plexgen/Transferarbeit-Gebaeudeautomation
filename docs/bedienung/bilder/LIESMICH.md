# Bildschirmaufnahmen BA-1 bis BA-12: Aufnahmeaufträge

| | |
|---|---|
| **Stand** | 11.12.2026: Aufnahmeaufträge bereit, **noch keine Aufnahme erstellt** |
| **Zeitpunkt** | möglich ab sofort, am besten nach dem S4-Prüftermin und dem Entscheid E-R-12; AP11 hat keinen Code geändert |
| **Freigabe** | Sichtprüfung durch den Auftraggeber (MN-1), danach Einbinden in [dozent.md](../dozent.md) und [bridge.md](../bridge.md) |
| **Grundlage** | [AP12-Konzept](../../arbeitspakete/AP12_konzept_dokumentation.md), Kapitel 4 |

Die Aufnahmen der Nachweise (`docs/arbeitspakete/nachweise/`) werden hier nicht verwendet; sie zeigen ältere Stände oder
150 % Skalierung.

## 1. Regeln für alle Aufnahmen

| Punkt | Vorgabe |
|---|---|
| Skalierung | 100 %; nach dem Umstellen beide Anwendungen neu starten |
| Ausschnitt | nur das Anwendungsfenster (`Alt` + `Druck` oder Snipping Tool, Modus «Fenster») |
| Format | PNG, Dateiname wie in Kapitel 3 |
| Daten | Prüfumgebung `%LOCALAPPDATA%\Temp\transferarbeit_s4\`: Broker `127.0.0.1:1883`, Basis `B-TGA-23-T-a`, Vorlage «S4-Prüfvorlage», Teamkopien für Team 1, 2 und 3 |
| **Datenschutz** | keine Benutzernamen und keine persönlichen Pfade. Dateidialoge und die Rückfrage in BA-10 zeigen den **vollständigen Pfad**. Dateien deshalb vorher nach `C:\GA-Bilder\` kopieren und nur von dort öffnen |

Dateien, die vorher nach `C:\GA-Bilder\` gehören:

- `config\test\mehrteam_v3_team1.json` (Teamkopie Team 1; für BA-10 und BA-11)
- `config\test\mehrteam_v3_team2.json` (Teamkopie Team 2; für BA-4)

## 2. Ablauf

| Block | Aufnahmen | Aufbau |
|---|---|---|
| A ohne KNX | BA-1 bis BA-7, BA-9, BA-10, BA-12 | Skripte 1 bis 3 der Prüfumgebung; die Bridge zeigt KNX nicht verbunden |
| B mit KNX | BA-8, BA-11 | KNX Virtual mit dem Testprojekt; **eine** Bridge, **ein** Tunnel (G1) |

Vor Block B die Bridge aus Block A schliessen und eine eigene Einstellung erzeugen (im Projektordner):

```powershell
$py = "$env:USERPROFILE\venvs\transferarbeit\Scripts\python.exe"
$env:PYTHONPATH = "src"
$ordner = "$env:LOCALAPPDATA\Temp\transferarbeit_s4\bridge_knx"
& $py -B -m bridge --einrichten --team 1 --broker 127.0.0.1 --knx 127.0.0.1:3671 --konfig $ordner
& $py -B -m bridge.gui --team 1 --konfig $ordner
```

## 3. Aufnahmeaufträge

Abnahme je Bild: Alles unter «Muss zu sehen sein» ist lesbar, nichts Persönliches ist sichtbar, kein anderes Fenster
verdeckt den Inhalt.

### BA-1 – Mappings: Übersicht

| | |
|---|---|
| Datei | `BA-01_dozent_mappings_uebersicht.png` |
| Ziel | dozent.md 4.2 (ersetzt Abbildung 1) |
| Schritte | 1. Reiter «Mappings». 2. Links die «S4-Prüfvorlage» anklicken |
| Muss zu sehen sein | Liste «Vorlagen» mit Version und Anzahl; Tabelle «Teamkopien» mit Team 1 bis 10 und Status; rechts der Editor mit «VORLAGE»; alle vier Reiter |

### BA-2 – Mappings: Vorlage bearbeiten

| | |
|---|---|
| Datei | `BA-02_dozent_vorlage_bearbeiten.png` |
| Ziel | dozent.md 4.3 |
| Schritte | 1. «S4-Prüfvorlage» öffnen. 2. Bei einer Zuordnung mit Übersetzung «▸ n Werte» aufklappen. 3. Eine Bezeichnung ändern, **nicht** speichern. 4. Aufnahme. 5. «Verwerfen» |
| Muss zu sehen sein | «● geändert»; Zuordnungstabelle; aufgeklappte Wertpaare; «Prüfen», «Speichern», «Verwerfen» |

### BA-3 – Mappings: Vorlage zuweisen

| | |
|---|---|
| Datei | `BA-03_dozent_zuweisen_vorschau.png` |
| Ziel | dozent.md 4.5 |
| Schritte | 1. «S4-Prüfvorlage», «Zuweisen an Teams …». 2. Team 2 und Team 4 wählen, «Vorschau». 3. Aufnahme. 4. **Abbrechen** |
| Muss zu sehen sein | Schritt 2 mit Team 2 (bestehende Teamkopie wird ersetzt, Häkchen) und Team 4 (Teamkopie neu) |

### BA-4 – Mappings: Import einer Teamkopie

| | |
|---|---|
| Datei | `BA-04_dozent_import_vorschau.png` |
| Ziel | dozent.md 4.6 |
| Schritte | 1. Team 4 anklicken, «Importieren …». 2. `C:\GA-Bilder\mehrteam_v3_team2.json` wählen. 3. Aufnahme der Vorschau. 4. **Abbrechen** |
| Muss zu sehen sein | Ziel, Datei, Mapping, Anzahl Zuordnungen und das Häkchen «anderes Team» |
| Hinweis | Die Dateien `mehrteam_v3_*.json` sind Teamkopien. Links bei «Vorlagen» importiert, werden sie abgelehnt |

### BA-5 – Mappings: Teamkopie

| | |
|---|---|
| Datei | `BA-05_dozent_teamkopie.png` |
| Ziel | dozent.md 4.4 |
| Schritte | 1. In «Teamkopien» Team 3 anklicken |
| Muss zu sehen sein | «TEAMKOPIE», «Team 3», Infoblock mit Status «ohne Vorlage», Zuordnungen, Schaltflächen |

### BA-6 – Simulatoren

| | |
|---|---|
| Datei | `BA-06_dozent_simulatoren.png` |
| Ziel | dozent.md 3 und 5 (ersetzt Abbildung 2) |
| Schritte | 1. Reiter «Simulatoren». 2. Team 1 und Team 2 starten. 3. Warten, bis Team 1 «läuft» (etwa 20 s); dann Team 3 starten und sofort aufnehmen |
| Muss zu sehen sein | Broker-Formular; Tabelle **mit der Spalte «Aktionen»**; die Zustände «läuft», «startet …» und «gestoppt» |

### BA-7 – MQTT-Monitor

| | |
|---|---|
| Datei | `BA-07_dozent_mqtt_monitor.png` |
| Ziel | dozent.md 6.2 |
| Schritte | 1. Mindestens ein Simulator läuft. 2. Reiter «MQTT-Monitor». 3. «Pause». 4. Aufnahme |
| Muss zu sehen sein | Statusblock «verbunden seit …»; Zeilen mit Team und Art «Simulator»; möglichst eine Zeile «Online-Status» |

### BA-8 – Zustände (Block B)

| | |
|---|---|
| Datei | `BA-08_dozent_zustaende.png` |
| Ziel | dozent.md 7.2 |
| Schritte | 1. Bridge mit KNX verbunden, Mapping aus BA-10 übernommen. 2. In KNX Virtual «Büro» einmal schalten. 3. Reiter «Zustände», Team 1 |
| Muss zu sehen sein | «Bridge ● online»; «Büro Status» mit `ON` oder `OFF`, Quelle `live`, Spalte «Hinweis» leer |

### BA-9 – Bridge: Status und Zuordnungen

| | |
|---|---|
| Datei | `BA-09_bridge_zuordnungen.png` |
| Ziel | bridge.md 7.1 und 7.2 |
| Schritte | 1. Nach BA-10 «Ja» wählen. 2. Reiter «Zuordnungen», erste Zeile anklicken |
| Muss zu sehen sein | Statusbereich mit MQTT «● verbunden»; Tabelle; Detailbereich mit den vollständigen Topics |
| Hinweis | In Block A ist KNX nicht verbunden; das gehört in die Bildunterschrift |

### BA-10 – Bridge: Mapping-Datei übernehmen

| | |
|---|---|
| Datei | `BA-10_bridge_mapping_uebernehmen.png` |
| Ziel | bridge.md 7.3 |
| Schritte | 1. Reiter «Zuordnungen», «Mapping-Datei übernehmen …». 2. `C:\GA-Bilder\mehrteam_v3_team1.json` wählen. 3. Aufnahme der Rückfrage |
| Muss zu sehen sein | Rückfrage «Mapping-Datei übernehmen?» mit Team 1, Dateiname und dem **neutralen** Pfad |

### BA-11 – Bridge: KNX-Monitor (Block B)

| | |
|---|---|
| Datei | `BA-11_bridge_knx_monitor.png` |
| Ziel | bridge.md 7.4 |
| Schritte | 1. In KNX Virtual «Büro» schalten. 2. Einen Befehl über MQTT auslösen (unten). 3. Reiter «KNX-Monitor» |
| Muss zu sehen sein | mindestens ein Telegramm «← eingehend» und eines «→ ausgehend» mit «gesendet»; KNX «● verbunden» |

```powershell
& "$env:ProgramFiles\mosquitto\mosquitto_pub.exe" -h 127.0.0.1 -t "B-TGA-23-T-a/team1/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/set" -m ON
```

### BA-12 – Bridge: Diagnose

| | |
|---|---|
| Datei | `BA-12_bridge_diagnose.png` |
| Ziel | bridge.md 7.5 |
| Schritte | 1. Reiter «Diagnose» |
| Muss zu sehen sein | KNX-/MQTT-Zustand, Übersicht, Protokoll und Zähler |

## 4. Reihenfolge und Abschluss

1. Block A: BA-1, BA-2, BA-3, BA-4, BA-5, BA-6, BA-7, BA-10, BA-9, BA-12.
2. Block B: Mapping übernehmen, BA-8, BA-11.
3. Simulatoren stoppen, Anwendungen schliessen, Skalierung zurückstellen, `C:\GA-Bilder\` löschen.

## 5. Stand

| Nr. | Aufnahme | Sichtprüfung (MN-1) | Eingebunden |
|---|---|---|---|
| BA-1 | offen | offen | nein |
| BA-2 | offen | offen | nein |
| BA-3 | offen | offen | nein |
| BA-4 | offen | offen | nein |
| BA-5 | offen | offen | nein |
| BA-6 | offen | offen | nein |
| BA-7 | offen | offen | nein |
| BA-8 | offen | offen | nein |
| BA-9 | offen | offen | nein |
| BA-10 | offen | offen | nein |
| BA-11 | offen | offen | nein |
| BA-12 | offen | offen | nein |

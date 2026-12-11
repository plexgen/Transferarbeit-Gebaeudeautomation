# Prüfliste S4 und OA-4

| | |
|---|---|
| **Stand** | 11.12.2026, bereit; Prüftermin vom Auftraggeber **verschoben**; **noch nichts manuell geprüft** |
| **Wer** | Der Auftraggeber bedient und bewertet. Claude Code kann begleiten und trägt die Ergebnisse nach |
| **Dauer** | etwa 1 bis 1,5 Stunden |
| **Material** | Prüfumgebung `%LOCALAPPDATA%\Temp\transferarbeit_s4\`; Formular [rueckmeldung_vorlage.md](rueckmeldung_vorlage.md) (dort als `Rueckmeldung_S4_OA4.md`) |
| **Nicht nötig** | KNX Virtual und ETS; beide bleiben geschlossen |

## 1. Vorbereiten

| ☐ | Schritt | Erwartet |
|---|---|---|
| ☐ V1 | Eigene Dozenten-Anwendung, alle Bridges und KNX Virtual schliessen | keine Fenster dieser Programme offen |
| ☐ V2 | Im Prüfordner `4_skalierung_anzeigen.ps1` starten, Ausgabe als `skalierung_vorher.txt` in den Ordner `aufnahmen\` speichern | Ausgangswert notiert (am 09.12.2026: 150 %) |
| ☐ V3 | Ordner `C:\GA-Bilder\` anlegen, `config\test\mehrteam_v3_team1.json` hineinkopieren | Datei vorhanden. Der Dateidialog zeigt so keinen persönlichen Pfad |
| ☐ V4 | Drei PowerShell-Fenster: `1_broker_starten.ps1`, `2_dozent_starten.ps1`, `3_bridge_starten.ps1` | Broker läuft; beide Anwendungsfenster erscheinen |
| ☐ V5 | Bridge: «Mapping-Datei übernehmen …» → `C:\GA-Bilder\mehrteam_v3_team1.json` → bestätigen | 2 Zuordnungen für Team 1. KNX bleibt getrennt; das ist richtig |

Führt PowerShell ein Skript nicht aus: `powershell -ExecutionPolicy Bypass -File <Skript>`.

## 2. Prüfpunkte für jede Zelle

| Nr. | Frage | Bestanden, wenn |
|---|---|---|
| P1 | Text abgeschnitten? | jede Beschriftung ist ganz lesbar oder über einen Bildlauf erreichbar |
| P2 | Überlappen sich Elemente? | nein |
| P3 | Fehlt Inhalt ohne Bildlaufleiste? | nein |
| P4 | Alle Knöpfe erreichbar? | jeder Knopf lässt sich anklicken |
| P5 | Schrift lesbar und scharf? | lesbar = bestanden; lesbar, aber unscharf = **bestanden mit Befund** |
| P6 | Statuszeile bzw. Statusbereich sichtbar? | ja |
| P7 | Fenster ganz auf dem Bildschirm, Titelleiste erreichbar? | ja |

## 3. Prüfzellen

Reihenfolge **150 → 125 → 100 → 150 %**. Nach jedem Umstellen **beide Anwendungen schliessen und neu starten**. Der
Broker kann weiterlaufen. Verlangt Windows eine Abmeldung, abmelden und ab V4 neu beginnen.

«Mindestgrösse»: Fenster wiederherstellen und an der unteren rechten Ecke verkleinern, bis es nicht weiter geht.

### 3.1 Skalierung 150 %

| ☐ | Zelle | Schritte | Erwartet | Aufnahmen |
|---|---|---|---|---|
| ☐ | D-150-max | Dozent maximiert; nacheinander «Mappings» (Vorlage «S4-Prüfvorlage» auswählen), «Simulatoren», «MQTT-Monitor», «Zustände» | P1–P6 ohne Befund | `S4_D_150_max_mappings.png`, `…_simulatoren.png`, `…_monitor.png`, `…_zustaende.png` |
| ☐ | D-150-std | Dozent wiederherstellen (nicht maximiert); alle Reiter ansehen | P1–P7 | `S4_D_150_std_mappings.png` |
| ☐ | D-150-min | Dozent auf Mindestgrösse; alle Reiter. Dazu: S4-Prüfvorlage → «Bearbeiten», ansehen, **abbrechen**; «Zuweisen an Teams …», ansehen, **abbrechen** | P1–P7; Editor und Zuweisen-Ansicht ganz bedienbar | `S4_D_150_min_mappings.png`, `…_simulatoren.png`, `…_monitor.png`, `…_zustaende.png`, `…_editor.png` |
| ☐ | **OA-4 B1** | Dozent auf Mindestgrösse, «Simulatoren»; unter der Tabelle nach rechts rollen | Spalte «Aktionen» erreichbar, alle Knöpfe bedienbar; erscheint eine waagrechte Bildlaufleiste, bewegen sich Seitenkopf und Broker-Formular nicht mit. **Voraussichtlich erscheint keine** (Kapitel 4a) | `OA4_B1_links.png`, `OA4_B1_rechts.png` |
| ☐ | **OA-4 G8** | Ablauf in Kapitel 4 | «Start» sofort und durchgehend deaktiviert; ein Simulator | `OA4_G8_startet.png`, `OA4_G8_laeuft.png` |
| ☐ | B-150-std | Bridge in Startgrösse; Statusbereich, «Zuordnungen», «KNX-Monitor», «Diagnose» | P1–P7; Schrift voraussichtlich unscharf | `S4_B_150_std_zuordnungen.png`, `…_monitor.png`, `…_diagnose.png` |
| ☐ | B-150-min | Bridge auf Mindestgrösse; alle Reiter | P1–P7 | `S4_B_150_min_zuordnungen.png`, `…_monitor.png`, `…_diagnose.png` |
| ☐ | B-150-max | Bridge maximiert; «Zuordnungen» | Tabelle nutzt die Fläche, nichts verschoben | `S4_B_150_max_zuordnungen.png` |
| ☐ | B-150-dlg | Bridge: «Mapping-Datei übernehmen …» → nach `C:\GA-Bilder\` wechseln → Aufnahme → **Abbrechen** | Dialog ganz sichtbar; nach dem Abbrechen unveränderte Zuordnungen | `S4_B_150_dlg.png` |

### 3.2 Skalierung 125 %

| ☐ | Zelle | Schritte | Erwartet | Aufnahmen |
|---|---|---|---|---|
| ☐ | D-125-max | Dozent maximiert; alle Reiter | P1–P6 | `S4_D_125_max_mappings.png` |
| ☐ | D-125-min | Dozent auf Mindestgrösse; alle Reiter | P1–P7 | `S4_D_125_min_simulatoren.png` |
| ☐ | B-125-std | Bridge in Startgrösse; alle Reiter | P1–P7 | `S4_B_125_std_zuordnungen.png` |
| ☐ | B-125-min | Bridge auf Mindestgrösse; alle Reiter | P1–P7 | `S4_B_125_min_zuordnungen.png` |

### 3.3 Skalierung 100 %

| ☐ | Zelle | Schritte | Erwartet | Aufnahmen |
|---|---|---|---|---|
| ☐ | D-100-max | Dozent maximiert; alle Reiter | P1–P6 | `S4_D_100_max_mappings.png` |
| ☐ | D-100-min | Dozent auf Mindestgrösse; alle Reiter. Dazu «Importieren …» neben «Neu», nach `C:\GA-Bilder\` wechseln, **abbrechen** | P1–P7; Dialog ganz sichtbar, nichts importiert | `S4_D_100_min_simulatoren.png`, `S4_D_100_import.png` |
| ☐ | B-100-std | Bridge in Startgrösse; alle Reiter | P1–P7; Schrift scharf | `S4_B_100_std_zuordnungen.png` |
| ☐ | B-100-min | Bridge auf Mindestgrösse; alle Reiter | P1–P7 | `S4_B_100_min_zuordnungen.png` |

175 % ist freiwillig: beide Anwendungen auf Mindestgrösse, Aufnahmen `S4_D_175_min_simulatoren.png` und
`S4_B_175_min_zuordnungen.png`.

## 4. OA-4 G8: Knopfzustand beim Doppelstart

| ☐ | Schritt | Erwartet |
|---|---|---|
| ☐ | 1. Reiter «Simulatoren»: Broker `127.0.0.1`, Port `1883`, Basis `B-TGA-23-T-a` prüfen | «Start» bei Team 1 anklickbar |
| ☐ | 2. Bei Team 1 «Start» klicken | Zustand «startet …»; «Start» **sofort** grau, «Stopp» anklickbar. Aufnahme |
| ☐ | 3. Während «startet …» mehrmals auf «Start» klicken | keine Wirkung |
| ☐ | 4. Warten (bis etwa 20 s, bekanntes Verhalten OA-3), bei «läuft» nochmals auf «Start» klicken | keine Wirkung; «Start» bleibt grau; Neustarts unverändert. Aufnahme |
| ☐ | 5. In einem weiteren PowerShell-Fenster den Befehl unten ausführen | **genau eine** Zeile «New client connected … as ga-t1-sim-…» |
| ☐ | 6. «Stopp» klicken | «gestoppt»; «Start» wieder anklickbar |

```powershell
Select-String -Path "$env:LOCALAPPDATA\Temp\transferarbeit_s4\mosquitto_s4.log" -Pattern "New client connected.*ga-t1-sim"
```

- Die Simulatortabelle hat keine Spalte «PID». Massgebend ist deshalb das Broker-Protokoll.
- Im Task-Manager können zu **einem** Simulator zwei `python.exe` erscheinen (Startprogramm der virtuellen Umgebung und
  eigentlicher Prozess). Das ist kein Doppelstart.
- Wurde Team 1 vor diesem Test schon einmal gestartet, steht auch jene Verbindung im Protokoll. Dann die Zeilen vor und
  nach Schritt 2 vergleichen.

## 4a. Hinweise aus der automatisierten Vorprüfung (11.12.2026)

Einzelheiten: [AP11-Protokoll](../../AP11_qualitaetssicherung.md), Kapitel 6. Die Vorprüfung ersetzt keine Prüfzelle.

- **OA-4 B1:** Die Mindestgrösse gilt in logischen Pixeln und ist deshalb bei jeder Skalierung gleich gross. Die Tabelle
  passte im Test vollständig hinein; die Bildlaufleiste erschien erst bei künstlicher Verengung und funktionierte dann.
  - Erscheint keine Bildlaufleiste: im Formular «**nicht auslösbar**, alle Spalten sichtbar» eintragen.
  - **Stand B1 (Auftraggeber, 11.12.2026): vorläufig offen.** «In der automatischen Vorprüfung kein Fehler reproduziert; manuelle Sichtprüfung bei der vorgesehenen Skalierung ausstehend.»
  - Ob B1 bei «nicht auslösbar» erledigt ist, entscheidet der Auftraggeber nach der Sichtprüfung. Das ursprüngliche Kriterium (AP5.2 Kapitel 8a)
    verlangt eine sichtbare Bildlaufleiste.
- **Bridge, Mindestgrösse:** Die Zuordnungstabelle ist dort nur wenige Zeilen hoch. Bei sehr langen Fehlermeldungen
  verschwindet sie fast ganz. Bitte beurteilen, ob das im Unterricht stört.
- **Bridge, Startgrösse:** Auf dem Testbildschirm passt sie. Auf einem Full-HD-Bildschirm mit 125 % oder mehr ist sie
  rechnerisch zu hoch; das lässt sich hier nicht prüfen.

## 5. Abschliessen

| ☐ | Schritt |
|---|---|
| ☐ A1 | Skalierung auf den Ausgangswert zurückstellen; `4_skalierung_anzeigen.ps1` nochmals, Ausgabe als `skalierung_nachher.txt` speichern |
| ☐ A2 | Alle Simulatoren stoppen, beide Anwendungen schliessen, Broker mit `Strg` + `C` beenden |
| ☐ A3 | Aufnahmen durchsehen: keine Benutzernamen, persönlichen Pfade oder fremden Fenster |
| ☐ A4 | Formular ausfüllen und Claude Code melden. Ablage im Projekt erst danach ([LIESMICH.md](LIESMICH.md)) |

## 6. Umgang mit Abweichungen

| Fall | Was tun |
|---|---|
| Darstellung fehlerhaft, aber bedienbar | Aufnahme, Prüfpunkt und Beobachtung notieren, **bestanden mit Befund**, weiterprüfen |
| Bedienelement nicht erreichbar | Aufnahme, **nicht bestanden**, weiterprüfen |
| Anwendung startet nicht oder stürzt ab | Meldung im PowerShell-Fenster kopieren; einmal neu starten. Tritt es wieder auf: Zelle **nicht bestanden**, mit der anderen Anwendung weiterfahren |
| Zweiter Simulator, unerwartete Verbindung oder Datenverlust | **Prüfung abbrechen**, nichts schliessen ausser dem Broker, melden |
| Broker-Skript meldet «Port 1883 ist bereits belegt» | vorhandenen Mosquitto beenden, dann neu starten |
| Skalierung lässt sich nicht umstellen | Zellen als **nicht geprüft** notieren |

- Während des Termins wird nichts korrigiert, auch keine Einstellung.
- Claude Code ordnet die Befunde danach einer Fehlerklasse zu
  ([AP11-Konzept](../../AP11_konzept_qualitaetssicherung.md), Kapitel 2) und legt sie vor.
- Eine Zelle ohne Eintrag gilt als **nicht geprüft**, nie als bestanden.

## 7. Wann ist es bestanden?

| Kriterium | Zellen | Bestanden, wenn |
|---|---|---|
| V-S4-1 | alle D-Zellen | P1–P4 und P6 ohne «nicht bestanden» |
| V-S4-2 | alle B-Zellen | wie V-S4-1 |
| V-S4-3 | alle min-Zellen | P7 bestanden |
| V-S4-4 | alle Zellen | P5 bestanden oder Ihr Urteil «unscharf, aber annehmbar» liegt vor (E-R-12) |
| V-S4-5 | B-150-dlg, D-100-min, D-150-min | Dialoge ganz sichtbar und bedienbar |
| V-OA4-B1 | OA-4 B1 | wie Kapitel 3.1; bei «nicht auslösbar» entscheidet der Auftraggeber (Kapitel 4a) |
| V-OA4-G8 | OA-4 G8 | alle sechs Schritte wie erwartet |

**S4 erfüllt:** V-S4-1 bis V-S4-5 bestanden, auch mit Befund. **OA-4 erledigt:** B1 und G8 bestanden.

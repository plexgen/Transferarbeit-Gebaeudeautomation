# AP14 – Statusanzeige der Dozenten-Anwendung: Protokoll

| Merkmal | Inhalt |
|---|---|
| Stand | 31.12.2026 |
| Status | **abgenommen mit Einschränkungen am 31.12.2026** (Entscheid des Auftraggebers, Kapitel 11); `.gitattributes`, README, `CLAUDE.md`, Commit, Push und Tag nicht freigegeben |
| Einordnung | zusätzliches Kann-Ziel nach v1.0.0 (F-9). Gesamtschlussabnahme, Umfang der Transferarbeit und Release v1.0.0 bleiben unverändert |
| Auftrag | «AP14 – Statusfenster für die Dozenten-Anwendung: Umsetzung mit Freigabe» (31.12.2026) |
| Konzept | [AP14_konzept_statusanzeige.md](AP14_konzept_statusanzeige.md) (Abschnitt 0: Entscheide O-1 bis O-16) |
| Entscheid | E38 im [Entscheidungsprotokoll](../architektur/entscheidungsprotokoll.md) |
| Nachweise | [nachweise/AP14/](nachweise/AP14/LIESMICH.md) |
| Grundlage | `main` = `524f6fb` (nach v1.0.0); Python 3.14.10, pywebview 6.2.1, paho-mqtt 2.2.0, PyInstaller 6.22.3 |

## 1. Ergebnis in Kürze

- Neuer Knopf **«Statusanzeige öffnen»** in der Dozenten-Anwendung. Er öffnet ein zweites pywebview-Fenster im
  selben Prozess (Variante A) mit Kacheln je Team: Messwerte mit Balken, LEDs, Meldung des Simulators, getrennt
  gekennzeichnete «Einstufung durch die Anzeige» (CO₂, pH), Datenstände (veraltet nach 15 s, vor Unterbruch,
  gespeichert, keine Verbindung), KNX-Rückmeldungen über die Bridge, Detailansicht je Team.
- **Nur lesend:** eigene Lese-API mit genau einer Methode, dieselbe MQTT-Verbindung (`ga-dz-…`), keine
  Veröffentlichung (offline mit gefälschtem Client und real im Broker-Log belegt).
- Alle Prüfungen bestanden. Massgebliche Endrunde: SA-3 zweimal je **1533** Tests OK, GUI-Selbsttest **103/103**,
  Selbsttest des Statusfensters **35/35**, Realtests **14/14** (R-1, R-3, R-4, R-5) und **7/7** (R-2 mit KNX
  Virtual), EXE-Prüfung **15/15** (X-1 bis X-6).
- Während der Prüfung gefunden und behoben: **B-1** Last durch den Puls (Entscheid O-16: Puls entfernt), **B-2**
  F3-Paar in der Bridge-Darstellung, **B-3** Layout-Überlauf. Offen als Befund: **B-4** Barrierefreiheit
  (UI Automation sieht den Kachelinhalt nicht).

## 2. Entscheide und Freigaben

| Nr. | Inhalt | Quelle |
|---|---|---|
| F-1 bis F-10 | Arbeitsvorschlag Fassung 2 (Einheiten, Bereiche, 15 s, Ableitungen, keine Steuerbefehle, Design, Teamauswahl, EXE, Kann-Ziel, Ablage Machbarkeitsskript) | Konzept 0 und 1–12 |
| O-1, O-2 | Teamauswahl; DPT 5.003 «Winkel» ohne Gradzeichen | Auftrag 31.12.2026 |
| O-9, O-10, O-12 | EXE mit Simulatoren und lokalem Broker (KNX nur Python-Bridge); Detailansicht aufnehmen; Last nur messen | Rückfragen 31.12.2026 |
| AP14.7 | Knopf, Aufruf in `app.js`, `DozentenApi.statusfenster_oeffnen`; je ein Name in `OEFFENTLICH` (`tests/dozent/test_api.py`) und in `test_s12_api_namen_existieren` (`tests/dozent/test_app.py`) | Rückfrage 31.12.2026 (Stopp-Regel: bestehende Tests betroffen) |
| **O-16** | **Puls der Störungskachel entfernen** (nach B-1) | Rückfrage 31.12.2026 (Stopp-Regel: Konzeptänderung) |
| O-11, O-15 | Budget: keine Umrechnung, Bearbeitungszeiten separat ausgewiesen; Abnahme mit Einschränkungen | Entscheid 31.12.2026 (Kapitel 11) |
| offen | O-6 Pflichtliste `scripts/exe_bauen.py` (nicht nötig, unverändert), O-7 `.gitattributes` für `nachweise/AP14`, O-8 README und `CLAUDE.md`, O-14 Commit/Push/Tag (alle nicht freigegeben) | Kapitel 11 |

## 3. Geänderte und neue Dateien

**Neu**

| Datei | Inhalt |
|---|---|
| `src/dozent/statusanzeige.py` | Statusmodell (Bereiche, Balken, LEDs, Alarmstufen, Ableitungen, Datenstände, Bridge-Darstellung, Teamauswahl), `StatusApi`, Fensterverwaltung `Statusfenster` |
| `src/web/statusanzeige.html`, `.js`, `.css` | Oberfläche des Statusfensters |
| `tests/dozent/test_ap14_monitor.py`, `test_ap14_aufbereitung.py`, `test_ap14_api.py`, `test_ap14_fenster.py` | 70 Offline-Tests |
| `tests/dozent/statusanzeige_selbsttest.py` | halbautomatischer Selbsttest (35 Prüfungen) |
| `tests/pywebview_test/ap14_zweites_fenster.py` | Machbarkeitstest AP14.1 (F-10) |
| `docs/arbeitspakete/AP14_konzept_statusanzeige.md`, `AP14_statusanzeige.md` | Konzept und dieses Protokoll |
| `docs/arbeitspakete/nachweise/AP14/` | Nachweise (132 Dateien, ohne `LIESMICH.md`, `BILDER.md`, `SHA256SUMS.txt`) |

**Geändert**

| Datei | Änderung |
|---|---|
| `src/dozent/monitor.py` | Simulator-Ablage (17 Pfade, Online-Status), Sitzungs- und Wiederverbindungsregeln, `statusanzeige_momentaufnahme()`; bestehende Ablagen unverändert |
| `src/dozent/api.py` | `statusfenster_oeffnen`, `_statusanzeige_setzen`; `_mit_abgleich` leert zusätzlich den Mapping-Zwischenspeicher der Statusanzeige |
| `src/dozent/app.py` | `statusanzeige_einrichten`, Aufruf in `_ausfuehren` nach `fenster_erstellen` (dieses unverändert) |
| `src/web/index.html`, `src/web/app.js` | Knopf und Aufruf |
| `tests/dozent/test_api.py`, `tests/dozent/test_app.py` | je ein erwarteter Name (freigegeben, AP14.7) |
| `docs/architektur/entscheidungsprotokoll.md` | E38 |
| `docs/architektur/gesamtarchitektur.md` | Stand, Kapitel 1.2, neues 1.5, 5.1, 5.2 |
| `docs/bedienung/dozent.md` | neues Kapitel 7a, Hinweis und Inhaltsverzeichnis |
| `docs/bedienung/einschraenkungen.md` | Stand, neues Kapitel 9 |
| `tests/LIESMICH.md` | Stand, Abschnitte 2 und 3.2 |

**Nicht geändert:** `README.md`, `CLAUDE.md` (O-8), `.gitattributes`, `.gitignore` (O-7), `scripts/exe_bauen.py`
(O-6), `original/`, `bewertung/`, `docs/planung/`, ETS-Projekt, KNX-/MQTT-Infrastruktur, Dienste, Firewall. Die
Arbeitskopie enthielt schon vor AP14 nicht committete Änderungen anderer Dateien (u. a. in `docs/planung/` und
`.gitignore`); sie wurden nicht berührt.

## 4. Ablauf

### 4.1 AP14.0 Konzept

Arbeitsvorschlag Fassung 2 unverändert als Konzept übernommen, ergänzt um Abschnitt 0 (Entscheide). Technische
Festlegung: Die Fensterverwaltung wird erst nach `fenster_erstellen` eingehängt und nur bei einem echten
`webview.Window`; so bleiben die bestehenden Tests, die `create_window` genau prüfen, unverändert. Vor AP14.7 wurde
angehalten, weil vier bestehende Tests betroffen gewesen wären; freigegeben wurde die Erweiterung von genau zwei
Namensmengen.

### 4.2 AP14.1 Machbarkeit (vor der Umsetzung)

`tests/pywebview_test/ap14_zweites_fenster.py` mit echten Fenstern und automatisch beantworteter Schliessrückfrage:

| Prüfung | Ergebnis |
|---|---|
| P-1 Fenster aus einem API-Thread nach `start()` | bestanden |
| S-4a/b zweite Seite, selber lokaler Server | bestanden |
| S-3a–c JS-API je Fenster getrennt (Statusfenster sieht nur seine Methode) | bestanden |
| L-1 bis L-6 Lebenszyklus (Öffnen, Mehrfachöffnen, Schliessen, Rückfrage Abbrechen/OK, Mitschliessen, Rückkehr von `start()` 0,75 bzw. 1,17 s) | bestanden |
| Gegenprobe ohne Mitschliessen (P-2) | bestätigt: ohne Massnahme bleibt das Statusfenster offen und `start()` kehrt nicht zurück |

Ergebnis: drei Läufe 12/12, Gegenprobe 11/11. Ausweichlösung L-9 nicht nötig. Nicht nachgewiesen: ob
`restore()`/`show()` ein verdecktes Fenster in den Vordergrund holt.

### 4.3 AP14.2 bis AP14.7 Umsetzung

Umsetzung nach Konzept 4 und 5 (Dateien in Kapitel 3). Danach `tests/dozent` mit den bestehenden Tests: 315 OK.

## 5. Tests und Ergebnisse

### 5.1 Neue Offline-Tests (AP14.2 bis AP14.7)

70 Tests in vier Dateien (Aufbau in `tests/LIESMICH.md` 3.2), alle bestanden. Erster Lauf 69 Tests; der 70. Test
(`test_a8_f3_paar_auf_demselben_topic`) kam mit der Behebung B-2 hinzu. `test_f5_hinweise_und_kennzeichnungen`
prüft seit O-16, dass die CSS keine Animation enthält.

### 5.2 Regression (K-17, K-18)

| Lauf | Ergebnis |
|---|---|
| Vorlauf (18:12–18:21, vor B-1 bis B-3) | SA-3 zweimal: grundlagen 312, bridge 539, gui 146, dozent 384, simulator 36, editor 115 = je **1532 OK**; GUI-Selbsttest **103/103** |
| **Endlauf** (18:52–19:01, nach allen Änderungen) | SA-3 zweimal: dozent 385, übrige wie oben = je **1533 OK**; GUI-Selbsttest **103/103** |

Bezug: 1463 Tests laut `CLAUDE.md` plus 70 AP14-Tests = 1533. Die bestehenden Tests sind bis auf die zwei
freigegebenen Namen unverändert.

### 5.3 Selbsttest des Statusfensters (M-1, M-3, M-5, M-6)

`tests/dozent/statusanzeige_selbsttest.py`, echte Dozenten-Anwendung, nachgebildeter Paho-Client:

| Lauf | Ergebnis |
|---|---|
| 1 | 34/35: SF10c nicht bestanden – **Testfehler W-1** (Erwartung 2 Kacheln; nach O-1 bleiben die Teams 3–10 mit Daten richtigerweise sichtbar). Erwartung korrigiert |
| 2 | 35/35 (nach B-3) |
| 3 | 35/35 (nach B-1) |
| **Endlauf** | **35/35** |

Geprüft u. a.: Knopf, Mehrfachöffnen, getrennte API, 2/4/10 Teams mit den Dichten, Störung/Grenzwert/Hinweis,
abgeleitete CO₂-Einstufung, O-1-Hinweis, HTML-artige Nutzlast nur als Text, Detailansicht (Klick, Enter, Esc,
Fokus), veraltet nach 15 s (Team 1 «veraltet – letzte vor 18 s», Team 2 aktuell), Unterbruch und Wiederverbindung,
Schliessen und erneutes Öffnen, Schliessrückfrage «Abbrechen» und «OK», Mitschliessen, Rückkehr von `start()`
(0,86 s), kein `publish`, Datenbank während der Anzeige unverändert. Messung: bei 10 Teams sind auf 1600 × 900
Pixeln 4 von 10 Kacheln ohne Bildlauf vollständig sichtbar.

### 5.4 Reale Integrationstests (R-1 bis R-5)

| Nr. | Ergebnis (Endlauf bzw. `knx2`) |
|---|---|
| R-1 | bestanden: 3 Simulatoren aus der Dozenten-Anwendung, alle 17 Werte je Team aktuell, Simulator online; Broker-Log: eine Client-ID `ga-dz-…`, **0** PUBLISH von ihr |
| R-2 | **bestanden (7/7, Lauf `knx2`)**: eine Bridge an KNX Virtual (G1), «KNX verbunden» laut `bridge.log`, Statusfenster «Bridge (MQTT-Verbindung): online»; Stimulus EIN/AUS vom Testclient → «Büro Status» als LED EIN bzw. AUS «✓ bestätigt»; Bridge regulär beendet (Exit-Code 0) → «offline» und «Bridge offline»; 0 PUBLISH der Dozenten-Anwendung. **Nicht geprüft:** Neustart der Bridge (zuerst «nicht bestätigt», dann «bestätigt») |
| R-3 | bestanden: Filterstörung real (Startwert `betriebsstunden` 48), Kachel Team 3 als Störung, Text wörtlich, Sammelzeile |
| R-4 | bestanden: Broker gestoppt → Band und «Keine Verbindung» nach 1,0 s; Broker neu → Band weg nach 0,4 s, «vor dem Unterbruch» sichtbar, alle Teams nach 4,5 s wieder aktuell (K-16: ≤ 2 s bzw. ≤ 10 s); Bridge-Teil von K-16 nicht real geprüft |
| R-5 | bestanden: 10 Simulatoren, alle Kacheln aktuell; Lastmessung siehe unten; 0 PUBLISH |

Lauf 1 der Realtests: 13/14 mit **Werkzeugfehler W-2** (die PowerShell-Abfrage des Werkzeugs galt als
Restprozess) und dem Messbefund B-1. Lauf `knx1` von R-2: 3/7 wegen **B-2** und **Werkzeugfehler W-3**
(Suchtext mit Leerzeichen).

**Lastmessung K-20 (nur gemessen, nicht bewertet, O-12)** – 60 s je Zustand, `Win32_Process`, Endlauf, eine
Störung aktiv (Team 3):

| Prozessgruppe | Statusfenster offen | Statusfenster geschlossen |
|---|---:|---:|
| Python-Prozess der Dozenten-Anwendung | 1,08 s CPU = 1,8 % eines Kerns; 139 MB | 0,70 s = 1,2 %; 140 MB |
| WebView2 (beide Fenster) | 1,27 s = 2,1 %; 619 MB (7 Prozesse) | 0,19 s = 0,3 %; 375 MB (6 Prozesse) |
| 10 Simulatoren (20 Python-Prozesse) | 0,22 s = 0,4 %; 367 MB | 0,14 s = 0,2 %; 367 MB |

Zum Vergleich AP9 P8: Simulator-Interpreter 0,63 % eines Kerns; WebView2 wurde in AP9 nicht gemessen.
Messung auf einem Rechner, Einzelmessung.

### 5.5 EXE-Build und EXE-Prüfung (X-1 bis X-6, K-19)

Build `scripts/exe_bauen.py --nur dozent` nach `%LOCALAPPDATA%\Temp\transferarbeit_exe_ap14` (ausserhalb von OneDrive
und Repository): Exit-Code 0, 11,8 s, 70 Dateien, 37,7 MB, keine fehlenden Pflichtdateien, 0 eingebettete
Entwicklungspfade. `dozent.exe` SHA-256 `03fd1deb55a7a5f9a9e5e7247494fa9b908aace2ab894e6440607209efa9f6b5`.

| Nr. | Ergebnis (Lauf 4) |
|---|---|
| X-1 | bestanden: Pflichtdateien inkl. `_internal/web/statusanzeige.html`, `.js`, `.css`; eingebettete Webdateien gleich wie `src/web` (Prüfsummen) |
| X-2 | bestanden: EXE startet, zwei Simulatoren aus der EXE, Knopf über UI Automation, Statusfenster zeigt Daten (Aufnahme; UIA: beide Teams, «verbunden», 20 Balken), 0 PUBLISH der EXE |
| X-3 | bestanden: Mehrfachöffnen ein Fenster; Statusfenster schliessen, Hauptfenster läuft; erneut öffnen; Hauptfenster schliessen mit Rückfrage «OK» |
| X-4 | bestanden: Exit-Code 0, keine verbliebene `dozent.exe` (Simulatoren beendet) |
| X-5 | bestanden: AP10-Prüfung (Phasen vorbereiten, simulator, dozent) mit der neuen EXE, Exit-Code 0 |
| X-6 | bestanden: Prüfsummen aller 70 Dateien in `nachweise/AP14/exe/lauf4/SHA256_dist_dozent.txt` |

Läufe 1–3: **Werkzeugfehler W-4** (UIA-Bedingung zu eng, danach falsch gezählte Balkenbereiche) und **W-5**
(AP10-Werkzeug im Unterprozess mit cp1252-Ausgabe). Die EXE selbst war in allen Läufen gleich. Eine Bridge-EXE
wurde nicht gebaut und nicht geprüft (AP14 ändert die Bridge nicht).

## 6. Befunde und Behebungen

| Nr. | Befund | Ursache | Behandlung |
|---|---|---|---|
| **B-1** | Mit offenem Statusfenster und einer Störung belegte WebView2 dauerhaft 67–78 % eines Kerns (R-5 Lauf 1: 47,5 s CPU in 60,5 s) | CSS-Puls (`box-shadow`-Animation) der Störungskachel; Diagnose: ohne Störung 3,3 %, Störung ohne Animation 2,3 %, Puls ohne Neuaufbau 74 %, Puls nur über Deckkraft 34 % | angehalten und vorgelegt; **Entscheid O-16: Puls entfernen**; CSS, Test und Konzept angepasst; danach 2–3 % |
| **B-2** | Bei einem F3-Paar (Schalt- und Status-GA auf demselben Topic, z. B. `mehrteam_v3_team1.json`) zeigte die Kachel «noch kein Wert» | Die sendende Zuordnung entfernte den Ablageeintrag, bevor die meldende ihn las | in `_bridge_aufbereiten` behoben (erst lesen, dann entfernen); Test `test_a8_f3_paar_auf_demselben_topic` (beide Reihenfolgen); R-2 danach 7/7 |
| **B-3** | Statuszeile und Bridge-Zusatztexte ragten über den Kachelrand; «90Winkel» ohne Abstand | `white-space: nowrap`, zu schmale dritte Spalte | CSS angepasst (Umbruch, Spalte 6–12 rem, Abstand) |
| **B-4** | UI Automation (und damit Bildschirmleser) sieht von jeder Kachel nur «Team n – Detailansicht öffnen» und die Balkenbereiche | Kachel als `role="button"` mit eigenem `aria-label` | **offen, nicht beurteilt** (Gestaltungsfrage); in `einschraenkungen.md` AP14-3 |

Werkzeug- und Testfehler W-1 bis W-5 (Kapitel 5) betrafen nur Prüfwerkzeuge bzw. die Erwartung eines Tests; sie
sind behoben, die fehlerhaften Läufe sind archiviert.

**Vorkommnis:** Beim Prüfen der Änderung am Entscheidungsprotokoll wurde einmal `git diff --stat` ausgeführt (nur
lesend, Ergebnis 25 Einfügungen, 2 Löschungen). Das widersprach der Vorgabe «Keine Git-Aktionen durchführen». Danach
wurde kein Git-Befehl mehr ausgeführt; kein `add`, `commit`, `push` oder Tag.

## 7. Abnahmekriterien K-01 bis K-20

| Nr. | Ergebnis | Beleg |
|---|---|---|
| K-01 | erfüllt | `test_ap14_monitor` M1, R-1 |
| K-02 | erfüllt | M2, `test_ap14_api` |
| K-03 | erfüllt | A1 (alle Kombinationen, PV über 24 h, Zufallsläufe) |
| K-04 | erfüllt | A2, SF3 |
| K-05 | erfüllt | A3, SF3d, R-2 |
| K-06 | erfüllt | A4, SF3/SF5 |
| K-07 | erfüllt | A5 (alle Texte, auch aus dem echten Simulator), R-3 |
| K-08 | erfüllt | A6, SF4b |
| K-09 | erfüllt | A7, SF8, SF9, R-4 |
| K-10 | erfüllt | A8, P3, R-2 |
| K-11 | erfüllt | A8 `test_a8_kein_knx_status`, Hinweis in Fenster und Legende (F5) |
| K-12 | erfüllt | M7, A9, SF5, R-5 |
| K-13 | erfüllt | M9, P6, SF12a; Broker-Logs R-1, R-2, R-4, R-5, X-2f: 0 PUBLISH |
| K-14 | erfüllt | P5, SF2, AP14.1 S-3 |
| K-15 | erfüllt mit Einschränkung | F1–F3, SF1/SF10/SF11, AP14.1, X-3/X-4; «Simulatoren beendet» über die Prozessliste belegt, nicht über die Logdatei |
| K-16 | teilweise | Simulatorteil erfüllt (R-4: 1,0 s bzw. 4,5 s); Bridge-Teil nicht real geprüft |
| K-17 | erfüllt (automatisiert) | Regression, X-5; manuelle Sichtprüfung der übrigen Reiter nicht durchgeführt |
| K-18 | erfüllt | Kapitel 5.2; Prüfsummen der Nachweise in `SHA256SUMS.txt` |
| K-19 | erfüllt | Kapitel 5.5 |
| K-20 | gemessen, nicht bewertet (O-12) | Kapitel 5.4 |

**Nicht durchgeführt:** M-2 (Graustufen-Aufnahme; die Unterscheidung ohne Farbe beruht auf den LED-Formen und
Texten), M-4 (Beamer bzw. grosser Bildschirm), R-2 Neustart der Bridge.

## 8. Einschränkungen und nicht nachgewiesene Eigenschaften

Siehe [einschraenkungen.md](../bedienung/einschraenkungen.md) Kapitel 9 (AP14-1 bis AP14-7). Kurz:
- kein KNX-Verbindungszustand (nicht über MQTT gemeldet); Bezeichnungen aus der Teamkopie, nicht aus der Teamdatei
  (E37);
- B-4 Barrierefreiheit offen;
- 10 Teams nur mit Bildlauf;
- alles nur auf dem Entwicklungsrechner; EXE ohne KNX; kein zweiter Rechner, keine Skalierung über 100 %, kein
  Beamer;
- Hervorholen eines verdeckten Statusfensters nicht nachgewiesen;
- Prüfsummen der Nachweise ohne `.gitattributes`-Regel (O-7).

## 9. Aufwand

Erfasst sind die Zeitstempel der Bearbeitung durch Claude Code (Uhrzeit des Rechners). Das ist **nicht** der Aufwand
der Person. Die Grenzen sind ungefähr, weil Teilpakete ineinandergreifen. Eine Umrechnung in AT wird nicht
vorgenommen (E-R-3).

| Teilpaket | Zeitraum | Dauer | Bemerkung |
|---|---|---:|---|
| AP14.0 Konzept, E38 | 17:32–17:57 | 25 min | darin etwa 22 min Warten auf die Antwort zu AP14.7 |
| AP14.1 Machbarkeit | 17:57–18:00 | 3 min | drei Läufe und Gegenprobe |
| AP14.2–AP14.5 Ablage, Modell, API, Fensterverwaltung | 18:00–18:03 | 3 min | |
| AP14.6–AP14.7 Oberfläche, Knopf | 18:03–18:06 | 3 min | |
| Automatisierte Tests AP14.2–AP14.7 | 18:06–18:13 | 7 min | |
| AP14.8 Regression, Selbsttest, Realtests, Diagnose, Behebungen, EXE | 18:13–19:04 | 51 min | darin Rückfrage O-16 (unter 1 min), Endrunde 18:52–19:04 |
| AP14.9 Dokumentation und Nachweise | 18:52–19:09 | etwa 17 min | teilweise parallel zur Endrunde |

Analyse und Arbeitsvorschläge vor dem Umsetzungsauftrag sind nicht enthalten.

## 10. Vorschlag für die separate Abnahme (O-15)

Abnahme von AP14 **mit Einschränkungen**:
- K-01 bis K-14, K-18 und K-19 erfüllt;
- K-15 mit Einschränkung;
- K-16 teilweise;
- K-17 automatisiert erfüllt;
- K-20 bei der Abnahme zu bewerten (gemessen: etwa 2 % eines Kerns für WebView2 und 2 % für den Python-Prozess bei
  10 Simulatoren und offenem Statusfenster).

Vor der Abnahme zu entscheiden bzw. freizugeben:
1. Bewertung K-20;
2. Umgang mit B-4 (Barrierefreiheit: belassen oder nachbessern);
3. ob R-2-Neustart, M-2 und M-4 nachgeholt werden sollen;
4. O-7 `.gitattributes`-Regel `docs/arbeitspakete/nachweise/AP14/** -text` (wie AP9/AP10/AP13);
5. O-8 README und `CLAUDE.md`;
6. O-11 Budget;
7. O-14 Commit, Push und gegebenenfalls Tag (v1.0.0 bleibt unverändert).

## 11. Abnahme (31.12.2026)

**Entscheid des Auftraggebers vom 31.12.2026 (O-15):** AP14 wird mit den im Abschlussbericht aufgeführten
Einschränkungen und offenen Punkten abgenommen. Grundlage der Abnahme ist der Abschlussbericht von Claude Code; der
Auftraggeber hat festgehalten, dass er das vollständige Protokoll nicht unabhängig geprüft hat.

**Abnahmevermerk (Wortlaut des Auftraggebers):**

> AP14 wird mit Einschränkungen formell abgenommen. Die wesentlichen funktionalen Anforderungen wurden umgesetzt und
> die letzte dokumentierte Prüfrunde wurde erfolgreich abgeschlossen. Die Kriterien K-01 bis K-14, K-18 und K-19
> gelten gemäss Abschlussbericht als erfüllt. K-15 ist mit Einschränkung erfüllt, K-16 teilweise belegt, K-17
> automatisiert erfüllt. K-20 wurde gemessen und als für die Abnahme ausreichend bewertet.
>
> Als Einschränkungen bleiben insbesondere die fehlende Bildschirmleser-Unterstützung, die nicht durchgeführten
> Prüfungen des Bridge-Neustarts bei R-2, der Graustufen-Darstellung und der Beamer-Darstellung sowie die
> ausdrücklich als nicht nachgewiesen bezeichneten Eigenschaften bestehen. Die teilweise Belegung von K-16 und die
> Einschränkung von K-15 bleiben ebenfalls dokumentiert.
>
> Die Abnahme von AP14 ändert weder die ursprüngliche Schlussabnahme noch den Versionsstand v1.0.0 rückwirkend.
>
> Noch nicht ausgeführt oder freigegeben sind damit Änderungen an .gitattributes, README, CLAUDE.md sowie Commit,
> Push und Tag.

Die Abnahme bedeutet ausdrücklich nicht, dass alle Kriterien uneingeschränkt erfüllt oder alle Umgebungen geprüft
sind.

**Entscheide zu den Punkten aus Kapitel 10:**

| Punkt | Entscheid des Auftraggebers (31.12.2026) |
|---|---|
| K-20 Last | Die gemessenen Werte (WebView2 2,1 %, Python-Prozess 1,8 % eines Kerns bei zehn Simulatoren) sind unauffällig und für die Abnahme ausreichend. Es ist eine Einzelmessung auf einem Rechner, kein Nachweis für andere Rechnerkonfigurationen und keine allgemeine Leistungszusage; ohne festgelegte Grenzwerte und Vergleichsmessung ist keine weitergehende Aussage gerechtfertigt |
| B-4 Bildschirmleser | Vorerst belassen und als dokumentierte Einschränkung akzeptiert (relevantes Zugänglichkeitsdefizit, aber kein Grund, die funktionale Abnahme zurückzuhalten). Eine spätere Verbesserung wäre ein eigener Nacharbeitsumfang |
| R-2 Neustart, M-2, M-4 | Für die Abnahme nicht verlangt; bleiben als nicht durchgeführt dokumentiert und sind Teil der Einschränkungen |
| O-7 `.gitattributes` | Empfehlung des Auftraggebers: Regel `nachweise/AP14/** -text` aufnehmen. Die Änderung ist **nicht freigegeben** und nicht ausgeführt |
| O-8 README, `CLAUDE.md` | Sollen nachgeführt werden (AP14 als zusätzliches Kann-Ziel nach v1.0.0, Verweis auf das Statusfenster, Abnahme mit Einschränkungen; v1.0.0-Abnahme unverändert). Die Änderung ist **nicht freigegeben** und nicht ausgeführt |
| O-11 Budget | Keine rückwirkende Umrechnung in eine Gesamtabrechnung. Die Bearbeitungszeiten von Claude Code (Kapitel 9) sind als separat ausgewiesener Bearbeitungsaufwand von AP14 dokumentiert; sie sind weder Aufwand der Person noch eine Aussage über den Verbrauch des 30-AT-Budgets |
| O-14 Commit, Push, Tag | **Nicht freigegeben**; bleiben separate Entscheidungen. Ein neuer Tag folgt nicht automatisch aus der AP14-Abnahme |
| O-6 Pflichtliste | nicht nötig, `scripts/exe_bauen.py` unverändert |

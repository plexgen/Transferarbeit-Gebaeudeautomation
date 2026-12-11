# Transferbericht – Vorbereitung: Gliederung und belegbare Inhalte

| | |
|---|---|
| **Stand** | 11.12.2026 (Übersicht nach Nachweisstand in Kapitel 0; AP12-1b, IV-9 und AP11 eingearbeitet) |
| **Berichtstext** | [Transferbericht_Entwurf.md](Transferbericht_Entwurf.md): Sachkapitel ausformuliert, persönliche Teile als Platzhalter |
| **Art** | Arbeitsgrundlage für den Transferbericht. **Nicht** der Bericht selbst, keine Schlussabnahme |
| **Ablage des Berichts** | offen (Entscheid E-R-14 der [Restarbeitsplanung](Restarbeitsplanung_Abschluss_Transferarbeit.md)) |
| **Wichtig** | Die Bewertungsunterlagen in `bewertung/` wurden **nicht** gelesen (Projektregel). Die Gliederung muss der Auftraggeber mit dem Bewertungsraster und der Gliederungsvorgabe des Seminars abgleichen |

Kennzeichnung:
- **[Beleg]:** mit Quelle im Repository.
- **[Autor]:** Inhalt, den nur der Verfasser liefern kann (Erfahrungen, Bewertung, Aufwand).
- **[offen]:** Ergebnis steht noch aus (AP11, AP12, Schlussabnahme).

---

## 0. Übersicht nach Nachweisstand (11.12.2026)

Jede Aussage im Bericht sollte einer dieser vier Gruppen zugeordnet sein.

### A. Abgeschlossen und belegt

| Arbeit | Beleg |
|---|---|
| AP5 bis AP9 (Dozenten-Anwendung, Mappings, Bridge, Mehrteambetrieb, Aktorzustände, Gesamttest); bei AP7.4 fehlt die formale Freigabe | Protokolle unter `docs/arbeitspakete/`, Commit `051a377` |
| Soll-Ziele S1, S2, S3, S5, S6 | AP5.2, AP5.3, AP7.7 |
| 1335 automatisierte Tests, GUI-Selbsttest 103/103 | AP9, zweimal; AP12-1b in einer neuen virtuellen Umgebung; AP11, dreimal |
| AP11, automatisierter Teil: Regression ohne Fehler, keine Codeänderung nötig, K18 aus AP7.6 abgelöst | [AP11-Protokoll](../arbeitspakete/AP11_qualitaetssicherung.md) |
| Installation in einer neuen virtuellen Umgebung (IV-3, IV-4) | AP12-Protokoll, Kapitel 2 |
| Sicherung, Wiederherstellung, Update und Rückkehr auf Dateiebene (IV-9) | AP12-Protokoll, Kapitel 2a |

«Abgeschlossen» meint hier den Paketabschluss. Die Schlussabnahme der Transferarbeit steht aus.

### B. Laufend

| Arbeit | Stand | Es fehlt |
|---|---|---|
| AP12 Dokumentation | Anleitungen und Einschränkungsliste inhaltlich vollständig | Aufnahmen, Durchsicht nach S4, Abnahme |
| AP11 Qualitätssicherung | automatisierter Teil durchgeführt | S4/OA-4-Ergebnis (Q-4, Q-8, Q-13), Abnahme |
| Formale Freigaben AP1.1, AP2.1, AP3, AP4, AP7.4 | umgesetzt, formal offen | Schlussabnahme (E-R-11) |

### C. Offene manuelle Nachweise

| Nachweis | Wer / was nötig |
|---|---|
| S4: Anzeige bei 100, 125 und 150 % | Auftraggeber, Prüfliste bereit; Termin verschoben |
| OA-4: B1 Bildlauf, G8 Knopfzustand | Auftraggeber, gleiche Prüfliste |
| BA-1 bis BA-12: Bildschirmaufnahmen | Auftraggeber: Aufnahmen und Sichtfreigabe |
| IV-1, IV-7, IV-10: frischer Rechner, WebView2, Windows 10 | weiterer Rechner |
| IV-2, IV-5: GitHub-Klon, Mosquitto im Schulnetz | zweiter Rechner, Netz |
| IV-6: KNX Virtual installieren und Testprojekt laden | Auftraggeber |
| IV-9: Sichtprüfung in den Fenstern | Auftraggeber |

### D. Einschränkungen und nicht nachgewiesene Eigenschaften

| Punkt | So im Bericht formulieren |
|---|---|
| E1 / IV-8 | Der Betrieb mit mehreren PCs ist **nicht nachgewiesen**; alles lief auf einem PC |
| G1 | KNX Virtual trägt nur einen Tunnel zuverlässig; KNX wurde je Team nacheinander geprüft |
| V-AP9-8 | «genau ein Telegramm je Befehl» ist nur indirekt nachgewiesen |
| P6 | nicht alle Datentypen sind mit echtem KNX nachgewiesen |
| F2, F3 | zwei Datentypen verhalten sich anders als im Originalprogramm; dokumentiert, nicht geändert |
| Q-2 | Umlaute in umgeleiteten Ausgaben: Abhilfe dokumentiert, **nicht behoben** |
| Q-14 | nur drei direkte Pakete haben eine feste Version; neun mittelbare nicht |
| OA-3 | Anzeige «startet …» bis etwa 20 s ist bekanntes Verhalten |
| AP10 | Kann-Ziel, zurückgestellt |

Einzelheiten: [einschraenkungen.md](../bedienung/einschraenkungen.md).

## 1. Vorgeschlagene Gliederung

| Kap. | Titel | Inhalt | Stand |
|---|---|---|---|
| 1 | Einleitung | Seminar «KI-Tools im Alltag», Ziel der Transferarbeit, Aufbau des Berichts | [Autor] |
| 2 | Ausgangslage | Unterrichtsprogramme (MQTT, KNX, Hallenbad-Simulation), Probleme im Mehrteambetrieb | [Beleg] 2.1 |
| 3 | Zielsetzung | Muss-, Soll- und Kann-Ziele; Abgrenzung | [Beleg] 2.2 |
| 4 | Vorgehen und Methode | Arbeitspakete mit Vorschlag, Freigabe und Protokoll; Projektregeln; Einsatz von Claude Code | [Beleg] 2.3, ergänzt durch [Autor] |
| 5 | Lösung | Architektur und Komponenten: Dozenten-Anwendung, Simulator, Bridge, MQTT-Topic-Modell | [Beleg] 2.4 |
| 6 | Qualitätssicherung und Nachweise | Teststrategie, Offline-, Integrations- und Realtests, Nachweisgrenzen | [Beleg] 2.5; S4 [offen] |
| 7 | Ergebnisse und Zielerreichung | Abgleich mit den Zielen | [Beleg] 2.6; Schlussabnahme [offen] |
| 8 | Aufwand und Planung | Budgetentwicklung, Plan gegenüber Ist | [Beleg] 2.7; Ist-Aufwände [Autor]/[offen] |
| 9 | Reflexion zum KI-Einsatz | Nutzen, Grenzen, Risiken, Steuerung durch Regeln und Freigaben | [Autor], Belege 2.8 |
| 10 | Fazit und Ausblick | offene Punkte; Ausblick auf weitere Bussysteme als separates Folgeprojekt | [Beleg] 2.9 + [Autor] |
| Anhang | Verzeichnis der Protokolle, Nachweise, Entscheide | | [Beleg] |

## 2. Belegbare Inhalte je Kapitel

### 2.1 Ausgangslage [Beleg]

- **Unterrichtsprogramme** in `original/` (nur gelesen, unverändert):

  | Datei | Zeilen | Rolle |
  |---|---:|---|
  | `hallenbad_mit_filterfehler_Teams.py` | 211 | Simulation |
  | `knx_mqtt_bridge_etsprojekt_licht_dimmer_jalousie_rollladen.py` | 2452 | KNX-MQTT-Bridge |
  | `Python_und_MQTT.py` | 20 | Referenz |
  | `sabotage_lernplattform_automatisiert_True_statt_true.py` | 111 | nicht im Umfang |

- **Befunde aus AP2.1:**
  - Die Original-Bridge verwendet eine feste Client-ID, sodass sich mehrere Bridges am selben Broker gegenseitig
    trennen würden.
  - Ihre Topics enthalten kein Teamsegment.
  - Der Original-Simulator hat keinen kontrollierten Stopp.
  - Quelle: [AP2.1](../arbeitspakete/AP2.1_architektur.md), «Geprüfte Punkte».

### 2.2 Ziele [Beleg]

- **Muss:** AP3–AP9, AP11, AP12 (Zeitplan [AP2.1](../arbeitspakete/AP2.1_architektur.md)).
- **Soll:** S1–S6 (Festlegung des Auftraggebers vom 05.12.2026; im Entscheidungsprotokoll unter den Festlegungen
  zu AP5.2, AP5.3 und AP7.7).
- **Kann:** AP10 EXE-Builds.

### 2.3 Vorgehen [Beleg]

- **Arbeitspakete:** Vorschlag → Freigabe → Umsetzung → Protokoll → Freigabe ([CLAUDE.md](../../CLAUDE.md)
  Abschnitt 2); 29 Protokolle unter `docs/arbeitspakete/`.
- **Schutzregeln:** Originaldateien nur lesen; keine Pakete und keine Commits ohne Freigabe; virtuelle Umgebung
  ausserhalb OneDrive ([CLAUDE.md](../../CLAUDE.md) Abschnitte 1 und 3).
- **Entscheide:** die Architekturentscheide E1–E36 (Übersicht; dazu die Präzisierung E7.1) sowie Festlegungen je Paket
  ([Entscheidungsprotokoll](../architektur/entscheidungsprotokoll.md)).
- **Versionierung:** 48 Commits vom 20.11.2026 bis 08.12.2026, alle mit dem Vermerk «Co-Authored-By: Claude»
  (Git-Historie, Stand `051a377`).

### 2.4 Lösung [Beleg]

- **Komponenten:**
  - Dozenten-Anwendung (pywebview, SQLite): Teams, Broker, Mapping-Verwaltung, Simulatorsteuerung, MQTT-Monitor,
    Zustände;
  - Hallenbad-Simulator für zehn Teams;
  - generische KNX-MQTT-Bridge mit Tkinter-Oberfläche;
  - Quelle: [Gesamtarchitektur](../architektur/gesamtarchitektur.md).
- **Umfang:** `src/` mit 12 144 Zeilen Python in 41 Dateien und 3 643 Zeilen Weboberfläche in 7 Dateien
  (Stand `051a377`).
- **Topic-Modell:** `<basis>/team<n>/<bereich>/…/set|status`; eindeutige Client-IDs je Komponente (S5).

### 2.5 Qualitätssicherung [Beleg]

- **Tests:** 82 Testdateien mit 32 006 Zeilen. Die Offline-Regression in AP9 war zweimal grün: 1335 Tests, dazu der
  GUI-Selbsttest 103/103 ([AP9](../arbeitspakete/AP9_gesamttest.md) Kapitel 5).
- **Realtests:**
  - AP7.6: KNX Virtual mit Testprofil;
  - AP7.7: Mehrteambetrieb, sequenzieller Ersatzweg, T5;
  - AP8: R1–R11;
  - AP9: drei Bridge-Prozesse, zehn Simulatoren, Broker-Neustart, P8-Messung.
- **Nachweisgrenzen:** G1, E1 und V-AP9-8, ehrlich ausgewiesen (AP9 Kapitel 9).
- **Installationsprüfung AP12-1b (09.12.2026):** Neue virtuelle Umgebung, Installation nach `requirements.txt`,
  danach dieselben 1335 Tests grün und GUI-Selbsttest 103/103; Simulator und Bridge starteten an einem lokalen
  Broker. Befund: Neun mittelbare Pakete sind nicht festgelegt, zwei davon wurden neuer installiert; die Tests liefen
  trotzdem fehlerfrei ([AP12-Protokoll](../arbeitspakete/AP12_dokumentation.md)). KNX Virtual war nicht beteiligt, und die
  Pakete kamen grösstenteils aus dem Zwischenspeicher. Dies ist ein Zwischenergebnis von AP12, kein Abschluss.
- **Ergänzung 11.12.2026 (IV-9):** Sicherung, Wiederherstellung, Update (Schema 2 → 3) und Rückkehr zur alten Version
  mit Kopien geprüft; ohne Fenster und ohne GitHub.
- **AP11 (11.12.2026):** drei vollständige Regressionen mit je 1335 Tests und GUI-Selbsttest 103/103, ohne Fehler und
  ohne Codeänderung. Offen bleiben die Befunde aus S4/OA-4 ([AP11-Protokoll](../arbeitspakete/AP11_qualitaetssicherung.md)).

### 2.5a Belegte Ergebnisse je Arbeitspaket (AP4–AP9) [Beleg]

| Paket | Belegtes Ergebnis | Status | Quelle |
|---|---|---|---|
| AP4 | Hallenbad-Simulator für bis zu zehn Teams | inhaltlich umgesetzt; formale Freigabe laut Protokoll ausstehend (Empfehlung: in der Schlussabnahme) | `AP4_simulator.md`; Restarbeitsplanung 2.7 |
| AP5 | Prozessverwaltung der Simulatoren | abgeschlossen (07.12.2026) | `AP5_prozessverwaltung.md` |
| AP5.2 | Dozenten-Anwendung: gemeinsamer Broker, Teams, Simulatorsteuerung (S3, S6) | abgeschlossen; OA-3 dokumentiert, OA-4 offen | `AP5_2_dozenten_verwaltung.md` |
| AP5.3 | MQTT-Monitor, Client-ID-Regel (S5) | abgeschlossen; S4 offen | `AP5_3_mqtt_monitor.md` |
| AP6 | Mapping-Verwaltung; manuelle Abnahme G-M1–G-M9 | abgeschlossen; A7 akzeptiertes Restrisiko | `AP6_mapping_verwaltung.md` |
| AP7.1–AP7.5 | Bridge: Grundlagen, Mapping-Engine, Konfiguration, Kanäle, Oberfläche | abgenommen bzw. abgeschlossen; AP7.4 formal offen | Protokolle AP7.x |
| AP7.6 | Reale KNX-Integration mit KNX Virtual | fachlich abgeschlossen mit Regressionseinschränkung (K18) | `AP7_6_testprofil_integration.md` |
| AP7.7 | Mehrteambetrieb (S1, S2) | abgeschlossen mit Einschränkung G1 | `AP7_7_mehrteambetrieb.md` |
| AP8 | KNX-Aktorzustände, Realtest R1–R11 | abgeschlossen | `AP8_aktorzustaende.md` |
| AP9 | Gesamttest: 3 Bridges, 10 Simulatoren, Dozenten-Anwendung; Isolation, Broker-Neustart, P8 | abgeschlossen; V-AP9-8 mit Einschränkung | `AP9_gesamttest.md` |

### 2.6 Zielerreichung (Zwischenstand, keine Schlussabnahme)

| Ziel | Stand | Quelle |
|---|---|---|
| Muss AP3–AP9 | umgesetzt; formale Freigaben AP3 (und AP4 laut Protokoll) offen | Restarbeitsplanung 1.1, 2.1 |
| Muss AP11 | automatisierter Teil durchgeführt; Abschluss [offen] | AP11-Protokoll |
| Muss AP12 | Anleitungen vollständig; Aufnahmen und Abnahme [offen] | AP12-Protokoll |
| Soll S1, S2, S3, S5, S6 | erfüllt | AP5.2, AP5.3, AP7.7 |
| Soll S4 | [offen] (Prüftermin) | Restarbeitsplanung 4 |
| Kann AP10 | zurückgestellt | README |

### 2.7 Aufwand und Planung [Beleg]

| Zeitpunkt | Budgetbasis | Quelle |
|---|---|---|
| bis 20.11.2026 | 10 AT gesamt | E14, ursprünglicher Wortlaut |
| 20.11.2026 | 15 AT gesamt (0,25 verbraucht, 14,75 verfügbar) | E14 angepasst, AP2.1 |
| 05.12.2026 (dokumentiert am 06.12.2026, Commit `d9d58c3`) | 28 AT ab 07.12.2026; höchstens 30 AT technisch; geleistet 6,75 AT bis 06.12.2026 | `CLAUDE.md` 7, README |

- **Entscheide des Auftraggebers vom 09.12.2026:** Budgetbasis 28 AT ab 07.12.2026, höchstens 30 AT technisch;
  15 AT aus E14 überholt; 1 AT = 8,0 h; Transferbericht innerhalb der 28 AT, separat ausgewiesen; Ist-Aufwand nur aus
  belastbaren Zeitaufzeichnungen ([CLAUDE.md](../../CLAUDE.md) Abschnitt 7); am 11.12.2026 bestätigt.
- Ist-Aufwand AP8: 3,25 h = 0,41 AT.
- Ist-Aufwand AP9 und die Aufwände ab 09.12.2026: **noch nicht erfasst** [Autor].

### 2.7a Bekannte Einschränkungen der Lösung [Beleg]

Vollständige Liste: [einschraenkungen.md](../bedienung/einschraenkungen.md). Für den Bericht wesentlich:

- G1: ein KNX-Tunnel je KNX Virtual; mehrere Teams brauchen je einen eigenen PC mit KNX Virtual.
- E1: Mehr-PC-Betrieb nicht real geprüft (Annahme).
- V-AP9-8: «genau ein Telegramm je Befehl» nur indirekt nachgewiesen.
- S4 (Skalierung) und OA-4 (Sichtprüfung) offen bis zum Prüftermin.
- OA-3: Statusanzeige «startet …» bis etwa 20 s; als bekanntes Verhalten entschieden.

### 2.8 Belege für die Reflexion zum KI-Einsatz [Beleg]

Die Bewertung schreibt der Autor [Autor]. Belegbare Beobachtungen aus den Protokollen:

- **Steuerung über Regeln und Freigaben:** `CLAUDE.md`, Freigabezitate in den Protokollköpfen.
- **Grenzen offen ausgewiesen statt kaschiert:**
  - G1 «nicht bestanden» (AP7.7);
  - V-AP9-8 «erfüllt mit Einschränkung»;
  - AP7.6 K18 «mit Regressionseinschränkung».
- **Fehler der KI-Werkzeugkette dokumentiert und korrigiert:** zum Beispiel AP9 Kapitel 7 (ungültige Läufe wegen
  Werkzeugfehlern) und AP7.5 (versehentliche reale Verbindung zu einem öffentlichen Broker in einem Test, Kapitel 11).

### 2.9 Ausblick [Beleg]

- **Offene Punkte:** [Restarbeitsplanung](Restarbeitsplanung_Abschluss_Transferarbeit.md).
- **Weitere Bussysteme:** separates Folgeprojekt, unverbindlich
  ([Bestandsaufnahme Teil B](Bestandsaufnahme_nach_AP9_und_MultiProtokoll_Perspektive.md)).

## 3. Noch nicht belastbar (nicht verwenden, bis geklärt)

| Inhalt | Grund |
|---|---|
| Gesamtaufwand und Budgetverbrauch | Budgetbasis und Umrechnung entschieden (09. und 11.12.2026); Ist-Aufwand ab 08.12.2026 nicht erfasst (E-R-3) |
| Ergebnis S4; Abschluss von AP11 und AP12 | S4 nicht durchgeführt; AP11 und AP12 nicht abgenommen (Kapitel 0, B und C) |
| «Transferarbeit abgeschlossen» | Schlussabnahme ausstehend |
| Mehr-PC-Betrieb funktioniert | E1 ist eine Annahme |
| zeitlicher Rahmen der Transferarbeit (11.11.2026–17.01.2027, interne Abgabe 15.01.2027) | Angabe des Auftraggebers vom 05.12.2026, im Repository nicht dokumentiert; bitte bestätigen |

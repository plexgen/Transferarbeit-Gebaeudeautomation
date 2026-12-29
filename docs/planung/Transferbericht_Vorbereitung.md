# Transferbericht – Vorbereitung: Gliederung und belegbare Inhalte

| | |
|---|---|
| **Stand** | 29.12.2026 (Ergebnisse des Prüftermins vom 28.12.2026 und Entscheide vom 28. und 29.12.2026 eingearbeitet); zuvor 11.12.2026 |
| **Berichtstext** | [Transferbericht_Entwurf.md](Transferbericht_Entwurf.md): Sachkapitel ausformuliert, persönliche Teile als Platzhalter; offene Ergänzungen in der [Abschluss-Checkliste](Abschluss_Checkliste.md), Kapitel 5 |
| **Art** | Arbeitsgrundlage für den Transferbericht. **Nicht** der Bericht selbst, keine Schlussabnahme |
| **Ablage des Berichts** | ausserhalb des Repositorys (Entscheid E-R-14 vom 29.12.2026, [Restarbeitsplanung](Restarbeitsplanung_Abschluss_Transferarbeit.md) 2.0); der lokale Entwurf mit persönlichen Angaben wird nicht committet |
| **Wichtig** | Die Bewertungsunterlagen in `bewertung/` wurden **nicht** gelesen (Projektregel). Die Gliederung muss der Auftraggeber mit dem Bewertungsraster und der Gliederungsvorgabe des Seminars abgleichen |

Kennzeichnung:
- **[Beleg]:** mit Quelle im Repository.
- **[Autor]:** Inhalt, den nur der Verfasser liefern kann (Erfahrungen, Bewertung, Aufwand).
- **[offen]:** Ergebnis steht noch aus (AP11, AP12, Schlussabnahme).

---

## 0. Übersicht nach Nachweisstand (11.12.2026, nachgeführt 29.12.2026)

Jede Aussage im Bericht sollte einer dieser vier Gruppen zugeordnet sein.

### A. Abgeschlossen und belegt

| Arbeit | Beleg |
|---|---|
| AP5 bis AP9 (Dozenten-Anwendung, Mappings, Bridge, Mehrteambetrieb, Aktorzustände, Gesamttest); bei AP7.4 fehlt die formale Freigabe | Protokolle unter `docs/arbeitspakete/`, Commit `051a377` |
| Soll-Ziele S1, S2, S3, S5, S6 | AP5.2, AP5.3, AP7.7 |
| 1335 automatisierte Tests, GUI-Selbsttest 103/103 | AP9, zweimal; AP12-1b in einer neuen virtuellen Umgebung; AP11, dreimal |
| AP11, automatisierter Teil: Regression ohne Fehler, keine Codeänderung nötig, K18 aus AP7.6 abgelöst | [AP11-Protokoll](../arbeitspakete/AP11_qualitaetssicherung.md) |
| Installation in einer neuen virtuellen Umgebung (IV-3, IV-4) | AP12-Protokoll, Kapitel 2 |
| Sicherung, Wiederherstellung, Update und Rückkehr (IV-9): Dateiebene 11.12.2026, Sichtprüfung mit Testdaten 28.12.2026 | AP12-Protokoll, Kapitel 2a und 3c |
| Soll-Ziel S4 (100, 125, 150 %): **bestanden mit Befund** (28.12.2026; fünf Befunde, als Einschränkungen dokumentiert) | [nachweise/S4/](../arbeitspakete/nachweise/S4/LIESMICH.md), `4b1ff61` |
| OA-4: B1 nicht auslösbar und als erledigt entschieden, G8 bestanden (28.12.2026) | AP5.2-Protokoll, Kapitel 8b |
| Bildschirmaufnahmen BA-1 bis BA-12: erstellt, freigegeben, eingebunden | [bilder/LIESMICH.md](../bedienung/bilder/LIESMICH.md), `2874c7b` |
| IV-6: Version KNX Virtual 2.6.1.0 (Installation und Laden ungeprüft) | AP12-Protokoll, Kapitel 3c |

«Abgeschlossen» meint hier den Paketabschluss. Die Schlussabnahme der Transferarbeit steht aus.

### B. Laufend

| Arbeit | Stand | Es fehlt |
|---|---|---|
| AP12 Dokumentation | fachlich dokumentiert (29.12.2026); V-AP12-1 bis -7 erfüllt | Abnahme |
| AP11 Qualitätssicherung | fachlich dokumentiert (29.12.2026); V-AP11-2 teilweise | Einordnung der S4-Befunde 2, 3 und 5; Abnahme |
| Formale Freigaben AP1.1, AP2.1, AP3, AP4, AP7.4 | umgesetzt, formal offen | Schlussabnahme (E-R-11) |

### C. Offene manuelle Nachweise

| Nachweis | Wer / was nötig |
|---|---|
| IV-1, IV-7, IV-10: frischer Rechner, WebView2, Windows 10 | weiterer Rechner |
| IV-2, IV-5: GitHub-Klon, Mosquitto im Schulnetz | zweiter Rechner, Netz |
| IV-6 (Rest): KNX Virtual installieren und Testprojekt laden | Auftraggeber, KNX Virtual |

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
| 4 | Vorgehen und Methode | Arbeitspakete mit Auftrag, Freigabe und Protokoll; Projektregeln; Rollen von Auftraggeber, ChatGPT und Claude Code | [Beleg] 2.3, ergänzt durch [Autor] |
| 5 | Lösung | Architektur und Komponenten: Dozenten-Anwendung, Simulator, Bridge, MQTT-Topic-Modell | [Beleg] 2.4 |
| 6 | Qualitätssicherung und Nachweise | Teststrategie, Offline-, Integrations- und Realtests, Nachweisgrenzen | [Beleg] 2.5; S4 [Beleg] (bestanden mit Befund) |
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

- **Rollen:** ChatGPT formuliert die Arbeitsaufträge und wertet die Berichte aus; der Auftraggeber prüft und gibt frei;
  Claude Code setzt um (Angabe des Auftraggebers vom 11.12.2026; im Repository nur durch die «ChatGPT-Prüfpakete» in
  [AP7.5](../arbeitspakete/AP7_5_bridge_gui.md) Kapitel 12.3 erwähnt).
- **Arbeitspakete:** Auftrag → Freigabe → Umsetzung → Protokoll → Freigabe; Konzepte vor grösseren Paketen
  ([CLAUDE.md](../../CLAUDE.md)
  Abschnitt 2); 34 Konzepte, Protokolle und Prüflisten unter `docs/arbeitspakete/` (Stand `2874c7b`).
- **Schutzregeln:** Originaldateien nur lesen; keine Pakete und keine Commits ohne Freigabe; virtuelle Umgebung
  ausserhalb OneDrive ([CLAUDE.md](../../CLAUDE.md) Abschnitte 1 und 3).
- **Entscheide:** die Architekturentscheide E1–E36 (Übersicht; dazu die Präzisierung E7.1) sowie Festlegungen je Paket
  ([Entscheidungsprotokoll](../architektur/entscheidungsprotokoll.md)).
- **Versionierung:** 51 Commits vom 20.11.2026 bis 28.12.2026, alle mit dem Vermerk «Co-Authored-By: Claude»
  (Git-Historie, Stand `2874c7b`).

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
  ohne Codeänderung ([AP11-Protokoll](../arbeitspakete/AP11_qualitaetssicherung.md)).
- **Prüftermin S4/OA-4 (28.12.2026):** S4 bestanden mit Befund, OA-4 erledigt (B1 nicht auslösbar, G8 bestanden);
  E-R-12 angenommen, keine Codeänderung. Die S4-Befunde 2, 3 und 5 sind noch nicht klassifiziert (AP11, Kapitel 4a).

### 2.5a Belegte Ergebnisse je Arbeitspaket (AP4–AP9) [Beleg]

| Paket | Belegtes Ergebnis | Status | Quelle |
|---|---|---|---|
| AP4 | Hallenbad-Simulator für bis zu zehn Teams | inhaltlich umgesetzt; formale Freigabe laut Protokoll ausstehend (Empfehlung: in der Schlussabnahme) | `AP4_simulator.md`; Restarbeitsplanung 2.7 |
| AP5 | Prozessverwaltung der Simulatoren | abgeschlossen (07.12.2026) | `AP5_prozessverwaltung.md` |
| AP5.2 | Dozenten-Anwendung: gemeinsamer Broker, Teams, Simulatorsteuerung (S3, S6) | abgeschlossen; OA-3 dokumentiert, OA-4 erledigt (28.12.2026) | `AP5_2_dozenten_verwaltung.md` |
| AP5.3 | MQTT-Monitor, Client-ID-Regel (S5) | abgeschlossen; OP-1 (S4) erledigt (28.12.2026) | `AP5_3_mqtt_monitor.md` |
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
| Muss AP11 | fachlich dokumentiert; V-AP11-2 teilweise; Abnahme [offen] | AP11-Protokoll |
| Muss AP12 | fachlich dokumentiert; V-AP12-1 bis -7 erfüllt; Abnahme [offen] | AP12-Protokoll |
| Soll S1, S2, S3, S5, S6 | erfüllt | AP5.2, AP5.3, AP7.7 |
| Soll S4 | bestanden mit Befund (28.12.2026); Befunde 2, 3 und 5 noch nicht klassifiziert | S4-Nachweise, AP11-Protokoll 4a |
| Kann AP10 | zurückgestellt; am 29.12.2026 erneut beurteilt (E-R-16) | Restarbeitsplanung 2.0 |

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
- S4: bei 125 und 150 % unscharfe Schrift der Bridge (E-R-12) und weitere Befunde; Liste in `einschraenkungen.md`.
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
| Abschluss von AP11 und AP12; Einordnung der S4-Befunde 2, 3 und 5 | AP11 und AP12 nicht abgenommen; Befunde 2, 3 und 5 noch nicht klassifiziert (Kapitel 0, B) |
| «Transferarbeit abgeschlossen» | Schlussabnahme ausstehend |
| Mehr-PC-Betrieb funktioniert | E1 ist eine Annahme |
| zeitlicher Rahmen der Transferarbeit (11.11.2026–17.01.2027, interne Abgabe 15.01.2027) | Angabe des Auftraggebers vom 05.12.2026, im Repository nicht dokumentiert; bitte bestätigen |

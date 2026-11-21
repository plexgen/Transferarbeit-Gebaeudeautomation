# Entscheidungsprotokoll – Architektur

Projekt: KI-gestützte Erweiterung der Gebäudeautomation-Lernumgebung

| | |
|---|---|
| **Stand** | 20.11.2026 |
| **Status** | Entscheidungen E1–E19 vom Auftraggeber bestätigt und verbindlich (E7 präzisiert, E14 angepasst, E15–E19 neu – siehe «Änderungsverlauf»); technische Festlegungen T1–T8 aus AP3 umgesetzt |
| **Erarbeitet in** | AP2 (Architekturvorschlag), dokumentiert in AP2.1 |
| **Zugehörig** | [gesamtarchitektur.md](gesamtarchitektur.md) |

## Übersicht

| ID | Entscheidung | Status |
|---|---|---|
| E1 | Jedes Team hat einen eigenen Windows-PC mit lokal installiertem KNX Virtual und ETS-Projekt. Die KNX-MQTT-Bridge läuft auf dem jeweiligen Team-PC und verbindet sich mit `127.0.0.1:3671`. | verbindlich |
| E2 | MQTT-Topics enthalten automatisch die Teamnummer (`team1` bis `team10`). | verbindlich |
| E3 | SQLite wird für die Datenhaltung der Dozenten-Anwendung verwendet. Die Bridge erhält ihre Konfiguration als JSON. | verbindlich |
| E4 | Mapping-Vorlagen und Team-Mappings werden über JSON importiert und exportiert. Keine automatische Live-Verteilung über MQTT. | verbindlich |
| E5 | Die SQLite-Datenbank liegt ausserhalb von OneDrive unter `%LOCALAPPDATA%\Transferarbeit-GA\`. | verbindlich |
| E6 | Die Dozenten-GUI aktualisiert ihre Anzeige durch JavaScript-Abfragen im Sekundentakt. | verbindlich |
| E7 | MQTT-Befehle und MQTT-Statusmeldungen verwenden getrennte `set`- und `status`-Topics. | verbindlich, **präzisiert** (E7.1) |
| E8 | Ein Team erhält beim Zuweisen einer Vorlage eine unabhängige Kopie. Spätere Vorlagenänderungen überschreiben diese Kopie nicht automatisch. | verbindlich |
| E9 | Jeder Hallenbad-Simulator läuft als eigener Prozess. | verbindlich |
| E10 | Es werden zwei separate Windows-Anwendungen vorgesehen: Dozenten-Anwendung und Bridge. Die EXE-Erstellung erfolgt erst nach den Machbarkeitstests. | verbindlich |
| E11 | Python-Schnittstellen verwenden ein einheitliches Rückgabeformat mit `ok`, `daten` und `fehler`. | verbindlich |
| E12 | Im Grundumfang werden keine MQTT-Zugangsdaten vorgesehen. Der öffentliche Testbroker wird verwendet. Das Sicherheitsrisiko ist ausdrücklich zu dokumentieren. | verbindlich |
| E13 | Unterstützt werden die bestehenden sechs DPT: `1.001`, `1.007`, `1.008`, `3.007`, `5.001`, `5.003`. | verbindlich |
| E14 | Das Gesamtzeitbudget beträgt 15 Arbeitstage. Bisher sind 0,25 Arbeitstage verbraucht, 14,75 Arbeitstage sind verfügbar. | verbindlich, **angepasst** (vorher: 10 Arbeitstage) |
| E15 | Die letzte gültige Mapping-Konfiguration ist neustartfest: Sie wird nach vollständiger Validierung atomar dauerhaft gespeichert und beim Neustart wieder geladen. | verbindlich, **neu** (klärt P5) |
| E17 | Simulator-Retained: Bestehende Simulator-Topics bleiben unverändert; Messwerte und bestehende `status/`-Topics werden nicht zusätzlich retained. Nur der neue Online-Status `…/team<n>/simulator/status` wird retained mit QoS 1 publiziert; der Last Will meldet retained `offline`. | verbindlich, **neu** (AP4) |
| E18 | Fehlgeschlagene Erstverbindung des Simulators: Exit-Code 2 bleibt. Die Dozenten-Anwendung erkennt und meldet den Fehler und erhält begrenzte automatische Neustartversuche (keine endlose Schleife); Anzahl und Zeitabstände werden in AP5 festgelegt. | verbindlich, **neu** (AP4) |
| E19 | Simulator-Startwerte: Standardwerte identisch mit dem Original; keine unbegründeten fachlichen Grenzwerte für `temp_aussen`, `wind`, `betriebsstunden`; technische Validierung gegen falsche Datentypen, NaN und Inf zulässig. | verbindlich, **neu** (AP4) |
| E16 | Wertübersetzungen sind richtungsabhängig: Bei MQTT → KNX dürfen mehrere MQTT-Werte auf denselben KNX-Wert abgebildet werden; bei KNX → MQTT und bidirektional muss die Übersetzung eindeutig umkehrbar sein. Die Übersetzungen der Original-Bridge (`STEP_UP`, `STEP_DOWN`) müssen weiterhin funktionieren. | verbindlich, **neu** (klärt P11) |

## Änderungsverlauf

| Datum | Entscheidung | Änderung |
|---|---|---|
| 20.11.2026 | E1–E14 | vom Auftraggeber bestätigt (Ergebnis AP2) |
| 20.11.2026 | E7 | **präzisiert** durch E7.1: Bestehende Simulator-Topics bleiben unverändert; `set`/`status` gilt für die Bridge und neu eingeführte Topics |
| 20.11.2026 | E14 | **angepasst**: Gesamtbudget von 10 auf 15 Arbeitstage erhöht; Verbrauch unverändert 0,25 Tage. Ursprünglicher Wortlaut: «Bisher sind 0,25 von insgesamt 10 Arbeitstagen verbraucht.» |
| 20.11.2026 | E15 | **neu**: neustartfeste, atomar gespeicherte Mapping-Konfiguration; die offene Prüfung P5 ist damit entschieden |
| 20.11.2026 | T1–T8 | **technische Festlegungen aus AP3** (siehe unten); E1–E15 bleiben unverändert |
| 20.11.2026 | P1–P11 | Stand der Prüfungen nach AP1.4 und AP3 nachgeführt; P10 und P11 neu |
| 20.11.2026 | E16 | **neu**: richtungsabhängige Wertübersetzung; P11 damit entschieden und in AP3 umgesetzt (`mapping`, `dpt`) |
| 21.11.2026 | E17–E19 | **neu** (Abschluss AP4): Retained beim Simulator, Erstverbindung/Neustartversuche, Startwerte |
| 21.11.2026 | P4, P8 | **nachgewiesen** durch AP4 |

## Technische Festlegungen aus AP3

Diese Punkte sind **keine Entscheidungen des Auftraggebers**, sondern Konkretisierungen, die
innerhalb der Entscheidungen E1–E15 in AP3 festgelegt und in `src/common/` umgesetzt wurden.
Sie gelten für die weiteren Arbeitspakete; Änderungen nur nach Freigabe.

| Nr. | Festlegung | Grundlage | Umsetzung |
|---|---|---|---|
| T1 | Online-Status: `<basis>/team<n>/simulator/status` und `<basis>/team<n>/bridge/status`, Werte `online`/`offline`, QoS 1, retained, `offline` als Last Will | E7, E7.1 | `topics.online_topic`, `mqtt_hilfe` |
| T2 | Reservierte erste Topic-Segmente in Mappings: `hallenbad`, `simulator`, `bridge`; Mapping-Topics relativ, ohne Teamsegment und ohne `/set`/`/status` | E2, E7, E7.1 | `topics.pruefe_relatives_topic` |
| T3 | Client-IDs `<basis>-team<n>-sim`, `<basis>-team<n>-bridge`, `<basis>-dozent` (bis 26 Zeichen, siehe P10) | E1 | `topics.client_id` |
| T4 | Standardwerte der sechs DPT an der Original-Bridge ausgerichtet (`ON`/`OFF`, `INCREASE`/`DECREASE`, `UP`/`DOWN`, `UP:n`/`DOWN:n`/`STOP`, 0–100, 0–360); Werte ausserhalb des Bereichs werden abgelehnt, nicht begrenzt; Wertübersetzung `{MQTT-Wert: Standardwert}`; Eindeutigkeit der Rückrichtung richtungsabhängig gemäss E16 | E13, E16 | `dpt`, `mapping` |
| T5 | Überschneidung mit eingebauten Bridge-Funktionen (GA 0/0/1–0/0/15 und deren Topics) ist ein Validierungsfehler | Gesamtarchitektur 2.C, P7 | `mapping.pruefe_konfiguration` |
| T6 | JSON-Austauschformat `transferarbeit-ga-mapping`, Formatversion 1; dasselbe Format für die aktive Bridge-Konfiguration | E4, E15 | `import_export` |
| T7 | SQLite-Schema Version 1 (`PRAGMA user_version = 1`) gemäss Gesamtarchitektur 4.2, ergänzt um `team_mappings.name` und `position` | E3, E5, E8 | `datenbank` |
| T8 | Eine SQLite-Verbindung pro Aufruf (nie zwischen Threads geteilt); zusammengehörige Änderungen in einer Transaktion; Versionsprüfung bei Vorlagen und Team-Mappings | E3, AP1.3 | `datenbank` |

## Bereits vorher festgelegte Rahmenbedingungen

Diese Punkte wurden vor AP2 festgelegt und gelten weiterhin:

- Die vier Dateien in `original/` sind unveränderlich. Übernommener Code entsteht neu in `src/`.
- Projektstruktur gemäss AP0 (`src/simulator`, `src/bridge`, `src/dozent`, `src/common`, `src/web`, `config/`, `tests/`, `scripts/`).
- Python 3.14.4, virtuelle Umgebung `%USERPROFILE%\.venvs\transferarbeit-ga` ausserhalb von OneDrive.
- pywebview 6.2.1 (Dozenten-GUI), `xknx==3.20.0`, Paho MQTT (`paho-mqtt>=2.0`), SQLite.
- Maximal 10 Teams.
- Hallenbad-Simulator und KNX-MQTT-Bridge werden additiv erweitert, nicht neu entwickelt. Die Bridge bleibt eine Tkinter-Anwendung.
- `Python_und_MQTT.py` ist reine Referenz; `sabotage_lernplattform_automatisiert_True_statt_true.py` gehört nicht zum Funktionsumfang.

## Entscheidungen im Detail

### E1 – Bridge auf dem Team-PC

**Begründung:** Das Original verbindet sich mit KNX Virtual unter `127.0.0.1:3671`. KNX Virtual
und das ETS-Projekt sind pro Team lokal installiert.

**Auswirkungen:**
- Pro Team läuft genau eine Bridge auf dem eigenen PC.
- Die Dozenten-Anwendung hat keinen direkten Zugriff auf KNX; KNX-Zustände erreicht sie nur über MQTT.
- Die Bridge muss als eigenständige Anwendung auf die Team-PCs verteilt werden (siehe E10).
- Jede Bridge benötigt eine eindeutige MQTT-Client-ID. Die feste Client-ID des Originals
  (`B-TGA-23-T-a-KNX-Bridge`) würde bei mehreren Bridges am selben Broker zu gegenseitigen
  Verbindungsabbrüchen führen.

### E2 – Teamnummer in allen Topics

**Begründung:** Trennung der Teams auf einem gemeinsamen Broker; der Simulator verwendet bereits
`…/team{n}/hallenbad/…`.

**Auswirkungen:**
- Das Topic-Präfix lautet `<basis>/team<n>/` mit `n` = 1–10.
- Die Topics der bestehenden Bridge-Funktionen erhalten zusätzlich das Teamsegment
  (Original: `B-TGA-23-T-a/Beleuchtung/…`, neu: `B-TGA-23-T-a/team3/Beleuchtung/…`).
  Übungen, die die Original-Topics ohne Teamsegment verwenden, müssen angepasst werden.
- Mappings speichern Topics relativ; das Teampräfix wird von der Anwendung ergänzt.
- Eine Betriebsart ohne Teamsegment ist nicht vorgesehen.

### E3 – SQLite für die Dozenten-Anwendung, JSON für die Bridge

**Begründung:** Die Dozenten-Anwendung verwaltet zusammenhängende, veränderliche Daten (Teams,
Broker, Vorlagen, Team-Mappings). Die Bridge läuft auf anderen PCs und kann eine SQLite-Datei des
Dozenten-PCs nicht sinnvoll mitbenutzen.

**Auswirkungen:**
- Nur die Dozenten-Anwendung liest und schreibt die Datenbank (ein einziger Schreiber).
- Die Bridge benötigt keinen Datenbankzugriff; sie liest eine JSON-Konfiguration.
- Simulatoren erhalten ihre Parameter beim Start von der Dozenten-Anwendung.

### E4 – JSON-Import/-Export, keine Live-Verteilung

**Begründung:** Einfacher und nachvollziehbarer Ablauf. Eine Verteilung über den öffentlichen
Broker wäre für alle lesbar und überschreibbar (E12).

**Auswirkungen:**
- Ein gemeinsames, versioniertes JSON-Format für Mappings (Vorlagen und Team-Mappings).
- Mapping-Änderungen gelangen per Export → Dateiübergabe → Import bzw. Laden in der Bridge auf den Team-PC.
- Die Dateiübergabe an die Team-PCs ist ein manueller Schritt.

### E5 – Datenbank unter `%LOCALAPPDATA%\Transferarbeit-GA\`

**Begründung:** AP1.2 und AP1.3 haben gezeigt, dass SQLite-Dateien nicht in OneDrive liegen
sollen (Dateisperren, getrennte Synchronisierung von `-wal`/`-shm`). Der Ort ist pro Benutzer
beschreibbar, auch für eine spätere EXE.

**Auswirkungen:**
- Die Anwendung legt den Ordner bei Bedarf an.
- Sicherung der Daten über den JSON-Export (E4).

### E6 – Abfrage im Sekundentakt

**Begründung:** Entspricht dem in AP1.3 geprüften Muster (JavaScript ruft Python auf, Python
antwortet). Kein Zugriff aus dem MQTT-Thread auf das Fenster.

**Auswirkungen:**
- Anzeigeverzögerung bis ca. 1 s.
- Python hält die zuletzt empfangenen Werte im Arbeitsspeicher; eine Abfrage liefert eine Kopie.

### E7 – Getrennte `set`- und `status`-Topics

**Begründung:** Entspricht dem Muster der Original-Bridge. Verhindert Rückkopplungsschleifen bei
bidirektionalen Zuordnungen ohne zusätzliche Echo-Unterdrückung.

**Auswirkungen:**
- MQTT→KNX: Die Bridge abonniert `…/set`.
- KNX→MQTT: Die Bridge veröffentlicht auf `…/status`.
- Bidirektional: beide Topics; die Bridge reagiert nie auf ihre eigenen `status`-Meldungen.

#### E7.1 – Präzisierung (verbindlich, 20.11.2026)

- Die bestehenden MQTT-Topics des Hallenbad-Simulators bleiben **unverändert**:
  - Befehle weiterhin unter `…/steuerung/…`,
  - Zustände weiterhin unter `…/status/…`,
  - bestehende Messwert-Topics bleiben erhalten.
- Die Regel mit getrennten `set`- und `status`-Topics gilt für die **KNX-MQTT-Bridge** und für
  **neu eingeführte Topics**.
- Bestehende Simulator-Topics werden **nicht** nur zur Vereinheitlichung umbenannt.
- Die Dozenten-GUI muss **beide Topic-Strukturen** korrekt überwachen und darstellen können.

### E8 – Unabhängige Kopie beim Zuweisen einer Vorlage

**Begründung:** Änderungen an einer gemeinsamen Vorlage dürfen kein Team unbemerkt verändern.

**Auswirkungen:**
- Ein Team-Mapping speichert, von welcher Vorlage und welcher Vorlagenversion es abgeleitet wurde.
- Spätere Vorlagenänderungen wirken nur durch erneutes, ausdrückliches Zuweisen.

### E9 – Ein Prozess pro Simulator

**Begründung:** Das Original ist bereits für einen Prozess pro Team gebaut (Teamnummer als
Startargument, Zustand in globalen Variablen). So bleibt der Eingriff in das Original minimal.

**Auswirkungen:**
- Die Dozenten-Anwendung startet und überwacht bis zu 10 Simulator-Prozesse.
- Ein Absturz oder Stopp betrifft nur ein Team.
- Der Simulator benötigt eine additive Erweiterung für ein kontrolliertes Beenden (siehe
  [gesamtarchitektur.md, Kapitel 5.3](gesamtarchitektur.md#53-simulator-kontrolliert-beenden)).
- Speicherbedarf von bis zu 10 Python-Prozessen (nicht gemessen).

### E10 – Zwei Windows-Anwendungen, EXE erst nach Machbarkeitstests

**Begründung:** Die Team-PCs benötigen nur die Bridge, nicht pywebview/WebView2. Die
EXE-Paketierung ist noch nicht geprüft.

**Auswirkungen:**
- Dozenten-Anwendung (enthält den Simulator-Start) und Bridge werden getrennt bereitgestellt.
- Der Start der Simulatoren aus einer EXE heraus muss geprüft werden (siehe P3).
- Bis zur EXE-Erstellung werden beide Anwendungen aus der virtuellen Umgebung gestartet.

### E11 – Einheitliches Rückgabeformat

**Begründung:** In AP1.3 erfolgreich eingesetzt (T7, T10a–T10d).

**Auswirkungen:**
- Erfolg: `{"ok": true, "daten": …}`; Fehler: `{"ok": false, "fehler": "verständlicher Text"}`.
- Interne Fehlerdetails nur im Log, nicht in der Oberfläche.

### E12 – Keine MQTT-Zugangsdaten, öffentlicher Testbroker

**Begründung:** Grundumfang für den Unterricht; entspricht den Originalen (`test.mosquitto.org`).

**Auswirkungen und Sicherheitsrisiko:**
- Verbindung ohne Benutzer, Passwort und TLS: Alle Nachrichten sind unverschlüsselt und für
  jeden lesbar.
- Jeder Teilnehmer des Brokers kann in die Topics jedes Teams schreiben, auch Befehle an
  Simulatoren und Bridges senden. Es gibt **keine echte Zugriffstrennung** zwischen Teams.
- Es dürfen **keine vertraulichen oder personenbezogenen Daten** übertragen werden.
- Verfügbarkeit und Verhalten des öffentlichen Brokers sind nicht garantiert.
- Eine Absicherung (eigener Broker mit Benutzern, Zugriffsregeln, TLS) ist nicht Teil des Grundumfangs.

### E13 – Sechs unterstützte DPT

**Begründung:** Genau die DPT, die das bestehende ETS-Projekt bzw. die Original-Bridge verwendet.

| DPT | Bedeutung (Original-Bridge) |
|---|---|
| `1.001` | Schalten EIN/AUS |
| `1.007` | Schritt (Rollladen/Jalousie SCHRITT/STOP) |
| `1.008` | Auf/Ab (Rollladen/Jalousie BEWEGEN) |
| `3.007` | Dimmen relativ (Richtung + Schrittweite) |
| `5.001` | Prozent 0–100 % (Feedback) |
| `5.003` | Winkel 0–360° (Lamellenwinkel) |

**Auswirkungen:** Mappings mit anderen DPT werden bei der Prüfung abgelehnt.

### E14 – Zeitbudget (angepasst 20.11.2026)

**Stand:** Gesamtbudget **15 Arbeitstage**, davon **0,25 verbraucht**, **14,75 verfügbar**.

**Verlauf:** Ursprünglich 10 Arbeitstage (0,25 verbraucht, 9,75 verfügbar). Die damalige
Schätzung der Muss-Arbeitspakete (rund 9,5 Tage ohne AP2/AP2.1) war knapp. Der Auftraggeber hat
das Budget um 5 Arbeitstage erhöht.

**Auswirkungen:**
- Die bisherigen Muss-Ziele bleiben unverändert bestehen.
- Die zusätzlichen 5 Arbeitstage sind für Qualitätssicherung und Stabilisierung reserviert:
  gründlichere Machbarkeitstests, Stabilisierung der Simulator-Prozesssteuerung, Fehlerbehandlung
  und Wiederanlauf, Tests der Dozenten-GUI mit mehreren Teams, Mapping-Validierung und
  DPT-Umwandlung, Integrationstests, Fehlerbehebung sowie Installations- und Bedienungsdokumentation.
- Die zusätzlichen Tage sind keine Erweiterung des Funktionsumfangs. Optionale Funktionen werden
  erst aufgenommen, wenn die Muss-Ziele zuverlässig erfüllt sind.
- Der aktualisierte Zeitplan ist in
  [AP2.1_architektur.md](../arbeitspakete/AP2.1_architektur.md#aktualisierter-projektzeitplan-15-arbeitstage)
  dokumentiert.

### E15 – Neustartfeste Mapping-Konfiguration (neu, 20.11.2026)

**Entscheidung:** Die letzte gültige Mapping-Konfiguration muss Neustarts überdauern.

**Verbindliche Regeln:**
1. Neue Konfigurationen werden vor der Übernahme vollständig validiert.
2. Bei ungültigen Konfigurationen bleibt die bisherige aktive Konfiguration unverändert.
3. Gültige Konfigurationen werden dauerhaft gespeichert.
4. Erst nach erfolgreicher Validierung und Übernahme wird eine neue Konfiguration zur aktiven und
   dauerhaft gespeicherten Konfiguration.
5. Beim Neustart wird die zuletzt gespeicherte gültige Konfiguration geladen.
6. Die Speicherung erfolgt atomar, damit ein Programmabbruch während des Speicherns die bisherige
   gültige Konfiguration nicht beschädigt.

Eine zusätzliche komplexe Versionsverwaltung oder Backup-Architektur ist im aktuellen
Projektumfang nicht erforderlich.

**Begründung:** Die Bridge auf dem Team-PC soll nach einem Neustart ohne erneutes Laden einer
Datei mit der zuletzt gültigen Zuordnung weiterarbeiten. Ein Abbruch während des Speicherns darf
keinen unbrauchbaren Zustand hinterlassen.

**Auswirkungen:**
- Bridge: gespeicherte aktive Konfiguration auf dem Team-PC; Umsetzung in
  [gesamtarchitektur.md, Kapitel 6.6](gesamtarchitektur.md#66-gültige-und-ungültige-konfigurationen-leitplanke-3-e15).
- Dozenten-Anwendung: Übernahme in SQLite als eine Transaktion (SQLite-Transaktionen sind atomar).
- Die offene Prüfung P5 ist damit entschieden. Der Nachweis des atomaren Speicherns unter Windows
  ist als P9 vorgesehen.

### E16 – Richtungsabhängige Wertübersetzung (neu, 20.11.2026)

**Entscheidung (verbindliche Regeln):**
1. **MQTT → KNX:** Mehrere MQTT-Werte dürfen auf denselben KNX-Wert abgebildet werden.
   Beispiel: `STEP_DOWN` und `STOP` dürfen beide auf `INCREASE` abgebildet werden.
2. **KNX → MQTT:** Die Übersetzung muss eindeutig umkehrbar sein. Mehrere MQTT-Werte dürfen nicht
   denselben KNX-Wert verwenden.
3. **Bidirektional:** Es muss ebenfalls eine eindeutige Umkehrung möglich sein.
4. Die bestehenden Übersetzungen der Original-Bridge, insbesondere `STEP_UP` und `STEP_DOWN`,
   müssen weiterhin funktionieren.

**Begründung:** Die Original-Bridge sendet auf der Schritt-Gruppenadresse für `STOP` dasselbe Bit
wie für `STEP_DOWN` (P11). Für Befehle (MQTT → KNX) ist diese Mehrfachbelegung fachlich richtig;
für Statusmeldungen (KNX → MQTT) wäre nicht bestimmbar, welcher MQTT-Wert gemeldet werden soll.

**Auswirkungen:**
- `mapping.pruefe_zuordnung` prüft die Eindeutigkeit nur bei `knx_zu_mqtt` und `bidirektional`
  (sowie bei ungültiger Richtung); `dpt.pruefe_uebersetzung` hat dafür den Parameter
  `eindeutig` (Standard `True`).
- Die Eindeutigkeit wird nach der KNX-Rundung beurteilt (z. B. 180° und 181° bei DPT 5.003 gelten
  als derselbe KNX-Wert).
- Alle übrigen Regeln der Übersetzung (gültige Zielwerte, kein umgedeuteter Standardwert,
  keine leere Tabelle) gelten in allen Richtungen.
- Wird die Richtung einer Zuordnung später geändert, wird sie erneut geprüft; eine mehrdeutige
  Übersetzung ist dann nur noch bei `mqtt_zu_knx` zulässig.

### E17 – Retained-Meldungen des Simulators (neu, 21.11.2026)

**Entscheidung:**
- Bestehende Simulator-Topics bleiben unverändert.
- Messwerte und bestehende `status/`-Topics werden **nicht** zusätzlich retained (wie im Original).
- Nur der neue Online-Status `…/team<n>/simulator/status` wird **retained mit QoS 1** publiziert.
- Der Last Will meldet retained `offline`.

**Auswirkungen:** Ein neu verbundener Beobachter (z. B. die Dozenten-Anwendung) erhält sofort den
Online-Status jedes Simulators, Messwerte aber erst mit dem nächsten Simulationsschritt
(Standardintervall 5 s). Umgesetzt in AP4 (`src/simulator/hallenbad.py`, T1).

### E18 – Fehlgeschlagene Erstverbindung des Simulators (neu, 21.11.2026)

**Entscheidung:**
- Schlägt die erste Verbindung zum Broker fehl, endet der Simulator mit **Exit-Code 2** (wie in AP4 umgesetzt).
- Die Dozenten-Anwendung erkennt und meldet diesen Fehler (AP5).
- AP5 erhält die Möglichkeit zu **begrenzten** automatischen Neustartversuchen; **keine endlose Neustartschleife**.
- Anzahl und Zeitabstände der Neustartversuche werden in AP5 festgelegt.

**Auswirkungen:** Im laufenden Betrieb verbindet sich der Simulator nach einem Verbindungsabbruch
selbst neu (Paho); E18 betrifft nur die erste Verbindung nach dem Start.

### E19 – Startwerte des Simulators (neu, 21.11.2026)

**Entscheidung:**
- Die Standardwerte bleiben identisch mit dem Original.
- Keine unbegründeten fachlichen Grenzwerte für `temp_aussen`, `wind` und `betriebsstunden`.
- Technische Validierung gegen falsche Datentypen, NaN und Inf ist zulässig.

**Umsetzung (AP4):**

| Startwert | Prüfung | Begründung |
|---|---|---|
| `temp_wasser` 22–32, `temp_luft` 15–35, `co2` 400–2500, `feuchte` 20–90, `ph` 6,5–8,0, `chlor` 0,1–2,0 | Bereich | identisch mit der Begrenzung, die das Original in jedem Schritt anwendet |
| `temp_aussen`, `wind`, `betriebsstunden` | kein Bereich | E19 (im Original nicht begrenzt; `wind` wird vom Original nach jedem Schritt auf ≥ 0 gesetzt) |
| alle | Zahl (kein `bool`), endlich als Gleitkommazahl | technisch: NaN, Inf und zu grosse Ganzzahlen würden die Berechnung stören (Überlauf) |
| `co2`, `betriebsstunden` | ganze Zahl | Datentyp wie im Original |

## Offene technische Prüfungen

Technische Prüfungen mit ihrem aktuellen Stand. Sie sind **keine Entscheidungen**; offene Teile
werden in den genannten Arbeitspaketen geprüft. Die Nummern gelten auch in der Gesamtarchitektur.

| Nr. | Prüfung | Stand | Offen in |
|---|---|---|---|
| P1 | Installation und Grundfunktion von `paho-mqtt` und `xknx==3.20.0` unter Python 3.14.4 | **nachgewiesen** in AP1.4 (paho-mqtt 2.2.0, xknx 3.20.0); **offen:** Verbindung zu KNX Virtual (K4) | Team-PC / AP7 |
| P2 | EXE-Paketierung (PyInstaller, onedir): Dozenten-Anwendung mit pywebview/pythonnet/WebView2; Bridge mit Tkinter und xknx | **grundsätzlich nachgewiesen** in AP1.4 (Testprogramme); **offen:** eigentliche Anwendungen, andere PCs | AP10 |
| P3 | Start der Simulator-Prozesse aus der EXE heraus (in einer EXE ist `sys.executable` die EXE selbst) | **nachgewiesen** in AP1.4 mit Testprogramm | AP10 |
| P4 | Kontrolliertes Beenden des Simulators über stdin unter Windows inkl. sauberem MQTT-Disconnect; erzwungenes Beenden als Rückfall | **nachgewiesen** durch AP4: `stop` und Ende von stdin → `offline`, Trennen, Exit-Code 0; Absturz der Eltern-Anwendung → Simulator beendet sich selbst; harter Abbruch → Last Will `offline` (echter Broker) | – |
| P5 | ~~Ob die «letzte gültige Konfiguration» der Bridge nur während der Laufzeit gilt oder auch einen Neustart überdauern soll~~ | **entschieden durch E15** (neustartfest) | – |
| P6 | Umwandlung der sechs DPT bei allgemeinen Zuordnungen über xknx (insbesondere `3.007` und `5.003`) | **teilweise:** lokale Umwandlung und Rundung in AP3 nachgewiesen (T4); **offen:** Telegramme an KNX | AP7 |
| P7 | Erkennung von Überschneidungen zwischen allgemeinen Zuordnungen und den eingebauten Bridge-Funktionen | **umgesetzt** als Validierung in AP3 (T5); **offen:** Verhalten in der laufenden Bridge | AP7 |
| P8 | Speicher- und CPU-Bedarf von 10 gleichzeitigen Simulator-Prozessen | **nachgewiesen** durch AP4 (Einzelmessung, 10 Prozesse, Intervall 5 s, MQTT nachgebildet): je Interpreter 31,1–31,6 MB, zusammen 314 MB, zusätzlich je 4,1 MB für das venv-Startprogramm; CPU 0,39 s in 20 s (≈ 2 % eines Kerns); Stopp aller 10 mit Exit-Code 0. Bestätigung mit echtem Broker im Gesamttest | AP9 (Bestätigung) |
| P9 | Atomares Speichern der aktiven Mapping-Konfiguration unter Windows (E15): bisherige gültige Datei bleibt bei Abbruch während des Speicherns intakt; Laden nach Neustart | **nachgewiesen** in AP3 (inkl. echtem Prozessabbruch) | – |
| P10 | **Neu:** Client-IDs bis 26 Zeichen (T3); MQTT 3.1.1 garantiert nur 23 Zeichen. Standardkonforme, eindeutige Client-ID bei der Bridge-Integration prüfen | offen | AP7 |
| P11 | Auf der Schritt-GA sendet `STOP` der Original-Bridge dasselbe Bit wie `STEP_DOWN` (xknx Cover). Eine eindeutige Übersetzung für DPT 1.007 kann deshalb nur `STEP_UP`/`STEP_DOWN` abbilden, nicht zusätzlich `STOP` | **entschieden durch E16** und in AP3 umgesetzt: `STOP` zusätzlich zulässig bei MQTT → KNX; bei KNX → MQTT und bidirektional abgelehnt | – |

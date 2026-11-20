# Entscheidungsprotokoll – Architektur

Projekt: KI-gestützte Erweiterung der Gebäudeautomation-Lernumgebung

| | |
|---|---|
| **Stand** | 20.11.2026 |
| **Status** | Entscheidungen E1–E15 vom Auftraggeber bestätigt und verbindlich (E7 präzisiert, E14 angepasst, E15 neu – siehe «Änderungsverlauf») |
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

## Änderungsverlauf

| Datum | Entscheidung | Änderung |
|---|---|---|
| 20.11.2026 | E1–E14 | vom Auftraggeber bestätigt (Ergebnis AP2) |
| 20.11.2026 | E7 | **präzisiert** durch E7.1: Bestehende Simulator-Topics bleiben unverändert; `set`/`status` gilt für die Bridge und neu eingeführte Topics |
| 20.11.2026 | E14 | **angepasst**: Gesamtbudget von 10 auf 15 Arbeitstage erhöht; Verbrauch unverändert 0,25 Tage. Ursprünglicher Wortlaut: «Bisher sind 0,25 von insgesamt 10 Arbeitstagen verbraucht.» |
| 20.11.2026 | E15 | **neu**: neustartfeste, atomar gespeicherte Mapping-Konfiguration; die offene Prüfung P5 ist damit entschieden |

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

## Offene technische Prüfungen

Diese Punkte sind **nicht entschieden bzw. nicht nachgewiesen** und werden in den genannten
Arbeitspaketen geprüft. Die Nummern gelten auch in der Gesamtarchitektur.

| Nr. | Prüfung | Vorgesehen in |
|---|---|---|
| P1 | Installation und Grundfunktion von `paho-mqtt` und `xknx==3.20.0` unter Python 3.14.4 (bisher nicht installiert, nicht getestet) | AP1.4 |
| P2 | EXE-Paketierung (PyInstaller, onedir): Dozenten-Anwendung mit pywebview/pythonnet/WebView2; Bridge mit Tkinter und xknx | AP1.4 |
| P3 | Start der Simulator-Prozesse aus der EXE heraus (in einer EXE ist `sys.executable` die EXE selbst) | AP1.4 / AP10 |
| P4 | Kontrolliertes Beenden des Simulators über stdin unter Windows inkl. sauberem MQTT-Disconnect; erzwungenes Beenden als Rückfall | AP4 |
| P5 | ~~Ob die «letzte gültige Konfiguration» der Bridge nur während der Laufzeit gilt oder auch einen Neustart überdauern soll~~ – **entschieden durch E15** (neustartfest) | erledigt |
| P6 | Umwandlung der sechs DPT bei allgemeinen Zuordnungen über xknx (insbesondere `3.007` und `5.003`) | AP7 |
| P7 | Erkennung von Überschneidungen zwischen allgemeinen Zuordnungen und den eingebauten Bridge-Funktionen | AP7 |
| P8 | Speicher- und CPU-Bedarf von 10 gleichzeitigen Simulator-Prozessen | AP4 / AP9 |
| P9 | Atomares Speichern der aktiven Mapping-Konfiguration unter Windows (E15): bisherige gültige Datei bleibt bei Abbruch während des Speicherns intakt; Laden nach Neustart | AP3 / AP7 |

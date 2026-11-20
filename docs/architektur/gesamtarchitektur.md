# Gesamtarchitektur

Projekt: KI-gestützte Erweiterung der Gebäudeautomation-Lernumgebung

| | |
|---|---|
| **Stand** | 20.11.2026 |
| **Status** | verbindlich auf Basis der Entscheidungen E1–E15 (inkl. Präzisierung E7.1) |
| **Entscheidungen** | [entscheidungsprotokoll.md](entscheidungsprotokoll.md) |

Verweise wie (E7) beziehen sich auf das Entscheidungsprotokoll, (P4) auf dessen offene
technische Prüfungen. Abschnitte, die als **Umsetzungsentwurf** gekennzeichnet sind,
beschreiben die vorgesehene Umsetzung und können sich in den Arbeitspaketen im Detail noch ändern.

## 1. Komponenten und Verantwortlichkeiten

| Komponente | Läuft auf | Technik | Verantwortung |
|---|---|---|---|
| **Dozenten-Anwendung** | Dozenten-PC | pywebview 6.2.1 (HTML/JS) + Python, SQLite | Teamverwaltung (max. 10), Broker-Konfiguration, Simulatoren starten/stoppen, Überwachung der MQTT-Kommunikation und Zustände, Anzeige der KNX-Aktorzustände je Team, Verwaltung der Mapping-Vorlagen und Team-Mappings, JSON-Import/-Export |
| **Hallenbad-Simulator** | Dozenten-PC, 1 Prozess pro Team (E9) | Python, Paho MQTT | Simulation des Hallenbads gemäss Original inkl. automatischem Filterfehler; Messwerte und Zustände über MQTT; Steuerung über MQTT |
| **KNX-MQTT-Bridge** | Team-PC, 1 pro Team (E1) | Python, Tkinter, xknx 3.20.0, Paho MQTT | Bestehende Funktionen (Licht, Dimmer, Rollladen, Jalousie); zusätzlich allgemeine MQTT↔KNX-Zuordnungen aus JSON (E3) |
| **KNX Virtual + ETS-Projekt** | Team-PC | extern | KNX-Anlage, erreichbar unter `127.0.0.1:3671` (E1) |
| **MQTT-Broker** | extern | öffentlicher Testbroker (E12) | Nachrichtenaustausch zwischen Dozenten-PC und Team-PCs |
| **Gemeinsame Module** | in beiden Anwendungen | Python (`src/common/`) | Topics, MQTT-Hilfsfunktionen, Mapping-Modell und -Prüfung, DPT und Wertübersetzung, JSON-Import/-Export, Datenbankzugriff, Konfiguration |

### 1.1 Erhalt der bestehenden Funktionen

- Simulator und Bridge werden aus `original/` nach `src/` kopiert und dort **additiv** erweitert.
  Die Dateien in `original/` bleiben unverändert.
- **Simulator:** Simulationslogik, Messwerte, Steuer-Topics (`steuerung/ventilator`, `heizung`,
  `pumpe`, `reset`) und der automatische Filterfehler bleiben erhalten.
- **Bridge:** Die bestehenden Funktionen für Büro, Flur, Hauptschalter, Dimmer, Rollladen und
  Jalousie (GA 0/0/1–0/0/15) bleiben erhalten. Neue Funktionen werden in eigene Module ausgelagert;
  die Hauptdatei wird nur an wenigen, klar gekennzeichneten Stellen ergänzt.

### 1.2 Umsetzungsentwurf: Modulstruktur

```
src/
├── common/      topics · mqtt_hilfe · mapping · dpt · import_export · datenbank · konfiguration
├── simulator/   hallenbad.py (Kopie des Originals + Startparameter, Stopp, Status)
├── bridge/      knx_mqtt_bridge.py (Kopie des Originals + Aufrufe der Erweiterungen)
│                konfiguration · mapping_engine · tab_zuordnungen
├── dozent/      app (Start pywebview) · api · prozesse · monitor · teams · mappings
└── web/         index.html · app.js · style.css (Oberfläche der Dozenten-Anwendung)
config/          Beispielkonfigurationen ohne Zugangsdaten
```

## 2. Kommunikation zwischen Dozenten-PC und Team-PCs

```
┌─────────────────────────── Dozenten-PC ───────────────────────────┐
│  Dozenten-Anwendung                                               │
│   web/ (JS) ──Abfrage 1 s (E6)──► Python-API ──► SQLite (E3, E5)  │
│                                     │      │                      │
│                       Prozessverwaltung    MQTT-Monitor           │
│                       │ start/stop (E9)    │ abonniert            │
│        ┌──────────┐ ┌──────────┐   ┌──────────┐                   │
│        │Sim team1 │ │Sim team2 │ … │Sim teamN │                   │
│        └────┬─────┘ └────┬─────┘   └────┬─────┘                   │
└─────────────┼────────────┼──────────────┼──────────────┼──────────┘
              ▼            ▼              ▼              ▼
        ╔══════════ öffentlicher MQTT-Broker (E12) ══════════╗
        ╚════════════════════════════════════════════════════╝
              ▲                                   ▲
┌─────────────┴── Team-PC 1 ─────────┐   ┌────────┴──── Team-PC N ────┐
│ Bridge (Tkinter)                   │ … │ Bridge (Tkinter)           │
│  ⇅ 127.0.0.1:3671 KNX Virtual (E1) │   │  ⇅ 127.0.0.1:3671          │
│  bridge.json + Mapping-JSON (E3)   │   │  bridge.json + Mapping-JSON│
└────────────────────────────────────┘   └────────────────────────────┘

 Konfiguration: Dozenten-Anwendung ──JSON-Export──► Datei ──► Bridge (E4, manuell)
```

| Verbindung | Inhalt | Weg |
|---|---|---|
| Dozenten-Anwendung ↔ Simulator | Start, Stopp | lokal: Prozess starten, Stoppbefehl über stdin (Kapitel 5.3) |
| Dozenten-Anwendung ↔ Simulator | Messwerte, Steuerbefehle | MQTT |
| Dozenten-Anwendung ↔ Bridge | KNX-Aktorzustände, Online-Status | MQTT (`status`-Topics) |
| Dozenten-Anwendung → Bridge | Mappings, Konfiguration | JSON-Datei, manuelle Übergabe (E4) |
| Bridge ↔ KNX Virtual | Telegramme | KNXnet/IP Tunneling `127.0.0.1:3671` |
| Simulator ↔ Bridge | – | keine direkte Verbindung |

## 3. MQTT-Topic-Struktur

### 3.1 Aufbau

```
<basis>/team<n>/<bereich>/<pfad>/<set|status>
```

- `<basis>`: wie in den Originalen `B-TGA-23-T-a`.
- `team<n>`: `team1` bis `team10`, wird automatisch ergänzt (E2).
- **Bridge und neu eingeführte Topics:** Befehle und Statusmeldungen haben getrennte Topics
  `…/set` und `…/status` (E7, E7.1).
- **Simulator:** Die bestehenden Topics bleiben unverändert (`…/steuerung/…`, `…/status/…`,
  Messwert-Topics) und werden nicht zur Vereinheitlichung umbenannt (E7.1).
- Mappings speichern Topics **relativ** zum Teampräfix (z. B. `Beleuchtung/Erdgeschoss/Buero/EIN_AUS`).
  Eine Vorlage passt so für alle Teams.

### 3.2 Beispiele

| Quelle | Topic | Herkunft |
|---|---|---|
| Simulator, Messwert | `B-TGA-23-T-a/team3/hallenbad/wasser/ph` | Original |
| Simulator, Steuerung | `B-TGA-23-T-a/team3/hallenbad/steuerung/pumpe` | Original |
| Bridge, Befehl | `B-TGA-23-T-a/team3/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/set` | Original + Teamsegment (E2) |
| Bridge, Status | `B-TGA-23-T-a/team3/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/status` | Original + Teamsegment (E2) |
| Bridge, allgemeine Zuordnung | `B-TGA-23-T-a/team3/<relatives Topic>/set` bzw. `/status` | neu |

**Simulator-Topics (verbindlich, E7.1):** Die bestehenden Topics des Simulators bleiben
unverändert erhalten (Leitplanke 1):

| Art | Topics im Original | Beispiel |
|---|---|---|
| Befehle | `…/hallenbad/steuerung/<x>` (`ventilator`, `heizung`, `pumpe`, `reset`) | `…/team3/hallenbad/steuerung/heizung` |
| Zustände | `…/hallenbad/status/<x>` (`ventilator`, `heizung`) | `…/team3/hallenbad/status/heizung` |
| Messwerte | `…/hallenbad/alarm`, `wetter/…`, `schwimmhalle/…`, `wasser/…`, `energie/…` | `…/team3/hallenbad/wasser/ph` |

Die Regel `…/set` / `…/status` (E7) gilt für die Bridge und neu eingeführte Topics, nicht für
die bestehenden Simulator-Topics.

**Umsetzungsentwurf (neu eingeführte Topics, Detailnamen in AP3/AP4/AP7 festzulegen):**
Online-Status von Simulator und Bridge über einen Last Will, gemäss E7 als `status`-Topic, z. B.
`B-TGA-23-T-a/team3/simulator/status` bzw. `B-TGA-23-T-a/team3/bridge/status`
mit `online`/`offline` (retained). Diese Topics liegen ausserhalb von `…/hallenbad/…`, damit die
bestehende Simulator-Struktur unverändert bleibt.

### 3.3 Client-IDs

Jede Verbindung erhält eine eindeutige Client-ID, z. B. `<basis>-team<n>-bridge`,
`<basis>-team<n>-sim`, `<basis>-dozent`. Damit wird der Konflikt der festen Client-ID der
Original-Bridge behoben (E1).

### 3.4 Abonnements

- Simulator und Bridge abonnieren ausschliesslich Topics ihres eigenen Teampräfixes.
- Die Bridge reagiert nur auf `…/set`, nie auf `…/status` (E7, keine Rückkopplung).
- Die Dozenten-Anwendung abonniert Topics aller Teams (z. B. `<basis>/+/…`) und ermittelt das
  Team aus dem zweiten Topic-Segment.
- Die Dozenten-Anwendung muss **beide Topic-Strukturen** überwachen und darstellen (E7.1):
  - Simulator: `…/hallenbad/steuerung/…`, `…/hallenbad/status/…` und die Messwert-Topics,
  - Bridge und neue Topics: `…/set` und `…/status`.

  Die Zuordnung eines Topics zu «Simulator» oder «Bridge» erfolgt über das dritte Segment
  (`hallenbad` bzw. Bereiche der Bridge und `simulator`/`bridge` für den Online-Status).

## 4. Datenhaltung

### 4.1 Aufteilung (E3, E4, E5)

| Ablage | Inhalt | Ort |
|---|---|---|
| **SQLite** (nur Dozenten-Anwendung) | Teams, Broker-Einstellungen, Simulator-Startwerte, Mapping-Vorlagen, Team-Mappings | `%LOCALAPPDATA%\Transferarbeit-GA\` |
| **JSON** Bridge-Konfiguration | Team, Broker, Port, KNX-Gateway, Pfad zur Mapping-Datei | Team-PC |
| **JSON** aktive Mapping-Konfiguration der Bridge | zuletzt gültige, übernommene Zuordnungen (E15) | Team-PC, Ablageort in AP7 festzulegen |
| **JSON** Mapping-Austausch | Vorlagen und Team-Mappings (Import/Export) | Datei |
| **JSON** Beispiele | Beispielkonfigurationen ohne Zugangsdaten | `config/` im Projekt |

- Nur die Dozenten-Anwendung greift auf die Datenbank zu (ein einziger Schreiber).
- Datenbankzugriff mit einer Verbindung pro Aufruf (in AP1.3 nachgewiesen: 5 parallele Aufrufe
  ohne Fehler, alle Verbindungen geschlossen), Fremdschlüssel pro Verbindung eingeschaltet.
- Zeitstempel als ISO-Text (AP1.2, T8).

### 4.2 Umsetzungsentwurf: Datenbankschema (nicht final, Festlegung in AP3)

```
teams(id, nummer 1–10 UNIQUE CHECK, name, aktiv, sim_startwert, sim_startwerte)
broker(id, name, host, port)
mapping_vorlagen(id, name UNIQUE, beschreibung, version, geaendert)
vorlage_eintraege(id, vorlage_id →, bezeichnung, richtung, topic_relativ, ga, dpt, uebersetzung, aktiv)
team_mappings(id, team_id → UNIQUE, vorlage_id →, vorlage_version, version, geaendert)
team_eintraege(id, team_mapping_id →, … wie vorlage_eintraege …)
Schema-Version: PRAGMA user_version
```

Keine Zugangsdaten in der Datenbank (E12).

## 5. Prozess- und Thread-Modell

### 5.1 Prozesse

| Anwendung | Prozesse | Threads |
|---|---|---|
| Dozenten-Anwendung | 1 | pywebview im Hauptthread; ein Thread pro API-Aufruf (von pywebview, in AP1.3 beobachtet); ein Paho-Thread für die Überwachung |
| Hallenbad-Simulator | 1 pro Team, gestartet von der Dozenten-Anwendung (E9) | wie im Original: Simulations-Thread + Paho-Thread; zusätzlich Lesen von stdin (Kapitel 5.3) |
| Bridge | 1 pro Team-PC (E1) | wie im Original: Tkinter (Hauptthread), Paho-Thread, KNX-Ereignisschleife (eigener Thread) |

### 5.2 Regeln für die Threads

- **Dozenten-Anwendung:** Der Paho-Thread legt empfangene Werte nur in einem mit einer Sperre
  geschützten Speicher ab. Die Python-API liefert bei der Abfrage im Sekundentakt (E6) eine Kopie.
  Keine Datenbankverbindung wird zwischen Threads geteilt.
- **Bridge:** Übergaben zwischen den Threads wie im Original: an KNX über
  `asyncio.run_coroutine_threadsafe`, an Tkinter über `root.after`.

### 5.3 Simulator kontrolliert beenden

**Befund am Original** (`original/hallenbad_mit_filterfehler_Teams.py`, nur gelesen):

| Prüfpunkt | Befund |
|---|---|
| Stoppsignal über stdin | **nicht vorhanden** (kein Lesen von stdin) |
| Signal-/`KeyboardInterrupt`-Behandlung | nicht vorhanden |
| MQTT-Verbindung schliessen (`disconnect`, `loop_stop`) | nicht vorhanden |
| Last Will | nicht vorhanden |
| Hauptschleife | `while True: time.sleep(1)` am Dateiende; Simulations-Thread mit `daemon=True` |

Das Original kann also nur durch Abbrechen des Prozesses beendet werden; die MQTT-Verbindung wird
dabei nicht sauber geschlossen.

**Notwendige kleine additive Erweiterung** (wird in AP4 umgesetzt, **noch nicht implementiert**):

1. Die Hauptschleife `while True: time.sleep(1)` wird ersetzt durch das Lesen von stdin:
   Bei der Zeile `stop` oder bei Ende von stdin wird der Stopp eingeleitet.
2. Beim Stopp: Status `offline` veröffentlichen, `client.loop_stop()`, `client.disconnect()`,
   Prozess mit Exit-Code 0 beenden. Der Simulations-Thread endet als `daemon` mit dem Prozess.
3. Die Dozenten-Anwendung startet den Simulator mit einer Eingabeverbindung (stdin-Pipe), sendet
   zum Beenden `stop` und wartet eine kurze Frist.
4. **Rückfall:** Endet der Prozess nicht innerhalb der Frist, wird er erzwungen beendet.
   Der Broker meldet dann über den Last Will `offline`.
5. Beim Schliessen der Dozenten-Anwendung werden alle laufenden Simulatoren auf diese Weise beendet.

Die Simulationslogik selbst wird dafür nicht verändert. Das Verhalten unter Windows wird in AP4
geprüft (P4).

### 5.4 Konfigurationsänderungen

Änderungen an Broker, Port oder KNX-Gateway werden erst nach einem **Neustart** der betreffenden
Anwendung wirksam (Leitplanke 4). Bei laufenden Simulatoren gilt das pro Simulator-Prozess.

## 6. Mapping-Verwaltung

### 6.1 Begriffe

| Begriff | Bedeutung |
|---|---|
| Mapping-Vorlage | Gemeinsame Sammlung von Zuordnungen, unabhängig von einem Team |
| Team-Mapping | Zuordnungen genau eines Teams (Leitplanke 5); beim Zuweisen einer Vorlage als unabhängige Kopie erstellt (E8) |
| Zuordnung | Ein Eintrag: Bezeichnung, Richtung, relatives Topic, Gruppenadresse, DPT, optionale Wertübersetzung |

### 6.2 Richtungen (E7)

| Richtung | Ablauf in der Bridge |
|---|---|
| MQTT→KNX | `…/set` empfangen → Wert übersetzen → KNX-Telegramm an die Gruppenadresse |
| KNX→MQTT | KNX-Telegramm an die Gruppenadresse → Wert übersetzen → `…/status` veröffentlichen |
| bidirektional | beides; keine Reaktion auf eigene `status`-Meldungen |

Unterstützt werden ausschliesslich die DPT `1.001`, `1.007`, `1.008`, `3.007`, `5.001`, `5.003` (E13).
Die Umwandlung dieser DPT bei allgemeinen Zuordnungen über xknx ist noch zu prüfen (P6).
Wertübersetzungen sind optional (z. B. `EIN`/`AUS` ↔ `1`/`0`; der Simulator verwendet `EIN`/`AUS`,
die Original-Bridge `ON`/`OFF`).

### 6.3 Vorlagen und Teamkopien (E8)

- Zuweisen einer Vorlage an ein Team erzeugt eine unabhängige Kopie und vermerkt Vorlage und Vorlagenversion.
- Spätere Änderungen an der Vorlage verändern bestehende Team-Mappings nicht.
- Eine Vorlage wird nur durch ausdrückliches erneutes Zuweisen für ausgewählte Teams übernommen.

### 6.4 Schutz vor gegenseitigem Überschreiben

1. Jedes Team-Mapping gehört genau einem Team (`team_id` eindeutig, Leitplanke 5).
2. Alle Lese- und Schreibzugriffe auf Teamdaten erfolgen nur mit Angabe des Teams.
3. Änderungen prüfen eine Versionsnummer: Gespeichert wird nur, wenn der Datensatz seit dem Lesen
   nicht verändert wurde; sonst erscheint eine Konfliktmeldung statt eines stillen Überschreibens.
4. Exportierte Team-Mappings enthalten die Teamnummer; die Bridge lädt nur Mappings ihres eigenen Teams.
5. Die Teamtrennung auf dem Broker beruht nur auf Konvention (siehe Kapitel 7.3).

### 6.5 Import/Export (E4)

- Ein gemeinsames JSON-Format mit Formatversion für Vorlagen und Team-Mappings.
- Keine Zugangsdaten im Export.
- Keine automatische Verteilung über MQTT.

### 6.6 Gültige und ungültige Konfigurationen (Leitplanke 3, E15)

Die letzte gültige Mapping-Konfiguration ist **neustartfest** (E15).

**Verbindliche Regeln (E15):**
1. Neue Konfigurationen werden vor der Übernahme vollständig validiert.
2. Bei ungültigen Konfigurationen bleibt die bisherige aktive Konfiguration unverändert.
3. Gültige Konfigurationen werden dauerhaft gespeichert.
4. Erst nach erfolgreicher Validierung und Übernahme wird eine neue Konfiguration zur aktiven und
   dauerhaft gespeicherten Konfiguration.
5. Beim Neustart wird die zuletzt gespeicherte gültige Konfiguration geladen.
6. Die Speicherung erfolgt atomar; ein Programmabbruch während des Speicherns beschädigt die
   bisherige gültige Konfiguration nicht.

Keine zusätzliche Versionsverwaltung oder Backup-Architektur.

**Bridge (Umsetzungsentwurf, Details in AP7):**

```
neue Mapping-Datei laden
  └─► vollständig validieren ──ungültig──► Fehler anzeigen; aktive + gespeicherte Konfiguration unverändert
          │ gültig
          ▼
  atomar speichern: in temporäre Datei im selben Ordner schreiben, auf Datenträger schreiben,
  dann die bisherige Datei in einem Schritt ersetzen (os.replace)
          │ fehlgeschlagen ──► Fehler anzeigen; bisherige Konfiguration bleibt aktiv und gespeichert
          ▼ erfolgreich
  neue Konfiguration aktivieren
```

- **Neustart:** Die Bridge lädt die gespeicherte aktive Konfiguration und validiert sie erneut.
  Ist keine gespeicherte Konfiguration vorhanden oder ist sie nicht lesbar bzw. ungültig (z. B. von
  Hand verändert), laufen nur die bestehenden Funktionen, und der Fehler wird angezeigt.
- **Dozenten-Anwendung:** Ein Import wird vollständig geprüft und nur als Ganzes in **einer
  SQLite-Transaktion** übernommen. Ist er ungültig oder scheitert die Transaktion, wird nichts
  gespeichert; der bisherige Stand bleibt. Die SQLite-Datenbank ist dauerhaft (E5).
- Fehler werden im Tab «Zuordnungen» der Bridge bzw. in der Dozenten-GUI und im Log angezeigt.
- Überschneidungen mit den eingebauten Bridge-Funktionen (gleiche Gruppenadresse oder gleiches
  Topic) werden bei der Prüfung gemeldet (P7).
- Der Nachweis des atomaren Speicherns unter Windows erfolgt in AP3/AP7 (P9).

## 7. Fehlerbehandlung und Sicherheitsgrenzen

### 7.1 Fehlerbehandlung

| Bereich | Regel |
|---|---|
| Python-API der Dozenten-Anwendung | Einheitliches Rückgabeformat `{ok, daten}` / `{ok: false, fehler}` (E11); Eingaben werden in Python geprüft, auch Datentypen (AP1.3, T10c) |
| Unerwartete Fehler | werden abgefangen und protokolliert; die Oberfläche bleibt bedienbar (AP1.3, T10d) |
| Anzeige | Werte nur als Text (`textContent`), kein HTML aus Daten (AP1.3, T10e) |
| Mapping-Prüfung | Gruppenadresse, DPT (E13), Richtung, relatives Topic, Doppelungen, Überschneidungen |
| MQTT | automatische Wiederverbindung; Last Will für den Online-Status |
| Simulator-Prozesse | Doppelstart pro Team wird verhindert; Stopp kontrolliert, erzwungen nur als Rückfall (5.3) |

### 7.2 Datensicherheit

- Datenbank ausserhalb von OneDrive (E5).
- Keine Zugangsdaten im Repository, in der Datenbank oder in Exporten (E12; `.gitignore` deckt `.env` und `secrets/` ab).

### 7.3 Sicherheitsgrenzen des öffentlichen Brokers (E12)

> **Bekanntes und akzeptiertes Risiko im Grundumfang**
>
> - Keine Anmeldung und keine Verschlüsselung: Alle Nachrichten sind für jeden lesbar.
> - **Keine echte Zugriffstrennung zwischen Teams:** Jeder kann in die Topics jedes Teams
>   schreiben und Simulatoren oder Bridges Befehle senden.
> - Es dürfen **keine vertraulichen oder personenbezogenen Daten** übertragen werden.
> - Verfügbarkeit des öffentlichen Brokers ist nicht garantiert.
> - Die in 6.4 beschriebenen Massnahmen schützen nur vor versehentlichem Überschreiben innerhalb
>   der Anwendungen, nicht vor absichtlichen Eingriffen über den Broker.
> - Eine Absicherung (eigener Broker mit Benutzern, Zugriffsregeln und TLS) ist nicht Teil des Grundumfangs.

## 8. Bereitstellung (E10)

- Zwei Windows-Anwendungen: **Dozenten-Anwendung** (inkl. Start der Simulatoren) und **Bridge**.
- EXE-Erstellung erst nach erfolgreichem Machbarkeitstest (P2, P3).
- Bis dahin Start aus der virtuellen Umgebung.

## 9. Offene technische Prüfungen

Siehe [entscheidungsprotokoll.md – Offene technische Prüfungen](entscheidungsprotokoll.md#offene-technische-prüfungen)
(P1–P4, P6–P9; P5 ist durch E15 entschieden).

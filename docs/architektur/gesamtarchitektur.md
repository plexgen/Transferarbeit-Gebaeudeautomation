# Gesamtarchitektur

Projekt: KI-gestützte Erweiterung der Gebäudeautomation-Lernumgebung

| | |
|---|---|
| **Stand** | 31.12.2026 (AP14: Statusanzeige als zweites Fenster der Dozenten-Anwendung, E38 – Kapitel 1.2, 1.5, 5.1, 5.2; Kann-Ziel nach v1.0.0, am 31.12.2026 mit Einschränkungen abgenommen); zuvor 29.12.2026 (AP13: Mapping-Editor der Teams und Datenhoheit E37 – Kapitel 1, 1.2, 4.1, 6.3a); zuvor 07.12.2026 (AP8: Reiter «Zustände» der Dozenten-Anwendung – KNX-Aktorzustände und Bridge-Status je Team aus der Verbindung des MQTT-Monitors, nur Anzeige; Kapitel 1 und 2 nachgeführt); zuvor 06.12.2026 (AP5.3: MQTT-Monitor der Dozenten-Anwendung und S5 – Client-IDs `ga-t<n>-sim-<8 Hex>`/`ga-dz-<8 Hex>`, Topic-Basis bis 32 Zeichen, Schema-Version 3; Kapitel 1.4, 2, 3.3, 3.4, 4.2, 5.1 nachgeführt); zuvor 05.12.2026 (AP5.2: Dozenten-Verwaltung – gemeinsamer Broker ohne Voreinstellung, Schema-Version 2, Teamverwaltung, Simulatorsteuerung in der Oberfläche, Einzelinstanz, Job Object (S3), Logdatei (S6); Kapitel 1, 2, 3.3, 4.2, 5, 7 nachgeführt); zuvor 29.11.2026 (AP7.5f3: Oberfläche der Bridge nach dem umgesetzten Stand von AP7.5 nachgeführt – Kapitel 1.2, 1.4, 5.1, 5.2, 6.6; erste reale KNX-Prüfung mit KNX Virtual in AP7.5e5); zuvor am selben Tag AP7.4f-5 (E36 – Broker frei konfigurierbar über IPv4 oder DNS, `broker` Pflicht; reale MQTT-Prüfung mit dem öffentlichen Mosquitto-Testbroker und einer lokalen Mosquitto-Testinstanz); zuvor am selben Tag AP7.4f-4c (E15-Zustände der Bridge sowie Beenden und Erstverbindung des MQTT-Kanals nach AP7.4f-4a/4b nachgeführt); vorher 28.11.2026 (AP7.4f-2: Bridge-Module, Threads und Regeln nach dem umgesetzten Stand von AP7.2–AP7.4 nachgeführt), 25.11.2026 (Nachtrag: Versionierung von Detailkonzept AP7.0c und Testmaterial mit dem ersten AP7-Commit `88bdde0`), 24.11.2026 (AP7.1 C5: Bridge nach E20–E34 nachgeführt) und 20.11.2026 |
| **Status** | verbindlich auf Basis der Entscheidungen E1–E38 (inkl. Präzisierung E7.1; E35 aus AP7.4c; E36 aus AP7.4f-5; E37 aus AP13; E38 aus AP14) |
| **Entscheidungen** | [entscheidungsprotokoll.md](entscheidungsprotokoll.md) |

Verweise wie (E7) beziehen sich auf das Entscheidungsprotokoll, (P4) auf dessen offene
technische Prüfungen. Abschnitte, die als **Umsetzungsentwurf** gekennzeichnet sind,
beschreiben die vorgesehene Umsetzung und können sich in den Arbeitspaketen im Detail noch ändern.

## 1. Komponenten und Verantwortlichkeiten

| Komponente | Läuft auf | Technik | Verantwortung |
|---|---|---|---|
| **Dozenten-Anwendung** | Dozenten-PC | pywebview 6.2.1 (HTML/JS) + Python, SQLite | Teamverwaltung (max. 10), Broker-Konfiguration, Simulatoren starten/stoppen, Überwachung der MQTT-Kommunikation und Zustände, Anzeige der KNX-Aktorzustände und des Bridge-Status je Team (Reiter «Zustände», AP8; nur lesend), Verwaltung der Mapping-Vorlagen und Team-Mappings, JSON-Import/-Export |
| **Hallenbad-Simulator** | Dozenten-PC, 1 Prozess pro Team (E9) | Python, Paho MQTT | Simulation des Hallenbads gemäss Original inkl. automatischem Filterfehler; Messwerte und Zustände über MQTT; Steuerung über MQTT |
| **KNX-MQTT-Bridge** | Team-PC, 1 pro Team (E1) | Python, Tkinter, xknx 3.20.0, Paho MQTT | Generischer Bridge-Kern (E20): führt die MQTT↔KNX-Zuordnungen der aktiven Mapping-Konfiguration aus (JSON, E3, E15) – Gruppenadressen, Topics, DPT und Richtungen sind konfigurierbar; Ratenbegrenzung und Warteschlange (E28, E32). Die Funktionen der Original-Bridge (Licht, Dimmer, Rollladen, Jalousie) sind als Testprofil abbildbar, nicht fest eingebaut (E30) |
| **Mapping-Editor** (AP13, E37) | Team-PC, höchstens 1 je Team | Python, Tkinter (`src/editor/`) | Eigenständiges Werkzeug des Teams: Mapping-Konfiguration im Austauschformat 1 anlegen, ändern, prüfen (gleiche Prüfkette wie die Übernahme der Bridge), atomar mit Sicherung speichern und exportieren. Schreibt nur die Arbeitsdatei `team_mapping.json` des eigenen Teams, nie die aktive Konfiguration der Bridge und nie die Datenbank; kein Netz |
| **KNX Virtual + ETS-Projekt** | Team-PC | extern | KNX-Anlage, erreichbar unter `127.0.0.1:3671` (E1); das aktuelle ETS-Projekt ist Testmaterial (E20, E27) |
| **MQTT-Broker** | extern | **ein gemeinsamer Broker für alle Teams**, ohne Voreinstellung: in der Dozenten-Anwendung (ab AP5.2) und in der Bridge (ab E36) über eine IPv4-Adresse oder einen DNS-Namen konfiguriert; ohne konfigurierten Broker startet kein Simulator. Der öffentliche Testbroker (E12) ist nur noch eine mögliche Einstellung, nie ein stiller Standard | Nachrichtenaustausch zwischen Dozenten-PC und Team-PCs |
| **Gemeinsame Module** | in beiden Anwendungen | Python (`src/common/`) | Topics, MQTT-Hilfsfunktionen, Mapping-Modell und -Prüfung, DPT und Wertübersetzung, JSON-Import/-Export, Datenbankzugriff, Konfiguration |

### 1.1 Erhalt der bestehenden Funktionen

- Die Dateien in `original/` bleiben unverändert.
- **Simulator:** wird aus `original/` nach `src/` kopiert und dort **additiv** erweitert.
  Simulationslogik, Messwerte, Steuer-Topics (`steuerung/ventilator`, `heizung`, `pumpe`, `reset`)
  und der automatische Filterfehler bleiben erhalten.
- **Bridge (E20, E30):** Der generische Bridge-Kern wird in `src/bridge/` **neu entwickelt**, nicht als
  Kopie der Original-Bridge. Die bestehenden Funktionen der Original-Bridge (Büro, Flur, Hauptschalter,
  Dimmer, Rollladen, Jalousie) bleiben als **konfigurierbare Fähigkeiten** erhalten: Sie werden als
  Testprofil (Mapping-Datei) abgebildet, nicht im Kern fest eingebaut. Im Kern gibt es keine festen
  Schüler-Gruppenadressen und keine festen Schüler-Topics; für dieselbe Funktion dürfen Teams
  unterschiedliche Gruppenadressen, Topics und Übersetzungen verwenden. Die Bridge bleibt eine
  Tkinter-Anwendung.

**Drei Ebenen (E20):**

| Ebene | Inhalt | Ort |
|---|---|---|
| Testkonfiguration | aktuelle ETS-Datei und Test-Mappings mit den Gruppenadressen, Topics und Befehlswörtern der Original-Bridge – ausschliesslich Testmaterial, **kein** künftiger Standard | nur Testdaten: Testprofil, Testfälle, Beispielkonfiguration (vorgesehen in `config/test/`) – nie im Bridge-Kern |
| Künftiger Standard | verbindliche Adressen, Topics, Befehlswörter und Zuordnungen der Lernplattform; wird später ausschliesslich vom Projektverantwortlichen festgelegt | später als Mapping-Vorlagen der Dozenten-Anwendung; nicht Teil von AP7 |
| Generische Bridge | Kern, der jede gültige Mapping-Datei ausführt: konfigurierbare KNX-Gruppenadressen, MQTT-Topics, DPT und Mapping-Richtungen | `src/bridge/`, `src/common/` |

**DPT:** Unterstützt werden die sechs DPT nach E13; E13 bleibt unverändert. Technisch lassen sich weitere
DPT nach einem separaten Entscheid ohne Änderung des Bridge-Kerns über `common.dpt` ergänzen; dafür ist eine
Änderung des Datenbankschemas nötig (CHECK auf den DPT).

Details: Detailkonzept [AP7_0c_detailkonzept.md](../arbeitspakete/AP7_0c_detailkonzept.md), Kapitel 0, 4
und 8.1 (zum Zeitpunkt dieser Ergänzung noch nicht versioniert; mit dem ersten AP7-Commit `88bdde0` vom
24.11.2026 ins Repository aufgenommen, F-E).

### 1.2 Modulstruktur

`src/common/` ist in AP3 **umgesetzt** (Kapitel 1.3) und in AP7.1 ergänzt. `src/bridge/` ist in AP7.2–AP7.4
**umgesetzt** (ohne Oberfläche; Protokolle [AP7_2_engine.md](../arbeitspakete/AP7_2_engine.md),
[AP7_3_konfiguration.md](../arbeitspakete/AP7_3_konfiguration.md),
[AP7_4_kanaele_lebenszyklus.md](../arbeitspakete/AP7_4_kanaele_lebenszyklus.md)); `gui/` ist in AP7.5
**umgesetzt** (bis AP7.4 Umsetzungsentwurf; Kapitel 1.4, Protokoll
[AP7_5_bridge_gui.md](../arbeitspakete/AP7_5_bridge_gui.md), Bedienung
[docs/bedienung/bridge.md](../bedienung/bridge.md)). Die übrigen Ordner wie bisher (Umsetzungsentwurf bzw. in
AP4–AP6 umgesetzt).

> **Prüfstand der Bridge (28.11.2026):** Der Bridge-Kern ist implementiert und **nur offline mit lokalen Fakes**
> geprüft. Eine reale MQTT- und KNX-Integration (Broker, KNX Virtual, ETS) ist **noch nicht nachgewiesen**; die
> entsprechenden Integrationstests sind für spätere Arbeitspakete vorgesehen (AP7.4f-5, AP7.6, AP7.7). Die
> Bridge ist damit nicht als betriebsbereit nachgewiesen. Die AP7.4e/7.4f-Stände sind noch nicht versioniert.
>
> **Nachtrag 29.11.2026:** AP7.4e bis AP7.4f-3 sind mit Commit `3061855` versioniert. Die Korrekturen
> AP7.4f-4a/4b (MQTT-Kanal, aktive Konfiguration) sind ebenfalls nur offline mit lokalen Fakes geprüft
> (Bridge-Suite 470/470) und noch nicht versioniert; an der Aussage zur realen Integration ändert sich nichts.
>
> **Nachtrag 29.11.2026 (AP7.4f-5):** AP7.4f-4 ist mit `5152bb9` versioniert. Die **MQTT**-Anbindung ist jetzt real
> mit echtem Paho geprüft, getrennt ausgewiesen: gegen den öffentlichen Mosquitto-Testbroker (über IPv4-Adresse und
> DNS-Namen; Senden und Empfangen, Netzabbruch mit Last Will und Wiederverbindung, Beenden, Last Will bei
> Prozessabsturz) und gegen eine isolierte lokale Mosquitto-Testinstanz (zusätzlich Broker-Neustart, gestoppter
> Broker, späteres Erreichen; [AP7_4f5_mqtt_integration.md](../arbeitspakete/AP7_4f5_mqtt_integration.md)).
> **Noch nicht nachgewiesen:** reale KNX-Integration.
>
> **Nachtrag 29.11.2026 (AP7.5):** Die Oberfläche (`gui/`) ist umgesetzt und mit Tk-Tests offline geprüft
> (AP7.5b–e mit `16d8a89`, `44e565e`, `39f7c29`, `67a4c10` versioniert). **KNX** ist erstmals real, aber nur
> teilweise geprüft – als **manuelle Abnahme** AP7.5e5 mit der echten Bridge und KNX Virtual (ohne
> MQTT-Broker, ohne aktive Zuordnungen): Verbindung, Empfang und Anzeige eingehender Telegramme, Unterbruch und
> Wiederverbindung. **Weiterhin nicht nachgewiesen:** Senden an KNX über reale Zuordnungen, der Datenfluss
> MQTT ↔ KNX Ende zu Ende und die übrigen DPT im echten Verkehr (P6); vorgesehen ab AP7.6
> ([AP7_5_bridge_gui.md](../arbeitspakete/AP7_5_bridge_gui.md), Kapitel 10).
>
> **Nachtrag 11.12.2026:** Die vorstehenden Absätze beschreiben den Stand bis 29.11.2026. Seither sind das Senden an
> KNX über reale Zuordnungen und der Datenfluss MQTT ↔ KNX mit KNX Virtual nachgewiesen (AP7.6, AP7.7, AP8, AP9);
> AP7.4f-5 und AP7.5 sind versioniert (`a9b2a2d`, `8ce8ef8`). P6 bleibt **teilweise** (Entscheidungsprotokoll).
> Grenzen: [einschraenkungen.md](../bedienung/einschraenkungen.md).

```
src/
├── common/      ergebnis · topics · mqtt_hilfe · dpt · mapping · konfiguration · import_export · datenbank  (AP3, umgesetzt; AP7.1 ergänzt)
│                broker (Prüfung Host/Port/Topic-Basis) · einzelinstanz (Sperrdatei)  (AP5.2)
├── simulator/   hallenbad.py (Kopie des Originals + Startparameter, Stopp, Status)
├── bridge/      generischer Bridge-Kern (E20), umgesetzt in AP7.2–AP7.4:
│                __main__ (CLI und Programmeinstieg: Argumente, Signale, Exit-Codes) · lebenszyklus (Aufbau,
│                Start, Wartungszyklus, kontrolliertes Herunterfahren) · vermittler (Datenflüsse,
│                Konfigurationswechsel, Tick) · diagnose (Protokoll, Telegrammmonitor, Zusammenfassung)
│                einstellungen (bridge.json) · aktive_konfig (E15) · knx_kanal (xknx-Thread, Senden nach E35)
│                sendewerk (Rate, Warteschlange, Gültigkeit) · mqtt_kanal · engine (Mapping-Engine ohne Ein-/Ausgabe)
│                bausteine (Funktionsbausteine, E34)
│                gui/ (Tkinter, E25; umgesetzt in AP7.5): __main__ (Einstieg) · fenster (Hauptfenster, Takt,
│                Lebenszyklus) · status · zuordnungen · uebernahme · monitor · diagnoseansicht
├── dozent/      app (Start, Einzelinstanz, Logdatei) · api · prozesse · windows_job (S3) · teams · mappings
│                · monitor (MQTT-Monitor, AP5.3; Zustandsablage, AP8; Simulator-Ablage, AP14)  (umgesetzt in AP5,
│                AP5.2, AP5.3, AP6 und AP8) · statusanzeige (AP14, E38: Statusmodell, Lese-API StatusApi,
│                Fensterverwaltung Statusfenster)
├── editor/      Mapping-Editor der Teams (AP13, E37): modell (Laden, Bearbeiten, Prüfen wie die Bridge, Speichern
│                mit Konflikterkennung und Sicherung, Export) · fenster (Tkinter) · __main__ (--team, --konfig)
└── web/         index.html · app.js (Mappings) · simulatoren.js (Simulatoren, AP5.2) · monitor.js (AP5.3)
                 · zustaende.js (Zustände, AP8) · style.css · statusanzeige.html/.js/.css (Statusfenster, AP14)
config/          Beispielkonfigurationen ohne Zugangsdaten
config/test/     Testmaterial der Ebene A: ETS-Projekt (unverändert, per `.gitattributes` als Binärdatei geschützt)
                 und `LIESMICH.md` (erstellt und geprüft, AP7.1 C6); beide mit dem ersten AP7-Commit `88bdde0`
                 (24.11.2026) ins Repository aufgenommen; Testprofil (spätestens AP7.6, F-E) und
                 Beispiel-bridge.json sind vorgesehen, noch nicht erstellt
```

### 1.3 Gemeinsame Module (umgesetzt in AP3)

Import mit `src` im Suchpfad (`from common import topics`). Details und Schnittstellen:
[AP3_grundlagenmodule.md](../arbeitspakete/AP3_grundlagenmodule.md).

| Modul | Verantwortung | Nutzer |
|---|---|---|
| `ergebnis` | Rückgabeformat `{ok, daten}` / `{ok: false, fehler}` (E11) | alle |
| `topics` | Topic-Aufbau, Teams 1–10, Prüfung relativer Topics, Zerlegen beider Topic-Strukturen (E7.1), Client-IDs (Bridge: `bridge_client_id`, E22; Simulator und Dozenten-Anwendung: `simulator_client_id`, `dozent_client_id`, S5/AP5.3; `client_id` nur noch für Hilfs- und Testclients) | alle |
| `mqtt_hilfe` | Verbinden, Abonnieren, Publizieren (QoS 1, Status retained), Last Will, Wiederanlauf, sauberes Trennen | alle |
| `dpt` | die sechs DPT (E13): Standardwerte, Wertebereiche, Rundung, Wertübersetzung | Dozenten-Anwendung, Bridge |
| `mapping` | Datenmodell Zuordnung/MappingKonfiguration, Validierung, Widersprüche, richtungsabhängige Topic-Regeln R-T1–R-T4 (E23, E30), Hinweise H1 (`hinweise()`), Kopie für Team (E8) | Dozenten-Anwendung, Bridge |
| `konfiguration` | JSON laden, atomar speichern, neustartfeste Konfiguration (E15), Bridge-Konfiguration inkl. `startabfrage`, `telegrammrate`, `warteschlange_max`, `gueltigkeit_s` (E26, E28), lokale Pfade (E5) | alle |
| `import_export` | JSON-Austauschformat Version 1, Prüfung vor Übernahme (E4), aktive Bridge-Konfiguration (E15) | Dozenten-Anwendung, Bridge |
| `datenbank` | SQLite der Dozenten-Anwendung: Schema, Verbindung pro Aufruf, Transaktionen, Versionsprüfung, Migration auf Schema-Version 3 mit Sicherungskopie (1 → 3 seit AP5.3 direkt, 2 → 3 in AP5.3) | nur Dozenten-Anwendung |
| `broker` | Prüfung des gemeinsamen Brokers (AP5.2): Host als IPv4-Adresse oder DNS-Name (IPv6, Schema, Port im Host und Leerzeichen abgelehnt; keine Namensauflösung), Port 1–65535, Topic-Basis höchstens 32 Zeichen (S5, AP5.3; bis AP5.2: 12) und ohne Leerzeichen (AP5.2, B4) | Dozenten-Anwendung |
| `einzelinstanz` | Einzelinstanz über eine Betriebssystem-Sperre auf einer Sperrdatei (`msvcrt.locking`); Windows gibt sie auch beim harten Ende frei; für die Bridge (S2) wiederverwendbar, dort noch nicht eingebunden | Dozenten-Anwendung (AP5.2) |

### 1.4 Oberfläche der Bridge (umgesetzt in AP7.5, E25)

Einstieg `python -m bridge.gui --team N [--konfig ORDNER]` mit `src` im Suchpfad – gleiche Argumente,
gleicher Teamordner, gleiche Prüfung von `bridge.json` und gleiche Exit-Codes wie die Konsole
(`python -m bridge`, unverändert). Bedienung: [docs/bedienung/bridge.md](../bedienung/bridge.md); Entscheide,
Tests und Abnahmen: [AP7_5_bridge_gui.md](../arbeitspakete/AP7_5_bridge_gui.md).

| Modul (`src/bridge/gui/`) | Verantwortung |
|---|---|
| `__main__` | Programmeinstieg; verwendet Argumente, Teamordner, `bridge.json`-Prüfung, Logging, Signalhandler und Exit-Codes der Konsole wieder |
| `fenster` | Hauptfenster `BridgeFenster`: Statusbereich, Reiter (`ttk.Notebook`), Takt über `root.after` (500 ms), Start und kontrolliertes Beenden |
| `status` | reine Ableitung der Verbindungszustände KNX/MQTT («unbekannt», «verbindet», «verbunden», «getrennt») und Umrechnung der monotonen Diagnosezeit in Ortszeit, ohne Tkinter |
| `zuordnungen` | Reiter «Zuordnungen»: Zuordnungsübersicht der **laufenden** Konfiguration, Hinweise H1 und Startmeldungen, nur lesend |
| `uebernahme` | Knopf «Mapping-Datei übernehmen …»: Dateiwahl, Bestätigung, Übernahme über den Vermittler, Ergebnisanzeige |
| `monitor` | Reiter «KNX-Monitor»: Telegramme aus dem Diagnose-Monitor, neueste oben, Abgleich nach Monitornummer, Pause und «Ansicht leeren» (nur Anzeige) |
| `diagnoseansicht` | Reiter «Diagnose»: Verbindungen, Protokoll, Zähler aller Komponenten |

**Schnittstellen zum Kern** (statisch geprüft in `tests/gui/test_statisch.py`): von der Bridge nur `starten()`,
`beenden()`, `laeuft`, `konfiguration`, `ordner` (Pfad der aktiven Datei) und `vermittler`; vom Vermittler nur
`abbild()` (unveränderliches `DiagnoseAbbild`), `aktive_konfiguration()` (lesend, `KonfigurationsAbbild` mit
Kopien; einzige Kernergänzung von AP7.5) und – ausschliesslich in `uebernahme` – `konfiguration_uebernehmen()`.
Keine direkte Steuerung von Engine, Sendewerk oder Kanälen.

**Datenfluss:** Ein Takt holt genau **ein** `abbild()`; jeder vierte Takt zusätzlich `aktive_konfiguration()`
(Kopie bis 500 Zuordnungen). Dasselbe Abbild geht an Statusbereich, Zuordnungs-, Monitor- und Diagnoseansicht.
Die Ansichten bauen Tabellen nur bei Änderungen neu auf bzw. führen einzelne Zeilen nach. Die einzige
schreibende Aktion der Oberfläche ist die Übernahme einer Mapping-Datei: `konfiguration_uebernehmen(pfad)`
liefert ein Future, das per `root.after` abgefragt wird; Prüfung, atomares Speichern und Umschaltung bleiben im
Kern (Kapitel 6.6).

**Grenzen:** kein MQTT-Payload-Monitor, keine dekodierten oder letzten Werte, keine Filter, kein Bearbeiten von
Zuordnungen, kein Senden aus der Oberfläche. Gegenüber dem Detailkonzept AP7.0c, Kapitel 8.5, fehlen zudem die
eigene KNX-Adresse, die Client-ID und die eingestellten Sendewerk-Werte im Statusbereich (Entscheide in AP7.5).
Bekannte Einschränkungen: [AP7_5_bridge_gui.md](../arbeitspakete/AP7_5_bridge_gui.md), Kapitel 11.

### 1.5 Statusanzeige der Dozenten-Anwendung (umgesetzt in AP14, E38)

- **Zweites Fenster im selben Prozess:** `app._ausfuehren` erstellt das Hauptfenster unverändert
  (`fenster_erstellen`) und hängt danach mit `statusanzeige_einrichten` die Fensterverwaltung `Statusfenster` ein
  (nur bei einem echten `webview.Window`). Der Knopf «Statusanzeige öffnen» ruft
  `DozentenApi.statusfenster_oeffnen` auf; das Fenster entsteht mit `webview.create_window` aus dem API-Thread und
  wird vom selben lokalen Server ausgeliefert (`src/web/statusanzeige.html`).
- **Getrennte, nur lesende API:** Das Statusfenster erhält eine eigene `StatusApi` mit genau einer öffentlichen
  Methode `statusanzeige_abrufen` (Format E11); alle Attribute sind privat, damit pywebview nichts weiteres
  freigibt. Die Methoden der `DozentenApi` sind im Statusfenster nicht sichtbar (Machbarkeitstest AP14.1).
- **Keine eigene MQTT-Verbindung:** Die Werte stammen aus dem bestehenden `MqttMonitor` (Client-ID `ga-dz-…`).
  Er legt seit AP14 zusätzlich die 17 Simulator-Topics und den Online-Status des Simulators je Team ab
  (`SIMULATOR_PFADE`); Steuer-Topics werden nie abgelegt. Es gibt keine Veröffentlichung.
- **Datenquellen der Antwort:** Momentaufnahme des Monitors, Teams und Teamkopien aus der Datenbank (Teamkopien
  10 s zwischengespeichert, geleert bei jeder Mapping-Änderung über `_mit_abgleich`), Prozesszustände aus der
  Simulatorverwaltung (nur `status()`).
- **Lebenszyklus:** ein Statusfenster höchstens; erneutes Öffnen holt es hervor. Das Ereignis `closed` des
  Hauptfensters schliesst das Statusfenster (pywebview beendet sonst erst nach dem letzten Fenster); danach wird
  kein neues mehr geöffnet. Das Statusfenster hat keine Schliessrückfrage.
- **Oberfläche:** Abfrage im Sekundentakt (E6) als `setTimeout`-Kette, Aufbau nur mit `createElement`/
  `textContent`, keine externen Quellen, keine Animation (Entscheid O-16 nach der Lastmessung).

## 2. Kommunikation zwischen Dozenten-PC und Team-PCs

```
┌─────────────────────────── Dozenten-PC ───────────────────────────┐
│  Dozenten-Anwendung                                               │
│   web/ (JS) ──Abfrage 1 s (E6)──► Python-API ──► SQLite (E3, E5)  │
│                                     │      │                      │
│                       Prozessverwaltung    MQTT-Monitor (AP5.3,   │
│                       │                    Zustände AP8)          │
│                       │ start/stop (E9)    │ abonniert, nur lesen │
│        ┌──────────┐ ┌──────────┐   ┌──────────┐                   │
│        │Sim team1 │ │Sim team2 │ … │Sim teamN │                   │
│        └────┬─────┘ └────┬─────┘   └────┬─────┘                   │
└─────────────┼────────────┼──────────────┼──────────────┼──────────┘
              ▼            ▼              ▼              ▼
        ╔═══ gemeinsamer MQTT-Broker (konfiguriert, AP5.2) ═══╗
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
| Simulator → Dozenten-Anwendung | Messwerte, Zustände, Online-Status | MQTT, nur lesend (MQTT-Monitor, umgesetzt in AP5.3; Kapitel 3.4) |
| Dozenten-Anwendung → Simulator | **keine** MQTT-Steuerbefehle (AP5.2): Die Steuer-Topics des Simulators (`…/hallenbad/steuerung/…`) bedienen die Teams über ihre Anlage bzw. Bridge | – |
| Bridge → Dozenten-Anwendung | KNX-Aktorzustände, Online-Status der Bridge | MQTT, nur lesend: `…/<Mapping-Topic>/status` und `…/bridge/status` über die Verbindung des MQTT-Monitors; Anzeige im Reiter «Zustände» (AP8) |
| Dozenten-Anwendung → Bridge | Mappings, Konfiguration | JSON-Datei, manuelle Übergabe (E4) |
| Bridge ↔ KNX Virtual | Telegramme | KNXnet/IP Tunneling `127.0.0.1:3671` |
| Simulator ↔ Bridge | – | keine direkte Verbindung |

**KNX-Aktorzustände (AP8):** Der MQTT-Monitor (eine Verbindung, Abonnement `<basis>/+/#`) hält zusätzlich je Team
den letzten Wert jedes `…/status`-Topics und den Online-Status der Bridge im Arbeitsspeicher (höchstens 500 Topics je
Team, geschützte Plätze für die meldenden Zuordnungen des Team-Mappings; geleert bei jeder Verbindung). Die API
ordnet die Werte beim Abruf den meldenden Zuordnungen des Team-Mappings aus der Datenbank zu und kennzeichnet nicht
bestätigte und veraltete Werte; der Monitor selbst greift nicht auf die Datenbank zu, die API teilt ihm die bekannten
Topics mit. Die Anwendung sendet dabei nichts. Details: [AP8_aktorzustaende.md](../arbeitspakete/AP8_aktorzustaende.md),
Konzept [AP8_konzept_aktorzustaende.md](../arbeitspakete/AP8_konzept_aktorzustaende.md).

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
- Mappings speichern Topics **relativ** zum Teampräfix (z. B. `Beleuchtung/Erdgeschoss/Buero/EIN_AUS`,
  ein Topic der Testkonfiguration). Eine Vorlage passt so für alle Teams.

### 3.2 Beispiele

| Quelle | Topic | Herkunft |
|---|---|---|
| Simulator, Messwert | `B-TGA-23-T-a/team3/hallenbad/wasser/ph` | Original |
| Simulator, Steuerung | `B-TGA-23-T-a/team3/hallenbad/steuerung/pumpe` | Original |
| Bridge, Befehl (Testbeispiel) | `B-TGA-23-T-a/team3/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/set` | Topic der Original-Bridge aus der Testkonfiguration + Teamsegment (E2); **kein** Standard-Topic (E20) |
| Bridge, Status (Testbeispiel) | `B-TGA-23-T-a/team3/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/status` | wie oben |
| Bridge, Zuordnung allgemein | `B-TGA-23-T-a/team3/<relatives Topic>/set` bzw. `/status` | relatives Topic aus der Mapping-Datei des Teams (E20, E21) |

**Simulator-Topics (verbindlich, E7.1):** Die bestehenden Topics des Simulators bleiben
unverändert erhalten (Leitplanke 1):

| Art | Topics im Original | Beispiel |
|---|---|---|
| Befehle | `…/hallenbad/steuerung/<x>` (`ventilator`, `heizung`, `pumpe`, `reset`) | `…/team3/hallenbad/steuerung/heizung` |
| Zustände | `…/hallenbad/status/<x>` (`ventilator`, `heizung`) | `…/team3/hallenbad/status/heizung` |
| Messwerte | `…/hallenbad/alarm`, `wetter/…`, `schwimmhalle/…`, `wasser/…`, `energie/…` | `…/team3/hallenbad/wasser/ph` |

Die Regel `…/set` / `…/status` (E7) gilt für die Bridge und neu eingeführte Topics, nicht für
die bestehenden Simulator-Topics.

**Online-Status (in AP3 festgelegt und in `common.topics` / `common.mqtt_hilfe` umgesetzt):**

| Komponente | Topic | Werte |
|---|---|---|
| Simulator | `<basis>/team<n>/simulator/status` | `online` / `offline` |
| Bridge | `<basis>/team<n>/bridge/status` | `online` / `offline` |

- QoS 1, retained. `offline` ist als Last Will hinterlegt und wird vom Broker bei einem
  Verbindungsabbruch gesendet (AP1.4, M5); beim sauberen Trennen sendet der Client `offline`
  selbst, beim Verbinden `online`.
- Die Topics liegen ausserhalb von `…/hallenbad/…`, damit die bestehende Simulator-Struktur
  unverändert bleibt (E7.1).

### 3.2a Umgesetzte Topic-Regeln (AP3)

| Regel | Umsetzung |
|---|---|
| Teamnummer | `team1` … `team10`; andere Werte (0, 11, `team01`, Text, `bool`) werden abgelehnt |
| Bridge-Zuordnungen | `<basis>/team<n>/<relatives Topic>/set` bzw. `/status` |
| Relative Mapping-Topics | nicht leer; kein `/` am Anfang/Ende; keine leeren Segmente; keine Leerzeichen am Segmentrand; keine `+`, `#`, Nullzeichen, kein `$` am Anfang; kein Teamsegment; nicht auf `/set` oder `/status` endend |
| Reservierte erste Segmente | `hallenbad` (Simulator), `simulator` und `bridge` (Online-Status) – in Mappings nicht erlaubt |
| Simulator-Topics | unverändert wie im Original; die Listen in `common.topics` werden in den Tests mit `original/` abgeglichen; Messwerte und `status/*` **nicht retained**, nur der Online-Status retained (E17) |
| Zerlegen empfangener Topics | `topics.zerlege()` liefert Team und Art: `simulator`, `online`, `bridge_set`, `bridge_status`, `sonstiges` |

### 3.3 Client-IDs

Jede Verbindung erhält eine eindeutige Client-ID. Damit wird der Konflikt der festen Client-ID der
Original-Bridge behoben (E1).

| Komponente | Client-ID | Länge | Umsetzung |
|---|---|---|---|
| Bridge | `ga-t<n>-br-<8 Hex>`, z. B. `ga-t3-br-53475435`; `<8 Hex>` = die ersten 8 Hex-Zeichen von SHA-256 über die Basis | 17 (Teams 1–9) bzw. 18 (Team 10), unabhängig von der Basis | `topics.bridge_client_id(team, basis)` (E22, AP7.1 C3) |
| Simulator | `ga-t<n>-sim-<8 Hex>`, gleicher Hash-Anteil wie die Bridge | 18 (Teams 1–9) bzw. 19 (Team 10), unabhängig von der Basis | `topics.simulator_client_id(team, basis)` (S5, AP5.3) |
| Dozenten-Anwendung (MQTT-Monitor) | `ga-dz-<8 Hex>` | immer 14 | `topics.dozent_client_id(basis)` (S5, AP5.3) |

MQTT 3.1.1 garantiert Brokern nur Client-IDs bis **23 Zeichen**. Die Bridge-ID hält diese Grenze immer ein;
P10 ist damit für die Bridge entschieden (E22). Innerhalb einer Basis sind die Bridge-IDs über `t<n>`
eindeutig, verschiedene Basen werden über den Hash-Anteil unterschieden. Zwei Bridges desselben Teams mit
derselben Basis erhalten dieselbe ID und trennen sich gegenseitig (erkennbar, Diagnose in AP7).

**Stand AP5.3 (S5, 06.12.2026):** Simulator und Dozenten-Anwendung verwenden dasselbe Schema wie die Bridge
(Entscheid in AP5.3, Entscheidungsprotokoll «Festlegungen zu AP5.3»). Alle Client-IDs sind damit höchstens 19 Zeichen
lang, unabhängig von der Topic-Basis. Die Topic-Basis ist auf **32 Zeichen** begrenzt (Datenbank-CHECK und
`common.broker`; bis AP5.2 vorerst 12). Innerhalb einer Basis sind alle IDs eindeutig (`t<n>`, Rolle `br`/`sim`/`dz`).
Pro Rechner läuft höchstens eine Dozenten-Anwendung (Einzelinstanz, AP5.2). Zwei Dozenten-Anwendungen auf
verschiedenen Rechnern mit derselben Basis hätten dieselbe ID und würden sich gegenseitig trennen (wie bei der Bridge
erkennbar; im Unterricht ist eine Dozenten-Anwendung vorgesehen).

**Befund F-C (in AP7 ohne Handlungsbedarf, mit S5 in AP5.3 erledigt):** Die Client-IDs von Simulator und Dozenten-Anwendung waren mit
der Standardbasis höchstens 23 Zeichen lang (`B-TGA-23-T-a-team10-sim` = 23), überschreiten die Grenze aber
bei einer längeren Basis. Seit AP5.3 gilt die Regel oben. `topics.client_id` bietet weiterhin auch die Rolle
`bridge` (`<basis>-team<n>-bridge`, bis 26 Zeichen); die neue Bridge verwendet sie nicht (E22).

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
- **MQTT-Monitor (AP5.3):** `dozent.monitor` abonniert `<basis>/+/#` mit QoS 2 (angezeigt wird damit die QoS des
  Senders) und ordnet jede Nachricht mit `topics.zerlege()` einem Team und einer Art zu; Topics ohne gültiges
  Teamsegment erscheinen als «ohne Team». Er ist rein beobachtend: kein `publish`, kein Last Will, keine
  Online-Meldung (OA-3 bleibt offen). Er verbindet sich beim Start der Anwendung, sobald ein gültiger Broker
  gespeichert ist, und nach dem Speichern eines anderen Brokers oder einer anderen Basis sofort neu (Puffer wird
  geleert). Nachrichten liegen nur im Arbeitsspeicher (Ringpuffer 2000) und werden nie protokolliert oder
  gespeichert. Die Oberfläche fragt im Sekundentakt (E6) höchstens 500 Nachrichten pro Aufruf ab
  (`monitor_abrufen`, fortlaufende Nummer «seit»). Protokoll: `docs/arbeitspakete/AP5_3_mqtt_monitor.md`.

## 4. Datenhaltung

### 4.1 Aufteilung (E3, E4, E5)

| Ablage | Inhalt | Ort |
|---|---|---|
| **SQLite** (nur Dozenten-Anwendung) | Teams, Broker-Einstellungen, Simulator-Startwerte, Mapping-Vorlagen, Team-Mappings | `%LOCALAPPDATA%\Transferarbeit-GA\` |
| **Sperr- und Logdatei** der Dozenten-Anwendung (AP5.2) | `dozent.lock` (Einzelinstanz), `dozent.log` mit `dozent.log.1` … `.4` (S6) | `%LOCALAPPDATA%\Transferarbeit-GA\dozent\` |
| **JSON** Bridge-Konfiguration `bridge.json` | `team`, `broker`, `port`, `knx_host`, `knx_port`, `basis` (`broker` ab AP7.4f-5 Pflicht, IPv4-Adresse oder DNS-Name, kein Standardwert, E36); neu (optional, mit Standardwerten): `startabfrage` (`false`, E26), `telegrammrate` (20, 1–50), `warteschlange_max` (100, 1–1000), `gueltigkeit_s` (2,0, 0,5–30 s) (E28; umgesetzt in AP7.1 C4); wirksam erst nach Neustart (Leitplanke 4) | Team-PC, unter `%LOCALAPPDATA%\Transferarbeit-GA\bridge\` (Detailkonzept AP7.0c, 4.1 und 7.1; Umsetzung AP7.3) |
| **JSON** aktive Mapping-Konfiguration der Bridge | zuletzt gültige, übernommene Zuordnungen (E15); exportierte Team-Datei im Format 1 | Team-PC, unter `%LOCALAPPDATA%\Transferarbeit-GA\bridge\` (Detailkonzept AP7.0c, 7.1; Umsetzung AP7.3) |
| **JSON** Arbeitsdatei des Teams (AP13, E37) | `team_mapping.json`, Team-Mapping im Format 1; **massgebend** für das Team; schreibt nur der Mapping-Editor (atomar, vorher Sicherung in `editor_sicherungen\`, höchstens 20) | Team-PC, im Teamordner `%LOCALAPPDATA%\Transferarbeit-GA\bridge\team<n>\` |
| **JSON** Mapping-Austausch | Vorlagen und Team-Mappings (Import/Export) | Datei |
| **JSON** Beispiele | Beispielkonfigurationen ohne Zugangsdaten | `config/` im Projekt; Testmaterial der Testkonfiguration in `config/test/`: ETS-Projekt (unverändert, als Binärdatei geschützt) und `LIESMICH.md` (erstellt und geprüft, AP7.1 C6), mit dem ersten AP7-Commit `88bdde0` (24.11.2026) ins Repository aufgenommen |

- Nur die Dozenten-Anwendung greift auf die Datenbank zu (ein einziger Schreiber).
- Datenbankzugriff mit einer Verbindung pro Aufruf (in AP1.3 nachgewiesen: 5 parallele Aufrufe
  ohne Fehler, alle Verbindungen geschlossen), Fremdschlüssel pro Verbindung eingeschaltet.
- Zeitstempel als ISO-Text (AP1.2, T8).

### 4.2 Datenbankschema (in AP3 festgelegt; Schema-Version 3 seit AP5.3)

Umgesetzt in `common.datenbank`; `PRAGMA user_version = 3` (bis AP6: 1; AP5.2: 2).

```
teams(id, nummer UNIQUE CHECK 1–10, name, aktiv CHECK 0/1, sim_startwert, sim_startwerte)
broker(id CHECK id = 1, name UNIQUE, host, port CHECK 1–65535, basis CHECK Länge 1–32)   -- höchstens eine Zeile
mapping_vorlagen(id, name UNIQUE, beschreibung, version, geaendert)
vorlage_eintraege(id, vorlage_id → mapping_vorlagen ON DELETE CASCADE, position, bezeichnung,
                  richtung CHECK, topic_relativ, ga, dpt CHECK, uebersetzung (JSON), aktiv CHECK 0/1,
                  UNIQUE(vorlage_id, bezeichnung))
team_mappings(id, team_id → teams UNIQUE ON DELETE CASCADE, name,
              vorlage_id → mapping_vorlagen ON DELETE SET NULL, vorlage_version, version, geaendert)
team_eintraege(id, team_mapping_id → team_mappings ON DELETE CASCADE, … wie vorlage_eintraege …,
               UNIQUE(team_mapping_id, bezeichnung))
```

Gegenüber dem Entwurf ergänzt: `team_mappings.name` und `position` in den Einträgen (Name und
Reihenfolge bleiben erhalten).

**Schema-Version 2 (AP5.2):** Die Tabelle `broker` hält genau den einen gemeinsamen Broker (`id = 1`) samt Topic-Basis. Team-Topics werden nie gespeichert, sondern immer aus Topic-Basis und Teamnummer abgeleitet. Teamnamen sind höchstens 40 Zeichen lang (Prüfung in Python). Eine Datenbank der Version 1 wird beim Start migriert:

1. Sicherungskopie `dozent.db.v1.bak` neben der Datenbank (`sqlite3.backup`, danach `integrity_check` und Versionsprüfung der Kopie); eine vorhandene Sicherung wird nie überschrieben (dann Name mit Zeitstempel).
2. In **einer** Transaktion (`BEGIN IMMEDIATE`): Tabelle `broker_v2` anlegen, die bisherige Broker-Zeile mit Topic-Basis `B-TGA-23-T-a` übernehmen, alte Tabelle löschen, neue umbenennen, `user_version = 2`.
3. Bei mehr als einer Broker-Zeile oder einem Fehler: Abbruch, Datenbank unverändert, verständliche Meldung, kein Fenster. Eine höhere Version als 2 wird abgelehnt.

Teams, Vorlagen und Team-Mappings bleiben unverändert (geprüft mit einer echten, vom Code der Version 1 erzeugten Datenbank, Protokoll AP5.2). Keine Zugangsdaten in der Datenbank (E12). Zeitstempel als ISO-Text (UTC).

**Schema-Version 3 (AP5.3, S5):** Einzige Änderung: `broker.basis` höchstens 32 statt 12 Zeichen. Weil SQLite einen
CHECK nicht ändern kann, wird die Tabelle `broker` nach demselben Verfahren neu angelegt (Hilfstabelle `broker_neu`).
- Version 2 → 3: Sicherungskopie `dozent.db.v2.bak`, danach in einer Transaktion Broker-Zeile unverändert übernehmen,
  `user_version = 3`.
- Version 1 → 3: wie oben unter Version 2 beschrieben (Sicherung `dozent.db.v1.bak`, Topic-Basis `B-TGA-23-T-a`), aber
  direkt auf 3; es entsteht keine v2-Sicherung.
- Fehler: Datenbank unverändert (byte-gleich). Eine höhere Version als 3 wird abgelehnt.
- Geprüft mit einer echten, vom Code der Version 2 erzeugten Datenbank (`tests/grundlagen/_altbestand_v2.dozentdb`,
  Protokoll AP5.3).

**Zuständigkeiten:**

| Tabelle | Inhalt | Zuständig |
|---|---|---|
| `teams` | Teams 1–10, Name, aktiv, Simulator-Startwerte | Dozenten-Anwendung (Teamverwaltung, AP5.2) |
| `broker` | der gemeinsame Broker (Host, Port, Topic-Basis) ohne Zugangsdaten | Dozenten-Anwendung (AP5.2) |
| `mapping_vorlagen`, `vorlage_eintraege` | gemeinsame Vorlagen mit Version | Dozenten-Anwendung (Mapping-Verwaltung, AP6) |
| `team_mappings`, `team_eintraege` | genau ein Mapping pro Team (Leitplanke 5), Herkunft aus Vorlage (E8), Version | Dozenten-Anwendung (AP6) |

**Zugriff:** ausschliesslich die Dozenten-Anwendung, über `common.datenbank.Datenbank`:
eine Verbindung pro Aufruf, Fremdschlüssel eingeschaltet, zusammengehörige Änderungen in einer
Transaktion (`BEGIN IMMEDIATE` … `COMMIT`/`ROLLBACK`), Versionsprüfung bei Vorlagen und
Team-Mappings. Pfade in OneDrive oder auf Netzwerkfreigaben werden abgelehnt.

## 5. Prozess- und Thread-Modell

### 5.1 Prozesse

| Anwendung | Prozesse | Threads |
|---|---|---|
| Dozenten-Anwendung | 1, höchstens eine Instanz pro Benutzer (AP5.2) | pywebview im Hauptthread; ein Thread pro API-Aufruf (von pywebview, in AP1.3 beobachtet); pro gestartetem Simulator zwei Threads (`sim-team<n>-steuerung`, `sim-team<n>-ausgabe`); ein Paho-Thread für den MQTT-Monitor (`paho-mqtt-client-ga-dz-…`, AP5.3; schreibt nur in den Ringpuffer, greift nie auf die Oberfläche zu) und beim Wechsel oder Beenden kurz der Hilfsthread `mqtt-monitor-stopp`; seit AP14 ein zweites pywebview-Fenster (Statusfenster) im selben Prozess mit eigener Lese-API, deren Aufrufe ebenfalls in eigenen Threads laufen, und beim Schliessen des Hauptfensters der Ereignis-Thread von `closed`, der das Statusfenster schliesst |
| Hallenbad-Simulator | 1 pro Team, gestartet von der Dozenten-Anwendung (E9); alle im Job Object der Dozenten-Anwendung (S3, AP5.2). Aus der virtuellen Umgebung entstehen je Simulator drei Prozesse im Job: Startprogramm `python.exe`, `conhost.exe` und Interpreter | wie im Original: Simulations-Thread + Paho-Thread; zusätzlich Lesen von stdin (Kapitel 5.3) |
| Bridge | 1 pro Team-PC (E1) | umgesetzt in AP7.4 (Konsolenbetrieb) und AP7.5 (Oberfläche); Prüfstand siehe Kapitel 1.2 (MQTT real in AP7.4f-5, KNX teilweise real in AP7.5e5): Hauptthread (Konsole: wartet auf Signal bzw. Ende; Oberfläche: Tkinter-Ereignisschleife), Paho-Thread und Thread für die MQTT-Erstverbindung, KNX-Thread mit eigener asyncio-Schleife (darin Vermittler, Mapping-Engine, Sendewerk mit dem einzigen Sendeablauf, Tick und Wartungszyklus), ein Worker für die Vorbereitung von Konfigurationswechseln; nur mit Oberfläche zusätzlich die kurzen Hilfsthreads `gui-start` und `gui-beenden` |

### 5.2 Regeln für die Threads

- **Dozenten-Anwendung:** Der Paho-Thread legt empfangene Werte nur in einem mit einer Sperre
  geschützten Speicher ab. Die Python-API liefert bei der Abfrage im Sekundentakt (E6) eine Kopie.
  Keine Datenbankverbindung wird zwischen Threads geteilt.
  Seit AP14 liest das Statusfenster mit `statusanzeige_momentaufnahme()` alle Teams unter einer
  einzigen Sperrenerfassung; die Aufbereitung (Datenstand, Balken, Einstufung) läuft ausserhalb der Sperre.
- **Bridge (umgesetzt in AP7.4, Detailkonzept AP7.0c, 4.2):** Übergaben an die KNX-Schleife über
  `asyncio.run_coroutine_threadsafe` bzw. `loop.call_soon_threadsafe`; an Tkinter über `root.after` (umgesetzt
  in AP7.5, siehe Punkt «Oberfläche» unten).
  - **In der KNX-Schleife:** die Datenflüsse des Vermittlers (MQTT → KNX, KNX → MQTT, Tick, Wartung), die
    Zustandswechsel der Engine im laufenden Betrieb (einschliesslich der Umschaltung der Tabelle bei einem
    Konfigurationswechsel) und alle Zustandswechsel des Sendewerks im Betrieb.
  - **Ausserhalb der KNX-Schleife:** die Vorbereitung eines Konfigurationswechsels im Worker `konfig-wechsel`
    (Vorbedingungen, `AktiveKonfiguration.uebernehmen()` mit der Bereitstellungs-Engine, Einreihen des Auftrags);
    die Wechselzähler `konfigwechsel_abgelehnt` (im Worker bzw. im aufrufenden Thread) und
    `konfigwechsel_unvollstaendig`, soweit der Fehler im Worker eintritt (nach dem Speichern beim Einreihen oder
    nach Ablauf der Frist); das Erfassen offener Wechsel in `konfiguration_uebernehmen()` im
    aufrufenden Thread; `stoppen()` aus jedem Thread (setzt den Stopp, schliesst den Worker, das Beenden des
    Ticks wird in die Schleife übergeben). Meldungen gehen dabei an die thread-sichere Diagnose. Beim Start
    baut der Lebenszyklus die Komponenten im Hauptthread auf.
  - **Paho-Rückrufe** setzen den Annahmezeitpunkt, prüfen S2, zählen unter einer Sperre und übergeben Nachrichten
    und Zustände mit `call_soon_threadsafe`; das Verwerfen retained `…/set`-Nachrichten und jede Verarbeitung
    laufen erst in der Schleife. Nach `MqttKanal.beenden()` werden keine Nachrichten mehr angenommen (Zähler
    `verworfen_beendet`).
  - **MQTT-Erstverbindung und Beenden (AP7.4f-4a/4b):** Der Thread `mqtt-verbinden` wiederholt die Erstverbindung
    auch nach unerwarteten Ausnahmen (Stacktrace im Log, Zähler `erstverbindung_unerwartet` zusätzlich zu
    `erstverbindung_fehlgeschlagen`, Meldung an die Diagnose, Aufräumen eines bereits gestarteten
    Paho-Netzwerkthreads, Wartezeit wie bei `MqttFehler`); nach `beenden()` gibt es keinen weiteren Versuch.
    `MqttKanal.beenden()` ruft `disconnect()` auch bei bereits getrennter Verbindung auf (beendet die
    Wiederverbindung von Paho) und `loop_stop()` in einem Hilfsthread `mqtt-stoppen` mit begrenzter Wartezeit;
    `True` nur bei tatsächlichem Stopp, sonst `False` mit den Gründen in `stopp_fehler`. Ein hängendes
    `loop_stop()` wird gemeldet, aber nicht erzwungen beendet (Protokoll AP7.4, 4.11). Die Zähler des MQTT-Kanals
    (darunter `erstverbindung_unerwartet` und `verworfen_beendet`) übernimmt die Wartung des Vermittlers in das
    Diagnose-Abbild (`komponenten["mqtt"]`); `Vermittler.konfigurationsstand` ist dagegen nur eine Eigenschaft
    des Vermittlers und nicht Teil des Diagnose-Abbilds.

  KNX-Kanal, Sendewerk und MQTT-Kanal kennen die Mapping-Engine nicht; der Vermittler (`vermittler.py`)
  verbindet sie, der Lebenszyklus (`lebenszyklus.py`) baut alles auf und fährt es herunter.
  Die Engine ist frei von Netz-, Datei-, Uhr- und GUI-Zugriffen; die aktive Engine-Tabelle ist
  unveränderlich und wird bei einer Übernahme als Ganzes ersetzt.
- **Oberfläche der Bridge (umgesetzt in AP7.5, Kapitel 1.4):**
  - Tkinter ausschliesslich im Hauptthread; alle Aktualisierungen über `root.after` (Takt 500 ms).
  - `Bridge.starten()` und `Bridge.beenden()` laufen in den Hilfsthreads `gui-start` bzw. `gui-beenden`; diese
    berühren kein Widget und melden ihr Ergebnis über ein `threading.Event`, das der Hauptthread per
    `root.after` abfragt. `beenden()` wird höchstens einmal aufgerufen, nach der Rückfrage «Bridge beenden?».
  - Signalhandler (Ctrl+C) setzen nur ein Ereignis; der Takt beendet daraufhin ohne Rückfrage.
  - Daten nur aus `abbild()` und `aktive_konfiguration()` (Kopien). Die Übernahme einer Mapping-Datei läuft im
    Worker des Vermittlers; die Oberfläche fragt das Future nur per `root.after` ab, ohne eigenen Thread und
    ohne zu blockieren. Beim Beenden wird die Abfrage angehalten; einen laufenden Wechsel schliesst der
    Lebenszyklus ab (`stoppen()`, `wechsel_abwarten()`).
  - Rückrufe vom Fenster an Root und Übernahmesteuerung sind schwache Referenzen, damit das Fenster und seine
    Tk-Variablen nicht über einen Referenzzyklus in einem fremden Thread freigegeben werden.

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

**Stand nach AP4:** umgesetzt in `src/simulator/hallenbad.py` und **nachgewiesen (P4)**, inklusive
Absturz der übergeordneten Anwendung (Ende von stdin) und Last Will beim harten Abbruch.
Ressourcenbedarf für 10 Simulatoren: rund 314 MB und ≈ 2 % eines CPU-Kerns (P8).

**Erstverbindung (E18):** Schlägt die erste Verbindung fehl, endet der Simulator mit Exit-Code 2.
Die Dozenten-Anwendung meldet das und darf begrenzt automatisch neu starten (keine endlose
Schleife; Anzahl und Abstände in AP5).

**Hinweise für die Prozessverwaltung (AP5, aus AP4):**
- Das `Popen`-Objekt muss bis zum Stopp gehalten werden; sonst schliesst Python die stdin-Pipe
  und der Simulator beendet sich.
- Beim Start über `Scripts\python.exe` der virtuellen Umgebung ist `Popen.pid` die PID des
  Startprogramms, nicht des Interpreters (in der EXE entfällt das Startprogramm).

**Stand nach AP5.2 – Job Object (S3, revidiert AP5-Entscheid D1):** Die Prozessverwaltung legt ein Windows Job Object mit `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` an (`dozent/windows_job.py`, nur `ctypes`) und ordnet jeden Simulator unmittelbar nach `Popen` zu. Das Job-Handle ist nicht vererbbar. Endet die Dozenten-Anwendung – auch hart (Task-Manager, Absturz) –, schliesst Windows das Handle und beendet alle Simulatoren, auch hängende; gemessen höchstens 0,009 s (Kriterium 2 s, Protokoll AP5.2). Fremde Python-Prozesse sind nicht betroffen. Das geordnete Beenden über stdin `stop` bleibt der Normalfall. Schlägt die Zuordnung fehl, läuft der Simulator weiter, wird protokolliert und in der Oberfläche als «ohne Absicherung» gekennzeichnet.

### 5.4 Konfigurationsänderungen

Änderungen an Broker, Port oder KNX-Gateway werden erst nach einem **Neustart** der betreffenden
Anwendung wirksam (Leitplanke 4). Bei laufenden Simulatoren gilt das pro Simulator-Prozess.

**Dozenten-Anwendung (AP5.2):** Gespeicherte Änderungen an Broker, Topic-Basis, Zufallsstartwert oder Startwerten wirken beim nächsten Start des jeweiligen Simulators. Kein automatischer Neustart: Läuft ein Simulator mit älterer Konfiguration, zeigt die Oberfläche einen Hinweis mit den abweichenden Feldern; «Neu starten» übernimmt den gespeicherten Stand.

### 5.5 Start und Beenden der Dozenten-Anwendung (AP5.2)

1. Argumente lesen, Konsolen-Logging einrichten.
2. **Einzelinstanz:** Sperre auf `%LOCALAPPDATA%\Transferarbeit-GA\dozent\dozent.lock`. Ist sie belegt: Meldung «Die Dozenten-Anwendung läuft bereits …», Exit-Code 1 – vor Logdatei, Datenbank, Fenster und Simulatoren. Andere Anwendungen und Bridges sind nicht betroffen (eigene Sperrdateien).
3. Logdatei einrichten (S6), `sys.excepthook` und `threading.excepthook` setzen.
4. Datenbank öffnen (ggf. Migration 1 → 2), Teams 1–10 sicherstellen, Prozessverwaltung mit Job Object vorbereiten (noch kein Prozess).
5. Fenster öffnen; Simulatoren starten nur auf ausdrückliche Bedienung. Die Oberfläche übergibt dabei nur die Teamnummer; Broker, Topic-Basis und Startwerte liest Python aus der Datenbank. Ohne gültigen Broker oder für ein inaktives Team wird nichts gestartet.
6. Nach dem Schliessen des Fensters (auch nach einem Fehler in der Oberfläche): alle Simulatoren geordnet herunterfahren (M5), Ergebnis protokollieren, Hooks und Logdatei zurücksetzen, Sperre freigeben.
7. Hartes Ende: Windows gibt die Sperre frei und beendet über das Job Object alle Simulatoren.

### 5.6 Protokoll der Dozenten-Anwendung (S6, revidiert AP5-Entscheid D5)

- Datei `%LOCALAPPDATA%\Transferarbeit-GA\dozent\dozent.log`, `RotatingFileHandler` mit 1 MiB und 4 Sicherungen, UTF-8; Stufe INFO, mit `--debug` DEBUG. In der Datei vollständige Tracebacks, auf der Konsole ohne `--debug` keine.
- Protokolliert werden Start und Ende der Anwendung, Migration, Start und Stopp der Simulatoren, Zustandswechsel, unerwartete Prozessenden, fehlgeschlagene Job-Zuordnungen, Konfigurationsänderungen (nur Feldnamen und Teamnummer) und Fehler.
- Datenschutz: keine Teamnamen, keine MQTT-Nutzdaten; Benutzerpfade werden durch `%LOCALAPPDATA%`, `%USERPROFILE%`, `%TEMP%` usw. ersetzt.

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

**Rollen und Topic-Regeln (E23, E30; umgesetzt in AP7.1 C2):** Eine Zuordnung **sendet**, wenn ihre Richtung
`mqtt_zu_knx` oder `bidirektional` ist (verarbeitet `…/set`), und **meldet**, wenn ihre Richtung `knx_zu_mqtt`
oder `bidirektional` ist (veröffentlicht `…/status`). Geprüft werden nur aktive Zuordnungen:

| Regel | Inhalt |
|---|---|
| R-T1 | höchstens eine sendende Zuordnung pro Topic |
| R-T2 | höchstens eine meldende Zuordnung pro Topic |
| R-T3 | **F3-Paar:** genau eine nur sendende und genau eine nur meldende Zuordnung auf demselben Topic sind erlaubt, wenn beide denselben DPT haben; die Gruppenadressen dürfen verschieden sein (Schalt-GA und Status-GA) |
| R-T4 | eine bidirektionale Zuordnung belegt ihr Topic allein |

Unverändert gilt: gleiche Gruppenadresse nur mit gleichem DPT; mehrere meldende Zuordnungen einer GA auf
verschiedene Topics und mehrere sendende Zuordnungen verschiedener Topics auf dieselbe GA sind erlaubt.
Unterschiedliche Übersetzungen innerhalb eines F3-Paars sind ein Hinweis (H1, `mapping.hinweise()`), kein
Fehler (F-B). Details: Detailkonzept AP7.0c, Kapitel 3.1.

Unterstützt werden ausschliesslich die DPT `1.001`, `1.007`, `1.008`, `3.007`, `5.001`, `5.003` (E13).
Die Umwandlung dieser DPT bei allgemeinen Zuordnungen über xknx ist real teilweise nachgewiesen (P6, Stand nach
AP7.6 im Entscheidungsprotokoll).
Weitere DPT sind nach einem separaten Entscheid über `common.dpt` ergänzbar, ohne den Bridge-Kern zu ändern;
das Datenbankschema muss dafür angepasst werden (siehe 1.1).
Wertübersetzungen sind optional (z. B. `EIN`/`AUS` ↔ `1`/`0`; der Simulator verwendet `EIN`/`AUS`,
die Original-Bridge `ON`/`OFF`).

**Richtungsabhängige Prüfung der Wertübersetzung (E16):**

| Richtung | Regel |
|---|---|
| MQTT → KNX | Mehrere MQTT-Werte dürfen auf denselben KNX-Wert zeigen (z. B. `STEP_DOWN` und `STOP` → `INCREASE`, wie in der Original-Bridge) |
| KNX → MQTT | Die Übersetzung muss eindeutig umkehrbar sein |
| bidirektional | Die Übersetzung muss eindeutig umkehrbar sein |

Die Eindeutigkeit wird nach der KNX-Rundung beurteilt; alle übrigen Regeln (gültige Zielwerte,
kein umgedeuteter Standardwert, keine leere Tabelle) gelten in jeder Richtung. `STEP_UP` und
`STEP_DOWN` der Original-Bridge sind in allen Richtungen abbildbar. Umgesetzt in
`common.mapping` und `common.dpt`. Details:
[entscheidungsprotokoll.md – E16](entscheidungsprotokoll.md#e16--richtungsabhängige-wertübersetzung-neu-20112026).

### 6.3 Vorlagen und Teamkopien (E8)

- Zuweisen einer Vorlage an ein Team erzeugt eine unabhängige Kopie und vermerkt Vorlage und Vorlagenversion.
- Spätere Änderungen an der Vorlage verändern bestehende Team-Mappings nicht.
- Eine Vorlage wird nur durch ausdrückliches erneutes Zuweisen für ausgewählte Teams übernommen.

### 6.3a Datenhoheit der Teams (E37, AP13)

Die Teams bearbeiten ihre Mapping-Konfiguration selbständig im Mapping-Editor. Datenfluss:

```
Lehrperson (optional)                  Team-PC (Teamordner team<n>)
dozent.db ──Export──► Datei ──Öffnen──► Mapping-Editor ──Speichern──► team_mapping.json (massgebend)
   ▲                                        │   (Prüfung wie Bridge,       │
   └────Import (Vorschau, Bestätigung)◄─Export   Sicherung, atomar)         │ «Mapping-Datei übernehmen …»
                                                                           ▼
                                               Bridge ──prüft erneut──► aktive_konfiguration.json (E15)
```

| Datenstand | Schreibt | Liest |
|---|---|---|
| Vorlage, Teamkopie in `dozent.db` | nur die Dozenten-Anwendung | Dozenten-Anwendung |
| `team_mapping.json` | nur der Mapping-Editor des Teams | Editor, Bridge (bei der Übernahme) |
| `editor_sicherungen\*.json` | nur der Mapping-Editor | Editor («Sicherung öffnen …») |
| `aktive_konfiguration.json` | nur die Bridge | Bridge, Editor (nur lesen, Abgleich) |

Schutzmassnahmen: Teamnummer beim Start (`--team N`); nur Dateien des eigenen Teams, eine Vorlage nur als Kopie für
das Team; Einzelinstanz `editor.lock`; Erkennen fremder Änderungen der Arbeitsdatei über einen SHA-256-Fingerabdruck
(Konflikt statt stillem Überschreiben); Rückfrage vor dem Ersetzen durch einen Inhalt aus anderer Quelle; Sicherung
vor jedem Überschreiben; Export nie auf die aktive Datei der Bridge, die Arbeitsdatei, eine Vorlage oder die Datei
eines anderen Teams. Die Teamkopie in der Datenbank wird nicht automatisch abgeglichen (E4: keine Live-Verteilung).
Konzept und Nachweise: [AP13_konzept_team_editor.md](../arbeitspakete/AP13_konzept_team_editor.md),
[AP13_team_mapping_editor.md](../arbeitspakete/AP13_team_mapping_editor.md).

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

**Bridge (umgesetzt in AP7.3 `aktive_konfig.py`; Laufzeitwechsel in AP7.4 `vermittler.py`):**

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

- **Rückmeldung (AP7.3/AP7.4; Oberfläche ab AP7.5):** Die Bridge meldet über Rückgabewerte (`Uebernahme` aus
  `aktive_konfig.py`, `Wechselergebnis` mit `ok`, `aktiv`, `gespeichert`, `abos_vollstaendig`, `tick_korrekt`,
  `fehler`, `hinweise` aus `vermittler.py`), über abfragbare Zustände (`AktiveKonfiguration.aktiv`/`gespeichert`,
  `Vermittler.konfigurationsstand`, siehe unten), über die Diagnose (Protokoll, Zähler, `abbild()`) und über das
  Log (Konsole und `bridge.log`). **Seit AP7.5** gibt es einen Bedienweg in der Oberfläche (Kapitel 1.4,
  `gui/uebernahme.py`): Dateiwahl, Bestätigung, Aufruf von `Vermittler.konfiguration_uebernehmen()` und Anzeige
  des `Wechselergebnis` («Fehler anzeigen» im Ablauf oben). Im Konsolenbetrieb gibt es weiterhin keinen
  Bedienweg für den Wechsel. Bekannter Randfall: Scheitert die Aktivierung in der Bereitstellung erst nach dem
  Speichern, meldet der Vermittler `gespeichert=False`, obwohl die neue Datei gespeichert ist; die Oberfläche
  zeigt dann «Speicherzustand unklar» (Erkennung über den Meldungstext; Kernkorrektur nicht freigegeben,
  [AP7_5_bridge_gui.md](../arbeitspakete/AP7_5_bridge_gui.md), Kapitel 11).
- **Neustart:** Die Bridge lädt die gespeicherte aktive Konfiguration und validiert sie erneut.
  Ist keine gespeicherte Konfiguration vorhanden oder ist sie nicht lesbar bzw. ungültig (z. B. von
  Hand verändert), startet die Bridge **ohne Zuordnungen**, und der Fehler bleibt sichtbar; es gibt
  keine stillschweigende Aktivierung (E20, E30; Detailkonzept AP7.0c, 7.2).
- **Laufzeitwechsel (AP7.4):** Die Bridge übernimmt eine neue Datei über eine Bereitstellungs-Engine im Worker
  und schaltet Engine-Tabelle, Sendewerk und MQTT-Abos danach in einem Aufruf der KNX-Schleife um
  ([AP7_4_kanaele_lebenszyklus.md](../arbeitspakete/AP7_4_kanaele_lebenszyklus.md), 4.5). Nach dem Speichern
  werden zwei Fälle unterschieden:
  - **gespeichert, aber nicht aktiv** (`gespeichert=True`, `aktiv=False`): Der Fehler tritt vor oder bei der
    Umschaltung von Engine und Sendewerk auf (z. B. keine Bestätigung aus der KNX-Schleife innert der Frist,
    Vermittler gestoppt, Umschaltung gescheitert und zurückgenommen). Meldung «Gespeichert, aber nicht vollständig
    aktiv; nach Neustart geladen.»; die bisherige Tabelle bleibt in Betrieb.
  - **aktiv, aber nicht vollständig umgesetzt** (`aktiv=True`, `ok=False`): Engine und Sendewerk arbeiten mit der
    neuen Tabelle, aber Wecken des KNX-Kanals, MQTT-Abos oder Tick sind nicht gelungen. Meldung «Konfiguration …
    aktiv, aber nicht vollständig: …»; Abos und Tick werden bei der Wartung erneut gesetzt.

  **Gespeicherte und tatsächlich aktive Konfiguration (AP7.4f-4a/4b):** `AktiveKonfiguration.gespeichert` (mit
  `gespeichert_herkunft`) ist die zuletzt gültig gespeicherte Konfiguration, die nach einem Neustart geladen wird.
  `aktiv` und `herkunft` nennen die Konfiguration der Tabelle, mit der die laufende Engine tatsächlich arbeitet:
  Der Vermittler übergibt die laufende Engine mit `aktivierung_extern(laufende_engine)`, und `aktiv` wird bei
  jedem Zugriff aus deren Tabelle abgeleitet. Ist diese Tabelle unbekannt (verletzte Invariante), sind `aktiv` und
  `herkunft` `None` und `aktiv_bekannt` `False` – es wird nie eine andere Konfiguration als aktiv ausgegeben. Der
  Stand ist über `Vermittler.konfigurationsstand` ablesbar:

  | Stand | Bedeutung |
  |---|---|
  | `inkonsistent` | laufende Tabelle unbekannt; der betroffene Wechsel meldet `ok=False` |
  | `gespeichert_nicht_aktiv` | gespeicherte ≠ laufende Konfiguration (Fall «gespeichert, aber nicht aktiv» oben) |
  | `aktiv_unvollstaendig` | gespeicherte = laufende Konfiguration, Abos oder Tick noch nicht umgesetzt |
  | `vollstaendig` | gespeicherte = laufende Konfiguration, vollständig umgesetzt |

  Ohne `aktivierung_extern()` bleibt das Verhalten von AP7.3 unverändert (die eigene Engine ist die laufende).
  `starten()` muss vor `aktivierung_extern()` laufen. Einzelheiten: Protokoll AP7.4, 2.2 und 4.5.

  Die Anzeige in der Oberfläche (E25) ist in AP7.5 umgesetzt: Statusbereich (Stand) und Reiter «Zuordnungen»
  (Hinweis bei `gespeichert_nicht_aktiv`, `aktiv_unvollstaendig` und `inkonsistent`).
- **Dozenten-Anwendung:** Ein Import wird vollständig geprüft und nur als Ganzes in **einer
  SQLite-Transaktion** übernommen. Ist er ungültig oder scheitert die Transaktion, wird nichts
  gespeichert; der bisherige Stand bleibt. Die SQLite-Datenbank ist dauerhaft (E5).
- Fehler werden in der Oberfläche der Bridge (E25; umgesetzt in AP7.5: Ergebnisanzeige der Übernahme,
  Reiter «Zuordnungen» und «Diagnose») sowie in Rückgabewerten, Diagnose und Log der Bridge bzw. in der
  Dozenten-GUI und im Log angezeigt.
- Zur Prüfung gehören die richtungsabhängigen Topic-Regeln R-T1–R-T4 (Kapitel 6.2). Hinweise H1
  (`mapping.hinweise()`) machen eine Konfiguration nicht ungültig; die Bridge zeigt sie in der
  Zuordnungsübersicht (umgesetzt in AP7.5) und im Protokoll (beim Start; bei einem Wechsel im `Wechselergebnis`),
  die Dozenten-Oberfläche zeigt sie nicht (O-1). Die frühere Prüfung auf Überschneidungen mit eingebauten
  Bridge-Funktionen (P7) ist durch E30 aufgehoben.
- Das atomare Speichern unter Windows ist in AP3 nachgewiesen, auch bei echtem Prozessabbruch
  (P9; umgesetzt in `common.konfiguration`). In der Bridge ist es in AP7.3 integriert
  (`aktive_konfig.py`, `speichere_json_atomar`).

## 7. Fehlerbehandlung und Sicherheitsgrenzen

### 7.1 Fehlerbehandlung

| Bereich | Regel |
|---|---|
| Python-API der Dozenten-Anwendung | Einheitliches Rückgabeformat `{ok, daten}` / `{ok: false, fehler}` (E11); Eingaben werden in Python geprüft, auch Datentypen (AP1.3, T10c) |
| Unerwartete Fehler | werden abgefangen und protokolliert; die Oberfläche bleibt bedienbar (AP1.3, T10d) |
| Anzeige | Werte nur als Text (`textContent`), kein HTML aus Daten (AP1.3, T10e) |
| Mapping-Prüfung | Gruppenadresse, DPT (E13), Richtung, relatives Topic, Übersetzung (E16), eindeutige Bezeichnungen, gleiche GA nur mit gleichem DPT, richtungsabhängige Topic-Regeln R-T1–R-T4 (E23, E30); Hinweise H1 getrennt (`mapping.hinweise()`) |
| MQTT | automatische Wiederverbindung; Last Will für den Online-Status |
| Simulator-Prozesse | Doppelstart pro Team wird verhindert; Stopp kontrolliert, erzwungen nur als Rückfall (5.3); beim harten Ende der Dozenten-Anwendung beendet das Job Object alle Simulatoren (S3, AP5.2) |
| Dozenten-Anwendung | Einzelinstanz (5.5); unbehandelte Fehler mit Traceback in der Logdatei (5.6) |

### 7.2 Datensicherheit

- Datenbank ausserhalb von OneDrive (E5).
- Keine Zugangsdaten im Repository, in der Datenbank oder in Exporten (E12; `.gitignore` deckt `.env` und `secrets/` ab).

### 7.3 Sicherheitsgrenzen des öffentlichen Brokers (E12)

> **Nachtrag AP5.2 (05.12.2026):** Auch die Dozenten-Anwendung und die von ihr gestarteten Simulatoren haben keinen voreingestellten Broker mehr; ohne gespeicherten Broker startet kein Simulator. Der öffentliche Testbroker bleibt als Einstellung möglich; dann gelten die folgenden Grenzen unverändert.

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

**Anderer Broker (E36):** Die Bridge kann jeden erreichbaren Broker über IPv4-Adresse oder DNS-Namen nutzen. Ohne
Zugangsdaten gelten die obigen Risiken für jeden Broker, auf den andere zugreifen können; ein anonymer eigener
Broker ist nur in einem abgeschlossenen Netz vertretbar. Benutzer/Passwort und TLS sind nicht umgesetzt; ein
Lösungsvorschlag steht in
[AP7_4f5_mqtt_integration.md](../arbeitspakete/AP7_4f5_mqtt_integration.md), Kapitel 7.

## 8. Bereitstellung (E10)

- Zwei Windows-Anwendungen: **Dozenten-Anwendung** (inkl. Start der Simulatoren) und **Bridge**.
- EXE-Erstellung erst nach erfolgreichem Machbarkeitstest (P2, P3).
- Bis dahin Start aus der virtuellen Umgebung.

## 9. Offene technische Prüfungen

Siehe [entscheidungsprotokoll.md – Offene technische Prüfungen](entscheidungsprotokoll.md#offene-technische-prüfungen)
(offen bzw. teilweise offen: P1–P3, P6; P5 durch E15, P10 durch E22 (für die Bridge, umgesetzt in AP7.1 C3)
und P11 durch E16 entschieden; P7 durch E30 aufgehoben; P9 in AP3, P4 und P8 in AP4 nachgewiesen).
Zum K4-Nachweis siehe den Hinweis zu P1/K4 im Entscheidungsprotokoll.

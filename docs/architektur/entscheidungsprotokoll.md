# Entscheidungsprotokoll – Architektur

Projekt: KI-gestützte Erweiterung der Gebäudeautomation-Lernumgebung

| | |
|---|---|
| **Stand** | 31.12.2026 (AP14: E38 neu – Statusanzeige als zweites Fenster der Dozenten-Anwendung; E1–E37 unverändert); zuvor 29.12.2026 (AP13: E37 neu – Datenhoheit der Teams über ihre Mapping-Datei, Mapping-Editor; E1–E36 unverändert); zuvor 06.12.2026 (AP5.3: Festlegungen des Auftraggebers zu S5 und zum MQTT-Monitor festgehalten; siehe «Festlegungen zu AP5.3»; F-C mit S5 erledigt; keine Änderung an E1–E36); zuvor am selben Tag (AP7.7: Festlegungen des Auftraggebers zum Mehrteambetrieb, zur Einrichtung (S1) und zur Einzelinstanz der Bridge (S2) festgehalten; siehe «Festlegungen zu AP7.7»; keine Änderung an E1–E36); zuvor 05.12.2026 (AP5.2: Festlegungen des Auftraggebers zur Dozenten-Verwaltung festgehalten – E12 für die Dozenten-Anwendung präzisiert, Revision der AP5-Entscheide D1 und D5 durch S3 und S6; siehe «Festlegungen zu AP5.2»); zuvor am selben Tag (Nachtrag zu F-E: Testprofil und zugehörige AP7.6-Nachweise vollständig versioniert und auf `origin/main` veröffentlicht; zuvor am selben Tag lokaler Zwischenstand; keine neue Entscheidung); zuvor 04.12.2026 (AP7.6, K20: P1/K4 und P6 nach den realen Nachweisen aus AP7.6 nachgeführt, P6 nach DPT getrennt; keine neue Entscheidung); zuvor 29.11.2026 (AP7.5f3: E25 als umgesetzt gekennzeichnet, P1/K4 nach der manuellen KNX-Virtual-Abnahme AP7.5e5 differenziert nachgeführt); zuvor am selben Tag E36 neu (AP7.4f-5); vorher 28.11.2026 (Nachtrag zu E35, AP7.4f-3), 26.11.2026 (E35 ergänzt, AP7.4c), 25.11.2026 (Nachtrag: Versionierung mit dem ersten AP7-Commit `88bdde0`, V-4 verschoben), 24.11.2026 (E20–E34 ergänzt, AP7.1 C5) und 21.11.2026 |
| **Status** | Entscheidungen E1–E38 vom Auftraggeber bestätigt und verbindlich (E7 präzisiert, E14 angepasst, E15–E19 neu, E20–E34 neu aus dem Detailkonzept AP7.0c, E35 neu aus AP7.4c, E36 neu aus AP7.4f-5 und präzisiert E12 für die Bridge, E37 neu aus AP13, E38 neu aus AP14 – siehe «Änderungsverlauf»); technische Festlegungen T1–T8 aus AP3 umgesetzt (T3 präzisiert, T5 aufgehoben) |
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
| E12 | Im Grundumfang werden keine MQTT-Zugangsdaten vorgesehen. Der öffentliche Testbroker wird verwendet. Das Sicherheitsrisiko ist ausdrücklich zu dokumentieren. | verbindlich; für die Bridge präzisiert durch E36, für die Dozenten-Anwendung und die Simulatoren durch die Festlegungen zu AP5.2 (kein voreingestellter Broker) |
| E13 | Unterstützt werden die bestehenden sechs DPT: `1.001`, `1.007`, `1.008`, `3.007`, `5.001`, `5.003`. | verbindlich |
| E14 | Das Gesamtzeitbudget beträgt 15 Arbeitstage. Bisher sind 0,25 Arbeitstage verbraucht, 14,75 Arbeitstage sind verfügbar. | verbindlich, **angepasst** (vorher: 10 Arbeitstage) |
| E15 | Die letzte gültige Mapping-Konfiguration ist neustartfest: Sie wird nach vollständiger Validierung atomar dauerhaft gespeichert und beim Neustart wieder geladen. | verbindlich, **neu** (klärt P5) |
| E17 | Simulator-Retained: Bestehende Simulator-Topics bleiben unverändert; Messwerte und bestehende `status/`-Topics werden nicht zusätzlich retained. Nur der neue Online-Status `…/team<n>/simulator/status` wird retained mit QoS 1 publiziert; der Last Will meldet retained `offline`. | verbindlich, **neu** (AP4) |
| E18 | Fehlgeschlagene Erstverbindung des Simulators: Exit-Code 2 bleibt. Die Dozenten-Anwendung erkennt und meldet den Fehler und erhält begrenzte automatische Neustartversuche (keine endlose Schleife); Anzahl und Zeitabstände werden in AP5 festgelegt. | verbindlich, **neu** (AP4) |
| E19 | Simulator-Startwerte: Standardwerte identisch mit dem Original; keine unbegründeten fachlichen Grenzwerte für `temp_aussen`, `wind`, `betriebsstunden`; technische Validierung gegen falsche Datentypen, NaN und Inf zulässig. | verbindlich, **neu** (AP4) |
| E16 | Wertübersetzungen sind richtungsabhängig: Bei MQTT → KNX dürfen mehrere MQTT-Werte auf denselben KNX-Wert abgebildet werden; bei KNX → MQTT und bidirektional muss die Übersetzung eindeutig umkehrbar sein. Die Übersetzungen der Original-Bridge (`STEP_UP`, `STEP_DOWN`) müssen weiterhin funktionieren. | verbindlich, **neu** (klärt P11) |
| E20 | Generischer Bridge-Kern: Neubau in `src/bridge/`, keine einfache Kopie der Original-Bridge; bestehende Funktionen werden erhalten und als konfigurierbare Fähigkeiten überführt. Grundsatz der drei Ebenen (Testkonfiguration, künftiger Standard, generische Bridge). | verbindlich, **neu** (AP7.0c F0) |
| E21 | Bridge-Topics bleiben `<basis>/team<n>/<rel>/set\|status`, ohne `hallenbad`-Segment; `hallenbad`, `simulator` und `bridge` bleiben als erstes Segment reserviert; Simulator-Topics getrennt und unverändert. | verbindlich, **neu** (AP7.0c F1) |
| E22 | Jede Bridge erhält eine eindeutige MQTT-Client-ID mit höchstens 23 Zeichen, je Team eindeutig; ein Hash-Anteil zur Kollisionsvermeidung ist erlaubt. | verbindlich, **neu** (AP7.0c F2; klärt P10 für die Bridge) |
| E23 | Eine Funktion kann eine Schalt-GA und eine Status-GA verwenden, die auf dasselbe MQTT-Topic abgebildet werden (F3-Paar); bestehende Daten werden nicht stillschweigend inkompatibel. | verbindlich, **neu** (AP7.0c F3) |
| E24 | Beschattungs-Feedback wird zunächst direkt weitergeleitet; keine Fahrzeit- oder Positionsberechnung in der ersten Umsetzung. | verbindlich, **neu** (AP7.0c F4) |
| E25 | Erste Oberfläche der Bridge minimal: Verbindungsstatus, Zuordnungsübersicht, Telegrammmonitor. | verbindlich, **neu** (AP7.0c F5); **umgesetzt** in AP7.5 |
| E26 | KNX-Leseabfragen beim Start sind standardmässig deaktiviert; Status-GA müssen nicht lesbar sein. | verbindlich, **neu** (AP7.0c F6) |
| E27 | Keine Änderung am ETS-Testprojekt; die fehlende Testmöglichkeit für DPT 5.003 bleibt dokumentiert. | verbindlich, **neu** (AP7.0c F7) |
| E28 | Konfigurierbare Begrenzung der Telegrammrate mit Schutz gegen Telegrammfluten, ohne die normale Kommunikation zu beeinträchtigen. | verbindlich, **neu** (AP7.0c F8) |
| E29 | Dimmschritte 1–7 gemäss `common.dpt`. | verbindlich, **neu** (AP7.0c F9) |
| E30 | Keine pauschal reservierten Gruppenadressen oder Topics aus der Testanlage; Konflikte werden aus der geladenen Konfiguration abhängig von Richtung und Funktion abgeleitet; E16 bleibt verbindlich. | verbindlich, **neu** (AP7.0c F10; hebt T5 und P7 auf) |
| E31 | Präzisierung P1 (AP7.0c): strikte Trennung `/set` – `/status`; ein von KNX empfangener Status wird nie erneut als Schaltbefehl an KNX gesendet, auch nicht bei F3-Paaren. | verbindlich, **neu** (AP7.0c P1) |
| E32 | Präzisierung P2 (AP7.0c): Warteschlange mit konfigurierbarer Grösse und Gültigkeitsdauer; Verwerfen und Ablehnen mit Protokoll; Reihenfolge erhalten; keine Wiederholungen; ein STOP zu einem verworfenen Fahrbefehl wird nicht isoliert ausgeführt; keine allgemeine STOP-Priorisierung. | verbindlich, **neu** (AP7.0c P2) |
| E33 | Präzisierung P3 (AP7.0c): Die AP6-Rückwärtskompatibilität wird mit konkreten Regressionstests und Abnahmekriterien (A1–A7) nachgewiesen. | verbindlich, **neu** (AP7.0c P3) |
| E34 | Präzisierung P4 (AP7.0c): Schnittstelle für Funktionsbausteine wird dokumentiert; Bausteine selbst nur, falls benötigt. | verbindlich, **neu** (AP7.0c P4) |
| E35 | KNX-Senden über die interne xknx-Schnittstelle `cemi_handler.send_telegram` (Option B) mit echter Rückmeldung über L_DATA_CON bzw. Ausnahmen; nur für xknx 3.20.0 freigegeben, Versionsprüfung beim Start. | verbindlich, **neu** (AP7.4c; konkretisiert E-7.4-6) |
| E36 | Die Bridge hat keinen voreingestellten MQTT-Broker mehr: «broker» ist in `bridge.json` Pflicht. Jeder erreichbare MQTT-Broker kann über eine IPv4-Adresse oder einen DNS-Namen im selben Feld angesprochen werden; die Bridge selbst braucht dafür keine Internetverbindung. | verbindlich, **neu** (AP7.4f-5; präzisiert E12 für die Bridge) |
| E37 | Für den Betrieb eines Teams ist dessen eigene Mapping-Datei (JSON, Format 1) massgebend. Das Team bearbeitet sie selbständig mit dem Mapping-Editor, ohne Freigabe durch die Lehrperson; die Bridge verwendet die Datei, die das Team übernimmt. Die Dozenten-Anwendung kann Teamdateien empfangen und importieren, das ist aber keine Voraussetzung; nichts überschreibt die Datei des Teams unbemerkt. | verbindlich, **neu** (AP13; E3, E4, E8, E15 unverändert) |
| E38 | Die Statusanzeige ist ein zweites, eigenständiges Fenster der Dozenten-Anwendung im selben Prozess. Sie nutzt die bestehende MQTT-Verbindung des Monitors (keine zweite Verbindung, keine neue Client-ID), ist rein lesend (eigene Lese-API, keine Steuerfunktionen, keine MQTT-Publikationen) und wird zusammen mit dem Hauptfenster beendet. | verbindlich, **neu** (AP14; Kann-Ziel nach v1.0.0; E6, E11 und E37 unverändert) |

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
| 24.11.2026 | E20–E34 | **neu** (AP7.1 C5): Entscheide F0–F10 und Präzisierungen P1–P4 des Detailkonzepts AP7.0c (Fassung 8, vom Auftraggeber am 23.11.2026 beschlossen, Fassung 8 fachlich freigegeben); E20 enthält die Grundsatzentscheidung der drei Ebenen. Detailentscheide F-A–F-G, O-1–O-8 und V-1–V-3 nur mit Verweis (siehe «Detailentscheide zu AP7») |
| 24.11.2026 | T3 | **präzisiert**: Die Bridge verwendet die Client-ID nach E22 (`topics.bridge_client_id`, AP7.1 C3) |
| 24.11.2026 | T5, P7 | **aufgehoben** durch E30 (F10); Prüfung entfernt in AP7.1 C1 |
| 24.11.2026 | P10 | **entschieden** durch E22 und für die Bridge umgesetzt in AP7.1 C3 |
| 24.11.2026 | Rahmenbedingungen | Aussage «Bridge wird additiv erweitert, nicht neu entwickelt» an E20 angepasst |
| 25.11.2026 | F-E, O-8 | **nachgeführt**: Detailkonzept AP7.0c, ETS-Testdatei und `config/test/LIESMICH.md` sind mit dem ersten AP7-Commit `88bdde0` (24.11.2026) versioniert; keine neue Entscheidung |
| 25.11.2026 | V-4 | **verschoben** auf AP7.3/7.4 (Entscheid des Projektverantwortlichen); weiterhin nicht freigegeben und nicht umgesetzt, kein Blocker für AP7.1 (Detailkonzept, Kap. 11.3) |
| 26.11.2026 | E35 | **neu** (AP7.4c): Entscheid des Projektverantwortlichen für Option B beim KNX-Senden; ersetzt im Sendeablauf den im Detailkonzept genannten Aufruf `group_value_write` (Kap. 5, 7.3) |
| 28.11.2026 | E35 | **Nachtrag** (AP7.4f-3): Testzahlen der Stände AP7.4c und AP7.4f-1 ergänzt, E35-spezifische Prüfungen (9) separat ausgewiesen; Nachweis vom 26.11.2026 und Entscheidung unverändert |
| 29.11.2026 | E36 | **neu** (AP7.4f-5): Entscheid des Projektverantwortlichen – «broker» in `bridge.json` Pflicht, kein Standardwert `test.mosquitto.org` mehr; beliebiger erreichbarer Broker über IPv4-Adresse oder DNS-Namen. E12 gilt für Simulator und Dozenten-Anwendung unverändert; Zugangsdaten und TLS weiterhin nicht im Grundumfang |
| 29.11.2026 | E25 | **umgesetzt** in AP7.5 (Commits `16d8a89`, `44e565e`, `39f7c29`, `67a4c10`; nachgeführt in AP7.5f3): Verbindungsstatus, Zuordnungsübersicht und Telegrammmonitor in der Tkinter-Oberfläche `src/bridge/gui/`; Abweichungen vom Detailkonzept, Kapitel 8.5, im Nachtrag bei E25. Entscheidung unverändert |
| 29.11.2026 | P1 (K4) | **teilweise nachgewiesen** durch die manuelle KNX-Virtual-Abnahme AP7.5e5: Verbindung, Empfang im Monitor, Unterbruch und Wiederverbindung; **offen:** Senden über reale Zuordnungen, GA-Bezeichnungen mit realen Zuordnungen, übrige DPT (P6). Bisheriger Wortlaut von P1 erhalten |
| 04.12.2026 | P1 (K4), P6 | **nachgeführt** nach den realen Prüfungen AP7.6 mit KNX Virtual (Team 3, Testprofil): K4 – Senden über reale Zuordnungen **nachgewiesen** für alle 9 sendenden Zuordnungen, Rest benannt (GA-Bezeichnungen eingehender Telegramme in der GUI nur offline; übrige DPT siehe P6); P6 nach DPT getrennt, weiterhin **teilweise**. Keine neue Entscheidung; die offenen Codierungsfragen zu 1.007 und 3.007 (AP7.6, Kapitel 15) bleiben offen. Bisheriger Wortlaut von P1 und P6 erhalten. Siehe «Hinweis zu P1 / K4 und P6 (Nachtrag 04.12.2026, AP7.6)» |
| 05.12.2026 | F-E | **nachgeführt** (AP7.7-0, historischer Zwischenstand vor dem Push): Testprofil in AP7.6b erstellt und mit dem Nachzug der AP7.6-Dateien im Commit `07c274322d2020857f19abf833bf2157c366c05f` (05.12.2026) lokal versioniert, Push auf `origin/main` offen; AP7.6-Protokoll und dieses Protokoll mit Commit `cb36f06` (04.12.2026) versioniert und veröffentlicht; keine neue Entscheidung |
| 05.12.2026 | F-E | **nachgeführt** (AP7.7-0, Veröffentlichung): Testprofil und zugehörige AP7.6-Nachweise mit den Commits `07c274322d2020857f19abf833bf2157c366c05f` und `8091a5497c17d1a2248a6ab0e2f15c717442edf6` vollständig versioniert und am 05.12.2026 auf `origin/main` veröffentlicht; keine neue Entscheidung |
| 11.12.2026 | E14 | **überholt** durch Vorgaben des Auftraggebers vom 05.12.2026, bestätigt am 09. und 11.12.2026: 28 Arbeitstage ab 07.12.2026, höchstens 30 Arbeitstage technische Projektarbeit, 1 Arbeitstag = 8,0 Stunden. Der bisherige Wortlaut von E14 bleibt als historischer Stand erhalten |
| 29.12.2026 | E37 | **neu** (AP13, Auftrag des Auftraggebers «Eigenständige Team-Mapping-Konfiguration mit separatem JSON-Editor»): Datenhoheit der Teams über ihre Mapping-Datei; Mapping-Editor `src/editor/`. E3, E4, E8 und E15 bleiben unverändert |
| 31.12.2026 | E38 | **neu** (AP14, Auftrag des Auftraggebers «AP14 – Statusfenster für die Dozenten-Anwendung: Umsetzung mit Freigabe», Entscheide F-1 bis F-10, O-1, O-2, O-9, O-10, O-12): Statusanzeige als zweites Fenster; E6, E11 und E37 bleiben unverändert |
| 05.12.2026 | E12, AP5 D1, D5 | **Festlegungen zu AP5.2** (Auftrag des Auftraggebers, siehe Abschnitt «Festlegungen zu AP5.2»): ein gemeinsamer Broker ohne Voreinstellung, in SQLite mit Topic-Basis (vorerst höchstens 12 Zeichen, Schema-Version 2); Team-Topics nur abgeleitet; keine MQTT-Befehle der Dozenten-Anwendung; Einzelinstanz; Abfrage im Sekundentakt (E6) bestätigt; Änderungen wirken beim nächsten Start. Soll-Ziel S3 revidiert D1 (Job Object), S6 revidiert D5 (Logdatei). E12 gilt für die Dozenten-Anwendung nur noch ohne voreingestellten Broker; der bisherige Wortlaut von E12 bleibt erhalten. Eine Nummerierung als E-Entscheide ist nicht vorgenommen (offen, Projektverantwortlicher) |

## Technische Festlegungen aus AP3

Diese Punkte sind **keine Entscheidungen des Auftraggebers**, sondern Konkretisierungen, die
innerhalb der Entscheidungen E1–E15 in AP3 festgelegt und in `src/common/` umgesetzt wurden.
Sie gelten für die weiteren Arbeitspakete; Änderungen nur nach Freigabe.

| Nr. | Festlegung | Grundlage | Umsetzung |
|---|---|---|---|
| T1 | Online-Status: `<basis>/team<n>/simulator/status` und `<basis>/team<n>/bridge/status`, Werte `online`/`offline`, QoS 1, retained, `offline` als Last Will | E7, E7.1 | `topics.online_topic`, `mqtt_hilfe` |
| T2 | Reservierte erste Topic-Segmente in Mappings: `hallenbad`, `simulator`, `bridge`; Mapping-Topics relativ, ohne Teamsegment und ohne `/set`/`/status` | E2, E7, E7.1 | `topics.pruefe_relatives_topic` |
| T3 | Client-IDs `<basis>-team<n>-sim`, `<basis>-team<n>-bridge`, `<basis>-dozent` (bis 26 Zeichen, siehe P10). **Präzisiert (24.11.2026, AP7.1 C3):** Die Bridge verwendet `ga-t<n>-br-<8 Hex>` (17 bzw. 18 Zeichen, E22) über `topics.bridge_client_id(team, basis)`; Simulator und Dozenten-Anwendung verwenden weiterhin `topics.client_id` (unverändert) | E1, E22 | `topics.client_id`, `topics.bridge_client_id` |
| T4 | Standardwerte der sechs DPT an der Original-Bridge ausgerichtet (`ON`/`OFF`, `INCREASE`/`DECREASE`, `UP`/`DOWN`, `UP:n`/`DOWN:n`/`STOP`, 0–100, 0–360); Werte ausserhalb des Bereichs werden abgelehnt, nicht begrenzt; Wertübersetzung `{MQTT-Wert: Standardwert}`; Eindeutigkeit der Rückrichtung richtungsabhängig gemäss E16 | E13, E16 | `dpt`, `mapping` |
| ~~T5~~ | ~~Überschneidung mit eingebauten Bridge-Funktionen (GA 0/0/1–0/0/15 und deren Topics) ist ein Validierungsfehler~~ – **aufgehoben** durch E30 (F10) am 24.11.2026; Prüfung in AP7.1 C1 entfernt | Gesamtarchitektur 2.C, P7 | ~~`mapping.pruefe_konfiguration`~~ |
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
- Der Hallenbad-Simulator wird additiv erweitert, nicht neu entwickelt. Für die KNX-MQTT-Bridge gilt
  seit E20 (24.11.2026): Der generische Bridge-Kern wird neu entwickelt; die bestehenden Funktionen
  der Original-Bridge werden übernommen und konfigurierbar gemacht. Die Bridge bleibt eine
  Tkinter-Anwendung. (Bisheriger Wortlaut: «Hallenbad-Simulator und KNX-MQTT-Bridge werden additiv
  erweitert, nicht neu entwickelt.»)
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

> **Nachtrag 05.12.2026 (AP5.2):** Die Dozenten-Anwendung und die von ihr gestarteten Simulatoren haben keinen > voreingestellten Broker mehr. Der Broker wird einmal für alle Teams in der Dozenten-Anwendung gespeichert; ohne > ihn startet kein Simulator. Der öffentliche Testbroker bleibt als Einstellung möglich; die folgenden > Auswirkungen gelten dann unverändert. Der Standardwert `test.mosquitto.org` des direkt aufgerufenen > Simulator-Skripts (Erhalt des Originalverhaltens) wird über die Dozenten-Anwendung nie wirksam, weil sie > `--broker` immer ausdrücklich übergibt.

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

> **Nachtrag 11.12.2026 – überholt:** Es gelten 28 Arbeitstage ab 07.12.2026 und höchstens 30 Arbeitstage technische
> Projektarbeit (1 Arbeitstag = 8,0 Stunden). Der folgende Text ist der historische Stand.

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

### Entscheide E20–E34 aus dem Detailkonzept AP7.0c (neu, 24.11.2026)

Vom Auftraggeber am 23.11.2026 beschlossen und im Detailkonzept
[AP7_0c_detailkonzept.md](../arbeitspakete/AP7_0c_detailkonzept.md) (Fassung 8, fachlich freigegeben)
eingearbeitet; dort sind Begründung, Regeln und Tests vollständig beschrieben. Die folgenden Abschnitte
fassen nur die Entscheidung und ihre Auswirkungen zusammen. **Hinweis:** Das Detailkonzept war zum Zeitpunkt
dieser Ergänzung noch nicht versioniert; es ist mit dem ersten AP7-Commit `88bdde0` (24.11.2026) ins
Repository aufgenommen (F-E).

**Namenskonflikt:** Die Präzisierungen P1–P4 des Detailkonzepts (hier E31–E34) sind nicht identisch mit den
offenen technischen Prüfungen P1–P11 dieses Protokolls.

### E20 – Generischer Bridge-Kern und drei Ebenen (AP7.0c F0, Grundsatzentscheidung)

**Entscheidung:** Der Bridge-Kern wird in `src/bridge/` neu entwickelt, nicht als einfache Kopie der
Original-Bridge. Die bestehenden Funktionen der Original-Bridge werden erhalten und als konfigurierbare
Fähigkeiten in die neue Architektur überführt.

**Grundsatz der drei Ebenen** (Detailkonzept, Kapitel 0):

| Ebene | Inhalt |
|---|---|
| Testkonfiguration | aktuelle ETS-Datei (`config/test/KNX Virtual Schalter.knxproj`) und Test-Mappings mit den Gruppenadressen, Topics und Befehlswörtern der Original-Bridge – ausschliesslich Testmaterial, **kein** künftiger Standard |
| Künftiger Standard | verbindliche Adressen, Topics, Befehlswörter und Zuordnungen der Lernplattform; wird später ausschliesslich vom Auftraggeber festgelegt; nicht Teil von AP7 |
| Generische Bridge | Kern, der jede gültige Mapping-Datei ausführt: konfigurierbare KNX-Gruppenadressen, MQTT-Topics, DPT und Mapping-Richtungen |

**Auswirkungen:** Im Bridge-Kern werden keine festen Schüler-Gruppenadressen und keine festen Schüler-Topics
hinterlegt. Jedes Team erhält seine Zuordnungen über die Mapping-Datei; für dieselbe Funktion dürfen Teams
unterschiedliche Gruppenadressen, Topics und Übersetzungen verwenden. Die Original-Funktionen werden als
Testprofil (Mapping-Datei der Ebene A) bereitgestellt, spätestens in AP7.6. Struktur des Kerns: Detailkonzept,
Kapitel 4. Die Bridge bleibt eine Tkinter-Anwendung.

### E21 – Topics der Bridge (AP7.0c F1)

**Entscheidung:** Bridge-Topics bleiben `<basis>/team<n>/<rel>/set` bzw. `…/status`, ohne
`hallenbad`-Segment. Simulator-Topics bleiben getrennt und unverändert (E7.1).

**Auswirkungen:** `common.topics` bleibt für Bridge-Topics unverändert; `hallenbad`, `simulator` und
`bridge` bleiben als erstes Segment reserviert (strukturell, T2).

### E22 – Client-ID der Bridge (AP7.0c F2, Format F-F)

**Entscheidung:** Jede Bridge erhält eine eindeutige MQTT-Client-ID mit höchstens 23 Zeichen, je Team
eindeutig; ein Hash-Anteil zur Kollisionsvermeidung ist erlaubt. Format nach F-F: `ga-t<n>-br-<8 Hex>`.

**Auswirkungen:** Umgesetzt in AP7.1 C3 als `topics.bridge_client_id(team, basis)`; der Hash-Anteil sind die
ersten 8 Hex-Zeichen von SHA-256 über die Basis. Länge 17 bzw. 18 Zeichen, unabhängig von der Basis. P10 ist
damit für die Bridge entschieden. Die Client-IDs von Simulator und Dozenten-Anwendung bleiben unverändert
(F-C, siehe P10). Detailkonzept, Kapitel 3.4.

### E23 – Schalt-GA und Status-GA auf demselben Topic (AP7.0c F3)

**Entscheidung:** Eine Funktion kann eine separate Schalt-GA und Status-GA verwenden, die auf dasselbe
MQTT-Topic abgebildet werden (F3-Paar); getrennte Übertragungsrichtungen; bestehende Daten werden nicht
stillschweigend inkompatibel gemacht.

**Auswirkungen:** Richtungsabhängige Topic-Regeln R-T1–R-T4 und Hinweis H1 (`mapping.hinweise()`),
umgesetzt in AP7.1 C2; Format 1 und Schema 1 bleiben. Rückwärtskompatibilität nach E33. Detailkonzept,
Kapitel 3.1.

### E24 – Beschattungs-Feedback (AP7.0c F4)

**Entscheidung:** Beschattungs-Feedback wird zunächst direkt weitergeleitet; keine Fahrzeit- oder
Positionsberechnung in der ersten Umsetzung; eine spätere Ergänzung bleibt möglich.

**Auswirkungen:** generische `knx_zu_mqtt`-Zuordnung; spätere Ergänzung über Funktionsbausteine (E34).

### E25 – Minimale Oberfläche der Bridge (AP7.0c F5)

**Entscheidung:** Die erste Oberfläche zeigt Verbindungsstatus, Zuordnungsübersicht und Telegrammmonitor.

**Auswirkungen:** Detailkonzept, Kapitel 8.5; weitere Bedienfunktionen später.

**Umsetzung (Nachtrag 29.11.2026, AP7.5f3):** In AP7.5 umgesetzt als eigene Tkinter-Oberfläche
`src/bridge/gui/` (Start: `python -m bridge.gui --team <N>`). Die drei Bestandteile der Entscheidung sind
vorhanden: Verbindungsstatus KNX und MQTT (`status.py`, AP7.5b), Zuordnungsübersicht (`zuordnungen.py`,
AP7.5c) und KNX-Telegrammmonitor mit Diagnoseansicht (`monitor.py`, `diagnoseansicht.py`, AP7.5e).
Zusätzlich als Bedienfunktion: kontrollierte Übernahme einer Mapping-Datei über den Vermittler
(`uebernahme.py`, AP7.5d). Gegenüber dem Detailkonzept, Kapitel 8.5, **nicht** umgesetzt: eigene KNX-Adresse,
Client-ID und eingestellte Sendewerk-Werte im Statusbereich (Zähler des Sendewerks nur in der Diagnoseansicht), «letzter Wert» in der Zuordnungsübersicht,
dekodierte Werte und Filter im Monitor; ein MQTT-Payload-Monitor ist nicht vorhanden. Im Monitor geprüft mit
echtem KNX ist nur der Empfang (AP7.5e5, siehe Hinweis zu P1/K4). Belege: Gesamtarchitektur, Kapitel 1.4;
Protokoll `docs/arbeitspakete/AP7_5_bridge_gui.md`.

### E26 – Startabfrage (AP7.0c F6)

**Entscheidung:** KNX-Leseabfragen beim Start sind standardmässig deaktiviert; Status-GA müssen nicht lesbar
sein; eine spätere konfigurierbare Startabfrage ist möglich.

**Auswirkungen:** Feld `startabfrage` in `bridge.json`, Standard `false` (umgesetzt in AP7.1 C4). Das
Verhalten bei `startabfrage: true` ist **offen** (V-4, siehe «Detailentscheide zu AP7»; am 25.11.2026 auf
AP7.3/7.4 verschoben).

### E27 – ETS-Testprojekt und DPT 5.003 (AP7.0c F7)

**Entscheidung:** Keine Änderung am ETS-Testprojekt; die fehlende Testmöglichkeit für DPT 5.003 bleibt
dokumentiert; eine Test-GA kann später separat freigegeben werden.

**Auswirkungen:** DPT 5.003 im echten Verkehr nicht prüfbar; Unit-Tests vollständig. Detailkonzept,
Kapitel 9.3.

### E28 – Begrenzung der Telegrammrate (AP7.0c F8)

**Entscheidung:** Konfigurierbare Begrenzung der Telegrammrate mit Schutz gegen Telegrammfluten, ohne die
normale Kommunikation zu beeinträchtigen.

**Auswirkungen:** Startwerte nach F-G (20 Telegramme/s, 100 ausstehende Befehle) und Wertebereiche nach O-3;
Felder `telegrammrate`, `warteschlange_max` und `gueltigkeit_s` in `bridge.json` (umgesetzt in AP7.1 C4);
Sendewerk in AP7.4. Detailkonzept, Kapitel 7.3–7.5.

### E29 – Dimmschritte (AP7.0c F9)

**Entscheidung:** Dimmschritte 1–7 gemäss `common.dpt`.

**Auswirkungen:** keine Änderung an `common.dpt`.

### E30 – Keine reservierten Gruppenadressen und Topics der Testanlage (AP7.0c F10)

**Entscheidung:** Es gibt keine pauschal reservierten Gruppenadressen oder Topics aus der Testanlage.
Konflikte werden ausschliesslich aus der geladenen Konfiguration abgeleitet, abhängig von Richtung und
Funktion. E16 bleibt verbindlich.

**Auswirkungen:** T5 und P7 sind aufgehoben; `EINGEBAUTE_GA`, `EINGEBAUTE_TOPICS` und der Parameter
`eingebaute_pruefen` wurden in AP7.1 C1 entfernt (O-6). Adressen und Topics der Testanlage sind gewöhnliche,
frei verwendbare Werte. Detailkonzept, Kapitel 3.1 und 3.3.

### E31 – Trennung `/set` und `/status`, Rückkopplungsschutz (AP7.0c Präzisierung P1)

**Entscheidung:** Die Trennung `/set` – `/status` bleibt konsequent erhalten; ein von KNX empfangener Status
wird nie erneut als Schaltbefehl an KNX gesendet, auch nicht bei F3-Paaren.

**Auswirkungen:** strukturelle Schutzmechanismen S1–S6 und Tests T-P1-1 bis T-P1-7; Detailkonzept,
Kapitel 6.3.

### E32 – Warteschlange, Gültigkeitsdauer und Fahr-/STOP-Befehle (AP7.0c Präzisierung P2)

**Entscheidung:** Warteschlange mit konfigurierbarer Grösse und konfigurierbarer Gültigkeitsdauer;
abgelaufene Befehle verwerfen, bei voller Warteschlange neue Befehle ablehnen, jeweils protokolliert;
Reihenfolge erhalten; keine automatischen Wiederholungen; verspätete Fahrbefehle nicht unkontrolliert
ausführen. Ein STOP, der zu einem verworfenen oder abgelaufenen Fahrbefehl gehört, wird nicht isoliert
ausgeführt; keine allgemeine STOP-Priorisierung. Die Wechselwirkung von Rate, Warteschlange und Gültigkeit
ist über Diagnose und Zähler nachvollziehbar und testbar.

**Auswirkungen:** Mechanismus «offene Verwerfung» (V-1), Gültigkeitsdauer 2,0 s (O-2), Wertebereiche (O-3),
keine STOP-Priorisierung (O-4); technische Grenzen G-1 und G-2. Detailkonzept, Kapitel 7.3–7.5.

### E33 – AP6-Rückwärtskompatibilität (AP7.0c Präzisierung P3)

**Entscheidung:** Die Rückwärtskompatibilität zu AP6 wird mit konkreten Regressionstests und
Abnahmekriterien nachgewiesen (sieben Punkte A1–A7).

**Auswirkungen:** Nachweise in AP7.1 (C1, C2), dokumentiert in `AP7_1_grundlagen.md`. Detailkonzept,
Kapitel 3.5 und 3.6.

### E34 – Schnittstelle für Funktionsbausteine (AP7.0c Präzisierung P4)

**Entscheidung:** Die Schnittstelle für Funktionsbausteine wird konkret dokumentiert; Bausteine selbst werden
in AP7 nur umgesetzt, falls sie benötigt werden.

**Auswirkungen:** In AP7 Datentypen, Protokoll, leeres Verzeichnis und Aufrufpunkte; Aktivierung über die
Mapping-Datei erst, wenn ein konkreter Baustein benötigt wird (O-5). Detailkonzept, Kapitel 4.3.

### E35 – KNX-Senden mit Rückmeldung über `cemi_handler.send_telegram` (AP7.4c, Option B)

**Entscheidung:** Das Sendewerk sendet jeden Befehl über `await xknx.cemi_handler.send_telegram(telegram)`.
Die Schnittstelle wird ausschliesslich in `bridge.knx_kanal.sende_telegramm` verwendet.

**Begründung (Befund xknx 3.20.0):**
- `group_value_write` legt das Telegramm nur in die Warteschlange `xknx.telegrams` und kehrt sofort zurück.
  Der interne Sendetask fängt `CommunicationError`, `ConfirmationError` und andere Fehler ab und protokolliert
  sie nur. Jeder Befehl gälte als ausgeführt; der Zähler `sendefehler` bliebe immer 0.
- Bei langsamen Bestätigungen (bis 3 s je Telegramm) sammeln sich Telegramme in den internen Warteschlangen von
  xknx, auch mit `rate_limit=0`. Dort könnten Befehle älter als die Gültigkeitsdauer werden.
- `send_telegram` kehrt erst nach der Bestätigung L_DATA_CON zurück und löst sonst `CommunicationError`
  (z. B. nicht verbunden) oder `ConfirmationError` (keine Bestätigung innert 3 s) aus. FIFO, Gültigkeitsprüfung,
  Abhängigkeitsregel und Mindestabstand bleiben vollständig beim Sendewerk (AP7.4b); es gibt keine zweite
  fachliche Warteschlange und nie mehr als einen Sendevorgang gleichzeitig.

**Einschränkungen:**
- `cemi_handler` ist ein Implementierungsdetail von xknx und **keine öffentlich dokumentierte API**
  (in `xknx.__all__` steht nur `XKNX`).
- Versionsbindung: unterstützt ist ausschliesslich xknx **3.20.0**. Der KNX-Kanal prüft die Version beim Start;
  bei einer anderen Version startet die KNX-Kommunikation nicht (`KnxVersionFehler` mit Erklärung). Keine
  automatische Installation oder Aktualisierung.
- Vor jedem xknx-Upgrade sind die Vertragstests in `tests/bridge/test_knx_kanal.py` (Klasse
  `TestVertragOptionB`) und die Versionsprüfung erneut zu prüfen.
- Tunneling: L_DATA_CON bestätigt die Übertragung auf den Bus. Routing: xknx erzeugt die Bestätigung selbst;
  Erfolg bedeutet dann nur, dass xknx das Telegramm ins Netzwerk gesendet hat.
- xknx 3.20.0 wertet das Bestätigungsbit einer L_DATA_CON nicht aus; auch eine negative Bestätigung des Gateways
  gilt als Erfolg.
- Über `send_telegram` gesendete Telegramme erscheinen nicht in den Empfangsrückrufen von xknx; der KNX-Kanal
  erfasst sie selbst als «ausgehend» (Sendeversuch und Ergebnis mit gleicher Nummer).
- Bei UDP-Tunneling wiederholt xknx eine unbestätigte Tunnelling-Anfrage protokollgemäss einmal mit gleicher
  Sequenznummer (KNXnet/IP); das ist keine Wiederholung eines Befehls durch die Bridge.

**Nachweis (26.11.2026, offline):** Vertragstests mit dem installierten xknx 3.20.0 und einer gefälschten
KNX/IP-Schnittstelle: (1) Rückkehr erst nach L_DATA_CON, im Sendewerk `ausgefuehrt` erst danach;
(2) `CommunicationError` bei getrennter Verbindung, auch mit der echten, nicht gestarteten Schnittstelle, im
Sendewerk `sendefehler`; (3) `ConfirmationError` nach dem xknx-Timeout von 3 s, im Sendewerk `sendefehler`.
Kanal-Tests 39/39 (zweimal), Bridge 257/257 (zweimal), Grundlagen 256/256, Dozenten 175/175, Simulator offline
36/36; die zwei öffentlichen Broker-Tests nicht ausgeführt. Ein Nachweis am echten Bus (KNX Virtual) folgt in
AP7.6.

**Nachtrag AP7.4 (28.11.2026, AP7.4f-3):** Der Nachweis vom 26.11.2026 oben bleibt unverändert; er war zu
seinem Zeitpunkt korrekt. Seither ist der Testbestand gewachsen. Die Entscheidung E35 selbst ist unverändert.

| Stand | KNX-Kanal | MQTT-Kanal | Kanäle gesamt | Bridge |
|---|---:|---:|---:|---:|
| E35-Nachweis vom 26.11.2026 | 25 | 14 | 39 | 257 |
| AP7.4c-Abnahme vom 27.11.2026 (zusätzlich 5 Tests für `KnxKanal.beenden()`, Korrektur aus dem eigenen Thread) | 30 | 14 | 44 | 262 |
| AP7.4f-1 vom 28.11.2026 (zusätzlich 6 Tests für das Aufräumen ausstehender asyncio-Aufgaben beim Ende des KNX-Threads; Bridge zusätzlich mit den AP7.4e-Modulen `diagnose`, `vermittler`, `lebenszyklus`, `__main__`) | 36 | 14 | 50 | 449 |

Alle Werte sind bestandene Tests von gesamt (z. B. 449/449). Die Spalte «Bridge» ist die ganze Suite
`tests/bridge`, nicht die Summe der Kanal-Tests.

- **E35-spezifische Prüfungen:** Vertragstests Option B (`TestVertragOptionB`) **6/6** und Versionsprüfung
  (`TestVersion`) **3/3**, zusammen **9**. Die neun E35-spezifischen Tests sind im Commit `f8d62d0` (AP7.4c) und
  im Stand AP7.4f-1 statisch nachgewiesen. Für den historischen Stand vom 26.11.2026 liegt kein separater
  versionierter Testbestand vor. Der damalige Nachweis weist 39 bestandene Kanal-Tests aus. Nur diese neun
  Tests prüfen den Vertrag von `cemi_handler.send_telegram` und die Versionsbindung an xknx 3.20.0; sie sind vor
  jedem xknx-Upgrade erneut zu prüfen.
- **Keine zusätzlichen E35-Vertragstests:** Die 5 Tests für `beenden()` (`TestBeenden`, AP7.4c) und die 6 Tests
  für das Aufräumen beim Thread-Ende (`TestAufgabenBeimEnde`, AP7.4f-1) gehören zum KNX-Kanal, prüfen aber nicht
  den Sendevertrag nach E35.
- **Einschränkungen:** Alle AP7.4-Tests waren Offline-Tests mit lokalen Fakes und dem installierten xknx 3.20.0.
  Es gibt weiterhin **keinen bestandenen realen MQTT- oder KNX-Integrationstest**. Die öffentlichen Broker-Tests
  wurden nicht ausgeführt; KNX Virtual und ETS wurden für diese Testläufe nicht verwendet. Der Nachweis am echten
  Bus (KNX Virtual) steht weiterhin aus (AP7.4f-5 bzw. AP7.6). Quelle der Zahlen:
  [AP7_4_kanaele_lebenszyklus.md](../arbeitspakete/AP7_4_kanaele_lebenszyklus.md), Kapitel 6.

**Auswirkungen:** `src/bridge/knx_kanal.py`; Detailkonzept AP7.0c, Kap. 5 und 7.3 (dort `group_value_write`)
gelten für den Sendeaufruf durch diese Entscheidung ersetzt.

### E36 – Konfigurierbarer MQTT-Broker über IPv4 oder DNS, «broker» Pflicht in bridge.json (AP7.4f-5)

**Entscheidung (29.11.2026, Projektverantwortlicher):** Die Bridge hat keinen voreingestellten Broker mehr.
`broker` ist in `bridge.json` ein Pflichtfeld; fehlt es, ist die Datei ungültig (Exit-Code 2). Jeder erreichbare
MQTT-Broker kann angesprochen werden: eine IPv4-Adresse und ein DNS-Name werden über dasselbe Feld angegeben, der
Port über `port` (Standard 1883). Der Name wird bei jedem Verbindungsversuch neu aufgelöst; die Bridge selbst
braucht keine Internetverbindung (nur der gewählte Broker muss erreichbar sein).

**Begründung:** Keine stille Verbindung zu einem fest eingebauten öffentlichen Broker, wenn die Angabe fehlt.

**Abgrenzung:**
- E12 bleibt unverändert: Für Unterricht und reale Tests wird der öffentliche Testbroker verwendet, jetzt aber
  ausdrücklich über die Konfiguration. Simulator und Dozenten-Anwendung sind nicht betroffen.
- Zugangsdaten (Benutzer/Passwort) und TLS sind weiterhin nicht umgesetzt (E12); ein Lösungsvorschlag steht im
  Protokoll AP7.4f-5.
- Topics, Teampräfix, QoS, Retain und Last Will bleiben unverändert (E2, E7, E21, E22).
- Ein bestimmter Broker-Host (z. B. ein privater Raspberry Pi) ist **nicht Teil des Projektumfangs**; er ist nur ein
  möglicher Anwendungsfall dieses Konfigurationswegs.

**Umsetzung:** `common/konfiguration.py` (`BridgeKonfiguration.broker` ohne Standardwert, Prüfung «Feld «broker»
fehlt»). Reale Prüfung mit dem öffentlichen Mosquitto-Testbroker sowie mit einer isolierten lokalen
Mosquitto-Testinstanz: [AP7_4f5_mqtt_integration.md](../arbeitspakete/AP7_4f5_mqtt_integration.md).

### E37 – Datenhoheit der Teams über ihre Mapping-Datei, Mapping-Editor (AP13)

**Entscheidung (29.12.2026, Auftraggeber):** Die Teams sollen ihre Mapping-Konfiguration vollständig selbständig
bearbeiten und verwenden können, ohne Freigabe durch die Lehrperson. Für den Betrieb eines Teams ist dessen eigene
JSON-Datei massgebend. Sie wird mit einem separaten Werkzeug bearbeitet (Mapping-Editor), nicht von Hand. Die Bridge
verwendet die vom Team übernommene Datei; sie bleibt nach einem Neustart erhalten. Teams sind voneinander getrennt;
die Vorlage bleibt unverändert. Ein Export oder Import der Lehrperson darf die Konfiguration eines Teams nicht
unbemerkt überschreiben. Die Lehrperson kann Teamdateien empfangen, ansehen und importieren; das ist keine
Voraussetzung.

**Begründung:** Die Teams sollen im Unterricht ohne Wartezeit auf die Lehrperson arbeiten können; bis AP13 konnte nur
die Lehrperson Mappings bearbeiten (Bestandsaufnahme vom 29.12.2026).

**Abgrenzung:**
- E3 und E4 bleiben: Die Datenbank schreibt nur die Dozenten-Anwendung; ausgetauscht wird nur über JSON-Dateien,
  keine Verteilung über MQTT. Die Teamkopie in der Datenbank wird nicht automatisch mit der Datei des Teams abgeglichen.
- E15 bleibt: Die aktive Konfiguration schreibt nur die Bridge, nach erneuter vollständiger Prüfung.
- Format 1 bleibt unverändert; die Bridge und die Dozenten-Anwendung sind nicht geändert.

**Umsetzung:** `src/editor/` (Arbeitsdatei `team_mapping.json` im Teamordner der Bridge, Prüfung wie die Übernahme der
Bridge, atomares Speichern mit Sicherung und Konflikterkennung), `scripts/exe_editor.py`; Konzept
[AP13_konzept_team_editor.md](../arbeitspakete/AP13_konzept_team_editor.md), Protokoll
[AP13_team_mapping_editor.md](../arbeitspakete/AP13_team_mapping_editor.md), Bedienung
[team_editor.md](../bedienung/team_editor.md).

### E38 – Statusanzeige als zweites Fenster der Dozenten-Anwendung (AP14)

**Entscheidung (31.12.2026, Auftraggeber):** Die Statusanzeige für Simulatoren und Bridges ist ein zweites,
eigenständiges Fenster innerhalb der Dozenten-Anwendung (Variante A). Sie verwendet die bestehende MQTT-Verbindung
des Monitors; es gibt keine zweite MQTT-Verbindung und keine neue Client-ID. Sie ist rein lesend: Das Fenster erhält
eine eigene Lese-API mit genau einer Methode, zeigt keine Steuerbefehle an und veröffentlicht nichts. Schliesst die
Lehrperson das Hauptfenster, wird das Statusfenster mit beendet. Einheiten nur soweit belegt (F-1), Balken für
Strom, Wärme und PV aus abgeleiteten Bereichen (F-2), «veraltet» nach 15 s (F-3), abgeleitete Prüfungen für CO₂
und pH als «Einstufung durch die Anzeige» (F-4), helles Design (F-6), angezeigt werden aktive Teams und Teams mit
Daten (F-7, O-1).

**Begründung:** Eine eigene App bräuchte eine eigene Client-ID und eine eigene Datenquelle für Mappings und Teams;
mit der bestehenden ID würde sie den Monitor vom Broker trennen (Analyse AP14, Gesamtarchitektur Kapitel 3.3).

**Abgrenzung:** AP14 ist ein Kann-Ziel nach v1.0.0. Gesamtschlussabnahme, Umfang der Transferarbeit und v1.0.0
bleiben unverändert (F-9). Simulator, Bridge, Editor und `src/common/` sind nicht geändert. Der KNX-Verbindungszustand
der Bridge wird nicht über MQTT gemeldet und deshalb nicht angezeigt.

**Umsetzung:** Konzept [AP14_konzept_statusanzeige.md](../arbeitspakete/AP14_konzept_statusanzeige.md), Protokoll
[AP14_statusanzeige.md](../arbeitspakete/AP14_statusanzeige.md). Nachtrag 31.12.2026: Puls der Störungskachel entfernt (O-16);
AP14 mit Einschränkungen abgenommen (Protokoll Kapitel 11).

### Festlegungen zu AP5.2 (05.12.2026)

Vom Auftraggeber im Auftrag «AP5.2 – Vollständige Implementierung der Dozenten-Verwaltung» verbindlich freigegeben; umgesetzt und geprüft in AP5.2 ([AP5_2_dozenten_verwaltung.md](../arbeitspakete/AP5_2_dozenten_verwaltung.md)).

| Nr. | Festlegung | Umsetzung |
|---|---|---|
| 1 | Ein gemeinsamer Broker für alle Teams; kein voreingestellter öffentlicher Broker; ohne konfigurierten Broker kein Simulatorstart | `common/broker.py`, `dozent/teams.py`, `SimulatorKonfig.broker` ohne Standardwert |
| 2 | Host (IPv4 oder DNS-Name) und Port in SQLite; Topic-Basis konfigurierbar, gemeinsam gespeichert, vorerst höchstens 12 Zeichen (bis S5) | Schema-Version 2, Migration mit Sicherungskopie |
| 3 | Team-Topics ausschliesslich aus Topic-Basis und Teamnummer abgeleitet | `common.topics`; die Oberfläche übergibt nur die Teamnummer |
| 4 | Teamverwaltung in der bestehenden SQLite-Datenbank (Teams 1–10, Name, aktiv, Startwerte) | `common/datenbank.py`, `dozent/teams.py` |
| 5 | Die Dozenten-Anwendung startet und stoppt Simulatoren, sendet aber keine MQTT-Befehle | `dozent/api.py` ohne MQTT-Funktionen |
| 6 | Einzelinstanz der Dozenten-Anwendung | `common/einzelinstanz.py`, `dozent/app.py` |
| 7 | Abfrage der Oberfläche im Sekundentakt (E6 bestätigt) | `web/simulatoren.js` |
| 8 | Konfigurationsänderungen wirken beim nächsten Start; kein automatischer Neustart | Hinweis und «Neu starten» in der Oberfläche |
| 9 | Soll-Ziel S3: Windows Job Object mit Kill-on-Close; **revidiert AP5-Entscheid D1** (dort «kein Job Object») | `dozent/windows_job.py` |
| 10 | Soll-Ziel S6: Logdatei der Dozenten-Anwendung; **revidiert AP5-Entscheid D5** (dort «keine Log-Datei») | `dozent/app.py` |

### Festlegungen zu AP7.7 (06.12.2026)

Vom Auftraggeber im Auftrag «AP7.7 – Umsetzung starten» auf Grundlage der Entscheidungsrunde AP7.7-0 verbindlich vorgegeben; umgesetzt und geprüft in AP7.7 ([AP7_7_mehrteambetrieb.md](../arbeitspakete/AP7_7_mehrteambetrieb.md)). F2 (DPT 3.007 `STOP`), F3 (DPT 1.007) und D5 (`bewertung/`) sind damit **nicht** entschieden.

| Nr. | Festlegung | Umsetzung |
|---|---|---|
| 1 | F1: Teamtrennung mit Mapping V3 (Büro bei beiden Teams verschieden benannt, Flur nur Team 2); erster Testumfang nur DPT 1.001 | `config/test/mehrteam_v3_team1.json`, `…_team2.json` (Testmaterial) |
| 2 | Zielarchitektur bleibt E1 (KNX Virtual auf jedem Team-PC); ein gemeinsamer KNX Virtual ist nur ein vorübergehender Testbehelf | Testplan AP7.7; Bus-Grenze bei gemeinsamen GA dokumentiert |
| 3 | F4: Testbroker A ist ein lokaler Mosquitto auf `127.0.0.1:1883`; die temporäre Testkonfiguration wird nicht versioniert | Testwerkzeug im Arbeitsordner |
| 4 | Abbruchpunkt zweiter KNX-Tunnel: 60 s, höchstens ein weiterer Versuch nach 30 s, danach Plan B P-B1 (nacheinander bzw. Bridge 2 ohne KNX) | Testplan AP7.7, Schritt G1 |
| 5 | S1 (Variante B): `python -m bridge --einrichten --team --broker --knx`; fehlende oder ungültige Pflichtangaben Exit 2 ohne Datei; atomares Schreiben; kein Überschreiben ohne `--ersetzen` | `bridge/__main__.py`, `common/konfiguration.py` |
| 6 | S2 (Variante A): Einzelinstanz je Teamordner mit `msvcrt.locking`; zweiter Start Exit 2 vor jeder MQTT- oder KNX-Verbindung; andere Teamordner parallel; Freigabe nach hartem Prozessende; die Oberfläche verwendet dieselbe Sperre | `bridge/__main__.py`, `bridge/gui/__main__.py`, `common/einzelinstanz.py` (AP5.2, unverändert) |

### Festlegungen zu AP5.3 (06.12.2026)

Vom Auftraggeber im Auftrag «AP5.3 – MQTT-Monitor und S5 umsetzen» und in der Rückfrage vom 06.12.2026 verbindlich
vorgegeben; umgesetzt und geprüft in AP5.3 ([AP5_3_mqtt_monitor.md](../arbeitspakete/AP5_3_mqtt_monitor.md)).
S5 (Soll-Ziel) umfasst nach den Projektunterlagen die Client-ID-Regel für Simulator und Dozenten-Anwendung
(F-C, Nachfolge der vorläufigen 12-Zeichen-Grenze aus AP5.2, Festlegung 2).

| Nr. | Festlegung | Umsetzung |
|---|---|---|
| 1 | S5: Client-IDs analog zur Bridge (F-F): Simulator `ga-t<n>-sim-<8 Hex>` (18/19 Zeichen), Dozenten-Anwendung `ga-dz-<8 Hex>` (14 Zeichen); `<8 Hex>` = erste 8 Hex-Zeichen von SHA-256 über die Basis | `common/topics.py` (`simulator_client_id`, `dozent_client_id`, `basis_hash`); `simulator/hallenbad.py` |
| 2 | Topic-Basis höchstens 32 Zeichen in `common.broker` und im CHECK der Datenbank; dafür Schema-Version 3 mit Migration und Sicherungskopie wie in AP5.2 | `common/broker.py` (`MAX_BASIS`), `common/datenbank.py` (Migration 1 → 3 und 2 → 3) |
| 3 | MQTT-Monitor verbindet sich automatisch beim Start, sobald ein gültiger Broker gespeichert ist; nach dem Speichern eines anderen Brokers oder einer anderen Basis sofort trennen, Puffer leeren und neu verbinden; zusätzlich «Pause», die nur die Anzeige anhält | `dozent/monitor.py`, `dozent/api.py`, `dozent/app.py`, `web/monitor.js` |
| 4 | OA-3 nicht in AP5.3: Der Monitor bleibt rein beobachtend (keine `online_meldung` an die Prozessverwaltung); OA-3 bleibt offen | `dozent/monitor.py` ohne Kopplung an `dozent/prozesse.py` |
| 5 | Monitor-Vorgaben aus dem Auftrag: Paho mit `loop_start()`, Ringpuffer `deque` mit höchstens 2000 Nachrichten, Abfrage im Sekundentakt (E6), höchstens 500 Nachrichten pro API-Aufruf, keine Sendefunktion, kein Zugriff auf die Oberfläche aus dem Paho-Thread, Nachrichten nicht auf Datenträger | `dozent/monitor.py`, `web/monitor.js` |
| 6 | Bestehende Tests, die die frühere Anforderung (12 Zeichen, Schema-Version 2, alte Simulator-ID, Liste der öffentlichen API-Methoden) festschreiben, werden gezielt an die geänderte Anforderung angepasst und einzeln dokumentiert | Protokoll AP5.3, Kapitel 5.3 |

### Detailentscheide zu AP7 (nur Verweise)

Die folgenden Detailentscheide und freigegebenen Vorschläge werden gemäss V-3 nicht einzeln nummeriert;
massgebend ist das Detailkonzept AP7.0c, Fassung 8.

| Nr. | Gegenstand (Kurzform) | Status | Detailkonzept |
|---|---|---|---|
| F-A | Aufnahme von F0–F10 ins Entscheidungsprotokoll, Nummerierung mit C5 | entschieden (umgesetzt als E20–E30) | Kap. 2.2 |
| F-B | unterschiedliche Übersetzungen in einem F3-Paar ergeben einen Hinweis (H1), keinen Fehler | entschieden | Kap. 2.2, 3.1 |
| F-C | 23-Zeichen-Regel für Simulator- und Dozenten-Client-IDs separat behandeln, nicht Teil von AP7 | entschieden; mit S5 in AP5.3 umgesetzt («Festlegungen zu AP5.3», Nr. 1 und 2) | Kap. 2.2, 3.4 |
| F-D | schnelle Prozent-/Winkelfolgen werden nicht zusammengefasst; Erweiterung später möglich | entschieden | Kap. 2.2, 7.3 |
| F-E | ETS-Testdatei mit dem ersten AP7-Commit, Testprofil spätestens in AP7.6, beides als Testmaterial gekennzeichnet | entschieden; ETS-Testdatei mit dem ersten AP7-Commit `88bdde0` (24.11.2026) versioniert; Testprofil offen (spätestens AP7.6). **Nachtrag 05.12.2026:** Testprofil in AP7.6b als Testmaterial erstellt (`config/test/testprofil_original_bridge.json`) und mit dem Commit `07c274322d2020857f19abf833bf2157c366c05f` (Nachzug) versioniert, AP7.7-0-Nachführungen mit dem Commit `8091a5497c17d1a2248a6ab0e2f15c717442edf6`; beide am 05.12.2026 auf `origin/main` veröffentlicht; Testprofil und zugehörige Nachweise damit vollständig versioniert (AP7.6-Protokoll, Kapitel 10) | Kap. 2.2, 12 |
| F-F | Client-ID-Format `ga-t<n>-br-<8 Hex>` | entschieden (umgesetzt in AP7.1 C3) | Kap. 2.2, 3.4 |
| F-G | 20 Telegramme/s und 100 ausstehende Befehle als konfigurierbare Startwerte | entschieden (umgesetzt in AP7.1 C4) | Kap. 2.2, 7.3 |
| O-1 | Hinweise H1 nicht in der Dozenten-Oberfläche | entschieden | Kap. 2.4, 3.1 |
| O-2 | Standard-Gültigkeitsdauer 2,0 s, konfigurierbar | entschieden (umgesetzt in AP7.1 C4) | Kap. 2.4, 7.3 |
| O-3 | Wertebereiche: Telegrammrate 1–50/s, Warteschlange 1–1000, Gültigkeit 0,5–30 s | entschieden (umgesetzt in AP7.1 C4) | Kap. 2.4, 7.3 |
| O-4 | keine generelle STOP-Priorisierung | entschieden | Kap. 2.4, 7.4 |
| O-5 | Aktivierung von Funktionsbausteinen erst bei konkretem Bedarf; keine vorzeitige Formatänderung | entschieden | Kap. 2.4, 4.3 |
| O-6 | Parameter `eingebaute_pruefen` vollständig entfernen | entschieden (umgesetzt in AP7.1 C1) | Kap. 2.4, 3.3 |
| O-7 | neue Architekturentscheide ab E20; F0–F10 und P1–P4 mit C5 dokumentiert | entschieden (umgesetzt mit diesem Nachtrag) | Kap. 2.4 |
| O-8 | `config/test/LIESMICH.md` kennzeichnet das Testmaterial; Erstellung in AP7.1 | entschieden; umgesetzt in AP7.1 C6: Testmaterial dokumentiert und geprüft, mit dem ersten AP7-Commit `88bdde0` (24.11.2026) ins Repository aufgenommen (F-E) | Kap. 2.4, 3.3 |
| V-1 | Mechanismus «offene Verwerfung» für Fahr-/STOP-Befehle | freigegeben | Kap. 7.4.3 |
| V-2 | Feldnamen `startabfrage`, `telegrammrate`, `warteschlange_max`, `gueltigkeit_s` | freigegeben (umgesetzt in AP7.1 C4) | Kap. 7.1, 11.3 |
| V-3 | Detailentscheide F-A–F-G und O-1–O-8 nur mit Verweis aufführen | freigegeben (umgesetzt mit dieser Tabelle) | Kap. 11.3 |
| V-4 | Verhalten bei `startabfrage: true` (bis zur Freigabe: Hinweis, Wert ignoriert) | **offen** – nicht freigegeben, nicht umgesetzt; am 25.11.2026 auf AP7.3/7.4 verschoben; kein Blocker für AP7.1 | Kap. 9.2, 11.3 |

## Offene technische Prüfungen

Technische Prüfungen mit ihrem aktuellen Stand. Sie sind **keine Entscheidungen**; offene Teile
werden in den genannten Arbeitspaketen geprüft. Die Nummern gelten auch in der Gesamtarchitektur.

| Nr. | Prüfung | Stand | Offen in |
|---|---|---|---|
| P1 | Installation und Grundfunktion von `paho-mqtt` und `xknx==3.20.0` unter Python 3.14.4 | **nachgewiesen** in AP1.4 (paho-mqtt 2.2.0, xknx 3.20.0); **offen:** Verbindung zu KNX Virtual (K4) – **Nachtrag 29.11.2026:** K4 **teilweise nachgewiesen** in der manuellen Abnahme AP7.5e5 (Python 3.14.10, xknx 3.20.0): Verbindung hergestellt, eingehende Telegramme im Monitor angezeigt, Unterbruch und Wiederverbindung beobachtet; **weiterhin offen:** Senden an KNX über reale Zuordnungen, GA-Bezeichnungen mit realen Zuordnungen, übrige DPT (P6) – **Nachtrag 04.12.2026 (AP7.6):** Senden an KNX über reale Zuordnungen **nachgewiesen** (alle 9 sendenden Zuordnungen des Testprofils, je mit L_DATA_CON); GA-Bezeichnungen nur für ausgehende Monitoreinträge real belegt, Anzeige eingehender Telegramme in der GUI nur offline; übrige DPT siehe P6. Einzelheiten im Hinweis vom 04.12.2026 | Rest: GUI-Bezeichnungen eingehender Telegramme (nur offline); P6 |
| P2 | EXE-Paketierung (PyInstaller, onedir): Dozenten-Anwendung mit pywebview/pythonnet/WebView2; Bridge mit Tkinter und xknx | **grundsätzlich nachgewiesen** in AP1.4 (Testprogramme); **offen:** eigentliche Anwendungen, andere PCs | AP10 |
| P3 | Start der Simulator-Prozesse aus der EXE heraus (in einer EXE ist `sys.executable` die EXE selbst) | **nachgewiesen** in AP1.4 mit Testprogramm | AP10 |
| P4 | Kontrolliertes Beenden des Simulators über stdin unter Windows inkl. sauberem MQTT-Disconnect; erzwungenes Beenden als Rückfall | **nachgewiesen** durch AP4: `stop` und Ende von stdin → `offline`, Trennen, Exit-Code 0; Absturz der Eltern-Anwendung → Simulator beendet sich selbst; harter Abbruch → Last Will `offline` (echter Broker) | – |
| P5 | ~~Ob die «letzte gültige Konfiguration» der Bridge nur während der Laufzeit gilt oder auch einen Neustart überdauern soll~~ | **entschieden durch E15** (neustartfest) | – |
| P6 | Umwandlung der sechs DPT bei allgemeinen Zuordnungen über xknx (insbesondere `3.007` und `5.003`) | **teilweise:** lokale Umwandlung und Rundung in AP3 nachgewiesen (T4); **offen:** Telegramme an KNX – **Nachtrag 04.12.2026 (AP7.6), nach DPT getrennt:** 1.001 (Senden real nur EIN) und 1.008 real nachgewiesen; 1.007 und 3.007 real teilweise (nur die geprüften Werte); 5.001 real nur als Rückmeldung über 0/0/7; 5.003 nicht prüfbar (E27). Weiterhin **teilweise**; Einzelheiten im Hinweis vom 04.12.2026 | 1.007/3.007-Codierung (AP7.6, Kap. 15); 5.003 nicht prüfbar |
| ~~P7~~ | ~~Erkennung von Überschneidungen zwischen allgemeinen Zuordnungen und den eingebauten Bridge-Funktionen~~ | ~~**umgesetzt** als Validierung in AP3 (T5); **offen:** Verhalten in der laufenden Bridge~~ – **aufgehoben** durch E30 (F10) am 24.11.2026: Es gibt keine eingebauten Bridge-Funktionen mehr; die Prüfung wurde in AP7.1 C1 entfernt | – |
| P8 | Speicher- und CPU-Bedarf von 10 gleichzeitigen Simulator-Prozessen | **nachgewiesen** durch AP4 (Einzelmessung, 10 Prozesse, Intervall 5 s, MQTT nachgebildet): je Interpreter 31,1–31,6 MB, zusammen 314 MB, zusätzlich je 4,1 MB für das venv-Startprogramm; CPU 0,39 s in 20 s (≈ 2 % eines Kerns); Stopp aller 10 mit Exit-Code 0. Bestätigung mit echtem Broker im Gesamttest | AP9 (Bestätigung) |
| P9 | Atomares Speichern der aktiven Mapping-Konfiguration unter Windows (E15): bisherige gültige Datei bleibt bei Abbruch während des Speicherns intakt; Laden nach Neustart | **nachgewiesen** in AP3 (inkl. echtem Prozessabbruch) | – |
| P10 | **Neu:** Client-IDs bis 26 Zeichen (T3); MQTT 3.1.1 garantiert nur 23 Zeichen. Standardkonforme, eindeutige Client-ID bei der Bridge-Integration prüfen | ~~offen~~ – **entschieden** durch E22 (24.11.2026) und für die Bridge **umgesetzt** in AP7.1 C3 (`topics.bridge_client_id`, 17/18 Zeichen); Verwendung in der laufenden Bridge ab AP7.4. Für Simulator und Dozenten-Anwendung gilt F-C: mit der Standardbasis höchstens 23 Zeichen, mit längerer Basis darüber – separate Behandlung, nicht Teil von AP7 | AP7.4 (Bridge); separat (F-C) |
| P11 | Auf der Schritt-GA sendet `STOP` der Original-Bridge dasselbe Bit wie `STEP_DOWN` (xknx Cover). Eine eindeutige Übersetzung für DPT 1.007 kann deshalb nur `STEP_UP`/`STEP_DOWN` abbilden, nicht zusätzlich `STOP` | **entschieden durch E16** und in AP3 umgesetzt: `STOP` zusätzlich zulässig bei MQTT → KNX; bei KNX → MQTT und bidirektional abgelehnt | – |

**Hinweis zu P1 / K4 (24.11.2026):** Der Eintrag P1 bleibt unverändert. Unabhängig davon hält das
Detailkonzept AP7.0c (Kapitel 6.3 S5, 9.1 und 9.2) Befunde des K4-Nachweises mit KNX Virtual fest: im echten
Verkehr nachgewiesen ist DPT 1.001; eigene Schreibtelegramme werden von xknx nicht als Empfang geliefert; die
Status-GA der Testanlage antworten nicht auf Leseanfragen.
Testmittel für K1–K4 ist `tests/ap1_4/knx_test.py` (AP1.4). Eine gesonderte Testausgabe oder ein eigenes
Protokoll zu diesem Nachweis liegt im Repository nicht vor. Die Telegramme der übrigen DPT (P6) sind weiterhin
offen.

**Hinweis zu P1 / K4 (Nachtrag 29.11.2026, AP7.5f3):** Der Hinweis vom 24.11.2026 bleibt unverändert. Neu
liegt eine manuelle Abnahme mit der echten Bridge-GUI und der echten Bridge gegen KNX Virtual vor (AP7.5e5,
Team 3, keine aktive Mapping-Datei, MQTT bewusst nicht erreichbar). Es handelt sich um eine **manuelle
Abnahme, keinen automatisierten Test**; Rohprotokolle liegen nicht im Repository. Nach Prüfpunkten:

| Aussage | Stand |
|---|---|
| KNX-Verbindung zu KNX Virtual | **nachgewiesen** (nach etwa 1,4 s «verbunden») |
| Eingehende Telegramme im Monitor | **nachgewiesen** (44 Einträge, GA `0/0/1`–`0/0/8`, Dienst `write`, Nutzdaten roh) |
| Unterbruch und Wiederverbindung | **beobachtet**; Unterbruch erst nach etwa 80–110 s erkannt, Wiederverbindung beim 13. Versuch |
| Ausgehende Telegramme | **nicht geprüft**: bewusst nichts gesendet; Sendewerk-Zähler durchgehend 0 |
| GA-Bezeichnungen im Monitor | **nicht geprüft** mit realen Zuordnungen (keine Zuordnungen aktiv); nur offline getestet |
| Übrige DPT (P6) | **offen**; die Abnahme dekodiert keine Werte |

K4 ist damit nur **teilweise** nachgewiesen und nicht geschlossen. Einzelheiten:
`docs/arbeitspakete/AP7_5_bridge_gui.md`, Kapitel 10.

**Hinweis zu P1 / K4 und P6 (Nachtrag 04.12.2026, AP7.6):** Die Hinweise vom 24.11. und 29.11.2026 bleiben
unverändert. Grundlage sind reale Prüfungen der echten Bridge (Team 3, Testprofil der Original-Funktionen) mit
**KNX Virtual** und einem lokalen Mosquitto, je einzeln freigegeben, sowie Sichtkontrollen des Benutzers.
Rohprotokolle liegen nicht im Repository; die Messdaten sind ausserhalb archiviert. Einzelheiten und Belege:
`docs/arbeitspakete/AP7_6_testprofil_integration.md`, Kapitel 11 und 16–24. Es handelt sich um eine Nachführung von
Prüfständen, **nicht** um neue Entscheidungen. Verweise der Form «AP7.6: K…» meinen die Abnahmekriterien des
AP7.6-Protokolls (Kapitel 11); deren K4 ist nicht identisch mit dem K4-Nachweis aus AP1.4 in P1.

*P1 / K4 – Stand nach AP7.6:*

| Aussage | Stand |
|---|---|
| Senden an KNX über reale Zuordnungen | **nachgewiesen** für alle 9 sendenden Zuordnungen des Testprofils (0/0/1, 0/0/3, 0/0/5, 0/0/6, 0/0/8, 0/0/9, 0/0/10, 0/0/12, 0/0/13), je mit L_DATA_CON und stimmiger Sendewerk-Bilanz (AP7.6: K3–K7, K13) |
| Empfang und Weitergabe an MQTT mit realen Zuordnungen | **nachgewiesen** für 0/0/2, 0/0/4 (1.001) und 0/0/7 (5.001) (AP7.6: K8, K9) |
| GA-Bezeichnungen mit realen Zuordnungen | **teilweise:** ausgehende Monitoreinträge der Bridge tragen die Bezeichnung der Zuordnung (z. B. «Flur schalten», «Jalousie Schritt/Stopp»); die Auflösung eingehender Telegramme in der GUI-Tabelle wurde real nicht geprüft (Läufe ohne GUI), nur offline |
| Übrige DPT | siehe P6 unten |
| Umfang | ein Team, KNX Virtual auf demselben Rechner; keine physische KNX-Anlage, kein Mehrteambetrieb (AP7.7) |

K4 ist damit für das Senden und Empfangen über reale Zuordnungen nachgewiesen; **Rest:** GUI-Bezeichnungen
eingehender Telegramme (nur offline) und die DPT-Einschränkungen unter P6.

*P6 – nach DPT getrennt (reale Telegramme mit KNX Virtual):*

| DPT | Realer Nachweis | Nur offline oder nicht prüfbar | Stand |
|---|---|---|---|
| 1.001 | Senden `ON` → 1 auf 0/0/1, 0/0/3, 0/0/5, 0/0/6; Empfang 0/0/2 (0 und 1) und 0/0/4 (1) → `…/status` | Senden `OFF` → 0 nur offline | **nachgewiesen** (Senden real nur mit dem Wert EIN) |
| 1.008 | `UP` → 0 und `DOWN` → 1 auf 0/0/9 und 0/0/12, Bewegung per Sichtkontrolle bestätigt | – | **nachgewiesen** |
| 1.007 | `STOP` → 1 auf 0/0/10 und 0/0/13 nach einem Fahrbefehl; Anhalten zwischen den Endlagen per Sichtkontrolle bestätigt | `STEP_UP`, `STEP_DOWN`, zusätzliche Werte `INCREASE`/`DECREASE` nur offline | **teilweise**; offene Entscheide zu `INCREASE`/`DECREASE` und zur Schreibweise (AP7.6, Kapitel 15, Nr. 2 und 3) |
| 3.007 | `DOWN:5` → 5 und `STOP` → 0 auf 0/0/8 mit Wirkung (Rückmeldung 0/0/7 von 255 auf 191, Sichtkontrolle etwa 75 %); zusätzlich ein Telegramm mit Rohwert 2 ohne nachgewiesene Wirkung | Richtung `UP` nur offline; absolute Dimmposition mit dem ETS-Projekt nicht einstellbar | **teilweise**; offener Entscheid zur Codierung von `STOP` (0 oder 8 wie im Original, AP7.6, Kapitel 15, Nr. 1) |
| 5.001 | Empfang 0/0/7: Rohwerte 255 → `100` und 127 → `50` | übrige Rohwerte und Rundung nur offline (T4); 0/0/11 und 0/0/14 mit der Testanlage nicht prüfbar; keine sendende 5.001-Zuordnung im Testprofil | **teilweise** (Empfang über 0/0/7) |
| 5.003 | – | nicht prüfbar (E27, F7), nur offline | **nicht prüfbar** |

P6 bleibt damit **teilweise**: Die Telegramme an KNX sind für 1.008 mit beiden Werten, für 1.001 mit dem Wert EIN
und für 1.007 und 3.007 mit den geprüften Werten real belegt; 5.003 ist mit der Testanlage nicht prüfbar.

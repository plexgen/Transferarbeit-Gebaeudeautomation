# Testmaterial: KNX-Virtual-Testanlage

**Ausschliesslich Testmaterial (Ebene A, Testkonfiguration) – kein Projektstandard.**

| Datei | Inhalt | Seit |
|---|---|---|
| `KNX Virtual Schalter.knxproj` | ETS-Projekt der Testanlage (unverändert, siehe unten) | AP7.1 C6 |
| `testprofil_original_bridge.json` | Testprofil: Funktionen der Original-Bridge als Mapping-Datei (Format 1, Team 3) | AP7.6b, 30.11.2026 |
| `beispiel_bridge.json` | Beispiel-`bridge.json` für Team 3, lokale Testumgebung | AP7.6b, 30.11.2026 |

Alle drei Dateien sind **Testmaterial** für die Prüfung der generischen Bridge mit KNX Virtual. Sie sind keine
Standard- oder Produktionskonfiguration und dürfen nicht als Vorlage für Lernende übernommen werden (E20).

## ETS-Projekt

| | |
|---|---|
| **Datei** | `KNX Virtual Schalter.knxproj` |
| **Grösse** | 132 004 Bytes |
| **SHA-256** | `f24b546c909027acc7635f65664ad669591d2ca2b562be7e075c159930c1b4b2` |
| **Abgelegt** | 23.11.2026 |
| **Herkunft** | Kopie des ETS-Projekts der KNX-Virtual-Testanlage, für die KNX-Virtual-Tests bereitgestellt |
| **Grundlage** | Detailkonzept AP7.0c (Kapitel 0, 9; Entscheide F7, F-E, O-8), Entscheidungsprotokoll E20, E27, E30 |
| **Erstellt** | 24.11.2026, AP7.1 Schritt C6 |

### Zweck

Das ETS-Projekt dient als Testmaterial für die Entwicklung und Prüfung der **generischen KNX-MQTT-Bridge**
mit KNX Virtual. Es bildet die Testanlage nach, auf die sich die Original-Bridge bezieht; die Funktionen der
Original-Bridge werden damit als Testprofil geprüft.

### Kein Standard

- Das ETS-Projekt ist eine **Testkonfiguration** und **kein verbindlicher Standard**.
- Die darin enthaltenen Gruppenadressen und DPT-Zuordnungen gelten **nur für diese Testanlage**.
- Künftige Standards (Adressen, Topics, Befehlswörter, Zuordnungen der Lernplattform) werden separat durch den
  Projektverantwortlichen festgelegt (Entscheidungsprotokoll E20).
- Studentenspezifische Gruppenadressen und MQTT-Topics dürfen **nicht** aus diesem Testprojekt abgeleitet oder
  im Programm fest hinterlegt werden. Die Bridge erhält alle Zuordnungen ausschliesslich über die
  Mapping-Konfiguration des jeweiligen Teams (E20, E30).

### Nicht verändern

- Das ETS-Projekt wurde für die Tests bereitgestellt und darf **nicht stillschweigend verändert** werden
  (Entscheid F7 / E27). Änderungen, etwa eine zusätzliche Test-Gruppenadresse, nur nach separater Freigabe.
- Die Datei nicht in ETS öffnen und speichern; das würde sie verändern.
- Unverändertheit prüfen: Grösse und SHA-256 müssen mit den Angaben oben übereinstimmen.

### Bekannte Eigenschaften und Grenzen der bisherigen KNX-Virtual-Tests

| Punkt | Stand | Quelle |
|---|---|---|
| Kommunikation im echten Verkehr | nachgewiesen für **DPT 1.001**; die übrigen DPT sind damit **nicht** automatisch praktisch nachgewiesen | Detailkonzept AP7.0c, Kapitel 9.1 |
| Leseanfragen (GroupValueRead) | die Status-Gruppenadresse **0/0/2** antwortet im Testprojekt nicht auf GroupValueRead (allgemein: Status-GA der Testanlage antworten nicht auf Leseanfragen) | Angabe des Projektverantwortlichen; Detailkonzept AP7.0c, Kapitel 9.2 |
| Gruppenadresse 0/0/15 | im Testprojekt **nicht vorhanden**; DPT 5.003 (Lamellenwinkel) ist deshalb im echten Verkehr nicht prüfbar | Detailkonzept AP7.0c, Kapitel 0 (GA 0/0/1–0/0/14) und 9.3 |
| Veränderungen durch die Tests | KNX Virtual und ETS-Projekt wurden im Rahmen der Tests nicht verändert | Angabe des Projektverantwortlichen |

Ein eigenes Protokoll oder eine gesonderte Testausgabe des KNX-Virtual-Nachweises liegt im Repository nicht vor
(siehe Hinweis zu P1/K4 im Entscheidungsprotokoll).

### Versionierung

Die Datei wird gemäss Entscheid F-E mit dem ersten AP7-Commit ins Repository aufgenommen. Der Commit erfolgt nur
nach separater Freigabe.

## Testprofil `testprofil_original_bridge.json` (AP7.6b)

### Zweck und Geltungsbereich

Das Testprofil bildet die Funktionen der Original-Bridge
(`original/knx_mqtt_bridge_etsprojekt_licht_dimmer_jalousie_rollladen.py`, nur gelesen) als gewöhnliche
Mapping-Datei ab – nicht im Code (Detailkonzept AP7.0c, Kapitel 8.1 und 12, Entscheid F-E). Es dient den
KNX-Virtual-Prüfungen von AP7.6 und gilt nur für die Testanlage dieses ETS-Projekts.

| | |
|---|---|
| Format | `transferarbeit-ga-mapping`, Formatversion 1, `art` = `team` |
| Team | 3 |
| Topic-Basis | `B-TGA-23-T-a` (aus `beispiel_bridge.json`; Topics der Bridge: `B-TGA-23-T-a/team3/<relatives Topic>/set` bzw. `/status`) |
| Zuordnungen | 15, davon 14 aktiv |
| Name | «Testprofil Original-Bridge (Testmaterial, kein Standard)» |

Das Format erlaubt keine Kommentarfelder; die Kennzeichnung als Testmaterial steht deshalb im Namen, im
Dateinamen und hier.

### Zuordnungstabelle

| Nr. | Bezeichnung | Relatives Topic | GA | DPT | Richtung | Übersetzung (E16) | Aktiv |
|---|---|---|---|---|---|---|---|
| 1 | Büro schalten | `Beleuchtung/Erdgeschoss/Buero/EIN_AUS` | 0/0/1 | 1.001 | MQTT → KNX | – | ja |
| 2 | Büro Status | `Beleuchtung/Erdgeschoss/Buero/EIN_AUS` | 0/0/2 | 1.001 | KNX → MQTT | – | ja |
| 3 | Flur schalten | `Beleuchtung/Erdgeschoss/Flur/EIN_AUS` | 0/0/3 | 1.001 | MQTT → KNX | – | ja |
| 4 | Flur Status | `Beleuchtung/Erdgeschoss/Flur/EIN_AUS` | 0/0/4 | 1.001 | KNX → MQTT | – | ja |
| 5 | Hauptschalter | `Beleuchtung/Erdgeschoss/Hauptschalter/EIN_AUS` | 0/0/5 | 1.001 | MQTT → KNX | – | ja |
| 6 | Dimmen EIN/AUS | `Beleuchtung/Erdgeschoss/Dimmen/EIN_AUS` | 0/0/6 | 1.001 | MQTT → KNX | – | ja |
| 7 | Dimmen Rückmeldung | `Beleuchtung/Erdgeschoss/Dimmen/FEEDBACK` | 0/0/7 | 5.001 | KNX → MQTT | – | ja |
| 8 | Dimmen relativ | `Beleuchtung/Erdgeschoss/Dimmen/CONTROL` | 0/0/8 | 3.007 | MQTT → KNX | – | ja |
| 9 | Rollladen bewegen | `Beschattung/Rollladen/BEWEGEN` | 0/0/9 | 1.008 | MQTT → KNX | – | ja |
| 10 | Rollladen Schritt/Stopp | `Beschattung/Rollladen/SCHRITT_STOP` | 0/0/10 | 1.007 | MQTT → KNX | `STEP_UP`→`DECREASE`, `STEP_DOWN`→`INCREASE`, `STOP`→`INCREASE` | ja |
| 11 | Rollladen Position | `Beschattung/Rollladen/POSITION` | 0/0/11 | 5.001 | KNX → MQTT | – | ja (real nicht nachgewiesen) |
| 12 | Jalousie bewegen | `Beschattung/Jalousie/BEWEGEN` | 0/0/12 | 1.008 | MQTT → KNX | – | ja |
| 13 | Jalousie Schritt/Stopp | `Beschattung/Jalousie/SCHRITT_STOP` | 0/0/13 | 1.007 | MQTT → KNX | wie Nr. 10 | ja |
| 14 | Jalousie Position | `Beschattung/Jalousie/POSITION` | 0/0/14 | 5.001 | KNX → MQTT | – | ja (real nicht nachgewiesen) |
| 15 | Jalousie Lamellenwinkel | `Beschattung/Jalousie/LAMELLEN_WINKEL` | 0/0/15 | 5.003 | bidirektional | – | **nein** (F7) |

- Nr. 1/2 und 3/4 sind F3-Paare: Befehl auf die Schalt-GA, Status nur von der Status-GA, gleiches Topic, gleicher
  DPT. Beide Seiten ohne Übersetzung, deshalb kein Hinweis H1.
- Befehlswörter wie in der Original-Bridge: `ON`/`OFF` (1.001), `UP`/`DOWN` (1.008), `UP`, `DOWN`, `UP:n`,
  `DOWN:n`, `STOP` (3.007), `STEP_UP`/`STEP_DOWN`/`STOP` (1.007, über die Übersetzung). `STOP` sendet auf der
  Schritt-GA dasselbe Bit wie `STEP_DOWN` (P11, E16: mehrdeutig, nur MQTT → KNX).
- Rückmeldungen (KNX → MQTT) werden wie im Original als `ON`/`OFF` bzw. ganze Prozent retained veröffentlicht.

### Herkunft und Abgleich

Jede Zuordnung stammt aus der Original-Bridge: GA-Konstanten `GA_*`, Topic-Konstanten `TOPIC_*` (ohne Basis und
ohne `/set` bzw. `/status`), DPT aus der Tabelle `xknx.group_address_dpt.set`, Richtung aus der Verwendung
(`…/set` in `mqtt_on_message` → MQTT → KNX; `…/status` veröffentlicht → KNX → MQTT; beides → bidirektional). Die
GA und DPT stimmen mit dem ETS-Projekt überein (GA 1–14). Der Offline-Test `tests/bridge/test_testprofil.py`
prüft diesen Abgleich automatisch gegen beide Quellen, beide werden nur gelesen.

**Bewusste Abweichungen der generischen Bridge vom Original** (nicht Teil des Profils, Detailkonzept 8.1): Topics
mit Teamsegment `team3` (E2); Dimmschritte 1–7 statt 1–5 (F9); keine berechneten Zwischenpositionen der
Beschattung (F4); keine Leseabfragen beim Start (F6); Bedienungs-Tabs und eigener Monitor des Originals entfallen
(Oberfläche der Bridge, E25).

### Einschränkungen aus der Beobachtung AP7.6a (30.11.2026)

| GA | Befund | Folge für das Profil |
|---|---|---|
| 0/0/2, 0/0/4 | senden bei jeder Änderung selbständig (Schaltaktor 1.1.2, etwa 62 ms nach dem Befehl), auch beim Hauptschalter | Status-Zuordnungen Nr. 2 und 4 real prüfbar |
| 0/0/5 | Hauptschalter schaltet Büro, Flur und Dimmer; auf dem Bus erscheinen nur die Status-GA 0/0/2, 0/0/4 und 0/0/7 | Nr. 5 ist eine reine MQTT → KNX-Zuordnung; die Wirkung zeigt sich über Nr. 2, 4 und 7 |
| 0/0/6 | **offene Beobachtung:** Bedienung in KNX Virtual laut Benutzer EIN, weniger, AUS; auf 0/0/6 wurde nur AUS (`0`) beobachtet. Zur Zeit von EIN erschienen auf 0/0/8 Dimmtelegramme (heller, Stopp) | Nr. 6 unverändert wie im Original; in AP7.6a nicht nachgewiesen, **seit R3a (01.12.2026) real nachgewiesen**: 0/0/6 = 1 schaltet den Dimmer ein, Rückmeldung 0/0/7 = 255 |
| 0/0/7 | Dimmaktor 1.1.3 sendet 5.001 beim Schalten und am Ende bzw. Stopp eines Dimmvorgangs | Nr. 7 real prüfbar |
| 0/0/8 | Taster sendet 3.007 mit Schritt 5 und anschliessendem Stopp | Nr. 8 unverändert |
| 0/0/11, 0/0/14 | **keine Positionsrückmeldung beobachtet**, obwohl sich Rollladen und Jalousie sichtbar bewegten | Nr. 11 und 14 bleiben im Profil (Original), sind aber **real nicht nachgewiesen**; eine erfolgreiche KNX-Rückmeldung wird nicht behauptet |
| 0/0/15 | im ETS-Projekt nicht vorhanden (F7) | Nr. 15 als inaktive Zuordnung (`aktiv: false`); wird nicht in die Engine übernommen und nicht abonniert; DPT 5.003 im echten Verkehr nicht prüfbar, nur offline |

Quelle: Beobachtungsbericht AP7.6a (Gesprächsverlauf, Rohprotokolle nicht im Repository).

Reale Prüfung mit dem Testprofil: Mit KNX Virtual und einem lokalen Broker nachgewiesen sind die Büro-Kette
(0/0/1 → 0/0/2, AP7.6d), die Flur-Kette (0/0/3 → 0/0/4, R1) und Dimmen EIN (0/0/6 → 0/0/7 = 255 → Status `100`,
R3a). Ein relatives Dimmtelegramm auf 0/0/8 wurde übertragen, seine Wirkung aber nicht nachgewiesen (R3c, nicht
bestanden; der Dimmaktor ist im ETS-Projekt auf «8 steps» parametriert). Die übrigen Zuordnungen (0/0/5, 0/0/9,
0/0/10, 0/0/12, 0/0/13) sind real noch nicht geprüft. Einzelheiten:
[AP7_6_testprofil_integration.md](../../docs/arbeitspakete/AP7_6_testprofil_integration.md), Kapitel 6, 16 und 17.

## Beispiel-`bridge.json` (AP7.6b)

`beispiel_bridge.json` passt zum Testprofil (Team 3, Basis `B-TGA-23-T-a`) und verwendet nur lokale Adressen:
Broker `127.0.0.1:1883`, KNX Virtual `127.0.0.1:3671`, `startabfrage` `false`. Keine Zugangsdaten (es gibt dafür
keine Felder, E12/E36). Das Format erlaubt keine zusätzlichen Felder (unbekannte Felder werden abgelehnt);
`art` gehört deshalb zur Mapping-Datei, nicht zur `bridge.json`.

Verwendung (nur für Tests): Die Bridge liest `bridge.json` aus dem Teamordner (`…\team3\bridge.json`, siehe
`docs/bedienung/bridge.md`, Kapitel 4). Die Datei dazu dorthin **kopieren** und unter dem Namen `bridge.json`
ablegen; die Vorlage hier nicht verändern.

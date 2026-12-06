# Testmaterial: KNX-Virtual-Testanlage

**Ausschliesslich Testmaterial (Ebene A, Testkonfiguration) – kein Projektstandard.**

| Datei | Inhalt | Seit |
|---|---|---|
| `KNX Virtual Schalter.knxproj` | ETS-Projekt der Testanlage (unverändert, siehe unten) | AP7.1 C6 |
| `testprofil_original_bridge.json` | Testprofil: Funktionen der Original-Bridge als Mapping-Datei (Format 1, Team 3) | AP7.6b, 30.11.2026 |
| `beispiel_bridge.json` | Beispiel-`bridge.json` für Team 3, lokale Testumgebung | AP7.6b, 30.11.2026 |
| `mehrteam_v3_team1.json` | Mehrteamtest V3: Mapping-Datei Team 1 (Büro, nur DPT 1.001) | AP7.7, 06.12.2026 |
| `mehrteam_v3_team2.json` | Mehrteamtest V3: Mapping-Datei Team 2 (Büro anders benannt, zusätzlich Flur; nur DPT 1.001) | AP7.7, 06.12.2026 |

Alle Dateien sind **Testmaterial** für die Prüfung der generischen Bridge mit KNX Virtual. Sie sind keine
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
| Kommunikation im echten Verkehr | vor AP7.6 nur für **DPT 1.001** nachgewiesen. Stand nach AP7.6 (04.12.2026), nach DPT getrennt: 1.001 nachgewiesen (Senden real nur mit dem Wert EIN), 1.008 nachgewiesen; 1.007 und 3.007 **teilweise** (nur die geprüften Werte); 5.001 **teilweise** (nur Empfang über 0/0/7); 5.003 **nicht prüfbar**. Alle Nachweise nur mit KNX Virtual, nicht mit einer physischen KNX-Anlage | Detailkonzept AP7.0c, Kapitel 9.1; Entscheidungsprotokoll P6 (Nachtrag 04.12.2026) |
| Leseanfragen (GroupValueRead) | die Status-Gruppenadresse **0/0/2** antwortet im Testprojekt nicht auf GroupValueRead (allgemein: Status-GA der Testanlage antworten nicht auf Leseanfragen) | Angabe des Projektverantwortlichen; Detailkonzept AP7.0c, Kapitel 9.2 |
| Gruppenadresse 0/0/15 | im Testprojekt **nicht vorhanden**; DPT 5.003 (Lamellenwinkel) ist deshalb im echten Verkehr nicht prüfbar | Detailkonzept AP7.0c, Kapitel 0 (GA 0/0/1–0/0/14) und 9.3 |
| Veränderungen durch die Tests | KNX Virtual und ETS-Projekt wurden im Rahmen der Tests nicht verändert | Angabe des Projektverantwortlichen |

Ein eigenes Protokoll oder eine gesonderte Testausgabe des KNX-Virtual-Nachweises liegt im Repository nicht vor
(siehe Hinweis zu P1/K4 im Entscheidungsprotokoll). Die realen Prüfungen von AP7.6 sind im Protokoll
[AP7_6_testprofil_integration.md](../../docs/arbeitspakete/AP7_6_testprofil_integration.md) dokumentiert; deren
Rohdaten liegen nicht im Repository.

### Versionierung

Die Datei ist gemäss Entscheid F-E mit dem ersten AP7-Commit `88bdde0` (24.11.2026) ins Repository aufgenommen
worden (Entscheidungsprotokoll, F-E und O-8).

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

Reale Prüfung mit dem Testprofil (Stand nach AP7.6, 04.12.2026): ausschliesslich mit **KNX Virtual** auf demselben
Rechner, einem lokalen Broker und Team 3; **keine** physische KNX-Anlage. Nachgewiesen sind:

| Zuordnung | Realer Nachweis | Prüfung |
|---|---|---|
| Büro 0/0/1 → 0/0/2 | Kette Befehl → Status | AP7.6d |
| Flur 0/0/3 → 0/0/4 | Kette Befehl → Status | R1 |
| Dimmen EIN 0/0/6 → 0/0/7 | 0/0/7 = 255 → Status `100` | R3a |
| Hauptschalter 0/0/5 | nur `ON`; Rückmeldungen 0/0/2, 0/0/4 und 0/0/7 | R2 |
| Dimmen relativ 0/0/8 | `DOWN:5` und `STOP` mit Wirkung (0/0/7 von 255 auf 191, Sichtkontrolle etwa 75 %) | R3d, zweiter Versuch |
| Rollladen 0/0/9 | `UP` und `DOWN`, Bewegung per Sichtkontrolle | R4-A, R4-B |
| Rollladen 0/0/10 | `STOP` nach einem Fahrbefehl; Anhalten zwischen den Endlagen per Sichtkontrolle | R4_FS |
| Jalousie 0/0/12 | `UP` und `DOWN`, Bewegung per Sichtkontrolle | R5-A, R5-B |
| Jalousie 0/0/13 | `STOP` nach einem Fahrbefehl; Anhalten zwischen den Endlagen per Sichtkontrolle | R5_FS |

Nicht real nachgewiesen bleiben: `OFF` beim Senden (1.001, nur offline); `STEP_UP`/`STEP_DOWN` (1.007, nur offline);
Richtung `UP` bei 0/0/8 (nur offline); die Positionsrückmeldungen 0/0/11 und 0/0/14; 0/0/15 (5.003, nicht prüfbar).
R3c (Dimmstufe 50 % über 0/0/8) bleibt **nicht bestanden**; eine gezielte absolute Dimmposition ist mit diesem
ETS-Projekt nicht einstellbar (der Dimmaktor ist auf «8 steps» parametriert). Offene Codierungsfragen zu 3.007
`STOP` und 1.007 sind im Protokoll, Kapitel 15, aufgeführt. Einzelheiten:
[AP7_6_testprofil_integration.md](../../docs/arbeitspakete/AP7_6_testprofil_integration.md), Kapitel 6, 16, 17,
19, 20, 22 und 23.

## Beispiel-`bridge.json` (AP7.6b)

`beispiel_bridge.json` passt zum Testprofil (Team 3, Basis `B-TGA-23-T-a`) und verwendet nur lokale Adressen:
Broker `127.0.0.1:1883`, KNX Virtual `127.0.0.1:3671`, `startabfrage` `false`. Keine Zugangsdaten (es gibt dafür
keine Felder, E12/E36). Das Format erlaubt keine zusätzlichen Felder (unbekannte Felder werden abgelehnt);
`art` gehört deshalb zur Mapping-Datei, nicht zur `bridge.json`.

Verwendung (nur für Tests): Die Bridge liest `bridge.json` aus dem Teamordner (`…\team3\bridge.json`, siehe
`docs/bedienung/bridge.md`, Kapitel 4). Die Datei dazu dorthin **kopieren** und unter dem Namen `bridge.json`
ablegen; die Vorlage hier nicht verändern.

## Mehrteamtest V3 (AP7.7)

`mehrteam_v3_team1.json` und `mehrteam_v3_team2.json` sind Mapping-Dateien (Format 1, `art` `team`) für den
Mehrteamtest nach der Festlegung F1 (Variante V3): zwei Bridges, Team 1 und Team 2, ein gemeinsamer KNX Virtual
als **vorübergehender Testbehelf**. Zielarchitektur bleibt E1: jedes Team hat KNX Virtual auf dem eigenen PC.

| Team | Bezeichnung | Topic (relativ) | GA | Richtung |
|---|---|---|---|---|
| 1 | Büro schalten | `Beleuchtung/Erdgeschoss/Buero/EIN_AUS` | 0/0/1 | MQTT → KNX |
| 1 | Büro Status | `Beleuchtung/Erdgeschoss/Buero/EIN_AUS` | 0/0/2 | KNX → MQTT |
| 2 | Bürolicht | `Licht/Buero/SCHALTEN` | 0/0/1 | MQTT → KNX |
| 2 | Bürolicht Rückmeldung | `Licht/Buero/SCHALTEN` | 0/0/2 | KNX → MQTT |
| 2 | Flurlicht | `Licht/Flur/SCHALTEN` | 0/0/3 | MQTT → KNX |
| 2 | Flurlicht Rückmeldung | `Licht/Flur/SCHALTEN` | 0/0/4 | KNX → MQTT |

- Nur DPT 1.001; die offenen Fragen zu 3.007 `STOP` und 1.007 (F2, F3) sind bewusst nicht Teil des Tests.
- Büro: dieselben GA bei beiden Teams, aber verschieden benannte Topics (Teamtrennung über Topic-Präfix und
  Benennung). Flur: nur Team 2.
- **Bus-Grenze des Testbehelfs:** Auf dem gemeinsamen Bus erscheint die Büro-Rückmeldung 0/0/2 bei **beiden**
  Teams; das ist eine Eigenschaft des gemeinsamen KNX-Busses, keine fehlende Teamtrennung. Die Flur-Rückmeldung
  erscheint nur bei Team 2.
- Verwendung: in der Bridge-Oberfläche des jeweiligen Teams mit «Mapping-Datei übernehmen» (Kapitel 7.3 der
  Bedienungsanleitung); `bridge.json` dazu mit `python -m bridge --einrichten` erzeugen. Die Dateien hier nicht
  verändern.
- Offline geprüft in `tests/bridge/test_ap7_7_mehrteam.py`. Real mit KNX Virtual am 06.12.2026 geprüft
  ([AP7_7_mehrteambetrieb.md](../../docs/arbeitspakete/AP7_7_mehrteambetrieb.md), Kapitel 4.1 und 6.5–6.8):
  zwei gleichzeitige Tunnel auf dem gemeinsamen KNX Virtual **nicht zuverlässig** (G1 nicht bestanden); mit je
  einem Tunnel nacheinander bestanden. Die gleichzeitige Verteilung der Büro-Rückmeldung an beide Teams
  (Bus-Grenze) ist deshalb real nicht nachgewiesen, nur offline.

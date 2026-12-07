# AP8 – Konzept: KNX-Aktorzustände je Team in der Dozenten-Anwendung

| | |
|---|---|
| **Datum** | 06.12.2026, überarbeitet 07.12.2026 (Prüfung des Auftraggebers, Punkte P1–P4) |
| **Status** | Konzept zur Freigabe (2. Fassung); grundsätzlich akzeptiert; keine Umsetzung vor der endgültigen Freigabe |
| **Ausgangsstand** | `main` = `origin/main` = `128222b` (nach AP6) |
| **Grundlagen** | Zeitplan [AP2.1_architektur.md](AP2.1_architektur.md) (AP8, Muss); [gesamtarchitektur.md](../architektur/gesamtarchitektur.md) Kapitel 1, 2, 3; E6, E7, E7.1, E17; AP5.3 ([AP5_3_mqtt_monitor.md](AP5_3_mqtt_monitor.md)); AP6 ([AP6_mapping_verwaltung.md](AP6_mapping_verwaltung.md)); AP7 ([AP7_0c_detailkonzept.md](AP7_0c_detailkonzept.md)); MQTT 3.1.1 (OASIS), Abschnitt 3.3.1.3 (RETAIN) und 3.8.4 (SUBSCRIBE) |

**Kennzeichnung:** **[E]** vom Auftraggeber entschieden (06.12.2026, D-1 bis D-8; 07.12.2026, P1–P4) · **[V]** Vorschlag ·
**[O]** technische Einzelentscheidung, braucht eine Freigabe (Kapitel 9).

### Änderungen der 2. Fassung (07.12.2026)

| Prüfpunkt | Inhalt | Geänderte Abschnitte |
|---|---|---|
| P1 | Gespeicherte Meldungen gelten nie als bestätigt; nur eine Live-Meldung nach der letzten Online-Meldung der Bridge bestätigt einen Wert; Zustandsablage wird bei jeder (Wieder-)Verbindung neu aufgebaut | 2.2, 2.3, 2.4, 3, 5, 6, 9 (T-2, T-4) |
| P2 | Leere Nutzlast nach MQTT 3.1.1: entfernt den Eintrag, unabhängig vom Retain-Kennzeichen; keine erfundene Unterscheidung | 1.1, 2.5, 3, 5, 6, 9 (T-3) |
| P3 | Geschützte Plätze für bekannte meldende Zuordnungen innerhalb der Grenze von 500 je Team; Abgleich Team-Mapping → Monitor | 2.6 (neu), 2.7 (neu), 3, 5, 6, 7, 9 (T-1, neu T-9) |
| P4 | Übersicht aller zehn Teams aus derselben Momentaufnahme wie die Teamdetails | 3.1, 3.2, 5 |
| – | Realtest mit durchgehend laufendem KNX Virtual; zusätzliche Schritte für Wiederverbindung und Löschmeldung | 5.4 |

---

## 0. Verbindliche Entscheide [E]

| Nr. | Entscheid |
|---|---|
| D-2 | Keine zweite MQTT-Verbindung; der bestehende MQTT-Monitor (AP5.3) wird erweitert |
| D-3 | Neuer Reiter «Zustände» mit Teamauswahl |
| D-4 | Angezeigt werden ausschliesslich die KNX-Aktorzustände der Bridge (`…/status` der Zuordnungen und der Online-Status der Bridge); die Simulatorzustände bleiben im MQTT-Monitor |
| D-5 | Nur Anzeige; keine Schalt- und keine Sendefunktion |
| – | Zustände nur im Arbeitsspeicher; keine Speicherung über einen Neustart der Anwendung hinaus |
| D-6 | Realtest mit lokalem Mosquitto, einer Bridge und KNX Virtual; KNX Virtual steht während der ganzen Umsetzung und Testphase zur Verfügung (Hinweis des Auftraggebers vom 07.12.2026) |
| D-8 | Gleichzeitiger Mehrteambetrieb gehört zu AP9; die Einschränkung auf eine gleichzeitige KNX-Virtual-Verbindung betrifft nur AP9 |
| P1 | Eine gespeicherte Statusmeldung (`retain = 1`) gilt nie als bestätigt; erst eine nachfolgende Live-Meldung (`retain = 0`) bestätigt den Zustand; die Regeln gelten auch nach einer Wiederverbindung |
| P3 | Grenze 500 Topics je Team bleibt verbindlich; bekannte meldende Zuordnungen dürfen nicht durch unbekannte Topics verdrängt werden |
| P4 | Keine zweite MQTT-Verbindung, auch nicht für die Übersicht aller Teams |

Die Freigabe umfasst grundsätzlich Änderungen an `src/dozent/monitor.py` (AP5.3), `src/dozent/api.py`,
`src/web/index.html` und den Oberflächendateien; sie gilt erst mit der Freigabe dieses Konzepts.

## 1. Ist-Zustand (B1)

### 1.1 Status-Topics der Bridge und MQTT-Semantik

| Topic | Inhalt | QoS / retained | Quelle |
|---|---|---|---|
| `<basis>/team<n>/<rel>/status` | Zustand einer **meldenden** Zuordnung (Richtung `knx_zu_mqtt` oder `bidirektional`): Standardwert des DPT als Text bzw. übersetzter MQTT-Wert | QoS 1, **retained** | AP7 S4 (`MqttKanal`, `common.topics.status_topic`) |
| `<basis>/team<n>/bridge/status` | `online` / `offline` (Last Will `offline`) | QoS 1, retained | AP3, AP7 |

- Pro Topic gibt es höchstens **eine** meldende Zuordnung (Regel R-T2 aus AP7.0c). Ein Status-Topic bezeichnet
  damit eindeutig einen Aktorzustand.
- Die Bridge veröffentlicht einen Zustand nur, wenn ein KNX-Telegramm auf der Status-GA eintrifft. Beim Start fragt
  sie die Zustände **nicht** ab (`GroupValueRead` wird weder gesendet noch beantwortet, `knx_kanal.py`).
- Monitor und Bridge verwenden MQTT 3.1.1 (Paho-Standard, keine abweichende Protokollangabe).

**Retain-Kennzeichen beim Empfänger (MQTT 3.1.1, 3.3.1.3):**

| Zustellung durch den Broker | Retain-Kennzeichen beim Empfänger |
|---|---|
| gespeicherte Meldung wegen eines **neuen Abonnements** (auch nach jeder Wiederverbindung mit `clean_session = True` und bei einem erneuten SUBSCRIBE mit gleichem Filter, 3.8.4) | `retain = 1` |
| Weiterleitung an ein **bestehendes** Abonnement, auch wenn retained veröffentlicht | `retain = 0` |

«`retain = 1`» bedeutet beim Empfänger also nur «gespeicherte Meldung des Brokers»; der Zeitpunkt der ursprünglichen
Veröffentlichung wird nicht übertragen.

**Leere Nutzlast (MQTT 3.1.1, 3.3.1.3):**

- Eine retained veröffentlichte Nachricht mit **leerer Nutzlast** löscht den gespeicherten Wert des Topics auf dem
  Broker. Sie wird trotzdem normal an bestehende Abonnements weitergeleitet – dort mit `retain = 0`.
- Eine leere Nachricht wird nie als gespeicherter Wert abgelegt; ein neuer Abonnent erhält für das Topic **keine**
  gespeicherte Meldung. Eine leere Meldung mit `retain = 1` kommt bei einem regelkonformen Broker daher nicht vor.
- Der Empfänger kann eine Löschmeldung (retained veröffentlicht) **nicht** von einer gewöhnlichen leeren
  Live-Meldung (nicht retained veröffentlicht) unterscheiden: Beide kommen als leere Nachricht mit `retain = 0` an.
- Die Bridge erzeugt im Normalbetrieb keine leeren Statuswerte (unterstützte DPT 1.001, 1.007, 1.008, 3.007, 5.001,
  5.003 liefern immer einen Text). Leere Statusmeldungen stammen deshalb in der Praxis vom Aufräumen gespeicherter
  Werte (z. B. Hilfsskript im Realtest) oder von fremden Absendern.

### 1.2 MQTT-Monitor (AP5.3, `src/dozent/monitor.py`)

- Eine Verbindung, Client-ID `ga-dz-<8 Hex>`, `clean_session=True`, Abonnement `<basis>/+/#` mit QoS 2 nach jeder
  (Wieder-)Verbindung in `_verbunden()` (Rückruf `on_connect`). Er empfängt damit bereits alle Status-Topics aller
  Teams, inklusive der gespeicherten Meldungen bei jedem Abonnieren.
- Paho ruft `on_connect`, `on_message` und die übrigen Rückrufe nacheinander im selben Thread auf; Nachrichten
  einer neuen Verbindung kommen erst nach `on_connect` an.
- `_nachricht()` (Paho-Thread): stellt Topic und Nutzdaten dar (`payload_darstellung`, höchstens 2048 Bytes),
  zerlegt das Topic (`topics.zerlege`) und legt den Eintrag mit fortlaufender Nummer (`_letzte_id`) in einen
  Ringpuffer (2000) – unter der Sperre `_sperre`, ohne Zugriff auf die Oberfläche.
- Sitzungen: Bei Broker- oder Basiswechsel und bei `stoppen()` wird der Puffer geleert; Rückrufe alter Sitzungen
  werden verworfen. Eine Wiederverbindung innerhalb derselben Sitzung leert den Puffer nicht.
- Rein beobachtend: das Modul enthält keine Sendefunktion (statischer Test in `test_ap5_3_monitor.py`).
- Der Monitor greift nicht auf die Datenbank zu; das bleibt so.

### 1.3 Topic-Zerlegung (`common.topics.zerlege`)

Liefert `TopicInfo(team, art, pfad, komponente)`; Teams nur 1–10 (`team_aus_segment`). Für AP8 relevant:

| Topic | `art` | `pfad` | `komponente` |
|---|---|---|---|
| `<basis>/team3/Beleuchtung/Buero/EIN_AUS/status` | `bridge_status` | `Beleuchtung/Buero/EIN_AUS` (relatives Topic) | – |
| `<basis>/team3/bridge/status` | `online` | `bridge` | `bridge` |

`zerlege` ist unverändert nutzbar; keine Änderung an `common` nötig.

### 1.4 Team-Mappings (AP6)

`MappingVerwaltung.team_mapping_laden(team)` liefert Name, Version, Herkunft, Status und die Zuordnungen mit
`bezeichnung`, `topic` (relativ), `gruppenadresse`, `dpt`, `richtung`, `uebersetzung`, `aktiv`. Ohne Mapping:
`DatenbankFehler` («Team n hat noch kein Mapping»). `teams_uebersicht()` liefert alle zehn Teams mit Namen.
Höchstens 500 Zuordnungen je Mapping (O8).

Team-Mappings ändern sich nur über diese `DozentenApi`-Methoden: `team_mapping_speichern`,
`team_mapping_loeschen`, `vorlage_zuweisen`, `vorlage_uebernehmen`, `auf_vorlage_zuruecksetzen`,
`import_uebernehmen` (Einzelinstanz der Dozenten-Anwendung, AP5.2).

### 1.5 API und Oberfläche

- `DozentenApi` (`src/dozent/api.py`): jede Methode über `_aufruf` mit Antwort nach E11 (`ok`, `daten`, `fehler`);
  `monitor_abrufen(seit, max_anzahl)` als Vorbild für eine reine Lesemethode.
- Oberfläche: `index.html` mit drei Reitern; Umschalten über `bereichZeigen()` in `simulatoren.js`
  (`body[data-bereich]`); jeder Bereich hat eine eigene Skriptdatei mit eigener `rufe()`-Hülle; Abfrage im
  Sekundentakt nur, solange der Bereich sichtbar ist (E6, `monitor.js`); Anzeige nur mit `textContent`.
- `app.vorbereiten(db_pfad, simulatoren=None, monitor=None)` erlaubt, im Selbsttest einen Monitor mit Fake-Client
  einzusetzen; dort wird auch `api._monitor_aktualisieren()` beim Start aufgerufen.

## 2. Architektur (B2)

### 2.1 Überblick [V]

```
Paho-Thread (eine Verbindung, D-2)
   ├─ MqttMonitor._verbunden()   NEU: Zustandsablage leeren (neuer Verbindungsstand)
   └─ MqttMonitor._nachricht()
        ├─ Ringpuffer (unverändert, Reiter «MQTT-Monitor»)
        └─ NEU: Zustandsablage  team → {rel. Topic → letzter Zustand}, team → Bridge-Status
API-Thread
   ├─ DozentenApi._bekannte_topics_abgleichen()   NEU (P3): meldende Topics aller Team-Mappings → Monitor
   └─ DozentenApi.zustaende_abrufen(team)
        ├─ MqttMonitor.zustaende(team)            (eine Momentaufnahme unter der Sperre: Team + alle 10 Teams)
        ├─ MappingVerwaltung.team_mapping_laden() (Bezeichnung, GA, DPT)
        └─ MappingVerwaltung.teams_uebersicht()   (Teamnamen)
Oberfläche
   └─ zustaende.js: Abfrage im Sekundentakt, nur wenn der Reiter «Zustände» sichtbar ist
```

Der Monitor bleibt die einzige MQTT-Verbindung und ohne Datenbankzugriff. Die Zustandsablage ist eine
**zusätzliche** Auswertung derselben Nachrichten; Ringpuffer, Zähler und Verhalten des Reiters «MQTT-Monitor»
bleiben unverändert.

### 2.2 Zustandsablage [V]

Neue Daten im `MqttMonitor`, geschützt durch die bestehende Sperre `_sperre`:

| Ablage | Schlüssel | Inhalt je Eintrag |
|---|---|---|
| `_zustaende` | Team (1–10) → relatives Topic | `wert` (Text wie im Monitor), `payload_art` (`text`/`binaer`), `gekuerzt`, `qos`, `quelle` (`live`/`gespeichert`), `zeit`, `zeit_ms` (Empfang), `folge` (fortlaufende Nummer der letzten Meldung), `aufnahme` (Nummer der Meldung, mit der das Topic aufgenommen wurde; bleibt bei Aktualisierungen gleich), `bekannt` (bool, P3), `anzahl` (empfangene Meldungen seit Aufnahme) |
| `_bridge` | Team → | `status` (`online`/`offline`/anderer Text), `quelle`, `zeit`, `zeit_ms`, `folge`, `online_folge` (Nummer der letzten Meldung `online`, sonst `None`) |
| `_bekannte_topics` | Team → Menge relativer Topics | meldende Topics des Team-Mappings (P3, 2.6); wird vom API-Thread gesetzt |
| `_zaehler_zustaende` | Team → | `verworfen` (Meldungen neuer unbekannter Topics ohne freien Platz), `verdraengt` (unbekannte Einträge, die bei einem Mapping-Abgleich entfernt wurden), `leer` (leere Statusmeldungen) |

- Erfasst werden nur Nachrichten mit `art == "bridge_status"` bzw. `art == "online"` und `komponente == "bridge"`
  der **aktuellen Sitzung**. Alle anderen Arten (Simulator, `…/set`, sonstige, fremde) gehen nur in den Ringpuffer.
- **`folge`:** fortlaufende Nummer aus `_letzte_id` (dieselbe Nummer wie im Ringpuffer, unter derselben Sperre
  vergeben). Die Reihenfolge der Meldungen wird damit über die Nummer bestimmt, nicht über Uhrzeiten (gleiche
  Millisekunde, Uhrsprung).
- **Jede** Meldung mit Nutzlast ersetzt den Eintrag vollständig (Wert, Quelle, Zeit, `folge`), `anzahl` + 1 – auch
  eine gespeicherte Meldung mit gleichem Wert (P1, T-2).
- **Verbindungsstand (P1):** Bei jeder erfolgreichen (Wieder-)Verbindung (`_verbunden()`, vor dem Abonnieren)
  werden `_zustaende` und `_bridge` aller Teams geleert. Der Broker stellt beim anschliessenden Abonnieren alle
  gespeicherten Meldungen erneut zu (`retain = 1`); die Ablage entspricht danach dem Speicher des Brokers und wird
  durch Live-Meldungen fortgeschrieben. Werte, die der Broker während der Trennung gelöscht hat, verschwinden damit
  zuverlässig. Zähler und `_bekannte_topics` bleiben erhalten.
- **Während einer Trennung** bleiben die Einträge sichtbar, sind aber als «keine Verbindung» gekennzeichnet (2.4).
- **Sitzungswechsel:** Bei Broker- oder Basiswechsel und bei `stoppen()` werden `_zustaende`, `_bridge` und die
  Zähler geleert – wie der Ringpuffer. `_bekannte_topics` bleibt (hängt vom Mapping ab, nicht von der Sitzung).
- **Fehlerisolation:** Die Zustandsauswertung läuft in `_nachricht()` in einem eigenen `try`-Block nach der
  Übernahme in den Ringpuffer; ein Fehler darin beeinträchtigt den Ringpuffer nicht (R-5).
- Grösster Speicherbedarf grob 10 × 500 × ≈ 2,5 kB ≈ 12 MB (Nutzdaten höchstens 2048 Bytes); üblich wenige kB.

### 2.3 Gespeicherte und live empfangene Meldungen [E P1]

| Empfangene Statusmeldung | Wirkung auf die Ablage |
|---|---|
| Nutzlast vorhanden, `retain = 0` | Eintrag ersetzt, `quelle = live` |
| Nutzlast vorhanden, `retain = 1` (beim Abonnieren, auch nach Wiederverbindung oder erneutem Abonnieren) | Eintrag ersetzt, `quelle = gespeichert`, Zeit = Empfang; ursprünglicher Zeitpunkt **unbekannt** und so angezeigt. Ein zuvor live bestätigter Wert verliert damit seine Bestätigung (vorsichtige Auslegung) |
| leere Nutzlast (`retain` 0 oder 1) | siehe 2.5 |

Dasselbe gilt für `…/bridge/status`: `online_folge` wird bei **jeder** Meldung `online` gesetzt, gleich ob live
oder gespeichert. Eine gespeicherte Meldung `online` sagt aus, dass die Bridge (nach dem Speicher des Brokers und
ihrem Last Will) verbunden ist; wann sie gestartet wurde, ist unbekannt.

### 2.4 Bestätigung und veraltete Werte [E P1] [O T-4]

Wird beim Abrufen berechnet, nicht gespeichert. Die erste zutreffende Regel bestimmt `veraltet`:

| Nr. | Bedingung | `veraltet` | Anzeige |
|---|---|---|---|
| 1 | Monitor nicht `verbunden` | `keine_verbindung` | «keine Verbindung zum Broker – letzter bekannter Wert» |
| 2 | Bridge-Status des Teams nicht `online` (offline, anderer Text oder unbekannt) | `bridge_offline` | «veraltet – Bridge nicht online» |
| 3 | Eintrag `quelle = gespeichert` | `nicht_bestaetigt` | «gespeicherte Meldung – seit Bridge-Start nicht bestätigt» |
| 4 | Eintrag `quelle = live`, aber `folge` < `online_folge` | `nicht_bestaetigt` | «seit Bridge-Start nicht bestätigt» |
| 5 | sonst | `null` (bestätigt) | – |

**Bestätigt** ist ein Wert also genau dann, wenn der Monitor verbunden ist, die Bridge `online` ist und der Wert
live (`retain = 0`) **nach** der letzten Online-Meldung der Bridge empfangen wurde – in der aktuellen Verbindung,
da die Ablage bei jeder Verbindung neu aufgebaut wird.

Abgedeckte Abläufe:

| Ablauf | Ergebnis |
|---|---|
| Monitor startet, Bridge läuft | gespeichertes `online` und gespeicherte Werte → `nicht_bestaetigt`; nächste Live-Meldung → bestätigt |
| Monitor verbindet sich nach einer Trennung neu | Ablage geleert, Broker stellt erneut zu → wie Start: alle Werte `nicht_bestaetigt` |
| Erneute Zustellung gespeicherter Meldungen in derselben Verbindung | Werte werden `gespeichert` → `nicht_bestaetigt` |
| Bridge beendet (Meldung `offline` oder Last Will) | alle Werte `bridge_offline` |
| Bridge startet neu, Monitor bleibt verbunden | Live-`online` setzt `online_folge`; ältere Live-Werte → `nicht_bestaetigt`; neue Telegramme → bestätigt |
| Live-Statusmeldung trifft nach dem Abonnieren vor dem gespeicherten `online` ein | `folge` < `online_folge` → `nicht_bestaetigt` (vorsichtig) bis zur nächsten Meldung |
| Monitor getrennt | alle Werte `keine_verbindung`, Werte bleiben sichtbar |

Keine zeitliche Alterung (kein «älter als x Minuten»): Aktorzustände ändern sich selten, ein alter Wert ist nicht
automatisch falsch; die Bestätigung hängt nur am Bridge-Lauf.

### 2.5 Leere Nutzlast und Löschmeldungen [E P2] [O T-3]

Regel: **Eine Statusmeldung mit leerer Nutzlast entfernt den Eintrag des Topics aus der Ablage – unabhängig vom
Retain-Kennzeichen.** Der Zähler `leer` des Teams steigt um 1. Für `…/bridge/status` gilt dasselbe: der Bridge-Status
wird «unbekannt».

Begründung:

- Leer und retained veröffentlicht heisst nach MQTT «kein gespeicherter Wert»; ein neuer Abonnent sähe danach für
  das Topic nichts. Mit der Regel zeigt die Ablage dasselbe wie nach einem Neustart der Anwendung (deterministisch).
- Weil Löschmeldung und gewöhnliche leere Meldung beim Empfänger gleich aussehen (beide `retain = 0`), wird **keine**
  Unterscheidung behauptet: die Oberfläche zeigt «kein Wert», nicht «gelöscht». Der Zähler `leer` zeigt in der
  Kopfzeile, dass leere Meldungen empfangen wurden.
- Eine leere Meldung mit `retain = 1` (nur bei einem nicht regelkonformen Broker) wird gleich behandelt.
- Eine leere Meldung für ein Topic ohne Eintrag erzeugt keinen Eintrag (belegt keinen Platz) und zählt nur `leer`.

Grenze (dokumentiert, R-10): Wurde eine leere Meldung **nicht** retained veröffentlicht, hält der Broker den alten
Wert weiter. Die Ablage zeigt dann «kein Wert», bis eine neue Meldung eintrifft; spätestens nach der nächsten
Verbindung erscheint der Brokerwert wieder als gespeicherte Meldung. Der Ringpuffer des Reiters «MQTT-Monitor» zeigt
die leere Meldung unverändert (`payload_art = leer`).

### 2.6 Grenze von 500 Topics je Team mit geschützten Plätzen [E P3] [O T-1]

**Problem:** Mit einer reinen Aufnahme «wer zuerst kommt» könnten unbekannte Topics alle 500 Plätze eines Teams
belegen; später eintreffende Zustände bekannter meldender Zuordnungen würden verworfen.

**Lösung:** Der Monitor kennt je Team die Menge `B` der **bekannten** relativen Topics (meldende Zuordnungen des
Team-Mappings, 2.7). Die 500 Plätze eines Teams werden aufgeteilt:

| Bereich | Plätze | Aufnahme |
|---|---|---|
| bekannte Topics | `nB` = Anzahl Topics in `B` (höchstens 500 nach O8; R-T2: ein Topic je meldender Zuordnung) | **immer**; ein Platz je bekanntem Topic ist reserviert, auch wenn noch keine Meldung kam |
| unbekannte Topics | `K = 500 − nB` | solange weniger als `K` unbekannte Einträge vorhanden sind; danach werden Meldungen **neuer** unbekannter Topics verworfen und in `verworfen` gezählt; vorhandene unbekannte Einträge werden weiter aktualisiert |

- **Gesamtgrenze:** bekannte Einträge ≤ `nB` und unbekannte Einträge ≤ `K` ⇒ höchstens 500 Einträge je Team.
- **Schutz:** Ein bekanntes Topic findet immer Platz, gleich wie viele unbekannte Topics vorher eintrafen.
- **Anzeige:** Unbekannte Topics bleiben bis zu `K` Einträgen sichtbar (typisch ≥ 450, da Team-Mappings meist
  wenige Dutzend Zuordnungen haben). Hat ein Team-Mapping 500 meldende Zuordnungen, ist `K = 0`: unbekannte Topics
  werden nur gezählt.
- **Deterministisch:** Aufnahme in Empfangsreihenfolge (`aufnahme`); keine Verdrängung bei der Aufnahme.
- **Änderung des Team-Mappings** (neue Menge `B'`): Alle Einträge des Teams werden neu eingeteilt (`bekannt` neu
  gesetzt). Übersteigen die unbekannten Einträge danach `K' = 500 − nB'`, werden die **zuletzt aufgenommenen**
  unbekannten Einträge (höchste Nummer `aufnahme`) entfernt, bis `K'` erreicht ist, und in `verdraengt` gezählt. So
  bleibt die Regel «wer zuerst aufgenommen wurde, bleibt» auch beim Abgleich erhalten.
- **Nachvollziehbarkeit:** Zähler je Team `verworfen` (Meldungen), `verdraengt` (Einträge), `leer` (Meldungen); in
  der API und in der Kopfzeile sichtbar, sobald grösser als 0. Die Zähler zählen Meldungen bzw. Einträge, nicht
  verschiedene Topics (keine zusätzliche Liste verworfener Topics, damit der Speicher begrenzt bleibt).
- **Vor dem ersten Abgleich** (z. B. Datenbank beim Start nicht lesbar) ist `B` leer und `K = 500`. Beim ersten
  erfolgreichen Abgleich werden die Einträge neu eingeteilt; bekannte Topics sind ab dann geschützt.
- Der Bridge-Status (`…/bridge/status`) liegt in `_bridge` und belegt keinen der 500 Plätze.

### 2.7 Abgleich Team-Mapping → Monitor [V] [O T-9]

Der Monitor bleibt ohne Datenbankzugriff (Paho-Thread, SQLite-Verbindungen sind thread-gebunden). Die API teilt ihm
die bekannten Topics mit:

- **Neue Monitor-Methode** `bekannte_topics_setzen(zuordnung)` mit `zuordnung` = {Team → Menge relativer Topics} für
  alle zehn Teams (vollständiger Ersatz, nicht inkrementell). Unter `_sperre`: Menge übernehmen, Einträge neu
  einteilen, ggf. verdrängen (2.6). Kein Netzzugriff. Prüft die Eingabe (Teams 1–10, Text-Topics, höchstens 500 je
  Team) und lehnt Ungültiges ab, ohne den bisherigen Stand zu ändern.
- **Neue API-Hilfsmethode** `DozentenApi._bekannte_topics_abgleichen()`: liest für alle zehn Teams das Team-Mapping
  und bildet je Team die Menge der Topics mit Richtung `knx_zu_mqtt` oder `bidirektional` (aktive **und** inaktive
  Zuordnungen, T-5; sie erscheinen in der Tabelle und brauchen ihren Platz). Teams ohne Mapping → leere Menge.
  Ein Lesefehler wird protokolliert; der Monitor behält dann den bisherigen Stand.
- **Zeitpunkte des Abgleichs:**
  1. beim Start in `app.vorbereiten` **vor** `api._monitor_aktualisieren()` – damit gilt der Schutz schon für die
     gespeicherten Meldungen der ersten Verbindung;
  2. nach jedem **erfolgreichen** Aufruf einer Mapping-ändernden Methode (1.4: `team_mapping_speichern`,
     `team_mapping_loeschen`, `vorlage_zuweisen`, `vorlage_uebernehmen`, `auf_vorlage_zuruecksetzen`,
     `import_uebernehmen`); die Ergebnisantwort dieser Methoden bleibt unverändert; ein Fehler beim Abgleich wird nur
     protokolliert;
  3. als Absicherung in `zustaende_abrufen(team)`: Weicht die Menge des gewählten Teams aus dem soeben gelesenen
     Mapping vom Stand im Monitor ab, wird sie für dieses Team nachgeführt (Monitor-Methode
     `bekannte_topics_setzen` mit allen Teams, die übrigen unverändert aus `bekannte_topics()`).
- **Kosten:** zehn kleine SQLite-Abfragen pro Abgleich, nur beim Start und nach Mapping-Änderungen; im Sekundentakt
  nur der Vergleich einer Menge.
- **Auswirkungen auf die bestehende Architektur:** `monitor.py` erhält eine Setz- und eine Lesemethode und kennt
  weiterhin weder Datenbank noch Mapping-Format; `api.py` erhält den Abgleich und einen Aufruf in den sechs
  Mapping-ändernden Methoden (Hülle um den bestehenden Aufruf, keine Änderung der Mapping-Logik); `app.py`
  (Startreihenfolge) eine Zeile; `mappings.py` und die Datenbank bleiben unverändert. Der Reiter «MQTT-Monitor» ist
  nicht betroffen.

### 2.8 Unbekannte Topics [V]

Ein Status-Topic ist **unbekannt**, wenn das Team-Mapping der Datenbank dazu keine meldende Zuordnung enthält
(kein Mapping, Topic fehlt oder nur sendende Zuordnung `mqtt_zu_knx`). Unbekannte Topics werden in einer eigenen
Tabelle angezeigt, mit Hinweis auf die Ursache. Grund: Die Bridge arbeitet mit einer manuell übergebenen Datei
(E4), die vom Team-Mapping der Datenbank abweichen kann.

## 3. API (B3)

### 3.1 Neue Monitor-Methoden [V]

| Methode | Thread | Inhalt |
|---|---|---|
| `zustaende(team)` | API, nur lesend | **eine** Momentaufnahme unter **einer** Sperrnahme: `monitor` (`zustand`, `basis`, `abonniert`, `sitzung`, `verbunden`), `team` (Kopie aller Einträge des Teams, Bridge-Eintrag, Zähler) und `teams` (für alle zehn Teams: Bridge-Status, Quelle, `online_folge` gesetzt ja/nein, Anzahl bekannter und unbekannter Einträge, Zähler) |
| `bekannte_topics()` | API, nur lesend | Kopie der bekannten Topics je Team (für den Abgleich 2.7, Punkt 3) |
| `bekannte_topics_setzen(zuordnung)` | API | 2.7 |

**Übersicht aller Teams (P4):**

- Die Übersicht kommt aus derselben Momentaufnahme wie die Teamdetails (gleiche Sperrnahme): Teamliste und
  Detailansicht widersprechen sich nie (z. B. Bridge «online» in der Auswahl, «offline» im Kopf).
- **Effizient:** Die Übersicht kopiert je Team nur den Bridge-Eintrag (wenige Felder) und liest die Anzahl der
  Einträge (`len` der Wörterbücher, bzw. zwei laufend nachgeführte Zähler); die Einträge selbst werden nur für das
  gewählte Team kopiert (höchstens 500). Aufwand je Abruf O(10 + Einträge des Teams), unabhängig von der Anzahl
  Meldungen.
- **Thread-sicher:** Schreiben nur im Paho-Thread (`_nachricht`, `_verbunden`) und in `bekannte_topics_setzen`,
  Lesen nur über Kopien, alles unter `_sperre`; die Sperre wird nur für das Kopieren gehalten (keine
  Datenbankabfrage, kein Netzzugriff, keine Berechnung von `veraltet` unter der Sperre).
- Keine zweite MQTT-Verbindung, kein zusätzliches Abonnement: Die Status aller Teams kommen aus dem bestehenden
  Abonnement `<basis>/+/#`.

### 3.2 Neue API-Methode [V]

`DozentenApi.zustaende_abrufen(team)` – Abfrage im Sekundentakt (E6), Antwort nach E11. Ablauf: Momentaufnahme
des Monitors → Team-Mapping und Teamnamen lesen (ausserhalb der Sperre) → Abgleich 2.7 Punkt 3 → `veraltet`
berechnen (2.4) → Antwort.

| Teil der Antwort `daten` | Inhalt |
|---|---|
| `team`, `teamname` | gewähltes Team |
| `teams` | Liste 1–10 mit `nummer`, `name`, `bridge` (`online`/`offline`/`unbekannt`), `bridge_quelle` (`live`/`gespeichert`/`null`), `bekannt` und `unbekannt` (Anzahl Einträge), `hinweis` (`true`, wenn ein Zähler > 0) – für die Teamauswahl |
| `monitor` | `zustand`, `basis`, `abonniert`, `verbunden` (bool) |
| `bridge` | `status` (`online`/`offline`/anderer Text/`unbekannt`), `quelle`, `zeit`, `zeit_ms` oder `null` |
| `mapping` | `name`, `version` oder `null` (kein Mapping) |
| `zuordnungen` | alle **meldenden** Zuordnungen des Team-Mappings in Mapping-Reihenfolge: `bezeichnung`, `topic`, `gruppenadresse`, `dpt`, `richtung`, `aktiv`, `zustand` (`wert`, `payload_art`, `gekuerzt`, `quelle`, `zeit`, `zeit_ms`, `anzahl`) oder `null` = «kein Wert» (noch keine Meldung oder durch eine leere Meldung entfernt), `veraltet` (`null`, `keine_verbindung`, `bridge_offline`, `nicht_bestaetigt`; bei `zustand = null` immer `null`) |
| `unbekannt` | Einträge ohne meldende Zuordnung, nach Topic sortiert: `topic`, `grund` (`kein_mapping`, `nicht_im_mapping`, `nur_sendend`), Zustandsfelder wie oben, `veraltet` |
| `zaehler` | `verworfen`, `verdraengt`, `leer` des Teams; `plaetze_unbekannt` (= `K`) |

- **Teamzuordnung:** ausschliesslich über `topics.zerlege` (Team aus dem Topic); die Teamauswahl filtert.
- **Bezeichnungen:** Abgleich relatives Topic der Meldung = `topic` einer Zuordnung mit Richtung `knx_zu_mqtt`
  oder `bidirektional` [O] T-5; inaktive meldende Zuordnungen werden mit Kennzeichen «inaktiv» aufgeführt.
- **`grund`** wird aus dem in diesem Abruf gelesenen Mapping bestimmt; das Kennzeichen `bekannt` des Monitors
  steuert nur die Platzvergabe. Bei einer kurzzeitigen Abweichung (Abgleich gerade nachgeführt) gilt das gelesene
  Mapping für die Anzeige.
- **Zeitstempel:** `zeit` als lokaler Text (wie im Monitor), `zeit_ms` für die Anzeige des Alters in der
  Oberfläche (gleicher Rechner); die Reihenfolge für die Bestätigung kommt aus `folge` (wird nicht ausgeliefert).
- **Fehler und fehlende Daten:**
  - Team nicht 1–10 oder falscher Typ → `ok: false`, Eingabefehler (wie übrige API).
  - Monitor nicht vorhanden → `ok: false`, `nicht_verfuegbar` (wie `monitor_abrufen`).
  - Kein gültiger Broker / Monitor aus → `ok: true`, `monitor.zustand = "aus"`, leere Listen, `teams` mit Bridge
    «unbekannt»; die Oberfläche zeigt einen Hinweis.
  - Kein Team-Mapping → `ok: true`, `mapping: null`, alle Zustände unter `unbekannt` mit `grund = kein_mapping`.
  - Datenbankfehler beim Lesen des Mappings oder der Teamnamen → `ok: true` mit `mapping_fehler` (Text), Teamnamen
    als «Team n», alle Zustände unter `unbekannt`; die Zustände bleiben sichtbar; kein Abgleich in diesem Abruf.
  - Unerwartete Ausnahme → wie bisher `_aufruf` (Log, feste Meldung).
- Lesen des Team-Mappings und der Teamnamen bei jedem Abruf (zwei SQLite-Abfragen pro Sekunde) – genügend schnell,
  keine Zwischenspeicherung nötig.
- Keine sendende Methode; die API erhält keine Möglichkeit, MQTT-Nachrichten zu veröffentlichen (D-5).

## 4. Oberfläche (B4) [V]

### 4.1 Aufbau

```
[Mappings] [Simulatoren] [MQTT-Monitor] [Zustände]                         [Aktualisieren]
───────────────────────────────────────────────────────────────────────────────────────────
Zustände der KNX-Aktoren          Team: [ Team 3 – Bridge online  ▼ ]
Bridge: ● online (gespeicherte Meldung) · Team-Mapping «Licht EG» v4 · Monitor verbunden (Basis …)
Hinweis: Nur Anzeige. Bestätigt sind nur Werte, die nach dem letzten Bridge-Start live gemeldet wurden.

Bezeichnung      Gruppenadresse  DPT    Wert   Empfangen  Quelle               Hinweis
Büro Status      1/1/1           1.001  ON     14:05:31   live
Flur Status      1/1/2           1.001  OFF    14:02:10   gespeicherte Meldung seit Bridge-Start nicht bestätigt
Dimmer Status    1/4/1           5.001  –      –          –                    kein Wert

Nicht im Team-Mapping (2)
Topic                              Wert   Empfangen  Quelle       Grund
Beleuchtung/Keller/status          ON     14:01:55   gespeichert  nicht im Team-Mapping
3 Meldungen unbekannter Topics verworfen (Platz für unbekannte Topics: 450)
```

### 4.2 Regeln

- Neuer Reiter «Zustände» (`reiter-zustaende`, Bereich `bereich-zustaende`), zuerst deaktiviert und nach
  `pywebviewready` aktiv (wie die übrigen Reiter).
- **Teamauswahl:** `<select>` mit Team 1–10 (Name und Bridge-Status als Text aus `teams`); Standard Team 1; die
  Auswahl gilt bis zum Schliessen der Anwendung [O] T-6.
- **Kopfzeile:** Bridge-Status mit Symbol **und** Text (●/○, «online», «offline», «unbekannt», jeweils mit Quelle
  «live» bzw. «gespeicherte Meldung»), Team-Mapping (Name, Version oder «kein Team-Mapping»), Monitorverbindung;
  Zähler `verworfen`, `verdraengt`, `leer` als Text, sobald grösser als 0.
- **Tabelle Zuordnungen:** Bezeichnung, Gruppenadresse, DPT, Wert, Empfangen (Uhrzeit), Quelle (`live` bzw.
  `gespeicherte Meldung`), Hinweis. Inaktive Zuordnungen mit Text «inaktiv». Ohne Zustand: «kein Wert».
- **Veraltete Werte:** Zeile grau mit Text nach 2.4 («keine Verbindung zum Broker», «veraltet – Bridge nicht
  online», «seit Bridge-Start nicht bestätigt»); nie nur über die Farbe.
- **Tabelle «Nicht im Team-Mapping»:** nur sichtbar, wenn Einträge vorhanden sind; Topic, Wert, Empfangen, Quelle,
  Grund.
- **Keine** Schaltflächen ausser der Teamauswahl; keine Eingabefelder; keine Sendefunktion (D-5).
- Abfrage im Sekundentakt nur, solange der Reiter sichtbar ist (`setTimeout`-Kette, nie zwei Abfragen
  gleichzeitig, wie `monitor.js`); Anzeige ausschliesslich mit `textContent`.
- Breite: Tabelle in `.tabelle-huelle` (waagrechtes Scrollen bei Bedarf); Werte und Topics umbrechen; geeignet für
  die kleinste Fenstergrösse 1024 × 700.

### 4.3 Betroffene Dateien

| Datei | Änderung |
|---|---|
| `src/dozent/monitor.py` | Zustandsablage, Leeren bei Verbindung, `zustaende`, `bekannte_topics`, `bekannte_topics_setzen` |
| `src/dozent/api.py` | `zustaende_abrufen`, `_bekannte_topics_abgleichen`, Abgleich nach den sechs Mapping-ändernden Methoden |
| `src/dozent/app.py` | eine Zeile: Abgleich vor `api._monitor_aktualisieren()` |
| `src/web/index.html` | Reiter-Knopf, Bereich `bereich-zustaende`, `<script src="zustaende.js" defer>` |
| `src/web/zustaende.js` | **neu**: Abfrage, Teamauswahl, Darstellung |
| `src/web/simulatoren.js` | eine Zeile in der Reiter-Umschaltung (`bereichZeigen("zustaende")`) – Datei aus AP5.2 |
| `src/web/style.css` | Regeln für den neuen Bereich (Sichtbarkeit über `body[data-bereich="zustaende"]`, veraltete Zeilen) |
| `src/web/app.js` | voraussichtlich **keine** Änderung |

## 5. Testkonzept (B5) [V]

### 5.1 Automatisierte Tests (neue Datei `tests/dozent/test_ap8_zustaende.py`)

Ohne Broker, ohne KNX; Nachrichten und Rückrufe (`on_connect`, `on_disconnect`) über den Fake-Client des Monitors
(wie `test_ap5_3_monitor.py`). Jede Nachricht mit ausdrücklichem `retain`-Kennzeichen.

| Nr. | Fall | Prüfung |
|---|---|---|
| Z1 | Zustandsablage | `…/status` eines Teams → Eintrag mit Wert, Zeit, QoS, `folge`; zweite Meldung ersetzt (`anzahl` 2, höhere `folge`) |
| Z2 | nur Bridge-Status | Simulator-Topics, `…/set`, sonstige und fremde Topics landen **nicht** in der Ablage, aber weiterhin im Ringpuffer; Ringpuffer-Einträge und Zähler identisch mit einem Lauf ohne Zustandsauswertung |
| Z3 | retained / live (P1) | `retain=1` → `gespeichert`; `retain=0` → `live`; live bestätigter Wert, danach gleicher Wert mit `retain=1` → Eintrag `gespeichert`, nicht mehr bestätigt |
| Z4 | Bridge online/offline | `…/bridge/status` → Status, Quelle, `online_folge` (live und gespeichert); Simulator-Online-Status wird ignoriert |
| Z5 | Bestätigungsregeln (P1) | Tabelle 2.4 vollständig: Monitor getrennt → `keine_verbindung`; Bridge offline/unbekannt → `bridge_offline`; gespeichert → `nicht_bestaetigt`; live vor `online` → `nicht_bestaetigt`; live nach gespeichertem `online` → bestätigt; Bridge-Neustart (live `offline`, live `online`) → alter Live-Wert `nicht_bestaetigt`, neuer bestätigt; gleiche Millisekunde (Uhr fest) → Reihenfolge über `folge` korrekt |
| Z5a | Wiederverbindung (P1) | bestätigter Wert; `on_disconnect` → `keine_verbindung`, Wert sichtbar; `on_connect` → Ablage aller Teams leer, Zähler und bekannte Topics erhalten; erneute Zustellung (`retain=1`) von `online` und Wert → `nicht_bestaetigt`; nächste Live-Meldung → bestätigt; während der Trennung «gelöschter» Wert wird nach der Wiederverbindung nicht mehr angezeigt |
| Z5b | Leere Nutzlast (P2) | Eintrag vorhanden: leer mit `retain=0` → Eintrag entfernt, `leer` + 1; leer mit `retain=1` → ebenso; leer ohne Eintrag → kein Eintrag, `leer` + 1, kein Platz belegt; leeres `…/bridge/status` → Bridge «unbekannt»; Ringpuffer zeigt die leeren Meldungen unverändert (`payload_art = leer`); anschliessende Meldung mit Wert → neuer Eintrag |
| Z6 | unbekannte Topics | kein Mapping → `kein_mapping`; Topic fehlt → `nicht_im_mapping`; nur sendende Zuordnung → `nur_sendend` |
| Z7 | abweichendes Mapping | Mapping geändert (Topic umbenannt) → Zustand wandert von `zuordnungen` nach `unbekannt`; inaktive meldende Zuordnung mit Kennzeichen |
| Z8 | Begrenzung und Schutz (P3) | Team mit 10 bekannten Topics: 490 unbekannte Topics angenommen, das 491. verworfen (`verworfen` + 1, je weitere Meldung + 1); danach alle 10 bekannten Topics angenommen (Summe 500); vorhandene unbekannte weiter aktualisiert; andere Teams unbeeinflusst; Team mit 500 bekannten Topics → `K = 0`, unbekannte nur gezählt |
| Z8a | Mapping-Abgleich (P3) | `bekannte_topics_setzen`: Neueinteilung (unbekannt ↔ bekannt); Verkleinerung von `K` → zuletzt aufgenommene unbekannte Einträge verdrängt, `verdraengt` gezählt, Gesamtzahl ≤ 500; ungültige Eingabe (Team 11, > 500 Topics, kein Text) → abgelehnt, Stand unverändert; Sitzungswechsel lässt bekannte Topics bestehen |
| Z8b | Abgleich in der API (P3) | nach `team_mapping_speichern`, `team_mapping_loeschen`, `vorlage_zuweisen`, `vorlage_uebernehmen`, `auf_vorlage_zuruecksetzen`, `import_uebernehmen` hat der Monitor die neue Menge; fehlgeschlagener Aufruf → kein Abgleich; Fehler beim Abgleich ändert die Antwort der Mapping-Methode nicht; Startreihenfolge in `app.vorbereiten` (Abgleich vor Monitorstart); Absicherung in `zustaende_abrufen` führt Abweichung nach |
| Z9 | Sitzungen | Broker-/Basiswechsel und `stoppen()` leeren Ablage und Zähler; Rückrufe alter Sitzungen verändern sie nicht |
| Z10 | Teamtrennung | Meldungen von Team 3 erscheinen nur bei Team 3 |
| Z11 | Nebenläufigkeit | Paho-Thread schreibt (1000 Meldungen, dazwischen `on_connect`), API-Threads rufen parallel `zustaende` und `bekannte_topics_setzen` auf → keine Ausnahme, jede Kopie in sich konsistent (Übersicht und Details gleicher Stand), Grenze nie überschritten |
| Z11a | Übersicht aller Teams (P4) | `zustaende(t)` liefert immer zehn Teams; Bridge-Status von Team 7 sichtbar, während Team 3 gewählt ist; Übersicht und Detail aus derselben Momentaufnahme; Monitor aus → alle «unbekannt» |
| Z12 | API | `zustaende_abrufen` E11-Struktur inkl. `teams`, `zaehler`; Team 0/11/`"1"`/`True`/`None` → Eingabefehler; Monitor fehlt → `nicht_verfuegbar`; Monitor aus → Hinweis, leere Listen; Mapping-Fehler → `mapping_fehler` |
| Z13 | nur lesend | Monitor-Modul weiterhin ohne `publish`; `zustaende.js` ruft nur `zustaende_abrufen` auf (statischer Test wie AP5.3) |
| Z14 | Oberfläche statisch | Reiter und Bereich vorhanden; Skript eingebunden; keine Inline-Skripte; in `zustaende.js` kein `innerHTML`/`eval`/`document.write`; Abfrage 1000 ms als `setTimeout`-Kette |

### 5.2 GUI-Selbsttest (Ergänzung `tests/dozent/gui_selbsttest.py`)

Neue Fälle mit eigener Kennung **GZ1 …** (keine Kollision mit G1–G60, GU…), Monitor mit Fake-Client über
`app.vorbereiten(..., monitor=…)`, Nachrichten werden im Prozess eingespeist:

| Nr. | Fall |
|---|---|
| GZ1 | Reiter «Zustände» nach dem Laden aktiv; Umschalten zwischen allen vier Reitern; andere Bereiche unverändert |
| GZ2 | Teamauswahl: Team 3 zeigt nur Zustände von Team 3; Bezeichnung, GA, DPT aus dem Team-Mapping; Auswahlliste zeigt den Bridge-Status aller Teams |
| GZ3 | gespeichert («nicht bestätigt») → live (bestätigt) → veraltet (Bridge offline) → keine Verbindung als Text sichtbar |
| GZ4 | Tabelle «Nicht im Team-Mapping» erscheint nur bei Bedarf; Zähler «verworfen» bzw. «leer» als Text |
| GZ5 | HTML-artige Topics und Werte (`<img …>`) als Text, kein Element im DOM |
| GZ6 | keine Abfrage, solange der Reiter nicht sichtbar ist; keine Schaltflächen ausser der Teamauswahl |

### 5.3 Regression

Je **zwei Läufe**: Grundlagen, Bridge, Bridge-GUI, Dozenten (inkl. `test_ap5_3_monitor.py`, `test_api.py` und
AP6-Tests), Simulator; GUI-Selbsttest (bestehende 97 Fälle + GZ); `pip check`; Prüfsummen der Originale, der
ETS-Datei und `bewertung/`. Bestehende Tests werden nicht geändert; erweist sich eine Änderung als nötig, wird sie
vorher zur Freigabe vorgelegt.

### 5.4 Realtest (D-6)

KNX Virtual läuft während des ganzen Realtests mit dem ETS-Testprojekt. Lokaler Mosquitto nur auf
`127.0.0.1:1883` (temporäre Konfiguration wie AP5.2/AP5.3, ohne Persistenz), **eine** Bridge Team 1 mit dem
Testprofil (eigener temporärer Teamordner, `--einrichten`), Dozenten-Anwendung mit Test-Datenbank; Team-Mapping 1 =
Testprofil (Import).

| Nr. | Schritt | Erwartet |
|---|---|---|
| R1 | Dozenten-Anwendung, Reiter «Zustände», Team 1, Bridge nicht gestartet | Bridge «unbekannt», meldende Zuordnungen «kein Wert» |
| R2 | Bridge starten | Bridge «online» (live) innerhalb ≤ 2 s; Auswahlliste zeigt Team 1 online, übrige Teams unbekannt |
| R3 | In KNX Virtual «Büro» schalten | Zustand erscheint als `live`, bestätigt, innerhalb ≤ 2 s; zweite Schaltung aktualisiert |
| R4 | Dozenten-Anwendung schliessen und neu starten (Bridge läuft weiter) | Bridge «online (gespeicherte Meldung)»; Wert «gespeicherte Meldung – seit Bridge-Start nicht bestätigt»; nach erneuter Schaltung `live`, bestätigt |
| R5 | Mosquitto beenden und nach ≈ 10 s wieder starten (Bridge und Anwendung laufen) | während der Trennung «keine Verbindung zum Broker», Werte sichtbar; nach der Wiederverbindung beider Clients: Werte ohne Persistenz «kein Wert» bzw. nach der nächsten Schaltung `live`; keine bestätigten Werte aus der Zeit vor der Trennung |
| R6 | Bridge beenden | Bridge «offline», alle Werte «veraltet – Bridge nicht online» |
| R7 | Bridge wieder starten | «online»; bestehende Werte «seit Bridge-Start nicht bestätigt», nach neuer Schaltung `live`, bestätigt |
| R8 | Hilfsskript (nur lokaler Broker): leere retained Meldung auf ein Status-Topic von Team 1 | Eintrag entfernt, «kein Wert», Zähler «leer» 1; MQTT-Monitor zeigt die leere Meldung |
| R9 | Hilfsskript: Testnachricht auf ein Status-Topic ausserhalb des Mappings, Team 2 | erscheint nur bei Team 2 unter «Nicht im Team-Mapping» |
| R10 | MQTT-Monitor parallel | Nachrichtenstrom unverändert sichtbar |
| R11 | Aufräumen | retained Test-Topics gelöscht, Broker beendet, keine Prozesse übrig, Sperrdateien frei |

Die Grenze von 500 Topics und weitere Teams werden nur offline mit kontrollierten Fake-Nachrichten geprüft (5.1,
5.2); gleichzeitige Bridges sind Teil von AP9 (G1-Einschränkung aus AP7.7).

## 6. Risiken und Grenzen (B6)

| Nr. | Risiko / Grenze | Massnahme |
|---|---|---|
| R-1 | **Bridge-Konfiguration ≠ Datenbank-Mapping** (manuelle Übergabe, E4) | Abgleich nur über das Topic; Abweichungen erscheinen unter «Nicht im Team-Mapping» bzw. als «kein Wert»; Hinweis in der Bedienungsanleitung |
| R-2 | **Veraltete gespeicherte Werte**: der Broker hält den letzten Wert auch nach dem Bridge-Ende; ursprünglicher Zeitpunkt unbekannt | gespeicherte Meldungen gelten nie als bestätigt (2.3, 2.4) |
| R-3 | **KNX-Schaltungen ohne laufende Bridge** werden nicht gemeldet; die Bridge fragt Zustände beim Start nicht ab | als Grenze dokumentiert; «seit Bridge-Start nicht bestätigt» bleibt stehen, bis ein Telegramm eintrifft; Zustandsabfrage beim Start wäre eine Bridge-Änderung (nicht AP8) |
| R-4 | **Einzelinstanz und Verbindungsmanagement**: eine Dozenten-Anwendung pro Rechner; zwei Anwendungen mit derselben Basis auf verschiedenen Rechnern trennen sich gegenseitig (gleiche Client-ID, AP5.3) | keine Änderung; Anzeige des Monitorzustands im Reiter; häufige Wiederverbindungen zeigen sich als «nicht bestätigt» |
| R-5 | **Änderung am abgeschlossenen Monitor (AP5.3)** | nur Ergänzungen in `_nachricht()` und `_verbunden()` sowie neue Methoden; AP5.3-Tests unverändert grün; Fehler in der Zustandsauswertung beeinträchtigen den Ringpuffer nicht (eigener `try`-Block, Z2) |
| R-6 | **Vierter Reiter**: Kopfzeile breiter; Auswirkungen auf DPI und Fenstergrösse (S4) | kurze Reiterbeschriftung; Prüfung bei 1024 × 700 im Selbsttest; vollständige DPI-Prüfung in S4/OP-1 |
| R-7 | **Keine Speicherung** über einen Neustart: nach dem Start nur gespeicherte Meldungen des Brokers | gewollt (Entscheid); Hinweis in der Oberfläche |
| R-8 | Viele Meldungen (z. B. Dimmwerte) belasten Paho-Thread und Sperre | konstante Kosten pro Meldung (Wörterbuch), Grenze 500 Topics je Team; Nebenläufigkeitstest Z11 |
| R-9 | Lokaler Broker für den Realtest: nie `test.mosquitto.org` | Testaufbau 5.4 |
| R-10 | **Leere Live-Meldung ohne Löschung** (nicht retained veröffentlicht) ist vom Empfänger nicht von einer Löschmeldung zu unterscheiden | Eintrag wird entfernt («kein Wert», Zähler «leer»); spätestens nach der nächsten Verbindung erscheint ein noch gespeicherter Brokerwert wieder (2.5) |
| R-11 | **Mapping-Abgleich verpasst** (z. B. künftige neue Mapping-Methode ohne Abgleich) | Absicherung in `zustaende_abrufen` für das gewählte Team; Test Z8b listet die Mapping-ändernden Methoden; bis zum Abgleich gilt nur die Platzvergabe als ungeschützt, die Anzeige nutzt immer das gelesene Mapping |
| R-12 | **Kurzes Leerbild nach Wiederverbindung**: zwischen Leeren und erneuter Zustellung ist die Ablage einige Millisekunden leer | bei Abfrage im Sekundentakt kaum sichtbar; bewusst gewählt, damit keine während der Trennung gelöschten Werte stehen bleiben |
| R-13 | **Reihenfolge der erneuten Zustellung** bestimmt der Broker; bei vollem Bereich für unbekannte Topics kann die Auswahl der angezeigten unbekannten Topics nach einer Wiederverbindung wechseln | bekannte Topics sind unabhängig davon geschützt; Zähler `verworfen` zeigt den Überlauf |

## 7. Etappenplanung (B7) [V]

Jede Etappe einzeln prüfbar; nach jeder Etappe Zwischenbericht. Ob die nächste Etappe ohne erneute Rückfrage folgt,
legt der Auftraggeber mit der Konzeptfreigabe fest.

| Etappe | Arbeitsschritte | Voraussetzung | Dateien | Ergebnis / Nachweis | Aufwand (AT) |
|---|---|---|---|---|---:|
| **8.1 Zustandsablage** | Ablage, Leeren bei Verbindung, Bestätigungsdaten (`folge`, `online_folge`), leere Nutzlast, Grenze mit geschützten Plätzen, `bekannte_topics(_setzen)`, `zustaende()` mit Übersicht; Sitzungen | Konzeptfreigabe | `src/dozent/monitor.py`; neu `tests/dozent/test_ap8_zustaende.py` | Z1–Z5b, Z8, Z8a, Z9–Z11a grün; `test_ap5_3_monitor.py` unverändert grün (2 Läufe) | 0,40 |
| **8.2 API** | `zustaende_abrufen(team)`; Berechnung `veraltet`; Abgleich Mapping → Monitor (Start, sechs Methoden, Absicherung); Fehlerfälle | 8.1 | `src/dozent/api.py`, `src/dozent/app.py` (1 Zeile); Tests ergänzt | Z6, Z7, Z8b, Z12, Z13 grün; `test_api.py` und AP6-Tests unverändert grün | 0,30 |
| **8.3 Oberfläche** | Reiter, Bereich, `zustaende.js`, CSS; Selbsttestfälle GZ1–GZ6 | 8.2 | `index.html`, neu `zustaende.js`, `simulatoren.js` (1 Zeile), `style.css`; `gui_selbsttest.py` (nur Ergänzungen) | Z14 grün; Selbsttest 97 + 6 Fälle grün (2 Läufe) | 0,45 |
| **8.4 Regression und Realtest** | Regression aller Bereiche (2 Läufe), Realtest R1–R11 mit dem Auftraggeber (KNX Virtual läuft durchgehend) | 8.3; lokaler Mosquitto, KNX Virtual | keine Codeänderung; Hilfsskript für R8/R9 nur im Arbeitsverzeichnis des Tests | Testprotokoll, Bildschirmaufnahmen nach Freigabe | 0,35 |
| **8.5 Dokumentation** | Protokoll `AP8_aktorzustaende.md`; Kapitel «Zustände» in `docs/bedienung/dozent.md`; Nachführung Gesamtarchitektur (Kapitel 1, 2) [O] T-7 | 8.4 | Dokumentation | Protokoll mit Abnahmekriterien | 0,20 |
| | **Summe Umsetzung** | | | | **1,70** |
| | Konzept (1. und 2. Fassung) | | | | 0,35 |
| | **Summe AP8** | | | | **2,05** |

**Begründung der Abweichung** gegenüber dem Plan AP2.1 (0,5 AT): Der Plan stammt aus der Zeit vor AP5.3 und AP6
und enthielt weder Tests in zwei Läufen, GUI-Selbsttest, Realtest mit KNX Virtual noch Protokoll. Die 2. Fassung
ergänzt Bestätigungsregeln über Wiederverbindungen, die Behandlung leerer Meldungen und den Mapping-Abgleich mit
geschützten Plätzen (+0,20 AT Umsetzung, +0,10 AT Konzept). Einsparmöglichkeit: 8.5 ohne Architektur-Nachführung
(diese in AP12) → 1,95 AT.

### 7.1 Abnahmekriterien AP8 [V]

1. Der Reiter «Zustände» zeigt je Team die KNX-Aktorzustände (`…/status`) mit Bezeichnung, GA und DPT aus dem
   Team-Mapping, Wert, Empfangszeit und Quelle (live/gespeicherte Meldung).
2. Der Online-Status der Bridge wird für alle zehn Teams angezeigt (Teamauswahl) und für das gewählte Team in der
   Kopfzeile; beide stammen aus derselben Momentaufnahme.
3. Als bestätigt gilt ein Wert nur, wenn er live nach der letzten Online-Meldung der Bridge empfangen wurde, die
   Bridge online ist und der Monitor verbunden ist; gespeicherte Meldungen – auch nach einer Wiederverbindung – sind
   als «nicht bestätigt» gekennzeichnet, nicht laufende Bridges und Verbindungsunterbrüche als veraltet (Text, nicht
   nur Farbe).
4. Eine leere Statusmeldung entfernt den Wert («kein Wert»); die Anwendung behauptet keine Löschung, die MQTT nicht
   überträgt.
5. Status-Topics ohne meldende Zuordnung im Team-Mapping erscheinen gesondert mit Grund; sie können bekannte
   meldende Zuordnungen nie verdrängen; verworfene und verdrängte Topics werden gezählt.
6. Es gibt nur eine MQTT-Verbindung; die Anwendung sendet nichts; die Zustände liegen nur im Arbeitsspeicher und
   sind auf 500 Topics je Team begrenzt.
7. Der Reiter «MQTT-Monitor» und alle übrigen Funktionen bleiben unverändert (AP5.3-, AP6- und alle übrigen Tests
   unverändert grün, zwei Läufe; GUI-Selbsttest grün, zwei Läufe).
8. Neue Tests Z1–Z14 (inkl. Z5a, Z5b, Z8a, Z8b, Z11a) und GZ1–GZ6 grün, je zwei Läufe.
9. Realtest R1–R11 mit lokalem Broker, einer Bridge und KNX Virtual bestanden und dokumentiert.
10. Anzeige ausschliesslich mit `textContent`; HTML-artige Werte erscheinen als Text.
11. Originale, ETS-Datei, `src/simulator/`, `src/bridge/`, `src/common/`, `src/dozent/mappings.py` und das
    Datenbankschema unverändert; `pip check` ok; keine neuen Pakete.

## 8. Nicht im Umfang

Schalten aus der Dozenten-Anwendung; Verlauf oder Diagramme; Speicherung von Zuständen; Zustandsabfrage durch die
Bridge beim Start; Simulatorzustände im Reiter «Zustände»; Liste der einzelnen verworfenen Topics; gleichzeitiger
Mehrteamtest (AP9); OA-3; S4.

## 9. Offene technische Einzelentscheidungen [O]

| Nr. | Frage | Optionen | Empfehlung |
|---|---|---|---|
| T-1 | Begrenzung der Ablage | durch P3 festgelegt: 500 Topics je Team, geschützte Plätze für bekannte meldende Topics, Rest für unbekannte (2.6) | **wie 2.6** – zur Bestätigung |
| T-2 | Gespeicherte Meldung mit gleichem Wert | a) Eintrag behalten · b) immer ersetzen (`quelle = gespeichert`) | **b** – folgt aus P1 (gespeichert ist nie bestätigt); ersetzt die Empfehlung a der 1. Fassung |
| T-3 | Leere Nutzlast | a) Eintrag entfernen, unabhängig vom Retain-Kennzeichen, Zähler `leer` · b) als «(leer)» anzeigen · c) nur bei `retain = 1` entfernen | **a** – folgt aus P2; c wäre wirkungslos, da Löschmeldungen bei bestehenden Abonnements mit `retain = 0` ankommen |
| T-4 | Regel «veraltet» | durch P1 festgelegt: Tabelle 2.4 (keine Verbindung, Bridge nicht online, nicht bestätigt); keine zeitliche Alterung | **wie 2.4** – zur Bestätigung |
| T-5 | Abgleich mit dem Mapping | a) nur meldende Zuordnungen (`knx_zu_mqtt`, `bidirektional`), inaktive mit Kennzeichen und geschütztem Platz · b) alle Zuordnungen | **a** – nur meldende erzeugen `…/status` |
| T-6 | Teamauswahl | a) Standard Team 1, Auswahl bis zum Schliessen · b) zuletzt gewähltes Team dauerhaft speichern | **a** – keine Speicherung (passt zu «nur Arbeitsspeicher») |
| T-7 | Dokumentation in AP8 | a) Protokoll, Bedienungsanleitung und Architektur in AP8 nachführen · b) nur Protokoll, Rest in AP12 | **a** – Dokumentation bleibt mit dem Stand synchron; 0,10 AT |
| T-8 | Bildschirmaufnahmen im Realtest | a) unter `docs/arbeitspakete/nachweise/AP8/` (neuer Ordner) · b) keine | **a** – auch Material für AP12 |
| T-9 | Mapping-Abgleich (P3) | a) API teilt dem Monitor die bekannten Topics mit (Start, nach Mapping-Änderung, Absicherung im Abruf; 2.7) · b) Monitor liest selbst aus der Datenbank · c) nur beim Abruf des gewählten Teams | **a** – Monitor bleibt ohne Datenbank; b bräuchte SQLite im Paho-Thread; c schützt nicht gewählte Teams nicht |

# AP3 – Gemeinsame Grundlagenmodule

| | |
|---|---|
| **Datum** | 20.11.2026 |
| **Status** | ausgeführt; **separate Prüfung und Freigabe durch den Auftraggeber erteilt am 30.12.2026** (V-3, [Schlussabnahmeprotokoll](nachweise/Schlussabnahme_Transferarbeit.md) Abschnitt 2a): «Ich erteile die separate Freigabe für AP3.» Bemerkung des Auftraggebers: «Die Grundlagenmodule sind nachvollziehbar umgesetzt und dokumentiert. Die dokumentierten technischen Einschränkungen und die Grenzen der realen KNX-/MQTT-Nachweise bleiben ausdrücklich bestehen.» Historischer Stand vom 20.11.2026: Prüfung und Freigabe durch den Auftraggeber ausstehend. **Nachtrag 29.12.2026:** Der Auftraggeber hat die gemeinsame formelle Abnahme dieses Pakets mit AP1.1, AP2.1, AP3, AP4 und AP7.4 für die Schlussabnahme genehmigt (E-R-11; Auftrag «Etappe 5»); **vollzogen am 30.12.2026** mit der persönlichen Bestätigung des Auftraggebers für dieses Paket ([Schlussabnahmeprotokoll](nachweise/Schlussabnahme_Transferarbeit.md) Abschnitt 2). Die Gesamtschlussabnahme der Transferarbeit ist am 30.12.2026 erteilt (Schlussabnahmeprotokoll Abschnitt 8). Dokumentierte Einschränkungen und offene Nachweise bleiben bestehen |
| **Vorgänger** | AP1.4 – Technische Machbarkeitstests (freigegeben) |
| **Nachfolger** | AP4 – **nicht begonnen** (historischer Stand vom 20.11.2026; AP4 ist inzwischen umgesetzt, siehe [AP4-Protokoll](AP4_simulator.md) und README) |
| **Ergebnis** | ✅ 8 Module unter `src/common/`, **127/127 Tests bestanden** (115 ursprünglich + 3 DPT-Kompatibilität + 9 E16), `pip check` ohne Konflikte |

## Ziel und Abgrenzung

Gemeinsame technische Grundlagen für Dozenten-Anwendung, Hallenbad-Simulator und
KNX-MQTT-Bridge. Simulator und Bridge wurden **nicht** verändert; keine GUI, keine
Mapping-Oberfläche, keine EXE, keine zusätzlichen DPT, keine Paketinstallation.

## Implementierte Module

| Modul | Verantwortung | Abhängigkeiten |
|---|---|---|
| `ergebnis.py` | Einheitliches Rückgabeformat `{ok, daten}` / `{ok: false, fehler}` (E11) | – |
| `topics.py` | Topic-Aufbau, Teamnummern 1–10, Topic-Prüfung, Zerlegen empfangener Topics, Client-IDs (E2, E7, E7.1) | – |
| `mqtt_hilfe.py` | Verbinden, Abonnieren, Publizieren, sauberes Trennen; Last Will; Wiederanlauf | paho-mqtt, `topics` |
| `dpt.py` | Konvertierung der sechs DPT, Wertebereiche, Rundung, Wertübersetzung (E13) | xknx |
| `mapping.py` | Mapping-Datenmodell, Validierung, Widersprüche, Überschneidung mit eingebauten Bridge-Funktionen *(seit AP7.1 aufgehoben, siehe «Nachtrag: AP7.1 (C1–C3)»)*, Kopie für Team (E8) | `topics`, `dpt` |
| `konfiguration.py` | JSON laden, atomar speichern, neustartfeste Konfiguration (E15), Bridge-Konfiguration, lokale Pfade (E5) | `topics` |
| `import_export.py` | JSON-Import/-Export von Mappings mit Prüfung vor Übernahme (E4); aktive Bridge-Konfiguration (E15) | `mapping`, `konfiguration` |
| `datenbank.py` | SQLite der Dozenten-Anwendung: Schema, Verbindungen, Transaktionen, Vorlagen, Team-Mappings, Versionsprüfung | `mapping`, `konfiguration`, `topics`, `dpt` |

Import mit `src` im Suchpfad, z. B. `from common import topics`. Kein Modul hängt von
pywebview oder Tkinter ab; `topics`, `ergebnis`, `konfiguration` sind ohne Paho/xknx nutzbar.

## Schnittstellen

### `topics`

| Funktion | Ergebnis / Zweck |
|---|---|
| `pruefe_team(nr)` | 1–10, sonst `TopicFehler` (auch für `bool`, `str`, `float`) |
| `team_praefix(nr, basis)` | `B-TGA-23-T-a/team3` |
| `pruefe_relatives_topic(rel)` | Prüfung eines Mapping-Topics (Regeln siehe unten) |
| `set_topic(nr, rel)` / `status_topic(nr, rel)` | `…/team3/<rel>/set` bzw. `/status` (E7) |
| `simulator_praefix(nr)` / `simulator_topic(nr, pfad)` | bestehende Simulator-Topics `…/team3/hallenbad/<pfad>` (E7.1) |
| `online_topic(nr, "simulator"\|"bridge")` | `…/team3/simulator/status` bzw. `…/team3/bridge/status` |
| `abo_alle_teams()` / `abo_team(nr)` | `B-TGA-23-T-a/+/#` bzw. `…/team3/#` |
| `zerlege(topic)` | `TopicInfo(team, art, pfad)` mit `art` ∈ simulator, online, bridge_set, bridge_status, sonstiges |
| `client_id(rolle, team)` | `B-TGA-23-T-a-team3-sim`, `…-team3-bridge`, `B-TGA-23-T-a-dozent` |

**Regeln für relative Mapping-Topics:** nicht leer; kein `/` am Anfang/Ende; keine leeren
Segmente; keine Leerzeichen am Rand eines Segments; keine `+`, `#`, Nullzeichen, kein `$` am
Anfang; kein Teamsegment (`team<n>`); nicht in den reservierten Bereichen `hallenbad`,
`simulator`, `bridge`; nicht auf `/set` oder `/status` endend (wird automatisch ergänzt).

Die Listen `SIMULATOR_MESSWERTE`, `SIMULATOR_STATUS` und `SIMULATOR_STEUERUNG` entsprechen exakt
dem Original-Simulator; ein Test gleicht sie mit `original/` ab (nur lesend).

### `mqtt_hilfe.MqttVerbindung`

| Methode | Verhalten |
|---|---|
| `MqttVerbindung(client_id, broker, port, will_topic=None)` | Paho-Client (Callback-API v2); bei `will_topic` Last Will `offline` (QoS 1, retained) |
| `verbinden(timeout)` | `connect` + `loop_start`; meldet bei Last Will `online` (retained); `MqttFehler` bei Ablehnung oder Nichterreichbarkeit |
| `abonnieren(topic, rueckruf, qos=1)` | Rückruf `(topic, payload_text)`; Abos werden nach Wiederverbindung erneuert |
| `publizieren(topic, payload, qos=1, retain=False)` | Befehle |
| `status_melden(topic, payload)` | Zustände: QoS 1, retained |
| `trennen(timeout)` | bei Last Will zuerst `offline`, dann `disconnect` + `loop_stop` |

Fehler in Rückrufen werden protokolliert und stoppen den Paho-Thread nicht.

### `dpt`

| Funktion | Zweck |
|---|---|
| `mqtt_zu_wert(dpt, text)` / `wert_zu_mqtt(dpt, wert)` | Standardwert-Text ⇄ xknx-Wert |
| `zu_knx(dpt, wert)` / `von_knx(dpt, nutzdaten)` | xknx-Wert ⇄ `DPTBinary`/`DPTArray` |
| `rundlauf(dpt, text)` | Wert nach Hin- und Rückumwandlung (zeigt die Rundung) |
| `pruefe_uebersetzung(dpt, tabelle, eindeutig=True)` | Fehlerliste für eine Übersetzungstabelle; `eindeutig=False` erlaubt mehrere MQTT-Werte für denselben KNX-Wert (E16) |
| `uebersetze_mqtt_zu_knx(…)` / `uebersetze_knx_zu_mqtt(…)` | mit optionaler Übersetzung |

**Standardwerte** (an der Original-Bridge ausgerichtet, Gross-/Kleinschreibung egal):

| DPT | Werte |
|---|---|
| 1.001 | `ON`, `OFF` |
| 1.007 | `INCREASE`, `DECREASE` |
| 1.008 | `UP`, `DOWN` |
| 3.007 | `UP:1`–`UP:7`, `DOWN:1`–`DOWN:7`, `UP`/`DOWN` (= Schritt 3, wie Original), `STOP` |
| 5.001 | Zahl 0–100 (Komma oder Punkt) |
| 5.003 | Zahl 0–360 (Komma oder Punkt) |

**Wertübersetzung:** Tabelle `{MQTT-Wert: Standardwert}`, z. B. `{"EIN": "ON", "AUS": "OFF"}`.
MQTT→KNX: Werte in der Tabelle werden übersetzt, andere als Standardwert behandelt.
KNX→MQTT: Rückübersetzung über die Tabelle, sonst Standardwert. Geprüft wird: gültige
Zielwerte, eindeutige Rückrichtung (auch nach Rundung) **abhängig von der Richtung (E16, siehe
Nachtrag)**, kein Standardwert als Schlüssel mit
anderer Bedeutung (z. B. `{"ON": "OFF"}`).

### `konfiguration`

| Funktion / Klasse | Zweck |
|---|---|
| `lade_json(pfad)` | mit verständlichen Fehlern (nicht gefunden, kein UTF-8, ungültiges JSON mit Zeile/Spalte) |
| `speichere_json_atomar(pfad, daten)` | temporäre Datei im selben Ordner → `flush` + `fsync` → `os.replace`; temporäre Datei wird bei Fehlern entfernt |
| `KonfigurationsSpeicher(pfad, pruefen, als_dict)` | E15: `starten()` lädt und prüft erneut; `uebernehmen(daten)` prüft → speichert atomar → aktiviert |
| `BridgeKonfiguration` / `pruefe_bridge_konfiguration` | Team, Broker, Port, KNX-Host/-Port, Basis; Standard `test.mosquitto.org:1883`, `127.0.0.1:3671` |
| `pruefe_lokaler_pfad(pfad)` | lehnt OneDrive und Netzwerkfreigaben (UNC, Netzlaufwerk) ab |
| `app_datenordner()` | `%LOCALAPPDATA%\Transferarbeit-GA` (E5) |

Änderungen an Broker, Port oder KNX-Gateway werden nur beim Start gelesen (Leitplanke 4).

### `import_export`

| Funktion | Zweck |
|---|---|
| `exportiere(konfig)` / `exportiere_datei(konfig, pfad)` | prüft vorher; Datei atomar |
| `importiere(daten, erwartetes_team=None)` / `importiere_datei(…)` | vollständige Prüfung vor Übernahme; Bridge lehnt fremde Teams und Vorlagen ab |
| `aktiver_speicher_fuer_bridge(pfad, team)` | `KonfigurationsSpeicher` (E15) für die aktive Mapping-Konfiguration einer Bridge |

### `datenbank.Datenbank`

| Methode | Zweck |
|---|---|
| `Datenbank(pfad=None)` | Standard `%LOCALAPPDATA%\Transferarbeit-GA\dozent.db`; OneDrive/Netzwerk → `DatenbankFehler` |
| `verbindung()` | neue Verbindung pro Aufruf, Fremdschlüssel ein, `timeout=5`, immer geschlossen |
| `transaktion()` | `BEGIN IMMEDIATE` … `COMMIT`, bei Ausnahme `ROLLBACK` |
| `initialisieren()` | Schema anlegen (in einer Transaktion), Schema-Version prüfen |
| `team_anlegen(nummer, name)` | Team 1–10 |
| `vorlage_speichern(konfig, beschreibung, erwartete_version)` / `vorlage_laden(name)` | Vorlage mit Versionsprüfung |
| `team_mapping_speichern(konfig, erwartete_version, vorlage)` / `team_mapping_laden(team)` | Mapping genau eines Teams, Versionsprüfung |
| `vorlage_zuweisen(vorlage_name, team)` | E8: unabhängige Kopie, vermerkt Vorlage und Vorlagenversion |

## Datenmodelle

### Zuordnung und MappingKonfiguration

```
Zuordnung
  bezeichnung     Text, 1–100 Zeichen, eindeutig (ohne Gross-/Kleinschreibung)
  topic           relatives Topic (Regeln siehe topics)
  gruppenadresse  0–31 / 0–7 / 0–255, nicht 0/0/0
  dpt             1.001 | 1.007 | 1.008 | 3.007 | 5.001 | 5.003
  richtung        mqtt_zu_knx | knx_zu_mqtt | bidirektional
  uebersetzung    optional {MQTT-Wert: Standardwert}
  aktiv           true | false

MappingKonfiguration
  name            Text, 1–100 Zeichen
  team            None (Vorlage) | 1–10 (Team-Mapping)
  zuordnungen     Liste
```

**Konfigurationsweite Prüfungen:** eindeutige Bezeichnungen; eindeutige Topics unter den
aktiven Zuordnungen; gleiche Gruppenadresse nur mit gleichem DPT; keine Überschneidung mit den
eingebauten Bridge-Funktionen (GA 0/0/1–0/0/15 und deren Topics, P7). *(Stand AP3; Topic-Eindeutigkeit
und P7 seit AP7.1 geändert bzw. aufgehoben, siehe «Nachtrag: AP7.1 (C1–C3)».)* Alle Fehler werden auf
einmal gemeldet, z. B.:

```
Zuordnung 2 «Zweite»: Gruppenadresse «0/8/1»: Mittelgruppe muss 0–7 sein.
```

### JSON-Austauschformat (Version 1)

```json
{
  "format": "transferarbeit-ga-mapping",
  "format_version": 1,
  "art": "team",
  "team": 3,
  "name": "Beispiel",
  "exportiert": "2026-11-20T19:00:00.000+00:00",
  "zuordnungen": [
    {"bezeichnung": "Licht Küche", "topic": "Licht/Kueche", "gruppenadresse": "1/0/1",
     "dpt": "1.001", "richtung": "bidirektional", "uebersetzung": {"EIN": "ON", "AUS": "OFF"}, "aktiv": true}
  ]
}
```

Dasselbe Format wird für die neustartfeste aktive Konfiguration der Bridge verwendet.

### SQLite-Schema (Version 1, `PRAGMA user_version = 1`)

```
teams(id, nummer UNIQUE CHECK 1–10, name, aktiv CHECK 0/1, sim_startwert, sim_startwerte)
broker(id, name UNIQUE, host, port CHECK 1–65535)
mapping_vorlagen(id, name UNIQUE, beschreibung, version, geaendert)
vorlage_eintraege(id, vorlage_id → mapping_vorlagen ON DELETE CASCADE, position, bezeichnung,
                  richtung CHECK, topic_relativ, ga, dpt CHECK, uebersetzung (JSON), aktiv,
                  UNIQUE(vorlage_id, bezeichnung))
team_mappings(id, team_id → teams UNIQUE ON DELETE CASCADE, name,
              vorlage_id → mapping_vorlagen ON DELETE SET NULL, vorlage_version, version, geaendert)
team_eintraege(id, team_mapping_id → team_mappings ON DELETE CASCADE, … wie vorlage_eintraege …)
```

Keine Zugangsdaten in der Datenbank (E12). Zeitstempel als ISO-Text in UTC.

## Rundungsverhalten DPT 5.001 und 5.003

Ausgewertet für alle ganzzahligen Werte (Hin- und Rückumwandlung über xknx 3.20.0):

| DPT | Bereich | Auflösung | Werte geprüft | abweichend | max. Abweichung | Beispiele |
|---|---|---|---|---|---|---|
| 5.001 | 0–100 % | 100/255 ≈ 0,39 % | 101 | 0 | 0 | – |
| 5.003 | 0–360° | 360/255 ≈ 1,41° | 361 | 105 | 1° | 2→1, 5→6, 9→8, 12→11, 15→16, 180→181 |

- Grenzwerte exakt: 5.001 `0`→0, `100`→255 (roh) → 100; 5.003 `0`→0, `360`→255 (roh) → 360.
- Werte unter einem halben KNX-Schritt ergeben 0 (5.001: `0.2`, `0.4` → 0; 5.003: `0.7` → 0, `0.8` → 1).
- KNX→MQTT liefert ganze Zahlen (xknx rundet beim Zurücklesen).
- Werte ausserhalb des Bereichs, `nan`, `inf` und Text werden **abgelehnt**, nicht begrenzt.
- Tests verwenden die Toleranz «halber KNX-Schritt + 0,5 (Rundung auf ganze Zahl)».
- Übersetzungstabellen, deren Zielwerte nach der Rundung zusammenfallen (z. B. 180 und 181 bei
  5.003), werden als nicht eindeutig abgelehnt.

## Fehlerbehandlung

| Bereich | Verhalten |
|---|---|
| Eingaben | eigene Ausnahmen mit verständlichen deutschen Meldungen: `TopicFehler`, `DptFehler`, `ValidierungsFehler` (Liste aller Fehler), `KonfigurationsFehler`, `DatenbankFehler`, `VersionsKonflikt`, `MqttFehler` |
| E15 / Neustart | `KonfigurationsSpeicher` liefert E11-Ergebnisse; ungültige neue Konfiguration oder Speicherfehler → bisherige aktiv **und** gespeichert; ungültige Datei beim Start → nicht aktiviert, Datei bleibt unverändert |
| Atomares Speichern | Fehler beim Schreiben, bei `fsync` oder `os.replace` → bisherige Datei unverändert, temporäre Datei entfernt |
| Programmabbruch | Abbruch nach dem Schreiben der temporären Datei (vor `os.replace`) → bisherige Datei unbeschädigt; eine verwaiste temporäre Datei `.<name>.*.tmp` bleibt liegen und wird ignoriert |
| Datenbank | zusammengehörige Änderungen in einer Transaktion; Fehler → vollständiger Rollback; Versionsprüfung verhindert stilles Überschreiben; CHECK-/UNIQUE-/Fremdschlüssel-Regeln in der Datenbank zusätzlich zur Python-Prüfung |
| MQTT | Ablehnung/Nichterreichbarkeit → `MqttFehler`; Fehler in Rückrufen protokolliert; Abos nach Wiederverbindung erneuert |

## Tests

Ausführung (Python-Standardbibliothek `unittest`, keine Installation nötig):

```powershell
& "$env:USERPROFILE\.venvs\transferarbeit-ga\Scripts\python.exe" -B -W error::DeprecationWarning -m unittest discover -s tests\grundlagen -t tests\grundlagen -v
```

| Testdatei | Tests | Inhalt |
|---|---|---|
| `test_topics.py` | 19 | Teams 1–10, ungültige Nummern, gültige/ungültige Topics, set/status, Simulator-Topics = Original, Zerlegen beider Topic-Strukturen, Client-IDs eindeutig |
| `test_dpt.py` | 22 | alle sechs DPT, Gross-/Kleinschreibung, 3.007 Schritte 1–7, Wertebereiche, Rundung aller Ganzzahlen mit Toleranz, Grenzwerte, Übersetzungen und ihre Prüfung, **Kompatibilität mit der Original-Bridge (STEP_UP/STEP_DOWN, UP/DOWN, STOP)** |
| `test_mapping.py` | 30 | Gruppenadressen, Einzelfehler, verständliche Meldungen, Widersprüche, eingebaute Funktionen = Original *(seit AP7.1 ersetzt, siehe «Nachtrag: AP7.1 (C1–C3)»)*, Kopie für Team, **richtungsabhängige Übersetzung (E16) in allen drei Richtungen** |
| `test_import_export.py` | 8 | Rundlauf Team/Vorlage, Kopf-Fehler, keine Teilübernahme, fremdes Team, Dateien, defektes JSON |
| `test_konfiguration.py` | 20 | atomares Speichern, Fehler beim Schreiben/Ersetzen, **echter Prozessabbruch** während des Speicherns, E15 inkl. Neustart und ungültiger Datei beim Start, OneDrive/Netzwerk, Bridge-Konfiguration |
| `test_datenbank.py` | 18 | Schema, Teams 1–10, Transaktionen und Rollback, Vorlagen, Team-Mappings eindeutig, Versionskonflikt, E8-Kopie, Kaskade, 10 parallele Threads |
| `test_mqtt_hilfe.py` | 10 | mit nachgebildetem Paho-Client: Last Will, Ablehnung, Nichterreichbarkeit, Abos, Fehler im Rückruf, Wiederanlauf, QoS/retain, sauberes Trennen |
| **Summe** | **127** | |

Ergebnis des ursprünglichen Laufs (115 Tests); aktueller Stand siehe «Nachtrag»:

```
Ran 115 tests in 3.136s

OK
```

MQTT und KNX wurden ohne Infrastruktur geprüft: Paho über einen nachgebildeten Client, KNX über
die lokale DPT-Umwandlung von xknx (keine Telegramme). Alle Testdateien liegen in temporären
Ordnern ausserhalb von OneDrive und werden danach gelöscht.

## Änderungen gegenüber der geplanten Modulstruktur

| Änderung | Begründung |
|---|---|
| Zusätzlich `ergebnis.py` | E11-Format zentral statt in jedem Modul |
| Zusätzlich `datenbank.py` (in der Architektur bereits vorgesehen, im AP3-Auftrag nicht einzeln genannt) | SQLite-Grundlagen gemäss Abschnitt 6 des Auftrags |
| Tests mit `unittest` statt pytest | pytest ist nicht installiert; Installation nur nach Rückfrage |
| Testordner `tests/grundlagen/` | `tests/common/` hätte denselben Paketnamen wie `src/common/` |
| Verbindung pro Aufruf statt zwischengespeicherter Verbindung pro Thread | erfüllt «pro Arbeitsthread» (nie geteilt), entspricht AP1.3; pywebview startet ohnehin für jeden Aufruf einen neuen Thread |
| Schema: Spalte `name` in `team_mappings`, Spalte `position` in den Einträgen | Name des Team-Mappings und Reihenfolge der Zuordnungen bleiben erhalten (in Architektur 4.2 als Entwurf ohne diese Spalten) |
| Online-Status-Topics festgelegt: `…/team<n>/simulator/status`, `…/team<n>/bridge/status` | in der Gesamtarchitektur als Umsetzungsentwurf genannt |
| Reservierte erste Topic-Segmente `hallenbad`, `simulator`, `bridge` für Mappings | verhindert Überschneidungen mit Simulator und Online-Status |
| ~~Überschneidung mit eingebauten Bridge-Funktionen als Validierungsfehler (P7)~~ – **aufgehoben** durch E30 (F10), siehe «Nachtrag: AP7.1 (C1–C3)» | Gesamtarchitektur 2.C: Doppelsendungen verhindern |

## Offene technische Fragen

| Nr. | Frage |
|---|---|
| 1 | ~~**Client-ID-Länge (P10)**~~ – **für die Bridge entschieden durch E22** und umgesetzt (siehe «Nachtrag: AP7.1 (C1–C3)»). Ursprünglicher Befund: Die längste Client-ID hat **26 Zeichen** (`B-TGA-23-T-a-team10-bridge`; `…-team10-sim` 23, `B-TGA-23-T-a-dozent` 19). **MQTT 3.1.1 garantiert Brokern nur Client-IDs bis 23 Zeichen** (längere sind zulässig, aber nicht von jedem Broker zu erwarten). `test.mosquitto.org` hat in AP1.4 längere IDs akzeptiert. **Bei der Bridge-Integration in AP7 wird eine standardkonforme, eindeutige Client-ID geprüft.** |
| 2 | **Verwaiste temporäre Dateien** nach einem Absturz während des Speicherns bleiben liegen (harmlos). Optionales Aufräumen beim Start wäre möglich. |
| 3 | ~~**DPT 1.007 und STOP (P11)**~~ – **entschieden durch E16** und umgesetzt (siehe «Nachtrag: P11 / E16»). |
| 4 | **P6 teilweise:** Umwandlung lokal mit xknx nachgewiesen; das Senden an KNX (Telegramme) ist erst mit KNX Virtual prüfbar (K4, AP7). |
| 5 | ~~Gesamtarchitektur führt Online-Topics und Schema noch als Entwurf~~ – nachgeführt (siehe «Nachtrag»). |

Geklärt bzw. nachgewiesen: **P9** (atomares Speichern unter Windows, auch bei echtem Prozessabbruch).

## Nachtrag nach Prüfung (Dokumentation und Abschlusskontrolle)

### MQTT-Client-ID

| Rolle | Beispiel | Länge |
|---|---|---|
| Bridge (längste) | `B-TGA-23-T-a-team10-bridge` | **26** |
| Simulator | `B-TGA-23-T-a-team10-sim` | 23 |
| Dozenten-Anwendung | `B-TGA-23-T-a-dozent` | 19 |

MQTT 3.1.1 verpflichtet Broker nur zur Annahme von Client-IDs mit **1–23 Zeichen** (Buchstaben
und Ziffern); längere IDs darf ein Broker ablehnen. Die Bridge-ID überschreitet diese Grenze.
**In AP7 wird bei der Bridge-Integration eine standardkonforme, eindeutige Client-ID geprüft**
(P10). Die Implementierung wurde in AP3 nicht verändert.

### DPT 1.007 und die Originalwerte `STEP_UP` / `STEP_DOWN`

Geprüft gegen das tatsächliche Verhalten der Original-Bridge: Diese ruft für `STEP_UP`
`Cover.set_short_up()` und für `STEP_DOWN` `Cover.set_short_down()` auf. Das von xknx erzeugte
Telegramm wurde ohne Netzwerk direkt aus der xknx-Warteschlange gelesen:

| Befehl der Original-Bridge | xknx | Bit auf der Schritt-GA | Übersetzung DPT 1.007 |
|---|---|---|---|
| `STEP_UP` | `set_short_up()` → `step.decrease()` | 0 | `"STEP_UP": "DECREASE"` |
| `STEP_DOWN` | `set_short_down()` → `step.increase()` | 1 | `"STEP_DOWN": "INCREASE"` |
| `UP` (Bewegen, DPT 1.008) | `set_up()` | 0 | Standardwert `UP` |
| `DOWN` (Bewegen, DPT 1.008) | `set_down()` | 1 | Standardwert `DOWN` |
| `STOP` | `stop()` (Stopp-GA = Schritt-GA) | 1 | `"STOP": "INCREASE"` – nur bei MQTT → KNX (E16) |

Ergebnis: Mit der Übersetzung `{"STEP_UP": "DECREASE", "STEP_DOWN": "INCREASE"}` sendet eine
allgemeine Zuordnung **dieselben Bits** wie die Original-Bridge; die Rückrichtung KNX→MQTT liefert
wieder `STEP_UP`/`STEP_DOWN`. **Keine Codeänderung nötig.**

Neue Tests in `test_dpt.py` (Klasse `TestKompatibilitaetOriginalBridge`, 3 Tests):
`STEP_UP`/`STEP_DOWN` über Übersetzung, `UP`/`DOWN` als Standardwerte von 1.008, Befund zu `STOP`.

**Befund P11** (Stand vor E16; inzwischen entschieden, siehe «Nachtrag: P11 / E16»):
`STOP` sendet auf der Schritt-GA dasselbe Bit wie `STEP_DOWN`.
Eine Übersetzung `{"STEP_UP", "STEP_DOWN", "STOP"}` wird von der Prüfung als «nicht eindeutig»
abgelehnt, weil die Rückrichtung KNX→MQTT mehrdeutig wäre. Die Prüfung verlangt diese Eindeutigkeit
derzeit auch für reine MQTT→KNX-Zuordnungen. Ob das für AP7 gelockert werden soll, ist offen.

### Nachgeführte Dokumente

- `docs/architektur/gesamtarchitektur.md`: Kapitel 1.2/1.3 (umgesetzte Module), 3.2/3.2a
  (Online-Status-Topics, umgesetzte Topic-Regeln), 3.3 (Client-IDs, 23-Zeichen-Grenze), 4.2
  (Schema Version 1 mit Zuständigkeiten), 6.6 (P9 nachgewiesen), 9 (offene Prüfungen).
- `docs/architektur/entscheidungsprotokoll.md`: technische Festlegungen T1–T8 aus AP3 (getrennt von
  E1–E15), Stand aller Prüfungen P1–P11, neue Prüfungen P10 und P11.

### Erneuter Testlauf

```
Ran 118 tests

OK
```

(115 bisherige + 3 neue Tests in `test_dpt.py`.)

## Nachtrag: P11 / E16 – richtungsabhängige Wertübersetzung

### Entscheidung des Auftraggebers (E16)

1. **MQTT → KNX:** Mehrere MQTT-Werte dürfen auf denselben KNX-Wert abgebildet werden
   (z. B. `STEP_DOWN` und `STOP` → `INCREASE`).
2. **KNX → MQTT:** Die Übersetzung muss eindeutig umkehrbar sein.
3. **Bidirektional:** ebenfalls eindeutig umkehrbar.
4. `STEP_UP` und `STEP_DOWN` der Original-Bridge funktionieren weiterhin.

### Umsetzung

| Datei | Änderung |
|---|---|
| `src/common/mapping.py` | `pruefe_zuordnung` verlangt die eindeutige Umkehrung nur bei `knx_zu_mqtt` und `bidirektional` (und bei ungültiger Richtung); Dokumentation im Modulkopf |
| `src/common/dpt.py` | `pruefe_uebersetzung(dpt, tabelle, eindeutig=True)`: neuer Parameter; Standard unverändert. **Technisch erforderlich**, weil die Eindeutigkeitsprüfung in `dpt` liegt; die Alternative wäre ein Filtern von Fehlermeldungen in `mapping` gewesen |
| andere Module | unverändert |

Die übrigen Regeln der Übersetzung (gültige Zielwerte, kein umgedeuteter Standardwert, keine
leere Tabelle) gelten weiterhin in allen Richtungen. Die Eindeutigkeit wird nach der KNX-Rundung
beurteilt.

| Übersetzung (DPT 1.007) | mqtt_zu_knx | knx_zu_mqtt | bidirektional |
|---|---|---|---|
| `{"STEP_UP": "DECREASE", "STEP_DOWN": "INCREASE"}` | ✅ | ✅ | ✅ |
| `{… , "STOP": "INCREASE"}` | ✅ | ❌ nicht eindeutig | ❌ nicht eindeutig |

### Neue Tests

`test_mapping.py`, Klasse `TestUebersetzungRichtungsabhaengig` (9 Tests):

| Test | Prüft |
|---|---|
| `test_step_up_down_in_allen_richtungen` | `STEP_UP`/`STEP_DOWN` gültig in allen drei Richtungen |
| `test_mqtt_zu_knx_mehrere_werte_auf_denselben_knx_wert` | `STEP_UP`/`STEP_DOWN`/`STOP` bei MQTT → KNX gültig; gesendete Bits 0/1/1 wie Original-Bridge |
| `test_knx_zu_mqtt_muss_eindeutig_sein` | Ablehnung mit verständlicher Meldung |
| `test_bidirektional_muss_eindeutig_sein` | Ablehnung |
| `test_rundung_nur_bei_mqtt_zu_knx_erlaubt` | 180°/181° (DPT 5.003) nur bei MQTT → KNX zulässig |
| `test_andere_regeln_gelten_in_allen_richtungen` | ungültiger Zielwert, umgedeuteter Standardwert, leere Tabelle – in jeder Richtung abgelehnt |
| `test_ungueltige_richtung_bleibt_streng` | bei ungültiger Richtung weiterhin Eindeutigkeit verlangt |
| `test_richtungswechsel_wird_erneut_geprueft` | gültig als MQTT → KNX, ungültig nach Wechsel auf bidirektional |
| `test_import_export_mehrdeutig_nur_mqtt_zu_knx` | Import/Export: mehrdeutig nur bei MQTT → KNX übernommen |

Angepasst: `test_dpt.py::test_stop_auf_schritt_ga_nicht_unterscheidbar` prüft zusätzlich
`eindeutig=False` und dass `STOP` dasselbe Bit sendet wie `Cover.stop()` der Original-Bridge.

### Testlauf nach E16

```
Ran 127 tests in 8.414s

OK
```

Alle bisherigen Mapping- und DPT-Tests bestehen unverändert weiter.

## Nachtrag: AP7.1 (C1–C3)

**Datum:** 24.11.2026. Grundlage: Detailkonzept AP7.0c, Fassung 8 (Entscheide E20–E34 im
Entscheidungsprotokoll); Umsetzung und Nachweise: `AP7_1_grundlagen.md`. Die Aussagen der vorhergehenden
Abschnitte beschreiben den Stand von AP3 und bleiben als historischer Stand erhalten.

| Thema | Stand AP3 | Änderung in AP7.1 |
|---|---|---|
| P7 / T5: Überschneidung mit eingebauten Bridge-Funktionen | Validierungsfehler bei GA 0/0/1–0/0/15 und den Topics der Original-Bridge (`EINGEBAUTE_GA`, `EINGEBAUTE_TOPICS`, Parameter `eingebaute_pruefen`) | **aufgehoben** durch E30 (F10). Konstanten, Prüfung und Parameter wurden in C1 entfernt (O-6). Adressen und Topics der Testanlage sind gewöhnliche, frei verwendbare Werte |
| Topic-Eindeutigkeit | jedes doppelte Topic unter den aktiven Zuordnungen ist ein Fehler | **ersetzt** durch die richtungsabhängigen Topic-Regeln R-T1–R-T4 (E23, C2): höchstens eine sendende und höchstens eine meldende Zuordnung pro Topic; F3-Paar (nur sendend + nur meldend, gleicher DPT) erlaubt; eine bidirektionale Zuordnung belegt ihr Topic allein. Neu: `mapping.hinweise()` für Hinweis H1. Alles bisher Gültige bleibt gültig (Nachweis A1) |
| P10: Client-ID der Bridge | `client_id("bridge", …)` mit bis zu 26 Zeichen | **für die Bridge umgesetzt** durch E22 (C3): `topics.bridge_client_id(team, basis)` liefert `ga-t<n>-br-<8 Hex>` mit 17 bzw. 18 Zeichen. `topics.client_id` ist unverändert und gilt weiterhin für Simulator und Dozenten-Anwendung (F-C) |

Die Testzahlen dieses Protokolls (AP3-Stand) bleiben unverändert; die aktuellen Zahlen stehen in
`AP7_1_grundlagen.md`.

## Kontrollprüfungen

| Prüfung | Ergebnis |
|---|---|
| Tests | 127/127 bestanden (nach E16), ohne veraltete Funktionen (`-W error::DeprecationWarning`) |
| `pip check` | keine Konflikte; Paketliste unverändert (20) |
| SHA-256 der vier Originaldateien | unverändert |
| Reste im Projekt (`__pycache__`, `*.pyc`, `*.db`, `*.tmp`) | keine |
| Temporäre Testordner (`%TEMP%\ap3_*`) | keine |
| `%LOCALAPPDATA%\Transferarbeit-GA` | von den Tests nicht angelegt (umgeleitet) |
| Simulator, Bridge, README, Architektur | nicht verändert |

## Neue Dateien

```
src/common/__init__.py
src/common/ergebnis.py
src/common/topics.py
src/common/mqtt_hilfe.py
src/common/dpt.py
src/common/mapping.py
src/common/konfiguration.py
src/common/import_export.py
src/common/datenbank.py
tests/grundlagen/_pfad.py
tests/grundlagen/test_topics.py
tests/grundlagen/test_dpt.py
tests/grundlagen/test_mapping.py
tests/grundlagen/test_import_export.py
tests/grundlagen/test_konfiguration.py
tests/grundlagen/test_datenbank.py
tests/grundlagen/test_mqtt_hilfe.py
docs/arbeitspakete/AP3_grundlagenmodule.md
```

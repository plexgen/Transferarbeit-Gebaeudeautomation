# AP5.3 – MQTT-Monitor der Dozenten-Anwendung und S5 (Client-ID-Regel)

| | |
|---|---|
| **Datum** | 06.12.2026 |
| **Status** | **abgeschlossen und versioniert** (Commit «AP5.3: MQTT-Monitor und S5 abschliessen», Kapitel 11); nach Freigabe zu `origin/main` gepusht (`47ec7d3`, Fast-Forward von `e8f95fe`) |
| **Auftrag** | «AP5.3 – MQTT-Monitor und S5 umsetzen»; Rückfragen vom 06.12.2026 beantwortet (Kapitel 2) |
| **Grundlagen** | Gesamtarchitektur 3.3, 3.4, 4.2, 5.1; Entscheidungsprotokoll E6, E11, E22/F-F, F-C, «Festlegungen zu AP5.2» und «Festlegungen zu AP5.3» |
| **Nicht im Umfang** | OA-3 (Online-Meldung an die Prozessverwaltung), reale KNX-Tests, Änderungen an AP5.2 und AP7.7 |

## 1. Umgesetzte Funktionen

**S5 – Client-ID-Regel (Soll-Ziel, F-C):**
- Simulator: `ga-t<n>-sim-<8 Hex>` (18/19 Zeichen), Dozenten-Anwendung: `ga-dz-<8 Hex>` (14 Zeichen).
  `<8 Hex>` = erste 8 Hex-Zeichen von SHA-256 über die Topic-Basis, wie bei der Bridge (`ga-t<n>-br-<8 Hex>`).
  Alle Client-IDs halten damit die 23-Zeichen-Grenze von MQTT 3.1.1 unabhängig von der Basis ein.
- Topic-Basis höchstens **32** Zeichen (bisher vorläufig 12) in `common.broker` und im CHECK der Datenbank.
- Schema-Version **3** mit Migration und Sicherungskopie: 2 → 3 (`dozent.db.v2.bak`), 1 → 3 direkt
  (`dozent.db.v1.bak`). Bei einem Fehler bleibt die Datenbank byte-gleich auf ihrer Version.

**MQTT-Monitor (`dozent/monitor.py`, Reiter «MQTT-Monitor»):**
- Paho 2.2 mit `connect_async()` und `loop_start()`; automatische Wiederverbindung 1–30 s.
- Abonnement `<basis>/+/#` mit QoS 2 (angezeigte QoS = QoS des Senders); beide Topic-Strukturen (E7.1).
- Ringpuffer `deque(maxlen=2000)`; fortlaufende Nummer je Nachricht, die über Sitzungen weiter steigt.
- API `monitor_abrufen(seit, max_anzahl)` im E11-Format: höchstens 500 Nachrichten pro Aufruf (grössere Werte werden
  auf 500 begrenzt), älteste zuerst, nur Nachrichten mit Nummer > `seit` (keine doppelte Lieferung).
  `max_anzahl = 0` liefert nur den Zustand. Zusätzlich `weitere`, `ausstehend`, `uebersprungen` (vom Puffer
  überschriebene Nachrichten) und der Verbindungszustand.
- Angezeigt: Zeit (ms), Team, Art (Simulator, Online-Status, Bridge set/status, sonstiges, ohne Team), Topic,
  Payload (Text; leer; binär als Hex; lange Payloads gekürzt auf 2048 Bytes), QoS, Retained.
- Zustand: aus / verbindet / verbunden / unterbrochen / beendet; Broker, Abonnement, Client-ID, Verbindungen,
  Wiederverbindungen, Unterbrechungen, Puffer, letzter Fehler.
- Automatischer Start beim Öffnen der Anwendung, sobald ein gültiger Broker gespeichert ist. Nach dem Speichern eines
  anderen Brokers oder einer anderen Basis wird sofort getrennt, der Puffer geleert und neu verbunden; gleiche Angaben
  ändern nichts. Die alte Verbindung endet in einem Hilfsthread, damit kein Aufruf auf das Netz wartet.
- «Pause» hält nur die Anzeige an; Python empfängt weiter, der Hinweis zeigt die wartenden Nachrichten.
- Oberfläche: Abfrage im Sekundentakt (E6) nur bei sichtbarem Reiter, ohne Überlappung (setTimeout-Kette mit
  Laufnummer); neueste Nachricht oben, höchstens 2000 Zeilen; nur `textContent`.
- Beenden: Nach dem Schliessen des Fensters wird der Monitor vor den Simulatoren getrennt; Nachrichten werden verworfen.

**Rein beobachtend und Datenschutz:** kein `publish`, kein Last Will, keine Online-Meldung; die API enthält keine
sendende Methode. Keine Zugangsdaten (es gibt keine). Nachrichten werden weder protokolliert noch gespeichert; das Log
enthält nur Verbindungsereignisse (Broker, Port, Topic-Basis, Client-ID). Der Paho-Thread greift nie auf die
Oberfläche zu (kein `evaluate_js`); er schreibt nur unter einer Sperre in Puffer und Zustand.

## 2. Entscheide und Rückfragen (06.12.2026)

| Nr. | Frage | Entscheid des Auftraggebers |
|---|---|---|
| 1 | Format S5 | «Analog Bridge»: `ga-t<n>-sim-<8 Hex>`, `ga-dz-<8 Hex>` |
| 2 | Länge der Topic-Basis | höchstens 32 Zeichen; Schema-Version 3 mit Migration und Sicherung wie AP5.2 |
| 3 | Start des Monitors | automatisch, Wechsel sofort; zusätzlich «Pause» nur für die Anzeige |
| 4 | OA-3 | nicht in AP5.3; Monitor rein beobachtend, OA-3 bleibt offen |
| 5 | Bestehende Tests, die die frühere Anforderung festschreiben | gezielt anpassen und einzeln dokumentieren (Kapitel 5.3) |

Festgehalten im Entscheidungsprotokoll, «Festlegungen zu AP5.3». S5 bedeutet laut den Projektunterlagen
die Client-ID-Regel F-C. Die Monitor-Vorgaben (2000, 500, `loop_start`) stammen aus dem Auftrag; weitere Kriterien
wurden nicht ergänzt.

## 3. Dateien

**Neu:**
- `src/dozent/monitor.py`: MQTT-Monitor
- `src/web/monitor.js`: Reiter «MQTT-Monitor»
- `tests/dozent/test_ap5_3_monitor.py`: 28 Offline-Tests M1–M16
- `tests/grundlagen/test_ap5_3_s5.py`: 19 Offline-Tests S5-1 bis S5-4
- `tests/grundlagen/_altbestand_v2.dozentdb`: echte Datenbank der Schema-Version 2. Erzeugt mit dem Code vor AP5.3
  aus `_altbestand_v1.dozentdb`, Broker-Port 1884, Basis `Kurs-2026-AB`, Team 7 geändert. SHA-256 `87e4e6ff…7124`.
- `tests/integration_mqtt/test_ap5_3_monitor_mosquitto.py`: realer Test R1–R4, nur mit Umgebungsvariable
- `docs/arbeitspakete/AP5_3_mqtt_monitor.md`: dieses Protokoll
- `docs/bedienung/dozent.md`: Bedienungsanleitung der Dozenten-Anwendung, Teil Broker und MQTT-Monitor

**Geändert (Code):**
- `src/common/topics.py`: `basis_hash`, `simulator_client_id`, `dozent_client_id`; `bridge_client_id` verwendet
  `basis_hash` (Ergebnis unverändert); `client_id` unverändert, nur Dokumentation
- `src/common/broker.py`: `MAX_BASIS = 32` statt `MAX_BASIS_VORERST = 12`
- `src/common/datenbank.py`: Schema-Version 3, `_migration(von)` für 1 → 3 und 2 → 3, `_sicherung(von)`,
  `migriert_von`
- `src/simulator/hallenbad.py`: Client-ID über `simulator_client_id`
- `src/dozent/api.py`: Parameter `monitor`, `monitor_abrufen`; `broker_speichern` stellt den Monitor neu ein;
  `max_basis` aus `MAX_BASIS`
- `src/dozent/app.py`: Monitor erzeugen, vor dem Fenster starten, nach dem Fenster beenden; Log der Migration mit
  Ausgangsversion
- `src/dozent/teams.py`: Kommentar zur Basislänge
- `src/web/index.html`, `src/web/style.css`: Reiter und Bereich «MQTT-Monitor»
- `src/web/simulatoren.js`: Reiterwechsel für alle Reiter (auch «MQTT-Monitor»)

**Geändert (Tests, Kapitel 5.3):**
- `tests/grundlagen/test_ap5_2_grundlagen.py`
- `tests/grundlagen/test_datenbank_ap6.py`
- `tests/dozent/test_ap5_2_verwaltung.py`
- `tests/dozent/test_app.py`
- `tests/dozent/test_mappings.py`
- `tests/dozent/test_api.py`
- `tests/simulator/test_prozess.py`
- `tests/simulator/test_teilprozesse.py`

**Geändert (Dokumentation):**
- `docs/architektur/gesamtarchitektur.md`
- `docs/architektur/entscheidungsprotokoll.md`
- `tests/LIESMICH.md`
- `tests/integration_mqtt/LIESMICH.md`
- `README.md`: nur Verweis auf die neue Bedienungsanleitung

Nicht verändert: `original/`, die ETS-Datei, `bewertung/`, die Protokolle von AP5.2 und AP7.7 sowie alle übrigen
abgeschlossenen Protokolle.

## 4. Technische Architektur

```
Paho-Thread (loop_start) ──on_message──► Sperre ─► deque(maxlen=2000) + Zustand
                                                   ▲
pywebview-API-Thread ── monitor_abrufen(seit, ≤500) ┘   (kopiert unter der Sperre, kein Netz, kein Warten)
web/monitor.js ── setTimeout-Kette 1 s, nur sichtbar ──► rendert mit textContent
broker_speichern ─► MqttMonitor.konfigurieren ─► neue Sitzung (Puffer leer), alter Client endet im Hilfsthread
```

- **Sitzungen:** Jede Konfiguration erhält eine Sitzungsnummer. Rückrufe einer älteren Sitzung werden verworfen; die
  Oberfläche leert die Tabelle, wenn die Sitzungsnummer wechselt.
- **Fehlerfestigkeit:** Alle Paho-Rückrufe fangen Ausnahmen ab und protokollieren sie, damit der Paho-Thread nie
  endet. Wiederholte Verbindungsfehler werden nur einmal protokolliert.
- **Threads:**
  - `paho-mqtt-client-ga-dz-…` (Daemon)
  - `mqtt-monitor-stopp` (kurz, beim Wechsel oder Beenden)
  - `stoppen()` wartet höchstens 6 s (Paho-Verbindungsaufbau dauert höchstens 5 s) und meldet sonst, dass der
    Thread im Hintergrund endet.

## 5. Tests

### 5.1 Gezielte Tests (06.12.2026, Python 3.14, venv, `-B -W error::DeprecationWarning`)

| Datei | Tests | Ergebnis |
|---|---|---|
| `tests/grundlagen/test_ap5_3_s5.py` | 19 | **OK** |
| `tests/dozent/test_ap5_3_monitor.py` | 28 | **OK** |
| `tests/integration_mqtt/test_ap5_3_monitor_mosquitto.py` (real, `127.0.0.1:1883`) | 1 (R1–R4) | **OK** in 10 von 10 Läufen nach der Korrektur, Kapitel 5.4 |

Abdeckung der geforderten Prüfpunkte:

| Prüfpunkt | Offline | Real |
|---|---|---|
| normale Nachricht, Team- und Artzuordnung | M1 | R1 |
| QoS 0/1/2 | M2 | R1 |
| retained / nicht retained | M3 | R1 (beim Abonnieren `retained=True`, live weitergeleitet `False`) |
| mehrere Nachrichten | M4 | R1 |
| Puffergrenze 2000 | M5 (2500 gesendet: 2000 im Puffer, 500 verworfen, Lücke gemeldet) | – |
| API-Grenze 500 | M6 (1200 Nachrichten; 10 000 angefragt → 500) | – |
| Zeitstempel | M7 | R1 |
| Trennung | M8 | R2 (Broker beendet) |
| Wiederverbindung | M9 (Abo erneuert) | R2 (neu verbunden nach 0,80–0,84 s) |
| keine Veröffentlichung | M10 (Fake protokolliert `publish`/`will_set`; Gegenprobe mit eingeschleustem `publish` erkannt; Quelltext ohne `publish`, `will_set`, `evaluate_js`, Dateizugriff) | R3 (Mosquitto-Log: kein `PUBLISH` von `ga-dz-…`) |
| Thread-Sicherheit | M11 (4 × 1500 Nachrichten parallel, gleichzeitiges Abrufen: keine doppelt, Reihenfolge und Zähler stimmen) | – |
| sauberes Beenden | M12 (auch mit hängendem Paho-Thread) | R4 (`DISCONNECT`, Paho-Thread beendet) |
| ungewöhnliche Payloads | M13 (leer, binär, ungültiges UTF-8, Steuerzeichen, HTML, Emoji, Schnitt im Zeichen, 5000 Bytes, ungültiges UTF-8 im Topic, sehr langes Topic, defektes Nachrichtenobjekt) | R1 |
| Abfrage blockiert nicht | M14 (Wechsel < 0,5 s trotz 2 s langem Ende; Abruf unter Dauerlast < 0,25 s; echtes Paho gegen `127.0.0.1:1`) | R1 (Konfigurieren < 0,5 s) |
| Broker-/Basiswechsel | M15 | GUI G12/G13 |
| API (E11), App-Start/-Ende, Oberfläche | M16 | GUI |

Messwerte aus den 10 realen Läufen:
- Verbindungsaufbau mit Abonnement: 0,021–0,041 s
- 8 Nachrichten empfangen: 0,022–0,025 s
- Wiederverbindung nach Broker-Neustart: 0,798–0,838 s
- Beenden: 0,001 s

### 5.2 Vollständige Offline-Regression (06.12.2026, `tests/LIESMICH.md` 3.1)

| Bereich | Tests | Ergebnis | Dauer |
|---|---|---|---|
| `tests/grundlagen` | 308 | OK | 7 s |
| `tests/bridge` | 539 | OK | 54 s |
| `tests/gui` | 146 | OK | 8 s |
| `tests/dozent` | 249 | OK | 112 s |
| `tests/simulator` (`test_[pst]*.py`) | 36 | OK | 17 s |
| **gesamt** | **1278** | **OK** | |

Zum Vergleich der historische Wert vom 06.12.2026 vor AP5.3 (AP7.7): 1231 Tests. Er wurde hier nicht erneut
ausgeführt. Die Differenz von 47 Tests entspricht den neuen Dateien (19 + 28).

### 5.3 Gezielt angepasste bestehende Tests (Entscheid Nr. 5)

Jede Änderung ist im Code mit `# AP5.3 (S5): …` gekennzeichnet. Geändert wurde nur, was die frühere Anforderung
festschreibt. Keine Prüfung wurde entfernt oder abgeschwächt, ausser `test_basis`; dort ist «Standardbasis =
Grenze» nicht mehr wahr und wurde durch «Standardbasis ≤ Grenze» ersetzt.

| Datei | Test | Änderung | Grund |
|---|---|---|---|
| `test_ap5_2_grundlagen.py` | `test_basis` | `MAX_BASIS_VORERST` → `MAX_BASIS`, Gleichheit → `≤`; 13 → 33 Zeichen, «höchstens 12» → «höchstens 32» | Grenze 32 |
| | `test_alle_fehler_gesammelt` | ungültige Basis 13 → 33 Zeichen | Grenze 32 |
| | `test_migration_erhaelt_alle_daten` | `user_version` 2 → 3 | Migration 1 → 3 |
| | `test_fehler_mitten_in_der_migration_…` | `broker_v2` → `broker_neu`; Endversion 2 → 3 | Hilfstabelle, Version 3 |
| | `test_unbekannte_version` | unbekannte Version 3 → 4, Meldung «erwartet 3» | 3 ist aktuell |
| | `test_neue_datenbank_ohne_broker` | `user_version` 2 → 3 | Version 3 |
| | `test_ungueltiger_broker_wird_nicht_gespeichert` | 13 → 33 Zeichen | Grenze 32 |
| | `test_genau_ein_eintrag_in_der_datenbank_erzwungen` | CHECK-Prüfung 13 → 33 Zeichen | CHECK 32 |
| `test_datenbank_ap6.py` | `test_schema_version_und_spalten`, `test_a2_erneut_oeffnen_laden_validieren` | Version 2 → 3 (3 Stellen); Spaltenprüfung unverändert | Version 3 |
| `test_ap5_2_verwaltung.py` | `test_ungueltiger_broker_…`, `test_einstellungen_und_speichern_ueber_api`, `test_start_und_ende_protokolliert` | 13 → 33 Zeichen; `max_basis` 12 → 32; Logtext «Schema-Version 2» → «3» | Grenze 32, Version 3 |
| `test_app.py` | `test_s5_falsche_schema_version` | unbekannte Version 3 → 4 | 3 ist aktuell |
| `test_mappings.py` | T19 | `user_version` 2 → 3 | Version 3 |
| `test_api.py` | Liste `OEFFENTLICH` | `OEFFENTLICH_MONITOR = {"monitor_abrufen"}` ergänzt (wie in AP5.2 für die Simulatoren) | neue API-Methode |
| `tests/simulator/test_prozess.py` | `test_teams_1_bis_10_eindeutig` | erwartete Client-ID über `simulator_client_id`, zusätzlich Format geprüft | S5 |
| `tests/simulator/test_teilprozesse.py` | `test_zehn_unabhaengige_prozesse` | erwartete Client-IDs über `simulator_client_id`; Import `topics` | S5 |

Unverändert gültig: `test_client_ids_bleiben_hoechstens_23_zeichen` und `test_client_id_grenze_mit_maximaler_basis`.
Sie prüfen die alte Funktion `client_id` mit 12 Zeichen; diese bleibt für Hilfsclients erhalten.

### 5.4 Während der Umsetzung gefundene Fehler

| Nr. | Befund | Behebung |
|---|---|---|
| F1 | Realer Test: erwartete die Nachrichten in Sendereihenfolge. In 1 von 3 Läufen scheiterte er. MQTT sichert die Reihenfolge nicht über verschiedene QoS-Stufen hinweg zu; in einem späteren Lauf kam eine Nachricht nachweislich anders an (`reihenfolge_wie_gesendet: false`). | Test ordnet über das Topic zu; danach 10/10 Läufe OK. Kein Fehler des Monitors. |
| F2 | Realer Test: erwartete die Mosquitto-Logzeile «Client … disconnected»; Mosquitto 2.1 schreibt sie anders. | Prüfung auf das Paket `Received DISCONNECT from ga-dz-…`. |
| F3 | Eigener Test M13 schnitt den langen Payload genau an einer Zeichengrenze; der Fall «Schnitt im Zeichen» wurde nicht durchlaufen. | Payload um ein Byte verschoben. |
| F4 | Eigener Test M10: Der Fake löste bei `publish` nur eine Ausnahme aus, die ein Rückruf abgefangen hätte. | Fake protokolliert den Aufruf vorher; Gegenprobe bestätigt. |
| F5 | `monitor.js`: Ein Reiterwechsel oder «Pause» während einer laufenden Abfrage hätte eine zweite Timer-Kette erzeugen können. | Laufnummer je Kette; nur die neueste plant weiter. |

## 6. GUI-Prüfung im echten Fenster (06.12.2026)

Echte Dozenten-Anwendung (pywebview/WebView2, `app.vorbereiten`, `fenster_erstellen`, `monitor_starten`) mit
temporärer Datenbank und umgeleitetem `LOCALAPPDATA`; eigene Mosquitto-Instanz nur auf `127.0.0.1:1883`; Topic-Basis
mit **32 Zeichen**; echter Simulator für Team 1. Bedient wurde die Oberfläche über `evaluate_js` aus dem Prüfthread
(nicht aus dem Monitor). Das Prüfskript liegt im Arbeitsordner und wird nicht versioniert. Ergebnis: **19/19**
im dritten Lauf.

| Nr. | Prüfung | Ergebnis |
|---|---|---|
| G1–G4 | Reiter aktiv; Status «verbunden seit …»; Client-ID `ga-dz-<8 Hex>` bei 32-Zeichen-Basis; Abo `<basis>/+/#` | OK |
| G5–G6 | Simulator gestartet; Messwerte mit Team 1 / Simulator erscheinen | OK |
| G7–G8 | neueste oben; Binär als `[binär, 2 Bytes] ff 00`; `<b>fett</b>` als Text, kein HTML-Element; QoS 2 | OK |
| G9–G11 | Pause: Anzeige steht, Hinweis «3 neue Nachricht(en) warten»; Fortsetzen: genau 3 neue Zeilen, keine doppelt | OK |
| G12–G13b | Basis im Reiter «Simulatoren» geändert: keine Zeile der alten Basis mehr, neue Client-ID, verbunden; gespeicherte Meldung beim Abonnieren mit «Retained: ja» | OK |
| G14 | Wechsel zu «Mappings»: Monitor ausgeblendet | OK |
| G15–G18 | Mosquitto-Log: Simulator als `ga-t1-sim-<8 Hex>` (S5 real), kein `PUBLISH` vom Monitor, `DISCONNECT` nach dem Schliessen; Broker beendet, Port frei | OK |

Die beiden ersten Läufe scheiterten an falschen Erwartungen des Prüfskripts, nicht an der Anwendung. Lauf 1, G7:
Eine retained veröffentlichte, aber live weitergeleitete Nachricht trägt nach MQTT 3.1.1 das Retain-Flag 0; der
Monitor zeigte richtig «nein». Lauf 2, G12: Die neue retained Testmeldung erschien sofort nach dem Wechsel, die Tabelle
war deshalb nie leer. Die Bildschirmaufnahme wurde gesichtet: Spalten, Status, Darstellung korrekt. Eine manuelle
Prüfung durch den Auftraggeber (Bedienung von Hand, Skalierung) ist **nicht** erfolgt.

## 7. Bekannte Einschränkungen und offene Punkte

| Nr. | Punkt |
|---|---|
| E1 | Retain-Flag: angezeigt wird das Flag, wie der Broker die Nachricht zustellt. Live weitergeleitete Nachrichten tragen immer «nein»; «ja» erscheint nur für gespeicherte Meldungen beim (Wieder-)Abonnieren (MQTT 3.1.1). |
| E2 | Bei mehr als etwa 500 Nachrichten pro Sekunde holt die Anzeige im Sekundentakt nicht auf; der Puffer überschreibt die ältesten, die Oberfläche meldet die Zahl der nicht angezeigten Nachrichten. |
| E3 | Keine Filter, keine Suche, kein Export (nicht gefordert). Die Anzeige hält höchstens 2000 Zeilen. |
| E4 | Zwei Dozenten-Anwendungen mit derselben Basis auf verschiedenen Rechnern hätten dieselbe Client-ID und würden sich gegenseitig trennen (wie bei der Bridge, F-F). |
| E5 | Die angezeigte QoS ist min(QoS Sender, 2), also die QoS des Senders. |
| E6 | Mosquitto unter Windows wird im realen Test mit `terminate()` beendet (ohne Persistenz, nur Testinstanz). |
| OA-3 | bleibt offen (Entscheid Nr. 4). **Nachtrag 29.12.2026:** Entscheid 09.12.2026 (E-R-8): bekanntes Verhalten, nicht ändern, nur dokumentieren. |
| OP-1 | Manuelle Bedienprüfung des Reiters durch den Auftraggeber (inkl. S4, Skalierung) ausstehend. **Nachtrag:** für den MQTT-Monitor einschliesslich Fenstergrössen erledigt (Kapitel 10, 6/6); S4 bleibt offen. **Nachtrag 29.12.2026:** S4 am 28.12.2026 geprüft, bestanden mit Befund; der Reiter «MQTT-Monitor» war in den Zellen der Dozenten-Anwendung bei 100, 125 und 150 % enthalten, die S4-Befunde betreffen ihn nicht (Befund 5 betrifft den Vorlagen-Editor). OP-1 damit **erledigt**. Belege: [S4-Rückmeldung](nachweise/S4/rueckmeldung.md) (Commit `4b1ff61`). |
| OP-2 | `docs/bedienung/dozent.md` beschreibt nur Broker und MQTT-Monitor; Mappings und Simulatoren sind noch nicht beschrieben. **Nachtrag:** erledigt; Anleitung vervollständigt und versioniert (Commit `b43f8f9c98f49dfcfe4b71b8221b145a30a1f857`, gepusht). |
| OP-3 | README-Projektstand und Budgetangaben in README/CLAUDE.md nicht nachgeführt (nur nach Freigabe). |
| OP-4 | Versionierung (Commit, Push) erst nach Review und gesonderter Freigabe. **Nachtrag:** Review und lokaler Commit freigegeben und durchgeführt (Kapitel 11); Push nach gesonderter Freigabe als Fast-Forward von `e8f95fe` auf `47ec7d3` durchgeführt. **Nachtrag:** Push nach gesonderter Freigabe durchgeführt (`e8f95fe..47ec7d3`). |

## 8. Aufwand

Geschätzt **1,0 Arbeitstage** (06.12.2026, KI-gestützt): Umsetzung etwa 0,5, Tests, reale Prüfung und GUI-Prüfung
etwa 0,3, Dokumentation etwa 0,2. Wie dieser Aufwand dem Budget zugeordnet wird (vor dem 07.12.2026 geleistet),
legt der Auftraggeber fest.

## 9. Integrität

Vor dem Abschluss geprüft (Kapitel 10 des Schlussberichts im Chat): vier Originaldateien und ETS-Datei mit
unveränderten SHA-256-Werten, `bewertung/` unverändert und nicht versioniert, keine Git-Schreiboperation (Stand vor
dem Abschlussreview; Versionierung in Kapitel 11).

## 10. Manuelle GUI-Abnahme (06.12.2026)

Auftrag «AP5.3 – Manuelle GUI-Abnahme des MQTT-Monitors». Dieses Kapitel ergänzt Kapitel 6 und ersetzt es nicht: Die
automatisierte GUI-Prüfung (19/19) bleibt unverändert gültig. Hier ist die Bedienung von Hand durch den Auftraggeber
dokumentiert. Claude Code hat jeden Schritt vorbereitet, Testnachrichten gesendet und Protokolle sowie
Bildschirmaufnahmen ausgewertet.

### 10.1 Testumgebung

| Punkt | Stand |
|---|---|
| Broker | eigene Mosquitto-Instanz 2.1.4, nur `127.0.0.1:1883`, anonym, ohne Persistenz, `log_type all`; Windows-Dienst gestoppt |
| Anwendung | unveränderter Arbeitsstand (SHA-256 aller AP5.3-Dateien vorher und nachher gleich), umgeleitetes `LOCALAPPDATA` mit Testdatenbank (Schema 3) |
| Topic-Basen | `AP53-Abnahme-A`, für M4 `AP53-Abnahme-B` (zweites Profil auf demselben lokalen Broker) |
| Testsender | eigenes Hilfsskript im Arbeitsordner (nicht versioniert), Client-ID `ap53-abn-pub-<hex>`, nur eigene Test-Topics |
| Nicht verwendet | externe Broker, KNX-Telegramme, Bridge, KNX Virtual (lief nicht) |
| Abweichung | MQTT Explorer des Auftraggebers war als passiver Beobachter verbunden (`#`, `$SYS/#`, keine Veröffentlichung); vom Auftraggeber ausdrücklich zugelassen, bei der Auswertung ausgeblendet |

### 10.2 Ergebnisse

| Schritt | Prüfung | Nachweis | Ergebnis |
|---|---|---|---|
| M1 | Monitor öffnen, automatisch verbunden (`ga-dz-aa2d2ccc`, Abo `AP53-Abnahme-A/+/#` QoS 2, ohne Last Will); eine Nachricht mit Zeit (ms, Tooltip), Team 1, Simulator, Topic, Payload, QoS 1, Retained «nein» | Sichtprüfung, Broker-Log, Bild | **bestanden** |
| M2 | 7 Nachrichten (QoS 0/1/2, Text, Umlaute, leer, binär, ohne Team, retained gesendet): Reihenfolge wie vom Broker weitergeleitet, nichts vertauscht oder gekürzt, Team/Art/QoS korrekt; live weitergeleitete retained Nachricht zeigt «nein» | Sichtprüfung, Broker-Log, Bild | **bestanden** |
| M3 | Pause: Anzeige steht (8 Zeilen), Empfang läuft weiter (Puffer 13), Hinweis «5 neue Nachricht(en) warten»; Fortsetzen: genau 5 neue Zeilen in richtiger Reihenfolge, keine doppelt, kein Verlust | Sichtprüfung, Broker-Log, 3 Bilder | **bestanden** |
| M4 | Basis A → B gespeichert: `DISCONNECT` der alten Verbindung, Anzeige geleert, neue Verbindung `ga-dz-1b31f04c` mit Abo auf B; gespeicherte Meldung mit «ja»; Nachricht auf Basis A nach dem Wechsel erscheint nicht | Sichtprüfung, Broker-Log, App-Log, 2 Bilder | **bestanden** |
| M5 | Fenster über X geschlossen: «MQTT-Monitor beendet», Exit-Code 0, `DISCONNECT`, kein Restprozess; Neustart: automatisch verbunden, keine alten Nachrichten, nur die vom Broker gespeicherte Meldung, Live-Nachricht erscheint | Sichtprüfung, App-Log, Broker-Log, Prozessliste, Bild | **bestanden** |
| M6 | Fenster 1721 × 1028 und 1024 × 759 (aussen, 100 % Skalierung, Toleranz ±10 px): lesbar, Tabelle bis zur letzten Zeile scrollbar, Reiter, «Pause» und Statuszeile erreichbar, keine Überlappung; lange Topics und Payloads brechen in der Spalte um; `min_size` 1024 × 700 greift | Sichtprüfung, Messung, 2 Bilder | **bestanden** |

**Gesamtergebnis: 6/6 bestanden.** Der Monitor hat während der ganzen Abnahme keine einzige Nachricht veröffentlicht
(`Received PUBLISH from ga-dz-…`: 0).

### 10.3 Beobachtungen und Abweichungen

| Nr. | Beobachtung | Bewertung |
|---|---|---|
| B1 | M3: Die erste Rückmeldung bezog sich auf den Pausenzustand, «Fortsetzen» wurde erst danach geklickt. Die Bildschirmaufnahme zeigte deshalb zunächst noch die Pause; nach Rückfrage bestätigte eine zweite Aufnahme das Ergebnis. | Ablauf, kein Fehler |
| B2 | M4: «Späte Callbacks werden verworfen» ist von Hand nur indirekt prüfbar (nach dem Wechsel keine Zeile der alten Sitzung). Das gezielte Wettrennen deckt der automatisierte Test ab. | Grenze der manuellen Prüfung |
| B3 | M4: Die retained Testmeldung für Basis B wurde vor Abschluss von M3 gesendet. Sie lag auf der nicht abonnierten Basis B und wurde dem Monitor nicht zugestellt (Broker-Log). | ohne Einfluss |
| B4 | M5: Der Sender zielte ursprünglich auf Basis A; da nach M4 Basis B gespeichert war, wurde die Live-Probe auf Basis B gesendet. | ohne Einfluss |
| B5 | M6: Die Fensterhöhe liess sich mit dem Hilfsskript (`SetWindowPos`) nicht setzen (blieb 2527 px); von Hand liess sich das Fenster normal verkleinern. Die Grössen wurden deshalb von Hand eingestellt und nachgemessen. | Werkzeugbefund, nicht Anwendung |
| B6 | M6: «Team 10» bricht in der Spalte «Team» auf zwei Zeilen um. | kosmetisch, lesbar; keine Änderung |

Abweichungen zur automatisierten Prüfung (Kapitel 6): keine widersprüchlichen Ergebnisse. Zusätzlich manuell geprüft
wurden die Bedienung von Hand, Reihenfolge über mehrere QoS-Stufen, leere, lange und binäre Payloads, Neustart der
Anwendung und die Fenstergrössen. Nicht Teil dieser Abnahme: echter Simulator, Bridge und S4. Punkt OP-1 (Kapitel 7)
ist damit für den MQTT-Monitor erledigt; S4 bleibt dort offen.

### 10.4 Bereinigung und Integrität

Retained Testmeldungen gelöscht und mit einem Kontroll-Abonnement auf beide Test-Basen geprüft (nichts mehr
gespeichert). Anwendung regulär geschlossen, Mosquitto-Testinstanz beendet (ohne Persistenz, wie E6), danach kein
Mosquitto- und kein Python-Prozess mehr, Port 1883 frei, Dienst weiterhin gestoppt. Keine fremden Topics verändert.
Vier Originaldateien, ETS-Datei und `bewertung/` mit unveränderten SHA-256-Werten; keine Git-Schreiboperation.

## 11. Abschlussreview und lokale Versionierung (06.12.2026)

Auftrag «AP5.3 – Abschlussreview, gezielte Versionierung und lokaler Commit»; Push zu `origin` ausdrücklich nicht
freigegeben.

- **Review:** vollständiger Diff von Code, Tests und Dokumentation gelesen; kein funktionaler Befund. Zwei
  Dokumentationsbefunde wurden auf Entscheid des Auftraggebers vor dem Commit behoben: Docstring von
  `src/dozent/app.py` (Fortsetzungszeile von Punkt 7 wieder an ihrer Stelle; Punkt 3 «Migration 1 oder 2 → 3») und
  dieses Protokoll (Status, OP-1, OP-4, Kapitel 9, dieses Kapitel).
- **Umfang:** 31 Dateien – 23 geänderte und 8 neue (Kapitel 3). Die im Auftrag genannte Zahl von 9 neuen Dateien
  entstand, weil `git status` den nicht versionierten Ordner `bewertung/` als neunten Eintrag zeigt; er gehört nicht zu
  AP5.3 und wird nicht versioniert. Angepasste bestehende Testdateien: 8 (Kapitel 5.3).
- **Staging:** jede Datei einzeln mit `git add <datei>`; kein `git add .` oder `git add -A`.
- **Commit:** genau ein lokaler Commit «AP5.3: MQTT-Monitor und S5 abschliessen» auf `main`; die Commit-ID steht im
  Git-Verlauf (ein Commit kann seine eigene ID nicht enthalten). Kein Push, kein Branchwechsel, kein Rebase, Merge,
  Reset oder Clean.
- **Integrität:** vier Originaldateien, ETS-Datei und `bewertung/` vor und nach dem Commit mit unveränderten
  SHA-256-Werten; Protokolle von AP5.2 und AP7.7 unverändert.

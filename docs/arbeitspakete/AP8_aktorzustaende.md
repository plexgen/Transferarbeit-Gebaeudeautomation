# AP8 – KNX-Aktorzustände in der Dozenten-Anwendung (Reiter «Zustände»)

| | |
|---|---|
| **Datum** | 07.12.2026 |
| **Status** | **abgeschlossen.** Etappen 8.1–8.5 umgesetzt; fachliche Abnahme und Freigabe für Commit und Push durch den Auftraggeber am 07.12.2026 (Kapitel 11) |
| **Auftrag** | «AP8 – Konzeptfreigabe und Start Etappe 8.1» und «AP8 – Erweiterte Umsetzungsfreigabe und autonomer Arbeitsmodus» (07.12.2026) |
| **Grundlagen** | [Konzept AP8, 2. Fassung](AP8_konzept_aktorzustaende.md) mit den Entscheiden T-1 bis T-9 und der Ergänzung «unbekannte Topics höchstens 500 Zeichen»; Gesamtarchitektur 3.4, 5.2; Entscheide E6, E11; Protokoll AP5.3 |
| **Nicht im Umfang** | Schalten aus der Dozenten-Anwendung, Verlauf, Speicherung von Zuständen, Zustandsabfrage durch die Bridge, Simulatorzustände, gleichzeitiger Mehrteamtest (AP9), OA-3, S4 (Konzept Kapitel 8) |

## 1. Umgesetzte Funktionen

**Zustandsablage im MQTT-Monitor (Etappe 8.1, `src/dozent/monitor.py`):**
- Der bestehende Monitor (eine Verbindung, Abonnement `<basis>/+/#`) wertet zusätzlich jede Nachricht auf
  `…/team<n>/…/status` (Bridge-Status eines Aktors) und `…/team<n>/bridge/status` (Online-Status der Bridge) aus.
  Es entsteht keine zweite Verbindung; der Monitor sendet weiterhin nichts.
- Je Team und relativem Topic wird der letzte Wert mit Zeit, QoS, Quelle (`live` oder `gespeichert` bei
  `retain = 1`), Anzahl und einer fortlaufenden Folgenummer gehalten, nur im Arbeitsspeicher.
- Jede Meldung mit Inhalt ersetzt den Eintrag (T-2). Eine leere Meldung entfernt ihn, unabhängig vom
  Retain-Kennzeichen, und erhöht den Zähler `leer` (T-3).
- Die Ablage wird bei jeder erfolgreichen Verbindung geleert (auch nach einer Wiederverbindung); Ablage und Zähler
  werden bei Broker-/Basiswechsel und beim Beenden geleert. Rückrufe alter Sitzungen ändern nichts.
- Begrenzung je Team auf 500 Topics mit geschützten Plätzen (T-1): bekannte meldende Topics aus dem Team-Mapping
  belegen ihre Plätze immer; für unbekannte Topics bleiben `500 − Anzahl bekannte` Plätze. Weitere unbekannte
  Topics werden verworfen und gezählt (`verworfen`), unbekannte Topics über 500 Zeichen ebenfalls. Verkleinert eine
  Mapping-Änderung den Platz, werden die zuletzt aufgenommenen unbekannten Einträge entfernt (`verdraengt`).
- Regel «veraltet» (T-4, Konzept 2.4) in `veraltet_bestimmen`: `keine_verbindung` (Monitor getrennt) vor
  `bridge_offline` (Bridge nicht online oder unbekannt) vor `nicht_bestaetigt` (gespeicherte Meldung oder live vor
  der letzten Online-Meldung der Bridge empfangen); sonst bestätigt. Keine zeitliche Alterung.
- `zustaende(team)` liefert eine Momentaufnahme: Details des gewählten Teams und eine Übersicht aller zehn Teams
  (Bridge-Status, Anzahl bekannter und unbekannter Einträge, Zähler) unter derselben Sperre (P4).

**API (Etappe 8.2, `src/dozent/api.py`, `src/dozent/app.py`):**
- Neue, nur lesende Methode `zustaende_abrufen(team)` im E11-Format. Sie liest das Team-Mapping aus der Datenbank,
  ordnet die Zustände den meldenden Zuordnungen (`knx_zu_mqtt`, `bidirektional`, T-5) zu (Bezeichnung, Topic, GA,
  DPT, Richtung, aktiv) und listet die übrigen Topics gesondert mit Grund: `kein_mapping`, `nicht_im_mapping`,
  `nur_sendend`, `mapping_fehler`.
- Mapping-Abgleich (T-9, Konzept 2.7): Die API teilt dem Monitor die bekannten meldenden Topics aller zehn Teams mit:
  beim Start (in `app.vorbereiten`, vor dem ersten Verbinden), nach jeder erfolgreichen Mapping-Änderung über die
  sechs Methoden `team_mapping_speichern`, `team_mapping_loeschen`, `vorlage_zuweisen`, `vorlage_uebernehmen`,
  `auf_vorlage_zuruecksetzen`, `import_uebernehmen`, und als Absicherung bei jedem Abruf für das gewählte Team.
  Ein Fehler beim Abgleich wird nur protokolliert und ändert die Antwort der Mapping-Methode nicht.

**Oberfläche (Etappe 8.3, `src/web/`):**
- Vierter Reiter «Zustände» mit Teamauswahl (Standard Team 1, keine Speicherung, T-6). Die Auswahlliste zeigt für
  alle zehn Teams den Bridge-Status und «Hinweise», wenn Zähler gesetzt sind.
- Kopfbereich: Bridge (Status, Quelle, Empfangszeit), Team-Mapping (Name, Version), Monitor (Zustand, Topic-Basis),
  Hinweise (keine Verbindung, verworfen, verdrängt, leer).
- Tabelle der meldenden Zuordnungen: Bezeichnung, Gruppenadresse, DPT, Wert, Empfangen, Quelle, Hinweis. Veraltete
  und unbestätigte Werte sind immer mit Text gekennzeichnet, nicht nur mit Farbe.
- Tabelle «Nicht im Team-Mapping» nur bei Bedarf: Topic, Wert, Empfangen, Quelle, Grund, Hinweis.
- Abfrage im Sekundentakt nur bei sichtbarem Reiter (setTimeout-Kette, keine Überlappung); Anzeige nur über
  `textContent`; einzige Bedienung ist die Teamauswahl.

## 2. Entscheide (07.12.2026)

| Nr. | Gegenstand | Entscheid |
|---|---|---|
| P1–P4 | Review der 1. Fassung (gespeicherte Meldungen nach Wiederverbindung, leere Meldungen, Schutz der 500 Topics, Bridge-Status aller Teams) | in die 2. Fassung eingearbeitet und freigegeben |
| T-1 … T-9 | technische Einzelentscheidungen (Konzept Kapitel 9) | jeweils gemäss Empfehlung freigegeben |
| Ergänzung | unbekannte Topics mit mehr als 500 Zeichen | werden verworfen und gezählt (akzeptiert) |
| Freigabe | Änderung `tests/dozent/test_api.py` (Positivliste der öffentlichen Methoden um `zustaende_abrufen` ergänzt) | «Freigeben» (Haltepunkt während 8.2, Kapitel 5.3) |
| Arbeitsmodus | Etappen 8.2–8.5 ohne Zwischenfreigabe, Haltepunkte und Schutzregeln gemäss Auftrag | erteilt am 07.12.2026 |

## 3. Dateien

| Datei | Art | Änderung |
|---|---|---|
| `src/dozent/monitor.py` | geändert | +202 Zeilen, nur Ergänzungen: Konstanten, `ZustandsFehler`, `veraltet_bestimmen`, Ablage, Abgleich, `zustaende()`; Aufruf der Zustandsauswertung in `_nachricht()` in eigenem `try`-Block nach dem Ringpuffer; Leeren in `_verbunden()`, `konfigurieren()`, `stoppen()` |
| `src/dozent/api.py` | geändert | +132/−8: `zustaende_abrufen`, Abgleich-Hilfsfunktionen; die sechs Mapping-Methoden geben ihre Antwort über `_mit_abgleich(...)` zurück (8 Zeilen ersetzt, Verhalten unverändert) |
| `src/dozent/app.py` | geändert | +1 Zeile: Abgleich in `vorbereiten` vor dem Monitorstart |
| `src/web/index.html` | geändert | +45: Skript `zustaende.js`, Reiter «Zustände», Bereich `bereich-zustaende` |
| `src/web/zustaende.js` | neu | 254 Zeilen: Logik des Reiters |
| `src/web/simulatoren.js` | geändert | +1 Zeile: Reiterumschaltung |
| `src/web/style.css` | geändert | +26: Darstellung des Reiters |
| `tests/dozent/test_ap8_zustaende.py` | neu | 40 Tests (Z1–Z14 mit Z5a, Z5b, Z8a, Z8b, Z11a) |
| `tests/dozent/test_api.py` | geändert (freigegeben) | +2/−1: `OEFFENTLICH_ZUSTAENDE` und Aufnahme in `OEFFENTLICH` |
| `tests/dozent/gui_selbsttest.py` | geändert | +297/−1: Fälle GZ1–GZ6 mit Hilfsfunktionen; Monitor des Selbsttests mit Fake-Client (1 Zeile in `main` ersetzt, Kapitel 8) |
| `docs/arbeitspakete/AP8_konzept_aktorzustaende.md` | neu | Konzept, 2. Fassung |
| `docs/arbeitspakete/AP8_aktorzustaende.md` | neu | dieses Protokoll |
| `docs/arbeitspakete/nachweise/AP8/` | neu (T-8) | 16 Bildschirmaufnahmen und `BILDER.md` |
| `docs/bedienung/dozent.md` | geändert (T-7) | neues Kapitel 7 «Reiter ‹Zustände›»; Fehlerbehebung wird Kapitel 8 |
| `docs/architektur/gesamtarchitektur.md` | geändert (T-7) | Kapitel 1 und 2 nachgeführt |

Nicht verändert: `original/`, die ETS-Datei, `src/simulator/`, `src/bridge/`, `src/common/`,
`src/dozent/mappings.py`, das Datenbankschema (Schema-Version 3), `bewertung/` (Kapitel 10).

## 4. Technische Architektur

```
Paho-Thread ──► MqttMonitor._nachricht ──► Ringpuffer (unverändert, AP5.3)
                                     └──► _zustand_uebernehmen ──► Ablage je Team (Sperre _sperre)
API-Thread  ──► Api.zustaende_abrufen ──► Datenbank (Team-Mapping) ──► Absicherung bekannte Topics
                                     └──► MqttMonitor.zustaende(team) (Momentaufnahme)
Mapping-Methoden (6) ──► _mit_abgleich ──► MqttMonitor.bekannte_topics_setzen (alle 10 Teams)
Oberfläche  ──► zustaende.js (Sekundentakt, nur sichtbar) ──► zustaende_abrufen
```

Der Monitor kennt keine Datenbank; die API liefert ihm nur Mengen relativer Topics (T-9). Die Reihenfolge im Abruf
ist: Datenbank lesen → Absicherung → Momentaufnahme des Monitors, damit Anzeige und Platzvergabe dasselbe Mapping
verwenden.

## 5. Tests

### 5.1 Neue automatisierte Tests (Python 3.14, venv, `-B`)

| Etappe | Tests | Ergebnis |
|---|---|---|
| 8.1 | Z1, Z2, Z3, Z4, Z5, Z5a, Z5b, Z8, Z8a, Z9, Z10, Z11, Z11a (24 Tests) | grün, 2 Läufe; `test_ap5_3_monitor.py` unverändert grün, 2 Läufe |
| 8.2 | Z6, Z7, Z8b, Z12, Z13 (12 Tests) | grün, 2 Läufe |
| 8.3 | Z13, Z14 statisch (4 Tests) | grün, 2 Läufe |

Mutationsproben (danach jeweils auf die Sicherung zurückgesetzt): 8.1 vier gezielt eingebaute Fehler im Monitor,
erkannt von 3, 5, 3 bzw. 6 Tests; 8.2 drei Fehler in der API, erkannt von 4, 3 bzw. 8 Tests.

### 5.2 GUI-Selbsttest (`tests/dozent/gui_selbsttest.py`, echtes Fenster)

| Lauf | Ergebnis |
|---|---|
| 1 | 103/103 (97 bestehende Fälle + GZ1–GZ6) |
| 2 | 103/103 |

Der einzige «Traceback» in der Ausgabe ist der beabsichtigte Fall G12. GZ6 prüft zusätzlich die kleinste
Fenstergrösse (1024 × 700 eingestellt, gemessen 1010 × 663 CSS-Pixel): Reiter, Teamauswahl und Tabelle bleiben
erreichbar (Risiko R-6).

### 5.3 Vollständige Regression (`tests/LIESMICH.md` 3.1, je zwei Läufe)

| Bereich | Lauf 1 | Lauf 2 |
|---|---|---|
| Grundlagen | 312 OK | 312 OK |
| Bridge | 539 OK | 539 OK |
| Bridge-GUI | 146 OK | 146 OK |
| Dozenten (inkl. AP5.3, `test_api.py`, AP6, AP8) | 296 OK | 296 OK |
| Simulator | 36 OK | 36 OK |

`pip check`: «No broken requirements found.» Keine Pakete installiert.

**Haltepunkt während 8.2:** Nach dem Hinzufügen von `zustaende_abrufen` schlugen in `test_api.py` die Tests
`test_nur_vorgesehene_methoden_oeffentlich` und `test_pywebview_freigaberegel…` fehl, weil sie die öffentlichen
Methoden abschliessend aufzählen. Die Ergänzung der Liste wurde dem Auftraggeber vorgelegt und freigegeben; sonst
wurden keine bestehenden Tests geändert.

### 5.4 Während der Umsetzung gefundene Fehler

| Nr. | Fehler | Behebung |
|---|---|---|
| F1 | GUI-Selbsttest Lauf 1: GZ2 erwartete für Team 2 den Grund «kein Team-Mapping», frühere Fälle hatten Team 2 aber bereits ein Mapping gegeben; GZ3–GZ5 scheiterten als Folgefehler (99/103) | erwarteter Grund aus dem aktuellen Team-Mapping bestimmt; GZ3–GZ5 warten zu Beginn auf den geladenen Reiter; danach 103/103 |
| F2 | Prüfung der kleinsten Fenstergrösse (R-6) fehlte in GZ6 | ergänzt |

## 6. Realtest R1–R11 (07.12.2026)

### 6.1 Testumgebung

- KNX Virtual mit dem ETS-Testprojekt läuft durchgehend (Hinweis des Auftraggebers).
- Lokaler Mosquitto `127.0.0.1:1883`, anonym, **ohne Persistenz**, temporäre Konfiguration; nie ein öffentlicher
  Broker.
- **Eine** Bridge Team 1, eingerichtet mit `python -m bridge --einrichten` in einem temporären Teamordner ausserhalb
  von OneDrive; Mapping `config/test/mehrteam_v3_team1.json` (Büro: Schalten `0/0/1`, Status `0/0/2`, DPT 1.001),
  übernommen wie in der Bridge-Oberfläche. Die Bridge lief im Prozess des Testwerkzeugs; ein Sendewächter hätte jeden
  KNX-Sendeversuch der Bridge als Abbruch gemeldet (es gab keinen).
- Echte Dozenten-Anwendung (`src/dozent/app.py --db …`) mit eigener Test-Datenbank: Broker `127.0.0.1:1883`,
  Topic-Basis `B-TGA-23-T-a` (wie `--einrichten`), Team-Mapping 1 per Import derselben Datei.
- Bedienung der Anwendung (Reiter, Teamauswahl) über Windows UI Automation; Bildschirmaufnahmen des Fensters;
  passiver MQTT-Beobachter und Hilfsskript (nur lokaler Broker) für R8/R9. Werkzeug, Konfiguration und Protokoll lagen
  im temporären Arbeitsordner und sind nicht Teil des Repositorys.
- Mitwirkung des Auftraggebers: «Büro» in KNX Virtual schalten (sechs Schaltungen).

### 6.2 Ergebnisse (Lauf 5)

| Nr. | Schritt | Beobachtet | Ergebnis |
|---|---|---|---|
| R1 | Anwendung, Reiter «Zustände», Team 1, Bridge nicht gestartet | Bridge «unbekannt – noch keine Meldung der Bridge»; Büro Status «kein Wert» | ✅ |
| R2 | Bridge starten | «online (live, empfangen 20:44:42)» ≈ 0,1 s nach dem Start; Auswahl «Team 1 · Bridge online», übrige Teams «unbekannt» | ✅ |
| R3 | «Büro» zweimal schalten | `ON` live, bestätigt (20:45:53); danach `OFF` live, bestätigt (20:46:25); Anzeige innerhalb der Abfrage im Sekundentakt | ✅ |
| R4 | Anwendung schliessen und neu starten, Bridge läuft weiter | Bridge «online (gespeicherte Meldung)»; `OFF` «gespeicherte Meldung» mit «seit Bridge-Start nicht bestätigt»; nach Schaltung `ON` live, bestätigt | ✅ |
| R5 | Mosquitto beenden, nach ≈ 12 s neu starten | während der Trennung «unterbrochen – Wiederverbindung läuft», Hinweis «Keine Verbindung zum Broker – die Anzeige ist nicht aktuell.», Wert sichtbar mit «keine Verbindung zum Broker – letzter bekannter Wert»; nach der Wiederverbindung «kein Wert» (kein bestätigter Wert aus der Zeit vor der Trennung); nach Schaltung `OFF` live, bestätigt | ✅ (B2) |
| R6 | Bridge beenden | «offline (live)»; Wert «veraltet – Bridge nicht online»; Auswahl «Team 1 · Bridge offline» | ✅ |
| R7 | Bridge wieder starten | «online (live)»; bestehender Wert «seit Bridge-Start nicht bestätigt»; nach Schaltung `ON` live, bestätigt | ✅ |
| R8 | leere retained Meldung auf das Büro-Status-Topic | «kein Wert»; Hinweis «1 leere Meldung(en) empfangen – betroffene Werte entfernt («kein Wert»).»; MQTT-Monitor zeigt «(leer)» | ✅ |
| R9 | Testnachricht `42` auf `Test/AP8/Fremdtopic/status` von Team 2 | nur bei Team 2 unter «Nicht im Team-Mapping (1)», Grund «kein Team-Mapping»; bei Team 1 nicht sichtbar | ✅ (B3, B4) |
| R10 | Reiter «MQTT-Monitor» parallel | alle Nachrichten des Tests sichtbar (Online-/Offline-Meldungen, Werte, leere Meldung, Testnachricht), 2 Verbindungen, 1 Wiederverbindung, 1 Unterbrechung | ✅ |
| R11 | Aufräumen | retained Test-Topics gelöscht (Prüfclient: keine retained Meldungen übrig); keine `…/set`-Nachricht im ganzen Test; Broker beendet, Port 1883 frei; keine Python- oder Mosquitto-Prozesse übrig; Sperrdatei der Bridge erneut sperrbar (frei); Prüfsummen unverändert | ✅ |

Nachweise: 16 Aufnahmen unter [nachweise/AP8](nachweise/AP8/BILDER.md).

### 6.3 Beobachtungen und Abweichungen

| Nr. | Beobachtung | Bewertung |
|---|---|---|
| B1 | Läufe 1–4 wurden vor R3 wegen Fehlern **im Testwerkzeug** abgebrochen und jeweils vollständig bereinigt: relativer Ausgabepfad (die Bridge lehnte den Teamordner in OneDrive zu Recht ab), Fenstersuche (der venv-Starter `python.exe` startet den Interpreter als Kindprozess), Reiter-Knöpfe nur mit Toggle-Muster (wegen `aria-pressed`), Konsolenkodierung | kein Fehler der Anwendung; Werkzeug korrigiert, Lauf 5 vollständig |
| B2 | Nach dem Broker-Neustart (R5) erschien die Bridge als «online (gespeicherte Meldung)»: Die Bridge verband sich vor der Anwendung neu und veröffentlichte ihren Online-Status retained; die Anwendung erhielt ihn deshalb als gespeicherte Meldung | MQTT-Verhalten, korrekt gekennzeichnet; Werte gelten danach erst ab der nächsten Live-Meldung als bestätigt |
| B3 | Der Eintrag von Team 2 zeigt «veraltet – Bridge nicht online», weil für Team 2 keine Bridge gemeldet ist | gemäss Regel 2.4 («Bridge nicht online oder unbekannt») |
| B4 | Der erste automatische Versuch, Team 2 zu wählen, fand keine Einträge der Auswahlliste (UI Automation); die Wiederholung gelang | Bedienweg des Testwerkzeugs; die Anwendung zeigte keinen Fehler |
| B5 | Konzept R4 erwartet den Wert als «gespeicherte Meldung – seit Bridge-Start nicht bestätigt»; die Oberfläche zeigt «gespeicherte Meldung» in der Spalte «Quelle» und «seit Bridge-Start nicht bestätigt» in der Spalte «Hinweis» | gleiche Aussage in zwei Spalten |
| B6 | Realtest mit dem Mapping «Mehrteamtest V3 Team 1» statt «Testprofil» (Konzept 5.4) und mit der Bridge im Prozess des Testwerkzeugs (wie AP7.7) | gleiche ETS-Datei und gleiche meldende Zuordnung Büro Status `0/0/2`; die Bridge selbst ist unverändert |

## 7. Abnahmekriterien (Konzept 7.1)

| Nr. | Kriterium | Nachweis | Erfüllt |
|---|---|---|---|
| 1 | Reiter zeigt je Team Bezeichnung, GA, DPT, Wert, Empfangszeit, Quelle | Z7, GZ2, R1–R9 | ja |
| 2 | Bridge-Status aller zehn Teams und in der Kopfzeile aus derselben Momentaufnahme | Z11a, GZ2, R2, R6 | ja |
| 3 | Bestätigungsregeln; gespeichert «nicht bestätigt», Bridge nicht online und Unterbruch als veraltet, mit Text | Z5, Z5a, GZ3, R4–R7 | ja |
| 4 | Leere Meldung entfernt den Wert, keine behauptete Löschung | Z5b, GZ4, R8 | ja |
| 5 | Topics ohne meldende Zuordnung gesondert mit Grund; bekannte nie verdrängt; Zähler | Z6, Z8, Z8a, GZ4, R9 | ja |
| 6 | Eine Verbindung, sendet nichts, nur Arbeitsspeicher, 500 Topics je Team | Z8, Z13, R10, R11 (keine `/set`) | ja |
| 7 | MQTT-Monitor und übrige Funktionen unverändert | Regression 2 Läufe, GUI-Selbsttest 2 Läufe, R10 | ja (mit freigegebener Änderung `test_api.py`) |
| 8 | Z1–Z14 und GZ1–GZ6 grün, je zwei Läufe | Kapitel 5 | ja |
| 9 | Realtest R1–R11 bestanden und dokumentiert | Kapitel 6 | ja |
| 10 | Anzeige nur mit `textContent` | Z14, GZ5 | ja |
| 11 | Geschützte Bereiche unverändert; `pip check` ok; keine neuen Pakete | Kapitel 10 | ja |

## 8. Abweichungen vom Konzept

| Nr. | Abweichung | Begründung |
|---|---|---|
| A1 | `veraltet` wird in `veraltet_bestimmen` beim Erstellen der Momentaufnahme berechnet, ausserhalb der Sperre auf der Kopie | gleiche Daten, kürzere Sperrzeit; Ergebnis identisch |
| A2 | Unbekannte Topics über 500 Zeichen werden verworfen | Ergänzung, vom Auftraggeber akzeptiert |
| A3 | Die Momentaufnahme des Monitors enthält interne Felder (`folge`, `aufnahme`, `online_folge`); die API gibt nur die Felder in `_ZUSTANDSFELDER` weiter | Oberfläche erhält keine internen Daten |
| A4 | Zusätzlicher Grund `mapping_fehler`, wenn das Team-Mapping nicht lesbar ist | Fehlerfall Z12 ohne Ausfall der Anzeige |
| A5 | Die API nutzt die private Methode `MappingVerwaltung._team_mapping_oder_none` | `mappings.py` darf nicht geändert werden; nur lesender Zugriff |
| A6 | `test_api.py`: Positivliste ergänzt | freigegeben (Kapitel 2) |
| A7 | Der GUI-Selbsttest startet die Anwendung mit einem Monitor mit Fake-Client (`main`, 1 Zeile ersetzt) | GZ-Fälle speisen Nachrichten ohne Broker ein; die 97 bestehenden Fälle bleiben grün |
| A8 | GZ6 prüft zusätzlich die Fenstergrösse 1024 × 700 | Risiko R-6 |
| A9 | Realtest mit V3 Team 1 und Bridge im Werkzeugprozess (B6) | wie AP7.7 |

## 9. Bekannte Einschränkungen und offene Punkte

- Die Bridge fragt Zustände beim Start nicht ab; KNX-Schaltungen ohne laufende Bridge erscheinen nicht. Ein Wert
  bleibt «seit Bridge-Start nicht bestätigt», bis ein Telegramm eintrifft (R-3).
- Die Bridge-Konfiguration wird weiterhin manuell übergeben (E4). Weicht sie vom Team-Mapping in der Datenbank ab,
  erscheinen Topics unter «Nicht im Team-Mapping» oder Zuordnungen als «kein Wert» (R-1).
- Keine Speicherung über einen Neustart; nach dem Start sind nur gespeicherte Meldungen des Brokers sichtbar (R-7).
- Eine leere Live-Meldung ist von einer Löschmeldung nicht zu unterscheiden (R-10).
- Nach einer Wiederverbindung ist die Ablage einige Millisekunden leer (R-12).
- Gleichzeitige Bridges mehrerer Teams wurden nicht real getestet; das ist Teil von AP9 (Einschränkung G1 aus AP7.7).
- Volle DPI- und Fenstergrössenprüfung bleibt bei S4/OP-1.
- `README.md` (Projektstand) und `CLAUDE.md` §8 sind nicht nachgeführt (nicht im freigegebenen Dateiumfang); das
  folgt mit der Versionierung.

## 10. Integrität

| Prüfung | Ergebnis |
|---|---|
| ETS-Datei `config/test/KNX Virtual Schalter.knxproj` | SHA-256 `f24b546c…c1b4b2`, unverändert |
| `bewertung/` (Summe über alle Dateien) | `c27a9b1d…de961`, unverändert, nicht versioniert |
| `original/`, `src/simulator/`, `src/bridge/`, `src/common/`, `src/dozent/mappings.py` | keine Änderung laut `git status` |
| Datenbankschema | unverändert (Schema-Version 3, keine Änderung an `mappings.py` oder Migrationen) |
| `pip check` | ok; keine Pakete installiert |
| Zeilenenden `.py`/`.md` | LF |

## 11. Aufwand und Abschluss

Geplant (Konzept Kapitel 7): Umsetzung 1,70 AT (8.1 0,40 · 8.2 0,30 · 8.3 0,45 · 8.4 0,35 · 8.5 0,20), Konzept
0,35 AT, gesamt 2,05 AT. Der tatsächliche Aufwand wurde nicht gesondert erfasst; die Umsetzung erfolgte am
07.12.2026 in den geplanten Etappen. Davon Dokumentation: 8.5 (0,20 AT).

Abschluss: Der Auftraggeber hat AP8 am 07.12.2026 fachlich abgenommen und Commit und Push freigegeben
(Commit «feat(dozent): KNX-Aktorzustände je Team anzeigen (AP8)» auf `main`, Ausgangsstand `128222b`). Die
Nachführung von `README.md` und `CLAUDE.md` §8 folgt als separater Schritt.

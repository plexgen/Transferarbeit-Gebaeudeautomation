# AP7.2 – Mapping-Engine der Bridge: Protokoll

| | |
|---|---|
| **Arbeitspaket** | AP7 KNX-MQTT-Bridge, Schritt 7.2 (Mapping-Engine ohne Ein-/Ausgabe), Etappen 7.2a–7.2c |
| **Status** | **umgesetzt, getestet und formell abgenommen** (Etappen 7.2a, 7.2b und 7.2c; Abnahme durch den Benutzer am 26.11.2026); zum Zeitpunkt dieses Protokolls noch nicht versioniert; **Nachtrag 28.11.2026:** versioniert mit Commit `557090860796cad240d1b3caacda7f3ce08f5525` (26.11.2026) und in `origin/main` enthalten |
| **Datum** | 25.11.2026 |
| **Ausgangsstand** | `main` = `origin/main` = `9a760eb` (AP7.1 abgenommen und versioniert) |
| **Grundlage** | Detailkonzept [AP7_0c_detailkonzept.md](AP7_0c_detailkonzept.md), Fassung 8, Kapitel 0, 4, 5, 6, 10, 12; Entscheide O-7.2-1 bis O-7.2-13 und Option B (Kapitel 1.2, 1.3) |

---

## 1. Ziel und Abgrenzung

**Ziel:** eine generische Mapping-Engine **ohne Ein- und Ausgabe**, die jede gültige Mapping-Konfiguration
ausführt (Ebene C, Detailkonzept Kapitel 0): MQTT → KNX, KNX → MQTT, bidirektionale Zuordnungen, F3-Paare,
sechs DPT, Wertübersetzung nach E16, Rückkopplungsschutz S3 und eine Schnittstelle für Funktionsbausteine (P4)
ohne produktiven Baustein.

**Nicht Teil von AP7.2:** MQTT- und KNX-Verbindungen, Sendewerk, Warteschlange, Ratenbegrenzung, Lebenszyklus
(AP7.4); `bridge.json`, aktive Konfiguration nach E15, Ausgabe der Hinweise H1 und V-4 (AP7.3); Oberfläche
(AP7.5); Testprofil der Original-Bridge (AP7.6); Aktivierung von Bausteinen über das Mapping-Format (O-5);
produktive Bausteine (F4).

| Etappe | Inhalt | Freigabe |
|---|---|---|
| 7.2a | Datentypen, Engine-Tabelle, MQTT → KNX, KNX → MQTT, F3-Paare, sechs DPT, E16 | umgesetzt |
| 7.2b | Funktionsbausteine, S3-Filter, `tick(zeit)`, Sperren; danach Option B | umgesetzt |
| 7.2c | Isolationstests, Regression, dieses Protokoll | umgesetzt |

### 1.1 Dateien

| Datei | Inhalt | SHA-256 (Prüfzeitpunkt) |
|---|---|---|
| `src/bridge/__init__.py` | Paketbeschreibung | `9e39925750e90a88d7098a362298800d863db0ebf1c33ae769160b1abd282822` |
| `src/bridge/engine.py` | Datentypen, Engine-Tabelle, `MappingEngine` | `6594a09b5e3d926d36bdf2c522acf8c5088155b89b371bce4e1e75d8518166ad` |
| `src/bridge/bausteine.py` | Schnittstelle der Funktionsbausteine | `55aa5167dff6e12e6b3903b310931adeca6eb3aacd229261d255398a58856798` |
| `tests/bridge/_pfad.py` | Suchpfad für die Tests | `6ec9d8a689f5638169e0f219aab2570a58f2ced9bd7fb124882768011a3e5ea5` |
| `tests/bridge/test_engine.py` | 42 Tests (7.2a) | `655044c65e6349a8840a518937446af9a8e7b0e2a7be3cbf15dcc0a59c440531` |
| `tests/bridge/test_bausteine.py` | 46 Tests (7.2b, Option B) | `84962dc4ad58fb521f4af846020b6bee01fc3d5f553826ae36a861b442f95d68` |
| `tests/bridge/test_isolation.py` | 21 Tests (7.2c) | `b9f72570929d0a0894bfed0e41fd752c737591ae85a589f198ae5bc6ec97de1e` |

`src/common/` wurde nicht verändert; die Engine verwendet die bestehenden Funktionen aus `common.mapping`,
`common.dpt` und `common.topics`.

### 1.2 Entscheide zu AP7.2 (25.11.2026)

| Nr. | Gegenstand | Entscheid des Projektverantwortlichen |
|---|---|---|
| O-7.2-1 | Form von `Ergebnis` | unveränderliche Klasse mit Tupel und gefilterten Sichten `befehle`, `status`, `meldungen` |
| O-7.2-2 | Validierung | die Engine validiert die Konfiguration beim Tabellenaufbau selbst; eine ungültige Konfiguration ergibt keine Tabelle |
| O-7.2-3 | Unbekannte Ziele | unbekanntes MQTT-Topic → Fehlermeldung; GA ohne meldende Zuordnung → leeres Ergebnis |
| O-7.2-4 | Sperren | Aufrufe zustandsbehafteter Bausteine mit `threading.Lock` geschützt; normaler Mapping-Weg ohne Sperre (umgesetzt als eigene Sperre je Baustein, Kapitel 10) |
| O-7.2-5 | Fabrik und Tabellenwechsel | Fabrik `(konfig) -> Baustein`; jede neue Tabelle erzeugt neue Instanzen, kein Zustand wird übernommen |
| O-7.2-6 | Beobachtete GA | müssen beim Aufbau in mindestens einer aktiven Zuordnung vorkommen |
| O-7.2-7 | Prüfung der Bausteinausgaben | `KnxBefehl`: gültige GA, unterstützter DPT (in der Umsetzung zusätzlich: passende Nutzdaten); `MqttStatus`: gültiges relatives Topic (zusätzlich: Text als Zeichenkette); ungültige Einträge verworfen und gemeldet |
| O-7.2-8 | Fehler eines Bausteins | verwirft nur dessen Anteil; Standardstatusmeldungen bleiben |
| O-7.2-9 | Dateien | `src/bridge/__init__.py`, Ordner `tests/bridge/` und `tests/bridge/_pfad.py` freigegeben |
| O-7.2-10 | `sendende_topics` | in AP7.2 als unveränderliche Sicht bereitgestellt; keine Liste meldender GA für V-4 |
| O-7.2-11 | Meldungsstufen | Konstanten `HINWEIS = "hinweis"` und `FEHLER = "fehler"` |
| O-7.2-12 | Regression | Grundlagen- und Dozenten-Suite nach AP7.2 einmal ausführen |
| O-7.2-13 | Protokoll | dieses Dokument, erstellt in 7.2c |
| – | Befehle aus `tick` (7.2b) | erlaubt gemäss Detailkonzept 4.3; durch Option B für beobachtende Bausteine eingeschränkt (1.3) |
| – | Befehle aus `bei_mqtt` (7.2b) | erlaubt gemäss Detailkonzept 4.3 |
| – | Topic-Übernahme (7.2b) | ein Baustein-Topic wird nur vom Baustein verarbeitet (Detailkonzept 4.3) |

Hinweis zu 7.2b: Der Auftrag für 7.2b enthielt zunächst die Vorgabe «`tick` darf niemals einen `KnxBefehl`
erzeugen». Da sie dem Detailkonzept 4.3 widersprach, wurde vor der Umsetzung nachgefragt; entschieden wurde
gemäss Konzept («tick erlaubt»). Die spätere Prüfung führte zu Option B.

### 1.3 Option B – Befehlsrechte der Funktionsbausteine (Entscheid vom 25.11.2026)

| Aufrufpunkt | Baustein ohne beobachtete GA | Baustein mit mindestens einer beobachteten GA |
|---|---|---|
| `bei_mqtt()` | darf `KnxBefehl` liefern | darf `KnxBefehl` liefern |
| `bei_knx()` | – (wird nicht aufgerufen) | darf **keinen** `KnxBefehl` liefern |
| `tick()` | darf `KnxBefehl` liefern (zeitbasierter Baustein) | darf **keinen** `KnxBefehl` liefern |

**Begründung:** Der Prüfauftrag vom 25.11.2026 hat einen indirekten Rückkopplungspfad nachgewiesen
(Test `test_gespeicherter_knx_status_fuehrt_nicht_zu_befehl_in_tick`):

    KNX-Status → bei_knx → interner Bausteinzustand → tick() → KnxBefehl

S3 im Detailkonzept (Kapitel 6.3) erfasst nur die direkten Pfade (`knx_zu_mqtt`, `bei_knx`). Die Engine kann
nicht feststellen, aus welchem Zustand ein Baustein einen Befehl ableitet; wirksam ist nur eine strukturelle
Regel. Option B unterbindet deshalb Befehle aus `tick` für Bausteine, die überhaupt KNX-Werte erhalten.
Zeitbasierte Bausteine ohne KNX-Beobachtung (z. B. Stopp nach berechneter Fahrzeit, F4) bleiben möglich.

**Verhältnis zum Detailkonzept:** Option B **schränkt den Wortlaut von Detailkonzept 4.3** («`tick` darf
`KnxBefehl` liefern») für beobachtende Bausteine ein. Sie ist ein späterer Detailentscheid zu AP7.2 und hier
nachvollziehbar festgehalten; das Detailkonzept selbst wurde nicht geändert.

**Grenze:** Option B ist **keine vollständige Herkunftsverfolgung** beliebiger Python-Zustände (Kapitel 13).

---

## 2. Architektur und Aufgaben der MappingEngine

```
EngineTabelle.aus_konfiguration(konfig, fabriken=())     validiert, friert ein, erzeugt Baustein-Instanzen
MappingEngine(tabelle)
  ├─ mqtt_zu_knx(rel, text, zeit) → Ergebnis              Kapitel 4, 7
  ├─ knx_zu_mqtt(ga, nutzdaten, zeit) → Ergebnis          Kapitel 5
  ├─ tick(zeit) → Ergebnis                                Kapitel 8
  └─ tabelle_ersetzen(neu)                                Wechsel in einem Schritt
```

Die Engine nimmt Ereignisse entgegen, verwendet die aktive Tabelle, wandelt Werte um, ruft Funktionsbausteine
anhand ihrer deklarierten Topics und GA auf, prüft und führt die Ergebnisse zusammen und setzt S3 und Option B
durch. Sie öffnet keine Verbindungen, liest und schreibt keine Dateien, verwendet keine eigene Uhr (die Zeit
wird übergeben), keine Oberfläche, kein Protokoll und startet keine Threads oder Timer.

Abhängigkeiten zur Laufzeit: `common.mapping`, `common.dpt`, `common.topics`, `bridge.bausteine` (nur
`formfehler`) und die Standardbibliothek `dataclasses`, `types`, `threading` (nur `Lock`). `bausteine.py`
importiert zur Laufzeit nur `__future__` und `typing`; die Engine wird dort nur unter `TYPE_CHECKING`
importiert (keine zirkulären Laufzeitimporte).

## 3. Datentypen und unveränderliche Engine-Tabelle

| Typ | Felder | Bemerkung |
|---|---|---|
| `KnxBefehl` | `ga`, `dpt`, `nutzdaten`, `quelle` | `nutzdaten` = DPTBinary/DPTArray aus `common.dpt.zu_knx` |
| `MqttStatus` | `topic_relativ`, `text`, `quelle` | Aufbau des vollständigen Topics in AP7.4 (S4) |
| `Meldung` | `stufe`, `text`, `quelle` | Stufe nur `"hinweis"` oder `"fehler"` |
| `Ergebnis` | `eintraege` (Tupel) | nur die drei Typen; Sichten `befehle`, `status`, `meldungen` in Entstehungsreihenfolge |

Alle Datentypen sind unveränderlich (`frozen`).

**Engine-Tabelle:** wird nur über `EngineTabelle.aus_konfiguration` erzeugt (direkter Aufruf löst `TypeError`
aus). Ablauf: Typprüfung, `mapping.validiere(konfig)`, Übernahme nur der **aktiven** Zuordnungen als
eingefrorene Kopien (GA einheitlich geschrieben, Übersetzungstabellen als `MappingProxyType`), sendende
Zuordnungen nach Topic, meldende nach GA (Tupel für R-G2), DPT je GA (R-G1), danach Erzeugung und Prüfung der
Bausteine (Kapitel 6). Spätere Änderungen am Konfigurationsobjekt wirken nicht auf die Tabelle; die Tabelle
selbst lässt sich nicht verändern. Lesbar: `sendende_topics` (`frozenset`, sendende und bidirektionale
Zuordnungen, Grundlage für S1 in AP7.4) und `baustein_namen`.

## 4. MQTT → KNX

`mqtt_zu_knx(rel, text, zeit)`:
1. Tabelle genau einmal lesen.
2. Gehört `rel` einem Baustein → nur dessen `bei_mqtt` (Kapitel 7).
3. Sonst die sendende Zuordnung zu `rel` (R-T1: höchstens eine). Fehlt sie (unbekanntes, nur meldendes oder
   inaktives Topic) → `Meldung(FEHLER, …, quelle="Engine")`.
4. `dpt.uebersetze_mqtt_zu_knx` (E16: mehrdeutig nur bei `mqtt_zu_knx` zulässig, durch die Validierung
   gesichert), `dpt.zu_knx` → genau ein `KnxBefehl` mit `quelle` = Bezeichnung.
5. Ungültiger Wert (`DptFehler`, auch Eingabe ohne Text) → genau eine `Meldung(FEHLER)` mit Zuordnung, Wert und
   erlaubten Werten. Werte werden abgelehnt, nicht begrenzt.

## 5. KNX → MQTT

`knx_zu_mqtt(ga, nutzdaten, zeit)`:
1. GA einheitlich schreiben; ungültige GA → `Meldung(FEHLER, quelle="Engine")`.
2. Keine meldende Zuordnung und kein beobachtender Baustein → **leeres Ergebnis** (z. B. Schalt-GA eines
   F3-Paars).
3. Nutzdaten einmal mit `dpt.von_knx` dekodieren (DPT der GA nach R-G1). Fehler → je betroffener Zuordnung bzw.
   beobachtendem Baustein eine `Meldung(FEHLER)`; Bausteine werden dann nicht aufgerufen.
4. Für jede meldende Zuordnung (Reihenfolge der Konfiguration, R-G2) `dpt.uebersetze_knx_zu_mqtt` →
   `MqttStatus`; 5.001/5.003 ganzzahlig nach KNX-Rundung.
5. Danach `bei_knx` der beobachtenden Bausteine (Kapitel 6, 9).
6. Letzte Schutzstufe `_ohne_befehle`: das gesamte Ergebnis enthält nie einen `KnxBefehl` (S3).

**F3-Paare:** Sendende Zuordnungen werden nach Topic, meldende nach GA nachgeschlagen. `…/set` erzeugt einen
Befehl nur an die Schalt-GA; nur die Status-GA erzeugt einen Status; ein Telegramm auf der Schalt-GA erzeugt
keinen Status (T-P1-3). Unterschiedliche Übersetzungen (Hinweis H1) wirken je Richtung.

## 6. Funktionsbaustein-Schnittstelle und Fabriken

`bausteine.Funktionsbaustein` (`typing.Protocol`): `name`, `topics` (Menge relativer Topics),
`beobachtete_ga` (Menge von GA), `bei_mqtt(rel, text, zeit)`, `bei_knx(ga, wert, zeit)`, `tick(zeit)`, jeweils
mit Rückgabe `Ergebnis`. `bausteine.formfehler(objekt)` prüft die Form.

**Fabriken:** `Fabrik = Callable[[MappingKonfiguration], Funktionsbaustein]`. Fabriken werden **ausschliesslich**
über den Parameter `fabriken` von `EngineTabelle.aus_konfiguration` übergeben (Standard: keine). Jede Fabrik
erhält eine **unabhängige Kopie** der Konfiguration. Das Verzeichnis `bausteine.BAUSTEINE` ist **leer** und wird
von der Engine **nicht gelesen** und nicht automatisch aktiviert; die Aktivierung über das Mapping-Format ist
nach O-5 offen.

**Prüfung beim Aufbau** (alle Fehler gesammelt in einem `mapping.ValidierungsFehler`, keine Tabelle):
Fabrik liefert ein Objekt ohne Ausnahme; Form nach `formfehler`; Name eindeutig; jedes Topic gültig
(`topics.pruefe_relatives_topic`), mit aktiver sendender Zuordnung und höchstens einem Baustein zugeordnet;
jede beobachtete GA gültig (`mapping.pruefe_gruppenadresse`) und in einer aktiven Zuordnung vorhanden.

## 7. Topic-Übernahme durch Funktionsbausteine

Gehört ein Topic einem Baustein, verarbeitet **nur** dessen `bei_mqtt` die Nachricht; die Standardzuordnung
dieses Topics wird nicht ausgeführt (sie muss vorhanden sein und dient der Prüfung). Alle anderen Topics
laufen unverändert über den Standardweg.

## 8. `tick(zeit)` und zeitgesteuerte Funktionen

`tick(zeit)` reicht die übergebene Zeit **unverändert** (dasselbe Objekt) an alle Bausteine der aktuellen
Tabelle in deren Reihenfolge weiter und gibt die geprüften Ausgaben zusammen zurück; ohne Bausteine ein leeres
Ergebnis. Die Engine fragt keine Uhr ab und startet keine Timer; den periodischen Aufruf übernimmt der
Vermittler in AP7.4. Bei gleichem Bausteinzustand ergeben gleiche Eingaben gleiche Ergebnisse.
`KnxBefehl` aus `tick` nur für Bausteine ohne beobachtete GA (Option B, 1.3).

## 9. S3-Schutz und Option B

Durchsetzung in der Engine, unabhängig vom Verhalten der Bausteine:
1. Der Standardweg von `knx_zu_mqtt` erzeugt im Code keinen `KnxBefehl` (statisch geprüft).
2. `bei_knx` wird mit `befehle_erlaubt=False` geprüft: jeder `KnxBefehl` wird verworfen, `Meldung(FEHLER, «…
   (Rückkopplungsschutz S3)»)`.
3. `tick` wird mit `befehle_erlaubt=not b.beobachtete_ga` geprüft (Option B, statisch geprüft).
4. `_ohne_befehle` filtert das gesamte KNX-Ergebnis vor der Rückgabe.

Nachweise: T-P1-1, T-P1-2, T-P1-3, T-P1-5 (alle Zuordnungsarten, sechs DPT, gültige und ungültige Nutzdaten,
böse Bausteine auf allen GA), Matrix der Befehlsrechte (1.3), indirekter Pfad über `tick`.

## 10. Nebenläufigkeit und Sperren je Baustein

- Jeder Aufruf liest die Tabelle genau einmal und arbeitet mit dieser Version samt ihren Baustein-Instanzen;
  `tabelle_ersetzen` tauscht die Referenz in einem Schritt. Ein Wechsel während eines laufenden Ereignisses
  beeinflusst dieses nicht (getestet für MQTT, KNX und während eines Baustein-Aufrufs).
- **Eigene `threading.Lock` je Baustein-Instanz**, gehalten nur während deren `bei_mqtt`, `bei_knx` oder `tick`;
  Prüfung und Zusammenführung ausserhalb. Der normale Mapping-Weg nimmt keine Sperre. Ein langsamer Baustein
  blockiert weder den normalen Weg noch andere Bausteine (getestet). `tick` nimmt die Sperren nacheinander,
  nie mehrere gleichzeitig.
- Nachweis: 6 Threads × 300 gemischte Ereignisse – Baustein nie gleichzeitig betreten, alle Aufrufe gezählt.
  Gegenprobe in 7.2b: mit wirkungsloser Attrappe statt Sperre schlägt der Test fehl (`3 != 1`).

## 11. Validierung und Fehlerbehandlung

| Situation | Verhalten |
|---|---|
| ungültige Konfiguration oder ungültiger Baustein | `ValidierungsFehler` mit allen Fehlern; keine Tabelle; ein fehlgeschlagener Wechsel lässt die bisherige Tabelle samt Instanzen und deren Zustand aktiv |
| unbekanntes MQTT-Topic | `Meldung(FEHLER, quelle="Engine")` |
| ungültiger MQTT-Wert | `Meldung(FEHLER)` der Zuordnung |
| ungültige GA im Telegramm | `Meldung(FEHLER, quelle="Engine")` |
| GA ohne meldende Zuordnung und ohne Beobachter | leeres Ergebnis |
| ungültige Nutzdaten | `Meldung(FEHLER)` je Zuordnung bzw. Baustein; auch xknx-Parserfehler (Kapitel 13) |
| Ausnahme in einem Baustein | `Meldung(FEHLER)` mit Name, Methode und Fehlertext; nur dessen Beitrag verworfen; Baustein bleibt aktiv |
| ungültige Bausteinausgabe | kein `Ergebnis`; `KnxBefehl` mit ungültiger GA, nicht unterstütztem DPT oder unpassenden Nutzdaten; `MqttStatus` mit ungültigem Topic oder Text ohne Zeichenkette; `Meldung` ohne Text → einzeln verworfen und gemeldet; gültige Einträge derselben Ausgabe bleiben; `quelle` = Bausteinname |
| unzulässiger `KnxBefehl` (S3, Option B) | verworfen, `Meldung(FEHLER)` mit Hinweis «S3» |

## 12. Testergebnisse und Isolation (25.11.2026)

Ausgeführt mit `C:\Users\linde\venvs\transferarbeit\Scripts\python.exe` (Python 3.14.10). Der in AP3/AP5
dokumentierte Pfad `%USERPROFILE%\.venvs\transferarbeit-ga` existiert auf diesem PC nicht (bekannte
Umgebungsabweichung); die Argumente entsprechen den dokumentierten Aufrufen.

| Suite | Aufruf | Tests | bestanden | Exit-Code | Laufzeit |
|---|---|---:|---:|---:|---:|
| Bridge, Lauf 1 | `python -B -W error::DeprecationWarning -m unittest discover -s tests/bridge -t tests/bridge` | 109 | 109 | 0 | 0,49 s |
| Bridge, Lauf 2 | wie Lauf 1 | 109 | 109 | 0 | 0,48 s |
| Grundlagen | `python -B -W error::DeprecationWarning -m unittest discover -s tests\grundlagen -t tests\grundlagen -v` | 256 | 256 | 0 | 7,1 s |
| Dozenten | `python -B -W error::DeprecationWarning -m unittest discover -s tests\dozent -t tests\dozent -v` | 175 | 175 | 0 | 84,7 s |

Keine übersprungenen Tests. Grundlagen und Dozenten entsprechen den Zahlen aus AP7.1 (256, 175); `src/common`
und diese Tests sind unverändert. Nicht ausgeführt: Simulator-Suite (kein Anlass, da nicht betroffen), Tests
gegen den öffentlichen Broker, KNX Virtual/ETS, Netzwerk-, EXE- und GUI-Tests.

**Bridge-Tests:** `test_engine.py` 42 (Datentypen, Tabelle, beide Richtungen, F3, sechs DPT, E16,
Tabellenwechsel), `test_bausteine.py` 46 (Schnittstelle, Registrierung, MQTT, KNX/S3, `tick`, indirekte
Rückkopplung/Option B, Nebenläufigkeit), `test_isolation.py` 21.

**Isolation (`test_isolation.py`):**
- statisch über den Syntaxbaum: Laufzeitimporte genau wie in Kapitel 2; keine Module für MQTT, KNX/xknx, GUI,
  Dateien, JSON, SQLite, Prozesse, Uhr, Zeit, Protokoll, Warteschlangen; keine Aufrufe von `open`, `exec`,
  `eval`, `print` u. a.; `threading` nur `Lock`; Zugriffe auf `mapping`, `topics`, `dpt` nur auf die
  vorgesehenen Namen; `BAUSTEINE` wird von der Engine nicht gelesen;
- keine fest eingetragenen Gruppenadressen, keine Teamsegmente, keine Simulator-Topics oder Begriffe der
  Testanlage, keine Teamnummer oder Basis;
- keine veränderlichen Modulzustände in `engine.py`;
- S3/Option B statisch (Aufbau der Aufrufe) und dynamisch (Matrix der Befehlsrechte);
- Topic-Übernahme, Fehler- und Ausgabeisolation;
- dynamisch: vollständiger Ablauf mit gesperrten Netz-, Datei-, Datenbank-, Prozess-, Uhr-, Timer- und
  Thread-Funktionen;
- nur die übergebene Konfiguration zählt; die Teamnummer der Konfiguration hat keinen Einfluss; ein (nur im
  Test) eingetragener Baustein in `BAUSTEINE` wird ohne `fabriken` nicht aktiviert;
- **dokumentierte Grenze** (Test `test_grenze_gemeinsamer_zustand_nicht_isolierbar`): zwei Bausteine mit
  gemeinsamem Python-Zustand umgehen Option B; die Engine kann das nicht verhindern.

## 13. Bewusste Grenzen und offene Punkte

| Nr. | Punkt | Stand |
|---|---|---|
| 1 | **Gemeinsamer Python-Zustand zwischen Bausteinen** (Modulvariablen, gemeinsame Objekte) ist durch die Engine nicht isolierbar; Option B ist keine Herkunftsverfolgung | offen; nur durch Prüfung des Bausteincodes vor einer Aktivierung beherrschbar |
| 2 | `bei_mqtt` eines beobachtenden Bausteins kann gespeicherten KNX-Status für einen Befehl verwenden | bewusst zugelassen (Option B): benötigt stets eine äussere MQTT-Eingabe, keine selbständige Schleife |
| 3 | Prüfung des Bausteincodes vor einer späteren Aktivierung | notwendig; Aktivierung über das Mapping-Format offen (O-5) |
| 4 | Verzeichnis `BAUSTEINE` | leer; keine produktiven Bausteine (F4) |
| 5 | **Befund `common.dpt.von_knx`:** fängt nur `ConversionError` ab; bei ungültigen Nutzdaten (z. B. falscher Typ oder falsche Länge) löst xknx 3.20 `CouldNotParseTelegram` aus, die bis zum Aufrufer gelangt | offen für eine spätere separate Entscheidung (`src/common` war nicht freigegeben); die Engine fängt diese Fehler an ihrer Schnittstelle ab, ohne xknx zu importieren |
| 6 | Rückübersetzung KNX → MQTT: `dpt.uebersetze_knx_zu_mqtt` baut die Rücktabelle je Aufruf neu | bei kleinen Tabellen unkritisch; keine Vorberechnung, um `common` unverändert zu nutzen |
| 7 | Keine MQTT- oder KNX-Netzwerkintegration in AP7.2 | AP7.4 |
| 8 | Sendewerk, Warteschlange, Gültigkeit, Ratenbegrenzung, Fahr-/STOP-Abhängigkeit, Verbindungslebenszyklus, echte Telegrammübertragung, S1/S2/S4/S5 | AP7.4 |
| 9 | Persistente Bridge-Konfiguration (`bridge.json`, E15), Bridge-Teil von A6, Hinweise H1, V-4 | AP7.3 |
| 10 | Abnahme AP7.2 und Versionierung | Abnahme: **erfolgt** am 26.11.2026 (Etappen 7.2a–7.2c, durch den Benutzer); Versionierung: ausstehend, nur nach separater Freigabe |

## 14. Abgrenzung zu AP7.3 und AP7.4

- **AP7.3** nutzt `EngineTabelle.aus_konfiguration` beim Laden und Übernehmen der aktiven Konfiguration
  (E15); eine ungültige Datei führt zu `ValidierungsFehler` und ersetzt die aktive Tabelle nicht. Ausgabe von
  `mapping.hinweise` (H1), Prüfung des Teams, Dateigrösse, V-4.
- **AP7.4** abonniert `tabelle.sendende_topics` (S1), filtert nach Teampräfix und `/set` (S2), baut
  Status-Topics über `common.topics.status_topic` (S4), leitet `KnxBefehl` ausschliesslich an das Sendewerk,
  ruft `tick` periodisch mit `time.monotonic` auf und verbindet MQTT-Kanal, Engine und Sendewerk im Vermittler.

## 15. Git-Stand zum Prüfzeitpunkt

Branch `main`, HEAD `9a760eb`; unversioniert: die sieben Dateien aus 1.1 und dieses Protokoll; nichts gestagt,
kein Commit, kein Push. `src/common`, `src/web`, `config`, `original` und bestehende Tests ausserhalb
`tests/bridge/` unverändert; die vier Originaldateien mit unveränderten SHA-256-Werten (wie in AP0.1).

**Nachtrag 28.11.2026 (AP7.4f-4a):** Der obige Git-Stand beschreibt den Prüfzeitpunkt und bleibt unverändert.
Die sieben Dateien aus 1.1 und dieses Protokoll wurden danach mit Commit
`557090860796cad240d1b3caacda7f3ce08f5525` (26.11.2026) versioniert; der Commit ist in `origin/main` enthalten.

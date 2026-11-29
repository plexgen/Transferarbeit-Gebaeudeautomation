# AP7.3 – Persistente Bridge-Konfiguration: Protokoll

| | |
|---|---|
| **Arbeitspaket** | AP7 KNX-MQTT-Bridge, Schritt 7.3 (bridge.json und aktive Mapping-Konfiguration nach E15), Etappen 7.3a–7.3c |
| **Status** | **umgesetzt, getestet und formell abgenommen** (Etappen 7.3a, 7.3b und 7.3c; Abnahme durch den Benutzer am 26.11.2026); zum Zeitpunkt dieses Protokolls noch nicht versioniert; **Nachtrag 28.11.2026:** versioniert mit Commit `9ac9ca7e5162d0d7a2d3186a647f67fd7c3c199e` (26.11.2026) und in `origin/main` enthalten |
| **Datum** | 26.11.2026 |
| **Ausgangsstand** | `main` = `origin/main` = `9a760eb`; AP7.2 umgesetzt, unversioniert ([AP7_2_engine.md](AP7_2_engine.md)) |
| **Grundlage** | Detailkonzept [AP7_0c_detailkonzept.md](AP7_0c_detailkonzept.md), Fassung 8, Kapitel 4.1, 7.1, 7.2, 8.2, 8.3, 9.2; E5, E15, O8, A6; Entscheide E-7.3-1 bis E-7.3-7 (Kapitel 2) |

Kennzeichnung: **[geprüft]** durch Tests oder Analyse in AP7.3 nachgewiesen; **[Konzept]** aus dem Detailkonzept
bzw. den Entscheiden übernommen, in AP7.3 nicht eigenständig nachgewiesen.

---

## 1. Ziel und Abgrenzung

**Ziel:** Einstellungen der Bridge (`bridge.json`) laden und prüfen sowie die aktive Mapping-Konfiguration nach
E15 übernehmen, atomar speichern, nach einem Neustart wiederherstellen und in der Engine (AP7.2) aktivieren.

**Nicht Teil von AP7.3:** Startargumente, Exit-Code und Lebenszyklus (`__main__`), Abos nach `sendende_topics`,
Verwerfen ausstehender Befehle bei einem Wechsel (AP7.4, E-7.3-7); Dateidialog und Anzeige der Listen (AP7.5);
KNX-Leseabfragen (V-4).

| Etappe | Inhalt |
|---|---|
| 7.3a | Bestandsaufnahme und Detailplanung (nur lesend) |
| 7.3b | `src/bridge/einstellungen.py`, `src/bridge/aktive_konfig.py`, zwei Testdateien |
| 7.3c | drei gezielte Prüfungen, Surrogat-Korrektur, Isolationstests, Regression, dieses Protokoll |

### 1.1 Dateien (Prüfzeitpunkt 26.11.2026)

| Datei | Etappe | SHA-256 |
|---|---|---|
| `src/bridge/einstellungen.py` | 7.3b | `1d6583a2d2333a5a12ed05243908dec662cc58921371ee241527939ec19284fa` |
| `src/bridge/aktive_konfig.py` | 7.3b, Korrektur 7.3c | `ff82b447be5240577ce1afe6ccf50a868621f56fed5032e35da6e5f12d7fd165` |
| `tests/bridge/test_einstellungen.py` | 7.3b | `7d061dedfb3bdb6dc49a45455d2fb70350a269269bb680d149bbd341939d9b77` |
| `tests/bridge/test_aktive_konfig.py` | 7.3b, ergänzt 7.3c | `b999b74fd3e2d4a8f3fdf3277a99e846be6dbb908259ea483330d650011f7256` |
| `tests/bridge/test_isolation.py` | AP7.2, ergänzt 7.3c | `a35f99c10cb2fde876a69c314a21b8ffb26fec666d56a0e66f7ad1a9918faba7` |

`src/common/`, `src/web/`, `config/`, `original/`, AP7.1 sowie `engine.py`, `bausteine.py`, `__init__.py` und die
übrigen AP7.2-Tests sind unverändert.

## 2. Entscheide

| Nr. | Entscheid (bestätigt durch den Benutzer, 26.11.2026) |
|---|---|
| E-7.3-1 | Grundfunktionen aus `common` direkt zusammensetzen; `KonfigurationsSpeicher` wird nicht verwendet (fasst Fehler zu einem Text mit Pfad zusammen, falsche Reihenfolge für die Engine) |
| E-7.3-2 | teamgetrennte Ablage `…\bridge\team<n>\` |
| E-7.3-3 | Dateiname `aktive_konfiguration.json` |
| E-7.3-4a | `startabfrage = true`: Hinweis, Wert unverändert, keine Leseabfrage |
| E-7.3-4b | fehlende Mapping-Datei beim Start: Hinweis; ungültige Datei: Fehler |
| E-7.3-5 | kleine lokale Pfadbereinigung `ohne_pfad` in `aktive_konfig.py`; keine Änderung an `common` |
| E-7.3-6 | `herkunft` speichern und beim Neustart prüfen, nicht zur Steuerung verwenden |
| E-7.3-7 | keine Vorbereitung für AP7.4 |
| – | separate, höhere interne Grössengrenze für die gespeicherte Datei (Wert in 7.3b festgelegt, in 7.3c nachgewiesen: Kapitel 7); 1-MB-Importgrenze unverändert |

Neue Architekturentscheide waren in 7.3c nicht nötig; das Entscheidungsprotokoll wurde nicht geändert.

## 3. Teamgetrennte Verzeichnisstruktur

```
%LOCALAPPDATA%\Transferarbeit-GA\
└── bridge\
    ├── team1\  bridge.json · aktive_konfiguration.json
    ├── team2\  bridge.json · aktive_konfiguration.json
    └── …
```

[geprüft] Ordner über `konfiguration.app_datenordner` und `pruefe_lokaler_pfad` (OneDrive und
Netzwerkfreigaben abgelehnt, E5); Team 1 und 2 getrennt; eine `bridge.json` eines anderen Teams wird über
`erwartetes_team` abgelehnt; die gespeicherte Mapping-Datei wird beim Neustart gegen das eigene Team geprüft.

## 4. Schnittstellen

**`bridge.einstellungen`**

| Name | Bedeutung |
|---|---|
| `BRIDGE_JSON`, `AKTIVE_KONFIG`, `HINWEIS_STARTABFRAGE` | Dateinamen, Hinweistext V-4 |
| `bridge_ordner(team, anlegen=True)` | `…\bridge\team<n>`; `KonfigurationsFehler` ohne Pfad |
| `pfad_bridge_json(team, ordner=None)`, `pfad_aktive_konfig(team, ordner=None)` | Pfade im Teamordner |
| `Einstellungen(konfiguration, hinweise)` | unveränderlich; `konfiguration` = `common.konfiguration.BridgeKonfiguration` |
| `lade_einstellungen(pfad, erwartetes_team=None)` | lädt über `lade_bridge_konfiguration`; keine eigene Feldprüfung |

Abweichung von der Planung 7.3a (Folge von E-7.3-2): Die Pfadfunktionen benötigen die Teamnummer; die Datei
`bridge.json` liegt selbst im Teamordner, das Team stammt deshalb aus dem Start (AP7.4).

**`bridge.aktive_konfig`**

| Name | Bedeutung |
|---|---|
| `INTERNE_MAX_BYTES` | 4 MiB, nur für die gespeicherte Datei (Kapitel 7) |
| `Uebernahme(ok, fehler, hinweise, name, anzahl, dateiname)` | unveränderliches Ergebnis; Meldungen ohne lokale Pfade |
| `ohne_pfad(text, *pfade)` | Pfade → Dateiname bzw. «…», alle Schreibweisen; Sicherheitsnetz für Laufwerks- und UNC-Pfade |
| `AktiveKonfiguration(pfad, team, engine)` | `starten()`, `uebernehmen(quelldatei)`, Eigenschaften `aktiv` (Kopie) und `herkunft`, nur lesbar |

Eine eigene `threading.Lock` schützt `starten()` und `uebernehmen()` jeweils als Ganzes. Engine-Tabellen werden
mit `fabriken=()` gebaut; `BAUSTEINE` wird nicht gelesen (O-5).

## 5. E15-Ablauf bei `uebernehmen(quelldatei)`

| Schritt | Aufruf | |
|---|---|---|
| 1 | `import_export.lade_importdatei` – ≤ 1 MB vor und beim Lesen, UTF-8, JSON | [geprüft] |
| 2 | `import_export.pruefe_anzahl_zuordnungen` – ≤ 500 | [geprüft] |
| 3 | `import_export.importiere_mit_herkunft(daten, erwartetes_team=team)` – Format 1, Version, Art «team», eigenes Team, Herkunft, Inhalt; danach `_pruefe_kodierbar` (7.3c, Kapitel 6.1) | [geprüft] |
| 4 | `mapping.hinweise` – H1 | [geprüft] |
| 5 | `EngineTabelle.aus_konfiguration(konfig)` – aufbauen, nicht aktivieren | [geprüft] |
| 6 | `konfiguration.speichere_json_atomar(pfad, import_export.exportiere(konfig, herkunft))` | [geprüft] |
| 7 | `engine.tabelle_ersetzen(vorbereitete Tabelle)` | [geprüft] |
| 8 | `aktiv` und `herkunft` setzen, `Uebernahme(ok=True, …)` | [geprüft] |

Nachweise: Reihenfolge Aufbau → Speichern → Aktivieren über aufgezeichnete Aufrufe; die aktivierte Tabelle ist
genau die vorbereitete; vier Threads mit je 15 Übernahmen (abwechselnd zwei Dateien) speichern nie gleichzeitig,
Datei und aktive Tabelle stimmen am Ende überein.

## 6. Fehlerverhalten

### 6.1 Übernahme

| Fehler | Verhalten | |
|---|---|---|
| Schritt 1–5 (Grösse, Anzahl, JSON, UTF-8, Format, Version, Art, Team, Inhalt, Herkunft, Tabellenaufbau, auch unerwartete Ausnahmen) | `ok=False`, vollständige Fehlerliste; gespeicherte Datei **bytegleich** (SHA-256), Engine unverändert; bei Fehlern im Tabellenaufbau wird nicht gespeichert | [geprüft] |
| Schreiben (`fsync`) bzw. `os.replace` scheitert | dasselbe; keine Temporärdatei bleibt; Meldung «… die bisherige Konfiguration bleibt aktiv und gespeichert» | [geprüft] |
| **einzelnes Surrogat** (z. B. `"\ud800"` als JSON-Escape) – **Befund 7.3c** | besteht die Prüfung in `common`, lässt sich aber nicht als UTF-8 speichern; `speichere_json_atomar` fängt den `UnicodeEncodeError` nicht ab und hinterliess in 7.3b eine Temporärdatei (E15 blieb erfüllt). **Korrektur 7.3c:** `_pruefe_kodierbar` lehnt die Datei in Schritt 3 als ungültig ab; nichts wird geschrieben | [geprüft], Gegenprobe ohne Korrektur schlägt fehl |
| unerwarteter Fehler beim Aktivieren (Schritt 7) | Kapitel 6.2 | [geprüft] |

Fehler im Dateikopf (Format, Art, Team) meldet `importiere` vor Inhaltsfehlern (Verhalten aus AP6).

### 6.2 Fehler beim Aktivieren nach erfolgreichem Speichern (Prüfpunkt C)

- **Möglich?** `MappingEngine.tabelle_ersetzen` löst nur bei einem falschen Typ aus; die Tabelle stammt aus
  Schritt 5 und ist immer eine `EngineTabelle`. Der Fall tritt daher nur bei einem Programmierfehler bzw. einer
  veränderten Engine auf; getestet wird er mit einem Mock. [geprüft]
- **Verhalten:** `ok=False`; Meldung mit Fehlertext und «gespeichert, aber nicht aktiv; die bisherige
  Engine-Tabelle bleibt in Betrieb; nach einem Neustart wird die gespeicherte Konfiguration geladen». Nie ein
  Erfolg. [geprüft]
- **Konsistenz:** `aktiv` und `herkunft` beschreiben weiterhin die laufende (alte) Tabelle; nur die Datei ist neu.
  [geprüft]
- **Erneuter Versuch:** gelingt und stellt Datei, Tabelle, `aktiv` und `herkunft` übereinstimmend her. [geprüft]
- **Neustart:** `starten()` lädt die gespeicherte Datei und stellt einen übereinstimmenden Zustand her. [geprüft]
- Bewusste Grenze: Bis zu einem erneuten erfolgreichen Versuch oder Neustart weichen Datei und laufende Tabelle
  voneinander ab; eine Rücknahme (Rollback) ist nach E15, Regel 9, nicht vorgesehen. Keine Änderung in 7.3c.

### 6.3 Neustart (`starten()`)

| Situation | Verhalten | |
|---|---|---|
| gültige Datei | neu geprüft (≤ 4 MiB, ≤ 500, Team, Herkunft, Inhalt) und aktiviert | [geprüft] |
| Datei fehlt | leere Tabelle, `ok=False`, ein **Hinweis** | [geprüft] |
| ungültiger Inhalt, beschädigtes JSON, kein UTF-8, fremdes Team, Vorlage, ungültige Herkunft, 501 Zuordnungen | leere Tabelle, **Fehler** «… nicht aktiviert; … ohne Zuordnungen»; Datei bytegleich | [geprüft] |
| über 4 MiB (vor und beim Lesen) | dasselbe; genau 4 MiB gilt | [geprüft] |
| nur verwaiste Temporärdatei | ignoriert (gilt als «fehlt») | [geprüft] |

Ungültige Dateien werden nie gelöscht, repariert oder überschrieben.

## 7. Grössengrenzen

**Importgrenze (unverändert):** genau 1 048 576 Bytes (`import_export.MAX_DATEI_BYTES`, O8), geprüft vor und
beim Lesen. [geprüft]

**Interne Grenze:** `INTERNE_MAX_BYTES = 4 194 304` (4 MiB), nur beim Neustart, geprüft vor dem Lesen (`os.stat`)
und beim Lesen (höchstens Grenze + 1 Byte; mit einer falschen `stat`-Angabe getestet). [geprüft]

### 7.1 Worst-Case-Nachweis (Prüfpunkt B)

**Annahmen** (aus der Implementierung): Die gespeicherte Datei entsteht aus einer gültigen Importdatei
(≤ 1 048 576 B, ≤ 500 Zuordnungen) über `exportiere(konfig, herkunft)` und `json.dumps(…, ensure_ascii=False,
indent=2)` mit `newline="\n"`. Zugelassen sind nur die Kopffelder `format`, `format_version`, `art`, `team`,
`name`, `exportiert`, `herkunft`, `zuordnungen` und je Zuordnung `bezeichnung`, `topic`, `gruppenadresse`, `dpt`,
`richtung`, `uebersetzung`, `aktiv`; `herkunft` wird unverändert übernommen.

1. **Zeichenketten werden nie länger.** `json.dumps` mit `ensure_ascii=False` gibt jedes Zeichen in der kürzesten
   JSON-Darstellung aus: `"` und `\` als 2 Byte, `\b \f \n \r \t` als 2 Byte, übrige Steuerzeichen als
   `\u00XX` (6 Byte; in der Eingabe ebenfalls mindestens 6 Byte), alle anderen Zeichen roh in UTF-8 (1–4 Byte;
   in der Eingabe mindestens ebenso lang, Escapes länger). Einzelne Surrogate werden seit 7.3c abgelehnt.
2. **Zahlen und Literale** bleiben gleich lang oder werden kürzer (z. B. `1.0` → `1` bei `format_version`);
   `true`, `false`, `null` unverändert.
3. **Einrückung:** Je Element einer Liste bzw. eines Objekts kommen ein Zeilenumbruch, die Einrückung
   (2 Leerzeichen je Tiefe) und nach `:` ein Leerzeichen hinzu. Zusatz je Element: Kopf 4 B, Herkunft 6 B,
   Zuordnungsfelder 8 B, Übersetzungseinträge 10 B.
4. **Faktor je Element:** Das kürzeste mögliche Element ist ein Übersetzungseintrag `"a":"0",` (Schlüssel und
   Wert nicht leer, Wert ein gültiger Standardwert, z. B. `0` bei 5.001): 8 B → 18 B, **Faktor 2,25**. Alle
   anderen Elemente sind länger bei kleinerem oder gleichem Zusatz (z. B. `"dpt":"1.001",` 14 B + 8 B → 1,57;
   `"version":1,` 12 B + 6 B → 1,5); der Faktor 2,25 ist damit die Obergrenze für jedes Element.
5. **Zuschläge ohne Gegenstück in der Eingabe** je Zuordnung: fehlende `"uebersetzung": null` (≤ 28 B) und
   `"aktiv": true` (≤ 21 B), Zeilenbeginn des Listenelements (5 B), Zeilenumbrüche vor `}` der Zuordnung (5 B)
   und der Übersetzung (7 B), letztes Element ohne Komma (≤ 2 B) → **≤ 68 B**; Kopf (u. a. fehlendes
   `exportiert`, schliessende Klammern) **≤ 200 B**.
6. **Ergebnis:** gespeichert ≤ 2,25 · 1 048 576 + 500 · 68 + 200 = **2 393 496 B (≈ 2,28 MiB)**.
7. **Beurteilung:** 4 MiB liegen beim **1,75-fachen** dieser Schranke und beim 2,2-fachen des gemessenen
   Grenzfalls; die Grenze ist ausreichend und begrenzt das Einlesen trotzdem. Der Wert bleibt unverändert.

Messungen (7.3b): 500 Zuordnungen ohne optionale Felder 0,05 → 0,10 MB; umfangreich 0,21 → 0,26 MB; Grenzfall mit
etwa 80 000 kurzen Schlüsseln 1,00 → 1,80 MB. Tests (7.3c): Schranke rechnerisch (2 393 496 B, Reserve > 1,7);
Worst-Case-Muster mit einbuchstabigen Schlüsseln auf `0` (Faktor > 2,0, unter der Schranke). [geprüft]

## 8. Herkunft

`herkunft` aus der Importdatei wird über `importiere_mit_herkunft` geprüft, mit `exportiere(konfig, herkunft)`
gespeichert, beim Neustart erneut geprüft (ungültige Herkunft → Fehler) und über die Eigenschaft `herkunft` nur zur
Anzeige bereitgestellt; sie steuert nichts. Ohne Herkunft in der Importdatei wird keine gespeichert. [geprüft]

## 9. V-4 / `startabfrage`

`startabfrage = true` ergibt `HINWEIS_STARTABFRAGE` («… Leseabfragen beim Start sind noch nicht freigegeben
(offener Punkt V-4) und werden nicht ausgeführt»). Der Wert bleibt `True`; die Konfigurationsmodule haben keine
KNX-Anbindung. [geprüft] V-4 selbst bleibt offen (AP7.3/7.4). [Konzept]

## 10. Isolation und Importabhängigkeiten (Prüfpunkt A)

**Importgraph** (zur Laufzeit; `→` = importiert):

```
bridge.einstellungen  → common.konfiguration, common.topics, bridge.aktive_konfig (nur ohne_pfad)
bridge.aktive_konfig  → common.import_export, common.konfiguration, common.mapping, common.topics, bridge.engine
bridge.engine         → common.dpt, common.mapping, common.topics, bridge.bausteine
bridge.bausteine      → __future__, typing            (bridge.engine nur unter TYPE_CHECKING)
bridge (__init__)     → keine Importe
```

- **Kein Zyklus:** `aktive_konfig` importiert `einstellungen` nicht; `bausteine` importiert die Engine nur für
  Typangaben. [geprüft, statisch]
- **Importreihenfolgen:** acht Reihenfolgen (jedes Modul allein und kombiniert) in eigenen Python-Prozessen mit
  gesperrtem Netz: alle erfolgreich, kein zusätzlicher Thread, keine Module `paho`, `webview`, `tkinter`,
  `sqlite3`, `dozent`. [geprüft]
- **Indirekt geladen:** `xknx` und `asyncio` über `common.dpt` (DPT-Umwandlung der Engine seit AP7.2); kein
  direkter Import in den Bridge-Modulen. [geprüft]
- **Keine Seiteneffekte beim Import:** keine Dateien oder Ordner, keine Verbindungen, keine Threads, keine
  Aktivierung von Bausteinen. [geprüft]
- **Statisch (neu in `test_isolation.py`):** erlaubte Importe je Modul; keine verbotenen Module (u. a. `paho`,
  `xknx`, `webview`, `tkinter`, `sqlite3`, `dozent`, `socket`, `subprocess`, `importlib`); keine dynamischen
  Importe oder Ausführung (`__import__`, `exec`, `eval`, `compile`, `import_module`); keine festen GA, Topics,
  Teamsegmente oder Testbegriffe; Teamprüfungen nur mit Variablen. [geprüft]
- **Dynamisch:** Einstellungen und Übernahme/Neustart in eigenem Prozess mit gesperrtem Netz; `BAUSTEINE` mit
  eingetragenem Test-Baustein wird weder bei der Übernahme noch beim Neustart aktiviert. [geprüft]

**`src/bridge/__init__.py`:** enthält nur einen Docstring und keine Importe; damit keine Seiteneffekte, Zyklen
oder Kopplung. **Keine Änderung nötig** und keine vorgenommen (AP7.2-Datei). Hinweis: Die Modulliste im Docstring
nennt nur `engine`; sie ist veraltet (es fehlen `bausteine`, `einstellungen`, `aktive_konfig`) und kann nach
Freigabe nachgeführt werden.

## 11. Testergebnisse (26.11.2026)

Python: `C:\Users\linde\venvs\transferarbeit\Scripts\python.exe` (3.14.10).

| Suite | Befehl | bestanden | fehlgeschlagen | übersprungen | Exit-Code | Laufzeit |
|---|---|---:|---:|---:|---:|---:|
| Bridge, Lauf 1 | `python -B -W error::DeprecationWarning -m unittest discover -s tests/bridge -t tests/bridge` | 162 | 0 | 0 | 0 | 17,6 s |
| Bridge, Lauf 2 | wie Lauf 1 | 162 | 0 | 0 | 0 | 14,5 s |
| Grundlagen | `python -B -W error::DeprecationWarning -m unittest discover -s tests/grundlagen -t tests/grundlagen -v` | 256 | 0 | 0 | 0 | 4,4 s |
| Dozenten | `python -B -W error::DeprecationWarning -m unittest discover -s tests/dozent -t tests/dozent -v` | 175 | 0 | 0 | 0 | 87,8 s |
| Simulator offline | `python -B -W error::DeprecationWarning -m unittest discover -s tests/simulator -t tests/simulator -p "test_[pst]*.py" -v` | 36 | 0 | 0 | 0 | 17,1 s |
| Simulator, öffentlicher Broker | `tests/simulator/test_mqtt_echt.py` | – | – | – | – | **nicht ausgeführt** (2 Tests) |

Bridge: 42 Engine, 46 Bausteine, 29 Isolation (21 + 8 neu), 15 Einstellungen, 30 aktive Konfiguration (26 + 4 neu).

**Hinweis zur Simulator-Suite:** `test_mqtt_echt.py` öffnet bereits beim Import (Decorator
`skipUnless(erreichbar())`) eine TCP-Verbindung zu `test.mosquitto.org`. Ein vollständiges `discover` über
`tests/simulator` würde also eine Netzwerkverbindung aufbauen; deshalb wurde mit dem Muster `test_[pst]*.py`
ausgeführt (`test_prozess`, `test_simulation`, `test_teilprozesse`). Die zwei Tests des echten Brokers sind
**nicht ausgeführt** und nicht als bestanden gezählt.

Keine Verbindung zu KNX Virtual, ETS oder einem Broker; keine Paketinstallation; keine `__pycache__`-Ordner.

## 12. Bekannte Einschränkungen und offene Punkte

| Nr. | Punkt | Stand |
|---|---|---|
| 1 | Prüfzeit grosser Dateien: der extremste gültige 1-MB-Fall (etwa 80 000 Übersetzungsschlüssel) braucht in `common` rund 59 s; die Sperre ist so lange belegt | offen; relevant für AP7.5 (Oberfläche), allenfalls später `common` |
| 2 | Einzelne Surrogate: `common` (Prüfung, `speichere_json_atomar`) behandelt sie nicht; die Bridge lehnt sie seit 7.3c vor dem Speichern ab | in der Bridge behoben; `common` (auch Dozenten-Anwendung) nicht geprüft und unverändert – separat zu entscheiden |
| 3 | Fehler beim Aktivieren nach dem Speichern: Datei und laufende Tabelle weichen bis zu einem erneuten Versuch oder Neustart ab | bewusst, gemeldet (6.2) |
| 4 | Fehler in `bridge.json` kommen als **eine** Meldung mit allen Fehlern (Aufbau von `common`) | bewusst |
| 5 | Fehlerlisten in zwei Stufen (Kopf vor Inhalt) | Verhalten aus AP6 |
| 6 | Pfade in Meldungen: Textersetzung mit Sicherheitsnetz; Helfer doppelt zu AP6 (`dozent.api`) | bewusst (E-7.3-5) |
| 7 | verwaiste Temporärdateien nach einem Absturz werden nicht aufgeräumt | bewusst, ohne Wirkung |
| 8 | Docstring von `src/bridge/__init__.py` veraltet | nachführen nach Freigabe |
| 9 | dokumentierte Testaufrufe in AP3/AP4/AP5 nennen den nicht vorhandenen venv-Pfad `.venvs\transferarbeit-ga` | bekannte Abweichung (W15) |
| 10 | Befund `common.dpt.von_knx` (AP7.2) | weiterhin offen |
| 11 | V-4 | offen (AP7.3/7.4) |
| 12 | formelle Abnahme AP7.2 und AP7.3, Versionierung | Abnahme: **erfolgt** am 26.11.2026 für AP7.2 (7.2a–7.2c) und AP7.3 (7.3a–7.3c), durch den Benutzer; Versionierung: ausstehend, nur nach separater Freigabe |

## 13. Abgrenzung zu AP7.4 und AP7.5

- **AP7.4:** `__main__` bestimmt das Team (Startargument), lädt `lade_einstellungen(pfad_bridge_json(team),
  erwartetes_team=team)` (Fehler → Exit-Code ≠ 0, Konzept 8.2), erzeugt die Engine, ruft `starten()` auf,
  abonniert `sendende_topics`, verwirft bei einer Übernahme ausstehende Befehle im Sendewerk und passt die Abos an
  (über den Vermittler; in AP7.3 bewusst nicht vorbereitet, E-7.3-7). [Konzept]
- **AP7.5:** Dateidialog «Mapping-Datei laden …» → `uebernehmen(quelldatei)`; Anzeige von `Uebernahme.fehler`,
  `hinweise`, `name`, `anzahl`, `dateiname`, `herkunft` sowie der Hinweise aus `Einstellungen`. [Konzept]

## 14. Status

AP7.3 ist **umgesetzt, getestet und formell abgenommen**: Der Benutzer hat die Etappen 7.3a, 7.3b und 7.3c am
26.11.2026 abgenommen (ebenso AP7.2, siehe [AP7_2_engine.md](AP7_2_engine.md)). Die dokumentierten Testresultate
(Kapitel 11) bleiben unverändert. Die Versionierung ist noch nicht erfolgt; alle AP7.2- und AP7.3-Dateien sind
unversioniert, nichts ist gestagt.

**Nachtrag 28.11.2026 (AP7.4f-4a):** Der obige Satz beschreibt den Stand bei der Abnahme und bleibt unverändert.
Danach wurden AP7.2 mit Commit `557090860796cad240d1b3caacda7f3ce08f5525` und AP7.3 mit Commit
`9ac9ca7e5162d0d7a2d3186a647f67fd7c3c199e` (beide 26.11.2026) versioniert; beide Commits sind in `origin/main`
enthalten.

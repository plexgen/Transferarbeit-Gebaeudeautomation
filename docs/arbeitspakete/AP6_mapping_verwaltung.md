# AP6 – Mapping-Verwaltung (Protokoll)

| | |
|---|---|
| **Datum** | 06.12.2026 |
| **Status** | **ABGESCHLOSSEN** (Abschlussfreigabe des Auftraggebers vom 06.12.2026). Entscheide E-1 bis E-6 umgesetzt (Kapitel 5); A6 behoben, A7 akzeptiert; automatisierte Nachweise je zweimal grün; manuelle Abnahme G-M1–G-M9 durch den Auftraggeber visuell geprüft und bestätigt (Kapitel 9). Versioniert mit dem Commit «AP6: Mapping-Verwaltung abschliessen (A6-Korrektur, Rundreise-Test, Abnahme)» (Freigabe zu Commit und Push vom 06.12.2026). |
| **Grundlagen** | `AP6_konzept_mapping_verwaltung.md` (O1–O8, R1–R8, F0–F3, T1–T23, G-M1–G-M9, Kapitel 13); `AP6_5c_planung.md`; `AP6_5d_planung.md` (O-5d-1 bis O-5d-14, Risiken A5–A7) |
| **Ausgangsstand** | `main` = `origin/main` = `d9d58c3` |

Dieses Protokoll fasst die Etappen von AP6 zusammen und dokumentiert die Abschlussphase vom 06.12.2026. Es ersetzt
die Planungsdokumente nicht; Einzelheiten zu den Etappen stehen dort. Nicht belegte Abnahmen sind ausdrücklich als
**«nicht belegt»** gekennzeichnet.

---

## 1. Etappen und Nachweise

| Etappe | Inhalt | Commit | Datum | Nachweis |
|---|---|---|---|---|
| 3 | Mapping-Verwaltung vorbereiten (`dozent/mappings.py`, additive Erweiterungen `common`) | `eab21b3` | 21.11.2026 | `tests/dozent/test_mappings.py` |
| 4 bis 5c-1 | Dozenten-API und Mapping-Oberfläche, Anzeige und Vergleich | `e674426` | 22.11.2026 | `test_api.py`, `test_app.py`, GUI-Selbsttest |
| 5c-2 | Teamkopien bearbeiten und verwalten | `9f27b7f` | 22.11.2026 | GUI-Selbsttest |
| 5c-3 | Vorlagen an Teams zuweisen | `2cc56e1` | 22.11.2026 | GUI-Selbsttest; Zuweisen manuell in G-M3 bestätigt (Kapitel 9) |
| 5c-4 | Übernehmen und Zurücksetzen in der Oberfläche (G39–G44) | – | – | **entfällt** gemäss E-1 (Kapitel 5.1): Weg über «Zuweisen an Teams …»; Backend unverändert vorhanden |
| 5c-5 | Import/Export für Teamkopien | in 5d umgesetzt | – | siehe 5d |
| 5d-1 und 5d-2 | Export und Team-Import | `91a411f` | 22.11.2026 | GUI-Selbsttest; Export und Import manuell in G-M6 bestätigt (Kapitel 9) |
| 5d-3a und 5d-3b | Vorlagen-Import | `aecf3fb` | 22.11.2026 | `AP6_5d_planung.md`, Kapitel 11.10 |
| 5d-3c | Konflikt- und Isolationstests | `ece9700` | 23.11.2026 | `AP6_5d_planung.md`, Kapitel 12.16 (GUI-Selbsttest 96/96) |
| 5c-6 / 5d-4 / 6 | Integration, Rundreise, Abschluss | – | 06.12.2026 | Kapitel 2 bis 9 dieses Protokolls; manuelle Abnahme durch den Auftraggeber bestätigt |

Nach AP6 haben spätere Arbeitspakete (AP5.2, AP5.3, AP7.x) die Dozenten-Anwendung erweitert (Einzelinstanz,
Reiter «Simulatoren» und «MQTT-Monitor», Schema 3). Diese Änderungen sind nicht Teil von AP6.

## 2. Abschlussphase 06.12.2026 – Schritt 0 (Ist-Zustand)

Umgebung: virtuelle Umgebung ausserhalb von OneDrive, Python 3.14.10, Aufruf immer mit `-B`. Vorher liefen keine
Python-Prozesse. Kein Broker, kein Netzwerk; nur temporäre Datenbanken.

| Prüfung | Befehl | Ergebnis | Dauer |
|---|---|---|---|
| Dozenten-Tests | `python -B -W error::DeprecationWarning -m unittest discover -s tests/dozent -t tests/dozent -p "test_*.py"` | 249 Tests OK, Exit-Code 0 | 113 s |
| GUI-Selbsttest, Lauf 1 | `python -B tests/dozent/gui_selbsttest.py` | 97/97, Exit-Code 0 | 62 s |
| GUI-Selbsttest, Lauf 2 | dito | 97/97, Exit-Code 0 | 62 s |

Der einzige Traceback in der Ausgabe beider Selbsttestläufe stammt aus dem absichtlichen Fall G12
(`raise RuntimeError("interner Fehler")`, unerwarteter Fehler darf das Fenster nicht blockieren) und ist kein Fehler.
Gegenüber Kapitel 12.16 der 5d-Planung (96/96) sind es heute 97 Fälle. Der Selbsttest wurde nach AP6 in zwei
AP7-Commits geändert (`88bdde0`, `3c4475f`); welcher Fall dazugekommen ist, wurde nicht einzeln geprüft.

## 3. Rundreise-Test (5d-4 / Etappe 6)

Neue Datei `tests/dozent/test_ap6_rundreise.py` (rein additiv; keine bestehende Testdatei geändert, keine
Produktivdatei geändert). Zwei getrennte temporäre Datenbanken A und B, nur öffentliche Methoden von
`MappingVerwaltung`.

Ausgangslage in A: Vorlage «Rundreise Büro» mit drei Zuordnungen (Umlaute; Übersetzung `ein/aus`; Paar
MQTT→KNX / KNX→MQTT auf demselben Topic; eine inaktive Zuordnung mit DPT 5.001), zugewiesen an Team 3, danach eine
eigene Änderung in der Teamkopie (Status `eigene_aenderungen`).

| Testfall | Prüfung |
|---|---|
| `test_vorlage_rundreise` | Export aus A → `import_lesen`/`import_uebernehmen` in B: Zuordnungen identisch, Version 1, `herkunft.version` aus A, keine Bestätigung nötig, keine Teamkopien mitgenommen, Beschreibung nicht übertragen (Format 1 enthält keine). Zweiter Export aus B gleich; erneuter Import nur mit «ersetzen», sonst nichts gespeichert |
| `test_team_rundreise` | Export Team 3 aus A → Import in Team 3 von B: Zuordnungen inkl. eigener Änderung identisch, Name gleich, `herkunft` der Datei = Vorlage/Version aus A, danach Status `ohne_vorlage` (F1), alle anderen Teams in B ohne Mapping (R7) |
| `test_team_rundreise_anderes_zielteam` | Import in Team 7: ohne Bestätigung «anderes_team» abgelehnt, mit Bestätigung Inhalt identisch, Team 3 in B unberührt |
| `test_quelle_unveraendert` | Export und Import verändern Vorlage und Teamkopie in A nicht |

Ergebnis: zwei Läufe, je 4/4 OK (0,19 s bzw. 0,18 s).

## 4. Regression und Integrität vor der A6-Korrektur (06.12.2026)

Offline-Regression, Aufruf gemäss `tests/LIESMICH.md` 3.1 (`-B -W error::DeprecationWarning`, Simulator mit
`-p "test_[pst]*.py"`), zwei vollständige Läufe nacheinander:

| Bereich | Lauf 1 | Lauf 2 |
|---|---|---|
| Grundlagen | 308 OK (8 s) | 308 OK (8 s) |
| Bridge | 539 OK (55 s) | 539 OK (54 s) |
| GUI (Bridge-GUI) | 146 OK (9 s) | 146 OK (9 s) |
| Dozenten | 253 OK (114 s) | 253 OK (113 s) |
| Simulator | 36 OK (17 s) | 36 OK (17 s) |

Alle Exit-Codes 0; keine Fehler, keine Tracebacks in den Ausgaben. Dozenten 253 = 249 (Schritt 0) + 4 neue
Rundreise-Fälle.

| Kontrolle | Ergebnis |
|---|---|
| `pip check` | «No broken requirements found.» |
| Originaldateien (`original/`, vier Dateien) | SHA-256 unverändert (`18bb2bd9…`, `3f322dd9…`, `18c6ce74…`, `902dbf52…`) |
| ETS-Datei `config/test/KNX Virtual Schalter.knxproj` | SHA-256 `f24b546c…` unverändert |
| `bewertung/` | Prüfsumme über alle Dateien unverändert; nicht versioniert, nicht verändert |
| Git | `main` = `origin/main` = `d9d58c3`; neu und unversioniert nur `tests/dozent/test_ap6_rundreise.py` und dieses Protokoll; keine geänderte versionierte Datei |
| Geschützte Bereiche während AP6 (`99c0c81..ece9700`) | `original/`, `src/simulator/`, `src/bridge/`, `src/dozent/prozesse.py`, `common/mapping.py`, `common/ergebnis.py`, `common/konfiguration.py`: **0 Commits** |
| Dieselben Bereiche nach AP6 (`ece9700..HEAD`) | durch spätere, freigegebene Arbeitspakete geändert: `src/bridge/` 11, `common/konfiguration.py` 3, `src/simulator/`, `prozesse.py`, `common/mapping.py` je 1 Commit; `original/`, `common/ergebnis.py` 0 |


Stand vor der A6-Korrektur. Die Wiederholung nach der Korrektur steht in Kapitel 7.

## 5. Entscheide des Auftraggebers vom 06.12.2026

| Nr. | Entscheid | Umsetzung |
|---|---|---|
| E-1 | **b** – keine zusätzliche GUI-Umsetzung von 5c-4; der bestehende Weg über «Zuweisen an Teams …» genügt | Kapitel 5.1 |
| E-2 | **a** – überholte Abnahmekriterien auf den aktuellen Projektstand anpassen; G-M5 durch die Prüfung der Einzelinstanz-Sperre ersetzen | Kapitel 8 und 9 |
| E-3 | **b** – A6 beheben, A7 akzeptieren und als Restrisiko dokumentieren | Kapitel 6 und 10 |
| E-5 | **ja** – Bildschirmaufnahmen unter `docs/arbeitspakete/nachweise/AP6/` | Ordner angelegt (mit `.gitkeep`); bei der manuellen Abnahme keine Aufnahmen erstellt (Kapitel 9.3) |
| E-6 | manuelle Abnahme **nach** E-1 und E-2 vorbereiten und dem Auftraggeber übergeben; er führt sie selbst durch | Kapitel 9 |

Freigegeben wurde zusätzlich ausdrücklich die Korrektur von A6 in `src/common/datenbank.py` mit den zugehörigen
Tests. A7 wird nicht behoben.

### 5.1 5c-4 und Entscheid O-5d-1

O-5d-1 (Planung 5d) legte fest: «5d jetzt, 5c-4 danach, eine gemeinsame Integration am Schluss; Abnahme AP6 erst
nach 5c-4». Mit E-1 entfällt 5c-4 als eigene Etappe. Die Bedingung «Abnahme AP6 erst nach 5c-4» ist damit
gegenstandslos; an ihre Stelle tritt die manuelle Abnahme nach der angepassten Liste (Kapitel 9).

Begründung (Befund der Startprüfung): `vorlage_uebernehmen` und `auf_vorlage_zuruecksetzen` rufen intern
`vorlage_zuweisen_team` mit der Vorlage der Teamkopie auf. «Zuweisen an Teams …» mit derselben Vorlage führt
dieselben Prüfungen aus (Vorlagenversion F3, Teamversion R2, Bestätigung «ersetzen» R1/R5, Bestätigung
«Unterschiede verwerfen» mit Unterschiedsliste R4). Ergebnis ist in beiden Fällen der Status
`entspricht_vorlage`. Die Backend-Methoden bleiben unverändert erhalten; die Oberfläche ruft sie weiterhin nicht
auf (statische Prüfung in `tests/dozent/test_app.py`). Die reservierten Selbsttestnummern G39–G44 bleiben unbelegt.
Das Planungsdokument `AP6_5d_planung.md` bleibt als historischer Planungsstand unverändert.

## 6. Korrektur A6

| | |
|---|---|
| **Ursache** | `Datenbank.vorlage_speichern` prüfte `erwartete_version` nur, wenn die Vorlage existiert. Fehlte sie (im Zeitfenster zwischen der Prüfung in `MappingVerwaltung._schreibweise_pruefen` und der Transaktion gelöscht), wurde sie still mit Version 1 neu angelegt. |
| **Korrektur** | `src/common/datenbank.py`, `vorlage_speichern`: fehlt die Vorlage und ist `erwartete_version` weder `None` noch `0`, wird `VersionsKonflikt` («Vorlage … existiert nicht mehr (erwartet Version n) – nichts gespeichert.») ausgelöst. Gleiche Regel wie bereits in `team_mapping_speichern`. 5 Zeilen hinzugefügt (davon 2 Kommentar), keine Zeile entfernt. |
| **Unverändert** | Anlegen mit `erwartete_version` 0 oder `None`; Verhalten bei bestehender Vorlage; Schema; Schnittstellen; alle Aufrufer. `VersionsKonflikt` ist eine Unterklasse von `DatenbankFehler` und wird von API und Oberfläche bereits als verständliche Meldung behandelt. |
| **Neue Tests** | `tests/grundlagen/test_ap6_a6_datenbank.py` (4 Fälle, Datenbankebene) und `tests/dozent/test_ap6_a6.py` (3 Fälle; Zeitfenster deterministisch erzwungen: Prüfung läuft normal, danach wird die Vorlage gelöscht – beim Bearbeiten und beim Import mit «ersetzen»). Bestehende Tests unverändert. |
| **Gegenprobe** | Die neuen Tests gegen den unveränderten Stand `d9d58c3` (Kopie im temporären Ordner): Grundlagen 4 Fehlschläge (3 Untertests + 1), Dozenten 2 Fehlschläge (Bearbeiten, Import) – A6 damit reproduziert. Mit Korrektur: 4/4 und 3/3 OK. |

## 7. Regression nach der A6-Korrektur (06.12.2026)

Aufruf wie in Kapitel 4, zwei vollständige Läufe; danach der GUI-Selbsttest zweimal.

| Bereich | Lauf 1 | Lauf 2 |
|---|---|---|
| Grundlagen | 312 OK (7 s) | 312 OK (8 s) |
| Bridge | 539 OK (55 s) | 539 OK (60 s) |
| GUI (Bridge-GUI) | 146 OK (9 s) | 146 OK (10 s) |
| Dozenten | **256, davon 1 Fehler** (119 s) | **256, davon 1 Fehler** (118 s) |
| Simulator | 36 OK (17 s) | 36 OK (18 s) |
| GUI-Selbsttest | 97/97, Exit-Code 0 (62 s) | 97/97, Exit-Code 0 (61 s) |

Grundlagen 312 = 308 + 4 neue A6-Fälle; Dozenten 256 = 253 + 3 neue A6-Fälle. Der einzige Traceback in den
Selbsttestausgaben stammt wieder aus dem absichtlichen Fall G12.

**Fehler (in beiden Läufen gleich, deterministisch):**
`test_mappings.TestT2VorlageBearbeiten.test_f2_restzeitfenster_dokumentiert` endet mit
`VersionsKonflikt: Vorlage «Licht» existiert nicht mehr (erwartet Version 1) – nichts gespeichert.`

**Analyse:** Der Test stammt aus Etappe 3 (`eab21b3`) und hält laut Docstring ausdrücklich das bisherige
Verhalten fest: «Wird die Vorlage zwischen der Vorprüfung in mappings.py und Datenbank.vorlage_speichern gelöscht,
legt die unveränderte AP3-Funktion sie als Version 1 neu an.» Er erzwingt genau das Zeitfenster von A6 und prüft
das Neuanlegen (`version == 1`). Grundlage ist das Restrisiko F2 (Konzept Kapitel 0.3: «durch einen Test
festgehalten»). A6 und dieses F2-Restrisiko sind derselbe Sachverhalt. Mit E-3 ist das Verhalten nicht mehr
gewollt; der Test schlägt deshalb wie erwartet fehl. Kein anderer Test ist betroffen.

**Behebung nach Freigabe (Option a, Kapitel 13):** Der Test erwartet im selben erzwungenen Zeitfenster jetzt den
`VersionsKonflikt` (Meldung «existiert nicht mehr») und prüft zusätzlich, dass keine Vorlage neu entstanden ist
(Vorlagenliste leer, `mapping_vorlagen` und `vorlage_eintraege` je 0 Zeilen). Er bleibt erhalten, prüft strenger
als vorher und verweist im Docstring auf E-3. Kein anderer Test wurde geändert.

**Dozenten-Tests nach der Anpassung**, zwei vollständige Läufe:

| Bereich | Lauf 1 | Lauf 2 |
|---|---|---|
| Dozenten | 256 OK (117 s) | 256 OK (120 s) |

Exit-Code 0, keine Tracebacks. Die übrigen Bereiche und der GUI-Selbsttest sind durch die Testanpassung nicht
berührt; massgebend bleiben ihre Ergebnisse aus der Tabelle oben (je zweimal grün).

| Kontrolle | Ergebnis |
|---|---|
| `pip check` | nach der Korrektur erneut «No broken requirements found.» |
| Originale, ETS-Datei, `bewertung/` | unverändert (SHA-256) |
| Git | geänderte versionierte Dateien: `src/common/datenbank.py`, `tests/dozent/test_mappings.py`, `docs/arbeitspakete/AP6_konzept_mapping_verwaltung.md`; übrige Änderungen neue Dateien (Kapitel 11) |

## 8. Abnahmekriterien (Konzept Kapitel 13, angepasst gemäss E-2)

Angepasst sind die Kriterien 4, 9, 10, 11 und 12. Die ursprüngliche Fassung steht unverändert im Konzept.

| Nr. | Kriterium (Kurzform; angepasste Fassung *kursiv*) | Stand | Nachweis |
|---|---|---|---|
| 1 | Vorlagen erstellen, bearbeiten, löschen; verwendete nicht löschbar (R3) | automatisiert erfüllt; manuell bestätigt (G-M2, G-M8) | T1–T3; GUI-Selbsttest |
| 2 | Zuweisen an ein/mehrere Teams, Kopien unabhängig | automatisiert erfüllt; manuell bestätigt (G-M3) | T4, T5; 5c-3 |
| 3 | Vorlagenänderung ändert keine Kopie; Status «neue Vorlagenversion» | automatisiert erfüllt; manuell bestätigt (G-M3) | T6, T7 |
| 4 | Ersetzen nur nach Bestätigung, Unterschiede nur nach zweiter Bestätigung; *Übernehmen einer neuen Vorlagenversion und Zurücksetzen erfolgen in der Oberfläche über «Zuweisen an Teams …» mit derselben Vorlage (E-1)* | automatisiert erfüllt; manuell bestätigt (G-M4) | T8, T9; GUI-Selbsttest (Zuweisen mit Bestätigungen) |
| 5 | Erwartete Version bei jeder Änderung; Konflikte verständlich | automatisiert erfüllt; A6 behoben, A7 akzeptiertes Restrisiko (Kapitel 10) | T2, T10, T18; `test_ap6_a6*.py` |
| 6 | Export/Import Format 1 mit `herkunft` | automatisiert erfüllt; manuell bestätigt (G-M6) | T11, T12, T21; `test_ap6_rundreise.py` |
| 7 | Ungültige Dateien und Grenzen abgelehnt, Stand erhalten | automatisiert erfüllt; manuell bestätigt (G-M6) | T13–T16, T21 |
| 8 | Teamtrennung bei parallelen Zugriffen | automatisiert erfüllt | T17, T18 |
| 9 | Teams 1–10 idempotent, ohne bestehende Daten zu verändern; *AP6 selbst ändert das Schema nicht (während AP6 Version 1; heute Version 3 durch AP5.2/AP5.3, T19 prüft die aktuelle Version)* | erfüllt | T19; `git log 99c0c81..ece9700` |
| 10 | *Neue Tests der Abschlussphase in zwei Läufen, GUI-Selbsttest zweimal bestanden, Regression aller Bereiche (Grundlagen, Bridge, Bridge-GUI, Dozenten, Simulator) mit den aktuellen Zahlen grün* | erfüllt: Grundlagen 312, Bridge 539, Bridge-GUI 146, Simulator 36 je zweimal OK; Dozenten nach der Testanpassung (Kapitel 13) zweimal 256 OK; GUI-Selbsttest zweimal 97/97 | Kapitel 3, 6, 7 |
| 11 | *Manuelle GUI-Tests G-M1–G-M8 nach der angepassten Liste (Kapitel 9; G-M5 = Einzelinstanz-Sperre) bestanden und dokumentiert; G-M9 als Beobachtung* | erfüllt – durch den Auftraggeber visuell geprüft und bestätigt (06.12.2026); keine Bildschirmaufnahmen | Kapitel 9 |
| 12 | *`original/`, `src/simulator/`, `src/bridge/`, `src/dozent/prozesse.py`, `common/mapping.py`, `common/ergebnis.py`, `common/konfiguration.py` während AP6 (`99c0c81..ece9700`) und in der Abschlussphase unverändert; in der Abschlussphase einzige Produktivänderung die freigegebene A6-Korrektur in `common/datenbank.py`; `pip check` ok; keine neuen Pakete* | erfüllt | Kapitel 4 und 7 |
| 13 | Anzeige nur mit `textContent`/`value`; Fehler blockiert Fenster nicht | automatisiert erfüllt; manuell bestätigt (G-M7) | T20, T22 (G12) |

## 9. Manuelle Abnahme (durchgeführt durch den Auftraggeber, 06.12.2026)

### 9.1 Vorbereitung

- **Vor dem Start die eigene Dozenten-Anwendung schliessen.** Die Einzelinstanz-Sperre gilt pro Benutzer, auch mit
  anderer Datenbank; sonst startet die Testinstanz nicht.
- Start mit einer **Test-Datenbank** in einem temporären Ordner, nicht mit der produktiven:
  `python -B src/dozent/app.py --db <Temp-Ordner>\ap6_abnahme.db`
- Eine neue Test-Datenbank enthält keinen Broker; der MQTT-Monitor startet deshalb nicht (Startablauf `app.py`,
  AP5.3). Für AP6 keinen Broker eintragen und keine Simulatoren starten.
- Importdateien für G-M6 und G-M7 liegen vorbereitet in einem temporären Ordner (ausserhalb des Repositorys,
  über die öffentliche API erzeugt und vorab geprüft):

| Datei | Zweck | Erwartung (vorab geprüft mit `import_lesen`) |
|---|---|---|
| `01_vorlage_gueltig.json` | Vorlage «Abnahme Import», 2 Zuordnungen | Vorschau ohne Bestätigung |
| `02_team5_gueltig_fuer_anderes_team.json` | Teamkopie von Team 5 | bei anderem Zielteam Bestätigung «anderes Team» |
| `03_ungueltig_syntax.json` | abgeschnittenes JSON | Meldung «kein gültiges JSON» |
| `04_falsche_formatversion.json` | `format_version` 2 | Meldung «Formatversion 2 wird nicht unterstützt» |
| `05_ungueltige_herkunft.json` | Herkunft mit unbekanntem Feld | Meldung zur Herkunft (mehrere Fehler) |
| `06_ueber_1_MB.json` | 1 100 406 Bytes | Meldung «Datei ist zu gross» |
| `07_html_bezeichnung.json` | Vorlage «Abnahme HTML», Bezeichnung `<img src=x onerror=alert(1)>` | wird als Text angezeigt |

### 9.2 Abnahmeliste (angepasst gemäss E-1 und E-2)

| Nr. | Schritt | Erwartet | Ergebnis |
|---|---|---|---|
| G-M1 | Anwendung mit Test-DB starten, Reiter «Mappings» | Schaltflächen erst nach dem Laden aktiv; Vorlagenliste leer; 10 Teams ohne Mapping | bestanden – visuell geprüft durch den Auftraggeber |
| G-M2 | «Neue Vorlage» mit 3 Zuordnungen; Fehler eingeben (ungültige GA z. B. `1/9/1`, doppelte Zuordnung) → «Prüfen»/«Speichern»; dann korrigieren | alle Fehler gleichzeitig gemeldet, Zeilen markiert, nichts gespeichert; nach Korrektur gespeichert (Version 1) | bestanden – visuell geprüft durch den Auftraggeber |
| G-M3 | «Zuweisen an Teams …» an Team 1–3; Teamkopie Team 2 bearbeiten und speichern; danach Vorlage ändern | nach dem Zuweisen alle drei «entspricht Vorlage v1»; nach dem Bearbeiten Team 2 «eigene Änderungen (Vorlage v1)»; nach der Vorlagenänderung alle drei «neue Vorlagenversion v2 – …»; Teams 4–10 unverändert «kein Mapping»; Symbol und Text in der Teamliste | bestanden – visuell geprüft durch den Auftraggeber; vollständig wiederholt mit Speichern (Kapitel 9.2.1) |
| G-M4 *(angepasst, E-1)* | Team 2: «Vergleich mit Vorlage» lesen; dann «Zuweisen an Teams …» mit derselben Vorlage nur für Team 2: erst abbrechen, dann beide Bestätigungen | Unterschiedsliste sichtbar; zwei Bestätigungsstufen («ersetzen», «Unterschiede verwerfen»); Abbrechen lässt die Kopie unverändert (Version gleich); nach Bestätigung Status «entspricht Vorlage v2» | bestanden – visuell geprüft durch den Auftraggeber; vollständig wiederholt mit Speichern (Kapitel 9.2.1) |
| G-M5 *(neu, E-2)* | Bei laufender Testinstanz in einer zweiten Konsole denselben Startbefehl erneut ausführen | Meldung «Die Dozenten-Anwendung läuft bereits. Bitte das geöffnete Fenster verwenden.», kein zweites Fenster, Exit-Code 1; erstes Fenster arbeitet unverändert weiter | bestanden – visuell geprüft durch den Auftraggeber |
| G-M6 | Export einer Vorlage und einer Teamkopie (echter Speichern-Dialog, auch Abbrechen); Import der Dateien 01–06 (echter Öffnen-Dialog, auch Abbrechen); Datei 02 in Team 4 | Dateinamensvorschlag; Abbrechen folgenlos; gültige Dateien mit Vorschau; ungültige mit verständlicher Meldung, nichts geändert; Team 4 nur nach Bestätigung «anderes Team», danach «ohne Vorlage» | bestanden – visuell geprüft durch den Auftraggeber |
| G-M7 | Datei 07 importieren und die Vorlage öffnen | Bezeichnung als Text sichtbar, kein Bild, kein Hinweisfenster | bestanden – visuell geprüft durch den Auftraggeber |
| G-M8 | Verwendete Vorlage löschen; danach eine unbenutzte (z. B. «Abnahme HTML») löschen | verwendete: abgelehnt mit Teamliste; unbenutzte: gelöscht | bestanden – visuell geprüft durch den Auftraggeber |
| G-M9 | Beobachtung: Lesbarkeit bei 1280 × 720 bzw. am Beamer | Beobachtung, kein Abnahmekriterium | bestätigt – visuell geprüft durch den Auftraggeber |

**Durchführung:**

| | |
|---|---|
| **Datum** | 06.12.2026 |
| **Prüfer** | Auftraggeber |
| **Nachweismethode** | persönliche visuelle Prüfung durch den Auftraggeber; Ergebnis von ihm schriftlich bestätigt: G-M1 bis G-M9 geprüft und erfolgreich |
| **Umgebung** | Dozenten-Anwendung gestartet mit der temporären Test-Datenbank `%TEMP%\ap6_abnahme\ap6_abnahme.db` (neu angelegt, Schema 3, Teams 1–10, kein Broker, keine Simulatoren); vorher lief keine Instanz |
| **Laufzeit** | 1. Durchgang: Fenster geöffnet 18:56:26, vom Auftraggeber geschlossen 19:00:56; Wiederholung G-M3/G-M4: 19:04:40 bis 19:08:55 (Kapitel 9.2.1) |
| **Programmabschluss** | beide Male ordnungsgemäss, Exit-Code 0; Konsole und Logdatei ohne Warnungen und Fehler; kein unerwarteter Abbruch |
| **Bildschirmaufnahmen** | keine erstellt (Kapitel 9.3) |

#### 9.2.1 Technischer Abgleich und Wiederholung G-M3/G-M4

Nach dem ersten Durchgang wurde die Abnahmedatenbank ergänzend **nur lesend** ausgewertet. Sie enthielt die
Vorlage «test» in Version 1 (3 Zuordnungen) und Teamkopien für Team 1–3 mit Herkunft «test v1» (Team 2 in
Version 3). Das bestätigte G-M1, G-M2 und das Zuweisen in G-M3. Bleibende Spuren einer gespeicherten
Vorlagenänderung (G-M3) und der Übernahme mit beiden Bestätigungen (G-M4) fehlten. Auf Entscheid des
Auftraggebers (Option b) wurden G-M3 (Rest) und G-M4 mit derselben Datenbank vollständig mit Speichern wiederholt.

| Objekt | Vor der Wiederholung | Nach der Wiederholung |
|---|---|---|
| Vorlage «test» | Version 1, 3 Zuordnungen | Version 4, 4 Zuordnungen (dreimal geändert und gespeichert) |
| Team 1 | Version 1, Herkunft v1 | unverändert |
| Team 2 | Version 3, Herkunft v1 | Version 4, Herkunft v2 (neu zugewiesen, als die Vorlage auf v2 stand) |
| Team 3 | Version 1, Herkunft v1 | Version 2, Herkunft v4 (zusätzlich neu zugewiesen, nicht verlangt) |

Ergebnis: Die gespeicherte Vorlagenänderung (G-M3) und die Übernahme der neuen Vorlagenversion durch erneutes
Zuweisen bei Team 2 mit eigenen Änderungen (G-M4, zwei Bestätigungsstufen nötig) sind in der Datenbank belegt.
Nicht aus der Datenbank ablesbar sind das folgenlose Abbrechen und die angezeigten Status; diese hat der
Auftraggeber visuell geprüft. Der Auftraggeber hat G-M3 und G-M4 nach der Wiederholung als **bestanden**
bestätigt.

### 9.3 Bildschirmaufnahmen (E-5)

**Keine Bildschirmaufnahmen erstellt.** Der Ordner `docs/arbeitspakete/nachweise/AP6/` enthält nur `.gitkeep`.
Die folgende Auswahl war vorgeschlagen und bleibt als Hinweis für spätere Aufnahmen (z. B. für die
Bedienungsanleitung) bestehen:

| Datei (Vorschlag) | Inhalt |
|---|---|
| `AP6_G-M1_mappings.png` | Reiter «Mappings» aktiv, Vorlagen- und Teamliste |
| `AP6_G-M2_fehler.png` | Fehlermeldungen beim Bearbeiten einer Zuordnung |
| `AP6_G-M3_zuweisen.png` | Dialog «Vorlage an Teams zuweisen» |
| `AP6_G-M3_status.png` | Teamliste mit unterschiedlichen Status |
| `AP6_G-M4_unterschiede.png` | zweite Bestätigung mit Unterschiedsliste |
| `AP6_G-M5_einzelinstanz.png` | Meldung der zweiten Instanz in der Konsole |
| `AP6_G-M6_import.png` | Importvorschau einer Teamkopie |
| `AP6_G-M7_html.png` | HTML-artige Bezeichnung als Text |

## 10. Risiken A5–A7

| Nr. | Stand |
|---|---|
| A5 | **akzeptiert** (O-5d-13, L4): Python übernimmt Name und Ziel aus den übergebenen Vorschau-Daten; die GUI verändert sie nachweislich nicht (statischer Test, G59a) |
| A6 | **behoben** (E-3, Kapitel 6) |
| A7 | **akzeptiertes Restrisiko** (E-3): Vorlagenversionen beginnen nach Löschen und Neuanlegen wieder bei 1, weil die Version pro Datensatz gezählt wird. Szenario: Vorschau zeigt «X», Version 1; ein zweiter Benutzer löscht «X» und legt eine neue «X» an (wieder Version 1); bestätigt der erste nun «ersetzen», wird die neue Vorlage ersetzt, ohne Konflikt. Voraussetzungen: zwei gleichzeitige Bearbeiter derselben Datenbank (seit AP5.2 nur noch über direkten Zugriff auf die Datenbankdatei möglich, weil die Anwendung nur einmal pro Benutzer läuft), Löschen **und** Neuanlegen mit gleichem Namen im Zeitraum zwischen Vorschau und Bestätigung. Folge: Inhalt der neuen Vorlage wird durch den bestätigten Import ersetzt; Teamkopien bleiben unverändert (E8). Behebung hätte eine API-/JS-Änderung oder eine Schemaänderung verlangt und wurde nicht beauftragt. |

## 11. Geänderte und neue Dateien (Abschluss-Commit)

| Datei | Art |
|---|---|
| `src/common/datenbank.py` | geändert, Korrektur A6 (+5 Zeilen) |
| `tests/grundlagen/test_ap6_a6_datenbank.py` | neu, Tests A6 (Datenbankebene) |
| `tests/dozent/test_ap6_a6.py` | neu, Tests A6 (Zeitfenster) |
| `tests/dozent/test_ap6_rundreise.py` | neu, Rundreise-Test |
| `docs/arbeitspakete/nachweise/AP6/.gitkeep` | neu, Ablage Bildschirmaufnahmen (E-5) |
| `docs/arbeitspakete/AP6_mapping_verwaltung.md` | neu, dieses Protokoll |
| `tests/dozent/test_mappings.py` | geändert, nur `test_f2_restzeitfenster_dokumentiert` (Freigabe Kapitel 13) |
| `docs/arbeitspakete/AP6_konzept_mapping_verwaltung.md` | geändert, Nachtrag beim Restrisiko F2 in Kapitel 0.3 |
| `README.md` | geändert, AP6-Zeile im Projektstand (Freigabe 06.12.2026) |

Diese neun Dateien bilden den Abschluss-Commit (Freigabe des Auftraggebers vom 06.12.2026; Push als Fast-Forward auf `d9d58c3`). Kein Tag. Keine Pakete installiert. Keine weiteren Änderungen an `src/`, `config/`, `original/`,
an bestehenden Tests oder an den Planungsdokumenten.

## 12. Aufwand

Keine Budgetänderung durch dieses Protokoll. Die Erfassung des Aufwands der Abschlussphase und die Zuordnung zu
den verfügbaren Arbeitstagen (CLAUDE.md §7) legt der Auftraggeber fest.

## 13. Bestehender Test zum Restrisiko F2 (erledigt)

| | |
|---|---|
| **Befund** | `tests/dozent/test_mappings.py`, `TestT2VorlageBearbeiten.test_f2_restzeitfenster_dokumentiert` hält das mit E-3 behobene Verhalten fest und schlägt seit der Korrektur fehl (Kapitel 7). |
| **Optionen** | a) Test so anpassen, dass er im selben Zeitfenster den `VersionsKonflikt` erwartet und prüft, dass keine Vorlage neu entstanden ist (strengere Prüfung, keine Abschwächung); Docstring auf E-3 verweisen · b) Test unverändert lassen und als bekannten Fehlschlag führen · c) A6-Korrektur zurücknehmen |
| **Empfehlung** | **a** – der Test bleibt erhalten und prüft danach das neue, gewollte Verhalten. Zusätzlich im Konzept Kapitel 0.3 beim Restrisiko F2 einen Nachtrag «Zeitfenster beim Löschen behoben durch E-3 (06.12.2026); Restrisiko Gross-/Kleinschreibung bleibt» anbringen. |
| **Entscheid** | **Option a**, vom Auftraggeber am 06.12.2026 ausdrücklich freigegeben |
| **Umsetzung** | Test angepasst (Kapitel 7); Nachtrag im Konzept Kapitel 0.3 beim Restrisiko F2 mit Verweis auf E-3 und die A6-Korrektur; Dozenten-Tests zweimal 256 OK |
| **Status** | **erledigt** |

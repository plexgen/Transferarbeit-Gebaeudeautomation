# AP11 – Kurzkonzept: Qualitätssicherung und Fehlerbehebung (AP11-0)

| | |
|---|---|
| **Datum** | 09.12.2026 |
| **Status** | Kurzkonzept zur Prüfung, am 09.12.2026 erweitert (Q-2-Analyse, Q-14, Prüfübersicht, Zuordnung der geschützten Bereiche, Priorisierung; Kapitel 3a, 4a, 5a, 5b). Die **Durchführung** beginnt erst nach dem S4/OA-4-Prüftermin und einer gesonderten Freigabe. In diesem Konzept wird nichts behoben. **Nachtrag 11.12.2026:** endgültige Entscheide eingearbeitet (Kapitel 1a); ausführbare Prüfliste: [AP11_pruefliste.md](AP11_pruefliste.md). **Durchführung 11.12.2026:** auf Freigabe des Auftraggebers ohne S4/OA-4; Ergebnis im [AP11-Protokoll](AP11_qualitaetssicherung.md) |
| **Grundlagen** | [Restarbeitsplanung](../planung/Restarbeitsplanung_Abschluss_Transferarbeit.md), Kapitel 4 und 5; Plan [AP2.1](AP2.1_architektur.md) (AP11, Muss, 1,00 AT); [AP7.5](AP7_5_bridge_gui.md) Kapitel 11; [AP7.7](AP7_7_mehrteambetrieb.md) Kapitel 7; [AP9](AP9_gesamttest.md) Kapitel 9 und 10; [tests/LIESMICH.md](../../tests/LIESMICH.md) |
| **Plan / Restschätzung / Ist** | 1,00 AT / 1,0–2,5 AT / **noch nicht erfasst** |

## 1. Ziel und Abgrenzung

- **Ziel:**
  - Bekannte Mängel klassifizieren, freigegebene beheben und den Rest begründet dokumentieren.
  - Die Abgabebasis mit einer vollständigen, zweimal grünen Regression sichern.
- **Nicht im Umfang:**
  - neue Funktionen (AP7.7-OP-3 `--basis`, F2, F3);
  - OA-3 (Entscheid 09.12.2026: nur dokumentieren);
  - Schemaänderungen;
  - weitere Bussysteme;
  - AP10;
  - Nachweise, die wegen G1 und E1 nicht möglich sind.

## 1a. Endgültige Entscheide (11.12.2026)

| Nr. | Entscheid des Auftraggebers | Folge für AP11 |
|---|---|---|
| Q-2 | Option a: nur dokumentieren; Abhilfe `PYTHONIOENCODING=utf-8` | keine Codeänderung; bleibt funktional bestehen |
| Q-14 | direkte Versionen dokumentieren, auf nicht festgelegte Folgeabhängigkeiten hinweisen; keine vollständige Fixierung ohne gesonderte Freigabe | erledigt in `installation.md` 3.4 |
| OA-3 (Q-12) | bleibt als bekanntes Verhalten dokumentiert | keine Änderung |
| Geschützte Bereiche | Fehler werden **nur dokumentiert und übergeben** | ersetzt die bisherige Regel «Änderung mit Einzelfreigabe» (Kapitel 2, 5, 5a, 7) |
| Regression | vollständige Regression und GUI-Selbsttest bleiben Bestandteil | T-0 und T-2 unverändert |
| E-R-12 (Q-4) | Entscheid nach dem S4-Prüftermin | fällt er auf «korrigieren», braucht es eine ausdrückliche Ausnahme, weil `src/bridge/gui/` geschützt ist |

Ergebnis: Nach heutigem Stand ist in AP11 **keine Codekorrektur** vorgesehen. AP11 besteht aus Prüfen, Klassifizieren,
Dokumentieren und Übergeben.

## 2. Fehlerklassifikation

| Klasse | Definition | Umgang | Beispiel |
|---|---|---|---|
| **K1 kritisch** | Datenverlust; falscher oder unerwarteter KNX-Befehl; Absturz ohne Wiederanlauf; Verletzung der Teamtrennung oder einer Sicherheitsgrenze (E12) | sofort melden und AP11 anhalten; im geschützten Bereich dokumentieren und übergeben, Entscheid des Auftraggebers | – (derzeit kein bekannter Fall) |
| **K2 hoch** | Funktion beeinträchtigt, Umgehung möglich; Soll-Ziel nicht erfüllt (z. B. S4 nicht bedienbar) | im geschützten Bereich dokumentieren und übergeben; sonst beheben nach Freigabe, wenn höchstens 0,5 AT und ohne Architektureingriff | ggf. S4-Befund |
| **K3 gering** | Darstellung, Meldungstext, Komfort | dokumentieren | Konsolen-Umlaute, Tcl-Meldung beim Schliessen |
| **K4 Dokumentation** | Text- oder Statusfehler in Doku oder Docstring | Docstrings in `src/` dokumentieren und übergeben; übrige Doku in AP12 | AP7.7-OP-6 |

Priorität innerhalb einer Klasse:
1. Bezug zu Muss oder Soll vor Kann.
2. Bedienbarkeit im Unterricht vor Entwicklerkomfort.
3. Kleiner Eingriff vor grossem.

## 3. Mängelliste

Ausgangslage vor dem Prüftermin.

| Nr. | Mangel | Herkunft | Klasse (Vorschlag) | Massnahme | Ort | Aufwand |
|---|---|---|---|---|---|---:|
| Q-1 | Docstring «dort noch nicht eingebunden» | AP7.7-OP-6 | K4 | geschützt: dokumentieren und übergeben | `src/common/einzelinstanz.py` | <0,1 |
| Q-2 | Umlaute in Konsolen- und Pipe-Ausgaben | AP7.7-OP-7 | K3 | **entschieden 11.12.2026:** nur dokumentieren (Option a); funktional nicht behoben | Logging bzw. Ausgabe von Bridge und Dozent | 0 |
| Q-3 | Tcl-Meldung `invalid command name "…_takt"` beim Schliessen | AP7.5 Kap. 11 Nr. 1 | K3 | geschützt: dokumentieren und übergeben | `src/bridge/gui/fenster.py` | – |
| Q-4 | DPI und Fenstergrösse der Bridge-Oberfläche | AP7.5 Nr. 2; S4 | K2 oder K3 nach Prüftermin (E-R-12) | Entscheid nach Prüftermin; keine DPI-Anpassung vorher | `src/bridge/gui/` | 0,25–0,5 |
| Q-5 | Systemzeitänderung wird nicht berücksichtigt | AP7.5 Nr. 3 | K3 | dokumentieren | – | – |
| Q-6 | frühere versehentliche Verbindung zu einem öffentlichen Broker in einem Test | AP7.5 Nr. 4 | K3 | dokumentiert lassen | – | – |
| Q-7 | widersprüchlicher Diagnose-Text im Randfall «gespeichert, nicht aktiv» | AP7.5 Nr. 5 | K3 | dokumentieren; Kernkorrektur war nicht freigegeben | `src/bridge/` | – |
| Q-8 | Dateidialog und Tk-Takt nicht praktisch geprüft | AP7.5 Nr. 6 | – | durch S4-Zelle B-150-dlg abgedeckt | – | – |
| Q-9 | schwacher Rückruf ohne Protokoll | AP7.5 Nr. 7 | K3 | akzeptiert | – | – |
| Q-10 | AP6 A7 | AP6 | – | akzeptiertes Restrisiko | – | – |
| Q-11 | GUI-Bezeichnungen eingehender Telegramme nur offline | P1-Rest | K3 | optional kurzer Realblick mit **einem** Tunnel; sonst Grenze | – | 0–0,25 |
| Q-12 | Simulatorstatus «startet …» | OA-3 | K3 | **dokumentiert** (Entscheid 09.12.2026: funktional nicht ändern); in `dozent.md` 5.3 und `einschraenkungen.md` | – | 0 |
| Q-13 | Befunde des S4/OA-4-Prüftermins | Prüftermin | je Befund | je Befund | offen | offen |
| Q-14 | Mittelbare Pakete nicht festgelegt; Neuinstallation liefert neuere Versionen | AP12-1b, B-1 | K3 | **entschieden 11.12.2026:** dokumentiert (`installation.md` 3.4); keine vollständige Fixierung | – | 0 |

**Beobachtung zu Q-2 (09.12.2026, bei der Vorbereitung der S4-Umgebung):**
- `python -m bridge --einrichten` schreibt seine Meldung bei umgeleiteter Ausgabe (Pipe) in der Windows-Codepage
  cp1252: «ü» erscheint als Byte `0xFC`.
- Ein Leser, der UTF-8 erwartet, zeigt deshalb Ersatzzeichen (�).
- Das passt zu AP7.7-OP-7. Am 11.12.2026 gezielt bestätigt: Bridge (`--einrichten`) und das Logging der
  Dozenten-Anwendung liefern umgeleitet cp1252, mit `PYTHONIOENCODING=utf-8` dagegen UTF-8.
- Korrektur: Die AP12-1b-Ausgabe war kein Beleg, weil dort `PYTHONIOENCODING` bereits gesetzt war.

## 3a. Analyse Q-2 (Lesen des Codes, ohne Änderung; 09.12.2026)

| Komponente | Konsolenausgabe | Kodierung bei Umleitung | Protokolldatei |
|---|---|---|---|
| Bridge | `logging.StreamHandler(sys.stderr)` (`src/bridge/__main__.py:316`); auch die Meldungen von `--einrichten` laufen darüber | Standard von Python unter Windows: `locale.getpreferredencoding()` = cp1252 | UTF-8 |
| Dozenten-Anwendung | `logging.StreamHandler()` (`src/dozent/app.py:93`), also `sys.stderr` | cp1252 | UTF-8 (`app.py:149`) |
| Simulator | `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` (`src/simulator/hallenbad.py:417-418`) | UTF-8 | – |
| Simulator, von der Dozenten-Anwendung gestartet | `Popen(..., encoding="utf-8")` mit `PYTHONIOENCODING=utf-8` (`src/dozent/prozesse.py:352-355`) | UTF-8 | – |

Ergebnis:
- Nachgewiesen betroffen ist die **umgeleitete oder weitergereichte** Konsolenausgabe von Bridge und
  Dozenten-Anwendung (Byte `0xFC` statt UTF-8).
- Für die direkte Ausgabe in ein Konsolenfenster meldet AP7.7-OP-7 ebenfalls falsch dargestellte Umlaute «je nach
  Codepage» (hier 850). Dieser Fall ist nicht gesondert nachgestellt.
- Protokolldateien, MQTT-Nutzdaten und die Weboberfläche sind nicht betroffen. Kein Datenverlust, kein Fehlverhalten
  → Klasse **K3** bestätigt.

Optionen (**entschieden 11.12.2026: Option a**; b und c entfallen):

| Option | Eingriff | Bereich | Risiko | Empfehlung |
|---|---|---|---|---|
| a | Nur dokumentieren: `PYTHONIOENCODING=utf-8` bei Umleitung (bereits in `installation.md` 3.5 und `einschraenkungen.md`) | keiner | keines | **gewählt** |
| b | In Bridge und Dozent vor dem Anlegen des Handlers `sys.stderr.reconfigure(encoding="utf-8", errors="replace")`, wie beim Simulator | `src/bridge/__main__.py` (geschützt), `src/dozent/app.py` | gering; Konsolenfenster mit alter Codepage könnten Umlaute anders zeigen; additive Tests nötig | entfällt |
| c | Nur die Bridge anpassen (Hauptfall: Team-PC, Ausgabe in Datei) | `src/bridge/__main__.py` (geschützt) | wie b | entfällt |

## 4. Testumfang und Regression

| Stufe | Inhalt | Wann |
|---|---|---|
| T-0 Ausgangsregression | fünf Offline-Bereiche nach `tests/LIESMICH.md` 3.1 (`-B -W error::DeprecationWarning`), Dozenten-GUI-Selbsttest, `pip check` | vor der ersten Änderung |
| T-1 Änderungstests (derzeit keine Korrektur vorgesehen) | je Korrektur additive Tests oder dokumentierte Sichtprüfung; bestehende Tests unverändert | mit jeder Korrektur |
| T-2 Abschlussregression | wie T-0, **zweimal** hintereinander grün | nach der letzten Korrektur |
| T-3 gezielte Realprüfung | nur falls eine Korrektur Laufzeitverhalten berührt: kurzer Lauf mit lokalem Broker; KNX nur mit **einem** Tunnel | nach Bedarf |
| T-4 Integrität | Prüfsummen ETS-Datei, `original/`, `bewertung/`; `git diff` geschützter Bereiche nur mit freigegebenen Änderungen | Abschluss |

Referenzwerte aus AP9 (zweimal grün): grundlagen 312, bridge 539, gui 146, dozent 302, simulator 36, zusammen
1335 Tests; GUI-Selbsttest 103/103. Die vollständige Regression löst die AP7.6-Regressionseinschränkung (K18) formal
ab.

Nicht Teil der Regression: Online-Tests gegen öffentliche Broker (`tests/LIESMICH.md` Abschnitt 5). Reale
Mosquitto-Tests nur mit eigener Instanz auf `127.0.0.1`.

## 4a. Prüfübersicht (konkret)

Zum Ausführen gilt die [Prüfliste](AP11_pruefliste.md); hier steht nur die Übersicht.

Befehle aus `tests/LIESMICH.md` 3.1, im Projektordner mit der Projekt-venv (`python` = deren Interpreter):

| Nr. | Befehl (gekürzt) | Erwartet (Referenz) |
|---|---|---|
| R-1 | `python -B -W error::DeprecationWarning -m unittest discover -s tests/grundlagen -t tests/grundlagen -p "test_*.py"` | 312 OK |
| R-2 | dasselbe mit `tests/bridge` | 539 OK |
| R-3 | dasselbe mit `tests/gui` | 146 OK |
| R-4 | dasselbe mit `tests/dozent` | 302 OK |
| R-5 | `tests/simulator` mit `-p "test_[pst]*.py"` | 36 OK |
| R-6 | GUI-Selbsttest der Dozenten-Anwendung (wie AP9) | 103/103 |
| R-7 | `python -m pip check` | `No broken requirements found.` |
| R-8 | Statische Architekturprüfungen nach `tests/LIESMICH.md` 3.3 | OK |
| R-9 | Prüfsummen ETS-Datei, `original/`, `bewertung/` (nur Prüfsumme über alle Dateien, kein Lesen der Inhalte) | unverändert |

Referenzen:
- AP9 (08.12.2026): 1335 Tests zweimal grün, GUI-Selbsttest 103/103.
- **AP12-1b (09.12.2026):** dieselben 1335 Tests in einer **neuen** venv mit neueren mittelbaren Paketen grün
  (Q-14), ebenso in einem lokalen Klon; GUI-Selbsttest 103/103. Das stützt T-0, ersetzt es aber nicht, weil T-0 auf
  dem Stand unmittelbar vor der ersten Korrektur laufen muss.

Abweichende Testzahlen sind ein Befund. Bei einer kleineren Zahl gilt die Prüfung bis zur Klärung als nicht bestanden.

## 4b. Bekannte Fehler und Beobachtungen ausserhalb der Mängelliste

Nur zur Vollständigkeit; keine Massnahme in AP11 vorgesehen.

| Beobachtung | Quelle | Einordnung |
|---|---|---|
| G1: zweiter Tunnel auf einem KNX Virtual unzuverlässig | AP7.7-OP-2 | Grenze von KNX Virtual, keine Massnahme möglich |
| E1, AP7.7-OP-9a/-9b, V-AP9-8 | AP7.7, AP9 | Nachweisgrenze, dokumentiert |
| KNX-Unterbruch erst nach 80–110 s erkannt | AP7.5 Nr. 8 | Verhalten von xknx, dokumentiert |
| Bildlauf verschiebt sich bei hoher Telegrammfrequenz | AP7.5 Nr. 10 | K3, dokumentiert |
| Lese-Timeout in `tests/integration_mqtt/test_mosquitto.py` | AP7.5 Nr. 13 | Testcode, bestehender Test – nicht ändern; nur melden |
| Bridge-Oberfläche nicht DPI-bewusst angemeldet (beobachtet bei der S4-Vorbereitung) | S4-Vorbereitung | Teil von Q-4, Entscheid nach Prüftermin |

## 5. Umgang mit Fehlern in geschützten Bereichen

1. **Absolut unantastbar:** `original/`, ETS-Datei, `bewertung/`. Fehler werden höchstens dokumentiert.
2. **Geschützt, nur dokumentieren und übergeben** (Entscheid 11.12.2026): `src/` (Simulator, Bridge, `common/`,
   `dozent/mappings.py`), `config/`, Datenbankschema, bestehende Tests.
   - Je Fall ein Übergabeeintrag: Befund, Ort, Ursache, Wirkung, Klasse, Empfehlung, Umgehung.
   - Keine Umsetzung in AP11.
   - Übriger Code (`src/web/`, restliches `src/dozent/`): Korrektur nur mit Einzelfreigabe.
3. **Schemaänderungen:** in AP11 nicht vorgesehen. Falls unvermeidlich: nur mit Migration und Sicherungskopie,
   als eigener Entscheid ausserhalb von AP11.
4. **Tests:** Bestehende Tests werden nicht geändert, abgeschwächt oder entfernt. Ein fehlerhafter Test wird als
   Befund gemeldet.
5. **Abgeschlossene Pakete:** Korrekturen werden im AP11-Protokoll dokumentiert. Die Protokolle der Pakete erhalten
   höchstens einen kurzen Nachtrag mit Verweis.

## 5a. Zuordnung der Mängel zu den Schutzstufen

| Nr. | Ort einer möglichen Korrektur | Schutzstufe | Folge |
|---|---|---|---|
| Q-1 | `src/common/einzelinstanz.py` (nur Docstring) | 2 | dokumentieren und übergeben |
| Q-2 | – (Option a) | – | nur Dokumentation |
| Q-3 | `src/bridge/gui/fenster.py` | 2 | dokumentieren und übergeben |
| Q-4 | `src/bridge/gui/` | 2 | nach Prüftermin und E-R-12; eine Korrektur bräuchte eine ausdrückliche Ausnahme |
| Q-5, Q-6, Q-9, Q-10, Q-12 | – | – | nur Dokumentation |
| Q-7 | `src/bridge/` (Kern) | 2 | Kernkorrektur bisher nicht freigegeben; dokumentieren |
| Q-8, Q-11 | – | – | Prüfung, kein Eingriff |
| Q-13 | je Befund | je Befund | je Befund |
| Q-14 | – | – | nur Dokumentation |

Keine Position berührt Schutzstufe 1 (`original/`, ETS-Datei, `bewertung/`), das Datenbankschema oder bestehende
Tests.

## 5b. Priorisierung (Reihenfolge der Bearbeitung)

| Rang | Nr. | Begründung |
|---|---|---|
| 1 | Q-13 (soweit K1/K2), Q-4 | Soll-Ziel S4; Bedienbarkeit im Unterricht |
| 2 | Q-1, Q-3, Q-7 | Übergabeeinträge schreiben |
| 3 | Q-2, Q-5, Q-6, Q-8 bis Q-12, Q-14 | Dokumentation auf Vollständigkeit prüfen |

Muss vor Soll vor Kann bleibt massgebend. Wird das Budget knapp, gilt: Q-13/Q-4 nach Entscheid, alles andere nur
dokumentieren.

## 6. Ablauf

| Schritt | Inhalt | Restschätzung |
|---|---|---:|
| AP11-0 | dieses Kurzkonzept; nach dem Prüftermin um Q-13 ergänzen und zur Freigabe vorlegen | 0,15 |
| AP11-1 | T-0 Ausgangsregression | 0,15 |
| AP11-2 | S4-Befunde und Mängel klassifizieren (Prüfliste, Kapitel 3) | 0,15–0,35 |
| AP11-3 | Übergabeeinträge für geschützte Bereiche; Korrekturen nur bei ausdrücklicher Ausnahme (z. B. E-R-12) | 0,1–0,25; mit Ausnahme bis 0,75 |
| AP11-4 | T-2 und T-4 | 0,15 |
| AP11-5 | Protokoll `AP11_qualitaetssicherung.md`, Status in README und `CLAUDE.md`, Stand-Zeile `tests/LIESMICH.md` | 0,1–0,2 |

## 7. Abnahmekriterien

| Nr. | Kriterium |
|---|---|
| V-AP11-1 | T-0 und T-2 vollständig; T-2 zweimal grün; GUI-Selbsttest bestanden; `pip check` ohne Befund |
| V-AP11-2 | jeder Mangel aus Kapitel 3 klassifiziert und begründet dokumentiert, übergeben oder (nur mit Freigabe) behoben |
| V-AP11-3 | alle K1 und K2 dem Auftraggeber vorgelegt und von ihm entschieden |
| V-AP11-4 | keine bestehenden Tests geändert, abgeschwächt oder entfernt |
| V-AP11-5 | keine Änderung in geschützten Bereichen, ausser der Auftraggeber hat sie ausdrücklich ausgenommen |
| V-AP11-6 | Prüfsummen ETS-Datei, `original/`, `bewertung/` unverändert |
| V-AP11-7 | AP7.6-Regressionseinschränkung (K18) formal abgelöst und vermerkt |

## 8. Voraussetzungen für den Start

| Voraussetzung | Stand 11.12.2026 |
|---|---|
| Kurzkonzept AP11-0 | **erstellt** (dieses Dokument) |
| Prüfumgebung S4/OA-4 | **vorbereitet**; [Prüfliste S4/OA-4](nachweise/S4/pruefliste.md) und Formular bereit |
| S4/OA-4-Prüftermin durchgeführt (Q-13) | **verschoben**; Q-4, Q-8, Q-13 bleiben offen |
| Entscheid E-R-8 (OA-3) | **entschieden 09.12.2026:** nur dokumentieren |
| Entscheid E-R-12 (DPI Bridge) | **offen** bis zum Prüftermin |
| Entscheide zu Q-2 und Q-14 | **entschieden 11.12.2026** (Kapitel 1a) |
| Ausführbare Prüfliste | **erstellt 11.12.2026** ([AP11_pruefliste.md](AP11_pruefliste.md)) |
| Freigabe der Durchführung | **erteilt 11.12.2026**, autonomer Teil durchgeführt |

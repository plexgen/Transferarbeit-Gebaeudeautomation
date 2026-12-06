# AP6 – Konzept Mapping-Verwaltung

| | |
|---|---|
| **Datum** | 21.11.2026 (Erstfassung und Überarbeitung) |
| **Status** | Konzept freigegeben (O1–O8, R1–R8); Implementierung in Etappen; Entscheide F0–F3 zur Etappe 3 in Kapitel 0.3 |
| **Ausgangsstand** | Commit `99c0c81` (AP5 abgeschlossen) |
| **Grundlagen** | E3, E4, E5, E6, E8, E11, E13, E15, E16, T5–T8; Gesamtarchitektur Kapitel 4 und 6; AP1.3; AP3; AP5 (D4); Entscheide O1–O8 und Regeln R1–R8 (Kapitel 0) |

**Kennzeichnung:** **[E]** entschieden (Entscheidungsprotokoll oder freigegeben am 21.11.2026) · **[V]** Vorschlag ·
**[O]** braucht noch eine Entscheidung des Auftraggebers.

---

## 0. Entscheide des Auftraggebers (21.11.2026)

### 0.1 Entscheide O1–O8 [E]

| Nr. | Entscheid | Folge für das Konzept |
|---|---|---|
| **O1** | Minimales pywebview-GUI-Grundgerüst in AP6 | `src/dozent/app.py`, `api.py`, `src/web/`; nur Bereich «Mappings» (Kapitel 3, 4) |
| **O2** | **Keine** Schema-Version 2, **keine** zusätzliche Prüfsummenspalte nur für AP6 | Schema bleibt Version 1, keine Migration; «eigene Änderungen» werden durch Inhaltsvergleich mit der aktuellen Vorlage bestimmt (Kapitel 6) |
| **O3** | Optionales Feld `herkunft` im bestehenden JSON-Format 1; der Import muss es ausdrücklich erkennen und validieren | Ergänzung `common/import_export.py` (Kapitel 7.1) |
| **O4** | Versionsvergleich anhand der aktuellen Vorlagenversion; keine vollständige Versionshistorie | Vergleich Teamkopie ↔ aktuelle Vorlage (Kapitel 8.4) |
| **O5** | Teams 1–10 bei der ersten Datenbankinitialisierung automatisch und idempotent anlegen; bestehende Daten nicht überschreiben | `teams_sicherstellen()` (Kapitel 6.3) |
| **O6** | Kleiner automatisierter GUI-Selbsttest | T22 (Kapitel 9.1) |
| **O7** | E11 bleibt `{ok, daten, fehler}`; mehrere Validierungsfehler strukturiert in `daten` | Kapitel 5.1 |
| **O8** | Höchstens 1 MB pro Importdatei und 500 Zuordnungen; Prüfung im Python-Backend | Kapitel 7.2 |

### 0.2 Zusätzliche verbindliche Regeln [E]

| Nr. | Regel | Umgesetzt durch |
|---|---|---|
| R1 | Keine stille Überschreibung einer bestehenden Teamkopie beim erneuten Zuweisen einer Vorlage | P6, P8, 8.2 |
| R2 | Änderungen und Löschungen benötigen eine erwartete Version | P6 |
| R3 | Vorlagen mit verwendeten Teamkopien dürfen nicht gelöscht werden | 8.1, F2 |
| R4 | Eigene Teamänderungen bleiben bei Vorlagen-Updates geschützt | 6.2, 8.2 |
| R5 | Ein Ersetzen erfordert eine ausdrückliche Bestätigung | P8, G6 |
| R6 | Fehlerhafte Importe beschädigen keine bisher gültigen Daten | 7.2, T13–T16 |
| R7 | Teamänderungen bleiben strikt auf das jeweilige Team begrenzt | P9, T17, T18 |
| R8 | Vorhandene AP3- und AP5-Funktionen werden wiederverwendet | 1.2, 3 |

### 0.3 Entscheide F0–F3 zur Etappe 3 (21.11.2026) [E]

Grundlage: Vorbereitungsbericht Etappe 3. `Datenbank.vorlage_zuweisen` (AP3) liest die Vorlage zweimal
ausserhalb der Schreibtransaktion und bleibt unverändert.

| Nr. | Entscheid | Umsetzung |
|---|---|---|
| **F0** (Variante b) | Wird die Vorlage während des Zuweisens gelöscht, meldet die Mapping-Verwaltung «Vorlage wurde inzwischen gelöscht – nichts gespeichert». Behandelt werden **nur** (1) ein `sqlite3.IntegrityError` mit `sqlite_errorcode == 787` (Fremdschlüssel; Löschen zwischen Lesen und Schreiben) und (2) ein `TypeError`, der **unmittelbar** in `Datenbank.vorlage_zuweisen` entsteht (Löschen zwischen den beiden Lesezugriffen) – jeweils **nur**, wenn die Vorlage danach tatsächlich fehlt. Alle anderen `IntegrityError` und `TypeError` werden unverändert weitergegeben. | `mappings.VorlageGeloescht`, `MappingVerwaltung._ist_geloeschte_vorlage`; Rollback durch `Datenbank.transaktion()` (Fall 1) bzw. noch nichts geschrieben (Fall 2) |
| **F1** (Variante a) | Neue additive Funktion `Datenbank.team_mapping_ersetzen_ohne_vorlage(konfig, erwartete_version)`: ersetzt die Teamkopie vollständig in **einer** Transaktion, prüft die erwartete Version darin, setzt `vorlage_id` und `vorlage_version` auf `NULL`; Schema 1 unverändert | Import einer Teamkopie (`import_uebernehmen`) |
| **F2** (Variante a) | Existenz- und Schreibweisenprüfung (ohne Gross/Klein) in `mappings.py` **vor** dem Speichern; `vorlage_speichern` bleibt unverändert; keine zusätzliche Datenbankfunktion | `MappingVerwaltung._schreibweise_pruefen` |
| **F3** | Die Vorschau liefert die Vorlagenversion; jedes Zuweisungsziel enthält `erwartete_vorlagenversion`; unmittelbar vor dem Zuweisen wird sie erneut geprüft, bei Abweichung abgelehnt («neue Vorschau erstellen»); das Ergebnis pro Team nennt die tatsächlich zugewiesene Vorlagenversion | `zuweisen_vorschau`, `vorlage_zuweisen_team` |

**Restrisiken (dokumentiert, bewusst akzeptiert):**

- **F2:** Zwischen der Vorprüfung in `mappings.py` und `Datenbank.vorlage_speichern` bleibt ein Zeitfenster
  (Millisekunden). Wird eine Vorlage genau dann gelöscht, legt `vorlage_speichern` sie als Version 1 neu an
  (kein Überschreiben fremder Daten; durch einen Test festgehalten). Ebenso können zwei gleichzeitige
  Neuanlagen mit unterschiedlicher Gross-/Kleinschreibung die Prüfung beide passieren (Schema ohne
  entsprechende Eindeutigkeit, O2). Eine Lehrperson pro Datenbank macht beides sehr unwahrscheinlich.
  *Nachtrag 06.12.2026:* Der erste Teil (Neuanlage nach Löschen im Zeitfenster, Risiko A6) ist mit Entscheid
  E-3 behoben: `Datenbank.vorlage_speichern` meldet jetzt einen Versionskonflikt; der Test hält das neue
  Verhalten fest (`AP6_mapping_verwaltung.md`, Kapitel 6). Das Restrisiko der Gross-/Kleinschreibung bleibt.
- **F3:** Nach der Prüfung der Vorlagenversion liest `Datenbank.vorlage_zuweisen` die Vorlage erneut. Ändert sie
  sich genau in diesem Zeitfenster, wird die neuere Version zugewiesen; das Ergebnis meldet die tatsächlich
  zugewiesene Version. Eigene Teamänderungen bleiben geschützt (Teamversion und Bestätigungen werden vorher geprüft).
- **F0:** Wird eine Vorlage gelöscht und in derselben Millisekunde unter derselben internen `id` neu angelegt,
  greift der Fremdschlüssel nicht (extrem unwahrscheinlich).

---

## 1. Ist-Zustand und vorhandene Funktionen

### 1.1 Untersuchte Unterlagen und Code

`CLAUDE.md`, `README.md`, `gesamtarchitektur.md`, `entscheidungsprotokoll.md`, `AP2.1_architektur.md`,
`AP3_grundlagenmodule.md`, `AP5_*.md`, `AP1.3_pywebview_sqlite.md`;
Code in `src/common/` (`mapping`, `datenbank`, `import_export`, `konfiguration`, `ergebnis`, `dpt`, `topics`),
`src/dozent/`, `src/web/`, `tests/grundlagen/`, `tests/pywebview_sqlite_test/`.

Zusätzlich wurde das tatsächliche Verhalten mit einem Prüfskript gegen eine **temporäre** Datenbank
untersucht (Scratchpad, nicht im Projekt; siehe 1.4). Grundlagen-Tests vorher: 127/127.

### 1.2 Bereits vorhanden (wird wiederverwendet, R8)

| Bereich | Vorhanden in | Inhalt | |
|---|---|---|---|
| Datenmodell | `common.mapping` | `Zuordnung`, `MappingKonfiguration` (Vorlage = `team None`, Team = 1–10), `als_dict`, `zuordnung_aus_dict`, `konfiguration_aus_dict` | [E] |
| Validierung | `common.mapping` | `pruefe_konfiguration` liefert **alle** Fehler als verständliche Liste: GA, DPT (E13), Richtung, relatives Topic (T2), doppelte Bezeichnung (ohne Gross/Klein), doppeltes aktives Topic, gleiche GA mit anderem DPT, Überschneidung mit eingebauten Bridge-Funktionen (T5), Wertübersetzung richtungsabhängig (E16) | [E] |
| Teamkopie | `common.mapping.kopie_fuer_team` | tiefe, unabhängige Kopie (E8) | [E] |
| Schema | `common.datenbank` | Schema-Version 1: `teams`, `broker`, `mapping_vorlagen` (`name` UNIQUE, `version`, `geaendert`), `vorlage_eintraege`, `team_mappings` (`team_id` UNIQUE, `vorlage_id` → ON DELETE SET NULL, `vorlage_version`, `version`, `geaendert`), `team_eintraege`; CHECK für Richtung, DPT, aktiv | [E] T7, O2 |
| Zugriff | `common.datenbank.Datenbank` | eine Verbindung pro Aufruf, `BEGIN IMMEDIATE` … `COMMIT`/`ROLLBACK`, Fremdschlüssel an, Ablage nur lokal (E5) | [E] T8 |
| Vorlagen | `vorlage_speichern(konfig, beschreibung, erwartete_version)`, `vorlage_laden(name)` | neu bzw. vollständig ersetzen, Version +1, Validierung vor dem Speichern | [E] |
| Team-Mappings | `team_mapping_speichern(konfig, erwartete_version, vorlage)`, `team_mapping_laden(team)` → `(konfig, version, herkunft)` | ein Mapping pro Team, Herkunft (Vorlagenname, Vorlagenversion); Bearbeiten ohne `vorlage` behält den Vorlagenbezug | [E] |
| Zuweisen | `vorlage_zuweisen(name, team, erwartete_version)` | unabhängige Kopie mit Herkunft (E8) | [E] |
| Versionsprüfung | `VersionsKonflikt` | nur **wenn** `erwartete_version` übergeben wird (siehe 1.4) | [E] |
| JSON | `common.import_export` | Format `transferarbeit-ga-mapping`, **Formatversion 1** (T6), Kopf `format, format_version, art, team, name, exportiert, zuordnungen`; Import prüft Kopf (unbekannte Felder werden abgelehnt) und Inhalt vollständig; `exportiere_datei` atomar (E15) | [E] |
| Atomares Speichern | `common.konfiguration.speichere_json_atomar`, `lade_json` | temporäre Datei → fsync → `os.replace` (P9 nachgewiesen); verständliche Lesefehler | [E] |
| Rückgabeformat | `common.ergebnis.ok/fehler` | E11 | [E] |
| pywebview-Muster | `tests/pywebview_sqlite_test/` (AP1.3, Testcode) | `aufrufen()`-Hülle in JS (fängt abgelehnte Aufrufe ab), Anzeige nur mit `textContent`, Schaltflächen erst nach `pywebviewready`, Typprüfung in Python, Selbsttest über `evaluate_js` | [E] Muster; Code ist Testcode und wird nicht übernommen, sondern neu in `src/` geschrieben |
| Prozessverwaltung | `src/dozent/prozesse.py` (AP5) | in AP6 **nicht** angebunden, unverändert | [E] |

Vorhandene Tests: `test_mapping.py`, `test_datenbank.py` (Rundlauf, Versionskonflikt, Teamtrennung,
unabhängige Kopie, parallele Threads, Rollback), `test_import_export.py` (Rundlauf, Kopf-Fehler,
Bridge nur eigenes Team, Datei-Fehler).

### 1.3 Dozenten-Anwendung und Oberfläche

- `src/dozent/` enthält nur `prozesse.py` (AP5, Python-API ohne GUI).
- `src/web/` ist **leer** (nur `.gitkeep`).
- Das GUI-Grundgerüst besteht noch nicht (D4 aus AP5); es entsteht minimal in AP6 (O1). **[E]**
- Die Tabelle `teams` ist leer; Teams entstehen bisher nur über `team_anlegen`.
- Die bestehenden AP3-Tests legen nach `initialisieren()` selbst Teams an und erwarten bei Doppelanlage
  «existiert bereits» (`test_teams_1_bis_10`). Ein automatisches Anlegen **in** `initialisieren()` würde
  diese Tests brechen → Umsetzung von O5 in einer eigenen Funktion (6.3).
- Unter `%LOCALAPPDATA%\Transferarbeit-GA\` gibt es noch keine produktive Datenbank.
- pywebview 6.2.1 bietet `window.create_file_dialog(webview.FileDialog.OPEN | SAVE, file_types=…)`
  (vorhanden, im Fenster noch nicht ausprobiert).

### 1.4 Geprüftes Verhalten (Prüfskript, temporäre Datenbank)

| Nr. | Fall | Ergebnis | Bedeutung für AP6 |
|---|---|---|---|
| 1 | Vorlage ein zweites Mal speichern **ohne** `erwartete_version` | gespeichert (Version 2) | stilles Überschreiben möglich → R2 über die API erzwingen |
| 2 | Vorlage mit veralteter Version | `VersionsKonflikt` mit verständlicher Meldung | ✔ |
| 3 | Teamkopie bearbeiten, danach `vorlage_zuweisen` **ohne** `erwartete_version` | eigene Teamänderung **überschrieben** | R1/R4 nur erfüllt, wenn Version und Bestätigung immer verlangt werden |
| 4 | Vorlage per SQL gelöscht | Herkunft der Teamkopie danach `None` | R3 verhindert das im Ablauf |
| 5 | `vorlage_loeschen`, `team_mapping_loeschen`, `vorlagen_liste` | fehlen | neu nötig |
| 6 | Vorlage «licht» neben «Licht» | zulässig (UNIQUE beachtet Gross/Klein) | in der Oberfläche verwirrend → Prüfung im Code |
| 7 | leere Vorlage (0 Zuordnungen) | zulässig | in Ordnung (Vorlage im Aufbau) |
| 8 | Export-Kopf | ohne Herkunft und ohne Version | → O3 |
| 9 | Import mit zusätzlichem Kopffeld `herkunft` | abgelehnt («Unbekanntes Feld») | → O3: ausdrücklich erkennen und validieren |
| 10 | Formatversion 2 | abgelehnt | ✔ |
| 11 | doppelte Bezeichnung oder doppeltes Topic im Import | abgelehnt, alle Fehler auf einmal | ✔ |
| 12 | Team 1 und Team 2 parallel je 20 Speicherungen | keine Fehler, Versionen 23 bzw. 20 | Teamtrennung ✔ |

## 2. Fehlende Funktionen

| Nr. | Fehlt | Muss-Ziel | |
|---|---|---|---|
| F1 | Liste aller Vorlagen mit Version, Änderungszeit, Anzahl Zuordnungen und verwendenden Teams | 1 | [V] |
| F2 | Vorlage löschen, **blockiert**, solange Teamkopien sie verwenden | 1 | [E] R3 |
| F3 | Team-Mapping löschen (mit erwarteter Version) | 4 | [E] R2 / [V] |
| F4 | Versionsprüfung **erzwingen**: In der API ist `erwartete_version` Pflicht (0 = «neu») | 5, 8 | [E] R2 |
| F5 | Status einer Teamkopie durch Inhaltsvergleich mit der aktuellen Vorlage (ohne Prüfsumme) | 5 | [E] O2, O4 |
| F6 | Vergleich Teamkopie ↔ aktuelle Vorlage pro Zuordnung | 5, 8 | [E] O4 |
| F7 | Ersetzen nur mit ausdrücklicher Bestätigung; zusätzliche Bestätigung, wenn Unterschiede verloren gehen | 8 | [E] R1, R4, R5 |
| F8 | Optionales Feld `herkunft` in Export und Import (Format 1) | 6 | [E] O3 |
| F9 | Import-Abläufe mit Grössengrenzen, Vorschau, Konflikterkennung und Abbruch | 6, 7 | [E] O8, R6 / [V] Ablauf |
| F10 | Python-API für JavaScript (E11), Dateidialoge | alle | [V] |
| F11 | Minimales GUI-Grundgerüst und Bereich «Mappings» | alle | [E] O1 |
| F12 | Teams 1–10 automatisch und idempotent anlegen | 2 | [E] O5 |

## 3. Architektur

```
src/web/ (index.html · app.js · style.css)        Oberfläche, Anzeige nur mit textContent / value
        │  window.pywebview.api.*  (ein Thread pro Aufruf)
        ▼
src/dozent/app.py      Start: Datenbank initialisieren + Teams sicherstellen, Fenster, API übergeben
src/dozent/api.py      DozentenApi – dünne Schicht: Typprüfung, E11, Fehler abfangen + loggen, Dateidialoge
        ▼
src/dozent/mappings.py MappingVerwaltung – Abläufe: Versionspflicht, Bestätigungen, Status, Vergleich,
                       Zuweisen/Übernehmen, Import/Export inkl. Grenzen; keine SQL-Anweisungen
        ▼
src/common/datenbank.py      SQL und Transaktionen – Schema 1 unverändert; additive Funktionen
src/common/mapping.py        Validierung (unverändert)
src/common/import_export.py  Format 1 + optionales Feld «herkunft» (O3)
```

| Nr. | Punkt | |
|---|---|---|
| A1 | Aufteilung `app.py` / `api.py` / `mappings.py` gemäss Modulstruktur Gesamtarchitektur 1.2 (`dozent/ app · api · … · mappings`); `mappings.py` ist ohne Fenster testbar | [E] O1, Struktur / [V] Aufteilung |
| A2 | `common.datenbank`: **Schema 1 bleibt** (keine Spalte, keine Migration, `SCHEMA_VERSION = 1`). Neue **additive** Funktionen ohne Schemaänderung: `vorlagen_liste()`, `vorlage_loeschen(name, erwartete_version)` (prüft verwendende Teams in derselben Transaktion), `team_mapping_loeschen(team, erwartete_version)`, `teams_liste()`, `teams_sicherstellen()`. Bestehende Funktionen, Signaturen und Tests bleiben unverändert. | [E] O2, O5 / [V] Funktionsumfang |
| A3 | `common.import_export`: Export und Import des optionalen Felds `herkunft`; `importiere()` behält Signatur und Rückgabe (Bridge, E15-Speicher unverändert), neu `importiere_mit_herkunft()` und `exportiere(konfig, herkunft=None)` | [E] O3 / [V] Schnittstelle |
| A4 | `common.mapping` und `common.ergebnis` bleiben **unverändert**. Das Fehler-Ergebnis mit `daten` (O7) baut `api.py` auf `ergebnis.fehler()` auf. | [V] |
| A5 | Jeder API-Aufruf öffnet seine eigenen Verbindungen (über `Datenbank`); kein gemeinsamer Zustand ausser Pfad und Fenster | [E] T8 |
| A6 | Die Prozessverwaltung (AP5) wird in AP6 nicht angebunden. `DozentenApi` ist so gebaut, dass später ein Bereich «Simulatoren» (`SimulatorVerwaltung`) dazukommen kann; Fenster-Schliessen → `herunterfahren()` folgt mit M5. | [V] |
| A7 | Simulator, Bridge, `prozesse.py` und Original-Dateien werden nicht berührt | [E] |

## 4. GUI-Aufbau (minimales Grundgerüst, O1) [E]

### 4.1 Aufbau [V]

```
┌ Dozenten-Anwendung ─────────────────────────────────────────────────────────────┐
│ [Mappings] (später: Teams · Simulatoren · Monitor)                    Meldungen │
├──────────────────────┬──────────────────────────────────────────────────────────┤
│ VORLAGEN        [Neu]│ Vorlage «Licht EG»   Version 4 · geändert 21.11. 14:02   │
│ ▸ Licht EG   v4  3 T.│ Beschreibung […………………]                                    │
│   Jalousie   v2  0 T.│ ┌Nr┬Bezeichnung┬Richtung─┬Topic──────┬GA────┬DPT──┬Übers.┬Aktiv┐│
│ [Importieren]        │ │ 1│Licht Büro │MQTT→KNX │Licht/Buero│1/0/1 │1.001│ …    │ ☑   ││
│                      │ └──────────────────────────────────────────────────────────┘│
│ TEAMKOPIEN           │ [+ Zeile] [Prüfen] [Speichern] [Exportieren] [Löschen]   │
│ Team 1  Licht EG v4 ● entspricht Vorlage   │ [Zuweisen an Teams …]              │
│ Team 2  Licht EG v3 ▲ neue Vorlagenversion v4                                    │
│ Team 3  Licht EG v4 ✎ eigene Änderungen                                          │
│ Team 4  –             kein Mapping                                               │
│ … bis Team 10                                                                    │
├──────────────────────┴──────────────────────────────────────────────────────────┤
│ Prüfergebnis: ✖ Zuordnung 2 «Licht Flur»: Gruppenadresse «1/9/1»: Mittelgruppe … │
└─────────────────────────────────────────────────────────────────────────────────┘
```

| Nr. | Punkt | |
|---|---|---|
| G1 | Links: Vorlagenliste (Name, Version, Anzahl verwendender Teams) und Teamliste 1–10 mit Herkunft, Versionsstand und Status (8.3). Symbol **und** Text, nicht nur Farbe (Beamer, Farbsehschwäche). | [V] |
| G2 | Rechts: Editor für die ausgewählte Vorlage oder Teamkopie als Tabelle; Richtung und DPT als Auswahlliste (nur erlaubte Werte), `aktiv` als Kontrollkästchen. Für Teamkopien: Kopfbereich mit Herkunft, Vorlagenversion, eigener Version, Status und den Schaltflächen «Vergleichen», «Neue Vorlagenversion übernehmen», «Auf Vorlage zurücksetzen». | [V] |
| G3 | Wertübersetzung: aufklappbare Paarliste «MQTT-Wert → KNX-Wert» je Zuordnung; geprüft wird in Python. | [V] |
| G4 | «Prüfen» validiert ohne zu speichern und zeigt **alle** Fehler (aus `daten.fehlerliste`) in einer Liste; die betroffene Zeile wird markiert. «Speichern» prüft erneut in Python. | [V] |
| G5 | Ungespeicherte Änderungen werden markiert («● geändert»). Beim Wechsel der Auswahl erscheint eine Rückfrage. | [V] |
| G6 | Bestätigungsdialoge bei: Löschen; Ersetzen einer bestehenden Teamkopie (Zuweisen, Übernehmen, Zurücksetzen, Import); **zweite** Bestätigung mit Liste der Unterschiede, wenn Inhalte verloren gehen | [E] R5 / [V] Gestaltung |
| G7 | Konfliktmeldung, z. B.: «Die Teamkopie von Team 3 wurde inzwischen geändert (Version 5, geladen war 4). Nichts gespeichert. [Neu laden]» | [V] |
| G8 | Alle Daten werden nur mit `textContent` bzw. `value` angezeigt, nie mit `innerHTML` | [E] AP1.3 T10e, Gesamtarchitektur 7.1 |
| G9 | Keine Abfrage im Sekundentakt für Mappings. Neu geladen wird nach jeder Aktion und bei der Auswahl (E6 gilt für Überwachungsdaten). | [V] |
| G10 | Schaltflächen sind bis `pywebviewready` gesperrt und während eines laufenden Aufrufs gesperrt (kein Doppelspeichern) | [V] |
| G11 | `app.py --db <pfad>` für Test-DB (manuelle Tests, Selbsttest); Standard `%LOCALAPPDATA%\Transferarbeit-GA\dozent.db` (E5) | [V] |

## 5. Python-API

### 5.1 Regeln

| Nr. | Regel | |
|---|---|---|
| P1 | Rückgabe immer E11: Erfolg `{ok: true, daten}`, Fehler `{ok: false, fehler}`. | [E] E11, O7 |
| P2 | Bei mehreren Validierungsfehlern zusätzlich **in `daten`**: `{ok: false, fehler: "3 Fehler – nicht gespeichert", daten: {fehlerliste: ["Zuordnung 2 «…»: …", …]}}`. Kein weiteres Feld auf oberster Ebene. Die Hilfsfunktion dafür steht in `api.py` und baut auf `ergebnis.fehler()` auf. | [E] O7 / [V] Struktur |
| P3 | Alle Eingaben werden in Python auf Typ und Wertebereich geprüft (`str`, `int` ohne `bool`, `list`, `dict`, Teamnummer 1–10, Längen, höchstens 500 Zuordnungen auch beim Speichern, Beschreibung einer Vorlage höchstens 1000 Zeichen) | [E] AP1.3 T10c, O8, Beschreibungsgrenze (Vorgabe Auftraggeber) / [V] Grenze auch beim Speichern |
| P4 | Jede Methode fängt **alle** Ausnahmen ab: bekannte (`ValidierungsFehler`, `VersionsKonflikt`, `DatenbankFehler`, `KonfigurationsFehler`) mit ihrem Text, unbekannte mit «Unerwarteter Fehler – Details im Log» plus `logging.exception`. Das Fenster bleibt bedienbar. | [E] E11, Gesamtarchitektur 7.1 |
| P5 | Jeder Aufruf öffnet und schliesst seine Verbindungen selbst; SQLite serialisiert Schreibzugriffe mit `BEGIN IMMEDIATE` (Zeitlimit 5 s) | [E] T8 |
| P6 | `erwartete_version` ist bei **jeder** Änderung und Löschung Pflicht (`0` = «es darf noch nichts existieren»). Fehlt sie oder ist sie kein `int` → `ok: false`. | [E] R1, R2 |
| P7 | Dateidialoge öffnet Python (`create_file_dialog`); JavaScript erhält nur Ergebnis bzw. Vorschau. Abbruch des Dialogs → `{ok: true, daten: null}`. | [V] |
| P8 | Ersetzen einer bestehenden Teamkopie verlangt `ersetzen: true`. Unterscheidet sich der bisherige Inhalt vom neuen, verlangt es zusätzlich `unterschiede_verwerfen: true` (8.2). Fehlt eine Bestätigung → `ok: false` mit verständlichem Text, nichts gespeichert. | [E] R1, R4, R5 / [V] Parameter |
| P9 | Teamdaten werden nur mit ausdrücklicher Teamnummer gelesen und geschrieben; jede Teamänderung in einer eigenen Transaktion | [E] R7, Gesamtarchitektur 6.4 |

### 5.2 Methoden [V]

| Methode | Eingabe | Rückgabe `daten` |
|---|---|---|
| `vorlagen_liste()` | – | `[{name, beschreibung, version, geaendert, anzahl, teams:[n…]}]` |
| `vorlage_laden(name)` | str | `{name, beschreibung, version, geaendert, zuordnungen:[…], teams:[n…]}` |
| `pruefen(daten)` | Mapping-Dict | `{gueltig, fehlerliste}` – speichert nichts (immer `ok: true`, wenn die Eingabe lesbar war) |
| `vorlage_speichern(daten, erwartete_version)` | Dict, int ≥ 0 | `{name, version, teams_betroffen:[n…]}` (Hinweis: deren Kopien bleiben unverändert) |
| `vorlage_loeschen(name, erwartete_version)` | str, int ≥ 1 | `{name}`; abgelehnt, wenn Teamkopien darauf verweisen (Teams in der Meldung), R3 |
| `teams_uebersicht()` | – | `[{team, teamname, mapping: null \| {name, version, geaendert, herkunft:{vorlage, vorlage_version} \| null, status}}]` für 1–10 |
| `team_mapping_laden(team)` | int | wie `vorlage_laden` plus `herkunft`, `status` (`geaendert` = gespeicherter Änderungszeitpunkt über `Datenbank.team_mapping_stand`, Schema unverändert) |
| `team_mapping_speichern(team, daten, erwartete_version)` | int, Dict, int ≥ 0 | `{team, version, status}`; Vorlagenbezug bleibt erhalten |
| `team_mapping_loeschen(team, erwartete_version)` | int, int ≥ 1 | `{team}` |
| `zuweisen_vorschau(name, teams)` | str, `[int]` | je Team `{team, bestehend: null \| {version, status}, unterschiede:[…]}` – für die Bestätigungsdialoge |
| `vorlage_zuweisen(name, ziele)` | str, `[{team, erwartete_version, ersetzen, unterschiede_verwerfen}]` | `{ergebnisse: [{team, ok, version \| fehler}]}` – jedes Team in **einer eigenen** Transaktion; ein Fehler bei Team 3 betrifft Team 4 nicht |
| `vergleich(team)` | int | `{status, vorlage_version_kopie, vorlage_version_aktuell, unterschiede:[…]}` (8.4) |
| `export_vorlage(name)` / `export_team(team)` | str / int | `{pfad}` oder `null` bei Abbruch |
| `import_lesen(art)` | `"vorlage"` / `"team"` | Vorschau `{daten, herkunft, name, team, anzahl, bestehend: null \| {version, status}, unterschiede}` oder `null` bei Abbruch |
| `import_uebernehmen(art, daten, ziel_team, erwartete_version, ersetzen, unterschiede_verwerfen)` | … | wie `…_speichern`; prüft **erneut** vollständig inkl. Grenzen |

«Übernehmen» und «Zurücksetzen» sind in der Oberfläche eigene Schaltflächen. Beide rufen
`vorlage_zuweisen` mit der Vorlage der Herkunft für dieses eine Team auf. **[V]**

`ok` auf oberster Ebene von `vorlage_zuweisen` ist `true`, wenn der Aufruf selbst gültig war; das Ergebnis
pro Team steht strukturiert in `daten` (O7). **[E]** O7 / **[V]** Form

## 6. Datenbank- und Versionskonzept

### 6.1 Versionen

| Nr. | Punkt | |
|---|---|---|
| V1 | Vorlage und Teamkopie haben je eine Versionsnummer (beginnt bei 1, +1 bei jeder Speicherung) und `geaendert` (ISO, UTC) | [E] vorhanden |
| V2 | Teamkopie vermerkt `vorlage_id` und `vorlage_version` beim Zuweisen, Übernehmen und Zurücksetzen | [E] E8 |
| V3 | Mehrere Änderungen nacheinander: Jede Speicherung braucht die zuletzt gelesene Version; die GUI arbeitet mit der zurückgegebenen neuen Version weiter. Speichert eine zweite Instanz dazwischen → Konflikt mit «Neu laden». | [E] R2 / [V] Ablauf |
| V4 | Keine Versionshistorie; verglichen wird mit der **aktuellen** Vorlagenversion | [E] O4 |
| V5 | Schema bleibt **Version 1**, keine neue Spalte, keine Migration | [E] O2 |

### 6.2 Erkennen eigener Änderungen ohne Prüfsumme [E] O2, O4 / [V] Regel

Grundlage sind die vorhandenen Felder `vorlage_version` der Teamkopie und `version` der Vorlage sowie der
Inhalt beider (Zuordnungen in gespeicherter Reihenfolge, Vergleich über `als_dict()`):

| Fall | Erkennbar? | Bewertung |
|---|---|---|
| Vorlagenversion der Kopie = aktuelle Version | **ja, exakt**: Die Vorlage ist seit dem Zuweisen unverändert, also sind Unterschiede eigene Änderungen | gleich → `entspricht_vorlage`; verschieden → `eigene_aenderungen` |
| Vorlagenversion der Kopie < aktuelle Version | **nur teilweise**: Ob ein Unterschied von der Vorlage oder vom Team stammt, ist ohne alte Vorlageninhalte nicht bestimmbar (O4) | gleich → `neue_version_inhalt_gleich` (nichts geht verloren); verschieden → `neue_version`, mit dem Hinweis «Unterschiede können eigene Änderungen enthalten» |

**Schutzregel (R4):** Beim Übernehmen, Zurücksetzen oder erneuten Zuweisen gilt jeder Unterschied zwischen
bisheriger Teamkopie und neuem Inhalt als **möglicherweise eigene Änderung**. Er geht nur verloren, wenn
er vorher angezeigt und mit `unterschiede_verwerfen` ausdrücklich bestätigt wurde. Die Regel ist
vorsichtig: Im Zweifel fragt die Anwendung nach, statt zu überschreiben. Im Dialog wird empfohlen, die
Teamkopie vorher zu exportieren.

### 6.3 Teams 1–10 (O5) [E] / [V] Umsetzung

| Nr. | Punkt | |
|---|---|---|
| D1 | Neue Funktion `Datenbank.teams_sicherstellen()`: legt in **einer** Transaktion nur die **fehlenden** Nummern 1–10 mit Namen «Team n» an (`INSERT … WHERE NOT EXISTS` bzw. `INSERT OR IGNORE` über `nummer UNIQUE`). Bestehende Teams (Name, aktiv, Startwerte) und Mappings werden nie verändert. Rückgabe: Liste der neu angelegten Nummern. | [E] O5 / [V] |
| D2 | Aufruf durch die Dozenten-Anwendung beim Start direkt nach `initialisieren()` (`app.py`, `MappingVerwaltung`). Auf einer leeren Datenbank entsteht so beim ersten Start der vollständige Satz; jeder weitere Aufruf ändert nichts (idempotent). | [V] |
| D3 | **Nicht** in `initialisieren()` selbst: Die AP3-Tests legen nach `initialisieren()` selbst Teams an (1.3) und würden sonst fehlschlagen; `initialisieren()` und die 127 Grundlagen-Tests bleiben unverändert. | [V] |
| D4 | Teamnamen ändern, Teams deaktivieren: nicht AP6 (spätere Teamverwaltung) | [V] |

### 6.4 Weitere Punkte

| Nr. | Punkt | |
|---|---|---|
| D5 | Löschen einer Vorlage prüft in **derselben** Transaktion, dass keine Teamkopie darauf verweist; sonst `DatenbankFehler` mit Teamliste. `ON DELETE SET NULL` bleibt als Rückfall im Schema. | [E] R3 / [V] |
| D6 | Vorlagennamen sind eindeutig ohne Unterscheidung von Gross/Klein; die Prüfung erfolgt in `mappings.py` vor dem Speichern (keine Schemaänderung) | [V] |
| D7 | Vorlage löschen und Team-Mapping löschen vergleichen die erwartete Version in derselben Transaktion | [E] R2 |

## 7. JSON-Import und -Export

### 7.1 Feld `herkunft` im Format 1 (O3) [E] / [V] Struktur

```json
{
  "format": "transferarbeit-ga-mapping",
  "format_version": 1,
  "art": "team",
  "team": 3,
  "name": "Licht EG",
  "exportiert": "2026-11-21T14:02:00.000+00:00",
  "herkunft": { "version": 5, "vorlage": "Licht EG", "vorlage_version": 4 },
  "zuordnungen": [ … ]
}
```

| Nr. | Regel | |
|---|---|---|
| J1 | `herkunft` ist **optional**; `format_version` bleibt **1**. Dateien ohne `herkunft` bleiben gültig (bisherige Exporte, E15-Speicher der Bridge). | [E] O3 |
| J2 | `herkunft` wird beim Import **ausdrücklich erkannt** (Teil von `KOPF_FELDER`) und **validiert**; ungültig → `ValidierungsFehler`, nichts übernommen. | [E] O3 |
| J3 | Prüfregeln: muss ein Objekt sein; nur die Felder `version`, `vorlage`, `vorlage_version` (unbekannte → Fehler); `version` ganze Zahl ≥ 1 (kein `bool`); `vorlage` `null` oder Text 1–100 Zeichen; `vorlage_version` `null` oder ganze Zahl ≥ 1; `vorlage` und `vorlage_version` sind beide gesetzt oder beide `null`; bei `art: "vorlage"` müssen `vorlage` und `vorlage_version` `null` sein (`version` ist die Vorlagenversion). | [V] |
| J4 | Export: Vorlage → `{version, vorlage: null, vorlage_version: null}`; Teamkopie → `{version, vorlage, vorlage_version}` bzw. `vorlage: null` ohne Vorlagenbezug. | [V] |
| J5 | `herkunft` dient **der Information**: Beim Import wird es angezeigt und geprüft, aber nicht in die Datenbank übernommen. Die Version vergibt die Datenbank, ein importiertes Team-Mapping hat keinen Vorlagenbezug. | [V] |
| J6 | `importiere(daten, erwartetes_team=None)` behält Signatur und Rückgabe und akzeptiert `herkunft` (Bridge in AP7). Neu: `importiere_mit_herkunft(daten)` → `(konfig, herkunft \| None)`. `exportiere(konfig, herkunft=None)`: ohne Angabe wie bisher. | [V] |
| J7 | Dateiname beim Export: `vorlage_<name>_v<version>.json` bzw. `team<nn>_<name>_v<version>.json` (unzulässige Zeichen ersetzt) | [V] |

### 7.2 Abläufe [V]

| Ablauf | Schritte |
|---|---|
| **Vorlage exportieren** | Vorlage laden → `exportiere(konfig, herkunft)` (prüft) → Speichern-Dialog → atomar schreiben (`speichere_json_atomar`) → Meldung mit Pfad |
| **Teamkopie exportieren** | wie oben, `art: team`, Teamnummer, Herkunft; diese Datei lädt die Bridge (E3, E4) |
| **Grenzen (O8)** | vor dem Lesen: `os.stat` → **> 1 MB** abgelehnt («Datei ist zu gross (1,4 MB, höchstens 1 MB)»); nach dem Lesen: **> 500 Zuordnungen** abgelehnt; Prüfung im Python-Backend (`mappings.py`), nicht in JavaScript **[E]** O8 |
| **Vorlage importieren** | Öffnen-Dialog → Grösse → `lade_json` → `importiere_mit_herkunft` (vollständig) → `art` muss `vorlage` sein → Vorschau (Name, Anzahl, Herkunft, ob der Name existiert, mit Version und verwendenden Teams) → Benutzer wählt *neue Vorlage* (Name frei), *bestehende ersetzen* (Bestätigung, `erwartete_version` = angezeigte Version) oder *Abbrechen* → speichern in **einer** Transaktion |
| **Teamkopie importieren** | Zielteam = ausgewähltes Team; `art` muss `team` sein. Andere Teamnummer in der Datei → Hinweis und ausdrückliche Bestätigung (Nummer wird auf das Zielteam gesetzt). Bestehendes Mapping → Vorschau mit Status und Unterschieden, `ersetzen` (+ `unterschiede_verwerfen`), `erwartete_version`. Gespeichert ohne Vorlagenbezug → Status `ohne_vorlage`. Nur das Zielteam wird geändert (R7). |
| **Ungültige JSON-Datei** | `KonfigurationsFehler` mit Zeile/Spalte bzw. «nicht UTF-8» → Meldung; nichts gespeichert |
| **Nicht unterstützte Formatversion** | `ValidierungsFehler` «Formatversion «2» wird nicht unterstützt (erwartet 1)» → Meldung; nichts gespeichert |
| **Ungültige Herkunft** | z. B. `version: 0`, unbekanntes Feld, `vorlage` ohne `vorlage_version` → Meldung; nichts gespeichert |
| **Doppelte Einträge** | gleiche Bezeichnung oder gleiches aktives Topic → alle Fehler in `daten.fehlerliste`; nichts gespeichert |
| **Konflikt mit vorhandenen Daten** | gleicher Vorlagenname bzw. Team hat schon ein Mapping → Vorschau zeigt das Bestehende; Ersetzen nur nach Bestätigung und mit Versionsprüfung; geändert seit der Vorschau → `VersionsKonflikt` |
| **Abbruch** | Dialog abgebrochen oder Vorschau verworfen → `null`, keine Änderung |
| **Fehler beim Speichern** | Transaktion → Rollback; bisheriger gültiger Stand und Version bleiben (E15, Gesamtarchitektur 6.6, R6) |

## 8. Teamkopien und Vorlagen-Updates

### 8.1 Vorlagen [V]

| Aktion | Verhalten |
|---|---|
| Erstellen | Name (Pflicht, ≤ 100 Zeichen, eindeutig ohne Gross/Klein), Beschreibung optional (**höchstens 1000 Zeichen**, Prüfung im Python-Backend, Vorgabe des Auftraggebers **[E]**; bei mehr: «Beschreibung ist zu lang (n Zeichen, höchstens 1000) – nichts gespeichert»), 0–500 Zuordnungen; `erwartete_version = 0` |
| Bearbeiten | Editor → Prüfen → Speichern mit geladener Version → Version +1. Vorher Hinweis, wenn Teams sie verwenden: «3 Teams verwenden diese Vorlage. Ihre Kopien bleiben unverändert und zeigen danach ‹neue Vorlagenversion›.» (E8) |
| Umbenennen | nicht in AP6 (der Name ist der Schlüssel) → Kann K2 |
| Löschen | Bestätigung + erwartete Version; **abgelehnt**, solange Teamkopien darauf verweisen: «Vorlage wird von Team 2, 5 verwendet. Erst dort eine andere Vorlage zuweisen oder die Teamkopie löschen.» **[E]** R2, R3 |

### 8.2 Teamkopien

| Aktion | Verhalten | |
|---|---|---|
| Zuweisen | Vorlage wählen → Teams auswählen → `zuweisen_vorschau` pro Team: «neu» / «ersetzt Kopie v5, Inhalt gleich» / «ersetzt Kopie v5 – **folgende Unterschiede gehen verloren:** …» → Bestätigung (`ersetzen`); bei Unterschieden zweite Bestätigung (`unterschiede_verwerfen`) → je Team `vorlage_zuweisen` mit `erwartete_version` | [E] R1, R4, R5 / [V] |
| Unabhängige Kopie | `mapping.kopie_fuer_team` (vorhanden) | [E] E8, R8 |
| Bearbeiten | nur dieses Team, mit erwarteter Version; Vorlagenbezug bleibt; Status danach `eigene_aenderungen` | [E] R2, R7 |
| Zurücksetzen auf Vorlage | erneutes Zuweisen der **aktuellen** Version derselben Vorlage (keine ältere verfügbar, O4); gleiche Bestätigungen wie beim Zuweisen | [E] O4 / [V] |
| Neue Vorlagenversion übernehmen | wie Zurücksetzen; angeboten bei `neue_version` und `neue_version_inhalt_gleich` | [V] |
| Eigene Änderungen vorhanden | **keine automatische Zusammenführung**; Unterschiede werden angezeigt (8.4), verworfen nur nach zweiter Bestätigung; sonst bleibt die Kopie, wie sie ist | [E] R4 / [V] |
| Löschen | Bestätigung + erwartete Version; danach «kein Mapping» | [E] R2 |

### 8.3 Status [E] O4 / [V] Bezeichnungen

| Status | Bedingung | Anzeige |
|---|---|---|
| `kein_mapping` | kein Eintrag | «–  kein Mapping» |
| `ohne_vorlage` | `vorlage_id` NULL (Import einer Teamkopie) | «○ ohne Vorlage» |
| `entspricht_vorlage` | Vorlagenversion = aktuell, Inhalt gleich | «● entspricht Vorlage v4» |
| `eigene_aenderungen` | Vorlagenversion = aktuell, Inhalt verschieden | «✎ eigene Änderungen (Vorlage v4)» |
| `neue_version_inhalt_gleich` | Vorlagenversion < aktuell, Inhalt gleich | «▲ neue Vorlagenversion v5 (Inhalt gleich)» |
| `neue_version` | Vorlagenversion < aktuell, Inhalt verschieden | «▲ neue Vorlagenversion v5 – Unterschiede können eigene Änderungen enthalten» |

### 8.4 Vergleich [E] O4 / [V] Darstellung

Paarweise nach Bezeichnung (ohne Gross/Klein) zwischen Teamkopie und **aktueller** Vorlage:
`nur_in_vorlage`, `nur_in_teamkopie`, `geaendert` (Felder alt → neu: Topic, GA, DPT, Richtung,
Übersetzung, aktiv), `gleich` (nur gezählt). Auch eine geänderte Reihenfolge gilt als Unterschied, weil der
Inhaltsvergleich in 6.2 die Reihenfolge berücksichtigt; sie wird als eigener Hinweis angezeigt.
Darstellung als Tabelle mit + / − / ≠. Derselbe Vergleich liefert die Liste «geht verloren» in den
Bestätigungsdialogen.

## 9. Testplan

### 9.1 Automatisierte Tests [V]

Ohne MQTT-Broker, ohne KNX Virtual; jeder Test hat eine eigene temporäre Datenbank; `unittest`, Aufruf wie bisher.
Bestehende Testdateien bleiben unverändert, neue Fälle kommen in neue Dateien.

| Nr. | Fall | Prüfung | Datei |
|---|---|---|---|
| T1 | Neue Vorlage erstellen | `vorlage_speichern(…, 0)` → v1, in der Liste; zweites Anlegen mit 0 → Konflikt «existiert bereits»; «licht» neben «Licht» abgelehnt | test_mappings |
| T2 | Vorlage bearbeiten | mit v1 → v2, Inhalt und `geaendert` neu; ohne oder mit falsch typisierter Version (`None`, `"1"`, `true`) → `ok: false` (R2) | test_mappings, test_api |
| T3 | Vorlage löschen | unbenutzt mit richtiger Version → gelöscht; verwendet → abgelehnt mit Teamliste, Vorlage und Teamkopien unverändert (R3); veraltete Version → Konflikt | test_mappings |
| T4 | Vorlage einem Team zuweisen | Team ohne Mapping → v1, Herkunft (Name, Version), Status `entspricht_vorlage`; mehrere Teams in einem Aufruf, je eigenes Ergebnis | test_mappings |
| T5 | Unabhängigkeit der Teamkopie | Teamkopie ändern → Vorlage und andere Teams unverändert (Inhalt und Version) | test_mappings |
| T6 | Vorlage ändern ohne Teamkopien zu ändern | Vorlage v2 → alle Teamkopien in Inhalt, Version und Herkunft gleich | test_mappings |
| T7 | Veraltete Teamkopie erkennen | danach Status `neue_version` bzw. `neue_version_inhalt_gleich` (zweite Vorlage nur mit neuer Beschreibung); Vergleich listet + / − / ≠ korrekt | test_mappings |
| T8 | Neue Vorlagenversion ausdrücklich übernehmen | ohne Aufruf keine Änderung; mit `ersetzen` (und bei Unterschieden `unterschiede_verwerfen`) → Inhalt = Vorlage v2, Herkunft v2, `entspricht_vorlage` | test_mappings |
| T9 | Eigene Teamänderungen schützen (R1, R4, R5) | Teamkopie ändern → `eigene_aenderungen`; erneutes Zuweisen bzw. Übernehmen (auch nach Vorlagenänderung) **ohne** `ersetzen` → abgelehnt; mit `ersetzen`, aber ohne `unterschiede_verwerfen` → abgelehnt; Kopie jeweils byte-gleich und gleiche Version; erst mit beiden Bestätigungen ersetzt | test_mappings |
| T10 | Versionskonflikt erkennen | zwei «Benutzer» lesen v1, beide speichern → zweiter erhält Konflikt mit Text, Inhalt = erster; gilt für Vorlage, Teamkopie, Zuweisen, Löschen (beide), Import | test_mappings |
| T11 | JSON-Vorlage exportieren/importieren | Rundlauf in Temp-Ordner, identische Zuordnungen; `herkunft` im Export korrekt (J4); Import als neue und als Ersatz mit Version | test_mappings |
| T12 | JSON-Teamkopie exportieren/importieren | Rundlauf; andere Teamnummer nur mit Bestätigung; Status danach `ohne_vorlage`; nur Zielteam geändert; Export mit `importiere(daten, erwartetes_team=None)` unter Angabe der Teamnummer (Bridge-Seite) ladbar | test_mappings |
| T13 | Ungültige JSON-Datei | Syntaxfehler, kein UTF-8, leer, kein Objekt → Meldung, DB unverändert | test_mappings |
| T14 | Nicht unterstützte Formatversion | 0, 2, `"1"`, fehlend → abgelehnt, DB unverändert | test_mappings |
| T15 | Ungültige Mappings | ungültige GA, DPT, Richtung, Topic, Duplikate, eingebaute GA → alle Fehler in `daten.fehlerliste` (O7), nichts gespeichert, über API und Import | test_mappings, test_api |
| T16 | Fehler beim Speichern ohne Verlust (R6) | Fehler mitten im Schreiben erzwingen (wie `test_fehler_beim_ersetzen_der_eintraege`) → Rollback, alter Inhalt und alte Version; Export in nicht beschreibbares Ziel → Fehler, bestehende Datei unverändert | test_mappings |
| T17 | Teamtrennung bei parallelen Zugriffen (R7) | 10 Threads, je ein Team, je 20 Speicherungen mit korrekter Version → keine Fehler, jede Teamkopie enthält nur eigene Daten, Versionen lückenlos | test_mappings |
| T18 | Mehrere gleichzeitige API-Aufrufe | 2 Threads speichern dasselbe Team mit derselben Version → genau einer ok, einer Konflikt; 20 gemischte Lese- und Schreibaufrufe parallel → alle E11, keine «database is locked», Temp-Ordner danach löschbar (keine offenen Verbindungen) | test_api |
| T19 | Teams 1–10 idempotent (O5) | leere DB → 10 Teams «Team n»; zweiter Aufruf → keine Änderung; vorhandene Teams mit eigenem Namen und Mapping → unverändert, nur fehlende ergänzt; `user_version` bleibt 1 (O2) | test_mappings |
| T20 | API-Robustheit | falsche Typen (`42`, `None`, `true`, Liste statt Dict), Team 0/11, unbekannte Felder → `ok: false` mit Text; unerwartete Ausnahme → `ok: false`, geloggt, nächster Aufruf funktioniert; Struktur immer genau E11 | test_api |
| T21 | `herkunft` (O3) und Grenzen (O8) | gültige Herkunft (Vorlage, Team, ohne Vorlage) akzeptiert; ohne `herkunft` akzeptiert; ungültig (kein Objekt, unbekanntes Feld, `version` 0/`true`/`"1"`, `vorlage` ohne `vorlage_version`, Vorlage mit `vorlage`) abgelehnt; `importiere()` liefert weiterhin nur die Konfiguration; Datei 1 MB + 1 Byte und 501 Zuordnungen abgelehnt, genau 500 akzeptiert | test_import_herkunft, test_mappings |
| T22 | GUI-Selbsttest (O6) | Fenster mit Test-DB: Bereitschaft, Vorlage über die Oberfläche anlegen, Fehleranzeige bei ungültiger GA, Zuweisen an Team 1, Status in der Teamliste, Bezeichnung mit `<img …>` als Text (kein Element im DOM), unerwarteter Fehler blockiert nicht | gui_selbsttest |
| T23 | Bestehende Tests | Grundlagen 127/127, Simulator 38/38, AP5 30/30 unverändert grün; `SCHEMA_VERSION` = 1 | – |

T22 ist ein eigenes Skript (wie `selbsttest.py` aus AP1.3). Es heisst nicht `test_*.py`, damit
`unittest discover` kein Fenster öffnet; es wird bei der Abnahme ausdrücklich gestartet. **[V]**

### 9.2 Manuelle GUI-Tests [V]

| Nr. | Test |
|---|---|
| G-M1 | Fenster starten; Schaltflächen erst nach `pywebviewready` aktiv; Vorlagen- und Teamliste (10 Teams) geladen |
| G-M2 | Vorlage mit 3 Zuordnungen anlegen, Fehler eingeben (GA `1/9/1`, Duplikat) → alle Meldungen, Zeilen markiert; korrigieren → gespeichert |
| G-M3 | Zuweisen an Team 1–3; Team 2 bearbeiten; Vorlage ändern → Status in der Teamliste korrekt (●, ✎, ▲) |
| G-M4 | Vergleich anzeigen; Übernehmen bei Team 2 → zwei Bestätigungen mit Liste der Unterschiede; Abbrechen lässt die Kopie unverändert |
| G-M5 | Zwei Instanzen mit derselben Test-DB → Konfliktmeldung, «Neu laden» funktioniert |
| G-M6 | Export- und Importdialog: öffnen, abbrechen, ungültige Datei, falsche Formatversion, ungültige Herkunft, Datei > 1 MB, anderes Team |
| G-M7 | Bezeichnung `<img src=x onerror=alert(1)>` → als Text angezeigt, kein Element im DOM |
| G-M8 | Vorlage löschen: verwendet → abgelehnt; unbenutzt → gelöscht |
| G-M9 | Lesbarkeit am Beamer (Schriftgrösse, Symbole + Text) und bei 1280 × 720 (Beobachtung) |

Manuelle Tests und T22 laufen mit einer Test-DB im Temp-Ordner, nicht mit der produktiven Datenbank. **[V]**

## 10. Betroffene und neue Dateien

| Datei | Art | Inhalt | |
|---|---|---|---|
| `src/dozent/app.py` | neu | pywebview-Start, `--db`, Datenbank initialisieren + Teams sicherstellen, Fenster | [E] O1 |
| `src/dozent/api.py` | neu | `DozentenApi` (Mapping-Methoden, E11 inkl. `daten` bei Fehlern, Dialoge) | [E] O1, O7 / [V] |
| `src/dozent/mappings.py` | neu | `MappingVerwaltung` (Abläufe, Status, Vergleich, Bestätigungen, Import/Export, Grenzen) | [V] |
| `src/web/index.html`, `app.js`, `style.css` | neu | minimales Grundgerüst + Bereich «Mappings» | [E] O1 |
| `src/common/datenbank.py` | **geändert, additiv** | `vorlagen_liste`, `vorlage_loeschen`, `team_mapping_loeschen`, `teams_liste`, `teams_sicherstellen`; **Schema 1 unverändert** | [E] O2, O5 / [V] Funktionsumfang |
| `src/common/import_export.py` | **geändert, additiv** | `herkunft` erkennen, prüfen, exportieren; `importiere_mit_herkunft`; Format 1 | [E] O3 |
| `tests/dozent/test_mappings.py`, `test_api.py` | neu | T1–T20 | [V] |
| `tests/grundlagen/test_import_herkunft.py` | neu | T21 (Format/Herkunft) | [V] |
| `tests/dozent/gui_selbsttest.py` | neu | T22 | [E] O6 / [V] |
| `docs/arbeitspakete/AP6_mapping_verwaltung.md` | neu | Protokoll | [E] Regel 2 |
| `docs/architektur/entscheidungsprotokoll.md`, `gesamtarchitektur.md`, `README.md` | geändert **nach Freigabe** | O1–O8/R1–R8 als neue Entscheide, `herkunft` im Format, `teams_sicherstellen` | [V] |
| `src/common/mapping.py`, `ergebnis.py`, `konfiguration.py`, `src/dozent/prozesse.py`, `src/simulator/`, `src/bridge/`, `original/` | **unverändert** | | [E] |

Es werden keine neuen Pakete installiert; pywebview, sqlite3, json und os sind vorhanden. **[E]**

## 11. Risiken und offene Punkte

### 11.1 Risiken

| Nr. | Risiko | Massnahme |
|---|---|---|
| R-1 | Aufwand GUI-Editor (Tabelle, Übersetzungen, zwei Bestätigungsstufen) unterschätzt | Vereinfachungen S1–S5; Tests haben Vorrang vor Komfort |
| R-2 | Minimales GUI-Grundgerüst erweitert AP6 | streng auf «Mappings» begrenzt (O1); Teams/Simulatoren/Monitor später |
| R-3 | Dateidialog aus einem API-Thread (pywebview 6.2.1) noch nicht ausprobiert | als erster Implementierungsschritt prüfen; Rückfall: Pfad-Eingabefeld, Python prüft Pfad und Grösse |
| R-4 | Ohne Prüfsumme und Historie ist bei älterer Vorlagenversion nicht unterscheidbar, ob ein Unterschied vom Team oder von der Vorlage stammt (O2, O4) | vorsichtige Schutzregel 6.2: jeder Unterschied gilt als möglicherweise eigene Änderung → Anzeige + zweite Bestätigung; Status-Text sagt das ausdrücklich; Exportempfehlung |
| R-5 | Häufigere Rückfragen durch die vorsichtige Regel (auch reine Vorlagenänderungen erscheinen als «geht verloren») | Unterschiede werden konkret aufgelistet; Status `neue_version_inhalt_gleich` ohne zweite Rückfrage |
| R-6 | Additive Änderungen an `src/common/` berühren AP3 und die spätere Bridge (AP7) | Signaturen unverändert; `herkunft` optional; 127 Grundlagen-Tests müssen unverändert grün bleiben |
| R-7 | Automatisches Anlegen der Teams kollidiert mit bestehenden Tests | eigene Funktion statt `initialisieren()` (6.3 D3) |
| R-8 | Zwei Instanzen der Dozenten-Anwendung gleichzeitig | Versionsprüfung verhindert stilles Überschreiben; keine Instanzsperre in AP6 (K6) |
| R-9 | Benutzer bestätigt Verwerfen versehentlich | zwei Stufen, Unterschiedsliste, Exportempfehlung |
| R-10 | Zeitabhängige parallele Tests und GUI-Selbsttest auf dem langsamen Rechner (Erfahrung AP5) | Prüfung über Ergebnisse und Konflikte statt Zeitgrenzen; im Selbsttest auf Zustände warten, keine festen Pausen |
| R-11 | Muss-Ziel 5 ist ohne Historie nur gegenüber der aktuellen Vorlage erfüllt | bewusst entschieden (O4); Historie = K1 |
| R-12 | Zeitfenster bei gleichzeitigem Löschen, Speichern oder Ändern von Vorlagen (F0, F2, F3) | entschieden und dokumentiert in Kapitel 0.3 (Restrisiken) |

### 11.2 Offene Punkte

| Nr. | Punkt | |
|---|---|---|
| H1 | Die Entscheide O2, O3 und O5 setzen **additive** Änderungen an `src/common/datenbank.py` und `src/common/import_export.py` voraus (Kapitel 10). Das Konzept geht davon aus, dass sie mit der Implementierungsfreigabe erlaubt sind. Das Schema bleibt dabei unverändert. | [O] mit der Implementierungsfreigabe bestätigen |
| H2 | Zeitbudget für AP6: 2,25 statt 1,75 Tage (Kapitel 12) | [O] |

## 12. Aufwandsschätzung

| Teil | Tage |
|---|---|
| `common.datenbank` additiv (Liste, Löschen, Teams sicherstellen) + Tests | 0,20 |
| `common.import_export` Feld `herkunft` + Tests (T21) | 0,15 |
| `dozent/mappings.py` Abläufe, Status, Vergleich, Bestätigungen, Import/Export, Grenzen + Tests | 0,50 |
| `dozent/api.py` + Tests (T18, T20) | 0,25 |
| minimales GUI-Grundgerüst (`app.py`, Fenster, Navigation, `aufrufen()`-Hülle) | 0,25 |
| Bereich «Mappings» (HTML/JS/CSS, Editor, Dialoge) | 0,55 |
| GUI-Selbsttest (T22) | 0,15 |
| manuelle GUI-Tests, Dokumentation | 0,20 |
| **Summe** | **≈ 2,25** |

Gegenüber der Erstfassung entfallen die Migration und die Sicherung (O2). Dafür kommen `herkunft` (O3),
`teams_sicherstellen` (O5), die vorsichtige Schutzregel mit Bestätigungsvorschau (R4/R5) und der
Selbsttest (O6) hinzu. Die Summe bleibt bei **≈ 2,25 Tagen**.

**Bewertung:** 1,75 Tage reichen für diesen Umfang nicht. Vorschlag: 2,25 Tage, die zusätzlichen 0,5 Tage aus
dem AP5-Anteil für das GUI-Grundgerüst (laut AP5-Konzept ca. 0,75 Tage im Folgeschritt vorgesehen; 0,25 bleiben
für Monitor und Simulatoren-Ansicht). Die Reserve für Qualitätssicherung (E14) wird dafür nicht verwendet. **[O]** H2

### Priorisierung

| Kategorie | Inhalt | |
|---|---|---|
| **Muss** | F1–F12; R1–R8; Status (8.3); Vergleich mit der aktuellen Vorlage; Import/Export mit `herkunft`, Grenzen, Vorschau und Abbruch; Tests T1–T23; manuelle Tests G-M1–G-M8 | [E] |
| **Vereinfachungen** | S1 kein Umbenennen · S2 keine Versionshistorie (O4) · S3 keine automatische Zusammenführung · S4 Übersetzung als einfache Paarliste · S5 keine Abfrage im Sekundentakt für Mappings | [E] S2 / [V] |
| **Kann (verschoben)** | K1 Versionshistorie und Vergleich mit älteren Versionen · K2 Vorlage umbenennen/duplizieren · K3 Sammelexport aller Teamkopien · K4 Reihenfolge per Ziehen · K5 Rückgängig · K6 Instanzsperre der Dozenten-Anwendung | [V] |

Tests werden nicht zugunsten von Kann-Funktionen gekürzt. **[E]**

## 13. Abnahmekriterien

AP6 gilt als abgeschlossen, wenn:

1. Vorlagen erstellt, bearbeitet und gelöscht werden können. Löschen einer verwendeten Vorlage wird abgelehnt (R3).
2. Eine Vorlage einem oder mehreren Teams zugewiesen werden kann und jede Teamkopie unabhängig ist (T4, T5).
3. Vorlagenänderungen keine Teamkopie verändern (T6) und der Status «neue Vorlagenversion» angezeigt wird (T7).
4. Eine bestehende Teamkopie nur nach ausdrücklicher Bestätigung ersetzt wird und Unterschiede nur nach angezeigter zweiter Bestätigung verloren gehen (T8, T9; R1, R4, R5).
5. Jede Änderung und Löschung über die API eine erwartete Version verlangt. Konflikte erscheinen als verständliche Meldung, nichts wird still überschrieben (T2, T10, T18; R2).
6. JSON-Export und -Import für Vorlagen und Teamkopien im Format 1 funktionieren, mit validiertem optionalem Feld `herkunft` (T11, T12, T21; O3).
7. Ungültige Dateien, falsche Formatversionen, ungültige Herkunft, ungültige Mappings, Duplikate und Dateien über 1 MB oder mit mehr als 500 Zuordnungen abgelehnt werden, alle Fehler verständlich angezeigt werden (mehrere strukturiert in `daten`) und der bisherige gültige Stand erhalten bleibt (T13–T16, T21; O7, O8, R6).
8. Die Teamtrennung bei parallelen Zugriffen nachgewiesen ist (T17, T18; R7).
9. Teams 1–10 idempotent vorhanden sind, ohne bestehende Daten zu verändern, und das Schema Version 1 bleibt (T19, T23; O2, O5).
10. Alle neuen automatisierten Tests in mindestens zwei Läufen bestehen, der GUI-Selbsttest T22 besteht, und Grundlagen 127/127, Simulator 38/38 und AP5 30/30 unverändert grün bleiben.
11. Die manuellen GUI-Tests G-M1–G-M8 bestanden und dokumentiert sind (G-M9 als Beobachtung).
12. `original/`, `src/simulator/`, `src/bridge/`, `src/dozent/prozesse.py`, `common/mapping.py`, `common/ergebnis.py` und `common/konfiguration.py` unverändert sind (SHA-256 bzw. git), `pip check` ok ist und keine neuen Pakete installiert wurden.
13. Die Daten nur mit `textContent`/`value` angezeigt werden (G-M7, T22) und ein unerwarteter Fehler das Fenster nicht blockiert (T20, T22).

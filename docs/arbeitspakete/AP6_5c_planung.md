# AP6 Etappe 5c – Planung: Teamkopien verwalten

| | |
|---|---|
| **Datum** | 22.11.2026 |
| **Status** | **Planung zur Prüfung** – keine Implementierung, keine Änderung an Code, Tests oder Daten |
| **Ausgangsstand** | `main` = `eab21b3` (synchron mit `origin/main`); Etappe 4, 5a, 5b-1 und 5b-2 abgenommen, aber noch nicht committet (8 nicht versionierte Dateien) |
| **Grundlagen** | `AP6_konzept_mapping_verwaltung.md` (O1–O8, R1–R8, F0–F3, Kapitel 4–8), Entscheidungsprotokoll E1–E19, Etappenplan AP6 Etappe 4 (5a–5e) |

**Kennzeichnung:** **[E]** bereits entschieden · **[V]** Vorschlag · **[O]** Entscheidung des Auftraggebers nötig.

---

## 1. Geprüfter Ausgangsstand

### 1.1 Repository und Umgebung (geprüft am 22.11.2026 auf dem neuen PC)

| Punkt | Befund |
|---|---|
| Git | `main` = `eab21b3`, 0 voraus / 0 zurück; nicht versioniert: `src/dozent/api.py`, `src/dozent/app.py`, `src/web/app.js`, `src/web/index.html`, `src/web/style.css`, `tests/dozent/gui_selbsttest.py`, `tests/dozent/test_api.py`, `tests/dozent/test_app.py` |
| Originaldateien | in Git versioniert und unverändert (Arbeitsbaum zeigt keine Änderung) |
| Python | `.venv` im Projektordner, **Python 3.14.10**; pywebview 6.2.1, pythonnet 3.2.1, paho-mqtt 2.2.0, xknx 3.20.0, pyinstaller 6.22.3 |
| Produktive Datenbank | **auf diesem PC nicht vorhanden** (`%LOCALAPPDATA%\Transferarbeit-GA` fehlt); die Testvorlage «Abnahme 5b-2» liegt auf dem bisherigen PC |
| Protokoll `AP6_mapping_verwaltung.md` | **existiert noch nicht** – laut Etappenplan erst in Etappe 6 vorgesehen; geprüft wurde stattdessen `AP6_konzept_mapping_verwaltung.md` |

Abweichungen gegenüber der Auftragsbeschreibung → Kapitel 9 (O-5c-12 bis O-5c-14).

### 1.2 Geprüfte Schnittstellen (tatsächlicher Code)

**`common.datenbank.Datenbank`** (Schema 1, unverändert seit Etappe 3):

| Funktion | Verhalten | Nutzung in 5c |
|---|---|---|
| `teams_liste()` | `[{nummer, name, aktiv}]` | indirekt über `teams_uebersicht` |
| `team_mapping_laden(team)` | `(konfig, version, herkunft)` | indirekt |
| `team_mapping_stand(team)` | `{version, geaendert}` oder `None` | indirekt (Änderungszeitpunkt) |
| `team_mapping_speichern(konfig, erwartete_version, vorlage=None)` | Transaktion, Versionsprüfung, Vorlagenbezug bleibt beim Bearbeiten | Teamkopie bearbeiten |
| `team_mapping_loeschen(team, erwartete_version)` | Version Pflicht, nur dieses Team | Teamkopie löschen |
| `team_mapping_ersetzen_ohne_vorlage(konfig, erwartete_version)` | F1: atomar ersetzen, Vorlagenbezug → NULL | Import (5c-5) |
| `vorlage_zuweisen(name, team, erwartete_version)` | unabhängige Kopie (E8) | indirekt über `mappings` |

**`dozent.mappings.MappingVerwaltung`** (Etappe 3 inkl. Korrekturen):

| Methode | Rückgabe / Verhalten | Nutzung in 5c |
|---|---|---|
| `teams_uebersicht()` | je Team `{team, teamname, mapping: null \| {name, version, geaendert, anzahl, herkunft}, status}` | Teamtabelle |
| `team_mapping_laden(team)` | `{team, name, version, geaendert, herkunft, status, zuordnungen}` | Teamkopie anzeigen |
| `pruefen(daten, team)` | `{gueltig, fehlerliste[, anzahl]}` | «Prüfen» im Team-Editor |
| `team_mapping_speichern(team, daten, erwartete_version)` | `{team, version, status}`; 500er-Grenze; Teamnummer in Daten muss passen | «Speichern» |
| `team_mapping_loeschen(team, erwartete_version)` | `{team}` | «Löschen» |
| `vergleich(team)` | `{team, version, status, unterschiede}`; `unterschiede` = `{nur_bisher, nur_neu, geaendert:[{bezeichnung, felder:[{feld, bisher, neu}]}], gleich, reihenfolge_geaendert, inhalt_gleich}` gegenüber der **aktuellen** Vorlage (O4); `null` ohne Vorlage | Vergleich |
| `zuweisen_vorschau(name, teams)` | `{vorlage, vorlagenversion, teams:[{team, aktion: neu\|ersetzen, erwartete_version, bestehend, unterschiede, bestaetigungen:[ersetzen, unterschiede_verwerfen]}]}` | Zuweisen: Vorschau |
| `vorlage_zuweisen(name, ziele)` | `{ergebnisse:[{team, ok, version, vorlagenversion} \| {team, ok:false, fehler, grund?, daten?, unerwartet?}]}`; jedes Team eigene Transaktion (R7); F3 über `erwartete_vorlagenversion` | Zuweisen: Ausführen |
| `vorlage_uebernehmen(team, ev, evv, ersetzen, unterschiede_verwerfen)` / `auf_vorlage_zuruecksetzen` | wie Zuweisen an genau ein Team (O4: aktuelle Version) | Übernehmen / Zurücksetzen |
| `export_daten_team(team)` / `export_team(team, pfad)` | Export mit `herkunft` | Export (5c-5) |
| `import_lesen(pfad, "team", ziel_team)` | Vorschau inkl. `anderes_team`, `bestehend`, `unterschiede`, `bestaetigungen` | Import (5c-5) |
| `import_uebernehmen("team", daten, ziel_team, ev, ersetzen, unterschiede_verwerfen, anderes_team_bestaetigt)` | erneute Prüfung, F1, nur Zielteam | Import (5c-5) |
| Status (`STATUS_TEXT`) | `kein_mapping`, `ohne_vorlage`, `entspricht_vorlage`, `eigene_aenderungen`, `neue_version_inhalt_gleich`, `neue_version` | Teamtabelle, Editor-Kopf |

**`dozent.api.DozentenApi`** (Etappe 4): alle oben genannten Methoden sind für JavaScript vorhanden
(`teams_uebersicht`, `team_mapping_laden`, `team_mapping_speichern`, `team_mapping_loeschen`, `vergleich`,
`zuweisen_vorschau`, `vorlage_zuweisen`, `vorlage_uebernehmen`, `auf_vorlage_zuruecksetzen`, `export_team`,
`import_lesen`, `import_uebernehmen`, `pruefen`) – E11 mit `daten.art`, Pfade nur über den nativen Dialog,
1-MB-Grenze für Vorschau-Daten, Dialogsperre.

**GUI (`src/web/`, Stand 5b-2):** Teamtabelle nur lesend (`zeigeTeams`); Editor (`editorAnzeigen`,
`zeileErstellen`, `paarErstellen`, `editorLesen`, `fehlerzeilenMarkieren`, `geaendertSetzen`,
`konfliktAnzeigen`, `verwerfenErlaubt`, `frage`) ist auf **Vorlagen** zugeschnitten (Beschreibung, Name nur bei
«Neu» bearbeitbar, Speichern/Löschen über `vorlage_*`). Einfacher HTML-Dialog (`#dialog`: Text, Zusatz, zwei
Schaltflächen).

**Tests:** `test_mappings.py` 62 (u. a. T4–T12, T17, K/F0, F3 für Teamkopien), `test_api.py` 37,
`test_app.py` 23, `test_datenbank_ap6.py` 37, `test_import_herkunft.py` 37, GUI-Selbsttest G1–G17.

### 1.3 Ergebnis der Analyse

| Frage | Antwort | |
|---|---|---|
| Sind die fachlichen Funktionen für 5c vorhanden? | **Ja, vollständig** in `mappings.py` und `api.py` (inkl. Schutzregeln R1–R7, F0–F3, E15/E16). | [E] |
| Sind neue Datenbankfunktionen nötig? | **Nein.** | [V] |
| Ist eine Schemaänderung nötig? | **Nein.** Teamkopien haben keine Beschreibung (Schema 1) – das ist für 5c kein Bedarf, sondern wird in der GUI so dargestellt. | [V] |
| Ist eine API-Änderung nötig? | **Nein.** | [V] |
| Was fehlt? | Ausschliesslich die **GUI** (Auswahl der Teams, Team-Editor, Vergleich, Zuweisen-Dialog, Übernehmen/Zurücksetzen, Import/Export-Dialoge) und deren **Tests**. | [V] |

---

## 2. Fachlicher Umfang 5c (Zuordnung zum Auftrag)

| Auftrag | Umsetzung mit vorhandenen Funktionen | Unteretappe |
|---|---|---|
| 4.1 Teamübersicht | Teamtabelle bleibt; Zeilen werden auswählbar; Status mit Symbol und Text (vorhanden), zusätzlich Änderungszeitpunkt im Team-Editor | 5c-1 |
| 4.2 Anzeigen und bearbeiten | `team_mapping_laden` → Team-Editor (gleiche Zuordnungstabelle wie Vorlage, ohne Beschreibung); `pruefen(daten, team)`; `team_mapping_speichern` mit geladener Version | 5c-1 (anzeigen), 5c-2 (bearbeiten, löschen) |
| 4.3 Vorlage zuweisen | `zuweisen_vorschau` → Dialog mit Teamauswahl, Vorschau pro Team und Bestätigungen → `vorlage_zuweisen` (eigene Transaktion pro Team, Ergebnisliste) | 5c-3 |
| 4.4 Vergleich | `vergleich(team)` → Darstellung der Unterschiede (+ / − / ≠, Felder bisher → neu, Reihenfolge) | 5c-1 (lesend) |
| 4.5 Übernehmen / Zurücksetzen | `vorlage_uebernehmen` / `auf_vorlage_zuruecksetzen` mit Version aus `vergleich` und zweistufiger Bestätigung | 5c-4 |
| 4.6 Import / Export | `export_team`, `import_lesen("team", team)`, `import_uebernehmen` | 5c-5 **oder** 5d (→ O-5c-1) |
| 4.7 Schutzmechanismen | vollständig im Backend; die GUI übergibt Versionen und holt Bestätigungen ein | alle |

---

## 3. GUI-Konzept [V]

### 3.1 Aufbau

```
┌ Kopf: Titel · Reiter «Mappings» · Aktualisieren ───────────────────────────────────────────────┐
│ Seitenleiste                         │ Hauptbereich                                            │
│ VORLAGEN                       [Neu] │ ┌─────────────────────────────────────────────────────┐ │
│  ▸ Licht EG   v2  4 Teams            │ │ TEAMKOPIE · Team 3                  ● geändert       │ │
│                                      │ │ Mapping «Licht EG» · Version v4 · geändert 22.11.    │ │
│ TEAMKOPIEN                           │ │ Herkunft: Vorlage «Licht EG» v1 · aktuell v2         │ │
│ [Team 1] Licht EG v2  ● entspricht   │ │ Status: ▲ neue Vorlagenversion v2 – Unterschiede …   │ │
│ [Team 3] Licht EG v4  ▲ neue Version │ ├─────────────────────────────────────────────────────┤ │
│ [Team 4] –            – kein Mapping │ │ Zuordnungstabelle (wie Vorlage, ohne Beschreibung)   │ │
│  …                                   │ │ [Zeile +] [Prüfen] [Speichern] [Verwerfen]           │ │
│                                      │ │ [Vergleichen] [Übernehmen …] [Zurücksetzen …] [Löschen]│ │
└──────────────────────────────────────┴─────────────────────────────────────────────────────────┘
```

| Nr. | Punkt | |
|---|---|---|
| U1 | **Klare Unterscheidung:** Editor-Kopf mit Kennzeichen «VORLAGE» bzw. «TEAMKOPIE · Team n» (Text **und** Farbband); Vorlagen- und Teamauswahl schliessen sich gegenseitig aus (eine Auswahl gleichzeitig). | [V] |
| U2 | **Teamtabelle auswählbar:** In der Spalte «Team» ein `<button>` («Team n», per Tab/Enter bedienbar) mit `aria-pressed`; Tabellenstruktur und CSS-Korrektur aus 5b-1 bleiben. | [V] |
| U3 | **Team ohne Mapping:** Hauptbereich zeigt «Team n hat noch keine Teamkopie» und die Aktion «Vorlage zuweisen …» (öffnet den Zuweisen-Dialog mit diesem Team vorausgewählt); Import siehe 5c-5. | [V] |
| U4 | **Team-Editor:** gleiche Zuordnungstabelle und Übersetzungs-Paarlisten wie bei Vorlagen (Wiederverwendung `zeileErstellen`, `editorLesen`); **keine Beschreibung** (Schema 1); Name nur lesbar (→ O-5c-3); Angaben: Mapping-Name, Version, geändert, Herkunft (Vorlage + Vorlagenversion bzw. «ohne Vorlage»), aktuelle Vorlagenversion, Status. | [V] |
| U5 | **Schaltflächen nach Status:** «Übernehmen …» bei `neue_version`/`neue_version_inhalt_gleich`; «Zurücksetzen …» bei `eigene_aenderungen` und `neue_version*`; «Vergleichen» nur mit Vorlagenbezug; «Löschen» immer bei vorhandener Teamkopie. | [V] |
| U6 | **Vergleich:** einklappbarer Abschnitt im Team-Editor: Zusammenfassung («3 gleich, 1 geändert, 1 nur in der Teamkopie, 1 nur in der Vorlage, Reihenfolge geändert») und Tabelle (Bezeichnung · Feld · Teamkopie → Vorlage); bei «Inhalt gleich» nur der Hinweis. Dieselbe Darstellung wird in den Bestätigungsdialogen verwendet. | [V] |
| U7 | **Zuweisen-Dialog** (aus dem Vorlagen-Editor «Zuweisen an Teams …» oder aus U3): Schritt 1 Teams 1–10 als Kontrollkästchen mit aktuellem Status; Schritt 2 `zuweisen_vorschau` → je Team «neu» / «ersetzt Kopie vX, Inhalt gleich» / «ersetzt Kopie vX – folgende Unterschiede gehen verloren» (Unterschiede aufklappbar) mit **Kontrollkästchen pro Team** für «Ersetzen bestätigen» und – nur falls nötig – «Unterschiede verwerfen»; ohne die nötigen Häkchen wird das Team **nicht** gesendet; Schritt 3 Ergebnisliste je Team (ok / Fehler mit Text, `unerwartet` gekennzeichnet). | [V] |
| U8 | **Übernehmen / Zurücksetzen:** Vorschau = `vergleich(team)`; Stufe 1 «Teamkopie ersetzen?» (R5), Stufe 2 nur bei Unterschieden mit Unterschiedsliste und Hinweis «können eigene Änderungen enthalten» (R4, 6.2); Aufruf mit `erwartete_version` und `erwartete_vorlagenversion` aus dem Vergleich (F3). | [V] |
| U9 | **Konflikte:** `versionskonflikt` (Team geändert) oder F3 («seit der Vorschau geändert») → Editorinhalt bleibt, Hinweis mit «Neu laden» bzw. «Neue Vorschau»; `vorlage_geloescht` → verständliche Meldung, Liste neu laden. | [V] |
| U10 | **Ungespeicherte Änderungen:** gleicher Merker und gleiche Rückfrage wie bei Vorlagen bei jedem Wechsel (Vorlage ↔ Team, Team ↔ Team, Aktualisieren, Neu, Zuweisen, Übernehmen, Zurücksetzen, Import). Schliessschutz bleibt (5b-2). | [E] 5b-2 / [V] Ausweitung |
| U11 | **Aktualisierung nach Änderungen:** nach jedem Speichern/Löschen/Zuweisen/Übernehmen/Import → `ladeListen()` (Teamtabelle **und** Vorlagenliste, da sich «n Teams» und die Löschsperre R3 ändern) und Neuladen der Auswahl. | [V] |
| U12 | **Sicherheit:** nur `createElement`/`textContent`/`value`/`replaceChildren`; alle Aufrufe über `aufrufen()` mit E11-Prüfung; Belegt-Sperre; keine Pfade aus JavaScript. | [E] |

### 3.2 Zustandsmodell in `app.js` [V]

Die heutige Auswahl `zustand.auswahl` (Vorlagenname) wird zu `{art: "vorlage" | "team", schluessel}`;
`zustand.editor` erhält `art` (`vorlage`/`team`), bei Teams `team`, `version`, `herkunft`, `status`.
Speichern, Prüfen, Löschen und Neu laden verzweigen nach `art` auf `vorlage_*` bzw. `team_mapping_*`.
Die bestehenden Vorlagenabläufe bleiben unverändert (Regression G1–G17).

---

## 4. Technische Planung

### 4.1 Dateiliste

| Datei | 5c-1 | 5c-2 | 5c-3 | 5c-4 | 5c-5 | 5c-6 | Inhalt |
|---|---|---|---|---|---|---|---|
| `src/web/app.js` | ✎ | ✎ | ✎ | ✎ | ✎ | – | Teamauswahl, Team-Editor, Vergleich, Zuweisen, Übernehmen/Zurücksetzen, Import/Export |
| `src/web/index.html` | ✎ | – | ✎ | – | ✎ | – | ggf. zweiter Dialog für strukturierte Inhalte (→ O-5c-6) |
| `src/web/style.css` | ✎ | ✎ | ✎ | ✎ | ✎ | – | Kennzeichnung Vorlage/Teamkopie, Vergleichstabelle, Dialoge |
| `tests/dozent/test_app.py` | ✎ | ✎ | ✎ | ✎ | ✎ | ✎ | statische Prüfungen (API-Namen, verbotene Muster, Bestätigungspflichten) |
| `tests/dozent/gui_selbsttest.py` | ✎ | ✎ | ✎ | ✎ | ✎ | ✎ | neue Fälle G18 ff. (Kapitel 6) |
| `docs/arbeitspakete/…` | – | – | – | – | – | ✎ | nur nach Freigabe (Protokoll) |

**Ausgeschlossen (unverändert):** `src/dozent/api.py`, `src/dozent/mappings.py`, `src/dozent/app.py`,
`src/dozent/prozesse.py`, `src/dozent/__init__.py`, `src/common/*` (insbesondere `datenbank.py`,
`import_export.py`, `mapping.py`, `ergebnis.py`, `konfiguration.py`), `src/simulator/*`, `src/bridge/*`,
`original/*`, alle bestehenden Testdateien ausser den zwei genannten, Architektur- und Konzeptdokumente.

**Keine neuen Pakete, keine Migration, Schema bleibt Version 1.** [E]

### 4.2 Wiederverwendung statt Neubau [V]

| Baustein | Wiederverwendung |
|---|---|
| Zuordnungstabelle, Paarlisten, Strukturprüfung doppelter MQTT-Werte, Fehlermarkierung | unverändert aus 5b-2 (`zeileErstellen`, `paarErstellen`, `editorLesen`, `fehlerzeilenMarkieren`) |
| Änderungsmerker, Rückfrage, Belegt-Sperre, E11-Prüfung | unverändert (`geaendertSetzen`, `verwerfenErlaubt`, `mitSperre`, `aufrufen`) |
| Statusanzeige | `STATUS_SYMBOL` + `status.text` aus Python |
| Vergleichslogik | ausschliesslich `vergleich()`/`zuweisen_vorschau()` aus Python – **keine** eigene Vergleichslogik in JavaScript |

### 4.3 Grösse von `app.js`

`app.js` hat heute 756 Zeilen; mit 5c ist ein Umfang von rund 1300–1500 Zeilen zu erwarten. Eine Aufteilung in
mehrere Skriptdateien wäre übersichtlicher, ist aber eine Strukturänderung (→ O-5c-11).

---

## 5. Unteretappen [V]

Die vorgeschlagene Unterteilung folgt Ihrem Vorschlag mit einer Änderung: **Der Vergleich (lesend) kommt
bereits in 5c-1**, weil er keine Daten verändert und in 5c-3/5c-4 für die Bestätigungsdialoge gebraucht wird.
So wird die Darstellung der Unterschiede einmal gebaut, früh geprüft und danach wiederverwendet.

### 5c-1 – Teamauswahl, Teamkopie anzeigen, Vergleich (nur lesend)

| | |
|---|---|
| **Umfang** | Teamzeilen auswählbar (U2); Team ohne Kopie (U3, noch ohne Aktion «Zuweisen»); Team-Editor **nur lesend** mit Angaben inkl. Herkunft, Version, geändert, Status (U4); Vergleichsabschnitt (U6); Kennzeichnung Vorlage/Teamkopie (U1); Zustandsmodell (3.2) |
| **Erlaubt** | `src/web/app.js`, `index.html`, `style.css`, `tests/dozent/test_app.py`, `tests/dozent/gui_selbsttest.py` |
| **Automatisiert** | G18 Team ohne Kopie; G19 Team mit Kopie (alle Felder, Übersetzung, aktiv, Herkunft, Status, Datum); G20 Vergleich ohne Unterschiede; G21 Vergleich mit eigenen Änderungen / geänderter Vorlage (+ / − / ≠, Reihenfolge); G22 HTML-artige Werte in Teamkopie und Teamname; G1–G17 unverändert; `test_app` S12 (neue API-Namen), S11/S15 |
| **Manuell** | Team mit Maus und Tastatur wählen; Wechsel Vorlage ↔ Team; Lesbarkeit von Status und Vergleich bei 125 % |
| **Abnahme** | korrekte Anzeige aller sechs Status; Vergleich identisch mit `vergleich()`; keine Schreibaufrufe; Regression grün (2 Läufe) |

### 5c-2 – Teamkopie bearbeiten, speichern, löschen

| | |
|---|---|
| **Umfang** | Team-Editor bearbeitbar (Zeilen, Paarlisten, aktiv); «Prüfen» mit `pruefen(daten, team)`; «Speichern» mit geladener Version; «Verwerfen»; «Löschen» mit Dialog und Version; Versionskonflikt mit «Neu laden»; Rückfrage bei ungespeicherten Änderungen auch beim Wechsel zwischen Teams und zwischen Vorlage/Team; Aktualisierung von Teamtabelle **und** Vorlagenliste (U11) |
| **Erlaubt** | wie 5c-1 |
| **Automatisiert** | G23 Bearbeiten und Speichern (Version +1, Status `eigene_aenderungen`, Vorlagenbezug bleibt); G24 ungültig ersetzt nichts (Datenbank zeilengleich); G25 E16 in der Teamkopie; G26 Löschen abbrechen/bestätigen, danach Vorlage wieder löschbar (R3); G27 Versionskonflikt Speichern/Löschen (Fremdänderung über zweite Verwaltung); G28 **Team-Isolation**: Schnappschuss der übrigen neun Teams vor/nach jeder Aktion zeilengleich; G29 ungespeicherte Änderungen bei Team ↔ Team und Team ↔ Vorlage; G30 Doppelklick |
| **Manuell** | Bearbeiten, Prüfen, Speichern, Verwerfen, Löschen; Konflikt optional (wie 5b-2); Tastatur |
| **Abnahme** | nur das gewählte Team ändert sich; Versionen werden immer übergeben; Fehler lassen Editor und Datenbank unverändert |

### 5c-3 – Vorlage zuweisen (ein oder mehrere Teams)

| | |
|---|---|
| **Umfang** | Aktion «Zuweisen an Teams …» im Vorlagen-Editor und «Vorlage zuweisen …» bei Team ohne Kopie; Dialog in drei Schritten (U7); Bestätigungen pro Team; F3-Konflikt («seit der Vorschau geändert» → neue Vorschau); Ergebnisliste; Aktualisierung (U11) |
| **Erlaubt** | wie 5c-1 |
| **Automatisiert** | G31 neue Kopie für Team ohne Mapping; G32 Ersetzen ohne Bestätigung → Team wird nicht gesendet; G33 Ersetzen mit Bestätigung, Inhalt gleich → nur Stufe 1; G34 Ersetzen mit Unterschieden → Stufe 2 nötig; G35 Abbruch in jedem Schritt → keine Änderung; G36 mehrere Teams, ein Team mit Versionskonflikt → übrige Teams erfolgreich (R7), Fehler verständlich; G37 F3 (Vorlage nach Vorschau geändert) → abgelehnt, neue Vorschau; G38 Vorlage während Zuweisen gelöscht (F0) → «Vorlage wurde inzwischen gelöscht – nichts gespeichert» |
| **Manuell** | Zuweisen an 1 und an 3 Teams mit Maus und Tastatur; Abbrechen; Ergebnisliste lesen |
| **Abnahme** | keine stille Ersetzung (R1, R5); Unterschiede werden vor dem Verwerfen angezeigt (R4); Teams unabhängig (R7) |

### 5c-4 – Übernehmen und Zurücksetzen

| | |
|---|---|
| **Umfang** | Schaltflächen nach Status (U5); Vorschau über `vergleich`; zweistufige Bestätigung (U8); Aufrufe `vorlage_uebernehmen` / `auf_vorlage_zuruecksetzen` mit Version und Vorlagenversion; Konflikte (U9) |
| **Erlaubt** | wie 5c-1 |
| **Automatisiert** | G39 neue Vorlagenversion übernehmen (Inhalt gleich → nur Stufe 1); G40 übernehmen mit eigenen Änderungen → Stufe 2 mit Liste; Abbrechen ändert nichts; G41 zurücksetzen bei `eigene_aenderungen`; G42 Teamkopie seit Laden geändert → Versionskonflikt; G43 Vorlage seit Vergleich geändert → F3; G44 Team-Isolation (wie G28) |
| **Manuell** | Übernehmen und Zurücksetzen mit beiden Stufen; Abbrechen; Lesbarkeit der Unterschiedsliste |
| **Abnahme** | eigene Änderungen gehen nie ohne angezeigte zweite Bestätigung verloren; Status danach `entspricht_vorlage` |

### 5c-5 – Import und Export für Teamkopien (→ O-5c-1)

| | |
|---|---|
| **Umfang** | «Exportieren» (Speichern-Dialog mit Dateinamensvorschlag `teamNN_name_vX.json`); «Importieren» (Öffnen-Dialog → Vorschau mit Herkunft, Anzahl, Teamnummer der Datei, bestehender Kopie, Unterschieden → Bestätigungen «anderes Team», «ersetzen», «Unterschiede verwerfen» → `import_uebernehmen`); Abbruch folgenlos; Fehlermeldungen (Datei, Format, Herkunft, 1 MB, 500 Zuordnungen) |
| **Erlaubt** | wie 5c-1 |
| **Automatisiert** | G45 Export (Dialog im Selbsttest ersetzt) mit `herkunft`; G46 Import gültig in Team ohne Kopie; G47 Import in **anderes Team** nur mit Bestätigung; G48 Import ersetzt bestehende Kopie nur mit Bestätigungen, danach `ohne_vorlage`; G49 ungültige Datei / Formatversion / Herkunft → nichts geändert; G50 Datei > 1 MB und 501 Zuordnungen → abgelehnt; G51 Abbruch des Dialogs; G52 Team-Isolation |
| **Manuell** | echter Öffnen- und Speichern-Dialog (G-M6 des Konzepts), auch Abbrechen und Überschreib-Rückfrage von Windows |
| **Abnahme** | R6/E15: fehlerhafte Importe verändern nichts; Import nur ins gewählte Team; Bestätigungen wie im Konzept 7.2 |

**Hinweis zum Selbsttest:** Der native Dialog lässt sich im Selbsttest wie in Etappe 4 durch einen Ersatz austauschen,
indem die Dialogmethode der API-Instanz im Prozess vorübergehend ersetzt wird (wie G12/G13); `api.py` bleibt unverändert.

### 5c-6 – Integration und Abschluss

| | |
|---|---|
| **Umfang** | Gesamtablauf über alle Unteretappen; Regression; manuelle Abnahme mit Maus und Tastatur; Fotoprüfung bei 125 %; Vorbereitung des Protokolls (erst nach Freigabe) |
| **Erlaubt** | `tests/dozent/test_app.py`, `tests/dozent/gui_selbsttest.py` (nur Ergänzungen); Dokumentation nach Freigabe |
| **Automatisiert** | Grundlagen, Simulator, Dozenten, GUI-Selbsttest – je **zwei** Läufe; `pip check`; Kontrolle Schema 1, Originale, unveränderte Python-Module |
| **Manuell** | Abnahmeliste Kapitel 6.3 |
| **Abnahme** | Kapitel 7 |

---

## 6. Testkonzept

### 6.1 Abdeckung der geforderten Fälle

| Geforderter Fall | Backend (vorhanden) | GUI (neu) |
|---|---|---|
| Team ohne Mapping-Kopie | `test_mappings` T19, `test_api` | G18 |
| Team mit Mapping-Kopie | T4 | G19 |
| Bearbeiten und speichern | T5, T10 | G23 |
| Teamkopie löschen | `test_datenbank_ap6`, T10 | G26 |
| Vorlage zuweisen | T4 | G31 |
| Teamkopie ersetzen | T8, T9 | G33, G34 |
| Ersetzung abbrechen | – | G35 |
| Vergleich ohne Unterschiede | T7 | G20 |
| Vergleich mit eigenen Änderungen | T7, T9 | G21 |
| Vorlage nach Erstellung geändert | T6, T7 | G21, G39 |
| Übernehmen | T8 | G39, G40 |
| Zurücksetzen | T8, T9 | G41 |
| Versionskonflikte | T10, F3, K | G27, G37, G42, G43 |
| Import gültig / ungültig | T12, T13, T14 | G46, G49 |
| Falsches Team beim Import | T12 | G47 |
| 1 MB / 500 Zuordnungen | T21, Grenzen | G50 |
| Team-Isolation / übrige neun Teams | T17, `test_api` E | G28, G44, G52 |
| Rollback bei Fehlern | T16 | G24 (Editor bleibt, Datenbank zeilengleich) |
| Gleichzeitige Änderungen | T17, T18, K | G27, G36, G42 |
| XSS-/HTML-artige Eingaben | G14 | G22 |
| Maus und Tastatur | – | manuell (6.3) |

### 6.2 Automatisierte Regression (jede Unteretappe, je zwei Läufe)
Grundlagen (201), Simulator (38), `tests/dozent` (152 + neue statische Tests), GUI-Selbsttest (G1–G17 + neue Fälle),
`pip check`, SHA-256 der Originale, unveränderte Python-Module, Schema 1, keine Reste, keine übrigen Prozesse.

### 6.3 Manuelle Abnahme (5c-6)
1. Team ohne Kopie und mit Kopie auswählen (Maus, Tastatur). 2. Teamkopie bearbeiten, prüfen, speichern, verwerfen.
3. Vorlage an ein und an mehrere Teams zuweisen; Ersetzen abbrechen und bestätigen. 4. Vergleich lesen.
5. Übernehmen und Zurücksetzen mit beiden Stufen. 6. Teamkopie löschen; Vorlage danach löschbar.
7. Export und Import (echte Dialoge, falsches Team, ungültige Datei). 8. Ungespeicherte Änderungen bei allen Wechseln.
9. Lange und HTML-artige Werte. 10. Layout bei 125 %, maximiert. 11. Schliessen.

---

## 7. Abnahmekriterien für 5c (gesamt)

1. Die zehn Teams sind auswählbar; Teams ohne und mit Kopie werden verständlich angezeigt, inkl. Herkunft, Vorlagenversion, Version, Änderungszeitpunkt und Status.
2. Teamkopien lassen sich bearbeiten, prüfen, speichern und löschen – nur mit der geladenen Version und nur im gewählten Team (R2, R7).
3. Zuweisen, Übernehmen, Zurücksetzen und Import ersetzen eine bestehende Kopie nie ohne ausdrückliche Bestätigung; Unterschiede werden vor dem Verwerfen angezeigt (R1, R4, R5).
4. Fehler bei einem Team verhindern Zuweisungen an andere Teams nicht; die übrigen neun Teams bleiben zeilengleich (R7).
5. Versionskonflikte und F3/F0-Fälle werden verständlich gemeldet; der Editorinhalt bleibt erhalten.
6. Ungültige Konfigurationen und fehlerhafte Importe verändern keine gültige Teamkopie (R6, E15); E16 gilt in Teamkopien.
7. Vorlagenverwaltung aus 5b unverändert funktionsfähig (G1–G17).
8. Nur sichere DOM-Methoden; keine verbotenen Muster; keine Pfade aus JavaScript.
9. `api.py`, `mappings.py`, `src/common/*`, `app.py`, `prozesse.py`, Originale unverändert; Schema 1; keine neuen Pakete.
10. Alle automatisierten Tests in zwei Läufen grün; manuelle Abnahme bestanden.

---

## 8. Risiken und mögliche Konflikte

| Nr. | Risiko / Konflikt | Massnahme |
|---|---|---|
| K1 | **Überschneidung mit 5d:** Ihr Auftrag nennt Import/Export für Teamkopien in 5c; der Etappenplan aus Etappe 4 sah Import/Export (Vorlagen **und** Teamkopien) gesamthaft in 5d vor. | O-5c-1 |
| K2 | `app.js` wächst stark; Wartbarkeit und Fehleranfälligkeit steigen. | kleine Unteretappen; Wiederverwendung; O-5c-11 |
| K3 | Zuweisen-Dialog mit mehreren Teams und Bestätigungen pro Team ist der komplexeste GUI-Teil. | eigene Unteretappe 5c-3; G31–G38 |
| K4 | Zustandsmodell (Vorlage ↔ Team) kann die bestehende Vorlagenverwaltung beeinträchtigen. | G1–G17 bleiben in jedem Lauf Pflicht |
| K5 | Selbsttest wird länger (heute ca. 11 s) und auf dem langsamen Rechner zeitempfindlicher. | auf DOM-Zustände warten, keine festen Pausen |
| K6 | Teamkopien haben im Schema keine Beschreibung; eine Beschreibung pro Teamkopie wäre eine Schemaänderung. | keine Beschreibung in 5c (O-5c-4) |
| K7 | Native Schliessrückfrage hat «OK» als Vorauswahl (aus 5b-2, ohne Beanstandung abgenommen). | unverändert; nur zur Kenntnis |
| K8 | Umgebung: `.venv` liegt im OneDrive-Projektordner (CLAUDE.md §3 verlangt Ausschluss von der Synchronisierung); Python 3.14.10 statt der in AP0.1 festgelegten 3.14.4; produktive Datenbank auf diesem PC nicht vorhanden. | O-5c-12 bis O-5c-14 |

---

## 9. Offene Entscheidungen

| Nr. | Frage | Varianten | Empfehlung | Konsequenzen |
|---|---|---|---|---|
| **O-5c-1** | Wo kommt Import/Export der Teamkopien hin? | a) 5c-5 (nur Teamkopien), Vorlagen-Import/Export in 5d · b) alles in 5d wie im Etappenplan | **b** – ein gemeinsamer Ablauf für Dialoge, Vorschau und Bestätigungen; 5c bleibt kleiner | a: zwei ähnliche Abläufe zu verschiedenen Zeitpunkten; b: 5c-5 entfällt, 5d umfasst Vorlagen und Teamkopien |
| **O-5c-2** | Soll eine **leere** Teamkopie ohne Vorlage angelegt werden können? (API unterstützt es mit Version 0) | a) Nein, nur über Zuweisen oder Import · b) Ja, Aktion «Leere Teamkopie anlegen» | **a** – im Konzept nicht vorgesehen; fachlich durch Zuweisen/Import abgedeckt | a: weniger Fälle; b: zusätzlicher Ablauf und Tests |
| **O-5c-3** | Ist der **Name** einer Teamkopie bearbeitbar? | a) nur lesbar · b) bearbeitbar | **a** – der Name stammt aus der Vorlage bzw. dem Import; eine Umbenennung hat keine fachliche Wirkung, würde aber die Herkunft optisch verwischen | b: zusätzliche Prüfung in der GUI, Name ≠ Vorlagenname möglich |
| **O-5c-4** | Beschreibung für Teamkopien? | a) keine (Schema 1) · b) Schemaänderung | **a** | b widerspricht O2 (keine Schemaänderung) |
| **O-5c-5** | Zuweisen an **mehrere** Teams in einem Dialog? | a) Mehrfachauswahl mit Bestätigung pro Team · b) nur ein Team pro Vorgang | **a** – Konzept 8.2 sieht Mehrfachauswahl vor; die API liefert Ergebnisse pro Team | b: einfacher, aber für 10 Teams mühsam |
| **O-5c-6** | Dialoge mit strukturiertem Inhalt (Teamauswahl, Unterschiede) | a) zweites `<dialog>` für Vorschau/Ergebnisse, einfacher Bestätigungsdialog bleibt · b) bestehenden Dialog erweitern | **a** – der bewährte einfache Dialog bleibt unverändert (Regression) | a: `index.html` erhält ein weiteres Element |
| **O-5c-7** | Darstellung des Vergleichs | a) einklappbarer Abschnitt im Team-Editor, gleiche Darstellung in den Dialogen · b) nur im Dialog | **a** | a: Vergleich jederzeit ohne Aktion sichtbar |
| **O-5c-8** | Auswahl in der Teamtabelle | a) Schaltfläche in der Teamzelle · b) ganze Zeile anklickbar | **a** – tastaturbedienbar, Tabellenstruktur und Linienkorrektur bleiben | b: eigener Fokus- und Tastaturmechanismus nötig |
| **O-5c-9** | Vergleich in 5c-1 statt 5c-3 (Abweichung von Ihrem Vorschlag) | a) 5c-1 · b) 5c-3 | **a** – rein lesend, wird später zweimal wiederverwendet | – |
| **O-5c-10** | Zwei Prüfhalte (nach 5c-2 und nach 5c-4) oder nach jeder Unteretappe? | a) nach jeder Unteretappe · b) zwei Prüfhalte | **a** – entspricht dem bisherigen Vorgehen (CLAUDE.md §2) | b: weniger Unterbrechungen, grössere Schritte |
| **O-5c-11** | `app.js` aufteilen? | a) eine Datei, gegliedert · b) mehrere Skripte (z. B. `editor.js`, `teams.js`) | **a** für 5c; Aufteilung nach AP6 prüfen | b: neue Dateien, Anpassung `index.html` und statischer Tests |
| **O-5c-12** | `.venv` liegt im OneDrive-Projektordner | a) von der OneDrive-Synchronisierung ausschliessen · b) nach `%USERPROFILE%\.venvs\transferarbeit-ga` verschieben (wie auf dem bisherigen PC) · c) belassen | **b** oder **a** (CLAUDE.md §3) | c widerspricht CLAUDE.md §3; Git ist durch `.gitignore` bereits geschützt |
| **O-5c-13** | Python 3.14.10 statt 3.14.4 (AP0.1) | a) akzeptieren und dokumentieren · b) 3.14.4 installieren | **a**, sofern alle Regressionstests auf diesem PC grün sind (laut Ihrer Angabe der Fall) | a: Abweichung im Protokoll festhalten |
| **O-5c-14** | Produktive Datenbank fehlt auf diesem PC | a) beim ersten Start entsteht eine neue (10 Teams, keine Vorlagen) · b) Datenbank vom bisherigen PC übernehmen | Entscheid Auftraggeber; für 5c nicht nötig (Tests mit Temp-Datenbanken) | b: Kopie nur bei geschlossener Anwendung, nicht über OneDrive (E5) |

---

## 10. Zusammenfassung

- **Backend vollständig:** Alle fachlichen Funktionen für Teamkopien inkl. Schutzregeln sind in `mappings.py` und `api.py` vorhanden und getestet; **keine** neuen Datenbankfunktionen, **keine** Schemaänderung, **keine** API-Änderung.
- **5c ist reine GUI-Arbeit** in `src/web/` plus Tests in `test_app.py` und `gui_selbsttest.py`.
- **Unterteilung:** 5c-1 Anzeige und Vergleich · 5c-2 Bearbeiten/Speichern/Löschen · 5c-3 Zuweisen · 5c-4 Übernehmen/Zurücksetzen · 5c-5 Import/Export (oder in 5d) · 5c-6 Integration.
- **Offene Entscheidungen:** O-5c-1 bis O-5c-14 (Kapitel 9), insbesondere Import/Export-Zuordnung (O-5c-1) und die Umgebungspunkte auf dem neuen PC (O-5c-12 bis O-5c-14).

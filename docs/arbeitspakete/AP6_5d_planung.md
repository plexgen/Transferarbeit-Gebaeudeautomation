# AP6 Etappe 5d – Planung: Import und Export in der Dozenten-GUI

| | |
|---|---|
| **Arbeitspaket** | AP6 Mapping-Verwaltung, Etappe 5d |
| **Status** | Planung finalisiert – Entscheide O-5d-1 bis O-5d-14 freigegeben (Kapitel 6); Umsetzung erst nach Freigabe von 5d-1 |
| **Datum** | 22.11.2026 (Erstfassung und Finalisierung) |
| **Ausgangsstand** | `main` = `2cc56e1` (AP6 Etappe 5c-3), 1 Commit vor `origin/main` (`9f27b7f`), Arbeitsbaum sauber |
| **Grundlagen** | `AP6_konzept_mapping_verwaltung.md` (O3, O8, F1, J1–J7, Kapitel 7, G-M6), `AP6_5c_planung.md` (O-5c-1: Import/Export gesamthaft in 5d), Umsetzung 5a–5c-3 |

Kennzeichnung: **[E]** bereits entschieden/umgesetzt · **[V]** Vorschlag dieser Planung · **[F]** mit der
Finalisierung dieser Planung festgelegt (Kapitel 6).

### Verbindliche Festlegungen der Finalisierung [F]

| Nr. | Festlegung |
|---|---|
| L1 | Vier Unteretappen 5d-1 bis 5d-4 (Kapitel 5); die empfohlenen Varianten aus Kapitel 6 gelten. |
| L2 | Vorlagen-Import (O-5d-3): **exakt gleicher Name** → Ersetzen nur nach ausdrücklicher Bestätigung; Name unterscheidet sich **nur in Gross/Klein** von einer bestehenden Vorlage → Import **gesperrt**; **kein** automatisches Überschreiben und **kein** Umbenennen beim Import. |
| L3 | Export bei ungespeicherten Änderungen ist **gesperrt** (O-5d-6). |
| L4 | Restrisiko «Vorschau-Daten in JavaScript veränderbar» wird dokumentiert (Kapitel 4); **keine API-Änderung** in 5d; ein **statischer Test** stellt sicher, dass die GUI `vorschau.daten` unverändert an `import_uebernehmen` weitergibt (O-5d-13). |
| L5 | Ersetzen einer Vorlage: die **betroffenen Teams** (`bestehend.teams`) werden vor der Bestätigung sichtbar aufgelistet; ihre Teamkopien bleiben unverändert (E8). |
| L6 | Import einer Teamkopie: deutlicher Hinweis, dass die Kopie danach **keinen Vorlagenbezug** hat (Status «ohne Vorlage»; F1, J5) – in der Vorschau, in der Abschlussrückfrage und im Ergebnis. |
| L7 | Bisherige Schutzmechanismen und API-Verträge bleiben unverändert (`api.py`, `mappings.py`, `src/common/*`, Schema 1). |

---

## 1. Ist-Analyse

### 1.1 Ergebnis in Kürze

Import und Export sind **im Backend und in der API vollständig vorhanden und getestet** (Etappen 3 und 4).
In der Weboberfläche gibt es dafür noch **keine** Bedienung. Etappe 5d ist deshalb eine **reine
GUI-Etappe**: `api.py`, `mappings.py`, `src/common/*` und das Schema bleiben unverändert (L7).

Hinweis zum Auftrag: Eine Datei `src/dozent/import_export.py` gibt es nicht. Das Austauschformat liegt in
`src/common/import_export.py`, die Abläufe in `src/dozent/mappings.py`, die Dialoge in `src/dozent/api.py`.

### 1.2 Vorhandene Bausteine (geprüft am Code)

| Schicht | Baustein | Leistung | |
|---|---|---|---|
| Format | `common/import_export.py` | Format `transferarbeit-ga-mapping`, **Formatversion 1**; Kopffelder `format, format_version, art, team, name, exportiert, herkunft, zuordnungen`; unbekannte Kopf- und Zuordnungsfelder → Fehler; `herkunft` optional und vollständig geprüft (J1–J3) | [E] |
| Grenzen | `lade_importdatei(pfad)` | `os.stat` > 1 048 576 Bytes → abgelehnt; danach höchstens 1 MB + 1 Byte lesen und tatsächliche Menge prüfen (Datei wächst nach `stat`); UTF-8; JSON mit Zeile/Spalte im Fehler | [E] O8 |
| Grenzen | `pruefe_anzahl_zuordnungen` | > 500 Zuordnungen → abgelehnt (beim Lesen **und** beim Übernehmen) | [E] O8 |
| Export | `MappingVerwaltung.export_daten_vorlage(name)` / `export_daten_team(team)` | prüfen, `herkunft` setzen (J4), Dateinamensvorschlag `vorlage_<name>_v<n>.json` bzw. `team<nn>_<name>_v<n>.json` (J7) | [E] |
| Import | `MappingVerwaltung.import_lesen(pfad, art, ziel_team)` | liest und prüft vollständig, **speichert nichts**; liefert eine Vorschau (Kapitel 2.2) | [E] |
| Import | `MappingVerwaltung.import_uebernehmen(…)` | prüft die Vorschau-Daten **erneut vollständig**; Vorlage neu/ersetzen bzw. Teamkopie ersetzen in **einer** Transaktion mit erwarteter Version; Bestätigungen erzwungen (`BestaetigungErforderlich`) | [E] R1, R2, R5, R6, R7 |
| Schreiben | `konfiguration.speichere_json_atomar` | temporäre Datei, `fsync`, `os.replace`; bestehende Zieldatei bleibt bei Fehlern | [E] E15 |
| API | `export_vorlage`, `export_team`, `import_lesen`, `import_uebernehmen` | nativer Dialog **in Python**; Pfade nie aus JavaScript; Meldungen nur mit Dateinamen; Dialogsperre (nur ein Dialog); Abbruch → `daten: null`; E11 `{ok, daten, fehler}` | [E] |
| Tests | `test_import_herkunft` (37), `test_mappings`, `test_api` (`TestF_ImportExport`) | Format, Herkunft, Grenzen (1 MB, 500), Abbruch, Fehler ohne Pfad, Bestätigungen, anderes Team, fehlerhafte Importe ändern nichts | [E] |
| GUI | `src/web/*` | **kein** Import/Export; wiederverwendbar: `vergleichTabelle`, Bestätigungs-Häkchen und Abschlussrückfrage aus 5c-3, `mitSperre`, `frage`, `aufrufen` | – |

### 1.3 Befunde, die die Planung beeinflussen

| Nr. | Befund |
|---|---|
| B1 | **Kein Umbenennen beim Vorlagen-Import.** Das Konzept 7.2 nennt «neue Vorlage (Name frei)»; `import_uebernehmen` übernimmt den Namen jedoch aus der Datei. Bei gleichem Namen ist nur *ersetzen* oder *abbrechen* möglich; ein Name, der sich nur in Gross/Klein unterscheidet, wird abgelehnt (D6, `namenskonflikt` in der Vorschau). → **festgelegt in L2 / O-5d-3**: kein Umbenennen; bewusste Abweichung vom Konzept 7.2, im Etappenprotokoll festzuhalten |
| B2 | **Teamkopie verliert beim Import den Vorlagenbezug** (F1, J5): gespeichert mit `team_mapping_ersetzen_ohne_vorlage`, Status danach `ohne_vorlage`, auch wenn die Datei eine `herkunft` mit Vorlage enthält. Das ist entschieden, muss der Lehrperson aber vor dem Import klar angezeigt werden. |
| B3 | **Vorlagen-Ersatz verlangt nur «ersetzen»**, nicht «Unterschiede verwerfen». Die Unterschiede liefert die Vorschau trotzdem (bisherige Vorlage ↔ Import) und sollen angezeigt werden. Die Beschreibung der Vorlage bleibt beim Ersatz erhalten; eine neue Vorlage aus einem Import hat keine Beschreibung (das Format enthält keine). |
| B4 | **Teamkopien einer ersetzten Vorlage bleiben unverändert** (E8) und zeigen danach «neue Vorlagenversion» – wie beim Speichern im Vorlagen-Editor. |
| B5 | **Vergleichsbeschriftung**: `vergleichTabelle`/`vergleichZusammenfassung` beschriften fest mit «Teamkopie»/«Vorlage». Für den Import braucht es «Bisher»/«Import» → kleine Parametrisierung in `app.js` (G20/G21/G31 ff. sichern die bisherige Darstellung). |
| B6 | `import_uebernehmen` hat für `erwartete_version` keinen gültigen Standard (`None` → Fehler `eingabe`); die GUI muss sie immer aus der Vorschau übergeben (`bestehend.version`, sonst `0`). |
| B7 | Ein Fehler **innerhalb** des nativen Dialogs erscheint (pywebview-Einschränkung, Etappe 4.0) wie ein Abbruch (`daten: null`). |
| B8 | Die Vorschau gibt den vollständigen Dateiinhalt als `daten` an JavaScript; `import_uebernehmen` erhält ihn zurück (höchstens 1 MB als JSON, erneute vollständige Prüfung). Die Datei wird nur **einmal** gelesen. |
| B9 | Für den GUI-Selbsttest gibt es den Testanschluss `DozentenApi(…, dateidialog=…)` bzw. das private Attribut `_dateidialog`; der Selbsttest kann den nativen Dialog im Prozess ersetzen, ohne `api.py` zu ändern. |
| B10 | Laut `AP6_5c_planung.md` sind **5c-4** (Übernehmen/Zurücksetzen, G39–G44) und **5c-6** (Integration) noch offen. 5d hängt fachlich nicht davon ab. → O-5d-1 |

---

## 2. Bestehende API- und Datenverträge

### 2.1 Export

| Aufruf (JavaScript) | Erfolg `daten` | Fehler `daten.art` |
|---|---|---|
| `export_vorlage(name)` | `{dateiname, version}` bzw. `null` bei Abbruch | `datenbank` (Vorlage fehlt – **vor** dem Dialog), `dialog`, `dialog_offen`, `datei` (Schreibfehler; Meldung nur mit Dateinamen), `eingabe` |
| `export_team(team)` | `{dateiname, version}` bzw. `null` | `datenbank` («Team n hat noch kein Mapping.» – vor dem Dialog), `dialog`, `dialog_offen`, `datei`, `eingabe` |

Exportiert wird immer der **gespeicherte** Stand; die Version im Dateinamen passt zum Inhalt (Daten vor
dem Dialog erzeugt).

### 2.2 Import

`import_lesen(art, ziel_team)` – Form wird **vor** dem Dialog geprüft (`art` = `vorlage`/`team`, Teamnummer 1–10,
Vorlage ohne Zielteam). Abbruch → `daten: null`. Vorschau (`daten`):

| Feld | Inhalt |
|---|---|
| `art`, `name`, `anzahl`, `dateiname` | Art, Name aus der Datei, Anzahl Zuordnungen, nur Dateiname |
| `team_datei`, `ziel_team` | Teamnummer in der Datei, gewähltes Zielteam (Vorlage: `null`) |
| `herkunft` | Information aus der Datei (`{version, vorlage, vorlage_version}`) oder `null`; wird nicht übernommen (J5) |
| `bestehend` | Vorlage: `{version, teams}`; Team: `{version, herkunft, status}`; sonst `null` |
| `unterschiede` | wie `vergleich()` (bisher = bestehend, neu = Import) oder `null` |
| `bestaetigungen` | Vorlage: `[]` oder `["ersetzen"]`; Team: Teilmenge von `["anderes_team", "ersetzen", "unterschiede_verwerfen"]` |
| `namenskonflikt` | nur Vorlage: Name einer bestehenden Vorlage mit anderer Gross/Klein-Schreibung, sonst `null` |
| `anderes_team` | nur Team: `true`, wenn `team_datei` ≠ `ziel_team` |
| `daten` | unveränderter Dateiinhalt für `import_uebernehmen` |

Fehler `daten.art`: `datei` (zu gross, nicht lesbar, kein UTF-8, kein JSON), `validierung` (mit `fehlerliste`:
Format, Formatversion, unbekannte Felder, Herkunft, > 500 Zuordnungen, Mapping-Inhalt, falsche Art),
`eingabe`, `dialog`, `dialog_offen`, `unerwartet`.

`import_uebernehmen(art, daten, ziel_team, erwartete_version, ersetzen, unterschiede_verwerfen, anderes_team_bestaetigt)`:
Erfolg Vorlage `{art, name, version}`, Team `{art, name, team, version, status}`; Fehler `validierung`,
`bestaetigung` (`grund`), `versionskonflikt`, `datenbank` (z. B. Namenskonflikt D6, Vorlage existiert nicht mehr),
`eingabe`, `unerwartet`.

---

## 3. Bedienabläufe [F]

Grundsätze: gleiche Bausteine wie 5c-3 (eigene Ansicht im Hauptbereich, Häkchen genau nach
`bestaetigungen`, Abschlussrückfrage mit «Abbrechen» als Standard, Belegt-Sperre); Meldungen nur über
`textContent`; Dateiinhalt (`daten`) wird in JavaScript **nie verändert**, nur zurückgegeben.

### A. Exportieren
1. **Einstieg**: «Exportieren …» im Vorlagen-Editor (nur gespeicherte Vorlage) und im Team-Editor (nur mit Kopie).
   Team ohne Kopie: kein Export (nichts vorhanden).
2. Ungespeicherte Änderungen → Export **gesperrt** (L3): «Exportieren …» ist deaktiviert, solange der Merker
   «● geändert» gesetzt ist; Hinweis «Exportiert wird der gespeicherte Stand – zuerst speichern oder verwerfen».
   Nach Speichern oder Verwerfen ist der Export wieder frei.
3. `export_vorlage(name)` bzw. `export_team(team)` → nativer Speichern-Dialog mit Vorschlag nach J7.
4. Ergebnis: «Vorlage «X» (Version n) als «datei.json» exportiert.» bzw. Abbruch: «Export abgebrochen – keine Datei geschrieben.»
5. Fehler: Meldung aus Python (nur Dateiname); bestehende Zieldatei bleibt unverändert (atomar).

### B. Teamkopie importieren
1. **Einstieg**: «Importieren …» im Team-Editor und in der Ansicht «Team n hat noch keine Teamkopie».
   Ungespeicherte Änderungen im Team-Editor → Rückfrage (O-5d-7).
2. `import_lesen("team", n)` → Öffnen-Dialog. Abbruch → Meldung, nichts geändert.
3. **Vorschau** (Ansicht im Hauptbereich): Dateiname, Name, Anzahl Zuordnungen, Teamnummer der Datei,
   Herkunft aus der Datei (nur Information), bestehende Kopie (Version, Status, Herkunft) oder «neu»,
   Unterschiede «Bisher ↔ Import» und ein **hervorgehobener Hinweis** (L6): «Nach dem Import hat die Teamkopie
   **keinen Vorlagenbezug** mehr (Status ‹ohne Vorlage›). Vergleich, Übernehmen und Zurücksetzen gegenüber einer
   Vorlage sind danach nicht möglich; die Herkunft aus der Datei wird nicht übernommen.» Hat die bestehende Kopie
   einen Vorlagenbezug, wird zusätzlich genannt, welcher verloren geht («bisher: Vorlage «X», Version n»).
4. Häkchen nach `bestaetigungen`: «Datei von Team m in Team n übernehmen» (`anderes_team`),
   «Ersetzen der Teamkopie bestätigen», «Unterschiede verwerfen (eigene Änderungen gehen verloren)».
   «Importieren» erst frei, wenn alle Häkchen gesetzt sind.
5. Abschlussrückfrage (Abbrechen vorausgewählt), Zusatz enthält «danach ohne Vorlagenbezug» (L6)
   → `import_uebernehmen("team", vorschau.daten, n, bestehend?.version ?? 0, …)`; `vorschau.daten` unverändert (L4).
6. Erfolg: `ladeListen()`, Team-Editor von Team n mit dem Import; Meldung mit Version und Status «ohne Vorlage» (L6).
   Fehler: Meldung und `fehlerliste`; Vorschau bleibt; bei `versionskonflikt` → «Datei erneut lesen» (neue Vorschau).

### C. Vorlage importieren
1. **Einstieg**: «Importieren …» im Kopf der Vorlagenliste neben «Neu» (immer verfügbar).
   Ungespeicherte Änderungen im Editor → Rückfrage.
2. `import_lesen("vorlage")` → Öffnen-Dialog.
3. **Vorschau**: Dateiname, Name, Anzahl, Herkunft (Version beim Export); dann einer von drei Fällen:
   * **neue Vorlage** – Name existiert nicht (auch nicht in anderer Schreibweise) → «Wird als neue Vorlage
     angelegt (ohne Beschreibung)»;
   * **ersetzen** – **exakt gleicher** Name existiert (L2) → bestehende Version, Unterschiede «Bisher ↔ Import»,
     **Liste der betroffenen Teams** aus `bestehend.teams` (L5, z. B. «Betroffen: Team 1, Team 3, Team 4»; bei
     keinem Team «von keinem Team verwendet»), Hinweis «Die Teamkopien dieser Teams bleiben unverändert und zeigen
     danach ‹neue Vorlagenversion›» (B4), «Die Beschreibung bleibt erhalten» (B3), Häkchen «Ersetzen der Vorlage
     bestätigen» – ohne Häkchen kein Import;
   * **Namenskonflikt** – Name unterscheidet sich nur in Gross/Klein (`namenskonflikt` gesetzt) → Hinweis «Es gibt
     bereits die Vorlage «Licht eg» – Namen werden ohne Unterscheidung von Gross/Klein verglichen», Import
     **gesperrt**, nur «Abbrechen» (L2). Kein Umbenennen, kein Ausweichen auf «ersetzen».
4. Abschlussrückfrage (Zusatz bei «ersetzen» erneut mit den betroffenen Teams, L5)
   → `import_uebernehmen("vorlage", vorschau.daten, null, bestehend?.version ?? 0, ersetzen)`; `vorschau.daten` unverändert (L4).
5. Erfolg: `ladeListen()`, Vorlagen-Editor der importierten Vorlage. Fehler wie B.6.

### D. Fehler- und Sonderfälle

| Fall | Vorhandener Schutz | Neue GUI-Logik |
|---|---|---|
| Ungültiges JSON / kein UTF-8 / nicht lesbar / nicht gefunden | `lade_importdatei` → `datei` | Meldung (nur Dateiname), keine Vorschau |
| Datei > 1 MB (auch beim Lesen gewachsen) | `stat` + begrenztes Lesen | Meldung |
| > 500 Zuordnungen | `pruefe_anzahl_zuordnungen` (Lesen und Übernehmen) | Meldung |
| Fehlende/falsche Pflichtfelder, unbekannte Felder, falsches Format/Formatversion, ungültige Herkunft, ungültige Mappings | `importiere_mit_herkunft` → `validierung` mit `fehlerliste` | Liste aller Fehler in der Meldungszeile |
| Falsche Art (Vorlage-Datei beim Team-Import und umgekehrt) | `_art_passt` → `validierung` | Meldung |
| Datei nach der Vorschau verändert | ohne Wirkung: übernommen wird der gelesene Inhalt (B8) | Hinweis in der Vorschau «übernommen wird der hier angezeigte Inhalt» |
| Vorlage/Teamkopie zwischen Vorschau und Import geändert | `erwartete_version` → `versionskonflikt` | Meldung + «Datei erneut lesen» |
| Vorlage zwischen Vorschau und Import angelegt/gelöscht | `BestaetigungErforderlich`/`datenbank` | Meldung, Vorschau bleibt, Listen neu laden |
| Datenbankfehler | Transaktion → Rollback (R6) | Meldung |
| Dialog bereits offen / Fehler im Dialog | Dialogsperre, `dialog_offen`/`dialog`; Fehler im Dialog = Abbruch (B7) | Meldung |
| Abbruch (Dialog, Vorschau, Rückfrage) | `null` bzw. kein Aufruf | Meldung «nichts gespeichert/geschrieben» |

---

## 4. Sicherheits- und Konfliktkonzept

| Thema | Umsetzung | |
|---|---|---|
| Dateipfade | nur aus dem nativen Dialog in Python; JavaScript übergibt nie einen Pfad und sieht nur den Dateinamen | [E] |
| Dateiinhalt | einmal gelesen (Python), vollständig geprüft; JavaScript behandelt `daten` als undurchsichtig und gibt es unverändert zurück (statischer Test: kein Schreibzugriff auf `daten`) | [E] / [V] Test |
| Grösse | 1 MB vor und beim Lesen; 1 MB als JSON beim Übernehmen; 500 Zuordnungen bei beiden Schritten | [E] |
| TOCTOU Datei | kein zweites Lesen → Änderungen nach der Vorschau wirken nicht; Wachstum zwischen `stat` und Lesen wird erkannt | [E] |
| TOCTOU Datenbank | `erwartete_version` aus der Vorschau (Vorlage und Team); neue Vorlage nur mit `0` (bestehend → Bestätigung); D6-Prüfung vor dem Speichern | [E] |
| Atomarität | Export: `speichere_json_atomar`; Import: eine Transaktion (`vorlage_speichern` bzw. `team_mapping_ersetzen_ohne_vorlage`) | [E] |
| Keine stille Ersetzung | Backend erzwingt `ersetzen`, `unterschiede_verwerfen`, `anderes_team_bestaetigt`; GUI zeigt Häkchen genau nach `bestaetigungen` und eine Abschlussrückfrage | [E] / [V] |
| Team-Isolation | Import schreibt nur `ziel_team` (R7); GUI-Test mit Schnappschuss aller anderen Teams und Vorlagen | [E] / [V] Test |
| Darstellung | nur `createElement`/`textContent`/`value`; HTML-artige Namen, Fehlertexte und Dateinamen als Text | [E] |
| E11 | alle Aufrufe über `aufrufen()` mit vollständiger E11-Prüfung | [E] |
| Mehrfachauslösung | Belegt-Sperre (`mitSperre`) und Dialogsperre in Python | [E] |
| Restrisiko (L4) | `vorschau.daten` liegt zwischen Vorschau und Übernahme in JavaScript und wäre dort veränderbar (Programmierfehler der GUI oder Eingriff über die Entwicklerwerkzeuge des Fensters). Python prüft beim Übernehmen erneut vollständig (Format, Herkunft, Inhalt, 500 Zuordnungen, 1 MB als JSON, Version, Bestätigungen) – ein veränderter, aber gültiger Inhalt würde jedoch **nicht** als «anders als in der Vorschau» erkannt (kein Prüfwert). **Massnahme in 5d:** keine API-Änderung; die GUI liest `daten` nie aus und verändert es nie, sondern gibt genau das Objekt aus der Vorschau-Antwort weiter; ein **statischer Test** sichert das ab (Kapitel 7). Ein Prüfwert in Vorschau und Übernahme wäre eine spätere, separat freizugebende API-Änderung. | [F] |

---

## 5. Etappierung [F]

Jede Unteretappe: Vorschlag → Freigabe → Umsetzung → Bericht → Abnahme → separater Commit-Entscheid.
Erlaubte Dateien jeweils: `src/web/app.js`, `src/web/style.css`, `tests/dozent/test_app.py`,
`tests/dozent/gui_selbsttest.py`. **Nicht** verändert: `index.html`, `src/dozent/*`, `src/common/*`,
`original/*`, Schema 1. Testnummern: G45–G52 wie in der 5c-Planung reserviert, ergänzt um G53–G59
(G39–G44 bleiben für 5c-4 frei).

### 5d-1 – Export (Vorlage und Teamkopie)
| | |
|---|---|
| **Ziel** | Gespeicherte Vorlage bzw. Teamkopie als Datei im Format 1 mit `herkunft` exportieren |
| **Backend/API** | keine Änderung |
| **GUI** | «Exportieren …» in beiden Editoren; gesperrt bei ungespeicherten Änderungen (L3); Meldungen Erfolg/Abbruch/Fehler |
| **Automatisiert** | G45 Export Vorlage und Teamkopie (Dialog im Selbsttest ersetzt): Dateiname-Vorschlag J7, Inhalt = `export_daten_*`, `herkunft`; G45a Abbruch → keine Datei; G45b Schreibfehler (schreibgeschützte Zieldatei) → Meldung nur mit Dateiname, Datei unverändert; G45c Export gesperrt bei ungespeicherten Änderungen; G45d Doppelklick → ein Dialog; statische Tests (API-Namen, kein Pfad in `app.js`) |
| **Manuell** | echter Speichern-Dialog, Überschreib-Rückfrage von Windows, Abbrechen |
| **Risiko** | gering (nur lesend in der Datenbank) |
| **Freigabepunkt** | Abnahme 5d-1 vor 5d-2 |

### 5d-2 – Import einer Teamkopie
| | |
|---|---|
| **Ziel** | Datei in das gewählte Team importieren, mit Vorschau und Bestätigungen |
| **Backend/API** | keine Änderung |
| **GUI** | Einstieg in Team-Editor und Ansicht ohne Kopie; Vorschau-Ansicht mit Hinweis «danach ohne Vorlagenbezug» (L6); Häkchen nach `bestaetigungen`; Abschlussrückfrage; Ergebnis; Parametrisierung der Vergleichsbeschriftung (B5); `vorschau.daten` unverändert weitergeben (L4) |
| **Automatisiert** | G46 Import in Team ohne Kopie → `ohne_vorlage`, Version 1; Hinweis «keinen Vorlagenbezug» in Vorschau, Rückfrage und Ergebnis sichtbar (L6); G46a Ersetzen einer Kopie **mit** Vorlagenbezug → Vorschau nennt den verlorenen Bezug, danach `herkunft` = `null`; G47 Datei eines **anderen Teams** nur mit Häkchen; G48 Ersetzen nur mit Bestätigungen (gleicher Inhalt: eine; Unterschiede: zwei), danach `ohne_vorlage`; G49 ungültige Dateien (kein JSON, kein UTF-8, falsches Format, Formatversion 2, ungültige Herkunft, unbekannte Felder, ungültige Mappings, Vorlage-Datei) → nichts geändert, Fehlerliste; G50 Datei > 1 MB und 501 Zuordnungen → abgelehnt, genau 500 akzeptiert; G51 Abbruch in Dialog, Vorschau und Rückfrage → nichts geändert; G52 Team-Isolation (Schnappschuss); G52a Versionskonflikt (Fremdänderung nach der Vorschau) → nichts überschrieben, «Datei erneut lesen»; G52b HTML-artige Werte in Datei und Dateiname als Text; G52c Doppelklick → genau ein `import_uebernehmen` |
| **Manuell** | echter Öffnen-Dialog; Import neue Kopie, Ersetzen, anderes Team, ungültige Datei |
| **Risiko** | mittel (schreibt Teamkopien) |
| **Freigabepunkt** | Abnahme 5d-2 vor 5d-3 |

### 5d-3 – Import einer Vorlage
| | |
|---|---|
| **Ziel** | Datei als neue Vorlage anlegen oder bestehende Vorlage nach Bestätigung ersetzen |
| **Backend/API** | keine Änderung (L7) |
| **GUI** | «Importieren …» neben «Neu»; Vorschau mit drei Fällen (neu, ersetzen bei exakt gleichem Namen, Namenskonflikt Gross/Klein → gesperrt) (L2); Liste der betroffenen Teams vor der Bestätigung (L5); Hinweise E8 und Beschreibung; kein Umbenennen |
| **Automatisiert** | G53 neue Vorlage (ohne Beschreibung, Version 1, in der Liste); G54 exakt gleicher Name: ersetzen nur mit Häkchen, ohne Häkchen kein Aufruf; Liste der betroffenen Teams entspricht `bestehend.teams` (auch «von keinem Team verwendet»); Version +1, Beschreibung bleibt, Teamkopien zeilengleich und danach «neue Vorlagenversion»; G55 Namenskonflikt Gross/Klein → Import gesperrt (keine Schaltfläche, kein Aufruf), nichts gespeichert; G56 Teamkopie-Datei als Vorlage → abgelehnt; G57 Versionskonflikt (Vorlage nach der Vorschau geändert) bzw. inzwischen angelegt/gelöscht; G58 Abbruch in jedem Schritt; G59 Isolation (alle Teams und übrigen Vorlagen zeilengleich) |
| **Manuell** | Vorlage aus Export wieder importieren (ersetzen), als neue Vorlage auf einem zweiten Testdatenbestand, Namenskonflikt |
| **Risiko** | mittel (betrifft verwendete Vorlagen; Teamkopien bleiben unverändert) |
| **Freigabepunkt** | Abnahme 5d-3 vor 5d-4 |

### 5d-4 – Integration und Abschluss 5d
| | |
|---|---|
| **Ziel** | Gesamtablauf Export → Import (Rundreise) zwischen zwei Test-Datenbanken; Regression; manuelle Abnahme G-M6 |
| **Automatisiert** | G1–G59 (ohne G39–G44, falls 5c-4 noch offen), Grundlagen, Simulator, Dozenten, `test_app` – je zwei Läufe; Rundreise-Test: Export Vorlage/Team aus DB A → Import in DB B → Inhalt gleich |
| **Manuell** | Kapitel 8 |
| **Freigabepunkt** | Abnahme 5d gesamt; Commit-Entscheid; Protokoll erst nach Freigabe |

---

## 6. Entscheide O-5d-1 bis O-5d-14 [F]

Freigegeben mit der Finalisierung; jeweils die empfohlene Variante, präzisiert durch L1–L7.

| Nr. | Frage | Festgelegt | Auswirkungen |
|---|---|---|---|
| **O-5d-1** | Reihenfolge gegenüber 5c-4 (Übernehmen/Zurücksetzen) und 5c-6 (Integration) | **5d jetzt**, 5c-4 danach, eine gemeinsame Integration am Schluss | G39–G44 bleiben für 5c-4 reserviert; Abnahme AP6 erst nach 5c-4 |
| **O-5d-2** | Importstrategie | **vollständiger Ersatz** (wie Backend); kein Zusammenführen | keine neue Backend-Logik |
| **O-5d-3** | Vorlagen-Import und Namen | **exakt gleicher Name** → Ersetzen nur nach ausdrücklicher Bestätigung; **nur Gross/Klein verschieden** → Import gesperrt; **kein** automatisches Überschreiben, **kein** Umbenennen (L2) | bewusste Abweichung vom Konzept 7.2 («Name frei»), im Protokoll festhalten; keine API-Änderung |
| **O-5d-4** | Import in ein Team ohne Kopie | **erlaubt** (neue Kopie ohne Vorlagenbezug) | entspricht Backend; G46 |
| **O-5d-5** | Datei eines anderen Teams | **erlaubt mit Häkchen** «Datei von Team m in Team n übernehmen» | Teamnummer wird auf das Zielteam gesetzt (Backend); G47 |
| **O-5d-6** | Export bei ungespeicherten Änderungen | **gesperrt** mit Hinweis «zuerst speichern oder verwerfen» (L3) | keine Verwechslung zwischen Editor- und Dateiinhalt; G45c |
| **O-5d-7** | Import bei ungespeicherten Änderungen | **Rückfrage** vor dem Öffnen-Dialog (wie «Zuweisen») | einheitlich mit 5c-3 |
| **O-5d-8** | Darstellung der Vorschau | **eigene Ansicht im Hauptbereich** | `index.html` unverändert |
| **O-5d-9** | Abschlussrückfrage vor `import_uebernehmen` | **ja**, Abbrechen vorausgewählt | einheitlich mit 5c-3b |
| **O-5d-10** | Beschriftung der Unterschiede beim Import | **«Bisher» / «Import»** (Parametrisierung `vergleichTabelle`) | G20/G21/G31 ff. sichern die bisherige Darstellung |
| **O-5d-11** | Meldung nach dem Export | **nur Dateiname** (wie API) | keine API-Änderung |
| **O-5d-12** | Exportumfang | **einzeln** (eine Vorlage bzw. eine Teamkopie) | kein Sammelexport |
| **O-5d-13** | Restrisiko «veränderbare Vorschau-Daten» | **dokumentieren** (Kapitel 4), **keine API-Änderung**, **statischer Test** «Vorschau-Daten unverändert weitergeben» (L4) | ein Prüfwert wäre eine spätere, separat freizugebende API-Änderung |
| **O-5d-14** | Unterteilung | **5d-1 bis 5d-4** (L1) | einzeln prüfbare Schritte mit eigenem Freigabepunkt |

Zusätzlich festgelegt: L5 (betroffene Teams vor dem Ersetzen einer Vorlage sichtbar auflisten, Teamkopien
unverändert), L6 (deutlicher Hinweis «ohne Vorlagenbezug» beim Team-Import), L7 (Schutzmechanismen und
API-Verträge unverändert).

---

## 7. Testkonzept

| Ebene | Inhalt |
|---|---|
| Bestehend (Regression) | `test_import_herkunft` (Format, Herkunft, 1 MB, 500), `test_mappings` (Import/Export, Bestätigungen, Konflikte, Rollback), `test_api` `TestF_ImportExport` (Dialog-Ersatz, Abbruch, Fehler ohne Pfad, anderes Team) – unverändert, je zwei Läufe |
| Statisch (`test_app.py`) | neue API-Namen in S12 (`export_vorlage`, `export_team`, `import_lesen`, `import_uebernehmen`); kein Pfad und kein `pywebview.api` ausser über `aufrufen`; `erwartete_version` nur aus `vorschau.bestehend`; Häkchen nach `bestaetigungen`; Abschlussrückfrage vor `import_uebernehmen`; Export-Schaltfläche an den Merker «geändert» gebunden (L3) |
| Statisch – Vorschau-Daten (L4) | `import_uebernehmen` wird ausschliesslich mit `vorschau.daten` aus der gespeicherten Vorschau-Antwort aufgerufen; in `app.js` gibt es **keinen** schreibenden Zugriff auf `daten` (keine Zuweisung an `.daten` bzw. `.daten.<feld>`, kein `delete`, kein `Object.assign`/Spread auf `daten`, keine Kopie über `JSON.parse(JSON.stringify(…))`) und keine Auswertung von Feldern innerhalb von `daten`; ergänzend prüft der GUI-Selbsttest, dass das an `import_uebernehmen` übergebene Objekt dem gelesenen Dateiinhalt entspricht |
| GUI-Selbsttest | Dialog-Ersatz über `self.api._dateidialog = …` (nur im Testprozess, B9); Testdateien nur im temporären Ordner; Schnappschuss aller Teams und Vorlagen vor/nach jedem Import; Fälle G45–G59 (Kapitel 5) |
| Datenbank | ausschliesslich temporäre Datenbanken; Schutz gegen den produktiven Datenordner wie bisher |
| Nebenbedingungen | SHA-256 der Originale, unveränderte Python-Module, Schema 1, `pip check`, keine Rückstände, keine Prozesse |

---

## 8. Manuelle Abnahme (echte pywebview-GUI, Test-Datenbank)

Grundlage G-M6 des Konzepts, ergänzt:

1. Vorlage exportieren: Speichern-Dialog, vorgeschlagener Dateiname, Datei im Editor prüfen (`herkunft`, Format 1).
2. Vorhandene Datei überschreiben (Windows-Rückfrage) und Export abbrechen.
3. Teamkopie exportieren; Team ohne Kopie bietet keinen Export.
4. Teamkopie importieren: in Team ohne Kopie, Ersetzen mit beiden Bestätigungen, Datei eines anderen Teams;
   Hinweis «danach ohne Vorlagenbezug» in Vorschau, Rückfrage und Ergebnis deutlich sichtbar (L6).
5. Vorlage importieren: neue Vorlage; exakt gleicher Name → betroffene Teams vor der Bestätigung aufgelistet,
   ersetzen nur mit Häkchen (Beschreibung bleibt, Teamkopien unverändert mit «neue Vorlagenversion») (L2, L5);
   Name nur in Gross/Klein verschieden → Import gesperrt (L2).
6. Ungültige Dateien: kein JSON, falsche Formatversion, ungültige Herkunft, > 1 MB, 501 Zuordnungen, Vorlage-Datei beim Team-Import.
7. Abbruch in jedem Schritt (Dialog, Vorschau, Rückfrage) – nichts geändert.
8. Ungespeicherte Änderungen: Export gesperrt (L3), Import mit Rückfrage.
9. Tastaturbedienung und Lesbarkeit bei 125 %, maximiert.

---

## 9. Risiken und Abhängigkeiten

| Nr. | Risiko / Abhängigkeit | Massnahme |
|---|---|---|
| R-5d-1 | Abweichung vom Konzept 7.2 («Name frei») | festgelegt in L2/O-5d-3; im Protokoll festhalten |
| R-5d-2 | Lehrperson erwartet Vorlagenbezug nach Team-Import (F1/J5) | hervorgehobener Hinweis in Vorschau, Abschlussrückfrage und Ergebnis (L6); G46/G46a |
| R-5d-3 | Vorschau-Daten könnten in JavaScript verändert werden (GUI-Fehler oder Entwicklerwerkzeuge) | dokumentiert (Kapitel 4); erneute vollständige Prüfung in Python; statischer Test und Selbsttest (L4); keine API-Änderung in 5d |
| R-5d-4 | Fehler im nativen Dialog erscheint als Abbruch (B7) | Meldung «abgebrochen oder Dialog nicht verfügbar» |
| R-5d-5 | Ersetzen einer verwendeten Vorlage ändert indirekt den Status vieler Teamkopien | Liste der betroffenen Teams vor der Bestätigung und in der Rückfrage (L5); Teamkopien bleiben zeilengleich (G54) |
| R-5d-6 | `app.js` wächst (heute 1547 Zeilen, geschätzt +450) | eine Datei, gegliedert (O-5c-11); Aufteilung nach AP6 prüfen |
| R-5d-7 | Offene Etappen 5c-4/5c-6 | O-5d-1; Testnummern reserviert |
| R-5d-8 | Bridge (AP7) lädt exportierte Teamdateien | Format 1 und `importiere()` bleiben unverändert (J6); kein Handlungsbedarf in 5d |
| R-5d-9 | K-2 (Version nach Löschen und Neuanlegen) gilt auch nach einem Team-Import in ein zuvor geleertes Team | wie bisher dokumentiert, keine Backend-Änderung |

---

## 10. Grenzen des Auftrags

- Diese Datei ist **nur Planung**; keine Implementierung, keine Tests, keine Datenbank, keine Git-Aktion.
- Nicht im Umfang von 5d: Zusammenführen von Zuordnungen, Sammelexport, Umbenennen beim Import (L2),
  Prüfwert für Vorschau-Daten (L4), Synchronisierung mit Team-PCs, Bridge (AP7), Änderungen an Format, Schema,
  Backend und API (L7).
- Unverändert: `original/*`, `src/common/*`, `src/dozent/*`, `src/web/index.html`, Datenbankschema 1.
- Keine neuen Python-Pakete; keine produktive Datenbank.

Nachtrag zu 5d-1: Mit separater Freigabe wurde `src/dozent/api.py` korrigiert (Meldungen bei Datei- und
Lesefehlern nur mit Dateinamen; vorher konnten Windows-Fehlertexte vollständige Pfade enthalten). Vertrag
(E11, Fehlerart `datei`, Signaturen) unverändert; Tests in `tests/dozent/test_api.py` (`TestF2_DateifehlerOhnePfad`).

---

## 11. Detailplanung 5d-2 – Team-Import

Stand der Analyse: 22.11.2026, Arbeitsbaum mit 5d-1 und der Dateipfad-Korrektur (nicht committet),
HEAD `2cc56e1`. Kennzeichnung wie oben; **[N]** = im Code nachgewiesen.

**Status (Nachtrag nach Umsetzung):** 5d-2 umgesetzt in zwei Unteretappen (1: Einstieg und Vorschau,
2: Übernahme), ergänzt um Grenzfallprüfungen und eine Korrektur (`await`); automatisierte Tests in zwei Läufen
bestanden; manuelle Abnahme durch den Projektverantwortlichen bestätigt. Entscheide, Ergebnisse und die Zuordnung
der Testfälle in **Kapitel 11.10**; die Fragen aus 11.9 sind entschieden bzw. abgeschlossen.

### 11.1 Ziel und Umfang

Eine JSON-Datei (Format 1, `art: "team"`) wird als **vollständiger Ersatz** in die Teamkopie des gewählten
Teams übernommen – mit Vorschau, Bestätigungen und erneuter Prüfung in Python. Nur das gewählte Team wird
verändert. Nicht im Umfang: Vorlagen-Import (5d-3), Integration (5d-4), Zusammenführen, Umbenennen,
Änderungen an API, Backend, Format oder Schema.

### 11.2 Vorgefundener Code [N]

**Dateiauswahl und Lesen** (`api.py` → `mappings.py` → `common/import_export.py`):

| Schritt | Ort | Verhalten |
|---|---|---|
| 1 | `DozentenApi.import_lesen(art, ziel_team)` | prüft **vor** dem Dialog: `art` ∈ {`vorlage`, `team`}, Teamnummer 1–10, bei `vorlage` kein Zielteam → sonst `eingabe`, kein Dialog |
| 2 | `_dialog(OEFFNEN)` | nativer Öffnen-Dialog in Python, Filter «JSON Dateien (*.json)», Dialogsperre (`dialog_offen`); Abbruch → `daten: null` |
| 3 | `MappingVerwaltung.import_lesen(pfad, "team", n)` | `lade_importdatei`: `os.stat` > 1 048 576 Bytes → abgelehnt; höchstens 1 MB + 1 Byte lesen; UTF-8; JSON → sonst `KonfigurationsFehler` (`datei`) |
| 4 | | `pruefe_anzahl_zuordnungen` (≤ 500), `importiere_mit_herkunft` (Format, Formatversion 1, unbekannte Kopf- und Zuordnungsfelder, Herkunft, vollständige Mapping-Prüfung) → sonst `ValidierungsFehler` (`validierung`, `fehlerliste`); `_art_passt`: Vorlage-Datei → «Die Datei enthält eine Vorlage, erwartet wird eine Teamkopie.» |
| 5 | | Vorschau: `art, name, team_datei, ziel_team, anzahl, herkunft, daten` (unveränderter Dateiinhalt), `anderes_team` (`team_datei ≠ ziel_team`), `bestehend` (`{version, herkunft, status}` oder `null`), `unterschiede` = `unterschiede(bisherige Kopie, Import mit Zielteam)` oder `null`, `bestaetigungen` ⊆ [`anderes_team`, `ersetzen`, `unterschiede_verwerfen`] |
| 6 | `api.import_lesen` | ergänzt `dateiname` (nur Name); Fehlermeldungen ohne Pfad (Korrektur 5d-1: Lesefehler des Betriebssystems → feste Meldung, Sicherheitsnetz für Pfadreste) |

**Übernehmen** (`DozentenApi.import_uebernehmen(art, daten, ziel_team, erwartete_version, ersetzen, unterschiede_verwerfen, anderes_team_bestaetigt)`):

| Prüfung | Verhalten |
|---|---|
| Grösse | `daten` erneut als JSON serialisiert; > 1 MB → `validierung` |
| Form | `erwartete_version` ganze Zahl ≥ 0 (Standard `None` → `eingabe`, **muss** übergeben werden); Wahrheitswerte als `bool` |
| Inhalt | **erneut vollständig** geprüft (500 Zuordnungen, Format, Herkunft, Mapping, Art) – die Vorschau wird nicht vorausgesetzt |
| anderes Team | Teamnummer **im übergebenen Inhalt** ≠ Zielteam und `anderes_team_bestaetigt` fehlt → `bestaetigung` (`grund: anderes_team`); sonst Teamnummer auf das Zielteam gesetzt |
| Version | Team ohne Kopie: `erwartete_version` muss `0` sein, sonst `versionskonflikt`; Team mit Kopie: Version muss gleich sein, sonst `versionskonflikt` |
| Ersetzen | bestehende Kopie ohne `ersetzen` → `bestaetigung` (`ersetzen`); Unterschiede (**neu berechnet** aus aktueller Kopie und übergebenem Inhalt) ohne `unterschiede_verwerfen` → `bestaetigung` (`unterschiede_verwerfen`) |
| Speichern | `Datenbank.team_mapping_ersetzen_ohne_vorlage` in **einer** Transaktion; Version im selben Schritt nochmals geprüft; `vorlage_id`/`vorlage_version` → `NULL` (F1); Team ohne Kopie → Version 1 |
| Ergebnis | `{art, name, team, version, status}`; Status `ohne_vorlage` |

**Fehlerfall**: Alle Prüfungen laufen vor dem Schreiben bzw. innerhalb der Transaktion → bei jedem Fehler
bleibt die bisherige Teamkopie unverändert (R6, E15). Abgesichert durch `test_api` `TestF_ImportExport`
(`test_import_team_anderes_team`, `test_import_abbruch_und_wiederholt`, `test_fehlerhafter_import_aendert_nichts`,
`test_grenzen`), `TestF2_DateifehlerOhnePfad` und `test_mappings`.

**GUI** (`app.js`, `style.css`): **kein** Import vorhanden; `test_app.py` verbietet `import_` derzeit
ausdrücklich. Wiederverwendbar: Ansicht im Hauptbereich (Muster «Zuweisen»), Häkchen genau nach
`bestaetigungen` (`BESTAETIGUNG_TEXT`, `zuweisenZiele`), `vergleichTabelle`/`vergleichZusammenfassung`
(derzeit fest «Teamkopie»/«Vorlage»), `frage()` mit Abbrechen als Standard, `mitSperre`, `aufrufen`,
`verwerfenErlaubt`, `teamLaden`, `ladeListen`, Export-Schaltfläche aus 5d-1 als Vorbild.

### 11.3 Befunde zur API (keine Änderung in 5d-2)

| Nr. | Befund | Bewertung |
|---|---|---|
| A1 | Die Bestätigungen werden in `import_uebernehmen` **aus dem übergebenen Inhalt und der aktuellen Datenbank neu bestimmt**. Ein in JavaScript veränderter Inhalt kann daher «Unterschiede verwerfen» nicht umgehen – wohl aber «anderes Team»: Setzt jemand `daten.team` auf das Zielteam, verlangt Python diese Bestätigung nicht mehr. | Teil des dokumentierten Restrisikos L4 (Prüfwert wäre eine API-Änderung); kein zwingender Fehler, da die Datei weiterhin vollständig geprüft wird und nur das gewählte Team betroffen ist |
| A2 | Grössenprüfung beim Übernehmen über die **neu serialisierte** JSON (`json.dumps` mit `", "`/`": "`): Eine stark verdichtete Datei knapp unter 1 MB kann dabei grösser werden und beim Übernehmen abgelehnt werden, obwohl die Vorschau sie akzeptiert hat. | Randfall, nichts wird falsch gespeichert; im Test G50a dokumentieren; keine Änderung. **Nachtrag:** in G50a echt reproduziert (Kapitel 11.10) |
| A3 | Ein Fehler **im** nativen Dialog erscheint als Abbruch (`null`, B7). | bekannt; Meldung «abgebrochen oder Dialog nicht verfügbar» |
| A4 | Nach einem Konflikt gibt es keinen Pfad mehr in JavaScript: eine **neue Vorschau** bedeutet erneutes Öffnen des Dialogs (Datei neu wählen). | gewollt (Pfade bleiben in Python) |

**Zwingender Änderungsbedarf an der API: keiner erkannt.**

### 11.4 GUI-Ablauf [V]

1. **Angebot**: Schaltfläche «Importieren …» (`btn-import`) im Team-Editor (neben «Exportieren …») und in der
   Ansicht «Team n hat noch keine Teamkopie» (neben «Vorlage zuweisen …»). Belegt-Sperre wie alle Aktionen.
2. **Zielteam**: immer das gewählte Team (`zustand.editor.team` bzw. Team der leeren Ansicht); in Vorschau,
   Rückfrage und Ergebnis als «Ziel: Team n – Name» angezeigt; Kopf mit Kennzeichen TEAMKOPIE.
3. **Ungespeicherte Änderungen**: entschieden (F-5d2-1, Variante a): Rückfrage «Ungespeicherte Änderungen
   verwerfen?» mit der Schaltfläche «Änderungen verwerfen und Import fortsetzen», Abbrechen vorausgewählt.
   Abbrechen behält die Änderungen und öffnet keinen Dialog; Bestätigen lädt den gespeicherten Stand und öffnet
   danach den Dateidialog. Keine stille Verwerfung.
4. **Dateiwahl**: `aufrufen("import_lesen", "team", n)` → Öffnen-Dialog in Python. `null` → Meldung
   «Import abgebrochen – nichts geändert.» (bzw. «abgebrochen oder Dialog nicht verfügbar», A3).
5. **Vorschau** (Ansicht `import`, Schritt `vorschau`, im Hauptbereich):
   * Datei: Dateiname, Name des Mappings, Anzahl Zuordnungen, Teamnummer in der Datei, Herkunft aus der Datei
     (nur Information: «exportiert als Version v, Vorlage «X» v» bzw. «ohne Vorlage»);
   * Ziel: «Team n hat noch keine Teamkopie – es wird eine neue angelegt» **oder** bestehende Kopie mit
     Version, Status (Symbol + Text) und Herkunft;
   * Unterschiede «**Bisher** ↔ **Import**» (Zusammenfassung und Tabelle über die parametrisierte
     `vergleichTabelle`, O-5d-10); bei gleichem Inhalt der Hinweis «Inhalt gleich»;
   * **hervorgehobener Hinweis L6**: «Nach dem Import hat die Teamkopie **keinen Vorlagenbezug** mehr (Status
     ‹ohne Vorlage›) …», bei bisherigem Bezug zusätzlich «bisher: Vorlage «X», Version n – dieser Bezug geht
     verloren»;
   * Hinweis «Übernommen wird der hier angezeigte Inhalt; spätere Änderungen an der Datei wirken nicht.»
6. **Bestätigungen** genau nach `vorschau.bestaetigungen`:
   * `anderes_team` → «Datei von Team m in Team n übernehmen (die Teamnummer wird auf n gesetzt)»;
   * `ersetzen` → «Ersetzen der Teamkopie bestätigen»;
   * `unterschiede_verwerfen` → «Unterschiede verwerfen (bisherige Zuordnungen gehen verloren)».
   «Importieren» ist nur frei, wenn **alle** verlangten Häkchen gesetzt sind; Statuszeile sonst
   «✗ Noch nicht alle nötigen Bestätigungen gesetzt.», mit allen Häkchen «✓ Alle nötigen Bestätigungen gesetzt.»
   (Wortlaut gemäss Umsetzung, `app.js`).
   «Abbrechen» der zusätzlichen Bestätigung = Häkchen nicht setzen bzw. «Abbrechen» der Vorschau.
7. **Abschlussrückfrage** (`frage`, Abbrechen vorausgewählt): «Datei «x.json» in Team n importieren?»;
   Zusatz: neu/ersetzt Version v, anderes Team, «danach ohne Vorlagenbezug», «Unterschiede gehen verloren».
8. **Übernehmen**: `aufrufen("import_uebernehmen", "team", vorschau.daten, n, bestehend ? bestehend.version : 0,
   ersetzen, unterschiede_verwerfen, anderes_team_bestaetigt)` – Werte nur aus der Vorschau und den Häkchen;
   `vorschau.daten` **unverändert** (L4, statischer Test).
9. **Ergebnis**: Erfolg → `ladeListen()`, Team-Editor von Team n, Meldung (Wortlaut gemäss Umsetzung, `app.js`)
   «Datei «x.json» in Team n importiert: «Name», Version v. Die Teamkopie hat keinen Vorlagenbezug (Status «ohne
   Vorlage»).» – «Team n» ggf. mit Teamname («Team n – Name»). Der Satz zum Vorlagenbezug erscheint **nur**, wenn
   Python den Status `ohne_vorlage` meldet; sonst lautet der Schluss «Status: ‹Statustext aus Python›.».
   Fehler (Wortlaut und Verhalten gemäss Umsetzung, `app.js`, Entscheid E-5d2-2) → Nach **jedem**
   fehlgeschlagenen Aufruf von `import_uebernehmen` ist die Vorschau **verbraucht**: Sie bleibt zur Information
   sichtbar, «Importieren» bleibt gesperrt (Statuszeile «✗ Diese Vorschau ist nach dem Fehler nicht mehr
   verwendbar – bitte die Datei erneut wählen.»); ein erneuter Übernahmeversuch mit denselben Vorschau-Daten ist
   nicht möglich. Angezeigt werden «Import fehlgeschlagen: ‹Fehlertext›» mit einem Hinweis je Fehlerart
   (Meldung mit `fehlerliste` bei mehreren Validierungsfehlern); die bisherige Teamkopie bleibt unverändert, es
   wurde nichts gespeichert. Die GUI bietet «Datei erneut wählen …» an; für einen neuen Versuch muss über den
   Dateidialog eine neue Vorschau erstellt werden (A4). Die Belegt-Sperre bleibt bis zum Abschluss der
   Fehleranzeige aktiv (E-5d2-3).
10. **Mehrfachauslösung**: alle Schaltflächen über `mitSperre`; Dialogsperre in Python; Doppelklick ergibt
    genau einen `import_lesen` bzw. `import_uebernehmen`.
11. **Abbrechen/Verlassen** der Vorschau: zurück zum Team (Editor bzw. leere Ansicht); nichts gespeichert;
    Verlassen ohne Rückfrage (es gibt bis zum Übernehmen nichts zu verlieren).

### 11.5 Fehler- und Konfliktbehandlung

| Fall | Quelle | Anzeige / Verhalten |
|---|---|---|
| Dialog abgebrochen | `daten: null` | Hinweis, nichts geändert |
| Datei nicht vorhanden / nicht lesbar / Ordner | `datei` (feste Meldung, Korrektur 5d-1) | Fehlermeldung mit Dateiname, keine Vorschau |
| zu gross, kein UTF-8, kein JSON | `datei` | Meldung mit Grund und Dateiname |
| ungültiges Mapping, Format, Formatversion, Herkunft, unbekannte Felder, > 500, Vorlage-Datei | `validierung` + `fehlerliste` | Meldung und Liste, keine Vorschau |
| Versionskonflikt (Kopie nach der Vorschau geändert, angelegt oder gelöscht) | `versionskonflikt` | Meldung; Vorschau bleibt zur Information sichtbar, ist aber nach dem fehlgeschlagenen Übernahmeversuch verbraucht («Importieren» gesperrt, kein zweiter Versuch mit denselben Daten); «Datei erneut wählen …» erstellt über den Dateidialog eine neue Vorschau; Kopie unverändert |
| Bestätigung fehlt (nur bei veränderten Daten oder neuer Kopie seit der Vorschau) | `bestaetigung` + `grund` | Meldung; Vorschau bleibt zur Information sichtbar, ist aber nach dem fehlgeschlagenen Übernahmeversuch verbraucht («Importieren» gesperrt); «Datei erneut wählen …» erstellt über den Dateidialog eine neue Vorschau; Kopie unverändert |
| Übernehmen zu gross (A2) | `validierung` | Meldung, nichts gespeichert |
| Dialog bereits offen | `dialog_offen` | Meldung |
| Datenbank-/unerwarteter Fehler | `datenbank`/`unerwartet` | Meldung ohne Details, nichts gespeichert |

### 11.6 Betroffene Dateien (spätere Umsetzung)

| Datei | Änderung |
|---|---|
| `src/web/app.js` | Schaltflächen, Import-Ansicht, Bestätigungen, Abschlussrückfrage, Übernahme, Ergebnis; Parametrisierung der Vergleichsbeschriftung |
| `src/web/style.css` | Hervorhebung L6, kleine Ergänzungen der Import-Ansicht |
| `tests/dozent/test_app.py` | S12 (`import_lesen`, `import_uebernehmen`), Verbotsliste (nur noch `vorlage_uebernehmen`, `auf_vorlage_zuruecksetzen`), statische Tests |
| `tests/dozent/gui_selbsttest.py` | G46–G52g; Dialog-Ersatz über `_dateidialog` wie in 5d-1 |

**Ausgeschlossen**: `src/dozent/*` (auch `api.py`), `src/common/*`, `src/web/index.html`, Schema, `original/*`,
`tests/dozent/test_api.py` und alle übrigen Testdateien, neue Pakete.

### 11.7 Testfälle

**Bestehende automatisierte Tests (Backend, unverändert, Regression):** `test_api` (44), `test_mappings`,
`test_import_herkunft`, Grundlagen, Simulator – je zwei Läufe.

**Statisch (`test_app.py`) [V]:**
* S12 enthält `import_lesen`, `import_uebernehmen`; `import_lesen` nur mit `"team"` (5d-3 folgt).
* `import_uebernehmen` wird genau einmal aufgerufen, mit `vorschau.daten`; kein schreibender Zugriff auf
  `daten` (Zuweisung, `delete`, `Object.assign`, Spread, `JSON.parse(JSON.stringify(…))`) und kein Lesen von
  Feldern in `daten` (L4).
* `erwartete_version` nur aus `vorschau.bestehend`; Häkchen nach `bestaetigungen`; `frage(` vor `import_uebernehmen`.
* kein Pfad im Programmcode (wie 5d-1).

**GUI-Selbsttest [V]** (Dialog-Ersatz, Testdateien nur im temporären Ordner, Schnappschuss aller Teams und
Vorlagen vor/nach jedem Fall):

| Nr. | Fall | Erwartung |
|---|---|---|
| G46 | gültiger Import in Team **ohne** Kopie | Vorschau «neu», keine Häkchen nötig; Rückfrage; Version 1, `ohne_vorlage`, Hinweis L6 in Vorschau, Rückfrage und Ergebnis |
| G46a | Ersatz einer Kopie **mit** Vorlagenbezug | Vorschau nennt den verlorenen Bezug; danach `herkunft = null` |
| G47 | Datei aus **anderem Team** | Häkchen «anderes Team» nötig; ohne Häkchen kein Aufruf; mit Häkchen Teamnummer = Ziel |
| G47a | Abbruch der zusätzlichen Bestätigung | Häkchen nicht gesetzt / Vorschau abgebrochen → kein `import_uebernehmen`, nichts geändert |
| G48 | Ersatz einer bestehenden Kopie | gleicher Inhalt: nur «ersetzen»; Unterschiede: beide Häkchen; Unterschiede «Bisher ↔ Import» zeichengleich mit `vorschau.unterschiede`; danach Version +1, `ohne_vorlage` |
| G49 | ungültige Dateien | kein JSON, kein UTF-8, falsches Format, Formatversion 2, ungültige Herkunft, unbekanntes Feld, ungültiges Mapping, Vorlage-Datei → Meldung (Liste), keine Vorschau, Datenbank gleich |
| G50 | Grenzen | > 1 MB, 501 Zuordnungen → abgelehnt; genau 500 akzeptiert |
| G50a | Randfall A2 | dokumentiert das Verhalten bei verdichteter Datei knapp unter 1 MB (abgelehnt beim Übernehmen, nichts gespeichert) |
| G51 | Abbruch | Dialog (`null`), Vorschau «Abbrechen», Abschlussrückfrage «Abbrechen» → nichts geändert |
| G51a | nicht vorhanden / nicht lesbar | feste Meldung mit Dateiname, ohne Pfad |
| G52 | Team-Isolation | übrige neun Teams und alle Vorlagen zeilengleich |
| G52a | Versionskonflikt | Fremdänderung nach der Vorschau → `versionskonflikt`, Kopie mit Fremdänderung bleibt; «Datei erneut wählen» liefert neue Vorschau mit neuer Version |
| G52b | HTML-artige Werte | Dateiname, Mapping-Name, Bezeichnungen und Fehlertexte nur als Text |
| G52c | Mehrfachklicks | je genau ein `import_lesen` bzw. `import_uebernehmen` |
| G52d | veränderte Vorschau-Daten | im Test (nicht in der GUI) wird `vorschau.daten` vor dem Übernehmen verändert: ungültig → `validierung`, nichts gespeichert; gültig mit anderem Inhalt → Python verlangt die Bestätigungen neu (A1) – dokumentiert die Grenzen von L4 |
| G52e | ungespeicherte Änderungen | Rückfrage «Änderungen verwerfen und Import fortsetzen»: Abbrechen behält die Änderungen ohne Dialog; Bestätigen verwirft und öffnet den Dialog (F-5d2-1 entschieden) |
| G52f | Fehler ohne Verlust | nach Validierungs-, Konflikt- und Datenbankfehler (simuliert) bleibt die bisherige Kopie zeilengleich |
| G52g | erneute Vorschau | nach Konflikt bzw. Fehler: neue Vorschau ohne Häkchen, aktuelle Version |

**Regression:** G1–G45d unverändert; G20/G21/G31 ff. sichern die parametrisierte Vergleichsbeschriftung.

### 11.8 Manuelle Abnahme (echte pywebview-GUI, Test-Datenbank)

1. Teamkopie aus 5d-1 exportieren; in ein Team **ohne** Kopie importieren → Vorschau, Hinweis «ohne Vorlagenbezug», Rückfrage, Ergebnis.
2. Dieselbe Datei in ein **anderes** Team mit Kopie importieren → Häkchen «anderes Team», «ersetzen», ggf. «Unterschiede verwerfen».
3. Ersetzen einer Kopie mit Vorlagenbezug → verlorener Bezug wird genannt; danach Status «ohne Vorlage».
4. Ungültige Dateien (kaputtes JSON, Formatversion 2, > 1 MB, Vorlage-Datei) → verständliche Meldungen ohne Pfad.
5. Abbruch: Dialog, Vorschau, Abschlussrückfrage (auch mit Esc).
6. Versionskonflikt mit zwei Fenstern (Vorschau in A, Speichern in B, Importieren in A).
7. Ungespeicherte Änderungen: Rückfrage «Änderungen verwerfen und Import fortsetzen» (F-5d2-1 entschieden).
8. Tastatur (Tab, Leertaste auf Häkchen, Enter) und Lesbarkeit bei 125 %, maximiert.

### 11.9 Offene Fragen und Risiken

| Nr. | Frage / Risiko | Stand |
|---|---|---|
| **F-5d2-1** | **Widerspruch**: O-5d-7 (freigegeben) sieht beim Import eine **Rückfrage** «Ungespeicherte Änderungen verwerfen?» vor (wie «Zuweisen»); der Auftrag zu 5d-2 verlangt «zuerst ausdrücklich speichern oder verwerfen» – das kann auch eine **Sperre** wie beim Export (L3) bedeuten. Varianten: a) Rückfrage (Bestätigen verwirft die Änderungen ausdrücklich, dann Dateiwahl) · b) «Importieren …» gesperrt mit Hinweis «Bitte zuerst speichern oder Änderungen verwerfen» | **entschieden: Variante a** (E-5d2-1, Kapitel 11.10); umgesetzt und mit GI6 geprüft |
| F-5d2-2 | Sollen Teams mit ungespeicherten Änderungen **in einem anderen Fenster** berücksichtigt werden? | nicht möglich ohne API; Versionsschutz greift beim Speichern dort (5c-2) – nur zur Kenntnis; **abgeschlossen** (Kenntnisnahme) |
| R-5d2-1 | A1: «anderes Team» lässt sich durch veränderte Vorschau-Daten umgehen | dokumentiert (L4); statischer Test; G52d. **Ergebnis:** Restrisiko dynamisch **bestätigt**: Python bestimmt die Bestätigung «anderes Team» aus der Teamnummer im übergebenen Inhalt; wird `daten.team` durch manipuliertes JavaScript oder bei einem direkten API-Aufruf auf das Zielteam gesetzt, verlangt Python diese Bestätigung nicht mehr (Inhalt, Version und «Unterschiede verwerfen» prüft Python weiterhin; betroffen ist nur das gewählte Team). Die GUI verändert die Vorschau-Daten nachweislich nicht (statischer Test, GU1/GU3: übergebene Daten = Dateiinhalt). **Restrisiko A1 durch den Projektverantwortlichen für diese Projektversion akzeptiert; keine API-Korrektur vorgesehen.** |
| R-5d2-2 | A2: Randfall Grösse beim Übernehmen | dokumentiert; G50a. **Ergebnis:** echt reproduziert, Übernahme abgelehnt, nichts gespeichert (Kapitel 11.10) |
| R-5d2-3 | Lehrperson übersieht den Verlust des Vorlagenbezugs | Hinweis L6 an drei Stellen; Abnahme Punkt 3 |
| R-5d2-4 | `app.js` wächst weiter (heute rund 1610 Zeilen) | Wiederverwendung der Muster aus 5c-3. **Stand nach 5d-2:** 1868 Zeilen |
| R-5d2-5 | Parametrisierung von `vergleichTabelle` berührt den Vergleich und die Zuweisen-Vorschau | Standardwerte «Teamkopie»/«Vorlage» beibehalten; G20/G21/G31 ff. – **in allen Läufen bestanden** |
| R-5d2-6 | Prüfzeit grosser Übersetzungstabellen im Backend (rund 0,6 ms pro Paar; Vorschau bei 68'000 Paaren rund 40 s, die GUI bleibt in dieser Zeit gesperrt) | Beobachtung aus G50a; keine Änderung in 5d-2 |

### 11.10 Umsetzung, Entscheide und Ergebnisse (Nachtrag)

**Unteretappen**

| Unteretappe | Inhalt | Ergebnis |
|---|---|---|
| 1 – Einstieg und Vorschau | «Importieren …» im Team-Editor und in der Ansicht ohne Kopie; Rückfrage bei ungespeicherten Änderungen; `import_lesen`; Vorschau mit Zielteam, Angaben, Hinweis «ohne Vorlagenbezug», verlorenem Bezug, Unterschieden «Bisher ↔ Import», Häkchen nach `bestaetigungen`; nur lesend | umgesetzt, automatisiert geprüft (GI1–GI8), manuell abgenommen |
| 2 – Übernahme | Freigabe erst mit allen Häkchen; Abschlussrückfrage (Abbrechen vorausgewählt); genau ein `import_uebernehmen` mit `vorschau.daten` unverändert, Version aus `vorschau.bestehend` (sonst 0) und den gesetzten Häkchen; Erfolg → Team-Editor, Meldung «kein Vorlagenbezug» nur bei `ohne_vorlage`; Fehler → Vorschau bleibt verbraucht, «Datei erneut wählen …» | umgesetzt, automatisiert geprüft (GU1–GU7) |
| Grenzfälle | G50 (500/501), G50a (Grösse beim Übernehmen, echt), G52d (statisch und dynamisch) | geprüft; nur Testdateien geändert |
| Korrektur | `await importFehlerAnzeigen(antwort)` in `importUebernehmenAktion` | umgesetzt (eine Zeile `app.js`, Anpassung `test_app.py`) |

**Entscheide**

| Nr. | Entscheid |
|---|---|
| E-5d2-1 | F-5d2-1, Variante a: bei ungespeicherten Änderungen Rückfrage «Ungespeicherte Änderungen verwerfen?» mit der Schaltfläche «Änderungen verwerfen und Import fortsetzen»; Abbrechen vorausgewählt, behält die Änderungen und öffnet keinen Dialog; Bestätigen lädt den gespeicherten Stand und öffnet danach den Dialog |
| E-5d2-2 | Nach **jedem** fehlgeschlagenen Übernahmeversuch ist die Vorschau verbraucht: «Importieren» bleibt gesperrt, kein zweiter Versuch mit denselben Daten; neue Vorschau nur über «Datei erneut wählen …» (verbindlich bestätigt) |
| E-5d2-3 | Korrektur einer Race Condition: Die Fehleranzeige wird abgewartet (`await`), damit die Belegt-Sperre bis zu ihrem Abschluss aktiv bleibt. Nachweis durch einen separaten Zeitmesslauf in der echten GUI (Fehleranzeige künstlich um 2 s verzögert): ohne `await` 13 Messungen «frei» vor fertiger Fehleranzeige, mit `await` 0 (14 Messungen gesperrt bis zum Abschluss); jeweils genau 1 Aufruf trotz Mehrfachklicks. Kein zusätzlicher Dauertest (G52h entfällt), der Zeitmesslauf gilt als Nachweis |
| E-5d2-4 | Testbezeichnungen GI1–GI8 (Unteretappe 1) und GU1–GU7 (Unteretappe 2) bleiben bestehen; Zuordnung zu G46–G52g siehe unten |

**Zuordnung der Testfälle (Planung 11.7 → umgesetzte Fälle)**

| Geplant | Fall | Umgesetzt in |
|---|---|---|
| G46 | Import in Team ohne Kopie | GI2 (Vorschau «Neue Teamkopie»), GU1 (Übernahme: Version 1, `ohne_vorlage`, Hinweis in Vorschau, Rückfrage und Ergebnis) |
| G46a | Ersatz einer Kopie mit Vorlagenbezug | GI1 (verlorener Bezug genannt), GU3 (Team 4: danach `herkunft = null`) |
| G47 | Datei aus anderem Team | GI1, GI2 (Häkchen «anderes Team»), GU1 (nur mit Häkchen, Teamnummer = Ziel), GU3 |
| G47a | Abbruch der zusätzlichen Bestätigung | GU2 (fehlendes bzw. zurückgenommenes Häkchen sperrt; direkter Aufruf ohne Wirkung) |
| G48 | Ersatz einer bestehenden Kopie | GI1 (Unterschiede zeichengleich, gleicher Inhalt → nur «ersetzen»), GU3 (drei Bestätigungen bzw. nur «ersetzen», Version aus der Vorschau, Version +1) |
| G49 | ungültige Dateien | **GUI** GI4: kein JSON, kein UTF-8, Formatversion 2, Vorlage-Datei, > 1 MB, Ordner statt Datei (sechs Fälle); **Backend** (`test_import_herkunft`, `test_import_export`, `test_mappings`, ergänzend `test_api`): ungültige Herkunft, unbekanntes Feld, ungültiges Mapping; ergänzend GU5 (ungültiger Inhalt bei der Übernahme). Einzelheiten unten |
| G50 | Grenzen 500/501 | G50 |
| G50a | Randfall Grösse (A2) | G50a |
| G51 | Abbruch (Dialog, Vorschau, Rückfrage) | GI3 (Dialog), GI2/GU2 (Vorschau «Abbrechen»), GU2 (Abschlussrückfrage) |
| G51a | nicht vorhanden / nicht lesbar | GI4 (Ordner statt Datei); `test_api` `TestF2_DateifehlerOhnePfad` (nicht vorhanden, kein Zugriff) |
| G52 | Team-Isolation | GI8 (0 Schreibaufrufe, Datenbank gleich), GU7 (4 Übernahmen je mit Schnappschuss), G52d c) |
| G52a | Versionskonflikt | GU4 |
| G52b | HTML-artige Werte | GI5 |
| G52c | Mehrfachklicks | GI7 (Dialog), GU6 (Übernahme: 30 Klicks → 1 Aufruf) |
| G52d | veränderte Vorschau-Daten | statisch `test_app` (`test_g52d_manipulierte_vorschau_statisch`, `test_5d2_import_uebernahme_abgesichert`); dynamisch GU5 (Python verlangt Bestätigungen neu) und G52d (direkter API-Aufruf, Restrisiko A1 bestätigt) |
| G52e | ungespeicherte Änderungen | GI6 |
| G52f | Fehler ohne Verlust | GU4, GU5 (`validierung`, `bestaetigung`, simulierter Datenbankfehler), G50a |
| G52g | erneute Vorschau | GU4, G50a |

**G49 im Einzelnen (GUI- und Backend-Abdeckung)**

| G49-Prüfung | Abdeckung |
|---|---|
| kein JSON | GUI: GI4 |
| kein UTF-8 | GUI: GI4 |
| Formatversion 2 | GUI: GI4 |
| Vorlage-Datei | GUI: GI4 |
| Datei über 1 MB | GUI: GI4 |
| Ordner statt Datei | GUI: GI4 |
| ungültige Herkunft | Backend: `tests/grundlagen/test_import_herkunft.py` (`test_ungueltige_herkunft`, `test_importiere_prueft_herkunft_ebenfalls`) |
| unbekanntes Feld | Backend: `tests/grundlagen/test_import_herkunft.py` (unbekannte Felder im Kopf und in `herkunft`), `tests/grundlagen/test_import_export.py` |
| ungültiges Mapping | Backend: `tests/dozent/test_mappings.py` (`test_t15_ungueltige_mappings`, auch über `import_uebernehmen`); `tests/dozent/test_api.py` (`test_ungueltige_mapping_daten_strukturiert`, dieselbe Prüfung über `vorlage_speichern`/`pruefen`) |

GI4 deckt die sechs erstgenannten Fälle über die GUI ab. Die drei übrigen Varianten sind nur durch die
Backend-Tests abgedeckt (`test_import_herkunft`, `test_import_export`, `test_mappings`, ergänzend `test_api`);
eine zusätzliche GUI-Testabdeckung wird dafür nicht behauptet. Damit sind alle für G49 vorgesehenen Prüfungen
durch vorhandene Tests abgedeckt; neue Tests wurden nicht angelegt.

**Ergebnisse der Grenzfälle**

| Fall | Ergebnis |
|---|---|
| G50 | genau 500 Zuordnungen: Vorschau «500 Zuordnungen»; 501: «Zu viele Zuordnungen (501, höchstens 500).», keine Vorschau, Meldung ohne Pfad, 0 Schreibaufrufe, Kopie unverändert |
| G50a | echt reproduziert: kompakt geschriebene Datei mit 2000 Übersetzungspaaren, 1'048'363 Bytes (Grenze 1'048'576), von Python neu serialisiert 1'052'395 Bytes; Vorschau und Bestätigungen korrekt, Rückfrage, Übernahme abgelehnt («Vorschau-Daten sind zu gross …», `validierung`), keine Erfolgsmeldung, Kopie unverändert, Vorschau verbraucht, neue Vorschau über «Datei erneut wählen», genau 1 Aufruf, keine zusätzlichen Dateien |
| G52d | statisch: kein Lesen oder Verändern von `vorschau.daten`, Flags nur aus Häkchen, jeder schreibende Aufruf genau einmal in der zuständigen Aktion; dynamisch über die API: a) ohne «anderes Team» abgelehnt, b) veränderter Inhalt ohne «Unterschiede verwerfen» abgelehnt, c) **Restrisiko A1 bestätigt** |

**Automatisierte Tests (je zwei Läufe, Stand nach der `await`-Korrektur)**

| Prüfung | Ergebnis |
|---|---|
| GUI-Selbsttest (G1–G45d, GI1–GI8, GU1–GU7, G50, G50a, G52d) | 73/73 |
| `tests/dozent` gesamt | 166 OK |
| `test_app.py` | 30 OK |
| `test_api.py` | 44 OK |
| Grundlagen | 201 OK |
| Simulator | 38 OK |
| `pip check` | ohne Fehler |

Nebenbedingungen: Originaldateien (SHA-256), `src/common`, Schema 1, `index.html` und `mappings.py` unverändert;
keine produktive Datenbank; nur temporäre Testdatenbanken.

**Manuelle Abnahme:** Unteretappe 1 und 5d-2 gesamt durch den Projektverantwortlichen bestätigt (22.11.2026).

**Verbleibend:** Restrisiko A1 (R-5d2-1) dokumentiert und für diese Projektversion akzeptiert, keine API-Korrektur vorgesehen; Beobachtung R-5d2-6; Commit und Push
von 5d-1, der Dateipfad-Korrektur und 5d-2 benötigen eine separate Freigabe.

---

## 12. Detailplanung 5d-3 – Vorlagen-Import

Stand der Analyse: 22.11.2026, `main` = `91a411f` (AP6 Etappe 5d-1 und 5d-2), 2 Commits vor `origin/main`
(`9f27b7f`), Arbeitsbaum sauber. Kennzeichnung wie oben; **[N]** = im Code nachgewiesen, **[D]** = mit dieser
Planung entschieden (12.12).

**Status:** Detailplanung freigegeben, Entscheide O-5d3-1 bis O-5d3-9 getroffen (12.12). Umsetzung erst nach
separater Freigabe von 5d-3a.

**Status (Nachtrag nach Umsetzung):** 5d-3a und 5d-3b umgesetzt, manuell abgenommen und mit Commit `aecf3fb`
auf `origin/main` gesichert; 5d-3c (Konflikt- und Grenzfälle, nur Tests und Dokumentation) umgesetzt, automatisierte
Tests in zwei Läufen bestanden, noch nicht committet. Ergebnisse und verbleibende Restrisiken in **Kapitel 12.16**.

### 12.1 Ziel und Umfang

Eine JSON-Datei (Format 1, `art: "vorlage"`) wird über die Dozenten-GUI als **neue Vorlage** angelegt oder ersetzt
nach ausdrücklicher Bestätigung eine **bestehende Vorlage mit exakt gleichem Namen**. Ein Name, der sich nur in
Gross-/Kleinschreibung von einer bestehenden Vorlage unterscheidet, sperrt den Import (L2). Kein Umbenennen, keine
Änderung von `daten.name` in JavaScript (O-5d-3). Beim Ersetzen bleibt die Beschreibung erhalten; eine neue
Vorlage aus einer Datei hat keine Beschreibung. Teamkopien bleiben unverändert (E8) und zeigen danach «neue
Vorlagenversion»; die betroffenen Teams werden vor dem Ersetzen angezeigt (L5). Nicht im Umfang: Änderungen an
API, Backend, Format, Schema und `index.html` (L7).

### 12.2 Vorgefundener Code [N]

**Lesen** (`api.import_lesen("vorlage")` → `MappingVerwaltung.import_lesen`):

| Schritt | Verhalten |
|---|---|
| Form | vor dem Dialog: `art = "vorlage"`, kein Zielteam → sonst `eingabe`, kein Dialog |
| Dialog | nativ in Python, Dialogsperre; Abbruch → `daten: null` |
| Prüfung | wie 5d-2 (1 MB, UTF-8, JSON, 500 Zuordnungen, Format, Formatversion, unbekannte Felder, Herkunft, Mapping); `_art_passt`: Teamkopie-Datei → `validierung` «Die Datei enthält eine Teamkopie, erwartet wird eine Vorlage.» |
| Vorschau | `art, name, team_datei (null), ziel_team (null), anzahl, herkunft, daten, dateiname` |
| `namenskonflikt` | Name einer bestehenden Vorlage mit **anderer** Gross-/Kleinschreibung, sonst `null` |
| `bestehend` | nur bei **exakt gleichem** Namen: `{version, teams}` (Teamnummern, deren Kopie auf die Vorlage verweist), sonst `null` |
| `unterschiede` | nur bei `bestehend`: `unterschiede(bisherige Vorlage, Import)` |
| `bestaetigungen` | `["ersetzen"]` bei `bestehend`, sonst `[]` |

`bestehend` und `namenskonflikt` sind nie gleichzeitig gesetzt (D6: keine zwei Vorlagennamen, die sich nur in
Gross/Klein unterscheiden).

**Übernehmen** (`api.import_uebernehmen("vorlage", daten, null, erwartete_version, ersetzen)`):

| Fall | Verhalten |
|---|---|
| allgemein | Grösse als neu serialisierte JSON ≤ 1 MB (A2); erneute vollständige Prüfung inkl. Art; `ziel_team` muss `null` sein |
| neu (`erwartete_version = 0`) | Name inzwischen vorhanden → `bestaetigung` (`grund: ersetzen`); andere Schreibweise → `datenbank` (D6); sonst Version 1, `beschreibung = null` |
| ersetzen (`erwartete_version = n > 0`) | Vorlage fehlt → `datenbank` («existiert nicht (mehr)»); andere Schreibweise → `datenbank`; ohne `ersetzen` → `bestaetigung`; sonst bisherige Beschreibung übernommen, Version in der Transaktion geprüft (`versionskonflikt` bei Abweichung), neue Version n+1 |
| Ergebnis | `{art, name, version}` – **ohne** Liste der betroffenen Teams |
| Teamkopien | nicht berührt (E8); ihr Status lautet danach `neue_version` bzw. `neue_version_inhalt_gleich` («neue Vorlagenversion v{n+1} …») |

**GUI** (`app.js`): Wiederverwendbar sind `aufrufen`, `mitSperre`, `frage`, `meldung`/`fehlerMelden`,
`vergleichZusammenfassung`/`vergleichTabelle` mit `VERGLEICH_IMPORT`, `importHerkunftText`, `anzahlText`,
`teamTitel`, `teamnameVon`, `ladeListen`, `vorlageLaden`, `teamLaden`, `kennzeichen("vorlage")` sowie das Muster
aus 5d-2 (Häkchen nach `bestaetigungen`, Freigabe, verbrauchte Vorschau, «Datei erneut wählen …», `await` der
Fehleranzeige). Teamgebunden und deshalb nicht direkt nutzbar: `importAusTeamAktion`, `importVorschauAnzeigen`,
`IMPORT_BESTAETIGUNG_TEXT`, IDs `im-*`, `zustand.importVorschau`, Hauptbereichszustand `import`. «Neu» ist eine
statische Schaltfläche in `index.html`; eine per JavaScript erzeugte Schaltfläche mit `data-aktion` unterliegt
automatisch der Belegt-Sperre (`sperreSetzen`). Die statischen Tests aus 5d-2 verlangen derzeit **genau einen**
Aufruf von `import_lesen` und `import_uebernehmen` sowie genau ein `vorschau.daten`.

### 12.3 Befunde und Restrisiken

| Nr. | Befund | Bewertung / Massnahme |
|---|---|---|
| A5 | Wie A1: Python bestimmt Name und Bestätigung aus den übergebenen `daten`. Würde `daten.name` in JavaScript verändert, könnte eine **andere** Vorlage angelegt oder – bei gesetztem «ersetzen» und zufällig gleicher Version – ersetzt werden. | Restrisiko gemäss L4/O-5d-13; die GUI liest und verändert `daten` nie (statischer Test); dynamischer Nachweis über die API in G59a (O-5d3-7); **keine API-Änderung** |
| A6 | **Löschen zwischen Prüfung und Transaktion:** Wird die Vorlage beim Ersetzen nach `_schreibweise_pruefen` und vor der Transaktion in `Datenbank.vorlage_speichern` gelöscht, findet die Transaktion keine Zeile und legt die Vorlage **neu** an (Version 1, mit der zuvor gelesenen Beschreibung), statt einen Konflikt zu melden. Dasselbe Zeitfenster besteht bereits beim Speichern im Vorlagen-Editor. | **Bekanntes Restrisiko**, sehr kleines Zeitfenster, kein Verlust bestehender Daten; dokumentiert. **Keine Änderung** an `api.py`, `mappings.py` oder dem Datenbankschema und keine eigenständige technische Korrektur in 5d-3 |
| A7 | K-2 bei Vorlagen: Löschen und Neuanlegen beginnt wieder bei Version 1. Zeigte die Vorschau «X», Version 1, und wurde «X» inzwischen gelöscht und neu angelegt (wieder Version 1), wird die neue Vorlage nach gesetztem Häkchen ersetzt. | sehr selten; dokumentiert (wie R-5d-9); keine Backend-Änderung |
| A8 | Ersetzen mit **gleichem Inhalt** ist im Backend erlaubt und erhöht die Version; betroffene Teams zeigen danach «neue Vorlagenversion … (Inhalt gleich)». | erlaubt (O-5d3-4) mit Hinweis in der Vorschau |
| A9 | Die bisherige Beschreibung ist nicht Teil der Vorschau (nur im möglicherweise veralteten `zustand.vorlagen`). | nicht anzeigen, nur Hinweis «bleibt erhalten» (O-5d3-6) |

### 12.4 GUI-Ablauf [D]

1. **Einstieg** (O-5d3-1): Schaltfläche «Importieren …» (`btn-vorlage-import`, `data-aktion`) wird beim Start
   **per JavaScript genau einmal** in den Kopf der Vorlagenliste neben «Neu» eingefügt; `index.html` bleibt
   unverändert. Immer verfügbar, auch ohne Vorlagen und in jeder Ansicht; Belegt-Sperre wie alle Aktionen.

   **Position und Sichtbarkeit (geprüft an `index.html` und `style.css`) [N]:**
   * *Struktur:* Die Seite ist ein Raster aus Kopfzeile (`header.kopf`), Seitenleiste (`aside.seite`),
     Hauptbereich (`main#hauptbereich`) und Meldungszeile. «Neu» (`#btn-neu`) steht statisch in
     `aside.seite` › erste `section` › `div.abschnitt-kopf` (neben der Überschrift «Vorlagen»). Alle neun
     Ansichten (12.10, G53c) ersetzen **nur den Inhalt von `#hauptbereich`** (`hauptbereichSetzen`); die
     Seitenleiste wird nie ersetzt, `ladeListen` erneuert nur `#vorlagen` und den Tabellenkörper von `#teams`.
     Der Kopf der Vorlagenliste ist deshalb in **jeder** Ansicht im Dokument vorhanden, an derselben Stelle und
     bedienbar.
   * *Einschränkung:* `aside.seite` hat einen eigenen Bildlauf (`overflow-y: auto`). In der Ausgangslage
     (Bildlauf oben) ist der Kopf sichtbar. Scrollt die Lehrperson die Seitenleiste nach unten (viele Vorlagen,
     Teamtabelle, 125 %), verschwindet der Kopf – wie heute «Neu» – aus dem sichtbaren Bereich; er bleibt über
     Zurückscrollen und über die Tabulatortaste erreichbar (der Fokus holt ihn in den sichtbaren Bereich). Ein
     Ansichtswechsel verändert den Bildlauf der Seitenleiste nicht. Ein **dauerhaft** sichtbarer Platz direkt
     neben «Neu» ist mit der bestehenden Struktur ohne Umbau der Seitenleiste nicht möglich (ein
     `position: sticky` des Kopfs wirkt nur innerhalb des Vorlagen-Abschnitts und endet beim Scrollen in die
     Teamtabelle).
   * *Festlegung gemäss O-5d3-1:* Platz im Kopf der Vorlagenliste **unmittelbar nach `#btn-neu`**
     (`el("btn-neu").after(knopf)`, nur sichere DOM-Methoden). `style.css` gruppiert «Neu» und «Importieren …»
     rechts neben der Überschrift (`#btn-neu { margin-left: auto; }`, Abstand zwischen den Schaltflächen);
     sonst keine Layoutänderung. Erreichbarkeit und Bedienbarkeit sind in allen neun Ansichten gegeben; die
     dauerhafte Sichtbarkeit gilt nur bei Bildlauf oben (Einschränkung oben).
   * *Alternative (nicht gewählt, nur nach geändertem Entscheid O-5d3-1):* Platz in der Kopfzeile
     (`header.kopf`) vor «Aktualisieren». Die Kopfzeile scrollt nicht und wird nie ersetzt; die Schaltfläche wäre
     in allen neun Ansichten **dauerhaft sichtbar** und gleich bedienbar, aber optisch nicht bei «Neu». Erzeugung,
     Duplikatschutz, Belegt-Sperre und Tests wären identisch.
   * *Erzeugung und Duplikatschutz:* eigene Funktion, aufgerufen in `start()` nach der bestehenden Sperre
     `if (zustand.bereit) return;` und vor `sperreSetzen()`; sie bricht ab, wenn `#btn-vorlage-import` bereits
     existiert oder `#btn-neu` fehlt. Erneuter Aufruf von `start()` oder der Einfügefunktion erzeugt kein
     Duplikat; ein Neuladen der Seite baut das Dokument aus dem unveränderten `index.html` neu auf und fügt die
     Schaltfläche wieder genau einmal ein.
   * *Belegt-Sperre:* Die Schaltfläche entsteht über `knopf(…)` mit `data-aktion` und unterliegt damit
     `sperreSetzen()`; Klick nur über `mitSperre(…)`.
   * *Verhalten je Ansicht:* gleiche Position und gleicher Ablauf in allen neun Ansichten. Bei ungespeicherten
     Änderungen im Vorlagen-Editor, in einer neuen Vorlage oder im Team-Editor zuerst die Rückfrage (Punkt 2).
     Aus der Zuweisen-Ansicht, der Team-Import-Vorschau und einer laufenden Vorlagen-Import-Vorschau wird ohne
     Rückfrage gewechselt (dort ist nichts gespeichert; O-5c3-1, 11.4 Punkt 11); eine bestehende
     Vorlagen-Import-Vorschau wird dabei verworfen. Während der modale Rückfrage-Dialog offen ist, ist die ganze
     Oberfläche blockiert (gewollt).
2. **Ungespeicherte Änderungen** (O-5d3-2) in jedem Editor (Vorlage, neue Vorlage, Teamkopie): Rückfrage
   «Ungespeicherte Änderungen verwerfen?» mit «Änderungen verwerfen und Import fortsetzen», Abbrechen
   vorausgewählt. Abbrechen → «Import abgebrochen – die Änderungen bleiben erhalten.», kein Dialog. Bestätigen →
   gespeicherten Stand laden (`vorlageLaden` bzw. `teamLaden`; neue Vorlage → Platzhalter), danach Dialog.
3. **Dateiwahl**: Meldung «Importdatei für eine Vorlage wählen …», `aufrufen("import_lesen", "vorlage")`.
   Fehler → `fehlerMelden`, keine Vorschau; `null` → «Import abgebrochen – es wurde nichts geändert. (Dialog
   abgebrochen oder nicht verfügbar.)»
4. **Vorschau**: Hauptbereichszustand `vorlage_import`, Schritt `vorschau`, Kennzeichen VORLAGE, Titel «Vorlage
   importieren»; Fälle und Inhalt in 12.5 und 12.6.
5. **Häkchen** genau nach `vorschau.bestaetigungen`, eigener Text «Ersetzen der Vorlage bestätigen»
   (`VORLAGE_IMPORT_BESTAETIGUNG_TEXT`); Statuszeile wie 5d-2.
6. **Abschlussrückfrage** (`frage`, Abbrechen vorausgewählt): «Datei «x.json» als Vorlage «Name» importieren?».
   Zusatz neu: «Es wird eine neue Vorlage angelegt (Version 1, ohne Beschreibung).» – ersetzen: «Die Vorlage «Name»
   (Version n) wird vollständig ersetzt; die Beschreibung bleibt erhalten. Betroffen: Team 1, Team 3 – deren
   Teamkopien bleiben unverändert und zeigen danach «neue Vorlagenversion».» bzw. «Die Vorlage wird von keinem
   Team verwendet.» (L5).
7. **Übernehmen**: genau ein `aufrufen("import_uebernehmen", "vorlage", vorschau.daten, null, erwarteteVersion,
   ersetzen)`; `erwarteteVersion = bestehend ? bestehend.version : 0`; `ersetzen` nur, wenn verlangt **und**
   gesetzt; `vorschau.daten` unverändert (L4).
8. **Erfolg**: `ladeListen()`, `vorlageLaden(d.name)` (Vorlagen-Editor), Meldung – neu: «Datei «x.json» als neue
   Vorlage «Name» importiert (Version 1, ohne Beschreibung).»; ersetzt: «Vorlage «Name» aus «x.json» ersetzt
   (Version n+1); die Beschreibung bleibt erhalten.» und bei betroffenen Teams «Die Kopien von Team … bleiben
   unverändert und zeigen nun «neue Vorlagenversion».» (Teams aus der frisch geladenen Vorlage, nicht aus der
   Vorschau).
9. **Fehler**: wie E-5d2-2/E-5d2-3 – Vorschau nach jedem Fehler verbraucht, bleibt zur Information sichtbar,
   «Importieren» gesperrt; «Import fehlgeschlagen: ‹Fehlertext›» mit Hinweis je Fehlerart; «Datei erneut wählen …»
   erstellt über den Dateidialog eine neue Vorschau; Belegt-Sperre bis zum Abschluss der Fehleranzeige (`await`).

### 12.5 Zustandsmodell [D]

| Fall | Bedingung (nur Vorschau-Felder) | Anzeige | Häkchen | «Importieren» | Aufruf |
|---|---|---|---|---|---|
| **N – neu** | `namenskonflikt === null` und `bestehend === null` | «Wird als neue Vorlage angelegt (Version 1, ohne Beschreibung).» | keines («Keine zusätzliche Bestätigung nötig.») | sofort frei | `…, null, 0, false` |
| **E – ersetzen** | `namenskonflikt === null` und `bestehend !== null` | Version, Unterschiede, betroffene Teams, Hinweise E8 und Beschreibung | «Ersetzen der Vorlage bestätigen» | erst mit Häkchen | `…, null, bestehend.version, true` |
| **K – Namenskonflikt** | `namenskonflikt !== null` (hat **Vorrang**) | hervorgehoben: «Es gibt bereits die Vorlage «‹namenskonflikt›». Vorlagennamen werden ohne Unterscheidung von Gross-/Kleinschreibung verglichen. Ein Import unter dem Namen «‹name›» ist nicht möglich; die Datei wird nicht umbenannt.» | keines | **nicht vorhanden** | keiner, nur «Abbrechen» |
| **V – verbraucht** | nach jedem Fehler der Übernahme | Fehlerkasten, Statuszeile «✗ Diese Vorschau ist nach dem Fehler nicht mehr verwendbar – bitte die Datei erneut wählen.» | unverändert | gesperrt | keiner; «Datei erneut wählen …» |

Zustand: `zustand.vorlageImport = { vorschau, verbraucht, zurueck }` (`zurueck` = vorherige Auswahl für
«Abbrechen», O-5d3-5); die Vorschau-Antwort wird nie verändert. `hauptbereichSetzen` räumt `zustand.vorlageImport`
beim Verlassen des Zustands `vorlage_import` auf (nichts gespeichert).

### 12.6 Vorschau und Unterschiede [D]

* Angaben: Datei (nur Name), Name des Mappings, Anzahl Zuordnungen, Herkunft der Datei (`importHerkunftText`,
  nur Information), Ziel («Neue Vorlage» / «Bestehende Vorlage Version n wird ersetzt» / «Import nicht möglich –
  Namenskonflikt»).
* Fall E: «Unterschiede «Bisher» ↔ «Import»» mit `vergleichZusammenfassung`/`vergleichTabelle(u, VERGLEICH_IMPORT)`;
  bei gleichem Inhalt «Inhalt gleich wie die bisherige Vorlage – Ersetzen erhöht trotzdem die Version.»
  (O-5d3-4); Abschnitt «Betroffene Teams» aus `bestehend.teams` mit `teamTitel` bzw. «Die Vorlage wird von keinem
  Team verwendet.» (L5); Hinweise «Die Teamkopien dieser Teams bleiben unverändert und zeigen danach «neue
  Vorlagenversion».» (E8) und «Die bisherige Beschreibung bleibt erhalten.» (O-5d3-6, ohne Inhalt).
* Fall N: «Neue Vorlage – es gibt nichts zu vergleichen.»
* Immer: «Übernommen wird der angezeigte Inhalt; spätere Änderungen an der Datei wirken nicht.» und «Vorschau – es
  wurde noch nichts gespeichert.»
* Name nur als Text (kein Eingabefeld); `daten` wird nie gelesen oder gesetzt; nur `createElement`/`textContent`.

### 12.7 Versionsschutz und Fehlerbehandlung

| Fall | Quelle | Verhalten in der GUI |
|---|---|---|
| Dialog abgebrochen | `null` | Hinweis, nichts geändert |
| nicht lesbar / zu gross / kein UTF-8 / kein JSON | `datei` | Meldung mit Dateiname, keine Vorschau |
| ungültiges Format, Formatversion, Herkunft, Felder, Mapping, > 500 | `validierung` + `fehlerliste` | Meldung und Liste, keine Vorschau |
| Teamkopie-Datei | `validierung` («… erwartet wird eine Vorlage.») | Meldung, keine Vorschau |
| Vorlage nach der Vorschau geändert | `versionskonflikt` | Vorschau verbraucht; Hinweis «Die Vorlage wurde seit der Vorschau geändert. Es wurde nichts gespeichert. Bitte die Datei erneut wählen, um eine neue Vorschau zu erstellen.» |
| nach der Vorschau angelegt (Fall N) | `bestaetigung` (`grund: ersetzen`) | verbraucht; Hinweis «Inzwischen gibt es eine Vorlage mit diesem Namen …»; neue Vorschau zeigt Fall E |
| nach der Vorschau gelöscht (Fall E) | `datenbank` («existiert nicht (mehr)») | verbraucht; neue Vorschau zeigt Fall N (Zeitfenster A6 siehe 12.3) |
| andere Schreibweise inzwischen angelegt | `datenbank` (D6) | verbraucht; neue Vorschau zeigt Fall K |
| Übernahme zu gross (A2) | `validierung` | verbraucht, nichts gespeichert |
| Datenbank-/unerwarteter Fehler, `dialog_offen` | wie bisher | Meldung ohne Details |

Nach jedem Fehler `ladeListen()` (Seitenleiste aktuell, Hauptbereich bleibt die Vorschau); Python speichert in
keinem Fehlerfall (eine Transaktion, R6).

### 12.8 Abbruch in jedem Schritt

| Schritt | Abbruch | Ergebnis |
|---|---|---|
| Rückfrage ungespeicherte Änderungen | Abbrechen/Esc | Änderungen bleiben, kein Dialog |
| Dateidialog | Abbrechen | `null`, Meldung; Ansicht bleibt (nach bestätigtem Verwerfen: gespeicherter Stand) |
| Vorschau | «Abbrechen» | zurück zur vorherigen Auswahl (Vorlage bzw. Team neu laden, sonst Platzhalter; O-5d3-5), «Import abgebrochen – es wurde nichts geändert.» |
| Häkchen nicht gesetzt | – | «Importieren» gesperrt, auch bei direktem Aufruf der Aktion |
| Abschlussrückfrage | Abbrechen/Esc | «Import abgebrochen – es wurde nichts gespeichert; die Vorschau bleibt.», Vorschau **nicht** verbraucht |
| Vorschau verlassen (Seitenleiste, «Neu», «Aktualisieren») | ohne Rückfrage | `zustand.vorlageImport = null`, nichts gespeichert |

### 12.9 Teamkopien und Team-Isolation

Die GUI ruft ausschliesslich `import_uebernehmen("vorlage", …)` auf; dieses schreibt nur `mapping_vorlagen` und
`vorlage_eintraege`. Selbsttest: Schnappschuss aller zehn Teams (`team_mappings`, `team_eintraege`) und aller
**übrigen** Vorlagen vor/nach jedem Fall. Erwartet: Teamkopien zeilengleich – auch die der betroffenen Teams;
deren Status danach `neue_version`/`neue_version_inhalt_gleich` mit `vorlage_version_aktuell = n+1`; nicht
betroffene Teams mit unverändertem Status; `vorlage_id`/`vorlage_version` aller Kopien unverändert; Beschreibung
gleich (Fall E) bzw. `null` (Fall N).

### 12.10 Testkonzept G53–G59a

Testdaten des Selbsttests: «Licht EG» v2 (Teams 1–4), «Gleich» v2 mit Beschreibung «nur Beschreibung» (Team 9),
Vorlage mit HTML-artigem Namen (Team 10), «Wird gelöscht» (kein Team). Importdateien nur im temporären Ordner;
Dialog-Ersatz über `_dateidialog`.

| Nr. | Fall | Erwartung | Unteretappe |
|---|---|---|---|
| G53 | neue Vorlage («Neu Import») | Vorschau N, kein Häkchen, Rückfrage; danach Version 1, Beschreibung `null`, in der Liste, Editor geöffnet, Meldung; keine Teamänderung | a (Vorschau), b (Übernahme) |
| G53a | ungespeicherte Änderungen | Vorlagen-Editor, neue Vorlage und Team-Editor: Abbrechen → Änderungen bleiben, kein Dialog; Bestätigen → gespeicherter Stand, dann Dialog | a |
| G53b | HTML-artige Werte | Dateiname, Mapping-Name, Teamname und Fehlertexte nur als Text | a |
| G53c | Schaltfläche per JavaScript (Position und Sichtbarkeit gemäss 12.4 Punkt 1) | in **jeder** der neun Ansichten (keine Auswahl, leere Vorlagenliste, Vorlagen-Editor, neue Vorlage, Team-Editor, Team ohne Kopie, Zuweisen, Team-Import-Vorschau, Vorlagen-Import-Vorschau): `#btn-vorlage-import` genau **einmal** im Dokument; Elternelement ist der `div.abschnitt-kopf` der Vorlagenliste in `aside.seite`, direkt vorheriges Element `#btn-neu`; nicht verborgen und dargestellt; im Ruhezustand nicht gesperrt; bei Bildlauf oben in der Seitenleiste sichtbar (Rechteck innerhalb von `aside.seite` und des Fensters), nach heruntergescrollter Seitenleiste über `scrollIntoView` bzw. Fokus wieder sichtbar; Klick startet den Ablauf (Dialog-Ersatz `null` → Meldung «Import abgebrochen …», bei ungespeicherten Änderungen zuerst die Rückfrage). **Keine Duplikate:** nach erneutem Aufruf von `start()` und der Einfügefunktion sowie nach Neuladen der Seite weiterhin genau eine Schaltfläche. **Belegt-Sperre:** während einer laufenden Aktion (verzögerter Dialog-Ersatz) `disabled`, danach wieder frei; Mehrfachklicks während der Sperre ohne Wirkung. `index.html` unverändert (SHA-256 vor/nach) | a |
| G54 | Ersetzen «Licht EG» (Teams 1–4) | Vorschau E: Unterschiede zeichengleich mit `vorschau.unterschiede`, Teamliste = `bestehend.teams` (mit Namen); ohne Häkchen gesperrt, kein Aufruf; mit Häkchen und OK: Version +1, Beschreibung gleich, Teamkopien zeilengleich, Status «neue Vorlagenversion», Meldung nennt die Teams | a, b |
| G54a | Ersetzen ohne Teams («Wird gelöscht») | «von keinem Team verwendet»; sonst wie G54 | b |
| G54b | Ersetzen mit gleichem Inhalt («Gleich», Team 9) | Hinweis «Inhalt gleich …», Version +1, Beschreibung «nur Beschreibung» bleibt, Team 9 «… (Inhalt gleich)» | b |
| G55 | Namenskonflikt (Datei «licht eg») | Vorschau K: Hinweis mit «Licht EG», kein Häkchen, **keine** Schaltfläche «Importieren», 0 Aufrufe `import_uebernehmen`, nichts geändert | a |
| G56 | Teamkopie-Datei als Vorlage | Meldung «… erwartet wird eine Vorlage.», keine Vorschau, 0 Schreibaufrufe; ergänzend kein JSON, Formatversion 2, > 1 MB (übrige Varianten durch die Backend-Tests wie bei G49) | a |
| G57 | Versionskonflikt (Vorlage nach der Vorschau gespeichert) | `versionskonflikt`, Fremdstand bleibt, Vorschau verbraucht; «Datei erneut wählen» liefert neue Vorschau mit neuer Version | b |
| G57a | nach der Vorschau angelegt (Fall N → `bestaetigung`) | nichts gespeichert, verbraucht, neue Vorschau zeigt E | c |
| G57b | nach der Vorschau gelöscht (Fall E → `datenbank`) | nichts gespeichert, verbraucht, neue Vorschau zeigt N; Zeitfenster A6 wird nicht nachgestellt, nur dokumentiert | c |
| G58 | Abbruch | Dialog, Vorschau «Abbrechen» (zurück zur vorherigen Auswahl), Abschlussrückfrage (Vorschau bleibt nutzbar), Esc → je nichts geändert | a, b |
| G58a | Mehrfachklicks | je genau ein `import_lesen` bzw. `import_uebernehmen` (30 Klicks) | a, b |
| G59 | Isolation | in allen Fällen alle Teams und übrigen Vorlagen zeilengleich | a–c |
| G59a | veränderte Vorschau-Daten (A5) | statisch: kein Lesen/Schreiben von `vorschau.daten`; dynamisch nur über die API (nicht über die GUI): veränderter Name legt eine andere Vorlage an → Restrisiko A5 bestätigt und dokumentiert; keine API-Änderung (O-5d3-7) | c |

**Statisch (`test_app.py`):** `import_lesen` genau zweimal (`"team", team` in `importAusTeamAktion`, `"vorlage"` in
der Einstiegsfunktion des Vorlagen-Imports); `import_uebernehmen` genau zweimal, je in der eigenen
Übernahme-Aktion nach `await frage(`; `vorschau.daten` genau zweimal, nur als Argument; L4-Regex auch über die
neuen Funktionen; `ziel_team` beim Vorlagen-Import fest `null`; Version nur aus `vorschau.bestehend`; `ersetzen`
nur über `gesetzt("ersetzen")`; Fall K ohne Schaltfläche «Importieren»; `VORLAGE_IMPORT_BESTAETIGUNG_TEXT` nur mit
`ersetzen`; `await` der Fehleranzeige; kein Pfad. Zur JavaScript-Schaltfläche (12.4 Punkt 1): die ID
`btn-vorlage-import` wird genau an **einer** Stelle erzeugt, in einer eigenen Einfügefunktion; diese prüft vor
dem Einfügen auf eine vorhandene `#btn-vorlage-import` und auf `#btn-neu`; eingefügt wird mit
`el("btn-neu").after(…)` (keine verbotenen Muster); erzeugt über `knopf(…)` mit `data-aktion` (Belegt-Sperre),
Klick über `mitSperre(…)`; die Einfügefunktion wird genau einmal und nur in `start()` aufgerufen, nach
`if (zustand.bereit) return;` und vor `sperreSetzen()`; `style.css` enthält die Gruppierungsregel für
`#btn-neu`; `index.html` enthält weiterhin weder `btn-vorlage-import` noch eine Import-Schaltfläche. S12
unverändert (keine neuen API-Namen). Die
Zählprüfungen aus 5d-2 werden präzisiert («genau zwei, je in ihrer Funktion»), alle übrigen Prüfungen der
5d-2-Funktionen bleiben bestehen.

**Regression:** G1–G52d, GI1–GI8, GU1–GU7, Backend-Tests – je zwei Läufe.

### 12.11 Unteretappen [D]

Erlaubte Dateien jeweils: `src/web/app.js`, `src/web/style.css`, `tests/dozent/test_app.py`,
`tests/dozent/gui_selbsttest.py`. Ausgeschlossen: `src/web/index.html` (O-5d3-1), `src/dozent/*` (auch `api.py`,
`mappings.py`), `src/common/*`, Schema, `original/*`, übrige Tests.

| Unteretappe | Ziel und Umfang | Konkrete Änderungen | Automatisierte Tests | Manuelle Abnahme | Risiko | Freigabepunkt |
|---|---|---|---|---|---|---|
| **5d-3a – Einstieg und Vorschau** (nur lesend) | Datei wählen, Vorschau mit Fällen N, E, K | `app.js`: Einfügefunktion für die Schaltfläche (einmalig, unmittelbar nach `#btn-neu` im Kopf der Vorlagenliste, Aufruf nur in `start()`, Duplikatschutz; 12.4 Punkt 1); Einstieg mit Rückfrage und `import_lesen`; Vorschau (Fälle, Unterschiede, betroffene Teams, Häkchen, Freigabe); «Abbrechen» zur vorherigen Auswahl; Zustand `vorlage_import` in `hauptbereichSetzen`. `style.css`: Gruppierung «Neu»/«Importieren …» (`#btn-neu { margin-left: auto; }`, Abstand), Hervorhebung Namenskonflikt, Teamliste. «Importieren» noch ohne Übernahme (Hinweis «folgt in 5d-3b») | statisch (u. a. `import_lesen` zweimal, L4, kein `import_uebernehmen` in den neuen Funktionen, Schaltfläche: eine Erzeugungsstelle, Duplikatschutz, Aufruf nur in `start()`, `data-aktion`, `index.html` ohne Import-Schaltfläche); GUI: G53 (Vorschau), G53a, G53b, **G53c** (neun Ansichten, Position nach «Neu», keine Duplikate, Belegt-Sperre, Bildlauf der Seitenleiste), G54 (Vorschau), G55, G56, G58 (Dialog, Vorschau), G58a (Dialog), G59 (0 Schreibaufrufe) | echter Öffnen-Dialog; drei Fälle; Rückfrage; Schaltfläche neben «Neu» in allen neun Ansichten, auch nach Scrollen der Seitenleiste und per Tabulator; Lesbarkeit bei 125 % | gering (nur lesend) | Abnahme 5d-3a vor 5d-3b |
| **5d-3b – Übernahme und Ergebnis** | Abschlussrückfrage, genau ein `import_uebernehmen`, Ergebnis, Fehler, verbrauchte Vorschau | `app.js`: Übernahme-Aktion, Fehleranzeige mit `await`, «Datei erneut wählen …», Erfolgsmeldungen; `test_app.py`: Zählprüfungen auf zwei Aufrufe präzisiert | G53, G54, G54a, G54b (Übernahme), G57, G58 (Rückfrage), G58a (Übernahme), G59; dynamisch: übergebene Daten = Dateiinhalt | neue Vorlage; Ersetzen einer verwendeten Vorlage (Teamliste, danach «neue Vorlagenversion», Beschreibung bleibt); Konflikt mit zwei Fenstern | mittel (schreibt Vorlagen; Teamkopien unverändert) | Abnahme 5d-3b vor 5d-3c |
| **5d-3c – Konflikt- und Grenzfälle, Dokumentation** | Randfälle absichern, Ergebnis dokumentieren | nur `gui_selbsttest.py`/`test_app.py` (G57a, G57b, G59a, ggf. 500/501 für Vorlagen); Nachtrag in Kapitel 12; Fehlerbehebungen nur nach separater Freigabe | G57a, G57b, G59a; Gesamtlauf je zweimal | – | gering | Abnahme 5d-3 gesamt; separater Commit-Entscheid |

Geschätzter Umfang: `app.js` etwa +280 Zeilen (rund 2150); keine Aufteilung in mehrere Dateien ohne Freigabe.

### 12.12 Entscheide O-5d3-1 bis O-5d3-9 [D]

Entschieden durch den Projektverantwortlichen am 22.11.2026.

| Nr. | Frage | Entscheid |
|---|---|---|
| O-5d3-1 | Einstieg «Importieren …» neben «Neu» bei unverändertem `index.html` | **entschieden: Variante a** – Schaltfläche per JavaScript neben «Neu» einfügen; `index.html` bleibt unverändert; Absicherung durch G53c |
| O-5d3-2 | Rückfrage bei ungespeicherten Änderungen | **entschieden: ja** – in jedem Editor (Vorlage, neue Vorlage, Teamkopie), wie E-5d2-1 |
| O-5d3-3 | Code-Struktur | **entschieden: Variante a** – eigene Funktionen für den Vorlagen-Import; die Team-Import-Funktionen aus 5d-2 bleiben unverändert |
| O-5d3-4 | Ersetzen mit gleichem Inhalt (A8) | **entschieden: erlaubt** – die Version wird trotzdem erhöht (Hinweis in der Vorschau) |
| O-5d3-5 | Ziel von «Abbrechen» in der Vorschau | **entschieden:** zurück zur vorherigen Auswahl |
| O-5d3-6 | Bisherige Beschreibung in der Vorschau (A9) | **entschieden: nein** – nur der Hinweis, dass sie erhalten bleibt |
| O-5d3-7 | Dynamischer Nachweis A5 | **entschieden: ja** – G59a, ohne API-Änderung |
| O-5d3-8 | Unterteilung | **entschieden:** drei Unteretappen 5d-3a, 5d-3b, 5d-3c |
| O-5d3-9 | Ablage der Detailplanung | **entschieden:** als Kapitel 12 in `AP6_5d_planung.md` (dieses Kapitel) |

Ergänzend festgelegt: A6 wird als bekanntes Restrisiko dokumentiert – keine Änderung an `api.py`, `mappings.py`
oder dem Datenbankschema und keine eigenständige technische Korrektur.

Bereits entschieden und unverändert: O-5d-3 (kein Umbenennen), O-5d-8, O-5d-9, O-5d-10, O-5d-13, O-5d-14 sowie L2
und L5; Ergebnisansicht nach Erfolg gemäss Kapitel 3.C (Vorlagen-Editor der importierten Vorlage).

### 12.13 Manuelle Abnahme (echte GUI, Test-Datenbank)

1. Vorlage exportieren (5d-1), Namen in der Datei ändern, importieren → Fall N, danach Version 1 ohne Beschreibung.
2. Exportierte Vorlage unverändert wieder importieren → Fall E mit «Inhalt gleich» und betroffenen Teams; mit
   Häkchen → Version +1, Beschreibung bleibt, betroffene Teams «neue Vorlagenversion», Teamkopien unverändert.
3. Geänderte Datei einer verwendeten Vorlage → Unterschiede «Bisher ↔ Import», Teamliste in Vorschau und Rückfrage.
4. Datei mit anderer Gross-/Kleinschreibung des Namens → Import gesperrt, keine Schaltfläche.
5. Teamkopie-Datei, kaputtes JSON, > 1 MB → verständliche Meldungen ohne Pfad.
6. Abbruch in jedem Schritt (Dialog, Vorschau, Rückfrage, Esc).
7. Ungespeicherte Änderungen im Vorlagen- und im Team-Editor → Rückfrage.
8. Versionskonflikt mit zwei Fenstern (Vorschau in A, Speichern in B, Importieren in A).
9. Schaltfläche «Importieren …» genau einmal unmittelbar rechts neben «Neu» im Kopf der Vorlagenliste; in allen
   neun Ansichten (12.10, G53c) an derselben Stelle erreichbar und bedienbar; nach Herunterscrollen der
   Seitenleiste über Zurückscrollen bzw. Tabulator wieder sichtbar (Einschränkung 12.4 Punkt 1); nach «Aktualisieren»
   und nach Neustart der Anwendung weiterhin nur einmal vorhanden; während laufender Aktionen gesperrt.
10. Tastatur; Lesbarkeit bei 125 %, maximiert.

### 12.14 Risiken

| Nr. | Risiko | Massnahme |
|---|---|---|
| R-5d3-1 | Ersetzen einer viel verwendeten Vorlage ändert den Status vieler Teams | Teamliste in Vorschau, Rückfrage und Ergebnis (L5); G54 |
| R-5d3-2 | Anpassung der 5d-2-Zählprüfungen schwächt den Schutz | präzisieren («genau zwei, je in ihrer Funktion»); alle übrigen 5d-2-Prüfungen bleiben |
| R-5d3-3 | Gleiche IDs oder Zustände wie beim Team-Import | eigene IDs `vi-…`, Zustand `vorlage_import`, `zustand.vorlageImport` |
| R-5d3-4 | A5 – veränderte Vorschau-Daten | dokumentiert (12.3); statischer Test; G59a; keine API-Änderung |
| R-5d3-5 | **A6 – Löschen zwischen Prüfung und Transaktion** legt die Vorlage neu an statt einen Konflikt zu melden | bekanntes Restrisiko (12.3); keine Änderung an `api.py`, `mappings.py` oder Schema; keine eigenständige Korrektur; G57b prüft nur den regulären Fall «vor der Übernahme gelöscht» |
| R-5d3-6 | A7 – Löschen und Neuanlegen mit gleicher Version | dokumentiert (12.3, wie R-5d-9) |
| R-5d3-7 | JavaScript-Schaltfläche: doppelt eingefügt, fehlt in einer Ansicht, umgeht die Belegt-Sperre oder ist nach Scrollen der Seitenleiste nicht sichtbar | einmaliges Einfügen mit Prüfung auf vorhandene ID, `data-aktion`; Platz unmittelbar nach «Neu» in der nie ersetzten Seitenleiste; Einschränkung beim Bildlauf dokumentiert, Alternative Kopfzeile beschrieben (12.4 Punkt 1); G53c und statischer Test; `index.html` unverändert (SHA-256) |
| R-5d3-8 | `app.js` wächst | eigener, gegliederter Abschnitt «Vorlagen-Import (5d-3)» |
| R-5d3-9 | Prüfzeit grosser Dateien (R-5d2-6) | Belegt-Sperre und Meldung wie bisher |

### 12.15 Betroffene Dateien und Funktionen

| Datei | Änderung |
|---|---|
| `src/web/app.js` | neu: Einfügen der Schaltfläche (in `start()` aufgerufen, einmalig), Einstieg, Vorschau, Bestätigung lesen, Freigabe, Abbrechen, Übernahme, Fehleranzeige, `VORLAGE_IMPORT_BESTAETIGUNG_TEXT`; angepasst: `zustand` (Feld `vorlageImport`), `hauptbereichSetzen` (Zustand `vorlage_import` aufräumen), Kopfkommentar |
| `src/web/style.css` | Gruppierung «Neu»/«Importieren …» im Kopf der Vorlagenliste, Hervorhebung Namenskonflikt, Liste der betroffenen Teams |
| `tests/dozent/test_app.py` | neue statische Tests; präzisierte Zählprüfungen aus 5d-2 |
| `tests/dozent/gui_selbsttest.py` | G53–G59a, Helfer für Start und Vorschauprüfung (Dialog-Ersatz wie 5d-2) |
| `docs/arbeitspakete/AP6_5d_planung.md` | dieses Kapitel; Nachtrag nach 5d-3c |

Unverändert: `src/web/index.html`, `src/dozent/*`, `src/common/*`, Schema 1, `original/*`.

### 12.16 Umsetzung und Ergebnisse (Nachtrag)

**Unteretappen**

| Unteretappe | Inhalt | Ergebnis |
|---|---|---|
| 5d-3a – Einstieg und Vorschau | Schaltfläche «Importieren …» einmalig neben «Neu»; Rückfrage bei ungespeicherten Änderungen in allen drei Editoren; `import_lesen("vorlage")`; Vorschau für die Fälle N, E und K; «Abbrechen» zur vorherigen Auswahl | umgesetzt, automatisiert geprüft (G53, G53a, G53b, G53c, G54, G55, G56, G58, G58a, G59), manuell abgenommen |
| 5d-3b – Übernahme und Ergebnis | Abschlussrückfrage; genau ein `import_uebernehmen` mit `vorschau.daten` unverändert, Version aus der Vorschau (neu 0), «ersetzen» nur aus dem Häkchen; Erfolg → Vorlagen-Editor; Fehler → Vorschau verbraucht, «Datei erneut wählen …» | umgesetzt, automatisiert geprüft (G53, G54, G54a, G54b, G57, G58, G58a, G59), manuell abgenommen; Commit `aecf3fb` (5d-3a und 5d-3b) |
| 5d-3c – Konflikt- und Grenzfälle | nur `tests/dozent/gui_selbsttest.py`, `tests/dozent/test_app.py` und diese Datei; kein Produktivcode geändert | G57a, G57b, G59a (statisch und dynamisch), G56a (500/501), G59; alle bestanden |

**Ergebnisse 5d-3c**

| Fall | Ergebnis |
|---|---|
| G57a – nach der Vorschau angelegt | Vorschau Fall N; danach legt ein zweites Fenster eine Vorlage mit demselben Namen an (Version 1, anderer Inhalt, mit Beschreibung). Übernahme mit `["vorlage", Dateiinhalt, null, 0, false]` → Python antwortet `bestaetigung` mit `grund: ersetzen` («… existiert bereits …»); die angelegte Vorlage bleibt unverändert; Vorschau verbraucht (gesperrt, auch nach neuem Häkchen und bei direktem Aufruf kein zweiter Aufruf). Die Fehleranzeige wurde künstlich um 1 s verlängert: 10 Messungen mit aktiver Belegt-Sperre vor der Anzeige, 0 Messungen frei vor der Anzeige (beide Läufe). «Datei erneut wählen …» → neue Vorschau Fall E mit Version 1 |
| G57b – nach der Vorschau gelöscht | Vorschau Fall E einer Vorlage ohne Teams; danach löscht ein zweites Fenster die Vorlage. Übernahme mit Version aus der Vorschau und «ersetzen» → Python antwortet `datenbank` («existiert nicht (mehr)»); nichts gespeichert, die Vorlage wurde **nicht** wieder angelegt; Vorschau verbraucht; «Datei erneut wählen …» → neue Vorschau Fall N. Das Zeitfenster A6 (Löschen zwischen Schreibweise-Prüfung und Transaktion) wurde ausdrücklich **nicht** nachgestellt |
| G59a – statisch (`test_app.py`) | in allen Funktionen des Vorlagen-Imports genau ein `vorschau.daten`, als Argument von `import_uebernehmen`; kein Lesen von Feldern oder Indizes des Dateiinhalts, keine Zuweisung, kein Aliasieren, Entpacken, Kopieren oder Serialisieren; die Vorschau-Antwort wird nur als Ganzes gespeichert; keine neuen API-Namen |
| G59a – dynamisch, direkter API-Aufruf (nicht über die GUI) | Vorschau von «Quelle G59a» (Version 1), Name in den Daten verändert: a) wie die GUI im Fall E (Version 1, «ersetzen») mit unbekanntem Namen → abgelehnt (`datenbank`); b) mit Version 0 → Python legt «Anders G59a» als **neue** Vorlage an (Inhalt der Quelle); c) mit dem Namen der bestehenden Vorlage «Ziel G59a», die zufällig dieselbe Version hat, und «ersetzen» → Python **ersetzt** «Ziel G59a» (Version 2, Inhalt der Quelle, Beschreibung bleibt). «Quelle G59a» bleibt jeweils unverändert. **Restrisiko A5 damit bestätigt**, nicht behoben |
| G56a – 500/501 bei bestehender Vorlage | Lücke geschlossen: bisher war die Ablehnung von 501 Zuordnungen nur ohne bestehende Vorlage geprüft (`test_mappings`, `test_api`). Ergebnis: 501 beim Lesen abgelehnt («Zu viele Zuordnungen (501, höchstens 500).», keine Vorschau, ohne Pfad); 501 beim Übernehmen über die API (Ersatz mit Version und «ersetzen») abgelehnt (`validierung`); die bestehende Vorlage bleibt jeweils unverändert; 500: Vorschau «500 Zuordnungen», Übernahme ersetzt die Vorlage (Version 2 → 3) |
| G59 – Isolation 5d-3c | 8 Versuche bzw. Übernahmen (G57a, G57b, G59a a–c, G56a 501 beim Lesen, 501 beim Übernehmen, 500) je mit Schnappschuss: alle zehn Teamkopien zeilengleich, alle übrigen Vorlagen zeilengleich, Status aller Teams unverändert (in diesen Fällen ist kein Team betroffen) |

**Isolation 5d-3a bis 5d-3c**

| Unteretappe | Nachweis |
|---|---|
| 5d-3a | Schreibschutz auf allen schreibenden API-Methoden: 0 schreibende Aufrufe; Datenbank, alle Teams und alle Vorlagen zeilengleich |
| 5d-3b | 6 Übernahmen bzw. Versuche (G53, G54b, G54, G54a, G57, G58a) je mit Schnappschuss: Teamkopien und übrige Vorlagen zeilengleich. Mit 5d-3c ergänzt: Statusvergleich aller Teams in jeder Isolationsprüfung – betroffene Teams zeigen danach «neue Vorlagenversion» der neuen Version, nicht betroffene Teams unveränderten Status |
| 5d-3c | siehe G59 oben |

**Automatisierte Tests (je zwei Läufe, temporäre Datenbanken und Dateien)**

| Prüfung | Ergebnis |
|---|---|
| GUI-Selbsttest (alle Fälle bis 5d-3c) | 96/96 |
| `tests/dozent` gesamt | 169 OK |
| `test_app.py` | 33 OK |
| `test_api.py` | 44 OK |
| Grundlagen | 201 OK |
| Simulator | 38 OK |
| `pip check` | ohne Fehler |

Nebenbedingungen: Originaldateien (SHA-256), `src/web/*`, `src/dozent/*`, `src/common/*` und Schema 1 in 5d-3c
unverändert; keine produktive Datenbank.

**Ergänzung nach der Abnahmeprüfung von G59 (betroffene Teams)**

Die Nachprüfung ergab: In den acht G59-Versuchen von 5d-3c ist kein Team der jeweiligen Vorlage zugeordnet; betroffene
Teams werden in G54b und G54 (5d-3b) geprüft. Zwei Lücken wurden geschlossen (nur `tests/dozent/gui_selbsttest.py`):

| Ergänzung | Umsetzung | Ergebnis |
|---|---|---|
| A – Teamtabelle in der GUI | in `vu_ersetzen` nach jeder erfolgreichen Übernahme mit betroffenen Teams (G54b, G54): für jedes betroffene Team die gerenderte Zeile `#teams tr[data-team=n]` aus dem DOM gelesen – Statusklasse, Symbol und Statustext; Sollwert des Texts fest aus dem erwarteten Wortlaut mit der neuen Version, zusätzlich gleich dem Text aus `teams_uebersicht` | G54b: Team 1 «▲ neue Vorlagenversion v3 (Inhalt gleich)», Klasse `status-neue_version_inhalt_gleich`; G54: Teams 1 und 7 je «▲ neue Vorlagenversion v4 – Unterschiede können eigene Änderungen enthalten», Klasse `status-neue_version` |
| B – zwei betroffene Teams in G54 | Testdaten vor dem Schnappschuss über den vorgesehenen Weg (`team_mapping_loeschen`, `zuweisen`, `kopie_aendern` wie in `teamdaten_anlegen`): Team 1 erhält eine neu zugewiesene, unveränderte Kopie von «Licht EG» v3; Team 7 (ohne Kopie) erhält eine Kopie mit eigener Änderung (Topic der ersten Zuordnung). Danach Ersatz von «Licht EG» über den Vorlagen-Import (Version 3 → 4) | siehe Tabelle unten; beide Teamkopien zeilengleich zu ihrem Schnappschuss; die übrigen acht Teams mit unverändertem Status |

| Fall | Team | Status vorher | Status nachher | Vorlagenversion (Kopie / aktuell) |
|---|---|---|---|---|
| G54b (gleicher Inhalt, v2 → v3) | 1 | `entspricht_vorlage` – «entspricht Vorlage v2» | `neue_version_inhalt_gleich` – «neue Vorlagenversion v3 (Inhalt gleich)» | 2 / 2 → 2 / 3 |
| G54 (Unterschiede, v3 → v4) | 1 (unveränderte Kopie) | `entspricht_vorlage` – «entspricht Vorlage v3» | `neue_version` – «neue Vorlagenversion v4 – Unterschiede können eigene Änderungen enthalten» | 3 / 3 → 3 / 4 |
| G54 (Unterschiede, v3 → v4) | 7 (eigene Änderungen) | `eigene_aenderungen` – «eigene Änderungen (Vorlage v3)» | `neue_version` – «neue Vorlagenversion v4 – Unterschiede können eigene Änderungen enthalten» | 3 / 3 → 3 / 4 |

Die Werte für G54b stammen zusätzlich aus einem Diagnose-Lauf, der den Status bei jeder Isolationsprüfung protokolliert
hat (ohne Änderung an Projektdateien); die Werte für G54 aus der Ausgabe des Testfalls in beiden Läufen.

Testläufe nach der Ergänzung (temporäre Datenbanken und Dateien): GUI-Selbsttest **96/96** in zwei vollständigen Läufen;
`tests/dozent` 169 OK; Grundlagen 201 OK; Simulator 38 OK; `pip check` ohne Fehler; `src/` und Originaldateien
unverändert.

**Verbleibende Restrisiken (nicht behoben)**

| Nr. | Stand |
|---|---|
| A5 | **bestätigt** (G59a): Python bestimmt Name und Ziel aus den übergebenen Daten. Wird `daten.name` ausserhalb der GUI verändert (manipuliertes JavaScript oder direkter API-Aufruf), kann eine andere Vorlage angelegt oder – bei zufällig gleicher Version und «ersetzen» – eine andere bestehende Vorlage ersetzt werden. Die GUI liest und verändert die Daten nachweislich nicht (statischer Test). Keine API-Änderung in 5d-3 |
| A6 | **unverändert offen**: Wird eine Vorlage im sehr kleinen Zeitfenster zwischen Schreibweise-Prüfung und Transaktion gelöscht, legt `Datenbank.vorlage_speichern` sie neu an (Version 1, mit der zuvor gelesenen Beschreibung), statt einen Konflikt zu melden. Nicht nachgestellt, keine Backend-Korrektur |
| A7 | **unverändert offen**: Löschen und Neuanlegen beginnt wieder bei Version 1; eine Vorschau mit Version 1 könnte nach gesetztem Häkchen eine inzwischen neu angelegte Vorlage gleichen Namens ersetzen. Nicht getestet, keine Backend-Korrektur |

**Offen:** manuelle Prüfung von 5d-3c entfällt (nur Tests und Dokumentation); Commit von 5d-3c und Abschluss 5d-4
benötigen eine separate Freigabe.

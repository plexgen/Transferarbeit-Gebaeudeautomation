# AP13 – Eigenständige Team-Mapping-Konfiguration mit separatem Mapping-Editor

| | |
|---|---|
| **Datum** | 29.12.2026 |
| **Status** | **umgesetzt und geprüft am 29.12.2026; formell abgenommen mit dokumentierten Restpunkten und Einschränkungen durch den Auftraggeber am 30.12.2026 (Entscheid F-3, Kapitel 12); nicht committet** (Nachprüfung Kapitel 6a, Behebung P-1 Kapitel 6b, Neubau `editor.exe` Kapitel 6c, Behebung P-3 und Neubau Kapitel 6d; Zweitrechner-Test Szenario L am 30.12.2026 durchgeführt, Kapitel 6e) |
| **Auftrag** | «Neues Arbeitspaket – Eigenständige Team-Mapping-Konfiguration mit separatem JSON-Editor» (Auftraggeber, 29.12.2026); Endtermin 17.01.2027 |
| **Freigaben** | Umsetzung mit dem Auftrag; Ordner `src/editor/` und `tests/editor/` am 29.12.2026 (CLAUDE.md 4); `.gitattributes`-Regel `docs/arbeitspakete/nachweise/AP13/** -text` am 29.12.2026 (Kapitel 6a.1). **Nicht freigegeben:** Staging, Commit, Push, Tag |
| **Konzept** | [AP13_konzept_team_editor.md](AP13_konzept_team_editor.md) (Entscheid E37, Datenstände, Schutz, V-AP13-1 bis -9) |
| **Bedienung** | [team_editor.md](../bedienung/team_editor.md) (Teams); [dozent.md](../bedienung/dozent.md) 4.10 (Lehrperson) |
| **Nachweise** | [nachweise/AP13/](nachweise/AP13/LIESMICH.md); Zweitrechner-Test: [nachweise/AP13/zweitrechner/](nachweise/AP13/zweitrechner/LIESMICH.md) |

## 1. Ergebnis in Kürze

Die Teams bearbeiten ihre Mapping-Konfiguration jetzt selbständig mit dem **Mapping-Editor**, einem eigenen
Tkinter-Programm (`python -m editor --team N` bzw. `editor.exe --team N`). Er arbeitet mit dem unveränderten
Austauschformat 1 und speichert nur, was auch die Bridge annimmt. Die Bridge übernimmt die gespeicherte Datei mit dem
bestehenden «Mapping-Datei übernehmen …» unverändert; nach einem Neustart bleibt sie aktiv. Bridge, Dozenten-Anwendung
und gemeinsame Module sind **nicht geändert**.

## 2. Architektur und Begründung

**Entscheid E37** ([Entscheidungsprotokoll](../architektur/entscheidungsprotokoll.md)): Die Mapping-Datei des Teams ist
für dessen Betrieb massgebend. E3, E4, E8 und E15 bleiben unverändert.

| Datenstand | Ort (Teamordner `%LOCALAPPDATA%\Transferarbeit-GA\bridge\team<n>\`) | Schreibt |
|---|---|---|
| Arbeitsdatei | `team_mapping.json` | nur der Mapping-Editor |
| Sicherungen | `editor_sicherungen\team_mapping_<Datum>-<Zeit>.json` (höchstens 20) | nur der Mapping-Editor |
| Sperre | `editor.lock` | Mapping-Editor (Einzelinstanz je Team) |
| aktive Konfiguration | `aktive_konfiguration.json` | nur die Bridge (E15) |
| Vorlage, Teamkopie | Datenbank der Dozenten-Anwendung | nur die Dozenten-Anwendung |

**Warum ein eigenes Programm und nicht in der Bridge-Oberfläche:** Die Bridge-Oberfläche ist bewusst nur Anzeige
(E25); ein statischer Test (`tests/gui/test_statisch.py`) verbietet dort Konfigurationsübernahme und Speichern. Ein
eigenes Programm lässt die Bridge unverändert, braucht weder Broker noch KNX und kann auch arbeiten, wenn die Bridge
nicht läuft. **Warum die Bridge die Datei nicht selbst überwacht:** Das Team soll entscheiden, wann sich die Anlage
ändert; die bewährte Übernahme mit erneuter Prüfung (E15) bleibt der einzige Weg in die aktive Konfiguration.

**Prüfung gleich wie die Bridge** (`editor.modell.pruefe_wie_bridge`): Kodierbarkeit (`_pruefe_kodierbar` der Bridge),
Grösse 1 MB in der gespeicherten Form, höchstens 500 Zuordnungen, Format 1 mit Art «team» und eigener Teamnummer
(`importiere_mit_herkunft`), Aufbau der Engine-Tabelle (`EngineTabelle.aus_konfiguration`). Die Gleichwertigkeit ist
mit 20 Fällen gegen die echte Übernahme der Bridge getestet (Kapitel 5).

## 3. Funktionen

| Anforderung des Auftrags | Umsetzung |
|---|---|
| Konfiguration öffnen und anzeigen | Arbeitsdatei beim Start; «Öffnen …» (eigene Teamdatei, Vorlage als Kopie), «Aktive Bridge-Konfiguration laden», «Sicherung öffnen …»; Tabelle mit allen Feldern |
| GA und MQTT-Topics zuordnen und ändern | Dialog «Zuordnung» (Bezeichnung, Richtung, Topic, GA, DPT, Aktiv, Wertübersetzung) |
| Zuordnungen anlegen, bearbeiten, löschen | Hinzufügen, Bearbeiten (auch Doppelklick), Duplizieren (inaktiv, eindeutiger Name), Löschen mit Rückfrage, Reihenfolge |
| Aktivieren und deaktivieren | «Aktiv ein/aus», Feld «Aktiv» im Dialog |
| DPT und Richtung ändern | Auswahllisten mit den sechs DPT (E13) und drei Richtungen; Hinweis auf gültige Standardwerte |
| Übersetzungen bearbeiten | Paare hinzufügen und entfernen; doppelte MQTT-Werte abgelehnt; Prüfung nach DPT und Richtung (E16) |
| Prüfen und speichern | «Prüfen» mit Fehlerliste und markierten Zeilen; «Speichern» / Strg+S nur gültig, atomar, mit Sicherung |
| Exportieren und wieder öffnen | «Exportieren …» an frei gewählten Ort (geschützte Ziele abgelehnt); exportierte Datei lässt sich öffnen |
| Jederzeit weiterbearbeiten | Arbeitsdatei wird beim nächsten Start geladen; Abgleich «Bridge: …» zeigt, ob die Bridge den Stand verwendet |
| Bridge-Übernahme | «Pfad kopieren» für das Feld «Dateiname» im Dateidialog der Bridge; «Ordner öffnen» |

**Schutzmassnahmen** (Konzept Kapitel 4): Trennung je Team (`--team N`, fremde Teamdateien abgelehnt, Einzelinstanz),
Prüfung vor dem Speichern, atomares Speichern, verständliche Fehlerlisten, Überschreibschutz (Rückfrage «Arbeitsdatei
ersetzen», Export-Rückfrage, geschützte Ziele), Erkennen von Versionskonflikten (SHA-256 der Arbeitsdatei beim Laden),
Sicherung und Wiederherstellung (`editor_sicherungen`, «Sicherung öffnen …»), Formatkompatibilität (Format 1
unverändert; Herkunft bleibt nur bei unverändertem Inhalt erhalten).

## 4. Geänderte und neue Dateien

| Datei | Art | Inhalt |
|---|---|---|
| `src/editor/__init__.py` | neu | Paketbeschreibung |
| `src/editor/modell.py` | neu | Logik ohne Oberfläche: Laden, Bearbeiten, Prüfen wie die Bridge, Speichern mit Konflikt, Ersetzen-Rückfrage und Sicherung, Export, Abgleich |
| `src/editor/fenster.py` | neu | Tkinter-Hauptfenster und Dialog «Zuordnung»; Dialoge für Tests ersetzbar |
| `src/editor/__main__.py` | neu | Programmeinstieg: `--team`, `--konfig`, Teamordner, Einzelinstanz, Exit-Codes 0 und 2 |
| `scripts/exe_editor.py` | neu | Startskript der Editor-EXE (wie `exe_bridge.py`) |
| `scripts/exe_bauen.py` | geändert (AP10-Datei, uncommittet) | drittes Programm «editor» im Verzeichnis `PROGRAMME`, Docstring |
| `tests/editor/` | neu | `_pfad.py`, `_daten.py`, `test_modell.py`, `test_integration.py`, `test_fenster.py`, `test_main.py` (109 Tests; seit der Behebung P-3 115, Kapitel 6d) |
| Dokumentation | neu bzw. geändert | Kapitel 7 |

Nicht geändert: `src/common/`, `src/bridge/`, `src/dozent/`, `src/web/`, `src/simulator/`, alle bestehenden Tests,
`original/`, `config/`. Die AP10-Änderungen und die `.gitattributes`-Ergänzung vom selben Tag bleiben erhalten.

## 5. Tests

### 5.1 Prüfpunkte des Auftrags

| Nr. | Prüfpunkt | Nachweis (Tests in `tests/editor/`) | Ergebnis |
|---|---|---|---|
| 1 | Konfiguration laden | `test_modell.TestLaden` (neu, Teamdatei, Arbeitsdatei, Vorlage, aktive Konfiguration, Herkunft); `test_fenster` Start | bestanden |
| 2 | Alle Felder bearbeiten | `TestBearbeiten.test_alle_felder_aendern`, `test_jede_richtung_und_jeder_dpt` (6 DPT × 3 Richtungen mit Übersetzung); `TestDialog.test_alle_felder` | bestanden |
| 3 | Zuordnungen anlegen und löschen | `TestBearbeiten.test_hinzufuegen_und_loeschen`, Duplizieren, Grenze 500; `TestFensterAblauf.test_hinzufuegen_duplizieren_loeschen_aktiv` | bestanden |
| 4 | Aktivieren und deaktivieren | `TestBearbeiten.test_aktivieren_deaktivieren` (gespeichert und neu gelesen) | bestanden |
| 5 | Ungültige Konfigurationen abgelehnt | `TestPruefenUndSpeichern` (doppelte Bezeichnung, Topic, GA, DPT, Richtung, leerer Name; Datei unverändert); `TestLadenAbgelehnt` (10 Fälle) | bestanden |
| 6 | Speichern und erneut laden | `test_speichern_und_erneut_laden`, `test_atomar_bei_schreibfehler`, Herkunft | bestanden |
| 7 | Bridge übernimmt die Konfiguration | `test_integration.TestBridge.test_uebernahme_und_wirkung` (echtes `AktiveKonfiguration.uebernehmen`, Befehle MQTT → KNX auf den GA) | bestanden |
| 8 | Nach Neustart erhalten | `TestBridge.test_neustart` (neue `AktiveKonfiguration.starten`; Editor lädt die Arbeitsdatei wieder) | bestanden |
| 9 | Team A ändert Team B nicht | `TestTeamtrennung` (Laden und Export auf Datei von B abgelehnt, B unverändert); `TestBridge.test_andere_bridge_lehnt_ab`; `TestFensterAblauf.test_fremdes_team_wird_nicht_geladen` | bestanden |
| 10 | Vorlage unverändert | `TestDozent.test_vorlage_bleibt_unveraendert` (Datenbank und exportierte Vorlagendatei); `TestLaden.test_vorlage_wird_kopie_fuer_das_team` | bestanden |
| 11 | Lehrperson kann importieren | `TestDozent.test_lehrperson_importiert_teamdatei` (`import_lesen`, `import_uebernehmen`); `test_lehrperson_ist_nicht_noetig` | bestanden |
| 12 | Konflikte und ungültige Dateien | `TestKonfliktUndErsetzen` (Änderung und Löschung von aussen, zwei Editoren, Ersetzen nur bestätigt, Sicherung); `TestSicherungen`; `TestExport.test_geschuetzte_ziele`; `TestDozent.test_export_der_lehrperson_ueberschreibt_nicht_unbemerkt`; Oberfläche `test_konflikt_abbrechen_neu_laden_ueberschreiben` | bestanden |

Zusätzlich: Gleichwertigkeit mit der Bridge (`TestGleichwertigkeit`, 20 Fälle: gleiche Entscheidung; alles, was der
Editor speichert, nimmt die Bridge an), statische Prüfung (`src/editor` ohne Netz, MQTT, KNX, SQLite und ohne Import der
Dozenten-Anwendung; LF), Programmeinstieg (Hilfe, fehlendes oder ungültiges Team, OneDrive abgelehnt ohne Pfad in der
Meldung, zweite Instanz, keine Bildschirmsitzung, Start mit und ohne Arbeitsdatei).

**Ergebnis:** `tests/editor` 109 Tests OK (etwa 3 s). Bestehende Tests unverändert.

### 5.2 Verlauf während der Umsetzung

- Erster Lauf der Modelltests: 2 Fehler im **Test** (Annahme über die Position einer zweiten Kopie;
  `os.replace` zu breit ersetzt, traf auch die Sicherung) und ein übersprungener Grössentest; Tests korrigiert, Code
  unverändert. Danach 60/60, mit allen Dateien 108/108, nach Ergänzung von Strg+S 109/109.

## 6. EXE (`editor.exe`)

**Bau** am 29.12.2026 mit `scripts/exe_bauen.py --nur editor --ziel %LOCALAPPDATA%\Temp\transferarbeit_exe_ap13`
(ausserhalb von OneDrive und des Repositorys): Exit-Code 0, 42 Dateien, 37,0 MB, Pflichtdatei vorhanden, 0 eingebettete
Entwicklungspfade, Bauprotokoll ohne ERROR und WARNING; SHA-256 und Einzelheiten in
[nachweise/AP13/bau/](nachweise/AP13/bau/build_bestand.txt). Die AP10-Builds sind nicht neu gebaut.

**Prüfung** auf diesem PC mit einem Prüfskript (PowerShell, Prozess-Start, AP10-Werkzeug `uia.ps1` unverändert für das
Meldungsfenster, Tastendruck Strg+S über `WScript.Shell`), Daten nur in einem Prüfordner unter
`%LOCALAPPDATA%\Temp\transferarbeit_exe_ap13\pruefung\`:

| Nr. | Schritt | Ergebnis |
|---|---|---|
| 1 | `editor.exe --help` | OK, Exit-Code 0 |
| 2 | `--team 11` | OK, Exit-Code 2 |
| 3 | Start Team 1 mit Arbeitsdatei: Fenster «Mapping-Editor – Team 1» ohne «●» | OK |
| 4 | Sperrdatei `editor.lock` vorhanden | OK |
| 5 | Zweiter Start Team 1: Meldungsfenster «Mapping-Editor läuft bereits» | OK |
| 6 | Meldung mit «OK» bestätigt, Exit-Code 2 | OK |
| 7 | Strg+S Team 1: Sicherung entspricht byteweise der vorherigen Fassung | OK (**2 Versuche**, siehe unten) |
| 8 | Arbeitsdatei danach gültig, Inhalt unverändert | OK |
| 9 | Fenster schliessen (WM_CLOSE) | OK, Exit-Code 0 |
| 10 | Start Team 2 ohne Arbeitsdatei, mit aktiver Bridge-Konfiguration: Titel mit «●» | OK |
| 11 | Strg+S Team 2: Arbeitsdatei angelegt, gleicher Inhalt wie die aktive Konfiguration | OK (**2 Versuche**) |
| 12 | Aktive Konfiguration Team 2 unverändert | OK |
| 13 | Fenster Team 2 schliessen | OK, Exit-Code 0 |
| 14 | Team 1: keine aktive Konfiguration, keine fremden Dateien | OK |

**Gesamt 14/14** im letzten Lauf. Vollständiger Verlauf (alle Läufe am 29.12.2026, ehrlich ausgewiesen):

| Lauf | Build | Ergebnis | Ursache |
|---|---|---|---|
| 1 | erster Build (ohne Strg+S) | Abbruch | Prüfskript ohne BOM; PowerShell 5.1 las es als ANSI (Werkzeugfehler) |
| 2 | erster Build | 7/9 | Schritt «zweiter Start»: Meldungsfenster gehört zu einem verborgenen Tk-Fenster, `MainWindowTitle` leer (Werkzeugfehler); daraufhin `uia.ps1` verwendet |
| 3 | erster Build | 10/10 | – |
| 4 | zweiter Build (mit Strg+S) | 13/14 | Strg+S bei Team 1 nicht angekommen (Fokus nach dem Meldungsfenster) |
| 5 | zweiter Build | 12/14 | Strg+S bei Team 2 nicht angekommen; Fenster blieb mit der Rückfrage «Ungespeicherte Änderungen» offen und wurde vom Werkzeug beendet (Schliessschutz wirkte) |
| 6 | zweiter Build | **14/14** | Strg+S mit höchstens drei Versuchen; je 2 Versuche nötig |

**Grenzen der EXE-Prüfung (Stand dieses Laufs):** Die Tk-Knöpfe sind für UI Automation unbenannt und wurden in
diesem Lauf nicht bedient. Die erste Tastatureingabe nach dem Aktivieren des Fensters kam in zwei Läufen nicht an. Die
Übernahme durch `bridge.exe` war nicht real geprüft. Diese drei Punkte sind in der Nachprüfung (Kapitel 6a) geklärt.
Nur dieser PC, ohne Code-Signatur.

## 6a. Nachprüfung der offenen Prüfpunkte (29.12.2026)

Auftrag des Auftraggebers vom 29.12.2026: die `.gitattributes`-Regel ergänzen und ihre Wirkung prüfen sowie vor der
formellen Abnahme drei offene Punkte klären: Übernahme mit `bridge.exe`, praktische Bedienung der Editor-EXE und den
zweiten Tastendruck bei Strg+S. Der Programmcode ist dabei **nicht geändert** worden. Rohdaten:
[nachweise/AP13/](nachweise/AP13/LIESMICH.md), Ordner `gitattr/`, `strg_s/` und `praxis/`.

### 6a.1 `.gitattributes`

- Ergänzt ist genau eine Zeile: `docs/arbeitspakete/nachweise/AP13/** -text`, direkt nach der AP10-Zeile. Der Diff
  gegenüber HEAD enthält sonst nur die AP10-Zeile vom selben Tag.
- `git check-attr text` meldet für `LIESMICH.md`, `SHA256SUMS.txt`, `sa3/gui_selbsttest.txt`, `bau/bau_editor.txt`
  und `werkzeug/exe_pruefung.ps1` in `nachweise/AP13/` den Wert «unset». Die Gegenprobe `docs/bedienung/team_editor.md`
  meldet «set».
- Die AP13-Prüfsummen waren vor der Nachprüfung 19/19 gültig, `git diff --check` war ohne Befund.
- **Frischer Klon:** Es gab zwei Prüf-Repositorys ausserhalb des Projekts, eines mit der Regel und eines ohne die
  AP13-Zeile. Beide enthielten den Stand von `nachweise/AP13/` vor dieser Nachprüfung und wurden mit
  `git -c core.autocrlf=true clone` geklont:

| Prüf-Repository | Dateien mit CRLF | `sha256sum -c` |
|---|---|---|
| mit Regel | 0 von 24 | 19 OK, 0 FAILED |
| ohne Regel | 22 von 24 | 0 OK, 19 FAILED |

Ergebnis in `gitattr/klon_pruefung.txt`.

### 6a.2 Strg+S: Ursache des zweiten Tastendrucks

Das Werkzeug `werkzeug/strg_s_diagnose.ps1` sendet je genau **einen** Tastendruck. Es sendet nur, wenn das
Vordergrundfenster nachweislich zum Editor-Prozess gehört, und zählt danach die neuen Sicherungen. Zwischen den Fällen
holt es ein eigenes Fremdfenster nach vorne. Drei Läufe mit der Editor-EXE (`strg_s/lauf1.txt` bis `lauf3.txt`; Lauf 1
noch ohne die Fälle A, D und E):

| Eingabeweg | Fälle | gespeichert mit einem Druck |
|---|---|---|
| `WScript.Shell.SendKeys("^s")` wie in der EXE-Prüfung (nach `AppActivate` oder nach Klick auf die Titelleiste) | 30 | 24 |
| Tastaturereignisse `keybd_event` (Strg ab, S ab, S auf, Strg auf): direkt nach dem Start, nach `AppActivate`, nach Klick, jeweils auch nach einem Fensterwechsel | 19 | **19** |

**Ursache** (`strg_s/spur_tk.log`): Dafür lief die Python-Fassung des Editors aus `src/` über ein Hilfsskript, das die
Tk-Ereignisse protokolliert, ohne Codeänderung.
- In jedem verlorenen Fall schaltet `SendKeys` um die Tastenfolge herum Num Lock aus und wieder ein.
- Tk meldet das «s» dann mit dem Zustand Num Lock (state 8) statt Strg (state 4). Es ist also kein Strg+S, und die
  Bindung greift nicht.
- In den erfolgreichen Fällen fehlt das Umschalten: «s» kommt mit state 4, und das Speichern folgt.
- Vordergrund und Tk-Fokus waren in allen Fällen richtig.

**Folgerung:** Der zweite Tastendruck war eine Eigenheit des Prüfwerkzeugs (`SendKeys`), kein Fehler des Editors. Mit
Tastaturereignissen genügt ein Druck in allen 19 Fällen, dazu einmal in der Praxisprüfung (6a.3, Schritt 23). Eine
Codeänderung ist nicht nötig. **Grenze:** Ein Tastendruck durch eine Person an einer physischen Tastatur ist nicht
geprüft. `keybd_event` speist die Taste auf demselben Windows-Eingabeweg ein wie eine Tastatur.

### 6a.3 Praktische Bedienung der Editor-EXE und Übernahme mit `bridge.exe`

**Umgebung**
- Programme:
  - `editor.exe`: Build von 12:25 Uhr (Kapitel 6);
  - `bridge.exe`: AP10-Build von 11:31 Uhr, SHA-256 `eff2caff…a12a7` wie in
    [AP10 build_bestand.txt](nachweise/AP10/bau/build_bestand.txt); der Bridge-Code ist seither unverändert.
- `LOCALAPPDATA` umgeleitet auf `%LOCALAPPDATA%\Temp\transferarbeit_ap13\real\appdata`: Editor und Bridge nutzen
  denselben Teamordner, die echten Anwendungsdaten bleiben unberührt.
- Broker: eigener Mosquitto 2.1.4, nur auf `127.0.0.1:1883`, mit Protokoll (`-v`).
- `bridge.json` erzeugt mit `python -m bridge --einrichten --team 1 --broker 127.0.0.1:1883 --knx 127.0.0.1:3671`.
- **Ohne KNX:** Es lief keine KNX-Software; die Bridge versucht `127.0.0.1:3671` ohne Erfolg, und es entstand kein
  Tunnel.

**Bedienung** mit `werkzeug/bedienen.ps1`: Bildschirmfoto, Mausklick und Tastatur wie durch eine Person, auch in den
Windows-Dateidialogen und Rückfragen.
- Geklickt wird nur, wenn der Klickpunkt zu einem Fenster des geprüften Prozesses gehört. Das hat einmal gegriffen, als
  das Bridge-Fenster den Editor überdeckte.
- Tasten gehen nur an das vordere Fenster des Prozesses.

| Nr. | Programm | Schritt | Ergebnis |
|---|---|---|---|
| 1 | Editor | Start ohne Dateien: leere Konfiguration, «Sicherung öffnen …» gesperrt | OK |
| 2 | Editor | «Hinzufügen …»: Bezeichnung, Richtung, Topic, Gruppenadresse, DPT, Übersetzungspaare «ein → ON», «aus → OFF» | OK |
| 3 | Editor | «Übernehmen» mit Topic auf «/set»: rote Fehlermeldung im Dialog, Dialog bleibt offen | OK (abgelehnt wie erwartet) |
| 4 | Editor | Felder korrigiert und übernommen; zweite Zuordnung KNX → MQTT | OK |
| 5 | Editor | Name geändert; «Duplizieren»: Kopie «… (Kopie)» inaktiv | OK |
| 6 | Editor | «Aktiv ein/aus» auf der Kopie, dann «Prüfen»: 1 Fehler, Topic hat bereits eine meldende Zuordnung (Nr. 2) | OK |
| 7 | Editor | «Speichern» bei ungültigem Stand: «Nicht gespeichert», keine Datei angelegt | OK |
| 8 | Editor | «Bearbeiten …» (Kopie zu «Licht Flur», MQTT → KNX, 1/1/3), «Nach oben», erneut «Duplizieren», «Löschen» mit Rückfrage «Ja» | OK |
| 9 | Editor | «Prüfen» und «Speichern» per Knopf: Arbeitsdatei angelegt, Zustand «gespeichert», F3-Hinweis angezeigt | OK |
| 10 | Editor | «Pfad kopieren»: Zwischenablage enthält den Pfad der Arbeitsdatei | OK |
| 11 | Bridge | `bridge.exe --team 1`: MQTT verbunden, «Keine aktive Konfiguration» | OK |
| 12 | Bridge | «Mapping-Datei übernehmen …»: Dateidialog, Strg+V, «Öffnen», Rückfrage «Ja»: «Mapping-Datei übernommen», 3 Zuordnungen aktiv | OK |
| 13 | – | `aktive_konfiguration.json` inhaltlich gleich wie `team_mapping.json` (Prüfung wie die Bridge, gleicher Inhaltswert); Unterschied nur im Zeitstempel `exportiert` | OK |
| 14 | Broker | Die Bridge abonniert genau `…/team1/Beleuchtung/Buero/Licht/set` und `…/Flur/Licht/set` | OK (`praxis/mosquitto.log`) |
| 15 | Bridge | MQTT «ein» an Büro: über die Übersetzung angenommen, nur wegen «KNX getrennt» nicht gesendet; «vielleicht»: von der Zuordnung «Licht Büro» (GA 1/1/1, DPT 1.001) abgelehnt; «ON» an Flur: angenommen, KNX getrennt | OK (`praxis/bridge.log`) |
| 16 | Bridge | «Bridge beenden» mit Rückfrage, Neustart: «Mapping-Konfiguration «Team 1 Praxispruefung» aktiv (3 Zuordnungen)», dieselben Abos | OK |
| 17 | Editor | «Aktive Bridge-Konfiguration laden»: «Die aktive Konfiguration entspricht diesem Stand.» | OK |
| 18 | Editor | «Exportieren …»: Datei angelegt; erneut auf dieselbe Datei: zuerst Rückfrage von Windows, danach Rückfrage des Editors; «Nein»: Datei unverändert (SHA-256 gleich) | OK, Befund P-1 |
| 19 | Editor | «Neu», «Öffnen …» (Export), «Aktiv ein/aus», «Speichern»: Rückfrage «Arbeitsdatei ersetzen», «Ja»: Sicherung angelegt; Bridge-Zeile «weicht ab» (laufende Bridge unberührt) | OK |
| 20 | Editor | «Sicherung öffnen …»: Dialog im Ordner `editor_sicherungen`, Sicherung geladen | OK |
| 21 | Editor | «Ordner öffnen»: Explorer im Teamordner (vom Werkzeug wieder geschlossen) | OK |
| 22 | Editor | Schliessen mit ungespeicherten Änderungen: Rückfrage; «Abbrechen»: Fenster bleibt; «Nein»: beendet, Arbeitsdatei unverändert | OK |
| 23 | Editor | Neustart: Arbeitsdatei geladen («Licht Flur» inaktiv); einmal Strg+S (Tastatur): eine neue Sicherung | OK |
| 24 | Bridge | Zweite Übernahme der geänderten Datei: «1 sendende Topics»; Broker: `UNSUBSCRIBE …/Flur/Licht/set`; «ON» an Flur erscheint nicht mehr im Protokoll, «aus» an Büro angenommen | OK |
| 25 | alle | Bridge über «Bridge beenden» beendet, Editor geschlossen, eigener Broker beendet | OK |

**Nicht in der EXE bedient** (nur mit Tk-Tests, Kapitel 5): «Nach unten», «Paar entfernen», «Abbrechen» im
Zuordnungsdialog, der Konfliktdialog bei einer Änderung von aussen und andere DPT als 1.001.

**Befunde**
- **P-1:** Beim Export auf eine vorhandene Datei fragt erst Windows («Speichern unter bestätigen») und dann zusätzlich
  der Editor («Datei überschreiben»). Das funktioniert richtig, die zweite Rückfrage ist aber überflüssig. **Behoben**
  nach Freigabe vom 29.12.2026 (Kapitel 6b).
- **P-2 (Beobachtung):** «Aktiv ein/aus» aktiviert auch eine widersprüchliche Kopie ohne sofortigen Hinweis. Der Fehler
  erscheint bei «Prüfen» und beim Speichern; Ungültiges wird nicht gespeichert. Kein Fehler im Sinne des Konzepts.

**Grenzen**
- Ohne KNX: Ein Telegramm auf dem Bus und die Richtung KNX → MQTT sind hier nicht geprüft; die Verarbeitung bis zum
  Sendewerk ist belegt.
- Geprüft wurden nur dieser PC und ein Team.
- Die Bildschirmfotos liegen nur im Prüfordner und nicht im Repository, weil sie persönliche Pfade und Ordnernamen des
  Benutzerkontos zeigen. Die Aufnahmen BA-13 bis BA-15 bleiben offen.

## 6b. Behebung P-1 und erneute SA-3 (29.12.2026)

Freigabe des Auftraggebers vom 29.12.2026: P-1 beheben, nur im nötigen Umfang in `src/editor/fenster.py`, danach die
Editor-Tests und SA-3 vollständig erneut. AP13 bleibt bis zur abschliessenden Bewertung vorläufig.

**Ursache:** Der Windows-Dialog «Speichern unter» (`filedialog.asksaveasfilename`) fragt bei einer vorhandenen Datei
von sich aus nach. Danach fragt `exportieren()` im Editor ein zweites Mal.

**Änderung:** In `_speichern_dialog` steht zusätzlich `confirmoverwrite=False`, mit Kommentar. Sonst ist nichts
geändert. Die Rückfrage des Editors bleibt bewusst als einzige bestehen. Sie kommt erst nach den Schutzprüfungen des
Modells, und geschützte Ziele lehnt das Modell ohne Rückfrage ab.

**Prüfung**
- Editor-Tests: 109/109 OK.
- Praktische Prüfung mit der Python-Fassung des Editors (`python -m editor --team 1`, echter Windows-Dialog,
  Werkzeug `bedienen.ps1`, Prüfordner `%LOCALAPPDATA%\Temp\transferarbeit_ap13\p1`):

| Fall | Ergebnis |
|---|---|
| Export auf eine vorhandene eigene Exportdatei | genau **eine** Rückfrage «Datei überschreiben» («… besteht bereits und wird überschrieben. Fortfahren?»); nach «Ja» ersetzt |
| Export auf `aktive_konfiguration.json` | «Nicht exportiert», keine Rückfrage, Datei unverändert (SHA-256) |
| Export auf die Arbeitsdatei `team_mapping.json` | «Nicht exportiert», keine Rückfrage, Datei unverändert |
| Export auf die Datei eines anderen Teams (Team 2) | «… gehört zu Team 2 und wird nicht überschrieben.», keine Rückfrage, Datei unverändert |

Den Schutz für Vorlagen, Ordner und die übrigen Fälle decken weiterhin die Modelltests ab (Prüfpunkt 12).

**SA-3 erneut**, nach der Änderung, mit demselben Ablauf (`werkzeug/lauf.sh`, Rohdatenordner `sa3_p1`; Nachweise
`sa3_p1/`):

| Prüfung | Lauf 1 | Lauf 2 |
|---|---|---|
| grundlagen / bridge / gui / dozent / simulator / editor | 312 / 539 / 146 / 315 / 36 / 109 OK | 312 / 539 / 146 / 315 / 36 / 109 OK |
| **Summe** | **1457 OK** | **1457 OK** |

GUI-Selbsttest 103/103, `pip check` «No broken requirements found.», statische Prüfungen 33 OK, alle Exit-Codes 0.

**Grenze:** Die geprüfte `editor.exe` (Build von 12:25 Uhr, Kapitel 6 und 6a) enthält die Behebung **nicht**. Ein Neubau
ist nicht freigegeben und nicht durchgeführt.

## 6c. Neubau von `editor.exe` mit der Behebung P-1 (29.12.2026)

Freigabe des Auftraggebers vom 29.12.2026: `editor.exe` mit dem korrigierten Stand neu bauen, ausserhalb von OneDrive
und des Projektordners, den Inhalt prüfen und die EXE-Prüfung wiederholen. Neue Nachweise liegen in
[nachweise/AP13/neubau_p1/](nachweise/AP13/LIESMICH.md). Der erste Build und seine Nachweise bleiben unverändert.

**Bau**
- Befehl: `scripts/exe_bauen.py --nur editor --ziel %LOCALAPPDATA%\Temp\transferarbeit_exe_ap13b`.
- Ergebnis: Exit-Code 0, 42 Dateien, 37,0 MiB, Pflichtdatei vorhanden, 0 eingebettete Entwicklungspfade, Bauprotokoll
  ohne ERROR und WARNING.
- SHA-256 `editor.exe`: `21b50124b75f8708a41744ba0d3edbce261df21c476c65a5f0428b4a00283640` (4 074 701 Bytes, 15:14
  Uhr). Der erste Build hatte `7f8721…afb710`.

**Inhalt:** Das Werkzeug `werkzeug/exe_inhalt.py` liest `editor.fenster` aus dem Programmarchiv (`PYZ.pyz`) der EXE:

| Build | Aufruf in `_speichern_dialog` enthält `confirmoverwrite` | Bytecode gleich wie aktueller Quelltext |
|---|---|---|
| Neubau `…_ap13b` | ja (Wert `False`) | ja |
| erster Build `…_ap13` | nein | nein |

**EXE-Prüfung mit dem Neubau**

| Prüfung | Ergebnis |
|---|---|
| 14 Schritte von `exe_pruefung.ps1` (unverändert) | **14/14 OK**. Strg+S brauchte über `SendKeys` wieder je 2 Versuche; das ist die Werkzeug-Ursache aus 6a.2 |
| `strg_s_diagnose.ps1` | Tastaturereignisse: 10 von 10 mit einem Druck; `SendKeys`: 7 von 9 (wie beim ersten Build) |
| Speichern (Knopf, nach «Aktiv ein/aus») | gespeichert, Sicherung der vorherigen Fassung angelegt |
| Export auf eine neue Datei | ohne Rückfrage angelegt |
| Export auf eine vorhandene eigene Exportdatei | **genau eine** Rückfrage «Datei überschreiben»; nach «Ja» ersetzt |
| Export auf `aktive_konfiguration.json`, Arbeitsdatei, Datei von Team 2 | je «Nicht exportiert» **ohne** Rückfrage; aktive Datei und Datei von Team 2 unverändert (SHA-256) |
| «Öffnen …» der Exportdatei | geladen, Kopfzeile «Geladen: geöffnete Datei: neu.json» |
| Schliessen und Neustart | Arbeitsdatei mit dem gespeicherten Stand geladen; danach einmal Strg+S (Tastatur): eine neue Sicherung |

Die Arbeitsdatei hat sich in diesem Ablauf nur durch die beiden Speichervorgänge geändert. Ein eigener
Prüfsummenvergleich unmittelbar vor und nach dem abgelehnten Export auf die Arbeitsdatei fehlt. Die Ablehnung ist
durch die Meldung «Nicht exportiert» und die Modelltests (Prüfpunkt 12) belegt.

**Befund P-3 (neu; behoben in Kapitel 6d):** Nach «Öffnen …» zeigt die Meldungszeile «Geladen (Arbeitsdatei). …», obwohl
eine andere Datei geladen ist; die Kopfzeile ist richtig. Ursache: In `oeffnen()` wird der Meldungstext
(`_geladen_text()`) vor dem Laden berechnet, also mit der vorherigen Quelle. Das ist ein reiner Anzeigefehler, Daten und
Kopfzeile stimmen. Er besteht seit der ersten Umsetzung und hat mit P-1 oder dem Neubau nichts zu tun. Zum Zeitpunkt dieser Prüfung war
keine Codeänderung freigegeben.

**SA-3:** nicht erneut ausgeführt. Die EXE-Prüfung zeigte keine Änderung und keinen Fehler, der den Regressionstest
betrifft. Der Quelltext ist seit SA-3 in Kapitel 6b unverändert; der Bau änderte nur Dateien ausserhalb des
Repositorys und den ignorierten Ordner `__pycache__`.

**Hinweis zu den Rohdaten:** In `exe_pruefung_ergebnis.txt` und `praxis_ablauf.txt` sind Umlaute als «�» verfälscht
(Ausgabe der PowerShell-Konsole). Fenstertitel und Meldungen der EXE selbst sind richtig, wie die Bildschirmfotos im
Prüfordner zeigen.

## 6d. Behebung P-3, SA-3 und Neubau von `editor.exe` (29.12.2026)

Freigabe des Auftraggebers vom 29.12.2026: P-3 in `src/editor/fenster.py` beheben, Abbruch und Ladefehler prüfen,
alle Editor-Tests, SA-3 zweimal vollständig, danach `editor.exe` neu bauen und P-1 und P-3 in der EXE prüfen. Neue
Nachweise liegen in `nachweise/AP13/sa3_p3/` und `nachweise/AP13/neubau_p3/`; bestehende Nachweise sind unverändert.

**Korrektur** (`neubau_p3/fenster_p3.diff`, drei Zeilen und ein Kommentar):
- `oeffnen()` übergibt `self._geladen_text` als Funktion statt den schon berechneten Text.
- `_laden_ausfuehren()` ruft eine übergebene Funktion erst nach erfolgreichem Laden auf; feste Texte wirken wie
  bisher. Bei einem Ladefehler wird kein Erfolgstext bestimmt.
- Keine weiteren Änderungen, kein Umbau.

**Tests** (`neubau_p3/test_fenster_p3.diff`): neue Klasse `TestMeldungNachOeffnen` in `tests/editor/test_fenster.py`
mit 6 Tests. Bestehende Tests sind unverändert.

| Test | Prüft |
|---|---|
| `test_exportdatei_nach_arbeitsdatei` | Meldung «Geladen (geöffnete Datei: neu.json).», nicht «Arbeitsdatei» |
| `test_arbeitsdatei_nach_exportdatei` | Meldung «Geladen (Arbeitsdatei).» |
| `test_vorlage` | Meldung «Vorlage als Kopie für Team 1 geladen.» |
| `test_sicherung_ueber_oeffnen` | Meldung «Geladen (Sicherung: …).» |
| `test_abbruch_laesst_stand_und_meldung` | abgebrochener Dateidialog: Meldung, Kopfzeile und Quelle unverändert |
| `test_ladefehler_meldet_fehler_statt_erfolg` | defektes JSON, Datei von Team 2, fehlende Datei: Fehlermeldung, kein «Geladen (», Kopfzeile, Quelle und Name unverändert |

- Gegenprobe mit dem alten Stand in einer Kopie ausserhalb des Projekts (`gegenprobe_alter_stand.txt`): 4 der 6 Tests
  schlagen fehl, nämlich die vier zu den Ladeorten. Abbruch und Ladefehler waren schon vorher richtig.
- Alle Editor-Tests (`editor_tests.txt`): **115/115 OK** (109 bisherige und 6 neue).

**SA-3** (`sa3_p3/`, Ablauf wie `werkzeug/lauf.sh`, Rohdatenordner `sa3_p3`):

| Prüfung | Lauf 1 | Lauf 2 |
|---|---|---|
| grundlagen / bridge / gui / dozent / simulator / editor | 312 / 539 / 146 / 315 / 36 / 115 OK | 312 / 539 / 146 / 315 / 36 / 115 OK |
| **Summe** | **1463 OK** | **1463 OK** |

GUI-Selbsttest 103/103, `pip check` ohne Befund, statische Prüfungen 33 OK, alle Exit-Codes 0.

**Bau** (`bau_editor.txt`, `build_bestand.txt`)
- Zielordner: `%LOCALAPPDATA%\Temp\transferarbeit_exe_ap13c`, ausserhalb von OneDrive und des Projekts.
- Ergebnis: Exit-Code 0, 42 Dateien, 37,0 MiB, 0 eingebettete Entwicklungspfade, ohne ERROR und WARNING.
- SHA-256 `editor.exe`: `7d35bccae542c9956b92055bc1404e5cdab02b67c184912e28b02c1e8cefb672` (4 074 743 Bytes, 15:36
  Uhr).
- Quelldateien `src/editor` vor und nach dem Bau gleich.
- Nachtrag 29.12.2026: In `build_bestand.txt` ist diese Prüfsumme verfälscht wiedergegeben (Maskierung durch
  `sha256sum`). Richtig ist der Wert oben; Korrektur in `neubau_p3/build_bestand_korrektur.txt`, die Datei selbst bleibt
  unverändert.

**Inhalt der EXE** (`exe_inhalt.txt`, neues Werkzeug `werkzeug/exe_inhalt_p3.py`)

| Build | P-1 `confirmoverwrite=False` | P-3 Text erst nach dem Laden | Bytecode aller 65 Funktionen gleich wie Quelltext |
|---|---|---|---|
| Neubau `…_ap13c` (15:36) | ja | ja | ja |
| `…_ap13b` (15:14) | ja | nein | nein (`oeffnen`, `_laden_ausfuehren`) |
| erster Build `…_ap13` (12:25) | nein | nein | nein (zusätzlich `_speichern_dialog`) |

Die erste Fassung des Werkzeugs meldete beim Neubau fälschlich «ruft vor dem Laden auf»: Sie wertete den äusseren
Aufruf von `_laden_ausfuehren` als Aufruf von `_geladen_text`. Das Werkzeug wurde korrigiert, bevor
`exe_inhalt.txt` entstand. Der Bytecode-Vergleich war von Anfang an eindeutig.

**EXE-Prüfung** (`exe_pruefung_ergebnis.txt`): **14/14 OK**.
- Strg+S brauchte über `SendKeys` wieder je 2 Versuche; das ist die Werkzeug-Ursache aus 6a.2.
- Ein erster Lauf (`exe_pruefung_lauf1_ohne_pythonpath.txt`) ergab 12/14. Die Schritte 8 und 11 scheiterten am
  Inhaltsprüfer `pruefe_json.py`, weil `PYTHONPATH` auf `src` beim Aufruf fehlte (`ModuleNotFoundError: common`).
  Mit gesetztem `PYTHONPATH` waren alle 14 Schritte OK. Am Editor lag es nicht.

**Praktische Prüfung des Neubaus** (`praxis_ablauf.txt`, Prüfsummen `praxis_hash_vorher.txt` und
`praxis_hash_nachher.txt`; Teamordner im Prüfordner über `--konfig`):

| Schritt | Meldungszeile / Ergebnis | Kopfzeile «Geladen: …» |
|---|---|---|
| Start | «Arbeitsdatei geladen.» | Arbeitsdatei |
| 1 «Öffnen …» Exportdatei `neu.json` | **«Geladen (geöffnete Datei: neu.json).»** | geöffnete Datei: neu.json |
| 2 «Öffnen …» Arbeitsdatei | «Geladen (Arbeitsdatei).» | Arbeitsdatei |
| 3 «Öffnen …» Vorlage | «Vorlage als Kopie für Team 1 geladen. Die Vorlage selbst bleibt unverändert.» | Vorlage (als Kopie für das Team): vorlage.json |
| 4 Rückfrage «Ungespeicherte Änderungen» mit «Nein», dann «Öffnen …» Sicherung | «Geladen (Sicherung: team_mapping_20261229-151830-631017.json).» | Sicherung: … |
| 5 «Öffnen …», Dateidialog mit Esc abgebrochen | unverändert wie Schritt 4 | unverändert |
| 6 «Öffnen …» defekte Datei | Meldung «Nicht geladen»; Meldungszeile rot «Die Datei wurde nicht geladen. Der bisherige Stand bleibt.» mit Grund | unverändert (Sicherung) |
| 7 «Öffnen …» Datei von Team 2 | wie 6, Grund «Die Datei gehört zu Team 2; dieser Editor bearbeitet nur Team 1.» | unverändert |
| 8 Export auf vorhandene eigene Datei `eigen.json` | **genau eine** Rückfrage «Datei überschreiben» des Editors; nach «Ja» kein weiteres Fenster, Datei ersetzt | – |
| 9 Export auf aktive Konfiguration, Arbeitsdatei, Datei von Team 2 | je «Nicht exportiert» **ohne** Rückfrage; Prüfsumme jeder Zieldatei unmittelbar vorher und nachher gleich | – |
| 10 Strg+S (Tastatur, ein Druck) | gespeichert, Sicherung der vorherigen Fassung (Sicherungen 2 → 3) | Arbeitsdatei |
| 11 Schliessen und Neustart | «Arbeitsdatei geladen.», Zustand «gespeichert» | Arbeitsdatei |

- Geändert haben sich nur `eigen.json` (Schritt 8) und die Arbeitsdatei (Schritt 10, mit neuer Sicherung).
- Die Lücke aus 6c ist geschlossen: Diesmal wurde die Arbeitsdatei unmittelbar vor und nach dem abgelehnten Export
  geprüft.
- Den Ausgangswert von `eigen.json` belegt `praxis_hash_vorher.txt`. Der Eintrag direkt vor dem Export fehlt im Ablauf
  wegen eines Fehlers im Prüfskript (Namenskonflikt mit einem PowerShell-Alias).
- Die Bildschirmfotos liegen nur im Prüfordner, weil sie den Benutzerpfad zeigen.

**Vorkommnis:** Der erste Start der praktischen Prüfung lief ohne `--konfig`.
- Der Editor verwendete deshalb den echten Benutzerordner `%LOCALAPPDATA%\Transferarbeit-GA\bridge` und legte dort
  den Ordner `team1` mit einer leeren Sperrdatei `editor.lock` an (15:38 Uhr).
- Er wurde ohne Änderung geschlossen. Weitere Dateien entstanden nicht; `team3` blieb unberührt.
- Ordner und Sperrdatei wurden nach Freigabe des Auftraggebers am 29.12.2026 gelöscht. Vorher geprüft: Der Ordner
  enthielt nur die leere `editor.lock`. Danach enthält `bridge` wieder nur `team3`.

**Grenzen:** nur auf diesem PC geprüft, ohne KNX. Die Bildschirmaufnahmen BA-13 bis BA-15 und der Praxistest mit dem
zweiten Rechner sind offen. AP13 bleibt vorläufig.

## 6e. Test mit zweitem Rechner (Szenario L, 30.12.2026)

Nachweise: [nachweise/AP13/zweitrechner/](nachweise/AP13/zweitrechner/LIESMICH.md) (anonymisiert, mit
`SHA256SUMS.txt`). Grundlage waren der [Testplan](../planung/Testplan_Zwei_Rechner.md) und die
[Startanleitung](../planung/Zweitrechner_Startanleitung.md). Beide Dokumente sind zum Testergebnis **nicht nachgeführt**.

### 6e.1 Auftrag und Rahmen

- Durchgeführt wurde Szenario L (gemeinsames lokales WLAN). ZR-13 und Szenario I (Internet) sind ausgenommen (E-ZR-5).
- Die Testschritte liefen jeweils erst nach Freigabe des Auftraggebers.
- Vorgaben des Auftraggebers:
  - keine Firewall-, Router- oder VPN-Änderung ohne Freigabe;
  - Port 1883 nicht öffentlich freigegeben;
  - nur Testdaten.
- Rechner 2 hat ausschliesslich der Auftraggeber bedient. Auf Rechner 1 liefen Broker, Mitschnitt und Befehle über
  `scripts/zr_rechner1.ps1`; die Dozenten-Anwendung wurde teilweise per UI Automation bedient und ausgelesen.

### 6e.2 Testumgebung

| Rolle | Angaben |
|---|---|
| Rechner 1 (Lehrperson) | Test-Broker Mosquitto 2.1.4, vom Skript gestartet (nicht der Windows-Dienst); Mitschnitt mit `mosquitto_sub`; `dozent.exe` mit separater Test-Datenbank (`--db`); WLAN, 192.168.0.27, Netzwerkprofil «Öffentlich» (E-ZR-1) |
| Rechner 2 (Team 1) | `bridge.exe`, `editor.exe`, KNX Virtual; 192.168.0.23 |
| Netz | gemeinsames privates WLAN; eingehend nur TCP 1883 von 192.168.0.23 zum Programm `mosquitto.exe` (temporäre Firewall-Regel, vom Auftraggeber angelegt und nach dem Test entfernt) |
| KNX | KNX Virtual auf Rechner 2, ein Tunnel (G1); Kanal D7/ch1, Gruppenadressen 0/0/1 (Schalten) und 0/0/2 (Status), DPT 1.001 |

**Rechner 2** war eine virtuelle Maschine auf einem separaten, externen Notebook (Intel Pentium Gold), nicht auf
Rechner 1 (vom Auftraggeber am 30.12.2026 bestätigt). Virtualisierungssoftware und Windows-Version von Rechner 2 sind
**nicht dokumentiert**.

Technische Befunde, ohne weitere Schlüsse:

- Beide Rechner weisen denselben Computernamen aus.
- Rechner 2 meldet einen anderen Namen des Netzwerkadapters als Rechner 1. Auf eine bestimmte Adaptertechnik lässt sich
  daraus nicht schliessen.

### 6e.3 Zeitbasis

- Zeiten in diesem Kapitel gelten nach der Uhr von Rechner 1, wenn nicht anders angegeben.
- Die Uhr von Rechner 2 ging **6,4 bis 6,5 s** nach (gemessen über `bridge.log` und Broker-Log in ZR-10 und ZR-11). Die
  Ursache ist **ungeklärt**; ein Zusammenhang mit der VM ist lediglich möglich.
- Das Broker-Log hat Sekundenauflösung, der Mitschnitt Bruchteile von Sekunden.

### 6e.4 Ergebnisse je Testfall

| Testfall | Ergebnis | Kernzeitpunkte und Werte |
|---|---|---|
| ZR-0, ZR-1 | bestanden | EXE-Prüfsummen auf Rechner 2 «OK»; TCP 1883 von Rechner 2 erreichbar |
| ZR-2 | **nicht nachgewiesen**: kein Testnachweis (Entscheid des Auftraggebers vom 30.12.2026, 6e.6) | – |
| ZR-3, ZR-4 | bestanden | Bridge verbunden 10:11:34, Abo `/set` 10:13:34; Anzeige «Team 1 · Bridge online» in der Dozenten-Anwendung |
| ZR-5, ZR-6 | bestanden | MQTT → KNX und KNX → MQTT; direkte Schaltungen in KNX Virtual: `status` ON 11:24:03.562, OFF 11:25:07.315; Anzeige im Reiter «Zustände» |
| ZR-7 | bestanden | Zuordnung im Editor deaktiviert und übernommen (Angabe Auftraggeber): Abo entfernt 10:29:43; `ON` 10:30:22 nicht an die Bridge zugestellt, kein Telegramm (Angabe Auftraggeber); wieder aktiviert: Abo erneuert 10:31:22 |
| ZR-8 | bestanden | Bridge beendet: `offline` und DISCONNECT 10:34:15; Neustart: wieder verbunden 10:35:01 |
| ZR-9 | bestanden | `offline` 10:49:28; Neustart von Rechner 2, IP-Adresse unverändert; wieder verbunden 10:57:01; Teamdateien vor und nach dem Neustart gleich |
| ZR-10 | bestanden | Test-Broker hart beendet 11:29:32, neu gestartet 11:29:43; Bridge 11:29:44 ohne Eingriff wieder verbunden, keine Nachlieferung; `ON` 11:30:48 und `OFF` 11:31:35 je genau ein Telegramm (Angabe Auftraggeber) |
| ZR-11 | **bestanden mit Befund** (Entscheid Auftraggeber 30.12.2026) | Broker-Zeitüberschreitung 11:48:06, Bridge 11:48:17 wieder verbunden; `bridge.log`: getrennt 11:48:03.45, verbunden 11:48:10.59 (Uhr Rechner 2) |
| ZR-12 | bestanden | Unterbruch 12:04:05.295 bis 12:05:45.469 (Uhr Rechner 2, `Get-Date`) = 100,2 s; letztes Keepalive 12:03:56, Zeitüberschreitung 12:04:41 (45 s); `offline` in der Dozenten-Anwendung; wieder verbunden 12:06:17, kein Telegramm beim Wiederverbinden (Angabe Auftraggeber); `ON` 12:06:55.401 → `status` nach 144 ms; direkte Schaltung `status` OFF 12:06:58.665 |
| ZR-13 | ausgenommen (Szenario I) | – |
| ZR-14 | gemessen | 10 Befehle; Set → Status 75 bis 130 ms, Mittel 101,5 ms; je eine `/set`- und eine `/status`-Zeile |
| ZR-15 | bestanden | Import und Export der Teamdatei auf Rechner 1; Teamdateien auf Rechner 2 vorher und nachher gleich |
| ZR-16 | bestanden, mit Einschränkung (6e.6) | Bridge sauber abgemeldet 12:09:29; Dozenten-Anwendung beendet 12:11:38; Aufräumprotokolle 12:11:54 und 12:12:47 (Port 1883 frei, Firewall-Regel entfernt); Teamdateien «nachher» gleich wie alle früheren Stände |

### 6e.5 Befunde und Vorkommnisse

- **ZR-11:**
  - Schon ein kurzer Unterbruch kann am Broker zu einer Zeitüberschreitung mit `offline` für rund 11 s führen, je
    nachdem, ob ein Keepalive in den Unterbruch fällt.
  - Die Bridge erkannte den Abbruch erst nach dem Broker.
  - Die notierten Aus- und Einschaltzeiten liegen rund 20 s nach dem Abbruch im `bridge.log`; die genaue Zuordnung ist
    nicht belegt. In ZR-12 wurden deshalb Zeitmarken mit `Get-Date` genommen.
- **ZR-11 und ZR-12:** Der Unterbruch wurde durch Ausschalten der Netzwerkverbindung **innerhalb der VM** erzeugt. Ein
  Ausfall des Funknetzes ist damit nicht nachgewiesen.
- **`scripts/zr_rechner2.ps1`:**
  - Beim Aufruf mit `-File` blieb unter Windows PowerShell 5.1 der Standardwert von `-Ordner` leer. Im Test wurde
    deshalb immer `-Ordner` angegeben.
  - Nach dem Test korrigiert (F-9c): Der Standardwert wird erst im Skriptkörper gesetzt.
  - Die Korrektur ist nur **lokal geprüft** und noch **nicht auf Rechner 2 eingesetzt**; die Kopie im Übergabeordner
    und die Fassung auf Rechner 2 sind die alte Fassung.
- **ZR-15, Vorkommnis:**
  - Der Dialog «Speichern unter» der Dozenten-Anwendung übernahm den per Automatisierung gesetzten Pfad nicht und
    speicherte den Export in einem Ordner des Benutzers ausserhalb des Projekts.
  - Die Datei wurde in den Testordner kopiert und am Fehlort nach Prüfsummenvergleich und Freigabe gelöscht.
- **`rechner1/gesendet.txt`, gemischte Kodierung:**
  - Die ersten 16 Zeilen sind UTF-16 LE.
  - Die letzte Zeile (`ON` von ZR-12) wurde aus einer anderen Shell-Sitzung als ASCII angehängt.
  - Die Datei ist byte-genau übernommen; die letzte Zeile stimmt inhaltlich mit dem ZR-12-Auszug überein.
- **`dozent.log`:** Das Protokoll der Dozenten-Anwendung im Benutzerordner besteht weiterhin und wurde durch den
  Testbetrieb ergänzt. Es ist nicht Teil der Ablage.
- **ZR-8:** Die Angabe zum Startbefehl beim Neustart ist in einer eigenen Korrekturdatei präzisiert; der Auszug blieb
  unverändert.

### 6e.6 Einschränkungen

- **ZR-16:** Für den Mosquitto-Dienst (gestoppt, «Manuell») und das Netzwerkprofil nach dem Test liegt **keine eigene
  Nachweisdatei** vor. Die Prüfung am 30.12.2026 um 12:12 auf Rechner 1 ist nur hier vermerkt; Dienststatus und
  Netzwerkprofil nach dem Test sind damit **nicht belegt**. Die Vorprüfung (`rechner1/rechner1_vorpruefung_*.txt`,
  09:46 Uhr) zeigt nur den Zustand vor dem Test. Die Lücke ist als dokumentierte Einschränkung akzeptiert (Entscheid
  des Auftraggebers vom 30.12.2026); keine nachträgliche Rekonstruktion, keine Wiederholung. Belegt bleiben die übrigen
  ZR-16-Ergebnisse aus 6e.4.
- **ZR-2** (Negativtest): **nicht nachgewiesen**; es liegt kein ZR-2-Testnachweis vor. Die ursprüngliche VM ist gelöscht;
  eine neue VM und ein Ersatztest sind nicht freigegeben. Ein Test in einer neuen VM wäre ein neuer Test in einer
  anderen Umgebung und könnte den ursprünglichen Nachweis nicht ersetzen (Entscheid des Auftraggebers vom 30.12.2026).
- **ZR-13 und Szenario I:** ausgenommen, also offen.
- **«Genau ein Telegramm»** (ZR-5, ZR-10, ZR-14):
  - Belegt durch je eine `/set`- und `/status`-Zeile in Mitschnitt und Broker-Log.
  - Dazu kommen die Angaben des Auftraggebers zum KNX-Monitor der Bridge und zu KNX Virtual.
  - Ein unabhängiger Busmonitor fehlt (wie V-AP9-8).
- **Rechner 2:** Virtualisierungssoftware und Windows-Version nicht dokumentiert. Computername und Adaptername sind nur
  technische Befunde.
- **ZR-11:** Die Zuordnung der notierten Zeiten zum Abbruch ist nicht belegt.
- **ZR-11 und ZR-12:** Unterbruch innerhalb der VM, kein nachgewiesener Ausfall des Funknetzes.
- **ZR-14:** Die Messwerte gelten nur für die dokumentierte Testumgebung (Rechner 2 als VM auf dem genannten Notebook,
  WLAN). Sie sind keine allgemeine Leistungsangabe.
- **Uhrabweichung:** Ursache ungeklärt.
- **Umfang:**
  - nur ein Team, ein Tunnel und ein Rechnerpaar im privaten WLAN;
  - kein Schulnetz;
  - kein Mehr-PC-Betrieb mit mehreren Teams.
  - OP-9c/E1 (getrennte Dozenten- und Team-PCs) bleibt **nicht nachgewiesen** (Entscheid des Auftraggebers vom
    30.12.2026): Geprüft ist ein separater Rechner für ein Team; der Betrieb mit mehreren Teams bzw. mehreren Team-PCs
    ist nicht nachgewiesen.
- **Angaben des Auftraggebers:** Ein Teil der Beobachtungen auf Rechner 2 beruht auf seinen Angaben und ist in den
  Auszügen so gekennzeichnet: Anzeigen von Bridge und Editor, Zustand und Monitor in KNX Virtual, Zeitmarken.
- **F-9c:** nur lokal geprüft (6e.5).

### 6e.7 Nachbearbeitung

- **F-9a entfällt:** Rechner 2 nicht aufgeräumt, VM wird nach dem Test gelöscht (Entscheid Auftraggeber 30.12.2026).
- **F-9b:** Nachweise anonymisiert in die Ablage übernommen; die Originale bleiben ausserhalb des Repositorys.
- **F-9c:** Korrektur von `scripts/zr_rechner2.ps1` (6e.5).
- **Offen (F-9e):** lokale Reste des Tests auf Rechner 1; nicht freigegeben.

### 6e.8 Wirkung auf AP13

- Die Teamdateien auf Rechner 2 waren in allen Messpunkten gleich: vor und nach dem Neustart (ZR-9), vor und nach
  Import und Export der Lehrperson (ZR-15) und am Ende (ZR-16).
- AP13 bleibt **vorläufig**. Die Abnahme und die Bildschirmaufnahmen BA-13 bis BA-15 sind offen.
- *Nachtrag 30.12.2026:* AP13 ist formell abgenommen mit dokumentierten Restpunkten und Einschränkungen (Kapitel 12).
  Die gelöschte VM von Rechner 2 steht für weitere Prüfungen nicht mehr zur Verfügung; die Nachweise dieses Kapitels
  bleiben unverändert.

## 7. Dokumentation

| Dokument | Änderung |
|---|---|
| [team_editor.md](../bedienung/team_editor.md) | **neu:** Anleitung für die Teams |
| [dozent.md](../bedienung/dozent.md) | Hinweis am Anfang; neues Kapitel 4.10 (Datenhoheit, Austausch mit den Teams) |
| [bridge.md](../bedienung/bridge.md) | Kapitel 1 und 7.3: Datei aus dem Mapping-Editor; Verweis in Kapitel 11 |
| [installation.md](../bedienung/installation.md) | neues Kapitel 4.6; Ablageorte 5.1; Sicherung 5.2; Kurzfassung 8 |
| [einschraenkungen.md](../bedienung/einschraenkungen.md) | neues Kapitel 8 (AP13-1 bis -8) |
| [bilder/LIESMICH.md](../bedienung/bilder/LIESMICH.md) | Aufnahmeaufträge BA-13 bis BA-15 (offen) |
| [gesamtarchitektur.md](../architektur/gesamtarchitektur.md) | Komponente Mapping-Editor, Modulstruktur, Datenhaltung, neues Kapitel 6.3a (Datenfluss) |
| [entscheidungsprotokoll.md](../architektur/entscheidungsprotokoll.md) | E37 (Übersicht, Verlauf, Einzelheiten) |
| [tests/LIESMICH.md](../../tests/LIESMICH.md) | Bereich `tests/editor` in 2, 3.1 und 3.2 |
| README, `CLAUDE.md` | AP13-Zeile, Struktur (4), Projektstand (8) |
| Planung | Restarbeitsplanung, Abschluss-Checkliste, Schlussabnahme-Vorlage |
| AP11, AP12 | Nachträge zur Wirkung von AP13 |

## 8. Abnahmekriterien (Konzept V-AP13-1 bis -9)

| Nr. | Kriterium | Stand |
|---|---|---|
| V-AP13-1 | alle Bearbeitungsfunktionen aus Auftrag 2 in Modell und Oberfläche automatisiert nachgewiesen | erfüllt (Kapitel 3; Prüfpunkte 1–6) |
| V-AP13-2 | ungültige Eingaben und Dateien abgelehnt, nichts gespeichert | erfüllt (Prüfpunkte 5 und 12; Gleichwertigkeit mit der Bridge) |
| V-AP13-3 | gespeicherte Datei wird von der echten Bridge-Übernahme angenommen und ist nach einem Neustart aktiv | erfüllt: offline mit dem echten Übernahmebaustein (Prüfpunkte 7 und 8) und real mit `bridge.exe` am lokalen Broker, ohne KNX (Kapitel 6a.3, Schritte 11–16 und 24). Zusätzlich im Zweitrechner-Test: Übernahme einer geänderten Team-Mapping-Datei durch `bridge.exe` auf Rechner 2 (ZR-7; Bedienhandlung gemäss Auftraggeberangabe, Ab- und Neuanmeldung des `/set`-Abonnements im Broker-Mitschnitt belegt). Nach Neustart ist die aktive Übernahme durch das erneute Abonnement und die unveränderten Prüfsummen lediglich indiziert (ZR-9). |
| V-AP13-4 | Teamtrennung und unveränderte Vorlage nachgewiesen | erfüllt (Prüfpunkte 9 und 10) |
| V-AP13-5 | Dozenten-Import einer Teamdatei aus dem Editor funktioniert | erfüllt (Prüfpunkt 11) |
| V-AP13-6 | Konflikte, Sicherung und Wiederherstellung nachgewiesen | erfüllt (Prüfpunkt 12; EXE-Schritte 7 und 8) |
| V-AP13-7 | Regression SA-3 zweimal grün (sechs Bereiche), bestehende Tests unverändert | erfüllt (Kapitel 9; erneut nach P-1 in 6b und nach P-3 in 6d mit je zweimal 1457 bzw. 1463 OK) |
| V-AP13-8 | Editor-EXE gebaut und gestartet; Grenzen dokumentiert | erfüllt (Kapitel 6; Knöpfe und Abläufe praktisch bedient in 6a.3; Strg+S mit einem Druck in 6a.2; Neubau mit P-1 und P-3 geprüft in 6d; Grenzen dort und in einschraenkungen.md 8); zusätzlich liefen `editor.exe` und `bridge.exe` im Zweitrechner-Test auf Rechner 2 (Kapitel 6e; Bedienung des Editors laut Angabe des Auftraggebers) |
| V-AP13-9 | Bedienungsanleitung für Teams, Nachführung Dozent, Bridge, Installation, Architektur und Planung | erfüllt (Kapitel 7). Bildschirmaufnahmen nennt das Kriterium nicht ([Konzept](AP13_konzept_team_editor.md)); die Aufnahmen BA-13 bis BA-15 fehlen noch als nachgelagerte Dokumentationsergänzung (Kapitel 12) |

## 9. Schlussregression SA-3 nach AP13

Durchgeführt am 29.12.2026 mit `werkzeug/lauf.sh` ([Nachweise](nachweise/AP13/LIESMICH.md) `sa3/`), nach Abschluss
aller Codeänderungen (einschliesslich Strg+S):

| Prüfung | Lauf 1 | Lauf 2 |
|---|---|---|
| `tests/grundlagen` | 312 OK | 312 OK |
| `tests/bridge` | 539 OK | 539 OK |
| `tests/gui` | 146 OK | 146 OK |
| `tests/dozent` | 315 OK | 315 OK |
| `tests/simulator` (`test_[pst]*.py`) | 36 OK | 36 OK |
| `tests/editor` (neu) | 109 OK | 109 OK |
| **Summe** | **1457 OK** | **1457 OK** |

- GUI-Selbsttest der Dozenten-Anwendung: 103/103 bestanden.
- `pip check`: «No broken requirements found.»
- Statische Prüfungen (`tests/LIESMICH.md` 3.3): 33 OK.
- Die fünf bestehenden Bereiche zeigen dieselben Zahlen wie SA-3 nach AP10 (1348); hinzu kommen die 109 Editor-Tests.
- Prüfsummen: AP7.7 96/96, AP9 169/169 (Manifestformat mit Grösse), AP11 33/33, S4 26/26, AP10 22/22, AP13 19/19.
- Geschützte Bereiche: SHA-256 der ETS-Datei unverändert; Sammelprüfsumme `bewertung/` unverändert; `git diff
  051a377 -- src tests config original` zeigt nur die AP10-Änderung in `src/dozent/prozesse.py` und die
  Nachführung von `tests/LIESMICH.md`, neu sind `src/editor/`, `tests/editor/` und der AP10-Test.

V-AP13-7 ist damit **erfüllt**.

## 10. Offene Punkte und Grenzen

- **Abnahme AP13** durch den Auftraggeber: erfolgt am 30.12.2026 mit dokumentierten Restpunkten und Einschränkungen
  (Kapitel 12). Die folgenden Grenzen gelten unverändert.
- `.gitattributes`: Regel für `nachweise/AP13/` ergänzt und im frischen Klon geprüft (Kapitel 6a.1).
- Befunde P-1 und P-3 behoben (Kapitel 6b und 6d); `editor.exe` mit beiden Behebungen neu gebaut und geprüft (Kapitel 6d,
  Build 15:36 Uhr, `%LOCALAPPDATA%\Temp\transferarbeit_exe_ap13c`).
- Vorkommnis aus 6d (Ordner `team1` mit leerer `editor.lock` im echten Benutzerordner): nach Freigabe gelöscht, erledigt.
- Test mit zweitem Rechner: Szenario L am 30.12.2026 durchgeführt (Kapitel 6e,
  [Nachweise](nachweise/AP13/zweitrechner/LIESMICH.md)). Offen: ZR-13 und Szenario I. ZR-2 bleibt nicht nachgewiesen
  (kein Testnachweis, kein Ersatztest; Entscheid des Auftraggebers vom 30.12.2026, Kapitel 6e.6). Für ZR-16
  fehlt eine Nachweisdatei zu Dienst und Netzwerkprofil; das ist als dokumentierte Einschränkung akzeptiert (Entscheid
  des Auftraggebers vom 30.12.2026, Kapitel 6e.6). [Testplan](../planung/Testplan_Zwei_Rechner.md) und
  Startanleitung sind nicht nachgeführt.
- **Bildschirmaufnahmen** BA-13 bis BA-15 (Aufnahme und Freigabe MN-1 durch den Auftraggeber).
- Real geprüft seit der Nachprüfung (Kapitel 6a): Übernahme mit `bridge.exe` am lokalen Broker und die wesentlichen
  Knöpfe der EXE. Weiterhin nicht geprüft: realer KNX-Bus (im Zweitrechner-Test nur KNX Virtual), andere PCs ausser dem
  zweiten Rechner aus Kapitel 6e (VM auf separatem Notebook, privates WLAN; andere Windows-Versionen und Schulnetz
  ungeprüft), Skalierung über 100 % (einschraenkungen.md Kapitel 8).
- Die Teamkopie der Lehrperson wird nicht automatisch abgeglichen (E37, E4).
- Ist-Aufwand **nicht erfasst** (E-R-3).

## 11. Bestätigung Teamtrennung und Datenhoheit

- Der Editor schreibt nur im Teamordner des beim Start angegebenen Teams: Arbeitsdatei, Sicherungen, Sperre; Exporte
  nur an einen vom Team gewählten Ort und nie auf geschützte Ziele (Tests Prüfpunkte 9 und 12, EXE-Schritt 14).
- Die aktive Konfiguration schreibt weiterhin nur die Bridge, die Datenbank nur die Dozenten-Anwendung (statische
  Prüfung; EXE-Schritt 12; Prüfpunkt 10).
- Die Datei des Teams ist massgebend: Weder Export noch Import der Lehrperson ändern sie; eine Datei der Lehrperson
  ersetzt sie nur nach Rückfrage und mit Sicherung (Prüfpunkte 11 und 12).

## 12. Abnahme (30.12.2026)

**Entscheid des Auftraggebers** (Entscheid F-3, 30.12.2026): «AP13 wird mit ausdrücklich dokumentierten Restpunkten
und Einschränkungen formell abgenommen.»

**Abnahme AP13.** Der Mapping-Editor der Teams (`src/editor/`, `editor.exe`; Entscheid E37) wurde am 29.12.2026
umgesetzt und auf dem Testrechner geprüft: Editor-Tests 115/115, Schlussregression SA-3 zweimal 1463 OK,
GUI-Selbsttest 103/103, EXE-Prüfung 14/14, Befunde P-1 und P-3 behoben (Kapitel 6d). Die Abnahmekriterien V-AP13-1
bis V-AP13-9 sind erfüllt (Kapitel 8). Die Bildschirmaufnahmen BA-13 bis BA-15 fehlen noch; sie sind eine
Dokumentationslücke und nicht Bestandteil von V-AP13-9. Im Zweitrechner-Test vom 30.12.2026 (Szenario L, Kapitel 6e)
liefen `editor.exe` und `bridge.exe` auf einem zweiten Rechner (VM auf separatem Notebook, inzwischen gelöscht) für ein
Team mit KNX Virtual. Die Bedienung des Editors auf Rechner 2 beruht auf der Angabe des Auftraggebers; die Übernahme
der geänderten Mapping-Datei durch die Bridge ist im Broker-Mitschnitt belegt (ZR-7); die aktive Übernahme nach dem
Neustart ist lediglich indiziert (ZR-9). Die Nachweise dieses Tests sind abschliessend; die gelöschte VM steht für
weitere Prüfungen nicht zur Verfügung.

Formell abgenommen mit dokumentierten Restpunkten und Einschränkungen durch den Auftraggeber am 30.12.2026
(Entscheid F-3).

Die Abnahme ist keine Mehrteam-, System- oder Produktivabnahme.

| Punkt | Festlegung |
|---|---|
| V-AP13-1 bis V-AP13-8 | erfüllt (Kapitel 8) |
| V-AP13-9 | erfüllt (Kapitel 7 und 8). Das Konzept nennt Bildschirmaufnahmen nicht als Bestandteil des Kriteriums; V-AP13-9 gilt deshalb nicht wegen der fehlenden Abbildungen als teilweise unerfüllt |
| BA-13 bis BA-15 | **Restpunkt, nachgelagerte Dokumentationsergänzung**: Dokumentationslücke; die dargestellten Funktionen sind durch Tests (Prüfpunkte 1–6) und praktische Bedienung (Kapitel 6a.3) nachgewiesen. Aufnahme und Sichtfreigabe (MN-1) offen; die Erstellung ist noch nicht freigegeben ([bilder/LIESMICH.md](../bedienung/bilder/LIESMICH.md); [einschraenkungen.md](../bedienung/einschraenkungen.md) AP13-8) |
| Zweitrechner-Test, offene Punkte | **Restpunkte:** ZR-2 nicht nachgewiesen (kein Testnachweis; kein Ersatztest in einer neuen VM, Entscheid des Auftraggebers vom 30.12.2026); ZR-13 und Szenario I ausgenommen; ZR-16 ohne eigene Nachweisdatei zu Dienst und Netzwerkprofil, als dokumentierte Einschränkung akzeptiert (Entscheid des Auftraggebers vom 30.12.2026; Dienststatus und Netzwerkprofil nach dem Test nicht belegt) (Kapitel 6e.6, 10) |
| Zweitrechner-Test, Grenzen | ein Team, ein Tunnel, ein Rechnerpaar im privaten WLAN; KNX Virtual statt realem Bus; Teile der Beobachtungen auf Rechner 2 beruhen auf Angaben des Auftraggebers; Windows-Version und Virtualisierungssoftware von Rechner 2 nicht dokumentiert; VM gelöscht, nachträgliche Prüfung nicht möglich (Kapitel 6e.6) |
| Nicht geprüft | realer KNX-Bus, Schulnetz, weitere PCs, andere Windows-Versionen, Skalierung über 100 % (Kapitel 10; [einschraenkungen.md](../bedienung/einschraenkungen.md) AP13-5 und AP13-7) |
| Teilweise nachgewiesen | einzelne Bedienelemente nur in Tk-Tests: «Nach unten», «Paar entfernen», «Abbrechen» im Zuordnungsdialog, Konfliktdialog, andere DPT als 1.001 ([einschraenkungen.md](../bedienung/einschraenkungen.md) AP13-6) |
| Bewusste Grenzen | Wirkung erst nach «Mapping-Datei übernehmen …» in der Bridge (AP13-1, E37); kein automatischer Abgleich der Teamkopie der Lehrperson (AP13-2, E37, E4); weitere Grenzen AP13-3 und AP13-4 |
| Mehrteam- und Mehr-PC-Betrieb (E1) | nicht Gegenstand dieser Abnahme; E1 bleibt **nicht nachgewiesen** (Entscheid des Auftraggebers vom 30.12.2026): geprüft ist ein separater Rechner für ein Team, nicht der Betrieb mit mehreren Teams bzw. Team-PCs (Kapitel 6e.6) |
| Weitere Restpunkte | Testplan und Startanleitung zum Zweitrechner-Test nicht nachgeführt (Kapitel 10); nicht committet (Commit und Push nicht freigegeben) |

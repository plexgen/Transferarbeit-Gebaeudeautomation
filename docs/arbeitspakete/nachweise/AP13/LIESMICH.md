# Nachweise AP13 (Mapping-Editor der Teams) und SA-3

| | |
|---|---|
| **Stand** | 29.12.2026: Bau der Editor-EXE, EXE-Prüfung und Schlussregression SA-3 mit sechs Bereichen durchgeführt; danach Nachprüfung (Protokoll Kapitel 6a): `.gitattributes` im frischen Klon, Ursache Strg+S, praktische Bedienung und Übernahme mit `bridge.exe`; Behebung P-1 mit SA-3 und Neubau (Kapitel 6b, 6c); Behebung P-3 mit SA-3 und Neubau (Kapitel 6d); nicht committet |
| **Protokoll** | [AP13_team_mapping_editor.md](../../AP13_team_mapping_editor.md) |
| **Konzept** | [AP13_konzept_team_editor.md](../../AP13_konzept_team_editor.md) |
| **Prüfumgebung** | `%LOCALAPPDATA%\Temp\transferarbeit_exe_ap13\` (Build und EXE-Prüfung, Prüfordner `pruefung\daten`), `%LOCALAPPDATA%\Temp\transferarbeit_ap13\sa3\` (SA-3) sowie `…\transferarbeit_ap13\gitattr_pruefung\`, `…\strg_s\` und `…\real\` (Nachprüfung, mit Bildschirmfotos); `…\transferarbeit_exe_ap13b\` (Neubau P-1), `…\transferarbeit_exe_ap13c\` (Neubau P-3, Prüfordner `pruefung\daten` und `praxis`, mit Bildschirmfotos) und `…\transferarbeit_ap13_p3\` (Korrektur P-3: Vorher-Stände, Gegenprobe, SA-3); ausserhalb des Repositorys, nicht versioniert |

## 1. Inhalt

| Pfad | Inhalt |
|---|---|
| `bau/bau_editor.txt` | PyInstaller-Bauprotokoll der Editor-EXE (29.12.2026, 12:25 Uhr; zweiter Build mit Strg+S) |
| `bau/build_bestand.txt` | Bestandsaufnahme des geprüften Builds ohne Neubau: Dateien, Grösse, Pflichtdatei, SHA-256 der EXE, Suche nach eingebetteten Pfaden, Kennzahlen des Bauprotokolls |
| `exe_pruefung/ergebnis.txt` | Ergebnis des letzten EXE-Prüflaufs (14/14); frühere Läufe sind nur im Protokoll Kapitel 6 beschrieben, ihre Ausgaben wurden vom jeweils nächsten Lauf überschrieben |
| `sa3/lauf1_*.txt`, `sa3/lauf2_*.txt` | Regression, sechs Bereiche (grundlagen, bridge, gui, dozent, simulator, editor), zweimal |
| `sa3/gui_selbsttest.txt`, `sa3/pip_check.txt`, `sa3/statisch.txt`, `sa3/zusammenfassung.txt` | GUI-Selbsttest, `pip check`, statische Prüfungen, Exit-Codes aller Schritte |
| `werkzeug/exe_pruefung.ps1` | EXE-Prüfung (PowerShell 5.1, UTF-8 mit BOM); verwendet das AP10-Werkzeug [`uia.ps1`](../AP10/werkzeug/uia.ps1) unverändert |
| `werkzeug/pruefe_json.py` | Inhaltsprüfung einer Teamdatei wie die Bridge (Format 1, Team) für die EXE-Prüfung |
| `werkzeug/lauf.sh` | Ablauf von SA-3 (wie AP10, um den Bereich `editor` ergänzt) |
| `werkzeug/strg_s_diagnose.ps1` | Nachprüfung Strg+S: je genau ein Tastendruck, nur bei nachweislich vorderem Editor-Fenster; `SendKeys` und `keybd_event` im Vergleich (UTF-8 mit BOM) |
| `werkzeug/bedienen.ps1` | Praktische Bedienung der Tk-Oberflächen: Bildschirmfoto, Mausklick, Tastatur; Eingaben nur an den geprüften Prozess (UTF-8 mit BOM) |
| `gitattr/klon_pruefung.txt` | Wirkung der Regel `nachweise/AP13/** -text`: zwei Prüf-Repositorys mit und ohne Regel, frischer Klon mit `core.autocrlf=true` |
| `strg_s/lauf1.txt` bis `lauf3.txt` | Ausgaben von `strg_s_diagnose.ps1` mit der Editor-EXE; Lauf 1 mit der ersten Fassung des Werkzeugs (nur `SendKeys`), Lauf 2 mit Fall D, Lauf 3 mit den Fällen A und E (heutige Fassung) |
| `strg_s/spur_tk.log` | Tk-Ereignisse der Python-Fassung des Editors während eines Laufs (Hilfsskript ohne Codeänderung, nicht versioniert): Ursache Num Lock |
| `praxis/bridge.log` | Protokoll der `bridge.exe` (Team 1) während der Praxisprüfung: zwei Übernahmen, Neustart, MQTT-Befehle |
| `praxis/mosquitto.log` | Protokoll des eigenen Brokers (`-v`, nur `127.0.0.1`): Abos und Abbestellung der Bridge |
| `praxis/team_mapping.json`, `praxis/aktive_konfiguration.json`, `praxis/team1_export.json`, `praxis/bridge.json` | Endstand der Dateien im Teamordner bzw. des Exports, byteweise unverändert |
| `praxis/sicherungen_liste.txt` | Namen der Sicherungen im Teamordner am Ende der Praxisprüfung |
| `sa3_p1/lauf1_*.txt`, `sa3_p1/lauf2_*.txt`, `sa3_p1/gui_selbsttest.txt`, `sa3_p1/pip_check.txt`, `sa3_p1/statisch.txt`, `sa3_p1/zusammenfassung.txt` | SA-3 erneut nach der Behebung von P-1 (Protokoll Kapitel 6b); Ablauf wie `werkzeug/lauf.sh`, nur mit dem Rohdatenordner `sa3_p1` |
| `neubau_p1/bau_editor.txt`, `neubau_p1/build_bestand.txt` | Neubau von `editor.exe` mit der Behebung P-1 (15:14 Uhr, Zielordner `%LOCALAPPDATA%\Temp\transferarbeit_exe_ap13b`): Bauprotokoll und Bestandsaufnahme (Protokoll Kapitel 6c) |
| `neubau_p1/exe_inhalt.txt` | Inhalt des gebündelten Moduls `editor.fenster` im Neubau und im ersten Build (`confirmoverwrite`, Bytecode-Vergleich) |
| `neubau_p1/exe_pruefung_ergebnis.txt`, `neubau_p1/strg_s_lauf.txt` | `exe_pruefung.ps1` (14/14) und `strg_s_diagnose.ps1` mit dem Neubau |
| `neubau_p1/praxis_ablauf.txt`, `neubau_p1/praxis_hash_vorher.txt`, `neubau_p1/praxis_hash_nachher.txt` | Praktische Prüfung des Neubaus (Speichern, Export mit Überschreiben und geschützten Zielen, Öffnen, Neustart) mit Prüfsummen der Dateien vorher und nachher |
| `werkzeug/exe_inhalt.py` | liest `editor.fenster` aus dem Programmarchiv einer EXE und vergleicht `_speichern_dialog` mit dem Quelltext |
| `sa3_p3/lauf1_*.txt`, `sa3_p3/lauf2_*.txt`, `sa3_p3/gui_selbsttest.txt`, `sa3_p3/pip_check.txt`, `sa3_p3/statisch.txt`, `sa3_p3/zusammenfassung.txt` | SA-3 nach der Behebung von P-3 (Protokoll Kapitel 6d), zweimal 1463 OK; Ablauf wie `werkzeug/lauf.sh`, nur mit dem Rohdatenordner `sa3_p3` |
| `neubau_p3/fenster_p3.diff`, `neubau_p3/test_fenster_p3.diff` | Änderung in `src/editor/fenster.py` (P-3) und die 6 neuen Tests in `tests/editor/test_fenster.py` |
| `neubau_p3/editor_tests.txt`, `neubau_p3/gegenprobe_alter_stand.txt` | alle Editor-Tests nach P-3 (115 OK); die neuen Tests gegen den alten Stand in einer Kopie (4 von 6 fehlgeschlagen, wie erwartet) |
| `neubau_p3/bau_editor.txt`, `neubau_p3/build_bestand.txt` | Neubau von `editor.exe` mit P-1 und P-3 (15:36 Uhr, Zielordner `%LOCALAPPDATA%\Temp\transferarbeit_exe_ap13c`): Bauprotokoll und Bestandsaufnahme |
| `neubau_p3/build_bestand_korrektur.txt` | Korrektur zu `build_bestand.txt`: dort ist die SHA-256 von `editor.exe` durch die Maskierung von `sha256sum` verfälscht (führendes «\», letztes Zeichen fehlt); richtiger Wert `7d35bcca…cefb672` wie im Protokoll Kapitel 6d. `build_bestand.txt` bleibt unverändert |
| `neubau_p3/exe_inhalt.txt` | P-1, P-3 und Bytecode aller Funktionen von `editor.fenster` in den drei Builds (`…_ap13c`, `…_ap13b`, `…_ap13`) |
| `neubau_p3/exe_pruefung_ergebnis.txt`, `neubau_p3/exe_pruefung_lauf1_ohne_pythonpath.txt` | `exe_pruefung.ps1` mit dem Neubau: 14/14; erster Lauf 12/14 wegen fehlendem `PYTHONPATH` für `pruefe_json.py` (Werkzeug, nicht EXE) |
| `neubau_p3/praxis_ablauf.txt`, `neubau_p3/praxis_hash_vorher.txt`, `neubau_p3/praxis_hash_nachher.txt` | Praktische Prüfung des Neubaus: Öffnen von Exportdatei, Arbeitsdatei, Vorlage und Sicherung, Abbruch, zwei Ladefehler, Export mit Überschreiben und auf geschützte Ziele, Strg+S, Neustart |
| `werkzeug/exe_inhalt_p3.py` | wie `exe_inhalt.py`, zusätzlich P-3 und Bytecode-Vergleich aller Funktionen |
| `zweitrechner/` | Test mit zweitem Rechner (Szenario L, 30.12.2026, Protokoll Kapitel 6e): eigene Ablage mit [LIESMICH.md](zweitrechner/LIESMICH.md) und eigener `SHA256SUMS.txt`; in der `SHA256SUMS.txt` dieses Ordners nicht erfasst |
| `SHA256SUMS.txt` | SHA-256 der Dateien in `bau/`, `exe_pruefung/`, `sa3/`, `gitattr/`, `praxis/`, `strg_s/`, `sa3_p1/`, `neubau_p1/`, `neubau_p3/` und `sa3_p3/` (84 Einträge; die ersten 19 unverändert, am 29.12.2026 angehängt: 12 für die Nachprüfung, 16 für `sa3_p1/`, 8 für `neubau_p1/`, 12 für `neubau_p3/`, 16 für `sa3_p3/`, 1 Korrektur in `neubau_p3/`); nicht aufgeführt sind `LIESMICH.md`, `werkzeug/` und `SHA256SUMS.txt` |

Prüfen im Ordner `docs/arbeitspakete/nachweise/AP13/` mit `sha256sum -c SHA256SUMS.txt`.

**Aufruf der EXE-Prüfung** (Beispiel; `$b` = Prüfordner, `$projekt` = Projektordner):

```powershell
$env:PYTHONPATH = "$projekt\src"
powershell -NoProfile -ExecutionPolicy Bypass -File werkzeug\exe_pruefung.ps1 -Exe "$b\dist\editor\editor.exe" `
  -Basis "$b\pruefung\daten" -Vorlage "$b\pruefung\vorlage_team1.json" -Aktiv "$b\pruefung\aktiv_team2.json" `
  -Uia "$projekt\docs\arbeitspakete\nachweise\AP10\werkzeug\uia.ps1" `
  -Python "$env:USERPROFILE\venvs\transferarbeit\Scripts\python.exe" -Pruefer werkzeug\pruefe_json.py
```

`vorlage_team1.json` und `aktiv_team2.json` sind gültige Teamdateien (Team 1 «Pruefung EXE», Team 2 «Aktiv Team 2», je
zwei Zuordnungen), erzeugt mit `tests/editor/_daten.team_konfig`.

## 2. Bearbeitung der Kopien

- Die Dateien in `bau/`, `exe_pruefung/`, `sa3/` und `werkzeug/` (ausser `exe_pruefung.ps1`) sind Kopien der Rohdaten
  bzw. Werkzeuge aus der Prüfumgebung.
- Einzige Änderungen: Der Projektpfad ist durch `<Projekt>` ersetzt, das Benutzerprofil durch `%USERPROFILE%`, und die
  Zeilenenden sind LF. Im Bauprotokoll sind zusätzlich die zwei von PyInstaller umbrochenen Pfadzeilen
  (`…\scripts`, `…\src`) durch `<Projekt>\…` ersetzt, wie bei AP10. Sonst ist nichts geändert.
- `werkzeug/exe_pruefung.ps1` ist byteweise unverändert (enthält keinen persönlichen Pfad).
- Neubau (`neubau_p1/`): Im Bauprotokoll sind wie in `bau/` die zwei umbrochenen Pfadzeilen durch `<Projekt>\…` ersetzt
  (88 statt 90 Zeilen). In `exe_pruefung_ergebnis.txt` und `praxis_ablauf.txt` sind Umlaute durch die PowerShell-Konsole
  als «�» verfälscht; sonst ist nichts geändert.
- Neubau P-3 (`neubau_p3/`): im Bauprotokoll dieselbe Ersetzung (88 statt 90 Zeilen); in den PowerShell-Ausgaben das
  Byte-Order-Mark entfernt; Umlaute sind diesmal unverfälscht. «OneDrive» erscheint in `build_bestand.txt` nur als
  Bezeichnung. Die Bildschirmfotos bleiben im Prüfordner, weil sie den Benutzerpfad zeigen.
- Nachprüfung: Die JSON-Dateien in `praxis/` sind byteweise unverändert. In `praxis/bridge.log` sind nur die
  Zeilenenden (CRLF) auf LF gestellt, in `praxis/mosquitto.log` ist zusätzlich das Benutzerprofil ersetzt. Die
  Bildschirmfotos der Praxisprüfung liegen nicht im Repository, weil sie persönliche Pfade und Ordnernamen zeigen.
- Die EXE selbst und die Build-Ordner liegen nicht im Repository.

## 3. Hinweis zu den Zeilenenden

Seit dem 29.12.2026 gilt in `.gitattributes` die Regel `docs/arbeitspakete/nachweise/AP13/** -text` (Freigabe des
Auftraggebers), wie für AP7.7, AP9, S4, AP11 und AP10. Git checkt die Dateien damit byte-genau aus, auch mit
`core.autocrlf=true`. Wirkung im frischen Klon: `gitattr/klon_pruefung.txt` (mit Regel 19/19 gültig, ohne Regel
0/19).

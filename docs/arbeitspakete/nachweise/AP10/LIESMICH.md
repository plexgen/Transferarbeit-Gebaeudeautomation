# Nachweise AP10 (EXE-Builds) und SA-3

| | |
|---|---|
| **Stand** | 29.12.2026: Bau, EXE-Prüfung (U-6) und Schlussregression SA-3 (U-8) durchgeführt; nicht committet |
| **Protokoll** | [AP10_exe.md](../../AP10_exe.md) |
| **Konzept** | [AP10_konzept_exe.md](../../AP10_konzept_exe.md) |
| **Prüfumgebung** | `%LOCALAPPDATA%\Temp\transferarbeit_exe\` (Build) und `%LOCALAPPDATA%\Temp\transferarbeit_ap10\` (Prüfung, umgeleiteter Datenordner, Rohdaten); ausserhalb des Repositorys, nicht versioniert |

## 1. Inhalt

| Pfad | Inhalt |
|---|---|
| `werkzeug/exe_pruefung.py` | Prüfwerkzeug U-6: Phasen `vorbereiten`, `simulator`, `dozent`, `bridge`; lokaler Broker `127.0.0.1:1883`, Topic-Basis `AP10-Test`, `LOCALAPPDATA` auf einen Prüfordner umgeleitet |
| `werkzeug/uia.ps1` | Bedienung der Oberflächen über Windows UI Automation (Fenster abwarten, Knopf auslösen, Fenster schliessen und Rückfrage bestätigen); nur Fenster des angegebenen Prozesses |
| `bau/bau_dozent.txt`, `bau/bau_bridge.txt` | PyInstaller-Bauprotokolle vom 29.12.2026, 11:31 Uhr |
| `bau/build_bestand.txt` | Bestandsaufnahme des geprüften Builds ohne Neubau: Dateien, Grösse, Pflichtdateien, SHA-256 der EXE, Suche nach eingebetteten Pfaden |
| `exe_pruefung/ergebnis_*.json` | Ergebnisse der vier Phasen des Schlusslaufs (11:40 Uhr) |
| `exe_pruefung/lauf_exe_pruefung.txt` | Konsolenausgabe des Schlusslaufs; «Geb�udeautomation» ist eine Umlaut-Verfälschung der PowerShell-Ausgabe im Werkzeug, nicht des Fenstertitels |
| `sa3/lauf1_*.txt`, `sa3/lauf2_*.txt` | Regression, fünf Bereiche, zweimal |
| `sa3/gui_selbsttest.txt`, `sa3/pip_check.txt`, `sa3/statisch.txt`, `sa3/zusammenfassung.txt` | GUI-Selbsttest, `pip check`, statische Prüfungen, Exit-Codes aller Schritte |
| `SHA256SUMS.txt` | SHA-256 der Dateien in `bau/`, `exe_pruefung/` und `sa3/`; nicht aufgeführt sind `LIESMICH.md`, `werkzeug/` und `SHA256SUMS.txt` |

Prüfen im Ordner `docs/arbeitspakete/nachweise/AP10/` mit `sha256sum -c SHA256SUMS.txt`.

## 2. Bearbeitung der Kopien

- Die Dateien in `bau/`, `exe_pruefung/` und `sa3/` sind Kopien der Rohdaten aus der Prüfumgebung.
- Einzige Änderungen: Der Projektpfad ist durch `<Projekt>` ersetzt, das Benutzerprofil durch `%USERPROFILE%`, und
  die Zeilenenden sind LF. Sonst ist nichts geändert.
- Die EXE selbst und die Build-Ordner liegen nicht im Repository.

## 3. Hinweis zu den Zeilenenden

Seit dem 29.12.2026 gilt in `.gitattributes` die Regel `docs/arbeitspakete/nachweise/AP10/** -text` (Freigabe des
Auftraggebers), wie für AP7.7, AP9, S4, AP11 und AP13. Git checkt die `.txt`- und `.json`-Dateien damit byte-genau
aus, auch mit `core.autocrlf=true`, und `SHA256SUMS.txt` bleibt gültig. Geprüft am 29.12.2026:
- `git check-attr text` meldet für die Dateien dieses Ordners «unset».
- Frischer Klon mit `git -c core.autocrlf=true clone` aus zwei Prüf-Repositorys ausserhalb des Projekts (Verfahren wie
  in [AP13 gitattr/klon_pruefung.txt](../AP13/gitattr/klon_pruefung.txt)):

| Prüf-Repository | Dateien mit CRLF | `sha256sum -c` |
|---|---|---|
| mit Regel | 0 von 26 | 22/22 gültig |
| ohne Regel | 24 von 26 | 0/22 gültig |

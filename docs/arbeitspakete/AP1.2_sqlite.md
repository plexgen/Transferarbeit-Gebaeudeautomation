# AP1.2 – Machbarkeitstest SQLite

| | |
|---|---|
| **Datum** | 20.11.2026 |
| **Status** | geprüft – abgeschlossen |
| **Vorgänger** | AP1.1 – Machbarkeitstest pywebview |
| **Nachfolger** | AP1.3 – JavaScript → Python → SQLite (nicht Teil von AP1.2) |
| **Ergebnis** | ✅ 12/12 Tests bestanden, Exit-Code 0 |

## Ziel

Prüfen, ob das Standardmodul `sqlite3` in der Projekt-venv (Python 3.14.4) unter Windows
zuverlässig funktioniert – inklusive der Rahmenbedingungen, die für eine spätere
pywebview-Anwendung relevant sind (Threads, WAL).

## Umfang und Abgrenzung

- Nur `sqlite3` aus der Standardbibliothek, keine Paketinstallation.
- Reine Testtabellen `test_gruppen` und `test_eintraege` – **kein** endgültiges Schema,
  **kein** produktives Datenbankmodul.
- Keine Integration mit pywebview, MQTT oder KNX (AP1.3 separat).

## Umgebung

| Komponente | Version / Wert |
|---|---|
| Betriebssystem | Windows 11 (10.0.26200) |
| Python | 3.14.4, `C:\Users\Jarno TEKO\.venvs\transferarbeit-ga\Scripts\python.exe` |
| SQLite (Bibliothek in der venv) | 3.50.4 |
| Pakete | keine neuen (9 Pakete, unverändert seit AP1.1) |

Hinweis: Das System-Python 3.15 enthält SQLite 3.53.4. Massgebend ist die Version der venv
(3.50.4); sie würde auch in eine spätere EXE gepackt.

## Datei

| Datei | Inhalt |
|---|---|
| `tests/sqlite_test/sqlite_machbarkeit.py` | Testskript T1–T12, Ausgabe OK/FEHLER pro Test, Exit-Code 0/1, optional `--behalten` |

Ablage der Testdatenbank: ausschliesslich in einem temporären Ordner
(`%TEMP%\ap12_sqlite_<zufall>\machbarkeit.db`) ausserhalb von OneDrive. T2 prüft das
aktiv (nicht im Projektordner, nicht unter `%OneDrive%`/`%OneDriveCommercial%`).

Start:
```powershell
& "$env:USERPROFILE\.venvs\transferarbeit-ga\Scripts\python.exe" tests\sqlite_test\sqlite_machbarkeit.py
# Datenbank für manuelle Kontrolle aufbewahren:
& "$env:USERPROFILE\.venvs\transferarbeit-ga\Scripts\python.exe" tests\sqlite_test\sqlite_machbarkeit.py --behalten
```

## Testfälle

| Nr. | Prüfung | Vorgehen |
|---|---|---|
| T1 | Umgebung | `sys.prefix` = `%USERPROFILE%\.venvs\transferarbeit-ga`, Interpreter liegt in dieser venv, `sys.prefix != sys.base_prefix`, Python = 3.14.4 |
| T2 | Datenbank anlegen | Temp-Ordner ausserhalb Projekt/OneDrive, Testtabellen erstellen |
| T3 | Grundfunktionen | INSERT, SELECT, UPDATE, DELETE mit Platzhaltern `?`; Text mit SQL-Fragment wird unverändert gespeichert |
| T4 | Transaktionen | Commit bleibt erhalten; Ausnahme im `with`-Block verwirft 2 Einträge |
| T5 | Regeln | NOT NULL, UNIQUE, FOREIGN KEY (mit `PRAGMA foreign_keys = ON`) müssen `IntegrityError` auslösen |
| T6 | Persistenz | Verbindung schliessen, neu öffnen, Daten prüfen |
| T7 | Umlaute | 8 Texte inkl. ä/ö/ü, °, →, ✓; Rücklesen und Zeichenlänge in SQLite = Python |
| T8 | Zeitstempel | UTC-Zeit als ISO-Text, Rücklesen als `str`, Rückumwandlung identisch (ohne veraltete automatische Datumsumwandlung) |
| T9 | Threads | a) Verbindung aus dem Hauptthread in anderem Thread → `ProgrammingError` erwartet; b) 4 Threads mit je eigener Verbindung schreiben je 25 Einträge |
| T10 | WAL | `journal_mode = WAL`; Leser öffnet Lesetransaktion, Schreiber schreibt und bestätigt; Leser sieht bis zum Ende seiner Transaktion den alten Stand, danach den neuen |
| T11 | Geschwindigkeit | 1000 Einträge mit `executemany` in einer Transaktion, Zeitmessung |
| T12 | Aufräumen | `PRAGMA integrity_check`, alle Verbindungen schliessen, Temp-Ordner löschen (bzw. behalten) |

Der Test wurde mit `-W error::DeprecationWarning` ausgeführt: Es werden keine veralteten
Funktionen verwendet.

## Testausgabe

```
======================================================================
AP1.2 – SQLite-Machbarkeitstest | 20.11.2026 20:15:01 | behalten=False
======================================================================
[OK]     T1  Umgebung: Python 3.14.4 | SQLite 3.50.4 | Interpreter C:\Users\Jarno TEKO\.venvs\transferarbeit-ga\Scripts\python.exe
[OK]     T2  Datenbank anlegen: DB: C:\Users\JARNOT~1\AppData\Local\Temp\ap12_sqlite_mocabz1h\machbarkeit.db
[OK]     T3  Grundfunktionen: INSERT, SELECT, UPDATE, DELETE mit Platzhaltern ok
[OK]     T4  Transaktionen: Commit bleibt erhalten, Rollback verwirft 2 Einträge
[OK]     T5  Regeln (Constraints): NOT NULL: abgelehnt (NOT NULL constraint failed: test_eintraege.text); UNIQUE: abgelehnt (UNIQUE constraint failed: test_gruppen.name); FOREIGN KEY: abgelehnt (FOREIGN KEY constraint failed)
[OK]     T6  Persistenz: Verbindung geschlossen und neu geöffnet, Daten vorhanden
[OK]     T7  Umlaute: 8 Texte unverändert: Büro, Störung, Lüftung, Rückspülung, Ära, Strasse, Grösse 20 °C, → ✓
[OK]     T8  Zeitstempel: ISO-Text gespeichert und zurückgelesen: 2026-11-20T19:15:01.639+00:00
[OK]     T9  Threads: a) geteilte Verbindung abgelehnt: ProgrammingError (SQLite objects created in a thread can only be used in that same thread. The object was created in thread id 17720 and this is thread id 9716.) | b) 4 Threads mit eigener Verbindung: 100 Einträge, keine Fehler
[OK]     T10 WAL: journal_mode = wal; Schreiben + Commit während offener Lesetransaktion ok; Leser sieht konsistente Momentaufnahme, danach den neuen Eintrag
[OK]     T11 Geschwindigkeit: 1000 Einträge in einer Transaktion: 7.7 ms (nur Orientierungswert)
[OK]     T12 Aufräumen: integrity_check ok, 1111 Einträge; alle Verbindungen geschlossen, Temp-Ordner gelöscht
======================================================================
ERGEBNIS: 12/12 bestanden – ALLE TESTS ERFOLGREICH
Exit-Code: 0
```

## Zusätzliche Prüfungen

| Prüfung | Ergebnis |
|---|---|
| Lauf mit `--behalten` | 12/12 bestanden; DB blieb erhalten (45 KB), `integrity_check: ok`, 1111 Einträge, `journal_mode: wal`. Nach dem Schliessen keine `-wal`/`-shm`-Reste. DB danach manuell gelöscht. |
| Gegenprobe T10 ohne WAL (ausserhalb des Projekts, im Scratchpad) | Im Standardmodus `journal_mode = delete` scheitert dasselbe Commit mit `database is locked`. Damit ist belegt, dass T10 tatsächlich das WAL-Verhalten prüft. |

## Kontrollprüfungen

| Prüfung | Ergebnis |
|---|---|
| DB-Dateien im Projektordner (`*.db`, `*.sqlite*`, `-wal`, `-shm`, `-journal`) | keine |
| `__pycache__` im Projektordner | keiner |
| Reste im Temp-Ordner (`ap12_*`) | keine |
| `pip list` vor/nach AP1.2 | unverändert (9 Pakete) |
| SHA-256 der Originaldateien | alle 4 unverändert |
| `git status` | nur neue Dateien `tests/sqlite_test/sqlite_machbarkeit.py` und dieses Protokoll |

## Erkenntnisse für die Architektur (Entscheid offen)

Die folgenden Punkte sind Beobachtungen, **keine** Architekturentscheide:

- **Threads:** pywebview führt Python-API-Aufrufe in eigenen Threads aus. Eine im Hauptthread
  erstellte Verbindung wird dort abgelehnt (T9a). Getrennte Verbindungen pro Thread bzw.
  pro Aufruf funktionieren zuverlässig (T9b).
- **WAL:** Ermöglicht gleichzeitiges Lesen während des Schreibens (T10). Bei nur einem
  schreibenden Zugriff gleichzeitig.
- **Fremdschlüssel:** Sind in SQLite standardmässig aus und müssen pro Verbindung mit
  `PRAGMA foreign_keys = ON` aktiviert werden (T5).
- **Zeitstempel:** Als ISO-Text speichern; die automatische Datumsumwandlung von `sqlite3`
  ist seit Python 3.12 veraltet (T8).
- **Ablageort der produktiven DB:** Nicht in OneDrive (Sperren, getrennte Synchronisierung
  von `-wal`/`-shm`). Wo die DB liegen soll, ist zu entscheiden.

## Einschränkungen

- T11 ist eine Einzelmessung auf dem Entwicklungsrechner und kein Leistungsnachweis.
- Kein Belastungstest mit vielen gleichzeitigen Schreibern (bewusst ausgeschlossen).
- Getestet nur unter Windows 11 mit der venv; das Verhalten in einer EXE wird in einem
  späteren Arbeitspaket geprüft.

## Änderungen an bestehenden Dateien

Keine. Es wurden nur die zwei neuen Dateien erstellt.

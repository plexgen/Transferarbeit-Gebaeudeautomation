# AP1.3 – Machbarkeitstest JavaScript → Python → SQLite über pywebview

| | |
|---|---|
| **Datum** | 20.11.2026 |
| **Status** | geprüft – abgeschlossen |
| **Vorgänger** | AP1.2 – Machbarkeitstest SQLite |
| **Ergebnis** | ✅ automatisch 23/23 Prüfungen bestanden (Exit-Code 0), manuell M1–M10: 10/10 bestanden |

## Ziel

Nachweisen, dass die vollständige Kette HTML/JavaScript → pywebview → Python → SQLite → zurück
zur Anzeige im Fenster unter der bestehenden Windows-Umgebung zuverlässig funktioniert.
Simuliert wird eine vereinfachte Mapping-Verwaltung mit den Feldern «Bezeichnung» und «Wert».

## Abgrenzung

- Reiner Machbarkeitstest unter `tests/pywebview_sqlite_test/`; kein Code unter `src/`.
- Die Testtabelle `test_eintraege` (id, bezeichnung, wert, erstellt) und die Felder
  «Bezeichnung»/«Wert» legen **kein** späteres Datenmodell fest.
- Keine MQTT-/KNX-Funktionen, keine EXE, keine Paketinstallation.
- Die Umsetzungsdetails (Verbindung pro Aufruf, Rückgabeformat) gelten nur für diesen Test
  und sind **keine** Architekturentscheide.

## Technische Umgebung

| Komponente | Version / Wert |
|---|---|
| Betriebssystem | Windows 11 (10.0.26200) |
| Python | 3.14.4, venv `C:\Users\Jarno TEKO\.venvs\transferarbeit-ga` |
| pywebview | 6.2.1, Renderer `edgechromium` |
| SQLite | 3.50.4 |
| Pakete | keine neuen (9 Pakete, unverändert) |

## Testaufbau und Dateien

| Datei | Inhalt |
|---|---|
| `tests/pywebview_sqlite_test/app.py` | Fenster, Python-API (`ping`, `speichern`, `liste`, `fehler_ausloesen`), DB-Zugriff, automatischer Ablauf (`--phase 1/2`), manueller Modus, `--aufraeumen` |
| `tests/pywebview_sqlite_test/index.html` | Oberfläche: Eingabefelder, Buttons, Meldung, Tabelle, JSON-Ansicht der letzten Antwort |
| `tests/pywebview_sqlite_test/app.js` | Wartet auf `pywebviewready`, ruft die Python-API auf, zeigt Ergebnisse/Fehler mit `textContent` an |
| `tests/pywebview_sqlite_test/selbsttest.py` | Startet `app.py` zweimal als eigenen Prozess mit derselben DB, prüft unabhängig in der DB, räumt auf |

Umsetzung im Test:
- **SQLite-Verbindung pro Python-Aufruf:** öffnen → verwenden → schliessen (Kontextmanager).
  Zähler für geöffnete/geschlossene Verbindungen. `timeout=5` (Standardwert von `sqlite3`),
  keine eigene Wiederholungslogik.
- **Rückgabeformat:** `{"ok": true, "daten": …}` bzw. `{"ok": false, "fehler": "…"}`.
  Nicht abgefangene Python-Fehler fängt `app.js` ab (`ok: false, unerwartet: true`).
- **Anzeige:** ausschliesslich `textContent`, kein `innerHTML`.
- **Ablage der DB:** nur im temporären Ordner; `app.py` und `selbsttest.py` brechen ab, falls
  der Pfad im Projektordner oder unter `%OneDrive%`/`%OneDriveCommercial%` liegen würde.
  - automatischer Test: `%TEMP%\ap13_selbsttest_<zufall>\test.db` (danach gelöscht)
  - manueller Test: `%TEMP%\ap13_pywebview_sqlite\test.db` (löschen mit `--aufraeumen`)
- **Automatisierung:** `app.py` bedient im Fenster die Oberfläche über `evaluate_js`
  (Felder füllen, Buttons klicken, DOM auslesen) und prüft zusätzlich direkt in der DB.

Start:
```powershell
# automatischer Selbsttest
& "$env:USERPROFILE\.venvs\transferarbeit-ga\Scripts\python.exe" tests\pywebview_sqlite_test\selbsttest.py
# manueller Test
& "$env:USERPROFILE\.venvs\transferarbeit-ga\Scripts\python.exe" tests\pywebview_sqlite_test\app.py
# manuelle Test-DB löschen
& "$env:USERPROFILE\.venvs\transferarbeit-ga\Scripts\python.exe" tests\pywebview_sqlite_test\app.py --aufraeumen
```

## Automatische Tests

| Nr. | Vorgehen | Erwartung | Prüfung | Ergebnis |
|---|---|---|---|---|
| T1 | Fenster starten | Renderer `edgechromium` | `webview.renderer`, User-Agent, Titel | OK |
| T2 | Warten auf `pywebviewready` | Buttons vorher gesperrt, danach aktiv, Status «bereit» | DOM-Attribute, Button-Zustand, Statustext | OK |
| T3 | Ping | Python- und SQLite-Version im Fenster | Meldung im DOM, Python-Aufrufprotokoll | OK |
| T4 | «Büro Licht» / «0/0/1» speichern | Python erhält genau diese Werte als `str` | Python-Aufrufprotokoll (Werte, Typen) | OK |
| T5 | Speichern in SQLite | Datensatz mit ID und Zeitstempel | unabhängige DB-Abfrage | OK |
| T6 | Rücklesen per ID | Gelesener = gespeicherter Datensatz | Vergleich in Python | OK |
| T7 | Rückgabe an JS | `{ok: true, daten: {id, bezeichnung, wert, erstellt}}` | JSON-Antwort im DOM | OK |
| T8 | Anzeige | Grüne Meldung, Zeile in der Tabelle | Meldung/Klasse, Tabellenzeilen | OK |
| T9 | «Flur Licht» / «0/0/3» speichern | 2 Zeilen sortiert, DB = 2 | Tabelle, DB-Anzahl | OK |
| T10a | Leere Bezeichnung («   ») | `ok: false`, «nicht leer», DB unverändert | Meldung, JSON, DB-Anzahl | OK |
| T10b | Doppelte Bezeichnung | `ok: false`, «existiert bereits», DB unverändert | Meldung, JSON, DB-Anzahl | OK |
| T10c | Zahl 42 statt Text | Python erhält `int`, `ok: false`, DB unverändert | Aufrufprotokoll, Meldung, DB | OK |
| T10d | Nicht abgefangener Python-Fehler, danach Ping | Fehlermeldung im Fenster, anschliessend Ping erfolgreich | Meldung, `unerwartet: true`, Ping-Meldung | OK |
| T10e | Wert `<b>x</b>` | Als Text angezeigt, kein `<b>`-Element | Zelleninhalt, DOM-Abfrage | OK |
| T11a | 10 Aufrufe nacheinander (5× speichern, 5× liste) | alle `ok`, Tabelle = Zähler = DB | JSON-Antworten, Tabelle, DB | OK |
| T11b | 5 parallele Aufrufe aus JS (`Promise.all`) | 5/5 `ok`, DB +5 | JSON-Antworten, Aufrufprotokoll, DB | OK |
| V (P1) | Verbindungen nach Phase 1 | geöffnet = geschlossen | Zähler | OK (36/36) |
| T12 (P2) | Neuer Prozess, gleiche DB, «Liste laden» | alle Einträge sichtbar, `integrity_check` ok | Tabelle, DB | OK |
| V (P2) | Verbindungen nach Phase 2 | geöffnet = geschlossen | Zähler | OK (5/5) |
| T12 (gesamt) | Vergleich durch `selbsttest.py` | Anzeige Phase 2 = DB nach Phase 1, 13 Einträge, verschiedene PIDs | Vergleich der Datensätze | OK |

Zusätzlich prüft `selbsttest.py`: richtige venv, Ablage ausserhalb Projekt/OneDrive,
Temp-Ordner nach dem Test gelöscht.

### Ergebnis des automatischen Tests

```
[OK]     P- venv      venv: sys.prefix = C:\Users\Jarno TEKO\.venvs\transferarbeit-ga
[OK]     P- Ablage    Ablage: Temp-Ordner C:\Users\JARNOT~1\AppData\Local\Temp\ap13_selbsttest_8hy94mjd (ausserhalb Projekt/OneDrive: True)
[OK]     P- Aufräumen Aufräumen: Temp-Ordner gelöscht: True
[OK]     P1 T1        Fenster starten: Renderer edgechromium, Fenstertitel «AP1.3 – JavaScript → Python → SQLite», HTML-Titel «AP1.3 – JavaScript → Python → SQLite»
[OK]     P1 T2        pywebviewready: vor Ready: Buttons gesperrt; nach Ready: alle aktiv, Status «pywebview bereit – Python-API verfügbar.»
[OK]     P1 T3        JS ruft Python auf (ping): Python-Aufruf in Thread 11504; Anzeige «Ping ok – Python 3.14.4 | SQLite 3.50.4 | Thread 11504»
[OK]     P1 T4        Python erhält Wert aus JS: Python erhielt ['Büro Licht', '0/0/1'] mit Typen ['str', 'str']
[OK]     P1 T5        Python speichert in SQLite: DB enthält (id=1, «Büro Licht», «0/0/1», 2026-11-20T19:28:08.933+00:00) – unabhängige Verbindung
[OK]     P1 T6        Python liest Datensatz zurück: Python hat den Datensatz per ID zurückgelesen: identisch mit der Eingabe
[OK]     P1 T7        Rückgabe an JS: JS erhielt {"ok": true, "daten": {"id": 1, "bezeichnung": "Büro Licht", "wert": "0/0/1", "erstellt": "2026-11-20T19:28:08.933+00:00"}}
[OK]     P1 T8        Anzeige im Fenster: Meldung «Gespeichert: «Büro Licht» → 0/0/1 (ID 1)»; Tabelle 1 Zeile
[OK]     P1 T9        Zweiter Datensatz: Tabelle: Büro Licht, Flur Licht (sortiert nach ID); DB: 2 Einträge
[OK]     P1 T10a      Fehler: leere Bezeichnung: Meldung «Nicht gespeichert: Bezeichnung darf nicht leer sein.»; DB unverändert
[OK]     P1 T10b      Fehler: doppelte Bezeichnung: Meldung «Nicht gespeichert: Bezeichnung «Büro Licht» existiert bereits.»; DB unverändert
[OK]     P1 T10c      Fehler: falscher Datentyp: Python erhielt Typen ['int', 'str']; Meldung «Nicht gespeichert: Bezeichnung und Wert müssen Text sein (erhalten: int, str).»; DB unverändert
[OK]     P1 T10d      Nicht abgefangener Python-Fehler: Meldung «Unerwarteter Python-Fehler: Absichtlicher Testfehler (T10d)»; danach Ping erfolgreich: «Ping ok – Python 3.14.4 | SQLite 3.50.4 | Thread 18072»
[OK]     P1 T10e      HTML wird als Text angezeigt: Wert «<b>x</b>» als Text angezeigt, kein <b>-Element im DOM
[OK]     P1 T11a      10 Aufrufe nacheinander: 10 Aufrufe nacheinander (5× speichern, 5× liste) alle ok; Tabelle = Zähler = DB = 8
[OK]     P1 T11b      5 parallele Aufrufe: 5/5 ok; 5 verschiedene Threads; max. 5 Aufrufe gleichzeitig aktiv
[OK]     P1 V         Verbindungen pro Aufruf geschlossen: 36 Verbindungen geöffnet, 36 geschlossen – keine offen
[OK]     P2 T12       Persistenz nach Neustart (Anzeige): Neuer Prozess (PID 5488): 13 Einträge geladen; integrity_check ok
[OK]     P2 V         Verbindungen pro Aufruf geschlossen: 5 Verbindungen geöffnet, 5 geschlossen – keine offen
[OK]     P- T12       Persistenz: Anzeige Phase 2 = DB nach Phase 1: PIDs 12936 → 5488; DB nach Phase 1: 13 Einträge (erwartet 13); Anzeige Phase 2: 13 Einträge; identisch: True; DB unverändert durch Phase 2: True
==============================================================================
ERGEBNIS: 23/23 Prüfungen bestanden – ALLE TESTS ERFOLGREICH
Exit-Code: 0
```

Testlauf: 20.11.2026, 20:28:05.

DB-Stand nach Phase 1 (unabhängig ausgelesen):

```
['1', 'Büro Licht', '0/0/1', '2026-11-20T19:28:08.933+00:00']
['2', 'Flur Licht', '0/0/3', '2026-11-20T19:28:09.009+00:00']
['3', 'HTML-Test', '<b>x</b>', '2026-11-20T19:28:09.282+00:00']
['4', 'Serie 1', '0/1/1', '2026-11-20T19:28:09.350+00:00']
['5', 'Serie 2', '0/1/2', '2026-11-20T19:28:09.480+00:00']
['6', 'Serie 3', '0/1/3', '2026-11-20T19:28:09.606+00:00']
['7', 'Serie 4', '0/1/4', '2026-11-20T19:28:09.728+00:00']
['8', 'Serie 5', '0/1/5', '2026-11-20T19:28:09.851+00:00']
['9', 'Parallel 1 (20:28:09)', '1/0/1', '2026-11-20T19:28:09.997+00:00']
['10', 'Parallel 3 (20:28:09)', '1/0/3', '2026-11-20T19:28:10.001+00:00']
['11', 'Parallel 5 (20:28:09)', '1/0/5', '2026-11-20T19:28:10.006+00:00']
['12', 'Parallel 4 (20:28:09)', '1/0/4', '2026-11-20T19:28:10.005+00:00']
['13', 'Parallel 2 (20:28:09)', '1/0/2', '2026-11-20T19:28:09.999+00:00']
```

T11b-Details: Threads `[10268, 10480, 12664, 13400, 19292]`, max. 5 gleichzeitig aktiv,
Fehler: keine, SQLite-Fehler: keine.

## Manueller Test

Durchgeführt durch den Anwender unter Windows im sichtbaren pywebview-Fenster.
Ergebnis: **M1–M10: 10/10 bestanden.**

| Nr. | Aktion | Erwartung | Ergebnis |
|---|---|---|---|
| M1 | Fenster öffnen | Status «bereit», Buttons aktiv, 0 Einträge | bestanden |
| M2 | Ping | Grüne Meldung mit Python 3.14.4 / SQLite 3.50.4 | bestanden |
| M3 | «Büro Licht» / «0/0/1» speichern | Grüne Meldung, Zeile in Tabelle | bestanden |
| M4 | «Flur Licht» / «0/0/3» speichern | Zweite Zeile, Zähler 2 | bestanden |
| M5 | «Büro Licht» erneut speichern | Rote Meldung «existiert bereits», keine neue Zeile | bestanden |
| M6 | Leere Bezeichnung speichern | Rote Meldung «Bezeichnung darf nicht leer sein.» | bestanden |
| M7 | Python-Fehler auslösen, danach Ping | Rote Fehlermeldung, danach grüne Ping-Meldung | bestanden |
| M8 | 5 parallel speichern | «Parallel: 5/5 erfolgreich», 5 neue Zeilen | bestanden |
| M9 | Fenster schliessen, neu starten | Alle 7 Einträge wieder vorhanden | bestanden |
| M10 | `--aufraeumen` | Ordner `%TEMP%\ap13_pywebview_sqlite` gelöscht | bestanden |

## Persistenznachweis

- Automatisch: zwei echte, nacheinander gestartete Prozesse (PID 12936 → PID 5488) mit
  derselben DB. Die im Fenster von Prozess 2 angezeigten 13 Datensätze sind identisch mit dem
  unabhängig ausgelesenen DB-Stand nach Prozess 1. Prozess 2 hat die Daten nicht verändert.
  `PRAGMA integrity_check` = ok.
- Manuell (M9): Nach Schliessen und Neustart des Fensters waren alle Einträge wieder vorhanden.

## Erkenntnisse

- **Threads:** pywebview führte jeden Python-API-Aufruf in einem eigenen Thread aus – im
  automatischen Lauf über 30 verschiedene Thread-IDs, keiner davon der Hauptthread.
- **SQLite-Verbindungen:** Eine Verbindung pro Aufruf (öffnen/schliessen) funktionierte in allen
  Fällen. Nach beiden Phasen waren alle Verbindungen geschlossen (36/36, 5/5).
- **Parallele Zugriffe (T11b, M8):** 5 tatsächlich gleichzeitige Aufrufe in 5 Threads waren
  alle erfolgreich, ohne Sperrfehler. Die Reihenfolge in der DB (IDs 9–13 = Parallel 1, 3, 5, 4, 2)
  weicht von der Startreihenfolge ab – die Aufrufe wurden also echt parallel verarbeitet und von
  SQLite nacheinander geschrieben. Es wurde keine Wiederholungslogik verwendet; die Verbindung
  nutzt nur die Standard-Wartezeit `timeout=5`. Ob ein Aufruf tatsächlich auf eine Sperre
  gewartet hat, wurde nicht gemessen.
- **Fehlerbehandlung:**
  - Validierungs- und Datenbankfehler (T10a–c) werden in Python abgefangen und als
    `{ok: false, fehler}` mit verständlichem Text zurückgegeben; die DB bleibt unverändert.
  - Ein nicht abgefangener Python-Fehler (T10d) wird von pywebview als abgelehnter Aufruf an
    JavaScript weitergegeben; `app.js` fängt ihn ab. Das Fenster bleibt funktionsfähig, ein
    folgender Ping ist erfolgreich. pywebview schreibt dabei die vollständige Fehlerspur in die
    Konsole.
  - Datentypen aus JavaScript kommen in Python als entsprechende Typen an (Text → `str`,
    Zahl → `int`); eine Typprüfung in Python ist nötig (T10c).
  - Eingaben mit HTML werden durch `textContent` als Text angezeigt (T10e).

## Kontrollprüfungen

| Prüfung | Ergebnis |
|---|---|
| `pip list` vor/nach AP1.3 | unverändert (9 Pakete) |
| SHA-256 der 4 Originaldateien | alle OK |
| DB-, WAL-, SHM-, Journal-, JSON-, Cache-Dateien im Projektordner | keine |
| Temporäre AP1.3-Reste (`%TEMP%\ap13_*`, inkl. `ap13_pywebview_sqlite`) | keine |
| Offene SQLite-Verbindungen | keine: Verbindungszähler 36/36 und 5/5, keine laufenden Prozesse von `app.py`/`selbsttest.py`, alle Test-DB-Ordner gelöscht |
| `git status` | nur die 4 neuen Testdateien und dieses Protokoll |

## Einschränkungen

- Nur 5 parallele Aufrufe; bewusst kein Belastungstest.
- Zeitwerte stammen aus einem einzelnen Lauf auf dem Entwicklungsrechner.
- Getestet nur in der venv unter Windows 11; das Verhalten in einer EXE ist nicht geprüft.
- Die Automatisierung über `evaluate_js` ist ein Testwerkzeug und nicht Teil einer Anwendung.

## Offene Architekturfragen (nicht entschieden)

- Umgang mit SQLite-Verbindungen in der Anwendung (z. B. pro Aufruf, pro Thread oder über
  einen zentralen Zugriffspunkt).
- Ablageort der produktiven Datenbank ausserhalb von OneDrive.
- Einheitliches Rückgabe- und Fehlerformat zwischen Python und JavaScript.
- Verhalten bei mehr gleichzeitigen Schreibzugriffen und ob WAL eingesetzt werden soll.
- Datenmodell der späteren Mapping-Verwaltung.

## Änderungen an bestehenden Dateien

Keine. Es wurden nur die vier Testdateien und dieses Protokoll neu erstellt.

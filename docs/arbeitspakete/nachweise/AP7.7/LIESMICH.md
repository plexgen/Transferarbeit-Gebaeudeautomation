# AP7.7 – Rohdaten und Werkzeuge der realen Läufe 1–8 (06.12.2026)

Archiv der Rohdaten des realen Mehrteamtests AP7.7 mit KNX Virtual (`127.0.0.1:3671`) und lokalem Mosquitto
(`127.0.0.1:1883`). Auswertung und Bewertung: [AP7_7_mehrteambetrieb.md](../../AP7_7_mehrteambetrieb.md),
Kapitel 4.1, 6.5–6.8 und 10. Die Dateien hier sind Belege; sie werden nicht verändert.

## Inhalt

| Ordner | Inhalt | Protokoll |
|---|---|---|
| `lauf1/` | Lauf 1 (parallel): Abbruch im Werkzeug vor G1 (Codierung), keine KNX-Verbindung | Kapitel 6.5 |
| `lauf2/` | Lauf 2 (parallel): G1 verbunden, Tunnelfehler beim ersten Telegramm | Kapitel 6.5 |
| `lauf3/` | Lauf 3 (Wiederholung parallel): kein Tunnel angenommen | Kapitel 6.5 |
| `lauf4/` | Lauf 4 (P-B1, ein Tunnel): kein Tunnel angenommen | Kapitel 6.5 |
| `lauf5/` | Lauf 5 (beide Bridges ohne KNX): T2, T6, T5 MQTT-Teil; zwei Broker-Instanzen | Kapitel 6.5 |
| `lauf6/` | Lauf 6 (sequenziell): Ausgangszustand nicht lesbar, vor dem ersten Telegramm angehalten | Kapitel 6.6 |
| `lauf7/` | Lauf 7 (sequenziell, je ein Tunnel): T1, T3, T4 MQTT-seitig | Kapitel 6.7 |
| `lauf8/` | Lauf 8 (nur Team 2): T5 KNX-Unterbruch mit Bedienung | Kapitel 6.8 |
| `regression/` | Ausgaben der Offline-Regression vom 06.12.2026 (1231 Tests) | Kapitel 3.1 |
| `werkzeuge/` | Mess- und Steuerwerkzeug und Steuerskripte | Kapitel 6.2, 6.6, 6.8 |

Je Lauf, soweit entstanden:

- `ablauf.jsonl`: Ereignisprotokoll des Werkzeugs, eine JSON-Zeile je Ereignis.
- `stdout.txt`: Konsolenausgabe.
- `befehle.txt`: Steuerbefehle; leer, wenn keine abgegeben wurden.
- `mosquitto_N.conf` und `mosquitto_N.log`: Broker-Konfiguration und -Protokoll.
- `teams/teamN/`:
  - `bridge.json`, erzeugt mit `--einrichten`
  - `aktive_konfiguration.json` (übernommenes V3-Mapping)
  - `bridge.log`
  - `bridge.lock` (Sperrdatei S2, 0 Bytes)

Fehlende Dateien entsprechen dem Verlauf:
- Lauf 1: kein Team 2.
- Läufe 3 und 4: kein `bridge.log` für Team 2, weil Bridge 2 nie gestartet wurde.
- Lauf 6: kein Broker und keine Teamordner.
- Lauf 8: nur Team 2.

## Werkzeugfassungen

| Datei | Fassung | Verwendet in |
|---|---|---|
| `werkzeuge/werkzeug_mehrteam_vor_einzeln.py` | Stand nach Lauf 5 (Modi `--lauf`, `--plan-b`, `--ohne-knx`) | Lauf 5 |
| `werkzeuge/werkzeug_mehrteam_vor_t5.py` | Stand nach Lauf 7 (zusätzlich `--einzeln`, `--ausgang-aus-bestaetigt`) | Lauf 7; Lauf 6 ohne die später ergänzte Option `--ausgang-aus-bestaetigt` |
| `werkzeuge/werkzeug_mehrteam.py` | Endstand (zusätzlich `--t5`) | Lauf 8 |
| `werkzeuge/lauf6_steuerung.sh`, `lauf7_steuerung.sh` | Steuerskripte, die die Befehlsfolge nach dem Start abgeben | Lauf 6, Lauf 7 |

Die genauen Werkzeugfassungen der Läufe 1–4 sind **nicht** erhalten, weil das Werkzeug zwischen den Läufen
schrittweise ergänzt wurde:
- nach Lauf 1: Codierung der Unterprozesse
- nach Lauf 2: Kanal- und Adressprotokollierung
- nach Lauf 3: `--plan-b`
- nach Lauf 4: `--ohne-knx`

Die Änderungen sind im Protokoll, Kapitel 6.5, beschrieben. Die Rohdaten dieser Läufe sind vollständig.

## Platzhalter für lokale Pfade

In 19 Dateien sind lokale Pfadanfänge durch Platzhalter ersetzt, damit keine Benutzerkonten, OneDrive-Pfade oder
Sitzungskennungen im Repository stehen:
- die Mosquitto-Konfigurationen und -Protokolle
- `lauf1/stdout.txt`
- die beiden Steuerskripte

Alle übrigen Bytes dieser Dateien und alle anderen 77 Dateien sind unverändert.

| Platzhalter | Bedeutung |
|---|---|
| `<ARBEITSORDNER>` | flüchtiger Arbeitsordner der Testsitzung, in dem die Läufe entstanden |
| `<PROJEKT>` | Projektverzeichnis (Wurzel dieses Repositorys) |
| `<VENV>` | virtuelle Python-Umgebung ausserhalb des Projekts |
| `<PYTHON>` | Installationsordner von Python 3.14 |

## Manifest und Prüfung

`SHA256SUMS.txt` führt jede archivierte Datei mit SHA-256, Grösse und relativem Pfad. Für die 19 Dateien mit
Platzhaltern stehen am Ende zusätzlich SHA-256 und Grösse des Originals. Beim Archivieren am 06.12.2026 wurden alle
96 Dateien mit dem Quellbestand verglichen: 77 bytegleich, 19 genau um die Platzhalter verändert, keine fehlend.

Damit das Manifest auch nach dem Auschecken unter Windows stimmt, behandelt `.gitattributes` diesen Ordner nicht
als Text (`-text`, keine Zeilenendenumwandlung).

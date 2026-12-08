# AP9 – Rohdaten, Bilder und Werkzeuge des Gesamttests (08.12.2026)

Dieses Archiv enthält die Rohdaten des Integrations- und Gesamttests AP9. Getestet wurde auf einem PC mit:
- lokalem Mosquitto auf `127.0.0.1:1883`, ohne Persistenz, `log_type all`;
- drei getrennten Bridge-Prozessen;
- zehn Simulatoren, gestartet über die Dozenten-Anwendung;
- der echten Dozenten-Anwendung;
- KNX Virtual auf `127.0.0.1:3671`, zu jedem Zeitpunkt mit höchstens **einem** Tunnel.

Auswertung und Bewertung stehen in [AP9_gesamttest.md](../../AP9_gesamttest.md). Die Dateien hier sind Belege und
werden nicht verändert.

## Inhalt

| Ordner | Inhalt | Art | Protokoll |
|---|---|---|---|
| `lauf1/` | AP9-1 Trockenlauf: 3 Bridges ohne Tunnel, 2 Simulatoren (T-1 bis T-6) | Integration | Kapitel 4.1 |
| `lauf2/` | AP9-3/4 erster Gesamtlauf; **ungültig** wegen Auswertungsfehler im Werkzeug (nur `stdout.txt`) | – | Kapitel 7 |
| `lauf3/` | AP9-3/4 zweiter Gesamtlauf; **ungültig** wegen UIA-Lesefehler im Werkzeug (nur `stdout.txt`) | – | Kapitel 7 |
| `lauf4/` | AP9-3/4 massgeblicher Gesamtlauf ohne KNX: V-AP9-1, -2, -4 bis -7, -9 | Integration | Kapitel 4.3, 4.4 |
| `lauf5/` | AP9-5 sequenzieller KNX-Test, Tunnelwechsel W1–W8 (K-0 bis K-5) | Real | Kapitel 4.5 |
| `lauf6/` | AP9-5 Ergänzung: Broker-Neustart, während Bridge 1 den Tunnel hält (N-0 bis N-6) | Real | Kapitel 4.5 |
| `lauf7/` | AP9-5 Ergänzung: «Nicht im Team-Mapping» mit echter KNX-Rückmeldung (M-0 bis M-4) | Real | Kapitel 4.5 |
| `bilder/` | 19 Fensteraufnahmen der Dozenten-Anwendung, siehe [BILDER.md](BILDER.md) | – | Kapitel 4 |
| `regression/` | Ausgaben der Regression (5 Bereiche, je 2 Läufe) und des GUI-Selbsttests (2 Läufe) | Offline | Kapitel 5 |
| `werkzeuge/` | Testwerkzeug in drei Fassungen, Hülle, UIA-Skript, Archivierungsskript | – | Kapitel 3 |

Je gültigem Lauf, soweit entstanden:

- `stdout.txt`: Konsolenausgabe des Werkzeugs (Prüfpunkte, ohne MQTT-Einzelmeldungen).
- `ablauf.jsonl`: vollständiges Ereignisprotokoll, eine JSON-Zeile je Ereignis, einschliesslich aller vom Beobachter
  empfangenen MQTT-Meldungen.
- `mosquitto_N.conf` und `mosquitto_N.log`: Konfiguration und Protokoll der Broker-Instanz N. Lauf 4 und Lauf 6
  haben zwei Instanzen, wegen des Broker-Neustarts.
- `konsole_teamT_N.txt`: Konsolenausgabe des N-ten Bridge-Prozesses des Werkzeugs für Team T.
  - Lauf 4, `konsole_team4_6.txt`: absichtlich ungültige `bridge.json`.
  - Lauf 4, `konsole_team1_99.txt`: Zweitstart S2.
- `app_konsole_1.txt` und `localappdata/Transferarbeit-GA/dozent/dozent.log`: Ausgabe und Protokoll der
  Dozenten-Anwendung.
- `teams/teamN/`, je Team:
  - `bridge.json`, erzeugt mit `--einrichten`
  - `aktive_konfiguration.json`
  - `bridge.log`; es sammelt die Einträge aller Starts dieses Teams im Lauf
  - `bridge.lock` (0 Bytes)
- Mapping-Dateien:
  - `mapping_team3.json`: Kopie des V3-Mappings Team 1 für Team 3.
  - `lauf7/mapping_team2_ohne_flur.json`: abweichendes Dozenten-Mapping Team 2.

**Nicht archiviert:** `dozent/dozent.db`, die Test-Datenbank der Dozenten-Anwendung (SQLite, binär, 52 KB je Lauf).
Sie enthält nur die Teams, die Broker-Einstellung `127.0.0.1:1883` und die oben genannten Mappings. Diese sind über
`ablauf.jsonl` (Ereignisse `mapping_dozent`) und die Mapping-Dateien belegt. Als Binärdatei lässt sie sich nicht auf
lokale Pfade prüfen.

## Gepackte Dateien

Zehn Textdateien über 300 KiB sind mit gzip gepackt (Endung `.gz`, Zeitstempel im Kopf 0):
- die `ablauf.jsonl` der Läufe 4–7;
- die Mosquitto-Protokolle dieser Läufe.

Grund: Mit `log_type all` protokolliert Mosquitto jede Simulatormeldung. Der Quellbestand ist 14,7 MB gross, das Archiv
3,2 MB. Entpacken mit `gzip -dk <datei>.gz` oder Python `gzip.open`. `SHA256SUMS.txt`
führt die Prüfsumme der gepackten Datei und am Ende zusätzlich die des entpackten Inhalts.

## Werkzeugfassungen

Das Werkzeug liegt nicht im Repository unter `src/` oder `tests/`, sondern nur hier als Beleg (E-AP9-3).

| Datei | Fassung | Verwendet in |
|---|---|---|
| `werkzeuge/werkzeug_ap9_lauf2.py` | Stand vor den Korrekturen nach Lauf 2 | Lauf 2 |
| `werkzeuge/werkzeug_ap9_lauf4.py` | nach den Korrekturen aus Lauf 2 und 3 | Lauf 4, Lauf 5 |
| `werkzeuge/werkzeug_ap9.py` | Endstand; zusätzlich `--knx_neustart`, `--knx_abweichung` | Lauf 7. Lauf 6 lief vor der Ergänzung von `--knx_abweichung` (neuer Parameter `dozent_ersatz` in `grundaufbau`, Standardwert ohne Wirkung) |
| `werkzeuge/huelle.py` | Hülle je Bridge-Prozess: eigene verborgene Konsole, Prozessgruppe, `CTRL_BREAK` über `stopp` auf stdin | alle Läufe |
| `werkzeuge/uia9.ps1` | Bedienung der Dozenten-Anwendung über UI Automation | alle Läufe; Lauf 1 noch ohne UTF-8-Ausgabe (Zeichen «·» verstümmelt in `lauf1/stdout.txt`) |
| `werkzeuge/archivieren.py` | Übernahme in dieses Archiv (Platzhalter, gzip) | – |

Die genauen Werkzeugfassungen von Lauf 1 und Lauf 3 sind **nicht** erhalten. Das Werkzeug wurde zwischen den Läufen
ergänzt; die Änderungen stehen im Protokoll, Kapitel 7.

## Platzhalter für lokale Pfade

In 16 Dateien sind lokale Pfadanfänge durch Platzhalter ersetzt:
- die Mosquitto-Konfigurationen und -Protokolle;
- die beiden Ausgaben des GUI-Selbsttests.

Damit stehen keine Benutzerkonten, OneDrive-Pfade oder Sitzungskennungen im Repository. Das Werkzeug hat schon
während der Läufe Platzhalter in `ablauf.jsonl` und `stdout.txt` geschrieben. Alle übrigen Bytes der 16 Dateien und
alle anderen Dateien sind unverändert.

| Platzhalter | Bedeutung |
|---|---|
| `<ARBEITSORDNER>` | flüchtiger Arbeitsordner der Testsitzung, in dem die Läufe entstanden |
| `<LOCALAPPDATA>` | lokaler Anwendungsdatenordner des Benutzerkontos |
| `<PROJEKT>` | Projektverzeichnis (Wurzel dieses Repositorys) |
| `<VENV>` | virtuelle Python-Umgebung ausserhalb des Projekts |
| `<PYTHON>` | Installationsordner von Python 3.14 |

Die Platzhalter `<APPDATA>`, `<BENUTZER>` und `<BENUTZERNAME>` kommen nur im Quelltext der Werkzeuge vor; in den
Rohdaten wurden sie nicht gebraucht.

## Manifest und Prüfung

`SHA256SUMS.txt` führt jede archivierte Datei mit SHA-256, Grösse und relativem Pfad. Nicht aufgeführt sind
`LIESMICH.md`, `BILDER.md` und `SHA256SUMS.txt` selbst. Für die Dateien mit Platzhaltern stehen am Ende zusätzlich
SHA-256 und Grösse der Quelle.

Beim Archivieren am 08.12.2026 wurde das Archiv geprüft:
- 169 Dateien, davon 149 bytegleich, 16 mit Platzhaltern, 10 gepackt;
- Suche nach Benutzername, Projektpfad, Sitzungskennungen und E-Mail-Adressen ohne Fund, auch im entpackten Inhalt
  der `.gz`-Dateien.

Damit das Manifest nach dem Auschecken unter Windows stimmt, behandelt `.gitattributes` diesen Ordner nicht als
Text (`-text`, keine Zeilenendenumwandlung), wie bei AP7.7.

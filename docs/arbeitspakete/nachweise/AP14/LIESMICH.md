# AP14 – Nachweise der Statusanzeige (31.12.2026)

Rohdaten, Bilder und Werkzeuge zu AP14 «Statusanzeige der Dozenten-Anwendung». Auswertung und Bewertung stehen im
[Protokoll AP14](../../AP14_statusanzeige.md). Die Dateien hier sind Belege und werden nicht verändert.

Getestet wurde auf dem Entwicklungsrechner mit:
- eigenen Mosquitto-Instanzen nur auf `127.0.0.1:1883` (anonym, ohne Persistenz, `log_type all`, Konfiguration
  im jeweiligen Ausgabeordner); der Windows-Dienst «mosquitto» blieb gestoppt und unverändert;
- KNX Virtual auf `127.0.0.1:3671` nur für R-2, mit genau **einem** Tunnel (G1);
- umgeleitetem `LOCALAPPDATA` bei allen Läufen mit echter Anwendung; die echten Anwendungsdaten blieben unberührt.

## Inhalt

| Ordner | Inhalt | Art | Protokoll |
|---|---|---|---|
| `machbarkeit/` | AP14.1: zweites pywebview-Fenster, drei Läufe mit Massnahme (12/12) und Gegenprobe `--ohne-massnahme` (11/11, P-2) | Machbarkeit | Kapitel 4.2 |
| `regression/vorlauf/` | SA-3 zweimal (je 1532 Tests) und GUI-Selbsttest 103/103 vor den Behebungen B-1 bis B-3 | Offline | Kapitel 5.2 |
| `regression/endlauf/` | **massgeblich:** SA-3 zweimal (je 1533 Tests) und GUI-Selbsttest 103/103 nach allen Änderungen | Offline | Kapitel 5.2 |
| `selbsttest/` | `tests/dozent/statusanzeige_selbsttest.py`: Lauf 1 (34/35, Testfehler W-1), Lauf 2 (35/35, nach B-3), Lauf 3 (35/35, nach B-1), **Endlauf** (35/35) | halbautomatisch | Kapitel 5.3 |
| `real/` | R-1, R-3, R-4, R-5: Lauf 1 (13/14, mit Puls, Werkzeugfehler W-2), Lauf 2 (14/14, ohne Puls), **Endlauf** (14/14); je `stdout.txt`, `ergebnis.json` mit Lastmessung, Broker-Konfiguration und -Log | Real | Kapitel 5.4 |
| `real_knx/` | R-2 mit KNX Virtual: `knx1` (3/7, Befund B-2 und Werkzeugfehler W-3), `knx2` (**7/7** nach Behebung B-2); Broker-Log, `bridge.json`, `bridge.log`, Konsole der Bridge | Real | Kapitel 5.4 |
| `diagnose_last/` | Diagnose zu B-1: WebView2-Last in den Zuständen A bis F (nur Messung, Variante F nur im laufenden Fenster eingespeist) | Diagnose | Kapitel 6 |
| `exe/` | Bauprotokoll `dozent.exe`; EXE-Prüfung Lauf 1–3 (Werkzeugfehler W-4, W-5) und **Lauf 4** (15/15) mit Prüfsummen der gebauten Dateien (`SHA256_dist_dozent.txt`), Broker-Log, UIA-Texten und den Ergebnissen der AP10-Prüfung (`ap10_pruefung/`) | EXE | Kapitel 5.5 |
| `werkzeuge/` | Werkzeuge der Läufe (Kapitel «Werkzeuge») | – | Kapitel 3 |
| `bilder/` | 13 Fensteraufnahmen, siehe [BILDER.md](BILDER.md) | – | Kapitel 5 |

## Werkzeuge

| Datei | Zweck |
|---|---|
| `werkzeug_ap14.py` | R-1, R-3, R-4, R-5: echte Dozenten-Anwendung aus dem Quelltext, echte Simulatoren, eigener Broker, Broker-Neustart, Lastmessung über `Win32_Process` |
| `werkzeug_ap14_knx.py` | R-2: eine Bridge (Team 1) in der AP9-Hülle (`nachweise/AP9/werkzeuge/huelle.py`, nur aufgerufen), Mapping `config/test/mehrteam_v3_team1.json` (nur gelesen); Stimulus `…/set` vom Testclient des Werkzeugs, nie von der Dozenten-Anwendung |
| `exe_pruefung_ap14.py`, `uia14.ps1` | X-1 bis X-6 mit Windows UI Automation (`uia14.ps1` abgeleitet von `nachweise/AP10/werkzeug/uia.ps1`) |
| `exe_pruefung_ap10_fuer_ap14.py` | X-5: Kopie von `nachweise/AP10/werkzeug/exe_pruefung.py`; geändert sind nur Werkzeugordner, `DIST` (`transferarbeit_exe_ap14`) und Prüfordner. Das archivierte Original ist unverändert |
| `diagnose_last.py`, `diagnose_last2.py` | Lastdiagnose B-1 |
| `nachweise_ap14.py` | stellt diesen Ordner zusammen (Platzhalter, LF) |

## Aufbereitung

- Persönliche Pfade sind durch `<Projekt>` und `C:\Users\<Benutzer>` ersetzt; sonst sind die Dateien unverändert.
- Alle Textdateien haben LF-Zeilenenden (beim Kopieren vereinheitlicht); `uia14.ps1` behält sein BOM (für Windows
  PowerShell 5.1 nötig).
- **Nicht archiviert:** Test-Datenbanken (`dozent.db`), Sperrdateien und die umgeleiteten `LOCALAPPDATA`-Ordner.
  Sie enthalten nur Testteams, die Broker-Einstellung `127.0.0.1:1883` und das Testmapping.
- **Prüfsummen:** `SHA256SUMS.txt` gilt für den Stand beim Erstellen. Für diesen Ordner gibt es **keine**
  `.gitattributes`-Regel `-text` (O-7 nicht freigegeben). Nach einem Commit und erneutem Auschecken können sich
  Zeilenenden je nach Git-Einstellung ändern; dann stimmen die Prüfsummen der Textdateien nicht mehr.

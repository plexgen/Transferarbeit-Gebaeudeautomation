# AP12 – Protokoll: Installations- und Bedienungsdokumentation

| | |
|---|---|
| **Stand** | 11.12.2026 |
| **Status** | **in Arbeit**. Anleitungen, Einschränkungsliste und Aufnahmeaufträge inhaltlich vollständig (Kapitel 3 und 3a); **AP12-1b** (Kapitel 2) und **IV-9 auf Dateiebene** (Kapitel 2a) durchgeführt; Abgleich nach AP11 in Kapitel 3b. Offen: manuelle Prüfungen, Aufnahmen, Durchsicht nach S4. AP12 ist nicht abgeschlossen und nicht abgenommen |
| **Freigabe** | «Folgeauftrag – AP12-1b und Dokumentationsarbeiten fortsetzen» (09.12.2026) und «Folgeauftrag – AP12 fortsetzen und AP11 für die Durchführung vorbereiten» (11.12.2026); ohne Commit und Push |
| **Grundlagen** | [AP12-Konzept](AP12_konzept_dokumentation.md); [installation.md](../bedienung/installation.md); [Restarbeitsplanung](../planung/Restarbeitsplanung_Abschluss_Transferarbeit.md), Kapitel 6 |
| **Ist-Aufwand** | **noch nicht erfasst** (keine belastbare Zeitaufzeichnung) |

## 1. Umfang dieses Auftrags

- AP12-1b: Installationsprüfung in einer neuen virtuellen Umgebung; Schritte mit KNX Virtual ausgelassen und als
  offen markiert.
- AP12-Dokumentation fortsetzen: Installation, Bedienung, Update und Wiederherstellung, Voraussetzungen und
  Versionen, bekannte Einschränkungen, Vorbereitung der Bildschirmaufnahmen BA-1 bis BA-12.
- Nicht im Umfang: Änderungen an `src/`, `tests/`, `config/`, `.gitignore`, `original/`, `bewertung/` und am
  ETS-Projekt; neue Funktionen; Commits und Pushes.

## 2. AP12-1b: Installationsprüfung in einer neuen venv (09.12.2026)

### 2.1 Aufbau

- Arbeitsordner ausserhalb von OneDrive unter `%LOCALAPPDATA%\Temp\transferarbeit_ap12_1b\` (venv, Rohprotokolle,
  Prüfskripte). Die Rohdaten bleiben dort; eine Ablage im Repository ist nicht freigegeben.
- Projektstand: `051a377` (main = origin/main) mit den nicht versionierten Dokumentationsänderungen dieses Auftrags.
  `src/`, `tests/` und `config/` waren unverändert.
- Zusätzlich ein lokaler Klon (`git clone` aus dem Projektordner) auf demselben Commit.
- Broker: eigener Mosquitto-Prozess nur auf `127.0.0.1` mit eigener Konfiguration, nach der Prüfung beendet.
- KNX-Ziel `127.0.0.1:3699` (absichtlich ohne Gegenstelle); KNX Virtual wurde **nicht** verwendet.

### 2.2 Ergebnisse

| Nr. | Schritt | Ergebnis | Beleg (Rohdaten) |
|---|---|---|---|
| 1 | `py -3.14 -m venv` | Exit 0; Python 3.14.10, pip 26.2.2 | `protokoll.txt` |
| 2 | `pip install -r requirements.txt` | Exit 0; 12 Pakete installiert. Die meisten Dateien kamen aus dem lokalen pip-Zwischenspeicher, 2 Pakete wurden neu geladen | `protokoll.txt` |
| 3 | `pip check` | `No broken requirements found.` | `protokoll.txt` |
| 4 | Versionen der drei festgelegten Pakete | paho-mqtt 2.2.0, xknx 3.20.0, pywebview 6.2.1 – identisch mit der Projektumgebung (**berichtigt 11.12.2026:** pythonnet ist mittelbar und nicht festgelegt) | `neu.txt`, `projekt.txt` |
| 5 | Versionen der neun mittelbaren Pakete | **Abweichung:** bottle 0.13.5 (Projekt 0.13.4), cryptography 51.0.1 (Projekt 50.0.2). Entwicklungswerkzeuge (z. B. PyInstaller) fehlen erwartungsgemäss | `neu.txt`, `projekt.txt` |
| 6 | Tk und SQLite | Tk 9.0, SQLite 3.50.4 | bei der Prüfung abgelesen; in `protokoll.txt` nicht enthalten (**berichtigt 11.12.2026**) |
| 7 | `bridge --help` | Exit 0 | `protokoll.txt` |
| 8 | Offline-Regression (alle fünf Suiten nach `tests/LIESMICH.md`) | **1335 Tests OK**: grundlagen 312, bridge 539, gui 146, dozent 302, simulator 36 | `regression\*.txt` |
| 9 | Startprüfung mit lokalem Broker | Simulator Team 1: Start, Verbindung, `stop` → Exit 0. `bridge --einrichten` → Exit 0. Bridge: MQTT verbunden, KNX-Verbindungsversuche erwartungsgemäss gescheitert, Beenden mit CTRL_BREAK → Exit 0. Broker-Protokoll: Client-IDs `ga-t1-sim-…` und `ga-t1-br-…` verbunden, je 2 Statusmeldungen | `startpruefung.json`, `mosquitto.log`, `bridge_konsole.txt`, `simulator_ausgabe.txt` |
| 10 | GUI-Selbsttest der Dozenten-Anwendung | 103/103 bestanden (84 s) | `gui_selbsttest.txt` |
| 11 | Datenbank-Migration (Kopien der Testbestände) | Schema 1 → 3 mit `dozent.db.v1.bak`; Schema 2 → 3 mit `dozent.db.v2.bak`; Originale der Testdaten unverändert | `wiederherstellung\` |
| 12 | Export und Import (Team 3) | 15 Einträge, Inhalt nach der Rundreise identisch | `wiederherstellung\` |
| 13 | Lokaler Klon | Regression 1335 OK; `SHA256SUMS` von AP9 und AP7.7 im Klon gültig; ETS-Projekt und Originaldateien mit den Referenz-Prüfsummen | `regression\klon_*.txt` |

### 2.3 Befunde

| Nr. | Befund | Einordnung |
|---|---|---|
| B-1 | Mittelbare Pakete sind nicht festgelegt; eine Neuinstallation liefert neuere Versionen (Nr. 5). Die Regression lief trotzdem fehlerfrei | Wiederholbarkeit. **Entschieden 11.12.2026 (Q-14):** dokumentieren, keine vollständige Fixierung; umgesetzt in `installation.md` 3.4 |
| B-2 | Umgeleitete Konsolenausgabe ist ohne Abhilfe in cp1252 kodiert («ü» als Byte 0xFC). **Berichtigt 11.12.2026:** Die Ausgabe von AP12-1b selbst war UTF-8, weil `PYTHONIOENCODING` gesetzt war; der Nachweis stammt aus dem gezielten Test vom 11.12.2026 (Kapitel 2a) | Bestätigt AP11-Q-2. **Entschieden 11.12.2026:** nur dokumentieren; in `installation.md` 3.5 und `einschraenkungen.md` dokumentiert; keine Änderung an `src/` |
| B-3 | Paketinstallation nutzte grösstenteils den pip-Zwischenspeicher | Ein Rechner ohne Zwischenspeicher braucht Internetzugang; Download aller Pakete nicht separat geprüft |

### 2.4 Nicht geprüft

| Nr. | Punkt | Grund |
|---|---|---|
| IV-1 | Python-Installation auf einem frischen Rechner | kein frischer Rechner |
| IV-2 | Klonen von GitHub | nur lokaler Klon; kein Zugriff nach aussen vorgesehen |
| IV-5 | Mosquitto-Installation, Betrieb im Netz, Firewall | nur bestehende Installation, nur `127.0.0.1` |
| IV-6 | KNX Virtual und Laden des ETS-Testprojekts | manuell; vom Auftrag ausgenommen |
| IV-7 | WebView2 auf einem Zielrechner ohne Vorinstallation | kein Zielrechner |
| IV-8 | Getrennte Dozenten- und Team-PCs (E1) | ein PC |
| IV-9 | Sicherung, Wiederherstellung und Update als vollständiger Ablauf | am 09.12.2026 nur Migration und JSON-Rundreise (Nr. 11, 12); seit 11.12.2026 auf Dateiebene geprüft (Kapitel 2a), Sichtprüfung in den Fenstern offen |
| IV-10 | Windows 10 | kein Rechner |
| – | Echter Start der Dozenten-Anwendung (`app.py`) aus der neuen venv | nur über den GUI-Selbsttest belegt (Nr. 10) |

### 2.5 Aufräumen

Mosquitto, Simulator und Bridge der Prüfung sind beendet; kein Prozess blieb zurück. Der Arbeitsordner mit venv und
Rohdaten bleibt bis zur Abnahme bestehen und kann danach gelöscht werden.

## 2a. Ergänzende Prüfungen vom 11.12.2026 (ohne GUI)

Alle Prüfungen liefen mit Kopien ausserhalb von OneDrive. Der echte Datenordner, KNX Virtual und das Internet wurden
nicht verwendet. Rohdaten: `%LOCALAPPDATA%\Temp\transferarbeit_ap12_iv9\` und `…\transferarbeit_ap12_q2\`.

| Nr. | Prüfung | Ergebnis |
|---|---|---|
| E-1 | Datenbank sichern, ändern, wiederherstellen | Inhalt nach der Wiederherstellung gleich wie vorher |
| E-2 | Teamordner der Bridge sichern, löschen, wiederherstellen | `bridge.json` und Mapping (2 Zuordnungen) werden wieder geladen |
| E-3 | Update im Wegwerf-Klon: `e8f95fe` (Schema 2) → `git pull --ff-only` → `051a377` | `pip install` Exit 0, `pip check` ohne Befund; Datenbank auf Schema 3, Sicherung `.v2.bak` angelegt, Inhalt gleich |
| E-4 | Rückkehr zur alten Version | alter Code lehnt Schema 3 wie beschrieben ab; mit der `.v2.bak` läuft er |
| E-5 | PowerShell-Befehle zum Sichern und Wiederherstellen | beide erfolgreich (mit umgeleitetem `LOCALAPPDATA`) |
| E-6 | Kodierung bei umgeleiteter Ausgabe (Q-2), Bridge und Logging der Dozenten-Anwendung | ohne Einstellung cp1252, mit `PYTHONIOENCODING=utf-8` UTF-8 |
| E-7 | `.gitattributes`-Regel für `nachweise/S4/` | nur dieser Pfad betroffen; Dateien mit CRLF nach dem Auschecken byte-gleich |

**Nicht geprüft:** E-3 nutzte einen lokalen Klon, nicht GitHub (IV-2). Die Fenster der Anwendungen wurden nicht geöffnet.

## 3. AP12-2 und weitere Dokumentation (Stand 09.12.2026)

| Ergebnis | Datei | Stand |
|---|---|---|
| Installationsanleitung mit AP12-1b-Ergebnissen, Versionshinweis, Q-2-Abhilfe | [installation.md](../bedienung/installation.md) | aktualisiert |
| Vollständige Einschränkungsliste (Entscheid für eigene Datei) | [einschraenkungen.md](../bedienung/einschraenkungen.md) | neu, Entwurf |
| Hinweis OA-3 als bekanntes Verhalten; Verweise | [dozent.md](../bedienung/dozent.md) Kapitel 5.3 | ergänzt |
| Hinweise `basis` (AP7.7-OP-3) und G1/E1; Verweise | [bridge.md](../bedienung/bridge.md) Kapitel 4.5, 10, 11 | ergänzt |
| Drehbuch für BA-1 bis BA-12 | [bilder/LIESMICH.md](../bedienung/bilder/LIESMICH.md) | neu; Aufnahmen noch nicht erstellt |
| Ablage der S4-Nachweise | [nachweise/S4/LIESMICH.md](nachweise/S4/LIESMICH.md) | neu; Prüftermin offen (E-R-12) |

Die Bedienungsanleitungen sind damit **nicht** auf den Stand nach AP11 geprüft; das bleibt Teil von AP12-2/-6.

## 3a. Dokumentation vom 11.12.2026

| Ergebnis | Datei |
|---|---|
| Direkte und mittelbare Pakete getrennt, Sichern, Wiederherstellen, Update und Rückkehr mit Befehlen, IV-1 bis IV-10 einzeln | [installation.md](../bedienung/installation.md) |
| Startprobleme, Verweise auf Sicherung und Grenzen | [dozent.md](../bedienung/dozent.md), Kapitel 8.0 und 9 |
| Häufige Probleme, Umlaute, Einschränkungen berichtigt | [bridge.md](../bedienung/bridge.md), Kapitel 6, 8 und 9 |
| Einschränkungsliste berichtigt (F2, F3, P6) und vervollständigt | [einschraenkungen.md](../bedienung/einschraenkungen.md) |
| Zwölf konkrete Aufnahmeaufträge | [bilder/LIESMICH.md](../bedienung/bilder/LIESMICH.md) |
| Prüfliste und Formular für den Prüftermin | [nachweise/S4/](nachweise/S4/LIESMICH.md) |
| Nachträge zu belegten Widersprüchen | AP7.4, AP7.4f-5, AP7.5 (13.6), AP7.7 (10.6), Gesamtarchitektur, Entscheidungsprotokoll (E14) |
| README: venv-Pfad, «Entwurf» bei den Requirements, Bridge-Kurzstart, AP4-Status | [README.md](../../README.md) |

Das AP4-Protokoll bleibt bis zur Schlussabnahme unverändert (E-R-11).

## 3b. Abgleich nach AP11 (11.12.2026)

AP11 hat keinen Code geändert; Anleitungen und Programm passen deshalb weiterhin zusammen.

| Prüfung | Ergebnis |
|---|---|
| Versionen in `installation.md` gegen den Testrechner | Python 3.14.10, WebView2 158.0.4370.61, Mosquitto 2.1.4 und alle 12 Pakete stimmen; ETS 6.4.1 ergänzt |
| Version von KNX Virtual | nicht ermittelbar (kein Eintrag in den installierten Programmen); IV-6 bleibt offen |
| Einschränkungsliste | um die Befunde Ü-3 und Ü-4 aus AP11 ergänzt |
| Links in allen geänderten Dokumenten | keine defekten |

### Abnahmekriterien

| Nr. | Stand |
|---|---|
| V-AP12-1 Installationsanleitung | inhaltlich erfüllt; IV-1, IV-2, IV-5 bis IV-8 und IV-10 ungeprüft und so gekennzeichnet |
| V-AP12-2 Update und Wiederherstellung | erfüllt auf Dateiebene; Sichtprüfung offen |
| V-AP12-3 Einschränkungen | erfüllt bis auf die S4-Befunde |
| V-AP12-4 Bildschirmaufnahmen | **offen** (BA-1 bis BA-12) |
| V-AP12-5 README | erfüllt |
| V-AP12-6 AP7.7 Kap. 10.6, Entscheidungsprotokoll | erfüllt |
| V-AP12-7 keine Doppelungen | erfüllt |

### Fehlende manuelle Nachweise, einzeln

| Nr. | Nachweis | Nötig |
|---|---|---|
| BA-1 bis BA-7, BA-9, BA-10, BA-12 | Aufnahmen ohne KNX | Auftraggeber, 100 % Skalierung |
| BA-8, BA-11 | Aufnahmen mit KNX Virtual | Auftraggeber, eine Bridge |
| MN-1 | Sichtfreigabe der Aufnahmen | Auftraggeber |
| MN-2 | S4/OA-4 | Auftraggeber, etwa 1 bis 1,5 Stunden |
| MN-3 | Lesbarkeitsprüfung durch eine Lehrperson (freiwillig) | Lehrperson |
| IV-1 | Python auf frischem Rechner | Rechner ohne Python |
| IV-2 | Klon von GitHub | zweiter Rechner mit Zugang |
| IV-5 | Mosquitto im Schulnetz, Firewall | zweiter Rechner, Administratorrechte |
| IV-6 | KNX Virtual: Version, Installation, Testprojekt laden | Auftraggeber |
| IV-7 | WebView2 nachinstallieren | Rechner ohne WebView2 |
| IV-8 | getrennte PCs (E1) | zweiter PC; bleibt sonst Einschränkung |
| IV-9 | Sichtprüfung nach Wiederherstellung und Update | Auftraggeber, etwa 15 Minuten |
| IV-10 | Windows 10 | Rechner mit Windows 10 |

## 4. Offen

- Manuelle Prüfungen: IV-1, IV-2, IV-5 bis IV-8 und IV-10; bei IV-9 nur noch die Sichtprüfung.
- MN-1 (Sichtfreigabe BA-1 bis BA-12), MN-2 (S4-Ergebnis, E-R-12), MN-3 (optional).
- AP12-4 (Aufnahmen, manuell) und AP12-6 (Abnahme, letzte Durchsicht nach S4). AP12-5 ist erledigt.
- Versionierung dieser Dateien (nicht freigegeben).

# AP12 – Protokoll: Installations- und Bedienungsdokumentation

| | |
|---|---|
| **Stand** | 11.12.2026; nachgeführt 29.12.2026 (Prüftermin vom 28.12.2026, Commits `4b1ff61` und `2874c7b`) |
| **Status** | **formell abgenommen** (Entscheid des Auftraggebers vom 29.12.2026, Auftrag «Etappe 5»); V-AP12-1 bis V-AP12-7 erfüllt (Kapitel 3c). IV-2 seit 29.12.2026 **teilweise**: Klon von GitHub auf diesem PC geprüft, zweiter Rechner offen (Kapitel 3d). Ungeprüft bleiben IV-1, IV-5, IV-7, IV-8 (E1) und IV-10 sowie bei IV-6 Installation und Laden des Testprojekts; sie sind in `installation.md` Kapitel 9 als ungeprüft gekennzeichnet. Stand 11.12.2026: in Arbeit; Anleitungen, Einschränkungsliste und Aufnahmeaufträge inhaltlich vollständig (Kapitel 3 und 3a); AP12-1b (Kapitel 2) und IV-9 auf Dateiebene (Kapitel 2a) durchgeführt; Abgleich nach AP11 in Kapitel 3b |
| **Freigabe** | «Folgeauftrag – AP12-1b und Dokumentationsarbeiten fortsetzen» (09.12.2026) und «Folgeauftrag – AP12 fortsetzen und AP11 für die Durchführung vorbereiten» (11.12.2026); ohne Commit und Push. Bilder und S4-Befunde: Auftrag «Etappe 2» (28.12.2026), veröffentlicht mit `2874c7b`; Nachführung: Auftrag «Etappe 3 – Teil 1» (29.12.2026) |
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
| IV-6 | KNX Virtual und Laden des ETS-Testprojekts | manuell; vom Auftrag ausgenommen. **Nachtrag 29.12.2026:** Version am 28.12.2026 nachgewiesen (Kapitel 3c); Installation und Laden weiterhin ungeprüft |
| IV-7 | WebView2 auf einem Zielrechner ohne Vorinstallation | kein Zielrechner |
| IV-8 | Getrennte Dozenten- und Team-PCs (E1) | ein PC |
| IV-9 | Sicherung, Wiederherstellung und Update als vollständiger Ablauf | am 09.12.2026 nur Migration und JSON-Rundreise (Nr. 11, 12); seit 11.12.2026 auf Dateiebene geprüft (Kapitel 2a), Sichtprüfung in den Fenstern offen. **Nachtrag 29.12.2026:** Sichtprüfung IV-9a bis IV-9d am 28.12.2026 mit Testdaten bestanden (Kapitel 3c) |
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
| Drehbuch für BA-1 bis BA-12 | [bilder/LIESMICH.md](../bedienung/bilder/LIESMICH.md) | neu; Aufnahmen noch nicht erstellt (**Nachtrag 29.12.2026:** erstellt und eingebunden, Kapitel 3c) |
| Ablage der S4-Nachweise | [nachweise/S4/LIESMICH.md](nachweise/S4/LIESMICH.md) | neu; Prüftermin offen (E-R-12) (**Nachtrag 29.12.2026:** abgelegt mit `4b1ff61`, E-R-12 entschieden) |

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
| Version von KNX Virtual | nicht ermittelbar (kein Eintrag in den installierten Programmen); IV-6 bleibt offen. **Nachtrag 29.12.2026:** am 28.12.2026 aus der laufenden Programmdatei ermittelt (Kapitel 3c) |
| Einschränkungsliste | um die Befunde Ü-3 und Ü-4 aus AP11 ergänzt |
| Links in allen geänderten Dokumenten | keine defekten |

### Abnahmekriterien (Stand 11.12.2026; aktueller Stand in Kapitel 3c)

| Nr. | Stand |
|---|---|
| V-AP12-1 Installationsanleitung | inhaltlich erfüllt; IV-1, IV-2, IV-5 bis IV-8 und IV-10 ungeprüft und so gekennzeichnet |
| V-AP12-2 Update und Wiederherstellung | erfüllt auf Dateiebene; Sichtprüfung offen |
| V-AP12-3 Einschränkungen | erfüllt bis auf die S4-Befunde |
| V-AP12-4 Bildschirmaufnahmen | **offen** (BA-1 bis BA-12) |
| V-AP12-5 README | erfüllt |
| V-AP12-6 AP7.7 Kap. 10.6, Entscheidungsprotokoll | erfüllt |
| V-AP12-7 keine Doppelungen | erfüllt |

### Fehlende manuelle Nachweise, einzeln (Stand 11.12.2026; aktueller Stand in Kapitel 3c)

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

## 3c. Ergebnisse vom 28.12.2026 und Stand 29.12.2026

Prüftermin S4/OA-4 mit Sichtprüfung IV-9, KNX-Teil (IV-6, BA-8, BA-11) und Aufnahmen BA-1 bis BA-12; Belege:
[Rückmeldung](nachweise/S4/rueckmeldung.md), [Arbeitsprotokoll](nachweise/S4/pruefprotokoll_20261228.md)
(veröffentlicht mit `4b1ff61`). Bilder und S4-Befunde in den Anleitungen: Commit `2874c7b`.

| Punkt | Ergebnis | Beleg |
|---|---|---|
| MN-2: S4/OA-4 | S4 bestanden mit Befund (fünf Befunde); OA-4 B1 nicht auslösbar und erledigt, G8 bestanden; E-R-12 angenommen, keine Codeänderung | Rückmeldung; Entscheide des Auftraggebers im Arbeitsprotokoll |
| AP12-4, MN-1: BA-1 bis BA-12 | alle zwölf erstellt, vom Auftraggeber freigegeben, unverändert eingebunden in `dozent.md` (BA-1 bis BA-8) und `bridge.md` (BA-9 bis BA-12) | [bilder/LIESMICH.md](../bedienung/bilder/LIESMICH.md) Kapitel 5; `2874c7b` |
| S4-Befunde in der Einschränkungsliste | Befunde 1 bis 5 sowie B1 und G8 in `einschraenkungen.md` Kapitel 4 und 5; Befunde 2, 3 und 5 als «Befund, nicht beurteilt» | `2874c7b` |
| IV-9: Sichtprüfung | **IV-9a bis IV-9d bestanden, mit Testdaten** aus der Prüfumgebung: Sichern nach `installation.md` 5.2 und Wiederherstellen nach 5.3 in einem umgeleiteten Datenordner im Prüfordner (IV-9a), Daten in der Dozenten-Anwendung (IV-9b) und in der Bridge (IV-9c) wie vorher, Datenbank im alten Format geöffnet mit angelegter Sicherung `dozent.db.v2.bak` (IV-9d); der echte Datenordner blieb unverändert. **Entscheid 29.12.2026:** die Sichtprüfung mit Testdaten genügt | Arbeitsprotokoll, IV-9a bis IV-9d |
| IV-6: KNX Virtual | **Version 2.6.1.0 nachgewiesen** (Datei- und Produktversion von `KV.exe`, aus der laufenden Datei gelesen). **Entscheid 29.12.2026:** genügt für den Versionsnachweis. **Installation** und **Laden des Testprojekts** sind **ungeprüft**; aus dem Versionsnachweis folgt kein Nachweis dafür | Arbeitsprotokoll, IV-6 |
| MN-3 (freiwillig) | nicht durchgeführt | – |

**Abnahmekriterien (Stand 29.12.2026):**

| Nr. | Stand |
|---|---|
| V-AP12-1 Installationsanleitung | inhaltlich erfüllt; IV-1, IV-2, IV-5, IV-7, IV-8 und IV-10 sowie bei IV-6 Installation und Laden ungeprüft und so gekennzeichnet; IV-6 Version nachgewiesen |
| V-AP12-2 Update und Wiederherstellung | **erfüllt**: Dateiebene (11.12.2026, Kapitel 2a) und Sichtprüfung IV-9a bis IV-9d mit Testdaten (28.12.2026) |
| V-AP12-3 Einschränkungen | **erfüllt**: S4-Befunde ergänzt (`einschraenkungen.md` 4 und 5) |
| V-AP12-4 Bildschirmaufnahmen | **erfüllt**: Mapping-Verwaltung mit Liste (BA-1), Bearbeiten (BA-2, BA-5), Zuweisen (BA-3) und Import (BA-4); Hauptreiter der Dozenten-Anwendung (BA-6 bis BA-8) und der Bridge (BA-9, BA-11, BA-12). Bei BA-2 liegen «Prüfen», «Speichern» und «Verwerfen» ausserhalb des Bildausschnitts (in der Bildunterschrift vermerkt) |
| V-AP12-5 README | erfüllt (Stand 11.12.2026) |
| V-AP12-6 AP7.7 Kap. 10.6, Entscheidungsprotokoll | erfüllt (Stand 11.12.2026) |
| V-AP12-7 keine Doppelungen | erfüllt (Stand 11.12.2026) |

**Ungeprüft bleiben** (in `installation.md` Kapitel 9 so gekennzeichnet, blockieren die Abgabe nicht): IV-1 (Rechner
ohne Python), IV-2 (Klon von GitHub; nur lokaler Klon geprüft), IV-5 (Schulnetz, Firewall), IV-6 Installation und
Laden des Testprojekts, IV-7 (Rechner ohne WebView2), IV-8 / E1 (mehrere PCs; bleibt nicht nachgewiesen), IV-10
(Windows 10).

## 3d. IV-2: Klon von GitHub auf diesem PC (29.12.2026)

Auftrag «Etappe 5» (29.12.2026): zusätzlicher Klon direkt von GitHub in einem Ordner ausserhalb von OneDrive, als
**ergänzender Nachweis für diesen PC**. Ein Test auf einem zweiten PC ist damit **nicht** erbracht.

| Prüfung | Ergebnis |
|---|---|
| Klon | `git clone` von GitHub am 29.12.2026, 11:15, nach `%LOCALAPPDATA%\Temp\transferarbeit_iv2\klon` (ausserhalb von OneDrive); Anmeldung über die auf diesem PC gespeicherten Git-Zugangsdaten |
| Stand | HEAD `a5e8b69` (= `origin/main`); 603 Dateien, Index identisch mit dem Arbeitsrepository; Arbeitsbaum sauber |
| Nicht veröffentlicht | `bewertung/` fehlt im Klon (wie vorgesehen); `Transferbericht_Entwurf.md` nur als anonymisierte Vorlage |
| Integrität | ETS-Projekt SHA-256 `f24b546c…` unverändert; Prüfsummen AP7.7 96/96, AP9 169/169, AP11 33/33, S4 26/26 gültig (`-text`-Regeln wirken) |
| Prüfung nach `installation.md` 3.5 | `python -B -m bridge --help` Exit-Code 0; `pip check` ohne Befund; paho-mqtt 2.2.0, xknx 3.20.0, pywebview 6.2.1 |
| Offline-Regression nach `tests/LIESMICH.md` 3.1 im Klon | grundlagen 312, bridge 539, gui 146, dozent 302, simulator 36 = **1335 Tests, alle OK**; Arbeitsbaum danach weiterhin sauber |

**Grenzen:** dieselbe venv und derselbe Rechner wie bisher (keine Neuinstallation, keine neue venv); kein
GUI-Selbsttest im Klon. Die Ausgaben liegen im Prüfordner `%LOCALAPPDATA%\Temp\transferarbeit_iv2\ausgabe\` und
sind nicht im Repository abgelegt (ein Nachweisordner bräuchte eine Freigabe, `CLAUDE.md` 4).

## 4. Offen

**Stand 29.12.2026 (Etappe 5):** AP12 ist formell abgenommen. Offen bleiben nur die als ungeprüft gekennzeichneten
externen Prüfungen (IV-1, IV-2 zweiter Rechner, IV-5, IV-6 Installation und Laden, IV-7, IV-8, IV-10) und MN-3.
Mit AP10 kommt ein Abschnitt zu den EXE-Programmen in `installation.md` hinzu ([AP10-Konzept](AP10_konzept_exe.md) U-7).

**Nachtrag 29.12.2026 (AP13):** Neu ist die Anleitung für die Teams [team_editor.md](../bedienung/team_editor.md);
nachgeführt sind `dozent.md` (4.10), `bridge.md` (1, 7.3), `installation.md` (4.6, 5.1, 5.2, 8) und
`einschraenkungen.md` (Kapitel 8). Die Bildschirmaufnahmen BA-13 bis BA-15 sind beauftragt, aber noch nicht erstellt
(MN-1). Diese Ergänzungen gehören zu AP13 ([Protokoll](AP13_team_mapping_editor.md) Kapitel 7); die Abnahme von AP12
bleibt unberührt.

**Nachtrag 30.12.2026 (Zweitrechner-Test, [AP13-Protokoll](AP13_team_mapping_editor.md) Kapitel 6e):** In
`installation.md` Kapitel 9 sind nachgeführt:
- **IV-5:** Die Verbindung von einem zweiten Rechner wurde nur zu einem Test-Broker aus dem Skript geprüft, nicht zum
  installierten Dienst. IV-5 bleibt offen.
- **IV-6:** Das Testprojekt wurde im Zweitrechner-Test geladen und verwendet (Angabe des Auftraggebers). Die
  Installation von KNX Virtual bleibt ungeprüft; IV-6 bleibt teilweise.
- **IV-8:** präzisiert: Ein separater Rechner für ein Team wurde geprüft; mehrere Team-PCs bzw. Mehrteam-Betrieb sind
  damit nicht nachgewiesen; E1 bleibt «nicht nachgewiesen» (Entscheid des Auftraggebers vom 30.12.2026). IV-8 bleibt
  offen.
- IV-2 ist unverändert, weil im Test kein Klon von GitHub auf dem zweiten Rechner erfolgte.

Die Abnahme von AP12 bleibt unberührt.

**Stand 29.12.2026 (Etappe 3):**

- Abnahme AP12 durch den Auftraggeber (AP12-6). **Nachtrag Etappe 5: erledigt.**
- Externe Prüfungen nach Kapitel 3c, sofern Rechner und Netz verfügbar werden; sonst bleiben sie ungeprüft.
- MN-3 (freiwillig).
- Erledigt am 29.12.2026: `installation.md` Kapitel 9 (IV-6 teilweise, IV-9 erledigt) und die Tabelle der
  Voraussetzungen (Version KNX Virtual) sind nachgeführt.

**Stand 11.12.2026:**

- Manuelle Prüfungen: IV-1, IV-2, IV-5 bis IV-8 und IV-10; bei IV-9 nur noch die Sichtprüfung.
- MN-1 (Sichtfreigabe BA-1 bis BA-12), MN-2 (S4-Ergebnis, E-R-12), MN-3 (optional).
- AP12-4 (Aufnahmen, manuell) und AP12-6 (Abnahme, letzte Durchsicht nach S4). AP12-5 ist erledigt.
- Versionierung dieser Dateien (nicht freigegeben). Nachtrag 29.12.2026: versioniert und gepusht mit `3cafb4f`,
  `4b1ff61` und `2874c7b`.

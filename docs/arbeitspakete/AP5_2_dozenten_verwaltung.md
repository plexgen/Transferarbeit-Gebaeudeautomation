# AP5.2 – Dozenten-Verwaltung: Teams, Broker, Simulatorsteuerung, S3 und S6

| | |
|---|---|
| **Datum** | 05.12.2026 |
| **Status** | umgesetzt, offline geprüft und manuell abgenommen (G1–G14, Z1, Z2 am 05.12.2026); freigegebene Nacharbeit B1, B2, B4, B5, B6 umgesetzt (06.12.2026, Kapitel 6b); visuelle Abnahme B1/B2 im echten Fenster (06.12.2026, Kapitel 6c): B2 bestanden, B1 teilweise bestanden; **abgeschlossen** und versioniert (Commit «AP5.2: Abnahme dokumentieren und abschliessen»); offen bleiben OA-3 (nicht freigegeben) und OA-4 (Kapitel 8, Stand 07.12.2026 unverändert); OA-1 durch AP7.7 erledigt (Nachtrag 06.12.2026). **Nachtrag 29.12.2026:** OA-4 erledigt (Prüftermin 28.12.2026: B1 nicht auslösbar und vom Auftraggeber als erledigt entschieden, G8 bestanden, Kapitel 8b); OA-3 bleibt bekanntes Verhalten (Entscheid 09.12.2026) |
| **Grundlage** | Auftrag «AP5.2 – Vollständige Implementierung der Dozenten-Verwaltung» (05.12.2026) mit den Festlegungen in [entscheidungsprotokoll.md](../architektur/entscheidungsprotokoll.md), Abschnitt «Festlegungen zu AP5.2» |
| **Vorgänger** | AP5 ([AP5_prozessverwaltung.md](AP5_prozessverwaltung.md)), AP6; Git-Stand `cc2d7a4` |
| **Ergebnis** | Offline-Regression nach der Nacharbeit 1185/1185 OK (Grundlagen 284, Bridge 501, GUI 143, Dozent 221, Simulator 36; vorher 1180/1180); S3-Härtetests K-S3-1…7 bestanden, harter Abbruch höchstens **0,0084 s** (Kriterium 2 s) |
| **Nicht im Umfang** | AP5.3 (MQTT-Monitor, S5), AP7.7, Einbindung der Einzelinstanz in die Bridge (S2) |

## 1. Umgesetzte Funktionen

| Bereich | Umsetzung |
|---|---|
| Gemeinsamer Broker | genau ein Broker für alle Teams in SQLite (Host, Port, Topic-Basis); Host als IPv4-Adresse oder DNS-Name, IPv6, Schema (`mqtt://`), Port im Host, Leerzeichen und ungültige Labels abgelehnt; **keine Namensauflösung**; Port 1–65535; Topic-Basis nach `topics.pruefe_basis`, vorerst höchstens 12 Zeichen |
| Kein Standard-Broker | `SimulatorKonfig.broker` hat keinen Standardwert mehr; ohne gespeicherten gültigen Broker wird kein Simulator gestartet (verständliche Meldung). Die Dozenten-Anwendung übergibt `--broker` immer; der Standardwert des direkt aufgerufenen Simulator-Skripts wird über sie nie wirksam |
| Teamverwaltung | Teams 1–10 bleiben erhalten; Name (nicht leer, höchstens 40 Zeichen, Rand-Leerzeichen entfernt), aktiv, Zufallsstartwert (leer oder 0–2³¹−1), Startwerte (Prüfung des Simulators, E19). Inaktive Teams sind nicht startbar |
| Simulator-Konfiguration | entsteht nur in Python (`dozent/teams.py`) aus der Datenbank; die Oberfläche übergibt **nur die Teamnummer**. Team-Topics werden nie gespeichert, sondern aus Topic-Basis und Teamnummer abgeleitet |
| Steuerung | Start, Stopp, manueller Neustart, «Alle stoppen»; Mehrfachstart abgelehnt; keine freien Prozessbefehle; **keine MQTT-Befehle** |
| Oberfläche | Reiter «Simulatoren» (`web/simulatoren.js`): Broker-Formular, Tabelle der Teams 1–10 mit Name, aktiv, Startparametern, Zustand, Laufzeit, Neustartversuchen, tatsächlich verwendetem Broker, Fehlermeldung, Hinweis «ohne Absicherung» und Hinweis auf ältere Konfiguration; Team-Bearbeitung. Abfrage im Sekundentakt (E6) nur bei sichtbarem Bereich, ohne Überlappung |
| Konfigurationsänderungen | wirken beim nächsten Start; kein automatischer Neustart; laufende Simulatoren mit abweichender Konfiguration werden mit den betroffenen Feldern gekennzeichnet |
| Einzelinstanz | Betriebssystem-Sperre (`msvcrt.locking`) auf `%LOCALAPPDATA%\Transferarbeit-GA\dozent\dozent.lock`; zweite Instanz: Meldung, Exit-Code 1, vor Logdatei, Datenbank, Fenster und Simulatoren. Modul `common/einzelinstanz.py` für die Bridge wiederverwendbar |
| S3 Job Object | `dozent/windows_job.py`: ein Job pro Prozessverwaltung mit `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`, Zuordnung unmittelbar nach `Popen`, Handle nicht vererbbar; Fehlschlag wird protokolliert und als «ohne Absicherung» angezeigt |
| S6 Logdatei | `%LOCALAPPDATA%\Transferarbeit-GA\dozent\dozent.log`, 1 MiB, 4 Sicherungen, UTF-8, INFO bzw. DEBUG mit `--debug`, vollständige Tracebacks, `sys.excepthook` und `threading.excepthook`; ohne Teamnamen, MQTT-Nutzdaten und Benutzerpfade |
| M5 | nach dem Schliessen des Fensters (auch nach einem Fehler der Oberfläche) werden alle Simulatoren geordnet heruntergefahren |

## 2. Dateien

| Datei | Art | Inhalt |
|---|---|---|
| `src/common/broker.py` | neu | Prüfung Host, Port, Topic-Basis; `BrokerKonfiguration` |
| `src/common/einzelinstanz.py` | neu | Einzelinstanz-Sperre |
| `src/common/datenbank.py` | geändert | Schema-Version 2, Migration mit Sicherung, Team- und Brokerfunktionen |
| `src/dozent/teams.py` | neu | Team- und Brokerverwaltung, Simulator-Konfiguration aus der Datenbank, Abweichungen |
| `src/dozent/windows_job.py` | neu | Job Object über `ctypes` |
| `src/dozent/prozesse.py` | geändert | kein Standard-Broker, Job-Zuordnung, `abgesichert`, `laufzeit_s`, `aktive_konfig()`, Protokollmeldungen |
| `src/dozent/api.py` | geändert | 9 neue API-Methoden (E11), Fehlerart `start_nicht_moeglich` |
| `src/dozent/app.py` | geändert | Startablauf mit Einzelinstanz, Logdatei, Ausnahme-Hooks, M5 |
| `src/web/index.html`, `style.css` | geändert | Reiter und Bereich «Simulatoren» |
| `src/web/simulatoren.js` | neu | Oberfläche des Simulatorbereichs |
| `tests/grundlagen/test_ap5_2_grundlagen.py` | neu | 26 Tests |
| `tests/grundlagen/_altbestand_v1.dozentdb` | neu | echte Datenbank der Version 1 (SHA-256 `8803109638f1e9d34fffbffc3e63edf7a5ec8be6c72e526d9511619ba68258cb`) |
| `tests/dozent/test_ap5_2_verwaltung.py` | neu | 35 Tests |
| `tests/dozent/test_windows_job.py` | neu | 7 Härtetests K-S3-1…7 |
| `tests/grundlagen/test_datenbank_ap6.py`, `tests/dozent/test_api.py`, `test_app.py`, `test_mappings.py`, `test_prozesse.py`, `test_prozesse_simulator.py`, `test_herunterfahren.py` | geändert | an Schema-Version 2, Broker-Pflicht, neue API-Methoden und umgeleitetes `LOCALAPPDATA` angepasst |
| `docs/architektur/gesamtarchitektur.md`, `entscheidungsprotokoll.md`, `docs/arbeitspakete/AP5_prozessverwaltung.md`, `tests/LIESMICH.md` | geändert | Nachführung (Kapitel 7) |

## 3. Migration und Sicherung

- **Ablauf:** Version lesen → bei Version 1 Sicherungskopie `dozent.db.v1.bak` (über `sqlite3.backup`, danach
  `integrity_check` und Versionsprüfung der Kopie; vorhandene Sicherung nie überschrieben, sonst Name mit
  Zeitstempel) → Migration in **einer** Transaktion (`broker_v2` anlegen, Zeile übernehmen mit Topic-Basis
  `B-TGA-23-T-a`, alte Tabelle löschen, umbenennen, `user_version = 2`).
- **Abbruch:** mehr als eine Broker-Zeile oder ein SQLite-Fehler → «… Datenbank unverändert», kein Fenster.
  Version > 2 wird abgelehnt.
- **Nachweis mit echter Altdatenbank:** `_altbestand_v1.dozentdb` wurde vor der Codeänderung mit dem Code von
  `cc2d7a4` erzeugt (Teams 1–10, Team 3 umbenannt und inaktiv, Team 4 mit Zufallsstartwert und Startwerten,
  Vorlage mit drei Zuordnungen, Teamkopien Team 2 und 5 – Team 5 geändert –, ein Broker). Geprüft: alle Daten
  unverändert übernommen, Sicherung vorhanden und lesbar, keine zweite Migration, Fehler mitten in der Migration
  lässt die Datei **byteidentisch**, mehrere Broker brechen ab, leere Broker-Tabelle funktioniert.
- **Echte Benutzerdatenbank:** Auf dem Entwicklungsrechner existiert keine `dozent.db`; es stand keine reale
  Migration an. Alle Tests arbeiten in temporären Ordnern.

## 4. Tests

### 4.1 Abdeckung der geforderten Prüfpunkte

| Prüfpunkt | Test |
|---|---|
| Migration, Sicherung | `test_ap5_2_grundlagen` (Migration, Sicherung, kein Überschreiben, Abbruch, Version 3), `test_app.test_s5` |
| Broker-Validierung | `test_ap5_2_grundlagen` (Broker), `test_ap5_2_verwaltung.TestBrokerUndTeams` (u. a. `::1`, `[fe80::1]`, `mqtt://x`, `host:1883`, `300.1.1.1`, Basis 13 Zeichen) |
| Kein Start ohne Broker | `test_start_ohne_broker_abgelehnt`, `test_ohne_broker_kein_start`, `test_prozesse` (A10) |
| Inaktives Team | `test_start_inaktives_team_abgelehnt`, `test_inaktives_team_nicht_startbar` |
| Topic-Ableitung, keine fremden Topics | `test_konfig_aus_datenbank_mit_abgeleiteten_topics`, `test_team_topics_nur_eigene` (team1 kein Präfix von team10), `test_nur_teamnummer_wird_angenommen` |
| Mehrfachstart | `test_start_mehrfachstart_neustart_stopp` (kein zweiter Prozess) |
| Zweite Instanz | `test_zweite_instanz_im_prozess`, `test_zweite_instanz_als_skript_und_freigabe_nach_hartem_ende` (echtes `app.py`) |
| Sperre nach hartem Abbruch frei | Skripttest oben (Halter mit `kill()` beendet) und `test_ap5_2_grundlagen` (Einzelinstanz) |
| K-S3-1…7 | `test_windows_job.py` (Kapitel 5) |
| Geordnetes und erzwungenes Beenden | K-S3-5, `test_herunterfahren.py`, `test_m5_simulatoren_nach_fensterende_beendet` |
| Logrotation | `test_rotation` (genau `dozent.log` bis `.4`, jede Datei ≤ 1 MiB) |
| Datenschutz im Log | `test_datenschutz_teamname_und_pfade` (kein Teamname, kein `%USERPROFILE%`- oder Temp-Pfad im Klartext, auch in `/`- und Grossschreibung) |
| Hooks und Tracebacks | `test_ausnahme_hooks`, `test_fehler_mit_vollstaendigem_traceback_in_datei` |
| Oberfläche statisch | `TestWeboberflaecheSimulatoren` (keine `innerHTML`/`eval`/URLs/MQTT, API-Namen existieren, genau eine `setTimeout`-Kette mit 1000 ms) |

### 4.2 Offline-Regression (05.12.2026, Python 3.14, venv, `-B -W error::DeprecationWarning`)

| Bereich | Muster | Ergebnis | Dauer |
|---|---|---|---|
| `tests/grundlagen` | `test_*.py` | 283/283 OK | 10 s |
| `tests/bridge` | `test_*.py` | 501/501 OK | 48 s |
| `tests/gui` | `test_*.py` | 143/143 OK | 8 s |
| `tests/dozent` | `test_*.py` | 217/217 OK | 104 s |
| `tests/simulator` | `test_[pst]*.py` | 36/36 OK | 17 s |

Keine übersprungenen Tests. A20 (`test_prozesse_simulator.py`) verbindet sich wie bisher nur mit `127.0.0.1:1`
(lokal, absichtlich nicht erreichbar). Keine Verbindung zu MQTT-Brokern, KNX oder anderen Netzdiensten.

### 4.3 Während der Umsetzung gefundene Fehler

| Befund | Behebung |
|---|---|
| `_pywebview_logging_anpassen` setzte auch beim Datei-Handler (hängt ebenfalls am Logger `pywebview`) den Konsolen-Formatter: Logdatei ohne Traceback und ohne Pfadanonymisierung | Datei-Handler ausgenommen; Test prüft Traceback und Format in der Datei |
| Einzelinstanz-Halter im Test gab die Sperre sofort frei (Objekt nicht referenziert) | Referenz gehalten (Testfehler, nicht Code) |
| K-S3-7: erster Nachweis beruhte auf Fehler 24 (falsche Puffergrösse) statt auf ungültigem Handle | Puffer exakt 48 Byte, Fehler 6 verlangt, Gegenprobe im Elternprozess |

## 5. S3 – Härtetests K-S3-1…7

Messung: Zeit vom harten Beenden des Prozesses mit der Prozessverwaltung bis alle Simulatorprozesse beendet
sind (`WaitForSingleObject` auf Prozess-Handles). Testprozesse: `_fake_simulator.py` (Modus `normal` bzw.
`haengt`, reagiert nicht auf `stop`). Ein fremder Python-Prozess läuft jeweils mit und muss überleben.

| Test | Inhalt | Lauf 1 (Einzellauf) | Lauf 2 (Regression) |
|---|---|---|---|
| K-S3-2 | 10 reagierende Simulatoren, Verwaltung hart beendet; **10 Wiederholungen** | max 0,0084 s, Mittel 0,007 s; Interpreter direkt im Job 10/10 | max 0,0080 s, Mittel 0,0068 s; 10/10; 30 Prozesse im Job |
| K-S3-3 | 3 hängende Simulatoren; **20 Wiederholungen** | max 0,0058 s, Mittel 0,005 s | max 0,0055 s, Mittel 0,0048 s; 9 Prozesse im Job |
| K-S3-4 | 3 hängende Simulatoren, nur das Startprogramm der Verwaltung beendet; **5 Wiederholungen** | max 0,0058 s, Mittel 0,0052 s | max 0,0060 s, Mittel 0,0053 s |
| K-S3-1 | 50 Starts (5 Runden × 10) | 50/50 abgesichert, Startprogramm und Interpreter 50/50 im Job; je Runde 30, 29, 29, 30, 29 Prozesse; 0 nach Stopp | 50/50; je Runde 30, 30, 29, 26, 29; 0 nach Stopp |
| K-S3-5 | geordnetes Herunterfahren von 10 Simulatoren | 0,03 s, alle Exit-Code 0, nichts erzwungen, 0 Prozesse danach | 0,027 s, alle 0, nichts erzwungen, 0 danach |
| K-S3-6 | Zuordnung scheitert (Job geschlossen; Windows-Fehler 5 nachgebildet) | Simulator läuft, «ohne Absicherung», Warnung im Log | gleich |
| K-S3-7 | Handle nicht vererbbar | `HANDLE_FLAG_INHERIT` nicht gesetzt; Abfrage im Kindprozess gescheitert, Gegenprobe im Elternprozess erfolgreich | ebenso; Fehlercode im Kindprozess 6 (ungültiges Handle) |

Ergebnis: Das Kriterium von höchstens 2 s ist in allen 70 Abbrüchen (35 je Lauf) mit grossem Abstand erfüllt;
fremde Python-Prozesse wurden nie beendet.

**Befund conhost:** Pro Simulator liegen **drei** Prozesse im Job – venv-Startprogramm `python.exe`,
`conhost.exe` (entsteht trotz `CREATE_NO_WINDOW`) und der Interpreter. Die Zahl je Runde schwankt (26–30), weil
`conhost.exe` zum Messzeitpunkt nicht immer schon bzw. noch läuft; der Test lässt deshalb 20–30 zu und prüft
die Simulatoren selbst einzeln.

## 6. Einschränkungen

- **Oberfläche:** automatisiert nur statisch geprüft; manuell im echten pywebview-Fenster abgenommen
  (Kapitel 6a). Nicht geprüft: andere Bildschirmgrössen und DPI-Stufen (S4), Fehlerfälle des echten Simulators
  (z. B. nicht erreichbarer Broker) in der Oberfläche.
- **Echter Simulator:** nur gegen eine lokale Mosquitto-Testinstanz (`127.0.0.1:1883`) in der manuellen Abnahme;
  kein externer Broker.
- Ein nicht absicherbarer Simulator (Zuordnung gescheitert) bleibt beim harten Ende der Anwendung wie in AP5
  zurück, wenn er zusätzlich hängt; er wird gekennzeichnet und protokolliert.
- Topic-Basis vorerst höchstens 12 Zeichen (bis S5 in AP5.3).
- Einzelinstanz der Bridge (S2) nicht eingebunden; nur das Modul ist vorbereitet.
- Gespeicherte Startwerte, die ausserhalb der Oberfläche ungültig gemacht wurden, verhindern den Start mit
  Meldung (kein stilles Korrigieren).

## 6a. Manuelle Abnahme der Oberfläche (05.12.2026)

**Umgebung:** echte Dozenten-Anwendung (`python -B src/dozent/app.py`, venv, Python 3.14.10, WebView2 158) im
maximierten Fenster (1721 × 1033 px); `LOCALAPPDATA` auf einen temporären Abnahmeordner umgeleitet (Datenbank,
Sperr- und Logdatei nur dort; das echte Benutzerprofil blieb unverändert). Lokaler Testbroker: Mosquitto 2.1.4
mit temporärer Konfiguration `listener 1883 127.0.0.1`, `allow_anonymous true`, `persistence false` (Dienst
unverändert «Manuell/gestoppt»). Echte Simulatoren (`src/simulator/hallenbad.py`), höchstens drei gleichzeitig.
Bedienung durch den Projektverantwortlichen; Nachweise über Fensteraufnahmen (nur das Anwendungsfenster,
`PrintWindow`), Logdatei, Prozessliste (`Get-CimInstance`) und TCP-Verbindungen. Alle MQTT-Verbindungen gingen
ausschliesslich an `127.0.0.1:1883`; keine KNX-Verbindung.

| Nr. | Prüfung | Soll | Ist | Ergebnis |
|---|---|---|---|---|
| G1 | Start | Fenster, Reiter «Mappings» aktiv, Log «gestartet», Teams 1–10 angelegt | wie Soll; Daten nur im Abnahmeordner | bestanden |
| G2 | Reiter «Simulatoren» | Broker-Formular, Tabelle mit 8 Spalten, «Alle stoppen» | vorhanden; Spalte «Aktionen» rechts abgeschnitten, per Scrollen bedienbar (B1) | bestanden mit Befund B1 |
| G3 | Teams 1–10, ohne Broker | Zeilen 1–10, Hinweis «Noch kein MQTT-Broker konfiguriert», Start gesperrt | wie Soll | bestanden |
| G4 | Broker `::1` | Fehlermeldung, nichts gespeichert | Broker-Tabelle leer; Meldung «IPv6 wird nicht unterstützt» nur ganz unten unter der Tabelle (B2) | bestanden mit Befund B2 |
| G5 | Broker `127.0.0.1:1883`, Basis `Abnahme` | gespeichert, angezeigt, Start freigegeben | wie Soll; DB genau eine Zeile; Log «erstmals gespeichert» | bestanden |
| G6 | Team 2 umbenennen, Team 3 inaktiv | Name sichtbar, Team 3 nicht startbar | «Abnahme 2» gespeichert; Team 3 «nein», Start gesperrt; Log nur Feldnamen, kein Teamname | bestanden |
| G7 | Team 1 starten | «startet» → «läuft», Broker angezeigt, ein Simulator | PID 8540 → 15692 mit `--broker 127.0.0.1 --port 1883 --basis Abnahme`, Job Object zugeordnet; «läuft» nach 20,0 s (B3); Anzeige «127.0.0.1:1883 · Abnahme» | bestanden |
| G8 | Doppelstart | kein zweiter Prozess | weiterhin genau ein Simulator für Team 1, kein zweiter Start im Log; Knopfzustand vom Bediener nicht ausdrücklich bestätigt | bestanden (Prozessnachweis) |
| G9 | Sekundentakt | Laufzeit zählt sekundenweise | 00:00:14 → 00:00:16 in ≈ 1,3 s zwischen zwei Aufnahmen, fortlaufend | bestanden |
| G10 | Basis ändern bei laufendem Team 1 | Hinweis «ältere Konfiguration (Topic-Basis)», kein Neustart | wie Soll; verwendete Basis weiterhin «Abnahme»; eingegeben wurde «Abnahme 2» (B4) | bestanden |
| G11 | Neu starten | geordneter Stopp, Start Nr. 2 mit neuer Basis, Hinweis weg | alte PIDs beendet, neu 25128 → 27528 mit `--basis "Abnahme 2"`; «läuft»; Hinweis weg | bestanden |
| G12 | Stopp | «gestoppt», Exit-Code 0, kein Prozess | nach 0,1 s gestoppt (Exit-Code 0); kein Prozess, keine Verbindung | bestanden |
| G13 | Teams 1, 2, 4 starten, «Alle stoppen» | alle gestoppt | alle drei «läuft», danach in 0,1 s «gestoppt (Exit-Code 0)»; kein Prozess | bestanden |
| G14 | Teams 1, 2 laufend, Fenster schliessen (M5) | alle Simulatoren geordnet beendet, App Exit-Code 0 | «Fenster geschlossen», beide in 0,11 s gestoppt (Exit-Code 0), «erzwungen [], nicht beendet []», App Exit-Code 0; alle PIDs beendet (B5) | bestanden mit Befund B5 |
| Z1 | zweite Instanz bei laufendem Simulator | Meldung «läuft bereits», Exit-Code 1, kein Fenster, kein Logeintrag | wie Soll (Log 10 → 10 Zeilen) | bestanden |
| Z2 | App mit 3 laufenden Simulatoren hart beendet (`Stop-Process -Force`) | alle Simulatoren ≤ 2 s beendet, Sperre frei | alle 6 Prozesse nach höchstens **0,0177 s** beendet; keine Verbindung offen; Sperre wieder erwerbbar; Broker unberührt | bestanden |

**Befunde (keine Korrektur während der Abnahme):**

| Nr. | Befund | Schwere | Korrekturvorschlag |
|---|---|---|---|
| B1 | Tabelle breiter als das Fenster; Spalte «Aktionen» abgeschnitten (bedienbar per Scrollen) | gering (Darstellung); **behoben** (6b) | Aktionsknöpfe kompakter bzw. umbrechen lassen, Spalte «Meldung» umbrechen; Prüfung mit S4 (DPI) |
| B2 | Fehlermeldungen beim Speichern erscheinen nur im Meldungsfeld unter der Tabelle, nicht beim Formular | gering (Bedienbarkeit); **behoben** (6b) | Broker-Fehler zusätzlich in `#sim-broker-status` anzeigen oder Meldungsfeld über die Tabelle verschieben |
| B3 | «startet» dauert 20 s, obwohl der Simulator schon verbunden ist | Hinweis, AP5-Auslegung (`START_BESTAETIGUNG`); **offen**, nicht freigegeben | keine Änderung in AP5.2; früheres «läuft» über die Online-Meldung mit dem MQTT-Monitor (AP5.3) |
| B4 | Topic-Basis mit Leerzeichen im Inneren («Abnahme 2») wird angenommen (AP3-Regel) | Entscheid nötig; **freigegeben und behoben** (6b) | Leerzeichen in der Topic-Basis ablehnen (Regeländerung, mit S5/AP5.3), nur nach Freigabe |
| B5 | Logzeile «Simulatoren beendet: gestoppt [1, 2, 4]» nennt auch vorher gestoppte Teams | gering (nur Logtext); **behoben** (6b) | nur beim Herunterfahren tatsächlich gestoppte Teams ausgeben |
| B6 | Hilfetext `app.py --help`: «Dozenten-Anwendung – Mapping-Verwaltung» veraltet | gering; **behoben** (6b) | Text anpassen |

**Aufräumen:** Mosquitto beendet, Port 1883 frei, kein `hallenbad.py` und keine Dozenten-Anwendung mehr aktiv;
Mosquitto-Dienst unverändert «Stopped/Manual»; echtes `%LOCALAPPDATA%\Transferarbeit-GA` unverändert (nur
`bridge`). Die Fensteraufnahmen liegen ausserhalb des Repositorys (temporärer Abnahmeordner); eine Übernahme ins
Repository bräuchte einen freigegebenen Ablageort. *Nachtrag 06.12.2026:* Ablageort freigegeben; alle 14
Aufnahmen liegen unter [nachweise/AP5.2/](nachweise/AP5.2/) (Kapitel 6b).

**G8** wurde nach der Abnahme **nicht erneut manuell geprüft** (ausdrücklich nicht freigegeben). Der Nachweis
beruht weiterhin nur auf Prozessliste und Log (kein zweiter Prozess, kein zweiter Start); der Zustand des
Start-Knopfs wurde vom Bediener nicht ausdrücklich bestätigt.

## 6b. Freigegebene Nacharbeit nach der Abnahme (06.12.2026)

Umfang laut Auftrag «AP5.2 – freigegebene Nacharbeit umsetzen»: ausschliesslich B1, B2, B4, B5, B6 sowie die
Übernahme der Fensteraufnahmen. B3 bleibt offen. Unmittelbar nach der Nacharbeit waren B1 und B2 nur statisch
und automatisiert geprüft, nicht visuell; die visuelle Prüfung im echten Fenster folgte separat (Kapitel 6c).

| Befund | Änderung | Datei | Test |
|---|---|---|---|
| B1 | Aktionsknöpfe als 2×2-Raster statt einer Zeile (`display: grid`, zwei Spalten, kein `nowrap` für die Zelle); Spalte «Meldung» höchstens 18 rem (vorher 28 rem), Spalte «Verwendeter Broker» höchstens 13 rem mit Umbruch. Bei schmalem Fenster rollt die Tabelle weiterhin waagrecht | `src/web/style.css` | `test_b1_aktionen_kompakt` |
| B2 | Neues Feld `#sim-broker-fehler` (`role="alert"`) direkt unter dem Broker-Formular; Fehler beim Speichern erscheinen dort («Nicht gespeichert: …», bei mehreren Fehlern als Liste) statt unter der Tabelle; das Feld wird bei erfolgreichem Speichern geleert und von der Abfrage im Sekundentakt nicht überschrieben | `src/web/index.html`, `src/web/simulatoren.js`, `src/web/style.css` | `test_b2_broker_fehler_beim_formular` |
| B4 | Topic-Basis mit Leerraum (Leerzeichen, Tabulator, geschütztes Leerzeichen) auch im Inneren abgelehnt: «Die Topic-Basis darf keine Leerzeichen enthalten.» Keine weiteren Zeichenbeschränkungen. Gilt für die Topic-Basis der Dozenten-Anwendung (`common.broker`); die allgemeine Regel `topics.pruefe_basis` (auch Bridge) ist unverändert. Eine bereits gespeicherte Basis mit Leerzeichen gilt danach als ungültig: kein Simulatorstart, Meldung, bis sie neu gespeichert wird | `src/common/broker.py` | `test_basis_ohne_leerzeichen_im_inneren`, `TestBrokerUndTeams.test_ungueltiger_broker_wird_nicht_gespeichert` |
| B5 | `SimulatorVerwaltung.alle_stoppen()` (auch beim Herunterfahren) nennt in `gestoppt` und `erzwungen` nur Teams, deren Simulator beim Aufruf noch aktiv war; das Stoppen selbst ist unverändert | `src/dozent/prozesse.py` | `test_herunterfahren_nennt_nur_aktive_teams` |
| B6 | Hilfetext: «Dozenten-Anwendung – Mapping-Verwaltung, Teams, Broker und Simulatoren» | `src/dozent/app.py` | `test_b6_hilfetext` |

**Fensteraufnahmen:** 14 Dateien von 14 nach [nachweise/AP5.2/](nachweise/AP5.2/) kopiert, jede per SHA-256 mit
dem Original verglichen (identisch) und als PNG geprüft; erst danach wurden die Originale im temporären
Abnahmeordner entfernt. Inhalt: nur das Anwendungsfenster mit Testdaten (Teamnummern, «Abnahme 2»,
`127.0.0.1`), keine personenbezogenen Daten oder Pfade.

| Datei | Prüfung | SHA-256 (Anfang) |
|---|---|---|
| `AP5.2_G01_start_reiter_mappings.png` | G1 | `682b9d8599a16d23` |
| `AP5.2_G02_G03_reiter_simulatoren_ohne_broker.png` | G2, G3 | `f17e680df4ac56f7` |
| `AP5.2_G04_broker_ipv6_abgelehnt.png` | G4 | `cc4239b62d309189` |
| `AP5.2_G05_broker_gespeichert.png` | G5 | `4fcd9bf882227e7e` |
| `AP5.2_G06_team_umbenannt_und_inaktiv.png` | G6 | `4744f323e27f5355` |
| `AP5.2_G07_team1_startet.png` | G7 (erste Aufnahme für G9) | `ebe85fd1e3402e57` |
| `AP5.2_G09_sekundentakt_zweite_aufnahme.png` | G9 | `9e0bf3ae8610b621` |
| `AP5.2_G07_team1_laeuft.png` | G7 | `30d21ea2a83e1ad4` |
| `AP5.2_G10_hinweis_aeltere_konfiguration.png` | G10 | `11898b20b7da2baa` |
| `AP5.2_G11_neustart_neue_basis.png` | G11 | `2943a892ea28f60b` |
| `AP5.2_G12_team1_gestoppt.png` | G12 | `81626b86f48749e9` |
| `AP5.2_G13_drei_teams_laufen.png` | G13 | `c0f220090195763c` |
| `AP5.2_G13_alle_gestoppt.png` | G13 | `db3bbaa8c99dd610` |
| `AP5.2_Z2_vor_hartem_beenden.png` | Z2 | `14115f7a0e402a20` |

Die Aufnahmen zeigen den Stand **vor** der Nacharbeit (Spalte «Aktionen» abgeschnitten, Basis «Abnahme 2» mit
Leerzeichen).

**Regression nach der Nacharbeit (06.12.2026):** Grundlagen 284/284, Bridge 501/501, GUI 143/143, Dozent
221/221, Simulator (`test_[pst]*.py`) 36/36 – zusammen 1185/1185 OK, keine übersprungenen Tests. K-S3 im selben
Lauf: harter Abbruch höchstens 0,0081 s (K-S3-2), 0,0053 s (K-S3-3), 0,0060 s (K-S3-4).

## 6c. Visuelle Abnahme B1 und B2 im echten Fenster (06.12.2026)

Umfang laut Auftrag «AP5.2 – Visuelle Abnahme B1 und B2»: ausschliesslich B1 und B2 nach der Nacharbeit (6b).
Keine Codeänderungen während der Prüfung; die Befunde unten sind festgehalten, nicht behoben.

**Testumgebung:** echte Dozenten-Anwendung im pywebview-Fenster (WebView2), `LOCALAPPDATA` in einen temporären
Abnahmeordner umgeleitet; lokaler Mosquitto 2.1.4 nur auf `127.0.0.1:1883` mit temporärer Konfiguration. Keine
externen Broker- oder KNX-Verbindungen. Die Fenstergrösse wurde per Skript eingestellt (keine Bedienung der
Anwendung); Fensteraufnahmen nur vom Anwendungsfenster. Testdaten (Broker «Abnahme 2» → «Abnahme» → «Abnahme3»)
entstanden ausschliesslich in der Datenbank des temporären Abnahmeordners.

### B2 – Fehlermeldung beim Broker-Formular: **bestanden**

| Schritt | Ergebnis |
|---|---|
| Fenster | 1723 × 1035 px, Reiter «Simulatoren» |
| Ungültige Eingabe `::1` / `abc` / `A B`, Speichern | direkt unter dem Broker-Formular fett und rot «Nicht gespeichert: 3 Fehler gefunden.», darunter die drei Fehler als Liste (IPv6 nicht unterstützt; Port 1–65535; Topic-Basis ohne Leerzeichen) |
| Abfrage im Sekundentakt | Fehleranzeige nach 4 s (rund vier Abfragezyklen) unverändert vorhanden |
| Datenbank bei ungültiger Eingabe | unverändert (Broker-Zeile vorher und nachher gleich, nur lesend geprüft) |
| Gültig speichern `127.0.0.1` / `1883` / `Abnahme` | gespeichert (Datenbank lesend geprüft); Fehlerfeld geleert und ausgeblendet; grüner Status «Gespeichert: 127.0.0.1:1883, Topic-Basis «Abnahme».»; Start-Knöpfe aktiv |

**Nicht behobene Auffälligkeiten** (Korrektur nur nach separater Freigabe):

1. Solange der gespeicherte Broker ungültig ist (hier die Basis «Abnahme 2» nach B4), steht unter dem neuen
   Fehlerfeld zusätzlich der rote Status-Hinweis zum gespeicherten Broker. Das ist inhaltlich richtig, wirkt aber
   leicht doppelt.
2. Nach erfolgreichem Speichern zeigt die Fusszeile «Daten geladen.» statt «Broker gespeichert. Die Änderung gilt
   beim nächsten Start eines Simulators.»; vermutlich überschreibt das anschliessende Neuladen die Meldung. Die
   Bestätigung beim Formular ist eindeutig.

### B1 – Spalte «Aktionen» und Spaltenbreiten: **teilweise bestanden**

Für sichtbaren Inhalt in «Verwendeter Broker» und «Meldung» lief genau ein Simulator (Team 1); danach wurde die
Topic-Basis auf «Abnahme3» geändert, damit der lange Hinweis «Läuft noch mit älterer Konfiguration …» erscheint.

| Prüfpunkt | 1723 × 1035 px | 1024 × 768 px (kleinste mögliche Breite) |
|---|---|---|
| Aktionen als 2×2-Raster | vollständig sichtbar und lesbar; Zustände richtig (Team 1: Stopp/Neu starten aktiv; inaktives Team 3: nur Bearbeiten) | vollständig sichtbar und lesbar |
| Spalte «Meldung» (höchstens 18 rem) | langer Hinweis auf 2 Zeilen, gut lesbar | 4 Zeilen, lesbar |
| Spalte «Verwendeter Broker» (höchstens 13 rem) | eine Zeile | sinnvoll auf 2 Zeilen umbrochen |
| Bedienelemente inkl. «Alle stoppen» | alle erreichbar | alle erreichbar |
| Waagrechtes Scrollen | nicht nötig | **nicht auslösbar** |

Die Anwendung erlaubt keine Fensterbreite unter 1024 px (`min_size (1024, 700)`), und bei dieser Breite passt die
Tabelle noch vollständig hinein. Das waagrechte Scrollen bei zu schmalem Fenster ist deshalb **nicht visuell
nachgewiesen**. Die Scroll-Hülle (`.tabelle-huelle { overflow-x: auto; }` um `#sim-tabelle`) ist im Code
vorhanden; das ist ein statischer Befund, kein visueller Nachweis. B1 gilt daher nur als teilweise bestanden.

**G8** war nicht Teil dieser Prüfung und wurde **nicht erneut geprüft**; Status unverändert (Kapitel 6a).

**Fensteraufnahmen:** fünf Aufnahmen (`B1_1_normale_breite_aktionsraster.png`,
`B1_2_schmale_breite_scrollbar.png` – zeigt die kleinste Breite ohne Bildlaufleiste –,
`B2_1_fehlerliste_beim_formular.png`, `B2_2_fehlerliste_nach_4s_polling.png`,
`B2_3_gespeichert_fehlerfeld_leer.png`). Sie liegen ausserhalb des Repositorys im temporären Abnahmeordner und
sind nicht übernommen (keine Freigabe). Die 14 bisherigen Aufnahmen unter [nachweise/AP5.2/](nachweise/AP5.2/)
blieben unverändert.

**Aufräumen:** Team 1 gestoppt (Exit-Code 0), Anwendung beendet (Exit-Code 0); kein `hallenbad.py` und keine
Dozenten-Anwendung mehr aktiv. Mosquitto beendet, Dienst unverändert «Stopped/Manual»; auf Port 1883 nur noch ein
lokaler Eintrag im Zustand TimeWait. Echtes `%LOCALAPPDATA%\Transferarbeit-GA` unverändert (nur `bridge`).

**Tests:** Für diese Prüfung wurden keine automatisierten Tests neu ausgeführt; massgebend bleibt die Regression
nach der Nacharbeit (6b, 1185/1185).

## 7. Abweichungen zwischen Plan und Umsetzung

| Plan | Umsetzung |
|---|---|
| Kopierbarer Hinweistext für die Teams (Broker, Topic-Präfix) | nicht umgesetzt (nicht im Umfang AP5.2); `TeamVerwaltung.team_topics()` liefert die Werte für eine spätere Anzeige |
| AP5: `SimulatorKonfig` mit Standard-Broker | Broker jetzt Pflicht; AP5-Tests entsprechend angepasst (`broker.test`, nie kontaktiert) |
| AP5 D1 «kein Job Object», D5 «keine Log-Datei» | durch S3 und S6 revidiert; Hinweis im AP5-Protokoll ergänzt |
| Erwartung zwei Prozesse je Simulator im Job | drei (conhost, Kapitel 5) |
| `maxlength` im Broker-Formular | entfernt: der bestehende Test zu O-5b-6 lässt in `index.html` kein `maxlength` zu; Längen prüft Python |
| Entscheidungsprotokoll | Festlegungen als eigener Abschnitt ohne neue E-Nummern festgehalten; Nummerierung offen |

## 8. Offene Aufgaben

| Nr. | Aufgabe | Stand |
|---|---|---|
| OA-1 | **S2-E – Einzelinstanz der Team-Bridge:** bereits freigegeben, aber **nicht eingebunden**. Das Modul `common/einzelinstanz.py` ist vorbereitet; Einbindung in `src/bridge` (CLI und GUI), Sperrdatei je Bridge-Datenordner, Tests und Dokumentation fehlen | **erledigt** durch AP7.7 (Nachtrag 06.12.2026): Sperre `<Teamordner>/bridge.lock` in CLI und GUI; offline 9 Tests (`tests/bridge/test_ap7_7_einzelinstanz.py`, auch mit echten Prozessen); real T6 bestanden (zweiter Start → Exit 2 nach 1,33 s, erste Instanz unbeeinflusst); Protokoll [AP7_7_mehrteambetrieb.md](AP7_7_mehrteambetrieb.md), S2; Commit `e8f95fe` |
| OA-2 | Manuelle Abnahme der Dozenten-Oberfläche im echten pywebview-Fenster | **durchgeführt** (Kapitel 6a): 16/16 bestanden; B1, B2, B4, B5, B6 behoben (6b) |
| OA-3 | B3: «startet» bis 20 s trotz bestehender Verbindung | **offen**, nicht freigegeben; Lösung mit dem MQTT-Monitor (AP5.3). **Nachtrag 29.12.2026:** Entscheid 09.12.2026 (E-R-8): bekanntes Verhalten, nicht ändern, nur dokumentieren (`dozent.md` 5.3, `einschraenkungen.md` 4) |
| OA-4 | Visuelle Kontrolle von B1 und B2 im echten Fenster nach der Nacharbeit; G8 (Knopfzustand) | **teilweise erledigt** (Kapitel 6c): B2 visuell abgeschlossen; B1 visuell teilweise geprüft, waagrechtes Scrollen **offen**; G8 nicht erneut geprüft, **offen**. Prüfanleitung: Kapitel 8a (Nachtrag 06.12.2026); offen bis zur Bestätigung durch den Auftraggeber. **Nachtrag 29.12.2026: erledigt** (Kapitel 8b) |

### 8a. Prüfanleitung OA-4 (Nachtrag 06.12.2026)

Beide Punkte prüft der Auftraggeber selbst; sie bleiben bis zu seiner Bestätigung **offen**. Testumgebung wie
Kapitel 6c: Dozenten-Anwendung mit einer Test-Datenbank in einem temporären Ordner
(`python -B src/dozent/app.py --db <Temp-Ordner>\oa4.db`), lokaler Mosquitto nur auf `127.0.0.1:1883`. Vorher die
eigene Dozenten-Anwendung schliessen (Einzelinstanz).

**G8 – Knopfzustand beim Doppelstart**

| Schritt | Erwartet |
|---|---|
| 1. Reiter «Simulatoren», Broker `127.0.0.1` / `1883` / Basis ohne Leerzeichen speichern | «Start» bei aktiven Teams aktiv |
| 2. Bei Team 1 «Start» anklicken | Zustand «startet»; **«Start» sofort und durchgehend deaktiviert**, «Stopp» aktiv |
| 3. Während «startet» und danach bei «läuft» erneut auf «Start» klicken | keine Wirkung; kein zweiter Simulator (Spalte PID bzw. Task-Manager: ein `hallenbad.py` für Team 1) |
| 4. «Stopp» | «gestoppt», «Start» wieder aktiv |

**B1 – waagrechtes Scrollen der Simulatortabelle**

Bei der kleinsten Fensterbreite (1024 px) passt die Tabelle bei 100 % Skalierung vollständig; das Scrollen lässt
sich so nicht auslösen (Kapitel 6c). Es wird deshalb über die Windows-Anzeigeskalierung ausgelöst:

| Schritt | Erwartet |
|---|---|
| 1. Windows-Einstellungen → System → Anzeige → Skalierung auf **150 %** (oder höher) | – |
| 2. Anwendung starten, Fenster wiederherstellen und auf die kleinste Breite ziehen; Reiter «Simulatoren» | die Tabelle ist breiter als der sichtbare Bereich |
| 3. Unter der Tabelle die waagrechte Bildlaufleiste verwenden | Bildlaufleiste vorhanden; Spalte «Aktionen» erreichbar und alle Knöpfe bedienbar; Seitenkopf und Broker-Formular bleiben unverändert |
| 4. Skalierung zurück auf den ursprünglichen Wert | – |

Ergebnis pro Punkt «bestanden» oder «nicht bestanden» mit kurzer Beobachtung an den Projektverantwortlichen bzw.
Claude Code zurückmelden; danach wird OA-4 hier nachgeführt. Die Prüfung bei geänderter Skalierung berührt auch S4
(OP-1); sie ersetzt die S4-Prüfung nicht.

### 8b. Ergebnis OA-4 (Nachtrag 29.12.2026)

Geprüft am 28.12.2026 durch den Auftraggeber im Prüftermin S4/OA-4 (nach der berichtigten Prüfanleitung der
[S4-Prüfliste](nachweise/S4/pruefliste.md); siehe AP11-Protokoll Ü-5). Belege:
[Rückmeldung](nachweise/S4/rueckmeldung.md) und [Arbeitsprotokoll](nachweise/S4/pruefprotokoll_20261228.md)
(Commit `4b1ff61`).

| Punkt | Ergebnis | Beleg |
|---|---|---|
| G8 | **bestanden:** «Start» anklickbar; nach dem Klick «startet …», «Start» sofort grau, «Stopp» anklickbar; weitere Klicks ohne Wirkung; im Prüfzeitraum genau eine Verbindung des Team-1-Simulators am Broker; nach «Stopp» «Start» wieder anklickbar | Arbeitsprotokoll G8-1 bis G8-6, Broker-Protokoll |
| B1 | **nicht auslösbar:** bei Mindestgrösse und 150 % keine waagrechte Bildlaufleiste; alle Spalten bis «Aktionen» sichtbar, alle Knöpfe bedienbar. Entscheid Auftraggeber: **B1 erledigt**. Das waagrechte Scrollen selbst bleibt damit visuell nicht nachgewiesen | Arbeitsprotokoll B1-1, B1-2 |

Die Aufnahmen zu OA-4 sind nicht abgelegt (fremdes Fenster im Bild); G8 ist durch das Broker- und das
Arbeitsprotokoll, B1 durch das Arbeitsprotokoll belegt (Entscheid 28.12.2026, keine Wiederholung).

## 9. Integrität

SHA-256 der Originaldateien vor und nach AP5.2 unverändert:

| Datei | SHA-256 |
|---|---|
| `original/Python_und_MQTT.py` | `18bb2bd950ad770a91fbc0ea5d5258340ab11abdd0cf03ea99c1d99275fe04c6` |
| `original/hallenbad_mit_filterfehler_Teams.py` | `3f322dd900a45cddb65c7187f594899e2529334cf2aefeb98df010905caa2d51` |
| `original/knx_mqtt_bridge_etsprojekt_licht_dimmer_jalousie_rollladen.py` | `18c6ce740e8bf240e0bf7a9ca43543b1676146b530f4e9c816058d7bbc944801` |
| `original/sabotage_lernplattform_automatisiert_True_statt_true.py` | `902dbf52181dbc2f08114d5d5af010306d566b05ccae8d6bb70b3ab90c1c968a` |
| `config/test/KNX Virtual Schalter.knxproj` | `f24b546c909027acc7635f65664ad669591d2ca2b562be7e075c159930c1b4b2` |

Unter dem echten `%LOCALAPPDATA%\Transferarbeit-GA` wurde nichts angelegt (weiterhin nur `bridge`).

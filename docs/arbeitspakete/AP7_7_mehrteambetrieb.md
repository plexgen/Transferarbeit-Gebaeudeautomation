# AP7.7 – Mehrteambetrieb, Einrichtung (S1) und Einzelinstanz (S2): Protokoll

| | |
|---|---|
| **Arbeitspaket** | AP7 KNX-MQTT-Bridge, Schritt 7.7 (Mehrteambetrieb; Soll-Ziele S1 und S2) |
| **Status** | **ABGESCHLOSSEN MIT DOKUMENTIERTER EINSCHRÄNKUNG** (06.12.2026): AP7.7 abgeschlossen mit dokumentierter Einschränkung (G1: kein zuverlässiger gleichzeitiger Mehrtunnelbetrieb auf einem gemeinsamen KNX Virtual). Formaler Dokumentationsabschluss vom Benutzer ausdrücklich freigegeben. Real bestanden: S1, S2, T1 und T3 (je im sequenziellen Betrieb mit einem Tunnel), T2, T4 (MQTT-seitig, ohne KNX), T5 (alle vier Teilschritte des KNX-Unterbruchs), T6, G9. **G1 nicht bestanden**; sequenzieller Ersatzweg (Plan B P-B1) real bestanden. Übersicht Kapitel 4.1, Abschluss Kapitel 10, Verlauf der Läufe 1–8 Kapitel 6.5–6.8, Rohdaten [nachweise/AP7.7/](nachweise/AP7.7/). Versioniert mit Commit `e8f95fe`; nach `origin/main` gepusht (laut Reflog von `origin/main` am 06.12.2026, 12:09) (Kapitel 9) |
| **Datum** | 06.12.2026 (Umsetzung, reale Tests, Abschluss) |
| **Ausgangsstand** | `main` mit Commit `b9cbce4` (AP5.2), ein Commit vor `origin/main` |
| **Grundlage** | Entscheidungsrunde AP7.7-0 (05.12.2026); Auftrag «AP7.7 – Umsetzung starten» mit Nachtrag «Realtests flexibel vorziehen»; [Entscheidungsprotokoll](../architektur/entscheidungsprotokoll.md), «Festlegungen zu AP7.7», E1, E12, E36; [Bedienungsanleitung Bridge](../bedienung/bridge.md) |

Keine Zugangsdaten, keine persönlichen Pfade und keine privaten Netzwerkangaben in diesem Dokument.

**Kennzeichnung der Nachweise:** **[Code]** durch Dateien im Arbeitsbaum belegt; **[Offline]** automatisierter
Test ohne MQTT- oder KNX-Verbindung; **[Real]** realer Test vom 06.12.2026 mit KNX Virtual bzw. lokalem
Mosquitto (Kapitel 6.5 bis 6.8); **[Hypothese]** Erklärung, nicht belegt.

## 1. Ziel und Abgrenzung

- **F1 Mehrteambetrieb:** Zwei Bridges (Team 1, Team 2) arbeiten getrennt; Nachweis mit Mapping V3, DPT 1.001.
- **S1 Einrichtung:** `bridge.json` per Kommandozeile erzeugen (Variante B).
- **S2 Einzelinstanz:** höchstens eine Bridge je Teamordner (Variante A, `msvcrt.locking`).

**Nicht Teil von AP7.7:** F2 (DPT 3.007 `STOP`), F3 (DPT 1.007), D5 (`bewertung/` in `.gitignore`) – im Auftrag
nicht bestätigt, nicht umgesetzt; Raspberry Pi 5; ETS-Änderungen; Änderungen an AP5.2; externe Broker; reale
Tests ohne Freigabe; dasselbe Team auf zwei PCs (S2 deckt nur denselben Teamordner auf demselben PC ab).

## 2. Umsetzung

### 2.1 S1 – `python -m bridge --einrichten` [Code]

```
python -m bridge --einrichten --team N --broker ADRESSE[:PORT] --knx ADRESSE[:PORT] [--konfig ORDNER] [--ersetzen]
```

| Anforderung | Umsetzung |
|---|---|
| Pflichtangaben `--team`, `--broker`, `--knx` | fehlen oder ungültig → Exit 2, alle Fehler in einer Meldung, «Keine Datei geschrieben.» |
| Adressprüfung | IPv4 oder DNS-Name mit `common.broker.host_fehler` (ohne Namensauflösung, IPv6 und `mqtt://` abgelehnt, E36); Port 1–65535, Standard 1883 bzw. 3671 |
| Dateiinhalt | `team`, `broker`, `port`, `knx_host`, `knx_port`, `basis` (Standardbasis), `startabfrage: false`; vor dem Schreiben mit `pruefe_bridge_konfiguration`, nach dem Schreiben mit `lade_einstellungen` geprüft |
| atomar | `speichere_json_atomar(..., ueberschreiben=False)`: temporäre Datei, `fsync`, dann `os.rename` (unter Windows schlägt es fehl, wenn das Ziel besteht – kein Zeitfenster zwischen Prüfen und Schreiben) |
| kein Überschreiben ohne `--ersetzen` | `DateiBestehtBereits` → Exit 2, Datei unverändert |
| Ablageort | wie beim Start (`%LOCALAPPDATA%\…\team<N>` oder `--konfig`), Ordner wird angelegt; OneDrive und Netzwerkfreigaben → Exit 2 |
| laufende Bridge | Einrichtung im selben Teamordner wird abgewiesen (Sperre S2), `bridge.json` unverändert |
| Abgrenzung | `--broker`, `--knx`, `--ersetzen` nur mit `--einrichten` (sonst Exit 2); die Oberfläche kennt `--einrichten` nicht |

Geänderte Dateien: `src/bridge/__main__.py`, `src/common/konfiguration.py` (neue Ausnahme `DateiBestehtBereits`,
Parameter `ueberschreiben` mit Standard `True`; bestehendes Verhalten unverändert).

### 2.2 S2 – Einzelinstanz je Teamordner [Code]

- Nach dem erfolgreichen Laden von `bridge.json` sperrt der Einstieg `<Teamordner>/bridge.lock` mit
  `common.einzelinstanz.Einzelinstanz` (AP5.2, unverändert wiederverwendet; `msvcrt.locking`, nicht blockierend).
- Zweiter Start (Konsole oder Oberfläche) → Exit 2 mit «Die Bridge für Team N läuft bereits (Teamordner
  «teamN»); ein zweiter Start ist nicht möglich.» **bevor** die Bridge erzeugt wird, also vor jeder MQTT- oder
  KNX-Verbindung. Die Oberfläche zeigt den Dialog «Bridge läuft bereits» ohne Hauptfenster.
- Die Sperre wird in `finally` freigegeben; nach einem harten Prozessende gibt Windows sie frei.
- Andere Teamordner (anderes Team oder anderes `--konfig`) laufen parallel.
- Fehlt `bridge.json`, entsteht weder Sperrdatei noch Ordner.
- Geänderte Dateien: `src/bridge/__main__.py` (`instanz_sperren`, `_ausfuehren` → `_betreiben`),
  `src/bridge/gui/__main__.py`. Bestehende Schnittstellen (`main`, Argumente, Exit-Codes) bleiben erhalten.

### 2.3 F1 – Testmaterial V3 [Code]

`config/test/mehrteam_v3_team1.json` und `…_team2.json` (Testmaterial, Format 1). Tabelle und Bus-Grenze:
[config/test/LIESMICH.md](../../config/test/LIESMICH.md), Abschnitt «Mehrteamtest V3». Für F1 war keine
Codeänderung nötig: Die Teamtrennung ergibt sich aus Topic-Präfix, Client-ID und Last Will je Team (bestehend).

## 3. Offline-Tests [Offline]

| Datei | Tests | Inhalt |
|---|---:|---|
| `tests/grundlagen/test_ap7_7_konfiguration.py` | 5 | Anlegen ohne Überschreiben; bestehende Datei unverändert; Standard überschreibt weiterhin; zwei gleichzeitige Schreiber: genau einer gewinnt; Schreibfehler ohne Reste |
| `tests/bridge/test_ap7_7_einrichten.py` | 18 | Standardports, eigene Ports, DNS-Namen, alle Teams, Standardordner; erzeugte Datei startet die echte Bridge (KNX/Paho nachgebildet); fehlende/ungültige Angaben (u. a. `mqtt://`, IPv6, Leerzeichen, Port 0/65536); Argumente ohne `--einrichten`; OneDrive, Netzwerkfreigabe; bestehende Datei mit/ohne `--ersetzen`; Schreibfehler atomar; laufende Bridge blockiert; GUI weist `--einrichten` ab |
| `tests/bridge/test_ap7_7_einzelinstanz.py` | 9 | im Prozess: zweiter Start vor der Bridge abgewiesen, Sperre während des Laufs gehalten und danach frei, frei nach Fehlern, ohne `bridge.json` kein Ordner, parallele Teamordner, Sperrdatei nicht nutzbar; mit **echten Prozessen**: echter Zweitstart `python -m bridge` → Exit 2, harter Abbruch (`TerminateProcess`) gibt die Sperre frei, verschiedene Teamordner parallel |
| `tests/bridge/test_ap7_7_mehrteam.py` | 11 | zwei echte Bridges mit V3, gemeinsamer nachgebildeter KNX-Bus, nachgebildeter Broker: V3-Definition; T1 (Büro je Team genau ein Telegramm, Flur nur Team 2, Fremdtelegramme ohne Befehl); T2 (Abos nur unter eigenem Präfix, fremde Präfixe und `/status` ohne Wirkung, keine Veröffentlichung unter fremdem Präfix); T3 (gemeinsame GA bei beiden Teams, Flur nur Team 2); T4 (fast gleichzeitig, je genau ein Telegramm); T5 (Client-IDs, Last Will je Team); P-B1 (Bridge 2 ohne KNX lehnt mit `abgelehnt_getrennt` ab, Bridge 1 ungestört) |
| `tests/gui/test_ap7_7_sperre.py` | 3 | Oberfläche: belegte Sperre → Exit 2 ohne Fenster; Konsolenstart während der Oberfläche → Exit 2; anderer Teamordner parallel |

Die AP7.7-Tests der Bridge liefen zusätzlich zehnmal hintereinander stabil (nach der Korrektur, Kapitel 5).

### 3.1 Vollständige Offline-Regression (06.12.2026)

Befehle nach `tests/LIESMICH.md`, Abschnitt 3.1 (`-B -W error::DeprecationWarning`, Simulator nur `test_[pst]*.py`):

| Bereich | Tests | Ergebnis | Dauer |
|---|---:|---|---:|
| `tests/grundlagen` | 289 | OK | 8 s |
| `tests/bridge` | 539 (501 bisher + 38 AP7.7) | OK | 55 s |
| `tests/gui` | 146 (143 bisher + 3 AP7.7) | OK | 9 s |
| `tests/dozent` | 221 | OK | 103 s |
| `tests/simulator` | 36 | OK | 17 s |
| **Summe** | **1231** | **OK, 0 Fehler, 0 übersprungen** | |

Nicht ausgeführt (nicht Teil der Offline-Regression): `tests/simulator/test_mqtt_echt.py`,
`tests/integration_mqtt/*`, Machbarkeitsskripte.

## 4. Abnahmekriterien

| Kriterium (AP7.7-0) | Stand | Nachweis |
|---|---|---|
| S1: erzeugte Datei startet ohne Nacharbeit | erfüllt | [Offline] Start der echten Bridge mit der erzeugten Datei |
| S1: ungültiger Broker oder ungültiges Team → Exit 2, keine Datei | erfüllt | [Offline] |
| S1: bestehende Datei ohne `--ersetzen` unverändert | erfüllt | [Offline], auch bei gleichzeitigen Schreibern |
| S1: Pfad in OneDrive abgelehnt | erfüllt | [Offline] |
| S1/S2: Offline-Tests grün | erfüllt | Kapitel 3 |
| S2: zweiter Start abgewiesen, vor jeder Verbindung | erfüllt | [Offline] im Prozess und mit echtem Prozess |
| S2: erste Instanz läuft unbeeinflusst weiter | erfüllt | [Offline]; [Real] T6 (Bridge ohne KNX, mit MQTT) |
| S2: nach hartem Abbruch Neustart ohne Handarbeit | erfüllt | [Offline] echter Prozess, `TerminateProcess` |
| S2: andere Ordner parallel; GUI mit derselben Sperre | erfüllt | [Offline] |
| F1: je Befehl genau ein Telegramm; anderes Team «eingegangen» = 0 | offline erfüllt; real **erfüllt im P-B1-Umfang** (je ein Tunnel, nacheinander; Kapitel 6.7). Lauf 2 mit zwei Tunneln nicht erfüllt (Kapitel 6.5) | [Offline] T1, T4; [Real] Lauf 7: 6 Befehle → 6 Telegramme |
| F1: kein Publish unter fremdem Präfix | erfüllt | [Offline] T2; [Real] Broker-Logs Lauf 2, 5, 7 und 8 |
| F1: zwei verschiedene Client-IDs im Broker-Log | erfüllt | [Offline] T5; [Real] Broker-Logs Lauf 2, 5 und 7 |
| F1: gemeinsame GA als Bus-Grenze protokolliert, Flur-Status nur Team 2 | offline erfüllt; real **teilweise**: Büro-Rückmeldung je Team korrekt, Flur-Rückmeldung nur bei Team 2 veröffentlicht; gleichzeitige Rückmeldung an beide Teams real nicht prüfbar (nie zwei Tunnel) | [Offline] T3; [Real] Kapitel 6.7 |
| G1: zweiter Tunnel bzw. Plan B P-B1 | G1 **nicht bestanden** (Kapitel 6.5); Plan B P-B1 **bestanden** (Kapitel 6.7); F1 damit nach Plan B «teilweise erfüllt» mit dokumentierter Einschränkung | [Real] Kapitel 6.5, 6.7 |

Die Abnahmekriterien aus AP7.7-0 sind unverändert. Für F1 gilt nach Plan B (Kapitel 6.3) das Ergebnis «teilweise
erfüllt» mit der dokumentierten Einschränkung «KNX Virtual: kein zweiter Tunnel».

### 4.1 Ergebnisübersicht aller Tests

| Test | Inhalt | Ergebnis | Nachweis |
|---|---|---|---|
| S1 | Einrichtung mit `python -m bridge --einrichten` | **bestanden** | [Offline] Kapitel 3; [Real] Lauf 2, 7 und 8: Exit 0, Bridges starteten mit der erzeugten Datei ohne Nacharbeit |
| S2 | Einzelinstanz je Teamordner | **bestanden** | [Offline] Kapitel 3; [Real] T6 (Lauf 5) |
| T1 | Teamtrennung und KNX-Befehlsausführung | **bestanden im sequenziellen Betrieb** mit je einem Tunnel für Team 1 und Team 2 | [Real] Lauf 7 (Kapitel 6.7): 6 Befehle → genau 6 Telegramme auf der richtigen GA, anderes Team «eingegangen» +0. Lauf 2 mit zwei gleichzeitigen Tunneln nicht bestanden (Kapitel 6.5) |
| T2 | MQTT-Präfix- und Topic-Trennung | **bestanden** | [Real] Lauf 5 (Kapitel 6.5); Abos nur unter dem eigenen Präfix auch in Lauf 2, 7 und 8 |
| T3 | Rückmeldungen | **bestanden im sequenziellen Umfang** | [Real] Lauf 7: Büro-Rückmeldung je Team genau einmal und nur unter dem eigenen Präfix, Flur nur Team 2. Gleichzeitige Verteilung an beide Teams nicht real nachgewiesen |
| T4 | fast gleichzeitige Befehle | **bestanden MQTT-seitig** (Bridge 2 ohne KNX) | [Real] Lauf 7: nur der eigene Befehl erreichte Bridge 2, abgewiesen mit `abgelehnt_getrennt`, kein Telegramm. T4 mit zwei KNX-Tunneln nur [Offline] |
| T5 | MQTT- und KNX-Unterbruch | **bestanden** | [Real] MQTT-Teil Lauf 5 (Kapitel 6.5); KNX-Unterbruch Lauf 8 (Kapitel 6.8), alle vier Teilschritte: Ausfall erkannt nach 77,75 s; Befehl während des Ausfalls abgelehnt, 0 KNX-Sendeversuche; Wiederverbindung ohne Bridge-Neustart nach 2,77 s; kein Nachsenden während 60 s Beobachtung. Einschränkungen Kapitel 6.8 |
| T6 | echter Zweitstart | **bestanden** | [Real] Lauf 5: Exit 2 nach 1,33 s, erste Instanz unbeeinflusst |
| G1 | zwei gleichzeitige KNX-Tunnel auf einem gemeinsamen KNX Virtual | **nicht bestanden** | [Real] Lauf 2–4 (Kapitel 6.5): Tunnelfehler beim ersten Telegramm, danach nahm KNX Virtual bis zum Neustart keinen Tunnel mehr an. Sequenzieller Ersatzweg P-B1 in Lauf 7 bestanden |
| G9 | Bereinigung und Integrität | **bestanden** | [Real] nach jedem der Läufe 1–8: Bridges beendet, retained Topics geleert und nachgeprüft, Mosquitto beendet, Port 1883 frei, keine Restprozesse, Prüfsummen unverändert. Nach Lauf 2–4 blieb KNX Virtual blockiert; behoben durch den Neustart des Benutzers vor Lauf 6 (Kapitel 6.5, 6.6) |

**Gesamtbewertung:** S1 und S2 sind erfüllt (offline vollständig, real mit `--einrichten` und T6 bestätigt). Die
MQTT-seitige Teamtrennung ist real belegt. KNX-seitig ist real belegt, dass jede Bridge mit einem Tunnel genau die
Telegramme ihrer eigenen Befehle sendet und Rückmeldungen nur unter dem eigenen Präfix veröffentlicht (sequenziell,
Kapitel 6.7), und dass sie einen KNX-Unterbruch erkennt, Befehle während des Ausfalls ablehnt, sich ohne Neustart
wieder verbindet und nichts nachsendet (Kapitel 6.8). Nicht bestanden ist G1: zwei gleichzeitige Tunnel auf einem
gemeinsamen KNX Virtual. AP7.7 ist **abgeschlossen mit dokumentierter Einschränkung** (Kapitel 10).

## 5. Fehler und Korrekturen während der Umsetzung

| Befund | Korrektur |
|---|---|
| `mqtt://127.0.0.1` wurde am Doppelpunkt als Port zerlegt (irreführende Portmeldung) | kein Zerlegen bei `://`; Meldung aus `host_fehler` |
| Die Oberfläche hätte `aktive_konfig.ohne_pfad` importiert (verboten durch `tests/gui/test_statisch.py`) | Pfadbereinigung in `instanz_sperren` verlegt |
| Test harter Abbruch: `kill()` traf nur den Starter der virtuellen Umgebung; der eigentliche Interpreter hielt die Sperre | Testprozess meldet seine eigene PID; diese wird beendet; Warten, bis sie verschwunden ist |

## 6. Realer Mehrteamtest

Vorbereitung in 6.1–6.4, Durchführung in 6.5–6.8 (Läufe 1–8 vom 06.12.2026). Die Einzelergebnisse in
6.5–6.8 gelten je für die dort genannten Läufe und geben den jeweiligen Zwischenstand wieder; massgebend für den
Abschluss sind die Übersicht in Kapitel 4.1 und Kapitel 10.

**Rohdaten:** Rohdaten und Werkzeuge der Läufe 1–8 sind dauerhaft archiviert unter
[nachweise/AP7.7/](nachweise/AP7.7/) (Übersicht in [LIESMICH.md](nachweise/AP7.7/LIESMICH.md), Prüfsummen in
`SHA256SUMS.txt`). Die Angaben «Arbeitsordner `scratchpad/a77/laufN/`» bzw. «flüchtiger Arbeitsordner» in 6.5–6.8
entsprechen dort `laufN/`; das Werkzeug liegt unter `werkzeuge/`. In 19 Archivdateien sind lokale Pfadanfänge durch
Platzhalter ersetzt (LIESMICH, Abschnitt «Platzhalter»).

### 6.1 Testaufbau

Ein PC; **ein gemeinsamer KNX Virtual** auf `127.0.0.1:3671` (vorübergehender Testbehelf, Zielarchitektur E1);
eigener Mosquitto nur auf `127.0.0.1:1883` (Testbroker A, `allow_anonymous`, ohne Persistenz, Protokoll mit
Verbindungsmeldungen); Team 1 und Team 2 mit V3; `bridge.json` mit dem echten `--einrichten` in einem
Arbeitsordner (nicht `%LOCALAPPDATA%`, nicht OneDrive, nicht versioniert).

### 6.2 Werkzeug

Mess- und Steuerwerkzeug nach dem Muster AP7.6 im flüchtigen Arbeitsordner (nicht versioniert):

- Sendewächter auf jedem KNX-Sendeversuch beider Bridges: nur die Telegramme des gerade ausgeführten Schritts
  (Team, GA, Rohwert, Anzahl) sind erlaubt; jeder andere Versuch wird verweigert und beendet den Lauf.
- Schritte nur aus einer Positivliste (T1 je Team und Richtung, T2 fremde Topics, T4 gleichzeitig), jeder
  höchstens einmal; Steuerbefehle für Broker-Stopp/-Start, Bridge-Stopp/-Start (auch ohne KNX für P-B1) und
  den echten Zweitstart (T6).
- G1 als prüfbare Funktion (60 s, ein weiterer Versuch nach 30 s, sonst P-B1).
- Bereinigung: Bridges beenden, eigene retained Topics leeren und nachprüfen, Mosquitto beenden, Port 1883 frei,
  Prüfsummen ETS und Originale.
- Offline-Selbsttest bestanden (Befehle, Positivliste gegen V3, Sendewächter, G1-Bewertung,
  Schrittbewertung inkl. P-B1, Prüfsummen). Der Lauf-Teil selbst ist nur statisch gegen die Schnittstellen
  geprüft; er wird erst im realen Lauf ausgeführt.

### 6.3 Ablauf und Abbruchpunkt

| Schritt | Inhalt | Kriterium |
|---|---|---|
| G0 | Prüfsummen, Port 1883 frei, KNX Virtual gestartet und Ausgangszustand bestätigt (Benutzer) | Vorprüfung des Werkzeugs |
| E | `--einrichten` für Team 1 und 2, V3 übernehmen | Exit 0, Übernahme ok |
| G1 | Bridge 1 verbinden, dann Bridge 2 | **Abbruch**, wenn Bridge 2 nicht innert 60 s verbunden ist oder Bridge 1 ihre Verbindung verliert: Bridge 2 stoppen, Diagnose sichern, ein weiterer Versuch nach 30 s, danach P-B1 |
| T1 | Büro Team 1 EIN/AUS, Büro Team 2 EIN/AUS, Flur Team 2 EIN/AUS | je genau ein Telegramm, anderes Team «eingegangen» +0 |
| T2 | fremde Präfixe und `/status` publizieren | kein Telegramm, keine Zähleränderung |
| T3 | Rückmeldungen beobachten | Büro bei beiden Teams (Bus-Grenze), Flur nur Team 2 |
| T4 | beide Teams fast gleichzeitig | je genau ein Telegramm |
| T5 | Broker beenden und neu starten; KNX-Unterbruch durch den Benutzer | Last Will je Team, beide wieder online; beide erkennen den KNX-Unterbruch |
| T6 | echter Zweitstart im Teamordner von Team 1 | Exit 2, Bridge 1 unbeeinflusst |
| G9 | Bereinigung | keine retained Reste, Port frei, Prüfsummen unverändert |

**Plan B (P-B1):** T1 und T3 nacheinander mit je einer Bridge; T2 und T4 mit Bridge 2 ohne KNX (Befehle mit
`abgelehnt_getrennt` abgewiesen); T5 nur MQTT. Ergebnis dann «teilweise erfüllt», Einschränkung «KNX Virtual:
kein zweiter Tunnel» dokumentiert.

### 6.4 Testbereitschaft (Stand 06.12.2026, vor dem realen Test)

| Kriterium | Stand |
|---|---|
| Offline-Regression und gezielte Tests erfolgreich | ja: 1231 Tests OK (Kapitel 3.1) |
| Testkonfiguration und Mapping vorbereitet | ja: V3-Dateien geprüft; `bridge.json` entsteht im Lauf mit `--einrichten` |
| keine offenen kritischen Fehler | ja |
| KNX Virtual und ETS verfügbar | ETS-Testprojekt vorhanden, Prüfsumme unverändert; KNX Virtual installiert gemäss AP7.6, wird vom Benutzer gestartet (derzeit nicht aktiv) |
| Mosquitto lokal auf `127.0.0.1:1883` | Mosquitto 2.1.4 installiert, Dienst gestoppt, Port 1883 frei; Start durch das Werkzeug nur auf `127.0.0.1` |
| Testumfang und Plan B nach AP7.7-0 | ja (Kapitel 6.3) |

Der reale Test wurde nach ausdrücklicher Freigabe am 06.12.2026 vorgezogen (Kapitel 6.5).

### 6.5 Ergebnisse des realen Tests vom 06.12.2026 [Real]

Freigabe: ausdrücklich, für den sofortigen Test (KNX Virtual `127.0.0.1:3671`, Mosquitto nur `127.0.0.1:1883`,
V3, DPT 1.001, G1, T1–T6, G9). Der Benutzer konnte nicht selbst bedienen; Schritte mit Bedienung entfielen.
Rohdaten (`ablauf.jsonl`, `bridge.log`, Broker-Logs) nur im flüchtigen Arbeitsordner.

**Läufe**

| Lauf | Zeit | Modus | Verlauf |
|---|---|---|---|
| 1 | 09:41:32–09:41:37 | parallel | Abbruch im Werkzeug vor G1: Meldung des `--einrichten`-Unterprozesses in der Windows-Codepage nicht als UTF-8 lesbar. Keine KNX-Verbindung, kein Sendeversuch; Bereinigung vollständig. Werkzeug korrigiert (`PYTHONIOENCODING=utf-8` für Unterprozesse) |
| 2 | 09:42:17–09:43:14 | parallel | G1 verbunden, T1 Team 1 EIN mit Tunnelfehler → **angehalten** (unklare Tunnelzuordnung), Bereinigung |
| 3 | 09:43:45–09:44:51 | parallel (einziger Wiederholungsversuch, 32 s nach Lauf 2) | Bridge 1 in 60 s nicht verbunden (15 Versuche «Tunnel connection could not be established») → Abbruch, Bereinigung |
| 4 | 09:49:23–09:50:28 | P-B1 (nur Bridge 1 mit KNX) | Bridge 1 in 60 s nicht verbunden (15 Versuche, gleiche Meldung) → Abbruch, Bereinigung |
| 5 | 09:51:14–09:51:54 | P-B1 «nur MQTT» (beide Bridges ohne KNX-Tunnel) | T2, T6, T5 (MQTT) durchgeführt, Bereinigung |

**Einzelergebnisse**

| Test | Ergebnis | Beleg |
|---|---|---|
| E (S1 real) | **bestanden** | Lauf 2: `python -m bridge --einrichten` für Team 1 und 2 Exit 0 in je etwa 0,3 s; V3 übernommen (2 bzw. 4 Zuordnungen); Bridges starteten mit den erzeugten Dateien ohne Nacharbeit |
| G1 | **nicht bestanden** | Lauf 2: beide Tunnel nach 0,11 s verbunden und 10 s stabil (je 1 Versuch). Beim ersten Telegramm brach Tunnel 1 zusammen (siehe T1). Wiederholung (Lauf 3) und P-B1 mit einem einzigen Tunnel (Lauf 4): KNX Virtual nahm **keinen** Tunnel mehr an, auch über 6 min nach Lauf 2 |
| T1 | **nicht bestanden** (nur Team 1 Büro EIN ausgeführt; übrige Schritte nicht durchführbar) | Sendewächter: genau **ein** freigegebener Sendeversuch von Bridge 1 (0/0/1 = 1, Quelladresse 1.0.255); Team 2 «eingegangen» +0. xknx: «Sending TunnellingRequest failed twice. No reconnect.», Bridge 1 «KNX-Verbindung unterbrochen», Sendefehler, nach 3 s wieder verbunden. Die Büro-Rückmeldung ON erschien bei Team 2 **zweimal** (09:42:37.794 und 09:42:38.821), bei Team 1 nicht |
| T2 | **bestanden** | Lauf 5: Publikationen auf fremde Präfixe und `/status` → beide Bridges «eingegangen» +0; Lauf 2 und 5: Abos nur `…/set` unter dem eigenen Präfix (Team 1: 1, Team 2: 2, QoS 1); keine Veröffentlichung einer Bridge unter fremdem Präfix |
| T3 | **nicht durchführbar** | nur Beobachtung aus Lauf 2: Rückmeldung 0/0/2 bei Team 2 veröffentlicht; Team 1 ohne Rückmeldung wegen des Tunnelfehlers. Flur nicht geprüft |
| T4 | **nicht durchführbar** | kein funktionsfähiger KNX-Tunnel |
| T5 | MQTT-Teil **bestanden**; KNX-Unterbruch **nicht durchführbar** (Bedienung nötig) | Lauf 5: Broker abrupt beendet 09:51:36.466 → beide Bridges «MQTT getrennt» nach 1 ms; nach dem Neustart beide «MQTT verbunden» um 09:51:42.998/.999 ohne Neustart der Bridge, erneut je `online` und dieselben Abos. Client-IDs `ga-t1-br-…` und `ga-t2-br-…`; Last Will je Team im CONNECT registriert (`…/team1/bridge/status` bzw. `…/team2/bridge/status`, retain, QoS 1, in beiden Broker-Instanzen). Die Veröffentlichung des Last Will ist bei abrupt beendetem Broker nicht beobachtbar (wie AP7.6e2) |
| T6 | **bestanden** | Lauf 5: echter Start `python -m bridge --team 1` im Teamordner der laufenden Bridge 1 → Exit 2 nach 1,33 s, «Die Bridge für Team 1 läuft bereits (Teamordner «team1»); ein zweiter Start ist nicht möglich.»; keine zusätzliche Broker-Verbindung; Zähler und Verbindungszustand der ersten Instanz vorher = nachher |
| G9 | **bestanden** für alle fünf Läufe, mit Ausnahme von KNX Virtual | je Lauf: Bridges ohne Fehler beendet, retained Topics geleert und nachgeprüft (Rest 0), Mosquitto beendet, Port 1883 frei, keine Python- oder Mosquitto-Prozesse, Prüfsummen ETS und Originale unverändert. Sendewächter gesamt: 1 freigegeben, 0 verweigert. **Nicht bereinigt:** KNX Virtual nimmt keine Tunnel mehr an; Büro 0/0/1 blieb nach T1 vermutlich auf EIN |

**Bewertung des Tunnelfehlers**

- Belegt: Zwei Tunnel konnten sich gleichzeitig verbinden; beim ersten Telegramm erhielt Tunnel 1 keine
  Bestätigung, obwohl das Telegramm den Bus erreichte (Rückmeldung zweimal, passend zur Wiederholung auf
  Tunnelebene). Danach baute KNX Virtual keinen Tunnel mehr auf.
- [Hypothese] KNX Virtual verwaltet mehrere gleichzeitige Tunnel nicht sauber (Hinweis: beide fehlgeschlagenen
  Abmeldungen nennen denselben Kanal 113) und bleibt danach mit belegten Tunnelplätzen hängen. Die Kanal- und
  Adressprotokollierung je Tunnel wurde erst nach Lauf 2 ins Werkzeug eingebaut und konnte nicht mehr greifen.
- Folge für die Zielarchitektur: keine. Nach E1 hat jedes Team einen eigenen KNX Virtual; der gemeinsame Bus war
  nur Testbehelf. Für AP7.7 bleibt die KNX-seitige Teamtrennung offline belegt.
- *Nachtrag zum Abschluss:* Die Folgerung «keine Folge für die Zielarchitektur» ist eine Annahme; ein
  gleichzeitiger Mehr-PC-Betrieb wurde nicht real getestet (Kapitel 10.4). Die KNX-seitige Teamtrennung ist
  inzwischen im sequenziellen Betrieb real belegt (Kapitel 6.7).

**Werkzeug-Artefakt:** Weil beide Bridges im selben Prozess laufen, enthält `bridge.log` von Team 1 auch Zeilen
von Team 2. Das betrifft nur das Werkzeug, nicht den Betrieb mit getrennten Prozessen.

**Nötige Bedienung durch den Benutzer** (vor einer Fortsetzung): KNX Virtual neu starten; Zustand Büro prüfen.
Fortsetzung nur nach erneuter Freigabe: P-B1 nacheinander mit **einem** Tunnel (T1 Team 1, dann T1 Team 2 inkl.
Flur und T3), T4 mit Bridge 2 ohne KNX, KNX-Unterbruch aus T5 mit Bedienung.

### 6.6 Fortsetzung des realen Tests nach Neustart von KNX Virtual vom 06.12.2026 [Real]

Freigabe: ausdrücklich, nach Neustart von KNX Virtual durch den Benutzer. Umfang: Vorprüfung mit Lesen des
Ausgangszustands, Test 1 (P-B1 Team 1), Test 2 (P-B1 Team 2 inkl. Flur und T3), Test 3 (T4 nur MQTT-seitig, Bridge 2
ohne KNX). T5 (KNX-Unterbruch) ausdrücklich nicht selbstständig. Vorgaben: jeweils nur **ein** KNX-Tunnel, keine
automatischen Wiederholungen, sofortiger Halt bei unklarem Zustand; «Wenn der Zustand nicht eindeutig ermittelt
werden kann, keine Telegramme senden und anhalten.»

**Werkzeug:** Modus `--lauf --einzeln` neu im Arbeitsordner (nicht versioniert, Bridge-Code unverändert):

- Vorprüfung mit einem einzigen Lese-Tunnel (nur GroupValueRead auf 0/0/1, 0/0/2 und 0/0/4, je 3 s), danach
  sauberes Trennen und 5 s Pause. Telegramme folgen nur, wenn der Büro-Zustand eindeutig 0 oder 1 ist. Bei EIN
  wäre zuerst der Schritt `G0_BUERO_AUS` über Bridge 1 und den Sendewächter gelaufen.
- Bridges starten nur per Befehl. Ein zweiter KNX-Start wird verweigert, solange ein Tunnel aktiv ist.
- Abbruch ohne Wiederholung bei:
  - Tunnelverlust, Neuverbindung oder Kanalwechsel
  - jeder xknx-Warnung (ausgenommen der Lese-Timeout in der Vorprüfung, der als «keine Antwort» gilt)
  - nicht sauberem Tunnelabbau
  - fehlender, doppelter, falscher oder teamfremder Rückmeldung
  - fremden Topics im Schrittfenster
- T4 nur MQTT-seitig: neuer Schritt `T4_NUR_MQTT`. Es läuft nur Bridge 2 ohne KNX. Erwartet: Bridge 2
  «eingegangen» +1 und «abgelehnt_getrennt» +1, kein Telegramm, keine Rückmeldung.
- Selbsttest (offline) um die neuen Prüfungen erweitert: OK.

**Lauf 6** (Rohdaten: Arbeitsordner `scratchpad/a77/lauf6/`, Dateien `ablauf.jsonl` und `stdout.txt`)

| Zeit | Ereignis |
|---|---|
| 11:21:45 | Vorprüfung: KNX Virtual neu gestartet (`KV.exe`, neue Prozessnummer) auf UDP 3671; Port 1883 frei; keine Python- oder Mosquitto-Prozesse |
| 11:22:00.465 | Werkzeug: Prüfsummen ok, Port 1883 frei, KNX Virtual lauscht |
| 11:22:00.992 | Lese-Tunnel verbunden nach 0,01 s: Adresse 1.0.255, Kanal 113, Zustand CONNECTED |
| 11:22:03.999 | GroupValueRead 0/0/1: keine Antwort innert 3 s |
| 11:22:07.007 | GroupValueRead 0/0/2: keine Antwort innert 3 s |
| 11:22:10.023 | GroupValueRead 0/0/4: keine Antwort innert 3 s |
| 11:22:10.024 | Lese-Tunnel getrennt (DISCONNECTED, Kanal freigegeben, keine xknx-Warnung beim Abbau) |
| 11:22:10.026 | **Abbruch:** «Ausgangszustand Büro nicht eindeutig: keine Telegramme» |

Der Broker wurde nicht gestartet, `--einrichten` lief nicht, keine Bridge wurde gestartet. Die Befehlsfolge wurde
nicht abgegeben (`befehle.txt` leer). Es wurde **kein** Schreibtelegramm gesendet, nur die drei Leseanfragen.

**Einzelergebnisse**

| Test | Ergebnis | Beleg |
|---|---|---|
| Vorprüfung, Tunnelannahme | **bestanden** | KNX Virtual nahm nach dem Neustart einen Tunnel sofort an (0,01 s, Kanal 113, Adresse 1.0.255) und gab ihn sauber frei |
| Vorprüfung, Ausgangszustand Büro | **nicht ermittelbar** | Keine Antwort auf GroupValueRead für 0/0/1 und 0/0/2 (ebenso 0/0/4) → gemäss Vorgabe angehalten |
| Test 1 – P-B1 Team 1 (T1) | **nicht durchführbar** | Abbruch in der Vorprüfung, keine Telegramme |
| Test 2 – P-B1 Team 2 (T1 inkl. Flur, T3) | **nicht durchführbar** | wie Test 1 |
| Test 3 – T4 nur MQTT | **nicht durchführbar** | Lauf vor dem Broker-Start beendet |
| T5 KNX-Unterbruch | nicht durchgeführt (vereinbarungsgemäss) | erfordert Bedienung durch den Benutzer |
| Bereinigung | **bestanden** | 11:22:21: keine Python- oder Mosquitto-Prozesse, Port 1883 frei, keine retained Topics möglich (Broker nie gestartet), keine Sperrdateien; Prüfsummen ETS und Originale unverändert; `bewertung/` unverändert (Prüfsumme über alle 3 Dateien vorher = nachher); KNX Virtual läuft weiter und nimmt Tunnel an |

**Bewertung**

- Belegt: KNX Virtual nimmt nach dem Neustart wieder Tunnel an und gibt einen einzelnen Tunnel sauber frei. Das
  stützt den Befund aus Kapitel 6.5, dass der blockierte Zustand an die laufende Sitzung von KNX Virtual gebunden war.
- Belegt: Die Gruppenobjekte hinter 0/0/1, 0/0/2 und 0/0/4 beantworten im laufenden KNX Virtual keine
  Leseanfragen. Der Ausgangszustand lässt sich auf diesem Weg nicht ermitteln.
- [Hypothese] Im ETS-Testprojekt fehlt bei diesen Objekten das Lesen-Flag, oder KNX Virtual beantwortet
  GroupValueRead grundsätzlich nicht. Ungeprüft, ETS-Datei bleibt unverändert.
- [Hypothese] Nach dem Neustart steht der Büro-Ausgang wieder im Grundzustand AUS. Ohne Rückmeldung oder Sichtprüfung
  nicht belegt.
- Für eine Fortsetzung ist eine Entscheidung nötig, wie der Ausgangszustand festgestellt wird, zum Beispiel eine
  Sichtprüfung in der Oberfläche von KNX Virtual durch den Benutzer. Ohne diese Entscheidung sendet das Werkzeug keine
  Telegramme.

### 6.7 Lauf 7: Fortsetzung mit vom Benutzer bestätigtem Ausgangszustand vom 06.12.2026 [Real]

Freigabe: «so freigegeben, aktuell alles AUS». Der Ausgangszustand wurde vom Benutzer durch Sichtprüfung in
KNX Virtual bestätigt: Büro und Flur AUS. Es gab keinen Lese-Tunnel. Werkzeugoption `--ausgang-aus-bestaetigt`,
sonst unverändert gegenüber Kapitel 6.6. Der Schritt `G0_BUERO_AUS` wurde deshalb übersprungen.

Rohdaten (Arbeitsordner `scratchpad/a77/lauf7/`):
- `ablauf.jsonl`
- `stdout.txt`
- `mosquitto_1.log`
- `teams/team<n>/bridge.log`

**Ablauf** (11:23:52–11:24:41; Konfiguration: `bridge.json` je Team mit `--einrichten` erzeugt, Exit 0; Mapping
`config/test/mehrteam_v3_team1.json` mit 2 und `…_team2.json` mit 4 Zuordnungen, DPT 1.001; Topic-Basis Standard)

| Zeit | Ereignis |
|---|---|
| 11:23:54.763 | Bridge 1 gestartet (Client-ID `ga-t1-br-…`), einziger Tunnel. Nach 3 s Stabilität: Adresse 1.0.255, Kanal 113, 1 Versuch, 1 Verbindung |
| 11:23:57.766–11:24:01.778 | Test 1: T1 Team 1 Büro EIN und AUS |
| 11:24:01.784 | Bridge 1 beendet: ok, Tunnel CONNECTED → DISCONNECTED, keine xknx-Warnung; `offline` unter `team1` |
| 11:24:11.795 | nach 10 s Pause Bridge 2 gestartet (Client-ID `ga-t2-br-…`), einziger Tunnel: Adresse 1.0.255, Kanal 113, 1 Versuch, 1 Verbindung |
| 11:24:14.798–11:24:22.820 | Test 2: T1 Team 2 Büro EIN/AUS und Flur EIN/AUS |
| 11:24:22.825 | Bridge 2 beendet: ok, Tunnel CONNECTED → DISCONNECTED, keine xknx-Warnung |
| 11:24:32.833 | nach 10 s Pause Bridge 2 **ohne KNX** gestartet (kein Tunnelversuch) |
| 11:24:35.837–11:24:37.878 | Test 3: T4 nur MQTT, zwei eigene Sender fast gleichzeitig (Abstand 1 ms) |
| 11:24:37.882–11:24:41.121 | Bridge 2 beendet, Bereinigung |

**Telegramme und Rückmeldungen** (Sendewächter: 6 freigegeben, 0 verweigert; alle Rückmeldungen ohne retain)

| Schritt | MQTT-Befehl | KNX-Telegramm (Sendewächter) | Rückmeldung (Beobachter) | Ergebnis |
|---|---|---|---|---|
| T1 Team 1 Büro EIN | `team1/…/Buero/EIN_AUS/set` = ON | 0/0/1 = 1 (Team 1), genau 1 | `team1/…/Buero/EIN_AUS/status` = ON nach 84 ms, genau 1 | bestanden |
| T1 Team 1 Büro AUS | `…/set` = OFF | 0/0/1 = 0 (Team 1), genau 1 | `team1/…/status` = OFF nach 95 ms, genau 1 | bestanden |
| T1 Team 2 Büro EIN | `team2/Licht/Buero/SCHALTEN/set` = ON | 0/0/1 = 1 (Team 2), genau 1 | `team2/Licht/Buero/SCHALTEN/status` = ON nach 103 ms, genau 1 | bestanden |
| T1 Team 2 Büro AUS | `…/set` = OFF | 0/0/1 = 0 (Team 2), genau 1 | `team2/…/Buero/…/status` = OFF nach 124 ms, genau 1 | bestanden |
| T1 Team 2 Flur EIN | `team2/Licht/Flur/SCHALTEN/set` = ON | 0/0/3 = 1 (Team 2), genau 1 | `team2/Licht/Flur/SCHALTEN/status` = ON nach 81 ms, genau 1 | bestanden |
| T1 Team 2 Flur AUS | `…/set` = OFF | 0/0/3 = 0 (Team 2), genau 1 | `team2/…/Flur/…/status` = OFF nach 100 ms, genau 1 | bestanden |
| T4 nur MQTT | `team1/…/set` = ON und `team2/…/set` = OFF fast gleichzeitig | keines (erwartet) | keine (erwartet) | bestanden |

Je Schritt hat das Werkzeug geprüft:
- genau die erwarteten Telegramme
- Sendewerk «eingegangen» nur beim sendenden Team erhöht (+1 je Befehl)
- im Schrittfenster ausser dem eigenen Befehl nur die erwartete Rückmeldung, keine Meldung unter dem anderen Team und
  keine fremden Topics
- Tunnel durchgehend verbunden, ohne Neuverbindung und Kanalwechsel

T4: Bridge 2 meldete «eingegangen» +1 und «abgelehnt_getrennt» +1 («Befehl «Bürolicht» abgelehnt: KNX getrennt»).
Der gleichzeitige Befehl von Team 1 erreichte Bridge 2 nicht. Broker-Log: Abos nur unter dem eigenen Präfix
(Team 1: `team1/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/set`; Team 2: `team2/Licht/Buero/SCHALTEN/set` und
`team2/Licht/Flur/SCHALTEN/set`, je QoS 1). Last Will in allen drei Verbindungen der Bridges registriert. Keine
xknx-Warnung im ganzen Lauf. Endzustand laut den letzten Rückmeldungen: Büro AUS, Flur AUS.

**Einzelergebnisse**

| Test | Ergebnis | Bemerkung |
|---|---|---|
| Test 1 – P-B1 Team 1 (T1) | **bestanden** | nur Bridge 1, ein Tunnel; während Test 1 lief Bridge 2 nicht |
| Test 2 – P-B1 Team 2 (T1 inkl. Flur) | **bestanden** | nur Bridge 2, ein Tunnel |
| Test 2 – T3 | **bestanden im sequenziellen Umfang** | Büro-Rückmeldung bei Team 1 (Test 1) und bei Team 2 (Test 2) je korrekt und nur unter dem eigenen Präfix; Flur-Rückmeldung nur bei Team 2. Die Bus-Grenze (dieselbe Rückmeldung gleichzeitig bei beiden Teams) ist real nicht prüfbar, weil nie zwei Tunnel gleichzeitig liefen |
| Test 3 – T4 nur MQTT | **bestanden** | nur Bridge 2 ohne KNX; Bridge 1 lief nicht. Belegt nur die MQTT-seitige Trennung bei fast gleichzeitigen Befehlen |
| T5 KNX-Unterbruch | nicht durchgeführt (vereinbarungsgemäss) | erfordert Bedienung durch den Benutzer |
| Bereinigung | **bestanden** | 11:24:56: retained Topics geleert und nachgeprüft (Rest 0), Mosquitto beendet, auf Port 1883 nur TCP-Restverbindungen im Zustand «WARTEND» ohne Prozess (kein Listener), keine Python- oder Mosquitto-Prozesse; Prüfsummen ETS und Originale unverändert; `bewertung/` unverändert; `git status` unverändert; KNX Virtual läuft weiter |

**Bewertung**

- Belegt: Mit je einem Tunnel arbeitet KNX Virtual zuverlässig. Jede Bridge setzt einen Befehl in genau ein
  Telegramm auf der eigenen GA um und erhält die Rückmeldung innert etwa 80–125 ms. Sie veröffentlicht sie nur unter
  dem eigenen Präfix.
- Belegt (Kapitel 6.5): Zwei gleichzeitige Tunnel auf einem gemeinsamen KNX Virtual waren nicht zuverlässig.
- Für die Zielarchitektur E1 (ein KNX Virtual je Team-PC, je eine Bridge mit einem Tunnel) entspricht Lauf 7 je PC
  dem realen Einzelbetrieb. [Hypothese] Mehrere PCs mit je eigenem KNX Virtual verhalten sich je PC wie Lauf 7; ein
  Test mit mehreren PCs wurde nicht durchgeführt.

### 6.8 Lauf 8: T5 KNX-Unterbruch mit Bedienung durch den Benutzer vom 06.12.2026 [Real]

Freigabe: ausdrücklich, nur T5. Der Benutzer war anwesend und bediente KNX Virtual nach konkreter Aufforderung.
Vorgehen wie AP7.6e3: KNX Virtual beenden, dann neu starten. Neu ist, dass alles **im selben laufenden
Bridge-Prozess** geschah.

**Aufbau und Werkzeug:** Modus `--lauf --t5` (Arbeitsordner, nicht versioniert, Bridge-Code unverändert):
- nur Team 2: `--einrichten` Exit 0, V3 mit 4 Zuordnungen, ein einziger Tunnel
- Sendewächter während des ganzen Laufs **geschlossen**: jeder KNX-Sendeversuch wäre verweigert worden und hätte
  den Lauf beendet
- xknx-Warnungen und Tunnelverlust werden nur während Unterbruch und Wiederherstellung toleriert und protokolliert,
  sonst führen sie zum Abbruch
- einziger Befehl: `team2/Licht/Buero/SCHALTEN/set` = ON (nicht retained), erst nach erkannter Trennung und
  fehlendem Endpunkt

Rohdaten (Arbeitsordner `scratchpad/a77/lauf8/`):
- `ablauf.jsonl`
- `stdout.txt`
- `mosquitto_1.log`
- `teams/team2/bridge.log`

**Ablauf**

| Zeit | Ereignis | Quelle |
|---|---|---|
| 11:29:49 | Vorprüfung: Prüfsummen ok, Port 1883 frei, KNX Virtual lauscht; keine anderen Test- oder Bridge-Prozesse | Werkzeug |
| 11:29:51.414 | Bridge 2 gestartet, Client-ID `ga-t2-br-…`, Last Will registriert (retain, QoS 1); Abos nur `team2/Licht/Buero/SCHALTEN/set` und `team2/Licht/Flur/SCHALTEN/set` (QoS 1); `online` | Werkzeug, Broker-Log |
| 11:29:54.415 | KNX verbunden nach 1 Versuch: Adresse 1.0.255, Kanal 113; danach 10 s stabil, Sendewerk alle Zähler 0 | Werkzeug |
| 11:30:04.471 | Ausgangslage dokumentiert; Benutzer aufgefordert, KNX Virtual zu beenden | – |
| etwa 11:30:24.0 | UDP-Endpunkt 3671 verschwunden (Abfrage alle 0,5 s), KNX Virtual vom Benutzer beendet | Werkzeug, [Benutzer] |
| 11:31:41.450 | xknx: «Tunnel heartbeat failed – no response from the server», danach «Tunnel disconnect failed (communication_channel: 113)» | xknx-Protokoll |
| **11:31:41.770** | Bridge: «KNX-Verbindung unterbrochen (DISCONNECTED)», «KNX getrennt: 0 ausstehende Befehle verworfen» – **77,75 s** nach dem Verschwinden des Endpunkts; MQTT verbunden | Werkzeug, Diagnose |
| 11:31:44.800 | Befehl Büro ON (Team 2), nicht retained | Beobachter |
| **11:31:44.801** | «Befehl «Bürolicht» abgelehnt: KNX getrennt.» | Diagnose |
| ab 11:31:45.805 | Wiederverbindungsversuche etwa alle 4 s, je «Tunnel connection could not be established» | Diagnose |
| 11:31:47.816 | Ausgangslage für die Wiederherstellung dokumentiert; Benutzer aufgefordert, KNX Virtual zu starten | – |
| 11:32:10.136 | UDP-Endpunkt 3671 wieder vorhanden (KNX Virtual vom Benutzer neu gestartet) | Werkzeug |
| **11:32:12.892** | Bridge wieder mit KNX verbunden, **2,77 s** nach Erscheinen des Endpunkts, beim 9. Versuch, ohne Neustart der Bridge; Adresse 1.0.255, Kanal 113; `verbindungen` 2; MQTT durchgehend verbunden | Werkzeug |
| 11:32:15–11:33:16 | 60 s Beobachtung nach der Wiederverbindung | Werkzeug |
| 11:33:16–11:33:19 | Bridge beendet (ok, Tunnel sauber getrennt), Bereinigung | Werkzeug |

**Ergebnisse der Teilschritte**

| Teilschritt | Ergebnis | Beleg |
|---|---|---|
| KNX-Ausfall erkannt | **bestanden** | Erkennung nach 77,75 s durch den Heartbeat von xknx. AP7.6e3: 92,9 s; AP7.5e5: 80–110 s; Grenze 150 s. 0 ausstehende Befehle verworfen. MQTT blieb verbunden, kein neuer CONNECT im Broker-Log |
| Befehl während des Ausfalls | **bestanden** | Sendewerk `eingegangen` +1, `abgelehnt_getrennt` +1; `angenommen`, `ausgefuehrt` und `sendefehler` je 0; 0 KNX-Sendeversuche (Wächter: 0 erlaubt, 0 verweigert); im Fenster nur der eigene Befehl, keine Statusmeldung |
| KNX-Wiederverbindung ohne Neustart | **bestanden** | 2,77 s nach Erscheinen des Endpunkts verbunden, im selben Prozess (`verbindungen` 1 → 2). Nur ein Abo-Durchgang im ganzen Lauf, kein UNSUBSCRIBE. Die Bridge veröffentlichte nur `online` (Start) und `offline` (Ende) |
| Kein Nachsenden des abgelehnten Befehls | **bestanden** | 60 s nach der Wiederverbindung: alle Sendewerk-Zähler unverändert, 0 KNX-Sendeversuche, keine Status- oder Befehlsmeldung, Tunnel stabil (Kanal 113, keine weitere Neuverbindung). Ein erneuter Befehl war für den Nachweis nicht nötig und wurde nicht gesendet |
| Bereinigung | **bestanden** | 11:33:29: retained Topics von Team 2 geleert und nachgeprüft (Rest 0), Mosquitto beendet, Port 1883 ohne Listener und ohne aktive Verbindung, keine Python- oder Mosquitto-Prozesse; Prüfsummen ETS und Originale unverändert; `bewertung/` unverändert; `git status` unverändert. KNX Virtual läuft weiter (vom Benutzer neu gestartet) |

**Einschränkungen und Nachweisgrenzen**

- Der Unterbruch wurde durch Beenden von KNX Virtual ausgelöst. Ein reiner Netzunterbruch bei weiterlaufendem
  KNX Virtual wurde nicht geprüft.
- Der Zeitpunkt des Beendens ist nur über das Verschwinden des Endpunkts bestimmt (Abfrage alle 0,5 s; netstat).
- Den Zustand der Ausgänge in KNX Virtual nach dessen Neustart hat das Werkzeug nicht gelesen. Ohne Telegramm war
  das nicht nötig.
- Die Veröffentlichung des Last Will ist hier nicht Gegenstand, weil MQTT verbunden blieb.
- Die gegenüber AP7.6e3 offene Lücke «Nachsenden **im selben laufenden Prozess**» ist mit diesem Lauf real
  geschlossen.

## 7. Offene Punkte und Risiken

| Nr. | Punkt | Art |
|---|---|---|
| OP-1 | Realer Test: T1, T3 (sequenzieller Umfang) und T4 (MQTT-seitig) in Lauf 7 bestanden (Kapitel 6.7); T5 KNX-Unterbruch in Lauf 8 bestanden (Kapitel 6.8). G1 nicht bestanden, als Einschränkung des Abschlusses dokumentiert (OP-2) | erledigt |
| OP-2 | Zweiter KNX-Tunnel auf einem gemeinsamen KNX Virtual **nicht zuverlässig** (real 06.12.2026, G1 nicht bestanden); KNX Virtual danach ohne Tunnelannahme bis zum Neustart | Befund; dokumentierte Einschränkung des Abschlusses |
| OP-3 | `--einrichten` setzt immer die Standard-Topic-Basis; eine abweichende Basis der Dozenten-Anwendung muss von Hand in `bridge.json` eingetragen werden. Option `--basis` wäre eine Erweiterung (Entscheid offen) | Entscheid offen |
| OP-4 | S2 erkennt nicht dasselbe Team auf zwei verschiedenen PCs (Geltungsbereich bewusst begrenzt) | Grenze |
| OP-5 | F2, F3 und D5 nicht entschieden und nicht umgesetzt | Entscheid offen |
| OP-6 | Der Moduldocstring von `common/einzelinstanz.py` (AP5.2) sagt noch «dort noch nicht eingebunden»; wegen «Keine Änderungen an AP5.2» nicht angepasst | Dokumentation |
| OP-7 | Meldungen auf der Windows-Konsole erscheinen je nach Codepage mit falsch dargestellten Umlauten (bestehendes Verhalten des Loggings, nicht AP7.7-spezifisch) | Beobachtung |
| OP-8 | Die V3-Dateien liegen als Testmaterial in `config/test/`; ob sie versioniert werden, entscheidet der Benutzer (die temporäre `bridge.json` des Tests wird nicht versioniert). **Entschieden 06.12.2026:** mit AP7.7 versioniert; die `bridge.json` der Läufe liegen nur als Rohdaten im Archiv | erledigt |
| OP-9 | Nicht real nachgewiesen: gleichzeitiger Betrieb zweier Bridges mit zwei Tunneln auf demselben KNX Virtual; gleichzeitige Verteilung derselben KNX-Rückmeldung an beide Teams; gleichzeitiger Mehr-PC-Betrieb mit je eigenem KNX Virtual; reiner Netzunterbruch bei weiterlaufendem KNX Virtual (Kapitel 10.3) | Grenze |

## 8. Integrität

ETS-Projekt und die vier Dateien unter `original/` per SHA-256 geprüft: unverändert. `bewertung/` nicht
angetastet. Keine Änderungen an AP5.2-Dateien. Nach jedem realen Lauf (1–8) und beim Dokumentationsabschluss am
06.12.2026 erneut geprüft: unverändert; `bewertung/` mit gleicher Prüfsumme über alle Dateien.

## 9. Dateien und Versionierungsstand

Versioniert mit dem lokalen Commit «AP7.7: Mehrteambetrieb und reale Tests abschliessen» (06.12.2026, nach
ausdrücklicher Freigabe; **nicht gepusht**). Bis dahin lagen alle Änderungen nur im Arbeitsbaum.

> **Nachtrag 07.12.2026:** Der Commit `e8f95fe` wurde am 06.12.2026 um 12:09 nach `origin/main` gepusht und ist
> dort enthalten (belegt durch Reflog und Git-Historie).

| Datei | Art |
|---|---|
| `src/bridge/__main__.py` | geändert (S1, S2) |
| `src/bridge/gui/__main__.py` | geändert (S2) |
| `src/common/konfiguration.py` | geändert (atomar ohne Überschreiben) |
| `config/test/mehrteam_v3_team1.json`, `config/test/mehrteam_v3_team2.json` | neu (Testmaterial) |
| `tests/grundlagen/test_ap7_7_konfiguration.py` | neu |
| `tests/bridge/test_ap7_7_einrichten.py`, `test_ap7_7_einzelinstanz.py`, `test_ap7_7_mehrteam.py` | neu |
| `tests/gui/test_ap7_7_sperre.py` | neu |
| `docs/arbeitspakete/AP7_7_mehrteambetrieb.md` | neu (dieses Protokoll) |
| `docs/bedienung/bridge.md` | geändert (Kapitel 4.1, 4.5, 5.2–5.4, 10, 11) |
| `docs/architektur/entscheidungsprotokoll.md` | geändert («Festlegungen zu AP7.7», Stand) |
| `config/test/LIESMICH.md`, `tests/LIESMICH.md` | geändert |
| `docs/arbeitspakete/nachweise/AP7.7/` | neu: Rohdaten der Läufe 1–8, Offline-Regression, Werkzeuge, `LIESMICH.md`, `SHA256SUMS.txt` |
| `.gitattributes` | geändert: Archiv AP7.7 ohne Zeilenendenumwandlung (`-text`) |

Das Mess- und Steuerwerkzeug der realen Tests und die Rohdaten der Läufe 1–8 entstanden im flüchtigen
Arbeitsordner (`scratchpad/a77/`) und sind seit dem 06.12.2026 unter [nachweise/AP7.7/](nachweise/AP7.7/)
archiviert: 96 Dateien, je Datei mit SHA-256 im Manifest gegen den Quellbestand geprüft (77 bytegleich, 19 nur um
Platzhalter für lokale Pfade verändert). Die genauen Werkzeugfassungen der Läufe 1–4 sind nicht erhalten
(LIESMICH des Archivs).

## 10. Abschluss

### 10.1 Status und Verlauf

| Zeitpunkt (06.12.2026) | Status |
|---|---|
| nach Umsetzung und Offline-Regression | Umsetzung abgeschlossen, realer Test vorbereitet |
| nach Lauf 1–5 (Kapitel 6.5) | teilweise abgeschlossen: G1 und T1 nicht bestanden; T3, T4 und KNX-Unterbruch nicht durchführbar |
| nach Lauf 6 (Kapitel 6.6) | unverändert: Ausgangszustand nicht lesbar, vor dem ersten Telegramm angehalten |
| nach Lauf 7 (Kapitel 6.7) | teilweise abgeschlossen: sequenzieller Ersatzweg P-B1 bestanden |
| nach Lauf 8 (Kapitel 6.8) | teilweise abgeschlossen: T5 bestanden, formaler Abschluss durch den Benutzer offen |
| Dokumentationsabschluss | **AP7.7 abgeschlossen mit dokumentierter Einschränkung (G1: kein zuverlässiger gleichzeitiger Mehrtunnelbetrieb auf einem gemeinsamen KNX Virtual)**; vom Benutzer ausdrücklich freigegeben |

Der Abschluss ist ein Entscheid des Benutzers. Abnahmekriterien und Testergebnisse wurden dafür nicht verändert:
G1 bleibt nicht bestanden, F1 nach Plan B «teilweise erfüllt».

### 10.2 Sequenzieller Ersatzweg (Plan B P-B1)

Nach dem Scheitern von G1 wurde der in AP7.7-0 festgelegte Plan B angewendet: Die Bridges liefen nacheinander mit
**je einem** Tunnel auf demselben KNX Virtual (Bridge 1, dann Bridge 2); T4 lief mit Bridge 2 ohne KNX-Verbindung.
Ein zweiter KNX-Start war im Werkzeug gesperrt, solange ein Tunnel aktiv war. Ergebnis in Lauf 7 (Kapitel 6.7):
**real bestanden** – je Befehl genau ein Telegramm, Rückmeldungen nur beim eigenen Team, Tunnel stabil und sauber
abgebaut, keine xknx-Warnung.

### 10.3 Abgrenzung der Nachweise

| Real nachgewiesen | Nur offline nachgewiesen | Nicht getestet |
|---|---|---|
| S1 `--einrichten` (Exit 0, Start ohne Nacharbeit) | S1 Fehlerfälle (Exit 2, `--ersetzen`, OneDrive, gleichzeitige Schreiber) | – |
| S2 echter Zweitstart (T6) | S2 harter Abbruch, GUI-Sperre, parallele Teamordner | – |
| T1, T3 im sequenziellen Betrieb mit je einem Tunnel | T1, T3 und T4 mit zwei gleichzeitigen Bridges auf einem gemeinsamen Bus (nachgebildet) | gleichzeitiger Betrieb zweier Bridges mit zwei Tunneln auf demselben KNX Virtual (real nicht bestanden, G1) |
| T2 Präfix- und Topic-Trennung | – | gleichzeitige Verteilung derselben KNX-Rückmeldung an beide Teams |
| T4 MQTT-seitig (Bridge 2 ohne KNX) | – | gleichzeitiger Mehr-PC-Betrieb mit je eigenem KNX Virtual |
| T5 MQTT-Unterbruch; KNX-Unterbruch durch Beenden und Neustart von KNX Virtual (alle vier Teilschritte) | – | reiner Netzunterbruch bei weiterlaufendem KNX Virtual |

### 10.4 Zielarchitektur

Die Zielarchitektur E1 («ein KNX Virtual je Team-PC») ist durch die Einzeltests plausibel: Lauf 7 und Lauf 8
entsprechen je dem Betrieb einer Bridge mit einem Tunnel zu einem KNX Virtual. Ein gleichzeitiger Mehr-PC-Betrieb
mit je eigenem KNX Virtual wurde **nicht** real getestet; die Übertragbarkeit der Einzeltests darauf ist eine
**Annahme** (nicht verifizierter Architekturfall). Der gemeinsame KNX Virtual war nur Testbehelf; sein
Mehrtunnelverhalten (G1) betrifft E1 nach dieser Annahme nicht.

### 10.5 Einschränkungen von T5

- Der KNX-Unterbruch wurde durch Beenden und anschliessenden Neustart von KNX Virtual ausgelöst; ein reiner
  Netzunterbruch bei weiterlaufendem KNX Virtual wurde nicht getestet.
- Der Zeitpunkt des Beendens ist nur auf etwa 0,5 s genau bestimmt (Verschwinden des UDP-Endpunkts).
- Der Ausgangszustand nach dem Neustart von KNX Virtual wurde nicht erneut ausgelesen; für den Nachweis ohne
  Telegramm war das nicht erforderlich.

### 10.6 Offene Entscheide nach dem Abschluss

OP-3 (`--basis`) und OP-5 (F2, F3, D5) bleiben Entscheide des Benutzers. OP-8 ist mit der Versionierung erledigt.
Die AP7.7-Änderungen sind lokal versioniert (Kapitel 9); ein Push ist nicht freigegeben.

> **Nachtrag 11.12.2026 (Übergabe an AP12):** Der letzte Satz ist überholt. Der Commit `e8f95fe` ist seit dem
> 06.12.2026 auf `origin/main` (siehe Nachtrag in Kapitel 9).

# AP9 – Integrationstest und Gesamttest mit mehreren Teams (Protokoll)

| | |
|---|---|
| **Datum** | 08.12.2026 |
| **Status** | **abgeschlossen** (Freigabe für Abschlusscommit und Push am 08.12.2026; Commit `051a377`, gepusht nach `origin/main`; Kapitel 14). V-AP9-8 erfüllt mit Einschränkung; Nachweisgrenzen G1/E1 unverändert (Kapitel 9). Kapitel 1–13 geben den Stand der Abschlussvorlage wieder |
| **Ausgangsstand** | `main` = `origin/main` = `9b49d9f` |
| **Auftrag** | «AP9 – Konzept freigegeben, Umsetzung autonom durchführen» (08.12.2026) |
| **Konzept** | [AP9_konzept_gesamttest.md](AP9_konzept_gesamttest.md) (verbindliche Testgrundlage V-AP9-1 bis V-AP9-12) |
| **Nachweise** | [nachweise/AP9/](nachweise/AP9/LIESMICH.md), Bilder: [BILDER.md](nachweise/AP9/BILDER.md) |

**Nachweisarten** (wie im Konzept):
- **[Offline]** automatisierter Test ohne Netz, mit Nachbildungen.
- **[Integration]** echte Prozesse am echten lokalen Broker, ohne KNX.
- **[Real]** echte Prozesse mit echtem Broker und KNX Virtual.
- **[Hilfsnachricht]** wurde in AP9 nicht verwendet. Die einzige vom Werkzeug gesendete Nicht-Befehlsnachricht ist
  der als **Stimulus** gekennzeichnete retained `…/set` in V-AP9-7c (Kapitel 4.4).

## 1. Ergebnis in Kürze

- Elf Abnahmekriterien (V-AP9-1 bis V-AP9-7, V-AP9-9 bis V-AP9-12) sind erfüllt und belegt (Kapitel 6).
- V-AP9-8 ist **erfüllt mit Einschränkung**: Die Teilaussage «genau ein Telegramm je Befehl auf der richtigen
  Gruppenadresse» ist nur **eingeschränkt (indirekt)** nachgewiesen, nicht mit einem Busmonitor (Kapitel 6.1). Alle
  übrigen Teile von V-AP9-8 sind direkt belegt.
- Jedes Kriterium gilt nur im Rahmen der Nachweisgrenzen in Kapitel 9.
- Der KNX-Teil ist **nur sequenziell** mit je einem Tunnel nachgewiesen (G1). Zwei gleichzeitige KNX-Tunnel wurden
  weder versucht noch betrieben.
- Kein Fehler in `src/`. Während der Umsetzung traten nur Fehler im Testwerkzeug und in der neuen Testdatei auf. Sie
  sind behoben; die betroffenen Läufe 2 und 3 sind als ungültig ausgewiesen (Kapitel 7).
- Regression zweimal grün: 1335 Tests je Lauf. Der GUI-Selbsttest bestand zweimal 103/103 (Kapitel 5).
- **Keine** Tests warten auf manuelle Durchführung. Offen bleiben nur Punkte ausserhalb der Umgebung oder des
  Auftrags (Kapitel 10).

## 2. Umfang, Abgrenzung und Entscheide

Umgesetzt wurden die Schritte AP9-1 bis AP9-7 nach Konzept Kapitel 5. Entscheide des Auftraggebers vom 08.12.2026,
zusätzlich zu E-AP9-1 bis E-AP9-6 und E-AP9-8:

| Nr. | Entscheid |
|---|---|
| E-AP9-7 | AP7.7-Punkte ausserhalb von AP9 bleiben offen; keine Erweiterung des Umfangs |
| [O] Port ohne Tunnel | `127.0.0.1:3699`, ein dokumentiertes lokales Ziel, auf dem nachweislich nichts lauscht; vor **jedem** Bridge-Start geprüft (Ereignis `pruefung_ohne_ziel`, immer `lauscht: false`) |
| [O] Ruhezeit W3 | 5 s |
| [O] Kontrolle W8 | automatisiert: xknx-Verbindungstest ohne Telegramm, nur wenn kein Tunnel aktiv ist |
| [O] Mapping Team 3 | Kopie des V3-Mappings Team 1 (`mapping_team3.json` im Arbeitsordner) |
| [O] Offline-Testdatei | `tests/dozent/test_ap9_gesamt.py` |
| [O] Messdauer | 20 s wie AP4, zusätzlich 120 s |
| [O] Platzhalter | persönliche Pfade in den Rohdaten durch neutrale Platzhalter ersetzt ([LIESMICH.md](nachweise/AP9/LIESMICH.md)) |

**Nicht geändert** (geprüft, Kapitel 11):
- `bewertung/`, `original/`, die ETS-Datei;
- `src/` (ganz), `config/`, das Datenbankschema;
- bestehende Tests.

KNX Virtual wurde weder beendet noch neu gestartet noch über seine Oberfläche bedient. Keine Pakete installiert.

**Zusätzlich zum Konzept** (innerhalb AP9-5, ohne Erweiterung des Umfangs):
- **Lauf 6:** Er schliesst die in V-AP9-7 verlangte Prüfung «für Team 1 … in AP9-5 mit KNX». Lauf 5 enthielt keinen
  Broker-Neustart.
- **Lauf 7:** Er belegt den Teil «Nicht im Team-Mapping» von V-AP9-3 mit einer echten KNX-Rückmeldung.
- Beide Läufe halten G1 ein: in jedem Lauf genau ein Tunnel.

**Ausserhalb von AP9:**
- `.gitattributes`: um eine Zeile nach dem AP7.7-Muster ergänzt (`docs/arbeitspakete/nachweise/AP9/** -text`).
  Ohne diese Zeile würde `core.autocrlf` die Zeilenenden der Rohdaten beim Auschecken ändern, und das Manifest
  stimmte nicht mehr.
- README und `CLAUDE.md`: nicht nachgeführt; das bleibt einer gesonderten Freigabe vorbehalten.

## 3. Testaufbau und Werkzeug

**Aufbau auf einem PC:**

| Komponente | Einstellung |
|---|---|
| Broker | Mosquitto 2, `127.0.0.1:1883`, `persistence false`, `log_type all`, eigene Instanz je Lauf |
| Dozenten-Anwendung | echte Anwendung (`src/dozent/app.py`), Test-Datenbank und `LOCALAPPDATA` im Arbeitsordner; Teams 1–10, Team-Mappings für Teams 1–3 |
| Simulatoren | 10, über den Reiter «Simulatoren» gestartet (UI Automation, Knopf «Start» je Team), Intervall 5 s (Standard der Prozessverwaltung) |
| Bridges | je eigener Prozess `python -B -m bridge --team N --konfig <Arbeitsordner>/teams`, eingerichtet mit `--einrichten`; Teams 1 und 2 mit V3-Mapping, Team 3 mit Kopie des Team-1-Mappings |
| KNX Virtual | lief schon vor dem Test auf UDP 3671; ETS-Testprojekt, nur gelesen |

**Werkzeug:**
- Ort: Scratchpad (nicht versioniert, E-AP9-3); Archivfassungen unter
  [nachweise/AP9/werkzeuge/](nachweise/AP9/LIESMICH.md).
- Regulärer Stopp: Jede Bridge läuft in einer Hülle mit eigener verborgener Konsole und eigener Prozessgruppe. Nur
  so lässt sich `CTRL_BREAK` aus der konsolenlosen Testumgebung zustellen.
- G1-Tunnel-Sperre:
  - Vor jedem Start liest das Werkzeug das KNX-Ziel aus der `bridge.json`.
  - Es verweigert den Start, wenn eine andere laufende Bridge das Ziel `127.0.0.1:3671` hat.
  - Ein harter Abbruch ist für Bridges mit KNX-Virtual-Ziel im Code gesperrt.
- Auswertung aus:
  - Broker-Log: Client-IDs, Abonnements, Trennungen; Abfrage alle 0,1 s;
  - `bridge.log` je Team: Ablehnungen, «Retained Befehl verworfen», Zählerstand des Sendewerks beim Beenden;
  - Beobachter-Client auf `B-TGA-23-T-a/#`;
  - UIA-Auslesen der Teamauswahl im Reiter «Zustände»;
  - Fensteraufnahmen.
- Selbsttest des Werkzeugs (`--selbsttest`) vor jedem Lauf: Tunnel-Sperre, Zählerstand-Leser, Broker-Log-Leser,
  Platzhalter, Prüfsummen, Port 3699 frei, Sperre des harten Abbruchs.

**Läufe:**

| Lauf | Zeit | Modus | Gültig | Zweck |
|---|---|---|---|---|
| 1 | 20:24–20:25 | `--trocken` | ja | AP9-1 |
| 2 | 20:28–20:32 | `--gesamt` | **nein** | Auswertungsfehler im Werkzeug (Kapitel 7, F-W1, F-W2) |
| 3 | 20:33–20:38 | `--gesamt` | **nein** | UIA-Lesefehler und falsche Teamauswahl im Werkzeug (Kapitel 7, F-W3) |
| 4 | 20:38–20:43 | `--gesamt` | ja | AP9-3, AP9-4 |
| 5 | 20:43–20:45 | `--knx` | ja | AP9-5, Tunnelwechsel W1–W8 |
| 6 | 20:58–21:00 | `--knx_neustart` | ja | AP9-5, V-AP9-7 mit KNX |
| 7 | 21:01–21:03 | `--knx_abweichung` | ja | AP9-5, V-AP9-3 «Nicht im Team-Mapping» |

## 4. Ergebnisse je Schritt

### 4.1 AP9-1 Testwerkzeug und Trockenlauf (Lauf 1) [Integration]

| Prüfpunkt | Ergebnis |
|---|---|
| T-1 Bridge ohne KNX-Tunnel als eigener Prozess stabil (30 s) | bestanden: alle 3 laufen, 0 `offline`, je 8 KNX-Verbindungsversuche im Log (etwa alle 4 s) |
| T-2 je Befehl lehnt nur die eigene Bridge ab (`abgelehnt: KNX getrennt`) | bestanden: {1: 1, 2: 1, 3: 1} |
| T-3 Tunnel-Sperre der Werkzeuglogik | bestanden |
| T-4 Simulatoren 1 und 2 über die Oberfläche gestartet | bestanden |
| T-5 Teamauswahl im Reiter «Zustände» per UIA lesbar | bestanden (10 Einträge) |
| T-6 regulärer Stopp aller Bridges | bestanden: Exit-Code 0, je 0,50–0,55 s |
| Bereinigung | 5 retained Topics geleert, Rest 0; Port frei; Prüfsummen unverändert; keine Restprozesse |

RI-2 trifft nicht zu: Eine Bridge mit unerreichbarem KNX-Ziel bleibt als eigener Prozess stabil am Broker. Ihr Log
wächst nur um einen Eintrag je Verbindungsversuch. Eine Codeänderung war nicht nötig.

### 4.2 AP9-2 Offline-Integrationstest [Offline]

Neue Datei [tests/dozent/test_ap9_gesamt.py](../../tests/dozent/test_ap9_gesamt.py):
- echter `MqttMonitor` und drei echte Bridges an einem gemeinsamen, nachgebildeten Broker mit Wildcard-Verteilung,
  retained Speicher und Last Will;
- Teams 1 und 2 mit KNX am nachgebildeten Bus, Team 3 ohne KNX;
- Hilfen aus `tests/bridge/test_ap7_7_mehrteam.py` werden nur geladen; die Datei bleibt unverändert.

| Fall | Prüft |
|---|---|
| A1 | Zustände und Bridge-Status je Team getrennt; Übersicht; Bus-Grenze Büro bei beiden Teams; gesendete Telegramme |
| A2 | bekannte Topics aus den Team-Mappings → kein Eintrag «Nicht im Team-Mapping» |
| A3 | Stopp Bridge 2 → `offline` und «veraltet» nur bei Team 2 |
| A4 | Last Will nur bei Team 1 |
| A5 | Befehl an Team 3 ohne KNX wird abgelehnt, ohne Wirkung bei anderen Teams |
| A6 | später verbundener Monitor: gespeicherte Meldungen je Team «nicht bestätigt»; ein Live-Wert nach retained `online` gilt als bestätigt (AP8-Regel) |

Ergebnis: 6/6 OK in 3 Einzelläufen (je etwa 4,1 s), danach in beiden Regressionsläufen (Kapitel 5).

### 4.3 AP9-3 Gesamtlauf MQTT (Lauf 4) [Integration]

| Prüfpunkt | Ergebnis |
|---|---|
| G-0 10 Simulatoren über die Oberfläche gestartet | bestanden: alle 10 `online` nach 21,1 s (Start der Reihe nach, je etwa 2,1 s Abstand) |
| V-AP9-1 | bestanden: 3 verschiedene Bridge-Client-IDs `ga-t1/t2/t3-br-53475435`, 3 verschiedene PIDs, alle `online`; 10 Simulator-Client-IDs; 1× `ga-dz-53475435` |
| V-AP9-2 | bestanden: Abos jeder Bridge nur unter `B-TGA-23-T-a/team<n>/…/set`; 6 Befehle (Teams 1–3, dazu `team4/…` und ein nicht gemapptes Topic von Team 1); Ablehnungen je Bridge {1: 1, 2: 2, 3: 1}; `team4` und das fremde Topic ohne Wirkung. Zählerstand beim Stopp: Bridge 1 eingegangen 2 / abgelehnt 2 (mit V-AP9-7b), Bridge 2 (erste Instanz) 2 / 2 |
| V-AP9-4 | bestanden: Auswahl «Team 1 · Bridge online», «Team 2 · Bridge online», «Team 3 · Bridge online», Teams 4–10 «Bridge unbekannt» (UIA und Bilder `AP9_3_zustaende_team1` bis `…team4`) |
| V-AP9-9 | Messung vollständig, siehe Tabelle unten |

**P8-Messung (V-AP9-9):**

Messbedingungen:
- 10 Simulatoren über die Dozenten-Anwendung, Intervall 5 s, echter lokaler Mosquitto;
- gleichzeitig liefen 3 Bridges ohne Tunnel und die Dozenten-Anwendung mit sekündlicher Aktualisierung des Reiters
  «Zustände»;
- Messbeginn 20:39:51, etwa 44 s nachdem alle Simulatoren `online` waren;
- Messung über `Win32_Process` (WorkingSetSize, PrivatePageCount, Kernel- und Benutzerzeit);
- Einzelmessung auf dem Entwicklungsrechner.

| Grösse | AP4 (MQTT nachgebildet) | AP9 t=0 | AP9 t=20 s | AP9 t=120 s | Abweichung t=20 s zu AP4 |
|---|---:|---:|---:|---:|---:|
| Interpreterprozesse | 10 | 10 | 10 | 10 | – |
| Working Set je Interpreter | 31,1–31,6 MB | 32,4–32,6 MB | 32,3–32,5 MB | 32,3–32,5 MB | +0,9 bis +1,2 MB (≈ +3 %) |
| Working Set Interpreter gesamt | 314 MB | 324,7 MB | 324,4 MB | 324,1 MB | +10,4 MB (+3,3 %) |
| Working Set je Startprogramm (venv) | 4,1 MB | 4,1 MB | 4,1 MB | 4,1 MB | 0 |
| Startprogramme gesamt | – | 41,1 MB | 41,1 MB | 41,1 MB | – |
| Private Bytes Interpreter gesamt | – | 198,2 MB | 197,7 MB | 196,7 MB | (keine Baseline) |
| CPU-Zeit aller Interpreter | 0,39 s in 20 s | – | 0,109 s in 20,4 s | 0,766 s in 120,8 s | −0,28 s (−72 %) |
| Anteil eines Kerns | ≈ 2 % | – | 0,54 % | 0,63 % | −1,5 Prozentpunkte |
| Stopp aller 10 | Exit-Code 0 | – | – | – | alle 10 Exit-Code 0; 0,12 s von der Anforderung bis «gestoppt» laut `dozent.log`, 2,17 s inklusive UIA-Bedienung |

Zusatzangaben ohne Bewertung:
- 3 Bridges: 6 Python-Prozesse, je Startprogramm und Interpreter; 163,5 MB Working Set gesamt.
- Dozenten-Anwendung: 2 Python-Prozesse, 133,1 MB. Die WebView2-Prozesse sind nicht erfasst.

Bewertung nach Konzept: Es gibt keine Grenzwerte; das Kriterium verlangt Messung, Dokumentation und Vergleich.
- **Speicher:** etwa 3 % über AP4. Das passt zu echtem Netzverkehr statt nachgebildetem MQTT.
- **Befund an den Auftraggeber:** Die CPU-Zeit liegt **deutlich unter** der AP4-Baseline (−72 %). Die Ursache wurde
  nicht untersucht. Möglich sind ein anderer Messzeitpunkt nach dem Start oder andere Messmittel in AP4. Für P8 ist
  die Abweichung günstig; als Messbefund wird sie dennoch gemeldet.

### 4.4 AP9-4 Lebenszyklus, Isolation, Broker-Neustart (Lauf 4) [Integration]

| Prüfpunkt | Ergebnis |
|---|---|
| V-AP9-5a regulärer Stopp Bridge 2 | bestanden: Exit-Code 0 nach 0,56 s; `offline` nur bei Team 2, keine Statusmeldung bei Teams 1 und 3, keine neue Verbindung im Broker-Log |
| V-AP9-5a' Oberfläche | bestanden: «Team 2 · Bridge offline», Teams 1 und 3 «online» (Bild `AP9_4_bridge2_gestoppt_team2`) |
| V-AP9-5b Neustart Bridge 2 | bestanden: `online` nach 0,49 s, nur bei Team 2 |
| V-AP9-5c harter Abbruch Bridge 3 | bestanden: Exit-Code 1; Last Will `offline` bei Team 3 nach 0,25 s; Teams 1 und 2 ohne Statuswechsel und ohne neue Verbindung |
| V-AP9-6 Fehler eines Teams | bestanden: Team 4 mit absichtlich ungültiger `bridge.json` → Exit-Code 2, «bridge.json gehört zu Team 5, erwartet wird Team 4»; Zweitstart Team 1 (gleicher Teamordner) → Exit-Code 2 (S2); Teams 1–3 laufen ohne Statuswechsel weiter; Teams 2 und 3 waren während des ganzen Laufs «KNX nicht erreichbar» |
| V-AP9-7a Broker-Neustart | bestanden: Broker 5 s beendet, neue Instanz; alle 14 Clients (3 Bridges, 10 Simulatoren, Monitor) verbinden sich ohne Eingriff. Erste Sichtung im Broker-Log bei der ersten Abfrage nach der Portöffnung (≤ 0,1 s). Bild `AP9_4_nach_brokerneustart_team1` |
| V-AP9-7b keine Wiederholung | bestanden: Ablehnungen je Bridge vor dem Unterbruch {1: 2, 2: 2, 3: 1}, 10 s nach der Wiederverbindung unverändert; Zählerstand Bridge 1: eingegangen 2 (nicht 3) |
| V-AP9-7c retained `…/set` | bestanden: Stimulus retained `team2/Licht/Buero/SCHALTEN/set = ON` an die laufende Bridge 2 → einmal als normaler Befehl verarbeitet (abgelehnt, KNX getrennt; nach MQTT 3.1.1 §3.3.1.3 ohne Retain-Kennzeichen zugestellt); nach Neustart von Bridge 2 mit Retain-Kennzeichen zugestellt und **verworfen** («Retained Befehl … verworfen (E-7.4-3)»), keine weitere Ablehnung. Danach geleert |
| G-9 Ende | bestanden: alle Bridges Exit-Code 0, alle Simulatoren gestoppt (Bild `AP9_3_simulatoren_gestoppt`) |
| Bereinigung | 13 retained Topics geleert und mit zweitem Client nachgeprüft (Rest 0); Port 1883 frei; Prüfsummen unverändert; keine Restprozesse |

Erneute Zustellungen nach dem Broker-Neustart:
- 0 Aktor-Statusmeldungen wiederholt.
- Bridges und Simulatoren haben ihre `online`-Meldungen neu veröffentlicht (erwartet, E-7.4-9).

### 4.5 AP9-5 KNX sequenziell (Läufe 5, 6, 7) [Real]

**Lauf 5 – Tunnelwechsel Team 1 → Team 2:**

| Schritt | Zeit | Ergebnis |
|---|---|---|
| K-0 | 20:43:47 | 10 Simulatoren laufen |
| Start | 20:43:48 | Bridges 2 und 3 ohne Tunnel, danach Bridge 1 mit `127.0.0.1:3671`; «KNX verbunden» laut `bridge.log` |
| K-1 Tunnel-Sperre real | 20:43:49 | Team 4 mit Ziel 3671 eingerichtet → Start **verweigert** («Bridge Team [1] hat bereits das KNX-Virtual-Ziel …»), kein Prozess. Einzige Verweigerung des ganzen AP9 |
| Phase A | 20:43:50–20:44:00 | 3 Befehle an Team 1 (ON, OFF, ON) → Rückmeldungen Team 1 genau `ON, OFF, ON`; 1 Befehl an Team 2 → abgelehnt (KNX getrennt); Team 3: 0. Keine Rückmeldung bei Teams 2 und 3. Bilder `AP9_5_phaseA_team1/2` |
| W1 | 20:44:17 | keine Befehle mehr, 2 s Wartezeit |
| W2 | 20:44:19 | Bridge 1 regulär beendet: Exit-Code 0; Log: «Sendewerk beendet, Zählerstand: eingegangen 3, angenommen 3, …, ausgefuehrt 3», «KNX getrennt.», «Bridge beendet.», kein `ERROR`; `offline` von Bridge 1 |
| W3 | 20:44:19–24 | Ruhezeit 5 s |
| W4 | 20:44:24 | kein Prozess von Team 1, keine laufende Bridge mit Ziel 3671 |
| W5 | 20:44:25–26 | Bridge 2 regulär beendet (Exit-Code 0, Zählerstand 1 eingegangen / 1 abgelehnt); `--einrichten --ersetzen` auf 3671; Start; KNX verbunden nach 0,38 s |
| W6 | 20:44:26 | Bridge 1 mit Ziel 3699 (ohne Tunnel) neu gestartet, `online` |
| W7 Phase B | 20:44:27–45 | 4 Befehle an Team 2 (Büro ON, Flur ON, Büro OFF, Flur OFF) → Rückmeldungen Büro `ON, OFF`, Flur `ON, OFF` nur unter `team2`; 1 Befehl an Team 1 → abgelehnt; Team 3: 0. Bilder `AP9_5_phaseB_team1/2` |
| W8 | 20:44:56–45:01 | Bridge 2 regulär beendet: Exit-Code 0, Zählerstand eingegangen 4, ausgefuehrt 4; nach 5 s xknx-Verbindungstest **ohne Telegramm**: verbunden in 11 ms. Bilder `AP9_5_nachW8_team1/2` |
| K-5 | – | W1–W8 vollständig; nie zwei Bridges mit Ziel 3671 gleichzeitig |

Endzustand in KNX Virtual: Büro und Flur `OFF` (letzte Rückmeldung).

Die Prüfpunkte K-2 und K-3 tragen in den Rohdaten den Werkzeugnamen «je Befehl genau ein Telegramm». Das Werkzeug
prüft dafür aber nur Zählerstand und Rückmeldungen, keinen Busverkehr. Zur Tragweite siehe Kapitel 6.1.

**Lauf 6 – Broker-Neustart, während Bridge 1 den Tunnel hält** (V-AP9-7 für Team 1 mit KNX):

| Prüfpunkt | Ergebnis |
|---|---|
| N-0 | 10 Simulatoren laufen; Bridge 1 mit Tunnel, Bridges 2 und 3 ohne |
| N-1 vor dem Neustart | 2 Befehle an Team 1 → Rückmeldungen `ON, OFF` |
| N-2 (V-AP9-7a) | Broker 5 s beendet, neue Instanz; alle 14 Clients wieder verbunden (≤ 0,1 s nach Portöffnung) |
| N-3 (V-AP9-7b) | 10 s Beobachtung ohne Befehle: **keine** Rückmeldung bei Team 1, 2 oder 3, also keine Ausführung durch die Wiederverbindung |
| N-4 | 2 neue Befehle nach der Wiederverbindung → Rückmeldungen `ON, OFF` nur bei Team 1; Zählerstand Bridge 1 beim Stopp: eingegangen 4, angenommen 4, ausgefuehrt 4 (jeder Befehl genau einmal); im Log vor dem Stopp **kein** «KNX getrennt» (Tunnel blieb während des Broker-Neustarts bestehen), genau 1× «MQTT getrennt», 2× «MQTT verbunden». Bild `AP9_5_nach_brokerneustart_team1` |
| N-5 | Bridge 1 Exit-Code 0; xknx-Verbindungstest danach verbunden (11 ms) |
| N-6 | Bridges 2 und 3 Exit-Code 0, Simulatoren gestoppt |

**Lauf 7 – «Nicht im Team-Mapping» mit echter KNX-Rückmeldung** (V-AP9-3):

Aufbau:
- Bridge 2 mit Tunnel und vollständigem V3-Mapping Team 2.
- Das Team-Mapping von Team 2 in der **Dozenten-Datenbank** ist eine Kopie ohne beide Flurlicht-Zuordnungen
  (`mapping_team2_ohne_flur.json`).
- Bridges 1 und 3 ohne Tunnel.

| Prüfpunkt | Ergebnis |
|---|---|
| M-0 | 10 Simulatoren laufen |
| M-1 | 4 Befehle an Team 2 → Rückmeldungen Flur `ON, OFF` und Büro `ON, OFF` nur unter `team2`; bei Teams 1 und 3 keine Statusmeldung. Anzeige: bei Team 2 Abschnitt «Nicht im Team-Mapping (1)» mit `Licht/Flur/SCHALTEN`, `OFF`, «live», Grund «nicht im Team-Mapping»; bei Teams 1 und 3 kein solcher Abschnitt (Bilder `AP9_5_abweichung_team1/2/3`) |
| M-2 | Zählerstand Bridge 2: eingegangen 4, ausgefuehrt 4, Exit-Code 0 |
| M-3 | xknx-Verbindungstest nach dem Stopp: verbunden (11 ms) |
| M-4 | Bridges 1 und 3 Exit-Code 0, Simulatoren gestoppt |

Bereinigung der Läufe 5–7:
- retained Topics geleert und nachgeprüft (16 / 14 / 15, Rest jeweils 0);
- Port 1883 frei, Prüfsummen unverändert, keine Restprozesse;
- KNX Virtual lauscht weiter auf UDP 3671.

## 5. AP9-6 Regression und GUI-Selbsttest [Offline]

Aus dem Projektordner, venv-Python 3.14, `-B -W error::DeprecationWarning`, Befehle nach `tests/LIESMICH.md` 3.1:

| Bereich | Lauf 1 | Lauf 2 | Vergleich AP8 |
|---|---|---|---|
| Grundlagen | 312 OK (7,4 s) | 312 OK (7,5 s) | 312 |
| Bridge | 539 OK (54,5 s) | 539 OK (54,4 s) | 539 |
| Bridge-GUI | 146 OK (8,4 s) | 146 OK (8,4 s) | 146 |
| Dozenten | 302 OK (116,0 s) | 302 OK (116,0 s) | 296 + 6 neue (A1–A6) |
| Simulator (`test_[pst]*.py`) | 36 OK (17,2 s) | 36 OK (17,1 s) | 36 |
| **Summe** | **1335** | **1335** | |

Weitere Ergebnisse:
- **GUI-Selbsttest** `tests/dozent/gui_selbsttest.py` (echtes Fenster): Lauf 1 103/103 (79,1 s), Lauf 2 103/103
  (77,6 s). Der einzige «Traceback» in der Ausgabe ist der beabsichtigte Fall G12.
- **`pip check`:** «No broken requirements found.»
- **Bestehende Tests:** unverändert (`git diff -- tests` leer).

## 6. Abnahmekriterien V-AP9-1 bis V-AP9-12

| Nr. | Kurzfassung | Art | Ergebnis | Beleg |
|---|---|---|---|---|
| V-AP9-1 | 3 getrennte Bridge-Prozesse + 10 Simulatoren + Dozenten-Anwendung am Broker | Integration | **erfüllt** | 4.3; Lauf 4 |
| V-AP9-2 | Befehl an `team<n>` erreicht nur Bridge n; Abos nur unter eigenem Präfix | Integration (+ Real) | **erfüllt** | 4.3; Lauf 4; zusätzlich real Läufe 5–7 (Rückmeldungen und Ablehnungen nur beim eigenen Team) |
| V-AP9-3 | Zustände, Bridge-Status und «Nicht im Team-Mapping» nur beim zuständigen Team | Offline + Integration + Real | **erfüllt** | 4.2 A1–A6; Lauf 4 (Status); Lauf 5 (Phase A: `0/0/2` bei Team 1 `ON`, bei Team 2 «kein Wert»); Lauf 7 (M-1) |
| V-AP9-4 | Übersicht aller Bridges gleichzeitig, ohne Bridge «unbekannt» | Integration | **erfüllt** | 4.3; Läufe 4–7 (Ereignis `zustaende_uebersicht`) |
| V-AP9-5 | Stopp, Neustart, harter Abbruch wirken nur auf das eigene Team | Integration | **erfüllt** | 4.4 (5a, 5a', 5b, 5c) |
| V-AP9-6 | Fehler eines Teams ohne Wirkung auf andere | Integration | **erfüllt** | 4.4 |
| V-AP9-7 | Broker-Neustart: Wiederverbindung ohne Eingriff; keine Wiederholung von Steuerbefehlen; retained `…/set` verworfen | Integration + Real | **erfüllt** | 4.4 (7a–7c); 4.5 Lauf 6 (N-2 bis N-4, mit KNX) |
| V-AP9-8 | Sequenzieller KNX-Test mit dokumentiertem Tunnelwechsel | Real | **erfüllt mit Einschränkung**: Teilaussage «genau ein Telegramm je Befehl» nur eingeschränkt (indirekt) nachgewiesen | 4.5 Lauf 5 (W1–W8, K-1 bis K-5); Aufschlüsselung in 6.1 |
| V-AP9-9 | P8-Messung mit echtem Broker, Vergleich mit AP4 | Integration | **erfüllt** (Messung vollständig; Befund CPU) | 4.3 |
| V-AP9-10 | Regression 2× grün, GUI-Selbsttest vollständig, bestehende Tests unverändert | automatisiert | **erfüllt** | Kapitel 5 |
| V-AP9-11 | Nachweisgrenzen ausdrücklich ausgewiesen; Offline-Nachweise gekennzeichnet | Dokumentation | **erfüllt** | Kapitel 9; Kennzeichnung in Kapitel 4 und 6 |
| V-AP9-12 | Bereinigung nach jedem Lauf wie G9 | Integration / Real | **erfüllt** | 4.1, 4.4, 4.5; Kapitel 11. Einschränkung: `git status` hat das Werkzeug nicht je Lauf geprüft. Die Läufe schrieben nur in den Arbeitsordner; der `git status` am Ende zeigt nur die AP9-Ergebnisse (Kapitel 11) |

### 6.1 Aufschlüsselung V-AP9-8

Teilaussagen nach der Präzisierung im Konzept, Kapitel 6:

| Teilaussage | Ergebnis | Beleg |
|---|---|---|
| Phase A (Team 1) und Phase B (Team 2) nacheinander nach Konzept 3.2 | erfüllt | 4.5 Lauf 5 |
| Tunnelwechsel mit Zeitpunkten, Exit-Codes und Log-Ausschnitten protokolliert (W1–W8) | erfüllt | 4.5 Tabelle Lauf 5; `lauf5/ablauf.jsonl` (Ereignisse `wechsel`), `lauf5/teams/team*/bridge.log` |
| Tunnel-Sperre: 0 unzulässige Starts, jeder Versuch verweigert | erfüllt | K-1: ein absichtlicher Versuch (Team 4), verweigert, kein Prozess |
| Je Befehl **genau ein Telegramm auf der richtigen Gruppenadresse** | **eingeschränkt nachgewiesen (indirekt)** | siehe unten |
| Rückmeldungen nur unter dem eigenen Präfix | erfüllt | Beobachter auf `B-TGA-23-T-a/#`: Phase A nur `team1`, Phase B nur `team2` |
| Bridge 3 und die gerade tunnellose Bridge erhalten kein Telegramm und führen nichts aus | erfüllt | Zählerstand beim Stopp: Bridge 3 eingegangen 0, ausgefuehrt 0; Bridge 2 in Phase A eingegangen 1, abgelehnt 1, ausgefuehrt 0; Bridge 1 in Phase B eingegangen 1, abgelehnt 1, ausgefuehrt 0 |
| Anzeige im Reiter «Zustände» für beide Teams korrekt gekennzeichnet | erfüllt | Bilder `AP9_5_phaseA_*`, `AP9_5_phaseB_*`, `AP9_5_nachW8_*` |
| Zu keinem Zeitpunkt zwei Tunnel | erfüllt | Tunnel-Sperre; W2 und W4 vor W5; K-5 |

**Was für «genau ein Telegramm je Befehl» tatsächlich belegt ist:**
- Zählerstand des Sendewerks: `ausgefuehrt` = `eingegangen` (Phase A 3 = 3, Phase B 4 = 4), `sendefehler` 0. Das
  Sendewerk zählt einen Befehl als ausgeführt, wenn es ihn an die KNX-Schnittstelle übergeben hat.
- Je Befehl genau eine Rückmeldung auf der im Mapping zugeordneten Status-Gruppenadresse, mit dem erwarteten Wert:
  Phase A `ON, OFF, ON`; Phase B Büro `ON, OFF`, Flur `ON, OFF`. Daraus folgt, dass der zugeordnete Aktor in KNX
  Virtual je Befehl einmal geschaltet hat.

**Was nicht belegt ist:**
- Der Busverkehr selbst wurde nicht mitgeschnitten; es gab keinen Busmonitor.
- `bridge.log` führt auf INFO-Stufe keine Gruppenadresse je gesendetem Telegramm.
- Damit ist weder direkt belegt, dass je Befehl genau **ein** Schreibtelegramm gesendet wurde, noch dass **keine**
  zusätzlichen Telegramme auf anderen Gruppenadressen entstanden.
- Die Zuordnung Befehl → Gruppenadresse ist nur [Offline] geprüft (Mapping-Engine, `test_ap7_7_mehrteam.py`,
  `test_testprofil_kette.py`). Mit KNX Virtual ist sie nur über den Schaltzustand des Aktors bestätigt.

Ein direkter Nachweis bräuchte einen Busmonitor auf der KNX-Virtual-Seite, etwa einen zweiten Tunnel. Er ist
deshalb wegen G1 nicht ohne Weiteres möglich und wurde nicht durchgeführt.

## 7. Fehler während der Umsetzung und Behandlung

Kein Fehler in `src/` oder einem anderen geschützten Bereich, also keine Übergabe an AP11 nötig.

| Nr. | Fehler | Ort | Behandlung |
|---|---|---|---|
| F-W0 | `CTRL_BREAK` liess sich aus der konsolenlosen Testumgebung nicht zustellen; `AllocConsole` schlug fehl | Werkzeug (vor Lauf 1) | Hülle `huelle.py` je Bridge, mit eigener verborgener Konsole und Prozessgruppe |
| F-W0b | Zeichen «·» in der UIA-Ausgabe verstümmelt | `uia9.ps1` (Lauf 1) | Ausgabe auf UTF-8 gestellt; Lauf 1 nur kosmetisch betroffen |
| F-W0c | `bridge.log` sammelt alle Starts eines Teams; Prüfungen lasen frühere Einträge mit | Werkzeug (vor Lauf 1) | Auswertung ab Log-Position beim Start der jeweiligen Instanz |
| F-W1 | Lauf 2: V-AP9-2 «NICHT bestanden». Die Bridge fasst gleichartige Meldungen je Sekunde zusammen («Zusammenfassung der letzten Sekunde: N Befehle abgelehnt»); das Werkzeug zählte nur Einzelzeilen. Laut Zählerstand (eingegangen 2, abgelehnt 2) arbeitete die Bridge richtig | Werkzeug | Zusammenfassungszeilen mitgezählt; Befehle im Abstand von 1,5 s; zusätzlicher Abgleich mit dem Zählerstand beim Stopp |
| F-W2 | Lauf 2: Wiederverbindungszeiten von −0,7 s wegen der 1-s-Auflösung des Broker-Logs | Werkzeug | Abfrage alle 0,1 s ab Portöffnung |
| F-W3 | Lauf 3: V-AP9-5a' «NICHT bestanden». Das UIA-Auslesen lieferte einmal 0 Einträge (bekannte Unzuverlässigkeit AP8 B4); die Aufnahme zeigte Team 4 statt Team 2 | Werkzeug | Bis zu 3 Leseversuche, wenn die Liste leer ist; Team 2 vor der Aufnahme ausgewählt. Lauf 4 bestanden |
| F-T1 | `test_ap9_gesamt.py` A1: Fehler beim Entpacken der Tupel (Telegramme haben 3 Felder) | neue Testdatei | Test korrigiert |
| F-T2 | `test_ap9_gesamt.py` A6: falsche Erwartung. Ein Live-Wert nach retained `online` gilt laut AP8-Regel 4 als bestätigt | neue Testdatei | Erwartung an das Konzept angepasst; das Programmverhalten ist richtig |

Die Läufe 2 und 3 sind **ungültig** und zählen für kein Kriterium. Ihre Konsolenausgaben sind als Beleg archiviert.

## 8. Beobachtungen (keine Fehler)

| Nr. | Beobachtung | Einordnung |
|---|---|---|
| B-1 | Im Reiter «Simulatoren» bleibt der Zustand bis etwa 20 s nach dem Start «startet …», obwohl der Simulator laut Broker längst `online` ist (Bild `AP9_3_simulatoren_laufen`) | bekannter offener Punkt **OA-3** (nicht freigegeben); keine Änderung in AP9 |
| B-2 | Das Leeren eines retained `…/set` mit leerer Nachricht (Bereinigung V-AP9-7c) erzeugt in `bridge.log` eine Warnung «Wert '' abgelehnt – DPT 1.001» | harmlos; die Bridge prüft korrekt; nur Bereinigung des Werkzeugs |
| B-3 | Wiederholte Ablehnungen fasst `bridge.log` je Sekunde zusammen. Die Zusammenfassung erscheint erst beim nächsten Ereignis oder beim Beenden | gewolltes Verhalten; für Auswertungen den Zählerstand beim Beenden verwenden |
| B-4 | Nach einem Broker-Neustart zeigt die Anwendung die Bridge als «online (gespeicherte Meldung)», weil der Monitor neu abonniert und die erneut veröffentlichte Online-Meldung retained erhält. Ein danach live empfangener Wert gilt als bestätigt | wie AP8 B2 und AP8-Regel 4 |
| B-5 | Lauf 5 nach W8: Team 1 zeigt für `0/0/2` noch `ON` aus Phase A mit «seit Bridge-Start nicht bestätigt». Real war die Lampe durch Team 2 in Phase B bereits `OFF` (dieselbe GA in demselben KNX Virtual) | belegt, dass die Kennzeichnung nötig ist und richtig wirkt; zugleich eine Folge der gemeinsamen Bus-Grenze (F1) |
| B-6 | Die Verbindung von Windows-Clients zu einem geschlossenen localhost-Port wird etwa 2 s lang wiederholt. Deshalb waren nach dem Broker-Neustart alle 14 Clients bei der ersten Abfrage (≤ 0,1 s) verbunden | Messgrenze: Die Zeiten sagen nichts über die Reconnect-Intervalle der Komponenten aus |
| B-7 | OP-7 (Umlaute auf der Windows-Konsole): In den AP9-Ausgaben der Bridges keine verstümmelten Umlaute; im Werkzeugprotokoll erscheint «Einträge» aus der UIA-Ausgabe als «EintrÃ¤ge» (Dekodierung im Werkzeug) | nur Werkzeug; OP-7 bleibt bei AP11 |

## 9. Nachweisgrenzen (verbindlich, Konzept 3.3 und 9.2)

1. **Kein gleichzeitiger KNX-Mehrteambetrieb (G1):**
   - Zwei gleichzeitige KNX-Tunnel wurden weder versucht noch betrieben.
   - Der KNX-Teil ist nur **sequenziell** nachgewiesen, mit je einem Tunnel (Läufe 5–7).
   - Die Tunnel-Sperre hat den einzigen unzulässigen Startversuch (K-1, absichtlich) verweigert.
2. **Bus-Grenze:** Dieselbe KNX-Rückmeldung gleichzeitig bei zwei Teams ist nur [Offline] nachgewiesen (AP7.7 T3,
   AP9 A1). B-5 zeigt die Folge der gemeinsamen Gruppenadresse sequenziell. Ein Gleichzeitigkeitsnachweis ist das
   nicht.
3. **E1 nicht verifiziert:** Der Mehr-PC-Betrieb mit je eigenem KNX Virtual bleibt eine Annahme. AP9 belegt:
   - den MQTT-seitigen Mehrteambetrieb getrennter Bridge-Prozesse an einem Broker;
   - den KNX-Betrieb einer Bridge zur Zeit.
4. **Ein PC:** Alle Komponenten liefen auf demselben Rechner mit lokalem Broker. Netzlaufzeiten und Netzunterbrüche
   zwischen PCs sind nicht geprüft.
5. **Teams ohne Tunnel:** Befunde zu Teams ohne Tunnel belegen nur den MQTT-Teil (Annahme, Abweisung, Status), keine
   KNX-Ausführung.
6. **Offline-Tests:** `test_ap9_gesamt.py` (A1–A6) arbeitet mit Nachbildungen. Er ist kein Nachweis des echten
   Bridge- oder KNX-Mehrteambetriebs. Hilfsnachrichten wurden nicht verwendet. Der retained `…/set` in V-AP9-7c ist
   als Stimulus gekennzeichnet und ein echter Befehl an eine echte Bridge.
7. **P8:** Einzelmessung auf dem Entwicklungsrechner, ohne Grenzwerte. Die CPU-Abweichung zu AP4 ist nicht
   erklärt.
8. **Tunnelfreigabe:** Ob KNX Virtual einen beendeten Tunnel intern freigibt, ist nicht direkt beobachtbar. Belegt
   sind:
   - das reguläre Ende jeder Bridge (Exit-Code 0, «KNX getrennt.»);
   - die anschliessend erfolgreiche Verbindung der nächsten Bridge bzw. des Verbindungstests.
9. **Telegramme:** «Genau ein Telegramm je Befehl auf der richtigen Gruppenadresse» ist nur **eingeschränkt
   (indirekt)** nachgewiesen, über Zählerstand und Rückmeldung (V-AP9-8, Kapitel 6.1). Es ist **kein**
   Busmonitor-Nachweis.

## 10. Offene Punkte

**Wartet auf manuelle Durchführung:** keine. Alle Prüfungen von AP9 liessen sich automatisiert durchführen.

| Punkt | Stand nach AP9 | Zuordnung |
|---|---|---|
| OP-2 / G1, OP-9a | zwei Tunnel auf einem KNX Virtual | nicht nachweisbar (G1) |
| F1, OP-9b | gleichzeitige Rückmeldung an zwei Teams | nicht nachweisbar real; [Offline] T3/A1 bleibt Ersatz |
| OP-9c / E1 | Mehr-PC-Betrieb | nicht nachweisbar mit der vorhandenen Umgebung (E-AP9-4). AP9 belegt den MQTT-Teil getrennter Prozesse |
| OP-9d | reiner Netzunterbruch bei weiterlaufendem KNX Virtual | offen (E-AP9-7, nicht freigegeben) |
| OP-3, OP-4, OP-5, 10.5 | wie AP7.7 | offen (E-AP9-7) |
| OP-6, OP-7 | Docstring `common/einzelinstanz.py`; Konsolen-Umlaute | Übergabe AP11 |
| 10.6 | veralteter Satz in AP7.7 | Übergabe AP12 |
| OA-3 | Simulatorstatus «startet …» bis 20 s (B-1) | offen, nicht freigegeben |
| Befund P8-CPU | CPU deutlich unter AP4 | dem Auftraggeber gemeldet; keine Massnahme ohne Freigabe |
| `tests/LIESMICH.md`, README, `CLAUDE.md` | AP9-Status, neue Testdatei, Einschränkungen G1, offene AP7.7-Punkte | nachgeführt; Teil des AP9-Commits nach Freigabe |

## 11. Integrität, Restprozesse, Arbeitsstand

Stand nach dem letzten Lauf und der Archivierung (08.12.2026, etwa 21:10):

| Prüfung | Ergebnis |
|---|---|
| ETS-Datei `config/test/KNX Virtual Schalter.knxproj` | SHA-256 `f24b546c…c1b4b2`, unverändert |
| `bewertung/` (Sammelprüfsumme) | `c27a9b1d…de961`, unverändert; nicht gelesen, nicht verändert, nicht versioniert |
| `original/` (4 Dateien) | Prüfsummen unverändert (vom Werkzeug vor und nach jedem Lauf geprüft) |
| `git diff -- src original config tests` | leer |
| Restprozesse | keine `python.exe`, keine `mosquitto.exe` |
| Ports | TCP 1883 frei; UDP 3699 frei; KNX Virtual lauscht weiter auf UDP 3671 |
| Testdaten | alle Teamordner, Test-Datenbanken und Logs nur im temporären Arbeitsordner (ausserhalb OneDrive); retained Topics nach jedem Lauf geleert und nachgeprüft; Broker-Instanzen ohne Persistenz beendet |

`git status` (neu bzw. geändert durch AP9):
- `M .gitattributes` (+1 Regel, Kapitel 2)
- `M CLAUDE.md`, `M README.md`, `M tests/LIESMICH.md` (Dokumentationsnachführung)
- `?? docs/arbeitspakete/AP9_konzept_gesamttest.md`
- `?? docs/arbeitspakete/AP9_gesamttest.md`
- `?? docs/arbeitspakete/nachweise/AP9/`
- `?? tests/dozent/test_ap9_gesamt.py`

`?? bewertung/` war schon vorher vorhanden und gehört nicht zu AP9.

## 12. Aufwand

| | AT |
|---|---:|
| Planungsbasis (E-AP9-6) | 2,15 |
| Plan AP2.1 | 1,50 |
| Ist-Aufwand | **noch nicht erfasst** |

Mehraufwand gegenüber dem Konzept:
- die Ergänzungsläufe 6 und 7;
- zwei ungültige Läufe wegen Werkzeugfehlern (Kapitel 7).

## 13. Erstellte und geänderte Dateien

| Datei | Art |
|---|---|
| `docs/arbeitspakete/AP9_konzept_gesamttest.md` | neu (AP9-0; Statuszeile nach der Freigabe nachgeführt) |
| `docs/arbeitspakete/AP9_gesamttest.md` | neu (dieses Protokoll) |
| `docs/arbeitspakete/nachweise/AP9/` | neu: 169 archivierte Dateien, `LIESMICH.md`, `BILDER.md`, `SHA256SUMS.txt` |
| `tests/dozent/test_ap9_gesamt.py` | neu (AP9-2) |
| `.gitattributes` | +1 Regel für `nachweise/AP9/` |
| `README.md`, `CLAUDE.md`, `tests/LIESMICH.md` | Nachführung AP9-Status, Testdatei, G1-Einschränkungen, offene AP7.7-Punkte |

## 14. Abschluss (Nachtrag 09.12.2026)

| Punkt | Stand |
|---|---|
| Freigabe | «AP9 – Commit und Push freigegeben» (08.12.2026): Abschlusscommit und regulärer Push ausdrücklich freigegeben; AP9 gilt nach erfolgreichem Push als abgeschlossen |
| Commit | `051a377` «test: AP9 Mehrteam-Gesamttest abschliessen»; ausschliesslich die acht freigegebenen Pfade (179 Dateien) |
| Push | `9b49d9f..051a377 main -> main` (Fast-Forward); danach `HEAD` = `origin/main` |
| Integrität nach dem Push | ETS-Datei, `original/` und `bewertung/` unverändert; Prüfsummen der AP9-Nachweise bestätigt |
| Abnahmekriterien | unverändert gemäss Kapitel 6: V-AP9-1 bis -7 und -9 bis -12 erfüllt; V-AP9-8 **erfüllt mit Einschränkung** (kein Busmonitor-Nachweis, Kapitel 6.1) |
| Bleibende Einschränkungen | Nachweisgrenzen Kapitel 9 (G1, E1, ein PC); offene Punkte Kapitel 10 mit Übergaben OP-6/OP-7 an AP11 und AP7.7 Kapitel 10.6 an AP12 |
| Ist-Aufwand | **noch nicht erfasst** (Kapitel 12) |

Die Aussagen «Nichts committet oder gepusht» und «nach Freigabe» in Kapitel 2, 10 und 11 beschreiben den Stand der
Abschlussvorlage vom 08.12.2026 und sind durch diesen Nachtrag überholt.

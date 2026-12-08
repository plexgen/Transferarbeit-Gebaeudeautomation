# AP9 – Konzept: Integrationstest und Gesamttest mit mehreren Teams

| | |
|---|---|
| **Datum** | 08.12.2026 |
| **Status** | Freigegeben (08.12.2026, «AP9 – Konzept freigegeben, Umsetzung autonom durchführen»): V-AP9-1 bis V-AP9-12 verbindlich, [O]-Entscheide und E-AP9-7 entschieden (siehe [AP9_gesamttest.md](AP9_gesamttest.md), Kapitel 2). Umsetzung AP9-1 bis AP9-7 durchgeführt; Ergebnis im Protokoll. Der Text unten ist der Stand der 1. Fassung |
| **Ausgangsstand** | `main` = `origin/main` = `9b49d9f` (nach AP8 und Statusbereinigung) |
| **Auftrag** | «AP9 – Bestandsaufnahme, Restumfang und Umsetzungskonzept vorbereiten» und «AP9 – Rückmeldungen zum Planungsbericht einarbeiten und Konzept erstellen» (08.12.2026) |
| **Grundlagen** | Zeitplan [AP2.1_architektur.md](AP2.1_architektur.md) (AP9, Muss); [AP7_7_mehrteambetrieb.md](AP7_7_mehrteambetrieb.md) (G1, OP-1 bis OP-9, Kapitel 10); [AP8_konzept_aktorzustaende.md](AP8_konzept_aktorzustaende.md) (D-8); [AP8_aktorzustaende.md](AP8_aktorzustaende.md); [AP4_simulator.md](AP4_simulator.md) (P8); [gesamtarchitektur.md](../architektur/gesamtarchitektur.md); [entscheidungsprotokoll.md](../architektur/entscheidungsprotokoll.md) (E1, P8) |

**Kennzeichnung:**
- **[E]** vom Auftraggeber entschieden (08.12.2026).
- **[V]** Vorschlag zur Freigabe; das gilt für **alle** Abnahmekriterien in Kapitel 6.
- **[O]** technische Einzelentscheidung, braucht eine Freigabe.

**Nachweisarten:**
- **[Offline]** automatisierter Test ohne Netz, mit Nachbildungen.
- **[Integration]** echte Prozesse am echten lokalen Broker, ohne KNX.
- **[Real]** echte Prozesse mit echtem Broker und KNX Virtual.
- **[Hilfsnachricht]** von einem Testwerkzeug veröffentlichte MQTT-Nachricht. Sie gilt **nie** als Nachweis des Bridge- oder KNX-Mehrteambetriebs.

## 1. Ausgangslage und Quellen

### 1.1 Auftrag laut Plan

AP2.1 beschreibt AP9 als «Integrationstests Simulator ↔ MQTT ↔ Bridge ↔ KNX, Gesamttest mit mehreren Teams».
- Kategorie: Muss.
- Plan: **1,50 AT** (1,00 AT Gesamttest, 0,50 AT Integrationstests).

Weitere Aufträge an AP9 aus früheren Paketen:

| Quelle | Auftrag an AP9 |
|---|---|
| AP4, offener Punkt 3; Entscheidungsprotokoll P8 | Speicher- und CPU-Bedarf von 10 Simulatoren «mit echtem Broker im Gesamttest (AP9) bestätigen» |
| AP7.6, Kapitel 1 | «Simulator ↔ Bridge und Gesamttest (AP9)» ausserhalb von AP7.6 |
| AP8-Konzept D-8; AP8-Protokoll Kapitel 9 | gleichzeitige Bridges mehrerer Teams sind Teil von AP9; Einschränkung G1 beachten |
| AP7.7, Kapitel 7 und 10 | offene Nachweisfälle OP-9 (Zuordnung in Kapitel 7 dieses Konzepts) |

`docs/anforderungen/` enthält keine AP9-Abnahmekriterien. Die Kriterien in Kapitel 6 sind deshalb neue Vorschläge.

### 1.2 Übernommene Entscheide [E]

| Nr. | Entscheid (08.12.2026) |
|---|---|
| E-AP9-1 | «Simulator ↔ Bridge» bedeutet **Koexistenz** beider Komponenten am gemeinsamen MQTT-Broker. Es wird keine direkte Verbindung zwischen Simulator und Bridge behauptet (Gesamtarchitektur Kapitel 2: «keine direkte Verbindung») |
| E-AP9-2 | Gesamtlauf mit **drei gleichzeitig laufenden, getrennten Bridge-Prozessen**: Team 1 mit KNX-Verbindung, Teams 2 und 3 MQTT-seitig ohne KNX-Tunnel |
| E-AP9-3 | Testwerkzeug im Scratchpad (nicht versioniert); Nachweise unter `docs/arbeitspakete/nachweise/AP9/` |
| E-AP9-4 | Ein zweiter PC wird nicht vorausgesetzt. E1 («ein KNX Virtual je Team-PC») bleibt ohne entsprechenden Realtest eine **dokumentierte, nicht verifizierte Annahme** |
| E-AP9-5 | Eine neue, eigenständige Offline-Testdatei ist zulässig. Bestehende Tests bleiben unverändert |
| E-AP9-6 | Planungsbasis ist der vollständige Umfang mit **2,15 AT**; die Abweichung vom Plan (1,50 AT) ist in Kapitel 8 dokumentiert |
| E-AP9-8 | Fehler in geschützten Bereichen werden in AP9 nur dokumentiert und an AP11 übergeben |

**Nicht entschieden:** E-AP9-7 aus dem Planungsbericht (OP-3, OP-4, OP-5 und reiner Netzunterbruch ausserhalb von AP9). Die Zuordnung in Kapitel 7 ist dafür nur ein **Vorschlag [V]**.

### 1.3 Arbeitsgrenzen

Für die ganze Umsetzung von AP9 gilt:

- **Nicht ändern:**
  - `bewertung/`, `original/`, die ETS-Datei `config/test/KNX Virtual Schalter.knxproj`;
  - `src/simulator/`, `src/bridge/`, `src/common/`, `src/dozent/mappings.py`;
  - `config/` und das Datenbankschema;
  - bestehende Tests.
- Keine neuen Pakete.
- Teamordner der Bridges, Test-Datenbank und Logs liegen **ausserhalb von OneDrive** im temporären Arbeitsordner. Die Bridge lehnt Teamordner in OneDrive ab.
- Testmaterial aus `config/test/` wird nur gelesen; Kopien entstehen im temporären Arbeitsordner.
- Broker: ausschliesslich eine lokale Mosquitto-Testinstanz auf `127.0.0.1:1883`. Nie `test.mosquitto.org`.
- Python immer mit `-B` aus der Projekt-venv.

## 2. Ist-Zustand und Restumfang

### 2.1 Ist-Zustand

Kategorien:
1. umgesetzt und ausreichend getestet;
2. umgesetzt, aber nicht ausreichend getestet;
3. nicht umgesetzt oder nicht getestet;
4. unklar bzw. aus den Quellen nicht belegbar.

| Nr. | Punkt | Kat. | Beleg / Grund |
|---|---|---|---|
| I-1 | Topic- und Präfixtrennung `<basis>/team<n>/…`, Abos nur unter eigenem Präfix | 1 | `tests/grundlagen/test_topics.py`; T2 [Offline] in `tests/bridge/test_ap7_7_mehrteam.py`; T2 [Real] AP7.7 Lauf 5 |
| I-2 | Client-IDs und Last Will je Team (Bridge, Simulator, Dozenten-Anwendung) | 1 | T5 [Offline]; AP5.3/S5; AP7.7 T5, T6 [Real] |
| I-3 | Einzelinstanz je Teamordner, verschiedene Teamordner parallel | 2 | [Offline] auch mit echten Prozessen (`test_ap7_7_einzelinstanz.py`); [Real] nur der Zweitstart T6, nie mehrere Bridge-Prozesse am echten Broker |
| I-4 | Mehrere Bridges gleichzeitig, MQTT-seitig | 2 | AP7.7 Lauf 5 [Real], aber beide Bridges **in einem Prozess** des Testwerkzeugs (gemischtes `bridge.log`, AP7.7 Kapitel 6.5) |
| I-5 | Zwei Bridges gleichzeitig mit je einem KNX-Tunnel | 2 [Offline] / [Real] nicht bestanden | Fake-Bus in `test_ap7_7_mehrteam.py`; G1 |
| I-6 | Dieselbe KNX-Rückmeldung gleichzeitig an zwei Teams (Bus-Grenze, F1) | 2 | nur [Offline] T3; mit einem Tunnel real grundsätzlich nicht prüfbar |
| I-7 | 10 Simulatoren parallel (Start, Stopp, Job Object) | 1 | AP5.2 K-S3 (10 Stopps in 0,027 s); GUI-Abnahme G13 mit 3 Teams |
| I-8 | P8 mit echtem Broker | 3 | AP4 hat mit nachgebildetem MQTT gemessen; an AP9 übergeben |
| I-9 | Zustände je Team getrennt im Reiter «Zustände» | 2 | Z10, Z11a [Offline] mit nachgebildetem Client; [Real] nur Team 1 mit Bridge, Team 2 nur mit [Hilfsnachricht] (AP8 R9) |
| I-10 | Bridge-Status mehrerer Teams gleichzeitig in der Übersicht | 2 | [Offline] Z7, Z11a; [Real] nie mehr als eine Bridge |
| I-11 | Start, Stopp, Wiederverbindung einer Bridge, während andere laufen | 3 | Einzelbridge [Real] (AP8 R6/R7, AP7.7 T5); mit laufenden Nachbar-Bridges nicht getestet |
| I-12 | Isolation beim Ausfall eines Teams | 2 / 3 | [Offline] P-B1; [Real] mit getrennten Prozessen nicht getestet |
| I-13 | Broker-Neustart mit allen Komponenten gleichzeitig | 3 | nur mit einer Bridge (AP8 R5, AP7.7 T5) |
| I-14 | Mehr-PC-Betrieb mit je eigenem KNX Virtual (E1) | 4 | AP7.7 Kapitel 10.4: Annahme, nicht verifiziert |
| I-15 | «Simulator ↔ Bridge» | entschieden | E-AP9-1: Koexistenz am Broker |
| I-16 | Monitor- und Zustandslast mit 10 Simulatoren und mehreren Bridges am echten Broker | 4 | Nebenläufigkeit nur [Offline] (Z11); kein realer Nachweis gefunden |
| I-17 | Reiner Netzunterbruch bei weiterlaufendem KNX Virtual | 3 | AP7.7 OP-9, Kapitel 10.5 |

Nur mit Nachbildungen oder Hilfsnachrichten geprüft:
- Z10, Z11, Z11a;
- alle Fälle in `test_ap7_7_mehrteam.py`;
- AP8 R9 ([Hilfsnachricht] für Team 2);
- AP7.7 Lauf 5 und 7 (echte Bridges, aber in einem Prozess).

### 2.2 Restumfang AP9

| Nr. | Restumfang | Bezug |
|---|---|---|
| R-1 | Drei **getrennte** Bridge-Prozesse, 10 Simulatoren und die Dozenten-Anwendung gleichzeitig am echten Broker | I-3, I-4, I-16, E-AP9-1, E-AP9-2 |
| R-2 | Zustandsanzeige und Bridge-Status mehrerer Teams aus echten Bridges statt aus Hilfsnachrichten | I-9, I-10 |
| R-3 | Lebenszyklus und Isolation einzelner Bridges im laufenden Mehrteambetrieb; Broker-Neustart | I-11, I-12, I-13 |
| R-4 | P8 mit echtem Broker messen und mit AP4 vergleichen | I-8 |
| R-5 | KNX-Teil für Team 1 und Team 2 **sequenziell** im laufenden Gesamtsystem | I-5 (Ersatz), I-6 (Grenze) |
| R-6 | Offline-Integrationstest Monitor + echte Bridges | I-9, I-10 (Lücke zwischen AP7.7- und AP8-Tests) |
| R-7 | Regression, Protokoll, Nachweise, ausgewiesene Nachweisgrenzen | – |

## 3. G1-Teststrategie

### 3.1 Verbindliche Regeln

1. **Nie zwei KNX-Tunnel gleichzeitig:** Zu keinem Zeitpunkt hat mehr als eine Bridge ein KNX-Ziel, auf dem KNX Virtual lauscht (`127.0.0.1:3671`) und das sie verwenden könnte.
2. Das Testwerkzeug setzt diese Regel technisch durch:
   - Es liest vor jedem Bridge-Start das KNX-Ziel aus dessen `bridge.json`.
   - Es verweigert den Start, wenn ein anderer laufender Bridge-Prozess ein KNX-Virtual-Ziel hat.
   - Es zählt jede Verweigerung und protokolliert sie.
3. Die Teams 2 und 3 laufen «ohne KNX-Tunnel»: Ihr KNX-Ziel ist ein lokaler UDP-Port, auf dem nichts lauscht. Der Port wird vor dem Lauf geprüft [O]; er darf nie `3671` sein. Die Bridge versucht dann weiter, KNX zu erreichen, und weist Befehle mit `abgelehnt_getrennt` ab, wie P-B1 in AP7.7.
4. Ob eine Bridge mit unerreichbarem KNX-Ziel als **eigener Prozess** stabil am Broker bleibt, wird in AP9-1 vor dem ersten Gesamtlauf geprüft. In AP7.7 lief dieser Fall nur im Werkzeugprozess. Würde der Fall eine Änderung in `src/bridge/` erfordern, hält AP9 an (E-AP9-8, Kapitel 9).
5. Fake-Nachrichten und Offline-Tests werden nie als Nachweis eines echten KNX-Mehrteambetriebs bezeichnet. Jede [Hilfsnachricht] wird im Protokoll mit Topic, Inhalt und Zweck aufgeführt.

### 3.2 Sequenzieller Tunnelwechsel Team 1 → Team 2

Ausgangslage (Phase A):
- Bridge 1 mit KNX-Ziel `127.0.0.1:3671`;
- Bridges 2 und 3 ohne KNX-Tunnel;
- Simulatoren und Dozenten-Anwendung laufen.

| Schritt | Handlung | Bedingung zum Weitergehen |
|---|---|---|
| W1 | Keine Befehle mehr an Team 1 senden; letzte Rückmeldung abwarten | keine offenen Befehle im Werkzeug |
| W2 | Bridge 1 regulär beenden (Signal `CTRL_BREAK`, laut `src/bridge/__main__.py` Exit-Code 0) | Prozess beendet, **Exit-Code 0**, im Log von Bridge 1 Beenden und Trennen der KNX-Verbindung ohne Fehler; Broker-Log: `offline` von Bridge 1 |
| W3 | Ruhezeit [O]: 5 s | – |
| W4 | Prüfen, dass kein Bridge-Prozess mehr ein KNX-Virtual-Ziel hat; keine Python-Prozesse von Bridge 1 übrig | Prüfung des Werkzeugs bestanden; sonst Abbruch |
| W5 | Bridge 2 regulär beenden (Exit-Code 0); KNX-Ziel ihrer `bridge.json` mit `--einrichten --ersetzen` auf `127.0.0.1:3671` setzen; Bridge 2 starten | Bridge 2 `online`; KNX verbunden laut Log |
| W6 | Bridge 1 mit KNX-Ziel «ohne Tunnel» wieder starten, damit Team 1 MQTT-seitig weiterläuft | Bridge 1 `online`; Befehle an Team 1 werden mit `abgelehnt_getrennt` abgewiesen |
| W7 | Tests Team 2 (Phase B) | – |
| W8 | Am Ende Bridge 2 regulär beenden (Exit-Code 0) | KNX Virtual nimmt danach weiterhin einen Tunnel an (Kontrolle mit einem kurzen Verbindungstest **ohne** Telegramm, nur wenn kein anderer Tunnel aktiv ist) [O] |

- **Nachweisgrenze:** Ob KNX Virtual den ersten Tunnel intern freigegeben hat, ist von aussen nicht direkt sichtbar. Belegt werden nur das reguläre Ende von Bridge 1 und die erfolgreiche Verbindung von Bridge 2.
- Dieser Ablauf entspricht dem real bestandenen P-B1 aus AP7.7 Lauf 7, jetzt aber mit getrennten Prozessen und im laufenden Gesamtsystem.
- Bridge 3 läuft während des ganzen Wechsels unverändert MQTT-seitig weiter. Sie belegt damit, dass der Wechsel die anderen Teams nicht stört.

### 3.3 Was real nachweisbar ist und was nicht

| Nachweisbar mit der vorhandenen Umgebung | Nicht nachweisbar (G1, E-AP9-4) |
|---|---|
| drei getrennte Bridge-Prozesse gleichzeitig am Broker | zwei gleichzeitige KNX-Tunnel auf demselben KNX Virtual |
| KNX-Betrieb je Team nacheinander mit einem Tunnel | dieselbe KNX-Rückmeldung gleichzeitig bei zwei Teams |
| gleichzeitige Zustandsanzeige mehrerer Teams, davon höchstens ein Team mit live bestätigten KNX-Werten | gleichzeitig live bestätigte KNX-Werte mehrerer Teams |
| Isolation, Lebenszyklus, Broker-Neustart mit mehreren Bridges | Mehr-PC-Betrieb mit je eigenem KNX Virtual (E1) |

- **Ersatznachweis Bus-Grenze:** Der Offline-Nachweis T3 aus AP7.7 bleibt der einzige Nachweis. Er wird im Protokoll als [Offline] ausgewiesen, nicht als realer Nachweis.
- **Zustandsanzeige Team 2:** Nach Phase B bleibt der Wert von Team 2 aus einem **echten** KNX-Telegramm sichtbar. Er ist korrekt gekennzeichnet («veraltet – Bridge nicht online» bzw. «seit Bridge-Start nicht bestätigt»). Das ist ein Nachweis der Kennzeichnung, **kein** Gleichzeitigkeitsnachweis.

## 4. Testaufbau und Testwerkzeug

### 4.1 Aufbau (ein PC)

| Komponente | Anzahl | Einstellung |
|---|---|---|
| Mosquitto (lokale Testinstanz) | 1 | `127.0.0.1:1883`, ohne Persistenz, mit Log |
| Dozenten-Anwendung | 1 | echte Anwendung, eigene Test-Datenbank im temporären Ordner (`LOCALAPPDATA` umgeleitet), Broker `127.0.0.1:1883`, Standard-Topic-Basis `B-TGA-23-T-a`, Teams 1–10 angelegt, Team-Mappings für Teams 1–3 |
| Simulatoren | 10 | über die Dozenten-Anwendung gestartet (Teams 1–10) |
| Bridges | 3 | je eigener Prozess `python -B -m bridge --team N --konfig <temporärer Ordner>`, Prozessgruppe für `CTRL_BREAK`; Teamordner mit `--einrichten` erzeugt |
| KNX Virtual | 1 | `127.0.0.1:3671`, ETS-Testprojekt (nur gelesen); Bedienung durch den Auftraggeber |

Mappings:
- Team 1 und Team 2: `config/test/mehrteam_v3_team1.json` bzw. `…_team2.json`, wie in AP7.7.
- Team 3: Kopie des V3-Mappings von Team 1 im temporären Ordner [O]. Team 3 hat nie einen Tunnel, daher spielt die Gruppenadresse keine Rolle. Die Topics liegen unter `team3`.

### 4.2 Testwerkzeug (Scratchpad, E-AP9-3)

Aufgaben:
- Vorprüfung:
  - Prüfsummen von ETS-Datei, `original/` und `bewertung/`;
  - `git status`;
  - Port 1883 frei;
  - keine fremden Bridge- oder Simulatorprozesse;
  - KNX Virtual lauscht auf UDP 3671.
- Mosquitto starten und beenden; Broker-Log sichern.
- Bridges als **getrennte Prozesse** starten, regulär beenden (`CTRL_BREAK`) und für Isolationsfälle hart beenden.
- Tunnel-Sperre nach Kapitel 3.1.
- Befehle aus einer Positivliste senden (Topics der Teams 1–3).
- Broker-Log, `bridge.log` je Team und Monitor-Zustand auswerten.
- Dozenten-Anwendung über UIA bedienen und Bildschirmaufnahmen machen, wie in AP8.
- P8-Messung (Kapitel 6, V-AP9-9).
- Bereinigung wie G9:
  - retained Topics leeren und nachprüfen;
  - alle Prozesse beenden; keine Restprozesse;
  - Port frei;
  - Prüfsummen unverändert.

Weitere Festlegungen:
- Das Werkzeug ist nicht versioniert. Weil das Scratchpad gelöscht werden kann, werden Rohdaten (Broker-Log, `bridge.log` je Team, Messwerte, Werkzeugprotokoll) und Bildschirmaufnahmen nach jedem gültigen Lauf nach `docs/arbeitspakete/nachweise/AP9/` übernommen. Für die Bilder gibt es eine `BILDER.md` mit SHA-256, wie in AP8.
- Persönliche Pfade werden in den Rohdaten vor der Übernahme durch Platzhalter ersetzt [O].

### 4.3 Offline-Integrationstest (E-AP9-5)

- Neue Datei [O]: `tests/dozent/test_ap9_gesamt.py`.
- Aufbau: echter `MqttMonitor` der Dozenten-Anwendung und zwei bis drei echte Bridges an einem gemeinsamen nachgebildeten Broker, nach dem Muster von `test_ap7_7_mehrteam.py`. Nur Import, keine Änderung an `src/`.
- Prüft:
  - Zustände und Bridge-Status je Team getrennt;
  - Übersicht aller Teams;
  - Stopp einer Bridge wirkt nur auf ihr Team.
- Nachweisart ausschliesslich [Offline].

## 5. Arbeitsschritte

Jeder Schritt ab AP9-1 braucht die Freigabe dieses Konzepts.

| Schritt | Ziel | Komponenten / Dateien | Voraussetzung | Tests | Erwartetes Ergebnis | Risiken / Rückfallebene | AT |
|---|---|---|---|---|---|---|---|
| **AP9-0** Konzept | dieses Dokument | `docs/arbeitspakete/AP9_konzept_gesamttest.md` | Auftrag 08.12.2026 | – | Konzept zur Freigabe | – | 0,20 |
| **AP9-1** Testwerkzeug | Werkzeug nach Kapitel 4.2; Trockenlauf ohne KNX | Scratchpad; temporäre Teamordner | Freigabe Konzept | [Integration] Trockenlauf: 3 Bridges ohne KNX-Tunnel, 2 Simulatoren | Bridge ohne KNX-Tunnel als eigener Prozess stabil; Tunnel-Sperre verweigert einen unzulässigen Start; Bereinigung vollständig | Codeänderung nötig → Halt (Kapitel 9) | 0,40 |
| **AP9-2** Offline-Integrationstest | Kapitel 4.3 | `tests/dozent/test_ap9_gesamt.py` (neu) | Freigabe Konzept | [Offline] | grün; bestehende Tests unverändert | Fehler in `src/` → nur dokumentieren, AP11 | 0,25 |
| **AP9-3** Gesamtlauf MQTT | R-1, R-2, R-4 | Werkzeug, Dozenten-Anwendung, 10 Simulatoren, 3 Bridges (Team 1 in diesem Schritt ebenfalls ohne Tunnel) | AP9-1 | [Integration] V-AP9-1 bis V-AP9-4, V-AP9-9 | alle Teams getrennt; Übersicht korrekt; P8 gemessen | Last zu hoch → Messwerte dokumentieren, an AP11 | 0,35 |
| **AP9-4** Lebenszyklus, Isolation, Broker-Neustart | R-3 | wie AP9-3 | AP9-3 | [Integration] V-AP9-5 bis V-AP9-7 | Nachbarteams ungestört; keine Wiederholung von Steuerbefehlen | – | 0,25 |
| **AP9-5** KNX sequenziell | R-5, Kapitel 3.2 | KNX Virtual (läuft); Bedienung durch den Auftraggeber | AP9-3; KNX Virtual nimmt Tunnel an | [Real] V-AP9-8 | je Befehl genau ein Telegramm, Rückmeldung nur beim eigenen Team, Tunnelwechsel lückenlos protokolliert | KNX Virtual blockiert → Lauf abbrechen, Neustart durch den Auftraggeber, Wiederholung | 0,30 |
| **AP9-6** Regression | V-AP9-10 | alle Testbereiche nach `tests/LIESMICH.md`, 2×; GUI-Selbsttest | AP9-2 bis AP9-5 | automatisiert | unverändert grün | – | 0,10 |
| **AP9-7** Protokoll | `AP9_gesamttest.md`, `nachweise/AP9/`, Nachweisgrenzen (V-AP9-11) | Dokumentation | AP9-6 | – | Abschlussvorlage | – | 0,30 |
| | **Summe** | | | | | | **2,15** |

## 6. Abnahmekriterien [V]

Alle Kriterien sind **AP9-Vorschläge** und gelten erst nach separater Freigabe dieses Konzepts.

| Nr. | Kriterium [V] | Art | Schritt |
|---|---|---|---|
| V-AP9-1 | Drei Bridges (Teams 1–3) laufen als **getrennte Prozesse** gleichzeitig mit 10 Simulatoren und der Dozenten-Anwendung am echten Broker. Alle drei melden `online`; das Broker-Log zeigt drei verschiedene Bridge-Client-IDs | Integration | AP9-3 |
| V-AP9-2 | Ein Befehl an `team<n>/…/set` erreicht nur die Bridge von Team n. Laut `bridge.log` erhöhen nur ihre Zähler; das Broker-Log zeigt Abos jeder Bridge nur unter dem eigenen Präfix | Integration | AP9-3 |
| V-AP9-3 | Teamdaten bleiben getrennt: Zustände, Bridge-Status und «Nicht im Team-Mapping» erscheinen in der Dozenten-Anwendung nur beim zuständigen Team | Integration; zusätzlich Offline (AP9-2) | AP9-2, AP9-3 |
| V-AP9-4 | Die Übersicht zeigt den Status aller laufenden Bridges gleichzeitig korrekt. Teams ohne Bridge erscheinen als «unbekannt» | Integration | AP9-3 |
| V-AP9-5 | Stopp, Neustart und harter Abbruch einer Bridge: `offline` bzw. Last Will nur bei diesem Team; die anderen Bridges bleiben verbunden; keine Wiederverbindung und kein Statuswechsel bei den anderen Teams | Integration | AP9-4 |
| V-AP9-6 | Fehler eines Teams (KNX nicht erreichbar, ungültige `bridge.json` mit Exit-Code 2, Absturz) beeinflussen die anderen Teams nicht | Integration | AP9-4 |
| V-AP9-7 | Broker-Neustart (ohne Persistenz) während des Gesamtlaufs: Siehe Präzisierung nach der Tabelle | Integration | AP9-4 |
| V-AP9-8 | Sequenzieller KNX-Test nach Kapitel 3.2 mit dokumentiertem Tunnelwechsel. Siehe Präzisierung nach der Tabelle | Realtest | AP9-5 |
| V-AP9-9 | P8-Messung mit echtem Broker. Siehe Präzisierung nach der Tabelle | Integration | AP9-3 |
| V-AP9-10 | Regression aller Bereiche zweimal grün, GUI-Selbsttest vollständig, bestehende Tests unverändert | automatisiert | AP9-6 |
| V-AP9-11 | Das Protokoll weist die Nachweisgrenzen aus Kapitel 3.3 und 9.2 ausdrücklich aus. [Hilfsnachrichten] und [Offline]-Nachweise sind als solche gekennzeichnet und nicht als Nachweis des echten KNX-Mehrteambetriebs bezeichnet | Dokumentation | AP9-7 |
| V-AP9-12 | Bereinigung nach jedem Lauf wie G9: keine Restprozesse, retained Topics leer und nachgeprüft, Port 1883 frei, Prüfsummen von ETS-Datei, `original/` und `bewertung/` unverändert, `git status` unverändert | Realtest / Integration | AP9-3 bis AP9-5 |

**Präzisierung V-AP9-7 (Broker-Neustart):**
- Alle Komponenten (3 Bridges, 10 Simulatoren, Monitor der Dozenten-Anwendung) verbinden sich ohne Eingriff wieder. Die Zeit bis zur Wiederverbindung wird je Komponente gemessen.
- Kern des Kriteriums: **keine unbeabsichtigte Wiederholung oder Wiedergabe von Steuerbefehlen.**
  - Jeder vor dem Unterbruch gesendete Befehl führt höchstens zu der einen erwarteten Ausführung.
  - Nach der Wiederverbindung zählen die Bridges keine zusätzlichen Ausführungen. Für Team 1 wird das nur in AP9-5 mit KNX geprüft; in AP9-4 zählt die Annahme bzw. Abweisung im Bridge-Log.
  - Ein retained `…/set`, das nach der Wiederverbindung vorliegt, wird verworfen (Zähler `verworfen_retained`). Laut `src/bridge/mqtt_kanal.py` ist das die Standardregel; hier wird es im Gesamtbetrieb geprüft.
- **Keine pauschale Aussage**, dass keinerlei MQTT-Nachricht erneut zugestellt wird.
  - Statusmeldungen, die während der Trennung entstehen, reiht Paho ein und übergibt sie später (E-7.4-9). Retained Online-Meldungen werden neu veröffentlicht.
  - Solche erneuten Zustellungen werden beobachtet und dokumentiert, gelten aber nicht als Fehler, solange sie keinen Steuerbefehl auslösen.

**Präzisierung V-AP9-8 (sequenzieller KNX-Test):**
- Phase A (Team 1) und Phase B (Team 2) laufen nacheinander nach Kapitel 3.2.
- Der Tunnelwechsel ist mit Zeitpunkten, Exit-Codes und Log-Ausschnitten protokolliert (W1–W8). Die Tunnel-Sperre des Werkzeugs zählt 0 unzulässige Startversuche, oder jeder Versuch wurde verweigert.
- Je Befehl wird genau ein Telegramm auf der richtigen Gruppenadresse gesendet. Rückmeldungen werden nur unter dem eigenen Präfix veröffentlicht. Die Bridge 3 und die gerade tunnellose Bridge erhalten kein Telegramm und führen nichts aus.
- Die Anzeige im Reiter «Zustände» ist für beide Teams korrekt gekennzeichnet.
- Zu keinem Zeitpunkt laufen zwei Tunnel.

**Präzisierung V-AP9-9 (P8-Messung):**
- **Messgrössen** je Simulator-Interpreterprozess:
  - Arbeitsspeicher (Working Set) je Prozess und Summe;
  - Arbeitsspeicher der venv-Startprogramme getrennt;
  - CPU-Zeit aller Prozesse über die Messdauer und daraus der Anteil eines Kerns;
  - Stoppdauer aller 10 und Exit-Codes.
- **Zusatzangaben** (ohne Bewertung): Arbeitsspeicher der 3 Bridges und der Dozenten-Anwendung.
- **Messbedingungen:**
  - 10 Simulatoren, gestartet über die Dozenten-Anwendung, echter lokaler Mosquitto;
  - Intervall 5 s wie in AP4: Das ist der Standard der Prozessverwaltung (`src/dozent/prozesse.py` übernimmt `hallenbad.INTERVALL_STANDARD` = 5,0 s); in der Oberfläche ist kein eigenes Intervall einstellbar;
  - Messdauer 20 s wie in AP4 und zusätzlich 120 s [O];
  - Messbeginn erst, wenn alle Simulatoren `online` sind;
  - gleicher Entwicklungsrechner; Einzelmessung.
- **Vergleich** mit der AP4-Baseline: 31,1–31,6 MB je Interpreter, 314 MB gesamt, 4,1 MB je Startprogramm, 0,39 s CPU in 20 s (≈ 2 % eines Kerns), Stopp mit Exit-Code 0, MQTT nachgebildet.
- AP4 gibt **keine Grenzwerte** vor. Das Kriterium ist deshalb erfüllt, wenn die Messung nach diesen Bedingungen vollständig durchgeführt, dokumentiert und mit der Baseline verglichen ist (absolute und relative Abweichung). Es werden **keine Bestehensgrenzen** eingeführt. Eine auffällige Abweichung wird als Befund an den Auftraggeber gemeldet.

## 7. AP7.7-Restpunkte und Zuordnung

Grundlage: AP7.7 Kapitel 4, 7, 10.3–10.6. Ein Punkt gilt nur als erledigt, wenn ein Nachweis zitiert ist.

**Zuordnungen:**
- **AP9:** wird in AP9 bearbeitet.
- **offen:** bleibt ausserhalb von AP9 offen.
- **Übergabe:** wird an ein anderes Arbeitspaket übergeben.
- **nicht nachweisbar:** wegen einer dokumentierten Einschränkung nicht nachweisbar.

Zuordnungen von OP-3, OP-4, OP-5 und OP-9d sind Vorschläge [V], weil E-AP9-7 nicht entschieden ist.

| Punkt | Inhalt | Stand laut AP7.7 | Zuordnung | Begründung |
|---|---|---|---|---|
| OP-1 | Realer Test T1, T3, T4, T5 | erledigt (AP7.7 Kapitel 6.7, 6.8) | – (erledigt mit Nachweis) | AP9 wiederholt T1/T3 nur im Gesamtsystem (AP9-5), ohne den AP7.7-Status zu ändern |
| OP-2 / G1 | Zweiter KNX-Tunnel auf gemeinsamem KNX Virtual nicht zuverlässig | dokumentierte Einschränkung | **nicht nachweisbar** | AP9 hält die Einschränkung ein (Kapitel 3.1) und prüft sie nicht erneut. Ein erneuter Versuch würde KNX Virtual blockieren |
| F1 (teilweise) | Bus-Grenze: gleichzeitige Rückmeldung an beide Teams | real nicht prüfbar | **nicht nachweisbar** (real); [Offline] T3 bleibt Ersatz | braucht zwei gleichzeitige Tunnel |
| OP-3 | `--basis` für `--einrichten` | Entscheid offen | **offen** [V] | Entscheid des Auftraggebers; AP9 verwendet die Standard-Topic-Basis und braucht `--basis` nicht |
| OP-4 | S2 erkennt dasselbe Team auf zwei PCs nicht | Grenze | **offen** [V] | bewusste Grenze; Nachweis bräuchte zwei PCs (E-AP9-4) |
| OP-5 | F2 (DPT 3.007 `STOP`), F3 (DPT 1.007), D5 (`bewertung/` in `.gitignore`) | Entscheid offen | **offen** [V] | fachliche Entscheide, kein Mehrteamthema |
| OP-6 | Docstring `common/einzelinstanz.py` veraltet | Dokumentation | **Übergabe AP11** [V] | `src/common/` ist geschützt (E-AP9-8) |
| OP-7 | Umlaute auf der Windows-Konsole | Beobachtung | **Übergabe AP11** [V] | nicht mehrteamspezifisch; AP9 notiert das Auftreten in seinen Logs |
| OP-8 | Versionierung V3-Testmaterial | erledigt (06.12.2026, Commit `e8f95fe`) | – (erledigt mit Nachweis) | – |
| OP-9a | Zwei Bridges mit zwei Tunneln auf demselben KNX Virtual | nicht nachgewiesen | **nicht nachweisbar** | G1 |
| OP-9b | Dieselbe KNX-Rückmeldung gleichzeitig an beide Teams | nicht nachgewiesen | **nicht nachweisbar** (real) | braucht zwei gleichzeitige Tunnel; [Offline] T3 bleibt einziger Nachweis |
| OP-9c | Mehr-PC-Betrieb mit je eigenem KNX Virtual (E1) | nicht nachgewiesen | **nicht nachweisbar** mit der vorhandenen Umgebung | E-AP9-4: kein zweiter PC. E1 bleibt eine dokumentierte, nicht verifizierte Annahme. **AP9 trägt teilweise bei:** getrennte Bridge-Prozesse am gemeinsamen Broker (V-AP9-1 bis V-AP9-6) entsprechen dem MQTT-Teil von E1. Der KNX-Teil je PC bleibt unbelegt |
| OP-9d | Reiner Netzunterbruch bei weiterlaufendem KNX Virtual | nicht getestet | **offen** [V] | Auf einem PC nur mit einem Eingriff ins System möglich (z. B. Firewall-Regel für UDP 3671 mit Administratorrechten). Das ist nicht freigegeben und kein Mehrteamfall. Mit Freigabe könnte es als Zusatzschritt in AP9-5 geprüft werden (+0,15 AT, Kapitel 8) |
| 10.5 | Einschränkungen T5 (Zeitpunkt ±0,5 s; Ausgangszustand nach KNX-Virtual-Neustart nicht gelesen) | dokumentiert | **offen** [V] | betrifft eine Einzelbridge; keine AP9-Frage |
| 10.6 | Satz «ein Push ist nicht freigegeben» veraltet (Kapitel 9 seit 07.12.2026 korrigiert) | Dokumentationswiderspruch | **Übergabe AP12** [V] | Dokumentationspflege; in AP9 keine Änderung an AP7.7 |

## 8. Aufwand und Abweichung zum ursprünglichen Plan

| Schritt | AT |
|---|---:|
| AP9-0 Konzept | 0,20 |
| AP9-1 Testwerkzeug | 0,40 |
| AP9-2 Offline-Integrationstest | 0,25 |
| AP9-3 Gesamtlauf MQTT inkl. P8 | 0,35 |
| AP9-4 Lebenszyklus, Isolation, Broker-Neustart | 0,25 |
| AP9-5 KNX sequenziell | 0,30 |
| AP9-6 Regression | 0,10 |
| AP9-7 Protokoll und Nachweise | 0,30 |
| **Summe (Planungsbasis, E-AP9-6)** | **2,15** |
| Plan AP2.1 | 1,50 |
| **Abweichung** | **+0,65 AT (+43 %)** |

**Gründe für die Abweichung:**
1. G1 verlangt einen sequenziellen KNX-Teil mit Tunnelwechsel und Tunnel-Sperre (AP9-5, Teile von AP9-1). Der Plan AP2.1 ging von einem gleichzeitigen Test aus.
2. Getrennte Bridge-Prozesse statt eines Werkzeugprozesses (Lehre aus AP7.7, I-4).
3. Der Offline-Integrationstest (AP9-2) schliesst die Lücke zwischen den Fake-Tests aus AP7.7 und AP8.
4. Separate Konzeptphase (AP9-0) und Nachweisablage wie in AP8.

**Weitere Hinweise zum Aufwand:**
- Nicht enthalten: Option OP-9d (+0,15 AT, nicht freigegeben) und ein Mehr-PC-Test (nicht vorausgesetzt, E-AP9-4).
- Die 2,15 AT liegen innerhalb der 28 ab 07.12.2026 verfügbaren AT. Die Obergrenze von 30 AT technischem Aufwand wird nicht berührt.
- Wie der Ist-Aufwand erfasst wird (AT oder Stunden), ist wie bei AP8 offen. Dieses Konzept rechnet nichts um.

## 9. Risiken und Nachweisgrenzen

### 9.1 Risiken

| Nr. | Risiko | Massnahme / Rückfallebene |
|---|---|---|
| RI-1 | KNX Virtual blockiert nach einer Fehlbedienung (wie AP7.7 Lauf 2–4) | Tunnel-Sperre (Kapitel 3.1); bei Blockade Lauf abbrechen, Bereinigung, Neustart von KNX Virtual durch den Auftraggeber, Wiederholung |
| RI-2 | Bridge mit unerreichbarem KNX-Ziel ist als eigener Prozess nicht stabil, oder erzeugt übermässig Log-Einträge | Prüfung in AP9-1. Falls nur mit Codeänderung lösbar: **Halt** und Rückfrage beim Auftraggeber; Befund an AP11 (E-AP9-8) |
| RI-3 | Fehler in einem geschützten Bereich (`src/bridge/`, `src/common/`, `src/simulator/`, `src/dozent/mappings.py`) | nur dokumentieren und an AP11 übergeben (E-AP9-8); betroffenes Kriterium als «nicht erfüllt» mit Befund ausweisen, nicht umgehen |
| RI-4 | Last von 10 Simulatoren und 3 Bridges am Monitor führt zu Verzögerungen in der Oberfläche | messen und dokumentieren; Befund an AP11 |
| RI-5 | Scratchpad wird gelöscht | Rohdaten nach jedem gültigen Lauf nach `nachweise/AP9/` übernehmen |
| RI-6 | UIA-Bedienung der Dozenten-Anwendung schlägt sporadisch fehl (AP8 B4) | Wiederholung im Werkzeug; Fehlversuche im Protokoll vermerken |
| RI-7 | Teamordner versehentlich in OneDrive | Werkzeug verwendet nur absolute Pfade im temporären Ordner; die Bridge lehnt OneDrive selbst ab |
| RI-8 | Messbedingungen weichen von AP4 ab (echter Netzverkehr, gleichzeitig laufende Bridges und Dozenten-Anwendung) | Abweichungen in den Messbedingungen ausweisen; Simulatoren getrennt von den Zusatzangaben auswerten (V-AP9-9) |

### 9.2 Nachweisgrenzen (verbindlich auch für das Abschlussprotokoll)

1. **Kein gleichzeitiger KNX-Mehrteambetrieb:** Zwei gleichzeitige KNX-Tunnel wurden nicht betrieben (G1). Der KNX-Teil ist nur **sequenziell** mit je einem Tunnel nachgewiesen.
2. **Bus-Grenze:** Dieselbe KNX-Rückmeldung gleichzeitig bei zwei Teams ist nur [Offline] nachgewiesen (AP7.7 T3).
3. **E1 nicht verifiziert:** Der Mehr-PC-Betrieb mit je eigenem KNX Virtual bleibt eine Annahme. AP9 belegt nur den MQTT-seitigen Mehrteambetrieb getrennter Bridge-Prozesse an einem Broker und den KNX-Betrieb einer Bridge zur Zeit.
4. **Ein PC:** Alle Komponenten laufen auf demselben Rechner mit lokalem Broker. Netzlaufzeiten und Netzunterbrüche zwischen PCs sind nicht geprüft.
5. **Teams 2 und 3 ohne Tunnel:** Befunde zu diesen Teams belegen den MQTT-Teil (Annahme, Abweisung, Status), keine KNX-Ausführung.
6. **Hilfsnachrichten und Offline-Tests:** Wo sie verwendet werden, sind sie gekennzeichnet. Sie sind kein Nachweis des echten Bridge- oder KNX-Mehrteambetriebs.
7. **P8:** Einzelmessung auf dem Entwicklungsrechner; ohne Grenzwerte.
8. **Tunnelfreigabe:** Ob KNX Virtual einen beendeten Tunnel intern freigibt, ist nicht direkt beobachtbar. Belegt sind das reguläre Ende der Bridge und die anschliessende erfolgreiche Verbindung der nächsten.

### 9.3 Offene Punkte zur Freigabe

| Nr. | Punkt | Vorschlag |
|---|---|---|
| F-1 | Abnahmekriterien V-AP9-1 bis V-AP9-12 | wie Kapitel 6 |
| F-2 | Technische Einzelentscheidungen [O]: Port «ohne Tunnel», Ruhezeit W3 (5 s), Kontrolle W8, Mapping Team 3, Name der Offline-Testdatei, Messdauer 120 s, Platzhalter für persönliche Pfade | wie in Kapitel 3, 4 und 6 vorgeschlagen |
| F-3 | E-AP9-7: Zuordnung von OP-3, OP-4, OP-5, OP-6, OP-7, OP-9d, 10.5, 10.6 | wie Kapitel 7 [V] |
| F-4 | Option OP-9d (reiner Netzunterbruch mit Firewall-Regel) | nicht in AP9 |
| F-5 | Freigabe der Umsetzung AP9-1 bis AP9-7 | nach Prüfung dieses Konzepts |

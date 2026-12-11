# Bestandsaufnahme nach AP9 und Perspektive Multi-Protokoll

| | |
|---|---|
| **Stand** | 09.12.2026 |
| **Ausgangsbasis** | Commit `051a377` (AP9-Abschluss), `main` = `origin/main` |
| **Art** | Analyse und Planungsgrundlage. Keine Implementierung, keine Statusänderung, kein neues Arbeitspaket |
| **Status** | vom Auftraggeber geprüft (Auftrag vom 09.12.2026); Grundlage der [Restarbeitsplanung](Restarbeitsplanung_Abschluss_Transferarbeit.md). **Nachtrag 09.12.2026:** Die in Kapitel 2.1 und 2.4 (Punkt 1) genannte AP9-Statusinkonsistenz ist behoben; README, `CLAUDE.md` und das AP9-Protokoll führen AP9 als abgeschlossen. Massgeblich für den aktuellen Status ist die Restarbeitsplanung |

Dieser Bericht hat zwei getrennte Teile:

- **Teil A** (Kapitel 2–4) betrifft ausschliesslich die bestehende KNX-Transferarbeit.
- **Teil B** (Kapitel 5–8) ist eine Zukunftsperspektive. Er erzeugt keine Anforderungen an die Transferarbeit.

Kennzeichnung der Aussagen:

- **[Beleg]:** aus Projektunterlagen, Quellcode oder Git-Historie dieses Repositorys.
- **[Quelle n]:** externe Quelle, Liste in Kapitel 11.
- **[Einschätzung]:** eigene Bewertung, nicht belegt.

Alle Aufwandsangaben in Arbeitstagen (AT) sind **unverbindliche Planungsschätzungen**.

---

## 1. Management-Zusammenfassung

**Teil A – bestehende Transferarbeit**

- Die Muss-Funktionen sind umgesetzt und nachgewiesen [Beleg]:
  - Simulator für zehn Teams, Prozessverwaltung, Dozenten-Anwendung mit Broker, Teams, Monitor, Mapping-Verwaltung
    und Zuständen;
  - generische KNX-MQTT-Bridge mit Oberfläche;
  - Mehrteambetrieb (AP7.7) und Gesamttest (AP9).
- Die bekannten Nachweisgrenzen G1 und E1 sind ehrlich dokumentiert. Sie lassen sich mit der vorhandenen Umgebung
  nicht beheben, nur akzeptieren oder mit zusätzlicher Infrastruktur prüfen.
- Inhaltlich offen sind die beiden Muss-Blöcke **AP11** (Qualitätssicherung) und **AP12** (Installations- und
  Bedienungsdokumentation) sowie das Soll-Ziel **S4** (DPI- und Fensterprüfung).
- Dazu kommen mehrere **Entscheide des Auftraggebers** (OP-3, OP-5, OA-3, Budgetfragen, formale Freigaben) und eine
  **Statusinkonsistenz**: README und `CLAUDE.md` führen AP9 noch als «Abschlussfreigabe ausstehend».
- Restaufwand bis zum technischen Abschluss: geschätzt **3,5–6 AT**, ohne Transferbericht. Das liegt deutlich
  innerhalb der 28 AT ab 07.12.2026 und vor der internen Abgabe am 15.01.2027 [Einschätzung].

**Teil B – weitere Bussysteme**

- Eine Erweiterung ist **technisch möglich, aber kein kleiner Zusatz.**
  - Protokollunabhängig sind bereits: MQTT-Topic-Vertrag, Team- und Prozessverwaltung, Simulator, Broker, Monitor,
    Einzelinstanz und atomare Konfiguration.
  - **KNX-spezifisch** sind dagegen: das Zuordnungsmodell (Gruppenadresse, sechs DPT), das Datenbankschema
    (Spalten `ga`, `dpt` mit CHECK), das Austauschformat, die Engine-Tabelle, Teile der Weboberfläche und die
    gesamte Bridge-Laufzeit um xknx.
- Die Ausgangsidee eines «einheitlichen internen Geräte- und Zustandsmodells» passt **nicht** direkt zur heutigen,
  zuordnungszentrierten Implementierung. Empfohlen wird ein schrittweiser Weg:
  - Der MQTT-Topic-Vertrag bleibt die neutrale Schicht.
  - Je Protokoll gibt es einen eigenen Bridge-Prozess.
  - Das Zuordnungsmodell wird um «Protokoll, Adresse, Datentyp» verallgemeinert (Kapitel 7).
- Empfohlene Reihenfolge [Einschätzung]:
  1. Modbus TCP als Pilot, um die Adapterarchitektur mit geringem Risiko zu prüfen.
  2. BACnet/IP als fachlich wichtigstes Ziel; die KBOB empfiehlt BACnet für die Schweiz [Quelle 1, 2].
  3. M-Bus nur lesend.
  4. DALI nur über ein Gateway oder mit Hardware.
  5. LON nicht empfohlen.
- Grobschätzung bis Modbus TCP und BACnet/IP inklusive Grundlagen: **15–27 AT** (Kapitel 8).
- **Empfehlung:** Die Erweiterung ist ein **separates Folgeprojekt nach Abnahme der Transferarbeit**. Sie gehört
  nicht in das laufende Budget.

---

# Teil A – Offene Arbeiten der bestehenden Transferarbeit

## 2. Aktueller Projektstatus

Grundlage: `README.md` (Stand 08.12.2026), `CLAUDE.md` Abschnitte 7 und 8, Protokolle unter `docs/arbeitspakete/`,
Git-Historie bis `051a377`.

### 2.1 Statusübersicht nach Kategorie

| Kategorie | Arbeitspakete / Punkte | Beleg |
|---|---|---|
| **Abgeschlossen und nachgewiesen** | AP0, AP0.1, AP1.2, AP1.3, AP1.4 (K4 später teilweise in AP7.5e5), AP4, AP5 (Abschlussfreigabe 07.12.2026), AP5.2, AP5.3, OP-2 (Bedienungsanleitung Dozent), AP6, AP7.1–AP7.3, AP7.5, AP8 | README-Tabelle, Protokolle, Commits |
| **Abgeschlossen mit dokumentierter Einschränkung** | AP7.6 (Regressionseinschränkung K18), AP7.7 (G1) | Protokolle AP7.6 Kap. 25, AP7.7 Kap. 10 |
| **Abgeschlossen laut Auftraggeber, Dokumentation noch nicht nachgeführt** | AP9: Commit `051a377` gepusht; der Auftraggeber hat ihn als Abschluss erklärt. README, `CLAUDE.md` und Protokoll lauten noch «umgesetzt, Abschlussfreigabe ausstehend» | Freigabetext vom 08.12.2026; README Zeile AP9 |
| **Umgesetzt, formale Freigabe ausstehend** | AP1.1 («technisch erfolgreich»), AP2.1 («ausgeführt, Freigabe ausstehend»), AP3 («Freigabe laut Protokoll ausstehend»), AP7.4 (Abnahmestand je Etappe) | README-Tabelle, Protokollköpfe |
| **Noch offen (Muss)** | AP11 Qualitätssicherung und Fehlerbehebung; AP12 Installations- und Bedienungsdokumentation | Plan AP2.1 |
| **Noch offen (Soll)** | S4 (DPI- und Fensterprüfung beider Oberflächen; OP-1 in AP5.3) | AP5.3 OP-1, `CLAUDE.md` 8 |
| **Offen, Entscheid des Auftraggebers** | OP-3, OP-5 (F2, F3, D5), OA-3, OP-9d, AP7.7 Kap. 10.5 (E-AP9-7), Budgetfragen | AP7.7 Kap. 7, AP9 Kap. 10 |
| **Offen, manuelle Prüfung** | OA-4 (B1 waagrechter Bildlauf, G8 Knopfzustand); Bildschirmaufnahmen der Mapping-Verwaltung | AP5.2 Kap. 8/8a, `CLAUDE.md` 8 |
| **Technisch nicht nachweisbar mit vorhandener Umgebung** | OP-2/G1 und OP-9a (zwei Tunnel), F1/OP-9b (gleichzeitige Rückmeldung real), OP-9c/E1 (Mehr-PC-Betrieb) | AP9 Kap. 9 |
| **Bewusst akzeptierte Grenze** | OP-4 (Einzelinstanz nur je PC); AP6 A7 (Restrisiko) | AP7.7 Kap. 7, AP6-Protokoll |
| **An anderes Arbeitspaket übergeben** | OP-6, OP-7 → AP11; AP7.7 Kap. 10.6 → AP12 | AP9 Kap. 10 |
| **Bewusst zurückgestellt (Kann)** | AP10 EXE-Builds (dazu P2-Rest); C1: AP6 K3/K6, V-4 | README, Budgetvorgabe 05.12.2026 |

### 2.2 Soll-Ziele S1–S6

| Ziel | Inhalt | Stand | Beleg |
|---|---|---|---|
| S1 | Bridge-Einrichtung `--einrichten` | erfüllt (real) | AP7.7 Kap. 10.3 |
| S2 | Einzelinstanz je Team (Bridge) | erfüllt (real T6; harter Abbruch offline) | AP7.7 Kap. 10.3 |
| S3 | Windows Job Object | erfüllt | AP5.2 |
| S4 | DPI- und Fensterprüfung beider Oberflächen | **offen** (nur MQTT-Monitor geprüft, AP5.3 Kap. 10) | AP5.3 OP-1 |
| S5 | Client-ID-Regel F-C | erfüllt | AP5.3 |
| S6 | Logdatei der Dozenten-Anwendung | erfüllt | AP5.2 |

### 2.3 Offene technische Prüfungen des Entscheidungsprotokolls

| Prüfung | Stand | Bewertung |
|---|---|---|
| P1/K4 | Rest: GUI-Bezeichnungen eingehender Telegramme nur offline | gering; in AP11 bewusst entscheiden: akzeptieren oder kurzer Realblick |
| P2 | eigentliche Anwendungen als EXE offen | gehört zu AP10 (Kann, zurückgestellt) |
| P6 | teilweise: 1.007/3.007 nur geprüfte Werte, 5.001 nur Rückmeldung, 5.003 nicht prüfbar (E27) | als Grenze dokumentiert; Zusammenhang mit OP-5 (F2, F3) |
| P8 | erfüllt; Befund CPU −72 % gegenüber AP4, Ursache nicht untersucht | nur dokumentieren, keine Massnahme nötig |

### 2.4 Festgestellte Dokumentationsabweichungen (nicht korrigiert)

Die folgenden Punkte wurden bei der Bestandsaufnahme festgestellt. Gemäss Auftrag wurde **keine** bestehende Datei
geändert.

1. **AP9-Status:**
   - README, `CLAUDE.md` Abschnitt 8 und `AP9_gesamttest.md` lauten noch «umgesetzt, Abschlussfreigabe ausstehend».
   - Nach der Freigabe vom 08.12.2026 gilt AP9 mit dem Push als abgeschlossen.
2. **Budget:**
   - Im Entscheidungsprotokoll steht noch das überholte Budget (E14: 15 AT). `CLAUDE.md` Abschnitt 7 vermerkt das
     ausdrücklich.
   - Die Soll-Ziele S1–S6 sind dort nur in den «Festlegungen» zu AP5.2, AP5.3 und AP7.7 festgehalten. Ein
     zusammenhängender Eintrag fehlt.
3. **Entwicklungsumgebung im README:**
   - Der Pfad der virtuellen Umgebung ist als «laut AP0.1, nicht bestätigt» markiert; die Klärung ist für AP12
     vorgemerkt.
   - `requirements-dev.txt` führt `pytest` als «nicht installiert», die Tests laufen ohne pytest.
4. **Ist-Aufwand:**
   - AP8 ist in Stunden erfasst (3,25 h), AP9 ist noch nicht erfasst.
   - Eine Umrechnung von Stunden in AT ist nicht festgelegt. Damit lässt sich der Budgetverbrauch ab 07.12.2026
     derzeit nicht beziffern.

---

## 3. Offene Restpunkte im Einzelnen

Legende Restaufwand:
- «–» = kein technischer Aufwand, nur Entscheid oder Dokumentation unter 0,1 AT.
- Schätzungen sind unverbindlich [Einschätzung].

### 3.1 Nachweisgrenzen aus AP7.7 und AP9

| Punkt | Status | Vorhandene Nachweise | Fehlende Arbeit | Abhängigkeiten | Restaufwand | Empfehlung |
|---|---|---|---|---|---|---|
| **OP-2 / G1, OP-9a** – zwei gleichzeitige KNX-Tunnel auf einem KNX Virtual | technisch nicht nachweisbar | AP7.7 Lauf 1–5 (G1 real nicht bestanden); sequenzieller Ersatz P-B1 (AP7.7 Lauf 7, AP9 Läufe 5–7) | ein realer Gleichzeitigkeitsnachweis, nur mit anderer Infrastruktur (zweiter PC mit eigenem KNX Virtual oder reale KNX/IP-Schnittstelle mit mehreren Tunneln) | Hardware bzw. zweiter PC | 0,5–1 AT, **nur falls** Infrastruktur verfügbar | als dokumentierte Einschränkung **akzeptieren**; keine weitere Arbeit in der Transferarbeit |
| **F1 / OP-9b** – dieselbe KNX-Rückmeldung gleichzeitig bei zwei Teams | real nicht nachweisbar | [Offline] AP7.7 T3, AP9 A1; sequenziell AP9 B-5 | wie OP-9a | wie OP-9a | in OP-9a enthalten | **akzeptieren** |
| **OP-9c / E1** – Mehr-PC-Betrieb mit je eigenem KNX Virtual | Annahme, nicht verifiziert | Einzelbetrieb je Bridge (AP7.7 Lauf 7/8, AP9); MQTT-Teil getrennter Prozesse (AP9) | Realtest mit mindestens zwei PCs im selben Netz | zweiter Windows-PC mit KNX Virtual; Netz mit Broker | 0,5 AT plus Vorbereitung | Entscheid: wenn zum Beispiel im Unterricht zwei PCs verfügbar sind, **einmaliger Kurztest** als freiwilliger Zusatznachweis; sonst als Annahme belassen |
| **OP-9d** – reiner Netzunterbruch bei weiterlaufendem KNX Virtual | offen (E-AP9-7, nicht freigegeben) | T5 mit Beenden und Neustart von KNX Virtual (AP7.7 Lauf 8) | Unterbruch simulieren, etwa mit einer Firewall-Regel auf UDP 3671 | Administratorrechte; Eingriff in die Systemkonfiguration | 0,5 AT | **akzeptieren**: das Wiederverbindungsverhalten ist über T5 belegt; der Mehrwert ist gering und ein Eingriff in die Systemkonfiguration nötig |
| **AP7.7 Kap. 10.5** – Einschränkungen von T5 | offen (E-AP9-7) | Kap. 10.5 dokumentiert | keine, ausser mit OP-9d | OP-9d | – | als dokumentiert **abschliessen**; gemeinsam mit OP-9d entscheiden |

### 3.2 Entscheide und Grenzen aus AP7.7

| Punkt | Status | Vorhandene Nachweise | Fehlende Arbeit | Abhängigkeiten | Restaufwand | Empfehlung |
|---|---|---|---|---|---|---|
| **OP-3** – `--einrichten` setzt immer die Standard-Topic-Basis | Entscheid offen | S1 real nachgewiesen | entweder neue Option `--basis` (Code und Tests) oder Umgehung dokumentieren | AP12 | Option: 0,25–0,5 AT; Dokumentation: in AP12 enthalten | **nur dokumentieren** (Anpassung in `bridge.json`, AP12); keine neue Funktion kurz vor Abschluss |
| **OP-4** – S2 erkennt dasselbe Team nicht auf zwei PCs | bewusst akzeptierte Grenze | AP7.7 Kap. 2.2 | keine | – | – | **akzeptieren**, in AP12 als Bedienhinweis aufnehmen |
| **OP-5** – F2 (DPT 3.007 `STOP`), F3 (DPT 1.007), D5 (`bewertung/` in `.gitignore`) | Entscheid offen | P6 teilweise (Kap. 2.3); D5: drei Dateien in `bewertung/` sind bewusst unversioniert | F2/F3: Konzept, Umsetzung und Realtest; D5: eine Zeile in `.gitignore` | F2/F3 berühren das geschützte `common/dpt.py` und die Tests | F2/F3: je 0,5–1 AT; D5: unter 0,1 AT | F2/F3 **zurückstellen** (Grenze dokumentiert, Risiko für abgeschlossene Pakete); D5 **entscheiden**: verringert das Risiko eines versehentlichen Stagings, ändert `bewertung/` selbst aber nicht |

### 3.3 Übergaben an AP11 und AP12

| Punkt | Status | Fehlende Arbeit | Restaufwand | Empfehlung |
|---|---|---|---|---|
| **OP-6** – Docstring `common/einzelinstanz.py` sagt «dort noch nicht eingebunden» | an AP11 übergeben | eine Zeile Docstring; berührt `src/common/` (geschützt), daher eigene Freigabe | unter 0,1 AT | in AP11 erledigen, mit Regression |
| **OP-7** – Umlaute auf der Windows-Konsole je nach Codepage falsch | an AP11 übergeben | Ursache analysieren (Konsolen-Codepage, Logging-Handler); Lösung festlegen: Kodierung des Konsolen-Handlers oder Dokumentation | 0,25–0,5 AT | in AP11 zuerst **analysieren**, dann zwischen Codeänderung und Bedienhinweis entscheiden |
| **AP7.7 Kap. 10.6** – veralteter Satz «ein Push ist nicht freigegeben» | an AP12 übergeben | Nachtrag im AP7.7-Protokoll, nur Dokumentation | unter 0,1 AT | in AP12 erledigen |

### 3.4 Offene Punkte aus AP5.2 und AP5.3

| Punkt | Status | Vorhandene Nachweise | Fehlende Arbeit | Abhängigkeiten | Restaufwand | Empfehlung |
|---|---|---|---|---|---|---|
| **OA-3** – Simulatorstatus «startet …» bis etwa 20 s trotz bestehender Verbindung | offen, nicht freigegeben | AP5.2 B3; erneut beobachtet in AP9 (B-1, Bild `AP9_3_simulatoren_laufen.png`) | Prozessverwaltung bzw. Weboberfläche müssten den Online-Status aus dem MQTT-Monitor übernehmen (Lösungsidee AP5.2) | AP5.3-Monitor; berührt die abgeschlossenen Pakete AP5.2 und AP5.3 | 0,5–1 AT | Entscheid. Funktional unkritisch, weil der Status nach etwa 20 s korrekt ist. Empfehlung: **nicht umsetzen**, in AP12 als bekanntes Verhalten dokumentieren; falls gewünscht, als klar begrenzte Korrektur in AP11 |
| **OA-4** – visuelle Prüfung B1 (waagrechter Bildlauf) und G8 (Knopfzustand) | offen, manuell | AP5.2 Kap. 6c teilweise; Prüfanleitung Kap. 8a | Durchführung durch den Auftraggeber, Nachtrag im Protokoll | Auftraggeber | etwa 0,1 AT (Nachtrag) | mit **S4** zusammen in einem Prüftermin durchführen |
| **S4 / OP-1** – DPI- und Fensterprüfung beider Oberflächen | offen (Soll) | MQTT-Monitor 6/6 (AP5.3 Kap. 10) | Prüfplan für Bridge-GUI (Tkinter) und Dozenten-Anwendung (pywebview) bei 100/125/150 % Skalierung und kleinen Fenstern; Durchführung; bei Befunden begrenzte Korrekturen | Auftraggeber für die Sichtprüfung | Prüfung 0,25–0,5 AT; Korrekturen 0–1 AT je nach Befund | **vor AP12** durchführen, Befunde in AP11 beheben |
| **Bildschirmaufnahmen** der Mapping-Verwaltung (Reiter «Mappings», Zuweisen, Import, Bearbeiten) | offen | keine aktuellen | Aufnahmen erstellen und in die Bedienungsanleitung einbinden | AP12 | 0,1–0,25 AT | in **AP12** |

### 3.5 Muss-Blöcke AP11 und AP12

| Punkt | Plan AP2.1 | Inhalt nach heutigem Stand | Restaufwand | Empfehlung |
|---|---|---|---|---|
| **AP11** – Qualitätssicherung und Fehlerbehebung | 1,00 AT | 1. Vollständige Regression als Ausgangsbasis; damit wird die AP7.6-Regressionseinschränkung formal überholt (AP9: 1335 Tests zweimal grün). 2. OP-6, OP-7. 3. Befunde aus S4 und OA-4. 4. Entscheid P1-Rest und P6-Grenzen dokumentieren. 5. Optional OA-3, falls freigegeben. 6. Kurzer Code- und Dokumentationsreview auf Widersprüche | 1,0–1,5 AT (ohne OA-3) | als **nächstes technisches Paket** nach S4 |
| **AP12** – Installations- und Bedienungsdokumentation | 0,50 AT | 1. Installationsanleitung Dozenten-PC und Team-PC: Python, venv ausserhalb OneDrive, `requirements.txt` von «Entwurf» auf festgelegt, Mosquitto bzw. Broker, KNX Virtual mit ETS-Testprojekt. 2. Den venv-Pfad im README klären. 3. Bedienhinweise OP-3, OP-4, OA-3, G1/E1. 4. Bildschirmaufnahmen. 5. AP7.7 Kap. 10.6. 6. Bestehende Anleitungen prüfen (`docs/bedienung/bridge.md`, `docs/bedienung/dozent.md`) | 1,0–1,5 AT | als **letztes technisches Paket** |

Die Abweichung vom Plan bei AP11/AP12 begründet sich so: Der Plan AP2.1 stammt aus dem überholten 15-AT-Rahmen;
seither sind S4, OA-4 und die Installationsfragen hinzugekommen [Einschätzung].

### 3.6 Weitere offene Punkte aus der Projektplanung

| Punkt | Status | Fehlende Arbeit | Restaufwand | Empfehlung |
|---|---|---|---|---|
| AP9-Statusnachführung (Kap. 2.4, Punkt 1) | Dokumentation nicht nachgeführt | README, `CLAUDE.md` 8 und AP9-Protokoll auf «abgeschlossen» setzen; Ist-Aufwand AP9 erfassen | 0,1 AT | **sofort**, als kleiner Dokumentationsschritt nach Freigabe |
| Formale Freigaben AP1.1, AP2.1, AP3, AP7.4 | Freigabe ausstehend | Entscheid des Auftraggebers; Nachtrag in den Protokollen | – | gesammelt mit der Schlussabnahme entscheiden |
| Entscheidungsprotokoll nachführen (Budget, Zusammenfassung S1–S6) | nicht nachgeführt | Nachtrag ohne neue Entscheide | 0,25 AT | mit AP12 oder der Schlussabnahme |
| Budgetfragen (30 AT inkl. geleisteter Aufwand? Dokumentation zählt? Aufteilung der 28 AT? Umrechnung Stunden in AT?) | offen beim Auftraggeber | Entscheid | – | **vor** der Planung von AP11/AP12 klären |
| Befund P8-CPU | gemeldet | keine | – | dokumentiert lassen |
| Transferbericht | ausserhalb der technischen AP | schreiben | erste Schätzung 4 AT (Auftraggeber-Angabe vom 05.12.2026, nicht im Repository) | rechtzeitig einplanen; er hängt vom Abschluss AP11/AP12 ab |
| AP10 EXE-Builds | zurückgestellt (Kann) | – | 0,5–1 AT (Plan AP2.1) | nur nach Erfüllung von Muss und Soll und nach Freigabe |

### 3.7 Summe Restaufwand Teil A [Einschätzung]

| Block | AT |
|---|---:|
| Statusnachführung AP9, Entscheidungsprotokoll | 0,35 |
| S4 inklusive OA-4 (Prüfung und Nachtrag) | 0,35–0,6 |
| AP11 (ohne OA-3, inklusive Korrekturen aus S4) | 1,0–2,5 |
| AP12 | 1,0–1,5 |
| optional OA-3 | 0,5–1 |
| optional OP-9c / E1 (nur mit zweitem PC) | 0,5 |
| **Summe ohne Optionen** | **etwa 2,7–5,0** |
| **Summe mit Optionen** | **etwa 3,7–6,5** |
| Transferbericht (separat) | etwa 4 |

---

## 4. Empfohlene Reihenfolge zum Abschluss

Ziel: wenige Eingriffe in abgeschlossene Pakete, Muss vor Soll vor Kann, Entscheide vor Umsetzung.

1. **Entscheide einholen** (ohne Aufwand für die Technik):
   - Budgetfragen;
   - OP-3, OP-5 (F2/F3/D5), OA-3, OP-9d und 10.5, OP-9c/E1;
   - formale Freigaben AP1.1, AP2.1, AP3, AP7.4.
2. **AP9-Statusnachführung** (0,1 AT): README, `CLAUDE.md`, Protokoll; Ist-Aufwand AP9.
3. **S4 und OA-4** (0,35–0,6 AT): Prüfplan, Sichtprüfung durch den Auftraggeber an einem Termin. Begründung: Die
   Befunde bestimmen den Umfang von AP11.
4. **AP11** (1,0–2,5 AT): Regression als Basis, OP-6, OP-7, Befunde aus S4, gegebenenfalls OA-3. Danach erneute
   vollständige Regression.
5. **AP12** (1,0–1,5 AT): Installations- und Bedienungsdokumentation auf dem Stand nach AP11; Bildschirmaufnahmen;
   AP7.7 Kap. 10.6; Entscheidungsprotokoll.
6. **Schlussabnahme** der Transferarbeit: Abnahmeliste, Prüfsummen der geschützten Bereiche, Tag oder Commit des
   Abgabestands.
7. **Transferbericht**, ab Schritt 4 parallel möglich.
8. **Optional:** OP-9c/E1-Kurztest, falls Infrastruktur vorhanden. AP10 nur nach ausdrücklicher Freigabe.

Nicht empfohlen vor der Abgabe:
- neue Funktionen (OP-3 `--basis`, F2/F3);
- Eingriffe in `common/dpt.py`, das Datenbankschema oder die Bridge-Laufzeit ausserhalb klarer Fehlerbehebungen.

---

# Teil B – Zukunftsperspektive: weitere Bussysteme

> Teil B ist eine Analyse für ein mögliches **späteres** Projekt. Er ändert weder Umfang noch Anforderungen der
> Transferarbeit und legt keine Erweiterung fest.

## 5. Weitere Bussysteme der Gebäudeautomation

### 5.1 Belegte Fakten

| System | Belegte Angaben | Quelle |
|---|---|---|
| **BACnet** (ISO 16484-5), insbesondere BACnet/IP | Die KBOB (Koordinationskonferenz der Bau- und Liegenschaftsorgane der öffentlichen Bauherren) veröffentlicht eine «Empfehlung BACnet Anwendung» V2.0 (2021) und einen Leitfaden dazu. Institutionen wie die Universität Zürich und das Universitätsspital Zürich stützen eigene BACnet-Vorgaben darauf; Basel-Stadt wendet die KBOB-Empfehlung Gebäudetechnik an. BACnet/IP nutzt standardmässig UDP-Port 47808. Python-Bibliotheken: BACpypes3 und das darauf aufbauende BAC0; eine BAC0-Instanz ist selbst ein vollständiges BACnet-Gerät mit lokalen Objekten | [1], [2], [3], [4], [5], [6] |
| **Modbus TCP / RTU** | pymodbus bietet Client, Server und einen Simulator mit HTTP-Oberfläche; der 3.x-Simulator ist der aktuelle, ein 4.0-Simulator ist in Arbeit | [7], [8] |
| **DALI / DALI-2** (IEC 62386) | Norm für Lichtsteuerung, in Europa als EN 62386; bis 64 Geräte je Linie, 16 Gruppen, 16 Szenen (Herstellerangabe). Python-Bibliothek python-dali mit Treibern für USB-Schnittstellen (Hardware nötig) | [9], [10] |
| **M-Bus** (EN 13757) | Europäische Norm für die Fernauslesung von Verbrauchszählern, unter anderem Wärmezählern. pyMeterBus dekodiert Telegramme (EN 13757-3), unterstützt laut Projektseite aber kein Kodieren und Senden von Frames | [11], [12] |
| **LON / LonWorks** (ISO/IEC 14908) | Grosse installierte Basis im Gebäudebereich; einzelne Chips werden abgekündigt; die Migration erfolgt häufig über Gateways zu BACnet/IP (Herstellerangaben mit kommerziellem Interesse) | [13], [14] |

### 5.2 Bewertung [Einschätzung]

| System | Verbreitung und Einsatz (CH) | Eignung für Simulation | Pädagogischer Nutzen | Aufwand / Komplexität |
|---|---|---|---|---|
| **BACnet/IP** | hoch in HLK und Gebäudeleittechnik, besonders bei öffentlichen Bauherren (KBOB) | gut: rein softwareseitig, virtuelles Gerät mit BACpypes3/BAC0 möglich, kein Zusatzgerät nötig; Einschränkung: Port 47808 ist je Netzschnittstelle nur einmal belegbar, Broadcast/BBMD | **hoch**: Objektmodell (Analog/Binary Value, Properties), COV, Priority Array, Discovery; ergänzt KNX fachlich gut (Raum- und Feldebene gegenüber Automations- und Managementebene) | hoch |
| **Modbus TCP** | hoch bei Geräteschnittstellen (Wärmepumpen, Zähler, Lüftung, PV-Wechselrichter) | **sehr gut**: Server/Simulator mit pymodbus, nur TCP, beliebiger Port, mehrere Instanzen pro PC problemlos | mittel bis hoch: Register, Datentypen, Byte-Reihenfolge und Skalierung, Polling statt Ereignis | gering bis mittel |
| **Modbus RTU** | hoch im Feld (RS-485) | eingeschränkt: braucht serielle Schnittstelle oder virtuelle COM-Paare | mittel, inhaltlich wie Modbus TCP | mittel (Hardware oder Treiber) |
| **DALI-2** | hoch in der Beleuchtung | schlecht: ohne Hardware nur eigene Nachbildung des Busprotokolls; Integration in der Praxis oft über KNX- oder BACnet-Gateways | mittel (Gruppen, Szenen) | hoch (Hardware) bzw. mittel (nur nachgebildet) |
| **M-Bus** | hoch bei Wärme- und Wasserzählern | mittel: nur lesend sinnvoll; Simulation eines Zählers als Datenquelle möglich, Senden von Frames mit pyMeterBus nicht unterstützt | gering bis mittel (Energiemonitoring) | mittel |
| **LON** | rückläufig bei Neuanlagen, Bestand vorhanden | schlecht: Werkzeuge und Stacks überwiegend kommerziell | gering (Altanlagen, Migration) | hoch |

Weitere Systeme habe ich nur geprüft, wenn ein Projektbezug erkennbar war:
- **OPC UA** und reines **MQTT** sind keine Feldbusse. MQTT ist bereits die Integrationsschicht des Projekts.
- **EnOcean** (Funk) bräuchte Hardware.

Sie werden nicht empfohlen [Einschätzung].

## 6. Analyse der bestehenden Architektur

Grundlage: Quellcode unter `src/` (12 144 Zeilen Python), `docs/architektur/gesamtarchitektur.md`, Weboberfläche
`src/web/`. Nur gelesen.

### 6.1 Wichtige Vorbemerkung

Das Projekt **simuliert KNX nicht selbst**:
- Der **Hallenbad-Simulator** (`src/simulator/hallenbad.py`) simuliert die Anlage (Physik, Messwerte, Filterfehler)
  und spricht **nur MQTT**.
- Die **KNX-Seite** ist **KNX Virtual** (externes Programm mit ETS-Projekt).
- Die **Bridge** übersetzt zwischen MQTT und KNX.

Für jedes weitere Bussystem braucht es deshalb eine Entsprechung zu KNX Virtual: ein **virtuelles Feldgerät**.
- Bei Modbus und BACnet lässt es sich mit Python-Bibliotheken selbst bauen [7], [5].
- Bei DALI und M-Bus gibt es keine gleichwertige frei verfügbare Lösung [Einschätzung].

### 6.2 Protokollunabhängige Teile [Beleg]

| Bereich | Module | Bemerkung |
|---|---|---|
| Topic-Modell und Client-IDs | `common/topics.py` | `<basis>/team<n>/<rel>/set|status`, Online-Status, Client-ID-Regeln; ohne KNX-Bezug |
| MQTT-Grundlage | `common/mqtt_hilfe.py`, `bridge/mqtt_kanal.py` | Verbindung, Last Will, Abos, Retain-Regeln; protokollneutral |
| Broker, Einzelinstanz, Ergebnisformat | `common/broker.py`, `common/einzelinstanz.py`, `common/ergebnis.py` | neutral |
| Konfigurationsablage | `common/konfiguration.py` (atomares Speichern, lokale Pfade) | neutral; `BridgeKonfiguration` enthält aber `knx_host`, `knx_port`, `telegrammrate` |
| Team- und Prozessverwaltung | `dozent/teams.py`, `dozent/prozesse.py`, `dozent/windows_job.py` | neutral; verwaltet Simulatoren, nicht Bridges |
| MQTT-Monitor und Zustandsablage | `dozent/monitor.py` | neutral: Status-Topics und Bridge-Online-Status; die bekannten Topics kommen über die API aus dem Team-Mapping |
| Simulator | `simulator/hallenbad.py` | rein MQTT |
| Bridge-Bausteine ohne Protokoll | `bridge/sendewerk.py` (Warteschlange, Gültigkeit, Rate), `bridge/diagnose.py` (Ringpuffer, Zusammenfassung), `bridge/lebenszyklus.py` (Start- und Stoppreihenfolge), `bridge/einstellungen.py` (Teamordner) | im Kern wiederverwendbar; benannt und typisiert für KNX (`KnxBefehl`, «Telegramm») |

### 6.3 KNX-spezifische Teile und Kopplungen [Beleg]

| Kopplung | Ort | Wirkung |
|---|---|---|
| **Zuordnungsmodell** | `common/mapping.py` (`Zuordnung` mit `gruppenadresse`, `dpt`; `pruefe_gruppenadresse`; Richtungen `mqtt_zu_knx`/`knx_zu_mqtt`) | zentrale Kopplung; alle Schichten hängen davon ab |
| **Datentypen** | `common/dpt.py` (sechs DPT, xknx-Kodierung) | KNX-only |
| **Datenbankschema** | `common/datenbank.py`: Spalten `ga`, `dpt` mit `CHECK (dpt IN (…))` in `vorlage_eintraege` und `team_eintraege` | eine Erweiterung braucht eine **Schemamigration** (bisher 1→2→3 mit Sicherungskopie vorhanden) |
| **Austauschformat** | `common/import_export.py`, Format 1 mit `gruppenadresse`, `dpt` | Formatversion 2 nötig, Format 1 lesbar halten |
| **Engine** | `bridge/engine.py` (Tabelle je GA, `KnxBefehl`), `bridge/bausteine.py` (`bei_knx(ga, …)`) | Logik weitgehend generisch, Schnittstelle KNX-typisiert |
| **Bus-Kanal** | `bridge/knx_kanal.py` (xknx, eigener asyncio-Thread; E35: interne xknx-Schnittstelle, Versionsbindung 3.20.0) | vollständig KNX; Muster «eigener Thread + asyncio» übertragbar |
| **Vermittler** | `bridge/vermittler.py` | verbindet Kanäle und Engine; KNX-typisiert |
| **Bridge-Oberfläche** | `bridge/gui/` (KNX-Monitor, Zuordnungen mit GA) | KNX-Begriffe in der Darstellung |
| **Weboberfläche** | `web/app.js` (Mapping-Editor), `web/zustaende.js` (Spalten GA, DPT) | Darstellung und Eingabe KNX-spezifisch |
| **Einrichtung** | `bridge/__main__.py --einrichten --knx …`, `bridge.json` (`knx_host`, `knx_port`) | KNX-Parameter fest |

### 6.4 Antworten auf die Leitfragen

- **Schon protokollunabhängig:** MQTT-Vertrag und Topic-Modell, Broker, Team- und Prozessverwaltung, Simulator,
  Monitor und Zustandsanzeige (bis auf Spaltenbeschriftungen), Einzelinstanz, Konfigurationsablage, Grundmuster der
  Bridge (Kanäle, Sendewerk, Diagnose, Lebenszyklus).
- **KNX-zugeschnitten:** Zuordnungsmodell, DPT, Datenbankschema, Austauschformat, Engine-Schnittstelle, Bus-Kanal,
  Oberflächen, Einrichtung.
- **Hauptkopplung:** die Klasse `Zuordnung` mit Gruppenadresse und DPT. Sie geht durch alle Schichten, von der
  Datenbank über die Datei bis zur Engine und zu beiden Oberflächen.
- **Wiederverwendbar:**
  - unverändert: `topics`, `mqtt_hilfe`, `broker`, `einzelinstanz`, `konfiguration` (atomar), Dozenten-Verwaltung,
    Monitor;
  - als Muster bzw. mit Umbenennung: Sendewerk, Diagnose, Lebenszyklus, Engine-Logik.
- **Wo Adapter sinnvoll sind:** an der Stelle des heutigen `knx_kanal` plus `dpt`. Ein Adapter kapselt Verbindung,
  Adressierung, Kodierung und Empfangsmodell; beim Empfang liefert KNX Ereignisse, Modbus braucht Polling, BACnet
  bietet COV oder Polling.

## 7. Mögliche Zielarchitektur

### 7.1 Kritische Prüfung der Ausgangsidee

| Element der Ausgangsidee | Passt zur Implementierung? | Bewertung [Einschätzung] |
|---|---|---|
| gemeinsame Dozenten-Anwendung | **ja** | bereits protokollneutral bis auf den Mapping-Editor und die Spalten der Zustandsanzeige |
| gemeinsame Team- und Prozessverwaltung | **ja, teilweise** | Simulatoren werden verwaltet, Bridges nicht (sie laufen auf Team-PCs, E1); das sollte so bleiben |
| einheitliches internes Geräte- und Zustandsmodell | **nein, nicht direkt** | Heute gibt es kein Gerätemodell, sondern Zuordnungen «Topic ↔ Adresse/Datentyp». Ein Gerätemodell (Geräte mit Datenpunkten) wäre ein grosser Umbau von Datenbank, Format, Engine und beiden Oberflächen. Besser: Der **MQTT-Topic-Vertrag** ist das neutrale Zustandsmodell (er ist es heute schon), ergänzt um ein **verallgemeinertes Zuordnungsmodell**. Ein Gerätemodell kann später als Gruppierung darüber gelegt werden |
| separate Protokolladapter | **ja** | am besten als **getrennte Bridge-Prozesse je Protokoll** auf gemeinsamer Bibliothek, statt einer Bridge mit mehreren Protokollen gleichzeitig: einfacher zu testen, Fehler bleiben isoliert, und die KNX-Bridge bleibt unberührt |
| protokollspezifische Adressierung | **ja** | als Feld «Adresse» mit protokolleigener Prüfung (KNX `0/0/1`, Modbus `unit:typ:register`, BACnet `geraet:objekttyp:instanz:property`) |
| einheitliche Anzeige | **ja** | Zustandsanzeige über MQTT ist bereits neutral; die Spalten «Adresse» und «Datentyp» würden generisch |

### 7.2 Vorschlag: Komponenten

```
Dozenten-PC                                               Team-PC n (je Team, E1)
┌─────────────────────────────────────┐                   ┌──────────────────────────────────────────┐
│ Dozenten-Anwendung (gemeinsam)       │                   │ Bridge-Prozess je Protokoll              │
│  - Teams, Broker, Simulatoren        │                   │  ┌──────────────┐  ┌──────────────────┐   │
│  - Mapping-Verwaltung (generisch:    │  MQTT-Broker      │  │ MQTT-Kanal   │  │ Protokolladapter │   │
│    Protokoll, Adresse, Datentyp)     │◄──────────────────┤  │ (gemeinsam)  │  │ KNX | Modbus |   │   │
│  - Monitor, Zustände (generisch)     │  <basis>/team<n>/ │  └──────┬───────┘  │ BACnet …         │   │
└─────────────────────────────────────┘  <rel>/set|status │         │          └────────┬─────────┘   │
┌─────────────────────────────────────┐                   │  ┌──────▼──────────────────▼─────────┐    │
│ Anlagen-Simulatoren (MQTT, je Team)  │◄─────────────────►│  │ Engine (generisch) + Sendewerk     │    │
└─────────────────────────────────────┘                   │  │ + Diagnose + Lebenszyklus          │    │
                                                          │  └────────────────────────────────────┘    │
                                                          └──────────────────────┬───────────────────┘
                                                                                 │ Protokoll
                                                          ┌──────────────────────▼───────────────────┐
                                                          │ virtuelles Feldgerät je Protokoll         │
                                                          │ KNX Virtual | Modbus-Server (pymodbus) |  │
                                                          │ BACnet-Gerät (BACpypes3/BAC0)             │
                                                          └──────────────────────────────────────────┘
```

### 7.3 Schnittstellen (konzeptionell)

| Schnittstelle | Inhalt |
|---|---|
| **Adapter ↔ Engine** | `verbinden()`, `trennen()`, `senden(adresse, wert)` mit echtem Ergebnis, Ereignis `empfangen(adresse, wert, zeit)`, Ereignis `verbindung(bool)`; Adapter mit Polling melden Wertänderungen als Ereignisse |
| **Adressierung** | je Protokoll: `pruefe_adresse(text)` und `normalisiere(text)` |
| **Datentyp** | je Protokoll: `mqtt_zu_wert`, `wert_zu_mqtt`, `kodieren`, `dekodieren`; heute `common/dpt.py` für KNX |
| **Zuordnung (verallgemeinert)** | `bezeichnung, topic, protokoll, adresse, datentyp, richtung, uebersetzung, aktiv`; Richtungen neutral benannt (`mqtt_zu_bus`, `bus_zu_mqtt`, `bidirektional`) |
| **Austauschformat** | Formatversion 2 mit `protokoll`; Format 1 wird als KNX gelesen |
| **Datenbank** | Schemaversion 4: Spalten `protokoll`, `adresse`, `datentyp`; Migration aus `ga`/`dpt` mit Sicherungskopie (Verfahren wie 1→2→3) |

### 7.4 Datenflüsse

- **Befehl:** Simulator oder Übung veröffentlicht `…/team<n>/<rel>/set` → MQTT-Kanal → Engine (Zuordnung nach
  Topic) → Sendewerk → Adapter → virtuelles Feldgerät.
- **Rückmeldung:** Feldgerät → Adapter (Ereignis bzw. Polling) → Engine (Zuordnung nach Adresse) →
  `…/team<n>/<rel>/status` → Dozenten-Monitor und Zustände.
- **Konfiguration:** Dozenten-Anwendung exportiert das Team-Mapping (Format 2) → die Bridge übernimmt es atomar
  (E15), wie heute.

### 7.5 Risiken der Zielarchitektur [Einschätzung]

- **Polling-Modell:**
  - Modbus und teilweise BACnet kennen keine Ereignisse wie KNX.
  - Pollintervall, Lastgrenzen und «Wertänderung» müssen neu definiert werden.
  - Die Sendewerk-Regeln (Gültigkeit, Rate) passen nur teilweise.
- **Datentypen:**
  - Bei Modbus gibt es keine Typinformation auf dem Bus.
  - Skalierung, Byte- und Wortreihenfolge müssen pro Zuordnung angegeben werden.
  - Das vergrössert Validierung und Oberfläche.
- **BACnet-Netz:**
  - Port 47808 und Broadcasts verhindern mehrere BACnet-Geräte auf einem PC ohne zusätzliche Massnahmen
    (andere Ports, BBMD, Foreign Device).
  - Für den Mehrteambetrieb gilt deshalb Ähnliches wie G1. Das ist vor einer Umsetzung zu prüfen.
- **Bibliotheken:** Die Kompatibilität von pymodbus und BACpypes3 mit Python 3.14 ist **nicht geprüft**. Nötig wäre
  ein Machbarkeitstest wie AP1.4.
- **Regression:** Die Verallgemeinerung von Modell, Schema und Format berührt Komponenten, die in der Transferarbeit
  abgeschlossen und geschützt sind. Deshalb gehört sie in ein separates Projekt auf eigenem Branch oder Stand.

## 8. Erweiterungsreihenfolge und Aufwand

### 8.1 Bewertungsmatrix [Einschätzung]

Skala: 1 = ungünstig, 5 = günstig.

| Kriterium | Modbus TCP | BACnet/IP | M-Bus | DALI-2 | LON |
|---|:-:|:-:|:-:|:-:|:-:|
| geringer technischer Aufwand | 4 | 2 | 3 | 2 | 1 |
| Wiederverwendung vorhandener Komponenten | 4 | 3 | 3 | 2 | 2 |
| Simulatoren und Testwerkzeuge verfügbar | 5 | 4 | 2 | 1 | 1 |
| geringes Integrationsrisiko | 4 | 2 | 3 | 2 | 1 |
| pädagogischer Mehrwert | 3 | 5 | 2 | 3 | 1 |
| **Summe** | **20** | **16** | **13** | **10** | **6** |

### 8.2 Empfohlene Reihenfolge [Einschätzung]

1. **Grundlagen und Machbarkeit** (Voraussetzung):
   - Machbarkeitstest der Bibliotheken unter Python 3.14;
   - verallgemeinertes Zuordnungsmodell, Format 2, Schemamigration;
   - Adapter-Schnittstelle, wobei KNX als erster Adapter ohne Verhaltensänderung bleibt;
   - Oberfläche generisch.
2. **Modbus TCP als Pilot:**
   - Begründung: geringstes Risiko, sehr gute Testwerkzeuge (pymodbus-Server, mehrere Instanzen je PC).
   - Er prüft die Adapter-Schnittstelle einschliesslich Polling, bevor die komplexere BACnet-Integration beginnt.
3. **BACnet/IP:**
   - fachlich wichtigstes Ziel für die Schweiz (KBOB [1], [2]) mit dem grössten Lerngewinn;
   - vorher die Netzfrage (Port 47808, mehrere Teams) gezielt prüfen.
4. **M-Bus** nur lesend, als Zählerquelle für Energiemonitoring; geringe Priorität.
5. **DALI-2** nur mit Hardware oder über ein Gateway; eigene Abklärung.
6. **LON** nicht empfohlen.

BACnet/IP und Modbus TCP sind damit **nicht gesetzt**. Die Reihenfolge Modbus vor BACnet ist eine Risikoabwägung:
Wer den pädagogischen Nutzen höher gewichtet, kann BACnet vorziehen und nimmt ein höheres Integrationsrisiko in Kauf.

### 8.3 Grobe Aufwandsschätzung

> **Unverbindliche Planungsschätzungen** auf Basis der bisherigen Projekterfahrung: AP7 Bridge und AP6 Mapping-
> Verwaltung mit vielen Etappen und Realtests. Sie ersetzen kein Konzept.

| Etappe | Inhalt | AT |
|---|---|---:|
| MP-0 Machbarkeit | Bibliotheken unter Python 3.14 (pymodbus, BACpypes3/BAC0), virtuelle Geräte, BACnet-Netzfrage | 1–2 |
| MP-1 Grundlagen | Zuordnungsmodell, Format 2, Schema v4 mit Migration, Adapter-Schnittstelle, KNX-Adapter ohne Verhaltensänderung, Oberflächen generisch, Regression | 4–7 |
| MP-2 Modbus TCP | Adapter (Polling), Datentypen und Skalierung, virtuelles Gerät, Tests offline und real, Dokumentation | 3–6 |
| MP-3 BACnet/IP | Adapter (Lesen/Schreiben, COV oder Polling, Priority), virtuelles Gerät, Mehrteam-Netzlösung, Tests, Dokumentation | 7–12 |
| **Summe bis BACnet/IP** | | **15–27** |
| M-Bus lesend | Adapter, simulierte Zählerquelle | 3–5 |
| DALI-2 | abhängig von Hardware bzw. Gateway | 5–10 |
| LON | nicht geschätzt (nicht empfohlen) | – |

Die Bezeichnungen MP-0 bis MP-3 sind **Arbeitstitel** dieser Analyse. Sie sind keine angelegten Arbeitspakete.

Zum Vergleich: Eine Erweiterung bis BACnet/IP würde den Restaufwand der Transferarbeit (Kapitel 3.7) deutlich
übersteigen. Sie passt nicht in den Zeitrahmen bis zur Abgabe am 15.01.2027 [Einschätzung].

## 9. Abgrenzung Transferarbeit und Zukunftsprojekt

| | Transferarbeit (KNX) | Mögliches Folgeprojekt (Multi-Protokoll) |
|---|---|---|
| **Umfang** | wie freigegeben: AP0–AP12, Soll-Ziele S1–S6, AP10 als Kann | eigenständig; Ziele erst nach separatem Auftrag |
| **Budget** | 28 AT ab 07.12.2026, technische Obergrenze 30 AT | eigenes Budget, nicht aus der Transferarbeit |
| **Stand** | Abgabestand mit Tag oder Commit nach der Schlussabnahme einfrieren | beginnt auf eigenem Branch bzw. in eigenem Repository ab dem Abgabestand |
| **Anforderungen** | keine neuen Anforderungen aus Teil B | eigene Anforderungs- und Architekturdokumente, eigenes Entscheidungsprotokoll |
| **Schutz** | Teil B ändert nichts an `src/`, `config/`, `tests/`, Schema oder Status | darf Schema und Format nur über Migration ändern; KNX-Verhalten über Regressionstests sichern |
| **Dokumentation** | dieser Bericht ist nur eine Perspektive; im Transferbericht höchstens als Ausblick | eigener Ordner oder eigenes Repository |

Empfehlung [Einschätzung]:

1. Transferarbeit abschliessen und abnehmen.
2. Abgabestand markieren.
3. Erst danach über ein Folgeprojekt entscheiden, gegebenenfalls mit MP-0 als kleinem, separat freigegebenem
   Einstieg.

## 10. Offene Entscheidungen und Empfehlungen

### 10.1 Entscheide zur Transferarbeit (Auftraggeber)

| Nr. | Entscheid | Empfehlung |
|---|---|---|
| A-1 | AP9-Status in README, `CLAUDE.md` und Protokoll auf «abgeschlossen» nachführen; Ist-Aufwand AP9 erfassen | ja, als kleiner Dokumentationsschritt |
| A-2 | Budgetfragen: 30 AT inklusive geleistetem Aufwand? Dokumentation enthalten? Aufteilung der 28 AT? Umrechnung Stunden in AT? | vor AP11 klären |
| A-3 | OP-2/OP-9a/OP-9b (G1) als dokumentierte Einschränkung endgültig akzeptieren | akzeptieren |
| A-4 | OP-9c/E1: freiwilliger Kurztest mit zwei PCs oder Annahme belassen | Kurztest nur bei vorhandener Infrastruktur |
| A-5 | OP-9d und AP7.7 Kap. 10.5: akzeptieren oder Netzunterbruchtest | akzeptieren |
| A-6 | OP-3: Option `--basis` oder Dokumentation | dokumentieren (AP12) |
| A-7 | OP-5: F2/F3 zurückstellen; D5 (`bewertung/` in `.gitignore`) ja oder nein | F2/F3 zurückstellen; D5 entscheiden |
| A-8 | OA-3: umsetzen (AP11) oder als bekanntes Verhalten dokumentieren | dokumentieren |
| A-9 | S4 und OA-4: Prüftermin mit dem Auftraggeber | vor AP11 |
| A-10 | Formale Freigaben AP1.1, AP2.1, AP3, AP7.4 | gesammelt bei der Schlussabnahme |
| A-11 | Freigabe AP11 und AP12 (je mit Vorschlag) | in der Reihenfolge von Kapitel 4 |

### 10.2 Entscheide zur Zukunftsperspektive (später)

| Nr. | Entscheid | Empfehlung |
|---|---|---|
| B-1 | Ob überhaupt ein Folgeprojekt Multi-Protokoll gestartet wird | erst nach Abnahme der Transferarbeit |
| B-2 | Ort: Branch im bestehenden oder eigenes Repository | eigenes Repository oder Branch ab dem Abgabestand |
| B-3 | Gewichtung Risiko gegen pädagogischen Nutzen: Modbus TCP oder BACnet/IP zuerst | Modbus TCP als Pilot, BACnet/IP als Hauptziel |
| B-4 | Zielmodell: verallgemeinerte Zuordnungen (empfohlen) oder Gerätemodell | verallgemeinerte Zuordnungen, Gerätemodell später als Gruppierung |
| B-5 | Freigabe eines Machbarkeitstests MP-0 | als erster, kleiner Schritt eines allfälligen Folgeprojekts |

## 11. Quellen

Externe Quellen, abgerufen am 09.12.2026 über eine Websuche. Herstellerquellen sind als solche gekennzeichnet; Normen
wurden nicht im Originaltext eingesehen.

1. KBOB: Empfehlung BACnet Anwendung, V2.0 (2021).
   <https://www.kbob.admin.ch/dam/it/sd-web/znxVmQA1JG7b/20211130_KBOB-Empfehlung_BACnet_2021_V2.0_Publikation_DE.pdf>
2. KBOB: Leitfaden BACnet, V2.0 (2021).
   <https://www.kbob.admin.ch/dam/it/sd-web/LSX6RISeLkok/20211201_KBOB-Leitfaden_BACnet_2021_V2.0_Publikation_DE.pdf>
3. Universität Zürich: Richtlinie BACnet Vorgaben UZH, V 2025.1.
   <https://www.ib.uzh.ch/dam/jcr:4fdcebab-3703-4042-b9ca-d65fabe43585/Richtlinie_BACnet_Vorgaben%20UZH_V_2025_1.pdf>
4. Universitätsspital Zürich: BACnet-Vorgaben V1 (2023).
   <https://www.usz.ch/app/uploads/2023/11/K7_23_7_MB2-BACnet-Vorgaben-V1.pdf>
5. BACpypes3, Dokumentation. <https://bacpypes3.readthedocs.io/>
6. BAC0, Dokumentation und Repository. <https://bac0.readthedocs.io/>, <https://github.com/ChristianTremblay/BAC0>
7. pymodbus, Dokumentation. <https://pymodbus.readthedocs.io/>
8. pymodbus, Simulator 3.x. <https://pymodbus.readthedocs.io/en/v3.8.6/source/simulator.html>
9. WAGO (Hersteller): DALI. <https://www.wago.com/global/dali>
10. python-dali, Repository. <https://github.com/hasseb/python-dali>
11. EN 13757 (Übersicht). <https://en.wikipedia.org/wiki/EN_13757>
12. pyMeterBus, Projektseite. <https://pypi.org/project/pyMeterBus/0.7.0>
13. BACnet International: BACnet and LonWorks – A White Paper.
    <https://bacnet.org/wp-content/uploads/sites/4/2022/06/BACnet-and-LonWorks®_-A-White-Paper.pdf>
14. FieldServer (Hersteller): LonWorks Phase-Out.
    <https://blog.fieldserver.com/lonworks-phase-out-how-to-manage-transition-without-disruption/>

Weitere Fundstellen wie der Kanton Basel-Stadt [Richtlinie Gebäudeautomation] und Siemens (M-Bus) wurden nur als
Bestätigung herangezogen; die zentralen Aussagen stützen sich auf die Quellen 1–14.

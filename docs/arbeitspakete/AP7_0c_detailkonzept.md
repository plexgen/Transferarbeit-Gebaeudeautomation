# AP7.0c – Detailkonzept KNX-MQTT-Bridge

| | |
|---|---|
| **Arbeitspaket** | AP7 KNX-MQTT-Bridge, Teilschritt 7.0c (Detailkonzept) |
| **Status** | **Fassung 8 zur endgültigen Prüfung:** Entscheide F0–F10, F-A bis F-G, P1–P4 und O-1 bis O-8 verbindlich eingearbeitet; P2 präzisiert (Abhängigkeit Fahr-/STOP-Befehle inkl. Gegenfall T-AB-11, Überlast-Schwelle, vollständige Zählerbilanz). Fassung 6: Überlastmodell 7.5 geprüft (Modell des Sendewerks rekonstruiert, Herleitung präzisiert, Fall `q ≤ r · g` ergänzt, Stoss- und Simulationswerte korrigiert; Schwelle unverändert). Fassung 7: Bedeutung der Schwelle als Grenzwert präzisiert (Verhalten unter, genau auf und über der Grenze), Vergleichswerte `T` = 20 s eindeutig zugeordnet; Grundformel unverändert. Fassung 8: Aussagen zur Phasenlage und zum Prüfumfang der Simulation auf das tatsächlich Geprüfte begrenzt. Noch nicht freigegeben. Keine Implementierung, keine Änderung an Code, Tests oder bestehenden Dokumenten |
| **Datum** | 23.11.2026 (Erstfassung; Überarbeitungen F0–F10, F-A–F-G/P1–P4, O-1–O-8/P2, Korrekturen Fassung 5); 24.11.2026 (Fassung 6: Prüfung Überlastmodell; Fassung 7: Grenzfall der Schwelle, Zahlenkonsistenz; Fassung 8: Phasenlage, Prüfumfang) |
| **Ausgangsstand** | `main` = `origin/main` = `ece9700` (AP6 5d-3c); unversioniert: diese Datei und `config/test/KNX Virtual Schalter.knxproj` |
| **Grundlagen** | Gesamtarchitektur, Entscheidungsprotokoll (E1–E19, P1–P11), AP1.4, AP3, AP6 (Format 1, O8), Original-Bridge (nur gelesen), K4-Nachweis AP7.0b, Entscheide des Auftraggebers vom 23.11.2026 |

**Kennzeichnung:**
- **[E]** verbindlich beschlossen (durch den Auftraggeber oder bestehende Entscheide);
- **[V]** technischer Vorschlag, wird mit der Freigabe dieses Konzepts bzw. des jeweiligen Schritts verbindlich;
- **[O]** noch offen bzw. technische Grenze mit Vorschlag zur späteren Freigabe (Kapitel 11.3).

**Namenskonflikt:** Die Präzisierungen **P1–P4** dieses Konzepts sind nicht identisch mit den Punkten P1–P11
des Entscheidungsprotokolls. Im Entscheidungsprotokoll erhalten sie mit C5 eigene Nummern (F-A).

---

## 0. Grundsatzentscheidung und drei Ebenen [E]

Verbindlich beschlossen durch den Auftraggeber (23.11.2026):

- Die aktuelle ETS-Anlage und die Zuordnungen der Original-Bridge sind **ausschliesslich Testmaterial**.
- Sie sind **kein** zukünftiger Standard.
- Im Bridge-Kern werden **keine festen Schüler-Gruppenadressen** und **keine festen Schüler-MQTT-Topics** hinterlegt.
- Jedes Team erhält seine eigenen Zuordnungen über die Mapping-JSON-Datei; für dieselbe Funktion dürfen
  Teams unterschiedliche Gruppenadressen, Topics und Übersetzungen verwenden.
- Den zukünftigen Standard legt **ausschliesslich der Auftraggeber** zu einem späteren Zeitpunkt fest.

| Ebene | Inhalt | Ort |
|---|---|---|
| **A – Testkonfiguration** | ETS-Projekt `config/test/KNX Virtual Schalter.knxproj` (GA 0/0/1–0/0/14), Topics und Befehlswörter der Original-Bridge, Testbasis `B-TGA-23-T-a` | nur Testdaten: Testprofil (Mapping-Datei), Testfälle, Beispiel-Konfiguration – **nie im Bridge-Kern**; ausdrücklich als Testmaterial gekennzeichnet (F-E) |
| **B – künftiger Standard** | verbindliche Adressen, Topics, Befehlswörter, Zuordnungen der Lernplattform | später als Mapping-Vorlagen der Dozenten-Anwendung (AP6); **nicht Teil von AP7** |
| **C – generische Bridge** | Kern, der jede gültige Mapping-Datei ausführt | `src/bridge/`, `src/common/` |

---

## 1. Ziel und Abgrenzung von AP7

**Ziel:** Eine Bridge pro Team-PC (E1), die MQTT und KNX über eine teambezogene, validierte und
neustartfeste Mapping-Konfiguration verbindet (E3, E4, E15), die Funktionen der Original-Bridge
**konfigurierbar** abbilden kann (F0), eine minimale Oberfläche bietet (F5) und Fehler verständlich meldet.

| Im Umfang | Nicht im Umfang |
|---|---|
| generischer Bridge-Kern: MQTT, KNX, Mapping-Engine, DPT, Übersetzungen | Festlegung des künftigen Standards (Ebene B) |
| `bridge.json` und aktive Mapping-Konfiguration (E15) | Änderungen an Simulator und Simulator-Topics (E7.1, F1) |
| Anpassungen in `common` für F2/F-F, F3/F-B, F6, F8/F-G/P2, F10 (Schritt 7.1) | Live-Verteilung von Mappings über MQTT (E4) |
| Schnittstelle für Funktionsbausteine (P4) | konkrete Funktionsbausteine, z. B. Fahrzeit-/Positionsberechnung (F4) |
| Testprofil der Original-Funktionen (Ebene A) und Regression | Client-ID-Regel für Simulator und Dozenten-Anwendung (F-C) |
| minimale Oberfläche: Verbindungsstatus, Zuordnungsübersicht, Telegrammmonitor (F5) | weitere Bedienfunktionen (F5); Zusammenfassen schneller Wertfolgen (F-D) |
| Ratenbegrenzung, Warteschlange mit Gültigkeitsdauer (F8, F-G, P2) | Änderung am ETS-Testprojekt (F7) |
| Tests: Unit, MQTT, KNX Virtual, mehrere Teams, Fehler, sechs DPT, AP6-Rückwärtskompatibilität (P3) | AP8, AP9, AP10, Zugangsdaten/TLS (E12) |

---

## 2. Beschlossene Entscheide [E]

### 2.1 Architekturentscheide F0–F10 (23.11.2026)

| Nr. | Entscheid | Folgen im Konzept |
|---|---|---|
| **F0** | Neubau eines generischen Bridge-Kerns in `src/bridge/`, keine einfache Kopie der Original-Bridge; bestehende Funktionen werden erhalten und in die neue Architektur überführt | Kapitel 4, 8; Gesamtarchitektur 1.1/1.2 nachführen (C5) |
| **F1** | Bridge-Topics bleiben `<basis>/team<n>/<rel>/set|status`; kein `hallenbad`-Segment; Simulator-Topics getrennt und unverändert | `common.topics` bleibt für Bridge-Topics unverändert; `hallenbad`, `simulator`, `bridge` bleiben als erstes Segment reserviert (strukturell, nicht testbezogen) |
| **F2** | Eindeutige MQTT-Client-ID mit höchstens 23 Zeichen, je Team eindeutig; Hash zur Kollisionsvermeidung erlaubt | Format F-F (Kapitel 3.4) |
| **F3** | Eine Funktion kann eine separate Schalt-GA und Status-GA verwenden, die auf dasselbe MQTT-Topic abgebildet werden; getrennte Übertragungsrichtungen; bestehende Daten nicht stillschweigend inkompatibel machen | Topic-Regeln 3.1; Format 1 und Schema 1 bleiben; Rückkopplungsschutz P1 |
| **F4** | Beschattungs-Feedback zunächst direkt weiterleiten; keine Fahrzeit-/Positionsberechnung in der ersten Umsetzung; spätere Ergänzung möglich | generische `knx_zu_mqtt`-Zuordnung; Schnittstelle P4 (Kapitel 4.3) |
| **F5** | Erste Oberfläche minimal: Verbindungsstatus, Zuordnungsübersicht, Telegrammmonitor | Kapitel 8.5 |
| **F6** | KNX-Leseabfragen beim Start standardmässig deaktiviert; Status-GA nicht zwingend lesbar; spätere konfigurierbare Startabfrage möglich | `bridge.json` `startabfrage` = `false` (Kapitel 9.2) |
| **F7** | Keine Änderung am ETS-Testprojekt; fehlende Testmöglichkeit für DPT 5.003 bleibt dokumentiert; eine Test-GA kann später separat freigegeben werden | Kapitel 9.3 |
| **F8** | Konfigurierbare Begrenzung der Telegrammrate mit Schutz gegen Telegrammfluten, ohne normale Kommunikation zu beeinträchtigen | Kapitel 7.3 (mit F-G, P2) |
| **F9** | Dimm-Schritte 1–7 gemäss `common.dpt` | keine Änderung |
| **F10** | Keine pauschal reservierten GA/Topics aus der Testanlage; Konflikte anhand der geladenen Konfiguration, abhängig von Richtung und Funktion; E16 bleibt verbindlich | `EINGEBAUTE_GA`/`EINGEBAUTE_TOPICS` und deren Prüfung entfallen (C1) |

### 2.2 Entscheide F-A bis F-G (23.11.2026)

| Nr. | Entscheid | Umsetzung im Konzept |
|---|---|---|
| **F-A** | F0–F10 werden nach Freigabe des Konzepts ins Entscheidungsprotokoll aufgenommen; Nummerierung und Dokumentation gemeinsam mit C5 | C5 in Schritt 7.1; Nummerierung ab E20 (O-7) |
| **F-B** | Unterschiedliche Übersetzungstabellen innerhalb eines F3-Paars ergeben einen **Hinweis**, keinen Fehler | Hinweisregel H1 (Kapitel 3.1) |
| **F-C** | 23-Zeichen-Regel für Simulator- und Dozenten-Client-IDs wird separat behandelt; nicht Teil von AP7 | Kapitel 3.4 (nur Befund) |
| **F-D** | Schnelle Folgen von Prozent-/Winkelwerten werden in der ersten Umsetzung nicht zusammengefasst; Architektur bleibt für eine spätere Ergänzung offen | Kapitel 7.3 (Erweiterungsstelle im Sendewerk) |
| **F-E** | ETS-Testdatei mit dem **ersten AP7-Commit** ins Repository; Testprofil, sobald erstellt, **spätestens in AP7.6**; beides ausdrücklich als Testmaterial gekennzeichnet | Kapitel 12 (Schritte 7.1 und 7.6); Kennzeichnung `config/test/LIESMICH.md` (O-8) |
| **F-F** | Client-ID-Format `ga-t<n>-br-<8 Hex>`; Eindeutigkeit für Teams 1–10 und lange Basispräfixe testen | Kapitel 3.4, Tests 3.6 |
| **F-G** | 20 KNX-Telegramme/s und 100 ausstehende Befehle als **konfigurierbare Startwerte**; keine unveränderlichen Grenzen | Kapitel 7.3 |

### 2.3 Präzisierungen P1–P4 (23.11.2026)

| Nr. | Präzisierung | Umsetzung |
|---|---|---|
| **P1** | Strikte Trennung `/set` – `/status`; ein von KNX empfangener Status wird nie erneut als Schaltbefehl an KNX gesendet, auch nicht bei F3-Paaren | Kapitel 6.3; Tests T-P1-1 bis T-P1-7 (Kapitel 10) |
| **P2** | Warteschlange mit konfigurierbarer Grösse (Startwert 100) **und** konfigurierbarer Gültigkeitsdauer; abgelaufene Befehle verwerfen und protokollieren; bei voller Warteschlange ablehnen und protokollieren; Reihenfolge erhalten; keine automatischen Wiederholungen; verspätete Fahrbefehle für Rollläden/Jalousien nicht unkontrolliert ausführen. **Ergänzt:** Ein STOP-Befehl, der zu einem verworfenen oder abgelaufenen Fahrbefehl gehört, wird nicht isoliert ausgeführt; zusammengehörige Befehle werden erkannt und behandelt; keine allgemeine STOP-Priorisierung. Die Wechselwirkung von Rate, Warteschlange und Gültigkeit ist transparent (Diagnose, Zähler) und testbar | Kapitel 7.3–7.5; Tests T-P2, T-AB, T-LAST (Kapitel 10) |
| **P3** | AP6-Rückwärtskompatibilität mit konkreten Regressionstests und Abnahmekriterien **nachweisen** (sieben Punkte) | Kapitel 3.5, 3.6 |
| **P4** | Schnittstelle für Funktionsbausteine konkret dokumentieren; Bausteine selbst in AP7 nur, falls benötigt | Kapitel 4.3 |

### 2.4 Entscheide zu den bisherigen offenen Fragen O-1 bis O-8 (23.11.2026)

| Nr. | Entscheid | Umsetzung im Konzept |
|---|---|---|
| **O-1** | Hinweise aus H1 werden **nicht** in die Dozenten-Oberfläche integriert; spätere separate Behandlung | Kapitel 3.1 |
| **O-2** | Standard-Gültigkeitsdauer 2,0 s, konfigurierbar | Kapitel 7.1, 7.3 |
| **O-3** | Wertebereiche: Telegrammrate 1–50/s, Warteschlange 1–1000, Gültigkeit 0,5–30 s; alle drei konfigurierbar | Kapitel 7.3 |
| **O-4** | Keine generelle STOP-Priorisierung; Abhängigkeiten zwischen Fahr- und STOP-Befehlen werden beachtet | Kapitel 7.4 |
| **O-5** | Aktivierung von Funktionsbausteinen erst entscheiden, wenn ein konkreter Baustein benötigt wird; keine vorzeitige Änderung des Mapping-Formats | Kapitel 4.3 |
| **O-6** | Parameter `eingebaute_pruefen` wird vollständig entfernt | C1 (Kapitel 3.3) |
| **O-7** | Neue Architekturentscheide ab **E20**; F0–F10 und P1–P4 werden zusammen mit C5 dokumentiert | C5 (Kapitel 3.3) |
| **O-8** | `config/test/LIESMICH.md` kennzeichnet das Testmaterial; die Datei wird erst im freigegebenen AP7.1 erstellt | C6 (Kapitel 3.3) |

Weiterhin verbindlich: E1–E19 (insbesondere E2, E3, E4, E7/E7.1, E12, E13, E15, E16), Leitplanke 4
(Broker-/KNX-Einstellungen erst nach Neustart), Grenzen aus O8 (≤ 1 MB, ≤ 500 Zuordnungen), Format 1.

---

## 3. Auswirkungen auf `common` und AP6

### 3.1 Konflikt- und Hinweisregeln (F3, F10, F-B)

Grundsatz [E]: Konflikte werden **nur** aus der geladenen Konfiguration abgeleitet, abhängig von Richtung und
Funktion; inaktive Zuordnungen werden nicht berücksichtigt (wie bisher).

Begriffe je Zuordnung: **sendet** = Richtung `mqtt_zu_knx` oder `bidirektional` (verarbeitet `…/set`);
**meldet** = Richtung `knx_zu_mqtt` oder `bidirektional` (veröffentlicht `…/status`).

**Fehler** (Konfiguration wird abgelehnt) [E: Grundsatz F3/F10 · V: Regelwerk im Einzelnen]:

| Regel | Fall | Ergebnis | bisher |
|---|---|---|---|
| R-T1 | höchstens **eine** sendende Zuordnung pro Topic | zwei sendende auf demselben Topic → Fehler (ein `…/set` wäre mehrdeutig) | Fehler (strenger: jedes doppelte Topic) |
| R-T2 | höchstens **eine** meldende Zuordnung pro Topic | zwei meldende auf demselben Topic → Fehler (zwei Quellen für einen `…/status`) | Fehler |
| R-T3 | **F3-Paar:** genau eine nur sendende (`mqtt_zu_knx`) + genau eine nur meldende (`knx_zu_mqtt`) Zuordnung auf demselben Topic | **erlaubt**, wenn beide denselben DPT haben; GA dürfen verschieden sein (Schalt-GA + Status-GA); verschiedener DPT → Fehler | Fehler («Topic bereits verwendet») |
| R-T4 | `bidirektional` + weitere aktive Zuordnung auf demselben Topic | Fehler (die bidirektionale belegt beide Rollen) | Fehler |
| R-G1 | gleiche GA nur mit gleichem DPT | unverändert | gleich |
| R-G2 | mehrere meldende Zuordnungen von derselben GA auf **verschiedene** Topics | erlaubt (Verteilung eines Status) | erlaubt |
| R-G3 | mehrere sendende Zuordnungen von **verschiedenen** Topics auf dieselbe GA | erlaubt (z. B. Einzel- und Zentralbefehl) | erlaubt |
| R-U | Übersetzungen je Zuordnung nach E16 (mehrdeutig nur bei `mqtt_zu_knx`) | unverändert | gleich |
| R-B1 | eindeutige Bezeichnungen | unverändert | gleich |
| ~~P7~~ | Überschneidung mit `EINGEBAUTE_GA`/`EINGEBAUTE_TOPICS` | **entfällt** (F10) | Fehler |

**Hinweise** (Konfiguration bleibt gültig, wird angezeigt bzw. protokolliert):

| Regel | Fall | Status |
|---|---|---|
| H1 | F3-Paar mit unterschiedlichen Übersetzungstabellen (einschliesslich: nur eine der beiden hat eine Übersetzung) | [E] F-B |

Technische Umsetzung [V]: neue Funktion `common.mapping.hinweise(konfig) -> list[str]`, **getrennt** von
`pruefe_konfiguration`. Damit bleiben Rückgabe und Verhalten von `pruefe_konfiguration`/`validiere` für AP6
unverändert (nur weniger Fehler). Hinweise werden für gültige Konfigurationen geliefert; die Bridge zeigt sie in
der Zuordnungsübersicht und im Protokoll. In der Dozenten-Oberfläche werden Hinweise **nicht** angezeigt
[E, O-1]; eine Integration wird später separat behandelt.

### 3.2 Rückwärtskompatibilität [V – Befund]

| Bereich | Wirkung | Kompatibel? |
|---|---|---|
| Format 1 (`import_export`) | keine Feld- oder Strukturänderung; Formatversion bleibt 1 | ja |
| bestehende Dateien und Datenbankinhalte | Regeln werden nur **gelockert** (R-T3, F10) – alles bisher Gültige bleibt gültig (Nachweis A1/A2) | ja |
| Datenbank-Schema 1 | eindeutig ist nur `(…, bezeichnung)`; keine Topic-Eindeutigkeit in der Datenbank → keine Schemaänderung | ja |
| AP6-Vergleich/Status (`dozent/mappings`) | Schlüssel ist die Bezeichnung, nicht das Topic | ja, unverändert (Nachweis A5) |
| AP6-Oberfläche | zeigt Fehler aus Python; neue Regeln wirken ohne JS-Änderung | ja |
| `bridge.json` | neue Felder optional mit Standardwerten → bestehende Dateien bleiben gültig. `pruefe_bridge_konfiguration` lehnt unbekannte Felder ab: eine **neue** `bridge.json` mit neuen Feldern würde von älteren Programmständen abgelehnt | rückwärts ja; vorwärts nein (bewusst, gemeinsamer Programmstand) |
| Mapping-Dateien mit F3-Paar oder Adressen 0/0/1–0/0/15 in älteren Programmständen (≤ `ece9700`) | würden dort abgelehnt | vorwärts nein; Hinweis bei Freigabe (R2) |
| Simulator | nicht betroffen (Nachweis A7) | ja |

### 3.3 Erforderliche Anpassungen (Schritt AP7.1, nach Freigabe)

| Nr. | Datei | Anpassung | Auswirkung auf AP6 |
|---|---|---|---|
| C1 | `src/common/mapping.py` | `EINGEBAUTE_GA`, `EINGEBAUTE_TOPICS` und Prüfung P7 entfernen; Parameter `eingebaute_pruefen` vollständig entfernen ([E] O-6; alle Aufrufer in `datenbank.py`, `import_export.py`, `dozent/mappings.py` nutzen den Standardwert); Docstring nachführen (F10) | Adressen/Topics der Testanlage werden nicht mehr abgelehnt |
| C2 | `src/common/mapping.py` | Topic-Regeln R-T1–R-T4; verständliche Meldungen mit Zuordnungsnummer und Rolle, z. B. «Topic «X» hat bereits eine sendende Zuordnung (Nr. 2)»; neue Funktion `hinweise()` (H1, F-B) | F3-Paare werden in Editor, Prüfen, Speichern, Import, Export und Zuweisen akzeptiert |
| C3 | `src/common/topics.py` | **additiv** `bridge_client_id(team, basis)` nach F-F; bestehende `client_id` unverändert (Simulator, Dozenten-Anwendung; F-C) | keine |
| C4 | `src/common/konfiguration.py` | `BridgeKonfiguration` **additiv** um `startabfrage`, `telegrammrate`, `warteschlange_max`, `gueltigkeit_s` erweitern (Kapitel 7.1, 7.3), mit Standardwerten und Prüfung der Wertebereiche (O-2, O-3) | keine |
| C5 | Dokumentation | Entscheidungsprotokoll: F0–F10 und P1–P4 als neue Entscheide ab **E20** [E, O-7]; die Detailentscheide F-A–F-G und O-1–O-8 werden dort mit Verweis auf dieses Konzept aufgeführt [V]; P7 als aufgehoben (F10), P10 als erledigt (F2/F-F); Gesamtarchitektur 1.1/1.2/6.6 nachführen; AP3-Protokoll mit Hinweis auf die aufgehobene Prüfung P7 | – |
| C6 | `config/test/` | ETS-Testdatei aufnehmen (F-E) und `config/test/LIESMICH.md` als Kennzeichnung des Testmaterials **in AP7.1 erstellen** [E, O-8]; Inhalt [V]: Testmaterial, kein Standard, nicht verändern, Herkunft | – |
| – | `import_export`, `datenbank`, `dozent/*`, `web/*`, `simulator/*` | **keine** Änderung | – |

### 3.4 Client-ID (F2, F-F) [E: Format · V: Einzelheiten]

Format [E]: `ga-t<n>-br-<h>`
- `ga`: fester Bestandteil;
- `t<n>`: Teamnummer `t1`…`t10`;
- `br`: Rolle Bridge;
- `<h>`: 8 Hex-Zeichen [E]; Vorschlag [V]: die ersten 8 Hex-Zeichen von SHA-256 über die Basis (UTF-8).

Beispiel: `ga-t10-br-1a2b3c4d`. Länge 17 bzw. 18 Zeichen, **unabhängig von der Länge der Basis**, immer ≤ 23.

- Eindeutigkeit innerhalb einer Klasse (gleiche Basis): über `t<n>`, garantiert.
- Unterscheidung verschiedener Basen auf dem öffentlichen Broker: über `<h>` (32 Bit; Kollision nur zufällig
  und unwahrscheinlich, Folge wäre eine gegenseitige Trennung → Diagnose).
- Zwei Bridges desselben Teams mit derselben Basis erhalten dieselbe ID und trennen sich gegenseitig – gewollt
  erkennbar (Diagnose «wiederholte Trennung», R7).

**Befund ohne Handlungsbedarf in AP7 (F-C):** Die Client-IDs von Simulator (`<basis>-team<n>-sim`) und
Dozenten-Anwendung (`<basis>-dozent`) sind mit der heutigen Basis ≤ 23 Zeichen (`B-TGA-23-T-a-team10-sim` = 23),
überschreiten die Grenze aber bei einer längeren Basis. Separate Behandlung.

### 3.5 Nachweis der AP6-Rückwärtskompatibilität (P3) [E: Kriterien · V: Testmittel]

Die Rückwärtskompatibilität wird **nicht nur** durch angepasste Tests, sondern durch eigenständige
Nachweistests belegt [V]:
- **Differenzialtest:** Die bisherige Prüfregel (Stand `ece9700`) wird als Referenzfunktion im Test
  nachgebildet. Für einen deterministischen Satz erzeugter Konfigurationen (fester Zufallsstartwert, alle
  Richtungen, DPT, Übersetzungen, aktive/inaktive Zuordnungen, Topic- und GA-Überschneidungen) gilt:
  *alt gültig ⇒ neu gültig*. Unterschiede in umgekehrter Richtung dürfen nur die beschlossenen Lockerungen
  betreffen (F3-Paar, F10); jeder andere Unterschied lässt den Test scheitern.
- **Altbestand:** Repräsentative Mapping-Dateien im Format 1 und Datenbankinhalte, die mit dem heutigen Stand
  gültig sind, werden in den Tests aufgebaut und mit dem neuen Stand unverändert geladen, verglichen und
  exportiert (Rundlauf inhaltsgleich bis auf Zeitstempel).

| Nr. | Abnahmekriterium (P3) | Nachweis (Tests) | Datei |
|---|---|---|---|
| **A1** | Alle bisher gültigen Mapping-Dateien bleiben gültig | Differenzialtest alt ⇒ neu (mindestens 1000 erzeugte Konfigurationen); Altbestand-Dateien (Vorlage, Team, alle sechs DPT, alle Richtungen, Übersetzungen, inaktive Zuordnungen, 500 Zuordnungen) importieren ohne Fehler; alle bisherigen Import-/Exporttests unverändert grün | `tests/grundlagen/test_mapping.py`, `test_import_export.py`, `test_import_herkunft.py` |
| **A2** | Bestehende Datenbankeinträge bleiben gültig | Datenbank mit Altbestand anlegen (Vorlagen, Teamkopien, Zuweisungen); erneut öffnen, alle Einträge laden und validieren; Versionen unverändert; Schema-Version 1 unverändert | `tests/grundlagen/test_datenbank_ap6.py` |
| **A3** | F3-Paare lassen sich importieren, speichern, exportieren und Teams zuweisen | Vorlage mit F3-Paar speichern, exportieren, importieren (Rundlauf), Team zuweisen, Teamkopie bearbeiten und exportieren; GUI-Selbsttest: F3-Paar im Vorlagen-Editor anlegen und speichern | `test_datenbank_ap6.py`, `tests/dozent/test_mappings.py`, `tests/dozent/gui_selbsttest.py` |
| **A4** | Ungültige F3-Paare werden weiterhin abgelehnt | je ein Test: verschiedener DPT; zwei sendende; zwei meldende; `bidirektional` + `mqtt_zu_knx`; `bidirektional` + `knx_zu_mqtt`; drei Zuordnungen auf einem Topic; E16-Verstoss in der meldenden Zuordnung; Ablehnung jeweils in Prüfen, Speichern **und** Import | `test_mapping.py`, `test_import_export.py`, `test_mappings.py` |
| **A5** | AP6-Vergleichsfunktion bleibt korrekt | bestehende Vergleichstests unverändert grün; neu: Status «aktuell/abweichend» bei Teamkopie mit F3-Paar; Änderung nur der Status-GA wird als Abweichung erkannt | `tests/dozent/test_mappings.py` |
| **A6** | Ungültige Imports ersetzen keine bisher gültige Konfiguration | AP6: Team-/Vorlagen-Import einer ungültigen Datei → Datenbankinhalt und Versionen unverändert (bestehende Tests + Fall mit ungültigem F3-Paar); Bridge (E15): ungültige Datei → aktive und gespeicherte Konfiguration unverändert (Schritt 7.3) | `test_mappings.py`, `test_import_export.py`, `tests/bridge/` |
| **A7** | Simulator- und Dozenten-Funktionen bleiben unverändert | vollständige Suiten je zwei Läufe; Ausgangswerte: Grundlagen 201, Simulator 38, Dozenten 169, GUI-Selbsttest 96/96; Abweichungen nur durch die in 3.6 aufgeführten ersetzten/neuen Tests; `pip check` ohne Befund | alle Suiten |

**Abnahme von Schritt 7.1:** A1–A7 (A6 für den AP6-Teil) vollständig erfüllt; jede Abweichung der Testanzahl
gegenüber den Ausgangswerten ist im Bericht einzeln begründet.

### 3.6 Anzupassende und neue Tests (Schritt 7.1)

| Test | Änderung |
|---|---|
| `tests/grundlagen/test_mapping.py` – Klasse `TestEingebauteFunktionen` (4 Tests) | ersetzen durch: Adressen 0/0/1–0/0/15 und Original-Topics sind **erlaubt** (F10) |
| `tests/grundlagen/test_mapping.py` – `test_doppeltes_topic` (zwei bidirektionale) | unverändert gültig (R-T4) |
| `tests/grundlagen/test_mapping.py` – neu | R-T1–R-T4, F3-Paar (A4), Hinweis H1 (Hinweis ja, Fehler nein), inaktive Zuordnungen, Meldetexte, Differenzialtest (A1) |
| `tests/dozent/test_mappings.py` – `test_t15_ungueltige_mappings` (nutzt 0/0/5 als einen von mindestens vier Fehlern) | 0/0/5 durch eine andere, im Test noch nicht verwendete Fehlerart ersetzen, damit «≥ 4 Fehler» erhalten bleibt |
| `tests/grundlagen/test_import_export.py`, `test_import_herkunft.py` | neu: A1 (Altbestand), A3 (Rundlauf F3-Paar), A4, A6 |
| `tests/grundlagen/test_datenbank_ap6.py` | neu: A2, A3 |
| `tests/dozent/test_mappings.py` | neu: A3, A4, A5, A6 |
| `tests/grundlagen/test_topics.py` | neu: `bridge_client_id` – Format, Länge ≤ 23 für Teams 1–10, Basen mit kurzer, mittlerer und maximal zulässiger Länge, verschiedene IDs für alle Teams einer Basis, verschiedene Hash-Teile für verschiedene Basen, bestehende `client_id` unverändert (F-F) |
| `tests/grundlagen/test_konfiguration.py` | neu: bestehende `bridge.json` ohne neue Felder gültig mit Standardwerten; Wertebereiche der neuen Felder; unbekannte Felder weiterhin abgelehnt |
| `tests/dozent/gui_selbsttest.py` | neu: F3-Paar im Vorlagen-Editor speichern (A3) |

---

## 4. Zielarchitektur

### 4.1 Modul- und Dateistruktur [E für F0 / V für Aufteilung]

```
src/bridge/
├── __main__.py         Start: Argumente (--team, --konfig), Logging, Lebenszyklus, sauberes Beenden; Vermittler
├── einstellungen.py    bridge.json laden/prüfen (common.konfiguration), Pfade unter %LOCALAPPDATA%\Transferarbeit-GA\bridge\
├── knx_kanal.py        XKNX im eigenen Thread mit eigener asyncio-Schleife: verbinden (TUNNELING/UDP), Empfang,
│                       Verbindungszustand, Wiederverbindung, optionale Leseabfragen (F6)
├── sendewerk.py        Warteschlange mit Grösse und Gültigkeitsdauer, Ratenbegrenzung, ein einziger
│                       Sendeablauf in der KNX-Schleife (F8, F-G, P2)
├── mqtt_kanal.py       Anpassung an common.mqtt_hilfe.MqttVerbindung: Client-ID (F-F), Last Will, Abos nur auf
│                       …/set der sendenden Zuordnungen (P1), Status veröffentlichen, Wiederholung bei fehlender
│                       Erstverbindung
├── engine.py           generische Mapping-Engine OHNE Ein-/Ausgabe (reine Funktionen, vollständig testbar),
│                       Aufrufpunkte für Funktionsbausteine (P4)
├── bausteine.py        Schnittstelle und Verzeichnis der Funktionsbausteine (P4); in AP7 ohne produktiven Baustein
├── aktive_konfig.py    aktive Mapping-Konfiguration (E15) über import_export.aktiver_speicher_fuer_bridge;
│                       Laden, Übernehmen, Neustart, Austausch der Engine-Tabelle in einem Schritt
├── diagnose.py         Ereignis- und Telegrammprotokoll (Ringpuffer), Zähler, letzte Fehler
└── gui/                Tkinter, minimal (F5): Verbindungsstatus, Zuordnungsübersicht, Telegrammmonitor
tests/bridge/           Unit-Tests mit Fakes; Integrationstests (Broker, KNX Virtual) getrennt markiert
config/test/            Testmaterial (Ebene A): ETS-Projekt (vorhanden), Testprofil-Mapping, Beispiel-bridge.json
```

### 4.2 Schichten und Abhängigkeiten [V]

```
            ┌─────────────── gui (Tkinter, root.after) ────────────────┐
            │                                                           │
mqtt_kanal ─┤◄──────────── Vermittler (__main__) ──────────► sendewerk ─► knx_kanal (asyncio-Thread)
 (Paho)     │     engine (rein) · bausteine · aktive_konfig (E15)           │
            └──────────── diagnose ◄────────────────────────────────────────┘
common: mapping · dpt · topics · mqtt_hilfe · konfiguration · import_export
```

- `engine` und `bausteine` kennen nur `common.mapping`, `common.dpt`, `common.topics`; keine Netz-, Datei-,
  Uhr- oder GUI-Zugriffe (die Zeit wird übergeben).
- `knx_kanal`, `sendewerk` und `mqtt_kanal` kennen die Engine nicht; der **Vermittler** verbindet sie.
- Übergaben zwischen Threads: an die KNX-Schleife über `asyncio.run_coroutine_threadsafe` bzw.
  `loop.call_soon_threadsafe`, an die Oberfläche über `root.after` (wie Original, Gesamtarchitektur 5.2).
- Die aktive Engine-Tabelle ist **unveränderlich** und wird bei einer Übernahme als Ganzes ersetzt.

### 4.3 Schnittstelle für Funktionsbausteine (P4) [E: Anforderung · V: Ausgestaltung]

**Zweck:** zustandsbehaftete oder zeitabhängige Funktionen (z. B. spätere Fahrzeit-/Positionsberechnung nach F4)
ergänzen, **ohne** die Mapping-Engine umzubauen. Die Standardzuordnungen bleiben unverändert der Normalfall.

**Datentypen** (unveränderlich, in `engine.py`):

| Typ | Felder | Bedeutung |
|---|---|---|
| `KnxBefehl` | `ga`, `dpt`, `nutzdaten`, `quelle` (Bezeichnung bzw. Bausteinname) | Schreibtelegramm; geht **immer** über das Sendewerk (Rate, Warteschlange, Gültigkeit) |
| `MqttStatus` | `topic_relativ`, `text`, `quelle` | Veröffentlichung auf `<basis>/team<n>/<rel>/status` (QoS 1, retained) |
| `Meldung` | `stufe` (Hinweis/Fehler), `text`, `quelle` | Diagnose und Protokoll |
| `Ergebnis` | Liste aus den drei Typen | Rückgabe jeder Verarbeitung |

**Schnittstelle** (`bausteine.py`, als `typing.Protocol`):

```
class Funktionsbaustein(Protocol):
    name: str                                        # eindeutig in der aktiven Konfiguration
    topics: frozenset[str]                           # relative Topics, deren …/set der Baustein übernimmt
    beobachtete_ga: frozenset[str]                   # GA, deren Telegramme der Baustein zusätzlich erhält
    def bei_mqtt(self, rel: str, text: str, zeit: float) -> Ergebnis: ...
    def bei_knx(self, ga: str, wert, zeit: float) -> Ergebnis: ...   # wert bereits nach DPT dekodiert
    def tick(self, zeit: float) -> Ergebnis: ...
```

**Verantwortlichkeiten:**

| Teil | verantwortlich für | nicht zuständig für |
|---|---|---|
| Baustein | eigener Zustand, fachliche Logik, Erzeugen von Befehlen/Status/Meldungen | Netz, Dateien, Threads, Uhr, Rate, Wiederholungen |
| Engine | Zuteilung von Ereignissen, DPT-Umwandlung, Übersetzung, Fehlerabfang je Aufruf, Durchsetzung der Regeln für Bausteine | Zustand der Bausteine |
| Vermittler | Zeitquelle (`time.monotonic`), Aufruf von `tick`, Weitergabe der Ergebnisse an Sendewerk, MQTT und Diagnose | Fachlogik |

**Einbindung in die Engine:**
1. Beim Aufbau der Engine-Tabelle werden Bausteine aus einem Verzeichnis `BAUSTEINE: dict[str, Fabrik]`
   erzeugt. Die **Aktivierung** über die Mapping-Datei ist eine Formatfrage und wird erst entschieden, wenn ein
   konkreter Baustein benötigt wird; bis dahin keine Änderung des Mapping-Formats [E, O-5]. In AP7 ist das
   Verzeichnis leer; die Engine verhält sich dann exakt wie
   ohne Bausteine.
2. Bei der Prüfung der Tabelle: ein Topic darf höchstens einem Baustein gehören; ein Baustein-Topic muss eine
   gültige sendende Standardzuordnung haben (sie liefert DPT und GA für die Prüfung) [V].

**Verarbeitung von MQTT-Ereignissen** (`…/set`): Gehört das Topic einem Baustein, ruft die Engine nur
`bei_mqtt` auf; sonst die Standardzuordnung (Kapitel 5). Erzeugte `KnxBefehl` gehen ins Sendewerk.

**Verarbeitung von KNX-Ereignissen:** Zuerst der Standardweg (Kapitel 6), danach `bei_knx` aller Bausteine,
welche die GA beobachten. **`bei_knx` darf nur `MqttStatus` und `Meldung` liefern, keine `KnxBefehl`** – ein
`KnxBefehl` aus `bei_knx` wird von der Engine verworfen und als Fehler gemeldet (Rückkopplungsschutz P1, S3).

**Zeitabhängige Verarbeitung (`tick`):** Der Vermittler ruft `engine.tick(zeit)` periodisch auf (Vorschlag
alle 100 ms, nur wenn mindestens ein Baustein aktiv ist). `tick` darf `KnxBefehl` liefern (z. B. «Stopp bei
Zielposition»); diese unterliegen wie alle Befehle Rate, Warteschlange, Gültigkeitsdauer und der
Abhängigkeitsregel für Fahr-/STOP-Befehle (7.4).

**Ausgabe:** Befehle gehen ausschliesslich ans Sendewerk, Statusmeldungen ausschliesslich an `…/status`,
Meldungen an die Diagnose – für Bausteine und Standardzuordnungen auf demselben Weg.

**Fehler in einem Baustein:** Die Ausnahme wird von der Engine abgefangen, das Ereignis verworfen, eine
`Meldung` mit Bausteinname erzeugt; der Baustein bleibt aktiv; andere Zuordnungen sind nicht betroffen.

**Umfang in AP7:** Datentypen, Protokoll, leeres Verzeichnis, Aufrufpunkte und Unit-Tests mit einem
**Test-Baustein nur in `tests/bridge/`**. Kein produktiver Baustein (F4).

| Erweiterung | Ort | Kern betroffen? |
|---|---|---|
| weitere Topics/GA/Zuordnungen, anderer Standard (Ebene B) | nur Mapping-Datei | nein |
| weiterer DPT | `common.dpt` + `UNTERSTUETZTE_DPT`; Datenbank-Schema 1 prüft DPT per CHECK → Schemaänderung (K6) | nein |
| zustandsbehaftete Funktion (F4) | neuer Baustein + Eintrag im Verzeichnis; Aktivierung nach Entscheid gemäss O-5 | nein |
| Zuordnung zusammengehöriger Beschattungsbefehle je Behang (7.4.1, G-1) | späteres optionales Feld der Zuordnung (`gruppe`), nur nach separatem Entscheid des Auftraggebers; nicht in AP7 | nein (Sendewerk prüft offene Verwerfungen dann nur innerhalb der Gruppe) |
| Zusammenfassen schneller Wertfolgen (F-D) | Sendewerk (Kapitel 7.3) | nein |
| weitere Oberflächenelemente | `gui/` | nein |

---

## 5. Datenfluss MQTT → KNX [V]

```
Paho-Thread: Nachricht auf <basis>/team<n>/<rel>/set (nur abonnierte Topics, P1)
  └─ mqtt_kanal: Zeitstempel «angenommen» (monotonic); nur eigener Teampräfix, nur …/set
       └─ engine.mqtt_zu_knx(rel, text, zeit)
            1. Baustein für rel? → bei_mqtt (4.3); sonst
            2. die (höchstens eine, R-T1) sendende Zuordnung mit Topic rel
            3. optionale Übersetzung (dpt.uebersetze_mqtt_zu_knx; E16: mehrdeutig erlaubt)
            4. Standardwert → KNX-Wert (dpt.mqtt_zu_wert) → Nutzdaten (dpt.zu_knx)
            → KnxBefehl oder Meldung (Zuordnung, Wert, erlaubte Werte)
       └─ Vermittler → sendewerk.annehmen(befehl, angenommen) (thread-sicher)
            abgelehnt (Warteschlange voll / KNX getrennt) → Diagnose
       └─ sendewerk (KNX-Schleife): der Reihe nach, Gültigkeit prüfen, Rate einhalten → group_value_write
```

Ungültige Werte werden abgelehnt, nicht begrenzt [E, `common.dpt`]. Keine automatischen Wiederholungen [E, P2].

## 6. Datenfluss KNX → MQTT und Rückkopplungsschutz

### 6.1 Ablauf [V]

```
KNX-Thread: GroupValueWrite oder GroupValueResponse an GA g
  └─ knx_kanal → diagnose (Monitor) und Vermittler
       └─ engine.knx_zu_mqtt(g, nutzdaten, zeit)
            1. alle meldenden Zuordnungen mit GA g (R-G2: ggf. mehrere Topics)
            2. Nutzdaten → KNX-Wert (dpt.von_knx) → Standardwert (dpt.wert_zu_mqtt)
            3. Rückübersetzung (dpt.uebersetze_knx_zu_mqtt; E16: eindeutig)
            4. danach bei_knx der beobachtenden Bausteine (nur Status/Meldungen)
            → MqttStatus …/status
       └─ mqtt_kanal: QoS 1, retained (E7)
```

- GroupValueRead anderer Teilnehmer wird nicht beantwortet [V].
- 5.001/5.003 ganzzahlig nach KNX-Rundung [E, AP3].

### 6.2 F3-Paar (Beispiel Testprofil, Ebene A)

`…/Buero/EIN_AUS/set` → Zuordnung «Büro schalten» (`mqtt_zu_knx`) → Schalt-GA.
Status-GA → Zuordnung «Büro Status» (`knx_zu_mqtt`) → `…/Buero/EIN_AUS/status`.
Ein Telegramm auf der Schalt-GA (z. B. von einem Taster) erzeugt **keinen** Status, weil die Schalt-GA in diesem
Paar keine meldende Zuordnung hat; der Status kommt ausschliesslich von der Status-GA.

### 6.3 Rückkopplungsschutz (P1) [E: Anforderung · V: Mechanismen]

Anforderung [E]: Die Trennung `/set` – `/status` bleibt konsequent erhalten; ein von KNX empfangener Status
wird nie erneut als Schaltbefehl an KNX gesendet – auch nicht bei F3-Paaren.

Der Schutz ist **mehrfach** und strukturell, nicht von der Mapping-Datei abhängig [V]:

| Nr. | Mechanismus | wirkt gegen |
|---|---|---|
| S1 | Die Bridge abonniert **ausschliesslich** die `…/set`-Topics der aktiven sendenden Zuordnungen, nie `…/status` und keine Platzhalter | eigene oder fremde Statusmeldungen als Eingang |
| S2 | `mqtt_kanal` prüft jede empfangene Nachricht zusätzlich auf Teampräfix **und** Endung `/set`; anderes wird verworfen und gezählt | fehlerhafte Abos, Broker-Eigenheiten |
| S3 | Die Engine hat **keinen Pfad** von einem KNX-Ereignis zu einem `KnxBefehl`: `knx_zu_mqtt` liefert nur `MqttStatus`/`Meldung`; `bei_knx` von Bausteinen ebenso (4.3) | Rückkopplung innerhalb der Bridge |
| S4 | Veröffentlichungen gehen nur auf `…/status`-Topics (erzeugt über `common.topics.status_topic`) | Status auf `…/set` |
| S5 | Eigene Schreibtelegramme werden von xknx nicht als Empfang geliefert (K4-Befund); falls doch (andere Version/Gateway): Quelle = eigene Adresse → nur Monitor, keine Statusmeldung [V] | Echo eigener Telegramme |
| S6 | Retained Statusmeldungen beim (Wieder-)Verbinden erreichen die Bridge wegen S1 nicht | Wiederanlauf |

Ausserhalb der Bridge: Ein **externer** Client, der Statusmeldungen auf `…/set` spiegelt, kann eine Schleife
erzeugen; dagegen begrenzen nur Ratenbegrenzung und Warteschlange die Wirkung (7.3, R9). Hinweis in der
Bedienungsdokumentation.

Tests: T-P1-1 bis T-P1-7 (Kapitel 10).

---

## 7. Mapping- und Konfigurationsmodell

### 7.1 Zwei Dateien

| Datei | Inhalt | Wirksamkeit |
|---|---|---|
| `bridge.json` | `team`, `broker`, `port`, `knx_host`, `knx_port`, `basis` [E, heute `BridgeKonfiguration`]; neu: `startabfrage` (Standard `false`) [E F6], `telegrammrate` (Standard 20) [E F-G], `warteschlange_max` (Standard 100) [E F-G], `gueltigkeit_s` (Standard 2,0) [E O-2]; Wertebereiche [E O-3]; Feldnamen [V] | erst nach Neustart (Leitplanke 4) [E] |
| aktive Mapping-Konfiguration | exportierte Team-Datei im Format 1 (AP6), gespeichert unter `%LOCALAPPDATA%\Transferarbeit-GA\bridge\` [V] | sofort nach erfolgreicher Übernahme (E15) [E] |

### 7.2 Übernahme einer Mapping-Datei [E: E15, O8 / V: Ablauf]

```
Datei wählen (Zuordnungsübersicht, Dateidialog) [V]
  → lade_importdatei (≤ 1 MB) → pruefe_anzahl_zuordnungen (≤ 500)                                [E]
  → importiere(daten, erwartetes_team = eigenes Team): Format 1, art «team», Felder, Topics, GA,
       DPT (E13), Richtung, Übersetzung (E16), Konfliktregeln 3.1 (F3, F10)                     [E]
  → ungültig: vollständige Fehlerliste; aktive und gespeicherte Konfiguration unverändert        [E]
  → gültig: atomar speichern → erst dann Engine-Tabelle ersetzen und Abos anpassen;
       Hinweise (H1) anzeigen                                                                    [E]
Neustart: gespeicherte Konfiguration erneut prüfen; ungültig/fehlend → ohne Zuordnungen starten,
          Fehler sichtbar; keine stillschweigende Aktivierung                                     [E]
```

Bei der Übernahme werden ausstehende Befehle der alten Konfiguration im Sendewerk verworfen und protokolliert
[V]; kein Befehl wird nach einer Zuordnung ausgeführt, die nicht mehr aktiv ist.

Meldungen [V]: Fehler- und Hinweisliste mit Zuordnungsnummer, Bezeichnung und Grund (von `common.mapping`),
Zusammenfassung im Verbindungsstatus, Protokolleintrag; Dateipfade nur als Dateiname (wie AP6).

### 7.3 Sendewerk: Ratenbegrenzung, Warteschlange, Gültigkeitsdauer (F8, F-G, P2)

**Anforderungen [E]:**
- konfigurierbare Telegrammrate, Startwert 20 Telegramme/s (F-G);
- höchstens 100 ausstehende Befehle als konfigurierbarer Startwert (F-G, P2);
- konfigurierbare maximale Gültigkeitsdauer angenommener Befehle (P2);
- abgelaufene Befehle werden verworfen und protokolliert (P2);
- bei voller Warteschlange werden **neue** Befehle abgelehnt und protokolliert (P2);
- die Reihenfolge angenommener und noch gültiger Befehle bleibt erhalten (P2);
- keine automatischen Wiederholungen (P2);
- verspätete Fahrbefehle für Rollläden/Jalousien werden nicht unkontrolliert ausgeführt (P2);
- normale Kommunikation wird nicht beeinträchtigt (F8); keine unveränderlichen Grenzen (F-G).

**Mechanismus [V]:**

| Element | Ausgestaltung |
|---|---|
| Warteschlange | eine FIFO-Warteschlange (`collections.deque`) in der KNX-Schleife; Annahme thread-sicher über `loop.call_soon_threadsafe`; jeder Eintrag mit Zeitstempel «angenommen» (monotonic, beim Empfang im Paho-Thread) |
| Bereinigung | Weil alle Befehle dieselbe Gültigkeitsdauer haben und FIFO gilt, stehen abgelaufene Befehle **immer am Anfang** der Warteschlange. Vor jeder Annahme und vor jedem Senden werden sie dort entfernt («verworfen: abgelaufen»). Die Warteschlange enthält dadurch nie abgelaufene Befehle, die Platz für neue blockieren |
| Annahme | nach der Bereinigung: Warteschlange voll → **ablehnen** (bestehende Einträge bleiben), «abgelehnt: Überlast»; KNX getrennt → ablehnen, «abgelehnt: KNX getrennt» |
| Sendeablauf | **ein** Ablauf entnimmt der Reihe nach; **unmittelbar vor dem Senden** zuerst Prüfung der Gültigkeit, dann der Abhängigkeitsregel (7.4.3); sonst `group_value_write`; danach Mindestabstand `1 / telegrammrate` |
| Ratenbegrenzung | im eigenen Sendeablauf; die xknx-eigene Begrenzung wird **nicht** verwendet (`rate_limit=0`), weil deren interne Warteschlange die Gültigkeitsprüfung unterlaufen würde |
| Reihenfolge | ein Ablauf, FIFO, kein Überholen; keine generelle STOP-Priorisierung [E, O-4] |
| Wiederholungen | keine; ein Sendefehler wird gezählt und protokolliert, der nächste Befehl folgt normal |
| KNX-Unterbruch | beim Übergang zu «getrennt» werden alle ausstehenden Befehle verworfen und protokolliert; nach der Wiederverbindung wird nichts nachgesendet |
| Konfigurationswechsel | ausstehende Befehle verwerfen und protokollieren (7.2) |
| Zähler, Diagnose | Kapitel 7.5 |
| Erweiterungsstelle (F-D) | Zusammenfassen gleicher GA (letzter Wert gewinnt) wäre bei der Annahme möglich; in AP7 nicht umgesetzt |

**Standardwert der Gültigkeitsdauer: 2,0 s, konfigurierbar [E, O-2].** Begründung:
- Im Normalbetrieb liegt die Wartezeit im Millisekundenbereich (eine Nachricht, 50 ms Abstand bei 20/s);
  2 s werden nur bei Stau oder Störung erreicht → keine Beeinträchtigung normaler Kommunikation (F8).
- Bei Stau wird ein Rückstand nicht blind abgearbeitet: verspätete Fahrbefehle für Rollläden/Jalousien verfallen.
- Eine Reaktion nach mehr als 2 s nimmt eine Bedienperson als «nicht ausgeführt» wahr und wiederholt bewusst;
  eine spätere unerwartete Bewegung wäre schlechter als ein verworfener Befehl.
- Die Folgen für zusammengehörige Fahr- und STOP-Befehle regelt 7.4, die Wechselwirkung mit Rate und
  Warteschlange 7.5.

**Wertebereiche [E, O-3]** (Feldnamen [V]):

| Feld | Standard | zulässig | Bemerkung |
|---|---|---|---|
| `telegrammrate` | 20 | 1–50 Telegramme/s | ganze Zahl, konfigurierbar |
| `warteschlange_max` | 100 | 1–1000 | ganze Zahl, konfigurierbar |
| `gueltigkeit_s` | 2,0 | 0,5–30 s | Zahl, konfigurierbar |
| `startabfrage` | `false` | `true`/`false` | F6 |

Statusmeldungen KNX → MQTT werden nicht gedrosselt (Paho-Warteschlange), aber gezählt [V].

### 7.4 Abhängigkeit zwischen Fahr- und STOP-Befehlen (P2, O-4)

**Problem:** Ein Fahrbefehl wird angenommen, kurz danach ein STOP. Der Fahrbefehl läuft vor der Übertragung ab
und wird verworfen; der jüngere STOP ist noch gültig. Würde er gesendet, wirkt er auf einen **stehenden** Behang.
Bei KNX-Jalousieaktoren bewirkt ein Telegramm auf dem Schritt/Stopp-Objekt (DPT 1.007) bei stehendem Behang in
der Regel einen **Lamellenschritt** – also eine Bewegung, die niemand so ausgelöst hat.

**Anforderung [E]:** Ein STOP, der zu einem verworfenen oder abgelaufenen Fahrbefehl gehört, wird nicht isoliert
ausgeführt; zusammengehörige Befehle werden erkannt und behandelt; die Reihenfolge gültiger Befehle bleibt
erhalten; keine generelle STOP-Priorisierung (O-4); keine automatische Wiederholung; keine Änderung des
Mapping-Formats in AP7.

**Erkennung der Befehlsart [V]** – ausschliesslich über den DPT der Zuordnung (KNX-Standard, nicht
testanlagenbezogen, vereinbar mit F10):

| DPT | Rolle im Sendewerk |
|---|---|
| 1.008 (Auf/Ab) | **Fahrbefehl**; seine GA («Fahr-GA») bezeichnet eindeutig einen Behang bzw. eine Behanggruppe (z. B. Zentral) |
| 1.007 (Schritt/Stopp) | **abhängiger Befehl** (STOP und Lamellenschritt sind auf KNX-Ebene dasselbe Telegramm); seine GA lässt sich **keiner** Fahr-GA zuordnen |
| alle anderen | unabhängig (keine Abhängigkeitsprüfung) |

#### 7.4.1 Technische Grenze G-1 [O]

Das Mapping-Format 1 enthält keine Angabe, welche Schritt/Stopp-Zuordnung (1.007) zu welcher Fahr-Zuordnung
(1.008), also zu welchem Behang, gehört. Topics und Bezeichnungen sind frei wählbar (F10, Ebene B offen);
Ableitungen aus Topic- oder Namensmustern werden bewusst nicht verwendet.

**Ohne eindeutige Zuordnung zwischen Fahr- und Schritt/Stopp-Zuordnung je Behang ist eine zuverlässige
Erkennung, zu welchem Fahrbefehl ein STOP gehört, nicht möglich.** Jede Regel auf Basis von Format 1 ist eine
Näherung, die in Einzelfällen falsch entscheidet. G-1 hat zwei Teile:

- **G-1a (räumlich):** Bei mehreren Behängen im Team ist nicht bestimmbar, für welchen Behang ein STOP gemeint ist.
- **G-1b (zeitlich):** Zusammengehörigkeit wird nur über ein Zeitfenster angenähert (unten). Ein STOP, der
  später eintrifft (Fahrzeiten von Behängen betragen oft 30–90 s), gilt als neue Bedienung und wird gesendet –
  auch wenn der zugehörige Fahrbefehl verworfen wurde. Ein Lamellenschritt ist dann möglich.

In AP7 erfolgt **keine** Änderung des Mapping-Formats [E]. Ein optionales Feld `gruppe`, das Fahr- und
Schritt/Stopp-Zuordnungen eines Behangs verbindet, bleibt ein **Vorschlag für eine spätere, separate Freigabe**
[O]; es würde G-1a beheben, G-1b nur teilweise.

#### 7.4.2 Prüfung des Mechanismus der Fassung 4 («letzter Fahrbefehl»)

Fassung 4 bezog einen STOP auf den **letzten** Fahrbefehl der letzten `g` Sekunden. Gegenfall (T-AB-11):

1. Fahrbefehl für Behang A wird verworfen.
2. Fahrbefehl für Behang B wird angenommen und gesendet.
3. STOP für Behang A trifft innerhalb von `g` ein.
4. Bezug = Fahrbefehl B («gesendet») → STOP wird gesendet → Lamellenschritt an stehendem Behang A.

**Ergebnis:** Der Mechanismus der Fassung 4 erkennt diesen Fall **nicht**. Er irrte zudem in beide Richtungen
(T-AB-9: unterdrückt; T-AB-11: sendet). Die Aussage «konservativ: im Zweifel keine Bewegung auslösen» war
deshalb **falsch** und ist zurückgezogen.

#### 7.4.3 Überarbeiteter Mechanismus «offene Verwerfung» [V, ersetzt Fassung 4; V-1]

Begriffe:
- **Fenster** eines verworfenen Fahrbefehls: von seiner Annahme (bzw. Ablehnung) bis `g` Sekunden nach seinem
  Verwerfen.
- **Offene Verwerfung:** Ein Fahrbefehl auf Fahr-GA X wurde verworfen (abgelaufen, Überlast, KNX getrennt,
  Konfigurationswechsel, Beenden, Sendefehler), und danach wurde **auf derselben Fahr-GA X** kein später
  angenommener Fahrbefehl gesendet.

Regel, unmittelbar vor dem Senden eines abhängigen Befehls (nach der Gültigkeitsprüfung):
- Liegt seine Annahmezeit im Fenster einer **offenen Verwerfung auf irgendeiner Fahr-GA** → **nicht senden**
  («nicht gesendet: ein Fahrbefehl wurde kurz zuvor verworfen»), Zähler `verworfen_abhaengig`.
- Sonst → senden.

Wegen FIFO sind alle früher angenommenen Fahrbefehle zu diesem Zeitpunkt entschieden. Die Regel nutzt nur
Annahmezeiten, Fahr-GA und Schicksal; keine Format- oder Konfigurationsänderung; keine Priorisierung; keine
Wiederholung; sie verwirft nur und erzeugt nie zusätzliche Telegramme. Die Historie der Fahrbefehle bleibt über
einen Konfigurationswechsel erhalten.

| Fall | Fassung 4 | überarbeitet | richtig? |
|---|---|---|---|
| ein Behang: Fahrt verworfen, STOP (T-AB-2) | nicht gesendet | nicht gesendet | ja |
| ein Behang: Fahrt verworfen, neue Fahrt **gleiche Fahr-GA** gesendet, STOP (T-AB-7) | gesendet | gesendet (Verwerfung durch die neue Fahrt abgelöst) | ja |
| A verworfen, B gesendet, STOP **für A** (T-AB-11) | **gesendet** (Fehler) | nicht gesendet | ja |
| A verworfen, B gesendet, STOP **für B** (Spiegelfall von T-AB-11, T-AB-9) | gesendet bzw. unterdrückt | nicht gesendet → B fährt bis Endlage | nein (G-1a) |
| STOP ausserhalb des Fensters nach einer Verwerfung (T-AB-8) | gesendet | gesendet → Lamellenschritt möglich | nicht bestimmbar (G-1b) |
| eigenständiger Lamellenschritt eines anderen Behangs im Fenster | gesendet bzw. unterdrückt | nicht gesendet (gemeldet) | nein (G-1a) |

Der Fall «A verworfen, B gesendet, STOP» erzeugt für A und B **dieselbe Telegrammfolge**. Welcher Behang
gemeint war, ist aus Format 1 nicht feststellbar. Die überarbeitete Regel entscheidet sich deshalb für eine
**feste Fehlerrichtung**.

**Korrigierte Aussage zur Fehlerrichtung:** Innerhalb des Fensters einer offenen Verwerfung wird **kein**
abhängiges Telegramm gesendet. Ein STOP, der zu einer verworfenen und nicht ersetzten Fahrt gehören könnte,
wird dort also nie isoliert ausgeführt. Der Preis: Ein STOP für einen anderen, tatsächlich fahrenden Behang kann
unterdrückt werden; dieser fährt dann bis zur Endlage bzw. bis zur Laufzeitbegrenzung des Aktors (gleiche
Wirkung wie G-2). Kurz: **im Zweifel kein abhängiges Telegramm senden; eine laufende Fahrt kann dadurch
ungestoppt bleiben.** Ausserhalb des Fensters (G-1b) gibt es keine Zusicherung.

Die Wirkung tritt nur nach einem Verwerfen eines Fahrbefehls auf (Stau, Überlast, Unterbruch,
Konfigurationswechsel, Beenden) und wird immer gemeldet.

#### 7.4.4 Weitere Grenzen

**Technische Grenze G-2 [O]:** Wird bei laufender Fahrt der STOP selbst abgelehnt (Überlast, KNX getrennt) oder
läuft er ab, fährt der Behang bis zur Endlage bzw. bis zur Laufzeitbegrenzung des Aktors. Das entspricht dem
normalen Verhalten eines Fahrbefehls, wird aber gemeldet («STOP nicht ausgeführt»). Lösbar wäre das nur mit
einer STOP-Priorisierung, die O-4 ausschliesst.

**DPT 3.007 (Dimmen):** Ein isolierter «Stopp» (Schritt 0) ohne laufenden Dimmvorgang ist beim Aktor
wirkungslos; keine Abhängigkeitsprüfung nötig [V].

### 7.5 Wechselwirkung von Rate, Warteschlange und Gültigkeit (P2)

Bezeichnungen: eingestellte Rate `r` (Telegramme/s), Warteschlangengrösse `q`, Gültigkeitsdauer `g` (s),
Eingangsrate `λ` (Befehle/s), Dauer einer gleichmässigen Eingangsrate `T` (s), Länge der Warteschlange `L(t)`,
Alter des ältesten wartenden Befehls `A(t)`. Standardwerte: `r` = 20, `q` = 100, `g` = 2,0.

**Modell des Sendewerks (aus 7.3 rekonstruiert; Grundlage aller Formeln in 7.5) [V]:**

| Nr. | Schritt | Festlegung im Konzept | Bedeutung für das Modell |
|---|---|---|---|
| 1 | Eingang | MQTT-Befehl im Paho-Thread; Zeitstempel «angenommen» (monotonic) beim Empfang (7.3) | das Alter zählt ab Empfang, einschliesslich Thread-Übergabe |
| 2 | Annahmebedingungen | ungültiger Wert, unbekanntes Topic: scheitert vor dem Sendewerk (7.5.3) | nicht Teil des Modells |
| 3 | Übergabe | `loop.call_soon_threadsafe` in die KNX-Schleife; alle weiteren Schritte in einem Thread | Übergabereihenfolge = Empfangsreihenfolge |
| 4 | Bereinigung | abgelaufene Einträge am FIFO-Kopf entfernen (`abgelaufen`) | abgelaufene Einträge blockieren die Annahme nie |
| 5 | KNX verbunden? | sonst ablehnen (`abgelehnt_getrennt`) | im Modell: verbunden |
| 6 | Kapazität | `q` wartende Einträge (nach der Bereinigung) → ablehnen (`abgelehnt_ueberlast`); bestehende Einträge bleiben | «voll» heisst `L = q` |
| 7 | Einreihung | ans Ende der FIFO-Warteschlange | ab hier zählt der Befehl zu `L` (Zähler `wartend`) |
| 8 | Entnahme | **ein** Sendeablauf; Bereinigung am Kopf, dann Kopf entnehmen | der entnommene Befehl zählt **nicht** mehr zu `L`; ein Ablauf verbraucht keinen Sendeabstand |
| 9 | Prüfung vor dem Senden | Gültigkeit, dann Abhängigkeitsregel (7.4.3) | im Modell: keine abhängigen Verwerfungen |
| 10 | Senden | `group_value_write`; Erfolg (`ausgefuehrt`) oder Sendefehler (`sendefehler`, keine Wiederholung); danach Mindestabstand `1 / r` | `r` ist eine **Höchstrate**, keine zugesicherte Rate |

Festgelegt sind damit: FIFO; Entfernen nur am Kopf (Senden oder Ablauf); Bereinigung nur zu den Zeitpunkten von
Annahme und Senden; Ablehnung nur bei voller Warteschlange; Sendeabstand nur nach einem Sendeversuch.

Modellannahmen, die erst die Implementierung festlegt bzw. belegt (AP7.4):
- (a) «gültig» heisst Alter ≤ `g`, entsprechend der Testregel «kein ausgeführter Befehl älter als `g`»;
- (b) effektive Rate `r_eff` ≤ `r`: Beginnt der Mindestabstand erst nach dem Senden, gilt
  `1 / r_eff = 1 / r + Sendedauer`. Die Formeln gelten dann mit `r_eff` statt `r`; im Unit-Test mit Fake-KNX
  (Sendedauer 0) gilt `r_eff = r`;
- (c) beim Stoss: ob der Sendeablauf den ersten Befehl entnimmt, bevor alle weiteren übergeben sind (± 1 bei der
  Zahl der angenommenen Befehle, 7.5.1).

#### 7.5.1 Stoss: viele Befehle praktisch gleichzeitig

`B` Befehle treffen bei leerer Warteschlange zum Zeitpunkt 0 ein. Der `k`-te angenommene Befehl (`k` = 0, 1, …)
wird bei `k / r` gesendet und ist gültig, solange `k / r ≤ g`.

| Grösse | Formel | Standardwerte |
|---|---|---|
| angenommen | `min(B, q)`; `min(B, q + 1)`, wenn der Sendeablauf den ersten Befehl entnimmt, bevor die übrigen übergeben sind (Annahme c) | 100 (bzw. 101) |
| abgelehnt (Überlast) | `B − angenommen` | ab dem 101. (bzw. 102.) Befehl |
| ausgeführt | `min(angenommen, ⌊r · g⌋ + 1)` | 41 |
| abgelaufen | `angenommen − ausgeführt`; null, wenn `angenommen ≤ ⌊r · g⌋ + 1`, insbesondere immer bei `q ≤ r · g` | 59 bei `B` = 100 |
| Zeit zum Abarbeiten (ohne Gültigkeit) | `(angenommen − 1) / r`, etwa `q / r` | etwa 5 s |

Beispiele (Stoss von 100 Befehlen; diskretes Modell, alle Befehle vor der ersten Entnahme übergeben; in Klammern:
erster Befehl vorher entnommen, Annahme c):

| `r` | `q` | `g` | ausgeführt | abgelaufen | abgelehnt (Überlast) |
|---|---|---|---|---|---|
| 20 | 100 | 2,0 | 41 | 59 | 0 |
| 50 | 100 | 2,0 | 100 | 0 | 0 |
| 20 | 10 | 0,5 | 10 (11) | 0 | 90 (89) |
| 1 | 1000 | 30 | 31 | 69 | 0 |
| 50 | 1 | 0,5 | 1 (2) | 0 | 99 (98) |

#### 7.5.2 Gleichmässige Eingangsrate – Herleitung der Überlast-Schwelle [V]

Voraussetzungen: Modell oben; leere Warteschlange zu Beginn; Eingänge gleichmässig mit Rate `λ` während `T`
(Zeitpunkte `k / λ`); KNX verbunden, keine Sendefehler, keine abhängigen Verwerfungen; Senden mit konstanter
Rate `r` (bzw. `r_eff`), solange die Warteschlange nicht leer ist; kontinuierliche Näherung, wo nicht anders
angegeben. Für `λ ≤ r` entsteht kein Rückstand: alles wird ausgeführt. Im Folgenden gilt `λ > r`.

**Grundbeziehung (FIFO):** Entfernt wird nur am Kopf (Senden oder Ablauf); alle jüngeren Befehle bleiben in
Eingangsreihenfolge stehen. Solange nichts abgelehnt wurde, enthält die Warteschlange deshalb **genau die
Eingänge der letzten `A(t)` Sekunden**:

`L(t) = λ · A(t)`

Die Länge folgt also allein aus dem Alter des ältesten wartenden Befehls.

**Alter des ältesten Befehls:** Bis zum Zeitpunkt `t` wurden `r · t` Befehle gesendet. Der älteste wartende ist
der Eingang Nummer `r · t`, eingetroffen bei `r · t / λ`. Damit gilt `A(t) = t · (1 − r/λ)`. Ein Befehl läuft ab,
sobald `A(t)` den Wert `g` übersteigt; die Abläufe beginnen bei `t* = g · λ / (λ − r)`. Danach bleibt `A(t)` bei
`g`: Jeder Befehl am Kopf wird entweder knapp vor Erreichen von `g` gesendet oder läuft bei `g` ab.

**Länge der Warteschlange** (`0 ≤ t ≤ T`): `L(t) = min( (λ − r) · t ; λ · g )`

1. **Phase 1** (`t < t*`): `L` wächst mit `λ − r` – Eingänge minus gesendete Befehle.
2. **Phase 2** (`t ≥ t*`): `L` bleibt bei `λ · g` (bei `t*` stetiger Übergang, `(λ − r) · t* = λ · g`). Pro
   Sekunde treffen `λ` Befehle ein, `r` werden gesendet, `λ − r` laufen ab. Gesendet wird immer der Befehl an
   der Altersgrenze `g`, der sonst im nächsten Augenblick abgelaufen wäre. Senden entscheidet in Phase 2 nur
   noch, **ob** der älteste Befehl gesendet wird oder abläuft, nicht, **wie viele** Plätze frei sind.
3. **Nach Eingangsende** (`t > T`): `L` nimmt ab; mangels Eingängen gibt es keine Ablehnungen mehr. Abläufe
   gibt es auch dann nur, wenn `A(t)` den Wert `g` erreicht: bei `T ≥ t*` ab `t*`, bei `T < t*` genau dann, wenn
   der Rückstand `(λ − r) · T` grösser ist als `r · g` (der Stoss in 7.5.1 ist der Grenzfall `T → 0`).
4. **Überlast-Ablehnungen:** Der höchste Stand ist `L_max = min( (λ − r) · T ; λ · g )`. Abgelehnt wird, wenn
   `L_max > q`, also wenn **beide** Bedingungen gelten: `(λ − r) · T > q` (Rückstand am Eingangsende grösser
   als die Warteschlange) **und** `λ · g > q` (Eingänge einer Gültigkeitsdauer grösser als die Warteschlange).
   Die erste Ablehnung erfolgt bei `t_q = q / (λ − r)`; wegen `q < λ · g` liegt `t_q` vor `t*`. (Das ist die
   kontinuierliche Näherung; zum Verhalten genau auf der Grenze siehe «Bedeutung der Schwelle».)

**Schwelle:** `λ_grenz(T) = max( q / g ; r + q / T )`

Für den Dauerbetrieb (`T → ∞`) gilt `λ_grenz = max( q / g ; r )`:
- **`q > r · g`** (Standardwerte): Grenze `q / g`. Für `r < λ < q / g` gibt es keine Ablehnungen; der
  Überschuss läuft ab. Zu `λ = q / g` siehe «Bedeutung der Schwelle».
- **`q ≤ r · g`** (z. B. `r` = 50, `q` = 100, `g` = 2,0): Grenze `r`. Jede dauerhafte Eingangsrate über `r`
  führt zu Ablehnungen. Abläufe gibt es nicht, weil der älteste Befehl höchstens `q / r ≤ g` wartet; Überlast
  äussert sich nur als Ablehnung.

| Eingangsdauer `T` | Schwelle allgemein | Standardwerte |
|---|---|---|
| `T` = 1 s | `r + q / T` | 20 + 100 = **120 Befehle/s** |
| `T` = `g` = 2 s | `r + q / g` | 20 + 50 = **70 Befehle/s** |
| `T` = 3 s | `max(q/g ; r + q/T)` | max(50 ; 53,3) = **53,3 Befehle/s** |
| `T` ≥ `q / (q/g − r)` (nur bei `q > r · g`; hier ≥ 3,3 s), dauerhaft | `q / g` | **50 Befehle/s** |
| dauerhaft bei `q ≤ r · g` | `r + q / T`, für `T → ∞` gegen `r` | (bei Standardwerten nicht zutreffend) |

**Bedeutung der Schwelle:** `λ_grenz(T)` ist der **Grenzwert der kontinuierlichen Näherung**. Er ist **keine
Zusicherung**, dass genau auf dem Grenzwert keine Ablehnung auftritt. Zu unterscheiden sind:

| Eingangsrate | kontinuierliche Näherung | diskretes Modell (Annahme a: Alter ≤ `g`) |
|---|---|---|
| `λ < λ_grenz(T)` | keine Ablehnung | keine Ablehnung (alle geprüften Fälle) |
| `λ = λ_grenz(T)`, kurze Eingänge (`r + q/T` massgebend) | `L_max` erreicht genau `q`, keine Ablehnung | keine Ablehnung in allen geprüften Fällen (Standardwerte, `T` = 0,5 bis 3,3 s in Schritten von 0,1 s, beide Reihenfolgen); keine allgemeine Zusicherung (Diskretisierung ± 1) |
| `λ = q / g`, Dauerbetrieb (nur bei `q > r · g`, Eingang länger als `t*`) | `L` erreicht genau `q`, keine Ablehnung | **Ablehnungen**, periodisch und mit der Dauer wachsend (Standardwerte: erste bei 3,34 s, danach etwa alle 2,0 s; 9 in 20 s, 146 in 300 s) |
| `λ > λ_grenz(T)` | Ablehnungen ab `t_q` | Ablehnungen |

Ablehnungsfrei ist also nur der Bereich **unterhalb** der Schwelle. Im Dauerbetrieb lautet die Bedingung für
Ablehnungen im diskreten Modell unter Annahme a `λ · g ≥ q` statt `λ · g > q`. Für `λ · g < q` ist die
Ablehnungsfreiheit allgemein gezeigt (siehe «Phasenlage» unten); dass bei `λ · g = q` Ablehnungen auftreten, ist
nur für die geprüften Fälle belegt. Die Grundformel bleibt als
Grenzwert richtig; der Unterschied betrifft nur den Grenzfall selbst.

**Mechanismus genau auf `q / g`:** Bei `λ = q / g` beträgt der Eingangsabstand genau `g / q`. Im Zeitpunkt `t`
eines Eingangs liegen im geschlossenen Zeitraum `[t − g, t]` deshalb `q + 1` Eingänge: der neue und `q` frühere.
Der älteste hat das Alter genau `g` und gilt nach Annahme a noch als gültig; die Bereinigung entfernt ihn nicht.
Warten alle `q` früheren noch, weil keiner von ihnen gesendet oder abgelehnt wurde, ist die Warteschlange voll
und der neue Befehl wird abgelehnt. Die Ablehnung schafft für eine gewisse Zeit eine Lücke; danach wiederholt
sich die Lage. Knapp darunter (`λ` = 0,999 · `q / g`) liegen höchstens `q` Eingänge im Zeitraum, es gibt keine
Ablehnung. Mit «gültig nur bei Alter < `g`» wird der älteste Befehl bei der Bereinigung entfernt, es gibt
ebenfalls keine Ablehnung.

Gültigkeitsbedingungen dieser Aussage: Annahme a; exakt gleichmässige Eingänge; `q > r · g`; Eingang länger als
`t*`. Simulativ geprüft wurden sechs Parametersätze während 300 s: die Standardwerte und (`r`, `q`, `g`) =
(1, 100, 2), (20, 1000, 30), (5, 3, 0,5), (10, 50, 1), (20, 100, 1,5). In allen sechs gab es bei `λ = q / g`
Ablehnungen und bei «Alter < `g`» keine. `λ` = 0,999 · `q / g` wurde für vier dieser Sätze gerechnet
(Standardwerte, (1, 100, 2), (20, 1000, 30), (5, 3, 0,5)), jeweils ohne Ablehnung.

**Phasenlage:** Systematisch variiert wurde sie nur bei den Standardwerten (`λ` = 50, `T` = 300 s), und zwar mit
vier Verschiebungen der Eingänge gegenüber dem Sendetakt (0; 0,001; 0,01; 7/300 s). Alle vier ergaben 146
Ablehnungen. Die übrigen fünf Parametersätze wurden nur ohne Verschiebung gerechnet. Bei gleichzeitigem Eingang
und Sendezeitpunkt wurde dort nur die Reihenfolge «zuerst Annahme» verwendet. Eine allgemeine Unabhängigkeit
des Ergebnisses genau auf `q / g` von der Phasenlage ist damit **nicht** nachgewiesen. Anzahl und Zeitpunkte der
Ablehnungen können bei anderen Parametern oder Phasenlagen abweichen. Allgemein und unabhängig von Phasenlage
und Sendetakt gilt nur der Bereich darunter: Bei `λ · g < q` stammen alle wartenden Befehle (Alter ≤ `g`) aus dem
Zeitraum `[t − g, t]`, und dieser enthält einschliesslich des neuen Befehls höchstens `⌊λ · g⌋ + 1 ≤ q` Eingänge.
Ein neuer Befehl wird deshalb nie wegen Überlast abgelehnt.

Bei `q ≤ r · g` ist die Dauerschwelle `r`; bei `λ = r`
entsteht kein Rückstand und es gibt keine Ablehnung (geprüft: `r` = 50, `q` = 100, `g` = 2,0 und `r` = 20,
`q` = 10, `g` = 2,0). Im realen Betrieb sind die Eingänge nicht exakt gleichmässig. Der Grenzfall ist dort
praktisch nicht genau erreichbar, Eingänge in seiner Nähe können aber vereinzelt abgelehnt werden.

**Dauerzustand über der Schwelle** (`T` lang): Warteschlange voll; je Sekunde angenommen etwa `max(q/g ; r)`,
gesendet `r`, abgelaufen `max(q/g − r ; 0)`, abgelehnt `λ − max(q/g ; r)`. Standardwerte, `λ` = 60: angenommen
50, gesendet 20, abgelaufen 30, abgelehnt 10 pro Sekunde.

**Prüfung der Hypothese «die Länge wächst mit `λ − r`»:** Sie gilt nur in Phase 1. Allein angewendet ergäbe sie
die Schwelle `r + q / T`. Diese strebt für lange Eingänge gegen `r`: Jede dauerhafte Rate über 20/s müsste dann
zu Ablehnungen führen. Das widerspricht Modell und Simulation (`λ` = 21/s während 100 s und 300 s: keine
Ablehnung, Abläufe ab etwa 42 s = `t*`; `λ` = 49/s während 300 s: keine Ablehnung). Massgebend als Dauerschwelle
ist `r` nur bei `q ≤ r · g`. Die Annahme der Fassung 5 «Länge strebt gegen `λ · g`» bleibt richtig; ihre
Begründung war ungenau. Die Warteschlange enthält die Eingänge der letzten `g` Sekunden, obwohl gesendet wird,
weil gesendete Befehle immer vom Kopf stammen, also an der Altersgrenze stehen (Grundbeziehung oben).

**Prüfung der Näherung `r + q / g`:** Sie gilt nur für eine Eingangsdauer von etwa `g`. Für länger anhaltende
Eingänge ist sie zu hoch (Phase 2), für kürzere zu niedrig. Die Angabe `> q / g` gilt nur für den Dauerbetrieb
und nur bei `q > r · g`. Die Schwelle `max(q/g ; r + q/T)` ersetzt beide.

**Prüfung durch Simulation** (nur Konzeptprüfung, nicht Teil des Projekts, kein Nachweis für die
Implementierung): ereignisdiskretes Modell nach der Tabelle oben mit exakter Bruchrechnung (keine
Gleitkomma-Rundung); leere Warteschlange; Eingänge bei `k / λ` für `k / λ < T`; Beobachtung bis die
Warteschlange leer ist; gültig bei Alter ≤ `g` (Annahme a); Bereinigung nur bei Annahme und Senden; Ablehnung,
wenn nach der Bereinigung `q` Einträge warten; Ablauf ohne Sendeabstand; Eingang und Sendezeitpunkt zur
gleichen Zeit für die folgende Tabelle in beiden Reihenfolgen gerechnet (bei gleichmässigem Eingang identische
Ergebnisse, beim Stoss ± 1 nach 7.5.1). Bilanz und «kein ausgeführter Befehl älter als `g`» in jedem Lauf erfüllt. Standardwerte, wo
nicht anders angegeben:

| Fall | `T` | `λ` (unter / auf / über der Schwelle) | abgelehnt (Überlast) | Schwelle nach Formel |
|---|---|---|---|---|
| kurz | 1 s | 119 / 120 / 121 | 0 / 0 / 1 | 120 |
| kurz | 2 s | 68 / 69 / 70 / 71 / 72 | 0 / 0 / 0 / 2 / 4 | 70 |
| mittel | 3 s | 52 / 53 / 53⅓ / 54 / 55 | 0 / 0 / 0 / 2 / 5 | 53,3 |
| beide Bedingungen gleichzeitig | 3⅓ s | 49 / 50 / 51 | 0 / 0 / 3 | 50 |
| lang | 20 s | 48 / 49 / 50 / 51 / 52 | 0 / 0 / 9 / 27 / 45 | 50 |
| dauerhaft | 300 s | 49 / 50 / 51 | 0 / 146 / 440 | 50 |
| knapp über `r`, dauerhaft | 100 s | 21 | 0 (abgelaufen 60, ab 42,05 s) | 50 |
| Ablauf nach Eingangsende | 2 s | 39 / 40 / 41 | 0 / 0 / 0 (abgelaufen 0 / 0 / 2) | Ablauf bei Rückstand > `r · g` = 40 |
| `q ≤ r · g`: `r` = 50, `q` = 100, `g` = 2,0 | 60 s | 50⅔ / 51⅔ / 52⅔ | 0 / 0 / 60 (nie abgelaufen) | `r + q/T` = 51,7 |
| `q ≤ r · g`: `r` = 20, `q` = 10, `g` = 2,0 | 60 s | 19⅙ / 20⅙ / 21⅙ | 0 / 0 / 61 (nie abgelaufen) | `r + q/T` = 20,2 |
| Stoss | – | `B` = 100 / 101 / 102 | 0 / 0–1 / 1–2 | über `q` (± 1, Annahme c) |

Ergebnis und Unterschiede zur Theorie:
- **Kurze und mittlere Eingänge:** Die Simulation trifft die Schwelle. Unter und auf der Schwelle gab es in
  allen geprüften Fällen keine Ablehnung, knapp darüber gibt es Ablehnungen.
- **Dauerbetrieb genau auf `q / g`:** Das diskrete Modell lehnt etwa 0,5 Befehle/s ab (9 in 20 s, 146 in 300 s).
  Den Mechanismus erklärt «Bedeutung der Schwelle». Mit «gültig nur bei Alter < `g`» ergibt dieselbe Rechnung
  bei `λ` = 50 keine Ablehnung (20 s und 300 s). Das Ergebnis genau auf der Dauerschwelle hängt also vom
  Randvergleich ab und wächst mit der Dauer; es ist kein konstanter Rundungsfehler von ± 1. Knapp unter der
  Schwelle (49/s, 300 s) gibt es keine Ablehnung.
- **Über der Dauerschwelle** liegen die Ablehnungen etwa 0,5–0,7 je Sekunde über der kontinuierlichen Näherung
  (`λ` = 52, `T` = 20 s: 45 statt 33,8; `λ` = 51, `T` = 60 s: 84 statt 56,8). Ursache ist derselbe Randeffekt.
  Mit «Alter < `g`» ergibt das Modell bei `T` = 20 s für 51/s und 52/s 18 bzw. 36 Ablehnungen.
- **Werte der Fassung 5 für `T` = 20 s:** Fassung 5 nannte für `λ` = 50 und `λ` = 52 die Werte 2 und 38. Dieses
  Modell ergibt für dieselben Eingangsraten **9 (`λ` = 50) und 45 (`λ` = 52)**, in Übereinstimmung mit der Zeile
  «lang» der Tabelle (48 / 49 / 50 / 51 / 52 → 0 / 0 / 9 / 27 / 45). Die Werte wurden mit dem Modellskript in
  beiden Reihenfolgen für gleichzeitige Ereignisse erneut gerechnet und bestätigt: 1000 / 1020 / 1040 Eingänge bei
  50 / 51 / 52 Befehlen/s, Beobachtung bis die Warteschlange leer ist. Die Werte der Fassung 5 sind damit nicht
  reproduzierbar. Das damalige Skript liegt nicht mehr vor; vermutlich wich es beim Randvergleich oder bei der
  Zeitdarstellung ab. Für `T` = 2 s und 3 s sind die Werte der Fassung 5 bestätigt (0 / 0 / 4 bzw. 0 / 5).
- **Effektive Rate:** Mit `r_eff` = 18 sinkt die Schwelle bei `T` = 2 s auf 68 (Simulation: 68 → 0, 69 → 2
  Ablehnungen). Die Dauerschwelle `q / g` hängt nicht von `r` ab und bleibt 50.

Bei gleichmässiger Eingangsrate gilt für die Standardwerte:

| Eingangsrate | Verhalten |
|---|---|
| bis 20/s | alles wird ausgeführt |
| über 20/s und unter `λ_grenz(T)` | ausgeführt etwa 20/s; der Überschuss läuft ab (ab `t*`, bei kurzen Eingängen nur bei Rückstand über 40); keine Ablehnungen |
| genau `λ_grenz(T)` | kurze Eingänge: in den geprüften Fällen keine Ablehnung; Dauerbetrieb (50/s): vereinzelte, periodische Ablehnungen (etwa 0,5/s, Annahme a) |
| über `λ_grenz(T)` | zusätzlich Ablehnungen wegen Überlast, ab `t_q = q / (λ − r)`; im Dauerzustand werden etwa 50/s angenommen |

**Theorie und tatsächliches Verhalten:** Zu unterscheiden sind drei Ebenen.
1. **Kontinuierliche Näherung** (Formeln oben): Sie liefert die Schwelle und die Zeitpunkte `t*` und `t_q`.
2. **Diskretes Modell** (Simulation): Es bestätigt die Schwelle für kurze und mittlere Eingänge in allen
   geprüften Fällen. Im
   Dauerbetrieb zeigt es auf der Schwelle den beschriebenen Randeffekt; die Ablehnungszahlen über der Schwelle
   liegen etwas über der Näherung.
3. **Implementierung:** Zusätzliche Abweichungen entstehen durch die effektive Rate (`r_eff` ≤ `r`, Annahme b),
   die Thread-Übergabe (das Alter zählt ab Empfang, die Annahme erfolgt erst in der Schleife: Befehle laufen um
   die Übergabezeit früher ab), die Zeitauflösung und Gleitkommavergleiche am Rand `g`, die Reihenfolge beim
   Stoss (Annahme c), ungleichmässige Eingänge, Sendefehler, abhängige Verwerfungen und KNX-Unterbrüche.

Verbindlich geprüft werden deshalb die Bilanz und die Regeln (7.5.3, Kapitel 10). Die Schwelle wird in Unit-Tests
mit simulierter Uhr knapp darunter und knapp darüber geprüft (T-LAST-9 bis 11); genau auf der Dauerschwelle
werden nur Bilanz und Regeln geprüft und die Zahl wird ausgewiesen. Am echten System wird die Schwelle nur
beobachtet.

**Hinweis beim Start [V]:**
- Ist `q > r · g`: «Hinweis: Die Warteschlange (100) ist grösser als die Zahl der Befehle, die innerhalb der
  Gültigkeitsdauer gesendet werden können (etwa 40). Bei Stau verfallen Befehle.» Die Bedingung ist bestätigt:
  Nur bei `q > r · g` können bei der Rate `r` Befehle wegen Stau ablaufen (7.5.1, 7.5.2). Bei `q ≤ r · g`
  äussert sich Überlast nur als Ablehnung. Mit `r_eff < r` sind Abläufe auch knapp darunter möglich.
- Immer im Protokoll, berechnet aus den eingestellten Werten (Dauerschwelle `max(q/g ; r)`): «Sendewerk:
  20 Telegramme/s, Warteschlange 100, Gültigkeit 2,0 s; Überlast-Ablehnungen bei Stössen über 100 Befehle oder
  dauerhaft ab etwa 50 Befehlen/s.»

Kein Fehler; die Werte bleiben wie konfiguriert.

#### 7.5.3 Zähler und Bilanz [V]

Jeder Befehl, der das Sendewerk erreicht, endet in **genau einem** Endzustand. Zähler (seit Start; sichtbar im
Verbindungsstatus; beim Beenden ins Protokoll):

| Zähler | Bedeutung | Pfad |
|---|---|---|
| `eingegangen` | alle Befehle, die das Sendewerk erreicht haben | Eingang |
| `angenommen` | in die Warteschlange aufgenommen | Annahme |
| `abgelehnt_ueberlast` | wegen voller Warteschlange abgelehnt | Ablehnung |
| `abgelehnt_getrennt` | wegen getrennter KNX-Verbindung abgelehnt | Ablehnung |
| `abgelehnt_beenden` | nach Beginn des Beendens eingetroffen | Ablehnung |
| `ausgefuehrt` | erfolgreich an KNX übergeben | Ausführung |
| `sendefehler` | Fehler bei der Übergabe an xknx (keine Wiederholung) | Ausführung |
| `abgelaufen` | wegen Gültigkeitsdauer verworfen (Bereinigung oder Prüfung vor dem Senden) | Verwerfung |
| `verworfen_abhaengig` | abhängiger Befehl nach 7.4.3 nicht gesendet | Verwerfung |
| `verworfen_unterbruch` | bei KNX-Unterbruch verworfen | Verwerfung |
| `verworfen_konfigwechsel` | bei Konfigurationswechsel verworfen | Verwerfung |
| `verworfen_beenden` | beim regulären Beenden verworfen (8.2) | Verwerfung |
| `wartend` | aktuelle Länge der Warteschlange (kein Endzustand) | – |

Bilanz (Invarianten, nach jedem Verarbeitungsschritt in jedem Sendewerk-Test geprüft):
- `eingegangen = angenommen + abgelehnt_ueberlast + abgelehnt_getrennt + abgelehnt_beenden`
- `angenommen = ausgefuehrt + sendefehler + abgelaufen + verworfen_abhaengig + verworfen_unterbruch + verworfen_konfigwechsel + verworfen_beenden + wartend`

Vollständigkeit: Ein eingegangener Befehl wird entweder angenommen oder auf genau einem der drei
Ablehnungspfade abgelehnt. Ein angenommener Befehl verlässt die Warteschlange über genau einen der Pfade
Ausführung, Sendefehler oder eine der fünf Verwerfungsarten, oder er ist noch `wartend`. Weitere Pfade gibt es
nicht.

Zählregeln [V]:
- **Reihenfolge der Prüfungen vor dem Senden:** zuerst Gültigkeit, dann Abhängigkeit. Ein abhängiger Befehl, der
  bereits abgelaufen ist, zählt nur als `abgelaufen`, **nicht** zusätzlich als `verworfen_abhaengig`.
- Das «Schicksal» eines Fahrbefehls für 7.4.3 (z. B. «verworfen») ist ein interner Vermerk, **kein** Zähler; ein
  abgelehnter Fahrbefehl zählt nur einmal unter `abgelehnt_…`.
- Alle Zustandswechsel und Zählungen erfolgen in der KNX-Schleife (ein Thread). Die Bilanz gilt deshalb zwischen
  zwei Verarbeitungsschritten immer exakt.
- Befehle, die schon vor dem Sendewerk scheitern (ungültiger Wert, unbekanntes Topic), erreichen das Sendewerk
  nicht; sie werden in der Diagnose gezählt, nicht in dieser Bilanz.

**Diagnosemeldungen [V]** – verständlich, mit Bezeichnung und Topic. Massenereignisse werden zusammengefasst,
damit das Protokoll bei einer Flut nicht selbst überläuft (erstes Ereignis einzeln, danach höchstens eine
Zusammenfassung pro Sekunde):
- «Befehl «Rollladen Büro AB» abgelaufen (wartete 2,3 s, Gültigkeit 2,0 s) – nicht gesendet.»
- «Befehl «Licht Flur» abgelehnt: Warteschlange voll (100 Befehle) – Überlast.»
- «STOP «Jalousie Büro Schritt» nicht gesendet: ein Fahrbefehl wurde kurz zuvor verworfen (Fahr-GA 2/1/0).»
- «Überlast: in der letzten Sekunde 37 Befehle abgelaufen, 12 abgelehnt.»
- «KNX getrennt: 5 ausstehende Befehle verworfen.»
- «Beenden: 3 ausstehende Befehle verworfen.»

---

## 8. Bestehende Funktionen, Fehlerbehandlung und Oberfläche

### 8.1 Überführung der Original-Funktionen (F0, F3, F4) [E/V]

Die Funktionen werden als **Testprofil** (Mapping-Datei im Format 1, Ebene A, `config/test/`) bereitgestellt –
nicht im Code. Aufnahme ins Repository spätestens in AP7.6 (F-E).

| Original-Funktion | Abbildung (generisch) |
|---|---|
| Büro, Flur (Schalten mit Status) | F3-Paar: `mqtt_zu_knx` 1.001 auf Schalt-GA + `knx_zu_mqtt` 1.001 von Status-GA, gleiches Topic |
| Hauptschalter, Dimmen EIN/AUS | `mqtt_zu_knx` 1.001 |
| Dimmer-Feedback | `knx_zu_mqtt` 5.001 |
| Dimmen relativ | `mqtt_zu_knx` 3.007; `UP`/`DOWN` = Schritt 3, Schritte 1–7 (F9) |
| Rollladen/Jalousie bewegen, Schritt/Stopp | `mqtt_zu_knx` 1.008 bzw. 1.007; `STEP_UP`/`STEP_DOWN`/`STOP` über Übersetzung (E16) |
| Position | `knx_zu_mqtt` 5.001 von der Feedback-GA, direkte Weiterleitung (F4) |
| Lamellenwinkel | 5.003 in beiden Richtungen (im ETS-Testprojekt ohne GA, F7) |
| Telegrammmonitor | generisch (8.5) |
| Bedienungs-Tabs des Originals | später (F5) |

**Bewusste Abweichungen gegenüber dem Original:** keine berechneten Zwischenpositionen der Beschattung (F4);
keine Startabfrage (F6); Dimmschritte 6/7 möglich (F9); Topics mit Teamsegment (E2); verspätete Befehle
verfallen, STOP/Schritt kurz nach einem verworfenen Fahrbefehl wird nicht gesendet (P2, 7.4.3).

### 8.2 Start und Ende [V]

| Start | Ende (Fenster schliessen, Ctrl+C, Fehler) |
|---|---|
| 1. `bridge.json` laden (Fehler → Meldung, Exit-Code ≠ 0) | 1. keine neuen Befehle annehmen (`abgelehnt_beenden`); ausstehende Befehle verwerfen (`verworfen_beenden`) und protokollieren; Zählerstand ins Protokoll |
| 2. Logging, Oberfläche | 2. `offline` (retained), MQTT `disconnect()`, `loop_stop()` |
| 3. KNX-Thread, Sendewerk, Verbindung im Hintergrund | 3. `xknx.stop()`, Schleife beenden, Thread mit Frist beenden |
| 4. MQTT mit Client-ID (F-F) und Last Will `…/team<n>/bridge/status` = `offline`; bei Erfolg `online` | 4. Oberfläche schliessen |
| 5. aktive Mapping-Konfiguration laden (E15), nur `…/set` abonnieren (P1); keine Leseabfragen (F6) | |

### 8.3 Fehlerfälle

| Fall | Verhalten | |
|---|---|---|
| ungültige Mapping-Datei | Fehlerliste; aktive + gespeicherte Konfiguration unverändert | [E] E15 |
| gültige Datei mit Hinweisen (H1) | wird übernommen, Hinweise angezeigt | [E] F-B |
| gespeicherte Konfiguration ungültig/fehlend | Start ohne Zuordnungen, deutlicher Hinweis | [E] |
| KNX nicht erreichbar / Unterbruch | Status «KNX getrennt», Wiederverbindung im Hintergrund (xknx `auto_reconnect`, 3 s); neue Befehle abgelehnt (`abgelehnt_getrennt`), ausstehende verworfen (`verworfen_unterbruch`), jeweils protokolliert | [E] P2 / [V] |
| Broker fehlt beim Start | Bridge startet; Wiederholung im Hintergrund (im `mqtt_kanal`, nicht in `common`) | [V] |
| MQTT-Unterbruch | Paho-Wiederverbindung 1–30 s, Abos erneuert, `online` neu gemeldet | [E] `mqtt_hilfe` |
| ungültiger MQTT-Wert / unbekanntes oder fremdes Topic | kein Telegramm; Diagnose | [V] |
| Warteschlange voll | neuer Befehl abgelehnt, protokolliert, Zähler `abgelehnt_ueberlast` | [E] P2 |
| Befehl abgelaufen | verworfen, protokolliert, Zähler `abgelaufen` | [E] P2 |
| STOP/Schritt im Fenster einer offenen Verwerfung | nicht gesendet, protokolliert, Zähler `verworfen_abhaengig` (7.4.3); kann auch den STOP eines anderen, fahrenden Behangs betreffen (G-1a) | [E] P2 / [V] Mechanismus / [O] Grenze |
| STOP ausserhalb des Fensters nach verworfenem Fahrbefehl | gesendet; Lamellenschritt möglich (G-1b) | [O] Grenze |
| STOP bei laufender Fahrt abgelehnt oder abgelaufen | nicht gesendet, Meldung «STOP nicht ausgeführt»; Behang fährt bis Endlage (G-2) | [O] Grenze |
| Konfigurationswechsel | ausstehende Befehle verworfen (`verworfen_konfigwechsel`), protokolliert | [V] |
| Beenden | neue Befehle abgelehnt (`abgelehnt_beenden`), ausstehende verworfen (`verworfen_beenden`), protokolliert | [V] |
| Sendefehler | keine Wiederholung, Zähler `sendefehler` | [E] P2 |
| Konfiguration mit `q > r · g` | einmaliger Hinweis beim Start (7.5.2) | [V] |
| Status-GA nicht lesbar | ohne Bedeutung, da keine Startabfrage | [E] F6 |
| Fehler in einem Funktionsbaustein | Ereignis verworfen, Meldung, Baustein bleibt aktiv | [V] P4 |

### 8.4 Schutz vor Konflikten

- Zuordnungen: Regeln 3.1 auf der **geladenen** Konfiguration (F10), Übersetzungen nach E16 [E].
- Rückkopplung: S1–S6 (6.3) [E P1 / V].
- Teams: eigene Teamnummer in der Datei, eigener Teampräfix, eigenes KNX Virtual pro Team-PC (E1) → gleiche GA
  in mehreren Teams unkritisch; Client-ID je Team eindeutig (F-F); keine Zugriffstrennung auf dem Broker (E12).
- Simulator: `hallenbad`, `simulator`, `bridge` als erstes Topic-Segment reserviert (strukturell, F1) [E].

### 8.5 Oberfläche (F5) [E: Umfang / V: Gestaltung]

| Bereich | Inhalt |
|---|---|
| Verbindungsstatus | KNX (verbunden/getrennt, eigene Adresse), MQTT (verbunden/getrennt, Broker), aktive Konfiguration (Name, Anzahl, Zeitpunkt), Team, Client-ID, Sendewerk (Zähler nach 7.5 und eingestellte Werte `r`, `q`, `g`) |
| Zuordnungsübersicht | Tabelle der aktiven Zuordnungen (Bezeichnung, Richtung, Topic, GA, DPT, Übersetzung, letzter Wert); «Mapping-Datei laden …» mit Fehler- und Hinweisliste |
| Telegrammmonitor | empfangene Telegramme mit Zeit, Quelle, GA, Typ, Rohwert, dekodiertem Wert (falls die GA in der aktiven Konfiguration einen DPT hat); Filter «nur konfigurierte GA» / «alle»; Ereignisse (gesendet, abgelehnt, abgelaufen, abhängig verworfen, Fehler) mit den Diagnosemeldungen nach 7.5 |

---

## 9. K4-/DPT-Punkte

### 9.1 DPT [E]
Unterstützt: 1.001, 1.007, 1.008, 3.007, 5.001, 5.003 (E13), umgesetzt in `common.dpt`; im echten Verkehr
nachgewiesen nur 1.001 (K4). Weitere DPT über `common.dpt`; Schemaänderung nötig (K6).

### 9.2 Startabfrage (F6) [E]
Standardmässig **aus**. Das Feld `startabfrage` wird in 7.1 angelegt. Die spätere Option `true` [V]: je
meldender GA genau eine GroupValueRead über das Sendewerk, nicht blockierend, keine Wiederholung; ausbleibende
Antworten nur als Hinweis. Bis zu einer separaten Freigabe des Verhaltens wird `true` mit einem Hinweis
ignoriert [V]. Status-GA der Testanlage antworten nicht auf Leseanfragen (K4).

### 9.3 DPT 5.003 (F7) [E]
Keine Änderung am ETS-Testprojekt. Im echten Verkehr **nicht prüfbar**, solange keine Test-GA separat
freigegeben ist; Unit-Tests vollständig. Die fehlende GA 0/0/15 ist eine Eigenschaft der Testkonfiguration
ohne Folgen für einen Standard.

---

## 10. Testkonzept

| Stufe | Inhalt | Umgebung |
|---|---|---|
| **1 Unit** | Engine (beide Richtungen, F3-Paare, mehrere meldende Zuordnungen je GA, alle sechs DPT, E16, ungültige Werte, Tabellentausch); Bausteine mit Test-Baustein (P4); Sendewerk mit simulierter Uhr (P2: T-P2, T-AB, T-LAST); aktive Konfiguration (E15, falsches Team, 501 Zuordnungen, > 1 MB, Neustart); MQTT-Kanal mit Fake-Client; KNX-Kanal mit nachgebildeten Telegrammen | ohne Netz |
| **2 MQTT** | echter Broker: online/offline, Last Will bei hartem Abbruch, Wiederverbindung, retained Status, Client-ID | `test.mosquitto.org`, eigene Testbasis |
| **3 KNX Virtual** | mit Testprofil (Ebene A): F3-Paar Büro/Flur, Empfang und Senden je verfügbarer DPT; Fahr-/STOP-Folge Rollladen/Jalousie; KNX-Unterbruch | dieser PC; nur ausdrücklich identifizierte Test-GA; Ausgangszustand wiederherstellen (Vorgehen K4b) |
| **4 mehrere Teams** | zwei Bridges (Team 1, 2) mit **unterschiedlichen** Mapping-Dateien für dieselbe Funktion; verschiedene Client-IDs; keine teamfremden Reaktionen | Broker + KNX Virtual |
| **5 Fehler/Wiederanlauf** | ungültige Dateien, Abbruch beim Speichern, Broker/KNX fehlen beim Start, Unterbrüche, Telegrammflut | gemischt |
| **6 DPT** | Unit: alle sechs; echter Verkehr: 1.001 (erledigt), 1.007/1.008, 3.007, 5.001; 5.003 nicht möglich (F7) | Unit + KNX Virtual |
| **Regression AP6** | A1–A7 (Kapitel 3.5, 3.6) | ohne Netz |

**Rückkopplung (P1)** – Unit, zusätzlich T-P1-6/7 auf Stufe 2/3:

| Nr. | Test | erwartet |
|---|---|---|
| T-P1-1 | MQTT `…/set` einer sendenden Zuordnung | genau ein `KnxBefehl` auf die richtige GA |
| T-P1-2 | KNX-Telegramm auf GA einer meldenden Zuordnung | genau ein `MqttStatus` auf `…/status`, **kein** `KnxBefehl` |
| T-P1-3 | F3-Paar: `…/set` → Schalt-GA; Status-GA → `…/status`; Telegramm auf der Schalt-GA | Befehl nur an Schalt-GA; Status nur von Status-GA; Schalt-GA erzeugt keinen Status |
| T-P1-4 | Nachricht auf `…/status` (auch retained) und auf fremdem Teampräfix | nicht abonniert (S1); bei Zustellung durch den Fake trotzdem verworfen (S2); kein Befehl |
| T-P1-5 | jedes KNX-Ereignis in allen Zuordnungsarten (inkl. `bidirektional`) und mit Test-Baustein, dessen `bei_knx` einen Befehl liefert | Ergebnis enthält nie einen `KnxBefehl`; Baustein-Befehl verworfen und gemeldet |
| T-P1-6 | echter Broker: Bridge veröffentlicht Status; Abos der Bridge prüfen | Status erreicht die Bridge nicht; Sendezähler unverändert |
| T-P1-7 | KNX Virtual mit Testprofil: `…/set` Büro EIN → Rückmeldung Status-GA → `…/status` EIN | genau ein Schreibtelegramm; danach kein weiteres |

**Sendewerk (P2)** – Unit mit simulierter Uhr und Fake-KNX; in **jedem** Test werden die Bilanz-Invarianten
(7.5.3) nach jedem Verarbeitungsschritt und die Regeln «kein ausgeführter Befehl älter als `g`», «Reihenfolge erhalten», «Abstand ≥ `1/r`» geprüft:

| Nr. | Test | erwartet |
|---|---|---|
| T-P2-1 | 100 Befehle annehmen, dann ein 101. (Standardwerte, alle gültig) | 101. abgelehnt, Zähler `abgelehnt_ueberlast` = 1; die 100 bleiben |
| T-P2-2 | Befehl älter als `gueltigkeit_s` beim Senden | verworfen, protokolliert, nicht gesendet |
| T-P2-3 | gemischte Folge, ein Teil läuft ab | gültige Befehle in Annahmereihenfolge gesendet |
| T-P2-4 | volle Warteschlange mit abgelaufenen Einträgen, neuer Befehl | Bereinigung entfernt abgelaufene am Anfang; neuer Befehl angenommen |
| T-P2-5 | Rate 20/s, 40 Befehle | Abstand ≥ 50 ms; Dauer etwa 2 s |
| T-P2-6 | KNX-Unterbruch mit ausstehenden Befehlen | alle verworfen (`verworfen_unterbruch`), protokolliert; nach Wiederverbindung nichts nachgesendet |
| T-P2-7 | Fehler beim Senden | keine Wiederholung; Zähler `sendefehler`; nächster Befehl normal |
| T-P2-8 | andere Werte (Rate 5, Grösse 3, Gültigkeit 0,5 s) aus `bridge.json` | wirksam (keine festen Grenzen) |
| T-P2-9 | Einzelbefehl im Normalbetrieb | ohne Verzögerung über einen Sendeabstand hinaus gesendet |
| T-P2-10 | Beenden mit ausstehenden Befehlen; danach eintreffende Befehle | ausstehende `verworfen_beenden`, neue `abgelehnt_beenden`; nichts gesendet; Bilanz stimmt; Zählerstand im Protokoll |
| T-P2-11 | abhängiger Befehl, der zugleich abgelaufen ist und im Fenster einer offenen Verwerfung liegt | genau einmal gezählt, als `abgelaufen`; `verworfen_abhaengig` unverändert |
| T-P2-12 | abgelehnter Fahrbefehl (Überlast) | genau einmal gezählt (`abgelehnt_ueberlast`); sein Vermerk «verworfen» erscheint in keinem Zähler |
| T-P2-13 | Konfigurationswechsel mit ausstehenden Befehlen | `verworfen_konfigwechsel`; Bilanz stimmt |

**Abhängigkeit Fahr-/STOP-Befehle (P2, 7.4.3)** – Unit mit simulierter Uhr; Fahrbefehl = 1.008, STOP = 1.007;
«Fenster» und «offene Verwerfung» nach 7.4.3:

| Nr. | Test | erwartet |
|---|---|---|
| T-AB-1 | Fahrbefehl und STOP innerhalb der Gültigkeitsdauer, kein Stau | beide gesendet, in dieser Reihenfolge |
| T-AB-2 | Fahrbefehl läuft ab (Stau), STOP ist noch gültig | Fahrbefehl `abgelaufen`; STOP **nicht** gesendet, `verworfen_abhaengig`, Meldung |
| T-AB-3 | Warteschlange wird während einer Fahrt überlastet: Fahrbefehl gesendet, danach Flut, STOP | (a) STOP angenommen und gültig → gesendet; (b) STOP wegen Überlast abgelehnt → Meldung «STOP nicht ausgeführt» (G-2), keine Wiederholung; (c) STOP abgelaufen → ebenso |
| T-AB-4 | KNX-Verbindung bricht zwischen Fahrbefehl und STOP ab | (a) Fahrbefehl noch ausstehend: beide verworfen (`verworfen_unterbruch`), nichts nachgesendet; (b) Fahrbefehl gesendet, STOP während Unterbruch: abgelehnt (`abgelehnt_getrennt`); (c) Fahrbefehl beim Unterbruch verworfen, STOP nach Wiederverbindung im Fenster (z. B. mit `g` = 30 s): nicht gesendet (`verworfen_abhaengig`); ausserhalb des Fensters: gesendet |
| T-AB-5 | Konfigurationswechsel bei ausstehenden Fahr- und STOP-Befehlen | alle ausstehenden verworfen (`verworfen_konfigwechsel`); ein STOP im Fenster nach dem Wechsel wird nicht gesendet (Historie bleibt erhalten); danach normal |
| T-AB-6 | Fahrbefehl abgelehnt (Überlast), STOP danach angenommen | STOP nicht gesendet |
| T-AB-7 | Fahrbefehl verworfen, neuer Fahrbefehl auf **derselben Fahr-GA** gesendet, dann STOP | STOP gesendet (Verwerfung abgelöst) |
| T-AB-8 | STOP/Schritt ohne vorangehenden Fahrbefehl bzw. ausserhalb des Fensters einer Verwerfung | gesendet (eigenständiger Lamellenschritt; G-1b dokumentiert) |
| T-AB-9 | zwei Behänge (G-1a): Fahrbefehl A verworfen, STOP für den fahrenden Behang B im Fenster | STOP **nicht** gesendet, Meldung; B fährt bis Endlage (dokumentierte Grenze) |
| T-AB-10 | Befehle anderer DPT zwischen Fahrbefehl und STOP | unberührt; Reihenfolge erhalten |
| **T-AB-11** | Gegenfall: (1) Fahrbefehl Behang A (Fahr-GA A) verworfen; (2) Fahrbefehl Behang B (Fahr-GA B) angenommen und gesendet; (3) STOP für A im Fenster | STOP **nicht** gesendet (offene Verwerfung auf Fahr-GA A), `verworfen_abhaengig`, Meldung. Zusätzlich dokumentiert: dieselbe Folge mit einem STOP, der für B gemeint ist, wird gleich behandelt (nicht unterscheidbar, G-1a). Kontrollfall mit dem Mechanismus der Fassung 4: STOP würde gesendet (Nachweis des behobenen Fehlers) |
| T-AB-12 | Fahrbefehl A verworfen, später Fahrbefehl auf Zentral-GA gesendet, STOP im Fenster | STOP nicht gesendet (Verwerfung auf Fahr-GA A nicht durch dieselbe GA abgelöst) |

**Last und Parameterkombinationen (P2, 7.5)** – Unit mit simulierter Uhr; Stoss (7.5.1) und gleichmässige
Eingangsrate (7.5.2) werden getrennt geprüft:

| Nr. | Test | erwartet |
|---|---|---|
| T-LAST-1 | gleichmässig 100/s während 5 s, Standardwerte | ausgeführt etwa 20/s; Überlast-Ablehnungen ab etwa 1,25 s (`t_q`), Abläufe ab etwa 2,5 s (`t*`) gezählt; Bilanz stimmt; kein ausgeführter Befehl älter als 2 s |
| T-LAST-2 | gleichmässig knapp unter `r` (19/s) während 10 s | alles ausgeführt, nichts abgelaufen oder abgelehnt |
| T-LAST-3 | gleichmässig zwischen `r` und Schwelle (30/s) während 10 s | nichts abgelehnt; Überschuss läuft ab (ab `t*` = 6 s) |
| T-LAST-4 | Stoss von 100 Befehlen für jede Zeile der Tabelle 7.5.1 | Werte der Tabelle (± 1) |
| T-LAST-5 | Matrix: `r` ∈ {1, 20, 50}, `q` ∈ {1, 100, 1000}, `g` ∈ {0,5; 2,0; 30} mit den Mustern Stoss mit `q` und mit `q + 1` Befehlen sowie gleichmässig während `T` = 10 s: unter `r` (0,9 · `r`), zwischen `r` und `λ_grenz(10)` (Mitte), über `λ_grenz(10)` (1,5 · `λ_grenz(10)`) | Bilanz und die drei Regeln in allen 27 × 5 Fällen; Ablehnungen nur im Muster «über» (dort > 0) und beim Stoss mit `q + 1` (höchstens 1, je nach Übergabe-Reihenfolge, 7.5.1); bei `q ≤ r · g` in keinem Muster `abgelaufen` |
| T-LAST-6 | Startprüfung `q > r · g`; Protokollzeile mit Schwellen | Hinweis genau einmal; bei `q ≤ r · g` kein Hinweis; Protokollzeile immer, Dauerschwelle `max(q/g ; r)` (bei `q ≤ r · g` also `r`) |
| T-LAST-9 | Schwelle bei kurzer Eingangsdauer: `T` = 2 s, `λ` = 68 / 70 / 72 (Standardwerte, `λ_grenz` = 70) | 68: keine Ablehnung; 70: höchstens 1 (Randvergleich); 72: Ablehnungen > 0 (Modell: 4) |
| T-LAST-10 | Schwelle bei mittlerer Dauer: `T` = 3 s, `λ` = 52 / 160/3 / 55 (`λ_grenz` = 53,3) | 52: keine Ablehnung; 160/3: höchstens 1; 55: Ablehnungen > 0 (Modell: 5) |
| T-LAST-11 | Schwelle im Dauerbetrieb (`λ_grenz` = 50): (a) `T` = 20 s, `λ` = 48 / 52; (b) `T` = 20 s, `λ` = 50 genau auf der Schwelle; (c) Gegenprobe knapp über `r`: `λ` = 21 während 100 s | (a) 48: keine Ablehnung; 52: Ablehnungen > 0, erste nicht vor `t_q` ≈ 3,1 s (Modell: 45, Näherung 33,8); (b) Grenzfall, keine Zusicherung «keine Ablehnung»: unter Annahme a sind Ablehnungen zu erwarten (Modell: 9, periodisch ab 3,34 s; bei Alter < `g`: 0); geprüft werden Bilanz, Regeln und dass keine Ablehnung vor `t_q` ≈ 3,3 s erfolgt; die Zahl wird im Bericht ausgewiesen; (c) keine Ablehnung, Abläufe ab etwa 42 s (`t*`) |
| T-LAST-7 | Diagnosemeldungen bei Flut | erste Meldung einzeln, danach höchstens eine Zusammenfassung pro Sekunde |
| T-LAST-8 | Grenzwerte und Werte ausserhalb (`r` 0/1/50/51, `q` 0/1/1000/1001, `g` 0,4/0,5/30/30,1) | innerhalb gültig, ausserhalb mit verständlicher Meldung abgelehnt (Schritt 7.1, `test_konfiguration.py`) |

---

## 11. Risiken, Konflikte und offene Punkte

### 11.1 Konflikte mit bestehendem Stand

| Nr. | Konflikt | Stand |
|---|---|---|
| K1 | Gesamtarchitektur 1.1/1.2: Kopie des Originals, GA 0/0/1–0/0/15 fest | **entschieden** (F0/F10); Dokumentation mit C5 |
| K2 | `EINGEBAUTE_GA`/`EINGEBAUTE_TOPICS` und P7-Prüfung | **entschieden** (F10); Umsetzung C1 |
| K3 | keine separate Status-GA abbildbar | **entschieden** (F3); R-T3 ohne Formatänderung (C2) |
| K4 | «Hallenbad-Segment» für Bridge-Topics | **entschieden** (F1) |
| K5 | Bridge-Client-ID 26 Zeichen | **entschieden** (F2, F-F); C3 |
| K6 | neue DPT erfordern Schemaänderung | kein Handlungsbedarf in AP7 |

### 11.2 Risiken

| Nr. | Risiko | Massnahme |
|---|---|---|
| R1 | Änderung an `common.mapping` wirkt auf AP6 | nur Lockerung; Nachweis A1–A7 |
| R2 | ältere Programmstände lehnen neue Mapping-Dateien und neue `bridge.json` ab | Hinweis bei Freigabe; gemeinsamer Programmstand für Dozenten- und Team-PCs |
| R3 | unbekannter Zustand nach Neustart (keine Startabfrage) | retained Status auf dem Broker; spätere Option (F6) |
| R4 | DPT 5.003 nicht live prüfbar | dokumentiert (F7); Unit-Tests |
| R5 | Threads (Tkinter, Paho, asyncio) | reine Engine, unveränderliche Tabelle, ein Sendeablauf, definierte Übergaben |
| R6 | öffentlicher Broker ohne Zugriffstrennung | akzeptiert (E12) |
| R7 | doppelte Bridge desselben Teams → gleiche Client-ID | Diagnose «wiederholte Trennung» |
| R8 | Gültigkeitsdauer zu kurz bei langsamem System → berechtigte Befehle verfallen | konfigurierbar; Zähler `abgelaufen` sichtbar; Messung in Stufe 3/4 |
| R9 | externer Client spiegelt Status auf `/set` | ausserhalb der Bridge; Rate und Warteschlange begrenzen die Wirkung; Hinweis in der Dokumentation |
| R10 | Mehraufwand durch P2–P4 | Bausteine nur als Schnittstelle; Sendewerk klein und isoliert testbar |
| R11 | bei Stau werden angenommene Befehle nicht ausgeführt (Stoss von 100 bei Standardwerten: 59 verfallen; gleichmässig über 20/s: Überschuss verfällt, sobald der älteste Befehl `g` erreicht, d. h. ab `t*` bzw. bei einem Rückstand über `r · g` = 40) | zulässig [E]; Hinweis beim Start, Zähler, Bilanz, zusammengefasste Diagnose (7.5) |
| R12 | G-1: Zuordnung STOP ↔ Fahrbefehl je Behang mit Format 1 nicht zuverlässig möglich. (a) Im Fenster einer offenen Verwerfung wird auch der STOP eines anderen, fahrenden Behangs unterdrückt → Fahrt bis Endlage; (b) ausserhalb des Fensters kann ein STOP zu einem verworfenen Fahrbefehl gesendet werden → Lamellenschritt | feste Fehlerrichtung im Fenster (7.4.3); tritt nur nach einem Verwerfen auf; immer gemeldet; Feld `gruppe` nur nach separatem Entscheid (nicht in AP7) |
| R13 | STOP bei laufender Fahrt selbst verworfen → Fahrt bis Endlage (G-2) | gemeldet; Überlast-Ablehnungen bei Standardwerten erst bei Stössen über 100 Befehle oder gleichmässig über `max(50 ; 20 + 100/T)` Befehle/s; dauerhaft vereinzelt bereits genau bei 50 Befehlen/s (Grenzfall, 7.5.2) |
| R14 | Verhalten echter Aktoren bei isoliertem Schritt/Stopp weicht von der Annahme ab | Regel verwirft nur (nie zusätzliche Telegramme) → im ungünstigsten Fall wird ein unnötiger STOP unterdrückt; Prüfung in 7.6 |

### 11.3 Offene Punkte und technische Grenzen

Die bisherigen Fragen F-A bis F-G und O-1 bis O-8 sind entschieden (Kapitel 2.2, 2.4). Es verbleiben:

| Nr. | Punkt | Art | Vorschlag | blockiert AP7.1? |
|---|---|---|---|---|
| **G-1** | Ohne eindeutige Zuordnung zwischen Fahr- und Schritt/Stopp-Zuordnung je Behang ist eine zuverlässige Erkennung zusammengehöriger Befehle nicht möglich (G-1a räumlich, G-1b zeitlich, 7.4.1) | technische Grenze [O] | feste Fehlerrichtung nach 7.4.3; keine Formatänderung in AP7 [E]; optionales Feld `gruppe` nur als Vorschlag für eine spätere, separate Freigabe | nein (betrifft 7.4) |
| **G-2** | STOP bei laufender Fahrt kann bei Überlast/Unterbruch selbst verworfen werden | technische Grenze [O] | gemeldet; nur mit STOP-Priorisierung lösbar, die O-4 ausschliesst | nein |
| **V-1** | Mechanismus «offene Verwerfung» (7.4.3), ersetzt «Bezug bei Annahme» der Fassung 4 | Vorschlag [V] | freigeben mit dem Konzept | nein (betrifft 7.4) |
| **V-2** | Feldnamen `startabfrage`, `telegrammrate`, `warteschlange_max`, `gueltigkeit_s` | Vorschlag [V] | freigeben mit dem Konzept | **ja** (C4) |
| **V-3** | Detailentscheide F-A–F-G und O-1–O-8 im Entscheidungsprotokoll nur mit Verweis auf dieses Konzept aufführen | Vorschlag [V] | freigeben mit dem Konzept | **ja** (C5) |
| **V-4** | Verhalten bei `startabfrage: true` (bis zur Freigabe: Hinweis, ignoriert) | Vorschlag [V] | freigeben mit dem Konzept | nein |

---

## 12. Umsetzungsschritte AP7.1 ff. [V]

Jeder Schritt: Vorschlag → Freigabe → Umsetzung → Bericht → Abnahme → separater Commit-Entscheid.

| Schritt | Inhalt | Dateien | Tests / Abnahme |
|---|---|---|---|
| **7.1 Grundlagen in `common`** | C1 (F10, O-6), C2 (F3, H1/F-B), C3 (F-F), C4 (F6, F-G, O-2, O-3), C5 (Dokumentation, E20 ff., O-7), C6 (ETS-Testdatei, `config/test/LIESMICH.md`, O-8) | `src/common/mapping.py`, `topics.py`, `konfiguration.py`; Tests nach 3.6 und T-LAST-8; Entscheidungsprotokoll, Gesamtarchitektur, AP3-Protokoll; `config/test/` | A1–A7; alle Suiten je zwei Läufe; erster AP7-Commit inkl. ETS-Testdatei und dieses Konzepts (F-E, nur nach Commit-Freigabe) |
| **7.2 Mapping-Engine** | `engine.py` ohne Ein-/Ausgabe, F3-Paare, alle sechs DPT, E16, Rückkopplungsschutz S3, Schnittstelle Funktionsbausteine (P4) mit leerem Verzeichnis | `src/bridge/engine.py`, `bausteine.py`, `tests/bridge/` | Stufe 1, 6; T-P1-1/2/3/5 |
| **7.3 Konfiguration** | `bridge.json`, aktive Mapping-Konfiguration (E15), Fehler- und Hinweislisten | `einstellungen.py`, `aktive_konfig.py` | Stufe 1, 5; A6 (Bridge-Teil) |
| **7.4 Kanäle, Sendewerk, Lebenszyklus** | KNX-Thread; Sendewerk mit Bereinigung, Abhängigkeitsregel, Zählern und Diagnose (7.3–7.5); MQTT (F-F, Last Will, S1/S2); Vermittler; Start/Ende | `knx_kanal.py`, `sendewerk.py`, `mqtt_kanal.py`, `__main__.py` | T-P2-1 bis 13, T-AB-1 bis 12, T-LAST-1 bis 7 und 9 bis 11, T-P1-4/6; Stufe 2, 3 |
| **7.5 Oberfläche (F5)** | Verbindungsstatus mit Zählern, Zuordnungsübersicht mit Laden, Fehler- und Hinweisliste, Telegrammmonitor | `gui/` | manuelle Abnahme |
| **7.6 Testprofil und Regression** | Original-Funktionen als Mapping-Datei (Ebene A), gekennzeichnet als Testmaterial (F-E, spätestens hier); Regression gegen das Original-Verhalten; Fahr-/STOP-Folge an KNX Virtual | `config/test/`, Tests | Stufe 3, 6; T-P1-7 |
| **7.7 Mehrere Teams und Abschluss** | zwei Bridges mit unterschiedlichen Dateien, Fehler/Wiederanlauf, Installations- und Bedienungshinweise (inkl. 7.5 und G-1/G-2), Protokoll | Tests, Doku | Stufe 4, 5; Abnahme AP7 |

**Aufwand (Schätzung):** etwa 5 Arbeitstage (7.1 etwa 0,75; 7.2 etwa 0,75; 7.3 0,5; 7.4 1,25–1,5; 7.5 0,5;
7.6 0,5; 7.7 0,5–0,75). Mehraufwand gegenüber der vorherigen Fassung durch Abhängigkeitsregel und Lasttests.

---

## 13. Umsetzungsbereitschaft

| Bereich | konzeptionell gelöst | erst durch Implementierung/Tests nachweisbar |
|---|---|---|
| F10, F3-Regeln, H1 (C1, C2) | ja | Rückwärtskompatibilität A1–A7 (Differenzialtest, Altbestand) |
| Client-ID (C3) | ja | Länge und Eindeutigkeit (Tests 3.6) |
| `bridge.json`-Erweiterung (C4) | ja, bis auf Freigabe der Feldnamen (V-2) | Rückwärtskompatibilität alter Dateien, Grenzwerte |
| Rückkopplungsschutz (P1) | ja | T-P1-1 bis 7, insbesondere am echten Broker und KNX Virtual |
| Sendewerk, Last, Zählerbilanz (P2) | ja; Bilanz vollständig (7.5.3); Modell des Sendewerks aus 7.3 rekonstruiert (7.5); Überlast-Schwelle aus der FIFO-Grundbeziehung hergeleitet, einschliesslich des Falls `q ≤ r · g`, und mit einem ereignisdiskreten Modell geprüft (7.5.2); Schwelle als Grenzwert ohne Zusicherung auf der Grenze definiert; Ablehnungen genau auf der Dauerschwelle (Annahme a) mit Mechanismus dokumentiert | T-P2, T-LAST; Modellannahmen a–c (Randvergleich, effektive Rate, Reihenfolge beim Stoss) erst durch die Implementierung festgelegt; Schwelle am echten System nur näherungsweise (Thread-Übergabe, `r_eff`, Zeitauflösung) |
| Abhängigkeit Fahr-/STOP-Befehle (P2) | **nur teilweise**: Im Fenster einer offenen Verwerfung wird kein STOP isoliert gesendet (feste Fehlerrichtung). Eine **zuverlässige** Zuordnung STOP ↔ Behang ist mit Format 1 **nicht** möglich (G-1a/G-1b) | T-AB-1 bis 12, insbesondere T-AB-11; Wirkung an KNX Virtual (7.6) |
| Funktionsbausteine (P4) | Schnittstelle ja | Aufrufpunkte mit Test-Baustein |
| Oberfläche (F5) | Umfang ja | manuelle Abnahme |
| Verhalten echter Jalousieaktoren bei isoliertem Schritt/Stopp | Annahme nach KNX-Üblichkeit | nur mit KNX Virtual bzw. Aktor prüfbar (7.6) |

---

## 14. Kontrolle dieses Arbeitsschritts

- Geändert bzw. neu: nur diese Datei (unversioniert).
- Keine Änderung an `original/`, `src/`, Tests, bestehenden Dokumenten oder an `config/test/KNX Virtual Schalter.knxproj`;
  `config/test/LIESMICH.md` nicht erstellt.
- Keine Pakete installiert, keine Git-Aktion.
- Fassung 6: nur Aussagen zum Überlastverhalten geändert (Kopf, 7.5, 7.5.1, 7.5.2, T-LAST-1/5/6/9/10/11, R11,
  R13, Kapitel 13, dieses Kapitel); V-1 und alle übrigen Entscheide unverändert. Die Simulation lief als
  temporäres Skript ausserhalb des Projekts.
- Fassung 7: nur 7.5.2 (Schritt 4, Dauerbetrieb, neuer Abschnitt «Bedeutung der Schwelle», Erläuterungen zur
  Simulation, Verhaltenstabelle, Protokollzeile), T-LAST-11, R13, Kapitel 13, Kopf und dieses Kapitel geändert;
  Grundformel, Startwarnbedingung `q > r · g`, V-1 bis V-3 und alle übrigen Entscheide unverändert.
- Fassung 8: nur 7.5.2 (Absätze «Bedeutung der Schwelle», Gültigkeitsbedingungen mit neuem Absatz «Phasenlage»,
  Beschreibung der Simulation, «Theorie und tatsächliches Verhalten»), Kopf und dieses Kapitel geändert; keine
  Formel, kein Zahlenwert und kein Entscheid geändert.

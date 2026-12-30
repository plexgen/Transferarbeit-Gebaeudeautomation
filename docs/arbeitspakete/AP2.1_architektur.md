# AP2.1 – Architekturentscheidungen dokumentieren

| | |
|---|---|
| **Datum** | 20.11.2026 |
| **Status** | ausgeführt und präzisiert; **separate Prüfung und Freigabe durch den Auftraggeber erteilt am 30.12.2026** (V-3, [Schlussabnahmeprotokoll](nachweise/Schlussabnahme_Transferarbeit.md) Abschnitt 2a): «Ich erteile die separate Freigabe für AP2.1.» Bemerkung des Auftraggebers: «Die Architekturentscheidungen sind nachvollziehbar dokumentiert. Der überholte Zeitplan und die dokumentierten technischen Einschränkungen bleiben ausdrücklich bestehen.» Historischer Stand vom 20.11.2026: Prüfung und Freigabe durch den Auftraggeber ausstehend. **Nachtrag 29.12.2026:** Der Auftraggeber hat die gemeinsame formelle Abnahme dieses Pakets mit AP1.1, AP2.1, AP3, AP4 und AP7.4 für die Schlussabnahme genehmigt (E-R-11; Auftrag «Etappe 5»); **vollzogen am 30.12.2026** mit der persönlichen Bestätigung des Auftraggebers für dieses Paket ([Schlussabnahmeprotokoll](nachweise/Schlussabnahme_Transferarbeit.md) Abschnitt 2). Die Gesamtschlussabnahme der Transferarbeit ist am 30.12.2026 erteilt (Schlussabnahmeprotokoll Abschnitt 8). Dokumentierte Einschränkungen und offene Nachweise bleiben bestehen; der Zeitplan (15 AT) bleibt als überholter, historischer Planungsstand erhalten (`CLAUDE.md` 7) |
| **Vorgänger** | AP2 – Architekturvorschlag (im Dialog erarbeitet, ohne Dateien) |
| **Nachfolger** | gemäss Freigabe (vorgesehen: AP1.4, danach AP3) – **nicht begonnen** |

## Auftrag

Verbindliche Architekturdokumentation für das Projekt «KI-gestützte Erweiterung der
Gebäudeautomation-Lernumgebung» auf Basis der vom Auftraggeber bestätigten Entscheidungen E1–E14
und der technischen Leitplanken 1–8 erstellen.

**Nachtrag (20.11.2026):** Der Auftraggeber hat zusätzlich verbindlich festgelegt:
1. Präzisierung von E7 (E7.1),
2. neustartfeste Mapping-Konfiguration (E15, klärt P5),
3. Erhöhung des Projektzeitbudgets von 10 auf 15 Arbeitstage (Anpassung E14).

## Vorgehen

1. `CLAUDE.md`, Projektstruktur, Protokolle AP0.1–AP1.3 und README gelesen.
2. `docs/analyse/`, `docs/anforderungen/` und `docs/architektur/` geprüft: bisher leer (nur `.gitkeep`).
3. Originaldateien ausschliesslich gelesen, insbesondere für Leitplanke 7 (Stoppmechanismus des
   Simulators) und die Client-ID der Bridge.
4. Entscheidungen E1–E14 wörtlich übernommen, Begründung und Auswirkungen ergänzt.
5. Gesamtarchitektur auf Basis der Entscheidungen und Leitplanken beschrieben.
6. Offene technische Prüfungen einheitlich nummeriert und in beiden Dokumenten referenziert.
7. README um einen Verweis auf die Architekturdokumentation ergänzt.
8. Abschlusskontrolle.
9. **Nachtrag:** E7.1 und E15 in Entscheidungsprotokoll und Gesamtarchitektur aufgenommen,
   E14 angepasst (mit Änderungsverlauf), Zeitplan auf 15 Arbeitstage überarbeitet, CLAUDE.md und
   README nachgeführt, projektweite Suche nach alten Zeitangaben, erneute Abschlusskontrolle.

## Erstellte bzw. geänderte Dokumente

| Datei | Art | Inhalt |
|---|---|---|
| `docs/architektur/gesamtarchitektur.md` | neu | Komponenten, Kommunikation, MQTT-Topic-Struktur (inkl. E7.1), Prozess- und Thread-Modell, Datenhaltung, Mapping-Verwaltung (inkl. E15), Fehlerbehandlung und Sicherheitsgrenzen, Bereitstellung |
| `docs/architektur/entscheidungsprotokoll.md` | neu | E1–E15 mit Begründung und Auswirkungen, Änderungsverlauf, Rahmenbedingungen, offene technische Prüfungen |
| `docs/arbeitspakete/AP2.1_architektur.md` | neu | dieses Protokoll inkl. aktualisiertem Projektzeitplan |
| `README.md` | geändert | Abschnitt «Architektur», Projektstand (AP2, AP2.1), Projektzeitbudget |
| `CLAUDE.md` | geändert | neuer Abschnitt «Zeitbudget» (15 Arbeitstage, 0,25 verbraucht, Reserve für Qualitätssicherung); bestehende Regeln unverändert |

## Präzisierte bzw. neue Architekturentscheidungen

### E7.1 – Präzisierung von E7

- Die bestehenden Simulator-Topics bleiben unverändert: Befehle unter `…/steuerung/…`, Zustände
  unter `…/status/…`, Messwert-Topics wie bisher.
- `set`/`status` gilt für die KNX-MQTT-Bridge und neu eingeführte Topics.
- Keine Umbenennung bestehender Simulator-Topics zur Vereinheitlichung.
- Die Dozenten-GUI überwacht und stellt beide Topic-Strukturen dar.
- Folge in der Gesamtarchitektur: Die neuen Online-Status-Topics (Umsetzungsentwurf) liegen als
  `…/team<n>/simulator/status` und `…/team<n>/bridge/status` ausserhalb von `…/hallenbad/…`.

### E15 – Neustartfeste Mapping-Konfiguration (klärt P5)

Vollständige Validierung vor der Übernahme; bei Fehlern bleibt die bisherige aktive Konfiguration
unverändert; gültige Konfigurationen werden atomar dauerhaft gespeichert und erst danach aktiv;
beim Neustart wird die zuletzt gespeicherte gültige Konfiguration geladen. Keine zusätzliche
Versions- oder Backup-Verwaltung. Nachweis des atomaren Speicherns unter Windows: P9.

### E14 – Zeitbudget angepasst

15 Arbeitstage gesamt, 0,25 verbraucht, 14,75 verfügbar (vorher 10 / 0,25 / 9,75).

## Aktualisierter Projektzeitplan (15 Arbeitstage)

> **Historischer Planungsstand vom 20.11.2026, überholt** (Budgetbasis heute: `CLAUDE.md` Abschnitt 7). Dieser
> Zeitplan bleibt bei der separaten Freigabe vom 30.12.2026 ausdrücklich als historischer Stand erhalten.

### Grundlage

| | Arbeitstage |
|---|---|
| Gesamtbudget (E14) | **15,00** |
| bereits verbraucht (AP0–AP1.3) | **0,25** |
| verfügbar | **14,75** |
| bisherige Schätzung der Muss-Pakete inkl. AP2.1 (Vorschlag AP2) | 10,00 |
| davon über dem alten Restbudget von 9,75 | 0,25 |
| Zusatzbudget | 5,00 |
| → Ausgleich der bisherigen Überschreitung | 0,25 |
| → **Reserve für Qualitätssicherung und Stabilisierung** | **4,75** |

Die bisherigen Schätzungen stammen aus dem Architekturvorschlag AP2. Es werden keine Arbeiten als
erledigt geführt, die nicht erledigt sind; erledigt sind ausschliesslich AP0–AP1.3.

### Zeitplan

Die bisherige Reihenfolge der Arbeitspakete bleibt erhalten. AP1.4 bleibt vor der Implementierung.

| Reihenfolge | AP | Inhalt | Priorität | bisher | neu | davon Zusatz für |
|---|---|---|---|---|---|---|
| 1 | AP2 / AP2.1 | Architektur und Entscheidungen dokumentieren (laufend) | Muss | 0,50 | 0,50 | – |
| 2 | AP1.4 | Machbarkeit: `paho-mqtt` und `xknx==3.20.0` unter Python 3.14.4 inkl. Verbindung zu KNX Virtual; EXE-Paketierung onedir; Simulator-Start aus der EXE (P1–P3) | Muss | 0,50 | 1,00 | +0,50 gründlichere Machbarkeitstests |
| 3 | AP3 | Gemeinsame Module: Topics, MQTT-Hilfe, Mapping-Modell und -Validierung, DPT und Übersetzung, JSON-Import/-Export, atomares Speichern, Datenbank; Tests | Muss | 1,50 | 2,00 | +0,50 Mapping-Validierung, DPT-Umwandlung, atomares Speichern (P6, P9) |
| 4 | AP4 | Simulator: Kopie + Parameter, Zufallsstartwert, Last Will, kontrollierter Stopp über stdin, Rückfall erzwungenes Beenden; Test mit mehreren Instanzen | Muss | 1,00 | 1,50 | +0,50 Stabilisierung Prozesssteuerung (P4, P8) |
| 5 | AP5 | Dozenten-GUI Grundgerüst: Teams (≤ 10), Broker, Simulatoren starten/stoppen, Überwachung beider Topic-Strukturen | Muss | 1,50 | 2,00 | +0,50 Fehlerbehandlung, Wiederanlauf, Tests mit mehreren Teams |
| 6 | AP6 | Mapping-Verwaltung: Vorlagen, Teamkopien (E8), Versionsprüfung, JSON-Import/-Export | Muss | 1,50 | 1,75 | +0,25 Validierung beim Import |
| 7 | AP7 | Bridge: Konfiguration, Mapping-Engine (MQTT→KNX, KNX→MQTT, bidirektional), DPT, neustartfeste Konfiguration (E15), Tab «Zuordnungen», Regressionstest der bestehenden Funktionen | Muss | 2,00 | 2,50 | +0,50 DPT-Umwandlung, E15, Regressionstests (P6, P7, P9) |
| 8 | AP8 | KNX-Aktorzustände je Team in der Dozenten-GUI | Muss | 0,50 | 0,50 | – |
| 9 | AP9 | Integrationstests Simulator ↔ MQTT ↔ Bridge ↔ KNX, Gesamttest mit mehreren Teams | Muss | 1,00 | 1,50 | +0,50 Integrationstests |
| 10 | AP11 | Qualitätssicherung und Fehlerbehebung (reservierter Block) | Muss | – | 1,00 | +1,00 Qualitätssicherung und Fehlerbehebung |
| 11 | AP12 | Installations- und Bedienungsdokumentation | Muss | – | 0,50 | +0,50 Dokumentation |
| | | **Summe** | | **10,00** | **14,75** | **+4,75** |
| – | AP10 | EXE-Builds der beiden Anwendungen und Verteilung (E10) | Kann | 0,5–1 | nicht eingeplant | nur wenn die Muss-Ziele zuverlässig erfüllt sind |

**Kontrolle:** 0,25 (verbraucht) + 14,75 (geplant) = **15,00 Arbeitstage**.
Zusatzbudget 5,00 = 0,25 (Ausgleich) + 4,75 (Qualitätssicherung und Stabilisierung).

### Ausgewiesene Zeit für Integration, Tests und Fehlerbehebung

| Bereich | Arbeitstage |
|---|---|
| Tests innerhalb der Pakete (Zusatz AP1.4, AP3, AP4, AP5, AP6, AP7) | 2,75 |
| Integrationstests (AP9 gesamt) | 1,50 |
| Qualitätssicherung und Fehlerbehebung (AP11) | 1,00 |
| Installations- und Bedienungsdokumentation (AP12) | 0,50 |

### Regeln für die Reserve

- Die Zusatzzeit wird nicht für neue Funktionen verwendet.
- Optionale Funktionen und Kann-Ziele (z. B. AP10) werden erst aufgenommen, wenn die Muss-Ziele
  zuverlässig erfüllt sind, und nur nach Freigabe.
- Jedes Arbeitspaket wird weiterhin einzeln vorgeschlagen und freigegeben.

### Hinweis zur Nummerierung

AP10 (EXE-Builds) wurde im AP2-Vorschlag bereits als Kann-Ziel geführt und behält seine Nummer.
Die neu ausgewiesenen Muss-Blöcke erhalten deshalb AP11 und AP12, werden aber vor AP10 ausgeführt.

## Geprüfte Punkte

### Leitplanke 7 – Stoppmechanismus im Original-Simulator

Ergebnis der Prüfung von `original/hallenbad_mit_filterfehler_Teams.py` (nur gelesen):

| Prüfpunkt | Befund |
|---|---|
| Stoppsignal über stdin | nicht vorhanden |
| Signal- bzw. `KeyboardInterrupt`-Behandlung | nicht vorhanden |
| `client.disconnect()` / `client.loop_stop()` | nicht vorhanden |
| Last Will | nicht vorhanden |
| Hauptschleife | `while True: time.sleep(1)`; Simulations-Thread mit `daemon=True` |

Die notwendige kleine additive Erweiterung (stdin-Befehl `stop`, sauberes Trennen, Rückfall
erzwungenes Beenden) ist in `gesamtarchitektur.md`, Kapitel 5.3, beschrieben und wird in AP4
umgesetzt. **Nicht implementiert.**

### Weitere Befunde aus den Originalen

- Die Original-Bridge verwendet die feste Client-ID `B-TGA-23-T-a-KNX-Bridge` (Zeile 1421).
  Bei mehreren Bridges am selben Broker würden sich diese gegenseitig trennen; in der Architektur
  sind eindeutige Client-IDs pro Team vorgesehen.
- Die Original-Bridge trennt die MQTT-Verbindung beim Schliessen ebenfalls nicht ausdrücklich
  (kein `disconnect()` gefunden). Für AP7 als Hinweis vermerkt.
- Die Topics der Original-Bridge enthalten kein Teamsegment; durch E2 ändern sich diese Topics.
- Die Topics des Original-Simulators enthalten bereits das Teamsegment und bleiben gemäss E7.1 unverändert.

### Suche nach alten Zeitangaben

Projektweite Suche nach «Arbeitstag», «Tage», «9,75», «9,5», «0,25», «Zeitbudget», «Zeitrahmen»
in allen Markdown-Dateien:

- Fundstellen ausschliesslich in den noch nicht freigegebenen AP2.1-Dokumenten
  (`entscheidungsprotokoll.md`, `AP2.1_architektur.md`). Diese wurden nachgeführt; die
  ursprüngliche Angabe ist im Änderungsverlauf des Entscheidungsprotokolls erhalten.
- README, CLAUDE.md und die historischen Protokolle AP0.1–AP1.3 enthielten keine Zeitangaben;
  die historischen Protokolle wurden nicht verändert.

## Abschlusskontrolle

| Kontrolle | Ergebnis |
|---|---|
| Sind alle E1–E15 korrekt dokumentiert? | Ja. E1–E13 im Wortlaut der Vorgabe; E14 angepasst mit Änderungsverlauf und ursprünglichem Wortlaut; E7.1 und E15 als neue Festlegungen gekennzeichnet |
| Sind E7 und P5 überall konsistent dokumentiert? | Ja. E7.1 in Entscheidungsprotokoll (Übersicht, Detail, Verlauf), Gesamtarchitektur (3.1, 3.2, 3.4) und diesem Protokoll; P5 als «entschieden durch E15» gekennzeichnet |
| Ist die letzte gültige Mapping-Konfiguration ausdrücklich neustartfest? | Ja. E15 und Gesamtarchitektur 6.6 |
| Sind alle relevanten Zeitangaben auf 15 Arbeitstage angepasst? | Ja |
| Sind 0,25 Tage Verbrauch und 14,75 Tage Restzeit korrekt? | Ja. 0,25 + 14,75 = 15,00 |
| Sind die zusätzlichen fünf Tage für Qualitätssicherung und Stabilisierung eingeplant? | Ja. 4,75 Tage Reserve für Qualitätssicherung und Stabilisierung, 0,25 Tage Ausgleich der bisherigen Überschreitung |
| Stimmen CLAUDE.md, README und Planungsdokumente überein? | Ja. Gleiche Werte 15 / 0,25 / 14,75 / 5 |
| Stimmen die Dokumente untereinander überein? | Ja. Offene Prüfungen nur im Entscheidungsprotokoll definiert |
| Sind die Originaldateien unverändert? | Ja. SHA-256 aller vier Dateien identisch mit den Referenzwerten |
| Wurden ausschliesslich erlaubte Dokumentations- und Planungsdateien geändert? | Ja. Drei neue Dateien unter `docs/`, Änderungen an `README.md` und `CLAUDE.md`; kein Programmcode, keine Pakete, keine venv-Änderung |

## Offene Risiken

| Risiko | Bezug |
|---|---|
| `paho-mqtt` und `xknx==3.20.0` sind unter Python 3.14.4 noch nicht installiert und nicht getestet | P1 |
| EXE-Paketierung und Simulator-Start aus der EXE nicht geprüft | P2, P3 |
| Kontrolliertes Beenden des Simulators unter Windows noch nicht nachgewiesen | P4 |
| Umwandlung der sechs DPT bei allgemeinen Zuordnungen | P6 |
| Überschneidungen mit eingebauten Bridge-Funktionen | P7 |
| Ressourcenbedarf von 10 Simulator-Prozessen | P8 |
| Atomares Speichern der aktiven Konfiguration unter Windows | P9 |
| Öffentlicher Broker ohne Zugriffstrennung | E12 |
| Übungen mit den Original-Topics der Bridge (ohne Teamsegment) müssen angepasst werden | E2 |

## Ergebnis

Architekturdokumentation erstellt, präzisiert und kontrolliert; Zeitplan auf 15 Arbeitstage angepasst.
AP2.1 gilt erst nach Prüfung und ausdrücklicher Freigabe durch den Auftraggeber als abgeschlossen.
AP1.4 und AP3 wurden nicht begonnen.

**Nachtrag 30.12.2026:** Die oben verlangte Prüfung und ausdrückliche Freigabe ist erteilt (V-3,
[Schlussabnahmeprotokoll](nachweise/Schlussabnahme_Transferarbeit.md) Abschnitt 2a): «Ich erteile die separate
Freigabe für AP2.1.» Der überholte Zeitplan und die dokumentierten technischen Einschränkungen bleiben ausdrücklich
bestehen. Die beiden Sätze oben sind der historische Stand vom 20.11.2026.

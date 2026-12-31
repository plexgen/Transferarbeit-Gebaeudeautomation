# Transferarbeit Gebäudeautomation

Transferarbeit im Rahmen des TEKO-Seminars «KI-Tools im Alltag».
Ausgangsbasis sind bestehende Python-Programme aus dem Unterricht
(MQTT, KNX, Simulation einer Gebäudeanlage). Sie werden schrittweise
in eine strukturierte, dokumentierte Lösung überführt.

Die Arbeit wird in Arbeitspaketen (AP) umgesetzt. Jedes Arbeitspaket
wird vor der Umsetzung vorgeschlagen und erst nach Freigabe ausgeführt.

## Projektstand

Nachtrag 31.12.2026 (AP14): Die Statusanzeige der Dozenten-Anwendung (AP14, zusätzliches Kann-Ziel nach v1.0.0) ist
umgesetzt, geprüft und am 31.12.2026 vom Auftraggeber **mit Einschränkungen abgenommen**; veröffentlicht als
**v1.1.0**. Geändert sind nur die Dozenten-Anwendung (`src/dozent/`, `src/web/`) und ihre Tests; Simulator, Bridge,
Mapping-Editor und `src/common/` sind unverändert. Die Gesamtschlussabnahme und v1.0.0 bleiben unverändert. Einzelheiten
in der Zeile AP14 unten.

Stand: 30.12.2026 (Etappe 5, AP10 und AP13; Zweitrechner-Test Szenario L am 30.12.2026 durchgeführt, Hilfsskript
`scripts/zr_rechner2.ps1` danach korrigiert); AP10 und AP13 sind mit dem gemeinsamen Release-Commit `c73d363` als
**v1.0.0** veröffentlicht (30.12.2026); der Programmcode ist seit dem
AP9-Abschlusscommit `051a377` bis auf die AP10-Änderung in `src/dozent/prozesse.py` und den neuen Mapping-Editor
`src/editor/` (AP13, mit `scripts/exe_editor.py` und einem dritten Programm in `scripts/exe_bauen.py`) unverändert.
Die massgebliche Restarbeits-
und Abschlussplanung steht in [docs/planung/Restarbeitsplanung_Abschluss_Transferarbeit.md](docs/planung/Restarbeitsplanung_Abschluss_Transferarbeit.md). Status gemäss den Protokollen in
`docs/arbeitspakete/`; «versioniert» und «gepusht» sind durch die Git-Historie belegt. Bis 30.11.2026 (AP7.5f5)
war diese Übersicht nicht nachgeführt.

| AP  | Inhalt                                             | Status        |
|-----|----------------------------------------------------|---------------|
| AP0 | Analyse der Originaldateien, Projektstruktur, Regeln | abgeschlossen |
| AP0.1 | Git, virtuelle Umgebung, Entwurf Abhängigkeiten | abgeschlossen |
| AP1 | Machbarkeitstest pywebview, JS-Python, SQLite, EXE | AP1.1–AP1.4 durchgeführt |
| AP1.1 | Machbarkeitstest pywebview (HTML/JS ↔ Python) | technisch erfolgreich. Gemeinsame formelle Abnahme genehmigt am 29.12.2026 und **vollzogen am 30.12.2026** (E-R-11, persönliche Bestätigung des Auftraggebers je Paket) |
| AP1.2 | Machbarkeitstest SQLite | abgeschlossen |
| AP1.3 | Machbarkeitstest JavaScript → Python → SQLite über pywebview | abgeschlossen |
| AP1.4 | Technische Machbarkeitstests (paho-mqtt, xknx, EXE) | abgeschlossen; K4 (KNX Virtual) damals offen, in AP7.5e5 teilweise nachgewiesen |
| AP2 | Architekturvorschlag | geprüft, Entscheidungen E1–E19 getroffen (später ergänzt bis E37) |
| AP2.1 | Architekturentscheidungen dokumentieren, Zeitplan | ausgeführt; **separate Freigabe am 30.12.2026 erteilt** (V-3, [Schlussabnahmeprotokoll](docs/arbeitspakete/nachweise/Schlussabnahme_Transferarbeit.md) Abschnitt 2a); Zeitplan überholt (historischer Planungsstand); dokumentierte technische Einschränkungen bleiben bestehen. Gemeinsame formelle Abnahme genehmigt am 29.12.2026 und **vollzogen am 30.12.2026** (E-R-11, persönliche Bestätigung des Auftraggebers je Paket) |
| AP3 | Gemeinsame Grundlagenmodule | ausgeführt, versioniert; **separate Freigabe am 30.12.2026 erteilt** (V-3, [Schlussabnahmeprotokoll](docs/arbeitspakete/nachweise/Schlussabnahme_Transferarbeit.md) Abschnitt 2a); dokumentierte technische Einschränkungen und Grenzen der realen KNX-/MQTT-Nachweise bleiben bestehen. Gemeinsame formelle Abnahme genehmigt am 29.12.2026 und **vollzogen am 30.12.2026** (E-R-11, persönliche Bestätigung des Auftraggebers je Paket) |
| AP4 | Hallenbad-Simulator für bis zu zehn Teams erweitern | umgesetzt und versioniert; formale Freigabe über E-R-11. Gemeinsame formelle Abnahme genehmigt am 29.12.2026 und **vollzogen am 30.12.2026** (E-R-11, persönliche Bestätigung des Auftraggebers je Paket) |
| AP5 | Prozessverwaltung der Simulatoren | **abgeschlossen** (Abschlussfreigabe 07.12.2026), versioniert; M5 in AP5.2 (G14) bestanden (Nachtrag im Protokoll) |
| AP5.2 | Dozenten-Anwendung: gemeinsamer Broker, Teams, Simulatorsteuerung (Soll-Ziele S3, S6) | **abgeschlossen**, versioniert und gepusht (`b9cbce4`); OA-4 erledigt (Prüftermin 28.12.2026); OA-3 bekanntes Verhalten (Entscheid 09.12.2026); OA-1 durch AP7.7 erledigt |
| AP5.3 | Dozenten-Anwendung: MQTT-Monitor, Client-ID-Regel (Soll-Ziel S5) | **abgeschlossen**, versioniert und gepusht (`47ec7d3`; Protokollkorrektur `918d3c6`); OP-1 erledigt (S4 am 28.12.2026); OA-3 bekanntes Verhalten (Entscheid 09.12.2026) |
| OP-2 (AP5.3) | Bedienungsanleitung der Dozenten-Anwendung (Dokumentationspunkt aus AP5.3) | **abgeschlossen**, versioniert und gepusht (`b43f8f9`) |
| AP6 | Mapping-Verwaltung der Dozenten-Anwendung | abgeschlossen: Mapping-Verwaltung; 5c-4 entfällt (E-1); A6 behoben, A7 akzeptiert; manuelle Abnahme bestätigt |
| AP7.0c | Detailkonzept KNX-MQTT-Bridge | Fassung 8 fachlich freigegeben (Entscheide E20–E34) |
| AP7.1–AP7.3 | Bridge: Grundlagen, Mapping-Engine, persistente Konfiguration | abgenommen, versioniert |
| AP7.4 | Bridge: Kanäle, Sendewerk, Vermittler, Lebenszyklus, reale MQTT-Integration | umgesetzt und versioniert bis AP7.4f-5; Abnahmestand je Etappe im Protokoll. Gemeinsame formelle Abnahme genehmigt am 29.12.2026 und **vollzogen am 30.12.2026** (E-R-11, persönliche Bestätigung des Auftraggebers je Paket) |
| AP7.5 | Tkinter-Oberfläche der Bridge | **abgeschlossen**, versioniert (Abschluss `8ce8ef8`) |
| AP7.6 | Reale KNX-Integration der Bridge mit Testprofil | **fachlich abgeschlossen mit dokumentierter Regressionseinschränkung**, versioniert |
| AP7.7 | Mehrteambetrieb und reale Tests (Soll-Ziele S1, S2) | **abgeschlossen mit dokumentierter Einschränkung** (G1: kein gleichzeitiger Mehrtunnelbetrieb auf einem KNX Virtual), versioniert und gepusht (`e8f95fe`) |
| AP8 | KNX-Aktorzustände in der Dozenten-Anwendung (Reiter «Zustände») | **abgeschlossen**: elf Abnahmekriterien erfüllt, Realtest R1–R11 mit KNX Virtual bestanden; versioniert und gepusht (`e2de537`) |
| AP9 | Integrationstests, Gesamttest mit mehreren Teams (Plan AP2.1) | **abgeschlossen** (Freigabe 08.12.2026), versioniert und gepusht (`051a377`): 3 getrennte Bridge-Prozesse, 10 Simulatoren und Dozenten-Anwendung am echten Broker; Isolation, Broker-Neustart, P8-Messung; KNX nur **sequenziell** mit je einem Tunnel (G1). V-AP9-1 bis -7 und -9 bis -12 erfüllt; V-AP9-8 erfüllt mit Einschränkung («genau ein Telegramm je Befehl» nur indirekt nachgewiesen, kein Busmonitor) |
| AP11, AP12 | Qualitätssicherung und Fehlerbehebung; Installations- und Bedienungsdokumentation (Plan AP2.1) | **formell abgenommen am 29.12.2026: AP11 mit Einschränkung, AP12 ohne.** AP11: dreimal 1335 Tests und GUI-Selbsttest 103/103 bestanden (11.12.2026), keine Codeänderung; Prüftermin S4/OA-4 am 28.12.2026 (S4 bestanden mit Befund, OA-4 B1 erledigt, G8 bestanden, E-R-12 angenommen); Einschränkung: V-AP11-2 **teilweise**, die S4-Befunde 2, 3 und 5 bleiben «nicht beurteilt» und nicht klassifiziert. AP12: V-AP12-1 bis -7 erfüllt; BA-1 bis BA-12 eingebunden (`2874c7b`), S4-Befunde in der Einschränkungsliste; IV-9 erledigt, IV-6 teilweise (Version), IV-2 teilweise (Klon von GitHub auf diesem PC); IV-1, IV-5, IV-7, IV-8 und IV-10 ungeprüft. Vorbereitung und Durchführung seit 09.12.2026: Protokolle AP11 und AP12 |
| AP10 | EXE-Builds (Kann-Ziel) | **umgesetzt und geprüft am 29.12.2026; fachlich und formell abgenommen am 29.12.2026 (Entscheid des Auftraggebers, bestätigt am 30.12.2026); committet mit `c73d363` (Release v1.0.0)**; `.gitattributes`-Regel `docs/arbeitspakete/nachweise/AP10/** -text` ergänzt (freigegeben) ([Protokoll](docs/arbeitspakete/AP10_exe.md), [Konzept](docs/arbeitspakete/AP10_konzept_exe.md)): beide EXE gebaut; Dozenten-EXE startet und stoppt Simulatoren aus der EXE; Bridge-EXE mit `--team 1` am lokalen Broker geprüft; V-AP10-1 bis -6 erfolgreich (V-AP10-2 für den geprüften Ablauf). Nur auf diesem PC, ohne Code-Signatur, KNX aus der EXE ungeprüft. SA-3 danach: zweimal 1348 Tests OK, GUI-Selbsttest 103/103 |
| AP14 | Statusanzeige der Dozenten-Anwendung (Kann-Ziel nach v1.0.0, E38) | **umgesetzt und geprüft am 31.12.2026; mit Einschränkungen abgenommen am 31.12.2026 (Entscheid des Auftraggebers, Protokoll Kapitel 11); veröffentlicht als v1.1.0**; `.gitattributes`-Regel `docs/arbeitspakete/nachweise/AP14/** -text` ergänzt (freigegeben) ([Protokoll](docs/arbeitspakete/AP14_statusanzeige.md), [Konzept](docs/arbeitspakete/AP14_konzept_statusanzeige.md), [Anleitung](docs/bedienung/dozent.md) Kapitel 7a): zweites, rein lesendes Fenster mit Kacheln je Team über die bestehende MQTT-Verbindung des Monitors. SA-3 zweimal 1533 Tests OK, GUI-Selbsttest 103/103, Selbsttest Statusfenster 35/35, Realtests 14/14 und 7/7 (KNX Virtual, Python-Bridge), EXE-Prüfung 15/15. Einschränkungen ([einschraenkungen.md](docs/bedienung/einschraenkungen.md) Kapitel 9): keine Bildschirmleser-Unterstützung (B-4, akzeptiert); Bridge-Neustart bei R-2, Graustufen- und Beamer-Prüfung nicht durchgeführt; K-15 mit Einschränkung, K-16 teilweise; nur auf diesem PC, KNX aus der EXE ungeprüft |
| AP13 | Mapping-Editor der Teams: eigenständige Team-Mapping-Konfiguration (E37) | **umgesetzt und geprüft am 29.12.2026; formell abgenommen mit dokumentierten Restpunkten und Einschränkungen am 30.12.2026 (Entscheid des Auftraggebers, Protokoll Kapitel 12); committet mit `c73d363` (Release v1.0.0)** ([Protokoll](docs/arbeitspakete/AP13_team_mapping_editor.md), [Konzept](docs/arbeitspakete/AP13_konzept_team_editor.md), [Anleitung](docs/bedienung/team_editor.md)): Teams bearbeiten, prüfen und speichern ihre Mapping-Datei selbst; die Bridge übernimmt sie unverändert. Neu `src/editor/`, `tests/editor/` (115 Tests), `editor.exe`. Bis 29.12.2026 nur auf diesem PC geprüft; Nachprüfung 29.12.2026: Übernahme mit `bridge.exe` (ohne KNX), praktische Bedienung der EXE, Strg+S mit einem Tastendruck; `.gitattributes`-Regel für die AP13-Nachweise ergänzt; Zweitrechner-Test Szenario L am 30.12.2026 durchgeführt (Rechner 2 als VM auf einem separaten Notebook, KNX Virtual; Protokoll Kapitel 6e, [Nachweise](docs/arbeitspakete/nachweise/AP13/zweitrechner/LIESMICH.md)); Bildschirmaufnahmen BA-13 bis BA-15 offen |

Offene Punkte (Stand 30.12.2026, nach AP13, SA-3, Nachprüfung und Zweitrechner-Test): Restpunkte von AP13 (formell abgenommen am 30.12.2026 mit dokumentierten Restpunkten und Einschränkungen; P-1 und P-3
behoben, `editor.exe` neu gebaut und geprüft); Test mit zweitem Rechner: Szenario L durchgeführt ([Nachweise](docs/arbeitspakete/nachweise/AP13/zweitrechner/LIESMICH.md)), offen sind ZR-13 und Szenario I; ZR-2 bleibt nicht nachgewiesen (kein Testnachweis, kein Ersatztest; Entscheid des Auftraggebers vom 30.12.2026); für ZR-16 fehlt eine Nachweisdatei zu Dienst und Netzwerkprofil, als Einschränkung akzeptiert (Entscheid des Auftraggebers vom 30.12.2026) ([Testplan](docs/planung/Testplan_Zwei_Rechner.md) und [Startanleitung](docs/planung/Zweitrechner_Startanleitung.md) nicht nachgeführt); lokale Reste des Tests auf Rechner 1 (F-9e, nicht freigegeben); Bildschirmaufnahmen BA-13 bis BA-15. **Erledigt:** Release **v1.0.0** am 30.12.2026 veröffentlicht: gemeinsamer Commit `c73d363`, Push von `main`, annotierter Tag `v1.0.0` auf `c73d363`, Push des Tags (Reihenfolge gemäss [Schlussabnahmeprotokoll](docs/arbeitspakete/nachweise/Schlussabnahme_Transferarbeit.md) Abschnitt 7). Die Dokumentation in `v1.0.0` gibt den Stand vor der Veröffentlichung wieder; sie ist im Folge-Commit auf `main` nachgeführt. Die Gesamtschlussabnahme ist am 30.12.2026 erteilt ([Schlussabnahmeprotokoll](docs/arbeitspakete/nachweise/Schlussabnahme_Transferarbeit.md) Abschnitt 8; [Vorlage](docs/planung/Schlussabnahme_Vorlage.md) vom Auftraggeber ausgefüllt). Die S4-Befunde 2, 3 und 5 bleiben «nicht beurteilt»
(Einschränkung der AP11-Abnahme). Erledigt am 28.12.2026: Soll-Ziel S4 (bestanden mit Befund, Befunde in
[einschraenkungen.md](docs/bedienung/einschraenkungen.md)), OA-4 (B1 erledigt, G8 bestanden) und die
Bildschirmaufnahmen BA-1 bis BA-12. OA-3 bleibt bekanntes Verhalten (Entscheid 09.12.2026); OA-1 ist durch AP7.7
erledigt.

Nach AP9 weiterhin offen bzw. nicht nachweisbar (Nummern OP-n aus dem AP7.7-Protokoll; Einzelheiten im
[AP9-Protokoll](docs/arbeitspakete/AP9_gesamttest.md), Kapitel 9 und 10):

- **Wegen G1 nicht nachweisbar:**
  - zwei gleichzeitige KNX-Tunnel auf einem KNX Virtual (OP-2, OP-9a);
  - dieselbe KNX-Rückmeldung gleichzeitig bei zwei Teams (F1, OP-9b; nur offline nachgewiesen).
- **Mit der vorhandenen Umgebung nicht nachweisbar:** Mehr-PC-Betrieb mit je eigenem KNX Virtual (E1, OP-9c). Er
  bleibt eine Annahme; AP9 belegt nur den MQTT-Teil getrennter Bridge-Prozesse an einem Broker.
- **Offen (E-AP9-7, Entscheid des Auftraggebers):** OP-3, OP-4, OP-5 (F2, F3, D5), OP-9d (reiner Netzunterbruch),
  AP7.7 Kapitel 10.5.
- **Übergeben:** OP-6 und OP-7 an AP11; AP7.7 Kapitel 10.6 an AP12.
- **Befund P8 an den Auftraggeber:** CPU-Zeit der Simulatoren deutlich unter der AP4-Baseline; Ursache nicht
  untersucht.
- **Gesamtschlussabnahme erteilt am 30.12.2026** durch den Auftraggeber; die dokumentierten Einschränkungen und offenen
  Nachweise wurden akzeptiert
  ([Schlussabnahme_Transferarbeit.md](docs/arbeitspakete/nachweise/Schlussabnahme_Transferarbeit.md) Abschnitt 8). Die gemeinsame
  Abnahme von AP1.1, AP2.1, AP3, AP4 und AP7.4 (E-R-11) ist am 30.12.2026 vollzogen; AP11 und AP12 sind seit dem
  29.12.2026 abgenommen;
  Budget: Abgrenzungen entschieden (F-13, 30.12.2026), Einhaltung der Obergrenze weder belegt noch widerlegt (unten).

Eine mögliche spätere Erweiterung um weitere Bussysteme (BACnet, Modbus u. a.) ist **nicht** Teil der
Transferarbeit; die unverbindliche Perspektive steht in
[docs/planung/Bestandsaufnahme_nach_AP9_und_MultiProtokoll_Perspektive.md](docs/planung/Bestandsaufnahme_nach_AP9_und_MultiProtokoll_Perspektive.md).

Die Projektanforderungen folgen schrittweise.

### Projektzeitbudget

Stand 06.12.2026, Vorgaben des Auftraggebers vom 05.12.2026, ergänzt um den Aufwand vom 06.12.2026.

| Grösse | Arbeitstage (AT) | Bemerkung |
|---|---:|---|
| Geleisteter Aufwand bis 05.12.2026 | 5,25 | ohne AP5.3 und OP-2 |
| AP5.3 (06.12.2026) | 1,00 | technische Arbeit (Umsetzung, Tests, Dokumentation) |
| OP-2 (06.12.2026) | 0,50 | Dokumentation: Bedienungsanleitung der Dozenten-Anwendung |
| **Geleistet kumuliert bis 06.12.2026** | **6,75** | 5,25 + 1,00 + 0,50 |
| **Verfügbare Arbeitstage ab 07.12.2026** | **28** | eigener Planungsspielraum; wird **nicht** um die geleisteten 6,75 AT gekürzt |
| **Obergrenze technischer Projektaufwand** | **höchstens 30** | Obergrenze, kein Sollverbrauch; früherer Abschluss erwünscht |

**Entscheide des Auftraggebers vom 09.12.2026:**
- Die Budgetbasis oben gilt: 28 AT ab 07.12.2026, höchstens 30 AT technisch. Die 15 AT aus E14 sind überholt.
- **1 AT = 8,0 Stunden.**
- Der Transferbericht zählt zu den 28 AT und wird separat ausgewiesen.
- Ist-Aufwand nur aus belastbaren Zeitaufzeichnungen, sonst «noch nicht erfasst».

AP8 (07.12.2026): **Ist-Aufwand 3,25 Stunden = 0,41 AT** (Angabe des Auftraggebers; Umrechnung 8,0 h/AT); Planwert
laut Konzept 2,05 AT (davon Konzept 0,35 AT).

AP9 (08.12.2026): Ist-Aufwand **noch nicht erfasst**. Planungsbasis laut Konzept 2,15 AT (Plan AP2.1: 1,50 AT).

Ab 08.12.2026: Ist-Aufwand **nicht erfasst** (Entscheid 29.12.2026, E-R-3); es werden keine Stunden geschätzt oder
nachträglich rekonstruiert.

Abgrenzungen (Entscheid des Auftraggebers vom 30.12.2026, F-13):

- Die 30-AT-Obergrenze schliesst die bis 06.12.2026 kumuliert geführten 6,75 AT ein.
- Dokumentationsaufwand wie OP-2 zählt nicht zur 30-AT-Obergrenze. (Im Zeitplan AP2.1 gehört die Installations- und
  Bedienungsdokumentation (AP12) zum technischen Plan.)
- AP5.3 wird mit 1,00 AT als Schätzung geführt, nicht als belegter Ist-Aufwand.
- Die Verteilung der 28 AT auf Arbeitspakete entfällt; ohne erfassten Ist-Aufwand wäre sie nicht aussagekräftig.

Weiterhin gilt E-R-3. Es gibt keinen belegten Gesamtverbrauch seit dem 07.12.2026; die Einhaltung der
30-AT-Obergrenze ist **weder belegt noch widerlegt**. Offen bleibt die Unstimmigkeit, dass die 6,75 AT OP-2 (0,50 AT,
Dokumentation) und AP5.3 (1,00 AT, Schätzung) enthalten.

**Überholt:** Gesamtbudget 15 AT, davon 0,25 verbraucht und 14,75 verfügbar (Entscheid E14, 20.11.2026). Dieser
Planungsstand und der Zeitplan in
[docs/arbeitspakete/AP2.1_architektur.md](docs/arbeitspakete/AP2.1_architektur.md#aktualisierter-projektzeitplan-15-arbeitstage)
bleiben als historische Grundlage erhalten; das Entscheidungsprotokoll ist seit dem 11.12.2026 nachgeführt.

### AP1.2 – SQLite-Machbarkeitstest

Das Standardmodul `sqlite3` wurde in der Projekt-venv erfolgreich geprüft:
12/12 Tests bestanden (Grundfunktionen, Transaktionen, Constraints, Persistenz,
Umlaute, Zeitstempel, Threads, WAL, Aufräumen). Die Testdatenbank lag ausschliesslich
in einem temporären Ordner ausserhalb von OneDrive. Es wurden keine Pakete installiert.

| Geprüfte Umgebung | |
|---|---|
| Python | 3.14.4 |
| SQLite | 3.50.4 |

Protokoll: [docs/arbeitspakete/AP1.2_sqlite.md](docs/arbeitspakete/AP1.2_sqlite.md)

### AP1.3 – JavaScript → Python → SQLite über pywebview

**Status: abgeschlossen**

Die vollständige Kette HTML/JavaScript → pywebview → Python → SQLite → Anzeige im Fenster
wurde erfolgreich geprüft (vereinfachte Simulation mit «Bezeichnung» und «Wert»):

- Automatischer Test: 23/23 Prüfungen bestanden, Exit-Code 0.
- Manueller Test im sichtbaren Fenster: M1–M10 bestanden.
- Persistenz: erfolgreich nachgewiesen über zwei echte Prozessstarts mit derselben Datenbank.

| Geprüfte Umgebung | |
|---|---|
| Python | 3.14.4 |
| pywebview | 6.2.1 |
| SQLite | 3.50.4 |

Protokoll: [docs/arbeitspakete/AP1.3_pywebview_sqlite.md](docs/arbeitspakete/AP1.3_pywebview_sqlite.md)

## Architektur

Die verbindliche Architektur ist dokumentiert in:

- [docs/architektur/gesamtarchitektur.md](docs/architektur/gesamtarchitektur.md) – Komponenten, Kommunikation, MQTT-Topics, Prozesse, Datenhaltung, Mapping-Verwaltung, Sicherheitsgrenzen
- [docs/architektur/entscheidungsprotokoll.md](docs/architektur/entscheidungsprotokoll.md) – Architekturentscheidungen E1–E37 und offene technische Prüfungen (u. a. P6 teilweise nachgewiesen)

## Bridge – Kurzstart

Vollständige Installation beider Programme: [docs/bedienung/installation.md](docs/bedienung/installation.md).

Voraussetzungen: Windows, Python 3.14 mit Tkinter, ein erreichbarer MQTT-Broker und eine KNX/IP-Schnittstelle
(z. B. KNX Virtual). Die virtuelle Umgebung liegt **ausserhalb von OneDrive**; `<VENV>` steht für ihren Ordner.

```powershell
# im Projektordner
& <VENV>\Scripts\Activate.ps1                  # Projektumgebung aktivieren
python -m pip install -r requirements.txt      # Abhängigkeiten (u. a. xknx genau 3.20.0)
$env:PYTHONPATH = "src"                        # Module liegen in src/
python -m bridge --einrichten --team 3 --broker 127.0.0.1 --knx 127.0.0.1   # einmalig: bridge.json
python -m bridge.gui --team 3                  # Oberfläche; Konsole: python -m bridge --team 3
```

`--einrichten` erzeugt `bridge.json` im Teamordner `%LOCALAPPDATA%\Transferarbeit-GA\bridge\team3`.
Ein anderer Stammordner ist mit `--konfig ORDNER` möglich (nicht in OneDrive). Alles Weitere – Felder,
Exit-Codes, Bedienung der Reiter «Zuordnungen», «KNX-Monitor» und «Diagnose» – steht in der
[Bedienungsanleitung](docs/bedienung/bridge.md).

## Dokumentation und Tests

| Dokument | Inhalt |
|---|---|
| [docs/planung/Restarbeitsplanung_Abschluss_Transferarbeit.md](docs/planung/Restarbeitsplanung_Abschluss_Transferarbeit.md) | Restarbeits- und Abschlussplanung: Status, offene Entscheide, S4/OA-4-Prüfliste, AP11, AP12, Budget |
| [docs/planung/Transferbericht_Vorbereitung.md](docs/planung/Transferbericht_Vorbereitung.md) | Vorbereitung Transferbericht: Gliederung und belegbare Inhalte (kein Bericht) |
| [docs/planung/Transferbericht_Entwurf.md](docs/planung/Transferbericht_Entwurf.md) | anonymisierte Vorlage des Transferberichts mit Platzhaltern. Die persönliche Fassung liegt ausserhalb der Veröffentlichung (E-R-14) |
| [docs/planung/Schlussabnahme_Vorlage.md](docs/planung/Schlussabnahme_Vorlage.md) | Vorlage für die Schlussabnahme: alle Pakete, Einschränkungen, offene Nachweise und Entscheide |
| [docs/planung/Abschluss_Checkliste.md](docs/planung/Abschluss_Checkliste.md) | alle offenen Schritte bis zur Abgabe |
| [docs/planung/Testplan_Zwei_Rechner.md](docs/planung/Testplan_Zwei_Rechner.md) | Testplan Bridge und Mapping-Editor auf einem zweiten Rechner (LAN und Internet über VPN); Szenario L am 30.12.2026 durchgeführt, Ergebnis im AP13-Protokoll Kapitel 6e; das Dokument selbst ist nicht nachgeführt |
| [docs/planung/Zweitrechner_Startanleitung.md](docs/planung/Zweitrechner_Startanleitung.md) | Startanleitung für den Zweitrechner-Test (Szenario L): Ablauf, Befehle, Entscheidungen, Fehlerdiagnose, Wiederherstellung; Hilfsskripte `scripts/zr_rechner1.ps1` und `scripts/zr_rechner2.ps1`; vorbereitet und lokal geprüft am 29.12.2026; Test am 30.12.2026 durchgeführt (AP13-Protokoll Kapitel 6e); `scripts/zr_rechner2.ps1` danach korrigiert (Standardwert von `-Ordner`); das Dokument selbst ist nicht nachgeführt |
| [docs/bedienung/installation.md](docs/bedienung/installation.md) | Installation, Start, Update und Wiederherstellung (nicht abgenommen; ungeprüfte Schritte gekennzeichnet, Stand IV-1 bis IV-10 in Kapitel 9) |
| [docs/bedienung/einschraenkungen.md](docs/bedienung/einschraenkungen.md) | Bekannte Einschränkungen und Nachweisgrenzen der Lösung |
| [docs/bedienung/team_editor.md](docs/bedienung/team_editor.md) | Anleitung für die Teams: Mapping-Editor (AP13) |
| [docs/bedienung/bilder/LIESMICH.md](docs/bedienung/bilder/LIESMICH.md) | Aufnahmeaufträge BA-1 bis BA-15 und Stand (BA-1 bis BA-12 erstellt, freigegeben und eingebunden; BA-13 bis BA-15 offen) |
| [docs/arbeitspakete/AP14_statusanzeige.md](docs/arbeitspakete/AP14_statusanzeige.md) | Protokoll AP14 (Statusanzeige der Dozenten-Anwendung, 31.12.2026, mit Einschränkungen abgenommen am 31.12.2026); [Nachweise](docs/arbeitspakete/nachweise/AP14/LIESMICH.md) |
| [docs/arbeitspakete/AP13_team_mapping_editor.md](docs/arbeitspakete/AP13_team_mapping_editor.md) | Protokoll AP13 (Mapping-Editor der Teams, 29.12.2026, formell abgenommen mit Restpunkten am 30.12.2026) mit SA-3 und Zweitrechner-Test vom 30.12.2026 (Kapitel 6e); [Nachweise](docs/arbeitspakete/nachweise/AP13/LIESMICH.md), Zweitrechner-Test: [Nachweise](docs/arbeitspakete/nachweise/AP13/zweitrechner/LIESMICH.md) |
| [docs/arbeitspakete/AP10_exe.md](docs/arbeitspakete/AP10_exe.md) | Protokoll AP10 (EXE-Builds, 29.12.2026, fachlich und formell abgenommen) mit SA-3; [Nachweise](docs/arbeitspakete/nachweise/AP10/LIESMICH.md) |
| [docs/arbeitspakete/AP12_dokumentation.md](docs/arbeitspakete/AP12_dokumentation.md) | Protokoll AP12 (abgenommen 29.12.2026): Ergebnisse AP12-1b, IV-2 (Klon auf diesem PC), IV-6, IV-9, Stand der Dokumentation |
| [docs/arbeitspakete/nachweise/S4/LIESMICH.md](docs/arbeitspakete/nachweise/S4/LIESMICH.md) | S4/OA-4: Ablage der Nachweise, [Prüfliste](docs/arbeitspakete/nachweise/S4/pruefliste.md) und Rückmeldung (Prüftermin am 28.12.2026 durchgeführt) |
| [docs/arbeitspakete/AP12_konzept_dokumentation.md](docs/arbeitspakete/AP12_konzept_dokumentation.md) | AP12-0: Gliederung der Dokumentation, fehlende Bilder und Nachweise |
| [docs/arbeitspakete/AP11_konzept_qualitaetssicherung.md](docs/arbeitspakete/AP11_konzept_qualitaetssicherung.md) | AP11: [AP11_qualitaetssicherung.md](docs/arbeitspakete/AP11_qualitaetssicherung.md): Protokoll; Kurzkonzept; [AP11_pruefliste.md](docs/arbeitspakete/AP11_pruefliste.md): ausführbare Prüfliste |
| [docs/planung/Bestandsaufnahme_nach_AP9_und_MultiProtokoll_Perspektive.md](docs/planung/Bestandsaufnahme_nach_AP9_und_MultiProtokoll_Perspektive.md) | Bestandsaufnahme nach AP9; unverbindliche Perspektive weitere Bussysteme |
| [docs/bedienung/bridge.md](docs/bedienung/bridge.md) | Start und Bedienung der Bridge (Konsole und Oberfläche) |
| [docs/bedienung/dozent.md](docs/bedienung/dozent.md) | Bedienungsanleitung Dozenten-Anwendung: Mappings, Simulatoren, Broker, MQTT-Monitor, Zustände, Fehlerbehebung |
| [docs/arbeitspakete/AP9_gesamttest.md](docs/arbeitspakete/AP9_gesamttest.md) | Protokoll AP9: Gesamttest mit mehreren Teams, P8-Messung, sequenzieller KNX-Test, Nachweisgrenzen G1; Rohdaten unter `docs/arbeitspakete/nachweise/AP9/` |
| [docs/arbeitspakete/AP8_aktorzustaende.md](docs/arbeitspakete/AP8_aktorzustaende.md) | Protokoll AP8: Reiter «Zustände», Tests, Realtest R1–R11, Abnahmekriterien |
| [docs/arbeitspakete/AP7_5_bridge_gui.md](docs/arbeitspakete/AP7_5_bridge_gui.md) | Protokoll AP7.5: Umsetzung, Regression, Online-MQTT-Abnahme, bekannte Einschränkungen |
| [docs/architektur/gesamtarchitektur.md](docs/architektur/gesamtarchitektur.md) | Gesamtarchitektur, Kapitel 1.4: Oberfläche der Bridge |
| [docs/architektur/entscheidungsprotokoll.md](docs/architektur/entscheidungsprotokoll.md) | Entscheidungen und offene technische Prüfungen |
| [tests/LIESMICH.md](tests/LIESMICH.md) | Testbereiche, Startbefehle der Offline-Regression, separater Online-MQTT-Test |
| [tests/integration_mqtt/LIESMICH.md](tests/integration_mqtt/LIESMICH.md) | reale MQTT-Integrationstests mit Mosquitto |

Tests nur mit ausdrücklichem Muster starten (`-p`), nie `unittest discover` über ganz `tests/`: einzelne Tests
verbinden sich mit dem öffentlichen Broker `test.mosquitto.org` (Einzelheiten in `tests/LIESMICH.md`).

## Projektstruktur

```
Claude_Code/
├── original/               Originaldateien (unveränderliche Referenz)
├── docs/
│   ├── analyse/            Analyse der Originaldateien
│   ├── anforderungen/      Projektanforderungen
│   ├── architektur/        Architekturentscheidungen
│   ├── arbeitspakete/      Protokolle der Arbeitspakete
│   ├── bedienung/          Bedienungsanleitungen (seit AP7.5f2)
│   └── planung/            Projektplanung und Restarbeitsplanung (seit 09.12.2026)
├── config/                 Konfiguration (Broker, Topics, Gruppenadressen)
├── src/
│   ├── simulator/          Anlagensimulation
│   ├── bridge/             KNX-MQTT-Bridge
│   ├── dozent/             Werkzeuge für die Lehrperson
│   ├── common/             Gemeinsam genutzte Bausteine
│   ├── editor/             Mapping-Editor der Teams (seit AP13)
│   └── web/                Weboberfläche
├── tests/                  Tests
├── scripts/                Hilfsskripte
├── README.md               Diese Datei
├── CLAUDE.md               Arbeitsregeln für Claude Code
├── requirements.txt        Laufzeit-Abhängigkeiten
├── requirements-dev.txt    Entwicklungs-Abhängigkeiten
├── .gitignore
└── .gitattributes
```

Leere Ordner enthalten eine `.gitkeep`-Datei, damit sie erhalten bleiben.

## Originaldateien

Die Dateien in `original/` sind die Ausgangsbasis und werden **nie**
verändert, verschoben oder überschrieben.

| Datei | Beschreibung | Rolle in der Transferarbeit |
|-------|--------------|-----------------------------|
| `hallenbad_mit_filterfehler_Teams.py` | Simulation eines Hallenbads (Wetter, Raumluft, Wasser, Energie, PV, Alarme, Filterstörung) pro Team über MQTT | Ausgangsbasis |
| `knx_mqtt_bridge_etsprojekt_licht_dimmer_jalousie_rollladen.py` | KNX-MQTT-Bridge mit Tkinter-GUI für Licht, Dimmer, Rollladen und Jalousie (GA 0/0/1 bis 0/0/15) | Ausgangsbasis |
| `Python_und_MQTT.py` | Minimales MQTT-Beispiel (Subscriber) | Reine Referenz |
| `sabotage_lernplattform_automatisiert_True_statt_true.py` | Fehlerinjektion für die Lernplattform | Vorerst nicht Teil des Funktionsumfangs |

## Technische Basis (aus den Originaldateien)

- Python ≥ 3.11
- `paho-mqtt` (Callback-API Version 2)
- `xknx` (KNX/IP, KNX Virtual)
- `tkinter` (GUI der Bridge)

## Entwicklungsumgebung

| | |
|---|---|
| Python | 3.14.10 (seit AP7; AP0.1–AP1.4 mit 3.14.4) |
| Virtuelle Umgebung | `%USERPROFILE%\venvs\transferarbeit` (ausserhalb von OneDrive) |
| Versionsverwaltung | Git, Branch `main`; GitHub: Privates Repository verbunden |
| Abhängigkeiten | `requirements.txt`: paho-mqtt 2.2.0, xknx 3.20.0, pywebview 6.2.1 (festgelegt in AP1.1/AP1.4); `requirements-dev.txt`: pyinstaller 6.22.3, pytest (nicht installiert) |

Interpreter in VS Code: `%USERPROFILE%\venvs\transferarbeit\Scripts\python.exe`. Der ältere Ort aus AP0.1
(`%USERPROFILE%\.venvs\transferarbeit-ga`) wird nicht mehr verwendet (geprüft am 11.12.2026: nicht vorhanden).

Nur die drei direkten Pakete haben eine feste Version; neun mittelbare Pakete sind nicht festgelegt
([installation.md](docs/bedienung/installation.md), Kapitel 3.4).

Details: [docs/arbeitspakete/AP0.1_Entwicklungsumgebung.md](docs/arbeitspakete/AP0.1_Entwicklungsumgebung.md)

# Transferarbeit Gebäudeautomation

Transferarbeit im Rahmen des TEKO-Seminars «KI-Tools im Alltag».
Ausgangsbasis sind bestehende Python-Programme aus dem Unterricht
(MQTT, KNX, Simulation einer Gebäudeanlage). Sie werden schrittweise
in eine strukturierte, dokumentierte Lösung überführt.

Die Arbeit wird in Arbeitspaketen (AP) umgesetzt. Jedes Arbeitspaket
wird vor der Umsetzung vorgeschlagen und erst nach Freigabe ausgeführt.

## Projektstand

Stand: 29.12.2026, auf Grundlage von `2874c7b` auf `main` (= `origin/main`); der Programmcode ist seit dem
AP9-Abschlusscommit `051a377` unverändert. Die massgebliche Restarbeits-
und Abschlussplanung steht in [docs/planung/Restarbeitsplanung_Abschluss_Transferarbeit.md](docs/planung/Restarbeitsplanung_Abschluss_Transferarbeit.md). Status gemäss den Protokollen in
`docs/arbeitspakete/`; «versioniert» und «gepusht» sind durch die Git-Historie belegt. Bis 30.11.2026 (AP7.5f5)
war diese Übersicht nicht nachgeführt.

| AP  | Inhalt                                             | Status        |
|-----|----------------------------------------------------|---------------|
| AP0 | Analyse der Originaldateien, Projektstruktur, Regeln | abgeschlossen |
| AP0.1 | Git, virtuelle Umgebung, Entwurf Abhängigkeiten | abgeschlossen |
| AP1 | Machbarkeitstest pywebview, JS-Python, SQLite, EXE | AP1.1–AP1.4 durchgeführt |
| AP1.1 | Machbarkeitstest pywebview (HTML/JS ↔ Python) | technisch erfolgreich |
| AP1.2 | Machbarkeitstest SQLite | abgeschlossen |
| AP1.3 | Machbarkeitstest JavaScript → Python → SQLite über pywebview | abgeschlossen |
| AP1.4 | Technische Machbarkeitstests (paho-mqtt, xknx, EXE) | abgeschlossen; K4 (KNX Virtual) damals offen, in AP7.5e5 teilweise nachgewiesen |
| AP2 | Architekturvorschlag | geprüft, Entscheidungen E1–E19 getroffen (später ergänzt bis E36) |
| AP2.1 | Architekturentscheidungen dokumentieren, Zeitplan | ausgeführt, Freigabe ausstehend |
| AP3 | Gemeinsame Grundlagenmodule | ausgeführt, versioniert; Freigabe laut Protokoll ausstehend |
| AP4 | Hallenbad-Simulator für bis zu zehn Teams erweitern | umgesetzt und versioniert; formale Freigabe in der Schlussabnahme (E-R-11) |
| AP5 | Prozessverwaltung der Simulatoren | **abgeschlossen** (Abschlussfreigabe 07.12.2026), versioniert; M5 in AP5.2 (G14) bestanden (Nachtrag im Protokoll) |
| AP5.2 | Dozenten-Anwendung: gemeinsamer Broker, Teams, Simulatorsteuerung (Soll-Ziele S3, S6) | **abgeschlossen**, versioniert und gepusht (`b9cbce4`); OA-4 erledigt (Prüftermin 28.12.2026); OA-3 bekanntes Verhalten (Entscheid 09.12.2026); OA-1 durch AP7.7 erledigt |
| AP5.3 | Dozenten-Anwendung: MQTT-Monitor, Client-ID-Regel (Soll-Ziel S5) | **abgeschlossen**, versioniert und gepusht (`47ec7d3`; Protokollkorrektur `918d3c6`); OP-1 erledigt (S4 am 28.12.2026); OA-3 bekanntes Verhalten (Entscheid 09.12.2026) |
| OP-2 (AP5.3) | Bedienungsanleitung der Dozenten-Anwendung (Dokumentationspunkt aus AP5.3) | **abgeschlossen**, versioniert und gepusht (`b43f8f9`) |
| AP6 | Mapping-Verwaltung der Dozenten-Anwendung | abgeschlossen: Mapping-Verwaltung; 5c-4 entfällt (E-1); A6 behoben, A7 akzeptiert; manuelle Abnahme bestätigt |
| AP7.0c | Detailkonzept KNX-MQTT-Bridge | Fassung 8 fachlich freigegeben (Entscheide E20–E34) |
| AP7.1–AP7.3 | Bridge: Grundlagen, Mapping-Engine, persistente Konfiguration | abgenommen, versioniert |
| AP7.4 | Bridge: Kanäle, Sendewerk, Vermittler, Lebenszyklus, reale MQTT-Integration | umgesetzt und versioniert bis AP7.4f-5; Abnahmestand je Etappe im Protokoll |
| AP7.5 | Tkinter-Oberfläche der Bridge | **abgeschlossen**, versioniert (Abschluss `8ce8ef8`) |
| AP7.6 | Reale KNX-Integration der Bridge mit Testprofil | **fachlich abgeschlossen mit dokumentierter Regressionseinschränkung**, versioniert |
| AP7.7 | Mehrteambetrieb und reale Tests (Soll-Ziele S1, S2) | **abgeschlossen mit dokumentierter Einschränkung** (G1: kein gleichzeitiger Mehrtunnelbetrieb auf einem KNX Virtual), versioniert und gepusht (`e8f95fe`) |
| AP8 | KNX-Aktorzustände in der Dozenten-Anwendung (Reiter «Zustände») | **abgeschlossen**: elf Abnahmekriterien erfüllt, Realtest R1–R11 mit KNX Virtual bestanden; versioniert und gepusht (`e2de537`) |
| AP9 | Integrationstests, Gesamttest mit mehreren Teams (Plan AP2.1) | **abgeschlossen** (Freigabe 08.12.2026), versioniert und gepusht (`051a377`): 3 getrennte Bridge-Prozesse, 10 Simulatoren und Dozenten-Anwendung am echten Broker; Isolation, Broker-Neustart, P8-Messung; KNX nur **sequenziell** mit je einem Tunnel (G1). V-AP9-1 bis -7 und -9 bis -12 erfüllt; V-AP9-8 erfüllt mit Einschränkung («genau ein Telegramm je Befehl» nur indirekt nachgewiesen, kein Busmonitor) |
| AP11, AP12 | Qualitätssicherung und Fehlerbehebung; Installations- und Bedienungsdokumentation (Plan AP2.1) | **fachlich dokumentiert, Abnahme durch den Auftraggeber ausstehend** (Stand 29.12.2026). AP11: dreimal 1335 Tests und GUI-Selbsttest 103/103 bestanden (11.12.2026), keine Codeänderung; Prüftermin S4/OA-4 am 28.12.2026 (S4 bestanden mit Befund, OA-4 B1 erledigt, G8 bestanden, E-R-12 angenommen); V-AP11-2 **teilweise**, weil die S4-Befunde 2, 3 und 5 noch nicht klassifiziert sind. AP12: V-AP12-1 bis -7 erfüllt; BA-1 bis BA-12 eingebunden (`2874c7b`), S4-Befunde in der Einschränkungsliste; IV-9 erledigt, IV-6 teilweise (Version); IV-1, IV-2, IV-5, IV-7, IV-8 und IV-10 ungeprüft. Vorbereitung und Durchführung seit 09.12.2026: Protokolle AP11 und AP12 |
| AP10 | EXE-Builds (Kann-Ziel) | zurückgestellt; am 29.12.2026 erneut beurteilt: bleibt zurückgestellt, weil AP11 und AP12 noch nicht abgenommen sind (Restarbeitsplanung, E-R-16) |

Offene Punkte (Stand 29.12.2026): Abnahme von AP11 und AP12; Einordnung der S4-Befunde 2, 3 und 5 (AP11, Kapitel 4a);
Schlussabnahme. Erledigt am 28.12.2026: Soll-Ziel S4 (bestanden mit Befund, Befunde in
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
- **Formal offen:** Abnahme AP11 und AP12; Freigaben AP1.1, AP2.1, AP3, AP4 und AP7.4 (gesammelt in der
  Schlussabnahme, E-R-11);
  Budgetfragen (unten).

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

Offene Abgrenzungen (vom Auftraggeber zu bestätigen):

- Ob die 30 AT den bereits geleisteten Aufwand (6,75 AT) einschliessen, ist in den Projektunterlagen nicht festgelegt.
- Ob OP-2 als Dokumentationsaufwand zur 30-AT-Obergrenze zählt, ist nicht festgelegt. Im Zeitplan AP2.1 gehört die
  Installations- und Bedienungsdokumentation (AP12) zum technischen Plan.
- Für die 28 AT ab 07.12.2026 liegt noch keine Aufteilung auf Arbeitspakete vor.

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
- [docs/architektur/entscheidungsprotokoll.md](docs/architektur/entscheidungsprotokoll.md) – Architekturentscheidungen E1–E36 und offene technische Prüfungen (u. a. P6 teilweise nachgewiesen)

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
| [docs/planung/Transferbericht_Entwurf.md](docs/planung/Transferbericht_Entwurf.md) | Transferbericht (Entwurf mit Platzhaltern). Der Transferbericht selbst liegt ausserhalb des Repositorys (E-R-14) |
| [docs/planung/Abschluss_Checkliste.md](docs/planung/Abschluss_Checkliste.md) | alle offenen Schritte bis zur Abgabe |
| [docs/bedienung/installation.md](docs/bedienung/installation.md) | Installation, Start, Update und Wiederherstellung (nicht abgenommen; ungeprüfte Schritte gekennzeichnet, Stand IV-1 bis IV-10 in Kapitel 9) |
| [docs/bedienung/einschraenkungen.md](docs/bedienung/einschraenkungen.md) | Bekannte Einschränkungen und Nachweisgrenzen der Lösung |
| [docs/bedienung/bilder/LIESMICH.md](docs/bedienung/bilder/LIESMICH.md) | Aufnahmeaufträge BA-1 bis BA-12 und Stand (alle zwölf erstellt, freigegeben und eingebunden) |
| [docs/arbeitspakete/AP12_dokumentation.md](docs/arbeitspakete/AP12_dokumentation.md) | Protokoll AP12 (fachlich dokumentiert, Abnahme ausstehend): Ergebnisse AP12-1b, IV-6, IV-9, Stand der Dokumentation |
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

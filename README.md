# Transferarbeit Gebäudeautomation

Transferarbeit im Rahmen des TEKO-Seminars «KI-Tools im Alltag».
Ausgangsbasis sind bestehende Python-Programme aus dem Unterricht
(MQTT, KNX, Simulation einer Gebäudeanlage). Sie werden schrittweise
in eine strukturierte, dokumentierte Lösung überführt.

Die Arbeit wird in Arbeitspaketen (AP) umgesetzt. Jedes Arbeitspaket
wird vor der Umsetzung vorgeschlagen und erst nach Freigabe ausgeführt.

## Projektstand

Stand: 30.11.2026 (AP7.5f5). Status gemäss den Protokollen in `docs/arbeitspakete/`; «versioniert» ist durch
die Git-Historie belegt.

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
| AP4 | Hallenbad-Simulator für bis zu zehn Teams erweitern | abgeschlossen |
| AP5 | Prozessverwaltung der Simulatoren | umgesetzt, fachlich freigegeben, versioniert; manueller Test M5 und Abschlussfreigabe laut Protokoll offen |
| AP6 | Mapping-Verwaltung der Dozenten-Anwendung | Etappen 3 bis 5d-3 umgesetzt und versioniert |
| AP7.0c | Detailkonzept KNX-MQTT-Bridge | Fassung 8 fachlich freigegeben (Entscheide E20–E34) |
| AP7.1–AP7.3 | Bridge: Grundlagen, Mapping-Engine, persistente Konfiguration | abgenommen, versioniert |
| AP7.4 | Bridge: Kanäle, Sendewerk, Vermittler, Lebenszyklus, reale MQTT-Integration | umgesetzt und versioniert bis AP7.4f-5; Abnahmestand je Etappe im Protokoll |
| AP7.5 | Tkinter-Oberfläche der Bridge | **abgeschlossen**; AP7.5a–e versioniert; Abschlussdokumentation AP7.5f zur Versionierung vorbereitet |
| AP7.6 | Reale KNX-Integration der Bridge mit Sendebetrieb | geplant |

Die Projektanforderungen folgen schrittweise.

### Projektzeitbudget

Stand 20.11.2026 (Entscheid E14); seither nicht nachgeführt.

| | Arbeitstage |
|---|---|
| Gesamtbudget | 15 |
| bereits verbraucht | 0,25 |
| verfügbar | 14,75 |

Die gegenüber der ursprünglichen Planung zusätzlichen 5 Arbeitstage sind für
Qualitätssicherung und Stabilisierung reserviert. Zeitplan:
[docs/arbeitspakete/AP2.1_architektur.md](docs/arbeitspakete/AP2.1_architektur.md#aktualisierter-projektzeitplan-15-arbeitstage)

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
- [docs/architektur/entscheidungsprotokoll.md](docs/architektur/entscheidungsprotokoll.md) – Architekturentscheidungen E1–E36 und offene technische Prüfungen (u. a. P1/K4 teilweise nachgewiesen, P6 offen)

## Bridge – Kurzstart

Voraussetzungen: Windows, Python 3.14 mit Tkinter, ein erreichbarer MQTT-Broker und eine KNX/IP-Schnittstelle
(z. B. KNX Virtual). Die virtuelle Umgebung liegt **ausserhalb von OneDrive**; `<VENV>` steht für ihren Ordner.

```powershell
# im Projektordner
& <VENV>\Scripts\Activate.ps1                  # Projektumgebung aktivieren
python -m pip install -r requirements.txt      # Abhängigkeiten (u. a. xknx genau 3.20.0)
$env:PYTHONPATH = "src"                        # Module liegen in src/
python -m bridge.gui --team 3                  # Oberfläche; Konsole: python -m bridge --team 3
```

Vor dem ersten Start `bridge.json` von Hand im Teamordner `%LOCALAPPDATA%\Transferarbeit-GA\bridge\team3`
anlegen (Pflichtfelder `team` und `broker`, z. B. `{"team": 3, "broker": "127.0.0.1", "knx_host": "127.0.0.1"}`).
Ein anderer Stammordner ist mit `--konfig ORDNER` möglich (nicht in OneDrive). Alles Weitere – Felder,
Exit-Codes, Bedienung der Reiter «Zuordnungen», «KNX-Monitor» und «Diagnose» – steht in der
[Bedienungsanleitung](docs/bedienung/bridge.md).

## Dokumentation und Tests

| Dokument | Inhalt |
|---|---|
| [docs/bedienung/bridge.md](docs/bedienung/bridge.md) | Start und Bedienung der Bridge (Konsole und Oberfläche) |
| [docs/bedienung/dozent.md](docs/bedienung/dozent.md) | Bedienungsanleitung Dozenten-Anwendung: Mappings, Simulatoren, Broker, MQTT-Monitor, Fehlerbehebung |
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
│   └── bedienung/          Bedienungsanleitungen (seit AP7.5f2)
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
├── requirements.txt        Laufzeit-Abhängigkeiten (Entwurf)
├── requirements-dev.txt    Entwicklungs-Abhängigkeiten (Entwurf)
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
| Python | 3.14.4 (AP0.1–AP1.4); die Prüfungen von AP7.4 und AP7.5 liefen mit Python 3.14.10 |
| Virtuelle Umgebung | laut AP0.1: `%USERPROFILE%\.venvs\transferarbeit-ga` (ausserhalb von OneDrive) |
| Versionsverwaltung | Git, Branch `main`; GitHub: Privates Repository verbunden |
| Abhängigkeiten | `requirements.txt`: paho-mqtt 2.2.0, xknx 3.20.0, pywebview 6.2.1 (festgelegt in AP1.1/AP1.4); `requirements-dev.txt`: pyinstaller 6.22.3, pytest (nicht installiert) |

Interpreter in VS Code (laut AP0.1): `%USERPROFILE%\.venvs\transferarbeit-ga\Scripts\python.exe`

Hinweis (Stand AP7.5): Die Prüfungen von AP7.4 und AP7.5 liefen in einer virtuellen Umgebung an einem anderen
Ort ausserhalb von OneDrive. Der oben genannte Pfad ist für den aktuellen Stand nicht bestätigt; die Klärung ist
für AP12 vorgemerkt.

Details: [docs/arbeitspakete/AP0.1_Entwicklungsumgebung.md](docs/arbeitspakete/AP0.1_Entwicklungsumgebung.md)

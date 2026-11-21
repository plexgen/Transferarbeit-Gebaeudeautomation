# Transferarbeit Gebäudeautomation

Transferarbeit im Rahmen des TEKO-Seminars «KI-Tools im Alltag».
Ausgangsbasis sind bestehende Python-Programme aus dem Unterricht
(MQTT, KNX, Simulation einer Gebäudeanlage). Sie werden schrittweise
in eine strukturierte, dokumentierte Lösung überführt.

Die Arbeit wird in Arbeitspaketen (AP) umgesetzt. Jedes Arbeitspaket
wird vor der Umsetzung vorgeschlagen und erst nach Freigabe ausgeführt.

## Projektstand

| AP  | Inhalt                                             | Status        |
|-----|----------------------------------------------------|---------------|
| AP0 | Analyse der Originaldateien, Projektstruktur, Regeln | abgeschlossen |
| AP0.1 | Git, virtuelle Umgebung, Entwurf Abhängigkeiten | abgeschlossen |
| AP1 | Machbarkeitstest pywebview, JS-Python, SQLite, EXE | laufend |
| AP1.1 | Machbarkeitstest pywebview (HTML/JS ↔ Python) | technisch erfolgreich |
| AP1.2 | Machbarkeitstest SQLite | abgeschlossen |
| AP1.3 | Machbarkeitstest JavaScript → Python → SQLite über pywebview | abgeschlossen |
| AP2 | Architekturvorschlag | geprüft, Entscheidungen E1–E19 getroffen |
| AP2.1 | Architekturentscheidungen dokumentieren, Zeitplan | ausgeführt, Freigabe ausstehend |
| AP4 | Hallenbad-Simulator für bis zu zehn Teams erweitern | abgeschlossen |

Die Projektanforderungen folgen schrittweise.

### Projektzeitbudget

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
- [docs/architektur/entscheidungsprotokoll.md](docs/architektur/entscheidungsprotokoll.md) – Architekturentscheidungen E1–E19 und offene technische Prüfungen

## Projektstruktur

```
Claude_Code/
├── original/               Originaldateien (unveränderliche Referenz)
├── docs/
│   ├── analyse/            Analyse der Originaldateien
│   ├── anforderungen/      Projektanforderungen
│   ├── architektur/        Architekturentscheidungen
│   └── arbeitspakete/      Protokolle der Arbeitspakete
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
| Python | 3.14.4 |
| Virtuelle Umgebung | `%USERPROFILE%\.venvs\transferarbeit-ga` (ausserhalb von OneDrive) |
| Versionsverwaltung | Git, Branch `main`; GitHub: Privates Repository verbunden |
| Abhängigkeiten | `requirements.txt`, `requirements-dev.txt` (Entwürfe); installiert: pywebview 6.2.1 (AP1.1) |

Interpreter in VS Code: `%USERPROFILE%\.venvs\transferarbeit-ga\Scripts\python.exe`

Details: [docs/arbeitspakete/AP0.1_Entwicklungsumgebung.md](docs/arbeitspakete/AP0.1_Entwicklungsumgebung.md)

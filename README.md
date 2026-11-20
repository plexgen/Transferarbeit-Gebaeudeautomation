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

Die Architekturentscheidungen und Projektanforderungen folgen schrittweise.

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
└── CLAUDE.md               Arbeitsregeln für Claude Code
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

Es sind noch keine Pakete installiert und keine virtuelle Umgebung eingerichtet.

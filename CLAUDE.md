# Projektregeln für Claude Code

Transferarbeit Gebäudeautomation (TEKO-Seminar «KI-Tools im Alltag»).
Diese Regeln gelten für jede Arbeit in diesem Projektverzeichnis.

## 1. Originaldateien

- Dateien in `original/` werden **unter keinen Umständen** verändert,
  verschoben, umbenannt, gelöscht oder überschrieben.
- Sie dürfen nur gelesen werden.
- Wird Code aus den Originaldateien übernommen, entsteht er neu in `src/`.
- `Python_und_MQTT.py` ist eine reine Referenzdatei.
- `sabotage_lernplattform_automatisiert_True_statt_true.py` gehört vorerst
  nicht zum Funktionsumfang und wird nicht weiterentwickelt.

## 2. Vorgehen in Arbeitspaketen

- Es wird ausschliesslich das aktuell freigegebene Arbeitspaket bearbeitet.
- Vor jedem Arbeitspaket zuerst einen Vorschlag zeigen und auf Freigabe warten.
- Nach Abschluss eines Arbeitspakets eine Übersicht des Ergebnisses zeigen und
  auf die Freigabe für den nächsten Schritt warten.
- Nichts über den freigegebenen Umfang hinaus erstellen.
- Ergebnisse und Freigaben werden in `docs/arbeitspakete/` dokumentiert,
  sobald dies freigegeben ist.

## 3. Umgebung und Pakete

- Pakete nur nach ausdrücklicher Freigabe installieren.
- Eine virtuelle Umgebung nur nach ausdrücklicher Freigabe anlegen.
- Hinweis: Das Projekt liegt in OneDrive. Eine virtuelle Umgebung gehört
  nicht in den synchronisierten Ordner oder muss davon ausgeschlossen werden.

## 4. Projektstruktur

| Ordner | Zweck |
|--------|-------|
| `original/` | Originaldateien, nur lesen |
| `docs/analyse/` | Analyse der Originaldateien |
| `docs/anforderungen/` | Projektanforderungen |
| `docs/architektur/` | Architekturentscheidungen |
| `docs/arbeitspakete/` | Protokolle der Arbeitspakete |
| `config/` | Konfiguration (Broker, Topics, Gruppenadressen) |
| `src/simulator/` | Anlagensimulation |
| `src/bridge/` | KNX-MQTT-Bridge |
| `src/dozent/` | Werkzeuge für die Lehrperson |
| `src/common/` | Gemeinsam genutzte Bausteine |
| `src/web/` | Weboberfläche |
| `tests/` | Tests |
| `scripts/` | Hilfsskripte |

- Leere Ordner enthalten eine `.gitkeep`-Datei.
- Neue Ordner oder Abweichungen von dieser Struktur nur nach Freigabe.

## 5. Architektur und Anforderungen

- Architekturentscheidungen und Anforderungen werden vom Projektverantwortlichen
  schrittweise vorgegeben.
- Sie werden in `docs/architektur/` bzw. `docs/anforderungen/` festgehalten
  und vor der Umsetzung beachtet.
- Keine Architekturentscheidungen eigenmächtig treffen. Bei Unklarheiten
  nachfragen.

## 6. Sprache

- Dokumentation, README und Kommentare auf Deutsch mit Schweizer
  Schreibweise («ss» statt «ß»).
- Benennung von Code-Bezeichnern gemäss den Architekturvorgaben.

## 7. Zeitbudget

- Gesamtzeitbudget des Projekts: **15 Arbeitstage** (Entscheidung E14,
  angepasst am 20.11.2026; vorher 10 Arbeitstage).
- Bisher verbraucht: **0,25 Arbeitstage**; verfügbar: **14,75 Arbeitstage**.
- Die zusätzlichen **5 Arbeitstage** sind für Qualitätssicherung und
  Stabilisierung reserviert (gründlichere Machbarkeitstests, Prozesssteuerung,
  Fehlerbehandlung und Wiederanlauf, Tests mit mehreren Teams,
  Mapping-Validierung und DPT-Umwandlung, Integrationstests, Fehlerbehebung,
  Installations- und Bedienungsdokumentation).
- Die Reserve ist keine Erweiterung des Funktionsumfangs. Optionale
  Funktionen erst, wenn die Muss-Ziele zuverlässig erfüllt sind, und nur
  nach Freigabe.
- Die Freigaberegeln für Arbeitspakete (Abschnitt 2) gelten unverändert.
- Zeitplan: `docs/arbeitspakete/AP2.1_architektur.md`;
  Entscheidungen: `docs/architektur/entscheidungsprotokoll.md`.

# AP13 – Konzept: Mapping-Editor für die Teams

| | |
|---|---|
| **Datum** | 29.12.2026 |
| **Status** | Konzept zum freigegebenen Auftrag; Umsetzung siehe [AP13-Protokoll](AP13_team_mapping_editor.md) |
| **Auftrag** | «Neues Arbeitspaket – Eigenständige Team-Mapping-Konfiguration mit separatem JSON-Editor» (29.12.2026): Konzept, Umsetzung, Tests, Dokumentation; Endtermin 17.01.2027 |
| **Freigaben** | Umsetzung mit dem Auftrag freigegeben; neuer Ordner `src/editor/` mit Tests in `tests/editor/` am 29.12.2026 freigegeben (CLAUDE.md 4) |
| **Grundlage** | Bestandsaufnahme vom 29.12.2026 (Teams können ihre Mappings heute nicht selbst bearbeiten) |

## 1. Architekturentscheid E37 (Auftraggeber, 29.12.2026)

**Für den Betrieb eines Teams ist dessen eigene JSON-Datei massgebend.** Das Team bearbeitet sie mit einem eigenen
Programm, dem **Mapping-Editor**, ohne Freigabe durch die Lehrperson. Die Bridge verwendet die Datei, die das Team
übernimmt. Die Dozenten-Anwendung bleibt Ausgangspunkt (Vorlagen, Teamkopien, Export) und kann Teamdateien
entgegennehmen (Import); dieser Import ist keine Voraussetzung für den Betrieb.

E3 und E4 bleiben gültig: Die Datenbank schreibt weiterhin nur die Dozenten-Anwendung; ausgetauscht wird
ausschliesslich über JSON-Dateien, ohne Verteilung über MQTT.

## 2. Datenstände und Datenfluss

| Datenstand | Ort | Wer schreibt | Bedeutung |
|---|---|---|---|
| Vorlage | Datenbank der Dozenten-Anwendung | nur Dozenten-Anwendung | Ausgangspunkt für Teams (E8); vom Editor nie verändert |
| Teamkopie | Datenbank der Dozenten-Anwendung | nur Dozenten-Anwendung | Stand der Lehrperson; Export als Teamdatei |
| **Arbeitsdatei des Teams** | `%LOCALAPPDATA%\Transferarbeit-GA\bridge\team<n>\team_mapping.json` | nur Mapping-Editor | **massgebend** für das Team; bleibt über Neustarts erhalten |
| Sicherungen | `…\team<n>\editor_sicherungen\` | nur Mapping-Editor | vorherige Fassungen der Arbeitsdatei (höchstens 20) |
| aktive Konfiguration | `…\team<n>\aktive_konfiguration.json` | nur Bridge (E15) | was die Bridge ausführt; entsteht durch «Mapping-Datei übernehmen …» |

```
Dozenten-Anwendung ──Export (Teamdatei/Vorlage)──► Mapping-Editor (Team n) ──Speichern──► team_mapping.json
        ▲                                                │ Exportieren                        │
        └──────────Import (optional, mit Bestätigung)────┘                                    ▼
                                                    Bridge «Mapping-Datei übernehmen …» ──► aktive_konfiguration.json
```

## 3. Format und Prüfung

- **Format:** unverändert das Austauschformat 1 (`common/import_export.py`, `art = "team"`, eigene Teamnummer). Kein
  neues Format, keine neuen Felder.
- **Herkunft:** bleibt erhalten, solange der Inhalt dem geladenen Stand entspricht; nach einer Änderung wird sie
  weggelassen (sie beschreibt den Exportstand der Lehrperson und wäre sonst irreführend).
- **Prüfung vor jedem Speichern und Exportieren:** dieselbe Kette wie die Bridge-Übernahme
  (`bridge.aktive_konfig.AktiveKonfiguration.uebernehmen`, Schritte 1–5): Kodierbarkeit, höchstens 1 MB und
  500 Zuordnungen, Format, Art, eigenes Team und Inhalt (`import_export.importiere_mit_herkunft` mit
  `mapping.pruefe_konfiguration`), Aufbau der Engine-Tabelle. Hinweise H1 werden angezeigt. Eine gespeicherte Datei
  wird deshalb von der Bridge angenommen (Test).
- Ungültige Konfigurationen werden nie gespeichert oder exportiert. Beim Laden werden nur gültige Dateien
  angenommen (alle Dateien aus Dozenten-Anwendung, Bridge und Editor sind gültig).

## 4. Teamtrennung und Schutz

| Gefahr | Schutz |
|---|---|
| Team bearbeitet fremde Daten | Editor nur mit `--team N`; arbeitet nur im Teamordner N; lädt nur Teamdateien von Team N (oder eine Vorlage als Ausgangspunkt, die zur Kopie für Team N wird); die Bridge nimmt nur Team N an (6.4) |
| Vorlage wird verändert | Editor schreibt nie in die Datenbank; eine geöffnete Vorlage wird nur als Kopie für das Team bearbeitet; Export überschreibt keine Datei mit einer Vorlage |
| andere Teamdatei wird überschrieben | Export überschreibt keine Datei eines anderen Teams |
| zwei Editoren für dasselbe Team | Einzelinstanz-Sperre `editor.lock` im Teamordner (`common.einzelinstanz`) |
| Arbeitsdatei ausserhalb des Editors geändert | Fingerabdruck (SHA-256) beim Laden; vor dem Speichern verglichen → Konflikt mit Wahl: neu laden, exportieren oder bewusst überschreiben |
| Datei der Lehrperson ersetzt unbemerkt die Arbeitsdatei | Öffnen einer anderen Datei ändert die Arbeitsdatei erst beim Speichern, und dann nur nach Rückfrage, wenn sich der Inhalt unterscheidet |
| Verlust durch Überschreiben | vor jedem Überschreiben eine Sicherung; Sicherungen lassen sich öffnen und wieder speichern |
| ungültige oder halbe Datei | Prüfkette wie die Bridge; atomares Speichern (`konfiguration.speichere_json_atomar`) |
| aktive Datei der Bridge direkt verändert | Editor schreibt sie nie; Export auf diese Datei wird abgelehnt; die Bridge übernimmt nur über ihren Vermittler |
| ungespeicherte Änderungen gehen verloren | Rückfrage bei Neu, Öffnen und Schliessen |

Die Dozenten-Anwendung kann eine Teamdatei nicht in den Teamordner schreiben; ihr Import ändert nur die
Datenbank und verlangt die bestehenden Bestätigungen (AP6). Die Bridge übernimmt eine Datei nur auf Auslösung des
Teams mit Rückfrage. Damit überschreibt keine Aktion der Lehrperson die Teamdatei unbemerkt.

## 5. Bausteine

| Neu | Inhalt |
|---|---|
| `src/editor/modell.py` | Logik ohne Tkinter: Laden, Bearbeiten, Prüfkette, Speichern mit Konflikterkennung und Sicherung, Export, Vergleich mit der aktiven Bridge-Konfiguration |
| `src/editor/fenster.py` | Tkinter-Oberfläche: Tabelle, Bearbeitungsdialog mit Auswahl für DPT und Richtung, Übersetzungspaare, Meldungen |
| `src/editor/__main__.py` | `python -m editor --team N [--konfig ORDNER]`, Einzelinstanz, Exit-Codes 0/2 |
| `scripts/exe_editor.py` | Startskript der EXE (wie AP10) |
| `tests/editor/` | Offline-Tests: Modell, Oberfläche (Tk), Zusammenspiel mit Bridge und Dozenten-Anwendung, Einstieg |

Wiederverwendet ohne Änderung: `common.mapping`, `common.import_export`, `common.dpt`, `common.konfiguration`,
`common.einzelinstanz`, `common.topics`, `bridge.einstellungen`, `bridge.aktive_konfig` (Prüfung der
Kodierbarkeit), `bridge.engine.EngineTabelle`. Geändert wird `scripts/exe_bauen.py` (drittes Programm). Bridge,
Dozenten-Anwendung und `common/` bleiben unverändert.

Begründung für ein eigenes Programm statt einer Erweiterung der Bridge-Oberfläche: Die abgenommene Bridge-Oberfläche
ist bewusst nur lesend und übernimmt nur über den Vermittler (statische Tests AP7.5); der Editor läuft auch, wenn
die Bridge nicht läuft oder noch nicht eingerichtet ist.

## 6. Oberfläche

Tkinter wie die Bridge (Team-PC, E25): Kopf mit Team und Name, Angaben zu Datei, Speicherstand und Abgleich mit
der aktiven Bridge-Konfiguration; Knöpfe Neu, Öffnen, Aktive Bridge-Konfiguration laden, Sicherung öffnen, Prüfen,
Speichern, Exportieren, Pfad kopieren, Ordner öffnen; Tabelle der Zuordnungen; Knöpfe Hinzufügen, Bearbeiten,
Duplizieren, Löschen, Aktiv ein/aus, nach oben/unten; Meldungsbereich mit allen Fehlern; Bearbeitungsdialog mit
Feldern, Auswahllisten, Wertpaaren und den gültigen Standardwerten des DPT. Fehler eines Feldes verhindern das
Übernehmen im Dialog; Konflikte zwischen Zuordnungen (z. B. doppeltes Topic) werden gemeldet und müssen vor dem
Speichern bereinigt sein.

## 7. Verteilung

Start aus der venv (`python -m editor --team N`, mit `src` im Suchpfad) und als dritte EXE (`editor.exe --team N`)
über `scripts/exe_bauen.py`, gleich gebaut und geprüft wie AP10.

## 8. Prüfkriterien

| Nr. | Kriterium |
|---|---|
| V-AP13-1 | alle Bearbeitungsfunktionen aus Auftrag 2 in Modell und Oberfläche automatisiert nachgewiesen |
| V-AP13-2 | ungültige Eingaben und Dateien abgelehnt, nichts gespeichert |
| V-AP13-3 | gespeicherte Datei wird von der echten Bridge-Übernahme angenommen und ist nach einem Neustart aktiv |
| V-AP13-4 | Teamtrennung und unveränderte Vorlage nachgewiesen |
| V-AP13-5 | Dozenten-Import einer Teamdatei aus dem Editor funktioniert |
| V-AP13-6 | Konflikte, Sicherung und Wiederherstellung nachgewiesen |
| V-AP13-7 | Regression SA-3 zweimal grün (sechs Bereiche), bestehende Tests unverändert |
| V-AP13-8 | Editor-EXE gebaut und gestartet; Grenzen dokumentiert |
| V-AP13-9 | Bedienungsanleitung für Teams, Nachführung Dozent, Bridge, Installation, Architektur und Planung |

## 9. Zeitplan [Einschätzung]

Umsetzung und Tests 29.12.2026 bis 04.01.2027, Dokumentation und Abnahmevorbereitung bis 08.01.2027, Reserve bis
zur internen Abgabe am 15.01.2027. Ist-Aufwand wird nicht erfasst (E-R-3).

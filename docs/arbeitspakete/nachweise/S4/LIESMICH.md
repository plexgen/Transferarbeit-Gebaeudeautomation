# Nachweise S4 und OA-4 (DPI-, Fenster- und Sichtprüfung)

| | |
|---|---|
| **Stand** | 28.12.2026: Prüftermin durchgeführt; Rückmeldung und Nachweise nach Freigabe des Auftraggebers abgelegt; versioniert und gepusht mit Commit `4b1ff61` (Nachtrag 29.12.2026) |
| **Prüfliste** | [pruefliste.md](pruefliste.md) |
| **Formular** | [rueckmeldung_vorlage.md](rueckmeldung_vorlage.md); ausgefüllt: [rueckmeldung.md](rueckmeldung.md) |
| **Arbeitsprotokoll** | [pruefprotokoll_20261228.md](pruefprotokoll_20261228.md) |
| **Grundlage** | [Restarbeitsplanung](../../../planung/Restarbeitsplanung_Abschluss_Transferarbeit.md), Kapitel 4; [AP11-Konzept](../../AP11_konzept_qualitaetssicherung.md) |
| **Prüfumgebung** | `%LOCALAPPDATA%\Temp\transferarbeit_s4\` (ausserhalb des Repositorys, nicht versioniert) |

## 1. Inhalt

| Pfad | Inhalt |
|---|---|
| `LIESMICH.md`, `pruefliste.md`, `rueckmeldung_vorlage.md` | Vorbereitung vom 11.12.2026 |
| `rueckmeldung.md` | ausgefülltes Formular, Kopie von `Rueckmeldung_S4_OA4.md` aus der Prüfumgebung; nach der Ablage in der Zelle OA-4 G8 präzisiert (Kapitel 5) |
| `pruefprotokoll_20261228.md` | Arbeitsprotokoll des Prüftermins (Claude Code), Kopie der Fassung aus der Prüfumgebung nach drei Korrekturen vor der Ablage; nach der Ablage in Zeile G8-5 präzisiert (Kapitel 5); enthält auch IV-9, den KNX-Teil und die Aufnahmen BA-1 bis BA-12 |
| `bilder/` | 21 Aufnahmen, unverändert, siehe Kapitel 4 |
| `skalierung_vorher.txt`, `skalierung_nachher.txt` | Ausgaben von `4_skalierung_anzeigen.ps1`, unverändert (UTF-16 mit CRLF) |
| `mosquitto_s4.log.txt` | Ausschnitt aus dem Broker-Protokoll der Prüfumgebung, siehe Kapitel 6 |
| `SHA256SUMS.txt` | SHA-256 aller oben genannten Nachweisdateien; nicht aufgeführt sind `LIESMICH.md`, `pruefliste.md`, `rueckmeldung_vorlage.md` und `SHA256SUMS.txt` |

Prüfen im Ordner `docs/arbeitspakete/nachweise/S4/` mit `sha256sum -c SHA256SUMS.txt`.

## 2. Regeln

- Nur Testdaten; keine persönlichen Pfade, Benutzernamen oder fremden Fenster.
- Der Auftraggeber bewertet. Claude Code ordnet die Ergebnisse zu und dokumentiert sie.
- **Byte-genaue Speicherung:** In `.gitattributes` gilt seit dem 11.12.2026 `docs/arbeitspakete/nachweise/S4/** -text`.
  Geprüft mit `git check-attr` und in einem Wegwerf-Klon: Dateien mit CRLF blieben hier byte-gleich; eine Kontrolldatei
  ausserhalb wurde wie bisher normalisiert.
- `.gitignore` schliesst Datenbanken (`*.db`) auch hier aus; sie werden nicht abgelegt.
- Aufnahmen werden weder zugeschnitten noch bearbeitet. Ungeeignete Aufnahmen werden weggelassen (Kapitel 4).
- Versionierung (Commit) nur nach gesonderter Freigabe.

## 3. Stand

| Prüfung | Stand |
|---|---|
| S4 / OP-1: 150 %, 125 %, 100 % für Dozenten-Anwendung und Bridge | **bestanden mit Befund** (Auftraggeber, 28.12.2026); fünf Befunde in `rueckmeldung.md` |
| OA-4 B1: waagrechter Bildlauf | nicht auslösbar (keine waagrechte Bildlaufleiste, alle Spalten sichtbar und bedienbar); vom Auftraggeber als **erledigt** entschieden. Beleg: Arbeitsprotokoll |
| OA-4 G8: Knopfzustand | **bestanden**. Beleg: Broker-Protokoll (Kapitel 6) und Arbeitsprotokoll |
| E-R-12: Schärfe der Bridge | **angenommen**: Unschärfe bei 125 % und 150 % wird dokumentiert, keine Codeänderung |
| B-150-dlg | B (Inhalt); Sichtbarkeit und «Abbrechen» vom Auftraggeber nicht ausdrücklich bestätigt (siehe `rueckmeldung.md`) |

Die Unterrichtsrelevanz der Befunde 2, 3 und 5 ist nicht beurteilt. Die Einordnung der Befunde (Q-4, Q-8, Q-13) folgt im
[AP11-Protokoll](../../AP11_qualitaetssicherung.md).

## 4. Aufnahmen

**Abgelegt (21)** in `bilder/`, unverändert und mit unverändertem Namen:

| Zelle | Aufnahmen |
|---|---|
| D-150-max | `S4_D_150_max_mappings.png`, `S4_D_150_max_simulatoren.png`, `S4_D_150_max_monitor.png`, `S4_D_150_max_zustaende.png` |
| B-150-std | `S4_B_150_std_zuordnungen.png`, `S4_B_150_std_monitor.png`, `S4_B_150_std_diagnose.png` |
| B-150-min | `S4_B_150_min_zuordnungen.png`, `S4_B_150_min_monitor.png`, `S4_B_150_min_diagnose.png` |
| B-150-max | `S4_B_150_max_zuordnungen.png`; zusätzlich zur Prüfliste `S4_B_150_max_monitor.png`, `S4_B_150_max_diagnose.png` |
| D-125-max, D-125-min | `S4_D_125_max_mappings.png`, `S4_D_125_min_simulatoren.png` |
| B-125-std, B-125-min | `S4_B_125_std_zuordnungen.png`, `S4_B_125_min_zuordnungen.png` |
| D-100-max, D-100-min | `S4_D_100_max_mappings.png`, `S4_D_100_min_simulatoren.png` |
| B-100-std, B-100-min | `S4_B_100_std_zuordnungen.png`, `S4_B_100_min_zuordnungen.png` |

**Nicht abgelegt (12)**, Entscheid des Auftraggebers; die Dateien bleiben nur in der Prüfumgebung:

| Aufnahme | Grund |
|---|---|
| `S4_D_150_std_mappings.png`, `S4_D_150_min_mappings.png`, `S4_D_150_min_simulatoren.png`, `S4_D_150_min_monitor.png`, `S4_D_150_min_zustaende.png`, `S4_D_150_min_editor.png` | fremdes Fenster am oberen Rand |
| `OA4_B1_links.png`, `OA4_B1_rechts.png`, `OA4_G8_startet.png`, `OA4_G8_laeuft.png` | fremdes Fenster am oberen Rand |
| `S4_B_150_dlg.png`, `S4_D_100_import.png` | persönliche Angaben im Navigationsbereich des Dateidialogs |

Für diese Zellen stützen sich die Ergebnisse auf die Sichtprüfung des Auftraggebers und das Arbeitsprotokoll, bei G8
zusätzlich auf das Broker-Protokoll. Aufnahmen für 175 % (freiwillig) gibt es nicht.

## 5. Korrekturen am Arbeitsprotokoll vor der Ablage

Mit Freigabe des Auftraggebers wurden in der Prüfumgebung vor der Ablage drei Vermerke berichtigt. Bewertungen,
Zeitangaben und übrige Inhalte blieben unverändert.

| Zeile | Vorher | Nachher |
|---|---|---|
| B-150-dlg | «Auftraggeber: abgelegt, abgebrochen.» | «Auftraggeber: «abgelegt» (Sichtbarkeit und Abbrechen nicht ausdrücklich bestätigt).» |
| K-2 (Wiederholung) | «Projektdatei nicht gespeichert (Angabe Auftraggeber ausstehend)» | «Projektdatei nicht gespeichert (vom Auftraggeber bestätigt: in KNX Virtual nichts gespeichert, siehe Entscheidtabelle)» |
| K-5 | «Bestätigung «in KV nichts gespeichert» vom Auftraggeber noch ausstehend» | «vom Auftraggeber bestätigt: in KNX Virtual nichts gespeichert (siehe Entscheidtabelle)» |

Nach der Ablage wurde mit Freigabe des Auftraggebers die G8-Aussage präzisiert, nur in den abgelegten Dateien
(die Fassungen in der Prüfumgebung sind unverändert):

| Datei, Stelle | Vorher | Nachher |
|---|---|---|
| `rueckmeldung.md`, Zelle OA-4 G8 | «genau eine Zeile `ga-t1-sim` nach dem Brokerstart 21:05:09» | «im Prüfzeitraum von G8 genau eine Verbindung des Team-1-Simulators `ga-t1-sim` (Verbindung 21:24:57, Trennung 21:27:01); die spätere Verbindung während BA-6 (21:50:55 bis 21:52:25) gehört nicht zum G8-Prüfzeitraum» |
| `pruefprotokoll_20261228.md`, Zeile G8-5 | «ab Zeile 8341 genau eine Zeile …» | «im Prüfzeitraum von G8 (ab Zeile 8341 des Original-Protokolls bis zur Trennung 21:27:01) genau eine Zeile …; die spätere Verbindung des Team-1-Simulators während BA-6 (21:50:55 bis 21:52:25) gehört nicht zum G8-Prüfzeitraum» |

## 6. Broker-Protokoll

| Punkt | Angabe |
|---|---|
| Umfang | Zeilen 8341 bis 14040 des Broker-Protokolls der Prüfumgebung (5700 Zeilen): vom Brokerstart 21:05:09 bis zum Beenden 22:13:20 am 28.12.2026. Zeile *n* dieses Ausschnitts entspricht Zeile *n* + 8340 im Original. Die Zeitstempel sind Unix-Sekunden |
| Weggelassen | Zeilen 1–8340: ein Vorlauf von 20:33 bis 20:59, der nicht zählt (AW-3 im Arbeitsprotokoll). Für G8 zählen ohnehin nur die Zeilen ab dem Brokerstart 21:05:09 |
| Anonymisierung | nur Zeile 2: Pfad der Konfigurationsdatei `C:\Users\…\AppData\Local\Temp\…` durch `%LOCALAPPDATA%\Temp\…` ersetzt. Sonst byte-gleich mit dem Original. Geprüft: keine Benutzernamen oder persönlichen Verzeichnisse; als Adresse kommt nur `127.0.0.1` vor |
| G8 | Zeile 178 (21:24:57): `New client connected … as ga-t1-sim-53475435`; Zeile 1917 (21:27:01): `Received DISCONNECT from ga-t1-sim-53475435`. Zwischen Brokerstart und Ende von G8 ist das die **einzige** Verbindung eines Simulators von Team 1 |
| Spätere Verbindung | Zeile 2159 (21:50:55) bis 5489 (21:52:25): eine zweite Verbindung `ga-t1-sim`. Sie gehört zur Aufnahme BA-6 (Team 1 dort gestartet, mit «Alle stoppen» beendet; Arbeitsprotokoll, Zeilen BA-6 und «Alle stoppen»), nicht zu G8 |

`rueckmeldung.md` (Zelle OA-4 G8) und das Arbeitsprotokoll (Zeile G8-5) beschränken die Aussage «genau eine
Verbindung» ausdrücklich auf den Prüfzeitraum von G8 und grenzen die spätere Verbindung während BA-6 ab (Kapitel 5).

# Nachweise S4 und OA-4 (DPI-, Fenster- und Sichtprüfung)

| | |
|---|---|
| **Stand** | 11.12.2026: Prüfliste und Formular bereit; **Prüftermin vom Auftraggeber verschoben, neuer Termin offen** |
| **Prüfliste** | [pruefliste.md](pruefliste.md) |
| **Formular** | [rueckmeldung_vorlage.md](rueckmeldung_vorlage.md) |
| **Grundlage** | [Restarbeitsplanung](../../../planung/Restarbeitsplanung_Abschluss_Transferarbeit.md), Kapitel 4; [AP11-Konzept](../../AP11_konzept_qualitaetssicherung.md) |
| **Prüfumgebung** | `%LOCALAPPDATA%\Temp\transferarbeit_s4\` (ausserhalb des Repositorys, nicht versioniert) |

## 1. Struktur nach dem Prüftermin

| Pfad | Inhalt |
|---|---|
| `LIESMICH.md`, `pruefliste.md`, `rueckmeldung_vorlage.md` | bereits vorhanden |
| `rueckmeldung.md` | ausgefülltes Formular aus der Prüfumgebung |
| `bilder/` | Aufnahmen mit den Dateinamen der Prüfliste |
| `skalierung_vorher.txt`, `skalierung_nachher.txt` | Ausgaben von `4_skalierung_anzeigen.ps1` |
| `mosquitto_s4.log.txt` | Broker-Protokoll als Beleg für G8, nach Durchsicht auf persönliche Pfade |
| `SHA256SUMS.txt` | Prüfsummen aller Nachweisdateien |

## 2. Regeln

- Nur Testdaten; keine persönlichen Pfade, Benutzernamen oder fremden Fenster.
- Der Auftraggeber bewertet. Claude Code ordnet die Ergebnisse zu und dokumentiert sie.
- **Byte-genaue Speicherung:** In `.gitattributes` gilt seit dem 11.12.2026 `docs/arbeitspakete/nachweise/S4/** -text`.
  Geprüft mit `git check-attr` und in einem Wegwerf-Klon: Dateien mit CRLF blieben hier byte-gleich; eine Kontrolldatei
  ausserhalb wurde wie bisher normalisiert.
- `.gitignore` schliesst Datenbanken (`*.db`) auch hier aus; sie werden nicht abgelegt.
- Versionierung erst nach dem Prüftermin und nach Freigabe.

## 3. Stand

| Prüfung | Stand |
|---|---|
| S4 / OP-1: 150 %, 125 %, 100 % für Dozenten-Anwendung und Bridge | offen |
| OA-4 B1: waagrechter Bildlauf | vorläufig offen: «In der automatischen Vorprüfung kein Fehler reproduziert; manuelle Sichtprüfung bei der vorgesehenen Skalierung ausstehend.» |
| OA-4 G8: Knopfzustand | offen |

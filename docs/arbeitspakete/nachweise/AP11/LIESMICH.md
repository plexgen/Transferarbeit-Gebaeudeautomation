# Nachweise AP11

Rohdaten zum [AP11-Protokoll](../../AP11_qualitaetssicherung.md) vom 11.12.2026.

| Pfad | Inhalt |
|---|---|
| `T0/`, `T2a/`, `T2b/` | Testausgaben je Durchgang; `exit.txt` mit den Exit-Codes |
| `pip_list.txt` | installierte Pakete der Testumgebung |
| `vorpruefung_bridge.json`, `vorpruefung_dozent.json` | Messwerte der S4-Vorprüfung; kein Ersatz für die Sichtprüfung |
| `werkzeug/` | verwendete Skripte |
| `SHA256SUMS.txt` | Prüfsummen aller Dateien ausser dieser und sich selbst |

- Benutzername und OneDrive-Ordner sind durch Platzhalter ersetzt, Zeilenenden auf LF vereinheitlicht. Sonst sind die
  Ausgaben unverändert. Die Fehlertexte in `gui_selbsttest.txt` gehören zu absichtlich herbeigeführten Fehlern.
- In `.gitattributes` gilt seit dem 11.12.2026 `docs/arbeitspakete/nachweise/AP11/** -text`. Git verändert deshalb die
  Zeilenenden nicht, und die Prüfsummen stimmen auch nach dem Auschecken.

Prüfen in Git Bash, in diesem Ordner: `sha256sum -c --quiet SHA256SUMS.txt`

# Abschluss-Checkliste der Transferarbeit

| | |
|---|---|
| **Stand** | 29.12.2026, Grundlage `2874c7b` (`main` = `origin/main`); zuvor 11.12.2026 (`3cafb4f`) |
| **Zweck** | alles, was bis zur Abgabe noch zu tun ist, an einem Ort. Einzelheiten stehen in den verlinkten Dokumenten |
| **Termine** | interne Abgabe 15.01.2027, Abgabe 17.01.2027 |

Ein Punkt ohne Haken ist **offen**. Was nicht geprüft wurde, gilt nie als bestanden. «Fachlich dokumentiert» heisst
nicht «formell abgenommen».

| Kürzel | Wer oder was nötig ist |
|---|---|
| **[1]** | Claude Code allein |
| **[2]** | Auftraggeber: Bedienung, Urteil, Entscheid oder persönliche Angabe |
| **[3]** | zusätzlich KNX Virtual, ein weiterer Rechner oder das Schulnetz |

## 0. Erledigt seit 11.12.2026

| ☑ | Punkt | Ergebnis | Beleg |
|---|---|---|---|
| ☑ | Push von `3cafb4f` | gepusht am 28.12.2026 zusammen mit `4b1ff61` | Git |
| ☑ | Prüftermin S4 | 28.12.2026: **bestanden mit Befund** (fünf Befunde) | [nachweise/S4/](../arbeitspakete/nachweise/S4/LIESMICH.md) |
| ☑ | OA-4 B1 und G8 | B1 nicht auslösbar, vom Auftraggeber als erledigt entschieden; G8 bestanden | AP5.2-Protokoll Kap. 8b |
| ☑ | E-R-12 | angenommen: Unschärfe der Bridge als bekannte Einschränkung, keine Codeänderung | `einschraenkungen.md` |
| ☑ | Q-4, Q-8 | Q-4 K3; Q-8 durch Ablage erledigt, kein weitergehender Funktionsnachweis | AP11-Protokoll Kap. 4a |
| ☑ | BA-1 bis BA-12 | erstellt, freigegeben (MN-1), in `dozent.md` und `bridge.md` eingebunden (`2874c7b`) | [bilder/LIESMICH.md](../bedienung/bilder/LIESMICH.md) |
| ☑ | IV-9 | Sichtprüfung mit Testdaten am 28.12.2026; als ausreichend entschieden | AP12-Protokoll Kap. 3c |
| ☑ | IV-6 (Version) | KNX Virtual 2.6.1.0; Umfang «Version genügt» entschieden | AP12-Protokoll Kap. 3c |
| ☑ | AP5.2-OA-4, AP5.3-OP-1 | erledigt | AP5.2 Kap. 8b, AP5.3 Kap. 7 |
| ☑ | Protokolle AP11 und AP12 | fachlich dokumentiert (29.12.2026) | [AP11](../arbeitspakete/AP11_qualitaetssicherung.md), [AP12](../arbeitspakete/AP12_dokumentation.md) |
| ☑ | E-R-6, E-R-7, E-R-9 | Grenzen belassen (29.12.2026) | Planung Kap. 2.0 |
| ☑ | E-R-14 | Transferbericht ausserhalb des Repositorys; lokaler Entwurf mit persönlichen Angaben wird nicht committet | Planung Kap. 2.0 |
| ☑ | E-R-16 | AP10 am 29.12.2026 erneut beurteilt: bleibt zurückgestellt | Planung Kap. 2.0 |

## 1. Reihenfolge

| Schritt | Was | Wer | Hängt ab von |
|---|---|---|---|
| 1 | Commit der nachgeführten Protokolle und Planungsdateien (ohne `Transferbericht_Entwurf.md`) | [2] gibt frei, [1] führt aus | – |
| 2 | S4-Befunde 2, 3 und 5 einordnen (K2 oder K3), sobald entschieden | [2], dann [1] | – |
| 3 | Abnahme AP11 und AP12 (Kapitel 3) | [2] | 2 für V-AP11-2 |
| 4 | Transferbericht fertigstellen (Kapitel 5) | [1], [2] | Persönliches ab sofort; O4 nach 5 |
| 5 | Letzte Prüfungen und Schlussabnahme (Kapitel 3 und 6) | [1], [2] | 3 |
| 6 | Commit, Tag, Push, Abgabe | [2] gibt frei, [1] führt aus | 5 |

## 2. Noch nachzuführen [1]

- ☐ Nach der Einordnung der S4-Befunde 2, 3 und 5: AP11-Protokoll Kap. 4a und 7 (V-AP11-2, V-AP11-3),
  `einschraenkungen.md`, README, `CLAUDE.md`, diese Checkliste
- ☐ Nach den Abnahmen: Status in den Protokollen AP11 und AP12, README, `CLAUDE.md`, Planung Kap. 0.0 und 1.1
- ☐ Transferbericht: Ergebnisse O1 bis O5 (Kapitel 5)

## 3. Abnahmen und Entscheide [2]

| ☐ | Abnahme oder Entscheid | Grundlage | Voraussetzung |
|---|---|---|---|
| ☐ | Einordnung S4-Befunde 2, 3, 5 | AP11-Protokoll Kap. 4a (je Befund die fehlende Angabe) | – |
| ☐ | AP11 Qualitätssicherung | [Protokoll](../arbeitspakete/AP11_qualitaetssicherung.md), V-AP11-1 bis -7; V-AP11-2 derzeit teilweise | Einordnung oder Abnahme mit offenem V-AP11-2 |
| ☐ | AP12 Dokumentation | [Protokoll](../arbeitspakete/AP12_dokumentation.md), V-AP12-1 bis -7 erfüllt | – |
| ☐ | AP1.1 Machbarkeit pywebview | [Protokoll](../arbeitspakete/AP1.1_pywebview.md) | Schlussabnahme (E-R-11) |
| ☐ | AP2.1 Architektur und Zeitplan | [Protokoll](../arbeitspakete/AP2.1_architektur.md); Zeitplan überholt | Schlussabnahme |
| ☐ | AP3 Grundlagenmodule | [Protokoll](../arbeitspakete/AP3_grundlagenmodule.md) | Schlussabnahme |
| ☐ | AP4 Simulator | [Protokoll](../arbeitspakete/AP4_simulator.md); [Planung](Restarbeitsplanung_Abschluss_Transferarbeit.md) 2.7 | Schlussabnahme |
| ☐ | AP7.4 Kanäle und Lebenszyklus | [Protokoll](../arbeitspakete/AP7_4_kanaele_lebenszyklus.md); durch AP7.5 bis AP9 mitgeprüft | Schlussabnahme |
| ☐ | E-R-3 Ist-Aufwand ab 08.12.2026 | nur aus belastbaren Zeitaufzeichnungen, sonst «noch nicht erfasst» | – |
| ☐ | E-R-15 Git-Tag | Name `v1.0.0` vorgeschlagen; Erstellung nicht freigegeben | Abnahmecommit |
| ☐ | A-7 Ordner `C:\GA-Bilder\` | vorerst nicht löschen | nach der Abgabe |
| ☐ | **Schlussabnahme** | [Planung](Restarbeitsplanung_Abschluss_Transferarbeit.md) Kapitel 9 (SA-1 bis SA-5); AP10 zurückgestellt bestätigen | alle oberen Zeilen |

## 4. Bewusst ungeprüft

Einzelheiten: [installation.md](../bedienung/installation.md), Kapitel 9. Keiner dieser Punkte verhindert die Abgabe;
was nicht geprüft ist, bleibt als ungeprüft dokumentiert.

| Nr. | Was | Nötig |
|---|---|---|
| IV-1 | Python mit Tcl/Tk neu installieren | [3] Rechner ohne Python |
| IV-2 | Projekt von GitHub klonen | [3] zweiter Rechner |
| IV-5 | Mosquitto installieren, Firewall | [3] Schulnetz, Administratorrechte |
| IV-6 (Rest) | Installation von KNX Virtual und Laden des Testprojekts | [3] KNX Virtual |
| IV-7 | Start ohne WebView2 | [3] Rechner ohne WebView2 |
| IV-8 / E1 | Betrieb mit mehreren PCs | [3] zweiter PC; bleibt **nicht nachgewiesen** (E-R-10) |
| IV-10 | Windows 10 | [3] Rechner mit Windows 10 |
| G1 | zwei KNX-Tunnel gleichzeitig | nicht nachweisbar mit KNX Virtual |

## 5. Transferbericht

Der Transferbericht liegt ausserhalb des Repositorys (E-R-14). Die lokale Datei
[Transferbericht_Entwurf.md](Transferbericht_Entwurf.md) enthält persönliche Angaben und wird **nicht** committet.

**Persönliche Angaben [2]:**

| ☐ | Nr. | Kapitel | Inhalt |
|---|---|---|---|
| ☑ | A1 | 1 | Name, Klasse, Zeitraum, Funktion: eingetragen am 11.12.2026 |
| ☐ | A2 | 2 | Wie sich die Probleme im Unterricht zeigten |
| ☐ | A3 | 4.3 | Aufwand für das Prüfen; abgelehnte oder geänderte Vorschläge |
| ☐ | A4 | 5.1 | Auswahl von ein bis zwei Bildern (BA-1 bis BA-12 liegen vor) |
| ☐ | A5 | 7.3 | Nutzen für den eigenen Unterricht |
| ☐ | A6 | 8 | Stunden ab 08.12.2026, sofern aufgezeichnet (E-R-3) |
| ☐ | A7 | 8 | Gründe für die Budgeterhöhungen |
| ☐ | A8 | 9 | persönliche Reflexion |
| ☐ | A9 | 10.3 | Schlusswort |

**Ergebnisse [1]:**

| ☐ | Nr. | Kapitel | Inhalt | Stand |
|---|---|---|---|---|
| ☐ | O1 | 6.3, 7.2 | Ergebnis S4/OA-4 | liegt vor (28.12.2026); in den Bericht übernehmen |
| ☐ | O2 | 7.1, 7.2 | AP11 | fachlich dokumentiert; Abnahme ausstehend |
| ☐ | O3 | 7.1, 7.2 | AP12 | fachlich dokumentiert; Abnahme ausstehend |
| ☐ | O4 | 4.1, 7, 10.1 | Ergebnis der Schlussabnahme, Stand der Pakete | wartet auf Kapitel 3 |
| ☐ | O5 | Anhang | Bezeichnung des Abgabestands | wartet auf Kapitel 6 |

**Zum Schluss:**

- ☐ [2] Gliederung und Umfang mit den Vorgaben des Seminars abgleichen. Claude Code liest `bewertung/` nicht
- ☐ [1] Datumsangaben und Zahlen nachführen; keine Platzhalter und kein Entwurfshinweis mehr im Text
- ☐ [2] Bericht durchlesen und freigeben

## 6. Letzte Prüfungen und Abgabe

| ☐ | Wer | Prüfung | Erwartet |
|---|---|---|---|
| ☐ | [1] | `git status --short src tests config original .gitignore "requirements*.txt"` | leer, sofern keine Korrektur freigegeben wurde |
| ☐ | [1] | `git diff --stat 051a377 -- src tests config original` | leer: Der Abgabestand ist derselbe, der in AP11 geprüft wurde. Sonst Tests zweimal wiederholen |
| ☐ | [1] | SHA-256 der ETS-Datei | `f24b546c909027acc7635f65664ad669591d2ca2b562be7e075c159930c1b4b2` |
| ☐ | [1] | Sammelprüfsumme `bewertung/` | `c27a9b1d2e48926f9ba0344b4ea9efeeb5748f07392d59cabb7f72ef035de961` |
| ☐ | [1] | Prüfsummen der Nachweise (`SHA256SUMS.txt` in AP7.7, AP9, AP11 und S4) | alle gültig |
| ☐ | [1] | Links, Schreibweise, persönliche Pfade in der Dokumentation | keine neuen Befunde |
| ☐ | [1] | README, `CLAUDE.md`, Protokolle und Planung nachführen | Status überall gleich |
| ☐ | [1] | Liste der Dateien für den Commit vorlegen; `bewertung/` und `Transferbericht_Entwurf.md` sind nicht dabei | nur gewollte Dateien |
| ☐ | [2] | Commit freigeben | – |
| ☐ | [2] | Git-Tag freigeben (E-R-15, Vorschlag `v1.0.0`) | Tag auf dem Abnahmecommit |
| ☐ | [2] | Push freigeben | danach `main` = `origin/main`, Tag auf GitHub |
| ☐ | [2] | Transferbericht abgeben | intern 15.01.2027, endgültig 17.01.2027 |

# Restarbeits- und Abschlussplanung der Transferarbeit

| | |
|---|---|
| **Stand** | 29.12.2026 (Kapitel 0.0 und 2.0); Kapitel 0 A bis E: 11.12.2026; übrige Kapitel 09.12.2026 mit Nachträgen |
| **Ausgangsbasis** | Commit `051a377` (AP9-Abschluss, letzter Stand des Programmcodes). Aktuell `2874c7b` (28.12.2026), `main` = `origin/main`; `3cafb4f` und `4b1ff61` sind gepusht |
| **Grundlagen** | [Bestandsaufnahme nach AP9](Bestandsaufnahme_nach_AP9_und_MultiProtokoll_Perspektive.md) (geprüft); `README.md`; `CLAUDE.md` Abschnitte 7 und 8; Zeitplan [AP2.1](../arbeitspakete/AP2.1_architektur.md); Protokolle unter `docs/arbeitspakete/` |
| **Art** | zentrale Planung bis zur Abgabe. Sie legt **keine** Auftraggeberentscheide fest und gibt kein Arbeitspaket frei |
| **Status** | vom Auftraggeber geprüft (09.12.2026). **Nachtrag 09.12.2026** (Folgeauftrag «Dokumentation vorbereiten und Restarbeiten weiterführen»): Herkunft der 15 AT geklärt (Kap. 2.4), Empfehlungen vertieft (Kap. 2.5), weitere Abweichungen (Kap. 2.6), S4-Prüfumgebung vorbereitet (Kap. 4.3), AP11-0 und AP12-0/AP12-1 erstellt (Kap. 5.5, 6.3). **Nachtrag 2, 09.12.2026** (Folgeauftrag «AP12-1b und Dokumentationsarbeiten fortsetzen»): Entscheide des Auftraggebers eingetragen (Kap. 2.0), AP12-1b durchgeführt (Kap. 6.3), AP7.4f-5-Widerspruch bereinigt und AP4-Empfehlung ergänzt (Kap. 2.6, 2.7), Budget nachgeführt (Kap. 7). **Nachtrag 3, 11.12.2026** (Folgeauftrag «AP12 fortsetzen und AP11 für die Durchführung vorbereiten»): Entscheide (Kap. 2.0), Korrekturen zu S4 (Kap. 4.3, 4.4), AP11-Regeln (Kap. 5.0), Stand AP12 (Kap. 6.3), nächste Schritte (Kap. 11). **Nachtrag 4, 11.12.2026** (Folgeauftrag «AP11 autonom durchführen …»): S4/OA-4 verschoben, AP11 ohne S4 durchgeführt, tatsächlicher Stand in Kap. 0. **Nachtrag 5, 11.12.2026:** Abgleich mit `3cafb4f`; alle offenen Punkte stehen in der [Abschluss-Checkliste](Abschluss_Checkliste.md) **Nachtrag 4, 29.12.2026** (Aufträge «Etappe 3 – Teil 1» und «Etappe 3 – AP11/AP12 weiterbearbeiten»): Ergebnisse des Prüftermins vom 28.12.2026 und Entscheide vom 28. und 29.12.2026 eingetragen (Kap. 0.0, 1.1, 2.0, 7.2, 9); AP10 erneut beurteilt (Kap. 2.0) |

Kennzeichnung:
- **[Beleg]:** Projektunterlagen, Quellcode, Git oder Messung am Testrechner.
- **[Einschätzung]:** eigene Bewertung.
- **[Entscheid offen]:** dem Auftraggeber vorbehalten.

Aufwandsangaben in Arbeitstagen (AT). **Plan** = Zeitplan AP2.1, **Restschätzung** = neue Schätzung dieser Planung,
**Ist** = tatsächlich erfasster Aufwand. Die drei Werte werden nie miteinander verrechnet.

Die OP-Nummern sind je Protokoll vergeben. Gleiche Nummern bedeuten in verschiedenen Paketen Verschiedenes, zum
Beispiel AP5.3-OP-2 (Bedienungsanleitung, erledigt) und AP7.7-OP-2 (G1). Diese Planung nennt deshalb immer das
Paket.

---

## 0. Tatsächlicher Stand (29.12.2026)

Dieses Kapitel geht den übrigen vor. Was konkret noch zu tun ist, steht in der
[Abschluss-Checkliste](Abschluss_Checkliste.md).

### 0.0 Nachtrag 29.12.2026

| Punkt | Stand | Beleg |
|---|---|---|
| S4/OA-4 | **durchgeführt 28.12.2026:** S4 bestanden mit Befund (fünf Befunde); OA-4 B1 nicht auslösbar und erledigt, G8 bestanden; E-R-12 angenommen, keine Codeänderung | [nachweise/S4/](../arbeitspakete/nachweise/S4/LIESMICH.md), `4b1ff61` |
| BA-1 bis BA-12 | erstellt, freigegeben, eingebunden | [bilder/LIESMICH.md](../bedienung/bilder/LIESMICH.md), `2874c7b` |
| IV-9 | erledigt (Sichtprüfung mit Testdaten, als ausreichend entschieden) | [AP12-Protokoll](../arbeitspakete/AP12_dokumentation.md) 3c |
| IV-6 | teilweise: Version KNX Virtual 2.6.1.0; Installation und Laden ungeprüft | AP12-Protokoll 3c |
| AP11 | **fachlich dokumentiert, Abnahme ausstehend;** V-AP11-2 teilweise: S4-Befunde 2, 3 und 5 noch nicht klassifiziert | [AP11-Protokoll](../arbeitspakete/AP11_qualitaetssicherung.md) 4a, 7 |
| AP12 | **fachlich dokumentiert, Abnahme ausstehend;** V-AP12-1 bis -7 erfüllt | AP12-Protokoll 3c |
| AP5.2-OA-4, AP5.3-OP-1 | erledigt | AP5.2 Kap. 8b, AP5.3 Kap. 7 |
| Programmcode | seit `051a377` unverändert; die Regression aus AP11 gilt weiter | `git diff 051a377 2874c7b -- src tests config original` leer |
| Weiterhin ungeprüft | IV-1, IV-2 (Klon von GitHub), IV-5, IV-7, IV-8 / E1, IV-10, IV-6 Installation und Laden | `installation.md` 9 |
| Offen beim Auftraggeber | Einordnung der S4-Befunde 2, 3 und 5; Abnahme AP11 und AP12; Schlussabnahme mit E-R-11; E-R-3 (Ist-Aufwand); Freigabe des Tags (E-R-15); persönliche Teile des Transferberichts; A-7 | Kap. 2.0, Checkliste |

Die Abschnitte A bis E zeigen den Stand vom 11.12.2026.

### Stand vom 11.12.2026 (Abschnitte A bis E)

### A. Autonom erledigt

| Arbeit | Ergebnis | Beleg |
|---|---|---|
| AP11 Regression T-0, T-2a, T-2b | je 1335 Tests OK, GUI-Selbsttest 103/103, `pip check` ohne Befund | [AP11-Protokoll](../arbeitspakete/AP11_qualitaetssicherung.md) 3 |
| AP11 Fehlerbehebung | kein Fehler, der eine Korrektur verlangte; keine Codeänderung | AP11-Protokoll 1, 5 |
| AP11 Mängel Q-1 bis Q-14 | bewertet; offen nur Q-4, Q-8, Q-13 | AP11-Protokoll 4 |
| Vorprüfung S4/OA-4 | Fenstermasse gemessen; ersetzt die Sichtprüfung nicht | AP11-Protokoll 6 |
| AP12 Anleitungen | inhaltlich vollständig, nach AP11 abgeglichen | [AP12-Protokoll](../arbeitspakete/AP12_dokumentation.md) 3b |
| Transferbericht | Sachkapitel als Entwurf | [Transferbericht_Entwurf.md](Transferbericht_Entwurf.md) |

### B. Manuell noch offen

| Prüfung | Nötig | Blockiert |
|---|---|---|
| S4/OA-4 (verschoben) | Auftraggeber, etwa 1 bis 1,5 Stunden | Abschluss AP11, E-R-12; in AP12 die S4-Befunde (V-AP12-3) |
| Aufnahmen BA-1 bis BA-12 und Sichtfreigabe | Auftraggeber; zwei davon mit KNX Virtual | Abschluss AP12 |
| IV-6, IV-9 (Sichtprüfung) | Auftraggeber | nichts; sonst als ungeprüft dokumentiert |
| IV-1, IV-2, IV-5, IV-7, IV-8 (E1), IV-10 | weitere Rechner, Schulnetz | nichts; sonst als ungeprüft dokumentiert |
| Schlussabnahme | Auftraggeber | Abgabe |

### C. Entscheide des Auftraggebers

| Nr. | Frage | Empfehlung |
|---|---|---|
| S4-Termin | Wann? | bis 08.01.2027, damit vor der internen Abgabe (15.01.2027) Zeit für AP11 und AP12 bleibt |
| OA-4 B1 | **entschieden 11.12.2026:** vorläufig offen | «In der automatischen Vorprüfung kein Fehler reproduziert; manuelle Sichtprüfung bei der vorgesehenen Skalierung ausstehend.» |
| E-R-12 | Bridge-Anzeige korrigieren oder dokumentieren? | nach S4 |
| `-text`-Regel für `nachweise/AP11/` | **entschieden und umgesetzt 11.12.2026** | nur dieser Pfad, geprüft |
| Versionierung | Commit der Dokumentation seit 09.12.2026: **erledigt 11.12.2026** (`3cafb4f`). Push: **nicht freigegeben** | Push nach Ihrer Freigabe |
| E-R-3 | Ist-Aufwände ab 08.12.2026 | Angabe in Stunden |
| E-R-14, E-R-15 | Ablage des Transferberichts, Git-Tag | wie in Kap. 2.1 |

### D. Nicht nachweisbar mit den vorhandenen Mitteln

| Punkt | Grund |
|---|---|
| E1 / IV-8: Betrieb mit mehreren PCs | nur ein PC |
| G1: zwei KNX-Tunnel gleichzeitig | Grenze von KNX Virtual |
| V-AP9-8: genau ein Telegramm je Befehl | kein Busmonitor |
| P6: DPT 5.003 | mit der Testanlage nicht prüfbar (E27) |
| Ü-4: Bridge auf Full-HD-Bildschirm mit Skalierung | kein solcher Bildschirm |

### E. Zeitplan bis zur Abgabe [Einschätzung]

| Zeitraum | Autonom möglich | Manuell nötig |
|---|---|---|
| bis 18.12.2026 | – | S4/OA-4, falls möglich; Entscheid über den Push |
| 21.12.2026–08.01.2027 | Auswertung S4, Abschluss AP11 und AP12 | spätester S4-Termin, Aufnahmen, persönliche Teile des Berichts |
| 11.–13.01.2027 | Abnahmeliste, Nachträge | Schlussabnahme |
| 15.01.2027 | – | interne Abgabe |

## 1. Aktueller Projektstatus

### 1.1 Arbeitspakete

| AP | Inhalt | Status [Beleg] |
|---|---|---|
| AP0, AP0.1 | Analyse, Struktur, Umgebung | abgeschlossen |
| AP1.1 | Machbarkeit pywebview | «technisch erfolgreich»; **formale Freigabe offen** |
| AP1.2, AP1.3, AP1.4 | Machbarkeit SQLite, JS→Python→SQLite, paho/xknx/EXE | abgeschlossen (K4 in AP7.5e5/AP7.6 nachgewiesen) |
| AP2, AP2.1 | Architektur, Entscheide, Zeitplan | Entscheide E1–E36 getroffen; AP2.1 **formale Freigabe offen**; Zeitplan (15 AT) überholt |
| AP3 | Grundlagenmodule | ausgeführt, versioniert; **formale Freigabe offen** |
| AP4 | Simulator für zehn Teams | umgesetzt, versioniert; **formale Freigabe offen** (Kap. 2.7) |
| AP5, AP5.2, AP5.3 | Prozessverwaltung, Dozenten-Verwaltung, MQTT-Monitor | abgeschlossen; OA-4 und S4 erledigt am 28.12.2026 (Nachtrag 29.12.2026); OA-3 ist bekanntes Verhalten (E-R-8) |
| AP5.3-OP-2 | Bedienungsanleitung Dozenten-Anwendung | abgeschlossen |
| AP6 | Mapping-Verwaltung | abgeschlossen (A7 akzeptiertes Restrisiko) |
| AP7.0c–AP7.3 | Detailkonzept, Bridge-Grundlagen, Engine, Konfiguration | abgenommen |
| AP7.4 | Kanäle, Sendewerk, Vermittler, Lebenszyklus | umgesetzt und versioniert; Abnahmestand je Etappe; **Gesamtfreigabe formal offen** |
| AP7.5 | Bridge-Oberfläche | abgeschlossen (technische Schulden dokumentiert, Kap. 11 des Protokolls) |
| AP7.6 | reale KNX-Integration | abgeschlossen mit dokumentierter Regressionseinschränkung (K18) |
| AP7.7 | Mehrteambetrieb, S1, S2 | abgeschlossen mit dokumentierter Einschränkung G1 |
| AP8 | KNX-Aktorzustände | abgeschlossen |
| **AP9** | Integrations- und Gesamttest | **abgeschlossen** (Freigabe 08.12.2026, `051a377`); V-AP9-8 erfüllt mit Einschränkung (kein Busmonitor-Nachweis); Nachweisgrenzen G1/E1 bleiben |
| **AP11** | Qualitätssicherung und Fehlerbehebung | **autonomer Teil durchgeführt** (11.12.2026); Abschluss nach S4 (Muss). **Stand 29.12.2026:** fachlich dokumentiert, Abnahme ausstehend; V-AP11-2 teilweise (S4-Befunde 2, 3, 5 noch nicht klassifiziert) |
| **AP12** | Installations- und Bedienungsdokumentation | **in Arbeit**, inhaltlich vollständig; Aufnahmen und Abnahme offen (Muss). **Stand 29.12.2026:** fachlich dokumentiert, Abnahme ausstehend; V-AP12-1 bis -7 erfüllt |
| AP10 | EXE-Builds | zurückgestellt (Kann); am 29.12.2026 erneut beurteilt: bleibt zurückgestellt (Kap. 2.0, E-R-16) |

### 1.2 Soll-Ziele S1–S6

S1, S2, S3, S5 und S6 sind erfüllt [Beleg: AP7.7, AP5.2, AP5.3]. **S4 (DPI- und Fensterprüfung beider Oberflächen)
ist offen.** Geprüft ist bisher nur der MQTT-Monitor bei 100 % (AP5.3 Kap. 10, M6).

### 1.3 Bleibende Einschränkungen (nicht als erledigt zu führen)

| Punkt | Art | Herkunft |
|---|---|---|
| AP7.7-OP-2 / G1, AP7.7-OP-9a | zwei gleichzeitige KNX-Tunnel auf einem KNX Virtual: real nicht bestanden bzw. nicht nachweisbar | AP7.7, AP9 Kap. 9 |
| F1 / AP7.7-OP-9b | gleichzeitige Rückmeldung an zwei Teams nur offline | AP7.7, AP9 |
| AP7.7-OP-9c / E1 | Mehr-PC-Betrieb ist eine Annahme | AP7.7 Kap. 10.4, AP9 |
| V-AP9-8 | «genau ein Telegramm je Befehl» nur indirekt nachgewiesen | AP9 Kap. 6.1 |
| AP7.7-OP-4 | Einzelinstanz nur je PC | AP7.7 |
| AP6 A7 | akzeptiertes Restrisiko | AP6 |
| P6 | DPT 1.007, 3.007 und 5.001 teilweise, 5.003 nicht prüfbar | Entscheidungsprotokoll |

### 1.4 Übergaben

Stand 11.12.2026: AP7.7-OP-6 und -OP-7 in AP11 bewertet und dokumentiert (Q-1, Q-2), keine Codeänderung; AP7.7 Kap. 10.6
erledigt.

| Punkt | an | Inhalt |
|---|---|---|
| AP7.7-OP-6 | AP11 | Docstring `common/einzelinstanz.py` («dort noch nicht eingebunden») |
| AP7.7-OP-7 | AP11 | falsch dargestellte Umlaute auf der Windows-Konsole |
| AP7.7 Kap. 10.6 | AP12 | veralteter Satz «ein Push ist nicht freigegeben» |

---

## 2. Offene Entscheidungen und formale Punkte

### 2.0 Stand der Entscheide (09., 11., 28. und 29.12.2026)

| Nr. | Stand | Inhalt des Entscheids |
|---|---|---|
| E-R-1 | **entschieden** | Budgetbasis 28 AT ab 07.12.2026, höchstens 30 AT technisch; 15 AT aus E14 überholt |
| E-R-2 | **entschieden** | 1 AT = 8,0 Stunden |
| E-R-3 | **offen** | Ist-Aufwand nur aus belastbaren Zeitaufzeichnungen, sonst «noch nicht erfasst» (Regel entschieden; Angaben fehlen) |
| E-R-4 | **entschieden** | Transferbericht innerhalb der 28 AT, aber separat ausgewiesen |
| E-R-5 | **ausdrücklich nicht freigegeben** | `.gitignore` bleibt unverändert; `bewertung/` wird nicht angetastet |
| E-R-8 | **entschieden** | OA-3 funktional nicht ändern, nur dokumentieren (umgesetzt in `dozent.md` 5.3 und `einschraenkungen.md`) |
| E-R-10 | **entschieden** | E1 bleibt als nicht nachgewiesen dokumentiert |
| E-R-12 | **entschieden** (28.12.2026) | annehmen: Unschärfe der Bridge bei 125 und 150 % als bekannte Einschränkung dokumentieren, keine Codeänderung |
| E-R-13 | **entschieden** | Ordner `docs/arbeitspakete/nachweise/S4/` und `docs/bedienung/bilder/` dürfen angelegt werden (je mit `LIESMICH.md` angelegt) |
| E-R-11 | **entschieden** (11.12.2026) | formale Freigaben (AP1.1, AP2.1, AP3, AP4, AP7.4) gesammelt bei der Schlussabnahme |
| Q-2 | **entschieden** (11.12.2026) | Option a: nur dokumentieren, Abhilfe `PYTHONIOENCODING=utf-8`; keine Codeänderung |
| Q-14 | **entschieden** (11.12.2026) | direkte Versionen dokumentieren, Hinweis auf nicht festgelegte Folgeabhängigkeiten; keine vollständige Fixierung ohne gesonderte Freigabe |
| AP11, geschützte Bereiche | **entschieden** (11.12.2026) | Fehler nur dokumentieren und übergeben |
| `-text`-Regel für `nachweise/S4/` | **entschieden und umgesetzt** (11.12.2026) | nur dieser Pfad, geprüft |
| E-R-6, E-R-7, E-R-9, E-R-14 bis E-R-16 | **offen** (Stand 11.12.2026) | Empfehlungen unverändert (Kap. 2.1). E-R-6 und E-R-7 sind nach der AP11-Regel faktisch zurückgestellt |
| E-R-6, E-R-7, E-R-9 | **entschieden** (29.12.2026) | bisherige Grenzen beibehalten (F2/F3, `--basis`, reiner Netzunterbruch); in `einschraenkungen.md` dokumentiert |
| E-R-14 | **entschieden** (29.12.2026) | Transferbericht ausserhalb des Repositorys; der lokale Entwurf mit persönlichen Angaben wird nicht committet und nicht veröffentlicht |
| E-R-15 | **teilweise** (29.12.2026) | Tagname `v1.0.0` vorgeschlagen; Erstellung und Push des Tags noch **nicht freigegeben** |
| E-R-16 | **vor der Abgabe erneut beurteilen** (29.12.2026); Beurteilung siehe unten | AP10 bleibt vorerst zurückgestellt |
| S4-Befunde 2, 3, 5 | **vorerst nicht klassifizieren** (29.12.2026) | V-AP11-2 bleibt teilweise; Angaben für die Einordnung: AP11-Protokoll Kap. 4a |
| Q-8 / B-150-dlg | **entschieden** (29.12.2026) | als abgelegt akzeptiert; kein weitergehender Funktionsnachweis |
| IV-6 (OF-3) | **entschieden** (29.12.2026) | Version 2.6.1.0 genügt für den Versionsnachweis; Installation und Laden bleiben ungeprüft |
| IV-9 (OF-4) | **entschieden** (29.12.2026) | Sichtprüfung mit Testdaten genügt |
| E-R-3 | weiterhin **offen** (29.12.2026) | Ist-Aufwand ab 08.12.2026 noch nicht erfasst; keine Schätzung |
| Lokale Planungsdateien | **entschieden** (29.12.2026) | nach der Nachführung gezielt für einen eigenen Commit vorbereiten; ohne `Transferbericht_Entwurf.md` |
| A-7 | **entschieden** (29.12.2026) | `C:\GA-Bilder\` vorerst nicht löschen |

**Beurteilung AP10 (E-R-16), 29.12.2026 [Einschätzung]:** AP10 ist ein Kann-Ziel. Nach `CLAUDE.md` 7 kommen optionale
Funktionen erst in Frage, wenn die Muss-Ziele zuverlässig erfüllt sind, und nur nach Freigabe. Die Muss-Pakete AP11
und AP12 sind fachlich dokumentiert, aber nicht abgenommen; V-AP11-2 ist teilweise erfüllt. Bis zur internen Abgabe
am 15.01.2027 stehen zudem die Schlussabnahme und der Transferbericht an. Eine Umsetzung würde ausserdem eine
Paketinstallation (nur nach Freigabe, `CLAUDE.md` 3) und eine Prüfung der erzeugten Programme verlangen (Plan R7:
0,5–2,5 AT, Kap. 3). Ergebnis:
**AP10 bleibt zurückgestellt.** Eine neue Entscheidung ist nicht nötig; die Bestätigung gehört zur Schlussabnahme
(SA-1: «Kann-Ziele (AP10 zurückgestellt)»). Aus dieser Beurteilung folgt keine Arbeit.

E-R-5 und E-R-10 (E1) hat der Auftraggeber am 11.12.2026 bestätigt. Die Kapitel 2.1 bis 2.5 zeigen den Stand vor den
Entscheiden.

### 2.1 Entscheide, die Ihre Zustimmung erfordern

| Nr. | Punkt | Empfehlung | Begründung |
|---|---|---|---|
| E-R-1 | **Budgetbasis:** Der Auftrag vom 09.12.2026 nannte «verbleibende 15 AT». **Abgeklärt (Kap. 2.4):** Die Zahl stammt nur aus E14 (20.11.2026) und ist seit der Vorgabe vom 05.12.2026 überholt | bestätigen, dass die 28 AT ab 07.12.2026 und höchstens 30 AT technisch gelten (Kap. 2.4) | keine andere Quelle in Unterlagen und Git-Historie |
| E-R-2 | **Umrechnung Stunden → AT** (AP8: 3,25 h) | einen festen Wert festlegen, z. B. 1 AT = 8,0 h (oder 8,4 h nach Ihrer Arbeitszeit) | ohne Umrechnung ist der Verbrauch ab 07.12.2026 nicht bezifferbar |
| E-R-3 | **Ist-Aufwand AP9** (08.12.2026) und Bestandsaufnahme bzw. diese Planung (09.12.2026) | Angabe durch Sie, in Stunden oder AT | nur Sie kennen den tatsächlichen Aufwand |
| E-R-4 | Schliessen die 30 AT den geleisteten Aufwand ein? Zählt Dokumentationsaufwand (AP12, Transferbericht) dazu? | 30 AT nur für technische Arbeit; Transferbericht separat ausweisen, aber innerhalb der 28 AT | entspricht der Vorgabe vom 05.12.2026 (Bericht separat ausweisen) |
| E-R-5 | **D5** (AP7.7-OP-5): `bewertung/` in `.gitignore` aufnehmen | **ja**, eine Zeile `bewertung/` | verhindert versehentliches Staging; die Dateien selbst bleiben unberührt; ohne Risiko für andere Pfade |
| E-R-6 | **F2, F3** (AP7.7-OP-5): DPT 3.007 `STOP` bzw. DPT 1.007 | **zurückstellen**, als Grenze dokumentieren (AP12) | berührt das geschützte `common/dpt.py`; neue Funktion kurz vor der Abgabe |
| E-R-7 | **AP7.7-OP-3** `--basis` | **nicht umsetzen**; Umgehung in `bridge.json` in AP12 dokumentieren | neue Funktion, kein Muss oder Soll |
| E-R-8 | **OA-3** Simulatorstatus «startet …» bis etwa 20 s | **nicht umsetzen**, als bekanntes Verhalten in AP12 dokumentieren | funktional unkritisch; eine Umsetzung berührt abgeschlossene Pakete (0,5–1 AT) |
| E-R-9 | **AP7.7-OP-9d** und AP7.7 Kap. 10.5 (reiner Netzunterbruch) | **akzeptieren** | Eingriff in die Systemkonfiguration (Firewall) nötig; Wiederverbindung über T5 belegt |
| E-R-10 | **AP7.7-OP-9c / E1** (zwei PCs) | nur testen, wenn zwei PCs ohnehin verfügbar sind (0,5 AT); sonst Annahme belassen | Mehrwert für die Abnahme, aber nicht zwingend |
| E-R-11 | **Formale Freigaben AP1.1, AP2.1, AP3, AP4 (Protokoll: «abschliessende Freigabe ausstehend», README: «abgeschlossen»), AP7.4** | gesammelt in der Schlussabnahme freigeben; Nachtrag je Protokoll | die Inhalte sind durch Folgepakete und Regressionen belegt |
| E-R-12 | Bridge-Oberfläche ist **nicht DPI-aware** (Kap. 4.2); bei einer Skalierung über 100 % wird sie wahrscheinlich unscharf dargestellt | Entscheid **nach** dem S4-Prüftermin: akzeptieren und dokumentieren oder minimale Korrektur in AP11 (DPI-Awareness beim Start der Oberfläche, Änderung in `src/bridge/gui/`) | erst das tatsächliche Erscheinungsbild entscheidet über den Handlungsbedarf |
| E-R-13 | Ablage der S4-Nachweise und der AP12-Bildschirmaufnahmen in **neuen Ordnern** (`docs/arbeitspakete/nachweise/S4/`, `docs/bedienung/bilder/`) | ja | nach `CLAUDE.md` 4 brauchen neue Ordner eine Freigabe |
| E-R-14 | Ablage und Form des **Transferberichts** (im Repository oder separat) | separat ausserhalb des Repositorys, Repository nur als Anhang bzw. Verweis | `bewertung/` und Bewertungsunterlagen sind bewusst nicht versioniert |
| E-R-15 | Festhalten des Abgabestands (Git-Tag, z. B. `abgabe-transferarbeit`) | ja, Tag auf dem Abnahmecommit, Push nur nach Freigabe | eindeutiger, unveränderlicher Bezug für Bewertung und Folgeprojekt |
| E-R-16 | AP10 (Kann) | zurückgestellt lassen; nur prüfen, wenn nach AP12 und Abnahme Zeit bleibt | Muss vor Soll vor Kann |

### 2.2 Punkte, die Claude Code dokumentarisch vorbereiten kann

| Punkt | Wann |
|---|---|
| Nachführung Entscheidungsprotokoll: überholtes 15-AT-Budget kennzeichnen, Soll-Ziele S1–S6 zusammenfassen, P8-Befund und AP9-Ergebnis nachtragen; keine neuen Entscheide | AP12 oder Schlussabnahme |
| Nachträge der formalen Freigaben in AP1.1, AP2.1, AP3 und AP7.4 nach Entscheid E-R-11 | Schlussabnahme |
| AP7.7 Kap. 10.6 (Übergabe AP12) | AP12 |
| Prüfliste S4/OA-4 (Kapitel 4), Aufgabenstruktur AP11/AP12 (Kapitel 5, 6) | erledigt in diesem Dokument |
| Abnahmeliste der Schlussabnahme | Schlussabnahme |

### 2.3 Punkte, die nur mit externer oder manueller Mitwirkung erledigt werden können

| Punkt | Mitwirkung |
|---|---|
| S4-Sichtprüfung und OA-4 (B1, G8) | Bedienung und Sichturteil durch Sie; Windows-Skalierung von Hand umstellen |
| Bildschirmaufnahmen der Mapping-Verwaltung für AP12 | Claude Code kann sie automatisiert erstellen (wie in AP9); Sichtfreigabe durch Sie |
| AP7.7-OP-9c / E1 (optional) | zweiter PC mit KNX Virtual |
| Ist-Aufwände (E-R-2, E-R-3) | Ihre Angaben |
| Transferbericht | Verfassen durch Sie; Claude Code kann zuliefern |

---

### 2.4 Herkunft der «15 AT» (Abklärung 09.12.2026) [Beleg]

| Quelle | Inhalt | Art |
|---|---|---|
| Entscheidungsprotokoll E14, Commit `88a4ed3` (20.11.2026) | «Das Gesamtzeitbudget beträgt 15 Arbeitstage. Bisher sind 0,25 Arbeitstage verbraucht, 14,75 Arbeitstage sind verfügbar.» Erhöhung von 10 auf 15 AT durch den Auftraggeber | **verbindliche Vorgabe** (Gesamtbudget), Stand 20.11.2026 |
| `AP2.1_architektur.md` | Zeitplan auf 15 AT (14,75 verplant); AP11 1,00 AT, AP12 0,50 AT | Planung auf Basis von E14 |
| `CLAUDE.md` 7 und README, Commit `d9d58c3` (06.12.2026) | neue Vorgabe des Auftraggebers vom 05.12.2026: 28 AT ab 07.12.2026, höchstens 30 AT technisch; E14 ausdrücklich als «**Überholt**» gekennzeichnet | **gültige Vorgabe** |
| Entscheidungsprotokoll | E14 noch nicht nachgeführt (in `CLAUDE.md` vermerkt) | Dokumentationslücke |
| übrige Unterlagen und Git-Historie | keine weitere Quelle für «15 AT» oder «verbleibende 15 AT» | – |

Prüfrechnung: Die Werktage vom 07.12.2026 bis 15.01.2027 ohne 25.12.2026 und 01.01.2027 ergeben genau **28**. Ab
10.12.2026 bleiben 25 Werktage. Keine dieser Rechnungen ergibt 15.

**Ergebnis:**
- «15 AT» war ein verbindliches Gesamtbudget (E14). Es ist durch die Vorgabe vom 05.12.2026 ersetzt.
- Gültig ist die Basis in `CLAUDE.md` Abschnitt 7: 28 AT ab 07.12.2026 als Planungsspielraum und höchstens
  30 AT technischer Projektaufwand.

**Empfehlung:**
- Bestätigen Sie diese Basis (E-R-1).
- Das Entscheidungsprotokoll wird in AP12-5 nachgeführt: E14 als überholt kennzeichnen, die neue Vorgabe
  festhalten.
- Diese Planung wurde nicht geändert. Die Restschätzung passt in beide Grössen (Kap. 7.3).

### 2.5 Vertiefte Empfehlungen zu E-R-2 bis E-R-5 und E-R-13

| Nr. | Empfehlung | Begründung | Folge bei Zustimmung |
|---|---|---|---|
| E-R-2 | **1 AT = 8,0 Stunden** als Umrechnung festlegen; Erfassung künftig in Stunden mit Umrechnung im README | einfache, übliche Grösse. AP8 entspräche 0,41 AT. Ein anderer Wert (z. B. 8,4 h bei 42-Stunden-Woche) ist ebenso möglich, muss aber einmal festgelegt werden | README und `CLAUDE.md` 7 erhalten eine Spalte «Ist (h)» und «Ist (AT)» |
| E-R-3 | Ist-Aufwand für 08.12.2026 (AP9) und 09.12.2026 (Bestandsaufnahme, Statusbereinigung, Planung, Folgeauftrag) nach Ihren Zeitnotizen angeben; ohne belastbare Daten bleibt «noch nicht erfasst» | keine erfundenen Aufwände | Nachtrag in README, `CLAUDE.md`, AP9-Protokoll |
| E-R-4 | 30 AT = nur technischer Aufwand (AP-Umsetzung, Tests, technische Dokumentation AP12); Transferbericht **separat** ausweisen, aber innerhalb der 28 AT | entspricht der Vorgabe vom 05.12.2026 (Bericht separat ausweisen) und vermeidet Doppelzählung | Budgettabelle mit drei getrennten Zeilen |
| E-R-5 | `.gitignore` um `bewertung/` ergänzen (eine Zeile, eigener kleiner Commit) | verhindert versehentliches Staging; ändert keine Datei in `bewertung/`; `git status` zeigt den Ordner danach nicht mehr | **erst nach Ihrer ausdrücklichen Zustimmung** |
| E-R-13 | zwei neue Ordner: `docs/arbeitspakete/nachweise/S4/` (Prüfnachweise, mit `-text`-Regel wie AP7.7/AP9, falls Rohdaten mit Prüfsummen abgelegt werden) und `docs/bedienung/bilder/` (Anleitungsbilder) | gleiche Struktur wie bisherige Nachweise; Anleitungsbilder getrennt von Prüfnachweisen | Ordner werden erst beim Ablegen der ersten Datei angelegt; eine `.gitattributes`-Regel nur mit gesonderter Freigabe |

### 2.6 Weitere Dokumentationsabweichungen (festgestellt am 09.12.2026, Stand 11.12.2026)

| Stelle | Abweichung | Vorschlag |
|---|---|---|
| `AP4_simulator.md` Statuszeile | «abschliessende Freigabe ausstehend»; README führt AP4 als «abgeschlossen» | README **bereinigt 11.12.2026**; Protokoll bleibt bis zur Schlussabnahme unverändert (E-R-11) |
| `AP7_4f5_mqtt_integration.md` Statuszeile | «noch nicht versioniert»; die Datei ist seit Commit `a9b2a2d` (29.11.2026) versioniert und auf `origin/main` | **bereinigt** (09. und 11.12.2026); ebenso `AP7_4_kanaele_lebenszyklus.md`, `AP7_5_bridge_gui.md` 13.6 (`8ce8ef8`) und `AP7_7_mehrteambetrieb.md` 10.6 (`e8f95fe`) |
| README «Entwicklungsumgebung» und `dozent.md` Kapitel 1 | verschiedene venv-Pfade (AP0.1 gegenüber `venvs\transferarbeit`) | **bereinigt 11.12.2026** (README: `%USERPROFILE%\venvs\transferarbeit`) |
| `gesamtarchitektur.md`, Entscheidungsprotokoll E14 | veralteter KNX-Nachweisstand; 15 AT nicht als überholt gekennzeichnet | **bereinigt 11.12.2026** (Nachträge) |

### 2.7 AP4: Abklärung und Empfehlung für die Schlussabnahme (09.12.2026) [Beleg]

- **Widerspruch:** Das Protokoll `AP4_simulator.md` nennt «abschliessende Freigabe ausstehend». Das README führt AP4
  als «abgeschlossen». Beide Angaben entstanden im selben Commit `05d7984` (21.11.2026); eine spätere Freigabe ist
  nirgends dokumentiert.
- **Offene Punkte aus AP4 sind inzwischen erledigt:**
  1. Start über das venv-Startprogramm gegenüber der PID-Erkennung → in AP5 gelöst (A16, A11).
  2. Wiederholte Startversuche (E18) → in AP5 umgesetzt.
  3. P8-Messung mit echtem Broker → in AP9 nachgewiesen (V-AP9-9; CPU deutlich unter dem AP4-Wert).
- **Empfehlung:** AP4 in der Schlussabnahme formal freigeben (E-R-11) und im Protokoll einen kurzen Nachtrag mit
  diesen Verweisen anbringen. Bis dahin bleibt die README-Angabe inhaltlich vertretbar, formal aber vorgreifend.
  Keine Änderung an AP4-Dateien vor dem Entscheid.

## 3. Priorisierte Restarbeiten und Reihenfolge

| Schritt | Inhalt | Priorität | Abhängig von | Restschätzung |
|---|---|---|---|---:|
| R0 | Statusbereinigung (erledigt am 09.12.2026, dieses Dokument) | Pflicht | – | erledigt |
| R1 | Entscheide E-R-1 bis E-R-5, E-R-13 | Pflicht | – | – (Ihre Zeit) |
| R2 | **Prüfblock S4 und OA-4** (Kapitel 4) | Soll / offener Punkt | R1 (E-R-13) | 0,35–0,6 AT |
| R3 | **AP11** (Kapitel 5) | Muss | R2 (Befunde) | 1,0–2,5 AT |
| R4 | **AP12** (Kapitel 6); die Installationsanleitung kann parallel zu R3 beginnen | Muss | R3 für Bilder und Bedienteile; E-R-5 bis E-R-8 | 1,0–1,5 AT |
| R5 | **Schlussabnahme**, Abgabestand festhalten | Pflicht | R3, R4, E-R-11, E-R-15 | 0,25–0,5 AT |
| R6 | **Transferbericht**, ab R3 parallel | Pflicht (separat) | R3/R4 für Ergebnisse | etwa 4 AT (Erstschätzung des Auftraggebers vom 05.12.2026, im Repository nicht dokumentiert; bitte bestätigen) |
| R7 | optional: E1-Test (E-R-10), OA-3 (E-R-8), AP10 (E-R-16) | Kann | Freigabe | 0,5–2,5 AT |

Zeitlicher Vorschlag vom 09.12.2026 [Einschätzung]; **massgebend ist Kap. 0 E** (Stand 11.12.2026; aktueller Stand in Kap. 0.0 und in der [Abschluss-Checkliste](Abschluss_Checkliste.md)). Die interne Abgabe ist am 15.01.2027:

| Zeitraum | Schritte |
|---|---|
| bis 11.12.2026 | R1, R2 (Prüftermin) |
| 14.–18.12.2026 | R3 (AP11), Beginn R4 (Installationsanleitung), Beginn R6 |
| 21.12.2026–08.01.2027 | R4 (AP12), R6 |
| 11.–13.01.2027 | R5 (Schlussabnahme), Abschluss R6 |
| 14.–15.01.2027 | Reserve |

---

## 4. Prüfblock S4 und OA-4

### 4.1 Ziel und Abnahmekriterien

- **S4:** Beide Oberflächen sind bei 100 %, 125 % und 150 % Skalierung und in den vorgesehenen Fenstergrössen
  vollständig bedienbar und lesbar.
- **OA-4:** B1 (waagrechter Bildlauf der Simulatortabelle) und G8 (Knopfzustand beim Doppelstart) sind visuell
  bestätigt.

| Nr. | Kriterium |
|---|---|
| V-S4-1 | Dozenten-Anwendung: in allen Prüfzellen (4.4) keine abgeschnittenen Bedienelemente, keine Überlappung; alle Reiter, Knöpfe und Eingabefelder erreichbar, nötigenfalls über Bildlauf |
| V-S4-2 | Bridge-Oberfläche: dasselbe für Statusbereich und die Reiter «Zuordnungen», «KNX-Monitor» und «Diagnose» |
| V-S4-3 | Mindestgrössen greifen (Dozent 1024 × 700, Bridge 760 × 640 logische Pixel), das Fenster bleibt vollständig auf dem Bildschirm, die Titelleiste ist erreichbar |
| V-S4-4 | Lesbarkeit: Schrift ausreichend gross und scharf. Unschärfe ist als Befund mit Ihrem Urteil festzuhalten (E-R-12) |
| V-S4-5 | Dialoge (Bridge: Dateiauswahl «Mapping-Datei übernehmen …»; Dozent: Bestätigungen, Import) erscheinen vollständig und bedienbar |
| V-OA4-B1 | wie AP5.2 Kap. 8a: Bildlaufleiste vorhanden, Spalte «Aktionen» erreichbar, Seitenkopf und Broker-Formular unverändert |
| V-OA4-G8 | wie AP5.2 Kap. 8a: «Start» sofort und durchgehend deaktiviert, genau ein Simulator |

Ergebnis je Kriterium: «bestanden», «bestanden mit Befund» oder «nicht bestanden». Befunde gehen klassifiziert in
AP11 (Kap. 5.2).

### 4.2 Automatisierte Vorprüfung (durchgeführt am 09.12.2026) [Beleg]

| Prüfung | Ergebnis |
|---|---|
| aktuelle Windows-Skalierung | **150 %** (`AppliedDPI` = 144) |
| Bildschirm | ein Anzeigegerät, logisch 1707 × 1067 bei 150 %, also physisch 2560 × 1600 |
| logische Auflösung je Skalierung (berechnet) | 100 %: 2560 × 1600; 125 %: 2048 × 1280; 150 %: 1707 × 1067; 175 %: 1463 × 914. Beide Mindestgrössen passen bei jeder Stufe |
| DPI-Modus des Python-Prozesses (venv, Python 3.14.10) | `GetProcessDpiAwareness` = 0 (**nicht DPI-aware**). Im Code der Bridge-Oberfläche gibt es keinen Aufruf zur DPI-Awareness (`src/bridge/gui/`, Suche nach `SetProcessDpiAwareness`/`tk scaling`). **Erwartung:** Windows vergrössert das Tk-Fenster als Bitmap; Proportionen stimmen, Schrift ist voraussichtlich unscharf |
| Tk-Skalierung im Prozess | `tk scaling` 1,33 (96 dpi logisch) |
| Dozenten-Anwendung (`src/dozent/app.py`) | `width` 1280, `height` 800, `min_size` (1024, 700), `maximized` True; Kommentar: bei 125 % auf 1080p vollständig sichtbar (M-5a) |
| Weboberfläche (`src/web/style.css`) | `.tabelle-huelle { overflow-x: auto; }` → waagrechter Bildlauf für Tabellen vorgesehen (B1) |
| Bridge-Oberfläche (`src/bridge/gui/fenster.py`) | `minsize(760, 640)`; laut AP7.5 Kap. 11 Nr. 2: DPI und Fenstergrössen nicht praktisch geprüft, Umbruchbreiten feste Pixelwerte, Fensterhöhe wächst mit langen Meldungen |
| Fensteraufnahmen AP9 | Dozenten-Fenster 2582 × 1550 Pixel bei Skalierung: plausibel für ein maximiertes Fenster bei 150 % |
| installierte Versionen | paho-mqtt 2.2.0, xknx 3.20.0, pywebview 6.2.1, pythonnet 3.2.1, pyinstaller 6.22.3 |

Nicht durchgeführt: automatisierte Fensteraufnahmen beider Anwendungen in allen Prüfzellen. Das ist möglich (UI
Automation wie in AP9), startet aber Fenster auf Ihrem Bildschirm und ändert keine Skalierung. Sinnvoll ist es als
Ergänzung **während** des Prüftermins, für einheitliche Aufnahmen.

### 4.3 Ausgangsbedingungen

> **Massgebend seit 11.12.2026:** [Prüfliste S4/OA-4](../arbeitspakete/nachweise/S4/pruefliste.md) mit allen Schritten,
> Aufnahmen und dem Umgang mit Abweichungen.

**Vorbereitet am 09.12.2026** (ohne Bedienung, ohne Skalierungsänderung): Prüfordner
`%LOCALAPPDATA%\Temp\transferarbeit_s4\` ausserhalb von OneDrive, nicht versioniert.

- `LIESMICH.md` mit Ablauf;
- Startskripte `1_broker_starten.ps1`, `2_dozent_starten.ps1`, `3_bridge_starten.ps1` (vom PowerShell-Parser
  fehlerfrei geprüft, nicht ausgeführt) und `4_skalierung_anzeigen.ps1` (ausgeführt: 150 %);
- Test-Datenbank `dozent\s4.db`: Broker `127.0.0.1:1883`, Basis `B-TGA-23-T-a`, Team-Mappings 1, 2 und 3
  (Testprofil mit vielen Zuordnungen);
- `bridge\team1\bridge.json` über `--einrichten` (Exit-Code 0), KNX-Ziel `127.0.0.1:3699`;
- `mosquitto_s4.conf`, Ordner `aufnahmen\`;
- Formular `Rueckmeldung_S4_OA4.md`.

Die folgenden Schritte erledigen die Skripte; sie sind hier zur Nachvollziehbarkeit aufgeführt.

1. Eigene Dozenten-Anwendung und alle Bridges schliessen (Einzelinstanz).
2. Lokaler Mosquitto nur auf `127.0.0.1:1883`, ohne Persistenz; nur für G8 und die Reiter «Simulatoren»,
   «MQTT-Monitor» und «Zustände» nötig.
3. Dozenten-Anwendung mit Test-Datenbank in einem temporären Ordner ausserhalb von OneDrive:
   `python -B src/dozent/app.py --db <Temp>\s4.db`. Die Vorlage «S4-Prüfvorlage» ist seit
   11.12.2026 bereits enthalten. (Berichtigt: `mehrteam_v3_team1.json` ist eine Teamkopie und lässt sich nicht als Vorlage
   importieren.)
4. Bridge-Oberfläche mit Test-Stammordner: `python -m bridge.gui --team 1 --konfig <Temp>\s4bridge`, mit
   `bridge.json` aus `--einrichten --broker 127.0.0.1 --knx 127.0.0.1:3699`.
   - 3699 ist ein Port ohne Gegenstelle. So wird **kein** Tunnel zu KNX Virtual aufgebaut; die Oberfläche zeigt
     «KNX getrennt» bzw. Wiederholungsversuche.
   - Für den Reiter «Zuordnungen» die Datei `config/test/mehrteam_v3_team1.json` übernehmen.
5. KNX Virtual wird nicht benötigt und nicht verändert.
6. Ausgangsskalierung notieren (derzeit 150 %) und am Ende wiederherstellen.
7. Nach jeder Änderung der Skalierung beide Anwendungen neu starten. Windows kann für einzelne Programme eine
   Abmeldung verlangen; dann abmelden und neu anmelden.

### 4.4 Prüfmatrix (manuell auszuführen)

Reihenfolge: zuerst 150 % (aktuelle Einstellung, ohne Umstellung), dann 125 %, dann 100 %, danach 150 %
wiederherstellen. 175 % ist optional.

| Zelle | Skalierung | Anwendung | Fenstergrösse | Reiter / Bereich | Kriterien | Aufnahme |
|---|---|---|---|---|---|---|
| D-150-max | 150 % | Dozent | maximiert (Start) | Mappings, Simulatoren, MQTT-Monitor, Zustände | V-S4-1, -4 | je Reiter 1 |
| D-150-std | 150 % | Dozent | wiederhergestellt (1280 × 800) | alle Reiter | V-S4-1 | 1 (Mappings) |
| D-150-min | 150 % | Dozent | auf Mindestgrösse gezogen | alle Reiter; Mapping-Editor mit einer Zuordnung | V-S4-1, -3 | je Reiter 1 |
| **OA-4 B1** | 150 % | Dozent | Mindestbreite | Simulatoren: waagrechter Bildlauf, Spalte «Aktionen» | V-OA4-B1 | 2 (vor und nach dem Bildlauf) |
| **OA-4 G8** | 150 % | Dozent | beliebig | Simulatoren: Start Team 1, erneuter Klick während «startet» und «läuft», Stopp | V-OA4-G8 | 2 («startet», «läuft») und Broker-Protokoll (es gibt keine PID-Spalte) |
| B-150-std | 150 % | Bridge | Startgrösse | Status, Zuordnungen, KNX-Monitor, Diagnose | V-S4-2, -4 | je Reiter 1 |
| B-150-min | 150 % | Bridge | auf 760 × 640 gezogen | alle Reiter | V-S4-2, -3 | je Reiter 1 |
| B-150-max | 150 % | Bridge | maximiert | Zuordnungen | V-S4-2 | 1 |
| B-150-dlg | 150 % | Bridge | Startgrösse | Dateidialog «Mapping-Datei übernehmen …» öffnen und abbrechen | V-S4-5 | 1 |
| D-125-* | 125 % | Dozent | maximiert, Mindestgrösse | alle Reiter | V-S4-1, -3, -4 | je Grösse 1 |
| B-125-* | 125 % | Bridge | Startgrösse, Mindestgrösse | alle Reiter | V-S4-2, -3, -4 | je Grösse 1 |
| D-100-* | 100 % | Dozent | maximiert, Mindestgrösse | alle Reiter, Import-Dialog | V-S4-1, -3, -5 | je Grösse 1 |
| B-100-* | 100 % | Bridge | Startgrösse, Mindestgrösse | alle Reiter | V-S4-2, -3 | je Grösse 1 |
| opt. 175 % | 175 % | beide | Mindestgrösse | Hauptreiter | V-S4-1 bis -3 | je Anwendung 1 |

Prüfpunkte in jeder Zelle:
1. Text abgeschnitten?
2. Elemente überlappen?
3. Bildlaufleiste vorhanden, wo Inhalt fehlt?
4. Alle Knöpfe erreichbar und klickbar?
5. Schrift scharf?
6. Statuszeile bzw. Statusbereich sichtbar?
7. Lange Meldungen: Wächst das Bridge-Fenster über den Bildschirm hinaus?

### 4.5 Erwartetes Verhalten und bekannte Risiken

| Bereich | Erwartung [Einschätzung] |
|---|---|
| Dozent bei 100 % und 125 % | ohne Befund (M6 aus AP5.3 bei 100 % bestanden; App-Kommentar M-5a für 125 %) |
| Dozent bei 150 % Mindestbreite | Simulatortabelle breiter als die Ansicht → waagrechter Bildlauf (B1) |
| Bridge bei 100 % | scharf; Proportionen wie entworfen |
| Bridge bei 125 % und 150 % | wahrscheinlich **unscharf**, weil der Prozess nicht DPI-aware ist; Layout sonst wie bei 100 %. Möglicher Befund: Fensterhöhe wächst bei langen Meldungen (AP7.5 Kap. 11 Nr. 2) |

### 4.6 Nachweise

- **Dateinamen:** `S4_<D|B>_<Skalierung>_<Grösse>_<Reiter>.png`, für OA-4 `OA4_B1_*.png` und `OA4_G8_*.png`.
- **Ablage:** nach E-R-13 in `docs/arbeitspakete/nachweise/S4/`, mit `LIESMICH.md` und SHA-256-Liste.
- **Ergebnisprotokoll:** Nachtrag OA-4 in AP5.2 Kap. 8 und Nachtrag S4 in AP5.3 (OP-1). Das S4-Gesamtergebnis
  gehört in das AP11-Protokoll.
- **Rückmeldeformular** je Zelle: Zelle, Ergebnis, Beobachtung, Bildname.

Restschätzung: Vorbereitung und Auswertung 0,25–0,35 AT; Nachträge 0,1 AT; die Durchführung kostet Sie etwa
1–1,5 Stunden.

---

## 5. AP11 – Qualitätssicherung und Fehlerbehebung

### 5.0 Massgebender Stand (11.12.2026)

- Fehler in geschützten Bereichen werden in AP11 **nur dokumentiert und übergeben**. Das ersetzt die Regeln
  «beheben» und «Einzelfreigabe» in 5.1 bis 5.5.
- Q-2 und Q-14 werden nur dokumentiert, OA-3 bleibt bekanntes Verhalten. Regression und GUI-Selbsttest bleiben.
- Verbindlich sind das [AP11-Konzept](../arbeitspakete/AP11_konzept_qualitaetssicherung.md) und die
  [AP11-Prüfliste](../arbeitspakete/AP11_pruefliste.md). Die Kapitel 5.1 bis 5.5 zeigen den Planungsstand vom 09.12.2026.

### 5.1 Ziel, Voraussetzungen, Abnahme

| | |
|---|---|
| **Ziel** | Bekannte Mängel klassifizieren, die vereinbarten beheben, den Rest begründet dokumentieren; Regression mit zweimal grünem Ergebnis als Abgabebasis |
| **Voraussetzungen** | Prüfblock S4/OA-4 durchgeführt; Entscheide E-R-5 bis E-R-8 und E-R-12; Konzeptfreigabe AP11 |
| **Plan / Restschätzung / Ist** | 1,00 AT / 1,0–2,5 AT / – |

| Nr. | Abnahmekriterium |
|---|---|
| V-AP11-1 | Ausgangs- und Abschlussregression vollständig: alle fünf Bereiche nach `tests/LIESMICH.md` 3.1 zweimal grün, GUI-Selbsttest bestanden, `pip check` ohne Befund |
| V-AP11-2 | jeder bekannte Mangel (5.3) ist klassifiziert und entweder behoben (mit Test) oder begründet dokumentiert |
| V-AP11-3 | alle K1-Mängel sind behoben; K2-Mängel behoben oder vom Auftraggeber zurückgestellt |
| V-AP11-4 | keine bestehenden Tests entfernt oder abgeschwächt; neue Tests nur additiv |
| V-AP11-5 | Änderungen in geschützten Bereichen nur mit Einzelfreigabe (5.4) |
| V-AP11-6 | Prüfsummen ETS-Datei, `original/` und `bewertung/` unverändert |
| V-AP11-7 | AP7.6-Regressionseinschränkung (K18) durch die vollständige Regression formal abgelöst und im AP11-Protokoll vermerkt |

### 5.2 Fehlerklassifikation

| Klasse | Definition | Umgang |
|---|---|---|
| **K1 kritisch** | Datenverlust, falscher oder unerwarteter KNX-Befehl, Absturz ohne Wiederanlauf, Verletzung einer Sicherheitsgrenze (E12, Teamtrennung) | beheben (Pflicht), mit Test |
| **K2 hoch** | Funktion beeinträchtigt, Umgehung möglich; Soll-Ziel nicht erfüllt | beheben, wenn höchstens 0,5 AT und kein Architektureingriff; sonst Ihr Entscheid |
| **K3 gering** | Darstellung, Meldungstext, Komfort | beheben nur, wenn trivial und ausserhalb geschützter Kernmodule; sonst dokumentieren |
| **K4 Dokumentation** | Text- oder Statusfehler | Übergabe an AP12 |

### 5.3 Bekannte Mängel und Klassifizierungsvorschlag [Einschätzung]

| Nr. | Mangel | Herkunft | Vorschlag | Ort | Aufwand |
|---|---|---|---|---|---:|
| Q-1 | Docstring «dort noch nicht eingebunden» | AP7.7-OP-6 | K4, beheben (eine Zeile) | `src/common/einzelinstanz.py` (geschützt → Einzelfreigabe) | <0,1 |
| Q-2 | Umlaute auf der Konsole je nach Codepage | AP7.7-OP-7 | K3: zuerst Ursache analysieren (Codepage, Handler-Kodierung); dann Korrektur oder Bedienhinweis | Logging-Einrichtung Bridge / Dozent | 0,25–0,5 |
| Q-3 | Tcl-Meldung `invalid command name "…_takt"` beim Schliessen | AP7.5 Kap. 11 Nr. 1 | K3; Korrektur nur, wenn sie trivial ist (`after_cancel`) | `src/bridge/gui/fenster.py` | 0,1–0,25 |
| Q-4 | DPI und Fenstergrösse der Bridge-Oberfläche | AP7.5 Nr. 2, S4 | nach Prüftermin (E-R-12): K2, falls die Bedienbarkeit leidet, sonst K3 | `src/bridge/gui/` | 0,25–0,5 |
| Q-5 | Systemzeitänderung wird nicht berücksichtigt | AP7.5 Nr. 3 | K3, dokumentieren | – | – |
| Q-6 | frühere versehentliche Verbindung zu einem öffentlichen Broker im Test | AP7.5 Nr. 4 | K3, dokumentiert lassen; Testdisziplin nach `tests/LIESMICH.md` | – | – |
| Q-7 | widersprüchlicher Diagnose-Text im Randfall «gespeichert, nicht aktiv» | AP7.5 Nr. 5 | K3, Kernkorrektur war nicht freigegeben; dokumentieren | `src/bridge/` (Kern) | – |
| Q-8 | Dateidialog und Tk-Takt nicht praktisch geprüft | AP7.5 Nr. 6 | durch S4-Zelle B-150-dlg abgedeckt | – | – |
| Q-9 | schwacher Rückruf ohne Protokoll | AP7.5 Nr. 7 | akzeptiert | – | – |
| Q-10 | AP6 A7 | AP6 | akzeptiertes Restrisiko, unverändert | – | – |
| Q-11 | GUI-Bezeichnungen eingehender Telegramme nur offline | P1-Rest | K3; optional ein kurzer Realblick mit **einem** Tunnel, sonst Grenze | – | 0–0,25 |
| Q-12 | OA-3 | AP5.2 | gemäss E-R-8 | `src/dozent/`, `src/web/` | 0 bzw. 0,5–1 |
| Q-13 | Befunde aus S4/OA-4 | Kap. 4 | je Befund klassifizieren | offen | offen |

### 5.4 Umgang mit Fehlern in geschützten Bereichen

- **Geschützt sind:** `src/` (Simulator, Bridge, `common/`, `dozent/mappings.py`), `config/`, Datenbankschema,
  bestehende Tests. Zusätzlich gelten `original/`, die ETS-Datei und `bewertung/` absolut.
- **Je Änderung in `src/`, `config/` oder am Schema:** kurzer Vorschlag mit Ursache, Diff-Umfang, betroffenen Tests
  und Risiko. Umsetzung erst nach Einzelfreigabe.
- **Schemaänderungen** sind in AP11 nicht vorgesehen. Falls doch nötig: nur mit Migration und Sicherungskopie,
  getrennt freizugeben.
- **Fehler in Originaldateien oder in der ETS-Datei:** nur dokumentieren, nie ändern.
- **Tests:** keine Änderung bestehender Tests. Ein bestehender Test, der falsch ist, wird als Befund gemeldet.

### 5.5 Aufgabenstruktur

| Schritt | Inhalt | Restschätzung |
|---|---|---:|
| AP11-0 | Kurzkonzept mit Mängelliste 5.3 und S4-Befunden zur Freigabe; **erstellt 09.12.2026**: [AP11_konzept_qualitaetssicherung.md](../arbeitspakete/AP11_konzept_qualitaetssicherung.md), Ergänzung um S4-Befunde nach dem Prüftermin | 0,15 |
| AP11-1 | Ausgangsregression (fünf Bereiche, GUI-Selbsttest, `pip check`) | 0,15 |
| AP11-2 | Analyse Q-2 und S4-Befunde | 0,25–0,5 |
| AP11-3 | freigegebene Korrekturen mit additiven Tests | 0,25–1,25 |
| AP11-4 | Abschlussregression zweimal, Prüfsummen | 0,15 |
| AP11-5 | Protokoll `docs/arbeitspakete/AP11_qualitaetssicherung.md`, Status in README und `CLAUDE.md` | 0,1–0,2 |

---

## 6. AP12 – Installations- und Bedienungsdokumentation

### 6.1 Ziel, Voraussetzungen, Abnahme

| | |
|---|---|
| **Ziel** | Eine Lehrperson kann Dozenten-PC und Team-PCs nach der Dokumentation einrichten, betreiben, aktualisieren und wiederherstellen und kennt die Grenzen |
| **Voraussetzungen** | AP11 abgeschlossen (Bedien- und Bildteile); Entscheide E-R-5 bis E-R-8, E-R-13 |
| **Plan / Restschätzung / Ist** | 0,50 AT / 1,0–1,5 AT / – |

| Nr. | Abnahmekriterium |
|---|---|
| V-AP12-1 | Installationsanleitung für Dozenten-PC und Team-PC mit genauen Softwareversionen und Prüfschritten nach der Installation |
| V-AP12-2 | Update- und Wiederherstellungsverfahren für Datenbank, Mappings und Bridge-Konfiguration beschrieben |
| V-AP12-3 | Kapitel «Bekannte Einschränkungen» vollständig: G1, E1, V-AP9-8, AP7.7-OP-3/-4, OA-3, P6, F2/F3, S4-Befunde |
| V-AP12-4 | aktuelle Bildschirmaufnahmen der Mapping-Verwaltung (Liste, Zuweisen, Import, Bearbeiten) und der Hauptreiter beider Anwendungen eingebunden |
| V-AP12-5 | README konsistent: venv-Pfad geklärt; `requirements*.txt` nicht mehr als «Entwurf»; pytest-Hinweis bereinigt |
| V-AP12-6 | AP7.7 Kap. 10.6 nachgetragen; Entscheidungsprotokoll nachgeführt (Kap. 2.2) |
| V-AP12-7 | keine Doppelung: bestehende Anleitungen werden verlinkt statt kopiert |

### 6.2 Vorhandene Dokumentation (wiederverwenden) [Beleg]

| Dokument | Inhalt | Lücke für AP12 |
|---|---|---|
| `docs/bedienung/dozent.md` (706 Zeilen) | Start, Broker, Mappings, Simulatoren, Monitor, Zustände, Fehlerbehebung | Bilder der Mapping-Verwaltung; bekannte Einschränkungen gebündelt |
| `docs/bedienung/bridge.md` (408 Zeilen) | Voraussetzungen, Umgebung, `bridge.json`, `--einrichten`, Start, Exit-Codes, Oberfläche, Konsole | keine Bilder; `--basis`-Umgehung; G1-Betriebshinweis |
| README «Bridge – Kurzstart», «Entwicklungsumgebung» | Kurzstart, venv-Hinweis | venv-Pfad «nicht bestätigt» (für AP12 vorgemerkt) |
| `tests/LIESMICH.md`, `tests/integration_mqtt/LIESMICH.md` | Tests | nur verlinken |
| `config/test/LIESMICH.md` | Testmaterial, ETS-Projekt | nur verlinken |

### 6.3 Aufgabenstruktur

**Stand 11.12.2026:** AP12-1 und AP12-2 inhaltlich vollständig, AP12-3 auf Dateiebene geprüft (IV-9), AP12-5 erledigt.
Offen sind AP12-4 (Aufnahmen, nach AP11), AP12-6 (Durchsicht) sowie IV-1, IV-2, IV-5 bis IV-8 und IV-10. Die Tabelle zeigt
den Stand vom 09.12.2026.

| Schritt | Inhalt | Restschätzung |
|---|---|---:|
| AP12-0 | **erledigt 09.12.2026**: [AP12_konzept_dokumentation.md](../arbeitspakete/AP12_konzept_dokumentation.md); neue Datei `docs/bedienung/installation.md` angelegt | 0,1 |
| AP12-1 | **Entwurf erstellt 09.12.2026** ([installation.md](../bedienung/installation.md)); **AP12-1b durchgeführt 09.12.2026**: IV-3 und IV-4 erledigt, IV-9 teilweise; IV-1, IV-2, IV-5 bis IV-8, IV-10 offen ([AP12-Protokoll](../arbeitspakete/AP12_dokumentation.md)). **Installationsanleitung:** Windows 10/11; Python 3.14 (geprüft 3.14.10) mit Tkinter; Microsoft Edge WebView2 Runtime; venv ausserhalb OneDrive; `pip install -r requirements.txt` (paho-mqtt 2.2.0, xknx **genau** 3.20.0 wegen E35, pywebview 6.2.1 mit pythonnet); Mosquitto (geprüft 2.1.4) mit Listener-Konfiguration; KNX Virtual mit ETS-Testprojekt; Ports 1883/TCP und 3671/UDP; Rollen Dozenten-PC und Team-PC; Prüfschritte nach der Installation | 0,35–0,5 |
| AP12-2 | **Entwurf begonnen 09.12.2026:** [einschraenkungen.md](../bedienung/einschraenkungen.md) angelegt, Hinweise in `dozent.md` und `bridge.md` ergänzt; Prüfung auf den Stand nach AP11 offen. **Bedienungsanleitung ergänzen:** bekannte Einschränkungen gebündelt (V-AP12-3); Betriebshinweise «ein Tunnel je KNX Virtual», `--basis`-Umgehung, Einzelinstanz je PC, «startet …» | 0,2–0,3 |
| AP12-3 | **Update und Wiederherstellung:** neue Version einspielen und Abhängigkeiten installieren; Datenbank `%LOCALAPPDATA%\Transferarbeit-GA\dozent.db` bei geschlossener Anwendung sichern und zurückspielen; automatische Sicherungskopie bei Schema-Migration; Mappings als JSON exportieren und importieren; Teamordner der Bridge (`bridge.json`, `aktive_konfiguration.json`) sichern; liegengebliebene Sperrdateien sind unkritisch; Logdateien | 0,15–0,25 |
| AP12-4 | **Drehbuch erstellt 09.12.2026** ([bilder/LIESMICH.md](../bedienung/bilder/LIESMICH.md)); Aufnahmen offen. **Bildschirmaufnahmen:** automatisiert mit Testdaten (wie AP9), einheitlich bei 100 %; Sichtfreigabe durch Sie; Ablage nach E-R-13 | 0,1–0,25 |
| AP12-5 | README und `requirements*.txt` bereinigen (V-AP12-5); AP7.7 Kap. 10.6; Entscheidungsprotokoll | 0,1–0,2 |
| AP12-6 | Durchsicht auf Widersprüche, Links, Schweizer Schreibweise; Protokoll `docs/arbeitspakete/AP12_dokumentation.md` | 0,1 |

Installationsprobe in einer **neuen** venv ausserhalb von OneDrive (AP12-1b): **durchgeführt am 09.12.2026**,
Ergebnis 1335 Tests grün, GUI-Selbsttest 103/103; Einzelheiten im [AP12-Protokoll](../arbeitspakete/AP12_dokumentation.md).

---

## 7. Aufwand und Budget

### 7.1 Budgetrahmen [Beleg: `CLAUDE.md` 7]

| Grösse | AT |
|---|---:|
| geleistet kumuliert bis 06.12.2026 | 6,75 |
| verfügbar ab 07.12.2026 (Planungsspielraum, nicht gekürzt) | 28 |
| Obergrenze technischer Projektaufwand | höchstens 30 |
| Umrechnung | 1 AT = 8,0 h (E-R-2, entschieden 09.12.2026) |
| Transferbericht | innerhalb der 28 AT, separat ausgewiesen (E-R-4) |
| Hinweis | «verbleibende 15 AT» stammt aus dem überholten E14 (Kap. 2.4); **überholt** gemäss E-R-1 (09.12.2026) |

### 7.2 Erfasster Ist-Aufwand ab 07.12.2026

| Paket / Tätigkeit | Datum | Ist |
|---|---|---|
| AP8 | 07.12.2026 | 3,25 h = **0,41 AT** |
| AP9 | 08.12.2026 | **noch nicht erfasst** (E-R-3) |
| Bestandsaufnahme, Statusbereinigung, diese Planung | 09.12.2026 | **noch nicht erfasst** (E-R-3) |
| Folgeaufträge AP12-0/-1, AP11-0, AP12-1b, Dokumentation | 09.12.2026 | **noch nicht erfasst** (E-R-3) |
| Folgeaufträge AP12-Dokumentation, AP11 und S4-Vorbereitung | 11.12.2026 | **noch nicht erfasst** (E-R-3) |
| Prüftermin S4/OA-4, Aufnahmen, Etappen 1 und 2 | 28.12.2026 | **noch nicht erfasst** (E-R-3) |
| Bestandsaufnahme, Etappe 3 | 29.12.2026 | **noch nicht erfasst** (E-R-3) |

### 7.3 Plan und Restschätzung der offenen Arbeiten

| Schritt | Plan (AP2.1) | Restschätzung [Einschätzung] | Begründung der Abweichung |
|---|---:|---:|---|
| S4 / OA-4 (R2) | – | 0,35–0,6 | Soll-Ziel S4 erst am 05.12.2026 festgelegt |
| AP11 (R3) | 1,00 | 1,0–2,5 | Umfang hängt von den S4-Befunden und Ihren Entscheiden ab |
| AP12 (R4) | 0,50 | 1,0–1,5 | Installationsanleitung, Update und Wiederherstellung, Bilder, README-Klärung |
| Schlussabnahme (R5) | – | 0,25–0,5 | Abnahmeliste, formale Nachträge, Tag |
| **Summe technisch** | **1,50** | **2,6–5,1** | |
| optional R7 | – | 0,5–2,5 | nur nach Freigabe |
| Transferbericht (R6, separat) | – | etwa 4 (Erstschätzung, zu bestätigen) | |
| **Summe einschliesslich Bericht, ohne Optionen** | | **etwa 6,6–9,1** | |

**Folgerung:**
- Die Restarbeiten passen deutlich in die belegten 28 AT ab 07.12.2026.
- Die 15 AT aus E14 sind überholt (E-R-1); sie werden nicht mehr als Massstab verwendet.
- Gegenüber der technischen Obergrenze von 30 AT ist der Gesamtverbrauch erst bezifferbar, wenn die Ist-Aufwände ab
  08.12.2026 erfasst sind (E-R-3).

---

## 8. Risiken und Abhängigkeiten

| Nr. | Risiko | Wirkung | Gegenmassnahme |
|---|---|---|---|
| RI-1 | S4 ergibt Bedienbarkeitsmängel der Bridge-Oberfläche bei Skalierung | AP11 wird grösser, Änderung in `src/bridge/gui/` nötig | Prüftermin früh; minimale Korrektur vorbereiten (E-R-12) |
| RI-2 | Entscheide verzögern sich | AP11/AP12 blockiert | Empfehlungen liegen vor; AP12-1 kann unabhängig beginnen |
| RI-3 | Feiertage (25.12., 01.01.) und Verfügbarkeit für Prüftermine | Terminverschiebung | Prüftermin vor dem 18.12.2026 |
| RI-4 | Korrekturen erzeugen Regressionen in abgeschlossenen Paketen | Nacharbeit | nur freigegebene, kleine Änderungen; zweimal grüne Regression |
| RI-5 | Änderung der Windows-Skalierung verlangt Abmelden bzw. verschiebt Fenster | Zeitverlust | Reihenfolge 150 → 125 → 100 → 150; Neustart der Anwendungen einplanen |
| RI-6 | Budgetzahlen bleiben ungeklärt | Abschlussbericht ohne belastbare Aufwandsangabe | E-R-1 bis E-R-4 zuerst |
| RI-7 | Vermischung mit dem Zukunftsprojekt Multi-Protokoll | Umfangsausweitung | ausdrücklich ausgeschlossen (Kap. 10) |
| RI-8 | OneDrive-Synchronisation während Tests | Sperren, Konflikte | Testdaten nur im temporären Ordner ausserhalb OneDrive (wie bisher) |

Abhängigkeitskette: E-R-Entscheide → S4/OA-4 → AP11 → AP12 (Bilder, Bedienteile) → Schlussabnahme → Abgabe.
AP12-1 (Installation) und der Transferbericht können parallel laufen.

---

## 9. Schlussabnahme (R5)

| Schritt | Inhalt |
|---|---|
| SA-1 | Abnahmeliste: Muss-Ziele (AP3–AP9, AP11, AP12), Soll-Ziele S1–S6, Kann-Ziele (AP10 zurückgestellt), bleibende Einschränkungen (Kap. 1.3) |
| SA-2 | formale Freigaben AP1.1, AP2.1, AP3, AP4, AP7.4 (E-R-11), Nachträge in den Protokollen |
| SA-3 | Abschlussregression (aus AP11, falls danach nur Dokumentation geändert wurde) und Prüfsummen |
| SA-4 | Statusnachführung README, `CLAUDE.md` und diese Planung |
| SA-5 | Commit und Push nach Freigabe; Git-Tag auf dem Abgabestand (E-R-15; vorgeschlagener Name `v1.0.0`, Erstellung noch nicht freigegeben) |
| SA-6 | Übergabe an den Transferbericht: Verweise auf Protokolle, Nachweise und Tag |

---

## 10. Abgrenzung zum Zukunftsprojekt Multi-Protokoll

- Die Transferarbeit bleibt auf **KNX** ausgerichtet. Keine Implementierung, keine neuen Anforderungen und keine
  Architekturänderung für BACnet, Modbus, DALI, M-Bus oder LON.
- Die Analyse in der [Bestandsaufnahme](Bestandsaufnahme_nach_AP9_und_MultiProtokoll_Perspektive.md), Teil B, ist
  eine unverbindliche Perspektive. Sie kann im Transferbericht höchstens als Ausblick erscheinen.
- Ein allfälliges Folgeprojekt beginnt erst nach der Schlussabnahme, auf Basis des getaggten Abgabestands.

---

## 11. Empfohlene nächste Schritte

Stand 29.12.2026 [Einschätzung]:

1. **Commit** der nachgeführten Protokolle und Planungsdateien, ohne `Transferbericht_Entwurf.md` (E-R-14).
2. **S4-Befunde 2, 3 und 5 einordnen**, sobald der Auftraggeber entscheidet (AP11 Kap. 4a).
3. **Abnahme AP11 und AP12** durch den Auftraggeber.
4. **Transferbericht:** persönliche Teile ergänzen; der Bericht liegt ausserhalb des Repositorys (E-R-14).
5. **Schlussabnahme** (Kap. 9), danach Tag nach Freigabe (E-R-15) und Abgabe.

Die Punkte 1 bis 4 der folgenden Liste vom 11.12.2026 sind erledigt (Push von `3cafb4f` am 28.12.2026, Prüftermin,
E-R-12, OA-4 B1, Aufnahmen); AP11 und AP12 sind fachlich dokumentiert, aber nicht abgenommen.

Stand 11.12.2026, nach AP11:

1. **Über den Push entscheiden:** Commit `3cafb4f` liegt erst lokal vor (Kap. 0 C).
2. **S4/OA-4-Termin** festlegen: [Prüfliste](../arbeitspakete/nachweise/S4/pruefliste.md), spätestens 08.01.2027.
3. **AP11 abschliessen:** Befunde einordnen, E-R-12 und OA-4 B1 entscheiden.
4. **AP12 abschliessen:** Aufnahmen, letzte Durchsicht, Abnahme.
5. **Transferbericht:** persönliche Teile ergänzen ([Entwurf](Transferbericht_Entwurf.md)) und mit dem Bewertungsraster
   abgleichen.
6. **Schlussabnahme** (Kap. 9).

Einzelschritte: [Abschluss-Checkliste](Abschluss_Checkliste.md).

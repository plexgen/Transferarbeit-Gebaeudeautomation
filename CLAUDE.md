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
| `docs/bedienung/` | Bedienungsanleitungen |
| `docs/planung/` | Projektplanung, Bestandsaufnahmen, Restarbeitsplanung (seit 09.12.2026) |
| `config/` | Konfiguration (Broker, Topics, Gruppenadressen) |
| `src/simulator/` | Anlagensimulation |
| `src/bridge/` | KNX-MQTT-Bridge |
| `src/dozent/` | Werkzeuge für die Lehrperson |
| `src/common/` | Gemeinsam genutzte Bausteine |
| `src/editor/` | Mapping-Editor der Teams (seit AP13, Freigabe 29.12.2026) |
| `src/web/` | Weboberfläche |
| `tests/` | Tests (seit AP13 mit Bereich `tests/editor/`, Freigabe 29.12.2026) |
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

Stand 06.12.2026 (Vorgaben des Auftraggebers vom 05.12.2026, ergänzt um den Aufwand vom 06.12.2026):

| Grösse | Arbeitstage (AT) |
|--------|-----------------:|
| Geleisteter Aufwand bis 05.12.2026 (ohne AP5.3 und OP-2) | 5,25 |
| AP5.3 am 06.12.2026 (technische Arbeit) | 1,00 |
| OP-2 am 06.12.2026 (Dokumentation) | 0,50 |
| **Geleistet kumuliert bis 06.12.2026** | **6,75** |
| **Verfügbare Arbeitstage ab 07.12.2026** | **28** |
| **Obergrenze technischer Projektaufwand** | **höchstens 30** |

- Die 28 AT ab 07.12.2026 sind ein eigener Planungsspielraum. Sie werden **nicht**
  um die bereits geleisteten 6,75 AT gekürzt.
- Die 30 AT sind eine Obergrenze, kein Sollverbrauch und kein Ziel. Früherer
  Abschluss ist erwünscht.
- Geleisteten Aufwand, verfügbare Tage und technische Obergrenze getrennt führen;
  Dokumentationsaufwand als solchen ausweisen. Keine Doppelzählung.
- **Entscheide des Auftraggebers vom 30.12.2026 (F-13):** Die 30-AT-Obergrenze schliesst die
  bis 06.12.2026 kumuliert geführten 6,75 AT ein. Dokumentationsaufwand wie OP-2 zählt nicht zur
  30-AT-Obergrenze. AP5.3 (1,00 AT) ist eine Schätzung, kein belegter Ist-Aufwand. Die Verteilung
  der 28 AT entfällt. E-R-3 gilt unverändert: kein belegter Gesamtverbrauch seit 07.12.2026, die
  Einhaltung der Obergrenze ist weder belegt noch widerlegt; keine Verbrauchszahl ableiten. Offen
  bleibt die Unstimmigkeit, dass die 6,75 AT OP-2 und AP5.3 enthalten.
- Priorität: Muss vor Soll vor Kann. Optionale Funktionen erst, wenn die
  Muss-Ziele zuverlässig erfüllt sind, und nur nach Freigabe.
- Die Freigaberegeln für Arbeitspakete (Abschnitt 2) gelten unverändert.
- **Entscheide des Auftraggebers vom 09.12.2026:** Budgetbasis wie oben (28 AT ab 07.12.2026,
  höchstens 30 AT technisch); 15 AT aus E14 überholt. **1 AT = 8,0 Stunden.** Transferbericht
  innerhalb der 28 AT, aber separat ausgewiesen. Ist-Aufwand nur aus belastbaren
  Zeitaufzeichnungen, sonst «noch nicht erfasst».
- AP8 (07.12.2026): **Ist-Aufwand 3,25 Stunden = 0,41 AT** (Angabe des Auftraggebers;
  Umrechnung 8,0 h/AT seit 09.12.2026); Planwert laut Konzept 2,05 AT (davon Konzept 0,35 AT).
- AP9 (08.12.2026): Ist-Aufwand **noch nicht erfasst**; Planungsbasis laut Konzept
  2,15 AT (Plan AP2.1: 1,50 AT). Die Planungsbasis nicht als Ist-Aufwand übernehmen.
- Ab 08.12.2026: Ist-Aufwand **nicht erfasst** (Entscheid 29.12.2026, E-R-3). Keine Schätzung und keine
  nachträgliche Rekonstruktion von Stunden.
- **Überholt:** Gesamtbudget 15 AT, 0,25 verbraucht, 14,75 verfügbar
  (Entscheidung E14, 20.11.2026; davor 10 AT). Zeitplan
  `docs/arbeitspakete/AP2.1_architektur.md` und
  `docs/architektur/entscheidungsprotokoll.md` bleiben als historischer
  Planungsstand erhalten; das Entscheidungsprotokoll ist seit dem 11.12.2026 nachgeführt.

## 8. Projektstand

Nachtrag 31.12.2026 (AP14): **v1.1.0** = Veröffentlichung von AP14 (Statusanzeige der Dozenten-Anwendung, zusätzliches
Kann-Ziel nach v1.0.0); `v1.0.0` und die Gesamtschlussabnahme bleiben unverändert. Programmcode gegenüber v1.0.0 nur in
`src/dozent/` (`monitor.py`, `api.py`, `app.py`, neu `statusanzeige.py`) und `src/web/` (`index.html`, `app.js`, neu
`statusanzeige.html`, `.js`, `.css`) geändert.

Stand 30.12.2026 (Etappe 5, AP10 und AP13; Zweitrechner-Test am 30.12.2026): `c73d363` = Release **v1.0.0** (main = origin/main, Tag gepusht am 30.12.2026); Programmcode seit dem AP9-Abschlusscommit
`051a377` bis auf die AP10-Änderung in `src/dozent/prozesse.py` und den neuen Mapping-Editor `src/editor/` (AP13)
unverändert; Hilfsskript `scripts/zr_rechner2.ps1` nach dem Test korrigiert (F-9c). Massgebliche
Restarbeits- und Abschlussplanung: `docs/planung/Restarbeitsplanung_Abschluss_Transferarbeit.md`.
Einzelheiten im README (Abschnitt «Projektstand») und in den Protokollen unter
`docs/arbeitspakete/`. Die Bezeichnungen OP-n sind je Protokoll nummeriert; im Zweifel mit
Paket angeben (z. B. AP7.7-OP-3).

- **Abgeschlossen und gepusht (08.12.2026):** AP9 (Integrationstest und Gesamttest
  mit mehreren Teams; Abschlussfreigabe mit der Commit- und Push-Freigabe vom 08.12.2026,
  Commit `051a377`; Protokoll `docs/arbeitspakete/AP9_gesamttest.md`, Konzept
  `docs/arbeitspakete/AP9_konzept_gesamttest.md`, Rohdaten
  `docs/arbeitspakete/nachweise/AP9/`, Offline-Test `tests/dozent/test_ap9_gesamt.py`).
  - Belegt: 3 getrennte Bridge-Prozesse, 10 Simulatoren und Dozenten-Anwendung am
    echten Broker; Isolation, Broker-Neustart, P8-Messung.
  - KNX nur **sequenziell** mit je einem Tunnel (G1).
  - V-AP9-1 bis -7 und -9 bis -12 erfüllt. V-AP9-8 erfüllt mit Einschränkung:
    «genau ein Telegramm je Befehl» nur indirekt nachgewiesen, kein Busmonitor.
  - Befund: P8-CPU deutlich unter AP4.
- **Nach AP9 offen bzw. nicht nachweisbar (AP7.7-Restpunkte, Nummern aus AP7.7):**
  - Wegen G1 nicht nachweisbar: OP-2/OP-9a (zwei Tunnel), F1/OP-9b
    (gleichzeitige Rückmeldung; nur offline).
  - Mit einem PC nicht nachweisbar: OP-9c/E1 (Mehr-PC-Betrieb), Annahme.
  - Offen gemäss E-AP9-7 (Entscheid Auftraggeber): OP-3, OP-4, OP-5 (F2, F3, D5),
    OP-9d, AP7.7 Kapitel 10.5.
  - Übergeben: OP-6 und OP-7 an AP11, AP7.7 Kapitel 10.6 an AP12.
- **Abgeschlossen und gepusht (Auswahl der letzten Pakete):** AP8
  (KNX-Aktorzustände, Reiter «Zustände»; alle elf Abnahmekriterien erfüllt,
  Realtest R1–R11 bestanden; Protokoll `docs/arbeitspakete/AP8_aktorzustaende.md`),
  AP6 (Mapping-Verwaltung; 5c-4 entfällt gemäss E-1; A6 behoben; A7 akzeptiertes
  Restrisiko; manuelle Abnahme G-M1–G-M9 bestätigt; Protokoll
  `docs/arbeitspakete/AP6_mapping_verwaltung.md`), AP5 (Abschlussfreigabe vom
  07.12.2026; M5 über AP5.2 G14), AP5.2, AP5.3, AP7.5, AP7.6 (mit dokumentierter
  Regressionseinschränkung), AP7.7 (mit dokumentierter Einschränkung G1; erledigt
  auch OA-1), AP5.3-OP-2 (Bedienungsanleitung `docs/bedienung/dozent.md`), AP5.3-OP-3
  (Projektdokumentation und AP5.3-Nachweise).
- **Erledigt am 28.12.2026 (gepusht mit `4b1ff61` und `2874c7b`):** Prüftermin S4/OA-4 (S4 bestanden mit Befund;
  OA-4 B1 nicht auslösbar und erledigt, G8 bestanden; E-R-12 angenommen, keine Codeänderung; Nachweise
  `docs/arbeitspakete/nachweise/S4/`); Bildschirmaufnahmen BA-1 bis BA-12 freigegeben und in `dozent.md` und
  `bridge.md` eingebunden; S4-Befunde in `docs/bedienung/einschraenkungen.md`; Sichtprüfung IV-9 (mit Testdaten);
  IV-6: Version KNX Virtual 2.6.1.0 (Installation und Laden ungeprüft). Damit auch AP5.2-OA-4 und AP5.3-OP-1 erledigt.
- **Formell abgenommen am 29.12.2026 (Etappe 5):** AP11 **mit Einschränkung** (Protokoll
  `docs/arbeitspakete/AP11_qualitaetssicherung.md` Kapitel 9: S4-Befunde 2, 3 und 5 bleiben «nicht beurteilt» und
  nicht klassifiziert, weder K2 noch K3; V-AP11-2 bleibt teilweise; S4-Gesamturteil unverändert) und AP12 (Protokoll
  `docs/arbeitspakete/AP12_dokumentation.md`; V-AP12-1 bis -7 erfüllt). Ungeprüft: IV-1, IV-5, IV-7, IV-8, IV-10,
  IV-6 Installation und Laden; IV-2 teilweise (Klon von GitHub nur auf diesem PC, 29.12.2026, 1335 Tests OK).
- **Gesamtschlussabnahme erteilt am 30.12.2026** durch den Auftraggeber (V-1; persönliche Bestätigung; dokumentierte
  Einschränkungen und offene Nachweise akzeptiert; Vorlage `docs/planung/Schlussabnahme_Vorlage.md` vom Auftraggeber
  ausgefüllt; Protokoll `docs/arbeitspakete/nachweise/Schlussabnahme_Transferarbeit.md` Abschnitt 8, nachgeführt V-2).
  **Vollzogen am 30.12.2026:** gemeinsame Abnahme von AP1.1, AP2.1, AP3, AP4 und AP7.4 (E-R-11, genehmigt am
  29.12.2026; persönliche Bestätigung des Auftraggebers je Paket). **Separate Prüfung und Freigabe von AP2.1 und AP3
  erteilt am 30.12.2026** (V-3, Protokoll Abschnitt 2a; Einschränkungen laut Bemerkungen bleiben bestehen). Commit,
  Push, Tag `v1.0.0` und Tag-Push vom Auftraggeber am 30.12.2026 freigegeben, gebunden an die Reihenfolge im Protokoll
  Abschnitt 7 (Commit erst nach den Statusnachführungen und der kurzen A-9-Nachprüfung); **ausgeführt am 30.12.2026**
  in dieser Reihenfolge: Commit `c73d363`, Push, annotierter Tag `v1.0.0` (Tag-Objekt `4215724e`), Tag-Push.
  Budget: Abgrenzungen entschieden (F-13, 30.12.2026), Einhaltung der Obergrenze weder belegt noch widerlegt
  (Abschnitt 7).
- **Entschieden (09./11.12.2026):** OA-3 bleibt bekanntes Verhalten; Q-2 und Q-14 (AP11) nur dokumentieren;
  in AP11 werden Fehler in geschützten Bereichen nur dokumentiert und übergeben.
- **Entschieden (28./29.12.2026):** S4 «mit Befund», E-R-12 annehmen, B1 erledigt; S4-Befunde 2, 3 und 5 vorerst
  nicht klassifizieren; Q-8 als abgelegt akzeptiert; IV-6 Version genügt; IV-9 mit Testdaten genügt; E-R-6, E-R-7
  und E-R-9 Grenzen belassen; E-R-14 Transferbericht ausserhalb des Repositorys, der lokale Entwurf mit
  persönlichen Angaben wird nicht committet; E-R-15 Tag `v1.0.0` nur als Vorschlag; `C:\GA-Bilder\` vorerst nicht
  löschen (A-7).
- **Entschieden (29.12.2026, Etappe 5):** AP10 wird wieder aufgenommen und soll vor der Abgabe umgesetzt werden;
  danach SA-3 erneut; Tagname `v1.0.0` bestätigt, Erstellung und Push **nicht freigegeben** *(Stand 29.12.2026; freigegeben
  und ausgeführt am 30.12.2026)*; anonymisierte Vorlage
  `docs/planung/Transferbericht_Entwurf.md` bleibt im Repository, die persönliche lokale Fassung wird nie
  committet, gelesen oder übernommen; Zeitraum der Transferarbeit 11.11.2026 bis 17.01.2027.
- **Umgesetzt und geprüft am 29.12.2026, fachlich und formell abgenommen am 29.12.2026 (Entscheid des Auftraggebers,
  bestätigt am 30.12.2026), committet mit `c73d363` (v1.0.0):** AP10 (EXE-Builds, Kann-Ziel; Protokoll
  `docs/arbeitspakete/AP10_exe.md`, Nachweise `docs/arbeitspakete/nachweise/AP10/`). Neu: `scripts/exe_bauen.py`,
  `scripts/exe_dozent.py`, `scripts/exe_bridge.py`, `tests/dozent/test_ap10_exe_befehl.py`; geändert:
  `src/dozent/prozesse.py`. EXE nur ausserhalb von OneDrive bauen (`%LOCALAPPDATA%\Temp\transferarbeit_exe`),
  nie ins Repository. Nur auf diesem PC geprüft, KNX aus der EXE ungeprüft. SA-3 danach: zweimal 1348 Tests OK,
  GUI-Selbsttest 103/103, Prüfsummen gültig. `.gitattributes`-Regel `nachweise/AP10/** -text` ergänzt (freigegeben).
- **Umgesetzt am 29.12.2026, formell abgenommen mit dokumentierten Restpunkten und Einschränkungen am 30.12.2026
  (Entscheid F-3 des Auftraggebers, Protokoll Kapitel 12), committet mit `c73d363` (v1.0.0):** AP13 (Mapping-Editor der Teams, Entscheid E37: die
  Mapping-Datei des Teams ist massgebend; Protokoll `docs/arbeitspakete/AP13_team_mapping_editor.md`, Konzept
  `docs/arbeitspakete/AP13_konzept_team_editor.md`, Anleitung `docs/bedienung/team_editor.md`, Nachweise
  `docs/arbeitspakete/nachweise/AP13/`). Neu `src/editor/`, `tests/editor/` (109 Tests), `scripts/exe_editor.py`;
  `scripts/exe_bauen.py` baut zusätzlich `editor.exe`. Bridge, Dozenten-Anwendung und `common` unverändert. EXE-Prüfung
  14/14 nur auf diesem PC. SA-3 danach: zweimal 1457 Tests OK, GUI-Selbsttest 103/103, Prüfsummen gültig.
  Nachprüfung 29.12.2026 (Protokoll Kapitel 6a): `.gitattributes`-Regel `nachweise/AP13/** -text` ergänzt
  (freigegeben, im frischen Klon geprüft); Strg+S: Ursache war `SendKeys` (Num Lock), mit Tastaturereignissen genügt
  ein Druck (19/19), keine Codeänderung; Übernahme mit `bridge.exe` am lokalen Broker real geprüft (ohne KNX);
  wesentliche Knöpfe der EXE praktisch bedient; Befund P-1 (doppelte Rückfrage beim Export) nach Freigabe in
  `src/editor/fenster.py` behoben (Kapitel 6b), `editor.exe` neu gebaut und geprüft (Kapitel 6c, Build
  `%LOCALAPPDATA%\Temp\transferarbeit_exe_ap13b`, 14/14); Befund P-3 (Meldungstext nach «Öffnen …») nach Freigabe
  behoben (Kapitel 6d; 6 neue Tests, Editor 115 Tests; SA-3 zweimal 1463 OK), `editor.exe` erneut gebaut und geprüft
  (`%LOCALAPPDATA%\Temp\transferarbeit_exe_ap13c`, 14/14, P-1 und P-3 in der EXE belegt). Vorkommnis: ein Fehlstart
  ohne `--konfig` legte `%LOCALAPPDATA%\Transferarbeit-GA\bridge\team1\editor.lock` an (nach Freigabe gelöscht).
  **Zweitrechner-Test Szenario L am 30.12.2026 durchgeführt** (AP13-Protokoll Kapitel 6e, Nachweise
  `docs/arbeitspakete/nachweise/AP13/zweitrechner/`, anonymisiert): Rechner 2 war eine VM auf einem separaten
  Notebook (Intel Pentium Gold; Virtualisierungssoftware und Windows-Version nicht dokumentiert); ZR-0/1, ZR-3 bis ZR-12
  und ZR-14 bis ZR-16 bestanden bzw. gemessen, ZR-11 mit Befund; ZR-13/Szenario I ausgenommen; ZR-2 nicht
  nachgewiesen (kein Testnachweis, kein Ersatztest; Entscheid des Auftraggebers vom 30.12.2026);
  ZR-16 Dienst und Netzwerkprofil ohne eigene Nachweisdatei (als Einschränkung akzeptiert, Entscheid des Auftraggebers
  vom 30.12.2026). F-9a entfällt (VM wird nach dem Test gelöscht, Entscheid
  Auftraggeber 30.12.2026); F-9b (Nachweise) und F-9c (`scripts/zr_rechner2.ps1`, nur lokal geprüft, nicht auf
  Rechner 2 eingesetzt) erledigt; F-9e (lokale Reste auf Rechner 1) nicht freigegeben. Testplan und Startanleitung in
  `docs/planung/` sind nicht nachgeführt. Offen: Bildschirmaufnahmen BA-13 bis BA-15
  als nachgelagerte Dokumentationsergänzung (Erstellung nicht freigegeben).
- **Umgesetzt und geprüft am 31.12.2026, mit Einschränkungen abgenommen am 31.12.2026 (Entscheid des Auftraggebers,
  Protokoll Kapitel 11), veröffentlicht als v1.1.0:** AP14 (Statusanzeige der Dozenten-Anwendung, Entscheid E38:
  zweites, rein lesendes pywebview-Fenster im selben Prozess, bestehende MQTT-Verbindung, keine neue Client-ID; Protokoll
  `docs/arbeitspakete/AP14_statusanzeige.md`, Konzept `docs/arbeitspakete/AP14_konzept_statusanzeige.md`, Anleitung
  `docs/bedienung/dozent.md` Kapitel 7a, Nachweise `docs/arbeitspakete/nachweise/AP14/`). Neu 70 Tests in
  `tests/dozent/test_ap14_*.py`, Selbsttest `tests/dozent/statusanzeige_selbsttest.py`, Machbarkeitstest
  `tests/pywebview_test/ap14_zweites_fenster.py`. SA-3 zweimal 1533 Tests OK, GUI-Selbsttest 103/103, Selbsttest
  Statusfenster 35/35, Realtests 14/14 und 7/7 (KNX Virtual mit der Python-Bridge), EXE-Prüfung 15/15 (Build
  `%LOCALAPPDATA%\Temp\transferarbeit_exe_ap14`, `scripts/exe_bauen.py` unverändert). Puls der Störungskachel nach
  Lastbefund entfernt (O-16). K-20 (Last) gemessen und als ausreichend bewertet (Einzelmessung). Einschränkungen
  (`docs/bedienung/einschraenkungen.md` Kapitel 9): keine Bildschirmleser-Unterstützung (B-4, akzeptiert, Verbesserung
  wäre eigener Nacharbeitsumfang); Bridge-Neustart bei R-2, Graustufen (M-2) und Beamer (M-4) nicht durchgeführt;
  K-15 mit Einschränkung, K-16 teilweise; nur auf diesem PC, KNX aus der EXE ungeprüft. `.gitattributes`-Regel
  `nachweise/AP14/** -text` ergänzt (freigegeben). Budget (O-11): keine Umrechnung; die Bearbeitungszeiten von Claude
  Code sind im Protokoll Kapitel 9 separat ausgewiesen und weder Aufwand der Person noch Budgetverbrauch.
- **Nicht Teil der Transferarbeit:** Erweiterung um weitere Bussysteme (BACnet, Modbus u. a.);
  nur unverbindliche Perspektive in
  `docs/planung/Bestandsaufnahme_nach_AP9_und_MultiProtokoll_Perspektive.md`.

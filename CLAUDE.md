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
- Offen (Auftraggeber): ob die 30 AT den geleisteten Aufwand einschliessen, ob
  Dokumentationsaufwand wie OP-2 dazu zählt und wie die 28 AT auf die
  Arbeitspakete verteilt werden. Nicht eigenmächtig festlegen.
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
- **Überholt:** Gesamtbudget 15 AT, 0,25 verbraucht, 14,75 verfügbar
  (Entscheidung E14, 20.11.2026; davor 10 AT). Zeitplan
  `docs/arbeitspakete/AP2.1_architektur.md` und
  `docs/architektur/entscheidungsprotokoll.md` bleiben als historischer
  Planungsstand erhalten; das Entscheidungsprotokoll ist seit dem 11.12.2026 nachgeführt.

## 8. Projektstand

Stand 09.12.2026: AP9-Abschlusscommit `051a377` (main = origin/main). Massgebliche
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
- **Offen:** AP11 (Qualitätssicherung
  und Fehlerbehebung; Kurzkonzept AP11-0 und `docs/arbeitspakete/AP11_pruefliste.md` vorbereitet;
  autonomer Teil am 11.12.2026 durchgeführt, Protokoll `docs/arbeitspakete/AP11_qualitaetssicherung.md`;
  Abschluss nach S4/OA-4, Prüftermin verschoben),
  AP12 (Installations- und Bedienungsdokumentation; Stand 11.12.2026: Anleitungen inhaltlich vollständig, AP12-1b und IV-9 auf Dateiebene
  geprüft; Aufnahmen, Durchsicht und Abnahme offen; Protokoll `docs/arbeitspakete/AP12_dokumentation.md`);
  Soll-Ziel S4 (OP-1: DPI- und Fensterprüfung beider Anwendungen; Prüfliste
  `docs/arbeitspakete/nachweise/S4/pruefliste.md`); OA-4 (manuelle visuelle Prüfung B1 waagrechter Bildlauf und G8
  Knopfzustand durch den Auftraggeber, Prüfanleitung AP5.2 Kapitel 8a); aktuelle
  Bildschirmaufnahmen der Dozenten-Anwendung (Reiter «Mappings», Zuweisen, Import,
  Bearbeiten einer Zuordnung; bei der AP6-Abnahme wurden keine erstellt).
- **Formal offen:** Freigaben AP1.1, AP2.1, AP3, AP4 und AP7.4 (Gesamtabschluss; gesammelt in der
  Schlussabnahme, E-R-11); Budgetfragen (Abschnitt 7).
- **Entschieden (09./11.12.2026):** OA-3 bleibt bekanntes Verhalten; Q-2 und Q-14 (AP11) nur dokumentieren;
  in AP11 werden Fehler in geschützten Bereichen nur dokumentiert und übergeben.
- **Zurückgestellt:** AP10 (Kann-Ziel).
- **Nicht Teil der Transferarbeit:** Erweiterung um weitere Bussysteme (BACnet, Modbus u. a.);
  nur unverbindliche Perspektive in
  `docs/planung/Bestandsaufnahme_nach_AP9_und_MultiProtokoll_Perspektive.md`.

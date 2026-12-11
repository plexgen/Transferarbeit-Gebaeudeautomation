# Transferbericht (Entwurf)

> **Entwurf vom 11.12.2026.** Die Sachkapitel sind ausformuliert und belegt. Stellen mit **[Autor: …]** kann nur die
> verfassende Person schreiben. Stellen mit **[offen: …]** warten auf ein Ergebnis. Beides vor der Abgabe ersetzen oder
> streichen und die Gliederung mit den Vorgaben des Seminars abgleichen. Quellen und Nachweisstand:
> [Transferbericht_Vorbereitung.md](Transferbericht_Vorbereitung.md).

## 1. Einleitung

[Autor: Name, Klasse, Seminar, persönlicher Bezug zum Thema, Zeitraum der Arbeit]

Diese Transferarbeit entstand im Seminar «KI-Tools im Alltag». Sie zeigt an einem Beispiel aus dem eigenen Unterricht,
was sich mit einem KI-Programmierwerkzeug erreichen lässt und wo seine Grenzen liegen. Mit Claude Code wurde eine
bestehende Lernumgebung für Gebäudeautomation so erweitert, dass mehrere Teams gleichzeitig damit arbeiten können.

Kapitel 2 bis 4 beschreiben Ausgangslage, Ziele und Vorgehen, Kapitel 5 und 6 die Lösung und ihre Prüfung. Kapitel 7 bis
10 bewerten das Ergebnis, den Aufwand und den Einsatz der KI.

## 2. Ausgangslage

Im Unterricht lernen die Teams, wie Geräte eines Gebäudes über KNX, einen Standard der Gebäudeautomation, und über MQTT,
ein einfaches Nachrichtenprotokoll, zusammenarbeiten. Dafür gab es einzelne Python-Programme. Die zwei wichtigsten:

- Eine **Hallenbad-Simulation** (211 Zeilen) sendet Messwerte und Zustände über MQTT.
- Eine **KNX-MQTT-Bridge** (2452 Zeilen) übersetzt zwischen MQTT-Nachrichten und KNX-Telegrammen.

Für ein einzelnes Team genügte das. Bei mehreren Teams traten drei Probleme auf:

1. Die Bridge meldete sich immer mit derselben Kennung an. Mehrere Bridges am selben Broker, dem zentralen
   Nachrichtenverteiler, hätten sich gegenseitig getrennt.
2. Die Nachrichtenadressen der Bridge enthielten keine Teamnummer. Die Befehle eines Teams hätten auch die anderen
   erreicht.
3. Der Simulator liess sich nicht kontrolliert beenden, und die Lehrperson hatte keinen Überblick.

[Autor: Wie hat sich das im Unterricht gezeigt? Warum war es ein Anliegen?]

## 3. Ziele

| Stufe | Ziel |
|---|---|
| **Muss** | Grundlagen, Simulator für zehn Teams, Dozenten-Anwendung, Mapping-Verwaltung, konfigurierbare Bridge, Anzeige der KNX-Zustände, Gesamttest, Qualitätssicherung, Dokumentation (AP3–AP9, AP11, AP12) |
| **Soll** | sechs Verbesserungen für den Betrieb (S1–S6), z. B. geführte Einrichtung, Schutz vor Doppelstart, gut lesbare Anzeige bei jeder Skalierung |
| **Kann** | Programme als EXE-Dateien (AP10) |

Die Originalprogramme durften nicht verändert werden. Weitere Bussysteme gehörten nicht zum Auftrag.

## 4. Vorgehen

### 4.1 Arbeitspakete mit Freigabe

Die Arbeit war in Pakete unterteilt. Für jedes galt derselbe Ablauf: Claude Code schlägt vor, der Auftraggeber gibt frei,
Claude Code setzt um und protokolliert, der Auftraggeber prüft. Erst dann folgte das nächste Paket. Entstanden sind
rund 30 Protokolle und 48 Programmstände in der Versionsverwaltung.

### 4.2 Regeln für die KI

Eine Regeldatei (`CLAUDE.md`) legte fest, was die KI durfte. Die wichtigsten Regeln:

- Originaldateien nur lesen.
- Nur das freigegebene Paket bearbeiten.
- Keine Architekturentscheide, Installationen oder Veröffentlichungen ohne Freigabe.
- Nicht geprüfte Eigenschaften ausdrücklich als nicht geprüft bezeichnen.

### 4.3 Aufgabenteilung

| Mensch | KI |
|---|---|
| Ziele, Prioritäten, Architekturentscheide | Vorschläge mit Vor- und Nachteilen |
| Freigaben und Abnahmen | Code, Tests, Dokumentation |
| Bedienung von KNX Virtual, Sichtprüfungen | automatisierte Tests, Auswertung |

[Autor: Wie viel Zeit brauchte das Prüfen? Welche Vorschläge wurden abgelehnt oder geändert?]

## 5. Lösung

```
 Dozenten-PC                         Team-PC (je Team)
 +--------------------------+        +-------------------------+
 | Dozenten-Anwendung       |        | KNX-MQTT-Bridge         |
 | Simulatoren (bis 10)     |        | KNX Virtual             |
 +------------+-------------+        +------------+------------+
              |                                   |
              +--------- MQTT-Broker -------------+
```

- **Dozenten-Anwendung:** Die Lehrperson verwaltet Teams und Zuordnungen, startet Simulatoren und sieht Nachrichten und
  KNX-Zustände aller Teams an einem Ort.
- **Simulator:** Die ursprüngliche Simulation blieb erhalten. Neu läuft sie je Team als eigener Prozess und lässt sich
  sauber beenden.
- **Bridge:** Sie wurde neu entwickelt. Welche MQTT-Nachricht welches KNX-Telegramm auslöst, steht nicht mehr im
  Programm, sondern in einer Datei je Team. Die Teams lösen dieselbe Aufgabe so auf unterschiedliche Weise.
- **Trennung der Teams:** Jede Nachrichtenadresse enthält die Teamnummer, und jedes Programm hat eine eigene Kennung.
  Damit sind die Probleme 1 und 2 aus Kapitel 2 gelöst.

Der Programmcode umfasst rund 12 100 Zeilen Python und 3600 Zeilen Weboberfläche.

[Autor: ein bis zwei Bilder einfügen, sobald die Aufnahmen BA-1 bis BA-12 vorliegen]

## 6. Qualitätssicherung

### 6.1 Automatisierte Tests

Zur Lösung gehören **1335 automatisierte Tests** und ein Selbsttest, der die Dozenten-Anwendung in einem echten Fenster
durch 103 Fälle führt. In der Qualitätssicherung vom 11.12.2026 (AP11) liefen beide dreimal vollständig und ohne Fehler.
Am Programmcode war keine Korrektur nötig.

### 6.2 Prüfungen mit echter Umgebung

| Prüfung | Ergebnis |
|---|---|
| Bridge mit KNX Virtual (AP7.6) | Licht, Dimmer, Rollladen und Jalousie im festgelegten Umfang nachgewiesen |
| Mehrteambetrieb (AP7.7) | Trennung der Teams nachgewiesen; zwei gleichzeitige KNX-Verbindungen nicht bestanden |
| KNX-Zustände (AP8) | alle elf Realtests bestanden |
| Gesamttest (AP9) | drei Bridges, zehn Simulatoren und die Dozenten-Anwendung liefen gemeinsam, auch nach einem Neustart des Brokers |
| Neuinstallation (AP12) | in einer neuen Python-Umgebung erfolgreich, alle Tests fehlerfrei |

### 6.3 Was nicht nachgewiesen ist

- **Mehrere PCs:** Alle Prüfungen liefen auf einem PC.
- **Zwei Teams am selben KNX Virtual:** Das funktioniert nicht zuverlässig. Jedes Team braucht einen eigenen PC mit KNX
  Virtual.
- **Genau ein Telegramm je Befehl:** Das ist nur indirekt belegt.
- **Datentypen:** Nicht alle sechs sind mit KNX Virtual geprüft. Eine echte KNX-Anlage war nicht beteiligt.
- **Anzeige bei vergrösserter Windows-Skalierung:** [offen: Ergebnis der Sichtprüfung S4/OA-4]

## 7. Ergebnisse

| Ziel | Stand 11.12.2026 |
|---|---|
| Muss AP3–AP9 | umgesetzt; einzelne formale Freigaben folgen in der Schlussabnahme |
| Muss AP11 Qualitätssicherung | automatisierter Teil durchgeführt; [offen: Auswertung der Sichtprüfung] |
| Muss AP12 Dokumentation | Anleitungen geschrieben; [offen: Bilder und Abnahme] |
| Soll S1, S2, S3, S5, S6 | erfüllt |
| Soll S4 Anzeige | [offen: Sichtprüfung] |
| Kann AP10 EXE-Dateien | zurückgestellt |

[offen: Ergebnis der Schlussabnahme]

[Autor: Nutzen für den eigenen Unterricht. Wird die Lösung eingesetzt, und was sagen Lernende oder Kolleginnen und
Kollegen dazu?]

## 8. Planung und Aufwand

| Zeitpunkt | Budget |
|---|---|
| Projektbeginn | 10 Arbeitstage |
| 20.11.2026 | 15 Arbeitstage |
| 05.12.2026 | 28 Arbeitstage ab 07.12.2026; technische Arbeit insgesamt höchstens 30 Arbeitstage |

Bis 06.12.2026 sind 6,75 Arbeitstage erfasst, für AP8 am 07.12.2026 weitere 3,25 Stunden (0,41 Arbeitstage zu 8 Stunden).
[offen: Aufwand ab 08.12.2026. Ohne diese Angabe lässt sich kein Gesamtaufwand ausweisen.]

[Autor: Warum wurde das Budget zweimal erhöht?]

## 9. Reflexion zum Einsatz der KI

Die folgenden Beobachtungen sind in den Protokollen belegt. Die persönliche Wertung gehört darunter.

**Was gut funktionierte**

- Kleine Pakete mit Freigabe hielten den Umfang unter Kontrolle.
- Tests entstanden mit dem Code. Spätere Änderungen liessen sich dadurch jederzeit vollständig prüfen.
- Grenzen wurden offen benannt: «Nicht bestanden» und «nicht nachgewiesen» stehen so in den Protokollen.

**Wo die KI Fehler machte**

- In einem Test verband sich das Programm versehentlich mit einem öffentlichen Server (AP7.5). Eine Regel
  zu den Testbefehlen soll das seither verhindern.
- Beim Gesamttest waren einzelne Läufe wegen Fehlern in den Prüfwerkzeugen ungültig und mussten wiederholt werden (AP9).
- Beim Entwurf der Einschränkungsliste beschrieb die KI drei Punkte falsch. Der Vergleich mit den eigenen Protokollen
  deckte es auf (AP12).

**Was daraus folgt**

- Aussagen der KI brauchen einen Beleg. Ein überzeugender Text ist noch kein Nachweis.
- Tests an der echten Anlage und Sichtprüfungen kann die KI nicht ersetzen.

[Autor: Was war überraschend? Was würde ich nächstes Mal anders machen? Was habe ich selbst gelernt, und was hat mir die
KI abgenommen? Wie übertrage ich das auf den Berufsalltag?]

## 10. Fazit und Ausblick

Die Lernumgebung ist von Einzelprogrammen zu einer gemeinsamen Lösung für bis zu zehn Teams geworden. Auf einem PC ist
der gemeinsame Betrieb nachgewiesen, KNX dabei mit je einer Verbindung nacheinander. Der Einsatz mit mehreren PCs ist
der wichtigste nächste Schritt.

Denkbar wäre später die Erweiterung auf andere Bussysteme. Sie war nicht Teil dieser Arbeit.

[Autor: persönliches Schlusswort]

## Anhang

- Protokolle aller Arbeitspakete: `docs/arbeitspakete/`
- Architektur und Entscheide: `docs/architektur/`
- Anleitungen: `docs/bedienung/`
- [offen: Bezeichnung des Abgabestands in der Versionsverwaltung]

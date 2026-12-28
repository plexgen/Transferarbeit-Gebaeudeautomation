# Rückmeldung S4/OA-4

Ausgefüllt von Claude Code nach den Angaben und Entscheiden des Auftraggebers vom 28.12.2026. Grundlage:
Arbeitsprotokoll `pruefprotokoll_20261228.md` in der Prüfumgebung.

Datum: 28.12.2026  Von: 21:04 (erster belegter Zeitpunkt) Bis: 22:14 Uhr (letzter belegter Zeitpunkt)

Die Zeitangaben betreffen den **gesamten Prüftermin**, nicht allein S4/OA-4. Sie stammen aus Dateizeitstempeln:
`skalierung_vorher.txt` 21:04:28 (V-3) und `skalierung_nachher.txt` 22:13:52 (A-3). 21:04 ist nur der erste belegte
Zeitpunkt, kein gesicherter Prüfungsbeginn: V-1 und V-2 lagen davor, ohne eigenen Zeitstempel. Im selben Zeitraum
fanden ausser S4/OA-4 auch die Sichtprüfung IV-9, der KNX-Teil (IV-6, BA-8, BA-11) und die Aufnahmen BA-1 bis BA-12
statt. Wie viel Zeit davon auf S4/OA-4 entfiel, ist nicht erfasst. Ein Vorlauf von 20:32 bis 20:59 zählt nicht.

Skalierung vorher: 150 %  Skalierung nachher: 150 %

Beide Dateien zeigen «AppliedDPI 144 = 150 %». Der Registry-Wert blieb während des ganzen Termins auf 144, weil er sich
erst nach dem Abmelden ändert. 125 % und 100 % stellte der Auftraggeber in den Windows-Einstellungen ein; die Wirkung war
nach dem Neustart beider Anwendungen sichtbar (Fenstergrössen, Schriftgrösse, Schärfe der Bridge).

**Ergebnis:** B = bestanden, BB = bestanden mit Befund, N = nicht bestanden, – = nicht geprüft.

**Prüfpunkte:** P1 Text abgeschnitten, P2 Überlappung, P3 Bildlaufleiste fehlt, P4 Knopf nicht erreichbar,
P5 Schrift unscharf, P6 Statuszeile nicht sichtbar, P7 Fenster ragt über den Bildschirm.

| Zelle | Ergebnis | Prüfpunkt und Beobachtung | Aufnahmen vorhanden |
|---|---|---|---|
| D-150-max | BB | P1: Spalte «MQTT-Topic» im Vorlagen-Editor in den Eingabefeldern gekürzt (z. B. «Beleuchtung/Erdgeschc»); Inhalt durch Klick ins Feld lesbar. P2–P6 ohne Befund: vier Reiter angesehen, senkrechte Bildlaufleiste, Statuszeile vollständig | 4 (`S4_D_150_max_mappings`, `_simulatoren`, `_monitor`, `_zustaende`) |
| D-150-std | BB | P1: Topic-Felder gekürzt wie bei max. Tabelle «Zuordnungen» rechts bei «Übersetzu…» abgeschnitten, waagrechte Bildlaufleiste sichtbar, «Aktiv» und «✕» erreichbar. P2–P7 ohne Befund (Auftraggeber: «alles gut» für alle vier Reiter) | 1 (`S4_D_150_std_mappings`), **nicht ablegbar**: fremdes Fenster im Bild |
| D-150-min | BB | P1: Topic-Felder stärker gekürzt. Beide Bereiche mit Bildlaufleisten; alle Knöpfe sichtbar; Statuszeile vollständig; P7 erfüllt. Editor senkrecht und waagrecht durchgerollt, ganz bedienbar; «Zuweisen an Teams …» ganz bedienbar, abgebrochen, Datenbank unverändert | 5 (`S4_D_150_min_mappings`, `_simulatoren`, `_monitor`, `_zustaende`, `_editor`), **nicht ablegbar**: fremdes Fenster im Bild |
| OA-4 B1 | nicht auslösbar | Bei Mindestgrösse und 150 % erscheint im Reiter «Simulatoren» **keine** waagrechte Bildlaufleiste; alle Spalten bis «Aktionen» sichtbar, alle Knöpfe bedienbar. Entscheid Auftraggeber: **B1 erledigt** | 2 (`OA4_B1_links`, `OA4_B1_rechts`), **nicht ablegbar**: fremdes Fenster im Bild |
| OA-4 G8 | B | Schritte 1–6 wie erwartet: «Start» anklickbar; nach dem Klick «startet …», «Start» sofort grau, «Stopp» anklickbar; weitere Klicks ohne Wirkung; bei «läuft» keine Wirkung, Neustarts 0/3; Broker-Protokoll: im Prüfzeitraum von G8 **genau eine** Verbindung des Team-1-Simulators `ga-t1-sim` (Verbindung 21:24:57, Trennung 21:27:01); die spätere Verbindung während BA-6 (21:50:55 bis 21:52:25) gehört nicht zum G8-Prüfzeitraum (drei ältere Zeilen aus dem Vorlauf nicht gezählt); «Stopp» → «gestoppt», «Start» wieder anklickbar. Dozent-Protokoll: Start Nr. 1 um 21:24:57, gestoppt 21:27:01 | 2 (`OA4_G8_startet`, `OA4_G8_laeuft`), **nicht ablegbar**: fremdes Fenster im Bild; Beleg im Broker-Protokoll |
| B-150-std | BB | P5: Schrift leicht unscharf, lesbar. P1: im Reiter «Diagnose» Spalte «Meldung» abgeschnitten («… could not»), ohne waagrechte Bildlaufleiste; die volle Meldung steht nur für den letzten Versuch oben im Statusbereich. Statusbereich vollständig, «Bridge beenden» erreichbar, alle drei Reiter | 3 (`S4_B_150_std_zuordnungen`, `_monitor`, `_diagnose`) |
| B-150-min | BB | P5: unscharf. P1: Rückmeldung «… mit 2 Zuordnungen ist ak[tiv] und gespeichert» rechts abgeschnitten, ohne Bildlauf; Diagnose-Spalte «Meldung» abgeschnitten ohne waagrechte Leiste. Zuordnungstabelle nur 2 Zeilen, Diagnose-Protokoll 3 Zeilen hoch (Auftraggeber: stört nicht). Alles erreichbar; P7 erfüllt | 3 (`S4_B_150_min_zuordnungen`, `_monitor`, `_diagnose`) |
| B-150-max | BB | P5: leicht unscharf, lesbar. Tabelle nutzt die Fläche, nichts verschoben; Spalte «Topic» in der Tabelle gekürzt («…/Buero»), vollständig im Detailbereich | 1 verlangt (`S4_B_150_max_zuordnungen`), zusätzlich `_monitor`, `_diagnose` |
| B-150-dlg | B | Dialog «Mapping-Datei wählen» ganz sichtbar: `C:\GA-Bilder` mit beiden JSON-Dateien, Filter «JSON-Dateien», «Öffnen» und «Abbrechen» (Auswertung der internen Aufnahme durch Claude Code). Keine Datei übernommen: `aktive_konfiguration.json` unverändert (Zeitstempel 21:07:33, Kontrolle Claude Code). **Nicht ausreichend belegt:** Der Auftraggeber hat auf die Frage nach Sichtbarkeit und unveränderten Zuordnungen nur «abgelegt» gemeldet; Sichtbarkeit, «Abbrechen» und unveränderte Zuordnungen sind von ihm nicht ausdrücklich bestätigt | 1 (`S4_B_150_dlg`), **nicht ablegbar**: Persönliches im Navigationsbereich (Entscheid: nur intern) |
| D-125-max | BB | P1: Topic-Felder leicht gekürzt. Sonst ohne Befund: Mappings mit allen 15 Zeilen und allen Knöpfen ohne Bildlauf, Simulatoren Teams 1–10, Monitor, Zustände, Statuszeile vollständig | 1 (`S4_D_125_max_mappings`) |
| D-125-min | B | Mindestgrösse; Simulatoren mit Spalte «Aktionen» und senkrechter Leiste; Mappings mit Bildlaufleisten; Monitor und Zustände vollständig; P7 erfüllt | 1 (`S4_D_125_min_simulatoren`) |
| B-125-std | BB | P5: unscharf. P1: Diagnose-Spalte «Meldung» abgeschnitten ohne waagrechte Leiste (wie 150 %). Statusbereich, «Bridge beenden», Zuordnungen mit Leisten, Monitor, Diagnose | 1 (`S4_B_125_std_zuordnungen`) |
| B-125-min | BB | P5: unscharf. P1: Diagnose-Spalte «Meldung» abgeschnitten wie bei B-125-std. Alles erreichbar; Tabelle niedrig, Diagnose-Protokoll 3 Zeilen; P7 erfüllt | 1 (`S4_B_125_min_zuordnungen`) |
| D-100-max | BB | P1: Topic-Felder gekürzt (in der Aufnahme z. B. «…/Buero/EIN_AI», «…/Hauptschalte», «…/Dimmen/COI»). Sonst ohne Befund: alle 15 Zeilen und Knöpfe, Simulatoren Teams 1–10, Zustände, Statuszeile vollständig | 1 (`S4_D_100_max_mappings`) |
| D-100-min | B | Mindestgrösse; Simulatoren mit Formular, Spalten bis «Aktionen», senkrechter Leiste; Mappings mit Leisten; Monitor und Zustände vollständig; P7 erfüllt. Dialog «Öffnen» (über «Importieren …») in `C:\GA-Bilder` ganz sichtbar, Filter «JSON Dateien (*.json)»; Auftraggeber auf die Frage nach Sichtbarkeit und Import: «passt»; nichts importiert: `s4.db` unverändert, Dozent-Protokoll ohne Import (Kontrolle Claude Code) | 2 (`S4_D_100_min_simulatoren`; `S4_D_100_import` **nicht ablegbar**: Persönliches im Navigationsbereich, Entscheid: nur intern) |
| B-100-std | BB | P5 ohne Befund: Schrift **scharf**. P1: Diagnose-Spalte «Meldung» abgeschnitten («… could not») ohne waagrechte Leiste. Statusbereich, «Bridge beenden», alle Reiter vollständig | 1 (`S4_B_100_std_zuordnungen`) |
| B-100-min | BB | P5 ohne Befund: scharf. P1: Rückmeldung rechts abgeschnitten («ist ak»), Spaltenkopf «Übersetzung» abgeschnitten, Diagnose-Spalte «Meldung» abgeschnitten. Tabelle 2 Zeilen, Diagnose-Protokoll 3 Zeilen hoch. Alle Reiter und «Bridge beenden» erreichbar; P7 erfüllt | 1 (`S4_B_100_min_zuordnungen`) |
| 175 % (freiwillig) | – | nicht geprüft | – |

## Befunde im Einzelnen

Für jedes BB oder N eine Zeile:

| Nr. | Zelle | Was ist zu sehen? | Was wäre richtig? | Wiederholbar? | Stört es im Unterricht? |
|---|---|---|---|---|---|
| 1 | B-150-std, B-150-min, B-150-max, B-125-std, B-125-min | Bridge-Schrift bei 125 % und 150 % unscharf, lesbar; bei 100 % scharf | scharfe Schrift bei jeder Skalierung | ja, bei jedem Start | Entscheid E-R-12: annehmbar, nur dokumentieren |
| 2 | alle B-Zellen | Reiter «Diagnose»: Spalte «Meldung» abgeschnitten, keine waagrechte Bildlaufleiste; volle Meldung nur für den letzten Versuch im Statusbereich | Meldung ganz lesbar oder über Bildlauf erreichbar | ja | nicht beurteilt |
| 3 | B-150-min, B-100-min | Rückmeldung nach «Mapping-Datei übernehmen» rechts abgeschnitten («… ist ak»), ohne Bildlauf; bei B-100-min auch Spaltenkopf «Übersetzung» | Rückmeldung umbrochen oder ganz sichtbar | ja, bei Mindestgrösse | nicht beurteilt |
| 4 | B-150-min, B-125-min, B-100-min | Zuordnungstabelle nur 2 Zeilen, Diagnose-Protokoll 3 Zeilen hoch | – (Beobachtung) | ja, bei Mindestgrösse | nein (Auftraggeber zu B-150-min) |
| 5 | D-150-max, D-150-std, D-150-min, D-125-max, D-100-max | Vorlagen-Editor: MQTT-Topics in den Eingabefeldern gekürzt; Inhalt durch Klick ins Feld lesbar | Topic ganz sichtbar | ja | nicht beurteilt |

## Gesamturteil

Schärfe der Bridge-Oberfläche bei 125 % und 150 % (Entscheid E-R-12):

- [x] annehmbar, nur dokumentieren
- [ ] soll korrigiert werden (braucht eine gesonderte Freigabe, da `src/bridge/gui/` geschützt ist)

S4: [ ] bestanden  [x] bestanden mit Befund  [ ] nicht bestanden

OA-4: [x] B1 bestätigt (nicht auslösbar; vom Auftraggeber als erledigt entschieden)  [x] G8 bestätigt

Bemerkungen:

- Nicht im Projekt abzulegen sind wegen eines fremden Fensters `S4_D_150_std_mappings.png`, die fünf
  `S4_D_150_min_*.png` und die vier `OA4_*.png`, wegen persönlicher Angaben `S4_B_150_dlg.png` und `S4_D_100_import.png`.
  Die Ergebnisse dieser Zellen stützen sich auf die Sichtprüfung des Auftraggebers und das Arbeitsprotokoll; die beiden
  Dialogaufnahmen bleiben nur intern im Prüfordner.
- OA-4 ohne abgelegtes Bild: G8 ist durch das Broker-Protokoll und das Arbeitsprotokoll belegt, B1 durch das
  Arbeitsprotokoll. Die Tests werden nicht wiederholt (Entscheid Auftraggeber).
- Ein grosser Teil der Aufnahmen entstand mit Erlaubnis des Auftraggebers durch Claude Code.
- Abweichungen AW-1 bis AW-5 siehe Arbeitsprotokoll. AW-3 (Vorlauf-Zeilen im Broker-Protokoll) ist bei G8-5
  berücksichtigt; die übrigen betreffen kein S4- oder OA-4-Ergebnis.

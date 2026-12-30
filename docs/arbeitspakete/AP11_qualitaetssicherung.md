# AP11 – Protokoll: Qualitätssicherung und Fehlerbehebung

| | |
|---|---|
| **Datum** | 11.12.2026; nachgeführt 29.12.2026 (Ergebnisse des Prüftermins S4/OA-4 vom 28.12.2026) |
| **Status** | **formell abgenommen mit Einschränkung** (Entscheid des Auftraggebers vom 29.12.2026, Auftrag «Etappe 5»; Kapitel 9). Einschränkung: Die S4-Befunde 2, 3 und 5 bleiben «nicht beurteilt» und **nicht klassifiziert**; V-AP11-2 bleibt teilweise. Stand davor (29.12.2026, Etappe 3): **fachlich dokumentiert, noch durch den Auftraggeber abzunehmen.** Q-4 und Q-8 eingeordnet; bei Q-13 sind die S4-Befunde 2, 3 und 5 **noch nicht klassifiziert** (Entscheid 29.12.2026), weil ihre Unterrichtsrelevanz nicht beurteilt ist (Kapitel 4a). V-AP11-2 deshalb weiterhin teilweise. AP11 ist nicht formell abgeschlossen |
| **Freigabe** | «AP11 darf jetzt durchgeführt werden.» (Folgeauftrag «AP11 autonom durchführen und AP12 abschliessen vorbereiten», 11.12.2026); Nachführung: Auftrag «Etappe 3 – Teil 1» (29.12.2026) |
| **Grundlagen** | [AP11-Konzept](AP11_konzept_qualitaetssicherung.md), [AP11-Prüfliste](AP11_pruefliste.md) |
| **Nachweise** | [nachweise/AP11/](nachweise/AP11/LIESMICH.md); Prüftermin S4/OA-4: [nachweise/S4/](nachweise/S4/LIESMICH.md) (Commit `4b1ff61`) |
| **Ist-Aufwand** | **noch nicht erfasst** |

## 1. Ergebnis

- Drei vollständige Regressionen: je **1335 von 1335 Tests** bestanden und **103 von 103** Fällen im GUI-Selbsttest.
- Kein Fehler der Klasse K1 oder K2 gefunden.
- **Keine Codeänderung:** Es gab keinen Fehlernachweis, der eine Korrektur im erlaubten Umfang verlangt hätte.
- Fünf Auffälligkeiten (vier K3, eine K4) dokumentiert und übergeben (Kapitel 5).
- Die Regressionseinschränkung aus AP7.6 (K18) ist abgelöst.
- **Nachtrag 29.12.2026:** Prüftermin S4/OA-4 am 28.12.2026 durchgeführt: S4 bestanden mit Befund, OA-4 B1 nicht
  auslösbar und erledigt, G8 bestanden; E-R-12 angenommen, keine Codeänderung (Kapitel 4a). Seit `051a377` ist
  bis `2874c7b` kein Code geändert (`git diff 051a377 2874c7b -- src tests config original` leer); die Regression
  gilt deshalb weiter.

## 2. Voraussetzungen

| Nr. | Voraussetzung | Ergebnis |
|---|---|---|
| VS-1, VS-2 | S4/OA-4 durchgeführt, E-R-12 entschieden | am 11.12.2026 **nicht erfüllt**; der Auftraggeber hat den Prüftermin verschoben und AP11 trotzdem freigegeben. **Nachträglich erfüllt am 28.12.2026:** Prüftermin durchgeführt, E-R-12 entschieden («annehmen»); Belege: [Rückmeldung](nachweise/S4/rueckmeldung.md), [Arbeitsprotokoll](nachweise/S4/pruefprotokoll_20261228.md), Entscheide des Auftraggebers |
| VS-3 | Freigabe | erfüllt |
| VS-4 | Ausgangsstand | `051a377`; `src/`, `tests/`, `config/`, `original/` ohne Änderung |
| VS-5 | Umgebung | Python 3.14.10; paho-mqtt 2.2.0, xknx 3.20.0, pywebview 6.2.1 |
| VS-6, VS-7 | keine störenden Programme, Bildschirm entsperrt | erfüllt; keine GUI-Tests übersprungen |
| VS-8 | Ablage | `%LOCALAPPDATA%\Temp\transferarbeit_ap11\`, Archivfassung in `nachweise/AP11/` |

## 3. Soll und Ist der Regression

T-0 ist der Ausgangslauf. Weil kein Code geändert wurde, prüfen T-2a und T-2b denselben Stand.

| Nr. | Prüfung | Soll | T-0 | T-2a | T-2b | Ergebnis |
|---|---|---|---|---|---|---|
| R-1 | `tests/grundlagen` | 312 OK | 312 OK (7 s) | 312 OK (7 s) | 312 OK (7 s) | bestanden |
| R-2 | `tests/bridge` | 539 OK | 539 OK (55 s) | 539 OK (54 s) | 539 OK (54 s) | bestanden |
| R-3 | `tests/gui` | 146 OK | 146 OK (8 s) | 146 OK (8 s) | 146 OK (8 s) | bestanden |
| R-4 | `tests/dozent` | 302 OK | 302 OK (116 s) | 302 OK (116 s) | 302 OK (115 s) | bestanden |
| R-5 | `tests/simulator` | 36 OK | 36 OK (17 s) | 36 OK (17 s) | 36 OK (17 s) | bestanden |
| – | Summe | **1335** | **1335** | **1335** | **1335** | bestanden |
| R-6 | GUI-Selbsttest | 103/103 | 103/103 (82 s) | 103/103 (82 s) | 103/103 (82 s) | bestanden |
| R-7 | `pip check` | kein Befund | kein Befund | kein Befund | kein Befund | bestanden |
| R-8 | Statische Prüfungen | OK | 33 OK | 33 OK | 33 OK | bestanden |
| R-9 | Prüfsummen | unverändert | unverändert | – | unverändert (nach T-2b) | bestanden |

Die Tests liefen mit `-B -W error::DeprecationWarning` und im Simulatorordner nur mit `test_[pst]*.py`. Es gab keine
Verbindung zu einem öffentlichen Broker und keine zu KNX Virtual.

**K18 (AP7.6):** Damals blieben 69 Tests unausgeführt. Mit drei vollständigen, fehlerfreien Läufen ist diese
Einschränkung für den heutigen Stand abgelöst. Das AP7.6-Protokoll bleibt als historischer Nachweis unverändert.

## 4. Bewertung der Mängelliste

| Nr. | Mangel | Klasse | Ergebnis 11.12.2026 |
|---|---|---|---|
| Q-1 | Docstring in `src/common/einzelinstanz.py:13` «noch nicht eingebunden» | K4 | besteht; geschützt, **übergeben** (Ü-1) |
| Q-2 | Umlaute in umgeleiteter Ausgabe | K3 | wie entschieden **nur dokumentiert**, nicht behoben. Abhilfe in `installation.md` 3.5, `dozent.md` 8.0, `bridge.md` 8 und `einschraenkungen.md` 6 vorhanden; Wirkung am 11.12.2026 belegt ([AP12-Protokoll](AP12_dokumentation.md), E-6) |
| Q-3 | Tcl-Meldung `…_takt` | K3 | je Lauf 19 Meldungen, kein Testfehler; Ursache bekannt, geschützt, **übergeben** (Ü-2) |
| Q-4 | DPI und Fenstergrösse der Bridge | offen; **K3 seit 29.12.2026** | Vorprüfung in Kapitel 6; Klasse erst nach S4 und E-R-12. **Nachtrag:** eingeordnet in Kapitel 4a |
| Q-5, Q-6, Q-7, Q-9, Q-10 | bekannte Punkte aus AP7.5 und AP6 | K3 bzw. akzeptiert | unverändert; in `einschraenkungen.md` oder im Herkunftsprotokoll vorhanden |
| Q-8 | Dateidialog der Bridge | offen; **erledigt durch Ablage seit 29.12.2026** | nur in S4 (Zelle B-150-dlg) prüfbar. **Nachtrag:** eingeordnet in Kapitel 4a |
| Q-11 | Bezeichnungen eingehender Telegramme | K3 | als Grenze dokumentiert (`einschraenkungen.md` 5) |
| Q-12 | OA-3 «startet …» | K3 | bekanntes Verhalten, nicht geändert; `dozent.md` 5.3 |
| Q-13 | Befunde aus S4/OA-4 | offen; **teilweise eingeordnet seit 29.12.2026** | Prüftermin verschoben. **Nachtrag:** Prüftermin am 28.12.2026; Einordnung je Befund in Kapitel 4a |
| Q-14 | mittelbare Pakete nicht festgelegt | K3 | dokumentiert. `pip list` vom 11.12.2026 stimmt mit `installation.md` 3.4 (Spalte «Projektumgebung») überein; keine Fixierung |

## 4a. Einordnung nach dem Prüftermin S4/OA-4 (Nachtrag 29.12.2026)

Grundlagen: [Rückmeldung](nachweise/S4/rueckmeldung.md#befunde-im-einzelnen) (Befunde 1 bis 5),
[Arbeitsprotokoll](nachweise/S4/pruefprotokoll_20261228.md) mit den Entscheiden des Auftraggebers vom 28.12.2026 und
der Entscheid vom 29.12.2026 zu Q-8. Klassen nach [Restarbeitsplanung](../planung/Restarbeitsplanung_Abschluss_Transferarbeit.md)
5.2. Kapitel 4 bleibt als Stand vom 11.12.2026 erhalten.

**Ergebnis des Prüftermins:** S4 bestanden mit Befund; OA-4 B1 nicht auslösbar (keine waagrechte Bildlaufleiste bei
Mindestgrösse und 150 %), vom Auftraggeber als erledigt entschieden; OA-4 G8 bestanden; E-R-12 «annehmen»: die
Unschärfe der Bridge bei 125 und 150 % ist eine bekannte Einschränkung, keine Codeänderung.

| Nr. | Befund | Klasse | Begründung und Beleg | Umgang |
|---|---|---|---|---|
| Q-4 / S4-Befund 1 | Bridge-Schrift bei 125 und 150 % unscharf, lesbar; bei 100 % scharf | K3 | Darstellung; S4 bestanden mit Befund; E-R-12 «annehmen» (28.12.2026) | dokumentiert in `einschraenkungen.md` 5 und `bridge.md` 9 Nr. 5; keine Codeänderung |
| Q-4, Q-13 / S4-Befund 4 | in der kleinsten Fenstergrösse Zuordnungstabelle 2 Zeilen, Diagnose-Protokoll 3 Zeilen (B-150-min, B-125-min, B-100-min); bestätigt Ü-3 ohne künstlich lange Meldungen | K3 | Darstellung; Auftraggeber zur niedrigen Tabelle bei 150 % in der kleinsten Fenstergrösse: «stört nicht» | dokumentiert in `einschraenkungen.md` 5 (zusammen mit Ü-3, Ü-4) |
| Q-4 / Ü-4 | Startfenster rechnerisch zu hoch für kleine oder stark skalierte Bildschirme | K3 (unverändert) | am Prüftermin nicht beobachtet; ein solcher Bildschirm stand nicht zur Verfügung | unverändert dokumentiert |
| Q-8 | Dateidialog der Bridge (Zelle B-150-dlg) | – (kein Mangel festgestellt) | Auswertung der internen Aufnahme durch Claude Code: Dialog «Mapping-Datei wählen» vollständig, `aktive_konfiguration.json` unverändert. Der Auftraggeber meldete nur «abgelegt»; Sichtbarkeit, «Abbrechen» und unveränderte Zuordnungen hat er nicht ausdrücklich bestätigt. Die Aufnahme ist wegen persönlicher Angaben nicht abgelegt. **Entscheid 29.12.2026:** B-150-dlg ist als abgelegt akzeptiert | **erledigt durch Ablage.** Damit ist die Ablage akzeptiert, kein weitergehender Funktionsnachweis. Den im Konzept zu Q-8 genannten Tk-Takt prüfte S4 nicht gesondert |
| Q-13 / S4-Befund 2 | Bridge, Reiter «Diagnose»: Spalte «Meldung» abgeschnitten, keine waagrechte Bildlaufleiste; die volle Meldung steht nur für den letzten Versuch im Statusbereich | **noch nicht klassifiziert** | Unterrichtsrelevanz vom Auftraggeber «nicht beurteilt» (28.12.2026); Entscheid 29.12.2026: vorerst nicht klassifizieren. **Fehlt:** ob ältere Meldungen des Protokolls im Unterricht vollständig gelesen werden müssen (dann Funktion beeinträchtigt, K2) oder ob die Kürzung nur die Darstellung betrifft (K3). Eine andere Stelle zum Lesen dieser Meldungen wurde in S4 nicht geprüft | dokumentiert in `einschraenkungen.md` 5 als «Befund, nicht beurteilt»; keine Korrektur (Fehler in geschützten Bereichen nur dokumentieren, Entscheid 11.12.2026) |
| Q-13 / S4-Befund 3 | Bridge, kleinste Fenstergrösse: Rückmeldung nach «Mapping-Datei übernehmen» rechts abgeschnitten; bei 100 % auch Spaltenkopf «Übersetzung» | **noch nicht klassifiziert** | wie Befund 2. **Fehlt:** ob die kleinste Fenstergrösse im Unterricht vorkommt und ob die gekürzte Rückmeldung dort gebraucht wird. In den Zellen mit Startgrösse (B-150-std, B-125-std, B-100-std) ist die Kürzung nicht als Befund vermerkt; ausdrücklich geprüft wurde die vollständige Rückmeldung dort nicht | wie Befund 2 |
| Q-13 / S4-Befund 5 | Dozenten-Anwendung, Vorlagen-Editor: MQTT-Topics in den Eingabefeldern gekürzt, durch Klick ins Feld lesbar | **noch nicht klassifiziert** | wie Befund 2. **Fehlt:** ob das Lesen durch Klick ins Feld im Unterricht als Umgehung genügt (K3) oder ob das Prüfen und Bearbeiten der Topics beeinträchtigt ist (K2) | dokumentiert in `einschraenkungen.md` 4 als «Befund, nicht beurteilt»; keine Korrektur |
| Q-13 / OA-4 B1, G8 | B1 nicht auslösbar; G8 bestanden | – (kein Mangel) | Entscheide des Auftraggebers 28.12.2026 | Ü-5 damit erledigt (Kapitel 5) |

**Lücke:** Die Befunde 2, 3 und 5 sind **noch nicht klassifiziert** (Entscheid 29.12.2026). Die Grenze zwischen K2
(«Funktion beeinträchtigt, Umgehung möglich») und K3 («Darstellung, Meldungstext, Komfort») hängt bei allen drei
davon ab, ob die betroffene Information im Unterricht gebraucht wird. Diese Beurteilung liegt beim Auftraggeber und
lässt sich aus den Unterlagen nicht ableiten. Für die Einordnung fehlt je Befund die in der Spalte «Begründung»
genannte Angabe.

## 5. Auffälligkeiten und Übergabe

| Nr. | Befund und Nachweis | Klasse | Ursache | Geschützt | Übergabe und Umgehung |
|---|---|---|---|---|---|
| Ü-1 | Docstring veraltet (Q-1) | K4 | Text stammt von vor AP7.7 | ja | Wartung nach der Abgabe; keine Wirkung |
| Ü-2 | Meldung `invalid command name "…_takt"` (Q-3) | K3 | `BridgeFenster` plant den Takt mit `after` (`src/bridge/gui/fenster.py:184` und `:234`) und bricht ihn vor `destroy` (`:319`) nicht ab | ja | Wartung nach der Abgabe; harmlos |
| Ü-3 | Bridge in Mindestgrösse mit zwei künstlich langen Fehlermeldungen (je rund 500 Zeichen): Die Zuordnungstabelle ist noch 1 Pixel hoch (Kapitel 6) | K3 | Statusbereich wächst, die Tabelle gibt nach | ja | Beobachtung in S4; Umgehung: Fenster vergrössern. **Nachtrag 29.12.2026:** in S4 ohne künstliche Meldungen 2 Zeilen sichtbar (S4-Befund 4, Kapitel 4a) |
| Ü-4 | Startfenster der Bridge braucht 837 logische Pixel Höhe. Auf kleinen oder stark skalierten Bildschirmen (z. B. Full HD bei 125 %: 864) bleibt mit Titel- und Taskleiste zu wenig Platz. **Berechnet, nicht beobachtet** | K3 | feste Startgrösse aus dem Inhalt | ja | S4 und E-R-12; Umgehung: 100 % Skalierung oder Fenster verkleinern |
| Ü-5 | Prüfanleitung OA-4 B1: Das Umstellen der Skalierung löst den Bildlauf nicht aus (Kapitel 6) | K4 | Mindestgrösse gilt in logischen Pixeln, also bei jeder Skalierung gleich | nein (Dokument) | S4-Prüfliste berichtigt; B1 bleibt **offen** (Kapitel 8 Nr. 3). **Nachtrag 29.12.2026:** B1 am 28.12.2026 nicht auslösbar, vom Auftraggeber als erledigt entschieden |

## 6. Automatisierte Vorprüfung zu S4/OA-4

Gemessen bei der vorhandenen Skalierung von 150 %, ohne etwas umzustellen. Die Messung **ersetzt die Sichtprüfung
nicht**: Schärfe, Lesbarkeit und Gesamteindruck beurteilt nur ein Mensch. Es wurden keine Bildschirmaufnahmen erstellt.

**Dozenten-Anwendung** (echtes Fenster, leere Testdatenbank, nachgebildeter MQTT-Client):

| Prüfung | Ergebnis |
|---|---|
| vier Reiter, jeweils maximiert, 1280 × 800 und 1024 × 700 | kein Eingabefeld und kein Knopf ausserhalb des Fensters, keine abgeschnittene Knopfbeschriftung |
| Fenster auf 600 × 400 setzen | bleibt bei 1024 × 700; die Mindestgrösse greift |
| B1: Simulatortabelle bei Mindestgrösse | Breite 947 von 947 Pixeln verfügbar: Die Tabelle passt, es gibt **keine** Bildlaufleiste |
| B1: Tabelle künstlich auf 500 Pixel verengt | Bildlaufleiste erscheint; nach dem Rollen sind alle vier Knöpfe der ersten Zeile sichtbar; Seitenkopf unverändert |

Damit ist der Bildlaufmechanismus technisch belegt. Dass ein Benutzer ihn bei 150 % auslösen kann, ist es nicht: Im
geprüften Zustand (gestoppte Simulatoren) gibt es dazu keinen Anlass.

**Bridge-Oberfläche** (echtes Tk-Fenster mit Attrappe statt Bridge):

| Prüfung | Ergebnis |
|---|---|
| drei Reiter in Startgrösse (801 × 837) und Mindestgrösse (760 × 640) | kein Element ausserhalb des Fensters, keine abgeschnittene Beschriftung; die Zuordnungstabelle ist in der Mindestgrösse 83 Pixel hoch |
| Fenster auf 400 × 300 setzen | bleibt bei 760 × 640 |
| lange Meldungen, Mindestgrösse | Tabelle verschwindet fast (Ü-3) |
| lange Meldungen, freie Grösse | Fenster wächst auf 987 Pixel bei 1067 Pixeln Bildschirmhöhe |
| DPI-Modus des Prozesses | 0 (nicht DPI-bewusst). Windows vergrössert das Bild; das Layout bleibt bei jeder Skalierung gleich, die Schrift wird voraussichtlich unscharf |

## 7. Abnahmekriterien

| Nr. | Kriterium | Stand |
|---|---|---|
| V-AP11-1 | Regression vollständig, T-2 zweimal grün, GUI-Selbsttest, `pip check` | **erfüllt** |
| V-AP11-2 | jeder Mangel klassifiziert und dokumentiert, übergeben oder behoben | **teilweise**: offen Q-4, Q-8, Q-13. **Stand 29.12.2026: weiterhin teilweise.** Q-4 (K3) und Q-8 (erledigt durch Ablage) eingeordnet; Q-13: Befunde 1 und 4 K3, B1 und G8 ohne Mangel; Befunde 2, 3 und 5 dokumentiert, aber **noch nicht klassifiziert** (Entscheid 29.12.2026, Kapitel 4a) |
| V-AP11-3 | alle K1 und K2 vorgelegt und entschieden | erfüllt, soweit geprüft (keine K1/K2); abschliessend erst nach S4. **Stand 29.12.2026:** unter den klassifizierten Befunden kein K1 und kein K2; für die noch nicht klassifizierten S4-Befunde 2, 3 und 5 keine Aussage |
| V-AP11-4 | keine bestehenden Tests geändert | **erfüllt** |
| V-AP11-5 | keine Änderung in geschützten Bereichen | **erfüllt** |
| V-AP11-6 | Prüfsummen unverändert | **erfüllt** (vor und nach der Durchführung geprüft) |
| V-AP11-7 | K18 abgelöst und vermerkt | **erfüllt** (Kapitel 3) |

## 8. Offen bis zum Abschluss

1. Prüftermin S4/OA-4 ([Prüfliste](nachweise/S4/pruefliste.md)); danach Q-4, Q-8 und Q-13 einordnen.
2. Entscheid E-R-12 zur Bridge-Anzeige.
3. OA-4 B1 bleibt gemäss Auftraggeber (11.12.2026) vorläufig **offen**: «In der automatischen Vorprüfung kein Fehler reproduziert; manuelle Sichtprüfung bei der vorgesehenen Skalierung ausstehend.»
4. Abnahme durch den Auftraggeber.

**Stand 29.12.2026:**

| Nr. | Punkt | Stand |
|---|---|---|
| 1 | Prüftermin S4/OA-4; Q-4, Q-8, Q-13 einordnen | Prüftermin am 28.12.2026 erledigt; Q-4 und Q-8 eingeordnet; Q-13 **teilweise**: Befunde 2, 3 und 5 noch nicht klassifiziert (Kapitel 4a), Einordnung durch den Auftraggeber offen |
| 2 | Entscheid E-R-12 | erledigt 28.12.2026: annehmen, keine Codeänderung |
| 3 | OA-4 B1 | erledigt 28.12.2026: nicht auslösbar, vom Auftraggeber als erledigt entschieden |
| 4 | Abnahme durch den Auftraggeber | **erledigt 29.12.2026:** abgenommen mit Einschränkung (Kapitel 9) |

Wird danach Code geändert, sind T-2a und T-2b zu wiederholen.

## 9. Abnahme (29.12.2026)

**Entscheid des Auftraggebers** (Auftrag «Etappe 5 – Entscheidumsetzung und Vorbereitung der Schlussabnahme»,
29.12.2026): «AP11 wird mit Einschränkung formell abgenommen.»

| Punkt | Festlegung |
|---|---|
| S4-Befunde 2, 3 und 5 | bleiben ausdrücklich «nicht beurteilt» und **nicht klassifiziert**; weder K2 noch K3 (Kapitel 4a). In `einschraenkungen.md` als «Befund, nicht beurteilt» geführt |
| V-AP11-2 | bleibt **teilweise** |
| V-AP11-3 | gilt nur für die klassifizierten Befunde: dort kein K1 und kein K2; zu den Befunden 2, 3 und 5 keine Aussage |
| S4-Gesamturteil | «bestanden mit Befund» (28.12.2026) bleibt unverändert |
| übrige Kriterien | V-AP11-1 und V-AP11-4 bis V-AP11-7 erfüllt (Kapitel 7) |

**Folge für AP10:** AP10 wurde am 29.12.2026 wieder aufgenommen und ändert voraussichtlich Code
([AP10-Konzept](AP10_konzept_exe.md)). Die Regression dieses Protokolls (Stand `051a377`) gilt nur bis dahin; danach
ist sie als Schlussregression SA-3 zu wiederholen ([Restarbeitsplanung](../planung/Restarbeitsplanung_Abschluss_Transferarbeit.md)
Kapitel 9).

Nachtrag 29.12.2026: AP10 ist umgesetzt (eine Änderung in `src/dozent/prozesse.py`, 13 neue Tests). SA-3 wurde
wiederholt: zweimal 1348 Tests OK, GUI-Selbsttest 103/103, `pip check` ohne Befund, statische Prüfungen 33 OK,
Prüfsummen gültig ([AP10-Protokoll](AP10_exe.md) Kapitel 6). Die Abnahme von AP11 bleibt davon unberührt.

Nachtrag 29.12.2026 (AP13): Mit dem Mapping-Editor der Teams kommt neuer Code in `src/editor/` und ein sechster
Testbereich `tests/editor/` hinzu; bestehender Code und bestehende Tests sind nicht geändert. SA-3 wurde mit sechs
Bereichen wiederholt ([AP13-Protokoll](AP13_team_mapping_editor.md) Kapitel 9). Die Qualitätsprüfung von AP11 (Stand
`051a377`) erfasst den Editor nicht; seine Prüfung steht im AP13-Protokoll. Die Abnahme von AP11 bleibt unberührt.

# AP11 – Protokoll: Qualitätssicherung und Fehlerbehebung

| | |
|---|---|
| **Datum** | 11.12.2026 |
| **Status** | **autonomer Teil durchgeführt, AP11 nicht abgeschlossen.** Es fehlen die S4/OA-4-Befunde (Q-4, Q-8, Q-13) und die Abnahme |
| **Freigabe** | «AP11 darf jetzt durchgeführt werden.» (Folgeauftrag «AP11 autonom durchführen und AP12 abschliessen vorbereiten», 11.12.2026) |
| **Grundlagen** | [AP11-Konzept](AP11_konzept_qualitaetssicherung.md), [AP11-Prüfliste](AP11_pruefliste.md) |
| **Nachweise** | [nachweise/AP11/](nachweise/AP11/LIESMICH.md) |
| **Ist-Aufwand** | **noch nicht erfasst** |

## 1. Ergebnis

- Drei vollständige Regressionen: je **1335 von 1335 Tests** bestanden und **103 von 103** Fällen im GUI-Selbsttest.
- Kein Fehler der Klasse K1 oder K2 gefunden.
- **Keine Codeänderung:** Es gab keinen Fehlernachweis, der eine Korrektur im erlaubten Umfang verlangt hätte.
- Fünf Auffälligkeiten (vier K3, eine K4) dokumentiert und übergeben (Kapitel 5).
- Die Regressionseinschränkung aus AP7.6 (K18) ist abgelöst.

## 2. Voraussetzungen

| Nr. | Voraussetzung | Ergebnis |
|---|---|---|
| VS-1, VS-2 | S4/OA-4 durchgeführt, E-R-12 entschieden | **nicht erfüllt**; der Auftraggeber hat den Prüftermin verschoben und AP11 trotzdem freigegeben |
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
| Q-4 | DPI und Fenstergrösse der Bridge | offen | Vorprüfung in Kapitel 6; Klasse erst nach S4 und E-R-12 |
| Q-5, Q-6, Q-7, Q-9, Q-10 | bekannte Punkte aus AP7.5 und AP6 | K3 bzw. akzeptiert | unverändert; in `einschraenkungen.md` oder im Herkunftsprotokoll vorhanden |
| Q-8 | Dateidialog der Bridge | offen | nur in S4 (Zelle B-150-dlg) prüfbar |
| Q-11 | Bezeichnungen eingehender Telegramme | K3 | als Grenze dokumentiert (`einschraenkungen.md` 5) |
| Q-12 | OA-3 «startet …» | K3 | bekanntes Verhalten, nicht geändert; `dozent.md` 5.3 |
| Q-13 | Befunde aus S4/OA-4 | offen | Prüftermin verschoben |
| Q-14 | mittelbare Pakete nicht festgelegt | K3 | dokumentiert. `pip list` vom 11.12.2026 stimmt mit `installation.md` 3.4 (Spalte «Projektumgebung») überein; keine Fixierung |

## 5. Auffälligkeiten und Übergabe

| Nr. | Befund und Nachweis | Klasse | Ursache | Geschützt | Übergabe und Umgehung |
|---|---|---|---|---|---|
| Ü-1 | Docstring veraltet (Q-1) | K4 | Text stammt von vor AP7.7 | ja | Wartung nach der Abgabe; keine Wirkung |
| Ü-2 | Meldung `invalid command name "…_takt"` (Q-3) | K3 | `BridgeFenster` plant den Takt mit `after` (`src/bridge/gui/fenster.py:184` und `:234`) und bricht ihn vor `destroy` (`:319`) nicht ab | ja | Wartung nach der Abgabe; harmlos |
| Ü-3 | Bridge in Mindestgrösse mit zwei künstlich langen Fehlermeldungen (je rund 500 Zeichen): Die Zuordnungstabelle ist noch 1 Pixel hoch (Kapitel 6) | K3 | Statusbereich wächst, die Tabelle gibt nach | ja | Beobachtung in S4; Umgehung: Fenster vergrössern |
| Ü-4 | Startfenster der Bridge braucht 837 logische Pixel Höhe. Auf kleinen oder stark skalierten Bildschirmen (z. B. Full HD bei 125 %: 864) bleibt mit Titel- und Taskleiste zu wenig Platz. **Berechnet, nicht beobachtet** | K3 | feste Startgrösse aus dem Inhalt | ja | S4 und E-R-12; Umgehung: 100 % Skalierung oder Fenster verkleinern |
| Ü-5 | Prüfanleitung OA-4 B1: Das Umstellen der Skalierung löst den Bildlauf nicht aus (Kapitel 6) | K4 | Mindestgrösse gilt in logischen Pixeln, also bei jeder Skalierung gleich | nein (Dokument) | S4-Prüfliste berichtigt; B1 bleibt **offen** (Kapitel 8 Nr. 3) |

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
| V-AP11-2 | jeder Mangel klassifiziert und dokumentiert, übergeben oder behoben | **teilweise**: offen Q-4, Q-8, Q-13 |
| V-AP11-3 | alle K1 und K2 vorgelegt und entschieden | erfüllt, soweit geprüft (keine K1/K2); abschliessend erst nach S4 |
| V-AP11-4 | keine bestehenden Tests geändert | **erfüllt** |
| V-AP11-5 | keine Änderung in geschützten Bereichen | **erfüllt** |
| V-AP11-6 | Prüfsummen unverändert | **erfüllt** (vor und nach der Durchführung geprüft) |
| V-AP11-7 | K18 abgelöst und vermerkt | **erfüllt** (Kapitel 3) |

## 8. Offen bis zum Abschluss

1. Prüftermin S4/OA-4 ([Prüfliste](nachweise/S4/pruefliste.md)); danach Q-4, Q-8 und Q-13 einordnen.
2. Entscheid E-R-12 zur Bridge-Anzeige.
3. OA-4 B1 bleibt gemäss Auftraggeber (11.12.2026) vorläufig **offen**: «In der automatischen Vorprüfung kein Fehler reproduziert; manuelle Sichtprüfung bei der vorgesehenen Skalierung ausstehend.»
4. Abnahme durch den Auftraggeber.

Wird danach Code geändert, sind T-2a und T-2b zu wiederholen.

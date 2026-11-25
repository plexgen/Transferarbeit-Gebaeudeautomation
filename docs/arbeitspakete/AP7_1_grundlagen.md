# AP7.1 – Grundlagen in `common`: Protokoll

| | |
|---|---|
| **Arbeitspaket** | AP7 KNX-MQTT-Bridge, Schritt 7.1 (Grundlagen in `common`, C1–C6) |
| **Status** | **formell abgenommen am 25.11.2026 (Kapitel 9).** C1, C2, C3 und C4 abgenommen; C5 formell abgenommen am 24.11.2026; C6 mit dem ersten AP7-Commit `88bdde0` versioniert (24.11.2026); G53c korrigiert und GUI-Selbsttest in zwei Läufen 97/97 bestanden (25.11.2026, Kapitel 8); G53c-Korrektur und Dokumentationsnachtrag mit Commit `3c4475f` versioniert (25.11.2026) |
| **Datum** | 24.11.2026; Nachtrag 25.11.2026 (Kapitel 8) |
| **Ausgangsstand** | bei Beginn von AP7.1: `main` = `origin/main` = `ece9700` (AP6 5d-3c); unversioniert: `docs/arbeitspakete/AP7_0c_detailkonzept.md`, `config/test/KNX Virtual Schalter.knxproj`. Seit 24.11.2026: `main` = `origin/main` = `88bdde0` (erster AP7-Commit, Kapitel 8.1) |
| **Grundlage** | `AP7_0c_detailkonzept.md`, Fassung 8 (1183 Zeilen), Kapitel 3.3–3.6, 7.1, 7.3, 10 (T-LAST-8), 12 |

*Historischer Stand vom 24.11.2026:* «Dieses Protokoll wird bis zur Gesamtabnahme von AP7.1 fortgeführt. Es
hält bisher nur die Abnahme der Teilschritte fest; eine Gesamtabnahme von AP7.1 ist damit **nicht** verbunden.»

**Aktueller Stand:** Die Gesamtabnahme von AP7.1 ist am 25.11.2026 erfolgt und in Kapitel 9 dokumentiert.

---

## 1. Freigaben und Entscheide zu AP7.1

| Gegenstand | Entscheid des Projektverantwortlichen |
|---|---|
| Detailkonzept AP7.0c, Fassung 8 | fachlich freigegeben; der Konzeptkopf (Status «Noch nicht freigegeben») wird vorerst nicht geändert, die Freigabe wird in diesem Protokoll dokumentiert |
| Umfang C5 | zusätzlich Gesamtarchitektur 1.1, 1.2, 3.3, 6.6 und Kapitel 9 sowie Entscheidungsprotokoll einschliesslich T3, T5, P7 und P10; Umsetzung erst im freigegebenen Schritt C5 |
| Nummerierung | jeder Entscheid aus F0–F10 und P1–P4 erhält eine eigene Nummer, fortlaufend E20 bis E34 |
| C4-Datentypen | `gueltigkeit_s`: Ganz- und Dezimalzahlen, `bool` und NaN abgelehnt; `startabfrage`: nur echtes `true`/`false` |
| C3-Basislänge | Test auch mit sehr langer, noch gültiger Basis nahe der Topic-Grenze; Client-ID immer ≤ 23 Zeichen |

### 1.1 Entscheide zur Umsetzung von C5 und Abnahme (24.11.2026)

Die folgenden zehn Entscheide hat der Projektverantwortliche nach der Bestandsaufnahme zu C5 getroffen; sie
sind in den drei C5-Dokumenten umgesetzt.

| Nr. | Gegenstand | Entscheid |
|---|---|---|
| 1 | W1 – Rahmenbedingung | Die bisherige Formulierung zur additiven Erweiterung von Simulator und Bridge wird an F0 (E20) angepasst: Der generische Bridge-Kern wird neu entwickelt; bestehende Bridge-Funktionen bleiben als konfigurierbare Fähigkeiten erhalten; die Aussage zur Tkinter-Oberfläche bleibt |
| 2 | W2–W8 – Gesamtarchitektur | Die zusätzlich identifizierten veralteten oder missverständlichen Aussagen werden in C5 angepasst: Komponentenübersicht, Mapping (Abschnitt 1.3), Topic-Beispiele, Konfiguration und Ablageort, Thread-Modell, Mapping-Regeln und DPT-Erweiterbarkeit, Mapping-Prüfung sowie die Bezeichnung «Zuordnungsübersicht» |
| 3 | Drei-Ebenen-Prinzip | Die Trennung zwischen Testkonfiguration, künftigem Standard (wird später vom Projektverantwortlichen festgelegt) und generischer Bridge wird E20 zugeordnet; keine zusätzliche Entscheidungsnummer |
| 4 | V-4 | bleibt ausdrücklich offen: das Verhalten bei `startabfrage: true` ist weder freigegeben noch umgesetzt |
| 5 | E20–E34 | 15 einzelne Entscheide mit kurzen Abschnitten und Verweisen auf die zugehörigen F- bzw. P-Punkte und Kapitel des Detailkonzepts; die Nummerierung E20–E34 bleibt unverändert |
| 6 | P1/K4 | Der historische P1-Eintrag bleibt unverändert. Der K4-Nachweis wird separat eingeordnet (Befunde laut Detailkonzept AP7.0c, Testmittel `tests/ap1_4/knx_test.py`); ein AP7.0b-Prüfprotokoll wird nicht behauptet, eine gesonderte Testausgabe liegt nicht vor |
| 7 | T3 | wird präzisiert, keine neuen T-Nummern (T9 ff.): Die Bridge verwendet `ga-t<n>-br-<8 Hex>` über `topics.bridge_client_id`; die unveränderte Funktion `topics.client_id()` gilt weiterhin für Simulator und Dozenten-Anwendung |
| 8 | AP3-Nachtrag | datierter Abschnitt «Nachtrag: AP7.1 (C1–C3)»; historische AP3-Aussagen und Testzahlen bleiben erhalten, betroffene Stellen erhalten Verweise bzw. Durchstreichungen nach dem bestehenden Muster |
| 9 | Datum | Datum der C5-Umsetzung und der Abnahme ist der 24.11.2026 |
| 10 | W15 – Python-Umgebung | Die abweichenden Python- und Umgebungsangaben werden nicht im Rahmen von C5 geändert; sie liegen ausserhalb des C5-Umfangs |

**Abnahme C5:** C5 wurde am 24.11.2026 nach inhaltlicher Prüfung der vier aktuellen Dokumente
(`docs/architektur/entscheidungsprotokoll.md`, `docs/architektur/gesamtarchitektur.md`,
`docs/arbeitspakete/AP3_grundlagenmodule.md`, `docs/arbeitspakete/AP7_1_grundlagen.md`) **formell abgenommen**.
Korrekturen an den drei Architektur- bzw. AP3-Dokumenten waren nicht erforderlich.

## 2. Stand der Teilschritte

| Schritt | Inhalt | Stand |
|---|---|---|
| C1 | `EINGEBAUTE_GA`, `EINGEBAUTE_TOPICS`, Prüfung P7 und Parameter `eingebaute_pruefen` entfernt (F10, O-6) | abgenommen |
| C2 | richtungsabhängige Topic-Regeln R-T1–R-T4, `mapping.hinweise()` (H1), Nachweise A1–A6 | **abgenommen (Kapitel 3)** |
| C3 | `topics.bridge_client_id(team, basis)` nach F-F | abgenommen |
| C4 | `BridgeKonfiguration` um `startabfrage`, `telegrammrate`, `warteschlange_max`, `gueltigkeit_s` erweitert (O-2, O-3, T-LAST-8) | abgenommen |
| C5 | Dokumentation: Entscheidungsprotokoll (E20–E34, T3 präzisiert, T5 und P7 aufgehoben, P10 entschieden, Detailentscheide mit Verweis, V-4 offen, Hinweis zu P1/K4), Gesamtarchitektur (Kopf, Kap. 1, 1.1–1.3, 3.1–3.3, 4.1, 5.1, 5.2, 6.2, 6.6, 7.1, 9), AP3-Protokoll (Verweise und Nachtrag AP7.1) | umgesetzt am 24.11.2026; **formell abgenommen am 24.11.2026** (Kapitel 1.1) |
| C6 | ETS-Testdatei ins Repository, `config/test/LIESMICH.md` | technisch vorbereitet (Kapitel 5); **versioniert mit dem ersten AP7-Commit `88bdde0`** (24.11.2026) |

Der Abschlusscheck vor dem ersten AP7-Commit ist durchgeführt (Kapitel 6). Der erste AP7-Commit `88bdde0`
(ETS-Testdatei, `LIESMICH.md`, Detailkonzept und die Änderungen C1–C5, F-E) ist am 24.11.2026 erstellt und
nach `origin/main` übertragen. Die Gesamtabnahme von AP7.1 ist am 25.11.2026 erfolgt (Kapitel 9). Git-Aktionen
sind weiterhin nur nach separater Freigabe zulässig.

## 3. Abnahme C2

**C2 ist fachlich und funktional abgenommen.**

### 3.1 Nachweise A1–A6 (automatisierte Tests ohne Fenster)

| Nachweis | Ergebnis |
|---|---|
| A1 | Differenzialtest mit 2000 erzeugten Konfigurationen (fester Startwert 20261124) gegen die nachgebildete Prüfregel des Stands `ece9700`: keine Konfiguration «alt gültig, neu ungültig»; 227 Lockerungen, alle durch F3-Paar (R-T3) bzw. F10 erklärt. Altbestand-Dateien (Vorlage, Team, alle sechs DPT, alle Richtungen, Übersetzungen, inaktive Zuordnungen, 500 Zuordnungen) importieren ohne Fehler, Rundlauf inhaltsgleich bis auf den Zeitstempel |
| A2 | Datenbank mit Altbestand erneut geöffnet, alle Einträge geladen und validiert; Versionen, Herkunft und Schema-Version 1 unverändert |
| A3 | F3-Paar speichern, exportieren, importieren, Teams zuweisen, Teamkopie bearbeiten und exportieren (Datei-, Datenbank- und Verwaltungsebene); GUI-Teil siehe 3.2 |
| A4 | die sieben ungültigen Fälle werden in Prüfen, Speichern und Import abgelehnt; Datenbankinhalt unverändert |
| A5 | Vergleich «aktuell/abweichend» mit F3-Paar; eine Änderung nur der Status-GA wird als Abweichung erkannt |
| A6 | AP6-Teil: ungültiger Import (auch mit ungültigem F3-Paar) lässt Datenbankinhalt und Versionen unverändert. Der Bridge-Teil folgt gemäss Konzept in Schritt 7.3 |

Testsuiten nach C2 (je zwei Läufe): Grundlagen 256 OK (vorher 227), Dozenten 175 OK (vorher 169),
Simulator offline 36 OK (unverändert; die zwei Tests gegen den öffentlichen Broker wurden nicht ausgeführt).

### 3.2 GUI-Selbsttest (`tests/dozent/gui_selbsttest.py`, 97 Fälle)

| Lauf | Ergebnis |
|---|---|
| 1. Lauf | nach 5 bestandenen Fällen abgebrochen: G4 blieb nach der bestätigten Rückfrage «Verwerfen» belegt; G5–G8 Zeitüberschreitung «Oberfläche frei»; Abbruch durch den Wachhund nach 300 s (Exit-Code 2). G60 nicht erreicht |
| Diagnose | ohne neuen Lauf nicht entscheidbar, ob die Rückfrage offen blieb oder der Python-Aufruf über die pywebview-Brücke nicht zurückkehrte; kein Zusammenhang mit C2 erkennbar |
| Instrumentierung | freigegeben und umgesetzt: Diagnoseausgaben `[DIAG …]` (Z1–Z6, Zustandsbericht bei Zeitüberschreitung) und kontrollierter Abbruch nach der ersten Zeitüberschreitung «Oberfläche frei» (Exit-Code 3); Bedienlogik, Wartebedingungen, Zeitlimits und Testfälle unverändert |
| **2. Lauf** | **96 von 97 Fällen bestanden**, Laufzeit 58,4 s, Exit-Code 1; einziger Fehler G53c (Kapitel 4) |

Ergebnis des zweiten Laufs:

- **G60 wurde erreicht und bestanden.** G60 bestätigt das Speichern eines gültigen F3-Paars (Schalt-GA
  1/0/1 und Status-GA 1/1/1 auf demselben Topic) über den Vorlagen-Editor der GUI als Version 1. Damit ist
  auch der GUI-Nachweis für den entsprechenden Teil von A3 erbracht.
- Die weiteren 95 bestandenen Fälle – zusätzlich zu G60 und ohne den fehlgeschlagenen Fall G53c – bestätigen,
  dass die bisherigen GUI-Abläufe mit dem Stand nach C1–C4 unverändert funktionieren.
- Der Hänger bei G4 aus dem ersten Lauf trat im zweiten Lauf **nicht** erneut auf. G4 lief regulär
  (Rückfrage geöffnet, «OK» geklickt, Rückfrage geschlossen, eine Antwort von Python, Oberfläche frei nach
  etwa 0,1 s); alle 87 Rückfrage-Klicks des Laufs endeten mit freier Oberfläche. Die Ursache des Hängers im
  ersten Lauf bleibt ungeklärt; er ist **nicht** als reproduzierbarer Fehler eingestuft.

Belege: Die vollständigen Ausgaben der GUI-Läufe (einschliesslich aller `[DIAG …]`-Zeilen des zweiten Laufs)
wurden lokal temporär gesichert und sind nicht Bestandteil des Repositorys.

**Laufresultat:** 96/97 bestanden, G60 bestanden, G53c fehlgeschlagen, Exit-Code 1, Laufzeit 58,4 s.

## 4. Testmangel G53c (ausserhalb des C2-Abnahmeumfangs; behoben am 25.11.2026, Kapitel 8)

*Dieses Kapitel gibt den Stand vom 24.11.2026 wieder. Ursache, Korrektur und Nachweis: Kapitel 8.*

G53c («Vorlagen-Import: Schaltfläche in neun Ansichten, Sperre, Duplikate», AP6 Etappe 5d-3a) ist ein
**isolierter, ungeklärter Testmangel**. Er ist nicht Teil der C2-Abnahme und beeinflusst sie nicht.

| Punkt | Befund |
|---|---|
| Umfang | einziger fehlgeschlagener Fall im zweiten Lauf |
| geprüfte Eigenschaft | `scrollIntoView({block: 'nearest'})` bei künstlich verkürzter und ganz nach unten gescrollter Seitenleiste; erwartet: die Schaltfläche «Importieren …» ist danach wieder vollständig sichtbar |
| Ergebnis | tatsächlich `[True, False, False, 21]`, erwartet `[True, False, True]` (Seitenleiste scrollbar, Schaltfläche vorher nicht sichtbar, nachher sichtbar; vierter Wert: Scroll-Position) |
| Vergleich | die unmittelbar vorhergehende Prüfung mit `focus()` war erfolgreich |
| Ablauf | keine Zeitüberschreitung, kein kontrollierter Abbruch |
| Ort | innerhalb der Browser-/Layoutprüfung; kein Python-Aufruf beteiligt |
| Änderungen | `src/web` und G53c selbst gegenüber dem vorherigen Stand unverändert |
| Bezug zu C2 | nicht erkennbar |
| Ursache | nicht untersucht, offen. Fenstergrösse, Bildschirmskalierung und das Verhalten von WebView2 sind lediglich mögliche Einflussfaktoren, keine bestätigten Ursachen |

**Entscheid des Projektverantwortlichen:**

- kein weiterer vollständiger GUI-Testlauf;
- keine gezielte Untersuchung im Rahmen von AP7.1;
- keine Änderung am Anwendungscode aufgrund dieses Ergebnisses;
- eine spätere, separate Entscheidung über eine robustere Testformulierung oder eine Wiederholung unter
  definierter Fenstergrösse bleibt möglich.

## 5. Stand C6 (24.11.2026)

| Punkt | Stand |
|---|---|
| Dokumentation `config/test/LIESMICH.md` | erstellt, geprüft und abgenommen (3187 Bytes, SHA-256 `4fdc37339bdc2b34b4cf4c0f5dec30a5c8b7027270f76af580b3c1842b6c2443`) |
| ETS-Testprojekt `config/test/KNX Virtual Schalter.knxproj` | unverändert, Prüfsumme geprüft (132 004 Bytes, SHA-256 `f24b546c909027acc7635f65664ad669591d2ca2b562be7e075c159930c1b4b2`) |
| `.gitattributes` | Regel `*.knxproj binary` freigegeben und umgesetzt; `git check-attr`: `text` und `diff` nicht gesetzt (`unset`), `binary` gesetzt |
| Integrität | beide C6-Dateien bytegenau geprüft; die Git-Blob-Hashes (`git hash-object` mit und ohne Filter, ohne Schreiben in die Objektdatenbank) entsprechen den Rohbytes |
| Aufnahme ins Repository | ~~noch offen; erfolgt mit dem ersten AP7-Commit gemäss F-E~~ – **erledigt** mit dem ersten AP7-Commit `88bdde0` (24.11.2026, Nachtrag Kapitel 8.1) |

C6 war damit am 24.11.2026 technisch vorbereitet; die Versionierung ist mit `88bdde0` abgeschlossen.

## 6. Abschlusscheck vor dem ersten AP7-Commit (24.11.2026)

Reine Prüfung ohne Änderungen an Dateien, ohne Staging, ohne Commit und ohne Push.

| Prüfung | Ergebnis |
|---|---|
| Grundlagen-Tests | 256 erfolgreich |
| Dozenten-Tests | 175 erfolgreich |
| Simulator-Tests offline | 36 erfolgreich |
| `pip check` | ohne Fehler |
| GUI-Selbsttest | **nicht erneut ausgeführt**; letzter bekannter Stand 96/97 mit G53c als isoliertem Fehler (Kapitel 3.2, 4). *Historischer Prüfstand vom 24.11.2026; der spätere Stand vom 25.11.2026 (97/97 in zwei vollständigen Läufen) ist in Kapitel 8.5 dokumentiert.* |
| nicht ausgeführte Tests | bewusst nicht ausgeführt: Tests gegen den öffentlichen Broker (`tests/simulator/test_mqtt_echt.py`) sowie weitere Netzwerk- und Machbarkeitstests (`tests/ap1_4/`, `tests/pywebview*`, `tests/sqlite_test/`) |
| Originaldateien | alle vier unverändert (SHA-256 wie in AP0.1) |
| C6-Dateien | Prüfsummen von ETS-Testdatei und `LIESMICH.md` unverändert |
| Git | Branch `main` synchron mit `origin/main` (`ece9700`); Index und Objektdatenbank während der Prüfung unverändert; keine Dateien gestagt, kein Commit, kein Push |
| Zuordnung der Änderungen | alle geänderten und unversionierten Dateien gehören zu AP7.0c bzw. AP7.1; keine Änderungen an anderen Arbeitspaketen |

## 7. Weiterhin offen

Stand 25.11.2026 (erledigte Punkte vom 24.11.2026 durchgestrichen):

- ~~C6: Aufnahme von `config/test/LIESMICH.md` und `config/test/KNX Virtual Schalter.knxproj` ins Repository mit
  dem ersten AP7-Commit (F-E).~~ – erledigt mit `88bdde0` (24.11.2026).
- ~~Commit und Push: noch nicht erfolgt; jeweils nur nach separater Freigabe.~~ – erster AP7-Commit `88bdde0`
  erstellt und übertragen (24.11.2026).
- ~~Testmangel G53c (Kapitel 4), ausserhalb von AP7.1.~~ – Ursache eingegrenzt, Test korrigiert, in zwei
  vollständigen GUI-Läufen bestanden (Kapitel 8); nicht mehr offen und nicht blockierend.
- **Gesamtabnahme von AP7.1:** formell abgenommen am 25.11.2026 (Kapitel 9).
- **Versionierung der G53c-Korrektur** (`tests/dozent/gui_selbsttest.py` und dieser Dokumentationsnachtrag):
  mit Commit `3c4475f` auf `main` versioniert und nach `origin/main` übertragen (25.11.2026).
- **V-4** (Verhalten bei `startabfrage: true`): offen – nicht freigegeben, nicht umgesetzt; auf AP7.3/7.4
  verschoben; kein Blocker für AP7.1 (Detailkonzept, Kapitel 11.3).
- **Nicht ausgeführte Tests:** die zwei Tests gegen den öffentlichen Broker sowie die Netzwerk-, KNX-/ETS-,
  Machbarkeits- und EXE-Tests (Kapitel 8.7).

## 8. Nachtrag 25.11.2026: G53c-Korrektur und GUI-Nachweis für A7

### 8.1 Ausgangsstand und Freigaben

| Punkt | Stand |
|---|---|
| Erster AP7-Commit | `88bdde054a90c3531a34be5c52a615d78228fd1a` (24.11.2026), 19 Dateien, enthält C1–C6 und das Detailkonzept AP7.0c; `main` = `origin/main` |
| Freigaben des Projektverantwortlichen (25.11.2026) | abweichend vom Entscheid in Kapitel 4 eine einmalige isolierte Diagnosemessung von G53c; danach Korrektur nur in `tests/dozent/gui_selbsttest.py`; ein isolierter G53c-Lauf; zwei vollständige GUI-Läufe; dieser Dokumentationsnachtrag |
| Rolle von G53c | bleibt Bestandteil der A7-Abnahme; die fachliche Anforderung «Schaltfläche ist sichtbar» bleibt unverändert |

### 8.2 Ursache des G53c-Fehlers (isolierte Messung)

Einmaliger Lauf ausserhalb des Repositorys (Hilfsskript mit temporärer Datenbank, nur G53c und eine
Diagnosemessung; G1–G52 nicht ausgeführt, kleinere Datenlage als im vollständigen Lauf).

| Messwert (150 % Bildschirmskalierung) | Wert |
|---|---|
| `devicePixelRatio` | 1.5 |
| Lage der Schaltfläche im Inhalt der Seitenleiste | 20,7917 CSS-px (8 px Innenabstand + 12,8 px Abstand des Abschnittkopfs) |
| `scrollTop` nach `scrollIntoView({block:'nearest'})` | 20,6667 (= 31 Gerätepixel / 1,5) |
| `r.top − rs.top` | +0,125 CSS-px (sichtbar) |
| Umgebung | WebView2 158.0.4370.33, pywebview 6.2.1, Python 3.14.10; Fenster maximiert, Fenster-DPI 144 |

**Belegt:** Das Layout entspricht dem CSS; `scrollIntoView` arbeitet korrekt; die Scroll-Position wird auf
ganze Gerätepixel gesetzt, wodurch die Schaltfläche um einen Bruchteil eines Gerätepixels von der Kante
abweichen kann. Die bisherige Prüfung `r.top >= rs.top && r.bottom <= rs.bottom` ist damit von der
Bildschirmskalierung abhängig. Kein Hinweis auf einen Layoutfehler der Anwendung.

**Gefolgert, nicht gemessen:** Der Fehlerwert `scrollTop` = 21 des Laufs vom 24.11.2026 passt rechnerisch zu
einer Skalierung von 100 % oder 200 % (Schaltfläche etwa 0,21 px über der Kante). Skalierung und Fenstergrösse
jenes Laufs sind nicht erfasst. An echter 100- oder 200-%-Skalierung wurde nicht geprüft.

### 8.3 Korrektur (nur `tests/dozent/gui_selbsttest.py`)

- Neue Prüffunktion `SICHTBAR_IM_BEREICH_JS` (`sichtbarImBereich(r, rs, dpr)`): Toleranz
  `Math.min(1 / dpr, 1)`, also höchstens ein Gerätepixel und höchstens ein CSS-Pixel, an Ober- und Unterkante
  gleich; ungültiges `devicePixelRatio` (keine Zahl, nicht endlich oder ≤ 0) ergibt `null` und damit einen
  Fehlschlag, keine Ersatztoleranz.
- G53c verwendet diese Funktion in beiden Scrollprüfungen (`focus` und `scrollIntoView`); die Assertion
  `lage[:3] == [True, False, True]` ist unverändert. Zusätzlich werden `dpr` und die Abstände zu Ober- und
  Unterkante zur Diagnose zurückgegeben.
- Selbstprüfung S1–S15 innerhalb von G53c (73 Fälle; Grenzfälle an Ober- und Unterkante für `dpr` 0.5, 1,
  1.25, 1.5, 1.75 und 2, Messwerte, nachgestellter Fehlerlauf, ungültige Werte); kein neuer GUI-Fall.
- Unverändert: `src/web/app.js`, `src/web/style.css`, alle übrigen Testfälle und Assertions.
- SHA-256 der geänderten Datei zum Prüfzeitpunkt (isolierter Lauf und beide GUI-Läufe):
  `2037d7428a0d0326051c676177b5e0c1e1610008c044ffb43696bc451b2940b1`.
- **Formatkorrektur nach den GUI-Läufen (25.11.2026):** In der Zeile `STATUS_SYMBOL` fehlte nach dem
  Gleichheitszeichen ein Leerzeichen (`STATUS_SYMBOL ={` → `STATUS_SYMBOL = {`). Nur diese Zeile geändert;
  Python-Syntaxprüfung in Ordnung; `sichtbarImBereich`, die Selbstprüfung S1–S15 und alle G53c-Prüfungen
  unverändert. Kein erneuter GUI-Lauf (die Korrektur betrifft nur ein Leerzeichen ohne Wirkung auf den Ablauf).
  SHA-256 danach: `41094d923de082f1a1adb9854a5e03a485db99c7dc140a34184bd509937079e0`.

### 8.4 Prüfung der Korrektur

| Prüfung | Ergebnis |
|---|---|
| Syntax (Python, JavaScript-Ausdrücke) | in Ordnung |
| Selbstprüfung S1–S15 mit Node.js v26.13.1 (ohne GUI) | **73/73 bestanden** |
| Gegenproben mit sechs absichtlich fehlerhaften Varianten der Prüffunktion | alle sechs von der Selbstprüfung erkannt |
| isolierter G53c-Lauf in der echten WebView2 (150 %, `devicePixelRatio` 1.5) | **bestanden**: Selbstprüfung, beide Scrollprüfungen, neun Ansichten, Belegt-Sperre, keine Duplikate; 0 schreibende Aufrufe; Exit-Code 0, Laufzeit 3,7 s |

### 8.5 Vollständiger GUI-Selbsttest, zwei Läufe (25.11.2026)

Zwei unabhängige, vollständige Läufe von `tests/dozent/gui_selbsttest.py`; Lauf 2 erst nach vollständiger
Beendigung des ersten Prozesses gestartet. Umgebung wie in 8.2 (150 %, `devicePixelRatio` 1.5).

| Kennzahl | Lauf 1 | Lauf 2 |
|---|---:|---:|
| Testfälle | 97 | 97 |
| Bestanden | 97 | 97 |
| Fehlgeschlagen | 0 | 0 |
| Nicht ausgeführt | 0 | 0 |
| Laufzeit | 60,3 s | 60,7 s |
| Exit-Code | 0 | 0 |
| G4 | bestanden | bestanden |
| G53c | bestanden | bestanden |
| Timeouts / Hänger | keine | keine |

- Je 87 Rückfragen beantwortet; die Oberfläche war danach jeweils wieder frei. G4 lief in beiden Läufen
  regulär (Rückfrage geöffnet, «OK», eine Antwort von Python, Oberfläche frei nach etwa 0,1 s); der Hänger aus
  dem ersten Lauf vom 24.11.2026 (Kapitel 3.2) trat nicht auf, seine Ursache bleibt ungeklärt.
- Fenster und Prozesse wurden in beiden Läufen regulär beendet.
- Die Fehlerausgaben aus G12 (`RuntimeError: interner Fehler`), G45b (Schreibfehler beim Export) und GI4
  (Lesefehler beim Import) sind absichtlich ausgelöste Negativtests; die Fälle sind bestanden.

### 8.6 Stand A7 (Detailkonzept AP7.0c, Kapitel 3.5)

| Suite | Ausgangswert A7 | aktueller Stand | Begründung der Abweichung |
|---|---|---|---|
| GUI-Selbsttest | 96/96 | **97/97 in zwei Läufen** (25.11.2026) | +1 durch den neuen Fall G60 (C2, Nachweis A3); die ursprüngliche Basis bleibt 96 |
| Grundlagen | 201 | 256 erfolgreich (nach C2 je zwei Läufe, Kapitel 3.1; Abschlusscheck 24.11.2026, Kapitel 6) | +55 durch C1–C4, aufgeschlüsselt in der Tabelle unten |
| Dozenten | 169 | 175 erfolgreich (wie Grundlagen) | +6 durch C2 (Kapitel 3.1) |
| Simulator | 38 | **36/36 ausgeführte Tests bestanden, 2 nicht ausgeführt** (wie Grundlagen) | die zwei Tests gegen den öffentlichen Broker (`tests/simulator/test_mqtt_echt.py`) bewusst nicht ausgeführt; akzeptierte Abweichung, **nicht** als bestanden gewertet |
| `pip check` | ohne Befund | ohne Befund (24.11.2026) | – |

**Entwicklung der Grundlagen-Suite in AP7.1:**

| Stand | Testfälle | Veränderung |
|---|---:|---:|
| AP7.1-Ausgangsstand | 201 | – |
| nach C3 | 211 | +10 |
| nach C4 | 226 | +15 |
| nach C1 | 227 | +1 |
| nach C2 | 256 | +29 |

Die Zwischenwerte stammen aus den Prüfergebnissen der Teilschritte; 227 und 256 sind in Kapitel 3.1
festgehalten. Sie stimmen mit der Anzahl der Testmethoden je Datei zwischen `ece9700` und `88bdde0` überein
(statischer Vergleich ohne Testausführung: `test_topics.py` +10, `test_konfiguration.py` +15,
`test_mapping.py` +18, `test_import_export.py` +6, `test_datenbank_ap6.py` +3, `test_import_herkunft.py` +3).
Zuletzt bestandener Stand: 256 Tests (Kapitel 3.1 und 6).

Die unittest-Suiten (Grundlagen, Dozenten, Simulator) wurden nach der G53c-Korrektur nicht erneut ausgeführt;
die Korrektur betrifft nur `tests/dozent/gui_selbsttest.py`, das von `unittest discover` bewusst nicht erfasst
wird.

### 8.7 Nicht ausgeführte Tests

- Tests gegen den öffentlichen Broker (`tests/simulator/test_mqtt_echt.py`, 2 Tests): nicht ausgeführt.
- Tests gegen ETS, KNX Virtual und das Netzwerk sowie Machbarkeitstests (`tests/ap1_4/`, `tests/pywebview*`,
  `tests/sqlite_test/`): nicht ausgeführt.
- EXE-Tests: nicht ausgeführt.
- unittest-Suiten: im Rahmen der GUI-Läufe vom 25.11.2026 nicht ausgeführt; letzter Stand 24.11.2026 (8.6).
- G53c an echter 100- und 200-%-Skalierung: nicht geprüft (nur über die Selbstprüfung S12 nachgestellt).

### 8.8 V-4

V-4 (Verhalten bei `startabfrage: true`) bleibt offen: nicht freigegeben und nicht umgesetzt. Nach Entscheid
des Projektverantwortlichen auf AP7.3/7.4 verschoben; gemäss Detailkonzept, Kapitel 11.3, kein Blocker für
AP7.1. `common.konfiguration` prüft weiterhin nur, dass `startabfrage` ein Wahrheitswert ist (C4).

### 8.9 Git- und Dateistand zum Prüfzeitpunkt (GUI-Läufe vom 25.11.2026)

| Punkt | Stand |
|---|---|
| Branch / HEAD | `main` / `88bdde054a90c3531a34be5c52a615d78228fd1a` |
| Änderungen | einzige Änderung `tests/dozent/gui_selbsttest.py` (SHA-256 zum Prüfzeitpunkt `2037d742…`, 8.3); nicht gestagt, kein Commit, kein Push |
| Projektdateien | durch die GUI-Läufe keine Datei verändert oder angelegt |
| Originaldateien | alle vier unverändert (SHA-256 wie in AP0.1) |

Dieser Dokumentationsnachtrag ist nach dem Prüfzeitpunkt entstanden und ändert den Git-Status zusätzlich um
die drei bearbeiteten Dokumente. Danach folgte die Formatkorrektur in `tests/dozent/gui_selbsttest.py` (8.3).
Der Dokumentationsnachtrag vom 25.11.2026 ist inhaltlich abgeschlossen.

## 9. Abnahme AP7.1 (formell abgenommen am 25.11.2026)

Grundlage: Detailkonzept AP7.0c, Kapitel 3.3 (C1–C6), 3.5 (A1–A7), 11.3 (V-2 bis V-4) und 12 (Abnahme von
Schritt 7.1); Nachweise in den Kapiteln 2–8 dieses Protokolls.

| Kriterium | Befund | Nachweis |
|---|---|---|
| C1–C6 | umgesetzt und abgenommen | Kapitel 1.1, 2, 3, 5; C6 mit `88bdde0` versioniert |
| A1–A5 | erfüllt | Kapitel 3.1 (Testläufe vom 24.11.2026); A3 zusätzlich durch G60 in beiden GUI-Läufen vom 25.11.2026 |
| A6 | AP6-Teil erfüllt; Bridge-Teil gehört zu AP7.3 | Kapitel 3.1; Detailkonzept, Kapitel 3.5 und 12 |
| A7 | erfüllt mit einer ausdrücklich akzeptierten Ausnahme: die zwei Tests gegen den öffentlichen Broker wurden **nicht ausgeführt** (Simulator 36/36 ausgeführte Tests bestanden, nicht 38/38) | Kapitel 8.5, 8.6 |
| Testzahlen | jede Abweichung gegenüber den Ausgangswerten begründet | Kapitel 8.6 |
| V-2, V-3 | erfüllt | Entscheidungsprotokoll, «Detailentscheide zu AP7» |
| V-4 | kein Blocker für AP7.1; bleibt offen, verschoben auf AP7.3/7.4 | Kapitel 8.8 |
| Erster AP7-Commit | `88bdde0` enthält das ETS-Testmaterial (`config/test/`) und das Detailkonzept AP7.0c | Kapitel 8.1 |

**Teststand, auf den sich der Befund stützt:**

- ausgeführt am 25.11.2026: GUI-Selbsttest 97/97 in zwei vollständigen Läufen, G53c zusätzlich isoliert in
  WebView2 bestanden, Selbstprüfung S1–S15 mit Node.js 73/73;
- ausgeführt am 24.11.2026: Grundlagen 256, Dozenten 175, Simulator 36 offline (je zwei Läufe nach C2 und
  Abschlusscheck), `pip check` ohne Befund; nach der G53c-Korrektur nicht erneut ausgeführt;
- nicht ausgeführt: die zwei Tests gegen den öffentlichen Broker, Netzwerk-, KNX-/ETS-, Machbarkeits- und
  EXE-Tests (Kapitel 8.7).

**Nicht Gegenstand dieser Abnahme und unverändert:** die AP6-Restrisiken A5 (bestätigt), A6 und A7 (offen) aus
AP6 Etappe 5d-3 ([AP6_5d_planung.md](AP6_5d_planung.md)) bleiben unverändert dokumentiert; sie sind nicht
identisch mit den Abnahmekriterien A5–A7 von AP7.

**Versionierung abgeschlossen** mit Commit `3c4475f` am 25.11.2026 (`tests/dozent/gui_selbsttest.py` und
Dokumentationsnachtrag).

**AP7.1 formell abgenommen am 25.11.2026.**

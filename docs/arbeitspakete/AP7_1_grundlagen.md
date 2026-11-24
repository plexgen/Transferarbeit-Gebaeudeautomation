# AP7.1 – Grundlagen in `common`: Protokoll

| | |
|---|---|
| **Arbeitspaket** | AP7 KNX-MQTT-Bridge, Schritt 7.1 (Grundlagen in `common`, C1–C6) |
| **Status** | **in Arbeit – AP7.1 ist nicht abgeschlossen.** C1, C2, C3 und C4 abgenommen; C5 formell abgenommen am 24.11.2026; C6 technisch vorbereitet (Dokumentation abgenommen), Aufnahme ins Repository mit dem ersten AP7-Commit noch offen |
| **Datum** | 24.11.2026 |
| **Ausgangsstand** | `main` = `origin/main` = `ece9700` (AP6 5d-3c); unversioniert: `docs/arbeitspakete/AP7_0c_detailkonzept.md`, `config/test/KNX Virtual Schalter.knxproj` |
| **Grundlage** | `AP7_0c_detailkonzept.md`, Fassung 8 (1183 Zeilen), Kapitel 3.3–3.6, 7.1, 7.3, 10 (T-LAST-8), 12 |

Dieses Protokoll wird bis zur Gesamtabnahme von AP7.1 fortgeführt. Es hält bisher nur die Abnahme der
Teilschritte fest; eine Gesamtabnahme von AP7.1 ist damit **nicht** verbunden.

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
| C6 | ETS-Testdatei ins Repository, `config/test/LIESMICH.md` | **technisch vorbereitet, Versionierung offen** (Kapitel 5) |

Der Abschlusscheck vor dem ersten AP7-Commit ist durchgeführt (Kapitel 6). Noch nicht erledigt sind:
Gesamtabnahme von AP7.1 sowie Commit und Push (erster AP7-Commit mit ETS-Testdatei, `LIESMICH.md` und
Detailkonzept, F-E). Git-Aktionen sind bis zur separaten Freigabe gesperrt.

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

## 4. Offener Testmangel G53c (ausserhalb des C2-Abnahmeumfangs)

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
| Aufnahme ins Repository | **noch offen**; erfolgt mit dem ersten AP7-Commit gemäss F-E |

C6 ist damit technisch vorbereitet; die Versionierung ist noch nicht abgeschlossen.

## 6. Abschlusscheck vor dem ersten AP7-Commit (24.11.2026)

Reine Prüfung ohne Änderungen an Dateien, ohne Staging, ohne Commit und ohne Push.

| Prüfung | Ergebnis |
|---|---|
| Grundlagen-Tests | 256 erfolgreich |
| Dozenten-Tests | 175 erfolgreich |
| Simulator-Tests offline | 36 erfolgreich |
| `pip check` | ohne Fehler |
| GUI-Selbsttest | **nicht erneut ausgeführt**; letzter bekannter Stand 96/97 mit G53c als isoliertem Fehler (Kapitel 3.2, 4) |
| nicht ausgeführte Tests | bewusst nicht ausgeführt: Tests gegen den öffentlichen Broker (`tests/simulator/test_mqtt_echt.py`) sowie weitere Netzwerk- und Machbarkeitstests (`tests/ap1_4/`, `tests/pywebview*`, `tests/sqlite_test/`) |
| Originaldateien | alle vier unverändert (SHA-256 wie in AP0.1) |
| C6-Dateien | Prüfsummen von ETS-Testdatei und `LIESMICH.md` unverändert |
| Git | Branch `main` synchron mit `origin/main` (`ece9700`); Index und Objektdatenbank während der Prüfung unverändert; keine Dateien gestagt, kein Commit, kein Push |
| Zuordnung der Änderungen | alle geänderten und unversionierten Dateien gehören zu AP7.0c bzw. AP7.1; keine Änderungen an anderen Arbeitspaketen |

## 7. Weiterhin offen

- C6: Aufnahme von `config/test/LIESMICH.md` und `config/test/KNX Virtual Schalter.knxproj` ins Repository mit
  dem ersten AP7-Commit (F-E).
- Commit und Push: noch nicht erfolgt; jeweils nur nach separater Freigabe.
- Gesamtabnahme von AP7.1: noch nicht erfolgt.
- V-4 (Verhalten bei `startabfrage: true`): offen.
- Testmangel G53c (Kapitel 4), ausserhalb von AP7.1.

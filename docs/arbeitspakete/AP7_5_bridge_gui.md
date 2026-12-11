# AP7.5 – Tkinter-Oberfläche der Bridge (AP7.5a bis AP7.5f): Protokoll

| | |
|---|---|
| **Arbeitspaket** | AP7 KNX-MQTT-Bridge, Schritt 7.5 (Oberfläche der Bridge, Entscheid E25) |
| **Status** | **AP7.5 abgeschlossen.** AP7.5a–e umgesetzt, abgenommen, versioniert und nach `origin/main` gepusht; AP7.5f1–f5 (Dokumentation, Offline-Regression, Online-MQTT-Abnahme) abgeschlossen, Dateien zur gemeinsamen Versionierung vorbereitet, **noch nicht versioniert** (Kapitel 13.6) |
| **Datum** | 29.11.2026 (Umsetzung AP7.5a–e, AP7.5f1–f3); 30.11.2026 (AP7.5f4, AP7.5f5); Protokoll erstellt am 29.11.2026 in AP7.5f1, ergänzt am 30.11.2026 in AP7.5f5 |
| **Ausgangsstand** | `main` = `origin/main` = `a9b2a2d034037f655a328a75427e8f834427efb0` (AP7.4f-5) |
| **Endstand AP7.5e** | `main` = `origin/main` = `67a4c10e5497b77dae0b291c76e9155365f35a6d` |
| **Grundlage** | [AP7_4_kanaele_lebenszyklus.md](AP7_4_kanaele_lebenszyklus.md); [AP7_0c_detailkonzept.md](AP7_0c_detailkonzept.md) (Kapitel 8.5); [Entscheidungsprotokoll](../architektur/entscheidungsprotokoll.md) E25 |

Keine Zugangsdaten und keine privaten Netzwerkangaben in diesem Dokument. Lokale Pfade nur als Platzhalter
(`%LOCALAPPDATA%`).

**Kennzeichnung der Nachweise**

| Marke | Bedeutung |
|---|---|
| **[Git]** | durch Commit, Diffstat oder aus dem Commit berechneten SHA-256 belegt (jederzeit nachprüfbar) |
| **[Code]** | durch die versionierten Projektdateien belegt |
| **[Prüfpaket]** | durch ein Prüfpaket für die externe Prüfung belegt (ausserhalb des Repositorys, siehe Kapitel 12.3) |
| **[Bericht]** | berichtetes Ergebnis aus dem Gesprächsverlauf (Abschluss- und Abnahmeberichte vom 29. und 30.11.2026); Rohprotokolle sind nicht im Repository und nicht dauerhaft gesichert |

Alle Testzahlen in diesem Dokument sind **historische Nachweise** mit Datum und Arbeitspaket. Für die
Erstellung des Protokolls (f1) und seine Ergänzung (f5) wurden keine Tests ausgeführt; die Läufe vom
30.11.2026 stammen aus AP7.5f4 (Kapitel 13.2 und 13.3).

## 1. Ziel und Abgrenzung AP7.5

Ziel: eine minimale Tkinter-Oberfläche für die bestehende Bridge (E25): Verbindungsstatus,
Zuordnungsübersicht, kontrollierte Übernahme einer Mapping-Datei, KNX-Telegrammmonitor und Diagnose. Die
Konsolenbedienung (`python -m bridge`) bleibt unverändert und funktionsfähig.

**Ausserhalb von AP7.5:**

- Änderungen am Bridge-Kern über die eine lesende Schnittstelle `Vermittler.aktive_konfiguration()` hinaus
  (AP7.5b); insbesondere keine Kernkorrektur zum Speicherstatus-Randfall (AP7.5d, Kapitel 11).
- MQTT-Payload-Monitor und dekodierte bzw. letzte Werte (Entscheid AP7.5b Nr. 5).
- Filter im Monitor (Entscheid AP7.5e), Bearbeiten von Zuordnungen, Senden aus der Oberfläche.
- Testprofil und reale KNX-Integration der Bridge mit Sendebetrieb (AP7.6).
- Projektweite Installations- und Bedienungsdokumentation (AP12; Entscheid E-f1).

## 2. Ausgangslage und Architektur

**Ausgangslage (AP7.5a, [Bericht]):** Der Bridge-Kern aus AP7.4 lieferte bereits Statusabbild
(`Vermittler.abbild()`), Konfigurationsstand, aktive Konfiguration und den kontrollierten Konfigurationswechsel
(`Vermittler.konfiguration_uebernehmen()`), jeweils aus jedem Thread nutzbar. Es fehlten sieben Schnittstellen
bzw. Festlegungen (L1–L7, Kapitel 3).

**Architektur der Oberfläche [Code]:**

```
src/bridge/gui/
  __init__.py         Paket (AP7.5b)
  __main__.py         Einstieg «python -m bridge.gui --team N [--konfig ORDNER]» (AP7.5b)
  status.py           reine Statusableitung ohne Tk: Verbindungszustände, Zeitumrechnung (AP7.5b)
  fenster.py          Hauptfenster BridgeFenster: Statusbereich, Reiter, 500-ms-Takt, Lebenszyklus (AP7.5b–e)
  zuordnungen.py      Reiter «Zuordnungen»: Zuordnungsübersicht, nur lesend (AP7.5c)
  uebernahme.py       Knopf «Mapping-Datei übernehmen …» im Reiter «Zuordnungen» (AP7.5d)
  monitor.py          Reiter «KNX-Monitor» (AP7.5e)
  diagnoseansicht.py  Reiter «Diagnose» (AP7.5e)
```

Grundregeln (in allen Etappen, statisch geprüft in `tests/gui/test_statisch.py`) [Code]:

- Tkinter ausschliesslich im Hauptthread; Aktualisierung über `root.after` (Takt 500 ms).
- `Bridge.starten()` und `Bridge.beenden()` laufen je in einem kurzen Hilfsthread («gui-start»,
  «gui-beenden»), die kein Widget berühren; Ergebnis über `threading.Event`, abgefragt per `root.after`.
- Zugriffe auf die Bridge nur über `starten()`, `beenden()`, `laeuft`, `konfiguration`, `ordner` (ab AP7.5d,
  nur für den Pfad der aktiven Datei) und `vermittler`. Vom Vermittler nutzt das Fenster nur `abbild()` und
  `aktive_konfiguration()`; `konfiguration_uebernehmen()` nur in `uebernahme.py` (Ausnahme E1, AP7.5d).
- Keine Engine, kein Sendewerk, keine Kanäle, keine eigene Netzverbindung in der Oberfläche.

## 3. AP7.5a – Bestandsaufnahme und Entscheidungen

Nur lesend, keine Dateiänderung [Bericht]. Ergebnis: sieben Lücken L1–L7 und ein Teilphasenplan b–f.

| Nr. | Lücke (AP7.5a) | Entscheid (Auftrag AP7.5b, verbindlich) |
|---|---|---|
| L3 | Programmstart mit Oberfläche | 1. eigener Einstieg `python -m bridge.gui --team N [--konfig]`; Konsole unverändert |
| – | Ordner | 2. neuer Ordner `src/bridge/gui/` |
| L1 | aktive Konfiguration über den Vermittler | 3. neue lesende Schnittstelle am Vermittler; kein direkter Zugriff auf `Bridge.aktive_konfig` |
| L4 | «Datei nur prüfen» | 4. in AP7.5b kein Dateidialog; in AP7.5d «prüfen und übernehmen» mit vorheriger Bestätigung, keine separate Prüffunktion |
| L5, L6 | MQTT im Monitor; letzter/dekodierter Wert | 5. keine Erweiterung des Kerns; MQTT nur über vorhandene Diagnose und Zähler; KNX-Monitor erst in AP7.5e |
| L2 | Wanduhrzeit | 6. Umrechnung der monotonen Diagnosezeit in der Oberfläche; Einschränkung bei späterer Systemzeitänderung dokumentieren |
| – | GUI-Tests | 7. eigener Testbereich (`tests/gui/`), zusätzlich manuelle Abnahme |
| – | Schliessen | 8. Rückfrage «Bridge beenden?» vor dem kontrollierten Herunterfahren |
| L7 | KNX-Detailangaben («verbindet») | Ableitung in der Oberfläche aus Zählern und Ereignissen (umgesetzt in `status.py`) |

## 4. AP7.5b – Tkinter-Grundgerüst und Verbindungsstatus

Commit `16d8a89dcf94cac7e58e6d9446fcb100979264bc` (11 Dateien, +1331/−1) [Git].

**Umgesetzt [Code]:**

- `Vermittler.aktive_konfiguration()` (einzige Kernänderung von AP7.5, +37/−1): unveränderliches
  `KonfigurationsAbbild` mit eigener Kopie der laufenden Konfiguration und der Herkunft, `bekannt`, `stand`
  (= `konfigurationsstand`), oder `None`, solange keine Konfiguration angebunden ist.
- `status.py`: Zustände MQTT/KNX «unbekannt», «verbunden», «verbindet», «getrennt» nach festen Regeln
  (Schlüssel fehlt → «unbekannt»; «verbindet» nur mit Nachweis durch Zähler); jüngste Fehlermeldung je Quelle;
  `Zeitumrechnung` (Versatz zur Systemzeit einmal beim Start).
- `fenster.py`: Team, Broker, KNX-Ziel, Zustand/Detail/Fehler mit Ortszeit, Konfigurationszeile, «Stand der
  Anzeige», Hinweiszeile, Knopf «Bridge beenden». Widgets einmal aufgebaut, danach nur Texte geändert.
  Aktive Konfiguration nur jeden 4. Takt gelesen (Kopie bis 500 Zuordnungen).
- `__main__.py`: wiederverwendet `parser()`, `teamordner()`, `lade_einstellungen()`, Exit-Codes, Logging,
  Signalhandler und Fehlerkette der Konsole. Exit-Codes: 0 regulär; 1 Start-, Laufzeit- oder Shutdown-Fehler
  bzw. KNX-Thread unerwartet beendet; 2 ungültige Argumente, Pfade oder `bridge.json`; 3 inkompatible
  xknx-Version.
- Ablauf: Konfigurationsfehler → Fehlerdialog und Exit 2 ohne Fenster; Start im Thread «gui-start»;
  Startfehler → Fehlerdialog, Exit 1 bzw. 3, nie ein Online-Status. Schliessen → Rückfrage → `beenden()` genau
  einmal im Thread «gui-beenden»; Ctrl+C setzt nur ein Ereignis (Beenden ohne Rückfrage wie die Konsole);
  Schliessen während des Starts beendet nach dem Start.

**Tests [Bericht, 29.11.2026, AP7.5b]:** neue GUI-Tests 41/41 (4 Läufe, echte Tk-Instanz, nichts
übersprungen, 0 Restthreads). Regression: Bridge 470/470 (2 Läufe), Grundlagen 257/257, Dozenten 175/175,
Simulator offline 36/36, statische Prüfungen 33/33 und 8/8, Stabilitätsläufe `test_main` (je 5) sowie
`test_fenster.TestBeenden` und `test_einstieg.TestEinstieg` (je 10) ohne Fehler; Tk/Tcl 9.0.4 mit Python 3.14.

**Manuelle Abnahme [Bericht]:** sichtbares Fenster mit **Attrappen-Bridge** (keine echte Bridge, keine
Verbindungen): Statusfolge «unbekannt» → «verbindet» → «verbunden», Rückfrage «Nein»/«Ja», Exit 0. Befund:
Fensterbreite sprang bei langen Meldungen; korrigiert mit Mindestbreite 620 px (später 760×640, AP7.5c).

## 5. AP7.5c – Zuordnungsübersicht

Commit `44e565e9f748eda7f11404945a96a3d840ab66a3` (4 Dateien, +822/−4) [Git].

**Entscheide (Auftrag AP7.5c, Kapitel 4) [Prüfpaket]:** nur die tatsächlich laufende Konfiguration aus
`Vermittler.aktive_konfiguration()`; bei `gespeichert_nicht_aktiv` die laufende anzeigen mit Hinweis
«Gespeicherte Konfiguration ist nicht aktiv»; Startmeldungen nur aus Quelle `Lebenszyklus`, Gruppe
`start_konfiguration`; Hinweise H1 über `common.mapping.hinweise(kopie)`; `ttk.Notebook` mit Reiter
«Zuordnungen»; keine Sortierung und kein Filter (Dateireihenfolge); relatives Topic in der Tabelle,
vollständige Topics (`…/set`, `…/status`) im Detail; `vermittler.py` unverändert.

**Umgesetzt [Code]:** `zuordnungen.py` mit reiner Aufbereitung (Zeilen, Kennung, Kopf, Zustandshinweise,
Detailtext) und `Zuordnungsansicht` (Treeview mit Rollbalken, graue inaktive Zeilen, Detailbereich).
Neuaufbau nur bei geänderter Kennung (Name, Herkunft, Zuordnungen); reiner Standwechsel ändert nur die Hinweise;
Auswahl bleibt über die Bezeichnung erhalten. `fenster.py`: Notebook unter dem Statusbereich,
Mindestgrösse 760×640.

**Tests [Bericht, 29.11.2026, AP7.5c]:** GUI 68/68 (41 aus AP7.5b, 25 in `test_zuordnungen.py`, 2 statisch),
mehrfach wiederholt; Bridge 470/470, Grundlagen 257/257, Dozenten 175/175, statische Isolation 33/33;
Aufbau von 500 Zeilen etwa 20–22 ms. Simulator siehe Vorfall unten; korrekt offline 36/36 im Prüfpaket.

**Manuelle Abnahme [Prüfpaket]:** skriptgesteuert mit echtem Hauptfenster und Attrappen-Bridge (8 Zustände,
Fotos nur vom Fensterrechteck). Die erste Abnahme fand vier Darstellungsmängel (doppeltes Präfix «Hinweis:»,
«1 Werte», springende Fensterbreite, abgeschnittene Übersetzungstabelle); behoben. Nicht geprüft: Fenstergrösse
ändern (Abnahmepunkt 9), waagrechtes Rollen per Maus (Punkt 8 teilweise).

**Vorfall reale MQTT-Verbindung [Prüfpaket, Bericht]:** Im AP7.5c-Regressionslauf wurde der Simulator mit dem
Muster `test*.py` statt `test_[pst]*.py` ausgeführt. Dadurch liefen die zwei Tests aus
`tests/simulator/test_mqtt_echt.py` (38 statt 36 Tests) mit **realer Verbindung zu `test.mosquitto.org:1883`**:
eigenes zufälliges Basis-Topic `ap4test-<zufall>`, zwei Simulator-Prozesse mit fiktiven Werten, ein
Steuerbefehl, Online-/Offline-Meldungen; die retained Online-Meldungen werden laut Testcode am Ende geleert.
Fremde Topics und Zugangsdaten waren nicht betroffen. Der Verstoss wurde nachträglich erkannt, im Prüfpaket
offengelegt und die Offline-Regression korrekt nachgeholt (36/36). Seither gilt: nie `test*.py`; Simulator nur
mit `test_[pst]*.py` (Kapitel 9.2).

**Versionierung:** AP7.5b und AP7.5c lagen zunächst gemeinsam unversioniert vor. Für zwei getrennte Commits
wurden die AP7.5b-Stände von `fenster.py` und `test_statisch.py` aus den protokollierten Änderungen
rekonstruiert und gegen die vollständigen, vor AP7.5c gemessenen AP7.5b-Hashes geprüft (`9e2bdf79…c2f8`,
`eeb88c7c…6db6`); der rekonstruierte AP7.5b-Stand bestand offline GUI 41/41, statisch 33/33, Bridge 470/470
[Bericht]. Beide Commits wurden gemeinsam gepusht [Git].

## 6. AP7.5d – Mapping-Datei kontrolliert übernehmen

Commit `39f7c29d90e802209c093f90feabc87e58c5dbbb` (4 Dateien, +1348/−10) [Git].

**Entscheide [Bericht]:** Übernahme ausschliesslich über `bridge.vermittler.konfiguration_uebernehmen(pfad)`
(Future, Arbeit im bestehenden Worker des Vermittlers); Abfrage des Futures nur per `root.after`, kein
zusätzlicher GUI-Thread; Knopf im Reiter «Zuordnungen»; Ausnahme **E1**: `konfiguration_uebernehmen` nur in
`uebernahme.py` erlaubt, in allen übrigen GUI-Modulen weiter verboten; Validierung, atomares Speichern und
Aktivierung bleiben im Kern (nicht dupliziert).

**Umgesetzt [Code]:**

- Knopf «Mapping-Datei übernehmen …» nur aktiv in Phase «läuft», ohne laufende Übernahme und ohne Beenden.
- Ablauf: Dateidialog (JSON-Filter, Startordner der letzten Auswahl) → Schutz der aktiven
  Konfigurationsdatei (Pfadvergleich mit `einstellungen.pfad_aktive_konfig(team, bridge.ordner)`, nicht nur
  über den Namen) → Bestätigung mit Team und vollständigem Pfad → Start → Abfrage per `root.after`.
- Auswertung aller Fälle des `Wechselergebnis`: Erfolg; abgelehnt; gespeichert aber nicht aktiv; aktiv aber
  unvollständig; inkonsistent; abgebrochen; Ausnahme; nicht auswertbar. Lange Listen gekürzt («… und n weitere
  Meldungen»). Keine Zustandsbehauptung bei Abbruch, Ausnahme oder unklarem Ergebnis.
- Beenden während einer Übernahme: `anhalten()` bricht die Abfrage ab, wartet nie auf das Future; den
  laufenden Wechsel beendet der Lebenszyklus (`stoppen`, `wechsel_abwarten`).
- **Weakref-Korrektur an einer AP7.5b-Zeile:** `root.report_callback_exception` und die Rückrufe an die
  Übernahmesteuerung halten das Fenster nur schwach (`_schwach`, `weakref.WeakMethod`). Grund: Ein
  Referenzzyklus (bereits in AP7.5c vorhanden) liess Tk-Variablen von der zyklischen Speicherbereinigung in
  fremden Threads finalisieren; dort wartet `tkinter.Variable.__del__` bis zu 1 s («main thread is not in main
  loop») und führte im GUI-Gesamtlauf reproduzierbar zu einem Fehlschlag und einem Restthread [Bericht].

**Korrekturrunde (vor der Abnahme) [Bericht]:** (1) Widersprüchlicher Speicherstatus wird als «Übernahme nicht
abgeschlossen – Speicherzustand unklar» angezeigt (Kapitel 11, Nr. 5); (2) Tests für diesen Fall, darunter der
reale Randfall über echten Vermittler und echte `AktiveKonfiguration`; (3) Test der Fehlerprotokollierung über
den schwachen Rückruf.

**Tests [Bericht, 29.11.2026, AP7.5d]:**

| Stand | GUI | statisch | Bridge | Grundlagen | Dozenten | Simulator offline |
|---|---|---|---|---|---|---|
| Umsetzung AP7.5d | 106/106 (4 Läufe) | 33/33 | 470/470 | 257/257 | 175/175 | 36/36 |
| nach Korrekturrunde | 112/112 (3 Läufe; davon 42 in `test_uebernahme.py`) | 33/33 | 470/470 | 257/257 | 175/175 | 36/36 |

Integration ohne Netzwerk (echter Vermittler, echte `AktiveKonfiguration`, Fake-Kanäle): gültige Datei
übernommen; ungültige Datei und falsches Team lassen die gespeicherte Datei byte-identisch und die
Engine-Tabelle unverändert [Code: `TestIntegration`]. Mutationsprüfung mit 5 Mutationen auf einem
**Zwischenstand** (105 Tests, vor der Weakref-Korrektur), jeweils durch die fachlich passenden Tests erkannt
[Prüfpaket].

**Sichtprüfung:** Bildschirmfotos wegen DPI-Verschiebung gelöscht (sie zeigten einen Streifen ausserhalb des
Fensters); keine Fotos vorhanden [Bericht].

**Versionierung:** Auf Rückfrage mit vier statt der zunächst genannten zwei Dateien committet, weil
`fenster.py` und `test_statisch.py` zu AP7.5d gehörten und ein Commit nur mit zwei Dateien nicht lauffähig war
(nachgebildet: 110 Tests, 2 Fehlschläge, 5 Fehler) [Bericht].

## 7. AP7.5e – KNX-Monitor und Diagnose

Commit `67a4c10e5497b77dae0b291c76e9155365f35a6d` (8 Dateien, +1140/−5) [Git].

**Entscheide [Bericht]:** beide Reiter «KNX-Monitor» und «Diagnose»; Pause/Fortsetzen und «Ansicht leeren»
(nur Anzeige); keine Filter; Bezeichnungen eingehender Telegramme über die GA in der aktiven Konfiguration,
nur lesend, keine Dekodierung; neueste Einträge oben, automatischer Bildlauf nur ohne Auswahl; echte KNX-Tests
nur als manuelle Abnahme mit Hilfsskript im Scratchpad; `bridge.json` unter `%LOCALAPPDATA%` mit Broker
`127.0.0.1`; KNX Virtual nur für Empfang, kein Senden.

**Umgesetzt [Code]:**

- `monitor.py`: reine Aufbereitung ohne Tk (GA-Bezeichnungen normalisiert über
  `mapping.pruefe_gruppenadresse`, inaktive gekennzeichnet; Zeilen mit rohen Nutzdaten; Abgleich nach der
  eindeutigen Nummer `nr`: neue, **nachträglich geänderte** (Ergebnis «gesendet»/«Sendefehler» eines
  ausgehenden Telegramms) und aus dem Ringpuffer entfernte Einträge; Verlustzähler `monitor_verloren`) und
  `Monitoransicht` (Treeview, höchstens 500 Zeilen, Zeilen-ID = `nr`, gezieltes Nachführen statt Neuaufbau,
  Pause, «Ansicht leeren» als Anzeigegrenze).
- `diagnoseansicht.py`: Verbindungen KNX/MQTT (Ableitung unverändert über `status.py`), Übersicht,
  Protokoll (neueste oben, Fehler rot, Zusammenfassungen «Σ n»), alle vorhandenen Zähler je Komponente,
  Verlust- und Fehlerzähler > 0 hervorgehoben. Keine neuen Kernfelder.
- `fenster.py`: zwei weitere Reiter; **ein** Aufruf von `abbild()` je Takt, dasselbe Abbild an Zuordnungen,
  Monitor und Diagnose (statisch geprüft).
- **Freigegebene Anpassung zweier älterer Tests** (exakte Reiterliste statt eines Reiters, nichts
  abgeschwächt): `tests/gui/test_zuordnungen.py` (AP7.5c, `test_23_25`) und `tests/gui/test_uebernahme.py`
  (AP7.5d, `test_knopf_im_reiter_zuordnungen_und_phasen`) [Git].

**Tests [Bericht, 29.11.2026, AP7.5e4]:** GUI 143/143 (3 Läufe; 112 + 20 Monitor + 9 Diagnose + 2 statisch),
statische Isolation 33/33, Bridge 470/470, Grundlagen 257/257, Dozenten 175/175, Simulator offline 36/36;
0 Restthreads, keine Warnungen, nichts übersprungen; 500 Monitorzeilen unter 2 s (Testgrenze).

Manuelle Abnahme AP7.5e5 siehe Kapitel 10.

## 8. Architekturentscheidungen und Datenfluss

```
Hauptthread (Tk)                                              Bridge (Kern, unverändert ausser AP7.5b)
───────────────────────────────────────────────────────────  ─────────────────────────────────────────
root.after(500 ms) → BridgeFenster._takt
   └─ _anzeigen:  abbild = vermittler.abbild()  ───────────►  Diagnose.abbild(): unveränderliche Kopie
                  jeder 4. Takt:                               (Protokoll ≤ 1000, Monitor ≤ 500, Zähler,
                  konf = vermittler.aktive_konfiguration() ──►  Komponenten, Verbindungen)
                                                               KonfigurationsAbbild (Kopien)
   └─ _status_setzen(abbild, konf)
        ├─ Statusbereich (status.py)
        ├─ Zuordnungsansicht.aktualisieren(konf, abbild.protokoll)
        ├─ Monitoransicht.aktualisieren(abbild, konf)
        └─ Diagnoseansicht.aktualisieren(abbild)

Knopf «Mapping-Datei übernehmen …»
   └─ vermittler.konfiguration_uebernehmen(pfad) ─────────►  Future; Worker «konfig-wechsel»:
   └─ root.after: future.done()? → auswerten                    AktiveKonfiguration.uebernehmen →
                                                                 KNX-Schleife: Umschaltung

Hilfsthreads «gui-start» / «gui-beenden»: Bridge.starten() / Bridge.beenden(), ohne Tk-Zugriff
```

- **Nur lesend:** Ansichten erhalten Daten ausschliesslich aus `vermittler.abbild()` und
  `vermittler.aktive_konfiguration()` (Kopien); sie schreiben nie in die Diagnose (statisch geprüft:
  keine Aufrufe von `eintragen`, `knx_ereignis`, `komponente`, `fortschreiben` usw.).
- **Einzige schreibende Aktion:** Konfigurationsübernahme über den Vermittler (AP7.5d, Ausnahme E1).
- **Kein MQTT-Payload-Monitor, keine dekodierten Werte:** der KNX-Monitor zeigt Nutzdaten roh, wie die
  Diagnose sie speichert.
- **Lebenszyklus:** Start und Beenden in Hilfsthreads; Schliessen nur nach Rückfrage; Übernahmeabfrage wird
  beim Beenden angehalten; schwache Rückrufe verhindern die Finalisierung von Tk-Variablen in fremden Threads.

## 9. Testübersicht und historische Ergebnisse

### 9.1 Test-Suiten

| Kategorie | Suite | Inhalt |
|---|---|---|
| Unit- und Logiktests | `tests/grundlagen`, `tests/bridge`, `tests/dozent`, `tests/simulator` (offline) | Kern, Kanäle mit Fakes, Lebenszyklus |
| GUI-Tests mit echter Tk-Instanz | `tests/gui` (9 Dateien) | Status, Fenster, Einstieg, Zuordnungen, Übernahme, Monitor, Diagnose; ohne Bildschirmsitzung ausdrücklich übersprungen |
| Statische Architekturprüfungen | `tests/bridge` (`test_isolation`, `TestStatisch`, `test_v19_statisch`); `tests/gui/test_statisch.py` | Importe, erlaubte Zugriffe, keine Threads/Tk ausserhalb erlaubter Stellen |
| KNX-Virtual-Integration | keine automatisierte Suite | nur manuelle Abnahme AP7.5e5 (Kapitel 10) |
| Echter MQTT-Broker | `tests/integration_mqtt/test_mosquitto.py` (AP7.4f-5); `tests/simulator/test_mqtt_echt.py` (öffentlicher Broker) | nicht Teil der Offline-Regression; in AP7.5 nicht freigegeben (Ausnahme: Vorfall AP7.5c) |

### 9.2 Befehle der Offline-Regression (wie in AP7.5 verwendet)

Alle Läufe mit `python -B -W error::DeprecationWarning`. Ein Hilfsläufer im Scratchpad führte `unittest
discover` mit ausdrücklichem Muster aus und meldete danach lebende Threads; er lehnt `test*.py` ab.

| Suite | Muster |
|---|---|
| `tests/gui`, `tests/bridge`, `tests/grundlagen`, `tests/dozent` | `test_*.py` (erfasst dort dieselben Dateien wie `test*.py`) |
| `tests/simulator` | **nur** `test_[pst]*.py` (schliesst `test_mqtt_echt.py` aus) |
| statisch, im Ordner `tests/bridge` | `-m unittest test_isolation test_vermittler.TestRahmen.test_v19_statisch test_knx_kanal.TestStatisch test_lebenszyklus.TestStatisch` |

### 9.3 Historische Ergebnisse (alle [Bericht], 29.11.2026)

| Etappe | GUI | statisch | Bridge | Grundlagen | Dozenten | Simulator offline |
|---|---|---|---|---|---|---|
| AP7.5b | 41/41 | 33/33 (+ 8/8) | 470/470 | 257/257 | 175/175 | 36/36 |
| AP7.5c | 68/68 | 33/33 | 470/470 | 257/257 | 175/175 | 36/36 (nachgeholt; zuvor 38 inkl. Vorfall) |
| AP7.5d | 106/106 | 33/33 | 470/470 | 257/257 | 175/175 | 36/36 |
| AP7.5d Korrekturrunde | 112/112 | 33/33 | 470/470 | 257/257 | 175/175 | 36/36 |
| AP7.5e4 | 143/143 | 33/33 | 470/470 | 257/257 | 175/175 | 36/36 |

Diese Zahlen waren am 29.11.2026 **nicht aktuell bestätigt**; die Abschlussregression war für AP7.5f4
vorgesehen. **Nachtrag 30.11.2026:** In AP7.5f4 mit denselben Zahlen neu bestätigt (Kapitel 13.2).

## 10. Manuelle KNX-Virtual-Abnahme (AP7.5e5)

**Berichtete manuelle Abnahme [Bericht], 29.11.2026.** Echte Bridge-GUI für Team 3 über
`bridge.gui.__main__.main(["--team", "3"])` mit der echten `Bridge`, gestartet aus einem Beobachtungsrahmen im
Scratchpad (Zustand alle 500 ms aus der GUI gelesen; Bedienung von Anhalten, Fortsetzen, Leeren und Schliessen
über die Knöpfe). Bedienung, Beenden und Neustart von KNX Virtual durch den Benutzer. Konfiguration:
`%LOCALAPPDATA%\Transferarbeit-GA\bridge\team3\bridge.json` mit `team` 3, `broker` und `knx_host`
`127.0.0.1`; keine aktive Mapping-Datei. Keine Bildschirmfotos; Rohprotokolle nicht im Repository.

| Prüfpunkt | Ergebnis |
|---|---|
| KNX-Verbindung | hergestellt nach etwa 1,4 s; Status und Diagnose «verbunden» |
| MQTT | keine erfolgreiche Verbindung: 64 Versuche zu `127.0.0.1:1883`, lokal abgewiesen; Anzeige «verbindet – Erstverbindung, n Fehlversuche» |
| Empfang | 44 eingehende Telegramm-Monitoreinträge im Lauf (GA `0/0/1`–`0/0/8`, Dienst `write`, Nutzdaten roh wie `0`, `1`, `5`, `0x00`, `0x5F`, `0xFF`, Quelle `1.1.1`–`1.1.3`); keine Bezeichnungen, da keine Zuordnungen aktiv |
| Ausgehend | keine ausgehenden Telegramme; Sendewerk-Zähler und `befehle_erzeugt` durchgehend 0 |
| Pause/Fortsetzen | Anzeige blieb bei 26 Zeilen stehen, während die Diagnose auf 38 anwuchs; nach «Fortsetzen» nachgeführt |
| Ansicht leeren | nur Anzeige zurückgesetzt; Diagnose-Monitor, Zähler und Protokollübersicht vorher und nachher identisch; neue Telegramme erschienen wieder |
| Unterbruch | nach Beenden von KNX Virtual erst nach **etwa 80–110 s** als «getrennt» angezeigt (xknx-Heartbeat beim UDP-Tunnel); danach «verbindet» mit steigenden Versuchen (etwa alle 4 s); GUI bedienbar |
| Wiederverbindung | beim 13. Versuch; «KNX verbunden.»; Monitor empfing weiter |
| Schliessen | kontrolliert, Exit-Code 0, keine Restthreads nach `main()`, kein Prozess zurückgeblieben; Konsole ohne `Traceback`, `ERROR`, `ResourceWarning`, `invalid command name` |
| Sicherheit | Mosquitto gestoppt, TCP 1883 geschlossen (vor, während, nach); nur Loopback-Verbindungen des Bridge-Prozesses; keine Mapping-Übernahme |
| Projekt | SHA-256 von 43 Projektdateien vor und nach der Abnahme identisch; Git unverändert |

`bridge.json` und die von der Bridge erzeugte `bridge.log` bleiben unter `%LOCALAPPDATA%` erhalten (Entscheid
E-f8).

## 11. Bekannte Einschränkungen und technische Schulden

Keiner dieser Punkte ist behoben. Technische Schulden werden nur dokumentiert (Entscheid E-f7).

| Nr. | Etappe | Einschränkung | Stand |
|---|---|---|---|
| 1 | b | Tcl-Meldung `invalid command name "…_takt"` auf stderr: `BridgeFenster._schliessen()` bricht den geplanten `after`-Takt nicht ab | in den GUI-Tests wiederholt beobachtet, kein Testfehler; im echten Lauf AP7.5e5 nicht aufgetreten [Bericht]; in AP7.5f4 erneut 19 Meldungen in der GUI-Suite, jeweils nach Testende (`("after" script)`), alle betroffenen Tests `ok` [Bericht]; nicht behoben |
| 2 | b, c, d, e | DPI-Skalierung und Fenstergrössen nicht praktisch geprüft; Bildschirmfotos waren bei Skalierung verschoben; Fensterhöhe wächst mit langen Hinweisen bzw. Meldungen; Umbruchbreiten sind feste Pixelwerte | offen |
| 3 | b | Zeitumrechnung: spätere Änderung der Windows-Systemzeit wird nicht berücksichtigt | dokumentiert in `status.py` |
| 4 | c | Versehentliche reale MQTT-Verbindung zu `test.mosquitto.org:1883` (Kapitel 5); retained Testmeldungen laut Testcode geleert, **nicht unabhängig bestätigt** | offen dokumentiert |
| 5 | d | Speicherstatus-Randfall im Kern: Scheitert Schritt 7 von `AktiveKonfiguration.uebernehmen` nach dem Speichern, meldet der Vermittler über `_abgelehnt` `gespeichert=False` und im Diagnose-Text «bisherige Konfiguration bleibt aktiv und gespeichert», obwohl die neue Datei gespeichert ist. Die GUI erkennt den Fall über einen **Textvergleich** mit der Kernmeldung (`MARKE_GESPEICHERT_NICHT_AKTIV`) und zeigt «Speicherzustand unklar»; ein Test prüft, dass der Wortlaut im Kern vorkommt | Kernkorrektur nicht freigegeben; Diagnose-Text bleibt widersprüchlich |
| 6 | d | Modaler Windows-Dateidialog und Tk-Takt nicht praktisch geprüft | offen |
| 7 | d | Schwacher Rückruf: ist das Fenster bereits freigegeben, wird eine Ausnahme in einem Tk-Rückruf nicht mehr protokolliert | bewusst; Verhalten bei lebendem Fenster getestet |
| 8 | e | KNX-Unterbruch wird erst nach etwa 80–110 s erkannt (Kern/xknx) | gemessen in AP7.5e5 |
| 9 | e | GA-Bezeichnungen und ausgehende Telegramme nur offline geprüft, nicht mit echtem KNX | offen; auch durch die Online-MQTT-Abnahme AP7.5f4 nicht abgedeckt |
| 10 | e | Bildlauf mit Auswahl bei hoher Telegrammfrequenz kann sich um einzelne Zeilen verschieben | offen |
| 11 | e | Keine Mutationsprüfung für AP7.5e (für AP7.5d nur auf einem Zwischenstand) | offen |
| 12 | b | Statusanzeige «verbindet»/«getrennt» stützt sich auf Zähler, die bis etwa 1 s älter sein können; MQTT nach früherer Verbindung zeigt «getrennt» statt «verbindet» | bewusst (vorsichtigere Anzeige) |
| 13 | f4 | `Zwischenhalt` in `tests/integration_mqtt/test_mosquitto.py` übernimmt aus `socket.create_connection(…, timeout=2)` ein Lese-Timeout von 2 s zum Broker; eine ruhige Verbindung kann dadurch nach 2 s abbrechen | festgestellt in AP7.5f4; im Online-Test durch eine eigene Unterklasse umgangen, `test_mosquitto.py` unverändert |
| 14 | f4 | Lokaler MQTT-Integrationslauf (`test_mosquitto.py` mit eigener Mosquitto-Instanz) in AP7.5 nicht ausgeführt (Start von Mosquitto und DNS-Fälle nicht freigegeben); nur die Sperre ohne Umgebungsvariablen geprüft | offen; letzter Lauf AP7.4f-5 |
| 15 | f4 | Online-Test hängt vom fremden, öffentlichen Broker ab (Verfügbarkeit, Lesbarkeit für Dritte); nach einem harten Prozessabbruch kann ein retained `offline` im eigenen, eindeutigen Testbereich zurückbleiben | bewusst; Bereinigung je Fall mit Nachprüfung |
| 16 | f5 | venv-Pfad und Python-Version in `README.md` (Stand AP0.1, Python 3.14.4) entsprechen nicht der in AP7.4/AP7.5 verwendeten Umgebung (Python 3.14.10, anderer Ablageort ausserhalb von OneDrive) | in README vermerkt; Klärung in AP12 |

## 12. Git-Historie und Versionierungsstand

### 12.1 Commits [Git]

| Etappe | Commit | Datum | Dateien | Diffstat |
|---|---|---|---|---|
| AP7.4f-5 (Ausgangsstand) | `a9b2a2d034037f655a328a75427e8f834427efb0` | 29.11.2026 | – | – |
| AP7.5b | `16d8a89dcf94cac7e58e6d9446fcb100979264bc` | 29.11.2026 | 11 | +1331/−1 |
| AP7.5c | `44e565e9f748eda7f11404945a96a3d840ab66a3` | 29.11.2026 | 4 | +822/−4 |
| AP7.5d | `39f7c29d90e802209c093f90feabc87e58c5dbbb` | 29.11.2026 | 4 | +1348/−10 |
| AP7.5e | `67a4c10e5497b77dae0b291c76e9155365f35a6d` | 29.11.2026 | 8 | +1140/−5 |

Gepusht: AP7.5b und AP7.5c gemeinsam, danach AP7.5d und AP7.5e je einzeln; `origin/main` =
`67a4c10e5497b77dae0b291c76e9155365f35a6d`.

### 12.2 Dateien und SHA-256 je Commit [Git]

Aus dem jeweiligen Commit berechnet (`git show <commit>:<datei> | sha256sum`).

| Commit | Datei | SHA-256 |
|---|---|---|
| `16d8a89` | `src/bridge/gui/__init__.py` | `7788c2190c6014572934d180504aab6142bea50e99d5b8fdacd3e8e3091e316b` |
| | `src/bridge/gui/__main__.py` | `c756331ae5b8dd88aa9be5f9d47a603aa412fa91b2b9b543f019520d8f068abb` |
| | `src/bridge/gui/fenster.py` | `9e2bdf79bf99de83ca01995283fbaedbb956abe07a4696f638cec5f13004c2f8` |
| | `src/bridge/gui/status.py` | `169c84b909ad1e3399af896db89047f7a479697c5ae1940fe7d9a7aa6117cd8a` |
| | `src/bridge/vermittler.py` | `e7ddb5a51ef39f987121bcf9988d8142c2a7a956b757c3237439a15238d44ebe` |
| | `tests/gui/_pfad.py` | `f2f46957dd3cd0fbdf42b9f157d5df5cbf5e43cc7a500abef64ced1c31cb1060` |
| | `tests/gui/test_einstieg.py` | `3910b8656ac0da2fd0e74e91c0178d98c729ecd9cc675c9edd08cddae0486d76` |
| | `tests/gui/test_fenster.py` | `d3eb036c357fe19260c911d3139e336676a4b60685940bf6f427b052ada74db2` |
| | `tests/gui/test_statisch.py` | `eeb88c7cab7bb915b1c8f7fdfcd56b87db01fbf6e72edc31febbd31ccda06db6` |
| | `tests/gui/test_status.py` | `3548c327370ac484606c1e9605236fe9f10b0746193bcd17f9d6def5fbb9059e` |
| | `tests/gui/test_vermittler_abbild.py` | `7f31d70978c5351dc7e13bba9510553bac21fe534d2d30b6f7cfc798906ada39` |
| `44e565e` | `src/bridge/gui/fenster.py` | `fbbda766bb63d294434bc03f6d78c746370841f9e991aa835b03c94f51b66ab0` |
| | `src/bridge/gui/zuordnungen.py` | `6a26d987399ad46d00f9cfd7933b9ceda3b724613a75981d16f578251b94aeac` |
| | `tests/gui/test_statisch.py` | `7e3575f31acb68b28cd6615873cc4a6a93918996c70324abc1670ad009eb06ef` |
| | `tests/gui/test_zuordnungen.py` | `fe90590251b4fe2fbfbd595d5841b57f06779e8dadf4be8e6bab3dd034b3e8fb` |
| `39f7c29` | `src/bridge/gui/fenster.py` | `42e1d8f4d7f44dc74f1c9c62958f65361be284f4a8eb6415227575298396d2c2` |
| | `src/bridge/gui/uebernahme.py` | `c899c07beb299061eb95c9c593ab5b1c216eb28bd7740ba426f5bf8f2769600b` |
| | `tests/gui/test_statisch.py` | `1888c8591a66389f53a36ddcc0555fdedd21c49ccb5a454ed0e5ca95c2c41126` |
| | `tests/gui/test_uebernahme.py` | `f93e5b766c03331d63bf962aae501932e704674e7fef9f5112a37403c3f26bc4` |
| `67a4c10` | `src/bridge/gui/diagnoseansicht.py` | `69b290878852a95045e31ac978b31faeb0b90be4851ea785a61bf93b56779703` |
| | `src/bridge/gui/fenster.py` | `2073a9ba87a1708baaf3620cbbc3a0531ca0de096eb365ae4676b3992d8b70e6` |
| | `src/bridge/gui/monitor.py` | `0febbe42bb77ab3b56dee85df808df73efac57f8faeb90871e7989c2aed2ad41` |
| | `tests/gui/test_diagnoseansicht.py` | `47e759c9e682e000d941bd11f1776ad5b042879f3a98b9ee5f3399f1e6bc9c19` |
| | `tests/gui/test_monitor.py` | `60c5f201ac5b7fb453a6a5b3c169a1b1200d54b94b85da478798296e9a621ef7` |
| | `tests/gui/test_statisch.py` | `f4cb0e5d63cb7e5cfd9932c7de4b7f793be71be6b5a38de60ed1209e99d76c10` |
| | `tests/gui/test_uebernahme.py` | `4157490f4df26be513a083418c5c45eba6a8f0636368b858156f6a936c5d7074` |
| | `tests/gui/test_zuordnungen.py` | `5875d91a4dfd5ee811da62a26053d7ec8dfde255c319848e3b9394af033da765` |

### 12.3 Nachweise ausserhalb des Repositorys

| Nachweis | Ort | SHA-256 | Hinweis |
|---|---|---|---|
| Prüfpaket AP7.5c | `Downloads\AP7.5c_ChatGPT_Pruefpaket.zip` | `2f55e98e37e82882abdfdecb49539410c1745defb261d2dd05ac9644434f2013` | enthält Auftrag, Bericht, Nachtrag (Vorfall), Protokolle, Fotos |
| Prüfpaket AP7.5d | `Downloads\AP7.5d_ChatGPT_Pruefpaket.zip` | `5b06d4230f67509f9a2dab2ed5f4f8388fa3e09d1b4fb56320fcf2a82b3dd01a` | Stand vor der Korrekturrunde |
| Prüfpaket AP7.5b | – | – | **nicht vorhanden** (keines erstellt) |
| Testprotokolle AP7.5b–e, Beobachtungsprotokoll AP7.5e5 | temporärer Arbeitsordner (Scratchpad) | – | flüchtig, nicht dauerhaft gesichert; bewusst nicht im Repository (lokale Pfade, Entscheid E-f6) |
| Regressions-, Lauf- und Verbindungsprotokolle AP7.5f4 | temporärer Arbeitsordner (Scratchpad) | – | flüchtig, nicht dauerhaft gesichert; Ergebnisse verdichtet in Kapitel 13 |

Die vier unveränderlichen Originaldateien wurden in allen Etappen vor und nach jeder Änderung mit ihren
Soll-SHA-256 geprüft und waren unverändert [Bericht].

## 13. AP7.5f – Abschluss, Regression und Online-MQTT-Abnahme

### 13.1 Etappen f1 bis f5

| Etappe | Datum | Inhalt | Ergebnis |
|---|---|---|---|
| f1 | 29.11.2026 | Evidenz gesammelt, dieses Protokoll erstellt (Entscheide E-f1 bis E-f8) | `docs/arbeitspakete/AP7_5_bridge_gui.md` |
| f2 | 29.11.2026 | Bedienungsanleitung der Bridge (Ordner `docs/bedienung/` freigegeben, E-f2) | [docs/bedienung/bridge.md](../bedienung/bridge.md) |
| f3 | 29.11.2026 | Gesamtarchitektur (Kapitel 1.4 neu, 5.1, 5.2, 6.6), Entscheidungsprotokoll (E25 umgesetzt, P1/K4 teilweise nachgewiesen), zentrale Testanleitung | [gesamtarchitektur.md](../architektur/gesamtarchitektur.md), [entscheidungsprotokoll.md](../architektur/entscheidungsprotokoll.md), [tests/LIESMICH.md](../../tests/LIESMICH.md) |
| f4 | 30.11.2026 | Offline-Regression; separater Online-MQTT-Test vorbereitet und nach je eigener Freigabe ausgeführt | Kapitel 13.2–13.4; `tests/integration_mqtt/online_test_mosquitto_org.py`; `tests/LIESMICH.md` Abschnitt 5 |
| f5 | 30.11.2026 | README nachgeführt, dieses Protokoll ergänzt, Gesamtdokumentation geprüft, Versionsumfang vorbereitet | Kapitel 13.5–13.6, 14 |

Kein Produktivcode wurde in AP7.5f geändert. Die vier Originaldateien, die Python-Cache-Dateien und
`bridge.json`/`bridge.log` unter `%LOCALAPPDATA%` blieben in allen Etappen unverändert [Bericht].

### 13.2 Offline-Regression (AP7.5f4, 30.11.2026) [Bericht]

Befehle gemäss [tests/LIESMICH.md](../../tests/LIESMICH.md) Abschnitt 3, je Bereich einzeln, mit `python -B -W
error::DeprecationWarning` und `PYTHONDONTWRITEBYTECODE=1`; Simulator nur mit `test_[pst]*.py`. Externe
MQTT-Tests waren ausgeschlossen. Ein Beobachter der TCP-Verbindungen (Abfrage alle 0,3 s) fand während der
Regression keine Verbindung von Python-Prozessen zu einer nicht lokalen Adresse.

| Bereich | Tests | bestanden | Fehler | übersprungen | Laufzeit |
|---|---:|---:|---:|---:|---:|
| Grundlagen | 257 | 257 | 0 | 0 | 8,8 s |
| Bridge-Kern | 470 | 470 | 0 | 0 | 46,2 s |
| Bridge-GUI | 143 | 143 | 0 | 0 | 11,3 s |
| Dozenten | 175 | 175 | 0 | 0 | 93,0 s |
| Simulator offline | 36 | 36 | 0 | 0 | 17,4 s |
| Statische Prüfungen | 33 | 33 | 0 | 0 | 2,4 s |
| **Gesamt** | **1114** | **1114** | **0** | **0** | |

Keine `DeprecationWarning`, kein Traceback. Die Tcl-Meldung `invalid command name "…_takt"` erschien 19-mal in
der GUI-Suite, jeweils nach dem Ende eines Tests; alle betroffenen Tests waren `ok`. Sie ist eine bekannte,
nachgelagerte Meldung beim Aufräumen, **kein Testfehler**, und nicht behoben (Kapitel 11, Nr. 1). Die
Ergebnisse entsprechen genau dem Stand AP7.5e4 (Kapitel 9.3).

**Lokale MQTT-Integration:** `tests/integration_mqtt/test_mosquitto.py` wurde nur ohne Umgebungsvariablen und mit
gesperrtem Netzwerk gestartet (übersprungen, 0 Verbindungsversuche). Ein Lauf mit eigener Mosquitto-Instanz
war nicht freigegeben (Kapitel 11, Nr. 14).

### 13.3 Online-MQTT-Abnahme gegen `test.mosquitto.org:1883` (AP7.5f4, 30.11.2026) [Bericht]

Separater Test `tests/integration_mqtt/online_test_mosquitto_org.py` (Beschreibung: [tests/LIESMICH.md](../../tests/LIESMICH.md)
Abschnitt 5). Jede Ausführung nur nach eigener Freigabe des Projektverantwortlichen, mit
`BRIDGE_ONLINE_FREIGABE=test.mosquitto.org:1883` und Auswahl der freigegebenen Fälle über `-k`. Vor jedem Lauf:
Git-Stand, Datei-SHA-256 und Auswahl (mit gesperrtem Netzwerk) geprüft. Jeder Lauf verwendete einen eigenen
Topic-Bereich `ga-bridge-onlinetest-<Laufkennung>` (Team 9); die Vorprüfung fand ihn jeweils leer.

| Lauf | Fälle | Topic-Bereich | Testdatei (SHA-256, gekürzt) | Ergebnis |
|---|---|---|---|---|
| 1 | 1 und 2 (`-k test_online_01 -k test_online_02`) | `ga-bridge-onlinetest-623a0905` | `3bd84bfb…` | `Ran 2 tests in 13.758s – OK` |
| 2 | 3 (`-k test_online_03`, zusätzlich `BRIDGE_ONLINE_STATUS_RETAINED=1`) | `ga-bridge-onlinetest-48576f86` | `86749c45…` | `Ran 1 test in 14.140s – OK` |
| 3 | 4 (`-k test_online_04`) | `ga-bridge-onlinetest-b0a893bb` | `86749c45…` | `Ran 1 test in 21.271s – OK` |

Zwischen Lauf 1 und Lauf 2 wurden die Fälle 3 und 4 auf Entscheid des Projektverantwortlichen an den
freigegebenen Ablauf angepasst (Fall 3: ganze Bridge mit Retain-Flag von `online`/`offline` statt Statusmeldung
S4; Fall 4: Sperrphase, Retain-Flag des Last Will und Befehlsempfang nach der Wiederverbindung ergänzt). Die
Fälle 1 und 2 blieben unverändert.

| Fall | Prüfung | Ergebnis |
|---|---|---|
| 1 | Verbindung, Status, sauberes Beenden | `Bridge` (ohne KNX) verbunden; `online` beim Test-Client; `mqtt_status(abbild())` = «verbunden»; `beenden()` ok, `offline` empfangen, kein Paho-Thread übrig |
| 2 | QoS 0/1, Topic, UTF-8-Payload | je ein Befehl auf `…/team9/Onlinetest/Wert/set` mit QoS 1 und QoS 0 empfangen; Topic, relatives Topic, Rohdaten (UTF-8 mit «äöü») unverändert; `retain=False`; QoS 1 bzw. 0; genau 2 Eingänge, `verworfen_fremd` = 0 |
| 3 | Retained Online-/Offline-Status | später Abonnent erhält `online` mit `retain=True` (19:28:46.116); nach `beenden()` (19:28:46.145) erhält ein neuer Abonnent `offline` mit `retain=True` (19:28:46.723); der laufende Beobachter erhielt beide Meldungen live mit `retain=False` (MQTT-Regel: Flag nur bei Auslieferung an neue Abonnenten) |
| 4 | Unterbruch, Last Will, Wiederverbindung, Empfang danach | über eine lokale Zwischenstelle auf `127.0.0.1`: Unterbruch 19:29:35.129 (gekappt und 5 s gesperrt), Kanal sofort «getrennt»; Last Will `offline` live nach < 0,1 s; später Abonnent erhält `offline` mit `retain=True`; 2 Verbindungsversuche während der Sperre abgewiesen; Freigabe 19:29:40.129; Wiederverbindung 19:29:42.258 (2,1 s nach Freigabe, 7,1 s nach Unterbruch); wieder `online`; Befehl danach empfangen (QoS 1, `retain=False`); Zähler `verbunden` 2, `getrennt` 3 (Unterbruch und 2 abgewiesene Versuche); sauber beendet, `offline` |

**Bereinigung:** Nach jedem Fall leerte der Test nur die eigenen Topics `…/team9/bridge/status` und
`…/team9/Onlinetest/Wert/status` mit leeren retained Meldungen und prüfte mit einem neuen Client den eigenen
Bereich (Lauf 1: 3 s; Läufe 2 und 3: 8 s). Danach prüfte ein separater Prozess jeden Bereich unabhängig 8 s lang,
nur abonnierend:

| Lauf | Bereinigung im Test | unabhängige Nachprüfung (8 s) |
|---|---|---|
| 1 | bestanden | 0 Meldungen, 0 retained |
| 2 | 19:28:46.860, danach 0 Meldungen | 19:29:01–19:29:09: 0 Meldungen, 0 retained |
| 3 | 19:29:43.533, danach 0 Meldungen | 19:30:01–19:30:10: 0 Meldungen, 0 retained |

Nach allen Läufen waren **keine retained Nachrichten** im eigenen Bereich vorhanden. Es gab keine unerwarteten
Nachrichten und keine Topic-Kollisionen; fremde Topics wurden weder abonniert noch verändert. Alle beobachteten
Verbindungen gingen an eine einzige Adresse des Brokers auf Port 1883; es wurden **keine KNX-Verbindungen**
aufgebaut. Die Lauf- und Verbindungsprotokolle sind nicht im Repository (Kapitel 12.3).

### 13.4 Abnahmegrenzen

Die Online-MQTT-Abnahme belegt das MQTT-Verhalten der Bridge über einen echten, entfernten Broker, **nicht die
vollständige KNX-MQTT-Kette**. Weiterhin offen bzw. nicht nachgewiesen:

- KNX-Kommunikation während der Online-MQTT-Tests (die KNX-Seite war durch eine nie verbindende Attrappe
  ersetzt);
- reale GA-Zuordnungen in der vollständigen Kette (keine Mapping-Datei aktiv);
- ausgehende KNX-Telegramme (in AP7.5e5 bewusst nichts gesendet);
- vollständige DPT-Unterstützung;
- P1/K4 nur **teilweise** nachgewiesen und P6 **offen**, gemäss Entscheidungsprotokoll (Hinweis zu P1/K4 vom
  29.11.2026).

KNX Virtual ist auf dem Entwicklungs-PC verfügbar und wurde in AP7.5e5 für eine manuelle Empfangsprüfung
verwendet (Kapitel 10). Daraus folgt **nicht**, dass die vollständige Integration getestet ist; diese ist für
AP7.6 vorgesehen.

### 13.5 Gesamtprüfung der Dokumentation (AP7.5f5)

Geprüft auf gegenseitige Übereinstimmung: `README.md`, dieses Protokoll, `docs/bedienung/bridge.md`,
`docs/architektur/gesamtarchitektur.md`, `docs/architektur/entscheidungsprotokoll.md`, `tests/LIESMICH.md`,
`tests/integration_mqtt/LIESMICH.md` – Reiternamen («Zuordnungen», «KNX-Monitor», «Diagnose»), Startbefehle
(`python -m bridge.gui --team N [--konfig ORDNER]`, `python -m bridge --team N`), Teamordner
(`%LOCALAPPDATA%\Transferarbeit-GA\bridge\team<N>`), Testmuster, Trennung Offline/Online, Stand von E25,
P1/K4 und P6. README neu: Projektstand, Kurzstart Bridge, Verweise.

### 13.6 Versionierungsstand

> **Nachtrag 11.12.2026:** Die unten genannten Dateien sind seit dem 30.11.2026 mit Commit `8ce8ef8` versioniert und
> auf `origin/main` (Git-Historie). Der folgende Text beschreibt den Stand davor.

Die Dateien aus AP7.5f1–f5 sind zur gemeinsamen Versionierung vorbereitet und **noch nicht versioniert**
(Stand 30.11.2026: `main` = `origin/main` = `67a4c10e5497b77dae0b291c76e9155365f35a6d`):

| Etappe | Datei | Art |
|---|---|---|
| f1 (f5 ergänzt) | `docs/arbeitspakete/AP7_5_bridge_gui.md` | neu |
| f2 | `docs/bedienung/bridge.md` | neu (neuer Ordner `docs/bedienung/`) |
| f3 | `docs/architektur/gesamtarchitektur.md` | geändert |
| f3 | `docs/architektur/entscheidungsprotokoll.md` | geändert |
| f3 (f4 ergänzt) | `tests/LIESMICH.md` | neu |
| f4 | `tests/integration_mqtt/online_test_mosquitto_org.py` | neu |
| f5 | `README.md` | geändert |

SHA-256 und Zeilenzahlen stehen im Abschlussbericht AP7.5f5 (eine Angabe des eigenen Hashwerts in diesem
Dokument ist nicht möglich).

## 14. Gesamtstatus und Abschluss

| Etappe | Status |
|---|---|
| AP7.5a Bestandsaufnahme | abgeschlossen (nur lesend) |
| AP7.5b Grundgerüst und Status | abgenommen, versioniert, gepusht |
| AP7.5c Zuordnungsübersicht | abgenommen, versioniert, gepusht (Vorbehalte Kapitel 11) |
| AP7.5d Mapping-Datei übernehmen | abgenommen nach Korrekturrunde, versioniert, gepusht |
| AP7.5e KNX-Monitor und Diagnose | abgenommen inkl. manueller KNX-Virtual-Abnahme, versioniert, gepusht |
| AP7.5f Abschluss | f1–f5 abgeschlossen; Offline-Regression 1114/1114; Online-MQTT-Abnahme Fälle 1–4 bestanden; Versionierung vorbereitet, noch nicht ausgeführt |

AP7.5 ist fachlich abgeschlossen. Offen bleiben die Versionierung der AP7.5f-Dateien (nach Freigabe), die
technischen Schulden in Kapitel 11 und die Abnahmegrenzen in Kapitel 13.4. Zeitbudget: nicht nachgeführt
(Entscheid E-f4).

Stand des Protokolls bis Kapitel 12 (ohne Nachträge): 29.11.2026, AP7.5f1.

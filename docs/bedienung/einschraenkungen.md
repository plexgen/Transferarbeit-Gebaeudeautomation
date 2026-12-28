# Bekannte Einschränkungen

| | |
|---|---|
| **Status** | 28.12.2026, mit den Ergebnissen des S4/OA-4-Prüftermins vom 28.12.2026; noch nicht abgenommen (AP12-2) |
| **Zielgruppe** | Lehrperson, Betreuung, Abnahme |

Die Liste nennt, was die Lösung **nicht** kann und was **nicht nachgewiesen** ist. Die Spalte «Quelle» führt zu den
Einzelheiten. Punktnummern (OP-n) sind je Protokoll vergeben und deshalb mit dem Paket angegeben.

| Art | Bedeutung |
|---|---|
| **Grenze** | technisch bedingt oder bewusst so gebaut |
| **Nicht nachgewiesen** | kann funktionieren, ist aber nicht real geprüft |
| **Bekanntes Verhalten** | fällt auf, ist aber kein Fehler; wird nicht geändert |
| **Entscheid offen** | Änderung möglich, vom Auftraggeber nicht entschieden |
| **Befund, nicht beurteilt** | beim Prüftermin S4 beobachtet; ob das im Unterricht stört, ist vom Auftraggeber nicht beurteilt |

## 1. Das Wichtigste für den Unterricht

1. **Je Team ein eigener PC mit eigenem KNX Virtual.** Zwei Bridges am selben KNX Virtual funktionieren nicht
   zuverlässig (G1).
2. **Den Betrieb mit mehreren PCs vorher ausprobieren.** Er ist nicht real geprüft (E1).
3. **«startet …» beim Simulator bleibt etwa 20 Sekunden stehen.** Das ist normal (OA-3).
4. **Fällt KNX aus, zeigt die Bridge das erst nach etwa 80 bis 110 Sekunden.**
5. **Der Broker ist ohne Passwort offen.** Nur im geschlossenen Unterrichtsnetz betreiben (E12).

## 2. KNX und mehrere Teams

| Nr. | Einschränkung | Art | Folge | Quelle |
|---|---|---|---|---|
| G1 (AP7.7-OP-2) | Ein zweiter KNX-Tunnel auf demselben KNX Virtual ist nicht zuverlässig; danach nahm KNX Virtual bis zum Neustart keinen Tunnel mehr an | Grenze | nie zwei Bridges an denselben KNX Virtual | AP7.7 Kap. 7 |
| E1 (AP7.7-OP-9c) | Betrieb mit getrenntem Dozenten-PC und mehreren Team-PCs | Nicht nachgewiesen | Annahme; geprüft ist nur ein PC | AP7.7 Kap. 10.4, AP9 |
| AP7.7-OP-9a, -9b | zwei gleichzeitige Tunnel; dieselbe KNX-Rückmeldung gleichzeitig bei zwei Teams (nur offline geprüft) | Nicht nachgewiesen | wegen G1 real nicht prüfbar | AP7.7, AP9 |
| AP7.7-OP-9d | reiner Netzunterbruch bei weiterlaufendem KNX Virtual | Nicht nachgewiesen | Wiederverbindung nach einem Neustart von KNX Virtual ist belegt | AP7.7 Kap. 10.5 |
| V-AP9-8 | «genau ein Telegramm je Befehl» nur indirekt nachgewiesen, kein Busmonitor | Nicht nachgewiesen | keine bekannte Auswirkung | AP9 Kap. 6 |
| AP7.7-OP-4 | Die Sperre gegen einen Doppelstart der Bridge wirkt nur auf einem PC | Grenze | dasselbe Team nie auf zwei PCs starten | AP7.7 Kap. 7 |
| AP7.7-OP-3 | `--einrichten` setzt immer die Standard-Topic-Basis | Entscheid offen (E-R-7) | abweichende Basis in `bridge.json` von Hand eintragen | [bridge.md](bridge.md) 4.5 |
| AP7.5 Nr. 8 | KNX-Unterbruch wird erst nach etwa 80–110 s erkannt | Grenze | Anzeige «verbunden» kann so lange falsch sein | AP7.5 Kap. 11 |
| – | Die Bridge fragt Zustände beim Start nicht ab | Grenze | Werte gelten erst nach der nächsten Meldung als bestätigt | [dozent.md](dozent.md) 7.5 |

## 3. Datenpunkttypen

Alle sechs DPT sind offline getestet. Mit KNX Virtual **real** belegt ist laut Entscheidungsprotokoll (P6, Stand
04.12.2026), bei 1.001 ergänzt um AP7.7 und AP9:

| DPT | Real belegt | Nicht real belegt |
|---|---|---|
| 1.001 | Senden `ON` auf `0/0/1`, `0/0/3`, `0/0/5` und `0/0/6`; Senden `OFF` auf `0/0/1` und `0/0/3`, erkennbar an der Rückmeldung des Aktors; Empfang `ON` und `OFF` | Senden `OFF` auf `0/0/5` und `0/0/6` |
| 1.008 | `UP` und `DOWN` | – |
| 1.007 | Anhalten (`STOP`) | `STEP_UP`, `STEP_DOWN`, `INCREASE`, `DECREASE` |
| 3.007 | `DOWN:5`, `STOP` | Richtung `UP` |
| 5.001 | Empfang von 50 und 100 % | übrige Werte; Senden |
| 5.003 | – | alles; mit der Testanlage nicht prüfbar (E27) |

Beleg für 1.001 `OFF`: [AP9-Protokoll](../arbeitspakete/AP9_gesamttest.md) Kapitel 4.5, Läufe 5 bis 7
([Rohdaten Lauf 5](../arbeitspakete/nachweise/AP9/lauf5/stdout.txt), Prüfpunkte K-2 und K-3), und
[AP7.7-Protokoll](../arbeitspakete/AP7_7_mehrteambetrieb.md) Kapitel 6.7. In AP9 ist das Telegramm nicht mit einem
Busmonitor aufgezeichnet (V-AP9-8).

| Nr. | Einschränkung | Art | Folge | Quelle |
|---|---|---|---|---|
| Rundung | 5.001 löst auf etwa 0,39 %, 5.003 auf etwa 1,41° auf (z. B. 180° → 181°) | Grenze | kleine Abweichungen sind normal | AP1.4 |
| F2 (AP7.7-OP-5) | 3.007 `STOP` wird als Rohwert 0 gesendet, die Original-Bridge sendete 8; beides ist ein KNX-Stopp | Entscheid offen (E-R-6) | Dimmstopp funktioniert mit der Testanlage | AP7.6 Kap. 15 Nr. 1 |
| F3 (AP7.7-OP-5) | 1.007 nimmt zusätzlich `INCREASE`/`DECREASE` an; eine Übersetzung unterscheidet Gross- und Kleinschreibung | Entscheid offen (E-R-6) | Befehle genau so schreiben wie im Mapping | AP7.6 Kap. 15 Nr. 2, 3 |

Alle Nachweise stammen von KNX Virtual, nicht von einer physischen KNX-Anlage.

## 4. Dozenten-Anwendung

| Nr. | Einschränkung | Art | Folge | Quelle |
|---|---|---|---|---|
| OA-3 | «startet …» steht etwa 20 s, obwohl der Simulator schon sendet | Bekanntes Verhalten (Entscheid 09.12.2026) | nicht als Fehler werten; der MQTT-Monitor zeigt den echten Stand | [dozent.md](dozent.md) 5.3 |
| – | Mappings gelangen nicht automatisch zur Bridge | Grenze | exportieren und in der Bridge übernehmen | [dozent.md](dozent.md) 2.2 |
| – | Zwei Dozenten-Anwendungen mit gleicher Topic-Basis auf verschiedenen PCs trennen sich gegenseitig | Grenze | nur eine je Topic-Basis betreiben | [dozent.md](dozent.md) 6.4 |
| – | Der MQTT-Monitor hält bei dauerhaft mehr als etwa 500 Nachrichten/s nicht mit | Grenze | älteste Nachrichten werden nicht angezeigt | [dozent.md](dozent.md) 6.4 |
| S4 Befund 5 | Im Vorlagen-Editor sind lange MQTT-Topics in den Eingabefeldern gekürzt (beobachtet bei 100, 125 und 150 % Skalierung) | Befund, nicht beurteilt | Inhalt durch Klick ins Feld lesbar | [S4-Rückmeldung](../arbeitspakete/nachweise/S4/rueckmeldung.md#befunde-im-einzelnen) |
| AP6 A7 | Wird eine Vorlage gelöscht und gleichnamig neu angelegt, beginnt ihre Version wieder bei 1; ein gleichzeitiger zweiter Bearbeiter derselben Datenbankdatei kann sie ohne Konfliktmeldung ersetzen | Akzeptiertes Restrisiko | im normalen Betrieb nicht erreichbar, die Anwendung läuft nur einmal je Benutzer | AP6 Kap. 10 |

## 5. Bridge-Oberfläche

| Nr. | Einschränkung | Art | Folge | Quelle |
|---|---|---|---|---|
| S4 Befund 1, E-R-12 | Die Oberfläche ist nicht DPI-bewusst. Bei 125 % und 150 % Skalierung ist die Schrift unscharf, aber lesbar; bei 100 % ist sie scharf | Bekanntes Verhalten (Entscheid E-R-12 vom 28.12.2026: nur dokumentieren) | für scharfe Schrift 100 % verwenden | AP7.5 Nr. 2; [S4-Rückmeldung](../arbeitspakete/nachweise/S4/rueckmeldung.md#befunde-im-einzelnen) |
| S4 Befund 2 | Reiter «Diagnose»: die Spalte «Meldung» ist abgeschnitten, eine waagrechte Bildlaufleiste fehlt (beobachtet bei 100, 125 und 150 %, in allen geprüften Fenstergrössen) | Befund, nicht beurteilt | die volle Meldung steht nur für den letzten Versuch im Statusbereich | [S4-Rückmeldung](../arbeitspakete/nachweise/S4/rueckmeldung.md#befunde-im-einzelnen) |
| S4 Befund 3 | In der kleinsten Fenstergrösse ist die Rückmeldung nach «Mapping-Datei übernehmen» rechts abgeschnitten (z. B. «… ist ak»), ohne Bildlauf; bei 100 % ist dort auch der Spaltenkopf «Übersetzung» abgeschnitten (beobachtet bei 150 % und 100 %) | Befund, nicht beurteilt | der Schluss der Rückmeldung ist in dieser Fenstergrösse nicht lesbar | [S4-Rückmeldung](../arbeitspakete/nachweise/S4/rueckmeldung.md#befunde-im-einzelnen) |
| AP11 Ü-3, Ü-4; S4 Befund 4 | Im kleinsten Fenster ist die Zuordnungstabelle sehr niedrig, bei langen Fehlermeldungen fast nicht sichtbar; beim Prüftermin S4 zeigte sie 2 Zeilen und das Diagnose-Protokoll 3 Zeilen (100, 125 und 150 %). Zur niedrigen Tabelle bei 150 % in der kleinsten Fenstergrösse: laut Auftraggeber nicht störend. Auf kleinen oder stark skalierten Bildschirmen ist das Startfenster rechnerisch zu hoch (nicht beobachtet) | Grenze | Fenster vergrössern bzw. 100 % Skalierung verwenden | [AP11-Protokoll](../arbeitspakete/AP11_qualitaetssicherung.md) 5; [S4-Rückmeldung](../arbeitspakete/nachweise/S4/rueckmeldung.md#befunde-im-einzelnen) |
| AP7.5 Nr. 5 | Scheitert eine Übernahme nach dem Speichern, meldet der Kern fälschlich «nicht gespeichert»; die Oberfläche zeigt «Speicherzustand unklar» | Grenze | Vorgehen in [bridge.md](bridge.md) 9, Nr. 3 | AP7.5 Nr. 5 |
| AP7.5 Nr. 1 | Meldung `invalid command name "…_takt"` beim Schliessen | Bekanntes Verhalten | harmlos | AP7.5 Nr. 1 |
| AP7.5 Nr. 3 | Änderung der Windows-Systemzeit erst nach Neustart berücksichtigt | Grenze | Zeitangaben danach vorsichtig lesen | AP7.5 Nr. 3 |
| AP7.5 Nr. 9 | Bezeichnungen eingehender Telegramme im KNX-Monitor nur offline geprüft | Nicht nachgewiesen | keine bekannte Auswirkung | Entscheidungsprotokoll P1 |
| AP7.5 Nr. 10 | Bildlauf verschiebt sich bei vielen Telegrammen um einzelne Zeilen | Bekanntes Verhalten | Auswahl aufheben | AP7.5 Nr. 10 |

**Prüftermin S4/OA-4 vom 28.12.2026:** Beide Anwendungen sind bei 100, 125 und 150 % Skalierung in mehreren
Fenstergrössen geprüft (Standard, kleinste, maximiert; nicht jede Kombination); Ergebnis S4: bestanden mit Befund. Die Befunde stehen in den
Tabellen der Kapitel 4 und 5. Zu OA-4:

- **B1 (waagrechter Bildlauf im Reiter «Simulatoren»):** nicht auslösbar. In der kleinsten Fenstergrösse bei
  150 % erscheint keine waagrechte Bildlaufleiste; alle Spalten bis «Aktionen» sind sichtbar und alle Knöpfe
  bedienbar. Vom Auftraggeber als erledigt entschieden.
- **G8 (Knopfzustand beim Doppelstart):** bestanden. Nach dem Klick auf «Start» ist «Start» sofort ausgegraut;
  weitere Klicks bleiben ohne Wirkung.

Nachweise: [S4-Nachweise](../arbeitspakete/nachweise/S4/LIESMICH.md).

## 6. Installation

| Nr. | Einschränkung | Art | Folge | Quelle |
|---|---|---|---|---|
| Q-14 | Nur die drei direkten Pakete haben eine feste Version, neun mittelbare nicht | Grenze (Entscheid 11.12.2026) | nach jeder Neuinstallation prüfen | [installation.md](installation.md) 3.4 |
| Q-2 (AP7.7-OP-7) | Umgeleitete Konsolenausgabe von Bridge und Dozenten-Anwendung ist cp1252 statt UTF-8 | Bekanntes Verhalten (Entscheid 11.12.2026) | vorher `$env:PYTHONIOENCODING = "utf-8"`; Protokolldateien sind nicht betroffen | [installation.md](installation.md) 3.5 |
| IV-1, -2, -5 bis -8, -10 | Installation auf frischem Rechner, Klon von GitHub, Mosquitto im Netz, KNX Virtual, WebView2, mehrere PCs, Windows 10 | Nicht nachgewiesen | bei der ersten Einrichtung Zeit einplanen | [installation.md](installation.md) 9 |
| – | Keine Anmeldung und keine Verschlüsselung am Broker | Grenze (E12) | nur im geschlossenen Unterrichtsnetz | [bridge.md](bridge.md) 10 |

## 7. Nicht Teil der Lösung

- EXE-Programme (AP10, zurückgestellt).
- Weitere Bussysteme wie BACnet oder Modbus.
- Automatische Verteilung der Mappings an die Bridges.

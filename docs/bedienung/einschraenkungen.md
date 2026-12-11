# Bekannte Einschränkungen

| | |
|---|---|
| **Status** | 11.12.2026, vollständig bis auf die Ergebnisse des S4/OA-4-Prüftermins; noch nicht abgenommen (AP12-2) |
| **Zielgruppe** | Lehrperson, Betreuung, Abnahme |

Die Liste nennt, was die Lösung **nicht** kann und was **nicht nachgewiesen** ist. Die Spalte «Quelle» führt zu den
Einzelheiten. Punktnummern (OP-n) sind je Protokoll vergeben und deshalb mit dem Paket angegeben.

| Art | Bedeutung |
|---|---|
| **Grenze** | technisch bedingt oder bewusst so gebaut |
| **Nicht nachgewiesen** | kann funktionieren, ist aber nicht real geprüft |
| **Bekanntes Verhalten** | fällt auf, ist aber kein Fehler; wird nicht geändert |
| **Entscheid offen** | Änderung möglich, vom Auftraggeber nicht entschieden |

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
04.12.2026):

| DPT | Real belegt | Nicht real belegt |
|---|---|---|
| 1.001 | Senden `ON`; Empfang `ON` und `OFF` | Senden `OFF` |
| 1.008 | `UP` und `DOWN` | – |
| 1.007 | Anhalten (`STOP`) | `STEP_UP`, `STEP_DOWN`, `INCREASE`, `DECREASE` |
| 3.007 | `DOWN:5`, `STOP` | Richtung `UP` |
| 5.001 | Empfang von 50 und 100 % | übrige Werte; Senden |
| 5.003 | – | alles; mit der Testanlage nicht prüfbar (E27) |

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
| AP6 A7 | Wird eine Vorlage gelöscht und gleichnamig neu angelegt, beginnt ihre Version wieder bei 1; ein gleichzeitiger zweiter Bearbeiter derselben Datenbankdatei kann sie ohne Konfliktmeldung ersetzen | Akzeptiertes Restrisiko | im normalen Betrieb nicht erreichbar, die Anwendung läuft nur einmal je Benutzer | AP6 Kap. 10 |

## 5. Bridge-Oberfläche

| Nr. | Einschränkung | Art | Folge | Quelle |
|---|---|---|---|---|
| S4, E-R-12 | Anzeige über 100 % Skalierung und in kleinen Fenstern nicht geprüft. Die Oberfläche ist nicht DPI-bewusst; bei mehr als 100 % ist die Schrift voraussichtlich unscharf | Nicht nachgewiesen | bis zum Prüftermin bei Darstellungsproblemen 100 % verwenden | AP7.5 Nr. 2; Restarbeitsplanung 4 |
| AP11 Ü-3, Ü-4 | Im kleinsten Fenster ist die Zuordnungstabelle sehr niedrig, bei langen Fehlermeldungen fast nicht sichtbar. Auf kleinen oder stark skalierten Bildschirmen ist das Startfenster rechnerisch zu hoch (nicht beobachtet) | Grenze | Fenster vergrössern bzw. 100 % Skalierung verwenden | [AP11-Protokoll](../arbeitspakete/AP11_qualitaetssicherung.md) 5 |
| AP7.5 Nr. 5 | Scheitert eine Übernahme nach dem Speichern, meldet der Kern fälschlich «nicht gespeichert»; die Oberfläche zeigt «Speicherzustand unklar» | Grenze | Vorgehen in [bridge.md](bridge.md) 9, Nr. 3 | AP7.5 Nr. 5 |
| AP7.5 Nr. 1 | Meldung `invalid command name "…_takt"` beim Schliessen | Bekanntes Verhalten | harmlos | AP7.5 Nr. 1 |
| AP7.5 Nr. 3 | Änderung der Windows-Systemzeit erst nach Neustart berücksichtigt | Grenze | Zeitangaben danach vorsichtig lesen | AP7.5 Nr. 3 |
| AP7.5 Nr. 9 | Bezeichnungen eingehender Telegramme im KNX-Monitor nur offline geprüft | Nicht nachgewiesen | keine bekannte Auswirkung | Entscheidungsprotokoll P1 |
| AP7.5 Nr. 10 | Bildlauf verschiebt sich bei vielen Telegrammen um einzelne Zeilen | Bekanntes Verhalten | Auswahl aufheben | AP7.5 Nr. 10 |

Für die Dozenten-Anwendung steht die Prüfung bei geänderter Skalierung ebenfalls aus (S4), dazu OA-4: waagrechter
Bildlauf (B1) und Knopfzustand beim Doppelstart (G8). Der Prüftermin ist verschoben; eine automatisierte Vorprüfung
ersetzt ihn nicht.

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

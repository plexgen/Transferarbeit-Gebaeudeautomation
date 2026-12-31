# Bekannte Einschränkungen

| | |
|---|---|
| **Status** | 28.12.2026, mit den Ergebnissen des S4/OA-4-Prüftermins vom 28.12.2026; mit AP12 abgenommen am 29.12.2026. Nachtrag 29.12.2026: IV-2 und AP10 (Kapitel 6 und 7; AP10 umgesetzt, EXE-Grenzen in Kapitel 6); AP13 Mapping-Editor der Teams (Kapitel 8). Nachtrag 30.12.2026: Zweitrechner-Test (IV-Zeile und AP10 in Kapitel 6, AP13-7 in Kapitel 8). Nachtrag 31.12.2026: AP14 Statusanzeige (Kapitel 9; Kann-Ziel nach v1.0.0, noch nicht abgenommen) |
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
2. **Den Betrieb mit mehreren PCs vorher ausprobieren.** Er ist nicht nachgewiesen (E1); geprüft ist nur ein separater
   Rechner für ein Team.
3. **«startet …» beim Simulator bleibt etwa 20 Sekunden stehen.** Das ist normal (OA-3).
4. **Fällt KNX aus, zeigt die Bridge das erst nach etwa 80 bis 110 Sekunden.**
5. **Der Broker ist ohne Passwort offen.** Nur im geschlossenen Unterrichtsnetz betreiben (E12).

## 2. KNX und mehrere Teams

| Nr. | Einschränkung | Art | Folge | Quelle |
|---|---|---|---|---|
| G1 (AP7.7-OP-2) | Ein zweiter KNX-Tunnel auf demselben KNX Virtual ist nicht zuverlässig; danach nahm KNX Virtual bis zum Neustart keinen Tunnel mehr an | Grenze | nie zwei Bridges an denselben KNX Virtual | AP7.7 Kap. 7 |
| E1 (AP7.7-OP-9c) | Betrieb mit getrenntem Dozenten-PC und mehreren Team-PCs | Nicht nachgewiesen | Annahme; geprüft: ein PC (AP9) sowie ein separater Team-Rechner für ein Team (Zweitrechner-Test 30.12.2026, [AP13](../arbeitspakete/AP13_team_mapping_editor.md) 6e); mehrere Team-PCs bzw. Mehrteam-Betrieb nicht nachgewiesen. Einstufung «Nicht nachgewiesen» bestätigt (Entscheid des Auftraggebers vom 30.12.2026) | AP7.7 Kap. 10.4, AP9, AP13 6e |
| AP7.7-OP-9a, -9b | zwei gleichzeitige Tunnel; dieselbe KNX-Rückmeldung gleichzeitig bei zwei Teams (nur offline geprüft) | Nicht nachgewiesen | wegen G1 real nicht prüfbar | AP7.7, AP9 |
| AP7.7-OP-9d | reiner Netzunterbruch bei weiterlaufendem KNX Virtual | Nicht nachgewiesen | Wiederverbindung nach einem Neustart von KNX Virtual ist belegt | AP7.7 Kap. 10.5 |
| V-AP9-8 | «genau ein Telegramm je Befehl» nur indirekt nachgewiesen, kein Busmonitor | Nicht nachgewiesen | keine bekannte Auswirkung | AP9 Kap. 6 |
| AP7.7-OP-4 | Die Sperre gegen einen Doppelstart der Bridge wirkt nur auf einem PC | Grenze | dasselbe Team nie auf zwei PCs starten | AP7.7 Kap. 7 |
| AP7.7-OP-3 | `--einrichten` setzt immer die Standard-Topic-Basis | Grenze, bewusst offen (F-9a, 30.12.2026) | abweichende Basis in `bridge.json` von Hand eintragen | [bridge.md](bridge.md) 4.5 |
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
| F2 (AP7.7-OP-5) | 3.007 `STOP` wird als Rohwert 0 gesendet, die Original-Bridge sendete 8; beides ist ein KNX-Stopp | Grenze, bewusst offen (F-9c, 30.12.2026) | Dimmstopp funktioniert mit der Testanlage | AP7.6 Kap. 15 Nr. 1 |
| F3 (AP7.7-OP-5) | 1.007 nimmt zusätzlich `INCREASE`/`DECREASE` an; eine Übersetzung unterscheidet Gross- und Kleinschreibung | Grenze, bewusst offen (F-9c, 30.12.2026) | Befehle genau so schreiben wie im Mapping | AP7.6 Kap. 15 Nr. 2, 3 |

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
| IV-1, -2, -5 bis -8, -10 | Nicht nachgewiesen: Installation auf frischem Rechner, Klon von GitHub auf einem zweiten Rechner (auf diesem PC geprüft am 29.12.2026), Mosquitto im Netz als installierter Dienst, Installation von KNX Virtual, WebView2, mehrere Team-PCs bzw. Mehrteam-Betrieb, Windows 10. Nachgewiesen ist im Zweitrechner-Test vom 30.12.2026 nur: ein separater Team-Rechner (VM auf separatem Notebook) für ein Team, getrennt vom Dozenten-PC, im privaten WLAN mit Test-Broker und KNX Virtual ([AP13](../arbeitspakete/AP13_team_mapping_editor.md) 6e) | Nicht nachgewiesen | bei der ersten Einrichtung Zeit einplanen | [installation.md](installation.md) 9 |
| – | Keine Anmeldung und keine Verschlüsselung am Broker | Grenze (E12) | nur im geschlossenen Unterrichtsnetz | [bridge.md](bridge.md) 10 |
| AP10 | EXE-Programme auf dem Testrechner (Windows 11 Home) geprüft; `bridge.exe` und `editor.exe` liefen am 30.12.2026 zusätzlich im Zweitrechner-Test auf einem zweiten Rechner (VM auf separatem Notebook, Windows-Version nicht dokumentiert; [AP13](../arbeitspakete/AP13_team_mapping_editor.md) 6e); weitere PCs, Windows 10 und Rechner ohne WebView2 ungeprüft | Nicht nachgewiesen | vor dem Unterricht auf dem Zielrechner starten und einen Simulator testen | [installation.md](installation.md) 4.5, [AP10](../arbeitspakete/AP10_exe.md) |
| AP10 | EXE ohne Code-Signatur; SmartScreen oder Virenscanner können warnen oder blockieren | Grenze | Start aus der venv bleibt der Regelweg | [installation.md](installation.md) 4.5 |
| AP10 | In der EXE nur die Oberflächen: `--einrichten` und die Konsolenform der Bridge nur aus der venv; `bridge.exe --help` nennt als Aufruf «python -m bridge.gui» | Grenze | `bridge.json` aus der venv erzeugen | [installation.md](installation.md) 4.3, 4.5 |

## 7. Nicht Teil der Lösung

- Installationsprogramm, Code-Signatur und automatische Updates der EXE-Programme (AP10). Die EXE selbst sind seit
  dem 29.12.2026 vorhanden und auf dem Testrechner geprüft; `bridge.exe` und `editor.exe` liefen zusätzlich im
  Zweitrechner-Test vom 30.12.2026 (Kapitel 6).
- Weitere Bussysteme wie BACnet oder Modbus.
- Automatische Verteilung der Mappings an die Bridges. Seit AP13 bearbeiten die Teams ihre Datei selbst; übernommen
  wird sie weiterhin von Hand in der Bridge (Kapitel 8).

## 8. Mapping-Editor der Teams (AP13)

| Nr. | Einschränkung | Art | Folge | Quelle |
|---|---|---|---|---|
| AP13-1 | Der Editor wirkt nicht direkt auf die laufende Bridge. Eine gespeicherte Änderung gilt erst nach «Mapping-Datei übernehmen …» in der Bridge | Grenze (bewusst, E37) | Das Team entscheidet, wann sich die Anlage ändert; die Zeile «Bridge: …» im Editor zeigt Abweichungen | [team_editor.md](team_editor.md) 7 |
| AP13-2 | Die Teamkopie in der Datenbank der Lehrperson wird nicht automatisch mit der Datei des Teams abgeglichen | Grenze (E37, E4) | Abgleich nur über Export und Import | [dozent.md](dozent.md) 4.10 |
| AP13-3 | Ungültige Zwischenstände lassen sich nicht speichern, nur korrigieren oder verwerfen | Grenze (bewusst) | grössere Umbauten schrittweise speichern | [team_editor.md](team_editor.md) 6 |
| AP13-4 | Einzelinstanz je Team nur auf einem PC; auf einem Netzlaufwerk wird nicht gearbeitet | Grenze (wie AP7.7-OP-4) | ein Editor je Team-PC | [team_editor.md](team_editor.md) 3 |
| AP13-5 | Kein DPI-Bewusstsein (wie die Bridge, E-R-12); Skalierung 125 und 150 % nicht eigens geprüft | Nicht nachgewiesen | 100 % verwenden, falls die Schrift stört | – |
| AP13-6 | Tk-Knöpfe sind für die Windows-Bedienungshilfen (UI Automation) unbenannt. In der Nachprüfung vom 29.12.2026 wurden die wesentlichen Knöpfe, Dialoge und Rückfragen der EXE praktisch mit Maus und Tastatur bedient; nicht bedient wurden «Nach unten», «Paar entfernen», «Abbrechen» im Zuordnungsdialog, der Konfliktdialog und andere DPT als 1.001 (nur Tk-Tests). Die doppelte Rückfrage beim Export auf eine vorhandene Datei (Befund P-1) ist behoben, ebenso der falsche Meldungstext nach «Öffnen …» (Befund P-3); beide sind in der neu gebauten `editor.exe` (Build 15:36 Uhr) geprüft | Teilweise nachgewiesen | – | [AP13](../arbeitspakete/AP13_team_mapping_editor.md) 6a.3 |
| AP13-7 | Mapping-Editor und EXE bis 29.12.2026 nur auf dem Testrechner geprüft. Die Übernahme mit `bridge.exe` ist dort real geprüft (lokaler Broker, zwei Übernahmen, Neustart, MQTT-Befehle), aber **ohne KNX**. Am 30.12.2026 zusätzlich im Zweitrechner-Test (Szenario L) auf einem zweiten Rechner (VM auf separatem Notebook) im privaten WLAN mit KNX Virtual geprüft; realer KNX-Bus, Schulnetz, Internet (Szenario I) und weitere PCs nicht geprüft | Teilweise nachgewiesen | Testplan mit zweitem Rechner: [Testplan_Zwei_Rechner.md](../planung/Testplan_Zwei_Rechner.md) (nicht nachgeführt) | [AP13](../arbeitspakete/AP13_team_mapping_editor.md) 6a.3 und 6e |
| AP13-8 | Bildschirmaufnahmen BA-13 bis BA-15 des Editors noch nicht erstellt | Offen (Freigabe MN-1) | Anleitung zunächst ohne Abbildungen | [bilder/LIESMICH.md](bilder/LIESMICH.md) |

## 9. Statusanzeige der Dozenten-Anwendung (AP14)

Stand 31.12.2026; AP14 ist umgesetzt, geprüft und am 31.12.2026 mit diesen Einschränkungen abgenommen (O-15).

| Nr. | Einschränkung | Art | Folge | Quelle |
|---|---|---|---|---|
| AP14-1 | Der KNX-Verbindungszustand der Bridge wird nicht über MQTT gemeldet. Die Anzeige «Bridge (MQTT-Verbindung)» zeigt nur den Online-Status am Broker | Grenze | KNX-Ausfälle sind in der Statusanzeige nicht erkennbar; die Bridge-Oberfläche zeigt sie (Kapitel 2) | [dozent.md](dozent.md) 7a.4 |
| AP14-2 | Bezeichnungen der Bridge-Werte aus der Teamkopie der Dozenten-Anwendung, nicht aus der massgebenden Datei des Teams (E37) | Grenze | abweichende Topics erscheinen als «nicht im Team-Mapping» | [dozent.md](dozent.md) 7a.5 |
| AP14-3 | Bildschirmleser (UI Automation) sehen von jeder Kachel nur «Team n – Detailansicht öffnen» und die Balkenbereiche, nicht die Werte, Meldungen und LEDs (Ursache: Kachel als Schaltfläche mit eigener Beschriftung) | Akzeptierte Einschränkung (Abnahme 31.12.2026); Verbesserung wäre eigener Nacharbeitsumfang | sehbehinderte Personen können die Kacheln nicht vorlesen lassen | [AP14](../arbeitspakete/AP14_statusanzeige.md) |
| AP14-4 | Bei 10 Teams auf 1600 × 900 Pixeln sind 4 von 10 Kacheln ohne Bildlauf vollständig sichtbar | Grenze (gemessen) | Bildlauf, grösserer Bildschirm oder Vollbild | [AP14](../arbeitspakete/AP14_statusanzeige.md) |
| AP14-5 | Lastmessung nur auf dem Testrechner: 10 Simulatoren, Statusfenster offen, eine Störung aktiv: WebView2 2,1 % eines Kerns, Python-Prozess der Dozenten-Anwendung 1,8 % (Endlauf). Einzelmessung, keine Zusage für andere Rechner | Bei der Abnahme als ausreichend bewertet | – | [AP14](../arbeitspakete/AP14_statusanzeige.md) |
| AP14-6 | `dozent.exe` mit Statusanzeige nur auf dem Testrechner mit Simulatoren und lokalem Broker geprüft; KNX aus der EXE nicht geprüft (O-9). Der KNX-Realtest lief mit der Python-Fassung der Bridge an KNX Virtual. Zweiter Rechner, Skalierung über 100 %, Beamer und zweiter Bildschirm nicht geprüft | Nicht nachgewiesen | vor dem Unterricht ausprobieren | [AP14](../arbeitspakete/AP14_statusanzeige.md) |
| AP14-7 | Ob `restore()`/`show()` ein verdecktes Statusfenster in den Vordergrund holt, ist nicht nachgewiesen (geprüft ist nur, dass kein zweites Fenster entsteht) | Nicht nachgewiesen | Fenster bei Bedarf über die Taskleiste holen | [AP14](../arbeitspakete/AP14_statusanzeige.md) |

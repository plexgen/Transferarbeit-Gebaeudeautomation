# Nachweise AP5.3 – Bildschirmaufnahmen der manuellen GUI-Abnahme

Bildschirmaufnahmen der manuellen GUI-Abnahme des Reiters «MQTT-Monitor» vom 06.12.2026, Schritte M1–M6
([Protokoll AP5.3, Kapitel 10](../../AP5_3_mqtt_monitor.md)). Testumgebung laut Protokoll: lokale
Mosquitto-Testinstanz `127.0.0.1:1883`, Topic-Basen `AP53-Abnahme-A` und (ab M4) `AP53-Abnahme-B`,
Testnachrichten aus einem Hilfsskript; kein echter Simulator, keine Bridge, kein KNX.

Die Dateien wurden am 06.12.2026 unverändert aus dem temporären Arbeitsordner der Abnahme übernommen (nur
umbenannt; keine Bildbearbeitung). Original und Kopie haben denselben SHA-256-Wert.

| Kennung | Datei im Repository | Ursprünglicher Name | Pixel | Inhalt / Prüfsituation | Bezug |
|---|---|---|---|---|---|
| M1 | `AP5.3_M1_monitor_verbunden.png` | `m1.png` | 3456 × 1408 | Monitor nach dem Öffnen automatisch verbunden (Basis A, Client-ID `ga-dz-aa2d2ccc`), eine Nachricht von Team 1 | M1 |
| M2 | `AP5.3_M2_testnachrichten.png` | `m2.png` | 3456 × 1408 | Anzeige nach den sieben Testnachrichten (QoS 0/1/2, Umlaute, leer, binär, ohne Team, retained gesendet). Zusätzlich ist ein separates Fenster von MQTT Explorer (passiver Beobachter des Auftraggebers, Protokoll Kapitel 10.1) über der Dozenten-Anwendung sichtbar und verdeckt einen Teil der Spalte «Payload» | M2 |
| M3 | `AP5.3_M3_pause.png` | `m3_pause.png` | 3456 × 1408 | Anzeige angehalten: 8 Zeilen, Puffer 13, Hinweis «5 neue Nachricht(en) warten», Schaltfläche «Fortsetzen» | M3 |
| M3 | `AP5.3_M3_fortgesetzt.png` | `m3_fortgesetzt.png` | 3456 × 1408 | **byteidentisch mit `AP5.3_M3_pause.png`**: zeigt noch den Pausenzustand (Beobachtung B1 im Protokoll) | M3, B1 |
| M3 | `AP5.3_M3_kontrolle.png` | `m3_kontrolle.png` | 3456 × 1408 | **byteidentisch mit `AP5.3_M3_pause.png`**: zeigt noch den Pausenzustand (Beobachtung B1) | M3, B1 |
| M3 | `AP5.3_M3_kontrolle2.png` | `m3_kontrolle2.png` | 3456 × 1408 | Nach «Fortsetzen»: 13 Zeilen, die 5 wartenden Nachrichten in richtiger Reihenfolge oben, Schaltfläche wieder «Pause» | M3, B1 |
| M4 | `AP5.3_M4_wechsel.png` | `m4_wechsel.png` | 3456 × 1408 | Anzeige nach dem Wechsel der Topic-Basis von A auf B | M4 |
| M4 | `AP5.3_M4_nach_senden.png` | `m4_nach_senden.png` | 3456 × 1408 | Basis B, Client-ID `ga-dz-1b31f04c`: gespeicherte Meldung mit Retained «ja» und zwei Live-Nachrichten; keine Nachricht der Basis A | M4 |
| M5 | `AP5.3_M5_neustart.png` | `m5_neustart.png` | 3456 × 1408 | Nach Schliessen und Neustart der Anwendung: automatisch verbunden, nur die vom Broker gespeicherte Meldung (Retained «ja») und eine Live-Nachricht | M5, B4 |
| M6 | `AP5.3_M6_1723x1035.png` | `m6_1723x1035.png` | 1721 × 1028 | Fenstergrösse gross (gemessen laut Protokoll 1721 × 1028) | M6, B5 |
| M6 | `AP5.3_M6_1024x768.png` | `m6_1024x768.png` | 1024 × 759 | Fenstergrösse klein (gemessen laut Protokoll 1024 × 759) | M6, B5, B6 |

Hinweise:

- Das Protokoll nennt für M3 drei Bilder. Im Arbeitsordner lagen vier Dateien, davon drei byteidentisch. Alle vier
  sind übernommen; inhaltlich verschieden sind nur `AP5.3_M3_pause.png` und `AP5.3_M3_kontrolle2.png`.
- Bei M6 nennen die ursprünglichen Dateinamen andere Zahlen als die Bildgrösse; massgebend sind die gemessenen
  Grössen im Protokoll (Kapitel 10.2, Beobachtung B5).
- Alle Aufnahmen zeigen den Reiter «MQTT-Monitor». Die Reiter «Mappings» und «Simulatoren» sind nur in der Kopfzeile
  sichtbar, nicht geöffnet.

## SHA-256

| Datei | SHA-256 |
|---|---|
| `AP5.3_M1_monitor_verbunden.png` | `a0dd873a1d2a312329af39e7c1f6624c7093c7a4cbabfd87abbf01cf79a38f8d` |
| `AP5.3_M2_testnachrichten.png` | `70b60430711bec05be90099e582f59e3cc754802c24be9fce862a485592b7665` |
| `AP5.3_M3_pause.png` | `dd41b595b3cffece25b59205a7f0d99a4291e02f6cb07534c6f46d6a7374d453` |
| `AP5.3_M3_fortgesetzt.png` | `dd41b595b3cffece25b59205a7f0d99a4291e02f6cb07534c6f46d6a7374d453` |
| `AP5.3_M3_kontrolle.png` | `dd41b595b3cffece25b59205a7f0d99a4291e02f6cb07534c6f46d6a7374d453` |
| `AP5.3_M3_kontrolle2.png` | `4c06e500c9ea417365ce2e2b1943b2410b765a5f9369cd6886bc3c54674c5761` |
| `AP5.3_M4_wechsel.png` | `0f37d66e4cd0add2249971b2b6691cdbd07305e60714e99d924be2dc0e635dba` |
| `AP5.3_M4_nach_senden.png` | `b477620d967f3b06db68400ca002fde31a6c9982393c1f01fc43bb3d182e519c` |
| `AP5.3_M5_neustart.png` | `d9fcfb90433a8b85cf6a49e9a026271affe06cfa43cdcf4b003886cedd360528` |
| `AP5.3_M6_1723x1035.png` | `000a0dbcc5488cc72ddb003675dd26bfca6ff82237ae44332cfc4282cadc1652` |
| `AP5.3_M6_1024x768.png` | `eb9c9390385f1efb9a190f399c913dbad5766e5d1e1d36612f39f6afa90a8294` |

## Abdeckung für die Bedienungsanleitung

| Benötigte Ansicht | Abgedeckt durch diese Aufnahmen |
|---|---|
| Hauptansicht mit drei Reitern | teilweise: drei Reiter sichtbar, aber «MQTT-Monitor» aktiv, nicht «Mappings» |
| Reiter «Mappings» aktiv | nein |
| Zuweisen einer Vorlage an Teams | nein |
| Import einer Teamkopie | nein |
| Bearbeiten einer Zuordnung | nein |

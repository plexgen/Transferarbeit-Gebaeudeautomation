# Nachweise AP8 – Bildschirmaufnahmen des Realtests R1–R11

Bildschirmaufnahmen des Realtests zum Reiter «Zustände» vom 07.12.2026, Schritte R1–R10
([Protokoll AP8, Kapitel 6](../../AP8_aktorzustaende.md)). Testumgebung laut Protokoll: lokale
Mosquitto-Testinstanz `127.0.0.1:1883` ohne Persistenz, Topic-Basis `B-TGA-23-T-a`, eine Bridge für Team 1
(Mapping «Mehrteamtest V3 Team 1», Büro Status `0/0/2`, DPT 1.001), KNX Virtual mit dem ETS-Testprojekt, echte
Dozenten-Anwendung mit eigener Test-Datenbank. Die Schaltungen in KNX Virtual hat der Auftraggeber ausgeführt.

Die Aufnahmen zeigen nur das Fenster der Dozenten-Anwendung (Fensteraufnahme, 2582 × 1550 Pixel, Bildschirm mit
Skalierung). Sie wurden am 07.12.2026 unverändert aus dem temporären Arbeitsordner des Realtests (Lauf 5)
übernommen, nur mit dem Präfix `AP8_` umbenannt; keine Bildbearbeitung. Original und Kopie haben denselben
SHA-256-Wert.

| Kennung | Datei im Repository | Inhalt / Prüfsituation |
|---|---|---|
| R1 | `AP8_R1_ohne_bridge.png` | Reiter «Zustände», Team 1, Bridge nicht gestartet: Bridge «unbekannt – noch keine Meldung der Bridge», Büro Status «kein Wert» |
| R2 | `AP8_R2_bridge_online.png` | Bridge gestartet: «online (live, empfangen 20:44:42)»; Auswahl «Team 1 · Bridge online» |
| R3 | `AP8_R3_erste_schaltung.png` | Erste Schaltung in KNX Virtual: Wert `ON`, Quelle «live», kein Hinweis (bestätigt) |
| R3 | `AP8_R3_zweite_schaltung.png` | Zweite Schaltung: Wert `OFF`, Quelle «live», bestätigt |
| R4 | `AP8_R4_nach_neustart.png` | Anwendung neu gestartet, Bridge läuft weiter: Bridge «online (gespeicherte Meldung)»; Wert `OFF`, Quelle «gespeicherte Meldung», Hinweis «seit Bridge-Start nicht bestätigt» |
| R4 | `AP8_R4_nach_schaltung.png` | Nach erneuter Schaltung: Wert `ON`, Quelle «live», bestätigt |
| R5 | `AP8_R5_ohne_broker.png` | Broker beendet: Monitor «unterbrochen – Wiederverbindung läuft», Hinweis «Keine Verbindung zum Broker – die Anzeige ist nicht aktuell.»; Wert sichtbar mit «keine Verbindung zum Broker – letzter bekannter Wert» |
| R5 | `AP8_R5_nach_wiederverbindung.png` | Broker neu gestartet (ohne Persistenz), Monitor wieder verbunden: Büro «kein Wert»; Bridge «online (gespeicherte Meldung)» (Beobachtung B2 im Protokoll) |
| R5 | `AP8_R5_nach_schaltung.png` | Nach der nächsten Schaltung: Wert `OFF`, Quelle «live», bestätigt |
| R6 | `AP8_R6_bridge_offline.png` | Bridge beendet: «offline (live)»; Wert mit «veraltet – Bridge nicht online»; Auswahl «Team 1 · Bridge offline» |
| R7 | `AP8_R7_bridge_neu_gestartet.png` | Bridge wieder gestartet: «online (live)»; bestehender Wert «seit Bridge-Start nicht bestätigt» |
| R7 | `AP8_R7_nach_schaltung.png` | Nach neuer Schaltung: Wert `ON`, Quelle «live», bestätigt |
| R8 | `AP8_R8_leere_meldung.png` | Leere retained Meldung auf das Büro-Status-Topic: «kein Wert», Hinweis «1 leere Meldung(en) empfangen …», Auswahl «Team 1 · Bridge online · Hinweise» |
| R9 | `AP8_R9_team1.png` | Team 1 nach der Testnachricht für Team 2: kein Abschnitt «Nicht im Team-Mapping» |
| R9 | `AP8_R9_team2.png` | Team 2: Abschnitt «Nicht im Team-Mapping (1)» mit `Test/AP8/Fremdtopic`, Wert `42`, Grund «kein Team-Mapping» |
| R10 | `AP8_R10_mqtt_monitor.png` | Reiter «MQTT-Monitor» parallel: alle Nachrichten des Realtests einschliesslich der leeren Meldung «(leer)» und der Testnachricht für Team 2; 1 Wiederverbindung, 1 Unterbrechung |

Hinweise:

- R11 (Aufräumen) hat keine Aufnahme; die Ergebnisse stehen im Protokoll.
- Bei `AP8_R9_team2.png` schlug der erste Versuch der automatischen Teamwahl fehl (Beobachtung B4 im Protokoll).
  Die Aufnahme dieses ersten Versuchs wurde durch die Aufnahme nach der Wiederholung unter demselben Namen ersetzt;
  übernommen ist nur die zweite.
- Das Fenster ist in einigen Aufnahmen nicht im Vordergrund (graue Titelleiste); der Inhalt ist davon nicht
  betroffen.

## SHA-256

| Datei | SHA-256 |
|---|---|
| `AP8_R1_ohne_bridge.png` | `fb2155881328a33b2db5b131b675c1566bb8e4b08223f7b970a58aa470a4fa36` |
| `AP8_R2_bridge_online.png` | `805d0f8fed4d8c7d2a8644d0aef635a9c0fd558d2924e17cabc5b4d242968476` |
| `AP8_R3_erste_schaltung.png` | `dff0d43554dd5acfcd3c0fc8f114a56d4a453bb337b050b68472e4a089769a02` |
| `AP8_R3_zweite_schaltung.png` | `2291dbc65752d508ff5d56e77594a4b5debb2082a124b7d6ef0ca07e42e6b199` |
| `AP8_R4_nach_neustart.png` | `09be1515aad5797c26a5350866df91805ac66358b3774d5977d5db9543646761` |
| `AP8_R4_nach_schaltung.png` | `929ecfb2d5c51932badedd77f2ca452c59f018a835abfbb5a2d5f64eba6ad50f` |
| `AP8_R5_ohne_broker.png` | `8c1ff003f0e0b2f070b7c366b52dbfa2670ef3bfa963eaaa355187bcd06d5fdf` |
| `AP8_R5_nach_wiederverbindung.png` | `6f5e70a10b244e17b0d633e17d5b1b8d0076b28f2459b6f2ef4c382337256edb` |
| `AP8_R5_nach_schaltung.png` | `6bb74d229d687b72f756c70f39b97ed86d7abd7cf1e12d10fbacec8311b409e3` |
| `AP8_R6_bridge_offline.png` | `cf2c9af2490f16785232017ee837413f7c18302d28f0554d82e827549584d9bf` |
| `AP8_R7_bridge_neu_gestartet.png` | `adc03578d06dc1b3b4cac4f736633174b7ce3960b4fb684ed883a36441262406` |
| `AP8_R7_nach_schaltung.png` | `b1736feb7d956bd86a8e6300d4dc85a2451d6b03dcb5fdf46998d00e0d99101b` |
| `AP8_R8_leere_meldung.png` | `6a37509f4c7164fae905e91abe7a734064f07ff6223db786ff8237d76783b450` |
| `AP8_R9_team1.png` | `48daeb7450f48b468219f9d490c71f7ac84cc8c3ec0a5a726c28d6b3aaf5e89b` |
| `AP8_R9_team2.png` | `667222488d553f1dcb9501e9aff6ca08b3d5bb4867f5848cf41086c6085ee514` |
| `AP8_R10_mqtt_monitor.png` | `5cebea62f723a597751154c6d36ef405807fb99ae06e1b1caf7923f9d5b85c61` |

## Abdeckung für die Bedienungsanleitung

| Benötigte Ansicht | Abgedeckt durch diese Aufnahmen |
|---|---|
| Reiter «Zustände» mit bestätigtem Wert | ja (`AP8_R3_erste_schaltung.png`) |
| Kennzeichnung gespeicherter, veralteter und nicht bestätigter Werte | ja (R4, R5, R6, R7) |
| Abschnitt «Nicht im Team-Mapping» | ja (`AP8_R9_team2.png`) |
| Kleinste Fenstergrösse 1024 × 700 | nein (nur im GUI-Selbsttest GZ6 gemessen) |

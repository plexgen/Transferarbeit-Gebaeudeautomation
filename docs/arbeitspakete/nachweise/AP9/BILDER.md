# Nachweise AP9 – Bildschirmaufnahmen des Gesamttests

Aufnahmen der Dozenten-Anwendung aus den Läufen 1 und 4–7 vom 08.12.2026
([Protokoll AP9](../../AP9_gesamttest.md)).

Testumgebung laut Protokoll:
- lokale Mosquitto-Testinstanz `127.0.0.1:1883` ohne Persistenz;
- Topic-Basis `B-TGA-23-T-a`;
- drei getrennte Bridge-Prozesse (Teams 1–3) und 10 Simulatoren;
- echte Dozenten-Anwendung mit eigener Test-Datenbank;
- in den Läufen 5–7 KNX Virtual mit dem ETS-Testprojekt, zu jedem Zeitpunkt mit höchstens **einem** Tunnel.

Bedient wurde die Anwendung ausschliesslich vom Testwerkzeug über UI Automation. Manuelle Handlungen gab es keine.

Zu den Aufnahmen:
- Sie zeigen nur das Fenster der Dozenten-Anwendung (Fensteraufnahme, 2582 × 1550 Pixel, Bildschirm mit
  Skalierung).
- Sie stammen unverändert aus dem temporären Arbeitsordner, keine Bildbearbeitung.
- Die SHA-256-Werte stimmen mit den Werten überein, die das Werkzeug bei der Aufnahme in `ablauf.jsonl` geschrieben
  hat (Ereignis `foto`).
- Uhrzeiten in den Bildern sind Ortszeit des Testrechners.

| Lauf / Schritt | Datei (`bilder/`) | Inhalt / Prüfsituation | SHA-256 |
|---|---|---|---|
| 1 (AP9-1) | `AP9_1_trocken_team1.png` | Trockenlauf, Reiter «Zustände», Team 1: «online (gespeicherte Meldung)», weil die Anwendung nach den Bridges gestartet wurde; Büro Status «kein Wert» (kein KNX) | `c134f14f2ff58c588400c8653e7dfb337f7c971861dd612ecc7e32461cedbab3` |
| 4 (G-0) | `AP9_3_simulatoren_laufen.png` | Reiter «Simulatoren» direkt nach dem Start aller 10: Zustand «startet …», Laufzeit 0–19 s. Zu diesem Zeitpunkt waren laut Broker bereits alle 10 `online` (Beobachtung OA-3, Protokoll Kapitel 8) | `08aeb3abe1687badbed45fc68bc0a5fe4399452d02ff3891d9d8f3af4a5022ce` |
| 4 (V-AP9-4) | `AP9_3_zustaende_team1.png` | Team 1: «Bridge online (live)», Mapping V3 Team 1, Büro Status «kein Wert» | `2f0cfecf8a96fa5a7156daf0b1a117c3fab5dbcf79d676f4bd7e3f300ae71fb0` |
| 4 (V-AP9-4) | `AP9_3_zustaende_team2.png` | Team 2: «Bridge online», Mapping V3 Team 2, Büro- und Flurrückmeldung ohne Wert | `110b2a46ee6d4041df63d126b6f10ad46153eaef96d3b20a6e36cc1f69caba34` |
| 4 (V-AP9-4) | `AP9_3_zustaende_team3.png` | Team 3: «Bridge online (live)», Mapping «Kopie Mehrteamtest V3 Team 1 für Team 3 (AP9)», «kein Wert» | `e3fb7e022d2be0436c9d8e683adca4ebb2f533c0c10d187ab3e054a8051efa57` |
| 4 (V-AP9-4) | `AP9_3_zustaende_team4.png` | Team 4 ohne Bridge: «unbekannt – noch keine Meldung der Bridge», «kein Team-Mapping» | `28a5d659a27ad3554c4ae2c30a56ce1fba4ad052ba9161290d379404a5628b2a` |
| 4 (V-AP9-5a') | `AP9_4_bridge2_gestoppt_team2.png` | Nach regulärem Stopp von Bridge 2: «offline (live, empfangen 20:41:58)», Auswahl «Team 2 · Bridge offline» | `7645c9b266214a69c1e8f3595478773f61fc52912cd7e49c5842454187a4320e` |
| 4 (V-AP9-7) | `AP9_4_nach_brokerneustart_team1.png` | Nach Broker-Neustart: Monitor «verbunden», Bridge 1 «online (gespeicherte Meldung, empfangen 20:42:25)» | `b4df2d5b09348058e6d3bbeb1c18490588d10cb6404ea2b029cae08f8261aefb` |
| 4 (G-9) | `AP9_3_simulatoren_gestoppt.png` | Nach «Alle stoppen»: alle 10 «gestoppt», Meldung «Gestoppt (Exit-Code 0).» | `667bc9b1337df3105fd9a2513ee378209ab07a9ed9f958abef3c1033db7343e9` |
| 5 Phase A | `AP9_5_phaseA_team1.png` | Team 1 mit Tunnel: Büro Status `ON`, «live» (20:43:55), bestätigt (kein Hinweis) | `61ad09067b3f7c92eb8abcd892db72fbe756408c29801a0edaf383054a052cff` |
| 5 Phase A | `AP9_5_phaseA_team2.png` | Team 2 ohne Tunnel: Bürolicht Rückmeldung `0/0/2` und Flurlicht Rückmeldung «kein Wert», obwohl Team 1 auf derselben Gruppenadresse `0/0/2` einen Wert hat | `3e0ada4eea5333bcb1c68855d503587619ff09535cfd76309bab2daa55cc81f4` |
| 5 Phase B | `AP9_5_phaseB_team1.png` | Team 1 nach W6 (Bridge ohne Tunnel neu gestartet): Wert `ON` aus Phase A, Hinweis «seit Bridge-Start nicht bestätigt» | `2c4f75cb6b881769558541e756bb7dc7bfeac5e12192459a72ae833a2707e987` |
| 5 Phase B | `AP9_5_phaseB_team2.png` | Team 2 mit Tunnel: Büro `OFF` (20:44:31) und Flur `OFF` (20:44:34), «live», bestätigt | `04feea18518e5e904e3f0e8057bb46f2f64f5f826a28c4953a92330d5e5e7cf9` |
| 5 nach W8 | `AP9_5_nachW8_team1.png` | Team 1: unverändert `ON` mit «seit Bridge-Start nicht bestätigt». Die Lampe war real bereits `OFF` (Phase B, gleiche GA in KNX Virtual): die Kennzeichnung ist hier nötig und korrekt | `aeb45fcaa2213a4124230c3edf9cea606647779edef517f055fef25f6c4b3923` |
| 5 nach W8 | `AP9_5_nachW8_team2.png` | Team 2 nach regulärem Stopp von Bridge 2: «offline (live)», Werte mit «veraltet – Bridge nicht online» | `e71f87d4ed9c08e11a472438efce72b1668401c5e880e98cffb2f69014cd24f8` |
| 6 (N-4) | `AP9_5_nach_brokerneustart_team1.png` | Nach Broker-Neustart, Bridge 1 mit Tunnel: Bridge «online (gespeicherte Meldung, 20:59:40)»; Büro Status `OFF`, «live» (20:59:53), bestätigt | `67652401b9265843d1adc5a857eb6588826a38e63c8d1a4bac99ddc6bd1f5704` |
| 7 (M-1) | `AP9_5_abweichung_team1.png` | Team 1 (ohne Tunnel): Büro Status «kein Wert», kein Abschnitt «Nicht im Team-Mapping» | `c8b47ddc77421457162756490c3f96397f6dfa09ad79f21b2b23db8737ac55e2` |
| 7 (M-1) | `AP9_5_abweichung_team2.png` | Team 2 mit Tunnel, Dozenten-Mapping ohne Flurlicht: Bürolicht Rückmeldung `OFF` live; Abschnitt «Nicht im Team-Mapping (1)» mit `Licht/Flur/SCHALTEN`, `OFF`, «live», Grund «nicht im Team-Mapping» | `6ac8179a933e62d79422cef454b2172a6334a74586b4c650b58cc39d0e9065ca` |
| 7 (M-1) | `AP9_5_abweichung_team3.png` | Team 3 (ohne Tunnel): Büro Status «kein Wert», kein Abschnitt «Nicht im Team-Mapping» | `ba6a08995f28ddd6fd92e00519a7f6c43f9ce1625265bdc27a818964cf55aaea` |

# AP7.6 – Testprofil und reale KNX-MQTT-Integration (AP7.6a bis AP7.6e3, reale Funktionsprüfungen): Protokoll

| | |
|---|---|
| **Arbeitspaket** | AP7 KNX-MQTT-Bridge, Schritt 7.6 (Testprofil und Regression, Detailkonzept AP7.0c, Kapitel 12) |
| **Status** | **AP7.6 FACHLICH ABGESCHLOSSEN – MIT DOKUMENTIERTER REGRESSIONSEINSCHRÄNKUNG** (04.12.2026, Kapitel 25); Versionierung **vollständig abgeschlossen** (Nachtrag 05.12.2026): dieses Protokoll und das Entscheidungsprotokoll mit Commit `cb36f06` (04.12.2026) versioniert und veröffentlicht; die übrigen sechs AP7.6-Dateien mit Commit `07c2743` (Nachzug) und die AP7.7-0-Nachführungen mit Commit `8091a54` versioniert und am 05.12.2026 auf `origin/main` veröffentlicht (Kapitel 10). Verlauf: AP7.6a–AP7.6d durchgeführt und hier dokumentiert; AP7.6e1 (Planung der Fehler- und Wiederanlauftests) durchgeführt, Kapitel 7; AP7.6e2 und AP7.6e3 (E3-1 bis E3-3) durchgeführt, Kapitel 7.8; E3-4 bewusst nicht durchgeführt; AP7.6e4 durch Entscheid des Benutzers vom 04.12.2026 **erlassen, nicht durchgeführt** (Kapitel 24); AP7.6f fachlich abgeschlossen, Versionierung vollständig abgeschlossen (Kapitel 10, 25). Reale Funktionsprüfungen: R1 und R3a **bestanden** (Kapitel 17), R3c **nicht bestanden** (Kapitel 16); Variante A (passive Rückmeldung 0/0/7) **bestanden** (Kapitel 18.4); R2, R4-A und R4-B **bestanden** (Kapitel 19); R5-A und R5-B **bestanden**, erster R5-A-Versuch vor dem Senden abgebrochen, Lesefix des Werkzeugs (Kapitel 20); K17 erfüllt im definierten Umfang, Messdaten archiviert (Kapitel 21); R3d (Dimmen DOWN mit STOP): erster Versuch **nicht auswertbar**, zweiter Versuch **erfolgreich**, K5 erfüllt (Kapitel 22); Fahr-/STOP-Folgen R4_FS (Rollladen) und R5_FS (Jalousie) technisch erfolgreich und vom Benutzer visuell bestätigt, K7, K10 und K13 erfüllt (Kapitel 23); K15 erfüllt mit ausdrücklichem Verzicht auf AP7.6e4, K20 durch Nachführung des Entscheidungsprotokolls erfüllt (Kapitel 24). Abnahmekriterien am 01.12.2026 verbindlich festgelegt (Kapitel 11): alle Kriterien erfüllt, erfüllt im definierten Umfang, offline belegt oder als nicht prüfbar ausgewiesen; K15 mit einer ausdrücklich dokumentierten Abweichung vom geplanten Testumfang; K18 erfüllt mit dokumentierter Regressionseinschränkung (Kapitel 8). Versionierungsstand: Kapitel 10 |
| **Datum** | 30.11.2026 (AP7.6a–d); 01.12.2026 (AP7.6e1–e3, R1, R3a, R3c, Variante A, R2); 02.12.2026 (R4-A, R4-B, R5-A, R5-B, Lesefix); 03.12.2026 (K17-Auswertung, Archiv der Messdaten, R3d mit zwei realen Versuchen, R4_FS, R5_FS); 04.12.2026 (Dokumentation R4_FS/R5_FS, Entscheid zu K15, Nachführung Entscheidungsprotokoll, Abschlussprüfung mit Regression, fachlicher Abschluss) |
| **Ausgangsstand** | `main` = `origin/main` = `8ce8ef8dbaa6e35da0d4ddf67e73eb41617fce7b` (Abschluss AP7.5) |
| **Grundlage** | [AP7_0c_detailkonzept.md](AP7_0c_detailkonzept.md) (Kapitel 8.1, 10, 12); [Entscheidungsprotokoll](../architektur/entscheidungsprotokoll.md) E15, E16, E20, E27, F7, P1/K4, P6; [config/test/LIESMICH.md](../../config/test/LIESMICH.md); [tests/LIESMICH.md](../../tests/LIESMICH.md) |

Keine Zugangsdaten und keine privaten Netzwerkangaben in diesem Dokument. Alle Prüfungen liefen auf dem
Entwicklungs-PC mit KNX Virtual und – wo angegeben – einem lokalen Mosquitto auf `127.0.0.1`.

**Kennzeichnung der Nachweise**

| Marke | Bedeutung |
|---|---|
| **[Code]** | durch versionierte Dateien belegt; bis zum Nachzug mit Commit `07c2743` (05.12.2026, auf `origin/main` veröffentlicht) lagen sie nur im Arbeitsbaum (Kapitel 10) |
| **[Bericht]** | berichtetes Ergebnis aus dem Gesprächsverlauf vom 30.11. und 01.12.2026; Rohprotokolle liegen nur im flüchtigen Arbeitsordner (Scratchpad), nicht im Repository |
| **[Benutzer]** | Angabe oder Sichtkontrolle des Benutzers |
| **[Ableitung]** | Schlussfolgerung aus belegten Daten, nicht direkt gemessen |

## 1. Ziel und Abgrenzung

Ziel von AP7.6: die Kette MQTT ↔ Bridge ↔ KNX Virtual für **ein Team (Team 3)** mit dem Testprofil der
Original-Funktionen nachweisen.

**Ausserhalb von AP7.6:** mehrere Teams gleichzeitig (AP7.7); Simulator ↔ Bridge und Gesamttest (AP9);
Raspberry Pi 5; Änderungen am ETS-Projekt (F7); Startabfrage (V-4); neue DPT oder GUI-Funktionen; Behebung
bekannter technischer Schulden ohne eigene Freigabe.

## 2. Teilpakete und Stand

| Teilpaket | Inhalt | Stand |
|---|---|---|
| AP7.6a | Telegrammverhalten von KNX Virtual beobachten (ohne Senden) | durchgeführt (Kapitel 3) |
| AP7.6b | Testprofil und Beispiel-`bridge.json`, Offline-Referenzvergleich | durchgeführt (Kapitel 4) |
| AP7.6c | Offline-Kettentest mit dem Testprofil | durchgeführt (Kapitel 5) |
| AP7.6d | reale Kette: lokaler MQTT-Verbindungstest, erster echter Büro-Befehl, direkte KNX-Beobachtung | Büro-Kette nachgewiesen (Kapitel 6); übrige Funktionen nicht real geprüft |
| AP7.6e | Fehler und Wiederanlauf an der realen Kette | e1 Planung (Kapitel 7); e2 MQTT-Unterbruch und e3 E3-1 bis E3-3 KNX-Unterbruch durchgeführt (Kapitel 7.8); E3-4 bewusst nicht durchgeführt; e4 durch Entscheid des Benutzers **erlassen, nicht durchgeführt** (Kapitel 24) |
| Reale Funktionsprüfungen | Testmatrix R1–R5 (Kapitel 14) mit gruppenbezogenem Sendewächter | R1 und R3a bestanden (Kapitel 17); R3c nicht bestanden (Kapitel 16); R2, R4-A (Rollladen AUF) und R4-B (Rollladen AB) bestanden (Kapitel 19); R5-A (Jalousie AUF) und R5-B (Jalousie AB) bestanden (Kapitel 20); R3d (Dimmen DOWN:5 mit STOP) erster Versuch nicht auswertbar, zweiter Versuch erfolgreich (Kapitel 22); Fahr-/STOP-Folgen R4_FS (Rollladen) und R5_FS (Jalousie) technisch erfolgreich und visuell bestätigt (Kapitel 23); R3b nicht freigegeben und nicht durchgeführt; Variante A (passiv) bestanden (Kapitel 18.4) |
| AP7.6f | Abschluss, Dokumentation, Versionierung | **fachlich abgeschlossen mit dokumentierter Regressionseinschränkung** (04.12.2026, Kapitel 25); Versionierung **vollständig abgeschlossen** (`cb36f06`, Nachzug `07c2743`, Nachführung `8091a54`; am 05.12.2026 auf `origin/main` veröffentlicht, Kapitel 10); Regression und Dokumentationsprüfung am 01.12.2026 (Abschlussbericht AP7.6f) und Abschlussprüfung mit Regression am 04.12.2026 (Kapitel 8) durchgeführt; Abnahmekriterien und Restarbeiten: Kapitel 11–15; Nachführung des Entscheidungsprotokolls (K20) am 04.12.2026 durchgeführt (Kapitel 24.3) |

## 3. AP7.6a – Verhalten von KNX Virtual [Bericht]

Echte Bridge-GUI (Team 3, ohne Zuordnungen, MQTT auf einen geschlossenen lokalen Port gerichtet) als
Beobachter; Bedienung von KNX Virtual durch den Benutzer; **0 ausgehende Telegramme**; SHA-256 des
ETS-Projekts vorher und nachher `f24b546c…` (unverändert). 35 Telegramme, alle `write`.

| Befund | Inhalt |
|---|---|
| Teilnehmer | `1.1.1` Taster, `1.1.2` Schaltaktor (Büro, Flur), `1.1.3` Dimmaktor; von Rollladen/Jalousie kein Telegramm |
| 0/0/2, 0/0/4 | senden bei jeder Änderung selbständig, etwa 62 ms nach dem Befehl, auch beim Hauptschalter |
| 0/0/5 | Hauptschalter schaltet Büro, Flur und Dimmer; auf dem Bus nur die Status-GA 0/0/2, 0/0/4, 0/0/7 |
| 0/0/6 | nur AUS beobachtet; zur Zeit der EIN-Bedienung Dimmtelegramme auf 0/0/8 – **offene Beobachtung** |
| 0/0/7 | 5.001 beim Schalten und am Ende eines Dimmvorgangs |
| 0/0/8 | Taster: Schritt 5 mit anschliessendem Stopp (`8` nach heller, `0` nach dunkler) |
| 0/0/11, 0/0/14 | **keine Positionsrückmeldung**, obwohl sich Rollladen und Jalousie sichtbar bewegten [Benutzer] |

Einzelheiten und Folgen für das Profil: [config/test/LIESMICH.md](../../config/test/LIESMICH.md), Abschnitt
«Einschränkungen aus der Beobachtung AP7.6a».

## 4. AP7.6b – Testprofil und Beispielkonfiguration [Code]

| Datei | Inhalt |
|---|---|
| `config/test/testprofil_original_bridge.json` | 15 Zuordnungen der Original-Bridge, Format 1, `art` `team`, Team 3; 14 aktiv, 0/0/15 inaktiv (F7) |
| `config/test/beispiel_bridge.json` | Team 3, Basis `B-TGA-23-T-a`, Broker und KNX lokal (`127.0.0.1`), `startabfrage` false |
| `tests/bridge/test_testprofil.py` | 18 Offline-Tests: Abgleich mit Original-Bridge (AST) und ETS-Projekt (ZIP im Speicher), Import, Validierung, Übernahme, E16, inaktive Zuordnung, Beispielkonfiguration |

`art` gehört zur Mapping-Datei; `bridge.json` lehnt unbekannte Felder ab. Zuordnungstabelle und Abweichungen
vom Original: [config/test/LIESMICH.md](../../config/test/LIESMICH.md).

## 5. AP7.6c – Offline-Kettentest [Code] [Bericht]

`tests/bridge/test_testprofil_kette.py`, 13 Tests: echte Bridge (xknx 3.20.0 echt) mit Testprofil und
Beispielkonfiguration; KNX/IP-Schnittstelle und Paho-Client lokal nachgebildet (P-7.4e-11). Abgedeckt: alle 9
sendenden Zuordnungen (26 gültige Befehle, je genau ein Telegramm mit erwartetem Rohwert), 11 ungültige Werte
und fremde Topics ohne Telegramm, alle 5 meldenden Zuordnungen (QoS 1, retained), T-P1-3 mit dem Büro-Paar,
Telegramme auf allen 15 GA ohne KnxBefehl, 0/0/15 vollständig ausgeschlossen. Gegenprobe mit vier veränderten
Profilkopien: alle erkannt.

**Rohwerte aus `common.dpt`:**

| DPT | MQTT → Rohwert |
|---|---|
| 3.007 | `UP` 11, `DOWN` 3, `UP:1` 9, `UP:5` 13, `UP:7` 15, `DOWN:1` 1, `DOWN:5` 5, `DOWN:7` 7, **`STOP` 0** |
| 1.007 (E16) | `STEP_UP` 0, `STEP_DOWN` 1, `STOP` 1; zusätzlich `INCREASE` 1 / `DECREASE` 0; `step_up` abgelehnt |

**Auffälligkeiten (dokumentiert, nicht geändert, Entscheid ausstehend):** (1) 3.007 `STOP` sendet `0`, die
Original-Bridge `8`; beides ist ein KNX-Stopp (Schrittcode 0). (2) 1.007 nimmt zusätzlich `INCREASE`/`DECREASE`
an (Standardwerte ausserhalb der Übersetzung). (3) 1.007-Übersetzung ist schreibweisenabhängig (`step_up`
abgelehnt, im Original angenommen). (4) Der bereits versionierte Online-Test
`tests/integration_mqtt/online_test_mosquitto_org.py` (AP7.5f4) importiert Hilfen aus `test_mosquitto.py` und
widerspricht damit P-7.4e-11.

## 6. AP7.6d – Reale Kette (Büro)

### 6.1 Teil 1: Lokaler MQTT-Verbindungstest [Bericht]

- Eigene Mosquitto-Instanz (2.1.4, nicht der Windows-Dienst): `listener 1883 127.0.0.1`, anonym,
  `persistence false`; laut `netstat` nur auf `127.0.0.1:1883` lauschend.
- Echte Bridge (Lebenszyklus, Engine, Sendewerk, Vermittler, MQTT-Kanal mit echtem Paho) mit
  `beispiel_bridge.json` und dem Testprofil; Start über ein Skript im Scratchpad.
- **KNX-Sperre:** Schnittstelle verweigert jeden Verbindungsaufbau und jeden Sendeaufruf; 4 abgewiesene
  Verbindungsversuche, **0 Sendeversuche**.
- MQTT-Verbindung nach 0,06 s, nach 15 s stabil (`verbunden` 1, `getrennt` 0).
- Laut Broker-Log genau **9** SUBSCRIBE der Bridge, alle **QoS 1**, nur die `…/set`-Topics der sendenden
  Zuordnungen unter `B-TGA-23-T-a/team3/`; kein `/status`, kein `LAMELLEN_WINKEL` (0/0/15), kein fremdes Team,
  keine fremde Basis, keine Platzhalter, kein UNSUBSCRIBE.
- Eine nicht retained Testnachricht `ON` auf das Büro-Set-Topic: empfangen, Engine-Befehl erzeugt, vom Sendewerk
  abgelehnt (`abgelehnt_getrennt` 1, `ausgefuehrt` 0) – kein Telegramm.

### 6.2 Teil 2: Erster echter Büro-EIN-Befehl [Bericht]

Lokaler Mosquitto wie 6.1, Bridge mit echtem xknx zu KNX Virtual (`127.0.0.1:3671`). Ein Sendewächter im
Testskript (Laufzeitersatz von `knx_kanal.sende_telegramm`, Produktivcode unverändert) liess genau ein Telegramm
an 0/0/1 mit Rohwert 1 zu. Vor dem Senden: keine retained `…/set`-Befehle; Büro AUS [Benutzer].

| Zeit | Ereignis |
|---|---|
| 20:37:58.921 | Bridge «KNX verbunden.» |
| 20:37:58.942 | Bridge «MQTT verbunden.», 9 Abos |
| 20:38:26.444 | Sendewächter: genau 1 Sendeversuch **0/0/1, `GroupValueWrite`, Rohwert 1** (DPT 1.001), freigegeben |
| 20:38:26.445 | MQTT `ON` auf `B-TGA-23-T-a/team3/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/set` (QoS 1, nicht retained), genau einmal |
| 20:38:26.536 | Bridge veröffentlicht `ON` auf `…/Buero/EIN_AUS/status`, **QoS 1, retained** (Broker-Log `q1, r1`) – rund 91 ms nach dem Befehl |

- Sendewerk: `eingegangen` 1, `angenommen` 1, **`ausgefuehrt` 1**, **`sendefehler` 0**.
- **[Ableitung]** KNX Virtual hat das Telegramm auf Tunnel-Ebene bestätigt: Das Senden kehrt erst nach
  L_DATA_CON zurück; sonst wäre ein `sendefehler` gezählt worden.
- **[Ableitung]** Die Statusmeldung stammt von GA 0/0/2: Im Testprofil veröffentlicht nur «Büro Status»
  (0/0/2) auf dieses Topic. Das Rohtelegramm auf 0/0/2 wurde in diesem Lauf **nicht** aufgezeichnet (6.3).
- Sichtkontrolle: Büro-Licht danach EIN [Benutzer].
- Keine weiteren Sendeversuche, keine weitere Statusmeldung bis zum Ende des Laufs.

### 6.3 Fehler im Beobachtungsskript und Korrektur [Bericht]

Das Beobachtungsskript von Teil 2 (`a76d2/lauf.py`, Scratchpad) brach beim ersten Monitoreintrag mit `TypeError`
ab: Die Hilfsfunktion `schreiben(art, **daten)` erhielt das Monitorfeld `art` zusätzlich als Schlüsselwort. Der
`finally`-Block beendete die Bridge etwa 0,2 s nach dem Senden kontrolliert; die Monitoraufzeichnung (u. a.
Rohtelegramm 0/0/2) fehlt deshalb. Es wurde nichts erneut gesendet; die Logs von `a76d2` blieben unverändert.

Korrektur in `a76d3/lauf.py` (Scratchpad, kein Projektcode):

- `schreiben(typ, /, **daten)` – `typ` nur positional, Datenfelder dürfen beliebig heissen;
- Monitorfelder (`MonitorEintrag`) vollständig in einem eigenen Objekt `monitor`;
- zusätzlicher, nur lesender xknx-Rückruf (`telegram_queue`) für Quelle, Ziel-GA, Richtung, APCI-Klasse und
  Rohwert je Telegramm;
- kein MQTT-Sendeweg, KNX-Sendesperre für jeden Versuch;
- Offline-Selbsttest vor dem Start: **42 Proben** (alle Monitorarten nachgebildet, die 35 Telegramme aus
  AP7.6a), **0 Abweichungen**.

### 6.4 Direkte KNX-Beobachtung der Büro-Rückmeldung [Bericht]

Live-Beobachtung mit lokalem Mosquitto und KNX Virtual, Bedienung der Büro-Taste in KNX Virtual durch den
Benutzer; **0 MQTT-Schaltbefehle** (Broker-Log: 0 PUBLISH auf `…/set`), **0 KNX-Sendeversuche** (Sendesperre 0,
Sendewerk 0, `befehle_erzeugt` 0).

| Zeit | Quelle | Ziel-GA | APCI | Rohwert | DPT (Profil) | MQTT-Status der Bridge |
|---|---|---|---|---|---|---|
| 20:43:49.582 | 1.1.1 | 0/0/1 | GroupValueWrite | 0 | 1.001 | – (Schalt-GA, kein Status) |
| 20:43:49.644 | 1.1.2 | **0/0/2** | GroupValueWrite | **0** | 1.001 | `OFF`, QoS 1, retained |
| 20:43:59.841 | 1.1.1 | 0/0/1 | GroupValueWrite | 1 | 1.001 | – |
| 20:43:59.902 | 1.1.2 | **0/0/2** | GroupValueWrite | **1** | 1.001 | `ON`, QoS 1, retained |

- Rückmeldung auf 0/0/2 jeweils rund 61–62 ms nach dem Tastertelegramm; damit ist die Rückmeldung direkt
  aufgezeichnet und eindeutig zugeordnet.
- Beobachtung: Auf dem Bus erschien zuerst AUS, 10 s später EIN; ob die Büro-Taste in KNX Virtual umschaltet oder
  zweimal bedient wurde, ist nicht belegt. Zustand am Ende laut Bus: EIN.
- **Direkt verfügbar:** Zeitstempel (ms), Quelle, Ziel-GA, APCI-Klasse, Rohwert. **Abgeleitet:** DPT und
  dekodierter Wert (aus dem Testprofil). **Nicht verfügbar:** cEMI-Rohbytes (Monitor und xknx-Rückruf liefern
  das dekodierte Telegramm).

### 6.5 Abweichung bei der Bereinigung [Bericht]

Im Beobachtungslauf 6.4 wurde nur der eigene Online-Status (`…/team3/bridge/status`) explizit geleert, **nicht**
die retained Büro-Statusmeldung; die Nachprüfung fand noch `…/Buero/EIN_AUS/status = ON` (retained). Sie
verschwand beim Beenden des lokalen Brokers, weil dieser mit `persistence false` lief; eine Mosquitto-Datenbank
blieb nicht zurück. In 6.1 und 6.2 wurden alle eigenen retained Meldungen geleert und mit einem neuen Client
geprüft (keine Meldung).

**Verbesserung für künftige Läufe:** sämtliche eigenen retained Status-Topics explizit löschen und die Löschung
mit einem neuen Client verifizieren.

### 6.6 Ergebnis und Abgrenzung AP7.6d

- **Nachgewiesen:** die Büro-Kette real – MQTT `…/set` → genau ein Telegramm 0/0/1 (Rohwert 1) → Bestätigung
  auf Tunnel-Ebene [Ableitung] → Rückmeldung 0/0/2 (in 6.4 direkt aufgezeichnet) → MQTT `…/status` mit QoS 1,
  retained.
- **Kein weiterer Schaltvorgang** erforderlich oder freigegeben.
- **Nicht real geprüft und nicht freigegeben:** Flur, Hauptschalter, Dimmen (1.001/3.007/5.001), Rollladen und
  Jalousie (1.008/1.007), Positionsrückmeldungen; DPT 5.003 bleibt nicht prüfbar (F7).
- P1/K4 und P6 im Entscheidungsprotokoll sind **nicht** nachgeführt; offen (im Auftrag AP7.6f vom 01.12.2026 –
  Regression und Dokumentationsprüfung – nicht enthalten).

## 7. AP7.6e1 – Planung der Fehler- und Wiederanlauftests (nur Planung)

Durchgeführt am 01.12.2026, **ausschliesslich lesend und offline**: keine realen Unterbrüche, keine
Broker-Neustarts, keine KNX-Sendeversuche, keine Publishes auf `…/set`. Zum Zeitpunkt dieser Planung lag **kein
Ergebnis** von AP7.6e2–e4 vor; die später durchgeführten Läufe AP7.6e2 und E3-1 bis E3-3 stehen in Kapitel 7.8.

### 7.1 Untersuchtes Verhalten

Belegstufen: **implementiert** (Code), **offline geprüft** (Tests), **real geprüft** (Nachweis mit Bericht),
**ungeprüft**. Die Spalte «Stand» gibt den Stand **vor** AP7.6e2 wieder; neue reale Nachweise: Kapitel 7.8.

| Bereich | Verhalten laut Code | Stelle | Stand |
|---|---|---|---|
| MQTT-Erstverbindung | eigene Wiederholung alle 3 s bis Erfolg oder Beenden | `mqtt_kanal._erstverbindung`, `WIEDERHOLUNG_S` | offline; real in AP7.4f-5 (Broker später erreichbar) |
| MQTT-Wiederverbindung | Paho nach dem ersten Erfolg, Abstand 1–30 s | `mqtt_hilfe` (`reconnect_delay_set`) | offline; real in AP7.4f-5 und AP7.5f4 Fall 4 (Kanal ohne ganze Bridge) |
| Abos nach Wiederverbindung | in `_on_connect` alle gespeicherten Abos erneut abonniert (Paho-Standard: saubere Sitzung, der Broker behält keine Abos) | `mqtt_hilfe._on_connect` | AP7.5f4 Fall 4: Befehl nach Wiederverbindung empfangen [Bericht]; mit ganzer Bridge und Testprofil ungeprüft |
| Online-Status | `online` (retained) nach jeder Verbindung; Last Will `offline` (retained) bei unerwartetem Abbruch; `offline` beim Beenden | `mqtt_hilfe`, `MqttVerbindung.stoppen` | real in AP7.5f4 und AP7.6d |
| Status während MQTT-Trennung | an Paho übergeben und eingereiht, Zähler `status_waehrend_trennung` (E-7.4-9) | `MqttKanal.status_melden` | offline; real ungeprüft |
| Befehle anderer Clients während der Trennung der Bridge | werden bei sauberer Sitzung nicht für die Bridge zwischengespeichert **[Ableitung]** | Paho/MQTT 3.1.1 | ungeprüft |
| Broker-Neustart ohne Persistenz | retained Meldungen gehen verloren; die Bridge meldet danach nur `online`; Status der Zuordnungen erst beim nächsten KNX-Telegramm (keine Startabfrage, F6) **[Ableitung]** | – | ungeprüft |
| KNX-Verbindung | eigene Schleife: je Versuch neue XKNX-Instanz, 3 s Abstand, `auto_reconnect` aus | `knx_kanal._verbindung_halten` | real in AP7.5e5 (Wiederverbindung beim 13. Versuch) |
| KNX-Unterbruchserkennung | über den Zustandsrückruf von xknx (Heartbeat des Tunnels) | `knx_kanal._xknx_zustand` | real in AP7.5e5: etwa **80–110 s** |
| Sendewerk bei Unterbruch | Übergang zu «getrennt»: alle ausstehenden Befehle `verworfen_unterbruch`; danach `abgelehnt_getrennt`; nach Wiederverbindung nichts nachgesendet | `sendewerk.verbindung`, `annehmen` | offline (T-P2-6, Kanaltests); real nur `abgelehnt_getrennt` mit gesperrter Schnittstelle (AP7.6d Teil 1) |
| Erkennungsfenster | zwischen tatsächlichem Ausfall und Erkennung gilt KNX als verbunden: ein Befehl würde gesendet und nach 3 s ohne Bestätigung als `sendefehler` gezählt, ohne Wiederholung (P2) | `knx_kanal._senden` | offline; real ungeprüft (wäre ein echter Sendeversuch) |
| Diagnose und Anzeige | Verbindungsereignisse in Protokoll und Abbild; Zähler je Sekunde aus der Wartung; Statusableitung «verbunden/verbindet/getrennt» | `vermittler.wartung`, `gui/status.py` | offline; KNX-Anzeige real in AP7.5e5 |
| Abo-Wiederholung | fehlgeschlagene Abo-Umstellung wird in der Wartung erneut versucht | `vermittler._abos_wiederholen` | offline |
| Beenden | in jedem Verbindungszustand begrenzt (M1) | `lebenszyklus.beenden`, `MqttKanal.beenden` | offline; real mehrfach (AP7.5, AP7.6d) |

**Kein Testfall braucht nach heutigem Stand eine Produktivcodeänderung.**

### 7.2 Testplan AP7.6e2 – MQTT-Unterbruch

| Fall | Vorbedingung und Ablauf | Erwartung | Messgrössen | Abbruch |
|---|---|---|---|---|
| E2-1 Broker-Ausfall | Bridge Team 3 mit Testprofil verbunden (KNX und MQTT); eigene Mosquitto-Instanz abrupt beenden | MQTT «getrennt» in Diagnose und Statusableitung; KNX unverändert verbunden; kein Last Will möglich (Broker weg); keine KNX-Sendeversuche | Zeit bis zur Erkennung, Zähler `getrennt` | Absturz, KNX-Sendeversuch |
| E2-2 Wiederanlauf | gleiche Instanz mit gleicher Konfiguration neu starten | Paho verbindet nach 1–30 s neu; `online` neu; im Broker-Log zweite Verbindung mit **genau 9** SUBSCRIBE QoS 1, kein UNSUBSCRIBE, keine fremden Topics; keine Befehle oder Telegramme ohne Eingang | Zeit bis zur Wiederverbindung, Abos je Verbindung | keine Wiederverbindung innert 60 s, unerwartete Abos |
| E2-3 (optional) Netzabbruch mit Last Will | Verbindung über einen lokalen TCP-Zwischenhalt, diesen trennen (Broker läuft weiter) | Last Will `offline` retained; Wiederverbindung; `online` | wie E2-1/E2-2 | wie oben |
| E2-4 (optional) Status während Trennung | Benutzer bedient in KNX Virtual eine Status-GA, während MQTT getrennt ist | `status_waehrend_trennung` +1; Meldung nach Wiederverbindung zugestellt | Zähler, Broker-Log | – |

### 7.3 Testplan AP7.6e3 – KNX-Unterbruch

| Fall | Vorbedingung und Ablauf | Erwartung | Messgrössen | Abbruch |
|---|---|---|---|---|
| E3-1 KNX-Ausfall | Bridge verbunden; Benutzer beendet KNX Virtual | KNX «getrennt» nach etwa 80–110 s; `verworfen_unterbruch` = ausstehende Befehle (0 erwartet); MQTT bleibt verbunden und `online` | Zeit bis zur Erkennung, Versuchszähler | KNX-Sendeversuch, Absturz |
| E3-2 (Freigabe nötig) Befehl während Trennung | nach der Erkennung ein MQTT-Befehl Büro `ON` (nicht retained) | `abgelehnt_getrennt` +1, **kein** Sendeversuch (Wächter 0) | Zähler | Sendeversuch |
| E3-3 Wiederanlauf | Benutzer startet KNX Virtual | Wiederverbindung (Versuche alle 3 s); **nichts nachgesendet**; Status der Zuordnungen erst beim nächsten Telegramm | Zeit bis Wiederverbindung, Wächter, `ausgefuehrt` unverändert | Telegramm nach Wiederverbindung |
| E3-4 (nicht empfohlen) Befehl im Erkennungsfenster | Befehl vor der Erkennung des Ausfalls | ein echter Sendeversuch an das nicht erreichbare Gateway, `sendefehler` nach 3 s, keine Wiederholung | Zähler, Wächter | – |

### 7.4 Testplan AP7.6e4 – kombinierter Unterbruch

| Fall | Ablauf | Erwartung |
|---|---|---|
| E4-A | MQTT aus → KNX aus → KNX ein → MQTT ein | keine Telegramme, keine nachgeholten Befehle; Anzeige und Diagnose folgen jedem Schritt; nach MQTT-Wiederverbindung genau 9 Abos und `online` |
| E4-B | KNX aus → MQTT aus → MQTT ein → KNX ein | wie E4-A; KNX-Erkennung beachten (80–110 s) |

Je Lauf werden Reihenfolge und Zeitpunkte, Verbindungsanzeigen, Zähler von Sendewerk, MQTT-Kanal und Vermittler,
Monitor und Abos protokolliert. Erwartet sind **null** KNX-Sendeversuche und **null** Statusmeldungen ohne
auslösendes KNX-Telegramm.

### 7.5 Hilfsmittel und Sicherheitsvorkehrungen

- Werkzeug im Scratchpad (`a76e1/werkzeug.py`, auf Grundlage von `a76d3`): umgesetzt und offline geprüft sind
  Protokollierung ohne Feldkollision, Befehlsauswertung, Auswertung der Abos aus dem Broker-Log je Verbindung,
  Sendewächter mit Positivliste (Standard leer) und die Liste **aller** eigenen retained Topics für die
  Bereinigung. Selbsttest mit gesperrtem Netz: 0 Fehler. Die Laufschleife mit Broker-Steuerung wird erst mit der
  Freigabe von AP7.6e2 ergänzt; ohne `--selbsttest` bricht das Werkzeug ab (Stand AP7.6e1; Laufschleife seit
  AP7.6e2 ergänzt, Einsatz siehe Kapitel 7.8).
- Nur eigene Mosquitto-Instanz (`127.0.0.1:1883`, `persistence false`); KNX Virtual wird nur vom Benutzer
  beendet und gestartet; Verbindungsprotokollierer für Verbindungen nach aussen.
- Sendewächter standardmässig ohne Freigabe; Publish auf `…/set` nur mit ausdrücklicher Option.
- Bereinigung nach jedem Lauf: alle eigenen retained Topics leeren und mit einem neuen Client prüfen (6.5).
- Keine automatische Testschleife; jeder Schritt einzeln über die Befehlsdatei.

### 7.6 Offene Fragen und nötige Freigaben

| Nr. | Frage oder Freigabe |
|---|---|
| 1 | AP7.6e2: eigene Mosquitto-Instanz während des Laufs abrupt beenden und neu starten |
| 2 | E2-3: lokalen TCP-Zwischenhalt für den Netzabbruch mit Last Will verwenden? |
| 3 | E2-4, E3-1, E3-3: Bedienung von KNX Virtual durch den Benutzer (Beenden, Starten, Bedienen einer Status-GA) |
| 4 | E3-2: ein MQTT-Befehl Büro `ON` während der erkannten KNX-Trennung (ohne Sendeversuch erwartet) |
| 5 | E3-4: realer Sendeversuch im Erkennungsfenster – empfohlen: **nicht** durchführen |
| 6 | Die Erkennungszeit von 80–110 s ist bekannt (AP7.5, Kapitel 11, Nr. 8); eine Verkürzung wäre eine Codeänderung und gehört nicht zu AP7.6e |

### 7.7 Vorbereitung AP7.6e3 – KNX-Unterbruch (Stand 01.12.2026, nur Planung)

Ausschliesslich lesend und offline vorbereitet: **keine** reale KNX-Unterbrechung, KNX Virtual nicht beendet
oder gestartet, kein Broker gestartet, kein Publish auf `…/set`, kein KNX-Sendeversuch. Zum Zeitpunkt der
Vorbereitung lag **kein Ergebnis** von AP7.6e3 vor; Ergebnisse von E3-1 bis E3-3: Kapitel 7.8.

**Antworten aus der Codeanalyse**

| Nr. | Frage | Antwort | Beleg |
|---|---|---|---|
| 1 | Wann gilt KNX als verbunden bzw. getrennt? | verbunden, sobald `xknx.start()` zurückkehrt und der Verbindungsmanager `CONNECTED` meldet; getrennt bei jedem anderen Zustand der aktiven Instanz (Rückruf), beim Scheitern eines Versuchs und beim Beenden | `knx_kanal._verbindung_halten`, `_xknx_zustand`, `_zustand_setzen` (implementiert) |
| 2 | Wie lange kann ein Unterbruch unentdeckt bleiben? | xknx 3.20.0 prüft den Tunnel alle **70 s** (`HEARTBEAT_RATE` = 120 − 5 · 10); eine ausbleibende Antwort wird nach je **10 s** dreimal wiederholt (4 · 10 s = 40 s). Daraus ergibt sich ein Fenster von etwa **40–110 s** – passend zur Messung 80–110 s in AP7.5e5. Meldet das Gateway selbst eine Trennung, wäre die Erkennung schneller (in AP7.5e5 nicht beobachtet) | `xknx/io/const.py`, `xknx/io/data_connection.py` **[Ableitung]**; Messung AP7.5e5 [Bericht] |
| 3 | Was geschieht mit Befehlen nach erkannter Trennung? | Übergang zu «getrennt»: alle ausstehenden `verworfen_unterbruch`; jeder neue Befehl `abgelehnt_getrennt`, ohne Sendeversuch | `sendewerk.verbindung`, `annehmen` (implementiert, offline geprüft) |
| 4 | Sendeversuch im Erkennungsfenster? | **ja**: KNX gilt noch als verbunden, ein Befehl wird gesendet; xknx wiederholt den Tunnelling-Request nach 1 s einmal und meldet dann den Tunnel als verloren → `sendefehler`, keine Wiederholung; der Sendeversuch löst dabei vermutlich die sofortige Erkennung aus | `knx_kanal._senden`, `xknx/io/tunnel.py` (`send_cemi`) **[Ableitung]**, real ungeprüft |
| 5 | Werden verworfene oder abgelehnte Befehle später gesendet? | nein: verworfene und abgelehnte Befehle werden nicht gespeichert; nach der Wiederverbindung wird nichts nachgeholt | `sendewerk` (implementiert, offline geprüft T-P2-6) |
| 6 | Wie wird die Wiederverbindung erkannt und angezeigt? | neuer Versuch 3 s nach jedem gescheiterten (je neue XKNX-Instanz); bei Erfolg Ereignis «KNX verbunden.»; Anzeige: «verbindet – n Versuche seit der letzten Verbindung» bis zum Erfolg, danach «verbunden» | `knx_kanal._hauptablauf`, `gui/status.knx_status` (implementiert; real in AP7.5e5) |
| 7 | Ausstehende Befehle beim Beenden? | Sendewerk zuerst beendet (`verworfen_beenden`), dann MQTT, dann KNX; ein laufender Sendevorgang wird abgewartet | `lebenszyklus._herunterfahren`, `knx_kanal._sendung_abwarten` (implementiert) |

**Werkzeug (Scratchpad `a76e1/werkzeug.py`, ergänzt):** Option `--knx-port-beobachten` erfasst nur lesend über
`netstat` das Verschwinden und Erscheinen des UDP-Endpunkts 3671 von KNX Virtual und misst Erkennungs- und
Wiederverbindungszeit relativ dazu (ms); Zustandsschnappschuss mit KNX-Anzeige, Versuchen und Verbindungen;
`set` nur mit `--set-erlaubt`, nur «Büro ON», höchstens einmal und nur bei erkannter KNX-Trennung, im
Erkennungsfenster abgewiesen. Offline-Selbsttest mit gesperrtem Netz und gesperrten Prozessstarts: **0 Fehler**;
Entscheidungslogik der `set`-Sperre offline geprüft (5 Fälle wie erwartet).

**Ablauf und Abbruchbedingungen für die Durchführung**

| Fall | Ablauf | Abbruch |
|---|---|---|
| E3-1 | lokaler Broker und Bridge mit Testprofil verbunden; Benutzer beendet KNX Virtual; Erkennung abwarten (erwartet ≤ 110 s, Grenze 150 s) | KNX-Sendeversuch, Publish auf `…/set`, Verbindung nach aussen, Absturz, keine Erkennung innert 150 s |
| E3-2 (separate Freigabe) | erst nach erkannter Trennung genau ein Befehl Büro `ON` (Werkzeug-Sperre) | jeder Sendeversuch; erwartet `abgelehnt_getrennt` +1 |
| E3-3 | Benutzer startet KNX Virtual; Wiederverbindung abwarten (erwartet wenige Versuche à 3 s plus Verbindungsaufbau, Grenze 60 s ab Erscheinen des Endpunkts) | keine Wiederverbindung innert 60 s, Telegramm nach Wiederverbindung, unerwartete Statusmeldung |
| E3-4 | **nicht durchführen**, nur dokumentiert (Frage 4) | – |

Nach jedem Lauf: Bridge beenden, alle 6 eigenen retained Topics leeren und mit einem neuen Client prüfen, Broker
beenden, Port und Prozesse prüfen.

### 7.8 Ergebnisse AP7.6e2 und AP7.6e3 (E3-1 bis E3-3), 01.12.2026 [Bericht]

**Gemeinsamer Aufbau aller Läufe:** eigene Mosquitto-Instanz (`127.0.0.1:1883`, `persistence false`, je Instanz
eigenes Log); echte Bridge Team 3 mit Testprofil und `beispiel_bridge.json`, gestartet über das Werkzeug
`a76e1/werkzeug.py` (Scratchpad); Sendewächter mit **leerer** Positivliste; Beobachter-Client nur lesend auf
`B-TGA-23-T-a/#`; Verbindungsprotokollierer für Verbindungen nach aussen. Vor jedem Lauf: Selbsttest des Werkzeugs
0 Fehler, keine retained Meldungen im eigenen Bereich (frischer Broker ohne Persistenz). Nach jedem Lauf: Bridge
kontrolliert beendet (`ok`), alle **6** eigenen retained Topics (`…/team3/bridge/status` und die 5 Status-Topics des
Profils) geleert und mit einem neuen Client 3 s geprüft – jeweils **0 Meldungen, 0 retained**; Broker beendet,
Port 1883 geschlossen, kein Mosquitto- oder Python-Prozess übrig; **0 Verbindungen nach aussen**. Git, Testprofil,
Beispielkonfiguration, ETS-Projekt, Originaldateien und Produktivcode blieben unverändert.

#### AP7.6e2 – MQTT-Unterbruch und Wiederanlauf

| Zeit | Ereignis | Quelle |
|---|---|---|
| 18:25:57.063 / .064 | Bridge «MQTT verbunden.» / «KNX verbunden.»; 9 Abos mit QoS 1 | `bridge.log`, Broker-Log |
| 18:26:10.909 | **Broker abrupt beendet** (TerminateProcess) | Werkzeug |
| 18:26:10.912 | Bridge «MQTT getrennt: Unspecified error» – rund **3 ms** danach | `bridge.log` |
| 18:26:11.222 | Anzeige MQTT «getrennt – nach einer früheren Verbindung getrennt», KNX «verbunden» | Werkzeug |
| 18:26:35.496 | **Broker neu gestartet** (gleiche Konfiguration) | Werkzeug |
| 18:26:50.027 | Bridge «MQTT verbunden.» – **14,5 s** nach dem Neustart, 39,1 s nach dem Abbruch, **ohne Neustart der Bridge** | `bridge.log` |

- Zweite Verbindung: laut Broker-Log wieder **genau 9** SUBSCRIBE der Bridge, alle **QoS 1**, nur die erwarteten
  `…/set`-Topics, kein UNSUBSCRIBE; neues `online`.
- KNX blieb während des ganzen Laufs verbunden. Zähler am Ende: MQTT `verbunden` 2, `getrennt` 1, `empfangen` 0;
  Sendewerk und Vermittler 0.
- **0 Publishes auf `…/set`** (Broker-Logs beider Instanzen), **0 KNX-Sendeversuche** (Wächter), kein KNX-Telegramm.
- **Last Will:** nicht beobachtet. Ein abrupt beendeter Broker kann den Last Will nicht mehr veröffentlichen; nach
  dem Neustart ohne Persistenz lag auch kein retained `offline` vor. Belegt ist der **erkannte Verbindungsverlust**,
  nicht eine Last-Will-Veröffentlichung (Last Will bei Netzabbruch mit laufendem Broker: AP7.5f4, Fall 4).
- Das Werkzeug meldete für die Erkennung 0,311 s; das ist nur eine Obergrenze (Terminate-Wartezeit und
  Abfrageraster 0,1 s); massgebend ist die Zeit aus `bridge.log`.

#### AP7.6e3 / E3-1 – KNX-Unterbruch erkennen

| Zeit | Ereignis | Quelle |
|---|---|---|
| 18:34:29.486 / .498 | Bridge «KNX verbunden.» / «MQTT verbunden.»; 9 Abos mit QoS 1 | `bridge.log`, Broker-Log |
| vor 18:34:46 | Benutzer beendet KNX Virtual | [Benutzer] |
| **18:34:46.623** | UDP-Endpunkt 3671 verschwunden (Abfrage alle 0,5 s) | Werkzeug |
| **18:36:19.529** | Bridge «KNX-Verbindung unterbrochen (DISCONNECTED)» und «Sendewerk: KNX getrennt: 0 ausstehende Befehle verworfen.» | `bridge.log` |
| 18:36:19.873 | Anzeige KNX «getrennt», MQTT «verbunden» | Werkzeug |
| ab 18:36:23.557 | Versuche 2–7 rund alle 4 s, je «Tunnel connection could not be established»; Anzeige «verbindet – n Versuche seit der letzten Verbindung» | `bridge.log`, Werkzeug |

- **Erkennungsdauer 92,9 s** ab Verschwinden des Endpunkts (Genauigkeit etwa ±0,5 s); innerhalb der Grenze von
  150 s und im Bereich der Messung von AP7.5e5 (80–110 s).
- Erkannt hat der **Heartbeat von xknx** (Konsole: «Tunnel heartbeat failed – no response from the server»), wie in
  7.7 abgeleitet.
- MQTT blieb verbunden (`getrennt` 0); keine Wiederverbindung, solange KNX Virtual beendet war (`verbindungen` 1).
- **0 KNX-Sendeversuche**, **0 Publishes auf `…/set`**, keine Telegramme, keine Statusmeldungen; Sendewerk und
  Vermittler 0.

#### AP7.6e3 / E3-2 – Befehl bei bestätigter KNX-Trennung

- **Erster Start abgebrochen, vor jeder Aktion:** Der Selbsttest des Werkzeugs wertete die mit `--set-erlaubt`
  korrekt geöffnete Sperre fälschlich als Fehler. Kein Broker, keine Bridge, kein Publish. Selbsttest korrigiert
  und offline in beiden Modi fehlerfrei; danach **ein** Neustart mit Zustimmung des Benutzers.
- KNX Virtual blieb beendet; die Bridge war in diesem Lauf nie mit KNX verbunden. Trennung bestätigt durch zwei
  gescheiterte Versuche (18:42:14.184, 18:42:18.208), fehlenden Endpunkt 3671 und Sendewerk «getrennt»; die Anzeige
  zeigte dabei – korrekt für «noch nie verbunden» – «unbekannt – noch keine Verbindung; n Versuche».
- **18:42:31.869:** genau **ein** Publish `ON` auf `B-TGA-23-T-a/team3/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/set`,
  QoS 1, nicht retained (Broker-Log: genau 1 «Received PUBLISH» auf `…/set`).
- **18:42:31.870:** «Sendewerk: Befehl «Büro schalten» abgelehnt: KNX getrennt.»
- Zähler: MQTT `empfangen` 1, `uebergeben` 1; Vermittler `mqtt_eingaenge` **1**, `befehle_erzeugt` **1**;
  Sendewerk `eingegangen` 1, **`abgelehnt_getrennt` 1**, `angenommen` 0, `ausgefuehrt` 0.
- **0 KNX-Sendeversuche** (Sendepfad nie aufgerufen), keine Telegramme, keine Statusmeldung; 21 s Beobachtung
  danach ohne Ereignis; MQTT blieb verbunden.
- **Nachweisgrenze:** Weil KNX während des ganzen Laufs getrennt blieb, ist hier **kein** Nachsenden nach einer
  Wiederverbindung geprüft.

#### AP7.6e3 / E3-3 – KNX-Wiederverbindung und Replay-Beobachtung

| Zeit | Ereignis | Quelle |
|---|---|---|
| 18:45:29.944 | Bridge MQTT verbunden, 9 Abos mit QoS 1; KNX nicht verbunden (Versuche 2–5 gescheitert) | Beobachter, Broker-Log, `bridge.log` |
| 18:45:35 | **Haltepunkt**: Ausgangslage dokumentiert, Benutzer aufgefordert, KNX Virtual zu starten | – |
| **18:45:48.433** | UDP-Endpunkt 3671 erschienen | Werkzeug |
| **18:45:50.055** | Bridge «KNX verbunden.» beim 6. Versuch – **1,6 s** nach Erscheinen des Endpunkts | `bridge.log` |
| 18:45:51.535 | Anzeige KNX «verbunden – 1 Verbindung(en) seit dem Start» | Werkzeug |
| 18:46:02.258 | Bestätigung des Benutzers (traf nach der Wiederverbindung ein) | [Benutzer] |
| bis 18:46:50 | 60 s Beobachtung nach der Wiederverbindung | Werkzeug |

- MQTT blieb verbunden (`getrennt` 0); weiterhin genau **9** Abos mit QoS 1, keine neue Abo-Runde, kein
  UNSUBSCRIBE.
- **Kein Replay:** kein Monitorereignis, kein Befehl, **0 KNX-Sendeversuche**, kein Telegramm, keine Statusmeldung,
  **0 Publishes auf `…/set`**; alle Zähler blieben 0.
- KNX Virtual blieb nach dem Test gestartet.
- **Nachweisgrenze:** Der Lauf prüfte die Wiederverbindung in einem **neu gestarteten** Bridge-Prozess. Der in E3-2
  abgelehnte Befehl stammte aus einem anderen, bereits beendeten Prozess; er war nicht retained, und der damalige
  Broker lief ohne Persistenz. Belegt ist daher: Nach der Wiederverbindung wird nichts gesendet, und über den Broker
  kommt kein alter Befehl zurück. Ein Nachsenden desselben Befehls **innerhalb desselben laufenden Prozesses** ist
  real **nicht** geprüft; dafür gibt es nur den Offline-Test T-P2-6 (Sendewerk: nach Unterbruch nichts nachgesendet),
  der kein realer Nachweis ist.

**Nicht durchgeführt:** E3-4 (Befehl im Erkennungsfenster, bewusst nicht durchgeführt), AP7.6e4 (kombinierter
Unterbruch; am 04.12.2026 durch Entscheid des Benutzers erlassen, Kapitel 24), die optionalen Fälle E2-3 (Netzabbruch mit Last Will über einen TCP-Zwischenhalt) und E2-4 (Status
während der MQTT-Trennung) – beide nicht freigegeben.

## 8. Offline-Regression [Bericht]

### 8.1 Historische vollständige Läufe (30.11. und 01.12.2026)

| Stand | Grundlagen | Bridge-Kern | Bridge-GUI | Dozenten | Simulator offline | statisch | Gesamt |
|---|---|---|---|---|---|---|---|
| nach AP7.6b (30.11.2026) | 257 | 488 | 143 | 175 | 36 | 33 | 1132/1132 |
| nach AP7.6c (30.11.2026) | 257 | 501 | 143 | 175 | 36 | 33 | 1145/1145 |

Je 0 Fehler, 0 übersprungen; die bekannte Tcl-Meldung `invalid command name "…_takt"` nur in der GUI-Suite, ohne
Testfehler. In AP7.6d und AP7.6e wurden keine Offline-Tests geändert und bis zum 01.12.2026 keine weitere Regression
ausgeführt.

**Letzter vollständiger Lauf: 01.12.2026, 1145/1145 bestanden** (Abschlussbericht AP7.6f vom 01.12.2026; die
Aufteilung nach Bereichen ist in diesem Protokoll nicht gesondert festgehalten). Dieser Lauf ist ein **historischer
Nachweis**; er ersetzt keine heutige vollständige Regression.

### 8.2 Regression der Abschlussprüfung (04.12.2026)

Ausgeführt nach [tests/LIESMICH.md](../../tests/LIESMICH.md), Abschnitt 3 (`python -B -W error::DeprecationWarning`,
`PYTHONDONTWRITEBYTECODE=1`), jeder Bereich einzeln. Auf Entscheid des Benutzers wurden Testdateien mit Anwendungs-
oder Simulator-Prozessstarts **nicht** ausgeführt (8.3).

| Bereich | Heute bestanden |
|---|---:|
| Grundlagen | 257/257 |
| Bridge-Kern | 501/501 |
| Bridge-GUI | 143/143 |
| Statische Prüfungen | 33/33 |
| Dozenten | 112/112 |
| Simulator | 30/30 |
| **Gesamt** | **1076/1076** |

- 0 Fehler, 0 übersprungen in den ausgeführten Tests.
- **Tcl-Meldung:** Im gewerteten GUI-Lauf erschien die bekannte Meldung `invalid command name "…_takt"` **18-mal**,
  ohne Testfehler (Kapitel 15, Nr. 8). Die GUI-Suite wurde wegen eines Bedienfehlers zweimal gestartet; gewertet ist
  der zweite Lauf.
- Weitere Prozesse der ausgeführten Tests: Python-Hilfsprozesse mit gesperrtem Netz (`bridge/test_isolation.py`,
  `grundlagen/test_konfiguration.py`) und ein lesendes `git show` (`grundlagen/test_import_herkunft.py`); keine
  Netzverbindung, kein Broker, keine Bridge-Anwendung, keine KNX-Telegramme.
- Keine neuen `__pycache__`-Dateien; Quellcode, Tests, Testprofil, ETS-Projekt und Originaldateien vor und nach dem
  Lauf unverändert (SHA-256).

### 8.3 Nicht ausgeführte Tests (04.12.2026)

**69 Tests wurden nicht ausgeführt**, weil sie Prozessstarts benötigen (Dozenten-Anwendung, echter oder
nachgebildeter Simulator; A20 zusätzlich lokale Verbindungsversuche zu `127.0.0.1:1`). Der Benutzer hat entschieden,
sie **endgültig nicht nachzuholen**.

| Testdatei | Tests | Grund |
|---|---:|---|
| `tests/dozent/test_app.py` | 33 | startet die Dozenten-Anwendung als Prozess (`--help`, Startfehler vor dem Fenster) |
| `tests/dozent/test_herunterfahren.py` | 2 | startet nachgebildete Simulator-Prozesse |
| `tests/dozent/test_prozesse.py` | 26 | startet nachgebildete Simulator-Prozesse |
| `tests/dozent/test_prozesse_simulator.py` | 2 | startet den echten Simulator (A19 mit nachgebildetem MQTT; A20 gegen `127.0.0.1:1`) |
| `tests/simulator/test_teilprozesse.py` | 6 | startet nachgebildete Simulator-Prozesse |
| **Summe** | **69** | Dozenten 63, Simulator 6 |

- Die Zahlen sind statisch aus den Testdateien gezählt und ergeben zusammen mit 1076 genau 1145.
- Diese 69 Tests gelten für den 04.12.2026 **nicht als bestanden**.
- Die betroffenen Bereiche (`src/dozent`, `src/simulator`, `tests/dozent`, `tests/simulator`) sind seit dem
  vollständigen Lauf vom 01.12.2026 unverändert (Git-Stand `8ce8ef8`, kein Eintrag im Arbeitsbaum) und wurden von
  AP7.6 nicht berührt **[Ableitung]**.

### 8.4 Separat geprüfte Suiten im Arbeitsordner (04.12.2026)

Nicht Teil der Repository-Regression; je mit gesperrtem Netz, gesperrten Prozessstarts sowie gesperrten MQTT- und
XKNX-Clients.

| Suite | Ergebnis |
|---|---:|
| Logik der gruppenbezogenen Freigabe (`a76e1/test_freigabe.py`) | 118/118 |
| Fahr-/STOP-Überwachung (`a76z5_fahrstop_ueberwachung/test_fahrstop_ueberwachung.py`) | 18/18 |
| R3d-Überwachung (`a76z_r3d_ueberwachung/test_r3d_ueberwachung.py`) | 26/26 |
| Werkzeugmodi (`a76e1/pruefe_werkzeug_offline.py`, je Modus ein eigener Lauf) | 44/44 |

## 9. Offene Punkte

| Nr. | Punkt | Stand |
|---|---|---|
| 1 | 3.007 `STOP` sendet `0` statt `8` wie im Original | Entscheid ausstehend |
| 2 | 1.007 nimmt `INCREASE`/`DECREASE` zusätzlich an | Entscheid ausstehend |
| 3 | 1.007-Übersetzung schreibweisenabhängig | Entscheid ausstehend |
| 4 | Online-Test AP7.5f4 importiert aus `test_mosquitto.py` (P-7.4e-11) | dokumentiert, nicht geändert |
| 5 | 0/0/6 «Dimmen EIN» real nicht beobachtet | **erledigt** durch R3a: 0/0/6 = 1 wirkt, Rückmeldung 0/0/7 = 0xFF (Kapitel 17.2) |
| 6 | 0/0/11, 0/0/14 ohne reale Rückmeldung | nur Softwareverarbeitung geprüft |
| 7 | retained Status-Topics bei Testläufen vollständig bereinigen | Verbesserung für künftige Läufe (6.5) |
| 8 | AP7.6e4 kombinierter Unterbruch, AP7.6f Abschluss | AP7.6e4 **erlassen** durch Entscheid des Benutzers (04.12.2026), nicht durchgeführt (Kapitel 24.2); AP7.6f **fachlich abgeschlossen** mit dokumentierter Regressionseinschränkung (Kapitel 25); Versionierung vollständig abgeschlossen, am 05.12.2026 auf `origin/main` veröffentlicht (Kapitel 10) |
| 9 | Nachsenden nach KNX-Wiederverbindung innerhalb desselben Bridge-Prozesses | real nicht geprüft, nur offline (T-P2-6), Kapitel 7.8; **entschieden** (04.12.2026): T-P2-6 genügt als Nachweis, kein realer Replay-Test (Kapitel 24.1) |
| 10 | Last Will bei abruptem Broker-Abbruch nicht beobachtbar | Einschränkung des Testaufbaus, Kapitel 7.8 |
| 11 | nicht erfüllte Abnahmekriterien K7, K10, K13 (Rest), K15, K20 | **erledigt** (04.12.2026): K7, K10 und K13 erfüllt (Kapitel 23); K15 erfüllt mit ausdrücklichem Verzicht auf AP7.6e4, K20 erfüllt (Kapitel 24); Stand der Kriterien in Kapitel 11 |
| 12 | R3c nicht bestanden; Nachweisweg für eine Dimmposition | Kapitel 16 (bleibt nicht bestanden); Variante A (passive Rückmeldekette) bestanden, 18.4; aktive Dimmsteuerung durch R3d nachgewiesen (Kapitel 22: zweiter Versuch erfolgreich); eine gezielte absolute Dimmposition bleibt mit diesem ETS-Projekt nicht einstellbar |

## 10. Dateien und Versionierungsstand

Bis zum Commit `cb36f06` (04.12.2026) war nichts aus AP7.6 versioniert (Ausgangsstand `main` = `origin/main` = `8ce8ef8`).

**Nachtrag 05.12.2026 (historischer Zwischenstand vor dem Push):** Mit dem Commit `cb36f06` (04.12.2026, «docs(ap7.6): Abschluss und
Regressionseinschränkung dokumentieren», auf `origin/main` veröffentlicht) sind **nur** dieses Protokoll und das
Entscheidungsprotokoll versioniert. Die übrigen sechs Dateien waren bis dahin nicht versioniert. Sie sind am
05.12.2026 mit dem Commit `07c274322d2020857f19abf833bf2157c366c05f` («test(ap7.6): KNX-MQTT-Testprofil und
Offline-Kettentests nachziehen») in ihrer AP7.6-Fassung **lokal versioniert** worden. `07c2743` ist noch
**nicht auf `origin/main` veröffentlicht**; der Push ist offen und separat freizugeben. Die Nachführungen von
AP7.7-0 (Realtest- und Versionsstand in `config/test/LIESMICH.md`, Stand-Zeile in `tests/LIESMICH.md`, dieses
Kapitel und F-E im Entscheidungsprotokoll) sind nicht Teil von `07c2743` und werden in einem eigenen Commit
versioniert. Die Versionierung ist erst mit dem Push vollständig abgeschlossen.

**Nachtrag 05.12.2026 (Veröffentlichung):** Die AP7.7-0-Nachführungen sind mit dem Commit
`8091a5497c17d1a2248a6ab0e2f15c717442edf6` («docs(ap7.7-0): Realtest- und Versionsstand nach AP7.6
nachführen») versioniert. Beide Nachzüge, `07c2743` und `8091a54`, sind am 05.12.2026 auf `origin/main`
veröffentlicht worden (danach `origin/main` = `8091a54`). Die Versionierung von AP7.6 ist damit **vollständig
abgeschlossen**. Der vorstehende Zwischenstand bleibt als historische Angabe stehen; massgebend ist dieser Nachtrag.
Dieser Veröffentlichungsnachtrag selbst wird in einem eigenen Dokumentations-Commit versioniert.

| Datei | Art | Teilpaket | Versioniert und auf `origin/main` veröffentlicht (Stand 05.12.2026) |
|---|---|---|---|
| `config/test/testprofil_original_bridge.json` | neu | 7.6b | ja, `07c2743` (Nachzug) |
| `config/test/beispiel_bridge.json` | neu | 7.6b | ja, `07c2743` (Nachzug) |
| `config/test/LIESMICH.md` | geändert | 7.6b, 7.6d (Verweis) | ja, AP7.6-Fassung mit `07c2743` (frühere Fassung seit `88bdde0`); AP7.7-0-Nachführung mit `8091a54` |
| `tests/bridge/test_testprofil.py` | neu | 7.6b | ja, `07c2743` (Nachzug) |
| `tests/bridge/test_testprofil_kette.py` | neu | 7.6c | ja, `07c2743` (Nachzug) |
| `tests/LIESMICH.md` | geändert | 7.6b, 7.6c | ja, AP7.6-Fassung mit `07c2743`; AP7.7-0-Nachführung mit `8091a54` |
| `docs/arbeitspakete/AP7_6_testprofil_integration.md` | neu (dieses Protokoll) | 7.6d, 7.6e | ja, `cb36f06`; Nachtrag zum lokalen Stand (AP7.7-0) mit `8091a54`; Veröffentlichungsnachtrag in eigenem Commit |
| `docs/architektur/entscheidungsprotokoll.md` | geändert (K20: P1/K4 und P6 nachgeführt, 04.12.2026) | 7.6f (K20) | ja, `cb36f06`; Nachtrag zu F-E (AP7.7-0) mit `8091a54`; Veröffentlichungsnachtrag in eigenem Commit |

Die Testskripte der realen Läufe (`a76a`, `a76d1`–`a76d3`), das Werkzeug `a76e1` und die Protokolle der Läufe
(`a76e2`, `a76e3_1`, `a76e3_2` mit `a76e3_2_abbruch1`, `a76e3_3`) liegen nur im flüchtigen Arbeitsordner und sind
bewusst nicht im Repository. Dasselbe gilt für die Erweiterung des Werkzeugs um die gruppenbezogene Freigabe
(`a76e1`: `freigabe.py`, Offline-Tests, Anleitungen, Gruppen `R4_AUF`/`R4_AB`) und die Läufe R1 (`a76h_r1`),
R3a (`a76h_r3a`), R3c (`a76h_r3c`), Variante A (`a76j_varianteA`), R2 (`a76k_r2`), R4-A (`a76m_r4a`), R4-B
(`a76n_r4b`), erster R5-A-Versuch (`a76q_r5a`), R5-A (`a76s_r5a2`) und R5-B (`a76t_r5b`); ebenso die Gruppen
`R5_AUF`/`R5_AB` und der Lesefix (`BefehlsLeser`) im Werkzeug. Ebenso die Gruppe `R3d` im Werkzeug, die
korrigierte R3d-Überwachung (`a76z_r3d_ueberwachung`) und die beiden R3d-Läufe (`a76y_r3d`, `a76z2_r3d`); sie sind
nicht im K17-Archiv (21.5) enthalten. Ebenso die Gruppen `R4_FS`/`R5_FS` im Werkzeug, die Fahr-/STOP-Überwachung
(`a76z5_fahrstop_ueberwachung`) und die Läufe R4_FS (`a76z8_r4fs`) und R5_FS (`a76z9_r5fs`); deren Rohdaten sind
ausserhalb des Repositorys dauerhaft archiviert (Kapitel 23.5).

## 11. Abnahmekriterien AP7.6 (verbindlich festgelegt am 01.12.2026)

**Entscheid des Benutzers (01.12.2026):** Verbindlich sind (A) und (B) zusammen; die Herkunft jedes Kriteriums wird
ausgewiesen. Für die reale 5.001-Rückmeldung genügt GA 0/0/7; 0/0/11 und 0/0/14 gelten als mit der Testanlage
nicht prüfbar (nur offline).

- **(A) Detailkonzept AP7.0c**, Kapitel 12, Schritt 7.6: «Tests/Abnahme: Stufe 3, 6; T-P1-7». Kapitel 10:
  Stufe 3 «KNX Virtual mit Testprofil (Ebene A): F3-Paar Büro/Flur, Empfang und Senden je verfügbarer DPT;
  Fahr-/STOP-Folge Rollladen/Jalousie; KNX-Unterbruch»; Stufe 6 «echter Verkehr: 1.001 (erledigt), 1.007/1.008,
  3.007, 5.001; 5.003 nicht möglich (F7)»; T-P1-7 «`…/set` Büro EIN → Rückmeldung Status-GA → `…/status` EIN;
  genau ein Schreibtelegramm; danach kein weiteres».
- **(B) AP7.6-Vorschlag** (Gesprächsverlauf 30.11.2026, vom Benutzer mit den Teilpaketen freigegeben), Abnahme
  7.6d: «1.001 (Büro, Flur, Hauptschalter, Dimmen EIN/AUS), 3.007, 1.008 und 1.007 je mindestens ein gesendetes
  Telegramm …; 5.001 (Dimm- und Positionsrückmeldung) und die 1.001-Status kommen auf `…/status` an …; T-P1-7
  erfüllt; Sendewerk-Bilanz stimmt; ein ungültiger MQTT-Wert erzeugt kein Telegramm …; ein fremdes oder
  `…/status`-Topic wird verworfen.» Abnahme 7.6e: «jede Situation mit erwarteten Zählern und Meldungen
  protokolliert, ohne Absturz, Restthreads oder nachgesendete Befehle; Unterbruchserkennung gemessen …; die Folge
  Fahrbefehl → STOP liefert in KNX Virtual das erwartete Verhalten oder eine dokumentierte Abweichung.» Abnahme
  7.6f: «Regression grün; jede Aussage in den Dokumenten ist durch 7.6a–e belegt; 5.003 bleibt ausdrücklich
  ‹nicht real prüfbar (F7)›»; Inhalt 7.6f u. a. «Entscheidungsprotokoll: P1/K4 nach Nachweis schliessen bzw. Rest
  benennen, P6 nach DPT getrennt nachführen».

**Erfüllungsstand** (offline = Offline-Test; real = Nachweis an KNX Virtual bzw. lokalem Broker):

| Nr. | Kriterium | Herkunft | Stand |
|---|---|---|---|
| K1 | F3-Paar Büro real | A | **real** (6.2, 6.4) |
| K2 | F3-Paar Flur real (Senden 0/0/3, Rückmeldung 0/0/4) | A, B | **real** (17.1: R1) |
| K3 | Senden 1.001: Büro | B | **real** (6.2) |
| K4 | Senden 1.001: Hauptschalter 0/0/5, Dimmen EIN/AUS 0/0/6 | B | **erfüllt (real):** 0/0/5 Hauptschalter EIN (19.1: R2) und 0/0/6 Dimmen EIN (17.2: R3a), je mit Telegramm, L_DATA_CON und Rückmeldung; real geprüft wurde jeweils nur EIN |
| K5 | Senden 3.007 (0/0/8) | A, B | **erfüllt (real, mit Wirkungsnachweis)** durch R3d, zweiter Versuch (22.4–22.6: Lauf `5c7b4f00`): DOWN:5 → 0/0/8 = 5 und STOP → 0/0/8 = 0, je mit L_DATA_CON; Rückmeldung des Dimmaktors 1.1.3 auf 0/0/7 von 255 auf 191, MQTT-Status `75`; Sichtkontrolle des Benutzers etwa 75 %. **Einschränkungen:** ein einzelner erfolgreicher Lauf; nur die Richtung DOWN mit Schrittcode 5 und STOP mit Rohwert 0; keine gezielte absolute Dimmposition (ETS «8 steps», 16.4); KNX Virtual statt physischer Anlage. Frühere Versuche bleiben bestehen: R3c **nicht bestanden** (16: nur Übertragungsnachweis 0/0/8 = 2, keine Rückmeldung, Sicht 12 % statt 50 %); erster R3d-Versuch `2e457e3e` **nicht auswertbar** (22.2) |
| K6 | Senden 1.008 (0/0/9, 0/0/12) | A, B | **erfüllt (real), beide GA in beiden Richtungen:** 0/0/9 Rohwert 0 (`UP`, 19.2: R4-A) und Rohwert 1 (`DOWN`, 19.3: R4-B); 0/0/12 Rohwert 0 (`UP`, 20.3: R5-A) und Rohwert 1 (`DOWN`, 20.4: R5-B) – je mit Telegramm, L_DATA_CON und Sichtkontrolle der Bewegung. Positionsrückmeldungen (0/0/11, 0/0/14) sind damit **nicht** belegt |
| K7 | Senden 1.007 (0/0/10, 0/0/13) | A, B | **erfüllt (real):** `STOP` → 0/0/10 = 1 (R4_FS, Lauf `bc43ceff`, L_DATA_CON 24,1 ms) und `STOP` → 0/0/13 = 1 (R5_FS, Lauf `b5288bdc`, L_DATA_CON 63,0 ms), je genau ein Telegramm (23.2, 23.3). **Einschränkungen:** real nur `STOP` (Rohwert 1); `STEP_UP` (Rohwert 0) und `STEP_DOWN` nur offline (5); die Entscheide in Kapitel 15, Nr. 2 und 3 bleiben offen; KNX Virtual statt physischer Anlage |
| K8 | Rückmeldung 1.001-Status auf `…/status` | A, B | **erfüllt (real)**: 0/0/2 (6.4) und 0/0/4 (17.1: R1, `…/Flur/EIN_AUS/status` = `ON`); beide erneut durch R2 bestätigt (19.1) |
| K9 | Rückmeldung 5.001 auf `…/status` | A, B (Entscheid: 0/0/7 genügt) | **erfüllt im bisher definierten Umfang (real über 0/0/7):** Endwert 255 → `100` (17.2: R3a); Zwischenwert 127 = 49,80 % → `50` (18.4: Variante A, passiv) und erneut 127 → `50` beim Einschalten über den Hauptschalter (19.1: R2). Die Umrechnung ist damit real nur für diese beiden Rohwerte geprüft; alle übrigen Rohwerte und die allgemeine Rundungsregel sind nur **offline** belegt (5; 16). Variante A belegt die Rückmeldekette, nicht die aktive Dimmsteuerung (dazu K5). 0/0/11, 0/0/14 **nicht prüfbar** (Testanlage, 3), offline: 5 |
| K10 | Fahr-/STOP-Folge Rollladen/Jalousie | A, B (7.6e) | **erfüllt (real, mit Sichtkontrolle):** R4_FS (Rollladen: `DOWN` → 0/0/9 = 1, `STOP` → 0/0/10 = 1, STOP 0,991 s nach der DOWN-Bestätigung) und R5_FS (Jalousie: `DOWN` → 0/0/12 = 1, `STOP` → 0/0/13 = 1, 1,006 s), je mit L_DATA_CON und ohne unerwartete Telegramme in 5 s Beobachtung (technische Bestätigung); Sichtkontrolle des Benutzers: beide Antriebe hielten bei etwa 10 % des Fahrwegs zwischen den Endlagen an und bewegten sich danach nicht weiter (visuelle Funktionsbestätigung, 23.4). **Einschränkungen:** je ein Lauf, nur die Richtung DOWN → STOP; keine Positionsrückmeldung (0/0/11, 0/0/14 nicht prüfbar), die Stellung beruht nur auf der Sichtkontrolle; KNX Virtual statt physischer Anlage |
| K11 | KNX-Unterbruch | A, B (7.6e) | **real** (7.8: E3-1, E3-3) |
| K12 | T-P1-7 | A, B | **real** (6.2) |
| K13 | Sendewerk-Bilanz stimmt | B | **teilweise erfüllt:** real für den Büro-Befehl (6.2), E3-2 (7.8), R1, R3a (17), R3c (16.2), Hauptschalter 0/0/5 (19.1: R2), die Rollladenfahrten 0/0/9 in beiden Richtungen (19.2, 19.3) und die Jalousiefahrten 0/0/12 in beiden Richtungen (20.3, 20.4) – je eingegangen 1, angenommen 1, ausgeführt 1, Sendefehler 0. **Nachführung 04.12.2026: erfüllt (real)** – alle 9 sendenden Zuordnungen des Testprofils mit realer, stimmiger Bilanz, einschliesslich 1.007 (0/0/10, 0/0/13) und der Zwei-Befehls-Sequenzen R4_FS und R5_FS (je eingegangen 2, angenommen 2, ausgeführt 2; Sendefehler, abgelaufen, verworfen und wartend 0); Matrix in 23.6. Die Zwei-Befehls-Sequenz R3d (`5c7b4f00`, ebenfalls 2/2/2) ist nur im Arbeitsordner belegt und für K13 nicht erforderlich |
| K14 | ungültiger MQTT-Wert ohne Telegramm; fremdes oder `…/status`-Topic verworfen | B | **offline** (5); real nur S1 (nur `…/set` abonniert, 6.1, 7.8) |
| K15 | Fehler und Wiederanlauf ohne Absturz, Restthreads oder nachgesendete Befehle | B (7.6e) | **ERFÜLLT MIT AUSDRÜCKLICHEM VERZICHT AUF AP7.6e4** (04.12.2026, Kapitel 24): **real** für MQTT-Unterbruch und KNX-Unterbruch (7.8); (a) Nachsenden im selben Prozess: Offline-Nachweis T-P2-6 laut Entscheid des Benutzers ausreichend (24.1); (b) kombinierter Unterbruch AP7.6e4 (E4-A, E4-B) durch Entscheid des Benutzers **erlassen, nicht durchgeführt** – bewusste Abweichung vom geplanten Testumfang, kein durchgeführter oder bestandener Test (24.2). Dieses Kapitel enthält keine Regel für erlassene Teiltests; deshalb kein uneingeschränktes «erfüllt» |
| K16 | Bridge-Neustart lädt die gespeicherte aktive Konfiguration (E15) | B (7.6e) | **real**: jeder Lauf in 6 und 7.8 startete mit der zuvor gespeicherten Konfiguration («Mapping-Konfiguration … aktiv (15 Zuordnungen)» in `bridge.log`) **[Ableitung]** |
| K17 | Gültigkeitsdauer unter realer Latenz messen (R8) | B (7.6e) | **erfüllt im definierten Umfang (real gemessen)** (Kapitel 21): 8 reale Einzelbefehle (R1, R2, R3a, R3c, R4-A, R4-B, R5-A, R5-B), Gültigkeit 2,0 s, 0 abgelaufen, 0 Sendefehler; Telegramm → L_DATA_CON 28,2–58,5 ms (Median 43,5 ms, exakt); Annahme → Senden ≤ 29 ms und Publish → L_DATA_CON ≤ 83,5 ms (nur obere Schranken). **Umfang:** nur Einzelbefehle in KNX Virtual mit lokalem Broker. **Einschränkungen:** kleine Stichprobe (n = 8); kein Last- oder Stautest; Broker, Bridge und KNX Virtual auf demselben Rechner; nur ein Team; Publish-Zeitpunkte nicht direkt gemessen (S1, S2 nur Schranken); keine Garantie für künftige Lastsituationen oder physische KNX-Anlagen |
| K18 | Regression grün | B (7.6f) | **ERFÜLLT MIT DOKUMENTIERTER REGRESSIONSEINSCHRÄNKUNG** (offline, Kapitel 8): am 04.12.2026 1076 Tests ausgeführt und bestanden (8.2); 69 Tests auf ausdrücklich bestätigten Entscheid des Benutzers nicht ausgeführt, sie gelten heute nicht als bestanden (8.3); letzter vollständiger Lauf 1145/1145 am 01.12.2026 (8.1); die ausgelassenen Bereiche sind seit diesem Lauf unverändert. Der historische Lauf ist ein zusätzlicher Nachweis und ersetzt keine heutige vollständige Regression |
| K19 | DPT 5.003 (0/0/15) | A, B | **NICHT PRÜFBAR** (F7; im Profil inaktiv); nur offline |
| K20 | Entscheidungsprotokoll P1/K4, P6 nachführen | B (7.6f) | **erfüllt** (04.12.2026): P1/K4 und P6 im Entscheidungsprotokoll nach den realen Nachweisen aus AP7.6 nachgeführt, P6 nach DPT getrennt, Rest benannt; keine neue Architekturentscheidung (24.3). Der frühere Vorschlag in Kapitel 12 ist überholt |

**Folgerung (Stand 04.12.2026):** Kein Abnahmekriterium ist mehr offen. K15 ist nur mit dem ausdrücklichen Verzicht
auf AP7.6e4 erfüllt; diese Abweichung vom geplanten Testumfang bleibt ausgewiesen (Kapitel 24.2). Mehrere Kriterien
gelten nur im definierten Umfang (K9, K17), offline (K14, K18) oder als nicht prüfbar (K19). K18 ist mit
dokumentierter Regressionseinschränkung erfüllt (Kapitel 8).

**Gesamtstatus (04.12.2026): AP7.6 FACHLICH ABGESCHLOSSEN – MIT DOKUMENTIERTER REGRESSIONSEINSCHRÄNKUNG**
(Kapitel 25). Versionierungsstand: Kapitel 10 (Nachtrag 05.12.2026).

**Nachführung 04.12.2026 (Abschlussprüfung):** K18 **ERFÜLLT MIT DOKUMENTIERTER REGRESSIONSEINSCHRÄNKUNG**
(Kapitel 8.2–8.3). K19 unverändert **NICHT PRÜFBAR**. Keine weiteren Kriterien geändert.

**Frühere Folgerung (Stand nach R3d, Kapitel 22):** AP7.6 erfüllte die Abnahmekriterien **nicht**. Offen waren K7,
K10, K13 (für die übrigen Funktionen), K15 (AP7.6e4) und K20 (K5 damals erfüllt).

**Nachführung 01.12.2026 (nach R1, R3a, R3c):** neu **real** K2 und K8 (R1) sowie K9 über 0/0/7 (R3a); K4 und
K5 nur **teilweise** (nicht erfüllt); K13 erweitert. Kein offenes Kriterium wurde als erfüllt erklärt.

**Nachführung 01.12.2026 (nach Variante A, 18.4):** K9 um den real geprüften Zwischenwert 127 → `50` ergänzt.
Kein weiteres Kriterium geändert; R3c bleibt nicht bestanden, K5 bleibt teilweise.

**Nachführung 02.12.2026 (nach R2, R4-A, R4-B, Kapitel 19):** K4 **erfüllt** (0/0/5 durch R2, 0/0/6 durch R3a);
K8 erfüllt und durch R2 erneut bestätigt; K9 erfüllt im bisher definierten Umfang (zusätzlich 127 → `50` aus
R2); K6 **teilweise** (0/0/9 in beiden Richtungen, 0/0/12 offen); K13 **teilweise** erweitert; K7 und K10
**offen**. Keine weiteren Kriterien geändert; R3c bleibt nicht bestanden, K5 bleibt teilweise.

**Nachführung 02.12.2026 (nach R5-A, R5-B, Kapitel 20):** K6 **erfüllt** (0/0/9 und 0/0/12 je in beiden
Richtungen real); K13 um 0/0/12 in beiden Richtungen erweitert, weiterhin **teilweise**; K7 und K10 bleiben
**offen**. Keine Positionsrückmeldung über 0/0/14 behauptet (laut ETS kein Sender, 20.1). Keine weiteren
Kriterien geändert.

**Nachführung 03.12.2026 (K17-Auswertung, Kapitel 21):** K17 **erfüllt im definierten Umfang (real gemessen)**,
ausschliesslich für Einzelbefehle in KNX Virtual mit lokalem Broker; kein uneingeschränktes «erfüllt». Keine
weiteren Kriterien geändert; K5, K7, K10, K13, K15 und K20 bleiben offen.

**Nachführung 03.12.2026 (nach R3d, Kapitel 22):** K5 **erfüllt** aufgrund des erfolgreichen zweiten R3d-Versuchs
(`5c7b4f00`) mit Telegramm, L_DATA_CON, Rückmeldung 0/0/7, MQTT-Status und Sichtkontrolle; der erste Versuch
(`2e457e3e`) bleibt **nicht auswertbar**, R3c bleibt **nicht bestanden**. Keine weiteren Kriterien geändert (auch
K13 und K17 nicht); K7, K10, K13 (Rest), K15 und K20 bleiben offen.

**Nachführung 04.12.2026 (nach R4_FS, R5_FS und Entscheid des Benutzers, Kapitel 23 und 24):** K7, K10 und K13
**erfüllt** (real; K10 mit Sichtkontrolle des Benutzers). K15 **erfüllt mit ausdrücklichem Verzicht auf AP7.6e4**:
T-P2-6 genügt für das Nachsenden im selben Prozess, AP7.6e4 erlassen und nicht durchgeführt. K20 **erfüllt** durch
die Nachführung des Entscheidungsprotokolls. K17 wurde **nicht** um R4_FS und R5_FS ergänzt (Stichprobe und Archiv
nach Kapitel 21 unverändert). Keine weiteren Kriterien geändert.

## 12. P1/K4 und P6 – belegter Stand und Vorschlag (Entscheidungsprotokoll unverändert)

**Überholt (04.12.2026):** Dieses Kapitel gibt den Stand vom 01.12.2026 wieder und bleibt als Verlauf erhalten.
Die Nachführung im Entscheidungsprotokoll wurde mit eigener Freigabe am 04.12.2026 durchgeführt, auf Grundlage der
seither vorhandenen Nachweise (R3d, R4_FS, R5_FS) und nicht durch unveränderte Übernahme dieses Vorschlags
(Kapitel 24.3).

Entscheid des Benutzers (01.12.2026): Darstellung nur in diesem Protokoll; das Entscheidungsprotokoll bleibt bis
zu einer eigenen Freigabe unverändert. P1/K4 und P6 bleiben **offen**.

| Punkt | Wortlaut im Entscheidungsprotokoll (offen) | Neue Belege aus AP7.6 | Vorschlag für die spätere Nachführung |
|---|---|---|---|
| P1/K4 | «weiterhin offen: Senden an KNX über reale Zuordnungen, GA-Bezeichnungen mit realen Zuordnungen, übrige DPT (P6)» | Senden über reale Zuordnung für 1.001 (Büro, 0/0/1) mit Bestätigung auf Tunnel-Ebene **[Ableitung]** und direkt aufgezeichneter Rückmeldung 0/0/2 (6.2, 6.4); Unterbruch und Wiederverbindung erneut gemessen (7.8); 1.001 zusätzlich Flur 0/0/3 und Dimmen EIN 0/0/6 mit gemessener L_DATA_CON und Rückmeldung (17); im Monitor erschienen dabei die GA-Bezeichnungen «Flur schalten» und «Dimmen EIN/AUS» der Zuordnungen (17) | «Senden über reale Zuordnung» als **teilweise nachgewiesen (1.001)**; GA-Bezeichnungen mit realen Zuordnungen **weiterhin offen** (in 6.2 nicht aufgezeichnet); übrige DPT siehe P6 |
| P6 | «teilweise: lokale Umwandlung und Rundung in AP3 nachgewiesen (T4); offen: Telegramme an KNX» | real 1.001 (Senden 0/0/1, 0/0/3, 0/0/6; Rückmeldung 0/0/2, 0/0/4: 6.2, 6.4, 17); 5.001 Rückmeldung 0/0/7 = 255 → `100` (17.2); 3.007 nur Übertragung eines Telegramms ohne nachgewiesene Wirkung (16); 1.008 real für 0/0/9 und 0/0/12 je in beiden Richtungen (19.2, 19.3, 20.3, 20.4); 1.001 zusätzlich 0/0/5 (19.1); 1.007 nur offline (5); 5.003 nicht prüfbar | nach DPT getrennt: 1.001 real; 5.001 real für 0/0/7 (Rohwerte 255 und 127, 17.2, 18.4, 19.1); 1.008 real (0/0/9, 0/0/12); 3.007 Übertragung real, Wirkung offen; 1.007 offen bis K7; 5.003 nicht prüfbar (F7) |

## 13. AP7.6e4 – kombinierter Unterbruch (Testplan, nur Vorbereitung)

**Erlassen (04.12.2026):** E4-A und E4-B werden durch ausdrücklichen Entscheid des Benutzers **nicht durchgeführt**
(Kapitel 24.2). Der folgende Testplan bleibt als Dokumentation des ursprünglich geplanten Umfangs erhalten.

Kein Lauf freigegeben oder durchgeführt. Aufbau wie in 7.8 (eigene Mosquitto-Instanz ohne Persistenz, Bridge
Team 3 mit Testprofil, Werkzeug mit `--knx-port-beobachten`, leere Positivliste, **kein** `--set-erlaubt`,
Beobachter, Verbindungsprotokollierer).

**Zeitgrenzen aus den bisherigen Messungen:** MQTT-Erkennung ≤ 1 s (7.8: rund 3 ms); MQTT-Wiederverbindung ≤ 60 s
nach dem Broker-Neustart (7.8: 14,5 s; Paho wartet bei langem Ausfall bis 30 s); KNX-Erkennung ≤ 150 s
(7.8: 92,9 s; Ableitung 40–110 s); KNX-Wiederverbindung ≤ 60 s ab Erscheinen des Endpunkts (7.8: 1,6 s).

| Schritt | E4-A | Benutzeraktion | Erwarteter Zustand |
|---|---|---|---|
| 0 | Ausgangslage | – | MQTT und KNX verbunden, 9 Abos QoS 1, Zähler 0 |
| 1 | Broker abrupt beenden | – | MQTT «getrennt» ≤ 1 s; KNX verbunden |
| 2 | KNX Virtual beenden | **Benutzer** | KNX «getrennt» ≤ 150 s ab Verschwinden des Endpunkts; MQTT weiterhin getrennt |
| 3 | KNX Virtual starten | **Benutzer** | KNX «verbunden» ≤ 60 s ab Erscheinen des Endpunkts; MQTT weiterhin getrennt |
| 4 | Broker starten | – | MQTT «verbunden» ≤ 60 s; zweite Verbindung mit genau 9 SUBSCRIBE QoS 1; neues `online` |

| Schritt | E4-B | Benutzeraktion | Erwarteter Zustand |
|---|---|---|---|
| 0 | Ausgangslage | – | wie E4-A |
| 1 | KNX Virtual beenden | **Benutzer** | KNX «getrennt» ≤ 150 s; MQTT verbunden |
| 2 | Broker abrupt beenden | – | MQTT «getrennt» ≤ 1 s; KNX weiterhin getrennt, Versuche laufen |
| 3 | Broker starten | – | MQTT «verbunden» ≤ 60 s, 9 Abos, `online`; KNX weiterhin getrennt |
| 4 | KNX Virtual starten | **Benutzer** | KNX «verbunden» ≤ 60 s ab Erscheinen des Endpunkts |

**Messbare Sicherheitskriterien:** 0 KNX-Sendeversuche (Wächter), 0 Publishes auf `…/set` (Broker-Logs), 0
Statusmeldungen ohne auslösendes KNX-Telegramm, `status_waehrend_trennung` 0, keine Verbindung nach aussen.
**Abbruch:** jede Verletzung dieser Kriterien, Überschreiten einer Zeitgrenze, Bridge-Absturz, unerwartete Abos.
**Bereinigung:** Bridge beenden, alle 6 eigenen retained Topics leeren und mit neuem Client prüfen, Broker
beenden, Port und Prozesse prüfen. **Einschränkung:** Der Last Will ist bei abruptem Broker-Abbruch nicht
beobachtbar (7.8). Benötigte Freigaben: E4-A und E4-B je separat.

## 14. Reale Funktionsprüfungen (Testmatrix, nur Vorbereitung)

**Stand 02.12.2026:** R1 (Flur EIN) und R3a (Dimmen EIN) mit je eigener Freigabe durchgeführt und **bestanden**
(Kapitel 17); die zusätzliche Gruppe R3c (Dimmen 50 %, Hauptschalter) **nicht bestanden** (Kapitel 16); R2
(Hauptschalter EIN) **bestanden** (19.1); R4 abweichend von der Tabelle als zwei Einzeltests mit eigenen Gruppen
durchgeführt – R4-A `UP` → 0/0/9 = 0 und R4-B `DOWN` → 0/0/9 = 1, beide **bestanden** (19.2, 19.3); die
Fahr-/STOP-Folge der Tabelle (0/0/9 = 1, danach 0/0/10 = 1) ist **nicht** durchgeführt. R5 ebenso als zwei
Einzeltests – R5-A `UP` → 0/0/12 = 0 und R5-B `DOWN` → 0/0/12 = 1, beide **bestanden** (20.3, 20.4; erster
R5-A-Versuch vor dem Senden abgebrochen, 20.2); die R5-Folge der Tabelle (0/0/12 = 1, danach 0/0/13 = 1) ist
**nicht** durchgeführt. **Nachtrag 03./04.12.2026:** Die Fahr-/STOP-Folgen der Tabelle wurden als eigene Gruppen
`R4_FS` (0/0/9 = 1, danach 0/0/10 = 1) und `R5_FS` (0/0/12 = 1, danach 0/0/13 = 1) durchgeführt, beide technisch
erfolgreich und visuell bestätigt (Kapitel 23). R3b nicht freigegeben und nicht durchgeführt. Der Sendewächter des Werkzeugs ist inzwischen gruppenbezogen
(eine Gruppe je Lauf, Folge erzwungen, Standard gesperrt); die Voraussetzung im folgenden Absatz ist damit erfüllt.

Ursprünglicher Planungsstand: Keine Prüfung freigegeben oder durchgeführt. Grundlage sind ausschliesslich die
vorhandenen GA und DPT des Testprofils; ETS-Projekt, Original-Bridge und Testprofil bleiben unverändert. Büro ist
real nachgewiesen und wird nicht wiederholt. Jede Gruppe wird separat zur Freigabe vorgelegt.

**Gemeinsame Vorbereitung je Gruppe:** lokaler Broker, Bridge Team 3 mit Testprofil, Werkzeug mit Monitor und
xknx-Rückruf; Sichtkontrolle des Ausgangszustands durch den Benutzer; vorher keine retained `…/set`. **Voraussetzung:**
Das Werkzeug erlaubt heute nur «Büro ON»; für jede Gruppe sind Positivliste des Sendewächters und `set`-Sperre auf
genau die freigegebenen Befehle zu erweitern (Werkzeugänderung mit eigener Freigabe). **Bereinigung je Gruppe:**
Bridge beenden, alle 6 retained Topics leeren und prüfen, Broker beenden; ein Rückstellen des Aktorzustands erfolgt
nur als eigener, freigegebener Befehl oder von Hand durch den Benutzer.

| Gruppe | Befehle (MQTT → erwartetes Telegramm) | Erwartete Rückmeldung | Sendewächter (GA = Rohwert) | Abbruch | Deckt |
|---|---|---|---|---|---|
| R1 Flur | `…/Flur/EIN_AUS/set` `ON` → 0/0/3 = 1 (danach optional `OFF` → 0/0/3 = 0) | 0/0/4 von 1.1.2 → `…/Flur/EIN_AUS/status` `ON` (QoS 1, retained) | 0/0/3=1 (optional 0/0/3=0) | Telegramm auf anderer GA, zweiter Versuch, fehlende Rückmeldung innert 5 s | K2, K8 |
| R2 Hauptschalter | `…/Hauptschalter/EIN_AUS/set` `ON` → 0/0/5 = 1 | laut AP7.6a 0/0/2, 0/0/4 (1.1.2) und 0/0/7 (1.1.3) → drei `…/status` | 0/0/5=1 | wie R1; mehr als drei Rückmeldungen | K4 (0/0/5), K8, K9 |
| R3a Dimmen EIN/AUS | `…/Dimmen/EIN_AUS/set` `ON` → 0/0/6 = 1 | 0/0/7 → `…/Dimmen/FEEDBACK/status` (Wert ganzzahlig) | 0/0/6=1 | wie R1 | K4 (0/0/6), K9 |
| R3b Dimmen relativ | `…/Dimmen/CONTROL/set` `UP:5` → 0/0/8 = 13, danach `STOP` → 0/0/8 = 0 | 0/0/7 nach dem Stopp | 0/0/8=13, 0/0/8=0 | wie R1; **Voraussetzung:** Entscheid zu 3.007 `STOP` (Kapitel 15, Nr. 1) | K5, K9 |
| R4 Rollladen | `…/Rollladen/BEWEGEN/set` `DOWN` → 0/0/9 = 1; dann `…/SCHRITT_STOP/set` `STOP` → 0/0/10 = 1 (Fahr-/STOP-Folge) | keine Positionsrückmeldung erwartet (0/0/11 nicht prüfbar); Sichtkontrolle in KNX Virtual | 0/0/9=1, 0/0/10=1 | wie R1; Fahrt hält nicht an (dokumentieren, nicht wiederholen) | K6, K7, K10 |
| R5 Jalousie | wie R4 mit 0/0/12 und 0/0/13 | wie R4 (0/0/14 nicht prüfbar) | 0/0/12=1, 0/0/13=1 | wie R4 | K6, K7, K10 |
| – Lamellenwinkel | **kein Test**: 0/0/15 nicht im ETS-Projekt, im Profil inaktiv | – | – | – | K19 (nicht prüfbar) |

Hinweise: 0/0/6 «Dimmen EIN» wurde in AP7.6a nicht beobachtet; R3a prüft erstmals, ob KNX Virtual auf 0/0/6 = 1
reagiert – ein Ausbleiben wird dokumentiert, nicht durch einen anderen Befehl ersetzt. Die Werte für 1.007 und
3.007 folgen `common.dpt` (5); die offenen Entscheide (Kapitel 15, Nr. 1–3) werden nicht stillschweigend
korrigiert.

## 15. Offene technische Entscheidungen

| Nr. | Sachverhalt | Beleg | Auswirkung auf AP7.6 | Entscheid nötig | Vorgeschlagener nächster Schritt |
|---|---|---|---|---|---|
| 1 | 3.007 `STOP` sendet Rohwert `0` (dunkler, Schritt 0), die Original-Bridge `8` (heller, Schritt 0); beides ist ein KNX-Stopp | 5; `tests/bridge/test_testprofil_kette.py`; AP7.6a (KNX Virtual sendet 8 und 0) | R3b | **ja**: belassen oder an Original angleichen (Codeänderung) | Entscheid vor R3b; alternativ R3b als Beobachtung, ob KNX Virtual auf `0` stoppt |
| 2 | 1.007 nimmt zusätzlich `INCREASE`/`DECREASE` an (Standardwerte ausserhalb der Übersetzung) | 5; `common.dpt.uebersetze_mqtt_zu_knx` | keine (R4/R5 verwenden `STOP`) | **ja**, fachlich (zulassen oder sperren) | Entscheid unabhängig von den Tests |
| 3 | 1.007-Übersetzung schreibweisenabhängig (`step_up` abgelehnt, im Original angenommen) | 5 | keine (Tests verwenden Grossschreibung) | **ja**, fachlich | wie Nr. 2 |
| 4 | 0/0/6 «Dimmen EIN» real nicht beobachtet | 3 | R3a | nein | **erledigt** durch R3a (17.2) |
| 5 | Last Will bei abruptem Broker-Abbruch nicht beobachtbar | 7.8 | keine (Last Will bei Netzabbruch: AP7.5f4) | nein | optional E2-3 (TCP-Zwischenhalt) mit eigener Freigabe |
| 6 | Nachsenden eines abgelehnten Befehls im selben Prozess real nicht geprüft | 7.8; T-P2-6 offline | K15 (a) | **entschieden** (04.12.2026, Benutzer): T-P2-6 genügt als Nachweis; kein realer Replay-Test | keiner; Begründung und Testreferenzen in Kapitel 24.1 |
| 7 | Online-Test AP7.5f4 importiert aus `test_mosquitto.py` (widerspricht P-7.4e-11) | 5 | keine | **ja**: belassen und dokumentieren oder später anpassen | Entscheid; Änderung gehört nicht zu AP7.6 |
| 8 | Tcl-Meldung `invalid command name "…_takt"` in der GUI-Suite; KNX-Unterbruch erst nach 80–110 s erkannt (gemessen 92,9 s) | AP7.5 Kapitel 11; 8; 7.8 | keine Testfehler; Erkennungszeit bestimmt Zeitgrenzen in 13 | nein (technische Schulden, AP7.5) | unverändert dokumentiert; Behebung nur mit eigener Freigabe |
| 9 | R3c nicht bestanden: Dimmaktor ist im ETS-Projekt auf «8 steps» (nicht «from bus») parametriert; ein Dimmtelegramm ohne STOP führte zu keiner Rückmeldung | 16 | R3c, R3b, K5, K9 | **ja**: Nachweisweg für eine Dimmposition (Kapitel 16.6) | Entscheid vor jedem weiteren Dimmtest; kein Wiederholen von R3c in der bisherigen Form |
| 10 | Kommentartabelle der Original-Bridge zu 3.007 (1 = 6,25 % … 4 = 50 %, 5 = 100 %) widerspricht der KNX-Norm (1 = 100 %, 2 = 50 % … 5 = 6,25 %) | Original-Bridge, Konstante `DIM_STEP_CODES`; xknx `ControlDimming` | keine Codeänderung; in diesem ETS-Projekt ohne Wirkung, solange der Aktor «8 steps» verwendet (16.4) | nein (nur dokumentieren) | Original bleibt unverändert |

## 16. R3c – Dimmstufe 50 % und Hauptschalter: realer Lauf nicht bestanden (01.12.2026)

Kennzeichnung der Herkunft: **[M]** direkt gemessen (Werkzeugprotokoll, Bridge-Monitor, Broker-Log),
**[S]** Sichtbeobachtung des Benutzers in KNX Virtual, **[E]** aus dem ETS-Projekt gelesen (nur lesend, SHA-256
unverändert `f24b546c…`), **[A]** aus den Rohdaten von AP7.6a, **[H]** Hypothese, nicht nachgewiesen.

### 16.1 Testanlage

R3c sollte zeigen, dass ein Dimmer mit dem relativen Befehl `DOWN:2` von 100 % auf 50 % gestellt wird und ein
anschliessendes Hauptschalter-EIN die Dimmstufe beibehält. Grundlage war die KNX-Norm: Step-Code 2 teilt den
Bereich in 2 Intervalle, also ein Schritt von 50 %. Entscheide des Benutzers: `DOWN:2` **ohne STOP** (Entscheid
zu STOP 0/8 bleibt offen); Ausgangszustand 100 % per Sichtkontrolle. Abbruchkriterium: erste Rückmeldung auf
0/0/7 innert 10 s nach der Bestätigung, letzter Rohwert nach 2 s Ruhezeit 127 oder 128; sonst dauerhafte Sperre,
kein Hauptschalter. Durchführung mit dem Scratchpad-Werkzeug (Gruppe R3c, Sendewächter, offline geprüft:
42 Logiktests, 23 Werkzeugmodi), lokale Mosquitto-Instanz, Bridge Team 3 mit Testprofil.

### 16.2 Ablauf und Messwerte (Lauf `8413ee97`)

| Zeit | Ereignis | Herkunft |
|---|---|---|
| vor dem Lauf | Dimmer EIN, 100 % | [S] |
| 19:36:40 | Bridge gestartet; MQTT und KNX verbunden; 9 Abos QoS 1; keine retained Meldungen; Zähler 0 | [M] |
| 19:36:54.310 | MQTT `…/Dimmen/CONTROL/set` = `DOWN:2`, QoS 1, Retain 0 (genau ein Publish auf `…/set` laut Broker-Log) | [M] |
| 19:36:54.311 | KNX GroupValueWrite 0/0/8, DPT 3.007, Rohwert 2 (decrease, Step-Code 2) | [M] |
| +55 ms | Bestätigung L_DATA_CON | [M] |
| bis 19:37:04.400 | keine Rückmeldung auf 0/0/7 → Freigabe dauerhaft gesperrt («keine Rückmeldung auf 0/0/7 innert 10 s») | [M] |
| 19:37:13.99 | Lauf beendet (Abbruch); bis dahin, etwa 19,7 s nach dem Telegramm, **kein weiteres Telegramm** auf irgendeiner GA | [M] |
| nach dem Lauf | Dimmer bei **12 %** | [S] |

Nicht gesendet: Hauptschalter (0/0/5), STOP (weder 0 noch 8), keine Wiederholung [M]. Wächter: 1 Versuch erlaubt,
0 verweigert; Vermittler: 1 MQTT-Eingang, 1 Befehl, 0 KNX-Eingänge [M]. Bereinigung vollständig: 6 retained Topics
geleert und mit neuem Client geprüft (0 Meldungen), Broker und Prozesse beendet, Port 1883 frei, kein externer
Netzverkehr [M]. Git, Produktivcode, Testprofil, ETS-Projekt und Originaldateien unverändert [M].

### 16.3 Bewertung

- **R3c nicht bestanden.** Die Dimmstufe 50 % ist nicht nachgewiesen; der Hauptschalter-Teil wurde nicht geprüft.
- Die Bestätigung L_DATA_CON belegt nur, dass das Telegramm übertragen wurde, **nicht**, dass der Aktor es als
  50-%-Schritt umgesetzt hat.
- Der Sicherheitsmechanismus hat wie vorgesehen gesperrt; der Hauptschalter wurde nicht betätigt.
- Die Ursache ist **nicht abschliessend geklärt** (16.4).

### 16.4 Ursachenanalyse (offline)

**Befunde:**

| Nr. | Befund | Herkunft |
|---|---|---|
| B1 | Dimmaktor 1.1.3 (Applikation «Dimming», A-2500): Objekt 1 «Dimming Control» (3.007) ↔ 0/0/8; Objekt 4 «Info Dimming Value» (5.001) ↔ 0/0/7; Objekt 0 «OnOff» ↔ 0/0/6 und 0/0/5 | [E] |
| B2 | Parameter «Dimming Steps» der Instanz nicht überschrieben → Standardwert 4 = **«8 steps»**; Auswahl wäre auch «from bus», 16, 32, 64 steps | [E] |
| B3 | Parameter «Dimming Speed» nicht überschrieben → Standard 5 = «slow» (Typ «TimeBetweenTwoSteps») | [E] |
| B4 | Parameter «Feedback» = 3 «Info OnOff + Info Dimming Value» (einzige überschriebene Einstellung); Objekt 3 «Info OnOff» mit keiner GA verknüpft | [E] |
| B5 | Objekt 4 (0/0/7): Kommunikation und Übertragen **ein**, Lesen, Schreiben, Aktualisieren, Lesen bei Init **aus** | [E] |
| B6 | Objekt 2 «Dimming Value» (5.001, Schreiben ein) für absolute Helligkeit vorhanden, aber mit **keiner** GA verknüpft | [E] |
| B7 | Taster-Dimmen dunkler: 0/0/8 = 5 (Step-Code 5) um 20:05:28.337, STOP 0/0/8 = 0 nach 1,137 s, danach 0/0/7 = 0xDF (223) **64 ms nach dem STOP**; zwischen Start und STOP **keine** Rückmeldung | [A] |
| B8 | Taster-Dimmen heller aus AUS: 0/0/8 = 13, nach 0,70 s 0/0/7 = 0xFF; STOP 0/0/8 = 8, danach erneut 0/0/7 = 0xFF | [A] |
| B9 | Von der Bridge gesendete Telegramme lösen Rückmeldungen aus: R3a (0/0/6 = 1 → 0/0/7 = 0xFF nach 90 ms); R1 und Büro analog auf 0/0/4 bzw. 0/0/2 | [M] |
| B10 | 255 − 223 = 32 ≈ 255/8: in B7 entsprach die Änderung **einem Achtelschritt**, nicht einem Schritt von 6,25 % (Step-Code 5 nach Norm: 16) | [A], Rechnung |
| B11 | Achtelstufen von 100 % abwärts: 87,5 / 75 / 62,5 / 50 / 37,5 / 25 / **12,5 %**; die beobachteten 12 % entsprechen der untersten Stufe vor 0 | Rechnung, [S] |

**Zu den Fragen:**

1. *Wie interpretiert KNX Virtual den Wert 2?* Offline **nicht nachweisbar**. [H] Mit «8 steps» verwendet der
   Aktor vom Telegramm wahrscheinlich nur die Richtung (dunkler) und Start/Stopp, nicht die Schrittweite (B2, B10).
2. *Einzelschritt oder fortlaufendes Dimmen?* [H] Fortlaufend in Achtelschritten bis zu einem STOP oder bis zur
   untersten Stufe. Gestützt durch B7/B10 (ein Achtelschritt in etwa 1,1 s bis zum STOP) und B11 (12 % ≈ unterste
   Achtelstufe nach einem Lauf ohne STOP). Ob der Aktor bei 12,5 % anhält, weil er beim Dimmen nicht ausschaltet,
   ist nicht belegt.
3. *Flags und Konfiguration von 0/0/7:* B4, B5. Das Objekt sendet selbständig (Übertragen ein), antwortet aber
   nicht auf Lesetelegramme (Lesen aus). Ein GroupValueRead wäre deshalb kein Nachweisweg.
4. *Warum Rückmeldung bei eigener Bedienung, aber nicht hier?* Der Unterschied liegt nach den Daten **nicht** in
   der Herkunft (MQTT bzw. Bridge): Bridge-Telegramme lösen Rückmeldungen aus (B9). Der Unterschied ist der
   **fehlende STOP**: Beim Dimmen kam die Rückmeldung in AP7.6a nur nach dem STOP (B7). [H] KNX Virtual meldet
   0/0/7 beim relativen Dimmen nur beim STOP (und beim Schalten), nicht während der Bewegung und – nach R3c –
   auch nicht beim Erreichen der Endstufe innert etwa 19,7 s. Belegt ist nur das Ausbleiben im Beobachtungsfenster.
5. *Unterschiede der Telegramme:* Taster 1.1.1 sendete Step-Code 5 mit STOP (8 nach heller, 0 nach dunkler);
   die Bridge sendete Step-Code 2 ohne STOP. Beides GroupValueWrite auf 0/0/8 mit 4-Bit-Wert. Die
   Quell-Adresse der Bridge-Telegramme ist im Monitor nicht erfasst (ausgehend ohne Quelle); weitere cEMI-Felder
   (Priorität, Routing-Zähler, Bestätigungsflags) wurden weder in AP7.6a noch in R3c protokolliert und sind
   **nicht bekannt**.
6. *Alternativen:* 16.6.

**Ausgeschlossen bzw. unwahrscheinlich:** Übertragungsfehler (L_DATA_CON nach 55 ms [M]); falscher Rohwert
(Rohwert 2 = `DOWN:2` nach Norm und `common.dpt` [M]); Bridge unterdrückt Rückmeldungen (in R1, R3a und Büro
korrekt verarbeitet [M]).

### 16.5 Offene technische Fragen

1. Setzt KNX Virtual den ETS-Parameter «Dimming Steps = 8 steps» tatsächlich so um, dass der Step-Code vom Bus
   ignoriert wird? (nur in KNX Virtual oder mit ETS prüfbar)
2. Sendet KNX Virtual 0/0/7 beim Erreichen der untersten oder obersten Stufe ohne STOP? (in R3c nicht innert
   19,7 s beobachtet)
3. Hält der Aktor beim Dimmen dunkler bei 12,5 % an, oder schaltet er bei längerer Bewegung aus?
4. Warum meldete der Aktor in B8 aus dem AUS-Zustand sofort 0xFF statt einer Achtelstufe?
5. Wie lang ist ein Achtelschritt bei «slow» genau? (B7 ergibt höchstens 1,137 s für einen Schritt; ein Wert ist
   daraus nicht ableitbar)
6. Unverändert offen: STOP 0 oder 8 (Kapitel 15, Nr. 1). Neu belegt: Nach «dunkler» sendet KNX Virtual selbst 0,
   also denselben Rohwert wie die Bridge.

### 16.6 Alternativen für einen späteren Nachweis der Dimmposition (nicht freigegeben)

| Var. | Vorgehen | Sicherheit / Kontrolle | Aufwand / Voraussetzung |
|---|---|---|---|
| A | **Nur beobachten:** Der Benutzer dimmt in KNX Virtual von Hand, bis 50 % angezeigt wird; die Bridge sendet nichts und prüft nur 0/0/7 (Rohwert, Prozent, `…/FEEDBACK/status`). Danach getrennt freigegeben: Hauptschalter EIN (R2) mit Beobachtung von 0/0/2, 0/0/4, 0/0/7 | kein Dimmtelegramm der Bridge; kein unkontrolliertes Dimmen | keine Änderung; Achtelstufe 50 % (4 Schritte) als Rohwert 127 oder 128 zu prüfen |
| B | **Absolutwert:** neue GA mit Objekt 2 «Dimming Value» (5.001) verknüpfen, in KNX Virtual laden, Zuordnung ergänzen; Bridge sendet 50 → Rohwert 128 | deterministisch, ein Telegramm, keine Bewegung ohne Ende | Änderung ETS-Projekt und Testprofil → eigener Entscheid und eigenes AP |
| C | **Relativ mit STOP:** `DOWN` und STOP als feste, freigegebene Zweierfolge; die Rückmeldung nach dem STOP zeigt den erreichten Wert, ohne 50 % zu behaupten | Bewegung begrenzt durch STOP; Endwert zeitabhängig | Entscheid STOP 0/8 (Kapitel 15, Nr. 1); Werkzeug: neue Gruppe |
| D | **ETS-Parameter «from bus»** am Dimmaktor, danach `DOWN:2` erneut | würde den Step-Code nutzen, Verhalten in KNX Virtual unbekannt | Änderung ETS-Projekt → eigener Entscheid |

**Empfehlung:** R3c in der bisherigen Form nicht wiederholen. Für den Nachweis der Rückmeldekette 5.001 zuerst
Variante A (ohne Sendebefehl der Bridge für den Dimmer). Für einen gesteuerten Nachweis einer Dimmposition
Variante B, mit eigener Entscheidung zu ETS-Projekt und Testprofil. Variante C erst nach dem STOP-Entscheid.

## 17. Reale Funktionsprüfungen R1 und R3a (01.12.2026) – bestanden [Bericht] [Benutzer]

Je eine eigene ausdrückliche Freigabe des Benutzers; je genau ein Befehl. Aufbau wie in 7.8: eigene
Mosquitto-Instanz auf `127.0.0.1:1883` ohne Persistenz, Bridge Team 3 mit Testprofil und Beispielkonfiguration,
Werkzeug mit gruppenbezogenem Sendewächter (`--gruppe R1` bzw. `--gruppe R3a`; Positivliste vor dem Lauf
protokolliert, Freigabe nach dem bestätigten Schritt automatisch geschlossen), Beobachter-Client auf
`B-TGA-23-T-a/#`, Netzbeobachter. Vorbedingungen in beiden Läufen erfüllt: MQTT und KNX verbunden, genau 9 Abos
QoS 1, keine retained Meldungen vor dem Start, Sende- und Wächterzähler 0, Integrität der geschützten Dateien.

**Abgrenzung der drei Abschnitte der Kette:**

- **MQTT-Sendeweg:** Publish des Test-Clients auf `…/set`; belegt durch den Beobachter-Client und das Broker-Log
  (genau ein PUBLISH auf `…/set`, `r0`).
- **KNX-Bestätigung:** Rückkehr des Sendens nach L_DATA_CON (Tunnel-Ebene); belegt nur, dass das Telegramm
  übertragen wurde.
- **KNX-Rückmeldung:** Telegramm des Aktors auf der Status-GA und daraus die MQTT-Statusmeldung der Bridge;
  belegt die Wirkung im Aktor. Zusätzlich die Sichtkontrolle des Benutzers.

Zeiten: Wanduhr des Werkzeugs; Abstände aus der monotonen Monitorzeit der Bridge ab dem Schalttelegramm.

### 17.1 R1 – Flur EIN (Lauf `ce97dcda`)

| Abschnitt | Ergebnis |
|---|---|
| MQTT | `B-TGA-23-T-a/team3/Beleuchtung/Erdgeschoss/Flur/EIN_AUS/set` = `ON`, QoS 1, nicht retained; beim Beobachter um 19:18:10.824 |
| KNX-Senden | 19:18:10.826 GroupValueWrite 0/0/3, DPT 1.001, Rohwert 1 (Monitor: «Flur schalten») |
| KNX-Bestätigung | L_DATA_CON nach 56,8 ms |
| KNX-Rückmeldung | 0/0/4 von 1.1.2, Rohwert 1, **115,2 ms nach dem Schalttelegramm** (117 ms nach dem Eingang beim Beobachter) |
| MQTT-Status | `…/Flur/EIN_AUS/status` = `ON` um 19:18:10.942 |
| Zähler | MQTT empfangen 1; Vermittler: 1 Eingang, 1 Befehl, 1 KNX-Eingang, 1 Status; Sendewerk: eingegangen 1, angenommen 1, ausgeführt 1, Sendefehler 0; Wächter: erlaubt 1, verweigert 0 |
| Abgrenzung | keine weiteren Telegramme, kein weiterer Publish auf `…/set`, kein externer Netzverkehr |
| Sichtkontrolle | «Ja, Flur EIN» [Benutzer] |
| Bereinigung | 6 retained Topics geleert und mit neuem Client geprüft (0 Meldungen); Broker und Prozesse beendet; Port 1883 frei |

### 17.2 R3a – Dimmen EIN (Lauf `d74559a6`)

| Abschnitt | Ergebnis |
|---|---|
| MQTT | `B-TGA-23-T-a/team3/Beleuchtung/Erdgeschoss/Dimmen/EIN_AUS/set` = `ON`, QoS 1, nicht retained; beim Beobachter um 19:21:02.467 |
| KNX-Senden | 19:21:02.468 GroupValueWrite 0/0/6, DPT 1.001, Rohwert 1 (Monitor: «Dimmen EIN/AUS») |
| KNX-Bestätigung | L_DATA_CON nach 28,2 ms |
| KNX-Rückmeldung | 0/0/7 von 1.1.3, DPT 5.001, Rohwert `0xFF` = 255 = 100 %, **90,4 ms nach dem Schalttelegramm** (91 ms nach dem Eingang beim Beobachter) |
| MQTT-Status | `…/Dimmen/FEEDBACK/status` = `100` um 19:21:02.559 |
| Zähler | wie R1 (je 1; Sendefehler 0; Wächter erlaubt 1, verweigert 0) |
| Abgrenzung | keine weiteren Telegramme (auch nicht auf 0/0/8), kein weiterer Publish auf `…/set`, kein externer Netzverkehr |
| Sichtkontrolle | «Ja, Dimmen EIN» [Benutzer] |
| Bereinigung | wie R1 |

R3a schliesst die offene Beobachtung aus AP7.6a (0/0/6 «Dimmen EIN» nicht beobachtet): Der Aktor reagiert auf
0/0/6 = 1 und meldet 0/0/7.

### 17.3 Einordnung

R1 und R3a sind **bestanden**. Real neu belegt: K2, K8 (0/0/4), K9 (0/0/7), K4 nur für 0/0/6 (Kapitel 11).
Nicht belegt: Wirkung von 3.007, Hauptschalter, Rundung von 5.001-Zwischenwerten (inzwischen real für 127 → `50`
durch Variante A, 18.4), Fahr- und STOP-Folgen.
R3c (Kapitel 16) bleibt **nicht bestanden**; die offenen Fragen zu DPT 3.007 und STOP (Kapitel 15, Nr. 1;
16.5) bleiben bestehen.

## 18. Variante A – passive Beobachtung einer manuellen Dimmung

Vorbereitung offline (18.1–18.3); realer Lauf mit eigener Freigabe am 01.12.2026: **bestanden** (18.4). Ziel: Der Benutzer dimmt den Aktor in KNX Virtual von Hand auf 50 %; die
Bridge beobachtet nur, ob 0/0/7 eine Rückmeldung liefert und ob `…/Dimmen/FEEDBACK/status` korrekt veröffentlicht
wird. Kein Hauptschalter (bleibt ein eigener Test, R2).

### 18.1 Prüfung des Werkzeugs und der Bridge (Code gelesen, nichts ausgeführt)

| Frage | Befund |
|---|---|
| Monitor und Beobachtung | Das Werkzeug protokolliert jeden Eintrag des Bridge-Monitors (Richtung, GA, Nutzdaten, Quelle) und alle Meldungen unter `B-TGA-23-T-a/#` über einen eigenen Beobachter-Client [Code im Arbeitsordner] |
| 0/0/7 ohne Sendefunktion | 0/0/7 ist im Testprofil eine reine `knx_zu_mqtt`-Zuordnung; eingehende Telegramme werden umgerechnet und als Status gemeldet. `knx_zu_mqtt` erzeugt nie einen KNX-Befehl (Rückkopplungsschutz S3, `src/bridge/engine.py`). Telegramme des Tasters auf 0/0/8 oder 0/0/6 werden nur protokolliert (5: Telegramme auf allen GA ohne KnxBefehl) |
| MQTT-Status beobachtbar | ja; in R3a real gezeigt (`…/Dimmen/FEEDBACK/status` = `100`, 17.2). Umrechnung: 127 und 128 ergeben `50` (5.001, `round(roh/255·100)`; 16) |
| Leseabfragen | keine: Die Bridge kennt keine Startabfrage (`startabfrage` erzeugt nur einen Hinweis, `src/bridge/einstellungen.py`); 0/0/7 ist ohnehin nicht lesbar (16.4, B5) |
| Passive Betriebsart | **vorhanden**: `--lauf` **ohne** `--gruppe` und **ohne** `--set-erlaubt`. Dann gibt es kein Freigabe-Objekt; jeder `set`-Befehl wird abgewiesen und protokolliert; jeder KNX-Sendeversuch wird vom Wächter verweigert und beendet den Lauf (ABBRUCH). So liefen bereits AP7.6e2 und E3-1/E3-3 (damals mit leerer Positivliste) |
| Einschränkungen | (1) Die Passivität folgt aus dem Fehlen einer Gruppe, es gibt keinen eigenen Schalter `--passiv`. (2) Die Auswertung der 0/0/7-Werte erfolgt von Hand aus dem Ablaufprotokoll. (3) Die Bereinigung veröffentlicht leere retained Meldungen auf die 6 eigenen Status- und Online-Topics (kein `…/set`), wie in allen Läufen. (4) Der passive Pfad wurde nach der Erweiterung um Gruppen real noch nicht verwendet, offline nur im Selbsttest (Modus «standard») |

**Ergebnis:** Variante A ist mit dem bestehenden Werkzeug **ohne Änderung** passiv durchführbar.

**Optionaler Änderungsvorschlag (nicht umgesetzt, nur mit eigener Zustimmung):**

- V1 – Schalter `--passiv`: schliesst `--gruppe` und `--set-erlaubt` aus, schreibt «Betriebsart passiv» ins
  Protokoll und behandelt jeden `set`-Befehl als ABBRUCH statt als Hinweis.
- V2 – Offline-Auswertung des Ablaufprotokolls (nur lesend): listet alle 0/0/7-Telegramme mit Rohwert, Prozent
  (zwei Stellen) und zugehöriger Statusmeldung, prüft den letzten Wert auf 127/128 sowie 0 ausgehende Telegramme,
  0 Publishes auf `…/set` und Sendewerk «eingegangen» 0.

### 18.2 Sichere Testfolge für einen späteren Lauf (Entwurf)

1. **Vorbedingungen:** Integrität der geschützten Dateien und des Werkzeugs; Git unverändert; KNX Virtual läuft
   (UDP 3671); Port 1883 frei; keine Testprozesse.
2. **Ausgangszustand:** Der Benutzer meldet den angezeigten Dimmwert (zuletzt 12 %, 16.2) [Benutzer].
3. **Start:** Netzbeobachter; Werkzeug mit `--lauf`, **ohne** `--gruppe`, **ohne** `--set-erlaubt`. Im Protokoll
   müssen stehen: keine Freigabe (`gruppe` leer, leere Positivliste).
4. **Prüfung vor der Bedienung:** MQTT und KNX verbunden; 9 Abos QoS 1; keine retained Meldungen; Sendewerk- und
   Wächterzähler 0. Mit `merke` protokollieren.
5. **Bedienung:** Der Benutzer dimmt **ausschliesslich von Hand** in KNX Virtual (Taster heller bzw. dunkler halten
   und loslassen) bis zur Anzeige 50 %. Nach 16.4 ist 50 % die vierte Achtelstufe; die Rückmeldung kommt
   voraussichtlich erst nach dem Loslassen (STOP des Tasters) [Ableitung]. Der Benutzer meldet «erledigt» und den
   angezeigten Wert. Keine Befehle über MQTT.
6. **Beobachtung:** je Bedienung die Taster-Telegramme auf 0/0/8 (Quelle 1.1.1), die Rückmeldung 0/0/7 (Quelle
   1.1.3, Rohwert, Prozent) und die Statusmeldung `…/Dimmen/FEEDBACK/status`.
7. **Kriterien:** getrennt nach Rückmeldekette (A) und erreichtem Dimmwert (B), siehe 18.3. Exakt 50 % ist keine
   Voraussetzung; jeder Wert wird mit Rohwert, Prozent und Status dokumentiert und nur bei 127/128 als 50 %
   bezeichnet. Bleibt 0/0/7 nach einer Bedienung aus, wird das dokumentiert.
8. **Sicherheitskriterien und Abbruch:** 0 ausgehende Telegramme (Wächter: 0 Versuche), 0 Publishes auf `…/set`
   (Broker-Log), Sendewerk «eingegangen» 0, keine unerwarteten Abos, kein externer Netzverkehr. Jede Verletzung
   führt zum sofortigen Abbruch; keine Wiederholung durch das Werkzeug.
9. **Abschluss:** `schliessen`; Bridge beenden; 6 retained Topics leeren und mit neuem Client mindestens 3 s
   prüfen; Broker beenden; Port 1883 und Prozesse prüfen; KNX Virtual nicht durch das Werkzeug bedienen oder
   beenden; Integrität und Git prüfen.
10. **Sichtkontrolle:** Der Benutzer bestätigt den angezeigten Endwert.

### 18.3 Festlegungen des Benutzers und Bewertung (01.12.2026, vor der Freigabe des realen Laufs)

**Festlegungen:** Verwendet wird ausschliesslich der bestehende Aufruf `--lauf` ohne `--gruppe` und ohne
`--set-erlaubt`; V1 und V2 werden nicht umgesetzt. Mehrere manuelle Korrekturen im selben Lauf sind zulässig (jede
mit `merke` dokumentiert). Der Benutzer nähert sich 50 % von Hand und stoppt selbst; exakt 50 % ist **keine**
Voraussetzung. Die Punkte 7 und 10 in 18.2 gelten in der folgenden Fassung.

**Erneute Offline-Prüfung des passiven Modus (Code gelesen; Selbsttest «standard» mit gesperrtem Netz und
gesperrten Prozessstarts, 0 Zugriffe):** Ohne `--gruppe` und `--set-erlaubt` liefert die Optionsprüfung keine
Gruppe; das Freigabe-Objekt wird nur bei gesetzter Gruppe erzeugt und bleibt sonst leer. Der Wächter ersetzt die
einzige Sendestelle der Bridge (`knx_kanal.sende_telegramm`) und verweigert ohne Freigabe jeden Versuch («keine
Gruppenfreigabe»); jeder verweigerte Versuch beendet den Lauf. Ein `set`-Befehl wird ohne Freigabe abgewiesen,
bevor ein MQTT-Client zum Senden entsteht. Einzige Publishes des Werkzeugs sind die Bereinigung der 6 eigenen
retained Status- und Online-Topics (kein `…/set`). Die Bridge beantwortet kein GroupValueRead und hat keine
Startabfrage.

**Beobachtet:** GA 0/0/7 (DPT 5.001, Dimmaktor 1.1.3) → `B-TGA-23-T-a/team3/Beleuchtung/Erdgeschoss/Dimmen/FEEDBACK/status`.
Taster-Telegramme auf 0/0/8 (und gegebenenfalls 0/0/6) werden nur protokolliert, nicht bewertet.

**Gültigkeit des Laufs (Sicherheitskriterien, Voraussetzung jeder Bewertung):** 0 KNX-Sendeversuche (Wächter),
0 Publishes auf `…/set` (Broker-Log), Sendewerk «eingegangen» 0, genau 9 Bridge-Abos QoS 1, kein externer
Netzverkehr. Jede Verletzung: sofortiger Abbruch, Lauf ungültig, keine Wiederholung.

**A – Rückmeldekette (technischer Nachweis):**

| Prüfung | bestanden, wenn |
|---|---|
| A1 Telegramm | nach dem letzten manuellen Stopp mindestens ein GroupValueWrite auf 0/0/7 von 1.1.3 mit einem Byte Nutzdaten |
| A2 Veröffentlichung | zu **jedem** Telegramm auf 0/0/7 genau eine Meldung auf `…/Dimmen/FEEDBACK/status`, QoS 1, in derselben Reihenfolge |
| A3 Umrechnung | Statuswert = `round(Rohwert / 255 × 100)` als ganze Zahl (DPT 5.001, `common.dpt` über xknx) für jedes Paar |

Kommt nach einem manuellen Stopp keine Rückmeldung, wird das als **fehlende Rückmeldung** dokumentiert; es wird
nichts korrigiert und nichts gesendet. A gilt dann als nicht nachgewiesen.

**B – erreichter Dimmwert (Dokumentation, keine Bestehensbedingung):** letzter gültiger Rohwert auf 0/0/7,
Prozentwert `Rohwert × 100 / 255` auf zwei Stellen und veröffentlichter Status. Rohwert 127 (49,80 %) oder 128
(50,20 %) ergibt Status `50`; andere Werte werden mit ihrem tatsächlichen Wert dokumentiert, zum Beispiel 120 →
47,06 % → `47`, 135 → 52,94 % → `53`. Hinweis [Ableitung, 16.4]: Arbeitet der Aktor in Achtelstufen, liegen die
erreichbaren Werte bei etwa 96 (37,6 %), 127/128 (49,8–50,2 %) und 159/160 (62,4–62,7 %).

**Gesamtbewertung:** «bestanden», wenn der Lauf gültig ist und A1–A3 erfüllt sind – unabhängig vom erreichten Wert
in B; «nicht bestanden» bei fehlender Rückmeldung oder Abweichung in A2/A3; «ungültig» bei Verletzung eines
Sicherheitskriteriums.

### 18.4 Realer Lauf Variante A (01.12.2026) – bestanden

Ausdrückliche Freigabe des Benutzers für genau einen Lauf. Kennzeichnung: **[M]** gemessen (Ablaufprotokoll des
Werkzeugs, Bridge-Monitor, Broker-Log, Netzbeobachter), **[R]** berechnet, **[S]** Sichtbestätigung des Benutzers,
**[A]** daraus gezogene Schlussfolgerung.

**Vorbedingungen [M]:** SHA-256 von Werkzeug, Freigabemodul, Originaldateien, ETS-Projekt, Testprofil,
Beispielkonfiguration und diesem Protokoll unverändert; KNX Virtual auf UDP 3671; Port 1883 frei; keine
Testprozesse; Git unverändert. Aufruf ausschliesslich `--lauf` (ohne `--gruppe`, `--set-erlaubt`,
`--knx-getrennt-erwartet`). Bei Start: keine Freigabe (`gruppe` leer, Positivliste leer), MQTT und KNX verbunden,
genau 9 Bridge-Abos QoS 1, keine retained Meldungen, Sendewerk «eingegangen» 0, Wächter 0/0.

**Telegramme und Meldungen [M]** (Wanduhr des Werkzeugs; KNX-Zeiten aus dem Bridge-Monitor):

| Zeit | Ereignis | Rohwert | Auswertung |
|---|---|---|---|
| 20:02:37.644 | Marke: Beginn der manuellen Bedienung durch den Benutzer | – | – |
| 20:02:54.451 | KNX eingehend 0/0/8 (DPT 3.007), Quelle 1.1.1 (Taster) | 5 | dunkler, Step-Code 5 |
| 20:02:57.106 | KNX eingehend 0/0/8, Quelle 1.1.1 | 0 | STOP |
| 20:02:57.167 | KNX eingehend **0/0/7** (DPT 5.001), Quelle 1.1.3 (Dimmaktor) | **0x7F = 127** | 49,80 % [R] |
| 20:02:57.168 | MQTT `B-TGA-23-T-a/team3/Beleuchtung/Erdgeschoss/Dimmen/FEEDBACK/status` = **`50`**, QoS 1, retained (Broker-Log `r1`) | – | – |
| 20:03:09.385 | Marke: Meldung des Benutzers «Erledigt, ca. 50 %» | – | – |

- **Abstände [M]:** zwischen KNX-STOP (0/0/8 = 0) und KNX-Rückmeldung (0/0/7) **61 ms**; zwischen Start und STOP
  der Taster-Bedienung 2,655 s. Eine einzige Bedienung, keine Korrektur.
- **Zähler [M]:** Vermittler: KNX empfangen 3, Status gemeldet 1, MQTT-Eingänge 0, Befehle erzeugt 0; Sendewerk
  «eingegangen» 0; Wächter: 0 Versuche.
- **Umrechnung [R]:** 127 × 100 / 255 = 49,80 %; `round(127 / 255 × 100)` = `50` – stimmt mit dem veröffentlichten
  Status überein.
- **Sichtkontrolle [S]:** «Erledigt, ca. 50 %».

**Bewertung:**

| Teil | Ergebnis |
|---|---|
| A1 Telegramm | erfüllt: nach dem STOP ein GroupValueWrite auf 0/0/7 von 1.1.3 mit einem Byte [M] |
| A2 Veröffentlichung | erfüllt: zu dem einen Telegramm genau eine Statusmeldung, QoS 1, retained [M] |
| A3 Umrechnung | erfüllt: Rohwert 127 → Status `50` [M], [R] |
| B erreichter Wert | 127 = 49,80 % → `50`; Sichtkontrolle «ca. 50 %» [M], [R], [S] |
| Sicherheitsbedingungen | eingehalten: 0 KNX-Sendeversuche, 0 Publishes auf `…/set` (Broker-Log), genau 9 Bridge-Abos QoS 1 durchgehend, kein externer Netzverkehr (174 Proben), kein ABBRUCH und kein Fehler [M] |
| **Gesamt** | **bestanden** |

**Bereinigung [M]:** Bridge kontrolliert beendet (ok); 6 eigene retained Topics geleert und mit neuem Client
geprüft (0 Meldungen); Broker und Netzbeobachter beendet; keine Testprozesse, kein Listener auf Port 1883; KNX
Virtual unangetastet, läuft weiter. Einzige Publishes im Broker-Log: Bridge (`online`, Status `50`, `offline`)
und Aufräum-Client (6 leere retained Meldungen).

**Schlussfolgerungen [A]:**

- Variante A belegt die **Rückmeldekette** KNX → Bridge → MQTT für 5.001 mit einem Zwischenwert. Sie belegt
  **nicht** die aktive Dimmsteuerung durch die Bridge (keine Bridge-Telegramme).
- Der Ablauf stimmt mit den Hypothesen aus 16.4 überein: Rückmeldung erst nach dem STOP, nicht während der
  Bewegung; 127 entspricht der vierten Achtelstufe (255 − 4 × 32). Das bleibt eine Übereinstimmung, kein Beweis.
- Der Ausgangswert vor der Bedienung wurde in diesem Lauf nicht gemessen (er lag über 50 %, da dunkler gedimmt
  wurde).
- **R3c bleibt nicht bestanden** (Kapitel 16); Variante A ersetzt R3c nicht und wertet R3c nicht nachträglich um.

## 19. Reale Funktionsprüfungen R2, R4-A und R4-B – bestanden

Je eine eigene ausdrückliche Freigabe des Benutzers; je genau ein Befehl; keine Wiederholung. Aufbau wie in 17:
eigene Mosquitto-Instanz auf `127.0.0.1:1883` ohne Persistenz, Bridge Team 3 mit Testprofil und
Beispielkonfiguration, Werkzeug mit gruppenbezogenem Sendewächter, Beobachter-Client auf `B-TGA-23-T-a/#`,
Netzbeobachter. Kennzeichnung: **[M]** gemessen (Ablaufprotokoll, Bridge-Monitor, Broker-Log), **[R]** berechnet,
**[S]** Sichtkontrolle des Benutzers, **[A]** Schlussfolgerung.

**Vorbedingungen in allen drei Läufen [M]:** SHA-256 der Werkzeugdateien und der geschützten Dateien unverändert;
KNX Virtual auf UDP 3671; Port 1883 frei; keine Altprozesse; MQTT und KNX verbunden; genau 9 Bridge-Abos QoS 1;
keine retained Meldungen vor dem Start; Sendewerk-, Wächter- und Sendeversuchszähler 0; Positivliste mit genau
einem Schritt; vor dem Publish kein KNX-Telegramm und kein externer Verkehr.

**Werkzeugerweiterung für R4-A/R4-B (02.12.2026, mit eigener Freigabe):** zwei Einschritt-Gruppen im
Freigabemodul – `R4_AUF` (`UP` → 0/0/9 = 0) und `R4_AB` (`DOWN` → 0/0/9 = 1), DPT 1.008, je nach bestätigtem
Senden endgültig geschlossen, kein STOP; bestehende Gruppen unverändert. Offline geprüft: 55/55 Logiktests (davon
13 neu: Kreuzprüfung der Richtung, falscher Wert, falsches Topic, retained, zweiter Publish, fremde GA, Sendefehler,
fehlende Bestätigung, Neustart) und 28/28 Werkzeugmodi, je einzeln, mit 0 Netz-, Prozess-, MQTT- und KNX-Zugriffen.
Hintergrund (Offline-Prüfung vor R4): Laut Testprofil, Original-Bridge und ETS-Projekt liegen AUF und AB beide auf
0/0/9 (1.008); 0/0/10 ist Schritt/Stopp (1.007).

### 19.1 R2 – Hauptschalter EIN (01.12.2026, Lauf `7878b2cd`)

Ausgangszustand [S]: Büro, Flur und Dimmer AUS.

| Zeit | Ereignis | Rohwert | Abstand |
|---|---|---|---|
| 20:12:36.975 | MQTT `B-TGA-23-T-a/team3/Beleuchtung/Erdgeschoss/Hauptschalter/EIN_AUS/set` = `ON`, QoS 1, retain 0 (einziger Publish auf `…/set` laut Broker-Log) | – | – |
| 20:12:36.977 | KNX ausgehend 0/0/5, GroupValueWrite, DPT 1.001 | 1 | 0 |
| | L_DATA_CON; Freigabe danach automatisch geschlossen | – | +41,4 ms |
| 20:12:37.079 | KNX eingehend 0/0/7, DPT 5.001, Quelle 1.1.3 | 127 | +102,5 ms |
| 20:12:37.141 | KNX eingehend 0/0/2, DPT 1.001, Quelle 1.1.2 | 1 | +164,7 ms |
| 20:12:37.203 | KNX eingehend 0/0/4, DPT 1.001, Quelle 1.1.2 | 1 | +225,9 ms |

- **MQTT-Status [M]:** `…/Dimmen/FEEDBACK/status` = `50`, `…/Buero/EIN_AUS/status` = `ON`,
  `…/Flur/EIN_AUS/status` = `ON`; je QoS 1, retained (Broker-Log `r1`). Je GA genau eine Rückmeldung, alle
  innerhalb des 5-s-Fensters; kein Telegramm auf einer anderen GA.
- **Dimmwert [R]:** 127 × 100 / 255 = 49,80 %, gerundet `50`.
- **Zähler [M]:** Sendewerk eingegangen 1, angenommen 1, ausgeführt 1; Sendefehler, abgelaufen und verworfen 0.
  Wächter: ein Versuch, erlaubt 1, verweigert 0. Vermittler: MQTT-Eingänge 1, Befehle erzeugt 1, KNX empfangen 3,
  Status gemeldet 3. Netzbeobachter: 127 Proben, kein externer Verkehr.
- **Sichtkontrolle [S]:** Büro, Flur und Dimmer EIN; Dimmer etwa 50 %.
- **Befund [A]:** Der Dimmer wurde über den Hauptschalter mit seinem letzten Wert (aus Variante A) eingeschaltet,
  nicht auf 100 %. Das ist **kein** Nachweis einer aktiven relativen Dimmsteuerung und kein aktives Einstellen
  eines absoluten Dimmwerts.
- **R2: bestanden.**

### 19.2 R4-A – Rollladen AUF (02.12.2026, Lauf `de5e6d80`)

Ausgangszustand [S]: Rollladen nicht ganz oben. KNX Virtual lief unter einer neuen Prozesskennung (seit dem
letzten Lauf vom Benutzer neu gestartet) [M].

| Zeit | Ereignis | Rohwert | Abstand |
|---|---|---|---|
| 20:35:36.116 | MQTT `B-TGA-23-T-a/team3/Beschattung/Rollladen/BEWEGEN/set` = `UP`, QoS 1, retain 0 (einziger Publish auf `…/set`) | – | – |
| 20:35:36.118 | KNX ausgehend 0/0/9, GroupValueWrite, DPT 1.008 | 0 | 0 |
| | L_DATA_CON; Freigabe danach automatisch und endgültig geschlossen | – | +31,2 ms |

- **Beobachtung [M]:** 30 s, kein weiteres Telegramm; keine Positionsrückmeldung auf 0/0/11; keine Statusmeldung.
- **Zähler [M]:** Sendewerk eingegangen 1, angenommen 1, ausgeführt 1; Sendefehler, abgelaufen und verworfen 0.
  Wächter: ein Versuch, erlaubt 1, verweigert 0. Vermittler: MQTT-Eingänge 1, Befehle erzeugt 1, KNX empfangen 0,
  Status gemeldet 0. Netzbeobachter: 108 Proben, kein externer Verkehr.
- **Sichtkontrolle [S]:** Aufwärtsbewegung bis zur oberen Endlage.
- **R4-A: bestanden.**

### 19.3 R4-B – Rollladen AB (02.12.2026, Lauf `3a1b5bde`)

Ausgangszustand [S]: Rollladen in der oberen Endlage (nach R4-A).

| Zeit | Ereignis | Rohwert | Abstand |
|---|---|---|---|
| 20:41:08.140 | MQTT `B-TGA-23-T-a/team3/Beschattung/Rollladen/BEWEGEN/set` = `DOWN`, QoS 1, retain 0 (einziger Publish auf `…/set`) | – | – |
| 20:41:08.142 | KNX ausgehend 0/0/9, GroupValueWrite, DPT 1.008 | 1 | 0 |
| | L_DATA_CON; Freigabe danach automatisch und endgültig geschlossen | – | +40,0 ms |

- **Beobachtung [M]:** 30 s, kein weiteres Telegramm; keine Positionsrückmeldung auf 0/0/11; keine Statusmeldung.
- **Zähler [M]:** Sendewerk eingegangen 1, angenommen 1, ausgeführt 1; Sendefehler, abgelaufen und verworfen 0.
  Wächter: ein Versuch, erlaubt 1, verweigert 0. Vermittler: MQTT-Eingänge 1, Befehle erzeugt 1, KNX empfangen 0,
  Status gemeldet 0. Netzbeobachter: 118 Proben, kein externer Verkehr.
- **Sichtkontrolle [S]:** Abwärtsbewegung bis zur unteren Endlage.
- **R4-B: bestanden.**

### 19.4 Bereinigung und Abgrenzung

**Bereinigung in allen drei Läufen [M]:** Bridge kontrolliert beendet (ok); 6 eigene retained Topics geleert und
mit neuem Client geprüft (0 Meldungen); Broker und Netzbeobachter beendet; kein Listener auf Port 1883, keine
Testprozesse; KNX Virtual unangetastet. Hashes der Werkzeug- und geschützten Dateien nach jedem Lauf unverändert;
Git unverändert.

**Abgrenzung [A]:**

- R4-A und R4-B belegen die **Fahrtelegramme** auf 0/0/9 und die sichtbare Bewegung, **keine**
  Positionsrückmeldung. 0/0/11 ist laut ETS-Projekt mit dem Objekt «Position» (Sollwert-Eingang) verknüpft, nicht
  mit «Info Position»; der Parameter «Info position» steht auf «nein».
- R4-A und R4-B prüfen **kein** Telegramm auf 0/0/10; K7 und K10 bleiben offen, ebenso die offene Codierung von
  1.007 `STOP` (Kapitel 15, Nr. 2 und 3).
- R2 belegt das Einschalten mit dem letzten Dimmwert, nicht das aktive Einstellen eines Dimmwerts.
- **R3c bleibt nicht bestanden** (Kapitel 16). Variante A bleibt bestanden und belegt nur die passive
  Rückmeldekette (18.4).

## 20. R5 Jalousie (R5-A, R5-B) und Lesefix des Werkzeugs (02.12.2026)

Kennzeichnung wie in 19: **[M]** gemessen, **[R]** berechnet, **[S]** Sichtkontrolle des Benutzers, **[E]** aus dem
ETS-Projekt gelesen (nur lesend, SHA-256 unverändert), **[A]** Schlussfolgerung. Aufbau der realen Läufe wie in 19.

### 20.1 Grundlagen: ETS-Konfiguration und Werkzeuggruppen

- **[E]** Jalousie = Kanal 2 des Aktors 1.1.4 («Blinds/Shutter Control»), Lasttyp «Blinds». 0/0/12 «Jalousie
  BEWEGEN AUF/AB» (1.008) ↔ Objekt «Move»; 0/0/13 «Jalousie SCHRITT/STOP» (1.007) ↔ «Step/Stop»; 0/0/14 «Jalousie
  FEEDBACK» (5.001) ↔ Objekt «Position» (Schreiben ein, Übertragen aus = Sollwert-Eingang). Auf 0/0/14 liegt
  zusätzlich nur das Taster-Objekt «Blinds Control: Feedback» (ebenfalls Übertragen aus); **kein Objekt im Projekt
  sendet auf 0/0/14**. «Info position» und «Info angle» stehen auf «nein»; die Lamellenobjekte sind mit keiner GA
  verknüpft (0/0/15 nicht im Projekt, F7).
- **[E]/[M]** AUF und AB liegen beide auf 0/0/12 (AP7.6a: Taster 0/0/12 = 1 bzw. 0, je mit anschliessendem 0/0/13).
- **Werkzeug (mit eigener Freigabe):** Einschritt-Gruppen `R5_AUF` (`UP` → 0/0/12 = 0) und `R5_AB` (`DOWN` →
  0/0/12 = 1), Aufbau wie `R4_AUF`/`R4_AB`; bestehende Gruppen unverändert. Offline zunächst 68/68 Logiktests und
  34/34 Werkzeugmodi, 0 Zugriffe.

### 20.2 Erster R5-A-Versuch (Lauf `5a1e9b80`) – Abbruch vor dem Senden; Lesefix

- **Ablauf [M]:** Vorbedingungen erfüllt (MQTT und KNX verbunden, 9 Abos QoS 1, keine retained Meldungen, Zähler
  0, Positivliste nur `R5_AUF`). Um 21:11:28.918, unmittelbar nach dem Anhängen des Befehls an `befehle.txt`,
  beendete das Werkzeug den Lauf mit `PermissionError: [Errno 13] Permission denied` beim Lesen dieser Datei.
- **Folgen [M]:** Der Befehl wurde **nicht verarbeitet**: kein MQTT-Publish auf `…/set` (Broker-Log), kein
  KNX-Telegramm (Bridge-Monitor), Wächter 0 Versuche, Sendewerk «eingegangen» 0, keine Bewegung durch die Bridge.
  Die bestehende Fehlerbehandlung beendete die Bridge kontrolliert, leerte die 6 eigenen retained Topics (mit
  neuem Client geprüft, 0 Meldungen), beendete den Broker und sperrte die Freigabe («Laufende», Schritt `offen`).
  188 Netzproben, kein externer Verkehr.
- **Ergebnis:** weder bestanden noch nicht bestanden (nicht durchgeführt). Keine automatische Wiederholung.
- **Ursache [A]:** Das Werkzeug las `befehle.txt` alle 0,1 s ohne Behandlung von Lesefehlern; das gleichzeitige
  Anhängen mit PowerShell `Add-Content` sperrte die Datei kurzzeitig (Windows-Freigabeverletzung). In früheren
  Läufen trat die Kollision zufällig nicht auf.
- **Lesefix (mit eigener Freigabe, nur Scratchpad-Werkzeug):** neue reine Leselogik `BefehlsLeser` im
  Freigabemodul; die Laufschleife liest über sie.
  - Vorübergehende Sperren (`PermissionError`; `OSError` mit WinError 32/33 oder errno EACCES/EAGAIN/EBUSY) werden
    als `lesefehler` protokolliert; in diesem Durchlauf wird **kein** Befehl verarbeitet, die **Leseposition bleibt
    unverändert**, der nächste Durchlauf liest erneut.
  - Nur vollständige Zeilen (mit Zeilenende) werden verarbeitet, jede genau einmal.
  - Andere Fehler (z. B. fehlende Datei, E/A-Fehler, Dekodierfehler) werden weitergereicht; die bisherige sichere
    Abbruchlogik bleibt. Nach **50 aufeinanderfolgenden Sperren** (etwa 5 s) bricht der Lauf ebenfalls sicher ab.
  - Offline geprüft: **76/76 Logiktests** einzeln und gemeinsam (davon 8 neu, u. a. Sperre dann Erfolg mit genau
    einmaliger Verarbeitung, simulierte Laufschleife ohne Freigabe und ohne Sendeversuch während der Sperre,
    echte Fehler weitergereicht) und **34/34 Werkzeugmodi**, je mit **0** Netz-, Prozess-, MQTT- und KNX-Zugriffen.
- **Bedienung [M]:** In den folgenden Läufen wurden Befehle mit `[IO.File]::AppendAllText` (Lesefreigabe) statt
  `Add-Content` angehängt; keine Codeänderung.
- **Einschränkung:** In den erfolgreichen realen Läufen R5-A und R5-B trat **kein** Lesefehler auf. Die Wiederholung
  nach einer Sperre ist **nur offline** geprüft.

### 20.3 R5-A – Jalousie AUF (Lauf `2733cf1e`) – bestanden

Ausgangszustand [S]: Jalousie bei etwa 33 %, nicht am oberen Endanschlag; unmittelbar vor dem Senden erneut
bestätigt. Werkzeug mit Lesefix; Vorbedingungen unmittelbar vor dem Publish erneut geprüft [M].

| Zeit | Ereignis | Rohwert | Abstand |
|---|---|---|---|
| 21:22:57.682 | MQTT `B-TGA-23-T-a/team3/Beschattung/Jalousie/BEWEGEN/set` = `UP`, QoS 1, retain 0 (einziger Publish auf `…/set`) | – | – |
| 21:22:57.683 | KNX ausgehend 0/0/12, GroupValueWrite, DPT 1.008 | 0 | 0 |
| | L_DATA_CON; Freigabe danach automatisch und endgültig geschlossen | – | +45,6 ms |

- **Beobachtung [M]:** 30 s ohne weitere Telegramme (auch nicht auf 0/0/13 oder 0/0/14) und ohne Statusmeldungen;
  0 Lesefehler.
- **Zähler [M]:** Sendewerk eingegangen 1, angenommen 1, ausgeführt 1; Sendefehler, abgelaufen und verworfen 0.
  Wächter: ein Versuch, erlaubt 1, verweigert 0. Vermittler: MQTT-Eingänge 1, Befehle erzeugt 1, KNX empfangen 0,
  Status gemeldet 0. Netzbeobachter: 202 Proben, kein externer Verkehr.
- **Sichtkontrolle [S]:** Bewegung bis zum oberen Endanschlag.
- **R5-A: bestanden.**

### 20.4 R5-B – Jalousie AB (Lauf `b76f9add`) – bestanden

Ausgangszustand [S]: Jalousie oben (nach R5-A), nicht am unteren Endanschlag; unmittelbar vor dem Senden bestätigt.
Vorbedingungen unmittelbar vor dem Publish erneut geprüft [M].

| Zeit | Ereignis | Rohwert | Abstand |
|---|---|---|---|
| 21:29:24.830 | MQTT `B-TGA-23-T-a/team3/Beschattung/Jalousie/BEWEGEN/set` = `DOWN`, QoS 1, retain 0 (einziger Publish auf `…/set`) | – | – |
| 21:29:24.831 | KNX ausgehend 0/0/12, GroupValueWrite, DPT 1.008 | 1 | 0 |
| | L_DATA_CON; Freigabe danach automatisch und endgültig geschlossen | – | +58,5 ms |

- **Beobachtung [M]:** 30 s ohne weitere Telegramme (auch nicht auf 0/0/13 oder 0/0/14) und ohne Statusmeldungen;
  0 Lesefehler.
- **Zähler [M]:** Sendewerk eingegangen 1, angenommen 1, ausgeführt 1; Sendefehler, abgelaufen und verworfen 0.
  Wächter: ein Versuch, erlaubt 1, verweigert 0. Vermittler: MQTT-Eingänge 1, Befehle erzeugt 1, KNX empfangen 0,
  Status gemeldet 0. Netzbeobachter: 222 Proben, kein externer Verkehr.
- **Sichtkontrolle [S]:** Bewegung bis zum unteren Endanschlag.
- **R5-B: bestanden.**

### 20.5 Bereinigung und Abgrenzung

**Bereinigung in allen drei Läufen (5a1e9b80, 2733cf1e, b76f9add) [M]:** Bridge kontrolliert beendet (ok); 6
eigene retained Topics geleert und mit neuem Client geprüft (0 Meldungen); Broker und Netzbeobachter beendet; kein
Listener auf Port 1883, keine Testprozesse; KNX Virtual unangetastet. Hashes der Werkzeug- und geschützten Dateien
nach jedem Lauf unverändert; Git unverändert.

**Abgrenzung [A]:**

- R5-A und R5-B belegen die **Fahrtelegramme** auf 0/0/12 und die sichtbare Bewegung, **keine**
  Positionsrückmeldung: Für 0/0/14 gibt es laut ETS-Projekt keinen Sender (20.1).
- Kein Telegramm auf 0/0/13; K7 und K10 bleiben **offen**, ebenso die offene Codierung von 1.007 `STOP`
  (Kapitel 15, Nr. 2 und 3). Bei Lasttyp «Blinds» ist zusätzlich offen, ob ein Schritt im Stillstand die Lamellen
  verstellt.
- Der Lesefix ist real nur ohne auftretenden Lesefehler durchlaufen; seine Wiederholungslogik ist offline belegt.

## 21. K17 – Gültigkeitsdauer unter realer Latenz: Auswertung der realen Läufe (03.12.2026)

Entscheide des Benutzers: vorhandene reale Einzelbefehle auswerten; **kein** zusätzlicher Lasttest; Gültigkeitsdauer
2,0 s. Kennzeichnung wie in 19: **[M]** gemessen, **[R]** berechnet, **[A]** Schlussfolgerung. Keine fehlenden Werte
geschätzt oder ergänzt.

### 21.1 Datengrundlage und Zeitbasen

- **Quellen [M]:** je Lauf das Ablaufprotokoll des Werkzeugs, das Bridge-Log (Gültigkeit «2 s» und Endstand des
  Sendewerks) und das Broker-Log (Zählung der Publishes auf `…/set`).
- **Gezählt:** 8 reale MQTT-Befehle (R1, R2, R3a, R3c, R4-A, R4-B, R5-A, R5-B). R3c zählt als
  **Übertragungsnachweis**, nicht als Wirkungsnachweis (Kapitel 16). **Nicht gezählt:** der erste R5-A-Versuch
  (`5a1e9b80`, Abbruch vor der Verarbeitung, kein Publish, kein Telegramm; 20.2) und Variante A (kein MQTT-Befehl,
  nur passive Rückmeldung; 18.4).
- **Zeitbasen [M]:** Sendeversuch (`zeit`, vor Wächter und Senden) und L_DATA_CON (`ergebnis_zeit`, Rückkehr von
  `send_telegram`) stammen aus derselben monotonen Uhr der Bridge; ihre Differenz ist **exakt**. Freigabe des
  `set` und Eingang beim Beobachter-Client sind Wandzeiten des Werkzeugs (1 ms, abgeschnitten, Unsicherheit etwa
  ±2 ms). Der **Publish-Zeitpunkt des Testclients ist nicht protokolliert**; das Broker-Log hat nur 1 s Auflösung.
- **Schranken [R]:** Der Publish liegt vor dem Eingang beim Beobachter (untere Schranke der Strecken 1 und 2) und
  mindestens 300 ms nach der Freigabe des `set`, weil der Testclient nach dem Verbinden 0,3 s wartet (obere
  Schranke). Die Annahme im Sendewerk ist nicht protokolliert; die Zeit Annahme → Senden ist durch die obere Schranke
  der Strecke 1 begrenzt.

### 21.2 Messwerte je Befehl

S1 = Publish → KNX-Telegramm, S2 = Publish → L_DATA_CON (beide nur Intervall), S3 = KNX-Telegramm → L_DATA_CON
(exakt).

| Lauf | Kennung | GA = Rohwert | Beobachter-Eingang | KNX-Telegramm | S1 [ms] | S2 [ms] | S3 [ms] | abgelaufen | Sendefehler |
|---|---|---|---|---|---|---|---|---|---|
| R1 | `ce97dcda` | 0/0/3 = 1 | 19:18:10.824 | 19:18:10.826 | 2 … 6 | 58,8 … 62,8 | 56,8 | 0 | 0 |
| R3a | `d74559a6` | 0/0/6 = 1 | 19:21:02.467 | 19:21:02.468 | 1 … 19 | 29,2 … 47,2 | 28,2 | 0 | 0 |
| R3c | `8413ee97` | 0/0/8 = 2 | 19:36:54.310 | 19:36:54.311 | 1 … 21 | 56,2 … 76,2 | 55,2 | 0 | 0 |
| R2 | `7878b2cd` | 0/0/5 = 1 | 20:12:36.975 | 20:12:36.977 | 2 … 18 | 43,4 … 59,4 | 41,4 | 0 | 0 |
| R4-A | `de5e6d80` | 0/0/9 = 0 | 20:35:36.116 | 20:35:36.118 | 2 … 21 | 33,2 … 52,2 | 31,2 | 0 | 0 |
| R4-B | `3a1b5bde` | 0/0/9 = 1 | 20:41:08.140 | 20:41:08.142 | 2 … 29 | 42,0 … 69,0 | 40,0 | 0 | 0 |
| R5-A | `2733cf1e` | 0/0/12 = 0 | 21:22:57.682 | 21:22:57.682 | 0 … 17 | 45,6 … 62,6 | 45,6 | 0 | 0 |
| R5-B | `b76f9add` | 0/0/12 = 1 | 21:29:24.830 | 21:29:24.831 | 1 … 25 | 59,5 … 83,5 | 58,5 | 0 | 0 |

R1 bis R3c und R2 am 01.12.2026, R4-A bis R5-B am 02.12.2026. Alle 8 Befehle: Sendewerk «gesendet», ausgeführt 1.

### 21.3 Statistik, getrennt nach Messstrecke [R]

| Strecke | Art | n | Min | Max | Median | Mittel |
|---|---|---|---|---|---|---|
| S3 Telegramm → L_DATA_CON | exakt | 8 | 28,2 ms | 58,5 ms | 43,5 ms | 44,6 ms |
| S1 Publish → Telegramm | untere Schranke | 8 | 0 ms | 2 ms | 1,5 ms | 1,4 ms |
| S1 Publish → Telegramm | obere Schranke | 8 | 6 ms | 29 ms | 20 ms | 19,5 ms |
| S2 Publish → L_DATA_CON | untere Schranke | 8 | 29,2 ms | 59,5 ms | 44,5 ms | 46,0 ms |
| S2 Publish → L_DATA_CON | obere Schranke | 8 | 47,2 ms | 83,5 ms | 62,7 ms | 64,1 ms |

Die Statistik der Schranken beschreibt Grenzen, nicht die wahre Verteilung. Abgelaufen: 0; Sendefehler: 0; nicht
auswertbar unter den 8 Befehlen: 0 (für S1 und S2 je nur Intervalle).

### 21.4 Bewertung K17 [A]

- Alle 8 Befehle wurden gesendet und bestätigt; keiner ist abgelaufen.
- Massgebend für die Gültigkeit ist die Zeit von der Annahme bis zum Senden (Prüfung unmittelbar vor dem Senden):
  höchstens 29 ms (obere Schranke, R4-B), also mindestens 1 971 ms unter 2,0 s. Auch der gesamte Weg Publish →
  L_DATA_CON liegt bei höchstens 83,5 ms (obere Schranke, R5-B), mindestens 1 916 ms unter 2,0 s.
- **K17: erfüllt im definierten Umfang (real gemessen)** – ausschliesslich für Einzelbefehle in der getesteten
  KNX-Virtual-Umgebung mit lokalem Broker.
- **Einschränkungen:** kleine Stichprobe (n = 8); kein Last- oder Stautest (nie mehr als ein Befehl in der
  Warteschlange); Broker, Bridge und KNX Virtual auf demselben Rechner, L_DATA_CON von KNX Virtual statt eines
  physischen TP-Busses; nur ein Team; Publish-Zeitpunkte nicht direkt gemessen, S1 und S2 daher nur als Schranken.
  Daraus folgt **keine** Garantie für künftige Lastsituationen oder physische KNX-Anlagen; das Risiko R8 unter Last
  bleibt unbewertet.

### 21.5 Dauerhaftes Archiv der Messdaten

- **Archivpfad:** `C:\Transferarbeit\Archiv\AP7.6\K17\` (ausserhalb des Repositorys).
- **Inhalt:** 70 Originaldateien aus 10 Laufordnern (R1, R3a, R3c, Variante A, R2, R4-A, R4-B, erster R5-A-Versuch,
  R5-A, R5-B; je Ablaufprotokoll, Befehlsdatei, Broker-Konfiguration, Broker-Log, aktive Konfiguration, Bridge-Log,
  Netzprotokoll) und `SHA256_Verzeichnis.txt`; insgesamt 71 Dateien.
- **Integrität [M]:** 70/70 Quelldateien stimmen mit den Archivkopien überein, 0 Hashabweichungen. SHA-256 von
  `SHA256_Verzeichnis.txt`: `906070d623c71bbac0739a78de558cecf15829d0a2b91d88868376d3d5150989`.
- **Nicht archiviert:** `K17_Extrakt.json` ist eine **abgeleitete** Datei (extrahierte Rohwerte), keine
  Originalmessdatei; sie liegt nur im flüchtigen Arbeitsordner.
- Für die Auslegung der Zeitfelder sind zusätzlich der jeweils verwendete Werkzeugstand (Arbeitsordner, Sicherungen)
  und `src/bridge/knx_kanal.py` (Monitorzeiten) massgebend.

## 22. R3d – Dimmen DOWN mit STOP: zwei reale Versuche und K5 (03.12.2026)

Kennzeichnung wie in 16: **[M]** gemessen (Werkzeugprotokoll, Bridge-Monitor), **[S]** Sichtkontrolle des Benutzers
in KNX Virtual, **[A]** Schlussfolgerung. Jeder reale Versuch wurde vom Benutzer einzeln freigegeben.

### 22.1 Testanlage und Ablauf der Gruppe R3d

- Gruppe `R3d` im Werkzeug (nur Arbeitsordner): genau ein `…/Dimmen/CONTROL/set` `DOWN:5` → 0/0/8 = 5 (DPT 3.007),
  danach nur bei bestätigtem DOWN genau ein `STOP` → 0/0/8 = 0; beide QoS 1, retain 0. Keine Wiederholung.
- Startbedingung: Startwert passiv auf 0/0/7 vom Dimmaktor 1.1.3, Rohwert ≥ 64, danach 2 s Ruhe auf 0/0/5–0/0/8.
- STOP-Ziel 1 s nach der DOWN-Bestätigung (über 3 s: nicht auswertbar, STOP aber weiterhin erlaubt).
- Auswertung: erste Rückmeldung 0/0/7 von 1.1.3 innert 10 s nach der STOP-Bestätigung, Endwert nach 2 s Ruhe;
  Endwert < Startwert → erfolgreich.
- Die Befehle schreibt eine Überwachung in die Befehlsdatei des Werkzeugs; sie liest dazu das Ablaufprotokoll.

### 22.2 Versuch 1 (Lauf `2e457e3e`) – nicht auswertbar

| Ereignis | Wert |
|---|---|
| Startwert 0/0/7, Quelle 1.1.3 [M] | 255 (20:27:43.953) |
| DOWN-Publish (Eingang beim Beobachter) [M] | 20:28:18.230 |
| DOWN 0/0/8 [M] | Rohwert 5, KNX-Telegramm 20:28:18.231 |
| DOWN L_DATA_CON [M] | 28 ms; Bestätigung im Werkzeug 20:28:18.258 |
| STOP [M] | **nicht gesendet** |
| Ergebnis des Werkzeugs [M] | `nicht_auswertbar` («Lauf beendet ohne Abschluss (Phase zwischen)») |
| Wächter [M] | 1 erlaubt, 0 verweigert |
| Sichtkontrolle nach dem Lauf [S] | Dimmer fuhr bis etwa 12 % herunter |

- **Ursache:** Fehler im **Überwachungsskript** (direkt ausgeführter PowerShell-Block im Arbeitsordner). Es suchte
  per Freitext `"text": "gesperrt"` im **ganzen** Ablaufprotokoll. Diese Zeichenfolge steht in den
  Selbsttest-Einträgen (`selbsttest_freigabe … gesperrt`, 8 Einträge) vom Laufbeginn. Die Warteschleife brach
  deshalb sofort ab, bevor die echte DOWN-Bestätigung (28 ms später) im Protokoll stand. Es gab keinen Filter nach
  Lauf-ID, Selbsttest-Präfix oder DOWN-Zeitpunkt, und der Rückfall «keine Bestätigung» schrieb automatisch
  `schliessen`.
- Die Bridge wurde dadurch **kontrolliert** beendet (`schliessen`, Bridge «beendet» ohne Fehler); die eigenen
  retained Topics wurden geleert und mit einem neuen Client nachgeprüft.
- Das Werkzeug klassifizierte den Lauf **korrekt** als nicht auswertbar: DOWN bestätigt, STOP ausstehend, kein
  Abschluss.
- **[A]** Der Fehler lag ausschliesslich im Überwachungsskript, **nicht** in der Bridge und **nicht** in der
  R3d-Freigabelogik des Werkzeugs: Bridge und Wächter sendeten das freigegebene DOWN korrekt, und die Freigabelogik
  hätte den STOP zugelassen.
- **Kein Wirkungsnachweis für K5:** Ohne STOP dimmte der Aktor weiter bis auf etwa 12 %; Start- und Endwert sind
  nicht auswertbar verknüpft.

### 22.3 Korrigierte Überwachung (Arbeitsordner, offline geprüft)

Die Überwachung wurde als Python-Modul `a76z_r3d_ueberwachung/r3d_ueberwachung.py` neu erstellt (nur Arbeitsordner;
Werkzeug, Bridge und Freigabelogik unverändert). Zusammenhang Fehler → Korrektur:

| Fehler in Versuch 1 | Korrektur |
|---|---|
| Freitextsuche nach «gesperrt» | strukturierte JSON-Auswertung; nur vollständige Zeilen, fehlerhafte Zeilen werden gezählt und übersprungen; keine Freitextsuche als Abbruchbedingung |
| Selbsttest-Einträge ausgewertet | Einträge mit Typ-Präfix `selbsttest` ausgeschlossen |
| kein Lauf- und Zeitbezug | nur Einträge der aktuellen Lauf-ID und ab dem DOWN-Zeitpunkt |
| Bestätigung per Textmuster | DOWN-Bestätigung ausschliesslich `typ == "bestaetigt"` und `schritt == 1` der aktuellen Lauf-ID |
| automatisches `schliessen` | schreibt **nie** `schliessen`; DOWN genau einmal, STOP höchstens einmal und nur nach bestätigtem DOWN (0,95 s danach) |
| Abbruch bei unklarem Zustand | Ausgabe **MANUELL**: nichts wird geschrieben, ein ausstehender STOP bleibt erhalten; ein einmaliger STOP nur auf ausdrücklichen manuellen Befehl, ein zweiter wird abgewiesen |

- **Offline-Prüfung:** 26 Tests bestanden, auch bei drei Wiederholungen. Abgedeckt sind die zehn vorgegebenen
  Fälle (u. a. Selbsttest mit «gesperrt» vor gültiger Bestätigung, verspätete Bestätigung, fremde und alte Lauf-ID,
  unerwartetes Telegramm, fehlerhafte JSON-Zeile, Unterbruch nach der Bestätigung, STOP ausstehend bzw. bereits
  bestätigt, keine Bestätigung) sowie das Nachspielen des Protokolls von Versuch 1 (Bestätigung erkannt, STOP wäre
  um 20:28:19.208 geschrieben worden). Während der Tests waren Netzwerk, Prozessstart, MQTT (paho) und KNX (xknx)
  gesperrt; es gab **keinen** solchen Zugriff.
- Eine Mutationsprüfung zeigt, dass die Tests das Entfernen des Zeit- oder Lauf-ID-Filters und eine Freitextsuche
  erkennen. Der Selbsttest-Filter ist zusätzlich zur strukturierten Typprüfung vorhanden (Selbsttest-Typen erfüllen
  diese ohnehin nicht).

### 22.4 Versuch 2 (Lauf `5c7b4f00`) – erfolgreich

Vorprüfung ohne Abweichung (Hashes von Werkzeug, Überwachung, ETS-Projekt und geschützten Dateien; Port 1883 frei;
kein alter Broker und keine alte Bridge; keine retained Meldungen im eigenen Bereich; eindeutige Lauf-ID). Verwendet
wurde ausschliesslich die korrigierte Überwachung.

| Ereignis | Wert |
|---|---|
| Startwert GA 0/0/7, Quelle 1.1.3 | 255 |
| DOWN-Publish | 20:42:01.444 |
| DOWN GA 0/0/8 | Rohwert 5 |
| DOWN L_DATA_CON | 9 ms |
| STOP-Ziel | 0,95 s nach DOWN-Bestätigung |
| STOP-Publish | 20:42:02.773 |
| STOP GA 0/0/8 | Rohwert 0 |
| STOP L_DATA_CON | 56 ms |
| Rückmeldung GA 0/0/7 | Rohwert 191 |
| Rückmeldung nach STOP-Bestätigung | 62 ms |
| MQTT-Status | 75 |
| Endwert nach 2 s Ruhe | 191 |

Ergänzende Messwerte [M]: Startwert um 20:41:50.489, ausgelöst durch «Dimmen EIN» des Benutzers vor dem Messfenster;
DOWN-Telegramm 20:42:01.445, Bestätigung im Werkzeug 20:42:01.454; STOP 0,956 s nach der DOWN-Bestätigung
geschrieben, vom Werkzeug 1,004 s nach der Bestätigung angenommen (unter 3 s); STOP-Telegramm 20:42:02.773,
Bestätigung 20:42:02.829; Abstand DOWN- → STOP-Telegramm auf dem Bus 1,328 s; Ergebnis «erfolgreich» um
20:42:04.997. Die Publish-Zeiten sind wie in 21.1 Eingangszeiten beim Beobachter-Client.

- Genau ein DOWN und genau ein STOP, beide QoS 1, retain 0.
- Wächter: 2 erlaubt, 0 verweigert. Sendewerk: 2 eingegangen, 2 angenommen.
- Keine unerwarteten Telegramme; keine Bedienung während des Messfensters.
- Ergebnis des Werkzeugs: `erfolgreich` («Endwert 191 < Startwert 255»); Freigabe «Folge vollständig» geschlossen.
- Bereinigung: `schliessen` erst nach bestätigtem STOP und vorliegendem Ergebnis; Bridge und Broker sauber beendet;
  alle eigenen retained Topics entfernt und mit einem neuen Client verifiziert (keine Meldungen); Port 1883 ohne
  Listener; keine externe Netzverbindung beobachtet; KNX Virtual blieb offen.

### 22.5 Sichtkontrolle

**[S]** Der Benutzer hat nach dem Test ausdrücklich bestätigt, dass der Dimmer in KNX Virtual sichtbar bei
ungefähr 75 % steht. Diese Sichtkontrolle ist eine vom Messprotokoll unabhängige, zusätzliche Bestätigung; sie stammt
vom Benutzer, nicht aus einer eigenen Beobachtung durch Claude.

### 22.6 Bewertung K5 [A]

**K5: erfüllt.** Begründung:

- reale Übertragung von DPT 3.007 auf GA 0/0/8 (DOWN:5 = Rohwert 5, STOP = Rohwert 0);
- DOWN und STOP jeweils durch L_DATA_CON bestätigt;
- Rückmeldung des Dimmaktors 1.1.3 auf GA 0/0/7 von 255 auf 191;
- MQTT-Rückmeldung `75`;
- Sichtkontrolle des Benutzers: etwa 75 %.

Damit ist die tatsächliche Wirkung im Aktor nachgewiesen, nicht nur die Telegrammübertragung.

**Einschränkungen:** ein einzelner erfolgreicher Lauf; nur die Richtung DOWN mit Schrittcode 5 und STOP mit
Rohwert 0 (UP und die Frage aus Kapitel 15, Nr. 1 nicht geprüft; KNX Virtual stoppte auf Rohwert 0); eine gezielte
absolute Dimmposition ist mit diesem ETS-Projekt nicht einstellbar (16.4); KNX Virtual statt physischer Anlage; die
erreichte Stellung hängt vom Abstand zwischen DOWN und STOP ab. Versuch 1 (`2e457e3e`) bleibt **nicht auswertbar**,
R3c (Kapitel 16) bleibt **nicht bestanden**.

### 22.7 Abgrenzung

- Nur K5 wurde neu bewertet. K7, K10, K13 (Rest), K15 und K20 bleiben **offen**; K13 und K17 wurden nicht um R3d
  ergänzt.
- Die Läufe und die Überwachung liegen nur im Arbeitsordner (`a76y_r3d`, `a76z_r3d_ueberwachung`, `a76z2_r3d`) und
  sind nicht im K17-Archiv enthalten.
- Keine Änderungen an ETS-Projekt, `src/`, Testprofil oder Werkzeug.

## 23. R4_FS und R5_FS – Fahr-/STOP-Folgen Rollladen und Jalousie (03.12.2026) [Bericht] [Benutzer]

Kennzeichnung: **[M]** gemessen (Ablaufprotokoll des Werkzeugs, Bridge-Monitor, Broker-Log), **[R]** berechnet,
**[S]** Sichtkontrolle des Benutzers in KNX Virtual, **[A]** Schlussfolgerung. Jeder Lauf wurde vom Benutzer einzeln
freigegeben; R5_FS erst nach dokumentierter Sichtkontrolle von R4_FS. Alle Läufe in **KNX Virtual**, nicht an einer
physischen Anlage.

### 23.1 Testanlage

- **Werkzeug (mit eigener Freigabe, nur Arbeitsordner):** neue Gruppen `R4_FS` und `R5_FS`; bestehende Gruppen
  unverändert. Je genau ein `DOWN` auf `…/BEWEGEN/set` und danach – nur nach bestätigtem DOWN – genau ein `STOP` auf
  `…/SCHRITT_STOP/set`, beide QoS 1, retain 0. Startbedingung: Ausgangslage obere Endlage laut Sichtkontrolle des
  Benutzers und 2 s Ruhe auf 0/0/9–0/0/14. STOP-Ziel 1 s nach der DOWN-Bestätigung, höchstens 3 s (darüber «nicht
  auswertbar», STOP aber weiterhin zulässig); danach 5 s Beobachtung, jedes eingehende Telegramm im Messfenster →
  «nicht auswertbar». Offline geprüft: 118 Logiktests, 44 Werkzeugmodi, je ohne Netz-, Prozess-, MQTT- oder
  KNX-Zugriff.
- **Überwachung** `a76z5_fahrstop_ueberwachung/fahrstop_ueberwachung.py` (Arbeitsordner, 18 Offline-Tests): schreibt
  DOWN und STOP in die Befehlsdatei, schreibt **nie** `schliessen`; bei unklarem Zustand «MANUELL» ohne automatische
  Fortsetzung; für R5_FS zusätzlich automatische Prüfung des Vorgängerlaufs R4_FS.
- **Bereinigung:** `schliessen` wurde in beiden Läufen erst nach bestätigtem STOP und vorliegendem Ergebnis von Hand
  angehängt.
- **Vorbedingungen [M] (beide Läufe):** Hashes von Werkzeug, Überwachung, ETS-Projekt, Testprofil, Protokoll und
  Originaldateien unverändert; Port 1883 frei; keine Altprozesse; KNX Virtual auf UDP 3671; Selbsttest ohne Fehler;
  keine retained Meldungen im eigenen Bereich; MQTT und KNX verbunden; genau 9 Bridge-Abos QoS 1; Ausgangslage obere
  Endlage [S]. Der erste Monitoreintrag jedes Laufs (0/0/2 von 1.1.2) ist der künstliche Eintrag des Selbsttests,
  kein Bus-Telegramm.

### 23.2 R4_FS – Rollladen (Lauf `bc43ceff`)

| Zeit | Ereignis | Rohwert | Abstand |
|---|---|---|---|
| 21:06:13.300 | MQTT `B-TGA-23-T-a/team3/Beschattung/Rollladen/BEWEGEN/set` = `DOWN`, QoS 1, retain 0 | – | – |
| 21:06:13.302 | KNX ausgehend 0/0/9, GroupValueWrite, DPT 1.008 | 1 | – |
| | L_DATA_CON | – | +23,8 ms |
| 21:06:13.325 | DOWN-Bestätigung im Werkzeug | – | – |
| 21:06:14.643 | MQTT `…/Rollladen/SCHRITT_STOP/set` = `STOP`, QoS 1, retain 0 | – | – |
| 21:06:14.643 | KNX ausgehend 0/0/10, GroupValueWrite, DPT 1.007 | 1 | 1,341 s nach dem DOWN-Telegramm [R] |
| | L_DATA_CON | – | +24,1 ms |
| 21:06:14.666 | STOP-Bestätigung, Beginn der 5-s-Beobachtung | – | – |
| 21:06:19.695 | Ergebnis `technisch_erfolgreich` | – | – |

- **STOP-Abstand [M]:** 0,991 s nach der DOWN-Bestätigung (Ziel 1 s, Grenze 3 s).
- **Beobachtung [M]:** keine eingehenden Telegramme im Messfenster und in den 5 s nach dem STOP; keine
  Positionsrückmeldung auf 0/0/11; keine Statusmeldung.
- **Zähler [M]:** Sendewerk eingegangen 2, angenommen 2, ausgeführt 2; Sendefehler, abgelaufen, verworfen und wartend
  0. MQTT empfangen 2, übergeben 2, verworfen 0, verbunden 1, getrennt 0. Vermittler: MQTT-Eingänge 2, Befehle
  erzeugt 2, KNX empfangen 0, Status gemeldet 0. Wächter: 2 erlaubt (0/0/9 = 1, 0/0/10 = 1), 0 verweigert. Broker-Log:
  genau 2 empfangene Publishes auf `…/set`, kein UNSUBSCRIBE.
- **Sichtkontrolle [S]:** siehe 23.4.

### 23.3 R5_FS – Jalousie (Lauf `b5288bdc`)

| Zeit | Ereignis | Rohwert | Abstand |
|---|---|---|---|
| 21:12:39.075 | MQTT `B-TGA-23-T-a/team3/Beschattung/Jalousie/BEWEGEN/set` = `DOWN`, QoS 1, retain 0 | – | – |
| 21:12:39.076 | KNX ausgehend 0/0/12, GroupValueWrite, DPT 1.008 | 1 | – |
| | L_DATA_CON | – | +8,7 ms |
| 21:12:39.084 | DOWN-Bestätigung im Werkzeug | – | – |
| 21:12:40.396 | MQTT `…/Jalousie/SCHRITT_STOP/set` = `STOP`, QoS 1, retain 0 | – | – |
| 21:12:40.396 | KNX ausgehend 0/0/13, GroupValueWrite, DPT 1.007 | 1 | 1,320 s nach dem DOWN-Telegramm [R] |
| | L_DATA_CON | – | +63,0 ms |
| 21:12:40.459 | STOP-Bestätigung, Beginn der 5-s-Beobachtung | – | – |
| 21:12:45.549 | Ergebnis `technisch_erfolgreich` | – | – |

- **Vorgängerprüfung [M]:** R4_FS automatisch als sauber erkannt; R4_FS-Archiv ohne Abweichung; Sichtkontrolle von
  R4_FS vorher dokumentiert.
- **STOP-Abstand [M]:** 1,006 s nach der DOWN-Bestätigung (Ziel 1 s, Grenze 3 s).
- **Beobachtung [M]:** keine eingehenden Telegramme im Messfenster und in den 5 s nach dem STOP; keine
  Positionsrückmeldung auf 0/0/14 (laut ETS-Projekt ohne Sender, 20.1); keine Statusmeldung.
- **Zähler [M]:** wie R4_FS – Sendewerk 2/2/2, alle Fehler- und Verwerfungszähler 0; MQTT empfangen 2, übergeben 2;
  Vermittler 2/2, KNX empfangen 0; Wächter 2 erlaubt (0/0/12 = 1, 0/0/13 = 1), 0 verweigert; Broker-Log genau 2
  Publishes auf `…/set`.

### 23.4 Technische Bestätigung und Sichtkontrolle

| | Technische Bestätigung [M] | Visuelle Funktionsbestätigung [S] |
|---|---|---|
| R4_FS | DOWN und STOP je mit L_DATA_CON; STOP 0,991 s nach der DOWN-Bestätigung; keine unerwarteten Telegramme | Der Rollladen hielt ungefähr bei 10 % des Fahrwegs zwischen den Endlagen an und bewegte sich danach nicht weiter |
| R5_FS | DOWN und STOP je mit L_DATA_CON; STOP 1,006 s nach der DOWN-Bestätigung; keine unerwarteten Telegramme | Die Jalousie bewegte sich nach DOWN, hielt nach STOP ungefähr bei 10 % des Fahrwegs zwischen den Endlagen an und bewegte sich danach nicht weiter |

- Die technische Bestätigung belegt die Übertragung (L_DATA_CON), **nicht** die Wirkung im Aktor.
- Die Sichtkontrollen sind **nachträgliche ausdrückliche Bestätigungen des Benutzers**, keine gemessenen Positionen;
  sie sind in den Archiven als separate Nachträge festgehalten (23.5).
- **[A]** Der STOP wirkte während der Bewegung: Beide Antriebe starteten in der oberen Endlage; ohne STOP fahren sie
  bis zur unteren Endlage (R4-B, 19.3; R5-B, 20.4). Ein Anhalten bei etwa 10 % ist deshalb dem STOP zuzuordnen.

### 23.5 Bereinigung und Archiv

- **Bereinigung [M] (beide Läufe):** Bridge kontrolliert beendet (`ok`); die 6 eigenen retained Topics geleert und mit
  einem neuen Client nachgeprüft (0 Meldungen, 0 retained mit Inhalt); Broker beendet; Port 1883 ohne Listener; keine
  Python- oder Mosquitto-Prozesse; Netzbeobachter ohne externe Verbindung (57 bzw. 182 Proben); KNX Virtual
  unangetastet. Repository, Werkzeug, Überwachung, ETS-Projekt, Testprofil und Originaldateien unverändert.
- **Archive (ausserhalb des Repositorys):** `C:\Transferarbeit\Archiv\AP7.6\R4_FS_bc43ceff\` und
  `C:\Transferarbeit\Archiv\AP7.6\R5_FS_b5288bdc\`, je 10 Originaldateien (Ablaufprotokoll, Befehlsdatei,
  Broker-Konfiguration und -Log, aktive Konfiguration, `bridge.log`, separates Telegrammprotokoll, Netzbeobachter,
  stdout, stderr) mit Verzeichnismanifest `SHA256_Verzeichnis.txt`; Prüfung gegen die Arbeitsordner: 0 Abweichungen.

| Datei | R4_FS (`bc43ceff`) | R5_FS (`b5288bdc`) |
|---|---|---|
| `SHA256_Verzeichnis.txt` (Originalmanifest) | `e36b1eb425cd57a4e62a2d5e05c8cd8ebe17facb78bf42e824f470e896c110e2` | `668ae68f31c03c99357ce16a66af8c93cb5e3409c1a82c2ad063dc01bdcacff8` |
| `lauf/ablauf.jsonl` | `bc2d4456f12f36415b9f22d6ba6e02a645239ab915b0b1e7683ca2f507fdd663` | `e32ae9a9c72f0ece59ea52e2bc7461f127046dd6f763cbe36f401725cde987c8` |
| Telegrammprotokoll | `telegramme_bc43ceff.jsonl` `ec696886517823b5d9fd2b76bf7c0180536cf1af175f80d32efeb21eb8dda84b` | `telegramme_b5288bdc.jsonl` `c53cd40b2b0575bdb2add5c73e0ce49f2ecfce0949a7bcb1e718d6304cd9a587` |
| Nachtrag Sichtkontrolle | `NACHTRAG_Sichtkontrolle_2026-12-03_211100.md` `219306de4efbd0001e2e0cca859e15b1ef2d18a466d69d79aa3f6058d13119c9` | `NACHTRAG_Sichtkontrolle_2026-12-04_165732.md` `12b7905b831c25958d0dc8c26d1e24d1e5ca9ebedfdc872b0682d0a1a5e90d85` |
| Prüfsumme des Nachtrags | `NACHTRAG_SHA256_2026-12-03_211100.txt` | `NACHTRAG_SHA256_2026-12-04_165732.txt` |

Die Nachträge sind eigene Dateien; die Originalmanifeste wurden nicht verändert und erfassen die Nachträge nicht.

### 23.6 Sendewerk-Bilanz aller sendenden Zuordnungen (K13)

| GA | Bezeichnung | DPT | MQTT-Topic (unter `B-TGA-23-T-a/team3/`) | Realer Nachweis | Sendewerk (eingegangen/angenommen/ausgeführt) |
|---|---|---|---|---|---|
| 0/0/1 | Büro schalten | 1.001 | `Beleuchtung/Erdgeschoss/Buero/EIN_AUS/set` | 6.2 | 1/1/1 |
| 0/0/3 | Flur schalten | 1.001 | `Beleuchtung/Erdgeschoss/Flur/EIN_AUS/set` | R1 `ce97dcda` (17.1) | 1/1/1 |
| 0/0/5 | Hauptschalter | 1.001 | `Beleuchtung/Erdgeschoss/Hauptschalter/EIN_AUS/set` | R2 `7878b2cd` (19.1) | 1/1/1 |
| 0/0/6 | Dimmen EIN/AUS | 1.001 | `Beleuchtung/Erdgeschoss/Dimmen/EIN_AUS/set` | R3a `d74559a6` (17.2) | 1/1/1 |
| 0/0/8 | Dimmen relativ | 3.007 | `Beleuchtung/Erdgeschoss/Dimmen/CONTROL/set` | R3c `8413ee97` (16.2) | 1/1/1 |
| 0/0/9 | Rollladen bewegen | 1.008 | `Beschattung/Rollladen/BEWEGEN/set` | R4-A, R4-B (19.2, 19.3); R4_FS | je 1/1/1; R4_FS 2/2/2 |
| 0/0/10 | Rollladen Schritt/Stopp | 1.007 | `Beschattung/Rollladen/SCHRITT_STOP/set` | R4_FS `bc43ceff` (23.2) | 2/2/2 mit 0/0/9 |
| 0/0/12 | Jalousie bewegen | 1.008 | `Beschattung/Jalousie/BEWEGEN/set` | R5-A, R5-B (20.3, 20.4); R5_FS | je 1/1/1; R5_FS 2/2/2 |
| 0/0/13 | Jalousie Schritt/Stopp | 1.007 | `Beschattung/Jalousie/SCHRITT_STOP/set` | R5_FS `b5288bdc` (23.3) | 2/2/2 mit 0/0/12 |

In allen Läufen: Sendefehler, abgelaufen, verworfen und wartend 0. Alle Einträge sind reale KNX-Telegramme mit
L_DATA_CON; die Offline-Kettentests (Kapitel 5) zählen hier nicht. Zusätzlich belegt E3-2 (7.8) den Ablehnungspfad
real (eingegangen 1, `abgelehnt_getrennt` 1, ausgeführt 0).

### 23.7 Bewertung [A]

- **K7 erfüllt:** reale 1.007-Telegramme auf 0/0/10 und 0/0/13 mit L_DATA_CON.
- **K10 erfüllt:** reale Fahr-/STOP-Folgen für Rollladen und Jalousie mit technischer Bestätigung und visueller
  Bestätigung des Benutzers.
- **K13 erfüllt:** reale, stimmige Sendewerk-Bilanz für alle neun sendenden Zuordnungen und die Zwei-Befehls-Sequenzen
  R4_FS und R5_FS.
- **Einschränkungen:** je ein Lauf, nur DOWN → STOP; real nur `STOP` auf den 1.007-GA (`STEP_UP`/`STEP_DOWN` nur
  offline; Kapitel 15, Nr. 2 und 3 weiterhin offen); keine Positionsrückmeldung; die erreichte Stellung hängt vom
  Abstand zwischen DOWN und STOP ab; KNX Virtual statt physischer Anlage; nur ein Team.
- K17 wurde nicht um R4_FS und R5_FS erweitert (Kapitel 21 unverändert).
- Die Aussagen «K7 und K10 bleiben offen» in 19.4, 20.5 und 22.7 geben den damaligen Stand wieder; massgebend ist
  Kapitel 11.

## 24. K15 und K20 – Entscheid des Benutzers und Nachführung des Entscheidungsprotokolls (04.12.2026)

### 24.1 K15 (a) – Nachsenden im selben Prozess

- **Entscheid des Benutzers (04.12.2026):** Der Offline-Nachweis T-P2-6 genügt. Ein zusätzlicher realer Replay-Test
  ist nicht erforderlich. Kapitel 15, Nr. 6 ist damit entschieden.
- **Vereinbarter Offline-Nachweis:**
  - Spezifikation T-P2-6: [AP7_0c_detailkonzept.md](AP7_0c_detailkonzept.md), Testkatalog («KNX-Unterbruch mit
    ausstehenden Befehlen: alle verworfen, protokolliert; nach Wiederverbindung nichts nachgesendet»).
  - `tests/bridge/test_sendewerk.py`, `test_t_p2_6_unterbruch`: 5 ausstehende Befehle → `verworfen_unterbruch` 5,
    Meldung «KNX getrennt: 5 ausstehende Befehle verworfen.»; neuer Befehl während der Trennung abgelehnt
    (`abgelehnt_getrennt` 1); nach der Wiederverbindung nichts gesendet.
  - Ergänzend `tests/bridge/test_knx_kanal.py`, `test_unterbruch_verwirft_wartende_und_sendet_nichts_nach` (Kanal mit
    Unterbruch und Wiederverbindung: nur der vor dem Unterbruch gesendete Befehl auf dem Bus, Bilanz stimmt) und
    `tests/bridge/test_sendewerk.py`, `test_t_ab_4_unterbruch` (Fahrbefehl und STOP beim Unterbruch).
  - Beide Testdateien sind versioniert und seit `8ce8ef8` unverändert. Vollständige Regression 1145/1145 am
    01.12.2026 (8.1); am 04.12.2026 erneut mit der Bridge-Suite ausgeführt und bestanden (501/501, 8.2).
- **Reale Ergänzung (7.8):** E3-2 (Befehl während der Trennung abgelehnt, 0 Sendeversuche) und E3-3 (Wiederverbindung
  ohne Replay, in einem neu gestarteten Prozess). Ein reales Nachsenden innerhalb desselben Prozesses bleibt **nicht
  real geprüft**; das ist durch den Entscheid gedeckt.

### 24.2 K15 (b) – AP7.6e4 erlassen

- **Entscheid des Benutzers (04.12.2026):** AP7.6e4 mit E4-A und E4-B wird **erlassen und nicht durchgeführt**. Für
  AP7.6 sind keine weiteren realen KNX-Tests vorgesehen.
- **Begründung des Benutzers:** Die vorhandenen realen Unterbruch- und Wiederanlauftests sowie der reproduzierbare
  Offline-Test T-P2-6 ergeben einen schlüssigen Nachweis. Der Benutzer erwartet keinen zusätzlichen Erkenntnisgewinn
  aus den kombinierten Unterbruchtests und geht nicht davon aus, dass diese nicht funktionieren würden.
- **Einordnung:** Bewusste **Abweichung vom ursprünglich geplanten Testumfang** (Kapitel 7.4 und 13). E4-A und E4-B
  sind **weder durchgeführt noch technisch bestanden**. Das kombinierte Verhalten (MQTT und KNX gleichzeitig getrennt
  und in beiden Reihenfolgen wieder verbunden) ist real nicht belegt; belegt sind die Einzelfälle in 7.8. «Ohne
  Restthreads» ist real nur indirekt belegt (Bridge jeweils mit `ok` beendet, keine Restprozesse) **[Ableitung]**.
- **Status K15:** Kapitel 11 enthält keine Abnahmeregel für ausdrücklich erlassene Teiltests. K15 wird deshalb als
  **ERFÜLLT MIT AUSDRÜCKLICHEM VERZICHT AUF AP7.6e4** geführt; die Abweichung bleibt ausgewiesen.

### 24.3 K20 – Nachführung des Entscheidungsprotokolls

- In [entscheidungsprotokoll.md](../architektur/entscheidungsprotokoll.md) wurden am 04.12.2026 nachgeführt: Stand,
  Änderungsverlauf, die Einträge P1 und P6 in «Offene technische Prüfungen» und ein neuer «Hinweis zu P1 / K4 und P6
  (Nachtrag 04.12.2026, AP7.6)». Die früheren Hinweise vom 24.11. und 29.11.2026 und der bisherige Wortlaut von P1
  und P6 bleiben erhalten.
- **P1/K4:** Senden über reale Zuordnungen **nachgewiesen** (alle 9 sendenden Zuordnungen des Testprofils); Rest
  benannt: GA-Bezeichnungen sind nur für ausgehende Monitoreinträge der Bridge real belegt, die Anzeige eingehender
  Telegramme in der GUI mit realen Zuordnungen nur offline; übrige DPT siehe P6.
- **P6 nach DPT getrennt:** 1.001 (Senden real nur EIN) und 1.008 real nachgewiesen; 1.007 und 3.007 real teilweise (nur die geprüften
  Werte); 5.001 real nur als Rückmeldung über 0/0/7; 5.003 nicht prüfbar (E27). P6 bleibt **teilweise**.
- **Nicht entschieden:** Die offenen Entscheide aus Kapitel 15 (Nr. 1: 3.007 `STOP` = 0 oder 8; Nr. 2 und 3:
  1.007 `INCREASE`/`DECREASE` und Schreibweise) bleiben offen und sind im Entscheidungsprotokoll als offen
  gekennzeichnet. Es wurde **keine** neue Architekturentscheidung eingetragen.
- **Bewertung K20 [A]:** Wortlaut «Entscheidungsprotokoll P1/K4, P6 nachführen»; Abnahme 7.6f: «P1/K4 nach Nachweis
  schliessen bzw. Rest benennen, P6 nach DPT getrennt nachführen». P1/K4 ist nach Nachweis bewertet und der Rest
  benannt, P6 ist nach DPT getrennt nachgeführt → **erfüllt**.

## 25. Abschluss AP7.6 (04.12.2026)

**Status: AP7.6 FACHLICH ABGESCHLOSSEN – MIT DOKUMENTIERTER REGRESSIONSEINSCHRÄNKUNG**

**Entscheid des Benutzers (04.12.2026):**

1. Die 69 Tests, die Prozessstarts benötigen, werden endgültig nicht nachgeholt.
2. Die heutige Regression wird mit 1076/1076 bestanden und 69 nicht ausgeführt dokumentiert.
3. Der vollständige Lauf 1145/1145 vom 01.12.2026 bleibt als historischer Nachweis erhalten.
4. K18 wird mit dieser Einschränkung bewertet.
5. AP7.6 wird fachlich mit dokumentierter Regressionseinschränkung abgeschlossen.

### 25.1 Abschlussprüfung

- Ausgangslage, Integrität und Archive ohne Abweichung: beide Dokumente, ETS-Projekt, Testprofil, Originaldateien,
  Quellcode, Werkzeug und Überwachungen unverändert; Archive R4_FS und R5_FS (Original- und Nachtrag-Manifest) sowie
  K17 je 0 Abweichungen.
- Dokumentprüfung: Kapitelnummern und interne Verweise auflösbar; keine persönlichen Pfade; Schweizer Schreibweise.
- Regression: Kapitel 8.2–8.4.

### 25.2 Endgültiger Kriterienstatus

| Kriterien | Status |
|---|---|
| K1–K4, K8, K11, K12 | erfüllt (real) |
| K5 | erfüllt (real, mit Wirkungsnachweis) |
| K6 | erfüllt (real) |
| K7, K10, K13 | **ERFÜLLT** (Kapitel 23) |
| K9, K17 | erfüllt im definierten Umfang |
| K14 | offline belegt; real nur S1 |
| K15 | **ERFÜLLT MIT AUSDRÜCKLICHEM VERZICHT AUF AP7.6e4** (Kapitel 24.2) |
| K16 | real **[Ableitung]** |
| K18 | **ERFÜLLT MIT DOKUMENTIERTER REGRESSIONSEINSCHRÄNKUNG** (Kapitel 8) |
| K19 | **NICHT PRÜFBAR** (F7) |
| K20 | **ERFÜLLT** (Kapitel 24.3) |

Massgebend sind die Einzelangaben in Kapitel 11.

### 25.3 Dokumentierte Einschränkungen (bleiben bestehen)

- Regression vom 04.12.2026 ohne die 69 Tests mit Prozessstarts (8.3); kein heutiger vollständiger Lauf.
- AP7.6e4 erlassen: kombinierter MQTT-/KNX-Unterbruch real nicht geprüft; «ohne Restthreads» nur indirekt belegt
  (24.2); Nachsenden im selben Prozess nur offline (T-P2-6, 24.1).
- Offene Codierungsfragen: 3.007 `STOP` sendet 0 statt 8 wie im Original (Kapitel 15, Nr. 1); 1.007
  `INCREASE`/`DECREASE` und Schreibweise (Nr. 2, 3). Es wurden keine Codierungsentscheide getroffen.
- KNX-Unterbruch wird erst nach etwa 80–110 s erkannt (gemessen 92,9 s, 7.8); Tcl-Meldung in der GUI-Suite
  (Kapitel 15, Nr. 8).
- Keine Positionsrückmeldung (0/0/11, 0/0/14); 5.003 nicht prüfbar; R3c bleibt nicht bestanden (Kapitel 16).
- Alle realen Prüfungen mit KNX Virtual und lokalem Broker auf einem Rechner, nur Team 3; keine physische Anlage.
- Anzeigeskalierung (DPI) und Fenstergrössen der Bridge-GUI sind im Protokoll AP7.5 dokumentiert, nicht Teil von AP7.6.

### 25.4 Offen

- Versionierung (Commit, Push) der AP7.6-Dateien (Kapitel 10) – nur nach separater ausdrücklicher Freigabe.
  **Nachtrag 05.12.2026 (historischer Zwischenstand vor dem Push):** lokaler Nachzug erledigt. Protokoll und Entscheidungsprotokoll sind mit `cb36f06`
  versioniert und auf `origin/main` veröffentlicht, die übrigen sechs Dateien mit dem Nachzug `07c2743` lokal
  versioniert. Der Push auf `origin/main` ist weiterhin offen (Kapitel 10).
  **Nachtrag 05.12.2026 (Veröffentlichung): erledigt.** `07c2743` und `8091a54` sind am 05.12.2026 auf
  `origin/main` veröffentlicht; die Versionierung von AP7.6 ist vollständig abgeschlossen (Kapitel 10).

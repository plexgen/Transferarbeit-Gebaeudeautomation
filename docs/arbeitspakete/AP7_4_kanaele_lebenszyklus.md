# AP7.4 – Kanäle, Sendewerk, Vermittler und Lebenszyklus der Bridge: Protokoll

| | |
|---|---|
| **Arbeitspaket** | AP7 KNX-MQTT-Bridge, Schritt 7.4 (Kanäle, Sendewerk, Lebenszyklus), Etappen 7.4a–7.4c, 7.4e-1 bis 7.4e-4c, Korrektur KNX-Thread-Ende, 7.4f-1 |
| **Status** | 7.4a–7.4c **abgenommen und versioniert** (`3254414`, `f8d62d0`); 7.4e-1 bis 7.4e-4c **fachlich abgenommen**; Korrektur KNX-Thread-Ende umgesetzt und in 7.4f-1 mitgeprüft; 7.4f-1 abgenommen; **7.4e/7.4f noch nicht versioniert**. **Nachtrag 29.11.2026:** 7.4e bis 7.4f-3 versioniert mit Commit `3061855` (in `origin/main`); 7.4f-4 (Gesamtprüfung) abgeschlossen; die Korrekturen 7.4f-4a/4b und diese Nachführung 7.4f-4c sind **noch nicht versioniert**. **Nachtrag 11.12.2026:** 7.4f-4 ist mit `5152bb9`, 7.4f-5 mit `a9b2a2d` versioniert, beide vom 29.11.2026 und auf `origin/main` (Git-Historie). Die formale Gesamtfreigabe von AP7.4 bleibt offen (Schlussabnahme, E-R-11). **Nachtrag 29.12.2026:** Der Auftraggeber hat die gemeinsame formelle Abnahme dieses Pakets mit AP1.1, AP2.1, AP3, AP4 und AP7.4 für die Schlussabnahme genehmigt (E-R-11; Auftrag «Etappe 5»); **vollzogen am 30.12.2026** mit der persönlichen Bestätigung des Auftraggebers für dieses Paket ([Schlussabnahmeprotokoll](nachweise/Schlussabnahme_Transferarbeit.md) Abschnitt 2). Die Gesamtschlussabnahme der Transferarbeit ist am 30.12.2026 erteilt (Schlussabnahmeprotokoll Abschnitt 8). Dokumentierte Einschränkungen und offene Nachweise bleiben bestehen |
| **Datum** | 26.11.2026 bis 28.11.2026; Nachträge 29.11.2026 (7.4f-4a bis 7.4f-4c) |
| **Ausgangsstand** | `main` = `origin/main` = `9ac9ca7` (AP7.3 versioniert); Stand dieses Protokolls: `f8d62d0` plus unversionierte 7.4e-Dateien |
| **Grundlage** | Detailkonzept [AP7_0c_detailkonzept.md](AP7_0c_detailkonzept.md), Fassung 8, Kapitel 4.1, 4.2, 5, 6, 7.3–7.5, 8.2, 8.3; [Entscheidungsprotokoll](../architektur/entscheidungsprotokoll.md) E35; Entscheide E-7.4-1 bis E-7.4-14, R1–R8, P-7.4e-1 bis P-7.4e-12, D1–D7 (Kapitel 3) |

Kennzeichnung: **[geprüft]** durch Tests oder Codeanalyse in AP7.4 nachgewiesen; **[Konzept]** aus dem
Detailkonzept bzw. den Entscheiden übernommen, in AP7.4 nicht eigenständig nachgewiesen; **[geplant]** spätere
Arbeit, nicht umgesetzt.

---

## 1. Ausgangslage, Ziel und Abgrenzung

**Ausgangslage:** Nach AP7.3 lagen die Mapping-Engine ohne Ein-/Ausgabe (AP7.2, [AP7_2_engine.md](AP7_2_engine.md))
sowie `bridge.json` und die aktive Mapping-Konfiguration nach E15 (AP7.3, [AP7_3_konfiguration.md](AP7_3_konfiguration.md))
vor. Es gab weder Verbindungen zu MQTT und KNX noch ein Sendewerk, einen Vermittler oder einen Programmeinstieg.

**Ziel:** Die Bridge als lauffähige Konsolenanwendung (E-7.4-11a) ohne Oberfläche: Sendewerk mit Warteschlange,
Gültigkeit, Rate und Abhängigkeitsregel (Detailkonzept 7.3–7.5), KNX- und MQTT-Kanal, Vermittler zwischen Kanälen,
Engine, Sendewerk und Diagnose, Konfigurationswechsel zur Laufzeit, Tick für Funktionsbausteine, kontrollierter
Lebenszyklus und `python -m bridge --team N`.

**Nicht Teil von AP7.4:** Tkinter-Oberfläche (AP7.5, E25); Testprofil im Format 1 unter `config/test/` und Tests
mit KNX Virtual (AP7.6, F-E); zwei Teams, Fehler und Wiederanlauf an echten Systemen, Installations- und
Bedienungsdokumentation (AP7.7); KNX-Leseabfragen beim Start (V-4); produktive Funktionsbausteine (F4, O-5).

### 1.1 Etappen

| Etappe | Inhalt | Ergebnis |
|---|---|---|
| 7.4a | Analyse des Lebenszyklus und Entscheide E-7.4-1 bis E-7.4-14 (nur lesend) | Entscheide angenommen 26.11.2026 |
| 7.4b | `sendewerk.py` mit T-P2-, T-AB- und T-LAST-Tests; Nachbesserung (STOP-Meldungen, Bereinigungsreihenfolge) | abgenommen 26.11.2026, Commit `3254414` |
| 7.4c | `knx_kanal.py`, `mqtt_kanal.py` (Option B, E35), Korrektur `KnxKanal.beenden()` aus dem eigenen Thread | abgenommen 27.11.2026, Commit `f8d62d0` |
| 7.4e-1 | `diagnose.py`; Korrekturen Ruhezeit der Meldungsgruppen und POSIX-Pfade; Stabilisierung `test_17` | fachlich abgenommen |
| 7.4e-2 | `vermittler.py`: Datenflüsse MQTT ↔ KNX | fachlich abgenommen |
| 7.4e-3 | Konfigurationswechsel und Tick im Vermittler; Korrekturen Frist, Teilaktivierung, Abo-Prüfung | fachlich abgenommen |
| 7.4e-4a | `Vermittler.wechsel_abwarten(frist)` | fachlich abgenommen |
| 7.4e-4b | `lebenszyklus.py` (Klasse `Bridge`) | fachlich abgenommen |
| 7.4e-4c | `__main__.py` (CLI, Signale, Exit-Codes) | fachlich abgenommen |
| Korrektur | Bereinigung ausstehender asyncio-Aufgaben beim Ende des KNX-Threads (`knx_kanal.py`) | umgesetzt, in 7.4f-1 mitgeprüft |
| 7.4f-1 | Regression, Stabilitätsläufe, GUI-Selbsttest | abgenommen |
| 7.4f-2 | dieses Protokoll, Gesamtarchitektur nachgeführt | abgenommen, versioniert `3061855` |
| 7.4f-3 | E35-Nachtrag, Docstring `src/bridge/__init__.py` | abgenommen, versioniert `3061855` |
| 7.4f-4 | technische Gesamtprüfung (nur lesend): 4 mittlere, 9 niedrige Befunde | abgeschlossen |
| 7.4f-4a | M1 (MQTT-Kanal vollständig beenden), M2 (gespeicherte und aktive Konfiguration), M3/M4 (Dokumentation); Bewertung N1–N9 | umgesetzt, unversioniert |
| 7.4f-4b | M2 Ausnahmefall (aktiv aus der laufenden Engine abgeleitet, Stand «inkonsistent»), N3 (unerwartete Ausnahmen in der MQTT-Erstverbindung) | umgesetzt, unversioniert |
| 7.4f-4c | Nachführung dieses Protokolls und der Gesamtarchitektur | in Prüfung; **Nachtrag 29.11.2026:** 7.4f-4a bis 7.4f-4c abgenommen und versioniert mit `5152bb9` |
| 7.4f-5 | reale MQTT-Integration mit Paho: öffentlicher Mosquitto-Testbroker und isolierte lokale Mosquitto-Testinstanz; `broker` Pflicht (E36) | geprüft, unversioniert – [AP7_4f5_mqtt_integration.md](AP7_4f5_mqtt_integration.md) |

Die in 7.4a geplante Etappe 7.4d (MQTT-Kanal) wurde mit dem Auftrag zu 7.4c zusammengelegt; eine Etappe 7.4d gibt
es nicht. Die in 7.4a als «Vermittler, `__main__`, `diagnose`, Lebenszyklus» geplante Etappe 7.4e wurde in 7.4e-1
bis 7.4e-4c unterteilt. Weitere Schritte von 7.4f (f-2 dieses Protokoll, f-3 E35-Zahlen und Docstring, f-4
Gesamtprüfung, f-5 reale Integrationstests) sind zum Zeitpunkt dieses Protokolls **[geplant]** bzw. in Arbeit.

### 1.2 Dateien (Prüfzeitpunkt 28.11.2026)

| Datei | Etappe | Stand | SHA-256 |
|---|---|---|---|
| `src/bridge/sendewerk.py` | 7.4b | versioniert `3254414` | `15087b0f48c7c66dde65e45a34bf3ecc0ed1a1a29fe2b9945beb99865b9ce49b` |
| `src/bridge/knx_kanal.py` | 7.4c, Korrektur | geändert gegenüber `f8d62d0` | `74a44ea61d32ce5fe3c8763e44b461517e354551ee0c6ae2a71a0bdaeb2d672b` |
| `src/bridge/mqtt_kanal.py` | 7.4c | versioniert `f8d62d0` | `b7afb0f58ce7785e82d9ffdec6eab4ca457b10c8df9347d27290c3f756f40515` |
| `src/bridge/diagnose.py` | 7.4e-1 | unversioniert | `81b210f260b514083008467c6fe373c1a9adebf96142f857e2eb40f9fef1a390` |
| `src/bridge/vermittler.py` | 7.4e-2, e-3, e-4a | unversioniert | `ae919d9287c88f441197ec4b4bca3e58786a0d05d9fdcc60fa57d7fa1ddb5eab` |
| `src/bridge/lebenszyklus.py` | 7.4e-4b | unversioniert | `b5bb5871159bb227a947717f9b2e45b7fe92498955de1b55e7cb7a96af510019` |
| `src/bridge/__main__.py` | 7.4e-4c | unversioniert | `93e7c618662c0b9e1a3a9ba255e4718d3c649019393b3bef6d8a160aa4a6cc0b` |
| `tests/bridge/test_sendewerk.py` | 7.4b | versioniert `3254414` | `0fc16ed73ade587e10a5d7a6929aba9a1628e89bcbc56460a0562e23d1413326` |
| `tests/bridge/test_knx_kanal.py` | 7.4c, Korrektur | geändert gegenüber `f8d62d0` | `60b406f338ccf3ed202ccf33d1132a30a38b691033cc1ed558ae23d02c592353` |
| `tests/bridge/test_mqtt_kanal.py` | 7.4c | versioniert `f8d62d0` | `0825318722ede31c70d319b51e86a4487b9897b8cfc6e09b6dbd7bbb1e29229d` |
| `tests/bridge/test_diagnose.py` | 7.4e-1 | unversioniert | `48234d5997eb165c5392992e8895bba9c7cd9f66f8c54d86c1c2c370df81fae9` |
| `tests/bridge/test_vermittler.py` | 7.4e-2 (`test_v19_statisch` angepasst in e-3) | unversioniert | `220a1b1695cf7e862f3ec5013ccae300dabe66953544b970b8b94589bb60b4a0` |
| `tests/bridge/test_konfigwechsel_tick.py` | 7.4e-3, e-4a | unversioniert | `0c56e03e6e9a1275afd38402e707db6cbccb512e61619bfd2ea8996f353c3d4f` |
| `tests/bridge/test_lebenszyklus.py` | 7.4e-4b | unversioniert | `e37f575c2bef43d7fc1e8d3debd29024f234b3973b37c7c40a1f35206f5d5eed` |
| `tests/bridge/test_main.py` | 7.4e-4c | unversioniert | `ee5e5a2e8a11e49a94df6c227b5b7edd65308a192d4c0ae281311b3b8b932ad0` |
| `docs/architektur/entscheidungsprotokoll.md` | 7.4c (E35) | versioniert `f8d62d0` | – |

`src/common/`, `src/web/`, `src/dozent/`, `config/`, `original/`, AP7.1–AP7.3 (`engine.py`, `bausteine.py`,
`einstellungen.py`, `aktive_konfig.py`, `__init__.py`) und die übrigen Tests sind in AP7.4 unverändert.

**Nachtrag 29.11.2026 (AP7.4f-4a/4b):** Die Tabelle oben gibt den Prüfzeitpunkt 28.11.2026 wieder und bleibt
unverändert. Seither geändert (unversioniert, Stand nach AP7.4f-4b):

| Datei | Änderung | SHA-256 |
|---|---|---|
| `src/bridge/mqtt_kanal.py` | M1, N3 | `700453bd28ce5b7e9d926e9cf82cc9053e8c5f1d5ac2e1d8e5ba11bcfc1d3c10` |
| `src/bridge/vermittler.py` | M2 | `7170f75f57b24e9ceaea7fa9ba25d9241e0ed62292f15b7334abb94581cd112a` |
| `src/bridge/aktive_konfig.py` | M2 (Erweiterung der AP7.3-Datei; Verhalten ohne Vermittler unverändert) | `d2fa1e76f8084fdc967dd5097b31f3ed9129a51497ea225ec282cfbc1b8018b9` |
| `tests/bridge/test_mqtt_kanal.py` | Tests M1, N3 | `363061b55d34733dbdf92468c9d088a80e9be1d94b915b2e4705f8261568534d` |
| `tests/bridge/test_konfigwechsel_tick.py` | Tests M2; drei Zusicherungen angepasst, die den M2-Fehler festschrieben | `f7e8f2866bc918b8e8ad6fb8f3c5c9b780ac59e6131ea6e7cdd985b8c682c40e` |

`src/bridge/__init__.py` wurde in AP7.4f-3 geändert (Docstring) und mit `3061855` versioniert.

## 2. Architektur und Komponenten

### 2.1 Überblick

```mermaid
flowchart LR
    CLI["__main__.py<br/>CLI, Signale, Exit-Codes"] --> B["lebenszyklus.py<br/>Bridge"]
    B --> D["diagnose.py<br/>Diagnose"]
    B --> AK["aktive_konfig.py<br/>AktiveKonfiguration (AP7.3)"]
    B --> V["vermittler.py<br/>Vermittler"]
    B --> K["knx_kanal.py<br/>KnxKanal"]
    B --> M["mqtt_kanal.py<br/>MqttKanal"]
    AK --> BE["MappingEngine<br/>Bereitstellung"]
    V --> E["engine.py<br/>MappingEngine (AP7.2)"]
    V --> S["sendewerk.py<br/>Sendewerk"]
    V --> D
    K --> S
    M -->|"call_soon_threadsafe"| V
    K -->|"ereignis über Weiche"| V
    K --> X["xknx 3.20.0"]
    M --> P["common.mqtt_hilfe<br/>paho-mqtt 2.2.0"]
```

Threads [geprüft]: Hauptthread (CLI, wartet), KNX-Thread `knx-kanal` mit eigener asyncio-Schleife (Engine,
Sendewerk, Vermittler, Tick, Wartung, xknx), Paho-Thread und `mqtt-verbinden` (nur Übergabe in die Schleife),
Worker `konfig-wechsel` (ein `ThreadPoolExecutor` mit `max_workers=1`, nur Vorbereitung eines Wechsels).

### 2.2 Komponenten und Schnittstellen [geprüft]

| Modul | Verantwortung | Wichtigste Schnittstellen | Abhängigkeiten |
|---|---|---|---|
| `sendewerk.py` | FIFO-Warteschlange mit Gültigkeit `g`, Rate `r`, Grenze `q`; Abhängigkeitsregel «offene Verwerfung» für DPT 1.008/1.007; zwölf Zähler mit Bilanz; zusammengefasste Meldungen; nur in der KNX-Schleife | `Sendewerk(telegrammrate, warteschlange_max, gueltigkeit_s, uhr, *, verbunden, tabelle, melden)`, `annehmen(befehl, angenommen, tabelle)`, `entnehmen()`, `gesendet(befehl, fehler)`, `faellig_ab()`, `verbindung()`, `konfigwechsel()`, `beenden()`, `zaehler`, `bilanz_ok()`, `startmeldungen()` | `.engine` (Datentypen) |
| `knx_kanal.py` | eigener Thread mit asyncio-Schleife; Verbindungsaufbau und Wiederverbindung alle 3 s; Empfang (Write/Response, Read ignoriert, Echo S5); einziger Sendeablauf über `cemi_handler.send_telegram` (E35); Versionsschutz xknx 3.20.0; Aufräumen ausstehender Aufgaben vor dem Schliessen der Schleife | `KnxKanal(sendewerk, host, port, *, xknx_fabrik, ereignis, wiederholung_s, uhr, xknx_version)`, `starten()`, `beenden(frist)` (`True`/`False`/`STOPP_ANGEFORDERT`), `loop`, `im_kanal()`, `annehmen()`, `wecken()`, `laeuft`, `verbunden`; `KnxEreignis`, `KnxVersionFehler`, `pruefe_xknx_version()` | xknx |
| `mqtt_kanal.py` | Unterklasse von `MqttVerbindung`; Zeitstempel und Prüfung S2 im Paho-Thread, Übergabe mit `call_soon_threadsafe`; retained `…/set` verwerfen (E-7.4-3a); Erstverbindung mit Wiederholung, auch nach unerwarteten Ausnahmen (N3, 4.11); Abos (S1) und Status (S4); vollständiges Beenden in jedem Verbindungszustand (M1, 4.11) | `MqttKanal(team, basis, broker, port, loop, *, empfang, zustand, retained_set, client_klasse, uhr, wiederholung_s, verbindungs_timeout)`, `starten()`, `beenden(timeout=5)` → `True` nur bei tatsächlichem Stopp, `stopp_fehler` (Fehler des letzten `beenden()`), `abos_setzen(rels)` → `(sorted(neu − alt), sorted(alt − neu))`, `abos`, `status_melden()`, `zaehler` (u. a. `erstverbindung_fehlgeschlagen`, `erstverbindung_unerwartet`, `verworfen_beendet`); `MqttEingang`, `MqttZustand` | `common.mqtt_hilfe`, `common.topics` |
| `diagnose.py` | Protokoll-Ringpuffer (1000), Telegrammmonitor (500), Zusammenfassung von Massenmeldungen, Komponenten-Zähler, thread-sicheres Abbild, Pfadbereinigung | `Diagnose(*, uhr, ausgabe, bekannte_pfade, …)`, `eintragen()`, `meldung()`, `knx_ereignis()`, `mqtt_zustand()`, `komponente()`, `fortschreiben()`, `abschliessen()`, `abbild()`; `pfade_entfernen()` | keine Projektmodule (kein xknx, kein Paho) |
| `vermittler.py` | Datenflüsse zwischen Kanälen, Engine, Sendewerk und Diagnose; Konfigurationswechsel; Tick; ausnahmefeste Rückrufe. **In der KNX-Schleife:** Datenflüsse und Engine-Verarbeitung (MQTT → KNX, KNX → MQTT, Tick, Wartung) sowie die Umschaltung bei einem Wechsel. **Ausserhalb:** Vorbereitung eines Wechsels im Worker `konfig-wechsel` (Vorbedingungen, `AktiveKonfiguration.uebernehmen()`); `konfiguration_uebernehmen()`, `stoppen()`, `wechsel_abwarten()` und `abbild()` dürfen von aussen aufgerufen werden. Übergabe in die Schleife thread-sicher über `call_soon_threadsafe` (vgl. Gesamtarchitektur 5.2) | `Vermittler(engine, sendewerk, diagnose, *, uhr, schlafen)`, `anschliessen()`, `mqtt_eingang()`, `mqtt_zustand()`, `knx_ereignis()`, `wartung()`, `konfiguration_anbinden()`, `konfiguration_uebernehmen(datei)` → `Future[Wechselergebnis]`, `wechsel_abwarten(frist)`, `tick_aktualisieren()`, `stoppen()`, `abbild()`; `abos_vollstaendig`, `tick_korrekt`, `vollstaendig_aktiv`, `konfigurationsstand` → eine der Konstanten `STAND_GESPEICHERT_NICHT_AKTIV`, `STAND_AKTIV_UNVOLLSTAENDIG`, `STAND_VOLLSTAENDIG`, `STAND_INKONSISTENT` (4.5); `TEXT_UNVOLLSTAENDIG`, `TEXT_INKONSISTENT`; `sendewerk_melder()`, `naechster_tick()` | `.engine` |
| `aktive_konfig.py` (AP7.3, ergänzt in AP7.4f-4a/4b) | aktive Mapping-Konfiguration nach E15 (prüfen, atomar speichern, aktivieren, beim Start laden). Im externen Aktivierungsmodus (Bridge) werden `aktiv` und `herkunft` aus der Tabelle abgeleitet, mit der die laufende Engine tatsächlich arbeitet; eine unbekannte Tabelle wird nie als bekannte aktive Konfiguration ausgegeben (`aktiv_bekannt=False`, `aktiv` und `herkunft` `None`). Ohne `aktivierung_extern()` unverändert wie in AP7.3. Reihenfolge: `starten()` vor `aktivierung_extern()` | `AktiveKonfiguration(pfad, team, engine)`, `starten()`, `uebernehmen(quelldatei)` → `Uebernahme`; `aktivierung_extern(laufende_engine)` (einmalig; `TypeError` ohne `MappingEngine`, `ValueError`, wenn sie nicht mit derselben Tabelle beginnt, `RuntimeError` beim zweiten Aufruf); `aktiv`, `herkunft`, `aktiv_bekannt`, `gespeichert`, `gespeichert_herkunft`, `gespeichert_ist_aktiv` | `.engine`, `common.import_export`, `common.konfiguration`, `common.mapping`, `common.topics` |
| `lebenszyklus.py` | Aufbau, Start, Wartungszyklus und kontrolliertes Herunterfahren aller Komponenten; gemeinsame Uhr (R8); Logdatei | `Bridge(konfiguration, ordner, *, hinweise, uhr, schlafen, xknx_fabrik, client_klasse, xknx_version, Fristen…, logdatei)`, `starten()`, `beenden()` → `Beendigung`, `laeuft`, `schritte`; `STARTSCHRITTE`, `STOPPSCHRITTE` | alle Bridge-Module, `common.mapping` |
| `__main__.py` | CLI, Teamordner, `bridge.json`, Konsolen-Logging, Signale, Exit-Codes | `main(argv=None, *, bridge_klasse, bridge_optionen, intervall, konsole) -> int`, `parser()`, `teamordner()` | `.lebenszyklus`, `.einstellungen`, `.aktive_konfig.ohne_pfad`, `.knx_kanal.KnxVersionFehler`, `common.konfiguration`, `common.topics` |

## 3. Entscheide

### 3.1 AP7.4a: E-7.4-1 bis E-7.4-14 (angenommen 26.11.2026)

| Nr. | Frage | Entscheid | Umsetzung |
|---|---|---|---|
| E-7.4-1 | Startargumente | `--team` Pflicht, `--konfig` = anderes Stammverzeichnis für `team<n>` | `__main__.py` [geprüft] |
| E-7.4-2 | Erster Start ohne `bridge.json` | Fehler, Exit-Code ≠ 0 (2); Schalter `--einrichten` optional | Exit 2 [geprüft]; `--einrichten` nicht umgesetzt |
| E-7.4-3 | Retained `…/set` beim (Neu-)Start | verwerfen und zählen; Ort: `mqtt_kanal` (eigener Rückruf, `common` unverändert) | `RETAINED_VERWERFEN`, Zähler `verworfen_retained` [geprüft] |
| E-7.4-4 | Erste MQTT-Verbindung scheitert | eigene Wiederholung im `mqtt_kanal` | Thread `mqtt-verbinden`, 3 s [geprüft] |
| E-7.4-5 | Erste KNX-Verbindung scheitert | eigene Wiederholung alle 3 s im `knx_kanal` | auch für die Wiederverbindung, `auto_reconnect` aus [geprüft] |
| E-7.4-6 | Senden und Erkennen von Sendefehlern | eigener `Telegram`, Warten auf die Sendeschnittstelle von xknx (interne API) | konkretisiert als E35 (Option B) [geprüft] |
| E-7.4-7 | Befehle aus der alten Tabelle beim Wechsel | Tabellenverweis und Vergleich vor/nach | Vermittler und Sendewerk [geprüft] |
| E-7.4-8 | Ablauf des Wechsels | `uebernehmen()` → bei Erfolg Sendewerk `konfigwechsel`, Abos anpassen | über Bereitstellungs-Engine (P-7.4e-1) und Umschaltung in der Schleife [geprüft] |
| E-7.4-9 | Status während MQTT-Trennung | Standard behalten (Paho reiht ein), nur zählen | Zähler `status_waehrend_trennung` [geprüft] |
| E-7.4-10 | Umfang von `diagnose.py` | minimal: Zähler, Ringpuffer, Zusammenfassung | [geprüft]; Anzeige in AP7.5 [geplant] |
| E-7.4-11 | Bedienung ohne Oberfläche | Konsolenbetrieb `python -m bridge --team n`, Ende mit Ctrl+C | [geprüft] |
| E-7.4-12 | Takt für `tick` | alle 100 ms nur bei aktiven Bausteinen | [geprüft] |
| E-7.4-13 | Einzelinstanz je Team erzwingen | später | nicht umgesetzt |
| E-7.4-14 | Status-Schnittstelle | Abruf eines Abbilds jetzt | `Vermittler.abbild()` / `Diagnose.abbild()` [geprüft] |

### 3.2 Entscheide in AP7.4b und AP7.4c

| Gegenstand | Entscheid | Umsetzung |
|---|---|---|
| STOP-Meldungen (DPT 1.007) | erscheinen auf allen Verwerfungswegen genau einmal und immer einzeln, nicht in der Sekunden-Zusammenfassung (bestätigte Regel, Nachbesserung 7.4b) | [geprüft] |
| Reihenfolge in `Sendewerk.annehmen()` | Kopf bereinigen → beendet? → Tabellenverweis → KNX verbunden? → Grenze → annehmen (Nachbesserung 7.4b) | [geprüft] |
| Befehl aus älterer Tabelle | zählt als `angenommen` und `verworfen_konfigwechsel` (zwölf Zähler, Bilanz bleibt) | [geprüft] |
| Senden in zwei Schritten | `entnehmen()` / `gesendet()`, damit der Kanal das tatsächliche Ergebnis abwarten kann | [geprüft] |
| Senden über xknx (Abbruchbedingung 7.4c) | Option B: `await xknx.cemi_handler.send_telegram(telegram)`; Varianten A (Rückruf), C (`process_telegram_outgoing`), D (Bedeutung ändern) verworfen → **E35** | [geprüft] |
| `KnxKanal.beenden()` aus dem eigenen Thread | Stopp anfordern, nicht warten, Rückgabe `STOPP_ANGEFORDERT` (Wahrheitswert False) | [geprüft] |

### 3.3 Planung AP7.4e: P-7.4e-1 bis P-7.4e-12 (Auftrag 1, freigegeben; P-7.4e-11 geändert, P-7.4e-10 mit genehmigter Abweichung)

Die Bezeichnungen P-7.4e-1 bis P-7.4e-12 gelten nur für die Planung von AP7.4e (Bericht «AP7.4e Auftrag 1»,
dort ursprünglich «P1–P12»). Sie sind **nicht** zu verwechseln mit den offenen technischen Prüfungen P1–P11 des
[Entscheidungsprotokolls](../architektur/entscheidungsprotokoll.md) und den Präzisierungen P1–P4 (E31–E34) im
[Detailkonzept](AP7_0c_detailkonzept.md).

| Nr. | Entscheid | Umsetzung |
|---|---|---|
| P-7.4e-1 | Konfigurationswechsel über eine Bereitstellungs-Engine im Worker, Anwendung in der Schleife | [geprüft] |
| P-7.4e-2 | aktive Konfiguration vor den Kanälen laden (Abweichung von der Reihenfolge in Konzept 8.2) | Startschritt 6 vor 10 [geprüft] |
| P-7.4e-3 | falsche xknx-Version: Bridge beendet sich, Exit 3 | [geprüft] |
| P-7.4e-4 | Exit-Codes 0, 1, 2, 3 | [geprüft] |
| P-7.4e-5 | Logging: Konsole und rotierende Datei `bridge.log` | Datei im Lebenszyklus, Konsole in `__main__` [geprüft] |
| P-7.4e-6 | Massenhafte Engine-Meldungen je Quelle zusammenfassen | Gruppen `mqtt:<rel>` bzw. `knx:<ga>` [geprüft] |
| P-7.4e-7 | Ringpuffer: Protokoll 1000, Monitor 500 | [geprüft] |
| P-7.4e-8 | `--konfig` wie der Standardordner prüfen (lokal, nicht OneDrive, keine Freigabe; E5) | `pruefe_lokaler_pfad` [geprüft] |
| P-7.4e-9 | Tick bei Überlauf: verpasste Takte nicht nachholen | `naechster_tick()` [geprüft] |
| P-7.4e-10 | **ursprünglich:** «Statusabbild: von aussen mit Frist, aus der Schleife direkt» | **geänderte Umsetzung, vom Benutzer genehmigte Abweichung** (siehe unten) [geprüft] |
| P-7.4e-11 | Test-Fakes in neuen Tests **nachbilden**, nicht aus anderen Testmodulen importieren (Änderung durch den Benutzer) | [geprüft] |
| P-7.4e-12 | E35-Testzahlen später in einem separaten Dokumentationsschritt nachführen | [geplant] (AP7.4f-3) |

**P-7.4e-10 – Statusabbild: ursprünglicher Entscheid und genehmigte Abweichung**

| | |
|---|---|
| Ursprünglicher Entscheid (Wortlaut) | «Statusabbild: von aussen mit Frist, aus der Schleife direkt». Kontext im selben Bericht: Aufrufe aus dem KNX-Thread rechnen direkt, Aufrufe von aussen warten mit Frist |
| Genehmigte geänderte Umsetzung | `Vermittler.abbild()` gibt das thread-sichere, unveränderliche `Diagnose.abbild()` zurück. Der Abruf erfolgt aus jedem Thread gleich, ohne Zugriff auf die KNX-Schleife und ohne Warten; die Sperre der Diagnose gilt nur für das Kopieren. Die Werte der Komponenten (Vermittler, Sendewerk, MQTT, KNX) stammen aus der letzten `wartung()`, die der Lebenszyklus jede Sekunde in der KNX-Schleife ausführt |
| Status | **Abweichung vom ursprünglichen Entscheid, vom Benutzer am 28.11.2026 genehmigt** (Abschluss der Nachprüfung AP7.4f-2) |
| Einschränkung Aktualität | Werte der Komponenten bis etwa 1 s alt; läuft die Wartung nicht mehr, beliebig alt. `DiagnoseAbbild.zeit` ist der Zeitpunkt des Abrufs, nicht der letzten Wartung |
| Einschränkung Frist | kein Timeout, kein Fehlerfall beim Abruf |
| Einschränkung Fehlererkennung | keine explizite Erkennung einer blockierten oder beendeten KNX-Schleife über das Abbild; ein unerwartetes Ende des KNX-Threads erkennt nur `__main__` über `Bridge.laeuft` (4.9) |
| Tests | Abruf aus einem anderen Thread, Unveränderlichkeit, Konsistenz bei Gleichzeitigkeit (`test_diagnose` 14–17, `test_vermittler` V17); kein Test mit blockierter oder beendeter Schleife |

### 3.4 Vermittler: R1–R8 (Leseanalyse 7.4e-2, bestätigt)

| Nr. | Entscheid |
|---|---|
| R1 | Der Vermittler fängt Ausnahmen seiner Rückrufe ab; die Kanäle bleiben unverändert |
| R2 | Konstruktor prüft `sendewerk.tabelle is engine.tabelle`, sonst `ValueError` |
| R3 | keine textbasierte Erkennung der Retained-Meldung; Zustandsrückruf bleibt unverändert |
| R4 | die Bezeichnung der Zuordnung genügt für Sendewerk-Meldungen |
| R5 | erfolgreiche MQTT-Eingänge nur zählen, nicht protokollieren |
| R6 | `wartung()` ohne eigenen Takt; der Takt kommt mit dem Lebenszyklus |
| R7 | eigenes Modul `src/bridge/vermittler.py` (nicht in `__main__`) |
| R8 | gemeinsame Zeitbasis `time.monotonic` für Sendewerk und MQTT-Kanal (und Vermittler, Diagnose, KNX-Kanal) |

### 3.5 Konflikte in AP7.4e-3 und gewählte Varianten

| Konflikt | Befund | gewählte Variante |
|---|---|---|
| 1 – E15-Reihenfolge | `AktiveKonfiguration.uebernehmen()` speichert vor dem Aktivieren; eine neue Tabelle ist erst danach bekannt | **A:** prüfbare Vorbedingungen vor `uebernehmen()`; Fehler danach eindeutig als «Gespeichert, aber nicht vollständig aktiv; nach Neustart geladen.»; AP7.3 unverändert |
| 2 – Atomarität der Abos | Abo-Änderungen beim Broker sind asynchron | **A:** Atomarität innerhalb der Bridge; Abo-Fehler zählen, Sollstand merken, in `wartung()` wiederholen |
| 3 – `test_v19_statisch` | Test schloss Worker und Timer aus | **A:** Test gezielt angepasst (Importe `concurrent.futures`, `time`; genau ein `create_task` in `tick_aktualisieren`, genau ein `ThreadPoolExecutor(max_workers=1)`) |
| Abo-Rückgabevertrag | `abos_setzen()` meldet keine fehlgeschlagenen Topics | **A:** Prüfung am öffentlichen Vertrag: exakter Rückgabewert `(sorted(soll − vorher), sorted(vorher − soll))` und `abos == soll`; kein erfundenes Rückgabefeld |

### 3.6 Lebenszyklus: D1–D7 (freigegeben)

| Nr. | Entscheid |
|---|---|
| D1 | `Vermittler.wechsel_abwarten(frist)` |
| D2 | Wartungszyklus als Aufgabe in der bestehenden KNX-Schleife, 1 s, ohne Nachholen |
| D3 | Fehler in einem Schritt des Herunterfahrens → Exit 1; übrige Schritte laufen weiter |
| D4 | MQTT-Verbindungs-Timeout im Lebenszyklus 5 s |
| D5 | KNX-Frist beim Herunterfahren 10 s |
| D6 | KNX-Ereignis-Weiche: vor dem Anschliessen nur Diagnose, danach Vermittler |
| D7 | `bridge.log` im Teamordner, rotierend 5 Dateien à 1 MB |

## 4. Abläufe

### 4.1 MQTT → KNX [geprüft]

```mermaid
sequenceDiagram
    participant P as Paho-Thread
    participant M as MqttKanal
    participant V as Vermittler (KNX-Schleife)
    participant E as MappingEngine
    participant K as KnxKanal
    participant S as Sendewerk
    P->>M: on_message(topic, payload, retain, qos)
    M->>M: angenommen = uhr() und Prüfung S2 (Team, …/set)
    M->>V: call_soon_threadsafe(_zustellen)
    Note over M,V: retained …/set wird verworfen und gezählt (E-7.4-3)
    V->>V: angenommen ≤ Wechselgrenze? dann verwerfen
    V->>E: t0 = tabelle, dann mqtt_zu_knx(rel, text, angenommen)
    V->>V: Tabelle gewechselt? dann Ergebnis verwerfen
    V->>K: annehmen(befehl, angenommen, tabelle=t0)
    K->>S: annehmen(...)
    K->>K: Sendeablauf entnehmen() → send_telegram → gesendet(befehl, fehler)
```

Einträge eines Ergebnisses werden in ihrer Reihenfolge einzeln geschützt verarbeitet: `KnxBefehl` an das
Sendewerk (eine Ablehnung meldet das Sendewerk selbst, der Vermittler zählt nur `befehle_abgelehnt`),
`MqttStatus` an `status_melden`, `Meldung` an die Diagnose mit Kontext «Topic …» und Gruppe `mqtt:<rel>`.

### 4.2 KNX → MQTT [geprüft]

- xknx meldet Gruppentelegramme an `KnxKanal._telegramm_empfangen`: Write und Response → `empfangen`, Read →
  `ignoriert` (nicht beantwortet), eigene Quelladresse → `echo` (S5); ausgehende erscheinen nie als Empfang.
- Weiche (D6) → `Vermittler.knx_ereignis`: jedes Ereignis zuerst in die Diagnose (Monitor bzw. Protokoll); nur
  `empfangen` an `engine.knx_zu_mqtt(ga, nutzdaten, zeit)`; `MqttStatus` an `status_melden` (QoS 1, retained);
  Meldungen mit Kontext «GA …, Quelle …» und Gruppe `knx:<ga>`. Ein `KnxBefehl` in einem KNX-Ergebnis wird
  verworfen und gemeldet (S3, Zähler `s3_verworfen`), nie übergeben.

### 4.3 Sendewerk [geprüft]

- Warteschlange FIFO; gültig ist ein Befehl, solange sein Alter ≤ `g`; abgelaufene Befehle werden am Kopf
  entfernt (bei `annehmen()` zuerst und vor jeder Entnahme).
- Mindestabstand `1/r` als exakter Bruch; `faellig_ab()` liefert den nächsten möglichen Zeitpunkt; solange ein
  Befehl im Versand ist, liefert `entnehmen()` nichts (nie parallele Sendungen).
- Abhängigkeitsregel «offene Verwerfung»: Ein verworfener Fahrbefehl (DPT 1.008) öffnet ein Fenster; ein STOP
  (DPT 1.007), dessen Annahmezeit darin liegt, wird nicht gesendet; ein später gesendeter Fahrbefehl auf derselben
  GA schliesst das Fenster.
- Zwölf Zähler (`eingegangen`, `angenommen`, drei Ablehnungen, `ausgefuehrt`, `sendefehler`, `abgelaufen`, vier
  Verwerfungen) mit Bilanz `eingegangen = angenommen + Ablehnungen` und
  `angenommen = Endzustände + wartend + im Versand`.
- Unterbruch (`verbindung(False)`), Konfigurationswechsel und Beenden verwerfen alle wartenden Befehle; nach einer
  Wiederverbindung wird nichts nachgesendet.

**KNX-Senden (E35):** Der Sendeablauf baut `Telegram(GroupAddress(ga), GroupValueWrite(nutzdaten))` und ruft
`sende_telegramm()` → `xknx.cemi_handler.send_telegram()`. Rückkehr = Bestätigung L_DATA_CON → `gesendet(befehl)`;
`ConfirmationError`, `CommunicationError`, andere `XKNXException` oder sonstige Ausnahmen → `gesendet(befehl,
fehler)`; keine Wiederholung. Versionsschutz: nur xknx 3.20.0 (`pruefe_xknx_version`).

### 4.4 Diagnose und Zusammenfassung [geprüft]

- Protokoll mit 1000 Einträgen; älteste fallen heraus und werden gezählt (`protokoll_verloren`).
- Meldungsgruppe = (Quelle, Gruppe), Standard-Gruppe = Text. Die erste Meldung erscheint einzeln; weitere werden
  gezählt und höchstens einmal je Sekunde als Zusammenfassung ausgegeben. Eine Gruppe schliesst nach mindestens
  einer Sekunde Ruhe seit der **letzten tatsächlichen** Meldung; danach erscheint die nächste wieder einzeln.
  `abschliessen()` gibt beim Beenden offene Zusammenfassungen sofort aus.
- Monitor mit 500 Einträgen: ausgehende Telegramme je Sendenummer als **ein** Eintrag (Versuch, ergänzt um
  `gesendet` oder `sendefehler`); doppelte oder nicht zuordenbare Ergebnisse werden nur gezählt.
- Pfadbereinigung `pfade_entfernen()`: bekannte Pfade → «…», übrige absolute Pfade → «…\\Dateiname» bzw.
  «…/Dateiname»; POSIX-Pfade mit nur einer Komponente nur für übliche Wurzelverzeichnisse (`POSIX_WURZELN`), damit
  Topic-Endungen wie `/set` unverändert bleiben.
- Eine einzige Sperre nur für Zustandsänderung und Kopie; Uhr, Bereinigung und Ausgabe-Rückruf ausserhalb.

### 4.5 Konfigurationswechsel [geprüft]

```mermaid
stateDiagram-v2
    [*] --> Vorbedingungen: konfiguration_uebernehmen(datei)
    Vorbedingungen --> Abgelehnt: nicht erfüllt
    Vorbedingungen --> Uebernahme: erfüllt
    Uebernahme --> Abgelehnt: uebernehmen() nicht ok (vor dem Speichern)
    Uebernahme --> Ausstehend: gespeichert, Auftrag eingereiht
    Ausstehend --> Laufend: Schleife, set_running_or_notify_cancel() gelingt
    Ausstehend --> Abgebrochen: Worker nach Frist, cancel() gelingt
    Laufend --> Aktiv: Engine und Sendewerk umgeschaltet
    Laufend --> Unvollstaendig: Umschaltung gescheitert oder gestoppt
    Aktiv --> Fertig: Wecken, Abos, Tick geprüft
    Abgebrochen --> Unvollstaendig
    Abgelehnt --> [*]
    Unvollstaendig --> [*]
    Fertig --> [*]
```

- **Vorbedingungen** (im Worker, vor dem Speichern): angeschlossen, nicht gestoppt, KNX-Schleife läuft, Sendewerk
  vorhanden, nicht beendet und mit derselben Tabelle wie die Engine (R2), MQTT-Kanal mit aufrufbarem `abos_setzen`.
- **Übernahme:** `AktiveKonfiguration.uebernehmen()` mit der Bereitstellungs-Engine (E15 unverändert). Danach
  Sollstand der Abos und Tick-Bedarf aus der neuen Tabelle, Wechselgrenze = `uhr()`.
- **Umschaltung** in einem einzigen Aufruf der KNX-Schleife ohne `await`: Engine-Tabelle ersetzen,
  `sendewerk.konfigwechsel(neu)` (scheitert es, wird die Engine zurückgeschaltet), danach gilt `aktiv=True` fest;
  KNX-Kanal wecken, Abos setzen, Tick ein/aus – jeder dieser Schritte einzeln erfasst. `ok=True` nur, wenn alle
  gelingen; Diagnosefehler ändern den Status nie.
- **Frist:** Der Worker wartet höchstens `WECHSEL_FRIST_S` (10 s). Gelingt danach `cancel()`, wird der Auftrag nie
  mehr aktiviert (in der Schleife zählt er als `konfigwechsel_verfallen`); sonst läuft er bereits und der Worker
  wartet sein Ergebnis ab.
- **Ergebnis** `Wechselergebnis`: `ok`, `aktiv`, `gespeichert`, `abos_vollstaendig`, `tick_korrekt`, `fehler`,
  `hinweise`, `uebernahme`.
- **Gespeicherte und tatsächlich aktive Konfiguration (AP7.4f-4a/4b, M2):** `konfiguration_anbinden()` ruft
  `AktiveKonfiguration.aktivierung_extern(engine)` mit der laufenden Engine auf. Danach merkt sich die
  `AktiveKonfiguration` zu jeder Tabelle, die sie selbst gebaut hat (Starttabelle und jede in `uebernehmen()`
  vorbereitete Tabelle), Konfiguration und Herkunft; behalten werden jeweils der Eintrag der laufenden und der
  zuletzt vorbereiteten Tabelle. `aktiv` und `herkunft` werden bei jedem Zugriff aus `laufende_engine.tabelle`
  abgeleitet – es gibt keinen eigenen Bestätigungsschritt. `gespeichert` und `gespeichert_herkunft` werden nach dem
  erfolgreichen atomaren Speichern gesetzt (E15 unverändert), beim Start aus der geladenen Datei. Nach der
  Umschaltung prüft der Vermittler `aktiv_bekannt`; ist die laufende Tabelle unbekannt, kommt `TEXT_INKONSISTENT`
  in `fehler`, und `ok` ist `False`.
- **`Vermittler.konfigurationsstand`** (aus jedem Thread lesbar; in dieser Reihenfolge geprüft):

  | Konstante | Wert | Bedeutung | `aktiv` |
  |---|---|---|---|
  | `STAND_INKONSISTENT` | `"inkonsistent"` | die laufende Engine arbeitet mit einer Tabelle, die die `AktiveKonfiguration` nicht kennt (`aktiv_bekannt=False`, verletzte Invariante) | `None`, ebenso `herkunft`; nie eine andere Konfiguration |
  | `STAND_GESPEICHERT_NICHT_AKTIV` | `"gespeichert_nicht_aktiv"` | gespeicherte ≠ laufende Konfiguration (`gespeichert_ist_aktiv=False`), z. B. Umschaltung nach dem Speichern gescheitert, Frist abgelaufen, Vermittler gestoppt; nach einem Neustart wird die gespeicherte geladen | die laufende (bisherige) |
  | `STAND_AKTIV_UNVOLLSTAENDIG` | `"aktiv_unvollstaendig"` | gespeicherte = laufende Konfiguration, aber Abos oder Tick noch nicht umgesetzt (`vollstaendig_aktiv=False`); Wiederholung in `wartung()` | die laufende (neue) |
  | `STAND_VOLLSTAENDIG` | `"vollstaendig"` | gespeicherte = laufende Konfiguration, Abos und Tick umgesetzt | die laufende (neue) |

  Ohne `AktiveKonfiguration` mit diesen Eigenschaften (z. B. Testattrappe) liefert `konfigurationsstand` nur
  `STAND_AKTIV_UNVOLLSTAENDIG` oder `STAND_VOLLSTAENDIG`. `konfigurationsstand` erscheint nicht im
  Diagnose-Abbild; es ist eine Eigenschaft des Vermittlers.
- **Abos:** vollständig nur, wenn `abos_setzen()` ohne Ausnahme zurückkehrt, der Rückgabewert exakt dem Vertrag
  entspricht und `mqtt_kanal.abos` danach gleich dem Soll ist. Sonst Sollstand gemerkt, Wiederholung in jeder
  `wartung()`, getrennt diagnostiziert (Gruppen `abos_fehler`, `abos_gesetzt`). Keine Aussage über den Broker.
- **Alte Nachrichten und Befehle:** MQTT-Nachrichten mit `angenommen` ≤ Wechselgrenze werden nach dem Wechsel
  verworfen (`verworfen_vor_wechsel`); Tabellenvergleich vor/nach jeder Engine-Verarbeitung; Sendewerk verwirft
  Befehle mit älterem Tabellenverweis.

### 4.6 Tick und Wartungszyklus [geprüft]

| | Tick | Wartung |
|---|---|---|
| Ort | Aufgabe des Vermittlers in der KNX-Schleife | Aufgabe des Lebenszyklus in der KNX-Schleife |
| Intervall | 100 ms (`TICK_S`), nur wenn die Tabelle Bausteine enthält | 1 s (`WARTUNG_S`) |
| Verspätung | nächster Rasterpunkt nach «jetzt», übersprungene Takte gezählt (`naechster_tick`) | ebenso |
| Inhalt | `engine.tick(jetzt)` mit Tabellenvergleich; Ausgaben wie MQTT → KNX; S3/Option B in der Engine | `vermittler.wartung()`: Zähler aller Komponenten in die Diagnose, Abo-Wiederholung, Tick-Korrektur, `diagnose.fortschreiben()` |
| Ende | `stoppen()` bzw. Tabelle ohne Bausteine | Herunterfahren Schritt 3 |

Wechselaufruf, Tick, Wartung und Ereignisse laufen in derselben Schleife und damit nacheinander. Im Betrieb baut
`AktiveKonfiguration` Tabellen mit `fabriken=()`; der Tick ist daher heute nie aktiv und nur mit Testbausteinen
geprüft.

### 4.7 Start (`Bridge.starten()`, `STARTSCHRITTE`) [geprüft]

| Nr. | Schritt | Inhalt |
|---:|---|---|
| 1 | `logging` | rotierende Logdatei im Teamordner, Stufe INFO (vorherige Stufe wird gemerkt) |
| 2 | `diagnose` | Ausgabe ins Logging; Teamordner als bekannter Pfad |
| 3 | `xknx_version` | `pruefe_xknx_version()` vor jeder weiteren Komponente |
| 4 | `uhr` | eine Zeitfunktion für alle Komponenten (R8) |
| 5 | `bereitstellung` | leere Bereitstellungs-Engine, `AktiveKonfiguration` |
| 6 | `aktive_konfiguration` | `starten()`; fehlend/ungültig → ohne Zuordnungen, Meldung |
| 7 | `engine` | MappingEngine mit derselben Tabelle |
| 8 | `sendewerk` | `tabelle=engine.tabelle`, `melden=sendewerk_melder(diagnose)`, Startmeldungen |
| 9 | `vermittler` | erzeugt, `konfiguration_anbinden()` |
| 10 | `knx_kanal` | erzeugt (vor `starten()` registriert) und gestartet |
| 11 | `weiche_diagnose` | KNX-Ereignisse nur in die Diagnose |
| 12 | `mqtt_kanal` | mit `knx.loop`, `verbindungs_timeout=5` |
| 13 | `anschliessen` | Vermittler an beide Kanäle |
| 14 | `weiche_vermittler` | eine Zuweisung, ab jetzt Vermittler |
| 15 | `abos` | `abos_setzen(sendende_topics)` vor der ersten Verbindung |
| 16 | `tick_wartung` | in der Schleife: `tick_aktualisieren()`, Wartungsaufgabe |
| 17 | `mqtt_start` | Erstverbindung im Hintergrund |

Scheitert ein Schritt, räumt `beenden()` nur die vorhandenen Komponenten auf; der ursprüngliche Fehler wird
weitergegeben.

### 4.8 Kontrolliertes Herunterfahren (`Bridge.beenden()`, `STOPPSCHRITTE`) [geprüft]

```mermaid
flowchart TD
    A["1 vermittler_stoppen<br/>keine Wechsel, Tick aus"] --> B["2 wechsel_abwarten<br/>im aufrufenden Thread"]
    B --> C["3 wartung_beenden<br/>Aufgabe abbrechen und abwarten"]
    C --> D["4 sendewerk_beenden (Schleife)<br/>sendewerk.beenden, letzte wartung, diagnose.abschliessen"]
    D --> E["5 mqtt_beenden<br/>Paho-Thread stoppen, verbunden: offline, trennen"]
    E --> F["6 knx_beenden (10 s)<br/>laufende Sendung abschliessen, xknx.stop"]
    F --> G["7 logging<br/>Handler entfernen, Stufe zurücksetzen"]
```

**Schritt 5 im Detail (`MqttKanal.beenden(5)`, nach der Korrektur M1 in AP7.4f-4a):** Danach werden keine
Nachrichten mehr angenommen (Zähler `verworfen_beendet`); die Erstverbindung wird beendet.
- **Verbindung vorhanden:** «offline» (retained) melden, `disconnect()`, auf die Bestätigung der Trennung warten.
- **Verbindung bereits getrennt:** kein «offline» (nicht zustellbar; der Broker meldet den Last Will), aber
  ebenfalls `disconnect()` – das beendet die automatischen Wiederverbindungsversuche von Paho.
- **Netzwerkloop stoppen:** in beiden Fällen `loop_stop()` in einem Hilfsthread. Jede Wartezeit ist begrenzt:
  auf die Erstverbindung höchstens Verbindungs-Timeout + 5 s (in der Bridge 5 + 5 s), auf «offline», die
  Trennung und `loop_stop()` je höchstens 5 s (Nachtrag AP7.4f-4c; Einzelheiten 4.11).
- **Ergebnis:** `True` nur bei tatsächlichem Stopp. Scheitert ein Teil (Ausnahme bei `disconnect()` oder
  `loop_stop()`, Frist, noch laufende Erstverbindung), werden die übrigen Teile trotzdem ausgeführt; Rückgabe
  `False`, die Gründe stehen in `stopp_fehler` und im Log; der Lebenszyklus meldet `mqtt_beenden` als Fehler (Exit
  1). Ein erneuter Aufruf versucht es noch einmal, nach einem erfolgreichen Stopp liefert er sofort `True`.
  Verbindet eine verspätete Erstverbindung doch noch, stoppt sie sich selbst.

Genau einmal (Sperre); weitere oder gleichzeitige Aufrufe erhalten dasselbe `Beendigung`-Objekt (`ok`, `fehler`,
`schritte`, `zaehler`, `wechsel_abgeschlossen`). Jeder Schritt einzeln geschützt; Fehler und Fristüberschreitungen
ergeben `ok=False` (D3). Ein Aufruf aus der KNX-Schleife wird mit `RuntimeError` abgewiesen.

### 4.9 Ende des KNX-Threads [geprüft]

`KnxKanal._thread_lauf` ruft nach dem Hauptablauf – auch nach einer Ausnahme – `_offene_aufgaben_beenden(loop)`
auf: alle ausstehenden Aufgaben (z. B. Wartung, Tick) werden abgebrochen und mit `asyncio.wait(…, timeout=2 s)`
samt `finally` abgearbeitet, bis zu drei Runden; Fehler werden protokolliert; erst danach
`shutdown_asyncgens()` und `loop.close()`. Eine Aufgabe, die den Abbruch ignoriert, verzögert das Schliessen
höchstens um diese Fristen und wird gemeldet. Bei einem unerwarteten Ende erkennt die Hauptschleife von
`__main__` dies über `Bridge.laeuft` und fährt mit Exit-Code 1 herunter.

### 4.10 CLI, Signale und Exit-Codes [geprüft]

- `argparse` vor jeder Komponente; Teamordner; `lade_einstellungen(pfad_bridge_json(team, ordner),
  erwartetes_team=team)`; Konsolen-Handler für den Logger `bridge` (Stufe INFO nur bei Bedarf, Wiederherstellung
  in `finally`).
- `SIGINT` und (Windows) `SIGBREAK` setzen nur ein `threading.Event`; das Herunterfahren läuft im Hauptthread,
  genau einmal; die vorherigen Handler werden wiederhergestellt.
- Hauptschleife: `while not ende.wait(0.5)`, dabei Prüfung von `bridge.laeuft`.
- Fehler werden samt `__cause__`/`__context__` protokolliert; ein Aufräumfehler verdeckt den Startfehler nicht.

| Exit-Code | Bedeutung |
|---:|---|
| 0 | reguläres Ende (Signal), Herunterfahren ohne Fehler |
| 1 | Start-, Laufzeit- oder Shutdown-Fehler; KNX-Thread unerwartet beendet |
| 2 | ungültige Argumente, Pfade oder `bridge.json` (fehlt, ungültig, anderes Team) |
| 3 | inkompatible xknx-Version (`KnxVersionFehler` aus der Prüfung im Lebenszyklus) |

### 4.11 MQTT-Kanal: Erstverbindung und Beenden (AP7.4f-4a/4b, M1 und N3) [geprüft, offline]

**Erstverbindung** (Thread `mqtt-verbinden`, `_erstverbindung()`; Wiederholung bis Erfolg oder `beenden()`):

| Fall | Verhalten |
|---|---|
| `MqttFehler` (z. B. Broker nicht erreichbar, keine Verbindung innert Timeout) | Zähler `erstverbindung_fehlgeschlagen`; `MqttZustand(False, …)` mit «MQTT-Verbindungsversuch n fehlgeschlagen …» an die Diagnose |
| unerwartete Ausnahme (jede andere `Exception`, z. B. `TypeError`, `ValueError`) | Stacktrace im Log (`log.exception`); Zähler `erstverbindung_fehlgeschlagen` **und** `erstverbindung_unerwartet`; `MqttZustand(False, …)` mit «MQTT-Verbindungsversuch n mit unerwartetem Fehler abgebrochen (Typ: Text) …» an die Diagnose; ein womöglich bereits gestarteter Paho-Netzwerkthread wird mit demselben Stoppablauf wie beim Beenden gestoppt (`_nach_unerwartetem_fehler_aufraeumen`) |
| nach jedem Fehlschlag | Wartezeit `wiederholung_s` (Standard 3 s) vor dem nächsten Versuch; endet sofort, wenn `beenden()` den Stopp setzt – danach kein weiterer Versuch |
| Erfolg, aber `beenden()` lief inzwischen | die Verbindung wird sofort wieder gestoppt |

- `erstverbindung_unerwartet` ist eine Teilmenge von `erstverbindung_fehlgeschlagen`; die Zahl der gemeldeten
  Fehlversuche in der Diagnose entspricht `erstverbindung_fehlgeschlagen`.
- Auch ein Fehler beim Melden oder beim Aufräumen beendet den Thread nicht. Nicht abgefangen wird `BaseException`
  (z. B. `SystemExit`, `KeyboardInterrupt`).
- Es gibt höchstens einen Verbindungsthread; ein zweites `starten()` löst `RuntimeError` aus.
- Die Zustandsmeldungen enthalten «Verbindungsversuch» und werden in der Diagnose zusammengefasst
  (`Diagnose.mqtt_zustand`). Die Zähler erscheinen nach der nächsten `wartung()` im Diagnose-Abbild unter
  `komponenten["mqtt"]`.
- `Bridge.laeuft` bewertet weiterhin nur den KNX-Thread; ein MQTT-Ausfall wird toleriert und über die Diagnose
  sichtbar.

**Beenden** (`MqttKanal.beenden(timeout=5)`, mit `_KanalVerbindung.stoppen(timeout)`):

1. Stopp setzen: ab jetzt werden keine Nachrichten mehr angenommen (Zähler `verworfen_beendet`).
2. Auf den Verbindungsthread warten, höchstens `verbindungs_timeout + timeout`.
3. Verbindung vorhanden: «offline» (retained) melden und höchstens `timeout` auf die Übergabe warten.
4. `disconnect()` **immer** – auch bei bereits getrennter Verbindung. Das beendet in Paho 2.2.0 die automatischen
   Wiederverbindungsversuche.
5. Verbindung vorhanden: höchstens `timeout` auf die Bestätigung der Trennung warten.
6. `loop_stop()` in einem Hilfsthread `mqtt-stoppen`, höchstens `timeout` (Paho wartet dort ohne Frist auf seinen
   Netzwerkthread).

- Rückgabe `True` nur, wenn keiner dieser Schritte einen Fehler oder eine Fristüberschreitung meldet; sonst
  `False`. Die Gründe stehen in `stopp_fehler` (Tupel von Texten) und im Log (Stufe WARNING), z. B.
  «disconnect() fehlgeschlagen …», «loop_stop() fehlgeschlagen …», «Paho-Netzwerkthread innert … s nicht
  beendet», «Erstverbindung innert … s nicht beendet». Scheitert ein Schritt, laufen die übrigen trotzdem.
- Wiederholbar und thread-sicher (Sperre): nach einem erfolgreichen Stopp liefert jeder weitere Aufruf sofort
  `True`, ohne erneut etwas auszuführen; nach einem gescheiterten wird erneut versucht. Ein nie gestarteter Kanal
  liefert `True` ohne Aufruf von `disconnect()` oder `loop_stop()`.
- Grenze: Bleibt `loop_stop()` hängen, meldet `beenden()` dies nach der Frist mit `False`. Ob Paho seinen
  Netzwerkthread danach noch beendet, ist nicht garantiert; der Hilfsthread `mqtt-stoppen` kann dann als
  Daemon-Thread zurückbleiben und endet spätestens mit dem Prozess.

## 5. Konfiguration und Betrieb

| Punkt | Stand |
|---|---|
| Start | `python -m bridge --team N [--konfig ORDNER]` mit `src` im Suchpfad; Venv `C:\Users\linde\venvs\transferarbeit` |
| Team | 1–10 (`topics.pruefe_team`); `bridge.json` muss zum Team gehören |
| Teamordner | ohne `--konfig`: `einstellungen.bridge_ordner(team, anlegen=False)` = `%LOCALAPPDATA%\Transferarbeit-GA\bridge\team<N>`; mit `--konfig`: `<ORDNER>\team<N>`, geprüft mit `pruefe_lokaler_pfad` (nicht OneDrive, keine Netzwerkfreigabe, E5) |
| Dateien im Teamordner | `bridge.json` (Pflicht, wird nicht angelegt), `aktive_konfiguration.json` (AP7.3), `bridge.log` |
| Logging | Konsole (`__main__`) und `bridge.log`, rotierend 5 × 1 MB (`RotatingFileHandler`, UTF-8) |
| Fristen | KNX-Wiederholung 3 s, MQTT-Wiederholung 3 s, MQTT-Verbindungs-Timeout 5 s, MQTT-Trennen 5 s, KNX-Beenden 10 s, Wechsel-Frist 10 s (Abwarten beim Beenden 12 s), Wartung 1 s, Tick 100 ms |
| Versionen | Python 3.14.10, xknx **3.20.0** (Pflicht, E35), paho-mqtt 2.2.0 |
| Offline/Online | alle AP7.4-Tests offline mit lokalen Fakes; echte Verbindungen nur nach separater Freigabe (Kapitel 8) |

## 6. Testergebnisse

### 6.1 Testbestand Bridge (statisch gezählt, 28.11.2026; historischer Stand AP7.4f-1)

| Modul | Tests | AP |
|---|---:|---|
| `test_sendewerk.py` | 56 | 7.4b |
| `test_knx_kanal.py` | 36 (davon 6 Vertragstests Option B, 3 Versionsprüfung, 5 `beenden`, 6 Aufräumen beim Thread-Ende) | 7.4c, Korrektur |
| `test_mqtt_kanal.py` | 14 | 7.4c |
| `test_diagnose.py` | 44 | 7.4e-1 |
| `test_vermittler.py` | 32 | 7.4e-2 |
| `test_konfigwechsel_tick.py` | 57 | 7.4e-3, e-4a |
| `test_lebenszyklus.py` | 26 | 7.4e-4b |
| `test_main.py` | 22 | 7.4e-4c |
| übrige Bridge-Tests (AP7.2/7.3) | 162 | 7.2, 7.3 |
| **Bridge gesamt** | **449** | |

**Aktueller Stand nach AP7.4f-4b (statisch gezählt, 29.11.2026):** geändert haben sich nur zwei Module; alle
übrigen Zahlen wie oben.

| Modul | Tests (AP7.4f-1 → AP7.4f-4b) | Änderung |
|---|---:|---|
| `test_mqtt_kanal.py` | 14 → **26** | +8 `TestBeenden` (M1, 7.4f-4a), +4 `TestErstverbindungFehler` (N3, 7.4f-4b) |
| `test_konfigwechsel_tick.py` | 57 → **66** | +9 `TestAktivUndGespeichert` (M2, 7.4f-4a/4b); 3 bestehende Zusicherungen angepasst |
| **Bridge gesamt** | 449 → **470** | |

### 6.2 Automatisierte Offline-Tests, AP7.4f-1 (28.11.2026)

Python: `C:\Users\linde\venvs\transferarbeit\Scripts\python.exe -B -W error::DeprecationWarning`.

| Suite | Befehl | Ergebnis | Exit | Laufzeit |
|---|---|---:|---:|---:|
| Bridge, Lauf 1 | `-m unittest discover -s tests/bridge -t tests/bridge -p test*.py` | 449/449 | 0 | 42,5 s |
| Bridge, Lauf 2 | wie Lauf 1 | 449/449 | 0 | 42,6 s |
| Grundlagen | `-m unittest discover -s tests/grundlagen -t tests/grundlagen -p test*.py` | 256/256 | 0 | 4,8 s |
| Dozenten | `-m unittest discover -s tests/dozent -t tests/dozent -p test*.py` | 175/175 | 0 | 89,2 s |
| Simulator offline | `-m unittest discover -s tests/simulator -t tests/simulator -p "test_[pst]*.py"` | 36/36 | 0 | 17,4 s |
| Statische Prüfungen | `-m unittest test_isolation test_vermittler.TestRahmen.test_v19_statisch test_knx_kanal.TestStatisch test_lebenszyklus.TestStatisch` | 33/33 | 0 | 2,5 s |
| Diagnose-Stabilität | `test_diagnose.TestAbbild.test_17_gleichzeitig_konsistent`, 30 Läufe | 30/30 | 0 | 13,1 s |
| KNX-Thread-Stabilität | `test_main.TestBetrieb.test_knx_thread_unerwartet_beendet`, 30 Läufe | 30/30, keine Warnung | 0 | 11,0 s |
| Konfigurationswechsel und Fristen | `TestFrist` (4) und `TestWechselAbwarten` (10), je 10 Läufe | alle Wiederholungen bestanden | 0 | 9,9 s |
| Lebenszyklus und Shutdown | `TestHerunterfahren` (9) und `TestStartUndEnde` (7), je 10 Läufe | alle Wiederholungen bestanden | 0 | 9,8 s |

Keine Fehlschläge, keine übersprungenen Tests, keine Treffer für «Task was destroyed», «Exception ignored»,
`ResourceWarning` oder `Traceback` in den Ausgaben der automatisierten Läufe.

### 6.3 GUI-Selbsttest, AP7.4f-1

`tests/dozent/gui_selbsttest.py` (eigene temporäre Datenbank, ein pywebview-Fenster, kein MQTT, keine Bridge):
**97/97 Fälle bestanden**, Exit-Code 0, 59,8 s. Eine zusätzliche Mustersuche auf «Traceback» bzw.
«Zeitüberschreitung» fand **eine** Zeile in der Ausgabe; sie wurde nicht gesichert und konnte nicht eindeutig
zugeordnet werden. Alle 97 Fälle meldeten `[OK]`, der Selbsttest endete mit Exit-Code 0.

### 6.4 Nicht ausgeführt

- `tests/simulator/test_mqtt_echt.py` (öffentlicher Broker, 2 Tests) und die Machbarkeitsskripte unter
  `tests/ap1_4`.
- Alle realen Integrationstests mit einem MQTT-Broker, KNX Virtual oder ETS. **Es gibt keinen bestandenen realen
  MQTT- oder KNX-Test in AP7.4.**

### 6.5 Automatisierte Offline-Tests nach AP7.4f-4b (29.11.2026)

Alle Läufe offline mit lokalen Fakes; Python wie in 6.2 (`-B -W error::DeprecationWarning`). Die beiden ersten
Bridge-Läufe nutzten ein Laufskript ausserhalb des Projekts, das dieselbe Testsammlung wie `discover` ausführt
und danach die noch lebenden Threads meldet.

| Suite | Ergebnis | Exit |
|---|---:|---:|
| Bridge, Lauf 1 und Lauf 2 (Laufskript) | je **470/470** | 0 |
| Bridge, Standardbefehl wie 6.2 | **470/470** | 0 |
| Statische Prüfungen (Befehl wie 6.2) | **33/33** | 0 |
| Statisch MQTT-Kanal und Diagnose-Abbild (`test_mqtt_kanal.TestStatisch`, `test_diagnose.TestAbbild`) | **8/8** | 0 |
| M1 `test_mqtt_kanal.TestBeenden`, 20 Läufe | **20/20** | 0 |
| N3 `test_mqtt_kanal.TestErstverbindungFehler`, 20 Läufe | **20/20** | 0 |
| M2 `test_konfigwechsel_tick.TestAktivUndGespeichert`, 10 Läufe | **10/10** | 0 |
| `TestFrist`, `TestWechselAbwarten`, `test_lebenszyklus.TestHerunterfahren`, `test_main.TestBetrieb`, je 5 Läufe | je **5/5** | 0 |

- Keine Treffer für «Task was destroyed», «Exception ignored», `ResourceWarning`, `Traceback` oder
  `DeprecationWarning` in den drei Bridge-Läufen; nach Testende lebte in beiden Läufen mit dem Laufskript ausser
  dem Hauptthread kein Thread mehr.
- Laufzeit der Bridge-Suite etwa 53 s (AP7.4f-1: 42,5 s). Die neuen Testklassen brauchen zusammen etwa 2 s; der
  Rest fiel in unveränderten, rechenintensiven Tests an (z. B. Grössengrenze AP7.3 mit 11,5 s). Ein Vergleichslauf
  mit dem früheren Stand wurde nicht durchgeführt.
- Nicht erneut ausgeführt: Grundlagen, Dozenten, Simulator und GUI-Selbsttest (`src/common` und diese Bereiche
  unverändert). Weiterhin kein realer MQTT- oder KNX-Test.
- Zwischenstand AP7.4f-4a (28.11.2026, historisch): Bridge 2 × 464/464.

## 7. Bekannte Einschränkungen und offene Punkte

| Nr. | Punkt | Stand |
|---|---|---|
| 1 | öffentliche Broker-Tests nicht ausgeführt; reale MQTT-Kommunikation nicht geprüft | offen, AP7.4f-5 bzw. AP7.7 [geplant]. **Nachtrag 29.11.2026:** reale MQTT-Kommunikation in AP7.4f-5 mit dem öffentlichen Mosquitto-Testbroker und einer lokalen Mosquitto-Testinstanz geprüft – erledigt ([AP7_4f5_mqtt_integration.md](AP7_4f5_mqtt_integration.md)) |
| 2 | reale KNX-Kommunikation nicht geprüft; KNX Virtual und ETS in den AP7.4-Tests nicht verwendet | offen, AP7.4f-5 bzw. AP7.6 [geplant] |
| 3 | MQTT-Abo-Änderungen beim Broker nicht atomar; `abos_vollstaendig` sagt nur, dass der Kanal den Sollstand übernommen hat | bewusst (Konflikt 2, Variante A) |
| 4 | Ablehnung durch den Broker (SUBACK/UNSUBACK) und ein fehlgeschlagenes `unsubscribe` (Rückgabecode in `mqtt_hilfe` ungeprüft) werden nicht erkannt | offen; nur mit Änderung an AP7.4c bzw. `common` lösbar |
| 5 | xknx 3.20.0 wertet das Bestätigungsbit einer L_DATA_CON nicht aus; Routing erzeugt die Bestätigung selbst; UDP-Tunneling wiederholt eine Anfrage protokollgemäss einmal | bekannt (E35) |
| 6 | Schliessen des Konsolenfensters wird nicht abgefangen (nur Ctrl+C/Ctrl+Break); der Broker meldet dann den Last Will «offline» | bewusst |
| 7 | im Betrieb keine Funktionsbausteine (`fabriken=()`), Tick daher inaktiv | bewusst (O-5) |
| 8 | KNX-Telegramme vor dem Anschliessen des Vermittlers erscheinen nur im Monitor (Weiche) | bewusst (D6), Zeitfenster sehr kurz |
| 9 | Zeitgrenze beim Wechsel kann bei grober Uhrauflösung auch eine unmittelbar danach eingetroffene Nachricht verwerfen | bewusst, diagnostiziert |
| 10 | KNX → MQTT ohne Tabellenvergleich: ein unmittelbar vor dem Wechsel berechneter Status kann noch veröffentlicht werden; eine beim Wechsel laufende Sendung wird noch gesendet | bewusst |
| 11 | `MqttKanal` hat keinen öffentlichen Zustand «beendet»; Vorbedingung nur «vorhanden, `abos_setzen` aufrufbar» | bewusst |
| 12 | Retained-`…/set`-Meldung kommt über den Zustandsrückruf und wird nicht zusammengefasst | bewusst (R3) |
| 13 | eine Aufgabe, die den Abbruch ignoriert, kann das Schliessen der KNX-Schleife um höchstens 3 × 2 s verzögern | bewusst, gemeldet |
| 14 | `--einrichten` (E-7.4-2b) und Einzelinstanz je Team (E-7.4-13) nicht umgesetzt | offen |
| 15 | V-4 (`startabfrage`) weiterhin nur Hinweis | offen |
| 16 | Testprofil der Original-Bridge unter `config/test/` fehlt | AP7.6 [geplant] |
| 17 | Tkinter-Oberfläche, Anzeige der Diagnose, Dateidialog für den Wechsel | AP7.5 [geplant] |
| 18 | E35-Testzahlen (Stand 26.11.2026) und Docstring `src/bridge/__init__.py` veraltet; Detailkonzept nennt `group_value_write` (Kap. 5, 7.3) und «Vermittler (`__main__`)» (Kap. 4.1, 4.2) | E35/Docstring: AP7.4f-3 [geplant]; Detailkonzept bleibt unverändert, ersetzt durch E35 und dieses Protokoll. **Nachtrag 29.11.2026:** E35-Nachtrag und Docstring in AP7.4f-3 erledigt (`3061855`) |
| 19 | GUI-Selbsttest: eine nicht gesicherte Fundstelle «Traceback»/«Zeitüberschreitung» (6.3) | nicht zugeordnet; Ergebnis 97/97, Exit 0 |
| 20 | Statusabbild (P-7.4e-10): ohne Frist, Werte der Komponenten bis etwa 1 s alt (ohne laufende Wartung beliebig alt), keine Erkennung einer blockierten oder beendeten KNX-Schleife über das Abbild | genehmigte Abweichung (3.3) |
| 21 | M1: Steckt Paho gerade in `reconnect()`, während `disconnect()` den Zustand setzt, kann noch eine TCP-Verbindung entstehen, bevor `loop_stop()` greift (aus dem Paho-Quelltext abgeleitet; ein «online» wird dabei nicht gemeldet, der Broker setzt über den Last Will «offline») | offen, **mit echtem Paho in AP7.4f-5 prüfen**. **Nachtrag 29.11.2026:** in AP7.4f-5 real geprüft: Beenden im getrennten Zustand, direkt nach der Wiederverbindung und – gegen den öffentlichen Broker in allen drei Läufen – während einer laufenden Wiederverbindung (TCP aufgebaut, Verbindungsbestätigung ausstehend); danach keine spätere Verbindung und kein «online» – erledigt |
| 22 | M1: Bleibt `loop_stop()` hängen, meldet `beenden()` nach der Frist `False`; der Hilfsthread `mqtt-stoppen` kann als Daemon-Thread zurückbleiben, und ob Paho seinen Netzwerkthread noch beendet, ist nicht garantiert | bewusst, gemeldet (`stopp_fehler`, Log) |
| 23 | M2: Schaltet die laufende Engine auf eine ältere, nicht mehr gemerkte Tabelle zurück, ist der Stand `inkonsistent` (`aktiv` `None`); der heutige Code sieht diese Rückkehr nicht vor | bewusst, erkannt |
| 24 | M2: `starten()` muss vor `aktivierung_extern()` laufen (Lebenszyklus: Schritte 6 und 9); ein späteres `starten()` würde die Starttabelle nicht nachtragen | bewusst, eingehalten |
| 25 | N3: `BaseException` (z. B. `SystemExit`, `KeyboardInterrupt`) wird im Verbindungsthread nicht abgefangen | bewusst |
| 26 | N3: Aufräumen eines bereits gestarteten Paho-Netzwerkthreads nach einer unerwarteten Ausnahme nur mit Fakes geprüft | offen, **mit echtem Paho in AP7.4f-5 prüfen**. **Nachtrag 29.11.2026:** unerwartete Ausnahme vor dem Netzwerkthread mit echtem Paho geprüft; nach dessen Start weiterhin nur mit Fakes – teilweise offen |

**Für AP7.4f-5 (reale Integrationstests) offen:** Punkte 1, 2, 21 und 26 sowie mit echtem Paho das Beenden im
verbundenen und im getrennten Zustand, keine Wiederverbindung danach, der Last Will «offline» und das Verhalten
bei echten Verbindungsfehlern. **Nachtrag 29.11.2026:** in AP7.4f-5 mit dem öffentlichen Mosquitto-Testbroker
und einer lokalen Mosquitto-Testinstanz geprüft; Ergebnisse und Grenzen in
[AP7_4f5_mqtt_integration.md](AP7_4f5_mqtt_integration.md). Punkt 2 (reale KNX-Kommunikation) bleibt für AP7.6
offen.

## 8. Ausblick: reale Integrationstests [geplant]

Separat freizugeben (AP7.4f-5); Voraussetzungen: KNX Virtual mit dem unveränderten Testprojekt
(`config/test/KNX Virtual Schalter.knxproj`), Tunnel 127.0.0.1:3671, eine Mapping-Datei als Testprofil und eine
`bridge.json` in einem temporären Teamordner. Vorgesehen sind: Tunnel aufbauen und trennen (lokal), passiver
Empfang, MQTT-Verbindung mit Last Will und Abos (öffentlicher Broker nach E12 oder ein lokaler Broker nach
Freigabe), MQTT → KNX mit genau einem Telegramm je Schritt, KNX → MQTT, Unterbruch und Wiederverbindung,
kontrolliertes Ende sowie der Nachweis, dass keine unerwünschten Telegramme entstehen und das ETS-Projekt
unverändert bleibt (SHA-256 vorher/nachher).

## 9. Status

AP7.4a–7.4c sind abgenommen und versioniert (`3254414`, `f8d62d0`). AP7.4e-1 bis AP7.4e-4c sind fachlich
abgenommen; die Korrektur des KNX-Thread-Endes ist umgesetzt und in AP7.4f-1 mitgeprüft; AP7.4f-1 ist
abgenommen. Die AP7.4e-Dateien, die Korrektur in `knx_kanal.py`/`test_knx_kanal.py` und dieses Protokoll sind
**noch nicht versioniert**; nichts ist gestagt. AP7.4f-3 bis AP7.4f-5 und die Versionierung folgen nur nach
separater Freigabe.

**Nachtrag 29.11.2026:** AP7.4e bis AP7.4f-3 sind mit Commit `3061855` versioniert und in `origin/main`
enthalten. AP7.4f-4 (technische Gesamtprüfung) ist abgeschlossen. Die Korrekturen AP7.4f-4a und AP7.4f-4b und
diese Nachführung AP7.4f-4c sind **noch nicht versioniert**; nichts ist gestagt. AP7.4f-5 und die Versionierung
folgen nur nach separater Freigabe.

**Nachtrag 29.11.2026 (AP7.4f-5):** AP7.4f-4a bis AP7.4f-4c sind mit Commit `5152bb9` versioniert und in
`origin/main` enthalten. AP7.4f-5 (reale MQTT-Integration, E36) ist gegen den öffentlichen Mosquitto-Testbroker
und eine lokale Testinstanz geprüft und **noch nicht versioniert**.

**Nachtrag 11.12.2026:** AP7.4f-5 ist mit Commit `a9b2a2d` (29.11.2026) versioniert und auf `origin/main` (Git-Historie).

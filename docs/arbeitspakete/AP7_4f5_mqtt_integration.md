# AP7.4f-5 – Reale MQTT-Integration mit Eclipse Mosquitto: Protokoll

| | |
|---|---|
| **Arbeitspaket** | AP7 KNX-MQTT-Bridge, Schritt 7.4f-5 (reale MQTT-Integration mit Paho und Mosquitto) |
| **Status** | real geprüft gegen den öffentlichen Mosquitto-Testbroker und eine isolierte lokale Mosquitto-Testinstanz; **versioniert und veröffentlicht** mit Commit `a9b2a2d` (29.11.2026, «AP7.4f-5: Reale MQTT-Integration mit Mosquitto abschliessen», auf `origin/main`). **Nachtrag 09.12.2026:** Die frühere Angabe «noch nicht versioniert» beschrieb den Stand vor diesem Commit (Klärung anhand der Git-Historie, Restarbeitsplanung Kap. 2.6) |
| **Datum** | 29.11.2026 |
| **Ausgangsstand** | `main` = `origin/main` = `5152bb9` (AP7.4f-4 versioniert und gepusht) |
| **Grundlage** | [AP7_4_kanaele_lebenszyklus.md](AP7_4_kanaele_lebenszyklus.md) (4.11, Kapitel 7 Punkte 1, 21, 26); [Entscheidungsprotokoll](../architektur/entscheidungsprotokoll.md) E12, E36 |

Keine Zugangsdaten und keine privaten Netzwerkangaben in diesem Dokument; Adressen nur als Platzhalter.

## 1. Ziel, Umfang und Entscheide

Ziel: die offenen Punkte aus AP7.4f-4 (M1 Beenden und Wiederverbindung, N3 Erstverbindung) mit echtem Paho 2.2.0
und echtem Eclipse Mosquitto prüfen und sicherstellen, dass die Bridge jeden erreichbaren MQTT-Broker über eine
IPv4-Adresse oder einen DNS-Namen ansprechen kann.

**Ausserhalb des Projektumfangs:** ein Raspberry Pi oder ein anderer bestimmter Broker-Host. Er ist nur ein
möglicher späterer Anwendungsfall des Konfigurationswegs; es gab keine Verbindung, Konfiguration oder Prüfung
dazu, und kein AP7-Punkt setzt eine solche voraus.

Entscheide des Projektverantwortlichen (29.11.2026):

| Frage | Entscheid |
|---|---|
| Externe reale Tests | öffentlicher Mosquitto-Testbroker, Adresse über Umgebungsvariablen, eigene Topic-Bereiche je Lauf |
| Lokale Tests | Mosquitto lokal auf dem Windows-PC, nur als isolierte Testinstanz auf Loopback |
| Standard-Broker `test.mosquitto.org` in `bridge.json` | entfällt: `broker` wird Pflichtfeld (**E36**) |
| Zugangsdaten und TLS | vorerst nur dokumentieren, Lösungsvorschlag (Kapitel 7) |
| Ablage der Integrationstests | neuer Ordner `tests/integration_mqtt/`, nicht Teil der Bridge-Suite |

## 2. Testumgebung

- **Öffentlicher Broker:** `test.mosquitto.org`, Port 1883, ohne Zugangsdaten. Die IPv4-Adresse wurde unmittelbar
  vor jedem Lauf aufgelöst und über `BRIDGE_IT_HOST` übergeben, der Name über `BRIDGE_IT_DNS`. Netzabbrüche erzeugt
  ein TCP-Zwischenhalt im Testprozess auf einer lokalen Loopback-Adresse (`BRIDGE_IT_ZWISCHENHALT`).
- **Lokale Testinstanz:** Eclipse Mosquitto 2.1.4 über `winget` (offizieller Installer, Prüfsumme bestätigt). Der
  automatisch gestartete Windows-Dienst wurde **gestoppt und auf «Manuell» gesetzt** (Administratorbestätigung).
  Die Tests starten `mosquitto.exe` selbst mit temporärer Konfiguration `listener <freier Port> <BRIDGE_IT_HOST>`,
  `allow_anonymous true`, `persistence false`; eine Nicht-Loopback-Adresse wird abgelehnt. Nach den Läufen lief
  kein Mosquitto-Prozess mehr.
- **Rücksicht auf den öffentlichen Broker:** nur eigene, zufällige Topic-Bereiche `IT-xxxxxx/team9/…`; keine
  fremden Topics gelesen oder verändert; keine vertraulichen Daten; die eigenen retained Meldungen werden am Ende
  jedes Tests gelöscht.
- **Nicht verändert:** Firewall, Router, DNS, Hosts-Datei.
- **Protokoll:** Die Bridge spricht MQTT 3.1.1 (Paho-Standard).

## 3. Konfiguration der Bridge

- `bridge.json`: `broker` (Pflicht, E36) und `port` (Standard 1883). Eine **IPv4-Adresse** und ein **DNS-Name**
  werden über **dasselbe Feld** angegeben; die Prüfung verlangt einen nicht leeren Text. Fehlt `broker`, ist die
  Datei ungültig: «Feld «broker» fehlt (Adresse des MQTT-Brokers: IPv4-Adresse oder DNS-Name)», Exit-Code 2. Keine
  Brokeradresse im Quellcode; ein Wechsel braucht keine Codeänderung, aber einen Neustart (Leitplanke 4).

  ```json
  { "team": 3, "broker": "<IPv4-Adresse oder DNS-Name des Brokers>", "port": 1883, "knx_host": "127.0.0.1" }
  ```

- **Namensauflösung:** Paho löst den Namen bei jedem Verbindungsversuch neu auf (`socket.create_connection`), bei
  der Erstverbindung und bei jeder automatischen Wiederverbindung. Ein Auflösungsfehler (`socket.gaierror`, ein
  `OSError`) wird bei der Erstverbindung als `MqttFehler` gezählt und wiederholt; bei der Wiederverbindung fängt
  Paho ihn ab und versucht es mit wachsendem Abstand (1–30 s) erneut. Beides ist real geprüft (Tests 05 und 13).
- **Zugangsdaten, TLS:** nicht unterstützt (E12, E36); unbekannte Felder wie `passwort` werden abgelehnt.
- **Simulator und Dozenten-Anwendung:** unverändert (E12).

## 4. Reale Integrationstests (`tests/integration_mqtt/test_mosquitto.py`)

Echt: Mosquitto, Paho, `MqttKanal`, Bridge-Lebenszyklus. Ersetzt: nur die KNX-Schnittstelle im
Lebenszyklus-Fall (verbindet nie) und in den Fällen 05/13 die Namensauflösung. Konfiguration ausschliesslich über
Umgebungsvariablen ([LIESMICH.md](../../tests/integration_mqtt/LIESMICH.md)). Ohne Umgebungsvariablen wird das
Modul übersprungen.

### 4.1 Gegen den öffentlichen Mosquitto-Testbroker

Drei Läufe: je **9 bestanden, 4 übersprungen** (brauchen einen steuerbaren Broker), Exit 0, je etwa 92 s; keine
Treffer für «Task was destroyed», «Exception ignored», `ResourceWarning`, `Traceback`, `DeprecationWarning`; nach
Testende lebte ausser dem Hauptthread kein Thread.

| Test | Prüfung | Ergebnis |
|---|---|---|
| `test_01_ipv4` | Verbindung über die IPv4-Adresse; «online» retained; `…/set` empfangen; `…/status` gesendet und retained; `beenden()` sauber («offline» retained, kein Paho-Thread, `stopp_fehler` leer); dreimal erneut `beenden()` | bestanden |
| `test_02_dns_name` | dasselbe über den DNS-Namen des Brokers | bestanden |
| `test_03_dns_name_nicht_aufloesbar` | Name unter `.invalid`: ≥ 3 Fehlversuche, nur `MqttFehler`, ein Verbindungsthread; nach `beenden()` kein weiterer Versuch | bestanden |
| `test_05_dns_zuerst_nicht_verfuegbar_dann_verfuegbar` | Erstverbindung: zwei Auflösungsfehler, dann Auflösung auf den Broker → verbunden; bei jedem Versuch neu aufgelöst | bestanden (Auflösung ersetzt) |
| `test_09_unerwarteter_abbruch_last_will_und_wiederverbindung` | Netzabbruch ohne DISCONNECT: Broker sendet Last Will «offline»; Paho verbindet neu, «online»; danach sauberes `beenden()` | bestanden |
| `test_09b_last_will_bei_absturz_des_prozesses` | eigener Prozess mit `MqttKanal` hart beendet: Last Will «offline» | bestanden |
| `test_11_wettlauf_reconnect_und_disconnect` | `beenden()` 0–2,2 s nach einem Abbruch (12 Zeitpunkte): danach keine Verbindung über den Zwischenhalt, kein «online», zuletzt «offline» | bestanden |
| `test_12_unerwarteter_fehler_echt` | ungültiger Hostname (Label > 63 Zeichen) → `UnicodeError` aus der echten Namensumwandlung: Stacktrace, `erstverbindung_unerwartet` = `erstverbindung_fehlgeschlagen`, Diagnosetext, ein Thread, nach `beenden()` kein Versuch | bestanden |
| `test_13_dns_bei_wiederverbindung_erneut_aufgeloest` | nach einem Netzabbruch zwei Auflösungsfehler bei der Wiederverbindung, dann Erfolg: Verbindung und «online» wiederhergestellt | bestanden (Auflösung ersetzt) |
| übersprungen | `test_04` (Broker erst später starten), `test_06` (Neustart), `test_08` (Broker stoppen), Bridge-Lebenszyklus (Broker erst später starten) | lokal geprüft (4.2) |

**Wettlauf gegen den öffentlichen Broker, Zustand vor `beenden()` (alle drei Läufe gleich):** 0,0 s verbunden;
0,3–1,0 s getrennt (Paho wartet auf den Wiederverbindungsversuch); **1,05 s: zweite TCP-Verbindung über den
Zwischenhalt aufgebaut, aber noch nicht verbunden** (Verbindungsbestätigung des Brokers ausstehend, also mitten in
der Wiederverbindung); ab 1,1 s verbunden. In allen Fällen danach keine Verbindung und kein «online».

### 4.2 Gegen die isolierte lokale Mosquitto-Testinstanz (`127.0.0.1`, `localhost`)

Vier Läufe mit 12 Tests und drei Läufe mit 13 Tests nach Ergänzung von Test 13, je alle bestanden, Exit 0, je
etwa 75–82 s; keine Treffer, keine Threads, kein Mosquitto-Prozess danach. Zusätzlich zu den Fällen aus 4.1 (dort
über `127.0.0.1` bzw. `localhost`):

| Test | Prüfung | Ergebnis |
|---|---|---|
| `test_04_ip_nicht_erreichbar_dann_erreichbar` | IPv4, Port ohne Broker (abgelehnt): Wiederholung; Broker danach gestartet → Verbindung (genau eine laut Mosquitto-Log) | bestanden |
| `test_06_mosquitto_neustart` | Broker abrupt beendet und neu gestartet: Wiederverbindung, erneut «online», Abo erneuert, genau eine neue Verbindung | bestanden |
| `test_08_beenden_getrennt_keine_wiederverbindung` | Broker weg, Paho versucht neu; `beenden()` → `True`, Paho-Thread beendet; Broker wieder da: 5 s lang keine Verbindung (Log), kein «online» | bestanden |
| `test_bridge_startet_ohne_broker_und_verbindet_spaeter` | ganzer Lebenszyklus mit nicht erreichbarem Broker: Start ohne Absturz, Wiederholung; Broker gestartet → verbunden, «online»; `beenden()` → `ok`, «offline» | bestanden |

Wettlauf lokal: 0,3–1,0 s getrennt, ab 1,05 s verbunden; der Moment innerhalb der Wiederverbindung dauert auf
Loopback nur Millisekunden und wurde lokal nicht getroffen (gegen den öffentlichen Broker schon, 4.1).

**Nicht ausgeführt:** falsche Zugangsdaten (keine Authentifizierung umgesetzt); hängendes `loop_stop()` mit echtem
Paho (nicht kontrolliert herbeiführbar; mit Fakes geprüft, AP7.4f-4a).

### 4.3 Einordnung

| Nachweis | Stand |
|---|---|
| öffentlicher Mosquitto über IPv4-Adresse | **real geprüft** (4.1) |
| öffentlicher Mosquitto über DNS-Namen | **real geprüft** (4.1) |
| lokaler Mosquitto über `127.0.0.1` und `localhost` | **real geprüft** (4.2), getrennt vom öffentlichen Broker |
| Broker-Neustart, gestoppter Broker, späteres Erreichen | nur **lokal** real geprüft (am öffentlichen Broker nicht steuerbar) |
| vorübergehender DNS-Fehler | Paho und Broker echt, **Namensauflösung ersetzt** (Tests 05, 13) |
| Raspberry Pi oder anderer bestimmter Broker-Host | **ausserhalb des Projektumfangs** |

Öffentlicher Broker: Ausfälle, Verzögerungen oder fremde Nachrichten wären nicht automatisch Fehler der Bridge.
In den drei Läufen traten keine Ausfälle auf; die Tests werten nur den eigenen Topic-Bereich aus und rechnen mit
grösseren Laufzeiten (Spielraum 3 s statt 0,5 s).

## 5. Abnahmepunkte

| Punkt | Nachweis |
|---|---|
| Brokeradresse konfigurierbar, nicht im Quellcode | `bridge.json` `broker`/`port`; Prüfung in `common/konfiguration.py`; Tests nur über Umgebungsvariablen |
| IPv4-Adresse und DNS-Name über dasselbe Feld | Tests 01 und 02 (öffentlich und lokal); `test_broker_pflicht_ohne_standard` |
| öffentliche Mosquitto-Verbindung real geprüft | 4.1, drei Läufe |
| Fehler und Wiederverbindungen kontrolliert | Tests 03, 04, 05, 06, 09, 12, 13, Bridge-Lebenszyklus |
| Shutdown und Last Will | Tests 01, 08, 09, 09b, 11 |
| keine fest eingebaute öffentliche Brokeradresse | E36: kein Standardwert mehr |
| Offline-Regression grün | Kapitel 6 |

## 6. Offline-Regression

| Suite | Ergebnis |
|---|---|
| Bridge (`tests/bridge`) | drei Läufe je **470/470**, Exit 0, keine Treffer, keine Threads nach Testende |
| Grundlagen | **257/257** (neu: `test_broker_pflicht_ohne_standard`) |
| Dozenten | **175/175** |
| Simulator offline | **36/36** |
| Statische Prüfungen | **33/33**, MQTT und Diagnose-Abbild **8/8** |
| M1 `TestBeenden`, N3 `TestErstverbindungFehler` | je **10/10** Läufe |

Angepasste bestehende Tests (nur die Test-`bridge.json` um `"broker": "broker.test"` ergänzt bzw. die
Standardwert-Prüfung auf den Pflichtfall umgestellt): `tests/grundlagen/test_konfiguration.py`,
`tests/bridge/test_einstellungen.py`, `test_sendewerk.py`, `test_main.py`, `test_isolation.py`. `.test` ist eine
reservierte Domain; es entsteht keine Verbindung.

## 7. Zugangsdaten und TLS: Lücke und Lösungsvorschlag (nicht umgesetzt)

**Lücke:** Ohne Authentifizierung kann jeder Teilnehmer des Brokers Befehle auf `…/set` senden (E12).

**Vorschlag (eigener Entscheid nötig):**
1. Benutzername in `bridge.json` (`mqtt_benutzer`), Passwort **nicht** in `bridge.json`, sondern in einer
   eigenen Datei im Teamordner (lokal, nie OneDrive, nie Git), nur beim Start gelesen, nie protokolliert und nie in
   Diagnose oder Fehlermeldungen; keine Übergabe über Kommandozeilenargumente.
2. `common.mqtt_hilfe.MqttVerbindung`: optional `username_pw_set()`; «nicht autorisiert» (CONNACK) als eigener,
   verlangsamt wiederholter Fehler.
3. TLS optional (`mqtt_tls: true`, Port 8883, CA-Zertifikat als Datei im Teamordner, Hostnamenprüfung aktiv);
   setzt einen DNS-Namen voraus, der zum Zertifikat passt.

Betroffen wären `common/konfiguration.py`, `common/mqtt_hilfe.py`, `bridge/mqtt_kanal.py`, Dozenten-Anwendung und
Simulator sowie E12.

## 8. Einschränkungen und offene Punkte

| Nr. | Punkt | Stand |
|---|---|---|
| 1 | Broker-Neustart und gestoppter Broker nur lokal prüfbar | bewusst (öffentlicher Broker nicht steuerbar) |
| 2 | vorübergehender DNS-Fehler nur mit ersetzter Namensauflösung | bewusst; real nur mit steuerbarem DNS möglich |
| 3 | Aufräumen nach unerwartetem Fehler (AP7.4 Punkt 26): mit echtem Paho für einen Fehler **vor** dem Netzwerkthread geprüft; **nach** dessen Start nur mit Fakes | teilweise |
| 4 | Zugangsdaten und TLS | nicht umgesetzt (Kapitel 7) |
| 5 | Mosquitto-Testinstallation auf dem Windows-PC bleibt installiert (Dienst gestoppt, «Manuell») | bewusst; Deinstallation über `Uninstall.exe` bzw. winget möglich |
| 6 | Der Test mit `.invalid` stellt eine Anfrage an den im System eingestellten DNS-Server | bewusst, kein Broker-Kontakt |
| 7 | KNX ausserhalb des Umfangs (Attrappe im Lebenszyklus-Test) | AP7.6 |

## 9. Status

Etappe A: AP7.4f-4 mit Commit `5152bb9` versioniert und nach `origin/main` gepusht. Etappe B (dieses Protokoll):
umgesetzt und real geprüft, **noch nicht versioniert**.

**Nachtrag 11.12.2026:** Etappe B ist seit dem 29.11.2026 mit Commit `a9b2a2d` versioniert und auf `origin/main`
veröffentlicht (Git-Historie).

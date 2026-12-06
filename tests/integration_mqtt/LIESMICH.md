# Reale MQTT-Integrationstests (AP7.4f-5)

Tests der Bridge mit **echtem Paho** und einem **echten Eclipse-Mosquitto**. Sie gehören nicht zur
Bridge-Suite (`tests/bridge`) und laufen nur, wenn die Umgebungsvariablen gesetzt sind. Brokeradressen stehen
nie im Code, sondern nur in der Umgebung. Zugangsdaten gibt es keine (E12, E36).

| Variable | Bedeutung |
|---|---|
| `BRIDGE_IT_HOST` | IPv4-Adresse des Brokers; bei einer eigenen Testinstanz eine Loopback-Adresse |
| `BRIDGE_IT_PORT` | Port eines bestehenden Brokers (nötig ohne `BRIDGE_IT_MOSQUITTO`) |
| `BRIDGE_IT_DNS` | DNS-Name, der auf denselben Broker auflöst (optional) |
| `BRIDGE_IT_DNS_UNGUELTIG` | nicht auflösbarer Name, z. B. unter der reservierten Domain `.invalid` (optional) |
| `BRIDGE_IT_MOSQUITTO` | Pfad zu `mosquitto.exe`: die Tests starten eigene, isolierte Instanzen (nur Loopback, anonym, ohne Persistenz, temporäre Konfiguration) |
| `BRIDGE_IT_ZWISCHENHALT` | lokale Loopback-Adresse des TCP-Zwischenhalts für Netzabbrüche (bei eigener Testinstanz Standard `BRIDGE_IT_HOST`) |
| `BRIDGE_IT_BERICHT` | optional: gibt die Zustände des Wettlauf-Tests aus |

Seit AP5.3 liegt hier zusätzlich `test_ap5_3_monitor_mosquitto.py` (MQTT-Monitor der Dozenten-Anwendung). Er
läuft nur mit `AP53_IT_MOSQUITTO` und ausschliesslich gegen eine eigene Instanz auf `127.0.0.1:1883`; ohne diese
Variable wird er übersprungen, auch wenn die Befehle unten ihn erfassen. Anleitung: `tests/LIESMICH.md`,
Abschnitt 4.4.

## Lokal mit isolierter Testinstanz (Windows)

Mosquitto als Dienst bleibt gestoppt; die Tests starten und beenden ihre Instanzen selbst. Alle Fälle laufen.

```powershell
$env:BRIDGE_IT_HOST = "<Loopback-Adresse>"
$env:BRIDGE_IT_DNS = "<lokaler Name, der auf diese Adresse auflöst>"
$env:BRIDGE_IT_DNS_UNGUELTIG = "<name>.invalid"
$env:BRIDGE_IT_MOSQUITTO = "$env:ProgramFiles\mosquitto\mosquitto.exe"
C:\Users\<Benutzer>\venvs\transferarbeit\Scripts\python.exe -B -W error::DeprecationWarning -m unittest discover -s tests/integration_mqtt -t tests/integration_mqtt -p "test*.py" -v
```

## Gegen einen bestehenden Broker (z. B. den öffentlichen Mosquitto-Testbroker)

Ohne `BRIDGE_IT_MOSQUITTO` kann der Broker nicht gesteuert werden; Neustart, gestoppter Broker und Nachstarten
werden mit Begründung übersprungen. Es laufen: Verbindung über IPv4 und DNS-Namen, Senden und Empfangen,
sauberes und wiederholtes Beenden, nicht auflösbarer Name, simulierte spätere Namensauflösung, unerwarteter
Erstverbindungsfehler, Last Will bei Prozessabsturz und – mit `BRIDGE_IT_ZWISCHENHALT` – Netzabbruch mit Last Will
und Wiederverbindung, Wettlauf beim Beenden sowie erneute Namensauflösung bei der Wiederverbindung.

```powershell
$env:BRIDGE_IT_HOST = "<IPv4-Adresse des Brokers, z. B. per Resolve-DnsName ermittelt>"
$env:BRIDGE_IT_PORT = "<Port, z. B. 1883>"
$env:BRIDGE_IT_DNS = "<DNS-Name des Brokers>"
$env:BRIDGE_IT_DNS_UNGUELTIG = "<name>.invalid"
$env:BRIDGE_IT_ZWISCHENHALT = "<Loopback-Adresse>"
```

Auf einem öffentlichen Broker: nur eigene, zufällige Topic-Bereiche (`IT-xxxxxx/team9/…`), keine vertraulichen
Daten; retained Meldungen der Tests werden am Ende gelöscht. Ausfälle oder Verzögerungen des Brokers sind nicht
automatisch Fehler der Bridge.

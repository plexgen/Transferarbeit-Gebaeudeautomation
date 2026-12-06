# Dozenten-Anwendung – Broker und MQTT-Monitor

Anleitung für Lehrpersonen. Sie beschreibt im Stand nach AP5.3 (06.12.2026) den gemeinsamen MQTT-Broker und den
Reiter «MQTT-Monitor». Die Reiter «Mappings» und «Simulatoren» sind hier noch nicht vollständig beschrieben.
Entwicklerdetails, Entscheide und Testnachweise stehen im [Protokoll AP5.3](../arbeitspakete/AP5_3_mqtt_monitor.md),
im [Protokoll AP5.2](../arbeitspakete/AP5_2_dozenten_verwaltung.md) und in der
[Gesamtarchitektur](../architektur/gesamtarchitektur.md).

## 1. Start

```powershell
C:\Users\<Benutzer>\venvs\transferarbeit\Scripts\python.exe -B src\dozent\app.py
```

- Es läuft höchstens eine Dozenten-Anwendung pro Benutzer. Ein zweiter Start meldet das und endet.
- Daten liegen unter `%LOCALAPPDATA%\Transferarbeit-GA\`; Datenbank `dozent.db`, Protokoll `dozent\dozent.log`.
- Eine Datenbank aus einem älteren Stand wird beim Start automatisch aktualisiert (Schema-Version 3). Vorher entsteht
  daneben eine Sicherungskopie `dozent.db.v1.bak` bzw. `dozent.db.v2.bak`; eine vorhandene Sicherung wird nie
  überschrieben.

## 2. Gemeinsamer MQTT-Broker (Reiter «Simulatoren»)

| Feld | Regel |
|---|---|
| Broker-Adresse | IPv4-Adresse oder DNS-Name, ohne `mqtt://`, ohne Port, ohne Leerzeichen; IPv6 wird nicht unterstützt |
| Port | 1–65535, üblich 1883 |
| Topic-Basis | **höchstens 32 Zeichen**, keine Leerzeichen, kein `/`, `+`, `#`, nicht mit `$` beginnend; Standard `B-TGA-23-T-a` |

Alle Teams verwenden denselben Broker und dieselbe Topic-Basis. Die Team-Topics entstehen automatisch:
`<Topic-Basis>/team<n>/…`.

**Client-IDs (S5):** Jede Verbindung erhält automatisch eine eindeutige, kurze Client-ID. Sie hängt nicht von der
Länge der Topic-Basis ab:
- Simulator: `ga-t<n>-sim-<8 Hex>`
- Dozenten-Anwendung: `ga-dz-<8 Hex>`
- Bridge: `ga-t<n>-br-<8 Hex>`

`<8 Hex>` ist ein Kennzeichen der Topic-Basis. Gleiche Basis ergibt bei allen Komponenten dasselbe Kennzeichen.

Ein geänderter Broker gilt für Simulatoren erst beim nächsten Start (Hinweis in der Tabelle, «Neu starten»). Der
MQTT-Monitor wechselt dagegen **sofort** (Kapitel 3.3).

## 3. Reiter «MQTT-Monitor»

### 3.1 Zweck

Der Monitor zeigt alle MQTT-Nachrichten der eingestellten Topic-Basis an, für alle Teams: Messwerte und Zustände der
Simulatoren, Online-Status von Simulator und Bridge, `…/set`- und `…/status`-Topics der Bridges.

Er **beobachtet nur**: Er sendet keine Nachrichten, keine Befehle und keinen Online-Status. Nachrichten werden nur im
Arbeitsspeicher gehalten (höchstens 2000), nie in eine Datei geschrieben und beim Beenden verworfen.

### 3.2 Anzeige

**Statusblock:**

| Angabe | Bedeutung |
|---|---|
| Verbindung | `verbunden seit …`, `verbindet …`, `unterbrochen – Wiederverbindung läuft`, `aus – kein gültiger Broker gespeichert` |
| Broker | Adresse, Port und Topic-Basis |
| Abonnement | `<Topic-Basis>/+/#` |
| Client-ID | `ga-dz-<8 Hex>` |
| Verbindungen | Zahl der Verbindungen, Wiederverbindungen und Unterbrechungen |
| Puffer | Nachrichten im Puffer (höchstens 2000), insgesamt empfangen, älteste verworfen |

Ein roter Hinweis zeigt den letzten Verbindungsfehler, z. B. «Broker nicht erreichbar – neuer Versuch folgt
automatisch». Der Monitor versucht es selbständig erneut, im Abstand von 1 bis 30 s.

**Tabelle (neueste Nachricht oben, höchstens 2000 Zeilen):**

| Spalte | Inhalt |
|---|---|
| Zeit | Empfangszeit mit Millisekunden (Tooltip: vollständiger Zeitstempel) |
| Team | `Team 1` … `Team 10`; `–`, wenn das Topic zu keinem Team gehört |
| Art | `Simulator`, `Online-Status`, `Bridge set`, `Bridge status`, `sonstiges`, `ohne Team` |
| Topic | vollständiges Topic |
| Payload | Text; `(leer)`; binäre Daten als `[binär, n Bytes] ff 00 …`; lange Payloads gekürzt mit Angabe der Grösse |
| QoS | 0, 1 oder 2, wie vom Sender veröffentlicht |
| Retained | `ja` nur für gespeicherte Meldungen, die der Broker beim Verbinden ausliefert; live weitergeleitete Nachrichten zeigen immer `nein` |

### 3.3 Bedienung

- **Start:** Der Monitor verbindet sich beim Öffnen der Anwendung automatisch, sobald ein gültiger Broker gespeichert
  ist. Ohne Broker zeigt er «aus».
- **Broker oder Topic-Basis ändern** (Reiter «Simulatoren», «Speichern»): Der Monitor trennt sofort, leert die Anzeige
  und verbindet sich mit den neuen Angaben. Unveränderte Angaben speichern ändert nichts.
- **Pause / Fortsetzen:** «Pause» hält nur die Anzeige an. Der Monitor empfängt weiter; der Hinweis zeigt, wie viele
  Nachrichten warten. «Fortsetzen» zeigt sie nach. Wartet die Anzeige länger als der Puffer reicht (2000), erscheint
  ein Hinweis mit der Zahl der nicht angezeigten Nachrichten.
- Die Anzeige wird nur aktualisiert, solange der Reiter sichtbar ist (im Sekundentakt). Beim Zurückwechseln werden die
  inzwischen eingetroffenen Nachrichten nachgeladen.

### 3.4 Grenzen

- Kommen dauerhaft mehr als etwa 500 Nachrichten pro Sekunde an, kann die Anzeige nicht mithalten; die ältesten
  Nachrichten werden überschrieben und als «nicht angezeigt» gezählt.
- Keine Filter, keine Suche, kein Export.
- Zwei Dozenten-Anwendungen mit derselben Topic-Basis auf verschiedenen Rechnern erhalten dieselbe Client-ID und
  trennen sich gegenseitig.

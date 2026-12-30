# KNX-MQTT-Bridge – Start und Bedienung

Anleitung für Lehrpersonen und technisch versierte Anwenderinnen und Anwender der Transferarbeitsumgebung.
Sie beschreibt den Konsolenbetrieb und die Tkinter-Oberfläche der Bridge im Stand nach AP7.5e
(Commit `67a4c10`), ergänzt um AP7.7 (Einrichtung mit `--einrichten`, Kapitel 4.5; Einzelinstanz je Teamordner,
Kapitel 5.2). Entwicklerdetails, Entscheide und Testnachweise stehen im
[Protokoll AP7.5](../arbeitspakete/AP7_5_bridge_gui.md), im
[Protokoll AP7.7](../arbeitspakete/AP7_7_mehrteambetrieb.md) und in der
[Gesamtarchitektur](../architektur/gesamtarchitektur.md). Installation, Update und Sicherung:
[installation.md](installation.md).

## 1. Zweck und Funktionsumfang

Die Bridge verbindet für **ein Team** den KNX-Bus mit einem MQTT-Broker. Welche Gruppenadressen (GA) mit
welchen MQTT-Topics verbunden sind, legt die **aktive Mapping-Konfiguration** fest (Zuordnungen mit GA, DPT,
Topic, Richtung und optionaler Übersetzung):

| Richtung | Wirkung |
|---|---|
| MQTT → KNX | Eine Nachricht auf `<basis>/team<N>/<topic>/set` wird als KNX-Telegramm auf die GA gesendet. |
| KNX → MQTT | Ein empfangenes KNX-Telegramm wird auf `<basis>/team<N>/<topic>/status` veröffentlicht. |
| bidirektional | beides |

Die Bridge gibt es in zwei Betriebsarten mit **gleichem Kern, gleichen Argumenten und gleichen Exit-Codes**:

| Betriebsart | Start | Bedienung |
|---|---|---|
| Konsole | `python -m bridge --team N` | Meldungen in der Konsole und in `bridge.log`; Ende mit Ctrl+C |
| Oberfläche (GUI) | `python -m bridge.gui --team N` | Fenster mit Statusbereich und den Reitern «Zuordnungen», «KNX-Monitor», «Diagnose» |

Die Oberfläche **zeigt** Status, Zuordnungen, KNX-Telegramme und Diagnose an und kann **eine Mapping-Datei
übernehmen**. Sie bearbeitet keine Zuordnungen, sendet keine eigenen Telegramme, zeigt keine MQTT-Nachrichten
(Payloads) und keine dekodierten Werte an. Zuordnungen bearbeiten die Teams seit AP13 mit dem eigenständigen
[Mapping-Editor](team_editor.md); die Bridge übernimmt dessen Datei unverändert (Kapitel 7.3).

## 2. Voraussetzungen

| Bestandteil | Vorgabe | Hinweis |
|---|---|---|
| Betriebssystem | Windows | Pfade und Speicherort `%LOCALAPPDATA%` sind auf Windows ausgelegt |
| Python | 3.14 | Projektvorgabe 3.14.4 (`requirements.txt`); AP7.5 geprüft mit Python 3.14.10 und Tk/Tcl 9.0 |
| `paho-mqtt` | genau 2.2.0 | laut `requirements.txt` |
| `xknx` | **genau 3.20.0** | eine andere Version startet die KNX-Kommunikation nicht (Exit-Code 3) |
| `tkinter` | Standardbibliothek | nur für die GUI; Bestandteil der üblichen Windows-Installation von Python (mit Tcl/Tk) |
| MQTT-Broker | erreichbar über IPv4-Adresse oder DNS-Namen | nötig für jeden MQTT-Datenaustausch (Kapitel 6) |
| KNX/IP-Schnittstelle | Tunneling über UDP | z. B. KNX Virtual auf demselben PC (`127.0.0.1:3671`) oder ein KNX/IP-Gateway |

`pywebview` aus `requirements.txt` wird nur von der Dozenten-Anwendung gebraucht, nicht von der Bridge.

## 3. Projektumgebung

Kurzfassung; ausführlich in [installation.md](installation.md), Kapitel 3.

1. Eine virtuelle Umgebung **ausserhalb des OneDrive-Ordners** anlegen und aktivieren (Projektregel). Ordner
   frei wählbar, im Folgenden `<VENV>`.
2. Abhängigkeiten aus dem Projektordner installieren:

   ```powershell
   <VENV>\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Die Module liegen in `src/`. Befehle aus dem **Projektordner** mit `src` im Modulpfad ausführen:

   ```powershell
   $env:PYTHONPATH = "src"
   <VENV>\Scripts\python.exe -m bridge.gui --help
   ```

   Alternativ im Ordner `src` arbeiten (`cd src`, danach `python -m bridge.gui …`).

## 4. Konfiguration (`bridge.json`)

### 4.1 Speicherort

Jede Bridge hat einen eigenen **Teamordner**:

| Start | Teamordner |
|---|---|
| ohne `--konfig` | `%LOCALAPPDATA%\Transferarbeit-GA\bridge\team<N>` |
| mit `--konfig ORDNER` | `ORDNER\team<N>` |

Im Teamordner liegen:

| Datei | Inhalt | Entsteht durch |
|---|---|---|
| `bridge.json` | Einstellungen der Bridge | `python -m bridge --einrichten` (Kapitel 4.5) oder von Hand |
| `aktive_konfiguration.json` | aktive Mapping-Konfiguration, wird beim Start geladen | Übernahme einer Mapping-Datei (Kapitel 7.3) |
| `bridge.log` (+ bis zu 4 Sicherungen) | Protokoll, rotierend je 1 MB | die Bridge selbst |
| `bridge.lock` | Sperrdatei der Einzelinstanz (Kapitel 5.2), leer | die Bridge beim Start; bleibt liegen und darf liegen bleiben |

Der Teamordner darf **nicht** in OneDrive und nicht auf einer Netzwerkfreigabe liegen; sonst bricht der Start
mit Exit-Code 2 ab («Ablage in OneDrive ist nicht erlaubt» bzw. «… auf einer Netzwerkfreigabe …»). Beim
normalen Start wird der Teamordner nicht automatisch angelegt; `--einrichten` legt ihn bei Bedarf an.

### 4.2 Felder

| Feld | Pflicht | Standard | Regel |
|---|---|---|---|
| `team` | ja | – | 1–10; muss zur Teamnummer beim Start passen |
| `broker` | ja | – | Adresse des MQTT-Brokers (IPv4-Adresse oder DNS-Name), nicht leer |
| `port` | nein | `1883` | ganze Zahl 1–65535 (MQTT-Port) |
| `knx_host` | nein | `"127.0.0.1"` | Adresse der KNX/IP-Schnittstelle, nicht leer |
| `knx_port` | nein | `3671` | ganze Zahl 1–65535 |
| `basis` | nein | `"B-TGA-23-T-a"` | Basis-Topic: ein Segment ohne `/`, ohne Leerzeichen am Anfang oder Ende |
| `startabfrage` | nein | `false` | `true` erzeugt nur einen Hinweis; Leseabfragen beim Start sind nicht freigegeben und werden nicht ausgeführt |
| `telegrammrate` | nein | `20` | Telegramme pro Sekunde, 1–50 |
| `warteschlange_max` | nein | `100` | ausstehende Befehle, 1–1000 |
| `gueltigkeit_s` | nein | `2.0` | Gültigkeit angenommener Befehle in Sekunden, 0,5–30 |

Unbekannte Felder sind nicht erlaubt. Die Datei muss gültiges JSON in UTF-8 sein. Zugangsdaten (Benutzer,
Passwort) und TLS sind nicht vorgesehen.

### 4.3 Beispiel

Minimal (Broker und KNX Virtual auf demselben PC, Team 3):

```json
{
  "team": 3,
  "broker": "127.0.0.1",
  "knx_host": "127.0.0.1"
}
```

Für einen Broker auf einem anderen Rechner dessen IPv4-Adresse oder DNS-Namen bei `broker` eintragen.

### 4.4 Fehlende oder ungültige Konfiguration

Jeder Fehler in `bridge.json` beendet den Start mit **Exit-Code 2**, bevor eine Verbindung aufgebaut wird. Die
Meldung nennt alle Fehler auf einmal, ohne vollständige Pfade, zum Beispiel:

- «Datei nicht gefunden: bridge.json»
- «Datei enthält kein gültiges JSON (Zeile …, Spalte …)»
- «Bridge-Konfiguration ungültig: Feld «broker» fehlt (…); «knx_port» muss eine ganze Zahl zwischen 1 und 65535 sein.»
- «bridge.json gehört zu Team 4, erwartet wird Team 3.»

In der GUI erscheint dazu das Dialogfenster «Konfiguration ungültig»; das Hauptfenster öffnet sich nicht.

### 4.5 `bridge.json` mit `--einrichten` erzeugen (AP7.7)

```powershell
# Broker und KNX Virtual auf demselben PC (Standardports 1883 und 3671)
python -m bridge --einrichten --team 3 --broker 127.0.0.1 --knx 127.0.0.1

# eigener Port bzw. DNS-Name; anderes Stammverzeichnis
python -m bridge --einrichten --team 3 --broker broker.schule.local:1884 --knx 127.0.0.1:3671 --konfig D:\Bridge-Konfig

# bestehende bridge.json ausdrücklich ersetzen
python -m bridge --einrichten --team 3 --broker 127.0.0.1 --knx 127.0.0.1 --ersetzen
```

| Argument | Bedeutung |
|---|---|
| `--einrichten` | `bridge.json` erzeugen und beenden; die Bridge startet **nicht** und baut keine Verbindung auf |
| `--team N` | Pflicht, 1–10 |
| `--broker ADRESSE[:PORT]` | Pflicht: MQTT-Broker als IPv4-Adresse oder DNS-Name, Port Standard 1883; ohne `mqtt://`, keine IPv6-Adresse |
| `--knx ADRESSE[:PORT]` | Pflicht: KNX/IP-Schnittstelle, z. B. KNX Virtual; Port Standard 3671 |
| `--konfig ORDNER` | optional wie beim Start (Kapitel 4.1) |
| `--ersetzen` | optional: eine bestehende `bridge.json` überschreiben |

Verhalten:

- Die erzeugte Datei enthält `team`, `broker`, `port`, `knx_host`, `knx_port`, `basis` (immer die Standardbasis
  `B-TGA-23-T-a`) und `startabfrage: false`; die übrigen Felder gelten mit ihren Standardwerten (Kapitel 4.2).
  Die Datei wird nach dem Schreiben mit demselben Prüfer geladen wie beim Start; sie startet ohne Nacharbeit.
- **Andere Topic-Basis:** Verwendet die Dozenten-Anwendung nicht die Standardbasis, nach dem Einrichten das Feld
  `basis` in `bridge.json` von Hand auf dieselbe Basis setzen. Eine Option `--basis` gibt es nicht (AP7.7-OP-3).
- Fehlende oder ungültige Angaben: **Exit-Code 2**, alle Fehler in einer Meldung, **keine Datei geschrieben**,
  zum Beispiel «Angaben für bridge.json ungültig: --broker (MQTT-Broker): Bitte nur die Adresse ohne «mqtt://»
  oder «tcp://» angeben; --knx (KNX/IP-Gateway): Port muss eine ganze Zahl zwischen 1 und 65535 sein («99999»).
  Keine Datei geschrieben.»
- Eine bestehende `bridge.json` bleibt ohne `--ersetzen` **unverändert** (Exit 2, «… besteht bereits und bleibt
  unverändert; zum Überschreiben --ersetzen angeben.»).
- Geschrieben wird atomar (temporäre Datei, dann Umbenennen); ein Schreibfehler hinterlässt keine halbe Datei.
- Läuft die Bridge im selben Teamordner, wird `bridge.json` nicht verändert (Exit 2).
- OneDrive und Netzwerkfreigaben werden wie beim Start abgelehnt (Exit 2).
- `--broker`, `--knx` und `--ersetzen` ohne `--einrichten` sind ein Fehler (Exit 2). Die Oberfläche
  (`python -m bridge.gui`) kennt `--einrichten` nicht.

## 5. Bridge starten

### 5.1 Befehle

```powershell
# Oberfläche
python -m bridge.gui --team 3

# Konsole
python -m bridge --team 3

# anderes Stammverzeichnis (Teamordner <ORDNER>\team3)
python -m bridge.gui --team 3 --konfig D:\Bridge-Konfig
```

| Argument | Bedeutung |
|---|---|
| `--team N` | Pflicht, Teamnummer 1–10 |
| `--konfig ORDNER` | optional: anderes Stammverzeichnis; der Teamordner ist dann `ORDNER\team<N>` |
| `--help` | Hilfe |

Relative Angaben bei `--konfig` beziehen sich auf das aktuelle Arbeitsverzeichnis.

### 5.2 Was beim Start passiert

1. `bridge.json` wird geladen und geprüft.
2. **Einzelinstanz:** Die Bridge sperrt `bridge.lock` im Teamordner (Betriebssystem-Sperre, gehalten bis zum
   Prozessende). Läuft im selben Teamordner bereits eine Bridge – Konsole oder Oberfläche –, endet der zweite
   Start mit Exit-Code 2 und der Meldung «Die Bridge für Team N läuft bereits (Teamordner «teamN»); ein zweiter
   Start ist nicht möglich.», **bevor** eine MQTT- oder KNX-Verbindung aufgebaut wird (Oberfläche: Dialog
   «Bridge läuft bereits», kein Hauptfenster). Andere Teamordner (anderes Team oder anderes `--konfig`) laufen
   parallel. Nach einem Absturz oder harten Beenden gibt Windows die Sperre frei; die liegen gebliebene Datei
   blockiert keinen Neustart. Nicht abgedeckt: dasselbe Team auf zwei verschiedenen PCs.
3. Die aktive Mapping-Konfiguration (`aktive_konfiguration.json`) wird geladen. Fehlt sie, startet die Bridge
   **ohne Zuordnungen** mit einem Hinweis; ist sie ungültig, ebenfalls ohne Zuordnungen, mit Fehlermeldung.
   Die Datei wird dabei nicht verändert.
4. KNX und MQTT verbinden im Hintergrund; nach einem fehlgeschlagenen Versuch folgt nach 3 s der nächste.

### 5.3 Exit-Codes

| Code | Bedeutung |
|---|---|
| 0 | regulär beendet, Herunterfahren ohne Fehler; `--einrichten`: `bridge.json` geschrieben |
| 1 | Start-, Laufzeit- oder Shutdown-Fehler; KNX-Kanal unerwartet beendet |
| 2 | ungültige Argumente, Pfade oder `bridge.json` (fehlt, ungültig, anderes Team); Bridge im selben Teamordner läuft bereits; `--einrichten`: fehlende oder ungültige Angaben, `bridge.json` besteht ohne `--ersetzen` |
| 3 | inkompatible xknx-Version |

### 5.4 Typische Startfehler

| Meldung bzw. Verhalten | Ursache | Abhilfe |
|---|---|---|
| `error: argument --team: Teamnummer 1–10 erwartet` (Exit 2) | Teamnummer fehlt oder ausserhalb 1–10 | `--team` korrekt angeben |
| «Datei nicht gefunden: bridge.json» (Exit 2) | Teamordner oder `bridge.json` fehlt | Datei mit `--einrichten` erzeugen (Kapitel 4.5) oder nach Kapitel 4 anlegen |
| «Die Bridge für Team N läuft bereits …» (Exit 2); GUI: «Bridge läuft bereits» | im selben Teamordner läuft schon eine Bridge (Konsole oder Oberfläche) | laufende Bridge verwenden oder zuerst beenden |
| «Ablage in OneDrive ist nicht erlaubt» (Exit 2) | `--konfig` zeigt in einen OneDrive-Ordner | lokalen Ordner verwenden |
| «xknx … ist installiert, geprüft und unterstützt ist nur xknx 3.20.0» (Exit 3) | falsche xknx-Version | xknx 3.20.0 gemäss `requirements.txt` |
| `ModuleNotFoundError: No module named 'bridge'` | `src` nicht im Modulpfad | Kapitel 3, Schritt 3 |
| GUI: «Start fehlgeschlagen» (Exit 1) | Fehler beim Starten der Komponenten | Meldung und `bridge.log` prüfen |

## 6. Bridge-Prozess, KNX-Verbindung und MQTT-Verbindung

Diese drei Zustände sind voneinander unabhängig:

| Zustand | Bedeutung |
|---|---|
| Bridge läuft | Prozess und Fenster sind aktiv, die Konfiguration ist geladen |
| KNX verbunden | Tunnel zur KNX/IP-Schnittstelle steht; Telegramme werden empfangen und können gesendet werden |
| MQTT verbunden | Verbindung zum Broker steht; nur dann werden `/set`-Befehle empfangen und `/status`-Meldungen veröffentlicht |

**Ohne erreichbaren Broker** läuft die Bridge weiter und versucht nach jeweils 3 s erneut zu verbinden
(Anzeige MQTT «◐ verbindet – Erstverbindung, n Fehlversuche»). KNX-Telegramme erscheinen weiterhin im
KNX-Monitor, aber **es findet kein MQTT-Datenaustausch statt**: keine Befehle von MQTT an KNX, keine
Statusmeldungen von KNX an MQTT.

**Häufige Probleme im Betrieb:**

| Problem | Prüfen |
|---|---|
| MQTT bleibt «◐ verbindet» | Läuft der Broker? Adresse und Port in `bridge.json` richtig? Firewall für TCP 1883 offen? |
| KNX wird nicht verbunden | Läuft KNX Virtual? `knx_host`/`knx_port` richtig (üblich `127.0.0.1:3671`)? Ist eine zweite Bridge mit demselben KNX Virtual verbunden? Dann diese beenden und KNX Virtual neu starten (G1, Kapitel 10) |
| KNX zeigt «verbunden», reagiert aber nicht | Ein Unterbruch wird erst nach etwa 80–110 s erkannt (Kapitel 9, Nr. 1) |
| MQTT-Befehl ohne Wirkung | Topic `<basis>/team<N>/<topic>/set` genau gleich geschrieben? Zuordnung aktiv und «MQTT → KNX» oder «bidirektional»? Wert für den DPT gültig? Erscheint im KNX-Monitor ein Telegramm «→ ausgehend»? |
| Dozenten-Anwendung zeigt «Bridge unbekannt» | Broker und `basis` in `bridge.json` müssen mit der Dozenten-Anwendung übereinstimmen (Kapitel 4.5) |
| «ohne Zuordnungen» nach dem Start | Es wurde noch keine Mapping-Datei übernommen (Kapitel 7.3) |

## 7. Oberfläche bedienen

### 7.1 Statusbereich (oben)

Abbildung 1 in Kapitel 7.2 zeigt den Statusbereich zusammen mit dem Reiter «Zuordnungen».

| Anzeige | Bedeutung |
|---|---|
| Team | Teamnummer der Bridge |
| MQTT / KNX | Zustand: «● verbunden», «◐ verbindet», «○ getrennt», «? unbekannt»; daneben Broker bzw. KNX-Ziel |
| Detailzeile | z. B. «1 Verbindung(en) seit dem Start», «Erstverbindung, 3 Fehlversuche», «6 Versuche seit der letzten Verbindung» |
| Fehlerzeile | jüngste Fehlermeldung der Verbindung mit Uhrzeit |
| Konfiguration | z. B. «Name» · 12 Zuordnungen · Stand: vollstaendig; oder «ohne Zuordnungen» |
| Stand der Anzeige | Uhrzeit der letzten Aktualisierung (etwa alle 0,5 s) |
| Hinweiszeile | z. B. «Bridge startet …», «Bridge wird beendet …» |
| Knopf «Bridge beenden» | kontrolliertes Beenden (Kapitel 7.6) |

«? unbekannt» heisst: es gab noch kein Verbindungsereignis. «◐ verbindet» erscheint nur, wenn Zähler
Verbindungsversuche belegen.

### 7.2 Reiter «Zuordnungen»

- **Kopfzeile:** Name der **laufenden** Konfiguration, Anzahl Zuordnungen (davon aktiv), Herkunft.
- **Hinweise:** z. B. «Gespeicherte Konfiguration ist nicht aktiv – angezeigt wird die laufende …», Hinweise
  zu Konfigurationen (H1) oder Startmeldungen.
- **Tabelle** (Dateireihenfolge, keine Sortierung, kein Filter): Nr., Status (aktiv/inaktiv, inaktive grau),
  Bezeichnung, Richtung, GA, DPT, Topic (relativ), Übersetzung.
- **Detailbereich:** Klick auf eine Zeile zeigt alle Angaben, die vollständigen Topics (`…/set`, `…/status`)
  und die Übersetzungstabelle.

Die Ansicht wird etwa alle 2 s aus der laufenden Konfiguration aktualisiert.

![Bridge mit Statusbereich und Reiter «Zuordnungen»](bilder/BA-09_bridge_zuordnungen.png)

*Abbildung 1: Bridge Team 1 mit Statusbereich und Reiter «Zuordnungen»; die erste Zeile ist ausgewählt, der
Detailbereich zeigt die vollständigen Topics. MQTT ist verbunden. KNX steht auf «? unbekannt», weil die Aufnahme
ohne KNX-Schnittstelle entstand. Aufnahme vom 28.12.2026 mit Testdaten.*

### 7.3 Mapping-Datei übernehmen

Eine Mapping-Datei ist ein **Team-Mapping** im Austauschformat des Projekts (JSON, aus dem
[Mapping-Editor](team_editor.md) des Teams oder aus der Dozenten-Anwendung exportiert) für **dasselbe Team**,
höchstens 1 MB und 500 Zuordnungen. Die Arbeitsdatei des Editors liegt im selben Teamordner
(`team_mapping.json`); im Editor kopiert «Pfad kopieren» ihren Pfad für das Feld «Dateiname» des Dateidialogs.

1. Im Reiter «Zuordnungen» auf **«Mapping-Datei übernehmen …»** klicken. Der Knopf ist nur aktiv, solange die
   Bridge läuft, keine Übernahme läuft und nicht beendet wird.
2. Im Dialog «Mapping-Datei wählen» die JSON-Datei auswählen (Abbruch: nichts geschieht).
3. Die Rückfrage «Mapping-Datei übernehmen?» zeigt Team, Dateiname und vollständigen Pfad. Mit «Ja» bestätigen.
   ![Rückfrage «Mapping-Datei übernehmen?»](bilder/BA-10_bridge_mapping_uebernehmen.png)

   *Abbildung 2: Rückfrage mit Team, Dateiname und vollständigem Pfad. Die Datei liegt hier in einem neutralen
   Beispielordner. Aufnahme vom 28.12.2026 mit Testdaten.*
4. Die Meldungsleiste zeigt «Mapping-Datei wird geprüft und übernommen …». Prüfung, Speichern und Umschalten
   übernimmt der Bridge-Kern; das Ergebnis erscheint nach wenigen Sekunden.

Die aktive Konfigurationsdatei selbst kann nicht erneut übernommen werden (Hinweis «Aktive
Konfigurationsdatei gewählt»).

**Ergebnisse:**

| Anzeige | Bedeutung |
|---|---|
| «Mapping-Datei übernommen» | neue Konfiguration aktiv und gespeichert; Hinweise H1 werden angezeigt |
| «Mapping-Datei abgelehnt» | Datei ungültig (Fehlerliste, gekürzt «… und n weitere Meldungen»); **bisherige Konfiguration bleibt aktiv und gespeichert** |
| «Gespeichert, aber nicht aktiv» | neue Konfiguration gespeichert, aber nicht aktiviert; wird beim nächsten Start geladen |
| «Aktiv, aber nicht vollständig» | neue Konfiguration aktiv, MQTT-Abonnements oder Tick evtl. unvollständig; die Bridge wiederholt dies selbst |
| «Übernahme nicht abgeschlossen – Speicherzustand unklar» | widersprüchliche Rückmeldungen des Kerns (Kapitel 9, Nr. 3); aktive und gespeicherte Konfiguration prüfen, bevor weitere Änderungen erfolgen |
| «Konfigurationsstand nicht bestimmbar» | inkonsistenter Zustand; Diagnose und Reiter «Zuordnungen» prüfen |
| «Übernahme abgebrochen» / «… mit unerwartetem Fehler beendet» | kein Ergebnis; keine Aussage über den Zustand |

Fehler und Warnungen erscheinen zusätzlich in einem Meldungsfenster.

### 7.4 Reiter «KNX-Monitor»

Zeigt die KNX-Telegramme der laufenden Bridge, **neueste oben**, höchstens 500 Zeilen.

| Spalte | Inhalt |
|---|---|
| Zeit | Ortszeit des Telegramms |
| Richtung | «← eingehend» (vom Bus) oder «→ ausgehend» (von der Bridge gesendet) |
| Art / Ergebnis | eingehend: «empfangen», «ignoriert» (z. B. Leseanforderung), «Echo (eigene Adresse)»; ausgehend: «Sendeversuch – Ergebnis offen», danach «gesendet» oder «Sendefehler» (die Zeile wird nachgeführt) |
| GA | Gruppenadresse |
| Dienst | `write`, `response`, `read` |
| Nutzdaten (roh) | wie empfangen, z. B. `1`, `0x5F`; **keine** Umrechnung in Werte |
| Quelle / Bezeichnung | eingehend: physikalische Adresse, ergänzt um die Bezeichnung(en) der Zuordnungen mit dieser GA; ausgehend: Bezeichnung der sendenden Zuordnung |

Farben: ausgehend blau, Sendefehler rot, Echo und ignorierte Telegramme grau.

![KNX-Monitor mit eingehendem und ausgehendem Telegramm](bilder/BA-11_bridge_knx_monitor.png)

*Abbildung 3: KNX-Monitor mit KNX und MQTT verbunden; darin ein ausgehendes Telegramm auf `0/0/1` («gesendet») und
ein eingehendes Telegramm auf `0/0/2` («Büro Status»). Aufnahme vom 28.12.2026 mit Testdaten und KNX Virtual.*

| Bedienung | Wirkung |
|---|---|
| «Anhalten» / «Fortsetzen» | Anzeige einfrieren bzw. weiterführen; die Bridge erfasst weiter, beim Fortsetzen wird nachgeführt |
| «Ansicht leeren» | blendet alle bisherigen Einträge aus; die Diagnose der Bridge wird **nicht** verändert |
| Zeile auswählen | solange eine Zeile ausgewählt ist, springt die Ansicht nicht automatisch nach oben |

Die Infozeile nennt die Anzahl Einträge und «verloren im Ringpuffer der Diagnose: n». Die Bridge speichert
höchstens die letzten 500 Telegramme; ältere fallen heraus und werden dort gezählt.

### 7.5 Reiter «Diagnose»

- **KNX / MQTT:** Zustand und Detail wie im Statusbereich, mit letzter Fehlermeldung.
- **Übersicht:** Anzahl Protokolleinträge, davon Fehler, Zusammenfassungen, verlorene Einträge, Sendewerk
  wartend.
- **Protokoll** (neueste oben, höchstens 1000 Einträge): Zeit, Stufe (Hinweis/Fehler), Quelle, Meldung, Kontext.
  Fehler rot. Gleichartige Meldungen werden zusammengefasst und mit «Σ n: …» angezeigt.
- **Zähler:** alle Zähler der Komponenten (Diagnose, Vermittler, Sendewerk, MQTT-Kanal, KNX-Kanal) mit ihren
  technischen Namen. Verlust- und Fehlerzähler mit Wert > 0 sind rot hervorgehoben.

Die Ansicht ist nur lesend; nichts in diesem Reiter verändert die Bridge.

![Reiter «Diagnose»](bilder/BA-12_bridge_diagnose.png)

*Abbildung 4: Reiter «Diagnose» mit KNX-/MQTT-Zustand, Übersicht, Protokoll und Zählern. Die Spalte «Meldung» ist
rechts abgeschnitten (Kapitel 9, Nr. 5). Aufnahme vom 28.12.2026 mit Testdaten, ohne KNX-Schnittstelle.*

### 7.6 Fenster schliessen und beenden

1. Fenster schliessen oder «Bridge beenden» klicken.
2. Rückfrage «Bridge beenden?» – «Soll die Bridge kontrolliert beendet werden?». «Nein»: die Bridge läuft
   unverändert weiter.
3. Bei «Ja»: «Bridge wird beendet …»; Verbindungen werden geordnet getrennt; das Fenster schliesst sich danach
   selbst. Das kann einige Sekunden dauern; das Fenster bleibt währenddessen bedienbar.

Ctrl+C in der Konsole, aus der die GUI gestartet wurde, beendet ohne Rückfrage. Schliessen während des
Starts beendet die Bridge direkt nach dem Start. Eine laufende Übernahme wird nicht mehr angezeigt; die Bridge
schliesst sie selbst ab bzw. bricht sie ab.

## 8. Konsolenbetrieb

```powershell
python -m bridge --team 3
```

Die Konsole zeigt Meldungen der Bridge (Stufe INFO und höher), z. B. «Bridge Team 3 läuft; Ende mit
Ctrl+C.» oder Warnungen zu Verbindungsversuchen. **Ctrl+C** beendet kontrolliert. Im Konsolenbetrieb gibt es
keinen Bedienweg für die Übernahme einer Mapping-Datei; dafür die GUI verwenden (Kapitel 7.3). Eine in der GUI
übernommene Konfiguration lädt auch der Konsolenbetrieb beim nächsten Start (`aktive_konfiguration.json`).

Wird die Ausgabe in eine Datei umgeleitet, vorher `$env:PYTHONIOENCODING = "utf-8"` setzen; sonst erscheinen
Umlaute je nach Programm falsch. `bridge.log` ist davon nicht betroffen.

## 9. Bekannte Einschränkungen

| Nr. | Art | Thema | Bedeutung für die Bedienung |
|---|---|---|---|
| 1 | erwartetes Verhalten | KNX-Unterbruch wird erst nach **etwa 80–110 s** erkannt | Bis dahin steht KNX noch auf «verbunden», obwohl die Schnittstelle weg ist. Danach «getrennt» bzw. «verbindet»; zwischen zwei Versuchen liegen 3 s Wartezeit (im Test etwa alle 4 s ein Versuch) |
| 2 | erwartetes Verhalten | MQTT ohne Broker | siehe Kapitel 6 |
| 3 | bekannter Fehler (Kern) | Speicherstatus-Randfall bei der Übernahme: in einem seltenen Fehlerfall meldet der Kern «nicht gespeichert», obwohl die neue Datei gespeichert ist | Die GUI zeigt dann «Speicherzustand unklar». Vor weiteren Änderungen Reiter «Zuordnungen» (Hinweis «Gespeicherte Konfiguration ist nicht aktiv») und Diagnose prüfen; nach einem Neustart wird die gespeicherte Datei geladen |
| 4 | bekannter Fehler (ohne Auswirkung) | Meldung `invalid command name "…_takt"` in der Konsole beim Schliessen | harmlos, keine Auswirkung auf das Beenden |
| 5 | Einschränkung (S4, geprüft am 28.12.2026) | Anzeigeskalierung (DPI) und Fenstergrösse: bei 125 % und 150 % ist die Schrift unscharf, aber lesbar, bei 100 % scharf (Entscheid E-R-12: nur dokumentiert). Im Reiter «Diagnose» ist die Spalte «Meldung» abgeschnitten, ohne waagrechte Bildlaufleiste. In der kleinsten Fenstergrösse ist die Rückmeldung nach «Mapping-Datei übernehmen» rechts abgeschnitten; die Zuordnungstabelle zeigt dort 2 Zeilen, das Diagnose-Protokoll 3 Zeilen. Fensterhöhe wächst bei langen Meldungen | für scharfe Schrift 100 % Skalierung verwenden; die volle Meldung des letzten Verbindungsversuchs steht im Statusbereich. Einzelheiten: [einschraenkungen.md](einschraenkungen.md) Kapitel 5 |
| 6 | Einschränkung | Bildlauf im KNX-Monitor kann sich bei ausgewählter Zeile und vielen Telegrammen um einzelne Zeilen verschieben | Auswahl aufheben, um wieder automatisch die neuesten Einträge zu sehen |
| 7 | teilweise real geprüft | Senden an KNX ist seit AP7.6 mit KNX Virtual nachgewiesen. Die Bezeichnungen eingehender Telegramme in der Oberfläche sind nur in automatisierten Tests geprüft | keine bekannte Auswirkung |
| 8 | Einschränkung | Zeitanzeige | eine Änderung der Windows-Systemzeit während des Betriebs wird erst nach einem Neustart berücksichtigt |
| 9 | erwartetes Verhalten | Statusanzeige kurzzeitig «getrennt» statt «verbindet»; MQTT nach früherer Verbindung «getrennt» | vorsichtigere Anzeige; die Zähler sind bis etwa 1 s verzögert |

Vollständige Liste über alle Programme: [einschraenkungen.md](einschraenkungen.md). Details und Nachweise: [Protokoll AP7.5, Kapitel 11](../arbeitspakete/AP7_5_bridge_gui.md#11-bekannte-einschränkungen-und-technische-schulden).

## 10. Sicherheit und Betriebshinweise

- **Keine Zugangsdaten** in `bridge.json` oder Beispieldateien; die Bridge unterstützt keine
  Broker-Anmeldung und kein TLS.
- **Externe bzw. öffentliche Broker** nur mit ausdrücklicher Freigabe verwenden; Topics anderer Teams nicht
  verändern.
- **Mapping-Dateien vor der Übernahme prüfen** (richtiges Team, beabsichtigte Zuordnungen). Nach der Übernahme
  sendet die Bridge bei MQTT-Befehlen auf `…/set` Telegramme auf die eingetragenen Gruppenadressen.
- **Teamordner lokal halten:** nicht in OneDrive, nicht auf Netzwerkfreigaben (wird beim Start geprüft). Die
  Bridge selbst verwendet keine SQLite-Datenbank.
- **`bridge.json`, `aktive_konfiguration.json` und `bridge.log` nicht unbedacht löschen:** ohne
  `bridge.json` startet die Bridge nicht; ohne `aktive_konfiguration.json` startet sie ohne Zuordnungen;
  `bridge.log` ist das Protokoll für die Fehlersuche. Sichern und Wiederherstellen des Teamordners:
  [installation.md](installation.md), Kapitel 5.
- **Eine Bridge je Team:** Ein zweiter Start im selben Teamordner wird abgewiesen (Kapitel 5.2). Dasselbe
  Team auf zwei verschiedenen PCs wird nicht erkannt und ist zu vermeiden.
- **Ein KNX-Tunnel je KNX Virtual:** Zwei Bridges mit je einem Tunnel auf demselben KNX Virtual funktionieren
  nicht zuverlässig (G1, AP7.7). Jedes Team braucht einen eigenen KNX Virtual auf dem eigenen Team-PC. Der Betrieb
  mit mehreren PCs ist nicht nachgewiesen (E1, Entscheid des Auftraggebers vom 30.12.2026): Geprüft ist ein separater Team-Rechner für ein Team
  (Zweitrechner-Test 30.12.2026), nicht der Betrieb mit mehreren Team-PCs. Alle Grenzen: [einschraenkungen.md](einschraenkungen.md).

## 11. Weiterführende Dokumente

- [Protokoll AP7.5 – Tkinter-Oberfläche der Bridge](../arbeitspakete/AP7_5_bridge_gui.md)
- [Protokoll AP7.7 – Mehrteambetrieb, Einrichtung und Einzelinstanz](../arbeitspakete/AP7_7_mehrteambetrieb.md)
- [AP7.4 – Kanäle, Sendewerk, Vermittler und Lebenszyklus](../arbeitspakete/AP7_4_kanaele_lebenszyklus.md)
- [AP7.4f-5 – Reale MQTT-Integration mit Mosquitto](../arbeitspakete/AP7_4f5_mqtt_integration.md)
- [Mapping-Editor der Teams (AP13)](team_editor.md)
- [Gesamtarchitektur](../architektur/gesamtarchitektur.md)
- [Entscheidungsprotokoll](../architektur/entscheidungsprotokoll.md)

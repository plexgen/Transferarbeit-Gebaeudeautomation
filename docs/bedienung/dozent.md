# Dozenten-Anwendung – Bedienungsanleitung

Anleitung für Lehrpersonen, auch ohne Programmierkenntnisse. Sie beschreibt die Dozenten-Anwendung im Stand nach
AP8 (07.12.2026, Hinweise ergänzt am 11.12.2026): die Reiter «Mappings», «Simulatoren», «MQTT-Monitor» und «Zustände» sowie das Zusammenspiel mit
der KNX-MQTT-Bridge. Entwicklerdetails, Entscheide und Testnachweise stehen im
[Protokoll AP8](../arbeitspakete/AP8_aktorzustaende.md), im
[Protokoll AP5.3](../arbeitspakete/AP5_3_mqtt_monitor.md), im
[Protokoll AP5.2](../arbeitspakete/AP5_2_dozenten_verwaltung.md) und in der
[Gesamtarchitektur](../architektur/gesamtarchitektur.md). Die Bridge selbst ist in der
[Bedienungsanleitung der Bridge](bridge.md) beschrieben. Installation, Update und Sicherung:
[installation.md](installation.md); Grenzen der Lösung: [einschraenkungen.md](einschraenkungen.md).

> **Seit AP13 (29.12.2026):** Die Teams bearbeiten ihre Mapping-Konfiguration selbständig mit dem
> [Mapping-Editor](team_editor.md). Die Datei des Teams ist massgebend (E37). Die Lehrperson **kann** Teamdateien
> empfangen, ansehen und importieren (Kapitel 4.6 und 4.10), muss es aber nicht.

> **Seit AP14 (31.12.2026, Kann-Ziel nach v1.0.0):** Der Knopf «Statusanzeige öffnen» öffnet ein zweites Fenster mit
> einer reinen Anzeige aller Teams (Kapitel 7a). Es schaltet und sendet nichts.

**Inhalt**

1. Start
2. Überblick: Bestandteile und Zusammenspiel der Reiter
3. Gemeinsamer MQTT-Broker
4. Reiter «Mappings»
5. Reiter «Simulatoren»
6. Reiter «MQTT-Monitor»
7. Reiter «Zustände»
7a. Statusanzeige (zweites Fenster, AP14)
8. Fehlerbehebung
9. Sicherung, Update und Grenzen

## 1. Start

Erstinstallation: [installation.md](installation.md). Start im Projektordner:

```powershell
C:\Users\<Benutzer>\venvs\transferarbeit\Scripts\python.exe -B src\dozent\app.py
```

- Es läuft höchstens eine Dozenten-Anwendung pro Benutzer. Ein zweiter Start meldet das und endet.
- Daten liegen unter `%LOCALAPPDATA%\Transferarbeit-GA\`; Datenbank `dozent.db`, Protokoll `dozent\dozent.log`.
- Eine Datenbank aus einem älteren Stand wird beim Start automatisch aktualisiert (Schema-Version 3). Vorher entsteht
  daneben eine Sicherungskopie `dozent.db.v1.bak` bzw. `dozent.db.v2.bak`; eine vorhandene Sicherung wird nie
  überschrieben.
- Das Fenster hat oben vier Reiter: **«Mappings»**, **«Simulatoren»**, **«MQTT-Monitor»**, **«Zustände»**. Die
  Schaltfläche
  **«Aktualisieren»** rechts oben lädt die Vorlagen und Teamkopien im Reiter «Mappings» neu.
- **Schliessen:** Beim Schliessen des Fensters fragt die Anwendung immer nach: «Dozenten-Anwendung schliessen?
  Ungespeicherte Änderungen gehen verloren.» Danach trennt sie den MQTT-Monitor und beendet alle laufenden
  Simulatoren geordnet (Kapitel 5.4).

## 2. Überblick: Bestandteile und Zusammenspiel der Reiter

### 2.1 Begriffe

| Begriff | Erklärung |
|---|---|
| **MQTT** | Nachrichtenprotokoll. Programme senden Nachrichten an einen Vermittler (Broker) und abonnieren dort Nachrichten anderer Programme. |
| **MQTT-Broker** | Der Vermittler aller MQTT-Nachrichten, z. B. Mosquitto auf einem Schulrechner. Alle Teams verwenden denselben Broker. |
| **Topic** | «Adresse» einer MQTT-Nachricht, z. B. `B-TGA-23-T-a/team3/hallenbad/wasser/ph`. Ebenen werden mit `/` getrennt. |
| **Payload** | Inhalt einer MQTT-Nachricht, z. B. `ON` oder `7.2`. |
| **Topic-Basis** | Erste Ebene aller Topics, gemeinsam für alle Teams (Standard `B-TGA-23-T-a`). |
| **Gruppenadresse (GA)** | Adresse im KNX-System, dreistufig, z. B. `0/0/1`. |
| **DPT** | Datenpunkttyp in KNX. Er legt fest, welche Werte eine GA kennt, z. B. DPT 1.001 «Schalten» mit `ON`/`OFF`. |
| **Mapping** | Liste von Zuordnungen. Eine Zuordnung verbindet ein MQTT-Topic mit einer GA (Kapitel 4). |
| **Vorlage** | Mapping, das die Lehrperson vorbereitet und an Teams verteilt. |
| **Teamkopie** | Mapping eines einzelnen Teams; eine Kopie einer Vorlage oder importiert. |

### 2.2 Die fünf Bestandteile

| Bestandteil | Was es ist | Wer startet es | Wo |
|---|---|---|---|
| **Dozenten-Anwendung** | Dieses Programm: Mappings verwalten, Simulatoren steuern, MQTT-Verkehr beobachten, KNX-Aktorzustände anzeigen | Lehrperson | Dozenten-PC |
| **Simulatorprozess** | Simuliert das Hallenbad eines Teams und sendet Messwerte über MQTT; ein eigenes Programm pro Team | die Dozenten-Anwendung, Reiter «Simulatoren» | Dozenten-PC (im Hintergrund, ohne Fenster) |
| **KNX-MQTT-Bridge** | Verbindet für **ein** Team den KNX-Bus mit MQTT gemäss Mapping | **von Hand**, eigenes Programm ([Anleitung](bridge.md)) | Rechner, der KNX erreicht |
| **KNX Virtual** | KNX-Testanlage als Software (Ersatz für einen echten KNX-Bus) | von Hand | Testrechner |
| **MQTT-Broker** | Vermittelt alle MQTT-Nachrichten | separat eingerichteter Dienst | Schulnetz |

> **Wichtig:** Die Dozenten-Anwendung startet **keine** KNX-MQTT-Bridge und überträgt kein Mapping automatisch an
> eine Bridge. Ein Mapping gelangt so zur Bridge: in der Dozenten-Anwendung **exportieren** (Kapitel 4.6), dann in
> der Bridge-Oberfläche mit **«Mapping-Datei übernehmen …»** einlesen ([Bridge-Anleitung, Kapitel 7.3](bridge.md)).
> Die Simulatoren verwenden kein Mapping.

### 2.3 Arbeitsablauf

| Schritt | Reiter / Ort | Tätigkeit | Kapitel |
|---|---|---|---|
| 1 | «Simulatoren», Formular «Gemeinsamer MQTT-Broker» | Broker-Adresse, Port und Topic-Basis speichern | 3 |
| 2 | «Simulatoren», Tabelle | Teams benennen, aktiv oder inaktiv setzen | 5.3 |
| 3 | «Mappings» | Vorlage erstellen oder importieren, an Teams zuweisen, Teamkopien anpassen, exportieren | 4 |
| 4 | «Simulatoren», Tabelle | Simulatoren der aktiven Teams starten | 5.3 |
| 5 | (Bridge, ausserhalb der Anwendung) | Bridge pro Team starten, exportiertes Mapping übernehmen | [bridge.md](bridge.md) |
| 6 | «MQTT-Monitor» | Prüfen, ob Nachrichten von Simulatoren und Bridges ankommen | 6 |
| 7 | «Zustände» | Prüfen, ob die Bridge eines Teams online ist und welche Zustände ihre KNX-Aktoren melden | 7 |
| 8 | alle | Fehler beheben | 8 |

### 2.4 Topics eines Teams

Alle Topics eines Teams beginnen mit `<Topic-Basis>/team<n>/`. Die Anwendung setzt diesen Anfang automatisch; er wird
nirgends von Hand eingetragen. Beispiel für Team 3 mit der Standard-Basis `B-TGA-23-T-a`:

| Art | Topic | Herkunft |
|---|---|---|
| Messwert des Simulators | `B-TGA-23-T-a/team3/hallenbad/wasser/ph` | Simulator |
| Steuerung des Simulators | `B-TGA-23-T-a/team3/hallenbad/steuerung/pumpe` | von aussen (z. B. Lernende); die Anwendung sendet keine Steuerbefehle |
| Online-Status Simulator | `B-TGA-23-T-a/team3/simulator/status` (Payload `online` / `offline`) | Simulator |
| Online-Status Bridge | `B-TGA-23-T-a/team3/bridge/status` (Payload `online` / `offline`) | Bridge |
| Befehl an die Bridge | `B-TGA-23-T-a/team3/<Mapping-Topic>/set` | von aussen; die Bridge empfängt |
| Meldung der Bridge | `B-TGA-23-T-a/team3/<Mapping-Topic>/status` | Bridge |

`<Mapping-Topic>` ist das relative Topic aus der Spalte «MQTT-Topic» des Mappings (Kapitel 4.2).

### 2.5 Wo Topics angezeigt werden

Die Anwendung hat **keine Liste aller Topics eines Teams**. Topics erscheinen an vier Stellen mit unterschiedlichem
Zweck:

| | Reiter «Mappings» | Reiter «MQTT-Monitor» | Reiter «Zustände» | Reiter «Simulatoren» |
|---|---|---|---|---|
| Was ist zu sehen | relative Topics der Zuordnungen (Spalte «MQTT-Topic») | vollständige Topics der empfangenen Nachrichten mit Team und Art | letzter Wert jedes `…/status`-Topics eines Teams, mit Bezeichnung, GA und DPT aus dem Team-Mapping | nur die Topic-Basis (Formular und Spalte «Verwendeter Broker») |
| Datenquelle | gespeicherte Vorlagen und Teamkopien (Datenbank) | MQTT-Broker, Abonnement `<Topic-Basis>/+/#` | dieselbe MQTT-Verbindung wie der Monitor, dazu das Team-Mapping aus der Datenbank | gespeicherte Broker-Einstellung bzw. Konfiguration des laufenden Simulators |
| Aktualisierung | beim Laden, Speichern und mit «Aktualisieren» | im Sekundentakt, solange der Reiter sichtbar ist | im Sekundentakt, solange der Reiter sichtbar ist | im Sekundentakt, solange der Reiter sichtbar ist |
| Zeigt Topics an, die tatsächlich verwendet werden | nein, nur konfigurierte | ja, nur tatsächlich gesendete | ja, nur gemeldete `…/status`-Topics | nein |
| Bearbeitbar | ja | nein (nur beobachten) | nein (nur anzeigen) | Topic-Basis ja |
| `/set` und `/status` | nicht sichtbar (werden automatisch ergänzt) | als Art «Bridge set» / «Bridge status» | nur `/status` (ohne Endung angezeigt) | – |

Wechsel zwischen den Bereichen: über die vier Reiter oben. Es gibt keine direkten Sprünge zwischen den Reitern;
beim Zurückwechseln behält jeder Reiter seinen Stand. Den Reiter «Mappings» nur verlassen, wenn Änderungen
gespeichert sind; ungespeicherte Änderungen bleiben zwar im Editor stehen, gelten aber noch nirgends.

## 3. Gemeinsamer MQTT-Broker

Das Formular «Gemeinsamer MQTT-Broker» steht oben im Reiter «Simulatoren» (Abbildung 6 in Kapitel 5).

| Feld | Regel |
|---|---|
| Broker-Adresse | IPv4-Adresse oder DNS-Name, ohne `mqtt://`, ohne Port, ohne Leerzeichen; IPv6 wird nicht unterstützt |
| Port | 1–65535, üblich 1883 |
| Topic-Basis | **höchstens 32 Zeichen**, keine Leerzeichen, kein `/`, `+`, `#`, nicht mit `$` beginnend; Standard `B-TGA-23-T-a` |

1. Felder ausfüllen.
2. «Speichern» klicken.
3. Erfolg: grüne Zeile «Gespeichert: <Adresse>:<Port>, Topic-Basis «…».» Fehler: rote Meldung «Nicht gespeichert: …»
   mit der Liste der Fehler direkt beim Formular.

Alle Teams verwenden denselben Broker und dieselbe Topic-Basis. Die Team-Topics entstehen automatisch:
`<Topic-Basis>/team<n>/…`. Ohne gültig gespeicherten Broker lässt sich kein Simulator starten, und der
MQTT-Monitor bleibt aus.

**Client-IDs (S5):** Jede Verbindung erhält automatisch eine eindeutige, kurze Client-ID. Sie hängt nicht von der
Länge der Topic-Basis ab:
- Simulator: `ga-t<n>-sim-<8 Hex>`
- Dozenten-Anwendung: `ga-dz-<8 Hex>`
- Bridge: `ga-t<n>-br-<8 Hex>`

`<8 Hex>` ist ein Kennzeichen der Topic-Basis. Gleiche Basis ergibt bei allen Komponenten dasselbe Kennzeichen.

> **Achtung:** Ein geänderter Broker gilt für Simulatoren erst beim nächsten Start. Laufende Simulatoren werden
> nicht automatisch neu gestartet; die Tabelle weist darauf hin («Neu starten», Kapitel 5.3). Der MQTT-Monitor
> wechselt dagegen **sofort** (Kapitel 6.3). Die Bridges erhalten den Broker nicht aus der Dozenten-Anwendung; er
> wird dort separat eingerichtet ([bridge.md](bridge.md)).

## 4. Reiter «Mappings»

### 4.1 Zweck

Ein **Mapping** legt fest, welche MQTT-Nachrichten die KNX-MQTT-Bridge eines Teams in KNX-Telegramme umsetzt und
umgekehrt. Jede **Zuordnung** (eine Zeile) verbindet:

| Angabe | Bedeutung |
|---|---|
| MQTT-Topic | relatives Topic, z. B. `Beleuchtung/Erdgeschoss/Buero/EIN_AUS` |
| Gruppenadresse | KNX-Adresse, z. B. `0/0/1` |
| DPT | Datenpunkttyp, legt die gültigen Werte fest |
| Richtung | «MQTT → KNX», «KNX → MQTT» oder «bidirektional» |

**Vorlagen und Teamkopien:**

- Eine **Vorlage** bereitet die Lehrperson einmal vor. Sie gehört keinem Team.
- Eine **Teamkopie** ist das Mapping eines Teams (höchstens eine pro Team). Sie entsteht durch Zuweisen einer Vorlage
  oder durch Import einer Datei.
- Die Bridge eines Teams arbeitet mit der exportierten Teamkopie dieses Teams.

### 4.2 Aufbau des Reiters

![Reiter «Mappings» mit geöffneter Vorlage](bilder/BA-01_dozent_mappings_uebersicht.png)

*Abbildung 1: Reiter «Mappings». Links die Vorlage «S4-Prüfvorlage» und die Teamkopien von Team 1 bis 10 mit Status,
rechts die Vorlage im Editor. Aufnahme vom 28.12.2026 mit Testdaten.*

**Linke Seite:**

| Bereich | Inhalt |
|---|---|
| «Vorlagen» mit «Neu» und «Importieren …» | Liste der Vorlagen mit Name, Version (`v1`, `v2` …), Anzahl Zuordnungen und Anzahl Teams, die sie verwenden |
| «Teamkopien» | Tabelle Team 1–10 mit Spalten «Team», «Mapping», «Status» |

**Status der Teamkopien:**

| Zeichen | Status | Bedeutung |
|---|---|---|
| – | kein Mapping | Team hat noch keine Teamkopie |
| ○ | ohne Vorlage | Teamkopie importiert, ohne Verbindung zu einer Vorlage |
| ● | entspricht Vorlage v… | Teamkopie gleicht der aktuellen Vorlage |
| ✎ | eigene Änderungen (Vorlage v…) | Teamkopie wurde nach dem Zuweisen verändert |
| ▲ | neue Vorlagenversion v… | Vorlage wurde nach dem Zuweisen geändert; Teamkopie ist älter |

**Rechte Seite (Editor):** Ein Klick auf eine Vorlage oder ein Team öffnet sie im Editor. Oben steht
**«VORLAGE»** oder **«TEAMKOPIE»**. Ungespeicherte Änderungen zeigt **«● geändert»** an.

**Zuordnungstabelle im Editor:**

| Spalte | Eingabe |
|---|---|
| Nr. | laufende Nummer |
| Bezeichnung | frei wählbarer Name, Pflichtfeld |
| Richtung | Auswahl «MQTT → KNX», «KNX → MQTT», «bidirektional» |
| MQTT-Topic | relatives Topic, **ohne** Topic-Basis, **ohne** `team<n>`, **ohne** `/set` bzw. `/status` |
| Gruppenadresse | z. B. `0/0/1` |
| DPT | Auswahl aus den erlaubten DPT |
| Übersetzung | «▸ keine» oder «▸ n Werte»; aufklappen, um Wertpaare zu bearbeiten |
| Aktiv | Häkchen; inaktive Zeilen bleiben gespeichert, werden aber nicht verwendet |
| ✕ | Zeile entfernen |

### 4.3 Vorlage anlegen und bearbeiten

1. Links bei «Vorlagen» auf **«Neu»** klicken.
2. **Name** eingeben. Der Name ist eindeutig und kann später **nicht** geändert werden.
3. Optional **Beschreibung** eingeben (höchstens 1000 Zeichen; ein Zähler zeigt die Länge).
4. Mit **«Zeile +»** eine Zuordnung hinzufügen. Neue Zeilen beginnen mit Richtung «MQTT → KNX», dem ersten DPT der
   Liste und «Aktiv».
5. Felder ausfüllen.
6. **«Prüfen»** klicken (optional): prüft ohne zu speichern. Erfolg: «Prüfung bestanden: n Zuordnungen gültig.»
7. **«Speichern»** klicken. Die Anwendung prüft erneut. Nur ein fehlerfreies Mapping wird gespeichert; die
   Version steigt um 1.

Weitere Schaltflächen im Editor einer Vorlage:

| Schaltfläche | Wirkung |
|---|---|
| «Verwerfen» | ungespeicherte Änderungen verwerfen (mit Rückfrage) |
| «Zuweisen an Teams …» | Vorlage an Teams verteilen (Kapitel 4.5) |
| «Exportieren …» | gespeicherten Stand als JSON-Datei speichern (Kapitel 4.6) |
| «Löschen» | Vorlage löschen (mit Rückfrage). Nicht möglich, solange Teams sie verwenden: «Löschen nicht möglich: wird von … verwendet.» |

Der Infoblock zeigt «Version», «Geändert», «Zuordnungen» und «Verwendet von».

**Übersetzung:** Eine Übersetzung ersetzt eigene Wörter durch Standardwerte des DPT, z. B. `ein` → `ON`.

1. In der Spalte «Übersetzung» auf «▸ keine» klicken.
2. Mit **«Paar +»** ein Wertpaar «MQTT-Wert → Standardwert» hinzufügen. Der Hinweis «Gültige Standardwerte für …»
   nennt die erlaubten Werte.
3. Doppelte MQTT-Werte in einer Übersetzung sind nicht erlaubt; die Anwendung sendet dann nichts und meldet
   «Doppelte MQTT-Werte in einer Übersetzung – bitte bereinigen. Es wurde nichts gesendet.»

![Vorlage mit ungespeicherter Änderung und aufgeklappter Übersetzung](bilder/BA-02_dozent_vorlage_bearbeiten.png)

*Abbildung 2: Vorlage im Editor mit ungespeicherter Änderung («● geändert»; Bezeichnung in Zeile 1 geändert) und
aufgeklappter Übersetzung in Zeile 10 mit drei Wertpaaren. Die Schaltflächen «Prüfen», «Speichern» und «Verwerfen»
liegen ausserhalb des Bildausschnitts. Aufnahme vom 28.12.2026 mit Testdaten, Fenster maximiert.*

> **Hinweis:** Wechselt man zu einer anderen Vorlage oder einem Team, während «● geändert» angezeigt wird, fragt die
> Anwendung: «Ungespeicherte Änderungen verwerfen?»

**Gleichzeitige Änderung:** Wurde die Vorlage inzwischen anderweitig gespeichert, erscheint «Diese Vorlage wurde
inzwischen geändert…» mit der Schaltfläche «Neu laden (eigene Änderungen verwerfen)». Nichts wird überschrieben.

### 4.4 Teamkopie bearbeiten

1. Links in «Teamkopien» auf das Team klicken. Der Editor zeigt «TEAMKOPIE» und «Team n – Name».
2. Zuordnungen wie in Kapitel 4.3 ändern («Zeile +», Felder, «Prüfen»).
3. **«Speichern»** klicken.

Infoblock: «Mapping», «Eigene Version», «Geändert», «Zuordnungen», «Herkunft», «Aktuelle Vorlage», «Status».

Schaltflächen: «Zeile +», «Prüfen», «Speichern», «Verwerfen», «Exportieren …», «Importieren …», «Löschen». Beim
Löschen bestätigt die Rückfrage, dass das Team danach kein Mapping hat und die Vorlage unverändert bleibt.

**Vergleich mit Vorlage:** Der aufklappbare Bereich «Vergleich mit Vorlage «…» (Version n)» vergleicht den
**gespeicherten** Stand der Teamkopie mit der aktuellen Vorlage. Er zählt Zuordnungen, die gleich sind, geändert
sind, nur in der Teamkopie oder nur in der Vorlage vorkommen, und eine geänderte Reihenfolge. Die Tabelle markiert
Unterschiede mit `≠` (geändert), `−` und `+`.

![Teamkopie von Team 3 im Editor](bilder/BA-05_dozent_teamkopie.png)

*Abbildung 3: Teamkopie von Team 3 im Editor: Infoblock mit Status «○ ohne Vorlage», Zuordnungen, Schaltflächen und
der zugeklappte Bereich «Vergleich mit Vorlage». Aufnahme vom 28.12.2026 mit Testdaten.*

**Team ohne Teamkopie:** Der Editor zeigt «Team n hat noch keine Teamkopie.» mit den Schaltflächen
«Vorlage zuweisen …» und «Importieren …».

### 4.5 Vorlage an Teams zuweisen

1. Vorlage öffnen und **«Zuweisen an Teams …»** klicken (oder bei einem Team ohne Kopie «Vorlage zuweisen …»).
2. **Schritt 1:** Vorlage und Teams auswählen. Die Liste zeigt den Status jedes Teams. «Vorschau» klicken.
3. **Schritt 2 – Vorschau:** Für jedes Team steht, ob eine Teamkopie neu entsteht oder eine bestehende ersetzt
   wird, und welche Unterschiede verloren gehen.
   - Bei bestehender Teamkopie das Häkchen **«Ersetzen der Teamkopie bestätigen»** setzen.
   - Hat die Teamkopie eigene Änderungen, zusätzlich **«Unterschiede verwerfen (eigene Änderungen gehen verloren)»**
     setzen.
4. **«Zuweisen (n Teams)»** klicken und die Schlussfrage bestätigen.
5. **Schritt 3 – Ergebnis:** pro Team erfolgreich oder fehlgeschlagen. Jedes Team wird einzeln gespeichert; ein
   Fehler bei einem Team macht die anderen nicht rückgängig. «Neue Vorschau für nicht erfolgreiche Teams» wiederholt
   nur die fehlgeschlagenen. «Fertig» schliesst.

Abbrechen vor der Schlussfrage: «Zuweisen abgebrochen – es wurde nichts gespeichert.»

![Vorschau beim Zuweisen an Team 2 und Team 4](bilder/BA-03_dozent_zuweisen_vorschau.png)

*Abbildung 4: Schritt 2 – Vorschau für Team 2 und Team 4. Team 2 hat bereits eine Teamkopie; ohne das Häkchen
«Ersetzen der Teamkopie bestätigen» steht «würde nicht gesendet – Bestätigung fehlt». Team 4 erhält eine neue
Teamkopie. Der Anfang der Vorschau ist nach oben aus dem Bildausschnitt gerollt. Aufnahme vom 28.12.2026 mit
Testdaten.*

### 4.6 Export und Import (JSON-Dateien)

**Export** (Vorlage oder Teamkopie):

1. Im Editor «Exportieren …» klicken.
2. Speicherort im Dateidialog wählen.

Exportiert wird immer der **gespeicherte** Stand. Bei ungespeicherten Änderungen ist der Export gesperrt: «Export
gesperrt: Bitte zuerst speichern oder Änderungen verwerfen.» Die exportierte Teamkopie ist die Datei, die in der
Bridge übernommen wird.

**Import einer Teamkopie:**

1. Team wählen, «Importieren …» klicken, Datei wählen.
2. Die Vorschau zeigt Ziel, Datei, Mapping, Zuordnungen, Team in der Datei und Herkunft.
3. Je nach Fall die Häkchen setzen: Datei gehört zu einem **anderen Team**, bestehende Teamkopie **ersetzen**,
   eigene Änderungen **verwerfen**.
4. Bestätigen.

> **Hinweis:** Nach dem Import hat die Teamkopie keine Verbindung zu einer Vorlage mehr (Status «○ ohne Vorlage»).

![Vorschau beim Import einer Teamkopie in Team 4](bilder/BA-04_dozent_import_vorschau.png)

*Abbildung 5: Vorschau für den Import der Datei `mehrteam_v3_team2.json` in Team 4. Die Datei gehört zu Team 2;
solange das Häkchen «Datei von Team 2 in Team 4 übernehmen» fehlt, ist «Importieren» ausgegraut. Aufnahme vom
28.12.2026 mit Testdaten.*

**Import einer Vorlage** (links «Importieren …»):

| Fall | Verhalten |
|---|---|
| Name noch nicht vorhanden | neue Vorlage |
| Name vorhanden | Ersatz der Vorlage nach Rückfrage; betroffene Teams werden aufgelistet; die Beschreibung bleibt erhalten |
| Name unterscheidet sich nur in Gross-/Kleinschreibung von einer vorhandenen Vorlage | Import gesperrt (kein Umbenennen) |

**Fehlerhafte Importdateien:** Die Datei wird vollständig geprüft, bevor etwas gespeichert wird. Abgelehnt werden
unter anderem:

| Problem | Meldung (Beispiel) |
|---|---|
| grösser als 1 MB | «Datei ist zu gross …» |
| nicht UTF-8 | «Datei ist nicht in UTF-8 gespeichert …» |
| falsche Art | «Die Datei enthält eine Teamkopie, erwartet wird eine Vorlage.» bzw. umgekehrt |
| mehr als 500 Zuordnungen, ungültige Zuordnungen | Fehlerliste wie beim Speichern (Kapitel 4.7) |

Schlägt die Übernahme fehl, ist die Vorschau verbraucht; mit «Datei erneut wählen …» neu beginnen.

### 4.7 Prüfregeln

Die Anwendung prüft beim «Prüfen», beim «Speichern» und beim Import. Fehlerhafte Zeilen werden markiert, die
Meldungszeile nennt die Fehler («n Fehler gefunden: …»). **Gespeichert wird nur ein vollständig fehlerfreies
Mapping.**

| Feld | Regel |
|---|---|
| Name (Vorlage) | Pflicht, höchstens 100 Zeichen, eindeutig |
| Bezeichnung | Pflicht, höchstens 100 Zeichen, innerhalb des Mappings eindeutig (Gross-/Kleinschreibung zählt nicht) |
| Anzahl Zuordnungen | höchstens 500 |
| Gruppenadresse | dreistufig `Haupt/Mittel/Unter`: 0–31 / 0–7 / 0–255, nur Ziffern; `0/0/0` ist nicht erlaubt |
| DPT | nur die Werte der Tabelle unten |
| Richtung | «MQTT → KNX», «KNX → MQTT» oder «bidirektional» |
| MQTT-Topic | nicht leer; kein `/` am Anfang oder Ende; keine leere Ebene (`//`); keine Leerzeichen am Rand einer Ebene; kein `+`, `#`; nicht mit `$` beginnend |
| MQTT-Topic, verboten | `team<n>` am Anfang (wird automatisch ergänzt); erste Ebene `hallenbad`, `simulator` oder `bridge` (reserviert); Ende `/set` oder `/status` (wird automatisch ergänzt) |

**Erlaubte DPT und Standardwerte:**

| DPT | Bedeutung | Standardwerte |
|---|---|---|
| 1.001 | Schalten | `ON`, `OFF` |
| 1.007 | Schritt | `INCREASE`, `DECREASE` |
| 1.008 | Auf/Ab | `UP`, `DOWN` |
| 3.007 | Dimmen relativ | `UP:1` … `UP:7`, `DOWN:1` … `DOWN:7`, `UP`, `DOWN`, `STOP` |
| 5.001 | Prozent | 0–100 |
| 5.003 | Winkel | 0–360 |

**Eindeutigkeit von Topics und Gruppenadressen** (nur aktive Zuordnungen):

| Regel | Erlaubt / verboten |
|---|---|
| Pro Topic höchstens eine Zuordnung «MQTT → KNX» | zweite gleiche → Fehler |
| Pro Topic höchstens eine Zuordnung «KNX → MQTT» | zweite gleiche → Fehler |
| Ein Paar aus «MQTT → KNX» und «KNX → MQTT» auf demselben Topic | erlaubt, wenn beide denselben DPT haben |
| «bidirektional» | belegt das Topic allein |
| Dieselbe Gruppenadresse mehrfach | nur mit demselben DPT |

Inaktive Zuordnungen werden bei diesen Regeln nicht berücksichtigt.

**Übersetzung:**

- Jeder Zielwert muss ein gültiger Standardwert des DPT sein.
- Bei «KNX → MQTT» und «bidirektional» muss die Übersetzung eindeutig umkehrbar sein (zwei MQTT-Werte dürfen nicht auf
  denselben Standardwert zeigen). Bei «MQTT → KNX» ist das erlaubt.
- Ist ein MQTT-Wert selbst ein Standardwert, muss er auf sich selbst zeigen.
- Eine leere Übersetzung ist ein Fehler; dann «keine» lassen.
- Werte, die nicht in der Übersetzung stehen, gelten als Standardwerte.
- Ein Paar auf demselben Topic darf unterschiedliche Übersetzungen haben (kein Fehler). Die Dozenten-Anwendung zeigt
  dazu keinen Hinweis; die Bridge meldet es bei der Übernahme der Mapping-Datei als Hinweis H1.

### 4.8 Teams sind getrennt

- Vorlagen sind gemeinsam; jede Teamkopie ist **unabhängig**. Eine Änderung an Team 2 betrifft Team 3 nie.
- Es gibt **keine automatische Synchronisation**. Wird eine Vorlage geändert und gespeichert, bleiben alle
  Teamkopien unverändert. Sie zeigen danach «▲ neue Vorlagenversion». Der Editor der Vorlage weist darauf hin.
- Um die neue Version zu übernehmen, die Vorlage erneut zuweisen (Kapitel 4.5). Eigene Änderungen der Teamkopie gehen
  dabei verloren; die Vorschau zeigt sie vorher.
- Auch eine gespeicherte Teamkopie wirkt erst in der Bridge, wenn sie exportiert und dort übernommen wurde.

### 4.10 Teams mit eigenem Mapping-Editor (AP13)

Seit AP13 bearbeiten die Teams ihre Konfiguration selbst im [Mapping-Editor](team_editor.md). Für die Lehrperson
gilt (Entscheid E37):

| Punkt | Regel |
|---|---|
| Massgebende Fassung | die Arbeitsdatei des Teams `%LOCALAPPDATA%\Transferarbeit-GA\bridge\team<N>\team_mapping.json` auf dem Team-PC; die Bridge verwendet sie, nachdem das Team sie dort übernommen hat |
| Teamkopie in der Datenbank | bleibt ein **eigener** Stand der Lehrperson; sie wird **nicht** automatisch mit der Datei des Teams abgeglichen |
| Datei an das Team geben | wie bisher «Exportieren …». Das Team öffnet die Datei im Editor; die eigene Arbeitsdatei wird erst nach der Rückfrage «Arbeitsdatei ersetzen» und mit vorheriger Sicherung ersetzt. **Nichts wird unbemerkt überschrieben.** |
| Vorlage an das Team geben | Vorlage exportieren; der Editor öffnet sie nur als Kopie für das Team, die Vorlage bleibt unverändert |
| Datei des Teams ansehen oder importieren | Das Team exportiert im Editor («Exportieren …»). Die Lehrperson importiert mit «Importieren …» (Kapitel 4.6): Vorschau ansehen, bei Bedarf übernehmen. Der Import ändert nur die Datenbank, nie die Datei des Teams |
| Voraussetzung | keine: Teams arbeiten auch ohne Datenbank und ohne Datei der Lehrperson |

### 4.9 Beispiele aus den Testdaten

Die folgenden Zuordnungen stammen aus der Testdatei `config/test/testprofil_original_bridge.json` (Team 3,
Testanlage KNX Virtual). Sie sind **Testmaterial und kein Standard** für Lernende
([config/test/LIESMICH.md](../../config/test/LIESMICH.md)).

| Bezeichnung | Richtung | MQTT-Topic | Gruppenadresse | DPT |
|---|---|---|---|---|
| Büro schalten | MQTT → KNX | `Beleuchtung/Erdgeschoss/Buero/EIN_AUS` | `0/0/1` | 1.001 |
| Büro Status | KNX → MQTT | `Beleuchtung/Erdgeschoss/Buero/EIN_AUS` | `0/0/2` | 1.001 |

Wirkung mit Topic-Basis `B-TGA-23-T-a`:

- **MQTT → KNX:** Eine Nachricht `ON` auf `B-TGA-23-T-a/team3/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/set` schaltet die
  GA `0/0/1` ein.
- **KNX → MQTT:** Ein Telegramm auf der GA `0/0/2` erscheint als `ON` oder `OFF` auf
  `B-TGA-23-T-a/team3/Beleuchtung/Erdgeschoss/Buero/EIN_AUS/status`.

Beide Zeilen haben dasselbe Topic. Das ist erlaubt, weil sie ein Paar aus «MQTT → KNX» und «KNX → MQTT» mit gleichem
DPT bilden (Kapitel 4.7). Eine dritte aktive Zeile «MQTT → KNX» auf diesem Topic wäre ein Fehler.

## 5. Reiter «Simulatoren»

![Reiter «Simulatoren» mit laufenden, startenden und gestoppten Simulatoren](bilder/BA-06_dozent_simulatoren.png)

*Abbildung 6: Reiter «Simulatoren» mit dem Formular «Gemeinsamer MQTT-Broker» (Kapitel 3) und der Tabelle «Teams
und Simulatoren» einschliesslich der Spalte «Aktionen». Team 1 und Team 2 «läuft», Team 3 «startet …», die übrigen
Teams «gestoppt». Aufnahme vom 28.12.2026 mit Testdaten.*

### 5.1 Zweck

- Für jedes Team 1–10 kann die Anwendung **einen** Hallenbad-Simulator starten. Er läuft als eigener Prozess im
  Hintergrund auf dem Dozenten-PC, ohne Fenster.
- Jeder Simulator verbindet sich mit dem gemeinsamen Broker und sendet Messwerte unter
  `<Topic-Basis>/team<n>/hallenbad/…`. Seinen Online-Status sendet er auf `<Topic-Basis>/team<n>/simulator/status`.
- Die Teams sind voneinander unabhängig: Start, Stopp oder Absturz eines Teams betrifft die anderen nicht.

### 5.2 Aufbau

Oben das Formular «Gemeinsamer MQTT-Broker» (Kapitel 3), darunter «Teams und Simulatoren» mit der Schaltfläche
**«Alle stoppen»** und der Tabelle. Die Tabelle wird im Sekundentakt aktualisiert, solange der Reiter sichtbar ist.

| Spalte | Inhalt |
|---|---|
| Team | Teamnummer und Teamname |
| Aktiv | `ja` / `nein` |
| Zustand | Prozesszustand (Tabelle unten) |
| Laufzeit | seit dem letzten Start, `hh:mm:ss` |
| Neustarts | automatische Neustartversuche, z. B. `0/3`; während einer Wartezeit `1/3 (in 5 s)` |
| Verwendeter Broker | `Adresse:Port · Topic-Basis`, mit dem der Simulator gestartet wurde |
| Meldung | letzte Meldung und Hinweise |
| Aktionen | «Start», «Stopp» bzw. «Quittieren», «Neu starten», «Bearbeiten» |

**Zustände:**

| Anzeige | Bedeutung |
|---|---|
| gestoppt | kein Prozess |
| startet … | Prozess gestartet, Verbindungsaufbau läuft |
| läuft | Prozess läuft seit mindestens 20 Sekunden |
| wird gestoppt … | Stopp gesendet, Prozess endet |
| Neustart geplant | Prozess unerwartet beendet; automatischer Neustart nach Wartezeit |
| Fehler | Prozess beendet und kein automatischer Neustart mehr; «Quittieren» setzt auf «gestoppt» |

> **Wichtig:** Der Zustand ist der **Prozesszustand** auf dem Dozenten-PC. «läuft» heisst: Das Programm läuft. Ob
> der Simulator gerade mit dem Broker verbunden ist, zeigt die Tabelle nicht. Das zeigt der Online-Status im
> MQTT-Monitor (Art «Online-Status», Topic `…/team<n>/simulator/status`, Payload `online` oder `offline`).

### 5.3 Bedienung

**Team bearbeiten:**

1. In der Zeile des Teams «Bearbeiten» klicken.
2. Im Formular «Team n bearbeiten» ausfüllen:
   - **Teamname** (Pflicht, höchstens 40 Zeichen);
   - **Aktiv** («inaktive Teams können nicht gestartet werden»);
   - **Zufallsstartwert** (leer = zufällig; sonst ganze Zahl);
   - **Startwerte** der Simulation (leer = Standardwert; der erlaubte Bereich steht beim Feld).
3. «Speichern». Änderungen gelten beim nächsten Start des Simulators. «Abbrechen» schliesst ohne Speichern.

**Starten:**

1. «Start» klicken. Meldung «Team n: Start angefordert.»
2. Der Zustand wechselt auf «startet …» und nach etwa 20 Sekunden auf «läuft».

   > **Bekanntes Verhalten (OA-3):** «startet …» bleibt etwa 20 Sekunden stehen, auch wenn der Simulator schon
   > verbunden ist und Messwerte sendet (im MQTT-Monitor sichtbar). Die Anzeige richtet sich nach der Laufzeit des
   > Prozesses, nicht nach der Online-Meldung. Das ist kein Fehler. Es wird nicht geändert (Entscheid des
   > Auftraggebers vom 09.12.2026); siehe [Bekannte Einschränkungen](einschraenkungen.md).

«Start» ist nur aktiv, wenn alle drei Bedingungen erfüllt sind:

| Bedingung | Sonst |
|---|---|
| gültiger Broker gespeichert | «Start» gesperrt |
| Team aktiv | «Start» gesperrt; ein Start wird abgelehnt: «Team n ist inaktiv – der Simulator wird nicht gestartet.» |
| Simulator läuft noch nicht | «Start» gesperrt. Es gibt nie zwei Simulatoren für dasselbe Team («Simulator für Team n läuft bereits.») |

**Stoppen:** «Stopp» klicken. Der Simulator erhält einen geordneten Stoppbefehl, meldet sich beim Broker mit
`offline` ab und endet. Reagiert er nicht innerhalb von 12 Sekunden, beendet ihn die Anwendung zwangsweise.

**Alle stoppen:** sendet allen laufenden Simulatoren den Stopp.

**Neu starten:** Stoppt einen laufenden Simulator und startet ihn sofort mit der **aktuell gespeicherten**
Konfiguration (Broker, Topic-Basis, Startwerte). Nötig, wenn die Meldung «Läuft noch mit älterer Konfiguration
(…) – «Neu starten», um sie zu übernehmen.» erscheint. In der Wartezeit eines automatischen Neustarts startet
«Neu starten» sofort.

**Quittieren:** Im Zustand «Fehler» heisst die Schaltfläche «Stopp» «Quittieren». Sie setzt das Team auf «gestoppt»;
danach kann es wieder gestartet werden.

### 5.4 Prozessverwaltung

| Thema | Verhalten |
|---|---|
| Start | Die Anwendung startet das Simulatorprogramm mit Teamnummer, Broker, Topic-Basis, Startwerten und Zufallsstartwert. |
| Eine Instanz pro Team | Ein zweiter Start desselben Teams wird abgelehnt. |
| Unerwartetes Ende | Endet ein Simulator ohne Stoppbefehl (auch ohne Fehlercode), gilt das als unerwartet. |
| Automatischer Neustart | höchstens 3 Versuche, Wartezeit 5, 15 und 30 Sekunden (je Team um 0,5 s × (Team − 1) versetzt). Läuft der Simulator danach 120 Sekunden stabil, beginnt die Zählung neu. |
| Kein Neustart | bei ungültiger Konfiguration sofort «Fehler»; nach 3 erfolglosen Versuchen «Fehler» mit Hinweis «Manuell neu starten». |
| Geordneter Stopp | Stoppbefehl, 12 s warten, dann zwangsweise beenden (nach weiteren 3 s endgültig). |
| Anwendung schliessen | Alle laufenden Simulatoren werden geordnet gestoppt, bevor die Anwendung endet. |
| Absturz der Anwendung | Die Simulatoren sind an ein **Windows Job Object** gebunden: Endet die Anwendung unerwartet (z. B. Absturz, Task-Manager), beendet Windows alle ihre Simulatoren automatisch. Es bleiben keine verwaisten Simulatoren zurück. |
| Ohne Absicherung | Gelingt die Bindung an das Job Object nicht, läuft der Simulator trotzdem; die Meldung zeigt «Ohne Absicherung (Job Object).» Nach einem Absturz der Anwendung muss er dann von Hand beendet werden (Kapitel 8). |
| Protokoll | Starts, Stopps und Fehler stehen in `%LOCALAPPDATA%\Transferarbeit-GA\dozent\dozent.log`. |

**Prozessstatus und MQTT-Online-Status unterscheiden:**

| | Prozesszustand (Reiter «Simulatoren») | Online-Status (Reiter «MQTT-Monitor») |
|---|---|---|
| Quelle | Prozessverwaltung der Anwendung | Nachricht des Simulators an den Broker |
| Aussage | Programm läuft / läuft nicht | Simulator mit dem Broker verbunden (`online`) oder abgemeldet bzw. Verbindung verloren (`offline`) |
| Beispiel | «läuft» bei kurz unterbrochener Netzverbindung | gleichzeitig `offline` möglich, bis die Verbindung wieder steht |

## 6. Reiter «MQTT-Monitor»

### 6.1 Zweck

Der Monitor zeigt alle MQTT-Nachrichten der eingestellten Topic-Basis an, für alle Teams: Messwerte und Zustände der
Simulatoren, Online-Status von Simulator und Bridge, `…/set`- und `…/status`-Topics der Bridges.

Er **beobachtet nur**: Er sendet keine Nachrichten, keine Befehle und keinen Online-Status. Nachrichten werden nur im
Arbeitsspeicher gehalten (höchstens 2000), nie in eine Datei geschrieben und beim Beenden verworfen.

### 6.2 Anzeige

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

![MQTT-Monitor mit angehaltener Anzeige](bilder/BA-07_dozent_mqtt_monitor.png)

*Abbildung 7: MQTT-Monitor mit Statusblock «verbunden seit …» und angehaltener Anzeige («Anzeige angehalten – 17 neue
Nachricht(en) warten.»); die Tabelle zeigt Nachrichten der Simulatoren von Team 1 bis 3. Aufnahme vom 28.12.2026
mit Testdaten.*

### 6.3 Bedienung

- **Start:** Der Monitor verbindet sich beim Öffnen der Anwendung automatisch, sobald ein gültiger Broker gespeichert
  ist. Ohne Broker zeigt er «aus».
- **Broker oder Topic-Basis ändern** (Reiter «Simulatoren», «Speichern»): Der Monitor trennt sofort, leert die Anzeige
  und verbindet sich mit den neuen Angaben. Unveränderte Angaben speichern ändert nichts.
- **Pause / Fortsetzen:** «Pause» hält nur die Anzeige an. Der Monitor empfängt weiter; der Hinweis zeigt, wie viele
  Nachrichten warten. «Fortsetzen» zeigt sie nach. Wartet die Anzeige länger als der Puffer reicht (2000), erscheint
  ein Hinweis mit der Zahl der nicht angezeigten Nachrichten.
- Die Anzeige wird nur aktualisiert, solange der Reiter sichtbar ist (im Sekundentakt). Beim Zurückwechseln werden die
  inzwischen eingetroffenen Nachrichten nachgeladen.

### 6.4 Grenzen

- Kommen dauerhaft mehr als etwa 500 Nachrichten pro Sekunde an, kann die Anzeige nicht mithalten; die ältesten
  Nachrichten werden überschrieben und als «nicht angezeigt» gezählt.
- Keine Filter, keine Suche, kein Export.
- Zwei Dozenten-Anwendungen mit derselben Topic-Basis auf verschiedenen Rechnern erhalten dieselbe Client-ID und
  trennen sich gegenseitig.

## 7. Reiter «Zustände»

### 7.1 Zweck

Der Reiter zeigt für ein gewähltes Team, welche Zustände die KNX-Aktoren über die Bridge melden, z. B. ob das Licht
«Büro» ein- oder ausgeschaltet ist, und ob die Bridge des Teams online ist. Grundlage sind die Meldungen der Bridge
auf `<Topic-Basis>/team<n>/<Mapping-Topic>/status` und `<Topic-Basis>/team<n>/bridge/status` (Kapitel 2.4).

Der Reiter **zeigt nur an**: Er schaltet nichts und sendet nichts. Er nutzt dieselbe MQTT-Verbindung wie der
MQTT-Monitor (Kapitel 6). Die Zustände liegen nur im Arbeitsspeicher (höchstens 500 Topics je Team) und gehen beim
Beenden verloren.

### 7.2 Aufbau

**Teamauswahl** (rechts oben): Team 1 bis Team 10, beim Start Team 1. Jeder Eintrag zeigt den Bridge-Status des
Teams, z. B. «Team 3 · Bridge online». «· Hinweise» bedeutet, dass beim Team leere, verworfene oder entfernte
Meldungen gezählt wurden. Die Auswahl gilt bis zum Schliessen der Anwendung.

**Kopfbereich** für das gewählte Team:

| Angabe | Bedeutung |
|---|---|
| Bridge | `● online`, `○ offline` oder `○ unbekannt – noch keine Meldung der Bridge`, dazu Quelle und Empfangszeit der letzten Meldung |
| Team-Mapping | Name und Version der Teamkopie (Reiter «Mappings»), `kein Team-Mapping` oder eine Fehlermeldung |
| Monitor | Zustand der MQTT-Verbindung und Topic-Basis (wie Kapitel 6.2) |
| Hinweise | z. B. «Keine Verbindung zum Broker – die Anzeige ist nicht aktuell.» oder «1 leere Meldung(en) empfangen – betroffene Werte entfernt («kein Wert»).» |

**Tabelle der Zuordnungen:** eine Zeile je meldender Zuordnung des Team-Mappings (Richtung «KNX → MQTT» oder
«bidirektional»; Zuordnungen «MQTT → KNX» melden nichts und erscheinen nicht).

| Spalte | Inhalt |
|---|---|
| Bezeichnung | aus dem Team-Mapping (Tooltip: relatives Topic) |
| Gruppenadresse, DPT | aus dem Team-Mapping |
| Wert | letzter gemeldeter Wert, z. B. `ON`; `–`, solange keiner vorliegt |
| Empfangen | Uhrzeit des Empfangs in der Dozenten-Anwendung (Tooltip: vollständiger Zeitstempel) |
| Quelle | `live` (während die Anwendung verbunden war gemeldet) oder `gespeicherte Meldung` (vom Broker beim Verbinden ausgeliefert; ursprünglicher Zeitpunkt unbekannt) |
| Hinweis | `kein Wert`, Kennzeichnung nach Kapitel 7.3, `inaktiv` bei einer inaktiven Zuordnung |

![Reiter «Zustände» für Team 1 mit bestätigtem Wert](bilder/BA-08_dozent_zustaende.png)

*Abbildung 8: Reiter «Zustände» für Team 1 mit Bridge «● online»; «Büro Status» (`0/0/2`) zeigt `ON` mit Quelle
`live`, die Spalte «Hinweis» ist leer. Aufnahme vom 28.12.2026 mit Testdaten und KNX Virtual, Fenster maximiert.*

**«Nicht im Team-Mapping»** (nur sichtbar, wenn vorhanden): `…/status`-Topics, die das Team meldet, die aber zu
keiner meldenden Zuordnung des Team-Mappings passen. Spalte «Grund»:

| Grund | Bedeutung |
|---|---|
| kein Team-Mapping | das Team hat keine Teamkopie |
| nicht im Team-Mapping | das Topic fehlt in der Teamkopie |
| nur sendende Zuordnung (MQTT → KNX) | die Zuordnung meldet laut Team-Mapping nicht |
| Team-Mapping nicht lesbar | die Teamkopie konnte nicht gelesen werden |

Häufigste Ursache: Die Bridge arbeitet mit einem anderen Mapping als die Teamkopie in der Datenbank (Kapitel 2.2,
Hinweis «Wichtig»).

### 7.3 Ist ein Wert aktuell? (bestätigt, nicht bestätigt, veraltet)

Ein Wert gilt nur dann als **bestätigt** (Spalte «Hinweis» leer), wenn er live gemeldet wurde, nachdem die Bridge
zuletzt «online» gemeldet hat, die Bridge online ist und die Anwendung mit dem Broker verbunden ist. Sonst steht in
der Spalte «Hinweis» genau einer der folgenden Texte; die Zeile ist zusätzlich grau dargestellt:

| Hinweis | Bedeutung | Typische Situation |
|---|---|---|
| keine Verbindung zum Broker – letzter bekannter Wert | die Anwendung ist getrennt; der Wert ist der zuletzt empfangene | Broker oder Netz unterbrochen |
| veraltet – Bridge nicht online | die Bridge meldet `offline` oder hat sich noch nicht gemeldet | Bridge beendet oder nicht gestartet |
| seit Bridge-Start nicht bestätigt | der Wert ist eine gespeicherte Meldung oder stammt aus der Zeit vor dem letzten Start der Bridge | Anwendung oder Bridge neu gestartet |

Ein Wert wird wieder bestätigt, sobald die Bridge ihn erneut live meldet, d. h. bei der nächsten Schaltung des
Aktors. Es gibt keine Alterung nach Zeit: Ein bestätigter Wert bleibt bestätigt, solange keine der drei Situationen
eintritt.

### 7.4 Bedienung und Verhalten

- **Team wählen:** in der Teamauswahl. Die Anzeige wechselt sofort; die anderen Teams werden im Hintergrund weiter
  erfasst.
- Die Anzeige wird im Sekundentakt aktualisiert, solange der Reiter sichtbar ist.
- **Nach dem Start oder einer Wiederverbindung** beginnt die Anzeige leer und füllt sich mit den Meldungen, die der
  Broker gespeichert hat (Quelle «gespeicherte Meldung») und mit neuen Live-Meldungen. Ein Broker ohne Speicherung
  liefert nach seinem Neustart keine gespeicherten Meldungen; die Werte erscheinen dann erst bei der nächsten
  Meldung.
- **Leere Meldung** auf einem `…/status`-Topic (z. B. beim Löschen einer gespeicherten Meldung): Der Wert wird
  entfernt («kein Wert») und als Hinweis gezählt.
- **Broker oder Topic-Basis geändert** (Reiter «Simulatoren»): Die Anzeige wird geleert und mit den neuen Angaben
  neu aufgebaut.
- **Team-Mapping geändert** (Reiter «Mappings»): Die Tabelle verwendet beim nächsten Aktualisieren die neue
  Teamkopie.

### 7.5 Grenzen

- Die Bridge fragt die Zustände beim Start nicht ab. Wurde ein Aktor geschaltet, während die Bridge nicht lief,
  bleibt der alte Wert «seit Bridge-Start nicht bestätigt», bis der Aktor das nächste Mal meldet.
- Höchstens 500 Topics je Team. Die Zuordnungen des Team-Mappings haben immer Platz; weitere unbekannte Topics
  werden verworfen und als Hinweis gezählt (ebenso unbekannte Topics mit mehr als 500 Zeichen).
- Keine Speicherung, kein Verlauf, keine Diagramme, kein Schalten.
- Die Anzeige hängt am MQTT-Monitor: Ist kein gültiger Broker gespeichert, zeigt der Reiter keine Zustände.

## 7a. Statusanzeige (zweites Fenster, AP14)

### 7a.1 Zweck

Die Statusanzeige zeigt alle Teams auf einen Blick, zum Beispiel auf einem zweiten Bildschirm oder einem Beamer:
Messwerte des Hallenbad-Simulators als Zahl mit Balken, Pumpe, Filter, Ventilator, Heizung und Regen als
Leuchtanzeige (LED), die Meldung des Simulators und die KNX-Rückmeldungen über die Bridge.

**Sie ist eine reine Anzeige.** Es gibt keine Knöpfe zum Schalten; das Fenster sendet nichts an den Broker. Es
verwendet dieselbe MQTT-Verbindung wie die Dozenten-Anwendung (Kapitel 6) und keine eigene.

### 7a.2 Öffnen und Schliessen

| Aktion | Wirkung |
|---|---|
| Knopf **«Statusanzeige öffnen»** in der Kopfzeile | öffnet das Fenster «Statusanzeige – Transferarbeit Gebäudeautomation» |
| Knopf erneut drücken | es entsteht kein zweites Fenster; die Meldungszeile zeigt «Die Statusanzeige ist bereits geöffnet und wurde hervorgeholt.» |
| Statusfenster schliessen (Kreuz) | nur das Statusfenster schliesst; die Dozenten-Anwendung läuft weiter und kann es wieder öffnen |
| Dozenten-Anwendung schliessen | das Statusfenster schliesst automatisch mit |

Das Fenster lässt sich frei verschieben und auf einen anderen Bildschirm ziehen.

### 7a.3 Welche Teams erscheinen

| Team | Anzeige |
|---|---|
| im Reiter «Simulatoren» aktiv | immer, auch ohne Daten («Keine Simulatordaten empfangen») |
| nicht aktiv, aber es kommen Daten an | mit dem Hinweis «nicht konfiguriert – Daten empfangen» |
| nicht aktiv und ohne Daten | nicht angezeigt |

Bei 1–2 Teams sind die Kacheln vollständig, bei 3–4 Teams zeigen sie höchstens sechs Bridge-Zeilen, ab 5 Teams sind
sie kompakt (Hauptmesswerte, LEDs und eine Zusammenfassung der Bridge-Werte). Bei 10 Teams ist ein Bildlauf nötig
(auf dem Testrechner waren bei 1600 × 900 Pixeln 4 von 10 Kacheln vollständig sichtbar).

**Detailansicht:** Ein Klick auf eine Kachel (oder Tabulator und Eingabetaste) zeigt das Team vollständig mit allen
Messwerten, Gruppenadressen, DPT und den Topics, die nicht im Team-Mapping stehen. «Zurück zur Übersicht» oder die
Taste Esc führt zurück.

### 7a.4 Was die Anzeige bedeutet

| Element | Bedeutung |
|---|---|
| **Meldung des Simulators** | der Alarmtext des Simulators, wörtlich; Störung rot, Grenzwert orange, Hinweis gelb |
| **Einstufung durch die Anzeige** | eigene Prüfung der Anzeige, **keine Meldung des Simulators**: CO₂ über 1000 ppm oder pH unter 6,8 bzw. über 7,8. Sie erscheint nur, wenn der Simulator denselben Grenzwert nicht schon selbst meldet (er meldet immer nur einen Text) |
| Rahmen der Kachel und Zeile oben | Störung, Grenzwert oder Hinweis eines Teams; die Zeile oben fasst alle Teams zusammen |
| Balken | Lage des Werts im Bereich, den der Simulator vorgibt; ausserhalb: «ausserhalb Skala». Aussentemperatur und Wind haben keinen Balken (keine Begrenzung im Simulator). Senkrechter Strich bei CO₂: 1000 ppm; grüner Rahmen bei pH: 6,8 bis 7,8 |
| Einheiten | nur, wo sie belegt sind: ppm (CO₂), % (Filter-Lebensdauer und DPT 5.001). DPT 5.003 heisst «Winkel» ohne Gradzeichen |
| LED | gefüllter Kreis = EIN/OK, Ring = AUS, Dreieck = Störung, Raute = unbekannter Text (in «»), gestrichelt = kein Wert. Die Form gilt immer zusätzlich zur Farbe |
| **veraltet** | seit mehr als 15 Sekunden kein neuer Wert (der Simulator sendet alle 5 Sekunden); grau und kursiv |
| **vor Unterbruch** | Wert stammt aus der Zeit vor einem Verbindungsunterbruch; wird nach dem nächsten Wert wieder aktuell |
| **gespeicherte Meldung** | vom Broker gespeicherter Wert (retained), noch keine neue Meldung |
| Band «Keine Verbindung zum Broker …» | die MQTT-Verbindung der Dozenten-Anwendung ist unterbrochen; alle Werte sind nicht aktuell |
| **Bridge (MQTT-Verbindung)** | Online-Status der Bridge **am Broker**. Ob die Bridge mit KNX verbunden ist, wird nicht über MQTT gemeldet und ist hier nicht sichtbar |
| KNX-Rückmeldungen über die Bridge | meldende Zuordnungen des Team-Mappings **in der Dozenten-Anwendung** mit ihrer Bezeichnung; «✓ bestätigt», «nicht bestätigt» und «Bridge offline» wie im Reiter «Zustände» (Kapitel 7.3) |

Die aufklappbare «Legende und Hinweise» am unteren Fensterrand fasst diese Regeln zusammen.

### 7a.5 Grenzen

- Nur Anzeige: kein Schalten, kein Quittieren, keine Speicherung, kein Verlauf.
- Ist kein gültiger Broker gespeichert, zeigt das Fenster keine Werte (wie Kapitel 6 und 7).
- Die Bezeichnungen der Bridge-Werte stammen aus der Teamkopie der Dozenten-Anwendung. Seit AP13 ist die Datei des
  Teams massgebend (E37); weicht sie ab, zeigt die Anzeige die Topics der Bridge unter «nicht im Team-Mapping».
- Keine Animation (Entscheid vom 31.12.2026 nach der Lastmessung).
- Bildschirmleser lesen den Inhalt der Kacheln nicht vor (Befund AP14, siehe [einschraenkungen.md](einschraenkungen.md)
  Kapitel 9).

## 8. Fehlerbehebung

### 8.0 Start der Anwendung

| Problem | Ursache | Massnahme |
|---|---|---|
| «Die Dozenten-Anwendung läuft bereits. …» | Es ist schon ein Fenster offen | Das offene Fenster verwenden. Eine liegengebliebene Datei `dozent.lock` ist nie die Ursache |
| Es öffnet sich kein Fenster | Möglicherweise fehlt die Microsoft Edge WebView2 Runtime (nicht geprüft, IV-7) | WebView2 installieren; `dozent.log` lesen ([installation.md](installation.md), Kapitel 2) |
| «Datenbank hat Schema-Version …, erwartet …» | Die Datenbank stammt von einer neueren Programmversion | Neue Programmversion verwenden oder eine ältere Sicherung zurückspielen ([installation.md](installation.md), Kapitel 6.2) |
| «Die Datenbankdatei kann nicht geöffnet werden …» | Datei beschädigt, gesperrt oder keine Datenbank | Sicherung zurückspielen ([installation.md](installation.md), Kapitel 5.3) |
| Umlaute in einer umgeleiteten Ausgabe falsch | Windows-Codepage | vor dem Start `$env:PYTHONIOENCODING = "utf-8"` setzen |

### 8.1 Simulatoren

| Problem | Erkennbar an | Massnahme |
|---|---|---|
| Broker nicht erreichbar | Zustand «startet …», dann «Neustart geplant» mit «Keine Verbindung zum MQTT-Broker …»; nach 3 Versuchen «Fehler»: «Nach 3 Versuchen keine Verbindung zum MQTT-Broker … Broker-Einstellungen prüfen und manuell neu starten.» Der MQTT-Monitor zeigt ebenfalls einen Verbindungsfehler. | Broker-Adresse und Port prüfen (Kapitel 3); prüfen, ob der Broker-Dienst läuft und das Netz ihn erreicht; dann «Quittieren» und «Start». |
| Simulator startet nicht, «Start» gesperrt | – | Prüfen: Broker gültig gespeichert? Team «Aktiv: ja»? Läuft das Team schon? |
| Team inaktiv | Spalte «Aktiv» = `nein`, «Start» gesperrt | «Bearbeiten», Häkchen «Aktiv» setzen, «Speichern». |
| Ungültige Konfiguration | «Fehler» mit «Ungültige Simulator-Konfiguration: …» | Teamdaten («Bearbeiten») korrigieren, «Quittieren», «Start». |
| Unerwartetes Prozessende | «Neustart geplant» mit «Simulator unerwartet beendet (Exit-Code …)» oder «Simulator hat sich ohne Stoppbefehl beendet.» | Abwarten (automatischer Neustart). Bei «Fehler»: Meldung und `dozent.log` lesen, «Quittieren», «Start». |
| Zustand bleibt bei «startet …» | Die ersten bis zu 20 Sekunden sind normal. Ohne Verbindung zum Broker gibt der Simulator nach etwa 15 Sekunden auf; danach folgt «Neustart geplant». | Abwarten; dann wie «Broker nicht erreichbar». |
| MQTT-Verbindung unterbrochen | Zustand bleibt «läuft»; im MQTT-Monitor fehlen neue Messwerte, eventuell `offline` auf `…/simulator/status` | Der Simulator verbindet sich selbständig neu (Abstand 1–30 s). Bleibt er getrennt: Broker und Netz prüfen, «Neu starten». |
| «Läuft noch mit älterer Konfiguration» | Hinweis in der Meldung | «Neu starten». |
| «Ohne Absicherung (Job Object).» | Hinweis in der Meldung | Simulator funktioniert. Nach einem Absturz der Anwendung im Task-Manager prüfen, ob noch Python-Prozesse eines Simulators laufen, und sie beenden. |
| Mehrere Instanzen | – | Pro Team verhindert die Anwendung eine zweite Instanz. Eine zweite Dozenten-Anwendung lässt sich nicht starten. |
| Verwaiste Prozesse | Simulatordaten im MQTT-Monitor, obwohl die Tabelle «gestoppt» zeigt | Nur möglich ohne Job-Object-Absicherung oder wenn ein Simulator ausserhalb der Anwendung gestartet wurde. Im Task-Manager beenden. |

### 8.2 Mappings

| Problem | Massnahme |
|---|---|
| «Speichern» meldet Fehler | Markierte Zeilen und die Fehlerliste lesen, korrigieren, «Prüfen», dann «Speichern» (Kapitel 4.7). |
| Topic abgelehnt | Topic **ohne** Topic-Basis, `team<n>`, `/set` oder `/status` eintragen; nicht mit `hallenbad`, `simulator` oder `bridge` beginnen. |
| Doppeltes Topic | Kapitel 4.7, Eindeutigkeit: höchstens ein Paar «MQTT → KNX» / «KNX → MQTT» mit gleichem DPT. |
| Export gesperrt | Zuerst «Speichern» oder «Verwerfen». |
| Vorlage lässt sich nicht löschen | Sie wird noch von Teams verwendet; deren Teamkopien zuerst löschen oder durch Import ersetzen. |
| Teamkopie zeigt «▲ neue Vorlagenversion» | Kein Fehler. Bei Bedarf Vorlage erneut zuweisen (Kapitel 4.5). |
| Import abgelehnt | Meldung lesen (Kapitel 4.6): Grösse, Zeichensatz, Art der Datei, Inhalt. |
| Bridge verhält sich nicht wie das Mapping | Teamkopie gespeichert? Exportiert? In der Bridge übernommen ([bridge.md](bridge.md))? |

### 8.3 Zustände

| Problem | Massnahme |
|---|---|
| Alle Teams «Bridge unbekannt» | Läuft der MQTT-Monitor («verbunden»)? Ist die Bridge gestartet und mit demselben Broker und derselben Topic-Basis eingerichtet ([bridge.md](bridge.md))? |
| Zuordnung zeigt dauerhaft «kein Wert» | Aktor in der Anlage schalten; die Bridge meldet nur Änderungen. Stimmt das Mapping der Bridge mit der Teamkopie überein? |
| Werte stehen unter «Nicht im Team-Mapping» | Mapping der Bridge und Teamkopie vergleichen; Teamkopie exportieren und in der Bridge übernehmen (Kapitel 4.6). |
| Wert «seit Bridge-Start nicht bestätigt» | Kein Fehler. Der Wert wird bei der nächsten Meldung des Aktors bestätigt. |
| Hinweis «… Meldung(en) unbekannter Topics verworfen» | Das Team meldet mehr unbekannte Topics, als Platz haben. Mapping der Bridge prüfen. |

## 9. Sicherung, Update und Grenzen

- **Sichern:** vor jedem Update und am Ende eines Kurses. Anwendung schliessen, dann den Ordner
  `%LOCALAPPDATA%\Transferarbeit-GA` kopieren; Befehle in [installation.md](installation.md), Kapitel 5.2.
- **Wiederherstellen und Update:** [installation.md](installation.md), Kapitel 5.3 und 6.
- **Einzelne Mappings sichern:** als JSON exportieren (Kapitel 4.6).
- **Grenzen der Lösung:** [einschraenkungen.md](einschraenkungen.md). Die Anzeige bei 100, 125 und 150 %
  Windows-Skalierung ist am 28.12.2026 geprüft (S4); die Befunde stehen dort in Kapitel 4.

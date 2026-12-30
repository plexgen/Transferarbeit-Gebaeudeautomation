# Installation, Start, Update und Wiederherstellung

| | |
|---|---|
| **Stand** | 30.12.2026: Ergebnisse des Zweitrechner-Tests eingearbeitet (4.5, IV-5, IV-6, IV-8) und Kapitel 1, 2 und 8 daran angeglichen (E1, KNX Virtual); Überschriften 4.5 und 4.6 präzisiert und 4.6 um den Zweitrechner-Einsatz von `editor.exe` ergänzt (F-14); zuvor 29.12.2026: Mapping-Editor der Teams (AP13, 4.6) ergänzt; EXE-Programme (AP10, 4.5) ergänzt; Ergebnisse vom 28.12.2026 (S4, IV-6, IV-9) und Klon von GitHub (IV-2, nur dieser PC) eingearbeitet; zuvor 11.12.2026: Installationsprüfung AP12-1b (09.12.2026) und Ablaufprüfung IV-9 (11.12.2026) |
| **Status** | inhaltlich vollständig; mit AP12 **abgenommen** am 29.12.2026. Schritte mit **[zu verifizieren]** sind nicht geprüft; Übersicht in Kapitel 9 |
| **Zielgruppe** | Lehrperson, die Dozenten-PC und Team-PCs einrichtet |
| **Weiterführend** | [Bedienung Dozenten-Anwendung](dozent.md), [Bedienung Bridge](bridge.md), [Mapping-Editor der Teams](team_editor.md), [Bekannte Einschränkungen](einschraenkungen.md), [Testmaterial](../../config/test/LIESMICH.md), [Tests](../../tests/LIESMICH.md) |

Kennzeichnung der Schritte:
- **[geprüft]:** im Projekt nachgewiesen, mit Quelle. «AP12-1b» bedeutet: am 09.12.2026 in einer neuen
  virtuellen Umgebung ausserhalb von OneDrive durchgespielt (Protokoll
  [AP12_dokumentation.md](../arbeitspakete/AP12_dokumentation.md)).
- **[geprüft, Dateiebene]:** mit Kopien in einem Testordner durchgespielt, ohne die Fenster der Anwendungen zu öffnen.
- **[zu verifizieren]:** plausibel und aus Unterlagen abgeleitet, aber nicht durchgespielt.

---

## 1. Überblick: Was läuft wo?

| Rechner | Komponenten | Hinweis |
|---|---|---|
| **Dozenten-PC** | Dozenten-Anwendung (Mappings, Simulatoren, MQTT-Monitor, Zustände), Hallenbad-Simulatoren der Teams; optional der MQTT-Broker | Die Simulatoren startet die Dozenten-Anwendung selbst |
| **MQTT-Broker** | z. B. Mosquitto im Schulnetz oder auf dem Dozenten-PC | ein gemeinsamer Broker für alle Teams |
| **Team-PC** (je Team) | KNX-MQTT-Bridge (Oberfläche oder Konsole), Mapping-Editor (AP13), KNX Virtual mit dem ETS-Projekt | Zielarchitektur E1: ein KNX Virtual je Team-PC |

**Wichtig:**
- **Ein KNX Virtual je Team.** Zwei Bridges mit je einem Tunnel auf demselben KNX Virtual funktionieren nicht
  zuverlässig (Einschränkung G1, [AP7.7](../arbeitspakete/AP7_7_mehrteambetrieb.md)).
- Der Betrieb mit mehreren PCs ist **nicht nachgewiesen** (E1, Annahme; Entscheid des Auftraggebers vom 30.12.2026). Geprüft ist der Betrieb aller
  Komponenten auf **einem** PC ([AP9](../arbeitspakete/AP9_gesamttest.md), Kapitel 9) und im Zweitrechner-Test vom
  30.12.2026 ein separater Rechner für **ein** Team ([AP13](../arbeitspakete/AP13_team_mapping_editor.md) 6e); mehrere
  Team-PCs bzw. Mehrteam-Betrieb nicht (IV-8 in Kapitel 9).

## 2. Systemvoraussetzungen und Softwareversionen

| Bestandteil | Version im Projekt geprüft | Pflicht | Nachweis |
|---|---|---|---|
| Windows | Windows 11 Home (Testrechner) | ja | [geprüft] Testrechner; Windows 10 [zu verifizieren] |
| Python | **3.14.10** (64 Bit); Projektvorgabe 3.14.4 aus AP0.1 | ja | [geprüft] AP7.4–AP9 |
| Tcl/Tk (Teil von Python) | 9.0 | für die Bridge-Oberfläche | [geprüft] AP7.5 (Tk/Tcl 9.0.4) |
| paho-mqtt (direkt) | **genau 2.2.0** | ja | [geprüft] `requirements.txt`, AP1.4 |
| xknx (direkt) | **genau 3.20.0** | ja (Bridge) | [geprüft] Eine andere Version startet die KNX-Kommunikation nicht (E35, Exit-Code 3) |
| pywebview (direkt) | **genau 6.2.1**; weitere Pakete kommen automatisch dazu (Kapitel 3.4) | ja (Dozenten-Anwendung) | [geprüft] AP1.1, AP1.4 |
| Microsoft Edge WebView2 Runtime | 157.0 (AP1.1), 158.0 (Stand 09.12.2026) | ja (Dozenten-Anwendung) | [geprüft] auf dem Testrechner vorhanden; ohne WebView2 startet die Oberfläche nicht (AP1.1). Unter Windows 11 in der Regel vorinstalliert [zu verifizieren] |
| Eclipse Mosquitto | 2.1.4 | ein erreichbarer MQTT-Broker ist Pflicht | [geprüft] AP5.2, AP7.4f-5, AP7.7, AP9 (lokal, `127.0.0.1`) |
| KNX Virtual | 2.6.1.0 auf dem Testrechner (ermittelt am 28.12.2026, IV-6) | für KNX-Betrieb | [geprüft] Betrieb in AP7.5e5–AP9 und am 28.12.2026; Version [geprüft]; Laden des Testprojekts erfolgt laut Angabe des Auftraggebers (Zweitrechner-Test 30.12.2026, IV-6); Installation [zu verifizieren] |
| ETS6 | 6.4.1 auf dem Testrechner installiert (11.12.2026) | nur zum Einlesen des Testprojekts in KNX Virtual | [zu verifizieren] |
| ETS-Testprojekt | `config/test/KNX Virtual Schalter.knxproj`, SHA-256 `f24b546c…c1b4b2` | für die Testanlage | [geprüft] [config/test/LIESMICH.md](../../config/test/LIESMICH.md) |
| PyInstaller | 6.22.3 | nein (nur zum Bauen der EXE-Programme, AP10, 4.5) | `requirements-dev.txt`; für den Betrieb nicht installieren |

**Netzwerk und Ports:**

| Port | Verwendung | Nachweis |
|---|---|---|
| TCP 1883 | MQTT (Broker) | [geprüft] lokal; im Schulnetz mit Firewall-Freigabe [zu verifizieren] |
| UDP 3671 | KNX/IP-Tunneling zu KNX Virtual auf demselben PC (`127.0.0.1:3671`) | [geprüft] |

**Ablageorte (nie in OneDrive, E5):** Die Anwendungen lehnen OneDrive- und Netzwerkpfade für Daten und
Konfiguration ab ([geprüft] `common/konfiguration.py`, `pruefe_lokaler_pfad`).

## 3. Installation

### 3.1 Python installieren — [zu verifizieren]

1. Python 3.14 (64 Bit) für Windows vom offiziellen Installer installieren, mit der Option **Tcl/Tk** und dem
   Python-Launcher `py`.
2. Prüfen:

   ```powershell
   py -3.14 --version
   py -3.14 -c "import tkinter, sqlite3; print(tkinter.TkVersion, sqlite3.sqlite_version)"
   ```

   Erwartet: `Python 3.14.x`, Tk `9.0`. Die Importprüfung ergab im bestehenden venv `9.0 3.50.4` ([geprüft] 09.12.2026).

### 3.2 Projektordner bereitstellen — [zu verifizieren]

- Den Projektordner als Kopie oder mit `git clone` aus dem (privaten) Repository bereitstellen.
- Der Projektordner darf in OneDrive liegen. Die virtuelle Umgebung und alle Laufzeitdaten dürfen es nicht.

### 3.3 Virtuelle Umgebung anlegen — [geprüft] AP12-1b

Die virtuelle Umgebung liegt **ausserhalb von OneDrive** (Projektregel). In dieser Anleitung:
`%USERPROFILE%\venvs\transferarbeit`. Das ist der Ort, der in der Bedienungsanleitung der Dozenten-Anwendung und
in den Tests seit AP7 verwendet wird. Der ältere Pfad aus AP0.1 (`.venvs\transferarbeit-ga`) gilt nicht mehr.

```powershell
py -3.14 -m venv "$env:USERPROFILE\venvs\transferarbeit"
```

AP12-1b: Mit dem Python-Starter `py -3.14` entstand eine Umgebung mit Python 3.14.10 und pip 26.2.2. Geprüft wurde
in einem anderen Ordner ausserhalb von OneDrive; der Ordnername spielt keine Rolle.

### 3.4 Abhängigkeiten installieren — [geprüft] AP12-1b in einer neuen venv

Im Projektordner:

```powershell
& "$env:USERPROFILE\venvs\transferarbeit\Scripts\python.exe" -m pip install -r requirements.txt
& "$env:USERPROFILE\venvs\transferarbeit\Scripts\python.exe" -m pip check
```

Erwartet: `No broken requirements found.` ([geprüft] AP9, Kapitel 5; AP12-1b).

Die Installation braucht Internetzugang (Paketverzeichnis PyPI). In AP12-1b endete sie mit Exit-Code 0.

#### Direkte und mittelbare Pakete

**Direkt** verwendet werden drei Pakete. Nur ihre Versionen sind in `requirements.txt` festgelegt:

| Paket | Version | Verwendet von |
|---|---|---|
| paho-mqtt | 2.2.0 | Simulator, Bridge, Dozenten-Anwendung |
| xknx | 3.20.0 | Bridge |
| pywebview | 6.2.1 | Dozenten-Anwendung |

**Mittelbar** (transitiv) installiert pip neun weitere Pakete, weil die direkten sie brauchen. Ihre Versionen sind
**nicht festgelegt**; pip nimmt die jeweils neueste passende:

| Paket | Gebraucht von | Projektumgebung | Neuinstallation AP12-1b (09.12.2026) |
|---|---|---|---|
| cryptography | xknx | 50.0.2 | **51.0.1** |
| cffi | cryptography | 2.1.1 | 2.1.1 |
| pycparser | cffi | 3.12 | 3.12 |
| ifaddr | xknx | 0.2.0 | 0.2.0 |
| bottle | pywebview | 0.13.4 | **0.13.5** |
| proxy_tools | pywebview | 0.1.0 | 0.1.0 |
| typing_extensions | pywebview | 4.16.0 | 4.16.0 |
| pythonnet | pywebview | 3.2.1 | 3.2.1 |
| clr_loader | pythonnet | 0.3.1 | 0.3.1 |

> **Wichtig:** Eine spätere Neuinstallation kann andere Versionen der mittelbaren Pakete liefern als hier geprüft. Mit
> den Versionen der rechten Spalte liefen alle Tests fehlerfrei; für neuere ist das nicht nachgewiesen. Nach jeder
> Neuinstallation deshalb Kapitel 3.5 durchführen. Eine vollständige Versionsfestlegung ist nicht vorgesehen (Entscheid
> des Auftraggebers vom 11.12.2026, Q-14).

### 3.5 Installation prüfen — [geprüft] AP12-1b

Im Projektordner. `bridge --help` mit Exit-Code 0 ist [geprüft] (bestehende venv und AP12-1b).

```powershell
$py = "$env:USERPROFILE\venvs\transferarbeit\Scripts\python.exe"
& $py -m pip list | Select-String "paho-mqtt|xknx|pywebview"   # 2.2.0, 3.20.0, 6.2.1
$env:PYTHONPATH = "src"
& $py -B -m bridge --help                                       # Hilfe der Bridge, Exit-Code 0
```

Optional: Offline-Regression nach [tests/LIESMICH.md](../../tests/LIESMICH.md), Abschnitt 3.1. Sie dauert etwa
4 Minuten und braucht keinen Broker. Erwartet (Stand `051a377`, AP12-1b): 1335 Tests, alle «OK»
(grundlagen 312, bridge 539, gui 146, dozent 302, simulator 36). Seit AP13 (SA-3, 29.12.2026): 1463 Tests,
zusätzlich Bereich editor (115).

Zusätzlich in AP12-1b mit einem lokalen Broker geprüft: Simulator startet, verbindet sich und endet mit `stop`;
`bridge --einrichten` erzeugt eine startfähige `bridge.json`; die Bridge verbindet sich mit MQTT und endet sauber.
Die KNX-Verbindung war dabei absichtlich nicht erreichbar.

**Umlaute in umgeleiteter Ausgabe (Q-2):** Wird die Konsolenausgabe von Bridge oder Dozenten-Anwendung in eine Datei
umgeleitet, schreibt Python sie in der Windows-Codepage (cp1252); Programme, die UTF-8 erwarten, zeigen Umlaute falsch.
Abhilfe vor dem Start im selben PowerShell-Fenster:

```powershell
$env:PYTHONIOENCODING = "utf-8"
```

[geprüft] 11.12.2026 für beide Programme: ohne die Einstellung cp1252, mit ihr UTF-8. Die Protokolldateien sind immer
UTF-8 und brauchen keine Abhilfe. Das Programm wird nicht geändert (Entscheid vom 11.12.2026).

### 3.6 MQTT-Broker (Mosquitto) — Installation [zu verifizieren]

- Mosquitto für Windows installieren (Testrechner: `%ProgramFiles%\mosquitto\mosquitto.exe`, Version 2.1.4).
- **Geprüfte Konfiguration** (lokal, alle Komponenten auf einem PC; [geprüft] AP9):

  ```
  listener 1883 127.0.0.1
  allow_anonymous true
  persistence false
  ```

- **Betrieb im Schulnetz** [zu verifizieren]:
  - Listener auf der Netzwerkadresse des Broker-Rechners;
  - Firewall-Freigabe TCP 1883.
  - Der Broker ist ohne Anmeldung offen. Er gehört deshalb nur in ein geschlossenes Unterrichtsnetz, nicht ins
    Internet (Sicherheitsgrenzen E12, [Gesamtarchitektur](../architektur/gesamtarchitektur.md) Kapitel 7.3).
- Kein öffentlicher Broker. Die Anwendungen haben keinen voreingestellten Broker (E12 angepasst, E36).

### 3.7 KNX Virtual und ETS-Testprojekt — [zu verifizieren]

- KNX Virtual auf jedem Team-PC installieren und das Testprojekt `config/test/KNX Virtual Schalter.knxproj` laden.
  Es ist **Testmaterial**, kein Standard ([config/test/LIESMICH.md](../../config/test/LIESMICH.md)).
- KNX Virtual lauscht auf UDP 3671 ([geprüft] AP7.6–AP9).
- Bedienung von KNX Virtual und ETS: Herstellerdokumentation.

## 4. Start und Betrieb

### 4.1 Reihenfolge

[geprüft] auf einem PC in AP9; mit mehreren PCs [zu verifizieren]:

1. **Broker** starten (Dienst oder eigene Instanz).
2. **Dozenten-PC:** Dozenten-Anwendung starten, Broker speichern, Mappings vorbereiten, Team-Mapping exportieren.
3. **Team-PC:** KNX Virtual starten, Bridge einrichten (einmalig), Bridge starten, Team-Mapping übernehmen.
4. **Dozenten-PC:** Simulatoren starten, Zustände im Reiter «Zustände» beobachten.

### 4.2 Dozenten-Anwendung — [geprüft] AP5.2–AP9

Im Projektordner:

```powershell
& "$env:USERPROFILE\venvs\transferarbeit\Scripts\python.exe" -B src\dozent\app.py
```

- Je Benutzer läuft höchstens eine Instanz. Ein zweiter Start meldet das und endet.
- Danach:
  1. Reiter «Simulatoren»: Broker (Adresse, Port, Topic-Basis) speichern.
  2. Reiter «Mappings»: Vorlage anlegen oder importieren, Teams zuweisen, Teamkopie exportieren.
- Einzelheiten: [dozent.md](dozent.md).

### 4.3 Bridge auf dem Team-PC — [geprüft] AP7.7 (S1) und AP9

Einmalig `bridge.json` erzeugen; hier für Team 3, Broker im Schulnetz, KNX Virtual lokal:

```powershell
$py = "$env:USERPROFILE\venvs\transferarbeit\Scripts\python.exe"
$env:PYTHONPATH = "src"
& $py -B -m bridge --einrichten --team 3 --broker <BROKER>:1883 --knx 127.0.0.1:3671
```

- Erzeugt `%LOCALAPPDATA%\Transferarbeit-GA\bridge\team3\bridge.json`. Eine bestehende Datei wird nur mit
  `--ersetzen` überschrieben (Exit-Code 2 sonst; [geprüft] 09.12.2026).
- **Abweichende Topic-Basis:** `--einrichten` setzt immer `B-TGA-23-T-a` (AP7.7-OP-3). Verwendet die
  Dozenten-Anwendung eine andere Basis, das Feld `basis` in `bridge.json` von Hand anpassen.

Bridge starten:

```powershell
& $py -B -m bridge.gui --team 3       # Oberfläche
& $py -B -m bridge --team 3           # Konsole
```

Danach in der Oberfläche im Reiter «Zuordnungen» **«Mapping-Datei übernehmen …»** mit der exportierten Teamdatei. Einzelheiten, Exit-Codes und
Fehlerbilder: [bridge.md](bridge.md).

### 4.4 Beenden

- **Dozenten-Anwendung:** Fenster schliessen und bestätigen. Laufende Simulatoren werden geordnet beendet
  ([geprüft] AP5.2).
- **Bridge:** Fenster schliessen bzw. in der Konsole `Strg+C`. Sie meldet `offline` und trennt KNX geordnet
  ([geprüft] AP7.4, AP9).

### 4.5 EXE-Programme (AP10) — [geprüft] AP10 auf diesem PC; `bridge.exe` und `editor.exe` zusätzlich im Zweitrechner-Test (AP13)

Die EXE-Programme sind eine **Kann-Ergänzung** (AP10). Der Regelweg bleibt der Start aus der virtuellen Umgebung
(4.2, 4.3). Die EXE wurden auf dem Testrechner geprüft (Windows 11 Home). `bridge.exe` und `editor.exe` liefen am 30.12.2026
zusätzlich im Zweitrechner-Test auf einem zweiten Rechner (VM auf separatem Notebook, Windows-Version nicht
dokumentiert; [AP13-Protokoll](../arbeitspakete/AP13_team_mapping_editor.md) 6e). Weitere PCs sind ungeprüft.

**Bauen** (im Projektordner, venv mit PyInstaller aus `requirements-dev.txt`):

```powershell
& "$env:USERPROFILE\venvs\transferarbeit\Scripts\python.exe" -B scripts\exe_bauen.py
```

- Ergebnis: `%LOCALAPPDATA%\Temp\transferarbeit_exe\dist\dozent\dozent.exe` und `…\dist\bridge\bridge.exe`,
  Bauprotokolle in `…\protokoll\`. Mit `--ziel <ORDNER>` ein anderer Ordner; OneDrive, Netzlaufwerke und der
  Projektordner werden abgelehnt. `--nur dozent` bzw. `--nur bridge` baut nur ein Programm.
- Es entstehen **Ordner** (onedir), keine Einzeldateien. Zum Weitergeben immer den ganzen Ordner `dozent` bzw.
  `bridge` kopieren, einschliesslich `_internal`. Die EXE gehören nicht ins Repository.

**Starten:**

| Programm | Aufruf | Hinweis |
|---|---|---|
| Dozenten-Anwendung | `dozent.exe` | startet die Simulatoren selbst (`dozent.exe --modus simulator …`); im Task-Manager erscheinen sie als weitere `dozent.exe`. «Stopp» beendet einen Simulator; endet die Dozenten-EXE, enden auch ihre Simulatoren (geprüft mit hartem Beenden, Job Object) |
| Bridge | `bridge.exe --team 3` | nur die Oberfläche; `bridge.exe --help` zeigt die Optionen (die Hilfe nennt als Aufruf «python -m bridge.gui») |

- `bridge.json` wird weiterhin mit `--einrichten` **aus der venv** erzeugt (4.3). Die Konsolenform der Bridge gibt
  es nur in der venv.
- Die EXE verwenden **dieselben Daten** wie der Start aus der venv (`%LOCALAPPDATA%\Transferarbeit-GA\`, Kapitel 5).
  EXE und venv-Fassung derselben Anwendung nicht gleichzeitig starten (Sperrdateien im selben Ordner; nicht
  eigens geprüft).
- Die EXE sind **nicht signiert**. Windows SmartScreen oder ein Virenscanner können beim ersten Start warnen oder
  blockieren. Die Dozenten-EXE braucht wie die venv-Fassung die WebView2-Laufzeit (IV-7).
- Prüfung und Nachweise: [AP10-Protokoll](../arbeitspakete/AP10_exe.md).

### 4.6 Mapping-Editor der Teams (AP13) — [geprüft] AP13 auf diesem PC; `editor.exe` zusätzlich im Zweitrechner-Test

Mit dem Mapping-Editor bearbeiten die Teams ihre Mapping-Konfiguration selbst (Bedienung:
[team_editor.md](team_editor.md)). Er braucht nur Python mit Tcl/Tk und die Pakete aus `requirements.txt`, keine
Verbindung zu Broker oder KNX.

```powershell
$py = "$env:USERPROFILE\venvs\transferarbeit\Scripts\python.exe"
$env:PYTHONPATH = "src"
& $py -B -m editor --team 3
```

- **EXE:** `scripts\exe_bauen.py` baut seit AP13 zusätzlich `…\dist\editor\editor.exe` (`--nur editor` baut nur
  ihn). Aufruf `editor.exe --team 3`; weitergeben wie in 4.5 immer den ganzen Ordner `editor`. Nicht signiert.
- Der Editor verwendet denselben Teamordner wie die Bridge (`%LOCALAPPDATA%\Transferarbeit-GA\bridge\team<n>`) und
  legt ihn bei Bedarf an. `bridge.json` braucht er nicht.
- Geprüft auf dem Testrechner: Start, Laden, Einzelinstanz, Speichern mit Strg+S und Sicherung, Schliessen (14
  Schritte). In der Nachprüfung vom 29.12.2026 kamen die praktische Bedienung der Knöpfe und Dialoge sowie die
  Übernahme einer gespeicherten Datei mit `bridge.exe` am lokalen Broker hinzu (ohne KNX). Strg+S speichert mit einem
  Tastendruck. Nachweise: [AP13-Protokoll](../arbeitspakete/AP13_team_mapping_editor.md) Kapitel 6 und 6a.
- Am 30.12.2026 lief `editor.exe` zusätzlich im Zweitrechner-Test: ZR-0 belegt die Prüfsumme der EXE auf Rechner 2;
  ZR-7 belegt die Deaktivierung und Übernahme einer Zuordnung im Editor (Bedienung gemäss Angabe des Auftraggebers)
  mit dem dazugehörigen MQTT-Mitschnitt. Nachweise: [AP13-Protokoll](../arbeitspakete/AP13_team_mapping_editor.md)
  Kapitel 6e.

## 5. Daten, Sicherung und Wiederherstellung

### 5.1 Ablageorte

| Datei | Ort | Inhalt |
|---|---|---|
| Datenbank Dozenten-Anwendung | `%LOCALAPPDATA%\Transferarbeit-GA\dozent.db` | Teams, Broker, Vorlagen, Teamkopien |
| Sicherung bei Schema-Migration | daneben `dozent.db.v1.bak` bzw. `dozent.db.v2.bak` | automatisch, wird nie überschrieben ([geprüft] AP5.3) |
| Protokoll Dozenten-Anwendung | `%LOCALAPPDATA%\Transferarbeit-GA\dozent\dozent.log` | 1 MiB, 4 Sicherungen |
| Sperrdatei Dozenten-Anwendung | `%LOCALAPPDATA%\Transferarbeit-GA\dozent\dozent.lock` | Einzelinstanz; eine liegengebliebene Datei blockiert nie |
| Bridge-Einstellungen | `%LOCALAPPDATA%\Transferarbeit-GA\bridge\team<n>\bridge.json` | Broker, KNX-Ziel, Basis |
| aktive Mapping-Konfiguration | `…\bridge\team<n>\aktive_konfiguration.json` | neustartfest (E15), atomar gespeichert |
| Bridge-Protokoll | `…\bridge\team<n>\bridge.log` | rotierend, 5 × 1 MB |
| Sperrdatei Bridge | `…\bridge\team<n>\bridge.lock` | Einzelinstanz je Team und PC (S2) |
| Arbeitsdatei des Teams (AP13) | `…\bridge\team<n>\team_mapping.json` | massgebende Mapping-Datei des Teams (E37); schreibt nur der Mapping-Editor, atomar |
| Sicherungen des Editors | `…\bridge\team<n>\editor_sicherungen\` | vorherige Fassungen der Arbeitsdatei, höchstens 20 |
| Sperrdatei Editor | `…\bridge\team<n>\editor.lock` | ein Editor je Team und PC |

### 5.2 Sichern — [geprüft, Dateiebene] 11.12.2026

Wann: vor jedem Update, vor grösseren Änderungen an Mappings und am Ende eines Kurses. Auf dem Dozenten-PC sichert das
die Datenbank, auf einem Team-PC die Bridge-Einstellungen; der Ablauf ist derselbe.

1. Dozenten-Anwendung und Bridge **schliessen**. Eine Kopie im laufenden Betrieb kann unvollständig sein.
2. Den ganzen Datenordner kopieren:

   ```powershell
   $quelle = "$env:LOCALAPPDATA\Transferarbeit-GA"
   $ziel   = "$env:USERPROFILE\Sicherung-GA\$(Get-Date -Format yyyy-MM-dd_HHmm)"
   New-Item -ItemType Directory -Force $ziel | Out-Null
   Copy-Item "$quelle\*" $ziel -Recurse
   Get-ChildItem $ziel -Recurse | Select-Object FullName, Length
   ```

3. Kontrolle: In der Liste stehen auf dem Dozenten-PC `dozent.db`, auf einem Team-PC `bridge\team<n>\bridge.json` und,
   falls schon ein Mapping übernommen wurde, `aktive_konfiguration.json`; falls das Team den Mapping-Editor
   verwendet (AP13), auch `team_mapping.json` und der Ordner `editor_sicherungen`.
4. Zusätzlich empfohlen: wichtige Vorlagen und Teamkopien im Reiter «Mappings» als JSON exportieren. Diese Dateien sind
   unabhängig vom Datenbankschema.

Die Sicherung darf auf einem anderen Datenträger oder in OneDrive liegen; nur die **laufenden** Daten dürfen es nicht.

### 5.3 Wiederherstellen — [geprüft, Dateiebene] 11.12.2026

1. Dozenten-Anwendung und Bridge schliessen.
2. Den bestehenden Datenordner **umbenennen statt löschen** und die Sicherung zurückkopieren:

   ```powershell
   $quelle = "$env:LOCALAPPDATA\Transferarbeit-GA"
   $ziel   = "$env:USERPROFILE\Sicherung-GA\<Ordner der Sicherung>"
   Rename-Item $quelle "Transferarbeit-GA.alt"
   New-Item -ItemType Directory $quelle | Out-Null
   Copy-Item "$ziel\*" $quelle -Recurse
   ```

3. Anwendung starten und prüfen: Broker und Teams (Reiter «Simulatoren»), Vorlagen und Teamkopien (Reiter
   «Mappings»); bei der Bridge die Kopfzeile im Reiter «Zuordnungen».
4. Ist alles in Ordnung, `Transferarbeit-GA.alt` später löschen.

Was geprüft ist: Nach absichtlich veränderten, gelöschten oder beschädigten Daten war der Inhalt (Broker, Team, Mapping)
nach dem Zurückkopieren identisch; `bridge.json` und das aktive Mapping wurden wieder geladen. Nicht geprüft ist
Schritt 3 in den Fenstern der Anwendungen.

**Nur ein Mapping wiederherstellen:** die exportierte JSON-Datei im Reiter «Mappings» importieren ([geprüft] AP6,
AP12-1b: Export und Import ergaben denselben Inhalt).

**Ältere Datenbank:** Sie wird beim Start automatisch auf Schema-Version 3 gebracht. Vorher entsteht daneben eine
Sicherungskopie `dozent.db.v1.bak` bzw. `dozent.db.v2.bak` ([geprüft] AP12-1b und 11.12.2026).

## 6. Update auf eine neue Projektversion

### 6.1 Ablauf — [geprüft, Dateiebene] 11.12.2026

1. Simulatoren stoppen; Dozenten-Anwendung und alle Bridges schliessen.
2. Sichern nach 5.2.
3. Neue Projektversion holen. Im Projektordner:

   ```powershell
   git status          # eigene Änderungen? Dann zuerst klären.
   git pull --ff-only
   ```

   Ohne Git: den neuen Projektordner **neben** den alten legen, nicht darüber kopieren.
4. Abhängigkeiten nachführen und prüfen:

   ```powershell
   $py = "$env:USERPROFILE\venvs\transferarbeit\Scripts\python.exe"
   & $py -m pip install -r requirements.txt
   & $py -m pip check
   ```

5. Installation prüfen nach 3.5.
6. Dozenten-Anwendung starten. Eine ältere Datenbank wird dabei automatisch aktualisiert (5.3).
7. Auf jedem Team-PC die Schritte 1–5 wiederholen und die Bridge starten. Einstellungen und Mapping bleiben erhalten;
   ein geändertes Mapping neu übernehmen.

Was geprüft ist: ein Update vom Stand `e8f95fe` (Schema 2) auf `051a377` (Schema 3) in einem Wegwerf-Klon mit
`git pull` aus einem lokalen Repository; Datenbankinhalt danach identisch, Sicherungskopie `.v2.bak` vorhanden. Nicht
geprüft: `git pull` von GitHub (IV-2) und der Start der Fenster nach dem Update.

### 6.2 Zurück zur vorherigen Version — [geprüft, Dateiebene] 11.12.2026

Eine ältere Programmversion öffnet eine neuere Datenbank **nicht**. Sie meldet zum Beispiel «Datenbank hat
Schema-Version 3, erwartet 2.» und verändert nichts. Für die Rückkehr deshalb:

1. Anwendungen schliessen und die alte Projektversion wieder bereitstellen.
2. Die Sicherung von vor dem Update zurückspielen (5.3), ersatzweise `dozent.db.v2.bak` als `dozent.db` verwenden.
3. Änderungen seit dem Update gehen dabei verloren; Mappings vorher als JSON exportieren.

## 7. Deinstallation — [zu verifizieren]

- Virtuelle Umgebung löschen.
- Laufzeitdaten unter `%LOCALAPPDATA%\Transferarbeit-GA\` löschen, falls nicht mehr gebraucht (vorher sichern).
- Mosquitto, KNX Virtual und ETS über die Windows-Einstellungen entfernen.

## 8. Bekannte Einschränkungen (Kurzfassung)

Die vollständige Liste steht in [einschraenkungen.md](einschraenkungen.md).

- **G1:** ein KNX-Tunnel je KNX Virtual. Mehrere Teams brauchen je einen eigenen KNX Virtual (eigener PC).
- **E1:** Mehr-PC-Betrieb nicht nachgewiesen (Entscheid des Auftraggebers vom 30.12.2026). Im Zweitrechner-Test vom 30.12.2026 wurde ein separater
  Rechner für ein Team geprüft; mehrere Team-PCs bzw. Mehrteam-Betrieb nicht (IV-8 in Kapitel 9).
- **V-AP9-8:** «genau ein Telegramm je Befehl» nur indirekt nachgewiesen, kein Busmonitor.
- **AP7.7-OP-3:** `--einrichten` setzt immer die Standard-Topic-Basis.
- **AP7.7-OP-4:** Die Einzelinstanz-Sperre der Bridge wirkt nur je PC.
- **OA-3:** Simulatorstatus «startet …» bis etwa 20 s, obwohl der Simulator schon verbunden ist. Bekanntes
  Verhalten; wird nicht geändert (Entscheid 09.12.2026).
- **Q-2:** Umlaute in umgeleiteter Konsolenausgabe falsch (Abhilfe in 3.5).
- **S4:** Anzeige bei 100, 125 und 150 % Windows-Skalierung am 28.12.2026 geprüft, bestanden mit Befund; die
  Bridge-Schrift ist über 100 % unscharf, aber lesbar. Befunde in [einschraenkungen.md](einschraenkungen.md).
- **AP10:** EXE-Programme auf dem Testrechner geprüft, nicht signiert (4.5); `bridge.exe` und `editor.exe` liefen
  zusätzlich im Zweitrechner-Test vom 30.12.2026 auf einem zweiten Rechner (VM auf separatem Notebook); weitere PCs
  ungeprüft.
- **AP13:** Mapping-Editor auf dem Testrechner geprüft; im Zweitrechner-Test vom 30.12.2026 auf einem zweiten Rechner
  (VM, ein Team) eingesetzt (Bedienung laut Angabe des Auftraggebers, Übernahme durch die Bridge im Broker-Log belegt,
  [AP13-Protokoll](../arbeitspakete/AP13_team_mapping_editor.md) 6e); die Bridge übernimmt eine geänderte Datei erst nach
  «Mapping-Datei übernehmen …» (4.6).

## 9. Stand der Installationsprüfungen IV-1 bis IV-10

Stand 30.12.2026 (IV-5, IV-6 und IV-8 nach dem Zweitrechner-Test vom 30.12.2026 nachgeführt; IV-6 und IV-9 nach dem
Prüftermin vom 28.12.2026; übrige Zeilen Stand 11.12.2026).
«Offen» heisst: nicht geprüft, also kein Nachweis dafür, dass der Schritt funktioniert.

| Nr. | Prüfung | Kapitel | Stand | Belegt ist | Noch zu tun | Wer / was nötig |
|---|---|---|---|---|---|---|
| IV-1 | Python mit Tcl/Tk auf einem frischen Rechner installieren | 3.1 | **offen** | Importprüfung nur auf dem Testrechner | Installer ausführen; `py -3.14 --version` und Importprüfung nach 3.1 | Rechner ohne Python |
| IV-2 | Projekt mit `git clone` bzw. `git pull` von GitHub bereitstellen | 3.2, 6.1 | **teilweise:** Klon von GitHub auf **diesem PC** erledigt (29.12.2026); zweiter Rechner **offen** | lokaler Klon: Regression 1335 OK, Prüfsummen gültig (AP12-1b). Klon von GitHub ausserhalb von OneDrive: Stand `a5e8b69` vollständig, Prüfsummen gültig, Prüfung 3.5 und Offline-Regression 1335 OK, mit der bestehenden venv ([AP12-Protokoll](../arbeitspakete/AP12_dokumentation.md) 3d) | Klon von GitHub auf einem zweiten Rechner; Prüfung nach 3.5 | Zugang zum privaten Repository |
| IV-3 | Neue venv, `pip install`, `pip check` | 3.3, 3.4 | **erledigt** (09.12.2026) | Exit-Code 0, keine Konflikte. Einschränkung: Die meisten Pakete kamen aus dem pip-Zwischenspeicher | – | – |
| IV-4 | Prüfablauf 3.5 als Ganzes | 3.5 | **erledigt** (09.12.2026) | 1335 Tests OK; Start mit lokalem Broker; ohne KNX Virtual. Dozenten-Anwendung nur über den GUI-Selbsttest (103/103) | – | – |
| IV-5 | Mosquitto installieren; Listener im Schulnetz; Firewall | 3.6 | **offen** | bestehende Installation, nur `127.0.0.1`. Zweitrechner-Test 30.12.2026: Verbindung von einem zweiten Rechner im privaten WLAN zu einem vom Skript `scripts/zr_rechner1.ps1` gestarteten Test-Broker mit temporärer Firewall-Regel ([AP13-Protokoll](../arbeitspakete/AP13_team_mapping_editor.md) 6e); nicht mit dem installierten Dienst | Installation; Listener des installierten Dienstes im Schulnetz; Verbindung von einem zweiten Rechner zu diesem Dienst | Schulnetz, zweiter Rechner, Administratorrechte |
| IV-6 | KNX Virtual: Version, Installation, Testprojekt laden | 3.7 | **teilweise:** Version erledigt (28.12.2026); Testprojekt im Zweitrechner-Test geladen und verwendet (30.12.2026); Installation **offen** | Version 2.6.1.0 (Datei- und Produktversion von `KV.exe`); Betrieb auf dem Testrechner (AP7.5e5–AP9). Zweitrechner-Test 30.12.2026: KNX Virtual auf Rechner 2 verwendet, Testprojekt geladen (Angabe Auftraggeber; Kanal D7/ch1 mit 0/0/1 und 0/0/2 im Test wirksam, [AP13-Protokoll](../arbeitspakete/AP13_team_mapping_editor.md) 6e). Die Installation selbst wurde nicht geprüft | Installation prüfen und beschreiben; Laden des Testprojekts beschreiben | Auftraggeber (manuell) |
| IV-7 | WebView2 auf einem Rechner ohne Vorinstallation | 2 | **offen** | auf dem Testrechner vorhanden | Verhalten ohne WebView2 und Nachinstallation prüfen | Rechner ohne WebView2 |
| IV-8 | Getrennte Dozenten- und Team-PCs (E1) | 4.1 | **offen**; bleibt als nicht nachgewiesen dokumentiert (Entscheid 11.12.2026); präzisiert am 30.12.2026: ein separater Rechner für ein Team geprüft; E1 bleibt nicht nachgewiesen (Entscheid des Auftraggebers vom 30.12.2026) | AP9: alle Komponenten auf einem PC. Zweitrechner-Test 30.12.2026: ein separater Team-Rechner (VM auf separatem Notebook) für ein Team, Dozenten-PC getrennt, privates WLAN ([AP13-Protokoll](../arbeitspakete/AP13_team_mapping_editor.md) 6e). Mehrere Team-PCs bzw. Mehrteam-Betrieb sind damit nicht nachgewiesen | nur falls zwei PCs verfügbar sind | zweiter PC mit KNX Virtual |
| IV-9 | Sicherung, Wiederherstellung, Update, Rückkehr | 5, 6 | **erledigt** (Dateiebene 11.12.2026, Sichtprüfung 28.12.2026) | Befehle und Inhalte mit Kopien geprüft, Schema 2 → 3 und zurück; Sichtprüfung IV-9a bis IV-9d in beiden Anwendungen bestanden, **mit Testdaten** in einem umgeleiteten Datenordner (vom Auftraggeber als ausreichend entschieden) | – | – |
| IV-10 | Windows 10 | 2 | **offen** | nur Windows 11 Home | Kapitel 3 auf Windows 10 durchführen | Rechner mit Windows 10 |

**Zusammenfassung (Stand 30.12.2026):** erledigt IV-3, IV-4 und IV-9; teilweise IV-2 (Klon von GitHub nur auf diesem
PC) und IV-6 (Version erledigt, Testprojekt im Zweitrechner-Test geladen, Installation offen); offen IV-1, IV-5, IV-7,
IV-8 (ein separater Team-Rechner für ein Team geprüft) und IV-10. Bis 11.12.2026: erledigt IV-3 und IV-4; auf
Dateiebene erledigt IV-9; offen die übrigen.

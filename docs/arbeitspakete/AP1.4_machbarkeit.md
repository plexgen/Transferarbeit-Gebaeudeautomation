# AP1.4 – Technische Machbarkeitstests

| | |
|---|---|
| **Datum** | 20.11.2026 |
| **Status** | geprüft – abgeschlossen (K4 offen, wird auf einem Team-PC nachgeholt) |
| **Vorgänger** | AP2.1 – Architekturentscheidungen (freigegeben) |
| **Nachfolger** | AP3 – **nicht begonnen** |
| **Ergebnis** | ✅ **28 von 29 Prüfungen bestanden**, 0 Fehler, 1 offen (K4), 1 Beobachtung (P5c) – MQTT 6/6, KNX 3/4, EXE 19/19 |

## Abschluss (nach Freigabe)

- **Gesamtergebnis:** 28 von 29 Prüfungen bestanden (MQTT 6, KNX 3, EXE 19), keine Fehler.
  Die Beobachtung P5c ist keine bestandene oder fehlgeschlagene Prüfung und nicht mitgezählt.
- **K4 bleibt offen:** Die Verbindung zu KNX Virtual (`127.0.0.1:3671`) wird auf einem Team-PC
  mit laufendem KNX Virtual nachgeholt (`tests\ap1_4\knx_test.py`, sendet keine Telegramme).
- **DPT-Rundung:** Die Rundung bei DPT 5.003 (8 Bit, ≈ 1,41°; z. B. 180° → 181°) und bei
  DPT 5.001 (≈ 0,39 %) ist in **AP3** (DPT-Umwandlung, Tests mit Toleranz) und **AP7**
  (Mapping-Engine, Wertübersetzung, Statusmeldungen) zu berücksichtigen.
- **Verwaiste Kindprozesse:** siehe Risiko unten und Abschnitt «Verbindliche Paketversionen».
- **Paketversionen:** in `requirements.txt` und `requirements-dev.txt` verbindlich festgelegt
  (siehe unten).

## Ziel

Technische Machbarkeit der vorgesehenen Bibliotheken, der KNX-Anbindung und der
Windows-EXE-Bereitstellung prüfen (offene Prüfungen P1–P3 aus dem Entscheidungsprotokoll).
Reiner Machbarkeitstest – keine Implementierung der Anwendungen, keine EXE-Verteilung.

## Umgebung

| Komponente | Version / Wert |
|---|---|
| Betriebssystem | Windows 11 (10.0.26200) |
| Python | 3.14.4, venv `%USERPROFILE%\.venvs\transferarbeit-ga` (unverändert) |
| SQLite | 3.50.4 |
| Tk | 8.6 |
| WebView2-Runtime | vorhanden (Renderer `edgechromium`, siehe B6) |

## Installation

Freigegeben für AP1.4, ausschliesslich in der bestehenden venv:

```powershell
& "$env:USERPROFILE\.venvs\transferarbeit-ga\Scripts\python.exe" -m pip install "paho-mqtt>=2.0" "xknx==3.20.0" pyinstaller
```

Vorher Probelauf mit `--dry-run`: keine Konflikte. Danach `pip check`: keine Konflikte.

### Neu installierte Pakete

| Paket | Version | Herkunft |
|---|---|---|
| paho-mqtt | 2.2.0 | direkt (`>=2.0`) |
| xknx | 3.20.0 | direkt (fixiert, E-Vorgabe) |
| pyinstaller | 6.22.3 | direkt |
| pyinstaller-hooks-contrib | 2026.10 | Abhängigkeit von PyInstaller |
| altgraph | 0.17.5 | Abhängigkeit von PyInstaller |
| pefile | 2024.8.26 | Abhängigkeit von PyInstaller |
| pywin32-ctypes | 0.2.3 | Abhängigkeit von PyInstaller |
| packaging | 26.3 | Abhängigkeit von PyInstaller |
| setuptools | 84.2.1 | Abhängigkeit von PyInstaller |
| cryptography | 50.0.2 | Abhängigkeit von xknx |
| ifaddr | 0.2.0 | Abhängigkeit von xknx |

Bereits vorhanden (unverändert): pywebview 6.2.1, pythonnet 3.2.1, clr_loader 0.3.1, cffi 2.1.1,
pycparser 3.12, bottle 0.13.4, proxy_tools 0.1.0, typing_extensions 4.16.0, pip 26.0.1.
Paketanzahl: 9 → 20.

### Verbindliche Paketversionen

Nach Freigabe von AP1.4 festgelegt:

| Datei | Eintrag |
|---|---|
| `requirements.txt` | `paho-mqtt==2.2.0` |
| `requirements.txt` | `xknx==3.20.0` |
| `requirements.txt` | `pywebview==6.2.1` (seit AP1.1) |
| `requirements-dev.txt` | `pyinstaller==6.22.3` |
| `requirements-dev.txt` | `pytest` – noch nicht installiert, Version offen |

Abhängigkeiten dieser Pakete (z. B. pythonnet, cryptography, pyinstaller-hooks-contrib) werden
von pip aufgelöst und nicht separat aufgeführt. Python bleibt 3.14.4.

## Testdateien

| Datei | Zweck |
|---|---|
| `tests/ap1_4/mqtt_test.py` | Paho MQTT gegen `test.mosquitto.org:1883` (M1–M6) |
| `tests/ap1_4/knx_test.py` | XKNX-Import, -Initialisierung, sechs Projekt-DPT, Verbindung KNX Virtual (K1–K4) |
| `tests/ap1_4/exe_test.py` | baut zwei Test-EXE mit PyInstaller und prüft sie (E0–E6, B1–B6, P1–P5c) |
| `tests/ap1_4/exe/bibliotheken_app.py` | Testprogramm in der EXE: sqlite3, xknx, paho-mqtt, tkinter, pywebview |
| `tests/ap1_4/exe/prozess_app.py` | Testprogramm in der EXE: Eltern-/Kindprozess (kleines Testprogramm, **nicht** der Simulator) |

Start:
```powershell
$py = "$env:USERPROFILE\.venvs\transferarbeit-ga\Scripts\python.exe"
& $py tests\ap1_4\mqtt_test.py
& $py tests\ap1_4\knx_test.py
& $py tests\ap1_4\exe_test.py               # bauen und testen
& $py tests\ap1_4\exe_test.py --aufraeumen  # Build-Ordner löschen
```

## 1. Paho MQTT

Test-Topics ausschliesslich unter `B-TGA-23-T-a/ap14test/<zufall>/`; keine vertraulichen Daten;
die retained Testnachricht wurde am Ende auf dem Broker gelöscht.

```
AP1.4 – MQTT-Test | Python 3.14.4 | Broker test.mosquitto.org:1883 | Basis B-TGA-23-T-a/ap14test/3a456b7b
[OK]     M1 Import und Version: paho-mqtt 2.2.0 importiert; CallbackAPIVersion.VERSION2 verfügbar
[OK]     M2 Verbinden: verbunden mit test.mosquitto.org:1883 als «B-TGA-23-T-a-ap14-3a456b7b-a» in 141 ms (Success)
[OK]     M3 Abonnieren und Publizieren: 3 Nachrichten (QoS 1, inkl. Umlaute) von Client A an Client B, Reihenfolge korrekt, 78 ms bis zur letzten
[OK]     M4 Retained-Nachricht: retained Nachricht von neuem Client erhalten (retain=True); danach auf dem Broker gelöscht
[OK]     M5 Last Will bei Prozessabbruch: Kindprozess meldet «online»; nach hartem Abbruch sendet der Broker den Last Will «offline» nach 184 ms
[OK]     M6 Sauber trennen: disconnect() + loop_stop() sauber, is_connected() = False (b: Normal disconnection, a: Normal disconnection)
ERGEBNIS: 6/6 bestanden
Exit-Code: 0
```

## 2. XKNX und KNX Virtual

### Verfügbarkeit von KNX Virtual

| Prüfung | Ergebnis |
|---|---|
| Prozess lauscht auf UDP 3671 (`netstat -ano -p UDP`) | **nein** |
| KNX-Virtual-Installationsordner (Program Files, Program Files (x86), `%LOCALAPPDATA%\Programs`, `%APPDATA%`, Suchtiefe 3) | **nicht gefunden** |
| ETS-Installationen | `C:\Program Files (x86)\ETS5`, `C:\Program Files (x86)\ETS6` vorhanden |

KNX Virtual wurde **nicht** installiert, gestartet oder verändert. Der Verbindungstest K4 ist
deshalb **offen**.

### Testergebnis

Beim Verbindungstest würden keine Telegramme gesendet (nur verbinden und trennen).

```
AP1.4 – KNX-Test | Python 3.14.4 | Ziel 127.0.0.1:3671
[OK]     K1 Import und Version: xknx 3.20.0 importiert
[OK]     K2 XKNX-Initialisierung: XKNX-Objekt mit ConnectionConfig TUNNELING 127.0.0.1:3671 erstellt (ohne Verbindung)
[OK]     K3 Sechs Projekt-DPT (E13): 1.001 DPTSwitch (2 Werte); 1.007 DPTStep (2 Werte); 1.008 DPTUpDown (2 Werte); 3.007 DPTControlDimming (3 Werte); 5.001 DPTScaling (4 Werte); 5.003 DPTAngle (4 Werte) | Rundung durch 8-Bit-Auflösung: 5.003: 180 → 181
[OFFEN]  K4 Verbindung KNX Virtual: KNX Virtual nicht verfügbar: kein Prozess lauscht auf UDP 3671 (KNX Virtual nicht gestartet bzw. nicht gefunden)
ERGEBNIS: 3/4 bestanden, 1 offen, 0 Fehler
Exit-Code: 0
```

**Befund DPT 5.003:** Der Winkel wird mit 8 Bit übertragen (Auflösung 360/255 ≈ 1,41°).
180° ergibt nach Hin- und Rückumwandlung 181°. 0°, 90° und 360° blieben unverändert.
Bei DPT 5.001 (Auflösung ≈ 0,39 %) blieben 0, 25, 50 und 100 % unverändert.

## 3. PyInstaller und EXE

Gebaut mit PyInstaller 6.22.3 als **onedir** und **ohne Konsole** (`--windowed`), wie für die
Anwendungen vorgesehen. Alle Build-Ausgaben unter `%TEMP%\ap14_build\` (ausserhalb von Projekt
und OneDrive). Keine Verteilung.

```
AP1.4 – EXE-Test | Python 3.14.4 | PyInstaller 6.22.3
Build-Ordner: C:\Users\JARNOT~1\AppData\Local\Temp\ap14_build
[OK]     E0   Build-Ordner ausserhalb Projekt/OneDrive: C:\Users\JARNOT~1\AppData\Local\Temp\ap14_build
[OK]     E1   PyInstaller verfügbar: PyInstaller 6.22.3, pyinstaller-hooks-contrib 2026.10
[OK]     E2   Bibliotheken-EXE bauen: 81 s, 1011 Dateien, 47 MB, 2 Build-Warnungen; enthaltene Laufzeitdateien: Microsoft.Web.WebView2.Core.dll, Microsoft.Web.WebView2.WinForms.dll, Python.Runtime.dll, WebView2Loader.dll, _sqlite3.pyd, _tkinter.pyd, sqlite3.dll, tcl86t.dll, tk86t.dll
[OK]     E3   Bibliotheken-EXE starten: Exit-Code 0, Laufzeit 13.0 s (davon Tests 7.16 s)
[OK]     B1   Als EXE gestartet: sys.frozen=True, sys.executable=C:\Users\JARNOT~1\AppData\Local\Temp\ap14_build\dist\ap14_bibliotheken\ap14_bibliotheken.exe, Python 3.14.4
[OK]     B2   sqlite3: SQLite 3.50.4: Tabelle angelegt, Umlaut gelesen
[OK]     B3   xknx: xknx 3.20.0: XKNX-Objekt erstellt, DPT 5.001 umgewandelt
[OK]     B4   paho-mqtt: paho-mqtt 2.2.0: verbunden mit test.mosquitto.org und sauber getrennt
[OK]     B5   tkinter: tkinter (Tk 8.6): Fenster erstellt und geschlossen
[OK]     B6   pywebview: pywebview 6.2.1: Fenster, JavaScript 21*2=42, Renderer edgechromium
[OK]     E4   Prozess-EXE bauen: 11 s, 15 Dateien, 21 MB, 0 Build-Warnungen
[OK]     E5   Eltern-EXE ausführen: Exit-Code 0; Eltern-EXE ohne Konsole: sys.stdout vorhanden = False
[OK]     P1   Kindprozess starten: Kindprozess aus derselben EXE gestartet (PID 19744), «BEREIT 19744» nach 110 ms; Befehl: ap14_prozess.exe --kind
[OK]     P2   Prozessstatus erkennen: poll() = None → Prozess läuft
[OK]     P3   Kontrolliert beenden über stdin: «stop» über stdin → beendet nach 33 ms, Exit-Code 0; poll() danach = 0
[OK]     P4   Timeout und erzwungenes Beenden: kein Ende innerhalb der Frist von 3 s → terminate() → beendet nach 8 ms, Exit-Code 1
[OK]     P5a  Eltern schliesst normal (Kind ohne Stopp): Kind PID 19732 hat sich selbst beendet (Ende von stdin erkannt); Protokoll: «21:07:47 PID 19732 Ende von stdin – aufräumen und beenden mit Exit-Code 0»
[OK]     P5b  Eltern wird hart beendet: Kind PID 19128 hat sich selbst beendet (Ende von stdin erkannt); Protokoll: «21:07:47 PID 19128 Ende von stdin – aufräumen und beenden mit Exit-Code 0»
[INFO]   P5c  Eltern schliesst, Kind hängt (Beobachtung): Kind PID 8920 läuft nach Ende der Eltern-EXE weiter (verwaist); vom Test mit taskkill beendet: True
[OK]     E6   Keine Build-Reste im Projekt: keine
ERGEBNIS: 19/19 bestanden, 0 Fehler (+1 Beobachtung)
Exit-Code: 0
```

### Build-Warnungen

```
WARNING: Hidden import "pycparser.lextab" not found!
WARNING: Hidden import "pycparser.yacctab" not found!
```

Diese Module existieren in pycparser 3.x nicht mehr; ein Hook verweist noch darauf.
Ohne Auswirkung: Die EXE lief fehlerfrei (B1–B6).

### Startverhalten und Abhängigkeiten

- Die EXE enthält alle benötigten Laufzeitdateien: .NET-Brücke (`Python.Runtime.dll`),
  WebView2 (`WebView2Loader.dll`, `Microsoft.Web.WebView2.*.dll`), Tk (`_tkinter.pyd`,
  `tcl86t.dll`, `tk86t.dll`) und SQLite (`_sqlite3.pyd`, `sqlite3.dll`).
- Gesamtlaufzeit der Bibliotheken-EXE inkl. aller Tests und Netzwerkverbindung: 13,0 s,
  davon 7,16 s innerhalb der Testfunktionen (gemessene Einzelwerte, kein Leistungsnachweis).
- In der Fenster-EXE ohne Konsole ist `sys.stdout` = `None`. Ein daraus gestarteter Kindprozess
  erhält über die Pipes trotzdem gültiges stdin/stdout (Kind-Protokoll:
  `frozen=True, stdout=vorhanden, stdin=vorhanden`).

## 4. Kindprozess aus der EXE

| Prüfung | Ergebnis |
|---|---|
| Start des Kindprozesses | aus derselben EXE (`sys.executable` + Betriebsart `--kind`) – funktioniert (P1) |
| Erkennung des Prozessstatus | `poll()` = `None` während des Laufs, danach Exit-Code (P2, P3) |
| Kontrolliertes Beenden | Zeile `stop` über stdin → Ende nach 33 ms, Exit-Code 0 (P3) |
| Timeout und erzwungenes Beenden | Frist 3 s überschritten → `terminate()` → Ende nach 8 ms, Exit-Code 1 (P4) |
| Elternprozess schliesst normal | Kind erkennt Ende von stdin und beendet sich selbst (P5a) |
| Elternprozess wird hart beendet | Kind erkennt Ende von stdin und beendet sich selbst (P5b) |
| Elternprozess schliesst, Kind hängt | Kind läuft **verwaist weiter**; musste von aussen beendet werden (P5c, Beobachtung) |

## Auswirkungen auf die weitere Architektur

Die beschlossene Architektur wird **nicht** geändert. Die Ergebnisse bestätigen bzw. ergänzen sie:

| Bezug | Auswirkung |
|---|---|
| P1 | Installation und Grundfunktion von `paho-mqtt` 2.2.0 und `xknx` 3.20.0 unter Python 3.14.4 nachgewiesen. **Offen bleibt** die Verbindung zu KNX Virtual (K4). |
| P2 | Paketierung als onedir-Fenster-EXE grundsätzlich machbar für alle benötigten Bibliotheken (pywebview inkl. pythonnet/WebView2, tkinter, xknx, paho-mqtt, sqlite3). Die eigentlichen Anwendungen sind noch nicht paketiert. |
| P3 | Start von Kindprozessen aus der EXE über `sys.executable` mit Betriebsart-Argument funktioniert, auch ohne Konsole. Für E9/E10 bedeutet das: Die Dozenten-EXE kann sich selbst im Simulator-Modus starten. |
| P4 (teilweise) | Der in Gesamtarchitektur 5.3 beschriebene Mechanismus (`stop` bzw. Ende von stdin, Rückfall `terminate()`) funktioniert mit einem Testprogramm. Der Nachweis mit dem Simulator folgt in AP4. |
| Gesamtarchitektur 5.3 | Das Ende von stdin wirkt als zusätzliche Absicherung: Schliesst oder stürzt die Dozenten-Anwendung ab, beenden sich reagierende Kindprozesse selbst (P5a, P5b). |
| Gesamtarchitektur 5.3 | Ein hängender Kindprozess bleibt nach Ende der Eltern-Anwendung verwaist (P5c). Die als Kann-Ziel genannte Absicherung über ein Windows-Job-Objekt bleibt relevant. |
| E12 / Online-Status | Der Last Will wird beim harten Prozessabbruch zuverlässig und schnell gesendet (184 ms, M5) – geeignet für den vorgesehenen Online-Status. |
| E13 / P6 | Die sechs DPT werden von xknx 3.20.0 unterstützt. 5.001 und 5.003 runden auf die 8-Bit-Auflösung (z. B. 180° → 181°); Wertübersetzungen und Tests in AP3/AP7 müssen das berücksichtigen. |

## Offene technische Risiken

| Risiko | Bezug |
|---|---|
| Verbindung zu KNX Virtual unter `127.0.0.1:3671` nicht getestet (KNX Virtual nicht verfügbar); wird auf einem Team-PC nachgeholt | K4, P1 |
| Eigentliche Anwendungen noch nicht paketiert (nur Testprogramme) | P2 |
| EXE auf anderen PCs nicht getestet (WebView2-Runtime, Virenscanner, SmartScreen ohne Code-Signatur) | E10 |
| **Verwaiste Kindprozesse:** Reagiert ein Simulator nicht mehr auf stdin (hängt) und wird die Dozenten-Anwendung beendet oder stürzt ab, läuft der Simulator-Prozess weiter (P5c). Er belegt Ressourcen, sendet weiter MQTT-Daten und blockiert einen Neustart desselben Teams, bis er von Hand beendet wird. Reagierende Prozesse beenden sich dagegen selbst (P5a, P5b). Mögliche Gegenmassnahme: Windows-Job-Objekt (Kann-Ziel), Erkennung verwaister Prozesse beim Start der Dozenten-Anwendung | P5c, P4 |
| Rundung bei DPT 5.003 (≈ 1,41°) und 5.001 (≈ 0,39 %) – in AP3 und AP7 zu berücksichtigen | P6 |
| Stopp über stdin mit dem echten Simulator noch nicht nachgewiesen | P4 |
| Ressourcenbedarf von 10 Simulator-Prozessen nicht gemessen | P8 |

## Hinweise

- Paketversionen: nach Freigabe fixiert (siehe «Verbindliche Paketversionen»).
- Der Build-Ordner `%TEMP%\ap14_build\` (Test-EXE und Build-Protokolle) bleibt zur Kontrolle
  erhalten und kann mit `exe_test.py --aufraeumen` gelöscht werden.
- Um K4 nachzuholen: KNX Virtual starten und `tests\ap1_4\knx_test.py` erneut ausführen.

## Kontrollprüfungen

| Prüfung | Ergebnis |
|---|---|
| SHA-256 der vier Originaldateien | unverändert |
| Build- und Cache-Reste im Projekt (`build/`, `dist/`, `*.spec`, `__pycache__`, `*.pyc`) | keine |
| Python-Version der venv | unverändert 3.14.4 |
| Installation ausserhalb der venv | keine |
| Retained Testnachricht auf dem Broker | gelöscht |
| Änderungen an Architektur-Dokumenten | keine |

## Änderungen an bestehenden Dateien

- Während der Durchführung: keine. Neu waren nur die Testdateien unter `tests/ap1_4/` und dieses Protokoll.
- Nach Freigabe (Abschlusskorrektur): `requirements.txt` (`paho-mqtt==2.2.0`, `xknx==3.20.0`,
  Kopfkommentar) und `requirements-dev.txt` (`pyinstaller==6.22.3`, Kopfkommentar).
  Danach `pip check`: keine Konflikte; keine Installation, kein Versionswechsel.

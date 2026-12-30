# Nachweise AP13: Test mit zweitem Rechner (Szenario L, 30.12.2026)

| | |
|---|---|
| **Stand** | 30.12.2026: Zweitrechner-Test Szenario L (lokales WLAN) durchgeführt; Nachweise anonymisiert übernommen (F-9b); lokaler Nachweis der Korrektur F-9c anonymisiert ergänzt (F-7, Abschnitt 7); nicht committet |
| **Testplan** | [Testplan_Zwei_Rechner.md](../../../../planung/Testplan_Zwei_Rechner.md), Ablauf nach [Zweitrechner_Startanleitung.md](../../../../planung/Zweitrechner_Startanleitung.md) |
| **Protokoll** | [AP13_team_mapping_editor.md](../../../AP13_team_mapping_editor.md), Kapitel 6e (Zweitrechner-Test, nachgeführt am 30.12.2026) |
| **Originale** | Rechner 1: `%LOCALAPPDATA%\Temp\transferarbeit_zr\nachweise\` und `…\broker\mosquitto.log`; Rechner 2: per USB nach `%LOCALAPPDATA%\Temp\transferarbeit_zr\rechner2_nachweise\` kopiert (17 Dateien, Prüfsummen gleich wie auf dem USB-Stick); ausserhalb des Repositorys, nicht versioniert, unverändert |
| **Status AP13** | AP13: formell abgenommen mit dokumentierten Restpunkten und Einschränkungen am 30.12.2026 (Entscheid F-3). |

## 1. Testaufbau

| Rolle | Angaben |
|---|---|
| Rechner 1 (Lehrperson) | Test-Broker Mosquitto 2.1.4 (vom Skript `scripts/zr_rechner1.ps1` gestartet, nicht der Windows-Dienst), Mitschnitt mit `mosquitto_sub`, Befehle mit `mosquitto_pub`, Dozenten-Anwendung `dozent.exe` mit separater Test-Datenbank; WLAN, IP-Adresse 192.168.0.27, Netzwerkprofil «Öffentlich» (E-ZR-1) |
| Rechner 2 (Team 1) | `bridge.exe`, `editor.exe` und KNX Virtual; IP-Adresse 192.168.0.23 |
| Netz | gemeinsames privates WLAN; eingehend nur TCP 1883 von 192.168.0.23 zum Programm `mosquitto.exe` (temporäre Firewall-Regel, durch den Auftraggeber angelegt und nach dem Test entfernt) |
| KNX | KNX Virtual auf Rechner 2, ein Tunnel (G1); Kanal D7/ch1, Gruppenadressen 0/0/1 (Schalten) und 0/0/2 (Status), DPT 1.001 |

**Rechner 2** war eine virtuelle Maschine auf einem separaten, externen Notebook (Intel Pentium Gold) und lief nicht
auf Rechner 1 (vom Auftraggeber am 30.12.2026 bestätigt). Die Virtualisierungssoftware ist **nicht dokumentiert**.

Technische Befunde, ohne weitere Schlüsse:

- Die Nachweise beider Rechner weisen denselben Computernamen aus (in den Dateien durch `<COMPUTER>` ersetzt).
- Rechner 2 meldet als Netzwerkadapter einen anderen Namen als Rechner 1 (in den Dateien durch `<WLAN-ADAPTER>`
  ersetzt). Auf eine bestimmte Adaptertechnik lässt sich daraus nicht schliessen.
- Die Uhr von Rechner 2 ging gegenüber Rechner 1 um **6,4 bis 6,5 s** nach (gemessen über `bridge.log` und Broker-Log in
  ZR-10 und ZR-11). Die Ursache ist ungeklärt; ein Zusammenhang mit der VM ist lediglich möglich.

## 2. Ergebnisse je Testfall

Zeiten nach der Uhr von Rechner 1, wenn nicht anders angegeben.

| Testfall | Ergebnis | Nachweise |
|---|---|---|
| ZR-0, ZR-1 | bestanden: EXE-Prüfsummen auf Rechner 2 «OK», TCP 1883 von Rechner 2 erreichbar | `rechner2/rechner2_pruefen_*.txt` |
| ZR-2 | nicht nachgewiesen: kein Testnachweis; die ursprüngliche VM ist gelöscht, eine neue VM und ein Ersatztest sind nicht freigegeben (Entscheid des Auftraggebers vom 30.12.2026) | – |
| ZR-3, ZR-4 | bestanden: Bridge verbunden, `online`, Abo `/set`; Anzeige «Team 1 · Bridge online» | `rechner1/broker_auszug_20261230.txt`, `rechner1/zr3_*`, `rechner2/bildschirmfoto_bridge_*.png` |
| ZR-5, ZR-6 | bestanden: MQTT → KNX und KNX → MQTT, auch direkte Schaltungen in KNX Virtual; Anzeige im Reiter «Zustände» | `rechner1/zr3_zr6_*`, `rechner1/zr6_*.png`, Mitschnitte |
| ZR-7 | bestanden: Zuordnung deaktiviert → Abo entfernt, kein Telegramm; wieder aktiviert → Abo erneuert | `rechner1/zr7_auszug_*.txt` |
| ZR-8 | bestanden: Bridge beendet → `offline` und DISCONNECT; Neustart → wieder verbunden | `rechner1/zr8_auszug_*.txt`, `rechner1/zr8_korrektur_*.txt` |
| ZR-9 | bestanden: Neustart von Rechner 2; Teamdateien vor und nach dem Neustart gleich | `rechner1/zr9_auszug_*.txt`, `rechner2/pruefsummen_vor_zr9_*`, `…_nach_neustart_*` |
| ZR-10 | bestanden: Test-Broker hart beendet und neu gestartet; Bridge und Dozenten-Anwendung ohne Eingriff wieder verbunden, keine Nachlieferung; danach je ein Telegramm für `ON` und `OFF` | `rechner1/zr10_auszug_*.txt`, `rechner1/zr10_zr11_ergaenzung_*.txt` |
| ZR-11 | bestanden mit Befund (Entscheid Auftraggeber 30.12.2026): kurzer Netzwerkunterbruch; Bridge ohne Eingriff wieder verbunden | `rechner1/zr11_auszug_*.txt`, `rechner1/zr10_zr11_ergaenzung_*.txt`, `rechner2/teamordner_20261230-115257/bridge.log` |
| ZR-12 | bestanden: Netzwerkunterbruch 100,2 s; Broker trennt nach 45 s (`exceeded timeout`), `offline` in der Dozenten-Anwendung; ohne Eingriff wieder verbunden, kein Telegramm beim Wiederverbinden; danach `ON` mit Rückmeldung nach 144 ms | `rechner1/zr12_auszug_*.txt`, `rechner1/zr12_*.png` |
| ZR-13 | ausgenommen (Szenario I, Internet; E-ZR-5) | – |
| ZR-14 | gemessen: 10 Befehle; im MQTT-Mitschnitt auf Rechner 1 je eine `/set`- und eine `/status`-Zeile, Set → Status 75 bis 130 ms, Mittel 101,5 ms. Angabe des Auftraggebers: Der KNX-Monitor der Bridge auf Rechner 2 zeigte 10 ausgehende Telegramme auf 0/0/1. Ein unabhängiger Busmonitor wurde nicht verwendet; Telegramme auf Busebene sind damit nicht nachgewiesen | `rechner1/zr14_laufzeit_*.txt`, `rechner1/zr14_ergaenzung_*.txt` |
| ZR-15 | bestanden: Import und Export der Teamdatei auf Rechner 1; Teamdateien auf Rechner 2 vorher und nachher gleich | `rechner1/zr15_auszug_*.txt`, `rechner2/pruefsummen_vor_zr15_*`, `…_nach_zr15_*` |
| ZR-16 | bestanden: Testprozesse beendet, Port 1883 frei, Firewall-Regel entfernt; Teamdateien «nachher» gleich wie alle früheren Stände. Mosquitto-Dienst und Netzwerkprofil nach dem Test: **keine eigene Nachweisdatei**, daher nicht belegt (Prüfung am 30.12.2026 um 12:12 auf Rechner 1 nur im AP13-Protokoll 6e.6 vermerkt; die Vorprüfung zeigt nur den Zustand vor dem Test); als dokumentierte Einschränkung akzeptiert (Entscheid des Auftraggebers vom 30.12.2026) | `rechner1/rechner1_aufraeumen_*.txt`, `rechner2/pruefsummen_nachher_*`, `rechner2/teamordner_20261230-120952/` |

Einordnung und Befunde:

- **ZR-14:** Die Laufzeiten sind Messwerte dieser Testumgebung (Rechner 2 als VM auf dem genannten Notebook, WLAN). Sie
  sind keine allgemeine Leistungsangabe.
- **ZR-11 und ZR-12:** Der Netzwerkunterbruch wurde durch Ausschalten der Netzwerkverbindung **innerhalb der VM**
  erzeugt.
- **ZR-11, Befund:** Schon ein kurzer Unterbruch kann am Broker zu einer Zeitüberschreitung mit `offline` führen
  (rund 11 s), je nachdem, ob ein Keepalive in den Unterbruch fällt. Die Bridge erkannte den Abbruch erst nach dem
  Broker. Die notierten Aus- und Einschaltzeiten liegen rund 20 s nach dem Abbruch im `bridge.log`; die genaue
  Zuordnung ist nicht belegt (vermutlich später notiert). In ZR-12 wurden deshalb Zeitmarken mit `Get-Date` genommen.
- **ZR-15, Vorkommnis:** Der Dialog «Speichern unter» der Dozenten-Anwendung übernahm den per Automatisierung
  gesetzten Pfad nicht und speicherte den Export in einem Ordner des Benutzers ausserhalb des Projekts. Die Datei
  wurde nach `…\transferarbeit_zr\zr15\` kopiert und am Fehlort nach Prüfsummenvergleich und Freigabe gelöscht.
- **Skript `zr_rechner2.ps1`:** Beim Aufruf mit `-File` blieb unter Windows PowerShell 5.1 der Standardwert von
  `-Ordner` leer; im Test wurde deshalb immer `-Ordner` angegeben. Korrigiert nach dem Test (F-9c, lokal geprüft).
- **Dozenten-Anwendung:** Sie lief mit separater Test-Datenbank (`--db`). Ihr Protokoll
  `%LOCALAPPDATA%\Transferarbeit-GA\dozent\dozent.log` besteht weiterhin und wurde durch den Testbetrieb ergänzt; es
  ist nicht Teil dieser Ablage.
- **Rechner 2 nicht aufgeräumt, VM wird nach dem Test gelöscht (Entscheid Auftraggeber 30.12.2026).**

## 3. Inhalt

| Pfad | Inhalt |
|---|---|
| `rechner1/rechner1_vorpruefung_*.txt` | Vorprüfung Rechner 1: Adressen, Netzwerkprofil, Mosquitto, Firewall-Regel |
| `rechner1/mitschnitt_team1_20261230-101618.txt` | Mitschnitt `B-TGA-23-T-a/team1/#` bis zum Broker-Neustart in ZR-10 (Zeit mit Bruchteil, Kennzeichen retained) |
| `rechner1/mitschnitt_team1_20261230-112945.txt` | Mitschnitt nach dem Broker-Neustart bis zum Ende (ZR-10 bis ZR-16) |
| `rechner1/gesendet.txt` | alle mit `zr_rechner1.ps1 senden` gesendeten Befehle mit Zeitpunkt und Rückgabewert |
| `rechner1/zr*_auszug_*.txt`, `rechner1/zr*_ergaenzung_*.txt`, `rechner1/zr8_korrektur_*.txt` | Auswertungen je Testfall mit den massgebenden Log- und Mitschnittzeilen; Ergänzungen und Korrektur ergänzen, ohne die Auszüge zu ändern |
| `rechner1/zr3_*.png`, `rechner1/zr6_*.png`, `rechner1/zr12_*.png` | Bildschirmfotos des Reiters «Zustände» der Dozenten-Anwendung |
| `rechner1/rechner1_aufraeumen_*.txt` | Aufräumen Rechner 1 vor und nach dem Entfernen der Firewall-Regel (ZR-16) |
| `rechner1/broker_auszug_20261230.txt` | Auszug aus dem Broker-Log (siehe Abschnitt 5) |
| `rechner2/rechner2_pruefen_*.txt` | `zr_rechner2.ps1 pruefen`: EXE-Prüfsummen, Adressen, KNX-Port, Teamordner, Erreichbarkeit TCP 1883 |
| `rechner2/pruefsummen_*.txt` | SHA-256 der Teamdateien vor ZR-9, nach dem Neustart, vor und nach ZR-15 und am Ende |
| `rechner2/bildschirmfoto_bridge_20261230-105951.png` | Fenster der `bridge.exe` nach dem Neustart in ZR-9 (MQTT und KNX verbunden); Originalname `Screenshot 2026-12-30 105951_bridge.png` |
| `rechner2/teamordner_20261230-115257/` | mit `sammeln` kopierter Teamordner nach ZR-11 (`bridge.log` mit Uhr von Rechner 2) |
| `rechner2/teamordner_20261230-120952/` | mit `sammeln` kopierter Teamordner am Ende, nach dem Beenden der Bridge |
| `f9c/f9c_pruefung.ps1`, `f9c/f9c_pruefung_ergebnis.txt` | lokaler Nachweis der Korrektur F-9c von `scripts/zr_rechner2.ps1`: Prüfskript und Ergebnisprotokoll (Abschnitt 7) |
| `SHA256SUMS.txt` | SHA-256 aller Dateien dieser Ablage ausser `LIESMICH.md` und `SHA256SUMS.txt`, bezogen auf die übernommenen (anonymisierten) Fassungen |

Nicht übernommen: `mitschnitt.pid`, die Broker-Konfiguration, die Sicherungskopien des Broker-Logs vor ZR-10, das
vollständige Broker-Log, die exportierten Teamdateien von ZR-15 und die Test-Datenbank.

## 4. Anonymisierung

Ersetzt wurden in dieser Reihenfolge, mit exakter Gross- und Kleinschreibung, nur diese Zeichenfolgen:

| Ersetzt durch | Bedeutung |
|---|---|
| `C:\Users\<BENUTZER>` | Benutzerprofil von Rechner 1 und von Rechner 2 |
| `<COMPUTER>` | Computername (bei beiden Rechnern gleich) |
| `<WLAN-PROFIL>` | Name des WLAN-Profils von Rechner 1 |
| `<WLAN-ADAPTER>` | Name des Netzwerkadapters von Rechner 2 |

In den veränderten Dateien sind Kodierung (UTF-8 mit BOM bzw. UTF-16 LE), Zeilenenden und alle übrigen Zeichen
unverändert; die Zeilenzahl ist gleich. Alle anderen Dateien sind byte-genau übernommen. Die sechs Bildschirmfotos
wurden gesichtet: Sie zeigen nur die Anwendungsfenster, ohne Benutzernamen, Pfade oder Taskleiste, und sind
unverändert. Der Hinweis «Teamkopie … exportiert als …» im Bild `zr12_online_*.png` nennt nur einen Dateinamen.

Veränderte Dateien mit der Prüfsumme des Originals:

| Datei | Original | SHA-256 Original | Ersetzungen |
|---|---|---|---|
| `rechner1/rechner1_vorpruefung_20261230-094608.txt` | gleicher Name | `c91c125aeb6c50f1ac9b1ea4c470a331ce28cadeb7e883bee8a523f6d3952b8f` | `<COMPUTER>` 1, `<WLAN-PROFIL>` 1 |
| `rechner1/zr7_auszug_20261230-103149.txt` | gleicher Name | `ac0b3fbe7ee7f43d3d8264528be2bbc3979ee72eb3b0a7acb3e1d9d268ba5473` | `<BENUTZER>` 2 |
| `rechner1/zr8_auszug_20261230-103717.txt` | gleicher Name | `c85eb2c5855ed42e57ea3a09d219499f33e509e628f90a7a70c9e8d3669c1ebb` | `<BENUTZER>` 2 |
| `rechner1/zr9_auszug_20261230-110407.txt` | gleicher Name | `77b03f267c772fd04107a1b1eeffedc3d6bc52f7276a62cb8aa76dbf6b835519` | `<BENUTZER>` 2, `<WLAN-ADAPTER>` 1 |
| `rechner1/zr15_auszug_20261230-112313.txt` | gleicher Name | `885bc46c651ebf854223db886367531b325517b4a968f254329d45d3671497c4` | `<BENUTZER>` 1 |
| `rechner1/zr10_auszug_20261230-113154.txt` | gleicher Name | `1177e74d6aecb7be9d66a12f5f5ee88e10453f5e19786a0e09a23e5aa3d5109f` | `<BENUTZER>` 1 |
| `rechner2/pruefsummen_vor_zr9_20261230-104717.txt` | gleicher Name | `b82a3998ca598cc7aa46b7be9f1cd11cbe32684496b9b9ceba6098f3123ef2ed` | `<BENUTZER>` 1 |
| `rechner2/pruefsummen_nach_neustart_20261230-110201.txt` | gleicher Name | `f1c9bfdcfef74df762a4dae6fd42764cfca2f7d158afc49768adf053855f6679` | `<BENUTZER>` 1 |
| `rechner2/pruefsummen_vor_zr15_20261230-111534.txt` | gleicher Name | `13d256fbe51a2135a91345bd42b4a94104c6820ab87bf89c24d7ddd4cdd443e2` | `<BENUTZER>` 1 |
| `rechner2/pruefsummen_nach_zr15_20261230-112218.txt` | gleicher Name | `819b94113fa68e70de2551d0f6ef31379750620ea14e25331575fd0e7c0c85ae` | `<BENUTZER>` 1 |
| `rechner2/pruefsummen_nachher_20261230-120904.txt` | gleicher Name | `cc1cd88c60f9b5cf0d503000cf0167a9d95abb723e1f2f714f39c269dd790318` | `<BENUTZER>` 1 |
| `rechner2/rechner2_pruefen_20261230-095911.txt` | gleicher Name | `f1338075a6ae36a8daf19d86f599918df51b7fb9135cc16c23cd4c8079639ad7` | `<BENUTZER>` 1, `<COMPUTER>` 1, `<WLAN-ADAPTER>` 1 |
| `rechner2/rechner2_pruefen_20261230-100403.txt` | gleicher Name | `d14e136c22e14cc77677c52a245d11e01cd29c90f0848deda813cf7458176918` | `<BENUTZER>` 1, `<COMPUTER>` 1, `<WLAN-ADAPTER>` 2 |
| `rechner2/rechner2_pruefen_20261230-105354.txt` | gleicher Name | `f1b62b80cdc327539debbbeff0fe57d48b96ea20e81a5fcd500dc55a36ae0f4a` | `<BENUTZER>` 1, `<COMPUTER>` 1, `<WLAN-ADAPTER>` 2 |
| `f9c/f9c_pruefung_ergebnis.txt` | `f9c_pruefung_ergebnis.txt` (Arbeitsordner, ausserhalb des Repositorys) | `71de39d75f49699ebe7aa0c56cb4f37b0e761befd98de32192dddb3096e80343` | `<BENUTZER>` 7, `<COMPUTER>` 2 |
| `f9c/f9c_pruefung.ps1` | `f9c_pruefung.ps1` (Arbeitsordner, ausserhalb des Repositorys) | `08fba1bf7e0646a4e77578d30528aa4e1e82aeca915bf4ab440119a7f8769bc7` | `<BENUTZER>` 2 (davon einmal in der Schreibweise `c:\Users\<BENUTZER>` mit kleinem Laufwerksbuchstaben, wie im Original) |

Besonderheit `rechner1/gesendet.txt`: Die ersten 16 Zeilen sind UTF-16 LE, die letzte Zeile (`ON` von 12:06:55.383,
ZR-12) wurde aus einer anderen Shell-Sitzung als ASCII angehängt. Die Datei ist byte-genau übernommen; inhaltlich
stimmt die letzte Zeile mit `rechner1/zr12_auszug_*.txt` überein.

## 5. Auszug aus dem Broker-Log

`rechner1/broker_auszug_20261230.txt` ist neu erstellt aus dem vollständigen Broker-Log (1344 Zeilen, SHA-256
`b182fb25ed3d0deeb50ec5cc3f3677632e8d4743f6b8d9b1183ffb9d8d595ec9`, ausserhalb des Repositorys). Jede Zeile trägt
ihre Zeilennummer im Original.

- **Teil A:** Ereignisse: Start des Brokers (zweimal, zweiter Start in ZR-10), Verbindungen, Trennungen mit Grund,
  Will-Angaben, Abos und Abbestellungen.
- **Teil B:** alle Zeilen ohne Keepalive (PINGREQ/PINGRESP), chronologisch.
- **Teil C:** Keepalive der Bridge in den Zeitfenstern von ZR-11 (11:46:30 bis 11:48:20) und ZR-12 (12:03:00 bis
  12:06:20), als Beleg für die Zeitüberschreitung.

Weggelassen sind die übrigen 874 Keepalive-Zeilen. Anonymisiert ist nur der Benutzerpfad in «Config loaded from».
Die Zeitstempel des Brokers haben Sekundenauflösung und folgen der Uhr von Rechner 1.

## 6. Hinweis zu den Zeilenenden

Für diese Ablage gilt die bestehende Regel `docs/arbeitspakete/nachweise/AP13/** -text` in `.gitattributes`. Git
übernimmt die Dateien damit byte-genau, auch die Dateien in UTF-16 und mit CRLF.

## 7. Korrektur F-9c von `scripts/zr_rechner2.ps1` (lokaler Nachweis, F-7)

**Zweck der Korrektur:** Beim Aufruf mit `-File` blieb unter Windows PowerShell 5.1 der Standardwert von `-Ordner`
(Ordner des Skripts) leer; im Zweitrechner-Test wurde deshalb immer `-Ordner` angegeben (AP13-Protokoll Kapitel 6e.5).
Seit der Korrektur wird der Standardwert erst im Skriptkörper gesetzt.

**Lokaler Testumfang** (`f9c/f9c_pruefung.ps1`, Ergebnis `f9c/f9c_pruefung_ergebnis.txt`, 30.12.2026 12:20 Uhr,
Testrechner = Rechner 1):
- Nachgebildeter Übergabeordner in einem Arbeitsordner: Kopie des korrigierten Skripts, **Platzhalter-EXE**
  (`bridge.exe` und `editor.exe` enthalten nur den Text «platzhalter …») mit passender `SHA256SUMS_exe.txt`, ein
  Teamordner mit Testinhalt (`bridge.json`, `team_mapping.json`, `bridge.log`) unter einem eigenen Basisordner
  (`-Konfig`).
- Aufruf jeweils mit `powershell -NoProfile -ExecutionPolicy Bypass -File`, Arbeitsordner bewusst nicht der
  Skriptordner (`%TEMP%`).

**Ausgeführte Prüfungen und Ergebnis:**

| Lauf | Aufruf | Ergebnis laut Protokoll |
|---|---|---|
| P1 | `pruefen` ohne `-Ordner` (Fall, der vor der Korrektur fehlschlug) | Exit-Code 0; Prüfsummen der beiden Platzhalter-EXE «OK»; Ergebnisdatei im Übergabeordner unter `nachweise\` gespeichert |
| P2 | `pruefsummen` ohne `-Ordner` | Exit-Code 0; SHA-256 der Teamdateien ausgegeben |
| P3 | `sammeln` ohne `-Ordner` | Exit-Code 0; drei Teamdateien in den Übergabeordner unter `nachweise\teamordner_…` kopiert |
| P4 | `pruefen` mit `-Ordner` (bisheriger Umweg) | Exit-Code 0; Prüfsummen «OK» |
| P5 | `pruefsummen` mit `-Ordner` auf einen anderen Ordner | Exit-Code 0; Ergebnisdatei im angegebenen Ordner |

Zusätzlich laut Protokoll: alle Ergebnisdateien liegen im Übergabeordner bzw. im mit `-Ordner` angegebenen Ordner;
im Arbeitsordner `%TEMP%` wurde kein Ordner `nachweise` angelegt («False»); der Teamordner ist unverändert (gleiche
Grössen).

**Grenzen:**
- Nur lokal auf dem Testrechner geprüft; **kein Test auf Rechner 2**. Die korrigierte Fassung wurde dort nicht
  eingesetzt; die Kopie im Übergabeordner und die Fassung auf Rechner 2 waren die alte Fassung (AP13-Protokoll 6e.5).
  Die VM von Rechner 2 ist inzwischen gelöscht.
- **Kein Netzwerk- und kein Bridge-Test:** Es wurden nur die Teilbefehle `pruefen`, `pruefsummen` und `sammeln`
  ausgeführt, mit **Platzhalter-EXE** statt der echten Programme; keine Verbindung zum Broker, kein KNX
  (UDP 3671 «nein»).
- Die im Protokoll gezeigte IP-Adresse ist die des Testrechners.
- Die alte Skriptfassung vor der Korrektur ist nicht Teil dieser Ablage.

# AP12 – Konzept: Installations- und Bedienungsdokumentation (AP12-0)

| | |
|---|---|
| **Datum** | 09.12.2026 |
| **Status** | AP12-0 (Gliederung) erstellt; AP12-1 (erste Installationsanleitung) als Entwurf erstellt: [installation.md](../bedienung/installation.md). Freigabe: «Folgeauftrag – Dokumentation vorbereiten und Restarbeiten weiterführen» (09.12.2026, Teil B). **Nachtrag 09.12.2026** (Folgeauftrag «AP12-1b und Dokumentationsarbeiten fortsetzen»): AP12-1b durchgeführt, AP12-2 als Entwurf begonnen, Drehbuch AP12-4 erstellt; Protokoll [AP12_dokumentation.md](AP12_dokumentation.md). **Nachtrag 11.12.2026:** Stand der Schritte in Kapitel 7; Kapitel 2 zeigt die ursprüngliche Planung. Abschluss und Abnahme offen |
| **Grundlagen** | [Restarbeitsplanung](../planung/Restarbeitsplanung_Abschluss_Transferarbeit.md), Kapitel 6; Plan [AP2.1](AP2.1_architektur.md) (AP12, Muss, 0,50 AT) |
| **Plan / Restschätzung / Ist** | 0,50 AT / 1,0–1,5 AT / **noch nicht erfasst** |

## 1. Ziel

Eine Lehrperson kann Dozenten-PC und Team-PCs nach der Dokumentation einrichten, betreiben, aktualisieren und
wiederherstellen und kennt die Grenzen der Lösung. Bestehende Anleitungen werden weiterverwendet und verlinkt, nicht
kopiert.

## 2. Gliederung der Gesamtdokumentation

| Teil | Datei | Stand | Inhalt / geplante Ergänzung | Schritt |
|---|---|---|---|---|
| Einstieg | `README.md` | vorhanden | Projektstand, Kurzstart; künftig Verweis auf die Installationsanleitung statt eigener Installationsschritte; venv-Pfad, «Entwurf» bei den Requirements, pytest-Hinweis bereinigen | AP12-5 |
| **Installation** | `docs/bedienung/installation.md` | **neu, Entwurf** | Rollen der Rechner, Systemvoraussetzungen und Versionen, Installation, Prüfung, Start, Beenden, Ablageorte, Sicherung, Wiederherstellung, Update, Deinstallation, offene Verifikationen | AP12-1 (Entwurf erledigt), Verifikation AP12-1b |
| Bedienung Dozenten-Anwendung | `docs/bedienung/dozent.md` | vorhanden (Stand AP8); OA-3-Hinweis und Verweise ergänzt 09.12.2026 | Bildschirmaufnahmen; Verweis auf die Installationsanleitung; Hinweis OA-3; Prüfung auf den Stand nach AP11 | AP12-2, AP12-4 |
| Bedienung Bridge | `docs/bedienung/bridge.md` | vorhanden; Hinweise `basis`, G1/E1 und Verweise ergänzt 09.12.2026 | Bildschirmaufnahmen; Hinweise `basis` (AP7.7-OP-3), G1 «ein Tunnel je KNX Virtual», Einzelinstanz je PC (AP7.7-OP-4); Ergebnis S4 | AP12-2, AP12-4 |
| Bekannte Einschränkungen | eigene Datei `docs/bedienung/einschraenkungen.md`; Kurzfassung in `installation.md` Kapitel 8 | **Entwurf erstellt 09.12.2026** | vollständige Liste: G1, E1, V-AP9-8, P6, F2/F3, AP7.7-OP-3/-4, OA-3, AP6 A7, AP7.5-Schulden, S4-Befunde | AP12-2 |
| Testmaterial | `config/test/LIESMICH.md` | vorhanden | nur verlinken (geschützter Bereich `config/`) | – |
| Tests | `tests/LIESMICH.md` | vorhanden | nur verlinken; nach AP11 Stand-Zeile | AP11 |
| Protokollnachtrag | `AP7_7_mehrteambetrieb.md`, Kapitel 10.6 | veraltet | Nachtrag: AP7.7 ist gepusht (`e8f95fe`) | AP12-5 |
| Entscheidungsprotokoll | `docs/architektur/entscheidungsprotokoll.md` | nicht nachgeführt | E14 als überholt kennzeichnen, Budgetbasis ab 05.12.2026 nennen, S1–S6 zusammenfassen; keine neuen Entscheide | AP12-5 |
| AP12-Protokoll | `docs/arbeitspakete/AP12_dokumentation.md` | **angelegt 09.12.2026** (in Arbeit) | Ergebnis, Verifikationen, Abnahme | AP12-6 |

## 3. Systemvoraussetzungen und Versionen (Übersicht)

Massgeblich ist [installation.md](../bedienung/installation.md), Kapitel 2. Ermittelt am 09.12.2026 auf dem
Testrechner [Beleg]:

- Windows 11 Home;
- Python 3.14.10, Tk 9.0, SQLite 3.50.4;
- festgelegt: paho-mqtt 2.2.0, xknx 3.20.0, pywebview 6.2.1; nicht festgelegt, aber vorhanden: pythonnet 3.2.1,
  pyinstaller 6.22.3 (nur Entwicklung);
- WebView2 Runtime 158.0.4370.61;
- Mosquitto 2.1.4.

Nicht dokumentiert: Versionen von KNX Virtual und ETS6.

## 4. Fehlende Bildschirmaufnahmen

Einheitlich bei **100 %** Skalierung, Testdaten wie in der S4-Prüfumgebung. Automatisiert erstellbar über UI
Automation wie in AP9; Sichtfreigabe durch den Auftraggeber. Ablage `docs/bedienung/bilder/` (E-R-13 entschieden
09.12.2026); Drehbuch in [bilder/LIESMICH.md](../bedienung/bilder/LIESMICH.md).

| Nr. | Anwendung | Inhalt | Für |
|---|---|---|---|
| BA-1 | Dozent | Reiter «Mappings», Übersicht Vorlagen und Teamkopien | dozent.md 4.2 |
| BA-2 | Dozent | Vorlage bearbeiten (Editor mit einer Zuordnung) | dozent.md 4.3 |
| BA-3 | Dozent | Vorlage an Teams zuweisen (Vorschau, Bestätigung) | dozent.md 4.5 |
| BA-4 | Dozent | Import einer JSON-Datei (Vorschau) | dozent.md 4.6 |
| BA-5 | Dozent | Teamkopie bearbeiten | dozent.md 4.4 |
| BA-6 | Dozent | Reiter «Simulatoren» mit Broker-Formular und laufenden Simulatoren | dozent.md 3, 5 |
| BA-7 | Dozent | Reiter «MQTT-Monitor» mit Nachrichten | dozent.md 6 |
| BA-8 | Dozent | Reiter «Zustände» mit Bridge online und Werten | dozent.md 7 |
| BA-9 | Bridge | Statusbereich und Reiter «Zuordnungen» | bridge.md 7.1, 7.2 |
| BA-10 | Bridge | Rückfrage nach «Mapping-Datei übernehmen …» | bridge.md 7.3 |
| BA-11 | Bridge | Reiter «KNX-Monitor» mit Telegrammen (nur mit KNX Virtual, **ein** Tunnel) | bridge.md 7.4 |
| BA-12 | Bridge | Reiter «Diagnose» | bridge.md 7.5 |

BA-8 und BA-11 brauchen KNX Virtual mit einem Tunnel. Die übrigen gehen ohne KNX. Vorhandene AP9-Aufnahmen
(`nachweise/AP9/bilder/`) sind Nachweise bei 150 % und werden nicht als Anleitungsbilder verwendet.

## 5. Manuelle Nachweise und Verifikationen

| Nr. | Nachweis | Mitwirkung | Bezug |
|---|---|---|---|
| IV-1 bis IV-10 | Verifikationen der Installationsanleitung | siehe installation.md Kapitel 9 | AP12-1b |
| MN-1 | Sichtfreigabe der Bildschirmaufnahmen BA-1 bis BA-12 | Auftraggeber | AP12-4 |
| MN-2 | Ergebnis des S4/OA-4-Prüftermins für die Einschränkungsliste | Auftraggeber (Prüftermin) | AP12-2 |
| MN-3 | Lesbarkeitsprüfung der Anleitung durch eine Lehrperson (optional) | Auftraggeber | AP12-6 |

## 6. Abnahmekriterien

Übernommen aus der Restarbeitsplanung, Kapitel 6.1: V-AP12-1 bis V-AP12-7.

## 7. Aufgabenstand

| Schritt | Inhalt | Stand |
|---|---|---|
| AP12-0 | Gliederung | **erledigt** (dieses Dokument) |
| AP12-1 | Installationsanleitung | **inhaltlich vollständig** (11.12.2026); erledigt IV-3, IV-4, IV-9 (Dateiebene); offen IV-1, IV-2, IV-5 bis IV-8, IV-10 |
| AP12-1b | Installationsprobe in neuer venv (IV-3, IV-4) | **durchgeführt 09.12.2026**: 1335 Tests grün, GUI-Selbsttest 103/103; Befund B-1 (mittelbare Pakete) |
| AP12-2 | Bedienung ergänzen, Einschränkungsliste | **inhaltlich vollständig** (11.12.2026), nach AP11 abgeglichen; Durchsicht nach S4 offen |
| AP12-3 | Update und Wiederherstellung | **erledigt auf Dateiebene** (11.12.2026, IV-9); Sichtprüfung offen |
| AP12-4 | Bildschirmaufnahmen | Aufnahmeaufträge bereit; Aufnahmen offen (manuell) |
| AP12-5 | README, Requirements, AP7.7 Kap. 10.6, Entscheidungsprotokoll | **erledigt** (11.12.2026); der Inhalt der `requirements*.txt` blieb unverändert |
| AP12-6 | Durchsicht, Protokoll | zuletzt |

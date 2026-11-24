# Testmaterial: KNX-Virtual-Testanlage

**Ausschliesslich Testmaterial (Ebene A, Testkonfiguration) – kein Projektstandard.**

| | |
|---|---|
| **Datei** | `KNX Virtual Schalter.knxproj` |
| **Grösse** | 132 004 Bytes |
| **SHA-256** | `f24b546c909027acc7635f65664ad669591d2ca2b562be7e075c159930c1b4b2` |
| **Abgelegt** | 23.11.2026 |
| **Herkunft** | Kopie des ETS-Projekts der KNX-Virtual-Testanlage, für die KNX-Virtual-Tests bereitgestellt |
| **Grundlage** | Detailkonzept AP7.0c (Kapitel 0, 9; Entscheide F7, F-E, O-8), Entscheidungsprotokoll E20, E27, E30 |
| **Erstellt** | 24.11.2026, AP7.1 Schritt C6 |

## Zweck

Das ETS-Projekt dient als Testmaterial für die Entwicklung und Prüfung der **generischen KNX-MQTT-Bridge**
mit KNX Virtual. Es bildet die Testanlage nach, auf die sich die Original-Bridge bezieht; die Funktionen der
Original-Bridge werden damit als Testprofil geprüft.

## Kein Standard

- Das ETS-Projekt ist eine **Testkonfiguration** und **kein verbindlicher Standard**.
- Die darin enthaltenen Gruppenadressen und DPT-Zuordnungen gelten **nur für diese Testanlage**.
- Künftige Standards (Adressen, Topics, Befehlswörter, Zuordnungen der Lernplattform) werden separat durch den
  Projektverantwortlichen festgelegt (Entscheidungsprotokoll E20).
- Studentenspezifische Gruppenadressen und MQTT-Topics dürfen **nicht** aus diesem Testprojekt abgeleitet oder
  im Programm fest hinterlegt werden. Die Bridge erhält alle Zuordnungen ausschliesslich über die
  Mapping-Konfiguration des jeweiligen Teams (E20, E30).

## Nicht verändern

- Das ETS-Projekt wurde für die Tests bereitgestellt und darf **nicht stillschweigend verändert** werden
  (Entscheid F7 / E27). Änderungen, etwa eine zusätzliche Test-Gruppenadresse, nur nach separater Freigabe.
- Die Datei nicht in ETS öffnen und speichern; das würde sie verändern.
- Unverändertheit prüfen: Grösse und SHA-256 müssen mit den Angaben oben übereinstimmen.

## Bekannte Eigenschaften und Grenzen der bisherigen KNX-Virtual-Tests

| Punkt | Stand | Quelle |
|---|---|---|
| Kommunikation im echten Verkehr | nachgewiesen für **DPT 1.001**; die übrigen DPT sind damit **nicht** automatisch praktisch nachgewiesen | Detailkonzept AP7.0c, Kapitel 9.1 |
| Leseanfragen (GroupValueRead) | die Status-Gruppenadresse **0/0/2** antwortet im Testprojekt nicht auf GroupValueRead (allgemein: Status-GA der Testanlage antworten nicht auf Leseanfragen) | Angabe des Projektverantwortlichen; Detailkonzept AP7.0c, Kapitel 9.2 |
| Gruppenadresse 0/0/15 | im Testprojekt **nicht vorhanden**; DPT 5.003 (Lamellenwinkel) ist deshalb im echten Verkehr nicht prüfbar | Detailkonzept AP7.0c, Kapitel 0 (GA 0/0/1–0/0/14) und 9.3 |
| Veränderungen durch die Tests | KNX Virtual und ETS-Projekt wurden im Rahmen der Tests nicht verändert | Angabe des Projektverantwortlichen |

Ein eigenes Protokoll oder eine gesonderte Testausgabe des KNX-Virtual-Nachweises liegt im Repository nicht vor
(siehe Hinweis zu P1/K4 im Entscheidungsprotokoll).

## Versionierung

Die Datei wird gemäss Entscheid F-E mit dem ersten AP7-Commit ins Repository aufgenommen. Der Commit erfolgt nur
nach separater Freigabe.

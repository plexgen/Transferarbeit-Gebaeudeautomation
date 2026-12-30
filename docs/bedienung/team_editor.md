# Mapping-Editor – Anleitung für die Teams

Anleitung für die Teams der Transferarbeitsumgebung. Mit dem Mapping-Editor legt ein Team seine
**Mapping-Konfiguration** selbst an, ändert, prüft und speichert sie, ohne JSON von Hand zu bearbeiten und ohne
die Lehrperson. Die Bridge des Teams verwendet die gespeicherte Datei unverändert. Grundlage: AP13 und Entscheid
E37 ([Protokoll AP13](../arbeitspakete/AP13_team_mapping_editor.md)). Die Bridge selbst ist in
[bridge.md](bridge.md) beschrieben.

## 1. Das Wichtigste in Kürze

- Der Editor bearbeitet **nur die Konfiguration des eigenen Teams** (Start mit `--team N`).
- Gespeichert wird in die **Arbeitsdatei** des Teams: `%LOCALAPPDATA%\Transferarbeit-GA\bridge\team<N>\team_mapping.json`.
  Diese Datei ist **massgebend** (E37). Nur der Editor schreibt sie.
- Der Editor speichert **nur gültige** Konfigurationen. Er prüft genau so, wie die Bridge beim Übernehmen prüft.
- Vor jedem Überschreiben legt der Editor eine **Sicherung** an (höchstens 20, im Unterordner `editor_sicherungen`).
- Die Bridge verwendet eine Änderung erst, wenn das Team sie in der Bridge mit **«Mapping-Datei übernehmen …»**
  übernimmt. Danach bleibt sie auch nach einem Neustart der Bridge aktiv.
- Die Lehrperson kann die Datei empfangen, ansehen und importieren. Das ist aber **keine Voraussetzung**. Ein
  Export oder Import der Lehrperson verändert die Arbeitsdatei des Teams nicht.

## 2. Begriffe

| Begriff | Bedeutung |
|---|---|
| Zuordnung | Eine Verbindung zwischen einem MQTT-Topic und einer KNX-Gruppenadresse (GA), mit Datenpunkttyp (DPT), Richtung, optionaler Wertübersetzung und dem Schalter «aktiv» |
| Arbeitsdatei | `team_mapping.json` im Teamordner; der gespeicherte Stand des Teams |
| Aktive Konfiguration | `aktive_konfiguration.json` im selben Ordner; was die Bridge gerade verwendet. Nur die Bridge schreibt sie |
| Vorlage | Mapping der Lehrperson ohne Teamnummer. Der Editor öffnet sie nur als **Kopie für das Team**; die Vorlage selbst bleibt unverändert |
| Sicherung | frühere Fassung der Arbeitsdatei im Unterordner `editor_sicherungen` |

## 3. Starten

**Entwicklungsbetrieb** (im Projektordner, wie die Bridge):

```powershell
$py = "$env:USERPROFILE\venvs\transferarbeit\Scripts\python.exe"
$env:PYTHONPATH = "src"
& $py -B -m editor --team 3
```

**EXE** (wie AP10, siehe [installation.md](installation.md) Kapitel 4.6):

```powershell
editor.exe --team 3
```

| Argument | Bedeutung |
|---|---|
| `--team N` | Pflicht, 1 bis 10. Der Editor bearbeitet nur Team N |
| `--konfig ORDNER` | anderes Stammverzeichnis (Teamordner `ORDNER\team<N>`), wie bei der Bridge |

Beim Start lädt der Editor die Arbeitsdatei. Gibt es noch keine, lädt er die aktive Konfiguration der Bridge als
Ausgangspunkt. Gibt es auch die nicht, beginnt er leer. Für dasselbe Team kann nur **ein** Editor gleichzeitig
geöffnet sein; ein zweiter Start meldet «Mapping-Editor läuft bereits».

Exit-Codes: 0 regulär beendet; 2 ungültige Argumente oder Pfade (z. B. Ablage in OneDrive), Editor für dieses
Team läuft bereits, keine Bildschirmsitzung.

## 4. Das Fenster

| Bereich | Inhalt |
|---|---|
| Kopf | Team, Name der Konfiguration (Eingabefeld), geladene Quelle und Pfad der Arbeitsdatei, Anzahl Zuordnungen, «● Ungespeicherte Änderungen», Abgleich mit der Bridge |
| Werkzeugleiste | Neu · Öffnen … · Aktive Bridge-Konfiguration laden · Sicherung öffnen … · Prüfen · Speichern (Strg+S) · Exportieren … · Pfad kopieren · Ordner öffnen |
| Tabelle | eine Zeile je Zuordnung: Nr., Aktiv, Bezeichnung, Richtung, MQTT-Topic, Gruppenadresse, DPT, Übersetzung. Inaktive Zeilen sind grau, fehlerhafte nach «Prüfen» rot hinterlegt |
| Zeilenknöpfe | Hinzufügen … · Bearbeiten … (auch Doppelklick) · Duplizieren · Löschen · Aktiv ein/aus · Nach oben · Nach unten |
| Meldungen | Ergebnis der letzten Aktion mit allen Fehlern und Hinweisen |

Ein «●» vor dem Fenstertitel zeigt ungespeicherte Änderungen an.

Die Zeile «Bridge: …» vergleicht den Stand im Editor mit der aktiven Konfiguration der Bridge:

| Anzeige | Bedeutung |
|---|---|
| «Die aktive Konfiguration entspricht diesem Stand.» | Die Bridge verwendet genau diese Zuordnungen |
| «Die aktive Konfiguration weicht von diesem Stand ab. …» | Speichern und in der Bridge übernehmen (Kapitel 7) |
| «noch keine aktive Konfiguration» | Die Bridge hat noch nie eine Datei übernommen |
| «aktive Konfiguration nicht lesbar» | Datei der Bridge fehlerhaft; in der Bridge eine gültige Datei übernehmen |

## 5. Zuordnungen bearbeiten

«Hinzufügen …» und «Bearbeiten …» öffnen den Dialog «Zuordnung»:

| Feld | Eingabe |
|---|---|
| Bezeichnung | eindeutig innerhalb der Konfiguration, höchstens 100 Zeichen, z. B. «Licht Büro» |
| Richtung | Auswahl: MQTT → KNX (Befehl auf `…/set`), KNX → MQTT (Meldung auf `…/status`), bidirektional |
| MQTT-Topic | **relativ**, ohne Basis und ohne Team, z. B. `Beleuchtung/Buero/Licht`; die Bridge setzt `<basis>/team<N>/` davor und `/set` bzw. `/status` dahinter |
| Gruppenadresse | dreistufig `Haupt/Mittel/Unter`, z. B. `1/2/3` |
| DPT | Auswahl der sechs unterstützten Typen (1.001 Schalten, 1.007 Schritt, 1.008 Auf/Ab, 3.007 Dimmen relativ, 5.001 Prozent, 5.003 Winkel); darunter stehen die gültigen Standardwerte |
| Aktiv | nur aktive Zuordnungen verwendet die Bridge |
| Wertübersetzung | optionale Paare «MQTT-Wert → Standardwert des DPT», z. B. `auf → UP`; ein MQTT-Wert darf nur einmal vorkommen |

Mit «Übernehmen» prüft der Dialog die Felder. Fehler in der Zuordnung selbst (z. B. GA `1/0/x`, Übersetzung
`a → UP` bei DPT 1.001) verhindern das Übernehmen und erscheinen rot im Dialog. Verletzt die Zuordnung eine Regel
zusammen mit anderen Zuordnungen (z. B. gleiche Bezeichnung, unzulässige Kombination von Topic und Richtung), fragt
der Dialog «Trotzdem übernehmen?». So lassen sich zwei Zuordnungen nacheinander anpassen. **Gespeichert werden kann
erst, wenn alle Konflikte bereinigt sind.**

Weitere Aktionen:

- **Duplizieren** legt eine Kopie direkt darunter an. Sie heisst «… (Kopie)» und ist **inaktiv**, weil zwei gleiche
  aktive Zuordnungen die Topic-Regeln verletzen würden. Topic oder GA anpassen, dann aktivieren.
- **Löschen** fragt vorher nach.
- **Aktiv ein/aus** schaltet eine Zuordnung um, ohne sie zu löschen.
- **Nach oben / Nach unten** ändert nur die Reihenfolge der Anzeige.

Die Prüfregeln sind dieselben wie in der Dozenten-Anwendung ([dozent.md](dozent.md) Kapitel 4.7).

## 6. Prüfen und speichern

- **Prüfen** zeigt, ob die Konfiguration gültig ist, mit allen Fehlern (Zeilen rot hinterlegt) und Hinweisen.
- **Speichern** (oder Strg+S) prüft zuerst. Ungültiges wird **nie** gespeichert; die bisherige Arbeitsdatei bleibt
  dann unverändert.
- Gespeichert wird **atomar**: Bei einem Fehler (z. B. Datei gesperrt) bleibt die bisherige Datei vollständig.
- Vor dem Überschreiben entsteht eine Sicherung `editor_sicherungen\team_mapping_<Datum>-<Zeit>.json`.

Rückfragen beim Speichern:

| Rückfrage | Wann | Auswahl |
|---|---|---|
| «Arbeitsdatei ersetzen» | Der Inhalt stammt nicht aus der Arbeitsdatei (Neu, Öffnen, Vorlage, aktive Konfiguration, Sicherung) und unterscheidet sich von ihr | Ja: ersetzen (vorher Sicherung) · Nein: nicht speichern |
| «Konflikt» | Die Arbeitsdatei wurde seit dem Laden **ausserhalb dieses Fensters** geändert oder gelöscht | Ja: trotzdem überschreiben (die andere Fassung wird gesichert) · Nein: Arbeitsdatei neu laden (eigene Änderungen gehen verloren) · Abbrechen: nichts tun, z. B. zuerst «Exportieren …» |
| «Ungespeicherte Änderungen» | Neu, Öffnen, Laden oder Schliessen bei ungespeicherten Änderungen | Ja: speichern · Nein: verwerfen · Abbrechen: zurück |

## 7. Die Bridge verwendet die Datei

1. Im Editor **«Speichern»**.
2. **«Pfad kopieren»** kopiert den Pfad der Arbeitsdatei in die Zwischenablage.
3. In der Bridge im Reiter «Zuordnungen» **«Mapping-Datei übernehmen …»** wählen, im Dateidialog in das Feld
   «Dateiname» den Pfad einfügen (Strg+V) und «Öffnen». Die Rückfrage mit «Ja» bestätigen.
4. Die Bridge meldet «Mapping-Datei übernommen». Im Editor zeigt die Zeile «Bridge: …» danach «entspricht diesem
   Stand».

Die Bridge prüft die Datei noch einmal vollständig und speichert ihre eigene Kopie als aktive Konfiguration. Ab
dann gilt sie auch nach einem Neustart der Bridge. Spätere Änderungen im Editor wirken erst nach einer erneuten
Übernahme. Läuft die Bridge nicht, kann trotzdem bearbeitet und gespeichert werden.

## 8. Öffnen, Export, Sicherungen

| Aktion | Wirkung |
|---|---|
| Öffnen … | Teamdatei des **eigenen** Teams oder eine Vorlage öffnen. Eine Vorlage wird zur Kopie für das Team. Eine Datei eines **anderen Teams** wird abgelehnt («Die Datei gehört zu Team X; dieser Editor bearbeitet nur Team N.»). Ungültige Dateien werden mit allen Fehlern abgelehnt; der bisherige Stand bleibt |
| Aktive Bridge-Konfiguration laden | Stand der Bridge als Ausgangspunkt, z. B. nach einer Übernahme einer Datei der Lehrperson in der Bridge |
| Sicherung öffnen … | frühere Fassung laden; mit «Speichern» wird sie wieder zur Arbeitsdatei (die bisherige wird vorher gesichert) |
| Exportieren … | gültige Konfiguration als Teamdatei an einem frei gewählten Ort ablegen, z. B. zur Abgabe an die Lehrperson. Eine bestehende Datei wird nur nach Rückfrage überschrieben. **Nie** überschrieben werden: die aktive Konfiguration der Bridge, die Arbeitsdatei (dafür «Speichern»), eine Vorlage, eine Datei eines anderen Teams |
| Ordner öffnen | öffnet den Teamordner im Explorer |

## 9. Fehlerbehebung

| Meldung | Ursache und Abhilfe |
|---|---|
| «Mapping-Editor läuft bereits» | Für dieses Team ist schon ein Editor geöffnet; dort weiterarbeiten |
| «Ablage in OneDrive ist nicht erlaubt» | `--konfig` zeigt in einen OneDrive-Ordner; einen lokalen Ordner wählen |
| «Die Datei wurde nicht geladen. …» | Datei ungültig, zu gross (über 1 MB), zu viele Zuordnungen (über 500), anderes Team; die Liste nennt alle Gründe |
| «Nicht gespeichert: Die Konfiguration ist ungültig» | Die rot hinterlegten Zeilen korrigieren, dann erneut speichern |
| «Konflikt: nicht gespeichert» | siehe Kapitel 6; im Zweifel zuerst «Exportieren …», dann «Nein» (neu laden) und vergleichen |
| Bridge meldet «Mapping-Datei abgelehnt» | Sollte bei einer im Editor gespeicherten Datei nicht vorkommen (gleiche Prüfung). Datei im Editor öffnen und «Prüfen» |

## 10. Grenzen

- Der Editor ändert die Bridge nicht direkt. Übernommen wird bewusst in der Bridge (Kapitel 7), damit das Team
  entscheidet, wann sich die Anlage ändert.
- Ungespeicherte, ungültige Zwischenstände lassen sich nicht speichern, nur korrigieren oder verwerfen.
- Die Wertübersetzung wird beim Hinzufügen eines Paars nur auf doppelte MQTT-Werte geprüft; ob der Standardwert
  zum DPT passt, prüft «Übernehmen» im Dialog.
- Kein DPI-Bewusstsein, wie die Bridge: bei 125 % oder 150 % Skalierung kann die Schrift leicht unscharf sein.
- Die Bedienung der EXE ist nur auf dem Entwicklungs-PC geprüft (AP13, Kapitel 6). Alle Grenzen:
  [einschraenkungen.md](einschraenkungen.md).

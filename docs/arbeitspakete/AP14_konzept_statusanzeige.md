# AP14 – Statusanzeige der Dozenten-Anwendung: Konzept (AP14.0)

| Merkmal | Inhalt |
|---|---|
| Stand | 31.12.2026 |
| Status | **Konzept, zur Umsetzung freigegeben** (Freigabe des Auftraggebers vom 31.12.2026 «AP14 – Statusfenster für die Dozenten-Anwendung: Umsetzung mit Freigabe») |
| Einordnung | zusätzliches Kann-Ziel nach v1.0.0 (F-9) |
| Grundlage | Arbeitsvorschlag Fassung 2 (unverändert übernommen, ergänzt um Abschnitt 0); Quellcode auf `main` (`524f6fb`) |
| Protokoll | [AP14_statusanzeige.md](AP14_statusanzeige.md) |
| Nicht verwendet | `docs/planung/`, `bewertung/` (gesperrt) |

## 0. Entscheide nach dem Arbeitsvorschlag Fassung 2 (31.12.2026)

Die folgenden Entscheide des Auftraggebers gehen den Abschnitten 1 bis 12 vor. Wo dort «offen» steht, gilt diese
Tabelle.

| Nr. | Entscheid | Wirkung |
|---|---|---|
| O-1 | Teams mit `aktiv = true` gelten als konfiguriert und werden angezeigt. Teams mit eingehenden Daten werden zusätzlich angezeigt, auch mit `aktiv = false`. Inaktive Teams ohne Daten werden nicht angezeigt. Inaktive Teams mit Daten erhalten den Hinweis «nicht konfiguriert – Daten empfangen». | Regeln T-1 bis T-3 |
| O-2 | DPT 5.003 wird als «Winkel» angezeigt, ohne Gradzeichen. | Abschnitt 3.6 |
| O-3 | AP14 ist zur Konkretisierung, Umsetzung, Prüfung und zum EXE-Build freigegeben, einschliesslich E38. | AP14.0 bis AP14.9 |
| O-4, O-5 | Machbarkeitstest AP14.1 und Umsetzung sind freigegeben. Die Stopp-Regel des Auftrags gilt. | – |
| O-9 | EXE-Prüfung mit Simulatoren und lokalem Broker. Der KNX-Realtest läuft mit der Python-Fassung der Bridge (R-2); KNX aus der EXE bleibt ungeprüft. | X-1 bis X-6 |
| O-10 | Die Detailansicht je Team-Kachel wird aufgenommen (reine Anzeige). | Abschnitt 5.3 |
| O-12 | Lastmessung K-20: nur messen, nicht bewerten. Die Bewertung erfolgt bei der Abnahme. | K-20 |
| O-16 | Puls der Störungskachel entfernen (Entscheid des Auftraggebers vom 31.12.2026 nach dem Messbefund R-5: der dauerhafte Puls belegte die WebView2-Prozesse mit 67–75 % eines Kerns, ohne Animation 2–3 %). Störungen werden nur statisch hervorgehoben (Rahmen, «▲ Störung», Sammelzeile, Dreieck-LED). | Abschnitt 4 (Gestaltung) |
| O-13 | Der tatsächliche Aufwand wird je Teilpaket erfasst (Auftrag: «Tatsächlichen Aufwand je AP14-Teilpaket erfassen»). | Protokoll |
| AP14.7 | Knopf «Statusanzeige öffnen» in der Kopfzeile von `index.html`, Aufruf in `app.js`, Methode `DozentenApi.statusfenster_oeffnen`. Freigegeben ist die Erweiterung von genau zwei bestehenden Erwartungsmengen um je einen Namen: `OEFFENTLICH` in `tests/dozent/test_api.py` und die Namensmenge in `tests/dozent/test_app.py` (`test_s12_api_namen_existieren`). | AP14.7 |
| O-11, O-15 | Nachtrag 31.12.2026: AP14 mit Einschränkungen abgenommen (O-15); Budget ohne Umrechnung, Bearbeitungszeiten separat ausgewiesen (O-11). | Protokoll Kapitel 11 |
| – | **Weiterhin offen:** O-6 (Pflichtliste `scripts/exe_bauen.py`, nicht nötig), O-7 (`.gitattributes`), O-8 (README, CLAUDE.md), O-14 (Commit, Push, Tag); nicht freigegeben. | nicht umgesetzt |

**Technische Festlegung aus AP14.0:** Die Fensterverwaltung wird erst nach `fenster_erstellen` in `_ausfuehren`
eingehängt und nur, wenn das Hauptfenster ein echtes `webview.Window` ist. `fenster_erstellen` bleibt unverändert
(die bestehenden Tests prüfen dessen Aufruf genau); mit nachgebildeten Fenstern in Tests bleibt die Statusanzeige
gesperrt. Die Pflichtliste in `scripts/exe_bauen.py` ist für den Build nicht nötig, weil `src/web` vollständig
eingebettet wird ([Code] `exe_bauen.py:37`); die drei neuen Webdateien werden in X-1 direkt im Build geprüft. O-6
bleibt damit offen und unverändert.

**Kennzeichnung in diesem Dokument**

| Marke | Bedeutung |
|---|---|
| **[Code]** | im Quellcode belegte Tatsache, mit Fundstelle |
| **[Schluss]** | technische Schlussfolgerung aus belegten Tatsachen |
| **[Vorschlag]** | Gestaltungs- oder Umsetzungsvorschlag |
| **[zu prüfen]** | erst durch den Machbarkeitstest AP14.1 oder durch Tests zu bestätigen |
| **[Entscheid offen]** | braucht eine Entscheidung des Auftraggebers |
| **[Freigabe nötig]** | braucht eine separate Freigabe |

---

## 1. Zusammenfassung der Entscheide F-1 bis F-10

| Nr. | Entscheid | Umsetzung in diesem Vorschlag |
|---|---|---|
| F-1 | Nur belegte Einheiten: CO₂ in ppm, Filter-Restlebensdauer in %, DPT-Einheiten gemäss der belegten DPT-Definition | ppm bei CO₂ (Alarmtext, `hallenbad.py:276`), % bei der Filter-Lebensdauer (`hallenbad.py:301–303`), % bei DPT 5.001 («Prozent», `dpt.py:47`). Bei DPT 5.003 steht im Code nur der Name «Winkel» (`dpt.py:48`), siehe O-2. Alle übrigen Werte ohne Einheit. |
| F-2 | Strom, Wärme und PV mit Zahl **und** Balken; Bereiche aus dem Code abgeleitet | Strom 220–295, Wärme 450–550, PV 0–126 (Herleitung in 3.2) |
| F-3 | Simulatorwerte nach 15 s ohne Aktualisierung als veraltet markieren | Regel D-2 (3.4). Das Intervall von 5 s ist belegt: Die Dozenten-Anwendung übergibt kein Intervall (`teams.py:119`), es gilt daher `INTERVALL_STANDARD = 5.0` (`hallenbad.py:41`). |
| F-4 | Abgeleitete Prüfungen CO₂ > 1000 ppm und pH < 6,8 oder > 7,8; gekennzeichnet als «Einstufung durch die Anzeige»; keine doppelten Meldungen | Regeln A-3 und A-4 (3.3); getrennte Zeile mit eigener Beschriftung |
| F-5 | Keine Steuerbefehle anzeigen; rein lesend; keine MQTT-Publikationen | `steuerung/…` und `…/set` werden weder gespeichert noch angezeigt. Das Statusfenster erhält nur eine eigene Lese-API (4.3). |
| F-6 | Helles Design passend zur Dozenten-Anwendung | Grundlage `style.css`; eigenes `statusanzeige.css` übernimmt Schrift und Grundfarben (5.1) |
| F-7 | Alle konfigurierten Teams und zusätzlich Teams mit Daten; Teams ohne aktuelle Daten bleiben sichtbar und gekennzeichnet | Regel T-1 (3.5); die Bedeutung von «konfiguriert» ist offen, siehe O-1 |
| F-8 | EXE-Build und Prüfung gehören zu AP14 | Teil von AP14.8; nötige Anpassung in `scripts/exe_bauen.py`, siehe O-6 |
| F-9 | Kann-Ziel nach v1.0.0; Gesamtschlussabnahme, Umfang der Transferarbeit und v1.0.0 unverändert; eigene Planung, Freigabe, Umsetzung und Abnahme | Abschnitt 12; keine Änderung an bestehenden Abnahmen, Protokollen oder Einschränkungen früherer Pakete |
| F-10 | Machbarkeitsskript darf unter `tests/pywebview_test/` angelegt und versioniert werden; Durchführung damit nicht freigegeben | Ablage `tests/pywebview_test/ap14_zweites_fenster.py`. Durchführung braucht eine separate Freigabe. |

---

## 2. Technisches Zielbild

```
Dozenten-Anwendung (ein Prozess, Einzelinstanz)
├── Hauptfenster  (index.html, js_api = DozentenApi, unverändert bis auf einen Knopf)
├── Statusfenster (statusanzeige.html, js_api = StatusApi – nur Lesen)        ← neu
│
├── MqttMonitor (eine MQTT-Verbindung, Client-ID ga-dz-<h>, Abo <basis>/+/#)
│     ├── Ringpuffer (AP5.3)                     unverändert
│     ├── Bridge-Ablage (AP8)                    unverändert
│     └── Simulator-Ablage                       ← neu
├── SimulatorVerwaltung (Prozesszustand)         unverändert, nur gelesen
└── Datenbank (Teams, Team-Mappings)             unverändert, nur gelesen
```

**Belegte Grundlagen**

| Tatsache | Fundstelle |
|---|---|
| Ein MQTT-Client für die Überwachung, rein beobachtend, ohne `publish` | [Code] `monitor.py:4–8`; Gesamtarchitektur, Abschnitt 413 |
| Das Abo `<basis>/+/#` empfängt alle Simulator- und Bridge-Topics | [Code] `topics.py:184–186` |
| Simulatorwerte: QoS 1, **nicht retained**, alle 5 s als vollständiger Satz | [Code] `hallenbad.py:357–359`, `:384` |
| Online-Status von Simulator und Bridge: retained, Last Will «offline» | [Code] `mqtt_hilfe.py:63–65`, `:85–86` |
| Bridge-Rückmeldungen `…/<rel>/status`: QoS 1, retained | [Code] `mqtt_kanal.py:236–240` |
| Simulator-Online-Status wird im Monitor heute nicht abgelegt | [Code] `monitor.py:415` |
| Datenbankzugriff: eine eigene Verbindung je Aufruf | [Code] `datenbank.py:151–160` |
| Die Datenbank enthält immer die Teams 1–10 mit dem Merkmal «aktiv» | [Code] `datenbank.py:294–306` |
| Prozesszustände: gestoppt, startet, laeuft, stoppt, neustart_geplant, fehler | [Code] `prozesse.py:69–75` |
| KNX-Verbindungszustand der Bridge nur in der lokalen Diagnose, nicht über MQTT | [Code] `vermittler.py:355`; es gibt keine weitere `publish`-Stelle in der Bridge (`mqtt_kanal.py:107`, `:236`) |

---

## 3. Datenmodell und Datenquellen

### 3.1 Datenquellen

| Daten | Quelle | Zugriff |
|---|---|---|
| 15 Messwerte und 2 Zustände je Team | MQTT `<basis>/team<n>/hallenbad/<pfad>` ([Code] `topics.py:35–43`) | neue Simulator-Ablage im Monitor |
| Online-Status des Simulators | MQTT `<basis>/team<n>/simulator/status` | neue Simulator-Ablage |
| Online-Status der Bridge (MQTT-Verbindung) | MQTT `<basis>/team<n>/bridge/status` | bestehende AP8-Ablage |
| KNX-Rückmeldungen | MQTT `<basis>/team<n>/<rel>/status` | bestehende AP8-Ablage mit `veraltet_bestimmen` ([Code] `monitor.py:91–109`) |
| Bezeichnung, Gruppenadresse, DPT, Richtung, Übersetzung | Team-Mapping in der Datenbank, wie AP8 ([Code] `api.py:583–645`) | lesend, mit Zwischenspeicher (4.4) |
| Teamname, aktiv | Datenbank `teams_liste()` | lesend |
| Prozesszustand | `SimulatorVerwaltung.status()` | lesend |

**Nicht verwendet (F-5):** `…/hallenbad/steuerung/…` und `…/<rel>/set`.

### 3.2 Messwerte: Skala, Einheit, Darstellung

| Pfad | Darstellung | Balkenbereich | Herkunft | Einheit |
|---|---|---|---|---|
| `schwimmhalle/temp_wasser` | Zahl und Balken | 22–32 | [Code] Begrenzung `hallenbad.py:226` | – |
| `schwimmhalle/temp_luft` | Zahl und Balken | 15–35 | [Code] `:221` | – |
| `schwimmhalle/co2` | Zahl und Balken, Marke bei 1000 | 400–2500 | [Code] `:219`, Grenzwert `:276` | **ppm** |
| `schwimmhalle/feuchte` | Zahl und Balken | 20–90 | [Code] `:220` | – |
| `wasser/ph` | Zahl und Balken, Toleranzband 6,8–7,8 | 6,5–8,0 | [Code] `:255`, Toleranz `:277` | – |
| `wasser/chlor` | Zahl und Balken | 0,1–2,0 | [Code] `:256` | – |
| `energie/strom` | Zahl und Balken (F-2) | 220–295 | [Schluss] Grundwert 220 + Ventilator 40 + Heizung 20 + Pumpe 15 (`:259–262`) | – |
| `energie/waerme` | Zahl und Balken (F-2) | 450–550 | [Schluss] 450, mit Heizung + 100 (`:263–264`) | – |
| `energie/pv` | Zahl und Balken (F-2) | 0–126 | [Schluss] `int(120 · sin(…) · (1 + 0,05))` höchstens 126, nachts 0 (`:268–272`) | – |
| `wetter/temp` | **nur Zahl** | – | [Code] unbegrenzt (`:199`) | – |
| `wetter/wind` | **nur Zahl** | – | [Code] nur nach unten begrenzt (`:200–201`) | – |

**Regeln für Balken [Vorschlag]**
- **B-1:** Ein Balken gibt es nur bei einem Bereich aus der Tabelle. Aussentemperatur und Wind erhalten keinen Balken, damit keine irreführende Skala entsteht.
- **B-2:** Ein Wert ausserhalb des Bereichs bleibt am Rand stehen, erhält die Markierung «ausserhalb Skala», und die echte Zahl wird gezeigt.
- **B-3:** Ist die Payload keine endliche Zahl, erscheint Text mit dem Vermerk «unerwartetes Format» und kein Balken.
- **B-4:** Zahlen werden so dargestellt, wie sie gesendet wurden (Rundung des Simulators). Die Anzeige rundet nicht neu.

**Herleitung der abgeleiteten Bereiche [Schluss]:** Die Bereiche für Strom, Wärme und PV sind keine Begrenzungen im Code, sondern aus der Rechenlogik hergeleitet. Die Herleitung wird im Konzept AP14.0 und im Code als Kommentar mit Fundstelle festgehalten. Ein Test prüft sie gegen `HallenbadSimulation` (K-03).

### 3.3 Zustände und Alarme

**Zustände (LED-Anzeigen)**

| Pfad | LED-Zustände | Grundlage |
|---|---|---|
| `wasser/pumpe` | EIN · AUS · unbekannter Wert · keine Daten | [Code] `:237`, `:242`, `:250` |
| `status/ventilator`, `status/heizung` | EIN · AUS · unbekannter Wert · keine Daten | [Code] Echo des Befehls, beliebiger Text möglich (`:172–178`) |
| `wetter/regen` | 1 = Regen · 0 = kein Regen · unbekannter Wert · keine Daten | [Code] `:202` |
| `wasser/filter` | OK · AUS · STÖRUNG · unbekannter Wert · keine Daten; dazu ein Balken für die Restlebensdauer 0–100 % | [Code] Format `OK (n%)`, `AUS (n%)`, `STÖRUNG (0%)` (`:300–304`) |

Bei der Filteranzeige steht die LED für den Zustand, der Balken für `n`. Passt der Text nicht zum Format, erscheint «unbekannter Wert» ohne Balken.

**Alarme**

| Regel | Inhalt |
|---|---|
| A-1 | Der gesendete Text aus `hallenbad/alarm` erscheint immer **wörtlich** in der Zeile «Meldung des Simulators». |
| A-2 | Die Stufe wird aus dem Text bestimmt und gekennzeichnet als «Einstufung durch die Anzeige»: `ALARM: …` = Störung (rot); `CO2 zu hoch …` und `pH-Wert ausserhalb …` = Grenzwert (orange); `Hinweis: …` = Hinweis (gelb); `OK` = normal; jeder andere Text = unbekannt (grau mit «?»). Grundlage: [Code] Texte `:276–279`. |
| A-3 | Abgeleitete Prüfung CO₂: Wert > 1000 → Zeile «Einstufung durch die Anzeige: CO₂ über 1000 ppm (1180 ppm)». |
| A-4 | Abgeleitete Prüfung pH: Wert < 6,8 oder > 7,8 → Zeile «Einstufung durch die Anzeige: pH ausserhalb 6.8–7.8 (7.91)». |
| A-5 | Keine Doppelmeldung: A-3 entfällt, wenn der gesendete Text mit `CO2 zu hoch` beginnt; A-4 entfällt, wenn er mit `pH-Wert ausserhalb` beginnt. |
| A-6 | A-3 und A-4 nur aus **aktuellen** Werten (D-1). Aus veralteten oder fehlenden Werten wird nichts abgeleitet. |
| A-7 | Fester Hinweis in der Legende: «Der Simulator meldet höchstens eine Meldung gleichzeitig; spätere Regeln überschreiben frühere.» Grundlage: [Code] Reihenfolge `:275–279`. |

Die Vergleiche entsprechen genau den Bedingungen im Simulator ([Code] `>` bzw. `<`, `>`). Ein Wert von genau 1000 oder genau 6,8 löst also nichts aus.

### 3.4 Datenstände

**Simulatorwerte**

| Regel | Stand | Bedingung |
|---|---|---|
| D-0 | keine Verbindung | Monitor nicht verbunden. Überstimmt alle anderen Stände. |
| D-1 | aktuell | zuletzt empfangen vor ≤ 15 s |
| D-2 | veraltet (F-3) | zuletzt empfangen vor > 15 s. Der letzte Wert bleibt sichtbar, ist aber blass und trägt das Schild «veraltet seit … s». |
| D-3 | vor Unterbruch empfangen | Wert stammt aus der Zeit vor der letzten Wiederverbindung; gilt, bis ein neuer Wert eintrifft. Grundlage: Vergleich der Folgenummer [Vorschlag]. |
| D-4 | gespeicherte Meldung | Nachricht mit Retain-Kennzeichen. Der Simulator sendet so nicht ([Code] `:359`); ein anderer Sender könnte es aber tun. |
| D-5 | keine Daten | noch nie empfangen |

Die Zeit wird in Python mit der Uhr des Monitors berechnet ([Code] `monitor.py:167`, im Test einstellbar). Der Online-Status des Simulators ist unabhängig davon: online, offline, anderer Text, unbekannt, jeweils mit dem Merkmal live oder gespeichert.

**Bridge-Werte:** unverändert die Regeln aus AP8 ([Code] `monitor.py:91–109`): keine Verbindung, Bridge offline, nicht bestätigt (gespeichert oder vor dem letzten «online»), bestätigt; dazu «noch kein Wert» für Zuordnungen ohne Meldung. Gespeicherte Werte werden zusätzlich als «gespeicherte Meldung» beschriftet ([Code] `quelle`).

### 3.5 Teams

| Regel | Inhalt |
|---|---|
| T-1 | Angezeigt werden alle **konfigurierten** Teams und zusätzlich jedes Team, für das in der laufenden Sitzung Daten eingetroffen sind (F-7). Bedeutung von «konfiguriert»: siehe O-1. |
| T-2 | Teams ohne aktuelle Daten bleiben sichtbar, mit den Ständen aus 3.4 und dem Kopfvermerk «keine aktuellen Daten». |
| T-3 | Ein nicht konfiguriertes Team mit Daten erhält den Vermerk «nicht konfiguriert – Daten empfangen». |
| T-4 | Die Reihenfolge folgt der Teamnummer; der Name kommt aus der Datenbank. |

### 3.6 KNX-Rückmeldungen der Bridge

| DPT | Darstellung | Einheit |
|---|---|---|
| 1.001 | LED ON / OFF | – |
| 1.007 | LED mit Text INCREASE / DECREASE | – |
| 1.008 | LED mit Text UP / DOWN | – |
| 3.007 | Text | – |
| 5.001 | Zahl und Balken 0–100 ([Code] `dpt.py:31`) | % (F-1, «Prozent») |
| 5.003 | Zahl und Balken 0–360 ([Code] `dpt.py:31`) | keine; Beschriftung «Winkel» (O-2) |

**Regeln**
- **K-R1:** Hat eine Zuordnung eine Wertübersetzung ([Code] `mapping.py:83`), erscheint immer **Text**, weil die Bedeutung dann frei gewählt ist ([Code] `engine.py:440`).
- **K-R2:** Passt ein Wert nicht zum DPT, erscheint Text mit «unerwartetes Format».
- **K-R3:** Es gibt keinen KNX-Verbindungsstatus. Die Bridge-Anzeige heisst «MQTT-Verbindung der Bridge», mit dem festen Hinweis «Der KNX-Verbindungszustand wird nicht über MQTT gemeldet.»
- **K-R4:** Topics ausserhalb des Team-Mappings werden in der Kachel gezählt und in der Detailansicht aufgelistet.
- **K-R5:** Bezeichnungen stammen aus dem Team-Mapping der Datenbank. Nach E37 ist die Team-Datei massgebend, eine Abweichung ist möglich. Das wird in der Anzeige vermerkt und in `einschraenkungen.md` dokumentiert.

### 3.7 Antwort von `statusanzeige_abrufen()` [Vorschlag]

```
{ "ok": true, "daten": {
  "monitor": { "zustand", "verbunden", "basis", "abonniert" },
  "jetzt_ms": …,
  "teams": [ {
    "nummer": 3, "name": "Team 3", "konfiguriert": true, "daten_empfangen": true,
    "prozess": "laeuft" | … | null,
    "simulator": {
      "online": { "status", "quelle", "zeit_ms" } | null,
      "letzte_daten_ms", "alter_s", "datenstand",
      "messwerte": { "<pfad>": { "roh", "zahl", "balken": { "min", "max", "anteil", "ausserhalb" } | null,
                                 "einheit": "ppm" | null, "marke", "band", "datenstand", "zeit_ms" } },
      "zustaende": { "<pfad>": { "roh", "led": "ein|aus|ok|stoerung|ja|nein|unbekannt|keine",
                                 "lebensdauer": 0–100 | null, "datenstand" } } },
    "alarm": { "text": "…" | null, "stufe": "stoerung|grenzwert|hinweis|normal|unbekannt|keine",
               "abgeleitet": [ { "art": "co2|ph", "wert", "grenze" } ] },
    "bridge": { "status": "online|offline|<text>|unbekannt", "quelle", "zeit_ms",
                "werte": [ { "bezeichnung", "ga", "dpt", "roh", "darstellung": "led|balken|text",
                             "balken": {…} | null, "einheit", "veraltet", "quelle" } ],
                "ausserhalb_mapping": 0, "mapping": { "name", "version" } | null, "mapping_fehler" } } ] } }
```

Das Format folgt E11 `{ok, daten}` / `{ok: false, fehler}` ([Code] `api.py:97–107`).

---

## 4. Fensterarchitektur und Lebenszyklus

### 4.1 Belegte Eigenschaften von pywebview 6.2.1

Geprüft wurde die installierte Version ([Code] `requirements.txt`: `pywebview==6.2.1`; Quelltext unter `site-packages/webview/`).

| Nr. | Tatsache | Fundstelle |
|---|---|---|
| P-1 | Nach `webview.start()` kann ein Fenster aus einem Nebenthread (API-Thread) erstellt werden | [Code] `webview/__init__.py:417–426` |
| P-2 | Unter WinForms endet die Anwendung erst, wenn **alle** Fenster geschlossen sind | [Code] `platforms/winforms.py:389–398` |
| P-3 | Jedes Fenster hat die Ereignisse `closing` (abbrechbar) und `closed` | [Code] `window.py:162–163` |
| P-4 | Die Rückfrage `confirm_close` erscheint in `on_closing` **nach** dem Ereignis `closing` | [Code] `winforms.py:400–409` |
| P-5 | `destroy()`, `show()`, `restore()`, `hide()` und `minimize()` stehen je Fenster zur Verfügung; sie warten höchstens 15 s auf `shown` | [Code] `window.py:217`, `:343–409` |
| P-6 | Die Methoden der JS-API werden über das **jeweilige** Fenster aufgelöst (`window._js_api`) | [Code] `util.py:214`, `:330` |
| P-7 | Ohne eigenen Server nutzt ein neues Fenster den globalen lokalen Server; dessen Wurzel ist der gemeinsame Pfad der lokalen URLs beim Start | [Code] `window.py:201–206`, `http.py:95–102` |

**Schlussfolgerungen [Schluss]**
- **S-1:** Aus P-2 folgt: Ohne Gegenmassnahme bliebe das Statusfenster nach dem Schliessen des Hauptfensters offen. `webview.start()` käme nicht zurück, und Monitor und Simulatoren würden nicht heruntergefahren (`app.py:323–332`). Die Gegenmassnahme ist Pflicht.
- **S-2:** Aus P-3 und P-4 folgt: Das Ereignis `closing` des Hauptfensters fällt **vor** der Rückfrage. Das Statusfenster darf deshalb erst im Ereignis `closed` geschlossen werden. Sonst wäre es nach einem «Abbrechen» der Rückfrage weg.
- **S-3:** Aus P-6 folgt: Ein Statusfenster mit `js_api = StatusApi` kann keine Methoden der `DozentenApi` aufrufen.
- **S-4:** Aus P-7 folgt: `src/web/statusanzeige.html` liegt unter der Server-Wurzel `src/web` und ist erreichbar.

S-3 und S-4 bestätigt AP14.1 am echten Fenster [zu prüfen].

### 4.2 Fälle des Lebenszyklus [Vorschlag]

| Fall | Verhalten |
|---|---|
| L-1 Öffnen | Knopf «Statusanzeige öffnen» → `DozentenApi.statusfenster_oeffnen()` → Fensterverwaltung erstellt das Fenster: `statusanzeige.html`, `js_api = StatusApi`, `confirm_close = False`, eigener Titel. |
| L-2 Erneutes Öffnen | Ist das Fenster offen, wird es nur mit `restore()` / `show()` hervorgeholt; es entsteht kein zweites Fenster. Eine Sperre schützt gegen schnelle Doppelklicks. Ob Windows es auch in den Vordergrund holt: [zu prüfen]. |
| L-3 Statusfenster schliessen | Nur dieses Fenster schliesst. `closed` löscht die Referenz, die Hauptanwendung läuft unverändert weiter (P-2: noch ein Fenster offen). |
| L-4 Hauptfenster schliessen, bestätigt | Im Ereignis `closed` des Hauptfensters merkt sich die Fensterverwaltung «wird beendet» und ruft `destroy()` für das Statusfenster auf. Danach sind 0 Fenster offen, `webview.start()` kehrt zurück, und das bestehende Herunterfahren läuft (`app.py:330–333`). |
| L-5 Hauptfenster schliessen, abgebrochen | Beide Fenster bleiben offen (S-2). |
| L-6 Öffnen während des Beendens | Wird abgelehnt (Merker aus L-4). |
| L-7 Harter Abbruch | Unverändert: Das Job Object beendet die Simulatoren (S3); Windows gibt die Sperre frei. |
| L-8 Fehler beim Öffnen | Meldung im Hauptfenster im Format E11; die Hauptanwendung bleibt unberührt. |
| L-9 Rückfallebene | Blockiert `destroy()` im Ereignis-Thread, läuft es in einem Hilfsthread mit Frist. Wird nach AP14.1 entschieden. |

### 4.3 Read-only-Schnittstelle

- **Neue Klasse `StatusApi`**, einzige öffentliche Methode: `statusanzeige_abrufen()`.
- Keine Methode schreibt in die Datenbank, steuert Prozesse oder sendet.
- Die Methode `statusfenster_oeffnen()` liegt in der `DozentenApi` des Hauptfensters, nicht in `StatusApi`.
- Der Monitor behält die Eigenschaft «keine Sendefunktion» ([Code] `monitor.py:7–8`). Die neue Ablage fügt keine hinzu.

### 4.4 Thread-Sicherheit und Last

| Punkt | Lösung | Grundlage |
|---|---|---|
| Schreiben | Paho-Thread schreibt die Simulator-Ablage unter der bestehenden `_sperre`, im selben Block wie die AP8-Übernahme | [Code] Muster `monitor.py:392–405` |
| Fehlerisolierung | Fehler in der neuen Übernahme lassen Ringpuffer und AP8-Ablage unberührt (eigener `try`) | [Code] Muster `:402–405` |
| Speicher | Nur bekannte Pfade (17 je Team) und 1 Online-Status je Team; andere `hallenbad/…`-Pfade nur gezählt | [Vorschlag] |
| Lesen | Eine Sperrnahme für die Momentaufnahme; Aufbereitung ausserhalb der Sperre | [Code] Muster `monitor.py:522–550` |
| Sitzungen | Bei `konfigurieren` und `stoppen` wird alles geleert; bei einer Wiederverbindung bleiben die Simulatorwerte (D-3), der Online-Status des Simulators wird geleert, weil ihn der Broker erneut zustellt | [Code] Muster `:241–247`, `:330`; [Vorschlag] |
| Datenbank | Team-Mappings im Zwischenspeicher der API; ungültig nach Mapping-Änderungen über den bestehenden Haken `_mit_abgleich` und spätestens nach 10 s | [Code] `api.py:562–566`; [Vorschlag] |
| Abfragetakt | 1 s (E6), `setTimeout`-Kette, nie zwei Abfragen gleichzeitig | [Code] Muster `zustaende.js:7`, `:219` |

---

## 5. Visuelles Konzept

### 5.1 Grundsätze (F-6)

- Helles Erscheinungsbild wie die Dozenten-Anwendung: Schrift, Grundfarben, Abstände und Rahmen aus `style.css`, übernommen in ein eigenes `statusanzeige.css`. `style.css` selbst bleibt unverändert.
- Grosse Ziffern mit gleich breiten Zahlen (`font-variant-numeric: tabular-nums`), damit sie auch aus Distanz lesbar sind.
- **Farbe nie als einziges Merkmal:** Jede LED trägt einen Text und hat eine eigene Form.

| LED-Zustand | Form | Text | Farbe (Vorschlag) |
|---|---|---|---|
| EIN / OK / Regen | gefüllter Kreis | «EIN», «OK», «Regen» | Grün |
| AUS / kein Regen | leerer Kreis mit Rand | «AUS» | Grau |
| STÖRUNG | gefülltes Dreieck mit «!» | «STÖRUNG» | Rot |
| unbekannter Wert | Raute mit «?» | Rohtext | Violett |
| keine Daten | gestrichelter Kreis | «–» | Hellgrau |

- Alarmstufen: Rot (Störung, dazu roter Kachelrahmen), Orange (Grenzwert), Gelb (Hinweis), neutral (OK), Grau mit «?» (unbekannt). Abgeleitete Meldungen erscheinen mit gestricheltem Rand und dem Vorsatz «Einstufung durch die Anzeige».
- Veraltete Werte: blass, kursiv, mit dem Schild «veraltet seit … s». Ohne Verbindung erscheint ein Band über allen Kacheln.
- Keine Animation. *(Fassung 2: «ausser einem dezenten Puls bei einer Störung; er entfällt bei `prefers-reduced-motion`» – entfallen gemäss O-16.)*
- Kontraste nach WCAG AA [Vorschlag], im Konzept AP14.0 je Farbpaar festgehalten.

### 5.2 Aufbau

```
┌ Statusanzeige · Topic-Basis B-TGA-23-T-a · Monitor ● verbunden · letzte Abfrage 14:02:31 ┐
│ ▲ Störung: Team 3     ▲ Grenzwert: Team 1, Team 7                         Legende        │
├──────────────────────────────┬──────────────────────────────┬────────────────────────────┤
│ TEAM 1 · Team 1              │ TEAM 2 · Team 2              │ TEAM 3 · Team 3   ▲ ROT     │
│ Simulator ● online · Prozess ● läuft                        │ …                           │
│ Bridge (MQTT-Verbindung) ● online                           │                             │
│ Meldung des Simulators: ▲ CO2 zu hoch (1180 ppm)            │                             │
│ Einstufung durch die Anzeige: –                             │                             │
│ Wasser    28.4 ██████░░░░  22–32                            │                             │
│ Luft      30.1 ███████░░░  15–35                            │                             │
│ CO₂   1180 ppm ████▌│░░░░  400–2500                         │                             │
│ Feuchte   61.0 ██████░░░░  20–90                            │                             │
│ pH        7.31 ░░[█████]░  6.5–8.0                          │                             │
│ Chlor     0.58 ███░░░░░░░  0.1–2.0                          │                             │
│ ● Pumpe EIN  ● Filter OK  12 % █░░░░                        │                             │
│ ○ Ventilator AUS  ● Heizung EIN  ○ Regen                    │                             │
│ Strom 275 ████████░  Wärme 550 ██████████  PV 84 ██████░    │                             │
│ Aussen 15.3 · Wind 4.8  (ohne Balken)                       │                             │
│ KNX-Rückmeldungen (Bridge): ● Licht Büro ON ✓               │                             │
│   Storen 45 % ████░░░░  gespeicherte Meldung                │                             │
│ Simulatordaten vor 3 s                                      │                             │
└──────────────────────────────┴──────────────────────────────┴────────────────────────────┘
```

### 5.3 Skalierung

| Angezeigte Teams | Anordnung (Bezugsgrösse 1920 × 1080, 100 %) | Inhalt der Kachel |
|---|---|---|
| 1–2 | 2 Spalten, volle Höhe | vollständig, grosse Schrift; Bridge-Liste vollständig |
| 3–4 | Raster 2 × 2 | vollständig; Bridge-Liste höchstens 6 Zeilen, dann «+ n weitere» |
| 5–10 | kompakt: 5 × 2, auf schmaleren Fenstern 4 bzw. 3 Spalten | Kopf mit Online-Status und Prozess, Meldungszeile, Einstufungszeile, 6 Mini-Balken (Wasser, Luft, CO₂, Feuchte, pH, Chlor), LED-Reihe (Pumpe, Filter, Ventilator, Heizung), Bridge-Zusammenfassung «n Werte · k nicht bestätigt», Datenalter. Strom, Wärme, PV, Wetter und Bridge-Einzelwerte nur in der Detailansicht. |

- Die Dichte richtet sich nach der Zahl der angezeigten Teams und der Fensterbreite (CSS-Raster).
- **Detailansicht** [Vorschlag; Entscheid O-10]: Ein Klick oder Enter auf eine Kachel zeigt das Team vergrössert mit allen Werten und den Topics ausserhalb des Mappings. Esc oder «Zurück» schliesst sie. Reine Anzeige.

---

## 6. Überarbeitete Arbeitspaketstruktur

Die Gliederung AP14.0 bis AP14.9 bleibt erhalten. **Begründete Änderungen gegenüber Fassung 1:**

1. Die automatisierten Tests entstehen jeweils im Schritt der zugehörigen Funktion (AP14.2 bis AP14.5). AP14.8 enthält Gesamtregression, manuelle Prüfungen, reale Integrationstests, EXE-Build und EXE-Prüfung. So bleiben die Schritte einzeln prüfbar.
2. AP14.8 enthält den EXE-Build (F-8).
3. AP14.1 endet mit einer **Entscheidungsstelle**: Erst mit dem Ergebnis wird die Ausführung von AP14.5 bestätigt oder die Rückfallebene L-9 gewählt.
4. Jede Durchführung braucht eine eigene Freigabe; die Ablage des Skripts ist mit F-10 freigegeben, die Durchführung nicht.

| Schritt | Ziel | Tätigkeiten | Anzupassende Dateien | Neue Dateien | Abhängig von | Ergebnis | Prüfungen |
|---|---|---|---|---|---|---|---|
| **AP14.0** Konzept und technische Grundlagen | verbindliche Grundlage | Konzept aus diesem Vorschlag; Herleitung der Bereiche; Farb- und Kontrastliste; Entscheid E38 | `docs/architektur/entscheidungsprotokoll.md` (E38) | `docs/arbeitspakete/AP14_konzept_statusanzeige.md` | Freigabe dieses Vorschlags | freigegebenes Konzept | Durchsicht durch den Auftraggeber |
| **AP14.1** Machbarkeit zweites Fenster | P-1 bis P-7 am echten Fenster bestätigen | Skript: Fenster aus dem API-Thread öffnen; L-2 bis L-6; getrennte JS-API (S-3); Auslieferung der zweiten HTML-Datei (S-4); `destroy()` im Ereignis `closed` | – | `tests/pywebview_test/ap14_zweites_fenster.py` (F-10) | AP14.0; **Freigabe der Durchführung** | Befund je Fall; Entscheidungsstelle zu L-9 | manuell; Ergebnis in `nachweise/AP14/` |
| **AP14.2** Speicherung und Bereitstellung | Simulatorwerte und Online-Status halten | Simulator-Ablage, Sitzungsregeln, Momentaufnahme | `src/dozent/monitor.py` | `tests/dozent/test_ap14_monitor.py` | AP14.0 | Ablage mit Tests | Tests K-01, K-02, K-07, K-08, K-12; alle Tests aus AP5.3 und AP8 unverändert grün |
| **AP14.3** Datenaufbereitung und Statusmodell | Darstellung bestimmen | reine Funktionen: Bereiche, Einheiten, LEDs, Filter, Alarmstufe, A-3 bis A-6, DPT-Darstellung, Datenstände | – | `src/dozent/statusanzeige.py`, `tests/dozent/test_ap14_aufbereitung.py` | AP14.0 | Statusmodell mit Tests | K-03 bis K-09 |
| **AP14.4** Read-only-API | Daten an das Fenster | `StatusApi`, `statusanzeige_abrufen`, Zwischenspeicher, Regel T-1 | `src/dozent/api.py` | `tests/dozent/test_ap14_api.py` | AP14.2, AP14.3 | Lese-API | K-10, K-11, K-13, K-14; `test_api.py` unverändert grün |
| **AP14.5** Fensterverwaltung und Lebenszyklus | sicheres Öffnen und Beenden | Fensterverwaltung, L-1 bis L-9, `statusfenster_oeffnen` | `src/dozent/app.py`, `src/dozent/api.py` (eine Methode) | `tests/dozent/test_ap14_fenster.py` (mit Ersatz für `webview`) | AP14.1, AP14.4 | Lebenszyklus umgesetzt | K-15 (automatisiert); `test_app.py`, `test_herunterfahren.py` unverändert grün |
| **AP14.6** Visuelle Statusanzeige | Kacheln, Balken, LEDs, Alarme | HTML, CSS, JS; drei Dichten; Detailansicht (O-10); Legende | – | `src/web/statusanzeige.html`, `src/web/statusanzeige.js`, `src/web/statusanzeige.css` | AP14.4 | Statusfenster | Sichtprüfung M-1 bis M-4 |
| **AP14.7** Integration | Fenster aus der Dozenten-Anwendung öffnen | Knopf in der Kopfzeile, Aufruf, Meldung bei Fehler | `src/web/index.html`, `src/web/app.js` | – | AP14.5, AP14.6 | Knopf | GUI-Selbsttest 103/103 unverändert |
| **AP14.8** Tests, Regression und EXE-Build | Gesamtnachweis | SA-3 (gesamter Testlauf zweimal), GUI-Selbsttest, halbautomatischer Selbsttest des Statusfensters, reale Integrationstests R-1 bis R-5, Lastmessung, Fehlerbehebung, EXE-Build ausserhalb von OneDrive und EXE-Prüfung X-1 bis X-6 | `scripts/exe_bauen.py` (Pflichtliste, O-6) | `tests/dozent/statusanzeige_selbsttest.py` (halbautomatisch, kein `test_*.py`, wie `gui_selbsttest.py`) | AP14.2–AP14.7; **Freigabe der Durchführung** | Prüfprotokoll; geprüfte EXE | Abschnitte 7 und 8 |
| **AP14.9** Dokumentation und Nachweise | Bedienung, Protokoll, Abschluss | Abschnitt 9 | Abschnitt 9 | Abschnitt 9 | AP14.8 | Abschlussvorlage für die Abnahme | Durchsicht; Abnahme separat (F-9) |

**Unverändert in allen Schritten:** Simulator, Bridge, Editor, `src/common/`, `original/`, `style.css`, `monitor.js`, `zustaende.js`, `simulatoren.js`, `prozesse.py`, `teams.py`, `mappings.py`, die ETS-Datei, Tag `v1.0.0`.

---

## 7. Abnahmekriterien

Prüfart: **A** = automatisiert (`unittest`, offline), **M** = manuell bzw. halbautomatisch am Fenster, **R** = realer Integrationstest mit lokalem Broker, **X** = EXE-Prüfung.

| Nr. | Kriterium | Art |
|---|---|---|
| K-01 | Alle 15 Messwerte und 2 Zustände je Team werden übernommen und in der API-Antwort geliefert; der Simulator-Online-Status ebenfalls. | A, R |
| K-02 | Andere `hallenbad/…`-Pfade werden nicht abgelegt, nur gezählt; Steuer-Topics (`steuerung/…`, `…/set`) erscheinen nirgends in der Antwort (F-5). | A |
| K-03 | Balkenbereiche genau wie in 3.2; Aussentemperatur und Wind ohne Balken; die abgeleiteten Bereiche für Strom, Wärme und PV stimmen mit `HallenbadSimulation` überein (alle Kombinationen von Ventilator, Heizung und Pumpe; PV über 24 h). | A |
| K-04 | Zahlen erscheinen wie gesendet; Werte ausserhalb des Bereichs sind markiert; ungültige Zahlen erscheinen als Text ohne Balken. | A, M |
| K-05 | Einheiten nur ppm (CO₂), % (Filter-Lebensdauer, DPT 5.001) und nach O-2 bei DPT 5.003; sonst keine. | A, M |
| K-06 | LED-Zustände nach 3.3 für alle Fälle, inklusive unbekanntem Text und fehlendem Wert; Filter mit Lebensdauer-Balken. | A, M |
| K-07 | Der gesendete Alarmtext erscheint wörtlich; die Stufe stimmt für alle fünf Textarten und für unbekannten Text. | A, M |
| K-08 | A-3 und A-4 genau an den Grenzen (1000 / 1001; 6,8 / 6,79; 7,8 / 7,81); Kennzeichnung «Einstufung durch die Anzeige»; keine Doppelmeldung (A-5); keine Ableitung aus veralteten Werten (A-6). | A, M |
| K-09 | Simulatorwerte nach > 15 s «veraltet», bei ≤ 15 s «aktuell» (F-3); «keine Daten», «gespeicherte Meldung», «vor Unterbruch» und «keine Verbindung» unterscheidbar. | A, M |
| K-10 | Bridge: MQTT-Verbindungsstatus online / offline / anderer Text / unbekannt; Rückmeldungen mit Bezeichnung, GA und DPT; Darstellung nach DPT; Übersetzung ergibt Text; AP8-Stände bestätigt, nicht bestätigt, gespeichert, Bridge offline, keine Verbindung. | A, R |
| K-11 | Kein KNX-Verbindungsstatus in Antwort und Oberfläche; fester Hinweis K-R3 sichtbar. | A, M |
| K-12 | Bis zu 10 Teams gleichzeitig; gleiches relatives Topic in mehreren Teams sauber getrennt; Teams nach T-1 bis T-4. | A, R |
| K-13 | Keine MQTT-Publikationen: In allen Tests mit gefälschtem Client bleibt die Zahl der `publish`-Aufrufe 0; im realen Test zeigt das Broker-Log keine Publikation der Client-ID `ga-dz-<h>`. | A, R |
| K-14 | `StatusApi` bietet genau eine öffentliche Methode an; aus dem Statusfenster ist keine Methode der `DozentenApi` aufrufbar (S-3). | A, M |
| K-15 | Lebenszyklus L-1 bis L-6: ein Fenster bei Mehrfachöffnen; Statusfenster schliessen lässt die Hauptanwendung weiterlaufen; Hauptfenster schliessen und bestätigen schliesst beide, Exit-Code 0, Simulatoren beendet (Logdatei); «Abbrechen» lässt beide offen. | A (Ersatz für `webview`), M, X |
| K-16 | Unterbruch: Broker stoppen → Band «keine Verbindung» innerhalb von 2 s; nach dem Neustart werden die Simulatorwerte innerhalb von 10 s wieder «aktuell»; Bridge-Werte zuerst «gespeichert» bzw. «nicht bestätigt», dann nach Live-Meldung bestätigt. | R |
| K-17 | Bestehende Steuerfunktionen unverändert: Simulatoren starten, stoppen, neu starten, Mappings, Broker speichern; Monitor- und Zustände-Reiter zeigen dasselbe wie vor AP14. | A (Regression), M |
| K-18 | Regression: gesamter Testlauf zweimal ohne Fehler (Bezug: zuletzt 1463 Tests nach CLAUDE.md; neue AP14-Tests kommen hinzu), GUI-Selbsttest 103/103, Prüfsummen gültig. | A, M |
| K-19 | EXE: `dozent.exe` baut ausserhalb von OneDrive; Pflichtdateien inklusive der drei neuen Webdateien vorhanden; X-1 bis X-6 bestanden. | X |
| K-20 | Last: Mit 10 Simulatoren und offenem Statusfenster bleibt die CPU-Last der Dozenten-Anwendung in derselben Grössenordnung wie die P8-Messung in AP9. Die genaue Schwelle wird in AP14.0 festgelegt [Entscheid offen, O-12]. | R |

---

## 8. Testkonzept

**Grundsätze**
- `unittest` wie bisher; gefälschter Paho-Client und einstellbare Uhr nach dem Muster von `tests/dozent/test_ap8_zustaende.py`.
- Jeder Test mit Monitor prüft zusätzlich «0 × publish».
- Tests laufen offline. Reale Tests nur mit lokalem Broker; nie mit `test.mosquitto.org`.
- In diesem Arbeitsschritt wird kein Test ausgeführt.

**Automatisierte Tests (A)**

| Datei | Inhalt | Kriterien |
|---|---|---|
| `test_ap14_monitor.py` | Ablage aller 17 Pfade je Team; Online-Status live/gespeichert/leer; unbekannte Pfade gezählt; Steuer-Topics nicht abgelegt; Leeren bei `konfigurieren`/`stoppen`; Verhalten bei Wiederverbindung (D-3); Ringpuffer und AP8-Ablage unverändert; Belastung mit mehreren Threads gleichzeitig | K-01, K-02, K-09, K-12, K-13 |
| `test_ap14_aufbereitung.py` | Bereiche und Balkenanteile; Grenzen B-2/B-3; Einheiten; LEDs; Filtertexte inklusive fehlerhafter Formen; Alarmstufen; A-3 bis A-6 an den Grenzen; DPT-Darstellung inklusive Übersetzung; Datenstände mit Uhr | K-03 bis K-11 |
| `test_ap14_api.py` | Format E11; T-1 bis T-4; Zwischenspeicher und Ungültigkeit nach Mapping-Änderung; Mapping-Fehler; genau eine öffentliche Methode in `StatusApi` | K-10, K-12, K-14 |
| `test_ap14_fenster.py` | Fensterverwaltung mit Ersatz für `webview`: L-1, L-2, L-3, L-4, L-6, L-8 | K-15 |
| bestehende Tests | unverändert, insbesondere `test_ap5_3_monitor.py`, `test_ap8_zustaende.py` (u. a. `test_z2_nur_bridge_status_und_ringpuffer_unveraendert`), `test_api.py`, `test_app.py`, `test_herunterfahren.py` | K-17, K-18 |

**Manuelle bzw. halbautomatische Prüfungen (M)**

| Nr. | Inhalt |
|---|---|
| M-1 | Statusfenster mit 2, 4 und 10 Teams (Testdaten aus einem Hilfsskript); Sichtprüfung der Dichten |
| M-2 | Alle LED-, Alarm- und Datenstände sichtbar unterscheidbar, auch ohne Farbe (Graustufen-Aufnahme) |
| M-3 | Detailansicht öffnen und schliessen (falls O-10 angenommen) |
| M-4 | Lesbarkeit aus etwa 3 m auf einem Beamer oder grossen Bildschirm [Vorschlag] |
| M-5 | Lebenszyklus L-1 bis L-6 am echten Fenster, mit Logdatei und Exit-Code |
| M-6 | GUI-Selbsttest des Hauptfensters 103/103; `statusanzeige_selbsttest.py` |

**Reale Integrationstests (R), lokaler Mosquitto**

| Nr. | Inhalt |
|---|---|
| R-1 | 3 Simulatoren aus der Dozenten-Anwendung; alle Werte je Team sichtbar und richtig zugeordnet |
| R-2 | Eine Bridge mit KNX Virtual (nacheinander, Einschränkung G1); Rückmeldungen mit Bezeichnungen; Bridge stoppen → offline; neu starten → zuerst nicht bestätigt, dann bestätigt |
| R-3 | Filterstörung auslösen, z. B. mit Startwert `betriebsstunden` über 50 ([Code] `:231–233`; danach Zufall mit 8 % je Schritt); Störung rot hervorgehoben, CO₂- bzw. pH-Ableitung richtig |
| R-4 | Broker stoppen und wieder starten (K-16) |
| R-5 | 10 Simulatoren und Lastmessung (K-20); Broker-Log ohne Publikation der Dozenten-Client-ID (K-13) |

**EXE-Prüfung (X)**, Build ausserhalb von OneDrive, z. B. `%LOCALAPPDATA%\Temp\transferarbeit_exe_ap14`, nie im Repository (wie AP10)

| Nr. | Inhalt |
|---|---|
| X-1 | Build mit `scripts/exe_bauen.py`; Pflichtdateien vorhanden, inklusive `_internal/web/statusanzeige.html`, `.js`, `.css` |
| X-2 | `dozent.exe` startet; Statusfenster öffnet sich und zeigt Daten (lokaler Broker, mindestens 2 Simulatoren) |
| X-3 | Lebenszyklus L-2 bis L-5 mit der EXE |
| X-4 | Beenden: Exit-Code 0, keine verbleibenden Simulatorprozesse |
| X-5 | Bisherige EXE-Prüfungen der Dozenten-Anwendung aus AP10 unverändert bestanden |
| X-6 | Prüfsummen der gebauten Dateien im Nachweis festgehalten |

KNX aus der EXE bleibt wie bisher ungeprüft, sofern nicht anders entschieden (O-9).

---

## 9. Dokumentations- und Nachweisplan

**Neue Dateien**

| Datei | Zweck | Freigabe |
|---|---|---|
| `docs/arbeitspakete/AP14_konzept_statusanzeige.md` | verbindliches Konzept (AP14.0) | [Freigabe nötig] |
| `docs/arbeitspakete/AP14_statusanzeige.md` | Arbeitspaketprotokoll mit Schritten, Befunden, Kriterien K-01 bis K-20, Abnahme | mit AP14 |
| `docs/arbeitspakete/nachweise/AP14/` | Testausgaben, Ergebnis AP14.1, Lebenszyklus, Unterbruch, Lastmessung, EXE-Prüfung und Prüfsummen, Bildschirmaufnahmen (2, 4, 10 Teams, Störung, ohne Verbindung), `BILDER.md` | mit AP14 |
| `tests/pywebview_test/ap14_zweites_fenster.py` | Machbarkeitstest AP14.1 | Ablage freigegeben (F-10); Durchführung [Freigabe nötig] |
| `tests/dozent/test_ap14_*.py`, `tests/dozent/statusanzeige_selbsttest.py` | Tests | mit AP14 |
| `src/dozent/statusanzeige.py`, `src/web/statusanzeige.html`, `.js`, `.css` | Umsetzung | mit AP14 |

**Anzupassende Dateien**

| Datei | Zweck | Freigabe |
|---|---|---|
| `docs/bedienung/dozent.md` | neues Kapitel «Statusanzeige» (nach Kapitel 7): Öffnen und Schliessen, Aufbau, Legende, Datenstände, Hinweise zu Alarmvorrang, abgeleiteten Prüfungen und fehlendem KNX-Status; neue Bildschirmaufnahme | mit AP14.9 |
| `docs/bedienung/einschraenkungen.md` | ein Alarmtext gleichzeitig; abgeleitete Prüfungen nur CO₂ und pH; Einheiten nur soweit belegt; Bezeichnungen aus der Datenbank (E37); kein KNX-Status | mit AP14.9 |
| `docs/architektur/gesamtarchitektur.md` | zwei Fenster, `StatusApi`, Simulator-Ablage, Thread-Tabelle (Abschnitt 413) | mit AP14.9 |
| `docs/architektur/entscheidungsprotokoll.md` | E38 (Variante A, Read-only-API, F-1 bis F-10) | [Freigabe nötig] mit AP14.0 |
| `scripts/exe_bauen.py` | Pflichtliste um die drei neuen Webdateien erweitern | [Freigabe nötig] (O-6) |
| `src/dozent/monitor.py`, `api.py`, `app.py`, `src/web/index.html`, `app.js` | Umsetzung | mit AP14 |
| `README.md` | Projektstand: AP14 als Kann-Ziel nach v1.0.0; Bedienhinweis | [Freigabe nötig] (O-8) |
| `CLAUDE.md` | Abschnitt 8 «Projektstand»; Ordnerstruktur bleibt unverändert, da keine neuen Ordner entstehen | [Freigabe nötig] (O-8) |
| `.gitattributes` | Regel `nachweise/AP14/** -text`, wie bei AP10 und AP13 | [Freigabe nötig] (O-7) |
| `tests/LIESMICH.md` | neue Testdateien und Selbsttest aufführen | mit AP14.9 |

**Nicht angepasst:** alle Protokolle und Abnahmen bis AP13, die Schlussabnahme, `docs/planung/`, `bewertung/`, `original/`.

---

## 10. Aufwandsschätzung und Risiken

### 10.1 Aufwand (Planwerte, kein Ist-Aufwand)

| Bereich | Schritte | AT |
|---|---|---:|
| **Technische Umsetzung** | AP14.1 0,50 · AP14.2 0,50 · AP14.3 0,75 · AP14.4 0,50 · AP14.5 0,50 · AP14.6 1,25 · AP14.7 0,25 | **4,25** |
| **Tests und Fehlerbehebung** | automatisierte Tests in AP14.2 bis AP14.5 0,50 · Regression, manuelle und reale Tests in AP14.8 0,50 · Fehlerbehebung (Reserve) 0,50 | **1,50** |
| **EXE-Build und EXE-Prüfung** | AP14.8 | **0,50** |
| **Dokumentation und Nachweise** | AP14.0 0,25 · AP14.9 0,75 | **1,00** |
| **Gesamt** | | **7,25** |

**Einordnung**
- Unsicherheit etwa ±30 %, also 5 bis 9,5 AT. Am grössten ist sie bei AP14.1 (Fensterverhalten) und AP14.6 (Oberfläche).
- Technisch gesamt (ohne Dokumentation): 6,25 AT. Dokumentation separat: 1,00 AT. Nach F-13 zählt Dokumentationsaufwand nicht zur 30-AT-Obergrenze.
- **Budget:** Nach CLAUDE.md, Abschnitt 7 (E-R-3, F-13), ist der Gesamtverbrauch seit dem 07.12.2026 nicht belegt; der Ist-Aufwand ab 08.12.2026 ist nicht erfasst. Ob die Obergrenze von höchstens 30 AT technisch bisher eingehalten wurde oder mit AP14 eingehalten werden kann, ist **weder belegt noch widerlegt**. Dieser Vorschlag macht dazu keine Aussage. Die Entscheidung liegt beim Auftraggeber (O-11).
- **Ist-Aufwand:** Für AP14 wird empfohlen, den Ist-Aufwand je Schritt mit Zeitangabe zu erfassen [Vorschlag; Entscheid offen, O-13].

### 10.2 Risiken

| Nr. | Risiko | Wahrscheinlichkeit / Wirkung | Massnahme |
|---|---|---|---|
| R1 | Anwendung beendet sich nicht, wenn das Statusfenster offen bleibt (P-2) | sicher ohne Massnahme / hoch | L-4 ist Pflicht; AP14.1; K-15 |
| R2 | `destroy()` im Ereignis `closed` blockiert oder wirft | unbekannt / mittel | AP14.1; Rückfallebene L-9 |
| R3 | Statusfenster kommt beim erneuten Öffnen nicht in den Vordergrund | mittel / gering | AP14.1; notfalls Hinweis in der Anleitung |
| R4 | Last unter der Monitor-Sperre | gering / mittel | kurze Kopie ohne Netz; K-20 |
| R5 | Häufige Datenbankzugriffe | mittel / gering | Zwischenspeicher; Messung |
| R6 | Abweichung der Bezeichnungen von der Team-Datei (E37) | bekannt / mittel | Vermerk K-R5; `einschraenkungen.md` |
| R7 | Fehldeutung der Bridge-Anzeige als KNX-Status | mittel / mittel | Beschriftung und Hinweis K-R3; K-11 |
| R8 | Fehldeutung abgeleiteter Meldungen als Simulatoralarm | mittel / mittel | eigene Zeile, Vorsatz, gestrichelter Rand; K-08 |
| R9 | Regression in Monitor, Reiter «Zustände» oder Herunterfahren | gering / hoch | getrennte Ablage; unveränderte Tests; SA-3 zweimal |
| R10 | Abgeleitete Bereiche (F-2) stimmen nach einer Änderung des Simulators nicht mehr | gering / gering | Test K-03 gegen `HallenbadSimulation` |
| R11 | Bildschirmaufnahmen enthalten persönliche Angaben | gering / mittel | nur Testdaten wie in S4; Durchsicht vor Ablage |
| R12 | Budget überschritten | nicht beurteilbar | O-11; Aufwand je Schritt erfassen (O-13) |

---

## 11. Noch offene Entscheidungen

| Nr. | Frage | Vorschlag |
|---|---|---|
| **O-1** [Entscheid offen] | Was heisst «konfigurierte Teams» (F-7)? Die Datenbank enthält immer alle Teams 1–10 ([Code] `datenbank.py:294–306`). Gilt «konfiguriert» = «aktiv»? | konfiguriert = aktiv; sonst würden immer 10 Kacheln erscheinen und der Zusatz «Teams mit Daten» wäre ohne Wirkung |
| **O-2** [Entscheid offen] | Einheit bei DPT 5.003: Im Code steht nur der Name «Winkel» (`dpt.py:48`), kein Zeichen. Zeigt die Anzeige «°» oder nur den Namen «Winkel»? | «°», gekennzeichnet als Einheit des DPT «Winkel» |
| **O-3** [Freigabe nötig] | Freigabe dieses Vorschlags und Beginn von AP14.0 (Konzeptdatei, E38) | – |
| **O-4** [Freigabe nötig] | Durchführung des Machbarkeitstests AP14.1 | nach AP14.0 |
| **O-5** [Freigabe nötig] | Beginn der Umsetzung AP14.2 bis AP14.7, abhängig vom Ergebnis AP14.1 | Entscheidungsstelle nach AP14.1 |
| **O-6** [Freigabe nötig] | Anpassung der Pflichtliste in `scripts/exe_bauen.py` (bestehende Datei) | drei Einträge ergänzen |
| **O-7** [Freigabe nötig] | `.gitattributes`-Regel `nachweise/AP14/** -text` | wie AP10 und AP13 |
| **O-8** [Freigabe nötig] | Nachführung von `README.md` und `CLAUDE.md` (Projektstand) | erst nach der Abnahme von AP14 |
| **O-9** [Entscheid offen] | Wird die Statusanzeige der EXE auch mit einer realen Bridge und KNX Virtual geprüft, oder genügt die Prüfung mit Simulatoren und lokalem Broker? | EXE mit Simulatoren; KNX-Realtest mit der Python-Fassung (R-2) |
| **O-10** [Entscheid offen] | Detailansicht einer Kachel aufnehmen? Sie ist reine Anzeige. | aufnehmen; ohne sie sind Energie, Wetter und Bridge-Einzelwerte bei 5–10 Teams nicht sichtbar |
| **O-11** [Entscheid offen] | Budget: Wird AP14 trotz nicht belegtem Gesamtverbrauch geplant, und mit welcher Obergrenze? | Entscheidung des Auftraggebers |
| **O-12** [Entscheid offen] | Schwelle für die Lastmessung K-20 | in AP14.0 festlegen, z. B. höchstens das Doppelte der P8-Messung |
| **O-13** [Entscheid offen] | Ist-Aufwand für AP14 je Schritt erfassen? | ja, mit Zeitangabe |
| **O-14** [Freigabe nötig] | Commit, Push und ein allfälliger neuer Tag nach der Abnahme (z. B. `v1.1.0`) | separat nach der Abnahme; `v1.0.0` bleibt unverändert |
| **O-15** [Freigabe nötig] | Separate Abnahme von AP14 (F-9), mit Kriterien K-01 bis K-20 | nach AP14.9 |

---

## 12. Abgrenzung zwischen Vorschlag und Umsetzung

- *Stand des Arbeitsvorschlags Fassung 2; seit dem 31.12.2026 gilt Abschnitt 0.*
- Dieses Dokument war ein **Vorschlag** im temporären Arbeitsbereich.
- Freigegeben ist bisher nur: die Wahl der Variante A und die Entscheide F-1 bis F-10, darunter die **Ablage** des Machbarkeitsskripts unter `tests/pywebview_test/` (F-10).
- **Nicht freigegeben:** AP14.0 bis AP14.9, die Durchführung von AP14.1, jede Code- oder Dokumentänderung, Tests, EXE-Build, Commit, Push und Tags.
- AP14 ändert nichts an v1.0.0, an der Gesamtschlussabnahme, an den Abnahmen und Einschränkungen der Pakete bis AP13 und am Umfang der Transferarbeit (F-9).
- Simulator, Bridge, Editor, `src/common/` und `original/` bleiben unverändert.

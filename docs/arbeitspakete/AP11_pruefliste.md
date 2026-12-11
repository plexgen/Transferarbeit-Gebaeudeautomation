# AP11 – Ausführbare Prüfliste

| | |
|---|---|
| **Stand** | 11.12.2026, **ausgeführt** (ohne S4/OA-4); Ergebnisse: [AP11-Protokoll](AP11_qualitaetssicherung.md). Die Liste bleibt als Vorlage für Wiederholungen leer |
| **Freigabe** | erteilt am 11.12.2026, auch ohne die S4/OA-4-Ergebnisse |
| **Grundlage** | [AP11-Konzept](AP11_konzept_qualitaetssicherung.md); Befehle aus [tests/LIESMICH.md](../../tests/LIESMICH.md) |
| **Referenz** | AP9 (08.12.2026), zweimal: 1335 Tests OK, GUI-Selbsttest 103/103 |
| **Dauer** | ein Durchgang etwa 5 bis 10 Minuten Rechenzeit; drei Durchgänge |

Ein Wert aus der Spalte «Soll» ist kein Ergebnis. Eingetragen wird nur, was gemessen wurde.

## 1. Voraussetzungen

| ☐ | Nr. | Voraussetzung | Prüfung | Soll |
|---|---|---|---|---|
| ☐ | VS-1 | S4/OA-4 durchgeführt und ausgewertet | Formular vorhanden | Befunde als Q-13 im Konzept eingetragen |
| ☐ | VS-2 | Entscheid E-R-12 liegt vor | Konzept, Kapitel 8 | entschieden |
| ☐ | VS-3 | AP11 ist freigegeben | Nachricht des Auftraggebers | Wortlaut im AP11-Protokoll zitiert |
| ☐ | VS-4 | Ausgangsstand bekannt | `git status --short`, `git rev-parse HEAD` | notiert; keine Änderung in `src/`, `tests/`, `config/`, `original/` |
| ☐ | VS-5 | Richtige Umgebung | `python --version`, `python -m pip list` | Python 3.14.10; paho-mqtt 2.2.0, xknx 3.20.0, pywebview 6.2.1 |
| ☐ | VS-6 | Keine störenden Programme | Dozenten-Anwendung, Bridges und Mosquitto geschlossen | keine |
| ☐ | VS-7 | Bildschirmsitzung | Bildschirm entsperrt | sonst werden GUI-Tests übersprungen; das ist kein Nachweis |
| ☐ | VS-8 | Ablage | Ordner `%LOCALAPPDATA%\Temp\transferarbeit_ap11\` angelegt | vorhanden |

## 2. Durchgang

Ein Durchgang besteht aus R-1 bis R-9. Er läuft **dreimal**: T-0 (vor jeder Änderung), T-2a und T-2b (am Schluss,
direkt nacheinander).

### 2.1 Befehl

Im Projektordner, in PowerShell. `$Lauf` je Durchgang anpassen.

```powershell
$Lauf   = "T0"      # danach "T2a", "T2b"
$Python = "$env:USERPROFILE\venvs\transferarbeit\Scripts\python.exe"
$Ablage = "$env:LOCALAPPDATA\Temp\transferarbeit_ap11\$Lauf"
$env:PYTHONIOENCODING = "utf-8"
New-Item -ItemType Directory -Force $Ablage | Out-Null
$Suiten = [ordered]@{ grundlagen = "test_*.py"; bridge = "test_*.py"; gui = "test_*.py"
                      dozent = "test_*.py"; simulator = "test_[pst]*.py" }
foreach ($s in $Suiten.Keys) {
    cmd /c "`"$Python`" -B -W error::DeprecationWarning -m unittest discover -s tests/$s -t tests/$s -p `"$($Suiten[$s])`" > `"$Ablage\$s.txt`" 2>&1"
    Add-Content "$Ablage\exit.txt" "$s $LASTEXITCODE"
}
cmd /c "`"$Python`" -B tests/dozent/gui_selbsttest.py > `"$Ablage\gui_selbsttest.txt`" 2>&1"
Add-Content "$Ablage\exit.txt" "gui_selbsttest $LASTEXITCODE"
cmd /c "`"$Python`" -m pip check > `"$Ablage\pip_check.txt`" 2>&1"
Add-Content "$Ablage\exit.txt" "pip_check $LASTEXITCODE"
Get-Content "$Ablage\exit.txt"
```

- Der GUI-Selbsttest öffnet etwa 80 Sekunden lang ein Fenster. In dieser Zeit nichts anklicken.
- Im Ordner `tests/simulator` **nur** das Muster `test_[pst]*.py`. Jedes weitere Muster verbindet sich mit einem
  öffentlichen Broker.

### 2.2 Sollwerte

| Nr. | Prüfung | Soll | Nachweis | T-0 | T-2a | T-2b |
|---|---|---|---|---|---|---|
| R-1 | `tests/grundlagen` | 312 OK, Exit 0 | `grundlagen.txt` | | | |
| R-2 | `tests/bridge` | 539 OK, Exit 0 | `bridge.txt` | | | |
| R-3 | `tests/gui` | 146 OK, 0 übersprungen, Exit 0 | `gui.txt` | | | |
| R-4 | `tests/dozent` | 302 OK, Exit 0 (etwa 105 s) | `dozent.txt` | | | |
| R-5 | `tests/simulator` (`test_[pst]*.py`) | 36 OK, Exit 0 | `simulator.txt` | | | |
| – | Summe R-1 bis R-5 | **1335 OK** | – | | | |
| R-6 | GUI-Selbsttest | **103/103**, Exit 0 | `gui_selbsttest.txt` | | | |
| R-7 | `pip check` | `No broken requirements found.` | `pip_check.txt` | | | |
| R-8 | Statische Prüfungen (Kapitel 2.3) | OK, Exit 0 | `statisch.txt` | | | |
| R-9 | Prüfsummen (Kapitel 2.4) | alle gleich | `pruefsummen.txt` | | | |

Bekannt und kein Fehler: die Meldung `invalid command name "…_takt"` in `gui.txt` (Q-3).

### 2.3 Statische Prüfungen (R-8)

Die Prüfungen laufen in R-2 und R-3 bereits mit. Einzeln:

```powershell
Push-Location tests/bridge
cmd /c "`"$Python`" -B -W error::DeprecationWarning -m unittest test_isolation test_vermittler.TestRahmen.test_v19_statisch test_knx_kanal.TestStatisch test_lebenszyklus.TestStatisch > `"$Ablage\statisch.txt`" 2>&1"
Pop-Location
```

### 2.4 Prüfsummen (R-9)

In Git Bash, im Projektordner:

```bash
sha256sum original/* "config/test/KNX Virtual Schalter.knxproj"
find bewertung -type f -exec sha256sum {} + | sort | sha256sum
(cd docs/arbeitspakete/nachweise/AP9 && sed -E 's/^([0-9a-f]{64}) +[0-9]+ +/\1  /' SHA256SUMS.txt | sha256sum -c --quiet -) && echo AP9 ok
(cd docs/arbeitspakete/nachweise/AP7.7 && sed -E 's/^([0-9a-f]{64}) +[0-9]+ +/\1  /' SHA256SUMS.txt | sha256sum -c --quiet -) && echo AP7.7 ok
git status --short
```

| Datei | Soll (SHA-256) |
|---|---|
| `original/Python_und_MQTT.py` | `18bb2bd950ad770a91fbc0ea5d5258340ab11abdd0cf03ea99c1d99275fe04c6` |
| `original/hallenbad_mit_filterfehler_Teams.py` | `3f322dd900a45cddb65c7187f594899e2529334cf2aefeb98df010905caa2d51` |
| `original/knx_mqtt_bridge_etsprojekt_licht_dimmer_jalousie_rollladen.py` | `18c6ce740e8bf240e0bf7a9ca43543b1676146b530f4e9c816058d7bbc944801` |
| `original/sabotage_lernplattform_automatisiert_True_statt_true.py` | `902dbf52181dbc2f08114d5d5af010306d566b05ccae8d6bb70b3ab90c1c968a` |
| `config/test/KNX Virtual Schalter.knxproj` | `f24b546c909027acc7635f65664ad669591d2ca2b562be7e075c159930c1b4b2` |
| `bewertung/` (nur Gesamtprüfsumme, Inhalte nicht lesen) | `c27a9b1d2e48926f9ba0344b4ea9efeeb5748f07392d59cabb7f72ef035de961` |

## 3. Einzelprüfungen der Mängel

| ☐ | Nr. | Was tun | Soll | Nachweis |
|---|---|---|---|---|
| ☐ | Q-1 | Docstring in `src/common/einzelinstanz.py` lesen | Befund besteht noch; übergeben, nicht ändern | Dateizeile |
| ☐ | Q-2 | keine Codeänderung. Prüfen, ob die Abhilfe in `installation.md`, `dozent.md`, `bridge.md` und `einschraenkungen.md` steht | vorhanden | Fundstellen |
| ☐ | Q-3 | in `gui.txt` nach `_takt` suchen | Meldung vorhanden oder nicht, ohne Testfehler | Anzahl |
| ☐ | Q-4 | S4-Ergebnis der B-Zellen und E-R-12 übernehmen | Klasse festgelegt | Verweis auf S4 |
| ☐ | Q-5, Q-6, Q-7, Q-9, Q-10 | Eintrag prüfen | in `einschraenkungen.md` oder im Herkunftsprotokoll vorhanden | Fundstellen |
| ☐ | Q-8 | S4-Zelle B-150-dlg übernehmen | bestanden oder Befund | Verweis auf S4 |
| ☐ | Q-11 | als Grenze bestätigen | in `einschraenkungen.md` vorhanden | Fundstelle |
| ☐ | Q-12 | OA-3 nicht ändern; Beschreibung in `dozent.md` 5.3 prüfen | vorhanden | Fundstelle |
| ☐ | Q-13 | je S4-Befund eine Zeile: Klasse, Ort, geschützt ja/nein, Empfehlung | vollständig | Tabelle im Protokoll |
| ☐ | Q-14 | direkte und mittelbare Pakete in `installation.md` 3.4 mit `pip list` vergleichen | Tabelle stimmt oder Abweichung notiert; keine Fixierung | `pip_list.txt` |

## 4. Befunde und Abbruch

| Fall | Was tun |
|---|---|
| Ein Test schlägt fehl | Lauf zu Ende führen, Ausgabe sichern, **diese Suite einmal** wiederholen. Beide Ergebnisse dokumentieren, auch wenn die Wiederholung grün ist |
| Weniger Tests als im Soll | Ursache klären (übersprungen, Muster, fehlende Datei); bis dahin nicht bestanden |
| Mehr Tests als im Soll | Herkunft klären; neue Tests brauchen eine Freigabe |
| Fehler in einem geschützten Bereich | **nur dokumentieren und übergeben**: Datei, Zeile, Wirkung, Klasse, Empfehlung. Nicht korrigieren |
| K1-Befund | sofort melden, AP11 anhalten, Entscheid abwarten |
| Prüfsumme weicht ab | **sofort abbrechen** und melden; nichts zurücksetzen |
| Unerwartete Verbindung nach aussen | **sofort abbrechen**, Lauf als ungültig dokumentieren |

## 5. Ablage und Abschluss

| ☐ | Nr. | Schritt | Ergebnis |
|---|---|---|---|
| ☐ | AB-1 | Rohausgaben je Durchgang prüfen | `T0\`, `T2a\`, `T2b\` vollständig |
| ☐ | AB-2 | Protokoll `docs/arbeitspakete/AP11_qualitaetssicherung.md` schreiben | Ergebnisse, Befunde, Übergaben |
| ☐ | AB-3 | Ablösung der AP7.6-Einschränkung (K18) vermerken | nur wenn T-2a und T-2b grün sind |
| ☐ | AB-4 | Abnahmekriterien V-AP11-1 bis -7 einzeln bewerten | Tabelle im Protokoll |
| ☐ | AB-5 | Rohausgaben im Repository ablegen | nur nach Freigabe eines Ordners `nachweise/AP11/` |
| ☐ | AB-6 | Commit und Push | nur nach Freigabe |

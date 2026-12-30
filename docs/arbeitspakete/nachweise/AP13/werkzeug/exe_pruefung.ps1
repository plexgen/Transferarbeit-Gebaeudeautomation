# AP13 - Pruefung der Editor-EXE (nur auf diesem PC). Schreibt nur in den Pruefordner -Basis.
#   -Exe      Pfad zu editor.exe          -Vorlage  gueltige Teamdatei Team 1 (wird Arbeitsdatei Team 1)
#   -Aktiv    gueltige Teamdatei Team 2 (wird aktive_konfiguration.json Team 2)
#   -Uia      AP10-Werkzeug uia.ps1 (unveraendert)       -Python  Python fuer die Inhaltspruefung (pruefe_json.py)
param([Parameter(Mandatory=$true)][string]$Exe, [Parameter(Mandatory=$true)][string]$Basis,
      [Parameter(Mandatory=$true)][string]$Vorlage, [Parameter(Mandatory=$true)][string]$Aktiv,
      [Parameter(Mandatory=$true)][string]$Uia, [Parameter(Mandatory=$true)][string]$Python,
      [Parameter(Mandatory=$true)][string]$Pruefer)
$ErrorActionPreference = "Stop"
$ergebnis = @()
$shell = New-Object -ComObject WScript.Shell
function Schritt($nr, $text, $ok, $detail) {
    $script:ergebnis += [pscustomobject]@{Nr=$nr; Schritt=$text; Ergebnis=$(if ($ok) {"OK"} else {"FEHLER"}); Detail=$detail}
}
function Lauf($argumente) {
    $p = Start-Process -FilePath $Exe -ArgumentList $argumente -PassThru -WindowStyle Hidden
    if (-not $p.WaitForExit(60000)) { $p.Kill(); return -1 }
    return $p.ExitCode
}
function Fenster-Abwarten($p) {
    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep -Milliseconds 500
        $p.Refresh()
        if ($p.MainWindowTitle) { return $p.MainWindowTitle }
    }
    return ""
}
function Strg-S($p) {
    $aktiviert = $shell.AppActivate($p.Id)
    Start-Sleep -Milliseconds 800
    $shell.SendKeys("^s")
    Start-Sleep -Seconds 2
    return $aktiviert
}
function Inhalt($pfad, $team) { return (& $Python -B $Pruefer $pfad $team) -join " " }

if (Test-Path $Basis) { Remove-Item -Recurse -Force $Basis }
New-Item -ItemType Directory -Force (Join-Path $Basis "team1"), (Join-Path $Basis "team2") | Out-Null
$arbeit = Join-Path $Basis "team1\team_mapping.json"
Copy-Item $Vorlage $arbeit
$hashVorher = (Get-FileHash $arbeit -Algorithm SHA256).Hash
$inhaltVorher = Inhalt $arbeit 1

$c = Lauf @("--help");                                   Schritt 1 "editor.exe --help" ($c -eq 0) "Exit-Code $c"
$c = Lauf @("--team", "11", "--konfig", "`"$Basis`"");   Schritt 2 "editor.exe --team 11 (ungueltig)" ($c -eq 2) "Exit-Code $c"

$p = Start-Process -FilePath $Exe -ArgumentList @("--team", "1", "--konfig", "`"$Basis`"") -PassThru
$titel = Fenster-Abwarten $p
Schritt 3 "Start --team 1 mit Arbeitsdatei: Fenster erscheint" ($titel -eq "Mapping-Editor – Team 1") "Fenstertitel '$titel' (ohne Punkt: keine ungespeicherten Aenderungen)"
$sperre = Test-Path (Join-Path $Basis "team1\editor.lock")
Schritt 4 "Sperrdatei editor.lock im Teamordner" $sperre "vorhanden: $sperre"

$zweit = Start-Process -FilePath $Exe -ArgumentList @("--team", "1", "--konfig", "`"$Basis`"") -PassThru
$meldung = (& powershell -NoProfile -ExecutionPolicy Bypass -File $Uia warte-fenster $zweit.Id 30) -join " "
Schritt 5 "Zweiter Start Team 1: Meldungsfenster" ($meldung -eq "Fenster: Mapping-Editor läuft bereits") "UIA: $meldung"
$klick = (& powershell -NoProfile -ExecutionPolicy Bypass -File $Uia klick $zweit.Id "OK" 1 15) -join " "
if (-not $zweit.WaitForExit(20000)) { $zweit.Kill() }
Schritt 6 "Meldung mit OK bestaetigt, Exit-Code" ($klick -like "ausgeloest*" -and $zweit.ExitCode -eq 2) "UIA: $klick; Exit-Code $($zweit.ExitCode)"

$versuche = 0
do {
    $versuche++
    $aktiviert = Strg-S $p
    $sicherungen = @(Get-ChildItem (Join-Path $Basis "team1\editor_sicherungen") -Filter "team_mapping_*.json" -ErrorAction SilentlyContinue)
} while ($sicherungen.Count -eq 0 -and $versuche -lt 3)
$sicherungOk = $sicherungen.Count -eq 1 -and (Get-FileHash $sicherungen[0].FullName -Algorithm SHA256).Hash -eq $hashVorher
Schritt 7 "Strg+S Team 1: Sicherung der vorherigen Fassung" $sicherungOk "Versuche Strg+S: $versuche; Fenster aktiviert: $aktiviert; Sicherungen: $($sicherungen.Count); Sicherung = vorherige Fassung: $sicherungOk"
$inhaltNachher = Inhalt $arbeit 1
Schritt 8 "Strg+S Team 1: Arbeitsdatei gueltig, Inhalt unveraendert" ($inhaltNachher -eq $inhaltVorher -and $inhaltNachher -like "OK*") "$inhaltNachher"

$beendet = $p.CloseMainWindow() -and $p.WaitForExit(20000)
if (-not $p.HasExited) { $p.Kill() }
Schritt 9 "Fenster schliessen (WM_CLOSE) nach dem Speichern" ($beendet -and $p.ExitCode -eq 0) "beendet: $beendet, Exit-Code $($p.ExitCode)"

Copy-Item $Aktiv (Join-Path $Basis "team2\aktive_konfiguration.json")
$hashAktiv = (Get-FileHash (Join-Path $Basis "team2\aktive_konfiguration.json") -Algorithm SHA256).Hash
$q = Start-Process -FilePath $Exe -ArgumentList @("--team", "2", "--konfig", "`"$Basis`"") -PassThru
$titel2 = Fenster-Abwarten $q
Schritt 10 "Start --team 2 ohne Arbeitsdatei, mit aktiver Bridge-Konfiguration" ($titel2 -eq "● Mapping-Editor – Team 2") "Fenstertitel '$titel2' (Punkt: noch nicht gespeichert)"
$arbeit2 = Join-Path $Basis "team2\team_mapping.json"
$versuche2 = 0
do { $versuche2++; $aktiviert2 = Strg-S $q } while (-not (Test-Path $arbeit2) -and $versuche2 -lt 3)
$inhalt2 = Inhalt $arbeit2 2
$inhaltAktiv = Inhalt (Join-Path $Basis "team2\aktive_konfiguration.json") 2
Schritt 11 "Strg+S Team 2: Arbeitsdatei angelegt, gleicher Inhalt wie aktive Konfiguration" ($inhalt2 -eq $inhaltAktiv -and $inhalt2 -like "OK*") "Versuche Strg+S: $versuche2; Fenster aktiviert: $aktiviert2; $inhalt2"
$hashAktivNachher = (Get-FileHash (Join-Path $Basis "team2\aktive_konfiguration.json") -Algorithm SHA256).Hash
Schritt 12 "Aktive Bridge-Konfiguration Team 2 unveraendert" ($hashAktiv -eq $hashAktivNachher) "SHA-256 gleich: $($hashAktiv -eq $hashAktivNachher)"
$beendet2 = $q.CloseMainWindow() -and $q.WaitForExit(20000)
if (-not $q.HasExited) { $q.Kill() }
Schritt 13 "Fenster Team 2 schliessen" ($beendet2 -and $q.ExitCode -eq 0) "beendet: $beendet2, Exit-Code $($q.ExitCode)"

$fremd = @(Get-ChildItem (Join-Path $Basis "team1") -Recurse -File | Where-Object { $_.Name -notmatch '^(team_mapping\.json|editor\.lock|team_mapping_\d{8}-\d{6}-\d{6}\.json)$' })
$aktiv1 = Test-Path (Join-Path $Basis "team1\aktive_konfiguration.json")
Schritt 14 "Team 1: keine aktive Konfiguration, keine weiteren Dateien" (-not $aktiv1 -and $fremd.Count -eq 0) "aktive_konfiguration.json: $aktiv1; weitere Dateien: $($fremd.Count)"

$ergebnis | Format-Table -AutoSize | Out-String -Width 240
"Gesamt: $(@($ergebnis | Where-Object Ergebnis -eq 'OK').Count)/$($ergebnis.Count) OK"
if (@($ergebnis | Where-Object Ergebnis -ne "OK").Count -eq 0) { exit 0 } else { exit 1 }

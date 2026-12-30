$ErrorActionPreference = "Stop"
$sp = "C:\Users\<BENUTZER>\AppData\Local\Temp\claude\8a27c605535dfc89\aef16ec9-013a-4c47-ae7b-18e658ed147b\scratchpad"
$t = "$sp\f9c_nachher"
if (Test-Path $t) { throw "existiert: $t" }
$quelle = "c:\Users\<BENUTZER>\OneDrive - TEKO Schweizerische Fachschule AG\KI-Tools im Alltag_TEKO Seminar\Transferarbeit\Claude_Code\scripts\zr_rechner2.ps1"
# Uebergabeordner nachbilden: Platzhalter-EXE, SHA256SUMS_exe.txt, Teamordner unter eigenem Basisordner
New-Item -ItemType Directory "$t\uebergabe\bridge", "$t\uebergabe\editor", "$t\konfig\team1", "$t\anderer" | Out-Null
Copy-Item $quelle "$t\uebergabe\zr_rechner2.ps1"
Set-Content "$t\uebergabe\bridge\bridge.exe" "platzhalter bridge" -Encoding ascii
Set-Content "$t\uebergabe\editor\editor.exe" "platzhalter editor" -Encoding ascii
$h1 = (Get-FileHash "$t\uebergabe\bridge\bridge.exe").Hash.ToLower(); $h2 = (Get-FileHash "$t\uebergabe\editor\editor.exe").Hash.ToLower()
Set-Content "$t\uebergabe\SHA256SUMS_exe.txt" "$h1 *bridge/bridge.exe`n$h2 *editor/editor.exe" -Encoding ascii
Set-Content "$t\konfig\team1\bridge.json" '{"broker": "127.0.0.1"}' -Encoding ascii
Set-Content "$t\konfig\team1\team_mapping.json" '{}' -Encoding ascii
Set-Content "$t\konfig\team1\bridge.log" 'testzeile' -Encoding ascii
$s = "$t\uebergabe\zr_rechner2.ps1"
Set-Location $env:TEMP   # Arbeitsordner bewusst nicht der Skriptordner
$fall = 0
function Lauf([string]$name, [string[]]$a) {
    $script:fall++
    "=== P$($script:fall) $name"
    $out = & powershell -NoProfile -ExecutionPolicy Bypass -File $s @a 2>&1 | Out-String
    "Exit $LASTEXITCODE"
    $out.TrimEnd()
}
Lauf "pruefen ohne -Ordner (Fehlerfall vor der Korrektur)" @("pruefen", "-Konfig", "$t\konfig")
Lauf "pruefsummen ohne -Ordner" @("pruefsummen", "-Bezeichnung", "test", "-Konfig", "$t\konfig")
Lauf "sammeln ohne -Ordner" @("sammeln", "-Konfig", "$t\konfig")
Lauf "pruefen mit -Ordner (bisheriger Umweg)" @("pruefen", "-Konfig", "$t\konfig", "-Ordner", "$t\uebergabe")
Lauf "pruefsummen mit -Ordner auf anderen Ordner" @("pruefsummen", "-Bezeichnung", "anders", "-Konfig", "$t\konfig", "-Ordner", "$t\anderer")
"=== Ergebnisdateien"
Get-ChildItem $t -Recurse -File | Where-Object { $_.FullName -like "*\nachweise\*" } | ForEach-Object { $_.FullName.Substring($t.Length) }
"=== Nachweise im Arbeitsordner TEMP angelegt? (erwartet: nein)"
Test-Path "$env:TEMP\nachweise"
"=== Teamordner unveraendert"
Get-ChildItem "$t\konfig\team1" | ForEach-Object { "{0} {1}" -f $_.Name, $_.Length }

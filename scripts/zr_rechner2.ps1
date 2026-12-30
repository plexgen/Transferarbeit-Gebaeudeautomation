# Zweitrechner-Test (Testplan docs/planung/Testplan_Zwei_Rechner.md), Rechner 2 (Team).
# Liegt im Uebergabeordner neben den Ordnern bridge\ und editor\ (Kopien von dist\bridge und dist\editor) und der Datei
# SHA256SUMS_exe.txt. Es aendert KEINE Firewall-, Netzwerk- oder VPN-Einstellung. Nachweise entstehen in .\nachweise.
#
#   zr_rechner2.ps1 pruefen [-Rechner1 192.168.x.y]   EXE-Pruefsummen, Adressen, Erreichbarkeit TCP 1883, KNX-Port 3671
#   zr_rechner2.ps1 einrichten -Rechner1 192.168.x.y  bridge.json aus vorlagen\bridge_team<N>.json anlegen (nie ueberschreiben)
#   zr_rechner2.ps1 start-editor | start-bridge        editor.exe bzw. bridge.exe fuer das Team starten
#   zr_rechner2.ps1 pruefsummen -Bezeichnung vorher   SHA-256 der Dateien im Teamordner festhalten (ZR-9, ZR-15)
#   zr_rechner2.ps1 sammeln                           bridge.log, bridge.json, Mapping-Dateien in .\nachweise kopieren
# Gemeinsame Parameter: -Team (Standard 1), -Konfig ORDNER (anderer Basisordner, nur fuer Probelaeufe),
# -Ordner UEBERGABEORDNER (Standard: Ordner dieses Skripts).
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet("pruefen", "einrichten", "start-editor", "start-bridge", "pruefsummen", "sammeln")]
    [string]$Aktion,
    [string]$Rechner1,
    [ValidateRange(1, 10)][int]$Team = 1,
    [string]$Konfig,
    [string]$Bezeichnung = "stand",
    [string]$Ordner
)
$ErrorActionPreference = "Stop"
# Standardwert erst hier setzen: In Windows PowerShell 5.1 ist $PSScriptRoot im param-Block eines erweiterten Skripts
# (mit [Parameter(...)]) beim Aufruf mit -File leer; im Skriptkoerper ist es gesetzt (Befund Zweitrechner-Test 30.12.2026).
if (-not $Ordner) { $Ordner = $PSScriptRoot }
$bridgeExe = Join-Path $Ordner "bridge\bridge.exe"
$editorExe = Join-Path $Ordner "editor\editor.exe"
$nachweise = Join-Path $Ordner "nachweise"
New-Item -ItemType Directory -Force $nachweise | Out-Null
$basis = if ($Konfig) { $Konfig } else { Join-Path $env:LOCALAPPDATA "Transferarbeit-GA\bridge" }
$teamOrdner = Join-Path $basis "team$Team"
function Zeit { (Get-Date).ToString("yyyyMMdd-HHmmss") }
function Konfig-Argumente { if ($Konfig) { return @("--konfig", "`"$Konfig`"") } else { return @() } }
function Ipv4-Pruefen([string]$a) {
    $ip = $null
    if (-not [System.Net.IPAddress]::TryParse($a, [ref]$ip) -or $ip.AddressFamily -ne "InterNetwork") { throw "-Rechner1 muss eine IPv4-Adresse sein: '$a'" }
}

switch ($Aktion) {
    "pruefen" {
        $datei = Join-Path $nachweise "rechner2_pruefen_$(Zeit).txt"
        & {
            "Pruefung Rechner 2, $(Get-Date -Format 'dd.MM.yyyy HH:mm:ss'), Computer $env:COMPUTERNAME, Team $Team"
            "--- ZR-0 Pruefsummen der EXE (Soll: SHA256SUMS_exe.txt)"
            foreach ($z in Get-Content (Join-Path $Ordner "SHA256SUMS_exe.txt")) {
                if ($z -notmatch "^([0-9a-fA-F]{64})\s+\*?(.+)$") { continue }
                $pfad = Join-Path $Ordner ($Matches[2] -replace "/", "\")
                $ist = if (Test-Path $pfad) { (Get-FileHash $pfad -Algorithm SHA256).Hash } else { "FEHLT" }
                "{0}  {1}  {2}" -f $(if ($ist -eq $Matches[1].ToUpper()) { "OK    " } else { "FEHLER" }), $Matches[2], $ist
            }
            "--- IPv4-Adressen (ohne 127.0.0.1 und 169.254.x.x)"
            Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -ne "127.0.0.1" -and $_.IPAddress -notlike "169.254.*" } |
                Select-Object InterfaceAlias, IPAddress, PrefixLength | Format-Table -AutoSize | Out-String -Width 200
            "--- KNX: UDP 3671 auf diesem Rechner belegt (KNX Virtual laeuft)?"
            $u = Get-NetUDPEndpoint -LocalPort 3671 -ErrorAction SilentlyContinue
            if ($u) { $u | ForEach-Object { "{0}:{1} Prozess {2} ({3})" -f $_.LocalAddress, $_.LocalPort, $_.OwningProcess, (Get-Process -Id $_.OwningProcess).ProcessName } } else { "nein" }
            "--- Teamordner $teamOrdner"
            if (Test-Path $teamOrdner) { Get-ChildItem $teamOrdner | Select-Object Name, Length, LastWriteTime | Format-Table -AutoSize | Out-String } else { "nicht vorhanden" }
            if ($Rechner1) {
                Ipv4-Pruefen $Rechner1
                "--- ZR-1 Erreichbarkeit $($Rechner1):1883"
                Test-NetConnection -ComputerName $Rechner1 -Port 1883 -WarningAction SilentlyContinue |
                    Select-Object ComputerName, RemoteAddress, RemotePort, InterfaceAlias, SourceAddress, PingSucceeded, TcpTestSucceeded |
                    Format-List | Out-String
            }
        } | Tee-Object -FilePath $datei
        "Gespeichert: $datei"
    }
    "einrichten" {
        # bridge.exe hat kein --einrichten (AP10 T-4: nur Oberflaeche). Die Vorlage vorlagen\bridge_team<N>.json erzeugt
        # Rechner 1 mit "python -m bridge --einrichten"; hier wird hoechstens die Broker-Adresse ersetzt.
        if (-not $Rechner1) { throw "-Rechner1 (Adresse des Brokers auf Rechner 1) angeben." }
        Ipv4-Pruefen $Rechner1
        $vorlage = Join-Path $Ordner "vorlagen\bridge_team$Team.json"
        if (-not (Test-Path $vorlage)) { throw "Vorlage fehlt: $vorlage" }
        $json = Join-Path $teamOrdner "bridge.json"
        if (Test-Path $json) { "bridge.json besteht bereits und bleibt unveraendert:"; Get-Content $json; break }
        $text = [System.IO.File]::ReadAllText($vorlage)
        if ($text -notmatch '"broker":\s*"[^"]*"') { throw "Vorlage ohne Feld broker: $vorlage" }
        $text = $text -replace '"broker":\s*"[^"]*"', ('"broker": "' + $Rechner1 + '"')
        New-Item -ItemType Directory -Force $teamOrdner | Out-Null
        [System.IO.File]::WriteAllText($json, $text, (New-Object System.Text.UTF8Encoding($false)))
        "bridge.json geschrieben: $json"; Get-Content $json
    }
    "start-editor" {
        $p = Start-Process -FilePath $editorExe -ArgumentList (@("--team", "$Team") + (Konfig-Argumente)) -PassThru
        "editor.exe gestartet, PID $($p.Id)"
    }
    "start-bridge" {
        $p = Start-Process -FilePath $bridgeExe -ArgumentList (@("--team", "$Team") + (Konfig-Argumente)) -PassThru
        "bridge.exe gestartet, PID $($p.Id)"
    }
    "pruefsummen" {
        $datei = Join-Path $nachweise "pruefsummen_$($Bezeichnung)_$(Zeit).txt"
        & {
            "SHA-256 Teamordner $teamOrdner, $(Get-Date -Format 'dd.MM.yyyy HH:mm:ss'), Bezeichnung '$Bezeichnung'"
            Get-ChildItem $teamOrdner -File | Where-Object { $_.Name -like "*.json" } | Sort-Object Name |
                ForEach-Object { "{0}  {1}" -f (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower(), $_.Name }
        } | Tee-Object -FilePath $datei
    }
    "sammeln" {
        $ziel = Join-Path $nachweise "teamordner_$(Zeit)"
        New-Item -ItemType Directory -Force $ziel | Out-Null
        Get-ChildItem $teamOrdner -File | Where-Object { $_.Name -like "*.json" -or $_.Name -like "bridge.log*" } |
            ForEach-Object { Copy-Item $_.FullName $ziel; "kopiert: $($_.Name)" }
        "Ziel: $ziel"
    }
}

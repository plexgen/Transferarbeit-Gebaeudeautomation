# Zweitrechner-Test (Testplan docs/planung/Testplan_Zwei_Rechner.md), Rechner 1 (Lehrperson).
# Hilfsskript nur fuer den Test. Es aendert KEINE Firewall-, Netzwerk-, Dienst- oder VPN-Einstellung und keine
# Teamkonfiguration. Alle Dateien entstehen im Arbeitsordner (Standard %LOCALAPPDATA%\Temp\transferarbeit_zr).
#
#   zr_rechner1.ps1 vorpruefung                       Stand von Rechner 1 erfassen (nur lesen)
#   zr_rechner1.ps1 broker-start -NurLokal            eigener Mosquitto nur auf 127.0.0.1 (Probelauf)
#   zr_rechner1.ps1 broker-start -Adresse 192.168.x.y eigener Mosquitto auf 127.0.0.1 und dieser LAN-/VPN-Adresse
#   zr_rechner1.ps1 broker-start -Adresse ... -NurKonfig   nur die Konfigurationsdatei schreiben, nicht starten
#   zr_rechner1.ps1 broker-stopp                      den mit diesem Skript gestarteten Mosquitto beenden
#   zr_rechner1.ps1 mitschnitt-start [-Team 1]        alle Nachrichten <Basis>/team<N>/# mit Zeitstempel mitschreiben
#   zr_rechner1.ps1 mitschnitt-stopp
#   zr_rechner1.ps1 senden -Wert ON [-Team 1] [-Topic ...]   Befehl an <Basis>/team<N>/<Topic>/set (lokaler Broker)
#   zr_rechner1.ps1 status                            Lauscher auf 1883, eigene Prozesse, letzte Broker-Meldungen
#   zr_rechner1.ps1 aufraeumen                        eigene Prozesse beenden, Lauscher und Test-Firewall-Regel zeigen
#
# Der Broker-Start auf einer LAN-/VPN-Adresse verweigert, wenn keine Firewall-Regel "Transferarbeit ZR MQTT (Test)"
# besteht (sonst koennte Windows beim ersten Lauschen eine breite Regel vorschlagen). Die Regel legt der Auftraggeber
# selbst mit Administratorrechten an (Befehl in docs/planung/Zweitrechner_Startanleitung.md).
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet("vorpruefung", "broker-start", "broker-stopp", "mitschnitt-start", "mitschnitt-stopp", "senden",
                 "status", "aufraeumen")]
    [string]$Aktion,
    [string]$Adresse,
    [switch]$NurLokal,
    [switch]$NurKonfig,
    [ValidateRange(1, 10)][int]$Team = 1,
    [string]$Topic = "Beleuchtung/Erdgeschoss/Buero/EIN_AUS",
    [string]$Wert,
    [string]$Basis = "B-TGA-23-T-a",
    [string]$Arbeitsordner = (Join-Path $env:LOCALAPPDATA "Temp\transferarbeit_zr"),
    [string]$Mosquitto = (Join-Path $env:ProgramFiles "mosquitto")
)
$ErrorActionPreference = "Stop"
$REGEL = "Transferarbeit ZR MQTT (Test)"
$brokerOrdner = Join-Path $Arbeitsordner "broker"
$nachweise = Join-Path $Arbeitsordner "nachweise"
$conf = Join-Path $brokerOrdner "mosquitto.conf"
$brokerLog = Join-Path $brokerOrdner "mosquitto.log"
$brokerPid = Join-Path $brokerOrdner "mosquitto.pid"
$mitPid = Join-Path $nachweise "mitschnitt.pid"
New-Item -ItemType Directory -Force $brokerOrdner, $nachweise | Out-Null
function Zeit { (Get-Date).ToString("yyyyMMdd-HHmmss") }
function Exe($name) {
    $p = Join-Path $Mosquitto $name
    if (-not (Test-Path $p)) { throw "$name nicht gefunden: $p" }
    return $p
}
function Eigener-Prozess($pidDatei, $name) {
    if (-not (Test-Path $pidDatei)) { return $null }
    $id = [int](Get-Content $pidDatei)
    $p = Get-Process -Id $id -ErrorAction SilentlyContinue
    if ($p -and $p.ProcessName -eq $name) { return $p }
    return $null
}
function Lauscher { Get-NetTCPConnection -LocalPort 1883 -State Listen -ErrorAction SilentlyContinue |
                    Select-Object LocalAddress, LocalPort, OwningProcess }
function Privat-Adresse([string]$a) {
    $ip = $null
    if (-not [System.Net.IPAddress]::TryParse($a, [ref]$ip) -or $ip.AddressFamily -ne "InterNetwork") { return $false }
    $b = $ip.GetAddressBytes()
    return ($b[0] -eq 10) -or ($b[0] -eq 172 -and $b[1] -ge 16 -and $b[1] -le 31) -or ($b[0] -eq 192 -and $b[1] -eq 168) -or
           ($b[0] -eq 100 -and $b[1] -ge 64 -and $b[1] -le 127)     # 100.64.0.0/10: Adressen von Mesh-VPN (Variante B)
}
function Regel-Vorhanden { return [bool](Get-NetFirewallRule -DisplayName $REGEL -ErrorAction SilentlyContinue) }

switch ($Aktion) {
    "vorpruefung" {
        $datei = Join-Path $nachweise "rechner1_vorpruefung_$(Zeit).txt"
        & {
            "Vorpruefung Rechner 1, $(Get-Date -Format 'dd.MM.yyyy HH:mm:ss'), Computer $env:COMPUTERNAME"
            "--- IPv4-Adressen (ohne 127.0.0.1 und 169.254.x.x)"
            Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -ne "127.0.0.1" -and $_.IPAddress -notlike "169.254.*" } |
                Select-Object InterfaceAlias, IPAddress, PrefixLength, PrefixOrigin | Format-Table -AutoSize | Out-String -Width 200
            "--- Netzwerkprofile"
            Get-NetConnectionProfile | Select-Object InterfaceAlias, Name, NetworkCategory | Format-Table -AutoSize | Out-String -Width 200
            "--- Mosquitto"
            $ErrorActionPreference = "Continue"            # mosquitto -h schreibt auf stderr (PowerShell 5.1)
            $v = & (Exe "mosquitto.exe") -h 2>&1 | ForEach-Object { "$_" } | Where-Object { $_ -match "version" } | Select-Object -First 1
            $ErrorActionPreference = "Stop"; "Version: $v"
            "mosquitto_pub: $(Test-Path (Join-Path $Mosquitto 'mosquitto_pub.exe')), mosquitto_sub: $(Test-Path (Join-Path $Mosquitto 'mosquitto_sub.exe'))"
            Get-Service mosquitto -ErrorAction SilentlyContinue | Select-Object Name, Status, StartType | Format-Table -AutoSize | Out-String
            "--- Lauscher auf TCP 1883"
            $l = Lauscher; if ($l) { $l | Format-Table -AutoSize | Out-String } else { "keiner" }
            "--- Firewall-Regel '$REGEL'"
            if (Regel-Vorhanden) { Get-NetFirewallRule -DisplayName $REGEL | Format-List DisplayName, Enabled, Profile, Direction, Action | Out-String
                                   Get-NetFirewallRule -DisplayName $REGEL | Get-NetFirewallAddressFilter | Format-List RemoteAddress | Out-String }
            else { "nicht vorhanden" }
            "--- Weitere Firewall-Regeln fuer mosquitto.exe (zulassen oder blockieren)"
            $app = Get-NetFirewallApplicationFilter -ErrorAction SilentlyContinue | Where-Object { $_.Program -like "*mosquitto*" }
            if ($app) { $app | Get-NetFirewallRule | Select-Object DisplayName, Enabled, Direction, Action, Profile | Format-Table -AutoSize | Out-String -Width 200 } else { "keine" }
            "--- VPN- und SSH-Programme"
            foreach ($n in "tailscale", "wg", "openvpn", "sshd") { "{0,-10} {1}" -f $n, $(if (Get-Command $n -ErrorAction SilentlyContinue) { "vorhanden" } else { "-" }) }
        } | Tee-Object -FilePath $datei
        "Gespeichert: $datei"
    }
    "broker-start" {
        if (Eigener-Prozess $brokerPid "mosquitto") { throw "Der Test-Broker laeuft bereits (broker-stopp zuerst)." }
        if (Lauscher) { throw "Auf TCP 1883 lauscht bereits ein Programm (status). Nicht gestartet." }
        $zeilen = @("# Test-Broker Zweitrechner-Test, erzeugt $(Get-Date -Format 'dd.MM.yyyy HH:mm:ss') von zr_rechner1.ps1",
                    "allow_anonymous true", "persistence false", "listener 1883 127.0.0.1")
        if (-not $NurLokal) {
            if (-not $Adresse) { throw "-Adresse (LAN- bzw. VPN-Adresse von Rechner 1) oder -NurLokal angeben." }
            if (-not (Privat-Adresse $Adresse)) { throw "$Adresse ist keine private IPv4-Adresse (10/8, 172.16/12, 192.168/16, 100.64/10). Nicht gestartet." }
            if (-not (Get-NetIPAddress -AddressFamily IPv4 -IPAddress $Adresse -ErrorAction SilentlyContinue)) { throw "$Adresse gehoert keiner Netzwerkkarte dieses Rechners." }
            if (-not $NurKonfig -and -not (Regel-Vorhanden)) {
                throw "Firewall-Regel '$REGEL' fehlt. Zuerst durch den Auftraggeber anlegen (Startanleitung Schritt A4). Nicht gestartet."
            }
            $zeilen += "listener 1883 $Adresse"
        }
        $zeilen += @("log_dest file $brokerLog", "log_type all", "log_timestamp true",
                     "log_timestamp_format %Y-%m-%dT%H:%M:%S", "connection_messages true")
        [System.IO.File]::WriteAllLines($conf, [string[]]$zeilen)
        "Konfiguration: $conf"; Get-Content $conf
        if ($NurKonfig) { "Nur Konfiguration geschrieben, Broker nicht gestartet."; break }
        $p = Start-Process -FilePath (Exe "mosquitto.exe") -ArgumentList @("-c", "`"$conf`"") -WindowStyle Minimized -PassThru
        $p.Id | Set-Content $brokerPid
        Start-Sleep -Seconds 2
        if ($p.HasExited) { throw "Mosquitto beendet sich sofort (Exit-Code $($p.ExitCode)); siehe $brokerLog" }
        "Test-Broker laeuft, PID $($p.Id)"; Lauscher | Format-Table -AutoSize
    }
    "broker-stopp" {
        $p = Eigener-Prozess $brokerPid "mosquitto"
        if ($p) { Stop-Process -Id $p.Id; "Test-Broker beendet (PID $($p.Id))" } else { "Kein mit diesem Skript gestarteter Broker aktiv." }
        Remove-Item $brokerPid -ErrorAction SilentlyContinue
    }
    "mitschnitt-start" {
        if (Eigener-Prozess $mitPid "mosquitto_sub") { throw "Mitschnitt laeuft bereits." }
        $datei = Join-Path $nachweise "mitschnitt_team$($Team)_$(Zeit).txt"
        # Ortszeit mit Bruchteil (@N; %U gibt es unter Windows nicht), %r retained-Kennzeichen, %t Topic, %p Nutzlast
        $p = Start-Process -FilePath (Exe "mosquitto_sub.exe") -WindowStyle Hidden -PassThru -RedirectStandardOutput $datei `
             -ArgumentList @("-h", "127.0.0.1", "-p", "1883", "-i", "zr-mitschnitt-$Team", "-t", "`"$Basis/team$Team/#`"",
                             "-F", "`"@Y-@m-@dT@H:@M:@S.@N r%r %t %p`"")
        $p.Id | Set-Content $mitPid
        Start-Sleep -Seconds 1
        if ($p.HasExited) { throw "mosquitto_sub beendet sich sofort (Exit-Code $($p.ExitCode)); laeuft der Broker?" }
        "Mitschnitt laeuft (PID $($p.Id)): $datei"
    }
    "mitschnitt-stopp" {
        $p = Eigener-Prozess $mitPid "mosquitto_sub"
        if ($p) { Stop-Process -Id $p.Id; "Mitschnitt beendet (PID $($p.Id))" } else { "Kein Mitschnitt aktiv." }
        Remove-Item $mitPid -ErrorAction SilentlyContinue
    }
    "senden" {
        if (-not $Wert) { throw "-Wert angeben, z. B. ON oder OFF." }
        $t = "$Basis/team$Team/$Topic/set"
        $vorher = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ss.fff")
        & (Exe "mosquitto_pub.exe") -h 127.0.0.1 -p 1883 -i "zr-senden-$Team" -q 1 -t $t -m $Wert
        $rc = $LASTEXITCODE
        "$vorher gesendet rc=$rc $t $Wert" | Tee-Object -Append -FilePath (Join-Path $nachweise "gesendet.txt")
    }
    "status" {
        "--- Lauscher auf TCP 1883"; $l = Lauscher; if ($l) { $l | Format-Table -AutoSize } else { "keiner" }
        "Test-Broker: $(if ($b = Eigener-Prozess $brokerPid 'mosquitto') { "laeuft, PID $($b.Id)" } else { 'nicht aktiv' })"
        "Mitschnitt:  $(if ($m = Eigener-Prozess $mitPid 'mosquitto_sub') { "laeuft, PID $($m.Id)" } else { 'nicht aktiv' })"
        if (Test-Path $brokerLog) { "--- letzte Broker-Meldungen"; Get-Content $brokerLog -Tail 8 }
    }
    "aufraeumen" {
        foreach ($x in @(@($mitPid, "mosquitto_sub"), @($brokerPid, "mosquitto"))) {
            $p = Eigener-Prozess $x[0] $x[1]
            if ($p) { Stop-Process -Id $p.Id; "beendet: $($x[1]) PID $($p.Id)" }
            Remove-Item $x[0] -ErrorAction SilentlyContinue
        }
        Start-Sleep -Seconds 1
        $datei = Join-Path $nachweise "rechner1_aufraeumen_$(Zeit).txt"
        & {
            "Aufraeumen Rechner 1, $(Get-Date -Format 'dd.MM.yyyy HH:mm:ss')"
            "--- Lauscher auf TCP 1883 (erwartet: keiner)"; $l = Lauscher; if ($l) { $l | Format-Table -AutoSize | Out-String } else { "keiner" }
            "--- Firewall-Regel '$REGEL' (erwartet: nicht vorhanden)"
            if (Regel-Vorhanden) { "NOCH VORHANDEN. Entfernen durch den Auftraggeber (Administrator-PowerShell):"
                                   "  Remove-NetFirewallRule -DisplayName '$REGEL'" } else { "nicht vorhanden" }
        } | Tee-Object -FilePath $datei
    }
}

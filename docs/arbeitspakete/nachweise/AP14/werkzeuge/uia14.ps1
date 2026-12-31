# AP14 - Bedienung der Dozenten-EXE ueber Windows UI Automation (nur Fenster des angegebenen Prozesses).
# Abgeleitet von nachweise/AP10/werkzeug/uia.ps1 (warte-fenster, klick, schliessen unveraendert uebernommen);
# neu: fenster (Titel aller Fenster des Prozesses), texte (alle Namen in einem Fenster), schliessen-titel.
#   uia14.ps1 warte-fenster PID SEKUNDEN
#   uia14.ps1 fenster PID
#   uia14.ps1 klick PID NAME N SEKUNDEN
#   uia14.ps1 texte PID TITEL
#   uia14.ps1 schliessen-titel PID TITEL        Fenster mit diesem Titel schliessen (ohne Rueckfrage)
#   uia14.ps1 schliessen PID SEKUNDEN           Hauptfenster schliessen und die Rueckfrage mit "OK" bestaetigen
param([string]$Befehl, [int]$ProzessId, [string]$A, [string]$B, [string]$C)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$AE = [System.Windows.Automation.AutomationElement]
$Wurzel = $AE::RootElement
Add-Type -Namespace Ap14 -Name Fenster -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("user32.dll")]
public static extern bool PostMessage(System.IntPtr hWnd, uint msg, System.IntPtr wParam, System.IntPtr lParam);
'@

function Fenster-Suchen([int]$Pid_) {
    $bed = New-Object System.Windows.Automation.PropertyCondition($AE::ProcessIdProperty, $Pid_)
    return $Wurzel.FindAll([System.Windows.Automation.TreeScope]::Children, $bed)
}

function Fenster-Mit-Titel([int]$Pid_, [string]$Titel) {
    return @(Fenster-Suchen $Pid_ | Where-Object { $_.Current.Name -eq $Titel })
}

function Element-Ausloesen($el) {
    $muster = $null
    if ($el.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$muster)) {
        $muster.Invoke(); return $true
    }
    if ($el.TryGetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern, [ref]$muster)) {
        $muster.Toggle(); return $true
    }
    $h = $el.Current.NativeWindowHandle
    if ($h -ne 0 -and $el.Current.ClassName -eq "Button") {
        [void][Ap14.Fenster]::PostMessage([IntPtr]$h, 0x00F5, [IntPtr]::Zero, [IntPtr]::Zero); return $true
    }
    return $false
}

switch ($Befehl) {
    "warte-fenster" {
        $ende = (Get-Date).AddSeconds([int]$A)
        while ((Get-Date) -lt $ende) {
            $f = Fenster-Suchen $ProzessId
            if ($f.Count -gt 0 -and $f[0].Current.Name) { Write-Output "Fenster: $($f[0].Current.Name)"; exit 0 }
            Start-Sleep -Milliseconds 500
        }
        Write-Output "kein Fenster von PID $ProzessId"; exit 1
    }
    "fenster" {
        $namen = @(Fenster-Suchen $ProzessId | ForEach-Object { $_.Current.Name })
        Write-Output (ConvertTo-Json -Compress -InputObject $namen); exit 0
    }
    "klick" {
        $name = $A; $n = [int]$B; $ende = (Get-Date).AddSeconds([int]$C)
        $bed = New-Object System.Windows.Automation.PropertyCondition($AE::NameProperty, $name)
        $knopf = [System.Windows.Automation.ControlType]::Button
        while ((Get-Date) -lt $ende) {
            foreach ($f in (Fenster-Suchen $ProzessId)) {
                $treffer = $f.FindAll([System.Windows.Automation.TreeScope]::Descendants, $bed)
                $aktiv = @($treffer | Where-Object { $_.Current.IsEnabled -and
                    ($_.Current.ControlType -eq $knopf -or $_.Current.ClassName -eq "Button") })
                if ($aktiv.Count -ge $n) {
                    if (Element-Ausloesen $aktiv[$n - 1]) {
                        Write-Output "ausgeloest: '$name' Nr. $n von $($aktiv.Count) aktiven"; exit 0
                    }
                }
            }
            Start-Sleep -Milliseconds 500
        }
        Write-Output "Knopf '$name' Nr. $n nicht gefunden oder nicht ausloesbar"; exit 1
    }
    "texte" {
        $f = Fenster-Mit-Titel $ProzessId $A
        if ($f.Count -eq 0) { Write-Output "[]"; exit 1 }
        $alle = $f[0].FindAll([System.Windows.Automation.TreeScope]::Descendants,
                              [System.Windows.Automation.Condition]::TrueCondition)
        $namen = @($alle | ForEach-Object { $_.Current.Name } | Where-Object { $_ })
        Write-Output (ConvertTo-Json -Compress -InputObject $namen); exit 0
    }
    "schliessen-titel" {
        $f = Fenster-Mit-Titel $ProzessId $A
        if ($f.Count -eq 0) { Write-Output "kein Fenster '$A'"; exit 1 }
        $wp = $null
        if (-not $f[0].TryGetCurrentPattern([System.Windows.Automation.WindowPattern]::Pattern, [ref]$wp)) {
            Write-Output "Fenster nicht schliessbar"; exit 1
        }
        $wp.Close(); Write-Output "geschlossen: '$A'"; exit 0
    }
    "schliessen" {
        $ende = (Get-Date).AddSeconds([int]$A)
        $f = @(Fenster-Suchen $ProzessId | Where-Object { $_.Current.Name -eq "Transferarbeit Gebäudeautomation" })
        if ($f.Count -eq 0) { $f = Fenster-Suchen $ProzessId }
        if ($f.Count -eq 0) { Write-Output "kein Fenster"; exit 1 }
        $wp = $null
        if (-not $f[0].TryGetCurrentPattern([System.Windows.Automation.WindowPattern]::Pattern, [ref]$wp)) {
            Write-Output "Fenster nicht schliessbar"; exit 1
        }
        $wp.Close()
        while ((Get-Date) -lt $ende) {
            foreach ($w in (Fenster-Suchen $ProzessId)) {
                foreach ($text in @("Ja", "Yes", "OK")) {
                    $bed = New-Object System.Windows.Automation.PropertyCondition($AE::NameProperty, $text)
                    $k = $w.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $bed)
                    if ($k -and (Element-Ausloesen $k)) { Write-Output "Rueckfrage bestaetigt mit '$text'"; exit 0 }
                }
            }
            if ((Fenster-Suchen $ProzessId).Count -eq 0) { Write-Output "Fenster ohne Rueckfrage geschlossen"; exit 0 }
            Start-Sleep -Milliseconds 300
        }
        Write-Output "Rueckfrage nicht gefunden"; exit 1
    }
    default { Write-Output "unbekannter Befehl $Befehl"; exit 1 }
}

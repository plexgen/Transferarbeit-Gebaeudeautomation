# AP13 - Ursache Strg+S: Vordergrund nach AppActivate messen, dann je genau EINEN Tastendruck senden.
# Tasten werden nur gesendet, wenn das Vordergrundfenster nachweislich zum Editor-Prozess gehoert.
#   -Exe editor.exe   -Basis Pruefordner (wird neu angelegt)   -Vorlage gueltige Teamdatei Team 1   -Python venv-Python (Fremdfenster)   -N Wiederholungen (B+E+A je 1, C und D je N; N<=8 wegen Hoechstzahl 20)
param([Parameter(Mandatory=$true)][string]$Exe, [Parameter(Mandatory=$true)][string]$Basis,
      [Parameter(Mandatory=$true)][string]$Vorlage, [Parameter(Mandatory=$true)][string]$Python, [int]$N = 10)
$ErrorActionPreference = "Stop"
Add-Type -Namespace Ap13 -Name W -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern System.IntPtr GetForegroundWindow();
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(System.IntPtr h, out uint pid);
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern bool SetForegroundWindow(System.IntPtr h);
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, System.UIntPtr x);
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern bool GetWindowRect(System.IntPtr h, out RECT r);
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern System.IntPtr WindowFromPoint(POINT p);
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern void mouse_event(uint f, int x, int y, uint d, System.UIntPtr e);
public struct RECT { public int L, T, R, B; }
public struct POINT { public int X, Y; }
'@
$shell = New-Object -ComObject WScript.Shell
function Vordergrund-Pid { $p = 0; [void][Ap13.W]::GetWindowThreadProcessId([Ap13.W]::GetForegroundWindow(), [ref]$p); return [int]$p }
function Name($id) { try { (Get-Process -Id $id).ProcessName } catch { "?" } }
function Sicherungen { @(Get-ChildItem (Join-Path $Basis "team1\editor_sicherungen") -Filter "team_mapping_*.json" -ErrorAction SilentlyContinue).Count }
function Einmal-StrgS($p, $art) {
    if ((Vordergrund-Pid) -ne $p.Id) { return "NICHT GESENDET: Vordergrund $(Name (Vordergrund-Pid))" }
    $vor = Sicherungen
    if ($art -like "Tastatur*") {   # wie eine physische Tastatur: Strg ab, S ab, S auf, Strg auf (keybd_event)
        [Ap13.W]::keybd_event(0x11, 0x1D, 0, [UIntPtr]::Zero); [Ap13.W]::keybd_event(0x53, 0x1F, 0, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 30
        [Ap13.W]::keybd_event(0x53, 0x1F, 2, [UIntPtr]::Zero); [Ap13.W]::keybd_event(0x11, 0x1D, 2, [UIntPtr]::Zero)
    } else { $shell.SendKeys("^s") }
    for ($i = 0; $i -lt 30 -and (Sicherungen) -eq $vor; $i++) { Start-Sleep -Milliseconds 100 }
    $diff = (Sicherungen) - $vor
    return "${art}: 1 Tastendruck -> $diff neue Sicherung(en) nach $([int]($i*100)) ms"
}
if (Test-Path $Basis) { Remove-Item -Recurse -Force $Basis }
New-Item -ItemType Directory -Force (Join-Path $Basis "team1") | Out-Null
Copy-Item $Vorlage (Join-Path $Basis "team1\team_mapping.json")
$p = Start-Process -FilePath $Exe -ArgumentList @("--team", "1", "--konfig", "`"$Basis`"") -PassThru
for ($i = 0; $i -lt 60 -and -not $p.MainWindowTitle; $i++) { Start-Sleep -Milliseconds 500; $p.Refresh() }
Start-Sleep -Seconds 1
"Fenster: '$($p.MainWindowTitle)'"
"A Nach dem Start: Vordergrund = $(Name (Vordergrund-Pid)) (Editor: $((Vordergrund-Pid) -eq $p.Id))"
"A " + (Einmal-StrgS $p "Tastatur direkt nach dem Start")
# B: frueherer Weg des Pruefwerkzeugs (AppActivate) - nur messen, Taste nur bei Editor im Vordergrund
$fremd = $p.Id; $np = Start-Process -FilePath $Python -ArgumentList @("-B", "-c", "`"import tkinter as t; r=t.Tk(); r.title('Fremdfenster'); r.geometry('300x100+50+50'); r.mainloop()`"") -PassThru
Start-Sleep -Seconds 2
"B Fremdfenster gestartet: Vordergrund = $(Name (Vordergrund-Pid))"
$r = $shell.AppActivate($p.Id); Start-Sleep -Milliseconds 800
"B AppActivate -> $r; Vordergrund danach = $(Name (Vordergrund-Pid)) (Editor: $((Vordergrund-Pid) -eq $p.Id))"
"B " + (Einmal-StrgS $p "AppActivate")
[void]$shell.AppActivate('Fremdfenster'); Start-Sleep -Milliseconds 500
$r = $shell.AppActivate($p.Id); Start-Sleep -Milliseconds 800
"E AppActivate (ohne Klick) -> $r; Vordergrund = $(Name (Vordergrund-Pid))"
"E " + (Einmal-StrgS $p "Tastatur nach AppActivate")
# C: Vordergrund wie ein Benutzer per Mausklick auf die Titelleiste holen, dann je genau ein Strg+S
for ($k = 1; $k -le $N; $k++) {
    if ($k % 2 -eq 0) { [void]$shell.AppActivate('Fremdfenster'); Start-Sleep -Milliseconds 500 }   # Fokus vorher wegnehmen
    $rc = New-Object Ap13.W+RECT; [void][Ap13.W]::GetWindowRect($p.MainWindowHandle, [ref]$rc)
    $pt = New-Object Ap13.W+POINT; $pt.X = [int](($rc.L + $rc.R) / 2); $pt.Y = $rc.T + 12
    $h = [Ap13.W]::WindowFromPoint($pt); $hp = 0; [void][Ap13.W]::GetWindowThreadProcessId($h, [ref]$hp)
    if ($hp -ne $p.Id) { "C$k Klickpunkt gehoert nicht zum Editor ($(Name $hp)) - kein Klick"; continue }
    [void][Ap13.W]::SetCursorPos($pt.X, $pt.Y); [Ap13.W]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero); [Ap13.W]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 400
    "C$k " + (Einmal-StrgS $p "Klick Titelleiste$(if ($k % 2 -eq 0) {' (vorher Fremdfenster vorne)'})")
}
# D: wie C, aber Strg+S als echte Tastaturereignisse (keybd_event) statt WScript SendKeys
for ($k = 1; $k -le $N; $k++) {
    if ($k % 2 -eq 1) { [void]$shell.AppActivate('Fremdfenster'); Start-Sleep -Milliseconds 500 }
    $rc = New-Object Ap13.W+RECT; [void][Ap13.W]::GetWindowRect($p.MainWindowHandle, [ref]$rc)
    $pt = New-Object Ap13.W+POINT; $pt.X = [int](($rc.L + $rc.R) / 2); $pt.Y = $rc.T + 12
    $h = [Ap13.W]::WindowFromPoint($pt); $hp = 0; [void][Ap13.W]::GetWindowThreadProcessId($h, [ref]$hp)
    if ($hp -ne $p.Id) { "D$k Klickpunkt gehoert nicht zum Editor ($(Name $hp)) - kein Klick"; continue }
    [void][Ap13.W]::SetCursorPos($pt.X, $pt.Y); [Ap13.W]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero); [Ap13.W]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 400
    "D$k " + (Einmal-StrgS $p "Tastatur nach Klick$(if ($k % 2 -eq 1) {' (vorher Fremdfenster vorne)'})")
}
"Sicherungen gesamt: $(Sicherungen) (Hoechstzahl 20)"
& taskkill /PID $np.Id /T /F | Out-Null
$ok = $p.CloseMainWindow() -and $p.WaitForExit(20000); if (-not $p.HasExited) { $p.Kill() }
"Editor geschlossen: $ok, Exit-Code $($p.ExitCode)"

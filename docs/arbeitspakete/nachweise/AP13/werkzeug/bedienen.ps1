# AP13 - Praktische Bedienung der Tk-Oberflaechen (Editor-EXE, Bridge-EXE): Tk-Knoepfe sind fuer UI Automation
# unbenannt, deshalb Bildschirmfoto, Mausklick und Tastatur wie ein Benutzer. Eingaben nur an den angegebenen Prozess:
# Klick nur, wenn der Klickpunkt zu einem Fenster dieses Prozesses gehoert; Tasten nur, wenn sein Fenster vorne ist.
#   bedienen.ps1 fenster PID                 sichtbare Fenster des Prozesses (Handle, Titel, Rechteck)
#   bedienen.ps1 bild PID DATEI.png          Bildschirmfoto des vordersten Fensters des Prozesses (Bildschirmkoordinaten)
#   bedienen.ps1 klick PID X Y [2]           Linksklick (N = Anzahl, 2 Doppel-, 3 Dreifachklick) an Bildschirmkoordinaten
#   bedienen.ps1 text PID TEXT               Text als Tastaturereignisse (Unicode)
#   bedienen.ps1 taste PID NAME              enter, tab, esc, del, down, up, space, ctrl+s, ctrl+a, ctrl+v, alt+f4
# Exit-Code 0 bei Erfolg, 1 sonst.
param([string]$Befehl, [int]$ProzessId, [string]$A, [string]$B, [string]$C)
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @'
using System; using System.Collections.Generic; using System.Runtime.InteropServices; using System.Text;
public static class Ap13B {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern IntPtr WindowFromPoint(POINT p);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, int x, int y, uint d, UIntPtr e);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr x);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc f, IntPtr l);
  [DllImport("user32.dll")] public static extern uint SendInput(uint n, INPUT[] i, int size);
  public struct RECT { public int L, T, R, B; }
  public struct POINT { public int X, Y; }
  [StructLayout(LayoutKind.Sequential)] public struct KEYBDINPUT { public ushort vk; public ushort scan; public uint flags; public uint time; public IntPtr extra; }
  [StructLayout(LayoutKind.Sequential)] public struct MOUSEINPUT { public int dx; public int dy; public uint data; public uint flags; public uint time; public IntPtr extra; }
  [StructLayout(LayoutKind.Explicit)] public struct U { [FieldOffset(0)] public MOUSEINPUT m; [FieldOffset(0)] public KEYBDINPUT k; }
  [StructLayout(LayoutKind.Sequential)] public struct INPUT { public uint type; public U u; }
  public static uint PidVon(IntPtr h) { uint p; GetWindowThreadProcessId(h, out p); return p; }
  public static List<IntPtr> Fenster(uint pid) {
    var l = new List<IntPtr>();
    EnumWindows((h, x) => { if (IsWindowVisible(h) && PidVon(h) == pid) l.Add(h); return true; }, IntPtr.Zero);
    return l;   // EnumWindows liefert in Z-Reihenfolge: das erste ist das vorderste
  }
  public static string Titel(IntPtr h) { var s = new StringBuilder(512); GetWindowText(h, s, 512); return s.ToString(); }
  public static void Tippen(string t) {
    foreach (char c in t) {
      var i = new INPUT[2];
      i[0].type = 1; i[0].u.k.scan = c; i[0].u.k.flags = 4;
      i[1].type = 1; i[1].u.k.scan = c; i[1].u.k.flags = 4 | 2;
      SendInput(2, i, Marshal.SizeOf(typeof(INPUT)));
      System.Threading.Thread.Sleep(15);
    }
  }
}
'@
[void][Ap13B]::SetProcessDPIAware()
function Vorne-Ok { return [Ap13B]::PidVon([Ap13B]::GetForegroundWindow()) -eq $ProzessId }
function Taste([byte[]]$vks) {
    foreach ($v in $vks) { [Ap13B]::keybd_event($v, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 20 }
    [array]::Reverse($vks); foreach ($v in $vks) { [Ap13B]::keybd_event($v, 0, 2, [UIntPtr]::Zero); Start-Sleep -Milliseconds 20 }
}
$fenster = [Ap13B]::Fenster([uint32]$ProzessId)
switch ($Befehl) {
    "fenster" {
        foreach ($h in $fenster) { $r = New-Object Ap13B+RECT; [void][Ap13B]::GetWindowRect($h, [ref]$r)
            "{0}  '{1}'  {2},{3} - {4},{5}" -f $h, [Ap13B]::Titel($h), $r.L, $r.T, $r.R, $r.B }
        "vorne: $(Vorne-Ok)"; exit 0 }
    "bild" {
        if ($fenster.Count -eq 0) { "kein Fenster"; exit 1 }
        $r = New-Object Ap13B+RECT; [void][Ap13B]::GetWindowRect($fenster[0], [ref]$r)
        $bmp = New-Object System.Drawing.Bitmap ($r.R - $r.L), ($r.B - $r.T)
        $g = [System.Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen($r.L, $r.T, 0, 0, $bmp.Size)
        $bmp.Save($A, [System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose()
        "Bild '$([Ap13B]::Titel($fenster[0]))' Ursprung $($r.L),$($r.T) Groesse $($r.R - $r.L)x$($r.B - $r.T) vorne: $(Vorne-Ok)"; exit 0 }
    "klick" {
        $pt = New-Object Ap13B+POINT; $pt.X = [int]$A; $pt.Y = [int]$B
        $tp = [Ap13B]::PidVon([Ap13B]::WindowFromPoint($pt))
        if ($tp -ne $ProzessId) { "Klickpunkt gehoert zu Prozess $tp, nicht $ProzessId - kein Klick"; exit 1 }
        [void][Ap13B]::SetCursorPos($pt.X, $pt.Y); Start-Sleep -Milliseconds 80
        $n = if ($C) { [int]$C } else { 1 }
        for ($i = 0; $i -lt $n; $i++) { [Ap13B]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero); [Ap13B]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 60 }
        Start-Sleep -Milliseconds 500; "geklickt $($pt.X),$($pt.Y) x$n"; exit 0 }
    "text" {
        if (-not (Vorne-Ok)) { "Fenster des Prozesses nicht vorne - keine Eingabe"; exit 1 }
        [Ap13B]::Tippen($A); Start-Sleep -Milliseconds 300; "getippt: $($A.Length) Zeichen"; exit 0 }
    "taste" {
        if (-not (Vorne-Ok)) { "Fenster des Prozesses nicht vorne - keine Eingabe"; exit 1 }
        $karte = @{ "enter"=@(0x0D); "tab"=@(0x09); "esc"=@(0x1B); "del"=@(0x2E); "down"=@(0x28); "up"=@(0x26);
                    "space"=@(0x20); "ctrl+s"=@(0x11,0x53); "ctrl+a"=@(0x11,0x41); "ctrl+v"=@(0x11,0x56); "alt+f4"=@(0x12,0x73); "shift+tab"=@(0x10,0x09) }
        if (-not $karte.ContainsKey($A)) { "unbekannte Taste $A"; exit 1 }
        Taste ([byte[]]$karte[$A]); Start-Sleep -Milliseconds 400; "Taste $A"; exit 0 }
    default { "unbekannter Befehl"; exit 1 }
}

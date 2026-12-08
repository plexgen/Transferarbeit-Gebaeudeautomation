# AP9: Bedienung der Dozenten-Anwendung über UI Automation (Muster AP8 uia.ps1)
# Arten: klick <Name> | knopf_index <Name> <Index> | team <Name> | eintraege
param([int]$ProzessId, [string]$Art, [string]$Name, [int]$Index = 0)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$AE = [System.Windows.Automation.AutomationElement]
$TS = [System.Windows.Automation.TreeScope]
$CT = [System.Windows.Automation.ControlType]
$root = $AE::RootElement
$fenster = $root.FindFirst($TS::Children, (New-Object System.Windows.Automation.PropertyCondition($AE::ProcessIdProperty, $ProzessId)))
if ($null -eq $fenster) { Write-Output "FEHLER: Fenster nicht gefunden"; exit 2 }
function Bedienen($knopf, $name) {
  $muster = $null
  if ($knopf.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$muster)) { $muster.Invoke() }
  elseif ($knopf.TryGetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern, [ref]$muster)) { $muster.Toggle() }
  else { Write-Output "FEHLER: Knopf $name nicht bedienbar"; exit 2 }
}
$knopfBed = New-Object System.Windows.Automation.AndCondition(
  (New-Object System.Windows.Automation.PropertyCondition($AE::NameProperty, $Name)),
  (New-Object System.Windows.Automation.PropertyCondition($AE::ControlTypeProperty, $CT::Button)))
if ($Art -eq "klick") {
  $knopf = $fenster.FindFirst($TS::Descendants, $knopfBed)
  if ($null -eq $knopf) { Write-Output "FEHLER: Knopf $Name nicht gefunden"; exit 2 }
  Bedienen $knopf $Name
  Write-Output "OK: $Name geklickt"; exit 0
}
if ($Art -eq "knopf_index") {
  $alle = $fenster.FindAll($TS::Descendants, $knopfBed)
  if ($alle.Count -le $Index) { Write-Output "FEHLER: nur $($alle.Count) Knöpfe $Name"; exit 2 }
  $knopf = $alle[$Index]
  if (-not $knopf.Current.IsEnabled) { Write-Output "FEHLER: Knopf $Name [$Index] gesperrt"; exit 3 }
  Bedienen $knopf $Name
  Write-Output "OK: $Name [$Index] von $($alle.Count) geklickt"; exit 0
}
$box = $fenster.FindFirst($TS::Descendants, (New-Object System.Windows.Automation.PropertyCondition($AE::ControlTypeProperty, $CT::ComboBox)))
if ($null -eq $box) { Write-Output "FEHLER: Auswahl nicht gefunden"; exit 2 }
$box.GetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern).Expand()
Start-Sleep -Milliseconds 400
$eintraege = $box.FindAll($TS::Descendants, (New-Object System.Windows.Automation.PropertyCondition($AE::ControlTypeProperty, $CT::ListItem)))
if ($Art -eq "eintraege") {
  foreach ($e in $eintraege) { Write-Output "EINTRAG: $($e.Current.Name)" }
  try { $box.GetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern).Collapse() } catch {}
  Write-Output "OK: $($eintraege.Count) Einträge"; exit 0
}
if ($Art -eq "team") {
  $ziel = $null
  foreach ($e in $eintraege) { if ($e.Current.Name -like "$Name *" -or $e.Current.Name -eq $Name) { $ziel = $e; break } }
  if ($null -eq $ziel) { Write-Output "FEHLER: Eintrag $Name nicht gefunden ($($eintraege.Count) Einträge)"; exit 2 }
  $ziel.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern).Select()
  Start-Sleep -Milliseconds 300
  try { $box.GetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern).Collapse() } catch {}
  Write-Output "OK: $($ziel.Current.Name) ausgewählt"; exit 0
}
Write-Output "FEHLER: unbekannte Art"; exit 2

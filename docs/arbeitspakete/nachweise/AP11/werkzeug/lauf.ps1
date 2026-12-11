$Lauf = $args[0]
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

Push-Location tests/bridge
cmd /c "`"$Python`" -B -W error::DeprecationWarning -m unittest test_isolation test_vermittler.TestRahmen.test_v19_statisch test_knx_kanal.TestStatisch test_lebenszyklus.TestStatisch > `"$Ablage\statisch.txt`" 2>&1"
Pop-Location
Add-Content "$Ablage\exit.txt" "statisch $LASTEXITCODE"

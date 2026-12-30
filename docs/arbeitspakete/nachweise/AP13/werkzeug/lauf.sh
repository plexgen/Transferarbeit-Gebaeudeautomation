#!/bin/bash
# SA-3 nach AP13: Regression 2x, GUI-Selbsttest, pip check, statische Prüfungen
PY="%USERPROFILE%/venvs/transferarbeit/Scripts/python.exe"
R="<Projekt>"
A="$LOCALAPPDATA/Temp/transferarbeit_ap13/sa3"
export PYTHONIOENCODING=utf-8
cd "$R/tests" || exit 1
for lauf in 1 2; do
  for b in grundlagen bridge gui dozent simulator editor; do
    muster="test_*.py"; [ "$b" = simulator ] && muster="test_[pst]*.py"
    "$PY" -B -W error::DeprecationWarning -m unittest discover -s "$b" -t "$b" -p "$muster" > "$A/lauf${lauf}_${b}.txt" 2>&1
    echo "lauf$lauf $b rc=$?" >> "$A/zusammenfassung.txt"
  done
done
"$PY" -B "$R/tests/dozent/gui_selbsttest.py" > "$A/gui_selbsttest.txt" 2>&1; echo "gui_selbsttest rc=$?" >> "$A/zusammenfassung.txt"
"$PY" -B -m pip check > "$A/pip_check.txt" 2>&1; echo "pip_check rc=$?" >> "$A/zusammenfassung.txt"
cd "$R/tests/bridge" && "$PY" -B -W error::DeprecationWarning -m unittest test_isolation test_vermittler.TestRahmen.test_v19_statisch test_knx_kanal.TestStatisch test_lebenszyklus.TestStatisch > "$A/statisch.txt" 2>&1; echo "statisch rc=$?" >> "$A/zusammenfassung.txt"
echo FERTIG >> "$A/zusammenfassung.txt"

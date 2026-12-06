#!/bin/sh
A="<ARBEITSORDNER>"
P="<PROJEKT>"
cd "$A"
PYTHONDONTWRITEBYTECODE=1 <VENV>/Scripts/python.exe -B -u werkzeug_mehrteam.py "$P" "$A/lauf7" --lauf --einzeln --ausgang-aus-bestaetigt > lauf7/stdout.txt 2>&1 &
PID=$!
i=0
while [ $i -lt 300 ]; do
  if grep -q '"typ": "modus"' lauf7/ablauf.jsonl 2>/dev/null; then break; fi
  if ! kill -0 $PID 2>/dev/null; then echo "Werkzeug vor Modus beendet"; wait $PID; exit $?; fi
  sleep 1; i=$((i+1))
done
cat >> lauf7/befehle.txt <<'B'
merke Fortsetzung 06.12.2026 Test 1: P-B1 Team 1 (nur Bridge 1, ein Tunnel)
bridge_starten 1
schritt G0_BUERO_AUS
schritt T1_TEAM1_BUERO_ON
schritt T1_TEAM1_BUERO_OFF
bridge_stoppen 1
pause 10
merke Test 2: P-B1 Team 2 (nur Bridge 2, ein Tunnel) inkl. Flur, T3 aus den Rückmeldungen
bridge_starten 2
schritt T1_TEAM2_BUERO_ON
schritt T1_TEAM2_BUERO_OFF
schritt T1_TEAM2_FLUR_ON
schritt T1_TEAM2_FLUR_OFF
bridge_stoppen 2
pause 10
merke Test 3: T4 nur MQTT (nur Bridge 2 ohne KNX)
bridge_starten 2 ohne_knx
pause 3
schritt T4_NUR_MQTT
bridge_stoppen 2
schliessen
B
wait $PID
echo "Exit Werkzeug: $?"

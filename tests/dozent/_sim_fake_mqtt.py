"""
Startet den echten Simulator mit nachgebildetem MQTT (tests/simulator/_fake_start.py) und einer
eigenen Protokolldatei pro Prozess.

    python -B _sim_fake_mqtt.py <protokolldatei> <Simulator-Argumente>
"""

import os
import runpy
import sys
from pathlib import Path

SIM_TESTS = Path(__file__).resolve().parents[1] / "simulator"
os.environ["AP4_FAKE_LOG"] = sys.argv[1]           # vor dem Import von _fake_mqtt setzen
sys.path.insert(0, str(SIM_TESTS))
sys.argv = [str(SIM_TESTS / "_fake_start.py"), *sys.argv[2:]]
runpy.run_path(str(SIM_TESTS / "_fake_start.py"), run_name="__main__")

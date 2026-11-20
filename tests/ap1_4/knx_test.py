"""
AP1.4 – Machbarkeitstest XKNX 3.20.0

Prüft Import, Version, XKNX-Initialisierung, die sechs Projekt-DPT (E13) und – falls
KNX Virtual läuft – den Verbindungsaufbau zu 127.0.0.1:3671.

Beim Verbindungstest werden KEINE Telegramme gesendet: nur verbinden und wieder trennen.
Läuft KNX Virtual nicht, wird K4 als OFFEN (nicht als Fehler) gemeldet.

Start:
    python tests/ap1_4/knx_test.py
Exit-Code: 0 = keine Fehler (OFFEN zählt nicht als Fehler), 1 = mindestens ein Fehler
"""

import asyncio
import subprocess
import sys
import time
from importlib.metadata import version

from xknx import XKNX
from xknx.dpt import DPTBase
from xknx.dpt.dpt_3 import ControlDimming, Step
from xknx.io import ConnectionConfig, ConnectionType

KNX_HOST = "127.0.0.1"
KNX_PORT = 3671
DPTS = ["1.001", "1.007", "1.008", "3.007", "5.001", "5.003"]


class Offen(Exception):
    """Test konnte nicht ausgeführt werden (Voraussetzung fehlt)."""


def t_k1():
    return f"xknx {version('xknx')} importiert"


def t_k2():
    cfg = ConnectionConfig(connection_type=ConnectionType.TUNNELING, gateway_ip=KNX_HOST,
                           gateway_port=KNX_PORT, auto_reconnect=False)
    x = XKNX(connection_config=cfg)
    x.group_address_dpt.set({"0/0/1": "1.001", "0/0/15": "5.003"})
    return f"XKNX-Objekt mit ConnectionConfig TUNNELING {KNX_HOST}:{KNX_PORT} erstellt (ohne Verbindung)"


def t_k3():
    ergebnisse = []
    abweichungen = []
    for d in DPTS:
        t = DPTBase.parse_transcoder(d)
        if t is None:
            raise AssertionError(f"DPT {d} nicht bekannt")
        if d in ("1.001", "1.007", "1.008"):
            werte = list(t.get_valid_values()) if hasattr(t, "get_valid_values") else [True, False]
        elif d == "3.007":
            werte = [ControlDimming(control=Step.INCREASE, step_code=3),
                     ControlDimming(control=Step.DECREASE, step_code=1),
                     ControlDimming(control=Step.INCREASE, step_code=0)]
        elif d == "5.001":
            werte = [0, 25, 50, 100]
        else:
            werte = [0, 90, 180, 360]
        for w in werte:
            zurueck = t.from_knx(t.to_knx(w))
            if d in ("5.001", "5.003"):
                aufloesung = 100 / 255 if d == "5.001" else 360 / 255
                if abs(zurueck - w) > aufloesung:
                    raise AssertionError(f"{d}: {w} -> {zurueck}")
                if zurueck != w:
                    abweichungen.append(f"{d}: {w} → {zurueck}")
            elif d in ("1.007", "1.008"):
                if str(zurueck) != str(w) and zurueck != w:
                    raise AssertionError(f"{d}: {w!r} -> {zurueck!r}")
            elif zurueck != w and not (d == "1.001" and bool(zurueck.value) == bool(w)):
                raise AssertionError(f"{d}: {w!r} -> {zurueck!r}")
        ergebnisse.append(f"{d} {t.__name__} ({len(werte)} Werte)")
    info = "; ".join(ergebnisse)
    if abweichungen:
        info += " | Rundung durch 8-Bit-Auflösung: " + ", ".join(abweichungen)
    return info


def knx_virtual_erreichbar():
    """Prüft ohne Senden von KNX-Daten, ob ein Prozess auf UDP 3671 lauscht (Windows netstat).
    Ein UDP-Port lässt sich nicht wie TCP per Verbindungsaufbau prüfen."""
    out = subprocess.run(["netstat", "-ano", "-p", "UDP"], capture_output=True, text=True,
                         errors="replace").stdout
    return any(f":{KNX_PORT} " in z for z in out.splitlines())


async def verbinden_und_trennen():
    zustand = []
    cfg = ConnectionConfig(connection_type=ConnectionType.TUNNELING, gateway_ip=KNX_HOST,
                           gateway_port=KNX_PORT, auto_reconnect=False)
    x = XKNX(connection_config=cfg, connection_state_changed_cb=lambda s: zustand.append(str(s)))
    start = time.perf_counter()
    await asyncio.wait_for(x.start(), timeout=15)
    dauer = (time.perf_counter() - start) * 1000
    verbunden = x.connection_manager.connected.is_set()
    await x.stop()
    return verbunden, dauer, zustand


def t_k4():
    if not knx_virtual_erreichbar():
        raise Offen(f"KNX Virtual nicht verfügbar: kein Prozess lauscht auf UDP {KNX_PORT} "
                    f"(KNX Virtual nicht gestartet bzw. nicht gefunden)")
    verbunden, dauer, zustand = asyncio.run(verbinden_und_trennen())
    if not verbunden:
        raise AssertionError(f"nicht verbunden; Zustände {zustand}")
    return f"Tunneling-Verbindung zu {KNX_HOST}:{KNX_PORT} in {dauer:.0f} ms, getrennt; Zustände {zustand}"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print("=" * 74)
    print(f"AP1.4 – KNX-Test | Python {sys.version.split()[0]} | Ziel {KNX_HOST}:{KNX_PORT}")
    print("=" * 74)
    tests = [
        ("K1 Import und Version", t_k1),
        ("K2 XKNX-Initialisierung", t_k2),
        ("K3 Sechs Projekt-DPT (E13)", t_k3),
        ("K4 Verbindung KNX Virtual", t_k4),
    ]
    fehler = offen = 0
    for name, f in tests:
        try:
            print(f"[OK]     {name}: {f()}", flush=True)
        except Offen as e:
            offen += 1
            print(f"[OFFEN]  {name}: {e}", flush=True)
        except Exception as e:
            fehler += 1
            print(f"[FEHLER] {name}: {type(e).__name__}: {e}", flush=True)
    print("=" * 74)
    print(f"ERGEBNIS: {len(tests) - fehler - offen}/{len(tests)} bestanden, {offen} offen, {fehler} Fehler")
    sys.exit(0 if fehler == 0 else 1)


if __name__ == "__main__":
    main()
